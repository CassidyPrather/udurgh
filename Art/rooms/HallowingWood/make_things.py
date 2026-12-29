"""Draws what the small things in the camp wear: run with
    uv run --no-project --with pillow --with numpy --with scipy python Art/rooms/HallowingWood/make_things.py

hw_ware_x.jpg       enamel with its flecks and chips, for three mugs, the kettle and its lid; cocoa; the cap of a fly agaric; vinyl. camp.py has
                    the same places under the same names
hw_flannel_c.jpg    what the sleeping bags are lined with, 36 cm of it, and _n, how it is woven
"""
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

TEX = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/HallowingWood/Textures"
S = 1024
rng = np.random.default_rng(12)
hexed = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
BLUE, RED, CREAM = "#2f5f73", "#9c2f20", "#e6dcc4"
# Left, top, right, bottom, as in camp.py.
CELLS = dict(mug0=(4, 4, 508, 166), mug1=(4, 174, 508, 336), mug2=(4, 344, 508, 506), kettle=(4, 712, 1020, 1020), lid=(516, 4, 700, 188), cocoa=(708, 4, 892, 188),
             cap=(516, 196, 828, 508), vinyl=(4, 516, 508, 704), cap2=(836, 196, 1020, 380))


def fog(h, w, size, octaves=3, round_=True):
    """Noise that joins up from side to side, about 0, mostly within 1."""
    out = 0
    for o in range(octaves):
        out = out + ndimage.gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), size / 2 ** o, mode=("nearest", "wrap" if round_ else "nearest")) * size / 2 ** o * .6 ** o
    return (out - out.mean()) / out.std() / 2


