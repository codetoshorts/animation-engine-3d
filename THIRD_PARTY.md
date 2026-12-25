# Third-party software and assets

Nothing below is included in this repository unless it says so.

| What | License | How it gets here |
|---|---|---|
| [Blender](https://www.blender.org) | GPL-2.0-or-later | Not included. You install it. The scripts in `engine/` that `import bpy` run inside Blender; they are published here under MIT, as most Blender add-ons and scripts are, but Blender itself stays GPL. |
| [Montserrat](https://github.com/JulietaUla/Montserrat) font | SIL Open Font License 1.1 | Downloaded by `install.sh` into `.cache/fonts/` (not committed). |
| numpy, scipy | BSD-3-Clause | `pip install` into `.venv` |
| Pillow | MIT-CMU (HPND) | `pip install` into `.venv` |
| requests | Apache-2.0 | `pip install` into `.venv` |
| faster-whisper (optional) | MIT | `pip install` only if you say yes |
| ffmpeg | LGPL/GPL (depends on the build) | Not included. You install it. |
| ElevenLabs | ElevenLabs terms of service | Web API, your own account and key. Check your plan's terms for commercial use. |

Textures: painted in code by `engine/bake_textures.py` (no downloaded images).
Character, set and movement of `examples/mushroom-hop`: made in code for this repository, MIT; its word times are written by hand, no audio included.
Characters in `examples/chairlift/cards/`: drawn with `characters/kit_basic.py`, MIT like the rest of the repo.
Example word timings (`examples/chairlift/timings.json`): from our own narration take, MIT.

If you add your own assets (textures, sounds, music), keep their licenses next to them and do not commit files
whose license does not allow redistribution.
