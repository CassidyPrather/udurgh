"""Rooms/DevRoom/Textures: painted block, tile, tin and what hangs on the walls behind a mall. Run with any Python that has numpy
and Pillow:

    python Art/rooms/DevRoom/make_textures.py [name ...]

Everything is drawn here. The first row of an array is the bottom one."""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/DevRoom/Textures"
dice = np.random.default_rng(7)
TAU = math.tau


def hexed(c):
    return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloud(h, w, power, low=1, high=9999, stretch=(1, 1)):
    """Noise that repeats. stretch: how much longer than itself a cloud is, along x and along y."""
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0], np.fft.fftfreq(h, 1 / h) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def blur(a, k):
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * k) ** 2 * (fx * fx + fy * fy))))


class Pen:
    """Shapes on a picture that repeats from side to side and from top to bottom."""
    def __init__(self, h, w, up=2):
        self.h, self.w, self.up = h, w, up
        self.im = Image.new("L", (w * up, h * up), 0)
        self.d = ImageDraw.Draw(self.im)

    def _each(self, pts):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        for ox in (-self.w, 0, self.w):
            for oy in (-self.h, 0, self.h):
                if max(xs) + ox > -9 and min(xs) + ox < self.w + 9 and max(ys) + oy > -9 and min(ys) + oy < self.h + 9:
                    yield [((x + ox) * self.up, (y + oy) * self.up) for x, y in pts]

    def line(self, pts, wide, shade):
        for q in self._each(pts):
            self.d.line(q, fill=int(255 * min(1, shade)), width=max(1, round(wide * self.up)), joint="curve")

    def shape(self, pts, shade):
        for q in self._each(pts):
            self.d.polygon(q, fill=int(255 * min(1, shade)))

    def done(self):
        return np.asarray(self.im.resize((self.w, self.h), Image.LANCZOS), np.float64) / 255


def flake(pen, x, y, r, rough=.45, flat=1.0, shade=1):
    n = int(max(9, min(22, r * 1.6)))
    p1, p2, k1, k2, turn = dice.uniform(0, TAU), dice.uniform(0, TAU), dice.normal() * .7, dice.normal() * .5, dice.uniform(-.5, .5)
    pts = []
    for i in range(n):
        a = TAU * i / n
        q = r * max(.35, 1 + rough * (k1 * math.cos(2 * a + p1) + k2 * math.cos(3 * a + p2) + .28 * dice.normal()))
        u, v = math.cos(a) * q, math.sin(a) * q * flat
        pts.append((x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn)))
    pen.shape(pts, shade)


def keep(name, a, quality=90):
    a = np.clip(a, 0, 1)
    if a.ndim == 2:
        a = np.dstack([a] * 3)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((a[::-1] * 255 + .5).astype(np.uint8)).save(OUT / name, quality=quality, subsampling=0)
    print(name, a.shape)


def bumps(name, high, k=1.0, half=False):
    if half:
        h, w = high.shape
        high = high.reshape(h // 2, 2, w // 2, 2).mean((1, 3))
    dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) / 2 * k, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) / 2 * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    keep(name, n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, 92)


def over(a, c, t):
    c = hexed(c) if isinstance(c, str) else c
    return a + (c - a) * np.clip(t, 0, 1)[..., None]


def full(c, h, w):
    return np.ones((h, w, 1)) * hexed(c)


# -- the walls ------------------------------------------------------------------------------------------------
LOW, STRIPE, HIGH = "#5f8a80", "#b98d50", "#e9e1cd"


