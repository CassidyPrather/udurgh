"""What is printed on things in the office: a drink, a duster, an extinguisher's label, a clock's face.
Writes Assets/Udurgh/Rooms/PixelsOffice/Textures/print_x.jpg. Where each lies on it is in PRINT, in PixelsOffice.py.

    uv run --with numpy --with pillow Art/rooms/PixelsOffice/make_textures.py

All of it is drawn here: nothing is anybody else's.
"""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/PixelsOffice/Textures"
N, K = 2048, 2
CREAM, AMBER, RUST, BROWN, LEAF, INK = (240, 230, 200), (217, 164, 66), (176, 92, 44), (92, 56, 34), (122, 140, 84), (44, 42, 38)
im = Image.new("RGB", (N * K, N * K), CREAM)
d = ImageDraw.Draw(im)
own = random.Random(404)
at = lambda pts, x0, y0: [((x0 + x) * K, (y0 + y) * K) for x, y in pts]


def line(pts, colour, wide):
    """A line with round ends."""
    pts = [(x * K, y * K) for x, y in pts]
    d.line(pts, fill=colour, width=round(wide * K), joint="curve")
    for x, y in (pts[0], pts[-1]):
        q = wide * K / 2
        d.ellipse((x - q, y - q, x + q, y + q), fill=colour)


def box(x0, y0, x1, y1, colour, round_=0):
    d.rounded_rectangle((x0 * K, y0 * K, x1 * K, y1 * K), round_ * K, fill=colour)


def arc(cx, cy, rx, ry, a0, a1, n=18):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def scrawl(x, y, long, tall, colour, wide):
    """A line of what nobody reads."""
    while long > 0:
        w = min(long, own.uniform(1.6, 5) * tall)
        line([(x + w * i / 8, y + own.uniform(-.5, .5) * tall) for i in range(9)], colour, wide)
        x, long = x + w + tall * .9, long - w - tall * .9


def bars(x, y, w, h):
    end = x + w
    while x < end - 6:
        k = own.choice((2, 2, 4, 6))
        box(x, y, x + k, y + h, INK)
        x += k + own.choice((2, 4, 4))


def almond(cx, cy, s, turn_, skin_, light, dark):
    """One, with its furrows."""
    c, q = math.cos(math.radians(turn_)), math.sin(math.radians(turn_))
    def go(x, y):
        return (cx + s * (x * c - y * q), cy + s * (x * q + y * c))
    # Round at the bottom, drawn to a point at the top.
    half = lambda t: .44 * math.sin(math.pi * t ** .66) ** .86
    ring = [go(half(i / 40), -.62 + 1.24 * i / 40) for i in range(41)] + [go(-half(1 - i / 40), .62 - 1.24 * i / 40) for i in range(41)]
    d.polygon([(x * K, y * K) for x, y in ring], fill=skin_)
    d.polygon([(x * K, y * K) for x, y in [go(half(i / 40) * .96, -.60 + 1.2 * i / 40) for i in range(41)] + [go(.10 * math.sin(math.pi * (1 - i / 40)), .60 - 1.2 * i / 40) for i in range(41)]], fill=dark)
    for k, a, b in ((-.74, .22, .70), (-.46, .10, .86), (-.18, .20, .94), (.12, .06, .80), (.44, .16, .90), (.72, .30, .74)):  # Its skin is wrinkled along its length.
        line([go(half(a + (b - a) * i / 12) * k, -.62 + 1.24 * (a + (b - a) * i / 12)) for i in range(13)], dark if k < .1 else tuple(round(v * .84) for v in dark), s * .012)
    line([go(half(.16 + .5 * i / 12) * -.88, -.62 + 1.24 * (.16 + .5 * i / 12)) for i in range(13)], light, s * .030)


def leaf(x, y, long, wide, turn_, colour, rib):
    c, q = math.cos(math.radians(turn_)), math.sin(math.radians(turn_))
    go = lambda a, b: ((x + a * c - b * q) * K, (y + a * q + b * c) * K)
    d.polygon([go(long * t / 16, wide * math.sin(math.pi * t / 16) ** .8) for t in range(17)] + [go(long * t / 16, -wide * math.sin(math.pi * t / 16) ** .8) for t in range(16, -1, -1)], fill=colour)
    d.line([go(0, 0), go(long * .92, 0)], fill=rib, width=round(wide * .16 * K))


