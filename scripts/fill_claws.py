"""Remove NGC holder prongs that overlap a coin's rim, by rotational copy.

Usage: python scripts/fill_claws.py [--tight] in.jpg out.png cx cy R [cx cy R ...]

--tight: for pale (silver/nickel) coins or prongs reaching deep into the field.

For each face (centre cx,cy and radius R in the source photo) the prongs are
detected as low-saturation / bright pixels in the outer rim band, grouped by
angle. Each prong area is filled with the coin's own rim taken from the same
radius a little further round the circle (the rim/denticle border is the same
all the way round), with a feathered blend. Nothing outside the rim band is
changed. Only used when the user explicitly asks for it.
"""
import sys
import cv2
import numpy as np


def fill_face(img, cx, cy, R, inner=0.86, shift_deg=26):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    d = np.hypot(dx, dy)
    ang = (np.degrees(np.arctan2(dy, dx)) + 360) % 360
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    ring = (d > inner * R) & (d < R + 2)
    bad = ring & (hsv[..., 1] < 90)
    hist = np.bincount((ang[bad & (d < R - 1)] // 5).astype(int), minlength=72)
    # a real prong is grey AND reaches the outline with background white
    edge = (d > R - 4) & (d < R - 1) & (hsv[..., 1] < 60) & (hsv[..., 2] > 170)
    ehist = np.bincount((ang[edge] // 5).astype(int), minlength=72)
    sectors = [i for i in range(72) if hist[i] > 100 and ehist[i] > 20]
    # group contiguous sectors into prongs
    groups = []
    for s in sectors:
        if groups and (s - groups[-1][-1]) in (1,):
            groups[-1].append(s)
        else:
            groups.append([s])
    if len(groups) > 1 and groups[0][0] == 0 and groups[-1][-1] == 71:
        groups[0] = groups.pop() + groups[0]
    centres = []
    for g in groups:
        a = np.array(g) * 5 + 2.5
        a = np.degrees(np.angle(np.exp(1j * np.radians(a)).mean())) % 360
        centres.append(a)
    mask = np.zeros((h, w), np.uint8)
    for c in centres:
        da = np.abs((ang - c + 180) % 360 - 180)
        sel = ring & (da < 16) & bad
        mask[sel] = 255
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    mask[d >= R + 2] = 0
    mask[d < inner * R - 4] = 0
    out = img.copy().astype(np.float32)
    for c in centres:
        da = np.abs((ang - c + 180) % 360 - 180)
        region = (mask > 0) & (da < 22)
        # pick the rotation direction whose source sector is free of other prongs
        for sgn in (1, -1):
            src_c = (c + sgn * shift_deg) % 360
            if all(abs((src_c - o + 180) % 360 - 180) > 20 for o in centres):
                break
        t = np.radians(sgn * shift_deg)
        sx = cx + dx * np.cos(t) - dy * np.sin(t)
        sy = cy + dx * np.sin(t) + dy * np.cos(t)
        patch = cv2.remap(img, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        m = np.zeros((h, w), np.float32)
        m[region] = 1
        m = cv2.GaussianBlur(m, (0, 0), 1.5)
        m = np.maximum(m, region.astype(np.float32))
        out = out * (1 - m[..., None]) + patch * m[..., None]
    out = np.clip(out, 0, 255).astype(np.uint8)
    # never introduce background white that was not there: where the rotated copy
    # brought in white from outside the outline, keep the original pixel
    def whiteish(im):
        h_ = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
        return (h_[..., 1] < 60) & (h_[..., 2] > 170)
    new_white = whiteish(out) & ~whiteish(img) & (d < R + 3)
    out[new_white] = img[new_white]
    # small white specks still inside the coin (prong tips) -> local inpaint
    rest = (whiteish(out) & (d < R - 0.5) & (d > 0.9 * R) & (mask > 0)).astype(np.uint8) * 255
    if rest.any():
        out = cv2.inpaint(out, cv2.dilate(rest, np.ones((3, 3), np.uint8)), 3, cv2.INPAINT_TELEA)
    left = rest
    return out, centres, int((mask > 0).sum()) + int((left > 0).sum())


def fill_face_tight(img, cx, cy, R, rim=0.95, shift_deg=26):
    """For pale coins / deep prongs: only pixels of the prongs themselves (low saturation,
    bright, connected to the outline) are replaced. The plain rim band (d > rim*R) is
    rebuilt from the coin's own rim further round; anything deeper (plain field next to
    the legend) is filled by local inpainting, so no letters are copied into it."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    d = np.hypot(dx, dy)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # inside the outline only, so separate prongs are not joined by the white background
    cand = ((hsv[..., 1] < 45) & (hsv[..., 2] > 135) & (d < R - 0.5) & (d > 0.6 * R)).astype(np.uint8)
    n, lab = cv2.connectedComponents(cand)
    touch = np.unique(lab[(d > R - 4) & (cand > 0)])
    mask = np.isin(lab, touch[touch > 0])
    # keep only components large enough to be prongs
    keep = np.zeros_like(mask)
    nl, l2, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    for i in range(1, nl):
        if st[i, cv2.CC_STAT_AREA] > 300:
            keep |= l2 == i
    mask = cv2.dilate(keep.astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
    mask &= d < R + 3
    core = keep
    ang = (np.degrees(np.arctan2(dy, dx)) + 360) % 360
    centres = []
    if mask.any():
        nl, l3, st, cen = cv2.connectedComponentsWithStats(core.astype(np.uint8))
        centres = [float((np.degrees(np.arctan2(cen[i][1] - cy, cen[i][0] - cx)) + 360) % 360) for i in range(1, nl)]
    out = img.copy().astype(np.float32)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    grad = np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(gray, cv2.CV_32F, 0, 1))
    band = (d > 0.86 * R) & (d < R - 1)
    for c in centres:
        da = np.abs((ang - c + 180) % 360 - 180)
        region = mask & (da < 30)
        span = float(da[region].max()) if region.any() else 10.0
        best = None
        for sh in list(range(14, 46, 2)) + list(range(-14, -46, -2)):
            sc = (c + sh) % 360
            if any(abs((sc - o + 180) % 360 - 180) < span + 6 for o in centres):
                continue
            ds = np.abs((ang - sc + 180) % 360 - 180)
            e = float(grad[band & (ds < span)].mean())
            if best is None or e < best[0]:
                best = (e, sh)
        if best is None:
            # no prong-free source sector: fall back to the nearest small shift
            best = (0.0, 18)
        t = np.radians(best[1])
        sx = (cx + dx * np.cos(t) - dy * np.sin(t)).astype(np.float32)
        sy = (cy + dx * np.sin(t) + dy * np.cos(t)).astype(np.float32)
        patch = cv2.remap(img, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        m = cv2.GaussianBlur(region.astype(np.float32), (0, 0), 1.5)
        m = np.maximum(m, region.astype(np.float32))[..., None]
        out = out * (1 - m) + patch * m
    out = np.clip(out, 0, 255).astype(np.uint8)
    # outside the outline stays as in the original photo
    outside = d >= R + 0.5
    out[outside] = img[outside]
    return out, centres, int(mask.sum())


if __name__ == "__main__":
    args = sys.argv[1:]
    tight = "--tight" in args
    args = [a for a in args if a != "--tight"]
    img = cv2.imread(args[0], cv2.IMREAD_COLOR)
    vals = list(map(float, args[2:]))
    for i in range(0, len(vals), 3):
        img, centres, n = (fill_face_tight if tight else fill_face)(img, *vals[i:i + 3])
        print(f"face {i // 3}: prongs at {[round(c) for c in centres]} deg, {n} px filled")
    cv2.imwrite(args[1], img)
