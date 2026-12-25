"""Chairlift top station (trimmed from the full 16-shot short): yellow bull wheel, red double chairs, wooden unload
platform with a ramp, a pylon, snowy slope and firs. Metres, Z up.

Chairs arrive at x = -R going up +Y, turn around the bull wheel (centre at the origin) and leave at x = +R downhill (-Y).
track(s): s < 0 arriving; 0..pi*R turning; more = leaving. In chair space, -Y is where the rider faces."""
import math

import numpy as np
from mathutils import Vector, Matrix

from engine import scene as S, materials as MAT, detail as DT, rig, cards

R, ZC, SEAT = 1.9, 3.05, 2.35          # bull wheel radius, cable height, cable-to-seat drop
PIR = math.pi * R


def _sp(x, k):
    return k * np.logaddexp(0, np.asarray(x, float) / k)


def cable_z(y):
    y = np.asarray(y, float)
    return ZC - .30 * _sp(-8 - y, 1.6) + .05 * _sp(-20 - y, 4)


def ground(x, y):
    """terrain: flat top, slope down towards -Y, gentle bumps"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = -.36 * _sp(-7.6 - y, 1.2) - .10 * _sp(np.abs(x) - 9, 2) + .16 * _sp(y - 10, 2)
    rng = np.sin(x * .7 + 1.3) * np.cos(y * .5) * .06 + np.sin(x * 2.1) * np.sin(y * 1.7) * .02
    return z + rng * (1 - np.exp(-((x / 3.5) ** 2 + ((y - 1) / 4) ** 2)))


def track(s):
    if s < 0:
        p, f = (-R, s), (0., 1.)
    elif s <= PIR:
        t = s / R
        p, f = (-R * math.cos(t), R * math.sin(t)), (math.sin(t), math.cos(t))
    else:
        p, f = (R, -(s - PIR)), (0., -1.)
    return Vector((p[0], p[1], float(cable_z(p[1])) - SEAT)), Vector((f[0], f[1], 0))


def heading(f):
    return math.atan2(f[0], -f[1])


def LW(s, q):
    """point in chair space -> world"""
    p, f = track(s)
    return p + Matrix.Rotation(heading(f), 3, 'Z') @ Vector(q)


# ------------------------------------------------------------------ pieces
RED, YELLOW = "#d3222e", "#e8ac22"


def chair(s, name="chair"):
    """double chair hanging from the cable. Returns {"root", "swing", "seat", "s"}"""
    root = S.empty(name)
    swing = S.empty(name + "_swing", (0, 0, 0), root)
    red = MAT.lacquer("AE_ChairRed", RED)
    steel = MAT.metal()
    S.cyl(name + "_hanger", (0, .05, SEAT), (0, .05, .55), .03, steel, swing)
    S.tube(name + "_arm", [(0, .05, .55), (0, .22, .35), (0, .28, .10)], .028, steel, swing)
    S.box(name + "_seat", -.62, .62, -.28, .22, .06, .14, red, swing, .02)
    S.box(name + "_back", -.62, .62, .20, .28, .14, .66, red, swing, .02)
    S.tube(name + "_bar", [(-.6, .10, 1.05), (-.6, -.30, .95), (.6, -.30, .95), (.6, .10, 1.05)], .02, steel, swing, poly=True)
    seat = S.empty(name + "_seatpoint", (0, -.02, .14), swing)
    put_chair({"root": root, "swing": swing}, s)
    return {"root": root, "swing": swing, "seat": seat, "s": s}


def put_chair(C, s, sway=0.0):
    p, f = track(s)
    C["root"].location = p
    C["root"].rotation_euler = (0, 0, heading(f))
    C["swing"].rotation_euler = (sway, 0, 0)


def bull_wheel():
    yel = MAT.lacquer("AE_Yellow", YELLOW)
    steel = MAT.metal()
    w = S.empty("bullwheel", (0, 0, ZC))
    S.cyl("wheel_rim", (0, 0, -.08), (0, 0, .08), R + .08, yel, w, seg=64)
    S.cyl("wheel_hub", (0, 0, -.12), (0, 0, .30), .32, steel, w, seg=24)
    for k in range(8):
        a = k / 8 * math.tau
        S.cyl("spoke", (0, 0, 0), (math.cos(a) * R, math.sin(a) * R, 0), .05, yel, w, seg=10)
    S.box("tower", -.35, .35, .4, 1.2, -ZC, -.1, steel, w, .03)
    S.box("tower_head", -.6, .6, -.3, 1.3, .30, .70, MAT.lacquer("AE_Housing", "#3f4a5c"), w, .05)
    return w


def cable(y_end=-40):
    pts = [(-R, y, float(cable_z(y))) for y in np.linspace(y_end, 0, 30)]
    pts += [(-R * math.cos(t), R * math.sin(t), ZC) for t in np.linspace(0, math.pi, 24)[1:-1]]
    pts += [(R, y, float(cable_z(y))) for y in np.linspace(0, y_end, 30)]
    return S.tube("cable", pts, .022, MAT.metal("AE_Cable", "#2c2b33", .45), poly=True)


def platform():
    """wooden unload deck + ramp on the arrival side, a sign by the deck"""
    wood = MAT.wood("AE_Deck", "#a9774a")
    for i in range(14):
        y = -2.6 + i * .2
        S.box(f"board{i}", -3.6, -1.2, y, y + .185, -.10, -.02, wood, None, .006)
    S.box("ramp", -4.6, -3.6, -2.6, .2, -.45, -.08, MAT.snow("AE_RampSnow", .5), None, .04)
    post = MAT.wood("AE_Post", "#6b4a30")
    S.cyl("sign_post", (-3.5, -2.0, 0), (-3.5, -2.0, 1.9), .05, post)
    board = S.box("sign", -3.95, -3.05, -2.05, -1.98, 1.35, 1.85, MAT.lacquer("AE_SignBlue", "#2f62c0"), None, .01)
    S.text("sign_text", "UNLOAD\nHERE", .16, MAT.emission("AE_SignText", "#fbf6f0", 1.0), (-3.5, -2.06, 1.6), (math.pi / 2, 0, 0))
    return board


def pylon(y):
    steel = MAT.metal()
    z = float(cable_z(y))
    g = float(ground(-R, y))
    S.cyl("pylon", (0, y, g), (0, y, z + .3), .16, steel, seg=16)
    S.box("pylon_arm", -R - .3, R + .3, y - .08, y + .08, z + .20, z + .34, steel, None, .02)


def slope():
    col = lambda x, y: (np.full_like(x, .9), np.full_like(x, .9), np.full_like(x, .95))
    S.grid("snow", -40, 40, -60, 30, 120, 135, ground, MAT.snow(), col)


def forest_ring(seed=3):
    q = np.random.RandomState(seed)
    P = []
    while len(P) < 70:
        x, y = q.uniform(-38, 38), q.uniform(-58, 28)
        if abs(x) < 6 and -30 < y < 8:      # keep the lift line clear
            continue
        if math.hypot(x, y) < 7:
            continue
        P.append((x, y, float(ground(x, y)) - .1))
    DT.forest(P, seed=seed)


def station(cam, chairs=(0.6,), sway=0.0, firs=True):
    """the whole top station; chairs at track positions. Returns dict with "cam", "chairs" """
    slope()
    bull_wheel()
    cable()
    platform()
    for y in (-14, -30):
        pylon(y)
    if firs:
        forest_ring()
    C = [chair(s, f"chair{i}") for i, s in enumerate(chairs)]
    for c in C:
        put_chair(c, c["s"], sway)
    return {"cam": cam, "chairs": C}


def rider(key, C, cam, color="#e8323a"):
    """skier card sitting on chair C, with 3D skis that follow the boots"""
    feet = LW(C["s"], (0, -.30, .14 - .45))         # boots hang ~45 cm under the seat, a bit forward
    o = cards.card(key, feet, 1.55, cam, py=0.10)
    sk = rig.skis(feet, heading(track(C["s"])[1]), .13, color, .05)
    return o, sk
