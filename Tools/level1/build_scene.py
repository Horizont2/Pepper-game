"""
Level 1 - The Kitchen. Builds the level into Assets/Scenes/Lvl1.unity from layout.py.

    python3 Tools/level1/build_scene.py           rebuild the kitchen, then verify the scene
    python3 Tools/level1/build_scene.py --check   only verify the scene

What it owns: every object whose fileID is in OWNED - the whole Kitchen hierarchy, the
three enemies and their patrol points, and the stripped stand-in for the Player's sprite
that the level exit fades. Each run deletes all of that and writes it again
from layout.py, so a change made to those objects in the editor is lost on the next run:
change layout.py or this file instead. Objects the team adds in the editor get Unity's
own random fileIDs, which fall outside the range and are left alone.

It also moves a few scene objects it does not own: the Player and PlayerSpawn, the camera
bounds, the flies and light shafts under Ambience. The forest parallax is switched off,
since the kitchen's back wall stands where it was. The AudioManager is pointed at the camera
and the seed counter; the kitchen's objects call its Play methods from their events. The
sounds themselves are filled in on the AudioManager, which the build leaves alone.

Every sprite is one of draw_art.py's pictures, so run that first when the art has changed:
this reads each picture's guid from its .meta file. The scene writing itself, and verify(),
are in levelkit/scene.py.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import draw_art  # noqa: E402  (the path has to be set up first)
import layout  # noqa: E402
from levelkit import scene  # noqa: E402
from levelkit.scene import (COL, FEET, PLAYER_CONTROLLER, Instance, Node, art_node, fid,  # noqa: E402
                            hazard_markers, kill_zone, launcher, num, ref, ref_list, set_line, set_mod,
                            solid_node, sound, unity_event)

SCENE = os.path.join(scene.REPO, "Assets", "Scenes", "Lvl1.unity")
scene.use_pictures(draw_art.PICTURES)

# The kitchen's own objects in the rig: the forest parallax it switches off
FOREST_PARALLAX = 1900000001

# --- Look -------------------------------------------------------------------------------
# Every solid's picture, by name, from draw_art.py. Each is drawn at its box's size, or tiled
# across it. The pictures come out as drawn: the tint is white, except where a flat picture
# is coloured in the scene.
SOLID_ART = {
    "Fridge_Side": "enamel_side", "Wall_Right": "enamel_side",
    "Counter_A": "counter_front", "Counter_B": "counter_front", "Counter_C": "counter_front",
    "Stove": "stove_front", "SinkFloor": "steel", "Sill": "sill",
    "CuttingBoard": "cutting_board", "Jar_Paprika": "jar_paprika", "Jar_Turmeric": "jar_turmeric",
    "Jar_Herbs": "jar_herbs", "SaltShaker": "salt_shaker", "SugarBowl": "sugar_bowl",
    "Pot": "pot", "SteamPot": "steam_pot", "SpiceRack": "spice_rack", "Sponge": "sponge",
    "Bowl": "bowl", "PlateStack": "plate_stack", "SoapDish": "soap_dish", "TeaTowel": "tea_towel",
    "OilBottle": "oil_tin", "WallShelf": "wall_shelf", "WallClock": "clock_ledge",
}
TOPS = {"Counter_A": "counter_top", "Counter_B": "counter_top", "Counter_C": "counter_top",
        "Stove": "stove_top"}
MIRRORED = {"Wall_Right"}       # the room's right end faces the other way
BACK_WALL, BASIN = "#ECDCC0", "#D5D9DD"

# Sorting orders. The Pepper draws at 2 and the enemies at 0.
ORDER = dict(wall=-100, splash=-99, cabinets=-98, view=-97, fixtures=-95, sash=-95, frame=-94,
             room=0, tops=1, props=1, hazards=3, water=4, bag_front=5)

# --- Ambience moved into the kitchen ------------------------------------------------------
# (prefab instance under Ambience, new name, x, y). Flies where a kitchen has them: the
# chopped vegetables, the sugar, the dirty plates, the window.
FLIES = [
    (2040000000000000010, "Fly_Board_A", 2.0, 0.8),
    (2040000000000000020, "Fly_Board_B", 2.45, 0.95),
    (2040000000000000030, "Fly_Sugar_A", 16.2, 1.05),
    (2040000000000000040, "Fly_Sugar_B", 16.75, 1.2),
    (2040000000000000050, "Fly_Sugar_C", 16.5, 0.95),
    (2040000000000000060, "Fly_Plates_A", 43.9, 1.0),
    (2040000000000000070, "Fly_Plates_B", 44.4, 1.15),
    (2040000000000000080, "Fly_Window_A", 68.4, 2.6),
    (2040000000000000090, "Fly_Window_B", 69.1, 2.85),
]
# (prefab instance, name, x, y, scale). Warm downlights hanging from the cabinets' underside
# to the counter. The shaft sprite is 1 x 4 units with its pivot at the top.
CABINET_BOTTOM = 4.6
DOWNLIGHTS = [
    (2040000000000000100, "Downlight_Board", 3.0, CABINET_BOTTOM, (0.9, CABINET_BOTTOM / 4)),
    (2040000000000000110, "Downlight_Jars", 12.6, CABINET_BOTTOM, (0.9, CABINET_BOTTOM / 4)),
    (2040000000000000120, "Downlight_Stove", 25.0, CABINET_BOTTOM, (0.9, CABINET_BOTTOM / 4)),
]


# --- The kitchen --------------------------------------------------------------------------
def knife_looks(root, h):
    """Blade down in the area that hurts, or raised clear of a jumping Pepper's head."""
    cx, w, blade = (h["x0"] + h["x1"]) / 2, h["x1"] - h["x0"], h["y1"] - h["y0"]
    looks = {}
    for name, bottom in (("Down", h["y0"]), ("Up", h["y1"] + 0.2)):
        knife = art_node(name, root, "knife_blade", cx - w / 2, cx + w / 2, bottom, bottom + blade, ORDER["hazards"])
        art_node("Handle", knife, "knife_handle", cx - 0.1, cx + 0.1, bottom + blade, bottom + blade + 0.45,
                 ORDER["hazards"])
        looks[name] = knife
    up, down = looks["Up"], looks["Down"]
    return {"raised": (up, 0), "wobble": (up, 0.03), "chop": (down, 0), "stuck": (down, 0), "lift": (up, 0)}


