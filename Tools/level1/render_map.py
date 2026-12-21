"""
Draws the Level 1 map for the design document from layout.py, with the arcs of the key
moves taken from the same model check.py runs. Output: Docs/img/level1-map.png

    python3 Tools/level1/render_map.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

import check
import layout

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Docs", "img", "level1-map.png")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

PX = 40                       # pixels per world unit
ROWS = [(-4.0, 36.0), (36.0, 73.0)]
Y_LO, Y_HI = -2.2, 6.8
MARGIN = 40
ROW_GAP = 70
HEADER = 54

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

# Which traces from check.py to draw as the route's arcs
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


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


class Row:
    def __init__(self, index, x0, x1):
        self.x0, self.x1 = x0, x1
        self.top = MARGIN + HEADER + index * ((Y_HI - Y_LO) * PX + ROW_GAP + HEADER)

    def px(self, x, y):
        return (MARGIN + (x - self.x0) * PX, self.top + (Y_HI - y) * PX)

    def visible(self, x0, x1):
        return x1 > self.x0 and x0 < self.x1

    def rect(self, x0, x1, y0, y1):
        a = self.px(max(x0, self.x0), y1)
        b = self.px(min(x1, self.x1), y0)
        return [a[0], a[1], b[0], b[1]]


def draw_row(draw, img, row, traces):
    w = (row.x1 - row.x0) * PX
    h = (Y_HI - Y_LO) * PX
    left, top = MARGIN, row.top
    draw.rectangle([left, top, left + w, top + h], fill=WALL)
    # backsplash tile lines, as in the mock
    for gx in range(int(row.x0), int(row.x1) + 1):
        x = row.px(gx, 0)[0]
        draw.line([x, top, x, row.px(0, 0)[1]], fill=TILE_LINE, width=1)
    for gy in range(0, int(Y_HI) + 1):
        y = row.px(0, gy)[1]
        draw.line([left, y, left + w, y], fill=TILE_LINE, width=1)

    # window and light
    win = layout.WINDOW
    if row.visible(win["x0"], win["x1"]):
        draw.rectangle(row.rect(win["x0"], win["x1"], win["y0"], win["y1"]), fill=SKY, outline=(246, 238, 224), width=6)
        cx = (win["x0"] + win["x1"]) / 2
        draw.line([*row.px(cx, win["y0"]), *row.px(cx, win["y1"])], fill=(246, 238, 224), width=4)
        draw.text(row.px(win["x0"] + 0.15, win["y1"] - 0.15), "Window (opens on the latch)", font=font(13), fill=INK)

    # sink water
    water = next(hz for hz in layout.HAZARDS if hz["name"] == "SinkWater")
    if row.visible(water["x0"], water["x1"]):
        draw.rectangle(row.rect(water["x0"], water["x1"], water["y0"], water["y1"]), fill=WATER)

    # solids
    for name, x0, x1, y0, y1, kind in layout.SOLIDS:
        if not row.visible(x0, x1):
            continue
        r = row.rect(x0, x1, max(y0, Y_LO), y1)
        draw.rectangle(r, fill=FILL[kind], outline=EDGE[kind], width=2)
        label = SHORT.get(name, name.replace("_", " "))
        if not label:
            continue
        f = font(12)
        tw = draw.textlength(label, font=f)
        if kind == "structure" and (y1 - y0) < 3:
            draw.text((r[0] + 6, r[1] + 6), label, font=f, fill=(255, 245, 230))
        elif r[2] - r[0] >= tw + 4 and r[3] - r[1] >= 16:
            draw.text(((r[0] + r[2] - tw) / 2, r[1] + 3), label, font=f, fill=(255, 250, 240))
        else:
            draw.text(((r[0] + r[2] - tw) / 2, r[1] - 16), label, font=f, fill=INK)

    # hazards
    for hz in layout.HAZARDS:
        if hz["name"] == "SinkWater" or not row.visible(hz["x0"], hz["x1"]):
            continue
        r = row.rect(hz["x0"], hz["x1"], hz["y0"], hz["y1"])
        if hz["kind"] == "Launcher":
            cx = (r[0] + r[2]) / 2
            for dx in (-8, 0, 8):
                draw.line([cx + dx, r[1] + 4, cx + dx, r[1] - 34], fill=(120, 120, 130), width=2)
            draw.polygon([(cx - 12, r[1] - 30), (cx + 12, r[1] - 30), (cx, r[1] - 46)], fill=(120, 120, 130))
            draw.text((cx - 30, r[1] - 64), f"{hz['name']} \u2191{hz['launch']:g}", font=font(12, True), fill=INK)
            continue
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.rectangle(r, fill=HAZARD + (110,), outline=HAZARD + (255,), width=2)
        for k in range(int(r[1]), int(r[3]), 8):
            od.line([r[0], k, r[2], k + 6], fill=HAZARD + (200,), width=1)
        img.alpha_composite(overlay)
        draw.text((r[0] - 6, r[1] - 16), f"{hz['name']} {hz['damage']}", font=font(12, True), fill=HAZARD)

    # enemies: patrol line and a marker
    for name, prefab, x0, x1, y in layout.ENEMIES:
        if not row.visible(x0, x1):
            continue
        a, b = row.px(x0, y + 0.18), row.px(x1, y + 0.18)
        draw.line([a, b], fill=(90, 40, 40), width=3)
        for p in (a, b):
            draw.line([p[0], p[1] - 6, p[0], p[1] + 6], fill=(90, 40, 40), width=3)
        mid = ((a[0] + b[0]) / 2, a[1])
        draw.ellipse([mid[0] - 9, mid[1] - 16, mid[0] + 9, mid[1] + 2], fill=(90, 40, 40))
        draw.text((mid[0] - 40, mid[1] - 34), f"{name} ({prefab})", font=font(12, True), fill=(90, 40, 40))

    # checkpoints and spawn
    for name, x, y in [("Spawn", *layout.SPAWN)] + list(layout.CHECKPOINTS):
        if not row.visible(x, x):
            continue
        p = row.px(x, y)
        draw.line([p[0], p[1], p[0], p[1] - 40], fill=INK, width=3)
        draw.polygon([(p[0], p[1] - 40), (p[0] + 20, p[1] - 33), (p[0], p[1] - 26)],
                     fill=(60, 160, 90) if name != "Spawn" else (230, 180, 40))
        draw.text((p[0] + 4, p[1] - 58), name, font=font(13, True), fill=INK)

    # hazard markers
    for x, y in layout.HAZARD_MARKERS:
        if row.visible(x, x):
            p = row.px(x, y)
            draw.rectangle([p[0] - 4, p[1] - 10, p[0] + 4, p[1] - 2], outline=(40, 90, 160), width=2)

    # route arcs
    for label in ARCS:
        trace = traces.get(label)
        if not trace:
            continue
        pts = [row.px(x, y + 0.1) for x, y in trace if row.x0 <= x <= row.x1]
        for i in range(0, len(pts) - 1, 2):
            draw.line([pts[i], pts[i + 1]], fill=ROUTE, width=2)

    # pickups
    for x, y in layout.GEMS:
        if row.visible(x, x):
            p = row.px(x, y)
            draw.polygon([(p[0], p[1] - 7), (p[0] + 6, p[1]), (p[0], p[1] + 7), (p[0] - 6, p[1])], fill=GEM, outline=(30, 80, 140))
    for x, y in layout.CHERRIES:
        if row.visible(x, x):
            p = row.px(x, y)
            draw.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=CHERRY)
    for name, x, y in layout.SEEDS:
        if row.visible(x, x):
            p = row.px(x, y)
            draw.ellipse([p[0] - 7, p[1] - 9, p[0] + 7, p[1] + 9], fill=SEED, outline=(60, 90, 40), width=2)
            draw.text((p[0] + 9, p[1] - 22), name.replace("_", " "), font=font(12, True), fill=(60, 90, 40))

    # the camera reveal on the wall shelf
    rz = layout.REVEAL_ZONE
    if row.visible(rz["x0"], rz["x1"]):
        draw.rectangle(row.rect(rz["x0"], rz["x1"], rz["y0"], rz["y1"]), outline=(70, 110, 200), width=2)
        p = row.px(rz["x0"] + 0.45, rz["y1"])   # clear of the CP3 flag's label
        draw.text((p[0] + 2, p[1] - 17), "REVEAL", font=font(12, True), fill=(50, 85, 170))

    # exit and flowerpot
    ez = layout.EXIT_ZONE
    if row.visible(ez["x0"], ez["x1"]):
        draw.rectangle(row.rect(ez["x0"], ez["x1"], ez["y0"], ez["y1"]), outline=(60, 160, 90), width=3)
        p = row.px(ez["x0"], ez["y1"])
        draw.text((p[0] + 2, p[1] - 17), "EXIT", font=font(13, True), fill=(40, 120, 70))
        fx, fy = layout.FLOWERPOT
        p = row.px(fx, fy)
        draw.polygon([(p[0] - 12, p[1] - 22), (p[0] + 12, p[1] - 22), (p[0] + 8, p[1]), (p[0] - 8, p[1])], fill=(190, 100, 70))

    # sections along the top
    for name, x0, x1, title, beat in layout.SECTIONS:
        if not row.visible(x0, x1):
            continue
        a = row.px(max(x0, row.x0), Y_HI)
        b = row.px(min(x1, row.x1), Y_HI)
        draw.line([a[0], a[1] - 8, b[0] - 4, a[1] - 8], fill=INK, width=2)
        draw.text((a[0] + 2, a[1] - 46), f"{name}  {title}", font=font(16, True), fill=INK)
        draw.text((a[0] + 2, a[1] - 26), beat, font=font(12), fill=INK)
        if x0 > row.x0:
            draw.line([a[0], top, a[0], top + h], fill=(180, 160, 130), width=1)

    # x ruler every 5 units
    for gx in range(int(row.x0), int(row.x1) + 1):
        if gx % 5 == 0:
            p = row.px(gx, Y_LO)
            draw.line([p[0], p[1], p[0], p[1] + 6], fill=INK, width=1)
            draw.text((p[0] - 8, p[1] + 7), str(gx), font=font(11), fill=INK)


def legend(draw, y, width):
    x = MARGIN
    items = [
        ("box", WOOD, "room: counters, stove, sill"), ("box", COPPER, "props on the counter"),
        ("box", SAGE, "hanging: shelves, towel, clock"), ("box", SPONGE, "sponge (bounces)"),
        ("box", WATER, "water: -20 HP, back to marker"), ("box", HAZARD, "timed hazard + damage"),
        ("gem", GEM, "gem"), ("dot", CHERRY, "cherry (heal)"), ("seed", SEED, "seed (side quest)"),
        ("line", ROUTE, "simulated route arcs"), ("marker", (40, 90, 160), "hazard respawn marker"),
    ]
    f = font(13)
    for kind, colour, text in items:
        if kind == "box":
            draw.rectangle([x, y, x + 18, y + 14], fill=colour)
        elif kind == "gem":
            draw.polygon([(x + 9, y), (x + 16, y + 7), (x + 9, y + 14), (x + 2, y + 7)], fill=colour)
        elif kind in ("dot", "seed"):
            draw.ellipse([x + 2, y, x + 16, y + 14], fill=colour)
        elif kind == "line":
            draw.line([x, y + 7, x + 18, y + 7], fill=colour, width=3)
        else:
            draw.rectangle([x + 5, y + 3, x + 13, y + 11], outline=colour, width=2)
        draw.text((x + 24, y - 1), text, font=f, fill=INK)
        x += 24 + draw.textlength(text, font=f) + 22
        if x > width - 260:
            x, y = MARGIN, y + 24


def main():
    failures, rows, traces = check.main()
    width = int(max((x1 - x0) for x0, x1 in ROWS) * PX + 2 * MARGIN)
    row_h = (Y_HI - Y_LO) * PX
    height = int(MARGIN + len(ROWS) * (HEADER + row_h) + (len(ROWS) - 1) * ROW_GAP + 94)
    img = Image.new("RGBA", (width, height), (250, 245, 236, 255))
    draw = ImageDraw.Draw(img)
    draw.text((MARGIN, 10), "Level 1 - The Kitchen  (1 unit \u2248 12 cm, counter top = 0)",
              font=font(18, True), fill=INK)
    for i, (x0, x1) in enumerate(ROWS):
        draw_row(draw, img, Row(i, x0, x1), traces)
        draw = ImageDraw.Draw(img)
    legend(draw, height - 58, width)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
