"""Rebuild occluded parts of a coin's outer rim (e.g. hidden by a stand) in polar space.

The rim band (denticles) is unwrapped to a strip; each occluded angular span is
replaced by the coin's own rim from the neighbouring angles, shifted by the
measured denticle-pattern offset (angular + small radial alignment), with a short
feathered seam at both ends. Nothing outside the rim band changes.
"""
import math
import cv2
import numpy as np


def polar_maps(C, r0, r1, nth, nr):
    th = np.linspace(0, 2 * np.pi, nth, endpoint=False, dtype=np.float32)
    rr = np.linspace(r0, r1, nr, dtype=np.float32)
    T, Rr = np.meshgrid(th, rr)
    return (C + Rr * np.cos(T)).astype(np.float32), (C + Rr * np.sin(T)).astype(np.float32)


def fill(img, occ, C, R, spans, r_in=0.86, r_out=1.012, step_deg=0.05, search=(25, 60)):
    nth = int(round(360 / step_deg)); r0, r1 = r_in * R, r_out * R; nr = int(round(r1 - r0)) + 1
    mx, my = polar_maps(C, r0, r1, nth, nr)
    P = cv2.remap(img, mx, my, cv2.INTER_LINEAR).astype(np.float32)
    O = cv2.remap(occ.astype(np.uint8) * 255, mx, my, cv2.INTER_NEAREST) > 0
    G = cv2.cvtColor(P.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    out = P.copy()
    report = []
    for lo, hi, direction in spans:
        cols = np.where(O.any(0) & (np.arange(nth) >= lo / step_deg) & (np.arange(nth) <= hi / step_deg))[0]
        if len(cols) == 0:
            continue
        c0, c1 = cols.min() - int(2 / step_deg), cols.max() + int(2 / step_deg)
        width = c1 - c0
        margin = int(4 / step_deg)
        refL = np.arange(c0 - margin, c0); refR = np.arange(c1, c1 + margin)
        best = None
        for sh_deg in np.arange(search[0], search[1], step_deg):
            s = int(round(sh_deg / step_deg)) * direction
            if abs(s) < width:
                continue
            for dr in range(-6, 7):
                A = np.concatenate([refL, refR]); B = (A + s) % nth
                ga = G[max(0, dr):nr + min(0, dr), A]; gb = G[max(0, -dr):nr - max(0, dr), B]
                e = float(np.mean((ga - gb) ** 2))
                if best is None or e < best[0]:
                    best = (e, s, dr)
        e, s, dr = best
        report.append((lo, hi, round(s * step_deg, 2), dr, round(e, 1)))
        span = np.arange(c0 - margin, c1 + margin)
        src = (span + s) % nth
        block = np.roll(P[:, src], dr, axis=0)
        wgt = np.ones(len(span), np.float32)
        ramp = np.linspace(0, 1, margin, dtype=np.float32)
        wgt[:margin] = ramp; wgt[-margin:] = ramp[::-1]
        out[:, span] = out[:, span] * (1 - wgt) [None, :, None] + block * wgt[None, :, None]
    # back to cartesian: only inside the rim band and only in the treated sectors
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - C, yy - C); an = (np.degrees(np.arctan2(yy - C, xx - C)) + 360) % 360
    pr = ((d - r0) / (r1 - r0) * (nr - 1)).astype(np.float32); pt = (an / step_deg).astype(np.float32)
    back = cv2.remap(out.astype(np.uint8), pt, pr, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    sel = np.zeros((H, W), bool)
    for lo, hi, _ in spans:
        sel |= (an >= lo - 6) & (an <= hi + 6)
    sel &= (d >= r0 + 2) & (d <= r1 - 1)
    m = cv2.GaussianBlur(sel.astype(np.float32), (0, 0), 1.0)[..., None]
    res = (img.astype(np.float32) * (1 - m) + back.astype(np.float32) * m)
    return np.clip(res, 0, 255).astype(np.uint8), report
