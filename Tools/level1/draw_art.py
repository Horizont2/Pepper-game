"""
Level 1 - The Kitchen. Draws the kitchen's art into Assets/Art/Kitchen.

    python3 Tools/level1/draw_art.py

Every picture is drawn from code in the agreed look (Docs/img/level1-style-mock.png): flat
shapes, a soft dark-brown outline, a lit top edge and a shaded bottom one, the warm evening
palette. Sizes come from layout.py, so a prop is drawn at the size of the box it stands in.

Each run writes the same pixels and the same .meta files: guids come from the file's path, so
re-running changes nothing unless the drawing changed. build_scene.py reads ASSETS from here to
put each sprite on its object.

How a sprite is shown, per asset:
    stretch - drawn once at its object's size (a sliced sprite with no border, stretched)
    tile    - repeated across its object (tiled draw mode), for counters, walls, water
    slice   - nine-sliced: the border keeps its thickness, the middle stretches (frames, bars)
"""

import hashlib
import math
import os
import random
import sys

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:     # build_scene.py reads the asset list only, which needs no drawing
    Image = ImageChops = ImageDraw = ImageFilter = None

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import layout  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = "Assets/Art/Kitchen"

SS = 4                  # supersampling: drawn four times larger, then scaled down smoothly
PROP_PPU = 256          # props: crisp, they sit in front
WALL_PPU = 128          # the room and the back wall: big, and further back

# --- Palette (section 3 of the design document) -------------------------------------------
INK = "#3B2A22"
CREAM, TILE, GROUT = "#ECDCC0", "#F4EAD6", "#C9B495"
SAGE, SAGE_DARK, SAGE_LIGHT = "#8EA88A", "#71896D", "#A9C0A4"
OAK, OAK_DARK, OAK_LIGHT = "#C28452", "#9C6338", "#D9A06C"
COPPER, COPPER_LIGHT = "#C6683A", "#E08A5A"
PAPRIKA, TURMERIC, HERB, CINNAMON = "#D4362A", "#E8AE2E", "#769652", "#9A5530"
ENAMEL, ENAMEL_SHADE = "#F3EDE2", "#DCD3C3"
STEEL, STEEL_DARK, STEEL_LIGHT = "#C9D1D9", "#8E99A3", "#EEF2F5"
WHITE_WOOD = "#F6F0E4"
WATER = "#7FB8E0"


def hex_rgba(c, a=255):
    if isinstance(c, tuple):
        return c if len(c) == 4 else (*c, a)
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def mix(a, b, t):
    a, b = hex_rgba(a), hex_rgba(b)
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(4))


# --- A canvas measured in world units -----------------------------------------------------
def pixel_size(w, h, ppu):
    """A texture's size in pixels: rounded up to a multiple of four, so block compression
    takes every texture."""
    return (max(4, int(math.ceil(w * ppu / 4.0 - 1e-9)) * 4),
            max(4, int(math.ceil(h * ppu / 4.0 - 1e-9)) * 4))


def natural_size(a):
    """How big an asset's sprite is in world units, as Unity imports it."""
    pw, ph = pixel_size(a["w"], a["h"], a["ppu"])
    return pw / a["ppu"], ph / a["ppu"]


