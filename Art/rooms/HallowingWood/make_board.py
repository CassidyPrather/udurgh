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


# Beside the map, three small things that are dull as paper is. camp.py has the same places. A label for the root beer, twice round and
# lying on its side: a fir, the moon and what grows underground. 0.35 mm to the point.
LABEL, STEM, GILLS = (712, 132, 860, 692), (872, 132, 1016, 420), (712, 712, 1016, 1016)
w, h = LABEL[3] - LABEL[1], LABEL[2] - LABEL[0]
im = Image.new("RGB", (w * K, h * K), "#e6dab8")
d = ImageDraw.Draw(im)
for y0, y1, colour in ((0, 13, RED), (16, 19, GREEN), (h - 19, h - 16, GREEN), (h - 13, h, RED)):
    d.rectangle((0, y0 * K, w * K, y1 * K), fill=colour)
for cx in (w / 4, 3 * w / 4):
    cx, cy, r = cx * K, h / 2 * K, 50 * K
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GREEN)
    d.ellipse((cx - r + 4 * K, cy - r + 4 * K, cx + r - 4 * K, cy + r - 4 * K), outline="#e6dab8", width=round(1.6 * K))
    d.ellipse((cx + 6 * K, cy - 36 * K, cx + 30 * K, cy - 12 * K), fill="#e8c66a")
    d.ellipse((cx + 1 * K, cy - 39 * K, cx + 23 * K, cy - 17 * K), fill=GREEN)
    for k in range(4):
        y, s = cy + (8 - 10 * k) * K, (23 - 4.6 * k) * K
        d.polygon([(cx - 8 * K - s, y), (cx - 8 * K + s, y), (cx - 8 * K, y - 19 * K)], fill="#e6dab8")
        d.line((cx - 8 * K - s, y, cx - 8 * K + s, y), fill=GREEN, width=K)
    for s, long in ((-1, 26), (-.35, 30), (.3, 31), (1, 25)):  # its roots, which are what the drink is made of
        pts = [(cx - 8 * K + s * 13 * K * t ** .8 + math.sin(t * 5 + s * 3) * 1.6 * K, cy + (8 + long * t) * K) for t in [i / 12 for i in range(13)]]
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            d.line((*p, *q), fill="#d9a05c", width=max(1, round((4.2 - .3 * i) * K)))
    d.line((cx - 39 * K, cy + 9 * K, cx + 33 * K, cy + 9 * K), fill="#d9a05c", width=2 * K)
for cx in (0, w / 2, w):  # a mug with a head on it, between the two
    cx, cy = cx * K, (h / 2 + 4) * K
    d.arc((cx + 9 * K, cy - 11 * K, cx + 29 * K, cy + 15 * K), 270, 90, fill=BROWN, width=5 * K)
    d.rounded_rectangle((cx - 18 * K, cy - 18 * K, cx + 18 * K, cy + 24 * K), 4 * K, fill="#7a4a26", outline=BROWN, width=3 * K)
    for x, y, r in ((-14, -20, 9), (-3, -25, 11), (10, -21, 10), (17, -15, 6)):
        d.ellipse((cx + (x - r) * K, cy + (y - r) * K, cx + (x + r) * K, cy + (y + r) * K), fill="#f6efd8", outline="#c9b487", width=K)
    d.rectangle((cx - 15 * K, cy - 20 * K, cx + 15 * K, cy - 10 * K), fill="#f6efd8")
p = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32)
more_ = np.random.default_rng(8)
damp = np.asarray(Image.fromarray(more_.normal(0, 1, (6, 18)).astype(np.float32)).resize((w, h), Image.BICUBIC))
p = p * (1 + .045 * damp)[..., None]
soaked = np.clip(damp * .8 + np.abs(np.mgrid[:h, :w][0] / h - .5) * 1.9 - 1.0, 0, 1)
p = p * (1 - .34 * soaked[..., None] * (1 - np.array((.62, .52, .36), np.float32)))
im = Image.fromarray(p.clip(0, 255).astype(np.uint8)).transpose(Image.ROTATE_90)
out.paste(im.resize((im.width + 8, im.height + 8)), (LABEL[0] - 4, LABEL[1] - 4))
out.paste(im, LABEL[:2])
# The stem of a fly agaric, once round and from its top to the ground: threads that run up it, and rings of scales at its foot.
w, h = STEM[2] - STEM[0], STEM[3] - STEM[1]
grain = np.repeat(np.roll(more_.normal(0, 1, (1, w)), 0), h, 0) + np.asarray(Image.fromarray(more_.normal(0, 1, (h // 30 + 2, w)).astype(np.float32)).resize((w, h), Image.BICUBIC))
p = np.array((228, 218, 194), np.float32) * (1 + .035 * grain)[..., None]
y, x = np.mgrid[0:h, 0:w].astype(np.float32)
for at_, deep in ((.62, .5), (.70, .8), (.78, 1), (.86, 1)):
    wave = at_ * h + 3.4 * np.sin(x / w * 2 * math.pi * 5 + at_ * 40) + 2.2 * np.sin(x / w * 2 * math.pi * 11 + at_ * 90)
    p *= (1 - .42 * deep * np.exp(-np.clip(y - wave, 0, 99) / 5) * (y > wave))[..., None]
    p *= (1 + .08 * deep * np.exp(-np.clip(wave - y, 0, 99) / 4) * (y <= wave))[..., None]
p = p + (np.array((104, 82, 58), np.float32) - p) * (np.clip((y / h - .86) * 5 + .2 * grain, 0, .75))[..., None]
im = Image.fromarray(p.clip(0, 255).astype(np.uint8))
out.paste(im.resize((w + 8, h + 8)), (STEM[0] - 4, STEM[1] - 4))
out.paste(im, STEM[:2])
# And its gills: every other one stops half way.
n = GILLS[2] - GILLS[0]
y, x = (np.mgrid[0:n * K, 0:n * K] + .5) / (n * K) * 2 - 1
r, a = np.hypot(x, y), np.arctan2(y, x)
one = np.cos(a * 64 + .35 * np.sin(a * 5)) * .5 + .5
two = np.cos(a * 128 + .7 * np.sin(a * 5)) * .5 + .5
far = np.clip((r - .52) * 9, 0, 1)
high = (one ** 1.6) * (1 - far) + (two ** 1.6) * far
p = np.array((104, 92, 72), np.float32) + (np.array((238, 230, 208), np.float32) - np.array((104, 92, 72), np.float32)) * (.18 + .82 * high)[..., None]
p *= (1 - .45 * np.clip((.34 - r) * 5, 0, 1))[..., None]
p = p + (np.array((233, 210, 176), np.float32) - p) * np.clip((r - .955) * 40, 0, 1)[..., None]
out.paste(Image.fromarray(p.clip(0, 255).astype(np.uint8)).resize((n, n), Image.LANCZOS), GILLS[:2])
out.save(TEX / "hw_board_x.jpg", quality=92)
print("hw_board_x.jpg")
