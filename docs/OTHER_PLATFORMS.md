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

It builds to about 96 MB; the limit is 100. The PC's is 227. To send it, bake once, then for each platform: **File > Build Settings**,
switch, and **Udurgh > Send it to VRChat**. Both go to the same world. Not done: trying it on a headset.
