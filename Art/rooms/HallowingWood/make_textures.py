"""The pictures that this room has over and above what bring.py fetched: run with
    uv run --no-project --with pillow --with numpy --with scipy python Art/rooms/HallowingWood/make_textures.py [duff] [floor] ...
and after it make_far.py, which needs Blender.

hw_duff_big.jpg    the floor of the wood: needles and twigs, moss and bare humus growing into each other. 2.6 m of it
hw_ashes_big_x.jpg, hw_trail_a_big_x.jpg and on to d: pieces of the floor from above, hw_duff_big as it lies there with the fire's ash and
                   the paths worked into it. Make them again after duff
hw_char_c.jpg      wood that has burnt: squares of black with ash on them, and what still glows between. hw_char_glow.jpg says where
hw_old_fir_c.jpg   the bark of an old Douglas fir, 2.2 m of it; hw_fir_foot_big.jpg is the same with the moss it has at its foot
hw_litter_cut.png  what falls, stalk at the bottom, four by four: sprigs / vine maple / oak / sticks
hw_frond_cut.png   fronds of sword fern side by side, the last one dead
Most have an _n, which is their relief.
"""
import math
import os
import pathlib
import sys
import urllib.request

import numpy as np
from PIL import Image
from scipy import ndimage

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT, CACHE = REPO / "Assets/Udurgh/Rooms/HallowingWood/Textures", REPO / "Art/.cache/wood"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")
CACHE.mkdir(parents=True, exist_ok=True)


def get(name, kind):
    """A 2k map: Poly Haven's kinds are diff and nor_gl, ambientCG's are Color, NormalGL and Opacity."""
    file = f"{name}_{kind}_2k.jpg" if kind[0].islower() else f"{name}_2K-JPG_{kind}.jpg"
    at = CACHE / file
    if not at.exists():
        where = f"polyhaven/textures/{name}/textures" if kind[0].islower() else f"packs/ambientcg-materials/{name}"
        urllib.request.urlretrieve(f"{LIBRARY}/{where}/{file}", at)
    return Image.open(at)


arr = lambda im: np.asarray(im.convert("RGB"), dtype=np.float32) / 255
rgb = lambda *v: np.array(v, np.float32)
gray = lambda a: a @ rgb(.3, .59, .11)
step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def at(name, kind, size, times=1):
    a = arr(get(name, kind).resize((size, size), Image.LANCZOS))
    return np.tile(a, (times, times, 1))


def save(a, name, **k):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, **({"quality": 90} | k))
    print(name, a.shape, "mean", [round(float(v), 2) for v in a.reshape(-1, a.shape[-1])[:, :3].mean(0)] if a.ndim == 3 else "")


def bumps(n, name, **k):
    n = n * 2 - 1
    save(n / np.linalg.norm(n, axis=2, keepdims=True) / 2 + .5, name, **k)


def fog(w, h, size, seed, octaves=3):
    """Noise that joins up at all four edges, from 0 to 1. size: how large its lumps are, in pixels, across and up."""
    r, out = np.random.default_rng(seed), 0
    for o in range(octaves):
        sx, sy = size[0] / 2 ** o, size[1] / 2 ** o
        out = out + ndimage.gaussian_filter(r.standard_normal((h, w)).astype(np.float32), (sy, sx), mode="wrap") * math.sqrt(sx * sy) * .6 ** o
    out = (out - out.mean()) / out.std()
    return 1 / (1 + np.exp(-1.7 * out))


# -- the ground --------------------------------------------------------------------------------------------------

def needles(size):
    """Needles and twigs, as dark as they are when it has rained for a week."""
    c = at("forest_leaves_04", "diff", size)
    g = gray(c)[..., None]
    return (g + (c - g) * .80) * rgb(.80, .79, .76)


def mud(size):
    c = at("mud_forest", "diff", size)
    return c * rgb(1.25, 1.18, 1.10) + .015


def olive(moss, hue):
    """Moss as it is under trees, and not on a lawn."""
    g = gray(moss)[..., None]
    return (g + (moss - g) * .62) * (rgb(.86, .74, .60) * hue + rgb(.60, .62, .55) * (1 - hue))


