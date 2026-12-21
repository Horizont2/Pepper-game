"""
Level 2 - The Street. A picture of the built scene with its art (levelkit/preview.py).

    python3 Tools/level2/render_art.py                      the whole street, in three rows
    python3 Tools/level2/render_art.py --crop 66,79,-1.5,6 out.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from levelkit import REPO, preview  # noqa: E402

SCENE = os.path.join(REPO, "Assets", "Scenes", "Lvl2.unity")
OUT = os.path.join(REPO, "Docs", "img", "level2-art.png")
BOUNDS = (-5.0, 79.0, -2.4, 9.0)

# Nothing in the street is switched by a quest: the way out is open from the start
OPENED = {}

if __name__ == "__main__":
    preview.main(SCENE, OUT, BOUNDS, OPENED)
