"""Draws the sheet that the food in the burrow wears: labels, skins, plaited straw, bristles, soup. Run by hand; what it writes is kept.

    uv run --with pillow --with numpy Art/rooms/Burrow/pantry.py

CELLS says what is where, in pixels from the top left. Burrow.py has the same list."""
import math
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/Burrow/Textures/burrow_pantry_x.jpg"
CELLS = dict(carrots=(0, 0, 1024, 384), peas=(1024, 0, 1024, 384), tomatoes=(0, 384, 1024, 384), corn=(1024, 384, 1024, 384),
             turnip=(0, 768, 768, 512), onion=(768, 768, 768, 512), garlic=(1536, 768, 512, 512), braid=(0, 1280, 2048, 128),
             soup=(0, 1408, 640, 640), broth=(640, 1408, 640, 640), bristle=(1280, 1408, 384, 640), shell=(1664, 1408, 384, 320), plain=(1664, 1728, 384, 160), gills=(1664, 1888, 384, 160))
rng = random.Random(7)
gen = np.random.default_rng(7)
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
hexa = lambda c: "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in c)
smooth = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))


def lay(a, b, f):
    """Colour b over a, as much of it as f says at each point."""
    a = a if isinstance(a, np.ndarray) and a.ndim == 3 else np.broadcast_to(rgb(a) if isinstance(a, str) else a, (*f.shape, 3)).copy()
    b = rgb(b) if isinstance(b, str) else b
    return a + (b - a) * np.clip(f, 0, 1)[..., None]


def cloud(w, h, across, up, octaves=3):
    """Noise from -1 to 1 that goes on where it began, left to right."""
    out, k, total = np.zeros((h, w)), 1.0, 0
    for o in range(octaves):
        gx, gy = max(2, round(across * 2 ** o)), max(2, round(up * 2 ** o))
        g = gen.uniform(-1, 1, (gy + 3, gx))
        g = np.concatenate([g[:, -2:], g, g[:, :3]], 1).astype("f4")
        im = Image.fromarray(g).resize((round((gx + 5) * w / gx), round((gy + 3) * h / gy)), Image.BICUBIC)
        x, y = round(2 * w / gx), round(1 * h / gy)
        out += np.asarray(im)[y:y + h, x:x + w] * k
        total += k
        k *= .5
    return out / total * 1.6


def up_(w, h):
    """How far up each point is, 0 at the bottom."""
    return np.broadcast_to(np.linspace(1, 0, h)[:, None], (h, w))


# -- skins ----------------------------------------------------------------------------------------------------
def turnip(w, h):
    v, fine = up_(w, h), cloud(w, h, 90, 3, 3)
    a = lay("#efe6cc", "#fbf5e4", .5 + .6 * cloud(w, h, 6, 4))
    a = lay(a, "#d9cba4", .35 * smooth((.22 - v) / .2) + .10 * fine)
    blush = smooth((v - .50 - .055 * cloud(w, h, 14, 2, 4) - .025 * fine) / .15)
    a = lay(a, "#a8497f", blush * .92)
    a = lay(a, "#7a2a63", smooth((v - .66) / .22) * (.62 + .35 * cloud(w, h, 10, 5)))
    a = lay(a, "#93974e", smooth((v - .90) / .06) * .75)
    a = lay(a, "#6e5a35", smooth((v - .965) / .03) * .8)
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(150):  # the little scars that run round it
        x, y, l = rng.uniform(0, w), h * (1 - rng.betavariate(1.6, 1.7)), rng.uniform(6, 34)
        for o in (-w, 0, w):
            d.line([(x + o, y), (x + o + l * .5, y + rng.uniform(-1.5, 1.5)), (x + o + l, y)], fill=(120, 84, 62, rng.randint(26, 90)), width=rng.choice((1, 1, 2)))
    return im


