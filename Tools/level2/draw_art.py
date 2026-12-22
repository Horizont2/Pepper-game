"""
Level 2 - The Street. Draws the street's art into Assets/Art/Street.

    python3 Tools/level2/draw_art.py

The kitchen's look (levelkit/art.py: flat shapes, the ink outline, a lit top edge and a shaded
bottom one) at dusk: a lilac and peach sky, warm brick and lit windows, cool stone and asphalt,
lamplight. Sizes come from layout.py, so a prop is drawn at the size of the box it stands in.
build_scene.py reads the same list of pictures to put each sprite on its object.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import layout  # noqa: E402
from levelkit.art import INK, Pictures, leaf_outline, mix, smooth  # noqa: E402

PICTURES = Pictures("Assets/Art/Street", "pepper-street-art:")
ASSETS = PICTURES.assets
asset = PICTURES.asset

PROP_PPU = 256          # props: crisp, they sit in front
WALL_PPU = 128          # the street and the house fronts
BACK_PPU = 64           # far away and large
SKY_PPU = 64            # far away; the moon, the sun and the stars on it need the pixels

# --- Palette ------------------------------------------------------------------------------
SKY_TOP, SKY_MID, SKY_LOW = "#6E73A8", "#B99AB8", "#F3B88C"
MOON, MOON_SHADE = "#FFF4D6", "#F1E2BE"
CITY, CITY_DARK = "#9A90B4", "#80789E"
BRICK, BRICK_DARK, BRICK_LIGHT, MORTAR = "#C98B6B", "#B3765A", "#DBA283", "#E3C7AE"
STONE, STONE_DARK, STONE_LIGHT = "#B8B0A6", "#958C83", "#D6CFC5"
ASPHALT, ASPHALT_DARK, ASPHALT_LIGHT = "#6F6B78", "#5A5664", "#8A8694"
CREAM, CREAM_DARK = "#EAD9BC", "#D2BD9A"
WARM, WARM_DEEP = "#FFD58A", "#F2A65A"
WOOD, WOOD_DARK, WOOD_LIGHT = "#C99A5E", "#9C6F3C", "#E0B67A"
AWNING_RED, AWNING_CREAM = "#C9473A", "#F3E6CF"
LEAF, LEAF_DARK = "#7D9A6A", "#5F7C50"
IRON, IRON_LIGHT = "#4E5560", "#6E7682"
TRUCK, TRUCK_DARK, TRUCK_LIGHT = "#7FA7A0", "#628B84", "#A3C4BE"
DENIM, DENIM_DARK = "#5873A0", "#435B84"
PAPRIKA, PEPPER_YELLOW, PEPPER_GREEN = "#D4362A", "#E8AE2E", "#769652"
WATER = "#5E7E9C"


def solid_size(name):
    s = layout.solid(name)
    return s[2] - s[1], s[4] - s[3]


def hazard(name):
    return next(h for h in layout.HAZARDS if h["name"] == name)


# --- Tinted and shared --------------------------------------------------------------------
@asset("plain", "Street", 0.25, 0.25, 64, grain=False)   # stretched far: no grain
def plain(c):
    """Flat white, tinted in the scene: the dark inside of the drain."""
    c.rect(0, 0, c.w, c.h, fill="#FFFFFF", line=None)


@asset("leaf", "Street", 0.4, 0.4, WALL_PPU)
def leaf(c):
    """White, so each leaf takes the tint it is given. Shown at its natural size and scaled."""
    c.poly(leaf_outline((0.04, 0.19), (0.37, 0.22), 0.25), fill="#FFFFFF", line=INK, width=0.014)
    c.line(smooth([(0.06, 0.19), (0.2, 0.215), (0.32, 0.215)]), colour=mix("#FFFFFF", INK, 0.35), width=0.012)


# --- The sky and the town behind ------------------------------------------------------------
SKY = layout.SKY


@asset("sky", "Sky", 16.0, SKY["y1"] - SKY["y0"], SKY_PPU, mode="tile")
def sky(c):
    """The dusk where the houses stop: peach at the rooftops, lilac, then evening blue with a
    first few stars. A far layer, tiled along the street; the moon is a far layer of its own."""
    base = -SKY["y0"]               # the picture's y of the street's y = 0
    c.gradient(0, base + 4.5, c.w, c.h, SKY_TOP, SKY_MID)
    c.gradient(0, 0, c.w, base + 4.6, SKY_MID, SKY_LOW)
    rng = random.Random(4)
    for _ in range(12):
        x, y = rng.uniform(0.3, c.w - 0.3), rng.uniform(base + 6.2, c.h - 0.3)
        r = rng.uniform(0.035, 0.065)
        c.ellipse(x - r, y - r, x + r, y + r, fill=(255, 250, 230, rng.randint(150, 220)), line=None)


MOON_LOOK = layout.MOON


@asset("moon", "Sky", 2 * MOON_LOOK["glow"], 2 * MOON_LOOK["glow"], 2 * SKY_PPU)
def moon(c):
    """The moon, up over the truck, in a faint halo."""
    cx, cy = c.w / 2, c.h / 2
    c.glow(cx, cy, MOON_LOOK["glow"], MOON, 90)
    r = MOON_LOOK["radius"]
    c.ellipse(cx - r, cy - r, cx + r, cy + r, fill=MOON, line=None)
    for dx, dy, k in ((-0.12, 0.1, 0.21), (0.15, -0.08, 0.14), (0.05, 0.2, 0.12)):
        c.ellipse(cx + dx - r * k, cy + dy - r * k, cx + dx + r * k, cy + dy + r * k, fill=MOON_SHADE, line=None)


@asset("far_city", "Sky", layout.FAR_TOWN["x1"] - layout.FAR_TOWN["x0"], 5.0, BACK_PPU, mode="tile")
def far_city(c):
    """Rooftops and chimneys far off, a few windows lit. Clear above, so the sky shows."""
    rng = random.Random(9)
    x = 0.0
    while x < c.w:
        w = rng.uniform(1.4, 2.8)
        h = rng.uniform(1.6, 3.6)
        roof = rng.choice(("flat", "gable", "gable"))
        fill = rng.choice((CITY, CITY_DARK, mix(CITY, CITY_DARK, 0.5)))
        x1 = min(c.w, x + w)
        c.rect(x, 0, x1, h, fill=fill, line=None)
        if roof == "gable":
            c.poly([(x - 0.05, h), ((x + x1) / 2, h + 0.7), (x1 + 0.05, h)], fill=mix(fill, INK, 0.15), line=None)
        if rng.random() < 0.6:
            cx = x + rng.uniform(0.2, w - 0.4)
            c.rect(cx, h, cx + 0.22, h + 0.55 + (0.5 if roof == "gable" else 0), fill=mix(fill, INK, 0.2), line=None)
        for wy in (0.5, 1.2, 1.9, 2.6):
            for wx in (x + 0.3, x + 0.9, x + 1.5, x + 2.1):
                if wx + 0.25 < x1 - 0.1 and wy + 0.35 < h - 0.2 and rng.random() < 0.3:
                    c.rect(wx, wy, wx + 0.22, wy + 0.3, fill=WARM, line=None)
        x = x1


@asset("side_street", "Sky", 16.0, 10.1, BACK_PPU)
def side_street(c):
    """Looking down the side street: the house sides close in, the road runs off, and at the
    end of it, past the last houses, the field in the last of the sun - where the Pepper is going."""
    w, h = c.w, c.h
    vx, vy = w / 2, 3.6            # vanishing point, above the road's level (y = 0 is the road)
    # the field at the end of the street
    c.poly([(vx - 2.2, vy - 0.05), (vx - 1.0, vy + 0.35), (vx, vy + 0.2), (vx + 1.3, vy + 0.4),
            (vx + 2.2, vy - 0.05)], fill="#9DB27A", line=None)
    c.rect(vx - 2.2, vy - 0.4, vx + 2.2, vy, fill="#88A26A", line=None)
    c.rect(vx + 0.55, vy + 0.25, vx + 0.95, vy + 0.55, fill="#C98B6B", line=None)          # a farmhouse
    c.poly([(vx + 0.5, vy + 0.55), (vx + 0.75, vy + 0.75), (vx + 1.0, vy + 0.55)], fill="#9C5A43", line=None)
    c.ellipse(vx - 1.0, vy + 0.25, vx - 0.6, vy + 0.75, fill="#6D8C63", line=None)            # a tree
    # the road running away, between the kerbs
    c.poly([(0.6, 0), (w - 0.6, 0), (vx + 0.35, vy - 0.4), (vx - 0.35, vy - 0.4)], fill=ASPHALT_LIGHT, line=None)
    c.poly([(vx - 0.05, vy - 0.4), (vx + 0.05, vy - 0.4), (vx + 0.25, 0), (vx - 0.25, 0)],
           fill=(240, 232, 210, 120), line=None)
    for side in (-1, 1):
        near, far = (0.0 if side < 0 else w), vx + side * 0.6
        # the house side, darkening as it recedes, then the pavement strip along its foot: the
        # house reaches down under the strip, so nothing behind shows between them
        top_near, top_far = h, vy + 1.4
        c.poly([(near, -0.1), (far, vy - 0.45), (far, top_far), (near, top_near)],
               fill=mix(BRICK, CITY_DARK, 0.45), line=None)
        c.poly([(near, 0), (near + side * -0.6, 0), (far - side * 0.25, vy - 0.4), (far, vy - 0.4)],
               fill=STONE_LIGHT, line=None)
        # windows in rows, smaller toward the end of the street
        for i in range(6):
            t0, t1 = i / 6.5, (i + 0.55) / 6.5
            xa, xb = near + (far - near) * t0, near + (far - near) * t1
            for level in (0.38, 0.62):
                ya0 = 0.35 + (vy - 0.3 - 0.35) * t0 + (top_near - 0.35) * (1 - t0) * level * 0.8
                yb0 = 0.35 + (vy - 0.3 - 0.35) * t1 + (top_near - 0.35) * (1 - t1) * level * 0.8
                hh = (1 - t0) * 1.2 + 0.15
                lit = (i + int(level * 10)) % 3 != 0
                c.poly([(xa, ya0), (xb, yb0), (xb, yb0 + hh * (1 - t1) / (1 - t0 + 1e-6)), (xa, ya0 + hh)],
                       fill=WARM if lit else mix(CITY_DARK, INK, 0.2), line=None)
        # a street lamp on each side, halfway down
        lx = near + (far - near) * 0.45
        c.line([(lx, 0.35 + (vy - 0.65) * 0.45), (lx, 3.4 + (vy - 3.4) * 0.45 + 1.2)], colour=IRON, width=0.06)
        c.ellipse(lx - 0.14, 4.3, lx + 0.14, 4.58, fill=WARM, line=None)
    c.soften(0.01)


# --- The house fronts -------------------------------------------------------------------------
@asset("bricks", "Houses", 2.0, 1.0, WALL_PPU, mode="tile")
def bricks(c):
    """Bricks a quarter of a unit long, every other course offset by half a brick."""
    rng = random.Random(21)
    c.rect(0, 0, c.w, c.h, fill=MORTAR, line=None)
    bw, bh, gap = 0.5, 0.2, 0.025
    for row in range(5):
        y0 = row * bh
        off = bw / 2 if row % 2 else 0
        for col in range(-1, 5):
            x0 = col * bw + off
            fill = rng.choice((BRICK, BRICK, BRICK_DARK, BRICK_LIGHT, mix(BRICK, BRICK_DARK, 0.5)))
            for shift in (0, c.w, -c.w):
                a, b = x0 + gap / 2 + shift, x0 + bw - gap / 2 + shift
                if b < 0 or a > c.w:
                    continue
                c.rect(a, y0 + gap / 2, b, y0 + bh - gap / 2, fill=fill, line=None, r=0.015)
                c.line([(a + 0.03, y0 + bh - gap / 2 - 0.03), (b - 0.05, y0 + bh - gap / 2 - 0.03)],
                       colour=mix(fill, "#FFFFFF", 0.25), width=0.012)


@asset("brick_pillar", "Houses", 1.0, 1.0, WALL_PPU, mode="tile")
def brick_pillar(c):
    """The neighbour's corner at the street's left end: bricks with a stone edge."""
    c.rect(0, 0, c.w, c.h, fill=MORTAR, line=None)
    for row in range(5):
        y0 = row * 0.2
        off = 0.25 if row % 2 else 0
        for x0 in (off - 0.5, off, off + 0.5):
            a, b = max(0.0, x0 + 0.012), min(c.w - 0.18, x0 + 0.488)
            if b > a:
                c.rect(a, y0 + 0.012, b, y0 + 0.188, fill=BRICK_DARK if row % 3 else BRICK, line=None, r=0.015)
    c.rect(c.w - 0.18, 0, c.w, c.h, fill=STONE_LIGHT, line=None)
    c.line([(c.w - 0.18, 0), (c.w - 0.18, c.h)], colour=mix(STONE, INK, 0.3), width=0.014)


KW = layout.KITCHEN_WINDOW


@asset("kitchen_window_out", "Houses", KW["x1"] - KW["x0"] + 0.4, KW["y1"] - KW["y0"] + 0.2, WALL_PPU)
def kitchen_window_out(c):
    """The kitchen's window from outside, both sashes swung open: the warm room the Pepper left,
    its cabinets and the copper rail against the light."""
    w, h = c.w, c.h
    c.rect(0, 0, w, h, fill=CREAM, line=INK, width=0.02, r=0.05)
    c.cut(0.22, 0.12, w - 0.22, h - 0.22)
    c.gradient(0.22, 0.12, w - 0.22, h - 0.22, "#F7D79A", "#FFE9B8")
    c.rect(0.22, h - 1.4, w - 0.22, h - 0.22, fill=mix("#8EA88A", "#F7D79A", 0.35), line=None)     # cabinets
    for x in (0.9, 1.9, 2.9):
        c.rect(x, h - 1.3, x + 0.8, h - 0.3, fill=None, line=mix("#8EA88A", INK, 0.3), width=0.014, r=0.03)
    c.rect(0.5, h - 1.75, w - 0.5, h - 1.68, fill="#C6683A", line=None)                               # the rail
    for x in (0.9, 1.5, 3.4):
        c.line([(x, h - 1.72), (x, h - 2.3)], colour=mix("#C6683A", INK, 0.3), width=0.03)
    c.rect(0.22, 0.12, w - 0.22, 0.7, fill=mix("#C28452", "#F7D79A", 0.3), line=None)                 # the counter
    # the sashes, swung out toward the street: seen edge-on, narrow
    for x0, x1 in ((0.0, 0.42), (w - 0.42, w)):
        c.poly([(x0, 0.1), (x1, 0.25), (x1, h - 0.05), (x0, h - 0.25)], fill=CREAM_DARK, line=INK, width=0.016)
        c.poly([(x0 + 0.08, 0.3), (x1 - 0.08, 0.4), (x1 - 0.08, h - 0.25), (x0 + 0.08, h - 0.4)],
               fill=(190, 210, 230, 170), line=None)
    c.rect(0, h - 0.22, w, h, fill=CREAM, line=INK, width=0.016)
    c.rect(-0.01, 0, w + 0.01, 0.12, fill=STONE_LIGHT, line=INK, width=0.014)


@asset("house_window", "Houses", 2.6, 3.2, WALL_PPU)
def house_window(c):
    """A ground-floor window, lit, the curtains half drawn."""
    w, h = c.w, c.h
    c.rect(0, 0, w, h, fill=CREAM, line=INK, width=0.02, r=0.04)
    c.rect(0.18, 0.25, w - 0.18, h - 0.18, fill=WARM, line=INK, width=0.014)
    c.gradient(0.18, 0.25, w - 0.18, h - 0.18, "#FFE3A6", WARM_DEEP)
    for x0, x1 in ((0.18, 0.75), (w - 0.75, w - 0.18)):
        c.rect(x0, 0.25, x1, h - 0.18, fill="#B5574A", line=INK, width=0.012)
        for k in range(3):
            xx = x0 + (x1 - x0) * (k + 0.5) / 3
            c.line([(xx, 0.3), (xx, h - 0.25)], colour=mix("#B5574A", INK, 0.3), width=0.012)
    c.rect(w / 2 - 0.04, 0.25, w / 2 + 0.04, h - 0.18, fill=CREAM, line=None)
    c.rect(0.18, h * 0.55, w - 0.18, h * 0.55 + 0.07, fill=CREAM, line=None)
    c.rect(-0.05, 0, w + 0.05, 0.2, fill=STONE_LIGHT, line=INK, width=0.014)


@asset("front_door", "Houses", 3.0, 5.6, WALL_PPU)
def front_door(c):
    """A front door with a fanlight and a brass knocker."""
    w, h = c.w, c.h
    c.rect(0, 0, w, h - 0.9, fill=CREAM, line=INK, width=0.02)
    c.ellipse(0, h - 1.8, w, h, fill=CREAM, line=INK, width=0.02)
    c.cut(0.3, 0.0, w - 0.3, h - 1.2)
    c.ellipse(0.35, h - 1.55, w - 0.35, h - 0.35, fill=WARM, line=INK, width=0.014)
    c.rect(0.3, h - 1.0, w - 0.3, h - 0.9, fill=CREAM, line=None)
    for k in range(1, 5):
        a = math.pi * k / 5
        c.line([(w / 2, h - 0.95), (w / 2 + math.cos(a) * 1.05, h - 0.95 + math.sin(a) * 0.55)], colour=CREAM,
               width=0.03)
    c.rect(0.3, 0.0, w - 0.3, h - 1.2, fill="#3F6E63", line=INK, width=0.016)
    for y0 in (0.35, 2.3):
        for x0 in (0.5, w / 2 + 0.1):
            c.rect(x0, y0, x0 + w / 2 - 0.6, y0 + 1.6, fill=None, line=mix("#3F6E63", INK, 0.4), width=0.014, r=0.03)
    c.ellipse(w / 2 - 0.12, 2.0, w / 2 + 0.12, 2.24, fill="#D9A441", line=INK, width=0.01)
    c.ellipse(w - 0.65, 1.9, w - 0.52, 2.03, fill="#D9A441", line=INK, width=0.01)


@asset("drainpipe", "Houses", 0.3, 1.0, WALL_PPU, mode="tile")
def drainpipe(c):
    c.rect(0.06, 0, c.w - 0.06, c.h, fill=IRON, line=INK, width=0.012)
    c.line([(0.1, 0), (0.1, c.h)], colour=IRON_LIGHT, width=0.02)
    c.rect(0.02, 0.42, c.w - 0.02, 0.52, fill=mix(IRON, INK, 0.2), line=INK, width=0.01)


@asset("corner_stones", "Houses", 0.5, 1.0, WALL_PPU, mode="tile")
def corner_stones(c):
    """Stone quoins up the corner where the side street starts."""
    c.rect(0, 0, c.w, c.h, fill=STONE_LIGHT, line=None)
    for y0, wide in ((0.0, True), (0.5, False)):
        c.rect(0.0, y0 + 0.02, c.w if wide else c.w * 0.65, y0 + 0.48, fill=STONE, line=mix(STONE, INK, 0.35),
               width=0.012, r=0.02)


@asset("shop_wall", "Houses", 2.0, 2.0, WALL_PPU, mode="tile")
def shop_wall(c):
    """Painted plaster over the shops."""
    rng = random.Random(5)
    c.rect(0, 0, c.w, c.h, fill=CREAM, line=None)
    for _ in range(10):
        x, y = rng.uniform(0.1, c.w - 0.3), rng.uniform(0.1, c.h - 0.2)
        c.ellipse(x, y, x + rng.uniform(0.15, 0.4), y + rng.uniform(0.06, 0.14), fill=mix(CREAM, CREAM_DARK, 0.5),
                  line=None)


@asset("shop_cornice", "Houses", 2.0, 0.3, WALL_PPU, mode="tile")
def shop_cornice(c):
    c.rect(0, 0, c.w, c.h, fill=CREAM_DARK, line=None)
    c.rect(0, c.h - 0.08, c.w, c.h, fill=CREAM, line=None)
    c.rect(0, 0, c.w, 0.04, fill=mix(CREAM_DARK, INK, 0.3), line=None)
    for x in (0.25, 0.75, 1.25, 1.75):
        c.rect(x - 0.06, 0.05, x + 0.06, 0.2, fill=CREAM, line=mix(CREAM_DARK, INK, 0.3), width=0.008)


@asset("shop_window", "Houses", 4.4, 3.2, WALL_PPU)
def shop_window(c):
    """A greengrocer's window: crates of produce on display, lit from inside."""
    w, h = c.w, c.h
    c.rect(0, 0, w, h, fill="#3F6E63", line=INK, width=0.02, r=0.03)
    c.gradient(0.18, 0.45, w - 0.18, h - 0.18, "#FFE3A6", WARM_DEEP)
    rng = random.Random(14)
    for k, colour in enumerate((PAPRIKA, PEPPER_GREEN, PEPPER_YELLOW, "#E07B39")):
        x0 = 0.35 + k * 0.98
        c.rect(x0, 0.5, x0 + 0.85, 1.05, fill=WOOD, line=INK, width=0.012)
        for _ in range(5):
            x = rng.uniform(x0 + 0.1, x0 + 0.75)
            c.ellipse(x - 0.11, 1.0, x + 0.11, 1.24, fill=colour, line=INK, width=0.008)
    c.rect(0.18, 0.18, w - 0.18, 0.45, fill="#3F6E63", line=None)
    c.line([(0.4, h - 0.4), (1.2, h - 1.4)], colour=(255, 255, 255, 120), width=0.05)
    c.line([(0.7, h - 0.4), (1.3, h - 1.1)], colour=(255, 255, 255, 90), width=0.03)


