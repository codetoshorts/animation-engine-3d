#!/usr/bin/env python3
"""Film optics AFTER the render (normal Python: numpy, PIL, scipy). Order:
  1. colour pass: tames acid greens/yellows and very high chroma (keeps greys and reds)
  2. red halation around highlights, faint bloom
  3. slight chromatic aberration, vignette
  4. 35 mm grain, different on every frame (seed = frame number)

    python3 engine/optics.py in.png out.png [seed]
    python3 engine/optics.py RAW_FOLDER OUT_FOLDER [processes]     (walks subfolders; skips frames already done)
Set AE_OPTICS_COLOR=0 to skip the colour pass."""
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
from PIL import Image
from scipy.ndimage import gaussian_filter, affine_transform


def G(a, s):
    return gaussian_filter(a, (s, s, 0)[:a.ndim], mode="reflect", truncate=3.5)


_M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]], np.float32)
_MI = np.linalg.inv(_M).astype(np.float32)
_WB = np.array([.9505, 1, 1.089], np.float32)


def _ss(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def color(a):
    """a: sRGB 0..1 -> sRGB 0..1, through CIELAB"""
    l = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    t = (l @ _M.T) / _WB
    f = np.where(t > .008856, np.cbrt(t), 7.787 * t + 16 / 116)
    L = 116 * f[..., 1] - 16
    A = 500 * (f[..., 0] - f[..., 1])
    B = 200 * (f[..., 1] - f[..., 2])
    C = np.hypot(A, B) + 1e-6
    h = np.degrees(np.arctan2(B, A)) % 360
    green = _ss(h, 78, 100) * (1 - _ss(h, 150, 175))
    orange = _ss(h, 45, 60) * (1 - _ss(h, 78, 100))
    lilac = _ss(h, 270, 292) * (1 - _ss(h, 322, 340))
    k = .92 - .22 * green - .10 * orange - .20 * lilac
    D = C * k
    D = np.where(D > 34, 34 + (D - 34) * .72, D)
    q = D / C
    L = L * (1 - .05 * green * _ss(C, 20, 50))
    A, B = A * q, B * q
    A = A + 1.2 * green * _ss(C, 15, 45)
    y = (L + 16) / 116
    f = np.stack([y + A / 500, y, y - B / 200], -1)
    t = np.where(f > .2069, f ** 3, (f - 16 / 116) / 7.787) * _WB
    l = np.clip(t @ _MI.T, 0, 1)
    return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055)


def optics(src, dst, n=None):
    if n is None:
        q = re.findall(r"\d+", os.path.basename(src))
        n = int(q[-1]) if q else 4
    a = np.asarray(Image.open(src).convert("RGB"), np.float32) / 255
    if os.environ.get("AE_OPTICS_COLOR", "1") != "0":
        a = color(a).astype(np.float32)
    h, w = a.shape[:2]
    l = a ** 2.2
    hb = G(np.clip(l.max(2) - .55, 0, 1), w * .012)
    l = l + hb[..., None] * np.array([.30, .09, .02], np.float32)
    l += G(l, w * .004) * .10
    l /= 1.08

    def scale(c, k):
        return affine_transform(c, np.diag((1 / k, 1 / k)), ((1 - 1 / k) * h / 2, (1 - 1 / k) * w / 2), order=3, mode="reflect")
    l = np.dstack([scale(l[..., 0], 1.0012), l[..., 1], scale(l[..., 2], .9988)])
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((x - w / 2) / w, (y - h / 2) / h)
    l *= (1 - .45 * np.clip(r - .28, 0, 1) ** 1.3)[..., None]
    o = np.clip(l, 0, 1) ** (1 / 2.2)
    g = G(np.random.default_rng(n).standard_normal((h, w, 3), np.float32), w / 1080 * .9)
    g /= g.std()
    lum = o.mean(2, keepdims=True)
    o = o + (g * .35 + g.mean(2, keepdims=True) * 1.1) * .014 * (1.25 - lum)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    t = dst + ".tmp"
    Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).save(t, "PNG", compress_level=2)
    os.replace(t, dst)


def _one(a):
    optics(*a)


if __name__ == "__main__":
    A, B = sys.argv[1:3]
    if os.path.isdir(A):
        from multiprocessing import Pool
        L = [(os.path.join(d, f), os.path.join(B, os.path.relpath(os.path.join(d, f), A))) for d, _, F in os.walk(A) for f in sorted(F) if f.endswith(".png") and "_tmp" not in f]
        L = [q for q in L if not os.path.exists(q[1]) or os.path.getmtime(q[1]) < os.path.getmtime(q[0])]
        with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 6) as p:
            p.map(_one, L)
        print(len(L), "frames")
    else:
        optics(A, B, int(sys.argv[3]) if len(sys.argv) > 3 else None)
