#!/usr/bin/env python3
"""Lift operator in a hi-vis jacket, built only with kit_basic.

    python3 characters/examples/lift_operator.py [out_folder]  -> operator_*.png cards"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit_basic import Character, draw, save, POSES, FACES, beanie, hi_vis  # noqa: E402

OPERATOR = Character(skin="#c98e62", top="#f2a72c", bottom="#3a3f5c", shoes="#2a2328", height=1.05,
                     hat=beanie("#2f6a5a", "#e8e4d8", pompom=False), extras=[hi_vis()])

CARDS = {
    "operator_stand": (POSES["stand"], FACES["neutral"]),
    "operator_point": (POSES["point"], FACES["determined"]),
    "operator_wave": (POSES["wave"], FACES["smile"]),
    "operator_shock": (POSES["shock"], FACES["shock"]),
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), "cards")
    for k, (pose, face) in CARDS.items():
        save(draw(OPERATOR, pose, face), os.path.join(out, k + ".png"))
