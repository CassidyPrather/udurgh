"""What the hall is dressed with: the ceiling under the galleries, the dado, the cupboards in the kitchen, what grows in the tubs, and bread.
Writes Assets/Udurgh/Rooms/Commons/Textures. All of it is arithmetic.

    uv run --with numpy --with pillow --with scipy Art/rooms/Commons/make_textures.py [name ...]
"""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/Commons/Textures"
N = 1024
dice = np.random.default_rng(1927)
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def cloud(h, w, power, low=1, high=9999, stretch=(1, 1)):
    """Noise that repeats. stretch: how many times finer it is across than along."""
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0], np.fft.fftfreq(h, 1 / h) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def keep(name, a, quality=91):
    if a.ndim == 2:
        a = np.dstack([a] * 3)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, quality=quality)
    print(name, a.shape)


def bumps(height, k):
    """A normal map, green up, of a height that repeats. Row 0 is the top of the picture."""
    dx = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def soft(a, s):
    return ndimage.gaussian_filter(a, s, mode="wrap")


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blend(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def raised(mask, w):
    """A shape beaten up out of the sheet: round at its edge, and as high as it is wide up to w pixels."""
    d = ndimage.distance_transform_edt(np.pad(mask, 64, mode="wrap"))[64:-64, 64:-64]
    return np.sin(np.clip(d / w, 0, 1) * math.pi / 2)


def drawn(shapes, h=N, w=N, wrap=True, big=3):
    """A mask of polygons, each a list of (x, y) from 0 to 1, y up. What sticks out at the side comes back at the other."""
    im = Image.new("L", (w * big, h * big))
    d = ImageDraw.Draw(im)
    for s in shapes:
        for off in ((-1, 0, 1) if wrap else (0,)):
            d.polygon([((x + off) * w * big, (1 - y) * h * big) for x, y in s], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255 > .5


def lens(x0, y0, x1, y1, fat, bow=0, n=22):
    """A leaf from one place to another, fat at its widest, bent by bow."""
    dx, dy = x1 - x0, y1 - y0
    long = math.hypot(dx, dy)
    ax, ay = -dy / long, dx / long
    mid = lambda t: (x0 + dx * t + ax * bow * math.sin(math.pi * t), y0 + dy * t + ay * bow * math.sin(math.pi * t))
    wide = lambda t: fat / 2 * math.sin(math.pi * t ** .8) ** .85
    ts = [i / n for i in range(n + 1)]
    return [(mid(t)[0] + ax * wide(t), mid(t)[1] + ay * wide(t)) for t in ts] + [(mid(t)[0] - ax * wide(t), mid(t)[1] - ay * wide(t)) for t in ts[::-1]]


def disc(x, y, r, n=32, r2=None):
    return [(x + math.cos(2 * math.pi * k / n) * r, y + math.sin(2 * math.pi * k / n) * (r2 or r)) for k in range(n)]


def tin():
    """Pressed metal for the undersides of the galleries: plates two feet square, two by two, painted a good many times."""
    y, x = (np.mgrid[0:N, 0:N] + .5) / N * 2
    p, q = (x % 1) * 2 - 1, (y % 1) * 2 - 1
    m, far = np.maximum(abs(p), abs(q)), np.hypot(p, q)
    a = np.arctan2(q, p)
    bead = lambda d, at, w: np.sqrt(np.clip(1 - ((d - at) / w) ** 2, 0, 1))
    h = 1.0 * smooth(.76, .86, m) + .30 * bead(m, .905, .030)
    h += .55 * bead(m, .72, .022)
    # A round in the middle, sixteen petals to it, and a boss.
    h += .60 * bead(far, .60, .030) + .30 * bead(far, .535, .018)
    ray = (a / (2 * math.pi) * 16) % 1 - .5
    wide = .44 * np.sin(np.clip((far - .10) / .42, 0, 1) ** .7 * math.pi) ** .6
    petal = np.sqrt(np.clip(1 - (ray / np.maximum(wide, .02)) ** 2, 0, 1)) * smooth(.12, .20, far) * smooth(.52, .47, far)
    h += .62 * petal
    h += .85 * np.sqrt(np.clip(1 - (far / .13) ** 2, 0, 1))
    # In each corner of the field a fan.
    cx, cy = .70 - abs(p), .70 - abs(q)
    reach, turn = np.hypot(cx, cy), np.arctan2(cy, cx) / (math.pi / 2)
    rib = np.abs(np.sin(turn * math.pi * 3.5)) ** .7
    inside = (m < .70) & (far > .64)
    h += np.where(inside, .42 * rib * smooth(.0, .06, reach) * smooth(.34, .29, reach), 0)
    # Nail heads, where plates lap.
    for k in range(5):
        for u, v in ((p, q), (q, p)):
            h += .26 * np.sqrt(np.clip(1 - (((u - (-.8 + .4 * k)) ** 2 + (abs(v) - .965) ** 2) / .013 ** 2), 0, 1))
    seam = np.minimum(1 - abs(p), 1 - abs(q))
    h -= .34 * np.exp(-(seam / .006) ** 2)
    h = soft(h, 1.6)
    wear = cloud(N, N, 1.7, 2, 60)
    deep = np.clip(soft(h, 9) - h, 0, 1)
    proud = np.clip(h - soft(h, 12), 0, 1)
    tone = .84 - .80 * deep + .16 * proud + .012 * cloud(N, N, .6, 20, 300) + .022 * wear - .16 * np.exp(-(seam / .008) ** 2)
    plate = dice.uniform(-.016, .016, (2, 2))[np.minimum(y.astype(int), 1), np.minimum(x.astype(int), 1)]
    c = blend(np.ones((N, N, 3)) * rgb("#a08e70"), rgb("#fff4de"), np.clip((tone + plate - .42) / .50, 0, 1))
    # Where two plates lap it has been damp once, and it came through the paint.
    rust = smooth(1.2, 3.2, .8 * cloud(N, N, 1.6, 4, 120) + 1.7 * np.exp(-(seam / .016) ** 2))
    c = blend(c, rgb("#b08a5e"), .42 * rust)
    keep("tin_c.jpg", c)
    keep("tin_n.jpg", bumps(h * 9 + .08 * cloud(N, N, .9, 30, 300), .55))


def dado():
    """Pressed linoleum for the foot of the walls, 70 cm high and as much along: ears, or leaves, under arches."""
    y, x = np.mgrid[0:N, 0:N] + .5
    x, y = x / N, 1 - y / N
    h = np.zeros((N, N))
    one = 1 / 3
    shapes, fine, arches, inner = [], [], [], []
    for k in range(3):
        c = one * (k + .5)
        for s in (-1, 1):
            shapes.append(lens(c + s * .010, .300, c + s * .062, .690, .060, -s * .016))
            fine.append(lens(c + s * .020, .345, c + s * .058, .650, .020, -s * .013))
            shapes.append(lens(c + s * .008, .285, c + s * .118, .430, .044, s * .022))
            shapes.append(lens(c + s * .006, .265, c + s * .112, .270, .032, s * .014))
            shapes.append(lens(c + s * .012, .150, c + s * .104, .205, .026, -s * .016))
        shapes.append(lens(c, .115, c, .300, .022))
        shapes.append(lens(c, .330, c, .610, .030))
        shapes.append(disc(c, .276, .021, r2=.021))
        shapes.append(disc(c + one / 2, .705, .017, r2=.024))
        shapes.append(lens(c + one / 2, .625, c + one / 2, .690, .018))
    h += .95 * raised(drawn(shapes), 15) - .45 * raised(drawn(fine), 7)
    # The arches, one inside the other.
    u = (x / one) % 1 - .5
    arch = lambda w, top: np.where(y < top - w * one * 1.25, abs(u) - w, np.hypot(u, (np.maximum(y - (top - w * one * 1.25), 0)) / (one * 1.25)) - w)
    for w, top, high, thick in ((.462, .765, .62, .022), (.405, .738, .34, .010)):
        d = arch(w, top)
        h += high * np.sqrt(np.clip(1 - (d / thick) ** 2, 0, 1)) * (y > .098)
    ground = .055 * np.sin(x * math.pi * 2 * 96) * (arch(.462, .765) > .03) * (y < .78) * (y > .10)
    h += ground
    # Under them a roll, over them a row of beads and a frieze of small suns.
    roll = lambda at, w, k: k * np.sqrt(np.clip(1 - ((y - at) / w) ** 2, 0, 1))
    h += roll(.082, .016, .85) + roll(.034, .010, .4) + roll(.806, .010, .7) + roll(.972, .014, .9)
    b = (x * 36) % 1 - .5
    h += .62 * np.sqrt(np.clip(1 - (b / .40) ** 2 - ((y - .834) * 36 / .40) ** 2, 0, 1))
    v = (x * 9) % 1 - .5
    dx, dy = v / 9, y - .868
    r_, t_ = np.hypot(dx, dy), np.arctan2(dx, dy)
    fan = np.abs(np.cos(t_ * 6)) ** .6 * smooth(.012, .022, r_) * smooth(.080, .070, r_) * (dy > 0) * (abs(t_) < 1.42)
    h += .60 * fan + .75 * np.sqrt(np.clip(1 - (r_ / .014) ** 2, 0, 1)) * (dy > -.004)
    h = soft(h, 1.3)
    grain = cloud(N, N, .8, 24, 400)
    deep = np.clip(soft(h, 8) - h, 0, 1)
    proud = np.clip(h - soft(h, 14), 0, 1)
    tone = .76 - .62 * deep + .26 * proud + .018 * grain + .020 * cloud(N, N, 1.8, 2, 30)
    # Knees, buckets and the edges of trunks: paler rubs on what stands out, more of them low down, and dirt along the foot.
    knocks = smooth(1.05, 2.3, cloud(N, N, 1.25, 5, 200, (1, 2.2)) - .9 * y + .2) * np.clip(proud * 3, .12, 1)
    tone -= .10 * smooth(.16, 0, y)
    c = np.ones((N, N, 3)) * np.clip(tone, 0, 1)[..., None] * np.array([1, .985, .955])
    c = blend(c, np.array([1.0, .94, .80]), .60 * knocks)
    keep("dado_c.jpg", c)
    keep("dado_n.jpg", bumps(h * 8 + .12 * grain, .50))


def bark():
    """A fig's: grey and smooth, with rings where leaves were and rows of pores."""
    y, x = (np.mgrid[0:N, 0:N] + .5) / N
    w = .010 * cloud(N, N, 2.2, 1, 6)
    skin = cloud(N, N, 1.1, 4, 300, (.35, 1.6))
    h = .30 * skin + .22 * cloud(N, N, .7, 40, 400, (.5, 1.4))
    tone = .47 + .034 * cloud(N, N, 1.6, 2, 14) + .034 * skin
    for k in range(9):
        at = (k + dice.uniform(.2, .8)) / 9
        d = ((y + w * 1.4 - at + .5) % 1) - .5
        lip = np.exp(-(d / .0042) ** 2)
        some = smooth(-.6, .5, cloud(N, N, 2.4, 1, 4))
        h += 1.5 * lip * some - .7 * np.exp(-((d + .010) / .004) ** 2) * some
        tone += (-.12 * np.exp(-((d + .008) / .006) ** 2) + .05 * lip) * some
    pores = np.zeros((N, N))
    for k in range(560):
        px, py, rx, ry = dice.uniform(0, 1), dice.uniform(0, 1), dice.uniform(.004, .011), dice.uniform(.0014, .0026)
        d = np.clip(1 - (((x - px + .5) % 1 - .5) / rx) ** 2 - (((y - py + .5) % 1 - .5) / ry) ** 2, 0, 1)
        pores = np.maximum(pores, np.sqrt(d))
    crack = smooth(1.45, 2.3, cloud(N, N, 1.1, 5, 220, (.40, 3.4)))
    h += .85 * pores - 1.3 * crack
    tone += .12 * pores - .16 * crack
    c = np.dstack([tone * 1.05, tone * .96, tone * .83])
    lichen = smooth(1.1, 2.1, cloud(N, N, 1.5, 3, 200))
    c = blend(c, rgb("#9aa286"), .38 * lichen)
    keep("figbark_c.jpg", c)
    keep("figbark_n.jpg", bumps(h * 1.5, .55))


def leaves():
    """Six kinds of leaf on one sheet. Every one is laid out flat: s runs from one margin (-1) to the other (1) and v from the
    stalk to the tip, whatever shape it has, because the shape is in the mesh. Only the ivy is drawn as it lies."""
    C, H = np.zeros((N, N, 3)), np.zeros((N, N))

    def put(x0, y0, w, h, c, high):
        """x0 and y0: the lower left corner, from 0 to 1."""
        top = N - round((y0 + h) * N)
        C[top:top + c.shape[0], round(x0 * N):round(x0 * N) + c.shape[1]] = np.clip(c, 0, 1)
        H[top:top + c.shape[0], round(x0 * N):round(x0 * N) + c.shape[1]] = high

    def space(w, h):
        y, x = np.mgrid[0:h, 0:w] + .5
        return x / w * 2 - 1, 1 - y / h
    line = lambda d, w: np.exp(-(d / w) ** 2)

    # Ficus lyrata. Five or six strong veins to a side, sunk, and the leaf quilted between them.
    n = 512
    s, v = space(n, n)
    a = abs(s)
    side = np.where(s > 0, .018, 0)
    vein, quilt = np.zeros((n, n)), np.ones((n, n))
    for v0, up in ((.035, -.02), (.055, .10), (.17, .16), (.30, .17), (.44, .17), (.57, .16), (.69, .14), (.80, .11), (.89, .07)):
        d = v - (v0 + side + up * a ** 1.25)
        t = line(d, .0085 * (1.15 - .75 * a)) * (a < .97)
        vein = np.maximum(vein, t)
        quilt = np.minimum(quilt, np.clip(abs(d) / .055, 0, 1))
    net = np.clip(abs(cloud(n, n, .9, 14, 60)) / .55, 0, 1)
    mid = line(s, .028 * (1.25 - .85 * v))
    tone = .5 + .10 * cloud(n, n, 1.9, 1, 8) + .16 * quilt - .10 * (1 - net) * (1 - vein)
    c = blend(blend(np.ones((n, n, 3)) * rgb("#28501f"), rgb("#5d8f36"), np.clip(tone, 0, 1)), rgb("#a3b566"), np.clip(vein * .62 + .06 * (1 - net), 0, 1))
    c = blend(c, rgb("#c2c886"), np.clip(mid * .95, 0, 1))
    c = blend(c, rgb("#7d8f45"), .7 * smooth(.965, .995, a))
    for k in range(26):         # a leaf that has hung in a hall for a year has a few brown specks
        sx, vy, q = dice.uniform(-.95, .95), dice.uniform(.05, .95), dice.uniform(.006, .016)
        c = blend(c, rgb("#5f4a22"), .55 * np.exp(-(((s - sx) / (q * 2)) ** 2 + ((v - vy) / q) ** 2)))
    put(0, .5, .5, .5, c, 1.5 * np.sin(quilt * math.pi / 2) - 1.2 * vein - 1.7 * mid + .22 * net)

    # Ficus elastica: thick, nearly black, a hundred fine veins that run straight out.
    mid = line(s, .030 * (1.2 - .7 * v))
    d = (v - .20 * a) * 34
    fine = (.5 + .5 * np.cos(d * 2 * math.pi)) ** 5
    some = np.clip(.5 + .5 * cloud(n, n, 1.6, 2, 24, (.4, 2)), 0, 1)
    c = blend(np.ones((n, n, 3)) * rgb("#1b3a22"), rgb("#3a6c3b"), np.clip(.42 + .12 * cloud(n, n, 1.9, 1, 7) + .16 * v, 0, 1))
    c = blend(c, rgb("#56783f"), .34 * fine * some * smooth(1, .9, a))
    c = blend(c, rgb("#a9a45c"), .85 * mid)
    c = blend(c, rgb("#7c3a2a"), .5 * mid * smooth(.35, 0, v))
    c = blend(c, rgb("#6d8145"), .55 * smooth(.955, .99, a))
    put(.5, .5, .5, .5, c, -1.1 * mid - .16 * fine * some)

    # Dracaena trifasciata: grey bands that waver across it, and yellow edges.
    w = 256
    s, v = space(w, n)
    a = abs(s)
    wob = .016 * cloud(n, w, 1.3, 2, 60, (1, .6)) + .010 * np.sin(s * 5)
    band = np.clip(.5 + .75 * np.sin((v * 1.0 + wob) * 2 * math.pi * 17 + 1.7 * np.sin(v * 23)), 0, 1)
    band *= np.clip(.75 + .4 * cloud(n, w, 1.0, 3, 90, (.5, 3)), 0, 1)
    c = blend(np.ones((n, w, 3)) * rgb("#243f2b"), rgb("#869a80"), band * .80)
    c = blend(c, rgb("#c4b75c"), smooth(.76, .83, a + .02 * cloud(n, w, 1.2, 2, 40, (.3, 3))))
    c = blend(c, rgb("#8d7f3c"), .6 * smooth(.95, 1, a))
    put(0, 0, .25, .5, c, .14 * cloud(n, w, .8, 6, 100, (3, .3)))

    # One leaflet of a palm: a keel, and ribs along it.
    s, v = space(w, n)
    rib = .5 + .5 * np.cos(s * math.pi * 11)
    c = blend(np.ones((n, w, 3)) * rgb("#2a5427"), rgb("#5b8638"), np.clip(.35 + .22 * rib + .10 * cloud(n, w, 1.6, 1, 20, (4, .4)) + .15 * v, 0, 1))
    c = blend(c, rgb("#a9b765"), .75 * line(s, .07))
    c = blend(c, rgb("#a8905a"), .7 * smooth(.90, 1, v + .02 * cloud(n, w, 1, 2, 30)))
    put(.25, 0, .25, .5, c, .35 * rib - 1.0 * line(s, .08))

    # Hedera helix, as it lies: pale veins from the stalk to each of five points. Its mesh is cut to IVY in Commons.py.
    w = 256
    s, v = space(w, w)
    tips = ((0, .97), (.78, .62), (-.78, .62), (.70, .10), (-.70, .10))
    d = np.full((w, w), 9.0)
    for tx, ty in tips:
        ox, oy, dx, dy = 0, .20, tx, ty - .20
        t = np.clip((s * dx + (v - .20) * 2 * dy * 2) / (dx * dx + 4 * dy * dy), 0, 1)
        dist = np.hypot(s - dx * t, 2 * (v - .20 - dy * t))
        d = np.minimum(d, dist / (1.15 - .8 * t))
        for q in (.35, .6):
            for way in (-1, 1):
                bx, by = dx * q, .20 + dy * q
                ex, ey = bx + .26 * (dx * .75 - way * dy * 1.4), by + .26 * (dy * .75 + way * dx * .35)
                gx, gy = ex - bx, 2 * (ey - by)
                t = np.clip(((s - bx) * gx + 2 * (v - by) * gy) / (gx * gx + gy * gy), 0, 1)
                d = np.minimum(d, np.hypot(s - bx - gx * t, 2 * (v - by) - gy * t) * 2.2)
    pale = line(d, .034)
    c = blend(np.ones((w, w, 3)) * rgb("#2b5a2b"), rgb("#639040"), np.clip(.45 + .16 * cloud(w, w, 1.7, 1, 12), 0, 1))
    c = blend(c, rgb("#b4c690"), .72 * pale)
    put(.5, .25, .25, .25, c, 1.0 * np.clip(d / .16, 0, 1) - .5 * pale)

    # A petal, white, for the mesh to colour. Lines run up it from the eye.
    c = np.ones((w, w, 3)) * (.93 + .03 * cloud(w, w, 1.5, 1, 16))[..., None]
    streak = (.5 + .5 * np.cos(s * math.pi * 7)) ** 4 * smooth(.8, .1, v)
    c = c * (1 - .20 * streak - .16 * smooth(.30, 0, v))[..., None]
    put(.75, .25, .25, .25, c, -.3 * streak + .4 * (1 - s * s))

    # What stalks are made of: pale and streaked, for the mesh to colour.
    c = np.ones((w, 512, 3)) * np.clip(.86 + .06 * cloud(w, 512, 1.2, 2, 90, (3, .5)), 0, 1)[..., None]
    put(.5, 0, .5, .25, c, .1 * cloud(w, 512, .9, 4, 90, (3, .5)))
    keep("hallleaf_c.jpg", C, 93)
    keep("hallleaf_n.jpg", bumps(soft(H, .8), 1.1))


def paint():
    """Fronts of kitchen cupboards, whole: two doors over a third that is narrower, and four drawers. Brushed on by hand, over cream,
    over whatever was there before, and rubbed through wherever a hand or a knee goes."""
    C, H = np.zeros((N, N, 3)), np.zeros((N, N))
    green, cream, wood = rgb("#235c4b"), rgb("#cbbf9f"), rgb("#8a6238")

    def front(x0, y0, w, h, rx, ry, seed, knob, runs):
        """rx, ry: how much of it a stile and a rail are. knob: where hands go, or None."""
        y, x = np.mgrid[0:h, 0:w] + .5
        x, y = x / w, 1 - y / h
        ex, ey = np.minimum(x, 1 - x), np.minimum(y, 1 - y)
        stile = ex < rx
        rail = ~stile & (ey < ry)
        up, along = cloud(h, w, .75, 3, 300, (.22, 4)), cloud(h, w, .75, 3, 300, (4, .22))
        brush = np.where(rail, along, up)
        c = np.ones((h, w, 3)) * green
        tone = 1 + .055 * brush + .05 * cloud(h, w, 2, 1, 5)
        field = (ex > rx + .012) & (ey > ry + .014)
        # Grey in the corners of the panel, and where the stiles meet the rails a hair of a crack.
        dx, dy = (ex - rx) * w, (ey - ry) * h
        deep = np.exp(-np.maximum(np.minimum(dx, dy), 0) / 7) * (dx > 0) * (dy > 0)
        tone = tone * (1 - .42 * deep) * np.where(field, .965, 1)
        joint = np.exp(-((ex - rx) * w / 1.3) ** 2) * (ey < ry) * np.clip(.55 + .6 * cloud(h, w, 1.4, 2, 30), 0, 1)
        tone = tone * (1 - .45 * joint)
        c = c * tone[..., None]
        # How far it is rubbed: edges first, the lower ones more, and round the knob.
        edge = np.minimum(ex * w, ey * h)
        big = cloud(h, w, 1.9, 1, 9)
        rub = 1.20 * np.exp(-edge / 3.2) + .75 * np.exp(-edge / 15) * (.30 + .75 * (1 - y))
        inner = np.exp(-np.abs(np.where((dx > -14) & (dy > -14), np.minimum(np.abs(dx), np.abs(dy)), 99)) / 3.0)
        rub += .30 * inner
        if knob:
            far = np.hypot((x - knob[0]) * w, (y - knob[1]) * h)
            rub += .62 * np.exp(-(far / 46) ** 2)
        rough = cloud(h, w, 1.15, 3, 260)
        first = smooth(1.40, 1.62, rub + .27 * rough + .34 * big)
        second = smooth(1.92, 2.12, rub + .27 * rough + .34 * big)
        c = blend(c, cream * (1 + .05 * brush[..., None]), first)
        c = blend(c, wood * (1 + .16 * brush[..., None]), second)
        high = .24 * brush - .9 * joint - .9 * first - .5 * second
        if knob:            # grease
            c = c * (1 - .16 * np.exp(-(far / 70) ** 2) * np.clip(1 + .5 * big, 0, 2))[..., None]
        for rx_, ry_, long in runs:         # paint that ran and was let
            d = np.hypot((x - rx_) * w / 2.3, np.where(y > ry_, (y - ry_) * h, np.where(y < ry_ - long, (ry_ - long - y) * h, 0)) / 3.0)
            high += 1.2 * np.exp(-d ** 2)
            c = c * (1 + .13 * np.exp(-d ** 2))[..., None]
        top = N - round((y0) * N) - h
        C[top:top + h, round(x0 * N):round(x0 * N) + w] = np.clip(c, 0, 1)
        H[top:top + h, round(x0 * N):round(x0 * N) + w] = high
    front(0, .5, 512, 512, .108, .119, 1, (.075, .88), ((.30, .86, .05), (.78, .30, .07)))
    front(.5, .5, 512, 512, .108, .119, 2, (.925, .88), ((.62, .84, .035),))
    front(0, 0, 512, 512, .178, .120, 3, (.90, .87), ((.40, .80, .06),))
    for k in range(4):
        front(.5, .125 * k, 512, 128, .02, .06, 4 + k, (.5, .55), ())
    keep("cupboard_c.jpg", C, 93)
    keep("cupboard_n.jpg", bumps(soft(H, .7), .55))


def lounge():
    """The rugs in the four corners: hares and suns by turns in a lattice, cut a little higher than the ground, in one colour of wool."""
    y, x = np.mgrid[0:N, 0:N] + .5
    x, y = x / N, 1 - y / N
    at = lambda px, py, shapes, k=1.0: [[(px + a * k, py + b * k) for a, b in s] for s in shapes]
    hare = [lens(-.150, -.012, .120, .030, .125, .012), disc(.126, .050, .038, r2=.032), lens(.114, .068, .024, .140, .034, -.006), lens(.126, .074, .064, .162, .030, -.006),
            lens(.075, -.012, .205, -.052, .034, .010), lens(.060, -.030, .165, -.088, .030, .008), lens(-.085, .002, -.215, -.070, .060, -.020), lens(-.150, -.036, -.262, -.082, .028, .006), disc(-.158, .026, .021)]
    rays = [lens(math.cos(a) * .078, math.sin(a) * .078, math.cos(a) * (.205 if k % 2 else .160), math.sin(a) * (.205 if k % 2 else .160), .026) for k, a in ((k, math.pi * k / 8) for k in range(16))]
    high = drawn(at(.5, .5, hare) + [q for px in (0, 1) for py in (0, 1) for q in at(px, py, rays + [disc(0, 0, .052)])], wrap=False)
    a, b = (x + y) % 1 - .5, (x - y) % 1 - .5         # between the hares and the suns, which sit on the corners
    lines = np.minimum(np.abs(a), np.abs(b))
    line = (lines < .011) | ((lines > .030) & (lines < .037))
    up = raised(high, 9)
    pile = .55 * cloud(N, N, .15, 60, 512) + .45 * cloud(N, N, .7, 8, 200)
    trod = cloud(N, N, 1.9, 1, 7)
    tone = .72 + .22 * smooth(0, .5, up) + .16 * line + .030 * pile + .022 * trod
    edge = np.clip(soft(high.astype(np.float32), 4) * (1 - high) * 2.2, 0, 1)
    tone = tone * (1 - .28 * edge)
    keep("lounge_c.jpg", np.ones((N, N, 3)) * np.clip(tone, 0, 1)[..., None] * np.array([1, .992, .975]))
    keep("lounge_n.jpg", bumps(soft(6.0 * up + 2.4 * line.astype(np.float32), 1.5) + 1.1 * pile, .32))


def hammer_sign():
    """Over the box with the hammer in it, on the second gallery. Rita's words."""
    from PIL import ImageDraw, ImageFont
    w, h = 1024, 400
    im = Image.new("RGB", (w, h), "#f3ead6")
    d = ImageDraw.Draw(im)

    def font(size, weight="Bold SemiCondensed"):
        f = ImageFont.truetype("bahnschrift.ttf", size)
        f.set_variation_by_name(weight)
        return f

    def line(text, y, wide, colour, most):
        size = next(s for s in range(most, 10, -1) if d.textlength(text, font=font(s)) <= wide)
        d.text((w / 2, y), text, font=font(size), fill=colour, anchor="mm")
    d.rounded_rectangle((14, 14, w - 15, h - 15), 30, outline="#a8281f", width=9)
    d.rounded_rectangle((14, 14, w - 15, 186), 30, fill="#a8281f")
    d.rectangle((14, 150, w - 15, 186), fill="#a8281f")
    line("WINDOW BREAKING HAMMER", 103, 900, "#fbf3e0", 96)
    line("BREAK GLASS", 250, 900, "#221c1a", 92)
    line("IN CASE OF EMERGENCY", 334, 900, "#221c1a", 62)
    keep("hammer_sign_x.jpg", np.asarray(im, np.float32) / 255, 93)


def bakery():
    """Four things out of one oven, each to be dyed where it is used. Above: the crust of a croissant, u along it and v from under it to its
    top, in layers thin enough to flake. Below left: the crust of a loaf laid the same way. Right: crumb, and over that a plain white corner."""
    y, x = (np.mgrid[0:N, 0:N] + .5) / N
    y = 1 - y
    # Layers run round the roll; every so often one has lifted and thrown a shadow.
    lines = cloud(N, N, .35, 30, 150, (1, 14)) + .6 * cloud(N, N, .9, 8, 40, (1, 9))
    lifted = smooth(1.15, 1.9, cloud(N, N, .7, 14, 70, (1, 7)))
    glaze = cloud(N, N, 1.5, 3, 40)
    flaky_h = soft(1.1 * lines + 2.6 * lifted, .8)
    flaky = .84 + .050 * lines + .10 * lifted - .20 * np.clip(np.roll(lifted, 4, 1) - lifted, 0, 1) + .040 * glaze
    flaky_c = blend(np.ones((N, N, 3)) * flaky[..., None], flaky[..., None] * rgb("#c98a52"), smooth(.2, 1.9, glaze) * .55)
    # The loaf: blistered where it was wettest, crazed as it cooled, and with some of the flour still on it.
    blister = smooth(1.3, 2.3, cloud(N, N, .8, 24, 90))
    fine = cloud(N, N, .5, 60, 420)
    craze = 1 - smooth(.0, .16, np.abs(cloud(N, N, 1.0, 10, 60)))
    craze *= smooth(-.1, 1.2, cloud(N, N, 1.6, 2, 20))
    patch = cloud(N, N, 1.7, 3, 40)
    flour = smooth(.5, 2.0, .8 * cloud(N, N, 1.4, 3, 40) + .75 * cloud(N, N, .2, 80, 500)) * smooth(.24, .36, y)
    loaf = .84 + .030 * fine + .060 * patch + .11 * blister - .24 * craze
    loaf_c = blend(np.ones((N, N, 3)) * loaf[..., None], loaf[..., None] * rgb("#b8763e"), smooth(.1, 1.8, patch) * .6)
    loaf_c = blend(loaf_c, np.array([1.0, .98, .94]), .42 * flour)
    loaf_h = 2.2 * blister - 1.8 * craze + .35 * fine
    # Crumb: holes of every size, each with a bright thin wall.
    big, small = cloud(N, N, .9, 22, 60), cloud(N, N, .7, 60, 200)
    hole = np.clip(smooth(.75, 1.5, big) + .75 * smooth(.9, 1.6, small), 0, 1)
    crumb_c = (.93 + .03 * fine - .40 * hole)[..., None] * blend(np.ones((N, N, 3)), rgb("#e0b67c"), hole * .8)
    crumb_h = -3.2 * hole + .4 * fine
    c, h = flaky_c, flaky_h
    low, right = y < .475, x > .805
    c = np.where((low & ~right)[..., None], loaf_c, c)
    h = np.where(low & ~right, loaf_h, h)
    c = np.where((low & right & (y < .215))[..., None], crumb_c, c)
    h = np.where(low & right & (y < .215), crumb_h, h)
    plain = low & right & (y >= .215)
    c, h = np.where(plain[..., None], 1.0, c), np.where(plain, 0, h)
    n = bumps(soft(h, .7), .42)
    n[plain] = (.5, .5, 1)
    keep("bakery_c.jpg", c, 93)
    keep("bakery_n.jpg", n, 93)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("tin", "dado", "bark", "leaves", "paint", "lounge", "hammer_sign", "bakery"):
        globals()[name]()
