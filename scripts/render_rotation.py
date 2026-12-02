"""Render a silent vertical TikTok clip of a genuine coin photograph rotating.

Usage: python scripts/render_rotation.py spec.json output.mp4 [frames_dir]

The spec lists, for each face, the source photo, its sha256 and the fitted
ellipse of the coin edge in that photo. The coin pixels are never retouched:
the only operations are cropping, removing the background outside the coin
edge (replaced by black) and uniform resampling for the rotation.
"""
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS = 1080, 1920, 30
TOP = ["Cumpăr bani vechi,", "bancnote, monede, medalii"]
BOTTOM = ["Poze pe whatsapp", "0753 512 556"]
GREEN = (0, 99, 51)
FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
BAND_X = (16, WIDTH - 16)
TEXT_MAX_WIDTH = WIDTH - 2 * 16 - 2 * 22
GAP = 14  # black gap between a band and the coin's widest extent
EDGE_MARGIN = 60  # distance of the text bands from the frame edges (layout 'edge')


def face_rgba(photo_path, sha256, ellipse, expand=0.0, supersample=4, flood=False, trim_white=False, trim_min=236):
    data = Path(photo_path).read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"source changed: {photo_path}")
    import cv2
    photo = Image.open(photo_path).convert("RGB")
    # ellipse as fitted by cv2.fitEllipse: centre, semi-axes a/b, angle (degrees)
    cx, cy = ellipse["cx"], ellipse["cy"]
    a, b, angle = ellipse["a"] + expand, ellipse["b"] + expand, ellipse["angle"]
    r = max(a, b)
    box = (math.floor(cx - r) - 2, math.floor(cy - r) - 2, math.ceil(cx + r) + 2, math.ceil(cy + r) + 2)
    crop = photo.crop(box)  # area outside the photo becomes black
    w, h = crop.size
    s = supersample
    big = np.zeros((h * s, w * s), np.uint8)
    cv2.ellipse(big, (round((cx - box[0]) * s * 16), round((cy - box[1]) * s * 16)),
                (round(a * s * 16), round(b * s * 16)), angle, 0, 360, 255, -1, cv2.LINE_AA, 4)
    mask = np.asarray(Image.fromarray(big).resize((w, h), Image.Resampling.BOX))
    # Background = near-white pixels connected to the crop border (photo backdrop).
    rgb = np.asarray(crop).astype(int)
    bright = ((rgb.min(2) >= 225) & (rgb.max(2) - rgb.min(2) < 25)).astype(np.uint8)
    inside = np.zeros((h, w), np.uint8)
    inside[max(0, -box[1]):min(h, photo.height - box[1]), max(0, -box[0]):min(w, photo.width - box[0])] = 1
    bright[inside == 0] = 1  # outside the photograph counts as background
    use_flood = flood
    flood = bright.copy()
    ff = np.zeros((h + 2, w + 2), np.uint8)
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if flood[seed[1], seed[0]] == 1:
            cv2.floodFill(flood, ff, seed, 2)
    background = (flood == 2) if use_flood else np.zeros((h, w), bool)
    keep = np.where(background, 0, 255).astype(np.uint8)
    keep = cv2.GaussianBlur(keep, (3, 3), 0.6)  # 1px soft edge against black
    keep[inside == 0] = 0
    # Never let the flood leak into the coin through bright rim highlights:
    # everything well inside the fitted edge is kept untouched.
    core = np.zeros((h, w), np.uint8)
    cv2.ellipse(core, (round(cx - box[0]), round(cy - box[1])), (round(a - 8), round(b - 8)),
                angle, 0, 360, 255, -1)
    keep = np.maximum(keep, np.where(inside == 1, core, 0).astype(np.uint8))
    keep_arr = np.minimum(mask, keep)
    if trim_white:
        # Remove pure-white holder plastic that lies against the coin's edge: near-white
        # pixels that touch the boundary of the fitted circle (3 px band) are background.
        pure = ((rgb.min(2) >= trim_min) & (rgb.max(2) - rgb.min(2) < 20) & (keep_arr > 0)).astype(np.uint8)
        n, lab = cv2.connectedComponents(pure, connectivity=8)
        band = cv2.dilate((keep_arr > 0).astype(np.uint8), np.ones((9, 9), np.uint8)) - cv2.erode((keep_arr > 0).astype(np.uint8), np.ones((9, 9), np.uint8))
        touching = set(np.unique(lab[(band > 0) & (lab > 0)]).tolist())
        for lbl in touching:
            if (lab == lbl).sum() < 4000:
                keep_arr[lab == lbl] = 0
    alpha = Image.fromarray(keep_arr)
    rgba = crop.convert("RGBA")
    rgba.putalpha(alpha)
    return rgba.crop(alpha.getbbox())


