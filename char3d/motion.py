"""The movement of one shot: where the hero is, how he turns, which pose, where he looks, and a one-take drone camera.
numpy only: motion.py in the shot folder can be computed and checked in milliseconds, before any render.

In PROJECT/motion.py:

    def motion(m):
        m.hero(path=[(0, 0, 0, 1)], arcs=[("jump", "land", (0, 0, 1), (4, 0, 1), 1.6)], heading=[(0, 0)], flip=[("jump", 0), ("land", 1)])
        m.poses([(0, "stand+happy"), ("jump-0.4", "crouch+focus"), ...])
        m.look([(0, "camera"), ("jump", "front"), ("land+0.3", "camera")])
        m.camera(offset=[(0, 1.4, -.8, 1.2), ...], lens=[(0, 18)], aim=[(0, .8)])
        m.sphere("lamp", (2, 1, 3), .4)          # things the camera must not fly through

Metres, Z up. The hero travels wherever you say; heading 0 = facing +X, 90 = facing +Y. Times: seconds, "beat" or "beat+0.2".
"""
import numpy as np

from . import poses as PO
from .curves import catmull, gauss, noise, pchip, ramp, rot, spring, unit

CENTRE_Z = 1.74               # body centre and head centre in character units (see build.py)
HEAD_Z = 3.16
UNITS_TALL = 4.10


