"""
Draws the Level 1 map for the design document from layout.py, with the arcs of the key
moves taken from the same model check.py runs (levelkit/mapdraw.py). Output:
Docs/img/level1-map.png

    python3 Tools/level1/render_map.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import check  # noqa: E402
import layout  # noqa: E402
from levelkit import REPO  # noqa: E402
from levelkit.mapdraw import LevelMap, font  # noqa: E402

# The kitchen palette from the style mock
INK = (59, 42, 34)
WALL = (236, 220, 192)
TILE_LINE = (222, 204, 172)
WOOD = (194, 132, 82)
WOOD_D = (150, 96, 58)
SAGE = (142, 168, 138)
SAGE_D = (104, 128, 102)
COPPER = (198, 104, 58)
SPONGE = (236, 200, 70)
WATER = (120, 170, 210)
HAZARD = (212, 54, 42)
STEAM = (250, 250, 250)
GEM = (70, 150, 220)
CHERRY = (200, 30, 50)
SEED = (118, 150, 82)
SKY = (150, 196, 230)
ROUTE = (90, 60, 140)

FILL = {"structure": WOOD, "prop": COPPER, "hang": SAGE, "bouncy": SPONGE}
EDGE = {"structure": WOOD_D, "prop": (150, 70, 36), "hang": SAGE_D, "bouncy": (180, 140, 30)}

# Short names for the map, where the full ones would run into each other
SHORT = {"Jar_Paprika": "Paprika", "Jar_Turmeric": "Turmeric", "Jar_Herbs": "Herbs",
         "SaltShaker": "Salt", "SugarBowl": "Sugar", "PlateStack": "Plates", "SoapDish": "Soap",
         "TeaTowel": "Towel", "OilBottle": "Oil", "WallClock": "Clock", "SpiceRack": "Spice rack",
         "WallShelf": "Wall shelf", "SteamPot": "Steam pot", "CuttingBoard": "Cutting board",
         "Fridge_Side": "Fridge", "Wall_Right": "Wall", "SinkFloor": ""}

ARCS = [
    "Paprika -> Turmeric, ledge grab (+1.10)",
    "Turmeric -> Herbs (down 0.90, gap 1.30)",
    "Herbs -> Sugar bowl (down 0.35, gap 1.20)",
    "Stove -> Pot (+0.90)",
    "Steam from the lid's middle, holding right -> Spice rack",
    "Walk off the counter onto the sponge, hold right -> Bowl",
    "Bowl -> Plate stack (down 0.40, gap 0.60)",
    "Plate stack -> Counter (down 0.50, gap 1.70)",
    "Wall-jump shaft -> Oil bottle (3.20), pressing on contact",
    "Wall shelf -> Wall clock, ledge grab (+1.10)",
    "Arena floor -> Sill, ledge grab (+1.10)",
    "Sill -> Latch (+0.85)",
]



class KitchenMap(LevelMap):
    ROWS = [(-4.0, 36.0), (36.0, 73.0)]
    Y_LO, Y_HI = -2.2, 6.8
    TITLE = "Level 1 - The Kitchen  (1 unit \u2248 12 cm, counter top = 0)"
    OUT = os.path.join(REPO, "Docs", "img", "level1-map.png")
    FILL, EDGE, SHORT, ARCS = FILL, EDGE, SHORT, ARCS
    REVEAL_LABEL_DX = 0.45      # clear of the CP3 flag's label
    LEGEND = [
        ("box", WOOD, "room: counters, stove, sill"), ("box", COPPER, "props on the counter"),
        ("box", SAGE, "hanging: shelves, towel, clock"), ("box", SPONGE, "sponge (bounces)"),
        ("box", WATER, "water: -20 HP, back to marker"), ("box", HAZARD, "timed hazard + damage"),
        ("gem", GEM, "gem"), ("dot", CHERRY, "cherry (heal)"), ("seed", SEED, "seed (side quest)"),
        ("line", ROUTE, "simulated route arcs"), ("marker", (40, 90, 160), "hazard respawn marker"),
    ]

    def backdrop(self, draw, img, row):
        w = (row.x1 - row.x0) * self.PX
        h = (self.Y_HI - self.Y_LO) * self.PX
        left, top = self.MARGIN, row.top
        draw.rectangle([left, top, left + w, top + h], fill=WALL)
        # backsplash tile lines, as in the mock
        for gx in range(int(row.x0), int(row.x1) + 1):
            x = row.px(gx, 0)[0]
            draw.line([x, top, x, row.px(0, 0)[1]], fill=TILE_LINE, width=1)
        for gy in range(0, int(self.Y_HI) + 1):
            y = row.px(0, gy)[1]
            draw.line([left, y, left + w, y], fill=TILE_LINE, width=1)

        win = layout.WINDOW
        if row.visible(win["x0"], win["x1"]):
            draw.rectangle(row.rect(win["x0"], win["x1"], win["y0"], win["y1"]), fill=SKY, outline=(246, 238, 224),
                           width=6)
            cx = (win["x0"] + win["x1"]) / 2
            draw.line([*row.px(cx, win["y0"]), *row.px(cx, win["y1"])], fill=(246, 238, 224), width=4)
            draw.text(row.px(win["x0"] + 0.15, win["y1"] - 0.15), "Window (opens on the latch)", font=font(13),
                      fill=INK)

        water = next(hz for hz in layout.HAZARDS if hz["name"] == "SinkWater")
        if row.visible(water["x0"], water["x1"]):
            draw.rectangle(row.rect(water["x0"], water["x1"], water["y0"], water["y1"]), fill=WATER)

    def after_exit(self, draw, row):
        fx, fy = layout.FLOWERPOT
        p = row.px(fx, fy)
        draw.polygon([(p[0] - 12, p[1] - 22), (p[0] + 12, p[1] - 22), (p[0] + 8, p[1]), (p[0] - 8, p[1])],
                     fill=(190, 100, 70))


def main():
    _, _, traces = check.main()
    KitchenMap(layout, traces).write()


if __name__ == "__main__":
    main()
