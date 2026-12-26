# Free guide: vertical 3D animated shorts with Claude + Blender

Commands assume your short lives in the current folder and the engine was cloned into `./animation-engine-3d`
(`AE=animation-engine-3d`). Everything here is free except your Claude plan and the voice credits of your ElevenLabs plan.

## 1. Install

Paste the one-line prompt from the [README](../README.md) into Claude Code inside an empty folder. It clones the repo,
runs `install.sh` and `doctor.py`. The doctor checks Python, ffmpeg, Blender, the GPU Blender can see, memory, free
disk and your ElevenLabs key (present or not, never shown), then renders one test frame and times it.
The very first GPU render with a new Blender install compiles the Cycles GPU kernels once (about 5 minutes on an
M5 Pro); the doctor says so, then times the frame again.
When it says *Ready*, type `/animation-engine-3d`.

## 2. Story with Claude

Start from **one verified fact** (with a source you checked). Prompt: [`docs/flat_prompts/1_story.md`](flat_prompts/1_story.md).
"Stop at the storyboard": read the story before a single frame gets built.

The seven-part structure (from the transcripts of fifteen viral 3D shorts):

1. **Weird first line** — the strange, concrete picture, no context ("You just got thrown out of a plane.").
2. **"You see…"** — the context, in the second or third sentence.
3. **Someone laughs** — a boss, rival or neighbour mocks the hero with one funny line of dialogue.
4. **But / Then / So** — escalation: it looks like the wrong choice, with one concrete number.
5. **Visual climax** — the big picture, right before the explanation.
6. **"You see…" (the real reason)** — the real fact, in one to three simple sentences, told to **you**.
7. **Dry ending, loop** — no like/subscribe; end so the video can start again.

Output: `STORY.md` and `script.txt` with one line per shot, written `N | text`.

## 3. Voice first

Record the voice before animating anything. If you animate first, every change in word order means re-rendering.
Prompt: [`docs/flat_prompts/2_voice.md`](flat_prompts/2_voice.md).

1. Pick a voice in the ElevenLabs voice library and put its id in `voice.json` (copy `examples/chairlift/voice.json`).
   `speed` goes from 0.7 to 1.2 (1.2 is the API maximum). Some models accept a performance tag in brackets at the
   start, like `[fast, playful]` (`--tag`); try it, keep the take that sounds better.
2. `python3 $AE/scripts/voice.py .` shows characters, credits left and settings, and stops.
   Say yes, then `python3 $AE/scripts/voice.py . --yes`. One take; a second only if the first is wrong.
3. ElevenLabs `with-timestamps` returns the start and end of every character.
   `python3 $AE/scripts/voice_post.py .` groups them into words, trims long pauses, and writes `voice/voice.wav` and
   `timings.json`. Hand fixes after listening go in an optional `voice_fix.json` (see the script header).
4. Optional check with local Whisper: `python3 $AE/scripts/check_words.py .`

## 4. Claude directs (one agent is enough)

The same agent plans the shots, writes the Blender code and reviews the frames.

- Write `shots.json`: every shot's first and end frame (`a`, `b`), set, look, action and words. Cuts land on words:
  `python3 $AE/engine/shots.py .` prints every word with its frame.
- Prompt [`docs/flat_prompts/3_hardest_shot.md`](flat_prompts/3_hardest_shot.md): the hardest shot gets a camera brief with three
  things — **where we start, what we follow, where we must be on each word** — then only that shot is built as a test.
- Test: `python3 $AE/engine/render.py . --preview --shots 3` (432×768, 12 samples).

In code, hit a word with `word("turning", k)` (frame inside shot k) — see `examples/chairlift/shots.py`.

## 5. World and look

- `engine/looks.py`: `morning`, `overcast`, `golden`, `interior`, `snow`. Name one per shot in `shots.json`.
  Sun colour comes from a colour temperature (K) and is placed relative to the camera (`side`).
