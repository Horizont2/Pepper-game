"""
Level 2 - The Street. Builds the level into Assets/Scenes/Lvl2.unity from layout.py.

    python3 Tools/level2/build_scene.py           build the street, then verify the scene
    python3 Tools/level2/build_scene.py --check   only verify the scene

The first run makes the scene: the kitchen's scene with the kitchen taken out (levelkit's
seed()), so the street starts with the same camera rig, Player, HUD, Audio, Enemies group and
ambient dust. After that the scene is the team's: later runs rewrite only what the build owns.

What it owns, as in the kitchen: every object whose fileID is in levelkit's OWNED range - the
whole Street hierarchy, the two enemies and their patrol points, and the stripped stand-in for
the Player's sprite that the way out fades. Each run deletes all of that and writes it again
from layout.py, so change layout.py or this file, not those objects in the editor. Objects the
team adds in the editor get Unity's own random fileIDs and are left alone.

It also moves a few scene objects it does not own: the Player and PlayerSpawn, the camera
bounds, the cameras' starting place, and the global light's colour (dusk). The AudioManager is
pointed at the camera; the street's objects call its Play methods from their events, and the
sounds themselves are filled in on the AudioManager.

Every sprite is one of draw_art.py's pictures, so run that first when the art has changed.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import draw_art  # noqa: E402  (the path has to be set up first)
import layout  # noqa: E402
from levelkit import scene  # noqa: E402
from levelkit.scene import (COL, FEET, STAND, Instance, Node, art_node, fid, hazard_markers,  # noqa: E402
                            kill_zone, launcher, solid_node, sound)

SCENE = os.path.join(scene.REPO, "Assets", "Scenes", "Lvl2.unity")
scene.use_pictures(draw_art.PICTURES)

# The kitchen's own objects outside the owned range, taken out when the street's scene is first
# made from the kitchen's: the forest parallax, the old "back" sprite, the flies and downlights.
KITCHEN_ONLY = [1900000002, 1322809557] + [2040000000000000015 + 10 * k for k in range(12)]

# --- Look -------------------------------------------------------------------------------
SOLID_ART = {
    "House_Wall": "brick_pillar", "WindowLedge": "window_ledge", "FlowerBox": "flower_box",
    "MeterBox": "meter_box", "Pavement_A": "pavement", "Pavement_B": "pavement",
    "Gutter": "asphalt", "DrainFloor": "plain", "Road": "asphalt",
    "Crate_Low": "crate_low", "Crate_High": "crate_high", "Stall": "stall", "PepperCrate": "pepper_crate",
    "Scale": "scale", "StallRoof": "stall_roof", "CrateStack": "crate_stack", "Truck": "truck",
    "Crate_Bed": "crate_bed", "Cab": "cab",
}
# The pavement's walking strip, along the top of the kerb. Not under the truck, which stands
# in front of the kerb and hides it.
TOPS = {"Pavement_A": (-4.0, 28.0), "Pavement_B": (44.0, 67.6)}
DRAIN_DARK = "#2E3340"
NEIGHBOUR_BRICK = "#F2DED6"     # the house next door: the same bricks, a little paler
GARDEN_BRICK = "#E6D0C8"

# Sorting orders. The Pepper draws at 2 and the enemies at 0. The crate the Pepper climbs into
# draws in front of it, so it disappears inside.
ORDER = dict(sky=-120, moon=-118, town=-115, side_street=-112, wall=-110, facade=-105, furniture=-100, drain=-1,
             room=0, shadow=0, tops=1, props=1, vehicle=1, hazards=3, water=4, crate_front=5)

# Street lamps: x of each post. Their light falls on the pavement.
LAMPS = [6.1, 26.9, 44.95, 62.2]
LAMP_HEIGHT = 8.6               # the picture's height; the lantern's bottom is 1 unit under the top
LAMP_LIGHT = (1.0, 0.84, 0.55, 0.22)

FACADE_TOP = 9.0                # as high as the camera ever looks


# --- The backdrop -------------------------------------------------------------------------
def build_backdrop(street):
    """The sky, the far town, the view down the side street, the house fronts and what stands
    in front of them. No colliders: it is all behind the playfield."""
    back = Node("Backdrop", street)
    town = layout.TOWN_END
    # Far layers, each laid out as seen from its anchor and sliding against the camera
    for name, picture, far, order in (("Sky", "sky", layout.SKY, ORDER["sky"]),
                                      ("FarTown", "far_city", layout.FAR_TOWN, ORDER["town"])):
        node = art_node(name, back, picture, far["x0"], far["x1"], far["y0"], far["y1"], order)
        scene.parallax(node, far["factor"], far["vertical"], anchor=layout.FAR_ANCHOR)
    moon = layout.MOON
    (mx, my), g = moon["seen"], moon["glow"]
    node = art_node("Moon", back, "moon", mx - g, mx + g, my - g, my + g, ORDER["moon"])
    scene.parallax(node, moon["factor"], moon["vertical"], anchor=moon["anchor"])
    ss = layout.SIDE_STREET
    art_node("SideStreet", back, "side_street", ss["x0"], ss["x1"], ss["y0"], ss["y0"] + 10.1, ORDER["side_street"])

    fronts = Node("HouseFronts", back)
    build_home(fronts)
    build_neighbour(fronts)
    build_shops(fronts)
    # Where the town ends: a low garden wall, the far town over it
    wall = Node("GardenWall", fronts, ((town + 79.0) / 2, 0.5))
    art_node("Bricks", wall, "bricks", town, 79.0, 0.0, 1.0, ORDER["wall"], tint=GARDEN_BRICK)
    art_node("Coping", wall, "pavement_top", town, 79.0, 1.0, layout.WALL_TOP, ORDER["facade"])

    furniture = Node("StreetFurniture", back)
    bus = layout.BUS_STOP
    art_node("BusStop", furniture, "bus_stop", bus["x"] - 0.8, bus["x"] + 0.8, 0.0, 8.4, ORDER["furniture"])
    art_node("Bench", furniture, "bench", bus["bench_x0"], bus["bench_x1"], 0.0, 2.6, ORDER["furniture"])
    light = scene.light_shaft_prefab()
    for i, x in enumerate(LAMPS, 1):
        lamp = art_node(f"Lamp_{i}", furniture, "street_lamp", x - 0.5, x + 0.5, 0.0, LAMP_HEIGHT, ORDER["furniture"])
        # The light shaft hangs from its top edge: from the lantern down to the pavement
        lantern = LAMP_HEIGHT - 1.0
        pool = Instance("Light", light, (x, lantern), lamp, scale=(2.4, lantern / 4))
        for channel, value in zip("rgba", LAMP_LIGHT):
            pool.override("renderer", f"m_Color.{channel}", scene.num(value))

    # The road in front of the pavements, where the camera looks down past the kerb
    cb = layout.CAMERA_BOUNDS
    for name, x0, x1 in (("RoadFront_A", cb["x0"], 28.0), ("RoadFront_B", 44.0, cb["x1"])):
        art_node(name, back, "asphalt", x0, x1, cb["y0"], layout.ROAD, ORDER["room"])


def build_home(fronts):
    """The Pepper's house: the kitchen window, swung open, over its stone ledge."""
    # A front is a plain node with its wall as one child: a tiled picture's node is scaled to
    # fit its tiles, and that scale would squeeze anything hung under it.
    home = Node("Home", fronts, (2.7, FACADE_TOP / 2))
    art_node("Bricks", home, "bricks", -4.0, 9.4, 0.0, FACADE_TOP, ORDER["wall"])
    kw = layout.KITCHEN_WINDOW
    art_node("KitchenWindow", home, "kitchen_window_out", kw["x0"] - 0.2, kw["x1"] + 0.2, kw["y0"],
             kw["y1"] + 0.2, ORDER["facade"])
    art_node("Window_Ground", home, "house_window", -3.0, -0.4, 0.4, 3.6, ORDER["facade"])
    art_node("FrontDoor", home, "front_door", 0.2, 2.3, 0.0, 3.92, ORDER["facade"])
    box = layout.solid("FlowerBox")
    art_node("Window_Upper", home, "house_window", box[1] + 0.1, box[1] + 2.7, box[4], box[4] + 3.2, ORDER["facade"])
    art_node("Drainpipe", home, "drainpipe", 9.25, 9.55, 0.0, FACADE_TOP, ORDER["facade"])


