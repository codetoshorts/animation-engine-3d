#!/usr/bin/env python3
"""Race skier "21" (the thumbnail character), built only with kit_basic.

    python3 characters/examples/skier.py [out_folder]     -> skier_*.png cards"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit_basic import Character, draw, save, POSES, FACES, beanie, goggles, stripe, bib, skis, poles  # noqa: E402

RED, WHITE, NAVY = "#e8323a", "#fbf6f0", "#26304f"


def hat(pen, c, D):
    beanie(RED, WHITE)(pen, c, D)
    goggles("#f07a28", NAVY)(pen, c, D)


SKIER = Character(skin="#f2c9a0", top=RED, bottom=RED, shoes="#f2c22c", hands=WHITE, hat=hat,
                  extras=[stripe(WHITE, -1), stripe(WHITE, 1), bib("21", WHITE, (38, 48, 79, 255))])

CARDS = {
    "skier_stand": (POSES["stand"], FACES["determined"]),
    "skier_tuck": (POSES["tuck"], FACES["grin"]),
    "skier_shock": (POSES["shock"], FACES["shock"]),
    "skier_sit": (POSES["sit"], FACES["neutral"]),
    "skier_reach": (POSES["reach"], FACES["shock"]),
    # seated on a chair: no skis drawn (the engine adds 3D skis that follow the boots)
    "skier_sit_reach": (dict(POSES["sit"], arm_r=(85, 0)), FACES["shock"]),
    "skier_sit_shock": (dict(POSES["sit"], arm_l=(125, -25), arm_r=(125, -25)), FACES["shock"]),
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), "cards")
    for k, (pose, face) in CARDS.items():
        behind = [] if "_sit" in k else [skis(RED)]
        front = [poles()] if k in ("skier_stand", "skier_tuck") else []
        save(draw(SKIER, pose, face, behind=behind, front=front), os.path.join(out, k + ".png"))
