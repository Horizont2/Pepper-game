"""
Level 3 - The Field. Draws the field's art into Assets/Art/Field.

    python3 Tools/level3/draw_art.py

The kitchen's look (levelkit/art.py: flat shapes, the ink outline, a lit top edge and a shaded
bottom one) out in the open at sunset: the sky going from evening blue to orange at the hills,
the sun setting behind the Pepper's own plant, warm soil, hay, the orchard, fireflies. Sizes come
from layout.py, so a prop is drawn at the size of the box it stands in. build_scene.py reads the
same list of pictures to put each sprite on its object.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import layout  # noqa: E402
from levelkit.art import INK, Pictures, mix, smooth  # noqa: E402

PICTURES = Pictures("Assets/Art/Field", "pepper-field-art:")
ASSETS = PICTURES.assets
asset = PICTURES.asset

PROP_PPU = 256          # props: crisp, they sit in front
WALL_PPU = 128          # the ground, the tree, the shed
BACK_PPU = 64           # far away and large
SKY_PPU = 64            # far away; the moon, the sun and the stars on it need the pixels

# --- Palette ------------------------------------------------------------------------------
SKY_TOP, SKY_MID, SKY_LOW = "#262E5C", "#7A66A2", "#F59A5E"
SUN, SUN_CORE, SUN_GLOW = "#FFC870", "#FFEBB8", "#FFC478"
MOON, MOON_SHADE = "#FFF4D6", "#F1E2BE"
HILL, HILL_DARK, HILL_FAR = "#8C7FAF", "#6F6596", "#A796BF"
SOIL, SOIL_DARK, SOIL_LIGHT = "#8A5A3C", "#6B4430", "#A8734F"
GRASS, GRASS_DARK, GRASS_LIGHT = "#7FA05A", "#5E7E45", "#A2C072"
HAY, HAY_DARK, HAY_LIGHT = "#E3B65C", "#BF9140", "#F2D28A"
WOOD, WOOD_DARK, WOOD_LIGHT = "#A9784A", "#7E5634", "#C99A62"
BARK, BARK_DARK = "#7A5236", "#5C3C27"
LEAF, LEAF_DARK, LEAF_LIGHT = "#5E8A4E", "#466E3C", "#7FA866"
APPLE, APPLE_DARK = "#D4362A", "#A62A22"
STONE, STONE_DARK, STONE_LIGHT = "#B8B0A6", "#8F877E", "#D6CFC5"
CONCRETE = "#A9A49C"
IRON, IRON_LIGHT = "#4E5560", "#6E7682"
WARM = "#FFD58A"
PAPRIKA, PEPPER_GREEN, PEPPER_YELLOW = "#D4362A", "#769652", "#E8AE2E"
BRICK, ROOF = "#C98B6B", "#9C5A43"
TRUCK, TRUCK_DARK, TRUCK_LIGHT = "#7FA7A0", "#628B84", "#A3C4BE"    # the street's truck


def solid_size(name):
    s = layout.solid(name)
    return s[2] - s[1], s[4] - s[3]


def hazard(name):
    return next(h for h in layout.HAZARDS if h["name"] == name)


# --- Tinted and shared --------------------------------------------------------------------
@asset("plain", "Field", 0.25, 0.25, 64, grain=False)   # stretched far: no grain
def plain(c):
    """Flat white, tinted in the scene: the ditch's floor and its deep water."""
    c.rect(0, 0, c.w, c.h, fill="#FFFFFF", line=None)


@asset("firefly", "Field", 0.3, 0.3, WALL_PPU)
def firefly(c):
    """White, so each takes its tint: a bright point in a soft glow, gone at the picture's edge."""
    c.glow(c.w / 2, c.h / 2, c.w / 2, "#FFFFFF", 150, fall=1.6)
    c.ellipse(0.12, 0.12, c.w - 0.12, c.h - 0.12, fill="#FFFFFF", line=None)


# --- The sky and the land behind ------------------------------------------------------------
SKY = layout.SKY


@asset("sky", "Sky", 16.0, SKY["y1"] - SKY["y0"], SKY_PPU, mode="tile")
def sky(c):
    """The sky in the last minutes of the sunset: deep evening blue overhead with the stars out,
    violet, and a band of orange low over the hills. A far layer, tiled along the field; the sun
    and the moon are far layers of their own."""
    horizon = 1.0 - SKY["y0"]
    c.gradient(0, horizon + 2.6, c.w, c.h, SKY_TOP, SKY_MID)
    c.gradient(0, 0, c.w, horizon + 2.7, SKY_MID, SKY_LOW)
    rng = random.Random(11)
    for _ in range(38):
        x = rng.uniform(0.3, c.w - 0.3)
        y = rng.uniform(horizon + 2.2, c.h - 0.2)
        r = rng.uniform(0.025, 0.06)
        # Fainter low down, where the glow still is
        alpha = int(rng.randint(130, 220) * min(1.0, (y - horizon - 1.6) / 2.4))
        c.ellipse(x - r, y - r, x + r, y + r, fill=(255, 250, 230, alpha), line=None)


SUN_LOOK, MOON_LOOK = layout.SUN, layout.MOON


@asset("sun", "Sky", 2 * SUN_LOOK["glow"], 2 * SUN_LOOK["glow"], SKY_PPU)
def sun(c):
    """The sun going down, in its glow. The far hills in front cover its lower half."""
    cx, cy = c.w / 2, c.h / 2
    c.glow(cx, cy, SUN_LOOK["glow"], SUN_GLOW, 230, fall=1.3)
    r = SUN_LOOK["radius"]
    c.ellipse(cx - r, cy - r, cx + r, cy + r, fill=SUN, line=None)
    c.ellipse(cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7, fill=SUN_CORE, line=None)