@asset("shop_awning", "Houses", 5.0, 1.2, WALL_PPU)
def shop_awning(c):
    """A striped awning over a shop window, scalloped along its edge."""
    w, h = c.w, c.h
    stripes = 10
    for i in range(stripes):
        x0, x1 = w * i / stripes, w * (i + 1) / stripes
        fill = AWNING_RED if i % 2 == 0 else AWNING_CREAM
        c.poly([(x0, h), (x1, h), (x1 + 0.02, 0.35), (x0 - 0.02, 0.35)], fill=fill, line=None)
        c.ellipse(x0, 0.12, x1, 0.55, fill=fill, line=None)
    c.rect(0, h - 0.1, w, h, fill=mix(AWNING_RED, INK, 0.3), line=None)
    c.line([(0, h), (w, h)], width=0.016)


@asset("street_lamp", "Houses", 1.0, 8.6, WALL_PPU)
def street_lamp(c):
    """A cast-iron lamp post with a lantern, lit."""
    w, h = c.w, c.h
    c.rect(w / 2 - 0.08, 0, w / 2 + 0.08, h - 1.0, fill=IRON, line=INK, width=0.014)
    c.rect(w / 2 - 0.18, 0, w / 2 + 0.18, 0.5, fill=IRON, line=INK, width=0.014, r=0.04)
    c.line([(w / 2 - 0.04, 0.6), (w / 2 - 0.04, h - 1.1)], colour=IRON_LIGHT, width=0.016)
    c.ellipse(w / 2 - 0.45, h - 1.05, w / 2 + 0.45, h - 0.15, fill=(255, 213, 138, 90), line=None)
    c.poly([(w / 2 - 0.25, h - 0.95), (w / 2 + 0.25, h - 0.95), (w / 2 + 0.32, h - 0.35), (w / 2 - 0.32, h - 0.35)],
           fill=WARM, line=INK, width=0.014)
    c.poly([(w / 2 - 0.38, h - 0.35), (w / 2 + 0.38, h - 0.35), (w / 2, h - 0.05)], fill=IRON, line=INK, width=0.014)
    c.rect(w / 2 - 0.2, h - 1.05, w / 2 + 0.2, h - 0.95, fill=IRON, line=INK, width=0.01)


