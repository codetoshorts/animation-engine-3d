# Prompt 4 — Hardest shot first, camera like a drone

```
Here are STORY.md, the cast and the times of the big moments (beats in shot.json).
Pick the hardest shot of the story and tell me in two lines why it is the hardest. We do that one first: if it works, the rest will.
Write its camera brief before the code, in PROMPT.md:
START: where the camera is and what we see first.
FOLLOW: what it follows, on which side, how close.
ON EACH BEAT: "<beat 1>" -> <where the camera must be>. "<beat 2>" -> <...>. "<last beat>" -> <...>.
NEVER: what it must not cross or hide.
One take, no cuts. It is a drone: it arrives a little late, leans into the curves, shakes on the blow, and comes close with a wide lens.
Declare every big object as an obstacle. Then code only that shot, run check, render the draft and look at one frame out of six.
Tell me the seconds where the image stops moving with the action, or where I cannot see his face when his face is the joke.
```

A beat is a moment of the action ("launch"), or a word if he talks. Each shot of the story is its own folder.
Commands: `toon.py check .` · `toon.py draft .` → `out/draft_<format>.mp4`.
