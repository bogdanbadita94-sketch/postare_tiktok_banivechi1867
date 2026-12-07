"""Render a silent vertical clip of a coin standing on a dark surface and turning
slowly in 3D (perspective, visible edge, lighting, floor reflection).

Usage: python scripts/render_3d.py spec.json output.mp4 [frames_dir]

The two faces are the genuine photographs (only cropped to the fitted edge and
resampled). Shading during the turn, the edge band and the floor reflection are
rendered: the edge is NOT photographed, its colour is taken from the coin's rim.
"""
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from render_rotation import BOTTOM, EDGE_MARGIN, FPS, HEIGHT, TOP, WIDTH, band, fitted_font  # noqa: E402


MIN_SOURCE_DIAMETER = 800


def load_face(face):
    data = Path(face["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != face["sha256"]:
        raise ValueError(f"source changed: {face['path']}")
    img = cv2.cvtColor(cv2.imread(face["path"], cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    e = face["ellipse"]
    r = (e["a"] + e["b"]) / 2 - face.get("inset", 1.5)
    # Regula 800 px (7 dec 2026): moneda din fotografia sursă trebuie să aibă
    # diametrul de minimum 800 px. Excepție doar pentru pozele trimise de utilizator.
    diameter = e["a"] + e["b"]
    if diameter < MIN_SOURCE_DIAMETER and not face.get("user_photo"):
        raise ValueError(
            f"{face['path']}: moneda are {diameter:.0f} px diametru în sursă; minimum {MIN_SOURCE_DIAMETER} px")
    return img, e["cx"], e["cy"], r


def rim_colour(img, cx, cy, r):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - cx, yy - cy)
    ring = (d > 0.93 * r) & (d < 0.985 * r)
    return np.median(img[ring], axis=0)


def ry(v, a):
    x, y, z = v
    c, s = math.cos(a), math.sin(a)
    return (x * c + z * s, y, -x * s + z * c)


def theta_at(i, total, k, turns=1.0):
    x = i / total
    # `turns` full turns per clip (default 1); slow near the faces (0 and 180 deg), faster across the edge
    return 2 * math.pi * turns * (x - k * math.sin(4 * math.pi * x) / (4 * math.pi))


def render(spec, out_path, frames_dir=None):
    duration = spec.get("duration", 9)
    total = FPS * duration
    k = spec.get("ease", 0.8)
    turns = spec.get("turns", 1.0)  # < 1 = slower rotation (the clip ends before the full turn)
    Rs = spec.get("screen_radius", 470)  # coin radius on screen when seen face-on
    X0, Y0 = WIDTH // 2, spec.get("centre_y", 885)
    h = spec.get("half_thickness", 0.07)  # in units of coin radius
    D = spec.get("camera_distance", 7.0)
    reeds = spec.get("reeds", 140)
    ss = spec.get("supersample", 2)
    f = Rs * (D - h)

    obv, ocx, ocy, orad = load_face(spec["faces"][0])
    rev, rcx, rcy, rrad = load_face(spec["faces"][1])
    edge_rgb = rim_colour(obv, ocx, ocy, orad) * 0.5 + rim_colour(rev, rcx, rcy, rrad) * 0.5

    L = np.array(spec.get("light", [-0.45, 0.55, 0.75]), np.float32)
    L /= np.linalg.norm(L)

    # pixel grid around the coin (supersampled)
    half = int(Rs * 1.12)
    bx0, by0 = X0 - half, Y0 - half
    n = 2 * half
    g = (np.arange(n * ss, dtype=np.float32) + 0.5) / ss
    gx, gy = np.meshgrid(g + bx0, g + by0)
    dxw = (gx - X0) / f
    dyw = -(gy - Y0) / f
    dzw = -np.ones_like(dxw)

    # static background: black with a faint warm spotlight and floor glow
    base = Image.new("RGB", (WIDTH, HEIGHT), "black")
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    spot = np.exp(-(((xx - X0) / 620) ** 2 + ((yy - Y0) / 760) ** 2)) * 16
    floor_y = Y0 + Rs
    glow = np.exp(-(((xx - X0) / (Rs * 1.15)) ** 2 + ((yy - floor_y - 10) / 55) ** 2)) * 26
    bgv = np.clip(spot + glow, 0, 255)
    bg = np.stack([bgv * 1.0, bgv * 0.88, bgv * 0.72], -1)
    base = Image.fromarray(bg.astype(np.uint8))
    if spec.get("no_text"):
        # clip with the coin only (no text bands), on request
        t0 = t1 = b0 = b1 = None
    else:
        draw = ImageDraw.Draw(base)
        top_font, bottom_font = fitted_font(TOP), fitted_font(BOTTOM)
        t0, t1 = band(draw, TOP, top_font, top=EDGE_MARGIN)
        b0, b1 = band(draw, BOTTOM, bottom_font, bottom=HEIGHT - EDGE_MARGIN)
        if t1 > Y0 - Rs or b0 < floor_y + 60:
            raise ValueError("layout does not fit")
    base_arr = np.asarray(base).astype(np.float32) / 255.0

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
           "-preset", "slow", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    if frames_dir:
        Path(frames_dir).mkdir(parents=True, exist_ok=True)

    for i in range(total):
        th = theta_at(i, total, k, turns)
        # camera ray in coin-local coordinates
        O = ry((0.0, 0.0, D), -th)
        c, s = math.cos(-th), math.sin(-th)
        Dx = dxw * c + dzw * s
        Dy = dyw
        Dz = -dxw * s + dzw * c
        best = np.full(Dx.shape, np.inf, np.float32)
        kind = np.zeros(Dx.shape, np.uint8)  # 1 front, 2 back, 3 edge
        px = np.zeros_like(Dx)
        py = np.zeros_like(Dx)
        for zf, kd in ((h, 1), (-h, 2)):
            with np.errstate(divide="ignore", invalid="ignore"):
                t = (zf - O[2]) / Dz
            x = O[0] + t * Dx
            y = O[1] + t * Dy
            hit = (t > 0) & (x * x + y * y <= 1.0) & (t < best)
            best = np.where(hit, t, best)
            kind = np.where(hit, kd, kind)
            px = np.where(hit, x, px)
            py = np.where(hit, y, py)
        a = Dx * Dx + Dy * Dy
        b = 2 * (O[0] * Dx + O[1] * Dy)
        cc = O[0] ** 2 + O[1] ** 2 - 1
        disc = b * b - 4 * a * cc
        with np.errstate(invalid="ignore", divide="ignore"):
            t = (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a)
        z = O[2] + t * Dz
        hit = (disc > 0) & (t > 0) & (np.abs(z) <= h) & (t < best)
        best = np.where(hit, t, best)
        kind = np.where(hit, 3, kind)
        ex = O[0] + t * Dx
        ey = O[1] + t * Dy
        px = np.where(hit, ex, px)
        py = np.where(hit, ey, py)

        out = np.zeros(Dx.shape + (3,), np.float32)
        # view direction (towards camera) in world space, approximately
        V = np.array([0, 0, 1], np.float32)
        Hh = (L + V) / np.linalg.norm(L + V)

        for kd, img, cx, cy, rad, sign in ((1, obv, ocx, ocy, orad, 1.0), (2, rev, rcx, rcy, rrad, -1.0)):
            m = kind == kd
            if not m.any():
                continue
            mx = (cx + sign * px * rad).astype(np.float32)
            my = (cy - py * rad).astype(np.float32)
            tex = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            nw = np.array(ry((0, 0, sign), th), np.float32)
            ndl = float(nw @ L)
            lz = float(L[2])
            shade = np.clip(0.30 + 0.70 * max(ndl, 0) / lz, 0.22, 1.08)
            spec_ = max(float(nw @ Hh), 0) ** 30 * 0.10
            out[m] = np.clip(tex[m] * shade + spec_, 0, 1)

        m = kind == 3
        if m.any():
            ex_, ey_ = px[m], py[m]
            nwx = ex_ * math.cos(th)
            nwy = ey_
            nwz = -ex_ * math.sin(th)
            ndl = np.clip(nwx * L[0] + nwy * L[1] + nwz * L[2], 0, None)
            ndh = np.clip(nwx * Hh[0] + nwy * Hh[1] + nwz * Hh[2], 0, None)
            phi = np.arctan2(ey_, ex_)
            reed = 0.78 + 0.22 * np.cos(reeds * phi) ** 2
            # vertical profile: slightly rounded rims at both faces
            zz = (O[2] + best[m] * Dz[m]) / h
            prof = 0.85 + 0.15 * (1 - zz ** 2)
            lum = (0.22 + 0.85 * ndl) * reed * prof + 0.55 * ndh ** 24
            out[m] = np.clip(edge_rgb[None, :] * lum[:, None] * 1.15 + 0.35 * (ndh ** 60)[:, None], 0, 1)

        alpha = (kind > 0).astype(np.float32)
        if ss > 1:
            out = cv2.resize(out, (n, n), interpolation=cv2.INTER_AREA)
            alpha = cv2.resize(alpha, (n, n), interpolation=cv2.INTER_AREA)

        frame = base_arr.copy()
        # floor reflection: mirror of the coin below the contact line, faded
        fy = int(round(floor_y - by0))
        refl_h = min(int(Rs * 0.42), n - 0)
        src = out[max(0, fy - refl_h):fy][::-1]
        srca = alpha[max(0, fy - refl_h):fy][::-1]
        fade = np.linspace(0.22, 0.0, src.shape[0], dtype=np.float32)[:, None]
        ra = srca * fade
        r0 = int(floor_y)
        r1 = min(HEIGHT, r0 + src.shape[0])
        reg = frame[r0:r1, bx0:bx0 + n]
        k_ = r1 - r0
        reg[:] = reg * (1 - ra[:k_, :, None]) + src[:k_] * ra[:k_, :, None]
        # coin
        reg = frame[by0:by0 + n, bx0:bx0 + n]
        reg[:] = reg * (1 - alpha[..., None]) + out * alpha[..., None]

        u8 = (np.clip(frame, 0, 1) * 255 + 0.5).astype(np.uint8)
        proc.stdin.write(u8.tobytes())
        if frames_dir and i % 15 == 0:
            Image.fromarray(u8).save(Path(frames_dir) / f"frame-{i:03d}.jpg", quality=92)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("encoding failed")
    return dict(coin_screen_diameter=2 * Rs, centre_y=Y0, floor_y=floor_y, top_band=(t0, t1), bottom_band=(b0, b1),
                source_radius=(orad, rrad), enlargement=round(Rs / min(orad, rrad), 3))


if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(render(spec, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)))
