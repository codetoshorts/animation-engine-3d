"""Pictures to look at (contact sheets, close-ups), light measurements and the final video. Pillow + numpy + ffmpeg."""
import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import ROOT

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from engine import paths  # noqa: E402


def font(px):
    p = paths.font()
    try:
        return ImageFont.truetype(p, px) if p else ImageFont.load_default(px)
    except TypeError:
        return ImageFont.load_default()


def grid(pics, out, cols, cell_h, gap=6):
    """pics = [(label, image)]"""
    T = [(l, im.resize((max(1, round(im.width * cell_h / im.height)), cell_h), Image.LANCZOS)) for l, im in pics]
    w, cols = max(im.width for _, im in T), min(cols, len(T))
    rows = -(-len(T) // cols)
    S = Image.new("RGB", (cols * (w + gap) + gap, rows * (cell_h + 22 + gap) + gap), (24, 24, 28))
    d = ImageDraw.Draw(S)
    for i, (l, im) in enumerate(T):
        x, y = gap + (i % cols) * (w + gap), gap + (i // cols) * (cell_h + 22 + gap)
        S.paste(im, (x, y + 20))
        d.text((x + 2, y + 2), l, fill=(235, 235, 240), font=font(14))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    S.save(out, quality=90)
    return out


def rendered(folder):
    return {int(os.path.basename(p)[:5]): p for p in sorted(glob.glob(os.path.join(folder, "[0-9][0-9][0-9][0-9][0-9].png")))}


def said(shot, f):
    t = f / shot.fps
    return next((w["word"] for w in shot.words if w["t0"] <= t <= w["t1"]), "")


def contact(shot, folder, out, every=1):
    F = rendered(folder)
    P = [(f"{f}  {f / shot.fps:.2f}s  {said(shot, f)}", Image.open(F[f])) for f in list(F)[::every]]
    if not P:
        sys.exit(f"no frames in {folder}")
    wide = shot.w > shot.h
    return grid(P, out, 4 if wide else 8, 260 if wide else 380)


def head_box(m, f):
    """centre and radius of the head in the picture, as fractions of the height"""
    p = m.project(m.head[f], f)
    size = max(m.shot.character.get("head", {}).get("size", (1.06, .97, .95)))
    return None if p is None else (p[0] * m.shot.w / m.shot.h, p[1], size * m.scale * p[2])


def closeup(m, folder, out, first, last, every=1):
    """the face alone, frame by frame: to check mouth, eyes and cuts"""
    F, P = rendered(folder), []
    for f in range(first, last + 1, every):
        b = head_box(m, f)
        if f not in F or not b:
            continue
        im = Image.open(F[f])
        x, y, r = (v * im.height for v in b)
        r *= 1.25
        P.append((f"{f} {said(m.shot, f)}", im.crop((int(x - r), int(y - r), int(x + r), int(y + r))).resize((240, 240), Image.LANCZOS)))
    if not P:
        sys.exit("none of those frames is rendered")
    return grid(P, out, 8, 200)


def edge_light(m, folder, frames=None):
    """does the head separate from the background? For each frame: brightness (0-255) of the middle of the face, of the brightest third
    of the rim just inside the outline, and of the background just outside. Approximate: it takes the head as a circle."""
    F, R = rendered(folder), []
    for f in frames or F:
        b = head_box(m, f)
        if f not in F or not b or b[2] < .03:
            continue
        q = np.asarray(Image.open(F[f]).convert("RGB"), float)
        im = .2126 * q[..., 0] + .7152 * q[..., 1] + .0722 * q[..., 2]
        x, y, r = (v * im.shape[0] for v in b)
        A, K = np.meshgrid(np.radians(np.arange(0, 360, 3)), np.linspace(0, 1.35, 90))

        def ring(lo, hi):
            q = (K >= lo) & (K < hi)
            X, Y = (x + r * K * np.cos(A)).round().astype(int), (y + r * K * np.sin(A)).round().astype(int)
            ok = q & (X >= 0) & (Y >= 0) & (X < im.shape[1]) & (Y < im.shape[0])
            v = np.full(K.shape, np.nan)
            v[ok] = im[Y[ok], X[ok]]
            return v
        with np.errstate(all="ignore"):
            face = float(np.nanmedian(ring(.25, .65)))
            rim = np.nanmax(ring(.80, 1.02), axis=0)
            back = np.nanmedian(ring(1.18, 1.35), axis=0)
        rim = np.sort(rim[~np.isnan(rim)])
        R.append((f, face, float(np.median(rim[-len(rim) // 3:])), float(np.nanmedian(back))))
    return R


def video(shot, folder, out, audio=None, crf=17):
    F = rendered(folder)
    miss = [f for f in range(shot.n) if f not in F]
    if miss:
        sys.exit(f"STOPPED: {len(miss)} frames missing (first ones: {miss[:8]})")
    ff = paths.ffmpeg()
    if not ff:
        sys.exit("ffmpeg not found (free: brew install ffmpeg / apt install ffmpeg, or set FFMPEG)")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    cmd = [ff, "-v", "error", "-y", "-framerate", str(shot.fps), "-start_number", "0", "-i", os.path.join(folder, "%05d.png")]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-af", "apad", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-frames:v", str(shot.n), "-t", f"{shot.n / shot.fps:.4f}", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    if subprocess.run(cmd).returncode:
        sys.exit("ffmpeg failed")
    return out
