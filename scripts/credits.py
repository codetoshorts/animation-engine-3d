#!/usr/bin/env python3
"""ElevenLabs credits left (GET /v1/user/subscription). Never prints the key.

    python3 scripts/credits.py [characters_you_plan_to_spend]
Exit code 2 if there are not enough credits for that many characters."""
import json
import sys
import urllib.request

from _common import API, api_key


def remaining(project=None):
    req = urllib.request.Request(API + "/v1/user/subscription", headers={"xi-api-key": api_key(project)})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    return d["character_limit"] - d["character_count"], d["character_limit"], d.get("tier", "?")


if __name__ == "__main__":
    left, limit, tier = remaining()
    need = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    print(f"plan {tier}: {left} credits left of {limit}")
    if left < max(need, 1):
        print(f"NOT ENOUGH CREDITS for {need} characters. Nothing was generated.")
        sys.exit(2)
