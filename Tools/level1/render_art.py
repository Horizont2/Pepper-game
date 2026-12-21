"""
Level 1 - The Kitchen. A picture of the built scene with its art, for the design document and
for a look at the art without opening Unity.

    python3 Tools/level1/render_art.py                      the whole level, in three rows
    python3 Tools/level1/render_art.py --open out.png       the same with the window open
    python3 Tools/level1/render_art.py --crop 60,73,-0.5,6.6 out.png

It reads Assets/Scenes/Lvl1.unity and draws every active sprite the way the SpriteRenderer would:
simple at the picture's own size, sliced (nine-sliced or stretched) over its size, or tiled from
its centre. It is a stand-in, not the Game view: no lights, no rotation, and no prefab instances
(the Pepper, the enemies, the pickups, the light shafts). Hazards show the phase the level starts
in. --open shows the window, the latch and the sprout as they end up.
"""

import glob
import math
import os
import re
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SCENE = os.path.join(REPO, "Assets", "Scenes", "Lvl1.unity")
OUT = os.path.join(REPO, "Docs", "img", "level1-art.png")

# Objects the window opening switches, and whether each is shown when it is open
OPENED = {"Shut": False, "Open": True, "Exit": True, "Up": False, "Down": True, "Sprout": True}


def field(rx, text):
    m = re.search(rx, text)
    return m and m.groups()


class Scene:
    def __init__(self, path):
        docs = re.split(r"(?m)^(?=--- !u!)", open(path).read())
        self.docs = {}
        for k, d in enumerate(docs):
            m = re.match(r"--- !u!(\d+) &(-?\d+)( stripped)?", d)
            if m and not m.group(3):
                self.docs[int(m.group(2))] = (int(m.group(1)), d, k)
        self.local, self.scale, self.father, self.active, self.name, self.tr_of = {}, {}, {}, {}, {}, {}
        for f, (kind, d, _) in self.docs.items():
            if kind == 4:
                self.local[f] = tuple(map(float, field(r"m_LocalPosition: \{x: ([-\d.e]+), y: ([-\d.e]+)", d)))
                self.scale[f] = tuple(map(float, field(r"m_LocalScale: \{x: ([-\d.e]+), y: ([-\d.e]+)", d)))
                self.father[f] = int(field(r"m_Father: \{fileID: (-?\d+)", d)[0])
            elif kind == 1:
                self.active[f] = d.rstrip().endswith("m_IsActive: 1")
                self.name[f] = field(r"m_Name: (.*)", d)[0]
                for c in map(int, re.findall(r"component: \{fileID: (-?\d+)", d)):
                    if self.docs.get(c, (0,))[0] == 4:
                        self.tr_of[f] = c
        self.go_of = {tr: go for go, tr in self.tr_of.items()}

    def world(self, tr):
        """World position and signed scale; rotation is left out."""
        x, y = self.local[tr]
        sx, sy = self.scale[tr]
        p = self.father[tr]
        while p in self.local:
            px, py = self.local[p]
            psx, psy = self.scale[p]
            x, y, sx, sy = px + x * psx, py + y * psy, sx * psx, sy * psy
            p = self.father[p]
        return x, y, sx, sy

    def shown(self, tr, opened):
        chain = []
        while tr in self.local:
            chain.append(self.go_of.get(tr))
            tr = self.father[tr]
        # Only the quest's objects open: the knife has an Up and a Down of its own
        opened = opened and "Quest" in (self.name.get(go) for go in chain)
        for go in chain:
            name = self.name.get(go)
            if opened and name in OPENED:
                if not OPENED[name]:
                    return False
            elif not self.active.get(go, True):
                return False
        return True


def textures():
    """Every sprite texture in the project, by guid: its file, scale and nine-slice border."""
    out = {}
    for meta in glob.glob(os.path.join(REPO, "Assets", "**", "*.png.meta"), recursive=True):
        text = open(meta).read()
        guid = re.search(r"^guid: (\w+)", text, re.M).group(1)
        ppu = re.search(r"spritePixelsToUnits: ([\d.]+)", text)
        border = re.search(r"spriteBorder: \{x: (\d+), y: (\d+), z: (\d+), w: (\d+)\}", text)
        if ppu:
            out[guid] = dict(path=meta[:-5], ppu=float(ppu.group(1)),
                             border=tuple(map(int, border.groups())) if border else (0, 0, 0, 0))
    return out


def nine_slice(img, border, w, h):
    """Unity's border is left, bottom, right, top in pixels; the image's rows run top down."""
    left, bottom, right, top = border
    xs = ([0, left, img.width - right, img.width], [0, left, max(left, w - right), w])
    ys = ([0, top, img.height - bottom, img.height], [0, top, max(top, h - bottom), h])
    out = Image.new("RGBA", (max(1, w), max(1, h)))
    for i in range(3):
        for j in range(3):
            src = (xs[0][i], ys[0][j], xs[0][i + 1], ys[0][j + 1])
            dw, dh = xs[1][i + 1] - xs[1][i], ys[1][j + 1] - ys[1][j]
            if src[2] > src[0] and src[3] > src[1] and dw > 0 and dh > 0:
                out.paste(img.crop(src).resize((dw, dh), Image.BILINEAR), (xs[1][i], ys[1][j]))
    return out


