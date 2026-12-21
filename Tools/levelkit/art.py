"""
Drawing a level's pictures from code, in the agreed look (Docs/img/level1-style-mock.png):
flat shapes, a soft dark-brown outline, a lit top edge and a shaded bottom one.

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

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:     # a build reads the picture list only, which needs no drawing
    Image = ImageChops = ImageDraw = ImageFilter = None

from . import REPO

SS = 4                  # supersampling: drawn four times larger, then scaled down smoothly
INK = "#3B2A22"         # the outline every level shares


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

    def glow(self, cx, cy, radius, colour, alpha, fall=1.5, steps=96):
        """A round glow of one colour, alpha at the centre, fading to nothing at radius: by
        (1 - d / radius) ** fall. Use it rather than soften for a glow on its own, with nothing
        behind it: a blur mixes the empty black around a see-through shape into its edge, which
        darkens it, and never quite reaches nothing, which shows the picture's square edge."""
        mask = Image.new("L", self.img.size, 0)
        md = ImageDraw.Draw(mask)
        for i in range(steps, 0, -1):
            t = i / steps
            r = radius * t
            md.ellipse(self.box(cx - r, cy - r, cx + r, cy + r), fill=round(alpha * (1 - t) ** fall))
        layer = Image.new("RGBA", self.img.size, hex_rgba(colour))
        layer.putalpha(mask)
        self.img = Image.alpha_composite(self.img, layer)
        self.d = ImageDraw.Draw(self.img)

    def result(self):
        return self.img.resize((self.pw, self.ph), Image.LANCZOS)


# --- A level's pictures -------------------------------------------------------------------
META_TEMPLATE = os.path.join(REPO, "Assets/Art/Blockout/greybox-tile-white.png.meta")
FOLDER_META = ("fileFormatVersion: 2\nguid: {guid}\nfolderAsset: yes\nDefaultImporter:\n"
               "  externalObjects: {{}}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n")


class Pictures:
    """The pictures of one level, written under root (Assets/Art/<Level>). salt keeps the
    guids of one level's files apart from another's."""

    def __init__(self, root, salt):
        self.root, self.salt, self.assets = root, salt, {}

    def asset(self, name, folder, w, h, ppu, mode="stretch", border=0.0):
        """Register a drawing. border is in world units, for sliced sprites."""
        assert name not in self.assets, f"two pictures are called {name}"

        def wrap(fn):
            self.assets[name] = dict(name=name, path=f"{self.root}/{folder}/{name}.png", w=w, h=h, ppu=ppu,
                                     mode=mode, border=border, draw=fn)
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

    def write(self):
        self.write_folder_meta(self.root)
        for a in self.assets.values():
            c = Canvas(a["w"], a["h"], a["ppu"])
            a["draw"](c)
            img = c.result()
            path = os.path.join(REPO, a["path"])
            os.makedirs(os.path.dirname(path), exist_ok=True)
            self.write_folder_meta(os.path.dirname(a["path"]))
            img.save(path, optimize=True)
            open(path + ".meta", "w").write(self.texture_meta(a, img.size))
        print(f"{len(self.assets)} pictures in {self.root}")
