#!/usr/bin/env python3
"""Checks this machine for animation-engine-3d and says what is missing. Installs nothing.

    python3 animation-engine-3d/doctor.py             everything, including one 3D test picture of the example character, timed
    python3 animation-engine-3d/doctor.py --no-render skip the test picture
Every Blender it starts goes through the engine's queue; if another Blender is open it says so and stops after a minute.
Checks: Python and packages, git, ffmpeg, Blender (version, GPU it can see), memory, free disk, ElevenLabs key present
(yes/no only, never shown), the baked textures and the skill install."""
import argparse
import os
import platform
import shutil
import subprocess as sp
import sys
import time

REPO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
from engine import paths  # noqa: E402
from engine.run_locked import Busy, queued  # noqa: E402

OK, WARN, BAD = "\033[32m✔\033[0m", "\033[33m!\033[0m", "\033[31m✘\033[0m"
problems = []


def say(mark, what, detail=""):
    print(f" {mark} {what:<26} {detail}")
    if mark is BAD:
        problems.append(what)


def mem_gb():
    try:
        if sys.platform == "darwin":
            return int(sp.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout) / 2 ** 30
        if os.name == "nt":
            import ctypes
            b = (ctypes.c_ulonglong * 8)(64)                    # MEMORYSTATUSEX: length and load, then total memory
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(b))
            return b[1] / 2 ** 30
        for l in open("/proc/meminfo"):
            if l.startswith("MemTotal"):
                return int(l.split()[1]) / 2 ** 20
    except (OSError, ValueError):
        pass
    return None


PROBE = ("import bpy,sys;p=bpy.context.preferences.addons['cycles'].preferences;r=[]\n"
         "for k in ('METAL','OPTIX','CUDA','HIP','ONEAPI'):\n"
         "  try:\n    p.compute_device_type=k;p.get_devices();r+=[k+':'+d.name for d in p.devices if d.type==k]\n"
         "  except TypeError: pass\n"
         "print('AE_GPU='+'|'.join(r));sys.stdout.flush()")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-render", action="store_true")
    o = ap.parse_args()
    print(f"animation-engine-3d doctor · {platform.system()} {platform.machine()}")
    r = sp.run([paths.python(), "-c", "import sys;print(*sys.version_info[:3])"], capture_output=True, text=True, encoding="utf-8", errors="replace")      # the one that does the work
    v = tuple(map(int, r.stdout.split()))
    say(OK if v >= (3, 9) else BAD, "Python", ".".join(map(str, v)) + f" ({paths.python()})")
    py = paths.python()
    r = sp.run([py, "-c", "import numpy,PIL,scipy;print(numpy.__version__,PIL.__version__,scipy.__version__)"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    say(OK if r.returncode == 0 else BAD, "numpy / Pillow / scipy", r.stdout.strip() or "missing: run install.sh")
    r = sp.run([py, "-c", "import faster_whisper"], capture_output=True)
    say(OK if r.returncode == 0 else WARN, "faster-whisper (optional)", "" if r.returncode == 0 else "not installed (free voice timing: ./install.sh --whisper)")
    say(OK if shutil.which("git") else BAD, "git", shutil.which("git") or "not found")
    ff = paths.ffmpeg()
    say(OK if ff else BAD, "ffmpeg", ff or "not found: run the installer again (it brings a free copy), or set FFMPEG")
    bl = paths.blender()
    gpu = None
    os.environ.setdefault("AE_WAIT_SECONDS", "60")          # a check should not make anybody wait long
    log = os.path.join(paths.CACHE, "doctor_gpu.log")
    if not bl:
        say(BAD, "Blender", "not found: it is installed apart, free, from blender.org (see README.md), or set BLENDER=/path/to/blender")
    else:
        try:
            queued(log, [bl, "-b", "--factory-startup", "--python-expr", PROBE], timeout=300)
        except Busy as e:
            say(BAD, "Blender is busy", f"found ({bl}), not checked. {e}")
            bl = None
        except sp.TimeoutExpired:
            say(BAD, "Blender", f"{bl} did not answer in 5 minutes")
            bl = None
    if bl:
        out = open(log, errors="replace").read()
        ver = next((l for l in out.splitlines() if l.startswith("Blender ")), "Blender ?")
        major = ver.split()[1].split(".")[0] if len(ver.split()) > 1 else "?"
        say(OK if major == "5" else WARN, "Blender", f"{ver} ({bl})" + ("" if major == "5" else "  - tested on 5.3 only"))
        gpu = next((l[7:] for l in out.splitlines() if l.startswith("AE_GPU=")), "")
        say(OK if gpu else WARN, "GPU seen by Blender", gpu.replace("|", ", ") or "none: Cycles will use the CPU (much slower)")
    m = mem_gb()
    say(OK if (m or 0) >= 16 else WARN, "Memory", f"{m:.0f} GB" + ("" if (m or 0) >= 16 else "  - 16 GB or more recommended") if m else "unknown")
    free = shutil.disk_usage(REPO).free / 2 ** 30
    say(OK if free >= 20 else WARN, "Free disk", f"{free:.0f} GB" + ("" if free >= 20 else "  - a 1-minute final at 1080x1920 needs ~10-20 GB of frames"))
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    key = bool(os.environ.get("ELEVENLABS_API_KEY"))
    if not key:
        for p in (os.path.join(os.getcwd(), ".env"), os.path.join(REPO, ".env")):
            if os.path.exists(p) and any(l.strip().startswith("ELEVENLABS_API_KEY=") and len(l.strip()) > 20 for l in open(p)):
                key = True
    say(OK if key else WARN, "ElevenLabs key", "set" if key else "not set (needed only for the voice step): export ELEVENLABS_API_KEY=...")
    tex = [f for f in ("wood_grain.png", "snow_grain.png") if os.path.exists(os.path.join(paths.TEX, f))]
    say(OK if len(tex) == 2 else WARN, "Textures (flat cards)", "ok" if len(tex) == 2 else "missing, only the flat-card mode needs them: python3 engine/bake_textures.py")
    sk = [p for p in (os.path.expanduser("~/.claude/skills/animation-engine-3d/SKILL.md"), os.path.join(os.getcwd(), ".claude", "skills", "animation-engine-3d", "SKILL.md")) if os.path.exists(p)]
    say(OK if sk else WARN, "Claude Code skill", sk[0] if sk else "not installed: run install.sh")
    if bl and not o.no_render:
        out = os.path.join(paths.CACHE, "doctor")
        shot = os.path.join(out, "shot")
        shutil.rmtree(out, ignore_errors=True)
        toon = os.path.join(REPO, "toon.py")
        sp.run([py, toon, "new", shot], stdout=sp.DEVNULL)
        t = time.time()
        r = sp.run([py, toon, "stills", shot, "--at", "0.6"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        png = os.path.join(shot, "renders", "draft_horizontal_stills", "00018.png")
        if r.returncode == 0 and os.path.exists(png):
            say(OK, "3D test picture", f"960x540 draft: {time.time() - t:.0f} s (Blender start and set included) -> {png}")
        else:
            say(BAD, "3D test picture", (r.stderr or r.stdout).strip()[-400:])
        if gpu:
            print("   (the first final-quality picture with a new Blender takes several minutes more: Cycles compiles its GPU kernels once)")
    print()
    if problems:
        print("Fix these first:", ", ".join(problems))
        sys.exit(1)
    print("Ready. In Claude Code type /animation-engine-3d")


if __name__ == "__main__":
    main()
