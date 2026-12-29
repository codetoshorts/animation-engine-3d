# 5 · Voice (skip it if nobody talks)

Copy this and paste it. Claude makes the voice and finds the second of every word. You only sign in to your ElevenLabs account and say yes to the price, which is paid with your credits.

```text
Make the voice of my Short with ElevenLabs. The text is in
script.txt.

1. If there is already an audio file with that text in this folder, use
   it and go to step 4.
2. If ElevenLabs is not connected, connect it yourself with its official
   MCP server, https://api.elevenlabs.io/v1/mcp, and tell me step by
   step what to click to sign in to my account. If the session has to
   restart, tell me. Never ask me for keys or passwords.
3. Choose a voice that fits the text. Tell me which one it is, how many
   credits it costs and whether my plan lets me use it on YouTube, and
   wait for my yes. Make one single take, download it and save it in
   this folder as voice.mp3. If you can't download it, tell me which
   button to click.
4. Run ./animation-engine-3d/install.sh --whisper if the free word
   timing is missing, then scripts/voice_local.py with that audio. Put
   each line where the action needs it, run the check and tell me what
   moved.
5. Show me the list of words with their seconds, and stop. From now on,
   every shot and every caption must match it.
```

You get: the voice, placed on the action.

<sub>Claude runs these for you, there is nothing to type: `scripts/voice_local.py . FILE` · `scripts/place_lines.py .` · `toon.py check .`</sub>

[All the prompts in one page](../PROMPTS.md)