def burner_looks(root, h):
    """A ring that is always there, a blue sputter for the tell, the flame column."""
    cx, w, y0, y1 = (h["x0"] + h["x1"]) / 2, h["x1"] - h["x0"], h["y0"], h["y1"]
    art_node("Ring", root, "burner_ring", cx - w / 2 - 0.2, cx + w / 2 + 0.2, y0 - 0.1, y0, ORDER["tops"] + 1)
    sputter = art_node("Sputter", root, "sputter", cx - 0.18, cx + 0.18, y0, y0 + 0.25, ORDER["hazards"])
    flame = art_node("Flame", root, "flame", cx - w / 2, cx + w / 2, y0, y1, ORDER["hazards"])
    return {"sputter": (sputter, 0.015), "flame": (flame, 0.01)}


def drip_looks(root, h):
    """A drop swelling at the spout, its fall as a streak, a splash on the bowl."""
    cx, y0, y1 = (h["x0"] + h["x1"]) / 2, h["y0"], h["y1"]
    swell = art_node("Swell", root, "drop", cx - 0.07, cx + 0.07, y1 - 0.18, y1, ORDER["hazards"])
    fall = art_node("Fall", root, "drip_fall", cx - 0.05, cx + 0.05, y0, y1, ORDER["hazards"])
    splash = art_node("Splash", root, "splash", cx - 0.25, cx + 0.25, y0, y0 + 0.16, ORDER["hazards"])
    return {"swell": (swell, 0.008), "fall": (fall, 0), "splash": (splash, 0)}


HAZARD_LOOKS = {"Knife": knife_looks, "Burner": burner_looks, "Drip": drip_looks}

# The sound each phase starts with, by hazard and phase. The tell gets one, and so does
# the strike, so the rhythm can be heard as well as seen.
PHASE_SOUNDS = {
    ("Knife", "wobble"): "PlayKnifeWobble", ("Knife", "chop"): "PlayKnifeChop",
    ("Burner", "sputter"): "PlayBurnerSputter", ("Burner", "flame"): "PlayBurnerIgnite",
    ("Drip", "fall"): "PlayDripFall", ("Drip", "splash"): "PlayDripSplash",
}


def timed_hazard(h, parent):
    return scene.timed_hazard(h, parent, HAZARD_LOOKS, PHASE_SOUNDS)


