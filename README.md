# animation-engine-3d

**Make 3D cartoon videos by copying and pasting prompts into Claude Code.** Free skill. No coding and no 3D knowledge needed.

![Example made with this engine: the character jumps from one mushroom to another](docs/example.gif)

## Start in 2 steps

**1. Install.** Open [Claude Code](https://claude.com/claude-code) in an empty folder and paste this. It installs everything, Blender too:

```text
Install the free animation engine from github.com/codetoshorts/animation-engine-3d: clone it into ./animation-engine-3d, run ./animation-engine-3d/install.sh, run python3 animation-engine-3d/doctor.py, fix what you can, then tell me when /animation-engine-3d is ready.
```

**2. Make your video.** Open **[PROMPTS.md](PROMPTS.md)** and copy the prompts one by one. Claude does the rest.

All of it is free, except Claude Code: it needs a paid Claude plan or API credits.
Works on Mac (Apple chip) and Windows.

Something went wrong? Copy the message into Claude Code and ask it to fix it. Common ones are in the [guide](GUIDE.md#if-something-fails).

## How it works

You write in plain words. Claude writes the story, the character, the movement and the camera as code. Blender, on your computer, turns that code into video.
You look at each step and say what you want to change.

## More information

<details>
<summary><b>What is free and what costs money</b></summary>

| | Price | Notes |
|---|---|---|
| [Blender](https://www.blender.org) 5.x and ffmpeg | free | the installer brings them if you don't have them |
| This engine, the example, the prompts | free | MIT |
| Python 3.9+, git | free | on a Mac: `xcode-select --install` |
| numpy, Pillow, scipy, requests | free | install.sh puts them in a private folder |
| Rendering | free | your own computer; no cloud |
| No voice: a silent story | free | the pictures and your sounds tell it (`new --silent`) |
| Voice, way 1: record yourself | free | faster-whisper finds the time of each word on your computer. Add it once with `./animation-engine-3d/install.sh --whisper` (its speech model, about 480 MB, downloads the first time) |
| Voice, way 2: ElevenLabs | **credits of your ElevenLabs plan** | optional. The script shows the credits and stops until you say yes |
| [Claude Code](https://claude.com/claude-code) | **needs a paid Claude plan or API credit** | check the current price on its page |
| Sounds and music | depends on you | none included. Use your own recordings or files whose licence lets you |

A graphics card (or an Apple Silicon Mac) and 16 GB of memory are recommended. Tested by hand on one Mac with Apple Silicon and 24 GB. On Windows, an automatic test installs everything and makes a short video with sound, on a computer without a graphics card.

</details>

<details>
<summary><b>Install Blender by hand</b></summary>

- **Mac:** download it from [blender.org/download](https://www.blender.org/download/), open the file and drag Blender to Applications.
- **Windows:** download it from [blender.org/download](https://www.blender.org/download/), or `winget install BlenderFoundation.Blender`.
- **Linux:** download it from blender.org, or `sudo snap install blender --classic`.

Tested on Blender 5.3. You only need this if the installer could not do it.

If a program is installed somewhere unusual, tell the engine where:
`export BLENDER=/path/to/blender`, `export FFMPEG=/path/to/ffmpeg`. Then check everything with `python3 animation-engine-3d/doctor.py`.

**Close Blender while the engine works.** It runs one heavy job at a time. If Blender is open (or another program is using ffmpeg) it says so,
waits five minutes at most and stops without losing any frame. To wait longer: `AE_WAIT_SECONDS=1800`.

</details>

<details>
<summary><b>Try the example yourself, in the terminal</b></summary>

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

</details>

<details>
<summary><b>What is inside</b></summary>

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

</details>

<details>
<summary><b>What it does not do</b></summary>

It makes toy-like characters with a round head and simple hands, not realistic people. There is no walk cycle, no cloth simulation and no
import of characters made in other programs. One character and one take per shot folder: it does not join several shots into one film. The mouth of the free mode follows the spelling of the words, not the exact sounds.

</details>

<details>
<summary><b>Is this the engine of the first tutorial?</b></summary>

No. This one is for full 3D characters. For flat drawn characters in a 3D world, use [animation-engine](https://github.com/codetoshorts/animation-engine), with the command `/animation-engine`. You can install both.

</details>

Licence: MIT ([LICENSE](LICENSE), [THIRD_PARTY.md](THIRD_PARTY.md)). No third-party models, images, sounds or voices are included.
