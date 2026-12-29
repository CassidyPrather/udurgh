"""Rooms/MouseHole/Textures: what things are made of, seen ten times too near. Run with any Python that has numpy and Pillow:

    python Art/rooms/MouseHole/make_textures.py [name ...]

Everything repeats but what ends in _x. A pixel is about a millimetre of the room, which is a tenth of one in the house:
thread has its plies, wood its fibres and the saw's marks, plaster its sand and hair, and print its dots."""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/MouseHole/Textures"
dice = np.random.default_rng(406)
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


def strokes(h, w, count, long, wide, bend=.25, way=None, light=(.5, 1), up=2):
    """Hairs: curved lines that repeat with the picture. way: the angle they lie at and how far they stray from it.
    It gives how bright the topmost is at each place."""
    im = Image.new("L", (w * up, h * up), 0)
    d = ImageDraw.Draw(im)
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
        shade = int(255 * dice.uniform(*light))
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                if max(xs) + ox < -9 or min(xs) + ox > w + 9 or max(ys) + oy < -9 or min(ys) + oy > h + 9:
                    continue
                d.line([((px + ox) * up, (py + oy) * up) for px, py in pts], fill=shade, width=max(1, round(dice.uniform(*wide) * up)), joint="curve")
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float64) / 255


def stamp(field, x, y, r, fn):
    """fn(patch, how far from the middle, 0 to 1) on a round patch that goes on over the edges."""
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
    Image.fromarray((a[::-1] * 255 + .5).astype(np.uint8)).save(OUT / name, quality=quality, subsampling=0)
    print(name, a.shape)


def bumps(name, high, k=1.0):
    """high: in pixels, so that k=1 is as steep as it says. The first row is the bottom one."""
    dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) / 2 * k, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) / 2 * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    keep(name, n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, 92)


def paint(low, high, t):
    return lerp(hexed(low), hexed(high), np.clip(t, 0, 1)[..., None])


def pine():
    """Off a band saw, in 1910 or so. Two metres of the room each way; the grain runs along x."""
    n = 2048
    x, y = grid(n, n)
    wander = cloud(n, n, 2.6, 1, 12, (6, 1)) * .55 + cloud(n, n, 1.6, 6, 60, (12, 1)) * .10
    phase = 50 * y + 2.6 * np.sin(TAU * y) + 1.3 * np.sin(TAU * 2 * y + 1) + wander

    def off(cx, cy):
        dx, dy = np.abs(x - cx), np.abs(y - cy)
        return np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy)
    for cx, cy, sx, sy, a in ((.30, .22, .24, .060, 6.5), (.80, .66, .30, .052, 5.5)):   # cut flat: the rings close on themselves
        dx, dy = off(cx, cy)
        phase += a * np.exp(-(dx / sx) ** 2 - (dy / sy) ** 2)
    knot = np.zeros((n, n))
    eye = np.zeros((n, n))
    for cx, cy, big in ((.155, .43, .0135), (.61, .055, .010), (.93, .885, .016), (.46, .79, .0065)):
        dx, dy = off(cx, cy)
        d = np.hypot(dx / 1.35, dy) / big
        up = (y - cy + .5) % 1 - .5
        phase -= 50 * up / np.maximum(d, 1) ** 2 * np.exp(-(d / 7) ** 2)       # the grain goes round it, as water does round a post
        knot = np.maximum(knot, smooth(1.16, .86, d))
        eye = np.maximum(eye, smooth(1.18, .86, d) * (.55 + .45 * np.cos(d * 15 + 2 * wander)))
    t = phase % 1
    late = np.clip(t, 0, 1) ** 3.2 * smooth(1, .93, t)          # pale, then darker and darker, then all at once pale again
    fibre = cloud(n, n, .35, 60, 9999, (34, 1))
    long_ = cloud(n, n, .8, 20, 400, (22, 1))
    # The saw: strokes across, never evenly apart, that come and go.
    line, at = np.zeros(n), 0
    while at < n - 8:
        wide, deep = dice.uniform(4, 9), dice.uniform(.25, 1)
        i = np.arange(int(at), min(n, int(at + wide * 2)))
        line[i] -= deep * np.exp(-((i - at - wide) / (wide * .42)) ** 2)
        at += dice.uniform(9, 30)
    col = (x * n + 16 * np.sin(TAU * y + 1) + 7 * np.sin(TAU * 3 * y) + 2.0 * cloud(n, n, 1.6, 2, 30)) % n
    saw = np.interp(col, np.arange(n + 1), np.append(line, line[0])) * smooth(-.6, 1.4, cloud(n, n, 1.9, 1, 7))
    # What it tore instead of cutting, resin that ran in the late wood, and where it has begun to split.
    nap = strokes(n, n, 5200, (16, 62), (.7, 1.7), .035, (0, .05), (.3, 1), 1)
    nap = nap * smooth(-.9, 1.2, cloud(n, n, 1.7, 2, 14))
    resin = strokes(n, n, 520, (18, 70), (1, 2.2), .01, (0, .012), (.5, 1), 1) * smooth(.15, .6, late)
    split = strokes(n, n, 15, (260, 760), (1.4, 3.0), .010, (0, .012), (.7, 1), 3)
    stain = cloud(n, n, 2.2, 1, 9, (2.5, 1))
    tone = np.clip(.10 + .74 * late + .055 * long_ + .045 * fibre, 0, 1)
    a = paint("#e9c693", "#a96f3c", tone)
    a = lerp(a, a * np.array([.80, .77, .74]), np.clip(.34 + .24 * stain, 0, 1)[..., None])
    a = lerp(a, hexed("#efd8b2"), (nap * .30)[..., None])
    a = a * (1 + .05 * saw)[..., None]
    a = lerp(a, hexed("#6b3b1c"), (resin * .62)[..., None])
    a = lerp(a, paint("#4a2714", "#7d4a26", eye), (knot * .93)[..., None])
    a = lerp(a, hexed("#2c1a10"), (split * .85)[..., None])
    keep("pine_big.jpg", a, 88)
    bumps("pine_big_n.jpg", late * 2.0 + long_ * .22 + fibre * .20 + saw * 1.0 + nap * 1.2 - resin * .8 - split * 4 + knot * 1.4 - eye * .7, .62)


