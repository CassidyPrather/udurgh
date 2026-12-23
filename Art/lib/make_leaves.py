"""Shared/Textures/leaves_cut.png: four things to cut out, in grey so that each plant can tint its own.

    0 fir bough | 1 fern frond
    2 broad leaf | 3 ivy leaf          stalks at the bottom, tips at the top
"""
import math
import pathlib
import random

from PIL import Image, ImageDraw, ImageFilter

S, K = 512, 3
N = S * K
rng = random.Random(7)


def cell():
    im = Image.new("LA", (N, N), (150, 0))
    return im, ImageDraw.Draw(im)


def line(d, a, b, w, g):
    d.line([a[0] * N, (1 - a[1]) * N, b[0] * N, (1 - b[1]) * N], fill=(int(g), 255), width=max(1, int(w * N)))


def fir():
    """Twigs with air between them and needles wide enough to be there still when it is small."""
    im, d = cell()

    def needles(a, b, long, wide, first=0.0):
        ln, ang = math.dist(a, b), math.atan2(b[1] - a[1], b[0] - a[0])
        n = max(2, round(ln / .0165))
        for k in range(n + 1):
            f = k / n
            if f < first:
                continue
            p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            for s in (-1, 1):
                t = ang + s * (1.12 - .5 * f + rng.uniform(-.09, .09)) * (k < n)
                q = long * (1 - .35 * f) * rng.uniform(.9, 1.08)
                c, e = math.cos(t), math.sin(t)
                g = 172 + 58 * f + rng.uniform(-9, 9)
                out = [(p[0] - e * wide * .5, p[1] + c * wide * .5), (p[0] + c * q * .7 - e * wide * .45, p[1] + e * q * .7 + c * wide * .45), (p[0] + c * q, p[1] + e * q),
                       (p[0] + c * q * .7 + e * wide * .45, p[1] + e * q * .7 - c * wide * .45), (p[0] + e * wide * .5, p[1] - c * wide * .5)]
                d.polygon([(x * N, (1 - y) * N) for x, y in out], fill=(int(g), 255))
                line(d, p, (p[0] + c * q * .8, p[1] + e * q * .8), .0022, g - 34)
    twigs = []
    for i in range(20):
        s, y = (-1, 1)[i % 2], .07 + i * .041
        r = .455 * math.sin(math.pi * min(1, .20 + .84 * (y - .07) / .9)) ** .75 * rng.uniform(.9, 1.0)
        twigs.append(((.5, y), (.5 + s * r * .93, y + r * .62)))
    for a, b in twigs[::-1]:
        needles(a, b, .062, .0115, .1)
        line(d, a, b, .0075, 118)
    needles((.5, .05), (.5, .93), .062, .0115, .06)
    line(d, (.5, 0), (.5, .93), .015, 105)
    return im


def pinna(d, root, tip, width, g, n=9):
    left, right = [], []
    dx, dy = tip[0] - root[0], tip[1] - root[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    for i in range(n + 1):
        f = i / n
        w = width * math.sin(math.pi * min(1, f * .93 + .07)) ** .7
        notch = 1 - .32 * (i % 2)
        x, y = root[0] + dx * f, root[1] + dy * f
        left.append((x + nx * w * notch, y + ny * w * notch))
        right.append((x - nx * w * notch, y - ny * w * notch))
    d.polygon([(x * N, (1 - y) * N) for x, y in left + right[::-1]], fill=(int(g), 255))
    line(d, root, tip, .004, g * .72)


def fern():
    im, d = cell()
    for i in range(30):
        y = .03 + i * .0315
        r = .47 * math.sin(math.pi * min(1, .16 + y * .86)) ** .8
        for s in (-1, 1):
            pinna(d, (.5, y), (.5 + s * r, y + r * .32), .0185, rng.uniform(170, 240))
    line(d, (.5, 0), (.5, .97), .012, 120)
    return im


def broad():
    im, d = cell()
    n = 60
    edge = []
    for s in (1, -1):
        pts = [(.5 + s * .36 * math.sin(math.pi * (i / n) ** .85) ** .9, .06 + .92 * i / n) for i in range(n + 1)]
        edge += pts if s == 1 else pts[::-1]
    d.polygon([(x * N, (1 - y) * N) for x, y in edge], fill=(205, 255))
    half = [(x * N, (1 - y) * N) for x, y in edge if x >= .5]
    d.polygon(half + [(.5 * N, .02 * N)], fill=(226, 255))
    for i in range(9):
        y = .13 + i * .085
        for s in (-1, 1):
            w = .33 * math.sin(math.pi * min(1, y + .06) ** .85)
            line(d, (.5, y), (.5 + s * w, y + .13), .005, 165)
    line(d, (.5, 0), (.5, .95), .014, 150)
    return im


def ivy():
    im, d = cell()
    lobes = [(0, .97, .0), (-.43, .62, 0), (.43, .62, 0), (-.33, .16, 0), (.33, .16, 0)]
    outline = [(.5, .16), (.36, .06), (.17, .16), (.23, .38), (.05, .62), (.31, .64), (.5, .97), (.69, .64), (.95, .62), (.77, .38), (.83, .16), (.64, .06)]
    smooth = []
    for i in range(len(outline)):
        a, b, c = outline[i - 1], outline[i], outline[(i + 1) % len(outline)]
        for f in (0, .25, .5, .75):
            p = [(a[k] + b[k]) / 2 * (1 - f) ** 2 + 2 * b[k] * f * (1 - f) + (b[k] + c[k]) / 2 * f * f for k in (0, 1)]
            smooth.append(tuple(p))
    d.polygon([(x * N, (1 - y) * N) for x, y in smooth], fill=(210, 255))
    for x, y, _ in lobes:
        line(d, (.5, .16), (.5 + x * .82, .16 + (y - .16) * .86), .009, 250)
    line(d, (.5, 0), (.5, .2), .014, 150)
    return im


sheet = Image.new("LA", (S * 2, S * 2))
for i, make in enumerate((fir, fern, broad, ivy)):
    im = make()
    grey, alpha = im.split()
    # Spread the leaf's own grey under its edges, or they go dark in the distance.
    spread = Image.composite(grey, Image.new("L", grey.size, 185), alpha).filter(ImageFilter.GaussianBlur(14))
    grey = Image.composite(grey, spread, alpha)
    im = Image.merge("LA", (grey, alpha)).resize((S, S), Image.LANCZOS)
    sheet.paste(im, ((i % 2) * S, (i // 2) * S))
out = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures/leaves_cut.png"
sheet.convert("RGBA").save(out, optimize=True)
