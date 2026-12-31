# Making a room

A room is a folder, `Assets/Udurgh/Rooms/<Id>/`, with a `room.json`:

```json
{
  "title": "I just like rain",
  "by": "Milane",
  "door": "L1-07",
  "about": "A porch, a tin roof, a pond, and rain on all of them."
}
```

Pick a door nobody has: `scripts/check-rooms.py` complains if it is taken. L2-01 to L2-12 are free, but for L2-04,
L2-05, L2-06 and L2-08. Take L2-09 last; somebody is rehearsing in there.

A room can do without a door if there are holes that lead to it, as there are to the one in the walls. Leave `door` out of
`room.json`, put `r.rig["doorless"] = True` in the script, and give it a [`hole`](RIG.md) for every way in: a mouse hole, or a painting
to jump into.

Every room can be bolted from inside, and then nobody else gets in, sees in or hears what goes on: see
[`Locks.cs`](../Assets/Udurgh/Core/Scripts/Locks.cs). A room without a door is bolted along with any room
that has a hole into it: it is that room's cellar. The bolt is put by the door for you. Keep the wall to the right of the way
out clear between 1 and 1.4 m up, and in a room without a door say where it goes with the spot [`lock`](RIG.md).

One room is nobody's: the doorstep, where people who have asked for it arrive alone, see to their avatar and then come in.
Its `room.json` says `"private": true`, and everybody has their own of it, so nothing in it can be baked.

## From a script

Needs [uv](https://docs.astral.sh/uv/) or Blender 5.0. No Unity, so it works in a cloud session and on a Mac.

```bash
cp Art/rooms/_Vacant.py Art/rooms/MyRoom.py      # then change the id on its Room(...) line
scripts/room.sh MyRoom --look                    # builds it, and renders dist/look/MyRoom.jpg
```

Metres, measured from the middle of the doorway at floor height: `+x` right as you walk in, `+y` up, `+z` further in.

```python
r = Room("MyRoom", seed=3)
shell(r, plan, height, "ivory", "parquet", "ivory")     # walls round a plan, floor, ceiling
r.doorframe("walnut", "brass")

table = r.part("table", (1, 0, 3), (0, 20, 0), solid=True)      # one part is one object
table.box((1.2, .05, .7), (0, .74, 0), "walnut")
table.prop("furniture-bits/book_set", (0.2, .77, 0))            # from the CC0 library
table.prop("Assets/Udurgh/Rooms/MyRoom/Models/spoon.glb", (0, .77, 0), fit=.3)

bell = r.part("bell", (1.3, .77, 3.1), touch=dict(sounds=["ding"]))   # words make it answer: docs/RIG.md
bell.lathe([(.05, 0), (.045, .03), (0, .05)], (0, 0, 0), "brass")

r.light((0, 2.4, 3), "#ffd2a0", power=3, reach=7)       # baked
r.spawn((0, 0, 1.3))
r.air(ambient="#8f8a80", bounds=((0, 1.8, 3), (7, 4, 7)))
r.save()
```

- Shapes are the methods of `Part` in [`Art/lib/kit.py`](../Art/lib/kit.py). Whole pieces of furniture are in
  `furniture.py`, walls and windows in `shell.py`, plants in `flora.py`. Other rooms are the best examples.
- `scripts/room.sh MyRoom --faults` lists pieces that touch nothing, faces that flicker and faces that are inside out.
  In Unity, **Udurgh > Checks > Look for surfaces that flicker** goes through the whole world as people see it and
  names the two parts. Its pictures are in `dist/flicker`.
  `--look --part kettle`, `--look --view 0,1.6,2:1,1,4` and `--look --parts` look closer. Nothing is done until you
  have looked at every part.
- A face is drawn from its front only. The kit closes the ends of open shapes and lines what can be looked into, so a cup
  needs no inside of its own. **Udurgh > Look for gaps and flicker in the selected room** goes wherever a head can and lists
  what is still open, and any two surfaces nearer than a camera can tell apart: keep them 3 mm apart.
- Look up pictures and sizes of a real one before making anything people would recognise.
- A part's rotation is baked into its shape unless it says `turned=True`. Say so if a word depends on which way the part faces:
  `trace`, `pour`, `point`.
- `prop("pack/model")` fetches from `cc0.cor.home`, which only answers on Cor's network; `UDURGH_CC0` names another
  mirror. Anywhere else, use a model that is in the repository.

Commit the script and what it wrote to `Generated/`. `Udurgh > Build the selected room` in Unity makes the
prefab from those two files, and CI does not need it: whoever has Unity can do it for you.

## In Unity

1. Get a folder: run the script route once with `_Vacant`, or have someone do it for you.
2. **Udurgh > Build the selected room**. This makes `<Id>.prefab`, which is yours. It is a variant of
   `Generated/<Id>.prefab`, which is not: it is written over at every build.
3. Open `<Id>.prefab` and dress it by hand. What you add survives rebuilding.
   - Under `Visual`: what is only seen from inside. Hidden while nobody local is there.
   - Under `Logic`: anything synced, and pickups.
   - Mark still things **Contribute GI** and light with **baked** lights.
4. **Udurgh > Preview the selected room** bakes it alone, in a minute or so.
5. **Udurgh > Put the world together**, press Play, walk in.

A building made elsewhere can come whole: put it in `Building/Building.prefab` and it stands in the room. The
commons does this.

## What Quest goes without

There is a most that Quest will download, 100 MB, and everybody's wishes are more than that. A PC has all of them. Rooms that are
too much for Quest are listed in [`world.json`](../Assets/Udurgh/World/world.json):

```json
"away_on_quest": ["MikuStage"]
```

There, and on phones, their doors are shut and nothing in them is downloaded. Nobody on a PC notices. The list is empty while
all of them fit: on 2026-12-27 they came to 96 MB, so the next room or two will need it. Put a room together with
no thought of Quest, and list it here, or a heavier one, if **Udurgh > Check that it builds** says more than 100 MB for Android.

## Taking turns

A room can also be left out everywhere, for a season or because its owner is working on it. It is not a way to save space for
Quest. Rooms that are away are listed in
[`world.json`](../Assets/Udurgh/World/world.json) by the names of their folders:

```json
"away": ["AlienBloom", "MikuStage"]
```

Rooms under `"always"` stay in: they are the ones people have just asked for.

Then bake and upload, as after any change ([BAKING.md](BAKING.md)). While a room is away:

- Its door in the commons is shut, like a vacant one, and another room can have that door. When both are in,
  `scripts/check-rooms.py` complains.
- Mouse holes that lead to it are only holes, and a wormhole is not there.
- People who live there arrive in the commons. Their home is kept, and is theirs again when the room is back, unless
  they choose another meanwhile.

## Before the pull request

```bash
scripts/check-rooms.py MyRoom
scripts/check-meta.sh          # if Unity has seen it
```

- It has a `home_mat`, somewhere to sit, and at least three things that answer.
- No two walls are parallel, and nothing is quite level.
- CREDITS.md has a line for every file you did not make.
- There is a picture in the pull request.