def block():
    """4.8 m of wall, 3.2 m high: twelve blocks by sixteen courses, with the paint on, as high as it is in the room, so that
    what trolleys and mops do is where they do it."""
    n, W_, H_ = 2048, 4.8, 3.2
    x, y = np.meshgrid((np.arange(n) + .5) / n * W_, (np.arange(n) + .5) / n * H_)
    course = np.floor(y / .2).astype(int)
    along = x / .4 + (course % 2) * .5
    which = np.floor(along).astype(int) % 12
    u, v = (along % 1) * .4, y % .2
    wob = cloud(n, n, 1.4, 8, 120) * .0006
    edge = np.minimum(np.minimum(u, .4 - u), np.minimum(v, .2 - v)) + wob
    face = smooth(.0035, .0085, edge)                          # 0 in the joint, 1 on the block
    each = dice.uniform(-1, 1, (16, 12))[course % 16, which]
    grit, pores = cloud(n, n, .55, 60, 700), cloud(n, n, .9, 60, 420)
    pits = smooth(1.75, 2.6, pores) * face
    big = cloud(n, n, 1.9, 1, 12)
    # The paint. The edges of the stripe were cut in by hand.
    hand = cloud(1, n, 1.6, 2, 60)[0] * .0018
    a = full(LOW, n, n)
    a = over(a, STRIPE, smooth(1.2 - .0012, 1.2 + .0012, y + hand))
    a = over(a, HIGH, smooth(1.4 - .0012, 1.4 + .0012, y + np.roll(hand, 700)))
    a = a * (1 + .022 * each + .018 * big + .010 * grit)[..., None]
    a = a * (1 - .17 * (1 - face))[..., None]                  # dirt lies in the joints
    # Hands and trolleys: scuffs that lie down, at the height of a bumper and of a deck.
    scuff, chip = Pen(n, n, 1), Pen(n, n, 2)
    px, py = n / W_, n / H_
    for _ in range(330):
        high = dice.choice([dice.normal(.28, .07), dice.normal(.62, .10), dice.normal(1.02, .10), dice.uniform(.1, 1.6)], p=[.38, .24, .24, .14])
        x0, long, tilt = dice.uniform(0, W_), .03 + .5 * dice.uniform() ** 3, dice.normal() * .012
        pts = [((x0 + long * t) * px, (high + tilt * t + .003 * math.sin(t * 5 + x0)) * py) for t in np.linspace(0, 1, 7)]
        scuff.line(pts, dice.uniform(1, 4.2), dice.uniform(.15, .8))
    scuff = blur(scuff.done(), .8) * smooth(-1.2, .8, cloud(n, n, 1.0, 20, 300))
    spots = [(dice.uniform(0, n), dice.normal(.27, .035)) for _ in range(9)] + [(dice.uniform(0, n), dice.normal(.66, .05)) for _ in range(5)]
    for _ in range(190):                                       # where a corner has hit once it hits again
        x0, high = spots[int(dice.integers(0, len(spots)))]
        flake(chip, x0 + dice.normal() * 62, max(.02, high + dice.normal() * .035) * py, 1.0 + 12 * dice.uniform() ** 6, flat=1.5 * dice.uniform(.5, 1))
    for _ in range(60):
        flake(chip, dice.uniform(0, n), dice.uniform(.05, 1.5) * py, 1.0 + 4 * dice.uniform() ** 4)
    for _ in range(16):                                        # the arrises go first
        c, k = int(dice.integers(0, 7)), int(dice.integers(0, 12))
        flake(chip, (k + (c % 2) * .5) * .4 * px + dice.normal() * 2, (c * .2 + dice.uniform(.02, .18)) * py, 2 + 8 * dice.uniform() ** 2, flat=1.9)
    chip = chip.done()
    rim = np.clip(blur(chip, 2.0) * 2.2, 0, 1)
    old = smooth(-.3, .5, cloud(n, n, 1.2, 10, 200))
    a = over(a, "#34332f", scuff * .42)
    a = over(a, "#c9bf9f", rim * .55)                          # what it was painted before
    a = over(a, np.array([.52, .51, .48]) * (1 + .16 * grit)[..., None], smooth(.45, .75, chip + .12 * old - .06))
    foot = smooth(.34, .02, y + .05 * big)                     # where the mop comes to
    a = over(a, "#4d4a3f", foot * .34)
    run = smooth(1.0, 2.6, cloud(n, n, 1.5, 3, 120, (1, 9))) * smooth(3.1, 1.6, y)
    a = over(a, "#8d8264", run * .13)
    keep("block_c.jpg", a, 88)
    bumps("block_n.jpg", (face * 5.2 + grit * .16 + pores * .12 - pits * 1.4 - chip * 1.1 + big * .1), .62, half=True)


