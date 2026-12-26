#!/usr/bin/env python3
"""Voice + your sound effects + your music -> SHOT/audio/mix.wav, each sound on its moment. Free, local.

    python3 scripts/mix.py SHOT            reads SHOT/sound.json

sound.json: {"voice_db": 0, "duck_db": -8,
             "music": {"file": "audio/music.wav", "db": -20, "from": 0},
             "effects": [{"at": "jump", "file": "audio/jump.wav", "db": -6}, {"at": "land+0.03", "file": "audio/thud.wav", "db": -3, "trim": 0.8}]}
"from" is the moment when the music starts; a negative number skips its beginning, so that an accent can land on a hit.
"at" is a second or a beat of shot.json, so the sounds move with the voice. Effects and music go down by duck_db while somebody speaks.
Use recordings you have the right to use, and write in SHOT/audio/CREDITS.md where each one comes from."""
import json
import os
import sys

from _common import need
from voice_post import SR, read, write          # (starts again with the .venv python if numpy is missing)
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from char3d.config import Shot  # noqa: E402


def gain(db):
    return 10 ** (float(db) / 20)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    shot = Shot(sys.argv[1])
    p = shot.path("sound.json")
    c = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    n = int(shot.n / shot.fps * SR)
    voice, rest = np.zeros(n, np.float32), np.zeros(n, np.float32)

    def add(bus, x, t, db):
        i = int(t * SR)
        if i < 0:
            x, i = x[-i:], 0
        x = x[:max(0, n - i)]
        bus[i:i + len(x)] += x * gain(db)
    vw = shot.path("voice", "voice.wav")
    if not os.path.exists(vw):
        need(p, "sound.json", "This shot has no voice, so the mix needs at least a list of sounds (see the top of scripts/mix.py).")
    if os.path.exists(vw):
        add(voice, read(vw), float(shot.cfg["mouth"]["offset"]), c.get("voice_db", 0))
    for e in c.get("effects", []):
        x = read(shot.path(e["file"]))
        if "trim" in e:
            x = x[:int(e["trim"] * SR)].copy()
            k = min(len(x), int(.05 * SR))
            x[-k:] *= np.linspace(1, 0, k)
        add(rest, x, shot.time(e["at"]), e.get("db", 0))
        print(f"{shot.time(e['at']):6.2f} s  frame {round(shot.time(e['at']) * shot.fps):4d}  {e['file']}")
    if c.get("music"):
        m = c["music"]
        x = read(shot.path(m["file"]))
        t = shot.time(m.get("from", 0))
        skip = max(0, int(-t * SR))
        x = np.tile(x, -(-(n + skip) // len(x)))[skip:skip + n - max(0, int(t * SR))].copy()
        k = min(len(x), int(.5 * SR))
        x[-k:] *= np.linspace(1, 0, k)
        add(rest, x, max(0, t), m.get("db", -20))
    hop = SR // 100
    talk = np.zeros(n // hop + 2)
    for w in shot.words:
        talk[int(max(0, w["t0"] - .06) * 100):int((w["t1"] + .12) * 100) + 1] = 1
    k = np.hanning(17)
    duck = np.interp(np.arange(n), np.arange(len(talk)) * hop, 10 ** (np.convolve(talk, k / k.sum(), "same") * c.get("duck_db", -8) / 20))
    out = voice + rest * duck
    peak = float(np.abs(out).max())
    if peak > .75:                                  # -2.5 dB: the mp4 (AAC) raises the peaks a little
        out *= .75 / peak
    os.makedirs(shot.path("audio"), exist_ok=True)
    write(out, shot.path("audio", "mix.wav"))
    print(f"wrote {shot.path('audio', 'mix.wav')} ({n / SR:.2f} s, peak {20 * np.log10(max(float(np.abs(out).max()), 1e-6)):.1f} dB)")


if __name__ == "__main__":
    main()
