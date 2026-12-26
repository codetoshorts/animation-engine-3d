"""Where things live. Everything is relative to the repo or set by environment variables (see .env.example)."""
import os
import shutil
import glob
import sys

if os.name == "nt":                                   # an old Windows terminal cannot print every sign
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")

ENGINE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ENGINE)
CACHE = os.environ.get("AE_CACHE", os.path.join(REPO, ".cache"))
TEX = os.path.join(CACHE, "tex")
FONTS = os.path.join(CACHE, "fonts")

# this user's own folder: the Blender that engine/get_blender.py downloads when there is none
OWN = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "animation-engine-3d") if os.name == "nt" else \
    os.path.expanduser("~/Library/Application Support/animation-engine-3d" if sys.platform == "darwin" else "~/.local/share/animation-engine-3d")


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
    cands += [os.path.join(OWN, *p) for p in (("Blender.app", "Contents", "MacOS", "Blender"), ("blender", "blender.exe"), ("blender", "blender"))]
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def ffmpeg():
    """FFMPEG env var, then PATH, then the private copy that the installer puts in .venv (imageio-ffmpeg)"""
    c = os.environ.get("FFMPEG")
    if c and os.path.exists(c):
        return c
    w = shutil.which("ffmpeg")
    if w:
        return w
    for v in ("lib/python*/site-packages", "Lib/site-packages"):
        for p in sorted(glob.glob(os.path.join(REPO, ".venv", *v.split("/"), "imageio_ffmpeg", "binaries", "ffmpeg*"))):
            if os.access(p, os.X_OK):
                return p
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
