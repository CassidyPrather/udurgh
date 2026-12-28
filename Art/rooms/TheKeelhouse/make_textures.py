"""The Keelhouse's pictures. Paint and rope come from ambientCG and wood and bark from Poly Haven, all by way of the CC0
mirror. Here they are made smaller, and most of their colour is taken out, so that one picture serves every colour of paint.
The canvas and the beards on the trees are drawn. What is far off is make_far.py's.

    uv run --no-project --with pillow --with numpy python Art/rooms/TheKeelhouse/make_textures.py [trunk hull ...]
"""
import os
import pathlib
import sys
import urllib.request

import numpy as np
from PIL import Image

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
    """What grows on the rocks, and nothing else now: bark with nearly all its colour gone."""
    a = array(haven("bark_bluegum", "diff"), 1024)
    lum = grey(a)
    lo, hi = np.percentile(lum, (.5, 99.5))
    v = np.clip((lum - lo) / (hi - lo), 0, 1) ** .55
    ramp = ((104, 88, 104), (176, 158, 170), (222, 212, 214), (246, 240, 234))
    save(np.stack([np.interp(v, (0, .4, .75, 1), [c[i] / 255 for c in ramp]) for i in range(3)], -1), "pearl_c")
    save(array(haven("bark_bluegum", "nor_gl"), 1024), "pearl_n")


def cloud(size, across, along=None, power=2.0, seed=0):
    """Noise that goes on where it left off at every side: lumps about 1/across of the picture wide and 1/along tall. 0 to 1."""
    rnd, along = np.random.default_rng(seed), along or across
    fx, fy = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.fftfreq(size) * size)
    far = np.sqrt((fx / across) ** 2 + (fy / along) ** 2)
    a = np.fft.ifft2(np.fft.fft2(rnd.standard_normal((size, size))) / (1 + far ** power)).real
    lo, hi = np.percentile(a, (1, 99))
    return np.clip((a - lo) / (hi - lo), 0, 1)


step = lambda a, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((a - lo) / (hi - lo), 0, 1))
twice = lambda a: np.tile(a, (2, 2, 1))


def blur(a, r):
    """Round and round, as the picture itself goes."""
    f = np.fft.fftfreq(len(a))
    g = np.exp(-2 * (np.pi * r) ** 2 * (f[:, None] ** 2 + f[None] ** 2))
    return np.fft.ifft2(np.fft.fft2(a) * g).real


