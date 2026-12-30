"""Rooms/Letterbox/Textures: what comes through a letterbox, seen from as near as if one were seven centimetres tall. Run with any
Python that has numpy and Pillow:

    python Art/rooms/Letterbox/make_textures.py [name ...]

Everything repeats but what ends in _x. All of it is drawn here: the stamps are from countries that there are not, and what is
written on the letters only looks like writing, but for two names and a number. hall_x is the hall itself, out of focus: a picture
from where box 108 hangs, made with Art/lib/look.py's own set-up, that has to be given with --hall <file> to be made again."""
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/Letterbox/Textures"
dice = np.random.default_rng(108)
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
    """Hairs: curved lines that repeat with the picture. way: the angle they lie at and how far they stray from it."""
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


def keep(name, a):
    """The first row is the bottom one."""
    a = np.clip(a, 0, 1)
    if a.ndim == 2:
        a = np.dstack([a] * 3)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((a[::-1] * 255 + .5).astype(np.uint8)).save(OUT / (name + ".png"), optimize=True)
    print(name, a.shape, (OUT / (name + ".png")).stat().st_size // 1024, "KB")


def bumps(name, high, k=1.0):
    dx, dy = (np.roll(high, 1, 1) - np.roll(high, -1, 1)) / 2 * k, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) / 2 * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    keep(name, n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5)


def paint(low, high, t):
    return lerp(hexed(low), hexed(high), np.clip(t, 0, 1)[..., None])


# -- what things are made of ---------------------------------------------------------------------------------------------------

def paper():
    """Laid paper, held to the nose: fibres, and the soft hills between them. A metre."""
    n = 512
    hairs = strokes(n, n, 1500, (18, 90), (.6, 1.3), .35, None, (.2, 1))
    pulp = cloud(n, n, 1.0, 5, 90)
    broad = cloud(n, n, 1.9, 1, 7)
    a = .930 + .018 * pulp + .016 * broad + .030 * hairs
    tone = np.dstack([a, a * .992, a * .975])
    dark = strokes(n, n, 60, (6, 26), (.6, 1.1), .3, None, (.4, 1))
    keep("paper_c", lerp(tone, hexed("#9a8468"), (dark * .38)[..., None]))
    bumps("paper_n", hairs * .9 + pulp * .55 + broad * .6, .55)


def kraft():
    """Brown paper: long fibres of two colours, pressed on a wire. A metre and a bit."""
    n = 512
    pale, dark = strokes(n, n, 1500, (24, 120), (.6, 1.5), .22, (0, .55), (.2, 1)), strokes(n, n, 520, (10, 60), (.6, 1.3), .25, (0, .7), (.3, 1))
    rib = np.sin(TAU * grid(n, n)[1] * 42) * .5
    blot = cloud(n, n, 1.7, 2, 40)
    a = paint("#b8935f", "#d6b384", .52 + .12 * blot + .035 * rib)
    a = lerp(a, hexed("#ecd3a6"), (pale * .42)[..., None])
    a = lerp(a, hexed("#85623a"), (dark * .45)[..., None])
    keep("kraft_c", a)
    bumps("kraft_n", pale * 1.1 + rib * .45 + blot * .9 - dark * .4, .6)


def splint():
    """What matches and pencils are cut from. Half a metre, the grain upright."""
    n = 512
    grain, broad = cloud(n, n, 1.2, 4, 200, (1, 26)), cloud(n, n, 1.8, 1, 12, (1, 7))
    a = paint("#c9a06a", "#edd2a2", .56 + .11 * grain + .12 * broad)
    keep("splint_c", a)
    bumps("splint_n", grain * .8, .5)


def sheetmetal():
    """The inside of the box: sprayed once, a green one cannot name, and since then scratched by everything with a corner. The bare
    places are bright in the middle and brown at the edge. Two and a half metres."""
    n = 1024
    broad, mid, fine = cloud(n, n, 1.9, 1, 9), cloud(n, n, 1.4, 4, 90), cloud(n, n, .7, 40)
    peel = cloud(n, n, .9, 40, 150)                                  # the skin of an orange
    d = mid + .55 * broad + .16 * fine
    bare, stain = smooth(2.62, 2.71, d), smooth(1.75, 2.75, d)
    scratch = strokes(n, n, 360, (50, 420), (.6, 1.2), .03, (.9, .5), (.2, .8))
    deep = strokes(n, n, 40, (90, 520), (1.2, 2.6), .04, (1.1, .4), (.6, 1))
    x, y = grid(n, n)
    drip = smooth(.8, 2.4, cloud(n, n, 1.5, 3, 80, (1, 14)))
    a = paint("#8fa195", "#b9c4b2", .52 + .17 * broad + .05 * mid)
    a = a * (1 - .09 * drip)[..., None]
    a = lerp(a, hexed("#8a6a44"), (np.clip(stain, 0, 1) * .55)[..., None])
    a = lerp(a, paint("#b08a52", "#e2c188", .5 + .22 * fine), bare[..., None])
    a = lerp(a, hexed("#d3d8c8"), (scratch * .30)[..., None])
    a = lerp(a, hexed("#c79f66"), (deep * .72)[..., None])
    keep("sheetmetal_c", a)
    bumps("sheetmetal_n", -bare * 2.2 + peel * .42 - scratch * .25 - deep * 1.4 + broad * .8, .6)


def oldbrass():
    """Brass that was lacquered, once. Brown in clouds, and brushed one way before that. How bright it is, is how it shines."""
    n = 1024
    brushed = strokes(n, n, 2600, (80, 460), (.5, 1.1), .008, (0, .015), (.2, .9), 1)
    a, b = cloud(n, n, 1.9, 1, 30), cloud(n, n, 1.3, 4, 120)
    dark = smooth(-1.2, 2.5, a + .4 * b)
    spots = np.zeros((n, n))
    for _ in range(240):
        r = 1.5 + min(16, dice.exponential(3.2))
        stamp(spots, dice.uniform(0, n), dice.uniform(0, n), r, lambda p, q: np.maximum(p, smooth(1, .7, q) * dice.uniform(.3, .9)))
    thin = strokes(n, n, 120, (40, 300), (.6, 1.3), .05, None, (.3, 1))
    green = smooth(1.7, 2.6, cloud(n, n, 1.7, 2, 60) + .4 * b)
    c = lerp(hexed("#fff2d8"), hexed("#8c6640"), (dark * .62)[..., None])
    c = lerp(c, hexed("#5a4028"), (spots * .45)[..., None])
    c = lerp(c, hexed("#7fa48c"), (green * .28)[..., None]) * (.95 + .09 * brushed)[..., None]
    keep("oldbrass_c", lerp(c, hexed("#fff6e2"), (thin * .5)[..., None]))
    bumps("oldbrass_n", brushed * .55 - spots * .9 - thin * .7 + b * .35, .6)


def twine():
    """String, once round and as long as it is round: three plies."""
    n = 256
    x, y = grid(n, n)
    t = (x + y * 2) % 1
    k = (t * 3) % 1 - .5
    lay = np.sqrt(np.clip(1 - (k / .54) ** 2, 0, 1))
    strand = np.sin(TAU * (t * 15 - y * 5))
    fuzz = strokes(n, n, 260, (20, 80), (.7, 1.4), .3, None, (.3, 1))
    keep("twine_c", .46 + .42 * lay + .018 * strand + .10 * fuzz)
    bumps("twine_n", lay * 12 + strand * .35 + fuzz * 1.2, .55)


def cotton():
    """A handkerchief from quite close: plain weave, some threads fatter than others. Forty centimetres."""
    n, m = 512, 46
    x, y = grid(n, n)
    i, j = np.floor(x * m), np.floor(y * m)
    over = (i + j) % 2 == 0
    f, g = x * m % 1 - .5, y * m % 1 - .5
    across, along = np.where(over, f, g), np.where(over, g, f)
    fat = np.where(over, dice.standard_normal(m)[i.astype(int) % m], dice.standard_normal(m)[j.astype(int) % m])
    high = np.sqrt(np.clip(1 - (across / (.56 + .05 * fat)) ** 2, 0, 1)) * (.55 + .45 * np.cos(along * math.pi))
    keep("cotton_c", (.80 + .17 * high + .015 * fat) + .05 * strokes(n, n, 500, (20, 70), (.7, 1.2), .3))
    bumps("cotton_n", high * 3.4, .8)


