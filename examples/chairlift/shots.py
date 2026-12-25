"""Chairlift example: 3 shots of line 1. Built and animated by engine/bl_render.py.

    python3 -m engine.render examples/chairlift --preview --shots 1       (one shot, 432x768, 12 samples)

Each @build(k) returns {"cam": camera, ...}; each @animate(k) returns step(f) with f = frame inside the shot."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector  # noqa: E402

from engine.shots import build, animate  # noqa: E402
from engine import scene as S, detail as DT, anim as A  # noqa: E402
from engine.anim import E, kv, bounce, hit, put, cam, face, pose, prepare, seat  # noqa: E402
import world as W  # noqa: E402

PLAN = [None]


def setup(plan):
    PLAN[0] = plan


def word(w, k, end=False):
    """frame (inside shot k) where word w starts"""
    return PLAN[0].at_word(w, shot=k, end=end)


# ------------------------------------------------------------------ 1: hook — camera rides with the chair, the sign slides past
S1 = .6


@build(1)
def b1():
    cam_ = S.camera(W.LW(S1, (.02, -2.62, .82)), W.LW(S1, (-.06, .2, .70)), 25, 4.0, W.LW(S1, (0, -.3, .7)))
    D = W.station(cam_, (S1,))
    D["me"], D["skis"] = W.rider("skier_sit_reach", D["chairs"][0], cam_)
    D["motes"] = DT.motes(cam_, 90)
    return D


V1 = .036       # metres of track per frame: half a screen of sweep in the first second


@animate(1)
def a1(D, n):
    C = D["chairs"][0]
    me = seat(D["me"], C["swing"], .55, D["skis"])
    prepare(D["cam"])
    reach = word("chairlift", 1)

    def step(f):
        s = S1 + V1 * f
        W.put_chair(C, s, .02 * math.sin(f * .17) + bounce(f, reach, .035, 11, 9))
        put(C["root"])
        put(C["swing"])
        z = .16 * E(f, 0, n)
        cam(W.LW(s, (.02 + .10 * E(f, 0, n), -2.62 + .9 * z, .82 + .04 * z)), W.LW(s, (-.06 + .05 * z, .2, .70 + .24 * z)), 25,
            W.LW(s, (0, -.3, .7)), .012 * math.sin(f * .15), f, .004)
        face(me, "skier_sit_reach" if f < reach + 4 else "skier_sit_shock")
        pose(me, .03 * math.sin(f * .35) + .10 * hit(f, reach - 2, 1, 2, 2), 0, 1, 1 + .05 * bounce(f, reach, 1, 8, 6),
             ski=(.02 * math.sin(f * .33), 0, .05 * math.sin(f * .27) + .12 * hit(f, reach + 1, 1, 2, 6)))
        for i, (o, p0) in enumerate(D["motes"]):
            put(o, (p0[0] + .002 * f * math.sin(i), p0[1], p0[2] - .004 * f))
    return step


# ------------------------------------------------------------------ 2: the operator on the deck points; the chair crosses behind
@build(2)
def b2():
    from engine import cards
    z = float(W.ground(-5.6, -4.6))
    cam_ = S.camera((-6.2, -5.4, z + 1.15), (-3.0, -1.2, z + 1.3), 30, 4.0, (-3.4, -1.6, z + 1.2))
    D = W.station(cam_, (-1.6,))
    D["op"] = cards.card("operator_stand", (-3.2, -1.7, -.02), 1.9, cam_, py=0.10)
    D["me"], D["skis"] = W.rider("skier_sit_shock", D["chairs"][0], cam_)
    return D


@animate(2)
def a2(D, n):
    C = D["chairs"][0]
    me = seat(D["me"], C["swing"], .55, D["skis"])
    prepare(D["cam"])
    c0 = Vector(D["cam"].location)

    def step(f):
        s = -1.6 + .045 * f
        W.put_chair(C, s, .03 * math.sin(f * .2))
        put(C["root"])
        put(C["swing"])
        face(D["op"], "operator_stand" if f < 4 else "operator_point")
        pose(D["op"], 0, 0, 1, 1 + .04 * hit(f, 4, 1, 1.5, 3))
        cam(c0 + Vector((.02 * f, .01 * f, 0)), (-3.0, -1.2 + .02 * f, float(W.ground(-5.6, -4.6)) + 1.3), 30, (-3.2, -1.7, 1.0), 0, f, .004)
    return step


# ------------------------------------------------------------------ 3: overhead, turning with the bull wheel (hardest shot of the three)
@build(3)
def b3():
    s = 1.05 * W.R
    p, fw = W.track(s)
    u = Vector((p.x, p.y, 0)).normalized()
    cam_ = S.camera(p + fw * 1.75 + u * .62 + Vector((0, 0, 3.15)), p + fw * .22 - u * .22 + Vector((0, 0, .30)), 24, 4.0, p + Vector((0, 0, .7)))
    D = W.station(cam_, (s,), firs=False)
    D["me"], D["skis"] = W.rider("skier_sit_shock", D["chairs"][0], cam_)
    D["s0"] = s
    return D


@animate(3)
def a3(D, n):
    C = D["chairs"][0]
    me = seat(D["me"], C["swing"], .55, D["skis"])
    prepare(D["cam"])
    turn = word("turning", 3)

    def step(f):
        s = D["s0"] + .04 * f
        W.put_chair(C, s, .05 * math.sin(f * .21))
        put(C["root"])
        put(C["swing"])
        p, fw = W.track(s)
        u = Vector((p.x, p.y, 0)).normalized()
        k = E(f, turn - 4, n, "io")
        cam(p + fw * (1.75 - .4 * k) + u * .62 + Vector((0, 0, 3.15 + .5 * k)), p + fw * .22 - u * .22 + Vector((0, 0, .30)), 24, p + Vector((0, 0, .7)), 0, f, .003)
        pose(me, .06 * math.sin(f * .4), 0, 1, 1, ski=(0, 0, .42 * E(f, turn, turn + 8, "o")))   # boots swing open on "turning"
    return step
