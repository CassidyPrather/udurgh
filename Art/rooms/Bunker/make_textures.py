"""Rooms/Bunker/Textures: concrete that was cast against boards, paint that has been driven through things, and what the screens show.
Run with any Python that has numpy and Pillow:

    python Art/rooms/Bunker/make_textures.py [name ...]

Everything is drawn here, and there is not a letter or a number in any of it. The first row of an array is the bottom one."""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/Bunker/Textures"
dice = np.random.default_rng(1)
TAU = math.tau


def hexed(c):
    return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloud(h, w, power, low=1, high=9999, stretch=(1, 1)):
    """Noise that repeats. stretch: how much longer than itself a cloud is, along x and along y."""
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0] * h / w, np.fft.fftfreq(h, 1 / h) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def grid(h, w):
    y, x = np.mgrid[0:h, 0:w]
    return (x + .5) / w, (y + .5) / h


def blur(a, k):
    """Of something that repeats."""
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * k) ** 2 * (fx * fx + fy * fy))))


class Pen:
    """Lines on a picture that repeats."""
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


def strokes(h, w, count, long, wide, bend=.25, way=None, light=(.5, 1), up=2):
    pen = Pen(h, w, up)
    for _ in range(count):
        x, y = dice.uniform(0, w), dice.uniform(0, h)
        a = dice.uniform(0, TAU) if way is None else way[0] + dice.normal() * way[1]
        far = dice.uniform(*long)
        n = int(min(26, max(4, far / 11)))
        step, turn = far / n, dice.normal() * bend * 8 / n
        pts = [(x, y)]
        for _ in range(n):
            a += turn + dice.normal() * bend * 3 / n
            x, y = x + math.cos(a) * step, y + math.sin(a) * step
            pts.append((x, y))
        pen.line(pts, dice.uniform(*wide), dice.uniform(*light))
    return pen.done()


def flakes(h, w, count, size, rough=.45, up=2):
    """Where paint has come off: ragged spots, most of them small."""
    pen = Pen(h, w, up)
    for _ in range(count):
        x, y = dice.uniform(0, w), dice.uniform(0, h)
        r = size[0] + (size[1] - size[0]) * dice.uniform() ** 4
        n = int(max(5, min(22, r * 1.6)))
        thin, turn = dice.uniform(.35, 1), dice.uniform(0, TAU)
        pts, p1, p2, k1, k2 = [], dice.uniform(0, TAU), dice.uniform(0, TAU), dice.normal() * .7, dice.normal() * .5
        n = max(n, 9)
        for i in range(n):                       # lumpy, not a star: what comes off comes off in one piece
            a = TAU * i / n
            q = r * max(.35, 1 + rough * (k1 * math.cos(2 * a + p1) + k2 * math.cos(3 * a + p2) + .28 * dice.normal()))
            u, v = math.cos(a) * q, math.sin(a) * q * thin
            pts.append((x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn)))
        pen.shape(pts, 1)
    return pen.done()


def stamp(field, x, y, r, fn):
    h, w = field.shape[:2]
    k = int(math.ceil(r))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    q = np.hypot(xx, yy) / r
    iy, ix = (yy + int(y)) % h, (xx + int(x)) % w
    field[iy, ix] = fn(field[iy, ix], q)


def keep(name, a, quality=90):
    a = np.clip(a, 0, 1)
    if a.ndim == 2:
        a = np.dstack([a] * 3)
    OUT.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((a[::-1] * 255 + .5).astype(np.uint8))
    im.save(OUT / name, **({} if name.endswith(".png") else dict(quality=quality, subsampling=0)))
    print(name, a.shape)


def bumps(name, high, k=1.0):
    dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) / 2 * k, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) / 2 * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    keep(name, n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, 92)


def over(a, c, t):
    return lerp(a, hexed(c) if isinstance(c, str) else c, np.clip(t, 0, 1)[..., None])


def full(c, h, w):
    return np.ones((h, w, 1)) * hexed(c)


# -- concrete -----------------------------------------------------------------------------------------------
def boards():
    """2.4 m of wall, cast against sixteen boards lying down. Each left its grain, its knots and a fin of cement beside it."""
    n, m = 1024, 16
    x, y = grid(n, n)
    edge = np.cumsum(dice.uniform(.8, 1.2, m))
    edge = np.concatenate([[0], edge / edge[-1]])
    wave = .0007 * np.sin(TAU * (2 * x + .3)) + .0005 * np.sin(TAU * (5 * x + .1))
    yy = (y + wave) % 1
    i = np.clip(np.searchsorted(edge, yy, side="right") - 1, 0, m - 1)
    lo, hi = edge[i], edge[i + 1]
    t = (yy - lo) / (hi - lo)
    ends = dice.uniform(0, 1, m)                      # where one board stops and the next in the row begins
    far = np.minimum(np.abs(x - ends[i]), 1 - np.abs(x - ends[i]))
    # The grain: noise drawn out along each board, with another piece of it for each.
    grain = np.zeros((n, n))
    tall = cloud(n, n, .75, 14, 420, (22, 1))
    knots = np.zeros((n, n))
    for b in range(m):
        s = dice.integers(0, n, 2)
        mask = i == b
        grain[mask] = np.roll(tall, tuple(s), (0, 1))[mask]
    for _ in range(26):
        stamp(knots, dice.uniform(0, n), dice.uniform(0, n), dice.uniform(6, 14), lambda p, q: np.maximum(p, (.5 + .5 * np.cos(q * 14)) * np.clip(1 - q, 0, 1)))
    level = dice.normal(0, 1, m)[i]
    fin = np.exp(-(np.minimum(t, 1 - t) * (hi - lo) * n / 2.2) ** 2) + .7 * np.exp(-(far * n / 1.6) ** 2)
    fin *= .55 + .45 * smooth(-.6, .8, cloud(n, n, 1.2, 2, 60, (4, 1)))
    under = np.exp(-(((1 - t) * (hi - lo) * n - 4.5) / 2.4) ** 2)                # the shadow below each fin
    holes = np.zeros((n, n))
    for _ in range(520):                              # air that was caught against the board
        stamp(holes, dice.uniform(0, n), dice.uniform(0, n), 1.2 + 4.2 * dice.uniform() ** 5, lambda p, q: np.maximum(p, np.clip(1.3 - q, 0, 1)))
    big, mid = cloud(n, n, 2.0, 1, 10), cloud(n, n, 1.4, 4, 120)
    runs = smooth(.7, 2.2, cloud(n, n, 1.5, 3, 200, (1, 9)))   # water has come down it for years
    pale = smooth(1.0, 2.4, cloud(n, n, 1.6, 3, 90, (1, 4)))
    a = full("#8d928a", n, n) * (1 + .05 * big + .045 * mid + .05 * level + .026 * grain - .05 * knots)[..., None]
    a = over(a, "#4c524b", under * .28)
    a = over(a, "#b2b7ab", fin * .42)
    a = over(a, "#545c54", runs * .34)
    a = over(a, "#c6cabd", pale * .20)
    a = over(a, "#343832", holes * .75)
    keep("cast_c.jpg", a, 90)
    bumps("cast_n.jpg", grain * .55 + level * .8 + fin * 2.2 - knots * 1.0 - holes * 2.6 + mid * .2, .8)


