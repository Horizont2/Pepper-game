"""
Walks the Pepper model through every move the Level 2 route asks for and reports which
ones land. Run it after changing layout.py or retuning the Pepper:

    python3 Tools/level2/check.py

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
                            run_up_and_jump, shaft_climb, single_wall)

SCENE = os.path.join(REPO, "Assets", "Scenes", "Lvl2.unity")
TUNING = Tuning.load(SCENE)
WORLD = World(layout.SOLIDS, TUNING)
SCALE = next(h for h in layout.HAZARDS if h["name"] == "Scale")["launch"]
WORLD.bounce["Scale"] = SCALE


def jump(x, y, at, direction=1, world=WORLD, seconds=4, climb=True):
    b = body_at(x, y, facing=direction)
    return b, run(world, b, run_up_and_jump(direction, at, climb), seconds=seconds)


def walk(x, y, direction=1, seconds=4, world=WORLD):
    b = body_at(x, y, facing=direction)
    return b, run(world, b, hold(direction), seconds=seconds)


def scale_bounce(x, at_the_top):
    """Ride the pan's bounce: straight up and steer left over the roof's end at the top, or
    hold left all the way, sliding up the roof's edge."""
    b = body_at(x, 2.85)
    b.vy, b.launched, b.grounded = SCALE, True, False
    return b, run(WORLD, b, launch_then(-1, True) if at_the_top else hold(-1), seconds=4)


def scale_from_stall():
    """Hop from the stall onto the pan, ride one bounce, steer left onto the roof."""
    b = body_at(55.9, 2.55)
    state = {"pressed": False}

    def policy(body, now):
        bounces = sum(1 for e in body.events if e[0] == "bounce")
        if bounces == 0:
            press = not state["pressed"] and body.x >= 56.0
            state["pressed"] = state["pressed"] or press
            return (1 if body.x < 56.7 else 0), press, True
        if body.hanging:
            return -1, True, True
        if body.vy > 1.0:
            return 0, False, True
        if body.grounded:
            return None
        return -1, False, True
    trace = run(WORLD, b, policy, seconds=5, until_landed=False)
    return b, trace


def no_scale():
    world = World([s for s in layout.SOLIDS if s[0] != "Scale"], TUNING)
    return jump(55.4, 2.55, 55.9, world=world)


def no_crate_stack():
    world = World([s for s in layout.SOLIDS if s[0] != "CrateStack"], TUNING)
    return single_wall(world, 67.2, 0.0, 1)


# (label, required, expected surface, scenario)
CHECKS = [
    ("Window ledge -> Flower box (down 0.90, gap 1.20)", True, "FlowerBox",
     lambda: jump(1.0, 4.35, 1.5)),
    ("Walk off the window ledge (lands on the pavement or the box)", True, "",
     lambda: walk(1.2, 4.35, seconds=3)),
    ("Flower box -> Meter box (down 1.35, gap 1.00)", True, "MeterBox",
     lambda: jump(5.0, 3.45, 5.5)),
    ("Meter box -> walk off to the pavement", True, "Pavement_A",
     lambda: walk(7.6, 2.1)),
    ("Walk off the curb into the gutter", True, "Gutter",
     lambda: walk(27.6, 0.0, seconds=3)),
    ("Running jump off the curb stays short of the drain", True, "Gutter",
     lambda: jump(26.0, 0.0, 27.9, climb=False)),
    ("Gutter -> over the open drain (gap 1.40)", True, "Road",
     lambda: jump(29.0, -1.1, 30.5)),
    ("Road -> far curb, ledge grab (+1.10)", True, "Pavement_B",
     lambda: jump(42.8, -1.1, 43.75)),
    ("Pavement -> low crate (+0.85)", True, "Crate_Low",
     lambda: jump(47.6, 0.0, 48.3)),
    ("Low crate -> high crate (+0.85)", True, "Crate_High",
     lambda: jump(49.0, 0.85, 49.75)),
    ("High crate -> stall (+0.85, gap 0.80)", True, "Stall",
     lambda: jump(50.4, 1.7, 51.3)),
    ("Stall -> over the pepper crate (+0.65)", True, "PepperCrate",
     lambda: jump(53.0, 2.55, 53.55)),
    ("Bounce from the pan's middle, steer left at the top -> Stall roof (no bump)", True, "StallRoof+clear",
     lambda: scale_bounce(56.8, True)),
    ("Bounce from the pan's right end, holding left all the way -> Stall roof", True, "StallRoof",
     lambda: scale_bounce(57.1, False)),
    ("Hop from the stall onto the scale, bounce -> Stall roof", True, "StallRoof",
     scale_from_stall),
    ("Stall -> roof without the scale (must NOT land)", True, "NOT_STALLROOF",
     no_scale),
    ("Walk off the stall's end to the pavement", True, "Pavement_B",
     lambda: walk(58.0, 2.55)),
    ("Shaft between the crates and the truck -> Truck, pressing on contact", True, "Truck",
     lambda: (lambda b: (b, run(WORLD, b, shaft_climb(WORLD, 1, "Truck"), seconds=8)))(body_at(66.7, 0.0))),
    ("Shaft -> Truck, pressing 0.25 s late", True, "Truck",
     lambda: (lambda b: (b, run(WORLD, b, shaft_climb(WORLD, 1, "Truck", 0.25), seconds=8)))(body_at(66.7, 0.0))),
    ("The truck's back alone cannot be climbed", True, "", no_crate_stack),
    ("Truck -> crate on the bed (+0.90), optional", False, "Crate_Bed",
     lambda: jump(71.8, 3.6, 72.5)),
]