def vct():
    """2.44 m of floor: eight by eight tiles of a foot. Each has its streaks, and its neighbours have them across. A few are from
    another box."""
    n = 1024
    y, x = np.mgrid[0:n, 0:n]
    i, j = x // 128, y // 128
    u, v = x % 128, y % 128
    a1, a2 = cloud(n, n, 1.15, 5, 260, (5, 1)), cloud(n, n, 1.15, 5, 260, (1, 5))
    even = (i + j) % 2 == 0
    streak = np.where(even, a1, a2)
    fine = np.where(even, a2, a1) * .3 + cloud(n, n, .5, 90) * .5
    tint = dice.uniform(-1, 1, (8, 8))
    a = full("#c9bfa7", n, n) * (1 + .016 * tint[j, i])[..., None]
    for (p, q), c in {(1, 6): "#b9b7a4", (5, 2): "#bda98a", (6, 6): "#c2b08e"}.items():
        a = np.where(((i == p) & (j == q))[..., None], hexed(c), a)
    a = over(a, "#8c7f68", smooth(.55, 1.9, streak) * .42)
    a = over(a, "#efe8d6", smooth(.7, 2.0, -streak) * .45)
    a = a * (1 + .018 * fine)[..., None]
    edge = np.minimum(np.minimum(u, 127 - u), np.minimum(v, 127 - v))
    joint = smooth(1.5, .2, edge)
    a = over(a, "#5d5444", joint * .62)
    hair = Pen(n, n, 2)
    for _ in range(520):
        x0, y0, w, far = dice.uniform(0, n), dice.uniform(0, n), dice.uniform(0, TAU), dice.uniform(8, 90)
        hair.line([(x0 + math.cos(w + .2 * t) * far * t, y0 + math.sin(w + .2 * t) * far * t) for t in (0, .33, .66, 1)], dice.uniform(.5, 1), dice.uniform(.2, .9))
    hair = hair.done()
    a = over(a, "#f3ecdc", hair * .22)
    heel = Pen(n, n, 2)
    for _ in range(34):
        x0, y0, w, far, bend = dice.uniform(0, n), dice.uniform(0, n), dice.uniform(0, TAU), dice.uniform(12, 60), dice.normal() * .8
        heel.line([(x0 + math.cos(w + bend * t) * far * t, y0 + math.sin(w + bend * t) * far * t) for t in np.linspace(0, 1, 8)], dice.uniform(1, 3.2), dice.uniform(.3, .9))
    a = over(a, "#3a342c", blur(heel.done(), .6) * .38)
    a = over(a, "#8a7c62", smooth(.6, 2.4, cloud(n, n, 1.8, 2, 30)) * .16)
    keep("vct_c.jpg", a, 90)
    bumps("vct_n.jpg", cloud(n, n, 1.8, 3, 40) * .5 + tint[j, i] * .35 * smooth(0, 4, edge) - joint * 1.0 - hair * .12, .55, half=True)


def ceiltile():
    """One tile, two feet square, with pinholes and worm holes."""
    n = 512
    hole = Pen(n, n, 2)
    for _ in range(2100):
        flake(hole, dice.uniform(0, n), dice.uniform(0, n), dice.uniform(.45, 1.25), shade=dice.uniform(.5, 1))
    for _ in range(330):
        x, y, w = dice.uniform(0, n), dice.uniform(0, n), dice.normal() * .5
        pts = [(x, y)]
        for _ in range(int(dice.integers(3, 8))):
            w += dice.normal() * .8
            x, y = x + math.cos(w) * 3, y + math.sin(w) * 3
            pts.append((x, y))
        hole.line(pts, dice.uniform(1.2, 2.8), dice.uniform(.6, 1))
    hole = hole.done()
    soft_ = cloud(n, n, 1.4, 2, 120)
    a = full("#e6e2d6", n, n) * (1 + .012 * soft_ + .012 * cloud(n, n, .3, 60))[..., None]
    a = over(a, "#716a5c", hole * .72)
    keep("ceiltile_c.jpg", a, 90)
    bumps("ceiltile_n.jpg", soft_ * .25 - hole * 2.2, .7)


