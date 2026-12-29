"""Rooms/TopArena/Textures: moulded plastic that tops have been let loose in for years, and what a sofa comes to. Run with any
Python that has numpy and Pillow:

    python Art/rooms/TopArena/make_textures.py [name ...]

Everything is drawn here. "swept" is a quarter of the way round the bowl, from the flat middle out to the frame: u goes round and
v goes out, so that what goes round in the bowl is nearly a straight line in the picture. The first row is the bottom one."""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/TopArena/Textures"
dice = np.random.default_rng(1)
TAU = math.tau
BLUE, WHITENED = "#1f4fb0", "#b9c6e4"
FRAME, FRAME_WORN = "#d8792c", "#f3cfa2"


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


class Pen:
    """Lines on a picture that repeats along x, and along y too unless told not to."""
    def __init__(self, h, w, up=2, wrap_y=True):
        self.h, self.w, self.up, self.wy = h, w, up, wrap_y
        self.im = Image.new("L", (w * up, h * up), 0)
        self.d = ImageDraw.Draw(self.im)

    def line(self, pts, wide, shade):
        xs, ys, k = [p[0] for p in pts], [p[1] for p in pts], self.up
        for ox in (-self.w, 0, self.w):
            for oy in (-self.h, 0, self.h) if self.wy else (0,):
                if max(xs) + ox < -9 or min(xs) + ox > self.w + 9 or max(ys) + oy < -9 or min(ys) + oy > self.h + 9:
                    continue
                self.d.line([((x + ox) * k, (y + oy) * k) for x, y in pts], fill=int(255 * min(1, shade)), width=max(1, round(wide * k)), joint="curve")

    def done(self):
        return np.asarray(self.im.resize((self.w, self.h), Image.LANCZOS), np.float64) / 255


def strokes(h, w, count, long, wide, bend=.25, way=None, light=(.5, 1), up=2):
    pen = Pen(h, w, up)
    for _ in range(count):
        x, y = dice.uniform(0, w), dice.uniform(0, h)
        a = dice.uniform(0, TAU) if way is None else way[0] + dice.normal() * way[1]
        far = dice.uniform(*long)
        n = int(min(26, max(6, far / 11)))
        step, turn = far / n, dice.normal() * bend * 8 / n
        pts = [(x, y)]
        for _ in range(n):
            a += turn + dice.normal() * bend * 3 / n
            x, y = x + math.cos(a) * step, y + math.sin(a) * step
            pts.append((x, y))
        pen.line(pts, dice.uniform(*wide), dice.uniform(*light))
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


def paint(low, high, t):
    return lerp(hexed(low), hexed(high), np.clip(t, 0, 1)[..., None])


# -- plastic ----------------------------------------------------------------------------------------------
def trochoid(pen, x, y, along, loop, turns, wide, shade, squash=1.0, rise=0.0):
    """What a top that has begun to nod writes on the floor: loops along a line."""
    n = max(8, int(turns * 18))
    pts = [(x + along * t + loop * math.sin(TAU * turns * t), y + rise * t + loop * squash * math.cos(TAU * turns * t)) for t in (i / n for i in range(n + 1))]
    pen.line(pts, wide, shade)