@asset("bus_stop", "Houses", 1.6, 8.4, WALL_PPU)
def bus_stop(c):
    """The bus stop's post: a round sign with a bus on it, a timetable halfway up."""
    w, h = c.w, c.h
    c.rect(w / 2 - 0.07, 0, w / 2 + 0.07, h - 0.6, fill=IRON_LIGHT, line=INK, width=0.014)
    c.ellipse(0.05, h - 1.55, w - 0.05, h - 0.05, fill="#C9473A", line=INK, width=0.02)
    c.ellipse(0.25, h - 1.35, w - 0.25, h - 0.25, fill="#F4EEE2", line=None)
    c.rect(0.45, h - 1.05, w - 0.45, h - 0.6, fill="#3F6E63", line=INK, width=0.012, r=0.05)
    c.rect(0.55, h - 0.95, w - 0.55, h - 0.8, fill="#BFE0EA", line=None)
    for x in (0.6, w - 0.6):
        c.ellipse(x - 0.07, h - 1.13, x + 0.07, h - 0.99, fill=INK, line=None)
    c.rect(w / 2 - 0.4, 3.0, w / 2 + 0.4, 4.4, fill="#F4EEE2", line=INK, width=0.014, r=0.03)
    for k in range(6):
        c.line([(w / 2 - 0.28, 4.2 - k * 0.2), (w / 2 + 0.28 - (k % 3) * 0.1, 4.2 - k * 0.2)], colour=IRON_LIGHT,
               width=0.016)