@asset("moon", "Sky", 2 * MOON_LOOK["glow"], 2 * MOON_LOOK["glow"], 2 * SKY_PPU)
def moon(c):
    """The moon, just up, in a faint halo."""
    cx, cy = c.w / 2, c.h / 2
    c.glow(cx, cy, MOON_LOOK["glow"], MOON, 80)
    r = MOON_LOOK["radius"]
    c.ellipse(cx - r, cy - r, cx + r, cy + r, fill=MOON, line=None)
    for dx, dy, k in ((-0.09, 0.07, 0.3), (0.11, -0.06, 0.2), (0.03, 0.15, 0.17)):
        c.ellipse(cx + dx - r * k, cy + dy - r * k, cx + dx + r * k, cy + dy + r * k, fill=MOON_SHADE, line=None)


@asset("far_hills", "Sky", 16.0, 2.4, BACK_PPU, mode="tile")
def far_hills(c):
    """Two lines of rolling hills, hedgerows and round trees on them. The edges meet, so it
    tiles."""
    w, h = c.w, c.h

    def ridge(base, amp, phase, fill):
        pts = [(0, 0)]
        for i in range(65):
            x = w * i / 64
            y = base + amp * (math.sin(2 * math.pi * (x / w) * 2 + phase) * 0.6
                              + math.sin(2 * math.pi * (x / w) * 3 + phase * 2) * 0.4)
            pts.append((x, y))
        pts.append((w, 0))
        c.poly(pts, fill=fill, line=None)
        return pts

    ridge(1.95, 0.3, 0.4, HILL_FAR)
    back = ridge(1.45, 0.28, 1.7, HILL)
    rng = random.Random(5)
    # Copses on the nearer hills: a few clumps each, sunk into the slope so they grow out of it
    for k in range(5):
        i = 4 + k * 12 + rng.randint(0, 6)
        for dx in (-0.28, 0.0, 0.3)[:rng.randint(2, 3)]:
            x, y = back[min(64, i + 1 + round(dx * 4))]
            r = rng.uniform(0.24, 0.34)
            c.ellipse(x + dx - r, y - 0.35, x + dx + r, y + r * 0.9, fill=HILL_DARK, line=None)
    for k in range(6):
        x = w * (k + 0.5) / 6
        c.line([(x - 0.9, 0.55), (x + 0.9, 0.7)], colour=HILL_DARK, width=0.06)


@asset("farmhouse", "Sky", 3.6, 2.6, BACK_PPU)
def farmhouse(c):
    """The farmhouse seen down the side street from town, closer now: brick, a dark red roof,
    a lit window."""
    w = c.w
    c.rect(0.4, 0.0, w - 0.4, 1.5, fill=mix(BRICK, HILL, 0.35), line=None)
    c.poly([(0.2, 1.5), (w / 2, 2.45), (w - 0.2, 1.5)], fill=mix(ROOF, HILL, 0.3), line=None)
    c.rect(w - 1.1, 1.8, w - 0.85, 2.45, fill=mix(ROOF, HILL, 0.45), line=None)
    c.rect(0.8, 0.6, 1.25, 1.1, fill=WARM, line=None)
    c.rect(w - 1.3, 0.6, w - 0.85, 1.1, fill=mix(WARM, HILL, 0.5), line=None)
    c.rect(1.6, 0.0, 2.0, 0.85, fill=mix(ROOF, HILL, 0.5), line=None)


@asset("crop_rows", "Sky", 4.0, 1.2, WALL_PPU, mode="tile")
def crop_rows(c):
    """The rows of pepper plants between the Pepper and the hills: bushes with a few red and
    green peppers, the further row smaller and bluer."""
    w = c.w
    rng = random.Random(17)
    for row, (base, size, shade) in enumerate(((0.55, 0.22, 0.45), (0.0, 0.34, 0.1))):
        x = -0.1
        while x < w + 0.1:
            r = size * rng.uniform(0.85, 1.15)
            fill = mix(mix(LEAF, LEAF_DARK, rng.random() * 0.5), HILL, shade)
            c.ellipse(x - r, base, x + r, base + r * 2.1, fill=fill, line=None)
            if row == 1 and rng.random() < 0.6:
                px_ = x + rng.uniform(-r * 0.5, r * 0.5)
                c.ellipse(px_ - 0.04, base + r * 0.5, px_ + 0.04, base + r * 0.5 + 0.14,
                          fill=rng.choice((PAPRIKA, PAPRIKA, PEPPER_GREEN)), line=None)
            x += r * 1.5
    # keep the edges matching: what spills past one side is drawn again on the other
    c.soften(0.008)


# --- The ground -------------------------------------------------------------------------------
@asset("soil", "Field", 2.0, 1.8, WALL_PPU, mode="tile")
def soil(c):
    """The field cut open in front of the camera: warm topsoil, darker below, stones and roots."""
    w, h = c.w, c.h
    c.rect(0, 0, w, h, fill=SOIL, line=None)
    c.rect(0, 0, w, h * 0.45, fill=mix(SOIL, SOIL_DARK, 0.6), line=None)
    rng = random.Random(23)
    for _ in range(9):
        x, y = rng.uniform(0.1, w - 0.3), rng.uniform(0.1, h - 0.4)
        rw = rng.uniform(0.08, 0.18)
        c.ellipse(x, y, x + rw, y + rw * 0.7, fill=rng.choice((STONE_DARK, STONE, SOIL_LIGHT)), line=None)
    for _ in range(4):
        x = rng.uniform(0.2, w - 0.2)
        y = rng.uniform(h * 0.5, h - 0.2)
        c.line([(x, y), (x + rng.uniform(-0.2, 0.2), y - 0.25), (x + rng.uniform(-0.3, 0.3), y - 0.45)],
               colour=mix(SOIL_LIGHT, "#FFFFFF", 0.15), width=0.016)
    for _ in range(30):
        x, y = rng.uniform(0.02, w - 0.05), rng.uniform(0.02, h - 0.1)
        c.ellipse(x, y, x + 0.03, y + 0.025, fill=SOIL_LIGHT if rng.random() < 0.5 else SOIL_DARK, line=None)