def lime():
    """Lime, sharp sand and the hair of an ox. A metre and a tenth."""
    n = 1024
    lump = cloud(n, n, 1.9, 2, 60)
    fine = cloud(n, n, .5, 60)
    high = lump * 3.4 + fine * .28
    a = paint("#c9bda6", "#e9e1d0", .55 + .16 * cloud(n, n, 1.7, 1, 12) + .06 * fine + .07 * lump)
    tone = np.ones((n, n))
    for _ in range(420):                                        # where air was
        x, y, r = dice.uniform(0, n), dice.uniform(0, n), dice.uniform(2, 8) * dice.uniform(.5, 1)
        stamp(high, x, y, r, lambda p, q: p - r * .75 * np.clip(1 - q * q, 0, 1))
        stamp(tone, x, y, r, lambda p, q: p * (1 - .42 * np.clip(1 - q * q, 0, 1)))
    tints = [hexed(c) for c in ("#8d8478", "#b08a5a", "#d8c9a8", "#6f6a66", "#c9a273", "#f3eee2")]
    for _ in range(1500):                                       # and sand
        x, y, r, c = dice.uniform(0, n), dice.uniform(0, n), 1.6 + dice.exponential(1.7), tints[dice.integers(len(tints))] * dice.uniform(.8, 1.05)
        r, w1, w2 = min(r, 9), dice.uniform(0, TAU), dice.uniform(0, TAU)

        def sharp(q):                                           # broken, not rolled
            k = q.shape[0] // 2
            yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
            t = np.arctan2(yy, xx)
            return q * (1.25 + .22 * np.sin(2 * t + w1) + .20 * np.abs(np.sin(2.5 * t + w2)))
        stamp(high, x, y, r, lambda p, q: p + r * .5 * smooth(1, .72, sharp(q)))
        stamp(a, x, y, r, lambda p, q: lerp(p, c * (1.06 - .10 * q[..., None]), (.62 * smooth(1.02, .85, sharp(q)))[..., None]))
    hair = strokes(n, n, 46, (110, 330), (1.3, 2.1), .16, None, (.7, 1))
    a = lerp(a * tone[..., None], hexed("#5b4231"), (hair * .85)[..., None])
    crack = strokes(n, n, 5, (240, 520), (1.2, 2.2), .22, None, (.8, 1))
    a = lerp(a, hexed("#5f564a"), (crack * .7)[..., None])
    keep("lime_c.jpg", a)
    bumps("lime_n.jpg", high + hair * 1.6 - crack * 3, .62)


def gnaw():
    """Pairs of grooves, each as wide as a tooth, one bite over another until it was through. Half a metre."""
    n = 512
    x, y = grid(n, n)
    high = np.zeros((n, n))
    for _ in range(1500):
        cx, cy, a = dice.uniform(0, n), dice.uniform(0, n), 1.40 + dice.normal() * .30
        long, wide, deep = dice.uniform(26, 64), dice.uniform(5.0, 7.0), dice.uniform(3.0, 7.5)
        dx, dy = (x * n - cx + n / 2) % n - n / 2, (y * n - cy + n / 2) % n - n / 2
        u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        v = v + u * u * .0022 * (1 if cx > cy else -1)
        t = np.clip(1 - (2 * u / long) ** 2, 0, 1)                # it goes in, and comes out
        w = np.clip(np.abs(np.abs(v) - wide) / wide, 0, 1)        # two teeth side by side
        high = np.minimum(high, -deep * np.sqrt(t) * (1 - w * w) - .0)
    high -= high.mean()
    fibre = cloud(n, n, .5, 30, 9999, (22, 1))
    fx, fy = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))
    low = np.real(np.fft.ifft2(np.fft.fft2(high) * np.exp(-(fx ** 2 + fy ** 2) * 2 * (math.pi * 7) ** 2)))
    keep("gnaw_c.jpg", paint("#a8743e", "#f6e0b4", .62 + .085 * (high - low) + .05 * fibre + .07 * cloud(n, n, 1.8, 1, 9)))
    bumps("gnaw_n.jpg", high + fibre * .20, .62)


