#!/usr/bin/env python3
"""Find the textures that look the same at half their size, and write them down for the import.

    scripts/soft-textures.py            # write Assets/Udurgh/Core/Editor/soft.json
    scripts/soft-textures.py --list     # only say what would be in it

A texture is in the list when a half-size copy, stretched again, is as good as the texture itself, everywhere on it: it
is judged by its worst corner and not by the average, so one line of small print keeps a whole board sharp. Bumps
are judged by how far they turn the surface, at the strength of the strongest material that has them.
RoomImport.cs takes a texture on the list at the size it has there on a PC, for as long as the file is the same one. One that
has changed since, or that nobody has looked at, comes in whole. Needs numpy and opencv-python-headless.
"""
import argparse
import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent / "Assets" / "Udurgh"
LIST = ROOT / "Core" / "Editor" / "soft.json"
TILE = 16            # texels of the half-size copy
# What may be lost, in steps of 255: over a whole texture, and in the worst hundredth of its tiles.
COLOUR, COLOUR_TILE = 2.5, 5.0
# How far bumps may turn, as a slope.
SLOPE, SLOPE_TILE = 0.02, 0.045
SMALLEST = 256       # not worth it below this


def strengths():
    """For each texture's guid, the most any material makes of its bumps."""
    most = {}
    for path in ROOT.rglob("*.mat"):
        text = path.read_text(encoding="utf8", errors="replace")
        bump = re.search(r"- _BumpMap:\s*\n\s*m_Texture: \{fileID: \d+, guid: ([0-9a-f]{32})", text)
        scale = re.search(r"- _BumpScale: ([-\d.e]+)", text)
        if bump:
            most[bump[1]] = max(most.get(bump[1], 0), abs(float(scale[1])) if scale else 1)
    return most


def loss(path):
    """What a half-size copy loses: over all, and in the worst tiles."""
    cv2.setNumThreads(1)
    image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if image is None or image.dtype != np.uint8:
        return None
    image = image.reshape(image.shape[0], image.shape[1], -1).astype(np.float32)
    normal = path.stem.endswith("_n")
    if normal:
        image = image[..., 1:3]  # green and red: the third follows from them
    most = 2048 if path.stem.endswith(("_big", "_big_x")) else 1024

    def size(a, w, h, how):
        return cv2.resize(a, (w, h), interpolation=how).reshape(h, w, -1)

    h, w = image.shape[:2]
    while max(w, h) > most:
        w, h = w // 2, h // 2
        image = size(image, w, h, cv2.INTER_AREA)
    if max(w, h) <= SMALLEST or w % 2 or h % 2:
        return None
    again = size(size(image, w // 2, h // 2, cv2.INTER_AREA), w, h, cv2.INTER_LINEAR)
    off = ((again - image) ** 2).mean(2)
    tiles = size(off, max(1, w // 2 // TILE), max(1, h // 2 // TILE), cv2.INTER_AREA)
    return max(w, h), float(np.sqrt(off.mean())), float(np.sqrt(np.percentile(tiles, 99)))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--list", action="store_true", help="only say what would be written")
    only = parser.parse_args().list
    paths = sorted(p for kind in ("png", "jpg") for p in ROOT.rglob(f"Textures/*.{kind}"))
    strong = strengths()
    soft, saved, whole = {}, 0, 0
    with ProcessPoolExecutor(8) as pool:
        for path, found in zip(paths, pool.map(loss, paths, chunksize=8)):
            if found is None:
                continue
            most, all_over, worst = found
            normal = path.stem.endswith("_n")
            if normal:
                guid = re.search(r"guid: ([0-9a-f]{32})", path.with_name(path.name + ".meta").read_text())[1]
                strength = strong.get(guid, 1)
                all_over, worst = all_over / 127.5 * strength, worst / 127.5 * strength
            good = all_over <= (SLOPE if normal else COLOUR) and worst <= (SLOPE_TILE if normal else COLOUR_TILE)
            whole += most * most
            if good:
                name = path.relative_to(ROOT).as_posix()
                soft[name] = f"{most // 2} {hashlib.md5(path.read_bytes()).hexdigest()}"
                saved += most * most
                if only:
                    print(f"{most:5} {all_over:7.3f} {worst:7.3f}  {name}")
    print(f"{len(soft)} of {len(paths)} textures are soft: {saved / whole:.0%} of the texels")
    if not only:
        LIST.write_text(json.dumps(soft, indent=0) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