@asset("bench", "Houses", 6.8, 2.6, WALL_PPU)
def bench(c):
    """The bus stop's bench, behind the pavement: slats on cast-iron ends."""
    w, h = c.w, c.h
    for x in (0.5, w - 0.9):
        c.poly([(x, 0), (x + 0.4, 0), (x + 0.35, 1.2), (x + 0.5, 2.5), (x + 0.3, 2.5), (x + 0.12, 1.25)],
               fill=IRON, line=INK, width=0.014)
    for y in (1.05, 1.25):
        c.rect(0.2, y, w - 0.2, y + 0.16, fill=WOOD, line=INK, width=0.012, r=0.03)
    for y in (1.7, 1.95, 2.2):
        c.rect(0.3, y, w - 0.3, y + 0.17, fill=WOOD, line=INK, width=0.012, r=0.03)
        c.line([(0.4, y + 0.12), (w - 0.4, y + 0.12)], colour=WOOD_LIGHT, width=0.012)


# --- The street itself ------------------------------------------------------------------------
@asset("pavement", "Street", 2.0, 1.1, WALL_PPU, mode="tile")
def pavement(c):
    """The kerb seen from the road: a long kerbstone over the slab's edge."""
    c.rect(0, 0, c.w, c.h, fill=STONE, line=None)
    c.rect(0, c.h - 0.4, c.w, c.h, fill=STONE_LIGHT, line=None)
    c.line([(0, c.h - 0.4), (c.w, c.h - 0.4)], colour=mix(STONE, INK, 0.35), width=0.014)
    for x in (0.0, 1.0, 2.0):
        c.line([(x, c.h - 0.4), (x, c.h)], colour=mix(STONE, INK, 0.3), width=0.014)
    rng = random.Random(8)
    for _ in range(18):
        x, y = rng.uniform(0.05, c.w - 0.05), rng.uniform(0.05, c.h - 0.5)
        c.ellipse(x, y, x + 0.04, y + 0.03, fill=STONE_DARK, line=None)
    c.rect(0, 0, c.w, 0.06, fill=STONE_DARK, line=None)


