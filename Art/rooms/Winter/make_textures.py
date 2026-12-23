"""What the Christmas tree wears, drawn: run with
    uv run --no-project --with pillow python Art/rooms/Winter/make_textures.py

needles_cut.png   sprays of fir to cut out, stalk at the bottom:
                  left half a branching spray | top right three fingers | bottom right two single twigs
wrap_big.jpg      eight wrapping papers, four across and two up
"""
import math
import pathlib
import random

from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/Winter/Textures"
OUT.mkdir(parents=True, exist_ok=True)
S, K = 1024, 3
rng = random.Random(12)


def blend(a, b, f):
    return tuple(int(x + (y - x) * max(0, min(1, f))) for x, y in zip(a, b))


class Cell:
    """A box of the sheet in pixels, drawn with y up."""

    def __init__(self, image, x, y, w, h):
        self.d, self.x, self.y, self.w, self.h = ImageDraw.Draw(image), x, y, w, h

    def at(self, p):
        return ((self.x + p[0]) * K, (S - self.y - p[1]) * K)

    def stick(self, a, b, w0, w1, c):
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2
        nx, ny = math.cos(ang), math.sin(ang)
        self.d.polygon([self.at(q) for q in ((a[0] + nx * w0, a[1] + ny * w0), (b[0] + nx * w1, b[1] + ny * w1), (b[0] - nx * w1, b[1] - ny * w1), (a[0] - nx * w0, a[1] - ny * w0))], fill=(*c, 255))

    def needle(self, p, ang, ln, c, wide=2.5):
        """A flat needle, blunt at the end, with a paler line down it."""
        q = lambda f, s: self.at((p[0] + math.cos(ang) * ln * f - math.sin(ang) * s, p[1] + math.sin(ang) * ln * f + math.cos(ang) * s))
        self.d.polygon([q(0, wide * .4), q(.3, wide), q(.86, wide * .85), q(1, 0), q(.86, -wide * .85), q(.3, -wide), q(0, -wide * .4)], fill=(*c, 255))
        self.d.line([q(.12, 0), q(.8, 0)], fill=(*blend(c, (196, 220, 180), .28), 255), width=K)

    def twig(self, points, ln, young=.0, step=5.4):
        """Needles in three ranks along a bent twig: behind it, to the sides, and lying over it."""
        path, total = [], 0
        for a, b in zip(points, points[1:]):
            n = max(2, int(math.dist(a, b) / step))
            path += [((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n), math.atan2(b[1] - a[1], b[0] - a[0])) for i in range(n)]
        path.append((points[-1], path[-1][1]))
        m = len(path)
        size = lambda f: ln * (.72 + .28 * math.sin(math.pi * min(1, f * 1.05 + .12))) * (1 - .32 * max(0, f - .8) / .2)
        deep, green, fresh = (27, 66, 41), (70, 121, 70), (142, 182, 116)
        for i, (p, t) in enumerate(path):
            f = i / m
            for s in (-1, 1):
                self.needle(p, t + s * rng.uniform(.62, 1.02), size(f) * rng.uniform(.86, 1.04), blend(deep, green, rng.uniform(0, .35)), 2.7)
        self.stick(points[0], points[1], 3.6, 3.0, (96, 72, 50))
        for a, b in zip(points[1:], points[2:]):
            self.stick(a, b, 3.0, 2.2, (104, 80, 54))
        for i, (p, t) in enumerate(path):
            f = i / m
            c = lambda lo, hi: blend(blend(deep, green, rng.uniform(lo, hi)), fresh, young * .5 + max(0, f - .62) * rng.uniform(.5, 1.5))
            for s in (-1, 1):
                self.needle(p, t + s * rng.uniform(.5, .92), size(f) * rng.uniform(.82, 1.0), c(.5, 1.0))
            if i % 2 == 0:
                self.needle(p, t + rng.uniform(-.34, .34), size(f) * rng.uniform(.5, .72), c(.75, 1.15))
        for a in (-.42, -.14, .16, .4):
            self.needle(path[-1][0], path[-1][1] + a, ln * rng.uniform(.6, .8), blend(green, fresh, rng.uniform(.4, 1)))


