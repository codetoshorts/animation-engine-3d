# 8 · Review, fix and final video

**Review**

```text
One frame every half second, in one sheet.
Where does the picture stop moving on?
Give me each second where that happens and the smallest change that fixes it: faster action, another pose, or a camera move.
Then list the faults you see, with their second: hands through the body, his face hidden, a cut head, a sound without its picture.
If a fault comes back, measure it: give me the number now and the number you want.
```

**Fix**

```text
Fix everything on that list in the cheap test video, then show me the sheet again. Don't start the final video yet.
```

**Final video**

```text
Render the whole video in final quality, with the sound. If it stops, continue where it was. When it's done, open the video, check it, and tell me where the MP4 is.
```

You get: your video, in the `out` folder of your shot.

<sub>Claude runs these for you, there is nothing to type: `toon.py draft . --every 15` (half a second at 30 fps) → `review/draft_<format>.jpg` · `toon.py closeup . --at 0-5 --every 2` · `toon.py light .` · `toon.py check .` · `toon.py final .` → `out/final_<format>.mp4`</sub>

[All the prompts in one page](../PROMPTS.md)
