#!/usr/bin/env bash
# animation-engine-3d installer (macOS / Linux; on Windows it hands over to install.py). What it does, in order:
#   1. checks git, Python 3.9+, ffmpeg and Blender (downloads the official Blender and a free ffmpeg if they are missing; no administrator password)
#   2. creates .venv with numpy, pillow, scipy, requests (+ faster-whisper only if you say yes)
#   3. downloads the Montserrat font (SIL OFL) into .cache/fonts
#   4. paints the engine's textures in code (engine/bake_textures.py) into .cache/tex
#   5. copies SKILL.md to ~/.claude/skills/animation-engine-3d/ (or ./.claude/skills with --project)
# It never asks for or stores your ElevenLabs key. Usage: ./install.sh [--project] [--whisper] [--yes]
set -euo pipefail
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*)                 # Windows (Git Bash): the same steps, written in Python
  for p in python py python3; do "$p" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null && exec "$p" "$(dirname "$0")/install.py" "$@"; done
  echo "Python 3.9 or newer not found. Install it (free): winget install Python.Python.3.13  Then close and open the terminal and run this again"; exit 1 ;;
esac
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
SCOPE=user; WHISPER=ask; MISSING=""
for a in "$@"; do
  case "$a" in
    --project) SCOPE=project ;;
    --whisper) WHISPER=yes ;;
    --yes) [ "$WHISPER" = ask ] && WHISPER=no ;;
  esac
done
ok(){ printf ' \033[32m✔\033[0m %s\n' "$*"; }
warn(){ printf ' \033[33m!\033[0m %s\n' "$*"; }
bad(){ printf ' \033[31m✘\033[0m %s\n' "$*"; }

echo "== animation-engine-3d install =="
command -v git >/dev/null && ok "git" || warn "git not found (only needed to update the repo)"
PY=$(command -v python3 || true)
[ -z "$PY" ] && { bad "python3 not found: install Python 3.9+"; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' && ok "python3 $("$PY" -V 2>&1)" || { bad "Python 3.9+ needed (on a Mac: xcode-select --install, or python.org)"; exit 1; }
BL="${BLENDER:-$(command -v blender || true)}"
[ -z "$BL" ] && [ -x /Applications/Blender.app/Contents/MacOS/Blender ] && BL=/Applications/Blender.app/Contents/MacOS/Blender
if [ -n "$BL" ]; then ok "Blender: $BL"
elif "$PY" engine/get_blender.py; then ok "Blender"
else warn "Blender could not be downloaded (see above). Install it (free) from https://www.blender.org/download, or set BLENDER"; MISSING="$MISSING Blender"; fi

echo "== Python packages (.venv) =="
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip || true
.venv/bin/python -m pip install -q numpy pillow scipy requests || { bad "could not download the Python packages (see the error above). Check your internet connection and run install.sh again: nothing is lost"; exit 1; }
ok "numpy pillow scipy requests"
if command -v ffmpeg >/dev/null || [ -n "${FFMPEG:-}" ]; then ok "ffmpeg"
elif .venv/bin/python -m pip install -q imageio-ffmpeg; then ok "ffmpeg (a private free copy, inside .venv)"
else warn "ffmpeg could not be downloaded. Install it apart (free): brew install ffmpeg (macOS) / sudo apt install ffmpeg (Linux), or set FFMPEG"; MISSING="$MISSING ffmpeg"; fi
if [ "$WHISPER" = ask ] && [ -t 0 ]; then
  read -r -p "Install faster-whisper (free, local: finds the time of each word in your own recording; downloads a speech model)? [y/N] " r; [ "${r:-n}" = y ] && WHISPER=yes
fi
if [ "$WHISPER" = yes ]; then
  if .venv/bin/python -m pip install -q faster-whisper && .venv/bin/python -c 'import faster_whisper'; then ok "faster-whisper (its speech model, about 480 MB, downloads the first time you use it)"
  else warn "faster-whisper could not be installed (see above). Only the free voice timing needs it: silent shots work without it"; fi
else .venv/bin/python -c 'import faster_whisper' 2>/dev/null && ok "faster-whisper already there" || warn "faster-whisper not installed (optional, free: times your own recording): ./install.sh --whisper"; fi

echo "== Font (Montserrat, SIL Open Font License) =="
mkdir -p .cache/fonts
F=.cache/fonts/Montserrat-Black.ttf
if [ ! -s "$F" ]; then
  if curl -fsSL -o "$F.tmp" "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Black.ttf"; then mv "$F.tmp" "$F"; ok "Montserrat-Black.ttf"
  else rm -f "$F.tmp"; warn "font download failed: captions and labels will use the default font"; fi
else ok "Montserrat already there"; fi

echo "== Textures (painted in code) =="
.venv/bin/python engine/bake_textures.py
ok ".cache/tex"

echo "== Claude Code skill =="
if [ "$SCOPE" = project ]; then DEST="$PWD/../.claude/skills/animation-engine-3d"; else DEST="$HOME/.claude/skills/animation-engine-3d"; fi
mkdir -p "$DEST"
sed "s#{{ENGINE_DIR}}#$HERE#g" SKILL.md > "$DEST/SKILL.md"
ok "SKILL.md -> $DEST"

echo
[ -z "$MISSING" ] || warn "Still missing, install it yourself (see README.md):$MISSING"
echo "Next: python3 $(basename "$HERE")/doctor.py"
echo "Voice step needs an ElevenLabs key: export ELEVENLABS_API_KEY=... (or copy .env.example to .env). It is never printed."