def build_decor(backdrop):
    """Things on the wall that are only there to look at: no colliders."""
    order = ORDER["fixtures"]
    art_node("Utensils", backdrop, "utensil_rail", 0.4, 3.0, 2.6, 4.3, order)
    art_node("Calendar", backdrop, "calendar", 17.6, 18.4, 2.2, 3.2, order)
    # The clock face hangs under its ledge, between the ledge and the wall shelf
    _, cx0, cx1, cy0, _, _ = layout.solid("WallClock")
    mid = (cx0 + cx1) / 2
    art_node("ClockFace", backdrop, "clock_face", mid - 0.31, mid + 0.31, cy0 - 0.64, cy0 - 0.02, order)
    # Brackets under the shelves, the right one of each pair mirrored
    for shelf in ("SpiceRack", "WallShelf"):
        _, x0, x1, y0, _, _ = layout.solid(shelf)
        for side, x, mirrored in (("L", x0 + 0.3, False), ("R", x1 - 0.3, True)):
            art_node(f"Bracket_{shelf}_{side}", backdrop, "bracket", x - 0.11, x + 0.11, y0 - 0.3, y0, order,
                     mirrored=mirrored)
    # What the knife has been chopping, beside it on the board
    knife = next(h for h in layout.HAZARDS if h["name"] == "Knife")
    board_top = layout.solid("CuttingBoard")[4]
    art_node("ChoppedPepper", backdrop, "board_veg", knife["x1"] - 0.05, knife["x1"] + 2.15, board_top,
             board_top + 0.32, ORDER["props"])


