"""What the picture house is carpeted, plastered, gilded and upholstered with. Writes Assets/Udurgh/Rooms/PictureHouse/Textures.

    uv run --with numpy --with pillow Art/rooms/PictureHouse/make_textures.py [name ...]

Everything is arithmetic. A name that ends in _c is the colour and _n the bumps; labels_x is a sheet of small pictures.
The heights of the cast plaster are in rows, and Art/rooms/PictureHouse.py knows which row is where: ROWS there and here.
"""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/PictureHouse/Textures"
dice = np.random.default_rng(1926)
TAU = 2 * math.pi


def cloud(h, w, power, low=1, high=9999, stretch=(1, 1)):
    """Noise that repeats. stretch: how many times finer it is across than along."""
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0], np.fft.fftfreq(h, 1 / h) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def keep(name, a, quality=90):
    if a.ndim == 2:
        a = np.dstack([a] * 3)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, quality=quality)
    print(name)


def bumps(height, k):
    """A normal map, green up, of a height that repeats. Row 0 is the top of the picture."""
    dx = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def blurred(a, q):
    """Blurred by about q pixels, round the edges too."""
    fy, fx = np.meshgrid(np.fft.fftfreq(a.shape[0]), np.fft.fftfreq(a.shape[1]), indexing="ij")
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * q) ** 2 * (fx * fx + fy * fy))))


def smaller(a, k):
    h, w = a.shape[:2]
    return a.reshape(h // k, k, w // k, k, *a.shape[2:]).mean(axis=(1, 3))


def step(x, soft):
    return np.clip(x / soft + .5, 0, 1)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


# -- carpet ---------------------------------------------------------------------------------------------------

def tufted(paint, w, h, name, each=2):
    """An Axminster: one colour to a tuft, w by h of them. paint(x, y) gives the number of a wool for places in 0..1."""
    y, x = (np.mgrid[0:h, 0:w] + .5)
    wool = np.array([rgb(c) for c in WOOLS])
    which = paint(x / w, y / h)
    a = wool[which]
    a = a * (1 + .055 * dice.standard_normal((h, w, 1))) + .008 * dice.standard_normal((h, w, 3))
    a = np.repeat(np.repeat(a, each, 0), each, 1)
    H, W = h * each, w * each
    yy, xx = np.mgrid[0:H, 0:W]
    lit = np.where((xx % each == 0) | (yy % each == each - 1), .86, 1.06)   # each tuft stands up a little out of its row
    lean = 1 + .045 * cloud(H, W, 1.7, 2, 40)                               # where feet have brushed it one way or the other
    keep(name + "_c.jpg", a * (lit * lean)[..., None], 92)
    high = np.where((xx % each == 0) | (yy % each == each - 1), 0, 1.0) + .55 * cloud(H, W, .2, 60, 512) + .8 * cloud(H, W, 1.4, 4, 60)
    keep(name + "_n.jpg", bumps(high, .22), 88)


#           ground     deep       rust       ochre      sage       cream      line
WOOLS = ("#17363d", "#0e2329", "#8c4327", "#b5853a", "#56796a", "#c8b88f", "#0a1418")


def fans(x, y):
    """Fans in rows, each row half a fan along from the one below, every other one in rust; seven ribs, a heart and a
    border to each. It was a stock pattern in every second picture palace, and nobody ever looked at it."""
    across = 4
    u, v = x * across, (1 - y) * across * 2
    out = np.zeros(x.shape, int)
    done = np.zeros(x.shape, bool)
    for row in range(-3, across * 2 + 3):
        half = .5 * (row % 2)
        cell = np.floor(u - half)
        du, dv = u - half - cell - .5, (v - row) * .5
        d, a = np.hypot(du, dv), np.arctan2(dv, du)
        here = (d < .5) & ~done & (v >= row)
        kind = (np.floor_divide(row, 2) + cell.astype(int)) % 2
        body = np.where(kind == 0, 0, 1)
        rib = a / math.pi * 7
        off = np.abs(rib % 1 - .5)                     # nought down the middle of each petal
        long = .400 - .16 * off ** 2 * 4 * .30
        petal = (d > .165) & (d < long) & (off < .5 - .055 / np.maximum(d, .05) * .30)
        inner = (d > .215) & (d < long - .055) & (off < .17 - .012 / np.maximum(d, .05) * .3)
        t = body.copy()
        t = np.where((d > .440) & (d < .476), np.where(kind == 0, 3, 4), t)
        t = np.where(petal, np.where(kind == 0, 2, 4), t)
        t = np.where(inner, np.where(kind == 0, 3, 5), t)
        t = np.where((d > .118) & (d < .150), np.where(kind == 0, 5, 3), t)
        t = np.where(d < .085, np.where(kind == 0, 4, 2), t)
        t = np.where((np.abs(off - .5) < .11) & (np.abs(d - .415) < .011), 5, t)
        t = np.where(d > .487, 6, t)
        out = np.where(here, t, out)
        done |= here
    return out


def edge(x, y):
    """What runs round the walls: two lines, and a wave with a leaf in every hollow."""
    t = np.ones(x.shape, int)
    s = x * 4
    wave = .5 + .17 * np.sin(TAU * s)
    t = np.where(np.abs(y - wave) < .040, 3, t)
    t = np.where(np.abs(y - wave) < .016, 2, t)
    for c, up in ((.25, 1), (.75, -1)):
        du, dv = (s - c + .5) % 1 - .5, (y - .5) * up + .10
        for turn in (-.62, 0, .62):
            p = du * math.cos(turn) * 1.55 - (dv + .10) * math.sin(turn) * .9
            q = du * math.sin(turn) * 1.55 + (dv + .10) * math.cos(turn) * .9
            leaf = (q > 0) & (q < .235) & (np.abs(p) < .052 * np.sin(np.clip(q / .235, 0, 1) * math.pi) ** .7)
            t = np.where(leaf & (np.abs(y - wave) > .055), 4 if turn else 5, t)
    for a, b, c in ((0, .035, 6), (.035, .085, 2), (.085, .110, 3), (.89, .915, 3), (.915, .965, 2), (.965, 1, 6)):
        t = np.where((y >= a) & (y < b), c, t)
    return t


def carpet():
    tufted(fans, 512, 512, "axminster")
    tufted(edge, 512, 128, "axborder")


# -- cloth ----------------------------------------------------------------------------------------------------

def buttoned():
    """Velvet, deep buttoned: four diamonds each way, a fold between every two buttons, and the button at the bottom of it."""
    n, k = 1024, 2
    y, x = (np.mgrid[0:n * k, 0:n * k] + .5) / (n * k)
    p, q = (x + y) * 4, (x - y) * 4
    a, b = p % 1, q % 1
    full = np.sqrt(np.sin(math.pi * a) * np.sin(math.pi * b))
    fold = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b))
    near = np.hypot(np.minimum(a, 1 - a), np.minimum(b, 1 - b))
    high = .85 * full ** .8 + .25 * np.minimum(1, fold / .10) - .15 * np.exp(-(near / .16) ** 2)
    pull = np.sin(np.arctan2(np.minimum(b, 1 - b), np.minimum(a, 1 - a)) * 12) * np.exp(-((near - .16) / .09) ** 2) * .035
    dome = np.sqrt(np.clip(1 - (near / .062) ** 2, 0, 1))
    high = np.where(near < .062, .22 + .16 * dome, high + pull)
    high = smaller(high, k)
    nap = cloud(n, n, .9, 6, 200)
    tone = .30 + .62 * high.clip(0, 1) ** .75 + .025 * nap + .015 * cloud(n, n, .1, 200, 512)
    keep("buttoned_c.jpg", tone)
    keep("buttoned_n.jpg", bumps(high * 34 + .10 * nap, .5))


