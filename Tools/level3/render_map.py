"""
Draws the Level 3 map for the design document from layout.py, with the arcs of the key
moves taken from the same model check.py runs (levelkit/mapdraw.py). Output:
Docs/img/level3-map.png

    python3 Tools/level3/render_map.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import check  # noqa: E402
import layout  # noqa: E402
from levelkit import REPO  # noqa: E402
from levelkit.mapdraw import LevelMap, font  # noqa: E402

# The field at sunset, from the art palette
INK = (59, 42, 34)
SKY = (232, 214, 220)
SKY_LOW = (246, 206, 170)
HILLS = (196, 186, 210)
SOIL, SOIL_D = (168, 124, 92), (120, 84, 58)
HAY, HAY_D = (226, 190, 110), (178, 140, 64)
BARK, BARK_D = (150, 176, 118), (104, 132, 80)
CROWN = (186, 206, 160)
WATER = (90, 120, 150)
SUN = (255, 196, 110)
PLANT = (110, 150, 90)
HAZARD = (212, 54, 42)

SHORT = {"Hedge": "", "Ground_A": "Field", "Ground_B": "Field", "FallenCrate": "Crate", "StoneWall": "Wall",
         "DitchFloor": "", "SteppingStone": "Stone", "ValveBox": "Valve", "TowerDeck": "Water tower",
         "HayBale_1": "Hay", "HayBale_2": "Hay", "HayBale_3": "Hay", "HayStack": "Hay",
         "Branch_Low": "Branch", "Branch_High": "Branch", "Branch_Top": ""}

ARCS = [
    "Crate -> walk off to the ground",
    "Ground -> stone wall (+0.85)",
    "Stone wall -> walk off into the field",
    "Ground -> stump (+0.60)",
    "Stump -> low branch (+1.00, gap 0.40)",
    "Low branch -> high branch (+0.80, gap 1.20)",
    "High branch -> top branch (+0.80, gap 0.80), optional",
    "High branch -> drop off its end to the ground",
    "Running jump off the bank onto the stone, and on, without stopping",
    "Ground -> valve box (+0.90)",
    "Jet from its middle, holding right -> tower deck",
    "Tower deck -> walk off to the ground",
    "Ground -> bale 1 (+0.85)",
    "Bale 1 -> bale 2 (+0.85)",
    "Bale 2 -> bale 3 (+0.85)",
    "Bale 3 -> haystack, ledge grab (+1.10)",
    "Haystack -> shed roof (gap 1.60)",
    "Fallen between the hay and the shed -> wall-jump out, pressing on contact",
    "Shed roof -> walk off to the ground",
    "Ground -> the rise (+0.60)",
]


class FieldMap(LevelMap):
    ROWS = [(-5.0, 27.0), (27.0, 50.0), (50.0, 72.0)]
    Y_LO, Y_HI = -1.9, 7.2
    TITLE = "Level 3 - The Field  (1 unit \u2248 12 cm, soil = 0)"
    OUT = os.path.join(REPO, "Docs", "img", "level3-map.png")
    FILL = {"structure": SOIL, "prop": HAY, "hang": BARK}
    EDGE = {"structure": SOIL_D, "prop": HAY_D, "hang": BARK_D}
    SHORT, ARCS, HAZARD = SHORT, ARCS, HAZARD
    REVEAL_LABEL_DX = 0.0
    LEGEND = [
        ("box", SOIL, "soil, the hedge, the shed"), ("box", HAY, "crates, hay, stones, the valve box"),
        ("box", BARK, "branches and the water tower's deck"), ("box", WATER, "the ditch: -20 HP, back to marker"),
        ("box", HAZARD, "timed hazard + damage"), ("gem", (70, 150, 220), "gem"),
        ("dot", (200, 30, 50), "cherry (heal)"), ("seed", (118, 150, 82), "seed (side quest)"),
        ("line", (90, 60, 140), "simulated route arcs"), ("marker", (40, 90, 160), "hazard respawn marker"),
    ]

    def backdrop(self, draw, img, row):
        w = (row.x1 - row.x0) * self.PX
        h = (self.Y_HI - self.Y_LO) * self.PX
        left, top = self.MARGIN, row.top
        draw.rectangle([left, top, left + w, top + h], fill=SKY)
        draw.rectangle(row.rect(row.x0, row.x1, 0.0, 2.0), fill=SKY_LOW)
        draw.rectangle(row.rect(row.x0, row.x1, 0.0, 1.0), fill=HILLS)
        tree = layout.TREE
        if row.x0 <= tree["crown_x0"] and tree["crown_x1"] <= row.x1:
            draw.ellipse(row.rect(tree["crown_x0"], tree["crown_x1"], tree["crown_y0"], tree["crown_y1"]), fill=CROWN)
            draw.rectangle(row.rect(tree["trunk_x0"], tree["trunk_x1"], 0.0, tree["crown_y0"] + 0.6), fill=BARK_D)
            draw.text(row.px(tree["crown_x0"] + 0.4, tree["crown_y1"] - 0.3), "Apple tree", font=font(13), fill=INK)
        hive = layout.HIVE
        if row.visible(hive["x"], hive["x"]):
            draw.rectangle(row.rect(hive["x"] - 0.4, hive["x"] + 0.4, hive["y0"], hive["y1"]), fill=HAY_D)
            draw.text(row.px(hive["x"] + 0.5, hive["y1"]), "Hive", font=font(13), fill=INK)
        sun_x, sun_y = layout.SUN["seen"]
        if row.x0 <= sun_x - 0.9 and sun_x + 0.9 <= row.x1:
            draw.ellipse(row.rect(sun_x - 0.9, sun_x + 0.9, sun_y - 0.9, sun_y + 0.9), fill=SUN)
        plant = layout.MOTHER_PLANT
        if row.x0 <= plant["x0"] and plant["x1"] <= row.x1:
            r = row.rect(plant["x0"], plant["x1"], plant["y0"], plant["y1"])
            draw.ellipse([r[0], r[1], r[2], r[3] - 20], fill=PLANT)
            draw.text((r[0], r[1] - 18), "The Pepper's plant", font=font(13, True), fill=INK)
        ditch = next(hz for hz in layout.HAZARDS if hz["kind"] == "KillZone")
        if row.visible(ditch["x0"], ditch["x1"]):
            draw.rectangle(row.rect(ditch["x0"], ditch["x1"], ditch["y0"], ditch["y1"]), fill=WATER)

    def after_exit(self, draw, row):
        x, y = layout.EXIT_HOP_TO
        p = row.px(x, y)
        draw.line([p[0] - 10, p[1] - 10, p[0] + 10, p[1] + 10], fill=(40, 120, 70), width=3)
        draw.line([p[0] - 10, p[1] + 10, p[0] + 10, p[1] - 10], fill=(40, 120, 70), width=3)


def main():
    _, _, traces = check.main()
    FieldMap(layout, traces).write()


if __name__ == "__main__":
    main()
