"""Runs INSIDE Blender. Builds one shot of a project, bakes its animation and renders a range of its frames.

    blender -b --factory-startup --python-exit-code 1 -P engine/bl_render.py -- \
        --project examples/chairlift --shot 1 --res 432 --samples 12 --blur 1 --out renders/preview/raw \
        [--start 0 --end 12] [--limit 170] [--frames 0,10,20]

Frames go to OUT/u<shot>/<frame of the whole short, 5 digits>.png. Existing good frames are skipped.
Always launch it through engine/run_locked.py (engine/render.py does that for you)."""
import argparse
import importlib.util
import os
import sys
import time
import traceback

sys.dont_write_bytecode = True
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import bpy  # noqa: E402
from engine import scene as S, light, cards, anim, shots as SH  # noqa: E402


def good_png(p):
    try:
        with open(p, "rb") as f:
            f.seek(-12, 2)
            return f.read(12)[4:8] == b"IEND"
    except OSError:
        return False


def load_project(d):
    sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location("project_shots", os.path.join(d, "shots.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--shot", type=int, required=True)
    ap.add_argument("--res", type=int, default=432)
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--blur", type=int, default=1)
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=None)
    ap.add_argument("--frames", default=None, help="comma list of frames inside the shot")
    ap.add_argument("--limit", type=float, default=0, help="stop after this many seconds (short turns)")
    o = ap.parse_args(a)
    t0 = time.time()
    proj = os.path.abspath(o.project)
    P = SH.Plan(proj)
    k = o.shot
    g0, n = P.span(k)
    want = [int(x) for x in o.frames.split(",")] if o.frames else list(range(o.start, min(n, o.end if o.end is not None else n)))
    dst = os.path.join(os.path.abspath(o.out), f"u{k}")
    os.makedirs(dst, exist_ok=True)
    todo = [f for f in want if not good_png(os.path.join(dst, f"{g0 + f:05d}.png"))]
    if not todo:
        print(f"[bl_render] shot {k}: nothing to do")
        return
    S.reset(o.res, o.samples, P.fps, bool(o.blur))
    cards.DIR = os.path.join(proj, "cards")
    anim.clear()
    mod = load_project(proj)
    if hasattr(mod, "setup"):
        mod.setup(P)
    D = SH.BUILD[k]()
    cam = D["cam"]
    if not D.get("lit"):
        light.apply(P.shots[k].get("look", "morning"), cam, **D.get("look_over", {}))
    step = SH.ANIMATE[k](D, n) if k in SH.ANIMATE else (lambda f: None)
    Q = anim.bake(step, 0, n)
    print(f"[bl_render] shot {k} built + baked in {time.time() - t0:.1f} s, {len(todo)} frames to render", flush=True)
    sc = bpy.context.scene
    for f in todo:
        if o.limit and time.time() - t0 > o.limit:
            print(f"[bl_render] time limit reached, stopping at frame {f}")
            break
        sc.frame_set(f)
        for fn in Q.get(f, []):
            fn()
        tmp = os.path.join(dst, f"{g0 + f:05d}_tmp.png")
        sc.render.filepath = tmp
        t = time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, os.path.join(dst, f"{g0 + f:05d}.png"))
        print(f"[bl_render] shot {k} frame {f} ({g0 + f}) {time.time() - t:.1f} s", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print("[bl_render] FAILED", flush=True)
        sys.exit(1)
