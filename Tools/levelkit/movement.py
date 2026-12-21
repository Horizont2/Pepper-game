"""
A model of PepperController, stepped the way Unity steps it, for checking a layout
without opening the editor: can this gap be jumped, does the steam reach the shelf,
does a wall jump climb this shaft. Every level's check.py walks the Pepper through its
layout with this.

It mirrors Assets/Scripts/Player/PepperController.cs - the jump, the apex hang, the fall
multiplier, air control, the wall slide and wall jump, the ledge grab - and reads its
numbers from Player.prefab and the scene's overrides, so retuning the Pepper in the
Inspector retunes this too. A change to the controller's logic has to be copied here.

What it leaves out: the capsule's rounded ends (the body is a box), Box2D's contact
skin, and anything outside movement (combat, knockback). Treat a pass by a hair as a fail.
"""
import os
import re
from dataclasses import dataclass, field

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
PREFAB = os.path.join(ROOT, "Assets", "Prefabs", "Player", "Player.prefab")
LVL1 = os.path.join(ROOT, "Assets", "Scenes", "Lvl1.unity")

DT = 0.02          # fixed timestep
GRAVITY = -9.81

# Probe offsets relative to the collider's centre, facing right. Taken from the prefab's
# marker transforms: wallCheck (0.035, -0.045), ledgeCheck (0.035, 0.165), groundCheck
# (-0.0755, -0.21), collider offset (-0.0755, -0.0455).
COLLIDER_OFFSET = (-0.0755, -0.0455)


def _number(text, key):
    m = re.search(r"^\s+%s: (-?[\d.]+)\s*$" % re.escape(key), text, re.M)
    if not m:
        raise KeyError(key)
    return float(m.group(1))


def _vector(text, key):
    m = re.search(r"^\s+%s: \{x: (-?[\d.]+), y: (-?[\d.]+)\}" % re.escape(key), text, re.M)
    if not m:
        raise KeyError(key)
    return float(m.group(1)), float(m.group(2))


@dataclass
class Tuning:
    move_speed: float
    acceleration: float
    deceleration: float
    turn_boost: float
    jump_force: float
    fall_multiplier: float
    low_jump_multiplier: float
    max_fall: float
    apex_threshold: float
    apex_gravity: float
    jump_buffer: float
    coyote: float
    gravity_scale: float
    wall_slide_speed: float
    wall_slide_grip: float
    wall_stick: float
    wall_jump: tuple
    wall_jump_lock: float
    wall_jump_ramp: float
    wall_coyote: float
    same_wall_drop: float
    ledge_climb: tuple
    collider_size: tuple
    ground_check: tuple
    wall_check: tuple
    ledge_check: tuple
    dash_force: float = 0.0
    dash_duration: float = 0.0
    dash_grace: float = 0.0

    @property
    def dash_distance(self):
        return self.dash_force * self.dash_duration

    @staticmethod
    def load(scene=None):
        """The Pepper's numbers from its prefab, and the gravity scale from a scene's override
        of it. A level whose scene is not built yet reads the kitchen's."""
        if scene is None or not os.path.exists(scene):
            scene = LVL1
        prefab = open(PREFAB, encoding="utf-8").read()
        block = next(d for d in re.split(r"\n(?=--- !u!)", prefab) if "wallJumpLockTime:" in d)
        size = re.search(r"m_Size: \{x: ([\d.]+), y: ([\d.]+)\}",
                         next(d for d in re.split(r"\n(?=--- !u!)", prefab)
                              if d.startswith("--- !u!70 ")))
        text = open(scene, encoding="utf-8").read()
        gs = re.findall(r"propertyPath: m_GravityScale\n\s+value: ([\d.]+)", text)
        return Tuning(
            move_speed=_number(block, "moveSpeed"),
            acceleration=_number(block, "acceleration"),
            deceleration=_number(block, "deceleration"),
            turn_boost=_number(block, "turnAroundBoost"),
            jump_force=_number(block, "jumpForce"),
            fall_multiplier=_number(block, "fallMultiplier"),
            low_jump_multiplier=_number(block, "lowJumpMultiplier"),
            max_fall=_number(block, "maxFallSpeed"),
            apex_threshold=_number(block, "apexThreshold"),
            apex_gravity=_number(block, "apexGravity"),
            jump_buffer=_number(block, "jumpBufferTime"),
            coyote=_number(block, "coyoteTime"),
            gravity_scale=float(gs[0]) if len(gs) == 1 else 3.0,
            wall_slide_speed=_number(block, "wallSlideSpeed"),
            wall_slide_grip=_number(block, "wallSlideGrip"),
            wall_stick=_number(block, "wallStickTime"),
            wall_jump=_vector(block, "wallJumpForce"),
            wall_jump_lock=_number(block, "wallJumpLockTime"),
            wall_jump_ramp=_number(block, "wallJumpControlRamp"),
            wall_coyote=_number(block, "wallCoyoteTime"),
            same_wall_drop=_number(block, "sameWallDrop"),
            ledge_climb=_vector(block, "ledgeClimbForce"),
            collider_size=(float(size.group(1)), float(size.group(2))),
            ground_check=_vector(block, "groundCheckSize"),
            wall_check=_vector(block, "wallCheckSize"),
            ledge_check=_vector(block, "ledgeCheckSize"),
            dash_force=_number(block, "dashForce"),
            dash_duration=_number(block, "dashDuration"),
            dash_grace=_number(block, "dashInvulnerabilityGrace"),
        )


