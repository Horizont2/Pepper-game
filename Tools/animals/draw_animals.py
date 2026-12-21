"""
The street's and the field's animals, drawn frame by frame into Assets/Art/Animals.

    python3 Tools/animals/draw_animals.py

Each animal is drawn in the look every level shares (levelkit/art.py): flat shapes, the ink
outline, a lit top edge. Every frame of one animal is the same size, its feet on the same
line, so the sprite's centre pivot keeps it standing still from frame to frame. All of them
face right (spriteFacesRight on the enemy).

    walk    a loop, played all the time it is not doing something else
    attack  the wind-up, the strike and the recovery, timed to its ToasterAI
    hurt    one flinch, on every hit (HitFeedback)
    die     keeling over and lying still (EnemyDeath)

build_animals.py turns the frames into clips, an animator and an enemy prefab per animal.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from levelkit.art import INK, Canvas, Pictures, mix  # noqa: E402

try:
    from PIL import Image, ImageDraw
except ImportError:     # a build reads the picture list only, which needs no drawing
    Image = ImageDraw = None

PICTURES = Pictures("Assets/Art/Animals", "pepper-animals-art:")
ASSETS = PICTURES.assets
PPU = 256
FOOT = 0.03                 # the feet's line, above the frame's bottom edge
LINE = 0.014                # the outline's width


# --- A pen that can turn the whole animal over ----------------------------------------------
class Pen:
    """Draws on a canvas through a turn about a point and a shift, so a pose can lean, fall
    and lie on its back with the same drawing code. Round shapes are drawn as polygons, so they
    turn too."""

    def __init__(self, c, pivot=(0.0, 0.0), angle=0.0, shift=(0.0, 0.0)):
        self.c, self.pivot, self.shift = c, pivot, shift
        self.ca, self.sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    def pt(self, x, y):
        px, py = self.pivot
        dx, dy = x - px, y - py
        return (px + dx * self.ca - dy * self.sa + self.shift[0], py + dx * self.sa + dy * self.ca + self.shift[1])

    def ell(self, cx, cy, rx, ry, fill, line=INK, width=LINE, tilt=0.0, n=40):
        ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append(self.pt(cx + x * ct - y * st, cy + x * st + y * ct))
        self.c.poly(pts, fill=fill, line=line, width=width)

    def poly(self, pts, fill, line=INK, width=LINE):
        self.c.poly([self.pt(x, y) for x, y in pts], fill=fill, line=line, width=width)

    def line(self, pts, colour=INK, width=LINE):
        self.c.line([self.pt(x, y) for x, y in pts], colour=colour, width=width)

    def limb(self, pts, colour, width):
        """A leg or a tail: a thick stroke in its colour with the ink round it."""
        self.line(pts, INK, width + 2 * LINE)
        self.line(pts, colour, width)

    def eye(self, x, y, r, look, white="#FFFFFF", iris=INK):
        """open, squeezed shut (a flinch), or crossed out (out cold)."""
        if look == "open":
            self.ell(x, y, r, r, iris, line=None)
            self.ell(x + r * 0.35, y + r * 0.35, r * 0.35, r * 0.35, white, line=None)
        elif look == "squeeze":
            self.line([(x - r, y + r * 0.8), (x + r * 0.6, y), (x - r, y - r * 0.8)], INK, LINE * 1.3)
        else:
            k = r * 0.9
            self.line([(x - k, y - k), (x + k, y + k)], INK, LINE * 1.3)
            self.line([(x - k, y + k), (x + k, y - k)], INK, LINE * 1.3)


def tilted(c, pose, centre):
    """The pen for a pose: leaning by pose['lean'] about centre, shifted by pose['shift'] and
    by the frame's own offset, which puts the animal's body in the middle of the frame."""
    sx, sy = pose.get("shift", (0.0, 0.0))
    bx, by = pose.get("base", (0.0, 0.0))
    return Pen(c, centre, pose.get("lean", 0.0), (sx + bx, sy + by))


# --- Birds: the pigeon and the crow -------------------------------------------------------
def bird(c, look, pose):
    """A bird side on, facing right: tail, body, the folded wing with its bars, neck, head,
    beak and legs. look holds its colours and proportions, pose where its parts are."""
    s = look["scale"]
    p = tilted(c, pose, (0.36 * s, 0.25 * s))
    hx, hy = pose.get("head", (0.0, 0.0))
    wing = pose.get("wing", 0.0)            # 0 folded, 1 spread wide
    puff = pose.get("puff", 1.0)
    legs = pose.get("legs", (0.0, 0.0))      # each foot's x offset
    lift = pose.get("lift", (0.0, 0.0))      # each foot's height off the ground
    body = look["body"]
    hip_y = FOOT + 0.13 * s

    # The far leg, then the near one, behind the body
    for k, (dx, up) in enumerate(zip(legs, lift)):
        hip = (0.33 * s + k * 0.05 * s, hip_y + 0.02 * s)
        knee = (hip[0] + dx * 0.5 + 0.015 * s, FOOT + 0.07 * s + up * 0.6)
        foot = (hip[0] + dx, FOOT + up)
        colour = look["legs"] if k else mix(look["legs"], INK, 0.2)
        p.limb([hip, knee, foot], colour, 0.022 * s)
        p.limb([foot, (foot[0] + 0.05 * s, foot[1])], colour, 0.016 * s)
    # Tail: a fan out behind
    tail = look["tail"]
    p.poly([(0.22 * s, 0.30 * s), (0.02 * s, 0.24 * s + look["tail_up"]), (0.0, 0.18 * s + look["tail_up"]),
            (0.2 * s, 0.2 * s)], tail)
    # Body
    bx, by = 0.33 * s, 0.25 * s
    p.ell(bx, by, 0.19 * s * puff, 0.13 * s * puff, body, tilt=12)
    p.ell(bx + 0.06 * s, by - 0.04 * s, 0.12 * s, 0.07 * s, look["belly"], line=None, tilt=20)
    # Neck and head
    nx, ny = 0.46 * s + hx * 0.5, 0.36 * s + hy * 0.5
    headx, heady = 0.5 * s + hx, 0.46 * s + hy
    p.poly([(0.38 * s, 0.33 * s), (nx - 0.06 * s, ny + 0.02 * s), (headx - 0.04 * s, heady),
            (headx + 0.05 * s, heady - 0.03 * s), (nx + 0.07 * s, ny - 0.04 * s), (0.47 * s, 0.24 * s)],
           look["neck"], line=None)
    if look.get("sheen"):
        p.ell(nx + 0.01 * s, ny - 0.01 * s, 0.05 * s, 0.035 * s, look["sheen"], line=None, tilt=60)
    r = look["head_r"] * s
    p.ell(headx, heady, r, r * 0.92, look["head"])
    # Beak, the cere over it, and the eye
    bl = look["beak_len"] * s
    p.poly([(headx + r * 0.7, heady + r * 0.25), (headx + r * 0.7 + bl, heady - r * 0.12),
            (headx + r * 0.75, heady - r * 0.35)], look["beak"])
    if look.get("cere"):
        p.ell(headx + r * 0.8, heady + r * 0.18, r * 0.2, r * 0.12, look["cere"], line=None)
    p.eye(headx + r * 0.25, heady + r * 0.2, r * 0.26, pose.get("eye", "open"), iris=look["eye"])
    if pose.get("eye", "open") == "open" and look["eye"] != INK:
        p.ell(headx + r * 0.27, heady + r * 0.2, r * 0.11, r * 0.11, INK, line=None)
    # The wing over the body: folded, or raised and spread for the strike
    wx, wy = 0.3 * s, 0.28 * s
    if wing > 0:
        # Raised up and back from the shoulder, the long feathers fanned at its end
        shoulder = (wx + 0.07 * s, wy + 0.05 * s)
        a = math.radians(160 - 35 * wing)
        length = (0.2 + 0.08 * wing) * s
        along = (math.cos(a), math.sin(a))
        across = (-along[1], along[0])
        tip = (shoulder[0] + along[0] * length, shoulder[1] + along[1] * length)
        edge = [shoulder, (shoulder[0] + along[0] * length * 0.5 + across[0] * 0.05 * s,
                           shoulder[1] + along[1] * length * 0.5 + across[1] * 0.05 * s), tip]
        trail = []
        for k in range(4):
            f = 1.0 - 0.2 * k
            base = (shoulder[0] + along[0] * length * f * 0.9, shoulder[1] + along[1] * length * f * 0.9)
            trail.append((base[0] - across[0] * 0.1 * s * (0.6 + 0.4 * k / 3) + along[0] * 0.02 * s,
                          base[1] - across[1] * 0.1 * s * (0.6 + 0.4 * k / 3) + along[1] * 0.02 * s))
            trail.append((base[0] - across[0] * 0.035 * s - along[0] * 0.03 * s,
                          base[1] - across[1] * 0.035 * s - along[1] * 0.03 * s))
        p.poly(edge + trail + [(wx - 0.05 * s, wy - 0.02 * s)], look["wing"])
        for k in range(3):
            f = 0.45 + 0.17 * k
            a0 = (shoulder[0] + along[0] * length * f, shoulder[1] + along[1] * length * f)
            p.line([a0, (a0[0] - across[0] * 0.05 * s, a0[1] - across[1] * 0.05 * s)], look["bars"], 0.012 * s)
    else:
        p.ell(wx, wy, 0.15 * s, 0.085 * s, look["wing"], tilt=8)
        for k in range(2):
            x = wx - 0.02 * s + k * 0.05 * s
            p.line([(x, wy - 0.05 * s), (x - 0.03 * s, wy + 0.03 * s)], look["bars"], 0.018 * s)
        p.line([(wx - 0.12 * s, wy + 0.05 * s), (wx + 0.08 * s, wy + 0.07 * s)], mix(look["wing"], "#FFFFFF", 0.3),
               0.012 * s)
    for fx, fy, fa in pose.get("feathers", ()):
        p.ell(fx * s, fy * s, 0.035 * s, 0.014 * s, look["wing"], width=0.01, tilt=fa)


PIGEON = dict(scale=1.0, body="#929BB8", belly="#A5ADC6", wing="#7C85A4", bars="#4B5270", tail="#5F6684",
              neck="#6E9E8E", sheen="#8E72A8", head="#8D96B4", head_r=0.072, beak="#4A4450", beak_len=0.05,
              cere="#ECE6EC", eye="#F0A040", legs="#D97A8A", tail_up=0.0)
CROW = dict(scale=1.25, body="#34313F", belly="#3E3B4B", wing="#2A2834", bars="#55617F", tail="#24222C",
            neck="#34313F", sheen="#4E5C7E", head="#34313F", head_r=0.07, beak="#3B3742", beak_len=0.085,
            cere=None, eye=INK, legs="#3B3742", tail_up=0.02)


def bird_frames(look):
    walk = [dict(head=(0.035, 0.0), legs=(0.05, -0.04), lift=(0.0, 0.03)),
            dict(head=(0.035, -0.01), legs=(0.02, -0.01)),
            dict(head=(-0.015, 0.005), legs=(-0.04, 0.05), lift=(0.03, 0.0)),
            dict(head=(0.0, 0.0), legs=(-0.01, 0.02))]
    attack = [dict(head=(-0.05, 0.035), lean=6, wing=0.6, legs=(-0.02, 0.03)),
              dict(head=(0.11, -0.14), lean=-24, wing=1.0, legs=(0.03, -0.02), shift=(0.03, 0.0)),
              dict(head=(0.05, -0.05), lean=-10, wing=0.3)]
    hurt = [dict(head=(-0.05, -0.02), lean=12, puff=1.12, eye="squeeze", legs=(-0.03, 0.02),
                 feathers=((0.2, 0.42, 30), (0.5, 0.5, -20), (0.12, 0.32, 70)))]
    die = [dict(head=(-0.04, -0.02), lean=16, puff=1.1, eye="squeeze"),
           dict(head=(-0.03, -0.04), eye="x", wing=0.4, fall=80),
           dict(head=(0.0, -0.03), eye="x", legs=(0.03, 0.06), fall=180)]
    return dict(walk=walk, attack=attack, hurt=hurt, die=die), lambda c, pose: bird(c, look, pose)


# --- The cat ------------------------------------------------------------------------------
CAT = dict(fur="#D98B50", fur_dark="#B66A35", cream="#F3DCBC", nose="#E08A8A", eye="#A6C95E", ear="#E9A3A0")


def cat(c, pose):
    """A ginger tabby side on, facing right, on four legs, its tail up behind."""
    p = tilted(c, pose, (0.55, 0.32))
    crouch = pose.get("crouch", 0.0)
    legs = pose.get("legs", (0.0, 0.0, 0.0, 0.0))     # far back, near back, far front, near front: x offsets
    lift = pose.get("lift", (0.0, 0.0, 0.0, 0.0))
    swipe = pose.get("swipe")                           # the near front paw's reach, or None
    tail = pose.get("tail", 0.0)
    arch = pose.get("arch", 0.0)
    hx, hy = pose.get("head", (0.0, 0.0))
    body_y = 0.33 - crouch
    hips = [(0.33, body_y - 0.05), (0.37, body_y - 0.06), (0.7, body_y - 0.05), (0.74, body_y - 0.06)]

    def leg(k):
        hx_, hy_ = hips[k]
        foot = (hx_ + legs[k], FOOT + lift[k])
        colour = CAT["fur_dark"] if k % 2 == 0 else CAT["fur"]
        if k == 3 and swipe is not None:
            foot = (hx_ + swipe, hy_ + 0.02)
        knee = ((hx_ + foot[0]) / 2 + (0.02 if k < 2 else -0.01), (hy_ + foot[1]) / 2)
        p.limb([(hx_, hy_), knee, foot], colour, 0.05)
        p.ell(foot[0] + 0.015, foot[1] + 0.015, 0.035, 0.022, CAT["cream"] if k % 2 else colour, width=0.012)
        if k == 3 and swipe is not None and swipe > 0.15:
            for j in range(3):
                p.line([(foot[0] + 0.04, foot[1] + 0.02 - j * 0.015), (foot[0] + 0.075, foot[1] + 0.005 - j * 0.02)],
                       "#FFFFFF", 0.008)

    leg(0)
    leg(2)
    # Tail, from the rump up and over in a curve
    sway = tail * 0.06
    p.limb([(0.24, body_y + 0.04), (0.12, body_y + 0.14), (0.1 + sway, body_y + 0.3), (0.16 + sway * 1.5, body_y + 0.4)],
           CAT["fur"], 0.05)
    p.line([(0.11 + sway, body_y + 0.27), (0.13 + sway, body_y + 0.29)], CAT["fur_dark"], 0.03)
    # Body, with an arch for the hiss
    top = body_y + 0.13 + arch
    p.poly([(0.22, body_y), (0.24, body_y + 0.09), (0.36, top), (0.55, top + 0.01 - arch * 0.3), (0.74, body_y + 0.12),
            (0.82, body_y + 0.04), (0.78, body_y - 0.08), (0.5, body_y - 0.1), (0.28, body_y - 0.08)], CAT["fur"])
    p.poly([(0.42, body_y - 0.09), (0.7, body_y - 0.08), (0.62, body_y - 0.03), (0.47, body_y - 0.04)], CAT["cream"],
           line=None)
    for k in range(4):
        x = 0.34 + k * 0.1
        p.line([(x, top - 0.005 - arch * 0.5 * (1 - abs(k - 1.5) / 2)), (x + 0.03, top - 0.07)], CAT["fur_dark"], 0.025)
    p.line([(0.3, body_y + 0.1), (0.6, top - 0.005)], mix(CAT["fur"], "#FFFFFF", 0.3), 0.014)
    leg(1)
    p.ell(0.36, body_y - 0.01, 0.085, 0.075, CAT["fur"], tilt=-20)       # the near haunch
    p.line([(0.31, body_y + 0.02), (0.36, body_y + 0.04)], CAT["fur_dark"], 0.02)
    leg(3)
    # Head, ears, muzzle
    cx, cy = 0.86 + hx, 0.47 - crouch + hy
    ears = pose.get("ears", 0.0)        # 0 up, 1 flat back
    for ex, lean_ in ((-0.07, 0.0), (0.04, 0.02)):
        base0, base1 = (cx + ex - 0.03, cy + 0.08), (cx + ex + 0.05, cy + 0.09)
        tip = (cx + ex + 0.01 - 0.06 * ears + lean_, cy + 0.19 - 0.08 * ears)
        p.poly([base0, tip, base1], CAT["fur"])
        p.poly([(base0[0] + 0.015, base0[1] + 0.01), (tip[0], tip[1] - 0.03), (base1[0] - 0.015, base1[1] + 0.01)],
               CAT["ear"], line=None)
    p.ell(cx, cy, 0.125, 0.11, CAT["fur"])
    p.line([(cx - 0.05, cy + 0.1), (cx - 0.04, cy + 0.06)], CAT["fur_dark"], 0.02)
    p.line([(cx - 0.01, cy + 0.105), (cx - 0.005, cy + 0.065)], CAT["fur_dark"], 0.02)
    p.ell(cx + 0.08, cy - 0.035, 0.065, 0.05, CAT["cream"], line=None)
    p.ell(cx + 0.12, cy - 0.01, 0.018, 0.013, CAT["nose"], line=None)
    if pose.get("hiss"):
        p.poly([(cx + 0.05, cy - 0.06), (cx + 0.13, cy - 0.05), (cx + 0.1, cy - 0.1)], "#7A3B3B", width=0.01)
        p.line([(cx + 0.07, cy - 0.06), (cx + 0.075, cy - 0.075)], "#FFFFFF", 0.01)
    for wy in (-0.02, -0.04):
        p.line([(cx + 0.13, cy + wy), (cx + 0.22, cy + wy * 1.6)], "#FFF4E2", 0.006)
    look = pose.get("eye", "open")
    if look == "open":
        p.ell(cx + 0.045, cy + 0.025, 0.028, 0.032, CAT["eye"], width=0.01)
        p.ell(cx + 0.052, cy + 0.025, 0.008, 0.026, INK, line=None)
    else:
        p.eye(cx + 0.045, cy + 0.025, 0.028, look)


def cat_frames():
    walk = [dict(legs=(0.04, -0.04, -0.04, 0.04), lift=(0.0, 0.03, 0.03, 0.0), tail=0.0),
            dict(legs=(0.0, 0.0, 0.0, 0.0), tail=0.4),
            dict(legs=(-0.04, 0.04, 0.04, -0.04), lift=(0.03, 0.0, 0.0, 0.03), tail=0.8),
            dict(legs=(0.0, 0.0, 0.0, 0.0), tail=0.4, head=(0.0, -0.01))]
    attack = [dict(crouch=0.05, swipe=0.05, ears=0.7, hiss=True, head=(-0.02, 0.0), lean=4, tail=-0.4),
              dict(swipe=0.24, ears=0.3, hiss=True, head=(0.04, 0.0), lean=-6, shift=(0.04, 0.0)),
              dict(crouch=0.02, ears=0.2, head=(0.02, 0.0))]
    hurt = [dict(arch=0.07, ears=1.0, eye="squeeze", head=(-0.03, -0.02), lean=6, tail=-0.8, crouch=0.02)]
    die = [dict(arch=0.04, ears=1.0, eye="squeeze", lean=8),
           dict(ears=1.0, eye="x", tail=-0.5, fall=70),
           dict(ears=1.0, eye="x", legs=(0.06, 0.04, -0.04, -0.06), tail=-0.8, fall=180)]
    return dict(walk=walk, attack=attack, hurt=hurt, die=die), cat


# --- The beetle ---------------------------------------------------------------------------
BEETLE = dict(shell="#3D3956", shell_light="#7F7AAE", shell_dark="#2A2740", legs="#2A2740", horn="#4A4566")


def beetle(c, pose):
    """A rhinoceros beetle side on, facing right: a high glossy shell, a horn, six legs."""
    p = tilted(c, pose, (0.22, 0.12))
    legs = pose.get("legs", (0.0,) * 6)
    lift = pose.get("lift", (0.0,) * 6)
    horn = pose.get("horn", 0.0)            # turned up (+) or thrust down (-)
    # The far legs, behind
    hips = [(0.14, 0.09), (0.22, 0.08), (0.3, 0.08)]
    for k, (hx, hy) in enumerate(hips):
        foot = (hx - 0.05 + k * 0.05 + legs[k], FOOT + lift[k])
        p.limb([(hx, hy), (hx - 0.03 + k * 0.03 + legs[k] * 0.5, hy + 0.04), foot], mix(BEETLE["legs"], "#000000", 0.2), 0.014)
    # Head and horn
    hx, hy = 0.38, 0.11
    p.ell(hx, hy, 0.06, 0.05, BEETLE["shell_dark"])
    a = math.radians(30 + horn)
    tip = (hx + 0.04 + 0.11 * math.cos(a), hy + 0.02 + 0.11 * math.sin(a))
    p.poly([(hx + 0.02, hy + 0.04), tip, (hx + 0.06, hy - 0.0)], BEETLE["horn"])
    p.line([(hx + 0.035, hy + 0.035), (tip[0] - 0.02, tip[1] - 0.015)], BEETLE["shell_light"], 0.008)
    p.line([(hx + 0.04, hy - 0.02), (hx + 0.08, hy - 0.04), (hx + 0.1, hy - 0.035)], INK, 0.008)
    p.eye(hx + 0.015, hy + 0.01, 0.014, pose.get("eye", "open"), white="#D9D6F0")
    # The shell: a dome, its seam, and the shine on it
    p.poly([(0.06, 0.08), (0.08, 0.15), (0.16, 0.21), (0.26, 0.22), (0.34, 0.17), (0.36, 0.09), (0.3, 0.05),
            (0.1, 0.05)], BEETLE["shell"])
    p.line([(0.33, 0.16), (0.12, 0.1)], BEETLE["shell_dark"], 0.01)
    p.line([(0.12, 0.16), (0.2, 0.2), (0.27, 0.2)], BEETLE["shell_light"], 0.018)
    p.ell(0.15, 0.17, 0.02, 0.01, "#C9C6F0", line=None, tilt=25)
    # The near legs
    for k, (hx_, hy_) in enumerate(hips):
        foot = (hx_ - 0.03 + k * 0.06 + legs[3 + k], FOOT + lift[3 + k])
        knee = (hx_ + 0.01 + k * 0.03 + legs[3 + k] * 0.5, hy_ + 0.03)
        p.limb([(hx_ + 0.01, hy_ - 0.01), knee, foot], BEETLE["legs"], 0.016)


def beetle_frames():
    a, b = (0.025, -0.025, 0.025, -0.025, 0.025, -0.025), (-0.025, 0.025, -0.025, 0.025, -0.025, 0.025)
    up_a, up_b = (0.0, 0.015, 0.0, 0.015, 0.0, 0.015), (0.015, 0.0, 0.015, 0.0, 0.015, 0.0)
    walk = [dict(legs=a, lift=up_a), dict(legs=(0.0,) * 6), dict(legs=b, lift=up_b), dict(legs=(0.0,) * 6, shift=(0.0, 0.004))]
    attack = [dict(lean=16, horn=30, shift=(-0.02, 0.02)),
              dict(lean=-12, horn=-25, shift=(0.04, -0.005)),
              dict(lean=-4, horn=0)]
    hurt = [dict(lean=10, eye="squeeze", legs=(-0.03, 0.0, 0.03, -0.03, 0.0, 0.03), lift=(0.02,) * 6)]
    die = [dict(lean=20, eye="squeeze", shift=(0.0, 0.02)),
           dict(eye="x", fall=100),
           dict(eye="x", legs=(0.02, -0.02, 0.03, -0.03, 0.02, -0.01), lift=(0.03, 0.0, 0.03, 0.0, 0.03, 0.0),
                fall=180)]
    return dict(walk=walk, attack=attack, hurt=hurt, die=die), beetle


# --- The field mouse ----------------------------------------------------------------------
MOUSE = dict(fur="#B97A4B", fur_dark="#94603A", belly="#F1DDC2", ear="#E7A9A6", nose="#D9787F", tail="#D9A08F")


def mouse(c, pose):
    """A wood mouse side on, facing right: round ears, a big dark eye, a long bare tail."""
    p = tilted(c, pose, (0.24, 0.11))
    bob = pose.get("bob", 0.0)
    legs = pose.get("legs", (0.0, 0.0))
    stretch = pose.get("stretch", 0.0)       # forward for the bite
    bite = pose.get("bite", False)
    ears = pose.get("ears", 0.0)
    tail = pose.get("tail", 0.0)
    by = 0.12 + bob
    # Tail, long and thin, behind
    p.limb([(0.12, by - 0.02), (0.05, by + 0.02 + tail * 0.02), (0.0, by + 0.08 + tail * 0.03),
            (-0.04 + 0.04, by + 0.12 + tail * 0.04)], MOUSE["tail"], 0.012)
    # Far feet
    p.ell(0.17 + legs[0], FOOT + 0.012, 0.03, 0.014, MOUSE["fur_dark"], width=0.01)
    p.ell(0.33 + legs[1] + stretch * 0.5, FOOT + 0.012, 0.025, 0.012, MOUSE["fur_dark"], width=0.01)
    # Body: a round back, the belly under it
    p.ell(0.23 + stretch * 0.3, by, 0.13 + stretch * 0.25, 0.085, MOUSE["fur"])
    p.ell(0.26 + stretch * 0.3, by - 0.04, 0.09, 0.04, MOUSE["belly"], line=None)
    p.line([(0.13, by + 0.05), (0.27 + stretch * 0.3, by + 0.08)], mix(MOUSE["fur"], "#FFFFFF", 0.3), 0.012)
    # Head with its snout
    hx, hy = 0.37 + stretch, by + 0.025
    p.ell(hx - 0.02, hy + 0.075 - ears * 0.03, 0.045, 0.05, MOUSE["fur"], tilt=-ears * 40)
    p.ell(hx - 0.02, hy + 0.072 - ears * 0.03, 0.028, 0.033, MOUSE["ear"], line=None, tilt=-ears * 40)
    p.poly([(hx - 0.06, hy + 0.05), (hx + 0.02, hy + 0.05), (hx + 0.1, hy - 0.005), (hx + 0.08, hy - 0.03),
            (hx - 0.02, hy - 0.05), (hx - 0.07, hy - 0.02)], MOUSE["fur"])
    if bite:
        p.poly([(hx + 0.03, hy - 0.02), (hx + 0.09, hy - 0.025), (hx + 0.03, hy - 0.06)], "#6E3A3A", width=0.01)
        p.poly([(hx + 0.05, hy - 0.022), (hx + 0.06, hy - 0.04), (hx + 0.07, hy - 0.023)], "#FFFFFF", width=0.006)
    p.ell(hx + 0.1, hy - 0.007, 0.014, 0.012, MOUSE["nose"], width=0.008)
    for wy in (0.0, -0.015):
        p.line([(hx + 0.08, hy + wy), (hx + 0.15, hy + wy * 2 + 0.01)], "#FFF4E2", 0.005)
    p.eye(hx + 0.025, hy + 0.015, 0.02, pose.get("eye", "open"))
    # Near feet
    p.ell(0.2 + legs[1], FOOT + 0.012, 0.032, 0.015, MOUSE["fur"], width=0.01)
    p.ell(0.36 + legs[0] + stretch * 0.7, FOOT + 0.012, 0.026, 0.013, MOUSE["fur"], width=0.01)


def mouse_frames():
    walk = [dict(legs=(0.03, -0.03), bob=0.0, tail=0.0), dict(legs=(0.0, 0.0), bob=0.012, tail=0.5),
            dict(legs=(-0.03, 0.03), bob=0.0, tail=1.0), dict(legs=(0.0, 0.0), bob=0.012, tail=0.5)]
    attack = [dict(lean=10, bob=0.01, ears=0.6, shift=(-0.03, 0.0)),
              dict(stretch=0.05, bite=True, lean=-6, shift=(0.03, 0.0)),
              dict(stretch=0.02)]
    hurt = [dict(eye="squeeze", ears=1.0, lean=12, bob=0.015, tail=1.5)]
    die = [dict(eye="squeeze", ears=1.0, lean=14),
           dict(eye="x", ears=1.0, fall=80),
           dict(eye="x", ears=1.0, legs=(0.02, -0.02), fall=180)]
    return dict(walk=walk, attack=attack, hurt=hurt, die=die), mouse


# --- Frames -------------------------------------------------------------------------------
def fall_over(c, angle, centre):
    """Turns what is drawn about centre (the body's middle) by angle, backwards, and drops it
    so its lowest part rests on the feet's line: keeling over onto its back."""
    px, py = c.p(*centre)
    img = c.img.rotate(angle, resample=Image.BICUBIC, center=(px, py))
    bottom = img.getchannel("A").getbbox()[3]
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, int(round(c.p(0, FOOT)[1] - bottom))))
    c.img, c.d = out, ImageDraw.Draw(out)


