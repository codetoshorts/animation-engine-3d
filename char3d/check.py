"""Checks a shot in about a second, before spending a render: is he always in the picture, does the camera jump, does it fly through something?"""
import numpy as np

from .curves import unit

LIMITS = dict(margin=.02, head_min=.05, head_max=.75, turn_deg=14., move_m=.9, near_hero=.12, near_things=.10, face_deg=72.)


def measure(m, **over):
    L = {**LIMITS, **m.shot.cfg.get("limits", {}), **over}
    rz = m.shot.character.get("head", {}).get("size", (1.06, .97, .95))
    rad = max(rz) * m.scale
    n, T = m.n, m.T
    bad = {}

    def fail(what, f, v=0.):
        bad.setdefault(what, []).append((f, v))
    size = np.zeros(n)
    for f in range(n):
        p = m.project(m.head[f], f)
        if p is None:
            fail("head behind the camera", f)
            continue
        x, y, k = p
        r = rad * k
        size[f] = 2 * r
        rx = r * m.shot.h / m.shot.w
        out = max(L["margin"] - (x - rx), (x + rx) - 1 + L["margin"], L["margin"] - (y - r), (y + r) - 1 + L["margin"])
        if out > 0:
            fail("head cut by the edge", f, out)
        if not L["head_min"] <= 2 * r <= L["head_max"]:
            fail("head too small" if 2 * r < L["head_min"] else "head too big", f, 2 * r)
    A = m.R[:, :, 2]
    lo, hi = m.centre - A * (1.4 * m.scale * m.squash)[:, None], m.head
    d = hi - lo
    u = np.clip(np.einsum("ni,ni->n", m.path - lo, d) / np.einsum("ni,ni->n", d, d), 0, 1)
    hero = np.linalg.norm(m.path - lo - u[:, None] * d, axis=1) - rad
    for f in np.where(hero < L["near_hero"])[0]:
        fail("camera touches the hero", f, hero[f])
    things = {}
    for o in m.obstacles:
        q = m.distance(o, m.path)
        things[o[0]] = min(things.get(o[0], 9e9), float(q.min()))
        for f in np.where(q < L["near_things"])[0]:
            fail(f"camera hits {o[0]}", f, q[f])
        S = np.linspace(.05, .92, 24)                                   # is it in front of his face?
        hid = np.zeros(n, bool)
        for k in S:
            hid |= m.distance(o, m.path + (m.head - m.path) * k) < 0
        if hid.any() and o[1] != "box":
            for f in np.where(hid)[0]:
                fail(f"{o[0]} covers the face", f)
    look = np.einsum("nij,nj->ni", m.R, m.head_dir)                     # does he show his face while he speaks?
    face = np.degrees(np.arccos(np.clip(np.einsum("ni,ni->n", look, unit(m.cam - m.head)), -1, 1)))
    for w in m.shot.words if m.shot.talks else []:
        for f in range(max(0, int(w["t0"] * m.fps)), min(n, int(w["t1"] * m.fps) + 1)):
            if face[f] > L["face_deg"]:
                fail("face turned away while he speaks (degrees)", f, face[f])
    F = -m.cam_rot[:, :, 2]
    turn = np.degrees(np.arccos(np.clip(np.einsum("ni,ni->n", F[1:], F[:-1]), -1, 1))) * m.fps / 30
    move = np.linalg.norm(np.diff(m.cam, axis=0), axis=1) * m.fps / 30
    for f in np.where(turn > L["turn_deg"])[0]:
        fail("camera turns too fast", f + 1, turn[f])
    for f in np.where(move > L["move_m"])[0]:
        fail("camera moves too fast", f + 1, move[f])
    return dict(bad=bad, size=size, hero=float(hero.min()), hero_f=int(hero.argmin()), things=things, turn=float(turn.max()), turn_f=int(turn.argmax()) + 1,
                move=float(move.max()), move_f=int(move.argmax()) + 1, limits=L,
                away=[int(f) for f in np.where(face > L["face_deg"])[0]])


def spans(F):
    o = []
    for f in sorted(F):
        if o and f <= o[-1][1] + 1:
            o[-1][1] = f
        else:
            o.append([f, f])
    return o


def report(m):
    r = measure(m)
    s = r["size"]
    print(f"{m.shot.format} {m.shot.w}x{m.shot.h} · {m.n} frames · {m.n / m.fps:.2f} s")
    print(f"head {s.min() * 100:.0f}-{s.max() * 100:.0f} % of the picture height (median {np.median(s) * 100:.0f} %)")
    print(f"camera: closest to him {r['hero']:.2f} m (frame {r['hero_f']}), fastest turn {r['turn']:.1f} deg/frame ({r['turn_f']}), fastest move {r['move']:.2f} m/frame ({r['move_f']})")
    if r["things"]:
        print("closest to: " + ", ".join(f"{k} {v:.2f} m" for k, v in r["things"].items()))
    if m.shot.estimated:
        why = "no voice yet" if m.shot.talks else "nobody talks in this shot: write them as seconds in shot.json"
        print(f"NOTE: these beats are still estimated ({why}): " + ", ".join(m.shot.estimated))
    away = [(a, b) for a, b in spans(r["away"]) if b - a >= .3 * m.fps]
    if away and not m.shot.talks:                                       # not a fault: a somersault does this. But his face tells the story
        print("NOTE: his face is turned away from the camera at " + ", ".join(f"{a / m.fps:.2f}-{b / m.fps:.2f} s" for a, b in away) + ". Nobody talks here: make sure no joke depends on his face then")
    if not r["bad"]:
        print("OK: always in the picture, no jumps, nothing crossed")
        return True
    for k, F in r["bad"].items():
        w = max(F, key=lambda q: abs(q[1]))
        print(f"FAIL {k}: " + ", ".join(f"{a}-{b} ({a / m.fps:.2f}-{b / m.fps:.2f} s)" for a, b in spans([f for f, _ in F])) + (f"; worst {w[1]:.2f} at frame {w[0]}" if w[1] else ""))
    return False
