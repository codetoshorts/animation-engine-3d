#!/usr/bin/env python3
"""Paint the engine's own textures with numpy (no downloads, nothing to license). Run once by install.sh.

    python3 engine/bake_textures.py [--size 1024] [--force]
Writes to .cache/tex/: wood_grain.png, snow_grain.png, paper.png, bark.png, stone.png (greyscale, tileable)."""
import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.paths import TEX  # noqa: E402


def _hash(x, y, s):
    v = np.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453
    return v - np.floor(v)


def value_noise(x, y, s=0, period=None):
    """smooth value noise; period makes it tile"""
    i, j = np.floor(x), np.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    w = (lambda a: np.mod(a, period)) if period else (lambda a: a)
    a, b = _hash(w(i), w(j), s), _hash(w(i + 1), w(j), s)
    c, d = _hash(w(i), w(j + 1), s), _hash(w(i + 1), w(j + 1), s)
    return (a * (1 - f) + b * f) * (1 - g) + (c * (1 - f) + d * f) * g


def fbm(x, y, s=0, octaves=5, period=None):
    t, n = 0.0, 0.0
    for k in range(octaves):
        p = None if period is None else period * 2 ** k
        t = t + value_noise(x * 2 ** k, y * 2 ** k, s + k, p) * .5 ** k
        n += .5 ** k
    return t / n


def grid(size, cells):
    y, x = np.mgrid[0:size, 0:size].astype(np.float64) / size * cells
    return x, y


def save(a, name):
    os.makedirs(TEX, exist_ok=True)
    a = (a - a.min()) / max(1e-9, a.max() - a.min())
    Image.fromarray((a * 255 + .5).astype(np.uint8)).save(os.path.join(TEX, name))
    print("wrote", os.path.join(TEX, name))


def wood(size):
    x, y = grid(size, 8)
    warp = fbm(x * .5, y * .5, 3, 4, 4) * 3.0
    rings = np.sin((y * 6 + warp * 4) * np.pi) * .5 + .5
    fibres = fbm(x * 6, y * .4, 7, 4, 48)
    return rings * .65 + fibres * .35


def snow(size):
    x, y = grid(size, 16)
    return fbm(x, y, 11, 6, 16) * .7 + value_noise(x * 12, y * 12, 5, 192) * .3


def paper(size):
    x, y = grid(size, 32)
    return fbm(x, y, 21, 5, 32) * .5 + value_noise(x * 8, y * 8, 2, 256) * .5


def bark(size):
    x, y = grid(size, 8)
    v = fbm(x * 3, y * .35, 31, 5, 24)
    return 1 - np.abs(2 * v - 1) ** .6


def stone(size):
    x, y = grid(size, 6)
    return fbm(x, y, 41, 6, 6) * .8 + fbm(x * 9, y * 9, 43, 3, 54) * .2


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--force", action="store_true")
    o = ap.parse_args()
    for name, fn in (("wood_grain.png", wood), ("snow_grain.png", snow), ("paper.png", paper), ("bark.png", bark), ("stone.png", stone)):
        if o.force or not os.path.exists(os.path.join(TEX, name)):
            save(fn(o.size), name)