class Motion:
    def __init__(s, shot):
        s.shot = shot
        s.fps, s.n = shot.fps, shot.n
        s.T = np.arange(s.n) / s.fps
        s.scale = float(shot.character.get("height_m", 1.0)) / UNITS_TALL
        s.obstacles, s.impacts, s._poses, s._look, s._cam = [], [], None, [(0., "front")], None
        s.tau = s.T.copy()
        o = np.ones(s.n)
        s.feet, s.squash, s.ground = np.zeros((s.n, 3)), o.copy(), o.copy()
        s.turns = dict(heading=0 * o, lean=0 * o, tilt=0 * o, flip=0 * o, twist=0 * o)

    # ------------------------------------------------------------ keys
    def t(s, x):
        return s.shot.time(x)

    def _keys(s, K, what):
        q = [(s.t(k[0]), *k[1:]) for k in K]
        for a, b, x, y in zip(q, q[1:], K, K[1:]):
            if b[0] <= a[0]:
                raise SystemExit(f"{what}: key {y[0]!r} ({b[0]:.2f} s) is not after {x[0]!r} ({a[0]:.2f} s). "
                                 "If this appeared after recording the voice, move that key: the word is said earlier or later than estimated")
        return q

    def track(s, K, what="track"):
        """[(time, value), ...] -> one value per frame"""
        if isinstance(K, (int, float)):
            return np.full(s.n, float(K))
        q = s._keys(K, what)
        return pchip([a for a, *_ in q], [b for _, b in q], s.T)

    def on(s, a, b, fade=.2):
        """1 between two times, 0 outside, soft edges"""
        a, b = s.t(a), s.t(b)
        return ramp(s.T, a - fade / 2, a + fade / 2) * (1 - ramp(s.T, b - fade / 2, b + fade / 2))

    # ------------------------------------------------------------ hero
    def clock(s, K):
        """speed of the world for slow motion: [(time, 1), (time, .1), ...]. world.py uses w.tau(f) for wind, smoke, crowds"""
        s.tau = np.cumsum(s.track(K, "clock")) / s.fps

    def hero(s, path=None, arcs=(), heading=0, lean=0, tilt=0, flip=0, twist=0, squash=1, ground=1, smooth=0.):
        """path: [(time, x, y, z), ...] of his feet.   arcs: [(t0, t1, from, to, height[, hang]), ...] real jumps on a parabola;
        hang 0..0.9 floats at the top. lean: + forward (deg). tilt: sideways. flip: whole forward somersaults (1 = one).
        twist: around his own body (deg). squash: 1 = normal, >1 longer and thinner (volume is kept).
        ground: 1 = he squashes against the floor, 0 = around his centre (in the air)."""
        P = np.zeros((s.n, 3))
        A = [(s.t(a[0]), s.t(a[1]), np.array(a[2], float), np.array(a[3], float), float(a[4]), float(a[5]) if len(a) > 5 else 0.) for a in arcs]
        if path:
            q = s._keys(path, "hero path")
            P = np.stack([pchip([k[0] for k in q], [k[i] for k in q], s.T) for i in (1, 2, 3)], 1)
        elif A:
            P[:] = A[0][2]
        if smooth:
            P = gauss(P, smooth)
        for i, (t0, t1, a, b, h, hang) in enumerate(A):
            u = np.clip((s.T - t0) / (t1 - t0), 0, 1)
            u = u + hang * np.sin(2 * np.pi * u) / (2 * np.pi)
            top = np.stack([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u + h * 4 * u * (1 - u)], 1)
            end = A[i + 1][0] if i + 1 < len(A) else (1e9 if not path else t1)
            w = (s.T >= t0) & (s.T <= end)
            P[w] = top[w]
        s.feet = P
        s.squash, s.ground = s.track(squash, "squash"), np.clip(s.track(ground, "ground"), 0, 1)
        s.turns = dict(heading=s.track(heading, "heading"), lean=s.track(lean, "lean"), tilt=s.track(tilt, "tilt"), flip=s.track(flip, "flip"), twist=s.track(twist, "twist"))

    def poses(s, K):
        """[(time, "body+face"), (time, "body+face", {changes}), ...]"""
        q = s._keys(K, "poses")
        s._poses = [(k[0], PO.pose(k[1], **(k[2] if len(k) > 2 else {}))) for k in q]

    def look(s, K):
        """[(time, target), ...]; target = "camera", "front" or a point (x, y, z). The eyes jump first, the head follows"""
        s._look = s._keys(K, "look")

    # ------------------------------------------------------------ camera
    def camera(s, offset, lens=((0, 24),), aim=((0, .6),), lag=.05, inertia=2.5, bank=.20, max_bank=20, shake=.006, up=((0, 0),), side=((0, 0),)):
        """One take, like a drone. offset: [(time, dx, dy, dz)] metres from his body centre to the camera, in world axes.
        lens: mm (35 mm film).  aim: 0 = body centre, 1 = head.  lag: the aim arrives this late (s).  inertia: smoothing in frames.
        bank: how much it leans into curves.  shake: metres.  up / side: deg, moves him down / left in the picture."""
        s._cam = dict(offset=offset, lens=lens, aim=aim, lag=lag, inertia=inertia, bank=bank, max_bank=max_bank, shake=shake, up=up, side=side, orbits=[])

    def orbit(s, K, fade=.6, centre=None):
        """circle around him (or a fixed point) from the first to the last key: [(time, angle deg, radius, height)]. Blends in and out."""
        s._cam["orbits"].append((K, fade, centre))

    def impact(s, t, strength=1.):
        """a landing or a blow: the camera jolts and settles"""
        s.impacts.append((s.t(t), strength))

    # ------------------------------------------------------------ things the camera must not cross
    def sphere(s, name, c, r):
        s.obstacles.append((name, "sphere", np.array(c, float), r))

    def box(s, name, lo, hi):
        s.obstacles.append((name, "box", np.array(lo, float), np.array(hi, float)))

    def capsule(s, name, a, b, r):
        s.obstacles.append((name, "capsule", np.array(a, float), np.array(b, float), r))

    def ring(s, name, c, axis, R, r):
        s.obstacles.append((name, "ring", np.array(c, float), unit(np.array(axis, float)), R, r))

    @staticmethod
    def distance(o, X):
        """distance from points X (N,3) to the surface of an obstacle (negative = inside)"""
        k = o[1]
        if k == "sphere":
            return np.linalg.norm(X - o[2], axis=1) - o[3]
        if k == "box":
            c, h = (o[2] + o[3]) / 2, (o[3] - o[2]) / 2
            q = np.abs(X - c) - h
            return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)
        if k == "capsule":
            a, d = o[2], o[3] - o[2]
            u = np.clip(((X - a) @ d) / max(d @ d, 1e-9), 0, 1)
            return np.linalg.norm(X - a - u[:, None] * d, axis=1) - o[4]
        v = X - o[2]
        z = v @ o[3]
        return np.hypot(np.linalg.norm(v - z[:, None] * o[3], axis=1) - o[4], z) - o[5]

    # ------------------------------------------------------------ solve
    def solve(s):
        if s._poses is None:
            s.poses([(0, "stand+happy")])
        if s._cam is None:
            s.camera([(0, 3.2, -.9, .5)])
        T, n, fps, sc = s.T, s.n, s.fps, s.scale
        u = s.turns
        s.R = rot("z", u["heading"]) @ rot("y", u["lean"] + 360 * u["flip"]) @ rot("x", u["tilt"]) @ rot("z", 90 + u["twist"])
        A = s.R[:, :, 2]
        lift = CENTRE_Z * sc * (s.squash * s.ground + (1 - s.ground))
        s.centre = s.feet + np.stack([0 * T, 0 * T, lift], 1)
        s.head = s.centre + A * ((HEAD_Z - CENTRE_Z) * sc * s.squash)[:, None]
        s.width = 1 / np.sqrt(s.squash)
        s._solve_camera()
        s._solve_look()
        s._solve_life()
        return s

    def _solve_camera(s):
        T, n, fps, c = s.T, s.n, s.fps, s._cam
        far = float(s.shot.framing.get("distance", 1.))
        k = s._keys(c["offset"], "camera offset")
        base = gauss(s.centre, c["inertia"])
        C = base + catmull([q[0] for q in k], [q[1:4] for q in k], T) * far
        for K, fade, centre in c["orbits"]:
            q = s._keys(K, "orbit")
            t = [a[0] for a in q]
            az, r, z = (pchip(t, [a[i] for a in q], T) for i in (1, 2, 3))
            o = gauss(s.centre, 6) if centre is None else np.array(centre, float)
            w = ramp(T, t[0], t[0] + fade)
            if t[-1] < T[-1] - 1 / fps:            # if it ends before the shot does, hand the camera back
                w = w * (1 - ramp(T, t[-1] - fade, t[-1]))
            w = w[:, None]
            C = C * (1 - w) + (o + np.stack([r * np.cos(np.radians(az)), r * np.sin(np.radians(az)), z], 1) * far) * w
        C = gauss(C, c["inertia"])
        s.path = C.copy()                          # without shake: what the checks measure
        speed = np.linalg.norm(np.gradient(gauss(C, 2), axis=0), axis=1) * fps
        s.cam = C + np.stack([noise(T, 3.1, 1), noise(T, 3.7, 2), noise(T, 3.4, 3)], 1) * (c["shake"] * (1 + np.clip(speed / 4, 0, 1)))[:, None]
        aim = s.track(c["aim"], "aim")[:, None]
        X = gauss(s.centre * (1 - aim) + s.head * aim, max(.1, c["inertia"] * .8))
        X = np.stack([np.interp(T - c["lag"], T, X[:, i]) for i in range(3)], 1)
        d = unit(X - C)
        yaw, pit = np.unwrap(np.arctan2(d[:, 1], d[:, 0])), np.arcsin(np.clip(d[:, 2], -1, 1))
        rate = np.degrees(np.gradient(gauss(yaw, 2))) * fps * np.cos(pit) ** 2
        roll = spring(np.clip(-rate * c["bank"], -c["max_bank"], c["max_bank"]), fps) + 40 * c["shake"] * noise(T, .45, 3)
        yaw = yaw + np.radians(s.track(c["side"], "side"))
        pit = pit + np.radians(s.track(c["up"], "up"))
        for t0, a in s.impacts:
            q = np.maximum(T - t0, 0)
            on = (T >= t0) * a
            pit = pit + np.radians(on * 2.2 * np.exp(-q * 7) * np.sin(2 * np.pi * 7 * q + .9))
            yaw = yaw + np.radians(on * 1.2 * np.exp(-q * 7) * np.sin(2 * np.pi * 8 * q + .4))
            roll = roll + on * 2.4 * np.exp(-q * 6) * np.sin(2 * np.pi * 5 * q + .9)
        F = np.stack([np.cos(pit) * np.cos(yaw), np.cos(pit) * np.sin(yaw), np.sin(pit)], 1)
        r0 = unit(np.cross(F, [0, 0, 1.]))
        u0 = np.cross(r0, F)
        a = np.radians(roll)[:, None]
        r1 = r0 * np.cos(a) + u0 * np.sin(a)
        s.cam_rot = np.stack([r1, np.cross(r1, F), -F], 2)
        s.roll = roll
        s.lens = s.track(c["lens"], "lens") * float(s.shot.framing.get("lens", 1.))

    def _solve_look(s):
        T, n, fps = s.T, s.n, s.fps

        def local(target):
            if isinstance(target, str) and target == "front":
                return np.tile([0, -1., .04], (n, 1))
            if isinstance(target, str) and target == "camera":
                w = s.cam
            elif isinstance(target, str):
                raise SystemExit(f"look: {target!r} is not 'camera', 'front' or a point (x, y, z)")
            else:
                w = np.tile(np.array(target, float), (n, 1))
            return unit(np.einsum("nji,nj->ni", s.R, w - s.head))
        v = local(s._look[0][1])
        for t0, target in s._look[1:]:
            w = ramp(T, t0, t0 + .16)[:, None]
            v = v * (1 - w) + local(target) * w
        v = unit(v + np.array([0, -.02, 0]))
        eyes = v.copy()
        ang = np.degrees(np.arccos(np.clip(-v[:, 1], -1, 1)))      # the neck turns up to 78 degrees; behind that he looks as far as he can
        side = unit(np.stack([v[:, 0], 0 * T, v[:, 2]], 1) + 1e-9)
        m = np.radians(np.minimum(ang, 78))[:, None]
        v = np.stack([side[:, 0] * np.sin(m[:, 0]), -np.cos(m[:, 0]), side[:, 2] * np.sin(m[:, 0])], 1)
        h = unit(gauss(v, 2.2))
        d = int(round(.07 * fps))
        s.head_dir = np.concatenate([np.repeat(h[:1], d, 0), h[:-d]]) if n > d else h
        y0, y1 = (np.degrees(np.arctan2(q[:, 0], -q[:, 1])) for q in (eyes, s.head_dir))
        p0, p1 = (np.degrees(np.arcsin(np.clip(q[:, 2], -1, 1))) for q in (eyes, s.head_dir))
        dy = (y0 - y1 + 180) % 360 - 180
        s.eye_yaw, s.eye_pitch = np.clip(dy, -26, 26), np.clip(p0 - p1, -18, 18)

    def _solve_life(s):
        """loose parts swing (sprout, ears...), blinks"""
        acc = np.gradient(np.gradient(gauss(s.head, 1.5), axis=0), axis=0) * s.fps ** 2
        loc = np.einsum("nji,nj->ni", s.R, acc)
        s.sway = np.clip(spring(np.clip(loc[:, :2] * 1.6, -40, 40), s.fps, 3.2, .22), -38, 38)
        rng = np.random.default_rng(int(s.shot.cfg["seed"]))
        busy = [t for t, *_ in s._poses[1:]]
        s.blink, t = np.zeros(s.n), 1.1
        while t < s.T[-1] - .2:
            wide = PO.at(s._poses, t)["eye_R"].get("small", 0) > .3              # nobody blinks in the middle of a fright
            if not wide and all(abs(t - b) > .22 for b in busy):
                s.blink = np.maximum(s.blink, np.clip(1 - np.abs(s.T - t) / .085, 0, 1))
                t += rng.uniform(1.6, 3.4)
            else:
                t += .1

    def pose_at(s, f):
        return PO.at(s._poses, s.T[min(max(f, 0), s.n - 1)])

    # ------------------------------------------------------------ what the camera sees
    def project(s, P, f):
        """world point -> (x, y) in 0..1 from the top left, and the height of 1 metre there as a fraction of the picture. None = behind"""
        v = s.cam_rot[f].T @ (np.asarray(P, float) - s.cam[f])
        z = -v[2]
        if z < .02:
            return None
        big = max(s.shot.w, s.shot.h)
        tx, ty = 18 / s.lens[f] * s.shot.w / big, 18 / s.lens[f] * s.shot.h / big
        return .5 + v[0] / z / tx / 2, .5 - v[1] / z / ty / 2, 1 / z / ty / 2


def load(shot):
    """run PROJECT/motion.py and solve it"""
    m = Motion(shot)
    shot.module("motion").motion(m)
    return m.solve()