def extent(draw, poses):
    """Where the animal's poses reach, leaning and lunging as they do, in drawing units:
    (x0, x1, top). Not the ones keeling over: those are turned to fit."""
    c = Canvas(4.0, 2.0, 48)
    boxes = []
    for pose in poses:
        c.img = Image.new("RGBA", c.img.size, (0, 0, 0, 0))
        c.d = ImageDraw.Draw(c.img)
        draw(c, dict(pose, base=(1.5, 0.0)))
        boxes.append(c.img.getchannel("A").getbbox())
    x0, top_px, x1, _ = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), 0)
    return x0 / c.kx - 1.5, x1 / c.kx - 1.5, c.h - top_px / c.ky


MARGIN = 0.04


def layout(spec):
    """The frame's size and the shift that puts the body's middle in the middle of the frame,
    so turning the enemy round (its x scale) leaves the body, and its collider, where it was.
    The frame is tall enough for the animal turned on its end, half way through keeling over."""
    poses, draw = spec["frames"]
    if Image is None:
        return spec["frame"]
    x0, x1, top = extent(draw, [p for frames in poses.values() for p in frames if "fall" not in p])
    bx0, bx1, _ = spec["body"]
    mid = (bx0 + bx1) / 2
    w = math.ceil((2 * max(mid - x0, x1 - mid) + 2 * MARGIN) * 50) / 50
    h = math.ceil((max(top, FOOT + (x1 - x0)) + MARGIN) * 50) / 50
    return dict(size=(w, h), shift=round(w / 2 - mid, 3))