def build_neighbour(fronts):
    house = Node("Neighbour", fronts, (18.45, FACADE_TOP / 2))
    art_node("Bricks", house, "bricks", 9.4, 27.5, 0.0, FACADE_TOP, ORDER["wall"], tint=NEIGHBOUR_BRICK)
    for i, x in enumerate((14.2, 22.0), 1):
        art_node(f"Window_Ground_{i}", house, "house_window", x, x + 2.6, 0.4, 3.6, ORDER["facade"])
    for i, x in enumerate((12.4, 17.4, 22.4), 1):
        art_node(f"Window_Upper_{i}", house, "house_window", x, x + 2.6, 4.8, 8.0, ORDER["facade"])
    art_node("Corner", house, "corner_stones", 27.5, 28.0, 0.0, FACADE_TOP, ORDER["facade"])


def build_shops(fronts):
    """The greengrocer's, its stall set out in front, and the shop beside it."""
    town = layout.TOWN_END
    shops = Node("Shops", fronts, ((44.0 + town) / 2, FACADE_TOP / 2))
    art_node("Plaster", shops, "shop_wall", 44.5, town - 0.5, 0.0, FACADE_TOP, ORDER["wall"])
    art_node("Corner_L", shops, "corner_stones", 44.0, 44.5, 0.0, FACADE_TOP, ORDER["facade"], mirrored=True)
    art_node("Corner_R", shops, "corner_stones", town - 0.5, town, 0.0, FACADE_TOP, ORDER["facade"])
    art_node("Window_A", shops, "shop_window", 45.4, 49.8, 0.3, 3.5, ORDER["facade"])
    art_node("Awning_A", shops, "shop_awning", 45.1, 50.1, 3.5, 4.7, ORDER["facade"])
    art_node("Window_B", shops, "shop_window", 53.0, 57.4, 0.3, 3.5, ORDER["facade"])
    art_node("Cornice", shops, "shop_cornice", 44.5, town - 0.5, 5.6, 5.9, ORDER["facade"])
    for i, x in enumerate((45.8, 50.4, 55.0), 1):
        art_node(f"Window_Upper_{i}", shops, "house_window", x, x + 2.34, 6.0, 8.88, ORDER["facade"])