@asset("pavement_top", "Street", 2.0, 0.12, PROP_PPU, mode="tile")
def pavement_top(c):
    c.rect(0, 0, c.w, c.h, fill=STONE_LIGHT, line=None)
    c.rect(0, c.h - 0.03, c.w, c.h, fill="#E8E2D9", line=None)
    c.rect(0, 0, c.w, 0.02, fill=INK, line=None)


@asset("asphalt", "Street", 2.0, 1.3, WALL_PPU, mode="tile")
def asphalt(c):
    """The road, and the gutter along the kerb."""
    rng = random.Random(12)
    c.rect(0, 0, c.w, c.h, fill=ASPHALT, line=None)
    c.rect(0, c.h - 0.08, c.w, c.h, fill=ASPHALT_LIGHT, line=None)
    for _ in range(60):
        x, y = rng.uniform(0, c.w - 0.04), rng.uniform(0, c.h - 0.1)
        c.ellipse(x, y, x + 0.035, y + 0.03, fill=rng.choice((ASPHALT_DARK, ASPHALT_LIGHT)), line=None)
    c.rect(0, c.h - 0.012, c.w, c.h, fill=INK, line=None)


@asset("window_ledge", "Street", *solid_size("WindowLedge"), PROP_PPU)
def window_ledge(c):
    """The stone sill outside the kitchen window."""
    c.rect(0.01, 0.01, c.w - 0.01, c.h - 0.01, fill=STONE_LIGHT, line=INK, width=0.016, r=0.03)
    c.rect(0.03, c.h - 0.08, c.w - 0.03, c.h - 0.03, fill="#EEE8DF", line=None)
    c.rect(0.03, 0.03, c.w - 0.03, 0.1, fill=STONE, line=None)


@asset("flower_box", "Street", *solid_size("FlowerBox"), PROP_PPU)
def flower_box(c):
    w, h = c.w, c.h
    c.rect(0.02, 0.02, w - 0.02, h - 0.06, fill="#5F7C50", line=INK, width=0.016, r=0.04)
    c.rect(0.0, h - 0.1, w, h - 0.0, fill=LEAF, line=INK, width=0.014, r=0.03)
    for x in (0.45, w - 0.45):
        c.rect(x - 0.08, 0.1, x + 0.08, h - 0.15, fill=mix("#5F7C50", "#FFFFFF", 0.15), line=None)


@asset("flowers", "Street", 2.6, 0.7, PROP_PPU)
def flowers(c):
    """What grows in the box, standing up from its top: geraniums and pansies."""
    rng = random.Random(3)
    for _ in range(9):
        x = rng.uniform(0.15, c.w - 0.15)
        c.ellipse(x - 0.16, 0.0, x + 0.16, 0.3, fill=LEAF, line=INK, width=0.01)
    for _ in range(11):
        x, y = rng.uniform(0.15, c.w - 0.15), rng.uniform(0.25, 0.52)
        col = rng.choice((PAPRIKA, "#E06A8E", "#9A6CC0", PEPPER_YELLOW))
        c.line([(x, 0.15), (x, y)], colour=LEAF_DARK, width=0.016)
        for k in range(5):
            a = k * 2 * math.pi / 5
            c.ellipse(x + math.cos(a) * 0.06 - 0.05, y + math.sin(a) * 0.06 - 0.05,
                      x + math.cos(a) * 0.06 + 0.05, y + math.sin(a) * 0.06 + 0.05, fill=col, line=None)
        c.ellipse(x - 0.025, y - 0.025, x + 0.025, y + 0.025, fill="#FFF1B0", line=None)


@asset("meter_box", "Street", *solid_size("MeterBox"), PROP_PPU)
def meter_box(c):
    w, h = c.w, c.h
    c.rect(0.02, 0.02, w - 0.02, h - 0.02, fill="#C7C2B6", line=INK, width=0.016, r=0.05)
    c.rect(0.02, h - 0.1, w - 0.02, h - 0.02, fill="#DCD7CB", line=None, r=0.03)
    c.rect(0.35, 0.22, w - 0.35, h - 0.22, fill="#3B4450", line=INK, width=0.012, r=0.03)
    c.rect(0.45, 0.32, 0.75, 0.42, fill="#E8F0C8", line=None)
    c.ellipse(w - 0.2, h / 2 - 0.05, w - 0.1, h / 2 + 0.05, fill=IRON, line=None)


def crates(c, x0, y0, x1, y1, rows, open_top=False):
    """Slatted wooden crates stacked rows high, each with its two dark gaps and corner posts."""
    hh = (y1 - y0) / rows
    for r in range(rows):
        b, t = y0 + r * hh, y0 + (r + 1) * hh
        c.rect(x0, b + 0.01, x1, t - 0.01, fill=WOOD, line=INK, width=0.016, r=0.02)
        for k in range(1, 3):
            gy = b + (t - b) * k / 3
            c.rect(x0 + 0.08, gy - 0.025, x1 - 0.08, gy + 0.025, fill=WOOD_DARK, line=None)
        for x in (x0 + 0.02, x1 - 0.1):
            c.rect(x, b + 0.03, x + 0.08, t - 0.03, fill=mix(WOOD, WOOD_DARK, 0.5), line=None)
        c.line([(x0 + 0.12, t - 0.06), (x1 - 0.14, t - 0.06)], colour=WOOD_LIGHT, width=0.014)
        c.ellipse((x0 + x1) / 2 - 0.12, b + (t - b) * 0.42, (x0 + x1) / 2 + 0.12, b + (t - b) * 0.58,
                  fill=mix(WOOD_DARK, INK, 0.2), line=None)
    if open_top:
        c.rect(x0 + 0.08, y1 - 0.08, x1 - 0.08, y1 - 0.02, fill=mix(WOOD_DARK, INK, 0.45), line=None)


@asset("crate_low", "Props", *solid_size("Crate_Low"), PROP_PPU)
def crate_low(c):
    crates(c, 0.01, 0.0, c.w - 0.01, c.h, 1)


@asset("crate_high", "Props", *solid_size("Crate_High"), PROP_PPU)
def crate_high(c):
    crates(c, 0.01, 0.0, c.w - 0.01, c.h, 2)


@asset("crate_stack", "Props", *solid_size("CrateStack"), PROP_PPU)
def crate_stack(c):
    crates(c, 0.01, 0.0, c.w - 0.01, c.h, 5)


@asset("crate_bed", "Props", *solid_size("Crate_Bed"), PROP_PPU)
def crate_bed(c):
    """The empty crate on the truck the Pepper climbs into. Drawn in front of the Pepper."""
    crates(c, 0.01, 0.0, c.w - 0.01, c.h, 1, open_top=True)