def wound():
    """Thread on a reel: thirty-two rows of it, two plies to each, and what stands off them. A fifth of a metre."""
    n = 512
    x, y = grid(n, n)
    y = y + .0032 * np.sin(TAU * x + 1) + .0016 * np.sin(TAU * 3 * x)
    row = np.floor(y * 32) % 32
    v = y * 32 % 1 - .5
    shift, tight = dice.uniform(0, 1, 32)[row.astype(int)], dice.uniform(-.10, .10, 32)[row.astype(int)]
    body = np.sqrt(np.clip(1 - (v / .52) ** 2, 0, 1))
    ply = (x * 26 + v * 1.05 + shift) % 1 - .5
    lay = np.sqrt(np.clip(1 - (ply / .56) ** 2, 0, 1))
    strand = np.sin(TAU * ((x * 26 + v * 1.05 + shift) * 5 + v * 1.5))
    fuzz = strokes(n, n, 900, (16, 60), (.6, 1.1), .30, None, (.4, 1))
    high = body * 6.0 + lay * body * 3.2 + strand * .30 + tight * 5
    keep("wound_c.jpg", .40 + .30 * body + .20 * lay * body + .030 * strand + .3 * tight + .10 * fuzz)
    bumps("wound_n.jpg", high + fuzz * .8, .62)


def twist():
    """A length of thread, once round and as long as it is round. It goes on for ever."""
    n = 256
    x, y = grid(n, n)
    t = (x + y * 2) % 1
    k = (t * 2) % 1 - .5
    lay = np.sqrt(np.clip(1 - (k / .53) ** 2, 0, 1))
    strand = np.sin(TAU * (t * 14 - y * 6))
    fuzz = strokes(n, n, 260, (20, 80), (.7, 1.4), .3, None, (.3, 1))
    keep("twist_c.jpg", .42 + .44 * lay + .040 * strand + .10 * fuzz)
    bumps("twist_n.jpg", lay * 15 + strand * .8 + fuzz * 1.2, .55)


def braid():
    """What they put on a flex before there was plastic: over two and under two, with a tracer. And a hair tie."""
    n = 256
    x, y = grid(n, n)
    a, b = (x + y) * 6, (x - y) * 6
    over = (np.floor(a) + np.floor(b)) % 2 == 0
    f, g = np.where(over, a % 1, b % 1) - .5, np.where(over, b % 1, a % 1) - .5
    high = np.sqrt(np.clip(1 - (f / .55) ** 2, 0, 1)) * (.62 + .38 * np.cos(g * math.pi))
    line = np.sin(TAU * f * 6)
    tracer = np.where(over, np.floor(a) % 6 == 1, np.floor(b) % 6 == 4)
    keep("braid_c.jpg", np.where(tracer, 1.0, .36) * (.45 + .55 * high + .05 * line))
    bumps("braid_n.jpg", high * 13 + line * .9, .6)


def knit():
    """Stocking stitch, four by four. Each stitch is a V that stands on the one below, and each leg of it two plies."""
    n = 512
    x, y = grid(n, n)
    x, y = x * 4, y * 4
    high, tone = np.zeros((n, n)), np.zeros((n, n))
    for down in (-1, 0, 1):
        for s in (-1, 1):
            u, v = (x % 1) - .5, (y % 1) - down
            a, b = np.array((s * .06, -.10)), np.array((s * .33, 1.02))
            ab = b - a
            t = ((u - a[0]) * ab[0] + (v - a[1]) * ab[1]) / (ab @ ab)
            c = np.clip(t, 0, 1)
            d = np.hypot(u - a[0] - c * ab[0], v - a[1] - c * ab[1])
            side = ((u - a[0]) * ab[1] - (v - a[1]) * ab[0]) / math.hypot(*ab)
            lay = np.abs(np.sin(math.pi * (t * 3.2 + s * side * 3.4)))
            h = np.sqrt(np.clip(1 - (d / .262) ** 2, 0, 1)) * (.72 + .28 * np.sin(math.pi * c)) * (.80 + .20 * lay ** .6)
            tone = np.where(h > high, .82 + .18 * lay + .05 * np.sin(TAU * (t * 3.2 + s * side * 3.4) * 4), tone)
            high = np.maximum(high, h)
    fuzz = strokes(n, n, 1500, (14, 70), (.6, 1.2), .28, None, (.35, 1))
    keep("knit_c.jpg", (.46 + .46 * high) * np.maximum(tone, .80) + .13 * fuzz)
    bumps("knit_n.jpg", high * 26 + fuzz * 1.4, .55)


