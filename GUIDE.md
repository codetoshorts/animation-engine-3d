# Guide: a 3D animation with a character, step by step

You don't have to learn any command: Claude runs them for you. In each step, copy the prompt, paste it into Claude Code, and look at the result.
All the prompts are in one page: **[PROMPTS.md](PROMPTS.md)**. This guide explains why each step is there.

**0. Install.** Once. [Copy the install prompt](PROMPTS.md#0--install-once).

**1. Story.** ([prompt](PROMPTS.md#1--story)) One character, one place, one action. If there is a fact, check it before writing. Hook in the first
second, a joke every 4-5 seconds, and an ending that links back to the beginning. Stop at the table: changing a row is free, changing a finished
video is not. For longer stories, use these seven parts:

1. A weird first moment.
2. The context.
3. Somebody laughs at him.
4. But, then, so: each thing causes the next one.
5. The big image.
6. The real reason (the fact).
7. A dry ending that joins the start.

**2. Character.** ([prompt](PROMPTS.md#2--character)) Think of his black silhouette first: can you recognise him? Stay here until you like him.

**3. Movement.** ([prompt](PROMPTS.md#3--movement)) Plain shapes, no detail. It is fast, so this is the moment to change things.

**4. Hardest shot and camera.** ([prompt](PROMPTS.md#4--hardest-shot-and-camera)) Do the hardest shot first: where we start, what we follow, where we need to
be on each beat. Watch the test video several times. Everything after this step is slower.

**5. Voice.** ([prompt](PROMPTS.md#5--voice-skip-it-if-nobody-talks)) Skip it if nobody talks. Your own voice is free. ElevenLabs uses the credits of your plan.

**6. Sound.** ([prompt](PROMPTS.md#6--sound-and-mouth-if-he-talks)) Every sound goes on the exact frame of its hit. If we don't see it, we don't hear it.

**7. Place and light.** ([prompt](PROMPTS.md#7--place-and-light)) Pick any place. Finish one picture first and check how long the whole video will take.

**8. Review, fix and final video.** ([prompt](PROMPTS.md#8--review-fix-and-final-video)) One frame every half second, in one sheet. Where does the picture stop moving
on? Fix that in the cheap version (there is a prompt for it), then make the final video. You can stop it when you need the computer and continue later.

## If something fails

Copy the message into Claude Code and ask it to fix it. These are the answers it will need:

| You see | Do this |
|---|---|
| `key ... is not after ...` | two moments crossed, usually after a new voice: move that key in motion.py, or the line with place_lines.py |
| `FAIL head cut by the edge` | larger `distance` or smaller `lens` around those seconds, or `aim` nearer to the head |
| `FAIL camera hits ...` | move the offset at that beat; if the obstacle is only decoration, make its shape in motion.py more exact |
| He looks too small in vertical | `framing.vertical.lens` 1.3-1.6 |
| `STOPPED: the shot changed` | `--redo`; the older frames are kept in a folder ending in `_old1` |
| `STOPPED: short of memory` | close other programs and repeat the command |
| `WAITING: Blender is open` | save your work and close Blender: the engine goes on by itself |
| `STOPPED after waiting` | another Blender or ffmpeg was still running. Close it, or repeat the command with `AE_WAIT_SECONDS=1800` in front |
| `The voice is missing` | make the voice first (step 5); a silent story does not need that command |
| The first final picture takes minutes | Cycles prepares the graphics card once per Blender version |
| He slides over the floor | there is no walk cycle; use jumps, rides or a cut |
