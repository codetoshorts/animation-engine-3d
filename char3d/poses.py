"""Poses and faces as plain data (no Blender). A pose only writes what changes from BASE.

Units: the character's own space, about 4 units tall, front = -Y, floor = z 0.
SIDES: *_R is the character's REAL right hand/foot (his right, at -X), *_L his real left (+X). Seen from the front,
his right is on the LEFT of the picture.

hips     p=(x, y, z), r=(pitch, roll, yaw)      torso, head: (pitch, roll, yaw) degrees; + pitch = lean forward
hand_*   p = wrist position from the torso, dir = where the fingers point, palm = where the palm faces,
         shape = open | relaxed | fist | point | thumb, elbow = which way the elbow goes
foot_*   p = position on the floor, r = (pitch, roll, yaw)
mouth    {shape: weight}, shapes in MOUTHS        neck: stretches the head up (use it in big screams)
eye_*    yaw, pitch (deg), open 0..1.25, tilt (deg, + = angry), low 0..1 (lower lid), small 0..1 (scared pupil)
brow_*   up, tilt (+ = angry)
"""
import copy
import math

#            w = half width, t / b = height above / below, curve (+ smile), x y = offset, jaw, teeth, tongue, lip = lip radius,
#            nt nb = squareness of the top / bottom edge, wave = wobbly line
MOUTHS = dict(
    neutral=dict(w=.24, t=.005, b=.005, curve=.55, y=.02),
    smile=dict(w=.40, t=.005, b=.005, curve=.62, y=.03),
    grin=dict(w=.50, t=.035, b=.40, curve=.30, y=.045, jaw=.05, teeth=.125, tongue=.13, nb=1.9),
    shout=dict(w=.62, t=.11, b=.70, curve=.46, y=-.045, jaw=.32, teeth=.13, tongue=.20, nb=1.95, nt=3.2),
    scared=dict(w=.56, t=.19, b=.60, curve=-.10, y=-.01, jaw=.32, teeth=.13, tongue=.17, nb=2.4, nt=2.5),
    pout=dict(w=.17, t=.005, b=.005, curve=-2.6, x=.05, lip=.034),
    dizzy=dict(w=.30, t=.03, b=.12, curve=.05, wave=.055, teeth=.05, tongue=.10),
    # talking (char3d/lips.py uses these five)
    A=dict(w=.30, t=.05, b=.33, curve=.05, jaw=.08, teeth=.09, tongue=.11),
    E=dict(w=.40, t=.04, b=.13, curve=.18, teeth=.10, tongue=.06),
    O=dict(w=.18, t=.13, b=.20, curve=0, jaw=.05, tongue=.06),
    FV=dict(w=.25, t=.055, b=.06, curve=.05, teeth=.13, lip=.022),
    MBP=dict(w=.25, t=.004, b=.004, curve=.05, lip=.030))


def both(**k):
    return dict(eye_R=dict(k), eye_L=dict(k))


def brows(up, tilt=0.):
    return dict(brow_R=dict(up=up, tilt=tilt), brow_L=dict(up=up, tilt=tilt))


def hand(side, p, d, palm=(0, -1, 0), shape="open", elbow=(.5, .3, -1)):
    """write it for the left hand (+X); the right hand is mirrored"""
    s = 1 if side == "L" else -1
    return dict(p=(p[0] * s, p[1], p[2]), dir=(d[0] * s, d[1], d[2]), palm=(palm[0] * s, palm[1], palm[2]), shape=shape, elbow=(elbow[0] * s, elbow[1], elbow[2]))


def hands(*a, **k):
    return dict(hand_R=hand("R", *a, **k), hand_L=hand("L", *a, **k))


def feet(p, r=(0, 0, 14)):
    return dict(foot_R=dict(p=(-p[0], p[1], p[2]), r=(r[0], -r[1], -r[2])), foot_L=dict(p=p, r=r))