def wax():
    """Sealing wax, or a candle: poured, wiped with a thumb, with a hair or two in it."""
    n = 512
    a = cloud(n, n, 2.0, 2, 26)
    pit = np.zeros((n, n))
    for _ in range(34):
        stamp(pit, dice.uniform(0, n), dice.uniform(0, n), 1.5 + min(9, dice.exponential(2)), lambda p, q: np.maximum(p, np.clip(1 - q * q, 0, 1)))
    drawn = strokes(n, n, 130, (40, 200), (.7, 1.8), .06, None, (.2, .7))
    keep("wax_c", .90 + .035 * a - .11 * pit + .04 * drawn)
    bumps("wax_n", a * 1.8 - pit * 2.2 - drawn * .5, .6)


def biscuit():
    """Crumb: grains that stuck together in the oven, and holes between them. Fifteen centimetres, which are six millimetres."""
    n = 512
    grain, lump = cloud(n, n, .7, 18, 90), cloud(n, n, 1.3, 5, 40)
    pit = np.zeros((n, n))
    for _ in range(420):
        stamp(pit, dice.uniform(0, n), dice.uniform(0, n), 2 + min(11, dice.exponential(2.6)), lambda p, q: np.maximum(p, np.clip(1 - q * q, 0, 1) ** .7))
    a = np.clip(.90 + .030 * grain + .030 * lump, 0, 1)
    keep("biscuit_c", lerp(np.dstack([a, a * .985, a * .955]), hexed("#8a5a2e"), (pit * .62)[..., None]))
    bumps("biscuit_n", grain * 1.0 + lump * 1.4 - pit * 5.0, .55)


def lead():
    """The paint on a pencil: a dozen thin coats, tooth marks nowhere, but it has been in a drawer with keys."""
    n = 512
    fine, deep = strokes(n, n, 300, (30, 240), (.5, 1), .03, None, (.2, .8)), strokes(n, n, 30, (30, 160), (1, 2.6), .06, None, (.6, 1))
    haze = cloud(n, n, 1.9, 1, 16)
    keep("lead_c", .90 + .04 * haze + .05 * fine - .20 * deep)
    bumps("lead_n", -fine * .3 - deep * 1.7 + haze * .5, .6)


# -- drawing ------------------------------------------------------------------------------------------------------------------------

class Print:
    """A picture w by h, painted at twice that; y goes down, as print does, and lengths are parts of the height."""

    def __init__(self, w, h, ground):
        self.w, self.h = w, h
        self.x, self.y = grid(h, w)
        self.x = self.x * w / h
        self.wide = w / h
        self.a = np.ones((h, w, 3)) * hexed(ground)

    def mask(self, draw):
        im = Image.new("L", (self.w * 3, self.h * 3), 0)
        d = ImageDraw.Draw(im)
        k = self.h * 3
        draw(d, lambda pts: [(p[0] * k, p[1] * k) for p in pts], k)
        return np.asarray(im.resize((self.w, self.h), Image.LANCZOS), np.float64) / 255

    def lay(self, m, colour, much=1.0):
        c = hexed(colour) if isinstance(colour, str) else colour
        self.a = lerp(self.a, c, np.clip(m * much, 0, 1)[..., None])

    def poly(self, pts, colour, much=1.0):
        m = self.mask(lambda d, S, k: d.polygon(S(pts), fill=255))
        self.lay(m, colour, much)
        return m

    def line(self, pts, wide, colour, much=1.0):
        m = self.mask(lambda d, S, k: d.line(S(pts), fill=255, width=max(1, int(wide * k)), joint="curve"))
        self.lay(m, colour, much)
        return m

    def disc(self, x, y, rx, colour, ry=None, much=1.0):
        m = smooth(1 + 2 / self.h / rx, 1 - 2 / self.h / rx, np.hypot((self.x - x) / rx, (self.y - y) / (ry or rx)))
        self.lay(m, colour, much)
        return m

    def ground(self, high, colour, much=1.0, soft=.003):
        """Everything under a line: high(x) is where it is."""
        m = smooth(-soft, soft, self.y - high(self.x))
        self.lay(m, colour, much)
        return m

    def hatch(self, tone, colour, pitch=.022, warp=0, much=.8):
        """Lines cut in a plate, wider where it is darker."""
        s = .5 + .5 * np.sin(TAU * (self.y + warp) / pitch)
        self.lay(smooth(-.18, .18, tone - s), colour, much)


def curve(pts, n=10):
    """The smooth line through these."""
    p = [np.array(q, float) for q in pts]
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        for s in range(n):
            f = s / n
            out.append(tuple(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)))
    return [*out, tuple(p[-1])]


def blob(x, y, rx, ry, lump=.15, n=40, seed=0):
    a = np.linspace(0, TAU, n, endpoint=False)
    k = 1 + lump * (np.sin(a * 3 + seed) * .5 + np.sin(a * 5 + seed * 2.3) * .3 + np.sin(a * 8 + seed * 1.7) * .2)
    return [(x + math.cos(t) * rx * q, y + math.sin(t) * ry * q) for t, q in zip(a, k)]


SW, SH = 420, 504                                                 # a stamp, before it is squeezed into its square of the sheet


def stamp_ground(sky, ink, rim):
    p = Print(SW, SH, "#efe6d2")
    p.rim, p.ink = rim, ink
    p.lay(np.ones((SH, SW)), sky)
    return p


def stamp_finish(p, corner=None):
    """The frame: paper outside, a band of the stamp's own colour with a fret in it, a thin line."""
    X, Y = p.x, p.y
    edge = np.minimum(np.minimum(X, p.wide - X), np.minimum(Y, 1 - Y))
    band = smooth(.112, .108, edge) * smooth(.050, .054, edge)
    p.lay(smooth(.112, .108, edge), "#efe6d2")
    p.lay(band, p.rim)
    along = np.where(np.minimum(X, p.wide - X) < np.minimum(Y, 1 - Y), Y, X)
    p.lay(band * smooth(.25, .55, np.sin(along * TAU * 19)) * smooth(.014, .009, np.abs(edge - .080)), "#efe6d2", .85)
    p.lay(smooth(.0045, .002, np.abs(edge - .124)), p.ink, .9)
    if corner:                                                        # what another post office would put a number in
        for x in (.165, p.wide - .165):
            p.disc(x, 1 - .165, .058, "#efe6d2")
            p.disc(x, 1 - .165, .050, p.rim)
            for k in range(corner):
                a = TAU * k / corner - math.pi / 2
                p.disc(x + math.cos(a) * .026, 1 - .165 + math.sin(a) * .026, .0105, "#efe6d2")
    grain = cloud(SH, SW, .8, 20, 300)
    return np.clip(p.a * (1 + .020 * grain)[..., None], 0, 1)


def lighthouse():
    p = stamp_ground("#2f5168", "#152a38", "#24485e")
    p.disc(.60, .26, .33, "#e9c98a", much=.18)
    p.disc(.60, .26, .115, "#f3ddae")
    p.disc(.645, .235, .100, "#2f5168", much=.93)
    p.hatch(.95 - 1.1 * p.y, "#17303f", .024, .006 * np.sin(p.x * 17))
    for y in (.67, .72, .775, .835):
        p.ground(lambda x, y=y: y + .008 * np.sin(x * 40 + y * 90), "#7fa3a6" if y < .7 else "#5d8a92", .55)
    p.poly(curve([(.02, .86), (.12, .76), (.22, .73), (.30, .74), (.40, .80), (.50, .84), (.60, 1.0), (0, 1.0)]), "#1c2f35")
    p.poly([(.205, .76), (.225, .40), (.315, .40), (.335, .76)], "#efe2c6")
    for y0, y1 in ((.47, .54), (.61, .68)):
        w = lambda y: .045 + (y - .40) * .0556
        p.poly([(.27 - w(y0), y0), (.27 + w(y0), y0), (.27 + w(y1), y1), (.27 - w(y1), y1)], "#b4503c")
    p.poly([(.205, .40), (.335, .40), (.335, .385), (.205, .385)], "#1c2f35")
    p.poly([(.235, .385), (.305, .385), (.305, .33), (.235, .33)], "#ffe7a6")
    p.poly([(.222, .33), (.318, .33), (.27, .275)], "#b4503c")
    p.poly([(.30, .34), (.80, .255), (.80, .40), (.30, .372)], "#ffe7a6", .28)
    p.poly([(.24, .34), (0, .30), (0, .42), (.24, .372)], "#ffe7a6", .22)
    p.lay(smooth(.2, .6, np.sin((p.x * .7 + p.y) * 260)) * smooth(.02, 0, np.abs(p.x - .315)) * (p.y > .40) * (p.y < .76), "#8f7f66", .5)
    return stamp_finish(p, 3)


