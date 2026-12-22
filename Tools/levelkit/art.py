"""
Drawing a level's pictures from code, in the agreed look (Docs/img/level1-style-mock.png and
Docs/UI-Art-Direction-Prompt.md §2): flat shapes, a soft dark-brown outline, a lit top edge
and a shaded bottom one - drawn by hand rather than built from perfect rectangles.

What makes it look drawn rather than constructed, all of it small and all of it the same on
every run:
    the outline  lies inside its shape, laid on like ink from a brush: heavier along the
                 underside, lighter along the top, its weight wandering a little along the way
    the edges    of an outlined shape wobble off the ruler by about a pixel
    lines        wander a little in weight and run a little off straight
    curves       smooth() and leaf_outline() turn a few points into an organic outline, for
                 trunks, stones, leaves and the like
    a grain      of broad blotches and fine speckle over each finished picture, as paint
                 leaves on paper
Near a picture's edges the wobble and the wander die away, so tiles still meet seamlessly
and a shape filling its picture leaves no gap at the edge.

A level's draw_art.py makes a Pictures list for its folder, registers each drawing on it with
@pictures.asset(...), and calls pictures.write(). Each run writes the same pixels and the same
.meta files: guids come from the file's path, so re-running changes nothing unless a drawing
changed. The level's build_scene.py reads the same list to put each sprite on its object.

How a sprite is shown, per picture:
    stretch - drawn once at its object's size (a sliced sprite with no border, stretched)
    tile    - repeated across its object (tiled draw mode), for floors, walls, water
    slice   - nine-sliced: the border keeps its thickness, the middle stretches (frames, bars)
"""

import hashlib
import math
import os
import random
import zlib

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageMath
except ImportError:     # a build reads the picture list only, which needs no drawing
    Image = ImageChops = ImageDraw = ImageFilter = ImageMath = None

from . import REPO

SS = 4                  # supersampling: drawn four times larger, then scaled down smoothly
INK = "#3B2A22"         # the outline every level shares

HEAVY = 0.3             # how much heavier an outline is along the underside (and lighter on top)
WANDER = 0.2            # how far an outline's weight wanders along the way, as a share
LINE_WANDER = 0.12      # the same for a line's width
WOBBLE = 0.7            # how far an outlined edge or a line wanders off straight, in pixels
EDGE_CALM = 0.06        # how near a picture's edge (world units) the wobble and wander die away
GRAIN = ((0.07, 0.02), (1.6, 0.011))    # the grain: (cell, strength) - blotches a cell in
                                         # world units wide, then a speckle in pixels


def hex_rgba(c, a=255):
    if isinstance(c, tuple):
        return c if len(c) == 4 else (*c, a)
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def mix(a, b, t):
    a, b = hex_rgba(a), hex_rgba(b)
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(4))


def wander(seed):
    """A smooth wander between about -1 and 1 along a path, by its length in world units:
    the same for the same seed."""
    rng = random.Random(seed)
    waves = [(f, a, rng.random() * 2 * math.pi) for f, a in ((0.9, 0.5), (2.3, 0.3), (5.1, 0.2))]
    return lambda s: sum(a * math.sin(2 * math.pi * f * s + ph) for f, a, ph in waves)


def dense(pts, closed, step):
    """The path through pts with a point about every step, each with how far along it is."""
    out, run = [], 0.0
    n = len(pts)
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        seg = math.dist(a, b)
        k = max(1, int(seg / step))
        for j in range(k):
            out.append((a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k, run + seg * j / k))
        run += seg
    if not closed:
        out.append((pts[-1][0], pts[-1][1], run))
    return out


