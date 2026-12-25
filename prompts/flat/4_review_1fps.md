# Prompt 4 — Slow-shot review (contact sheet)

```
Export one frame every ten frames of this render as a contact sheet, with the frame number on each. Tell me where the image stops following the narration. Keep the timing, move the camera further.
```

Contact sheet: `python3 animation-engine-3d/engine/review.py sheet <render folder> review/contact.jpg --every 10`
(one frame per second at 30 fps: `--every 30`).
