#!/usr/bin/env python3
"""Frames + voice (+ your music/effects) -> vertical mp4 (H.264, 1080x1920 by default).

    python3 engine/montage.py FRAMES_FOLDER out.mp4 [--voice voice.wav] [--music music.wav --music-db -18] [--fps 30] [--frames N] [--res 1080]
FRAMES_FOLDER may contain u1, u2... subfolders; frames are taken in frame-number order. Missing frames stop it."""
import argparse
import glob
import os
import re
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import paths  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames")
    ap.add_argument("out")
    ap.add_argument("--voice")
    ap.add_argument("--music")
    ap.add_argument("--music-db", type=float, default=-18)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--frames", dest="n", type=int, default=None)
    ap.add_argument("--res", type=int, default=1080)
    ap.add_argument("--crf", type=int, default=17)
    o = ap.parse_args()
    ff = paths.ffmpeg()
    if not ff:
        sys.exit("ffmpeg not found (install it or set FFMPEG)")
    F = [p for p in glob.glob(os.path.join(o.frames, "**", "[0-9]*.png"), recursive=True) if "_tmp" not in p]
    by = {int(re.findall(r"\d+", os.path.basename(p))[0]): p for p in F}
    n = o.n or (max(by) + 1 if by else 0)
    miss = [f for f in range(n) if f not in by]
    if miss:
        sys.exit(f"STOPPED: {len(miss)} frames missing (first: {miss[:10]})")
    os.makedirs(os.path.dirname(os.path.abspath(o.out)), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        lst = os.path.join(td, "list.txt")
        with open(lst, "w") as f:
            for k in range(n):
                f.write(f"file '{os.path.abspath(by[k])}'\nduration {1 / o.fps:.6f}\n")
        cmd = [ff, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst]
        filt, maps = [], ["-map", "0:v"]
        if o.voice:
            cmd += ["-i", o.voice]
        if o.music:
            cmd += ["-stream_loop", "-1", "-i", o.music]
        if o.voice and o.music:
            filt = ["-filter_complex", f"[2:a]volume={o.music_db}dB[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]"]
            maps += ["-map", "[a]"]
        elif o.voice:
            maps += ["-map", "1:a"]
        elif o.music:
            filt = ["-filter_complex", f"[1:a]volume={o.music_db}dB[a]"]
            maps += ["-map", "[a]"]
        w, h = o.res, o.res * 16 // 9
        cmd += filt + maps + ["-vf", f"scale={w}:{h}:flags=lanczos,format=yuv420p", "-r", str(o.fps), "-c:v", "libx264", "-preset", "slow",
                              "-crf", str(o.crf), "-c:a", "aac", "-b:a", "192k", "-t", f"{n / o.fps:.3f}", "-movflags", "+faststart", o.out]
        r = sp.run(cmd)
        if r.returncode:
            sys.exit(r.returncode)
    print("wrote", o.out, f"{n} frames, {n / o.fps:.2f} s")


if __name__ == "__main__":
    main()
