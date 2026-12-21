"""
Level 3 - The Field. Builds the level into Assets/Scenes/Lvl3.unity from layout.py.

    python3 Tools/level3/build_scene.py           build the field, then verify the scene
    python3 Tools/level3/build_scene.py --check   only verify the scene

The first run makes the scene: the kitchen's scene with the kitchen taken out (levelkit's
seed()), so the field starts with the same camera rig, Player, HUD, Audio, Enemies group and
ambient dust. After that the scene is the team's: later runs rewrite only what the build owns.

What it owns, as in the kitchen and the street: every object whose fileID is in levelkit's
OWNED range - the whole Field hierarchy, the three animals and their patrol points, and the
stripped stand-in for the Player's sprite that the way out fades. Each run deletes all of that
and writes it again from layout.py, so change layout.py or this file, not those objects in the
editor. Objects the team adds in the editor get Unity's own random fileIDs and are left alone.

It also moves a few scene objects it does not own: the Player and PlayerSpawn, the camera
bounds, the cameras' starting place, and the global light's colour (sunset). The AudioManager
is pointed at the camera and at the seed counter; the field's objects call its Play methods
from their events, and the sounds themselves are filled in on the AudioManager.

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
from levelkit.scene import (FEET, STAND, Node, art_node, hazard_markers, kill_zone, launcher,  # noqa: E402
                            solid_node, sound)

SCENE = os.path.join(scene.REPO, "Assets", "Scenes", "Lvl3.unity")
scene.use_pictures(draw_art.PICTURES)

# The kitchen's own objects outside the owned range, taken out when the field's scene is first
# made from the kitchen's: the forest parallax, the old "back" sprite, the flies and downlights.
KITCHEN_ONLY = [1900000002, 1322809557] + [2040000000000000015 + 10 * k for k in range(12)]

# --- Look -------------------------------------------------------------------------------
SOLID_ART = {
    "Hedge": "hedge", "Ground_A": "soil", "Ground_B": "soil", "Rise": "soil", "DitchFloor": "plain",
    "FallenCrate": "fallen_crate", "StoneWall": "stone_wall", "Stump": "stump",
    "Branch_Low": "branch", "Branch_High": "branch", "Branch_Top": "branch",
    "SteppingStone": "stepping_stone", "ValveBox": "valve_box", "TowerDeck": "tower_deck",
    "HayBale_1": "hay_bale_1", "HayBale_2": "hay_bale_2", "HayBale_3": "hay_bale_3", "HayStack": "hay_stack",
    "Shed": "shed",
}
GRASSED = ("Ground_A", "Ground_B", "Rise")      # the grass strip along the top
DITCH_MUD = "#4A3226"

# Sorting orders. The Pepper draws at 2 and the enemies at 0. The soft soil at the plant's foot
# draws in front of the Pepper, so it settles into it.
ORDER = dict(sky=-120, sun=-118, hills=-116, farmhouse=-114, truck=-113, crops=-112, tree=-108, scarecrow=-106,
             tower=-104, back_props=-100, ditch=-1, room=0, tops=1, props=1, sprouts=4, hazards=3, water=4,
             soil_front=5, crate_front=5)


# --- The backdrop -------------------------------------------------------------------------
def build_backdrop(field):
    """The sky with the sun going down, the hills, the farmhouse, the rows of pepper plants,
    and what stands behind the playfield: the apple tree, the water tower, the hive on its
    post, the scarecrow and the Pepper's own plant. No colliders."""
    back = Node("Backdrop", field)
    # Far layers, each laid out as seen from its anchor and sliding against the camera
    sky = layout.SKY
    sky_node = art_node("Sky", back, "sky", sky["x0"], sky["x1"], sky["y0"], sky["y1"], ORDER["sky"])
    scene.parallax(sky_node, sky["factor"], sky["vertical"], anchor=layout.FAR_ANCHOR)
    for name, picture, body in (("Sun", "sun", layout.SUN), ("Moon", "moon", layout.MOON)):
        (x, y), g = body["seen"], body["glow"]
        node = art_node(name, back, picture, x - g, x + g, y - g, y + g, ORDER["sun"])
        scene.parallax(node, body["factor"], body["vertical"], anchor=body["anchor"])
    hills = layout.HILLS
    far = Node("FarHills", back, ((hills["x0"] + hills["x1"]) / 2, (hills["y0"] + hills["y1"]) / 2))
    art_node("Hills", far, "far_hills", hills["x0"], hills["x1"], hills["y0"], hills["y1"], ORDER["hills"])
    house = layout.FARMHOUSE
    art_node("Farmhouse", far, "farmhouse", house["x0"], house["x1"], house["y0"], house["y1"], ORDER["farmhouse"])
    scene.parallax(far, hills["factor"], hills["vertical"], anchor=layout.FAR_ANCHOR)

    # The pepper plants stand at the back of the field itself, so they do not move
    cb = layout.CAMERA_BOUNDS
    art_node("PepperRows", back, "crop_rows", cb["x0"], cb["x1"], -0.05, 1.15, ORDER["crops"])

    tree = Node("AppleTree", back, ((layout.TREE["crown_x0"] + layout.TREE["crown_x1"]) / 2, 3.2))
    t = layout.TREE
    art_node("Trunk", tree, "tree_trunk", t["trunk_x0"] - 0.3, t["trunk_x1"] + 0.3, 0.0, t["crown_y0"] + 1.6,
             ORDER["tree"])
    art_node("Crown", tree, "tree_crown", t["crown_x0"], t["crown_x1"], t["crown_y0"], t["crown_y1"],
             ORDER["tree"])

    deck = layout.solid("TowerDeck")
    art_node("WaterTower", back, "water_tower", deck[1] - 0.1, deck[2] + 0.1, 0.0, draw_art.TOWER_HEIGHT, ORDER["tower"])

    hive = layout.HIVE
    beehive = Node("Beehive", back, (hive["x"], (hive["y0"] + hive["y1"]) / 2))
    art_node("Post", beehive, "hive_post", hive["x"] - 0.08, hive["x"] + 0.08, 0.0, hive["y0"], ORDER["back_props"])
    art_node("Hive", beehive, "hive", hive["x"] - 0.5, hive["x"] + 0.5, hive["y0"], hive["y1"], ORDER["back_props"])
    art_node("Clover", beehive, "clover", hive["x"] - 0.7, hive["x"] + 0.7, 0.0, 0.35, ORDER["props"])

    art_node("Scarecrow", back, "scarecrow", layout.SCARECROW - 1.2, layout.SCARECROW + 1.2, 0.0, 5.4,
             ORDER["scarecrow"])
    plant = layout.MOTHER_PLANT
    art_node("MotherPlant", back, "mother_plant", plant["x0"], plant["x1"], plant["y0"], plant["y1"],
             ORDER["back_props"])


