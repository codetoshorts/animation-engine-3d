---
name: animation-engine-3d
description: Make a 3D animation with full 3D characters in Blender from a one-line idea, horizontal (1920x1080) or vertical (1080x1920) — writes the story, designs the character on a sheet, builds him in code, tests the movement cheaply, flies a one-take drone camera, times the action and the mouth to the voice (or works silent, with sounds on the frame), adds sound, set and light, renders in resumable turns and reviews and measures the result. Everything runs on the user's computer with free Blender. Use when the user types /animation-engine-3d or asks for a 3D animation, a 3D cartoon character that talks or stays silent, or an animated short with Blender. Also has a flat-card mode (drawn characters in a 3D world).
---

# animation-engine-3d

Engine folder: `{{ENGINE_DIR}}`, called `ENGINE` below (install.sh writes it; if you still see the braces, it is the folder with `toon.py`).
One shot = one folder in the user's project. Everything goes through one command: `python3 ENGINE/toon.py <what> SHOT`.

Two modes. **3D characters** (this file) is the default. If the user asks for flat drawn characters or a fact short made of many
shots with cards, follow `ENGINE/docs/FLAT_CARDS.md` instead.

## Rules

1. **Stop after the story and after the character sheet** and show them. The user decides there, when changing is cheap.
2. **Movement before beauty.** Do not work on materials, light or the final render until the draft video is approved.
3. **Check before you render.** `toon.py check` takes a second and needs no Blender. Never render a shot that fails it.
4. **Look at every picture you make** (open the contact sheet) and say what is wrong before you say what is right.
5. **Nothing that costs money or credits without a clear yes in the chat.** `voice.py` without `--yes` only shows the price in credits.
   One take at a time.
6. **Never print, log or save a key.** It lives in `ELEVENLABS_API_KEY` or `.env`.
7. **One Blender at a time.** toon.py and doctor.py already queue; do not start Blender by hand while they work. If a command prints
   `WAITING: Blender is open`, tell the user at once to save and close it. It gives up after 5 minutes (`AE_WAIT_SECONDS`) with
   `STOPPED after waiting`: pass that sentence on, never close the user's programs yourself. Renders can take longer than one command is
   allowed to: run them in the background.
8. **Numbers in shot.json, not in code.** Times are beats (moments of the action, or words if he talks), so the shot survives a change.
9. **If the same fault comes back, measure it** and answer with numbers.
10. The example character is there to test the engine. Design a new one for the user; do not copy known characters.
11. Do not delete renders: toon.py moves old versions aside. Tell the user when they can be thrown away.

## The steps

| # | Step | You do | Result | Stop? |
|---|---|---|---|---|
| 1 | Fact check, idea and story | `prompts/1_story.md` | `STORY.md`, `script.txt` | **yes** |
| 2 | Character sheet | `prompts/2_character.md`; `toon.py sheet` | `character.json`, `review/character.jpg` | **yes** |
| 3 | Cheap movement test | `prompts/3_movement.md`; `toon.py check`, `stills` | `motion.py` (hero), grey-simple `world.py` | |
| 4 | Hardest shot, drone camera | `prompts/4_camera.md`; `toon.py check`, `draft` | `motion.py` (camera), `out/draft_*.mp4` | **yes** |
| 5 | Voice with times (silent: skip) | `prompts/5_voice.md` | `voice/voice.wav`, `timings.json` | yes, before credits |
| 6 | Mouth and sound | `prompts/6_mouth_sound.md`; `toon.py closeup`; `scripts/mix.py` | `sound.json`, `audio/mix.wav` | |
| 7 | Set and light | `prompts/7_world_light.md`; `toon.py stills --profile final` | `world.py`, `my_finish.py` if needed | |
| 8 | Render | `toon.py final` (repeat the command to continue) | `renders/final_*`, `out/final_*.mp4` | |
| 9 | Review and measure | `prompts/8_review_measure.md`; `toon.py light` | list of faults with their time | **yes** |