def smooth(pts, per=8, closed=False):
    """A curve through pts (Catmull-Rom), per points from each to the next: an organic outline
    to draw as a polygon, from a few points. Open, it starts and ends at the first and the last
    point, so straight edges and corners can be added on."""
    n = len(pts)
    out = []
    for i in range(n if closed else n - 1):
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[0]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[-1]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t
                                    + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t * t * t) for j in (0, 1)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def leaf_outline(base, tip, width):
    """A leaf from its base to its tip, width across at its widest: two curves meeting in a
    point at each end, the upper side fuller than the lower."""
    (bx, by), (tx, ty) = base, tip
    dx, dy = tx - bx, ty - by
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    upper = smooth([base, (bx + dx * 0.42 + nx * width * 0.55, by + dy * 0.42 + ny * width * 0.55), tip])
    lower = smooth([tip, (bx + dx * 0.5 - nx * width * 0.45, by + dy * 0.5 - ny * width * 0.45), base])
    return upper + lower[1:-1]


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
    """Drawn in world units with y up, like the scene. seed keeps one picture's wobbles apart
    from another's."""

    def __init__(self, w, h, ppu, seed=""):
        self.w, self.h, self.ppu = w, h, ppu
        self.pw, self.ph = pixel_size(w, h, ppu)
        self.kx, self.ky = self.pw * SS / w, self.ph * SS / h
        self.img = Image.new("RGBA", (self.pw * SS, self.ph * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.seed, self.count = seed, 0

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

    # --- The hand: how calm a point is, a shape's own wobble, its inked outline
    def next_seed(self):
        self.count += 1
        return zlib.crc32(f"{self.seed}:{self.count}".encode())

    def calm(self, x, y):
        """1 well inside the picture, falling to 0 at its edges."""
        return max(0.0, min(1.0, min(x, self.w - x, y, self.h - y) / EDGE_CALM))

    def hand(self, pts, closed):
        """pts made dense and run a little off straight: each point moved across the path by
        the wobble, calmed near the picture's edges. Returns (x, y, along, nx, ny), with the
        path's normal: outward for a closed shape (whichever way round it was given)."""
        step = 2.0 / self.kx
        path = dense(pts, closed, step)
        n = len(path)
        if n < 2:
            return [(*path[0], 0.0, 1.0)] if path else []
        area = sum(path[i][0] * path[(i + 1) % n][1] - path[(i + 1) % n][0] * path[i][1] for i in range(n))
        turn = 1.0 if area >= 0 else -1.0
        w = wander(self.next_seed())
        amp = WOBBLE / self.ppu
        out = []
        for i, (x, y, s) in enumerate(path):
            a = path[i - 1] if (closed or i > 0) else path[i]
            b = path[(i + 1) % n] if (closed or i < n - 1) else path[i]
            dx, dy = b[0] - a[0], b[1] - a[1]
            d = math.hypot(dx, dy) or 1.0
            nx, ny = dy / d * turn, -dx / d * turn
            k = amp * w(s) * self.calm(x, y)
            out.append((x + nx * k, y + ny * k, s, nx, ny))
        return out

    def region(self, pix, margin):
        x0 = max(0, int(min(p[0] for p in pix) - margin))
        y0 = max(0, int(min(p[1] for p in pix) - margin))
        x1 = min(self.img.width, int(max(p[0] for p in pix) + margin) + 2)
        y1 = min(self.img.height, int(max(p[1] for p in pix) + margin) + 2)
        return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None

    def lay(self, area, alpha, colour):
        """Lay colour over the picture inside area, through alpha (an L image of area's size)."""
        colour = hex_rgba(colour)
        if colour[3] < 255:
            alpha = alpha.point(lambda v: v * colour[3] // 255)
        layer = Image.new("RGBA", alpha.size, colour[:3] + (255,))
        layer.putalpha(alpha)
        base = self.img.crop(area)
        self.img.paste(Image.alpha_composite(base, layer), area[:2])
        self.d = ImageDraw.Draw(self.img)

    def shape(self, pts, fill, line, width):
        """A closed shape through pts, filled, with its outline inked inside it: heavier along
        the underside, its weight wandering, its edge run a little off straight."""
        path = self.hand(pts, True)
        if len(path) < 3:
            return
        pix = [self.p(x, y) for x, y, *_ in path]
        area = self.region(pix, 2)
        if area is None:
            return
        local = [(x - area[0], y - area[1]) for x, y in pix]
        mask = Image.new("L", (area[2] - area[0], area[3] - area[1]), 0)
        ImageDraw.Draw(mask).polygon(local, fill=255)
        if fill:
            self.lay(area, mask, fill)
        if not line:
            return
        ink = Image.new("L", mask.size, 0)
        draw = ImageDraw.Draw(ink)
        w = wander(self.next_seed())
        last = None
        for (x, y), (wx, wy, s, nx, ny) in zip(local, path):
            r = width * (1 - HEAVY * ny + WANDER * w(s) * self.calm(wx, wy))
            rx, ry = r * self.kx, r * self.ky
            if last is not None and math.dist(last, (x, y)) < max(1.0, 0.3 * rx):
                continue
            last = (x, y)
            draw.ellipse([x - rx, y - ry, x + rx, y + ry], fill=255)
        self.lay(area, ImageChops.multiply(ink, mask), line)

    # --- Shapes
    def rect(self, x0, y0, x1, y1, fill=None, line=INK, width=0.014, r=0.0):
        if not line:
            fill = hex_rgba(fill) if fill else None
            self.paint(lambda d: d.rounded_rectangle(self.box(x0, y0, x1, y1), radius=self.px(r) if r else 0,
                                                     fill=fill), fill)
            return
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        if r <= 0:
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        else:
            pts = []
            for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
                k = max(3, int(r * self.kx / 3))
                pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / k)), cy + r * math.sin(math.radians(a0 + 90 * i / k)))
                        for i in range(k + 1)]
        self.shape(pts, fill, line, width)

    def ellipse(self, x0, y0, x1, y1, fill=None, line=INK, width=0.014):
        if not line:
            fill = hex_rgba(fill) if fill else None
            self.paint(lambda d: d.ellipse(self.box(x0, y0, x1, y1), fill=fill), fill)
            return
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        n = max(24, int(2 * math.pi * max(rx, ry) * self.kx / 3))
        self.shape([(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)],
                   fill, line, width)

    def poly(self, pts, fill=None, line=INK, width=0.014):
        if not line:
            fill = hex_rgba(fill) if fill else None
            self.paint(lambda d: d.polygon([self.p(x, y) for x, y in pts], fill=fill), fill)
            return
        self.shape(pts, fill, line, width)

    def line(self, pts, colour=INK, width=0.014):
        """A line, round at its ends and joints, its width wandering a little, run a little
        off straight."""
        path = self.hand(pts, False)
        if not path:
            return
        pix = [self.p(x, y) for x, y, *_ in path]
        half = width / 2 * (1 + LINE_WANDER)
        area = self.region(pix, half * max(self.kx, self.ky) + 2)
        if area is None:
            return
        mask = Image.new("L", (area[2] - area[0], area[3] - area[1]), 0)
        draw = ImageDraw.Draw(mask)
        w = wander(self.next_seed())
        last = None
        for (x, y), (wx, wy, s, *_) in zip(pix, path):
            r = width / 2 * (1 + LINE_WANDER * w(s) * self.calm(wx, wy))
            rx, ry = r * self.kx, r * self.ky
            x, y = x - area[0], y - area[1]
            if last is not None and math.dist(last, (x, y)) < max(0.7, 0.3 * rx) and (wx, wy) != path[-1][:2]:
                continue
            last = (x, y)
            draw.ellipse([x - rx, y - ry, x + rx, y + ry], fill=255)
        self.lay(area, mask, colour)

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
        """Blur the whole picture. Blurred premultiplied, so the see-through black around a
        shape does not darken its softened edge."""
        self.img = self.img.convert("RGBa").filter(ImageFilter.GaussianBlur(self.px(radius_units))).convert("RGBA")
        self.d = ImageDraw.Draw(self.img)

    def glow(self, cx, cy, radius, colour, alpha, fall=1.5, steps=96, squash=1.0):
        """A round glow of one colour, alpha at the centre, fading to nothing at radius: by
        (1 - d / radius) ** fall. Use it rather than soften for a glow on its own, with nothing
        behind it: a blur never quite reaches nothing, which shows the picture's square edge.
        squash makes it an oval, radius * squash tall: a shadow, or a pool of light."""
        mask = Image.new("L", self.img.size, 0)
        md = ImageDraw.Draw(mask)
        for i in range(steps, 0, -1):
            t = i / steps
            r, ry = radius * t, radius * t * squash
            md.ellipse(self.box(cx - r, cy - ry, cx + r, cy + ry), fill=round(alpha * (1 - t) ** fall))
        layer = Image.new("RGBA", self.img.size, hex_rgba(colour))
        layer.putalpha(mask)
        self.img = Image.alpha_composite(self.img, layer)
        self.d = ImageDraw.Draw(self.img)

    def result(self):
        return self.img.resize((self.pw, self.ph), Image.LANCZOS)