# --- The playfield --------------------------------------------------------------------------
def build_solids(street):
    """Every solid, on the Ground layer, which is also the wall layer. Returns the scale's node."""
    ground = Node("Ground", street)
    props = Node("Props", street)
    vehicles = Node("Truck", street)
    scale = None
    for name, x0, x1, y0, y1, kind in layout.SOLIDS:
        art = SOLID_ART[name]
        if name in ("Truck", "Cab"):
            solid_node(name, vehicles, x0, x1, y0, y1, art, ORDER["vehicle"])
        elif name == "Crate_Bed":
            solid_node(name, vehicles, x0, x1, y0, y1, art, ORDER["crate_front"])
        elif name == "DrainFloor":
            node = Node(name, ground, ((x0 + x1) / 2, (y0 + y1) / 2), layer=6)
            node.box((x1 - x0, y1 - y0))
            node.sprite(art, (x1 - x0, y1 - y0), ORDER["drain"], tint=DRAIN_DARK)
        elif kind == "bouncy":
            # The collider stays put on the root; the squash goes on a sprite-only child
            scale = Node(name, props, ((x0 + x1) / 2, (y0 + y1) / 2), layer=6)
            scale.box((x1 - x0, y1 - y0))
            scale.visual = art_node("Visual", scale, art, x0, x1, y0, y1, ORDER["props"])
        elif kind == "structure":
            node = solid_node(name, ground, x0, x1, y0, y1, art, ORDER["room"])
            if name in TOPS:
                tx0, tx1 = TOPS[name]
                art_node("Top", node, "pavement_top", tx0, tx1, y1 - 0.12, y1, ORDER["tops"])
        else:
            solid_node(name, props, x0, x1, y0, y1, art, ORDER["props"])
    build_dressing(props)
    return scale