@asset("grass_top", "Field", 2.0, 0.24, PROP_PPU, mode="tile")
def grass_top(c):
    """The grass along the field's top edge, a few blades standing up out of it."""
    w, h = c.w, c.h
    c.rect(0, 0, w, 0.13, fill=GRASS, line=None)
    c.rect(0, 0.0, w, 0.03, fill=GRASS_DARK, line=None)
    rng = random.Random(4)
    for _ in range(46):
        x = rng.uniform(0.02, w - 0.02)
        tall = rng.uniform(0.04, 0.11)
        c.poly([(x - 0.018, 0.1), (x + 0.018, 0.1), (x + rng.uniform(-0.03, 0.03), 0.12 + tall)],
               fill=rng.choice((GRASS, GRASS_LIGHT, GRASS_DARK)), line=None)
    c.rect(0, 0.11, w, 0.13, fill=GRASS_LIGHT, line=None)


@asset("hedge", "Field", 1.0, 1.0, WALL_PPU, mode="tile")
def hedge(c):
    """The hedge at the field's edge, where the lane runs."""
    rng = random.Random(8)
    c.rect(0, 0, c.w, c.h, fill=LEAF_DARK, line=None)
    for _ in range(16):
        x, y, r = rng.uniform(0, c.w), rng.uniform(0, c.h), rng.uniform(0.12, 0.22)
        c.ellipse(x - r, y - r, x + r, y + r, fill=rng.choice((LEAF, LEAF_DARK, mix(LEAF, LEAF_LIGHT, 0.5))),
                  line=None)


# --- Props ------------------------------------------------------------------------------------
def crate(c, x0, y0, x1, y1):
    c.rect(x0, y0 + 0.01, x1, y1 - 0.01, fill=WOOD_LIGHT, line=INK, width=0.016, r=0.02)
    for k in range(1, 3):
        gy = y0 + (y1 - y0) * k / 3
        c.rect(x0 + 0.08, gy - 0.025, x1 - 0.08, gy + 0.025, fill=WOOD_DARK, line=None)
    for x in (x0 + 0.02, x1 - 0.1):
        c.rect(x, y0 + 0.03, x + 0.08, y1 - 0.03, fill=WOOD, line=None)
    c.line([(x0 + 0.12, y1 - 0.06), (x1 - 0.14, y1 - 0.06)], colour="#E9C68E", width=0.014)


@asset("fallen_crate", "Props", *solid_size("FallenCrate"), PROP_PPU)
def fallen_crate(c):
    """The crate the farmer set down at the gate, a pepper or two still in it."""
    crate(c, 0.01, 0.0, c.w - 0.01, c.h - 0.08)
    for x, col in ((0.4, PAPRIKA), (0.95, PEPPER_GREEN)):
        c.ellipse(x - 0.12, c.h - 0.2, x + 0.12, c.h - 0.0, fill=col, line=INK, width=0.01)


TRUCK_BOX = layout.TRUCK


@asset("truck_far", "Props", TRUCK_BOX["x1"] - TRUCK_BOX["x0"], TRUCK_BOX["y1"] - TRUCK_BOX["y0"], WALL_PPU)
def truck_far(c):
    """The farmer's truck driving back to town, far off and facing the way it goes: the cab,
    the bed with the crates the Pepper came in, a puff of exhaust behind. The pepper plants in
    front hide its wheels."""
    w = c.w
    ink = 0.012
    for x, y, r, alpha in ((w - 0.18, 0.36, 0.09, 120), (w - 0.08, 0.5, 0.07, 80)):         # exhaust
        c.ellipse(x - r, y - r, x + r, y + r, fill=(206, 200, 210, alpha), line=None)
    r = TRUCK_BOX["wheels"] / 2 - 0.01
    for x in (0.5, 2.0):                                                                        # wheels
        c.ellipse(x - r, 0.02, x + r, 0.02 + 2 * r, fill="#2F3238", line=INK, width=ink)
        c.ellipse(x - 0.4 * r, 0.02 + 0.6 * r, x + 0.4 * r, 0.02 + 1.4 * r, fill="#C9CDD2", line=None)
    c.rect(0.1, 0.3, 2.3, 0.4, fill=mix(TRUCK_DARK, INK, 0.4), line=None)                     # chassis
    c.rect(0.85, 0.36, 2.3, 0.95, fill=TRUCK, line=INK, width=ink, r=0.02)                     # the bed
    for y in (0.45, 0.68):
        c.rect(0.92, y, 2.24, y + 0.17, fill=WOOD, line=INK, width=0.008, r=0.01)
    c.rect(2.24, 0.6, 2.3, 0.72, fill=PAPRIKA, line=None)                                       # tail lamp
    for x0, x1, top in ((1.02, 1.42, 1.26), (1.48, 1.88, 1.2), (1.1, 1.36, 1.46)):             # crates
        bottom = 0.95 if top < 1.4 else 1.26
        c.rect(x0, bottom, x1, top, fill=WOOD_LIGHT, line=INK, width=ink, r=0.01)
        c.line([(x0 + 0.04, (bottom + top) / 2), (x1 - 0.04, (bottom + top) / 2)], colour=WOOD_DARK, width=0.01)
    c.poly([(0.06, 0.36), (0.06, 0.78), (0.22, 0.82), (0.3, 1.32), (0.84, 1.32), (0.84, 0.36)],
           fill=TRUCK, line=INK, width=ink)                                                     # the cab
    c.poly([(0.34, 0.88), (0.39, 1.24), (0.77, 1.24), (0.77, 0.88)], fill="#F3C89A", line=INK, width=0.008)
    c.line([(0.34, 1.29), (0.8, 1.29)], colour=TRUCK_LIGHT, width=0.014)
    c.ellipse(0.03, 0.55, 0.13, 0.65, fill=WARM, line=None)                                     # headlight