def fuzz():
    """Cotton wool, felt and dust: hairs on hairs, each much finer than the thing is lumpy."""
    n = 512
    layers = [strokes(n, n, 2300, (90, 320), (.45, 1.0), .11, None, (.2, 1)) for _ in range(3)]
    top = np.maximum(np.maximum(layers[0], layers[1] * .8), layers[2] * .6)
    lump = cloud(n, n, 2.0, 2, 14)
    lock = strokes(n, n, 700, (120, 380), (5, 14), .10, None, (.3, 1))      # where they lie together
    lock = np.asarray(Image.fromarray((np.tile(lock, (3, 3)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8)), np.float64)[n:2 * n, n:2 * n] / 255
    keep("fuzz_c.jpg", .74 + .21 * top + .04 * lock + .020 * lump)
    bumps("fuzz_n.jpg", top * 2.6 + lock * 7.0 + lump * 1.5, .55)


def leather():
    n = 512
    pts = dice.uniform(0, n, (1150, 2))
    x, y = grid(n, n)
    x, y = x * n + 5 * cloud(n, n, 1.6, 3, 20), y * n + 5 * cloud(n, n, 1.6, 3, 20)
    one, two = np.full((n, n), 1e9), np.full((n, n), 1e9)
    for px, py in pts:
        dx, dy = np.abs(x - px) % n, np.abs(y - py) % n
        d = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy))
        two = np.where(d < one, one, np.minimum(two, d))
        one = np.minimum(one, d)
    cell = smooth(0, 6, two - one)
    keep("leather_c.jpg", .66 + .30 * cell + .05 * cloud(n, n, 1.8, 1, 9))
    bumps("leather_n.jpg", cell * 3.4 - one * .06, .75)


def checks():
    """Gingham: white threads and blue ones, over and under. Where they cross it is half of each."""
    n, m = 1024, 128
    x, y = grid(n, n)
    x, y = x + .0009 * np.sin(TAU * 3 * y), y + .0009 * np.sin(TAU * 2 * x)
    i, j = np.floor(x * m), np.floor(y * m)
    over = (i + j) % 2 == 0
    f, g = x * m % 1 - .5, y * m % 1 - .5
    across, along = np.where(over, f, g), np.where(over, g, f)
    high = np.sqrt(np.clip(1 - (across / .58) ** 2, 0, 1)) * (.55 + .45 * np.cos(along * math.pi))
    blue = np.where(over, np.floor(i / 16) % 2, np.floor(j / 16) % 2)
    slub = 1 + .05 * np.where(over, dice.standard_normal(m)[i.astype(int) % m], dice.standard_normal(m)[j.astype(int) % m])
    lay = np.sin(TAU * (along * 1.5 + across * 2))
    a = lerp(hexed("#f3eee2"), hexed("#4d7488"), blue[..., None]) * ((.58 + .42 * high + .03 * lay) * slub)[..., None]
    keep("checks_c.jpg", a + .05 * strokes(n, n, 700, (20, 70), (.7, 1.2), .3)[..., None])
    bumps("checks_n.jpg", high * 3.2, .8)


def satin():
    """Four over and one under, so that it shines one way."""
    n, m = 512, 60
    x, y = grid(n, n)
    i, j = np.floor(x * m), np.floor(y * m)
    under = (i * 3 + j) % 5 == 0
    f, g = x * m % 1 - .5, y * m % 1 - .5
    high = np.where(under, .25 + .3 * np.sqrt(np.clip(1 - (g / .6) ** 2, 0, 1)), np.sqrt(np.clip(1 - (f / .56) ** 2, 0, 1)))
    slub = dice.standard_normal(m)[i.astype(int) % m]
    keep("satin_c.jpg", .68 + .28 * high + .025 * slub + .03 * cloud(n, n, 1.8, 1, 8))
    bumps("satin_n.jpg", high * 2.6, .7)


def worn():
    """Paint, enamel, horn and brass that have been in a pocket: hairlines, most of them one way, and what has settled in a
    few of them. Shallow, or it reads as cracked."""
    n = 512
    fine = np.maximum(strokes(n, n, 520, (60, 420), (.45, .75), .006, (.5, .35), (.15, .6)), strokes(n, n, 300, (40, 260), (.45, .75), .008, None, (.1, .5)))
    deep = strokes(n, n, 15, (40, 210), (.6, 1.1), .010, None, (.5, 1))
    pits = np.zeros((n, n))
    for _ in range(46):
        r = .8 + min(3, dice.exponential(.7))
        stamp(pits, dice.uniform(0, n), dice.uniform(0, n), r, lambda p, q: np.maximum(p, np.clip(1 - q * q, 0, 1)))
    haze = cloud(n, n, 1.9, 1, 16)
    keep("worn_c.jpg", .91 + .032 * haze + .05 * fine - .10 * deep - .18 * pits)
    bumps("worn_n.jpg", -fine * .30 - deep * .65 - pits * 1.3 + haze * .5, .6)


def enamel():
    """The lid of a jar: paint over tin, let go in flakes, and rust from under the edges of them."""
    n = 512
    lump, fine = cloud(n, n, 1.5, 3, 80), cloud(n, n, .8, 30)
    d = lump + .14 * fine
    bare, stain = smooth(1.98, 2.05, d), smooth(1.35, 2.05, d + .10 * cloud(n, n, 1.4, 4, 60))
    scratch = strokes(n, n, 260, (30, 220), (.5, 1.0), .006, None, (.2, .8))
    deep = strokes(n, n, 13, (40, 170), (.7, 1.2), .008, None, (.5, 1))
    a = paint("#27594f", "#3a7a6c", .5 + .16 * cloud(n, n, 1.8, 1, 14)) * (1 + .10 * scratch)[..., None]
    a = lerp(a, hexed("#6a4a2c"), (stain * .45)[..., None])
    a = lerp(a, paint("#4a2a18", "#a05c2c", .5 + .25 * fine), bare[..., None])
    keep("enamel_c.jpg", lerp(a, hexed("#a9b0a4"), (deep * .6)[..., None]))
    bumps("enamel_n.jpg", -bare * 3 + bare * fine * .8 - scratch * .3 - deep * 1.4 + lump * .2, .6)


