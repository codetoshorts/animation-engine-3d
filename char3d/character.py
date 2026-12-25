"""Inside Blender: a full 3D toy character built from a sheet (character.json, see docs/CHARACTER.md).

    C = Character(sheet)
    C.apply(pose("wave+proud"))            # still picture
    C.apply(pose, f=12, look=dir, ...)     # same, leaving keys on frame 12

How it is made: a round head whose mesh starts at the lips (so every mouth shape has the same points and they can be blended),
lathe body, arms and legs as curves that follow hooks, swappable hands, shoes. Joints are points and the code works out
where each one goes: there is no Blender armature. Joints never carry scale, only the meshes and the whole character do.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

from . import build as B
from .build import ball, donut, empty, fuse, grid, lathe, material, mesh, profile, rad, tube
from .poses import MOUTHS, pose

SIDES = (("R", -1), ("L", 1))          # his real right is at -X
HAND_SHAPES = ("open", "relaxed", "fist", "point", "thumb")
SHEET = dict(
    name="hero", height_m=1.0,
    colors=dict(skin="#8a6be0", suit="#8a6be0", belly="#ffe08a", hands="#8a6be0", shoes="#ff7a3d", sole="#fff0d0", nose="#6a48c8", lips="#4a2f96",
                mouth="#3a0618", tongue="#ff6a80", teeth="#fff8ee", iris="#1fa87a", pupil="#0b0a10", brows="#4a2f96", extra="#5fc24a"),
    head=dict(size=(1.06, .97, .95), cheeks=1.0), eyes=dict(size=1.0, spacing=.285, height=.085),
    mouth=dict(height=-.45), nose=1.0, body=dict(width=1.0), arms=.17, legs=.20, extras=[])


def full_sheet(s):
    o = {k: (dict(v) if isinstance(v, dict) else v) for k, v in SHEET.items()}
    for k, v in s.items():
        o[k] = {**o[k], **v} if isinstance(o.get(k), dict) and isinstance(v, dict) else v
    return o


class Character:
    def __init__(s, sheet=None, detail=1):
        B.DETAIL = s.detail = detail
        s.sheet = full_sheet(sheet or {})
        c = s.colors = s.sheet["colors"]
        s.name = s.sheet["name"]
        s.rx, s.ry, s.rz = s.sheet["head"]["size"]
        s._q, s.limbs, s.hands, s.feet, s.eyes, s.brows, s.swing = {}, {}, {}, {}, {}, {}, []
        s.m = dict(skin=material("skin", c["skin"], .45, .2, .15), suit=material("suit", c["suit"], .38, .45), hands=material("hands", c["hands"], .40, .4),
                   shoes=material("shoes", c["shoes"], .34, .5), sole=material("sole", c["sole"], .5, .2), teeth=material("teeth", c["teeth"], .3, .5),
                   iris=material("iris", c["iris"], .3, .6), pupil=material("pupil", c["pupil"], .22, .8), brows=material("brows", c["brows"], .45, .3),
                   lips=material("lips", c["lips"], .42, .35, .1), extra=material("extra", c["extra"], .4, .4, .1), shine=material("shine", "#ffffff", .2, 0, 0, 1.4))
        s.root = empty(s.name)
        s.hips = empty("hips", s.root, (0, 0, 1.12))
        s.torso = empty("torso", s.hips)
        s.head = empty("head", s.torso, (0, -.03, 2.04))
        s._head_mesh()
        s._eyes()
        s._body()
        s._limbs()
        for e in s.sheet["extras"]:
            s._extra(e)
        s.apply(pose())

    def meshes(s):
        return [o for o in s.root.children_recursive if o.type in ("MESH", "CURVE")]

    # ------------------------------------------------------------------ head: the pole of the mesh IS the mouth
    def _skin(s, d, jaw=0.):
        """direction -> point on the head. Cheeks bulge low; jaw drops the lower part"""
        g = max(0., -d.z - .05)
        ch = s.sheet["head"]["cheeks"]
        p = Vector((d.x * s.rx * (1 + .10 * ch * math.exp(-((d.z + .35) / .38) ** 2)), d.y * s.ry * (1 + .03 * ch * math.exp(-((d.z + .4) / .4) ** 2)), d.z * s.rz))
        if jaw:
            p.z -= jaw * min(1, g * 1.5) * (.45 + .55 * max(0, -d.y))
            p.y -= .10 * jaw * g
        return p

    def face(s, x, z, out=0.):
        """point on the face from its x, z direction. Use it to stick anything on the head"""
        return s._skin(Vector((x, -math.sqrt(max(.02, 1 - x * x - z * z)), z))) * (1 + out)

    def _mouth_point(s, q, u, v, out=0.):
        e = s.sheet["mouth"]["height"]
        X, Z, Y = Vector((1, 0, 0)), Vector((0, math.sin(e), math.cos(e))), Vector((0, -math.cos(e), math.sin(e)))
        r = math.hypot(u, v)
        f = math.exp(-(r / .85) ** 4)
        k = min(abs(u), q.get("w", .3) * 1.3)
        v = v + f * (q.get("y", 0) + q.get("curve", 0) * k * k + q.get("wave", 0) * math.sin(u * 19))
        u = u + f * q.get("x", 0)
        r = math.hypot(u, v)
        d = Y * math.cos(r) + (X * u + Z * v) * (math.sin(r) / r if r > 1e-6 else 1)
        return s._skin(d, q.get("jaw", 0)) * (1 + out)

    @staticmethod
    def _outline(q, N):
        c = []
        for i in range(N):
            a = 2 * math.pi * i / N
            x, y = math.cos(a), math.sin(a)
            n = 2 / (q.get("nt", 2.6) if y >= 0 else q.get("nb", 2.2))
            c.append((q["w"] * math.copysign(abs(x) ** n, x), (q["t"] if y >= 0 else q["b"]) * math.copysign(abs(y) ** n, y)))
        c = np.array(c)
        for _ in range(max(1, N // 32)):
            c = (np.roll(c, 1, 0) + 2 * c + np.roll(c, -1, 0)) / 4
        return c

    def _mouth_meshes(s, q, N):
        """points of head, lip, two teeth and tongue for one mouth shape: always the same number"""
        hi = s.detail
        pt = s._mouth_point
        c = s._outline(q, N)
        A = 2 * np.pi * np.arange(N) / N
        rings, deep = (44, 7) if hi else (16, 4)
        head = []
        for j in [*range(deep, 1, -1), 1, .06, .02][-deep - 1:]:       # the dark bag, inwards
            k = j / deep
            head += [pt(q, u * (1 - .25 * k * k), v * (1 - .25 * k * k), -.004 - .55 * k ** .8) for u, v in c]
        r0 = 1.12 * float(np.hypot(c[:, 0], c[:, 1]).max())             # outer circle always bigger than the mouth: the skin never folds in
        for j in range(rings):
            k = (j / (rings - 1)) ** 1.35 * .9995
            w, R = min(1, k * 3) ** .6, r0 + (math.pi - r0) * k
            head += [pt(q, u * (1 - w) + R * math.cos(a) * w, v * (1 - w) + R * math.sin(a) * w) for (u, v), a in zip(c, A)]
        lip, S, r = [], 12 if hi else 6, q.get("lip", .027)
        P = [pt(q, u, v) for u, v in c]
        for i, p in enumerate(P):
            t = P[(i + 1) % N] - P[i - 1]
            t = t.normalized() if t.length > 1e-7 else Vector((1, 0, 0))
            n = (p - p.dot(t) * t).normalized()
            b = t.cross(n)
            lip += [p + (n * math.cos(2 * math.pi * k / S) + b * math.sin(2 * math.pi * k / S)) * r for k in range(S)]
        teeth, (nx, nz), d = [], (22, 12) if hi else (7, 4), q.get("teeth", 0.)
        for side in (-1, 1):
            X = []
            for jj in range(nz):
                v = jj / (nz - 1)
                for i in range(nx):
                    u = i / (nx - 1)
                    x = side * (.021 + u * (q["w"] * .90 - .021))
                    nt = q.get("nt", 2.6)
                    top = q["t"] * max(0, 1 - (abs(x) / q["w"]) ** nt) ** (1 / nt) + .015
                    corner = .022 * max(0, (abs(2 * u - 1) - .86) / .14) ** 2 * (v > .5)
                    X.append(pt(q, x, top - (d + .03) * v + corner * min(1, d * 10), -.085 + .022 * math.sin(math.pi * min(1, max(0, v))) ** .5 if d else -.13))
            teeth.append(X)
        e, (nu, nv), T = q.get("tongue", .05), (32, 20) if hi else (12, 8), Matrix.Rotation(rad(28), 3, "X")
        big = e > .05
        ce = pt(q, 0, -q["b"] * (.72 + .16 * (q["b"] > .5)), -.26 if big else -.42)
        tongue = []
        for j in range(nv):
            t = 1e-3 + (math.pi - 2e-3) * j / (nv - 1)
            for i in range(nu):
                f = 2 * math.pi * i / nu
                g = Vector(((q["w"] * .60 if big else .1) * math.sin(t) * math.cos(f), (.26 if big else .1) * math.sin(t) * math.sin(f), -(.5 * e + .03) * math.cos(t)))
                tongue.append(ce + T @ g)
        return head, lip, teeth[0], teeth[1], tongue

    def _head_mesh(s):
        hi = s.detail
        N, deep, S, (nx, nz), (nu, nv) = (128, 7, 12, (22, 12), (32, 20)) if hi else (32, 4, 6, (7, 4), (12, 8))
        b = s._mouth_meshes(MOUTHS["neutral"], N)
        nr = len(b[0]) // N
        F = grid(N, nr, True) + [tuple(range(N))[::-1], tuple(range(N * (nr - 1), N * nr))]
        dark = material("mouth", s.colors["mouth"], .7, 0)
        h = mesh("skull", b[0], F, [s.m["skin"], dark], s.head, index=[1 if (i < N * (deep + 1) or i == N * (nr - 1)) else 0 for i in range(len(F))])
        li = mesh("lip", b[1], [(i * S + k, i * S + (k + 1) % S, ((i + 1) % N) * S + (k + 1) % S, ((i + 1) % N) * S + k) for i in range(N) for k in range(S)], s.m["lips"], s.head)
        te = [mesh("tooth", b[2 + i], grid(nx, nz), s.m["teeth"], s.head) for i in (0, 1)]
        for d in te:
            m = d.modifiers.new("thick", "SOLIDIFY")
            m.thickness, m.offset = .045, 0
        to = mesh("tongue", b[4], grid(nu, nv, True), material("tongue", s.colors["tongue"], .35, .5, .15), s.head)
        s.mouth = [h, li, *te, to]
        for o in s.mouth:
            o.shape_key_add(name="neutral", from_mix=False)
        for n, q in MOUTHS.items():
            if n == "neutral":
                continue
            for o, V in zip(s.mouth, s._mouth_meshes(q, N)):
                k = o.shape_key_add(name=n, from_mix=False)
                k.data.foreach_set("co", np.array(V, "f").ravel())
                k.slider_min, k.slider_max = -.5, 1.5
        if s.sheet["nose"]:
            z = s.sheet["nose"]
            ball("nose", s.face(0, -.125, .035), (.125 * z, .12 * z, .10 * z), material("nose", s.colors["nose"], .38, .4, .2), s.head)

    def _eyes(s):
        e_, hi = s.sheet["eyes"], s.detail
        for t, sx in SIDES:
            e = empty("eye_" + t, s.head, s.face(sx * e_["spacing"], e_["height"], -.055), (0, 0, sx * 13))
            z = e_["size"]
            e.scale = (.272 * z, .20 * z, .31 * z)
            D = dict(root=e)
            ball("eyeball", (0, 0, 0), 1, s.m["teeth"], e, nu=96, nv=64)
            g = D["gaze"] = empty("gaze_" + t, e)

            def cap(n, a, r, m, c=(0, 0)):
                nu, nv = (48, 10) if hi else (14, 4)
                R = Euler((rad(c[1]), 0, rad(c[0]))).to_matrix()

                def pts(k):
                    return [R @ Vector((r * math.sin(q) * math.cos(2 * math.pi * i / nu), -r * math.cos(q), r * math.sin(q) * math.sin(2 * math.pi * i / nu)))
                            for q in (rad(a * k) * j / (nv - 1) + 1e-4 for j in range(nv)) for i in range(nu)]
                o = mesh(n, pts(1), grid(nu, nv, True), m, g)
                o.shape_key_add(name="b", from_mix=False)
                k = o.shape_key_add(name="small", from_mix=False)
                k.data.foreach_set("co", np.array(pts(.52), "f").ravel())
                return o
            D["pupil"] = [cap("iris", 29, 1.012, s.m["iris"]), cap("pupil", 23.5, 1.022, s.m["pupil"]), cap("shine", 9, 1.034, s.m["shine"], (8, -11)), cap("shine2", 4.5, 1.034, s.m["shine"], (-9, 10))]
            for n, sg in (("top", 1), ("low", -1)):                      # eyelids: two turning shells of skin
                nu, nv = (40, 24) if hi else (12, 7)
                P = []
                for j in range(nv):
                    be = rad(112) * j / (nv - 1) * sg
                    for i in range(nu):
                        a = rad(-89.5 + 179 * i / (nu - 1))
                        P.append((1.055 * math.sin(a), -1.055 * math.cos(a) * math.cos(be), 1.055 * math.cos(a) * math.sin(be)))
                q = empty(f"lid_{n}_{t}", e)
                m = mesh("lid", P, grid(nu, nv), s.m["skin"], q).modifiers.new("thick", "SOLIDIFY")
                m.thickness, m.offset = .07, 1
                D[n] = q
            A = [(rad(-50 + 100 * k / 24), rad(4 - 24 * (2 * k / 24 - 1) ** 2)) for k in range(25)]
            D["happy"] = tube("happy_eye", [Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * 1.13 for a, b in A],
                              lambda u: .062 * max(.05, 1 - abs(2 * u - 1) ** 4) ** .5, s.m["lips"], e, 12)
            s.eyes[t] = D
            W = 21 if hi else 7
            c = empty("brow_" + t, s.head)
            tube("brow", [(u * .235, .05 * u * u, .055 * (1 - u * u)) for u in (-1 + 2 * i / (W - 1) for i in range(W))],
                 lambda u, sx=sx: max(.004, .072 * (1 - abs(2 * u - 1) ** 3.2) ** .5 * (1 - .28 * (u if sx > 0 else 1 - u))), s.m["brows"], c)
            s.brows[t] = c

    # ------------------------------------------------------------------ body, limbs
    def _body(s):
        w = s.sheet["body"]["width"]
        pf = profile([(.02, -.33), (.28, -.31), (.52, -.17), (.655, .08), (.675, .32), (.61, .60), (.53, .86), (.42, 1.06), (.20, 1.17), (.02, 1.19)], 70)
        s.trunk = lathe("trunk", [(a * (1 + (w - 1) * min(1, max(0, 1.15 - b))), b) for a, b in pf], s.m["suit"], s.torso, 128, .86)
        lathe("neck", [(.30, .95), (.28, 1.2), (.28, 1.5)], s.m["skin"], s.torso, 64)
        for _, sx in SIDES:                                               # shoulder ball: hides the joint in any pose
            ball("shoulder", (sx * .475, 0, .82), (.245, .245, .245), s.m["suit"], s.torso)
        if s.colors.get("belly"):
            P, nu, nv = [], 40, 14                                        # belly patch that hugs the trunk
            rr = np.array([(a * (1 + (w - 1) * min(1, max(0, 1.15 - b))), b) for a, b in pf])
            for j in range(nv):
                k = (j / (nv - 1)) ** .8
                for i in range(nu):
                    a = 2 * math.pi * i / nu
                    x, z = .43 * w * k * math.cos(a), .30 + .40 * k * math.sin(a)
                    r = float(np.interp(z, rr[:, 1], rr[:, 0]))
                    P.append((x, -.86 * math.sqrt(max(.01, r * r - x * x)) - .016 * (1 - k ** 6) - .002, z))
            mesh("belly", P, grid(nu, nv, True), material("belly", s.colors["belly"], .45, .3), s.torso)

    def _limb(s, n, r0, r1, m):
        """a curve with 7 points; each one is hooked to an empty that apply() places"""
        K = 7
        cu = bpy.data.curves.new(n, "CURVE")
        cu.dimensions, cu.bevel_depth, cu.use_fill_caps = "3D", 1, True
        cu.bevel_resolution = cu.resolution_u = 10 if s.detail else 2
        sp = cu.splines.new("NURBS")
        sp.points.add(K - 1)
        sp.order_u, sp.use_endpoint_u, sp.use_smooth = 4, True, True
        cu.materials.append(m)
        o = B.link(bpy.data.objects.new(n, cu), s.root)
        E = []
        for i, p in enumerate(sp.points):
            p.co, p.radius = (0, 0, i * .2, 1), r0 + (r1 - r0) * i / (K - 1)
            E.append(empty(f"{n}_{i}", s.root, (0, 0, i * .2)))
        for i, e in enumerate(E):
            h = o.modifiers.new(f"h{i}", "HOOK")
            h.object = e
            h.vertex_indices_set([i])
            h.matrix_inverse = Matrix.Translation((0, 0, -i * .2))
        s.limbs[n] = E

    def _hand_parts(s, shape, sx):
        """fingers up (+Z), palm towards -Y, thumb towards the head"""
        k, z, m = -sx, [], s.m["hands"]

        def add(c, r, rot=(0, 0, 0)):
            z.append(ball("finger", (c[0] * k, c[1], c[2]), r, m, None, (rot[0], rot[1] * k, rot[2] * k), 40, 28, .85))
        add((0, 0, .25), (.25, .165, .25))
        if shape in ("open", "relaxed"):
            loose = shape == "relaxed"
            b = rad(24 if loose else 0)
            for x, a, l in ((-.165, -24, .25), (0, 0, .30), (.165, 20, .25)):
                a, l = (a * .35, l * .88) if loose else (a, l)
                t = rad(a)
                add((x + math.sin(t) * l, -.02 - math.sin(b) * l, .40 + math.cos(t) * math.cos(b) * l * .9), (.098, .10, l), (math.degrees(b), a, 0))
            add((.22, -.15, .30), (.09, .095, .20), (28, 26, 0)) if loose else add((.33, -.05, .27), (.098, .10, .225), (0, 58, 0))
        else:
            for i, x in enumerate((-.15, .0, .15)):
                if shape == "point" and i == 2:
                    add((.15, -.02, .66), (.095, .10, .30), (0, 5, 0))
                else:
                    add((x, -.13, .34), (.092, .135, .155))
            add((.27, -.03, .50), (.098, .10, .24), (0, 16, 0)) if shape == "thumb" else add((.10, -.245, .24), (.18, .075, .088), (0, 18, 0))
        return z

    def _limbs(s):
        a, l = s.sheet["arms"], s.sheet["legs"]
        for t, sx in SIDES:
            s._limb("arm_" + t, a * 1.18, a, s.m["suit"])
            s._limb("leg_" + t, l * 1.12, l, s.m["suit"])
            M = empty("hand_" + t, s.root)
            s.hands[t] = (M, {n: fuse(s._hand_parts(n, sx), f"hand_{n}_{t}", s.m["hands"], M) for n in HAND_SHAPES})
            ball("wrist", (0, 0, .02), (a * 1.12, a * 1.05, .17), s.m["hands"], M)
            P = s.feet[t] = empty("foot_" + t, s.root)
            sh = [ball("s1", (0, -.19, .235), (.262, .42, .205), s.m["shoes"], None, square=.88, nu=48, nv=32), ball("s2", (0, -.40, .235), (.255, .235, .20), s.m["shoes"], None, nu=48, nv=32),
                  lathe("s3", profile([(.001, .10), (.20, .12), (.235, .25), (.235, .40), (.245, .47), (.001, .48)], 30), s.m["shoes"], None, 64)]
            fuse(sh, "shoe", s.m["shoes"], P)
            ball("sole", (0, -.18, .075), (.285, .50, .075), s.m["sole"], P, square=.80)

    # ------------------------------------------------------------------ extras. Loose ones swing by themselves
    def _extra(s, e):
        """names in character.json "extras": sprout, antennae, ears_round, ears_long, cap, scarf"""
        m, H = s.m["extra"], s.head
        top = Vector((0, 0, s.rz * .97))
        if e == "sprout":
            q = empty("sprout", H, top)
            tube("stem", [(0, 0, -.05), (.02, 0, .16), (.0, 0, .34), (-.04, 0, .46)], lambda u: .055 - .015 * u, m, q, 14)
            for sx, a in ((-1, 38), (1, -30)):
                ball("leaf", (sx * .20 - .04, 0, .55), (.24, .05, .115), m, q, (0, a, 0), 48, 28)
            s.swing.append((q, 1.))
        elif e == "antennae":
            for _, sx in SIDES:
                q = empty("antenna", H, s.face(sx * .30, .93, -.02), (0, sx * 18, 0))
                tube("wire", [(0, 0, -.05), (sx * .02, 0, .2), (sx * .08, 0, .42)], .035, s.m["brows"], q, 12)
                ball("tip", (sx * .09, 0, .48), .105, m, q)
                s.swing.append((q, 1.2))
        elif e == "ears_round":
            for _, sx in SIDES:
                q = empty("ear", H, (sx * s.rx * .74, .05, s.rz * .72), (0, sx * 38, 0))
                ball("ear_o", (0, 0, .10), (.30, .14, .30), s.m["skin"], q)
                ball("ear_i", (0, -.07, .11), (.19, .10, .19), s.m["extra"], q)
        elif e == "ears_long":
            for _, sx in SIDES:
                q = empty("ear", H, (sx * s.rx * .42, .06, s.rz * .86), (0, sx * 13, 0))
                ball("ear_o", (0, 0, .52), (.19, .12, .62), s.m["skin"], q)
                ball("ear_i", (0, -.07, .54), (.115, .08, .47), s.m["extra"], q)
                s.swing.append((q, .7))
        elif e == "cap":
            q = empty("cap", H, (0, .03, .10), (-14, 0, 0))
            lathe("cap_dome", [(s.rx * 1.10 * math.cos(a) ** .85, .30 + s.rz * .86 * math.sin(a)) for a in np.linspace(.0, math.pi / 2 - .004, 50)], m, q, 128, s.ry / s.rx)
            lathe("cap_band", donut(s.rx * 1.09, .30, .05, .06), s.m["shoes"], q, 128, s.ry / s.rx)
            ball("visor", (0, -s.ry * 1.22, .27), (.52, .42, .045), s.m["shoes"], q, (12, 0, 0))
        elif e == "scarf":
            lathe("scarf", donut(.44, 1.13, .15, .13, 32), m, s.torso, 128, .92)
            q = empty("scarf_tail", s.torso, (.30, -.30, 1.05), (0, -14, 0))
            ball("tail", (0, -.05, -.32), (.13, .06, .36), m, q, square=.8)
            s.swing.append((q, .8))
        else:
            raise SystemExit(f"unknown extra {e!r}: sprout, antennae, ears_round, ears_long, cap, scarf")

    # ------------------------------------------------------------------ keys
    def set(s, o, loc=None, rot=None, f=None, scale=None):
        if loc is not None:
            o.location = loc
        if rot is not None:
            q = rot if isinstance(rot, Quaternion) else Euler([rad(a) for a in rot]).to_quaternion()
            a = s._q.get(o.name)
            if a and a.dot(q) < 0:                 # same turn, other sign: without this the blur sees a 360 degree spin
                q = -q
            s._q[o.name] = q.copy()
            o.rotation_quaternion = q
        if scale is not None:
            o.scale = scale
        if f is not None:
            for v, k in ((loc, "location"), (rot, "rotation_quaternion"), (scale, "scale")):
                if v is not None:
                    o.keyframe_insert(k, frame=f)

    @staticmethod
    def show(objs, on, f=None):
        for o in objs:
            for h in (o, *o.children_recursive):
                h.hide_render = h.hide_viewport = not on
                if f is not None:
                    h.keyframe_insert("hide_render", frame=f)

    def apply(s, P, f=None, look=None, eyes=(0., 0.), blink=0., sway=(0., 0.), talk=None):
        """P: a pose. look: head direction in body axes. eyes: extra (yaw, pitch). sway: degrees of the loose parts.
        talk: result of the mouth provider ({"shapes": {...}, "talk": 0..1, "keep": 0..1, "brow": up}), see docs/CONNECT_MOUTH.md"""
        def R(r):
            return Euler([rad(a) for a in r]).to_matrix().to_4x4()
        h = P["hips"]
        s.set(s.hips, h["p"], h["r"], f)
        s.set(s.torso, None, P["torso"], f)
        body = R(h["r"]) @ R(P["torso"])
        hq = Euler([rad(a) for a in P["head"]]).to_quaternion()
        if look is not None:                        # the head ends up looking there whatever the torso does
            hq = body.to_quaternion().inverted() @ Vector((0, -1, 0)).rotation_difference(Vector(look)) @ hq
        s.set(s.head, (0, -.03, 2.04 + P["neck"]), hq, f)
        H = Matrix.Translation(h["p"]) @ R(h["r"])
        T = H @ R(P["torso"])
        T3 = T.to_3x3()
        for q, k in s.swing:
            base = q.get("rest")
            if base is None:
                q["rest"] = base = list(q.rotation_quaternion)
            s.set(q, None, Euler((rad(sway[1] * k), rad(-sway[0] * k), 0)).to_quaternion() @ Quaternion(list(base)), f)
        for t, sx in SIDES:
            m = P["hand_" + t]
            W, d = T @ Vector(m["p"]), (T3 @ Vector(m["dir"])).normalized()
            y = -(T3 @ Vector(m["palm"]))
            y = (y - y.dot(d) * d).normalized()
            s.set(s.hands[t][0], W, Matrix((y.cross(d), y, d)).transposed().to_quaternion(), f)
            for n, o in s.hands[t][1].items():
                s.show(o, n == m["shape"], f)
            s._bend("arm_" + t, T @ Vector((sx * .22, 0, .84)), T @ Vector((sx * .50, 0, .84)), W - d * .10, d, T3 @ Vector(m["elbow"]), .54, f)
            p = P["foot_" + t]
            Q = Matrix.Translation(p["p"]) @ R(p["r"])
            s.set(s.feet[t], p["p"], p["r"], f)
            s._bend("leg_" + t, H @ Vector((sx * .20, 0, .05)), H @ Vector((sx * .31, 0, -.16)), Q @ Vector((0, 0, .42)), -(Q.to_3x3() @ Vector((0, 0, 1))), Q.to_3x3() @ Vector((0, -1, 0)), .30, f)
            s._eye(t, sx, P, eyes, blink, f)
            b = P["brow_" + t]
            up = b.get("up", 0) + (talk or {}).get("brow", 0.)
            s.set(s.brows[t], s.face(sx * (s.sheet["eyes"]["spacing"] + .02), min(.80, s.sheet["eyes"]["height"] + .39 + min(.22, up)), .035),
                  Euler((rad(-14), rad(-sx * (b.get("tilt", 0) - 6)), rad(sx * 17))).to_quaternion(), f)
        w = mouth_weights(P["mouth"], talk)
        for o in s.mouth:
            for k in o.data.shape_keys.key_blocks[1:]:
                k.value = w.get(k.name, 0.)
                if f is not None:
                    k.keyframe_insert("value", frame=f)

    def _eye(s, t, sx, P, eyes, blink, f):
        e, D = P["eye_" + t], s.eyes[t]
        op, low = e.get("open", 1.), e.get("low", 0.)
        closed = op < .12 and low > .5                                   # closed and happy
        if not closed:
            op, low = op * (1 - blink) + .02 * blink, low * (1 - blink) + .4 * blink
        s.set(D["gaze"], None, (-(e.get("pitch", 0) + eyes[1]), 0, e.get("yaw", 0) + eyes[0]), f)
        up = -50 if closed else -14 + op * 92
        dn = -82 + low * 60
        dn = min(dn, up - 1) if op > .15 else up
        tilt = e.get("tilt", 0) * -sx * (op > .15)
        s.show([D["happy"]], closed, f)
        s.set(D["top"], None, Matrix.Rotation(rad(tilt), 3, "Y").to_quaternion() @ Euler((rad(-up), 0, 0)).to_quaternion(), f)
        s.set(D["low"], None, (-dn, 0, 0), f)
        for o in D["pupil"]:
            k = o.data.shape_keys.key_blocks["small"]
            k.value = e.get("small", 0)
            if f is not None:
                k.keyframe_insert("value", frame=f)

    def _bend(s, n, S0, S1, W, d, elbow, length, f):
        """shoulder -> elbow -> wrist as one soft curve; the elbow opens as the hand gets closer"""
        v = W - S1
        D = v.length
        k = elbow - elbow.dot(v) / max(D * D, 1e-6) * v
        k = k.normalized() if k.length > 1e-5 else Vector((0, 0, 0))
        m = (S1 + W) / 2
        c = 2 * (m + k * math.sqrt(max(0, length ** 2 - (D / 2) ** 2) + .0025 * D)) - m

        def q(t):
            return S1 * (1 - t) ** 2 + c * 2 * t * (1 - t) + W * t * t
        for e, p in zip(s.limbs[n], [S0, S1, q(.25), q(.5), q(.78), W, W + d * .14]):
            s.set(e, p, None, f)


def mouth_weights(face, talk):
    """mixes the expression with the spoken shapes: vowels let part of a big scream through, closed lips (M, B, P) do not"""
    if not talk or talk["talk"] <= 0:
        return dict(face)
    h, keep = min(1., talk["talk"]), min(.6, talk.get("keep", 0.))
    big = min(1., sum(max(0., v) for k, v in face.items() if k in ("shout", "scared", "grin", "dizzy")))
    k = keep * big
    o = {n: v * (1 - h + k * h) for n, v in face.items()}
    for n, v in talk["shapes"].items():
        o[n] = o.get(n, 0.) + v * (1 - .55 * k)
    return o