def onion(w, h):
    v = up_(w, h)
    a = lay("#b9692c", "#cf8a42", .5 + .6 * cloud(w, h, 4, 2, 2))
    a = lay(a, "#a34f1e", smooth(.15 + .8 * cloud(w, h, 7, 1, 2)) * .45)
    u = np.arange(w)[None, :] / w
    for i in range(34):  # veins from the root to the neck, each two hairs apart
        at, bow = (i + rng.uniform(-.25, .25)) / 34, rng.uniform(-.006, .006)
        off = np.abs((u - at - bow * np.sin(v * math.pi) + .5) % 1 - .5) * w
        a = lay(a, "#7c3614", smooth((1.9 - off) / 1.6) * rng.uniform(.10, .42))
        a = lay(a, "#f0bd78", smooth((2.2 - np.abs(off - 3.6)) / 2) * .12)
    a = lay(a, "#efc07a", smooth((cloud(w, h, 150, 1.4, 2) - .25) / .5) * .25)
    a = lay(a, "#7c4a22", smooth((.10 - v) / .09) * .8)
    dry = smooth((v - .72) / .16)
    a = lay(a, "#cfa467", dry * .85)
    a = lay(a, "#7e5427", dry * smooth(.1 + cloud(w, h, 48, 1.5, 2)) * .8)
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def garlic(w, h):
    v = up_(w, h)
    u = np.linspace(0, 1, w, endpoint=False)[None, :]
    a = lay("#f3ecdc", "#e0d3bd", .4 + .6 * cloud(w, h, 6, 3))
    lobe = np.abs(np.sin(u * math.pi * 5)) * np.ones_like(v)  # between two cloves
    mid = smooth((v - .06) / .14) * smooth((.74 - v) / .2)
    a = lay(a, "#a98d78", smooth((.30 - lobe) / .30) * mid * .60)
    a = lay(a, "#b58aa4", smooth((cloud(w, h, 46, 1, 2) - .12) / .5) * .55 * mid)
    a = lay(a, "#fffaf0", smooth((cloud(w, h, 80, 1.2, 2) - .2) / .5) * .5)
    a = lay(a, "#8d7552", smooth((.07 - v) / .06) * .85)
    a = lay(a, "#d3bd93", smooth((v - .74) / .2) * .8)
    a = lay(a, "#9a7f55", smooth((v - .74) / .2) * smooth(cloud(w, h, 40, 1, 2)) * .7)
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def braid(w, h):
    """A flat plait: straws that come from both edges and go under each other along the middle. It has no ends."""
    n = 32
    x, y = np.meshgrid(np.arange(w) / w * n, (np.arange(h) + .5) / h)
    side = y > .5
    s = np.abs(y - .5) * 2
    q = x + s * .95 + side * .5
    which, t = np.floor(q).astype(int) % n, q % 1
    tone = gen.uniform(0, 1, (2, n))[side.astype(int), which]
    a = lay("#e2bd74", "#f3dca0", tone)
    a = lay(a, "#c08f45", smooth((gen.uniform(0, 1, (2, n))[side.astype(int), which] - .72) / .1) * .55)
    fibre = np.sin((t * 9 + tone * 6) * math.pi * 2) * .5 + .5
    a = lay(a, "#a87a3a", fibre * .20)
    a = a * (.40 + .60 * np.clip(np.sin(math.pi * t), 0, 1) ** .45)[..., None]
    a = a * (.62 + .38 * smooth(s / .10))[..., None] * (.45 + .55 * smooth((1 - s) / .14))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def bristle(w, h):
    v = up_(w, h)
    k = cloud(w, h, 80, 1.3, 2)
    a = lay("#c99a56", "#edcc8c", .5 + 1.1 * cloud(w, h, 50, 1, 2))
    a = lay(a, "#7c5528", smooth((k - .05) / .35) * .85)
    a = lay(a, "#33200f", smooth((k - .42) / .3) * .9)
    a = lay(a, "#4a3420", smooth((.10 - v) / .10) * .6)  # v is 0 at the ends, that have been in the ashes
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def gills(w, h):
    """Thin and close, pale at their edges; white, for the room gives them their colour."""
    x = np.arange(w) / w
    fold = .5 + .5 * np.cos(2 * np.pi * x * 48 + 1.3 * np.sin(2 * np.pi * x * 5) + .7 * np.sin(2 * np.pi * x * 11))
    tone = np.repeat((.62 + .38 * fold ** .7)[None, :], h, 0)
    return Image.fromarray(np.repeat((tone * 255)[:, :, None], 3, 2).astype("uint8"))


