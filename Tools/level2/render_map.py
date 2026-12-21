"""
Draws the Level 2 map for the design document from layout.py, with the arcs of the key
moves taken from the same model check.py runs (levelkit/mapdraw.py). Output:
Docs/img/level2-map.png

    python3 Tools/level2/render_map.py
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

# The street at dusk, from the art palette
INK = (59, 42, 34)
DUSK = (205, 200, 222)
BRICK = (214, 170, 140)
BRICK_LINE = (196, 150, 122)
SHOP = (226, 206, 170)
STONE, STONE_D = (168, 160, 152), (124, 116, 108)
CRATE, CRATE_D = (196, 150, 96), (146, 104, 60)
GREEN, GREEN_D = (128, 160, 120), (92, 122, 86)
SPRING, SPRING_D = (236, 200, 70), (180, 140, 30)
WATER = (90, 120, 150)
ASPHALT = (150, 146, 156)
WARM = (255, 214, 140)
HAZARD = (212, 54, 42)

SHORT = {"House_Wall": "", "WindowLedge": "Window ledge", "FlowerBox": "Flowers", "MeterBox": "Meter",
         "Pavement_A": "Pavement", "Pavement_B": "Pavement", "DrainFloor": "", "Crate_Low": "Crate",
         "Crate_High": "Crate", "PepperCrate": "Peppers", "StallRoof": "Stall roof", "CrateStack": "Crates",
         "Crate_Bed": "Crate"}

ARCS = [
    "Window ledge -> Flower box (down 0.90, gap 1.20)",
    "Flower box -> Meter box (down 1.35, gap 1.00)",
    "Meter box -> walk off to the pavement",
    "Walk off the curb into the gutter",
    "Gutter -> over the open drain (gap 1.40)",
    "Road -> far curb, ledge grab (+1.10)",
    "Pavement -> low crate (+0.85)",
    "Low crate -> high crate (+0.85)",
    "High crate -> stall (+0.85, gap 0.80)",
    "Bounce from the pan's middle, steer left at the top -> Stall roof (no bump)",
    "Walk off the stall's end to the pavement",
    "Shaft between the crates and the truck -> Truck, pressing on contact",
]


class StreetMap(LevelMap):
    ROWS = [(-5.0, 37.0), (37.0, 79.0)]
    Y_LO, Y_HI = -2.6, 9.2
    TITLE = "Level 2 - The Street  (1 unit \u2248 12 cm, pavement = 0, road = -1.1)"
    OUT = os.path.join(REPO, "Docs", "img", "level2-map.png")
    FILL = {"structure": STONE, "prop": CRATE, "hang": GREEN, "bouncy": SPRING}
    EDGE = {"structure": STONE_D, "prop": CRATE_D, "hang": GREEN_D, "bouncy": SPRING_D}
    SHORT, ARCS, HAZARD = SHORT, ARCS, HAZARD
    REVEAL_LABEL_DX = 1.0
    LEGEND = [
        ("box", STONE, "street: pavement, road, stall, truck"), ("box", CRATE, "boxes and crates"),
        ("box", GREEN, "ledges and the roof"), ("box", SPRING, "the scale (bounces)"),
        ("box", WATER, "the drain: -20 HP, back to marker"), ("box", HAZARD, "timed hazard + damage"),
        ("gem", (70, 150, 220), "gem"), ("dot", (200, 30, 50), "cherry (heal)"),
        ("line", (90, 60, 140), "simulated route arcs"), ("marker", (40, 90, 160), "hazard respawn marker"),
    ]

    def backdrop(self, draw, img, row):
        w = (row.x1 - row.x0) * self.PX
        h = (self.Y_HI - self.Y_LO) * self.PX
        left, top = self.MARGIN, row.top
        draw.rectangle([left, top, left + w, top + h], fill=DUSK)
        draw.rectangle(row.rect(row.x0, row.x1, self.Y_LO, layout.ROAD), fill=ASPHALT)
        # house fronts, the side street's gap, the shops
        for x0, x1, fill in ((-5.0, 28.0, BRICK), (44.0, 79.0, SHOP)):
            if row.visible(x0, x1):
                r = row.rect(x0, x1, 0.0, 9.2)
                draw.rectangle(r, fill=fill)
                if fill == BRICK:
                    for gy in range(0, 10):
                        y = row.px(0, gy)[1]
                        draw.line([r[0], y, r[2], y], fill=BRICK_LINE, width=1)
        win = layout.KITCHEN_WINDOW
        if row.visible(win["x0"], win["x1"]):
            draw.rectangle(row.rect(win["x0"], win["x1"], win["y0"], win["y1"]), fill=WARM, outline=(246, 238, 224),
                           width=6)
            draw.text(row.px(win["x0"] + 0.15, win["y1"] - 0.15), "The kitchen window", font=font(13), fill=INK)
        stop = layout.BUS_STOP
        if row.visible(stop["x"], stop["x"]):
            draw.line([*row.px(stop["x"], 0.0), *row.px(stop["x"], 8.2)], fill=(80, 90, 110), width=5)
            draw.text(row.px(stop["x"] + 0.2, 8.2), "Bus stop", font=font(13), fill=INK)
        drain = next(hz for hz in layout.HAZARDS if hz["kind"] == "KillZone")
        if row.visible(drain["x0"], drain["x1"]):
            draw.rectangle(row.rect(drain["x0"], drain["x1"], max(drain["y0"], self.Y_LO), drain["y1"]), fill=WATER)

    def after_exit(self, draw, row):
        x, y = layout.EXIT_HOP_TO
        p = row.px(x, y)
        draw.line([p[0] - 10, p[1] - 10, p[0] + 10, p[1] + 10], fill=(40, 120, 70), width=3)
        draw.line([p[0] - 10, p[1] + 10, p[0] + 10, p[1] - 10], fill=(40, 120, 70), width=3)


def main():
    _, _, traces = check.main()
    StreetMap(layout, traces).write()


if __name__ == "__main__":
    main()
