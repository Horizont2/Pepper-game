"""
A sheet of every animal's frames, for the team to look over: Docs/img/animals.png.

    python3 Tools/animals/render_animals.py

One row per animal, its frames in the order they play (walk, attack, hurt, die), each on the
same ground line, with the box its collider is fitted to drawn faintly.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from PIL import Image, ImageDraw  # noqa: E402

import draw_animals  # noqa: E402
from levelkit import REPO  # noqa: E402

OUT = os.path.join(REPO, "Docs/img/animals.png")
SCALE = 0.6                 # of the frames' own pixels
BACK, GROUND, BOX, TEXT = (236, 226, 212), (176, 150, 120), (200, 120, 90), (59, 42, 34)


def main():
    rows = []
    for animal, spec in draw_animals.ANIMALS.items():
        poses, _ = spec["frames"]
        cells = []
        for anim, frames in poses.items():
            for i in range(len(frames)):
                a = draw_animals.ASSETS[draw_animals.frame_name(animal, anim, i)]
                img = Image.open(os.path.join(REPO, a["path"])).convert("RGBA")
                cells.append((f"{anim} {i}", img.resize((int(img.width * SCALE), int(img.height * SCALE)))))
        rows.append((animal, spec, cells))
    pad, label_w = 10, 110
    width = label_w + max(sum(c.width + pad for _, c in cells) for _, _, cells in rows) + pad
    height = sum(max(c.height for _, c in cells) + 30 for _, _, cells in rows) + pad
    sheet = Image.new("RGBA", (width, height), BACK)
    d = ImageDraw.Draw(sheet)
    y = pad
    for animal, spec, cells in rows:
        h = max(c.height for _, c in cells)
        d.text((pad, y + h // 2 - 6), animal, fill=TEXT)
        x = label_w
        ppu = draw_animals.PPU * SCALE
        for label, img in cells:
            top = y + h - img.height
            feet = top + img.height - draw_animals.FOOT * ppu
            d.line([(x, feet), (x + img.width, feet)], fill=GROUND, width=2)
            bx0, bx1, by1 = spec["body"]
            bx0, bx1 = bx0 + spec["frame"]["shift"], bx1 + spec["frame"]["shift"]
            d.rectangle([x + bx0 * ppu, feet - by1 * ppu, x + bx1 * ppu, feet], outline=BOX)
            sheet.alpha_composite(img, (x, top))
            d.text((x, y + h + 4), label, fill=TEXT)
            x += img.width + pad
        y += h + 30
    sheet.save(OUT)
    print(f"{sum(len(c) for _, _, c in rows)} frames, {width} x {height} px, in {os.path.relpath(OUT, REPO)}")


if __name__ == "__main__":
    main()