@dataclass
class Box:
    name: str
    x0: float
    x1: float
    y0: float
    y1: float
    bouncy: bool = False


@dataclass
class Body:
    """The collider's centre is (x, y + half height): x is the centre, y the feet."""
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    facing: int = 1
    grounded: bool = False
    on: str = ""
    sliding: bool = False
    hanging: bool = False
    hang_on: str = ""
    wall_side: int = 0
    stick: float = 0.0
    kicked_side: int = 0
    kicked_height: float = 0.0
    lock_until: float = float("-inf")
    buffer: float = 0.0
    coyote: float = 0.0
    wall_coyote: float = 0.0
    launched: bool = False
    events: list = field(default_factory=list)


class World:
    def __init__(self, solids, tuning=None):
        self.t = tuning or Tuning.load()
        self.boxes = [Box(n, x0, x1, y0, y1, kind == "bouncy") for n, x0, x1, y0, y1, kind in solids]
        self.half_w = self.t.collider_size[0] / 2
        self.height = self.t.collider_size[1]
        self.bounce = {}

    # --- queries --------------------------------------------------------------------
    def overlap(self, cx, cy, w, h):
        for b in self.boxes:
            if cx - w / 2 < b.x1 and cx + w / 2 > b.x0 and cy - h / 2 < b.y1 and cy + h / 2 > b.y0:
                return b
        return None

    def _probe(self, body, dx, dy, size):
        cx = body.x + body.facing * dx
        cy = body.y + self.height / 2 + dy
        return self.overlap(cx, cy, size[0], size[1])

    def grounded(self, body):
        return self.overlap(body.x, body.y - 0.1645 + 0.1655, *self.t.ground_check)

    def touching_wall(self, body):
        return self._probe(body, 0.1105, 0.0005, self.t.wall_check)

    def ledge(self, body):
        clear = self._probe(body, 0.1105, 0.2105, self.t.ledge_check)
        hand = self._probe(body, 0.1105, 0.2105 - self.t.ledge_check[1], self.t.ledge_check)
        return hand if (hand and not clear) else None

    # --- one frame: Update then FixedUpdate then the physics step -------------------
    def step(self, body, now, h=0, press=False, hold=False):
        t = self.t
        if press:
            body.buffer = t.jump_buffer
        body.buffer -= DT
        if body.grounded:
            body.coyote = t.coyote
        else:
            body.coyote -= DT
        body.wall_coyote = t.wall_coyote if body.sliding else body.wall_coyote - DT

        floor = self.grounded(body)
        was = body.grounded
        body.grounded = floor is not None
        body.on = floor.name if floor else ""
        if body.grounded:
            body.kicked_side = 0
            if not was:
                body.events.append(("land", now, body.on, round(body.x, 3), round(body.y, 3)))
                if floor.bouncy and body.vy <= 0.5:
                    body.vy = self.bounce.get(floor.name, 10.0)
                    body.launched = True
                    body.grounded = False
                    body.events.append(("bounce", now, floor.name))
        wall = self.touching_wall(body)
        holding_into = h != 0 and (h > 0) == (body.facing > 0)

        if (not body.hanging and wall and not body.grounded and holding_into and body.vy <= 0):
            lip = self.ledge(body)
            if lip:
                body.hanging, body.hang_on = True, lip.name
                body.vx = body.vy = 0.0
                body.kicked_side = 0
                body.events.append(("grab", now, lip.name))

        airborne_on_wall = wall is not None and not body.grounded and not body.hanging
        if body.sliding:
            away = h != 0 and not holding_into
            body.stick = body.stick - DT if away else t.wall_stick
            body.sliding = airborne_on_wall and body.stick > 0
        else:
            body.sliding = (airborne_on_wall and body.vy < 0 and holding_into
                            and self._can_hold(body, body.facing))
            body.stick = t.wall_stick
        if body.sliding:
            body.wall_side = body.facing
            if body.kicked_side != body.wall_side:
                body.kicked_side = 0

        if body.hanging:
            if press:
                body.hanging = False
                body.vx, body.vy = body.facing * t.ledge_climb[0], t.ledge_climb[1]
                body.buffer = 0
                body.coyote = 0
                body.events.append(("climb", now, body.hang_on))
            else:
                body.vx = body.vy = 0.0
                return
        elif body.buffer > 0:
            side = 0
            if not body.grounded:
                if body.sliding:
                    side = body.wall_side
                elif wall and self._can_hold(body, body.facing):
                    side = body.facing
                elif body.wall_coyote > 0:
                    side = body.wall_side
            if side:
                away = -side
                body.vx, body.vy = away * t.wall_jump[0], t.wall_jump[1]
                body.facing = away
                body.kicked_side, body.kicked_height = side, body.y
                body.buffer = body.wall_coyote = body.coyote = 0
                body.lock_until = now + t.wall_jump_lock
                body.sliding = False
                body.events.append(("wall_jump", now, round(body.y, 3)))
            elif body.coyote > 0:
                body.vy = t.jump_force
                body.buffer = body.coyote = 0
                body.events.append(("jump", now, round(body.y, 3)))

        if now >= body.lock_until and not body.sliding:
            if h > 0:
                body.facing = 1
            elif h < 0:
                body.facing = -1

        # FixedUpdate
        force = 0.0
        if body.sliding:
            g_step = GRAVITY * t.gravity_scale * DT
            target = -t.wall_slide_speed - g_step
            if body.vy < target:
                body.vy = min(target, body.vy + t.wall_slide_grip * DT)
            body.vx = body.wall_side * 1.0
        else:
            if now >= body.lock_until:
                control = 1.0
                if t.wall_jump_ramp > 0 and not body.grounded:
                    control = max(0.0, min(1.0, (now - body.lock_until) / t.wall_jump_ramp))
                target = h * t.move_speed
                diff = target - body.vx
                rate = t.acceleration if abs(target) > 0.01 else t.deceleration
                turning = abs(target) > 0.01 and abs(body.vx) > 0.01 and (target > 0) != (body.vx > 0)
                if turning and control >= 1:
                    rate *= t.turn_boost
                force = diff * rate * control
                if body.grounded and h == 0:
                    amount = min(abs(body.vx), 0.2)
                    body.vx -= amount * (1 if body.vx > 0 else -1)
            held = hold or body.launched
            if not body.grounded and abs(body.vy) < t.apex_threshold:
                body.vy += -GRAVITY * t.gravity_scale * (1 - t.apex_gravity) * DT
            if body.vy < 0:
                body.vy += GRAVITY * (t.fall_multiplier - 1) * DT
                body.launched = False
            elif body.vy > 0 and not held:
                body.vy += GRAVITY * (t.low_jump_multiplier - 1) * DT
            if body.vy < -t.max_fall:
                body.vy = -t.max_fall

        # Physics step: gravity, then move one axis at a time against the boxes
        body.vy += GRAVITY * t.gravity_scale * DT
        body.vx += force * DT
        self._move(body, body.vx * DT, 0)
        self._move(body, 0, body.vy * DT)

    def _can_hold(self, body, side):
        return side != body.kicked_side or body.y < body.kicked_height - self.t.same_wall_drop

    def _move(self, body, dx, dy):
        body.x += dx
        body.y += dy
        for b in self.boxes:
            if (body.x - self.half_w < b.x1 and body.x + self.half_w > b.x0
                    and body.y < b.y1 and body.y + self.height > b.y0):
                if dx > 0:
                    body.x = b.x0 - self.half_w
                    body.vx = 0
                elif dx < 0:
                    body.x = b.x1 + self.half_w
                    body.vx = 0
                elif dy < 0:
                    body.y = b.y1
                    body.vy = 0
                elif dy > 0:
                    body.y = b.y0 - self.height
                    body.vy = 0
                    body.events.append(("bonk", None, b.name))


def run(world, body, policy, seconds=4.0, until_landed=True):
    """Step until the policy says stop, or - with until_landed - the first time the
    Pepper is back on its feet after leaving them. policy(body, now) -> (h, press, hold)
    or None to stop."""
    now = 0.0
    took_off = False
    trace = [(body.x, body.y)]
    while now < seconds:
        action = policy(body, now)
        if action is None:
            break
        world.step(body, now, *action)
        now += DT
        trace.append((body.x, body.y))
        if not body.grounded and not body.hanging:
            took_off = True
        if until_landed and took_off and body.grounded:
            break
    return trace