def crumb():
    """What is all grains stuck together: baked, or burst, or dipped and dried. Hills of every size and pits between."""
    n = 512
    x, y = grid(n, n)
    high = np.zeros((n, n))
    for _ in range(2600):
        r = 4 + min(16, dice.exponential(4.5))
        lift = dice.uniform(.45, .8) * r
        stamp(high, dice.uniform(0, n), dice.uniform(0, n), r, lambda p, q: np.maximum(p, lift * np.sqrt(np.clip(1 - q * q, 0, 1))))
    fine = cloud(n, n, .6, 40)
    high = high + fine * .30 + cloud(n, n, 1.8, 2, 20) * 1.2
    t = (high - high.mean()) / high.std()
    keep("crumb_c.jpg", np.clip(.88 + .070 * t + .02 * fine, .5, 1))
    bumps("crumb_n.jpg", high, .42)


def patina():
    """Copper that somebody soldered and nobody wiped."""
    n = 512
    x, y = grid(n, n)
    a, b = cloud(n, n, 1.8, 1, 40), cloud(n, n, 1.5, 3, 90)
    dark = smooth(-1.6, 2.6, a + .35 * b)
    green = smooth(1.5, 2.7, cloud(n, n, 1.7, 2, 60) + .45 * b)
    fine = strokes(n, n, 260, (30, 200), (.5, 1), .03, (math.pi / 2, .25), (.2, .9))
    c = lerp(hexed("#ffe9dc"), hexed("#7a5546"), (dark * .85)[..., None])
    c = lerp(c, hexed("#7fae95"), (green * .85)[..., None]) + .06 * fine[..., None]
    keep("patina_c.jpg", c)
    bumps("patina_n.jpg", green * 2.4 + b * .35 - fine * .4, .6)


def dimple():
    """The dents of a thimble, in threes. Four across and two rows up. Which way a dent goes is hard to see in a picture, so it
    says so twice: dark, most of all under its upper lip, and with a lip that has been rubbed bright."""
    h, w = 222, 512
    x, y = grid(h, w)
    high, tone = np.zeros((h, w)), np.full((h, w), .90)
    for i in range(-1, 6):
        for j in range(-1, 3):
            dx, dy = x * w - (i + (j % 2) * .5 + .25) * 128, y * h - (j + .5) * 111
            d = np.hypot(dx, dy) / 50
            high = np.minimum(high, -np.sqrt(np.clip(1 - d * d, 0, 1)) * 24)
            pit = lerp(.66, .20, smooth(-38, 30, dy)) * (.80 + .20 * np.clip(d, 0, 1) ** 2)
            tone = np.where(d < 1, lerp(pit, 1.0, smooth(.90, 1.0, d)), np.where(d < 1.16, np.maximum(tone, .90 + .10 * smooth(1.16, 1.02, d)), tone))
    keep("dimple_c.jpg", tone + .025 * cloud(h, w, 1.6, 1, 20))
    bumps("dimple_n.jpg", high, .75)


def pulp():
    """Card, as it is under the print: grey pulp with whatever went into the vat still in it. Half a metre."""
    n = 512
    lay = strokes(n, n, 2600, (10, 70), (.5, 1.3), .16, (0, .55), (.2, 1))
    flock = cloud(n, n, 1.2, 6, 120)
    a = paint("#cfc9be", "#f6f3ec", .58 + .11 * flock + .20 * (lay - .4))
    for c, count, big in (("#6d6358", 240, (4, 15)), ("#8f6a4a", 90, (4, 13)), ("#5d7486", 34, (6, 18))):
        bit = strokes(n, n, count, big, (.7, 1.5), .22, None, (.4, 1), 2)
        a = lerp(a, hexed(c), (bit * .55)[..., None])
    keep("pulp_c.jpg", a)
    bumps("pulp_n.jpg", lay * .9 + flock * .55, .6)


def aspen():
    """What matches and reels are made of: pale, close, and peeled or turned rather than sawn. Eight tenths of a metre."""
    n = 1024
    x, y = grid(n, n)
    ring = (y * 13 + .8 * np.sin(TAU * y) + .35 * cloud(n, n, 2.4, 1, 14, (7, 1))) % 1
    late = ring ** 4 * smooth(1, .9, ring)
    fibre, long_ = cloud(n, n, .4, 60, 9999, (40, 1)), cloud(n, n, 1, 14, 300, (24, 1))
    pore = strokes(n, n, 1500, (10, 60), (.6, 1.4), .02, (0, .02), (.3, 1))
    nap = strokes(n, n, 420, (24, 90), (.7, 1.5), .08, (0, .06), (.3, 1))
    a = paint("#f7e3bd", "#c99a5c", .20 + .32 * late + .075 * long_ + .055 * fibre + .05 * cloud(n, n, 1.9, 1, 8))
    a = lerp(lerp(a, hexed("#9a6c3a"), (pore * .42)[..., None]), hexed("#fff2d6"), (nap * .5)[..., None])
    keep("aspen_c.jpg", a)
    bumps("aspen_n.jpg", late * .9 + long_ * .3 + fibre * .32 - pore * 1.2 + nap * 1.5, .8)


