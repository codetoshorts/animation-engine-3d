# Prompt 3 — Cheap test of the movement

```
Only movement now: plain set of simple shapes, default light, no detail.
Write motion.py from STORY.md. Give me first the list of key moments with their second: anticipation, take-off, top, contact, settle.
Rules: he crouches before he jumps; he stretches when he leaves and squashes when he lands, keeping his volume; eyes before head, head before
hands; no pose shorter than 8 frames. Give each big moment a name in the beats of shot.json and tie the movement to those names.
(Silent story: beats are plain seconds, named after the action: "launch", "goggles", "land". Faces must read alone: no two in a row alike.)
Run check until it passes, then stills at each key moment, look at them, and correct what you see.
```

Commands: `toon.py check .` · `toon.py stills . --at "0,jump-0.1,jump+0.2,land+0.05"` · `--wire` for the wire mesh.
