"""Starts Blender for a shot: one job at a time, in short turns, resumable, never mixing two versions of the shot in one folder."""
import hashlib
import json
import os
import re
import subprocess
import sys
import time

from .config import ROOT, merge

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from engine import paths  # noqa: E402
from engine.run_locked import queued  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def fingerprint(shot, profile, wire=0):
    """changes when anything that affects the picture changes"""
    h = hashlib.sha1()
    c = merge({}, shot.cfg)
    c.pop("guard", None)
    prof = c.pop("render")[profile]
    h.update(json.dumps([c, prof, shot.format, wire], sort_keys=True).encode())
    extra = [n for n in (c["mouth"]["provider"], c["finish"].get("module")) if n and n.endswith(".py")]
    files = [shot.path(n) for n in ("motion.py", "world.py", c["character"], *extra)]
    files += [os.path.join(HERE, n) for n in sorted(os.listdir(HERE)) if n.endswith(".py") and n not in ("check.py", "media.py", "render.py")]
    h.update(json.dumps(shot.lines).encode())            # the words that are really used, not the file
    for p in files:
        if os.path.exists(p):
            h.update(open(p, "rb").read())
    return h.hexdigest()


def memory():
    """(swap in MB, pressure level 1 = fine) or (None, None) if it cannot be read"""
    try:
        if sys.platform == "darwin":
            s = subprocess.run(["sysctl", "-n", "vm.swapusage", "kern.memorystatus_vm_pressure_level"], capture_output=True, text=True).stdout
            return float(re.search(r"used = ([\d.]+)M", s).group(1)), int(s.split()[-1])
        k = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
        return (k["SwapTotal"] - k["SwapFree"]) / 1024, 1
    except Exception:
        return None, None


def guard(shot):
    lim = shot.cfg["guard"].get("max_swap_mb")
    s, p = memory()
    if lim and s is not None and (s > lim or p != 1):
        sys.exit(f"STOPPED: the computer is short of memory (swap {s:.0f} MB, limit {lim}; pressure level {p}). Close something and run the same command again: finished frames are kept")


def set_aside(folder):
    """never deletes: renames the old frames"""
    k = 1
    while os.path.exists(f"{folder}_old{k}"):
        k += 1
    os.rename(folder, f"{folder}_old{k}")
    print(f"older version kept in {folder}_old{k}")


def blender(args, log):
    """one Blender at a time (engine/run_locked.py; AE_RUNNER = your own queue)"""
    b = paths.blender()
    if not b:
        sys.exit("Blender not found: install it from blender.org (free) or set BLENDER=/path/to/blender")
    cmd = [b, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "bl_run.py"), "--", *map(str, args)]
    return queued(log, cmd)


def tail(log, n=14):
    L = [l for l in open(log, errors="replace").read().splitlines() if l.strip()]
    return "\n".join(L[-n:])


def render(shot, profile, frames, tag="", redo=False, wire=0, turns=0):
    """renders the frames that are missing and returns their folder"""
    out = shot.path("renders", f"{profile}_{shot.format}{tag}")
    fp, fpath = fingerprint(shot, profile, wire), os.path.join(out, "version.json")
    if os.path.isdir(out) and os.listdir(out):
        same = os.path.exists(fpath) and json.load(open(fpath))["fingerprint"] == fp
        if redo or (not same and profile != "final"):
            set_aside(out)
        elif not same:
            sys.exit(f"STOPPED: the shot changed since the frames in {out} were rendered. Add --redo to start again (the old ones are kept in another folder)")
    os.makedirs(out, exist_ok=True)
    json.dump(dict(fingerprint=fp, profile=profile, format=shot.format, **shot.cfg["render"][profile]), open(fpath, "w"), indent=1)
    lst, log = os.path.join(out, "todo.json"), os.path.join(out, "log.txt")
    json.dump(sorted(set(frames)), open(lst, "w"))

    def left():
        return [f for f in sorted(set(frames)) if not os.path.exists(os.path.join(out, f"{f:05d}.png"))]
    k = 0
    while left() and (not turns or k < turns):
        guard(shot)
        n, t = len(left()), time.time()
        rc = blender(["--project", shot.dir, "--out", out, "--frames", lst, "--format", shot.format, "--profile", profile, "--max", shot.cfg["guard"]["turn_seconds"], "--wire", wire], log)
        k += 1
        if rc or len(left()) == n:
            sys.exit(f"Blender failed (code {rc}). Last lines of {log}:\n{tail(log)}")
        print(f"turn {k}: {n - len(left())} frames in {time.time() - t:.0f} s, {len(left())} left", flush=True)
    return out


def sheet(shot):
    out = shot.path("renders", "character")
    h = hashlib.sha1(json.dumps(shot.character, sort_keys=True).encode())
    for n in ("bl_run.py", "build.py", "character.py", "finish.py", "poses.py"):
        h.update(open(os.path.join(HERE, n), "rb").read())
    fpath = os.path.join(out, "version.json")
    if os.path.isdir(out) and os.listdir(out) and not (os.path.exists(fpath) and json.load(open(fpath))["fingerprint"] == h.hexdigest()):
        set_aside(out)
    os.makedirs(out, exist_ok=True)
    json.dump(dict(fingerprint=h.hexdigest()), open(fpath, "w"))
    guard(shot)
    log = os.path.join(out, "log.txt")
    if blender(["--mode", "sheet", "--project", shot.dir, "--out", out, "--max", shot.cfg["guard"]["turn_seconds"]], log):
        sys.exit(f"Blender failed. Last lines of {log}:\n{tail(log)}")
    return out