def hazard_timing():
    """For each timed hazard, room to walk past between strikes, and for the bike lane a dash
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
        if h["name"] == "BikeLane":
            window = (reach - width - body) / t.move_speed
            rows.append(("Dash through the bike lane as a wheel passes", True, window >= MIN_WINDOW,
                         f"{window * 1000:.0f} ms to start the dash (at least {MIN_WINDOW * 1000:.0f})"))
        if h["name"] == "CarLane":
            window = (reach - width - body) / t.move_speed
            rows.append(("The car lane is too wide to dash through", True, window < 0,
                         f"{width:.1f} wide against a {reach:.2f} dash"))
    island = (layout.HAZARDS[4]["x0"] - layout.HAZARDS[3]["x1"])
    rows.append(("The island between the lanes holds the Pepper with room", True, island >= 2.0,
                 f"{island:.1f} units"))
    between = layout.HAZARDS[1]["x0"] - layout.HAZARDS[0]["x1"]
    rows.append(("The pavement between the shoes holds the Pepper with room", True, between >= 2.0,
                 f"{between:.1f} units"))
    return rows


def reveal_framing():
    """From anywhere in the zone on the stall, the view has to show the truck's back and the
    stack of crates beside it, keep the Pepper clear of the edge, and fit the street's height."""
    cam, zone = layout.REVEAL_CAMERA, layout.REVEAL_ZONE
    tall = cam["ortho_size"] * 2
    wide = tall * cam["aspect"]
    truck = layout.solid("Truck")
    stack = layout.solid("CrateStack")
    rows, shows, margin = [], True, 99.0
    for x in (zone["x0"], zone["x1"]):
        centre = x - cam["screen_x"] * wide
        left, right = centre - wide / 2, centre + wide / 2
        right = min(right, layout.CAMERA_BOUNDS["x1"])
        shows = shows and right >= truck[1] + 1.0 and left <= stack[1]
        margin = min(margin, x - left)
    rows.append(("Reveal from the stall shows the crates and the truck's back", True, shows,
                 f"view {wide:.1f} x {tall:.1f}"))
    rows.append(("Reveal keeps the Pepper off the edge", True, margin >= 1.0, f"{margin:.2f} units at worst"))
    room = layout.CAMERA_BOUNDS["y1"] - layout.CAMERA_BOUNDS["y0"]
    rows.append(("Reveal fits the street's height", True, tall <= room, f"{tall:.1f} of {room:.1f}"))
    return rows