def velvet():
    """Cotton velvet that has been sat on: the nap lies this way here and that way there."""
    n = 1024
    lie = blurred(np.abs(cloud(n, n, 1.9, 2, 40)), 2)
    lie = (lie - lie.mean()) / lie.std()
    crush = cloud(n, n, 1.3, 8, 120, (1, 1.6))
    fine = cloud(n, n, .2, 120, 512, (1, 2))
    keep("nap_c.jpg", .84 + .024 * lie + .016 * crush + .030 * fine)
    keep("nap_n.jpg", bumps(lie * 1.2 + crush * .5 + fine * .22, .42))


def bullion():
    """Gold fringe: twisted cords side by side, hanging from a band."""
    n, k = 512, 2
    y, x = (np.mgrid[0:n * k, 0:n * k] + .5) / (n * k)
    sway = .16 * np.sin(TAU * (x * 3 + .2)) * y ** 1.4
    c = x * 32 + sway * 2
    t = c % 1 - .5
    each = dice.uniform(-.07, .07, 32)[np.floor(c).astype(int) % 32]
    cord = np.sqrt(np.clip(1 - (t / .5) ** 2, 0, 1))
    twist = np.abs(((y * 30 + t * 1.5) % 1) - .5) * 2
    high = cord * (.68 + .32 * twist)
    tone = .20 + .78 * cord ** .8 * (.66 + .34 * twist) + each
    head = y < .13
    weave = np.abs(np.sin(TAU * x * 32)) * .5 + np.abs(np.sin(TAU * y * 26)) * .5
    high, tone = np.where(head, .75 + .25 * weave, high), np.where(head, .55 + .35 * weave, tone)
    line = np.exp(-((y - .135) / .008) ** 2)
    tone, high = tone * (1 - .6 * line), high * (1 - .7 * line)
    keep("bullion_c.jpg", smaller(tone, k)[..., None] * np.array((1, .985, .94)))
    keep("bullion_n.jpg", bumps(smaller(high, k) * 9, .5))


