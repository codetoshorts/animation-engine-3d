#!/usr/bin/env python3
"""animation-engine-3d, 3D characters: one command for everything.

    python3 ENGINE/toon.py new FOLDER [--silent]                start a shot from the example (--silent = nobody talks)
    python3 ENGINE/toon.py sheet SHOT                           the character alone: around, faces, bodies, mouths
    python3 ENGINE/toon.py check SHOT                           1 second, no Blender: framing, jumps, collisions, sizes
    python3 ENGINE/toon.py stills SHOT --at 0,jump,jump+0.4     a few cheap pictures (--wire = wire mesh, one picture)
    python3 ENGINE/toon.py draft SHOT                           cheap video with all the movement
    python3 ENGINE/toon.py closeup SHOT --at 0-2.0              the face frame by frame
    python3 ENGINE/toon.py light SHOT                           measures the edge light
    python3 ENGINE/toon.py final SHOT                           good quality; stop and repeat whenever you want
    python3 ENGINE/toon.py video SHOT [--profile final] [--audio mix.wav]

SHOT is the folder with shot.json. Common options: --format horizontal|vertical|square, --profile draft|final, --redo.
"""
import argparse
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
try:
    import numpy  # noqa: F401
    import PIL  # noqa: F401
except ImportError:                                 # system python without numpy: use the one install.sh made
    for p in (os.path.join(ROOT, ".venv", "bin", "python"), os.path.join(ROOT, ".venv", "Scripts", "python.exe")):
        if os.path.exists(p) and os.path.abspath(sys.prefix) != os.path.join(ROOT, ".venv"):
            if os.name == "nt":          # Windows: execv would give the terminal back before the work is done
                import subprocess
                sys.exit(subprocess.call([p, os.path.abspath(__file__), *sys.argv[1:]]))
            os.execv(p, [p, os.path.abspath(__file__), *sys.argv[1:]])
    sys.exit("numpy and Pillow are missing: run install.sh")

from char3d import check, media, motion, render  # noqa: E402
from char3d.config import Shot  # noqa: E402


def times(shot, s):
    """'0,jump,jump+0.4' or '1.0-2.5' (a stretch) -> frames"""
    o = []
    for p in s.split(","):
        a, *b = p.split("..") if ".." in p else (p.split("-", 1) if p.count("-") == 1 and p.replace("-", "").replace(".", "").isdigit() else [p])

        def fr(x):
            try:
                x = float(x)
            except ValueError:
                pass
            return min(max(int(round(shot.time(x) * shot.fps)), 0), shot.n - 1)
        o += list(range(fr(a), fr(b[0]) + 1)) if b else [fr(a)]
    return sorted(set(o))