REST = hands((.98, -.16, .02), (.25, -.15, -1), (-.8, .5, 0), "relaxed", (.5, .6, -.2))
BASE = dict(hips=dict(p=(0, 0, 1.12), r=(0, 0, 0)), torso=(0, 0, 0), head=(0, 0, 0), neck=0., mouth=dict(smile=1.),
            eye_R=dict(), eye_L=dict(), brow_R=dict(), brow_L=dict(), **REST, **feet((.36, 0, 0)))

FACES = dict(
    neutral=dict(),
    happy=dict(mouth=dict(grin=1.), **both(open=1.0, low=.15), **brows(.08, -8)),
    proud=dict(mouth=dict(grin=1.), **both(open=.80, tilt=-5, low=.12), **brows(.07, -8)),
    shout=dict(mouth=dict(shout=1.), neck=.12, **both(open=1.12, small=.12, low=.10), **brows(.12, -10)),
    scared=dict(mouth=dict(scared=1.), neck=.16, **both(open=1.25, small=1.), **brows(.10, -22)),
    joy=dict(mouth=dict(grin=1.2), **both(open=0., low=.9), **brows(.13, -14)),                  # closed happy eyes
    focus=dict(mouth=dict(pout=.35, smile=.4), **both(open=.72, tilt=9, low=.2), **brows(-.05, 14)),
    sly=dict(mouth=dict(smile=.75), eye_R=dict(open=.66, low=.22), eye_L=dict(open=.92, low=.12), brow_R=dict(up=-.05, tilt=8), brow_L=dict(up=.12, tilt=-12)),
    offended=dict(mouth=dict(pout=1.), **both(open=.56, tilt=14, low=.25), **brows(-.05, 22)),
    dizzy=dict(mouth=dict(dizzy=1.), eye_R=dict(open=1.05, yaw=6, pitch=6), eye_L=dict(open=.62, yaw=-3, pitch=-5, tilt=-8), brow_R=dict(up=.08, tilt=-14), brow_L=dict(up=-.02, tilt=-20)))

BODIES = dict(
    stand=dict(),
    wave=dict(torso=(0, 3, 0), hand_R=hand("R", (1.62, -.50, 1.42), (.22, -.12, 1), shape="open", elbow=(.8, .2, -1)), hand_L=hand("L", (.80, -.20, .28), (-.75, -.3, -.5), (-.3, .9, 0), "fist", (1, .15, 0))),
    crouch=dict(hips=dict(p=(0, .18, .74), r=(10, 0, 0)), torso=(20, 0, 0), **hands((.95, .62, .30), (.2, .7, -.5), (0, -.3, -1), "fist", (.6, .6, 0)), **feet((.42, 0, 0))),
    stretch=dict(torso=(-8, 0, 0), **hands((1.15, -.15, 2.25), (.25, -.05, 1), (-.1, -1, 0), "open", (1, .1, -.5)), **feet((.24, .28, -.05), (52, 0, 5))),
    tuck=dict(torso=(16, 0, 0), **hands((.98, -.85, .62), (-.3, -.6, -.5), (-.9, .3, 0), "fist", (1, .3, -.3)), **feet((.44, -.95, .22), (-15, 0, 10))),
    dive=dict(torso=(-4, 0, 0), **hands((.72, .04, -.30), (-.10, .03, -1), (-1, .1, 0), "fist", (.6, .3, 0)), **feet((.27, .47, .10), (72, 0, 4))),
    star=dict(torso=(-10, 0, 0), **hands((1.72, -.25, 1.85), (.35, -.1, 1), (-.1, -1, 0), "open", (1, .1, -.7)), **feet((.62, .02, .10), (24, 0, 22))),
    land=dict(hips=dict(p=(0, .10, .66), r=(6, 0, 0)), torso=(12, 0, 0), **hands((1.42, -.10, .75), (.95, -.1, .15), (0, -.9, -.4), "open", (.2, .5, -.6)), **feet((.52, 0, 0), (0, 0, 20))),
    cheer=dict(torso=(-6, 0, 0), **hands((1.72, -.20, 2.12), (.42, 0, 1), (-.1, -1, 0), "fist", (.4, .1, -.4)), **feet((.48, 0, 0), (0, 0, 20))),
    shy=dict(torso=(4, 0, 0), head=(6, 8, 0), **hands((.42, -.80, .55), (-.4, -.3, .8), (-.5, -.5, 0), "relaxed", (1, .2, -.5))),
    shrug=dict(torso=(-2, 0, 0), head=(0, 10, 0), **hands((1.38, -.42, .72), (.7, -.4, .25), (0, -.4, 1), "open", (.4, .4, -1))),
    point=dict(torso=(0, 0, -8), hand_R=hand("R", (1.30, -1.05, 1.05), (.35, -1, .15), (0, 0, -1), "point", (.8, .3, -.6)), hand_L=hand("L", (.80, -.20, .28), (-.75, -.3, -.5), (-.3, .9, 0), "fist", (1, .15, 0))),
    think=dict(torso=(3, 0, 0), head=(4, 9, 0), hand_R=hand("R", (.30, -1.02, .92), (-.2, -.1, 1), (-.4, .9, 0), "point", (1, -.2, -.8)), hand_L=hand("L", (.55, -.72, .36), (-1, -.1, .1), (0, .9, -.2), "fist", (1, .1, -.6))))


