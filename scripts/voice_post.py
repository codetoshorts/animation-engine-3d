#!/usr/bin/env python3
"""Local post-processing of an ElevenLabs take (no credits spent):
  characters -> words (skips [tags]) -> long pauses trimmed -> optional atempo -> voice/voice.wav + timings.json

    python3 scripts/voice_post.py PROJECT [--take 1] [--tempo 1.0] [--keep 0.09]

Word times come from the character alignment that ElevenLabs returns (exact for the script's words), mapped through
the cuts. Then every word that follows a real pause is anchored to the moment the voice comes back (5 ms energy),
and the last word ends where the voice fades out.

Optional PROJECT/voice_fix.json (empty by default) for hand fixes after you listened:
  {"fix": [[word_index, "word", seconds_in_take]],   where the alignment starts a word late
   "keep_beat": {"word": seconds},                    pause kept after a sentence ending in that word (comic beats)
   "pad": {"word": seconds},                          extra digital silence after that word
   "lifts": [[word_index, "word", dB]]}               raise a sentence ending that drops too low"""
import argparse
import json
import os
import sys
import re
import subprocess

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
    sys.exit("numpy is missing: run install.sh")

import numpy as np

from _common import narration, ffmpeg, need

SR = 48000


def norm(w):
    w = w.lower()
    for a, b in zip("áéíóúñüàèìòùç", "aeiounuaeiouc"):
        w = w.replace(a, b)
    return re.sub(r"[^a-z0-9]", "", w)


