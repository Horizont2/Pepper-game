"""
The brush the animals are painted with (draw_animals.py).

An animal is a stack of pieces, painted back to front: the far legs, the tail, the body, the
near legs, the head. A piece is one silhouette made of soft shapes:

    blob    a closed shape through a few points, smoothed into a curve
    oval    an ellipse, turned by tilt
    stroke  a stroke along a curve through a few points, its width changing along the way:
            legs, tails, necks, horns

and is painted in the look the rest of the game is drawn in (Docs/UI-Art-Direction-Prompt.md
§2, the kitchen's style mock): a flat fill, one soft shade on its underside, a lit top edge,
and a dark outline round the silhouette. The outline is laid on as an ink brush leaves it:
heavier underneath than on top, its weight wandering a little along the way. Markings
(stripes, wing bars, a pale belly) are painted on a piece and stay inside it; details (eyes,
a mouth, the line of a thigh) go over its shading. A faint grain over the finished frame
keeps the fills from looking printed.

Every wander and every grain comes from a fixed seed, so each run paints the same pixels, and
a shape keeps the same unevenness from one frame to the next.
"""

import math
import random
import zlib

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:     # a build reads the picture list only, which needs no painting
    np = Image = ImageDraw = ImageFilter = None

from levelkit.art import INK, hex_rgba, mix

LINE = 0.017            # the outline's weight, outside the silhouette, in world units
HEAVY = 0.3             # how much heavier it is underneath and lighter on top, as a share
WANDER = 0.22           # how far its weight wanders along the way, as a share
WOBBLE = 0.0025         # how far a blob's edge wanders off its smooth curve, in world units
SHADE = "#3A2440"       # what the shaded underside is mixed towards: a cool, dark plum
LIGHT = "#FFF3D6"       # what the lit top edge is mixed towards
GRAIN = (0.035, 0.018)  # the grain's strength: broad blotches, then fine speckle


def lerp(a, b, t):
    return a + (b - a) * t


# --- Curves ---------------------------------------------------------------------------------
def curve(pts, closed=False, step=0.004):
    """A Catmull-Rom curve through pts, a point about every step units. Each point comes with
    where along the control points it lies (2.5 = half way from the third to the fourth), so
    a stroke can change its width from one control point to the next."""
    n = len(pts)
    spans = n if closed else n - 1
    out = []
    for i in range(spans):
        p0 = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        p1, p2 = pts[i % n], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(i + 2, n - 1)]
        k = max(2, int(math.dist(p1, p2) / step) + 1)
        for j in range(k):
            t = j / k
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t2
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t3) for a in (0, 1)) + (i + t,))
    if not closed:
        out.append((pts[-1][0], pts[-1][1], float(n - 1)))
    return out


def straight(pts, closed=False, step=0.004):
    """The same as curve, along straight lines: for sharp corners (a beak's tip)."""
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        p1, p2 = pts[i], pts[(i + 1) % n]
        k = max(1, int(math.dist(p1, p2) / step) + 1)
        out += [(lerp(p1[0], p2[0], j / k), lerp(p1[1], p2[1], j / k), i + j / k) for j in range(k)]
    if not closed:
        out.append((pts[-1][0], pts[-1][1], float(n - 1)))
    return out


def wander(seed):
    """A smooth wander between -1 and 1 along t (0 to 1), the same for the same seed."""
    rng = random.Random(seed)
    waves = [(f, a, rng.random() * 2 * math.pi) for f, a in ((2, 0.5), (5, 0.3), (11, 0.2))]
    return lambda t: sum(a * math.sin(2 * math.pi * f * t + ph) for f, a, ph in waves)


def ellipse_pts(cx, cy, rx, ry, tilt=0.0):
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    n = max(24, int(2 * math.pi * max(rx, ry) / 0.004))
    return [(cx + rx * math.cos(a) * ct - ry * math.sin(a) * st, cy + rx * math.cos(a) * st + ry * math.sin(a) * ct,
             i / n) for i, a in ((i, 2 * math.pi * i / n) for i in range(n))]


def along(pts, t):
    """The point t of the way along a polyline (0 to 1), and the way it runs there."""
    lengths = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    goal = t * sum(lengths)
    for i, seg in enumerate(lengths):
        if goal <= seg or i == len(lengths) - 1:
            f = goal / seg if seg else 0.0
            a, b = pts[i], pts[i + 1]
            return (lerp(a[0], b[0], f), lerp(a[1], b[1], f)), ((b[0] - a[0]) / (seg or 1), (b[1] - a[1]) / (seg or 1))
        goal -= seg


