#!/usr/bin/env python3
"""Optional check with local Whisper (faster-whisper, free, runs on CPU): does the take say the script, and do the
timings in timings.json land where Whisper hears each word?

    python3 scripts/check_words.py PROJECT [--model small.en] [--lang en]
Install once: ./install.sh --whisper"""
import argparse
import difflib
import json
import os
import re
import sys

for _v in (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".venv", d, n) for d, n in (("bin", "python"), ("Scripts", "python.exe"))):
    try:
        import faster_whisper  # noqa: F401
        break
    except ImportError:
        if os.path.exists(_v) and ".venv" not in sys.prefix:
            if os.name == "nt":          # Windows: execv would give the terminal back before the work is done
                import subprocess
                sys.exit(subprocess.call([_v, os.path.abspath(__file__), *sys.argv[1:]]))
            os.execv(_v, [_v, os.path.abspath(__file__), *sys.argv[1:]])

from _common import NO_VOICE, narration, need, whisper_audio


def toks(t):
    return re.findall(r"[a-z0-9']+", t.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--model", default="small.en")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--wav", default=None)
    o = ap.parse_args()
    P = os.path.abspath(o.project)
    wav = need(o.wav or os.path.join(P, "voice", "voice.wav"), "The voice", NO_VOICE)
    ref = toks(" ".join(t for _, t in narration(P)))
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("faster-whisper is not installed (free): ./install.sh --whisper")
    seg, info = WhisperModel(o.model, device="cpu", compute_type="int8").transcribe(whisper_audio(wav), language=o.lang, beam_size=5, word_timestamps=True, condition_on_previous_text=False)
    H = [w for s in seg for w in s.words]
    heard = toks(" ".join(w.word for w in H))
    ok = sum(b.size for b in difflib.SequenceMatcher(None, ref, heard, False).get_matching_blocks())
    print(f"{os.path.basename(wav)} {info.duration:.2f} s: {ok}/{len(ref)} script words heard ({ok / max(1, len(ref)):.1%})")
    tp = os.path.join(P, "timings.json")
    if os.path.exists(tp):
        T = [w for L in json.load(open(tp)) for w in L["words"]]
        for p, h in zip(T, H):
            d = p["t0"] - h.start
            print(f"{p['word']:16}{p['t0']:7.2f}  whisper {h.word.strip():14}{h.start:7.2f}  diff {d:+.2f}", "<<<" if abs(d) > .12 else "")


if __name__ == "__main__":
    main()
