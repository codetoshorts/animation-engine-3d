# Prompt 3 — Hardest shot (camera brief + one test shot)

```
Here are the recording, timings.json and the story with the cast. Pick the hardest shot and write a camera brief with three things: where we start, what we follow, and where we must be on each word. Then build only that shot as a 432×768 preview with 12 samples.
```

The brief goes into `PROMPT.md` under `HARDEST SHOT`:
- START: what the first frame shows.
- FOLLOW: what the camera follows during the shot.
- ON EACH WORD: where the camera/character must be on each key word (use `shots.at_word("...")`).

Test render: `python3 animation-engine-3d/engine/render.py . --shots <id> --preview` (432×768, 12 samples).
