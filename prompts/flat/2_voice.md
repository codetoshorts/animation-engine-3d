# Prompt 2 — Voice first

```
Read STORY.md. Make ONE take with scripts/voice.py (show me characters and remaining credits first and wait for my yes). Then run voice_post.py and list the start time of every key word.
```

What happens:
- `scripts/voice.py` counts the characters, calls `scripts/credits.py` to read your remaining ElevenLabs credits, and asks for `y` before it spends anything.
- The take comes back from ElevenLabs `with-timestamps`: start and end time of every character.
- `scripts/voice_post.py` groups the characters into words, trims long pauses and writes `timings.json`.

Output: `voice/take1.mp3`, `voice/take1_align.json`, `voice/voice.wav`, `timings.json`.