@asset("pepper_crate", "Props", *solid_size("PepperCrate"), PROP_PPU)
def pepper_crate(c):
    """A crate heaped with peppers - red, yellow and green. The Pepper's own kind."""
    w, h = c.w, c.h
    rng = random.Random(6)
    for _ in range(9):
        x = rng.uniform(0.15, w - 0.15)
        col = rng.choice((PAPRIKA, PAPRIKA, PEPPER_YELLOW, PEPPER_GREEN))
        c.ellipse(x - 0.14, h - 0.3, x + 0.14, h - 0.02, fill=col, line=INK, width=0.01)
        c.line([(x, h - 0.04), (x + 0.03, h + 0.02)], colour=LEAF_DARK, width=0.02)
    crates(c, 0.01, 0.0, w - 0.01, h - 0.2, 1)


@asset("stall", "Props", *solid_size("Stall"), WALL_PPU)
def stall(c):
    """The market stall's table, its striped cloth hanging to the pavement."""
    w, h = c.w, c.h
    c.rect(0.0, h - 0.2, w, h, fill=WOOD, line=INK, width=0.016, r=0.03)
    c.line([(0.1, h - 0.06), (w - 0.1, h - 0.06)], colour=WOOD_LIGHT, width=0.016)
    stripes = 12
    for i in range(stripes):
        x0, x1 = 0.08 + (w - 0.16) * i / stripes, 0.08 + (w - 0.16) * (i + 1) / stripes
        c.rect(x0, 0.0, x1, h - 0.2, fill=LEAF if i % 2 == 0 else AWNING_CREAM, line=None)
    c.rect(0.08, 0.0, w - 0.08, h - 0.2, fill=None, line=INK, width=0.016)
    for x in (0.08, w - 0.08):
        c.line([(x, h - 0.2), (x, 0.0)], width=0.02)
    c.gradient(0.08, h - 0.6, w - 0.08, h - 0.2, (59, 42, 34, 70), (59, 42, 34, 0))


@asset("stall_post", "Props", 0.16, 2.45, PROP_PPU)
def stall_post(c):
    c.rect(0.02, 0, c.w - 0.02, c.h, fill=WOOD_DARK, line=INK, width=0.012)
    c.line([(0.05, 0.05), (0.05, c.h - 0.05)], colour=WOOD, width=0.014)


@asset("stall_roof", "Props", *solid_size("StallRoof"), PROP_PPU)
def stall_roof(c):
    """The roof's front beam; its canvas runs back out of sight."""
    c.rect(0.0, 0.0, c.w, c.h, fill=WOOD_DARK, line=INK, width=0.016, r=0.02)
    c.rect(0.02, c.h - 0.06, c.w - 0.02, c.h - 0.01, fill=WOOD, line=None)


@asset("stall_valance", "Props", 4.6, 0.5, PROP_PPU)
def stall_valance(c):
    """The canvas's scalloped edge, hanging under the roof's beam."""
    w, h = c.w, c.h
    n = 9
    for i in range(n):
        x0, x1 = w * i / n, w * (i + 1) / n
        fill = AWNING_RED if i % 2 == 0 else AWNING_CREAM
        c.rect(x0, 0.2, x1, h, fill=fill, line=None)
        c.ellipse(x0, 0.0, x1, 0.4, fill=fill, line=None)
    c.line([(0, h - 0.01), (w, h - 0.01)], width=0.02)


@asset("scale", "Props", *solid_size("Scale"), PROP_PPU)
def scale(c):
    """A greengrocer's scale: a brass pan on a springy red body."""
    w, h = c.w, c.h
    c.rect(0.12, 0.0, w - 0.12, h * 0.55, fill="#C9473A", line=INK, width=0.014, r=0.04)
    c.ellipse(w / 2 - 0.09, 0.03, w / 2 + 0.09, 0.15, fill="#F4EEE2", line=INK, width=0.008)
    c.line([(w / 2, 0.09), (w / 2 + 0.05, 0.13)], colour=PAPRIKA, width=0.01)
    c.ellipse(0.02, h * 0.5, w - 0.02, h - 0.01, fill="#D9A441", line=INK, width=0.014)
    c.line([(0.12, h * 0.82), (w - 0.2, h * 0.82)], colour="#F2D27A", width=0.014)


# --- The farmer's truck -----------------------------------------------------------------------
@asset("truck", "Truck", *solid_size("Truck"), WALL_PPU)
def truck(c):
    """The truck's bed from the side: wooden boards on a painted body, the back wheel, the
    tailgate and its lamp at the left end."""
    w, h = c.w, c.h            # y = 0 is the road
    road = 0.0
    bed_bottom = 1.5
    # body and mudguard
    c.rect(0.15, bed_bottom, w, h - 0.15, fill=TRUCK, line=INK, width=0.02, r=0.05)
    for k in range(4):
        y = bed_bottom + 0.25 + k * 0.48
        c.rect(0.3, y, w - 0.05, y + 0.38, fill=WOOD, line=INK, width=0.014, r=0.03)
        c.line([(0.4, y + 0.3), (w - 0.2, y + 0.3)], colour=WOOD_LIGHT, width=0.014)
    c.rect(0.15, h - 0.2, w, h, fill=TRUCK_DARK, line=INK, width=0.016, r=0.03)
    for x in (1.6, 3.6, 5.6):
        c.rect(x, bed_bottom + 0.1, x + 0.14, h - 0.2, fill=TRUCK_DARK, line=INK, width=0.01)
    c.rect(0.0, bed_bottom, 0.35, h - 0.1, fill=TRUCK_DARK, line=INK, width=0.016, r=0.03)       # tailgate edge
    c.rect(0.05, bed_bottom + 0.3, 0.3, bed_bottom + 0.65, fill=PAPRIKA, line=INK, width=0.01, r=0.03)
    c.rect(0.2, 0.9, w - 0.2, bed_bottom + 0.05, fill=mix(TRUCK_DARK, INK, 0.4), line=None)       # chassis
    c.rect(-0.0, 1.0, 0.5, 1.2, fill=IRON, line=INK, width=0.012)                                 # hitch
    # the back wheel under its arch
    cx, cy, r = 2.4, road + 0.95, 0.95
    c.ellipse(cx - r - 0.2, cy - r + 0.3, cx + r + 0.2, cy + r + 0.6, fill=TRUCK_DARK, line=INK, width=0.016)
    c.ellipse(cx - r, cy - r, cx + r, cy + r, fill="#2F3238", line=INK, width=0.02)
    c.ellipse(cx - 0.5, cy - 0.5, cx + 0.5, cy + 0.5, fill="#C9CDD2", line=INK, width=0.014)
    c.ellipse(cx - 0.15, cy - 0.15, cx + 0.15, cy + 0.15, fill=IRON, line=None)
    for k in range(5):
        a = k * 2 * math.pi / 5
        c.ellipse(cx + math.cos(a) * 0.3 - 0.04, cy + math.sin(a) * 0.3 - 0.04,
                  cx + math.cos(a) * 0.3 + 0.04, cy + math.sin(a) * 0.3 + 0.04, fill=IRON, line=None)
    c.line([(0.25, h - 0.08), (w - 0.1, h - 0.08)], colour=TRUCK_LIGHT, width=0.02)


