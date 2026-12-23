"""Shared/Textures/prints_x.jpg: sixteen small prints on one sheet, four by four, for frames that need something in them;
and standby_big_x.jpg, what the cinema shows when nobody has put anything on.
Run with any Python that has numpy and Pillow."""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"
rng = random.Random(16)
K, SS = 256, 4
N = K * SS
INK = "#1d2433"


def canvas(bg):
    im = Image.new("RGB", (N, N), bg)
    return im, ImageDraw.Draw(im)


def P(*xy):
    return [(x * N, y * N) for x, y in xy]


def ell(d, x, y, rx, ry, fill=None, outline=None, w=0):
    d.ellipse([(x - rx) * N, (y - ry) * N, (x + rx) * N, (y + ry) * N], fill=fill, outline=outline, width=int(w * N))


def rabbit(d, x, y, s, c):
    ell(d, x, y, .13 * s, .10 * s, c)
    ell(d, x + .11 * s, y - .09 * s, .065 * s, .058 * s, c)
    ell(d, x - .13 * s, y - .01 * s, .035 * s, .035 * s, c)
    for lean in (-.018, .03):
        for k in range(14):
            t = k / 13
            ell(d, x + (.10 + lean * (1 + t) + .02) * s, y - (.13 + .13 * t) * s, .020 * s * math.sin(.5 + 2.4 * t), .022 * s, c)


def hills(bg, layers, sun):
    im, d = canvas(bg)
    ell(d, *sun[:2], sun[2], sun[2], sun[3])
    for i, c in enumerate(layers):
        y0, a, f = .5 + .13 * i, .07 - .008 * i, rng.uniform(1.2, 2.4)
        ph = rng.uniform(0, 6)
        d.polygon(P(*[(k / 60, y0 + a * math.sin(f * k / 60 * 6.28 + ph) + .02 * math.sin(k / 60 * 17 + ph)) for k in range(61)], (1, 1), (0, 1)), c)
    return im


def lines():
    im, d = canvas("#efe4cf")
    for j in range(26):
        y0 = .12 + j * .031
        pts = []
        for k in range(121):
            x = .1 + .8 * k / 120
            bump = math.exp(-((x - .5) / .16) ** 2) * (.09 + .05 * math.sin(j * 1.9 + x * 31) + .03 * math.sin(j * 3.1 - x * 57))
            pts.append((x, y0 - bump))
        d.polygon(P(*pts, (.9, y0 + .02), (.1, y0 + .02)), "#efe4cf")
        d.line(P(*pts), INK, int(.0045 * N))
    return im


def fan():
    im, d = canvas("#123a5c")
    for r, c in ((.62, "#c9a552"), (.605, "#123a5c"), (.5, "#c9a552"), (.485, "#1b5a78"), (.36, "#c9a552"), (.345, "#e9dcc0"), (.2, "#c9a552"), (.185, "#123a5c")):
        ell(d, .5, .86, r, r, c)
    for k in range(13):
        a = math.pi * k / 12
        d.line(P((.5 + .19 * math.cos(a), .86 - .19 * math.sin(a)), (.5 + .61 * math.cos(a), .86 - .61 * math.sin(a))), "#c9a552", int(.007 * N))
    d.rectangle([0, .86 * N, N, N], "#c9a552")
    d.rectangle([0, .875 * N, N, N], "#0d2a44")
    return im


def shapes(bg, cols, n):
    im, d = canvas(bg)
    for i in range(n):
        x, y, s, c = rng.uniform(.15, .85), rng.uniform(.15, .85), rng.uniform(.06, .22), cols[i % len(cols)]
        kind = i % 4
        if kind == 0:
            ell(d, x, y, s, s, c)
        elif kind == 1:
            a = rng.uniform(0, 6)
            d.polygon(P(*[(x + s * 1.2 * math.cos(a + t), y + s * 1.2 * math.sin(a + t)) for t in (0, 2.2, 4.0)]), c)
        elif kind == 2:
            d.line(P(*[(x - s + 2 * s * t / 20, y + .3 * s * math.sin(t * .9)) for t in range(21)]), c, int(.02 * N))
        else:
            d.arc([(x - s) * N, (y - s) * N, (x + s) * N, (y + s) * N], rng.uniform(0, 180), rng.uniform(220, 360), c, int(.025 * N))
    return im