def shell(w, h, speckled=True):
    a = lay("#ffffff", "#efe7dc", .3 + .5 * cloud(w, h, 5, 5))
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    if speckled:
        d = ImageDraw.Draw(im, "RGBA")
        for i in range(520):
            x, y, s = rng.uniform(0, w), rng.uniform(0, h), rng.choice((.8, .8, 1.2, 1.2, 1.9))
            for o in (-w, 0, w):
                d.ellipse((x + o - s, y - s, x + o + s, y + s), fill=(150, 92, 52, rng.randint(20, 105)))
    return im


# -- soup -----------------------------------------------------------------------------------------------------
def bowlful(w, h, raw):
    y, x = np.mgrid[0:h, 0:w]
    x, y = (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1
    far, a_ = np.hypot(x, y), np.arctan2(y, x)
    if raw:
        a = lay("#d9bf72", "#ecdc9f", .5 + .8 * cloud(w, h, 5, 5))
        a = lay(a, "#b98f3d", smooth((far - .80) / .2) * .7)
    else:
        a = lay("#d9691c", "#ec8a30", .5 + .5 * cloud(w, h, 5, 5, 2))
        a = lay(a, "#b04c10", smooth((far - .80) / .2) * .75)
        a = lay(a, "#f6a850", smooth(.3 + cloud(w, h, 90, 90, 2)) * .16)
        # Cream, let in from a spoon while the spoon went round.
        cream = np.zeros((h, w))
        for i in range(520):
            t = i / 520
            q, rad = .6 + t * 9.4, .10 + .52 * t
            wide = .050 * math.sin(math.pi * min(1, t * 1.02 + .03)) ** .6 * (1 + .35 * math.sin(q * 3.1))
            cream = np.maximum(cream, smooth((wide - np.hypot(x - .04 - math.cos(q) * rad, y + .03 - math.sin(q) * rad * .94)) / .030))
        a = lay(a, "#fff0cf", cream * .88)
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    big = im.resize((w * 2, h * 2), Image.LANCZOS)
    d = ImageDraw.Draw(big, "RGBA")
    spot = lambda: (lambda q, k: (w + math.cos(q) * k * w, h + math.sin(q) * k * h))(rng.uniform(0, 6.28), math.sqrt(rng.random()) * .86)
    for i in range(70 if raw else 46):  # fat, in eyes
        (cx, cy), s = spot(), rng.uniform(4, 22) * (1.3 if raw else .8)
        d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=(255, 226, 130, 50) if raw else (255, 190, 90, 60), outline=(150, 96, 24, 120) if raw else (150, 60, 10, 90), width=2)
        d.ellipse((cx - s * .45, cy - s * .55, cx - s * .1, cy - s * .2), fill=(255, 250, 220, 120))
    for i in range(34 if raw else 64):  # parsley, chopped
        (cx, cy), s, q = spot(), rng.uniform(7, 17), rng.uniform(0, 6.28)
        leaf = [(cx + math.cos(q + k * 6.28 / 7) * s * rng.uniform(.35, 1), cy + math.sin(q + k * 6.28 / 7) * s * rng.uniform(.35, 1)) for k in range(7)]
        d.polygon(leaf, fill=rng.choice(((74, 112, 40, 255), (100, 140, 54, 255), (52, 88, 34, 255))))
        d.line([leaf[0], (cx, cy)], fill=(150, 176, 92, 200), width=2)
    for i in range(90):  # and pepper
        (cx, cy), s = spot(), rng.uniform(1.2, 3.4)
        d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=(48, 26, 14, 210))
    return big.resize((w, h), Image.LANCZOS)