- `engine/materials.py`: painted surfaces with tone variation, dark seams, light worn edges, wood, snow, glass.
- `engine/detail.py`: firs, rocks, grass tufts, snow clumps, floating motes (instances, cheap).
- Textures are painted in code by `engine/bake_textures.py` (nothing to download or license).
- After the render, `engine/optics.py` adds the film look: colour pass, halation, slight chromatic aberration,
  vignette and grain that changes every frame.

## 6. Slow-shot check

A shot can move and still feel stuck: the chair travels, but the world barely changes. Make a contact sheet,
one frame every ten with the frame number on each:

`python3 $AE/engine/review.py sheet renders/preview/frames review/contact.jpg --every 10`

Prompt [`docs/flat_prompts/4_review_1fps.md`](flat_prompts/4_review_1fps.md): ask where the image stops following the narration.
Usual fix: keep the timing, move the camera (or the subject) further per frame.

## 7. Measure, don't ask for "better"

"It doesn't look right" can't be fixed. A number can. Prompt [`docs/flat_prompts/5_measure.md`](flat_prompts/5_measure.md).

- `python3 $AE/engine/measure.py head cards/hero.png` → head width, height (vertical line through the centre), ratio.
- `python3 $AE/engine/measure.py rim frame.png --box x0,y0,x1,y1` → rim brightness vs cheek, in %.
- `python3 $AE/engine/measure.py shot renders/preview/frames/u5 --box ... --every 10` → across a shot.

Same for motion: if a character's idle sway is too big, measure it and give a target.
Same for light: "shot 5 as bright as this reference, readable on a phone at low brightness".

## 8. Your own characters

`characters/kit_basic.py` draws flat cards: ball head, bean body, stick limbs, mitten hands, a few faces and poses.
Start from `characters/examples/skier.py`. Draw every expression and pose you need into `cards/`.

First check after any change: **are the feet still planted in the same spot?**
`python3 $AE/characters/kit_basic.py --check cards/*.png`. In 3D, check that boots, skis and seats do not sink.

## 9. Final render

`python3 $AE/engine/render.py .` renders 1080×1920 in short turns (12 frames each, through the one-job lock).

- Stop it any time and run it again: finished frames are kept.
- `status` shows what is missing; `accept 3` marks a complete shot as good with the current code; `--redo` starts a
  shot again. If you change code while a shot is half done, that shot is redone in full (no mixed versions).
- Isolated black frames are detected and rendered once more.

## 10. Montage

`render.py` ends with the montage: frames + `voice/voice.wav` + any `audio/*.wav|mp3` you add (music/effects you have
the rights to) → `out/short.mp4` (H.264, 1080×1920). Manual: `python3 $AE/engine/montage.py renders/final/frames out/short.mp4 --voice voice/voice.wav`.
Captions (optional): `python3 $AE/scripts/captions.py .` → `captions.srt`.

## 11. What it really costs

Our own numbers, from the render logs of shorts made with this engine (MacBook Pro, M5 Pro, 24 GB):

- One short (2,048 frames at 1080×1920): 4.15 h of Blender, 5 h 01 min on the clock, about 7.3 s per frame.
- Our longest one: 6.7 h. Six shorts: about 16.5 h of rendering in total.
- Extra money: 0 (Blender, the engine and the textures are free). Voice: from the credits included in our ElevenLabs plan.
- Claude usage per video: we did not track it, so we don't quote a number.

Your times depend on your GPU: run `doctor.py` and multiply its test-frame time.

## Troubleshooting

| Problem | Fix |
|---|---|
| Black frames or a black patch in one frame | `render.py` re-renders them once; if it stays, `--redo` that shot |
| A shot half done with old code | it is moved to `renders/<mode>/old/` and redone in full automatically |
| Blender sees no GPU | `doctor.py` says so; Cycles falls back to CPU (slow). Update GPU drivers / Blender |
| ElevenLabs 429 | too many requests at once; `voice.py` waits and retries (not billed) |
| "the take does not match the script" | the take skipped or changed a word: listen, then make a second take |
| Two renders at once | don't: everything heavy goes through `engine/run_locked.py` |