def far_layers():
    """From every view the follow camera or the wider reveal camera can show, anywhere inside
    the camera bounds: the sky fills the view down the side street and over the garden wall,
    the far town spans the wall with its foot behind it and never shows down the side street,
    and the moon ends up over the truck. The reveal camera is only live on the stall: it keeps
    the Pepper at its screen_x, with a unit's slack for its damping."""
    bounds, anchor = layout.CAMERA_BOUNDS, layout.FAR_ANCHOR
    follow, reveal, zone = layout.FOLLOW_CAMERA, layout.REVEAL_CAMERA, layout.REVEAL_ZONE
    lead = -reveal["screen_x"] * reveal["ortho_size"] * 2 * reveal["aspect"]
    cameras = (list(parallax.views(bounds, follow["ortho_size"], follow["aspect"]))
               + list(parallax.views(bounds, reveal["ortho_size"], reveal["aspect"],
                                     x_range=(zone["x0"] + lead - 1.0, zone["x1"] + lead + 1.0))))
    sky, town = layout.SKY, layout.FAR_TOWN
    ss, town_end = layout.SIDE_STREET, layout.TOWN_END

    def gap(cx, cy, hw, hh):            # the sky down the side street, as far as it is in view
        left, right = max(cx - hw, ss["x0"]), min(cx + hw, ss["x1"])
        return (left, right, max(cy - hh, layout.SIDE_STREET_SKY), cy + hh) if right > left else None

    def over_wall(cx, cy, hw, hh):      # over the garden wall, as far as it is in view
        left = max(cx - hw, town_end)
        return (left, cx + hw, max(cy - hh, layout.WALL_TOP), cy + hh) if cx + hw > left else None

    rows = [
        parallax.coverage_row("The sky fills the view down the side street", sky, anchor, cameras, gap),
        parallax.coverage_row("The sky fills the view over the garden wall", sky, anchor, cameras, over_wall),
        parallax.coverage_row("The far town spans the garden wall", town, anchor, cameras,
                              lambda cx, cy, hw, hh: over_wall(cx, cy, hw, hh) and over_wall(cx, cy, hw, hh)[:2] + (None, None)),
    ]
    # The foot of the far town is hidden: under the view, or behind the wall
    showing = max((town["y0"] + parallax.offset(town, anchor, cx, cy)[1] - max(cy - hh, layout.WALL_TOP)
                   for cx, cy, hw, hh in cameras if over_wall(cx, cy, hw, hh)), default=-99.0)
    rows.append(("The far town's foot stays behind the garden wall", True, showing <= 0,
                 f"{-showing:.2f} units to spare at worst"))
    # The town is not seen down the side street: that view ends in the field
    apart = min((max(town["x0"] + ox - g[1], g[0] - town["x1"] - ox)
                 for cx, cy, hw, hh in cameras if (g := gap(cx, cy, hw, hh))
                 for ox in (parallax.offset(town, anchor, cx, cy)[0],)), default=99.0)
    rows.append(("The far town never shows down the side street", True, apart >= 0,
                 f"{apart:.2f} units clear at worst"))

    truck, bed = layout.solid("Truck"), layout.solid("Crate_Bed")
    moon = layout.MOON
    moon_x, moon_y = parallax.seen_at(moon, moon["anchor"], moon["seen"], layout.EXIT_VIEW)
    rows.append(("The moon hangs over the truck's bed, seen from the way out", True,
                 truck[1] <= moon_x <= bed[2], f"at x {moon_x:.1f}, y {moon_y:.2f}"))
    top = layout.EXIT_VIEW[1] + follow["ortho_size"]
    rows.append(("The moon is whole in that view, under its top", True, moon_y + moon["radius"] <= top,
                 f"{top - moon_y - moon['radius']:.2f} to spare"))
    return rows


def entrance():
    """The way in starts in the kitchen window's opening and lands on the ledge outside it."""
    ent, window, ledge = layout.ENTRANCE, layout.KITCHEN_WINDOW, layout.solid("WindowLedge")
    sx, sy = ent["start"]
    lx, ly = ent["land"]
    return [
        ("The way in starts in the kitchen window", True,
         window["x0"] <= sx <= window["x1"] and window["y0"] <= sy < window["y1"], f"at ({sx:g}, {sy:g})"),
        ("The way in lands on the window ledge", True, ledge[1] + 0.2 <= lx <= ledge[2] - 0.2 and ly == ledge[4],
         f"at x {lx:g}, {ledge[2] - lx:.1f} from its end"),
    ]


def main():
    rows, traces = evaluate(CHECKS)
    rows += hazard_timing() + reveal_framing() + far_layers() + entrance()
    return report(rows), rows, traces


if __name__ == "__main__":
    sys.exit(1 if main()[0] else 0)