def grain(img, seed, ppu, wrap=False):
    """Paint's grain over a finished picture: broad blotches, then a fine speckle, each a
    little lighter or darker. Only the colour changes, never how see-through it is. With wrap,
    the grain repeats exactly at the picture's edges, so a tile still tiles."""
    rng = random.Random(zlib.crc32(("grain:" + seed).encode()))
    w, h = img.size
    total = None
    for cell, strength in GRAIN:
        cell_px = max(1.5, cell * ppu if cell < 1 else cell)
        gw, gh = max(2, round(w / cell_px)), max(2, round(h / cell_px))
        small = Image.frombytes("L", (gw, gh), rng.randbytes(gw * gh))
        if wrap:
            tiled = Image.new("L", (gw * 3, gh * 3))
            for i in range(3):
                for j in range(3):
                    tiled.paste(small, (i * gw, j * gh))
            noise = tiled.resize((w * 3, h * 3), Image.BICUBIC).crop((w, h, 2 * w, 2 * h))
        else:
            noise = small.resize((w, h), Image.BICUBIC)
        # the noise's spread is about 255 / 3.5 either way of the middle: scale to strength
        k = strength * 3.5 / 255
        part = ImageMath.lambda_eval(lambda e: (e["n"] - 127.5) * k, n=noise)
        total = part if total is None else ImageMath.lambda_eval(lambda e: e["a"] + e["b"], a=total, b=part)
    bands = img.split()
    rgb = [ImageMath.lambda_eval(lambda e: e["convert"](e["c"] * (1 + e["g"]), "L"), c=b, g=total) for b in bands[:3]]
    return Image.merge("RGBA", (*rgb, bands[3]))


