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

The limit is 100 MB, and before the steps below it built to 96. The PC's is 227. To send it, bake once, then for each platform: **File > Build Settings**,
switch, and **Udurgh > Send it to VRChat**. Both go to the same world. Not done: trying it on a headset.

### What a build for them has smaller

All of it happens to the copy that is being built, or in what is imported for that platform. The PC's build does not
change. The log has a table of it: search for `smaller for headsets`. The switches are in
[`Phones.cs`](../Assets/Udurgh/Core/Editor/Phones.cs): write `false`, and build again.

| What | How | Switch |
| --- | --- | --- |
| Meshes that stand alone | Plain rounded numbers, a quarter of a millimetre or finer, without what no shader reads. Unity's own compression packs worse | `PlainMeshes` |
| Meshes that Unity joined | The same | `PlainJoined` |
| Fewer triangles | The surface moves half a millimetre in the hand, 1 mm near by, up to 5 mm far off. Open edges, textures and shading stay | `FewerTriangles` |
| What is solid | 5 mm where feet go, 10 mm elsewhere. Boxes and what is convex stay | `FewerSolid` |
| Light volumes, light probes | Steps of a thousandth | `RoundLight`, `RoundProbes` |
| Views through doorways | One colour where the picture shows what is behind you | `BlankDoorways` |
| Lightmaps, normal maps | ASTC 8x8, and normal maps at half the size | The constants in `RoomImport.cs` |

- Changed a shader so that it reads something more of a mesh? Say so in
  [`Reads.cs`](../Assets/Udurgh/Core/Editor/Reads.cs), or a headset gets nothing there. A shader that is not in that list
  keeps everything.
- Changed the constants in `RoomImport.cs`? **Udurgh > Advanced > Import again what phones read**. Unity does not do it by itself.
- The first build works out the triangles, which takes some minutes. `Library/Simplified` keeps them; it can be deleted at any time.