def swept():
    """A quarter of the bowl, 1.55 m to 4.5 m from the middle."""
    h, w = 1024, 2048
    x, y = grid(h, w)
    out = 1.55 + 2.95 * y
    grain = cloud(h, w, .35, 60)
    flow = cloud(h, w, 2.0, 1, 10, (3, 1))
    # Where they mostly run: low on the slope, and along the foot of the ridge.
    busy = lambda r: .25 + .9 * math.exp(-((r - 2.35) / .55) ** 2) + 1.2 * math.exp(-((r - 3.42) / .16) ** 2) + .25 * math.exp(-((r - 3.8) / .2) ** 2)

    def some(count, long, wide, shade, lean, up=2, bow=.0):
        pen = Pen(h, w, up, False)
        done = 0
        while done < count:
            r = dice.uniform(1.5, 4.3)
            if dice.uniform(0, 2.1) > busy(r):
                continue
            done += 1
            v, u, far, tilt, bend = (r - 1.55) / 2.95 * h, dice.uniform(0, w), dice.uniform(*long), dice.normal() * lean, dice.normal() * bow
            n = max(4, int(far / 40))
            pen.line([(u + far * t, v + far * tilt * t + bend * far * t * (1 - t)) for t in (i / n for i in range(n + 1))], dice.uniform(*wide), dice.uniform(*shade))
        return pen.done()
    hair = some(2600, (60, 620), (.5, .9), (.15, .7), .035, 2, .05)
    fine = some(620, (120, 1100), (.7, 1.4), (.3, 1), .05, 2, .10)
    deep = some(52, (80, 760), (1.3, 2.3), (.4, .9), .05, 2, .14)
    nod = Pen(h, w, 2, False)
    for _ in range(26):
        r = dice.uniform(1.7, 3.5)
        trochoid(nod, dice.uniform(0, w), (r - 1.55) / 2.95 * h, dice.uniform(240, 900), dice.uniform(9, 34), dice.uniform(5, 19), dice.uniform(.8, 1.6), dice.uniform(.35, .95), .8, dice.uniform(-90, 40))
    nod = nod.done()
    # Knocks on the ridge, each with the white bloom of plastic that has been bent.
    nick, bloom = Pen(h, w, 2, False), np.zeros((h, w))
    for _ in range(120):
        r = dice.normal(3.60, .05) if dice.uniform() < .8 else dice.uniform(1.8, 4.2)
        u, v, a, far, bow = dice.uniform(0, w), (r - 1.55) / 2.95 * h, dice.normal() * .5, dice.uniform(3, 11), dice.normal() * .35
        nick.line([(u + math.cos(a + bow * t) * far * t, v + math.sin(a + bow * t) * far * t) for t in (0, .35, .7, 1)], dice.uniform(1.0, 2.4), dice.uniform(.2, .6))
        k = dice.uniform(6, 20)
        if k < v < h - k - 1:
            stamp(bloom, u, v, k, lambda p, q: np.maximum(p, .26 * np.clip(1 - q, 0, 1) ** 1.6))
    nick = nick.done()
    dust = smooth(3.72, 4.45, out + .10 * cloud(h, w, 1.7, 1, 30, (2, 1))) * (.55 + .25 * cloud(h, w, 1.2, 4, 200))
    haze = np.asarray(Image.fromarray((np.clip(hair + fine, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(9)), float) / 255
    a = np.ones((h, w, 1)) * hexed(BLUE) * (1 + .05 * flow + .018 * grain)[..., None]
    a = lerp(a, hexed("#3a69c4"), np.clip(haze * 1.5, 0, .55)[..., None])
    a = lerp(a, hexed(WHITENED), np.clip(hair * .26 + fine * .34 + nod * .44, 0, .62)[..., None])
    a = lerp(a, hexed("#dbe2f1"), np.clip(deep * .56 + nick * .62 + bloom, 0, .8)[..., None])
    a = lerp(a, hexed("#93958f"), np.clip(dust * .42, 0, .5)[..., None])
    keep("swept_big.jpg", a, 90)
    bumps("swept_big_n.jpg", grain * .10 + flow * .8 - fine * .5 - deep * 1.8 - nod * .7 - nick * 2.4 + bloom * 1.5, .55)


def middle():
    """The flat of it: 3.2 m across, and most of what happens happens here. Some of a sticker is still in it."""
    n = 1024
    x, y = grid(n, n)
    dx, dy = (x - .5) * 3.2, (y - .5) * 3.2
    r = np.hypot(dx, dy)
    grain = cloud(n, n, .35, 60)
    hair, fine, nod = Pen(n, n, 2, False), Pen(n, n, 2, False), Pen(n, n, 2, False)

    def arc(pen, wide, shade, far):
        q, a, lean = 512 * math.sqrt(dice.uniform(.02, 1)), dice.uniform(0, TAU), dice.normal() * .22
        cx, cy = 512 + dice.normal() * 40, 512 + dice.normal() * 40
        n_ = max(5, int(far * 14))
        pen.line([(cx + math.cos(a + far * t) * q * (1 + lean * t), cy + math.sin(a + far * t) * q * (1 + lean * t)) for t in (i / n_ for i in range(n_ + 1))], wide, shade)
    for _ in range(2300):
        arc(hair, dice.uniform(.5, .9), dice.uniform(.15, .7), dice.uniform(.1, 1.3))
    for _ in range(420):
        arc(fine, dice.uniform(.8, 1.7), dice.uniform(.35, 1), dice.uniform(.15, 1.8))
    for _ in range(34):
        a, q = dice.uniform(0, TAU), dice.uniform(0, 380)
        x0, y0, way, far, loop, turns = 512 + math.cos(a) * q, 512 + math.sin(a) * q, dice.uniform(0, TAU), dice.uniform(60, 420), dice.uniform(6, 26), dice.uniform(3, 14)
        n_ = int(turns * 18)
        nod.line([(x0 + math.cos(way) * far * t + loop * math.sin(TAU * turns * t), y0 + math.sin(way) * far * t + loop * math.cos(TAU * turns * t)) for t in (i / n_ for i in range(n_ + 1))],
                 dice.uniform(.8, 1.8), dice.uniform(.4, 1))
    # Where one stood and sang until it had bored itself a ring.
    bored = np.zeros((n, n))
    for _ in range(46):
        a, q, k = dice.uniform(0, TAU), 360 * abs(dice.normal()) * .7, dice.uniform(5, 17)
        px, py = 512 + math.cos(a) * min(q, 440), 512 + math.sin(a) * min(q, 440)
        stamp(bored, px, py, k, lambda p, d: np.maximum(p, np.clip(1 - np.abs(d - .72) / .22, 0, 1) * dice.uniform(.4, 1)))
    hair, fine, nod = hair.done(), fine.done(), nod.done()
    # A round sticker, 1.9 m, worn through to its glue: a hare, looking left, and a ring.
    big = 1024
    im = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(im)
    k = 300
    d.ellipse([512 - k, 512 - k, 512 + k, 512 + k], fill=255)
    print_ = np.asarray(im.filter(ImageFilter.GaussianBlur(1)), float)[::-1] / 255
    im2 = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(im2)
    d.ellipse([512 - k + 22, 512 - k + 22, 512 + k - 22, 512 + k - 22], outline=255, width=20)
    hare(d, 512, 540, 175, 255)
    mark = np.asarray(im2.filter(ImageFilter.GaussianBlur(.8)), float)[::-1] / 255
    left = smooth(-.10, .22, cloud(n, n, 1.35, 3, 90) - .9 + 1.15 * smooth(.25, .95, r) - .55 * (dx + dy)) * print_
    glue = print_ * .30
    worn = np.asarray(Image.fromarray((np.clip(hair + fine, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(8)), float) / 255
    a = np.ones((n, n, 1)) * hexed("#3e6bc2") * (1 + .05 * cloud(n, n, 1.9, 1, 12) + .02 * grain)[..., None]
    a = lerp(a, hexed("#7d9ad4"), np.clip(worn * 1.1, 0, .6)[..., None])
    a = lerp(a, hexed("#8a94a6"), glue[..., None])
    sticker = lerp(np.ones((n, n, 1)) * hexed("#d6d2c4"), hexed("#b23a2c"), mark[..., None])
    a = lerp(a, sticker, (left * .90)[..., None])
    a = lerp(a, hexed("#c3cfe8"), np.clip(hair * .34 + fine * .5 + nod * .55 + bored * .6, 0, .8)[..., None])
    keep("middle_big.jpg", a, 90)
    bumps("middle_big_n.jpg", grain * .10 - fine * .7 - nod * .8 - bored * 1.6 + left * 2.0, .55)


def hare(d, x, y, k, fill):
    """A hare's head, ears laid back: nobody else's emblem."""
    d.polygon([(x + k * a, y + k * b) for a, b in ((-.92, .20), (-.78, -.06), (-.46, -.28), (-.16, -.40), (.02, -.78), (.40, -1.16), (.98, -1.30), (.76, -.92), (.42, -.62), (.30, -.46), (.72, -.66), (1.22, -.62),
              (.92, -.34), (.52, -.16), (.44, .06), (.50, .34), (.34, .62), (.06, .74), (.10, .48), (-.12, .44), (-.44, .50), (-.74, .44))], fill=fill)


def plastic(name, base, pale, seed, scuffs=1.0):
    """As it came from the mould, and then twenty years in a cupboard. 2.4 m."""
    n = 1024
    grain, lump = cloud(n, n, .55, 90), cloud(n, n, 2.0, 1, 9)
    pits = cloud(n, n, .2, 200)
    hair = strokes(n, n, 420, (30, 260), (.5, .9), .05, None, (.15, .7))
    deep = strokes(n, n, int(34 * scuffs), (26, 190), (1.0, 2.2), .09, None, (.5, 1))
    rub = np.zeros((n, n))
    for _ in range(int(15 * scuffs)):                      # something was dragged over it, more than once
        cx, cy, a, m = dice.uniform(0, n), dice.uniform(0, n), dice.uniform(0, TAU), dice.integers(6, 18)
        pen = Pen(n, n, 1)
        for _ in range(m):
            q, f = dice.normal() * 11, dice.uniform(30, 90)
            x0, y0 = cx - math.sin(a) * q - math.cos(a) * f / 2 + dice.normal() * 9, cy + math.cos(a) * q - math.sin(a) * f / 2 + dice.normal() * 9
            pen.line([(x0, y0), (x0 + math.cos(a) * f, y0 + math.sin(a) * f)], 1, dice.uniform(.3, .9))
        rub = np.maximum(rub, pen.done())
    grime = smooth(-.2, 3.0, cloud(n, n, 1.8, 1, 60))
    a = np.ones((n, n, 1)) * hexed(base) * (1 + .035 * lump + .022 * grain + .012 * pits)[..., None]
    a = lerp(a, hexed("#5c564c"), (grime * .13)[..., None])
    a = lerp(a, hexed(pale), np.clip(hair * .24 + deep * .55 + rub * .45, 0, .75)[..., None])
    keep(name + "_c.jpg", a, 90)
    bumps(name + "_n.jpg", grain * .38 + pits * .16 + lump * .6 - deep * 1.6 - rub * .6 - hair * .3, .6)


def blue():
    plastic("blue", BLUE, WHITENED, 2)


def frame():
    plastic("frame", FRAME, FRAME_WORN, 3, 1.2)


def chip():
    """For the tops: any plastic, tinted, 35 cm of it. Bright where something has caught it."""
    n = 512
    fine = strokes(n, n, 700, (10, 80), (.5, .9), .03, None, (.2, .8))
    deep = strokes(n, n, 34, (5, 34), (.8, 1.7), .06, None, (.4, 1))
    haze = cloud(n, n, 1.8, 1, 14)
    keep("chip_c.jpg", .66 + .03 * haze + .07 * fine + .17 * deep + .012 * cloud(n, n, .4, 60))
    bumps("chip_n.jpg", haze * .6 - fine * .4 - deep * 1.6, .6)


def cover():
    """The clear lid: hardly there, but for what has been put down on top of it."""
    n = 1024
    hair = strokes(n, n, 420, (60, 420), (.6, 1.1), .06, None, (.2, .8))
    deep = strokes(n, n, 34, (50, 340), (1.2, 2.4), .08, None, (.6, 1))
    haze = smooth(-.4, 2.4, cloud(n, n, 1.7, 1, 24))
    alpha = np.clip(hair * .13 + deep * .30 + haze * .07, 0, .5)
    keep("lid.png", np.dstack([np.full((n, n), .86), np.full((n, n), .89), np.full((n, n), .92), alpha]))


# -- upholstery -------------------------------------------------------------------------------------------
def plaid():
    """The one that everybody's uncle had. 44 cm, a thread to 2.6 mm."""
    n, m = 1024, 172
    x, y = grid(n, n)
    x, y = x + .0011 * np.sin(TAU * 2 * y + 1), y + .0011 * np.sin(TAU * 2 * x)
    sett = [("#6a4428", 24), ("#b98a45", 30), ("#8c3a24", 7), ("#dccba3", 6), ("#8c3a24", 7), ("#b98a45", 30), ("#6a4428", 24), ("#3f4a34", 13), ("#dccba3", 4), ("#3f4a34", 13), ("#6a4428", 14)]
    row = np.array([hexed(c) for c, k in sett for _ in range(k)])
    assert len(row) == m
    i, j = np.floor(x * m).astype(int) % m, np.floor(y * m).astype(int) % m
    over = (i + j) % 4 < 2                                  # a twill: two over and two under
    f, g = x * m % 1 - .5, y * m % 1 - .5
    across = np.where(over, f, g)
    high = np.sqrt(np.clip(1 - (across / .60) ** 2, 0, 1))
    slub = 1 + .10 * np.where(over, dice.standard_normal(m)[i], dice.standard_normal(m)[j])
    a = np.where(over[..., None], row[i], row[j])
    a = lerp(a, a.mean(axis=2, keepdims=True), .10) * ((.62 + .40 * high) * slub)[..., None]
    fuzz = strokes(n, n, 3600, (12, 46), (.6, 1.2), .5, None, (.3, 1))
    pill = np.zeros((n, n))
    for _ in range(170):
        stamp(pill, dice.uniform(0, n), dice.uniform(0, n), dice.uniform(2.5, 6), lambda p, q: np.maximum(p, np.clip(1 - q * q, 0, 1)))
    grey = cloud(n, n, 1.8, 1, 12)
    a = lerp(a, hexed("#cbb892"), (fuzz * .20 + pill * .30)[..., None]) * (1 + .05 * grey)[..., None]
    keep("plaid_c.jpg", a, 90)
    bumps("plaid_n.jpg", high * 2.4 + fuzz * 1.0 + pill * 3.0, .75)


def vinyl():
    """Leather, said the shop. 62 cm: a stamped grain, folds where it was sat on, and there the coat has begun to go."""
    n = 1024
    x, y = grid(n, n)

    def cells(count, wander, sx=1.0):
        """How far each place is from being shared by two: 0 along the lines between cells."""
        k = max(1, round(math.sqrt(count)))
        px, py = x * n + wander * cloud(n, n, 1.5, 3, 40), y * n + wander * cloud(n, n, 1.5, 3, 40)
        step = n / k
        jx, jy = dice.uniform(0, 1, (k, k)), dice.uniform(0, 1, (k, k))
        ci, cj = np.floor(px / step).astype(int), np.floor(py / step).astype(int)
        one, two = np.full((n, n), 1e9), np.full((n, n), 1e9)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                i, j = ci + a, cj + b
                q = np.hypot((px - (i + jx[j % k, i % k]) * step) * sx, py - (j + jy[j % k, i % k]) * step)
                two = np.where(q < one, one, np.minimum(two, q))
                one = np.minimum(one, q)
        return two - one
    pebble = smooth(0, 3.2, cells(15000, 2))                    # five millimetres to a pebble
    lump = cloud(n, n, 1.9, 1, 12)
    # Folds: long soft lines that lie more or less one way.
    fold = np.zeros((n, n))
    for wide, count in ((9, 10), (5, 22)):
        fold = np.maximum(fold, np.asarray(Image.fromarray((np.tile(strokes(n, n, count, (160, 520), (wide * .5, wide), .10, (.1, .35), (.35, .9)), (3, 3)) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(wide * .55)), float)[n:2 * n, n:2 * n] / 255)
    # Cracks: a net as fine as a thumbnail, only along some of the folds, and never far.
    tired = smooth(.25, 1.5, cloud(n, n, 1.6, 2, 16) + 1.3 * fold)
    net = 1 - smooth(.4, 2.6, cells(1900, 7, .7))
    crack = net * smooth(.35, .95, tired + .25 * cloud(n, n, 1.0, 8, 80))
    a = paint("#50301f", "#83502f", .56 + .13 * lump + .10 * (pebble - .7) - .10 * fold)
    a = lerp(a, hexed("#9c6a44"), (.35 * smooth(.6, 1, pebble) * smooth(.1, 1.8, lump + .8 * tired))[..., None])
    a = lerp(a, hexed("#2c1a12"), np.clip(crack * .62, 0, .62)[..., None])
    edge = np.clip(np.roll(crack, 1, 0) - crack, 0, 1)
    a = lerp(a, hexed("#b98f66"), (edge * .45)[..., None])
    keep("vinyl_c.jpg", a, 90)
    bumps("vinyl_n.jpg", pebble * 1.5 + lump * 1.6 - fold * 6 - crack * 2.6, .7)


def torn(n, seed, reach=.70, rough=.30, stretch=1.0):
    """How far inside a ragged patch each place is: above 0 is in it."""
    x, y = grid(n, n)
    dx, dy = (x - .5) * 2 / reach, (y - .5) * 2 / (reach * stretch)
    return 1 - np.hypot(dx, dy) + rough * cloud(n, n, 1.35, 2, 60) * .55


def worn():
    """Four patches with ragged edges. Below: cloth rubbed down to its warp, twice. Above: vinyl gone from its backing, twice."""
    n = 512
    sheet = np.zeros((n * 2, n * 2, 4))
    x, y = grid(n, n)
    for k in range(2):
        t = torn(n, k, .74, .36, 1.0 if k == 0 else .62)
        warp = (x * 74 + .30 * cloud(n, n, 1.2, 2, 30)) % 1 - .5
        weft = (y * 74 + .30 * cloud(n, n, 1.2, 2, 30)) % 1 - .5
        up = np.sqrt(np.clip(1 - (warp / .46) ** 2, 0, 1))
        lone = np.repeat(dice.uniform(0, 1, 74), n // 74 + 1)[:n][:, None] * np.ones((1, n))
        cross = np.sqrt(np.clip(1 - (weft / .42) ** 2, 0, 1)) * (lone > .45)
        bare = smooth(.42, .72, t)
        tone = np.maximum(up * .95, cross * .78 * (1 - .5 * bare))
        col = paint("#4b3a28", "#d9c9a6", tone * (.92 + .10 * cloud(n, n, 1.6, 2, 20)))
        fray = strokes(n, n, 520, (20, 70), (.8, 1.7), .25, (math.pi / 2, .35), (.5, 1))
        alpha = np.clip(smooth(.02, .10, t) + fray * smooth(-.14, .02, t), 0, 1)
        col = lerp(col, hexed("#e4d7b8"), (fray * .5)[..., None])
        sheet[0:n, k * n:(k + 1) * n] = np.dstack([col, alpha])
    for k in range(2):
        t = torn(n, k + 5, .80, .40, 1.0 if k == 0 else .55)
        # The coat has come off in flakes, and what it was laid on shows: a knit, grey with handling.
        knit = np.abs(np.sin(math.pi * (x * 92 + .25 * np.sin(TAU * y * 92)))) * .45 + np.abs(np.sin(math.pi * y * 92)) * .25
        col = paint("#8b7862", "#c3b092", knit + .16 * cloud(n, n, 1.7, 2, 24) + .22)
        col = lerp(col, hexed("#5d3a27"), (.60 * smooth(.42, .06, t + .05 * cloud(n, n, 1.2, 6, 80)))[..., None])          # glue, and the thin of the coat
        shade_ = smooth(.055, .0, t)
        col = lerp(col, hexed("#2e1b12"), (shade_ * .85)[..., None])
        left = smooth(1.30, 1.42, cloud(n, n, 1.3, 4, 40) + .9 * smooth(.45, .10, t))                                   # flakes that hold on yet
        rim = np.clip(np.roll(left, 2, 0) - left, 0, 1)
        col = lerp(lerp(col, hexed("#74462c"), left[..., None]), hexed("#2e1b12"), (rim * .8)[..., None])
        sheet[n:2 * n, k * n:(k + 1) * n] = np.dstack([col, smooth(-.01, .03, t)])
    edge = 6
    for k in range(2):
        for j in range(2):
            cell = sheet[j * n:(j + 1) * n, k * n:(k + 1) * n, 3]
            cell[:edge] = cell[-edge:] = 0
            cell[:, :edge] = cell[:, -edge:] = 0
    keep("worn_cut.png", sheet)


def tape():
    """Cloth tape, 30 cm of it, silver on the side that shows."""
    n = 512
    x, y = grid(n, n)
    weave = np.sin(TAU * x * 64) * .5 + np.sin(TAU * y * 40) * .5
    crease = strokes(n, n, 26, (60, 420), (1.5, 5), .10, (.2, .8), (.4, 1))
    grime = smooth(.2, 2, cloud(n, n, 1.6, 2, 40))
    a = paint("#8d9298", "#c4c8cb", .60 + .10 * weave + .12 * cloud(n, n, 1.8, 1, 10) + .35 * (crease - .2))
    a = lerp(a, hexed("#6a6256"), (grime * .35)[..., None])
    keep("tape_c.jpg", a)
    bumps("tape_n.jpg", weave * .8 + crease * 5, .6)


def corduroy():
    """Eleven wales to 20 cm, bald along the tops. Tinted."""
    n = 512
    x, y = grid(n, n)
    v = (x * 14 + .05 * cloud(n, n, 1.6, 1, 8)) % 1 - .5
    wale = np.sqrt(np.clip(1 - (v / .47) ** 2, 0, 1))
    nap = strokes(n, n, 2600, (6, 26), (.7, 1.3), .4, (math.pi / 2, .4), (.3, 1))
    bald = smooth(.2, 1.6, cloud(n, n, 1.7, 1, 12)) * smooth(.8, 1, wale)
    keep("corduroy_c.jpg", .34 + .36 * wale + .10 * nap + .20 * bald + .03 * cloud(n, n, 1.8, 1, 9))
    bumps("corduroy_n.jpg", wale * 13 + nap * 1.2, .55)


def foam():
    """What was inside. It was white."""
    n = 512
    high, lump = np.zeros((n, n)), cloud(n, n, 1.7, 3, 40)
    for _ in range(3400):
        r = dice.uniform(1.6, 5.2)
        stamp(high, dice.uniform(0, n), dice.uniform(0, n), r, lambda p, q: np.minimum(p, -np.clip(1 - q * q, 0, 1)))
    a = paint("#b98b3c", "#ecd493", .72 + .14 * lump + .45 * high)
    keep("foam_c.jpg", a)
    bumps("foam_n.jpg", high * 3.2 + lump * 5, .65)


def shade():
    """The lamp's shade: linen, and where the bulb has been too near it for years."""
    n = 512
    x, y = grid(n, n)
    m = 90
    i, j = np.floor(x * m).astype(int) % m, np.floor(y * m).astype(int) % m
    line = .5 + .5 * np.where((i + j) % 2 == 0, dice.standard_normal(m)[i] * .3, dice.standard_normal(m)[j] * .3)
    a = paint("#d2b98c", "#f6e8c8", .55 + .6 * (line - .5) + .10 * cloud(n, n, 1.7, 1, 12))
    a = lerp(a, hexed("#8d6233"), (.55 * smooth(1.0, 2.1, cloud(n, n, 1.7, 2, 12)))[..., None])
    keep("shade_c.jpg", a)


def lint():
    n = 512
    layers = [strokes(n, n, 1300, (60, 260), (.9, 1.8), .22, None, (.25, 1)) for _ in range(3)]
    top = np.maximum(np.maximum(layers[0], layers[1] * .8), layers[2] * .6)
    keep("lint_c.jpg", .70 + .22 * top + .04 * cloud(n, n, 2, 2, 14))
    bumps("lint_n.jpg", top * 3, .6)


# -- stickers -----------------------------------------------------------------------------------------------
def stickers():
    """Four of them, with nothing written on them. In the picture, from the bottom: a long one of flames, a long one of
    chevrons, and above those a round one with a hare and a pointed one with a star."""
    n, up = 1024, 2
    im = Image.new("RGBA", (n * up, n * up), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S = lambda *q: [(x * up, y * up) for x, y in q]
    INK, CREAM, RED, SUN, TEAL = "#1c1a22", "#efe9d8", "#c4382a", "#efb23a", "#2b8d8a"
    # y goes down here; the picture is turned over by keep(), so the first quarter is the top one.
    # a: 0..1024 x 768..1024, flames
    d.rounded_rectangle([8 * up, 776 * up, 1016 * up, 1016 * up], 34 * up, fill=CREAM)
    d.rounded_rectangle([20 * up, 788 * up, 1004 * up, 1004 * up], 26 * up, fill=INK)
    for col, k, seed in ((RED, 1.0, 1), (SUN, .66, 2), (CREAM, .32, 3)):
        own = np.random.default_rng(4)
        tongue = [(24, 1000)]
        px = 24
        while px < 940:
            wide, tall = own.uniform(70, 150), own.uniform(110, 200) * k
            tongue += [(px + wide * .25, 1000 - tall * .30), (px + wide * .78, 1000 - tall * .78), (px + wide * 1.30, 1000 - tall), (px + wide * 1.02, 1000 - tall * .55), (px + wide, 1000 - 26 * k)]
            px += wide
        d.polygon(S(*tongue, (min(px, 1000), 1000)), fill=col)
    # b: chevrons, 0..1024 x 560..752
    d.rounded_rectangle([8 * up, 568 * up, 1016 * up, 744 * up], 22 * up, fill=SUN)
    for i in range(8):
        x0 = 36 + i * 122
        d.polygon(S((x0, 580), (x0 + 56, 580), (x0 + 104, 656), (x0 + 56, 732), (x0, 732), (x0 + 48, 656)), fill=INK)
    # c: the hare, 0..512 x 24..536
    d.ellipse([16 * up, 32 * up, 504 * up, 520 * up], fill=CREAM)
    d.ellipse([32 * up, 48 * up, 488 * up, 504 * up], fill=TEAL)
    for i in range(16):
        a0, a1 = TAU * i / 16, TAU * (i + .5) / 16
        d.polygon(S((260, 276), (260 + 222 * math.cos(a0), 276 + 222 * math.sin(a0)), (260 + 222 * math.cos(a1), 276 + 222 * math.sin(a1))), fill="#1f6d74")
    d.ellipse([84 * up, 100 * up, 436 * up, 452 * up], fill=RED)
    hare(d, 246 * up, 318 * up, 140 * up, INK)
    hare(d, 238 * up, 310 * up, 134 * up, CREAM)
    d.ellipse([186 * up, 296 * up, 206 * up, 316 * up], fill=INK)
    # d: a star on a shield, 512..1024 x 24..536
    shield = ((540, 60), (768, 34), (996, 60), (976, 330), (900, 440), (768, 526), (636, 440), (560, 330))
    inset = lambda k: [(768 + (x - 768) * k, 270 + (y - 270) * k) for x, y in shield]
    d.polygon(S(*shield), fill=CREAM)
    d.polygon(S(*inset(.93)), fill=INK)
    d.polygon(S(*inset(.86)), fill="#3a3f8f")
    star = lambda k, turn=0: [(768 + math.sin(turn + math.pi * i / 5) * (k if i % 2 == 0 else k * .46), 262 - math.cos(turn + math.pi * i / 5) * (k if i % 2 == 0 else k * .46)) for i in range(10)]
    d.polygon(S(*star(186, .16)), fill=RED)
    d.polygon(S(*star(146, .16)), fill=SUN)
    d.polygon(S(*star(70, .16)), fill=CREAM)
    im = im.resize((n, n), Image.LANCZOS)
    a = np.asarray(im, float)[::-1] / 255
    rgb_, alpha = a[..., :3].copy(), a[..., 3]
    solid = np.asarray(Image.fromarray((alpha * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(7)), float) / 255
    scratch = strokes(n, n, 330, (20, 200), (.7, 1.6), .08, None, (.4, 1))
    deep = strokes(n, n, 40, (30, 160), (1.6, 3.4), .12, None, (.7, 1))
    gone = smooth(1.35, 1.5, cloud(n, n, 1.3, 3, 80) + 1.3 * smooth(.98, .55, solid))        # and at the edges first
    rgb_ = lerp(rgb_, rgb_.mean(axis=2, keepdims=True), .12) * (.94 + .04 * cloud(n, n, 1.7, 1, 10))[..., None]
    rgb_ = lerp(rgb_, hexed("#e9e4d6"), np.clip(scratch * .45 + deep * .9 + gone, 0, 1)[..., None])
    rgb_ = lerp(rgb_, hexed("#8f8778"), (.55 * smooth(.95, .60, solid))[..., None])
    tear = smooth(2.35, 2.42, cloud(n, n, 1.4, 3, 60) + 1.2 * smooth(.95, .55, solid))
    keep("stickers_cut.png", np.dstack([rgb_, np.clip(alpha * (1 - tear), 0, 1)]))


# -- above the lid --------------------------------------------------------------------------------------------
def bedroom():
    """Straight up is the middle, level is the edge: a ceiling, its lamp, the tops of the walls, a window in the evening. None of it
    is anywhere near in focus."""
    n = 1024
    x, y = grid(n, n)
    dx, dy = (x - .5) * 2, (y - .5) * 2
    down = np.clip(np.hypot(dx, dy), 0, 1) * math.pi / 2          # from straight up
    a = np.arctan2(dx, dy)
    k = np.tan(np.minimum(down, 1.53))
    px, pz = np.sin(a) * k, np.cos(a) * k                          # where it meets the ceiling, in ceilings' heights
    X0, X1, Z0, Z1 = -1.25, 1.75, -1.05, 1.6
    over = np.maximum(np.maximum(px / X1, px / X0), np.maximum(pz / Z1, pz / Z0))
    ceiling = np.ones((n, n, 1)) * hexed("#8b8796") * (1.0 - .20 * np.clip(np.hypot(px - .55, pz - .45), 0, 2))[..., None]
    side = np.argmax(np.stack([px / X1, px / X0, pz / Z1, pz / Z0]), axis=0)
    walls = np.array([hexed(c) for c in ("#565c78", "#4c5674", "#5e6480", "#474c68")])[side]
    high = 1 / np.maximum(over, 1)                                # 1 at the top of the wall, 0 level with the floor of the bowl
    walls = walls * (.45 + .55 * high)[..., None]
    im = lerp(ceiling, walls, smooth(.97, 1.03, over)[..., None])
    at = np.where(side < 2, pz, px) / np.maximum(over, 1e-3)       # along the wall
    box = lambda s, a0, a1, h0, h1: ((side == s) & (over > 1) & (at > a0) & (at < a1) & (high > h0) & (high < h1)).astype(float)[..., None]
    im = lerp(im, hexed("#6d7fb8"), box(1, -.35, .55, .22, .80))   # the window, and one curtain drawn
    im = lerp(im, hexed("#8a4a44"), box(1, -.62, -.12, .12, .86))
    im = lerp(im, hexed("#a08c6a"), box(2, -.75, .35, .50, .56))   # a shelf, and what is on it
    for q0, q1, h, c in ((-.7, -.58, .72, "#a4483a"), (-.56, -.47, .68, "#3f7a78"), (-.45, -.30, .75, "#c79a45"), (-.1, .02, .66, "#6f8a5a"), (.08, .25, .70, "#8f5a7a")):
        im = lerp(im, hexed(c), box(2, q0, q1, .56, h))
    im = lerp(im, hexed("#d8cba6"), box(0, -.5, -.05, .35, .72))   # a poster of something
    im = lerp(im, hexed("#b06a3c"), box(0, .25, .62, .30, .78))
    im = np.asarray(Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(20)), float) / 255
    d = np.hypot(px - .55, pz - .45)                              # the lamp, a glass bowl against the ceiling
    im = im * .74 + hexed("#ffe0b0") * (.17 * np.exp(-(d / .5) ** 2))[..., None]
    im = lerp(im, hexed("#b98f62"), (smooth(.262, .222, d))[..., None])          # a ring of brass, and three bulbs behind milk glass
    bulbs = sum(np.exp(-(np.hypot(px - .55 - .085 * math.sin(t), pz - .45 - .085 * math.cos(t)) / .085) ** 2) for t in (.4, 2.5, 4.6))
    im = lerp(im, hexed("#e8cfa2") * .92 + (hexed("#fff3d8") - hexed("#e8cfa2") * .92) * np.clip(bulbs, 0, 1)[..., None], (smooth(.212, .178, d))[..., None])
    for sx, sz in ((-.3, .5), (-.55, .1), (-.2, -.3), (.1, .9), (-.7, .7), (.3, -.45), (-.05, .2)):       # stars that glow after bedtime
        im = im + hexed("#8fd08a") * (.13 * smooth(.055, .030, np.hypot(px - sx, pz - sz)))[..., None]
    keep("bedroom_x.jpg", im, 92)


ALL = [swept, middle, blue, frame, chip, cover, plaid, vinyl, worn, tape, foam, shade, lint, stickers, bedroom, corduroy]
if __name__ == "__main__":
    for i, fn in enumerate(ALL):
        if len(sys.argv) < 2 or fn.__name__ in sys.argv[1:]:
            dice = np.random.default_rng(100 + i)
            fn()