def spray(cell, w, h, pairs, ln, low=.09, spread=.86):
    """A flat, branching spray: side twigs one after the other, longest a third of the way up."""
    bow = [(w * .5, 2), (w * .492, h * .3), (w * .505, h * .62), (w * .5, h * .955)]
    side = []
    for i in range(pairs * 2):
        f = low + (.80 - low) * i / (pairs * 2 - 1)
        s = -1 if i % 2 else 1
        r = w * .47 * (1 - f) ** .62 * (1.12 if .15 < f < .5 else .92) * rng.uniform(.88, 1.04)
        a = math.radians(rng.uniform(40, 50) - 16 * f)
        reach = min(r / math.cos(math.pi / 2 - (math.pi / 2 - a)) if False else r, w * .46)
        y0 = h * f
        tip = (w * .5 + s * reach * spread, y0 + reach * spread / math.tan(a) * .95)
        mid = (w * .5 + s * reach * spread * .5, y0 + reach * spread / math.tan(a) * .40)
        if tip[1] < h * .97:
            side.append([(w * .5, y0), mid, tip])
    rng.shuffle(side)
    for t in side:
        cell.twig(t, ln, young=.15)
    cell.twig(bow, ln * 1.05, young=.1)


im = Image.new("RGBA", (S * K, S * K), (52, 92, 56, 0))
spray(Cell(im, 0, 0, 512, 1024), 512, 1024, 7, 42)
c = Cell(im, 512, 512, 512, 512)
for t in ([(256, 60), (170, 190), (74, 330)], [(256, 74), (342, 210), (436, 350)], [(256, 160), (196, 300), (150, 440)], [(256, 170), (316, 310), (356, 452)], [(256, 2), (252, 200), (262, 360), (256, 476)]):
    c.twig(t, 40, young=.3)
