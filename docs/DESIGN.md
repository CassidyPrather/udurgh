# Design

What makes something belong here. Read before making a room; break any of it on purpose.

## Taste

- **Fewer level surfaces and parallel lines.** The overarching one. No room is a box: plans have five or more
  sides, no two walls parallel. Ceilings slope, shelves sag, stacks lean. In the kit, `part.wonk(0.01)` takes the
  straightness off anything.
- **Everything answers.** If it looks like it could be touched, it can be. Something small and plausible is
  better than something loud: a sound, a sway, a mark that fades.
- **As few words as possible.** No labels, no signs, no buttons with names on them. If a thing needs a label,
  make it again so that it doesn't.
- **Colours.** Muted beige, black, green and blue; art deco blue with a trim of brass. Not too pink, not whimsy
  for its own sake. Rooms may leave the palette; the commons may not. The shared materials are
  `Assets/Udurgh/Shared/palette.json`.
- **The middle of the commons blocks the long view**, and changes with the season. `centre` in `world.json` names
  the folder that stands there; now it is `NewYear2027`. Plants do the same job in corners.
- **Nothing that shimmers.** There is no antialiasing worth having in a headset. No thin bright lines at a
  distance, no fine grids, no alpha-tested edges near the eye. No dithering in screen pixels, for tone or for
  fading: it crawls as you move, and makes people sick.
- **Nothing moves you.** What you sit in keeps still, and the view never moves unless you move it.

## Budgets

**The PC world comes first.** Nothing is taken out of it, thinned or made plainer so that Quest can keep up. What Quest cannot
carry, Quest goes without: coarser textures, a picture in a doorway instead of a view, or [a door that is shut
there](ROOMS.md#what-quest-goes-without).

The world has to cost less than **5 ms a frame** in the editor on a middling PC, and never melt Ceri's GPU.
Only the room you are in is drawn, and as much of one other as shows through the nearest door.

| One room | Aim | Stops a merge |
| --- | --- | --- |
| Triangles | 175,000 | 250,000 (the commons 400,000) |
| Parts (separate objects) | 160 | |
| Materials of its own | 60 | |
| Texture side | 1024 | (warns over 2048) |
| One file | | 20 MiB |

- **Light is baked.** `r.light(...)` is free at run time. Lamps that switch are
  [VRC Light Volumes](https://github.com/REDSIM/VRCLightVolumes) point lights; a handful to a room. No realtime
  Unity lights, no realtime shadows.
- **No mirror unless somebody switches it on**, for themselves. No screen effects, no reflection probes that update.
- **Nothing runs while nobody is near.** Behaviours come from `Core/`, which already sees to it. A new `Update()`
  needs a reason.
- Join what never moves into one part. Everything that shares a material is then drawn at once.
- A room full of small things can say `Room(id, finest=.02, tidy=True)`: no facet shorter than 2 cm on anything
  turned, and none of the faces that a part hides from itself. The commons does.

Measured on an RTX 3080 at 1440p with 4x MSAA: a room renders in 2.3 to 3.1 ms, limited by the processor. A
whole editor frame, with 3.5 ms of editor in it, is 5 to 10 ms.

## How a touch travels

```text
avatar's hand, a thrown cup, a kettle's stream   VRChat contact sender, with standard tags
        |
Reactor (one on each thing)                      plays its sound and burst, buzzes the hand
        |
Lamp, Swinger, Shatter, Flame, Bloom...          does what that thing does, and syncs it if it matters
```

- **Standard tags only**, from [VRChat's list](https://creators.vrchat.com/common-components/contacts/): Hand, Finger, Foot, Head, Torso, Hot, Cold,
  Fire, Freezer, Water, Wet, Wind, Weapon, Projectile, Damage, Consumable, Brush and so on. Avatars from
  elsewhere already send and hear these. Do not make up new ones.
- **Things send as well as hear.** A candle sends Fire and Hot; a pond, Water and Wet; a fan, Wind. So a kettle puts
  out a candle and a fan sways a lamp with nobody having written that down.
- Synced: what others would notice (broken glass, a lamp that is off, a drawing). Local: sounds, sway, sparks.
- Desktop players have no hands, so whatever matters can also be clicked.

## How rooms fit together

Rooms stand 160 m apart, and no one can tell. A sky gives light to the bake, so nothing outside a room, its sky included,
goes further than 75 m. From a distance a doorway shows a picture, made at the bake, of what is
behind it. Within a few metres the room behind wakes, and `Portal.cs` draws it into the opening from where your
eyes would be over there. As your head crosses the threshold you are moved to that very spot, so nothing jumps.

- You hear the far room too. `Earshot.cs` plays its loops from where they would be through the door, and carries the
  voices of the people in it.
- Only the nearest door is live. Two rooms are drawn at most, and the second only as large as its opening.
- Mirrors, photographs and phones see the baked picture.
- Keep 1.5 m clear on both sides of a door, and nothing of the room's in the doorway itself.
- A shader of your own that has fog should take it from `UdurghFogFrom` in `Udurgh.cginc`: Unity's macro is wrong
  through a doorway.
- The room you leave stops being drawn, but its floors stay solid, because somebody may have left a cup on one.

`Udurgh > Put the world together` makes the scene from every folder that has a `room.json`. That is what
keeps two people from ever conflicting: the only place rooms meet is a file nobody writes.
