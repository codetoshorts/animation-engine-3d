"""Animation engine. Each shot is a function step(f) that places things for frame f. bake() calls it for every
frame and writes LINEAR keys for location/rotation/scale (so Blender's motion blur is real). Discrete things
(card faces, visibility, tints, lens, focus) are queued with do() and applied right before each frame renders.

Easing and motion helpers (frames are numbers, a..b are frames):
    ease(t, k)      k: "io" smooth, "o" ease-out, "i" ease-in, "l" linear, "q" quintic
    E(f, a, b, k)   0..1 between frames a and b ("back" overshoots)
    kv(f, keys)     value between keys [(frame, number or tuple), ...]
    bounce(f, t0)   damped wobble after t0          hit(f, t0)  short bump around t0
    fall(f, t0, h)  height: falls with gravity, lands on t0, bounces    flap(f, a)  a flap that drops and rebounds
    hop(f)          hopping walk -> (distance, height, sway)            arc(a, b, t, h)  point on a jump arc
"""
import math
import random
import bpy
from mathutils import Vector, Matrix

from .rig import world_matrix, reparent
from . import cards as CARDS

TAU = 2 * math.pi
G90 = math.pi / 2


def ease(t, k="io"):
    t = max(0., min(1., t))
    return {"io": t * t * (3 - 2 * t), "o": 1 - (1 - t) ** 3, "i": t ** 2, "l": t, "q": t ** 3 * (t * (t * 6 - 15) + 10)}[k]


def E(f, a, b, k="io"):
    if b <= a:
        return 1.0 if f >= b else 0.0
    t = max(0., min(1., (f - a) / (b - a)))
    if k == "back":
        c = 1.9
        return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2 if t > 0 else 0.
    return ease(t, k)


def bounce(f, t0, amp=1., per=8., dec=7.):
    t = f - t0
    return 0. if t <= 0 else amp * math.exp(-t / dec) * math.sin(TAU * t / per)


def hit(f, t0, amp=1., rise=2., fall_=6.):
    t = f - t0
    return amp * math.exp(-(t / (rise if t < 0 else fall_)) ** 2)


def kv(f, K, k="q"):
    """value between keys [(f, number or tuple), ...]"""
    if f <= K[0][0]:
        return K[0][1]
    if f >= K[-1][0]:
        return K[-1][1]
    i = next(j for j in range(len(K) - 1) if K[j][0] <= f < K[j + 1][0])
    (a, u), (b, v) = K[i], K[i + 1]
    e = ease((f - a) / (b - a), k)
    if isinstance(u, (tuple, list, Vector)):
        return tuple(x + (y - x) * e for x, y in zip(u, v))
    return u + (v - u) * e


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def arc(a, b, t, h):
    q = lerp(a, b, t)
    return (q[0], q[1], q[2] + h * 4 * t * (1 - t))


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def fall(f, t0, h, dur=8, rebound=.10, per=7.):
    """height above ground: falls with gravity, touches at t0 and bounces two or three times"""
    if f < t0:
        u = max(0., (f - (t0 - dur)) / dur)
        return h * (1 - u * u)
    t = f - t0
    return rebound * math.exp(-t / 5.5) * abs(math.sin(math.pi * t / per))


def flap(f, a, d=5):
    """a flap that drops: accelerates, hits at a+d and rebounds"""
    t = (f - a) / d
    if t <= 0:
        return 0.
    if t < 1:
        return t * t
    return 1 - .16 * math.exp(-(f - a - d) / 4.) * abs(math.sin(math.pi * (f - a - d) / 5.))


def hop(f, per=8, step=.3, h=.07, phase=0.):
    """hopping walk -> (distance, height, sway)"""
    q = f / per + phase
    n = math.floor(q)
    v = max(0., (q - n - .25) / .75)
    return step * (n + ease(v)), h * math.sin(math.pi * v), (.09 if n % 2 else -.09) * math.sin(math.pi * v)


# ------------------------------------------------------------------ registry
class _State:
    pass


R = _State()


def clear():
    R.moved = {}
    R.queue = []
    R.cards = []
    R.pose = {}
    R.cam = None
    R.prev = None
    R.pivot = {}
    R.skis = {}
    R.euler = {}
    R.still = False


clear()


def reg(*objs):
    for o in objs:
        R.moved[o.name] = o


def put(o, loc=None, rot=None, s=None):
    """place an object this frame (it gets keys)"""
    if loc is not None:
        o.location = loc
    if rot is not None:
        o.rotation_euler = rot
    if s is not None:
        o.scale = (s,) * 3 if isinstance(s, (int, float)) else s
    reg(o)


def do(fn):
    """queue a discrete change for this frame"""
    R.queue.append(fn)


def face(o, key):
    do(lambda: CARDS.swap(o, key))


def faces(o, f, K):
    """K = [(frame, card key), ...]: the last one whose frame <= f"""
    face(o, [k for t, k in K if f >= t][-1])


def show(o, on):
    do(lambda: [setattr(q, "hide_render", not on) for q in [o] + list(o.children_recursive)])


def tint(o, c):
    def g():
        o["tint"] = (*c, 1.0)
        o.update_tag()
    do(g)