@asset("stone_wall", "Props", *solid_size("StoneWall"), PROP_PPU)
def stone_wall(c):
    """A dry-stone wall, moss on the top stones. Each row's joints are staggered, and its end
    stones are whole ones, never a sliver cut off by the wall's end."""
    w, h = c.w, c.h
    rng = random.Random(31)
    rows = 3
    for r in range(rows):
        y0, y1 = h * r / rows, h * (r + 1) / rows
        joints = [0.0]
        x = rng.uniform(0.18, 0.45)
        while x < w - 0.22:
            joints.append(x)
            x += rng.uniform(0.3, 0.55)
        joints.append(w)
        for a, b in zip(joints, joints[1:]):
            c.rect(a + 0.01, y0 + 0.01, b - 0.01, y1 - 0.01,
                   fill=rng.choice((STONE, STONE_LIGHT, mix(STONE, STONE_DARK, 0.4))), line=INK, width=0.012,
                   r=0.06)
    for _ in range(6):
        x = rng.uniform(0.1, w - 0.4)
        c.ellipse(x, h - 0.085, x + rng.uniform(0.15, 0.3), h - 0.01, fill=GRASS, line=None)


@asset("stump", "Props", *solid_size("Stump"), PROP_PPU)
def stump(c):
    """An old stump, its roots spreading in curves, the cut top pale with its rings."""
    w, h = c.w, c.h
    left = smooth([(0.02, 0.0), (0.08, 0.035), (0.12, 0.12), (0.11, h * 0.55), (0.125, h - 0.06)])
    right = smooth([(w - 0.12, h - 0.06), (w - 0.115, h * 0.5), (w - 0.13, 0.13), (w - 0.07, 0.04), (w - 0.02, 0.0)])
    c.poly(left + right, fill=BARK, line=INK, width=0.016)
    for x in (0.3, 0.5, 0.7):
        c.line(smooth([(x, 0.08), (x + 0.025, h * 0.45), (x + 0.01, h - 0.1)]), colour=BARK_DARK, width=0.014)
    c.ellipse(0.1, h - 0.12, w - 0.1, h - 0.0, fill=WOOD_LIGHT, line=INK, width=0.014)
    c.ellipse(0.3, h - 0.09, w - 0.3, h - 0.03, fill=None, line=WOOD, width=0.01)


@asset("branch", "Props", 1.0, 0.2, PROP_PPU, mode="tile")
def branch(c):
    """Bark along a branch: repeats along its length."""
    c.rect(0, 0, c.w, c.h, fill=BARK, line=None)
    c.rect(0, c.h - 0.05, c.w, c.h, fill=mix(BARK, WOOD_LIGHT, 0.4), line=None)
    c.rect(0, 0, c.w, 0.04, fill=BARK_DARK, line=None)
    for x in (0.15, 0.55, 0.8):
        c.line([(x, 0.06), (x + 0.12, 0.13)], colour=BARK_DARK, width=0.012)
    c.line([(0, c.h - 0.004), (c.w, c.h - 0.004)], width=0.012)
    c.line([(0, 0.004), (c.w, 0.004)], width=0.012)


TREE = layout.TREE


@asset("tree_trunk", "Props", TREE["trunk_x1"] - TREE["trunk_x0"] + 0.6, TREE["crown_y0"] + 1.6, WALL_PPU)
def tree_trunk(c):
    """The apple tree's trunk, its roots flaring into the field in curves, a little bent and
    knobbly on the way up into the crown."""
    w, h = c.w, c.h
    m = 0.3
    left = smooth([(0.0, 0.0), (0.12, 0.05), (m - 0.04, 0.2), (m + 0.02, h * 0.3), (m - 0.03, h * 0.62),
                   (m + 0.04, h * 0.85), (m + 0.05, h)])
    right = smooth([(w - m - 0.05, h), (w - m - 0.02, h * 0.8), (w - m + 0.03, h * 0.5), (w - m - 0.01, h * 0.25),
                    (w - m + 0.06, 0.14), (w - 0.14, 0.04), (w, 0.0)])
    c.poly(left + right, fill=BARK, line=INK, width=0.016)
    for x, bend in ((m + 0.2, 0.05), (w / 2, -0.04), (w - m - 0.25, 0.04)):
        c.line(smooth([(x - bend, 0.2), (x + bend, h * 0.35), (x - bend * 0.5, h * 0.7), (x, h)]),
               colour=BARK_DARK, width=0.02)
    c.ellipse(w / 2 - 0.08, h * 0.4, w / 2 + 0.1, h * 0.4 + 0.22, fill=BARK_DARK, line=INK, width=0.01)


@asset("tree_crown", "Props", TREE["crown_x1"] - TREE["crown_x0"], TREE["crown_y1"] - TREE["crown_y0"], WALL_PPU)
def tree_crown(c):
    """The crown: a ring of leafy clumps round a dome, lighter where the low sun catches the
    top, apples here and there."""
    w, h = c.w, c.h
    r = 0.95
    a, b = w / 2 - r, h / 2 - r
    cx, cy = w / 2, h / 2
    rng = random.Random(41)
    ring = []
    for k in range(20):
        t = 2 * math.pi * k / 20
        ring.append((cx + a * math.cos(t), cy + b * math.sin(t), r * rng.uniform(0.9, 1.05)))
    for x, y, rr in ring:
        c.ellipse(x - rr, y - rr * 0.9, x + rr, y + rr * 0.9, fill=LEAF_DARK, line=INK, width=0.016)
    for x, y, rr in ring:
        c.ellipse(x - rr + 0.03, y - rr * 0.9 + 0.03, x + rr - 0.03, y + rr * 0.9 - 0.03, fill=LEAF_DARK, line=None)
    c.ellipse(cx - a - 0.2, cy - b - 0.2, cx + a + 0.2, cy + b + 0.2, fill=LEAF_DARK, line=None)
    for _ in range(16):
        x = rng.uniform(1.0, w - 1.0)
        top = cy + b * math.sqrt(max(0.0, 1 - ((x - cx) / (a + 0.4)) ** 2))
        y = rng.uniform(cy - 0.2, top + 0.2)
        rr = rng.uniform(0.5, 0.8)
        c.ellipse(x - rr, y - rr * 0.6, x + rr, y + rr * 0.7, fill=LEAF, line=None)
        c.ellipse(x - rr * 0.55, y + rr * 0.1, x + rr * 0.45, y + rr * 0.6, fill=LEAF_LIGHT, line=None)
    for _ in range(14):
        x, y = rng.uniform(1.2, w - 1.2), rng.uniform(0.6, h - 1.0)
        c.ellipse(x - 0.1, y - 0.1, x + 0.1, y + 0.1, fill=APPLE, line=INK, width=0.01)