@asset("cab", "Truck", *solid_size("Cab"), WALL_PPU)
def cab(c):
    """The cab, facing right: the door, the window with the dusk in it, the front wheel."""
    w, h = c.w, c.h
    c.rect(0.0, 1.5, w, h - 1.6, fill=TRUCK, line=INK, width=0.02, r=0.08)
    c.poly([(0.1, h - 1.7), (0.3, h - 0.05), (w - 1.2, h - 0.05), (w - 0.4, h - 1.7)], fill=TRUCK, line=INK,
           width=0.02)
    c.poly([(0.45, h - 1.7), (0.6, h - 0.35), (w - 1.35, h - 0.35), (w - 0.75, h - 1.7)], fill=SKY_MID, line=INK,
           width=0.016)
    c.gradient(0.45, h - 1.7, w - 0.75, h - 0.35, SKY_MID, SKY_LOW,
               mask_shape=lambda md, cv: md.polygon([cv.p(0.45, h - 1.7), cv.p(0.6, h - 0.35),
                                                     cv.p(w - 1.35, h - 0.35), cv.p(w - 0.75, h - 1.7)], fill=255))
    c.line([(0.9, h - 0.6), (1.5, h - 1.5)], colour=(255, 255, 255, 140), width=0.05)
    c.rect(0.3, 2.0, w - 1.0, h - 1.85, fill=None, line=mix(TRUCK, INK, 0.4), width=0.014, r=0.05)
    c.rect(w - 1.6, h - 2.4, w - 1.15, h - 2.25, fill=IRON_LIGHT, line=INK, width=0.01, r=0.03)
    c.rect(0.0, 1.0, w, 1.6, fill=mix(TRUCK_DARK, INK, 0.3), line=None)
    c.ellipse(w - 0.55, 2.4, w - 0.05, 2.9, fill=WARM, line=INK, width=0.014)
    cx, cy, r = 2.2, 0.95, 0.95
    c.ellipse(cx - r - 0.2, cy - r + 0.3, cx + r + 0.2, cy + r + 0.6, fill=TRUCK_DARK, line=INK, width=0.016)
    c.ellipse(cx - r, cy - r, cx + r, cy + r, fill="#2F3238", line=INK, width=0.02)
    c.ellipse(cx - 0.5, cy - 0.5, cx + 0.5, cy + 0.5, fill="#C9CDD2", line=INK, width=0.014)
    c.ellipse(cx - 0.15, cy - 0.15, cx + 0.15, cy + 0.15, fill=IRON, line=None)
    c.line([(0.2, h - 1.75), (w - 0.5, h - 1.75)], colour=TRUCK_LIGHT, width=0.02)


# --- Hazards ------------------------------------------------------------------------------
SHOE = hazard("Shoe_Left")


@asset("shoe", "Hazards", SHOE["x1"] - SHOE["x0"], SHOE["y1"] - SHOE["y0"], PROP_PPU)
def shoe(c):
    """A big trainer from the side, toe to the left: rubber sole, canvas upper, laces."""
    w, h = c.w, c.h
    c.rect(0.0, 0.0, w, 0.22, fill="#F2EEE6", line=INK, width=0.016, r=0.08)
    c.line([(0.1, 0.08), (w - 0.1, 0.08)], colour="#D8D2C6", width=0.02)
    c.poly([(0.05, 0.2), (0.15, 0.45), (0.7, 0.6), (1.05, 0.78), (1.3, h - 0.02), (w - 0.15, h - 0.02),
            (w - 0.05, 0.6), (w - 0.02, 0.2)], fill=DENIM_DARK, line=INK, width=0.016)
    c.poly([(0.05, 0.2), (0.15, 0.45), (0.55, 0.55), (0.55, 0.2)], fill="#F2EEE6", line=INK, width=0.012)
    for k in range(4):
        x = 0.8 + k * 0.17
        c.line([(x, 0.62 + k * 0.05), (x + 0.12, 0.7 + k * 0.05)], colour="#F2EEE6", width=0.03)
    c.ellipse(w - 0.55, 0.3, w - 0.3, 0.55, fill="#F2EEE6", line=INK, width=0.01)
    c.line([(1.35, h - 0.08), (w - 0.2, h - 0.08)], colour=mix(DENIM_DARK, "#FFFFFF", 0.3), width=0.02)


@asset("trouser_leg", "Hazards", 1.4, 8.0, BACK_PPU)
def trouser_leg(c):
    """A jeans leg going up out of the picture, turned up at the cuff."""
    w, h = c.w, c.h
    c.rect(0.05, 0.0, w - 0.05, h, fill=DENIM, line=INK, width=0.02)
    c.rect(0.0, 0.0, w, 0.35, fill=mix(DENIM, "#FFFFFF", 0.2), line=INK, width=0.02, r=0.04)
    c.line([(w * 0.62, 0.4), (w * 0.62, h)], colour=mix(DENIM, "#F2A65A", 0.35), width=0.02)
    for y in (2.0, 4.6):
        c.line([(0.2, y), (0.5, y + 0.2), (0.8, y + 0.1)], colour=DENIM_DARK, width=0.02)


@asset("shoe_shadow", "Hazards", 2.6, 0.3, PROP_PPU)
def shoe_shadow(c):
    """The shoe's shadow on the pavement, darkest under the sole, gone at the picture's edge."""
    c.glow(c.w / 2, c.h / 2, c.w / 2, (40, 30, 50), 170, fall=0.7, squash=c.h / c.w)


BIKE = hazard("BikeLane")
POOL = 0.3      # how far under the road's edge a lamp's glow on the road reaches
CAR = hazard("CarLane")
LANE_H = BIKE["y1"] - BIKE["y0"]


@asset("bike_wheel", "Hazards", BIKE["x1"] - BIKE["x0"] + 0.1, LANE_H, WALL_PPU)
def bike_wheel(c):
    """A bike's wheel coming at the camera, edge on: a tall black tyre, smeared by speed."""
    w, h = c.w, c.h
    c.rect(0.1, 0.0, w - 0.1, h - 0.05, fill="#2F3238", line=INK, width=0.016, r=0.2)
    for y in range(1, int(h / 0.3)):
        c.line([(0.14, y * 0.3), (w - 0.14, y * 0.3 + 0.08)], colour="#4A4E56", width=0.02)
    c.rect(0.0, h * 0.45, w, h * 0.55, fill=IRON_LIGHT, line=INK, width=0.012, r=0.03)
    c.line([(0.0, 0.0), (0.0, h)], colour=(255, 255, 255, 90), width=0.03)


