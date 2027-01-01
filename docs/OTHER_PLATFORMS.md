# Other platforms

The world is made so that most of it does not know it is in VRChat. Nobody has taken it anywhere else yet; this is
what to expect.

| Layer | Where | Carries over? |
| --- | --- | --- |
| Shapes | `Generated/<Id>.fbx` | As they are, into anything |
| What each thing does | `Generated/<Id>.rig.json`: plain words, no engine names | As it is. The new platform needs its own reader |
| How rooms are written | `Art/`: Python and Blender | As it is |
| Pictures, sounds | `Shared/` | As they are |
| Materials | `palette.json`, `materials` in each rig | The words do. Each shader has to be written again |
| Behaviour | `Core/Scripts/`: UdonSharp | Logic yes, VRChat's calls no |
| Pixel's building | `Assets/ARC/` | Shapes and textures. Its shader is Mochie's, for the built-in renderer |
| Light | Lightmaps and light volumes | Bake again |

## BasisVR

[Basis](https://github.com/BasisVR/Basis) (MIT) is Unity 6 with the Universal Render Pipeline and ordinary C#.

1. Import the FBX files, textures and sounds.
2. Write its `RoomRig.cs`: about forty words, listed in [RIG.md](RIG.md). `RoomRig.cs` here is the specification.
3. Port `Core/Scripts`. There is no Udon, so UdonSharp's detours can go. `Reactor.cs` is the only script that hears
   contacts; replace what it listens to and everything behind it follows. `Relay.cs` does the same for pickups.
4. Redraw the shaders in `Core/Shaders` for URP. `Udurgh.cginc` holds what they share.

## Quest and phones

Same engine, same scripts, tighter limits. Nothing here depends on realtime shadows, mirrors or screen effects, and
every shader is a single pass. Textures have ASTC settings of their own (`RoomImport.cs`), and doorways keep their
baked pictures instead of drawing a second room.

The limit is 100 MB. It builds to 65; before the steps below, and with fewer rooms, it was 96. The PC's builds to 348, and has no limit. To send it, bake once, then for each platform: **File > Build Settings**,
switch, and **Udurgh > Send it to VRChat**. Both go to the same world. Not done: trying it on a headset.

### What a build for them has smaller

All of it happens to the copy that is being built, or in what is imported for that platform. The PC's build has
[some of it](BAKING.md#what-a-build-makes-smaller), with finer numbers. The log has a table: search for `smaller, in MB`. The switches are in
[`Phones.cs`](../Assets/Udurgh/Core/Editor/Phones.cs): write `false`, and build again.

| What | How | Switch |
| --- | --- | --- |
| Meshes that stand alone | Plain rounded numbers, a quarter of a millimetre or finer, without what no shader reads. Unity's own compression packs worse | `PlainMeshes` |
| Meshes that Unity joined | The same | `PlainJoined` |
| Fewer triangles | See below | `FewerTriangles` |
| What is solid | 5 mm where feet go, 10 mm elsewhere. Boxes and what is convex stay | `FewerSolid` |
| Light volumes, light probes | Steps of a thousandth | `RoundLight`, `RoundProbes` |
| Views through doorways | One colour where the picture shows what is behind you | `BlankDoorways` |
| Slight relief | No normal map, and no tangents, where the bumps are less than 4% steep. Not on what a script holds | `FlatRelief` |
| Lightmaps | ASTC 8x8 | The constants in `RoomImport.cs` |
| Normal maps | ASTC 10x10, at half the size | The same |
| Colour, `_c` and `_big` | ASTC 10x10. Half the size where that is hardly seen. Patterns with hard edges, pictures, writing and what is cut out stay at 8x8 | The same |
| Reflections | Unity's low quality | The same |
| Sounds | Loops at 22 kHz and lower quality. All but the shortest stay compressed in memory | The same |

- Changed a shader so that it reads something more of a mesh? Say so in
  [`Reads.cs`](../Assets/Udurgh/Core/Editor/Reads.cs), or a headset gets nothing there. A shader that is not in that list
  keeps everything.
- How many triangles: [`Lighter.cs`](../Assets/Udurgh/Core/Editor/Lighter.cs). There are five steps, and a room takes the first
  that brings it to 40% of its triangles, or else the last. At the last a surface is off by 8.5 mm for each metre between it and
  the nearest place eyes can get to, and never by more than an eighth of a small thing's size. Loose crumbs go. Plants of 120
  leaves or more keep half of them, larger. What people hold is spared. Every large room ends at the last step, with
  two thirds to nine tenths: what is left is shape, and one step further it shows. Fewer than that has to be modelled.
- Where eyes can get to: [`Sight.cs`](../Assets/Udurgh/Core/Editor/Sight.cs). It walks from the doorways and seats over whatever is solid.
- The log says for each room how many triangles it had, has, and at which step.
- A picture people go up to and look at, with a name that ends in `_c`? Add it to `Looked` in `RoomImport.cs`.
- Changed the constants in `RoomImport.cs`? **Udurgh > Advanced > Import again what phones read**. Unity does not do it by itself.
- The first build works out the triangles, which takes a minute or more. `Library/Simplified` keeps them; it can be deleted at any time.
