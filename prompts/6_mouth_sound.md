# Prompt 6 — Mouth and sound

Silent story (sound on the frame):
```
The movement is locked: do not touch motion.py. Nobody talks, so the clock is the frame number.
Read each hit straight from the animation (beats of shot.json and motion.py): list every sound with its frame, its second and what we SEE
on that frame. If we do not see it, we do not hear it. Leave a short silence before the biggest hit.
Put them in sound.json tied to the beats, with the files of audio/ (only files I may use), and mix. If there is music, slide it until its
accent lands on a hit. Then measure the peak inside the finished mp4, not only in the wav: it must stay below -1 dB.
```

Talking story:
```
Render the frames where he speaks and make the close-up. For each word tell me if the lips close on M, B and P, if they open on the vowels,
and if his expression can still be read while he talks. On the blow the gesture wins over the word.
Then list every sound of the shot with its beat and what we SEE on that frame. If we do not see it, we do not hear it.
Put them in sound.json with the files of audio/ (only files I may use) and mix. The voice must be clear all the time.
```

Commands: `toon.py closeup . --at 0-1.5` · `scripts/mix.py .` · `toon.py video . --audio audio/mix.wav` ·
peak of the mp4: `ffmpeg -i out/draft_horizontal.mp4 -af astats=measure_perchannel=none -f null -` (line "Peak level dB").