@asset("stepping_stone", "Props", *solid_size("SteppingStone"), PROP_PPU)
def stepping_stone(c):
    """A boulder standing up out of the ditch: bulging sides, rounded shoulders, a worn top
    lit by the sky, and dark and wet where the water is."""
    w, h = c.w, c.h
    pts = smooth([(0.0, 0.0), (0.035, h * 0.35), (0.03, h * 0.62), (0.08, h - 0.1), (0.2, h - 0.015),
                  (w * 0.55, h), (w - 0.18, h - 0.03), (w - 0.06, h - 0.16), (w - 0.03, h * 0.5), (w, 0.0)])
    c.poly(pts, fill=STONE, line=INK, width=0.016)
    c.line(smooth([(0.13, h - 0.08), (0.3, h - 0.045), (w * 0.55, h - 0.04), (w - 0.2, h - 0.075)]),
           colour=STONE_LIGHT, width=0.035)
    c.gradient(0.0, 0.0, w, h * 0.6, (60, 80, 100, 150), (60, 80, 100, 0),
               mask_shape=lambda md, cv: md.polygon([cv.p(x, y) for x, y in pts], fill=255))
    c.ellipse(0.2, h - 0.085, 0.45, h - 0.01, fill=GRASS, line=None)


@asset("ditch_water", "Hazards", 1.2, 0.9, PROP_PPU, mode="tile")
def ditch_water(c):
    w, h = c.w, c.h
    c.gradient(0, 0, w, h, (74, 104, 128, 230), (40, 58, 78, 240))
    c.rect(0, h - 0.05, w, h, fill=(160, 190, 210, 210), line=None)
    for x0 in (0.1, 0.7):
        c.line([(x0, h - 0.16), (x0 + 0.32, h - 0.16)], colour=(160, 190, 210, 140), width=0.012)
    c.line([(0.4, h - 0.3), (0.62, h - 0.3)], colour=(255, 200, 140, 120), width=0.012)


@asset("valve_box", "Props", *solid_size("ValveBox"), PROP_PPU)
def valve_box(c):
    """The irrigation valve's concrete box, the pipe going into it and the wheel that opens it."""
    w, h = c.w, c.h
    c.rect(0.02, 0.0, w - 0.02, h - 0.02, fill=CONCRETE, line=INK, width=0.016, r=0.03)
    c.rect(0.02, h - 0.1, w - 0.02, h - 0.02, fill=STONE_LIGHT, line=None, r=0.02)
    c.rect(-0.01, 0.18, 0.3, 0.36, fill=IRON, line=INK, width=0.012)
    c.ellipse(w - 0.55, 0.25, w - 0.15, 0.65, fill=None, line=PAPRIKA, width=0.04)
    c.line([(w - 0.35, 0.27), (w - 0.35, 0.63)], colour=PAPRIKA, width=0.03)
    c.line([(w - 0.53, 0.45), (w - 0.17, 0.45)], colour=PAPRIKA, width=0.03)
    for x, y in ((0.4, 0.5), (0.7, 0.3), (0.55, 0.7)):
        c.ellipse(x, y, x + 0.06, y + 0.04, fill=STONE_DARK, line=None)


JET = hazard("Sprinkler")


@asset("sprinkler", "Hazards", 0.8, 0.4, PROP_PPU)
def sprinkler(c):
    """The sprinkler's riser and its brass head, on the valve box."""
    w = c.w
    c.rect(w / 2 - 0.05, 0.0, w / 2 + 0.05, 0.26, fill=IRON_LIGHT, line=INK, width=0.01)
    c.rect(w / 2 - 0.16, 0.22, w / 2 + 0.16, 0.32, fill="#D9A441", line=INK, width=0.01, r=0.02)
    c.line([(w / 2 + 0.1, 0.3), (w / 2 + 0.3, 0.36)], colour="#D9A441", width=0.03)


@asset("jet", "Hazards", 1.0, 3.2, PROP_PPU)
def jet(c):
    """The jet: a column of water thrown straight up, spraying out at the top."""
    w, h = c.w, c.h
    c.poly([(w / 2 - 0.08, 0.0), (w / 2 + 0.08, 0.0), (w / 2 + 0.18, h - 0.5), (w / 2 - 0.18, h - 0.5)],
           fill=(170, 205, 230, 200), line=None)
    c.poly([(w / 2 - 0.03, 0.0), (w / 2 + 0.03, 0.0), (w / 2 + 0.06, h - 0.6), (w / 2 - 0.06, h - 0.6)],
           fill=(235, 245, 255, 230), line=None)
    rng = random.Random(3)
    for _ in range(26):
        a = rng.uniform(0.15, math.pi - 0.15)
        d = rng.uniform(0.1, 0.45)
        x, y = w / 2 + math.cos(a) * d, h - 0.55 + math.sin(a) * d * 0.9
        r = rng.uniform(0.025, 0.05)
        c.ellipse(x - r, y - r, x + r, y + r, fill=(200, 225, 245, 220), line=None)


@asset("sputter", "Hazards", 0.6, 0.5, PROP_PPU)
def sputter(c):
    """The jet's tell: the head spits and dribbles."""
    rng = random.Random(9)
    for _ in range(9):
        x, y = rng.uniform(0.1, c.w - 0.1), rng.uniform(0.05, c.h - 0.05)
        r = rng.uniform(0.025, 0.045)
        c.ellipse(x - r, y - r, x + r, y + r, fill=(200, 225, 245, 220), line=None)
    c.line([(c.w / 2, 0.0), (c.w / 2 + 0.05, 0.3)], colour=(200, 225, 245, 200), width=0.03)