# -- labels ---------------------------------------------------------------------------------------------------
def shaded(im, poly, base, light, dark, way=(-.5, -.8), soft=16):
    """A shape filled in, lighter towards one side, with a line round it."""
    m = Image.new("L", im.size)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    x0, y0, x1, y1 = m.getbbox()
    box = (max(0, x0 - 40), max(0, y0 - 40), min(im.width, x1 + 40), min(im.height, y1 + 40))
    m = m.crop(box)
    shift = lambda k: np.asarray(m.filter(ImageFilter.GaussianBlur(soft)).transform(m.size, Image.AFFINE, (1, 0, k * way[0] * soft, 0, 1, k * way[1] * soft)), float) / 255
    here = np.asarray(m, float) / 255
    a = np.asarray(im.crop(box), float)
    c = lay(base, light, smooth((shift(-1.2) - shift(1.2)) * 1.6))
    c = lay(c, dark, smooth((shift(1.2) - shift(-1.2)) * 1.6))
    im.paste(Image.fromarray(np.clip(a + (c - a) * here[..., None], 0, 255).astype("uint8")), box[:2])
    ImageDraw.Draw(im).line([*poly, poly[0]], fill=dark, width=3, joint="curve")


def circle(cx, cy, a, b=None, n=60, wob=0):
    return [(cx + math.cos(6.2832 * i / n) * a * (1 + wob * math.sin(18.85 * i / n)), cy + math.sin(6.2832 * i / n) * (b or a)) for i in range(n)]


def frond(d, x, y, turn, long_, c):
    """Carrot tops, as an engraver does them."""
    for i in range(1, 15):
        t = i / 14
        q = turn + .25 * t
        px, py = x + math.cos(q) * long_ * t, y + math.sin(q) * long_ * t
        l = long_ * .26 * math.sin(math.pi * (.18 + .80 * t))
        for s in (-1, 1):
            e = (px + math.cos(q + s * .9) * l, py + math.sin(q + s * .9) * l)
            d.line([(px, py), e], fill=c, width=5)
            for k in (.45, .75):
                m = (px + (e[0] - px) * k, py + (e[1] - py) * k)
                d.line([m, (m[0] + math.cos(q + s * .25) * l * .34, m[1] + math.sin(q + s * .25) * l * .34)], fill=c, width=4)
    d.line([(x, y), (x + math.cos(turn + .12) * long_ * .5, y + math.sin(turn + .12) * long_ * .5), (x + math.cos(turn + .25) * long_, y + math.sin(turn + .25) * long_)], fill="#7f9c3c", width=6)


def root_(im, x, y, turn, long_, fat):
    side = lambda t: fat * (1 - t) ** .62 * min(1, (t + .02) / .10) ** .5
    p = lambda t, s: (x + math.cos(turn) * long_ * t - math.sin(turn) * side(t) * s, y + math.sin(turn) * long_ * t + math.cos(turn) * side(t) * s)
    ts = [i / 24 for i in range(25)]
    shaded(im, [p(t, 1) for t in ts] + [p(t, -1) for t in ts[::-1]], "#e4731f", "#ffb35c", "#8a3710", (.2, -.9), 14)
    d = ImageDraw.Draw(im)
    for t in (.12, .22, .30, .41, .52, .66, .78):
        s0 = rng.uniform(-.8, .1)
        d.line([p(t, s0), p(t + .012, s0 + rng.uniform(.4, .8))], fill="#a84813", width=3)


