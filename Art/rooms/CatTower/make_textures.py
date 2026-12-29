"""What the cat tower is wound, covered and boxed with. Writes Assets/Udurgh/Rooms/CatTower/Textures.

    uv run --with numpy --with pillow Art/rooms/CatTower/make_textures.py

Everything is arithmetic but two, which are ambientCG's (CC0): the pile of the felt is Carpet013 with its colour taken
out, and the cardboard is Cardboard002. They come from the mirror and are kept in Art/.cache.
"""
import math
import pathlib
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/CatTower/Textures"
CACHE = REPO / "Art/.cache/cattower"
dice = np.random.default_rng(1804)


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


def sisal():
    """Sixteen turns of three-ply rope, lying close. The plies cross each turn at a slant, and are as long as a real lay is: about as
    wide as the rope is thick. CatTower.py has the same wander, where the turns stand out."""
    n, turns = 1024, 16
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    wander = .09 * np.sin(2 * np.pi * (x + .1)) + .05 * np.sin(4 * np.pi * x + 2)
    row = y * turns + wander
    t = (row % 1) - .5
    which = np.floor(row) % turns
    round_ = np.sqrt(np.clip(1 - (t / .5) ** 2, 0, 1))
    shift = dice.uniform(0, 1, turns)[which.astype(int)]
    slant = x * 17 + .85 * np.arcsin(np.clip(t / .5, -1, 1)) / np.pi * 2 * .62
    ply = ((slant + shift + .03 * cloud(n, n, 1.6, 3, 40)) % 1) - .5
    lay = np.sqrt(np.clip(1 - (ply / .54) ** 2, 0, 1))
    hairs = .7 * cloud(n, n, .35, 30, 420, (1.6, 1)) + .5 * cloud(n, n, .5, 60, 460, (1, 3))
    high = round_ * (.66 + .34 * lay) + .030 * hairs
    each = dice.uniform(-.035, .035, turns)[which.astype(int)]
    tone = .38 + .56 * round_ ** .8 * (.58 + .42 * lay ** .8) + .040 * hairs + each + .03 * cloud(n, n, 1.6, 2, 24)
    keep("sisal_c.jpg", np.dstack([tone, tone * (.955 + .02 * round_), tone * (.86 + .05 * round_)]))
    keep("sisal_n.jpg", bumps(high * 7, .55))


def borrowed():
    """The two that are somebody else's."""
    def fetch(file):
        at = CACHE / file
        if not at.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(f"http://cc0.cor.home/packs/ambientcg-materials/{file.split('_')[0]}/{file}", at)
        return np.asarray(Image.open(at).convert("RGB").resize((1024, 1024), Image.LANCZOS), np.float32) / 255
    c = fetch("Carpet013_2K-JPG_Color.jpg").mean(axis=2)
    c = (c - c.mean()) / c.std()
    keep("pile_c.jpg", .84 + .048 * np.clip(c, -2.6, 2.2))
    keep("pile_n.jpg", fetch("Carpet013_2K-JPG_NormalGL.jpg"))
    c = fetch("Cardboard002_2K-JPG_Color.jpg").mean(axis=2)
    c = (c - c.mean()) / c.std()
    tone = .84 + .028 * np.clip(c, -3, 3) + .018 * cloud(1024, 1024, .5, 20, 400) + .015 * cloud(1024, 1024, 2, 1, 8)
    keep("kraft_c.jpg", tone)
    keep("kraft_n.jpg", fetch("Cardboard002_2K-JPG_NormalGL.jpg"))


def flutes():
    """The edge of corrugated card: one wave of paper between two sheets of it."""
    n = 128
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    wave = np.abs(y - .5 - .36 * np.sin(2 * np.pi * x)) / np.sqrt(1 + (.36 * 2 * np.pi * np.cos(2 * np.pi * x)) ** 2)
    paper = np.maximum(np.clip((.062 - wave) * 40, 0, 1), np.clip((np.abs(y - .5) - .405) * 40, 0, 1))
    tone = .16 + .80 * paper
    keep("flutes_c.jpg", np.dstack([tone, tone * .86, tone * .70]))


