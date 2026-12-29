# 5 · Voice (skip it if nobody talks)

Claude makes the voice with ElevenLabs. It uses the credits of your ElevenLabs plan, and Claude asks you first.

```text
I want to use ElevenLabs. Help me set it up step by step: create the .env file where my API key goes and tell me how to paste the key there myself, never in this chat. Then ask me for the ID of the voice I want.
Show me how many credits my lines cost and how many I have left. Don't generate anything until I say yes. Then put each line where the action needs it.
```

You get: the voice, placed on the action.

<sub>Claude runs these for you, there is nothing to type: `scripts/voice.py .` · `scripts/place_lines.py .` · `toon.py check .`</sub>

[All the prompts in one page](../PROMPTS.md)