def pea_pod(im, x, y, turn, k=1):
    spin = lambda px, py: (x + (px * math.cos(turn) - py * math.sin(turn)) * k, y + (px * math.sin(turn) + py * math.cos(turn)) * k)
    bow = lambda t: -46 * math.sin(math.pi * t)
    ts = [i / 20 for i in range(21)]
    fat = lambda t: 50 * math.sin(math.pi * min(1, .02 + .97 * t)) ** .55
    shaded(im, [spin(-210 + 420 * t, bow(t) - fat(t)) for t in ts] + [spin(-210 + 420 * t, bow(t) + fat(t)) for t in ts[::-1]], "#5e8f36", "#a5c961", "#2c4f1e", (.1, -.9), 12)
    d = ImageDraw.Draw(im)
    d.polygon([spin(-170 + 340 * t, bow(t) - fat(t) * .52) for t in ts] + [spin(-170 + 340 * t, bow(t) + fat(t) * .52) for t in ts[::-1]], fill="#35591f")
    for i in range(7):
        t = .13 + .74 * i / 6
        s = 25 + 8 * math.sin(math.pi * t)
        shaded(im, [spin(-190 + 380 * t + px, bow(t) + py) for px, py in circle(0, 0, s, n=30)], "#8bb93f", "#dcec94", "#476f22", (-.6, -.7), 8)
    d.line([spin(-206, 0), spin(-238, -14), spin(-262, -4)], fill="#4c7a2c", width=9)


def tomato(im, x, y, s):
    shaded(im, circle(x, y, s, s * .86, wob=.02), "#cf3a22", "#ff9270", "#701709", (-.5, -.7), 24)
    d = ImageDraw.Draw(im)
    for i in range(6):
        q = i * 1.047 + .3
        tip = (x + math.cos(q) * s * .56, y - s * .50 + math.sin(q) * s * .26 + 8)
        side = (math.sin(q) * s * .09, -math.cos(q) * s * .06)
        d.polygon([(x - side[0], y - s * .52 - side[1]), tip, (x + side[0], y - s * .52 + side[1])], fill="#4f7d2f", outline="#2c4a1a")
    d.line([(x, y - s * .52), (x + s * .06, y - s * .84)], fill="#3f6626", width=12)


def cob(im, x, y, turn, long_, fat):
    spin = lambda px, py: (x + px * math.cos(turn) - py * math.sin(turn), y + px * math.sin(turn) + py * math.cos(turn))
    ts = [i / 24 for i in range(25)]
    side = lambda t: fat * math.sin(math.pi * (.14 + .85 * t)) ** .45
    shaded(im, [spin(long_ * (t - .5), side(t)) for t in ts] + [spin(long_ * (t - .5), -side(t)) for t in ts[::-1]], "#eab63c", "#fff0a6", "#8f5a12", (.1, -.9), 18)
    d = ImageDraw.Draw(im)
    for j in range(-3, 4):
        for i in range(21):
            t = .03 + .94 * (i + .5 * (j % 2)) / 21
            px, py, e = long_ * (t - .5), math.sin(j / 3.6 * 1.45) * side(t), long_ * .020
            f = fat * .115 * math.cos(j / 3.6 * 1.3)
            d.ellipse((*(c - 2 for c in (spin(px, py)[0] - e, spin(px, py)[1] - f - 2)), spin(px, py)[0] + e, spin(px, py)[1] + f + 2), outline="#a86f18", width=2, fill=("#f3c64c", "#ffdc70", "#efbb3e")[(i * 3 + j) % 3])
    for s, bend in ((1, .9), (-1, .8), (1, .45)):
        husk = [spin(-long_ * .52 + long_ * .72 * t, s * (fat * (.25 + bend * math.sin(math.pi * min(1, t * .8 + .1))))) for t in ts]
        back = [spin(-long_ * .52 + long_ * .72 * t, s * (fat * (.25 + bend * math.sin(math.pi * min(1, t * .8 + .1)))) - s * fat * .62 * math.sin(math.pi * t) ** .7) for t in ts[::-1]]
        shaded(im, husk + back, "#7fa04a", "#c9dc8e", "#3d5a22", (.1, -.9), 12)