# --- The list -----------------------------------------------------------------------------
# name: the solid body's box in drawing units (x0, x1, its height over the feet), which the
# enemy's collider is fitted to, its frames, and (filled in by draw_animals.py, read by the
# build) the frame's size and the shift that centres the body in it.
ANIMALS = {
    "Pigeon": dict(body=(0.15, 0.57, 0.42), frames=bird_frames(PIGEON),
                   frame=dict(size=(0.84, 0.84), shift=0.06)),
    "Cat": dict(body=(0.24, 0.98, 0.5), frames=cat_frames(), frame=dict(size=(1.34, 1.26), shift=0.06)),
    "Beetle": dict(body=(0.06, 0.44, 0.2), frames=beetle_frames(), frame=dict(size=(0.72, 0.6), shift=0.11)),
    "FieldMouse": dict(body=(0.1, 0.46, 0.18), frames=mouse_frames(), frame=dict(size=(0.8, 0.76), shift=0.12)),
    "Crow": dict(body=(0.18, 0.72, 0.56), frames=bird_frames(CROW), frame=dict(size=(1.08, 1.02), shift=0.09)),
}


def frame_name(animal, anim, i):
    return f"{animal.lower()}_{anim}_{i}"


def draw_frame(c, draw, pose, shift):
    pose = dict(pose, base=(shift, 0.0))
    fall = pose.pop("fall", None)
    draw(c, pose)
    if fall is not None:
        fall_over(c, fall, (shift + sum(SPEC_BODY[draw][:2]) / 2, FOOT + SPEC_BODY[draw][2] / 2))


