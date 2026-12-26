"""What grows, stands and breaks at the beach in BigWalk/Textures, drawn from nothing:

    bush_cut.png    gum sprig | tea-tree sprig      stalks at the bottom, in grey so that each plant can tint its own
                    banksia sprig | grass blades
    foam_cut.png    sea foam, in lace that repeats across
    granite_c/_n    speckled granite, and scrub_c/_n, a hillside of low bushes from a long way off: both repeat

Run with any Python that has numpy and Pillow."""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Rooms/BigWalk/Textures"
OUT.mkdir(parents=True, exist_ok=True)
S, K = 512, 3
N = S * K
rng = random.Random(39)
dice = np.random.default_rng(39)


def cell():
    im = Image.new("LA", (N, N), (150, 0))
    return im, ImageDraw.Draw(im)


def blade(d, a, ang, long, wide, g, curl=0.0, rib=True):
    """A leaf from a, narrow at both ends, bending as it goes."""
    left, right, mid, (x, y), n = [], [], [], a, 12
    for i in range(n + 1):
        f = i / n
        t = ang + curl * f
        w = wide * .5 * math.sin(math.pi * min(1, f * .93 + .05)) ** .7
        left.append((x - math.sin(t) * w, y + math.cos(t) * w))
        right.append((x + math.sin(t) * w, y - math.cos(t) * w))
        mid.append((x, y))
        x, y = x + math.cos(t) * long / n, y + math.sin(t) * long / n
    px = lambda pts: [(max(6, min(N - 6, u * N)), max(6, min(N - 1, (1 - v) * N))) for u, v in pts]
    d.polygon(px(left + right[::-1]), fill=(int(g), 255))
    d.polygon(px(left + mid[::-1]), fill=(int(min(255, g + 16)), 255))
    if rib:
        d.line(px(mid), fill=(int(g - 26), 255), width=max(1, int(.0035 * N)))


def twig(d, pts, w, g=112):
    d.line([(u * N, (1 - v) * N) for u, v in pts], fill=(g, 255), width=int(w * N), joint="curve")


def gum():
    im, d = cell()
    stems = [[(.5, 0), (.49, .3), (.52, .62), (.5, .86)], [(.49, .22), (.33, .42), (.24, .62)], [(.51, .40), (.68, .56), (.76, .72)]]
    for s in stems:
        twig(d, s, .013)
    for s in stems:
        for k in range(9 if s is stems[0] else 7):
            f = (k + .6) / (9 if s is stems[0] else 7) * (len(s) - 1)
            i = min(len(s) - 2, int(f))
            p = tuple(s[i][j] + (s[i + 1][j] - s[i][j]) * (f - i) for j in (0, 1))
            side = 1 if k % 2 else -1
            blade(d, p, math.pi / 2 - side * rng.uniform(.5, 1.25), rng.uniform(.27, .36), rng.uniform(.045, .06), rng.uniform(165, 225), side * rng.uniform(.2, .8))
        blade(d, s[-1], math.pi / 2 + rng.uniform(-.3, .3), .16, .045, 225)
    return im


def tea_tree():
    im, d = cell()
    lines = [((.5, 0), (.5, .95))] + [((.5, .08 + i * .075), (.5 + (1 if i % 2 else -1) * (.40 - .026 * i), .30 + i * .070)) for i in range(10)]
    for a, b in lines:
        twig(d, [a, b], .011 if a[1] == 0 else .007, 105)
    for a, b in lines:
        ln, ang = math.dist(a, b), math.atan2(b[1] - a[1], b[0] - a[0])
        for k in range(int(ln / .024)):
            f = (k + 1) / (ln / .024)
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            for s in (-1, 1):
                blade(d, p, ang + s * rng.uniform(.6, 1.1), rng.uniform(.055, .080), .025, rng.uniform(160, 235), rib=False)
    return im


def banksia():
    im, d = cell()
    twig(d, [(.5, 0), (.5, .72)], .018, 112)
    for y, many, long in ((.22, 7, .34), (.45, 9, .38), (.66, 11, .33)):
        for k in range(many):
            t = math.pi / 2 + (k / (many - 1) - .5) * 2.9 + rng.uniform(-.08, .08)
            blade(d, (.5, y), t, long * rng.uniform(.85, 1.02) * (1 - .12 * abs(math.cos(t))), .062, rng.uniform(155, 225), rng.uniform(-.15, .15))
    return im


def grass():
    im, d = cell()
    # Somewhere in here is solid leaf, for what is a leaf by its own shape: flora.solid().
    for k in range(60):
        x = .5 + rng.gauss(0, .13)
        blade(d, (x, -.02), math.pi / 2 - (x - .5) * 1.8 + rng.uniform(-.12, .12), rng.uniform(.6, .98), .030, rng.uniform(150, 235), rng.uniform(-.3, .3), rib=False)
    return im