def new(folder, src="mushroom-hop", silent=False):
    """a copy of an example. silent: no script, no word times, every beat becomes a number of seconds and the mouth only makes faces"""
    ex = os.path.join(ROOT, "examples", src)
    if not os.path.exists(os.path.join(ex, "shot.json")):
        sys.exit(f"{src} is not an example with a 3D character")
    if os.path.exists(folder):
        sys.exit(f"{folder} already exists")
    skip = ["renders", "review", "out", "voice", "__pycache__", *(("STORY.md", "script.txt", "timings.json") if silent else ("STORY_SILENT.md",))]
    shutil.copytree(ex, folder, ignore=shutil.ignore_patterns(*skip))
    if silent:
        s = os.path.join(folder, "STORY_SILENT.md")
        if os.path.exists(s):
            os.rename(s, os.path.join(folder, "STORY.md"))
        p = os.path.join(folder, "shot.json")
        c = json.load(open(p, encoding="utf-8"))
        c["beats"] = {k: b if isinstance(b, (int, float)) else b["est"] for k, b in c.get("beats", {}).items()}
        c["mouth"] = {**c.get("mouth", {}), "provider": None}
        with open(p, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
    print(f"new {'silent ' if silent else ''}shot in {folder} (copy of {src}). Edit STORY.md, character.json, motion.py, world.py")


def main():
    p = argparse.ArgumentParser(usage=__doc__)
    p.add_argument("what", choices=("new", "sheet", "check", "stills", "draft", "closeup", "light", "final", "video"))
    p.add_argument("shot")
    p.add_argument("--from", dest="src", default="mushroom-hop")
    p.add_argument("--silent", action="store_true", help="with 'new': nobody talks, beats are seconds")
    p.add_argument("--format")
    p.add_argument("--profile")
    p.add_argument("--at")
    p.add_argument("--every", type=int, default=0)
    p.add_argument("--audio")
    p.add_argument("--wire", action="store_true")
    p.add_argument("--redo", action="store_true")
    p.add_argument("--turns", type=int, default=0, help="stop after this many Blender turns (0 = until finished)")
    p.add_argument("--anyway", action="store_true", help="render even if the check fails")
    a = p.parse_args()
    if a.what == "new":
        new(a.shot, a.src, a.silent)
        return
    shot = Shot(a.shot, a.format)
    tag = f"{shot.format}"
    if a.what == "sheet":
        out = render.sheet(shot)
        from PIL import Image
        F = [n + ".png" for n in json.load(open(os.path.join(out, "order.json"))) if os.path.exists(os.path.join(out, n + ".png"))]
        print(media.grid([(f[:-4], Image.open(os.path.join(out, f))) for f in F], shot.path("review", "character.jpg"), 7, 300))
        return
    m = motion.load(shot)
    if a.what == "check":
        sys.exit(0 if check.report(m) else 1)
    prof = a.profile or ("final" if a.what == "final" else "draft")
    if a.what == "stills":
        F = times(shot, a.at or "0")
        out = render.render(shot, prof, F, "_wire" if a.wire else "_stills", a.redo, int(a.wire), a.turns)
        print(media.contact(shot, out, shot.path("review", f"stills_{prof}_{tag}{'_wire' if a.wire else ''}.jpg")))
        return
    folder = shot.path("renders", f"{prof}_{shot.format}")
    if a.what in ("draft", "final"):
        if not check.report(m) and not a.anyway:
            sys.exit("Fix the movement first (or add --anyway)")
        render.render(shot, prof, range(shot.n), "", a.redo, 0, a.turns)
        if len(media.rendered(folder)) < shot.n:
            sys.exit(f"{len(media.rendered(folder))} of {shot.n} frames: run it again to continue")
        print(media.contact(shot, folder, shot.path("review", f"{prof}_{tag}.jpg"), a.every or max(1, shot.n // 24)))
        a.what = "video"
    if a.what == "video":
        sound = next((p for p in (shot.path("audio", "mix.wav"), shot.path("voice", "voice.wav")) if os.path.exists(p)), None)   # the mix already has the voice
        print(media.video(shot, folder, shot.path("out", f"{prof}_{tag}.mp4"), a.audio or sound))
        print(f"sound: {a.audio or sound or 'none (no audio/mix.wav and no voice yet)'}")
    elif a.what == "closeup":
        F = times(shot, a.at or f"0-{shot.n / shot.fps}")
        print(media.closeup(m, folder, shot.path("review", f"closeup_{tag}.jpg"), F[0], F[-1], a.every or 1))
    elif a.what == "light":
        R = media.edge_light(m, folder)
        if not R:
            sys.exit(f"no frames in {folder}")
        R = R[::a.every or max(1, len(R) // 20)]
        low = [r for r in R if r[2] < r[1] * 1.2]
        for f, c, r, b in R:
            print(f"frame {f:4d}  face {c:5.0f}  edge {r:5.0f} ({(r / max(c, 1) - 1) * 100:+.0f} %)  background {b:5.0f}" + ("   <- weak edge" if r < c * 1.2 else ""))
        print(f"{len(R) - len(low)} of {len(R)} frames have an edge at least 20 % brighter than the face")


if __name__ == "__main__":
    main()
