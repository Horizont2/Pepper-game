"""
The street's and the field's animals, painted frame by frame into Assets/Art/Animals.

    python3 Tools/animals/draw_animals.py

Each animal is painted with the brush in brush.py, in the look the rest of the game is drawn
in: round, soft shapes, an inked outline heavier underneath, one soft shade on the underside
and a lit top edge. A pigeon's head grows out of its body in one outline; a wing, an ear or a
cat's head lies over the body with an outline of its own. Every frame of one animal is the
same size, its feet on the same line, so the sprite's centre pivot keeps it standing still
from frame to frame. All of them face right (spriteFacesRight on the enemy).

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

from brush import HEAVY, LINE, Brush, along, curve, grain, lerp  # noqa: E402
from levelkit.art import INK, Canvas, Pictures, mix  # noqa: E402

try:
    from PIL import Image, ImageDraw
except ImportError:     # a build reads the picture list only, which needs no painting
    Image = ImageDraw = None

PICTURES = Pictures("Assets/Art/Animals", "pepper-animals-art:")
ASSETS = PICTURES.assets
PPU = 256
FOOT = 0.03                 # the feet's line, above the frame's bottom edge
WHITE = "#FFFFFF"


def ground(r):
    """How high the middle of a round foot of radius r is when its outline touches the
    ground: the outline lies outside the shape, and heavier underneath."""
    return FOOT + r + LINE * (1 + HEAVY)


def brush_for(c, pose, pivot):
    """The brush for a pose: leaning by pose['lean'] about pivot, shifted by pose['shift'] and
    by the frame's own offset (pose['base']), which puts the body in the middle of the frame,
    then keeled over (pose['turn']) and dropped onto the ground (pose['drop'])."""
    sx, sy = pose.get("shift", (0.0, 0.0))
    bx, by = pose.get("base", (0.0, 0.0))
    turn, centre = pose.get("turn", (0.0, (0.0, 0.0)))
    return Brush(c, pivot, pose.get("lean", 0.0), (sx + bx, sy + by), turn, centre, pose.get("drop", 0.0))


def eye(p, x, y, r, look, iris, pupil=INK):
    """open (a round eye with a glint and the line of its lid), squeezed shut (a flinch), or
    crossed out (out cold)."""
    if look == "open":
        p.mark_oval(x, y, r, r, iris, over=True)
        if pupil != iris:
            p.mark_oval(x + r * 0.2, y, r * 0.55, r * 0.62, pupil, over=True)
        p.mark_oval(x + r * 0.32, y + r * 0.34, r * 0.28, r * 0.28, WHITE, over=True)
        p.detail([(x - r * 1.05, y + r * 0.25), (x - r * 0.1, y + r * 1.08), (x + r * 1.0, y + r * 0.35)],
                 (r * 0.1, r * 0.24, r * 0.1))
    elif look == "squeeze":
        p.detail([(x - r, y + r * 0.8), (x + r * 0.6, y), (x - r, y - r * 0.8)], (r * 0.14, r * 0.26, r * 0.14),
                 smooth=False)
    else:
        k = r * 0.9
        p.detail([(x - k, y - k), (x + k, y + k)], (r * 0.16, r * 0.22))
        p.detail([(x - k, y + k), (x + k, y - k)], (r * 0.16, r * 0.22))


def arc(cx, cy, r, a0, a1, n=5):
    return [(cx + r * math.cos(math.radians(lerp(a0, a1, i / (n - 1)))),
             cy + r * math.sin(math.radians(lerp(a0, a1, i / (n - 1))))) for i in range(n)]


# --- Birds: the pigeon and the crow -------------------------------------------------------
RAISE = 0.03               # how high a bird stands on its legs, over the drawing's own ground
PIGEON = dict(scale=1.0, body="#9AA2BE", belly="#B3BAD1", wing="#868FAE", bars="#474D6A", tip="#5D6383",
              tail="#6C7394", band="#41465E", neck="#6FA593", sheen="#9A7CB4", beak="#4A4450", beak_len=0.05,
              cere="#EEE8EE", eye="#F0A040", legs="#DB8291", head_r=0.068, tail_up=0.0)
CROW = dict(scale=1.25, body="#4A4659", belly="#555166", wing="#3B3949", bars="#5D6C93", tip="#2F2D3A",
            tail="#363443", band="#28262F", neck=None, sheen="#6A7DA6", beak="#4E4955", beak_len=0.085,
            cere=None, eye="#2A2630", legs="#4F4A56", head_r=0.066, tail_up=0.02)


def bird(c, look, pose):
    """A bird side on, facing right: tail, legs, a plump body with the neck and head in one
    outline, the beak, and the wing over the body, folded or raised to strike. look holds its
    colours and proportions, pose where its parts are."""
    s = look["scale"]

    def P(x, y):            # a point drawn for the pigeon, raised on its legs, grown to this bird's size
        return x * s, FOOT + (y + RAISE - FOOT) * s

    b = brush_for(c, pose, P(0.36, 0.25))
    hx, hy = pose.get("head", (0.0, 0.0))
    wing = pose.get("wing", 0.0)            # 0 folded, 1 raised all the way
    puff = pose.get("puff", 1.0)
    legs = pose.get("legs", (0.0, 0.0))      # each foot's x offset
    lift = pose.get("lift", (0.0, 0.0))      # each foot's height off the ground
    mid = P(0.35, 0.245)

    def puffed(x, y):
        X, Y = P(x, y)
        return mid[0] + (X - mid[0]) * puff, mid[1] + (Y - mid[1]) * puff

    # The far leg, then the near one, both behind the body
    toe = 0.008 * s
    for k in (0, 1):
        hip = P(0.33 + 0.05 * k, 0.17)
        foot = (hip[0] + legs[k] * s, ground(toe) + lift[k])
        ankle = (lerp(hip[0], foot[0], 0.5) + 0.012 * s, lerp(hip[1], foot[1], 0.55))
        with b.piece(f"leg{k}", look["legs"] if k else mix(look["legs"], INK, 0.25), line=0.8) as p:
            p.stroke([hip, ankle, foot], (0.017 * s, 0.011 * s, 0.009 * s))
            p.stroke([foot, (foot[0] + 0.05 * s, foot[1] - 0.002)], (toe, 0.006 * s))
            p.stroke([foot, (foot[0] - 0.028 * s, foot[1])], (toe, 0.005 * s))
    # Tail: a fan out behind, with a dark band at its end
    tu = look["tail_up"]
    with b.piece("tail", look["tail"]) as p:
        p.blob([P(0.25, 0.3), P(0.14, 0.285 + tu), P(0.045, 0.265 + tu), P(0.02, 0.235 + tu), P(0.035, 0.195 + tu),
                P(0.13, 0.19 + tu * 0.5), P(0.24, 0.21)])
        p.mark_blob([P(0.08, 0.29 + tu), P(0.0, 0.27 + tu), P(-0.01, 0.2 + tu), P(0.075, 0.18 + tu)], look["band"],
                    soft=0.004)
    # Body, neck, head and beak in one outline
    r = look["head_r"] * s
    head = P(0.505 + hx, 0.46 + hy)
    bl = look["beak_len"] * s
    beak = [(head[0] + r * 0.72, head[1] + r * 0.34), (head[0] + r * 0.74 + bl, head[1] - r * 0.12),
            (head[0] + r * 0.7, head[1] - r * 0.42)]
    with b.piece("body", look["body"]) as p:
        p.blob([puffed(*q) for q in ((0.19, 0.27), (0.27, 0.335), (0.37, 0.36), (0.45, 0.345), (0.515, 0.29),
                                     (0.52, 0.215), (0.47, 0.155), (0.37, 0.125), (0.27, 0.14), (0.2, 0.2))])
        p.stroke([P(0.44, 0.3), P(0.475 + hx * 0.45, 0.38 + hy * 0.5), head], (0.075 * s, 0.058 * s, 0.05 * s))
        p.oval(head[0], head[1], r, r * 0.93)
        p.blob(beak, smooth=False, wobble=False)
        # Its markings: the pale breast, the shining neck, the beak's own colour
        p.mark_blob([puffed(*q) for q in ((0.36, 0.17), (0.45, 0.245), (0.5, 0.3), (0.535, 0.24), (0.5, 0.15),
                                          (0.42, 0.12))], look["belly"], soft=0.008)
        if look["neck"]:
            n = P(0.465 + hx * 0.4, 0.345 + hy * 0.4)
            p.mark_oval(n[0], n[1], 0.055 * s, 0.045 * s, look["neck"], tilt=50, soft=0.012)
            p.mark_oval(n[0] + 0.02 * s, n[1] - 0.03 * s, 0.04 * s, 0.03 * s, look["sheen"], tilt=30, soft=0.012)
        else:
            p.mark_oval(head[0] - r * 0.15, head[1] + r * 0.45, r * 0.6, r * 0.28, look["sheen"], tilt=15, soft=0.01)
            p.mark_oval(*puffed(0.34, 0.33), 0.08 * s, 0.022 * s, look["sheen"], tilt=8, soft=0.012)
        p.mark_blob([(head[0] + r * 0.84, head[1] + r * 0.4)] + beak[1:] + [(head[0] + r * 0.84, head[1] - r * 0.46)],
                    look["beak"], smooth=False)
        if look["cere"]:
            p.mark_oval(head[0] + r * 0.88, head[1] + r * 0.22, r * 0.24, r * 0.15, look["cere"], tilt=-15)
        p.detail([(head[0] + r * 0.9, head[1] - r * 0.06), (head[0] + r * 0.7 + bl * 0.8, head[1] - r * 0.13)],
                 (0.003 * s, 0.0015 * s))
        eye(p, head[0] + r * 0.22, head[1] + r * 0.2, r * 0.27, pose.get("eye", "open"), look["eye"])
    # The wing over the body
    if wing > 0:
        # Raised up and back from the shoulder, its long feathers spread along its back edge
        shoulder = puffed(0.38, 0.32)
        a = math.radians(160 - 35 * wing)
        length = (0.2 + 0.08 * wing) * s
        run, lead = (math.cos(a), math.sin(a)), (math.sin(a), -math.cos(a))

        def W(u, v):
            return (shoulder[0] + run[0] * u * length + lead[0] * v * s,
                    shoulder[1] + run[1] * u * length + lead[1] * v * s)

        with b.piece("wing", look["wing"], join=[(shoulder[0], shoulder[1], 0.05 * s, 0.05 * s)]) as p:
            p.blob([W(*q) for q in ((0.0, 0.035), (0.35, 0.065), (0.7, 0.06), (0.95, 0.03), (1.0, 0.0), (0.93, -0.045),
                                    (0.84, -0.025), (0.76, -0.065), (0.66, -0.04), (0.57, -0.075), (0.46, -0.045),
                                    (0.35, -0.07), (0.2, -0.045), (0.05, -0.03))])
            p.mark_blob([W(0.74, 0.08), W(1.1, 0.0), W(0.9, -0.08), W(0.72, -0.08)], look["tip"], soft=0.006)
            for u in (0.38, 0.54):
                p.stroke([W(u, 0.06), W(u + 0.03, -0.01), W(u + 0.06, -0.06)], (0.004 * s, 0.011 * s, 0.004 * s),
                         colour=look["bars"])
            for u in (0.5, 0.64, 0.8):
                p.detail([W(u, -0.015), W(u + 0.07, -0.055)], (0.0025 * s, 0.0012 * s))
    else:
        with b.piece("wing", look["wing"]) as p:
            p.blob([puffed(*q) for q in ((0.44, 0.31), (0.4, 0.345), (0.3, 0.33), (0.19, 0.29), (0.11, 0.245),
                                         (0.16, 0.22), (0.27, 0.215), (0.38, 0.24))])
            p.mark_blob([puffed(*q) for q in ((0.21, 0.3), (0.08, 0.25), (0.17, 0.2), (0.24, 0.22))], look["tip"],
                        soft=0.008)
            for x in (0.35, 0.29):
                p.stroke([puffed(x, 0.33), puffed(x - 0.012, 0.28), puffed(x - 0.02, 0.232)],
                         (0.004 * s, 0.011 * s, 0.004 * s), colour=look["bars"])
            for y in (0.262, 0.243):
                p.detail([puffed(0.23, y + 0.01), puffed(0.15, y - 0.012)], (0.0025 * s, 0.0012 * s))
    # Feathers knocked loose
    for i, (fx, fy, fa) in enumerate(pose.get("feathers", ())):
        with b.piece(f"feather{i}", look["wing"], line=0.6, light=0) as p:
            x, y = P(fx, fy)
            p.oval(x, y, 0.035 * s, 0.012 * s, tilt=fa)
            ca, sa = math.cos(math.radians(fa)), math.sin(math.radians(fa))
            p.detail([(x - ca * 0.03 * s, y - sa * 0.03 * s), (x + ca * 0.025 * s, y + sa * 0.025 * s)],
                     (0.002 * s, 0.001 * s))


def bird_frames(look):
    walk = [dict(head=(0.035, 0.0), legs=(0.05, -0.04), lift=(0.0, 0.03)),
            dict(head=(0.035, -0.01), legs=(0.02, -0.01)),
            dict(head=(-0.015, 0.005), legs=(-0.04, 0.05), lift=(0.03, 0.0)),
            dict(head=(0.0, 0.0), legs=(-0.01, 0.02))]
    attack = [dict(head=(-0.05, 0.035), lean=6, wing=0.6, legs=(-0.02, 0.03)),
              dict(head=(0.11, -0.14), lean=-24, wing=1.0, legs=(0.03, -0.02), shift=(0.03, 0.0)),
              dict(head=(0.05, -0.05), lean=-10, wing=0.3)]
    hurt = [dict(head=(-0.05, -0.02), lean=12, puff=1.12, eye="squeeze", legs=(-0.03, 0.02),
                 feathers=((0.2, 0.44, 30), (0.52, 0.56, -20), (0.1, 0.34, 70)))]
    die = [dict(head=(-0.04, -0.02), lean=16, puff=1.1, eye="squeeze"),
           dict(head=(-0.03, -0.04), eye="x", wing=0.4, fall=80),
           dict(head=(0.0, -0.03), eye="x", legs=(0.03, 0.06), fall=180)]
    return dict(walk=walk, attack=attack, hurt=hurt, die=die), lambda c, pose: bird(c, look, pose)


# --- The cat ------------------------------------------------------------------------------
CAT = dict(fur="#DB8E52", far="#BA713F", stripe="#B3602E", cream="#F4E0C2", nose="#E28C8C", eye="#B8D46C",
           ear="#EBA9A3", mouth="#7A3B3B", whisker="#FFF6E6")


def cat(c, pose):
    """A ginger tabby side on, facing right, on four legs, its tail up behind. The near legs
    grow out of the body in one outline; the far ones are a shade darker, behind it."""
    b = brush_for(c, pose, (0.55, 0.32))
    crouch = pose.get("crouch", 0.0)
    legs = pose.get("legs", (0.0, 0.0, 0.0, 0.0))     # far back, near back, far front, near front: x offsets
    lift = pose.get("lift", (0.0, 0.0, 0.0, 0.0))
    swipe = pose.get("swipe")                           # the near front paw's reach, or None
    tail = pose.get("tail", 0.0)
    arch = pose.get("arch", 0.0)
    ears = pose.get("ears", 0.0)                        # 0 up, 1 flat back
    hx, hy = pose.get("head", (0.0, 0.0))
    by = 0.33 - crouch
    paw_r = 0.02
    sole = ground(paw_r)

    def hind(p, k):
        """A back leg: the haunch, the knee forward, the hock back, the paw under it."""
        dx, up = legs[k], lift[k]
        hip = (0.35 + 0.03 * k, by)
        paw = (0.33 + 0.04 * k + dx, sole + up)
        hock = (paw[0] - 0.035 + dx * 0.15, sole + 0.09 + up * 0.7)
        knee = (hip[0] + 0.07 + dx * 0.3, by - 0.075 + up * 0.4)
        p.stroke([hip, knee, hock, paw], (0.075, 0.04, 0.025, 0.021))
        p.oval(paw[0] + 0.018, paw[1], 0.036, paw_r)
        return hip, paw

    def fore(p, k):
        dx, up = legs[2 + k], lift[2 + k]
        shoulder = (0.73 + 0.03 * k, by + 0.01)
        paw = (0.74 + 0.04 * k + dx, sole + up)
        elbow = (shoulder[0] - 0.02 + dx * 0.3, by - 0.11 + up * 0.5)
        p.stroke([shoulder, elbow, paw], (0.05, 0.03, 0.022))
        p.oval(paw[0] + 0.016, paw[1], 0.034, paw_r)
        return shoulder, paw

    def socks(p, paw, x=0.017):
        p.mark_oval(paw[0] + x, paw[1] + 0.008, 0.04, 0.03, CAT["cream"], soft=0.004)

    # The far legs, behind everything
    with b.piece("far hind", CAT["far"]) as p:
        socks(p, hind(p, 0)[1])
    with b.piece("far fore", CAT["far"]) as p:
        socks(p, fore(p, 0)[1], 0.015)
    # Tail, from the rump up and over in a curve, its rings and its dark tip
    sway = tail * 0.06
    spine = [(0.27, by + 0.07), (0.18, by + 0.1), (0.125 + sway * 0.4, by + 0.2), (0.13 + sway, by + 0.31),
             (0.18 + sway * 1.5, by + 0.385)]
    with b.piece("tail", CAT["fur"]) as p:
        p.stroke(spine, (0.034, 0.03, 0.028, 0.026, 0.022))
        line = [(q[0], q[1]) for q in curve(spine)]
        for t in (0.38, 0.56, 0.74):
            (x, y), (dx, dy) = along(line, t)
            p.stroke([(x - dy * 0.05 - dx * 0.01, y + dx * 0.05 - dy * 0.01), (x + dy * 0.05 + dx * 0.01, y - dx * 0.05 + dy * 0.01)],
                     0.011, colour=CAT["stripe"], soft=0.003)
        p.mark_oval(line[-1][0], line[-1][1], 0.04, 0.04, CAT["stripe"], soft=0.004)
    # Body, with the near legs in its outline, an arch for the hiss
    with b.piece("body", CAT["fur"]) as p:
        p.blob([(0.235, by + 0.03), (0.26, by + 0.1), (0.33, by + 0.125 + arch * 0.6), (0.48, by + 0.135 + arch),
                (0.64, by + 0.12 + arch * 0.5), (0.76, by + 0.1), (0.83, by + 0.04), (0.82, by - 0.05), (0.7, by - 0.09),
                (0.5, by - 0.1), (0.33, by - 0.08), (0.25, by - 0.04)])
        hip, back_paw = hind(p, 1)
        front = None if swipe is not None else fore(p, 1)
        # The pale belly and chest, the stripes down its back and on its haunch, white paws
        p.mark_blob([(0.42, by - 0.06), (0.6, by - 0.065), (0.76, by - 0.03), (0.85, by + 0.06), (0.9, by - 0.06),
                     (0.75, by - 0.14), (0.5, by - 0.14), (0.4, by - 0.1)], CAT["cream"], soft=0.012)
        for k in range(4):
            x = 0.38 + 0.095 * k
            p.stroke([(x - 0.01, by + 0.2 + arch), (x + 0.008, by + 0.07), (x + 0.03, by + 0.01)], (0.02, 0.013, 0.002),
                     colour=CAT["stripe"], soft=0.003)
        for k in range(2):
            p.stroke([(hip[0] - 0.07 + 0.035 * k, hip[1] + 0.03), (hip[0] - 0.04 + 0.035 * k, hip[1] - 0.02),
                      (hip[0] - 0.035 + 0.04 * k, hip[1] - 0.06)], (0.012, 0.009, 0.002), colour=CAT["stripe"], soft=0.003)
        socks(p, back_paw)
        if front:
            socks(p, front[1], 0.015)
            p.detail([(front[0][0] - 0.045, by + 0.02), (front[0][0] - 0.05, by - 0.04), (front[0][0] - 0.035, by - 0.08)],
                     (0.0015, 0.004, 0.0015))
        p.detail(arc(hip[0], hip[1], 0.08, 75, -45), (0.0015, 0.005, 0.005, 0.004, 0.0015))
    # Head: round, with full cheeks, ears up (or flat back), a pale muzzle
    cx, cy = 0.865 + hx, 0.47 - crouch + hy
    with b.piece("head", CAT["fur"]) as p:
        p.oval(cx, cy + 0.01, 0.11, 0.098)
        p.oval(cx + 0.012, cy - 0.032, 0.12, 0.068)
        for k, (ex, lean) in enumerate(((-0.06, -0.012), (0.035, 0.012))):
            b0, b1 = (cx + ex - 0.045, cy + 0.06), (cx + ex + 0.045, cy + 0.075)
            tip = (cx + ex + lean - 0.075 * ears, cy + 0.19 - 0.085 * ears)
            p.blob([b0, (lerp(b0[0], tip[0], 0.5) - 0.012, lerp(b0[1], tip[1], 0.5)), tip,
                    (lerp(b1[0], tip[0], 0.5) + 0.01, lerp(b1[1], tip[1], 0.5)), b1, (cx + ex, cy + 0.03)])
            if k:
                p.mark_blob([(lerp(b0[0], tip[0], 0.15) + 0.01, lerp(b0[1], tip[1], 0.15)),
                             (lerp(b0[0], tip[0], 0.8) + 0.004, lerp(b0[1], tip[1], 0.8)),
                             (lerp(b1[0], tip[0], 0.15) - 0.008, lerp(b1[1], tip[1], 0.15))], CAT["ear"], soft=0.004)
        p.mark_oval(cx + 0.072, cy - 0.045, 0.062, 0.042, CAT["cream"], tilt=-10, soft=0.006)
        for k in range(3):
            p.stroke([(cx - 0.035 + 0.032 * k, cy + 0.125), (cx - 0.03 + 0.03 * k, cy + 0.068)], (0.012, 0.003),
                     colour=CAT["stripe"], soft=0.002)
        for k in range(2):
            p.stroke([(cx - 0.13, cy - 0.01 - 0.025 * k), (cx - 0.065, cy - 0.022 - 0.02 * k)], (0.011, 0.002),
                     colour=CAT["stripe"], soft=0.002)
        p.mark_blob([(cx + 0.1, cy - 0.004), (cx + 0.13, cy - 0.001), (cx + 0.116, cy - 0.022)], CAT["nose"], over=True)
        if pose.get("hiss"):
            mouth = [(cx + 0.058, cy - 0.055), (cx + 0.125, cy - 0.042), (cx + 0.118, cy - 0.098), (cx + 0.075, cy - 0.104)]
            p.mark_blob(mouth, CAT["mouth"], over=True)
            p.detail(mouth + mouth[:1], 0.004)
            for x in (cx + 0.08, cx + 0.112):
                p.mark_blob([(x - 0.007, cy - 0.05), (x + 0.007, cy - 0.048), (x, cy - 0.072)], WHITE, smooth=False,
                            over=True)
        else:
            p.detail([(cx + 0.116, cy - 0.022), (cx + 0.112, cy - 0.04), (cx + 0.094, cy - 0.05)], (0.003, 0.0035, 0.0015))
            p.detail([(cx + 0.112, cy - 0.04), (cx + 0.124, cy - 0.05)], (0.003, 0.0015))
        look = pose.get("eye", "open")
        if look == "open":
            p.mark_blob([(cx + 0.015, cy + 0.025), (cx + 0.045, cy + 0.05), (cx + 0.077, cy + 0.032),
                         (cx + 0.048, cy + 0.008)], CAT["eye"], over=True)
            p.mark_oval(cx + 0.05, cy + 0.028, 0.0075, 0.019, INK, over=True)
            p.mark_oval(cx + 0.057, cy + 0.038, 0.005, 0.005, WHITE, over=True)
            p.detail([(cx + 0.01, cy + 0.024), (cx + 0.045, cy + 0.054), (cx + 0.082, cy + 0.032)], (0.002, 0.006, 0.003))
        else:
            eye(p, cx + 0.045, cy + 0.03, 0.026, look, CAT["eye"])
    # The near front paw lashing out, over the head
    if swipe is not None:
        shoulder = (0.76, by + 0.01)
        with b.piece("paw", CAT["fur"], join=[(shoulder[0], shoulder[1], 0.05, 0.05)]) as p:
            paw = (shoulder[0] + swipe + 0.06, by + 0.02)
            p.stroke([shoulder, (lerp(shoulder[0], paw[0], 0.5), by - 0.06), paw], (0.05, 0.03, 0.024))
            p.oval(paw[0] + 0.012, paw[1], 0.03, 0.024)
            socks(p, paw, 0.012)
            if swipe > 0.15:
                for j in range(3):
                    p.detail([(paw[0] + 0.03, paw[1] + 0.012 - j * 0.012), (paw[0] + 0.055, paw[1] + 0.002 - j * 0.016)],
                             (0.004, 0.0015), colour=WHITE)
    with b.piece("whiskers", CAT["whisker"], line=0, shade=0, light=0) as p:
        for dy, end in ((-0.025, -0.005), (-0.042, -0.06)):
            p.stroke([(cx + 0.1, cy + dy), (cx + 0.16, cy + lerp(dy, end, 0.4) + 0.005), (cx + 0.22, cy + end)],
                     (0.0035, 0.0028, 0.0012))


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
BEETLE = dict(shell="#4B4573", gloss="#A39CD8", glint="#E2DEFA", dark="#322E52", legs="#5E4258", far="#40303F",
              eye="#D8B456")
RISE = 0.025                # how high the beetle rides on its legs, over the drawing's own ground


def beetle(c, pose):
    """A rhinoceros beetle side on, facing right: a high glossy shell, a curved horn, six
    jointed legs."""
    sx, sy = pose.get("shift", (0.0, 0.0))
    b = brush_for(c, dict(pose, shift=(sx, sy + RISE)), (0.22, 0.12))
    legs = pose.get("legs", (0.0,) * 6)
    lift = pose.get("lift", (0.0,) * 6)
    horn = pose.get("horn", 0.0)            # turned up (+) or thrust down (-), in degrees
    hips = [(0.15, 0.08), (0.23, 0.072), (0.31, 0.072)]
    tip_r = 0.005
    sole = ground(tip_r) - RISE             # the feet stay on the ground as the body rides higher
    # The far legs, behind
    for k, (hx, hy) in enumerate(hips):
        foot = (hx - 0.06 + 0.06 * k + legs[k], sole + lift[k])
        with b.piece(f"far{k}", BEETLE["far"], line=0.7, light=0) as p:
            p.stroke([(hx, hy), (hx - 0.03 + 0.03 * k + legs[k] * 0.5, hy + 0.045), foot], (0.011, 0.009, 0.006))
            p.stroke([foot, (foot[0] + (0.02 if k == 2 else -0.02), foot[1])], (tip_r, 0.004))
    # Head and horn
    hx, hy = 0.385, 0.105
    a = math.radians(38 + horn)
    base = (hx + 0.025, hy + 0.03)
    horn_pts = [base, (base[0] + 0.065 * math.cos(a - 0.35), base[1] + 0.065 * math.sin(a - 0.35)),
                (base[0] + 0.12 * math.cos(a), base[1] + 0.12 * math.sin(a))]
    with b.piece("head", BEETLE["dark"]) as p:
        p.oval(hx, hy, 0.055, 0.047, tilt=-10)
        p.stroke(horn_pts, (0.03, 0.018, 0.005))
        p.stroke([(hx + 0.04, hy - 0.03), (hx + 0.07, hy - 0.04), (hx + 0.085, hy - 0.03)], (0.008, 0.006, 0.003))
        p.stroke([(x - 0.004, y + 0.008) for x, y in horn_pts], (0.003, 0.006, 0.002), colour=BEETLE["gloss"], soft=0.003)
        eye(p, hx + 0.012, hy + 0.012, 0.013, pose.get("eye", "open"), BEETLE["eye"])
    # The shell: the shield over its front, the wing case behind, the shine along its top
    with b.piece("shell", BEETLE["shell"]) as p:
        p.blob([(0.05, 0.08), (0.075, 0.145), (0.14, 0.2), (0.235, 0.225), (0.31, 0.21), (0.36, 0.17), (0.375, 0.11),
                (0.345, 0.065), (0.2, 0.05), (0.09, 0.055)])
        p.stroke([(0.1, 0.15), (0.16, 0.19), (0.24, 0.205)], (0.004, 0.012, 0.004), colour=BEETLE["gloss"], soft=0.004)
        p.mark_oval(0.15, 0.178, 0.014, 0.007, BEETLE["glint"], tilt=28, soft=0.002)
        p.stroke([(0.318, 0.19), (0.345, 0.16)], (0.003, 0.007), colour=BEETLE["gloss"], soft=0.003)
        p.stroke([(0.07, 0.088), (0.18, 0.076), (0.3, 0.086)], (0.003, 0.006, 0.003), colour=BEETLE["dark"])
        p.detail([(0.296, 0.214), (0.284, 0.15), (0.3, 0.07)], (0.002, 0.0045, 0.002))
    # The near legs
    for k, (lx, ly) in enumerate(hips):
        top = (lx + 0.01, ly - 0.005)
        foot = (lx - 0.035 + 0.06 * k + legs[3 + k], sole + lift[3 + k])
        with b.piece(f"leg{k}", BEETLE["legs"], line=0.75, join=[(top[0], top[1], 0.016, 0.012)]) as p:
            p.stroke([top, (lx + 0.005 + 0.03 * k + legs[3 + k] * 0.5, ly + 0.03), foot], (0.013, 0.01, 0.006))
            p.stroke([foot, (foot[0] + 0.022, foot[1])], (tip_r, 0.004))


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
MOUSE = dict(fur="#B98050", far="#93623D", belly="#F2E0C6", ear="#E9ADA8", nose="#DA7A82", tail="#D9A393",
             feet="#E6BBA8", mouth="#6E3A3A", whisker="#FFF4E2")


def mouse(c, pose):
    """A wood mouse side on, facing right: a round back, round ears, a big dark eye, a long
    bare tail."""
    b = brush_for(c, pose, (0.24, 0.11))
    bob = pose.get("bob", 0.0)
    legs = pose.get("legs", (0.0, 0.0))
    stretch = pose.get("stretch", 0.0)       # forward, for the bite
    ears = pose.get("ears", 0.0)
    tail = pose.get("tail", 0.0)
    by = 0.125 + bob
    feet_r = 0.012
    sole = ground(feet_r)
    with b.piece("tail", MOUSE["tail"], line=0.7) as p:
        p.stroke([(0.13, by - 0.02), (0.06, by - 0.005 + tail * 0.02), (0.015, by + 0.04 + tail * 0.03),
                  (0.005, by + 0.09 + tail * 0.04), (0.035, by + 0.125 + tail * 0.04)], (0.016, 0.011, 0.008, 0.006, 0.0035))
    with b.piece("far feet", MOUSE["far"], line=0.7, light=0) as p:
        p.stroke([(0.15 + legs[0], sole + 0.003), (0.2 + legs[0], sole)], (feet_r, 0.009))
        p.oval(0.33 + legs[1] + stretch * 0.5, sole, 0.02, feet_r * 0.85)

    def sx(x):              # stretched forward a little for the bite
        return 0.23 + (x - 0.23) * (1 + stretch * 2)

    hx, hy = 0.37 + stretch, by + 0.025
    with b.piece("body", MOUSE["fur"]) as p:
        p.blob([(sx(0.1), by - 0.015), (sx(0.115), by + 0.045), (sx(0.18), by + 0.08), (sx(0.27), by + 0.085),
                (sx(0.34), by + 0.055), (sx(0.36), by - 0.01), (sx(0.32), by - 0.06), (sx(0.22), by - 0.075),
                (sx(0.14), by - 0.06)])
        p.blob([(hx - 0.075, hy + 0.035), (hx - 0.015, hy + 0.058), (hx + 0.05, hy + 0.035), (hx + 0.1, hy + 0.0),
                (hx + 0.105, hy - 0.015), (hx + 0.07, hy - 0.032), (hx - 0.01, hy - 0.05), (hx - 0.07, hy - 0.035)])
        p.mark_blob([(sx(0.16), by - 0.04), (sx(0.3), by - 0.035), (hx + 0.02, hy - 0.03), (hx + 0.08, hy - 0.028),
                     (hx + 0.06, hy - 0.07), (sx(0.3), by - 0.1), (sx(0.16), by - 0.09)], MOUSE["belly"], soft=0.01)
        p.detail(arc(sx(0.17), by - 0.03, 0.06, 160, 40), (0.0015, 0.004, 0.0045, 0.004, 0.0015))
        p.mark_oval(hx + 0.103, hy - 0.006, 0.013, 0.011, MOUSE["nose"], over=True)
        if pose.get("bite"):
            p.mark_blob([(hx + 0.035, hy - 0.024), (hx + 0.095, hy - 0.026), (hx + 0.05, hy - 0.06)], MOUSE["mouth"],
                        over=True)
            p.mark_blob([(hx + 0.058, hy - 0.025), (hx + 0.066, hy - 0.044), (hx + 0.074, hy - 0.025)], WHITE,
                        smooth=False, over=True)
        else:
            p.detail([(hx + 0.088, hy - 0.024), (hx + 0.07, hy - 0.03)], (0.003, 0.0012))
        eye(p, hx + 0.025, hy + 0.018, 0.019, pose.get("eye", "open"), "#241A18")
    with b.piece("ear", MOUSE["fur"], line=0.85) as p:
        ex, ey = hx - 0.025, hy + 0.072 - ears * 0.03
        p.oval(ex, ey, 0.042, 0.048, tilt=-ears * 40)
        p.mark_oval(ex + 0.004, ey - 0.002, 0.026, 0.031, MOUSE["ear"], tilt=-ears * 40, soft=0.004)
    with b.piece("feet", MOUSE["feet"], line=0.75, light=0) as p:
        p.stroke([(0.17 + legs[1], sole + 0.004), (0.225 + legs[1], sole)], (feet_r, 0.009))
        p.oval(0.36 + legs[0] + stretch * 0.7, sole, 0.022, feet_r * 0.85)
    with b.piece("whiskers", MOUSE["whisker"], line=0, shade=0, light=0) as p:
        for dy, end in ((0.0, 0.012), (-0.012, -0.03)):
            p.stroke([(hx + 0.085, hy + dy), (hx + 0.12, hy + lerp(dy, end, 0.4)), (hx + 0.155, hy + end)],
                     (0.003, 0.0022, 0.001))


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
    x0, top_px, x1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes)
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
# enemy's collider is fitted to, its frames, and (checked by draw_animals.py, read by the
# build) the frame's size and the shift that centres the body in it.
ANIMALS = {
    "Pigeon": dict(body=(0.15, 0.57, 0.42), frames=bird_frames(PIGEON),
                   frame=dict(size=(0.9, 0.84), shift=0.09)),
    "Cat": dict(body=(0.24, 0.98, 0.5), frames=cat_frames(), frame=dict(size=(1.3, 1.26), shift=0.04)),
    "Beetle": dict(body=(0.06, 0.44, 0.2), frames=beetle_frames(), frame=dict(size=(0.78, 0.64), shift=0.14)),
    "FieldMouse": dict(body=(0.1, 0.46, 0.18), frames=mouse_frames(), frame=dict(size=(0.78, 0.76), shift=0.11)),
    "Crow": dict(body=(0.18, 0.72, 0.56), frames=bird_frames(CROW), frame=dict(size=(1.12, 1.04), shift=0.11)),
}


def frame_name(animal, anim, i):
    return f"{animal.lower()}_{anim}_{i}"


def draw_frame(c, animal, pose, shift):
    """One frame: the pose painted with the body centred, keeled over if it falls (turned
    about the body's middle, then dropped until its outline rests on the ground), grained."""
    spec = ANIMALS[animal]
    _, draw = spec["frames"]
    pose = dict(pose, base=(shift, 0.0))
    fall = pose.pop("fall", None)
    if fall is not None:
        bx0, bx1, bh = spec["body"]
        pose["turn"] = (fall, (shift + (bx0 + bx1) / 2, FOOT + bh / 2))
        c.measure, c.lowest = True, 0.0
        draw(c, pose)
        c.measure = False
        pose["drop"] = FOOT - (c.h - c.lowest / c.ky)
    draw(c, pose)
    grain(c, animal)


def register():
    for animal, spec in ANIMALS.items():
        poses, _ = spec["frames"]
        w, h = spec["frame"]["size"]
        shift = spec["frame"]["shift"]
        for anim, frames in poses.items():
            for i, pose in enumerate(frames):
                PICTURES.asset(frame_name(animal, anim, i), f"{animal}/Frames", w, h, PPU, grain=False)(
                    lambda c, animal=animal, pose=pose, shift=shift: draw_frame(c, animal, pose, shift))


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
