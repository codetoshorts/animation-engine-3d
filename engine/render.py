#!/usr/bin/env python3
"""Render a project in short, resumable turns, one job at a time (through run_locked.py).

    python3 -m engine.render PROJECT                     final: every shot at 1080x1920, then optics, black-frame check, montage
    python3 -m engine.render PROJECT --shots 3,4         only those shots (no montage)
    python3 -m engine.render PROJECT --preview           cheap preview: 432x768, 12 samples (renders/preview)
    python3 -m engine.render PROJECT status              what is missing (renders nothing)
    python3 -m engine.render PROJECT accept 3 4          mark complete shots as good with the current code
    python3 -m engine.render PROJECT montage             only the montage
Options: --res 1080 --samples 40 --batch 12 (frames per turn) --redo (start the listed shots again) --no-blur

RESUMABLE: stop it any time (Ctrl+C) and run it again; finished frames are kept. If the code changes while a shot is
half done, that shot is moved to renders/<mode>/old/ and rendered again in full (no mixed versions inside a shot).
A shot that is already complete is never touched; at the end you get a warning if it was made with older code.
Isolated black frames (a known Cycles hiccup) are moved away and rendered once more."""
import argparse
import glob
import hashlib
import json
import os
import subprocess as sp
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    import numpy  # noqa: F401  (install.sh puts numpy/Pillow/scipy in the repo's .venv)
except ImportError:  # plain python3 without numpy: run this script again with the .venv python
    _d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(3):
        for _v in (os.path.join(_d, ".venv", "bin", "python"), os.path.join(_d, ".venv", "Scripts", "python.exe")):
            if os.path.exists(_v) and os.path.abspath(sys.executable) != _v and os.path.isfile(sys.argv[0]):
                if os.name == "nt":          # Windows: execv would give the terminal back before the work is done
                    import subprocess
                    sys.exit(subprocess.call([_v, os.path.abspath(sys.argv[0]), *sys.argv[1:]]))
                os.execv(_v, [_v, os.path.abspath(sys.argv[0]), *sys.argv[1:]])
        _d = os.path.dirname(_d)
    raise
sys.path.insert(0, REPO)
from engine import paths  # noqa: E402
from engine.shots import Plan  # noqa: E402


def good_png(p):
    try:
        with open(p, "rb") as f:
            f.seek(-12, 2)
            return f.read(12)[4:8] == b"IEND"
    except OSError:
        return False