def label(kind, field, light, dark):
    """What goes round a tin: the same picture front and back, so that one of them is always to be seen."""
    W, H = 1024, 768  # half of it, at twice the size
    im = Image.new("RGB", (W, H), field)
    d = ImageDraw.Draw(im)
    for i in range(48):  # rays
        q = i * 6.2832 / 48
        d.polygon([(W / 2, H / 2), (W / 2 + math.cos(q) * 900, H / 2 + math.sin(q) * 900), (W / 2 + math.cos(q + .065) * 900, H / 2 + math.sin(q + .065) * 900)], fill=hexa(rgb(field) * .90))
    for y in (0, H - 74):
        d.rectangle((0, y, W, y + 74), fill=light)
        d.rectangle((0, 82 if y == 0 else H - 88, W, 88 if y == 0 else H - 82), fill=light)
        for i in range(16):
            cx = (i + .5) * W / 16
            d.polygon([(cx - 22, y + 37), (cx, y + 15), (cx + 22, y + 37), (cx, y + 59)], fill=field)
            d.ellipse((cx + W / 32 - 6, y + 31, cx + W / 32 + 6, y + 43), fill=dark)
    for grow, c in ((30, dark), (24, light), (8, field), (2, dark), (0, "#f8efd6")):
        d.polygon(circle(W / 2, H / 2, 372 + grow, 246 + grow, 90), fill=c)
    if kind == "carrots":
        for q, l in ((-2.75, 210), (-2.45, 230), (-2.1, 200)):
            frond(d, 372, 318, q, l, "#4c7a2c")
        root_(im, 372, 300, .42, 400, 56)
        root_(im, 356, 338, .78, 340, 50)
        root_(im, 384, 270, .05, 420, 52)
    elif kind == "peas":
        pea_pod(im, 500, 330, -.20, 1.12)
        pea_pod(im, 540, 480, .16, .92)
        for px, py in ((300, 470), (340, 520), (268, 520)):
            shaded(im, circle(px, py, 27, n=30), "#8bb93f", "#dcec94", "#476f22", (-.6, -.7), 8)
    elif kind == "tomatoes":
        tomato(im, 640, 380, 120)
        tomato(im, 405, 400, 142)
    else:
        cob(im, 530, 350, -.30, 520, 82)
    a = np.asarray(im, float) * (1 + .035 * cloud(W, H, 60, 45, 2))[..., None]
    a = a * np.array([1, .985, .94]) * (1 + .03 * cloud(W, H, 3, 2))[..., None]  # it was printed a while ago
    half = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).resize((512, 384), Image.LANCZOS)
    both = Image.new("RGB", (1024, 384))
    both.paste(half, (0, 0)); both.paste(half, (512, 0))
    d = ImageDraw.Draw(both, "RGBA")
    d.rectangle((0, 0, 3, 384), fill=(60, 40, 24, 120))  # where its two ends are pasted over each other
    return both


if __name__ == "__main__":
    page = Image.new("RGB", (2048, 2048), "#b08a5a")
    drawn = dict(carrots=label("carrots", "#d9672b", "#f4ead0", "#4a2412"), peas=label("peas", "#4f6f62", "#f4ead0", "#1f3228"), tomatoes=label("tomatoes", "#b9382a", "#f4dfa8", "#3d120c"),
                 corn=label("corn", "#5b7a8c", "#f6e3a6", "#22343f"), turnip=turnip(768, 512), onion=onion(768, 512), garlic=garlic(512, 512), braid=braid(2048, 128), soup=bowlful(640, 640, False),
                 broth=bowlful(640, 640, True), bristle=bristle(384, 640), shell=shell(384, 320), plain=shell(384, 160, False), gills=gills(384, 160))
    for name, (x, y, w, h) in CELLS.items():
        assert drawn[name].size == (w, h), name
        page.paste(drawn[name], (x, y))
    page.save(OUT, quality=90)
    print(OUT, OUT.stat().st_size)