# --- A level's pictures -------------------------------------------------------------------
META_TEMPLATE = os.path.join(REPO, "Assets/Art/Blockout/greybox-tile-white.png.meta")
FOLDER_META = ("fileFormatVersion: 2\nguid: {guid}\nfolderAsset: yes\nDefaultImporter:\n"
               "  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n")


class Pictures:
    """The pictures of one level, written under root (Assets/Art/<Level>). salt keeps the
    guids of one level's files apart from another's."""

    def __init__(self, root, salt):
        self.root, self.salt, self.assets = root, salt, {}

    def asset(self, name, folder, w, h, ppu, mode="stretch", border=0.0, grain=None):
        """Register a drawing. border is in world units, for sliced sprites. grain: whether
        the finished picture gets paint's grain - by default every one but a sliced one, whose
        middle is stretched (and its grain with it)."""
        assert name not in self.assets, f"two pictures are called {name}"

        def wrap(fn):
            self.assets[name] = dict(name=name, path=f"{self.root}/{folder}/{name}.png", w=w, h=h, ppu=ppu,
                                     mode=mode, border=border, draw=fn,
                                     grain=(mode != "slice") if grain is None else grain)
            return fn
        return wrap

    def __getitem__(self, name):
        return self.assets[name]

    def guid_for(self, path):
        return hashlib.md5((self.salt + path).encode()).hexdigest()

    def texture_meta(self, a, size):
        """The blockout tile's importer settings, with this texture's guid, scale and border.
        Bilinear filtering, full-rect meshes (tiling and slicing need them), and high-quality
        compression, which every size here allows since all are multiples of four."""
        t = open(META_TEMPLATE).read()
        guid = self.guid_for(a["path"])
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

    def write_folder_meta(self, folder):
        meta = os.path.join(REPO, folder + ".meta")
        if not os.path.exists(meta):
            open(meta, "w").write(FOLDER_META.format(guid=self.guid_for(folder)))

    def render(self, a):
        """One picture, finished: drawn, scaled down, grained."""
        c = Canvas(a["w"], a["h"], a["ppu"], seed=a["name"])
        a["draw"](c)
        img = c.result()
        if a.get("grain"):
            img = grain(img, a["name"], a["ppu"], wrap=a["mode"] == "tile")
        return img

    def write(self):
        self.write_folder_meta(self.root)
        for a in self.assets.values():
            img = self.render(a)
            path = os.path.join(REPO, a["path"])
            os.makedirs(os.path.dirname(path), exist_ok=True)
            self.write_folder_meta(os.path.dirname(a["path"]))
            img.save(path, optimize=True)
            open(path + ".meta", "w").write(self.texture_meta(a, img.size))
        print(f"{len(self.assets)} pictures in {self.root}")
