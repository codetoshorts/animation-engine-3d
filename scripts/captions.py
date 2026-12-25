#!/usr/bin/env python3
"""Captions in frames, glued to the cuts (optional: "clean" shorts have none).

    python3 scripts/captions.py SHOT [--words 3] [--snap 4]  -> SHOT/captions.json  [{"f0", "f1", "text"}]  and captions.srt
Each caption runs from the start of its first word to the start of the next caption; a caption that would start
within --snap frames of a cut starts exactly on the cut.
Works with both modes: a 3D shot (shot.json, one take) and a flat-card project (shots.json, many shots)."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.shots import Plan  # noqa: E402
from char3d.config import Shot  # noqa: E402


class Take:
    """a 3D shot seen as a plan with one single shot"""

    def __init__(self, folder):
        s = Shot(folder)
        d = float(s.cfg["mouth"]["offset"])                     # the same shift that mix.py gives to the voice
        self.dir, self.fps, self.total, self.talks = s.dir, s.fps, s.n, s.talks
        self.shots = {1: {"a": 0, "b": s.n}}
        self.words = [{**w, "t0": w["t0"] + d, "t1": w["t1"] + d} for w in s.words]

    def frame(self, t):
        return int(round(t * self.fps))


def plan(folder):
    if os.path.exists(os.path.join(folder, "shot.json")):
        return Take(folder)
    if os.path.exists(os.path.join(folder, "shots.json")):
        return Plan(folder)
    sys.exit(f"no shot.json (3D character) or shots.json (flat cards) in {folder}")


def srt_time(f, fps):
    t = f / fps
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round(t % 1 * 1000)):03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--words", type=int, default=3, help="max words per caption (a sentence end always breaks)")
    ap.add_argument("--snap", type=int, default=4)
    o = ap.parse_args()
    P = plan(o.project)
    if not P.words and not getattr(P, "talks", True):
        sys.exit("nobody talks in this shot: there is nothing to caption")
    if not P.words:
        sys.exit("timings.json is missing: make the voice first (scripts/voice_local.py or scripts/voice.py + voice_post.py)")
    late = [w["word"] for w in P.words if P.frame(w["t0"]) >= P.total]
    if late:
        print(f"NOTE: the picture ends at {P.total / P.fps:.2f} s, before these words: {' '.join(late)}")
    chunks, cur = [], []
    for w in P.words[:len(P.words) - len(late)]:
        cur.append(w)
        if len(cur) >= o.words or w["word"][-1:] in ".!?,":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    if not chunks:
        sys.exit("no word is said while the picture lasts")
    cuts = sorted(s["a"] for s in P.shots.values())
    fr = []
    for c in chunks:
        f = max(0, P.frame(c[0]["t0"]) - 1)
        q = min(cuts, key=lambda k: abs(k - f))
        fr.append(q if abs(q - f) <= o.snap else f)
    fr.append(min(P.total, P.frame(P.words[-1]["t1"]) + 6))
    for i in range(1, len(fr)):
        fr[i] = max(fr[i], fr[i - 1] + 1)
    caps = [{"f0": a, "f1": b, "text": " ".join(w["word"] for w in c)} for c, a, b in zip(chunks, fr, fr[1:])]
    json.dump(caps, open(os.path.join(P.dir, "captions.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(P.dir, "captions.srt"), "w", encoding="utf-8") as f:
        for i, c in enumerate(caps, 1):
            f.write(f"{i}\n{srt_time(c['f0'], P.fps)} --> {srt_time(c['f1'], P.fps)}\n{c['text']}\n\n")
    short = [(c["text"], c["f1"] - c["f0"]) for c in caps if c["f1"] - c["f0"] < 6]
    print(len(caps), "captions", "; very short:" if short else "", short or "")


if __name__ == "__main__":
    main()
