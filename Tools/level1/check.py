"""
Walks the Pepper model through every move the Level 1 route asks for and reports which
ones land. Run it after changing layout.py or retuning the Pepper:

    python3 Tools/level1/check.py

Exits non-zero if any required move fails, so it can sit in a pre-commit habit.
"""
import sys

import layout
from movement import DT, Body, World, run



def run_up_and_jump(direction, jump_at, climb=True):
    """Run, press jump on reaching jump_at, keep holding the way it ran. Pulls up if a
    ledge is caught."""
    pressed = {"jump": False, "climb": False}

    def policy(body, now):
        press = False
        if not pressed["jump"] and (body.x - jump_at) * direction >= 0:
            pressed["jump"] = press = True
        if climb and body.hanging and not pressed["climb"]:
            pressed["climb"] = press = True
        return direction, press, True
    return policy


def hold(direction, after=0.0):
    def policy(body, now):
        return (direction if now >= after else 0), False, True
    return policy


def launch_then(direction, steer_when_falling):
    def policy(body, now):
        if steer_when_falling and body.vy > 1.0 and not body.grounded:
            return 0, False, True
        return direction, False, True
    return policy


def shaft_climb(first_wall, top_name, delay=0.0):
    """Ground jump, then kick between the walls: hold toward the wall it is flying at,
    press on contact (plus a reaction delay), pull up when a lip is caught."""
    state = {"dir": first_wall, "touched": None, "jumped": False, "climbed": False, "kicks": 0}

    def policy(body, now):
        press = False
        if not state["jumped"]:
            state["jumped"] = press = True
            return state["dir"], True, True
        if body.hanging and not state["climbed"]:
            state["climbed"] = True
            return state["dir"], True, True
        if body.grounded and body.on == top_name:
            return None
        kicks = sum(1 for e in body.events if e[0] == "wall_jump")
        if kicks != state["kicks"]:
            state["kicks"] = kicks
            state["dir"] = -state["dir"]
            state["touched"] = None
        wall = WORLD.touching_wall(body)
        if wall and not body.grounded and body.facing == state["dir"]:
            if state["touched"] is None:
                state["touched"] = now
            if now - state["touched"] >= delay:
                press = True
        return state["dir"], press, True
    return policy


def land_name(body):
    lands = [e for e in body.events if e[0] == "land"]
    return lands[-1][2] if lands else ""


WORLD = World(layout.SOLIDS)
for h in layout.HAZARDS:
    if h["kind"] == "Launcher" and h["name"] == "Sponge":
        WORLD.bounce["Sponge"] = h["launch"]
STEAM = next(h for h in layout.HAZARDS if h["name"] == "SteamPot")["launch"]


def body_at(x, y, facing=1, **kw):
    return Body(x=x, y=y, facing=facing, grounded=True, **kw)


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
     "SpiceRack", lambda: scenario_steam(30.35, False)),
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
     lambda: (lambda b: (b, run(WORLD, b, shaft_climb(1, "OilBottle"), seconds=8)))(body_at(53.6, 0))),
    ("Wall-jump shaft -> Oil bottle, pressing 0.25 s late", True, "OilBottle",
     lambda: (lambda b: (b, run(WORLD, b, shaft_climb(1, "OilBottle", 0.25), seconds=8)))(body_at(53.6, 0))),
    ("Oil bottle -> Wall shelf (flush)", True, "WallShelf",
     lambda: (lambda b: (b, run(WORLD, b, hold(1), seconds=0.6)))(body_at(54.6, 3.2))),
    ("Wall shelf -> Wall clock, ledge grab (+1.10)", False, "WallClock",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 55.6))))(body_at(55.1, 3.2))),
    ("Arena floor -> Sill, ledge grab (+1.10)", True, "Sill",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 65.75))))(body_at(65.0, 0))),
    ("Sill -> Latch (+0.85)", True, "Latch",
     lambda: (lambda b: (b, run(WORLD, b, run_up_and_jump(1, 67.05))))(body_at(66.5, 1.1))),
    ("A single wall cannot be climbed (kick, drift back, kick)", True, "NOT_ABOVE",
     None),
]


def single_wall_test():
    """Against the fridge side, with nothing opposite in reach, keep steering back into it
    and pressing jump on every contact. Every kick after the first has to start lower than
    the first did - a single wall gives one kick's height and no more."""
    b = body_at(-2.6, 0, facing=-1)

    def policy(body, now):
        wall = WORLD.touching_wall(body)
        press = now < DT or (wall is not None and not body.grounded)
        return -1, press, True
    run(WORLD, b, policy, seconds=6, until_landed=False)
    kicks = [e[2] for e in b.events if e[0] == "wall_jump"]
    return b, kicks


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


def longest_safe_stretch(phases):
    """The longest run of harmless time, going round the cycle."""
    best = run_ = 0.0
    for _, seconds, harmful in phases * 2:
        run_ = 0.0 if harmful else run_ + seconds
        best = max(best, run_)
    return min(best, layout.cycle_length(phases))


def ever_both_off(a, b, step=0.01):
    def off(h, time):
        t = (time + h.get("offset", 0.0)) % layout.cycle_length(h["phases"])
        for name, seconds, _ in h["phases"]:
            if t < seconds:
                return name == "off"
            t -= seconds
        return False
    total = layout.cycle_length(a["phases"]) * 2
    return any(off(a, i * step) and off(b, i * step) for i in range(int(total / step)))


def main():
    failures = 0
    rows = []
    traces = {}
    for label, required, expect, scenario in CHECKS:
        if scenario is None:
            b, kicks = single_wall_test()
            ok = len(kicks) >= 1 and all(k < kicks[0] for k in kicks[1:])
            rows.append((label, required, ok,
                         f"{len(kicks)} kicks, from heights {', '.join(f'{k:.2f}' for k in kicks[:6])}"))
            continue
        b, trace = scenario()
        got = b.on if b.grounded else land_name(b)
        if expect.startswith("NOT_"):
            ok = got != expect[4:].capitalize()
        elif expect:
            ok = got == expect
        else:
            ok = not any(e[0] == "bonk" for e in b.events)
        if "underside" in label:
            ok = ok and not any(e[0] == "bonk" for e in b.events)
        grabs = [e[2] for e in b.events if e[0] == "grab"]
        detail = f"on {got or '-'}" + (f", grabbed {grabs[0]}" if grabs else "")
        kicks = [e for e in b.events if e[0] == "wall_jump"]
        if kicks:
            detail += f", {len(kicks)} wall jumps"
        rows.append((label, required, ok, detail))
        traces[label] = trace
        if required and not ok:
            failures += 1
    for row in hazard_timing() + reveal_framing():
        rows.append(row)
        if row[1] and not row[2]:
            failures += 1
    width = max(len(r[0]) for r in rows)
    for label, required, ok, detail in rows:
        mark = "ok  " if ok else ("FAIL" if required else "miss")
        print(f"{mark}  {label.ljust(width)}  {detail}")
    print(f"\n{failures} required move(s) failed." if failures else "\nEvery required move lands.")
    return failures, rows, traces


if __name__ == "__main__":
    sys.exit(1 if main()[0] else 0)
