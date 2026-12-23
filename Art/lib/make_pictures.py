"""Pictures drawn from nothing but arithmetic: a world seen from its moon, a treetop map, tired wallpaper."""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Shared/Textures"


def noise(shape, cells, rng, wrap=True, down=False):
    """Smooth value noise that tiles across, and down too if asked."""
    h, w = shape
    cy, cx = cells
    g = rng.random((cy + 1, cx + 1))
    if wrap:
        g[:, -1] = g[:, 0]
    if down:
        g[-1] = g[0]
    y, x = np.linspace(0, cy, h, endpoint=False), np.linspace(0, cx, w, endpoint=False)
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = y - yi, x - xi
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    fy = fy[:, None]
    a = g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx
    b = g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx
    return a * (1 - fy) + b * fy


def fbm(shape, cells, rng, octaves=6, down=False):
    out, amp, total = 0, 1, 0
    for o in range(octaves):
        out = out + amp * noise(shape, (cells[0] * 2 ** o, cells[1] * 2 ** o), rng, down=down)
        total += amp
        amp *= 0.52
    return out / total


def lerp(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


C = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])

# The earth, from the balcony.
rng = np.random.default_rng(41)
S = (512, 1024)
land = fbm(S, (3, 5), rng) + .10 * (fbm(S, (12, 24), rng, 3) - .5)
wet = fbm(S, (4, 7), rng)
lat = np.linspace(1, -1, S[0])[:, None] * np.ones(S)
sea = lerp(C("#0d3f86"), C("#3aa0c8"), (land - .38) / .14)
soil = lerp(C("#4f9a55"), C("#d9b878"), (.55 - wet) * 6 + .5 - abs(abs(lat) - .3) * 1.2)
im = np.where((land > .515)[..., None], soil, sea)
im = lerp(im, C("#f4fbff"), (abs(lat) - .80 + (land - .5) * .5) * 14)
cloud = fbm(S, (5, 8), rng)
cloud = fbm(S, (6, 9), np.random.default_rng(9)) * .6 + cloud * .4
im = lerp(im, C("#ffffff"), (cloud - .50) * 6.5 * .85)
lon = np.linspace(0, 2 * math.pi, S[1], endpoint=False)[None, :]
sun = np.clip(np.cos(lon - math.pi * .82) * np.sqrt(1 - lat ** 2) * 1.5 + .28 * lat + .2, 0, 1)
im = im * (.05 + .95 * sun[..., None]) + C("#ff91af") * (np.clip(sun * (1 - sun) * 4, 0, 1) ** 3)[..., None] * .10
Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).save(OUT / "earth_x.jpg", quality=90)

# Wallpaper that has been here longer than the building.
N = 1024
y, x = np.mgrid[0:N, 0:N]
u, v = x / N * 8, y / N * 6
chev = np.abs(((u + np.abs((v * 2) % 2 - 1) * .5) % 1) - .5)
stripe = np.clip((chev - .36) * 22, 0, 1)
dots = np.clip((.09 - np.hypot((u % 1) - .5, ((v * 2 + .5) % 1 - .5) * .7)) * 40, 0, 1)
base = lerp(np.ones((N, N, 3)) * C("#efe4c0"), C("#d9c791"), stripe * .75 + dots * .5)
stain = fbm((N, N), (3, 3), np.random.default_rng(3), 6, down=True)
base = base * (0.90 + .2 * stain)[..., None]
base = lerp(base, C("#b99e62"), (stain - .60) * 3.2)
Image.fromarray((np.clip(base, 0, 1) * 255).astype("uint8")).save(OUT / "wallpaper_c.jpg", quality=88)

# Little square tiles, with their normals.
N = 512
y, x = np.mgrid[0:N, 0:N]
k = 8
fx, fy = np.abs((x / N * k) % 1 - .5), np.abs((y / N * k) % 1 - .5)
edge = np.clip((np.maximum(fx, fy) - .455) * 34, 0, 1)
tone = np.random.default_rng(2).uniform(.93, 1.0, (k, k))[(y * k // N), (x * k // N)]
im = lerp(np.ones((N, N, 3)) * tone[..., None], C("#9fb0ab"), edge)
Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).save(OUT / "tiles_c.jpg", quality=90)
h = 1 - edge
dx, dy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
n = np.dstack([-dx, dy, np.ones_like(h)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).astype("uint8")).save(OUT / "tiles_n.jpg", quality=92)

# A map by somebody who has only ever seen the place from above.
W, H = 1024, 720
r = random.Random(6)
ht = fbm((H, W), (3, 4), np.random.default_rng(12), 5)
im = np.ones((H, W, 3)) * C("#e6d3a4") * (.92 + .14 * fbm((H, W), (8, 10), np.random.default_rng(4), 4))[..., None]
im = lerp(im, C("#8fb7a8"), (.43 - ht) * 16)
for level in np.arange(.46, .76, .04):
    im = lerp(im, C("#8a6a3f"), (1 - np.abs(ht - level) * 260) * .55)
im = lerp(im, C("#7a4a20"), (np.maximum(np.abs(x_ := np.linspace(-1, 1, W)[None, :] * np.ones((H, W))), np.abs(np.linspace(-1, 1, H)[:, None] * np.ones((H, W)))) - .93) * 5)
img = Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8"))
d = ImageDraw.Draw(img)
for _ in range(240):
    px, py = r.randrange(40, W - 40), r.randrange(40, H - 40)
    if ht[py, px] > .53:
        s = r.randint(7, 13)
        d.polygon([(px, py - s * 1.6), (px - s * .6, py), (px + s * .6, py)], outline="#3f5b34", fill="#7c9a5c")
path = [(150, 560), (240, 500), (330, 520), (430, 430), (520, 440), (610, 330), (720, 300), (800, 200)]
for a, b in zip(path, path[1:]):
    for t in range(0, 10, 2):
        p0 = (a[0] + (b[0] - a[0]) * t / 10, a[1] + (b[1] - a[1]) * t / 10)
        p1 = (a[0] + (b[0] - a[0]) * (t + 1) / 10, a[1] + (b[1] - a[1]) * (t + 1) / 10)
        d.line([p0, p1], fill="#a8322a", width=5)
for s in (-1, 1):
    d.line([(800 - 16, 200 - 16 * s), (800 + 16, 200 + 16 * s)], fill="#a8322a", width=7)
for k in range(8):
    a = k * math.pi / 4
    L = 62 if k % 2 == 0 else 34
    d.polygon([(890 + math.sin(a) * L, 600 - math.cos(a) * L), (890 + math.sin(a + .35) * 12, 600 - math.cos(a + .35) * 12), (890 + math.sin(a - .35) * 12, 600 - math.cos(a - .35) * 12)], fill="#5b3a1e")
d.ellipse([128, 540, 172, 580], outline="#5b3a1e", width=5)
for k in range(9):
    a = r.uniform(0, 6.28)
    d.arc([128 + r.randint(-6, 6), 540 + r.randint(-5, 5), 172 + r.randint(-6, 6), 580 + r.randint(-5, 5)], math.degrees(a), math.degrees(a) + 150, fill="#5b3a1e", width=2)
img.filter(ImageFilter.GaussianBlur(.6)).save(OUT / "treemap_x.jpg", quality=88)