def dots(h, w, many, small, big, long=1.6):
    """Flecks, each its own size and shape, as a mask. It joins up from side to side."""
    K = 4
    im = Image.new("L", (w * K, h * K))
    d = ImageDraw.Draw(im)
    for _ in range(many):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), small + (big - small) * rng.random() ** 3
        n, turn, thin = 7, rng.uniform(0, 7), rng.uniform(1, long)
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = r * rng.uniform(.65, 1.2)
            u, v = math.cos(a) * k * thin, math.sin(a) * k
            pts.append((u * math.cos(turn) - v * math.sin(turn), u * math.sin(turn) + v * math.cos(turn)))
        for off in (-w, 0, w):
            if -9 < x + off < w + 9:
                d.polygon([((x + off + u) * K, (y + v) * K) for u, v in pts], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def chips(c, many, where, big=5.0):
    """Knocks that went through to the iron, which has rusted since. where(): a height, from 0 at the top."""
    h, w = c.shape[:2]
    y, x = np.mgrid[:h, :w].astype(np.float32)
    rough = fog(h, w, 3, 2)
    for _ in range(many):
        cx, cy, r = rng.uniform(0, w), where() * h, big * rng.uniform(.35, 1) ** 1.4
        dx = np.minimum(np.abs(x - cx), w - np.abs(x - cx))
        d = np.hypot(dx / rng.uniform(1, 1.7), y - cy) / r + .30 * rough
        for lim, colour, k in ((1.55, hexed("#c9c3b6"), .55), (1.18, hexed("#5e2f1b"), .9), (.86, hexed("#1b1614"), .95)):
            m = (1 - step(d, lim - .22, lim))[..., None] * k
            c[:] = c + (colour - c) * m


def enamel(h, w, colour, fleck, many, small=.45, big=1.9):
    c = np.ones((h, w, 3), np.float32) * hexed(colour)
    c = c * (1 + .07 * fog(h, w, 26))[..., None]
    c = c + (hexed(fleck) - c) * (dots(h, w, many, small, big) * .88)[..., None]
    return c


def round_(n):
    y, x = np.mgrid[:n, :n].astype(np.float32)
    x, y = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
    return np.hypot(x, y), np.arctan2(y, x)


sheet = np.ones((S, S, 3), np.float32) * hexed(CREAM) * .8


def lay(name, c):
    """Into its place, and a few points over the edge of it, for when it is seen from afar."""
    x0, y0, x1, y1 = CELLS[name]
    assert c.shape[:2] == (y1 - y0, x1 - x0), (name, c.shape)
    p = 4
    sheet[max(0, y0 - p):y1 + p, max(0, x0 - p):x1 + p] = np.pad(c, ((min(p, y0), p), (min(p, x0), p), (0, 0)), "edge")[:S - max(0, y0 - p), :S - max(0, x0 - p)]


for i, (colour, fleck, many) in enumerate(((BLUE, "#d6dcd8", 900), (RED, "#e8d3c0", 760), (CREAM, "#3b5560", 620))):
    c = enamel(162, 504, colour, fleck, many)
    # From the lip a drip or two, and a ring where it stood in the wet.
    chips(c, 7, lambda: rng.uniform(.0, .05), 4.6)
    chips(c, 5, lambda: rng.uniform(.93, 1.0), 4.0)
    chips(c, 2, lambda: rng.uniform(.2, .8), 2.6)
    y = np.linspace(0, 1, 162)[:, None, None]
    c = c * (1 - .16 * step(y, .82, 1.0))
    lay(f"mug{i}", c)

# The kettle: from the lid down to the seam at its foot, and what years of fires have left on it.
h, w = 308, 1016
c = enamel(h, w, BLUE, "#d6dcd8", 2600, .5, 1.9)
chips(c, 9, lambda: rng.uniform(.0, .03), 5)
chips(c, 9, lambda: rng.uniform(.90, .97), 6)
chips(c, 3, lambda: rng.uniform(.2, .7), 3.4)
y = np.linspace(0, 1, h)[:, None]
lick = fog(1, w, 34, 3)[0][None, :]
fine = fog(h, w, 7, 3)
soot = step(y + .115 * lick + .05 * fine, .60, 1.02)
brown = step(y + .16 * lick + .05 * fine, .42, .95) * .45
c = c * (1 - brown[..., None] * (1 - hexed("#8a6a48")))
c = c + (hexed("#15120f") * (1 + .5 * fine[..., None]) - c) * (soot * .93)[..., None]
lay("kettle", c)
n = 184
r, a = round_(n)
c = enamel(n, n, BLUE, "#d6dcd8", 330, .5, 1.8)
c = c * (1 - .20 * np.exp(-((r - .30) / .05) ** 2))[..., None]
for _ in range(6):
    t = rng.uniform(0, 7)
    d = np.hypot((np.cos(a) * r - math.cos(t) * .955) * 1.0, np.sin(a) * r - math.sin(t) * .955) * n / 2 / rng.uniform(2.4, 4.8) + .3 * fog(n, n, 3, 2)
    for lim, colour, k in ((1.5, "#c9c3b6", .5), (1.15, "#5e2f1b", .9), (.8, "#1b1614", .95)):
        c = c + (hexed(colour) - c) * ((1 - step(d, lim - .2, lim)) * k)[..., None]
lay("lid", c)

# Cocoa that was stirred: a paler skin of froth drawn round into the middle, bubbles along the edge.
swirl = np.sin(a * 2 + 5.2 * r + 2.2 * fog(n, n, 22, 3, False)) * .5 + .5
froth = step(swirl * (1 - .35 * r) + .30 * fog(n, n, 6, 3, False), .55, .95) * .75
froth = np.maximum(froth, step(r + .035 * fog(n, n, 5, 2, False), .86, .94))
c = hexed("#3d2114") * (1 + .10 * fog(n, n, 20))[..., None]
c = c + (hexed("#a47a56") - c) * (froth * .85)[..., None]
b = Image.new("L", (n * 4, n * 4))
d = ImageDraw.Draw(b)
for _ in range(210):
    t, k, s = rng.uniform(0, 7), 1 - .16 * rng.random() ** 1.6 - .015, rng.uniform(.8, 3.0)
    x_, y_ = (.5 + math.cos(t) * k / 2) * n * 4, (.5 + math.sin(t) * k / 2) * n * 4
    d.ellipse((x_ - s * 4, y_ - s * 4, x_ + s * 4, y_ + s * 4), outline=255, width=3)
b = np.asarray(b.resize((n, n), Image.LANCZOS), np.float32) / 255
c = c + (hexed("#d9b48c") - c) * (b * .8)[..., None]
lay("cocoa", c)

# The cap of a fly agaric from above, as far as its rim: redder in the middle, orange where it thins, fine lines at the rim, and what is left
# of the veil in rings, small towards the edge. The large pieces of it stand up, and are made in camp.py.
for name, n, many in (("cap", 312, 150), ("cap2", 184, 90)):
    r, a = round_(n)
    c = hexed("#a81a10") + (hexed("#cf4316") - hexed("#a81a10")) * step(r + .10 * fog(n, n, 30, 3, False), .45, 1.0)[..., None]
    c = c * (1 - .16 * (np.sin(a * 58) * .5 + .5) * step(r, .86, .97))[..., None] * (1 + .10 * fog(n, n, 9, 3, False))[..., None]
    w_, K = Image.new("L", (n * 4, n * 4)), 4
    d = ImageDraw.Draw(w_)
    for i in range(many):
        k = math.sqrt((i + .5) / many) * .97
        t = i * 2.39996 + rng.uniform(-.25, .25)
        s = (.062 - .034 * k) * rng.uniform(.45, 1.15) * n / 2 * K
        pts = []
        for j in range(8):
            q = 2 * math.pi * j / 8
            z = s * rng.uniform(.6, 1.2)
            u, v = math.cos(q) * z * (1 - .35 * k), math.sin(q) * z * 1.15
            pts.append(((.5 + math.cos(t) * k / 2) * n * K + u * math.cos(t) - v * math.sin(t), (.5 + math.sin(t) * k / 2) * n * K + u * math.sin(t) + v * math.cos(t)))
        d.polygon(pts, fill=255)
    m = np.asarray(w_.resize((n, n), Image.LANCZOS), np.float32) / 255
    under = np.roll(ndimage.gaussian_filter(m, n / 160), (1, 1), (0, 1))
    c = c * (1 - .45 * under * (1 - m))[..., None]
    c = c + (hexed("#eee2c6") * (1 + .10 * fog(n, n, 2, 2))[..., None] - c) * m[..., None]
    lay(name, c)

# Vinyl: white, to be tinted. A welded seam down both of the long sides, scuffs, and mud that dried.
h, w = 188, 504
c = np.ones((h, w, 3), np.float32) * .965
y, x = np.mgrid[:h, :w].astype(np.float32)
weld = np.minimum(y, h - 1 - y)
c = c * (1 - .20 * np.exp(-((weld - 6) / 1.6) ** 2) - .05 * (weld < 5))[..., None]
im = Image.new("L", (w * 4, h * 4))
d = ImageDraw.Draw(im)
for _ in range(46):
    x_, y_, t, l = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(-.7, .7), rng.uniform(6, 46)
    d.line((x_ * 4, y_ * 4, (x_ + math.cos(t) * l) * 4, (y_ + math.sin(t) * l) * 4), fill=int(rng.uniform(40, 150)), width=int(rng.integers(1, 4)))
c = c * (1 - .20 * np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255)[..., None]
dirt = step(fog(h, w, 16, 5, False), .0, 1.6) * .34
c = c * (1 - dirt[..., None] * (1 - hexed("#6e5a42")))
lay("vinyl", c)
Image.fromarray((np.clip(sheet, 0, 1) * 255 + .5).astype(np.uint8)).save(TEX / "hw_ware_x.jpg", quality=92)

# Flannel: a tartan of four colours, brushed, on a twill.
n = 512
bands = [("#77735f", 46), ("#2e342e", 26), ("#77735f", 14), ("#2e342e", 26), ("#4c5b47", 60), ("#d8cda8", 4), ("#4c5b47", 60), ("#262b31", 52), ("#8f3a28", 5), ("#262b31", 52), ("#4c5b47", 26), ("#2e342e", 12), ("#4c5b47", 26)]
k = n / sum(b[1] for b in bands)
line, i = np.zeros((n, 3), np.float32), 0.
for colour, wide in bands:
    line[round(i):round(i + wide * k)] = hexed(colour)
    i += wide * k
warp, weft = np.broadcast_to(line[None, :], (n, n, 3)), np.broadcast_to(line[:, None], (n, n, 3))
y, x = np.mgrid[:n, :n]
twill = (np.sin((x + y) * 2 * math.pi / 4) * .5 + .5).astype(np.float32)


def fuzz(size, seed):
    q = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal((n, n)).astype(np.float32), size, mode="wrap")
    return q / q.std()


mix_ = np.clip(.5 + (twill - .5) * .75, 0, 1)[..., None]
c = weft * mix_ + warp * (1 - mix_)
nap = .55 * fuzz((1.0, .7), 5) + .45 * fuzz(3, 6)
c = np.dstack([ndimage.gaussian_filter(c[..., j], .55, mode="wrap") for j in range(3)])
c = (c + .022) * (1 + .13 * nap)[..., None] * 1.12
Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)).save(TEX / "hw_flannel_c.jpg", quality=90)
high = .55 * twill + .40 * nap
gx, gy = np.roll(high, -1, 1) - np.roll(high, 1, 1), np.roll(high, -1, 0) - np.roll(high, 1, 0)
q = np.dstack([-gx * .55, gy * .55, np.ones_like(gx)])
q /= np.linalg.norm(q, axis=2, keepdims=True)
Image.fromarray((np.clip(q / 2 + .5, 0, 1) * 255 + .5).astype(np.uint8)).save(TEX / "hw_flannel_n.jpg", quality=90)
print("hw_ware_x.jpg, hw_flannel_c.jpg, hw_flannel_n.jpg")