def slab():
    """3 m of floor: floated smooth once, and walked, dripped and driven on since."""
    n = 1024
    big, mid, fine = cloud(n, n, 2.0, 1, 9), cloud(n, n, 1.5, 3, 80), cloud(n, n, .5, 60)
    swirl = strokes(n, n, 260, (120, 420), (2, 7), .5, None, (.2, .7), 1)
    scuff = strokes(n, n, 210, (20, 190), (.7, 1.8), .06, None, (.3, 1))
    spots = np.zeros((n, n))
    for _ in range(70):
        stamp(spots, dice.uniform(0, n), dice.uniform(0, n), 3 + 34 * dice.uniform() ** 4, lambda p, q: np.maximum(p, np.clip((1.04 - q) * 9, 0, 1) * dice.uniform(.2, .9)))
    spots = spots * smooth(-.5, .5, cloud(n, n, 1.2, 6, 160) + .3)
    crack = Pen(n, n, 2)
    for _ in range(3):
        x, y, a = dice.uniform(0, n), dice.uniform(0, n), dice.uniform(0, TAU)
        pts = [(x, y)]
        for _ in range(int(dice.uniform(30, 70))):
            a += dice.normal() * .30
            x, y = x + math.cos(a) * 9, y + math.sin(a) * 9
            pts.append((x, y))
        crack.line(pts, 1.3, .9)
    crack = crack.done()
    pits = np.zeros((n, n))
    for _ in range(420):
        stamp(pits, dice.uniform(0, n), dice.uniform(0, n), 1 + 3 * dice.uniform() ** 4, lambda p, q: np.maximum(p, np.clip(1.3 - q, 0, 1)))
    stone = smooth(1.1, 1.7, cloud(n, n, .9, 40, 160)) * smooth(-.2, 1.2, mid)      # worn down to the gravel in places
    a = full("#83877f", n, n) * (1 + .06 * big + .06 * mid + .035 * fine)[..., None]
    a = over(a, "#9ea297", swirl * .20 + stone * .30)
    a = over(a, "#565b55", spots * .38)
    a = over(a, "#b4b7aa", scuff * .20)
    a = over(a, "#2b2e2b", crack * .8 + pits * .55)
    keep("slab_c.jpg", a, 90)
    bumps("slab_n.jpg", mid * .5 + fine * .22 + swirl * .5 + stone * .7 - crack * 2.6 - pits * 1.8, .7)


# -- metal and paint ------------------------------------------------------------------------------------------
def armour():
    """3.4 m of the tank. Three greys in splinters, sprayed over a rough coat that boots can hold on to; then years of it."""
    n = 2048
    x, y = grid(n, n)
    pen_d, pen_l = Pen(n, n, 1), Pen(n, n, 1)
    # Splinters: long shapes with straight sides, some dark and some light, none level.
    def splinter(pen, cx, cy, long, wide, a):
        pts = [(-.5, -.10), (-.18, -.52), (.30, -.40), (.52, .04), (.16, .50), (-.30, .34)]
        pts = [(u * long * dice.uniform(.8, 1.15), v * wide * dice.uniform(.7, 1.2)) for u, v in pts]
        pen.shape([(cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)) for u, v in pts], 1)
    for k in range(7):
        splinter(pen_d, (k * .382 % 1) * n, (k * .618 % 1) * n, dice.uniform(1000, 1500), dice.uniform(330, 520), .5 + dice.normal() * .16 + (math.pi / 2.4 if k % 3 == 1 else 0))
    for k in range(5):
        splinter(pen_l, ((k * .382 + .27) % 1) * n, ((k * .618 + .41) % 1) * n, dice.uniform(700, 1050), dice.uniform(170, 270), -.45 + dice.normal() * .2)
    soft = cloud(n, n, .9, 60, 500) * .20
    dark = smooth(.35, .65, blur(pen_d.done(), 3) + soft * .3)
    light = smooth(.35, .65, blur(pen_l.done(), 3) + soft * .3)
    grit = cloud(n, n, .25, 180)
    big, mid = cloud(n, n, 2.0, 1, 10), cloud(n, n, 1.5, 4, 120)
    a = full("#5d665b", n, n)
    a = over(a, "#33393a", dark)
    a = over(a, "#8a8a75", light)
    a = a * (1 + .05 * big + .05 * mid + .035 * grit)[..., None]
    rub = smooth(.9, 2.3, cloud(n, n, 1.5, 3, 90))
    a = over(a, "#8f9385", rub * .20)
    runs = smooth(.9, 2.6, cloud(n, n, 1.5, 4, 300, (1, 10)))
    a = over(a, "#8a5a33", runs * .22)
    a = over(a, "#22231f", smooth(1.1, 2.8, cloud(n, n, 1.5, 4, 260, (1, 8))) * .40)
    scratch = strokes(n, n, 340, (20, 260), (.8, 2.0), .05, None, (.2, .9))
    chip = flakes(n, n, 620, (1.2, 12))
    rim = np.clip(blur(chip, 2.2) * 2.2, 0, 1) * (1 - chip)
    a = over(a, "#a3a693", scratch * .34 + rim * .30)
    a = over(a, "#3a2a20", chip * .88)
    a = over(a, "#7a7d7c", chip * smooth(.2, 1.4, cloud(n, n, 1, 30, 300)) * .55)
    keep("armour_big_c.jpg", a, 88)
    bumps("armour_big_n.jpg", grit * .34 + mid * .25 - chip * 1.6 - scratch * .8, .6)