@asset("bike_tell", "Hazards", 1.6, 2.6 + POOL, WALL_PPU)
def bike_tell(c):
    """The bell and the bike's lamp coming down the side street: a glow on the road, the lamp
    above it, and the bell ringing over that - all low enough to be seen from the road. The
    picture reaches POOL under the road's edge, where the glow fades out."""
    w, h = c.w, c.h
    road = POOL
    lamp = road + 1.3
    c.poly([(w / 2 - 0.15, lamp), (w / 2 + 0.15, lamp), (w - 0.1, road + 0.25), (0.1, road + 0.25)],
           fill=(255, 235, 170, 70), line=None)
    c.ellipse(w / 2 - 0.2, lamp - 0.15, w / 2 + 0.2, lamp + 0.25, fill=WARM, line=INK, width=0.012)
    c.soften(0.02)
    c.glow(w / 2, road + 0.05, w / 2 - 0.05, (255, 235, 170), 190, fall=0.8, squash=POOL / (w / 2 - 0.05))
    bell = h - 0.42
    for k, rr in enumerate((0.25, 0.4, 0.55)):
        c.line([(w / 2 - rr, bell - 0.1 - k * 0.1), (w / 2 - rr * 0.45, bell + 0.12)], colour="#FFF4D6", width=0.03)
        c.line([(w / 2 + rr, bell - 0.1 - k * 0.1), (w / 2 + rr * 0.45, bell + 0.12)], colour="#FFF4D6", width=0.03)
    c.ellipse(w / 2 - 0.13, bell - 0.1, w / 2 + 0.13, bell + 0.16, fill="#D9A441", line=INK, width=0.012)


@asset("spray", "Hazards", 1.6, 0.8, PROP_PPU)
def spray(c):
    """Water flicked up off the road behind a wheel."""
    rng = random.Random(2)
    for _ in range(16):
        x, y = rng.uniform(0.1, c.w - 0.1), rng.uniform(0.05, c.h - 0.1)
        r = rng.uniform(0.025, 0.05)
        c.ellipse(x - r, y - r, x + r, y + r, fill=(190, 215, 235, 210), line=None)
    c.ellipse(0.2, 0.0, c.w - 0.2, 0.12, fill=(190, 215, 235, 160), line=None)


@asset("car_tyre", "Hazards", CAR["x1"] - CAR["x0"] + 0.1, LANE_H, WALL_PPU)
def car_tyre(c):
    """A car's tyre coming at the camera, edge on: wide, with its tread."""
    w, h = c.w, c.h
    c.rect(0.05, 0.0, w - 0.05, h - 0.05, fill="#2B2E34", line=INK, width=0.02, r=0.35)
    for y in range(1, int(h / 0.35)):
        for x0 in (0.2, w / 2 + 0.05):
            c.line([(x0, y * 0.35), (x0 + w / 2 - 0.3, y * 0.35 + 0.1)], colour="#474B53", width=0.04)
    c.line([(0.12, 0.2), (0.12, h - 0.3)], colour=(255, 255, 255, 70), width=0.04)


@asset("headlights", "Hazards", 3.2, 3.0 + POOL, WALL_PPU)
def headlights(c):
    """A car coming down the side street at dusk: two lamps, the road lit under them. The
    picture reaches POOL under the road's edge, where the lit road fades out."""
    w, h, road = c.w, c.h, POOL
    for x in (0.7, w - 0.7):
        c.ellipse(x - 0.6, road + 1.2, x + 0.6, road + 2.4, fill=(255, 240, 190, 110), line=None)
        c.ellipse(x - 0.3, road + 1.5, x + 0.3, road + 2.1, fill="#FFF6D8", line=None)
    c.soften(0.05)
    c.glow(w / 2, road + 0.2, w / 2 - 0.05, (255, 240, 190), 150, fall=0.8, squash=(POOL + 0.15) / (w / 2 - 0.05))


@asset("car_shadow", "Hazards", 5.0, 1.2, WALL_PPU)
def car_shadow(c):
    """The car's underside sweeping over: dark, up where the zone ends. Its ends are rounded
    and its lower edge fades, all well inside the picture, so the softening is never cut off by
    the picture's sides; its top runs on off the picture, as the car does."""
    dark, x0, x1, r = (30, 28, 40), 0.15, c.w - 0.15, 0.3

    def body(md, cv):
        md.rounded_rectangle(cv.box(x0, 0.0, x1, cv.h + r), radius=cv.px(r), fill=255)

    c.gradient(x0, 0.3, x1, c.h, dark + (200,), dark + (200,), mask_shape=body)
    c.gradient(x0, 0.0, x1, 0.3 - 1 / (c.ppu * 4), dark + (200,), dark + (0,), mask_shape=body)
    c.soften(0.03)


@asset("exhaust", "Hazards", 1.8, 1.0, PROP_PPU)
def exhaust(c):
    rng = random.Random(7)
    for _ in range(6):
        x, y, r = rng.uniform(0.3, c.w - 0.3), rng.uniform(0.25, c.h - 0.3), rng.uniform(0.15, 0.25)
        c.ellipse(x - r, y - r, x + r, y + r, fill=(200, 196, 210, 120), line=None)
    c.soften(0.04)


DRAIN = hazard("Drain")


@asset("drain_water", "Hazards", 1.4, 0.6, PROP_PPU, mode="tile")
def drain_water(c):
    w, h = c.w, c.h
    c.gradient(0, 0, w, h, (70, 96, 120, 230), (40, 56, 72, 240))
    c.rect(0, h - 0.05, w, h, fill=(150, 180, 205, 200), line=None)
    for x0 in (0.15, 0.8):
        c.line([(x0, h - 0.16), (x0 + 0.35, h - 0.16)], colour=(150, 180, 205, 140), width=0.012)


@asset("drain_grate", "Hazards", 1.2, 1.4, PROP_PPU)
def drain_grate(c):
    """The drain's iron grate, lifted out and propped against the kerb, leaning back."""
    w, h = c.w, c.h
    lean = 0.35
    c.poly([(0.05, 0.0), (w - lean, 0.0), (w - 0.02, h - 0.02), (lean + 0.05, h - 0.02)], fill=IRON, line=INK,
           width=0.016)
    for k in range(1, 6):
        t = k / 6
        x0, x1 = 0.05 + (lean) * t, w - lean + (lean - 0.02) * t
        y = (h - 0.02) * t
        c.line([(x0 + 0.08, y), (x1 - 0.08, y)], colour=mix(IRON, INK, 0.5), width=0.06)
    c.line([(0.15, 0.05), (lean + 0.12, h - 0.08)], colour=IRON_LIGHT, width=0.02)


if __name__ == "__main__":
    PICTURES.write()
