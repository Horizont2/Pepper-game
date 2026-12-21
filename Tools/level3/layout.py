"""
Level 3 - The Field. The layout as data: the single source the map, the traversal checks and
the scene are built from. Change a number here, re-run check.py and render_map.py, and the
design document's map and the reachability table follow; re-run build_scene.py and the Lvl3
scene follows.

Units are Unity world units, at the kitchen's scale. The field's soil is y = 0. x runs from the
gate where the farmer's truck left the crate to the Pepper's own plant on the rise at the end.
"""

# --- Solids -------------------------------------------------------------------------------
# (name, x0, x1, bottom, top, kind). Every solid is on the Ground layer, which is also the
# wall layer. kind is for the map's colour and for the art list:
#   structure - the ground, the hedge, the shed
#   prop      - things standing about: the crate, the wall, the stump, hay, the valve box
#   hang      - things up off the ground: branches, the water tower's deck
GROUND = -1.8
SOLIDS = [
    # S0 - the field gate: out of the crate, over the wall
    ("Hedge", -5.0, -4.0, GROUND, 6.0, "structure"),
    ("Ground_A", -4.0, 28.8, GROUND, 0.0, "structure"),
    ("FallenCrate", -3.2, -1.8, 0.0, 0.9, "prop"),
    ("StoneWall", 6.6, 8.6, 0.0, 0.85, "prop"),

    # S1 - the orchard: under the apples, or up through the tree
    ("Stump", 10.6, 11.6, 0.0, 0.6, "prop"),
    ("Branch_Low", 12.0, 15.4, 1.6, 1.8, "hang"),
    ("Branch_High", 16.6, 19.6, 2.6, 2.8, "hang"),
    ("Branch_Top", 14.4, 15.8, 3.4, 3.6, "hang"),

    # S2 - irrigation: the ditch and its stepping stone, the sprinkler, the water tower
    ("DitchFloor", 28.8, 32.4, GROUND, -1.4, "structure"),
    ("SteppingStone", 30.2, 31.0, -1.4, -0.1, "prop"),
    ("Ground_B", 32.4, 62.0, GROUND, 0.0, "structure"),
    ("ValveBox", 33.6, 35.2, 0.0, 0.9, "prop"),
    ("TowerDeck", 35.7, 38.1, 3.2, 3.5, "hang"),

    # S3 - hay: up the bales, across to the shed
    ("HayBale_1", 47.4, 48.8, 0.0, 0.85, "prop"),
    ("HayBale_2", 48.8, 50.2, 0.0, 1.7, "prop"),
    ("HayBale_3", 50.2, 51.6, 0.0, 2.55, "prop"),
    ("HayStack", 51.6, 53.0, 0.0, 3.65, "prop"),
    ("Shed", 54.6, 59.0, 0.0, 3.6, "structure"),

    # S4 - home: the rise with the Pepper's own plant
    ("Rise", 62.0, 72.0, GROUND, 0.6, "structure"),
]

# --- Hazards ------------------------------------------------------------------------------
# A timed hazard loops through its phases: (name, seconds, harmful). The phase before a
# harmful one is its tell.
#
# Apples hang under the branches. One wobbles on its stalk, then drops.
APPLE_PHASES = [("hang", 1.2, False), ("wobble", 0.5, False), ("fall", 0.3, True), ("bruised", 0.6, False)]
# The bees come down from their hive to the clover in a stream, and go back up.
BEE_PHASES = [("home", 2.0, False), ("gather", 0.6, False), ("swarm", 1.0, True), ("back", 0.4, False)]


def cycle_text(phases):
    return " / ".join(f"{name} {seconds:g}" for name, seconds, _ in phases)


def harmful_text(phases):
    return " + ".join(name for name, _, harmful in phases if harmful)


def cycle_length(phases):
    return sum(seconds for _, seconds, _ in phases)