def moth():
    p = stamp_ground("#d9c08a", "#4a2f1e", "#8a5a34")
    r = np.hypot(p.x - .417, p.y - .47)
    p.lay(smooth(.45, .05, r), "#f4e6bc")
    p.hatch(.18 + .75 * smooth(.16, .52, r), "#b88f4c", .021, .03 * r, .7)
    c = .417
    for s in (-1, 1):
        P = lambda pts: [(c + s * x, y) for x, y in pts]
        p.poly(P(curve([(.01, .44), (.10, .52), (.18, .60), (.21, .70), (.14, .74), (.06, .68), (.01, .58)])), "#a4623a")
        p.poly(P(curve([(.01, .40), (.08, .30), (.20, .22), (.31, .205), (.30, .30), (.26, .42), (.17, .51), (.02, .52)])), "#7a4427")
        for t in (.3, .55, .8):
            p.line(P(curve([(.31 * t + .01, .40 - .18 * t), (.285 * t + .015, .44 - .06 * t), (.20 * t + .01, .47 + .04 * t)])), .007, "#e3bd84")
            p.line(P(curve([(.20 * t + .02, .50 + .20 * t), (.15 * t + .02, .55 + .18 * t), (.05 * t, .56 + .12 * t)])), .006, "#4a2f1e", .7)
        q = P([(.185, .345), (.12, .625)])
        for (x, y), rr in zip(q, (.034, .027)):
            p.disc(x, y, rr, "#e8cf9a"); p.disc(x, y, rr * .68, "#2f4f5c"); p.disc(x - .006, y - .008, rr * .25, "#f4ead0")
        p.line(P(curve([(.012, .335), (.05, .26), (.10, .225), (.13, .235)])), .007, "#4a2f1e")
        for k in range(6):
            t = .3 + k * .12
            p.line(P([(.02 + .10 * t, .32 - .10 * t), (.035 + .11 * t, .345 - .10 * t)]), .004, "#4a2f1e")
    p.poly(blob(c, .50, .026, .125, .05), "#5a3520")
    for k in range(7):
        p.line([(c - .024, .47 + k * .022), (c + .024, .47 + k * .022)], .005, "#d7a866", .8)
    p.disc(c, .365, .030, "#5a3520")
    return stamp_finish(p, 5)


def teapot():
    p = stamp_ground("#b9cbb8", "#22403a", "#3d6a5c")
    p.hatch(.12 + .45 * p.y, "#8fae9f", .026, .004 * np.sin(p.x * 25))
    p.ground(lambda x: .74 + 0 * x, "#d9b98c")
    p.hatch(.34 * (p.y > .745), "#a87f50", .017, .1 * (p.x - .4) ** 2)
    p.lay(smooth(.24, .10, np.hypot((p.x - .42), (p.y - .775) * 4)), "#5c4a34", .55)
    body = p.poly(curve([(.24, .54), (.27, .44), (.35, .385), (.47, .385), (.55, .44), (.585, .54), (.56, .67), (.49, .755), (.34, .755), (.27, .67), (.24, .54)]), "#33566b")
    p.poly(curve([(.27, .60), (.18, .57), (.145, .48), (.115, .405), (.155, .395), (.185, .44), (.21, .50), (.27, .52)]), "#33566b")
    p.line(curve([(.555, .46), (.65, .43), (.70, .50), (.67, .60), (.57, .66)]), .030, "#33566b")
    p.poly(curve([(.33, .39), (.36, .345), (.41, .33), (.46, .345), (.49, .39)]), "#4a7086")
    p.disc(.41, .315, .022, "#d9b45c")
    p.lay(body * smooth(.12, .02, np.hypot((p.x - .34) * 1.6, p.y - .50)), "#cfe0dc", .55)
    for k in range(7):
        a = TAU * k / 7
        p.disc(.43 + math.cos(a) * .042, .585 + math.sin(a) * .042, .021, "#efe2c0")
    p.disc(.43, .585, .021, "#d08a3c")
    for k, x in enumerate((.11, .15)):
        p.line(curve([(x, .36), (x + .03, .31), (x - .005, .26), (x + .03, .20 - .02 * k)]), .010, "#f4efe0", .8)
    return stamp_finish(p, 4)


def kite():
    p = stamp_ground("#c96f4a", "#4a1f1c", "#8e3f34")
    p.lay(np.clip(p.y * 1.25 - .1, 0, 1), "#f0c987")
    p.hatch(.55 - .75 * p.y, "#a94d35", .022, .012 * np.sin(p.x * 9 + 1))
    p.disc(.20, .55, .085, "#fbe9c0")
    p.poly([(0, .74), (.12, .60), (.19, .655), (.33, .46), (.42, .57), (.50, .52), (.68, .70), (.84, .62), (.84, 1), (0, 1)], "#7d4a58")
    p.poly([(.33, .46), (.285, .523), (.325, .515), (.345, .54), (.375, .515)], "#f6ead2")
    p.ground(lambda x: .74 + .035 * np.sin(x * 9), "#553449")
    p.ground(lambda x: .82 + .03 * np.sin(x * 7 + 2), "#33283c")
    p.poly([(.60, .17), (.68, .27), (.63, .40), (.54, .285)], "#2f5b6b")
    p.poly([(.60, .17), (.68, .27), (.60, .285)], "#e8dcb8"); p.poly([(.63, .40), (.54, .285), (.60, .285)], "#e8dcb8")
    tail = curve([(.63, .40), (.60, .47), (.65, .53), (.59, .60), (.62, .66)])
    p.line(tail, .005, "#33283c")
    for k in (8, 17, 26, 34):
        x, y = tail[k]
        p.poly([(x - .025, y - .012), (x + .025, y + .012), (x + .025, y - .012), (x - .025, y + .012)], "#f6ead2")
    p.line([(.61, .285), (.30, .80)], .0035, "#33283c")
    p.disc(.293, .795, .013, "#1d1824"); p.line([(.293, .80), (.285, .855)], .018, "#1d1824")
    return stamp_finish(p, 6)


def fish():
    p = stamp_ground("#7fb0ac", "#123a44", "#1f5a66")
    p.lay(np.clip(p.y * 1.2 - .1, 0, 1), "#245e6c")
    p.hatch(.25 + .5 * p.y, "#1b4c58", .030, .016 * np.sin(p.x * 14) + .006 * np.sin(p.x * 37), .6)
    for k, (y, s, c) in enumerate(((.33, 1, "#d98a4a"), (.52, -1, "#e6c06c"), (.70, 1, "#c65f4a"))):
        x0 = .42 + .03 * s
        P = lambda pts: [(x0 + s * x, y + v) for x, v in pts]
        p.poly(P(curve([(-.13, 0), (-.23, -.075), (-.205, 0), (-.23, .075), (-.13, .01)], 5)), c)
        p.poly(P(curve([(-.04, -.055), (.02, -.115), (.09, -.055)], 5)), c)
        m = p.poly(P(curve([(-.16, 0), (-.06, -.060), (.06, -.070), (.155, -.030), (.19, .005), (.15, .035), (.05, .065), (-.06, .050), (-.16, 0)])), c)
        scale = np.sin(np.hypot(((p.x - x0) * s * 40 + np.floor((p.y - y) * 45) % 2 * .5) % 1 - .5, ((p.y - y) * 45) % 1) * 5)
        p.lay(m * smooth(.4, .9, scale) * ((p.x - x0) * s < .09), "#fff0cc", .42)
        p.line(P(curve([(.10, -.052), (.075, 0), (.10, .045)], 5)), .006, "#123a44")
        x, v = P([(.135, -.012)])[0]
        p.disc(x, v, .014, "#fbf3dc"); p.disc(x + s * .002, v, .0075, "#10242a")
    for x, y, r_ in ((.70, .25, .016), (.72, .20, .010), (.15, .46, .013), (.13, .41, .008), (.70, .61, .011)):
        p.disc(x, y, r_, "#d9ece4"); p.disc(x, y, r_ * .7, "#3b7a84")
    for x, h_ in ((.14, .20), (.19, .13), (.66, .17), (.71, .25)):
        p.line(curve([(x, .99), (x + .02, .99 - h_ * .5), (x - .01, .99 - h_)]), .016, "#1b4a3c")
    return stamp_finish(p, 4)


