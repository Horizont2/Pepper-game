"""
Level 3 - The Field. A picture of the built scene with its art (levelkit/preview.py).

    python3 Tools/level3/render_art.py                      the whole field, in three rows
    python3 Tools/level3/render_art.py --crop 60,72,-1.8,5 out.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from levelkit import REPO, preview  # noqa: E402

SCENE = os.path.join(REPO, "Assets", "Scenes", "Lvl3.unity")
OUT = os.path.join(REPO, "Docs", "img", "level3-art.png")
BOUNDS = (-5.0, 72.0, -1.8, 7.2)

# Nothing in the field is switched by a quest: the way home is open from the start
OPENED = {}

if __name__ == "__main__":
    preview.main(SCENE, OUT, BOUNDS, OPENED)