def paint():
    """Enamel on steel, white, so that it can be any colour. 1.2 m. Chips go down to a dark primer and to rust."""
    n = 1024
    peel, big = cloud(n, n, .9, 50, 260), cloud(n, n, 1.9, 1, 14)
    hair = strokes(n, n, 420, (20, 200), (.6, 1.2), .05, None, (.2, .9))
    deep = strokes(n, n, 16, (6, 34), (1.0, 1.8), .04, None, (.5, 1))
    chip = np.maximum(flakes(n, n, 170, (1.0, 7)), smooth(.3, .6, deep))
    halo = np.clip(blur(chip, 3.5) * 2.4, 0, 1)
    runs = smooth(1.0, 2.8, cloud(n, n, 1.5, 4, 200, (1, 8)))
    a = full("#d8d8d2", n, n) * (1 + .05 * big + .012 * peel)[..., None]
    a = over(a, "#f2f2ee", hair * .35)
    a = over(a, "#8f8576", runs * .40)
    a = over(a, "#a0785a", halo * .50)
    a = over(a, "#4a3529", chip * .92)
    a = over(a, "#8a5233", chip * smooth(.1, 1.2, cloud(n, n, 1, 20, 200)) * .7)
    keep("enamel_c.jpg", a, 90)
    bumps("enamel_n.jpg", peel * .22 + big * .3 - chip * 2.0 - hair * .3, .7)


def steel():
    """Bare metal that is handled and driven on: grey, 45 cm, to be tinted."""
    n = 512
    hair = strokes(n, n, 900, (10, 120), (.5, 1.0), .03, None, (.2, .9))
    dull = cloud(n, n, 1.7, 1, 30)
    rust = smooth(.7, 2.0, cloud(n, n, 1.4, 3, 90))
    dent = strokes(n, n, 60, (3, 16), (1.5, 3.4), .1, None, (.4, 1))
    a = full("#a2a4a2", n, n) * (1 + .09 * dull)[..., None]
    a = over(a, "#e2e4e2", hair * .40)
    a = over(a, "#7a5a44", rust * .20)
    a = over(a, "#4a4742", dent * .5)
    keep("bare_c.jpg", a, 90)
    bumps("bare_n.jpg", dull * .4 - hair * .4 - dent * 2.0 + rust * .7, .6)


def rubber():
    """35 cm of it: grey in the creases, a little cracked."""
    n = 512
    fine = cloud(n, n, .5, 40)
    crack = strokes(n, n, 420, (8, 50), (.6, 1.2), .5, None, (.3, 1))
    dust = smooth(-.3, 2.2, cloud(n, n, 1.6, 2, 60))
    a = full("#6a6a68", n, n) * (1 + .06 * fine)[..., None]
    a = over(a, "#a39c8c", dust * .40)
    a = over(a, "#3a3a39", crack * .6)
    keep("tyre_c.jpg", a, 90)
    bumps("tyre_n.jpg", fine * .4 - crack * 1.5, .7)


# -- soft things ----------------------------------------------------------------------------------------------
def hide():
    """The seats of two cars: vinyl with a grain, creased where people sit, 50 cm."""
    n = 512
    cell = np.abs(cloud(n, n, .9, 24, 90))
    crease = strokes(n, n, 90, (14, 80), (.7, 1.4), .12, (0, .5), (.2, .8))
    worn = smooth(.3, 2.0, cloud(n, n, 1.7, 1, 16))
    a = full("#b9b4aa", n, n) * (.84 + .16 * np.clip(cell * 1.4, 0, 1))[..., None]
    a = over(a, "#e6dfd0", worn * .28)
    a = over(a, "#6c6456", crease * .42)
    keep("hide_c.jpg", a, 90)
    bumps("hide_n.jpg", np.clip(cell * 1.4, 0, 1) * 1.1 - crease * 2.2, .7)


def blanket():
    """Army wool with two stripes, 80 cm. Threads to be seen from near by."""
    n, m = 1024, 200
    x, y = grid(n, n)
    x, y = x + .0009 * np.sin(TAU * 3 * y), y + .0009 * np.sin(TAU * 2 * x)
    i, j = np.floor(x * m).astype(int) % m, np.floor(y * m).astype(int) % m
    up = (i + j) % 4 < 2
    across = np.where(up, x * m % 1 - .5, y * m % 1 - .5)
    high = np.sqrt(np.clip(1 - (across / .62) ** 2, 0, 1))
    row = np.array([hexed("#59625a")] * m)
    for lo, hi, c in ((60, 78, "#c9742c"), (84, 88, "#c9742c"), (160, 164, "#23282a")):
        row[lo:hi] = hexed(c)
    a = np.where(up[..., None], hexed("#566058"), row[j]) * (.60 + .42 * high)[..., None]
    fuzz = strokes(n, n, 4200, (10, 40), (.6, 1.2), .5, None, (.3, 1))
    a = over(a, "#a7ab9f", fuzz * .24) * (1 + .06 * cloud(n, n, 1.8, 1, 12))[..., None]
    keep("wool_c.jpg", a, 90)
    bumps("wool_n.jpg", high * 2.2 + fuzz * 1.2, .5)