def hare():
    p = stamp_ground("#33415a", "#161d2e", "#47557a")
    p.hatch(.75 - .8 * p.y, "#1c2740", .024, .01 * np.sin(p.x * 8))
    for _ in range(40):
        p.disc(dice.uniform(.13, .71), dice.uniform(.13, .55), dice.uniform(.002, .006), "#f1e6c4")
    p.disc(.42, .50, .225, "#f1dfae", much=.25); p.disc(.42, .50, .185, "#f3e2b4")
    p.lay(smooth(.2, 1.4, cloud(SH, SW, 1.6, 3, 40)) * smooth(.185, .180, np.hypot(p.x - .42, p.y - .50)), "#cdb27c", .6)
    p.ground(lambda x: .78 + .03 * np.sin(x * 8 + .5), "#26403c")
    p.ground(lambda x: .86 + .02 * np.sin(x * 11), "#182b2b")
    body = [(.20, .60), (.23, .53), (.32, .485), (.43, .485), (.51, .47), (.555, .425), (.62, .425), (.655, .465), (.635, .50), (.585, .515), (.56, .555), (.53, .59), (.42, .60), (.32, .61), (.25, .635)]
    p.poly(curve([*body, body[0]]), "#7c5a3e")
    p.poly(curve([(.57, .435), (.51, .37), (.445, .325), (.435, .345), (.49, .40), (.55, .455)]), "#7c5a3e")
    p.poly(curve([(.595, .43), (.56, .35), (.50, .285), (.485, .30), (.53, .37), (.565, .44)]), "#5f422c")
    for pts, w in (([(.52, .56), (.60, .60), (.69, .60)], .028), ([(.49, .58), (.56, .645), (.64, .665)], .026), ([(.26, .60), (.18, .67), (.09, .70)], .036), ([(.31, .60), (.24, .69), (.16, .735)], .032)):
        p.line(curve(pts), w, "#6b4a32"); p.disc(*pts[-1], w * .5, "#6b4a32")
    p.disc(.195, .585, .026, "#efe2c6"); p.disc(.612, .455, .009, "#120f0c"); p.disc(.6145, .452, .003, "#ffffff")
    p.line(curve([(.27, .60), (.38, .615), (.50, .59)]), .014, "#c9a578", .8)
    return stamp_finish(p, 5)


def boat():
    p = stamp_ground("#e6d3a6", "#2c3b46", "#a5792f")
    p.disc(.60, .33, .10, "#d9743e"); p.disc(.60, .33, .17, "#eda95c", much=.35)
    p.hatch(.55 - .85 * p.y, "#cfa65c", .023, .008 * np.sin(p.x * 12))
    for y, c in ((.64, "#6f979a"), (.71, "#4d7c86"), (.79, "#33606e"), (.87, "#234a58")):
        p.ground(lambda x, y=y: y + .013 * np.abs(np.sin(x * 13 + y * 50)) - .006, c)
        if y == .71:
            p.poly(curve([(.18, .665), (.30, .700), (.44, .702), (.585, .655), (.53, .755), (.24, .755)], 6), "#7a3b2c")
            p.line([(.20, .682), (.565, .675)], .009, "#f0e3c4")
            p.line([(.37, .69), (.375, .24)], .010, "#3a2a20")
            p.poly(curve([(.385, .26), (.50, .42), (.545, .625), (.46, .640), (.385, .635)], 6), "#f4ead0")
            p.poly(curve([(.362, .29), (.27, .46), (.225, .635), (.30, .625), (.362, .635)], 6), "#dfc796")
            for yy in (.40, .50, .59):
                p.line([(.385, yy), (.385 + .14 * (yy - .2) / .42, yy + .01)], .004, "#b99f6c")
            p.poly([(.375, .24), (.305, .215), (.375, .19)], "#b4503c")
    return stamp_finish(p, 3)


def mushrooms():
    p = stamp_ground("#cfd0a8", "#2c3a22", "#5c7040")
    p.lay(np.clip(p.y * 1.3 - .3, 0, 1), "#6f8150")
    p.hatch(.20 + .55 * p.y, "#4e6238", .025, .02 * np.sin(p.x * 6), .6)
    for x0, s in ((.17, 1), (.68, -1), (.12, -1), (.73, 1)):         # ferns
        stem = curve([(x0, .90), (x0 + .02 * s, .62), (x0 + .07 * s, .38)])
        p.line(stem, .006, "#2f4426")
        for k in range(3, len(stem) - 1, 1):
            x, y = stem[k]
            far = .075 * math.sin(math.pi * (k / len(stem)) ** .7) + .01
            for q in (-1, 1):
                p.poly([(x, y), (x + q * far * .5, y - .012), (x + q * far, y + .010), (x + q * far * .5, y + .010)], "#37502c")
    p.ground(lambda x: .85 + .02 * np.sin(x * 10), "#33421f")
    for x, y, r_, c in ((.36, .50, .165, "#b8452f"), (.565, .66, .095, "#c86a3a"), (.245, .73, .070, "#b8452f")):
        p.poly(curve([(x - r_ * .20, y), (x - r_ * .17, y + (.86 - y) * .6), (x - r_ * .30, .87), (x + r_ * .30, .87), (x + r_ * .18, y + (.86 - y) * .6), (x + r_ * .20, y)], 5), "#efe5cb")
        p.poly(blob(x, y + .012, r_ * .92, r_ * .20, 0), "#d3bf96")
        for k in range(-7, 8):
            p.line([(x + k * r_ * .055, y), (x + k * r_ * .115, y + .012 + r_ * .13)], .003, "#8d7a56", .8)
        a = np.linspace(math.pi, TAU, 24)
        m = p.poly([(x + math.cos(t) * r_, y + math.sin(t) * r_ * .84 + .012 * (abs(math.cos(t)) > .97)) for t in a], c)
        p.lay(m * smooth(r_, 0, np.hypot(p.x - x + r_ * .35, p.y - y + r_ * .6)), "#f0a06c", .5)
        for dx, dy, q in ((-.55, -.30, .10), (-.15, -.62, .12), (.32, -.45, .13), (.70, -.18, .08), (.02, -.22, .10), (-.80, -.10, .06)):
            p.disc(x + dx * r_, y + dy * r_, q * r_, "#f6eedb", q * r_ * .8)
    return stamp_finish(p, 6)


def comet():
    p = stamp_ground("#5b4a6e", "#231a33", "#6b4a72")
    p.lay(np.clip(p.y * 1.5 - .35, 0, 1), "#d08a78")
    p.hatch(.80 - .9 * p.y, "#342848", .023, .012 * np.sin(p.x * 10 + 2))
    for _ in range(26):
        p.disc(dice.uniform(.13, .71), dice.uniform(.13, .52), dice.uniform(.002, .0055), "#f6e9cc")
    for k in range(9):
        a = -.62 + (k - 4) * .035
        far = .46 - .035 * abs(k - 4)
        p.poly([(.26, .455), (.26 + math.cos(a) * far, .455 + math.sin(a) * far), (.27, .475)], "#fbe6b0", .22)
    for k in range(8):
        a = TAU * k / 8 + .2
        far = .085 if k % 2 else .055
        p.poly([(.26 + math.cos(a) * far, .465 + math.sin(a) * far), (.26 + math.cos(a + .5) * .022, .465 + math.sin(a + .5) * .022), (.26 + math.cos(a - .5) * .022, .465 + math.sin(a - .5) * .022)], "#fdf2cf")
    p.disc(.26, .465, .036, "#fff8e2")
    p.ground(lambda x: .70 + .05 * np.sin(x * 7 + 1), "#54506e")
    p.ground(lambda x: .78 + .035 * np.sin(x * 10), "#383c54")
    p.ground(lambda x: .86 + .02 * np.sin(x * 6 + 3), "#20283a")
    p.poly([(.52, .795), (.52, .74), (.555, .705), (.59, .74), (.59, .795)], "#20283a"); p.poly([(.542, .775), (.542, .75), (.562, .75), (.562, .775)], "#ffd98a")
    for x in (.18, .23, .66):
        p.poly([(x - .028, .87), (x, .74), (x + .028, .87)], "#182030")
    return stamp_finish(p, 5)