def duff():
    S = 2048
    c, n = needles(S), at("forest_leaves_04", "nor_gl", S)
    tall = gray(c) - ndimage.gaussian_filter(gray(c), 40, mode="wrap")
    # Humus where the needles are thin: they lie over its edge, being higher.
    m = step(fog(S, S, (190, 170), 3) - 1.1 * tall, .60, .72)[..., None] * .9
    c, n = c + (mud(S) - c) * m, n + (at("mud_forest", "nor_gl", S) - n) * m
    # Moss, in cushions with needles on them.
    moss, relief = at("Moss002", "Color", 512, 4), at("Moss002", "NormalGL", 512, 4)
    lump = .62 * fog(S, S, (130, 130), 14, 3) + .38 * fog(S, S, (26, 26), 17, 4)
    m = step(lump - 1.9 * np.clip(tall, 0, 1), .60, .74)[..., None] * .92
    hue = fog(S, S, (60, 60), 15)[..., None]
    moss = olive(moss, hue) * (.72 + .5 * step(lump, .62, .9))[..., None]
    c = c * (1 - .30 * step(lump, .50, .64) * (1 - m[..., 0]))[..., None]
    c, n = c + (moss - c) * m, n + (relief - n) * m
    c = c * (.80 + .40 * fog(S, S, (330, 330), 16))[..., None]
    save(c * 1.12, "hw_duff_big.jpg", quality=88)
    bumps(n, "hw_duff_big_n.jpg", quality=88)


# These two as in HallowingWood.py: the paths, and the pieces of the floor that have a picture of their own (left, front, how wide,
# how deep, in metres).
PATHS = [[(0, 1.0), (-.1, 3.0), (-.6, 5.0), (-1.2, 7.2)], [(-1.2, 7.2), (-.6, 9.8), (.4, 11.9)], [(-1.2, 7.2), (-3.6, 9.6), (-5.0, 12.4)]]
PIECES = dict(ashes=(-2.88, 5.16, 3.84, 3.84), trail_a=(-1.92, .36, 3.84, 4.80), trail_b=(-2.40, 9.0, 4.32, 4.32),
              trail_c=(-6.72, 7.08, 4.32, 3.36), trail_d=(-6.72, 10.44, 4.32, 3.36))


