# Level 2 — The Street

**Status:** draft for team review · 21 December 2026

The layout lives as data in `Tools/level2/layout.py`, in the same way as the kitchen's. The map
below is drawn from it, every jump the route asks for is checked against the model of the Pepper's
movement (`Tools/level2/check.py`, see [Verification](#10-verification)), and the Lvl2 scene is built
from it (`Tools/level2/build_scene.py`, see [Building the scene](#building-the-scene)).

![Level 2 map](img/level2-map.png)

---

## 1. The level in one paragraph

The Pepper comes out of the kitchen window onto the stone ledge outside, at dusk. Below is the
street, enormous. It drops down the house front by the flower box and the meter box, gets past
somebody waiting at the bus stop, shifting from foot to foot, and crosses the mouth of a side
street: over the open drain, through the bike lane, and across the car lane once the headlights
have gone by. At the far end of the side street, past the last houses, is the field. On the other
side is the greengrocer's, its stall set out on the pavement with a crate of peppers. From the stall
the camera eases right and shows the way out: a farmer's truck at the kerb, an empty crate on its
bed, a cat in front of it. The Pepper gets past the cat, wall-jumps up between a stack of crates and
the truck, and climbs into the empty crate. The truck is going home, to the field.

**Length:** 4–6 minutes for a first run, about 90 seconds for a run that knows the way.
**Width:** 84 units, in five sections. The camera shows 7.1 × 4.0 units, as in the kitchen.

## 2. What the level is for

1. **Test what the kitchen taught, outdoors.** Every move is already known; the street asks for
   them in new combinations and with less room for error (see [section 4](#4-moves-tested)).
2. **Make the world bigger.** The kitchen was one room. The street runs on past the edge of the
   screen, the side street opens a long view, and the field shows at its end: the goal, seen early.
3. **Timing over reflexes.** The three street hazards all have a long, readable tell and a short
   strike: the shadow of a shoe, a bike's bell, a car's headlights.
4. **End on the ride home.** The way out is a crate on a truck, not a door: the next scene starts
   where the truck stops.

## 3. Look

![The street with its art](img/level2-art.png)

*The far layers (the sky, the moon, the far town) are drawn where they are laid out, as the editor
shows them: in the game they slide along behind the camera, a little slower than it.
`render_art.py --crop` draws one screen as the player sees it.*

The kitchen's look (flat shapes, the hand-drawn ink outline, a lit top edge, a faint grain) moved
outside at dusk: a lilac and peach sky, warm brick, lit windows, cool stone and asphalt, lamplight.
The global light is a pale lilac (`#E8E2F2`), so the Pepper and the enemies sit in the same evening
as the street.

| Role | Colour | Hex |
|---|---|---|
| Outline / ink | dark brown | `#3B2A22` |
| Sky, top to horizon | evening blue / lilac / peach | `#6E73A8` / `#B99AB8` / `#F3B88C` |
| Far town | dusk lilac | `#9A90B4` |
| Brick / mortar | warm brick / cream | `#C98B6B` / `#E3C7AE` |
| Stone (pavement, ledges) | warm grey | `#B8B0A6` |
| Asphalt | cool grey | `#6F6B78` |
| Lamplight, lit windows | warm yellow | `#FFD58A` |
| Truck | faded teal | `#7FA7A0` |
| Accents | paprika / pepper yellow / pepper green | `#D4362A` / `#E8AE2E` / `#769652` |

The sky shows in two places only, since the house fronts stand as high as the camera ever looks:
down the side street, and over the low garden wall behind the truck, where the town ends. The sky,
the moon and the far town are far layers (`ParallaxLayer`, anchored): the sky and the moon move
almost with the camera (0.95 of its travel), the town half as much, so the town slides behind the wall while the street
passes at full speed. The town is never seen down the side street; that view ends in the field.
The moon hangs over the truck's bed as the Pepper stands beside the crate.

Each far layer is laid out as it looks with the camera at its anchor (`Tools/level2/layout.py`)
and is anchored to that point, so where it is depends only on where the camera is: the same from the
spawn, a checkpoint or a respawn. The sky and the town are anchored at `FAR_ANCHOR`; the sky runs
along the whole street in whole tiles, so the editor shows it down the side street too. The moon is
anchored at the view from the way out (`EXIT_VIEW`) and laid out there, over the truck. `check.py`
proves, for every view the camera can show, that no edge of a far picture comes into sight.

## 4. Moves tested

| Move | Where |
|---|---|
| Drop and steer | S0: ledge → flower box → meter box → pavement |
| Waiting for a gap | S1: the two shoes, half a cycle apart, with a rest stop between them |
| Attack and parry | S1: the pigeon; S4: the cat |
| A gap over a hazard | S2: over the open drain, from the gutter to the road |
| Ledge grab | S2: from the road up onto the far kerb (+1.10) |
| Dash (with i-frames) | S2: through the bike lane as a wheel passes, or wait for the gap |
| Reading a tell | S2: the car lane, too wide to dash: wait on the island for the headlights |
| Climbing props | S3: low crate, high crate, stall, all +0.85 |
| Being thrown | S3: the greengrocer's scale up to the stall roof (optional, two gems and a cherry) |
| Wall jump | S4: the shaft between the crate stack and the truck, two kicks |

| | |
|---|---|
| Scale bounce | 13.5 up, enough for +3.1 |
| Shaft between the crates and the truck | 1.8 wide, two kicks to the bed at +3.6 |

## 5. Section by section

### S0 — Window ledge (x −5 → 9)

The level opens where the kitchen's left off: the Pepper comes out of the kitchen window. It
appears on the counter inside, small and faded as if far back in the room, comes forward onto the
window's stone sill, growing to its size, and hops down onto the ledge; then the controls are the
player's (`Street/Entrance`, a `LevelEntrance`, about 1.7 s). A drop to the flower box (down 0.9), another to the meter box (down 1.35), and a walk
off onto the pavement. Two gems on the way down. No enemies, no hazards: a breath after the kitchen.

### S1 — Bus stop (x 9 → 27)

Somebody is waiting for the bus, out of sight above the screen: two huge trainers and the legs of
their jeans. Each foot lifts and stomps in turn. A shoe is 2.2 long, too long to jump, so the Pepper
crosses while it is up; its shadow growing on the pavement is the tell. The two feet are half a
cycle apart, and the 2.4 of pavement between them is the rest stop. **CP1** after them. A pigeon
patrols the pavement in front of the bench.

### S2 — Side street (x 27 → 46)

Off the kerb into the gutter. The open drain (its grate lifted out and propped against the kerb) is
a 1.4 gap: falling in costs 20 HP and puts the Pepper back on the nearer marker. Then the road, with
two lanes where traffic comes down the side street toward the camera:

- **The bike lane** is narrow (0.5): the bell and the lamp's glow are the tell, then the front wheel
  and the back one cross. Wait for the gap, or dash through as a wheel passes.
- **The car lane** is 1.8 wide, too wide to dash through. The headlights grow for 0.9 s, the front
  tyre crosses, the car's dark underside passes over, the back tyre crosses, and the exhaust hangs
  after it. The 2.9 of road between the lanes is the island to wait on.

A ledge grab (+1.10) up the far kerb, a cherry, and **CP2**.

### S3 — Market stall (x 46 → 59)

The greengrocer's: a lit shop window full of produce, and the stall set out in front of it. Up a low
crate, a high crate and onto the stall (+0.85 each). **CP3** on the stall, beside the crate of
peppers (the Pepper's own kind). At the stall's right end is the scale: landing on its pan throws
the Pepper up past the edge of the stall roof, where two gems and a cherry wait. Standing at the
stall's right end, the camera eases right and pulls back: the truck, the empty crate on its bed,
the cat in front.

### S4 — Farmer's truck (x 59 → 79)

The shops end at a low garden wall, the far town and the sky over it. The cat patrols the pavement
between the stall and a tall stack of crates. Between the crate stack and the truck's back is a
1.8-wide shaft: two wall jumps to the bed. The truck's back alone cannot be climbed. On the bed, the
exit zone in front of the empty crate.

## 6. Hazards

The three timed hazards are all `TimedHazard`, as in the kitchen, with a picture per phase.

| Hazard | Component | Cycle (s) | Damage | Tell | Answer |
|---|---|---|---|---|---|
| Shoe ×2 | `TimedHazard` | up 1.4 / shadow 0.6 / stomp 0.12 / down 0.6 / lift 0.3; the right foot half a cycle later | 20 | the shoe's shadow on the pavement | cross while it is up |
| Bike lane | `TimedHazard` | clear 2.6 / bell 0.8 / front 0.15 / between 0.25 / back 0.15 / spray 0.3 | 25 | bell and lamp glow | wait, or dash as a wheel passes |
| Car lane | `TimedHazard` | clear 3.0 / lights 0.9 / front 0.2 / between 0.35 / back 0.2 / gone 0.4 | 35 | headlights | wait on the island |
| Open drain | `KillZone` + markers | — | 20 + back to marker | — | jump it |
| Scale | `Launcher` (on landing) | every landing | — | squash | ride it up to the stall roof |

Each lane's danger zone reaches 4.6 up, so the traffic cannot be jumped over: it is a timing test.

## 7. The way out

| Beat | Where | What the player sees and does |
|---|---|---|
| Promise | S2 | The field at the far end of the side street, in the last of the sun. |
| Reveal | S3, CP3 | The camera eases right from the stall: the truck, the empty crate, the cat. |
| Obstacle | S4 | The cat, then the shaft up to the bed. |
| Exit | S4 | Into the exit zone on the bed: control is taken away, the Pepper hops over the crate's rim and sinks inside it (the crate draws in front of the Pepper). Then the field loads ([Level 3](Level-3-Field-Design.md)). |

The street has no collectable quest of its own: the way home is the goal. The seeds stay a kitchen
quest for now (see the kitchen document's open question 10).

## 8. Enemies, checkpoints and the camera

| Enemy | Prefab (the fight of) | Where | Role |
|---|---|---|---|
| Pigeon | `Pigeon` (Pig's) | S1, x 21.6–26.2 | in front of the bench, after the shoes; pecks |
| Cat | `Cat` (Bear's) | S4, x 59.4–63.8 | guards the way to the truck; swipes |

The animals are painted by `Tools/animals` (see `Docs/img/animals.png`) in the levels' look: soft
round shapes, an inked outline heavier underneath, one soft shade and a faint grain
(`Tools/animals/brush.py`). Each has its walk, attack, hurt and death frames, played by its own
Animator. `ToasterAI` plays the attack as the wind-up
starts, so the strike lands with the hit; `HitFeedback` plays the flinch on every hit, and
`EnemyDeath` plays it keeling over onto its back (the body stays shown, under the burst). Each
prefab keeps the fight of the placeholder it replaced - health, damage, speeds and timing - with
its collider fitted to the drawn body and its reach moved out by as much as the body is wider.

- **Spawn** on the ledge outside the kitchen window, where a death in S0 puts the Pepper back; the
  way in plays once, as the scene starts. **CP1** after the shoes, **CP2** on the far
  kerb, **CP3** on the stall.
- **The drain** is not death: −20 HP and back to the nearer marker, before or after it.
- **Camera bounds:** x −5 → 79, y −2.4 → 9.0.
- **Camera reveal at CP3:** a second Cinemachine camera (orthographic size 4.0 against 2) with the
  Pepper left of centre, switched on while the Pepper stands at the stall's right end.

## 9. Building the scene

The street is in `Assets/Scenes/Lvl2.unity`:

```bash
python3 Tools/level2/draw_art.py
```

```bash
python3 Tools/level2/build_scene.py
```

The first build makes the scene from the kitchen's: the same camera rig, Player, HUD, Audio,
Enemies group and ambient dust, with everything of the kitchen's own taken out (the kitchen, its
flies and downlights, the forest parallax). After that the scene is the team's: like the kitchen's
build, a run rewrites only the `Street` hierarchy, the enemies with their patrol points and the
Player's sprite stand-in, and leaves anything added in the editor alone. It also moves the Player,
PlayerSpawn, the camera bounds and the cameras' starting place, and tints the global light.

**Two things in the copied rig are still the kitchen's:** the `AudioManager`'s clips (the kitchen's
ambience and music) and the HUD. Both should become prefabs that every scene uses, so a change to
one reaches all three; that is a few minutes in the editor and is left for whoever owns them.

### Art

`Tools/level2/draw_art.py` draws the street's 51 pictures into `Assets/Art/Street` (`Street`,
`Sky`, `Houses`, `Props`, `Truck`, `Hazards`), at 256 px per unit for props, 128 for the street and
the house fronts, 64 for things far away and the sky. Everything is compressed on import.

| Group | Pictures |
|---|---|
| Sky | the dusk with its stars (a tile), the moon in its halo, the far town (a tile), the view down the side street with the field at its end |
| Houses | bricks, a brick pillar, the kitchen window from outside, a house window, a front door, a drainpipe, corner stones, shop plaster and cornice, a shop window, an awning, a street lamp, the bus stop, the bench |
| Street | pavement, its walking strip, asphalt, the window ledge, the flower box and its flowers, the meter box, a leaf |
| Props | four kinds of crate, the crate of peppers, the stall, its posts, roof and canvas edge, the scale |
| Truck | the truck's bed, the cab |
| Hazards | the shoe, the trouser leg, the shoe's shadow, a bike wheel, the bell and lamp, the spray, a car tyre, headlights, the car's underside, exhaust, the drain's water and its grate |

To repaint a picture by hand, as in the kitchen: draw over the PNG at the same size and delete its
function from `draw_art.py`.

### Audio hooks (for Damian)

The street's sounds have their own slots on the `AudioManager` (header **Street**). Like the
kitchen's, they fade with the distance from the camera.

| Slot | Plays when | Wired from |
|---|---|---|
| Shoe Shift / Shoe Stomp | the shadow grows, then the stomp | each shoe's `shadow` and `stomp` phases |
| Bike Bell / Bike Pass | the bell, then the wheels | the bike lane's `bell` and `front` phases |
| Car Approach / Car Pass | the headlights grow, then the tyres | the car lane's `lights` and `front` phases |
| Scale Bounce | every throw | the scale's `Launcher` (`onLaunched`) |
| Fall In Water | the Pepper falls in the drain | the drain's `KillZone` (`onFellIn`) |
| Level Complete | the Pepper reaches the truck | `LevelExit` (`onExitStarted`) |

`LevelEntrance` has `onStarted`, `onLanded` and `onFinished` for the way in, empty for now: a sash
creak and the street's sounds swelling as the Pepper comes out would go there.

The street's ambience (evening traffic far off, a blackbird, the town) goes in the Lvl2
`AudioManager`'s Ambience slot, which today still holds the kitchen's.

## 10. Verification

`python3 Tools/level2/check.py` walks the model Pepper through every move the route needs, with the
tuning read from the Player in Lvl2. Current result: **every required move lands.**

| Move | Result |
|---|---|
| Ledge → flower box → meter box → pavement | lands |
| Off the kerb into the gutter; a running jump stays short of the drain | lands |
| Gutter → over the drain → road | lands |
| Road → far kerb, ledge grab (+1.10) | grabs, climbs |
| Pavement → low crate → high crate → stall | lands |
| Scale → stall roof, three ways (bounce from the middle, from the right end, hop on from the stall) | lands, no bump on the roof's underside |
| Stall → roof without the scale | **fails, as it should** |
| Shaft → truck bed, pressing on contact / 0.25 s late | 2 kicks each |
| The truck's back alone | one kick, then it will not hold |
| Walk past each timed hazard between strikes | shoes 0.78 s of 2.3 s, bike 0.21 s of 3.7 s, car 0.64 s of 4.3 s |
| Dash through the bike lane | 191 ms to start the dash (at least 120 required) |
| The car lane | too wide to dash, as intended |
| Room to wait | 2.4 between the shoes, 2.9 on the island |
| Camera reveal from the stall | shows the crates and the truck's back, keeps the Pepper 1.42 off the edge |
| The sky fills the view down the side street / over the garden wall | 1.00 / 0.60 to spare |
| The far town spans the wall, its foot behind it | 0.46 / 0.22 to spare |
| The far town never shows down the side street | 1.84 clear |
| The moon over the truck's bed, seen from the way out, whole in that view | x 71.2, 0.33 under the view's top |
| The way in starts in the kitchen window and lands on the ledge | at x 0.6, 1.0 from its end |

## 11. Open questions

1. ~~**The animals:** a pigeon and a cat are placeholders (Pig, Bear) for now. Who draws them?~~
   Drawn (`Tools/animals`), with walk, attack, hurt and death frames. Gabi and Maryś can paint over
   the frames at the same size (`Assets/Art/Animals/<Animal>/Frames`).
2. ~~**The exit:** the field's scene does not exist yet, so the way out ends in the crate.~~ The
   way out loads the field ([Level 3](Level-3-Field-Design.md)).
3. ~~**What carries over between scenes:** health, gems, the seeds?~~ The gems carry over
   (`RunProgress`, see the kitchen document's open question 10); health is full again in each new
   scene; the street has no seeds. Whether the kitchen's seeds go on to the field is the field
   document's open question 3.
4. **The camera:** the street is the biggest space so far. Is the kitchen's close camera right here,
   or should the street pull back a little (orthographic size 2.4)?