def stamps():
    """Nine, three by three, each squeezed into a square."""
    n = 1023
    sheet = np.zeros((n, n, 3))
    for k, draw in enumerate((lighthouse, moth, teapot, kite, fish, hare, boat, mushrooms, comet)):
        im = Image.fromarray((np.clip(draw(), 0, 1) * 255).astype(np.uint8)).resize((341, 341), Image.LANCZOS)
        i, j = k % 3, k // 3
        sheet[j * 341:j * 341 + 341, i * 341:i * 341 + 341] = np.asarray(im, float) / 255
    big = np.asarray(Image.fromarray((sheet * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS), float) / 255
    keep("stamps_x", big[::-1])


def worn_print(a, seed=1, fold=None, much=1.0):
    """What a card looks like once it has been through the post: soft corners, a crease or two, a scuff. The first row is the top."""
    h, w = a.shape[:2]
    x, y = grid(h, w)
    X, Y = x * w, y * h
    edge = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    a = lerp(a, hexed("#e9dcc0"), (smooth(9, 1, edge + 3.5 * cloud(h, w, 1.1, 6, 160)) * .75 * much)[..., None])
    for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):
        a = lerp(a, hexed("#d9c6a2"), (smooth(42, 6, np.hypot(X - cx, Y - cy) + 9 * cloud(h, w, 1.2, 4, 60)) * .6 * much)[..., None])
    a = lerp(a, hexed("#efe4cc"), (strokes(h, w, 26, (40, 260), (.8, 2), .05, None, (.2, .8)) * .42 * much)[..., None])
    for x0, y0, x1, y1 in fold or ():
        d = np.abs((x - x0) * (y1 - y0) * h - (y - y0) * (x1 - x0) * w) / math.hypot((y1 - y0) * h / w, x1 - x0) * w / h / w * h
        d = np.abs((X - x0 * w) * (y1 - y0) * h - (Y - y0 * h) * (x1 - x0) * w) / math.hypot((x1 - x0) * w, (y1 - y0) * h)
        a = lerp(a, hexed("#efe4cc"), (smooth(2.6, .4, d + 1.0 * cloud(h, w, .9, 20, 200)) * .75)[..., None])
        a = a * (1 - .10 * smooth(16, 0, d))[..., None]
    return np.clip(a * (1 + .025 * cloud(h, w, 1.9, 1, 8))[..., None], 0, 1)


def postcard():
    """The picture side of the card that is the rug: a bay at the end of the day. It is nowhere."""
    p = Print(1024, 724, "#e8c79c")
    W = p.wide
    sky = np.clip(p.y / .50, 0, 1)
    p.a = lerp(lerp(hexed("#4f6f80"), hexed("#c9a58c"), smooth(.05, .75, sky)[..., None]), hexed("#f2cf94"), smooth(.62, 1, sky)[..., None])
    band = cloud(724, 1024, 1.7, 2, 60, (4, 1))
    p.lay(smooth(.5, 1.8, band) * (p.y < .46), "#e9b38f", .75)
    p.lay(smooth(.9, 2.2, np.roll(band, 7, 0)) * (p.y < .46), "#f8e2b8", .8)
    p.lay(smooth(.30, .02, np.hypot(p.x - .92, (p.y - .445) * 1.3)), "#ffe9b0", .75)
    p.disc(.92, .435, .046, "#fff3cf")
    ripple = lambda k, s: .006 * np.sin(p.x * k + s) + .004 * np.sin(p.x * k * 2.3 + s * 2)
    p.ground(lambda x: .37 + .035 * np.sin(x * 5 + 1) + .022 * np.sin(x * 11), "#8b8494", .9)
    p.lay(smooth(-.003, .003, p.y - .475), "#7f9c98")
    sea = p.y > .475
    glint = np.sin(np.maximum(p.y - .475, 0) ** .62 * 210 + 2.2 * cloud(724, 1024, 1.6, 2, 40, (4, 1)))
    p.lay(sea * smooth(.1, .9, glint) * .5, "#a9bcae")
    p.lay(sea * smooth(.12 + .28 * np.clip(p.y - .475, 0, 1), 0, np.abs(p.x - .92 - .012 * np.sin(p.y * 90))) * smooth(-.4, .7, glint), "#ffe6ae", .85)
    p.lay(sea * smooth(.50, 1.0, p.y), "#3f6a72", .55)
    # An island with a village on it, a headland, two boats, and the near shore with pines.
    p.poly(curve([(.16, .50), (.24, .455), (.33, .40), (.41, .375), (.48, .41), (.56, .455), (.66, .485), (.70, .50)]) , "#55606c")
    p.poly(curve([(.16, .50), (.24, .465), (.33, .43), (.43, .44), (.52, .47), (.66, .492), (.70, .50)]), "#3f5553")
    for k in range(15):
        x = .30 + k * .021 + .004 * math.sin(k * 5)
        y = .462 + .012 * math.sin(k * 2.3) + .010
        s = .013 + .004 * math.sin(k * 3.1)
        p.poly([(x, y), (x, y - s), (x + s * .6, y - s * 1.7), (x + s * 1.2, y - s), (x + s * 1.2, y)], ("#efdcc0", "#e2b694", "#d9a184")[k % 3])
        p.poly([(x - .002, y - s), (x + s * .6, y - s * 1.75), (x + s * 1.2 + .002, y - s)], "#a4553f")
    p.lay(smooth(.02, 0, np.abs(p.y - .507)) * (p.x > .16) * (p.x < .70), "#2f4a4c", .6)
    p.poly(curve([(1.42, .30), (1.33, .33), (1.25, .38), (1.17, .40), (1.11, .45), (1.05, .485), (1.02, .515), (1.42, .53)]), "#5d4f5c")
    p.poly(curve([(1.42, .40), (1.32, .43), (1.22, .455), (1.13, .50), (1.02, .515), (1.42, .55)]), "#41474c")
    for x, y, s in ((.80, .60, .055), (.62, .555, .030)):
        p.poly(curve([(x - s, y), (x - s * .4, y + s * .22), (x + s * .5, y + s * .22), (x + s, y - s * .05)], 5), "#3a2c30")
        p.poly([(x, y - .1 * s), (x + .03 * s, y - 1.7 * s), (x + .75 * s, y - .15 * s)], "#f6ead0"); p.poly([(x - .08 * s, y - .1 * s), (x - .04 * s, y - 1.45 * s), (x - .60 * s, y - .12 * s)], "#d9a184")
        p.poly([(x - .6 * s, y + .3 * s), (x + .75 * s, y + .3 * s), (x + .2 * s, y + 1.5 * s)], "#e9d6b4", .28)
    p.ground(lambda x: .90 - .16 * smooth(.55, 0, x) - .07 * smooth(1.0, 1.42, x) + .008 * np.sin(x * 30), "#35473c")
    p.ground(lambda x: .955 - .14 * smooth(.40, 0, x) - .03 * smooth(1.1, 1.42, x) + .007 * np.sin(x * 43), "#22312c")
    for x, y, s in ((.10, .80, .34), (.20, .83, .25), (.285, .88, .17), (1.33, .90, .22)):
        p.line(curve([(x, y + .06), (x + .012 * math.sin(x * 50), y - s * .5), (x + .02, y - s)]), .012 * s / .3, "#2b2422")
        for k in range(9):
            t = k / 8
            far = (.36 - .27 * t) * s * (1 + .2 * math.sin(k * 4 + x * 30))
            yy = y - s * (.42 + .62 * t)
            p.poly(blob(x + .02 * t, yy, far, far * .27 + .006, .35, seed=k + x * 9), ("#1f332c", "#29423a")[k % 2])
    for _ in range(60):
        x, y = dice.uniform(.0, 1.4), dice.uniform(.93, .995)
        p.disc(x, y, dice.uniform(.003, .007), ("#d9b45c", "#c9705a", "#e9dcc0")[dice.integers(3)], much=.9)
    grain = cloud(724, 1024, .4, 60, 500)
    a = p.a * (1 + .022 * grain)[..., None]
    X, Y = p.x, p.y
    edge = np.minimum(np.minimum(X, W - X), np.minimum(Y, 1 - Y)) + .0016 * cloud(724, 1024, 1.3, 4, 60)
    a = lerp(a, hexed("#f0e7d3"), smooth(.046, .043, edge)[..., None])
    a = worn_print(a, fold=((0, .20, .16, 0), (.66, 1, 1, .52)))
    keep("postcard_x", a[::-1])