def build_dressing(props):
    """What stands on the solids without being one: flowers in the box, the stall's posts and
    the canvas edge under its roof, the drain's grate propped against the kerb."""
    box = layout.solid("FlowerBox")
    art_node("Flowers", props, "flowers", box[1] + 0.1, box[2] - 0.1, box[4], box[4] + 0.7, ORDER["props"])
    stall, roof = layout.solid("Stall"), layout.solid("StallRoof")
    for side, x in (("L", stall[1] + 0.1), ("R", roof[2] - 0.2)):
        art_node(f"StallPost_{side}", props, "stall_post", x - 0.08, x + 0.08, stall[4], roof[3], ORDER["room"])
    art_node("StallValance", props, "stall_valance", roof[1], roof[2], roof[3] - 0.5, roof[3], ORDER["props"])
    art_node("DrainGrate", props, "drain_grate", 28.05, 29.25, layout.ROAD, layout.ROAD + 1.4, ORDER["props"],
             mirrored=True)


# --- Hazards ---------------------------------------------------------------------------------
SHOE_RAISED = {"High": 1.9, "Warn": 1.5, "Lift": 0.6, "Down": 0.0}


def shoe_looks(root, h):
    """A big shoe and the trouser leg over it, at four heights. The shoe's shadow on the
    pavement, as the weight shifts, is the tell."""
    x0, x1, tall = h["x0"], h["x1"], h["y1"] - h["y0"]
    looks = {}
    for name, lift in SHOE_RAISED.items():
        bottom = h["y0"] + lift
        look = Node(name, root, ((x0 + x1) / 2, bottom + tall / 2))
        art_node("Shoe", look, "shoe", x0, x1, bottom, bottom + tall, ORDER["hazards"])
        art_node("Leg", look, "trouser_leg", x0 + 1.1, x0 + 2.2, bottom + tall - 0.1, bottom + tall + 7.9,
                 ORDER["hazards"])
        looks[name] = look
    warn = looks["Warn"]
    art_node("Shadow", warn, "shoe_shadow", x0 - 0.2, x1 + 0.2, h["y0"] - 0.06, h["y0"] + 0.24, ORDER["shadow"])
    return {"up": (looks["High"], 0), "shadow": (warn, 0.02), "stomp": (looks["Down"], 0),
            "down": (looks["Down"], 0), "lift": (looks["Lift"], 0)}


def bike_looks(root, h):
    """The bike's lamp and bell coming down the side street, its wheels crossing edge-on, the
    spray they flick up."""
    cx, road = (h["x0"] + h["x1"]) / 2, h["y0"]
    tell = art_node("Bell", root, "bike_tell", cx - 0.8, cx + 0.8, road - draw_art.POOL, road + 2.6, ORDER["hazards"])
    wheel = art_node("Wheel", root, "bike_wheel", h["x0"] - 0.05, h["x1"] + 0.05, road, h["y1"], ORDER["hazards"])
    spray = art_node("Spray", root, "spray", cx - 0.8, cx + 0.8, road, road + 0.8, ORDER["hazards"])
    return {"bell": (tell, 0.01), "front": (wheel, 0), "between": (spray, 0), "back": (wheel, 0),
            "spray": (spray, 0)}