sheet = Image.new("LA", (S * 2, S * 2))
for i, make in enumerate((gum, tea_tree, banksia, grass)):
    im = make()
    grey, alpha = im.split()
    spread = Image.composite(grey, Image.new("L", grey.size, 185), alpha).filter(ImageFilter.GaussianBlur(14))
    im = Image.merge("LA", (Image.composite(grey, spread, alpha), alpha)).resize((S, S), Image.LANCZOS)
    sheet.paste(im, ((i % 2) * S, (i // 2) * S))
# A patch that is all leaf, in a corner of the banksia's square where nothing grows.
ImageDraw.Draw(sheet).rectangle([4, 2 * S - 40, 40, 2 * S - 4], fill=(205, 255))
sheet.convert("RGBA").save(OUT / "bush_cut.png", optimize=True)


def cloud(n, power, low=1, high=9999, stretch=(1, 1)):
    fx, fy = np.meshgrid(np.fft.fftfreq(n, 1 / n) * stretch[0], np.fft.fftfreq(n, 1 / n) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((n, n))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def keep(name, bands):
    Image.fromarray((np.dstack(bands).clip(0, 1) * 255).astype(np.uint8)).save(OUT / name, quality=88)


def bumps(name, height, k):
    dx, dy = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k, (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * k
    n = np.dstack([dx, -dy, np.ones_like(dx)])  # rows go down here
    keep(name, [*np.moveaxis(n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, 2, 0)])


def cells(n, many, soft=0.0):
    """How far each point is from the nearest of many, and which that is; it repeats."""
    pts = dice.random((many, 2)) * n
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    best, who, second = np.full((n, n), 1e9, np.float32), np.zeros((n, n), int), np.full((n, n), 1e9, np.float32)
    for i, (px, py) in enumerate(pts):
        ax, ay = np.abs(x - px), np.abs(y - py)
        d = np.hypot(np.minimum(ax, n - ax), np.minimum(ay, n - ay))
        closer = d < best
        second = np.where(closer, best, np.minimum(second, d))
        who, best = np.where(closer, i, who), np.where(closer, d, best)
    return best, who, second


n = 1024
grit, blot, pit = cloud(n, .55, 40), cloud(n, 1.7, 2, 60), cloud(n, .8, 14, 120)
dark = np.clip((cloud(n, .5, 60) - 1.25) * 1.6, 0, 1)
pale = np.clip((cloud(n, .6, 45) - 1.1) * 1.4, 0, 1)
tone = .84 + .055 * grit + .012 * blot - .30 * dark + .13 * pale
keep("granite_c.jpg", [tone, tone * .985, tone * .955])
bumps("granite_n.jpg", grit * .55 + pit * .9 + blot * 1.2 - dark * .8, .20)

# Crowns that crowd each other, ragged at the edges, with clumps in them and hollows between.
leafy, clump, wide = cloud(n, .45, 24), cloud(n, 1.0, 14, 70), cloud(n, 1.6, 2, 18)
best, who, second = cells(n, 900)
ragged = best + 3.2 * clump + 1.6 * leafy
top = np.clip(1 - ragged / 27, 0, 1) ** .8
shade = dice.uniform(.84, 1.04, 900)[who]
light = (.30 + .62 * top) * shade * (1 + .10 * leafy + .10 * clump + .07 * wide)
warm = np.clip(.5 + .22 * wide + dice.uniform(-.25, .25, 900)[who], 0, 1)
keep("scrub_c.jpg", [light * (.80 + .17 * warm), light, light * (.60 - .08 * warm)])
bumps("scrub_n.jpg", top * 7 + leafy * .8 + clump * 1.2, .30)

# Dry sand, that somebody has walked on.
n = 512
grain, soft_, prints = cloud(n, .2, 60), cloud(n, 1.4, 5, 40), cells(n, 46)[0]
dent = np.clip(1 - prints / 17, 0, 1) ** 1.5
keep("shore_c.jpg", [np.clip(.90 + .040 * grain + .018 * soft_ - .06 * dent, 0, 1) * t for t in (1, .985, .955)])
bumps("shore_n.jpg", grain * .22 + soft_ * 1.1 - dent * 5, .35)

h, w = 512, 1024
best, _, second = cells(1024, 420)
bent = np.mgrid[0:1024, 0:1024].astype(float) + np.stack([cloud(1024, 1.3, 3, 60), cloud(1024, 1.3, 3, 60)]) * 9
lace = (second - best)[bent[0].astype(int) % 1024, bent[1].astype(int) % 1024] + 2.2 * cloud(1024, .9, 8, 200)
edge = np.clip(1 - lace / 10, 0, 1)[:h] ** .8                      # lace: the walls between bubbles, pulled about
v = np.linspace(1, 0, h)[:, None]                                   # 1 at the top of the picture, where the wave came from
mess = cloud(1024, 1.5, 2, 60)[:h]
front = np.exp(-((v - .13 - .035 * mess) / .055) ** 2)              # the lip of it
alpha = np.clip(edge * (1.12 - .80 * v) + 1.25 * front - np.clip((.075 + .035 * mess - v) * 40, 0, 2), 0, 1) * np.clip((1 - v) * 6, 0, 1)
grey = np.clip(.86 + .10 * edge + .05 * mess, 0, 1)
foam = Image.fromarray((np.dstack([grey, grey, grey, alpha]) * 255).astype(np.uint8), "RGBA")
foam.save(OUT / "foam_cut.png", optimize=True)
