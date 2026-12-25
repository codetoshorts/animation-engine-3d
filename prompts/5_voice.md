# Prompt 5 — Voice with times

**Silent story? Skip this step.** Nothing to record and no credits. The clock is the frame number: go to prompt 6.

Free, with your own voice:
```
I recorded script.txt in <FILE>. Get the time of every word, put each line where the action needs it, run check and tell me which beats moved.
```
With ElevenLabs (uses the credits of your plan):
```
Show me how many credits the voice of script.txt costs and how many I have left. Do not generate anything until I say yes.
One take. Then trim it, put each line where the action needs it, run check and tell me which beats moved.
```

Commands: `scripts/voice_local.py . memo.m4a` or `scripts/voice.py .` → yes → `--yes` → `scripts/voice_post.py .`;
then `scripts/place_lines.py . --at 0.3,2.1,3.65`.
