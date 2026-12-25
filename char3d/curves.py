"""Curves used by the motion code. numpy only, so a whole shot can be computed and checked in milliseconds without Blender."""
import numpy as np


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    """0 before a, 1 after b, smooth in between"""
    return smooth((np.asarray(t, float) - a) / (b - a))


def _hermite(x, y, m, q):
    i = np.clip(np.searchsorted(x, q, "right") - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    u = np.clip((q - x[i]) / h, 0, 1)
    return ((2 * u ** 3 - 3 * u * u + 1) * y[i] + (u ** 3 - 2 * u * u + u) * h * m[i]
            + (-2 * u ** 3 + 3 * u * u) * y[i + 1] + (u ** 3 - u * u) * h * m[i + 1])


def pchip(x, y, q):
    """curve through the keys that never overshoots them (good for angles, lenses, amounts)"""
    x, y, q = np.asarray(x, float), np.asarray(y, float), np.asarray(q, float)
    if len(x) == 1:
        return np.full(q.shape, y[0])
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros(len(x))
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    return _hermite(x, y, m, q)


def catmull(x, Y, q):
    """rounded curve through 3D points (good for camera paths); starts and ends at rest"""
    x, Y, q = np.asarray(x, float), np.asarray(Y, float), np.asarray(q, float)
    if len(x) == 1:
        return np.repeat(Y, len(q), 0)
    h = np.diff(x)
    d = np.diff(Y, axis=0) / h[:, None]
    m = np.zeros_like(Y)
    for i in range(1, len(x) - 1):
        m[i] = (d[i - 1] * h[i] + d[i] * h[i - 1]) / (h[i] + h[i - 1])
    return np.stack([_hermite(x, Y[:, k], m[:, k], q) for k in range(Y.shape[1])], 1)


def gauss(a, s):
    """smooth a track over time; s in frames"""
    if s <= 0:
        return np.array(a, float)
    r = int(3 * s + 1)
    k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    a = np.asarray(a, float)
    p = np.pad(a.reshape(len(a), -1), ((r, r), (0, 0)), "edge")
    return np.stack([np.convolve(p[:, i], k, "valid") for i in range(p.shape[1])], 1).reshape(a.shape)


def noise(t, f, seed=0.):
    """slow organic wobble around 0 (three sines), about -1..1"""
    t = np.asarray(t, float)
    return (np.sin(2 * np.pi * f * t + seed) + .6 * np.sin(2 * np.pi * f * 1.73 * t + 2.1 * seed) + .4 * np.sin(2 * np.pi * f * 2.61 * t + .7 * seed)) / 2


def spring(x, fps, freq=1.5, damp=.5):
    """a value that chases x with inertia: arrives late, overshoots a little, settles"""
    x = np.asarray(x, float)
    y, p, v = np.zeros_like(x), x[0], x[0] * 0.
    k, h = 2 * np.pi * freq, 1 / fps / 8
    for i in range(len(x)):
        for _ in range(8):
            v = v + (k * k * (x[i] - p) - 2 * damp * k * v) * h
            p = p + v * h
        y[i] = p
    return y


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def rot(axis, deg):
    """(N,3,3) rotation matrices around 'x', 'y' or 'z' for N angles in degrees"""
    a = np.radians(np.atleast_1d(np.asarray(deg, float)))
    c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    M = {"x": [o, z, z, z, c, -s, z, s, c], "y": [c, z, s, z, o, z, -s, z, c], "z": [c, -s, z, s, c, z, z, z, o]}[axis]
    return np.stack(M, 1).reshape(-1, 3, 3)