def tiled(img, w, h):
    """Tiles laid out from the centre, as a centre-pivot sprite tiles."""
    out = Image.new("RGBA", (max(1, w), max(1, h)))
    ox, oy = w / 2 - img.width / 2, h / 2 - img.height / 2
    for ix in range(-math.ceil(ox / img.width) - 1, math.ceil(ox / img.width) + 2):
        for iy in range(-math.ceil(oy / img.height) - 1, math.ceil(oy / img.height) + 2):
            out.paste(img, (int(round(ox + ix * img.width)), int(round(oy + iy * img.height))))
    return out


def render(scene_path, out_path, crop=None, opened=False, rows=1, scale=None):
    scene, tex, cache = Scene(scene_path), textures(), {}
    x0, x1, y0, y1 = crop or (-4.5, 73.5, -2.2, 6.8)
    s = scale or (90 if crop else 36)
    canvas = Image.new("RGBA", (int((x1 - x0) * s), int((y1 - y0) * s)), (40, 40, 40, 255))

    sprites = []
    for f, (kind, d, k) in scene.docs.items():
        if kind != 212:
            continue
        tr = scene.tr_of.get(int(field(r"m_GameObject: \{fileID: (-?\d+)", d)[0]))
        guid = field(r"m_Sprite: \{fileID: \d+, guid: (\w+)", d)
        if tr is None or not guid or guid[0] not in tex or not scene.shown(tr, opened):
            continue
        sprites.append((int(field(r"m_SortingOrder: (-?\d+)", d)[0]), k, tr, guid[0],
                        tuple(float(v) for v in field(r"m_Color: \{r: ([\d.]+), g: ([\d.]+), b: ([\d.]+), a: ([\d.]+)", d)),
                        tuple(map(float, field(r"m_Size: \{x: ([\d.]+), y: ([\d.]+)", d))),
                        int(field(r"m_DrawMode: (\d)", d)[0])))
    sprites.sort(key=lambda sp: sp[:2])

    for _, _, tr, guid, tint, size, mode in sprites:
        info = tex[guid]
        if guid not in cache:
            cache[guid] = Image.open(info["path"]).convert("RGBA")
        img, ppu = cache[guid], info["ppu"]
        if mode == 0:
            w, h, pic = img.width / ppu, img.height / ppu, img
        else:
            w, h = size
            px = (int(round(w * ppu)), int(round(h * ppu)))
            pic = tiled(img, *px) if mode == 2 else nine_slice(img, info["border"], *px) if any(info["border"]) else img
        x, y, sx, sy = scene.world(tr)
        out_w, out_h = int(round(abs(w * sx) * s)), int(round(abs(h * sy) * s))
        if out_w < 1 or out_h < 1:
            continue
        pic = pic.resize((out_w, out_h), Image.BILINEAR)
        if sx < 0:
            pic = pic.transpose(Image.FLIP_LEFT_RIGHT)
        if sy < 0:
            pic = pic.transpose(Image.FLIP_TOP_BOTTOM)
        if tint != (1, 1, 1, 1):
            pic = Image.merge("RGBA", [c.point(lambda v, m=m: int(v * m)) for c, m in zip(pic.split(), tint)])
        layer = Image.new("RGBA", canvas.size)
        layer.paste(pic, (int(round((x - x0) * s - out_w / 2)), int(round((y1 - y) * s - out_h / 2))))
        canvas = Image.alpha_composite(canvas, layer)

    canvas = canvas.convert("RGB")
    if rows > 1:
        width = canvas.width // rows
        stacked = Image.new("RGB", (width, canvas.height * rows + 8 * (rows - 1)), (20, 20, 20))
        for r in range(rows):
            stacked.paste(canvas.crop((r * width, 0, (r + 1) * width, canvas.height)), (0, r * (canvas.height + 8)))
        canvas = stacked
    canvas.save(out_path)
    return canvas.size, len(sprites)


def main():
    args = sys.argv[1:]
    opened = "--open" in args
    crop = None
    if "--crop" in args:
        crop = tuple(map(float, args[args.index("--crop") + 1].split(",")))
        args.remove(args[args.index("--crop") + 1])
    paths = [a for a in args if not a.startswith("--")]
    out = paths[0] if paths else OUT
    size, count = render(SCENE, out, crop=crop, opened=opened, rows=1 if crop else 3)
    print(f"{count} sprites, {size[0]} x {size[1]} px, in {os.path.relpath(out, REPO)}")


if __name__ == "__main__":
    main()
