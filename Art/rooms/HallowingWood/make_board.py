"""Draws what hangs on the notice board: the name over it, and a map of the camp. It writes Textures/hw_board_x.jpg.

    python Art/rooms/HallowingWood/make_board.py          needs Pillow and numpy

The words are those of the State Forest Information Kiosk by Edward González-Tennant (CC BY 4.0), out of its own
picture. The map is drawn from the places in HallowingWood.py: move something there and it should move here.
"""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
TEX = HERE.parents[2] / "Assets/Udurgh/Rooms/HallowingWood/Textures"
WOOD = HERE.parents[2] / "Assets/Udurgh/Shared/Textures/planks_c.jpg"
S, K = 1024, 3
rng = random.Random(4)
out = Image.new("RGB", (S, S), "#4a3626")

# The board with the name: brown stain, the letters cut into it and painted.
wood = Image.open(WOOD).convert("L").rotate(90, expand=True)
strip = wood.crop((0, int(.47 * 1024), 1024, int(.57 * 1024))).resize((1024, 114), Image.LANCZOS)
g = np.asarray(strip, np.float32) / 255
g = (g - g.mean()) * 1.3 + .62
board = np.array((104, 70, 46), np.float32) * g[..., None] * 1.45
old = Image.open(TEX / "hw_kiosk_c.jpg").convert("RGB")
w = np.asarray(old.crop((590, 973, 962, 1012)).transpose(Image.FLIP_LEFT_RIGHT), np.float32)
yellow = np.clip((w[..., :2].mean(2) - w[..., 2] - 42) / 112, 0, 1)
m = Image.fromarray((yellow * 255).astype(np.uint8)).resize((800, 84), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.5))
m = np.clip((np.asarray(m, np.float32) / 255 - .44) * 4 + .5, 0, 1)
mask = np.zeros((114, 1024), np.float32)
mask[17:101, 112:912] = m
cut = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
board = board * (1 - .62 * np.roll(cut, (-1, -1), (0, 1)))[..., None]
paint = np.array((226, 200, 120), np.float32) * (.80 + .28 * g[..., None])
board = board + (paint - board) * mask[..., None]
out.paste(Image.fromarray(board.clip(0, 255).astype(np.uint8)), (0, 0))

# The map, 0.38 m by 0.48 m: north is where the lake is not.
W, H = 704, 889
im = Image.new("RGB", (W * K, H * K), "#e2d6b6")
d = ImageDraw.Draw(im)
GREEN, BROWN, BLUE, RED = "#2f5040", "#5a4330", "#7fa6a2", "#a63d28"
to = lambda x, z: ((W * .47 + x * 30.5) * K, (H * .84 - (z + 1.0) * 30.5) * K)


def blob(cx, cz, rx, rz, colour, wobble, edge=None, n=90):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + wobble * (math.sin(a * 3 + 1) + .6 * math.sin(a * 5 + 2.2) + .4 * math.sin(a * 9))
        pts.append(to(cx + math.sin(a) * rx * k, cz + math.cos(a) * rz * k))
    d.polygon(pts, fill=colour)
    if edge:
        d.line(pts + pts[:2], fill=edge, width=3 * K, joint="curve")


blob(1.2, 8.8, 10.0, 11.6, "#d3cda2", .03)
blob(8, 14.5, 7.4, 6.1, BLUE, .035, "#3f6f70")
for r_ in (.82, .62):
    blob(8, 14.5, 7.4 * r_, 6.1 * r_, BLUE, .035, "#8fb5b0")


def dashes(points, colour, width, on, off):
    left, draw = on, True
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        long, gone = math.hypot(bx - ax, by - ay), 0
        while gone < long:
            step = min(left, long - gone)
            if draw:
                p, q = gone / long, (gone + step) / long
                d.line((ax + (bx - ax) * p, ay + (by - ay) * p, ax + (bx - ax) * q, ay + (by - ay) * q), fill=colour, width=width)
            gone, left = gone + step, left - step
            if left <= 1e-6:
                draw = not draw
                left = on if draw else off


for path in ([(0, 1.0), (-.1, 3.0), (-.6, 5.0), (-1.2, 6.4)], [(-1.0, 8.0), (-.6, 9.8), (.4, 11.9)], [(-1.8, 7.9), (-3.6, 9.6), (-5.0, 12.4), (-5.6, 14.0)]):
    dashes([to(*p) for p in path], BROWN, 4 * K, 13 * K, 8 * K)


def fir(x, z, s):
    cx, cy = to(x, z)
    s *= K
    d.rectangle((cx - 1.6 * K, cy - 4 * K, cx + 1.6 * K, cy + 7 * K), fill=BROWN)
    for k in range(3):
        y, w = cy - k * s * .42, s * (.62 - .15 * k)
        d.polygon([(cx - w, y), (cx + w, y), (cx, y - s * .78)], fill=GREEN)


