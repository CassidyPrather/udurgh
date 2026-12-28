"""Things breaking, freezing and being bolted: several of Kenney's CC0 impacts one on top of another, each a little later,
higher or lower than the last. Writes Assets/Udurgh/Shared/Audio/*.ogg.

    python Art/sound/breaks.py <folder>      (needs ffmpeg on the PATH)

The folder holds the .ogg files of Kenney's "Impact Sounds" and "RPG Audio" (kenney.nl, CC0).
"""
import pathlib, subprocess, sys

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Audio"
# name: (file, seconds late, loudness, pitch) ...
MIX = {
    "glass_smash": [("impactGlass_heavy_000", 0, 1, .92), ("impactGlass_heavy_003", .02, .9, .78), ("impactPlate_heavy_001", .0, .35, .7), ("impactGlass_medium_001", .09, .7, 1.1),
                    ("impactGlass_medium_003", .17, .55, 1.25), ("impactGlass_light_000", .26, .5, 1.1), ("impactGlass_light_002", .35, .45, 1.4), ("impactGlass_light_004", .43, .4, 1.2),
                    ("impactGlass_light_001", .56, .3, 1.5), ("impactGlass_light_003", .72, .22, 1.7), ("impactGlass_light_000", .93, .14, 1.9)],
    "china_smash": [("impactPlate_heavy_000", 0, 1, 1), ("impactPlate_heavy_003", .015, .8, 1.25), ("impactGlass_medium_000", .03, .35, .8), ("impactPlate_medium_002", .11, .6, 1.3),
                    ("impactPlate_light_001", .20, .5, 1.4), ("impactPlate_light_003", .31, .35, 1.6), ("impactPlate_light_004", .47, .22, 1.8)],
    "wood_smash": [("impactWood_heavy_000", 0, 1, .85), ("impactWood_heavy_002", .025, .9, .7), ("impactWood_medium_001", .07, .7, 1.2), ("impactWood_medium_003", .13, .55, 1.4),
                   ("impactWood_light_000", .22, .45, 1.1), ("impactWood_light_002", .33, .3, 1.3)],
    "ice_sets": [("impactGlass_light_000", 0, .5, .55), ("impactGlass_light_002", .10, .55, .5), ("impactGlass_medium_001", .19, .6, .45), ("impactGlass_light_003", .27, .6, .62),
                 ("impactGlass_light_001", .38, .7, .5), ("impactGlass_medium_004", .52, .8, .38), ("impactGlass_light_004", .66, .4, .7), ("impactGlass_heavy_002", .74, .5, .42)],
    "bulb_pop": [("impactGlass_light_001", 0, 1, 1.5), ("impactGeneric_light_002", 0, .7, 1.6), ("impactGlass_light_003", .06, .5, 1.8), ("impactGlass_light_000", .15, .25, 2)],
    "bolt_shoots": [("impactMetal_light_002", 0, .3, .8), ("metalLatch", .02, 1, .9), ("impactMetal_medium_001", .30, .55, .75)],
    "bolt_draws": [("metalLatch", 0, 1, 1.08), ("impactMetal_light_001", .24, .4, .9)],
}


def main():
    source = pathlib.Path(sys.argv[1])
    for name, layers in MIX.items():
        given, chain = [], []
        for i, (file, late, loud, pitch) in enumerate(layers):
            given += ["-i", str(source / f"{file}.ogg")]
            chain.append(f"[{i}]aformat=channel_layouts=mono,aresample=44100,asetrate={round(44100 * pitch)},aresample=44100,volume={loud},adelay={round(late * 1000)}[l{i}]")
        chain.append("".join(f"[l{i}]" for i in range(len(layers))) + f"amix={len(layers)}:normalize=0,alimiter=limit=.7:level=0,apad=pad_dur=0.05[o]")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *given, "-filter_complex", ";".join(chain), "-map", "[o]", "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "4", str(OUT / f"{name}.ogg")], check=True)
        print(name)


if __name__ == "__main__":
    main()
