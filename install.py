#!/usr/bin/env python3
"""Installer for Windows (on a Mac or Linux use ./install.sh; this one works there too). Needs no administrator password.

    python install.py [--project] [--whisper]

1. checks Python and git, and downloads the official Blender (free) if it is missing    2. makes .venv with numpy, pillow, scipy, requests and, if there is none, ffmpeg
3. downloads the Montserrat font (SIL OFL)    4. paints the textures    5. copies the skill to ~/.claude/skills/animation-engine-3d
(--project = ./.claude/skills next to this folder; --whisper = also the free word timing of your own recording, about 480 MB)"""
import os
import shutil
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from engine import paths  # noqa: E402

FONT = "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Black.ttf"


def main():
    if set(sys.argv[1:]) - {"--project", "--whisper", "--yes"}:
        sys.exit(__doc__)
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is needed: https://www.python.org/downloads/")
    missing = []

    def say(ok, what):
        print(" ok      " if ok else " MISSING ", what, flush=True)
    say(True, "Python " + sys.version.split()[0])
    if not shutil.which("git"):
        print(" note     git not found (only needed to update the engine)")
    if not paths.blender():
        subprocess.run([sys.executable, os.path.join(HERE, "engine", "get_blender.py")])
    bl = paths.blender()
    say(bl, f"Blender: {bl}" if bl else "Blender (free): https://www.blender.org/download/")
    if not bl:
        missing.append("Blender")

    env = os.path.join(HERE, ".venv")
    py = os.path.join(env, *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
    if not os.path.exists(py):
        subprocess.run([sys.executable, "-m", "venv", env], check=True)

    def pip(*names):
        return subprocess.run([py, "-m", "pip", "install", "-q", "--disable-pip-version-check", *names]).returncode == 0
    if not pip("numpy", "pillow", "scipy", "requests"):
        sys.exit("The Python packages could not be downloaded. Check your internet connection and run this again: nothing is lost")
    say(True, "numpy pillow scipy requests")
    if not paths.ffmpeg():
        pip("imageio-ffmpeg")
    ff = paths.ffmpeg()
    say(ff, f"ffmpeg: {ff}" if ff else "ffmpeg (free): https://ffmpeg.org/download.html")
    if not ff:
        missing.append("ffmpeg")
    if "--whisper" in sys.argv:
        say(pip("faster-whisper"), "faster-whisper (its speech model, about 480 MB, downloads the first time you use it)")

    font = os.path.join(paths.FONTS, "Montserrat-Black.ttf")
    if not os.path.exists(font):
        os.makedirs(paths.FONTS, exist_ok=True)
        try:
            with urllib.request.urlopen(FONT, timeout=60) as r:
                data = r.read()
            with open(font, "wb") as f:
                f.write(data)
        except OSError:
            print(" note     the font could not be downloaded: captions will use the default one")
    subprocess.run([py, os.path.join(HERE, "engine", "bake_textures.py")], check=True)
    say(True, "font and textures")

    dest = os.path.join(os.path.dirname(HERE) if "--project" in sys.argv else os.path.expanduser("~"), ".claude", "skills", "animation-engine-3d")
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(HERE, "SKILL.md"), encoding="utf-8") as f:
        text = f.read().replace("{{ENGINE_DIR}}", HERE.replace(os.sep, "/"))
    with open(os.path.join(dest, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(text)
    say(True, f"skill: {dest}")
    print()
    if missing:
        print("Still missing, install it yourself:", ", ".join(missing))
    print(f"Next: {'python' if os.name == 'nt' else 'python3'} {os.path.join(os.path.basename(HERE), 'doctor.py')}")


if __name__ == "__main__":
    main()