def moonrabbit():
    im, d = canvas("#16264a")
    for _ in range(60):
        x, y, s = rng.random(), rng.random() * .8, rng.uniform(.002, .005)
        ell(d, x, y, s, s, "#f6ebc8")
    ell(d, .52, .42, .27, .27, "#f3dfa2")
    ell(d, .40, .33, .05, .05, "#e6cb84")
    ell(d, .64, .5, .035, .035, "#e6cb84")
    d.polygon(P(*[(k / 40, .80 - .05 * math.sin(k / 40 * 3.1)) for k in range(41)], (1, 1), (0, 1)), "#0b1530")
    rabbit(d, .47, .69, 1.2, "#0b1530")
    return im


def leaves():
    im, d = canvas("#e8dcc4")
    d.line(P((.5, .95), (.52, .6), (.48, .1)), "#2f5d46", int(.010 * N))
    for k in range(9):
        t = k / 9
        for s in (-1, 1):
            y = .85 - .7 * t
            L = .30 * (1 - t * .6)
            pts = [(.5 + s * L * u, y - .16 * u - s * 0 + .055 * math.sin(math.pi * u) * w) for w, us in ((1, range(13)), (-1, range(12, -1, -1))) for u in [q / 12 for q in us]]
            d.polygon(P(*pts), ("#2f6b4c", "#4d8a5c", "#1f4d3a")[k % 3])
    return im


def wave():
    im, d = canvas("#f1e6d0")
    ell(d, .7, .27, .11, .11, "#d8553f")
    for j in range(9):
        y0 = .42 + .066 * j
        for q in range(-1, 6 + j % 2):
            x = (q + (.5 if j % 2 else 0)) * .2
            for r, c in ((.125, "#f1e6d0"), (.115, "#1c4e6b"), (.09, "#f1e6d0"), (.08, "#2f7f94"), (.055, "#f1e6d0"), (.045, "#1c4e6b")):
                ell(d, x, y0 + .1, r, r, c)
    return im


def cubes():
    im, d = canvas("#d6c6a4")
    s = .115
    for j in range(-1, 8):
        for i in range(-1, 7):
            x, y = (i + (j % 2) * .5) * s * 1.732, j * s * 1.5
            c = [(x, y), (x + s * .866, y - s * .5), (x + s * 1.732, y), (x + s * .866, y + s * .5)]
            d.polygon(P(*c), "#efe4cf" if (i * j) % 5 else "#d9a441")
            d.polygon(P(c[0], c[3], (c[3][0], c[3][1] + s), (x, y + s)), "#2c5a73")
            d.polygon(P(c[3], c[2], (c[2][0], y + s), (c[3][0], c[3][1] + s)), "#1a3148")
    return im


def rain():
    im, d = canvas("#3c5563")
    for _ in range(240):
        x, y, l = rng.uniform(-.1, 1.1), rng.random(), rng.uniform(.03, .12)
        d.line(P((x, y), (x - l * .25, y + l)), rng.choice(["#8fb0b8", "#5d7f8c", "#c4d8d8"]), int(.004 * N))
    d.pieslice([.27 * N, .32 * N, .77 * N, .82 * N], 180, 360, "#e0b23c")
    for k in range(4):
        ell(d, .27 + .0625 + .125 * k, .57, .0625, .022, "#3c5563")
    d.line(P((.52, .3), (.52, .8)), INK, int(.012 * N))
    d.arc([.52 * N, .75 * N, .60 * N, .85 * N], 0, 180, INK, int(.012 * N))
    return im


def tea():
    im, d = canvas("#a9402f")
    ell(d, .5, .72, .36, .06, "#7a2a20")
    d.pieslice([.22 * N, .25 * N, .78 * N, .85 * N], 0, 180, "#efe4cf")
    ell(d, .5, .55, .28, .055, "#dccba8")
    ell(d, .5, .555, .25, .042, "#6b3a1e")
    d.arc([.72 * N, .55 * N, .92 * N, .74 * N], -90, 120, "#efe4cf", int(.03 * N))
    for k in range(3):
        d.line(P(*[(.4 + .1 * k + .02 * math.sin(t * .55 + k), .46 - .017 * t) for t in range(18)]), "#dba48d", int(.012 * N))
    return im