# --- The playfield --------------------------------------------------------------------------
def build_solids(field):
    """Every solid, on the Ground layer, which is also the wall layer."""
    ground = Node("Ground", field)
    props = Node("Props", field)
    for name, x0, x1, y0, y1, kind in layout.SOLIDS:
        art = SOLID_ART[name]
        if name == "DitchFloor":
            node = Node(name, ground, ((x0 + x1) / 2, (y0 + y1) / 2), layer=6)
            node.box((x1 - x0, y1 - y0))
            node.sprite(art, (x1 - x0, y1 - y0), ORDER["ditch"], tint=DITCH_MUD)
        elif kind == "structure":
            node = solid_node(name, ground, x0, x1, y0, y1, art, ORDER["room"])
            if name in GRASSED:
                art_node("Grass", node, "grass_top", x0, x1, y1 - 0.13, y1 + 0.11, ORDER["tops"])
        else:
            # The crate the Pepper starts in draws in front of it, so it climbs out from inside
            order = ORDER["crate_front"] if name == "FallenCrate" else ORDER["props"]
            solid_node(name, props, x0, x1, y0, y1, art, order)

    # The ditch's banks behind the water, dark and wet
    floor = layout.solid("DitchFloor")
    art_node("DitchBank", ground, "plain", floor[1], floor[2], floor[4], 0.0, ORDER["ditch"], tint=DITCH_MUD)


# --- Hazards ---------------------------------------------------------------------------------
def apple_looks(root, h):
    """An apple hanging under its branch, wobbling, the drop, and the bruised apple after."""
    cx, top = (h["x0"] + h["x1"]) / 2, h["y1"]
    hang = art_node("Hang", root, "apple", cx - 0.18, cx + 0.18, top - 0.48, top, ORDER["hazards"])
    fall = art_node("Fall", root, "apple_fall", cx - 0.2, cx + 0.2, h["y0"], h["y0"] + 1.6, ORDER["hazards"])
    bruised = art_node("Bruised", root, "apple_bruised", cx - 0.21, cx + 0.21, h["y0"], h["y0"] + 0.3,
                       ORDER["hazards"])
    return {"hang": (hang, 0), "wobble": (hang, 0.03), "fall": (fall, 0), "bruised": (bruised, 0)}


