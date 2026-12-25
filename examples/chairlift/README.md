# Example: chairlift (3 shots, 2.7 s)

Line 1 of a short about missing the unload ramp on a chairlift:
"You didn't get off the chairlift. And now it's turning around."

| file | what |
|---|---|
| `story.md` | the shots in words |
| `script.txt` | narration, `N \| line` |
| `timings.json` | word timings from a real take (so you can try it without spending credits) |
| `shots.json` | 3 shots: 0-39, 39-54, 54-80 frames at 30 fps |
| `world.py` | the set: bull wheel, cable, chairs, deck, sign, pylons, snowy slope, firs |
| `shots.py` | `@build` / `@animate` for each shot |
| `cards/` | skier and operator cards, drawn with `characters/examples/*.py` |
| `voice.json` | voice settings (put your own `voice_id`) |

Try it (from the folder that contains `animation-engine-3d/`):

```bash
python3 animation-engine-3d/engine/shots.py animation-engine-3d/examples/chairlift          # words -> frames
python3 animation-engine-3d/engine/render.py animation-engine-3d/examples/chairlift --preview --shots 1
python3 animation-engine-3d/engine/review.py sheet animation-engine-3d/examples/chairlift/renders/preview/frames review/contact.jpg --every 5
```

Render time: the `--preview` command above renders at 432×768; time one shot on your machine before the whole short.
There is no audio file here: without `voice/voice.wav` the montage is silent.