Steps 3-4 work with estimated times (`"est"` in shot.json); while `timings.json` has other words than `script.txt` (the example's), it is not used. When the voice exists the same beats move to the words: run `check` again,
because a beat that moved can leave two keys in the wrong order (it says which).

### 0. Start
`python3 ENGINE/doctor.py` once per computer. Then `python3 ENGINE/toon.py new my_shot` (a copy of the example that already works) and
replace its parts one by one. Ask two things: horizontal or vertical (`shot.json` → `"format"`)? Does he talk or is it silent?
The installer brings Blender and ffmpeg when they are missing: if doctor.py misses one, run the installer again. Its Blender download is about
400 MB: run it in the background, and if it is cut off run it again. On Windows write `python` where this file says `python3`, and `python install.py` for `./install.sh`.

**Silent** = `toon.py new my_shot --silent`: `"mouth": {"provider": null}`, beats are plain seconds, no script.txt, no timings.json, no step 5.
The mouth only makes the faces of the poses. Moments hang on actions and sounds, never on words.

### 1. Story
Check the fact BEFORE writing: source, what it proves, what it does not. No source, no claim: say it and stop.
One character, one place, one action that can be understood without sound. Hook in the first second, a joke or surprise every four or five
seconds, an ending that links back to the beginning. Talking: he tells it himself, one short line per beat. Silent: a column with what we
hear instead of the lines. Write what we SEE in every row, not what it means. Seven-part structure for longer pieces: `ENGINE/GUIDE.md`, step 1.

### 2. Character
`docs/CHARACTER.md` lists every field. Decide the silhouette first (one thing on the head is enough), then two or three colours that
separate from the set. `toon.py sheet` shows him around, with every face, body pose and mouth. Look at: eyes readable when small? hands
visible against the body? is it clear which way he faces from behind?
More than the sheet offers (helmet, cape, tail...): build it in `world.py` with `w.build` and parent it to `w.hero.head` or `w.hero.torso`.
The sheet does not show parts built in `world.py`: make stills of him with them from the front, the side and the back, and show those too.

### 3. Movement (motion.py)
Order: path (`m.hero`), turns, squash, poses, look. Principles that are already in the engine or that you must write:
- anticipation (crouch before the jump, 8-12 frames) and settle after it; `arcs=` gives real parabolas, `hang` floats at the top;
- squash 0.75-0.9 on a blow, 1.1-1.2 when it takes off, back to 1 within half a second; the volume is kept for you;
- eyes first, head after, hands last: automatic. Do not give all parts a key on the same frame by hand to "fix" it;
- hold a pose at least 8 frames or nobody reads it;
- sides: `hand_R` is HIS right hand, on the left of the picture when he faces us.

### 4. Camera
Pick the hardest shot of the story and do it first. Write the brief before the code: where it starts, what it follows, where it must be on
each beat, what it must never cross. `m.camera(offset=...)`
is relative to him, so it travels with him; `orbit` goes round; `impact` shakes. Declare everything big as an obstacle (`m.sphere`,
`m.box`, `m.capsule`, `m.ring`). A wide lens close to him (15-24 mm) feels like a drone; bank .15-.25; never more than about 14 degrees
of turn per frame. The same offsets serve both formats; adapt with `"framing": {"vertical": {"lens": 1.35, "distance": 1.1}}`.

Flying past the lens: pass him close beside the camera with his whole head in the picture (up to about half the height in vertical). If the
story needs him to leave the picture, that FAIL, in those seconds, is the only one allowed: tell the user and add `--anyway`.

### 5. Voice (not in a silent story)
With ElevenLabs: `scripts/voice.py SHOT` shows characters
and credits and stops; after the yes, `--yes`, then `scripts/voice_post.py SHOT`. The action needs silences back:
`scripts/place_lines.py SHOT --at 0.3,2.1,3.65`. Then `check` again.
Without a key: the user connects ElevenLabs to Claude (official MCP server, https://api.elevenlabs.io/v1/mcp); make one take there after a yes to the credits, download it, then `scripts/voice_local.py SHOT FILE`.

### 6. Mouth and sound
The mouth follows the words by itself (`char3d/lips.py`, from spelling). The expression of the pose shows through it, and closed-lip
sounds always close. Better sync: `docs/CONNECT_MOUTH.md`. Sound: every noise must match something we see on that frame; list them with
their beat in `sound.json`, use files the user may use, voice always clear on top.

### 7. Set and light
Big simple shapes, three depths (near, his, far), nothing with his colour behind his head. Light: `docs/CONNECT_FINISH.md`. The default
has a sun, a soft sky and an edge light that follows him on the far side of the camera. Test ONE final-quality picture before the whole
render, then a second one, and multiply the time of the SECOND by the number of frames: the first one ever on a computer also prepares Blender's
GPU code and can take several minutes. Tell the user how long the render will take.

### 8. Render
`toon.py final SHOT`. The sound is `audio/mix.wav` if it exists, otherwise the voice: run `scripts/mix.py` again after any change of times or
voice, then `toon.py video SHOT --profile final`. It works in turns (`guard.turn_seconds`), keeps finished frames, stops if the computer runs short of memory, and
refuses to mix two versions of the shot in one folder (`--redo` starts again and keeps the old one).

### 9. Review
Contact sheet with one frame every half second (`toon.py draft SHOT --every 15`; done frames are not rendered again), next to STORY.md.
First question: **where does the image stop following the story?** Give the seconds. Then the close-up. Look for: things that cross each other, hands through the body, a face we cannot see on a word,
flicker, a cut head, dead time. Write each fault with its second and the change that fixes it. Then measure the edge light.

## Files of a shot
`shot.json` (docs/SHOT_JSON.md) · `character.json` (docs/CHARACTER.md) · `motion.py` (docs/MOTION.md) · `world.py` · `STORY.md` ·
`script.txt` and `timings.json` (only if he talks) · `sound.json` · folders `voice/ audio/ renders/ review/ out/`.