def script(size, name="segoesc.ttf"):
    for f in (name, "segoesc.ttf", "Inkfree.ttf", "DejaVuSans-Oblique.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def scrawl(d, x, y, wide, tall, ink, pen, own, k=1.0):
    """A line that somebody might have written: words, but no letters. It leans, its up strokes are thin and its down strokes are not."""
    end = x + wide
    while x < end - tall * 1.2:
        pts, n = [(x, y)], int(own.integers(3, 9))
        for i in range(n):
            w = tall * own.uniform(.42, .72)
            kind = own.choice(5, p=[.40, .20, .16, .14, .10])
            top = {0: .95, 1: .80, 2: 2.15, 3: .9, 4: 1.7}[int(kind)] * tall * own.uniform(.86, 1.1)
            if kind == 3:                                           # one that goes below
                pts += [(x + w * .3, y - top), (x + w * .55, y - top * .3), (x + w * .35, y + tall * 1.05), (x + w * .02, y + tall * .75), (x + w * .8, y - tall * .10)]
            elif kind == 2:                                         # one with a loop above
                pts += [(x + w * .62, y - top * .62), (x + w * .66, y - top), (x + w * .36, y - top * .86), (x + w * .34, y - top * .2), (x + w * .75, y)]
            elif kind == 1:                                         # round
                pts += [(x + w * .72, y - top * .8), (x + w * .28, y - top), (x + w * .10, y - top * .3), (x + w * .45, y + tall * .03), (x + w * .74, y - top * .6), (x + w * .92, y - tall * .02)]
            else:
                pts += [(x + w * .34, y - top), (x + w * .46, y - top * .92), (x + w * .50, y - tall * .05), (x + w * .80, y - tall * .10)]
            x += w
        line = [(px + (y - py) * .28, py) for px, py in curve(pts, 9)]
        for a, b in zip(line, line[1:]):
            down = max(0, (b[1] - a[1]) / (math.dist(a, b) + 1e-6))
            r = pen * k * (.42 + .62 * down) * (1 + .1 * own.standard_normal())
            for q in np.linspace(0, 1, max(2, int(math.dist(a, b) / max(1, r * .5)))):
                cx, cy = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
        x += tall * own.uniform(.55, .95)


def postmark(a, cx, cy, r, own, colour="#2c2a36", much=.72):
    """A ring in a ring, a row of ticks, a star, and waves across what is next to it. y goes down."""
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    d, t = np.hypot(x - cx, y - cy) / r, np.arctan2(y - cy, x - cx)
    m = smooth(.03, .012, np.abs(d - 1)) + smooth(.022, .008, np.abs(d - .62)) + smooth(.09, .06, np.abs(d - .81)) * (np.sin(t * 26) > .25) * (np.abs(np.sin(t * .5 + .4)) > .28)
    star = .28 + .14 * np.cos(t * 5)
    m = m + smooth(.02, -.02, d - star)
    wave = np.abs(((y - cy) / r + .13 * np.sin((x - cx) / r * 5.2)) * 3.2 % 1 - .5)
    m = m + smooth(.13, .06, wave) * (x > cx + 1.12 * r) * (x < cx + 3.6 * r) * (np.abs(y - cy) < .78 * r)
    patchy = np.clip(.75 + .33 * cloud(h, w, 1.2, 3, 90), 0, 1)
    return lerp(a, hexed(colour), (np.clip(m, 0, 1) * patchy * much)[..., None])


def cancel():
    """The same by itself, for going on over a stamp. Ink where it is opaque."""
    w, h = 1024, 480
    ink = 1 - postmark(np.ones((h, w, 3)), w * 1.15 / 4.9, h / 2, w / 4.9, None, "#000000", 1.0)[..., 0]
    a = np.dstack([np.ones((h, w, 3)) * hexed("#35303f"), np.clip(ink * 1.05, 0, 1)])
    a = np.asarray(Image.fromarray((a * 255 + .5).astype(np.uint8)).resize((1024, 512), Image.LANCZOS))
    Image.fromarray(a).save(OUT / "postmark_cut.png", optimize=True)


def address(w, h, colour, ink, seed, names=(), stamp_at=None, airmail=False, face="segoesc.ttf", window=False):
    """The front of an envelope. stamp_at: where the corner is that a stamp of paper will be put on, to be cancelled there."""
    own = np.random.default_rng(seed)
    a = np.ones((h, w, 3)) * hexed(colour) * (1 + .012 * cloud(h, w, 1.5, 2, 60))[..., None]
    x, y = grid(h, w)
    if airmail:                                                       # red, white, blue, and nobody's in particular
        X, Y = x * w, y * h
        e = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
        band = smooth(h * .052, h * .048, e)
        k = ((X + Y) / (h * .085)) % 4
        a = lerp(a, np.where((k < 1.15)[..., None], hexed("#a8473d"), np.where(((k > 2) & (k < 3.15))[..., None], hexed("#35577a"), a)), band[..., None])
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((w * 2, h * 2), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    H, W = h * 2, w * 2
    left, yy = W * .33, H * .50
    for kind, text in enumerate(names):
        size = H * (.165 if kind == 0 else .125)
        d.text((left + H * .02 * kind, yy), text, font=script(int(size), face), fill=ink, anchor="ls")
        yy += H * .135
    for k in range(3 - min(2, len(names))):
        scrawl(d, left + H * .05 * (k + len(names)), yy, W * own.uniform(.32, .46), H * .036, ink, H * .0031, own)
        yy += H * .120
    for k in range(2):                                              # and who it is from
        scrawl(d, W * .055, H * (.125 + .068 * k), W * own.uniform(.18, .26), H * .020, ink, H * .0019, own)
    out = np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255
    if stamp_at:
        out = postmark(out, w * stamp_at[0], h * stamp_at[1], h * .098, own)
    X, Y = x * w, y * h
    e = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    out = out * (1 - .10 * smooth(14, 0, e + 4 * cloud(h, w, 1.2, 4, 80)))[..., None]
    return np.clip(out * (1 - .05 * strokes(h, w, 18, (60, 260), (1, 3), .05, None, (.2, .8)))[..., None], 0, 1)


def letters():
    """The two big ones that lean against the wall, and six more, two by three."""
    keep("letter_wist_x", address(1024, 720, "#efe3c8", "#27324e", 3, ("Wist", "108"), (.66, .19))[::-1])
    keep("letter_ceri_x", address(1024, 720, "#b7c7cc", "#3a2a26", 8, ("Ceri", "108"), (.66, .19), face="Inkfree.ttf")[::-1])
    sheet = np.zeros((1024, 1024, 3))
    kinds = [dict(colour="#f1e8d2", ink="#30323c", airmail=True), dict(colour="#d9b9a0", ink="#3b2b2a"), dict(colour="#efe9dc", ink="#2c4664", names=("108",)),
             dict(colour="#c3cbb0", ink="#2f3a2c"), dict(colour="#e9d6a4", ink="#4a2f2a"), dict(colour="#f3ecdc", ink="#6a2f38", airmail=True)]
    for k, kind in enumerate(kinds):
        i, j = k % 2, k // 2
        one = address(512, 341, seed=20 + k, stamp_at=(.64, .20), **kind)
        sheet[j * 341:j * 341 + 341, i * 512:i * 512 + 512] = one
    keep("letters_x", sheet[::-1])


def linings():
    """What envelopes are printed with inside, so that nobody can read them against the light. Six, three by two."""
    w, h = 341, 512
    x, y = grid(h, w)
    X, Y = x * w, y * h
    grain = cloud(h, w, .8, 10, 200)
    out = np.zeros((1024, 1024, 3))

    def put(k, tone, ink, ground="#ece6d8", much=.85):
        tone = np.clip(tone, 0, 1) * np.clip(.88 + .10 * cloud(h, w, 1.2, 3, 90), 0, 1)
        a = lerp(hexed(ground) * (1 + .02 * grain)[..., None], hexed(ink), (tone * much)[..., None])
        i, j = k % 3, k // 3
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        out[j * 512:j * 512 + 512, i * 341:i * 341 + 341] = np.asarray(im, float) / 255
    P = TAU / 42.6
    put(0, smooth(-.15, .15, np.sin((Y + 9 * np.sin(X * P)) * TAU / 25.6)), "#5f7f9c")                          # waves
    u, v = (X / 42.6) % 1 - .5, (Y / 42.6) % 1 - .5
    odd = (np.floor(X / 42.6) + np.floor(Y / 42.6)) % 2
    put(1, smooth(.10, .20, np.abs(np.where(odd, u, v)) % .25) * .8, "#6f8a7a")                                    # a basket
    r_ = np.hypot((X / 42.6 + np.floor(Y / 36.6) % 2 * .5) % 1 - .5, (Y / 36.6) % 1 - .5)
    t = np.arctan2((Y / 36.6) % 1 - .5, (X / 42.6 + np.floor(Y / 36.6) % 2 * .5) % 1 - .5)
    put(2, smooth(.03, -.03, r_ - .27 - .10 * np.cos(t * 5)) - smooth(.10, .07, r_), "#a8766a")                    # flowers
    d1 = np.hypot((X / 42.6) % 1 - .5, (Y / 42.6) % 1)
    scale = np.minimum(np.hypot((X / 42.6) % 1 - .5, (Y / 32) % 1 - 1), 9)
    put(3, smooth(.02, .36, np.abs(np.sin(scale * 11))), "#4f7a80")                                                   # scales
    cross = np.minimum(np.abs(((X + Y) / 34.1) % 1 - .5), np.abs(((X - Y) / 34.1) % 1 - .5))
    put(4, smooth(.12, .07, cross) + smooth(.17, .12, np.hypot(((X + Y) / 34.1) % 1 - .5 - 0, ((X - Y) / 34.1) % 1 - .5) - .06), "#3f5170")
    leaf = np.abs(np.sin(X * TAU / 85.25)) * .5
    put(5, smooth(.0, .10, np.sin((Y + 22 * np.abs((X / 42.6) % 1 - .5) * 2) * TAU / 32) - .15) * smooth(.02, .06, np.abs((X / 42.6) % 1 - .5)), "#a98a4a")
    keep("linings_x", np.asarray(Image.fromarray((np.clip(out, 0, 1)[:1024, :1023] * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS), float)[::-1] / 255)


def cards():
    """Four pictures, two by two: the bay by day and the mountains by night, for the window; the front of a greeting and its inside."""
    n = 512
    sheet = np.zeros((1024, 1024, 3))
    # By day.
    p = Print(n, n, "#a9cdd2")
    p.lay(1 - p.y * 1.6, "#5f9db4")
    c = cloud(n, n, 1.6, 2, 60, (3, 1))
    p.lay(smooth(.4, 1.5, c) * (p.y < .5), "#f7f1e0", .9)
    p.ground(lambda x: .52 + 0 * x, "#3f8791")
    p.lay((p.y > .52) * smooth(.2, .9, np.sin(np.maximum(p.y - .52, 0) ** .6 * 120 + 2 * cloud(n, n, 1.6, 2, 40, (4, 1)))), "#8fc3bd", .6)
    p.poly(curve([(0, .40), (.10, .37), (.22, .43), (.33, .50), (.40, .53), (0, .54)]), "#6f8f6a")
    p.poly(curve([(1, .33), (.86, .36), (.74, .44), (.66, .52), (1, .54)]), "#7f9a74")
    p.poly(curve([(.52, .60), (.57, .625), (.66, .622), (.71, .595)], 5), "#9c4a3c"); p.poly([(.61, .59), (.615, .41), (.70, .585)], "#fbf6e6"); p.poly([(.603, .59), (.60, .44), (.545, .588)], "#efe0bd")
    p.ground(lambda x: .86 - .14 * smooth(.6, 1.05, x) + .015 * np.sin(x * 9), "#e3cf9f")
    p.ground(lambda x: .95 - .06 * smooth(.45, 0, x) + .01 * np.sin(x * 14), "#87965c")
    for k in range(26):
        x = .02 + k * .018
        p.line(curve([(x, 1), (x + .01, .93 - .02 * math.sin(k)), (x + .03 * math.sin(k * 2.1), .85 - .03 * math.sin(k * 3))], 5), .005, "#5f7440")
    for x, y in ((.30, .20), (.36, .235), (.24, .25)):
        p.line(curve([(x - .028, y - .008), (x - .012, y - .014), (x, y), (x + .012, y - .014), (x + .028, y - .008)], 4), .005, "#3a4a50")
    sheet[:n, :n] = p.a * (1 + .02 * cloud(n, n, .4, 60, 400))[..., None]
    # By night.
    p = Print(n, n, "#1f2c4c")
    p.lay(smooth(.1, .75, p.y), "#5b6a92")
    for _ in range(90):
        p.disc(dice.uniform(0, 1), dice.uniform(0, .5), dice.uniform(.0015, .0045), "#f4ecd0")
    p.disc(.76, .47, .16, "#f4e3b0", much=.15); p.disc(.76, .47, .058, "#f8ecc8")                    # the window shows what is between .35 and .93
    low = .14
    p.poly([(x, y + low) for x, y in ((0, .60), (.12, .42), (.20, .50), (.38, .25), (.50, .42), (.58, .36), (.76, .55), (.88, .44), (1, .56), (1, 1), (0, 1))], "#3c4a72")
    for a_, b_, c_, e_ in (((.38, .25), (.30, .36), (.37, .345), (.455, .36)), ((.58, .36), (.535, .405), (.585, .40), (.63, .415)), ((.12, .42), (.075, .485), (.125, .475), (.16, .465))):
        p.poly([(x, y + low) for x, y in (a_, b_, c_, e_)], "#e6eaf0")
    p.ground(lambda x: .66 + .04 * np.sin(x * 7), "#2c3a58")
    for k in range(34):
        x, s = dice.uniform(0, 1), dice.uniform(.05, .10)
        y = .72 + .05 * math.sin(x * 7) + dice.uniform(0, .10)
        for t in (0, .33, .6):
            p.poly([(x - s * .36 * (1 - t * .7), y - s * t), (x, y - s * (t + .75)), (x + s * .36 * (1 - t * .7), y - s * t)], "#1a2740")
    p.ground(lambda x: .86 + .02 * np.sin(x * 8 + 2), "#dfe4ee"); p.lay(smooth(.82, 1.1, p.y), "#8f9cc0", .6)
    p.poly([(.62, .885), (.62, .815), (.685, .765), (.75, .815), (.75, .885)], "#2a2333"); p.poly([(.60, .822), (.685, .748), (.77, .822), (.755, .835), (.685, .776), (.615, .835)], "#eef1f6")
    p.poly([(.645, .865), (.645, .83), (.675, .83), (.675, .865)], "#ffd27a"); p.poly([(.70, .865), (.70, .83), (.73, .83), (.73, .865)], "#ffd27a")
    p.lay(smooth(.12, .0, np.hypot(p.x - .685, (p.y - .90) * 2)), "#ffd27a", .35)
    sheet[:n, n:] = p.a * (1 + .02 * cloud(n, n, .4, 60, 400))[..., None]
    # The front of a card: a bunch of something, in a jug.
    p = Print(n, n, "#e9ddc2")
    p.lay(smooth(.55, .1, np.hypot(p.x - .5, p.y - .42)), "#f6eed8")
    for k in range(19):                                                    # the back row first, then the ones in front of it
        row, i, many = (0, k, 8) if k < 8 else (1, k - 8, 6) if k < 14 else (2, k - 14, 5)
        a = -math.pi / 2 + (i - (many - 1) / 2) * (.30, .33, .36)[row] + .05 * math.sin(k * 7)
        far = (.38, .27, .15)[row] + .02 * math.sin(k * 2.7)
        x, y = .5 + math.cos(a) * far, .60 + math.sin(a) * far * 1.18
        p.line(curve([(.5 + .02 * math.cos(a), .66), (.5 + math.cos(a) * far * .55, .60 + math.sin(a) * far * .72), (x, y)], 6), .007, "#5c7048")
        c = ("#b4604a", "#cf9a4c", "#7d90a8", "#d9b7a0")[k % 4]
        for q in range(8):
            t = TAU * q / 8 + k
            p.disc(x + math.cos(t) * .036, y + math.sin(t) * .036, .021, "#4a3426", much=.10)
            p.disc(x + math.cos(t) * .034, y + math.sin(t) * .034, .018, c)
        p.disc(x, y, .024, c); p.disc(x, y, .014, "#4a3426"); p.disc(x - .003, y - .003, .006, "#d9b45c")
        xx, yy = .5 + math.cos(a + .08) * far * .62, .60 + math.sin(a + .08) * far * .72
        p.poly(curve([(xx, yy), (xx + .035, yy - .03), (xx + .06, yy - .015), (xx + .03, yy + .012), (xx, yy)], 4), "#738a58")
    p.poly(curve([(.40, .62), (.60, .62), (.585, .68), (.65, .77), (.62, .88), (.38, .88), (.35, .77), (.415, .68), (.40, .62)]), "#4f7486")
    p.line(curve([(.60, .67), (.70, .69), (.71, .78), (.645, .82)]), .020, "#4f7486"); p.lay(smooth(.10, .02, np.hypot((p.x - .43) * 1.8, p.y - .77)), "#c9dcd8", .6)
    p.line([(.37, .745), (.63, .745)], .012, "#e9ddc2"); p.lay(smooth(.10, 0, np.hypot((p.x - .5) * .45, (p.y - .89) * 3)) * (p.y > .88), "#8a7a5c", .5)
    e = np.minimum(np.minimum(p.x, 1 - p.x), np.minimum(p.y, 1 - p.y))
    p.lay(smooth(.004, .001, np.abs(e - .045)), "#4f7486")
    sheet[n:, :n] = worn_print(p.a, much=.5)
    # Its inside: hills under a moon, for things to stand up in front of.
    p = Print(n, n, "#22375a")
    p.lay(smooth(.2, .9, p.y), "#7a6f96"); p.lay(smooth(.55, .95, p.y), "#d99a80", .6)
    for _ in range(70):
        p.disc(dice.uniform(0, 1), dice.uniform(0, .55), dice.uniform(.002, .006), "#f6ebc8")
    p.lay(smooth(1.0, 1.8, cloud(n, n, 1.6, 2, 40, (4, 1))) * (p.y < .6), "#a59ab8", .5)
    p.ground(lambda x: .74 + .06 * np.sin(x * 6 + 1), "#3f4c6c"); p.ground(lambda x: .85 + .04 * np.sin(x * 8), "#2a3a50")
    sheet[n:, n:] = p.a * (1 + .02 * cloud(n, n, .4, 60, 400))[..., None]
    keep("cards_x", sheet[::-1])


def airmail():
    """The stripe round an envelope that has flown, but all over. Forty centimetres; the paper is thin and has been folded."""
    n = 256
    x, y = grid(n, n)
    k = ((x + y) * 4) % 4
    a = np.ones((n, n, 3)) * hexed("#efe8d8")
    a = lerp(a, hexed("#a5483e"), (smooth(.0, .05, k) * smooth(1.05, 1.0, k))[..., None])
    a = lerp(a, hexed("#3a5b7c"), (smooth(2, 2.05, k) * smooth(3.05, 3.0, k))[..., None])
    keep("airmail_c", a * (.96 + .03 * cloud(n, n, 1.4, 2, 60) + .02 * strokes(n, n, 200, (20, 70), (.6, 1.2), .3))[..., None])


def matchlabel():
    """The top of a box of matches, in three inks and no words: a moth that has seen a candle."""
    w, h = 1024, 696
    p = Print(w, h, "#d8b465")
    W, c = p.wide, p.wide / 2
    a = np.arctan2(p.y - .56, p.x - c)
    r = np.hypot(p.x - c, p.y - .56)
    p.lay(smooth(-.2, .2, np.sin(a * 24)) * smooth(.12, .16, r), "#c98a3e", .8)
    p.lay(smooth(.34, .05, r), "#f3dc9c", .8)
    p.poly([(c - .045, 1), (c - .04, .62), (c + .04, .62), (c + .045, 1)], "#f1e6cc")
    p.poly(curve([(c - .04, .62), (c - .045, .66), (c - .052, .76), (c - .032, .80), (c - .022, .68)], 5), "#fff6e0")
    p.line([(c, .63), (c + .003, .59)], .008, "#2a2a30")
    p.poly(curve([(c, .60), (c - .035, .54), (c - .018, .45), (c + .006, .37), (c + .030, .47), (c + .036, .545), (c, .60)]), "#c9502f"); p.poly(curve([(c, .595), (c - .018, .55), (c + .002, .46), (c + .019, .55), (c, .595)]), "#fbe3a0")
    for s in (-1, 1):
        for x0, y0, k in ((.34, .40, 1.0),):
            P = lambda pts: [(c + s * (x0 + x * k), y0 + y * k) for x, y in pts]
            for q in (-1, 1):
                R_ = lambda pts: P([(q * x, y) for x, y in pts])
                p.poly(R_(curve([(0, .02), (.05, .05), (.10, .13), (.06, .17), (0, .10)], 6)), "#4d6d72")
                p.poly(R_(curve([(0, -.02), (.05, -.10), (.14, -.15), (.17, -.12), (.14, -.02), (.06, .06), (0, .05)], 6)), "#264a58")
                p.disc(*R_([(.095, -.065)])[0], .022, "#f1e6cc"); p.disc(*R_([(.095, -.065)])[0], .012, "#c9502f")
                p.line(R_(curve([(.005, -.05), (.03, -.11), (.055, -.13)], 5)), .006, "#264a58")
            p.poly(blob(*P([(0, .03)])[0], .014, .075, 0), "#1c2f38")
    edge = np.minimum(np.minimum(p.x, W - p.x), np.minimum(p.y, 1 - p.y))
    p.lay(smooth(.078, .074, edge), "#264a58"); p.lay(smooth(.006, .003, np.abs(edge - .050)), "#d8b465"); p.lay(smooth(.004, .001, np.abs(edge - .066)), "#d8b465")
    keep("matchlabel_x", worn_print(p.a * (1 + .03 * cloud(h, w, .6, 20, 300))[..., None], much=1.2)[::-1])


def kerchief():
    """The quilt: a cotton handkerchief with a drawn border, a stripe that crosses itself, and a flower in one corner."""
    n = 1024
    p = Print(n, n, "#ece4d2")
    e = np.minimum(np.minimum(p.x, 1 - p.x), np.minimum(p.y, 1 - p.y))
    for at, wide, c, much in ((.095, .030, "#7f9aa6", .62), (.140, .007, "#7f9aa6", .75), (.160, .004, "#a86a58", .75), (.052, .005, "#a86a58", .7)):
        for q in (p.x, 1 - p.x, p.y, 1 - p.y):
            p.lay(smooth(.0015, -.0015, np.abs(q - at) - wide / 2), c, much * .75)
    hem = smooth(.0024, .0008, np.abs(e - .026)) * (np.sin((p.x + p.y) * TAU * 95) > -.3)
    p.lay(hem, "#c9bfa8", .9)
    for cx, cy, s, t0 in ((.255, .745, 1, 0), (.745, .255, .8, 2)):
        for k in range(3):
            t = -math.pi / 2 + (k - 1) * .75 + t0
            tip = (cx + math.cos(t) * .085 * s, cy + math.sin(t) * .085 * s)
            p.line(curve([(cx - .01, cy + .07 * s), (cx, cy), tip], 8), .0045, "#6f8a62")
            for q in range(5):
                u = TAU * q / 5 + k
                p.disc(tip[0] + math.cos(u) * .017 * s, tip[1] + math.sin(u) * .017 * s, .0135 * s, ("#a86a58", "#7f9aa6", "#c99a55")[k])
            p.disc(*tip, .009 * s, "#e9d28a")
        for sgn in (-1, 1):
            p.poly(curve([(cx, cy + .05 * s), (cx + sgn * .035 * s, cy + .015 * s), (cx + sgn * .06 * s, cy + .022 * s), (cx + sgn * .03 * s, cy + .055 * s), (cx, cy + .05 * s)], 6), "#7d966c")
    thread = .5 + .5 * np.sin(p.x * TAU * 128) * np.sin(p.y * TAU * 128)
    a = p.a * (.955 + .035 * thread + .015 * cloud(n, n, 1.9, 1, 10))[..., None]
    keep("kerchief_c", a[::-1])
    puff = cloud(n, n, 2.0, 2, 14)
    bumps("kerchief_n", (thread * 1.1 + puff * 2.4 + hem * 1.5)[::-1], .55)


def hall():
    """What is out there, for somebody whose eyes are a fifteenth as far apart: all of it out of focus. Half a globe of it."""
    if "--hall" not in sys.argv:
        return print("hall_x: left as it is; --hall <a panorama, 2 by 1> makes it")
    im = Image.open(sys.argv[sys.argv.index("--hall") + 1]).convert("RGB")
    a = (np.asarray(im, float) / 255) ** 2.2
    h, w = a.shape[:2]
    a = a[:, w // 4:w // 4 + w // 2]
    r = h // 64                                                       # a round hole makes round blurs
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    disc = smooth(r + .5, r - 1.5, np.hypot(x, y))
    big = np.pad(a, ((r * 2,) * 2, (r * 2,) * 2, (0, 0)), mode="edge")
    k = np.zeros(big.shape[:2])
    k[:2 * r + 1, :2 * r + 1] = disc / disc.sum()
    k = np.fft.fft2(np.roll(k, (-r, -r), (0, 1)))
    big = np.minimum(big, .8) + np.maximum(big - .8, 0) * 3
    out = np.dstack([np.real(np.fft.ifft2(np.fft.fft2(big[..., c]) * k)) for c in range(3)])[2 * r:-2 * r, 2 * r:-2 * r]
    out = np.clip(out, 0, 1) ** (1 / 2.2)
    keep("hall_x", np.asarray(Image.fromarray((out * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS), float)[::-1] / 255)


ALL = [paper, kraft, splint, sheetmetal, oldbrass, twine, cotton, wax, biscuit, lead, stamps, cancel, postcard, letters, linings, cards, airmail, matchlabel, kerchief, hall]
if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if any(f.__name__ == a for f in ALL)]
    for f in ALL:
        if not names or f.__name__ in names:
            dice = np.random.default_rng(sum(map(ord, f.__name__)) * 108)      # so that one can be made again without the rest
            f()
