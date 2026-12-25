# Guide: a 3D animation with a character, step by step

`AE` is the folder of the engine. Each step has a prompt to paste in Claude Code, in `prompts/`. All commands also work without Claude.

**1. Story.** One character, one place, one action. Decide first if he talks or not. If there is a fact, check it before writing and write only
what it supports. Hook in the first second, a joke every four or five seconds, an ending that links back to the beginning.
Ask for a table and stop there: changing a row is free, changing a render is not. The seven parts that work for longer pieces:
1. weird first moment (or first line); 2. the context; 3. somebody laughs at him; 4. but / then / so: each thing causes the next one;
5. the big image; 6. the real reason (the fact); 7. dry ending that joins the start.
*Silent:* nobody talks, his face and body tell it, and every moment is a second of the action. Start with `toon.py new my_shot --silent`.
*Talking:* he tells it himself; the joke is the difference between what he says and what we see.

**2. Character.** Think of the black silhouette first. `character.json` has colours, sizes and extras. `toon.py sheet` draws him from every
side, with faces, body poses and mouths, on one picture. Stop until you like him.

**3. Movement, cheap.** Simple shapes, no detail. Write the path, the turns and the poses in `motion.py`. `toon.py check` tells you in a
second if he leaves the picture, if the camera jumps or if it crosses something you declared. `toon.py stills --at jump,land` shows single moments.

**4. Camera.** Pick the hardest shot and do it first. Write the brief before the code: where it starts, what it follows, where it is on each
beat, what it never crosses.
Then `toon.py draft` and look at the video on a loop. Change this until it is right; everything after this step is slow.

**5. Voice** (skip it if the story is silent)**.** Record yourself (`scripts/voice_local.py`) or use ElevenLabs (`scripts/voice.py`, shows the credits and waits). The beats of
`shot.json` can be words, so the jump happens when he says "jump". `scripts/place_lines.py` gives back the silences that the action needs.

**6. Mouth and sound.** The mouth follows the words by itself. `toon.py closeup` shows the face frame by frame. Then `scripts/mix.py` puts
your sounds on their beats and lowers them while he speaks. In a silent story lock the movement first: the sound goes on the frame.

**7. Set and light.** `world.py`. Three depths, simple shapes, an edge of light round him. Make one picture in final quality first.

**8. Render.** `toon.py final`. Close it when you need the computer and run it again: it continues. It refuses to mix two versions.

**9. Review.** Contact sheet with one frame every half second (`toon.py draft my_shot --every 15`) and one question: where does the image stop
following the story? Then close-up, and numbers: `toon.py light` compares the edge of the head with the face.

## If something fails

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