class Job:
    def __init__(self, proj, mode, res, samples, batch, blur):
        self.proj = os.path.abspath(proj)
        self.P = Plan(self.proj)
        self.mode, self.res, self.samples, self.batch, self.blur = mode, res, samples, batch, blur
        self.out = os.path.join(self.proj, "renders", mode)
        self.raw, self.graded = os.path.join(self.out, "raw"), os.path.join(self.out, "frames")
        self.log = os.path.join(self.out, "log.txt")
        self.hfile = os.path.join(self.out, "fingerprints.json")
        self.hu = json.load(open(self.hfile)) if os.path.exists(self.hfile) else {}

    # -------------------------------------------------------------- bookkeeping
    def fingerprint(self):
        h = hashlib.md5()
        F = sorted(glob.glob(os.path.join(self.proj, "*.py"))) + [os.path.join(self.proj, "shots.json")]
        F += sorted(glob.glob(os.path.join(self.proj, "cards", "*.png"))) + sorted(glob.glob(os.path.join(REPO, "engine", "*.py")))
        for p in F:
            if os.path.exists(p):
                h.update(open(p, "rb").read())
        h.update(f"{self.res}/{self.samples}/{self.blur}".encode())
        return h.hexdigest()[:10]

    def note(self, k, h):
        self.hu[str(k)] = h
        os.makedirs(self.out, exist_ok=True)
        json.dump(self.hu, open(self.hfile + ".tmp", "w"))
        os.replace(self.hfile + ".tmp", self.hfile)

    def path(self, k, f):
        return os.path.join(self.raw, f"u{k}", f"{f:05d}.png")

    def missing(self, k):
        g, n = self.P.span(k)
        return [f for f in range(n) if not good_png(self.path(k, g + f))]

    def set_aside(self, p):
        if os.path.exists(p):
            d = os.path.join(self.out, "old")
            os.makedirs(d, exist_ok=True)
            os.rename(p, os.path.join(d, time.strftime("%m%d_%H%M%S_") + os.path.basename(p)))

    def locked(self, cmd):
        return sp.run([sys.executable, os.path.join(REPO, "engine", "run_locked.py"), self.log, "--", *cmd], stdin=sp.DEVNULL).returncode

    # -------------------------------------------------------------- work
    def status(self):
        t = 0
        h = self.fingerprint()
        for k in sorted(self.P.shots):
            q = len(self.missing(k))
            n = self.P.span(k)[1]
            t += q
            old = "" if self.hu.get(str(k), h) == h else "   (made with older code)"
            print(f"shot {k:>2}: {n - q:4d}/{n}{old}")
        print(f"missing {t} of {self.P.total} frames")

    def render(self, ks, redo=False):
        bl = paths.blender()
        if not bl:
            sys.exit("Blender not found: set BLENDER=/path/to/blender (see .env.example)")
        os.makedirs(self.out, exist_ok=True)
        if redo:
            for k in ks:
                self.set_aside(os.path.join(self.raw, f"u{k}"))
        total = sum(len(self.missing(k)) for k in ks)
        done, t0, first = 0, time.time(), None
        print(f"missing {total} frames", flush=True)
        for k in ks:
            g, n = self.P.span(k)
            stuck = 0
            while True:
                F = self.missing(k)
                if not F:
                    break
                h = self.fingerprint()
                if len(F) < n and self.hu.get(str(k)) != h:
                    print(f"shot {k}: code changed with the shot half done; rendering it again in full", flush=True)
                    self.set_aside(os.path.join(self.raw, f"u{k}"))
                    F = self.missing(k)
                self.note(k, h)
                a = F[0]
                b = min(n, a + self.batch)
                self.locked([bl, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(REPO, "engine", "bl_render.py"), "--",
                             "--project", self.proj, "--shot", str(k), "--res", str(self.res), "--samples", str(self.samples),
                             "--blur", "1" if self.blur else "0", "--out", self.raw, "--start", str(a), "--end", str(b), "--limit", "175"])
                q = len(F) - len(self.missing(k))
                done += q
                stuck = stuck + 1 if q == 0 else 0
                if first is None:  # the first turn can include the one-time GPU kernel compile: keep it out of the estimate
                    first = (time.time(), done)
                    note = "  (first turn: may include a one-time GPU kernel compile)" if time.time() - t0 > 60 else ""
                    s = (time.time() - t0) / max(1, done)
                else:
                    note = ""
                    s = (time.time() - first[0]) / max(1, done - first[1])
                print(f"{time.strftime('%H:%M')} shot {k}: {n - len(F) + q}/{n}   left {total - done} (about {(total - done) * s / 3600:.1f} h at {s:.1f} s/frame){note}", flush=True)
                if stuck >= 2:
                    sys.exit(f"STOPPED: shot {k} is not moving; read the end of {self.log}")
        return t0

    def optics(self):
        self.locked([paths.python(), os.path.join(REPO, "engine", "optics.py"), self.raw, self.graded, "6"])

    def black_check(self, ks):
        from engine import review
        bad = {}
        for k in ks:
            m = review.black_frames(os.path.join(self.raw, f"u{k}"))
            if m:
                bad[k] = m
        return bad

    def montage(self):
        voice = next((p for p in (os.path.join(self.proj, "voice", "voice.wav"), os.path.join(self.proj, "voice.wav")) if os.path.exists(p)), None)
        music = next((p for p in glob.glob(os.path.join(self.proj, "audio", "*.wav")) + glob.glob(os.path.join(self.proj, "audio", "*.mp3"))), None)
        out = os.path.join(self.proj, "out", "short.mp4" if self.mode == "final" else "preview.mp4")
        cmd = [paths.python(), os.path.join(REPO, "engine", "montage.py"), self.graded, out, "--fps", str(self.P.fps), "--frames", str(self.P.total)]
        if voice:
            cmd += ["--voice", voice]
        if music:
            cmd += ["--music", music]
        if self.locked(cmd):
            sys.exit(f"STOPPED: montage failed; read {self.log}")
        print("VIDEO:", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("cmd", nargs="*", help="status | accept K... | montage")
    ap.add_argument("--shots", default="")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--res", type=int, default=None)
    ap.add_argument("--samples", type=int, default=None)
    ap.add_argument("--batch", type=int, default=12)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--no-blur", action="store_true")
    o = ap.parse_args()
    mode = "preview" if o.preview else "final"
    J = Job(o.project, mode, o.res or (432 if o.preview else 1080), o.samples or (12 if o.preview else 40), o.batch, not o.no_blur)
    if o.cmd[:1] == ["status"]:
        return J.status()
    if o.cmd[:1] == ["accept"]:
        for k in o.cmd[1:]:
            if not J.missing(int(k)):
                J.note(int(k), J.fingerprint())
                print("accepted shot", k)
        return
    if o.cmd[:1] == ["montage"]:
        return J.montage()
    ks = [int(x) for x in o.shots.split(",") if x] or sorted(J.P.shots)
    bad = [k for k in ks if k not in J.P.shots]
    if bad:
        sys.exit(f"no shot {bad}; shots are {sorted(J.P.shots)}")
    t0 = J.render(ks, o.redo)
    J.optics()
    black = J.black_check(ks)
    if black and os.environ.get("AE_REPAIRED") != "1":
        print("black frames, rendering them once more:", black, flush=True)
        for k, fs in black.items():
            for f in fs:
                for d in (J.raw, J.graded):
                    J.set_aside(os.path.join(d, f"u{k}", f"{f:05d}.png"))
        env = dict(os.environ, AE_REPAIRED="1")
        sys.exit(sp.run([sys.executable, os.path.abspath(__file__), *sys.argv[1:]], env=env).returncode)
    if black:
        print("WARNING, frames with a black area; look at them and, if they are broken, use --redo on that shot:", black)
    h = J.fingerprint()
    old = [k for k in ks if J.hu.get(str(k)) != h]
    if old:
        print("WARNING: made with older code (redo them only if those shots changed):", *old)
    if not o.shots:
        J.montage()
    print(f"DONE in {(time.time() - t0) / 3600:.2f} h")


if __name__ == "__main__":
    main()
