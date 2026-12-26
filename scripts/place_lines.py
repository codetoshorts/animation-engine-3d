#!/usr/bin/env python3
"""Puts each line of the voice at the second where the action needs it. Free, no new take.

    python3 scripts/place_lines.py SHOT --at 0.3,2.1,3.65        one start time per line of script.txt

Trimming removes the silences; a character who jumps needs some of them back. This cuts voice.wav between the lines (never inside one),
moves each piece, and rewrites timings.json. It always starts from the first voice (voice/tight.wav, timings_tight.json), so repeat it
as often as you like. After a new take (voice_post.py or voice_local.py) it notices that voice.wav is new and starts from that one."""
import argparse
import hashlib
import json
import os
import shutil
import sys

try:
    import numpy as np
except ImportError:
    _v = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".venv", *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
    if os.path.exists(_v) and ".venv" not in sys.prefix:
        if os.name == "nt":          # Windows: execv would give the terminal back before the work is done
            import subprocess
            sys.exit(subprocess.call([_v, os.path.abspath(__file__), *sys.argv[1:]]))
        os.execv(_v, [_v, os.path.abspath(__file__), *sys.argv[1:]])
    sys.exit("numpy is missing: run install.sh")

from _common import NO_VOICE, need
from voice_post import SR, read, write


def mark(f):
    with open(f, "rb") as h:
        return hashlib.sha1(h.read()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("project")
    p.add_argument("--at", required=True)
    p.add_argument("--fresh", action="store_true", help="the voice is new: forget the earlier one (kept as *_before)")
    a = p.parse_args()
    v, tj = os.path.join(a.project, "voice"), os.path.join(a.project, "timings.json")
    wav, wt, tt = os.path.join(v, "voice.wav"), os.path.join(v, "tight.wav"), os.path.join(v, "timings_tight.json")
    need(wav, "The voice", NO_VOICE)
    need(tj, "timings.json", NO_VOICE)
    mine = os.path.join(v, "placed.txt")                       # fingerprint of the voice.wav this script wrote last
    if os.path.exists(wt) and os.path.exists(mine) and not a.fresh:
        with open(mine) as f:
            a.fresh = f.read().strip() != mark(wav)
        if a.fresh:
            print("voice.wav is a new recording: starting from it (the earlier one is kept as voice/tight_before.wav)")
    if a.fresh and os.path.exists(wt):
        for f in filter(os.path.exists, (wt, tt)):
            os.replace(f, os.path.join(v, os.path.basename(f).replace("tight", "tight_before")))
    if not os.path.exists(wt):
        shutil.copy(wav, wt)
        shutil.copy(tj, tt)
    need(tt, "The first timing", "Add --fresh to start again from the voice you have now.")
    x, T = read(wt), json.load(open(tt, encoding="utf-8"))
    at = [float(q) for q in a.at.split(",")]
    if len(at) != len(T):
        sys.exit(f"{len(T)} lines but {len(at)} times")
    cut = [max(0., T[0]["t0"] - .05)] + [(p["t1"] + q["t0"]) / 2 for p, q in zip(T, T[1:])] + [len(x) / SR]
    for i, t in enumerate(at):
        end = t + T[i]["t1"] - T[i]["t0"]
        if i + 1 < len(at) and end > at[i + 1]:
            sys.exit(f"line {T[i]['n']} would last until {end:.2f} s and the next one starts at {at[i + 1]:.2f} s")
    out = np.zeros(int((at[-1] + len(x) / SR - T[-1]["t0"] + .3) * SR), np.float32)
    for i, L in enumerate(T):
        d = at[i] - L["t0"]
        s = x[int(cut[i] * SR):int(cut[i + 1] * SR)].copy()
        k = min(int(.006 * SR), len(s) // 2)
        s[:k] *= np.linspace(0, 1, k)
        s[-k:] *= np.linspace(1, 0, k)
        j = int((cut[i] + d) * SR)
        if j < 0:
            s, j = s[-j:], 0
        out[j:j + len(s)] += s[:len(out) - j]
        for w in L["words"]:
            w["t0"], w["t1"] = round(w["t0"] + d, 3), round(w["t1"] + d, 3)
            if "letters" in w:
                w["letters"] = [[c, round(p + d, 3), round(q + d, 3)] for c, p, q in w["letters"]]
        L["t0"], L["t1"] = L["words"][0]["t0"], L["words"][-1]["t1"]
    write(out, wav)
    with open(mine, "w") as f:
        f.write(mark(wav))
    json.dump(T, open(tj, "w"), ensure_ascii=False, indent=1)
    for L in T:
        print(L["n"], " ".join(f"{w['word']}@{w['t0']:.2f}" for w in L["words"]))


if __name__ == "__main__":
    main()