prints = [hills("#f0d9b0", ["#7fa8a0", "#4c7f86", "#2c5a6b", "#173a4a"], (.66, .33, .11, "#d8703f")), lines(), fan(), moonrabbit(), leaves(), wave(),
          shapes("#efe4cf", ["#d8553f", "#1c4e6b", "#d9a441", "#2f6b4c"], 12), cubes(), rain(), tea(),
          hills("#24345c", ["#5b4a86", "#7a5a92", "#40386a", "#1b2346"], (.3, .28, .07, "#f3dfa2")), shapes("#17304a", ["#e9dcc0", "#c9a552", "#5fb0a8", "#c4607a"], 14)]
im, d = canvas("#dfe6da")
for i in range(3):
    for j in range(3):
        rabbit(d, .2 + .3 * i, .28 + .27 * j, .78, ("#2f6b4c", "#d8553f", "#1c4e6b", "#d9a441")[(i * 2 + j) % 4])
prints.append(im)
im, d = canvas("#f2e9d8")
for k in range(22, 0, -1):
    r = .02 * k
    ell(d, .5 + .012 * math.sin(k * .9), .5 + .012 * math.cos(k * 1.3), r, r * (.94 + .06 * math.sin(k)), ("#2f7f6b", "#f2e9d8")[k % 2])
prints.append(im)
im, d = canvas("#101826")
for k in range(48):
    a = k / 48 * 6.283
    d.line(P((.5 + .1 * math.cos(a), .5 + .1 * math.sin(a)), (.5 + .42 * math.cos(a * 2 + 1), .5 + .42 * math.sin(a * 3))), ("#39c5bb", "#e8b04b", "#e9dcc0")[k % 3], int(.004 * N))
prints.append(im)
prints.append(hills("#e7a58c", ["#c9695e", "#a34a55", "#6d3350", "#3a1f3c"], (.5, .42, .16, "#f6dcae")))

sheet = Image.new("RGB", (4 * K, 4 * K))
g = np.random.default_rng(3)
for i, im in enumerate(prints):
    a = np.asarray(im.resize((K, K), Image.LANCZOS)).astype(float)
    a = a * (1 + .05 * (g.random((K, K, 1)) - .5)) + 3 * (g.random((K, K, 1)) - .5)
    sheet.paste(Image.fromarray(np.clip(a, 0, 255).astype("uint8")), (i % 4 * K, i // 4 * K))
sheet.save(OUT / "prints_x.jpg", quality=92)

# Nothing on. A curtain of evening, a deco sun and somebody small watching it.
W, H = 1920, 1080
y, x = np.mgrid[0:H, 0:W]
u, v = (x / H - W / H / 2), 1 - y / H
c = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], float)
mixc = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
sky = mixc(mixc(c("#e0895a"), c("#8a4a6e"), (v - .28) / .25), c("#141b3c"), (v - .5) / .45)
r, a = np.hypot(u, v - .30), np.arctan2(v - .30, u)
rays = (np.sin(a * 26) > 0) * np.exp(-r * 1.6)
sky = sky + rays[..., None] * c("#ffb070") * .16
sky = np.where((r < .20)[..., None], mixc(c("#ffd48a"), c("#ff9a5a"), (.5 - v) / .3), sky)
for k in range(5):
    top = .30 - .055 * k + .022 * np.sin(u * (3 + k) + k * 2) + .008 * np.sin(u * 11 + k)
    sky = np.where((v < top)[..., None], c(("#5c3a66", "#43305c", "#2f2650", "#1f1c40", "#12132e")[k]) + 6 * np.sin(u * 40 + k)[..., None], sky)
im = Image.fromarray(np.clip(sky, 0, 255).astype("uint8")).resize((W * 2, H * 2), Image.BICUBIC)
d = ImageDraw.Draw(im)
N = H * 2
rabbit(d, W / H * .5 + .02, .82, .8, "#0a0a1c")
s = random.Random(5)
for _ in range(120):
    X, Y, R = s.uniform(0, W * 2), s.uniform(0, H * .8), s.uniform(1.5, 4)
    d.ellipse([X - R, Y - R, X + R, Y + R], fill="#fff0d0")
im.resize((2048, 1024), Image.LANCZOS).save(OUT / "standby_big_x.jpg", quality=90)