Cell(im, 512, 0, 256, 512).twig([(128, 2), (122, 160), (134, 330), (128, 478)], 58, young=.12, step=4.6)
Cell(im, 768, 0, 256, 512).twig([(128, 2), (108, 150), (118, 320), (168, 470)], 50, young=.4, step=4.8)
alpha = im.getchannel("A")
solid = im.convert("RGB")
# What is under the cut keeps a needle's colour, or the edges go pale far away.
ground = Image.composite(solid, Image.new("RGB", im.size, (54, 98, 58)), alpha).resize((S // 4, S // 4), Image.BOX).filter(ImageFilter.GaussianBlur(3)).resize(im.size, Image.BILINEAR)
out = Image.composite(solid, ground, alpha)
out.putalpha(alpha)
# LANCZOS on straight alpha would ring: the colours are already spread.
r, g, b, a = out.split()
small = [v.resize((S, S), Image.BOX) for v in (r, g, b, a)]
Image.merge("RGBA", small).save(OUT / "needles_cut.png", optimize=True)

# Papers -----------------------------------------------------------------------------------------
P = 512
W = P // 2 * K
sheet = Image.new("RGB", (P * 4, P * 2))


def paper(ground, draw):
    im = Image.new("RGB", (W * 3, W * 3), ground)
    draw(ImageDraw.Draw(im))
    one = im.crop((W, W, 2 * W, 2 * W)).resize((P // 2, P // 2), Image.LANCZOS)
    im = Image.new("RGB", (P, P))
    for k in range(4):
        im.paste(one, (k % 2 * P // 2, k // 2 * P // 2))
    # A little tooth.
    noise = Image.effect_noise((P, P), 9).convert("L")
    return Image.blend(im, Image.merge("RGB", (noise,) * 3), .035)


def tiles(fn):
    """Draws fn(x, y) in nine squares, so that what crosses an edge comes back on the other side."""
    def draw(d):
        for i in range(3):
            for k in range(3):
                fn(d, i * W, k * W)
    return draw


def star(d, x, y, r, c, points=5, inner=.42, turn=0):
    d.polygon([(x + math.sin(turn + math.pi * i / points) * r * (1 if i % 2 == 0 else inner), y - math.cos(turn + math.pi * i / points) * r * (1 if i % 2 == 0 else inner)) for i in range(points * 2)], fill=c)


def flake(d, x, y, r, c):
    for i in range(6):
        a = i * math.pi / 3
        ex, ey = x + math.cos(a) * r, y + math.sin(a) * r
        d.line([x, y, ex, ey], fill=c, width=int(W * .012))
        for s in (-1, 1):
            bx, by = x + math.cos(a) * r * .6, y + math.sin(a) * r * .6
            d.line([bx, by, bx + math.cos(a + s * .8) * r * .34, by + math.sin(a + s * .8) * r * .34], fill=c, width=int(W * .010))


def rabbit(d, x, y, r, c):
    d.ellipse([x - r * .62, y - r * .35, x + r * .62, y + r * .75], fill=c)
    for s in (-1, 1):
        d.ellipse([x + s * r * .3 - r * .17, y - r * 1.15, x + s * r * .3 + r * .17, y + r * .05], fill=c)


def sprig(d, x, y, r, a, c):
    ex, ey = x + math.cos(a) * r, y + math.sin(a) * r
    d.line([x, y, ex, ey], fill=c, width=int(W * .012))
    for i in range(7):
        f = .12 + i * .13
        for s in (-1, 1):
            px, py = x + (ex - x) * f, y + (ey - y) * f
            q = r * .30 * (1 - f * .6)
            d.line([px, py, px + math.cos(a + s * .8) * q, py + math.sin(a + s * .8) * q], fill=c, width=int(W * .011))


def stripes(d):
    for i in range(-9, 27):
        x = i * W / 4
        d.polygon([(x, 0), (x + W / 8, 0), (x + W / 8 + W * 3, W * 3), (x + W * 3, W * 3)], fill=(236, 224, 200))
        x += W / 5.6
        d.polygon([(x, 0), (x + W / 60, 0), (x + W / 60 + W * 3, W * 3), (x + W * 3, W * 3)], fill=(206, 158, 82))


def plaid(d):
    for i in range(0, 12):
        x = i * W / 4 + W * .06
        d.rectangle([x, 0, x + W * .07, W * 3], fill=(32, 78, 62))
        d.rectangle([0, x, W * 3, x + W * .07], fill=(32, 78, 62))
    for i in range(12):
        for k in range(12):
            x, y = i * W / 4 + W * .06, k * W / 4 + W * .06
            d.rectangle([x, y, x + W * .07, y + W * .07], fill=(16, 44, 36))
        x = i * W / 4 + W * .19
        d.rectangle([x, 0, x + W * .012, W * 3], fill=(214, 170, 92))
        d.rectangle([0, x, W * 3, x + W * .012], fill=(214, 170, 92))


gold, cream, red, navy, green = (214, 168, 90), (239, 230, 210), (164, 46, 56), (30, 54, 84), (36, 86, 68)
designs = [
    paper((158, 42, 52), stripes),
    paper(navy, tiles(lambda d, x, y: [star(d, x + W * px, y + W * py, W * r, gold, turn=t) for px, py, r, t in ((.2, .22, .10, .2), (.7, .35, .07, .9), (.42, .7, .085, 1.6), (.9, .82, .06, .4), (.08, .62, .035, 0), (.55, .08, .035, .5), (.7, .62, .03, .2))])),
    paper(cream, tiles(lambda d, x, y: [sprig(d, x + W * px, y + W * py, W * .24, t, green) for px, py, t in ((.1, .2, .5), (.62, .1, 1.9), (.4, .55, 3.6), (.9, .6, 2.4), (.2, .9, 5.4))] + [d.ellipse([x + W * px - W * .022, y + W * py - W * .022, x + W * px + W * .022, y + W * py + W * .022], fill=red) for px, py in ((.12, .5), (.52, .32), (.82, .4), (.6, .86), (.34, .12))])),
    paper((40, 98, 78), tiles(lambda d, x, y: [rabbit(d, x + W * px, y + W * py, W * .10, cream) for px, py in ((.25, .27), (.75, .77))] + [star(d, x + W * px, y + W * py, W * .045, gold) for px, py in ((.75, .25), (.25, .77))])),
    paper((208, 126, 146), tiles(lambda d, x, y: [d.ellipse([x + W * (px - r), y + W * (py - r), x + W * (px + r), y + W * (py + r)], fill=(248, 236, 228)) for px, py, r in ((.15, .15, .06), (.65, .15, .06), (.4, .4, .06), (.9, .4, .06), (.15, .65, .06), (.65, .65, .06), (.4, .9, .06), (.9, .9, .06))])),
    paper((226, 214, 186), plaid),
    paper((52, 104, 140), tiles(lambda d, x, y: [flake(d, x + W * px, y + W * py, W * r, (236, 240, 240)) for px, py, r in ((.25, .27, .17), (.76, .7, .14), (.75, .2, .08), (.25, .78, .09))])),
    paper((182, 140, 96), tiles(lambda d, x, y: [d.line([x + W * .5 * i, y, x + W * .5 * i, y + W], fill=(168, 126, 84), width=int(W * .012)) for i in range(2)])),
]
for i, d in enumerate(designs):
    sheet.paste(d, ((i % 4) * P, (1 - i // 4) * P))
sheet.save(OUT / "wrap_big.jpg", quality=90)
print("made", *(p.name for p in OUT.iterdir()))
