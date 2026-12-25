"""Basic mouth: from the words in timings.json to five shapes (A, E, O, FV, MBP). No Blender, no downloads, no credits.

It works from spelling, so it is good enough to see somebody talking. For the last 10 % (real phonemes aligned to the audio)
write your own provider and name it in shot.json: "mouth": {"provider": "my_mouth.py"}. Interface: docs/CONNECT_MOUTH.md

A provider is a module with make(shot) -> object with at(t) -> {"shapes": {name: 0..1}, "talk": 0..1, "keep": 0..1, "brow": number}
"""
import re

# what the lips do for each group of letters. weight = how long it takes compared with the others
RULES = [("tion", "E", 1.4), ("ough", "O", 1.6), ("igh", "A", 1.6), ("ee", "E", 1.8), ("ea", "E", 1.8), ("oo", "O", 1.8), ("ou", "A", 1.6), ("ow", "O", 1.6),
         ("ai", "E", 1.6), ("ay", "E", 1.7), ("oa", "O", 1.7), ("oi", "O", 1.6), ("au", "O", 1.6), ("ph", "FV", 1.), ("th", "E", .8), ("ch", "E", .9), ("sh", "O", .9),
         ("wh", "O", .8), ("qu", "O", 1.), ("a", "A", 1.5), ("e", "E", 1.2), ("i", "E", 1.2), ("o", "O", 1.5), ("u", "O", 1.2), ("y", "E", 1.), ("w", "O", .9), ("r", "O", .6),
         ("m", "MBP", 1.), ("b", "MBP", .9), ("p", "MBP", .9), ("f", "FV", 1.), ("v", "FV", .9)]
CLOSE = ("MBP", "FV")


def shapes_of(word):
    """'jump' -> [('E', .5), ('O', 1.2), ('MBP', 1.9)]"""
    w = re.sub(r"[^a-z]", "", word.lower())
    w = re.sub(r"(?<=[^aeiou])e$", "", w) if len(w) > 3 else w      # silent final e
    o, i = [], 0
    while i < len(w):
        for g, s, k in RULES:
            if w.startswith(g, i):
                break
        else:
            g, s, k = w[i], "E", .5                                # t, d, s, n, l, k, g...: small open mouth, teeth
        if o and o[-1][0] == s:
            o[-1] = (s, o[-1][1] + k * .6)
        else:
            o.append((s, k))
        i += len(g)
    return o or [("E", 1.)]


class Mouth:
    def __init__(s, shot):
        c = shot.cfg["mouth"]
        s.lead, s.amount = float(c["lead_frames"]) / shot.fps, float(c["amount"])
        off, low = float(c["offset"]), 2.1 / shot.fps               # no shape shorter than about 2 frames, or it flickers
        s.seg, s.spans = [], []
        for w in shot.words:
            a, b = w["t0"] + off, max(w["t1"], w["t0"] + .08) + off
            q = shapes_of(w["word"])
            while len(q) > 1 and (b - a) / len(q) < low:             # fast word: drop the weakest open shape, never a closed-lip one
                k = min((i for i in range(len(q)) if q[i][0] not in CLOSE), key=lambda i: q[i][1], default=None)
                if k is None:
                    break
                q.pop(k)
            tot, t = sum(k for _, k in q), a
            for n, k in q:
                s.seg.append([t, t + (b - a) * k / tot, n])
                t = s.seg[-1][1]
            if s.spans and a - s.spans[-1][1] < .22:
                s.spans[-1][1] = b
            else:
                s.spans.append([a, b])

    def at(s, t):
        t = t + s.lead
        talk = max([0.] + [min(1, (t - a) / .05 + 1, (b - t) / .08 + 1) for a, b in s.spans])
        if talk <= 0:
            return dict(shapes={}, talk=0., keep=0., brow=0.)
        o = {}
        for a, b, n in s.seg:
            f = .028 if n in CLOSE else .040                         # closed lips snap, vowels melt
            v = min(1, (t - a) / (2 * f) + .5, (b - t) / (2 * f) + .5)
            if v > 0:
                o[n] = max(o.get(n, 0), v * v * (3 - 2 * v))
        if not o:
            o = {"MBP": .35}
        shut = max((o.get(n, 0) for n in CLOSE), default=0)
        tot = sum(o.values())
        o = {n: v / tot * (s.amount if n not in CLOSE else 1) for n, v in o.items()} if tot > 1 else {n: v * (s.amount if n not in CLOSE else 1) for n, v in o.items()}
        return dict(shapes=o, talk=talk, keep=.35 * (1 - shut), brow=.02 * talk)


def make(shot):
    return Mouth(shot)


def provider(shot):
    """the one named in shot.json: 'char3d.lips', another module, or a .py file in the shot folder. None = nobody talks"""
    import importlib
    from .config import load_module
    n = shot.cfg["mouth"]["provider"]
    if not n or not shot.words:
        return None
    m = load_module(shot.path(n), "shot_mouth") if n.endswith(".py") else importlib.import_module(n)
    return m.make(shot)
