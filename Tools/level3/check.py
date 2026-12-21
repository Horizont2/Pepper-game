"""
Walks the Pepper model through every move the Level 3 route asks for and reports which
ones land. Run it after changing layout.py or retuning the Pepper:

    python3 Tools/level3/check.py

Exits non-zero if any required move fails.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import layout  # noqa: E402
from levelkit import REPO, parallax  # noqa: E402
from levelkit.movement import Tuning, World  # noqa: E402
from levelkit.moves import (body_at, evaluate, hold, launch_then, longest_safe_stretch, report, run,  # noqa: E402
                            run_up_and_jump, shaft_climb)

SCENE = os.path.join(REPO, "Assets", "Scenes", "Lvl3.unity")
TUNING = Tuning.load(SCENE)
WORLD = World(layout.SOLIDS, TUNING)
JET = next(h for h in layout.HAZARDS if h["name"] == "Sprinkler")


def jump(x, y, at, direction=1, world=WORLD, seconds=4, climb=True):
    b = body_at(x, y, facing=direction)
    return b, run(world, b, run_up_and_jump(direction, at, climb), seconds=seconds)


def walk(x, y, direction=1, seconds=4, world=WORLD):
    b = body_at(x, y, facing=direction)
    return b, run(world, b, hold(direction), seconds=seconds)


def standing_jump(x, y):
    b = body_at(x, y)
    state = {"pressed": False}

    def policy(body, now):
        press = not state["pressed"]
        state["pressed"] = True
        return 0, press, True
    return b, run(WORLD, b, policy, seconds=2)


def sprinkler(x):
    """Stand on the jet, get thrown, hold right all the way."""
    b = body_at(x, JET["y0"])
    b.vy, b.launched, b.grounded = JET["launch"], True, False
    return b, run(WORLD, b, launch_then(1, False), seconds=3)


def climb_out(delay=0.0):
    b = body_at(53.8, 0.0)
    return b, run(WORLD, b, shaft_climb(WORLD, 1, "Shed", delay), seconds=8)


# (label, required, expected surface, scenario)
CHECKS = [
    ("Crate -> walk off to the ground", True, "Ground_A",
     lambda: walk(-2.4, 0.9)),
    ("Ground -> stone wall (+0.85)", True, "StoneWall",
     lambda: jump(5.6, 0.0, 6.3)),
    ("Stone wall -> walk off into the field", True, "Ground_A",
     lambda: walk(8.2, 0.85)),
    ("Ground -> stump (+0.60)", True, "Stump",
     lambda: jump(9.6, 0.0, 10.3)),
    ("Stump -> low branch (+1.00, gap 0.40)", True, "Branch_Low",
     lambda: jump(10.9, 0.6, 11.5)),
    ("A jump under the low branch clears it", True, "Ground_A+clear",
     lambda: jump(12.2, 0.0, 12.8, seconds=2)),
    ("Low branch -> high branch (+0.80, gap 1.20)", True, "Branch_High",
     lambda: jump(14.6, 1.8, 15.3)),
    ("High branch -> top branch (+0.80, gap 0.80), optional", False, "Branch_Top",
     lambda: jump(17.6, 2.8, 16.7, direction=-1)),
    ("A standing jump on the low branch, under the top one, clears it", True, "Branch_Low+clear",
     lambda: standing_jump(15.0, 1.8)),
    ("High branch -> drop off its end to the ground", True, "Ground_A",
     lambda: walk(19.2, 2.8)),
    ("Bank -> stepping stone (down 0.10, gap 1.40)", True, "SteppingStone",
     lambda: jump(27.6, 0.0, 28.75)),
    ("Stepping stone -> far bank (+0.10, gap 1.40)", True, "Ground_B",
     lambda: jump(30.3, -0.1, 30.95)),
    ("Running jump off the bank onto the stone, and on, without stopping", True, "Ground_B",
     lambda: (lambda b: (b, run(WORLD, b, two_hops(), seconds=4, until_landed=False)))(body_at(27.4, 0.0))),
    ("Ground -> valve box (+0.90)", True, "ValveBox",
     lambda: jump(32.7, 0.0, 33.5)),
    ("Jet from its left edge, holding right -> tower deck", False, "TowerDeck",
     lambda: sprinkler(34.05)),
    ("Jet from its middle, holding right -> tower deck", False, "TowerDeck",
     lambda: sprinkler(34.4)),
    ("Jet from its right edge, holding right (no bump on the deck's underside)", False, "TowerDeck+clear",
     lambda: sprinkler(34.75)),
    ("Valve box -> tower deck without the jet (must NOT land)", True, "NOT_TowerDeck",
     lambda: jump(34.3, 0.9, 35.15)),
    ("Tower deck -> walk off to the ground", True, "Ground_B",
     lambda: walk(37.6, 3.5)),
    ("Ground -> bale 1 (+0.85)", True, "HayBale_1",
     lambda: jump(46.6, 0.0, 47.3)),
    ("Bale 1 -> bale 2 (+0.85)", True, "HayBale_2",
     lambda: jump(48.0, 0.85, 48.7)),
    ("Bale 2 -> bale 3 (+0.85)", True, "HayBale_3",
     lambda: jump(49.4, 1.7, 50.1)),
    ("Bale 3 -> haystack, ledge grab (+1.10)", True, "HayStack",
     lambda: jump(50.6, 2.55, 51.45)),
    ("Haystack -> shed roof (gap 1.60)", True, "Shed",
     lambda: jump(52.0, 3.65, 52.9)),
    ("Fallen between the hay and the shed -> wall-jump out, pressing on contact", True, "Shed",
     lambda: climb_out()),
    ("Wall-jump out, pressing 0.25 s late", True, "Shed",
     lambda: climb_out(0.25)),
    ("Shed roof -> walk off to the ground", True, "Ground_B",
     lambda: walk(58.6, 3.6)),
    ("Ground -> the rise (+0.60)", True, "Rise",
     lambda: jump(61.0, 0.0, 61.7)),
]


def two_hops():
    """A running jump onto the stone, and straight on to the far bank: one press each."""
    pressed = set()

    def policy(body, now):
        hops = sum(1 for e in body.events if e[0] == "land")
        if hops >= 2:
            return None
        at = (28.75, 30.95)[hops]
        press = body.grounded and body.x >= at and hops not in pressed
        if press:
            pressed.add(hops)
        return 1, press, True
    return policy


def hazard_timing():
    """For each timed hazard, room to walk past between strikes, and for the bees a dash
    straight through (see Tools/level1/check.py: the dash window at running speed)."""
    MIN_WINDOW = 0.12
    t = WORLD.t
    body = t.collider_size[0]
    after_dash = min(t.move_speed, t.dash_force * 0.5)
    reach = t.dash_distance + t.dash_grace * after_dash
    rows = []
    for h in layout.HAZARDS:
        if h["kind"] != "TimedHazard":
            continue
        width = h["x1"] - h["x0"]
        crossing = (width + body) / t.move_speed
        safe = longest_safe_stretch(h["phases"])
        rows.append((f"Walk past {h['name']} between strikes", True, safe > crossing + 0.3,
                     f"needs {crossing:.2f} s of {safe:.2f} s"))
        if h["name"] == "Bees":
            window = (reach - width - body) / t.move_speed
            rows.append(("Dash through the bees' stream", True, window >= MIN_WINDOW,
                         f"{window * 1000:.0f} ms to start the dash (at least {MIN_WINDOW * 1000:.0f})"))
    return rows


def reveal_framing():
    """From anywhere in the zone on the shed roof, the view has to show the crow's ground and
    the Pepper's plant, keep the Pepper clear of the edge, and fit the field's height."""
    cam, zone = layout.REVEAL_CAMERA, layout.REVEAL_ZONE
    tall = cam["ortho_size"] * 2
    wide = tall * cam["aspect"]
    plant = layout.MOTHER_PLANT
    crow = next(e for e in layout.ENEMIES if e[0] == "Crow")
    rows, shows, margin = [], True, 99.0
    for x in (zone["x0"], zone["x1"]):
        centre = x - cam["screen_x"] * wide
        centre = min(centre, layout.CAMERA_BOUNDS["x1"] - wide / 2)
        left, right = centre - wide / 2, centre + wide / 2
        shows = shows and left <= crow[2] and right >= plant["x0"] + 0.6
        margin = min(margin, x - left)
    rows.append(("Reveal from the shed shows the crow and the plant", True, shows, f"view {wide:.1f} x {tall:.1f}"))
    rows.append(("Reveal keeps the Pepper off the edge", True, margin >= 1.0, f"{margin:.2f} units at worst"))
    room = layout.CAMERA_BOUNDS["y1"] - layout.CAMERA_BOUNDS["y0"]
    rows.append(("Reveal fits the field's height", True, tall <= room, f"{tall:.1f} of {room:.1f}"))
    return rows


def far_layers():
    """From every view the follow camera or the wider reveal camera can show, anywhere inside
    the camera bounds: the sky fills it, the hills span it with their foot hidden behind the
    pepper plants, and the sun ends up behind the Pepper's own plant."""
    bounds, anchor = layout.CAMERA_BOUNDS, layout.FAR_ANCHOR
    follow, reveal = layout.FOLLOW_CAMERA, layout.REVEAL_CAMERA
    cameras = (list(parallax.views(bounds, follow["ortho_size"], follow["aspect"]))
               + list(parallax.views(bounds, reveal["ortho_size"], reveal["aspect"])))
    sky, hills = layout.SKY, layout.HILLS
    rows = [
        parallax.coverage_row("The sky fills every view", sky, anchor, cameras,
                              lambda cx, cy, hw, hh: (cx - hw, cx + hw, max(cy - hh, 0.0), cy + hh)),
        parallax.coverage_row("The hills span every view", hills, anchor, cameras,
                              lambda cx, cy, hw, hh: (cx - hw, cx + hw, None, None)),
    ]
    # The foot of the hills is hidden: under the view, or behind the pepper plants
    showing = max(hills["y0"] + parallax.offset(hills, anchor, cx, cy)[1] - max(cy - hh, layout.PEPPER_ROWS_TOP)
                  for cx, cy, _, hh in cameras)
    rows.append(("The hills' foot stays behind the pepper plants", True, showing <= 0,
                 f"{-showing:.2f} units to spare at worst"))

    plant, sun, moon = layout.MOTHER_PLANT, layout.SUN, layout.MOON
    half_w, half_h = follow["ortho_size"] * follow["aspect"], follow["ortho_size"]
    sun_x, sun_y = parallax.seen_at(sun, sun["anchor"], sun["seen"], layout.END_VIEW)
    rows.append(("The sun sets behind the Pepper's plant, seen from the way home", True,
                 plant["x0"] <= sun_x <= plant["x1"], f"at x {sun_x:.1f}"))
    # The sun and the hills move up and down alike, so the crest is where the sun is measured
    crest = parallax.seen_at(hills, anchor, (0.0, layout.FAR_RIDGE), layout.END_VIEW)[1]
    rows.append(("The sun is half under the far hills", True,
                 sun_y <= crest < sun_y + sun["radius"], f"its centre {crest - sun_y:.2f} under their crest"))
    moon_x, moon_y = parallax.seen_at(moon, moon["anchor"], moon["seen"], layout.START_VIEW)
    crest = parallax.seen_at(hills, anchor, (0.0, layout.FAR_RIDGE), layout.START_VIEW)[1]
    cx, cy = layout.START_VIEW
    r = moon["radius"]
    rows.append(("The moon is up over the hills, seen from the crate", True,
                 moon_y - r >= crest and moon_y + r <= cy + half_h and abs(moon_x - cx) + r <= half_w,
                 f"{moon_y - r - crest:.2f} over their crest, {cy + half_h - moon_y - r:.2f} under the top of the view"))

    # Where each is on screen along the way: the sun comes in on the right, the moon goes out
    # on the left, whole - neither hangs half cut at an edge for long
    def screen_x(body, x):
        return parallax.seen_at(body, body["anchor"], body["seen"], (x, anchor[1]))[0] - x

    steps = [x / 10 for x in range(int(bounds["x0"] * 10), int(bounds["x1"] * 10) + 1)]
    sun_in = next(x for x in steps if screen_x(sun, x) - sun["radius"] < half_w)
    sun_whole = next(x for x in steps if screen_x(sun, x) + sun["radius"] < half_w)
    moon_out = next(x for x in steps if screen_x(moon, x) + moon["radius"] < -half_w)
    moon_part = next(x for x in steps if screen_x(moon, x) - moon["radius"] < -half_w)
    section = next(name for name, x0, x1, _, _ in layout.SECTIONS if x0 <= sun_in < x1)
    rows.append(("The sun comes into view", False, True,
                 f"from x {sun_in:.1f} ({section}), whole {sun_whole - sun_in:.1f} units later"))
    rows.append(("The moon goes out of view", False, True,
                 f"by x {moon_out:.1f}, {moon_out - moon_part:.1f} units after its edge first goes"))
    return rows