def prepare(cam, still=False):
    """call at the start of every shot's animate(): takes the track constraints off the cards and remembers where they
    are (cards are then turned to the camera by hand each frame, so they get keys). still = no breathing."""
    R.cam = cam
    R.prev = None
    R.cards = []
    R.still = still
    for o in list(bpy.context.scene.objects):
        if CARDS.is_card(o):
            c = next((c for c in o.constraints if c.type in ('LOCKED_TRACK', 'TRACK_TO')), None)
            if c:
                full = c.type == 'TRACK_TO'
                o.constraints.remove(c)
                R.cards.append((o, tuple(o.location), random.Random(o.name).uniform(0, 6.3), full))


def seat(card_obj, seat_obj, hip_height, skis=()):
    """hang a card on a moving seat (they swing together); the card pivots at hip_height (m above its feet).
    skis: objects that follow the boots"""
    reparent(card_obj, seat_obj)
    R.pivot[card_obj.name] = hip_height
    for e in skis:
        reparent(e, seat_obj)
    R.skis[card_obj.name] = [(e, tuple(e.location), tuple(e.rotation_euler)) for e in skis]
    return card_obj


def pose(o, turn=0., dz=0., sx=1., sz=1., loc=None, d=(0, 0, 0), ski=(0, 0, 0)):
    """card pose this frame. turn: lean (rad) around the hip pivot. sx/sz: squash & stretch. d: offset from its place
    (parent axes). ski: extra ski rotation (x, y, spread)"""
    R.pose[o.name] = (turn, dz, sx, sz, loc, d, ski)


def _cards(f):
    cp = R.cam.matrix_world.translation if R.cam.parent else R.cam.location
    for o, l0, ph, full in R.cards:
        turn, dz, sx, sz, loc, dd, eq = R.pose.get(o.name, (0, 0, 1, 1, None, (0, 0, 0), (0, 0, 0)))
        l = Vector(loc or l0) + Vector(dd)
        l.z += dz
        q = 0 if R.still else 1
        r = .008 * math.sin(f * .20 + ph) * q          # breathing
        sc = (sx * (1 - r * .6), 1, sz * (1 + r))
        m = world_matrix(o.parent) if o.parent else Matrix.Identity(4)
        d = m.to_3x3().inverted() @ (Vector(cp) - m @ l)
        g = turn + .012 * math.sin(f * .115 + ph) * q
        B = d.to_track_quat('-Y', 'Z').to_matrix() if full else Matrix.Rotation(math.atan2(d.y, d.x) + G90, 3, 'Z')
        M_ = B @ Matrix.Rotation(g, 3, 'Y')
        h = R.pivot.get(o.name, 0)
        if h:
            l = l + B @ Vector((0, 0, h)) - M_ @ Vector((0, 0, h * sc[2]))
        e = M_.to_euler('XYZ', R.euler[o.name]) if o.name in R.euler else M_.to_euler()
        R.euler[o.name] = e.copy()
        o.location = l
        o.scale = sc
        o.rotation_euler = e
        reg(o)
        D = l - Vector(loc or l0)
        for i, (k, kl, kr) in enumerate(R.skis.get(o.name, [])):
            put(k, Vector(kl) + D, (kr[0] + eq[0], kr[1] + eq[1], kr[2] + (eq[2] if i else -eq[2])))


WHIP = {"left": (1, 0), "right": (-1, 0), "up": (0, 1), "down": (0, -1)}


def whip(f, n, enter, leave, a=.60, d=5):
    """whip-pan in/out at the cut: returns (yaw, pitch) offsets for cam(lat=...)"""
    y = x = 0.
    if leave and f > n - d:
        e = a * ((f - (n - d)) / d) ** 2
        y += WHIP[leave][0] * e
        x += WHIP[leave][1] * e
    if enter and f < d:
        e = -a * (1 - f / d) ** 2
        y += WHIP[enter][0] * e
        x += WHIP[enter][1] * e
    return y, x


def cam(pos, look, lens=None, focus=None, roll=0., f=0, shake=.005, lat=(0, 0)):
    """camera this frame: position, look-at point, lens (mm), focus point, roll, tiny hand-held shake"""
    c = R.cam
    pos = Vector(pos) + Vector((math.sin(f * .13), math.sin(f * .17 + 1), math.sin(f * .11 + 2))) * shake
    m = (Vector(look) - pos).to_track_quat('-Z', 'Y').to_matrix()
    m = Matrix.Rotation(lat[0], 3, 'Z') @ m @ Matrix.Rotation(lat[1], 3, 'X') @ Matrix.Rotation(roll, 3, 'Z')
    e = m.to_euler('XYZ', R.prev) if R.prev else m.to_euler()
    R.prev = e.copy()
    put(c, pos, e)
    d = (Vector(focus if focus is not None else look) - pos).length

    def g():
        if lens:
            c.data.lens = lens
        c.data.dof.focus_distance = d
    do(g)


def bake(step, a, b):
    """run step(f) for frames a-1..b and key everything that moved. Returns {frame: [discrete changes]}"""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    R.prev = None
    R.euler = {}
    D = {}
    for f in range(a - 1, b + 1):
        R.queue = []
        R.moved = {}
        step(f)
        if R.cam is not None:
            _cards(f)
        D[f] = R.queue
        for o in R.moved.values():
            for ch in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(ch, frame=f)
    return D
