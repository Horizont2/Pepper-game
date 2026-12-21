"""
Level 1 - The Kitchen. A picture of the built scene with its art (levelkit/preview.py).

    python3 Tools/level1/render_art.py                      the whole kitchen, in three rows
    python3 Tools/level1/render_art.py --open out.png       the same with the window open
    python3 Tools/level1/render_art.py --crop 60,73,-0.5,6.6 out.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from levelkit import REPO, preview  # noqa: E402

SCENE = os.path.join(REPO, "Assets", "Scenes", "Lvl1.unity")
OUT = os.path.join(REPO, "Docs", "img", "level1-art.png")
BOUNDS = (-4.5, 73.5, -2.2, 6.8)

# Objects the window opening switches, and whether each is shown when it is open
OPENED = {"Shut": False, "Open": True, "Exit": True, "Up": False, "Down": True, "Sprout": True}

if __name__ == "__main__":
    preview.main(SCENE, OUT, BOUNDS, OPENED)
