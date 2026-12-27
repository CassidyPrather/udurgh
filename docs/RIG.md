# Words that make things answer

A part or a spot in a room script can carry any of these. `Assets/Udurgh/Core/Editor/RoomRig.cs` turns them into
behaviour, and [`scripts/check-rooms.py`](../scripts/check-rooms.py) reads that file to refuse a word that is not there.

```python
r.part("lamp", at, swing=dict(limit=20), lamp=dict(bulb="bulb_warm", light=dict(colour="#ffd2a0", power=5)))
r.spot("sender", at, tags=["Hot"], radius=.3)
```

Several words on one part all work. Names of other parts are strings. Where a word listens for touch it also
takes the [touch settings](#touch-settings).

## On a part

| Word | What it does | Settings (default) |
| --- | --- | --- |
| `touch` | Sound and burst when anything reaches it | touch settings |
| `swing` | Sways when pushed, and in wind | `stiffness` (30), `damping` (1.6), `push` (60), `limit` degrees (40), `stands`: pivot at the bottom, like a reed |
| `idle` | Moves by itself, for ever | `spin` degrees a second, `bob` metres, `rock` degrees, `period` (4), `offset` |
| `lamp` | Touch or click to switch. A hard knock makes it flicker, water makes it fizz | `bulb`: the material that glows, `light`: a [glow](#lights), `also`: other parts that glow with it, `off`: starts off, `notap`: only knocks, `dry`: no sparks |
| `flash` | Lights up where touched, then fades | `colour`, `power` (3), `fade` seconds (1.2), `slot`: which material |
| `water` | Ripples, splashes, and is wet to others | `deep` (0.3), `rain` drops a second, `send`: tags (Water, Wet) |
| `shatter` | Cracks, breaks, and mends | `cracked`, `broken`: parts to show instead, `count` of shards, `blow`: how hard a hit breaks it (3.2), `mends` seconds (45), `open`: never blocks the way |
| `edible` | Pick up, bring to your face | `stages`: parts, one for each bite, `returns` seconds (30), `drink`: clinks with other drinks and refills from water, `hot`, `cold`, `name`, `crumbs`: a burst |
| `grab` | Pick up and throw | `name`, `mass` (0.4), `home_after`: seconds alone before it goes back (120), `free`: falls from the start, not only once taken, `floats`, `tags_out` and `tip` and `radius`: what it touches others as, `point=[x,y,z]`: flies that way first, and sticks, `use`: what the Use button does, in a few words |
| `grab: pour` | Tip it and it runs | `pour=dict(lip=[x,y,z], colour, tags)`; tags are Water, Wet, Hot unless you say |
| `trace` | Keeps marks. Desktop players click and draw | `regrow` seconds to fade (45), `pixels` (512), `chalk`: chalk marks, water wipes, `feet`: ground that remembers steps, with `size` and `at_local` of the walkable patch. Needs the material `fogged` or `chalk`, or two colours in the material's `trace` |
| `bloom` | Opens when touched, shuts later | `petals`: parts, `heart`: a part, `shut`, `open` degrees (70), `opens` seconds (1.6), `stays` seconds (7) |
| `toggle` | Click to show some parts and hide others | `shows`, `hides`, `on`: starts on, `everyone`: synced, `text`, `sound` |
| `screen` | Shows whatever the picture house is playing | `light`: a glow that goes with it. Use a flat card |
| `home` | Click to arrive here from now on | `yaw`, `lit`: a part shown while it is yours. `furniture.home_mat(r, at)` makes one |
| `press` | Click, and something elsewhere is told | `message`, `text`, `sound`, `handle`: how wide the place to click is. Whoever is told is wired up in the editor code |
| `hole` | Click to be on the far side of the other hole with the same `way`, wherever that is. A `way` has two ends. With `size` it is a painting: a flat part facing +z with a `shader="Painting"` material, that ripples, and can be walked or jumped into | `way`, `yaw`: which way it faces, `out`: how far from it people land (1), `text`, `size`: width and height, `down`: how far its middle is above the floor. `furniture.mouse_hole(r, way, at, yaw)` makes one for the foot of a wall |
| `clock` | Tells the time where each person really is | `hour`, `minute`, `second`: parts that point at twelve, `turned`, `loose`, with this one as `parent` |
| `dimmer` | Click to turn the whole room down a step, baked light and all, for everybody. Only in a room without a door: the shaders dim all they draw | `levels` ([1, .3, .08]), `knob`: a part to turn, `turn`: degrees a step, `text`, `sound`. Lamps in view want `dims=True` on their material |
| `carry_home` | Arrive wherever each person last put it down. The world has one, in the commons | `furniture.carried_mat(r, at)` makes it |
| `seat` | Sit. A seat never moves, and holds what it is in still while anybody sits there | `at_local`, `yaw`, `lie`, `text` |
| `mirror` | A mirror each person switches on for themselves | `size`, `round`: an oval that wide and high, `hides`, `lurks`: something stands behind you, in the mirror only |
| `board_game` | Chess or draughts, on a part that has every piece where it starts. Click a piece, then a square, or pinch it and carry it. The bell sets them out again, or takes that back | `game`: chess or draughts, `cell`, `beside`: where each piece lies once taken, `dot`, `turn`, `bell` |
| `pool` | Balls that roll, on a part that has all sixteen as `PoolRules` racks them. The part starts at the middle of the cloth | `cues`: parts with `grab`, `length` of a cue, `triangle`: `at` and `size` of what racks them again |
| `darts` | Keeps the score, on a part that has six drums of numbers, a marker and a ring to aim with | `board`, `darts`: parts with `grab`, `drums`, `turn`, `ring`, `face`, `rows`, `rack`: `at` and `size` |
| `claw` | A claw machine's works. Its grip depends on the aim, never on luck | `bridge`, `trolley`, `rod`, `head`, `fingers`, `prongs`: where they are hinged, `prizes`: parts with `grab`, `stick`, `button`, `deck`, `flap`, `drop` |
| `collector` | Comes for whoever takes a prize through the claw machine's glass, and only while they are not looking. The part stands on its feet, facing +z, and is hidden until then | `bench`: `at` and `yaw` of where it leaves people |
| `launcher` | Pick up, aim, shoot. Its pins stay where they land for a while. The part's origin is where the hand closes, +z the way it shoots | `muzzle`: where the point of a loaded pin is, `ready`: the part that is that pin, `pin`: a loose one to copy, its point at its origin and its length back along -z |
| `comfort` | A switch for how the world treats whoever turns it, kept for them from visit to visit. `which`: 0 solid furniture, 1 seats, 2 how loud rooms are, 3 open doors. Furniture is off until somebody turns it on: people pass through, things still land on it. What always stays solid is the list `Stays` in `WorldTools.cs` | `from`, `step`: degrees about z, `words`: one to a place |
| `guest` | Eats what it is offered. See the Honda | `mouth`, `needle`, `courses` (8) |
| `shy` | Ajar until looked at | `ajar`, `clip`, `light`, `mark`: where looking counts, `nerve`: seconds before it dares again |

The games split their part into its pieces by which given place each is nearest to, so keep those places apart. Their
rules are plain C# in `Core/Rules`, which `scripts/test.sh` tries without Unity.

These change how a part is built and do nothing by themselves:

| Word | |
| --- | --- |
| `solid=True` | People and things bump into it |
| `loose=True` | Not lightmapped. For anything small, see-through or moving |
| `turned=True` | Keeps its rotation as a rotation |
| `lm=0.3` | Size in the lightmap. Less for what nobody looks at closely. 0 for leaves and grass, which go black in it, for lumpy soft things, which show seams, and for long strips under 3 cm wide, which it fills with nonsense: they take the light of the air around them, and still cast shadows |
| `porch=True` | Stands outside the door, in the commons |
| `thin=True` | Never hides what is behind it from the renderer |

## At a spot

`r.spot(kind, at, rot, name=…, settings)`

| Kind | What it is | Settings |
| --- | --- | --- |
| `spawn` | Where people arrive. `r.spawn(at, yaw)` | |
| `touch` | An unseen thing that answers | touch settings |
| `sender` | Tells others it is hot, wet, windy | `tags`, `radius` or `size` |
| `sound` | A loop | `clip`: from `Shared/Audio`, or `Id/name` from the room's own `Audio/` (name it `loop_…`), `volume` (0.4), `reach` metres (12), `near` (1.5), `pitch` |
| `bits` | Something in the air: rain, snow, embers, motes, leaves, petals, bubbles, fireflies, stars, steam | `of`, `size` of the box, `rate`, `colour` |
| `flame` | A flame. Fire lights it; water, wind and cold put it out | `size`, `light`, `out`: starts unlit, `relights` after seconds, `nouse` |
| `glow` | A [light](#lights) with no switch | as below |
| `seat`, `mirror` | As on a part | `on`: the part that a seat is in, if it swings or bobs |
| `probe` | What shiny things reflect. One to a room is enough | `size`, `open`: outdoors |
| `bunny` | Somewhere the quantum bunny may be when nobody is looking. The first in a room counts | |
| `pictures` | A wall for photographs from [`Assets/Udurgh/Pictures`](../Assets/Udurgh/Pictures/README.md) | `size` of the wall. Walls fill in order of `name` |
| `controls` | The video player's buttons | `width` |
| `board`, `way` | The board that takes requests, and where the portal beside it stands. The world has one of each, in the commons. `Boards.cs` puts the words on it; [server/README.md](../server/README.md) has the rest | |
| `directory` | The board that says who lives where. The world has one, in the commons, and `Residents.cs` fills it from every `room.json` | |
| `arcade` | An arcade machine that plays, at the middle of its deck | `game`: 0 to 4, as in `ArcadeRules`, `stick`, `night`: the colour behind the game, `glass`: `at`, `tilt`, `size` and `bow` of the tube, and touch settings |
| `cabbage` | A winter cabbage's crossing | `to`, `degree` 3 to 5, `period`, `crossing` |

## Touch settings

| | |
| --- | --- |
| `sounds` | Names in `Shared/Audio`, one picked each time |
| `volume` (0.7), `reach` (8), `pitch` (0.07) | How loud, how many metres away, how much it varies |
| `burst`, `count` (8), `burstcolour` | shards, drops, stream, sparks, dust, leaves, petals, crumbs, smoke, notes, bubbles, stars, snow |
| `cooldown` (0.1) | Seconds before it answers again |
| `tags` | What it hears. Hands, feet, heads, weapons and thrown things unless you say |
| `radius`, or `size` with `at_local`, `margin` | Where it listens. The part's own bounds unless you say. No wider than 3 m |

## Lights

| | At run time | Settings |
| --- | --- | --- |
| `r.light(at, colour, power, reach)` | Free: baked into the room | `kind` point, spot or area, `rot`, `size`, `angle`, `bulb` |
| A `glow`, or `light=dict(...)` in a word | Cheap, and can change | `colour`, `power`, `reach`, `bulb`, `at` |

A lamp usually wants both: the glow for its own switch, and a baked light so that the room is right.

## A new word

Add a `case` to `Dress` or `Spot` in `RoomRig.cs`, a behaviour in `Core/Scripts` if there is not one that
fits, and a line here. Every room can then use it, so it goes in its own pull request.
