#!/usr/bin/env python3
"""ONE narration take with ElevenLabs text-to-speech WITH TIMESTAMPS (start/end time of every character).

    python3 scripts/voice.py PROJECT                 shows characters, credits left, voice and settings, then STOPS
    python3 scripts/voice.py PROJECT --yes           after you said yes: makes the take
Options: --take 1  --tag "[fast, playful]"  --voice-id ID  --model eleven_multilingual_v2  --speed 1.1  --max-takes 2  --reserve 0

Voice settings come from PROJECT/voice.json if it exists (see examples/chairlift/voice.json); flags override it.
The API key is read ONLY from the ELEVENLABS_API_KEY environment variable (or a .env file); it is never printed or saved.
Writes PROJECT/voice/take<N>.mp3, take<N>.wav and take<N>_align.json (text, settings, character alignment)."""
import argparse
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

from _common import API, api_key, narration, ffmpeg
import credits

DEFAULT = {"voice_id": "", "model_id": "eleven_multilingual_v2", "output_format": "mp3_44100_128", "language_code": None,
           "settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True, "speed": 1.1}, "tag": ""}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--yes", action="store_true", help="spend the credits (only after the user said yes)")
    ap.add_argument("--take", type=int, default=1)
    ap.add_argument("--tag", default=None, help='performance tag at the start, e.g. "[fast, playful]" (eleven_v3 style models)')
    ap.add_argument("--voice-id", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--speed", type=float, default=None, help="0.7..1.2 (1.2 is the API maximum)")
    ap.add_argument("--max-takes", type=int, default=2)
    ap.add_argument("--reserve", type=int, default=0, help="never go below this many credits")
    o = ap.parse_args()
    proj = os.path.abspath(o.project)
    cfg = json.loads(json.dumps(DEFAULT))
    vj = os.path.join(proj, "voice.json")
    if os.path.exists(vj):
        u = json.load(open(vj))
        cfg.update({k: v for k, v in u.items() if k != "settings"})
        cfg["settings"].update(u.get("settings", {}))
    if o.voice_id:
        cfg["voice_id"] = o.voice_id
    if o.model:
        cfg["model_id"] = o.model
    if o.speed:
        cfg["settings"]["speed"] = min(1.2, max(0.7, o.speed))
    if o.tag is not None:
        cfg["tag"] = o.tag
    if not cfg["voice_id"]:
        sys.exit("no voice: put \"voice_id\" in PROJECT/voice.json or pass --voice-id (pick a voice in the ElevenLabs voice library)")
    if o.take > o.max_takes:
        sys.exit(f"max {o.max_takes} takes (raise --max-takes if you really want more)")
    text = " ".join(t for _, t in narration(proj))
    sent = (cfg["tag"].strip() + " " if cfg["tag"] else "") + text
    left, limit, tier = credits.remaining(proj)
    print(f"text: {len(sent)} characters (about {len(sent)} credits on character-billed plans)")
    print(f"credits: {left} left of {limit} (plan {tier}); after this take: {left - len(sent)}")
    print(f"voice {cfg['voice_id']} · model {cfg['model_id']} · speed {cfg['settings']['speed']} · tag {cfg['tag'] or '-'}")
    if left - len(sent) < o.reserve or left < len(sent):
        sys.exit("STOPPED: not enough credits (nothing was generated, nothing was bought)")
    if not o.yes:
        if sys.stdin.isatty():
            if input("Spend them? [y/N] ").strip().lower() != "y":
                sys.exit("not generated")
        else:
            print("NOT GENERATED. Ask the user; if they say yes, run again with --yes")
            return
    url = f"{API}/v1/text-to-speech/{cfg['voice_id']}/with-timestamps?output_format={cfg['output_format']}"
    body = {"text": sent, "model_id": cfg["model_id"], "voice_settings": cfg["settings"]}
    if cfg.get("language_code"):
        body["language_code"] = cfg["language_code"]
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"xi-api-key": api_key(proj), "Content-Type": "application/json"})
    for attempt in range(8):        # 429 = too many requests at once: wait and retry (not billed)
        try:
            d = json.load(urllib.request.urlopen(req, timeout=180))
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 7:
                msg = e.read().decode(errors="replace")[:300]
                sys.exit(f"ElevenLabs error {e.code}: {msg}")
            print("429, retrying in 20 s")
            time.sleep(20)
    vd = os.path.join(proj, "voice")
    os.makedirs(vd, exist_ok=True)
    mp3, wav = os.path.join(vd, f"take{o.take}.mp3"), os.path.join(vd, f"take{o.take}.wav")
    open(mp3, "wb").write(base64.b64decode(d["audio_base64"]))
    json.dump({"text": sent, "model": cfg["model_id"], "voice_id": cfg["voice_id"], "settings": cfg["settings"], "tag": cfg["tag"],
               "alignment": d.get("alignment")}, open(os.path.join(vd, f"take{o.take}_align.json"), "w"), ensure_ascii=False, indent=1)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", "48000", wav], check=True)
    print("wrote", wav, len(sent), "characters")


if __name__ == "__main__":
    main()