# --- The brush --------------------------------------------------------------------------------
class Brush:
    """Paints one frame of an animal on a canvas (levelkit.art.Canvas). Every point goes
    through the pose's moves in turn: a lean about pivot, a shift, a turn about turn_centre
    (keeling over) and a drop onto the ground (once keeled over).

    With canvas.measure set, nothing is painted: the brush only notes, in canvas.lowest, how
    far down the frame its outline reaches, so a keeled-over animal can be dropped onto the
    ground before it is painted."""

    def __init__(self, c, pivot=(0.0, 0.0), lean=0.0, shift=(0.0, 0.0), turn=0.0, turn_centre=(0.0, 0.0),
                 drop=0.0):
        self.c, self.pivot, self.shift, self.turn_centre, self.drop = c, pivot, shift, turn_centre, drop
        self.lean = (math.cos(math.radians(lean)), math.sin(math.radians(lean)))
        self.turn = (math.cos(math.radians(turn)), math.sin(math.radians(turn)))
        self.measure = getattr(c, "measure", False)

    def pt(self, x, y):
        (px, py), (ca, sa) = self.pivot, self.lean
        x, y = px + (x - px) * ca - (y - py) * sa + self.shift[0], py + (x - px) * sa + (y - py) * ca + self.shift[1]
        (tx, ty), (ca, sa) = self.turn_centre, self.turn
        return tx + (x - tx) * ca - (y - ty) * sa, ty + (x - tx) * sa + (y - ty) * ca + self.drop

    def px(self, x, y):
        return self.c.p(*self.pt(x, y))

    def piece(self, name, colour, **kw):
        return Piece(self, name, colour, **kw)


