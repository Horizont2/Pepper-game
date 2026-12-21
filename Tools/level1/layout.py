"""
Level 1 - The Kitchen. The layout as data: the single source the map, the traversal
checks and, later, the scene are built from. Change a number here, re-run check.py and
render_map.py, and the design document's map and the reachability table follow;
re-run build_scene.py and the Lvl1 scene follows.

Units are Unity world units. The counter top is y = 0; one unit is roughly 12 cm of
kitchen. x runs left to right through the level, which reads as one long wall of
counters seen from the side.
"""

# --- Solids -------------------------------------------------------------------------
# (name, x0, x1, bottom, top, kind). Every solid is on the Ground layer, which is also
# the wall layer, so every face of every box below is something to stand on or slide on.
# kind is for the map's colour and for the art list:
#   structure - counters, walls, the stove: the room itself
#   prop      - jars, pots, plates: things standing on the counter
#   hang      - things hanging from above: a shelf, a towel, a hook
#   bouncy    - throws the Pepper up on landing (the sponge)
SOLIDS = [
    # S0 - the cutting board
    ("Fridge_Side", -4.0, -3.0, -1.9, 6.5, "structure"),
    ("Counter_A", -3.0, 20.0, -1.9, 0.0, "structure"),
    ("CuttingBoard", 0.5, 6.5, 0.0, 0.3, "prop"),

    # S1 - the spice jars
    ("Jar_Paprika", 9.5, 10.5, 0.0, 0.85, "prop"),
    ("Jar_Turmeric", 11.3, 12.3, 0.0, 1.95, "prop"),
    ("SaltShaker", 12.8, 13.2, 0.0, 0.60, "prop"),
    ("Jar_Herbs", 13.6, 14.6, 0.0, 1.05, "prop"),
    ("SugarBowl", 15.8, 17.2, 0.0, 0.70, "prop"),

    # S2 - the stove
    ("Stove", 20.0, 36.0, -1.9, 0.0, "structure"),
    ("Pot", 24.2, 25.8, 0.0, 0.90, "prop"),
    ("SteamPot", 29.2, 30.8, 0.0, 0.90, "prop"),
    ("SpiceRack", 31.3, 33.7, 3.2, 3.50, "hang"),

    # S3 - the sink
    ("Counter_B", 36.0, 38.5, -1.9, 0.0, "structure"),
    ("SinkFloor", 38.5, 46.5, -1.9, -1.6, "structure"),
    ("Sponge", 38.8, 40.4, -0.85, -0.55, "bouncy"),
    ("Bowl", 40.9, 42.8, -1.6, 0.90, "prop"),
    ("PlateStack", 43.4, 44.8, -1.6, 0.50, "prop"),
    ("SoapDish", 45.2, 46.5, -0.75, -0.60, "hang"),

    # S4 - the bottles and the wall shelf
    ("Counter_C", 46.5, 72.0, -1.9, 0.0, "structure"),
    ("TeaTowel", 51.6, 52.0, 0.55, 3.60, "hang"),
    ("OilBottle", 54.0, 55.0, 0.0, 3.20, "prop"),
    ("WallShelf", 55.0, 59.5, 2.8, 3.20, "hang"),
    ("WallClock", 56.0, 57.0, 3.9, 4.30, "hang"),

    # S5 - the window
    ("Sill", 66.0, 72.0, 0.0, 1.10, "structure"),
    ("Latch", 67.3, 67.9, 1.10, 1.95, "prop"),
    ("Wall_Right", 72.0, 73.0, -1.9, 6.5, "structure"),
]

# --- Hazards ------------------------------------------------------------------------
# Every damaging one is parryable: a parry absorbs any damage, a hazard's included.
# A timed hazard loops through its phases: (name, seconds, harmful). The phase before a
# harmful one is its tell.
KNIFE_PHASES = [("raised", 1.2, False), ("wobble", 0.4, False), ("chop", 0.1, True),
                ("stuck", 0.5, True), ("lift", 0.4, False)]
