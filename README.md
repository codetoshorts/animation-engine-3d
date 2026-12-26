# animation-engine-3d

A free Claude Code skill and a small Blender engine to make **3D animations with full 3D characters**: he moves, looks, flies, talks or keeps quiet, and
a drone-like camera follows him in one take. You describe it in plain words; Claude writes the story, the character, the movement and the
camera as code, and free Blender turns it into video on your own computer.

## Install

**Mac only for now.** Linux is not tested, and Windows does not work yet.

**Paste this into Claude Code**, inside an empty folder:

```text
Install the free animation engine from github.com/codetoshorts/animation-engine-3d: clone it into ./animation-engine-3d, run ./animation-engine-3d/install.sh, run python3 animation-engine-3d/doctor.py, fix what you can, then tell me when /animation-engine-3d is ready.
```

**Is Blender or ffmpeg missing?** Both are free. Paste this too:

```text
Help me install Blender and ffmpeg on this Mac, step by step. Tell me exactly what to click or paste, one step at a time, and wait for me. When both are ready, run python3 animation-engine-3d/doctor.py again and tell me if anything is missing.
```

When it says it is ready, go to the next section. If `/animation-engine-3d` doesn't appear, close Claude Code and open it again in the same folder.

## Make your video

**[All the prompts, in order, in one page: PROMPTS.md](PROMPTS.md)**. Start at step 1.

> **Two different engines.** This one is for full 3D characters. For flat drawn characters in a 3D world, the way the first tutorial does it, use
> [animation-engine](https://github.com/codetoshorts/animation-engine), with the command `/animation-engine`. Folders and commands have different
> names, so you can install both.

## Install Blender and ffmpeg by hand

| | Blender 5.x (tested on 5.3) | ffmpeg |
|---|---|---|
| macOS | download it from [blender.org/download](https://www.blender.org/download/), open the file and drag Blender to Applications. With [Homebrew](https://brew.sh): `brew install --cask blender` | install [Homebrew](https://brew.sh) first (paste its one line into the Terminal app), then `brew install ffmpeg` |
| Linux (engine not tested) | download from blender.org, or `sudo snap install blender --classic` | `sudo apt install ffmpeg` |

If a program is installed somewhere unusual, tell the engine where:
`export BLENDER=/path/to/blender`, `export FFMPEG=/path/to/ffmpeg`. Then check everything with `python3 animation-engine-3d/doctor.py`.

**Close Blender while the engine works.** It runs one heavy job at a time. If Blender is open (or another program is using ffmpeg) it says so,
waits five minutes at most and stops without losing any frame. To wait longer: `AE_WAIT_SECONDS=1800`.

## Try the example yourself (optional)

Claude runs these commands for you. This is only for people who like the terminal.

```bash
python3 animation-engine-3d/toon.py new my_shot          # copy of the example: a bean with a leaf on his head jumps between mushrooms
python3 animation-engine-3d/toon.py new my_silent_shot --silent   # the same, but nobody talks
python3 animation-engine-3d/toon.py check my_shot        # 1 second, no Blender: is he always in the picture? does the camera cross anything?
python3 animation-engine-3d/toon.py sheet my_shot        # the character from every side, with every face
python3 animation-engine-3d/toon.py draft my_shot        # cheap video of the whole movement
python3 animation-engine-3d/toon.py final my_shot        # full quality, stop and continue whenever you want
```

Horizontal (1920x1080) or vertical (1080x1920): `"format"` in `shot.json`, or `--format vertical`. More detail in [GUIDE.md](GUIDE.md).

## What you need, and what costs money

| | Price | Notes |
|---|---|---|
| [Blender](https://www.blender.org) 5.x and ffmpeg | free | you install them yourself, see above |
| This engine, the example, the prompts | free | MIT |
| Python 3.9+, git | free | on a Mac: `xcode-select --install` |
| numpy, Pillow, scipy, requests | free | install.sh puts them in a private folder |
| Rendering | free | your own computer; no cloud |
| No voice: a silent story | free | the pictures and your sounds tell it (`new --silent`) |
| Voice, way 1: record yourself | free | faster-whisper finds the time of each word on your computer. Add it once with `./animation-engine-3d/install.sh --whisper` (its speech model, about 480 MB, downloads the first time) |
| Voice, way 2: ElevenLabs | **credits of your ElevenLabs plan** | optional. The script shows the credits and stops until you say yes |
| [Claude Code](https://claude.com/claude-code) | **needs a paid Claude plan or API credit** | check the current price on its page |
| Sounds and music | depends on you | none included. Use your own recordings or files whose licence lets you |

A graphics card (or an Apple Silicon Mac) and 16 GB of memory are recommended. Tested on one Mac with Apple Silicon and 24 GB; Linux not tested yet.

## What is inside

```
SKILL.md        what Claude reads                    GUIDE.md   the same, for people
toon.py         the only command you need            PROMPTS.md  the prompts, in order
char3d/         3D characters, movement, camera, mouth, checks, render
examples/mushroom-hop   a complete 5 second shot
scripts/        voice (ElevenLabs or your recording), placing the lines, sound mix, captions
tests/          quick tests, no Blender needed: python3 -m unittest discover tests
docs/           shot.json, character.json, motion.py, your own mouth, your own light
engine/ characters/ examples/chairlift   the other mode: flat drawn characters in a 3D world (docs/FLAT_CARDS.md)
```

## What it does not do

It makes toy-like characters with a round head and simple hands, not realistic people. There is no walk cycle, no cloth simulation and no
import of characters made in other programs. One character and one take per shot folder: it does not join several shots into one film. The mouth of the free mode follows the spelling of the words, not the exact sounds.

Licence: MIT ([LICENSE](LICENSE), [THIRD_PARTY.md](THIRD_PARTY.md)). No third-party models, images, sounds or voices are included.
