"""
Ways of steering the movement model through the moves a route asks for, and the report a
level's check.py prints. A policy is called every frame with the body and the time and
returns (horizontal input, jump pressed this frame, jump held), or None to stop.

A level's check.py lists its moves as (label, required, expected surface, scenario), where
the scenario returns (body, trace) from movement.run, or a finished (ok, detail) pair for a
test that judges itself. The expected surface is a solid's name, "NOT_<Name>" for a landing
that must not happen, "<Name>+clear" for a landing with no bump on the way, or "" for a run
that must not bump into anything.
"""
from .movement import DT, Body, run

__all__ = ["DT", "Body", "run", "run_up_and_jump", "hold", "launch_then", "shaft_climb", "land_name",
           "body_at", "single_wall", "longest_safe_stretch", "cycle_length", "ever_both_off", "evaluate",
           "report"]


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


def shaft_climb(world, first_wall, top_name, delay=0.0):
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
        wall = world.touching_wall(body)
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


def body_at(x, y, facing=1, **kw):
    return Body(x=x, y=y, facing=facing, grounded=True, **kw)


def single_wall(world, x, y, facing):
    """Against a lone wall, with nothing opposite in reach, keep steering back into it and
    pressing jump on every contact. Every kick after the first has to start lower than the
    first did - a single wall gives one kick's height and no more. Returns (ok, detail)."""
    b = body_at(x, y, facing=facing)

    def policy(body, now):
        wall = world.touching_wall(body)
        press = now < DT or (wall is not None and not body.grounded)
        return facing, press, True
    run(world, b, policy, seconds=6, until_landed=False)
    kicks = [e[2] for e in b.events if e[0] == "wall_jump"]
    ok = len(kicks) >= 1 and all(k < kicks[0] for k in kicks[1:])
    return ok, f"{len(kicks)} kicks, from heights {', '.join(f'{k:.2f}' for k in kicks[:6])}"


# --- Timed hazards, on paper ------------------------------------------------------------
def cycle_length(phases):
    return sum(seconds for _, seconds, _ in phases)


def longest_safe_stretch(phases):
    """The longest run of harmless time, going round the cycle."""
    best = run_ = 0.0
    for _, seconds, harmful in phases * 2:
        run_ = 0.0 if harmful else run_ + seconds
        best = max(best, run_)
    return min(best, cycle_length(phases))


def ever_both_off(a, b, quiet=("off",), step=0.01):
    """Whether two timed hazards are ever in a quiet phase at the same moment."""
    def off(h, time):
        t = (time + h.get("offset", 0.0)) % cycle_length(h["phases"])
        for name, seconds, _ in h["phases"]:
            if t < seconds:
                return name in quiet
            t -= seconds
        return False
    total = cycle_length(a["phases"]) * 2
    return any(off(a, i * step) and off(b, i * step) for i in range(int(total / step)))


# --- The report -----------------------------------------------------------------------------
def evaluate(checks):
    """Runs every listed move. Returns (rows, traces): a row is (label, required, ok, detail)."""
    rows, traces = [], {}
    for label, required, expect, scenario in checks:
        result = scenario()
        if not hasattr(result[0], "events"):
            rows.append((label, required, *result))
            continue
        b, trace = result
        got = b.on if b.grounded else land_name(b)
        bonked = any(e[0] == "bonk" for e in b.events)
        if expect.startswith("NOT_"):
            ok = got != expect[4:].capitalize()
        elif expect.endswith("+clear"):
            ok = got == expect[:-6] and not bonked
        elif expect:
            ok = got == expect
        else:
            ok = not bonked
        grabs = [e[2] for e in b.events if e[0] == "grab"]
        detail = f"on {got or '-'}" + (f", grabbed {grabs[0]}" if grabs else "")
        kicks = [e for e in b.events if e[0] == "wall_jump"]
        if kicks:
            detail += f", {len(kicks)} wall jumps"
        rows.append((label, required, ok, detail))
        traces[label] = trace
    return rows, traces


def report(rows):
    """Prints the table and returns how many required rows failed."""
    failures = sum(1 for _, required, ok, _ in rows if required and not ok)
    width = max(len(r[0]) for r in rows)
    for label, required, ok, detail in rows:
        mark = "ok  " if ok else ("FAIL" if required else "miss")
        print(f"{mark}  {label.ljust(width)}  {detail}")
    print(f"\n{failures} required move(s) failed." if failures else "\nEvery required move lands.")
    return failures