# -- the can: 1344 by 768, once round -------------------------------------------------------------------------
W, H = 1344, 768
box(0, 0, W, H, CREAM)
for y0, y1, colour in ((0, 34, AMBER), (44, 54, RUST), (664, 676, RUST), (690, H, AMBER)):
    box(0, y0, W, y1, colour)
wave = lambda x, a, b, h: b + a * math.sin(4 * math.pi * x / W + h)
for (a, b, h), colour in zip(((40, 470, .3), (34, 520, .3), (28, 566, .3), (22, 606, .3)), (AMBER, (228, 190, 110), RUST, BROWN)):
    d.polygon(at([(x, wave(x, a, b, h)) for x in range(0, W + 1, 8)] + [(W, 664), (0, 664)], 0, 0), fill=colour)
for face in (230, 230 + W // 2):
    d.ellipse(((face - 196) * K, 104 * K, (face + 196) * K, 496 * K), fill=BROWN)
    d.ellipse(((face - 187) * K, 113 * K, (face + 187) * K, 487 * K), fill=(250, 243, 220))
    leaf(face - 24, 206, 132, 32, -28, LEAF, (170, 184, 122))
    leaf(face - 36, 210, 124, 30, -152, (104, 124, 72), (160, 174, 112))
    almond(face - 50, 312, 204, 196, (188, 118, 62), (216, 156, 96), (158, 92, 46))
    almond(face + 58, 322, 196, 158, (200, 130, 70), (226, 168, 108), (168, 100, 50))
    # What is wrung out of them.
    x, y = face + 4, 408
    d.polygon(at([(0, -58)] + arc(0, 14, 30, 30, -28, 208), x, y), fill=(120, 172, 176))
    line(arc(x, y + 14, 18, 18, 100, 165), (226, 240, 236), 5)
for x0 in (484, 484 + W // 2):
    box(x0, 120, x0 + 164, 420, (250, 243, 220), 10)
    for k in range(11):
        scrawl(x0 + 14, 140 + 15 * k, own.uniform(92, 130), 8, INK, 2.4)
    bars(x0 + 18, 318, 128, 84)

# -- the clock: 704 by 704 ----------------------------------------------------------------------------------------
X0, C = W, 352
box(X0, 0, N, 704, (236, 230, 212))
for k in range(60):
    a = math.radians(6 * k)
    big = k % 5 == 0
    r0, r1 = (300 if big else 316), 334
    line([(X0 + C + math.sin(a) * r0, C - math.cos(a) * r0), (X0 + C + math.sin(a) * r1, C - math.cos(a) * r1)], INK, 9 if big else 3.6)


def figure(n, cx, cy, s):
    """A numeral in strokes, s tall."""
    w = s * .30
    if n == 1:
        return [[(cx - w * .5, cy - s * .32), (cx + w * .15, cy - s * .5), (cx + w * .15, cy + s * .5)]]
    if n == 2:
        return [arc(cx, cy - s * .24, w * .92, s * .26, -165, 25) + [(cx - w, cy + s * .5), (cx + w, cy + s * .5)]]
    if n == 3:
        return [arc(cx, cy - s * .26, w * .86, s * .24, -160, 88), arc(cx, cy + s * .24, w * .98, s * .26, -88, 160)]
    if n == 4:
        return [[(cx + w * .45, cy + s * .5), (cx + w * .45, cy - s * .5), (cx - w * 1.05, cy + s * .2), (cx + w * 1.1, cy + s * .2)]]
    if n == 5:
        return [[(cx + w * .8, cy - s * .5), (cx - w * .66, cy - s * .5), (cx - w * .8, cy - s * .04)] + arc(cx - w * .02, cy + s * .19, w * .98, s * .31, -140, 150)]
    if n == 6:
        return [[(cx + w * .62, cy - s * .5)] + arc(cx + w * .5, cy + s * .16, w * 1.42, s * .62, -115, -180), arc(cx, cy + s * .20, w * .92, s * .30, 0, 360, 30)]
    if n == 7:
        return [[(cx - w, cy - s * .5), (cx + w, cy - s * .5), (cx - w * .25, cy + s * .5)]]
    if n == 8:
        return [arc(cx, cy - s * .26, w * .80, s * .24, 0, 360, 30), arc(cx, cy + s * .23, w * .98, s * .27, 0, 360, 30)]
    if n == 9:
        return [[(cx - w * .62, cy + s * .5)] + arc(cx - w * .5, cy - s * .16, w * 1.42, s * .62, 65, 0), arc(cx, cy - s * .20, w * .92, s * .30, 0, 360, 30)]
    return [arc(cx, cy, w * .95, s * .5, 0, 360, 36)]


for n in range(1, 13):
    a = math.radians(30 * n)
    cx, cy, s = X0 + C + math.sin(a) * 240, C - math.cos(a) * 240, 74
    parts = [int(c) for c in str(n)]
    for i, c in enumerate(parts):
        off = 0 if len(parts) == 1 else (i - .5) * (36 if n == 11 else 48) + (-3 if n in (10, 12) and i == 0 else 0)
        for stroke in figure(c, cx + off, cy, s):
            line(stroke, INK, 10)

# -- the duster: 1024 by 832, once round, from 1216 to 2048 down ----------------------------------------------
Y0, W, H = 1216, 1024, 832
BLUE, PALE = (40, 106, 130), (236, 234, 224)
box(0, Y0, W, N, PALE)
for i in range(60):  # Paler towards the top, as breath is.
    t = i / 60
    y = Y0 + H - 420 + 420 * t
    box(0, y, W, y + 8, tuple(round(a + (b - a) * min(1, t * 1.5) ** .7) for a, b in zip((150, 188, 196), BLUE)))
for x0, turn_ in ((0, 0), (W // 2, 0)):
    c = x0 + W // 4
    for k in range(7):  # A blast from a nozzle, and what it blows away.
        a = math.radians(-34 + 68 * k / 6)
        long = 196 - 40 * abs(k - 3) / 3
        d.polygon(at([(math.cos(a - .045) * 74, math.sin(a - .045) * 74), (math.cos(a) * long, math.sin(a) * long), (math.cos(a + .045) * 74, math.sin(a + .045) * 74)], c - 110, Y0 + 250), fill=BLUE)
    for _ in range(26):
        a, q = math.radians(own.uniform(-38, 38)), own.uniform(214, 262)
        x, y, s = c - 110 + math.cos(a) * q, Y0 + 250 + math.sin(a) * q, own.uniform(2.5, 7)
        d.rectangle(((x - s) * K, (y - s) * K, (x + s) * K, (y + s * .6) * K), fill=(120, 112, 98))
    box(c - 196, Y0 + 228, c - 120, Y0 + 272, INK, 6)
    box(c - 124, Y0 + 243, c - 52, Y0 + 257, (190, 52, 40), 5)
    box(c - 200, Y0 + 84, c + 200, Y0 + 96, BLUE)
    box(c - 200, Y0 + 104, c + 60, Y0 + 110, BLUE)
    # A crystal of frost, for what it does upside down.
    for k in range(6):
        a = math.radians(60 * k)
        go = lambda q, b: (c + math.cos(a + b) * q, Y0 + 620 + math.sin(a + b) * q)
        line([go(0, 0), go(92, 0)], PALE, 9)
        for q in (40, 66):
            for s in (-1, 1):
                line([go(q, 0), go(q + 24, s * 20 / q)], PALE, 7)
box(W // 2 - 60, Y0 + 130, W // 2 + 60, Y0 + 520, PALE)
for k in range(12):
    scrawl(W // 2 - 50, Y0 + 150 + 17 * k, own.uniform(66, 88), 8, INK, 2.4)
bars(W // 2 - 48, Y0 + 370, 96, 120)

# -- the extinguisher's label: 1024 by 512, from 1024, 768: half way round ---------------------------------------
X0, Y0, W, H = 1024, 768, 1024, 448
RED = (168, 36, 28)
box(X0, Y0, N, Y0 + H, CREAM)
box(X0, Y0 + 14, N, Y0 + 22, RED)
box(X0, Y0 + H - 22, N, Y0 + H - 14, RED)
for k in range(3):  # Pull the pin; point it low; squeeze.
    x, y = X0 + 196 + 218 * k, Y0 + 52
    box(x, y, x + 196, y + 232, RED, 12)
    box(x + 7, y + 7, x + 189, y + 225, (250, 243, 224), 8)
    box(x + 30, y + 96, x + 84, y + 210, RED, 18)
    box(x + 46, y + 78, x + 68, y + 100, INK)
    if k == 0:
        line([(x + 34, y + 74), (x + 92, y + 74)], INK, 7)
        line(arc(x + 128, y + 74, 20, 20, 0, 360, 30), INK, 7)
        line([(x + 154, y + 74), (x + 178, y + 74)], RED, 7)
        line([(x + 166, y + 62), (x + 178, y + 74), (x + 166, y + 86)], RED, 7)
    elif k == 1:
        line([(x + 60, y + 82), (x + 96, y + 84), (x + 108, y + 120), (x + 122, y + 144)], INK, 8)
        for s in (-1, 0, 1):
            line([(x + 130, y + 156 + 4 * s), (x + 162, y + 184 + 14 * s)], (96, 150, 170), 5)
        d.polygon(at([(150, 212), (184, 212), (178, 188), (170, 200), (166, 178), (158, 198)], x, y), fill=(222, 120, 40))
    else:
        line([(x + 40, y + 80), (x + 108, y + 72)], INK, 8)
        line([(x + 40, y + 66), (x + 108, y + 40)], INK, 8)
        for s in (-1, 1):
            line([(x + 136, y + 56 + s * 46), (x + 136, y + 56 + s * 16)], RED, 7)
            line([(x + 124, y + 56 + s * 28), (x + 136, y + 56 + s * 16), (x + 148, y + 56 + s * 28)], RED, 7)
for k in range(5):
    scrawl(X0 + 200, Y0 + 312 + 20 * k, own.uniform(420, 600), 10, INK, 3)
for x in (X0 + 30, N - 170):
    for k in range(14):
        scrawl(x, Y0 + 60 + 24 * k, own.uniform(90, 130), 9, INK, 2.6)

# -- a gauge, 256 square, and a candle's label, 640 by 256: from 1024, 1792 ------------------------------------------------
X0, Y0 = 1024, 1792
box(X0, Y0 - 300, N, N, CREAM)
box(X0, Y0, X0 + 256, N, (244, 240, 228))
for a0, a1, colour in ((-215, -150, RED), (-150, -40, (74, 130, 74)), (-40, 35, (214, 160, 50))):
    line(arc(X0 + 128, Y0 + 128, 88, 88, a0, a1), colour, 26)
line([(X0 + 128, Y0 + 128), (X0 + 128 + 76 * math.cos(math.radians(-96)), Y0 + 128 + 76 * math.sin(math.radians(-96)))], INK, 9)
d.ellipse(((X0 + 114) * K, (Y0 + 114) * K, (X0 + 142) * K, (Y0 + 142) * K), fill=INK)
X0 += 320
box(X0 + 12, Y0 + 12, X0 + 628, Y0 + 244, RUST)
box(X0 + 18, Y0 + 18, X0 + 622, Y0 + 238, CREAM)
for s in (-1, 1):
    for k in range(5):
        leaf(X0 + 320 + s * (40 + 44 * k), Y0 + 128 + 4 * k, 58, 15, -58 if s > 0 else -122, LEAF, (168, 182, 120))
        leaf(X0 + 320 + s * (40 + 44 * k), Y0 + 128 + 4 * k, 58, 15, 58 if s > 0 else 122, (104, 124, 72), (160, 174, 112))
    line([(X0 + 320 + s * 30, Y0 + 128), (X0 + 320 + s * 262, Y0 + 146)], (104, 124, 72), 5)
d.polygon(at([(0, -66)] + arc(0, 14, 34, 34, -30, 210), X0 + 320, Y0 + 128), fill=AMBER)

a = np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255
# Ink that has been under a tube for forty years, and does not lie quite evenly.
white = np.random.default_rng(404).normal(size=(N, N))
f_ = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N))
soft = np.real(np.fft.ifft2(np.fft.fft2(white) * np.exp(-(f_ / 22) ** 2)))
a = a * (1 + .012 * soft / soft.std())[..., None] * np.array((1, .985, .94))
OUT.mkdir(parents=True, exist_ok=True)
Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / "print_x.jpg", quality=90)