def striker():
    """Red phosphorus, glue and ground glass, printed in dots; and where matches have been drawn across it."""
    n = 256
    x, y = grid(n, n)
    high = np.zeros((n, n))
    for i in range(-1, 9):
        for j in range(-1, 10):
            d = np.hypot((x - (i + j % 2 * .5) / 8) * n, (y - j / 8) * n)
            high = np.maximum(high, smooth(14.5, 11, d + 1.6 * cloud(n, n, .8, 8, 60)))
    grit = cloud(n, n, .2, 40)
    drawn = strokes(n, n, 26, (60, 300), (1.5, 5), .02, (0, .10), (.3, 1))
    a = lerp(hexed("#a88a6c"), hexed("#5b2f25"), high[..., None]) * (1 + .10 * grit)[..., None]
    keep("striker_c.jpg", lerp(a, hexed("#c0a184"), (drawn * .55)[..., None]))
    bumps("striker_n.jpg", high * 2.2 + grit * .8 * high - drawn, .8)


def bulb():
    """What glows through the lacquer: brightest by the filament, streaked where it was dipped, and white where it is chipped."""
    h, w = 512, 512
    x, y = grid(h, w)
    glow = .40 + .56 * np.exp(-((y - .46) / .26) ** 2)
    streak = cloud(h, w, 1.4, 2, 60, (1, 9))
    a = glow * (1 + .055 * streak) * (1 - .30 * smooth(.10, .0, y))
    c = np.dstack([a] * 3)
    for _ in range(30):
        px, py, r = dice.uniform(12, w - 12), h * abs(dice.normal()) * .30 + 6, dice.uniform(1.5, 5.5)
        stamp(c, px, min(py, h - 8), r, lambda p, q: lerp(p, np.array([1.0, .97, .88]), (.9 * smooth(1, .75, q + .25 * dice.standard_normal(q.shape) * .3))[..., None]))
    keep("bulb_glow_x.png", c)


def leaf():
    """Across is x, from the stalk to the tip is y."""
    n = 768
    x, y = grid(n, n)
    u, side = np.abs(x - .5) * 2, np.sign(x - .5)
    # The smallest net of all, from points that are one to a square and nowhere in it.
    m = 74
    jx, jy = dice.uniform(0, 1, (m + 4, m + 4)), dice.uniform(0, 1, (m + 4, m + 4))
    gx, gy = x * m, y * m * 1.25 % m
    one, two = np.full((n, n), 1e9), np.full((n, n), 1e9)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            cx, cy = np.floor(gx).astype(int) + ox, np.floor(gy).astype(int) + oy
            d = np.hypot(gx - cx - jx[cy + 2, cx + 2], gy - cy - jy[cy + 2, cx + 2])
            two = np.where(d < one, one, np.minimum(two, d))
            one = np.minimum(one, d)
    net = smooth(.16, .03, two - one)
    vein, rung, wander = np.zeros((n, n)), np.zeros((n, n)), cloud(n, n, 1.8, 2, 20)
    for s in (-1, 1):
        for k in range(11):
            y0 = .01 + k * .084 + (s > 0) * .030
            line = lambda k_: .01 + k_ * .084 + (s > 0) * .030 + .20 * u ** 1.3 + .05 * u ** 4
            wide = .0056 * (1 - .72 * u) * (1 - .3 * y0)
            vein = np.maximum(vein, np.where(side == s, smooth(wide * 1.7, wide * .5, np.abs(y - line(k))), 0))
            # Rungs from each of them to the next.
            between = (side == s) & (y > line(k)) & (y < line(k + 1))
            step = np.abs((u * 11 + .10 * wander + (y - line(k)) * 9 + dice.uniform(0, 1)) % 1 - .5)
            rung = np.where(between, smooth(.055, .015, step), rung)
    mid = smooth(.030, .012, u * (1 + y))
    blot = cloud(n, n, 1.7, 1, 30)
    a = paint("#8f4f22", "#cf9a42", .52 + .26 * blot - .32 * smooth(.6, 1, u))
    a = lerp(a, hexed("#4b2814"), (smooth(1.35, 1.9, cloud(n, n, 1.4, 3, 40)) * .8)[..., None])
    a = lerp(a, a * .80, net[..., None])
    a = lerp(a, hexed("#c08a48"), (rung * .42)[..., None])
    a = lerp(a, hexed("#dcb06a"), (np.maximum(vein, mid) * .75)[..., None])
    keep("leaf_x_c.jpg", a)
    high = vein * 5 + rung * 1.8 + mid * 9 - net * .8 + blot * 1.3
    bumps("leaf_x_n.jpg", high, .7)


