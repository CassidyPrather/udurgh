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
| `idle` | Moves by itself, for ever | `spin` degrees a second, about y or as three numbers, `bob` metres, `rock` degrees, `period` (4), `offset` |
| `lamp` | Touch or click to switch. A knock makes it flicker, water makes it fizz, and a real blow or anything sharp breaks it: dark until [put back](#breaking-burning-freezing) | `bulb`: the material that glows, `light`: a [glow](#lights), `also`: other parts that glow with it, `off`: starts off, `notap`: only knocks, `dry`: no sparks, `tough`: cannot be broken, `blow`: metres a second at which a bare hand breaks it (it does not) |
| `hinge` | Click it, or touch the edge that swings, and it opens or shuts for everybody. The part's origin is on its hinges. `turned`, `loose`; parts that have it as `parent` go along | `open` degrees (75; less than 0 for the other way), `axis`: x, y or z (y), or for a drawer `slide`: metres it comes out, `[x, y, z]`, `seconds` (0.7), `text`, `sound`, `shuts`: its sound when it is shut |
| `flash` | Lights up where touched, then fades | `colour`, `power` (3), `fade` seconds (1.2), `slot`: which material |
| `water` | Ripples, splashes, and is wet to others. Where it is wider than 6 m, only round whoever is there and what they hold | `deep` (0.3), `rain` drops a second, `send`: tags (Water, Wet) |
| `shatter` | [Cracks, breaks](#breaking-burning-freezing), and mends | `of`: glass, china, wood, plaster or ice (glass), `cracked`, `broken`: parts to show instead, `count` of shards, `blow`: metres a second at which a bare hand breaks it (it does not; 3.2 is a real slap), `mends` seconds (600; 0 for never by itself), `open`: never blocks the way, `guards`: a part with `grab` behind it, which cannot be taken until it is broken, `key`: a part on a `tether` whose Use button breaks it. What has only cracked gives way to people as well, if they mean it |
| `burn` | [Catches fire](#breaking-burning-freezing) and leaves ash | `takes` seconds (14), `burnt`: the part that is left, `also`: parts that go with it, `flame`: how high, against what suits its size (1), `damp`: seconds that water keeps it from catching (60), `returns` seconds (0: when somebody asks), `size`, `at_local`: where it catches, if not all over (6 m at most) |
| `freeze` | On a part with `water`: Cold makes it ice, Fire or Hot water again | `ice`: the part to show, `solid` if it is to be walked on, `thaws` seconds (120) |
| `claws` | Cloth that shows where it has been scratched, by a hand drawn over it or a click, until it mends | `marks`: up to 31 loose parts that lie on it with it as `parent`, hidden until then, `mends` seconds after the last (900), `sounds`, `text`, `size` and `at_local`: where hands count |
| `edible` | Pick up, bring to your face | `stages`: parts, one for each bite and what is left (without them it is gone in one bite), `returns` seconds (30), `drink`: clinks with other drinks and refills from water, `hot`, `cold`, `name`, `crumbs`: a burst |
| `grab` | Pick up and throw | `name`, `mass` (0.4), `home_after`: seconds alone before it goes back (120), `free`: falls from the start, not only once taken, and a hand that sweeps past takes it along, `floats`, `tags_out` and `tip` and `radius`: what it touches others as, `point=[x,y,z]`: flies that way first, and sticks, `lands`: what it sounds like when it falls (wood, glass, china, metal, soft, heavy, paper, ball, bell or nothing; guessed from `sounds` and `mass`), `use`: what the Use button does, in a few words |
| `grab: pour` | Tip it and it runs | `pour=dict(lip=[x,y,z], colour, tags)`; tags are Water, Wet, Hot unless you say |
| `cook` | On something with `grab`, written before this. Held over whatever says `Fire` it sizzles, then it is done, then burnt | `done`, `burnt`: the other looks, as parts with the same origin and `loose`, `takes` seconds (12), `burns`: seconds more until it is burnt (25), `returns`: seconds until it is raw again (45), `sound` (loop_fry), `edible`: a head or the Use button eats it |
| `trace` | Keeps marks. Desktop players click and draw | `regrow` seconds to fade (45), `pixels` (512), `chalk`: chalk marks, water wipes, `feet`: ground that remembers steps, with `size` and `at_local` of the walkable patch. Needs the material `fogged` or `chalk`, or two colours in the material's `trace` |
| `bloom` | Opens when touched, shuts later | `petals`: parts, `heart`: a part, `shut`, `open` degrees (70), `opens` seconds (1.6), `stays` seconds (7) |
| `toggle` | Click to show some parts and hide others | `shows`, `hides`, `on`: starts on, `everyone`: synced, `text`, `sound` |
| `screen` | Shows whatever the picture house is playing | `light`: a glow that goes with it. Use a flat card |
| `home` | Click to arrive here from now on | `yaw`, `lit`: a part shown while it is yours. `furniture.home_mat(r, at)` makes one |
| `press` | Click, and something elsewhere is told | `message`, `text`, `sound`, `handle`: how wide the place to click is. Whoever is told is wired up in the editor code |
| `hole` | Click to be on the far side of the other hole with the same `way`, wherever that is. A `way` has two ends. With `size` it is a painting: a flat part facing +z with a `shader="Painting"` material, that ripples, and is walked or jumped into, not clicked | `way`, `yaw`: which way it faces, `out`: how far from it people land (1), `text`, `size`: width and height, `down`: how far its middle is above the floor. `furniture.mouse_hole(r, way, at, yaw)` makes one for the foot of a wall |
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
| `tether` | Keeps a part that has `grab` on a chain | `at`: where the chain starts and `eye`: where it ends, both in the part's own space, `length` (0.6), `link`: a part that is one link, standing upright, `pitch`: from one link to the next (0.022) |
| `bow` | Pick up, hold to draw, let go to shoot a beam of light. It hits as something blunt does, goes through glass, and now and then leaves a small fire. The part's origin is where the hand closes, +z the way it shoots | `tips`: both ends of the string, `rest`: its middle when nobody pulls it, `muzzle`: where the light starts, `arrow`: a loose part that is there while it is drawn, its nock at its origin, `pull` metres |
| `comfort` | A switch for how the world treats whoever turns it, kept for them from visit to visit. `which`: 0 solid furniture, 1 seats, 2 how loud rooms are, 3 open doors, 4 whether they arrive on the doorstep first. Furniture is off until somebody turns it on: people pass through, things still land on it. What always stays solid is the list `Stays` in `WorldTools.cs` | `from`, `step`: degrees about z, `words`: one to a place |
| `whereabouts` | A map's marks: each is shown while somebody is there. It never says who, and a bolted room looks empty | `marks`: a part for each door (`L1-01`), for each room without one by its folder's name, and for the commons' floors (`G`, `L1`, `L2`) |
| `guest` | Eats what it is offered. See the Honda | `mouth`, `needle`, `courses` (8) |
| `shy` | Ajar until looked at | `ajar`, `clip`, `light`, `mark`: where looking counts, `nerve`: seconds before it dares again |

The games split their part into its pieces by which given place each is nearest to, so keep those places apart. Their
rules are plain C# in `Core/Rules`, which `scripts/test.sh` tries without Unity.

## Breaking, burning, freezing

What touches a thing says what it is, in VRChat's standard tags, and so do things in the world: `grab=dict(tags_out=[...])`.

| To be | `tags_out` | It |
| --- | --- | --- |
| blunt | `Weapon`, `Damage`, `DamageBlunt` | takes a pane out in one go. A bare hand does not, unless the thing says `blow` |
| sharp | `Weapon`, `Damage`, `DamageSharp`, and `Projectile` if it is thrown | cracks it, and takes it out the second time |
| on fire | `Fire`, `Hot` | lights what burns and thaws what is frozen. `Hot` alone lights only candles |
| wet | `Water`, `Wet` | puts fires out, and what it wets does not catch until it is dry |
| cold | `Cold`, `Freezer` | freezes water |

- A part with both `grab` and `shatter` breaks where it lands. Its `broken` part is laid on the floor there, so it lies flat with
  its origin on the floor. It has no `cracked`.
- `furniture.ash(r, at, across, seed)` makes a heap of ash and gives its name: `burn=dict(burnt=furniture.ash(r, (1, 0, 3), .4))`. What
  burns takes the seats in it along, and what it touches catches too.
- Everything broken, burnt, frozen or carried off is put back by the button in the hall: a `press` with the message `_Restore`. The small
  one under a room's bolt does the same for that room alone. `Bolts.cs` hangs those.
- Glass that something sharp has cracked breaks for people too, but not by accident: `Blows.cs` wants a run at it, or a hand that goes into
  it fast and straight for longer than a twitch.
- The windows of the galleries are one synced script for all of them, `Panes.cs`. The commons lists them under `r.rig["panes"]`: where
  each is, and which `hinge` it swings with.

These change how a part is built and do nothing by themselves:

| Word | |
| --- | --- |
| `solid=True` | People and things bump into it |
| `loose=True` | Not lightmapped. For anything small, see-through or moving |
| `turned=True` | Keeps its rotation as a rotation |
| `lm=0.3` | Size in the lightmap. Less for what nobody looks at closely. 0 for leaves and grass, which go black in it, for lumpy soft things, which show seams, for long strips under 3 cm wide, which it fills with nonsense, and for rows of books and other small things, which are thinner than a point of it (7 cm) and come out black: they take the light of the air around them, and still cast shadows |
| `porch=True` | Stands outside the door, in the commons |

## At a spot

`r.spot(kind, at, rot, name=…, settings)`

| Kind | What it is | Settings |
| --- | --- | --- |
| `spawn` | Where people arrive. `r.spawn(at, yaw)` | |
| `touch` | An unseen thing that answers | touch settings |
| `sender` | Tells others it is hot, wet, windy | `tags`, `radius` or `size` |
| `sound` | A loop | `clip`: from `Shared/Audio`, or `Id/name` from the room's own `Audio/` (name it `loop_…`), `volume` (0.4), `reach` metres (12), `near` (1.5), `pitch` |
| `bits` | Something in the air: rain, snow, embers, motes, leaves, petals, bubbles, fireflies, stars, steam, smoke | `of`, `size` of the box, `rate`, `colour` |
| `flame` | A flame. Fire lights it; water, wind and cold put it out | `size`, `light`, `out`: starts unlit, `relights` after seconds, `nouse` |
| `glow` | A [light](#lights) with no switch | as below |
| `seat`, `mirror` | As on a part | `on`: the part that a seat is in, if it swings or bobs |
| `probe` | What shiny things reflect. One to a room is enough | `size`, `open`: outdoors |
| `bunny` | Somewhere the quantum bunny may be when nobody is looking. The first in a room counts | |
| `art` | A place for a photograph or a painting. The world fetches what hangs there from a server: [server/README.md](../server/README.md#what-hangs-on-the-walls). `at` is the middle of the picture, on the wall, and +z comes out of it | `name`, unlike any other in the room, `size`: how wide and high it may be, in metres. It gets a frame in the shape of the picture, and until there is one nothing is there. `framed=False` if the room has a picture and a frame there already: another is laid over it. Then `title` and `by` say what the room's own is. `wall 1 a`, `wall 1 b`…: a big room's places are fetched a wall at a time |
| `tops` | Spinning tops in a bowl. Its place is the bowl's lowest | `tops`: parts, each with its point at its origin, where they wait, `cords`: a part to pull for each, along its z, `profile`: the bowl as [metres from the middle, height], `wide`: how far from its middle a top reaches |
| `jam` | An instrument. Click it and it plays its part of a song, in time with every other that plays. Strike it by hand and it sounds what the song is at, or the key that was hit | `sounds`: names, `tune`: [beat, sound, loudness] each, with keys a number of semitones for the sound, `tempo`, `beats` until it repeats, `rounds` for one click, `size`: where to click, `hand`: touch settings of where it is struck, `chords`: a sound for each bar, for hands, `on`: the part it goes with, `voice_at`: where it is heard from, `voices`: how many notes at once, `keys`: `low`: the middle of the lowest white key, `wide`, `whites`, `lit`: parts to lay on keys that sound |
| `controls` | The video player's buttons | `width` |
| `board`, `hop_board`, `way` | The board that takes wishes for this world, the desk that takes worlds to visit, and where the portal to those stands. The world has one of each, in the commons. `Boards.cs` puts the words on it; [server/README.md](../server/README.md) has the rest | |
| `portal` | A VRChat portal to another world, always open. It stands on the floor and is about a metre wide and two high | `world`: its id |
| `wormhole` | A ball in the air with another room in it, and the way there: people walk into it from any side and are out of the other one with the same `way`. A `way` has two ends. Its place is the middle of the ball, and its `yaw` the way people mostly come out. It comes to the eye level of whoever is near. Each shows what is round the other, photographed at a bake: nothing should move within 3 m of it. See `Wormhole.cs` | `way`, `radius` (1), `over`: how far its middle is above the floor (1.5), `sound` |
| `directory` | The board that says who lives where. The world has one, in the commons, and `Residents.cs` fills it from every `room.json` | |
| `departures`, `homeworld`, `licence` | The worlds that are waiting; how to make this one home; what the licence is. In the commons, and `Boards.cs` writes them | `areas`: where the words go |
| `lock` | Where the bolt of a room without a door is. Rooms with one have it to the right of the way out, 1.2 m up: keep that wall clear, or say with this where it is to be instead | |
| `arcade` | An arcade machine that plays, at the middle of its deck | `game`: 0 to 4, as in `ArcadeRules`, `stick`, `night`: the colour behind the game, `glass`: `at`, `tilt`, `size` and `bow` of the tube, and touch settings |
| `cabbage` | A winter cabbage's crossing | `to`, `degree` 3 to 5, `period`, `crossing` |

## Touch settings

| | |
| --- | --- |
| `sounds` | Names in `Shared/Audio`, one picked each time |
| `volume` (0.7), `reach` (8), `pitch` (0.07) | How loud, how many metres away, how much it varies |
| `burst`, `count` (8), `burstcolour` | shards, splinters, drops, stream, sparks, dust, leaves, petals, crumbs, smoke, notes, bubbles, stars, snow |
| `cooldown` (0.1) | Seconds before it answers again |
| `tags` | What it hears. Hands, feet, heads, weapons and thrown things unless you say |
| `radius`, or `size` with `at_local`, `margin` | Where it listens. The part's own bounds unless you say. No more than 6 m along any side: VRChat listens only in the middle 6 m of anything wider, and says nothing |

## Lights

| | At run time | Settings |
| --- | --- | --- |
| `r.light(at, colour, power, reach)` | Free: baked into the room | `kind` point, spot or area, `rot`, `size`, `angle`, `bulb` |
| A `glow`, or `light=dict(...)` in a word | Cheap, and can change | `colour`, `power`, `reach`, `bulb`, `at` |

A lamp usually wants both: the glow for its own switch, and a baked light so that the room is right.

## A new word

Add a `case` to `Dress` or `Spot` in `RoomRig.cs`, a behaviour in `Core/Scripts` if there is not one that
fits, and a line here. Every room can then use it, so it goes in its own pull request.
