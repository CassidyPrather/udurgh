"""The apartment's own cloths and its wood. Run once: python Art/rooms/Apartment/make_textures.py (needs numpy and Pillow).
Every one of them repeats, and all of them are drawn here."""
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/Apartment/Textures"
rng = np.random.default_rng(7)


def cloud(w, h, cells, octaves=4, squash=(1, 1)):
    """Noise that repeats, from -1 to 1."""
    out, amp = np.zeros((h, w)), 1.0
    for o in range(octaves):
        cx, cy = max(1, int(cells * squash[0] * 2 ** o)), max(1, int(cells * squash[1] * 2 ** o))
        g = rng.standard_normal((cy, cx))
        x, y = np.arange(w) * cx / w, np.arange(h) * cy / h
        x0, y0 = x.astype(int), y.astype(int)
        fx, fy = x - x0, y - y0
        fx, fy = fx * fx * (3 - 2 * fx), (fy * fy * (3 - 2 * fy))[:, None]
        a, b = g[y0 % cy][:, x0 % cx], g[y0 % cy][:, (x0 + 1) % cx]
        c, d = g[(y0 + 1) % cy][:, x0 % cx], g[(y0 + 1) % cy][:, (x0 + 1) % cx]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        amp *= .5
    return out / np.abs(out).max()


def save(name, a):
    OUT.mkdir(parents=True, exist_ok=True)
    im = a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.convert("RGB").save(OUT / (name + "_c.jpg"), quality=90)


def blend(*stops):
    """Colours at positions from 0 to 1, for an array."""
    at = [s[0] for s in stops]
    return lambda t: np.stack([np.interp(t, at, [s[1][k] for s in stops]) for k in range(3)], -1)


def wood(n=1024):
    """Planed wood, its grain running up the picture. Pale, so that a room can stain it."""
    x = np.arange(n)[None, :] / n
    bend = cloud(n, n, 3, 3, (1, .5)) * .035
    rings = np.sin(2 * math.pi * (x + bend) * 9) * .5 + np.sin(2 * math.pi * (x + bend * 1.3) * 23 + 1) * .25
    fine = cloud(n, n, 96, 2, (1.6, .03))
    pores = np.clip(cloud(n, n, 128, 1, (2, .12)) - .45, 0, 1)
    t = .5 + .22 * rings + .16 * fine + .12 * cloud(n, n, 2, 2, (1, .4)) - .5 * pores
    save("apt_wood", blend((0, (150, 118, 88)), (.5, (205, 172, 136)), (1, (232, 205, 172)))(np.clip(t, 0, 1)))


def threads(n, every=4, depth=.06):
    i = np.arange(n)
    warp, weft = np.sin(2 * math.pi * i / every)[None, :], np.sin(2 * math.pi * i / every)[:, None]
    return 1 - depth + depth * warp * weft + depth * .5 * cloud(n, n, 200, 1)


def galaxy(n=512):
    a, b = cloud(n, n, 2, 3), cloud(n, n, 3, 2)
    base = blend((0, (70, 80, 178)), (.35, (104, 110, 206)), (.6, (150, 120, 208)), (.8, (206, 142, 206)), (1, (232, 176, 214)))(np.clip(a * .5 + .5, 0, 1))
    teal = np.clip(b - .1, 0, 1)[..., None] * 1.3
    out = base * (1 - np.clip(teal, 0, .8)) + np.array((86, 178, 196)) * np.clip(teal, 0, .8)
    save("apt_galaxy", out * threads(n)[..., None])


