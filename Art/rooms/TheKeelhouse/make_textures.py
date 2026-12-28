"""The Keelhouse's pictures. Paint and rope come from ambientCG and wood and bark from Poly Haven, all by way of the CC0
mirror. Here they are made smaller, and most of their colour is taken out, so that one picture serves every colour of paint.

    uv run --no-project --with pillow --with numpy python Art/rooms/TheKeelhouse/make_textures.py
"""
import os
import pathlib
import urllib.request

import numpy as np
from PIL import Image, ImageFilter

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/TheKeelhouse/Textures"
CACHE = REPO / "Art/.cache/keelhouse"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")


def fetch(path):
    out = CACHE / path.rsplit("/", 1)[1]
    if not out.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{LIBRARY}/{path}", out)
    return Image.open(out).convert("RGB")


ambient = lambda name, kind: fetch(f"packs/ambientcg-materials/{name}/{name}_2K-JPG_{kind}.jpg")
haven = lambda name, kind: fetch(f"polyhaven/textures/{name}/textures/{name}_{kind}_2k.jpg")


def array(im, size):
    return np.asarray(im.resize((size, size), Image.LANCZOS), float) / 255


def save(a, name, q=90):
    Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).save(OUT / f"{name}.jpg", quality=q)


grey = lambda a: a @ np.array([.3, .59, .11])


def paint():
    """White paint, worn through to dark iron in places, with a little rust round those. Tinted, it is any paint there is."""
    a = array(ambient("PaintedMetal010", "Color"), 1024)
    bare = np.clip((a[..., 0] - a[..., 2] - .02) / .16, 0, 1)[..., None]
    lum = grey(a)
    clean = (lum / np.percentile(lum[bare[..., 0] < .1], 60)) ** .8 * .90
    under = np.array([.47, .30, .22]) * (lum / max(.01, lum[bare[..., 0] > .9].mean()))[..., None] ** .7
    white = np.clip(clean, .55, 1)[..., None] * np.array([1, .985, .96])
    save(white * (1 - bare) + under * bare, "chipped_c")
    save(array(ambient("PaintedMetal010", "NormalGL"), 1024), "chipped_n")
    # The same after somebody has been over it with a brush, for whole walls: the bare places show through, and have run.
    runs, carried = np.zeros(bare.shape[:2]), np.zeros(bare.shape[1])
    for _ in range(2):  # twice, so that what runs off the bottom goes on at the top
        for y in range(len(bare)):
            carried = np.maximum(carried * .992, bare[y, :, 0])
            runs[y] = carried
    runs = (runs + np.roll(runs, 1, 1) + np.roll(runs, -1, 1) + np.roll(runs, 2, 1) + np.roll(runs, -2, 1)) / 5
    runs *= .55 + .45 * np.sin(np.arange(1024) * .37)[None] * np.sin(np.arange(1024) * .113)[None]
    stain = np.clip(runs * .20 + bare[..., 0] * .10, 0, 1)[..., None]
    under_it = np.asarray(Image.fromarray((bare[..., 0] * 255).astype("uint8")).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), float)[..., None] / 255
    save((white * (1 - under_it) + .84 * under_it) * (1 - stain) + np.array([.42, .24, .15]) * stain, "brushed_c")
    save(array(ambient("PaintedMetal010", "NormalGL"), 1024), "brushed_n")


def wood():
    """A board that has been out in all weathers: silver on top, dark in its cracks. The grain runs up the picture."""
    a = array(haven("rough_wood", "diff"), 1024)
    lum = grey(a)
    lo, hi = np.percentile(lum, (1, 99))
    v = np.clip((lum - lo) / (hi - lo), 0, 1) ** .72
    ramp = ((58, 48, 42), (128, 116, 104), (176, 166, 152), (212, 203, 190))
    save(np.stack([np.interp(v, (0, .35, .7, 1), [c[i] / 255 for c in ramp]) for i in range(3)], -1), "silvered_c")
    save(array(haven("rough_wood", "nor_gl"), 1024), "silvered_n")


def rope():
    """Laid rope, three strands of it, which go once round as they go along by one picture."""
    three = lambda im: im.crop((0, 0, im.width * 3 // 8, im.height * 3 // 7))
    a = array(three(ambient("Rope001", "Color")), 512)
    a = a * .7 + grey(a)[..., None] * .3
    save(a / np.percentile(grey(a), 85) * .84, "laid_c")
    save(array(three(ambient("Rope001", "NormalGL")), 512), "laid_n")


def bark():
    """The pearly trees: bark with nearly all its colour gone, that peels."""
    a = array(haven("bark_bluegum", "diff"), 1024)
    lum = grey(a)
    lo, hi = np.percentile(lum, (.5, 99.5))
    v = np.clip((lum - lo) / (hi - lo), 0, 1) ** .55
    ramp = ((104, 88, 104), (176, 158, 170), (222, 212, 214), (246, 240, 234))
    save(np.stack([np.interp(v, (0, .4, .75, 1), [c[i] / 255 for c in ramp]) for i in range(3)], -1), "pearl_c")
    save(array(haven("bark_bluegum", "nor_gl"), 1024), "pearl_n")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    paint()
    wood()
    rope()
    bark()
