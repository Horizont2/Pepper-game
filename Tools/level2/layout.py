"""
Level 2 - The Street. The layout as data: the single source the map, the traversal checks
and the scene are built from. Change a number here, re-run check.py and render_map.py, and
the design document's map and the reachability table follow; re-run build_scene.py and the
Lvl2 scene follows.

Units are Unity world units, at the kitchen's scale: the Pepper is the same size, so the
street is enormous. The pavement is y = 0 and the road 1.1 below it. x runs left to right
along the house fronts, from the kitchen window to the farmer's truck.
"""

# --- Solids -------------------------------------------------------------------------------
# (name, x0, x1, bottom, top, kind). Every solid is on the Ground layer, which is also the
# wall layer. kind is for the map's colour and for the art list:
#   structure - the house, the pavement, the road, the stall, the truck
#   prop      - things standing about: boxes, crates, a scale's pan
#   hang      - things fixed to a wall or resting on legs: a ledge, a roof
#   bouncy    - throws the Pepper up on landing (the scale)
ROAD = -1.1
SOLIDS = [
    # S0 - the window ledge: out of the kitchen window, down the house front
    ("House_Wall", -5.0, -4.0, ROAD, 9.0, "structure"),
    ("WindowLedge", -4.0, 1.6, 4.0, 4.35, "hang"),
    ("FlowerBox", 2.8, 5.6, 2.9, 3.45, "hang"),
    ("MeterBox", 6.6, 8.0, 1.4, 2.1, "hang"),
    ("Pavement_A", -4.0, 28.0, ROAD, 0.0, "structure"),

    # S2 - the side street: the gutter, the open drain, the road, the far curb
    ("Gutter", 28.0, 30.6, -2.4, ROAD, "structure"),
    ("DrainFloor", 30.6, 32.0, -3.4, -3.0, "structure"),
    ("Road", 32.0, 44.0, -2.4, ROAD, "structure"),
    ("Pavement_B", 44.0, 79.0, ROAD, 0.0, "structure"),

    # S3 - the market stall
    ("Crate_Low", 48.6, 50.0, 0.0, 0.85, "prop"),
    ("Crate_High", 50.0, 51.4, 0.0, 1.7, "prop"),
    ("Stall", 52.2, 58.4, 0.0, 2.55, "structure"),
    ("PepperCrate", 53.8, 55.2, 2.55, 3.2, "prop"),
    ("Scale", 56.4, 57.2, 2.55, 2.85, "bouncy"),
    ("StallRoof", 51.6, 56.2, 5.0, 5.2, "hang"),

    # S4 - the farmer's truck
    ("CrateStack", 64.6, 65.8, 0.0, 4.2, "prop"),
    ("Truck", 67.6, 75.0, ROAD, 3.6, "structure"),
    ("Crate_Bed", 72.8, 74.2, 3.6, 4.5, "prop"),
    ("Cab", 75.0, 79.0, ROAD, 6.2, "structure"),
]

# --- Hazards ------------------------------------------------------------------------------
# A timed hazard loops through its phases: (name, seconds, harmful). The phase before a
# harmful one is its tell.
#
# Somebody waits at the bus stop, shifting from foot to foot. A shoe's shadow grows on the
# pavement before it comes down.
STOMP_PHASES = [("up", 1.4, False), ("shadow", 0.6, False), ("stomp", 0.12, True), ("down", 0.6, True),
                ("lift", 0.3, False)]
# The side street runs away from the camera, so a bike or a car crosses the Pepper's path at
# one place: the front wheel, then the back one. A bell, or headlights, first.
BIKE_PHASES = [("clear", 2.6, False), ("bell", 0.8, False), ("front", 0.15, True), ("between", 0.25, False),
               ("back", 0.15, True), ("spray", 0.3, False)]
CAR_PHASES = [("clear", 3.0, False), ("lights", 0.9, False), ("front", 0.2, True), ("between", 0.35, False),
              ("back", 0.2, True), ("gone", 0.4, False)]


def cycle_text(phases):
    return " / ".join(f"{name} {seconds:g}" for name, seconds, _ in phases)


