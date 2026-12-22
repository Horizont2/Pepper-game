# Level 1 — The Kitchen

**Status:** draft for team review · 21 December 2026 · demo deadline **7 January**

The layout lives as data in `Tools/level1/layout.py`. The map below is drawn from it, every
jump the route asks for is checked against a model of the Pepper's real movement
(`Tools/level1/check.py`, see [Verification](#11-verification)), and the Lvl1 scene is built from
it (`Tools/level1/build_scene.py`, see [Building the scene](#building-the-scene)). Change a number,
re-run the three, and the map, the numbers and the scene stay true.

![Level 1 map](img/level1-map.png)

---

## 1. The level in one paragraph

The Pepper comes home from the market in a paper grocery bag, left on its side on the counter,
and tumbles out of it onto a cutting board, next to a knife and what is left of the other
vegetables. The only way out is the window at the far end of the kitchen, so it crosses the counter:
over the spice jars, across a lit stove, through the sink, and up a tower of bottles to a wall shelf.
From the shelf it drops to the counter in front of the window, gets past the rat that lives there,
climbs onto the sill and kicks the latch open. The window swings out, the evening light floods in,
and the Pepper hops out onto the street. Three seeds from the chopped peppers lie hidden along the
way. Bring all three, and the Pepper plants them in the flowerpot on the sill before it leaves.

The kitchen is the first of three scenes. Out of the window is the street
([Level 2](Level-2-Street-Design.md)), and past the street the field
([Level 3](Level-3-Field-Design.md)): by the lore, the Pepper is going home to the field it came from.

**Length:** 6–8 minutes for a first run, about 2 minutes for a run that knows the way.
**Width:** 77 units of counter, in six sections. A section fits on one to two screens
(the camera shows 7.1 × 4.0 units).

## 2. What the level is for

1. **Teach the whole moveset, one move at a time**, each first where failing is cheap and then where
   it matters (see [section 4](#4-moves-taught-and-tested)).
2. **Sell the world.** The Pepper is small and everything around it is huge, everyday and slightly
   dangerous. Every hazard is a real kitchen thing doing what it normally does.
3. **One fight that matters:** the rat in front of the window.
4. **A reason to look around:** three seeds, each one step off the main route, each with its own
   small skill test.
5. **End on a picture, not a menu:** the window opening is the kitchen's payoff, and the street
   behind it is the next scene.

## 3. Look

![Style mock](img/level1-style-mock.png)

The mock above is the agreed direction: flat cartoon shapes, soft outlines, a warm evening palette.

| Role | Colour | Hex |
|---|---|---|
| Outline / ink | dark brown | `#3B2A22` |
| Wall | cream | `#ECDCC0` |
| Tiles / grout | off-white / sand | `#F4EAD6` / `#C9B495` |
| Cabinets | sage | `#8EA88A` |
| Wood (counter, board) | warm oak | `#C28452` |
| Metal accents | copper | `#C6683A` |
| Accents in props | paprika / turmeric / herb / cinnamon | `#D4362A` / `#E8AE2E` / `#769652` / `#9A5530` |

**Depth layers**, back to front:

1. **Back wall:** subway tiles and upper cabinets, with a soft shadow under the cabinets.
2. **Wall-mounted things:** the utensil rail, a calendar, the clock face, shelf brackets, the tap,
   the towel rail, the window.
3. **The playfield:** counters, props, hazards. These are real colliders.
4. **Optional foreground:** a blurred jar or a leaf passing in front, on a `ParallaxLayer` with a
   negative factor.

The back wall stays put rather than scrolling slower than the counter: the window, the tap and the
towel rail are fixed to it, and a drifting wall would slide them away from the props they belong to.

**Light:** warm downlights under the cabinets all along the counter (reusing the `LightShaft`
prefab), and one big shaft of evening light through the window in S5 once it opens.

**Scale:** 1 unit ≈ 12 cm. The Pepper is about a third of a unit tall, so a 1-unit spice jar
stands three times its height.

## 4. Moves taught and tested

| Move | Taught first (failing is cheap) | Tested (failing costs) |
|---|---|---|
| Walk, jump | S0: off the board onto the counter | S1: up the jars |
| Waiting for a gap | S0: the knife | S2: the burners |
| Ledge grab | S1: the tall turmeric jar. A miss drops onto the counter. | S5: the sill, with the rat behind you |
| Attack and parry | S1: one slow cockroach | S2: the mouse beside a burner; S5: the rat |
| Dash (with i-frames) | S2: Burner 1, where waiting also works | S2: Burner 3 under the spice rack |
| Being thrown (steam, sponge) | S2: steam pot (optional) | S3: the sponge is the only way up |
| Wall slide and wall jump | S4: the shaft. A miss drops onto the counter, no damage. | — (later levels) |

**Movement numbers** the layout is built on. They come from the model, which reads the Pepper's real
values from `Player.prefab`:

| | |
|---|---|
| Jump height (held) | 1.04 |
| Running jump, same level | ≈ 1.7 across |
| Tap jump, running | 0.76 up, 1.32 across |
| Ledge grab | lips **+1.05 to +1.30** above where the jump started (forced grabs here use +1.10) |
| Dash | 0.9 across, flat, with i-frames that last 0.1 s past its end |
| Wall jump in a 2.0 shaft | +1.6 per kick when pressed on contact, +1.3 when pressed 0.25 s late |
| Steam pot throw | 13.5 up, enough for +2.6 |
| Sponge bounce | 12.0 up, enough for +1.45 |

## 5. Section by section

### S0 — Cutting board (x −4 → 9)

*Wake up, walk, jump. The knife teaches timing.*

- **The way in:** the grocery bag the Pepper was brought home in lies on its side on the counter by
  the fridge (x −2.55 → −0.65), a baguette poking out of its mouth and a lemon rolled out ahead.
  As the scene starts the Pepper slides out of the mouth (it is hidden behind the bag's near side
  until then) and tumbles, one whole turn, up onto the board. The controls are the player's once
  it lands. The bag is only to look at: walking back into it just hides the Pepper again.
- **Spawn** on the board (x 1.2), where the tumble lands. The fridge side closes the level on the
  left.
- **Knife** on the board at x 4.2. It rises, wobbles and glints (the tell), chops, sticks for half
  a second, then lifts. It hurts only while chopping or stuck. There is no way round it except
  waiting, which is the lesson.
- Two gems sit either side of the knife, so the player has a reason to cross it.
- No enemies.

### S1 — Spice jars (x 9 → 20)

*Stepping up, the first ledge grab, the first enemy.*

- **Paprika jar** (+0.85) is a plain jump.
- **Turmeric jar** (+1.10 from the paprika jar) is too high to jump onto. The jump ends with the
  hands on the lip. This is the **first ledge grab**, and a miss just drops back onto the counter.
- **The pit** between the turmeric and herbs jars has a gem on the floor and a salt shaker as a
  step out. From the floor you can also grab the herbs jar directly. Nobody gets stuck.
- **Herbs jar** leads down onto the **sugar bowl**, a safe perch above the first enemy.
- **Cockroach** (placeholder: *Bettle*, 100 HP, slow) patrols the counter beyond. It is the first
  fight, one-on-one, with room. A **cherry** waits behind it.

### S2 — Stove (x 20 → 36)

*Burner timing, the dash through fire, steam to the first seed.*

- **Three burners** throw a flame column 1.4 tall and 0.5 wide, too tall to jump. The cycle is off
  1.6 s, sputter 0.5 s (blue flicker, the tell), flame 1.2 s. Walk through while one is off, or dash
  through while it burns: the dash's i-frames, with their 0.1 s tail, leave about 190 ms to start it.
- **Burner 1 → cold pot → Burner 2.** The two burners are offset by half a cycle, so the pot (+0.9)
  is the place to stop and read the next one.
- **The steam pot** sits on its own low burner. The lid rattles (0.6 s), then bursts. Standing on
  the lid during the burst throws the Pepper up onto the **spice rack**, where **Seed 1** waits.
  A gem floats in the steam column as a hint. The route is optional.
- **Burner 3** stands under the spice rack. Dropping off the rack's right end clears it.
- **Mouse** (placeholder: *Opossum*, 75 HP, fast) patrols the last stretch of the stove. Fighting it
  next to a lit burner is the test.

### S3 — Sink (x 36 → 46.5)

*Sponge bounce over water, the drip, the second seed.*

- **CP1** on the counter before the sink. It heals, like every checkpoint.
- **The water** is not a death. Falling in costs 20 HP and puts the Pepper back on the last
  **hazard marker** (small markers on the counter edge, the bowl and the plates), not at the
  checkpoint.
- **The sponge** floats on the water and throws the Pepper up on every landing. It is the only way
  onto the **upturned bowl** (+1.45 from the sponge). The model confirms that walking off the
  counter, a running jump off it, and riding a bounce in place before steering all land on the
  bowl. A plain jump from the counter falls short into the water.
- **The drip** from the tap lands on the bowl. A swelling drop at the spout is the tell, and a hit
  costs 10 HP.
- **The plate stack** comes next, then a running jump to the far counter.
- **Seed 2** sits on the soap dish hanging just above the water. Walking off the plates lands on
  it, and a hop gets back up onto the counter.

### S4 — Bottles and shelf (x 46.5 → 59.5)

*Under the towel, the wall-jump shaft, the third seed.*

- **CP2** right after the sink.
- **A tea towel** hangs from a rail down to just above the counter. The Pepper walks under it, and
  its far side is one wall of the shaft.
- **The shaft:** between the towel and a tall **oil bottle**, 2.0 wide, 3.2 high. This is the
  **first wall jump**. Two kicks reach the bottle top. A miss drops onto the counter, and gems mark
  the way up.
- **The wall shelf** is flush with the bottle top. **CP3** is on it.
- **Seed 3** sits on the **wall clock** above the shelf (+1.10, a ledge grab).
- The shelf's right end is the drop into S5. Once off it, there is no way back up. That is fine:
  the only thing left behind is Seed 3, and the drop is a clear decision point.

### S5 — Window (x 59.5 → 73)

*The rat, the sill, the latch — and out.*

- **Camera reveal:** standing on the shelf near CP3, the camera eases right and shows the window.
  It is the first sight of the goal.
- **Rat** (placeholder: *Bear*, 175 HP, detection 3.2) guards the counter in front of the sill.
  It is the one real fight of the level, one-on-one, on 6.5 units of floor.
- **The sill** (+1.10, a ledge grab). Grabbing it with the rat behind you is the move's real test.
- **The latch** is a lever on the sill (+0.85). Landing on it tilts it with a clunk, and the
  window swings open: sprite swap, evening light, leaves blowing in, birdsong.
- **The exit** zone on the sill is live only once the window is open. Stepping into it ends the
  level (see [section 7](#7-quests)).
- **The flowerpot** stands on the sill next to the exit.

## 6. Hazards

All of these are kitchen objects behaving normally, and every one shows a tell before it hurts.
A **parry absorbs hazard damage** the same way it absorbs a hit. That is a reward for players who
have learned it, not a requirement.

| Hazard | Component | Cycle | Damage | Tell | Answer |
|---|---|---|---|---|---|
| Knife | `TimedHazard` | raised 1.2 / wobble 0.4 / chop 0.1 / stuck 0.5 / lift 0.4 | 25 | wobble + glint | wait for the lift |
| Burner ×3 | `TimedHazard` | off 1.6 / sputter 0.5 / flame 1.2 (flame 0.5 wide) | 20 | blue sputter | walk while off, or dash |
| Steam pot | `Launcher` (timed) | idle 1.8 / rattle 0.6 / burst 0.4 | — | lid rattles | stand on the lid |
| Drip | `TimedHazard` | swell 1.0 / fall 0.3 / splash 0.4 | 10 | drop swelling | wait for the splash |
| Sink water | `KillZone` | — | 20 + back to marker | — | don't fall in |
| Sponge | `Launcher` (on landing) | every landing | — | squash | steer the bounce |

**Stretch, only if there is time:** a grease puddle (slippery floor) and a mousetrap (a one-shot
`TimedHazard` that also snaps an enemy).

## 7. Quests

### Main — Out through the window

| Beat | Where | What the player sees and does |
|---|---|---|
| Motive | S0 | Chopped vegetables on the board, the knife coming down. Leave. |
| Promise | S0–S4 | Warm light and birdsong get stronger toward the right, and the downlights lead the eye. |
| Reveal | S4, CP3 | The camera eases right: the window, shut. |
| Obstacle | S5 | The rat between the shelf and the sill. |
| Action | S5 | Grab the sill, land on the latch. The window swings open. |
| Exit | S5 | Walk into the light. Control is taken away, the Pepper hops onto the frame and out, the screen fades and the street scene loads. |

All feedback is in the world. The level shows no quest text on screen. The fade comes from the
Figma UI, like the rest of the interface, and so does the end card, which belongs to the field at
the end of the journey. The next scene is `NEXT_SCENE` in `layout.py` (`Lvl2`, the street), written
into `LevelExit` by the build. All three levels are in the Build Settings, in order.

### Side — The lost seeds

Three seeds from the chopped peppers are scattered through the kitchen, each one step off the main
route:

| Seed | Where | The small test |
|---|---|---|
| Seed 1 | spice rack above the stove | ride the steam |
| Seed 2 | soap dish above the sink water | drop onto a narrow ledge above water, hop out |
| Seed 3 | top of the wall clock | ledge grab above the shelf |

Seeds use the existing `ResourceCounter` (a second instance, "Seeds"). **The payoff:** with all
three, the exit sequence gets one extra beat. The Pepper plants them in the flowerpot, a sprout pops
up, and then it hops out. It is wordless, and it is the best picture in the demo. Whether seeds also
give something mechanical (for example +max HP) is an open question for later levels.

## 8. Enemies

The placeholders stand in until the kitchen pests are drawn. Their stats are what the fights are
tuned around now.

| Pest | Placeholder prefab | HP | Chase | Detects at | Where | Role |
|---|---|---|---|---|---|---|
| Cockroach | Bettle | 100 | 1.0 | 2.0 | S1 counter, x 17.5–19.8 | first fight, slow and readable |
| Mouse | Opossum | 75 | 1.8 | 2.5 | S2 stove end, x 33.8–35.8 | quick, beside a burner |
| Rat | Bear | 175 | 1.5 | 3.2 | S5 arena, x 60.5–65.5 | the level's mini-boss |

S0, S3 and S4 have no enemies: they are movement sections. The current blockout's arena (Pig and
Bear 2.2 apart) is not carried over.

## 9. Checkpoints, failure and the camera

- **Spawn** on the cutting board. **CP1** before the sink, **CP2** after it, **CP3** on the wall
  shelf. Each is the existing `Checkpoint` prefab, and each heals on activation.
- **Death** returns the Pepper to the last checkpoint, as now.
- **Water** is not death: −20 HP and back to the last hazard marker in the sink.
- **Camera bounds:** x −4 → 73, y −1.9 → 6.5. Vertical travel matters in S2 (steam) and S4 (shaft).
- **Camera reveal at CP3:** a second Cinemachine camera, switched on while the Pepper stands in a
  trigger zone. It is scene objects only, with nothing spawned at runtime.

## 10. What has to be built

Everything follows the project rules: scene objects and prefab children wired in the Inspector,
nothing looked up or spawned at runtime, no UI built in code.

| Piece | What it does | Notes |
|---|---|---|
| `TimedHazard` ✅ | Loops through named phases (duration, harmful or not, a visual to show, a shake for the tell, an animator state for later). While harmful, its trigger damages the Pepper through `HealthComponent.TakeDamage(amount, source)`, striking again every 0.3 s while it stays in. Each phase has an `onStarted` event, where its sound is wired. | A cycle offset puts the burner pair out of step. Knife, burners and drip are all this one component. The strike interval keeps a parry from answering one strike per physics step. |
| `Launcher` ✅ | Throws the Pepper up, either on a timer (steam) or on every landing (sponge). | Uses the new `PepperController.Launch(Vector2 velocity)`, which suppresses the early-release jump cut until the top of the arc, as the model assumes. |
| `KillZone` + `HazardMarker` ✅ | Water: −20 HP, then back to the last marker touched. | The markers are wired into the kill zone in the Inspector. Uses the new `PepperController.PlaceAt(Vector2)`. |
| `LatchLever` ✅ | Knocked flat by a landing on top, once: the upright collider switches off, the down pose swings flat from its hinge, and its `onPulled` UnityEvent fires. | Two poses and a sound. In the scene `onPulled` calls `WindowGate.Open`, wired in the Inspector. |
| `WindowGate` ✅ | Hides the shut sashes, shows the open ones (with the evening light and the leaves) and the exit zone, and swings the sashes from full width, where they look the same as shut, to their open look. The street is behind the glass all along. | Each sash pivots on its hinge. `onOpened` is there for the creak and the birdsong. |
| `LevelExit` ✅ | Once the Pepper stands in the zone: controls off and damage absorbed, the planting beat if the seeds are all there, a hop onto the window's bottom rail, then out through the window (it rises, shrinks and fades). Then the fade, it hands the gem count to `RunProgress`, and the next scene loads: the street. | The fade (a `CanvasGroup`) is left empty until the Figma UI has it: the sequence plays without it, and the street loads as the Pepper goes out. The end card is for the last level's exit. Events for the music: `onExitStarted`, `onSprouted`, `onFinished`. |
| `RunProgress` ✅ | A small asset (`Assets/Data/RunProgress.asset`) that carries the gems from one scene to the next: the exit hands the count over as the next scene loads, and the Player's gem counter takes it as it wakes. Health is not carried: each scene starts at full health. | Wired in the Inspector on each level's exit and on the Player prefab's gem counter; nothing is looked up at runtime. Entering Play mode in the editor starts it empty. |
| `LevelEntrance` ✅ | The way into each level: the controls wait while the Pepper comes in (from a point, smaller and fading in if it comes from further back, forward to a step, then a hop to where the level begins, turning over on the way if asked), and props move on their own meanwhile (the truck drives off). | Plays once, as the scene starts; a death respawns as before. Events for the sounds: `onStarted`, `onLanded`, `onFinished`. The hop is `KinematicHop`, shared with `LevelExit`. In the kitchen the Pepper slides out of the grocery bag and tumbles onto the board (`hopTurns` 1): the turn is on its picture only, put back when it lands. |
| Seed counter + sprout ✅ | `Kitchen/Quest/SeedCounter` counts the seeds. On exit, at 3 the Pepper walks to the pot and a sprout pops up (a scale pop for now; with an animation, set Grow Time to 0). | |
| `CameraRevealZone` ✅ | Switches a second Cinemachine camera on while the Pepper stands in a trigger, after a quarter second, so running through does not swing the view. | The reveal camera follows from further back (orthographic size 3.6 against 2) with the Pepper near the left edge, inside the same confiner. |
| `ParallaxLayer` ✅ | Allows a negative factor for the foreground layer. Optionally anchored: the layer is where it was placed when the camera is at a given point, wherever the camera starts. | Both factors now run from -1 to 1. The kitchen's layers are not anchored; the street's and the field's far layers are, so a checkpoint or a respawn sees them where the design put them. |

### Building the scene

The kitchen is in `Assets/Scenes/Lvl1.unity`. Its art is drawn by one script and the scene is
built by another:

```bash
python3 Tools/level1/draw_art.py
```

```bash
python3 Tools/level1/build_scene.py
```

The build writes everything from `layout.py`: the room and the props on the Ground layer, each
showing its picture from `Assets/Art/Kitchen`, the back wall and what hangs on it, the sink (water,
sponge, markers), the steam pot, the timed hazards with a picture per phase, the pickups (seeds count into their own
`Kitchen/Quest/SeedCounter`), the checkpoints and the three enemies with their patrol points. Under
`Kitchen/Quest` it builds the way out: the window (the view behind the glass, shut, and open with the sashes, the
evening light and the leaves), the latch wired to it, the flowerpot with its sprout, the exit with
its stand and hop points, and the camera reveal with its own Cinemachine camera. It
also moves the Player, PlayerSpawn, the camera bounds and the ambience into the kitchen, and switches
the forest parallax off. Then it checks that every reference in the scene resolves and the hierarchy
agrees with itself (`--check` runs only that).

**The build owns what it writes.** Every run deletes the Kitchen hierarchy, the enemies and their
patrol points and writes them again, so a change made to those objects by hand in the editor is lost
on the next run: change `layout.py` or the build script instead. Anything added in the editor is
left alone. A run on an unchanged layout leaves the scene file unchanged.

The old blockout course is kept in `Assets/Scenes/Sandbox.unity` for testing mechanics.

What every level shares lives in `Tools/levelkit`: the movement model, the scene writing and its
check, the drawing canvas, the map and the art preview. `Tools/level1` keeps only what is the
kitchen's own.

### Art

![The kitchen with its art](img/level1-art.png)

`Tools/level1/draw_art.py` draws the kitchen's 59 pictures into `Assets/Art/Kitchen` (`Room`,
`Wall`, `Decor`, `Window`, `Props`, `Hazards`) in the look of the style mock: flat shapes, the ink
outline, a lit top edge, the palette above. Every level draws with `Tools/levelkit/art.py`, which
keeps the pictures from looking built out of perfect rectangles: an outline wanders a little off
straight, its weight wanders along the way and it is heavier underneath, organic shapes are curves
through a few points (`smooth`, `leaf_outline`), and a faint grain of paint lies over every picture
but the nine-sliced frames and the plain white square that is stretched over walls. Near a
picture's edges the wobble dies away and the grain wraps, so tiles still meet without a seam. Each
prop is drawn at the size of its box in `layout.py`; counters, the stove, the tiles, the cabinets,
the steel and the water are tiles that repeat. A run writes the same files every time, so a re-run
with no drawing changed changes nothing.

| Group | Pictures | ✅ |
|---|---|---|
| Room | counter front and top, stove front (one of three ovens) and top, steel for the sink, the fridge's enamel side (the right wall mirrors it), the sill | ✅ |
| Back wall | subway tiles, upper cabinets, the shadow under them, the flat back wall | ✅ |
| On the wall | utensil rail, calendar, clock face, shelf brackets, towel rail, tap | ✅ |
| Window | the street at dusk, a lane running off to the field and the setting sun, the frame, a sash (the pair shut, squeezed open), a leaf | ✅ |
| Props | the grocery bag (its far side with the inside and a baguette; its near side, in front of the Pepper), a lemon, cutting board with chopped pepper, three jars, salt shaker, sugar bowl, pot, steam pot with the lid rattle and the steam, spice rack, sponge, upturned pot with a bowl, plate stack, soap dish, tea towel, oil tin, wall shelf, clock ledge, latch (up, down, base), flowerpot, sprout | ✅ |
| Hazards | knife blade and handle, burner ring, sputter, flame, drop, falling drip, splash, water | ✅ |
| Seeds | stay recoloured gems: the gem's Animator sets its sprite every frame, so a seed picture needs its own small prefab | |
| Enemies (stretch) | cockroach, mouse and rat, each with idle, walk, attack, hurt and death. `Tools/animals` draws the street's and the field's animals this way, with a prefab each; the kitchen's three can follow | |

The hazards change look by switching one picture for another per phase; frame-by-frame animation
can come later through the `animationState` each phase already has.

**Resolution and memory:** props at 256 px per unit, the room and the back wall at 128 px per unit
(they sit behind and can be softer). Every texture is compressed on import (BC7 on PC, sizes are
multiples of four): the kitchen's art is about 4 MB in memory. The forest parallax layers, the
biggest textures in the scene, are compressed too.

**To repaint a picture by hand:** draw over the PNG at the same size, and delete its function from
`draw_art.py`, or the next run draws over the new picture. The scene keeps pointing at the file,
since its guid lives in the `.meta`.

### Audio hooks (for Damian) ✅

Every kitchen sound has its slot on the `AudioManager` (scene object `AudioManager`, header
**Kitchen**), next to the player's: a clip today, an FMOD event path once FMOD is in. Filling a
slot is all it takes; the build script never touches the slots, only the wiring.

| Slot | Plays when | Wired from |
|---|---|---|
| Knife Wobble / Knife Chop | the tell, then the strike | the knife's `wobble` and `chop` phases |
| Burner Sputter / Burner Ignite | the blue sputter, then the flame | each burner's `sputter` and `flame` phases |
| Steam Rattle / Steam Burst | the lid's tell, then every burst | the steam pot's `Launcher` (`onWarning`, `onBurst`) |
| Sponge Bounce | every throw | the sponge's `Launcher` (`onLaunched`) |
| Drip Fall / Drip Splash | the drop leaves the tap, lands on the bowl | the drip's `fall` and `splash` phases |
| Fall In Water | the Pepper falls in | the water's `KillZone` (`onFellIn`) |
| Latch Pulled | the landing knocks it flat | `LatchLever` (`onPulled`, after it opens the window) |
| Window Opened | the sashes swing: a creak, then birdsong | `WindowGate` (`onOpened`) |
| Seed Pickup | a seed is picked up | the seed counter, through the `AudioManager`'s Quest Items |
| Sprout | the sprout pops up | `LevelExit` (`onSprouted`) |
| Level Complete | the Pepper reaches the way out | `LevelExit` (`onExitStarted`) |

`LevelEntrance` has `onStarted`, `onLanded` and `onFinished` for the way in, empty for now and with
no slot yet: the paper bag's rustle goes in `onStarted`, the soft bump on the board in `onLanded`.

**Distance:** the hazards go off all the time, three burners included, so each of these sounds
fades with its distance from the camera: full volume within 4 units (about half the screen's
width), silent past 10, so a hazard just off screen is faintly heard before it is seen. Both
numbers are on the `AudioManager` (header **Distance**). Once FMOD is in, its events' own 3D
settings take over.

Not done: a birdsong loop that grows louder toward S5 before the window opens. It needs a looping
source with its own volume, which the one-shot slots do not have; until then the birdsong comes in
with Window Opened.

## 11. Verification

`python3 Tools/level1/check.py` walks the model Pepper through every move the route needs. Current
result: **every required move lands.**

| Move | Result |
|---|---|
| Counter → paprika jar (+0.85) | lands |
| Paprika → turmeric, ledge grab (+1.10) | grabs, climbs |
| Turmeric → herbs (down 0.90, gap 1.30) | lands |
| Out of the pit (shaker, or grab the herbs jar) | out |
| Herbs → sugar bowl | lands |
| Stove → pot (+0.90) | lands |
| Steam from the left, middle and right of the lid → spice rack | lands, no bump on the rack's underside |
| Sponge → bowl, three ways (walk off, jump off, bounce then steer) | lands |
| Counter → bowl without the sponge | **fails, as it should** |
| Bowl → plates → counter | lands |
| Plates → soap dish (Seed 2) → counter | lands |
| Under the tea towel | passes |
| Wall-jump shaft → oil bottle, pressing on contact / 0.25 s late | 2 kicks each |
| Bottle → wall shelf → wall clock (+1.10, grab) | lands |
| Counter → sill (+1.10, grab) → latch | lands |
| A single wall cannot be climbed alone | one kick, then it will not hold |
| Walk past each timed hazard between strikes | knife 0.14 s of 2.0 s, burners 0.21 s of 2.1 s, drip 0.14 s of 1.4 s |
| Dash through a burning burner | 191 ms to start the dash (at least 120 required) |
| Burner 1 and Burner 2 never off together | holds, half a cycle apart |
| Camera reveal from anywhere in its zone | shows the latch and at least 55% of the window, keeps the Pepper 1.5 units off the edge, fits the room's height |
| The way in: hidden in the bag, all the way out of its mouth, lands on the board at the spawn | 0.41 to spare, 0.06 clear, at x 1.2 |
| The tumble clears the counter and the board as it turns | 0.10 at its closest |

The model leaves out the capsule's rounded ends and Box2D's contact skin, so a move that passes
only by a hair is treated as a fail. Nothing on this route passes by a hair. It is still a model:
everything gets played in the editor once the geometry is in.

**What the model caught while this was being drawn up:** the first sponge layout only worked for a
player who bounced in place (now three play styles land). The spice rack was out of reach from the
lid's left edge, so it moved 0.3 closer and the steam rose from 13 to 13.5. A narrow hook could be
grabbed but not stood on, so it became a clock. A walk off the plates slipped past the soap dish,
so the dish got wider. The dash, 0.9 long, could not clear a 0.8 flame with the Pepper's own
width on top, so the flames became 0.5 wide and the dash's i-frames got a 0.1 s tail.

## 12. Plan and cut order

| Dates | Work |
|---|---|
| 21 Dec ✅ | Level geometry from `layout.py` in grey, with `Launcher` + `Launch()` and `KillZone` + markers. |
| 21 Dec ✅ | `TimedHazard` for the knife, the burners and the drip. |
| 21 Dec ✅ | Latch, window, exit sequence, seeds and sprout, camera reveal. The fade and the end card wait for the Figma UI. |
| 21–22 Dec | Team review of this document. Playtest the reworked wall jump. |
| 22–24 Dec | The route played end to end in the editor, the ending included. |
| 21 Dec ✅ | The kitchen's art, drawn from code, and texture compression. |
| 21 Dec ✅ | The street and the field, built the same way ([Level 2](Level-2-Street-Design.md), [Level 3](Level-3-Field-Design.md)). The three scenes load one after another. |
| 24–28 Dec | Freed up by the art landing early: Gabi and Maryś go over the pictures and repaint any they want, a seed prefab with its own picture. |
| 28–31 Dec | The Figma fade and end card hooked into `LevelExit`. |
| 1–3 Jan | Enemy placement and tuning. Kitchen-pest re-skins if there is time. |
| 3–5 Jan | Damian's sounds into the slots (the hook-up is done), polish, a profiling pass. |
| 5–7 Jan | Buffer, bug fixing, the demo build. |

**If time runs short, cut in this order:** the enemy re-skins (keep the placeholders), then the
sprout ending (seeds stay collectable), then the steam route (the spice rack and Seed 1 go), and
last the sink (it becomes a plain jump).

## 13. Open questions

1. ~~**The goal:** escape through the window into the garden.~~ Settled: through the window onto
   the street, and from there to the field the Pepper goes home to, as the lore has it. The street
   and the field are scenes of their own.
2. **The player character:** it is still the Warrior placeholder. Who draws the pepper, and by when?
3. **The enemies:** kitchen pests (cockroach, mouse, rat), or walking kitchen appliances?
4. **Hazards and enemies:** should the knife and the burners hurt enemies too? Luring the
   cockroach under the knife is fun, but it costs a little code.
5. **The end card:** the fade and the end screen come from Figma. Who designs them?
6. **The seed reward:** is the sprout ending enough for the demo, or should seeds also raise max HP?
7. ~~**The scene:** build the kitchen into Lvl1 and move the blockout course to a Sandbox scene,
   or the other way round?~~ Done the recommended way: the kitchen is Lvl1, the blockout is Sandbox.
8. **Testing over the holidays:** who can play a build, and on which days?
9. ~~**The street and the field:** are they in the 7 January demo, and who designs them?~~ Built
   with the same tools: the street ([Level 2](Level-2-Street-Design.md)) and the field
   ([Level 3](Level-3-Field-Design.md)), each with its own document and open questions. The
   kitchen's way out loads the street, and the street's the field.
10. **Where the seeds are planted:** in the kitchen's flowerpot, as built, or carried home and
    planted in the field? By the lore the field is the stronger ending. For now both are built:
    the kitchen's three seeds go in the flowerpot, and the field has three of its own, planted at
    the Pepper's mother plant (see the field document's open question 3). What carries over is
    settled: the gems go from scene to scene through `Assets/Data/RunProgress.asset`, which each
    level's exit and the Player's gem counter point at in the Inspector; health is full again in
    every new scene; the seeds stay in their own level. Carrying the seeds too would be the same
    small asset.
11. ~~**The view from the window:** it shows a garden at sunset. Should it show the street?~~
    Done: through the glass is the street at dusk, the lamp across the road lit, and a lane
    running off between the houses to the field, with the sun going down behind it. The middle
    of the window hides the lane until the sashes swing open.
