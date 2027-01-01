# Light, and getting the world to people

## Baking

```bash
scripts/world.sh --cpu            # quick: about 20 minutes
scripts/world.sh --final --cpu    # what people should see: up to 80 minutes on 12 threads
scripts/world.sh --final --glim   # the same on a graphics card: the light itself takes 4 minutes
```

Close Unity first. It builds every room, makes `Assets/Udurgh/World/LosPetitUsagi.unity`, bakes lightmaps, light
probes, reflection probes and light volumes into the folder beside it, and works out what hides what.
`Logs/world.log` has the detail.

The lightmapper sometimes writes a few points thousands of times too bright. One of them in sight of a reflection
probe turns the whole room white. The end of the bake fills them in and takes the reflections again; the log says
`mended` when it did.

A lightmap holds no highlights, and brass is nothing else. Baked metal therefore takes its highlights from the light
volume and what it mirrors from the nearest reflection probe. Where a room has metal and neither, it comes out black:
give it a `probe`.

**`--glim` is the one to use** on a computer that has a graphics card with Vulkan and about 8 GB. It installs
[Glim](https://github.com/z3y/glim) (`scripts/glim.sh`), a free lightmapper that knows Light Volumes. On an RTX 3080 the whole world at
its final quality took 4 minutes, against 70 for the same on six cores, and beside each other the rooms look alike; corners are a
little lighter. `GlimBake.cs` is what hands it the scene, and says there what it has to be told. After a change to it look at the world with the
platform on Android too: there a lightmap can be right in its file and still be drawn at a fifth of its brightness, and a PC shows nothing of it. Not carried over: the
light through the stained glass is as strong as every other's.

**Without it, use `--cpu`.** With neither, Unity bakes on the graphics card in its own way, and that usually never ends: it
sits at full load with the card's 10 GB full, in a fresh editor as well as an old one. It has worked once, in a minute. The reason
is not known. How far apart the rooms stand makes no difference.

To see one room, do not bake the world: **Udurgh > Preview the selected room**. It takes a minute or two.

### Where the time goes

Of a final bake of 80 minutes with `--cpu`, on six cores of 2017, lightmaps are 53 to 58, the light in the air (light volumes and probes) 18
if every room needs it, and importing and building the rooms 5. Lightmaps take as long as they have texels, so `lm` on a big part is what costs.

A room that is as it was at the last final bake keeps its light in the air from then (`KeptAir.cs`). What it goes by is
the room's still parts, their materials and shaders, and its lamps, so a shared material that changes bakes every room that
has it. The Commons is always baked: what stands in it and at its doors comes from elsewhere. To bake everything afresh, delete `kept.json` beside the volumes.

Tried or thought of, and not needed since there is Glim: fewer points in the air of the big outdoor rooms, Bakery (which costs
money for each person who bakes), a rented computer with many cores, and lightmaps of the changed rooms only.

## Why the light is not in git

A bake is a hundred-odd megabytes that differ every time and merge never. The scene and its light are therefore
ignored, and passed around as one file on a GitHub release called `light`:

```bash
scripts/light.sh pull      # the last published bake: a lit world without baking one
scripts/light.sh push      # publish yours. Needs write access
```

Baked light fits the rooms it was baked from. After pulling, a room somebody has changed since looks wrong until
the next bake.

## A machine that bakes

[`.github/workflows/bake.yml`](../.github/workflows/bake.yml) bakes on every merge to `main` that touches the
world, on a computer of ours, and publishes the result. Until there is one, it does nothing.

To make a computer that one (Windows or Linux, 32 GB of memory, 60 GB of disk):

1. Install Unity 2022.3.22f1 and sign in to it once, so that it has a licence. Install
   [vrc-get](https://github.com/vrc-get/vrc-get), git and [gh](https://cli.github.com).
2. In the repository: **Settings > Actions > Runners > New self-hosted runner**. Give it the label `unity`.
   Run it as the user who signed in to Unity.
3. **Settings > Secrets and variables > Actions > Variables**: add `BAKE` with the value `yes`.

The repository is public, so anybody can open a pull request with anything in it. The workflow never runs for
one; it only runs what has been merged. Keep it that way, and leave **Require approval for all outside
collaborators** on.

## Uploading

Whoever owns the world on VRChat does this, with Unity open:

1. Have a final bake: `scripts/world.sh --final --glim`, or `scripts/light.sh pull`.
   And the key to the pictures, once: `scripts/art.py --host <host> key`. Without it no picture hangs, and the log says so.
   `scripts/art.py --host <host> places` tells the server of new places.
2. **Udurgh > Check that it builds**, if you like. It needs no account and says how big the download is.
3. **Udurgh > Send it to VRChat**. It opens the SDK's panel; sign in if it asks. It fills in the name, the
   description and the disclosure from `world.json` (AI assets, AI code, other AI; "AI was used") and uploads.
4. The SDK asks you to confirm that you have the rights to what is in it.
5. `scripts/count-world.py add --pc-version N --quest-version N --bake-minutes N` writes down what this version is made of, for
   [the page about it](https://wirenook.net/udurgh/). Do it before Unity is started twice more, which loses the log.

`world` in [`world.json`](../Assets/Udurgh/World/world.json) is the world's id on VRChat. Change it and you have
another world, and everybody's launch line stops working.

The most for Quest is 100 MB; a PC has no limit. [What a build makes smaller](#what-a-build-makes-smaller) is below. If it is still too large, [Quest goes without](ROOMS.md#what-quest-goes-without) a room or two; a PC has them all.

Uploading does not publish. The world stays private to invitations and the group until its owner puts it in
Community Labs, which this never does.

People already inside keep the old version until everybody has left.

## What a build makes smaller

It works on the copy that is being built: no room, model or bake changes. On a PC nothing may look different, so each step
either loses nothing or less than the compression does. Quest [goes further](OTHER_PLATFORMS.md#what-a-build-for-them-has-smaller).

| What, on a PC | How | Where |
| --- | --- | --- |
| Baked light | Each patch moves by whole texels to blocks of its own, a sheet for each room, and is compressed (BC6H) to a quarter. Unity's encoder leaves green and pink patches on plain walls, so most blocks are written again | `Sheets.cs`, `LightBlocks.cs` |
| Meshes | What no shader reads goes. The rest in few bytes and rounded to 0.06 mm, each corner once, neighbours together | `Slim.cs`, `Shape.cs` |
| What is solid | Fewer triangles: 1 mm where feet go, 2 mm elsewhere | `Slim.cs` |
| Light volumes, light probes | Without the last digits, half a hundredth at most | `Lesser.cs` |
| Pictures in doorways | One colour in the blocks that show only what is behind you | `Lesser.cs` |
| Textures, when they are imported | Crunched, which is half the size. In memory they are as large as ever. The first import takes a quarter of an hour; switching platforms afterwards does not. Unity counts them crunched in its reports, so `textures_mb` in the numbers is less than they take in memory | `RoomImport.cs` |
| Textures that lose nothing at half the size | At half the size. `scripts/soft-textures.py` finds them and writes `soft.json`; then **Udurgh > Advanced > Import again what is soft** | `RoomImport.cs` |

- The log has a table: search for `smaller, in MB`.
- In Unity's report "Levels", the scene, is large since it has the joined meshes, the rebuilt ones and the light in it. That is
  geometry and light, not objects.
  The line `in the scene itself` in the log says how much of each, and `scripts/count-world.py` tells the page.
- Unity builds on when one of these steps fails. So **Check that it builds** then says so, and **Send it to VRChat** stops before it
  sends anything. The SDK's own panel knows nothing of that.
- Changed something about the light? Look at plain walls, and compare colours over areas. An average over the picture does not show stains.
- None of it happens when you press Play, so that does not show what a build does.
- Nothing streams: in a VRChat world every texture is in video memory from beginning to end, whatever its settings say. Only
  a smaller texture saves any.
- Doorways are drawn at the size of the screen. `Portal.cs` gives that memory back 20 seconds after the last one was looked through.