def harmful_text(phases):
    return " + ".join(name for name, _, harmful in phases if harmful)


def cycle_length(phases):
    return sum(seconds for _, seconds, _ in phases)


HAZARDS = [
    dict(name="Shoe_Left", kind="TimedHazard", x0=12.0, x1=14.2, y0=0.0, y1=1.0, damage=20,
         phases=STOMP_PHASES, cycle=cycle_text(STOMP_PHASES), harmful=harmful_text(STOMP_PHASES),
         note="Too long to jump. Cross while it is up; the shadow growing is the tell."),
    dict(name="Shoe_Right", kind="TimedHazard", x0=16.6, x1=18.8, y0=0.0, y1=1.0, damage=20,
         phases=STOMP_PHASES, offset=cycle_length(STOMP_PHASES) / 2,
         cycle="as Shoe_Left, half a cycle later", harmful=harmful_text(STOMP_PHASES),
         note="The other foot. The pavement between the two is the rest stop."),
    dict(name="Drain", kind="KillZone", x0=30.6, x1=32.0, y0=-3.0, y1=-1.7, damage=20,
         note="The open drain, its grate propped against the curb. -20 HP and back to a marker."),
    dict(name="BikeLane", kind="TimedHazard", x0=34.6, x1=35.1, y0=ROAD, y1=4.6, damage=25,
         phases=BIKE_PHASES, cycle=cycle_text(BIKE_PHASES), harmful=harmful_text(BIKE_PHASES),
         note="Narrow: a dash goes through. Two strikes, front wheel and back."),
    dict(name="CarLane", kind="TimedHazard", x0=38.0, x1=39.8, y0=ROAD, y1=4.6, damage=35,
         phases=CAR_PHASES, offset=1.2, cycle=cycle_text(CAR_PHASES), harmful=harmful_text(CAR_PHASES),
         note="Too wide to dash. Wait on the island for the headlights to pass."),
    dict(name="Scale", kind="Launcher", x0=56.4, x1=57.2, y0=2.85, y1=2.95, launch=13.5,
         cycle="on landing", note="The weighing pan springs on every landing. Up to the stall roof: optional."),
]

# Safe spots the drain puts the Pepper back on: before it, and after it.
HAZARD_MARKERS = [(29.0, ROAD), (33.0, ROAD)]

# --- Enemies ------------------------------------------------------------------------------
# (name, prefab, patrol x0, patrol x1, y). The animals are drawn by Tools/animals; each keeps
# the fight of the placeholder it replaced (Pig, Bear), which the street was tuned around.
ENEMIES = [
    ("Pigeon", "Pigeon", 21.6, 26.2, 0.0),
    ("Cat", "Cat", 59.4, 63.8, 0.0),
]

# --- Checkpoints and spawn ----------------------------------------------------------------
SPAWN = (-2.4, 4.35)            # on the kitchen's outside sill, where the kitchen's exit left off
# The way in, where the kitchen's way out left off: the Pepper appears on the counter inside
# the window, small and faded as if far back in the room, comes forward onto the window's stone
# sill, and hops down onto the ledge outside. Each point is where its feet are.
ENTRANCE = dict(start=(-1.2, 5.05), step=(-1.2, 4.47), land=(0.6, 4.35), from_scale=0.4)
CHECKPOINTS = [("CP1", 19.9, 0.0), ("CP2", 45.4, 0.0), ("CP3", 53.0, 2.55)]

# --- Pickups ------------------------------------------------------------------------------
GEMS = [
    (4.2, 3.75), (7.3, 2.4),                                        # S0
    (15.4, 0.35), (15.4, 1.0), (23.5, 0.35),                         # S1
    (29.3, -0.75), (31.3, -0.35), (36.4, -0.75), (41.5, -0.75),      # S2
    (49.3, 1.15), (50.7, 2.0), (54.5, 3.5),                          # S3
    (52.4, 5.5), (53.9, 5.5), (55.4, 5.5),                           # S3, on the roof
    (61.6, 0.35), (71.0, 3.95),                                      # S4
]
CHERRIES = [(44.8, 0.35), (51.9, 5.5)]
SEEDS = []                      # the street has no quest items: the way home is the goal

