#!/usr/bin/env python3
"""Run ONE heavy job at a time (render, optics, montage).

    python3 -m engine.run_locked <log file> -- <command ...>

The lock is a folder created atomically (mkdir). While holding it, the job also checks that no other
Blender/ffmpeg is running on the machine; if one is, it releases the lock and waits. The lock is always released.
It says at once what it is waiting for, and it gives up after AE_WAIT_SECONDS (default 300; 0 = do not wait).
Lock path: AE_LOCK env var, default <repo>/.cache/render.lock
"""
import os
import shlex
import signal
import subprocess
import sys
import threading
import time

try:
    from engine.paths import CACHE
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from engine.paths import CACHE

LOCK = os.environ.get("AE_LOCK") or os.path.join(CACHE, "render.lock")
BUSY = ("blender", "ffmpeg")


class Busy(SystemExit):
    """gave up waiting. If nobody catches it, the program ends with this message and no traceback"""


def max_wait():
    try:
        return max(0., float(os.environ.get("AE_WAIT_SECONDS") or 300))
    except ValueError:
        raise SystemExit("AE_WAIT_SECONDS must be a number of seconds, for example 600")


def busy():
    """another heavy process on this machine? Says it in words. (macOS/Linux: ps; Windows: tasklist)"""
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower().splitlines()
            return next((f"another {b} is running" for l in out for b in BUSY if l.startswith(b)), None)
        out = subprocess.run(["ps", "-axo", "pid=,ucomm="], capture_output=True, text=True).stdout.splitlines()
        for l in out:
            pid, _, name = l.strip().partition(" ")
            name = name.strip().lower()
            if name.startswith("ffmpeg"):
                return f"another ffmpeg is working (process {pid})"
            if name.startswith("blender"):
                a = subprocess.run(["ps", "-o", "args=", "-p", pid], capture_output=True, text=True).stdout.split()
                if "-b" in a or "--background" in a:
                    return f"another Blender is rendering (process {pid})"
                return f"Blender is open (process {pid}). Save your work and close Blender"
    except OSError:
        pass
    return None


def acquire(poll=0.05):
    os.makedirs(os.path.dirname(os.path.abspath(LOCK)), exist_ok=True)
    limit = max_wait()
    time.sleep(float(os.environ.get("AE_LOCK_PAUSE") or 0.3))
    t0, told, why0 = time.monotonic(), 0., None
    while True:
        try:
            os.mkdir(LOCK)
            why = busy()
            if not why:
                return
            os.rmdir(LOCK)
            nap = 0.5
        except FileExistsError:
            why, nap = "another job of this engine has the turn", poll
        now = time.monotonic() - t0
        if now >= limit:
            extra = f" If nothing is running, an earlier job was cut off: delete the empty folder {LOCK}." if os.path.isdir(LOCK) else ""
            raise Busy(f"STOPPED after waiting {now:.0f} s: {why}. Only one heavy job runs at a time.{extra} "
                       "Then run the same command again: finished frames are kept. To wait longer: AE_WAIT_SECONDS=1800")
        if why != why0 or now - told >= 60:
            print(f"WAITING: {why}. I wait up to {limit - now:.0f} s more", flush=True)
            why0, told = why, now
        time.sleep(min(nap, max(.01, limit - now)))


def release():
    try:
        os.rmdir(LOCK)
    except OSError:
        pass


def _stop(*_):
    raise SystemExit("STOPPED from outside: the turn is free again")


def run(log, cmd, timeout=None):
    main = threading.current_thread() is threading.main_thread()
    old = signal.signal(signal.SIGTERM, _stop) if main else None        # a cut-off job must not keep the lock
    try:
        acquire()
        try:
            os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)
            with open(log, "a") as f:
                f.write(f"[run_locked] start {time.strftime('%H:%M:%S')} {' '.join(cmd)[:200]}\n")
                f.flush()
                r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout)
                f.write(f"[run_locked] end {time.strftime('%H:%M:%S')} code {r.returncode}\n")
            return r.returncode
        finally:
            release()
    finally:
        if main:
            signal.signal(signal.SIGTERM, old or signal.SIG_DFL)


def queued(log, cmd, timeout=None):
    """empties the log and runs cmd in the queue. AE_RUNNER (optional) = your own queue, e.g. AE_RUNNER='python3 my_queue.py {log} --'"""
    os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)
    open(log, "w").close()
    r = os.environ.get("AE_RUNNER")
    if r:
        return subprocess.run([x.replace("{log}", log) for x in shlex.split(r)] + cmd, timeout=timeout).returncode
    return run(log, cmd, timeout)


if __name__ == "__main__":
    if "--" not in sys.argv or sys.argv.index("--") != 2:
        sys.exit(__doc__)
    sys.exit(run(sys.argv[1], sys.argv[3:]))