def floor():
    """The floor where people walk: hw_duff_big with the paths trodden into it, and the fire's ash. Everything goes by where in the
    wood a place is, so each piece goes on where the next one stops, and at the outside each is hw_duff_big to the point. There is
    no edge anywhere to see: nothing is laid on anything."""
    S = 2048
    needle, soil, burnt_ = [arr(Image.open(OUT / f"hw_duff_big{k}.jpg")) for k in ("", "_n")], [mud(S), at("mud_forest", "nor_gl", S)], [at("burned_ground_01", k, S) for k in ("diff", "nor_gl")]
    high = gray(needle[0]) - ndimage.gaussian_filter(gray(needle[0]), 40, mode="wrap")
    g = gray(burnt_[0])[..., None]
    burnt_[0] = np.minimum(g + (burnt_[0] - g) * .35, .52) * .66  # its needles did not live through it here
    # Noise over 20.48 m of wood; size in centimetres.
    lumps = lambda cm, seed, octaves=3: fog(1024, 1024, (cm / 2, cm / 2), seed, octaves)
    big, small, rough, raked = lumps(90, 51), lumps(22, 52), lumps(42, 31, 4), lumps(24, 32, 4)
    for name, (left, front, wide, deep) in PIECES.items():
        down, over = np.mgrid[:S, :S].astype(np.float32)
        wx, wz = left + wide * (over + .5) / S, front + deep * (1 - (down + .5) / S)

        def lie(q, metres):
            n = q.shape[0]
            where = [(1 - wz / metres) * n - .5, wx / metres * n - .5]
            one = lambda p: ndimage.map_coordinates(p, where, order=1, mode="grid-wrap")
            return one(q) if q.ndim == 2 else np.dstack([one(p) for p in np.moveaxis(q, 2, 0)])
        c, n, tall = lie(needle[0], 2.6), lie(needle[1], 2.6), np.clip(lie(high, 2.6), -.2, .3)
        # How far it is to the middle of the nearest path.
        off = np.full((S, S), 99, np.float32)
        for path in PATHS:
            for (ax, az), (bx, bz) in zip(path, path[1:]):
                if (ax, az) == (0, 1.0):
                    ax, az = -.035, 1.7  # it comes out from under the mat
                t = np.clip(((wx - ax) * (bx - ax) + (wz - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2), 0, 1)
                off = np.minimum(off, np.hypot(wx - ax - t * (bx - ax), wz - az - t * (bz - az)))
        # Trodden earth, darker in the middle, and the needles more and more over it to either side: a hand's breadth here, a stride there.
        k = np.maximum(step(off + .75 * (lie(big, 20.48) - .5) + .40 * (lie(small, 20.48) - .5) + .9 * tall, .36, 1.02), step(off, 1.12, 1.30))[..., None]
        earth, dents = lie(soil[0], 2.6), lie(soil[1], 2.6)
        trod = earth * (.74 + .26 * step(off, .1, .8))[..., None]
        c, n = trod + (c - trod) * k, dents + (n - dents) * k
        if name == "ashes":
            d = np.hypot(wx + 1.2, wz - 7.2) / 1.75
            # Ash that was raked and blown about, thickest against the stones.
            ash = step(lie(raked, 20.48) + .5 * step(d, .62, .36), .72, 1.05)[..., None] * step(d, .74, .50)[..., None]
            crumbs = step(fog(S, S, (4.8, 4.8), 33, 2) + .16 * (fog(S, S, (73, 73), 35) - .5), .90, .97)[..., None] * step(d, .95, .45)[..., None]
            coal = lie(burnt_[0], 3.84)
            q = coal + (rgb(.50, .48, .45) * (.72 + .5 * fog(S, S, (9, 9), 34, 2))[..., None] - coal) * ash * .55
            out = d + .30 * (lie(rough, 20.48) - .5)
            q = q + (earth * .95 - q) * step(out, .50, .70)[..., None]
            q = q + (rgb(.05, .048, .046) - q) * crumbs * .9
            k = np.maximum(step(out + .8 * tall, .66, .90), step(d, .82, .93))[..., None]
            relief = lie(burnt_[1], 3.84)
            c, n = q + (c - q) * k, relief + (n - relief) * k
        save(c, f"hw_{name}_big_x.jpg", quality=88)
        bumps(np.dstack([ndimage.zoom(p, .5, order=1) for p in np.moveaxis(n, 2, 0)]), f"hw_{name}_big_x_n.jpg", quality=90)


# -- wood that burnt ---------------------------------------------------------------------------------------------

def char():
    S = 512
    g = gray(at("Bark001", "Color", S))
    g = step(g, .12, .72)
    low = 1 - step(ndimage.gaussian_filter(g, 1.2, mode="wrap"), .10, .46)
    warm = step(fog(S, S, (56, 56), 41), .46, .74)
    c = (.030 + .085 * g ** 1.4)[..., None] * rgb(1.0, .97, .95)
    ash = step(fog(S, S, (26, 26), 42, 5) + .35 * (g - .5), .60, 1.02)
    c = c + (rgb(.44, .425, .405) * (.5 + .5 * g)[..., None] - c) * (ash * step(g, .30, .85) * .80)[..., None]
    hot = low * warm
    heart = hot[..., None]
    c = c + (rgb(1.0, .40, .10) + rgb(0, .30, .18) * step(hot, .75, 1)[..., None] - c) * heart
    save(c, "hw_char_c.jpg", quality=92)
    save(np.repeat(heart, 3, 2), "hw_char_glow.jpg")
    save(at("Bark001", "NormalGL", S), "hw_char_n.jpg")


# -- bark --------------------------------------------------------------------------------------------------------

def bark():
    S, T = 2048, 1024
    c0, n0 = at("Bark001", "Color", T), at("Bark001", "NormalGL", T)

    def lay(flip, shift):
        c, n = (c0[:, ::-1], n0[:, ::-1] * rgb(-1, 1, 1) + rgb(1, 0, 0)) if flip else (c0, n0)
        return tuple(np.roll(np.tile(q, (2, 2, 1)), shift, (0, 1)) for q in (c, n))
    c, n = lay(False, (0, 0))
    # One gives way to the next along its cracks, so that no plate is seen twice.
    for flip, shift, seed, where in ((True, (390, 610), 3, .50), (False, (700, 430), 5, .58), (True, (130, 880), 9, .62)):
        c2, n2 = lay(flip, shift)
        m = step(fog(S, S, (110, 260), seed) + .30 * (gray(c2) - gray(c)), where - .05, where + .05)[..., None]
        c, n = c + (c2 - c) * m, n + (n2 - n) * m
    g = step(gray(c), .10, .80)[..., None]
    tone, warm = fog(S, S, (200, 420), 21)[..., None], fog(S, S, (60, 150), 22)[..., None]
    wood = rgb(.44, .385, .33) * (1 - warm) + rgb(.45, .335, .26) * warm
    # Corky and red a little way down in the furrows, black at the bottom of them, grey on the ridges.
    c = wood * (.16 + .98 * g) + rgb(.12, .045, .01) * np.exp(-((g - .32) / .16) ** 2) + rgb(.05, .055, .055) * step(g, .6, 1)
    c = c * (.80 + .36 * tone) * 1.17  # or it is black away from the fire
    save(np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).resize((T, T), Image.LANCZOS), np.float32) / 255, "hw_old_fir_c.jpg")
    q = n * 2 - 1
    q = np.dstack([ndimage.zoom(q[..., i], .5, order=1) for i in range(3)])
    bumps(q / 2 + .5, "hw_old_fir_n.jpg")
    moss, relief = at("Moss002", "Color", 512, 4), at("Moss002", "NormalGL", 512, 4)
    x, up = np.meshgrid(np.arange(S) / S, 1 - (np.arange(S) + .5) / S)
    side = .5 + .5 * np.cos(2 * math.pi * (x - .30))
    m = .55 * fog(S, S, (50, 100), 31, 5) + 1.05 * np.exp(-up / .13) + .42 * side ** 2 * step(up, .95, .25) - .16 * g[..., 0]
    m = (step(m, .62, .82) * step(up, .99, .80) * .94)[..., None]
    hue = fog(S, S, (40, 40), 32)[..., None]
    moss = olive(moss, hue) * .95
    c = c * (1 - .35 * step(up, .30, .0))[..., None]
    c, n = c + (moss - c) * m, n + (relief - n) * m
    save(c, "hw_fir_foot_big.jpg", quality=88)
    bumps(n, "hw_fir_foot_big_n.jpg", quality=88)


