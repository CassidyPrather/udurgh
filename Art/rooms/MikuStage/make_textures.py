"""What the club is painted, papered and padded with. Writes Assets/Udurgh/Rooms/MikuStage/Textures.

    uv run --with numpy --with pillow Art/rooms/MikuStage/make_textures.py [name ...]

All of it is arithmetic: nothing here is anybody else's.
"""
import math
import pathlib
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import desk

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/MikuStage/Textures"
dice = np.random.default_rng(39)
luck = random.Random(39)
TEAL, PINK = (57, 197, 187), (216, 50, 120)


def cloud(h, w, power, low=1, high=9999, stretch=(1, 1)):
    """Noise that repeats. stretch: how many times finer it is across than along."""
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) / stretch[0], np.fft.fftfreq(h, 1 / h) / stretch[1])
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


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def over(ground, colour, f):
    return ground * (1 - f[..., None]) + np.array(colour) * f[..., None]


def strokes(n, count, long, bend, wide, soft=.6, seed=1, lean=None):
    """Scuffs: short arcs that go round the edges of the picture, some fainter than others."""
    own, k = random.Random(seed), 2
    im = Image.new("L", (n * k, n * k))
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = own.uniform(0, n), own.uniform(0, n)
        a = own.uniform(0, 2 * math.pi) if lean is None else own.gauss(lean, .5)
        ln, w, turn = own.uniform(*long), own.uniform(*wide), own.uniform(-bend, bend)
        pts, q = [], [x, y]
        for i in range(9):
            pts.append(tuple(q))
            q = [q[0] + math.cos(a) * ln / 8, q[1] + math.sin(a) * ln / 8]
            a += turn / 8
        tone = int(own.uniform(70, 255))
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if any(-20 < p[0] + ox < n + 20 and -20 < p[1] + oy < n + 20 for p in pts):
                    d.line([((p[0] + ox) * k, (p[1] + oy) * k) for p in pts], fill=tone, width=max(1, round(w * k)))
    im = im.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(soft))
    return np.asarray(im, np.float32) / 255


