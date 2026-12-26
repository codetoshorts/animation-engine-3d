#!/usr/bin/env python3
"""Look at renders without watching the whole clip.

    python3 -m engine.review sheet FOLDER out.jpg [--every 10] [--cols 8] [--width 216]   contact sheet, frame number on each
    python3 -m engine.review strip FOLDER out.jpg [--frames 0,6,12]                        one row of chosen frames
    python3 -m engine.review black FOLDER                                                  isolated frames with a black area
FOLDER can be one shot (renders/final/frames/u3) or a whole render (renders/final/frames): subfolders are walked in order."""
import argparse
import glob
import os
import re
import sys

try:
    import numpy  # noqa: F401  (install.sh puts numpy/Pillow/scipy in the repo's .venv)
except ImportError:  # plain python3 without numpy: run this script again with the .venv python
    _d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(3):
        for _v in (os.path.join(_d, ".venv", "bin", "python"), os.path.join(_d, ".venv", "Scripts", "python.exe")):
            if os.path.exists(_v) and os.path.abspath(sys.executable) != _v and os.path.isfile(sys.argv[0]):
                if os.name == "nt":          # Windows: execv would give the terminal back before the work is done
                    import subprocess
                    sys.exit(subprocess.call([_v, os.path.abspath(sys.argv[0]), *sys.argv[1:]]))
                os.execv(_v, [_v, os.path.abspath(sys.argv[0]), *sys.argv[1:]])
        _d = os.path.dirname(_d)
    raise

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import paths  # noqa: E402


def _font(s):
    p = paths.font()
    try:
        return ImageFont.truetype(p, s) if p else ImageFont.load_default()
    except OSError:
        return ImageFont.load_default()


def frames(folder):
    F = glob.glob(os.path.join(folder, "[0-9]*.png")) + glob.glob(os.path.join(folder, "u*", "[0-9]*.png"))
    F = [p for p in F if "_tmp" not in p]
    return sorted(F, key=lambda p: int(re.findall(r"\d+", os.path.basename(p))[0]))


def num(p):
    return int(re.findall(r"\d+", os.path.basename(p))[0])


def sheet(folder, out, every=10, cols=8, width=216, title=None):
    F = [p for p in frames(folder) if num(p) % every == 0]
    if not F:
        sys.exit(f"no frames in {folder}")
    h = width * 16 // 9
    pad, foot = 6, 24
    top = 48 if title else 0
    rows = -(-len(F) // cols)
    S = Image.new("RGB", (cols * (width + pad) + pad, top + rows * (h + foot + pad) + pad), "#15121a")
    d = ImageDraw.Draw(S)
    if title:
        d.text((14, 10), title, font=_font(26), fill="#fff3dc")
    for i, p in enumerate(F):
        x, y = pad + (width + pad) * (i % cols), top + pad + (h + foot + pad) * (i // cols)
        S.paste(Image.open(p).convert("RGB").resize((width, h), Image.LANCZOS), (x, y))
        d.text((x + width / 2, y + h + foot / 2), f"f{num(p)}", font=_font(14), fill="#fff3dc", anchor="mm")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    S.save(out, quality=90)
    print(out, S.size, len(F), "frames")


def strip(folder, out, pick=None, width=216):
    F = frames(folder)
    if pick:
        F = [p for p in F if num(p) in pick]
    h = width * 16 // 9
    S = Image.new("RGB", (len(F) * (width + 4), h))
    for i, p in enumerate(F):
        im = Image.open(p).convert("RGB").resize((width, h), Image.LANCZOS)
        ImageDraw.Draw(im).text((5, 4), str(num(p)), fill="white", stroke_width=2, stroke_fill="black", font=_font(18))
        S.paste(im, (i * (width + 4), 0))
    S.save(out, quality=88)
    print(out, S.size)


def black_frames(folder):
    """frames where one of 5x3 zones goes almost fully black for 1-7 frames and comes back (render hiccup),
    plus frames with clearly more pure black than the shot's median. Fast objects can give false alarms: look."""
    F = [p for p in frames(folder)]
    if len(F) < 12:
        return []
    A = np.stack([(np.asarray(Image.open(p).convert("RGB").resize((90, 160), Image.BOX)).max(2) < 22).reshape(5, 32, 3, 30).mean((1, 3)) for p in F])
    m = set()
    for i in range(len(F)):
        a = A[max(0, i - 8):max(1, i - 3)] if i >= 4 else A[i + 4:i + 9]
        b = A[i + 4:i + 9] if i + 4 < len(F) else a
        if (A[i] - np.maximum(a.max(0), b.max(0))).max() > .45:
            m.add(num(F[i]))
    v = np.array([(np.asarray(Image.open(p).convert("RGB").resize((108, 192))).max(2) < 6).mean() for p in F])
    m |= {num(F[i]) for i in np.where(v > np.median(v) + .008)[0]}

    def run(x):
        a = x
        while a - 1 in m:
            a -= 1
        b = x
        while b + 1 in m:
            b += 1
        return b - a + 1
    return sorted(x for x in m if run(x) < 8)     # 8+ in a row is a shot going dark on purpose, not a hiccup


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sheet", "strip", "black"])
    ap.add_argument("folder")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--width", type=int, default=216)
    ap.add_argument("--frames", default="")
    ap.add_argument("--title", default=None)
    o = ap.parse_args()
    if o.cmd == "sheet":
        sheet(o.folder, o.out or "review/contact.jpg", o.every, o.cols, o.width, o.title)
    elif o.cmd == "strip":
        strip(o.folder, o.out or "review/strip.jpg", {int(x) for x in o.frames.split(",") if x} or None, o.width)
    else:
        for d in sorted(glob.glob(os.path.join(o.folder, "u*"))) or [o.folder]:
            b = black_frames(d)
            if b:
                print("CHECK", os.path.basename(d), *b)
