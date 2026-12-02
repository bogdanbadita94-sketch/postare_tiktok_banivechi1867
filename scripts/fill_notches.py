"""Second pass after fill_claws.py: fill small white notches (prong tips) that remain on
the outline, from the coin's own rim a little further round.
Usage: python scripts/fill_notches.py in.png out.png cx cy R [cx cy R ...]"""
import sys
import cv2
import numpy as np


def fill(img, cx, cy, R, shift=-14):
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    cand = ((hsv[..., 1] < 60) & (hsv[..., 2] > 170) & (d < R - 0.5) & (d > 0.85 * R)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand)
    out = img.copy()
    found = 0
    for i in range(1, n):
        comp = lab == i
        if st[i, cv2.CC_STAT_AREA] < 25 or d[comp].max() < R - 4:
            continue
        found += 1
        m = cv2.dilate(comp.astype(np.uint8) * 255, np.ones((7, 7), np.uint8)) > 0
        m &= d < R + 2
        t = np.radians(shift)
        sx = (cx + (xx - cx) * np.cos(t) - (yy - cy) * np.sin(t)).astype(np.float32)
        sy = (cy + (xx - cx) * np.sin(t) + (yy - cy) * np.cos(t)).astype(np.float32)
        patch = cv2.remap(img, sx, sy, cv2.INTER_LINEAR)
        w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
        w = np.maximum(w, m)[..., None]
        out = np.clip(out * (1 - w) + patch * w, 0, 255).astype(np.uint8)
    return out, found


if __name__ == "__main__":
    img = cv2.imread(sys.argv[1])
    v = list(map(float, sys.argv[3:]))
    for i in range(0, len(v), 3):
        img, k = fill(img, *v[i:i + 3])
        print(f"face {i // 3}: {k} notches filled")
    cv2.imwrite(sys.argv[2], img)