BURNER_PHASES = [("off", 1.6, False), ("sputter", 0.5, False), ("flame", 1.2, True)]
DRIP_PHASES = [("swell", 1.0, False), ("fall", 0.3, True), ("splash", 0.4, False)]


def cycle_text(phases):
    return " / ".join(f"{name} {seconds:g}" for name, seconds, _ in phases)


def harmful_text(phases):
    return " + ".join(name for name, _, harmful in phases if harmful)


def cycle_length(phases):
    return sum(seconds for _, seconds, _ in phases)


# The flames are 0.5 wide so the 0.9 dash, with its short i-frame tail, clears one with
# room to spare: check.py works out the timing window.
HAZARDS = [
    dict(name="Knife", kind="TimedHazard", x0=4.05, x1=4.35, y0=0.3, y1=1.5, damage=25,
         phases=KNIFE_PHASES, cycle=cycle_text(KNIFE_PHASES), harmful=harmful_text(KNIFE_PHASES),
         note="Teaches waiting. The wobble and a glint on the blade are the tell."),
    dict(name="Burner_1", kind="TimedHazard", x0=21.75, x1=22.25, y0=0.0, y1=1.4, damage=20,
         phases=BURNER_PHASES, cycle=cycle_text(BURNER_PHASES), harmful=harmful_text(BURNER_PHASES),
         note="Too tall to jump. Walk through while off, or dash through (the dash has i-frames)."),
    dict(name="Burner_2", kind="TimedHazard", x0=27.25, x1=27.75, y0=0.0, y1=1.4, damage=20,
         phases=BURNER_PHASES, offset=cycle_length(BURNER_PHASES) / 2,
         cycle="as Burner_1, half a cycle later", harmful=harmful_text(BURNER_PHASES),
         note="Offset so the two are never both off: the cold Pot between them is the rest stop."),
    dict(name="Burner_3", kind="TimedHazard", x0=32.75, x1=33.25, y0=0.0, y1=1.4, damage=20,
         phases=BURNER_PHASES, cycle="as Burner_1", harmful=harmful_text(BURNER_PHASES),
         note="Under the spice rack: dropping off the rack's right end clears it."),
    dict(name="SteamPot", kind="Launcher", x0=29.6, x1=30.4, y0=0.9, y1=1.3, launch=13.5,
         cycle="idle 1.8 / lid rattle 0.6 / burst 0.4", idle=1.8, warning=0.6, burst=0.4,
         note="Standing on the lid during the burst throws the Pepper up to the spice rack. Optional route."),
    dict(name="Drip", kind="TimedHazard", x0=41.95, x1=42.25, y0=0.9, y1=3.0, damage=10,
         phases=DRIP_PHASES, cycle=cycle_text(DRIP_PHASES), harmful=harmful_text(DRIP_PHASES),
         note="Falls onto the bowl. The swelling drop at the tap is the tell."),
    dict(name="SinkWater", kind="KillZone", x0=38.5, x1=46.5, y0=-1.6, y1=-0.85, damage=20,
         note="Not a death: -20 HP and back to the last hazard marker."),
    dict(name="Sponge", kind="Launcher", x0=38.8, x1=40.4, y0=-0.55, y1=-0.45, launch=12.0,
         cycle="on landing", note="Bounces on every landing. The only way up to the bowl."),
]

# Safe spots the water puts the Pepper back on - one per stretch of the sink.
HAZARD_MARKERS = [(37.9, 0.0), (41.85, 0.9), (44.1, 0.5)]

# --- Enemies ------------------------------------------------------------------------
# (name, placeholder prefab, patrol x0, patrol x1, y). The prefabs stand in until the
# kitchen pests are drawn; their numbers are what the fights are tuned around.
ENEMIES = [
    ("Cockroach", "Bettle", 17.5, 19.8, 0.0),
    ("Mouse", "Opossum", 33.8, 35.8, 0.0),
    ("Rat", "Bear", 60.5, 65.5, 0.0),
]