class Piece:
    """One silhouette with its own outline, painted when its with-block ends.

        line    the outline's weight as a share of LINE; 0 for none (whiskers)
        shade   how strong the shaded underside is; 0 for none
        light   how strong the lit top edge is; 0 for none
        join    ovals (cx, cy, rx, ry) where the outline fades out: where a leg grows out of
                the body it overlaps, so it does not look stuck on"""

    def __init__(self, brush, name, colour, line=1.0, shade=1.0, light=1.0, join=()):
        self.b, self.c, self.name = brush, brush.c, name
        self.colour, self.line, self.shade, self.light, self.join = hex_rgba(colour), line, shade, light, join
        self.count = 0
        if not self.b.measure:
            size = self.c.img.size
            self.mask = Image.new("L", size, 0)
            self.ink = Image.new("L", size, 0)
            self.md, self.inkd = ImageDraw.Draw(self.mask), ImageDraw.Draw(self.ink)
            self.layers = {False: None, True: None}     # the markings under the shade, the details over it

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if exc[0] is None and not self.b.measure:
            self.paint()

    # --- Sizes in pixels
    def r_px(self, r):
        return r * self.c.kx, r * self.c.ky

    def seed(self):
        self.count += 1
        return zlib.crc32(f"{self.name}:{self.count}".encode())

    def stamp(self, draw, x, y, rx, ry, fill):
        draw.ellipse([x - rx, y - ry, x + rx, y + ry], fill=fill)

    def ink_along(self, pts_px, closed, extra=None):
        """The outline: a dab of ink at every step along the edge, a little lower than the edge
        so it lies heavier underneath, its size wandering. extra gives each point's own radius
        to add (a stroke's half width)."""
        if not self.line:
            return
        w = wander(self.seed())
        line = LINE * self.line
        down = HEAVY * line * self.c.ky
        n = len(pts_px)
        step = max(1.0, 0.35 * line * self.c.kx)
        last = None
        for i, (x, y) in enumerate(pts_px):
            r = line * (1 + WANDER * w(i / n)) + (extra[i] if extra else 0.0)
            if last is not None and math.dist(last, (x, y)) < min(step, 0.35 * r * self.c.kx) and i < n - 1:
                continue
            last = (x, y)
            rx, ry = self.r_px(r)
            if self.b.measure:
                self.c.lowest = max(getattr(self.c, "lowest", 0.0), y + down + ry)
            else:
                self.stamp(self.inkd, x, y + down, rx, ry, 255)

    # --- Shapes
    def outline_shape(self, pts, closed=True, wobble=True, colour=None, over=False, soft=0.0):
        """A closed shape through pts already made dense (each with its t), wobbled along its
        edge, filled into the silhouette (or painted as a marking when colour is given)."""
        if wobble and colour is None:
            w = wander(self.seed())
            n = len(pts)
            out = []
            for i in range(n):
                a, b = pts[i - 1], pts[(i + 1) % n]
                dx, dy = b[0] - a[0], b[1] - a[1]
                d = math.hypot(dx, dy) or 1.0
                k = WOBBLE * w(i / n)
                out.append((pts[i][0] + dy / d * k, pts[i][1] - dx / d * k))
            pts = out
        pix = [self.b.px(p[0], p[1]) for p in pts]
        if colour is not None:
            self.mark_poly(pix, colour, over, soft)
            return
        if not self.b.measure:
            self.md.polygon(pix, fill=255)
        self.ink_along(pix + pix[:1], True)

    def blob(self, pts, smooth=True, **kw):
        self.outline_shape(curve(pts, True) if smooth else straight(pts, True), **kw)

    def oval(self, cx, cy, rx, ry, tilt=0.0, **kw):
        self.outline_shape(ellipse_pts(cx, cy, rx, ry, tilt), **kw)

    def stroke(self, pts, radii, smooth=True, colour=None, over=False, soft=0.0):
        """A stroke through pts, its half width going from one radius to the next at each
        control point (radii: one per point, or one for all)."""
        if not isinstance(radii, (tuple, list)):
            radii = [radii] * len(pts)
        line = (curve if smooth else straight)(pts, False)
        pix = [self.b.px(p[0], p[1]) for p in line]
        rad = []
        for p in line:
            i = min(int(p[2]), len(radii) - 2)
            t = p[2] - i
            t = t * t * (3 - 2 * t)
            rad.append(lerp(radii[i], radii[i + 1], t))
        if colour is not None:
            if self.b.measure:
                return
            layer, draw = self.layer(over, soft)
            self.dabs(draw, pix, rad, hex_rgba(colour))
            self.settle(layer, over, soft)
            return
        if not self.b.measure:
            self.dabs(self.md, pix, rad, 255)
        self.ink_along(pix, False, rad)

    def dabs(self, draw, pix, rad, fill):
        last = None
        for i, ((x, y), r) in enumerate(zip(pix, rad)):
            rx, ry = self.r_px(r)
            if last is not None and math.dist(last, (x, y)) < max(0.7, 0.3 * rx) and i < len(pix) - 1:
                continue
            last = (x, y)
            self.stamp(draw, x, y, rx, ry, fill)

    # --- Markings and details, which stay inside the silhouette
    def layer(self, over, soft):
        """Where a marking is painted: straight onto the piece's layer, or, to be blurred, on
        a layer of its own laid onto it afterwards."""
        if soft:
            img = Image.new("RGBA", self.c.img.size, (0, 0, 0, 0))
            return img, ImageDraw.Draw(img)
        if self.layers[over] is None:
            self.layers[over] = Image.new("RGBA", self.c.img.size, (0, 0, 0, 0))
        return self.layers[over], ImageDraw.Draw(self.layers[over])

    def settle(self, layer, over, soft):
        if not soft:
            return
        layer = layer.filter(ImageFilter.GaussianBlur(soft * self.c.kx))
        if self.layers[over] is None:
            self.layers[over] = layer
        else:
            self.layers[over] = Image.alpha_composite(self.layers[over], layer)

    def mark_poly(self, pix, colour, over, soft):
        if self.b.measure:
            return
        layer, draw = self.layer(over, soft)
        draw.polygon(pix, fill=hex_rgba(colour))
        self.settle(layer, over, soft)

    def mark_blob(self, pts, colour, smooth=True, over=False, soft=0.0):
        self.outline_shape(curve(pts, True) if smooth else straight(pts, True), colour=colour, over=over, soft=soft)

    def mark_oval(self, cx, cy, rx, ry, colour, tilt=0.0, over=False, soft=0.0):
        self.outline_shape(ellipse_pts(cx, cy, rx, ry, tilt), colour=colour, over=over, soft=soft)

    def detail(self, pts, radii, colour=INK, smooth=True):
        """An inked line over the shading: a mouth, the edge of a thigh, a feather's line."""
        self.stroke(pts, radii, smooth=smooth, colour=colour, over=True)

    # --- Painting
    def paint(self):
        mask = np.asarray(self.mask, dtype=np.float32) / 255.0
        ink = np.asarray(self.ink, dtype=np.float32) / 255.0
        box = Image.fromarray(((np.maximum(mask, ink)) * 255).astype(np.uint8)).getbbox()
        if box is None:
            return
        pad = int(0.08 * self.c.kx)
        x0, y0 = max(0, box[0] - pad), max(0, box[1] - pad)
        x1, y1 = min(mask.shape[1], box[2] + pad), min(mask.shape[0], box[3] + pad)
        m, k = mask[y0:y1, x0:x1], ink[y0:y1, x0:x1]
        if self.join:
            fade = Image.new("L", self.mask.size, 0)
            fd = ImageDraw.Draw(fade)
            for cx, cy, rx, ry in self.join:
                fd.polygon([self.b.px(p[0], p[1]) for p in ellipse_pts(cx, cy, rx, ry)], fill=255)
            fade = fade.filter(ImageFilter.GaussianBlur(0.012 * self.c.kx))
            k = k * (1.0 - np.asarray(fade, dtype=np.float32)[y0:y1, x0:x1] / 255.0)
        base = self.c.img.crop((x0, y0, x1, y1))
        layers = [(INK, k), (self.colour, m)]
        layers.append(self.layers[False])
        h_units = (box[3] - box[1]) / self.c.ky
        if self.shade:
            band = min(0.05, max(0.012, 0.2 * h_units))
            layers.append((mix(self.colour, SHADE, 0.32), self.edge(m, 0.35 * band, -band, 0.3 * band) * 0.85 * self.shade))
        if self.light:
            band = min(0.014, max(0.005, 0.06 * h_units))
            layers.append((mix(self.colour, LIGHT, 0.35), self.edge(m, -0.5 * band, band, 0.4 * band) * 0.7 * self.light))
        layers.append(self.layers[True])
        for layer in layers:
            if layer is None:
                continue
            if isinstance(layer, Image.Image):
                art = np.asarray(layer.crop((x0, y0, x1, y1)), dtype=np.float32)
                art[..., 3] *= m
                img = Image.fromarray(art.astype(np.uint8), "RGBA")
            else:
                colour, alpha = layer
                img = Image.new("RGBA", base.size, hex_rgba(colour))
                img.putalpha(Image.fromarray((np.clip(alpha, 0, 1) * hex_rgba(colour)[3]).astype(np.uint8)))
            base = Image.alpha_composite(base, img)
        self.c.img.paste(base, (x0, y0))

    def edge(self, m, dx, dy, soft):
        """The band of the silhouette within (dx, dy) of its edge, that way: the underside for
        a shift down, the top edge for one up. Softened by soft, and kept inside."""
        ox, oy = int(round(dx * self.c.kx)), int(round(-dy * self.c.ky))
        moved = np.zeros_like(m)
        h, w = m.shape
        # moved holds, at each pixel, the silhouette (ox, oy) pixels further along
        ys, ye = max(0, -oy), min(h, h - oy)
        xs, xe = max(0, -ox), min(w, w - ox)
        moved[ys:ye, xs:xe] = m[ys + oy:ye + oy, xs + ox:xe + ox]
        band = m * (1.0 - moved)
        img = Image.fromarray((band * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1.0, soft * self.c.kx)))
        return np.asarray(img, dtype=np.float32) / 255.0 * m