def floor():
    """Boards that were a dance hall's, then a warehouse's, then painted black twice: 2.8 m, twenty boards across."""
    n, across = 1024, 20
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    b = np.floor(x * across).astype(int) % across
    t = (x * across) % 1
    ends = dice.uniform(0, 1, across)
    along = (y - ends[b]) % 1
    half = (along > .5 + .12 * np.sin(b * 2.4)).astype(int)
    split = np.minimum(np.minimum(along, 1 - along), np.abs(along - .5 - .12 * np.sin(b * 2.4))) * n
    side = np.minimum(t, 1 - t) * n / across
    gap = np.maximum(1 - ramp(side, .7, 2.6), 1 - ramp(split, .7, 2.4))
    each = dice.normal(0, 1, (across, 2))[b, half]
    grain = cloud(n, n, .9, 3, 500, (14, 1))
    fine = cloud(n, n, .5, 20, 500, (6, 1))
    low, mid = cloud(n, n, 1.9, 1, 14), cloud(n, n, 1.2, 6, 90, (1.6, 1))
    paint = .175 + .012 * each + .012 * low + .010 * fine
    a = np.dstack([paint * .90, paint * 1.00, paint * 1.12])
    worn = low * .55 + mid * .55 + grain * .42 + each * .30 + 1.1 * np.exp(-side / 2.2)
    older = ramp(worn, .95, 1.65)
    wood = ramp(worn, 1.95, 2.7)
    a = over(a, (.255, .300, .305), older * .62)
    tone = .40 + .05 * grain + .03 * each
    a = a * (1 - .8 * wood[..., None]) + np.dstack([tone, tone * .80, tone * .60]) * .8 * wood[..., None]
    pale, black = strokes(n, 150, (14, 90), 1.2, (1.0, 2.6), .7, 5), strokes(n, 60, (20, 80), .8, (2, 5), 1.1, 6)
    a = over(a, (.42, .45, .46), pale * .40)
    a = over(a, (.05, .055, .06), black * .55)
    # Spills that dried, darker at the rim, and gum.
    im = Image.new("L", (n, n))
    d = ImageDraw.Draw(im)
    for _ in range(26):
        cx, cy, rad = luck.uniform(60, n - 60), luck.uniform(60, n - 60), luck.uniform(2.5, 5)
        d.ellipse((cx - rad, cy - rad * .8, cx + rad, cy + rad * .8), fill=255)
    gum = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255
    spill = ramp(cloud(n, n, 2.4, 2, 24), 1.25, 1.33)
    rim = spill * (1 - ramp(cloud(n, n, 0, 1, 1) * 0 + np.asarray(Image.fromarray((spill * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255, .55, .95))
    a = a * (1 - .16 * spill - .20 * rim)[..., None]
    a = over(a, (.10, .10, .105), gum * .8)
    a = a * (1 - .80 * gap[..., None])
    nails = np.zeros((n, n))
    for i in range(across):
        for where in (ends[i], (ends[i] + .5 + .12 * math.sin(i * 2.4)) % 1):
            for s in (-1, 1):
                for u in (.28, .72):
                    px, py = (i + u) / across * n, (where * n + s * 9) % n
                    nails = np.maximum(nails, 1 - ramp(np.hypot(x * n - px, y * n - py), 1.2, 2.4))
    a = a * (1 - .45 * nails[..., None])
    keep("club_floor_c.jpg", a, 92)
    cup = -((t - .5) * 2) ** 2
    high = 1.3 * cup * (each * .3 + .7) - 5.5 * gap + .34 * grain + .16 * fine - .7 * older - .5 * wood + .8 * gum - 1.0 * nails + each * .4
    keep("club_floor_n.jpg", bumps(high, .30))


def brick():
    """Bricks of 215 by 65 in half bond, painted over so often that the joints are filling up: 1.8 m each way."""
    n, across, up = 1024, 8, 24
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    wob = cloud(n, n, 1.6, 2, 30) * .010
    row = np.floor(y * up + wob * 2)
    u = x * across + .5 * (row % 2) + wob
    col = np.floor(u) % across
    fx, fy = np.abs((u % 1) - .5) * 225, np.abs(((y * up + wob * 2) % 1) - .5) * 75  # millimetres from the middle
    r = 7
    d = np.hypot(np.maximum(fx - (107.5 - r), 0), np.maximum(fy - (32.5 - r), 0)) - r
    rough, fine = cloud(n, n, 1.3, 8, 200), cloud(n, n, .5, 60, 512)
    face = 1 - ramp(d + rough * .9, -3.5, 3.0)
    key = (row.astype(int) % up) * across + col.astype(int)
    each, tip, tilt = (dice.normal(0, 1, up * across)[key] for _ in range(3))
    high = face * (1 + .10 * each + .07 * tilt * ((u % 1) - .5) * 2 + .05 * tip * ((y * up) % 1 - .5) * 2) + .040 * rough + .022 * fine
    runs = cloud(n, n, 1.2, 2, 90, (7, 1))
    tone = .80 + .024 * each + .022 * cloud(n, n, 1.7, 1, 12) + .012 * runs + .014 * fine
    # It is all one coat of paint, joints and all. They are only darker where the brick above keeps the light off them, and
    # there is a pale line along the top of each brick, where dust lies and the paint has rubbed.
    joint = 1 - ramp(face, .1, .9)
    shade_ = np.zeros((n, n))
    for k in range(1, 9):
        shade_ += np.roll(face, k, 0) / 8
    tone *= 1 - joint * (.05 + .30 * np.clip(shade_, 0, 1) ** 1.5 + .05 * cloud(n, n, 1.4, 2, 40))
    lit = np.clip(face - np.roll(face, 3, 0), 0, 1)
    tone += .10 * lit * (.6 + .4 * ramp(cloud(n, n, 1.2, 4, 80), -.5, 1.2))
    full = ramp(cloud(n, n, 1.5, 2, 24), .7, 1.5) * joint  # joints that the paint has filled
    tone += .09 * full
    soot = ramp(cloud(n, n, 1.8, 1, 10), .3, 2.2)
    tone *= 1 - .10 * soot
    a = np.dstack([tone, tone, tone])
    # Where something has been knocked against it: the coat before, and in a few places the brick.
    hurt = cloud(n, n, 1.0, 5, 160) * .7 + cloud(n, n, 1.9, 1, 9) * .55 + .45 * (face - .5)
    chip, deep = ramp(hurt, 2.05, 2.22), ramp(hurt, 2.55, 2.75)
    a = over(a, (1.0, .98, .92), chip * .75)
    a = over(a, (1.0, .62, .46), deep * .85)
    keep("hall_brick_c.jpg", a)
    keep("hall_brick_n.jpg", bumps(high * 6.5 - chip * .55 - deep * .7, .52))


def warnex():
    """The rough black paint that loudspeakers and cases wear, and what vans do to it: half a metre."""
    n = 1024
    spots = ramp(cloud(n, n, .55, 40, 190), -.2, 1.5)
    tone = .150 + .030 * spots + .010 * cloud(n, n, 1.8, 1, 10)
    a = np.dstack([tone * .95, tone, tone * 1.07])
    thin, rub = strokes(n, 60, (20, 210), .5, (.8, 1.7), .5, 11), strokes(n, 26, (20, 90), .7, (4, 13), 3.2, 12)
    a = over(a, (.40, .42, .44), np.clip(thin * .55, 0, 1))
    a = over(a, (.27, .29, .31), rub * .38 * (.45 + .55 * spots))
    chips = ramp(cloud(n, n, .9, 14, 180) * .8 + cloud(n, n, 1.8, 1, 8) * .5, 2.5, 2.65)
    a = over(a, (.52, .43, .31), chips * .85)
    keep("warnex_c.jpg", a, 92)
    keep("warnex_n.jpg", bumps(spots * 2.4 - thin * .5 - chips * 1.6, .42))


def foam():
    """One tile of wedge foam, 60 cm, six wedges."""
    n, k = 512, 6
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    t = np.abs(((y * k) % 1) - .5) * 2  # 0 on the ridge, 1 in the valley
    high = 1 - np.sqrt(t * t + .012)
    skin = cloud(n, n, .3, 30, 256)
    tone = .34 + .54 * np.clip(high, 0, 1) ** .7 + .045 * skin + .03 * cloud(n, n, 1.8, 1, 8)  # the wedges are really there: this is only how far down the light gets
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) * n
    tone *= .35 + .65 * ramp(edge, .5, 5)
    keep("wedge_foam_c.jpg", tone)
    keep("wedge_foam_n.jpg", bumps(skin * .8, .5))


def weave():
    """What is stretched over the front of an amplifier: black yarn with a pale one now and then, 9 cm of it."""
    n, k = 512, 30
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * k
    over_ = (np.floor(x) + np.floor(y)) % 2
    round_ = lambda q: 1 - np.abs((q % 1) - .5) * 1.7
    high = np.where(over_ == 0, round_(y) * (.6 + .4 * round_(x)), round_(x) * (.6 + .4 * round_(y)))
    pale = (dice.random((k, k)) < .085)[np.floor(y).astype(int), np.floor(x).astype(int)]
    each = dice.normal(0, 1, (k, k))[np.floor(y).astype(int), np.floor(x).astype(int)]
    tone = (.10 + .10 * high + .010 * each) + pale * (.15 * high)
    keep("amp_cloth_c.jpg", np.dstack([tone * .96, tone, tone * 1.02]))
    keep("amp_cloth_n.jpg", bumps(high * 3.2, .5))


def perf():
    """Punched steel: 5 mm holes at 8 mm, in a hexagon. 8 across is 64 mm."""
    n, k = 512, 8
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * k
    far = np.full((n, n), 9.0)
    rows = 8
    v = y / k * rows
    for dr in (-1, 0, 1):
        row = np.floor(v) + dr
        cx = np.floor(x - .5 * (row % 2)) + .5 + .5 * (row % 2)
        far = np.minimum(far, np.hypot(x - cx, (v - row - .5) * k / rows))
        far = np.minimum(far, np.hypot(x - cx - 1, (v - row - .5) * k / rows))
    hole = 1 - ramp(far, .295, .345)
    tone = .30 * (1 - hole) + .035 * hole + .015 * cloud(n, n, 1.2, 1, 60) * (1 - hole)
    keep("punched_c.jpg", np.dstack([tone * .95, tone, tone * 1.06]))
    keep("punched_n.jpg", bumps(ramp(far, .27, .42) * 7, .5))


def deck():
    """Two sheets of birch ply, 2.44 by 1.22, painted black by whoever was there, and danced on."""
    n = 1024
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    row = (y > .5).astype(int)
    u = (x + .37 * row) % 1
    seam = np.minimum(np.minimum(np.abs(y - .5), np.minimum(y, 1 - y)), np.minimum(u, 1 - u)) * n
    gap = 1 - ramp(seam, .6, 2.2)
    roll = cloud(n, n, .8, 4, 300, (1, 7))
    fine, low = cloud(n, n, .5, 40, 512), cloud(n, n, 1.9, 1, 10)
    tone = .118 + .007 * roll + .006 * fine + .010 * low + .010 * (row - .5)
    a = np.dstack([tone * .92, tone, tone * 1.13])
    dust = ramp(low * .7 + cloud(n, n, 1.1, 5, 120) * .6, .3, 2.3)
    a = over(a, (.27, .30, .32), dust * .42)
    pale, heel = strokes(n, 210, (12, 120), 1.4, (.9, 2.2), .6, 21), strokes(n, 34, (30, 120), .9, (3, 8), 1.6, 22)
    a = over(a, (.40, .43, .45), pale * .42)
    a = over(a, (.045, .05, .055), heel * .6)
    worn = ramp(cloud(n, n, 1.1, 6, 220, (2.5, 1)) * .8 + low * .5 + .9 * np.exp(-seam / 5), 1.9, 2.25)
    a = over(a, (.40, .31, .22), worn * .75)
    screws = np.zeros((n, n))
    for i in range(7):
        for v in (.018, .25, .482):
            for k in (0, 1):
                px, py = ((i + .5) / 7 - .37 * k) % 1 * n, (v + .5 * k) * n
                screws = np.maximum(screws, 1 - ramp(np.hypot(x * n - px, y * n - py), 1.8, 3.0))
    a = a * (1 - .55 * screws[..., None]) * (1 - .8 * gap[..., None])
    keep("stage_ply_c.jpg", a, 92)
    keep("stage_ply_n.jpg", bumps(.55 * roll + .35 * fine - 5 * gap - 2.2 * screws - .8 * worn + .3 * pale, .22))


def metal():
    """A cymbal, face on: turned in rings, hammered, and handled round the edge. And a drum skin that has been hit."""
    n = 1024
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    line = cloud(4, 4096, .35, 12, 1500)[0]
    at = np.clip(r, 0, .9999) * 4095
    rings = line[at.astype(int)] * .5 + line[np.minimum(at.astype(int) + 1, 4095)] * .5
    dents = np.zeros((n, n))
    for i in range(170):
        rad, turn = .27 + .68 * (i / 170) ** .6, i * 2.39996
        dents = np.maximum(dents, 1 - ramp(np.hypot(x - rad * math.cos(turn), y - rad * math.sin(turn)), .010, .040))
    hands = ramp(cloud(n, n, 1.5, 3, 60), .4, 1.9) * ramp(r, .6, .95)
    # Light goes round a turned thing in two pairs of wedges. The probe gives some of it; this is the rest.
    sheen = .5 + .5 * np.cos(2 * a + .7)
    tone = .80 + .045 * rings + .10 * sheen - .05 * dents - .17 * hands + .02 * cloud(n, n, 1.7, 1, 12)
    im = np.dstack([tone, tone * (.985 - .03 * hands), tone * (.95 - .07 * hands)])
    small = lambda q: np.asarray(Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS), np.float32) / 255
    keep("cymbal_x_c.jpg", small(im), 92)
    keep("cymbal_x_n.jpg", small(bumps(rings * .8 - dents * 7, .16)))
    hit = np.exp(-((x + .06) ** 2 + (y - .04) ** 2) / .085) * (.55 + .45 * ramp(cloud(n, n, .9, 8, 200), -.6, 1.6))
    marks = strokes(n, 170, (12, 46), .25, (2, 5), 1.0, 31, .9) * np.exp(-(x * x + y * y) / .16)
    tone = .93 + .012 * cloud(n, n, .6, 30, 512) - .25 * hit - .26 * marks
    tone *= 1 - .30 * ramp(r, .93, .985)
    keep("drum_skin_x_c.jpg", small(np.dstack([tone, tone * 1.005, tone * .995])), 92)


def tile():
    """A dance floor tile, 86 cm: thick glass in a steel edge, brightest where the lamps are, dusty where feet are."""
    n = 512
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    lamps = np.zeros((n, n))
    for i in range(3):
        for j in range(3):
            lamps += np.exp(-((x - (i + .5) / 3) ** 2 + (y - (j + .5) / 3) ** 2) / .011)
    inside = ramp(e, .030, .040)
    dust = ramp(cloud(n, n, 1.4, 2, 90), -.2, 2.4)
    scuff = strokes(n, 46, (10, 90), 1.1, (1, 2.6), .6, 41)
    tone = inside * (.44 + .46 * np.clip(lamps, 0, 1) - .13 * dust - .12 * scuff) + (1 - inside) * (.10 + .16 * ramp(e, .006, .012) * (1 - ramp(e, .018, .024)))
    keep("dance_tile_c.jpg", tone)
    frost = cloud(n, n, .4, 30, 256)
    keep("dance_tile_n.jpg", bumps(inside * 5 + .10 * frost * inside - scuff * .5, .4))


def meter():
    """One lamp of the level meter: 20 cm wide, 7 high, with the dark between it and the next."""
    w, h = 256, 128
    y, x = np.mgrid[0:h, 0:w] + .5
    qx, qy, r = np.abs(x - w / 2) - (w / 2 - 14 - 12), np.abs(y - h / 2) - (h / 2 - 13 - 12), 12
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    on = 1 - ramp(d, -1.5, 1.5)
    keep("meter_c.jpg", .05 + on * (.62 + .33 * np.exp(-((x - w / 2) / 90) ** 2 - ((y - h / 2) / 42) ** 2)))


# -- paper ------------------------------------------------------------------------------------------

def scrawl(d, x, y, long, tall, colour, wide, own):
    """Somebody's handwriting, too quick to read."""
    while long > tall * .8:
        word = min(long, own.uniform(1.4, 4.2) * tall)
        pts, q, up = [], x, 1
        while q < x + word:
            pts.append((q, y + own.uniform(-.1, .1) * tall - up * tall * (.28 if own.random() < .75 else .60)))
            q, up = q + own.uniform(.14, .26) * tall, -up * .5 if up > 0 else 1
        d.line(pts, fill=colour, width=wide, joint="curve")
        x, long = x + word + tall * .5, long - word - tall * .5


def digit(d, which, cx, cy, k, colour, wide):
    """The two of them, as they are on the wall."""
    arc = lambda ox, oy, r, a0, a1: [(ox + r * math.cos(math.radians(a0 + (a1 - a0) * i / 40)), oy + r * math.sin(math.radians(a0 + (a1 - a0) * i / 40))) for i in range(41)]
    lines = {3: [arc(0, .80, .61, 152, -90) + arc(-.1, -.56, .755, 90, -152)],
             9: [arc(0, .60, .74, 0, 360), [((1 - t) ** 2 * .74 + 2 * t * (1 - t) * .78 - t * t * .18, (1 - t) ** 2 * .60 - 2 * t * (1 - t) * .47 - t * t * 1.35) for t in [i / 20 for i in range(21)]]]}[which]
    for line in lines:
        pts = [(cx + x * k, cy - y * k) for x, y in line]
        d.line(pts, fill=colour, width=wide, joint="curve")
        for q in (pts[0], pts[-1]):
            d.ellipse((q[0] - wide / 2, q[1] - wide / 2, q[0] + wide / 2, q[1] + wide / 2), fill=colour)


def leek_(d, x, y, k, turn, own):
    p = lambda u, v: (x + (u * math.cos(turn) - v * math.sin(turn)) * k, y + (u * math.sin(turn) + v * math.cos(turn)) * k)
    for a, c in ((-.42, (26, 92, 62)), (.40, (31, 104, 66)), (-.20, (44, 128, 70)), (.19, (60, 142, 74)), (0, (88, 160, 80))):
        d.polygon([p(-.045, 0), p(.045, 0), p(a + .10 * (1 if a > 0 else .4), -.62), p(a * 1.45, -1.0 + abs(a) * .5), p(a - .10 * (1 if a < 0 else .4), -.60)], fill=c)
    d.polygon([p(-.066, -.04), p(.066, -.04), p(.060, .97), p(-.060, .97)], fill=(40, 70, 58))
    d.polygon([p(-.05, .05), p(.05, .05), p(.045, .95), p(-.045, .95)], fill=(240, 240, 222))
    d.polygon([p(-.052, -.04), p(.052, -.04), p(.05, .30), p(-.05, .30)], fill=(178, 206, 130))
    for i in range(7):
        d.line([p(-.036 + .012 * i, .94), p(-.09 + .03 * i, 1.08)], fill=(222, 214, 186), width=max(1, int(k * .012)))


def star_(d, x, y, r, colour, inner=.45, turn=-90):
    d.polygon([(x + r * (1 if i % 2 == 0 else inner) * math.cos(math.radians(turn + 36 * i)), y + r * (1 if i % 2 == 0 else inner) * math.sin(math.radians(turn + 36 * i))) for i in range(10)], fill=colour)


def paper():
    """Bills for the wall, four of 512 by 724; two set lists; stickers. Drawn twice the size."""
    n, k = 1024, 2
    im = Image.new("RGB", (n * k, n * k), (20, 24, 28))
    W, H = 300, 424
    own = random.Random(9)

    def sheet(px, py, ground):
        s = Image.new("RGB", (W * k, H * k), ground)
        return s, ImageDraw.Draw(s), lambda: im.paste(s, (px * k, py * k))
    # One: the number, on rays.
    s, d, done = sheet(4, 4, (16, 58, 66))
    for i in range(18):
        a = math.radians(i * 20)
        d.polygon([(W, 330), (W + 1400 * math.cos(a), 330 + 1400 * math.sin(a)), (W + 1400 * math.cos(a + .175), 330 + 1400 * math.sin(a + .175))], fill=(22, 82, 88))
    d.ellipse((W - 230, 100, W + 230, 560), fill=PINK)
    for off, c in ((9, (12, 40, 48)), (0, (240, 240, 230))):
        digit(d, 3, W - 98 + off, 330 + off, 110, c, 46)
        digit(d, 9, W + 98 + off, 330 + off, 110, c, 46)
    d.rectangle((40, 660, W * k - 40, 666), fill=TEAL)
    for i in range(3):
        scrawl(d, 60 + 30 * i, 716 + 42 * i, 470 - 60 * i, 26, (226, 230, 222), 5, own)
    done()
    # Two: a leek for a conductor's stick, and what it conducts.
    s, d, done = sheet(312, 4, (236, 229, 208))
    for i in range(15):
        tall = 90 + 210 * abs(math.sin(i * .9) * math.cos(i * .37)) + 60 * math.exp(-((i - 7) / 3) ** 2)
        x = 48 + i * 34
        for j in range(int(tall // 26)):
            d.rectangle((x, 690 - j * 26, x + 24, 708 - j * 26), fill=PINK if i % 4 == 0 else (32, 132, 128))
    leek_(d, W, 300, 210, .5, own)
    scrawl(d, 60, 772, 300, 24, (40, 44, 50), 5, own)
    star_(d, 510, 760, 34, PINK)
    done()
    # Three: two ribbons, and nobody between them.
    s, d, done = sheet(620, 4, (170, 34, 92))
    for i in range(40):
        d.rectangle((0, i * 22, W * k, i * 22 + 21), fill=(int(196 - i * 2.6), int(40 - i * .5), int(104 - i * .8)))
    for e in (-1, 1):
        for j in range(5):
            pts = [(W + e * (70 + 150 * math.sin(v * 1.9) + 46 * math.sin(v * 5.2) + j * 13 * math.sin(math.pi * v)), 130 + 560 * v ** 1.15) for v in [q / 30 for q in range(31)]]
            d.line(pts, fill=((57, 197, 187), (44, 170, 164), (84, 214, 204), (36, 148, 146), (57, 197, 187))[j], width=17, joint="curve")
        d.polygon([(W + e * 70, 130), (W + e * 150, 84), (W + e * 146, 168)], fill=(244, 240, 230))
        d.polygon([(W + e * 70, 130), (W + e * 4, 92), (W + e * 10, 172)], fill=(244, 240, 230))
        d.ellipse((W + e * 70 - 17, 113, W + e * 70 + 17, 147), fill=(230, 60, 120))
    for i in range(26):
        x, y = own.uniform(20, 580), own.uniform(20, 820)
        star_(d, x, y, own.uniform(3, 9), (250, 214, 226))
    scrawl(d, 130, 790, 350, 30, (250, 240, 236), 6, own)
    done()
    # Four, below: a record, going round.
    s, d, done = sheet(4, 436, (24, 26, 34))
    for i in range(34):
        r = 262 - i * 5
        d.ellipse((W - r, 350 - r, W + r, 350 + r), outline=(36 + 16 * (i % 3), 44 + 18 * (i % 3), 56 + 18 * (i % 3)), width=3)
    d.ellipse((W - 88, 262, W + 88, 438), fill=TEAL)
    d.ellipse((W - 84, 266, W + 84, 434), outline=(16, 90, 90), width=4)
    d.ellipse((W - 12, 338, W + 12, 362), fill=(24, 26, 34))
    for i in range(3):
        x = W - 60 + 60 * i
        d.ellipse((x - 26, 640, x - 2, 658), fill=PINK)
        d.line([(x - 4, 648), (x - 4, 590), (x + 18, 606)], fill=PINK, width=6)
    scrawl(d, 70, 750, 460, 34, (232, 232, 226), 6, own)
    scrawl(d, 130, 800, 300, 22, TEAL, 4, own)
    done()
    # Set lists: thick pen on copier paper, a boot on one of them.
    for j in range(2):
        s, d, done = sheet(312 + 308 * j, 436, (226, 226, 220))
        for i in range(9):
            y = 100 + i * 74
            scrawl(d, 60 + own.uniform(-8, 8), y, own.uniform(240, 450), 46, (24, 24, 30), 9, own)
            if i == 6 + j:
                d.line([(50, y + 14), (520, y + 4)], fill=(190, 30, 84), width=8)
        if j:
            for i in range(9):
                d.line([(330 + 6 * i, 420 + 40 * i), (450 + 3 * i, 398 + 40 * i)], fill=(178, 176, 168), width=13)
        done()
    # Along the bottom: stickers, 76 across, and the strip of tape along the desk.
    d = ImageDraw.Draw(im)
    grounds = (TEAL, (240, 238, 228), PINK, (28, 32, 40), (240, 238, 228), (24, 96, 100), PINK, (226, 200, 90))
    for i, g in enumerate(grounds):
        x, y = (4 + 80 * i + 38) * k, (872 + 38) * k
        d.rectangle((x - 78, y - 78, x + 78, y + 78), fill=g)
        ink = (24, 28, 34) if sum(g) > 380 else (240, 238, 228)
        if i in (0, 5):
            star_(d, x, y, 58, ink if i == 0 else TEAL)
        elif i == 1:
            leek_(d, x, y - 4, 60, .6, own)
        elif i in (2, 3):
            digit(d, 3, x - 32, y, 34, ink, 14)
            digit(d, 9, x + 32, y, 34, ink, 14)
        elif i in (4, 6):
            d.ellipse((x - 40, y + 18, x - 6, y + 44), fill=ink)
            d.line([(x - 9, y + 30), (x - 9, y - 48), (x + 34, y - 24), (x + 30, y + 4)], fill=ink, width=9, joint="curve")
        else:
            for q in range(5):
                tall = (30, 62, 96, 50, 74)[q]
                d.rectangle((x - 58 + q * 25, y + 50 - tall, x - 40 + q * 25, y + 50), fill=ink)
    d.rectangle((4 * k, 956 * k, 1020 * k, 1000 * k), fill=(228, 227, 216))
    for i, x in enumerate(desk.STRIPS + desk.GROUPS):
        w = 1016 * k / (desk.PITCH * 20 + .014)
        scrawl(d, 4 * k + (x - desk.STRIPS[0]) * w + 14, (982 + own.uniform(-3, 3)) * k, 74, 36, (26, 26, 34), 6, own)
    a = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
    crease = cloud(n, n, 1.6, 2, 60)
    a = a * (.94 + .030 * crease[..., None]) * (1 + .02 * cloud(n, n, .4, 40)[..., None])
    keep("gig_paper_x.jpg", a * .93, 93)


def console():
    """The top of the desk, straight down, and the fronts of what is in the rack. See desk.py."""
    n, k = desk.SIZE, 3
    im = Image.new("RGB", (n * k, n * k), (30, 33, 38))
    lit = Image.new("RGB", (n * k, n * k), (0, 0, 0))
    d, g = ImageDraw.Draw(im), ImageDraw.Draw(lit)
    own = random.Random(24)
    P = lambda x, y: tuple(q * k for q in desk.on_panel(x, y))
    S = desk.SCALE * k
    d.rectangle((0, 0, n * k, desk.PANEL[3] * k), fill=(43, 50, 60))
    half = desk.PITCH / 2
    ink, faint = (206, 212, 214), (92, 102, 114)

    def block(x0, y0, x1, y1, c):
        a, b = P(x0, y1), P(x1, y0)
        d.rectangle((*a, *b), fill=c)
    for i, x in enumerate(desk.STRIPS):
        block(x - half, .455, x + half, .486, (58, 44, 52))
        block(x - half, .345, x + half, .453, (41, 55, 72) if i % 2 else (45, 60, 78))
        block(x - half, .235, x + half, .343, (38, 66, 68) if i % 2 else (42, 72, 74))
        block(x - half, .020, x + half, .160, (34, 38, 45) if i % 2 else (38, 43, 50))
    for i, x in enumerate(desk.GROUPS):
        block(x - half, .235, x + half, .486, (54, 48, 66) if i % 2 else (59, 53, 72))
        block(x - half, .020, x + half, .160, (46, 41, 56))
    block(desk.MASTER, .012, desk.WIDE - .010, .488, (36, 41, 49))
    for x in [q - half for q in desk.STRIPS] + [desk.STRIPS[-1] + half] + [q - half for q in desk.GROUPS] + [desk.GROUPS[-1] + half]:
        d.line([P(x, .012), P(x, .488)], fill=(24, 27, 32), width=3)
    for x, y, cap, turn, r in desk.KNOBS:
        cx, cy = P(x, y)
        for i in range(11):
            a = math.radians(-90 - 135 + 27 * i)
            r0, r1 = (r + .0014) * S, (r + (.0033 if i % 5 == 0 else .0025)) * S
            d.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], fill=ink if i % 5 == 0 else (142, 150, 156), width=3)
        d.ellipse((cx - (r + .0006) * S, cy - (r + .0006) * S, cx + (r + .0006) * S, cy + (r + .0006) * S), fill=(18, 20, 24))
        d.line([(cx - .006 * S, cy + (r + .0042) * S), (cx + .006 * S, cy + (r + .0042) * S)], fill=faint, width=4)
    for x, _ in desk.FADERS:
        a, b = P(x, desk.FADER[0])[1], P(x, desk.FADER[1])[1]
        cx = P(x, 0)[0]
        for i in range(11):
            y = a + (b - a) * i / 10
            w = .0085 if i in (0, 7, 10) else .0060
            d.line([(cx - w * S, y), (cx - .0028 * S, y)], fill=ink if i in (0, 7, 10) else (130, 138, 144), width=3)
            d.line([(cx + .0028 * S, y), (cx + w * S, y)], fill=ink if i in (0, 7, 10) else (130, 138, 144), width=3)
        d.rectangle((cx - .0012 * S, b - 8, cx + .0012 * S, a + 8), fill=(6, 7, 8))
    for i, x in enumerate(desk.STRIPS + desk.GROUPS):  # a lamp for each strip, by its solo switch
        cx, cy = P(x + .0085, desk.SOLO)
        c = (70, 226, 120) if own.random() < .7 else (60, 40, 30)
        d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=c)
        if c[1] > 100:
            g.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=(255, 255, 255))
    for j, (x, y, w, h) in enumerate(desk.METERS):
        a, b = P(x - w / 2 - .002, y + h + .002), P(x + w / 2 + .002, y - .002)
        d.rectangle((*a, *b), fill=(8, 9, 11))
        up = (9, 10, 7, 6, 11, 11)[j]
        for i in range(14):
            c = (232, 60, 60) if i > 12 else (236, 178, 60) if i > 9 else (70, 226, 120)
            y0 = y + h * i / 14
            box = (*P(x - w / 2, y0 + h / 14 * .74), *P(x + w / 2, y0))
            d.rectangle(box, fill=c if i < up else tuple(q // 6 for q in c))
            if i < up:
                g.rectangle(box, fill=(255, 255, 255))
    d.rectangle((*P(desk.MASTER + .155, .465), *P(desk.WIDE - .016, .345)), fill=(22, 25, 30))
    # Knobs from above, and plain patches.
    for name, (cx, cy) in desk.CAPS.items():
        cx, cy, r = cx * k, cy * k, desk.CAP * k
        c = {"red": (176, 44, 48), "blue": (52, 104, 170), "teal": (44, 160, 152), "white": (198, 200, 196), "black": (40, 43, 48)}[name]
        d.ellipse((cx - r * 1.35, cy - r * 1.35, cx + r * 1.35, cy + r * 1.35), fill=(33, 36, 41))
        d.ellipse((cx - r * .80, cy - r * .80, cx + r * .80, cy + r * .80), fill=c)
        d.line([(cx, cy), (cx, cy - r * 1.3)], fill=(236, 238, 236), width=int(r * .20))
    for name, c in (("cap", (52, 56, 62)), ("line", (232, 234, 230)), ("grey", (150, 156, 160)), ("dark", (17, 19, 22)), ("mute", (92, 30, 34)), ("lit", (250, 74, 74))):
        cx, cy = desk.FLAT[name]
        d.rectangle(((cx - 14) * k, (cy - 14) * k, (cx + 14) * k, (cy + 14) * k), fill=c)
        if name == "lit":
            g.rectangle(((cx - 14) * k, (cy - 14) * k, (cx + 14) * k, (cy + 14) * k), fill=(255, 255, 255))
    # The rack: a thirty-one band equaliser twice, and an amplifier that is warm.
    for x0, y0, x1, y1 in desk.UNITS[:2]:
        d.rectangle((x0 * k, y0 * k, x1 * k, y1 * k), fill=(36, 48, 62))
        for i in range(31):
            x = (x0 + 70 + i * 18) * k
            d.rectangle((x - 3, (y0 + 9) * k, x + 3, (y1 - 9) * k), fill=(8, 9, 11))
            y = (y0 + 30 + 11 * math.sin(i * .5 + y0) * math.cos(i * .21)) * k
            d.rectangle((x - 13, y - 9, x + 13, y + 9), fill=(214, 218, 214))
        d.line([((x0 + 58) * k, (y0 + 30) * k), ((x0 + 622) * k, (y0 + 30) * k)], fill=(96, 112, 126), width=2)
        d.ellipse(((x1 - 44) * k, (y0 + 20) * k, (x1 - 32) * k, (y0 + 32) * k), fill=(70, 226, 120))
        g.ellipse(((x1 - 44) * k, (y0 + 20) * k, (x1 - 32) * k, (y0 + 32) * k), fill=(255, 255, 255))
    x0, y0, x1, y1 = desk.UNITS[2]
    d.rectangle((x0 * k, y0 * k, x1 * k, y1 * k), fill=(52, 57, 63))
    for side in (0, 1):
        for i in range(22):
            x = (x0 + 60 + side * 330 + i * 11) * k
            d.rectangle((x, (y0 + 16) * k, x + 15, (y1 - 16) * k), fill=(9, 10, 12))
    for i in range(5):
        for side in (0, 1):
            c = (236, 178, 60) if i == 4 else (70, 226, 120)
            q = ((x0 + 322 + side * 34) * k, (y1 - 30 - i * 15) * k, (x0 + 344 + side * 34) * k, (y1 - 21 - i * 15) * k)
            on = i < 3 + side
            d.rectangle(q, fill=c if on else tuple(v // 6 for v in c))
            if on:
                g.rectangle(q, fill=(255, 255, 255))
    for x, y, *_ in [(12, 0)]:
        for u in desk.UNITS:
            for sx in (u[0] + 14, u[2] - 14):
                for sy in (u[1] + 14, u[3] - 14):
                    d.ellipse(((sx - 6) * k, (sy - 6) * k, (sx + 6) * k, (sy + 6) * k), fill=(150, 156, 160))
    a = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
    rub = cloud(n, n, 1.5, 2, 50)
    a = a * (1 + .035 * rub[..., None]) + .012 * ramp(cloud(n, n, 1.1, 8, 200), .8, 2.2)[..., None]
    keep("desk_x.jpg", a, 95)
    keep("desk_glow_x.jpg", np.asarray(lit.resize((n, n), Image.LANCZOS), np.float32) / 255, 92)


def cans():
    """Two drinks that nobody sells: melon over, peach under. Each goes once round its can, and reads the same from both sides."""
    n, k = 1024, 2
    im = Image.new("RGB", (n * k, n * k))
    d = ImageDraw.Draw(im)
    H = 512
    looks = (((6, 74, 78), (44, 178, 164), (240, 246, 226), (216, 50, 120)), ((112, 18, 62), (228, 66, 128), (255, 236, 214), (40, 170, 160)))
    for which, (deep, bright, pale, other) in enumerate(looks):
        own = random.Random(3 + which)
        top = which * H
        for y in range(H * k):
            t = y / (H * k)
            f = min(1, max(0, (t - .08) / .84)) ** 1.2
            d.line([(0, top * k + y), (n * k, top * k + y)], fill=tuple(round(a + (b - a) * f) for a, b in zip(bright, deep)))
        # Two ribbons blown round it, which come back to where they set out.
        for colour, y0, wide, at in ((pale, 330, 34, 0), (other, 374, 20, .7), (pale, 398, 5, .7)):
            wave = [(x, top + y0 - 44 * math.sin(4 * math.pi * x / n + at) - 14 * math.sin(6 * math.pi * x / n)) for x in range(0, n + 1, 8)]
            thick = [wide * (.55 + .45 * math.sin(4 * math.pi * x / n + 1.1 + at)) + 3 for x, _ in wave]
            d.polygon([(x * k, (y - t_ / 2) * k) for (x, y), t_ in zip(wave, thick)] + [(x * k, (y + t_ / 2) * k) for (x, y), t_ in zip(wave[::-1], thick[::-1])], fill=colour)
        for _ in range(64):  # Bubbles, more of them and smaller towards the top.
            x, y = own.uniform(0, n), own.uniform(0, 1) ** 1.5
            rad = own.uniform(2, 4) + 8 * y * own.random()
            y = top + 40 + y * 420
            tone = tuple(round(b + (p - b) * .55) for b, p in zip(bright, pale))
            for ox in (-n, 0, n):
                d.ellipse(((x + ox - rad) * k, (y - rad) * k, (x + ox + rad) * k, (y + rad) * k), outline=tone, width=3)
        for face in (256, 768):
            c = lambda u, v, face=face, top=top: ((face + u) * k, (top + 208 + v) * k)
            dot = lambda u, v, a, b, col: d.ellipse((*c(u - a, v - b), *c(u + a, v + b)), fill=col)
            dot(6, 7, 118, 118, tuple(v // 2 for v in deep))
            dot(0, 0, 118, 118, pale)
            if which == 0:  # A melon, with a net on it, and a wedge out of it.
                dot(-14, 4, 86, 82, (62, 142, 88))
                for i in range(-4, 5):
                    d.arc((*c(-14 - 84 * math.cos(i * .34), -78), *c(-14 + 84 * math.cos(i * .34), 86)), 90 if i < 0 else -90, 270 if i < 0 else 90, fill=(158, 200, 136), width=5)
                for i in range(-3, 4):
                    half = math.sqrt(1 - (i / 4) ** 2) * 86
                    d.arc((*c(-14 - half, 4 + i * 20 - 9), *c(-14 + half, 4 + i * 20 + 9)), 0, 180, fill=(158, 200, 136), width=5)
                d.line([c(-14, -76), c(-10, -98), c(10, -104)], fill=(70, 98, 52), width=16, joint="curve")
                fan = lambda r0, a0, a1: [c(26 + r0 * math.cos(math.radians(a)), -12 + r0 * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 4)]
                d.polygon([c(26, -12)] + fan(98, 4, 92), fill=(48, 124, 78))
                d.polygon([c(26, -12)] + fan(89, 5, 91), fill=(214, 236, 170))
                d.polygon([c(26, -12)] + fan(80, 6, 90), fill=(168, 218, 118))
                for a in (18, 34, 50, 66, 82):
                    u, v = 26 + 34 * math.cos(math.radians(a)), -12 + 34 * math.sin(math.radians(a))
                    d.ellipse((*c(u - 4, v - 5), *c(u + 4, v + 5)), fill=(250, 240, 196))
            else:  # A peach, with its cleft, its blush and a leaf.
                for i in range(30):
                    f = i / 29
                    col = tuple(round(a + (b - a) * f) for a, b in zip((236, 96, 84), (255, 196, 118)))
                    dot(-6 - 24 * f, 8 - 16 * f, 84 * (1 - f * .82), 80 * (1 - f * .82), col)
                d.line([c(8 - 26 * math.sin(math.pi * t) * -1, -66 + 142 * t) for t in [i / 24 for i in range(25)]], fill=(196, 62, 72), width=9, joint="curve")
                d.line([c(6, -64), c(2, -90)], fill=(96, 62, 44), width=14)
                leaf_ = [c(4 + 82 * t, -84 - 26 * math.sin(math.pi * t) - 10 * t) for t in [i / 12 for i in range(13)]] + [c(4 + 82 * t, -84 + 16 * math.sin(math.pi * t) - 10 * t) for t in [1 - i / 12 for i in range(13)]]
                d.polygon(leaf_, fill=(58, 142, 92))
                d.line([c(4, -84), c(80, -93)], fill=(150, 206, 150), width=5)
            star_(d, *c(-136, -96), 15 * k, pale)
            star_(d, *c(142, 74), 10 * k, other)
        # What is in it, for whoever can read that, and the stripes that a till reads.
        for x0 in (396, 908):
            d.rounded_rectangle((x0 * k, (top + 88) * k, (x0 + 108) * k, (top + 236) * k), 10 * k, fill=pale)
            for i in range(8):
                scrawl(d, (x0 + 9) * k, (top + 106 + i * 9) * k, own.uniform(60, 88) * k, 7 * k, (40, 48, 52), 3, own)
            x = x0 + 12
            while x < x0 + 94:
                w_ = own.choice((1, 1, 2, 3))
                d.rectangle((x * k, (top + 184) * k, (x + w_) * k, (top + 224) * k), fill=(28, 32, 36))
                x += w_ + own.choice((1, 2, 2))
        # Bare metal where the print stops at the shoulder and at the foot.
        d.rectangle((0, top * k, n * k, (top + 12) * k), fill=(196, 202, 206))
        d.rectangle((0, (top + H - 14) * k, n * k, (top + H) * k), fill=(196, 202, 206))
    a = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
    keep("can_x.jpg", a * (1 + .03 * cloud(n, n, 1.4, 2, 60)[..., None]), 92)


ALL = (floor, brick, warnex, foam, weave, perf, deck, metal, tile, meter, paper, console, cans)
want = sys.argv[1:]
for f in ALL:
    if not want or f.__name__ in want:
        dice, luck = np.random.default_rng(39 + sum(map(ord, f.__name__))), random.Random(39)
        f()