# -- leaves ------------------------------------------------------------------------------------------------------

def pieces(name, count, turn, least=110):
    """The leaves of a scan, each by itself, stalk down."""
    colour, mask = get(name, "Color").convert("RGB"), np.asarray(get(name, "Opacity").convert("L")) > least
    label, n = ndimage.label(ndimage.binary_closing(mask, iterations=2))
    boxes, size = ndimage.find_objects(label), ndimage.sum(mask, label, range(1, n + 1))
    out = []
    for i in sorted(np.argsort(-size)[:count]):
        box = tuple(slice(max(0, s.start - 2), s.stop + 2) for s in boxes[i])
        a = ((label[box] == i + 1) & mask[box]).astype(np.uint8) * 255
        im = Image.fromarray(np.dstack([np.asarray(colour)[box], a]), "RGBA")
        out.append(im.rotate(turn, expand=True, resample=Image.BICUBIC))
    return out


def tone(im, k, tint=(1, 1, 1), plain=0):
    a = np.asarray(im).astype(np.float32)
    g = (a[..., :3] @ rgb(.3, .59, .11))[..., None]
    a[..., :3] = np.clip((a[..., :3] + (g - a[..., :3]) * plain) * k * rgb(*tint), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def put(sheet, im, root, ang, long):
    """Lays a leaf with its stalk at root, pointing ang degrees from up, clockwise."""
    k = long / im.height
    im = im.resize((max(2, round(im.width * k)), max(2, round(im.height * k))), Image.LANCZOS)
    big = Image.new("RGBA", (im.height * 2 + im.width,) * 2, (0, 0, 0, 0))
    big.paste(im, (big.width // 2 - im.width // 2, big.height // 2 - im.height))
    big = big.rotate(-ang, resample=Image.BICUBIC)
    whole = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
    whole.paste(big, (round(root[0] - big.width / 2), round(root[1] - big.height / 2)))
    sheet.alpha_composite(whole)


def keep(im, name):
    a = np.asarray(im).copy()
    near = ndimage.distance_transform_edt(a[..., 3] < 160, return_distances=False, return_indices=True)
    a[..., :3] = a[..., :3][tuple(near)]
    Image.fromarray(a, "RGBA").save(OUT / name, optimize=True)
    print(name, a.shape, f"{(a[..., 3] > 128).mean():.2f} of it is leaf")


def cell(im, w, h, fill=.95):
    k = min(w * fill / im.width, h * fill / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(im, ((w - im.width) // 2, h - im.height - round(h * (1 - fill) / 2)))
    return out


def litter():
    fir, maple, oak = pieces("LeafSet019", 3, 90), pieces("LeafSet021", 8, 0), pieces("LeafSet030", 16, 90)
    sticks = pieces("StickSet001", 6, 0)
    print("sizes", [i.size for i in fir + sticks], [i.size for i in maple[:4]], [i.size for i in oak[:4]])
    pick = [tone(fir[0], .95, (1.5, .82, .55), .75), tone(fir[1], .80, (1.45, .86, .62), .8), tone(fir[0], .85, (1.05, .95, .8), .25), tone(fir[2], .75, (1.4, .84, .6), .8),
            tone(maple[0], .74, (1, .84, .55)), tone(maple[3], .62, (1, .70, .55)), tone(maple[6], .78, (1, .90, .5)), tone(maple[4], .45, (1, .72, .7)),
            tone(oak[1], .72), tone(oak[5], .72), tone(oak[9], .60), tone(oak[12], .66),
            tone(sticks[0], .62), tone(sticks[2], .55), tone(sticks[3], .62), tone(sticks[5], .58)]
    out = Image.new("RGBA", (1024, 1024))
    for i, im in enumerate(pick):
        out.paste(cell(im, 256, 256), (256 * (i % 4), 256 * (i // 4)))
    keep(out, "hw_litter_cut.png")


def fronds():
    a = np.asarray(Image.open(OUT / "hw_fern_cut.png").convert("RGBA"))
    label, n = ndimage.label(ndimage.binary_dilation(a[..., 3] > 100, iterations=2))
    boxes = ndimage.find_objects(label)
    size = ndimage.sum(a[..., 3] > 100, label, range(1, n + 1))
    got = []
    for i in np.argsort(-size)[:5]:
        b = boxes[i]
        q = a[b].copy()
        q[..., 3] = np.where(label[b] == i + 1, q[..., 3], 0)
        got.append(Image.fromarray(q, "RGBA"))
    got.sort(key=lambda im: -im.height)
    print("fronds", [im.size for im in got])
    out = Image.new("RGBA", (1024, 1024))
    pick = [tone(got[0], .92, (.92, 1, .9), .1), tone(got[1], .86, (.92, 1, .95), .1), tone(got[2], .92, (.95, 1, .9), .1), tone(got[0], .85, (1.5, .92, .55), .9)]
    for i, im in enumerate(pick):
        im = im.resize((round(im.width * 1000 / im.height), 1000), Image.LANCZOS)
        im = im if im.width < 250 else im.resize((250, 1000), Image.LANCZOS)
        out.paste(im, (256 * i + 128 - im.width // 2, 12))
    keep(out, "hw_frond_cut.png")


if __name__ == "__main__":
    all_ = (duff, floor, char, bark, litter, fronds)
    for f in [f for f in all_ if f.__name__ in sys.argv[1:]] or all_:
        f()