def grain(c, seed):
    """A faint grain over the painted frame, the same for the same seed: broad blotches, as a
    brush leaves paint unevenly, and a fine speckle, as the paper shows through."""
    rng = np.random.default_rng(zlib.crc32(seed.encode()))
    w, h = c.img.size
    out = np.ones((h, w), dtype=np.float32)
    for (cell, strength) in zip((int(0.06 * c.kx), int(0.006 * c.kx)), GRAIN):
        cell = max(2, cell)
        small = rng.normal(0.0, 1.0, (h // cell + 2, w // cell + 2)).astype(np.float32)
        lo, hi = small.min(), small.max()
        img = Image.fromarray(((small - lo) / (hi - lo) * 255).astype(np.uint8)).resize(
            ((w // cell + 2) * cell, (h // cell + 2) * cell), Image.BICUBIC)
        field = np.asarray(img, dtype=np.float32)[:h, :w] / 255.0 * (hi - lo) + lo
        out += strength * np.clip(field, -2.5, 2.5) / 2.5
    art = np.asarray(c.img, dtype=np.float32).copy()
    art[..., :3] = np.clip(art[..., :3] * out[..., None], 0, 255)
    c.img = Image.fromarray(art.astype(np.uint8), "RGBA")
    c.d = ImageDraw.Draw(c.img)