def over(a, b):
    """b on top of a. Dictionaries merge, except the mouth, which is replaced"""
    a = copy.deepcopy(a)
    for k, v in b.items():
        a[k] = {**a[k], **v} if isinstance(v, dict) and isinstance(a.get(k), dict) and k != "mouth" else copy.deepcopy(v)
    return a


def pose(name="stand", **changes):
    """pose("star+shout"), pose("scared"), pose("wave+proud", head=(0, 5, 0))"""
    p = BASE
    for n in name.split("+"):
        if n not in BODIES and n not in FACES:
            raise SystemExit(f"no pose or face called {n!r}. Bodies: {', '.join(BODIES)}. Faces: {', '.join(FACES)}")
        p = over(over(p, BODIES.get(n, {})), FACES.get(n, {}))
    return over(p, changes)


def mix(a, b, t):
    """from pose a (t=0) to pose b (t=1); t may leave 0..1 to anticipate or overshoot"""
    if isinstance(a, dict) or isinstance(b, dict):
        a, b, o = a or {}, b or {}, {}
        for k in {**a, **b}:
            x, y = a.get(k), b.get(k)
            d = 1. if k == "open" else 0.
            if x is None and isinstance(y, (int, float)):
                x = d
            if y is None and isinstance(x, (int, float)):
                y = d
            o[k] = mix(x, y, t) if x is not None and y is not None else (y if x is None else x)
        return o
    if isinstance(a, str):
        return a if t < .5 else b
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


# not everything moves at once: the head and the hands follow the body a few frames later (seconds)
DELAY = {"hips": 0., "torso": 1 / 30, "foot_R": 0., "foot_L": 0., "head": 2 / 30, "neck": 2 / 30, "hand_R": 3 / 30, "hand_L": 3 / 30}


def _step(u, h):
    """reaches the pose quickly, overshoots a little and settles"""
    k = min(1, .42 / h)
    u = min(1, u / k)
    return u * u * (3 - 2 * u) + (.10 if h < .5 else .05) * math.sin(math.pi * u) * u * u


def at(keys, t):
    """keys = [(seconds, pose), ...] sorted -> the pose at time t, with each part arriving at its own moment"""
    def one(s):
        if s <= keys[0][0]:
            return keys[0][1]
        if s >= keys[-1][0]:
            return keys[-1][1]
        i = max(j for j in range(len(keys)) if keys[j][0] <= s)
        (a, x), (b, y) = keys[i], keys[i + 1]
        return mix(x, y, _step((s - a) / (b - a), b - a))
    seen, out = {}, {}
    for k in keys[0][1]:
        d = DELAY.get(k, 0.)
        if d not in seen:
            seen[d] = one(t - d)
        out[k] = seen[d][k]
    return copy.deepcopy(out)
