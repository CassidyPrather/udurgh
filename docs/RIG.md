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
| `grab` | Pick up and throw | `name`, `mass` (0.4), `home_after`: seconds alone before it goes back (120), `free`: falls from the start, not only once taken, `floats`, `tags_out` and `tip` and `radius`: what it touches others as, `point=[x,y,z]`: flies that way first, and sticks |
| `grab: pour` | Tip it and it runs | `pour=dict(lip=[x,y,z], colour, tags)`; tags are Water, Wet, Hot unless you say |
| `trace` | Keeps marks. Desktop players click and draw | `regrow` seconds to fade (45), `pixels` (512), `chalk`: chalk marks, water wipes, `feet`: ground that remembers steps, with `size` and `at_local` of the walkable patch. Needs the material `fogged` or `chalk`, or two colours in the material's `trace` |
| `bloom` | Opens when touched, shuts later | `petals`: parts, `heart`: a part, `shut`, `open` degrees (70), `opens` seconds (1.6), `stays` seconds (7) |
| `toggle` | Click to show some parts and hide others | `shows`, `hides`, `on`: starts on, `everyone`: synced, `text`, `sound` |
| `screen` | Shows whatever the picture house is playing | `light`: a glow that goes with it. Use a flat card |
| `home` | Click to arrive here from now on | `yaw`, `lit`: a part shown while it is yours. `furniture.home_mat(r, at)` makes one |
| `seat` | Sit | `at_local`, `yaw`, `lie`, `text` |
| `mirror` | A mirror each person switches on for themselves | `size`, `hides` |
| `guest` | Eats what it is offered. See the Honda | `mouth`, `needle`, `courses` (8) |
| `shy` | Ajar until looked at | `ajar`, `clip`, `light`, `mark`: where looking counts, `nerve`: seconds before it dares again |

These change how a part is built and do nothing by themselves:

| Word | |
| --- | --- |
| `solid=True` | People and things bump into it |
| `loose=True` | Not lightmapped. For anything small, see-through or moving |
| `turned=True` | Keeps its rotation as a rotation |
| `lm=0.3` | Size in the lightmap. Less for what nobody looks at closely. 0 for leaves and grass, which go black in it, and for lumpy soft things, which show seams: they take the light of the air around them, and still cast shadows |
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
| `seat`, `mirror` | As on a part | |
| `probe` | What shiny things reflect. One to a room is enough | `size`, `open`: outdoors |
| `bunny` | Somewhere the quantum bunny may be when nobody is looking | |
| `pictures` | A wall for photographs from [`Assets/Udurgh/Pictures`](../Assets/Udurgh/Pictures/README.md) | `size` of the wall. Walls fill in order of `name` |
| `controls` | The video player's buttons | `width` |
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
