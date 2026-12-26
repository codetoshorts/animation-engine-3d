#!/usr/bin/env python3
"""For the automatic test on GitHub (no graphics card there): uses Cycles, makes the pictures of a silent shot tiny and gives it two sounds.

    python3 tests/tiny_shot.py SHOT"""
import json
import math
import os
import random
import struct
import sys
import wave

shot = sys.argv[1]
p = os.path.join(shot, "shot.json")
with open(p, encoding="utf-8") as f:
    c = json.load(f)
c["render"] = {"draft": {"engine": "cycles", "scale": .2, "samples": 2}}
with open(p, "w", encoding="utf-8") as f:
    json.dump(c, f, indent=1)
os.makedirs(os.path.join(shot, "audio"), exist_ok=True)


def wav(name, x):
    with wave.open(os.path.join(shot, "audio", name), "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<h", int(v * 32000)) for v in x))


wav("hit.wav", [random.uniform(-1, 1) * math.exp(-i / 3000) for i in range(16000)])
wav("tone.wav", [.5 * math.sin(i * 440 * math.tau / 48000) for i in range(96000)])
with open(os.path.join(shot, "sound.json"), "w", encoding="utf-8") as f:
    json.dump({"music": {"file": "audio/tone.wav", "db": -18, "from": -0.5}, "effects": [{"at": "land", "file": "audio/hit.wav"}]}, f)