def galv():
    """Galvanised sheet, 60 cm: spangles."""
    n = 512
    pts = dice.uniform(0, n, (420, 2))
    y, x = np.mgrid[0:n, 0:n]
    best, second, who = np.full((n, n), 1e9), np.full((n, n), 1e9), np.zeros((n, n), int)
    for k, (px, py) in enumerate(pts):
        dx, dy = np.abs(x - px), np.abs(y - py)
        d = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy))
        nearer = d < best
        second = np.where(nearer, best, np.minimum(second, d))
        who, best = np.where(nearer, k, who), np.where(nearer, d, best)
    tone = dice.uniform(-1, 1, len(pts))[who]
    a = full("#a9adae", n, n) * (1 + .075 * tone + .03 * cloud(n, n, 1.2, 4, 200) - .04 * smooth(2, 0, second - best))[..., None]
    a = over(a, "#e2e4e0", smooth(1.2, 2.6, cloud(n, n, 1.6, 2, 60)) * .3)
    keep("galv_c.jpg", a, 90)


def tinwork():
    """Baked enamel on steel, white so that it can be any colour, a metre of it. It is rubbed, and chipped here and there."""
    n = 512
    peel, big = cloud(n, n, .9, 40, 240), cloud(n, n, 1.9, 1, 14)
    hair, chip = Pen(n, n, 2), Pen(n, n, 2)
    for _ in range(260):
        x, y, w, far = dice.uniform(0, n), dice.uniform(0, n), dice.uniform(0, TAU), dice.uniform(6, 80)
        hair.line([(x, y), (x + math.cos(w) * far, y + math.sin(w) * far)], dice.uniform(.5, .9), dice.uniform(.2, .8))
    for _ in range(3):                                         # few, and close together: something has hit it there
        x, y = dice.uniform(0, n), dice.uniform(0, n)
        for _ in range(5):
            flake(chip, x + dice.normal() * 16, y + dice.normal() * 9, .6 + 2.2 * dice.uniform() ** 3)
    hair, chip = hair.done(), chip.done()
    a = full("#dcdcd6", n, n) * (1 + .03 * big + .010 * peel)[..., None]
    a = over(a, "#f4f4f0", hair * .3)
    a = over(a, "#a29a8a", smooth(.9, 2.6, cloud(n, n, 1.6, 3, 90, (1, 5))) * .25)
    a = over(a, "#7d766a", chip * .8)
    keep("tinwork_c.jpg", a, 90)
    bumps("tinwork_n.jpg", peel * .16 + big * .2 - chip * 1.5 - hair * .2, .6)


def carton():
    """Corrugated board, half a metre. The flutes run up."""
    n = 512
    y, x = np.mgrid[0:n, 0:n]
    flute = np.sin(x / n * TAU * 64)
    a = full("#b98f5f", n, n) * (1 + .018 * flute + .03 * cloud(n, n, 1.5, 2, 60) + .03 * cloud(n, n, .5, 60) + .02 * cloud(n, n, .8, 10, 250, (1, 8)))[..., None]
    a = over(a, "#8a6238", smooth(1.4, 2.8, cloud(n, n, 1.2, 4, 80)) * .3)
    keep("carton_c.jpg", a, 90)


