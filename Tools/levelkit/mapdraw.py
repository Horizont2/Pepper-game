"""
The map of a level for its design document, drawn from the level's layout.py, with the arcs
of the key moves taken from the same model its check.py runs.

A level's render_map.py makes a LevelMap subclass: its palette, the short names for its
solids, which simulated moves to draw, and backdrop() for what is behind the playfield (a
wall, a window, water). The layout module it reads has the same names in every level: SOLIDS,
HAZARDS, HAZARD_MARKERS, ENEMIES, SPAWN, CHECKPOINTS, GEMS, CHERRIES, SEEDS, REVEAL_ZONE,
EXIT_ZONE and SECTIONS.
"""
import os

from PIL import Image, ImageDraw, ImageFont

from . import REPO

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


class Row:
    """One strip of the level, x0 to x1, drawn one above another."""

    def __init__(self, m, index, x0, x1):
        self.m, self.x0, self.x1 = m, x0, x1
        self.top = m.MARGIN + m.HEADER + index * ((m.Y_HI - m.Y_LO) * m.PX + m.ROW_GAP + m.HEADER)

    def px(self, x, y):
        return (self.m.MARGIN + (x - self.x0) * self.m.PX, self.top + (self.m.Y_HI - y) * self.m.PX)

    def visible(self, x0, x1):
        return x1 > self.x0 and x0 < self.x1

    def rect(self, x0, x1, y0, y1):
        a = self.px(max(x0, self.x0), y1)
        b = self.px(min(x1, self.x1), y0)
        return [a[0], a[1], b[0], b[1]]