@asset("tower_deck", "Props", *solid_size("TowerDeck"), PROP_PPU)
def tower_deck(c):
    w, h = c.w, c.h
    c.rect(0.0, 0.0, w, h, fill=WOOD, line=INK, width=0.016, r=0.02)
    c.rect(0.02, h - 0.07, w - 0.02, h - 0.02, fill=WOOD_LIGHT, line=None)
    for x in (0.6, 1.2, 1.8):
        c.line([(x, 0.03), (x, h - 0.08)], colour=WOOD_DARK, width=0.012)


DECK = layout.solid("TowerDeck")


TOWER_HEIGHT = DECK[4] + 2.8


@asset("water_tower", "Props", DECK[2] - DECK[1] + 0.2, TOWER_HEIGHT, WALL_PPU)
def water_tower(c):
    """A small wooden water tower: stilts and braces under the deck, and the barrel tank up on
    its own legs over the deck's right-hand end, high enough for the Pepper to walk under."""
    w = c.w
    deck_bottom, deck_top = DECK[3], DECK[4]
    for x in (0.2, w - 0.35):
        c.rect(x, 0.0, x + 0.15, deck_bottom, fill=WOOD_DARK, line=INK, width=0.014)
    for y0, y1 in ((0.3, deck_bottom - 0.3), (deck_bottom - 0.3, 0.3)):
        c.line([(0.3, y0), (w - 0.3, y1)], colour=WOOD_DARK, width=0.05)
    tx0, tx1 = w - 1.6, w - 0.2
    bottom = deck_top + 1.0
    top = bottom + 1.1
    for x in (tx0 + 0.1, tx1 - 0.22):
        c.rect(x, deck_top - 0.05, x + 0.12, bottom + 0.05, fill=WOOD_DARK, line=INK, width=0.012)
    c.line([(tx0 + 0.2, deck_top + 0.1), (tx1 - 0.2, bottom - 0.05)], colour=WOOD_DARK, width=0.04)
    c.rect(tx0 - 0.05, bottom - 0.06, tx1 + 0.05, bottom + 0.04, fill=WOOD_DARK, line=INK, width=0.012)
    c.rect(tx0, bottom, tx1, top, fill=WOOD, line=INK, width=0.016, r=0.06)
    for k in range(1, 5):
        x = tx0 + (tx1 - tx0) * k / 5
        c.line([(x, bottom + 0.05), (x, top - 0.05)], colour=WOOD_DARK, width=0.012)
    for y in (bottom + 0.22, top - 0.22):
        c.rect(tx0 - 0.02, y - 0.04, tx1 + 0.02, y + 0.04, fill=IRON, line=None)
    c.poly([(tx0 - 0.1, top), ((tx0 + tx1) / 2, top + 0.6), (tx1 + 0.1, top)], fill=ROOF, line=INK, width=0.016)


# --- Hay and the shed -------------------------------------------------------------------------
def bales(c, rows):
    """Straw bales stacked rows high, each with its twine and loose ends."""
    w, h = c.w, c.h
    hh = h / rows
    rng = random.Random(rows * 7)
    for r in range(rows):
        b, t = r * hh, (r + 1) * hh
        c.rect(0.01, b + 0.01, w - 0.01, t - 0.01, fill=HAY, line=INK, width=0.016, r=0.06)
        for _ in range(22):
            x, y = rng.uniform(0.08, w - 0.2), rng.uniform(b + 0.08, t - 0.1)
            c.line([(x, y), (x + rng.uniform(0.08, 0.16), y + rng.uniform(-0.02, 0.02))],
                   colour=rng.choice((HAY_DARK, HAY_LIGHT)), width=0.012)
        for x in (0.35, w - 0.35):
            c.line([(x, b + 0.03), (x, t - 0.03)], colour=WOOD_DARK, width=0.02)
        c.rect(0.05, t - 0.08, w - 0.05, t - 0.03, fill=HAY_LIGHT, line=None)
    for _ in range(6):
        x = rng.uniform(0.1, w - 0.2)
        c.line([(x, h - 0.02), (x + rng.uniform(-0.1, 0.1), h + 0.0)], colour=HAY_LIGHT, width=0.012)


@asset("hay_bale_1", "Hay", *solid_size("HayBale_1"), PROP_PPU)
def hay_bale_1(c):
    bales(c, 1)


@asset("hay_bale_2", "Hay", *solid_size("HayBale_2"), PROP_PPU)
def hay_bale_2(c):
    bales(c, 2)


@asset("hay_bale_3", "Hay", *solid_size("HayBale_3"), PROP_PPU)
def hay_bale_3(c):
    bales(c, 3)


@asset("hay_stack", "Hay", *solid_size("HayStack"), PROP_PPU)
def hay_stack(c):
    bales(c, 4)


@asset("shed", "Hay", *solid_size("Shed"), WALL_PPU)
def shed(c):
    """The tool shed: planks, a door, a lit window, a flat tin roof, a fork against the wall."""
    w, h = c.w, c.h
    c.rect(0.0, 0.0, w, h - 0.2, fill=WOOD, line=INK, width=0.02)
    for k in range(1, 12):
        x = w * k / 12
        c.line([(x, 0.02), (x, h - 0.22)], colour=WOOD_DARK, width=0.014)
    c.rect(-0.05, h - 0.22, w + 0.05, h, fill=IRON_LIGHT, line=INK, width=0.016)
    for k in range(9):
        x = w * (k + 0.5) / 9
        c.line([(x, h - 0.2), (x, h - 0.02)], colour=IRON, width=0.012)
    c.rect(0.6, 0.0, 1.6, 2.2, fill=WOOD_DARK, line=INK, width=0.016)
    c.line([(0.65, 0.15), (1.55, 2.05)], colour=mix(WOOD_DARK, INK, 0.3), width=0.03)
    c.ellipse(1.42, 1.05, 1.52, 1.15, fill="#D9A441", line=None)
    c.rect(2.4, 1.3, 3.5, 2.3, fill=WARM, line=INK, width=0.016)
    c.line([(2.95, 1.3), (2.95, 2.3)], colour=WOOD_DARK, width=0.03)
    c.line([(2.4, 1.8), (3.5, 1.8)], colour=WOOD_DARK, width=0.03)
    c.line([(w - 0.5, 0.0), (w - 0.2, 2.4)], colour=WOOD_LIGHT, width=0.04)
    for k in (-1, 0, 1):
        c.line([(w - 0.2 + k * 0.08, 2.35), (w - 0.18 + k * 0.1, 2.85)], colour=IRON_LIGHT, width=0.02)