def read(f):
    need(f, "The sound file", "Check its name and folder.")
    r = subprocess.run([ffmpeg(), "-v", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit(f"ffmpeg cannot read any sound in {f}")
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def write(x, f):
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", f], input=x.astype(np.float32).tobytes(), check=True)


def words_from_alignment(al):
    W, w, t0, te, depth, let = [], "", None, None, 0, []
    for c, a, b in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if c == "[":
            depth += 1
        if depth:
            depth -= c == "]"
            continue
        if c.isspace():
            if w:
                W.append((w, t0, te, let))
            w, t0, let = "", None, []
        else:
            t0 = a if t0 is None else t0
            w += c
            te = b
            let.append((c, a, b))
    if w:
        W.append((w, t0, te, let))
    return W


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--take", type=int, default=1)
    ap.add_argument("--tempo", type=float, default=1.0, help="atempo after trimming (1.0 = none)")
    ap.add_argument("--keep", type=float, default=0.09, help="pause kept after punctuation (s)")
    ap.add_argument("--keep-in", type=float, default=0.05, help="pause kept between words (s)")
    ap.add_argument("--gap-min", type=float, default=0.075, help="shortest gap that gets trimmed (s)")
    o = ap.parse_args()
    P = os.path.abspath(o.project)
    vd = os.path.join(P, "voice")
    fixp = os.path.join(P, "voice_fix.json")
    FX = json.load(open(fixp)) if os.path.exists(fixp) else {}
    KEEP_BEAT, PAD = FX.get("keep_beat", {}), FX.get("pad", {})
    x = read(os.path.join(vd, f"take{o.take}.wav"))
    al = json.load(open(os.path.join(vd, f"take{o.take}_align.json")))["alignment"]
    W = words_from_alignment(al)
    LIN = narration(P)
    REF = [(n, w) for n, t in LIN for w in t.split()]
    if [norm(w) for _, w in REF] != [norm(w[0]) for w in W]:
        a, b = [norm(w) for _, w in REF], [norm(w[0]) for w in W]
        i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
        raise SystemExit(f"the take does not match the script at word {i}: script {a[i:i + 4]} vs take {b[i:i + 4]}")
    SPAN = {i: (W[i][1], W[i][2]) for i in range(len(REF))}
    hop, win = int(0.005 * SR), int(0.02 * SR)
    env = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, mode="same"))[::hop]
    on = env > 0.04 * float(np.percentile(env, 95))
    runs, k = [], 0
    while k < len(on):
        if not on[k]:
            j = k
            while j < len(on) and not on[j]:
                j += 1
            runs.append((k * hop / SR, j * hop / SR))
            k = j
        else:
            k += 1
    first_on, last_on = np.where(on)[0][0] * hop / SR, np.where(on)[0][-1] * hop / SR
    for g0, g1 in runs:          # a word after a real pause starts when the voice comes back
        if g1 - g0 < 0.10 or g0 <= first_on or g1 >= last_on:
            continue
        nxt = min(range(len(REF)), key=lambda i: abs(SPAN[i][0] - g1))
        if abs(SPAN[nxt][0] - g1) < 0.25:
            SPAN[nxt] = (g1 - 0.02, max(SPAN[nxt][1], g1 + 0.05))
            if nxt > 0:
                SPAN[nxt - 1] = (SPAN[nxt - 1][0], min(SPAN[nxt - 1][1], g0 + 0.02))
    SPAN[0] = (first_on, SPAN[0][1])
    SPAN[len(REF) - 1] = (SPAN[len(REF) - 1][0], last_on)
    for i, w, t in FX.get("fix", []):
        assert norm(REF[i][1]) == norm(w), (i, REF[i])
        SPAN[i] = (t, max(SPAN[i][1], t + 0.05))
    pads, segs, cur = [], [], max(0.0, first_on - 0.03)
    for g0, g1 in runs:
        if g1 - g0 < o.gap_min or g0 <= first_on or g1 >= last_on:
            continue
        prev = max((i for i in range(len(REF)) if SPAN[i][1] <= g0 + 0.15), default=None)
        key = norm(REF[prev][1]) if prev is not None else ""
        punct = prev is not None and re.search(r"[.,!?:;…\"”]$", REF[prev][1])
        keep = min(KEEP_BEAT.get(key, o.keep) if punct else o.keep_in, g1 - g0)
        segs.append((cur, g0 + keep * 0.45))
        cur = g1 - keep * 0.55
        pads.append(PAD.get(key, 0.0))
    segs.append((cur, min(len(x) / SR, last_on + 0.12)))
    xf = int(0.008 * SR)
    out = np.zeros(0, np.float32)
    tmap = []
    for (a, b), pad in zip(segs, [0.0] + pads):
        out = np.concatenate([out, np.zeros(int(pad * SR), np.float32)])
        s = x[int(a * SR):int(b * SR)].copy()
        if len(out) >= xf and len(s) > xf:
            r = np.linspace(0, 1, xf, dtype=np.float32)
            tmap.append((a, b, (len(out) - xf) / SR))
            out[-xf:] = out[-xf:] * (1 - r) + s[:xf] * r
            out = np.concatenate([out, s[xf:]])
        else:
            tmap.append((a, b, len(out) / SR))
            out = np.concatenate([out, s])

    def m_end(t):
        for a, b, d in tmap:
            if t <= b:
                return d + max(t - a, 0)
        a, b, d = tmap[-1]
        return d + (b - a)

    def m_start(t):          # a start inside a removed gap goes to the next kept piece
        for a, b, d in tmap:
            if t < a:
                return d
            if t <= b:
                return d + (t - a)
        a, b, d = tmap[-1]
        return d + (b - a)

    for i, w, db in FX.get("lifts", []):
        assert norm(REF[i][1]) == norm(w), (i, w, REF[i])
        k0, k1 = int((m_start(SPAN[i][0]) - 0.08) * SR), int((m_end(SPAN[i][1]) + 0.02) * SR)
        e = np.zeros(len(out))
        e[max(0, k0):k1] = db
        r = int(0.04 * SR)
        out *= (10 ** (np.convolve(e, np.hanning(r) / np.hanning(r).sum(), mode="same") / 20)).astype(np.float32)
    out /= max(1.0, np.abs(out).max() / 0.95)
    clean = os.path.join(vd, "voice_clean.wav")
    final = os.path.join(vd, "voice.wav")
    write(out, clean)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", clean, "-af", f"atempo={o.tempo}", "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", final], check=True)
    T = []
    for n, t in LIN:
        words = []
        for i in [i for i, (nn, _) in enumerate(REF) if nn == n]:
            a, b = m_start(SPAN[i][0]) / o.tempo, m_end(SPAN[i][1]) / o.tempo
            words.append({"word": REF[i][1], "t0": round(a, 3), "t1": round(max(b, a + 0.04), 3), "_i": i})
        T.append({"n": n, "text": t, "t0": words[0]["t0"], "t1": words[-1]["t1"], "words": words})
    flat = [w for L in T for w in L["words"]]
    for p, q in zip(flat, flat[1:]):
        if p["t1"] > q["t0"]:
            p["t1"] = q["t0"]
    for w in flat:            # when each letter sounds, stretched to the final span of its word: a mouth provider can use it
        q = W[w.pop("_i")]
        k = (w["t1"] - w["t0"]) / max(q[2] - q[1], 1e-6)
        w["letters"] = [[c, round(w["t0"] + (a - q[1]) * k, 3), round(w["t0"] + (b - q[1]) * k, 3)] for c, a, b in q[3]]
    for L in T:
        L["t0"], L["t1"] = L["words"][0]["t0"], L["words"][-1]["t1"]
    json.dump(T, open(os.path.join(P, "timings.json"), "w"), ensure_ascii=False, indent=1)
    dur = len(out) / SR / o.tempo
    print(f"take{o.take}: raw {len(x) / SR:.2f} s -> trimmed {len(out) / SR:.2f} s -> voice.wav {dur:.2f} s (atempo {o.tempo}); "
          f"{len(REF)} words, {len(REF) / max(1e-6, T[-1]['t1'] - T[0]['t0']):.2f} words/s")
    for L in T:
        print(L["n"], " ".join(f"{w['word']}@{w['t0']:.2f}" for w in L["words"]))


if __name__ == "__main__":
    main()