def fitted_font(lines, maximum=200):
    for size in range(maximum, 30, -1):
        font = ImageFont.truetype(FONT, size)
        if all(font.getlength(line) <= TEXT_MAX_WIDTH for line in lines):
            return font
    raise ValueError("text does not fit")


def band(draw, lines, font, top=None, bottom=None):
    ascent, descent = font.getmetrics()
    line_h = ascent + descent
    spacing = round(font.size * 0.12)
    pad = round(font.size * 0.22)
    height = 2 * pad + len(lines) * line_h + (len(lines) - 1) * spacing
    if top is None:
        top = bottom - height
    draw.rectangle((BAND_X[0], top, BAND_X[1], top + height), fill=GREEN)
    y = top + pad
    for line in lines:
        draw.text((WIDTH // 2, y), line, font=font, fill="white", anchor="ma")
        y += line_h + spacing
    return top, top + height


def render(spec, out_path, frames_dir=None):
    duration = spec.get("duration", 9)
    turns = spec.get("turns", 3)
    max_coin = spec.get("coin_width", 960)
    faces = [face_rgba(f["path"], f["sha256"], f["ellipse"], flood=spec.get("flood", False), trim_white=spec.get("trim_white", False), trim_min=spec.get("trim_min", 236)) for f in spec["faces"]]
    # one common scale (downscale only) so both faces keep their true proportions
    if spec.get("upscale"):
        # Deliberate enlargement beyond the source resolution (approved by the owner).
        scale = max_coin / max(f.width for f in faces)
    else:
        scale = min(1.0, max_coin / max(f.width for f in faces))
    if spec.get("equal_diameter"):
        # Each face is scaled on its own so both faces show the same coin diameter
        # (used for photos where obverse and reverse come from different magnifications).
        faces = [f.resize((max_coin, max_coin), Image.Resampling.LANCZOS) for f in faces]
    else:
        faces = [f.resize((round(f.width * scale), round(f.height * scale)), Image.Resampling.LANCZOS) for f in faces]
    coin_w = max(f.width for f in faces)
    coin_h = max(f.height for f in faces)
    cy = HEIGHT // 2
    coin_top, coin_bottom = cy - coin_h // 2, cy - coin_h // 2 + coin_h

    base = Image.new("RGB", (WIDTH, HEIGHT), "black")
    draw = ImageDraw.Draw(base)
    top_font, bottom_font = fitted_font(TOP), fitted_font(BOTTOM)
    if spec.get("layout") == "edge":
        # Text bands pinned to the top and bottom edges of the frame; coin gets the middle.
        t0, t1 = band(draw, TOP, top_font, top=EDGE_MARGIN)
        b0, b1 = band(draw, BOTTOM, bottom_font, bottom=HEIGHT - EDGE_MARGIN)
    else:
        t0, t1 = band(draw, TOP, top_font, bottom=coin_top - GAP)
        b0, b1 = band(draw, BOTTOM, bottom_font, top=coin_bottom + GAP)
    if t0 < 0 or b1 > HEIGHT or (spec.get('layout') == 'edge' and (t1 > coin_top or b0 < coin_bottom)):
        raise ValueError("layout does not fit")
    layout = dict(coin=(coin_w, coin_h, coin_top, coin_bottom), top_band=(t0, t1), bottom_band=(b0, b1),
                  top_font=top_font.size, bottom_font=bottom_font.size, scale=scale)

    total = FPS * duration
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
           "-preset", "slow", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    if frames_dir:
        Path(frames_dir).mkdir(parents=True, exist_ok=True)
    for i in range(total):
        angle = 2 * math.pi * turns * i / total  # constant angular speed, seamless loop
        c = math.cos(angle)
        face = faces[0] if c >= 0 else faces[1]
        w = max(1, round(face.width * abs(c)))
        proj = face.resize((w, face.height), Image.Resampling.LANCZOS)
        frame = base.copy()
        frame.paste(proj, ((WIDTH - w) // 2, cy - face.height // 2), proj)
        proc.stdin.write(frame.tobytes())
        if frames_dir and i % 15 == 0 or (frames_dir and i in (22, 37, 52, 68)):
            frame.save(Path(frames_dir) / f"frame-{i:03d}.jpg", quality=92)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("encoding failed")
    return layout


if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(render(spec, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)))