SPEC_BODY = {}


def register():
    for animal, spec in ANIMALS.items():
        poses, draw = spec["frames"]
        SPEC_BODY[draw] = spec["body"]
        w, h = spec["frame"]["size"]
        shift = spec["frame"]["shift"]
        for anim, frames in poses.items():
            for i, pose in enumerate(frames):
                PICTURES.asset(frame_name(animal, anim, i), f"{animal}/Frames", w, h, PPU)(
                    lambda c, pose=pose, draw=draw, shift=shift: draw_frame(c, draw, pose, shift))


register()


def check_frames():
    """The frame sizes written in ANIMALS are the ones the drawings need: a stale size would
    cut an animal off, or leave its body off centre. Prints what to write if not."""
    stale = []
    for animal, spec in ANIMALS.items():
        need = layout(spec)
        if need != spec["frame"]:
            stale.append(f'    "{animal}": frame=dict(size={need["size"]}, shift={need["shift"]})')
    if stale:
        print("The frames in ANIMALS are out of date; write:\n" + "\n".join(stale))
        sys.exit(1)


if __name__ == "__main__":
    check_frames()
    PICTURES.write()
    for animal in ANIMALS:      # the animal's own folder, above its frames
        PICTURES.write_folder_meta(f"{PICTURES.root}/{animal}")