def font(size, bold=True):
    for name in ("GILB____.TTF", "bahnschrift.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def label():
    """The top of a box of matches: three inks on cheap card, printed in dots that one can count, and none quite in its place."""
    w, h = 1160, 720
    x, y = grid(h, w)
    X, Y = x * w, y * h                                          # from the top, as print is

    def flat(draw):
        im = Image.new("L", (w * 2, h * 2), 0)
        draw(ImageDraw.Draw(im))
        return np.asarray(im.resize((w, h), Image.LANCZOS), np.float64) / 255

    def dots(tone, turn, pitch, ox=0, oy=0):
        """A tone, as dots of one size apart. Where it is full they run together."""
        a = math.radians(turn)
        u, v = ((X + ox) * math.cos(a) + (Y + oy) * math.sin(a)) / pitch, (-(X + ox) * math.sin(a) + (Y + oy) * math.cos(a)) / pitch
        cell = (np.cos(TAU * u) + np.cos(TAU * v)) / 4 + .5
        tone = np.roll(tone, (oy, ox), (0, 1))
        return smooth(-.10, .10, tone - 1 + cell + (tone > .985) * 1.0) * (tone > .015)

    def words(d):
        big, small = font(150), font(66)
        for text, f_, yy in (("SAFETY MATCHES", big, 158), ("AVERAGE CONTENTS 45", small, 1318)):
            gap = 14
            wide = sum(d.textlength(c, font=f_) + gap for c in text) - gap
            xx = w - wide / 2
            for c in text:
                d.text((xx, yy), c, font=f_, fill=255, anchor="lm")
                xx += d.textlength(c, font=f_) + gap
    letters = flat(words)
    rule = np.zeros((h, w))
    for inset, wide in ((22, 7), (35, 2.5)):
        d = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y)) - inset
        rule = np.maximum(rule, smooth(wide / 2 + 1, wide / 2 - .5, np.abs(d)))
    frame = (np.minimum(X, w - X) > 60) & (Y > 130) & (Y < 612)  # the picture
    cx, cy, R = w * .5, 470, 190
    rad, ang = np.hypot(X - cx, Y - cy), np.arctan2(cy - Y, X - cx)
    hill = 470 + 40 * np.sin(X / 170 + 1) + 22 * np.sin(X / 61)
    near = 530 + 30 * np.sin(X / 230 + 4)
    sun = (rad < R) & (Y < hill)
    ray = (rad > R * 1.14) & (np.sin(ang * 22) > .1) & (Y < hill)
    red = np.where(sun, 1.0, np.where(ray, np.clip(1.05 - (rad - R) / 420, .12, .9), 0)) * frame
    red = np.where((Y < hill) & ~sun & ~ray & frame, np.clip(.30 - (Y - 118) / 1500, .05, .3), red)
    blue = np.where((Y > hill) & (Y < near), .22 + .0052 * (Y - hill), np.where(Y >= near, np.clip(.94 - .0018 * (Y - near), .5, 1), 0)) * frame
    hare = flat(lambda d: [d.ellipse([q * 2 for q in b], fill=255) for b in ((746, 470, 856, 560), (828, 432, 890, 492), (738, 508, 764, 534), (832, 372, 850, 446), (854, 376, 872, 446), (766, 536, 850, 566))])
    edge_ = np.maximum(rule, np.where(frame, 0, 0))
    border = np.where(frame, 0, 1.0)
    card = paint("#d9c9a4", "#ece0c2", .6 + .10 * cloud(h, w, 1.2, 4, 200) + .06 * cloud(h, w, .4, 40, 9999, (6, 1)))
    ink_blue = np.maximum(dots(blue, 45, 10), np.maximum(dots(border, 45, 10), hare > .5))
    ink_blue = ink_blue * (1 - np.clip(np.maximum(letters, edge_), 0, 1))        # the letters are the card
    ink_red = dots(red, 15, 10, 3, 2)
    pin = smooth(1.5, 2.2, cloud(h, w, .5, 60, 400))              # where the ink did not take
    ink_blue, ink_red = ink_blue * (1 - .55 * pin), ink_red * (1 - .55 * pin)
    a = card * lerp(np.ones(3), hexed("#df5532"), (ink_red * .93)[..., None])
    a = a * lerp(np.ones(3), hexed("#2c5872"), (ink_blue * .95)[..., None])
    edge = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    wear = smooth(17, 2, edge + 5.5 * cloud(h, w, 1.1, 6, 160)) * .85 + .6 * strokes(h, w, 26, (40, 260), (.8, 2), .05, None, (.3, 1))
    a = lerp(a, hexed("#e6dabd"), np.clip(wear, 0, 1)[..., None])
    a = a * (1 - .12 * smooth(.6, 2, cloud(h, w, 1.9, 1, 8)))[..., None]
    keep("label_big_x.jpg", a[::-1], 90)


