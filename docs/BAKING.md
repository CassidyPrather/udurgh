# Light, and getting the world to people

## Baking

```bash
scripts/world.sh --cpu            # quick: about 20 minutes
scripts/world.sh --final --cpu    # what people should see: up to 80 minutes on 12 threads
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

**Use `--cpu`.** On the graphics card (without it) the same bake usually never ends: Unity 2022.3's GPU
lightmapper sits at full load with the card's 10 GB full, in a fresh editor as well as an old one. It has worked
once, in a minute. The reason is not known. How far apart the rooms stand makes no difference.

To see one room, do not bake the world: **Udurgh > Preview the selected room**. It takes a minute or two.

### Where the time goes

Of a final bake of 80 minutes, on six cores of 2017, lightmaps are 53 to 58, the light in the air (light volumes and probes) 18
if every room needs it, and importing and building the rooms 5. Lightmaps take as long as they have texels, so `lm` on a big part is what costs.

A room that is as it was at the last final bake keeps its light in the air from then (`KeptAir.cs`). What it goes by is
the room's still parts, their materials and shaders, and its lamps, so a shared material that changes bakes every room that
has it. The Commons is always baked: what stands in it and at its doors comes from elsewhere. To bake everything afresh, delete `kept.json` beside the volumes.

Not tried yet, best first:

- **Fewer points in the air of the five big outdoor rooms.** They hold three quarters of the points. One a metre in place of
  two would save about 12 minutes when they are baked, and make the light on people and on what they carry a little coarser.
- **[Glim](https://github.com/z3y/glim)**, a free lightmapper for the graphics card that knows Light Volumes. Perhaps 12 to 20
  minutes for everything; nobody has published a time for a card like ours. Parts without a lightmap (`lm=0`) throw no shadow
  in it, and the stained glass would need another lamp.
- **Bakery**, which costs money for each person who bakes and may not be in this repository.
- **A rented computer with many cores**, for a few euros a bake. A free Unity licence has to be signed in to there by hand.
- **Lightmaps of the changed rooms only.** The rooms are too far apart to light each other, so it would be right, but Unity
  keeps the result in a file it gives no way to write.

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

1. Have a final bake: `scripts/world.sh --final --cpu`, or `scripts/light.sh pull`.
2. **Udurgh > Check that it builds**, if you like. It needs no account and says how big the download is.
3. **Udurgh > Send it to VRChat**. It opens the SDK's panel; sign in if it asks. It fills in the name, the
   description and the disclosure from `world.json` (AI assets, AI code, other AI; "AI was used") and uploads.
4. The SDK asks you to confirm that you have the rights to what is in it.
5. `scripts/count-world.py add --pc-version N --quest-version N --bake-minutes N` writes down what this version is made of, for
   [the page about it](https://wirenook.net/udurgh/). Do it before Unity is started twice more, which loses the log.

`world` in [`world.json`](../Assets/Udurgh/World/world.json) is the world's id on VRChat. Change it and you have
another world, and everybody's launch line stops working.

The most for Quest is 100 MB; a PC has no limit. A build leaves out what nothing reads (`Slim.cs`), which is about a sixth,
and one for Quest packs its light and its doorways smaller (`Lesser.cs`). If it is still too large, [Quest goes without](ROOMS.md#what-quest-goes-without) a room or two; a PC has them all.

Uploading does not publish. The world stays private to invitations and the group until its owner puts it in
Community Labs, which this never does.

People already inside keep the old version until everybody has left.
