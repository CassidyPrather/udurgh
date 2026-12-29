"""What the Christmas tree wears, drawn: run with
    uv run --no-project --with pillow python Art/rooms/Winter/make_textures.py

needles_cut.png   sprays of fir to cut out, stalk at the bottom:
                  left half a branching spray | top right three fingers | bottom right a single twig, and one from the side
wrap_big.jpg      eight wrapping papers, four across and two up
"""
import math
import pathlib
import random

from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/Winter/Textures"
OUT.mkdir(parents=True, exist_ok=True)
S, K, FINE = 1024, 6, 2048  # places are in S to a side; it is drawn K times as large, and kept at FINE
rng = random.Random(12)


def blend(a, b, f):
    return tuple(int(x + (y - x) * max(0, min(1, f))) for x, y in zip(a, b))


DEEP, GREEN, FRESH, PALE, BUD = (30, 70, 47), (78, 132, 84), (136, 176, 114), (178, 206, 180), (98, 92, 58)


class Cell:
    """A box of the sheet in pixels, drawn with y up."""

    def __init__(self, image, x, y, w, h):
        self.d, self.x, self.y, self.w, self.h = ImageDraw.Draw(image), x, y, w, h

    def at(self, p):
        # Two pixels of nothing round every box, or its neighbour shows along the edge.
        x, y = max(2, min(self.w - 2, p[0])), max(0, min(self.h - 2, p[1]))
        return ((self.x + x) * K, (S - self.y - y) * K)

    def stick(self, a, b, w0, w1, c):
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2
        nx, ny = math.cos(ang), math.sin(ang)
        self.d.polygon([self.at(q) for q in ((a[0] + nx * w0, a[1] + ny * w0), (b[0] + nx * w1, b[1] + ny * w1), (b[0] - nx * w1, b[1] - ny * w1), (a[0] - nx * w0, a[1] - ny * w0))], fill=(*c, 255))

    def needle(self, p, ang, ln, c, wide=2.3, turn=0.0):
        """A flat needle, blunt at the end. It leaves the wood one way and sweeps round by turn, as a noble fir's do. One half
        of it is in the shade of the other, and there is a pale line down the middle."""
        x, y = p
        mid, steps = [(x, y, ang)], 5
        for i in range(steps):
            a = ang + turn * ((i + .5) / steps) ** .8
            x, y = x + math.cos(a) * ln / steps, y + math.sin(a) * ln / steps
            mid.append((x, y, a))
        size = (.55, 1, 1, .95, .78, .22)
        edge = lambda s: [(q[0] - math.sin(q[2]) * wide * k * s, q[1] + math.cos(q[2]) * wide * k * s) for q, k in zip(mid, size)]
        left, right, spine = edge(1), edge(-1), [q[:2] for q in mid]
        self.d.polygon([self.at(q) for q in left + spine[::-1]], fill=(*blend(c, (255, 255, 235), .05), 255))
        self.d.polygon([self.at(q) for q in right + spine[::-1]], fill=(*blend(c, (6, 22, 20), .26), 255))
        self.d.line([self.at(q) for q in spine[1:-1]], fill=(*blend(c, PALE, .34), 255), width=max(1, K // 3))

    def twig(self, points, ln, young=.0, step=4.4, stem=1.0):
        """Needles in three ranks along a bent twig: behind it, to the sides, and lying over it. Its buds are at the end."""
        path = []
        for a, b in zip(points, points[1:]):
            n = max(2, int(math.dist(a, b) / step))
            path += [((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n), math.atan2(b[1] - a[1], b[0] - a[0])) for i in range(n)]
        path.append((points[-1], path[-1][1]))
        m = len(path)
        # Each year's growth starts and ends with short needles.
        size = lambda f: ln * (.70 + .30 * math.sin(math.pi * min(1, f * 1.02 + .10))) * (1 - .30 * max(0, f - .8) / .2)
        for i, (p, t) in enumerate(path):
            f = i / m
            for s in (-1, 1):
                self.needle(p, t + s * rng.uniform(1.0, 1.42), size(f) * rng.uniform(.80, 1.04), blend(DEEP, GREEN, rng.uniform(-.1, .34)), 2.5, -s * rng.uniform(.25, .6))
        self.stick(points[0], points[1], 3.4 * stem, 2.8 * stem, (88, 66, 48))
        for a, b in zip(points[1:], points[2:]):
            self.stick(a, b, 2.8 * stem, 2.0 * stem, (98, 76, 52))
        for i, (p, t) in enumerate(path):
            f = i / m
            c = lambda lo, hi: blend(blend(DEEP, GREEN, rng.uniform(lo, hi)), FRESH, young * .5 + max(0, f - .66) * rng.uniform(.3, 1.5))
            for s in (-1, 1):
                self.needle(p, t + s * rng.uniform(.78, 1.22), size(f) * rng.uniform(.76, 1.0), c(.45, 1.05), 2.3, -s * rng.uniform(.35, .75))
            for s in (-1, 1) if i % 2 else (rng.choice((-1, 1)),):
                self.needle(p, t + s * rng.uniform(.10, .62), size(f) * rng.uniform(.46, .74), c(.75, 1.25), 2.1, -s * rng.uniform(.0, .5))
        p, t = path[-1]
        for a in (-.75, .75, -.4, .4):
            self.needle(p, t + a, ln * rng.uniform(.5, .72), blend(GREEN, FRESH, rng.uniform(.4, 1)), 2.2, -a * .8)
        for a in (-.8, .8, 0):
            x, y, r = p[0] + math.cos(t + a) * 4.2, p[1] + math.sin(t + a) * 4.2, 2.0 if a else 2.6
            (x0, y0), (x1, y1) = self.at((x - r, y + r)), self.at((x + r, y - r))
            self.d.ellipse([x0, y0, x1, y1], fill=(*blend(BUD, FRESH, .2 if a else 0), 255))


def spray(cell, w, h, ln):
    """A flat spray as firs make them: every year a pair of shoots from the same place and a few weaker ones between,
    and shoots on the lower shoots. No two of a length, or it would be a fern."""
    bow = [(w * .5, 2), (w * .490, h * .3), (w * .508, h * .62), (w * .5, h * .965)]
    side = []

    def shoot(y0, s, reach, a, sub):
        x0 = w * .5
        tip = (x0 + s * reach, y0 + reach / math.tan(a) * .98)
        if tip[1] > h * .955:
            return
        mid = (x0 + s * reach * .5, y0 + reach / math.tan(a) * .40)
        for q, out in (((.42, 1), (.62, -1)) if sub else ()):
            k = reach * rng.uniform(.34, .46)
            b = (x0 + (tip[0] - x0) * q, y0 + (tip[1] - y0) * (q * .9))
            t = math.atan2(tip[1] - mid[1], tip[0] - mid[0]) - s * out * rng.uniform(.62, .8)
            side.append((1, [b, (b[0] + math.cos(t) * k * .55, b[1] + math.sin(t) * k * .55), (b[0] + math.cos(t + s * out * .15) * k, b[1] + math.sin(t + s * out * .15) * k)]))
        side.append((0, [(x0, y0), mid, tip]))
    for n, (f, full) in enumerate(((.055, .80), (.215, 1.0), (.385, .86), (.545, .66), (.690, .44))):
        for s in (-1, 1):
            shoot(h * (f + rng.uniform(-.008, .008)), s, w * .445 * full * rng.uniform(.90, 1.04), math.radians(rng.uniform(44, 52) - 10 * f), n < 3)
            shoot(h * (f + rng.uniform(.070, .095)), s, w * .445 * full * rng.uniform(.42, .62), math.radians(rng.uniform(42, 54) - 12 * f), False)
    side.sort(key=lambda q: -q[0])
    for k, t in side:
        cell.twig(t, ln * (.86 if k else .96), young=.18 if k else .1, stem=.7 if k else .85)
    cell.twig(bow, ln, young=.05, stem=1.15)


im = Image.new("RGBA", (S * K, S * K), (52, 92, 56, 0))
spray(Cell(im, 0, 0, 512, 1024), 512, 1024, 45)
c = Cell(im, 512, 512, 512, 512)
for t in ([(256, 60), (176, 176), (84, 330)], [(256, 74), (336, 200), (430, 352)], [(256, 150), (206, 290), (158, 436)], [(256, 164), (308, 300), (350, 446)], [(256, 2), (252, 200), (261, 340), (256, 474)]):
    c.twig(t, 43, young=.3)
Cell(im, 512, 0, 256, 512).twig([(128, 2), (123, 160), (133, 330), (128, 474)], 60, young=.12, step=3.9)


def standing(cell, points, ln):
    """A shoot from the side: its needles all turn up, away from the ground, to the right here."""
    path = []
    for a, b in zip(points, points[1:]):
        n = max(2, int(math.dist(a, b) / 3.0))
        path += [((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n), math.atan2(b[1] - a[1], b[0] - a[0])) for i in range(n)]
    for a, b in zip(points, points[1:]):
        cell.stick(a, b, 3.4, 2.8, (92, 70, 50))
    for rank, (lo, hi, short) in enumerate(((.0, .4, .84), (.35, .9, 1.0), (.7, 1.2, .72))):
        for i, (p, t) in enumerate(path):
            f = i / len(path)
            fresh = max(0, f - .7) * rng.uniform(.2, 1.4)
            c = blend(blend(DEEP, GREEN, rng.uniform(lo, hi)), FRESH, fresh)
            cell.needle(p, t - rng.uniform(.70, 1.5), ln * short * rng.uniform(.74, 1.0) * (1 - .45 * max(0, f - .7) / .3), c, 2.3, rng.uniform(.1, .6))
            if i % 3 == rank:
                cell.needle(p, t + rng.uniform(.5, 1.0), ln * rng.uniform(.30, .46), blend(DEEP, GREEN, rng.uniform(0, .5)), 2.2, -rng.uniform(.2, .8))


standing(Cell(im, 768, 0, 256, 512), [(76, 0), (72, 160), (80, 300), (76, 440)], 118)
alpha = im.getchannel("A")
solid = im.convert("RGB")
# What is under the cut keeps a needle's colour, or the edges go pale far away.
ground = Image.composite(solid, Image.new("RGB", im.size, (54, 98, 58)), alpha).resize((S // 4, S // 4), Image.BOX).filter(ImageFilter.GaussianBlur(3)).resize(im.size, Image.BILINEAR)
out = Image.composite(solid, ground, alpha)
out.putalpha(alpha)
# LANCZOS on straight alpha would ring: the colours are already spread.
r, g, b, a = out.split()
small = [v.resize((FINE, FINE), Image.BOX) for v in (r, g, b, a)]
Image.merge("RGBA", small).save(OUT / "needles_cut.png", optimize=True)

# Papers -----------------------------------------------------------------------------------------
P = 512
W = P // 2 * 3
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