HAZARDS = [
    dict(name="Apple_A", kind="TimedHazard", x0=13.0, x1=13.4, y0=0.0, y1=1.6, damage=15,
         phases=APPLE_PHASES, cycle=cycle_text(APPLE_PHASES), harmful=harmful_text(APPLE_PHASES),
         note="Hangs under the low branch. Walk under once it has dropped, or go over the branch."),
    dict(name="Apple_B", kind="TimedHazard", x0=18.0, x1=18.4, y0=0.0, y1=2.6, damage=15,
         phases=APPLE_PHASES, offset=cycle_length(APPLE_PHASES) / 2,
         cycle="as Apple_A, half a cycle later", harmful=harmful_text(APPLE_PHASES),
         note="Under the high branch, out of step with the first."),
    dict(name="Ditch", kind="KillZone", x0=28.8, x1=32.4, y0=-1.4, y1=-0.5, damage=20,
         note="The irrigation ditch. -20 HP and back to a marker."),
    dict(name="Sprinkler", kind="Launcher", x0=34.0, x1=34.8, y0=0.9, y1=1.3, launch=13.5,
         idle=1.8, warning=0.6, burst=0.4, cycle="idle 1.8 / sputter 0.6 / jet 0.4",
         note="The jet throws the Pepper up to the water tower's deck: Seed 1. Optional."),
    dict(name="Bees", kind="TimedHazard", x0=44.6, x1=45.1, y0=0.0, y1=2.2, damage=15,
         phases=BEE_PHASES, cycle=cycle_text(BEE_PHASES), harmful=harmful_text(BEE_PHASES),
         note="Narrow: a dash goes through the stream. The bees gathering at the hive is the tell."),
]

# Safe spots the ditch puts the Pepper back on: before it, and after it.
HAZARD_MARKERS = [(28.0, 0.0), (33.0, 0.0)]

# --- Enemies ------------------------------------------------------------------------------
# (name, prefab, patrol x0, patrol x1, y). The animals are drawn by Tools/animals; each keeps
# the fight of the placeholder it replaced (Bettle, Opossum, Bear), which the field was tuned
# around.
ENEMIES = [
    ("Beetle", "Beetle", 21.8, 25.6, 0.0),
    ("FieldMouse", "FieldMouse", 38.6, 41.6, 0.0),
    ("Crow", "Crow", 63.0, 66.8, 0.6),
]

# --- Checkpoints and spawn ----------------------------------------------------------------
SPAWN = (-2.5, 0.9)             # on the crate the farmer set down at the gate
# The way in, where the street's way out left off: the Pepper starts down in the crate, behind
# its front, peeks over the rim and hops up onto it. Each point is where its feet are.
ENTRANCE = dict(start=(-2.5, 0.0), step=(-2.5, 0.6), land=(-2.3, 0.9))
# Meanwhile the farmer's truck drives back to town along the farm road behind the pepper
# plants, small with the distance, its wheels hidden by them, and out of sight behind the hedge.
# wheels is how far the wheels' tops are above the picture's bottom.
TRUCK = dict(x0=-1.0, x1=1.6, y0=0.4, y1=1.9, wheels=0.42, travel=-6.8, time=3.6)
CHECKPOINTS = [("CP1", 26.6, 0.0), ("CP2", 43.0, 0.0), ("CP3", 56.2, 3.6)]

# --- Pickups ------------------------------------------------------------------------------
GEMS = [
    (-0.2, 0.35), (3.0, 0.35), (7.6, 1.2),                           # S0
    (11.1, 1.0), (13.7, 2.15), (18.1, 3.15), (21.4, 0.35),           # S1
    (30.6, 0.3), (36.4, 3.85), (40.1, 0.35),                         # S2
    (46.0, 0.35), (48.1, 1.2), (50.9, 2.9), (55.8, 3.95),            # S3
    (60.5, 0.35), (64.0, 0.95), (66.4, 0.95),                        # S4
]
CHERRIES = [(37.6, 3.85), (60.9, 0.35)]
# Seeds of the Pepper's own plant, blown about the field. Each is one step off the route.
SEEDS = [("Seed_1", 37.0, 3.9),      # on the water tower: ride the sprinkler
         ("Seed_2", 53.8, 0.35),     # dropped between the hay and the shed: wall-jump out
         ("Seed_3", 15.0, 3.95)]     # at the top of the apple tree: up through the branches