near = [(-6.4, 4.2), (6.9, 4.0), (-1.0, 16.2), (-10.2, 11.4), (7.2, -3.6), (-6.6, -2.6), (-10.4, .8), (-1.2, 20.6), (2.4, 18.8), (9.4, -1.0)]
more = [(10.2, 5.4), (-9.6, 15.0), (-8.2, 21.0), (-4.6, 21.6), (3.0, 22.0), (7.0, 22.4), (11.0, 21.2), (10.6, 1.8), (-10.6, 6.6), (-9.0, 18.6), (3.2, -3.6), (-3.2, -3.8), (-10.0, -2.6), (10.4, -3.4)]
for x, z in sorted(near + more, key=lambda q: -q[1]):
    fir(x, z, rng.uniform(24, 33) if (x, z) in near else rng.uniform(17, 24))
# The jetty, the shack, the shed, the tent, the table, the fire.
a, b = to(.6, 12.0), to(5.6, 14.0)
d.line((*a, *b), fill=BROWN, width=11 * K)
d.line((*a, *b), fill="#b79a72", width=6 * K)


def house(x, z, s):
    cx, cy = to(x, z)
    s *= K
    d.rectangle((cx - s * .5, cy - s * .45, cx + s * .5, cy + s * .35), fill="#b08a62", outline=BROWN, width=3 * K)
    d.polygon([(cx - s * .72, cy - s * .40), (cx + s * .72, cy - s * .40), (cx, cy - s * 1.05)], fill=RED, outline=BROWN)
    d.rectangle((cx - s * .12, cy - s * .12, cx + s * .14, cy + s * .35), fill=BROWN)


house(-6.0, 16.4, 52)
house(0, -1.0, 42)
cx, cy = to(-6.3, 8.4)
d.pieslice((cx - 27 * K, cy - 24 * K, cx + 27 * K, cy + 30 * K), 180, 360, fill="#c9743a", outline=BROWN, width=3 * K)
d.polygon([(cx - 8 * K, cy + 2 * K), (cx + 8 * K, cy + 2 * K), (cx, cy - 15 * K)], fill=BROWN)
cx, cy = to(3.7, 6.0)
d.line((cx - 17 * K, cy, cx + 17 * K, cy), fill=BROWN, width=6 * K)
for s in (-1, 1):
    d.line((cx + s * 7 * K, cy, cx + s * 13 * K, cy + 15 * K), fill=BROWN, width=4 * K)
    d.line((cx + s * 15 * K, cy + 8 * K, cx + s * 25 * K, cy + 8 * K), fill=BROWN, width=4 * K)
cx, cy = to(-1.2, 7.2)
for i in range(9):
    a = 2 * math.pi * i / 9
    d.ellipse([v + o * K for v, o in ((cx + math.cos(a) * 14 * K, -4), (cy + math.sin(a) * 10 * K, -3.4), (cx + math.cos(a) * 14 * K, 4), (cy + math.sin(a) * 10 * K, 3.4))], fill="#77726a")
d.polygon([(cx - 7 * K, cy + 2 * K), (cx - 6 * K, cy - 10 * K), (cx - 1 * K, cy - 6 * K), (cx + 1 * K, cy - 22 * K), (cx + 6 * K, cy - 8 * K), (cx + 7 * K, cy + 2 * K)], fill="#d9692a")
# Where you are.
cx, cy = to(-3.2, 3.3)
d.ellipse((cx - 13 * K, cy - 13 * K, cx + 13 * K, cy + 13 * K), outline=RED, width=3 * K)
d.ellipse((cx - 6.5 * K, cy - 6.5 * K, cx + 6.5 * K, cy + 6.5 * K), fill=RED)
edge = Image.new("L", im.size, 255)
ImageDraw.Draw(edge).rectangle((26 * K, 26 * K, (W - 26) * K, (H - 26) * K), fill=0)
im.paste("#e2d6b6", (0, 0), edge)  # nothing runs over the edge of a printed map
d.rectangle((22 * K, 22 * K, (W - 22) * K, (H - 22) * K), outline=GREEN, width=5 * K)
im = im.resize((W, H), Image.LANCZOS)
p = np.asarray(im, np.float32)
y, x = np.mgrid[0:H, 0:W]
noise_ = np.random.default_rng(3).normal(0, 1, (H // 24 + 2, W // 24 + 2))
damp = np.asarray(Image.fromarray(noise_.astype(np.float32)).resize((W, H), Image.BICUBIC))
edge = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)) / 40
p = p * (1 + .030 * damp)[..., None] * (1 - .20 * np.exp(-edge))[..., None]
p *= 1 - .10 * np.exp(-((x - W / 2) / 2.2) ** 2)[..., None]  # it came folded
p *= 1 - .10 * np.exp(-((y - H / 2) / 2.2) ** 2)[..., None]
out.paste(Image.fromarray(p.clip(0, 255).astype(np.uint8)), (0, 124))
out.save(TEX / "hw_board_x.jpg", quality=92)
print("hw_board_x.jpg")