HIVE = layout.HIVE
BEES = hazard("Bees")


@asset("hive", "Hay", 1.0, HIVE["y1"] - HIVE["y0"], PROP_PPU)
def hive(c):
    """A straw skep on its board: a dome of coiled straw, the dark doorway at the bottom."""
    w, h = c.w, c.h
    a, cy, b = w / 2 - 0.08, 0.1, h - 0.12
    c.ellipse(w / 2 - a, cy - b, w / 2 + a, cy + b, fill=HAY, line=INK, width=0.016)
    for k in range(1, 5):
        y = cy + b * k / 5
        half = a * math.sqrt(max(0.0, 1 - ((y - cy) / b) ** 2)) - 0.02
        c.line([(w / 2 - half, y), (w / 2 + half, y)], colour=HAY_DARK, width=0.016)
    c.rect(0.0, 0.0, w, 0.1, fill=WOOD, line=INK, width=0.012)
    c.ellipse(w / 2 - 0.1, 0.1, w / 2 + 0.1, 0.26, fill=INK, line=None)
    c.cut(w / 2 - 0.1, 0.1, w / 2 + 0.1, 0.18, fill=INK)


@asset("hive_post", "Hay", 0.16, HIVE["y0"], PROP_PPU)
def hive_post(c):
    c.rect(0.02, 0, c.w - 0.02, c.h, fill=WOOD_DARK, line=INK, width=0.012)


def bee(c, x, y, s=1.0):
    c.ellipse(x - 0.05 * s, y + 0.01 * s, x + 0.0, y + 0.07 * s, fill=(240, 245, 255, 200), line=None)
    c.ellipse(x - 0.06 * s, y - 0.035 * s, x + 0.06 * s, y + 0.035 * s, fill=PEPPER_YELLOW, line=INK, width=0.008)
    c.line([(x - 0.01 * s, y - 0.03 * s), (x - 0.01 * s, y + 0.03 * s)], colour=INK, width=0.014)


@asset("bees_stream", "Hazards", BEES["x1"] - BEES["x0"] + 0.3, BEES["y1"] - BEES["y0"], PROP_PPU)
def bees_stream(c):
    """The bees pouring down from the hive to the clover: a buzzing column."""
    w, h = c.w, c.h
    c.poly([(w / 2 - 0.12, h), (w / 2 + 0.12, h), (w - 0.05, 0.0), (0.05, 0.0)], fill=(232, 174, 46, 50), line=None)
    rng = random.Random(13)
    for _ in range(34):
        y = rng.uniform(0.08, h - 0.05)
        spread = 0.12 + (h - y) / h * (w / 2 - 0.18)
        bee(c, w / 2 + rng.uniform(-spread, spread), y, rng.uniform(0.8, 1.15))


@asset("bees_gather", "Hazards", 1.0, 0.5, PROP_PPU)
def bees_gather(c):
    """The tell: bees crowding the hive's doorway."""
    rng = random.Random(21)
    for _ in range(12):
        bee(c, rng.uniform(0.15, c.w - 0.15), rng.uniform(0.1, c.h - 0.08), rng.uniform(0.8, 1.1))


@asset("clover", "Hay", 1.4, 0.35, PROP_PPU)
def clover(c):
    rng = random.Random(2)
    for _ in range(10):
        x = rng.uniform(0.1, c.w - 0.1)
        c.ellipse(x - 0.07, 0.0, x + 0.07, 0.12, fill=GRASS, line=INK, width=0.008)
    for _ in range(7):
        x, y = rng.uniform(0.12, c.w - 0.12), rng.uniform(0.15, 0.26)
        c.line([(x, 0.05), (x, y)], colour=GRASS_DARK, width=0.014)
        c.ellipse(x - 0.05, y - 0.03, x + 0.05, y + 0.07, fill="#E7B7D0", line=INK, width=0.008)


# --- Home ---------------------------------------------------------------------------------------
@asset("scarecrow", "Home", 2.4, 5.4, WALL_PPU)
def scarecrow(c):
    """The scarecrow over the last of the field: a post, a crossbar in an old shirt, a sack
    head under a straw hat. Behind the playfield."""
    w, h = c.w, c.h
    c.rect(w / 2 - 0.07, 0.0, w / 2 + 0.07, h - 0.9, fill=WOOD_DARK, line=INK, width=0.014)
    c.rect(0.1, 3.5, w - 0.1, 3.62, fill=WOOD_DARK, line=INK, width=0.012)
    c.poly([(0.15, 3.65), (w - 0.15, 3.65), (w - 0.35, 3.2), (w / 2 + 0.45, 3.2), (w / 2 + 0.4, 2.0),
            (w / 2 - 0.4, 2.0), (w / 2 - 0.45, 3.2), (0.35, 3.2)], fill="#5873A0", line=INK, width=0.016)
    for x in (0.25, w - 0.3):
        for k in (-1, 0, 1):
            c.line([(x, 3.25), (x + k * 0.08, 3.05)], colour=HAY, width=0.02)
    c.rect(w / 2 - 0.3, 2.4, w / 2 + 0.3, 2.6, fill=PAPRIKA, line=INK, width=0.01)
    c.ellipse(w / 2 - 0.38, 3.6, w / 2 + 0.38, 4.5, fill="#D8C39A", line=INK, width=0.016)
    c.ellipse(w / 2 - 0.2, 4.08, w / 2 - 0.1, 4.18, fill=INK, line=None)
    c.ellipse(w / 2 + 0.1, 4.08, w / 2 + 0.2, 4.18, fill=INK, line=None)
    c.line([(w / 2 - 0.18, 3.88), (w / 2, 3.82), (w / 2 + 0.18, 3.88)], colour=INK, width=0.014)
    c.ellipse(w / 2 - 0.75, 4.38, w / 2 + 0.75, 4.62, fill=HAY, line=INK, width=0.016)
    c.poly([(w / 2 - 0.4, 4.5), (w / 2 - 0.3, 5.1), (w / 2 + 0.3, 5.1), (w / 2 + 0.4, 4.5)], fill=HAY, line=INK,
           width=0.016)
    c.rect(w / 2 - 0.36, 4.55, w / 2 + 0.36, 4.68, fill=PAPRIKA, line=None)


