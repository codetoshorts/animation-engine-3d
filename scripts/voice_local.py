#!/usr/bin/env python3
"""Free voice: your own recording -> voice/voice.wav + timings.json. Runs on your computer, spends nothing.

    python3 scripts/voice_local.py SHOT my_recording.wav [--model small.en] [--lang en]

Read script.txt aloud exactly as written. Needs faster-whisper (free; ./install.sh --whisper; the first run downloads the model).
The words of the script are matched to what whisper hears; a word it missed gets a place between its neighbours, and is listed."""
import argparse
import difflib
import json
import os
import subprocess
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

from _common import ffmpeg, narration, need, whisper_audio
from voice_post import norm


def match(ref, heard):
    """ref: words of the script. heard: [(word, t0, t1)]. -> [(t0, t1)] and the indices it had to guess"""
    a, b = [norm(w) for w in ref], [norm(w) for w, _, _ in heard]
    T = [None] * len(a)
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i1 - i0 == j1 - j0):
            for i, j in zip(range(i0, i1), range(j0, j1)):
                T[i] = heard[j][1:]
        elif tag == "replace":
            t0, t1 = heard[j0][1], heard[j1 - 1][2]
            for i in range(i0, i1):
                T[i] = (t0 + (t1 - t0) * (i - i0) / (i1 - i0), t0 + (t1 - t0) * (i - i0 + 1) / (i1 - i0))
    lost = [i for i, t in enumerate(T) if t is None]
    for i in lost:
        p = next((T[k][1] for k in range(i - 1, -1, -1) if T[k]), 0.)
        q = next((T[k][0] for k in range(i + 1, len(T)) if T[k]), p + .3)
        T[i] = (p, max(p + .05, min(q, p + .3)))
    return T, lost


def main():
    p = argparse.ArgumentParser()
    p.add_argument("project")
    p.add_argument("audio")
    p.add_argument("--model", default="small.en")
    p.add_argument("--lang", default="en")
    a = p.parse_args()
    need(a.project, "The shot folder", "Give the folder that has shot.json.")
    need(a.audio, "Your recording", "Record script.txt aloud (a phone memo is fine) and give the path of that file.")
    lines = narration(a.project)
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is missing (free): ./install.sh --whisper")
    vd = os.path.join(a.project, "voice")
    os.makedirs(vd, exist_ok=True)
    wav = os.path.join(vd, "voice.wav")
    if os.path.abspath(a.audio) != os.path.abspath(wav):
        new = os.path.join(vd, "new.wav")                      # a file that cannot be read must not spoil the voice you had
        if subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", a.audio, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", new]).returncode:
            sys.exit(f"ffmpeg cannot read any sound in {a.audio}")
        os.replace(new, wav)
    ref = [(n, w) for n, t in lines for w in t.split()]
    seg, _ = WhisperModel(a.model, device="cpu", compute_type="int8").transcribe(whisper_audio(wav), language=a.lang, word_timestamps=True, initial_prompt=" ".join(t for _, t in lines))
    heard = [(w.word.strip(), w.start, w.end) for s in seg for w in s.words]
    if not heard:
        sys.exit("no words heard in that recording")
    T, lost = match([w for _, w in ref], heard)
    o, i = [], 0
    for n, t in lines:
        W = []
        for w in t.split():
            W.append(dict(word=w, t0=round(T[i][0], 3), t1=round(max(T[i][1], T[i][0] + .04), 3)))
            i += 1
        o.append(dict(n=n, text=t, t0=W[0]["t0"], t1=W[-1]["t1"], words=W))
    json.dump(o, open(os.path.join(a.project, "timings.json"), "w"), ensure_ascii=False, indent=1)
    for L in o:
        print(L["n"], " ".join(f"{w['word']}@{w['t0']:.2f}" for w in L["words"]))
    print("words whose time is a guess, listen to them: " + ", ".join(ref[k][1] for k in lost) if lost else "all words found")


if __name__ == "__main__":
    main()
