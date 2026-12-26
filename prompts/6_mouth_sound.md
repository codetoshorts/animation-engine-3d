# 6 · Sound (and mouth, if he talks)

**Which sounds you need**

```text
Which sounds does my story need? Give me a short list with what to search for, create the audio folder, and open it for me.
```

**Download them, for example from [freesound.org](https://freesound.org) (check the licence of each one), put them in that folder, and paste this**

```text
The movement is locked: don't touch it.
Read each hit straight out of the animation code. List every sound with its frame, its second and what we see on that frame. If we don't see it, we don't hear it.
Use the files in the audio folder, put each one on its exact frame. If there is music, slide it until its accent lands on a hit.
If he talks, check that his lips close on M, B and P, and keep the voice clear above everything.
Mix it, then measure the loudest peak of the finished video: it must stay below -1 dB.
```

You get: the test video with sound.

<sub>Claude runs these for you, there is nothing to type: `toon.py closeup . --at 0-1.5` · `scripts/mix.py .` · `toon.py video . --audio audio/mix.wav` · peak: `ffmpeg -i out/draft_horizontal.mp4 -af astats=measure_perchannel=none -f null -` (line "Peak level dB")</sub>

[All the prompts in one page](../PROMPTS.md)