def bee_looks(root, h):
    """Nothing while the bees are at home; crowding the hive's doorway is the tell; then the
    stream pours down to the clover, and they crowd the doorway again on the way back in."""
    cx = (h["x0"] + h["x1"]) / 2
    doorway = layout.HIVE["y0"]
    gather = art_node("Gather", root, "bees_gather", cx - 0.5, cx + 0.5, doorway - 0.05, doorway + 0.45,
                      ORDER["hazards"])
    swarm = art_node("Swarm", root, "bees_stream", cx - 0.4, cx + 0.4, h["y0"], h["y1"], ORDER["hazards"])
    return {"gather": (gather, 0.01), "swarm": (swarm, 0.015), "back": (gather, 0)}


HAZARD_LOOKS = {"Apple": apple_looks, "Bees": bee_looks}

# The sound each phase starts with: the tell, and the strike.
PHASE_SOUNDS = {
    ("Apple", "wobble"): "PlayAppleWobble", ("Apple", "fall"): "PlayAppleFall",
    ("Bees", "gather"): "PlayBeesGather", ("Bees", "swarm"): "PlayBeesSwarm",
}


def spec(name):
    return next(h for h in layout.HAZARDS if h["name"] == name)


def build_hazards(field):
    hazards = Node("Hazards", field)
    for h in layout.HAZARDS:
        if h["kind"] == "TimedHazard":
            scene.timed_hazard(h, hazards, HAZARD_LOOKS, PHASE_SOUNDS)

    # The ditch: the water, and the safe spots it puts the Pepper back on
    ditch = Node("Ditch", field)
    water = spec("Ditch")
    markers = hazard_markers(ditch, layout.HAZARD_MARKERS, layout.SOLIDS)
    pool = kill_zone("Water", ditch, water, markers, None, ORDER["water"], fell_in="PlayFallInWater")
    art_node("Surface", pool, "ditch_water", water["x0"], water["x1"], water["y0"], water["y1"], ORDER["water"])

    # The sprinkler on the valve box: it sputters, then throws a jet straight up to the tower
    jet = spec("Sprinkler")
    x0, x1, y0, y1 = jet["x0"], jet["x1"], jet["y0"], jet["y1"]
    cx = (x0 + x1) / 2
    vent = Node("Sprinkler", hazards, (cx, (y0 + y1) / 2))
    zone = vent.box((x1 - x0, y1 - y0), trigger=True)
    art_node("Head", vent, "sprinkler", x0, x1, y0, y0 + 0.4, ORDER["props"])
    sputter = art_node("Sputter", vent, "sputter", cx - 0.3, cx + 0.3, y0 + 0.3, y0 + 0.8, ORDER["hazards"],
                       active=False)
    stream = art_node("Jet", vent, "jet", cx - 0.5, cx + 0.5, y0 + 0.3, y0 + 3.5, ORDER["hazards"], active=False)
    launcher(vent, zone, 1, jet["launch"], idle=jet["idle"], warning=jet["warning"], burst=jet["burst"],
             warning_visual=sputter.go, burst_visual=stream.go,
             on_warning=[sound("PlaySprinklerSputter", vent.tr)], on_burst=[sound("PlaySprinklerJet", vent.tr)])


# --- The way out ------------------------------------------------------------------------------
def build_quest(field, seeds):
    """Home: the soft soil at the foot of the Pepper's own plant. With every seed found, the
    Pepper plants them and three sprouts come up; then it hops into the furrow and settles into
    the soil. The camera reveal from the shed roof first shows the way home. Returns the extra
    documents the build has to write."""
    quest = Node("Quest", field)
    sprite_ref, sprite_doc = scene.player_sprite()
    rise = layout.solid("Rise")[4]

    # The soft soil in front of the Pepper: it stands in it, and settles into it at the end
    patch = layout.HOME_PATCH
    art_node("SoftSoil", quest, "home_patch", patch["x0"], patch["x1"] + 0.6, rise - 0.1, rise + 0.18,
             ORDER["soil_front"])

    # The sprouts, behind the soil: each grows from its pivot, down in the soil
    sprouts = Node("Sprouts", quest, (67.95, rise), active=False)
    for i, x in enumerate((67.6, 67.95, 68.3), 1):
        art_node(f"Sprout_{i}", sprouts, "sprout", x - 0.24, x + 0.24, rise - 0.05, rise + 0.55, ORDER["sprouts"])

    ez = layout.EXIT_ZONE
    exit_node = Node("Exit", quest, ((ez["x0"] + ez["x1"]) / 2, (ez["y0"] + ez["y1"]) / 2))
    trigger = exit_node.box((ez["x1"] - ez["x0"], ez["y1"] - ez["y0"]), trigger=True)
    stand = Node("StandSpot", exit_node, (layout.EXIT_STAND_X, rise + FEET))
    hop_x, hop_y = layout.EXIT_HOP_TO
    hop = Node("HopTarget", exit_node, (hop_x, hop_y + FEET))
    # A small hop into the furrow, then down into the soil, small and fading, like a seed
    scene.level_exit(exit_node, trigger, sprite_ref, stand.tr, hop.tr, layout.NEXT_SCENE, seeds=seeds,
                     seeds_needed=len(layout.SEEDS), sprout=sprouts.tr,
                     hop_height=0.45, hop_time=0.45, out_time=0.9, out_rise=-0.25, out_scale=0.3,
                     on_started=[sound("PlayLevelComplete")], on_sprouted=[sound("PlaySprout", sprouts.tr)])

    scene.reveal_camera(quest, layout.REVEAL_ZONE, (63.0, 3.0), layout.REVEAL_CAMERA["ortho_size"],
                        layout.REVEAL_CAMERA["screen_x"])
    return [sprite_doc]