def car_looks(root, h):
    """Headlights growing down the side street, the tyres crossing, the car's dark underside
    passing over between them, and its exhaust hanging after."""
    cx, road = (h["x0"] + h["x1"]) / 2, h["y0"]
    lights = art_node("Headlights", root, "headlights", cx - 1.6, cx + 1.6, road - draw_art.POOL, road + 3.0, ORDER["hazards"])
    tyre = art_node("Tyre", root, "car_tyre", h["x0"] - 0.05, h["x1"] + 0.05, road, h["y1"], ORDER["hazards"])
    # The car's body is far taller than the screen: between the tyres, its underside fills
    # the view from just over the Pepper's head
    under = art_node("Underside", root, "car_shadow", cx - 2.5, cx + 2.5, road + 1.4, h["y1"], ORDER["hazards"])
    exhaust = art_node("Exhaust", root, "exhaust", h["x0"], h["x1"], road, road + 1.0, ORDER["hazards"])
    return {"lights": (lights, 0), "front": (tyre, 0), "between": (under, 0), "back": (tyre, 0),
            "gone": (exhaust, 0)}


HAZARD_LOOKS = {"Shoe": shoe_looks, "BikeLane": bike_looks, "CarLane": car_looks}

# The sound each phase starts with: the tell, and the strike.
PHASE_SOUNDS = {
    ("Shoe", "shadow"): "PlayShoeShift", ("Shoe", "stomp"): "PlayShoeStomp",
    ("BikeLane", "bell"): "PlayBikeBell", ("BikeLane", "front"): "PlayBikePass",
    ("CarLane", "lights"): "PlayCarApproach", ("CarLane", "front"): "PlayCarPass",
}


def build_hazards(street, scale):
    hazards = Node("Hazards", street)
    for h in layout.HAZARDS:
        if h["kind"] == "TimedHazard":
            scene.timed_hazard(h, hazards, HAZARD_LOOKS, PHASE_SOUNDS)

    # The open drain: the dark inside, the water, and the safe spots it puts the Pepper back on
    drain = Node("Drain", street)
    spec = next(h for h in layout.HAZARDS if h["name"] == "Drain")
    art_node("Inside", drain, "plain", spec["x0"], spec["x1"], spec["y0"], layout.ROAD, ORDER["drain"],
             tint=DRAIN_DARK)
    markers = hazard_markers(drain, layout.HAZARD_MARKERS, layout.SOLIDS)
    water = kill_zone("Water", drain, spec, markers, None, ORDER["water"], fell_in="PlayFallInWater")
    art_node("Surface", water, "drain_water", spec["x0"], spec["x1"], spec["y1"] - 0.6, spec["y1"], ORDER["water"])
    art_node("Deep", water, "plain", spec["x0"], spec["x1"], spec["y0"], spec["y1"] - 0.6, ORDER["water"],
             tint="#28384A")

    # The scale throws on every landing
    spec = next(h for h in layout.HAZARDS if h["name"] == "Scale")
    launcher(scale, fid(scale.path, COL), 0, spec["launch"], squash=scale.visual.tr,
             on_launched=[sound("PlayScaleBounce", scale.tr)])


# --- The way out ------------------------------------------------------------------------------
def build_quest(street):
    """The way out - into the empty crate on the farmer's truck - and the camera reveal from
    the stall that first shows the truck. Returns the extra documents the build has to write."""
    quest = Node("Quest", street)
    sprite_ref, sprite_doc = scene.player_sprite()

    ez = layout.EXIT_ZONE
    exit_node = Node("Exit", quest, ((ez["x0"] + ez["x1"]) / 2, (ez["y0"] + ez["y1"]) / 2))
    trigger = exit_node.box((ez["x1"] - ez["x0"], ez["y1"] - ez["y0"]), trigger=True)
    bed = layout.solid("Truck")[4]
    stand = Node("StandSpot", exit_node, (layout.solid("Crate_Bed")[1] - 0.45, bed + FEET))
    hop_x, hop_y = layout.EXIT_HOP_TO
    hop = Node("HopTarget", exit_node, (hop_x, hop_y + FEET))
    # Up over the crate's rim, down inside it, and gone: the crate draws in front of the Pepper
    scene.level_exit(exit_node, trigger, sprite_ref, stand.tr, hop.tr, layout.NEXT_SCENE,
                     hop_height=1.1, hop_time=0.55, out_time=0.6, out_rise=-0.35, out_scale=0.7,
                     on_started=[sound("PlayLevelComplete")])

    scene.reveal_camera(quest, layout.REVEAL_ZONE, (63.0, 3.0), layout.REVEAL_CAMERA["ortho_size"],
                        layout.REVEAL_CAMERA["screen_x"])
    return [sprite_doc]


