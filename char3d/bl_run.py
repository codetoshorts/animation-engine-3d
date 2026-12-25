"""Runs INSIDE Blender (toon.py launches it; you never call it by hand).

frames mode: builds the shot once and renders a list of frames. Each picture is written under a temporary name and renamed when
finished, so a crash never leaves half a frame, and it stops by itself after --max seconds (toon.py starts it again).
sheet mode:  pictures of the character alone: around, faces, bodies, mouths.
"""
import argparse
import importlib
import json
import math
import os
import random
import sys
import time

START = time.time()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True

import bpy  # noqa: E402
from mathutils import Euler, Matrix, Quaternion, Vector  # noqa: E402

from char3d import build as B  # noqa: E402
from char3d import finish as F0  # noqa: E402
from char3d import lips, motion  # noqa: E402
from char3d.character import Character  # noqa: E402
from char3d.config import Shot, load_module  # noqa: E402
from char3d.poses import BODIES, FACES, MOUTHS, pose  # noqa: E402


class World:
    """what world.py and finish modules receive. w.build = build.py, w.motion, w.shot, w.hero, w.cam, w.scene"""
    build = B

    def __init__(s, shot, m):
        s.shot, s.motion, s.scene, s.hero, s.cam = shot, m, bpy.context.scene, None, None
        s.fps, s.n, s._q = shot.fps, shot.n, {}
        s.random = random.Random(int(shot.cfg["seed"]))

    def t(s, x):
        """seconds of a beat: w.t("jump+0.2")"""
        return s.shot.time(x)

    def tau(s, f):
        """the world's own clock at frame f: slows down in slow motion"""
        return float(s.motion.tau[min(max(f, 0), s.n - 1)])

    def key(s, o, f, loc=None, rot=None, scale=None):
        """place something on a frame (rot: a quaternion, or degrees). Use it for everything that moves, so the motion blur is right"""
        if loc is not None:
            o.location = loc
            o.keyframe_insert("location", frame=f)
        if rot is not None:
            q = rot if isinstance(rot, Quaternion) else Euler([math.radians(a) for a in rot]).to_quaternion()
            a = s._q.get(o.name)
            if a and a.dot(q) < 0:
                q = -q
            s._q[o.name] = q.copy()
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = q
            o.keyframe_insert("rotation_quaternion", frame=f)
        if scale is not None:
            o.scale = scale if isinstance(scale, (tuple, list, Vector)) else (scale,) * 3
            o.keyframe_insert("scale", frame=f)

    def sky(s, low="#cfe6f7", high="#5fa3dd", strength=.75):
        """two-colour sky that also gives the soft light"""
        W = s.scene.world or bpy.data.worlds.new("world")
        s.scene.world = W
        W.use_nodes = True
        nt = W.node_tree
        nt.nodes.clear()
        tc, sp, r, bg, o = (nt.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB", "ShaderNodeBackground", "ShaderNodeOutputWorld"))
        nt.links.new(tc.outputs["Generated"], sp.inputs[0])
        nt.links.new(sp.outputs[2], r.inputs[0])
        nt.links.new(r.outputs[0], bg.inputs[0])
        nt.links.new(bg.outputs[0], o.inputs[0])
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = B.linear(low), B.linear(high)
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .02, .40
        bg.inputs[1].default_value = strength


def hook(shot):
    """the finish: default functions, replaced one by one by the ones in the module named in shot.json"""
    n = shot.cfg["finish"].get("module")
    m = (load_module(shot.path(n), "shot_finish") if n.endswith(".py") else importlib.import_module(n)) if n else None
    return {k: getattr(m, k, None) or getattr(F0, k) for k in ("dress", "lights", "live", "look")}


def output(S, w, h, fps=30):
    R = S.render
    R.resolution_x, R.resolution_y, R.resolution_percentage, R.fps = w, h, 100, fps
    R.image_settings.file_format, R.image_settings.color_mode, R.image_settings.compression = "PNG", "RGB", 30


def shoot(S, path):
    t = path + ".part.png"
    S.render.filepath = t
    bpy.ops.render.render(write_still=True)
    os.replace(t, path)


def frames(a):
    shot = Shot(a.project, a.format)
    prof = shot.cfg["render"][a.profile]
    todo = [f for f in json.load(open(a.frames)) if not os.path.exists(os.path.join(a.out, f"{f:05d}.png"))]
    m = motion.load(shot)
    w = World(shot, m)
    S = w.scene
    random.seed(int(shot.cfg["seed"]))
    detail = 0 if a.wire else int(prof.get("detail", 1))
    fin = hook(shot)
    world = shot.module("world")
    C = w.hero = Character(shot.character, detail)
    w.sky()
    world.build(w)
    fin["dress"](w)
    getattr(world, "lights", fin["lights"])(w)
    cd = bpy.data.cameras.new("cam")
    w.cam = cam = B.link(bpy.data.objects.new("cam", cd))
    cam.rotation_mode = "QUATERNION"
    cd.sensor_fit, cd.sensor_width, cd.clip_start, cd.clip_end = "AUTO", 36, .02, 500
    S.camera = cam
    W, H = shot.size(a.profile)
    output(S, W, H, shot.fps)
    S.frame_start, S.frame_end = -2, shot.n + 2
    S.render.use_motion_blur = bool(prof["motion_blur"]) and not a.wire
    S.render.motion_blur_shutter = .5
    fin["look"](w, prof)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    mouth = lips.provider(shot)
    animate = getattr(world, "animate", None)
    q0 = [None]

    def key(f):
        """the whole world on frame f: a pure function of f, so any frame can be rendered alone"""
        i = min(max(f, 0), shot.n - 1)
        s = m.squash[i]
        M = Matrix([list(r) for r in m.R[i]])
        k, wd = m.scale, m.scale * m.width[i]
        root = Vector(m.centre[i]) - M @ Vector((0, 0, motion.CENTRE_Z * k * s))
        w.key(C.root, f, root, M.to_quaternion(), (wd, wd, k * s))
        T = f / shot.fps
        C.apply(m.pose_at(i), f, look=m.head_dir[i], eyes=(float(m.eye_yaw[i]), float(m.eye_pitch[i])), blink=float(m.blink[i]),
                sway=[float(x) for x in m.sway[i]], talk=mouth.at(T) if mouth else None)
        q = Matrix([list(r) for r in m.cam_rot[i]]).to_quaternion()
        if q0[0] and q0[0].dot(q) < 0:
            q = -q
        q0[0] = q
        w.key(cam, f, Vector(m.cam[i]), q)
        cd.lens = m.lens[i]
        cd.keyframe_insert("lens", frame=f)
        if animate:
            animate(w, f)
        if fin["live"] is not F0.live or hasattr(w, "edge"):     # the default live() only moves the default lights
            fin["live"](w, f)
    print(f"BUILT {time.time() - START:.1f}s objects {len(S.objects)}", flush=True)
    done, times = set(), []
    for f in todo:
        if time.time() - START > a.max:
            print("TIME_UP at frame", f)
            break
        for h in (f - 1, f, f + 1):
            if h not in done:
                key(h)
                done.add(h)
        t = time.time()
        S.frame_set(f)
        if S.render.engine == "CYCLES":
            S.cycles.seed = f
        if a.wire:
            B.wireframe(.004)
        shoot(S, os.path.join(a.out, f"{f:05d}.png"))
        times.append(time.time() - t)
        print(f"FRAME {f} {times[-1]:.2f}s", flush=True)
        if a.wire:
            break
    if times:
        print(f"RENDERED {len(times)} frames, {sorted(times)[len(times) // 2]:.2f}s each (median), {time.time() - START:.1f}s in all")


def sheet(a):
    """the character alone on a plain backdrop"""
    shot = Shot(a.project, a.format)
    w = World(shot, None)
    S = w.scene
    C = Character(shot.character, 1)
    w.sky("#dfe8f2", "#b9cfe6", .55)
    B.lathe("backdrop", B.profile([(.01, 0), (15, 0), (19, .8), (22, 5), (23, 20)], 40), B.material("backdrop", shot.character.get("backdrop", "#8fb7dd"), .9, 0), None, 96)
    B.sun("key", (.5, 1, -1.1), 2.6, (1, .95, .88), .15)
    for x in (-1, 1):
        B.area("edge", (3.4 * x, 3.0, 5.6), (0, 0, 2.8), 480, 2.2, (1, .96, .9), None, False)
    B.area("fill", (1.5, -6, 4), (0, 0, 2.4), 520, 4, (.9, .95, 1), None, False)
    cd = bpy.data.cameras.new("cam")
    cam = B.link(bpy.data.objects.new("cam", cd))
    S.camera = cam
    w.shot.cfg["finish"]["glow"] = 0
    F0.look(w, dict(engine="eevee", samples=16))
    output(S, 440, 480)

    def view(az, c, d, lens):
        r = math.radians(az)
        cam.location = Vector(c) + Vector((d * math.sin(r), -d * math.cos(r), d * .06))
        cam.rotation_euler = (Vector(c) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cd.lens = lens
    full, close = ((0, 0, 2.25), 12.5, 70), ((0, 0, 3.12), 9, 88)
    L = [(f"view_{n}", "stand+neutral", az, full) for n, az in (("front", 0), ("three_quarter", 38), ("side", 90), ("back", 180))]
    L += [("face_" + n, "stand+" + n, 12, close) for n in FACES if n != "neutral"]
    L += [("body_" + n, n + "+" + q, 22, full) for n, q in (("wave", "happy"), ("crouch", "focus"), ("star", "shout"), ("tuck", "scared"), ("land", "joy"), ("cheer", "joy"), ("shrug", "sly"), ("point", "offended"))]
    L += [("mouth_" + n, None, 0, close) for n in ("MBP", "FV", "E", "A", "O")]
    json.dump([n for n, *_ in L], open(os.path.join(a.out, "order.json"), "w"))
    for n, p, az, (c, d, lens) in L:
        fp = os.path.join(a.out, n + ".png")
        if os.path.exists(fp) or time.time() - START > a.max:
            continue
        C.apply(pose(p) if p else pose("stand", mouth={n[6:]: 1.}))
        C.root.location.z = .8 if n in ("body_star", "body_tuck") else 0
        view(az, c, d, lens)
        shoot(S, fp)
        print("SHEET", n, flush=True)
    print(f"RENDERED sheet {time.time() - START:.1f}s")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k in ("project", "out", "frames", "format"):
        p.add_argument("--" + k)
    p.add_argument("--mode", default="frames")
    p.add_argument("--profile", default="draft")
    p.add_argument("--max", type=float, default=150)
    p.add_argument("--wire", type=int, default=0)
    A = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(A.out, exist_ok=True)
    (sheet if A.mode == "sheet" else frames)(A)