# --- Checkpoints and spawn ----------------------------------------------------------
SPAWN = (1.2, 0.3)
# The way in: the Pepper was brought home from the market in a paper grocery bag, left lying on
# its side on the counter by the fridge, its mouth toward the cutting board. The Pepper slides
# out of the mouth and tumbles up onto the board, by the knife, where the level starts. Each
# point is where its feet are; the hop lands on the spawn, so a death before the first
# checkpoint puts it back where it landed.
GROCERY_BAG = dict(x0=-2.55, x1=-0.65, y0=0.0, y1=1.0, mouth=0.3)  # mouth: the open end's width
LEMON = (0.28, 0.0)         # rolled out of the bag ahead of the Pepper, by the board
ENTRANCE = dict(start=(-1.7, 0.0), step=(-0.25, 0.0), land=SPAWN, hop_height=0.7, hop_time=0.6, turns=1.0)
CHECKPOINTS = [("CP1", 37.2, 0.0), ("CP2", 47.6, 0.0), ("CP3", 57.6, 3.2)]

# --- Pickups ------------------------------------------------------------------------
GEMS = [
    (2.5, 0.6), (5.8, 0.6),                                     # S0
    (10.0, 1.15), (11.8, 2.25), (12.55, 0.25), (14.1, 1.35), (16.5, 1.0),   # S1
    (25.0, 1.2), (30.0, 2.3), (34.6, 0.35),                     # S2
    (39.6, 1.2), (44.1, 0.8),                                   # S3
    (53.0, 1.2), (53.0, 2.4), (58.4, 3.55),                     # S4
    (63.0, 0.35),                                               # S5
]
CHERRIES = [(19.6, 0.35), (47.9, 0.35), (59.1, 3.55)]
SEEDS = [("Seed_1", 32.5, 3.85), ("Seed_2", 46.05, -0.25), ("Seed_3", 56.5, 4.65)]

# --- Story objects ------------------------------------------------------------------
WINDOW = dict(x0=66.5, x1=71.5, y0=1.3, y1=5.2)       # in the back wall, above the sill
EXIT_ZONE = dict(x0=69.5, x1=71.5, y0=1.1, y1=2.0)     # live once the window is open
FLOWERPOT = (70.9, 1.1)                                # where the seeds sprout
EXIT_STAND_X = 70.25        # where the Pepper stops to plant the seeds, beside the pot
EXIT_HOP_TO = (69.3, 1.3)   # the hop lands on the window's bottom rail, in the open window
# The scene out of the window: the street, then the field the Pepper is going home to. It has
# to be in the Build Settings, as all three levels are.
NEXT_SCENE = "Lvl2"
# Standing here, past CP3 on the wall shelf, the camera eases right and shows the window.
# The follow camera is orthographic size 2, a view of about 7.1 x 4. The reveal pulls back
# and puts the Pepper near the left edge (screen x -0.5 is the edge, 0 the middle).
REVEAL_ZONE = dict(x0=58.0, x1=59.5, y0=3.2, y1=4.0)
REVEAL_CAMERA = dict(ortho_size=3.6, screen_x=-0.38, aspect=16 / 9)
CAMERA_BOUNDS = dict(x0=-4.0, x1=73.0, y0=-1.9, y1=6.5)

# --- Sections -----------------------------------------------------------------------
SECTIONS = [
    ("S0", -4.0, 9.0, "Cutting board", "Wake up, walk, jump. The knife teaches timing."),
    ("S1", 9.0, 20.0, "Spice jars", "Stepping up, the first ledge grab, the first enemy."),
    ("S2", 20.0, 36.0, "Stove", "Burner timing, the dash through fire, steam to the first seed."),
    ("S3", 36.0, 46.5, "Sink", "Sponge bounce over water, the drip, the second seed."),
    ("S4", 46.5, 59.5, "Bottles & shelf", "Under the towel, the wall-jump shaft, the third seed."),
    ("S5", 59.5, 73.0, "Window", "The rat, the sill, the latch - and out."),
]


def solid(name):
    for s in SOLIDS:
        if s[0] == name:
            return s
    raise KeyError(name)