# The Pepper's picture, feet to top: the placeholder's frame is 44 px at 100 per unit, centred
PICTURE_HEIGHT = 0.44


def entrance():
    """The way in: the Pepper starts hidden in the crate and lands on its top; the truck's
    wheels stay behind the pepper plants and it drives out of sight behind the hedge."""
    ent, crate, hedge, truck = layout.ENTRANCE, layout.solid("FallenCrate"), layout.solid("Hedge"), layout.TRUCK
    sx, sy = ent["start"]
    lx, ly = ent["land"]
    end = truck["x1"] + truck["travel"]
    return [
        ("The Pepper starts hidden in the crate", True,
         crate[1] <= sx <= crate[2] and sy + PICTURE_HEIGHT <= crate[4],
         f"{crate[4] - sy - PICTURE_HEIGHT:.2f} under the rim"),
        ("It peeks over the rim before it hops out", True, ent["step"][1] + PICTURE_HEIGHT - crate[4] >= 0.1,
         f"{ent['step'][1] + PICTURE_HEIGHT - crate[4]:.2f} over it"),
        ("The way in lands on the crate", True, crate[1] + 0.2 <= lx <= crate[2] - 0.2 and ly == crate[4],
         f"at x {lx:g}"),
        ("The truck's wheels stay behind the pepper plants", True,
         truck["y0"] + truck["wheels"] <= layout.PEPPER_ROWS_TOP,
         f"{layout.PEPPER_ROWS_TOP - truck['y0'] - truck['wheels']:.2f} to spare"),
        ("The truck drives out of sight behind the hedge", True, end <= hedge[2], f"its back ends at x {end:.1f}"),
    ]


def main():
    rows, traces = evaluate(CHECKS)
    rows += hazard_timing() + reveal_framing() + far_layers() + entrance()
    return report(rows), rows, traces


if __name__ == "__main__":
    sys.exit(1 if main()[0] else 0)
