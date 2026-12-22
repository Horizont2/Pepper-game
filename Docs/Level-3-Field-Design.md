# Level 3 — The Field

**Status:** draft for team review · 21 December 2026

The layout lives as data in `Tools/level3/layout.py`, in the same way as the kitchen's and the
street's. The map below is drawn from it, every jump the route asks for is checked against the model
of the Pepper's movement (`Tools/level3/check.py`, see [Verification](#10-verification)), and the Lvl3
scene is built from it (`Tools/level3/build_scene.py`, see [Building the scene](#9-building-the-scene)).

![Level 3 map](img/level3-map.png)

---

## 1. The level in one paragraph

The truck stops at the field gate in the last minutes of the sunset, and the farmer sets the crate
down by the hedge. The Pepper climbs out into the field it came from. It crosses the orchard under
the apple tree, where apples wobble on their stalks and drop, or goes up through the branches. It
crosses the irrigation ditch on a stepping stone, gets past the field mouse by the water tower, and
slips under the bees pouring down from their hive to the clover. It climbs the hay bales to the
haystack and jumps across to the tool shed's roof. From the roof the camera eases right and shows
the end: past the scarecrow and the crow, on a rise with the sun setting behind it, the Pepper's own
plant. Three of its seeds are blown about the field. If the Pepper has found them all, it plants
them in the soft soil at the plant's foot and three sprouts come up. Then it hops into the furrow
and settles into the soil, home, like a seed.

**Length:** 4–6 minutes for a first run, about 80 seconds for a run that knows the way.
**Width:** 77 units, in five sections. The camera shows 7.1 × 4.0 units, as in the kitchen.

## 2. What the level is for

1. **Bring everything together.** The field is the last level of the demo: it asks for every move
   once more, with one new idea per section (see [section 4](#4-moves-tested)).
2. **Pay off the story.** The kitchen showed the field through the window, the street showed it at
   the end of the side street; here the Pepper walks back into it and goes home.
3. **A gentler danger.** Nature instead of traffic: the apples and the bees have long, readable
   tells, and nothing in the field costs more than 20 HP.
4. **Seeds as the good ending.** The level can be finished without them. With all three, the ending
   gains a beat: the planting, and three sprouts beside the mother plant.

## 3. Look

![The field with its art](img/level3-art.png)

*The far layers (the sky, the sun, the moon, the hills and the farmhouse) are drawn where they are
laid out, as the editor shows them: in the game they slide along behind the camera, a little slower
than it. `render_art.py --crop` draws one screen as the player sees it.*

The kitchen's look (flat shapes, the hand-drawn ink outline, a lit top edge, a faint grain) out in
the open in the last minutes of the sunset, a little later than the street: a deep evening-blue sky with the stars out,
going violet and then orange low over the hills, the sun half under them and going down behind the
Pepper's own plant, the moon up on the other side, warm soil, rows of pepper plants, hay and an
apple tree. The global light is a warm, dimming pink (`#F0DAD6`), so the Pepper and the animals sit
in the same evening light as the field. Fireflies come
out around the camera.

| Role | Colour | Hex |
|---|---|---|
| Outline / ink | dark brown | `#3B2A22` |
| Sky, top to horizon | deep evening blue / violet / orange | `#262E5C` / `#7A66A2` / `#F59A5E` |
| Sun / moon | warm yellow / pale cream | `#FFC870` / `#FFF4D6` |
| Hills, near / far | dusk lilac | `#8C7FAF` / `#A796BF` |
| Soil | warm brown | `#8A5A3C` |
| Grass / leaves | green | `#7FA05A` / `#5E8A4E` |
| Hay | straw yellow | `#E3B65C` |
| Wood (crate, shed, tower) | warm wood | `#A9784A` |
| Accents | paprika / pepper yellow / pepper green | `#D4362A` / `#E8AE2E` / `#769652` |

The backdrop is the sky, low hills with copses on them, a farmhouse with a lit window, and the rows
of pepper plants between the Pepper and the hills. Behind the playfield stand the apple tree, the
water tower, the hive on its post, the scarecrow and the mother plant.

The sky, the hills with the farmhouse, the sun and the moon are far layers (`ParallaxLayer`,
anchored): the sky moves almost with the camera (0.95 of its travel), the sun 0.8, the hills 0.7,
so they drift slowly while the field passes at full speed; the hills' foot is always hidden behind
the pepper plants. The sun comes in from the right by the shed and is whole on the way home, where it
sits half under the far hills behind the mother plant, so the end of the level is where the light
is. The moon is on the other side: up over the hills by the gate as the Pepper climbs out of
the crate, and slipping out of view to the left in the orchard.

The time of day runs on from scene to scene: the sun going down behind the field in the kitchen
window, dusk on the street (the sun is behind the houses), and the last of it over the open field.

Each far layer is laid out as it looks with the camera at its anchor (`Tools/level3/layout.py`)
and is anchored to that point, so where it is depends only on where the camera is: the same from the
spawn, a checkpoint or a respawn. The sky and the hills are anchored in the middle of the field
(`FAR_ANCHOR`) and run along all of it, in whole tiles; the sun is anchored at the camera's last
view (`END_VIEW`) and the moon at its first (`START_VIEW`), so each is laid out where the player sees
it, and the scene in the editor shows them there. `check.py` proves, for every view the
camera can show, that no edge of a far picture comes into sight.

## 4. Moves tested

| Move | Where |
|---|---|
| Climbing props | S0: the stone wall (+0.85); S3: three bales, +0.85 each |
| Ledge grab | S1: stump → low branch (+1.0), low → high branch (+0.8); S3: bale 3 → haystack (+1.10) |
| Waiting for a gap | S1: the two apples, half a cycle apart; S3: the bees |
| A gap over a hazard | S2: bank → stepping stone → bank, 1.4 each, over the ditch |
| Being thrown | S2: the sprinkler's jet up to the water tower's deck (optional, Seed 1) |
| Dash (with i-frames) | S3: through the bees' stream |
| Long jump | S3: haystack → shed roof, a 1.6 gap |
| Wall jump | S3: out of the gap between the haystack and the shed, two kicks (Seed 2) |
| Attack and parry | S1: the beetle; S2: the field mouse; S4: the crow |

| | |
|---|---|
| Sprinkler jet | 13.5 up, enough for +3.1 |
| Gap between the haystack and the shed | 1.6 wide, two kicks to the roof at +3.6 |

## 5. Section by section

### S0 — Field gate (x −5 → 10)

The level opens where the street's left off: the Pepper is down in the crate the farmer set down by
the hedge, a pepper or two still in it, while the truck drives back to town along the farm road
behind the pepper plants. The Pepper peeks over the rim, hops up onto the crate, and the controls are
the player's (`Field/Entrance`, a `LevelEntrance`, about 2 s); the truck goes on behind the hedge
and is switched off. The crate draws in front of the Pepper, so it climbs out from inside. A walk
off onto the field, a dry-stone wall to hop over, two gems. No enemies, no hazards: the field in
the last of the sun, a breath after the street.

### S1 — Orchard (x 10 → 27)

The apple tree. Two apples hang under its branches, half a cycle apart: each wobbles on its stalk
(the tell) and drops. The Pepper can wait under the branches for an apple to drop and walk on, or
go up through the tree: from the stump to the low branch, to the high branch, and off its end. A
detour from the low branch up to the top branch, in the crown, holds **Seed 3**. A beetle patrols the
ground after the tree. **CP1** at the end of the orchard.

### S2 — Irrigation (x 27 → 43)

The irrigation ditch, 3.6 wide, with one stepping stone in it: bank → stone → bank, 1.4 each, and a
gem on the stone. Falling in costs 20 HP and puts the Pepper back on the nearer marker. Then the
valve box, with a sprinkler on it: it sputters (the tell) and throws a jet straight up. Standing on
the head as it fires throws the Pepper up to the water tower's deck, where **Seed 1**, a gem and a
cherry wait. The deck cannot be reached without the jet. A field mouse patrols under the tower.
**CP2** after it.

### S3 — Hay (x 43 → 59.5)

The hive on its post, and the bees: they crowd the hive's doorway (the tell), pour down to the
clover in a narrow stream, and go back up. Wait for them, or dash through the stream. Then three
bales, each +0.85, a ledge grab onto the haystack, and a 1.6 jump across to the shed's flat roof.
Between the haystack and the shed is a gap down to the ground, where **Seed 2** lies: drop in, and
wall-jump out, two kicks. **CP3** on the shed roof. At the roof's right end, the camera eases right and
pulls back: the scarecrow, the crow, the rise and the mother plant with the sun behind it.

### S4 — Home (x 59.5 → 72)

Off the shed, past the scarecrow, a cherry, up onto the rise (+0.6). The crow patrols the rise in
front of the mother plant. At the plant's foot, the soft, tilled soil and the exit zone.

## 6. Hazards

| Hazard | Component | Cycle (s) | Damage | Tell | Answer |
|---|---|---|---|---|---|
| Apple ×2 | `TimedHazard` | hang 1.2 / wobble 0.5 / fall 0.3 / bruised 0.6; the second half a cycle later | 15 | the apple wobbling on its stalk | walk under once it has dropped, or go over the branch |
| Bees | `TimedHazard` | home 2.0 / gather 0.6 / swarm 1.0 / back 0.4 | 15 | the bees crowding the hive's doorway | wait, or dash through the stream |
| Ditch | `KillZone` + markers | — | 20 + back to marker | — | the stepping stone |
| Sprinkler | `Launcher` (timed burst) | idle 1.8 / sputter 0.6 / jet 0.4 | — | sputter | ride it up to the tower |

The apples' danger zone reaches up to their branch, and the bees' to the hive: neither can be jumped
over, so both are timing tests. The bees' stream is 0.5 wide, narrow enough to dash through.

## 7. The way home

| Beat | Where | What the player sees and does |
|---|---|---|
| Promise | the kitchen's window, the street's side street | The field on the horizon. |
| Reveal | S3, CP3 | From the shed roof the camera eases right: the crow and the mother plant, the sun behind it. |
| Obstacle | S4 | The crow on the rise. |
| Seeds (optional) | S1, S2, S3 | One seed per section, each one step off the route: the top of the tree, the water tower, the gap behind the hay. |
| Planting | S4 | With all three: the Pepper walks to the soft soil, plants the seeds, and three sprouts come up behind it. It looks at them for a moment. |
| Exit | S4 | A small hop into the furrow at the plant's foot; the Pepper settles into the soil, getting smaller and fading (the soil draws in front of it). The demo ends. |

The seeds are counted on the field's own seed counter, apart from the gems, and each plays the
`AudioManager`'s seed sound. The HUD has no seed display yet, as in the kitchen: it comes with the
Figma UI. Without all three, the Pepper still goes home: the planting is skipped.

## 8. Enemies, checkpoints and the camera

| Enemy | Prefab (the fight of) | Where | Role |
|---|---|---|---|
| Beetle | `Beetle` (Bettle's) | S1, x 21.8–25.6 | after the tree, before CP1; rams with its horn |
| Field mouse | `FieldMouse` (Opossum's) | S2, x 38.6–41.6 | under the water tower; bites |
| Crow | `Crow` (Bear's) | S4, x 63.0–66.8 | guards the way home; wings up, pecks |

The animals are painted by `Tools/animals` (see `Docs/img/animals.png`) in the levels' look: soft
round shapes, an inked outline heavier underneath, one soft shade and a faint grain
(`Tools/animals/brush.py`). Each has its walk, attack, hurt and death frames, played by its own
Animator. `ToasterAI` plays the attack as the wind-up
starts, so the strike lands with the hit; `HitFeedback` plays the flinch on every hit, and
`EnemyDeath` plays it keeling over onto its back (the body stays shown, under the burst). Each
prefab keeps the fight of the placeholder it replaced - health, damage, speeds and timing - with
its collider fitted to the drawn body and its reach moved out by as much as the body is wider.

- **Spawn** on the crate by the hedge, where a death in S0 puts the Pepper back; the way in plays
  once, as the scene starts. **CP1** at the end of the orchard, **CP2** after the field
  mouse, **CP3** on the shed roof.
- **The ditch** is not death: −20 HP and back to the nearer marker, before or after it.
- **Camera bounds:** x −5 → 72, y −1.8 → 7.0.
- **Camera reveal at CP3:** a second Cinemachine camera (orthographic size 4.0 against 2) with the
  Pepper left of centre, switched on while the Pepper stands at the shed roof's right end.

## 9. Building the scene

The field is in `Assets/Scenes/Lvl3.unity`:

```bash
python3 Tools/level3/draw_art.py
```

```bash
python3 Tools/level3/build_scene.py
```

As with the street, the first build made the scene from the kitchen's: the same camera rig, Player,
HUD, Audio, Enemies group and ambient dust, with everything of the kitchen's own taken out. After
that the scene is the team's: a run rewrites only the `Field` hierarchy, the animals with their patrol
points and the Player's sprite stand-in, and leaves anything added in the editor alone. It also moves
the Player, PlayerSpawn, the camera bounds and the cameras' starting place, tints the global light,
and points the `AudioManager`'s quest-item sound at the field's seed counter.

The `AudioManager`'s clips and the HUD are still the kitchen's copies, as in the street (see the
street document, section 9).

### Art

`Tools/level3/draw_art.py` draws the field's 43 pictures into `Assets/Art/Field` (`Field`, `Sky`,
`Props`, `Hay`, `Hazards`, `Home`), at 256 px per unit for props, 128 for the ground, the tree and the
shed, 64 for things far away and the sky. Everything is compressed on import.

| Group | Pictures |
|---|---|
| Sky | the late sunset with its stars (a tile), the sun and the moon in their glows, the hills (a tile), the farmhouse, the rows of pepper plants (a tile) |
| Field | soil, the grass along its top, the hedge, a firefly, a plain white square for tinting |
| Props | the fallen crate, the stone wall, the stump, a branch (a tile), the apple tree's trunk and crown, the stepping stone, the valve box, the water tower and its deck |
| Hay | three bale stacks, the haystack, the tool shed, the hive, its post, the clover |
| Hazards | the apple, falling, bruised; the bees gathering and their stream; the ditch's water; the sprinkler, its sputter and its jet |
| Home | the scarecrow, the mother plant, the soft soil, a sprout |

To repaint a picture by hand, as in the kitchen: draw over the PNG at the same size and delete its
function from `draw_art.py`.

### Audio hooks (for Damian)

The field's sounds have their own slots on the `AudioManager` (header **Field**). Like the
kitchen's, they fade with the distance from the camera.

| Slot | Plays when | Wired from |
|---|---|---|
| Apple Wobble / Apple Fall | the stalk creaks, then the apple drops | each apple's `wobble` and `fall` phases |
| Bees Gather / Bees Swarm | the hive's hum rises, then the stream pours down | the bees' `gather` and `swarm` phases |
| Sprinkler Sputter / Sprinkler Jet | the head spits, then the jet | the sprinkler's `Launcher` (`onWarning`, `onBurst`) |
| Fall In Water | the Pepper falls in the ditch | the ditch's `KillZone` (`onFellIn`) |
| Sprout | the sprouts come up | `LevelExit` (`onSprouted`) |
| Level Complete | the Pepper reaches the soft soil | `LevelExit` (`onExitStarted`) |

`LevelEntrance` has `onStarted`, `onLanded` and `onFinished` for the way in, empty for now: the
truck's engine pulling away goes in `onStarted`.

The field's ambience (crickets, a far-off tractor, wind in the crop) goes in the Lvl3
`AudioManager`'s Ambience slot, which today still holds the kitchen's.

## 10. Verification

`python3 Tools/level3/check.py` walks the model Pepper through every move the route needs, with the
tuning read from the Player in Lvl3. Current result: **every required move lands.**

| Move | Result |
|---|---|
| Crate → ground; ground → stone wall → ground | lands |
| Ground → stump → low branch (+1.0) | grabs, climbs |
| A jump under the low branch | clears it |
| Low branch → high branch (+0.8) | grabs, climbs |
| High branch → top branch, optional; a standing jump under the top branch clears it | lands |
| Bank → stepping stone → far bank, stopping and without stopping | lands |
| Ground → valve box | lands |
| Sprinkler → tower deck, from the head's left edge, middle and right edge | lands, no bump on the deck's underside |
| Valve box → deck without the jet | **fails, as it should** |
| Bales 1 → 2 → 3, +0.85 each | lands |
| Bale 3 → haystack, ledge grab (+1.10) | grabs, climbs |
| Haystack → shed roof (gap 1.6) | lands |
| Out of the gap behind the hay, pressing on contact / 0.25 s late | 2 kicks each |
| Shed roof → ground → the rise (+0.6) | lands |
| Walk past each timed hazard between strikes | apples 0.18 s of 2.3 s, bees 0.21 s of 3.0 s |
| Dash through the bees' stream | 191 ms to start the dash (at least 120 required) |
| Camera reveal from the shed roof | shows the crow and the plant, keeps the Pepper 1.42 off the edge, fits the field's height (8.0 of 8.8) |
| The sky fills every view / the hills span every view | 0.40 / 22.42 to spare |
| The hills' foot stays behind the pepper plants | 0.60 to spare |
| The sun behind the mother plant, seen from the way home | x 70.6, its centre 0.35 under the far hills' crest |
| The moon over the hills, seen from the crate | 0.07 over their crest, 0.35 under the top of the view |
| The sun comes into view; the moon goes out of it | from x 57.2, whole 8.5 later; gone by x 15.2 |
| The Pepper starts hidden in the crate, peeks over its rim, lands on it | 0.46 under, 0.14 over |
| The truck's wheels stay behind the pepper plants; it drives out behind the hedge | 0.03 to spare; ends at x −5.2 |

## 11. Open questions

1. ~~**The animals:** a beetle, a field mouse and a crow are placeholders (Bettle, Opossum, Bear) for
   now. Who draws them?~~ Drawn (`Tools/animals`), with walk, attack, hurt and death frames. Gabi
   and Maryś can paint over the frames at the same size (`Assets/Art/Animals/<Animal>/Frames`).
2. **The end of the demo:** the way home ends the demo. The fade and the end card on `LevelExit` are
   UI and come from the Figma designs; until they exist the demo ends on the Pepper settling into the
   soil, with the sprouts beside it.
3. **Which seeds:** the field has its own three seeds, planted at the mother plant. The kitchen's
   three are planted in its flowerpot. Should the kitchen's seeds carry over instead, so there is one
   seed quest across the demo? See the kitchen document's open question 10. The gems already carry
   over from the street (`RunProgress`), and the Pepper starts the field at full health.
4. **The camera:** the field is open, like the street. The same question as there: the kitchen's
   close camera, or a little further back (orthographic size 2.4)?