def ruler():
    """Seventeen centimetres of a school ruler, box and black ink."""
    w, h = 2048, 358
    x, y = grid(h, w)
    fibre, long_ = cloud(h, w, .5, 20, 9999, (30, 1)), cloud(h, w, 1.4, 2, 90, (14, 1))
    a = paint("#c99a55", "#eccb8c", .62 + .13 * long_ + .05 * fibre + .08 * cloud(h, w, 1.8, 1, 6))
    im = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(im)
    f_ = font(108, False)
    for k in range(0, 171):
        xx = (24 + k * 11.76) * 2
        long = 128 if k % 10 == 0 else 96 if k % 5 == 0 else 62
        d.rectangle([xx - 2.6, 0, xx + 2.6, long * 2], fill=255)
        if k % 10 == 0 and 0 < k < 170:
            d.text((xx, 312), str(k // 10), font=f_, fill=255, anchor="mm")
    ink = np.asarray(im.resize((w, h), Image.LANCZOS), np.float64)[::-1] / 255
    rub = np.clip(1 - .75 * smooth(.7, 2, cloud(h, w, 1.1, 5, 200)), 0, 1)
    a = lerp(a, hexed("#241a14"), (ink * .9 * rub)[..., None])
    stain = strokes(h, w, 12, (60, 240), (1, 2.4), .1, None, (.4, 1))
    keep("ruler_big_x.jpg", lerp(a, hexed("#54648a"), (stain * .5)[..., None]), 90)


def coins():
    """Heads and tails, side by side, struck by nobody that ever was: a hare, and an oak twig."""
    n = 512
    im = Image.new("L", (n * 4, n * 2), 0)
    d = ImageDraw.Draw(im)
    s = 2

    def oval(cx, cy, rx, ry, turn, v):
        t = np.linspace(0, TAU, 40)
        c, k = math.cos(turn), math.sin(turn)
        d.polygon([((cx + rx * math.cos(q) * c - ry * math.sin(q) * k) * s, (cy + rx * math.cos(q) * k + ry * math.sin(q) * c) * s) for q in t], fill=int(v))
    for side in (0, 1):
        o = side * n
        for k in range(60):
            a = TAU * k / 60
            oval(o + 256 + math.cos(a) * 222, 256 + math.sin(a) * 222, 6, 6, 0, 150)
    # Its head, looking left, ears laid back.
    for q in ((285, 395, 105, 70, .3, 150), (262, 300, 92, 66, -.12, 205), (196, 312, 40, 34, 0, 200), (338, 190, 30, 104, .62, 175), (300, 180, 27, 100, .40, 210), (345, 178, 13, 78, .62, 130), (306, 172, 12, 76, .40, 160)):
        oval(*q)
    oval(238, 284, 15, 12, 0, 120); oval(236, 283, 10, 8, 0, 250); oval(162, 306, 9, 7, 0, 130)
    for k in range(3):
        d.line([(196 * s, (322 + k * 7) * s), (120 * s, (318 + k * 20) * s)], fill=150, width=4)
    o = n
    d.line([((o + 150) * s, 400 * s), ((o + 250) * s, 300 * s), ((o + 370) * s, 130 * s)], fill=170, width=20, joint="curve")
    for cx, cy, turn in ((200, 250, -2.5), (330, 330, .25), (285, 170, -2.1), (390, 230, -.3), (360, 120, -1.1)):
        for k in range(5):
            r, wd = (k - 2) * 24, (20, 34, 40, 32, 18)[k]
            oval(o + cx + math.cos(turn) * r, cy + math.sin(turn) * r, 20, wd, turn, 190)
        d.line([((o + cx - math.cos(turn) * 64) * s, (cy - math.sin(turn) * 64) * s), ((o + cx + math.cos(turn) * 60) * s, (cy + math.sin(turn) * 60) * s)], fill=120, width=6)
    oval(o + 215, 385, 26, 36, -.5, 230); oval(o + 200, 408, 32, 18, -.5, 150)
    d.text(((o + 352) * s, 392 * s), "1931", font=font(92, False), fill=200, anchor="mm")
    high = np.asarray(im.resize((n * 2, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(3.2)), np.float64)[::-1] / 255
    x, y = grid(n, n * 2)
    low = np.asarray(Image.fromarray((np.clip(high, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(11)), np.float64) / 255
    corner = np.clip((low - high) * 3.2, 0, 1)                    # where a thumb never gets to
    rad = np.hypot((x * 2 % 1) - .5, y - .5) * 2
    rim = smooth(.86, .97, rad)
    haze, scratch = cloud(n, n * 2, 1.7, 1, 30), strokes(n, n * 2, 160, (30, 200), (.5, 1.2), .04, None, (.2, 1))
    tone = .66 + .30 * np.clip(high, 0, 1) - .40 * corner - .16 * rim + .07 * haze + .08 * scratch
    a = np.dstack([tone] * 3)
    green = np.clip(corner * 1.4 + rim * .5, 0, 1) * smooth(.3, 1.6, haze)
    keep("coins_c.jpg", lerp(a, np.array([.40, .62, .52]), (green * .75)[..., None]))
    bumps("coins_n.jpg", high * 15 + haze * .25 - scratch * .5, .8)


ALL = [pine, aspen, lime, gnaw, wound, twist, braid, knit, fuzz, leather, checks, satin, worn, enamel, crumb, patina, dimple, pulp, striker, bulb, leaf, label, ruler, coins]
if __name__ == "__main__":
    for f in ALL:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            dice = np.random.default_rng([406, sum(map(ord, f.__name__))])   # so that one can be made again alone
            f()