def carton():
    """Corrugated board, 60 cm: the ridges show through, and a corner has been wet."""
    n = 512
    x, y = grid(n, n)
    rib = np.sin(TAU * x * 86)
    fibre = strokes(n, n, 1500, (6, 26), (.5, 1), .4, None, (.2, 1))
    a = full("#b08a5c", n, n) * (1 + .035 * rib + .05 * cloud(n, n, 1.7, 1, 40))[..., None]
    a = over(a, "#d3b083", fibre * .25)
    a = over(a, "#6d5033", smooth(.9, 1.3, cloud(n, n, 1.9, 1, 9)) * .35)
    a = over(a, "#7d5f3e", strokes(n, n, 12, (60, 260), (1, 2), .02) * .6)
    keep("carton_c.jpg", a, 88)
    bumps("carton_n.jpg", rib * .5 + fibre * .4, .7)


# -- marks: pictures with a hole where there is nothing -----------------------------------------------------------------
def lines():
    """Road paint that has been driven off: 1 m by 1 m, white, to be tinted."""
    n = 512
    gone = smooth(-.5, .5, cloud(n, n, 1.2, 3, 120) + .35 * cloud(n, n, .4, 60) + .95)
    gone = gone * (1 - .85 * strokes(n, n, 70, (40, 240), (1, 4), .015, (0, .4), (.4, 1)))
    shade = .82 + .06 * cloud(n, n, 1.6, 2, 60)
    keep("lines_cut.png", np.dstack([shade, shade, shade, np.clip(gone, 0, 1)]))


def puddles():
    """Water lying on a floor, four in a square: the wet that has crept into the concrete round it, and the water itself, which is a mirror with a clean shore."""
    n = 1024
    x, y = grid(n, n)
    u, v = (x * 2) % 1 - .5, (y * 2) % 1 - .5
    rim = np.maximum(np.abs(u), np.abs(v))
    far = np.hypot(u, v * 1.12) + cloud(n, n, 2.2, 2, 14) * .060 + cloud(n, n, 1.7, 8, 40) * .009
    creep = far + cloud(n, n, 1.4, 14, 120) * .012
    halo = np.clip(smooth(.43, .33, creep) * .58, 0, 1) * smooth(.497, .46, rim)
    keep("wet_c.png", np.dstack([np.full((n, n), .030), np.full((n, n), .033), np.full((n, n), .036), halo]))
    water = np.clip(.5 + np.minimum(.315 - far, .47 - rim) * 26, 0, 1)
    keep("mirror_cut.png", np.dstack([np.full((n, n), .60), np.full((n, n), .63), np.full((n, n), .66), water]))


def holo():
    """What a picture made of light is made of: fine lines, one brighter now and then."""
    n = 256
    x, y = grid(n, n)
    line = (np.sin(y * TAU * 16) > .25) * .34 + ((y * 4) % 1 < .07) * .45
    keep("holo.png", np.dstack([np.full((n, n), .10), np.full((n, n), .55), np.full((n, n), .75), np.clip(line, 0, .8)]))


def oil():
    """What a machine leaves under it, and where its tracks went: a square of drips, a square of smear."""
    n = 512
    x, y = grid(n, n)
    drip = np.zeros((n, n))
    for _ in range(90):
        r = 3 + 46 * dice.uniform() ** 5
        px, py = 256 + dice.normal() * 80, 256 + dice.normal() * 80
        if r + 3 < px < n - r - 3 and r + 3 < py < n - r - 3:
            stamp(drip, px, py, r, lambda p, q: np.maximum(p, np.clip((1.04 - q) * 6, 0, 1) * dice.uniform(.45, 1)))
    big = smooth(.34, .18, np.hypot(x - .5, y - .5) + cloud(n, n, 1.6, 2, 40) * .045)
    keep("oil_c.png", np.dstack([np.full((n, n), .035), np.full((n, n), .030), np.full((n, n), .026), np.clip(np.maximum(drip * .7, big * .78), 0, .85)]))


def cracks():
    """A pane that has been hit once: rays from a place a little off its middle, and rings that join them."""
    n = 1024
    pen, haze = Pen(n, n, 2), np.zeros((n, n))
    cx, cy = 440, 560
    rays = []
    for k in range(23):
        a = TAU * (k + dice.uniform(-.3, .3)) / 23
        x, y, pts = cx, cy, [(cx, cy)]
        for _ in range(60):
            a += dice.normal() * .045
            x, y = x + math.cos(a) * 16, y + math.sin(a) * 16
            if not (4 < x < n - 4 and 4 < y < n - 4):
                break
            pts.append((x, y))
        rays.append(pts)
        for i in range(len(pts) - 1):
            pen.d.line([(pts[i][0] * 2, pts[i][1] * 2), (pts[i + 1][0] * 2, pts[i + 1][1] * 2)], fill=230, width=max(2, round(7 - i * .16)))
    for ring in (1, 2, 4, 6, 9, 13, 19):
        for a, b in zip(rays, rays[1:] + rays[:1]):
            i, j = ring + dice.integers(0, 2), ring + dice.integers(0, 2)
            if i < len(a) and j < len(b) and dice.uniform() < .82:
                pen.d.line([(a[i][0] * 2, a[i][1] * 2), (b[j][0] * 2, b[j][1] * 2)], fill=190, width=3)
    stamp(haze, cx, cy, 120, lambda p, q: np.maximum(p, np.clip(1 - q, 0, 1) ** 1.6 * .8))
    line = pen.done()
    a = np.clip(line * .85 + haze, 0, .95)
    keep("cracks_c.png", np.dstack([np.full((n, n), .78), np.full((n, n), .90), np.full((n, n), .86), a]))


# -- what is printed --------------------------------------------------------------------------------------------------
def hare(d, x, y, k, fill, flip=1):
    d.polygon([(x + flip * k * a, y + k * b) for a, b in ((-.92, .20), (-.78, -.06), (-.46, -.28), (-.16, -.40), (.02, -.78), (.40, -1.16), (.98, -1.30), (.76, -.92), (.42, -.62), (.30, -.46), (.72, -.66), (1.22, -.62),
              (.92, -.34), (.52, -.16), (.44, .06), (.50, .34), (.34, .62), (.06, .74), (.10, .48), (-.12, .44), (-.44, .50), (-.74, .44))], fill=fill)