def build_kitchen():
    """The Kitchen hierarchy, plus the nodes and instances that hang under Enemies."""
    kitchen = Node("Kitchen")
    backdrop = Node("Backdrop", kitchen)
    room = Node("Room", kitchen)
    props = Node("Props", kitchen)
    sink = Node("Sink", kitchen)
    hazards = Node("Hazards", kitchen)
    pickups = Node("Pickups", kitchen)
    checkpoints = Node("Checkpoints", kitchen)
    quest = Node("Quest", kitchen)

    # Back wall. No colliders: it is all behind the playfield.
    cb = layout.CAMERA_BOUNDS
    art_node("Wall", backdrop, "plain", cb["x0"], cb["x1"], cb["y0"], cb["y1"], ORDER["wall"], tint=BACK_WALL)
    art_node("Backsplash", backdrop, "wall_tiles", -3.0, 72.0, 0.0, CABINET_BOTTOM, ORDER["splash"])
    art_node("UpperCabinets", backdrop, "upper_cabinets", -3.0, 46.0, CABINET_BOTTOM, cb["y1"], ORDER["cabinets"])
    art_node("CabinetShadow", backdrop, "cabinet_shadow", -3.0, 46.0, CABINET_BOTTOM - 0.45, CABINET_BOTTOM,
             ORDER["cabinets"])
    # A wooden rail tops the tiles where there are no cabinets, up to the window frame
    art_node("PictureRail", backdrop, "counter_top", 46.0, layout.WINDOW["x0"] - 0.2, CABINET_BOTTOM,
             CABINET_BOTTOM + 0.12, ORDER["fixtures"])
    drip = next(h for h in layout.HAZARDS if h["name"] == "Drip")
    art_node("Tap_Riser", backdrop, "chrome_bar", 39.95, 40.2, 0.0, drip["y1"] + 0.22, ORDER["fixtures"])
    art_node("Tap_Spout", backdrop, "chrome_bar", 39.95, drip["x1"] + 0.2, drip["y1"], drip["y1"] + 0.22,
             ORDER["fixtures"])
    towel = layout.solid("TeaTowel")
    art_node("TowelRail", backdrop, "towel_rail", towel[1] - 0.4, towel[2] + 0.4, towel[4], towel[4] + 0.12,
             ORDER["fixtures"])
    build_decor(backdrop)

    # Every solid: on the Ground layer, which is also the wall layer
    sponge = steam = None
    for name, x0, x1, y0, y1, kind in layout.SOLIDS:
        if name == "Latch":
            continue    # built with the window, in build_quest
        art = SOLID_ART[name]
        if kind == "structure":
            node = solid_node(name, room, x0, x1, y0, y1, art, ORDER["room"], mirrored=name in MIRRORED)
            if name in TOPS:
                art_node("Top", node, TOPS[name], x0, x1, y1 - 0.12, y1, ORDER["tops"])
        elif kind == "bouncy":
            # The collider stays put on the root; the squash goes on a sprite-only child
            sponge = Node(name, sink, ((x0 + x1) / 2, (y0 + y1) / 2), layer=6)
            sponge.box((x1 - x0, y1 - y0))
            sponge.visual = art_node("Visual", sponge, art, x0, x1, y0, y1, ORDER["props"])
        else:
            node = solid_node(name, props, x0, x1, y0, y1, art, ORDER["props"])
            if name == "SteamPot":
                steam = node

    # Behind the water: the inside of the sink
    sink_floor = layout.solid("SinkFloor")
    art_node("Basin", sink, "steel", sink_floor[1], sink_floor[2], sink_floor[4], 0.0, ORDER["splash"], tint=BASIN)

    # The steam pot: a trigger over the lid that throws on the burst
    vent_spec = next(h for h in layout.HAZARDS if h["name"] == "SteamPot")
    vx0, vx1, vy0, vy1 = vent_spec["x0"], vent_spec["x1"], vent_spec["y0"], vent_spec["y1"]
    vent = Node("SteamVent", steam, ((vx0 + vx1) / 2, (vy0 + vy1) / 2))
    vent_trigger = vent.box((vx1 - vx0, vy1 - vy0), trigger=True)
    pot = layout.solid("SteamPot")
    rattle = art_node("LidRattle", vent, "lid_rattle", pot[1] + 0.1, pot[2] - 0.1, pot[4] - 0.08, pot[4] + 0.06,
                      ORDER["hazards"], active=False)
    plume = art_node("Steam", vent, "steam", vx0 - 0.05, vx1 + 0.05, vy0, vy0 + 2.6, ORDER["hazards"], active=False)
    launcher(vent, vent_trigger, 1, vent_spec["launch"], idle=vent_spec["idle"], warning=vent_spec["warning"],
             burst=vent_spec["burst"], warning_visual=rattle.go, burst_visual=plume.go,
             on_warning=[sound("PlaySteamRattle", vent.tr)], on_burst=[sound("PlaySteamBurst", vent.tr)])

    # The sponge throws on every landing
    sponge_spec = next(h for h in layout.HAZARDS if h["name"] == "Sponge")
    sponge_collider = fid(sponge.path, COL)
    launcher(sponge, sponge_collider, 0, sponge_spec["launch"], squash=sponge.visual.tr,
             on_launched=[sound("PlaySpongeBounce", sponge.tr)])

    # The water and the safe spots it puts the Pepper back on
    markers = hazard_markers(sink, layout.HAZARD_MARKERS, layout.SOLIDS)
    water = next(h for h in layout.HAZARDS if h["name"] == "SinkWater")
    kill_zone("Water", sink, water, markers, "water", ORDER["water"], fell_in="PlayFallInWater")

    # Timed hazards: a trigger over the area that hurts, and a greybox visual per phase
    for h in layout.HAZARDS:
        if h["kind"] == "TimedHazard":
            timed_hazard(h, hazards)

    # Pickups. Seeds are gems recoloured, counted apart from the gems.
    seeds = scene.counter("SeedCounter", quest, len(layout.SEEDS))
    scene.pickups(pickups, layout.GEMS, layout.CHERRIES, layout.SEEDS, seeds)

    extras = build_quest(quest, seeds, scene.light_shaft_prefab())
    build_entrance(kitchen)

    scene.checkpoints(checkpoints, layout.CHECKPOINTS)

    # Enemies go under the scene's Enemies group, each with its two patrol points
    under_enemies = scene.enemies(layout.ENEMIES)

    return kitchen, under_enemies, extras, seeds


# --- The way out ----------------------------------------------------------------------------
SASH_OPEN = 0.22        # an open sash's width, seen from inside, as a fraction of its shut width


