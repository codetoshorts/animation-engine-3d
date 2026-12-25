# Prompt 8 — Review and measure

```
Make a contact sheet with one frame every half second and look at it next to STORY.md.
First question: WHERE DOES THE IMAGE STOP FOLLOWING THE STORY? For each half second say what the story says is happening and what the picture
shows. Mark the stretches where the story has moved on and we are still looking at almost the same picture, and the jokes that cannot be seen.
For each one give the second and the smallest change (faster action, another pose, move the camera). Keep the times of the beats.
Then look at the close-up of the final and list the faults with their second: things that cross each other, hands through the body, his face
hidden when it matters, a cut head, flicker, dead time, a sound without its picture. For each one, the smallest change that fixes it.
Do not write "it looks good". If a fault was already on the last list, measure it (size of the head, edge light, distance, speed) and give me
the number before and the number you want.
```

Commands: contact sheet `toon.py draft . --every 15` (15 frames = half a second at 30 fps; it does not render again what is already done) →
`review/draft_<format>.jpg` · `toon.py closeup . --at 0-5 --every 2` · `toon.py light .` · `toon.py check .`
