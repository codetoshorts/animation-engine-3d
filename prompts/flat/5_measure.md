# Prompt 5 — Measure, don't ask for "better"

```
Don't tell me it looks better — measure it. Head width/height ratio across the shot (vertical line, not chin vs widest line) and rim light vs cheek brightness; target rim ≥ 20 % brighter. Report numbers before and after.
```

Tools:
- `python3 animation-engine-3d/engine/measure.py head <card.png or frame.png> [--box x0,y0,x1,y1]`
- `python3 animation-engine-3d/engine/measure.py rim <frame.png> --box x0,y0,x1,y1`
- `python3 animation-engine-3d/engine/measure.py shot <render folder> --box x0,y0,x1,y1 --every 10`

If Claude keeps repeating the same mistake, give it a way to measure it.
