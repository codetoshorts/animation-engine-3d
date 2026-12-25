"""Shared bits for the voice scripts: API key (env only, never printed), narration lines, ffmpeg."""
import os
import re
import subprocess
import sys
import warnings

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from engine import paths  # noqa: E402

API = "https://api.elevenlabs.io"


def _dotenv(path):
    """read ELEVENLABS_API_KEY from a .env file if the variable is not set (nothing else is read)"""
    if os.environ.get("ELEVENLABS_API_KEY") or not os.path.exists(path):
        return
    for l in open(path):
        m = re.match(r"\s*ELEVENLABS_API_KEY\s*=\s*['\"]?([^'\"\s#]+)", l)
        if m:
            os.environ["ELEVENLABS_API_KEY"] = m.group(1)
            return


def api_key(project=None):
    for p in ([os.path.join(project, ".env")] if project else []) + [os.path.join(os.getcwd(), ".env"), os.path.join(REPO, ".env")]:
        _dotenv(p)
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not k:
        sys.exit("ELEVENLABS_API_KEY is not set. Export it in your shell (export ELEVENLABS_API_KEY=...) or put it in a .env file "
                 "(see .env.example). It is never printed or saved by these scripts.")
    return k


LINE = re.compile(r"^\s*(\d+)\s*\|\s*(.+?)\s*$")


def narration(project):
    """[(n, text)] from script.txt ('N | line'), else from the 'N | line' lines of STORY.md"""
    for name in ("script.txt", "STORY.md"):
        p = os.path.join(project, name)
        if os.path.exists(p):
            L = [(int(m.group(1)), m.group(2)) for m in map(LINE.match, open(p, encoding="utf-8").read().splitlines()) if m]
            if L:
                return L
    sys.exit(f"no narration found: write lines like '1 | You didn't get off the chairlift.' in {project}/script.txt or STORY.md")


def need(path, what, how):
    """a short sentence instead of a Python error"""
    if not os.path.exists(path):
        sys.exit(f"{what} is missing ({path}). {how}")
    return path


NO_VOICE = "Make the voice first: scripts/voice_local.py SHOT my_recording.m4a (free). A silent shot does not need this step."


def ffmpeg():
    f = paths.ffmpeg()
    if not f:
        sys.exit("ffmpeg not found (install it or set FFMPEG)")
    return f


def whisper_audio(path):
    """the sound as whisper wants it (16 kHz, mono, numbers from -1 to 1), read with our own ffmpeg. Giving faster-whisper the file
    instead makes it open it with PyAV, and faster-whisper 1.2.1 fails there with PyAV 19 (what pip installs on Python 3.14)."""
    import numpy as np
    warnings.filterwarnings("ignore", category=RuntimeWarning, module="faster_whisper")      # numpy on a Mac warns for nothing here
    r = subprocess.run([ffmpeg(), "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], stdout=subprocess.PIPE)
    if r.returncode or not r.stdout:
        sys.exit(f"ffmpeg cannot read any sound in {path}")
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