PLANT = layout.MOTHER_PLANT


@asset("mother_plant", "Home", PLANT["x1"] - PLANT["x0"], PLANT["y1"] - PLANT["y0"], WALL_PPU)
def mother_plant(c):
    """The Pepper's own plant: a bushy pepper plant tied to its cane, heavy with red peppers,
    the low sun behind it."""
    w, h = c.w, c.h
    c.rect(w / 2 + 0.25, 0.0, w / 2 + 0.33, h - 0.3, fill=WOOD_LIGHT, line=INK, width=0.01)
    c.line([(w / 2, 0.0), (w / 2 - 0.05, 1.2), (w / 2 + 0.1, 2.4)], colour=LEAF_DARK, width=0.07)
    rng = random.Random(29)
    for _ in range(22):
        x = rng.uniform(0.3, w - 0.3)
        y = rng.uniform(0.9, h - 0.4)
        r = rng.uniform(0.25, 0.42) * (1 - abs(x - w / 2) / w * 0.5)
        c.ellipse(x - r, y - r * 0.6, x + r, y + r * 0.6, fill=rng.choice((LEAF, LEAF_DARK, LEAF_LIGHT)),
                  line=INK, width=0.012)
    for x, y in ((0.6, 1.6), (1.1, 1.1), (1.6, 1.8), (0.9, 2.4), (1.8, 2.7), (1.35, 3.0)):
        c.poly([(x - 0.09, y), (x + 0.09, y), (x + 0.04, y - 0.38), (x, y - 0.42), (x - 0.05, y - 0.36)],
               fill=PAPRIKA, line=INK, width=0.01)
        c.line([(x, y), (x + 0.02, y + 0.08)], colour=LEAF_DARK, width=0.02)
    for y in (0.9, 2.0):
        c.line([(w / 2 + 0.1, y), (w / 2 + 0.35, y + 0.05)], colour=HAY_LIGHT, width=0.02)


@asset("home_patch", "Home", layout.HOME_PATCH["x1"] - layout.HOME_PATCH["x0"], 0.3, PROP_PPU)
def home_patch(c):
    """The tilled soil at the plant's foot: dark and soft, a furrow down the middle."""
    w, h = c.w, c.h
    c.ellipse(0.0, -h + 0.02, w, h - 0.01, fill=SOIL_DARK, line=INK, width=0.014)
    c.line([(0.4, h * 0.45), (w - 0.4, h * 0.45)], colour=mix(SOIL_DARK, INK, 0.4), width=0.02)
    rng = random.Random(6)
    for _ in range(14):
        x, y = rng.uniform(0.15, w - 0.15), rng.uniform(0.04, h - 0.1)
        c.ellipse(x, y, x + 0.05, y + 0.035, fill=SOIL, line=None)


@asset("sprout", "Home", 0.4, 0.5, PROP_PPU)
def sprout(c):
    w, h = c.w, c.h
    c.line([(w / 2, 0.0), (w / 2, h - 0.15)], colour=PEPPER_GREEN, width=0.03)
    c.ellipse(w / 2 - 0.18, h - 0.2, w / 2, h - 0.06, fill=GRASS_LIGHT, line=INK, width=0.01)
    c.ellipse(w / 2, h - 0.17, w / 2 + 0.18, h - 0.02, fill=GRASS_LIGHT, line=INK, width=0.01)


# --- The apples ---------------------------------------------------------------------------------
@asset("apple", "Hazards", 0.36, 0.48, PROP_PPU)
def apple(c):
    """An apple on its stalk, hanging from the branch."""
    w, h = c.w, c.h
    c.line([(w / 2, h - 0.12), (w / 2 + 0.02, h)], colour=BARK_DARK, width=0.02)
    c.ellipse(w / 2, h - 0.12, w / 2 + 0.14, h - 0.04, fill=LEAF, line=INK, width=0.008)
    c.ellipse(0.0, 0.0, w, h - 0.1, fill=APPLE, line=INK, width=0.014)
    c.ellipse(0.06, h * 0.45, 0.14, h * 0.6, fill=(255, 255, 255, 120), line=None)


@asset("apple_fall", "Hazards", 0.4, 1.6, PROP_PPU)
def apple_fall(c):
    """The apple falling: low down, with the streak of its drop above it."""
    w, h = c.w, c.h
    for x in (0.1, w / 2, w - 0.1):
        c.line([(x, 0.5), (x, h - 0.1)], colour=(255, 255, 255, 110), width=0.016)
    c.ellipse(0.02, 0.05, w - 0.02, 0.45, fill=APPLE, line=INK, width=0.014)


@asset("apple_bruised", "Hazards", 0.42, 0.3, PROP_PPU)
def apple_bruised(c):
    """The apple where it landed, a bruise on its side."""
    w, h = c.w, c.h
    c.ellipse(0.0, 0.0, w, h, fill=APPLE, line=INK, width=0.014)
    c.ellipse(w - 0.2, 0.06, w - 0.06, 0.18, fill=APPLE_DARK, line=None)
    c.line([(w / 2, h - 0.02), (w / 2 + 0.04, h + 0.0)], colour=BARK_DARK, width=0.02)


if __name__ == "__main__":
    PICTURES.write()