def build_window(quest, light_shaft):
    """The window: shut, open, the swing between, the light and the leaves it lets in."""
    win = layout.WINDOW
    x0, x1, y0, y1 = win["x0"], win["x1"], win["y0"], win["y1"]
    mid_x, mid_y = (x0 + x1) / 2, (y0 + y1) / 2
    sill_top = layout.solid("Sill")[4]

    window = Node("Window", quest, (mid_x, mid_y))
    # The garden at sunset is always there behind the glass: the goal, seen from the start
    art_node("View", window, "window_view", x0, x1, y0, y1, ORDER["view"])
    art_node("Frame", window, "window_frame", x0 - 0.2, x1 + 0.2, sill_top, y1 + 0.2, ORDER["frame"])

    # Shut, the two sashes meet in the middle. Open, the same sashes start there and swing.
    half = (x1 - x0) / 2
    shut = Node("Shut", window, (mid_x, mid_y))
    art_node("Sash_L", shut, "sash", x0, mid_x, y0, y1, ORDER["sash"])
    art_node("Sash_R", shut, "sash", mid_x, x1, y0, y1, ORDER["sash"], mirrored=True)

    opened = Node("Open", window, (mid_x, mid_y), active=False)

    # Each sash hangs on a hinge at its outer edge. The hinge's x scale is the open look; the
    # sash is placed as if the hinge were unscaled, and the scale squeezes it into place.
    sashes = []
    for side, hinge_x, sign in (("L", x0, 1), ("R", x1, -1)):
        hinge = Node(f"Hinge_{side}", opened, (hinge_x, mid_y), scale=(sign * SASH_OPEN, 1))
        art_node("Sash", hinge, "sash", hinge_x, hinge_x + half, y0, y1, ORDER["sash"])
        sashes.append(hinge.tr)

    # The evening light, slanting in from the top of the window toward the room
    light = Instance("EveningLight", light_shaft, (mid_x + 0.6, y1 - 0.1), opened,
                     scale=(2.2, 1.35), angle=-28)
    light.override("renderer", "m_Color.r", "1")
    light.override("renderer", "m_Color.g", "0.74")
    light.override("renderer", "m_Color.b", "0.48")
    light.override("renderer", "m_Color.a", "0.3")

    # Leaves blowing in. The field wraps at its edges: a leaf that leaves on the left comes
    # back at the window, as the next one blowing in.
    scene.drifters(opened, "Leaves", "Leaf", (x1 - 4.0, mid_y - 0.2), "leaf", 8, (8.0, y1 - y0),
                   ("#8DB255", "#C9A23A", "#D2733A"), ORDER["props"], (0.25, 0.42), (-0.75, -0.35), (-0.25, 0.05))

    return window, shut, opened, sashes


def build_quest(quest, seeds, light_shaft):
    """The latch, the window it opens, the flowerpot, the way out, and the camera reveal
    that first shows the window. Returns the extra documents the build has to write."""
    sprite_ref, sprite_doc = scene.player_sprite()
    window, shut, opened, sashes = build_window(quest, light_shaft)
    sill_top = layout.solid("Sill")[4]

    # The way out: live once the window is open
    ez = layout.EXIT_ZONE
    exit_node = Node("Exit", window, ((ez["x0"] + ez["x1"]) / 2, (ez["y0"] + ez["y1"]) / 2), active=False)
    exit_trigger = exit_node.box((ez["x1"] - ez["x0"], ez["y1"] - ez["y0"]), trigger=True)
    stand = Node("StandSpot", exit_node, (layout.EXIT_STAND_X, sill_top + FEET))
    hop_x, hop_y = layout.EXIT_HOP_TO
    hop = Node("HopTarget", exit_node, (hop_x, hop_y + FEET))

    gate = window.script("Assets/Scripts/World/WindowGate.cs", "WindowGate", [
        ("hideWhenOpen", ref_list([shut.go])), ("showWhenOpen", ref_list([opened.go, exit_node.go])),
        ("sashes", ref_list(sashes)), ("swingTime", 0.7),
        ("onOpened", unity_event([sound("PlayWindowOpened", window.tr)]))])

    # The latch: knocked flat by a landing, and the window opens
    _, x0, x1, y0, y1, _ = layout.solid("Latch")
    cx, hinge_y = (x0 + x1) / 2, y0 + 0.1
    latch = Node("Latch", quest, (cx, (y0 + y1) / 2), layer=6)
    body = latch.box((x1 - x0, y1 - y0))
    art_node("Base", latch, "latch_base", x0 - 0.05, x1 + 0.05, y0, hinge_y, ORDER["props"])
    up = art_node("Up", latch, "latch_up", x0, x1, hinge_y, y1, ORDER["props"])
    # Lying flat to the right of its hinge; the lever swings it down from upright
    down = Node("Down", latch, (cx, hinge_y), active=False)
    length = y1 - hinge_y
    art_node("Lever", down, "latch_down", cx, cx + length, hinge_y - 0.15, hinge_y + 0.15, ORDER["props"])
    latch.script("Assets/Scripts/World/LatchLever.cs", "LatchLever", [
        ("player", ref(PLAYER_CONTROLLER)), ("body", ref(body)), ("upLook", ref(up.go)),
        ("downLook", ref(down.tr)), ("fallTime", 0.14), ("fallFrom", 90),
        ("onPulled", unity_event([(gate, "WindowGate, Assembly-CSharp", "Open"),
                                  sound("PlayLatchPulled", latch.tr)]))])

    # The flowerpot, and the sprout that comes up in it when the seeds are planted. The
    # sprout grows from its pivot, down in the soil, and draws behind the pot.
    pot_x, pot_y = layout.FLOWERPOT
    pot = art_node("Flowerpot", quest, "flowerpot", pot_x - 0.4, pot_x + 0.4, pot_y, pot_y + 0.5, ORDER["props"])
    sprout = Node("Sprout", pot, (pot_x, pot_y + 0.4), active=False)
    art_node("Plant", sprout, "sprout", pot_x - 0.3, pot_x + 0.3, pot_y + 0.4, pot_y + 1.0, ORDER["room"])

    scene.level_exit(exit_node, exit_trigger, sprite_ref, stand.tr, hop.tr, layout.NEXT_SCENE, seeds=seeds,
                     seeds_needed=len(layout.SEEDS), sprout=sprout.tr,
                     on_started=[sound("PlayLevelComplete")], on_sprouted=[sound("PlaySprout", sprout.tr)])

    build_reveal(quest)
    return [sprite_doc]