def slope(h):
    """A height, in points of the picture, as the two sideways parts of a normal, green up."""
    return (np.roll(h, 1, 1) - np.roll(h, -1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2


def normal(x, y):
    n = np.stack([x, y, np.ones_like(x)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5


def leaning(a):
    """The sideways parts out of somebody else's normal map."""
    v = a * 2 - 1
    z = np.maximum(v[..., 2], .2)
    return v[..., 0] / z, v[..., 1] / z


def trunk():
    """A tree that died standing in the sea: some of its bark is on it yet, in shaggy plates, and where that has come away the wood
    is bare and silver, with long cracks. The grain runs up."""
    n = 2048
    shag, wood_ = twice(array(haven("bark_willow_02", "diff"), n // 2)), twice(array(haven("rough_wood", "diff"), n // 2))
    sx, sy = leaning(twice(array(haven("bark_willow_02", "nor_gl"), n // 2)))
    wx, wy = leaning(twice(array(haven("rough_wood", "nor_gl"), n // 2)))
    s, w = grey(shag), grey(wood_)
    s, w = (np.clip((q - np.percentile(q, 1)) / (np.percentile(q, 99) - np.percentile(q, 1)), 0, 1) for q in (s, w))
    # The bark comes off in long tatters, and its own plates decide where it tears.
    where = -.045 + .72 * cloud(n, 5, 1.6, 2.4, 3) + .28 * cloud(n, 26, 8, 2.0, 4) + .16 * (blur(s, 5) - .5)
    on = step(where, .505, .525)
    lip = blur(on, 3.5)                             # how thick it is at its edge
    under = np.clip(blur(np.roll(on, 9, 0), 9) - on, 0, 1)   # and the shade below that
    ex, ey = slope(lip * 13)
    check = step(cloud(n, 90, 2.6, 2.2, 6), .80, .90) * (1 - on) * step(cloud(n, 6, 3, 2, 7), .35, .6)
    cx, cy = slope(blur(check, 1.4) * -6)
    ramp = lambda v, keys, cols: np.stack([np.interp(v, keys, [int(c[i:i + 2], 16) / 255 for c in cols]) for i in (0, 2, 4)], -1)
    bark_ = ramp(s ** .9, (0, .3, .65, 1), ("453a48", "877a86", "bbb0b6", "e8e0de"))
    bare = ramp(w ** .75, (0, .35, .7, 1), ("6c626c", "b3a8ae", "ddd4d4", "f6f0ea"))
    # Bare wood is never all one age: where the bark went last it is darker, and pink.
    bare *= (1 - .30 * step(blur(on, 26), .12, .6))[..., None] * (np.array([1, .93, .92]) + .07 * cloud(n, 4, 2, 2, 9)[..., None])
    bare *= (1 - .62 * blur(check, .8))[..., None]
    c = bark_ * on[..., None] + bare * (1 - on[..., None])
    c *= (1 - .55 * under * (1 - on))[..., None] * (.86 + .22 * cloud(n, 7, 3, 2, 11))[..., None]
    save(c, "trunk_big", 88)
    save(normal(sx * 1.15 * on + wx * .55 * (1 - on) + ex + cx, sy * 1.15 * on + wy * .55 * (1 - on) + ey + cy), "trunk_big_n", 88)


RIVETS, LAPS = 16, (.4751, .9751)      # TheKeelhouse.py puts them there: so many to a picture, and at these heights in it


def hull():
    """Iron plate that has been painted every spring for sixty years, white here, for a tint: brush marks, old chips painted over, new
    ones down to the primer and the iron, and rust that runs from the rivets. A picture is two courses of plate high."""
    n = 2048
    rnd = np.random.default_rng(5)
    y, x = np.mgrid[0:n, 0:n]
    a = array(ambient("PaintedMetal010", "Color"), n)
    bare = np.clip((a[..., 0] - a[..., 2] - .02) / .16, 0, 1)
    old = blur((bare > .4).astype(float), 1.2)
    keep = step(cloud(n, 6, 6, 2, 21), .66, .82)     # most of the chips have been painted over since
    chip = step(old * keep, .35, .6)
    ring = np.clip(step(blur((old * keep > .4).astype(float), 5), .12, .3) - chip, 0, 1)
    brush = cloud(n, 420, 14, 1.6, 22) - .5
    coat = cloud(n, 5, 7, 2.2, 23)
    lum = .86 + .10 * (coat - .5) + .05 * brush
    # It weeps: from each rivet a little, from some of them a lot, and from the edge of every chip.
    weep = np.zeros((n, n))
    for lap in LAPS:
        for i in range(RIVETS):
            much, long, wide = rnd.random() ** 2.2, rnd.uniform(.05, .32), rnd.uniform(5, 13)
            cx, top = (i + .5) * n / RIVETS + rnd.uniform(-4, 4), n * (1 - lap)
            for k in range(3):
                dx = (x - cx - rnd.uniform(-9, 9) + n / 2) % n - n / 2
                dy = (y - top) % n
                run = np.clip(1 - dy / (n * long * rnd.uniform(.4, 1)), 0, 1)
                weep = np.maximum(weep, np.exp(-(dx / (wide * (.35 + .5 * run))) ** 2) * run ** 1.3 * step(dy, 0, 14) * (.18 + .80 * much) * rnd.uniform(.5, 1))
    down, carried = np.zeros((n, n)), np.zeros(n)
    for _ in range(2):
        for q in range(n):
            carried = np.maximum(carried * .9935, chip[q])
            down[q] = carried
    down = blur(down * (.35 + .65 * cloud(n, 160, 3, 2, 24)), 1.6)
    weep = np.clip(np.maximum(weep, .62 * down) * (.55 + .75 * cloud(n, 130, 8, 1.8, 25)), 0, 1)
    c = lum[..., None] * np.array([1, .985, .965])
    c = c * (1 - .80 * weep[..., None]) + np.array([.36, .20, .13]) * .80 * weep[..., None]
    c = c * (1 - ring[..., None]) + np.array([.93, .80, .70]) * .92 * ring[..., None]
    iron = (.75 + .5 * cloud(n, 120, 120, 1.5, 26))[..., None] * np.array([.30, .19, .15])
    c = c * (1 - chip[..., None]) + iron * chip[..., None]
    c *= (1 - .16 * step(cloud(n, 9, 9, 1.4, 27), .6, .95))[..., None]     # where hands and shoulders and salt have been
    save(c, "hull_big", 90)
    h = 5.0 * blur(cloud(n, 7, 8, 3.2, 28), 14) * 9 + 1.1 * brush - 2.6 * blur(chip, 1.1) - 1.2 * blur(old, 1.6) + .5 * cloud(n, 300, 300, 1.2, 29)
    save(normal(*(v * .62 for v in slope(h))), "hull_big_n", 90)


def canvas():
    """Awning canvas, white, for a tint: a plain weave with slubs in it, the creases it was folded in all winter, spots of mildew,
    and the tide lines of a good many showers. The warp runs up."""
    n = 1024
    y, x = np.mgrid[0:n, 0:n]
    rnd = np.random.default_rng(8)
    k = 128                                             # threads to a picture
    u, v = x * k / n, y * k / n
    over = np.where((np.floor(u) + np.floor(v)) % 2 == 0, 1, -1)
    warp, weft = np.abs(np.sin(np.pi * u)) ** .7, np.abs(np.sin(np.pi * v)) ** .7
    slub = np.repeat(rnd.uniform(.0, 1, k) ** 3, n // k)[None] * cloud(n, 200, 5, 2, 31) + np.repeat(rnd.uniform(0, 1, k) ** 3, n // k)[:, None] * cloud(n, 5, 200, 2, 32)
    weave = warp * weft * (1 + .18 * over)
    crease = sum(np.exp(-(((y if j % 2 else x) - n * at + 6 * (cloud(n, 6, 6, 3, 40 + j) - .5) + n / 2) % n - n / 2) ** 2 / 14) for j, at in enumerate((.25, .25, .75, .75)))
    lum = .76 + .08 * weave + .10 * slub + .05 * (cloud(n, 5, 4, 2.2, 33) - .5)
    ring = cloud(n, 3.2, 3.2, 3, 34)
    tide_ = sum(np.exp(-((ring - at) / .010) ** 2) * m for at, m in ((.70, .5), (.755, .9), (.80, .4))) + .35 * step(ring, .70, .8)
    spots = step(cloud(n, 120, 120, 2.2, 35), .80, .97) * step(cloud(n, 4, 4, 2.5, 36), .55, .85)
    c = lum[..., None] * np.array([1, .985, .955])
    c *= 1 - .17 * tide_[..., None] * np.array([.7, 1, 1.5])
    c *= 1 - .34 * blur(spots, 1.6)[..., None]
    c *= 1 - .10 * crease[..., None]
    save(c, "sail_c", 90)
    save(normal(*(q * .55 for q in slope(1.5 * weave + 1.3 * slub + 2.2 * crease + 46 * blur(cloud(n, 4, 3, 3, 37), 10) * .35))), "sail_n", 88)


def beards():
    """What hangs on dead branches where the air is always wet: old man's beard, in four hanks, side by side."""
    w, h, big = 256, 1024, 2
    from PIL import ImageDraw
    rnd = np.random.default_rng(12)
    sheet = Image.new("RGBA", (4 * w * big, h * big), (120, 128, 118, 0))
    for cell in range(4):
        one = Image.new("RGBA", (w * big, h * big), (120, 128, 118, 0))
        d = ImageDraw.Draw(one)
        for layer in range(3):                          # the dark ones behind, the pale ones in front
            for _ in range((34, 30, 22)[layer]):
                x0 = w * big * (.5 + rnd.normal(0, .15))
                long = h * big * rnd.uniform(.30, .97) * (1 - .9 * abs(x0 / (w * big) - .5))
                bend, ph, thick = rnd.normal(0, .06) * w * big, rnd.uniform(0, 6), rnd.uniform(3.6, 7.5) * big
                pts, x = [], x0
                for j in range(41):
                    t = j / 40
                    x = x0 + bend * t * t * 2 + 7 * big * np.sin(ph + t * 9) * t + rnd.normal(0, .7) * big
                    pts.append((np.clip(x, 8 * big, (w - 8) * big), 4 * big + t * long))
                g = (62, 104, 156)[layer] + rnd.uniform(-14, 14)
                for j in range(40):
                    t = j / 40
                    r = max(1.2 * big, thick * (1 - t) ** .6 / 2 * (1 + .35 * np.sin(j * 1.9 + ph)))
                    e = g * (.72 + .28 * min(1, t * 5))
                    d.line([pts[j], pts[j + 1]], fill=(int(e * .95), int(e * 1.02), int(e * .92), 255), width=int(round(r * 2)))
                    if layer and j % 5 == 2 and rnd.random() < .5:        # they fork
                        s = rnd.choice((-1, 1)) * rnd.uniform(6, 16) * big
                        d.line([pts[j], (np.clip(pts[j][0] + s, 8 * big, (w - 8) * big), pts[j][1] + rnd.uniform(26, 60) * big)], fill=(int(e * .85), int(e * .92), int(e * .82), 255), width=int(2.4 * big))
        sheet.paste(one, (cell * w * big, 0))
    a = np.asarray(sheet, float) / 255
    a = a.reshape(h, big, 4 * w, big, 4)
    alpha = a[..., 3].mean((1, 3))
    c = (a[..., :3] * a[..., 3:]).sum((1, 3)) / np.maximum(a[..., 3:].sum((1, 3)), 1e-3)
    known = (alpha > .1).astype(float)
    c *= known[..., None]
    for _ in range(24):                                 # under what is cut away, the colour next to it
        s, k = (sum(np.roll(q, m, (0, 1)) for m in ((0, 1), (0, -1), (1, 0), (-1, 0))) for q in (c, known))
        new = (known == 0) & (k > 0)
        c[new], known[new] = s[new] / k[new][..., None], 1
    c[known == 0] = (.36, .39, .35)
    Image.fromarray((np.clip(np.dstack([c, alpha]), 0, 1) * 255).astype("uint8")).save(OUT / "beard_cut.png", optimize=True)


ALL = dict(paint=paint, wood=wood, rope=rope, bark=bark, trunk=trunk, hull=hull, canvas=canvas, beards=beards)
if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or ALL:
        ALL[name]()
