#!/usr/bin/env python3
"""Measure instead of asking for "better".

    python3 -m engine.measure head card.png                       head of a card (alpha): width, height, ratio
    python3 -m engine.measure head frame.png --box x0,y0,x1,y1    same on a rendered frame (head region, background must contrast)
    python3 -m engine.measure rim frame.png --box x0,y0,x1,y1     rim light vs cheek brightness inside the head region
    python3 -m engine.measure shot FOLDER --box x0,y0,x1,y1 [--every 10]   both, across a shot (box in pixels of the frames)

Head height is measured on the VERTICAL line through the head's centre (top of the head to the chin on that line),
not from the chin to the widest line. Width is the widest horizontal run. Ratio = width / height.
Rim vs cheek: mean brightness (Rec.709 luma) of the outer 8 % ring of the head vs the inner 50 % (cheek area).
Prompt 5 target: rim at least 20 % brighter than the cheek."""
import argparse
import glob
import json
import os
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
from PIL import Image
from scipy.ndimage import binary_erosion, binary_fill_holes, distance_transform_edt, label


def _luma(a):
    return a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722


def head_mask(img, box=None):
    """mask of the head. Cards: alpha. Frames: the largest region that differs from the box border colour."""
    im = Image.open(img)
    if box:
        im = im.crop(box)
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    if box is None and a[..., 3].min() < .5:
        m = a[..., 3] > .5
        # the head is the top blob: cut at the narrowest row in the top 60 % (the neck)
        rows = m.sum(1)
        ys = np.where(rows > 0)[0]
        y0, y1 = ys[0], ys[0] + int((ys[-1] - ys[0]) * .6)
        neck = y0 + int(np.argmin(rows[y0 + (y1 - y0) // 4:y1])) + (y1 - y0) // 4
        m[neck:] = False
    else:
        rgb = a[..., :3]
        border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
        ref = np.median(border, 0)
        m = np.abs(rgb - ref).sum(2) > .18
    m = binary_fill_holes(m)
    lab, n = label(m)
    if n == 0:
        raise SystemExit("no head found: give a --box around the head")
    big = 1 + int(np.argmax([(lab == i).sum() for i in range(1, n + 1)]))
    return lab == big, a


def head(img, box=None):
    m, _ = head_mask(img, box)
    ys, xs = np.where(m)
    cx = int(round(xs.mean()))
    col = np.where(m[:, cx])[0]
    height = int(col.max() - col.min() + 1)
    width = int(m.sum(1).max())
    return {"width_px": width, "height_px": height, "ratio": round(width / height, 3), "centre_x": cx}


def rim(img, box):
    m, a = head_mask(img, box)
    lum = _luma(a[..., :3])
    d = distance_transform_edt(m)
    r = d.max()
    ring = m & (d <= max(1.5, r * .08)) & binary_erosion(m, iterations=1)      # skip the ink outline pixel row
    cheek = m & (d >= r * .5)
    rv, cv = float(lum[ring].mean()), float(lum[cheek].mean())
    return {"rim": round(rv, 4), "cheek": round(cv, 4), "rim_vs_cheek_pct": round((rv / max(cv, 1e-6) - 1) * 100, 1), "target_pct": 20}


def shot(folder, box, every=10):
    F = sorted(p for p in glob.glob(os.path.join(folder, "[0-9]*.png")) if "_tmp" not in p)[::every]
    R = []
    for p in F:
        h = head(p, box)
        r = rim(p, box)
        R.append({"frame": os.path.basename(p)[:-4], **h, **r})
    rs = [x["ratio"] for x in R]
    rc = [x["rim_vs_cheek_pct"] for x in R]
    print(json.dumps(R, indent=1))
    if R:
        print(f"ratio min {min(rs):.3f} max {max(rs):.3f} spread {max(rs) - min(rs):.3f} | rim vs cheek min {min(rc):.1f} % mean {np.mean(rc):.1f} % (target >= 20 %)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["head", "rim", "shot"])
    ap.add_argument("path")
    ap.add_argument("--box", default=None, help="x0,y0,x1,y1 in pixels")
    ap.add_argument("--every", type=int, default=10)
    o = ap.parse_args()
    box = tuple(int(v) for v in o.box.split(",")) if o.box else None
    if o.cmd == "head":
        print(json.dumps(head(o.path, box)))
    elif o.cmd == "rim":
        if not box:
            sys.exit("rim needs --box")
        print(json.dumps(rim(o.path, box)))
    else:
        if not box:
            sys.exit("shot needs --box")
        shot(o.path, box, o.every)