# --- Story objects ------------------------------------------------------------------------
TREE = dict(trunk_x0=15.5, trunk_x1=16.4, crown_x0=10.8, crown_x1=21.2, crown_y0=2.3, crown_y1=6.4)
HIVE = dict(x=44.85, y0=2.2, y1=3.3)       # the hive on its post, over the bees' stream
SCARECROW = 60.6
MOTHER_PLANT = dict(x0=69.4, x1=71.8, y0=0.6, y1=4.2)  # the plant the Pepper grew on
HOME_PATCH = dict(x0=67.2, x1=69.6)        # the soft, tilled soil in front of it
EXIT_ZONE = dict(x0=67.4, x1=69.0, y0=0.6, y1=1.4)
EXIT_STAND_X = 68.6         # the Pepper plants the seeds here, the sprouts coming up behind it
EXIT_HOP_TO = (69.6, 0.6)   # into the furrow at the plant's foot, and down into the soil
NEXT_SCENE = ""             # the last scene of the demo
# On the shed roof, the camera eases right and shows the rise: the crow, the plant, home.
REVEAL_ZONE = dict(x0=57.4, x1=59.0, y0=3.6, y1=4.4)
REVEAL_CAMERA = dict(ortho_size=4.0, screen_x=-0.4, aspect=16 / 9)
CAMERA_BOUNDS = dict(x0=-5.0, x1=72.0, y0=GROUND, y1=7.0)

FOLLOW_CAMERA = dict(ortho_size=2.0, aspect=16 / 9)    # the Main Camera's usual view

# --- Far layers ---------------------------------------------------------------------------
# The sky, the hills, the sun and the moon are parallax layers (ParallaxLayer, anchored). Each
# is laid out as it looks with the camera at its anchor, and slides by factor of the camera's
# travel from there: 1 travels with the camera, infinitely far away, 0 stands still. vertical
# is the same for the camera's height, kept small so the hills stay down behind the pepper
# plants. check.py proves that no edge of the sky or the hills ever comes into view.
#
# The sky and the hills are anchored in the middle of the field and laid out along all of it
# (whole tiles), so the scene in the editor shows them everywhere. The sun and the moon are
# each anchored where they matter and laid out there, so the editor shows them where the
# player sees them: the sun behind the Pepper's own plant, seen from the way home, and the
# moon over the hills by the gate, seen from the crate.
FAR_ANCHOR = (35.0, 1.0)
SKY = dict(x0=-6.5, x1=73.5, y0=-2.6, y1=7.0, factor=0.95, vertical=0.2)
HILLS = dict(x0=-6.5, x1=73.5, y0=-0.15, y1=2.25, factor=0.7, vertical=0.2)
FARMHOUSE = dict(x0=28.7, x1=32.3, y0=0.3, y1=2.9)     # on the hills
PEPPER_ROWS_TOP = 0.85      # the pepper plants in front of the hills hide anything lower
FAR_RIDGE = HILLS["y0"] + 1.95 + 0.3    # the far hills' crest, as high as it goes, as laid out

# The last minutes of the sunset, later than the street: the sun sits on the far hills, half
# under them, and goes down behind the Pepper's own plant, seen from the way home - home is
# where the light is. It is nearer than the stars and slides more: it comes in from the right
# in the hay and settles behind the plant as the Pepper gets home.
END_VIEW = (CAMERA_BOUNDS["x1"] - FOLLOW_CAMERA["ortho_size"] * FOLLOW_CAMERA["aspect"], FAR_ANCHOR[1])
SUN = dict(seen=(70.6, 1.75), anchor=END_VIEW, radius=0.85, glow=2.8, factor=0.8, vertical=0.2)
# The moon is up behind the Pepper as it climbs out of the crate, over the hills by the gate,
# and slips out of view to the left in the orchard. START_VIEW is the camera on the Pepper on
# the crate, held inside the bounds.
START_VIEW = (CAMERA_BOUNDS["x0"] + FOLLOW_CAMERA["ortho_size"] * FOLLOW_CAMERA["aspect"], SPAWN[1] + 0.25)
MOON = dict(seen=(START_VIEW[0] - 2.2, 2.5), anchor=START_VIEW, radius=0.3, glow=0.7, factor=0.9, vertical=0.2)

# --- Sections -----------------------------------------------------------------------------
SECTIONS = [
    ("S0", -5.0, 10.0, "Field gate", "Out of the crate, over the wall: the field at sunset."),
    ("S1", 10.0, 27.0, "Orchard", "Under the falling apples, or up through the tree."),
    ("S2", 27.0, 43.0, "Irrigation", "The ditch's stepping stone, the sprinkler up to the tower."),
    ("S3", 43.0, 59.5, "Hay", "The bees, up the bales, across the gap to the shed."),
    ("S4", 59.5, 72.0, "Home", "The crow, then home: plant the seeds, settle into the soil."),
]


def solid(name):
    for s in SOLIDS:
        if s[0] == name:
            return s
    raise KeyError(name)
