"""
Walks the Pepper model through every move the Level 1 route asks for and reports which
ones land. Run it after changing layout.py or retuning the Pepper:

    python3 Tools/level1/check.py

Exits non-zero if any required move fails, so it can sit in a pre-commit habit.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import layout  # noqa: E402
from levelkit.movement import World  # noqa: E402
from levelkit.moves import (body_at, evaluate, ever_both_off, hold, launch_then,  # noqa: E402
                            longest_safe_stretch, report, run, run_up_and_jump, shaft_climb, single_wall)


WORLD = World(layout.SOLIDS)
for h in layout.HAZARDS:
    if h["kind"] == "Launcher" and h["name"] == "Sponge":
        WORLD.bounce["Sponge"] = h["launch"]
STEAM = next(h for h in layout.HAZARDS if h["name"] == "SteamPot")["launch"]


def scenario_steam(x, steer_when_falling):
    b = body_at(x, 0.9)
    b.vy, b.launched, b.grounded = STEAM, True, False
    trace = run(WORLD, b, launch_then(1, steer_when_falling), seconds=3)
    return b, trace


def scenario_sponge(style):
    """Three ways onto the sponge: walking off the counter, a running jump off its edge,
    and dropping in to ride one bounce straight up before steering."""
    if style == "walk":
        b = body_at(38.0, 0.0)
        return b, run(WORLD, b, hold(1), seconds=6)
    if style == "jump":
        b = body_at(37.6, 0.0)
        return b, run(WORLD, b, run_up_and_jump(1, 38.42, climb=False), seconds=6)
    b = body_at(38.0, 0.0)

    def policy(body, now):
        bounces = sum(1 for e in body.events if e[0] == "bounce")
        if bounces == 0:
            return (1 if body.x < 39.0 else 0), False, True
        return (0 if bounces == 1 else 1), False, True
    return b, run(WORLD, b, policy, seconds=6)


def scenario_no_sponge():
    world = World([s for s in layout.SOLIDS if s[0] != "Sponge"])
    b = body_at(37.6, 0.0)
    return b, run(world, b, run_up_and_jump(1, 38.42, climb=False), seconds=6)


# (label, required, expected surface, scenario) - each scenario returns (body, trace)
CHECKS = [
    ("Counter -> Paprika jar (+0.85)", True, "Jar_Paprika",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 9.15))))(body_at(8.0, 0))),
    ("Paprika -> Turmeric, ledge grab (+1.10)", True, "Jar_Turmeric",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 10.42))))(body_at(9.9, 0.85))),
    ("Turmeric -> Herbs (down 0.90, gap 1.30)", True, "Jar_Herbs",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 12.22))))(body_at(11.7, 1.95))),
    ("Pit floor -> out of the pit (shaker, or grab the herbs jar)", True, "Jar_Herbs",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 12.55))))(body_at(12.42, 0))),
    ("Salt shaker -> Herbs (+0.45)", True, "Jar_Herbs",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 13.05))))(body_at(12.9, 0.6))),
    ("Herbs -> Sugar bowl (down 0.35, gap 1.20)", True, "SugarBowl",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 14.52))))(body_at(14.0, 1.05))),
    ("Stove -> Pot (+0.90)", True, "Pot",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 23.7))))(body_at(22.9, 0))),
    ("Steam from the lid's left edge, holding right -> Spice rack", True, "SpiceRack",
     lambda: scenario_steam(29.65, False)),
    ("Steam from the lid's middle, holding right -> Spice rack", True, "SpiceRack",
     lambda: scenario_steam(30.0, False)),
    ("Steam from the lid's right edge, holding right (no bump on the rack's underside)", True,
     "SpiceRack+clear", lambda: scenario_steam(30.35, False)),
    ("Walk off the counter onto the sponge, hold right -> Bowl", True, "Bowl",
     lambda: scenario_sponge("walk")),
    ("Running jump off the counter onto the sponge -> Bowl", True, "Bowl",
     lambda: scenario_sponge("jump")),
    ("Ride a bounce in place, then steer right -> Bowl", True, "Bowl",
     lambda: scenario_sponge("bounce")),
    ("Counter -> Bowl without the sponge (must NOT land)", True, "NOT_BOWL",
     lambda: scenario_no_sponge()),
    ("Bowl -> Plate stack (down 0.40, gap 0.60)", True, "PlateStack",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 42.72))))(body_at(42.2, 0.9))),
    ("Plate stack -> Counter (down 0.50, gap 1.70)", True, "Counter_C",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 44.72))))(body_at(44.0, 0.5))),
    ("Plate stack -> walk off -> Soap dish (seed 2)", True, "SoapDish",
     lambda: (lambda b: (b, run(WORLD, b, hold(1), seconds=4)))(body_at(44.5, 0.5))),
    ("Soap dish -> Counter (+0.60)", True, "Counter_C",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 45.9))))(body_at(45.8, -0.6))),
    ("Walk under the tea towel", True, "",
     lambda: (lambda b: (b, run(WORLD, b, hold(1), seconds=1.5)))(body_at(50.6, 0))),
    ("Wall-jump shaft -> Oil bottle (3.20), pressing on contact", True, "OilBottle",
     lambda: (lambda b: (b, run(WORLD, b, shaft_climb(WORLD, 1, "OilBottle"), seconds=8)))(body_at(53.6, 0))),
    ("Wall-jump shaft -> Oil bottle, pressing 0.25 s late", True, "OilBottle",
     lambda: (lambda b: (b, run(WORLD, b, shaft_climb(WORLD, 1, "OilBottle", 0.25), seconds=8)))(body_at(53.6, 0))),
    ("Oil bottle -> Wall shelf (flush)", True, "WallShelf",
     lambda: (lambda b: (b, run(WORLD, b, hold(1), seconds=0.6)))(body_at(54.6, 3.2))),
    ("Wall shelf -> Wall clock, ledge grab (+1.10)", False, "WallClock",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 55.6))))(body_at(55.1, 3.2))),
    ("Arena floor -> Sill, ledge grab (+1.10)", True, "Sill",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 65.75))))(body_at(65.0, 0))),
    ("Sill -> Latch (+0.85)", True, "Latch",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 67.05))))(body_at(66.5, 1.1))),
    ("A single wall cannot be climbed (kick, drift back, kick)", True, "",
     lambda: single_wall(WORLD, -2.6, 0, -1)),
]


def hazard_timing():
    """The timed hazards, worked out on paper rather than simulated: for each one, whether
    there is room to walk past between strikes, and for each flame whether a dash clears it.

    A dash is safe when the whole stretch where the body overlaps the flame lies inside the
    dash and its i-frame tail. The window is how early or late the dash can start and still
    manage that, in time at running speed. Below MIN_WINDOW it is a frame-perfect trick,
    not something to ask of a player on the first level."""
    MIN_WINDOW = 0.12
    t = WORLD.t
    body = t.collider_size[0]
    after_dash = min(t.move_speed, t.dash_force * 0.5)   # the dash halves its speed as it ends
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
        if h["name"].startswith("Burner"):
            window = (reach - width - body) / t.move_speed
            rows.append((f"Dash through {h['name']} while it burns", True, window >= MIN_WINDOW,
                         f"{window * 1000:.0f} ms to start the dash (at least {MIN_WINDOW * 1000:.0f})"))
    burners = {h["name"]: h for h in layout.HAZARDS if h["name"] in ("Burner_1", "Burner_2")}
    rows.append(("Burner 1 and Burner 2 are never off together", True,
                 not ever_both_off(burners["Burner_1"], burners["Burner_2"]), "half a cycle apart"))
    return rows


def reveal_framing():
    """The camera reveal on the shelf, worked out on paper: from anywhere in the zone the
    view has to show the latch and most of the window, keep the Pepper clear of the edge,
    and fit in the room top to bottom, or the confiner squeezes the framing."""
    cam, zone, win = layout.REVEAL_CAMERA, layout.REVEAL_ZONE, layout.WINDOW
    latch = layout.solid("Latch")
    tall = cam["ortho_size"] * 2
    wide = tall * cam["aspect"]
    rows = []
    worst_window, worst_margin, latch_in = 1.0, 99.0, True
    for x in (zone["x0"], zone["x1"]):
        centre = x - cam["screen_x"] * wide
        left, right = centre - wide / 2, centre + wide / 2
        shown = (min(right, win["x1"]) - max(left, win["x0"])) / (win["x1"] - win["x0"])
        worst_window = min(worst_window, shown)
        worst_margin = min(worst_margin, x - left)
        latch_in = latch_in and left <= latch[1] and latch[2] <= right
    rows.append(("Reveal from the shelf shows the latch", True, latch_in, f"view {wide:.1f} x {tall:.1f}"))
    rows.append(("Reveal shows at least half the window", True, worst_window >= 0.5,
                 f"{worst_window * 100:.0f}% at worst"))
    rows.append(("Reveal keeps the Pepper off the edge", True, worst_margin >= 1.0,
                 f"{worst_margin:.2f} units at worst"))
    room = layout.CAMERA_BOUNDS["y1"] - layout.CAMERA_BOUNDS["y0"]
    rows.append(("Reveal fits the room's height", True, tall <= room, f"{tall:.1f} of {room:.1f}"))
    return rows


# The Pepper's picture: the placeholder's frame is 69 x 44 px at 100 per unit, centred on the
# pivot, FEET over its feet. For the tumble it is taken as the ellipse inside that frame.
PICTURE_WIDTH, PICTURE_HEIGHT, FEET = 0.69, 0.44, 0.211


def tumble_clearance(start, land, height, time, turns, steps=200):
    """The lowest the turning picture gets over what is under it, along the hop's arc (the
    arc KinematicHop flies: up to height over the start, landing at time). Only while it is
    turned more than 30 degrees: nearly upright, its feet are on the surface it leaves or lands
    on, as they should be."""
    (x0, y0), (x1, y1) = start, land
    dy = y1 - y0
    apex = max(height, dy + 0.05)
    vy = 2 * apex / time * (1 + math.sqrt(1 - dy / apex))
    g = vy * vy / (2 * apex)
    a, b = PICTURE_WIDTH / 2, PICTURE_HEIGHT / 2
    worst = 99.0
    for i in range(1, steps):
        t = time * i / steps
        x, pivot = x0 + (x1 - x0) * t / time, y0 + FEET + vy * t - g * t * t / 2
        turn = 2 * math.pi * turns * t / time
        if math.cos(turn) > math.cos(math.radians(30)):
            continue
        low = pivot - math.hypot(a * math.sin(turn), b * math.cos(turn))
        under = max([s[4] for s in layout.SOLIDS if s[1] <= x <= s[2] and s[4] <= y0 + 1e-6 + max(0.0, dy)],
                    default=0.0)
        worst = min(worst, low - under)
    return worst


def entrance():
    """The way in: hidden in the bag, all the way out of its mouth, then a tumble onto the
    board that lands where the level starts and clears the counter and the board as it turns."""
    bag, ent, board = layout.GROCERY_BAG, layout.ENTRANCE, layout.solid("CuttingBoard")
    (sx, sy), (px, py), (lx, ly) = ent["start"], ent["step"], ent["land"]
    half = PICTURE_WIDTH / 2
    side = bag["x1"] - bag["mouth"]
    hidden = min(sx - half - bag["x0"], side - sx - half, bag["y1"] - sy - PICTURE_HEIGHT)
    clear = tumble_clearance(ent["step"], ent["land"], ent["hop_height"], ent["hop_time"], ent["turns"])
    return [
        ("The Pepper starts hidden in the grocery bag", True, hidden >= 0, f"{hidden:.2f} to spare"),
        ("It slides all the way out of the bag's mouth", True, px - half >= bag["x1"],
         f"{px - half - bag['x1']:.2f} clear of it"),
        ("The way in lands on the cutting board, where the level starts", True,
         (lx, ly) == layout.SPAWN and board[1] + 0.2 <= lx <= board[2] - 0.2 and ly == board[4], f"at x {lx:g}"),
        ("The tumble clears the counter and the board as it turns", True, clear >= -0.01,
         f"{clear:.2f} at its closest"),
    ]


def main():
    rows, traces = evaluate(CHECKS)
    rows += hazard_timing() + reveal_framing() + entrance()
    return report(rows), rows, traces


if __name__ == "__main__":
    sys.exit(1 if main()[0] else 0)
