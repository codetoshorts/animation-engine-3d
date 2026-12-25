"""Reads a shot folder. Every number you would want to change lives in shot.json / character.json, not in the code.

PROJECT/
  shot.json        format, seconds, beats, render profiles, voice, hooks    (all keys: docs/SHOT_JSON.md)
  character.json   the character sheet                                      (docs/CHARACTER.md)
  motion.py        def motion(m): the hero's path, the poses and the camera (no Blender needed)
  world.py         def build(w) / def animate(w, f): the set, inside Blender
  script.txt, timings.json, voice/   made in the voice step
"""
import copy
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMATS = {"horizontal": (1920, 1080), "vertical": (1080, 1920), "square": (1080, 1080)}
DEFAULT = {
    "format": "horizontal", "fps": 30, "seconds": 5.0, "character": "character.json",
    "framing": {"horizontal": {"lens": 1.0, "distance": 1.0}, "vertical": {"lens": 1.0, "distance": 1.0}, "square": {"lens": 1.0, "distance": 1.0}},
    "beats": {},
    "render": {
        "draft": {"engine": "eevee", "samples": 12, "scale": 0.5, "motion_blur": True, "detail": 1},
        "final": {"engine": "cycles", "samples": 128, "scale": 1.0, "motion_blur": True, "detail": 1}},
    "mouth": {"provider": "char3d.lips", "lead_frames": 1.5, "offset": 0.0, "amount": 1.0},
    "finish": {"module": None},
    "guard": {"max_swap_mb": 9000, "turn_seconds": 150},
    "seed": 4,
}


def merge(a, b):
    a = copy.deepcopy(a)
    for k, v in (b or {}).items():
        a[k] = merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else copy.deepcopy(v)
    return a


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower().replace("\u2019", ""))


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def read_json(path, what):
    """a short sentence instead of a Python error"""
    if not os.path.exists(path):
        sys.exit(f"{what} is missing ({path})")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except ValueError as e:
        sys.exit(f"{what} is not valid JSON ({path}): {e}. Usual cause: a comma too many or a missing quote on that line or the one before")


def other_script(folder, words):
    """the words of timings.json are not the words of script.txt (for example, the example's times with a new script)"""
    p = os.path.join(folder, "script.txt")
    if not words or not os.path.exists(p):
        return False
    with open(p, encoding="utf-8") as f:
        L = [m.group(1) for m in (re.match(r"\s*\d+\s*\|\s*(.+)", l) for l in f) if m]
    said = [norm(w) for t in L for w in t.split()]
    return bool(said) and said != [norm(w["word"]) for w in words]


class Shot:
    def __init__(self, folder, fmt=None):
        self.dir = os.path.abspath(folder)
        p = os.path.join(self.dir, "shot.json")
        if not os.path.exists(p):
            sys.exit(f"no shot.json in {self.dir}")
        self.cfg = merge(DEFAULT, read_json(p, "shot.json"))
        self.format = fmt or self.cfg["format"]
        if self.format not in FORMATS:
            sys.exit(f"format must be one of {', '.join(FORMATS)}")
        self.fps = int(self.cfg["fps"])
        self.n = int(round(float(self.cfg["seconds"]) * self.fps))
        self.w, self.h = FORMATS[self.format]
        self.framing = self.cfg["framing"].get(self.format, {"lens": 1., "distance": 1.})
        self.character = read_json(self.path(self.cfg["character"]), "The character sheet")
        tp = self.path("timings.json")
        self.lines = read_json(tp, "timings.json") if os.path.exists(tp) else []
        self.words = [w for L in self.lines for w in L["words"]]
        if other_script(self.dir, self.words):
            print("NOTE: timings.json has other words than script.txt, so I do not use it: make the voice again (step 5). "
                  "Until then I use the estimated times (\"est\") of shot.json")
            self.lines, self.words = [], []
        self.talks = bool(self.cfg["mouth"]["provider"])      # False = silent character (or somebody else narrates)
        self.estimated = []

    def path(self, *a):
        return os.path.join(self.dir, *a)

    def size(self, profile):
        s = float(self.cfg["render"][profile]["scale"])
        return int(self.w * s) // 2 * 2, int(self.h * s) // 2 * 2

    def beat(self, name):
        """seconds of a beat. In shot.json a beat is a number, or {"word": "hoop", "nth": 1, "add": 0.0, "est": 2.4}:
        the moment that word is said, or 'est' while there is no voice yet."""
        b = self.cfg["beats"][name]
        if isinstance(b, (int, float)):
            return float(b)
        hit = [w for w in self.words if norm(w["word"]) == norm(b["word"])]
        k = int(b.get("nth", 1)) - 1
        if k < len(hit):
            return float(hit[k]["t0"]) + float(self.cfg["mouth"]["offset"]) + float(b.get("add", 0))
        if self.words:
            raise SystemExit(f"beat '{name}': the word '{b['word']}' (#{k + 1}) is not in timings.json")
        if name not in self.estimated:
            self.estimated.append(name)
        return float(b["est"])

    def time(self, t):
        """a time is seconds (1.5), a beat ("jump") or a beat plus/minus seconds ("jump+0.2")"""
        if isinstance(t, (int, float)):
            return float(t)
        m = re.fullmatch(r"\s*([A-Za-z_]\w*)\s*(?:([+-])\s*([\d.]+))?\s*", t)
        if not m or m.group(1) not in self.cfg["beats"]:
            raise SystemExit(f"unknown time {t!r}; beats in shot.json: {', '.join(self.cfg['beats'])}")
        return self.beat(m.group(1)) + (float(m.group(3)) * (1 if m.group(2) == "+" else -1) if m.group(3) else 0.)

    def module(self, name):
        """motion / world from the shot folder"""
        return load_module(self.path(name + ".py"), "shot_" + name)