def quilt():
    """A mover's blanket, 46 cm: sewn in diamonds, two by two of them."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    a, b = (2 * (x + y)) % 1, (2 * (x - y)) % 1
    ea, eb = np.minimum(a, 1 - a), np.minimum(b, 1 - b)
    seam_ = np.minimum(ea, eb)
    puff = (np.sin(math.pi * a) * np.sin(math.pi * b)) ** .5
    pucker = np.sin(np.where(ea < eb, x - y, x + y) * TAU * 17 + cloud(n, n, 1.5, 3, 40)) * smooth(.22, .02, seam_)
    felt = cloud(n, n, .6, 30)
    stitch = smooth(.020, .006, seam_) * smooth(-.2, .3, np.sin(np.where(ea < eb, x - y, x + y) * TAU * 46))
    c = full("#8f9698", n, n) * (.70 + .36 * smooth(0, .22, seam_) + .035 * felt + .05 * pucker)[..., None]
    c = over(c, "#e8e2d0", stitch * .8)
    keep("quilt_c.jpg", c, 90)
    bumps("quilt_n.jpg", puff * 26 + pucker * 2.0 + felt * .25, .5)


# -- printed things ---------------------------------------------------------------------------------------------
def prints():
    """Four by four cells of 256. Not a letter in any. Rows are counted from the top.
    0-2: colleagues of the month. 3: mind, it is slippery. 4,5 (and the two under them): the map of a mall. 6: a time card. 7: ruled paper.
    10: a calendar's picture. 11: its month. 12: the list of breakers. 13: a carton's marks. 14: a dial of pressure. 15: a poster."""
    S = 4
    im = Image.new("RGB", (1024 * S, 1024 * S), "#efe9da")
    d = ImageDraw.Draw(im)

    def cell(k, c):
        x, y = k % 4 * 256 * S, k // 4 * 256 * S
        d.rectangle((x, y, x + 256 * S - 1, y + 256 * S - 1), fill=c)
        return lambda *q: [((x + a * S) if i % 2 == 0 else (y + a * S)) for i, a in enumerate(q)]

    def oval(p, cx, cy, rx, ry, fill, turn=0):
        pts = []
        for i in range(48):
            a = TAU * i / 48
            u, v = math.cos(a) * rx, math.sin(a) * ry
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            pts += [cx + u * c - v * s, cy + u * s + v * c]
        d.polygon(p(*pts), fill=fill)

    def rabbit(p, fur, inner, lean, flop, dress, eye="#231f1c"):
        for s in (-1, 1):
            t = s * 12 + lean + (flop if s > 0 else 0)
            ox, oy = 128 + s * 25, 88
            a = math.radians(t)
            cx, cy = ox + math.sin(a) * 38, oy - math.cos(a) * 38
            oval(p, cx, cy, 16, 47, fur, t)
            oval(p, cx, cy + 3, 8, 35, inner, t)
        oval(p, 128, 262, 82, 66, dress)
        oval(p, 128, 138, 56, 50, fur)
        for s in (-1, 1):
            oval(p, 128 + s * 27, 156, 25, 21, fur)
            oval(p, 128 + s * 24, 130, 7, 9, eye)
            oval(p, 128 + s * 24 + 2, 127, 2.4, 2.8, "#ffffff")
        oval(p, 128, 149, 6, 4.4, inner)
        d.line(p(128, 152, 128, 160), fill=eye, width=2 * S)
        d.arc(p(114, 150, 128, 166), 20, 160, fill=eye, width=2 * S)
        d.arc(p(128, 150, 142, 166), 20, 160, fill=eye, width=2 * S)
    p = cell(0, "#7fa3ad"); rabbit(p, "#e9dfcf", "#d9a79a", -3, 0, "#2f5d6b")
    d.polygon(p(114, 200, 142, 200, 128, 218), fill="#efe9da"); d.polygon(p(122, 212, 134, 212, 138, 254, 118, 254), fill="#c98f3c")
    p = cell(1, "#c8b48a"); rabbit(p, "#8a6a4e", "#d3a48e", 4, 62, "#5f8a80")
    d.pieslice(p(76, 66, 180, 158), 180, 360, fill="#c98f3c"); d.rounded_rectangle(p(68, 108, 188, 118), 5 * S, fill="#b57c2c")
    p = cell(2, "#a9a5b8"); rabbit(p, "#565a60", "#c9a49c", 0, -8, "#d8cba8")
    for s in (-1, 1):
        d.ellipse(p(128 + s * 24 - 16, 114, 128 + s * 24 + 16, 146), outline="#1f1d1c", width=3 * S)
    d.line(p(120, 128, 136, 128), fill="#1f1d1c", width=3 * S)
    # Slippery: a rabbit with its feet gone from under it.
    p = cell(3, "#e8b92e"); ink = "#1d1b18"
    d.polygon(p(128, 22, 240, 218, 16, 218), outline=ink, fill="#e8b92e"); d.line(p(128, 22, 240, 218, 16, 218, 128, 22), fill=ink, width=9 * S, joint="curve")
    oval(p, 140, 100, 15, 13, ink); oval(p, 152, 78, 5, 17, ink, 25); oval(p, 163, 86, 5, 17, ink, 55)
    d.line(p(136, 110, 116, 146), fill=ink, width=17 * S); d.line(p(116, 146, 152, 158, 178, 146), fill=ink, width=11 * S, joint="curve")
    d.line(p(116, 146, 142, 172, 172, 178), fill=ink, width=11 * S, joint="curve"); d.line(p(132, 116, 104, 118, 92, 100), fill=ink, width=8 * S, joint="curve")
    d.line(p(132, 116, 160, 122), fill=ink, width=8 * S)
    d.line(p(62, 198, 100, 192, 130, 200, 168, 194, 196, 200), fill=ink, width=6 * S, joint="curve")
    # A calendar: a hill and a moon, then the days.
    p = cell(10, "#9fc0c4"); oval(p, 186, 62, 26, 26, "#f6eecb"); oval(p, 60, 262, 150, 90, "#5f8a80"); oval(p, 220, 280, 140, 86, "#3f6f66")
    oval(p, 98, 164, 13, 10, "#f2ede0"); oval(p, 110, 153, 8, 7, "#f2ede0"); oval(p, 107, 140, 3, 9, "#f2ede0", -14); oval(p, 114, 140, 3, 9, "#f2ede0", 10)
    # The map, two cells by two.
    p = cell(4, "#efe9da"); d.rectangle(p(0, 0, 512, 512), fill="#f0ead9")
    d.rectangle(p(0, 0, 512, 60), fill="#2c5f6e")
    for k, c in enumerate(("#c98f3c", "#5f8a80", "#b8584a")):
        d.rectangle(p(0, 66 + k * 9, 512, 71 + k * 9), fill=c)
    pal = ["#d99a4a", "#7fa79c", "#c9705f", "#8a9dbb", "#dcc173", "#a98fb0"]
    d.polygon(p(40, 200, 96, 150, 200, 150, 220, 128, 292, 128, 312, 150, 416, 150, 472, 200, 472, 330, 416, 380, 312, 380, 292, 402, 220, 402, 200, 380, 96, 380, 40, 330), fill="#cfc6b0")
    pick = np.random.default_rng(3)
    for k in range(9):
        x0 = 100 + k * 35
        if not 3 < k < 5:
            d.rectangle(p(x0, 156, x0 + 32, 214 + pick.integers(0, 14)), fill=pal[int(pick.integers(0, 6))])
            d.rectangle(p(x0, 318 - pick.integers(0, 14), x0 + 32, 374), fill=pal[int(pick.integers(0, 6))])
    d.rectangle(p(46, 212, 90, 318), fill="#5f8a80"); d.rectangle(p(422, 212, 466, 318), fill="#c98f3c")
    d.rectangle(p(226, 134, 286, 200), fill="#b8584a"); d.rectangle(p(226, 330, 286, 396), fill="#8a9dbb")
    d.ellipse(p(228, 236, 284, 292), fill="#f0ead9", outline="#2c5f6e", width=4 * S); d.ellipse(p(244, 252, 268, 276), fill="#7fb3c4")
    d.ellipse(p(336, 256, 354, 274), fill="#c22f2a"); d.polygon(p(337, 268, 353, 268, 345, 286), fill="#c22f2a"); d.ellipse(p(341, 261, 349, 269), fill="#ffffff")
    for row in range(3):
        for col in range(6):
            x0, y0 = 44 + col * 74, 424 + row * 26
            d.rectangle(p(x0, y0, x0 + 13, y0 + 13), fill=pal[(row * 6 + col) % 6]); d.rectangle(p(x0 + 19, y0 + 4, x0 + 38 + (row * 7 + col * 5) % 22, y0 + 8), fill="#8b8573")
    # A time card.
    p = cell(6, "#ead9a8"); d.rectangle(p(0, 0, 256, 30), fill="#b8584a")
    for k in range(9):
        d.line(p(12, 58 + k * 21, 244, 58 + k * 21), fill="#b89c6a", width=S)
    for x0 in (52, 100, 148, 196):
        d.line(p(x0, 46, x0, 240), fill="#b89c6a", width=S)
    p = cell(7, "#f4f0e2")
    for k in range(13):
        d.line(p(0, 34 + k * 17, 256, 34 + k * 17), fill="#a9bccb", width=S)
    d.line(p(34, 0, 34, 256), fill="#cf8f86", width=S)
    for k in range(6):
        d.rectangle(p(14, 38 + k * 34, 25, 49 + k * 34), outline="#6d675a", width=S)
        if k < 4:
            d.line(p(15, 43 + k * 34, 19, 48 + k * 34, 28, 34 + k * 34), fill="#2f5d6b", width=2 * S)
        d.line([c for t in range(24) for c in p(44 + t * (6 + k % 3), 46 + k * 34 + 3 * math.sin(t * 1.9 + k) - 2 * (t % 3 == 0))], fill="#4a5a66", width=int(1.4 * S))
    p = cell(11, "#f4f0e2"); d.rectangle(p(0, 0, 256, 34), fill="#c98f3c")
    for k in range(35):
        x0, y0 = 14 + k % 7 * 33, 50 + k // 7 * 39
        d.rectangle(p(x0, y0, x0 + 28, y0 + 33), outline="#b5ab94", width=S)
        if k < 17:
            d.line(p(x0 + 6, y0 + 7, x0 + 22, y0 + 26), fill="#b8584a", width=2 * S); d.line(p(x0 + 22, y0 + 7, x0 + 6, y0 + 26), fill="#b8584a", width=2 * S)
    p = cell(12, "#efe8d2")
    for k in range(12):
        for s in (0, 1):
            d.rectangle(p(12 + s * 122, 14 + k * 20, 28 + s * 122, 26 + k * 20), outline="#8b8573", width=S)
            d.line(p(36 + s * 122, 21 + k * 20, 36 + s * 122 + 28 + (k * 29 + s * 17) % 48, 21 + k * 20), fill="#54606a", width=3 * S)
    p = cell(13, "#b98f5f"); mark = "#5a3f24"
    d.rectangle(p(24, 40, 116, 216), outline=mark, width=5 * S); d.polygon(p(70, 62, 98, 104, 42, 104), fill=mark); d.rectangle(p(62, 104, 78, 178), fill=mark); d.rectangle(p(42, 188, 98, 196), fill=mark)
    d.rectangle(p(140, 40, 232, 216), outline=mark, width=5 * S); d.polygon(p(160, 66, 212, 66, 204, 118, 168, 118), fill=mark); d.rectangle(p(183, 118, 189, 176), fill=mark); d.rectangle(p(164, 176, 208, 184), fill=mark)
    p = cell(14, "#efe9da"); d.ellipse(p(4, 4, 252, 252), fill="#f7f4ea", outline="#22201d", width=5 * S)
    for k in range(31):
        a = math.radians(225 - k * 9)
        r0 = 88 if k % 5 == 0 else 98
        d.line(p(128 + math.cos(a) * r0, 128 - math.sin(a) * r0, 128 + math.cos(a) * 110, 128 - math.sin(a) * 110), fill="#22201d" if k < 24 else "#b8332a", width=(4 if k % 5 == 0 else 2) * S)
    # A poster: a sunset behind a palm, as they had them.
    p = cell(15, "#e7b26a")
    for k, c in enumerate(("#2c5f6e", "#5f8a80", "#d9b06a", "#dd8f4e", "#c9604c")):
        d.rectangle(p(0, k * 34, 256, k * 34 + 34), fill=c)
    d.ellipse(p(70, 62, 186, 178), fill="#f3dd9a"); d.rectangle(p(0, 170, 256, 256), fill="#1f4a57")
    for k in range(6):
        d.rectangle(p(84 + k * 7, 180 + k * 12, 172 - k * 7, 184 + k * 12), fill="#e9b26a")
    out = im.resize((1024, 1024), Image.LANCZOS)
    a = np.asarray(out, np.float64)[::-1] / 255 * (1 + .012 * cloud(1024, 1024, 1.0, 20, 400))[..., None]
    keep("prints_x.jpg", a, 92)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("block", "vct", "ceiltile", "galv", "tinwork", "carton", "quilt", "prints"):
        globals()[name]()