class Canvas:
    """Drawn in world units with y up, like the scene."""

    def __init__(self, w, h, ppu):
        self.w, self.h, self.ppu = w, h, ppu
        self.pw, self.ph = pixel_size(w, h, ppu)
        self.kx, self.ky = self.pw * SS / w, self.ph * SS / h
        self.img = Image.new("RGBA", (self.pw * SS, self.ph * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def p(self, x, y):
        return (x * self.kx, (self.h - y) * self.ky)

    def box(self, x0, y0, x1, y1):
        a, b = self.p(x0, y1), self.p(x1, y0)
        return [a[0], a[1], b[0] - 1, b[1] - 1]

    def px(self, units):
        return max(1, int(round(units * self.kx)))

    def paint(self, fn, *colours):
        """Run an ImageDraw call. ImageDraw replaces pixels rather than blending them, so a
        see-through colour is painted on a layer of its own and laid over what is there."""
        if all(c is None or c[3] == 255 for c in colours):
            fn(self.d)
            return
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        fn(ImageDraw.Draw(layer))
        self.img = Image.alpha_composite(self.img, layer)
        self.d = ImageDraw.Draw(self.img)

    def rect(self, x0, y0, x1, y1, fill=None, line=INK, width=0.014, r=0.0):
        fill, line = (hex_rgba(fill) if fill else None), (hex_rgba(line) if line else None)
        self.paint(lambda d: d.rounded_rectangle(self.box(x0, y0, x1, y1), radius=self.px(r) if r else 0,
                                                 fill=fill, outline=line, width=self.px(width) if line else 0),
                   fill, line)

    def ellipse(self, x0, y0, x1, y1, fill=None, line=INK, width=0.014):
        fill, line = (hex_rgba(fill) if fill else None), (hex_rgba(line) if line else None)
        self.paint(lambda d: d.ellipse(self.box(x0, y0, x1, y1), fill=fill, outline=line,
                                       width=self.px(width) if line else 0), fill, line)

    def poly(self, pts, fill=None, line=INK, width=0.014):
        fill, line = (hex_rgba(fill) if fill else None), (hex_rgba(line) if line else None)
        self.paint(lambda d: d.polygon([self.p(x, y) for x, y in pts], fill=fill, outline=line,
                                       width=self.px(width) if line else 0), fill, line)

    def line(self, pts, colour=INK, width=0.014):
        colour = hex_rgba(colour)
        self.paint(lambda d: d.line([self.p(x, y) for x, y in pts], fill=colour, width=self.px(width),
                                    joint="curve"), colour)

    def cut(self, x0, y0, x1, y1, fill=(0, 0, 0, 0)):
        """Replace what is there: a hole, or see-through glass in an opaque frame."""
        self.d.rectangle(self.box(x0, y0, x1, y1), fill=hex_rgba(fill))

    def gradient(self, x0, y0, x1, y1, top, bottom, mask_shape=None):
        """A vertical gradient over a box, clipped to the box or to a drawn mask."""
        b = [int(v) for v in self.box(x0, y0, x1, y1)]
        h = max(1, b[3] - b[1] + 1)
        grad = Image.new("RGBA", (max(1, b[2] - b[0] + 1), h))
        gd = ImageDraw.Draw(grad)
        for i in range(h):
            gd.line([(0, i), (grad.width, i)], fill=mix(top, bottom, i / max(1, h - 1)))
        mask = Image.new("L", self.img.size, 0)
        md = ImageDraw.Draw(mask)
        if mask_shape is None:
            md.rectangle(b, fill=255)
        else:
            mask_shape(md, self)
        full = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        full.paste(grad, (b[0], b[1]))
        full.putalpha(ImageChops.multiply(full.getchannel("A"), mask))
        self.img = Image.alpha_composite(self.img, full)
        self.d = ImageDraw.Draw(self.img)

    def soften(self, radius_units):
        self.img = self.img.filter(ImageFilter.GaussianBlur(self.px(radius_units)))
        self.d = ImageDraw.Draw(self.img)

    def result(self):
        return self.img.resize((self.pw, self.ph), Image.LANCZOS)


# --- The asset list -----------------------------------------------------------------------
ASSETS = {}


def asset(name, folder, w, h, ppu, mode="stretch", border=0.0):
    """Register a drawing. border is in world units, for sliced sprites."""
    def wrap(fn):
        ASSETS[name] = dict(name=name, path=f"{ROOT}/{folder}/{name}.png", w=w, h=h, ppu=ppu,
                            mode=mode, border=border, draw=fn)
        return fn
    return wrap


def guid_for(path):
    return hashlib.md5(("pepper-kitchen-art:" + path).encode()).hexdigest()


def solid_size(name):
    s = layout.solid(name)
    return s[2] - s[1], s[4] - s[3]


def hazard(name):
    return next(h for h in layout.HAZARDS if h["name"] == name)


# --- Generic pieces -----------------------------------------------------------------------
@asset("plain", "Room", 0.25, 0.25, 64)
def plain(c):
    """Flat white, tinted in the scene: the wall behind everything."""
    c.rect(0, 0, c.w, c.h, fill="#FFFFFF", line=None)


@asset("panel", "Room", 0.5, 0.5, 128, mode="slice", border=0.1)
def panel(c):
    """A clean outlined box, tinted in the scene: mullions, bars, anything plain."""
    c.rect(0.01, 0.01, c.w - 0.01, c.h - 0.01, fill="#FFFFFF", line=INK, width=0.016, r=0.03)
    c.line([(0.05, c.h - 0.04), (c.w - 0.05, c.h - 0.04)], colour="#FFFFFF", width=0.02)


@asset("chrome_bar", "Room", 0.25, 0.25, 256, mode="slice", border=0.0625)
def chrome_bar(c):
    """Nine-sliced to any length, so the middle is one flat colour: it is stretched a lot."""
    c.rect(0.005, 0.005, c.w - 0.005, c.h - 0.005, fill=STEEL, line=INK, width=0.014, r=0.05)


# --- The back wall ------------------------------------------------------------------------
@asset("wall_tiles", "Wall", 2.0, 1.0, WALL_PPU, mode="tile")
def wall_tiles(c):
    """Subway tiles, half a unit by a quarter, every other row offset by half a tile."""
    rng = random.Random(7)
    c.rect(0, 0, c.w, c.h, fill=GROUT, line=None)
    tints = [TILE, TILE, TILE, "#F7EEDD", "#F1E6CF", "#F5E9DA", "#EEF0DE"]
    tw, th, gap = 0.5, 0.25, 0.02
    for row in range(4):
        y0 = row * th
        off = (tw / 2) if row % 2 else 0
        for col in range(-1, 5):
            x0 = col * tw + off
            fill = rng.choice(tints)
            for shift in (0, c.w, -c.w):   # wrap the tile across the seam so the pattern repeats
                a, b = x0 + gap / 2 + shift, x0 + tw - gap / 2 + shift
                if b < 0 or a > c.w:
                    continue
                c.rect(a, y0 + gap / 2, b, y0 + th - gap / 2, fill=fill, line=mix(GROUT, INK, 0.25), width=0.008, r=0.025)
                c.line([(a + 0.04, y0 + th - gap / 2 - 0.035), (b - 0.06, y0 + th - gap / 2 - 0.035)],
                       colour="#FFFBF2", width=0.012)


@asset("upper_cabinets", "Wall", 2.5, 1.9, WALL_PPU, mode="tile")
def upper_cabinets(c):
    c.rect(0, 0, c.w, c.h, fill=SAGE_DARK, line=None)
    for i, (x0, x1) in enumerate(((0.04, 1.23), (1.27, 2.46))):
        c.rect(x0, 0.06, x1, c.h - 0.02, fill=SAGE, line=INK, width=0.016, r=0.04)
        c.rect(x0 + 0.1, 0.18, x1 - 0.1, c.h - 0.14, fill=None, line=mix(SAGE, INK, 0.45), width=0.012, r=0.03)
        c.line([(x0 + 0.13, 0.24), (x0 + 0.13, c.h - 0.2)], colour=SAGE_LIGHT, width=0.016)
        kx = x1 - 0.18 if i == 0 else x0 + 0.18
        c.ellipse(kx - 0.05, 0.3, kx + 0.05, 0.4, fill=COPPER, line=INK, width=0.01)
        c.ellipse(kx - 0.025, 0.36, kx + 0.005, 0.385, fill=COPPER_LIGHT, line=None)


@asset("cabinet_shadow", "Wall", 1.0, 0.45, 64)
def cabinet_shadow(c):
    c.gradient(0, 0, c.w, c.h, (59, 42, 34, 70), (59, 42, 34, 0))


@asset("utensil_rail", "Decor", 2.6, 1.7, PROP_PPU)
def utensil_rail(c):
    """A copper rail with a ladle, a whisk and a small pan, as in the style mock."""
    c.rect(0.0, 1.56, 2.6, 1.64, fill=COPPER, line=INK, width=0.012, r=0.03)
    for x in (0.08, 2.52):
        c.rect(x - 0.03, 1.5, x + 0.03, 1.62, fill=COPPER, line=INK, width=0.01)
    # ladle
    c.line([(0.45, 1.58), (0.45, 1.5)], width=0.012)
    c.rect(0.41, 0.42, 0.49, 1.5, fill=OAK, line=INK, width=0.012, r=0.03)
    c.ellipse(0.27, 0.12, 0.63, 0.46, fill=COPPER, line=INK, width=0.014)
    c.ellipse(0.32, 0.3, 0.42, 0.38, fill=COPPER_LIGHT, line=None)
    # whisk
    c.line([(1.05, 1.58), (1.05, 1.5)], width=0.012)
    c.rect(1.02, 1.05, 1.08, 1.5, fill=OAK, line=INK, width=0.01, r=0.02)
    for k in range(-3, 4):
        c.line([(1.05, 1.05), (1.05 + k * 0.045, 0.75), (1.05 + k * 0.03, 0.42), (1.05, 0.38)],
               colour="#B8C0C8", width=0.008)
    # pan
    c.line([(1.85, 1.58), (1.85, 1.5)], width=0.012)
    c.rect(1.81, 0.92, 1.89, 1.5, fill=CINNAMON, line=INK, width=0.012, r=0.03)
    c.ellipse(1.5, 0.2, 2.2, 0.95, fill=COPPER, line=INK, width=0.016)
    c.ellipse(1.6, 0.3, 2.1, 0.85, fill=mix(COPPER, INK, 0.25), line=None)
    c.ellipse(1.65, 0.6, 1.78, 0.74, fill=COPPER_LIGHT, line=None)


@asset("calendar", "Decor", 0.8, 1.0, PROP_PPU)
def calendar(c):
    c.line([(0.4, 0.98), (0.4, 0.92)], width=0.012)
    c.ellipse(0.37, 0.9, 0.43, 0.96, fill=COPPER, line=INK, width=0.008)
    c.rect(0.04, 0.02, 0.76, 0.9, fill="#FBF7EE", line=INK, width=0.014, r=0.02)
    c.rect(0.08, 0.5, 0.72, 0.86, fill=PAPRIKA, line=None, r=0.01)
    c.ellipse(0.42, 0.58, 0.6, 0.76, fill=TURMERIC, line=None)      # a pepper on the month's picture
    c.poly([(0.08, 0.5), (0.3, 0.68), (0.46, 0.56), (0.72, 0.74), (0.72, 0.5)], fill=HERB, line=None)
    for row in range(4):
        for col in range(6):
            x, y = 0.12 + col * 0.1, 0.4 - row * 0.09
            c.rect(x, y, x + 0.06, y + 0.05, fill=mix(GROUT, "#FFFFFF", 0.3), line=None)
    c.ellipse(0.3, 0.13, 0.4, 0.21, fill=None, line=PAPRIKA, width=0.012)


@asset("clock_face", "Decor", 0.62, 0.62, PROP_PPU)
def clock_face(c):
    c.ellipse(0.01, 0.01, 0.61, 0.61, fill=OAK_DARK, line=INK, width=0.016)
    c.ellipse(0.06, 0.06, 0.56, 0.56, fill="#FBF7EE", line=INK, width=0.01)
    for k in range(12):
        a = k * math.pi / 6
        r0, r1 = 0.2, 0.235 if k % 3 else 0.2
        c.line([(0.31 + math.cos(a) * 0.17, 0.31 + math.sin(a) * 0.17),
                (0.31 + math.cos(a) * 0.22, 0.31 + math.sin(a) * 0.22)], width=0.012 if k % 3 else 0.02)
    c.line([(0.31, 0.31), (0.31, 0.47)], width=0.018)                # ten to seven
    c.line([(0.31, 0.31), (0.22, 0.25)], width=0.022)
    c.ellipse(0.29, 0.29, 0.33, 0.33, fill=PAPRIKA, line=None)


@asset("bracket", "Decor", 0.22, 0.3, PROP_PPU)
def bracket(c):
    c.poly([(0.02, 0.29), (0.2, 0.29), (0.2, 0.25), (0.06, 0.02), (0.02, 0.02)], fill=OAK_DARK, line=INK, width=0.012)


# --- The room -----------------------------------------------------------------------------
@asset("counter_front", "Room", 2.0, 1.9, WALL_PPU, mode="tile")
def counter_front(c):
    c.rect(0, 0, c.w, c.h, fill=OAK_DARK, line=None)
    c.rect(0, 0, c.w, 0.12, fill=mix(OAK_DARK, INK, 0.35), line=None)                  # toe kick
    c.rect(0.03, 1.32, 0.97, 1.86, fill=OAK, line=INK, width=0.016, r=0.04)            # drawers
    c.rect(1.03, 1.32, 1.97, 1.86, fill=OAK, line=INK, width=0.016, r=0.04)
    for x0 in (0.03, 1.03):
        c.rect(x0 + 0.1, 1.42, x0 + 0.84, 1.76, fill=None, line=mix(OAK, INK, 0.4), width=0.012, r=0.03)
        c.rect(x0 + 0.34, 1.56, x0 + 0.6, 1.62, fill=COPPER, line=INK, width=0.01, r=0.02)
    c.rect(0.03, 0.16, 0.97, 1.27, fill=OAK, line=INK, width=0.016, r=0.04)            # doors
    c.rect(1.03, 0.16, 1.97, 1.27, fill=OAK, line=INK, width=0.016, r=0.04)
    for x0, knob in ((0.03, 0.82), (1.03, 0.15)):
        c.rect(x0 + 0.1, 0.26, x0 + 0.84, 1.17, fill=None, line=mix(OAK, INK, 0.4), width=0.012, r=0.03)
        c.line([(x0 + 0.13, 0.32), (x0 + 0.13, 1.11)], colour=OAK_LIGHT, width=0.016)
        c.ellipse(x0 + knob - 0.045, 1.05, x0 + knob + 0.045, 1.14, fill=COPPER, line=INK, width=0.01)


@asset("counter_top", "Room", 2.0, 0.12, PROP_PPU, mode="tile")
def counter_top(c):
    c.rect(0, 0, c.w, c.h, fill=OAK, line=None)
    c.rect(0, c.h - 0.03, c.w, c.h, fill=OAK_LIGHT, line=None)
    c.rect(0, 0, c.w, 0.02, fill=INK, line=None)
    c.line([(0.2, 0.06), (0.8, 0.065), (1.3, 0.055)], colour=OAK_DARK, width=0.006)


@asset("stove_front", "Room", solid_size("Stove")[0] / 3, 1.9, WALL_PPU, mode="tile")
def stove_front(c):
    """One of the three ovens under the long hob: knobs, the handle, the oven window."""
    w = c.w
    c.rect(0, 0, w, c.h, fill=ENAMEL_SHADE, line=None)
    c.rect(0.03, 0.12, w - 0.03, 1.86, fill=ENAMEL, line=INK, width=0.016, r=0.05)
    c.rect(0.03, 0, w - 0.03, 0.12, fill=mix(ENAMEL_SHADE, INK, 0.4), line=None)
    c.rect(0.1, 1.5, w - 0.1, 1.8, fill="#E7DFD0", line=mix(ENAMEL, INK, 0.4), width=0.01, r=0.03)  # knob strip
    for k in range(4):
        x = w * (0.2 + k * 0.2)
        c.ellipse(x - 0.1, 1.55, x + 0.1, 1.75, fill="#3D3A38", line=INK, width=0.01)
        c.line([(x, 1.65), (x + 0.05, 1.72)], colour="#E7DFD0", width=0.014)
    c.rect(0.35, 1.3, w - 0.35, 1.4, fill=STEEL, line=INK, width=0.012, r=0.04)              # door handle
    c.rect(0.35, 0.3, w - 0.35, 1.18, fill="#4A4542", line=INK, width=0.016, r=0.06)        # oven window
    c.rect(0.45, 0.4, w - 0.45, 1.08, fill="#2F2B29", line=None, r=0.05)
    c.poly([(0.6, 1.0), (1.0, 1.0), (0.7, 0.48), (0.5, 0.48)], fill=(255, 255, 255, 40), line=None)
    c.rect(w * 0.32, 0.55, w * 0.68, 0.75, fill=(232, 120, 60, 90), line=None, r=0.08)      # the oven's glow


@asset("stove_top", "Room", 2.0, 0.12, PROP_PPU, mode="tile")
def stove_top(c):
    c.rect(0, 0, c.w, c.h, fill="#4A4542", line=None)
    c.rect(0, c.h - 0.03, c.w, c.h, fill="#6B6560", line=None)
    c.rect(0, 0, c.w, 0.02, fill=INK, line=None)


@asset("steel", "Room", 1.0, 1.0, WALL_PPU, mode="tile")
def steel(c):
    c.rect(0, 0, c.w, c.h, fill="#B3BCC4", line=None)
    rng = random.Random(3)
    for _ in range(40):
        x = rng.uniform(0, c.w)
        c.line([(x, 0), (x, c.h)], colour=rng.choice(("#BEC6CD", "#A8B1B9", "#C4CBD2")), width=0.006)


@asset("enamel_side", "Room", 1.0, 1.0, WALL_PPU, mode="tile")
def enamel_side(c):
    c.rect(0, 0, c.w, c.h, fill=ENAMEL, line=None)
    c.rect(0.7, 0, c.w, c.h, fill=ENAMEL_SHADE, line=None)
    c.line([(0.12, 0), (0.12, c.h)], colour="#FFFFFF", width=0.03)
    c.line([(c.w - 0.01, 0), (c.w - 0.01, c.h)], colour=INK, width=0.02)
    c.line([(0.01, 0), (0.01, c.h)], colour=INK, width=0.02)


@asset("sill", "Room", *solid_size("Sill"), WALL_PPU)
def sill(c):
    c.rect(0, 0, c.w, c.h, fill=OAK_DARK, line=None)
    c.rect(0.02, 0.08, c.w - 0.02, c.h - 0.16, fill=WHITE_WOOD, line=INK, width=0.016, r=0.03)
    c.rect(0.1, 0.18, c.w - 0.1, c.h - 0.26, fill=None, line=mix(WHITE_WOOD, INK, 0.3), width=0.01, r=0.03)
    c.rect(0, c.h - 0.16, c.w, c.h, fill=WHITE_WOOD, line=INK, width=0.016, r=0.02)      # the ledge


# --- The window ---------------------------------------------------------------------------
@asset("window_view", "Window", layout.WINDOW["x1"] - layout.WINDOW["x0"],
       layout.WINDOW["y1"] - layout.WINDOW["y0"], WALL_PPU)
def window_view(c):
    """The garden at sunset, seen through the window from the start: the goal on the horizon."""
    c.gradient(0, 0, c.w, c.h, "#A9C7D8", "#F6C9A0")
    c.ellipse(c.w * 0.62, c.h * 0.32, c.w * 0.62 + 1.1, c.h * 0.32 + 1.1, fill="#FBE8B0", line=None)
    c.poly([(0, 0), (0, 1.3), (0.9, 1.55), (1.9, 1.45), (2.8, 1.1), (2.8, 0)], fill="#9DB591", line=None)
    c.poly([(1.6, 0), (2.4, 1.0), (3.4, 1.35), (4.4, 1.2), (c.w, 0.95), (c.w, 0)], fill="#7E9E73", line=None)
    for x, h in ((0.5, 0.55), (0.75, 0.7), (4.3, 0.6)):
        c.ellipse(x - 0.2, 1.25, x + 0.2, 1.25 + h, fill="#6D8C63", line=None)
    c.rect(0, 0, c.w, 0.35, fill="#6F915F", line=None)


WIN = layout.WINDOW
SILL_TOP = layout.solid("Sill")[4]


@asset("window_frame", "Window", WIN["x1"] - WIN["x0"] + 0.4, WIN["y1"] + 0.2 - SILL_TOP, WALL_PPU)
def window_frame(c):
    """The frame round the opening, drawn whole at its size, with the opening left empty.
    Its bottom rail is what the exit's hop lands on."""
    side, bottom = 0.2, WIN["y0"] - SILL_TOP
    c.rect(0.0, 0.0, c.w, c.h, fill=WHITE_WOOD, line=INK, width=0.018, r=0.03)
    c.cut(side, bottom, c.w - side, c.h - side)
    c.rect(side - 0.012, bottom - 0.012, c.w - side + 0.012, c.h - side + 0.012, fill=None, line=INK, width=0.018)
    c.line([(0.06, c.h - 0.06), (c.w - 0.06, c.h - 0.06)], colour="#FFFFFF", width=0.024)    # lit top
    c.line([(0.06, bottom - 0.06), (c.w - 0.06, bottom - 0.06)], colour="#FFFFFF", width=0.02)
    for x, y in ((0.1, c.h * 0.3), (c.w - 0.1, c.h * 0.62)):                                  # paint chips
        c.ellipse(x - 0.03, y - 0.02, x + 0.03, y + 0.02, fill=mix(WHITE_WOOD, OAK, 0.5), line=None)


@asset("sash", "Window", (WIN["x1"] - WIN["x0"]) / 2, WIN["y1"] - WIN["y0"], WALL_PPU)
def sash(c):
    """One of the two sashes, hinged on its left edge: shut, the pair is the window; open,
    each is squeezed to a sliver against the frame. The glass is see-through."""
    w, h, rail = c.w, c.h, 0.14
    c.rect(0.0, 0.0, w, h, fill=WHITE_WOOD, line=INK, width=0.016, r=0.02)
    c.cut(rail, rail, w - rail, h - rail, fill=(196, 222, 236, 90))
    for x0, wide in ((0.5, 0.35), (1.05, 0.12), (1.7, 0.22)):                                # reflections
        c.poly([(x0 + 0.7, h - rail), (x0 + 0.7 + wide, h - rail), (x0 + wide - 0.2, rail), (x0 - 0.2, rail)],
               fill=(255, 255, 255, 55), line=None)
    c.rect(rail, rail, w - rail, h - rail, fill=None, line=INK, width=0.012)
    c.rect(rail, h / 2 - 0.05, w - rail, h / 2 + 0.05, fill=WHITE_WOOD, line=INK, width=0.012)  # glazing bar
    c.rect(w - rail - 0.02, h / 2 - 0.3, w - rail + 0.06, h / 2 - 0.1, fill=COPPER, line=INK, width=0.01, r=0.02)


# --- Props --------------------------------------------------------------------------------
@asset("cutting_board", "Props", *solid_size("CuttingBoard"), PROP_PPU)
def cutting_board(c):
    c.rect(0.01, 0.01, c.w - 0.01, c.h - 0.01, fill=OAK_LIGHT, line=INK, width=0.016, r=0.08)
    c.rect(0.04, 0.03, c.w - 0.04, 0.1, fill=OAK, line=None, r=0.03)
    for x0, x1, y in ((0.4, 2.2, 0.17), (2.8, 5.1, 0.2), (1.2, 3.4, 0.13)):
        c.line([(x0, y), (x1, y + 0.01)], colour=OAK, width=0.008)
    c.line([(0.08, c.h - 0.05), (c.w - 0.12, c.h - 0.05)], colour="#EBC394", width=0.014)


@asset("board_veg", "Props", 2.2, 0.32, PROP_PPU)
def board_veg(c):
    """What the knife has been doing: pepper rings and a half pepper on the board."""
    for x in (0.15, 0.5, 0.82):
        c.ellipse(x, 0.0, x + 0.3, 0.14, fill=PAPRIKA, line=INK, width=0.012)
        c.ellipse(x + 0.06, 0.03, x + 0.24, 0.11, fill="#F5E0C8", line=None)
    c.poly([(1.25, 0.0), (1.25, 0.24), (1.45, 0.3), (1.75, 0.3), (1.95, 0.22), (2.0, 0.0)], fill=PAPRIKA, line=INK, width=0.014)
    c.rect(1.32, 0.04, 1.92, 0.2, fill="#F5E0C8", line=None, r=0.05)
    for x in (1.45, 1.6, 1.75):
        c.ellipse(x, 0.08, x + 0.05, 0.13, fill="#EBD8A8", line=None)
    c.rect(1.18, 0.12, 1.26, 0.18, fill=HERB, line=INK, width=0.008)


def jar(c, contents, lid=CINNAMON):
    w, h = c.w, c.h
    lid_h = min(0.22, h * 0.18)
    body_top = h - lid_h
    c.rect(0.06, 0.01, w - 0.06, body_top + 0.02, fill=(226, 238, 240, 255), line=INK, width=0.016, r=0.1)
    fill_top = 0.04 + (body_top - 0.1) * 0.72
    c.rect(0.1, 0.05, w - 0.1, fill_top, fill=contents, line=None, r=0.07)
    c.rect(0.1, fill_top - 0.04, w - 0.1, fill_top, fill=mix(contents, "#FFFFFF", 0.25), line=None)
    label_y = min(fill_top - 0.08, body_top * 0.55)
    c.rect(0.2, label_y - 0.2, w - 0.2, label_y, fill="#FBF7EE", line=INK, width=0.01, r=0.02)
    c.line([(0.28, label_y - 0.1), (w - 0.28, label_y - 0.1)], colour=contents, width=0.02)
    c.line([(0.14, 0.12), (0.14, body_top - 0.08)], colour="#FFFFFF", width=0.02)
    c.rect(0.1, body_top - 0.01, w - 0.1, h - 0.01, fill=lid, line=INK, width=0.016, r=0.04)
    c.line([(0.15, h - 0.05), (w - 0.15, h - 0.05)], colour=mix(lid, "#FFFFFF", 0.3), width=0.014)


@asset("jar_paprika", "Props", *solid_size("Jar_Paprika"), PROP_PPU)
def jar_paprika(c):
    jar(c, PAPRIKA)


@asset("jar_turmeric", "Props", *solid_size("Jar_Turmeric"), PROP_PPU)
def jar_turmeric(c):
    jar(c, TURMERIC)


@asset("jar_herbs", "Props", *solid_size("Jar_Herbs"), PROP_PPU)
def jar_herbs(c):
    jar(c, HERB)


@asset("salt_shaker", "Props", *solid_size("SaltShaker"), PROP_PPU)
def salt_shaker(c):
    w, h = c.w, c.h
    c.rect(0.02, 0.01, w - 0.02, h - 0.16, fill="#FBF9F4", line=INK, width=0.014, r=0.06)
    c.rect(0.04, h - 0.18, w - 0.04, h - 0.01, fill=STEEL, line=INK, width=0.014, r=0.08)
    for x in (0.13, 0.2, 0.27):
        c.ellipse(x - 0.012, h - 0.07, x + 0.012, h - 0.046, fill=INK, line=None)
    c.line([(0.08, 0.08), (0.08, h - 0.24)], colour="#FFFFFF", width=0.02)


@asset("sugar_bowl", "Props", *solid_size("SugarBowl"), PROP_PPU)
def sugar_bowl(c):
    w, h = c.w, c.h
    c.ellipse(w / 2 - 0.09, h - 0.12, w / 2 + 0.09, h - 0.0, fill="#FBF9F4", line=INK, width=0.012)
    c.rect(0.12, h - 0.2, w - 0.12, h - 0.08, fill="#FBF9F4", line=INK, width=0.014, r=0.05)
    c.poly([(0.05, h - 0.2), (w - 0.05, h - 0.2), (w - 0.2, 0.02), (0.2, 0.02)], fill="#FBF9F4", line=INK, width=0.016)
    c.rect(0.12, h - 0.38, w - 0.12, h - 0.3, fill="#6E9BC4", line=None)


@asset("pot", "Props", *solid_size("Pot"), PROP_PPU)
def pot(c):
    w, h = c.w, c.h
    for x0 in (0.0, w - 0.14):
        c.rect(x0, h - 0.3, x0 + 0.14, h - 0.2, fill=INK, line=None, r=0.03)
    c.rect(0.1, 0.01, w - 0.1, h - 0.08, fill=COPPER, line=INK, width=0.016, r=0.08)
    c.rect(0.06, h - 0.12, w - 0.06, h - 0.01, fill=COPPER_LIGHT, line=INK, width=0.014, r=0.03)
    c.rect(0.2, 0.12, 0.3, h - 0.2, fill=COPPER_LIGHT, line=None, r=0.03)
    c.rect(0.1, 0.01, w - 0.1, 0.12, fill=mix(COPPER, INK, 0.3), line=None, r=0.04)


def pot_body(c, lidded=True):
    w, h = c.w, c.h
    for x0 in (0.0, w - 0.14):
        c.rect(x0, h - 0.34, x0 + 0.14, h - 0.24, fill=INK, line=None, r=0.03)
    c.rect(0.1, 0.01, w - 0.1, h - 0.1, fill=STEEL, line=INK, width=0.016, r=0.08)
    c.rect(0.2, 0.12, 0.3, h - 0.22, fill=STEEL_LIGHT, line=None, r=0.03)
    c.rect(0.1, 0.01, w - 0.1, 0.12, fill=STEEL_DARK, line=None, r=0.04)
    if lidded:
        lid(c, 0.06, w - 0.06, h - 0.12)


def lid(c, x0, x1, y0):
    c.poly([(x0, y0), (x1, y0), (x1 - 0.12, y0 + 0.08), (x0 + 0.12, y0 + 0.08)], fill="#B0B9C1", line=INK, width=0.014)
    cx = (x0 + x1) / 2
    c.rect(cx - 0.08, y0 + 0.07, cx + 0.08, y0 + 0.12, fill=INK, line=None, r=0.02)


@asset("steam_pot", "Props", *solid_size("SteamPot"), PROP_PPU)
def steam_pot(c):
    pot_body(c)


@asset("lid_rattle", "Props", 1.4, 0.14, PROP_PPU)
def lid_rattle(c):
    """The lid lifting and tilting on the steam: the tell."""
    c.poly([(0.02, 0.0), (1.38, 0.05), (1.27, 0.12), (0.13, 0.08)], fill="#B0B9C1", line=INK, width=0.014)
    for x in (0.2, 0.7, 1.2):
        c.ellipse(x - 0.04, 0.0, x + 0.04, 0.05, fill=(255, 255, 255, 170), line=None)


@asset("steam", "Props", hazard("SteamPot")["x1"] - hazard("SteamPot")["x0"] + 0.1, 2.6, PROP_PPU)
def steam(c):
    rng = random.Random(11)
    for i in range(16):
        y = 0.15 + i * 0.16
        r = 0.18 + 0.12 * (i / 16)
        x = c.w / 2 + math.sin(i * 0.9) * 0.12
        a = int(200 - i * 9)
        c.ellipse(x - r, y - r * 0.8, x + r, y + r * 0.8, fill=(255, 255, 255, a), line=None)
        c.ellipse(x - r * 0.5 + rng.uniform(-0.05, 0.05), y, x + r * 0.2, y + r * 0.5, fill=(255, 255, 255, min(255, a + 40)), line=None)
    c.soften(0.03)


@asset("spice_rack", "Props", *solid_size("SpiceRack"), PROP_PPU)
def spice_rack(c):
    c.rect(0.01, 0.01, c.w - 0.01, c.h - 0.01, fill=CINNAMON, line=INK, width=0.016, r=0.04)
    c.line([(0.06, c.h - 0.06), (c.w - 0.06, c.h - 0.06)], colour="#B8703F", width=0.02)


@asset("sponge", "Props", *solid_size("Sponge"), PROP_PPU)
def sponge(c):
    w, h = c.w, c.h
    c.rect(0.01, 0.01, w - 0.01, h - 0.09, fill="#F2C94C", line=INK, width=0.016, r=0.06)
    c.rect(0.01, h - 0.11, w - 0.01, h - 0.01, fill="#5E9A4E", line=INK, width=0.014, r=0.04)
    rng = random.Random(5)
    for _ in range(18):
        x, y = rng.uniform(0.1, w - 0.1), rng.uniform(0.05, h - 0.15)
        c.ellipse(x - 0.02, y - 0.015, x + 0.02, y + 0.015, fill="#D9A92E", line=None)


@asset("bowl", "Props", *solid_size("Bowl"), PROP_PPU)
def bowl(c):
    """Dishes left upside down in the sink: a big pot, and a blue bowl on top of it."""
    w, h = c.w, c.h
    c.rect(0.01, 0.01, w - 0.01, 1.45, fill=STEEL, line=INK, width=0.016, r=0.1)
    c.rect(0.12, 0.1, 0.24, 1.35, fill=STEEL_LIGHT, line=None, r=0.04)
    c.rect(0.01, 0.01, w - 0.01, 0.16, fill=STEEL_DARK, line=INK, width=0.014, r=0.05)
    c.poly([(0.1, 1.42), (w - 0.1, 1.42), (w - 0.35, h - 0.12), (0.35, h - 0.12)], fill="#6E9BC4", line=INK, width=0.016)
    c.rect(0.55, h - 0.14, w - 0.55, h - 0.01, fill="#6E9BC4", line=INK, width=0.014, r=0.03)
    c.line([(0.32, 1.55), (0.5, h - 0.25)], colour="#A6C6E0", width=0.03)
    c.rect(0.2, 1.6, w - 0.2, 1.7, fill="#F4EAD6", line=None)


@asset("plate_stack", "Props", *solid_size("PlateStack"), PROP_PPU)
def plate_stack(c):
    w, h = c.w, c.h
    n = int(h / 0.15)
    step = h / n
    for i in range(n):
        y0 = i * step
        inset = 0.04 * (i % 2)
        c.rect(0.02 + inset, y0 + 0.005, w - 0.02 - inset, y0 + step - 0.005, fill="#FBF9F4", line=INK, width=0.012, r=0.06)
        c.line([(0.12 + inset, y0 + step * 0.5), (w - 0.12 - inset, y0 + step * 0.5)], colour="#6E9BC4", width=0.012)


@asset("soap_dish", "Props", *solid_size("SoapDish"), PROP_PPU)
def soap_dish(c):
    w, h = c.w, c.h
    c.rect(0.01, 0.01, w - 0.01, h - 0.01, fill="#A7CFC6", line=INK, width=0.014, r=0.05)
    c.line([(0.08, h - 0.04), (w - 0.08, h - 0.04)], colour="#D2EAE4", width=0.014)


@asset("tea_towel", "Props", *solid_size("TeaTowel"), PROP_PPU)
def tea_towel(c):
    w, h = c.w, c.h
    c.rect(0.01, 0.01, w - 0.01, h - 0.01, fill="#FBF5EC", line=INK, width=0.016, r=0.04)
    for k in range(1, 12):
        y = h - k * 0.26
        c.rect(0.02, y - 0.06, w - 0.02, y, fill="#C8504A", line=None)
    c.rect(0.02, h - 0.2, w - 0.02, h - 0.02, fill="#E8E0D2", line=None)        # the fold over the rail
    c.line([(0.02, h - 0.2), (w - 0.02, h - 0.2)], width=0.012)
    for x in (0.08, 0.16, 0.24, 0.32):
        c.line([(x, 0.01), (x, -0.0)], width=0.01)


@asset("oil_tin", "Props", *solid_size("OilBottle"), PROP_PPU)
def oil_tin(c):
    """A tall olive-oil tin: square, so its whole top is something to land on."""
    w, h = c.w, c.h
    c.rect(0.01, 0.01, w - 0.01, h - 0.01, fill="#6F8F3E", line=INK, width=0.016, r=0.05)
    c.rect(0.01, h - 0.12, w - 0.01, h - 0.01, fill="#B8BFC5", line=INK, width=0.014, r=0.04)
    c.rect(0.01, 0.01, w - 0.01, 0.1, fill="#B8BFC5", line=INK, width=0.014, r=0.03)
    c.rect(0.1, 0.9, w - 0.1, 2.3, fill="#F3E3B5", line=INK, width=0.014, r=0.05)
    c.ellipse(0.25, 1.35, 0.75, 1.95, fill=TURMERIC, line=INK, width=0.012)
    c.line([(0.3, 1.25), (0.5, 1.6), (0.7, 1.9)], colour=HERB, width=0.02)
    for x, y in ((0.4, 1.45), (0.56, 1.7), (0.66, 1.82)):
        c.ellipse(x - 0.05, y - 0.03, x + 0.05, y + 0.03, fill=HERB, line=None)
    c.line([(0.2, 1.05), (0.8, 1.05)], colour=CINNAMON, width=0.03)
    c.line([(0.12, 0.2), (0.12, 0.8)], colour="#8AAE55", width=0.03)
    c.line([(0.12, 2.4), (0.12, h - 0.2)], colour="#8AAE55", width=0.03)


@asset("wall_shelf", "Props", *solid_size("WallShelf"), PROP_PPU)
def wall_shelf(c):
    c.rect(0.01, 0.01, c.w - 0.01, c.h - 0.01, fill=OAK, line=INK, width=0.016, r=0.04)
    c.line([(0.06, c.h - 0.06), (c.w - 0.06, c.h - 0.06)], colour=OAK_LIGHT, width=0.02)
    c.line([(0.3, 0.16), (1.8, 0.17), (3.1, 0.15)], colour=OAK_DARK, width=0.008)


@asset("clock_ledge", "Props", *solid_size("WallClock"), PROP_PPU)
def clock_ledge(c):
    c.rect(0.01, 0.01, c.w - 0.01, c.h - 0.01, fill=OAK_DARK, line=INK, width=0.016, r=0.04)
    c.line([(0.06, c.h - 0.06), (c.w - 0.06, c.h - 0.06)], colour=OAK, width=0.02)


@asset("latch_up", "Props", solid_size("Latch")[0], solid_size("Latch")[1] - 0.1, PROP_PPU)
def latch_up(c):
    w, h = c.w, c.h
    cx = w / 2
    c.rect(cx - 0.09, 0.0, cx + 0.09, h - 0.12, fill=COPPER, line=INK, width=0.014, r=0.04)
    c.line([(cx - 0.04, 0.05), (cx - 0.04, h - 0.18)], colour=COPPER_LIGHT, width=0.02)
    c.rect(0.01, h - 0.16, w - 0.01, h - 0.01, fill=TURMERIC, line=INK, width=0.016, r=0.06)
    c.line([(0.06, h - 0.05), (w - 0.06, h - 0.05)], colour="#F6D27A", width=0.02)


@asset("latch_down", "Props", solid_size("Latch")[1] - 0.1, 0.3, PROP_PPU)
def latch_down(c):
    """The same lever lying flat, hinge on the left, for the down pose to swing."""
    w, h = c.w, c.h
    c.rect(0.0, h / 2 - 0.09, w - 0.12, h / 2 + 0.09, fill=COPPER, line=INK, width=0.014, r=0.04)
    c.rect(w - 0.16, 0.01, w - 0.01, h - 0.01, fill=TURMERIC, line=INK, width=0.016, r=0.05)


@asset("latch_base", "Props", solid_size("Latch")[0] + 0.1, 0.1, PROP_PPU)
def latch_base(c):
    c.rect(0.01, 0.0, c.w - 0.01, c.h - 0.01, fill="#5A463C", line=INK, width=0.012, r=0.03)
    for x in (0.12, c.w - 0.12):
        c.ellipse(x - 0.025, 0.025, x + 0.025, 0.075, fill=STEEL, line=None)


@asset("flowerpot", "Props", 0.8, 0.5, PROP_PPU)
def flowerpot(c):
    w, h = c.w, c.h
    c.poly([(0.06, h - 0.12), (w - 0.06, h - 0.12), (w - 0.14, 0.01), (0.14, 0.01)], fill="#B5653A", line=INK, width=0.016)
    c.rect(0.01, h - 0.14, w - 0.01, h - 0.01, fill="#C97A4C", line=INK, width=0.016, r=0.03)
    c.rect(0.06, h - 0.05, w - 0.06, h - 0.02, fill="#5A3A28", line=None)
    c.line([(0.2, 0.08), (0.17, h - 0.18)], colour="#D49067", width=0.02)


@asset("sprout", "Props", 0.6, 0.6, PROP_PPU)
def sprout(c):
    """Grows from its bottom: the stem rises out of the soil, two leaves open at the top."""
    cx = c.w / 2
    c.line([(cx, 0.0), (cx - 0.02, 0.25), (cx + 0.01, 0.48)], colour="#4F7F37", width=0.05)
    c.line([(cx, 0.0), (cx - 0.02, 0.25), (cx + 0.01, 0.48)], colour="#6FA544", width=0.03)
    c.poly([(cx, 0.44), (cx - 0.12, 0.54), (cx - 0.28, 0.5), (cx - 0.16, 0.4)], fill="#8CC152", line=INK, width=0.012)
    c.poly([(cx + 0.01, 0.46), (cx + 0.12, 0.58), (cx + 0.27, 0.56), (cx + 0.18, 0.44)], fill="#8CC152", line=INK, width=0.012)


@asset("leaf", "Window", 0.4, 0.4, WALL_PPU)
def leaf(c):
    """White, so each leaf takes the tint it is given. Shown at its natural size and scaled."""
    c.poly([(0.04, 0.2), (0.14, 0.32), (0.3, 0.34), (0.37, 0.2), (0.3, 0.07), (0.14, 0.08)],
           fill="#FFFFFF", line=INK, width=0.014)
    c.line([(0.06, 0.2), (0.33, 0.21)], colour=mix("#FFFFFF", INK, 0.35), width=0.012)


@asset("towel_rail", "Decor", 1.2, 0.12, PROP_PPU, mode="slice", border=0.06)
def towel_rail(c):
    c.rect(0.01, 0.02, c.w - 0.01, c.h - 0.02, fill=COPPER, line=INK, width=0.012, r=0.04)
    c.line([(0.06, c.h - 0.045), (c.w - 0.06, c.h - 0.045)], colour=COPPER_LIGHT, width=0.014)


# --- Hazards ------------------------------------------------------------------------------
@asset("knife_blade", "Hazards", hazard("Knife")["x1"] - hazard("Knife")["x0"],
       hazard("Knife")["y1"] - hazard("Knife")["y0"], PROP_PPU)
def knife_blade(c):
    w, h = c.w, c.h
    c.poly([(0.02, h), (w - 0.02, h), (w - 0.02, 0.18), (0.02, 0.0)], fill=STEEL, line=INK, width=0.014)
    c.poly([(0.04, 0.2), (w - 0.04, 0.36), (w - 0.04, 0.18), (0.04, 0.04)], fill=STEEL_LIGHT, line=None)
    c.line([(0.07, h - 0.1), (0.07, 0.4)], colour=STEEL_LIGHT, width=0.025)
    c.ellipse(0.12, h - 0.18, 0.2, h - 0.1, fill="#FFFFFF", line=None)               # the glint


@asset("knife_handle", "Hazards", 0.2, 0.45, PROP_PPU)
def knife_handle(c):
    c.rect(0.01, 0.01, c.w - 0.01, c.h - 0.01, fill="#5A3A28", line=INK, width=0.014, r=0.05)
    for y in (0.12, 0.3):
        c.ellipse(c.w / 2 - 0.025, y - 0.025, c.w / 2 + 0.025, y + 0.025, fill=STEEL, line=None)


@asset("burner_ring", "Hazards", 0.9, 0.1, PROP_PPU)
def burner_ring(c):
    c.rect(0.01, 0.0, c.w - 0.01, c.h - 0.01, fill="#2E2A28", line=INK, width=0.012, r=0.03)
    for k in range(7):
        x = 0.12 + k * 0.11
        c.rect(x, c.h - 0.04, x + 0.04, c.h - 0.015, fill="#6B6560", line=None)


@asset("sputter", "Hazards", 0.36, 0.25, PROP_PPU)
def sputter(c):
    for x, hgt in ((0.08, 0.12), (0.18, 0.22), (0.28, 0.14)):
        c.poly([(x - 0.05, 0.0), (x + 0.05, 0.0), (x, hgt)], fill=(90, 140, 255, 220), line=None)
        c.poly([(x - 0.025, 0.0), (x + 0.025, 0.0), (x, hgt * 0.55)], fill=(200, 225, 255, 230), line=None)
    c.soften(0.006)


@asset("flame", "Hazards", 0.5, hazard("Burner_1")["y1"] - hazard("Burner_1")["y0"], PROP_PPU)
def flame(c):
    w, h = c.w, c.h
    pts = [(0.02, 0.0)]
    for k in range(9):
        t = k / 8
        pts.append((0.02 + 0.03 * math.sin(k * 1.7), t * h * 0.85))
    pts += [(w * 0.35, h * 0.92), (w * 0.5, h), (w * 0.62, h * 0.9)]
    for k in range(8, -1, -1):
        t = k / 8
        pts.append((w - 0.02 - 0.03 * math.sin(k * 1.3 + 1), t * h * 0.85))
    c.poly(pts, fill=(255, 122, 46, 210), line=None)
    c.poly([(0.1, 0.0), (w - 0.1, 0.0), (w * 0.62, h * 0.7), (w * 0.5, h * 0.82), (w * 0.38, h * 0.66)],
           fill=(255, 211, 77, 230), line=None)
    c.poly([(0.17, 0.0), (w - 0.17, 0.0), (w * 0.5, h * 0.35)], fill=(255, 250, 220, 240), line=None)
    c.soften(0.012)


@asset("drop", "Hazards", 0.14, 0.18, PROP_PPU)
def drop(c):
    w, h = c.w, c.h
    c.poly([(w / 2, h - 0.005), (w - 0.02, 0.06), (w / 2 + 0.02, 0.005), (w / 2 - 0.02, 0.005), (0.02, 0.06)],
           fill=WATER, line=INK, width=0.01)
    c.ellipse(0.04, 0.05, 0.07, 0.09, fill="#FFFFFF", line=None)


@asset("drip_fall", "Hazards", 0.1, 1.0, PROP_PPU)
def drip_fall(c):
    c.gradient(0.02, 0.0, c.w - 0.02, c.h, (127, 184, 224, 30), (127, 184, 224, 220))
    c.ellipse(0.0, 0.0, c.w, 0.12, fill=WATER, line=INK, width=0.008)


@asset("splash", "Hazards", 0.5, 0.16, PROP_PPU)
def splash(c):
    for x, hgt, lean in ((0.08, 0.1, -0.04), (0.18, 0.15, -0.02), (0.32, 0.15, 0.02), (0.42, 0.1, 0.04)):
        c.line([(x, 0.0), (x + lean, hgt)], colour=WATER, width=0.025)
        c.ellipse(x + lean - 0.018, hgt - 0.01, x + lean + 0.018, hgt + 0.025, fill=WATER, line=None)
    c.rect(0.02, 0.0, c.w - 0.02, 0.04, fill=WATER, line=None, r=0.02)


@asset("water", "Hazards", 2.0, hazard("SinkWater")["y1"] - hazard("SinkWater")["y0"], PROP_PPU, mode="tile")
def water(c):
    w, h = c.w, c.h
    c.gradient(0, 0, w, h, (127, 184, 224, 150), (80, 130, 180, 190))
    c.rect(0, h - 0.05, w, h, fill=(220, 240, 255, 220), line=None)
    for x0 in (0.15, 0.9, 1.45):
        c.line([(x0, h - 0.18), (x0 + 0.3, h - 0.18)], colour=(220, 240, 255, 150), width=0.012)
    for x0 in (0.5, 1.25):
        c.line([(x0, h - 0.38), (x0 + 0.22, h - 0.38)], colour=(220, 240, 255, 110), width=0.01)


# --- Writing ------------------------------------------------------------------------------
META_TEMPLATE = os.path.join(REPO, "Assets/Art/Blockout/greybox-tile-white.png.meta")


def texture_meta(a, size):
    """The blockout tile's importer settings, with this texture's guid, scale and border.
    Bilinear filtering, full-rect meshes (tiling and slicing need them), and high-quality
    compression, which every size here allows since all are multiples of four."""
    t = open(META_TEMPLATE).read()
    guid = guid_for(a["path"])
    border = int(round(a["border"] * a["ppu"]))
    t = t.replace("guid: 2ae138cf2dc34911bf8e1f6544b78ef6", f"guid: {guid}")
    t = t.replace("filterMode: 0", "filterMode: 1")
    t = t.replace("spriteMeshType: 0", "spriteMeshType: 1")
    t = t.replace("spritePixelsToUnits: 100", f"spritePixelsToUnits: {a['ppu']}")
    t = t.replace("spriteBorder: {x: 14, y: 14, z: 14, w: 14}",
                  f"spriteBorder: {{x: {border}, y: {border}, z: {border}, w: {border}}}")
    t = t.replace("spriteID: 886bb34b1eda40ecbbd6f0fe17a83758",
                  f"spriteID: {hashlib.md5(('sprite:' + a['path']).encode()).hexdigest()}")
    head, _, rest = t.partition("buildTarget: DefaultTexturePlatform")
    rest = rest.replace("textureCompression: 0", "textureCompression: 2", 1)
    assert max(size) <= 2048, f"{a['name']} is {size}, over the import limit"
    return head + "buildTarget: DefaultTexturePlatform" + rest


FOLDER_META = ("fileFormatVersion: 2\nguid: {guid}\nfolderAsset: yes\nDefaultImporter:\n"
               "  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n")


def write_folder_meta(folder):
    meta = os.path.join(REPO, folder + ".meta")
    if not os.path.exists(meta):
        open(meta, "w").write(FOLDER_META.format(guid=guid_for(folder)))


def main():
    write_folder_meta(ROOT)
    for a in ASSETS.values():
        c = Canvas(a["w"], a["h"], a["ppu"])
        a["draw"](c)
        img = c.result()
        path = os.path.join(REPO, a["path"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_folder_meta(os.path.dirname(a["path"]))
        img.save(path, optimize=True)
        open(path + ".meta", "w").write(texture_meta(a, img.size))
    print(f"{len(ASSETS)} pictures in {ROOT}")


if __name__ == "__main__":
    main()
