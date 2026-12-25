"""Shot plan + word timings. Pure Python (works inside and outside Blender).

A project folder has:
    shots.json     {"fps": 30, "shots": [{"id", "a", "b", "set", "look", "act", "words", "cut"}], "hits": {"name": frame}}
                   a = first frame, b = end frame (not included), in frames of the whole short
    timings.json   [{"n", "text", "t0", "t1", "words": [{"word", "t0", "t1"}]}]   (seconds, from scripts/voice_post.py)
    shots.py       the Blender code: @build(id) makes the set and the camera, @animate(id) returns step(f)
    cards/         character PNGs

    P = Plan("examples/chairlift")
    P.at_word("chairlift")        -> frame (whole short) where that word starts
    P.at_word("chairlift", shot=1) -> frame inside shot 1
"""
import json
import os
import re

BUILD = {}
ANIMATE = {}


def build(k):
    """decorator: @build(3) def s3(): ... return {"cam": camera, ...}"""
    return lambda fn: BUILD.setdefault(int(k), fn)


def animate(k):
    """decorator: @animate(3) def a3(D, n): ... return step"""
    return lambda fn: ANIMATE.setdefault(int(k), fn)


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


class Plan:
    def __init__(self, project):
        self.dir = os.path.abspath(project)
        self.data = json.load(open(os.path.join(self.dir, "shots.json")))
        self.fps = self.data.get("fps", 30)
        self.shots = {int(s["id"]): s for s in self.data["shots"]}
        self.hits = self.data.get("hits", {})
        tp = os.path.join(self.dir, "timings.json")
        self.lines = json.load(open(tp)) if os.path.exists(tp) else []
        self.words = [w for L in self.lines for w in L["words"]]
        self.check()

    def check(self):
        S = sorted(self.shots.values(), key=lambda s: s["a"])
        for s in S:
            assert s["b"] > s["a"], f"shot {s['id']}: b must be > a"
        for p, q in zip(S, S[1:]):
            assert p["b"] == q["a"], f"gap or overlap between shot {p['id']} and {q['id']}"

    @property
    def total(self):
        return max(s["b"] for s in self.shots.values())

    def span(self, k):
        s = self.shots[int(k)]
        return s["a"], s["b"] - s["a"]

    def frame(self, t):
        return int(round(t * self.fps))

    def at_word(self, word, nth=1, shot=None, end=False):
        """frame where the nth occurrence of word starts (or ends). shot=k -> frame inside that shot"""
        hits = [w for w in self.words if norm(w["word"]) == norm(word)]
        if len(hits) < nth:
            raise KeyError(f"word {word!r} #{nth} not in timings.json")
        f = self.frame(hits[nth - 1]["t1" if end else "t0"])
        return f - self.shots[int(shot)]["a"] if shot is not None else f

    def hit(self, name, shot=None):
        f = int(self.hits[name])
        return f - self.shots[int(shot)]["a"] if shot is not None else f

    def words_in(self, k):
        a, n = self.span(k)
        return [w for w in self.words if a <= self.frame(w["t0"]) < a + n]


if __name__ == "__main__":
    import sys
    P = Plan(sys.argv[1])
    print(f"{len(P.shots)} shots, {P.total} frames ({P.total / P.fps:.2f} s), {len(P.words)} words")
    for k in sorted(P.shots):
        a, n = P.span(k)
        print(f"shot {k:>2}  f{a}-{a + n}  {P.shots[k].get('look', '')}  " + " ".join(f"{w['word']}@{P.frame(w['t0'])}" for w in P.words_in(k)))