def plaid():
    """A travelling rug: twill, in the colours of the house, with a thread of cream."""
    n = 1024
    sett = [("#1c3d3f", 40), ("#0f2226", 12), ("#8c4327", 34), ("#0f2226", 12), ("#1c3d3f", 40), ("#c8b88f", 5), ("#1c3d3f", 22), ("#b5853a", 14), ("#1c3d3f", 22), ("#c8b88f", 5)]
    line = np.concatenate([np.repeat(rgb(c)[None], w, 0) for c, w in sett])
    line = np.concatenate([line, line[::-1]])
    at = (np.arange(n) * len(line) * 2 / n).astype(int) % len(line)
    y, x = np.mgrid[0:n, 0:n]
    over = ((x + y) // 4) % 2 == 0
    a = np.where(over[..., None], line[at][None, :], line[at][:, None])
    wool = cloud(n, n, .5, 20, 512)
    ridge = np.sin(TAU * ((x + y) % 8) / 8)
    keep("plaid_c.jpg", a * (1 + .05 * ridge + .06 * wool)[..., None] + .012 * wool[..., None])
    keep("plaid_n.jpg", bumps(.5 * ridge + .7 * wool, .22))


# -- plaster, gilt and wood ------------------------------------------------------------------------------------

def cracks(n, many, rng, step_=7, k=2):
    """Hair cracks, that wander and part in two, on a picture that repeats. 0 to 1."""
    im = Image.new("L", (n * k, n * k))
    d = ImageDraw.Draw(im)
    todo = [(rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, TAU), int(rng.uniform(16, 60)), 1.0) for _ in range(many)]
    while todo:
        x, y, a, left, thick = todo.pop()
        way = a
        for i in range(left):
            way = way * .9 + a * .1 + rng.normal(0, .34)
            x1, y1 = x + math.cos(way) * step_, y + math.sin(way) * step_
            fine = thick * (1 - .7 * i / left)
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    d.line([((x + ox) * k, (y + oy) * k), ((x1 + ox) * k, (y1 + oy) * k)], fill=int(90 + 165 * fine), width=2 if fine > .5 else 1)
            if rng.random() < .045 and thick > .5:
                todo.append((x1, y1, way + rng.choice((-1, 1)) * rng.uniform(.6, 1.2), left // 2, thick * .7))
            x, y = x1, y1
    return smaller(np.asarray(im, np.float32) / 255, k)


def stucco():
    """Colour washed over plaster with a big brush, in 1928, and never since. It has cracked, and here and there the skin is off."""
    n = 1024
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    big, mid = cloud(n, n, 2.0, 1, 10), cloud(n, n, 1.6, 4, 60)
    trowel = np.zeros((n, n))
    for _ in range(150):
        cx, cy, r, a, w = dice.uniform(0, 1), dice.uniform(0, 1), dice.uniform(.10, .32), dice.uniform(0, TAU), dice.uniform(.025, .06)
        dx, dy = (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5
        d = np.hypot(dx - r * math.cos(a), dy - r * math.sin(a)) - r
        turn = np.arctan2(dy - r * math.sin(a), dx - r * math.cos(a)) - a - math.pi
        turn = (turn + math.pi) % TAU - math.pi
        trowel += dice.choice((-1, 1)) * np.clip(1 - np.abs(d) / w, 0, 1) * np.exp(-(turn / .35) ** 2) * (1 + .5 * np.sign(d))
    grit = cloud(n, n, .25, 90, 512)
    high = 1.1 * trowel + .5 * cloud(n, n, 1.7, 4, 90) + .10 * grit
    wash = np.clip(.5 + .20 * big + .15 * mid + .06 * trowel, 0, 1)[..., None]
    a = rgb("#d2b78e") * wash + rgb("#a5835a") * (1 - wash)
    a = a * (1 + .018 * grit + .030 * trowel)[..., None]
    pits = np.clip(cloud(n, n, .7, 30, 300) - 2.5, 0, 1)[..., None]
    own = np.random.default_rng(1928)
    hair = cracks(n, 9, own)
    # Where a piece has come away it is paler, with a sharp edge, and always beside a crack.
    near = blurred(hair, 14)
    off = step(cloud(n, n, 1.75, 6, 160) + near / near.max() * 1.6 - 3.05, .10)
    lip = np.clip(blurred(off, 1.6) - off, 0, 1)
    a = a * (1 - .4 * pits)
    a = a * (1 - off[..., None]) + rgb("#cdb78f") * (1 + .07 * grit + .05 * mid)[..., None] * off[..., None]
    a = a * (1 - .55 * hair * (1 - off) - .5 * lip)[..., None]
    keep("stucco_c.jpg", a)
    keep("stucco_n.jpg", bumps(high - 2 * pits[..., 0] - 2.4 * hair - 3.0 * blurred(off, .8), .42))


def paint():
    """Gloss paint on boards, put on with a brush that ran up and down: crazed, scuffed, and off at some of the knocks. It is pale,
    and whatever wears it gives the colour."""
    n = 1024
    brush = cloud(n, n, .8, 20, 400, (1, 9))
    tone = .93 + .016 * brush + .022 * cloud(n, n, 1.7, 2, 30)
    c = cloud(n, n, 1.25, 7, 330)
    chip, under = step(c - 2.6, .14), step(c - 2.38, .20)
    craze = np.exp(-(cloud(n, n, 1.0, 14, 90) / .03) ** 2) * np.clip(cloud(n, n, 1.8, 2, 12), 0, 1)
    grime = np.clip(cloud(n, n, 1.6, 3, 40) - .8, 0, 1.5)
    a = np.repeat((tone * (1 - .10 * craze))[..., None], 3, 2) * (1 - grime[..., None] * np.array((.07, .09, .12)))
    a = a * (1 - under[..., None]) + np.array((.86, .82, .74)) * under[..., None]
    a = a * (1 - chip[..., None]) + np.array((.40, .27, .17)) * chip[..., None]
    keep("paint_c.jpg", a, 88)
    keep("paint_n.jpg", bumps(brush * .10 - craze * .35 - under * .8 - chip * .6, .5), 86)


def gilt():
    """Gold leaf over red clay, rubbed through where hands and dusters go, and dirty where they do not."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    worn = step(cloud(n, n, 1.2, 6, 256) - 1.95, .7)[..., None]
    dirt = np.clip(.5 + .28 * cloud(n, n, 1.7, 2, 40), 0, 1)[..., None]
    laps = np.exp(-((np.minimum((x * 5) % 1, 1 - (x * 5) % 1)) / .02) ** 2) * .06 + np.exp(-((np.minimum((y * 5) % 1, 1 - (y * 5) % 1)) / .02) ** 2) * .06
    a = rgb("#dba956") * dirt + rgb("#9c7034") * (1 - dirt)
    a = a * (1 + .03 * cloud(n, n, .4, 20)[..., None] + laps[..., None])
    keep("leaf_c.jpg", a * (1 - worn) + rgb("#6e3420") * worn)
    keep("leaf_n.jpg", bumps(cloud(n, n, 1.4, 4, 160) * .8 - worn[..., 0] * .5, .35))


def veneer():
    """Walnut, quarter cut, so that the figure is quiet: straight grain, a little ripple across it, and pores."""
    n = 1024
    v = np.linspace(0, 1, n, endpoint=False)[:, None]
    rings = np.sin(TAU * (14 * v + .34 * cloud(n, n, 2.2, 1, 5, (4, 1)) + .05 * cloud(n, n, 1.4, 4, 60, (6, 1))))
    stripe = cloud(n, n, .9, 3, 90, (24, 1))
    fibre = cloud(n, n, .3, 60, 512, (20, 1))
    ripple = cloud(n, n, 1.0, 10, 40, (1, 5))
    pores = np.clip(cloud(n, n, .1, 90, 512, (18, 1)) - 1.7, 0, 1)
    t = np.clip(.52 + .10 * rings + .12 * stripe + .06 * fibre + .045 * ripple, 0, 1)[..., None]
    a = np.array((.235, .135, .085)) * (1 - t) + np.array((.505, .325, .205)) * t
    keep("veneer_c.jpg", a - .09 * pores[..., None])


# -- cast plaster ------------------------------------------------------------------------------------------------

class Cast:
    """A height to press shapes into. Lengths are in pixels of the finished picture; it is made k times larger."""

    def __init__(self, w, h, k=2):
        self.k, self.w, self.h = k, w, h
        self.y, self.x = (np.mgrid[0:h * k, 0:w * k] + .5) / k
        self.a = np.zeros((h * k, w * k))

    def near(self, cx, cy):
        return (self.x - cx + self.w / 2) % self.w - self.w / 2, self.y - cy

    def over(self, high, where):
        self.a = np.where(where & (high > self.a), high, self.a)

    def petal(self, cx, cy, turn, long, wide, high=1, rib=.25, point=.8, base=0):
        """A leaf that starts at a place and goes the way of turn (0 is up, to the right is more)."""
        dx, dy = self.near(cx, cy)
        q = dx * math.sin(turn) - dy * math.cos(turn)
        p = dx * math.cos(turn) + dy * math.sin(turn)
        t = np.clip(q / long, 0, 1)
        half = wide / 2 * np.sin(math.pi * t ** point) ** .75
        s = np.abs(p) / np.maximum(half, 1e-6)
        h = high * (np.sqrt(np.clip(1 - s * s, 0, 1)) * (.72 + .28 * t) - rib * np.exp(-(p / (wide * .07 + .4)) ** 2)) + base
        self.over(h, (q > 0) & (q < long) & (s < 1))

    def dome(self, cx, cy, r, high=1, ry=None, base=0):
        dx, dy = self.near(cx, cy)
        d = np.hypot(dx / r, dy / (ry or r))
        self.over(base + high * np.sqrt(np.clip(1 - d * d, 0, 1)), d < 1)

    def ring(self, cx, cy, r, thick, high=1, frm=None, to=None, base=0):
        dx, dy = self.near(cx, cy)
        d = (np.hypot(dx, dy) - r) / thick
        ok = np.abs(d) < 1
        if frm is not None:
            a = (np.arctan2(-dy, dx) - frm) % TAU
            ok &= a < (to - frm) % TAU
        self.over(base + high * np.sqrt(np.clip(1 - d * d, 0, 1)), ok)

    def line(self, pts, thick, high=1, base=0, taper=1):
        """A cord through points, thinner towards its end."""
        n = len(pts) - 1
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
            dx, dy = self.near(x0, y0)
            ux, uy = x1 - x0, y1 - y0
            t = np.clip((dx * ux + dy * uy) / max(1e-6, ux * ux + uy * uy), 0, 1)
            th = thick * (1 + (taper - 1) * (i + t) / n)
            d = np.hypot(dx - t * ux, dy - t * uy) / th
            self.over(base + high * np.sqrt(np.clip(1 - d * d, 0, 1)), d < 1)

    def bar(self, y0, y1, high, soft=1.5):
        h = high * np.clip(np.minimum(self.y - y0, y1 - self.y) / soft, 0, 1)
        self.a = np.maximum(self.a, h)

    def scroll(self, cx, cy, r, turns, start, way, thick, high=1, eye=.30):
        pts = []
        for i in range(int(20 * turns) + 1):
            f = i / (20 * turns)
            a, q = start + way * f * turns * TAU, r * (1 - f * (1 - eye))
            pts.append((cx + q * math.cos(a), cy - q * math.sin(a)))
        self.line(pts, thick, high, taper=.6)
        self.dome(cx, cy, r * eye * 1.15, high * 1.2)

    def done(self):
        return smaller(self.a, self.k)


# From the top of the picture down, in pixels of 1024: PictureHouse.py turns these into places on it.
ROWS = dict(frieze=(0, 224), eggs=(224, 336), rope=(336, 400), guilloche=(400, 528), leaves=(528, 608), flutes=(608, 672), shaft=(672, 1024))


def frieze(w, h):
    """Palmettes and closed fans by turns, tied by a cord that curls up between them."""
    c = Cast(w, h)
    c.bar(0, 9, .55)
    c.bar(h - 9, h, .55)
    for i in range(4):
        x, foot = (i + .5) * w / 4, h - 34
        for k in range(-4, 5):
            a = k * .37
            c.petal(x + 13 * math.sin(a), foot - 10 * math.cos(a), a, 142 - 11 * abs(k) - (0 if k else -8), 30, .95 - .04 * abs(k), .28, .62)
        c.dome(x, foot, 20, 1.15, 14)
        x += w / 8
        for k in (-2, -1, 0, 1, 2):
            c.petal(x + k * 3, foot + 4, k * .20, 112 - 9 * abs(k), 21, .75 + .12 * (2 - abs(k)) / 2, .22, .8)
        c.dome(x, foot + 6, 12, 1.0, 9)
        for s in (-1, 1):
            c.scroll(x + s * 40, h - 34, 17, 1.25, math.pi * (.5 - s * .5), s, 5.2, .75)
            c.dome(x + s * 40, 30, 8, .7)
    return c.done()


def eggs(w, h):
    c = Cast(w, h)
    c.bar(0, 7, .7)
    c.bar(h - 6, h, .5)
    for i in range(8):
        x = (i + .5) * w / 8
        c.dome(x, h * .47, 32, 1.0, h * .43)
        c.ring(x, h * .40, 48, 6, .62, math.pi * 1.04, math.pi * 1.96)
        c.petal(x + w / 16, h - 6, 0, h * .80, 15, .8, .3, .5)
    return c.done()


def rope(w, h):
    c = Cast(w, h)
    dx = (c.x / 32 + (c.y - h / 2) / h * .9) % 1 - .5
    s = (c.y - h / 2) / (h * .43)
    c.over(np.sqrt(np.clip(1 - s * s, 0, 1)) * (.45 + .55 * np.sqrt(np.clip(1 - (dx / .5) ** 2, 0, 1))), np.abs(s) < 1)
    return c.done()


def guilloche(w, h):
    """Two bands plaited round a row of roses."""
    c = Cast(w, h)
    c.bar(0, 7, .7)
    c.bar(h - 7, h, .7)
    step_ = w / 8
    for s, low in ((1, 0), (-1, .10)):
        for q in (-7, 7):
            y = h / 2 + s * 36 * np.cos(math.pi * c.x / step_)
            slope = np.sqrt(1 + (36 * math.pi / step_ * np.sin(math.pi * c.x / step_)) ** 2)
            d = (c.y - y - q * slope) / slope / 6.5
            up = .10 * np.sin(math.pi * c.x / step_) * s
            c.over(.72 + up + .28 * np.sqrt(np.clip(1 - d * d, 0, 1)), np.abs(d) < 1)
    for i in range(8):
        x = i * step_
        for k in range(8):
            c.petal(x, h / 2, k * TAU / 8, 21, 13, .62, .2, .6)
        c.dome(x, h / 2, 6.5, .85)
    return c.done()


def leaves(w, h):
    c = Cast(w, h)
    c.bar(0, 6, .6)
    for i in range(16):
        c.petal(i * w / 16 + w / 32, h, 0, h * .92, 40, .55, .1, .45)
    for i in range(16):
        c.petal(i * w / 16, h, 0, h * .96, 46, .80, .32, .45, .12)
    return c.done()


def flutes(w, h):
    c = Cast(w, h)
    t = (c.x / (w / 16)) % 1 - .5
    c.a = 1 - .95 * np.sqrt(np.clip(1 - (t / .40) ** 2, 0, 1))
    return c.done()


def shaft(w, h):
    """What climbs a pilaster, lying on its side: up is to the right. A cup, leaves out of it, a shell, and again."""
    c = Cast(w, h)
    m = h / 2
    c.bar(0, 12, .75, 3)
    c.bar(h - 12, h, .75, 3)
    c.bar(20, 26, .35)
    c.bar(h - 26, h - 20, .35)
    up = math.pi / 2
    for i in range(2):
        x = i * w / 2
        c.line([(x + 6, m), (x + w / 2 - 6, m)], 5, .5)
        for s in (-1, 1):
            c.petal(x + 60, m + s * 4, up + s * .62, 150, 56, .85, .3, .6)
            c.petal(x + 88, m + s * 6, up + s * 1.20, 104, 40, .75, .3, .6)
            c.petal(x + 40, m + s * 4, up + s * .28, 160, 44, .70, .3, .6)
            c.scroll(x + 214, m + s * 78, 36, 1.4, -s * math.pi / 2, s, 8, .8)
            c.line([(x + 110, m + s * 10), (x + 150, m + s * 34), (x + 186, m + s * 44), (x + 214, m + s * 42)], 7, .75)
            c.dome(x + 292, m + s * 104, 13, .8)
        c.petal(x + 60, m, up, 170, 50, 1, .3, .7)
        c.dome(x + 58, m, 24, 1.1, 34)
        c.ring(x + 34, m, 20, 6, .8)
        for k in range(-4, 5):
            a = up + k * .36
            c.petal(x + 330, m, a, 132 - 7 * abs(k), 42, .95, .30, .5)
        c.dome(x + 334, m, 24, 1.15, 30)
        c.dome(x + 478, m, 15, .85)
    return c.done()


def ornament():
    n = 1024
    high = np.concatenate([make(n, b - a) for make, (a, b) in zip((frieze, eggs, rope, guilloche, leaves, flutes, shaft), ROWS.values())])
    high = high + .012 * cloud(n, n, .8, 20, 300) + .02 * cloud(n, n, 1.6, 4, 40)
    deep = np.clip(high - blurred(high, 9), -.5, .5)
    # Dirt lies in the hollows and dusters rub what stands out.
    tone = np.clip(.60 + .20 * high.clip(0, 1.2) + .55 * deep, .16, 1)[..., None]
    grime = np.clip(.5 + .22 * cloud(n, n, 1.6, 2, 50), 0, 1)[..., None]
    a = (rgb("#f4dcb0") * tone + rgb("#5a3a20") * (1 - tone)) * (.88 + .12 * grime)
    keep("ornament_c.jpg", a, 92)
    keep("ornament_n.jpg", bumps(high * 22, .5), 92)


def grille():
    """The screen in front of the organ: a trellis of quatrefoils, cast, with dark cloth behind."""
    n, k = 512, 3
    y, x = (np.mgrid[0:n * k, 0:n * k] + .5) / (n * k) * 4
    high = np.zeros_like(x)
    for ox, oy in ((0, 0), (.5, .5)):
        dx, dy = (x - ox) % 1 - .5, (y - oy) % 1 - .5
        for cx, cy in ((.17, 0), (-.17, 0), (0, .17), (0, -.17)):
            d = np.hypot(dx - cx, dy - cy)
            inside = np.minimum.reduce([np.hypot(dx - a, dy - b) for a, b in ((.17, 0), (-.17, 0), (0, .17), (0, -.17))])
            high = np.maximum(high, np.sqrt(np.clip(1 - ((inside - .175) / .042) ** 2, 0, 1)))
    for ox, oy in ((0, .5), (.5, 0)):
        dx, dy = (x - ox + .5) % 1 - .5, (y - oy + .5) % 1 - .5
        d = np.hypot(dx, dy)
        high = np.maximum(high, 1.2 * np.sqrt(np.clip(1 - (d / .085) ** 2, 0, 1)))
    high = smaller(high, k)
    solid = np.clip(high * 6, 0, 1)
    shade = np.clip(1 - np.roll(solid, (5, 3), (0, 1)) * .6, .3, 1)
    weave = .5 + .5 * np.sin(TAU * np.mgrid[0:n, 0:n][0] / 4) * np.sin(TAU * np.mgrid[0:n, 0:n][1] / 4)
    cloth = rgb("#1a1614") * (shade * (.7 + .5 * weave))[..., None]
    tone = np.clip(.35 + .65 * high, 0, 1)[..., None]
    gold = rgb("#c9a56a") * tone * (1 + .05 * cloud(n, n, .8, 6)[..., None])
    keep("trellis_c.jpg", cloth * (1 - solid[..., None]) + gold * solid[..., None], 92)
    keep("trellis_n.jpg", bumps(high * 7, .5))


# -- small pictures ----------------------------------------------------------------------------------------------

def hare(d, cx, cy, s, fill, way=1):
    """The rabbit, running."""
    P = lambda pts: [(cx + way * x * s, cy + y * s) for x, y in pts]
    e = lambda x, y, rx, ry, turn=0: d.polygon(P([(x + math.cos(a) * rx * math.cos(turn) - math.sin(a) * ry * math.sin(turn), y + math.cos(a) * rx * math.sin(turn) + math.sin(a) * ry * math.cos(turn)) for a in (TAU * i / 40 for i in range(40))]), fill=fill)
    e(0, 0, .46, .22, -.10)
    e(-.28, -.02, .26, .23)
    e(.50, -.20, .17, .13, .25)
    e(.30, -.50, .27, .062, .72)
    e(.42, -.52, .25, .055, 1.05)
    e(-.56, -.10, .09, .085)
    e(-.48, .22, .30, .062, 2.75)
    e(-.34, .26, .28, .055, 2.55)
    e(.46, .20, .28, .050, .50)
    e(.38, .24, .26, .046, .85)


def labels():
    """Sixteen squares: what is on the tubs, the bottles, the box over the door and the tickets."""
    k, n = 4, 1024
    im = Image.new("RGB", (n * k // 2, n * k // 2), "#e9dcc0")
    q = n * k // 8
    d = ImageDraw.Draw(im)

    def cell(i):
        x, y = i % 4 * q, i // 4 * q
        return x, y, (x, y, x + q - 1, y + q - 1)
    disc = lambda x, y, r, c: d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    # 0: the way out. A rabbit going through a door, white on green.
    x, y, box = cell(0)
    d.rectangle(box, fill="#1f6b4a")
    d.rectangle([x + q * .70, y + q * .18, x + q * .92, y + q * .84], fill="#f2f0dc")
    hare(d, x + q * .40, y + q * .54, q * .46, "#f2f0dc")
    # 1, 2, 3: lids of ices. Cream with a strawberry, with a leaf, with a bean.
    for i, (ground, mark) in enumerate((("#efe3c6", "#a8362f"), ("#dfe8d2", "#2f6d56"), ("#e6d3a8", "#5b3520"))):
        x, y, box = cell(1 + i)
        d.rectangle(box, fill=ground)
        disc(x + q / 2, y + q / 2, q * .46, mark)
        disc(x + q / 2, y + q / 2, q * .42, ground)
        hare(d, x + q * .48, y + q * .56, q * .46, mark)
    # 4, 5, 6: bottles: an orange, a lemon, a cherry.
    for i, (ground, fruit) in enumerate((("#17363d", "#d9822b"), ("#24523f", "#e3bf45"), ("#3a1a1c", "#c0392f"))):
        x, y, box = cell(4 + i)
        d.rectangle(box, fill=ground)
        for r in (.06, .90):
            d.rectangle([x, y + q * r, x + q, y + q * (r + .03)], fill="#c8a45a")
        for j in range(2):
            disc(x + q * (.25 + .5 * j), y + q * .52, q * .17, fruit)
            d.polygon([(x + q * (.25 + .5 * j), y + q * .36), (x + q * (.37 + .5 * j), y + q * .24), (x + q * (.33 + .5 * j), y + q * .37)], fill="#5d8a4d")
    # 7: a ticket: a rabbit between two rows of holes.
    x, y, box = cell(7)
    d.rectangle(box, fill="#d98f6a")
    d.rectangle([x + q * .06, y + q * .06, x + q * .94, y + q * .94], outline="#6e3420", width=k * 2)
    hare(d, x + q * .47, y + q * .56, q * .50, "#6e3420")
    # 8: a carton: stripes and a sun. 9: chocolate, in gold paper.
    x, y, box = cell(8)
    d.rectangle(box, fill="#efe3c6")
    for j in range(8):
        d.pieslice([x - q * .5, y - q * .2, x + q * 1.5, y + q * 1.8], 180 + j * 22.5, 180 + j * 22.5 + 11.25, fill="#c65a2e")
    disc(x + q / 2, y + q * .80, q * .20, "#e3a63c")
    x, y, box = cell(9)
    d.rectangle(box, fill="#2b1a2e")
    d.rectangle([x + q * .08, y + q * .08, x + q * .92, y + q * .92], outline="#c8a45a", width=k * 3)
    hare(d, x + q * .47, y + q * .56, q * .50, "#c8a45a")
    d.rectangle([*cell(10)[2][:2], *cell(10)[2][2:]], fill="#c8a45a")
    d.rectangle([*cell(11)[2][:2], *cell(11)[2][2:]], fill="#efe3c6")
    # 12, 13, 14: round the tubs. Two bands and a scalloped edge in the colour of what is in there, and what it tastes of between them.
    for i, (ground, mark, light) in enumerate((("#f4ead2", "#b8403a", "#e8a39a"), ("#eef0dc", "#2f6d56", "#a9c99a"), ("#efe0bc", "#5b3520", "#c89a5c"))):
        x, y, box = cell(12 + i)
        d.rectangle(box, fill=ground)
        d.rectangle([x, y + q * .84, x + q, y + q], fill=mark)
        d.rectangle([x, y + q * .79, x + q, y + q * .815], fill=light)
        d.rectangle([x, y, x + q, y + q * .13], fill=mark)
        for j in range(4):
            d.pieslice([x + q * j / 4 + 2, y + q * .02, x + q * (j + 1) / 4 - 2, y + q * .24], 0, 180, fill=mark)
        if i == 0:
            for a, b in ((.28, .50), (.72, .54)):
                d.polygon([(x + q * (a - .10), y + q * (b - .05)), (x + q * (a + .10), y + q * (b - .05)), (x + q * (a + .055), y + q * (b + .09)), (x + q * a, y + q * (b + .14)), (x + q * (a - .055), y + q * (b + .09))], fill=mark)
                d.polygon([(x + q * (a - .09), y + q * (b - .10)), (x + q * a, y + q * (b - .02)), (x + q * (a + .09), y + q * (b - .10)), (x + q * a, y + q * (b - .07))], fill="#5d8a4d")
        elif i == 1:
            for a, b, s in ((.28, .48, 1), (.72, .54, .8)):
                d.polygon([(x + q * (a - .13), y + q * (b + .10 * s)), (x + q * (a - .06), y + q * (b - .05)), (x + q * (a + .13), y + q * (b - .10 * s)), (x + q * (a + .05), y + q * (b + .07))], fill=mark)
                d.line([(x + q * (a - .11), y + q * (b + .085 * s)), (x + q * (a + .10), y + q * (b - .075 * s))], fill=light, width=k * 2)
        else:
            for a, b in ((.28, .50), (.72, .54)):
                d.ellipse([x + q * (a - .11), y + q * (b - .09), x + q * (a + .11), y + q * (b + .09)], fill=mark)
                d.line([(x + q * (a - .09), y + q * (b + .02)), (x + q * (a + .09), y + q * (b - .02))], fill=light, width=k * 2)
    keep("labels_x.jpg", np.asarray(im.resize((n // 2, n // 2), Image.LANCZOS), np.float32) / 255, 94)


def wicker():
    """Willow, over one stake and under the next. Six stakes and twenty rods to a picture, so that it joins up."""
    n, k, rods, stakes = 512, 2, 20, 6
    y, x = (np.mgrid[0:n * k, 0:n * k] + .5) / (n * k)
    row = np.floor(y * rods).astype(int)
    t = (y * rods) % 1 * 2 - 1
    over = np.cos(TAU / 2 * x * stakes * 2 / 2 * 1 + math.pi * row)  # +1 where it goes over a stake, -1 where it goes under one
    rod = np.sqrt(np.clip(1 - (t / .96) ** 2, 0, 1)) * .34 + .33 * over
    s = (x * stakes + .5) % 1 - .5
    stake = np.sqrt(np.clip(1 - (s / .15) ** 2, 0, 1)) * .34 - .06
    high = np.maximum(rod, stake)
    on_rod = rod >= stake
    grain = cloud(n * k, n * k, .5, 20, 400, (12, 1))
    upright = cloud(n * k, n * k, .5, 20, 400, (1, 12))
    each = dice.uniform(-1, 1, rods)[row]
    tone = np.where(on_rod, .52 + .10 * each + .035 * grain, .44 + .03 * upright) + .22 * (high - .3)
    tone = np.clip(tone * np.clip(.42 + 1.0 * (high + .30), .30, 1.08), 0, 1)[..., None]
    a = np.array((.20, .115, .055)) * (1 - tone) + np.array((.93, .66, .36)) * tone
    keep("wicker_c.jpg", smaller(a, k))
    keep("wicker_n.jpg", bumps(smaller(high + .010 * grain * on_rod, k), 9))


ALL = dict(carpet=carpet, buttoned=buttoned, velvet=velvet, bullion=bullion, plaid=plaid, stucco=stucco, paint=paint, gilt=gilt, veneer=veneer, ornament=ornament, grille=grille, labels=labels, wicker=wicker)
if __name__ == "__main__":
    for name in sys.argv[1:] or ALL:
        ALL[name]()