def build_entrance(kitchen):
    """The way in: the grocery bag the Pepper was brought home in, lying on its side on the
    counter, and the LevelEntrance that slides the Pepper out of its mouth and tumbles it onto
    the cutting board. The bag's near side draws in front of the Pepper, so it is hidden until
    it comes out. No colliders: the bag is only to look at."""
    sprite_ref, _ = scene.player_sprite()
    bag, ent = layout.GROCERY_BAG, layout.ENTRANCE
    x0, x1, y0, y1 = bag["x0"], bag["x1"], bag["y0"], bag["y1"]
    entrance = Node("Entrance", kitchen, ((x0 + x1) / 2, (y0 + y1) / 2))
    art_node("GroceryBag", entrance, "grocery_bag", x0, x1 + draw_art.LOAF_OUT, y0, y1, ORDER["props"])
    art_node("GroceryBag_Front", entrance, "grocery_bag_front", x0, x1 - bag["mouth"], y0, y1, ORDER["bag_front"])
    lx, ly = layout.LEMON
    art_node("Lemon", entrance, "lemon", lx - 0.17, lx + 0.17, ly, ly + 0.26, ORDER["props"])

    start = Node("From", entrance, (ent["start"][0], ent["start"][1] + FEET))
    step = Node("StepOut", entrance, (ent["step"][0], ent["step"][1] + FEET))
    land = Node("LandOn", entrance, (ent["land"][0], ent["land"][1] + FEET))
    scene.level_entrance(entrance, sprite_ref, start.tr, step.tr, land.tr, start_delay=0.5, come_time=0.8,
                         hop_height=ent["hop_height"], hop_time=ent["hop_time"], hop_turns=ent["turns"])


def build_reveal(quest):
    """On the shelf past CP3 the view slides right to the window: a second Cinemachine
    camera, off until the Pepper stands in the zone. It follows the Pepper from further
    back with the Pepper near the left edge; the confiner keeps the view in the room."""
    win = layout.WINDOW
    scene.reveal_camera(quest, layout.REVEAL_ZONE, (win["x0"] - 2.8, (win["y0"] + win["y1"]) / 2),
                        layout.REVEAL_CAMERA["ortho_size"], layout.REVEAL_CAMERA["screen_x"])


# --- The rig -------------------------------------------------------------------------------
def patch(docs, under_enemies, seeds):
    edit = scene.patch_rig(docs, layout.SPAWN, layout.CAMERA_BOUNDS, under_enemies, seeds)

    edit(FOREST_PARALLAX, lambda d: set_line(d, "m_IsActive", "0"))

    for inst, name, x, y in FLIES:
        edit(inst, lambda d, name=name, x=x, y=y: set_mod(set_mod(set_mod(
            d, "m_Name", name), "m_LocalPosition.x", num(x)), "m_LocalPosition.y", num(y)))
    for inst, name, x, y, (scx, scy) in DOWNLIGHTS:
        edit(inst, lambda d, name=name, x=x, y=y, scx=scx, scy=scy: set_mod(set_mod(set_mod(set_mod(set_mod(
            d, "m_Name", name), "m_LocalPosition.x", num(x)), "m_LocalPosition.y", num(y)),
            "m_LocalScale.x", num(scx)), "m_LocalScale.y", num(scy)))

    return docs


if __name__ == "__main__":
    sys.exit(scene.main(SCENE, build_kitchen, patch))