class LevelMap:
    PX = 40                       # pixels per world unit
    MARGIN = 40
    ROW_GAP = 70
    HEADER = 54
    ROWS = []                     # [(x0, x1), ...]
    Y_LO, Y_HI = -2.2, 6.8
    TITLE = ""
    OUT = ""

    PAPER = (250, 245, 236, 255)
    INK = (59, 42, 34)
    HAZARD = (212, 54, 42)
    GEM = (70, 150, 220)
    CHERRY = (200, 30, 50)
    SEED = (118, 150, 82)
    ROUTE = (90, 60, 140)
    ENEMY = (90, 40, 40)
    MARKER = (40, 90, 160)
    SECTION_LINE = (180, 160, 130)
    FILL = {}
    EDGE = {}
    SHORT = {}                    # short names, where the full ones would run into each other
    ARCS = []                     # labels of check.py's moves to draw as the route
    BACKDROP_KINDS = ("KillZone",)  # hazards drawn by backdrop() rather than as hazards
    REVEAL_LABEL_DX = 0.0
    LEGEND = []

    def __init__(self, layout, traces):
        self.layout, self.traces = layout, traces

    # --- What a level fills in -------------------------------------------------------------
    def backdrop(self, draw, img, row):
        """Behind the playfield: the wall, a window, water."""

    def after_exit(self, draw, row):
        """Anything drawn with the way out."""

    # --- The rest is the same in every level ------------------------------------------------
    def draw_row(self, draw, img, row):
        L = self.layout
        self.backdrop(draw, img, row)

        for name, x0, x1, y0, y1, kind in L.SOLIDS:
            if not row.visible(x0, x1) or y1 <= self.Y_LO:
                continue
            r = row.rect(x0, x1, max(y0, self.Y_LO), y1)
            draw.rectangle(r, fill=self.FILL[kind], outline=self.EDGE[kind], width=2)
            label = self.SHORT.get(name, name.replace("_", " "))
            if not label:
                continue
            f = font(12)
            tw = draw.textlength(label, font=f)
            if kind == "structure" and (y1 - y0) < 3:
                draw.text((r[0] + 6, r[1] + 6), label, font=f, fill=(255, 245, 230))
            elif r[2] - r[0] >= tw + 4 and r[3] - r[1] >= 16:
                draw.text(((r[0] + r[2] - tw) / 2, r[1] + 3), label, font=f, fill=(255, 250, 240))
            else:
                draw.text(((r[0] + r[2] - tw) / 2, r[1] - 16), label, font=f, fill=self.INK)

        for hz in L.HAZARDS:
            if hz["kind"] in self.BACKDROP_KINDS or not row.visible(hz["x0"], hz["x1"]):
                continue
            r = row.rect(hz["x0"], hz["x1"], hz["y0"], hz["y1"])
            if hz["kind"] == "Launcher":
                cx = (r[0] + r[2]) / 2
                for dx in (-8, 0, 8):
                    draw.line([cx + dx, r[1] + 4, cx + dx, r[1] - 34], fill=(120, 120, 130), width=2)
                draw.polygon([(cx - 12, r[1] - 30), (cx + 12, r[1] - 30), (cx, r[1] - 46)], fill=(120, 120, 130))
                draw.text((cx - 30, r[1] - 64), f"{hz['name']} \u2191{hz['launch']:g}", font=font(12, True),
                          fill=self.INK)
                continue
            overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(overlay)
            od.rectangle(r, fill=self.HAZARD + (110,), outline=self.HAZARD + (255,), width=2)
            for k in range(int(r[1]), int(r[3]), 8):
                od.line([r[0], k, r[2], k + 6], fill=self.HAZARD + (200,), width=1)
            img.alpha_composite(overlay)
            draw.text((r[0] - 6, r[1] - 16), f"{hz['name']} {hz['damage']}", font=font(12, True), fill=self.HAZARD)

        # enemies: patrol line and a marker
        for name, prefab, x0, x1, y in L.ENEMIES:
            if not row.visible(x0, x1):
                continue
            a, b = row.px(x0, y + 0.18), row.px(x1, y + 0.18)
            draw.line([a, b], fill=self.ENEMY, width=3)
            for p in (a, b):
                draw.line([p[0], p[1] - 6, p[0], p[1] + 6], fill=self.ENEMY, width=3)
            mid = ((a[0] + b[0]) / 2, a[1])
            draw.ellipse([mid[0] - 9, mid[1] - 16, mid[0] + 9, mid[1] + 2], fill=self.ENEMY)
            draw.text((mid[0] - 40, mid[1] - 34), f"{name} ({prefab})", font=font(12, True), fill=self.ENEMY)

        # checkpoints and spawn
        for name, x, y in [("Spawn", *L.SPAWN)] + list(L.CHECKPOINTS):
            if not row.visible(x, x):
                continue
            p = row.px(x, y)
            draw.line([p[0], p[1], p[0], p[1] - 40], fill=self.INK, width=3)
            draw.polygon([(p[0], p[1] - 40), (p[0] + 20, p[1] - 33), (p[0], p[1] - 26)],
                         fill=(60, 160, 90) if name != "Spawn" else (230, 180, 40))
            draw.text((p[0] + 4, p[1] - 58), name, font=font(13, True), fill=self.INK)

        for x, y in L.HAZARD_MARKERS:
            if row.visible(x, x):
                p = row.px(x, y)
                draw.rectangle([p[0] - 4, p[1] - 10, p[0] + 4, p[1] - 2], outline=self.MARKER, width=2)

        # route arcs
        for label in self.ARCS:
            trace = self.traces.get(label)
            if not trace:
                continue
            pts = [row.px(x, y + 0.1) for x, y in trace if row.x0 <= x <= row.x1]
            for i in range(0, len(pts) - 1, 2):
                draw.line([pts[i], pts[i + 1]], fill=self.ROUTE, width=2)

        # pickups
        for x, y in L.GEMS:
            if row.visible(x, x):
                p = row.px(x, y)
                draw.polygon([(p[0], p[1] - 7), (p[0] + 6, p[1]), (p[0], p[1] + 7), (p[0] - 6, p[1])], fill=self.GEM,
                             outline=(30, 80, 140))
        for x, y in L.CHERRIES:
            if row.visible(x, x):
                p = row.px(x, y)
                draw.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=self.CHERRY)
        for name, x, y in L.SEEDS:
            if row.visible(x, x):
                p = row.px(x, y)
                draw.ellipse([p[0] - 7, p[1] - 9, p[0] + 7, p[1] + 9], fill=self.SEED, outline=(60, 90, 40), width=2)
                draw.text((p[0] + 9, p[1] - 22), name.replace("_", " "), font=font(12, True), fill=(60, 90, 40))

        rz = L.REVEAL_ZONE
        if rz and row.visible(rz["x0"], rz["x1"]):
            draw.rectangle(row.rect(rz["x0"], rz["x1"], rz["y0"], rz["y1"]), outline=(70, 110, 200), width=2)
            p = row.px(rz["x0"] + self.REVEAL_LABEL_DX, rz["y1"])
            draw.text((p[0] + 2, p[1] - 17), "REVEAL", font=font(12, True), fill=(50, 85, 170))

        ez = L.EXIT_ZONE
        if row.visible(ez["x0"], ez["x1"]):
            draw.rectangle(row.rect(ez["x0"], ez["x1"], ez["y0"], ez["y1"]), outline=(60, 160, 90), width=3)
            p = row.px(ez["x0"], ez["y1"])
            draw.text((p[0] + 2, p[1] - 17), "EXIT", font=font(13, True), fill=(40, 120, 70))
            self.after_exit(draw, row)

        # sections along the top
        top, h = row.top, (self.Y_HI - self.Y_LO) * self.PX
        for name, x0, x1, title, beat in L.SECTIONS:
            if not row.visible(x0, x1):
                continue
            a = row.px(max(x0, row.x0), self.Y_HI)
            b = row.px(min(x1, row.x1), self.Y_HI)
            draw.line([a[0], a[1] - 8, b[0] - 4, a[1] - 8], fill=self.INK, width=2)
            draw.text((a[0] + 2, a[1] - 46), f"{name}  {title}", font=font(16, True), fill=self.INK)
            draw.text((a[0] + 2, a[1] - 26), beat, font=font(12), fill=self.INK)
            if x0 > row.x0:
                draw.line([a[0], top, a[0], top + h], fill=self.SECTION_LINE, width=1)

        # x ruler every 5 units
        for gx in range(int(row.x0), int(row.x1) + 1):
            if gx % 5 == 0:
                p = row.px(gx, self.Y_LO)
                draw.line([p[0], p[1], p[0], p[1] + 6], fill=self.INK, width=1)
                draw.text((p[0] - 8, p[1] + 7), str(gx), font=font(11), fill=self.INK)

    def legend(self, draw, y, width):
        x = self.MARGIN
        f = font(13)
        for kind, colour, text in self.LEGEND:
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
            draw.text((x + 24, y - 1), text, font=f, fill=self.INK)
            x += 24 + draw.textlength(text, font=f) + 22
            if x > width - 260:
                x, y = self.MARGIN, y + 24

    def write(self):
        width = int(max((x1 - x0) for x0, x1 in self.ROWS) * self.PX + 2 * self.MARGIN)
        row_h = (self.Y_HI - self.Y_LO) * self.PX
        height = int(self.MARGIN + len(self.ROWS) * (self.HEADER + row_h) + (len(self.ROWS) - 1) * self.ROW_GAP + 94)
        img = Image.new("RGBA", (width, height), self.PAPER)
        draw = ImageDraw.Draw(img)
        draw.text((self.MARGIN, 10), self.TITLE, font=font(18, True), fill=self.INK)
        for i, (x0, x1) in enumerate(self.ROWS):
            self.draw_row(draw, img, Row(self, i, x0, x1))
            draw = ImageDraw.Draw(img)
        self.legend(draw, height - 58, width)
        os.makedirs(os.path.dirname(self.OUT), exist_ok=True)
        img.convert("RGB").save(self.OUT, optimize=True)
        print("wrote", os.path.relpath(self.OUT, REPO))