def build_entrance(street):
    """The way in: out of the kitchen window, where the kitchen's way out left off. The Pepper
    comes forward from the counter inside, growing and fading in, onto the window's stone sill,
    and hops down onto the ledge."""
    sprite_ref, _ = scene.player_sprite()
    ent = layout.ENTRANCE
    entrance = Node("Entrance", street, (ent["step"][0], ent["step"][1] + FEET))
    start = Node("From", entrance, (ent["start"][0], ent["start"][1] + FEET * ent["from_scale"]))
    step = Node("StepOut", entrance, (ent["step"][0], ent["step"][1] + FEET))
    land = Node("LandOn", entrance, (ent["land"][0], ent["land"][1] + FEET))
    scene.level_entrance(entrance, sprite_ref, start.tr, step.tr, land.tr, from_scale=ent["from_scale"],
                         fade_in=True, start_delay=0.4, come_time=0.7, hop_height=0.4, hop_time=0.42)


def build_street():
    """The Street hierarchy, plus the nodes and instances that hang under Enemies."""
    street = Node("Street")
    build_backdrop(street)
    scale = build_solids(street)
    build_hazards(street, scale)

    pickups = Node("Pickups", street)
    scene.pickups(pickups, layout.GEMS, layout.CHERRIES)
    scene.checkpoints(Node("Checkpoints", street), layout.CHECKPOINTS)
    extras = build_quest(street)
    build_entrance(street)

    # Leaves blowing down the street, around the camera wherever it is
    scene.drifters(street, "Leaves", "Leaf", layout.SPAWN, "leaf", 7, (9.0, 5.0),
                   ("#C9A23A", "#D2733A", "#B5574A", "#8DB255"), ORDER["props"], (0.22, 0.36),
                   (-0.8, -0.35), (-0.2, 0.05), follow=scene.MAIN_CAMERA_TRANSFORM)

    under_enemies = scene.enemies(layout.ENEMIES)
    return street, under_enemies, extras, None


# --- The rig ----------------------------------------------------------------------------------
DUSK = "#E8E2F2"                # the global light: a little lilac
ASPECT = 16 / 9                 # the Game view the camera numbers are worked out for


def start_view(docs):
    """Where the follow camera first looks: the Pepper on the ledge, held inside the bounds."""
    lens = next(d for d in docs if "OrthographicSize" in d and "m_GameObject: {fileID: 409772377}" in d)
    half_h = float(re.search(r"OrthographicSize: ([\d.]+)", lens).group(1))
    half_w = half_h * ASPECT
    cb = layout.CAMERA_BOUNDS
    x, y = layout.SPAWN[0], layout.SPAWN[1] + STAND
    return (min(max(x, cb["x0"] + half_w), cb["x1"] - half_w), min(max(y, cb["y0"] + half_h), cb["y1"] - half_h))


def patch(docs, under_enemies, _):
    edit = scene.patch_rig(docs, layout.SPAWN, layout.CAMERA_BOUNDS, under_enemies)
    scene.start_cameras(edit, start_view(docs))
    scene.tint_global_light(docs, DUSK)
    return docs


if __name__ == "__main__":
    if scene.seed(SCENE, KITCHEN_ONLY):
        print("made", os.path.relpath(SCENE, scene.REPO), "from the kitchen's scene")
    sys.exit(scene.main(SCENE, build_street, patch))