def paper_on_the_wall():
    """Fans, one over another, each with a bird's foot of lines in it. Quiet: it is six metres of wall."""
    n, across = 1024, 4
    k = 3
    y, x = (np.mgrid[0:n * k // 2, 0:n * k // 2] + .5) / (n * k // 2)
    u, v = x * across, (1 - y) * across * 2
    tone = np.zeros_like(u)
    done = np.zeros_like(u, bool)
    for row in range(-3, across * 2 + 3):  # the lowest lie on top
        cx = np.floor(u - .5 * (row % 2)) + .5 + .5 * (row % 2)
        d = np.hypot(u - cx, (v - row) * .5 * 1.0)
        a = np.arctan2((v - row) * .5, u - cx)
        here = (d < .5) & ~done & (v >= row)
        line = np.zeros_like(u)
        for rad, wide in ((.482, .016), (.40, .007), (.30, .007), (.13, .009)):
            line = np.maximum(line, np.clip((wide - np.abs(d - rad)) / .004, 0, 1))
        ribs = np.abs(((a / np.pi * 9) + .5) % 1 - .5) * np.pi / 9 * d
        line = np.maximum(line, np.clip((.0052 - ribs) / .004, 0, 1) * (d > .13) * (d < .40))
        tone = np.where(here, .10 + line + .10 * (d < .13), tone)
        done |= here
    im = Image.fromarray((np.clip(tone, 0, 1) * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS)
    f = (np.asarray(im, np.float32) / 255)[..., None] * (.86 + .10 * cloud(n, n, 1.6, 2, 60)[..., None]).clip(.5, 1.1)
    ground, ink = np.array((.545, .640, .605)), np.array((.700, .765, .715))
    a = ground * (1 - f) + ink * f
    keep("fans_c.jpg", a + .010 * cloud(n, n, .6, 10, 400)[..., None])


def knit():
    """Stocking stitch: every stitch is a V that stands on the one below."""
    n = 256
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * 4
    high = np.zeros((n, n))
    for down in (-1, 0, 1):
        for s in (-1, 1):
            u, v = (x % 1) - .5, ((4 - y) % 1) - down
            a, b = np.array((s * .06, -.10)), np.array((s * .33, 1.02))
            t = np.clip(((u - a[0]) * (b - a)[0] + (v - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
            d = np.hypot(u - a[0] - t * (b - a)[0], v - a[1] - t * (b - a)[1])
            high = np.maximum(high, np.sqrt(np.clip(1 - (d / .205) ** 2, 0, 1)) * (.72 + .28 * np.sin(np.pi * np.clip(t, 0, 1))))
    hairs = cloud(n, n, .4, 10)
    keep("knit_c.jpg", .46 + .50 * high + .025 * hairs)
    keep("knit_n.jpg", bumps(high * 6 + hairs * .12, .34))


def pages():
    """The edge of a closed book."""
    n = 256
    lines = cloud(n, n, .2, 24, 110, (12, 1)) * .5 + .5 * cloud(n, n, .1, 40, 128, (30, 1))
    keep("pages_c.jpg", .87 + .055 * lines)


def bent(a, b, bow, n=30):
    """Points of an arc from a to b that leans out by bow of its length."""
    (x0, y0), (x1, y1) = a, b
    return [(x0 + (x1 - x0) * t - (y1 - y0) * bow * 4 * t * (1 - t), y0 + (y1 - y0) * t + (x1 - x0) * bow * 4 * t * (1 - t)) for t in (i / n for i in range(n + 1))]


def pictures():
    """Two for the walls, side by side, chosen by the cat: a goldfish at home, and somebody on a branch."""
    k = 3
    w, h = 512 * k, 640 * k
    both = Image.new("RGB", (w * 2, h))
    p = Image.new("RGB", (w, h), "#143a5c")
    d = ImageDraw.Draw(p)
    P = lambda pts, ox=0: [(ox + x * k, y * k) for x, y in pts]
    d.rectangle([0, 452 * k, w, h], fill="#c79a45")
    d.ellipse([x * k for x in (96, 440, 416, 486)], fill="#a77d33")
    d.ellipse([x * k for x in (82, 150, 430, 476)], fill="#dfeae0")
    d.pieslice([x * k for x in (92, 160, 420, 468)], -8, 188, fill="#7fb7b0")
    d.rectangle([x * k for x in (92, 292, 420, 314)], fill="#7fb7b0")
    d.ellipse([x * k for x in (99, 276, 413, 312)], fill="#a5d0c6")
    d.ellipse([x * k for x in (150, 138, 362, 186)], fill="#f1f4ea")
    d.ellipse([x * k for x in (164, 145, 348, 179)], fill="#24507a")
    for a, b, bow, c in (((190, 452), (176, 330), .14, "#2f6d56"), ((204, 456), (226, 344), -.12, "#1f5b4c"), ((176, 450), (150, 372), .1, "#3f8266")):
        d.polygon(P(bent(a, b, bow) + bent(b, a, bow * .6)), fill=c)
        d.line(P(bent(a, b, bow)), fill=c, width=7 * k, joint="curve")
    d.ellipse([x * k for x in (212, 338, 326, 406)], fill="#e2762f")
    d.polygon(P([(316, 372)] + bent((360, 332), (352, 372), .15) + bent((352, 372), (364, 414), .15)), fill="#d25f26")
    d.polygon(P([(250, 344)] + bent((262, 318), (304, 346), -.12)), fill="#d25f26")
    d.polygon(P([(262, 396), (290, 420), (290, 392)]), fill="#d25f26")
    d.chord([x * k for x in (212, 338, 270, 406)], 90, 270, fill="#ee9a4c")
    d.ellipse([x * k for x in (228, 356, 244, 372)], fill="#fbf3dc")
    d.ellipse([x * k for x in (232, 360, 240, 368)], fill="#1a1d22")
    for x, y, q in ((196, 338, 7), (188, 318, 5), (199, 303, 4)):
        d.ellipse([v * k for v in (x - q, y - q, x + q, y + q)], outline="#eef6ee", width=2 * k)
    d.polygon(P(bent((112, 250), (128, 400), .16) + bent((136, 396), (124, 252), -.13)), fill="#eef4ea")
    both.paste(p, (0, 0))
    p = Image.new("RGB", (w, h), "#efe3c6")
    d = ImageDraw.Draw(p)
    d.ellipse([x * k for x in (70, 90, 330, 350)], fill="#e0a13c")
    d.line(P(bent((-20, 470), (540, 392), -.05)), fill="#4a3524", width=17 * k, joint="curve")
    d.line(P(bent((330, 424), (470, 250), -.1)), fill="#4a3524", width=9 * k, joint="curve")
    for (x, y), turn in (((470, 250), -1.2), ((440, 300), -.2), ((452, 285), -2.4), ((400, 345), -.4), ((410, 338), -2.7), ((120, 455), 1.9), ((70, 452), -1.1), ((500, 392), .9)):
        tip = (x + math.cos(turn) * 62, y + math.sin(turn) * 62)
        d.polygon(P(bent((x, y), tip, .19) + bent(tip, (x, y), .19)), fill="#2c5a44")
    body = bent((170, 262), (330, 432), .20) + bent((330, 432), (188, 356), .28) + bent((188, 356), (170, 262), .10)
    d.polygon(P(bent((292, 398), (398, 500), .03) + bent((372, 512), (276, 420), .03)), fill="#1b3a57")
    d.polygon(P(body), fill="#2c5f86")
    d.polygon(P(bent((166, 310), (318, 430), .02) + bent((318, 430), (190, 362), .28) + bent((190, 362), (166, 310), .10)), fill="#e9c56a")
    d.ellipse([x * k for x in (150, 236, 236, 322)], fill="#2c5f86")
    d.pieslice([x * k for x in (152, 240, 234, 320)], 40, 190, fill="#f4efe0")
    d.polygon(P([(154, 272), (122, 288), (156, 292)]), fill="#1a1d22")
    d.ellipse([x * k for x in (176, 264, 192, 280)], fill="#1a1d22")
    d.ellipse([x * k for x in (180, 267, 185, 272)], fill="#f4efe0")
    d.polygon(P(bent((222, 304), (340, 420), .17) + bent((340, 420), (222, 304), .13)), fill="#1b3a57")
    for x in (246, 268):
        d.line(P([(x, 418 - (x - 246) * .1), (x - 6, 440)]), fill="#1a1d22", width=5 * k)
    both.paste(p, (w, 0))
    a = np.asarray(both.resize((1024, 640), Image.LANCZOS).resize((1024, 1024), Image.BICUBIC), np.float32) / 255
    keep("wall_art_x.jpg", a * (1 + .018 * cloud(1024, 1024, .6, 8, 300)[..., None]))


def combed(clumps, each, long, wide, spread, close, turn, curl):
    """Hairs, drawn one over another in locks that lean down the picture: how light each point is, and how high. The numbers are in
    points of a picture of 1024: how many locks, how many hairs in one, their length and width, how far apart they start and end."""
    n, k = 2048, 2
    side = round(math.sqrt(clumps))
    gy, gx = np.mgrid[0:side, 0:side].reshape(2, -1) * (n / side)
    at = np.stack([gx, gy], 1) + dice.uniform(0, n / side, (side * side, 2))
    lean = turn * cloud(n, n, 2.0, 1, 7)[at[:, 1].astype(int) % n, at[:, 0].astype(int) % n] + dice.normal(0, turn * .35, len(at))
    light, high = np.full((n, n), .60, np.float32), np.zeros((n, n), np.float32)
    order = dice.permutation(len(at))
    steps, across = round(long * k * 1.15), max(3, round(wide * k * 1.4))
    t = np.linspace(0, 1, steps, dtype=np.float32)[None, :, None]
    w = np.linspace(-1, 1, across, dtype=np.float32)[None, None, :]
    for few in np.array_split(order, max(1, len(order) // 220)):
        lock = np.repeat(few, each)
        m = len(lock)
        way = np.stack([np.sin(lean[lock]), np.cos(lean[lock])], 1)
        reach = long * k * np.repeat(dice.uniform(.75, 1.2, len(few)), each) * dice.uniform(.82, 1.08, m)
        root = at[lock] + dice.normal(0, spread * k, (m, 2))
        tip = at[lock] + way * reach[:, None] + dice.normal(0, close * k, (m, 2))
        bow = np.stack([-way[:, 1], way[:, 0]], 1) * (dice.normal(0, curl, m) * reach)[:, None]
        d = tip - root
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
        half = (wide * k / 2 * (1 - .75 * t ** 3)) * w
        p = [(root[:, None, None, i] + (tip - root)[:, None, None, i] * t + bow[:, None, None, i] * 4 * t * (1 - t) + np.array((-d[:, 1], d[:, 0]))[i][:, None, None] * half) for i in (0, 1)]
        ix, iy = (np.floor(q).astype(np.int32) % n for q in p)
        own = (np.repeat(dice.normal(0, .018, len(few)), each) + dice.normal(0, .042, m))[:, None, None]
        tone = .70 + .24 * t ** .7 + own - .07 * w ** 2 - .05 * np.maximum(0, w)
        light[iy, ix] = tone
        high[iy, ix] = np.sin(np.pi * np.clip(t * .8 + .1, 0, 1)) * .8 + .5 * np.sqrt(np.maximum(0, 1 - w ** 2)) + own * 2
    small = lambda a: a.reshape(n // 2, 2, n // 2, 2).mean(axis=(1, 3))
    return small(light), small(high)


def plush():
    """What cat trees are covered in: a nap as long as a finger here, that lies in locks and has been stroked both ways."""
    tone, high = combed(2300, 36, 44, 3.0, 11.5, 9.0, .30, .09)
    stroked = cloud(1024, 1024, 2.2, 1, 9)
    keep("plush_c.jpg", (tone * 1.08 + .028 * stroked).clip(.2, 1), 91)
    keep("plush_n.jpg", bumps(high * 1.3 + .5 * stroked, .48), 91)


def tweed():
    """The sofa: threads as thick as a pencil, over one and under one, and none of them quite as thick as the next."""
    n, m = 1024, 92
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * m
    x, y = x + .16 * cloud(n, n, 1.8, 2, 40), y + .16 * cloud(n, n, 1.8, 2, 40)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fat = lambda: cloud(n, n, 1.2, 4, 60)
    up, across = 1.0 + .10 * fat(), 1.0 + .10 * fat()
    round_ = lambda q, w: np.sqrt(np.clip(1 - (((q % 1) - .5) / (.56 * w)) ** 2, 0, 1))
    first = (i + j) % 2 == 0
    a = round_(x, up) * (.55 + .45 * np.where(first, np.cos(np.pi * ((y % 1) - .5)), 0))
    b = round_(y, across) * (.55 + .45 * np.where(~first, np.cos(np.pi * ((x % 1) - .5)), 0))
    top = a + .10 * first >= b + .10 * ~first
    high = np.where(top, a, b)
    one, two = dice.normal(0, .045, m + 8), dice.normal(0, .045, m + 8)
    fleck = np.where(top, one[i % m], two[j % m])
    pale = (dice.random((m, m)) < .10)[j % m, i % m] * .10
    down, along = cloud(n, n, .5, 60, 460, (1, 5)), cloud(n, n, .5, 60, 460, (5, 1))
    hairs = np.where(top, down, along)
    keep("tweed_c.jpg", .36 + .47 * high ** .8 + fleck + pale * high + .030 * hairs + .020 * cloud(n, n, 1.8, 2, 20), 88)
    keep("tweed_n.jpg", bumps(high * 4.2 + .16 * hairs, .62), 88)


def ply():
    """Yarn, once round and as far along: three strands, twisted."""
    n = 256
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    t = ((3 * x + 3 * y) % 1) - .5
    high = np.sqrt(np.clip(1 - (t / .54) ** 2, 0, 1))
    hairs = cloud(n, n, .6, 12, 110)
    keep("ply_c.jpg", .34 + .58 * high ** 1.1 + .035 * hairs)
    keep("ply_n.jpg", bumps(high * 5 + .22 * hairs, .5))


def kilim():
    """A flat rug: the wool goes over and under cords that nobody sees, and packs down into ribs."""
    n, ribs, picks = 1024, 34, 112
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    u = x * ribs + .10 * cloud(n, n, 2, 1, 12)
    rib = np.floor(u).astype(int) % ribs
    v = y * picks + .5 * (rib % 2) + .22 * cloud(n, n, 1.6, 2, 30) + .9 * np.abs((u % 1) - .5)
    pick = np.floor(v).astype(int) % picks
    high = np.sqrt(np.clip(1 - (((u % 1) - .5) / .56) ** 2, 0, 1)) * (.62 + .38 * np.sqrt(np.clip(1 - (((v % 1) - .5) / .56) ** 2, 0, 1)))
    hairs = cloud(n, n, .5, 40, 460, (4, 1))
    bands = dice.normal(0, .014, picks)[pick] + dice.normal(0, .017, (picks, ribs))[pick, rib]
    keep("kilim_c.jpg", .52 + .40 * high ** .9 + bands + .022 * hairs + .015 * cloud(n, n, 1.8, 2, 16), 88)
    keep("kilim_n.jpg", bumps(high * 4 + .12 * hairs, .55), 88)


def paint():
    """The third coat of gloss on old wood: the brush went along it, and something settled in it before it was dry."""
    n = 1024
    brush = cloud(n, n, 1.1, 3, 420, (16, 1))
    old = cloud(n, n, 1.9, 1, 14, (2, 1))
    y, x = np.mgrid[0:n, 0:n]
    nibs = np.zeros((n, n))
    for cx, cy, q in zip(dice.integers(0, n, 70), dice.integers(0, n, 70), dice.uniform(1.4, 3.4, 70)):
        d = np.hypot((x - cx + n / 2) % n - n / 2, (y - cy + n / 2) % n - n / 2)
        nibs = np.maximum(nibs, np.exp(-(d / q) ** 2))
    tone = .925 + .005 * brush + .012 * old - .07 * nibs
    keep("gloss_c.jpg", np.dstack([tone, tone * (.994 + .003 * old), tone * (.972 + .010 * old)]))
    keep("gloss_n.jpg", bumps(brush * .20 + old * 2.6 + nibs * 2.0, .40))


if __name__ == "__main__":
    import sys
    every = (sisal, borrowed, flutes, paper_on_the_wall, knit, pages, pictures, plush, tweed, ply, kilim, paint)
    for make in every:
        if len(sys.argv) < 2 or make.__name__ in sys.argv[1:]:   # some of them by name, or all
            make()
