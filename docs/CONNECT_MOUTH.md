# Your own mouth

`shot.json`: `"mouth": {"provider": "my_mouth.py"}` (a file in the shot folder) or the name of an importable module.

```python
def make(shot):            # shot.words = [{"word", "t0", "t1", "letters": [[c, t0, t1], ...]}, ...]  (letters only after voice_post.py)
    return MyMouth(shot)

class MyMouth:
    def at(self, t):       # t = seconds of the shot. Must be a pure function of t
        return {"shapes": {"A": .8, "MBP": 0.},   # any names of MOUTHS in char3d/poses.py, 0..1
                "talk": 1.,                       # 0 = the pose's mouth, 1 = the voice's mouth
                "keep": .35,                      # how much of a big expression shows through while talking (0 on closed lips)
                "brow": .02}                      # raises the eyebrows on stressed words
```

What makes it look right, whatever the source of the sounds:
- M, B, P always close the lips for at least one whole frame. If a word is too fast, drop a vowel, not the closure;
- no shape shorter than two frames, no more than about eight changes per second;
- the mouth goes 1-2 frames before the sound;
- on a blow or a scream return `talk` 0: the gesture wins over the word;
- between words closer than two tenths, do not go back to the resting smile.

A new mouth shape is one line in `MOUTHS` (every shape has the same points, so it blends with the others).
A forced aligner (word → phonemes → times) gives better times than spelling; put its result in a JSON in the shot folder and read it in `make`.