def bunnies(n=1024):
    """Rabbits' faces on a cream cloth, half a step over on every other row."""
    k = 2
    im = Image.new("RGB", (n * k, n * k), (244, 238, 226))
    d = ImageDraw.Draw(im)
    step = n * k // 4
    line, pink, blush = (120, 96, 98), (236, 150, 160), (244, 184, 184)

    def face(cx, cy, tilt):
        s = step * .30
        layer = Image.new("RGBA", (step * 2, step * 2), (0, 0, 0, 0))
        q = ImageDraw.Draw(layer)
        o = step
        for e in (-1, 1):
            q.ellipse((o + e * s * .42 - s * .24, o - s * 1.55, o + e * s * .42 + s * .24, o - s * .25), fill=(255, 253, 248), outline=line, width=6)
            q.ellipse((o + e * s * .42 - s * .11, o - s * 1.36, o + e * s * .42 + s * .11, o - s * .5), fill=pink)
        q.ellipse((o - s, o - s * .72, o + s, o + s * .78), fill=(255, 253, 248), outline=line, width=6)
        q.ellipse((o - s * .72, o - s * .52, o + s * .72, o + s * .2), fill=(255, 253, 248))
        for e in (-1, 1):
            q.ellipse((o + e * s * .42 - 9, o - s * .02 - 11, o + e * s * .42 + 9, o - s * .02 + 11), fill=line)
            q.ellipse((o + e * s * .62 - 24, o + s * .24 - 13, o + e * s * .62 + 24, o + s * .24 + 13), fill=blush)
        q.polygon([(o - 9, o + s * .16), (o + 9, o + s * .16), (o, o + s * .25)], fill=pink)
        q.arc((o - 22, o + s * .2, o, o + s * .2 + 22), 0, 180, fill=line, width=4)
        q.arc((o, o + s * .2, o + 22, o + s * .2 + 22), 0, 180, fill=line, width=4)
        layer = layer.rotate(tilt, resample=Image.BICUBIC)
        for ox in (-n * k, 0, n * k):
            for oy in (-n * k, 0, n * k):
                im.paste(layer, (int(cx - step + ox), int(cy - step + oy)), layer)
    for j in range(4):
        for i in range(4):
            face((i + .5 * (j % 2) + .25) * step, (j + .55) * step, float(rng.uniform(-9, 9)))
    a = np.asarray(im.resize((n, n), Image.LANCZOS), float)
    save("apt_bunnies", a * threads(n)[..., None])


def mosaic(n=512):
    """Blue and white triangles."""
    im = Image.new("RGB", (n * 2, n * 2))
    d = ImageDraw.Draw(im)
    shades = [(28, 58, 124), (44, 90, 172), (76, 128, 206), (142, 178, 228), (214, 226, 242), (240, 240, 236)]
    m = 8
    s = n * 2 / m
    for j in range(m):
        for i in range(m):
            a, b, c, e = (i * s, j * s), ((i + 1) * s, j * s), ((i + 1) * s, (j + 1) * s), (i * s, (j + 1) * s)
            for tri in (((a, b, c), (a, c, e)) if (i + j) % 2 else ((a, b, e), (b, c, e))):
                d.polygon(tri, fill=shades[int(rng.integers(len(shades)))])
    save("apt_mosaic", im.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.4)))


def quilt(n=512):
    """The bedspread: sea green, a little uneven, woven."""
    t = np.clip(cloud(n, n, 5, 4) * .5 + .5, 0, 1)
    # Two squares each way, sewn along every edge: a crease with stitches in it.
    x = np.arange(n) / n
    near = lambda k: np.abs((k * 2 + .5) % 1 - .5) / 2 * n
    a, b = near(x)[None, :], near(x)[:, None]
    crease = 1 - .30 * np.exp(-(np.minimum(a, b) / 4.5) ** 2)
    dash = ((np.arange(n) // 7) % 2)
    stitch = ((a < 1.1) & (dash[:, None] > 0)) | ((b < 1.1) & (dash[None, :] > 0))
    c = blend((0, (112, 158, 164)), (1, (128, 172, 176)))(t) * (crease * threads(n, 8, .02))[..., None]
    save("apt_quilt", np.where(stitch[..., None], np.array((176, 208, 206)), c))


def sheet(n=512):
    """White cotton, slept in."""
    save("apt_sheet", 243 * threads(n, 4, .022)[..., None] * np.ones(3) + 5 * cloud(n, n, 4, 3)[..., None])


wood()
galaxy()
bunnies()
mosaic()
quilt()
sheet()