# --- Story objects ------------------------------------------------------------------------
KITCHEN_WINDOW = dict(x0=-3.4, x1=1.0, y0=4.35, y1=8.0)    # the kitchen's window, from outside
BUS_STOP = dict(x=10.6, bench_x0=19.6, bench_x1=26.4)       # the sign's pole and the bench behind
EXIT_ZONE = dict(x0=70.0, x1=72.4, y0=3.6, y1=4.4)          # beside the open crate on the truck
EXIT_CRATE = (73.5, 3.6)    # the crate the Pepper hops into: Crate_Bed, its top open
EXIT_HOP_TO = (73.5, 4.15)  # into the crate, just under its rim
NEXT_SCENE = "Lvl3"         # the field, where the truck stops
# Standing on the stall, the camera eases right and shows the truck with the cat in front.
REVEAL_ZONE = dict(x0=56.0, x1=58.4, y0=2.55, y1=3.4)
REVEAL_CAMERA = dict(ortho_size=4.0, screen_x=-0.4, aspect=16 / 9)
CAMERA_BOUNDS = dict(x0=-5.0, x1=79.0, y0=-2.4, y1=9.0)

# --- Backdrop -----------------------------------------------------------------------------
# The house fronts stand as high as the camera ever looks, so the sky shows in two places
# only: down the side street, and over the low wall behind the truck, where the town ends.
SIDE_STREET = dict(x0=28.0, x1=44.0, y0=-3.0)   # the view down it, its far end at the road's eye level
SIDE_STREET_SKY = 1.0           # the lowest the sky shows down the side street, over the far houses
TOWN_END = 58.6                 # the last shop's corner; a garden wall and the far town after it
WALL_TOP = 1.12                 # the garden wall's coping: the far town stands behind it

FOLLOW_CAMERA = dict(ortho_size=2.0, aspect=16 / 9)    # the Main Camera's usual view

# --- Far layers ---------------------------------------------------------------------------
# The sky, the moon and the far town are parallax layers (ParallaxLayer, anchored). Each is
# laid out as it looks with the camera at its anchor, and slides by factor of the camera's
# travel from there: 1 travels with the camera, infinitely far away, 0 stands still. The sky
# runs along the whole street in whole tiles, so the scene in the editor shows it down the side
# street too. The town is half as far: it never reaches back to the side street, so that view
# stays the field's.
FAR_ANCHOR = (66.0, 2.0)
SKY = dict(x0=-10.0, x1=86.0, y0=-0.5, y1=9.0, factor=0.95, vertical=0.2)
FAR_TOWN = dict(x0=58.6, x1=76.6, y0=0.3, y1=5.3, factor=0.5, vertical=0.2)
# The moon hangs over the truck's bed as the Pepper stands beside the crate, the camera on it.
# It is anchored at that view and laid out there, so the editor shows it over the truck too.
EXIT_VIEW = ((EXIT_ZONE["x0"] + EXIT_ZONE["x1"]) / 2, 4.0)
MOON = dict(seen=(71.2, 5.25), anchor=EXIT_VIEW, radius=0.42, glow=0.8, factor=0.95, vertical=0.2)

# --- Sections -----------------------------------------------------------------------------
SECTIONS = [
    ("S0", -5.0, 9.0, "Window ledge", "Out of the window and down the house front."),
    ("S1", 9.0, 27.0, "Bus stop", "Shifting feet: cross when the shadow has gone. A pigeon."),
    ("S2", 27.0, 46.0, "Side street", "The curb, the open drain, the bike lane, the car lane."),
    ("S3", 46.0, 59.0, "Market stall", "Up the crates, a bounce off the scale, the truck in view."),
    ("S4", 59.0, 79.0, "Farmer's truck", "The cat, the shaft up to the truck, into a crate."),
]


def solid(name):
    for s in SOLIDS:
        if s[0] == name:
            return s
    raise KeyError(name)
