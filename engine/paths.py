"""Where things live. Everything is relative to the repo or set by environment variables (see .env.example)."""
import os
import shutil
import glob
import sys

ENGINE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ENGINE)
CACHE = os.environ.get("AE_CACHE", os.path.join(REPO, ".cache"))
TEX = os.path.join(CACHE, "tex")
FONTS = os.path.join(CACHE, "fonts")


def font(name="Montserrat-Black.ttf"):
    """path of a downloaded font, or None (callers fall back to PIL's default font)"""
    for p in (os.path.join(FONTS, name), *glob.glob(os.path.join(FONTS, "*.ttf"))):
        if os.path.exists(p):
            return p
    return None


def blender():
    """BLENDER env var, then PATH, then the usual install folders"""
    c = os.environ.get("BLENDER")
    if c and os.path.exists(c):
        return c
    w = shutil.which("blender")
    if w:
        return w
    cands = ["/Applications/Blender.app/Contents/MacOS/Blender"]
    cands += sorted(glob.glob("/opt/blender*/blender")) + sorted(glob.glob(os.path.expanduser("~/blender*/blender")))
    cands += sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"))
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def ffmpeg():
    """FFMPEG env var, then PATH, then imageio-ffmpeg if installed"""
    c = os.environ.get("FFMPEG")
    if c and os.path.exists(c):
        return c
    w = shutil.which("ffmpeg")
    if w:
        return w
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def python():
    """Python with numpy/PIL/scipy: the repo .venv if it exists, else this interpreter"""
    for p in (os.path.join(REPO, ".venv", "bin", "python"), os.path.join(REPO, ".venv", "Scripts", "python.exe")):
        if os.path.exists(p):
            return p
    return sys.executable