def build_entrance(field):
    """The way in: up out of the crate the farmer set down at the gate, the truck pulling away
    behind the pepper plants."""
    sprite_ref, _ = scene.player_sprite()
    ent, truck = layout.ENTRANCE, layout.TRUCK
    entrance = Node("Entrance", field, (ent["step"][0], ent["step"][1] + FEET))
    start = Node("From", entrance, (ent["start"][0], ent["start"][1] + FEET))
    step = Node("StepOut", entrance, (ent["step"][0], ent["step"][1] + FEET))
    land = Node("LandOn", entrance, (ent["land"][0], ent["land"][1] + FEET))
    lorry = art_node("Truck", entrance, "truck_far", truck["x0"], truck["x1"], truck["y0"], truck["y1"],
                     ORDER["truck"])
    scene.level_entrance(entrance, sprite_ref, start.tr, step.tr, land.tr, start_delay=0.9, come_time=0.5,
                         hop_height=0.45, hop_time=0.45,
                         props=[(lorry.tr, (truck["travel"], 0.0), 0.0, truck["time"], True, True)])


def build_field():
    """The Field hierarchy, plus the nodes and instances that hang under Enemies."""
    field = Node("Field")
    build_backdrop(field)
    build_solids(field)
    build_hazards(field)

    quest = Node("Seeds", field)
    seeds = scene.counter("SeedCounter", quest, len(layout.SEEDS))
    scene.pickups(Node("Pickups", field), layout.GEMS, layout.CHERRIES, layout.SEEDS, seeds)
    scene.checkpoints(Node("Checkpoints", field), layout.CHECKPOINTS)
    extras = build_quest(field, seeds)
    build_entrance(field)

    # Fireflies coming out over the field, around the camera wherever it is
    scene.drifters(field, "Fireflies", "Firefly", layout.SPAWN, "firefly", 9, (9.0, 4.5),
                   ("#F6F2A0", "#DDF08A", "#FFE08A"), ORDER["props"], (0.5, 0.9),
                   (-0.15, 0.15), (-0.06, 0.12), alpha_range=(0.35, 1.0), sway=(0.35, 0.7), twinkle=1.2,
                   follow=scene.MAIN_CAMERA_TRANSFORM)

    under_enemies = scene.enemies(layout.ENEMIES)
    return field, under_enemies, extras, seeds


# --- The rig ----------------------------------------------------------------------------------
SUNSET = "#F0DAD6"              # the global light: warm, a little dimmer than daylight - the sun is going
ASPECT = 16 / 9                 # the Game view the camera numbers are worked out for


def start_view(docs):
    """Where the follow camera first looks: the Pepper on the crate, held inside the bounds."""
    lens = next(d for d in docs if "OrthographicSize" in d and "m_GameObject: {fileID: 409772377}" in d)
    half_h = float(re.search(r"OrthographicSize: ([\d.]+)", lens).group(1))
    half_w = half_h * ASPECT
    cb = layout.CAMERA_BOUNDS
    x, y = layout.SPAWN[0], layout.SPAWN[1] + STAND
    return (min(max(x, cb["x0"] + half_w), cb["x1"] - half_w), min(max(y, cb["y0"] + half_h), cb["y1"] - half_h))


def patch(docs, under_enemies, seeds):
    edit = scene.patch_rig(docs, layout.SPAWN, layout.CAMERA_BOUNDS, under_enemies, seeds)
    scene.start_cameras(edit, start_view(docs))
    scene.tint_global_light(docs, SUNSET)
    return docs


if __name__ == "__main__":
    if scene.seed(SCENE, KITCHEN_ONLY):
        print("made", os.path.relpath(SCENE, scene.REPO), "from the kitchen's scene")
    sys.exit(scene.main(SCENE, build_field, patch))