def bolt_(d, x, y, k, fill):
    d.polygon([(x + k * a, y + k * b) for a, b in ((.15, -1), (-.55, .12), (-.06, .12), (-.22, 1), (.55, -.22), (.06, -.22))], fill=fill)


def star(d, x, y, r, fill, n=5, k=.42, turn=0.0):
    d.polygon([(x + (r if i % 2 == 0 else r * k) * math.sin(math.pi * i / n + turn), y - (r if i % 2 == 0 else r * k) * math.cos(math.pi * i / n + turn)) for i in range(2 * n)], fill=fill)


def prints():
    """Eight stickers along the bottom (each a cell of 256), and above them three posters of 340 by 512."""
    up, n = 2, 1024
    im = Image.new("RGBA", (n * up, n * up), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    O, C, K, P, G = "#e07a26", "#62d6bd", "#1b1f20", "#e4ddca", "#5b655c"
    c = lambda k: ((k % 4) * 512 + 256, 1024 + (k // 4) * 512 + 256)
    ring = lambda x, y, r, **kw: d.ellipse([x - r, y - r, x + r, y + r], **kw)
    x, y = c(0); ring(x, y, 236, fill=P); ring(x, y, 214, fill=O); hare(d, x, y + 40, 128, K)
    x, y = c(1); d.regular_polygon((x, y, 236), 6, fill=P); d.regular_polygon((x, y, 212), 6, fill=K); bolt_(d, x, y, 150, C)
    x, y = c(2); star(d, x, y, 244, P, 12, .80); star(d, x, y, 216, O, 12, .78); ring(x, y, 112, fill=P); ring(x, y, 88, fill=K)      # a sun
    x, y = c(3); d.rounded_rectangle([x - 236, y - 150, x + 236, y + 150], 40, fill=P); d.rounded_rectangle([x - 216, y - 130, x + 216, y + 130], 28, fill=G)
    for k in range(5):
        d.polygon([(x - 196 + k * 86, y + 100), (x - 150 + k * 86, y + 100), (x - 104 + k * 86, y - 100), (x - 150 + k * 86, y - 100)], fill=O if k % 2 else P)
    x, y = c(4); ring(x, y, 230, fill=K); ring(x, y, 206, fill=C); ring(x, y, 150, fill=K); ring(x, y, 104, fill=O); ring(x, y, 40, fill=K)
    x, y = c(5); d.polygon([(x, y - 240), (x + 236, y + 190), (x - 236, y + 190)], fill=P); d.polygon([(x, y - 192), (x + 194, y + 166), (x - 194, y + 166)], fill=O); d.polygon([(x, y - 70), (x + 82, y + 100), (x - 82, y + 100)], fill=K)
    x, y = c(6)                                             # a bowl with steam
    d.rounded_rectangle([x - 226, y - 226, x + 226, y + 226], 60, fill=P); d.rounded_rectangle([x - 204, y - 204, x + 204, y + 204], 44, fill=K)
    d.pieslice([x - 150, y - 110, x + 150, y + 170], 0, 180, fill=O); d.rectangle([x - 60, y + 160, x + 60, y + 182], fill=O)
    for k in (-1, 0, 1):
        d.line([(x + k * 64 + 16 * math.sin(t / 3), y - 20 - t * 9) for t in range(15)], fill=C, width=20, joint="curve")
    x, y = c(7); ring(x, y, 226, fill=O); ring(x, y, 200, fill=P)
    for k in range(3):
        a = TAU * k / 3
        ring(x + math.sin(a) * 104, y - math.cos(a) * 104, 62, fill=K)
    ring(x, y, 30, fill=K)
    # Posters. A sun over a ridge; a rabbit in a helmet; a plan of something with six wheels.
    box = lambda k: (k * 682 + 4, 4, k * 682 + 676, 1016)
    x0, y0, x1, y1 = box(0); d.rectangle([x0, y0, x1, y1], fill="#1d2a2a"); m = (x0 + x1) / 2
    for k, col in enumerate(("#27403c", "#3f3a2c", "#7a4a22", "#c06a24")):
        r = 330 - k * 62
        ring(m, 470, r, fill=col)
    ring(m, 470, 140, fill="#f0a042")
    d.polygon([(x0, 640), (x0 + 140, 520), (x0 + 250, 610), (x0 + 380, 470), (x0 + 520, 600), (x1, 500), (x1, y1), (x0, y1)], fill="#141b1b")
    for k in range(6):
        d.line([(x0, 720 + k * 48), (x1, 690 + k * 56)], fill="#2f4a45", width=6)
    x0, y0, x1, y1 = box(1); d.rectangle([x0, y0, x1, y1], fill="#c96f26"); m = (x0 + x1) / 2
    d.ellipse([m - 270, 260, m + 270, 800], fill="#e59a4a")
    for s in (-1, 1):
        d.polygon([(m + s * 60, 420), (m + s * 40, 130), (m + s * 110, 70), (m + s * 170, 170), (m + s * 160, 430)], fill="#1a1e1f")
        d.polygon([(m + s * 86, 400), (m + s * 76, 180), (m + s * 110, 130), (m + s * 138, 200), (m + s * 132, 400)], fill="#c96f26")
    d.ellipse([m - 210, 380, m + 210, 800], fill="#1a1e1f")
    d.chord([m - 236, 350, m + 236, 780], 180, 360, fill="#4c574e"); d.rectangle([m - 252, 552, m + 252, 586], fill="#4c574e")
    for s in (-1, 1):
        ring(m + s * 86, 640, 34, fill="#62d6bd"); ring(m + s * 86, 640, 14, fill="#1a1e1f")
    d.polygon([(m - 22, 706), (m + 22, 706), (m, 734)], fill="#e4ddca")
    d.rectangle([x0, 860, x1, y1], fill="#1a1e1f")
    for k in range(9):
        d.polygon([(x0 + k * 84 - 20, y1), (x0 + k * 84 + 26, y1), (x0 + k * 84 + 86, 880), (x0 + k * 84 + 40, 880)], fill="#c96f26")
    x0, y0, x1, y1 = box(2); d.rectangle([x0, y0, x1, y1], fill="#2a423e"); m = (x0 + x1) / 2
    L = dict(fill="#9fd9c8", width=6)
    for k in range(7):
        d.line([(x0 + 40, 130 + 126 * k), (x1 - 40, 130 + 126 * k)], fill="#355650", width=3)
    for k in range(5):
        d.line([(x0 + 80 + 126 * k, 40), (x0 + 80 + 126 * k, y1 - 40)], fill="#355650", width=3)
    d.line([(x0 + 60, 420), (x0 + 150, 330), (x0 + 540, 330), (x0 + 620, 430), (x0 + 570, 500), (x0 + 110, 500), (x0 + 60, 420)], joint="curve", **L)
    d.line([(x0 + 210, 326), (x0 + 250, 230), (x0 + 430, 230), (x0 + 470, 326)], joint="curve", **L)
    d.line([(x0 + 250, 270), (x0 + 40, 262)], fill="#9fd9c8", width=12)
    for k in range(6):
        d.ellipse([x0 + 104 + k * 80, 470, x0 + 172 + k * 80, 538], outline="#9fd9c8", width=6)
    d.rectangle([x0 + 190, 660, x0 + 500, 900], outline="#9fd9c8", width=6); d.ellipse([x0 + 260, 690, x0 + 440, 870], outline="#9fd9c8", width=6)
    d.line([(x0 + 345, 640), (x0 + 345, 940)], fill="#e07a26", width=5); d.line([(x0 + 150, 780), (x0 + 540, 780)], fill="#e07a26", width=5)
    im = im.resize((n, n), Image.LANCZOS)
    a = np.asarray(im, float)[::-1] / 255
    wear = np.clip(strokes(n, n, 130, (10, 120), (.6, 1.6), .1, None, (.3, 1)) * .30 + smooth(.8, 2.4, cloud(n, n, 1.4, 3, 90)) * .14, 0, 1)
    rgb = over(a[..., :3] * (1 + .03 * cloud(n, n, 1.2, 4, 200))[..., None], "#a9a99c", wear)
    keep("prints_cut.png", np.dstack([rgb, a[..., 3]]))


# -- what shines ------------------------------------------------------------------------------------------------------
def screens():
    """Eight pictures, four across and two up, in one colour of light: grey here, and the material says which. Shapes, and rows of dashes
    that look like somebody's work until you try to read them."""
    up, n = 2, 1024
    cell = n * up // 4
    tall = n * up // 2
    im = Image.new("L", (n * up, n * up), 14)
    d = ImageDraw.Draw(im)
    rnd = np.random.default_rng(39)

    def at(k):
        return (k % 4) * cell, (k // 4) * tall

    def grid_(x, y, w, h, m, s):
        for i in range(1, m):
            d.line([(x + w * i / m, y), (x + w * i / m, y + h)], fill=s, width=2)
        for i in range(1, int(m * h / w)):
            d.line([(x, y + w * i / m), (x + w, y + w * i / m)], fill=s, width=2)

    def code(x, y, w, h, row=26, lead=0):
        depth_, yy = 0, y
        while yy < y + h - row:
            depth_ = int(np.clip(depth_ + rnd.integers(-1, 2), 0, 4))
            if rnd.uniform() < .13:
                yy += row
                continue
            xx, end = x + lead + depth_ * 26, x + w * rnd.uniform(.35, .98)
            while xx < end:
                long = rnd.integers(10, 74)
                d.rounded_rectangle([xx, yy, min(xx + long, x + w), yy + row * .42], 4, fill=int(rnd.choice([96, 150, 210], p=[.45, .4, .15])))
                xx += long + 14
            yy += row
    P = 26
    x, y = at(0); code(x + P, y + P, cell - 2 * P, tall - 2 * P)
    x, y = at(1); code(x + P, y + P, cell - 2 * P, tall * .55, 22, 34)
    for i in range(24):
        d.rectangle([x + P, y + P + i * 22, x + P + 18, y + P + i * 22 + 7], fill=70)
    d.rectangle([x + P, y + tall * .62, x + cell - P, y + tall - P], outline=120, width=3)
    d.line([(x + P + i * (cell - 2 * P) / 90, y + tall * .79 + math.sin(i * .35) * 60 * math.exp(-((i - 45) / 26) ** 2) + rnd.normal() * 5) for i in range(91)], fill=235, width=5, joint="curve")
    x, y = at(2); cx, cy, rr = x + cell / 2, y + tall * .34, cell * .43                                 # a scope that looks round
    for k in range(1, 5):
        d.ellipse([cx - rr * k / 4, cy - rr * k / 4, cx + rr * k / 4, cy + rr * k / 4], outline=95 if k < 4 else 180, width=3)
    d.pieslice([cx - rr, cy - rr, cx + rr, cy + rr], 288, 330, fill=74); d.line([(cx, cy), (cx + rr * math.cos(math.radians(330)), cy + rr * math.sin(math.radians(330)))], fill=240, width=5)
    d.line([(cx - rr, cy), (cx + rr, cy)], fill=70, width=2); d.line([(cx, cy - rr), (cx, cy + rr)], fill=70, width=2)
    for a, q, s in ((300, .62, 9), (318, .82, 7), (120, .4, 6), (205, .7, 8), (40, .55, 5)):
        px, py = cx + rr * q * math.cos(math.radians(a)), cy + rr * q * math.sin(math.radians(a))
        d.ellipse([px - s, py - s, px + s, py + s], fill=250 if a in (300, 318) else 130)
    for i in range(14):
        h_ = rnd.uniform(20, 250)
        d.rectangle([x + P + i * 33, y + tall - P - h_, x + P + i * 33 + 20, y + tall - P], fill=int(80 + h_ * .55))
    x, y = at(3); grid_(x + P, y + P, cell - 2 * P, tall - 2 * P, 6, 34)                                # the tank, from its left and from above
    q = lambda a, b: (x + P + 8 + a * (cell - 2 * P - 16), y + P + b * (cell - 2 * P))
    for pts in (((.10, .52), (.16, .42), (.86, .42), (.94, .52), (.86, .62), (.16, .62), (.10, .52)), ((.36, .42), (.42, .28), (.80, .28), (.86, .42)), ((.42, .35), (0, .345), (0, .325), (.43, .32))):
        d.line([q(*p) for p in pts], fill=225, width=5, joint="curve")
    for k in range(7):
        c0, r0 = q(.20 + .105 * k, .625), 21
        d.ellipse([c0[0] - r0, c0[1] - r0, c0[0] + r0, c0[1] + r0], outline=190, width=4)
    for pts in (((.10, 1.02), (.94, 1.02), (.94, 1.46), (.10, 1.46), (.10, 1.02)), ((.10, 1.10), (.94, 1.10)), ((.10, 1.38), (.94, 1.38)), ((.36, 1.18), (.46, 1.12), (.88, 1.14), (.88, 1.34), (.46, 1.36), (.36, 1.30), (.36, 1.18)), ((.36, 1.23), (0, 1.23), (0, 1.25), (.36, 1.25))):
        d.line([q(*p) for p in pts], fill=200, width=4, joint="curve")
    d.ellipse([q(.60, 1.17)[0], q(.60, 1.17)[1], q(.72, 1.28)[0], q(.72, 1.28)[1]], outline=235, width=4)
    x, y = at(4)                                                                                            # the city, block by block
    for i in range(9):
        for j in range(18):
            if rnd.uniform() < .84:
                s = int(rnd.choice([34, 52, 80, 130, 215], p=[.36, .3, .2, .1, .04]))
                d.rectangle([x + P + i * 51, y + P + j * 54, x + P + i * 51 + rnd.integers(26, 42), y + P + j * 54 + rnd.integers(28, 45)], fill=s)
    d.line([(x + P, y + tall * .7), (x + cell * .4, y + tall * .52), (x + cell * .55, y + tall * .52), (x + cell - P, y + tall * .2)], fill=245, width=8, joint="curve")
    x, y = at(5)                                                                                            # three traces
    grid_(x + P, y + P, cell - 2 * P, tall - 2 * P, 8, 32)
    for k in range(3):
        b = y + tall * (.2 + .29 * k)
        d.line([(x + P + i * (cell - 2 * P) / 160, b + (70 * math.sin(i * .13 * (k + 1)) if k != 1 else -110 * math.exp(-((i % 40 - 20) / 2.6) ** 2) + 30 * math.exp(-((i % 40 - 27) / 3) ** 2)) + rnd.normal() * 3) for i in range(161)], fill=(235, 250, 170)[k], width=5, joint="curve")
    x, y = at(6)                                                                                            # land, in heights
    f = cloud(tall, cell, 2.4, 1, 8)
    level = np.abs((f * 3.2) % 1 - .5) * 2
    gy, gx = np.gradient(f * 3.2)
    ln = np.clip(1.3 - (1 - level) / (np.hypot(gx, gy) * 2.6 + 1e-3), 0, 1)
    im.paste(Image.fromarray((14 + 150 * ln).astype(np.uint8)), (int(x), int(y)))
    d.ellipse([x + 300, y + 420, x + 330, y + 450], outline=250, width=6); d.line([(x + 80, y + 900), (x + 190, y + 700), (x + 250, y + 560), (x + 315, y + 435)], fill=240, width=6, joint="curve")
    x, y = at(7); code(x + P, y + P, cell - 2 * P, tall * .3, 24)                                              # a cube that somebody is turning, and what it says about it
    ca, sa = math.cos(.6), math.sin(.6)
    pt = lambda a, b, c_: (x + cell / 2 + 130 * (a * ca - c_ * sa), y + tall * .64 + 130 * (b * .92 + (a * sa + c_ * ca) * .38))
    for a in (-1, 1):
        for b in (-1, 1):
            for l in ((pt(a, b, -1), pt(a, b, 1)), (pt(a, -1, b), pt(a, 1, b)), (pt(-1, a, b), pt(1, a, b))):
                d.line(l, fill=220, width=6)
    a = np.asarray(im.resize((n, n), Image.LANCZOS), float)[::-1] / 255
    a = np.clip(a + blur(a, 5) * .35, 0, 1)
    keep("screens_x.jpg", a, 92)


def street():
    """The other side of the street, 16 m by 8 m, at night and in rain: windows, awnings, pipes, and no word anywhere."""
    w, h, up = 1024, 512, 2
    im = Image.new("RGB", (w * up, h * up), "#0a0c0d")
    d = ImageDraw.Draw(im)
    rnd = np.random.default_rng(7)
    m = 128                                                                                                   # pixels to a metre
    Y = lambda v: h * up - v * m
    x = 0.0
    k = 0
    while x < 16:
        wide = rnd.uniform(1.7, 3.4)
        base = [("#15191a", "#1c2222"), ("#1b1814", "#26211a"), ("#121617", "#191f20")][k % 3]
        d.rectangle([x * m, 0, (x + wide) * m, h * up], fill=base[0])
        for v in np.arange(3.1, 8, 1.25):                                                                      # floors of flats
            d.rectangle([x * m, Y(v), (x + wide) * m, Y(v - .10)], fill=base[1])
            u = x + .22
            while u + .55 < x + wide:
                lit = rnd.uniform()
                c = "#c8752a" if lit < .16 else "#8a5120" if lit < .30 else "#3d7a6c" if lit < .37 else "#0b0e0f"
                d.rectangle([u * m, Y(v + .92), (u + .5) * m, Y(v + .22)], fill="#05070a"); d.rectangle([(u + .03) * m, Y(v + .89), (u + .47) * m, Y(v + .25)], fill=c)
                if lit < .37:
                    d.rectangle([(u + .03) * m, Y(v + .25 + rnd.uniform(.1, .4)), (u + .47) * m, Y(v + .25)], fill="#5a3718" if lit < .3 else "#214940")
                d.rectangle([(u + .235) * m, Y(v + .9), (u + .265) * m, Y(v + .24)], fill="#05070a")
                if rnd.uniform() < .4:                                                                        # a box that cools somebody's room
                    d.rectangle([(u + .02) * m, Y(v + .18), (u + .42) * m, Y(v - .06)], fill="#2b3130"); d.ellipse([(u + .10) * m, Y(v + .16), (u + .32) * m, Y(v - .04)], fill="#121514")
                u += rnd.uniform(.66, .84)
        # The shop below: a light front behind bars, or a shutter.
        x0, x1 = x + .18, x + wide - .18
        if k % 3 != 2:
            warm = k % 2 == 0
            for i in range(24):
                f = i / 24
                c = lerp(hexed("#e8923a" if warm else "#6fd8be"), hexed("#6b3512" if warm else "#1c4a40"), f)
                d.rectangle([x0 * m, Y(2.15) + (Y(.55) - Y(2.15)) * f, x1 * m, Y(2.15) + (Y(.55) - Y(2.15)) * (f + 1 / 24) + 1], fill=tuple(int(v * 255) for v in c))
            for i in range(int((x1 - x0) / .22)):                                                             # things on shelves, against the light
                u, t = x0 + .06 + i * .22, rnd.uniform(.12, .30)
                d.rectangle([u * m, Y(1.0 + t), (u + rnd.uniform(.08, .17)) * m, Y(1.0)], fill="#2a1408" if warm else "#0c2620")
                d.rectangle([u * m, Y(1.55 + t * .8), (u + rnd.uniform(.08, .17)) * m, Y(1.55)], fill="#3a1c0a" if warm else "#12352c")
            d.rectangle([x0 * m, Y(1.0), x1 * m, Y(.96)], fill="#0c0a08"); d.rectangle([x0 * m, Y(1.55), x1 * m, Y(1.51)], fill="#0c0a08")
            n_ = max(3, int((x1 - x0) / .3))
            for i in range(n_):                                                                               # an awning in stripes
                a, b = x0 + (x1 - x0) * i / n_, x0 + (x1 - x0) * (i + 1) / n_
                d.polygon([(a * m, Y(2.55)), (b * m, Y(2.55)), ((b + .02) * m, Y(2.1)), ((a - .02) * m, Y(2.1))], fill=("#7a4a20", "#2a221a")[i % 2] if warm else ("#2c5a4e", "#141c1a")[i % 2])
        else:
            d.rectangle([x0 * m, Y(2.35), x1 * m, Y(.05)], fill="#2a2e2d")
            for i in range(18):
                d.line([(x0 * m, Y(.1 + i * .125)), (x1 * m, Y(.1 + i * .125))], fill="#171a1a", width=5)
        d.rectangle([(x + wide - .09) * m, 0, (x + wide - .03) * m, h * up], fill="#0d1011")
        x += wide
        k += 1
    for _ in range(9):                                                                                         # wires
        a, b, s = rnd.uniform(3, 7.4), rnd.uniform(3, 7.4), rnd.uniform(.2, .7)
        d.line([(16 * m * t, Y(a + (b - a) * t - s * 4 * t * (1 - t))) for t in np.linspace(0, 1, 30)], fill="#040506", width=4, joint="curve")
    a = np.asarray(im.resize((w, h), Image.LANCZOS), float)[::-1] / 255
    glow = np.dstack([np.asarray(Image.fromarray((a[..., c] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), float) / 255 for c in range(3)])
    y = np.linspace(0, 1, h)[:, None, None]
    a = a * .85 + glow * .75 + hexed("#241708") * (1 - y) * .6 + hexed("#0c1212") * .4
    keep("street_x.jpg", a, 90)


def knit():
    """5 cm of stocking stitch, eight stitches by ten rows: each a V of two strands that lean on the next."""
    n, m, rows = 512, 8, 10
    x, y = grid(n, n)
    x = x + .0022 * np.sin(TAU * (2 * y + .1)) + .0014 * np.sin(TAU * (5 * y + .4))      # no two rows are pulled alike
    y = y + .0030 * np.sin(TAU * (1 * x + .3)) + .0016 * np.sin(TAU * (3 * x))
    a = np.abs(x * m % 1 - .5) * 2                    # 0 in the middle of the V, 1 where two of them meet
    t = (y * rows - 1.05 * a) % 1
    strand = np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) * np.clip(np.sin(math.pi * (a * .92 + .04)), 0, 1) ** .42
    ply = .5 + .5 * np.sin(TAU * (y * rows * 2.0 + 1.6 * a))
    fuzz = strokes(n, n, 2600, (6, 26), (.6, 1.3), .7, None, (.3, 1))
    tone = np.clip(.26 + .66 * strand ** .8 + .05 * ply * strand, 0, 1) * (1 + .05 * cloud(n, n, 1.6, 1, 8))
    keep("knit_c.jpg", over(full("#efe9de", n, n) * tone[..., None], "#fbf6ec", fuzz * .20), 90)
    bumps("knit_n.jpg", blur(strand, .8) * 9 + ply * strand * .8 + fuzz * 1.0, .5)


WHAT = dict(boards=boards, slab=slab, armour=armour, paint=paint, steel=steel, rubber=rubber, hide=hide, blanket=blanket, carton=carton, lines=lines, puddles=puddles, oil=oil, cracks=cracks,
            prints=prints, screens=screens, street=street, holo=holo, knit=knit)
if __name__ == "__main__":
    for k, (name, make) in enumerate(WHAT.items()):
        if len(sys.argv) < 2 or name in sys.argv[1:]:
            dice = np.random.default_rng(100 + k)       # so that one of them can be drawn again by itself
            make()
