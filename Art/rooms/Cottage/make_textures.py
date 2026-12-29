"""The cottage's pictures. Wood, stone and cloth come from Poly Haven and ambientCG by way of the CC0 mirror, and are made smaller,
lighter and less orange here; the knitting, the frost, the fleece, what is stuffed between the logs and what is written on the map
are drawn.

    uv run --no-project --with pillow --with numpy --with scipy python Art/rooms/Cottage/make_textures.py [name ...]

logs_big.jpg    eight logs, one above the other, 2.6 m of each: split as they dried, and some gone over with an adze
chink_big.jpg   six ways of stopping the gap between two: daub, daub that has fallen out, tow, moss. 1.6 m of each
sheepskin       locks of wool, dark at the root
crust           snow that the wind has been at, with a grain in it that catches the light
red_check       gingham, woven thread by thread, and tartan, which is a blanket
plait           three strips of old shirt, for the rug
wicker          willow, woven in and out of its stakes, for baskets
firs_cut.png    boughs to cut out, stalk at the bottom: bare and seen from below | under snow | more snow | a spray at the end of one
far_firs_cut.png is made by picture_firs.py, out of the trees themselves
"""
import math
import os
import pathlib
import random
import sys
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "Assets/Udurgh/Rooms/Cottage/Textures"
CACHE = REPO / "Art/.cache/cottage"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")
rng = random.Random(6)


def fetch(name, colour="diff"):
    got = []
    for kind in (colour, "nor_gl"):
        path = CACHE / f"{name}_{kind}.jpg"
        if not path.exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(f"{LIBRARY}/polyhaven/textures/{name}/textures/{name}_{kind}_2k.jpg", path)
        got.append(Image.open(path).convert("RGB"))
    return got


def scan(name, kind="Color"):
    """One of ambientCG's: Color, NormalGL."""
    path = CACHE / f"{name}_2K-JPG_{kind}.jpg"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{LIBRARY}/packs/ambientcg-materials/{name}/{path.name}", path)
    return Image.open(path).convert("RGB")


arr = lambda im: np.asarray(im, np.float32) / 255
gray = lambda a: a @ np.array([.3, .59, .11], np.float32)
step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
picture = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def fog(w, h, size, seed, octaves=3):
    """Noise that joins up at all four edges, about 0 and mostly within 1. size: how large its lumps are, in pixels, across and up."""
    r, out = np.random.default_rng(seed), 0
    for o in range(octaves):
        sx, sy = size[0] / 2 ** o, size[1] / 2 ** o
        out = out + ndimage.gaussian_filter(r.standard_normal((h, w)).astype(np.float32), (sy, sx), mode="wrap") * math.sqrt(sx * sy) * .6 ** o
    return ((out - out.mean()) / out.std()).astype(np.float32)


def slopes(high):
    """What heights in pixels lean by, to the right and up."""
    return (np.roll(high, -1, 1) - np.roll(high, 1, 1)) / 2, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) / 2


def relief(dx, dy):
    n = np.dstack([-dx, -dy, np.ones_like(dx)])
    return picture(n / np.linalg.norm(n, axis=2, keepdims=True) / 2 + .5)


def leaning(im):
    """The other way about: how much a normal map leans."""
    n = arr(im) * 2 - 1
    z = np.maximum(n[..., 2], .25)
    return -n[..., 0] / z, -n[..., 1] / z


def save(im, name, q=88):
    im.save(OUT / f"{name}.jpg", quality=q)


def graded(im, size, gamma=1.0, grey=0.0, mean=None):
    """Smaller; gamma under 1 lifts the darks; grey takes colour out; mean is what it should come to on average."""
    a = np.asarray(im.resize((size, size), Image.LANCZOS), float) / 255
    a = a ** gamma
    lum = a @ np.array([.3, .59, .11])
    a = a * (1 - grey) + lum[..., None] * grey
    if mean:
        a *= np.array(mean) / 255 / a.reshape(-1, 3).mean(0)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"))


def borrowed():
    for name, out, size, how, colour in (
            ("wood_floor_worn", "floor_worn", 1024, dict(gamma=.9, grey=.12, mean=(168, 116, 70)), "diff"),
            ("hinoki_planks", "roof_boards", 1024, dict(gamma=1, grey=.05, mean=(178, 136, 92)), "diff"),
            ("rock_wall_03", "fieldstone", 1024, dict(gamma=.9, grey=.62, mean=(188, 184, 176)), "diff"),
            ("rough_wood", "weathered", 1024, dict(gamma=.85, grey=.2, mean=(150, 136, 120)), "diff")):
        c, n = fetch(name, colour)
        save(graded(c, size, **how), out + "_c")
        save(n.resize((size, size), Image.LANCZOS), out + "_n", 90)


def woven(name, stripes, over, threads=256, fuzz=.5, seed=3, bump=1.5):
    """A cloth, thread by thread. stripes: the colours that the threads are dyed, and how many of each, the same down it as across.
    over(i, j): whether the thread that goes up, the i-th, lies over the j-th that goes across."""
    K, S = 8, 1024
    row = [c for c, n in stripes for _ in range(n)]
    dyed = np.array([hexa(row[i * len(row) * (threads // len(row)) // threads % len(row)]) for i in range(threads)], np.float32)
    n = threads * K
    k = np.arange(n) // K
    off = ((np.arange(n) % K) + .5) / K * 2 - 1
    up = over(k[None, :], k[:, None])                                                # [row, column]
    r = np.random.default_rng(seed)
    slub = 1 + .05 * r.standard_normal((2, threads)).astype(np.float32)              # no two threads are as thick, or took the dye alike
    warp, weft = dyed[k][None, :, :] * slub[0][k][None, :, None], dyed[k][:, None, :] * slub[1][k][:, None, None]
    c = np.where(up[..., None], warp, weft)
    side = np.where(up, off[None, :], off[:, None])                                  # how far from the middle of the thread on top,
    way = np.where(up, off[:, None], off[None, :])                                   # and along it, to where it goes under
    high = np.sqrt(np.clip(1 - side ** 2 * .85, 0, 1)) * (.72 + .28 * np.sqrt(np.clip(1 - way ** 2 * .8, 0, 1)))
    twist = .5 + .5 * np.sin((way * 1.6 + side * 1.2) * math.pi)
    c = c * (.42 + .62 * high + .06 * twist)[..., None]
    small = lambda a: arr2(a, S, S)
    c = np.dstack([small(c[..., i]) for i in range(3)])
    hair = fog(S, S, (5, 5), seed + 1, 2) * .02 * fuzz + fog(S, S, (90, 90), seed + 2) * .022
    save(picture(c * (1 + hair)[..., None]), name + "_c", 90)
    save(relief(*(q * bump for q in slopes(small(high) + .10 * fog(S, S, (5, 5), seed + 5, 2) * fuzz))), name + "_n", 88)


def gingham():
    """Checks an inch across, and threads that one has to look for."""
    red, cream = "#a3292d", "#ece2ce"
    woven("red_check", [(red, 11), (cream, 11)] * 1, lambda i, j: (i + j) % 2 == 0, threads=264)


def tartan():
    """A shepherd's blanket: grey and cream, two over and two under, with a line of ochre and one of red."""
    dark, cream, ochre, red = "#3f3d3d", "#d8cdb8", "#a9803f", "#8d3a34"
    half = [(dark, 22), (cream, 6), (dark, 4), (cream, 4), (dark, 4), (cream, 14), (red, 3), (cream, 14)]
    sett = [*half, (dark, 4), (cream, 4), (dark, 4), (cream, 6), (dark, 22), (cream, 7), (ochre, 3), (cream, 7)]
    assert sum(n for _, n in sett) == 128
    woven("tartan", sett, lambda i, j: (i + j) % 4 < 2, threads=256, fuzz=1.4, seed=8, bump=1.8)


def pine():
    """The logs. The pine is a very orange one, so only its light and dark are kept, and they are given a wood's colours."""
    c, n = fetch("coated_pine")
    a = np.asarray(c.resize((1024, 1024), Image.LANCZOS), float) / 255 @ np.array([.3, .59, .11])
    lo, hi = np.percentile(a, (1, 99))
    a = np.clip((a - lo) / (hi - lo), 0, 1) ** .8
    at = (0, .3, .65, 1)
    ramp = ((92, 58, 34), (156, 108, 66), (205, 158, 106), (232, 198, 148))
    save(Image.fromarray(np.stack([np.interp(a, at, [q[i] for q in ramp]) for i in range(3)], -1).astype("uint8")), "pine_log_c")
    save(n.resize((1024, 1024), Image.LANCZOS), "pine_log_n", 90)


def ends():
    """The sawn end of a log, photographed, drawn out to a round, with the cracks it got as it dried."""
    n = 1024
    a = arr(scan("TreeEnd004").resize((n, n), Image.LANCZOS))
    inside = ndimage.binary_fill_holes(ndimage.binary_opening(gray(a) > .22, iterations=4))
    label, k = ndimage.label(inside)
    inside = label == 1 + np.argmax(ndimage.sum(inside, label, range(1, k + 1)))
    cy, cx = ndimage.center_of_mass(inside)
    turns = np.linspace(0, 2 * math.pi, 361)[:-1]
    far = np.array([max(r for r in range(60, 600, 2) if inside[int(np.clip(cy + math.sin(t) * r, 0, n - 1)), int(np.clip(cx + math.cos(t) * r, 0, n - 1))]) for t in turns], np.float32)
    far = ndimage.gaussian_filter1d(far, 2, mode="wrap") * .985
    m = 512
    y, x = np.mgrid[0:m, 0:m] / (m / 2) - 1
    t, d = np.arctan2(y, x) % (2 * math.pi), np.hypot(x, y)
    reach = np.interp(t, np.append(turns, 2 * math.pi), np.append(far, far[0])) * np.minimum(d / .93, 1.0)
    c = np.dstack([ndimage.map_coordinates(a[..., i], [cy + np.sin(t) * reach, cx + np.cos(t) * reach], order=1, mode="nearest") for i in range(3)])
    c = c / c.reshape(-1, 3).mean(0) * np.array([.80, .66, .46]) * (1 + (gray(c)[..., None] - gray(c).mean()) * .5)
    c *= (1 - .60 * step(d, .90, .95))[..., None]                                   # what bark is left on it
    c *= (1 - .10 * np.clip(fog(m, m, (60, 60), 4), 0, 2))[..., None]
    big = Image.new("L", (m * 3, m * 3), 0)
    d_ = ImageDraw.Draw(big)
    for t0, near, long, w in ((.6, .02, .92, 15), (2.7, .10, .70, 9), (4.4, .05, .80, 11), (5.5, .30, .90, 8), (3.5, .45, .92, 6), (1.7, .5, .93, 7)):
        p = [(m * 1.5 * (1 + math.cos(t0 + .035 * math.sin(k * .55 + t0 * 9) + .010 * math.sin(k * 2.1)) * (near + (long - near) * k / 14)), m * 1.5 * (1 + math.sin(t0 + .035 * math.sin(k * .55 + t0 * 9) + .010 * math.sin(k * 2.1)) * (near + (long - near) * k / 14))) for k in range(15)]
        for k in range(14):
            d_.line([p[k], p[k + 1]], fill=255, width=max(2, round(w * (k + 1) / 14)))
    crack = arr(big.filter(ImageFilter.GaussianBlur(1.6)).resize((m, m), Image.LANCZOS))[..., None]
    save(picture(c * (1 - crack) + hexa("#2c1c10") * crack), "log_end_c", 90)


def split(w, h, seed, checks, long):
    """The cracks that a log gets along its grain as it dries, widest in the middle of their length: how deep, 0 to 1. Drawn on from
    one end to the other."""
    r = random.Random(seed)
    im = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(im)
    for _ in range(checks):
        x, y, run, fat = r.uniform(0, w * 2), h * 2 * r.gauss(.5, .20), r.uniform(*long) * 2, r.uniform(2.0, 7.0)
        k, a = int(run / 14), r.uniform(-.012, .012)
        line = []
        for i in range(k + 1):
            line.append((x + i * 14, y))
            a = a * .9 + r.gauss(0, .010)
            y += 14 * a + r.gauss(0, .5) + (r.choice((-5, 5)) if r.random() < .035 else 0)
        for i in range(k):
            f = i / k
            thick = fat * math.sin(math.pi * min(1, f * 1.05 + .02)) ** .7
            if thick > .7:
                for by in (0, -w * 2):
                    d.line([(line[i][0] + by, line[i][1]), (line[i + 1][0] + by, line[i + 1][1])], fill=255, width=max(1, round(thick)))
    return arr(im.resize((w, h), Image.LANCZOS))


def logs():
    """Eight of them, 256 tall. Six are photographs of a wall of poles, with the green and the shade between them taken out; two are
    pine with its knots in. Their light and dark is kept, and each is given a colour of wood of its own."""
    W, H = 2048, 256
    wall, bump = fetch("beam_wall_01")
    pine, knots = fetch("coated_pine")
    wall, wx, wy = arr(wall), *leaning(bump)
    pine, px, py = arr(pine), *leaning(knots)
    pick = [(wall, wx, wy, a, b) for a, b in ((18, 328), (366, 664), (704, 944), (986, 1296), (1334, 1664), (1704, 2016))]
    pick += [(pine, px, py, 440, 690), (pine, px, py, 1490, 1750)]
    ramps = (("#59371f", "#b98650", "#e2bd87"), ("#4a3120", "#a3764a", "#d3ab78"), ("#5b3c26", "#c79a62", "#efd3a2"), ("#43291a", "#93643c", "#c69a66"),
                       ("#5a3f28", "#b98d5e", "#e2c094"), ("#4f2f1c", "#ad7440", "#dba970"), ("#5f3a1e", "#c08b52", "#e6c08a"), ("#4b2e1c", "#a87a4c", "#d8b17c"))
    out, nx, ny = [], [], []
    for k, ((c, sx, sy, a, b), ramp) in enumerate(zip(pick, ramps)):
        fit = lambda q: arr2(q[a:b], W, H)
        g = fit(gray(c))
        g = g / np.maximum(.05, ndimage.gaussian_filter(g, (26, 260), mode=("nearest", "wrap")))     # its roundness, and the damp
        g = ndimage.gaussian_filter(g, (.35, .8), mode=("nearest", "wrap"))
        lo, hi = np.percentile(g, (2 if k < 6 else .3, 98))
        g = np.clip((g - lo) / (hi - lo), 0, 1.15) ** (1 if k < 6 else 1.25)
        tone = fog(W, H, (260, 40), 40 + k)
        streak = fog(W, H, (150, 2.2), 60 + k, 2)                     # the grain
        v = np.clip(.12 + .66 * g + .055 * tone + .060 * streak, 0, 1)
        col = np.dstack([np.interp(v, (0, .5, 1), [hexa(q)[i] for q in ramp]) for i in range(3)])
        grey = np.clip(.18 * fog(W, H, (190, 30), 80 + k) - .02, 0, .35)[..., None]                    # where hands and smoke have been
        col = col * (1 - grey) + (gray(col)[..., None] * np.array([.86, .80, .72], np.float32)) * grey
        dx, dy = fit(sx), fit(sy)
        dx, dy = dx - ndimage.gaussian_filter1d(dx, 60, axis=1, mode="wrap"), dy - ndimage.gaussian_filter(dy, (20, 90), mode=("nearest", "wrap"))
        if k in (1, 3, 5, 7):                                        # gone over with an adze: a row of shallow bites, each with an edge
            r = random.Random(k)
            high, x = np.zeros((H, W), np.float32), 0
            yy, xx = np.mgrid[0:H, 0:W]
            bites = []
            for row in range(3):
                x = r.uniform(0, 60)
                while x < W - 40:
                    long = r.uniform(70, 130)
                    bites.append((x + long / 2, H * (row + .5) / 3 + r.uniform(-14, 14), long * .62, H / 5.2 * r.uniform(.8, 1.15)))
                    x += long
            for cx, cy, a_, b_ in bites:
                q = ((xx - cx) / a_) ** 2 + ((yy - cy) / b_) ** 2
                high = np.minimum(high, -(1 - q) * 5.0 * (q < 1))
            high = ndimage.gaussian_filter(high, .9, mode="wrap")
            hx, hy = slopes(high)
            dx, dy = dx + hx, dy + hy
            col = col * (1 + np.clip(-.10 * hx + .10 * hy, -.12, .12))[..., None]
        crack = split(W, H, 7 + k, 7 if k < 6 else 4, (260, 1300))
        wide = ndimage.gaussian_filter(crack, 1.6, mode=("nearest", "wrap"))
        col = col * (1 - .22 * np.clip(wide * 2, 0, 1))[..., None]
        col = col * (1 - crack[..., None] * .93) + hexa("#1d120a") * crack[..., None] * .93
        hx, hy = slopes(-wide * 9)
        out.append(col)
        nx.append(dx * .9 + hx)
        ny.append(dy * .9 + hy)
    # The first at the bottom, where v is 0.
    save(picture(np.concatenate(out[::-1])), "logs_big", 88)
    save(relief(np.concatenate(nx[::-1]), np.concatenate(ny[::-1])), "logs_big_n", 90)


arr2 = lambda a, w, h: np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w, h), Image.LANCZOS))


def strands(w, h, count, long, colours, seed, lean=.35, fat=1.4, at=None, curl=.25):
    """Fibres laid over one another, the ones underneath in the dark: a colour and a height. It joins up from left to right."""
    r = random.Random(seed)
    K = 2
    im, high = Image.new("RGB", (w * K, h * K), tuple(int(v * 60) for v in hexa(colours[0]))), Image.new("L", (w * K, h * K), 0)
    d, e = ImageDraw.Draw(im), ImageDraw.Draw(high)
    for n in range(count):
        f = n / count
        x, y = r.uniform(0, w) * K, (at(r) if at else r.uniform(-.05, 1.05) * h) * K
        a, bend, k = r.gauss(0, lean) + (math.pi if r.random() < .5 else 0), r.gauss(0, curl), 6
        c = hexa(r.choice(colours)) * (.30 + .78 * f) * r.uniform(.82, 1.15)
        pts = [(x, y)]
        for i in range(k):
            s = r.uniform(*long) * K / k
            x, y, a = x + math.cos(a) * s, y + math.sin(a) * s, a + bend
            pts.append((x, y))
        for by in (-w * K, 0, w * K):
            q = [(px + by, py) for px, py in pts]
            if max(p[0] for p in q) < 0 or min(p[0] for p in q) > w * K:
                continue
            wide = max(1, round(fat * K * r.uniform(.6, 1.2)))
            d.line(q, fill=tuple(int(max(0, min(255, v * 255))) for v in c), width=wide, joint="curve")
            e.line(q, fill=int(60 + 190 * f), width=wide, joint="curve")
    return arr(im.resize((w, h), Image.LANCZOS)), arr(high.resize((w, h), Image.LANCZOS))


def chinking():
    """What is stopped into the gaps. Moss and tow went in dry, and daub was smeared over them; it has shrunk since, and let go of the
    wood above and below, and some of it has come out."""
    W, H = 2048, 512
    B = [round(H * k / 6) for k in range(7)]
    MOSS, TOW, OLD = ("#6d6a35", "#8a8246", "#544f2a", "#9a8a52", "#6a5630"), ("#a88655", "#c6a470", "#8a6a40", "#b8945c"), ("#5b4a33", "#6f6340", "#7d6a48", "#4a3c2a")
    cs, hs = [], []
    for k in range(6):
        h = B[k + 1] - B[k]
        bed = {0: MOSS, 1: TOW, 2: OLD, 3: TOW, 4: MOSS, 5: OLD}[k]
        if bed is TOW:
            c, z = strands(W, h, 5200, (70, 170), TOW, 20 + k, lean=.16, fat=1.3, curl=.10)
            x, y = np.meshgrid(np.arange(W), np.arange(h))
            lay = .5 + .5 * np.sin(2 * math.pi * (x / 64 + y / h * 1.4))                      # it is twisted as it goes in
            c, z = c * (.62 + .46 * lay[..., None]), z * .5 + lay * .5
        else:
            c, z = strands(W, h, 9000, (10, 34), bed, 20 + k, lean=1.2, fat=1.5, curl=.45)
            clump = fog(W, h, (22, 12), 30 + k)
            c, z = c * (1 + .16 * clump)[..., None], z * .7 + .12 * clump
        c = c * .80
        if k in (0, 1, 2, 3):
            # Daub: clay, lime and a little chopped straw.
            y = (np.arange(h) + .5)[:, None] / h * 2 - 1
            edge = sum(ndimage.gaussian_filter1d(np.random.default_rng(70 + k + 9 * i).standard_normal(W), s, mode="wrap") * math.sqrt(s) * a for i, (s, a) in enumerate(((2, .05), (9, .055), (45, .10))))
            edge2 = np.roll(edge[::-1], 311)
            top, low = .64 + edge, .68 + edge2
            body = np.minimum(low[None, :] - y, y + top[None, :])                                   # how far in from either edge
            holes = fog(W, h, (46, 30), 90 + k) + .45 * fog(W, h, (9, 8), 95 + k)
            body = np.minimum(body, {0: 1.75, 1: 1.9, 2: .55, 3: .95}[k] - holes * .8)
            r = random.Random(100 + k)
            im = Image.new("L", (W * 2, h * 2), 0)
            d = ImageDraw.Draw(im)
            x = r.uniform(20, 90)
            while x < W - 16:                                        # it cracks across, and now and then along
                p, q = [(x * 2, -4)], x * 2
                for i in range(1, 9):
                    q += r.gauss(0, 7)
                    p.append((q, h * 2 * i / 8 + 2))
                d.line(p, fill=r.choice((150, 200, 255)), width=r.choice((2, 2, 3, 5)))
                if r.random() < .4:
                    i, s = r.randrange(2, 7), r.choice((-1, 1))
                    p2 = [p[i]]
                    for _ in range(7):
                        p2.append((p2[-1][0] + s * r.uniform(8, 26), p2[-1][1] + r.gauss(0, 7)))
                    d.line(p2, fill=230, width=2)
                x += r.choice((r.uniform(30, 90), r.uniform(150, 420), r.uniform(300, 700)))
            crack = arr(im.filter(ImageFilter.GaussianBlur(.8)).resize((W, h), Image.LANCZOS))
            lump, grit = fog(W, h, (40, 14), 110 + k), fog(W, h, (1.1, 1.1), 120 + k, 1)
            smear = fog(W, h, (120, 2.4), 130 + k, 2)
            clay = hexa(("#c3b291", "#b5a386", "#bfae90", "#ad9a7a")[k]) * (1 + .075 * lump + .045 * grit + .055 * smear)[..., None]
            straw, _ = strands(W, h, 170, (14, 40), ("#d8bf84", "#a98c56"), 140 + k, lean=.8, fat=1.0)
            clay = np.where((gray(straw) > .34)[..., None] & (grit > -1.2)[..., None], clay * .45 + straw * .60, clay)
            on = step(body, .0, .10)
            shade = 1 - .45 * step(body, .0, -.16) * step(body, -.34, -.16)
            clay = clay * (.80 + .20 * step(body, .02, .30))[..., None]
            clay = clay * (1 - .80 * crack)[..., None]
            c = c * shade[..., None] * (1 - on[..., None]) + clay * on[..., None]
            z = z * .35 * (1 - on) + on * (.95 + .10 * step(body, 0, .5) + .055 * lump + .012 * grit + .03 * smear - .45 * crack)
        cs.append(c)
        hs.append(z)
    n = [slopes(z * 5.5) for z in hs]
    save(picture(np.concatenate(cs[::-1])), "chink_big", 90)
    save(relief(np.concatenate([q[0] for q in n[::-1]]), np.concatenate([q[1] for q in n[::-1]])), "chink_big_n", 88)


def fleece():
    """A sheepskin: locks of wool, each a few strands with a wave in it, that lie the way the back of the sheep did. They are dark at the
    root, and the ones on top are lighter than the ones below."""
    S, K = 1024, 2
    r = random.Random(3)
    im, high = Image.new("RGB", (S * K, S * K), (132, 106, 76)), Image.new("L", (S * K, S * K), 0)
    d, e = ImageDraw.Draw(im), ImageDraw.Draw(high)
    way = fog(S, S, (110, 110), 5, 2)
    n = 9500
    for k in range(n):
        f = k / n
        x, y = r.uniform(0, S), r.uniform(0, S)
        a0 = 1.57 + .75 * way[int(y), int(x)] + r.gauss(0, .28)
        long, wave, turn = r.uniform(40, 84), r.uniform(.25, .70), r.uniform(0, 6.28)
        tint = hexa(r.choice(("#d3bd98", "#dcc9a6", "#cbb089", "#e0d0b2"))) * (.74 + .28 * f) * r.uniform(.90, 1.08)
        ox, oy = math.cos(a0 + 1.57), math.sin(a0 + 1.57)
        for s in range(6):
            side = (s - 2.5) * 2.3 * r.uniform(.8, 1.2)
            px, py, last = x + ox * side, y + oy * side, None
            tone = 1 - .13 * abs(s - 2.5) / 2.5 + r.uniform(-.09, .07)
            for i in range(9):
                g = i / 8
                a = a0 + wave * math.sin(g * 7.5 + turn)
                qx, qy = px + math.cos(a) * long / 8 - ox * side * .11, py + math.sin(a) * long / 8 - oy * side * .11
                c = tuple(int(max(0, min(255, v * 255 * tone * (.74 + .30 * min(1, g * 1.5))))) for v in tint)
                z = int(255 * min(1, (.20 + .55 * f + .25 * math.sin(math.pi * min(1, g + .15))) * (1 - .07 * abs(s - 2.5))))
                for bx in ((-S, 0, S) if min(px, qx) < 6 or max(px, qx) > S - 6 else (0,)):
                    for by in ((-S, 0, S) if min(py, qy) < 6 or max(py, qy) > S - 6 else (0,)):
                        q = [((px + bx) * K, (py + by) * K), ((qx + bx) * K, (qy + by) * K)]
                        d.line(q, fill=c, width=3)
                        e.line(q, fill=z, width=5)
                px, py = qx, qy
    c = arr(im.resize((S, S), Image.LANCZOS))
    z = ndimage.gaussian_filter(arr(high.resize((S, S), Image.LANCZOS)), .7, mode="wrap")
    c = c * (1 + .06 * fog(S, S, (90, 90), 8))[..., None]
    save(picture(c), "sheepskin_c", 88)
    save(relief(*slopes(z * 7)), "sheepskin_n", 88)


def crust():
    """Snow the morning after a wind: a skin on it, cut into low steps, grains, and here and there a grain that faces you."""
    S = 1024
    ax, ay = leaning(scan("Snow008A", "NormalGL").resize((S, S), Image.LANCZOS))
    bx, by = leaning(scan("Snow010A", "NormalGL").resize((S, S), Image.LANCZOS))
    m = step(fog(S, S, (120, 90), 3), -.5, .6)
    dx, dy = ax * m + bx * (1 - m) * 1.2, ay * m + by * (1 - m) * 1.2
    ripple = fog(S, S, (60, 7), 12, 2) * step(fog(S, S, (150, 110), 13), -.2, .9)               # and ripples, where it was loose
    rx, ry = slopes(ripple * 2.2)
    grain = fog(S, S, (1.0, 1.0), 14, 1)
    gx, gy = slopes(grain)
    lean = ndimage.gaussian_filter(ay + ry, 1.2, mode="wrap")
    lean = np.where(np.abs(ry) > .01, lean * .45, lean)
    v = np.clip(.84 + .055 * np.clip(lean * 1.6, -1, 1) + .014 * fog(S, S, (70, 60), 15) + .015 * grain + .006 * ripple, .6, .93)
    c = v[..., None] * (hexa("#e9f0fc") + (hexa("#ffffff") - hexa("#e2ecfd")) * (v[..., None] - .80) * 5)
    r = np.random.default_rng(16)
    for _ in range(1500):
        x, y, k = r.integers(0, S), r.integers(0, S), r.uniform(.5, 1)
        c[y, x] = c[y, x] * (1 - k) + k
        c[y, (x + 1) % S] = c[y, (x + 1) % S] * (1 - k * .5) + k * .5
    save(picture(c), "crust_c", 90)
    save(relief(dx * .9 + rx * .55 + gx * .10, dy * .9 + ry * .55 + gy * .10), "crust_n", 90)


def boughs():
    """Fir, photographed twig by twig, put together into boughs, and then snowed on."""
    path = CACHE / "fir/fir_sapling_medium_twigs_diff_2k.jpg"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{LIBRARY}/polyhaven/models/fir_sapling_medium/textures/{path.name}", path)
    a = arr(Image.open(path).convert("RGB"))
    a[:, :380] = 0
    a[1560:] = 0
    solid = ndimage.binary_opening(gray(a) > .055, iterations=1)
    label, n = ndimage.label(ndimage.binary_dilation(solid, iterations=9))
    size = ndimage.sum(solid, label, range(1, n + 1))
    twigs = []
    for i in np.argsort(-size)[:6]:
        box = ndimage.find_objects(label)[i]
        on = (label[box] == i + 1) & solid[box]
        near = ndimage.distance_transform_edt(~ndimage.binary_erosion(on), return_distances=False, return_indices=True)
        c = a[box][tuple(near)]
        twigs.append(Image.fromarray(np.dstack([(np.clip(c * 1.25, 0, 1) * 255).astype(np.uint8), (ndimage.gaussian_filter(on.astype(np.float32), .6) * 255).astype(np.uint8)]), "RGBA"))
    print("twigs", [q.size for q in twigs])
    S = 1024

    def put(sheet, im, root, ang, long, k=1.0):
        s = long / im.height
        im = im.resize((max(2, round(im.width * s)), max(2, round(im.height * s))), Image.LANCZOS)
        if k != 1:
            q = np.asarray(im).astype(np.float32)
            q[..., :3] = np.clip(q[..., :3] * k, 0, 255)
            im = Image.fromarray(q.astype(np.uint8), "RGBA")
        big = Image.new("RGBA", (im.height * 2 + 4,) * 2, (0, 0, 0, 0))
        big.paste(im, (big.width // 2 - im.width // 2, big.height // 2 - im.height))
        big = big.rotate(-ang, resample=Image.BICUBIC)
        layer = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
        layer.paste(big, (round(root[0] - big.width / 2), round(root[1] - big.height / 2)))
        sheet.alpha_composite(layer)

    def bough(seed, long=.90, wide=.46, pairs=7, spare=False):
        """A stem with side shoots in pairs that get shorter to the tip, each made of the twigs."""
        r = random.Random(seed)
        sheet = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(sheet)
        stem = [(S / 2 + 16 * math.sin(k * .7 + seed), S - 6 - S * long * k / 12) for k in range(13)]
        for p, q, w in zip(stem, stem[1:], range(13)):
            d.line([p, q], fill=(82, 64, 46, 255), width=max(3, 15 - w))
        order = []
        for k in range(pairs):
            f = (k + .4) / pairs
            for s in (-1, 1):
                q = stem[min(12, int(f * 12))]
                reach = S * wide * (1 - f) ** .72 * r.uniform(.86, 1.08) + 70
                order.append((q, s * r.uniform(48, 60) * (1 - .25 * f), reach, .62 + .4 * f))
        order.append((stem[8], 0, S * .30, 1.05))
        for q, ang, reach, k in order:
            # Along the shoot a twig at its end and two or three before that, so that it is full all along.
            for g in ((.0, .32, .60) if reach > 260 else (.0, .4)):
                at = (q[0] + math.sin(math.radians(ang)) * reach * g, q[1] - math.cos(math.radians(ang)) * reach * g)
                put(sheet, r.choice(twigs[:4]), at, ang + r.uniform(-9, 9), min(reach * (1 - g) * 1.02, 330) + 26, k * r.uniform(.80, 1.12) * (.8 + .3 * g))
        return sheet, stem, order

    def snowed(seed, much):
        sheet, stem, order = bough(seed)
        r = random.Random(seed + 50)
        im = Image.new("L", (S, S), 0)
        d = ImageDraw.Draw(im)

        def heap(p, q, w):
            for i in range(26):
                f = i / 25
                w2 = w * math.sin(math.pi * min(1, .12 + f * .86)) ** .6 * r.uniform(.7, 1.25)
                x, y = p[0] + (q[0] - p[0]) * f + r.uniform(-5, 5), p[1] + (q[1] - p[1]) * f + r.uniform(-5, 5)
                d.ellipse([x - w2, y - w2, x + w2, y + w2], fill=255)
        heap(stem[1], stem[11], 38 * much)
        for q, ang, reach, _ in order:
            if r.random() < .10:
                continue
            e = .84 * reach
            heap(q, (q[0] + math.sin(math.radians(ang)) * e, q[1] - math.cos(math.radians(ang)) * e), 33 * much * (.55 + .45 * reach / (S * .46)))
        z = ndimage.gaussian_filter(arr(im), 17) + .085 * fog(S, S, (9, 9), seed + 9) + .13 * fog(S, S, (34, 34), seed + 19)
        z = np.where(arr(sheet)[..., 3] + ndimage.gaussian_filter(arr(sheet)[..., 3], 14) > .25, z, 0)
        z = np.where(ndimage.binary_fill_holes(z > .46), np.maximum(z, .56 + .05 * fog(S, S, (20, 20), seed + 21)), z)
        on = step(z, .42, .50)
        deep = ndimage.gaussian_filter(arr(im), 24)
        hx, hy = slopes(ndimage.gaussian_filter(deep, 3) * 60)
        lit = np.clip(.95 + .10 * hy - .06 * hx - .30 * (1 - step(z, .42, .74)) + .05 * fog(S, S, (16, 16), seed + 13) + .025 * fog(S, S, (3, 3), seed + 10), .45, 1.05)
        snow = lit[..., None] * (hexa("#c3d3ec") + (hexa("#f4f8ff") - hexa("#c3d3ec")) * step(lit, .70, .98)[..., None])
        a = arr(sheet)
        # Needles near it are dusted.
        dust = np.clip(ndimage.gaussian_filter(on, 16) * .55 + .10 * fog(S, S, (5, 5), seed + 11), 0, .5)[..., None]
        rgb = a[..., :3] * (1 - dust) + hexa("#b9cadb") * dust
        rgb = rgb * (1 - on[..., None]) + snow * on[..., None]
        return np.dstack([rgb, np.maximum(a[..., 3], on)])

    def spray(seed):
        """The end of a bough, that hangs."""
        sheet, _, _ = bough(seed, .94, .36, 5)
        return sheet
    bare = arr(bough(4)[0])
    bare[..., :3] *= .72
    tip = arr(spray(9))
    # In twos: at the bottom, where v is 0, the bare one and the one under snow.
    sheet = np.concatenate([np.concatenate([snowed(21, 1.62), tip], 1), np.concatenate([bare, snowed(12, 1.28)], 1)])
    near = ndimage.distance_transform_edt(sheet[..., 3] < .6, return_distances=False, return_indices=True)
    sheet[..., :3] = sheet[..., :3][tuple(near)]
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype(np.uint8), "RGBA").resize((1024, 1024), Image.LANCZOS).save(OUT / "firs_cut.png", optimize=True)
    print("firs_cut", f"{(sheet[..., 3] > .5).mean():.2f} of it is fir")


STAR = ["....#...#....", "....##.##....", "..#.##.##.#..", "..##.#.#.##..", "####..#..####", ".####.#.####.", "...###.###...",
        "..###.#.###..",
        "...###.###...", ".####.#.####.", "####..#..####", "..##.#.#.##..", "..#.##.##.#..", "....##.##....", "....#...#...."]
FIRS = ["......#......", ".....###.....", "....#####....", "......#......", "....#####....", "...#######...", "......#......"]


def knitting():
    """A jersey's pattern, stitch by stitch: stars, firs, and the bands between. It goes on for ever both ways."""
    W, H, k = 26, 52, 20
    red, cream, green, dark = (158, 44, 46), (236, 226, 204), (52, 92, 74), (112, 28, 34)
    rows = [[red] * W for _ in range(H)]

    def motif(shape, top, colour, left=0):
        for j, line in enumerate(shape):
            for i in range(W):
                if line[(i + left) % 13] == "#":
                    rows[(top + j) % H][i] = colour
    for r in (0, 1, 22, 23, 26, 27, 38, 39):
        rows[r] = [cream if r % 2 else dark] * W
    for r in (24, 25):
        rows[r] = [green if (i // 2 + r) % 2 else cream for i in range(W)]
    for r in range(28, 38):
        rows[r] = [cream] * W
    motif(STAR, 4, cream)
    motif(FIRS, 30, green)
    for r in range(42, 50):
        rows[r] = [cream if (i + r) % 13 in (0, 6) and r % 3 == 0 else c for i, c in enumerate(rows[r])]
    im = Image.new("RGB", (W * k, H * k), dark)
    d = ImageDraw.Draw(im)
    for j in range(H + 1):
        for i in range(W):
            c = rows[j % H][i]
            x, y = i * k, j * k
            for s in (-1, 1):  # a stitch is a V: two fat strands
                m = x + k / 2 + s * k * .25
                lit = 1.05 if s < 0 else .93
                tone = tuple(int(min(255, v * lit * rng.uniform(.96, 1.03))) for v in c)
                d.polygon([(m - k * .20 + s * k * .10, y - k * .52), (m + k * .20 + s * k * .10, y - k * .52), (m + k * .20 - s * k * .10, y + k * .52), (m - k * .20 - s * k * .10, y + k * .52)], fill=tone)
    save(im.filter(ImageFilter.GaussianBlur(1.1)).resize((512, 1024), Image.LANCZOS), "nordic_c")


def frost():
    """Ferns of ice, that grow in from the edges of a pane and thickest in its corners. Alpha is how much."""
    n = 512
    im = Image.new("L", (n * 2, n * 2), 0)
    d = ImageDraw.Draw(im)

    def grow(x, y, a, long, w, deep):
        steps = 7
        for k in range(steps):
            x2, y2 = x + math.cos(a) * long / steps, y + math.sin(a) * long / steps
            d.line([x, y, x2, y2], fill=int(235 - 26 * deep), width=max(1, int(w * (1 - .7 * k / steps))))
            if deep < 3 and k:
                for s in (-1, 1):
                    grow(x2, y2, a + s * rng.uniform(.75, 1.05), long * .40 * (1 - .5 * k / steps), w * .55, deep + 1)
            a += rng.uniform(-.10, .10)
            x, y = x2, y2
    N = n * 2
    for cx, cy, a0 in ((0, 0, .785), (N, 0, 2.356), (N, N, 3.927), (0, N, 5.498)):
        for k in range(9):
            f = (k - 4) / 4
            grow(cx, cy, a0 + f * .72, N * rng.uniform(.16, .30) * (1.25 - .3 * abs(f)), 8, 0)
    for k in range(46):
        side, t = k % 4, rng.random() * N
        x, y, a = ((t, 0, 1.571), (N, t, 3.1416), (t, N, -1.571), (0, t, 0))[side]
        grow(x, y, a + rng.uniform(-.5, .5), N * rng.uniform(.04, .10), 5, 1)
    fern = np.asarray(im.resize((n, n), Image.LANCZOS), float) / 255
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    edge = np.maximum(np.abs(x), np.abs(y))
    corner = np.clip((np.abs(x) ** 3 + np.abs(y) ** 3) / 2, 0, 1)
    body = np.clip((edge - .90) / .10, 0, 1) ** 1.5 * .55 + corner ** 2 * .60
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(26)).resize((n, n)), float) / 255
    a = np.clip(fern * .62 + body + soft * .30, 0, .92)
    rgba = np.zeros((n, n, 4), "uint8")
    rgba[..., :3] = (232, 243, 252)
    rgba[..., 3] = (a * 255).astype("uint8")
    Image.fromarray(rgba).save(OUT / "frost_x.png")


def face(size, bold=True, figures=False):
    """figures: ones that all stand as tall as each other, which Georgia's do not."""
    for name in (("cambriab.ttf", "DejaVuSerif-Bold.ttf") if figures else ("georgiab.ttf", "DejaVuSerif-Bold.ttf") if bold else ("georgia.ttf", "DejaVuSerif.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise SystemExit("no serif to write with")


CREAM, DARK, RED = (244, 236, 216), (34, 40, 46), (168, 40, 38)


def written():
    """What is on the map: numbers for the doors, letters for the floors, a flag, and the board over it. Twice the size,
    then made small, so that the edges are soft."""
    K = 2
    im = Image.new("RGB", (1024 * K, 1024 * K), CREAM)
    d = ImageDraw.Draw(im)

    def middle(text, x, y, size, fill=DARK, bold=True, figures=False):
        d.text((x * K, y * K), text, font=face(int(size * K), bold, figures), fill=fill, anchor="mm")
    # Rows of eight, 128 to a side: 1 to 12, then G, L1 and L2.
    for i, text in enumerate([str(k) for k in range(1, 13)] + ["G", "L1", "L2"]):
        x, y = (i % 8) * 128 + 64, (i // 8) * 128 + 64
        if i > 11:
            d.rectangle([(x - 64) * K, (y - 64) * K, (x + 64) * K, (y + 64) * K], fill=(28, 58, 74))
        middle(text, x, y, (100 if len(text) == 1 else 88) if i < 12 else (96 if i == 12 else 76), DARK if i < 12 else CREAM, figures=True)
    # The flag over this room.
    d.rectangle([0, 256 * K, 512 * K, 384 * K], fill=RED)
    middle("you are here", 256, 316, 70, CREAM)
    # The board: 1024 by 288.
    y0 = 448
    d.rectangle([0, y0 * K, 1024 * K, 1024 * K], fill=(28, 58, 74))
    for inset, w in ((14, 5), (26, 2)):
        d.rectangle([inset * K, (y0 + inset) * K, (1024 - inset) * K, (y0 + 288 - inset) * K], outline=(205, 170, 104), width=w * K)
    middle("los petit usagi", 512, y0 + 104, 104, CREAM)
    middle("a light is on where somebody is", 512, y0 + 208, 50, (238, 202, 132), False)
    im.resize((1024, 1024), Image.LANCZOS).save(OUT / "map_words_x.png")


def plait():
    """Three strips of old shirt plaited flat, for the rug: four goes of it to the picture, pale, for a colour to be laid over."""
    W, H = 1024, 256
    x, y = np.meshgrid((np.arange(W) + .5) / W * 4, (np.arange(H) + .5) / H * 2 - 1)
    high, tone, run = np.full((H, W), -.30, np.float32), np.full((H, W), .25, np.float32), np.zeros((H, W), np.float32)
    crease = fog(W, H, (26, 10), 5)
    for k in range(3):
        for back in range(2):                                      # each strip goes over on its way across, and under on its way back
            t = (x + k / 3) % 1
            mine = (t < .5) if not back else (t >= .5)
            mid = -.52 * np.cos(2 * math.pi * t)
            tilt = .52 * 2 * math.pi * np.sin(2 * math.pi * t)
            off = (y - mid) / (.40 * np.sqrt(1 + (tilt * .30) ** 2))
            over = .5 + .5 * np.sin(2 * math.pi * (t * 2 if not back else t * 2 + .5) - .6)
            z = np.sqrt(np.clip(1 - off ** 2, 0, 1)) * .62 + .42 * over - .2
            z = np.where(mine & (np.abs(off) < 1), z, -9)
            top = z > high
            high = np.where(top, z, high)
            tone = np.where(top, (.98, .84, .91)[k] * (.46 + .54 * np.sqrt(np.clip(1 - off ** 2, 0, 1))) * (.78 + .22 * over), tone)
            run = np.where(top, off * 5 + k * 9, run)
    fold = np.sin(run * 2.6 + crease * 1.1)
    weave_ = np.sin(np.arange(W) * math.pi / 2)[None, :] * np.sin(np.arange(H) * math.pi / 2)[:, None]
    tone = tone * (1 + .07 * fold + .035 * crease + .04 * weave_)
    save(picture(tone[..., None] * np.array([1, .985, .955], np.float32)), "plait_c", 90)
    save(relief(*slopes(ndimage.gaussian_filter(high, 1.6, mode="wrap") * 26 + fold * .9)), "plait_n", 90)


def wicker():
    """Peeled willow, over one stake and under the next: ten stakes and twenty-six rods to the picture."""
    S, M, N = 1024, 10, 26
    x, y = np.meshgrid((np.arange(S) + .5) / S * M, (np.arange(S) + .5) / S * N)
    y = y + .16 * fog(S, S, (150, 60), 31, 2)                            # hand-laid
    j = np.floor(y).astype(int) % N
    t = (y - np.floor(y)) * 2 - 1
    r = np.random.default_rng(8)
    thick = (.86 + .12 * r.random(N))[j]
    in_out = np.cos(math.pi * (x + j))                                   # in front of a stake where this is 1, and behind where it is -1
    rod = np.where(np.abs(t) < thick, .52 * in_out + .55 * np.sqrt(np.clip(1 - (t / thick) ** 2, 0, 1)), -9)
    off = (x - np.round(x)) / .20
    stake = np.where(np.abs(off) < 1, -.05 + .42 * np.sqrt(np.clip(1 - off ** 2, 0, 1)), -9)
    mine = rod >= stake
    high = np.maximum(np.maximum(rod, stake), -.62)
    grain = fog(S, S, (70, 2.2), 32, 2)                                  # along the rods, and up the stakes
    up = fog(S, S, (2.2, 70), 33, 2)
    long = fog(S, S, (260, 14), 34, 2)
    tone = np.where(mine, (.90 + .13 * r.standard_normal(N))[j] + .05 * grain + .07 * long, .80 + .06 * up)
    lit = .30 + .70 * step(high, -.62, .62)
    lit = lit * (.80 + .20 * np.where(mine, np.sqrt(np.clip(1 - t ** 2, 0, 1)), 1))
    warm = np.clip(tone * lit, 0, 1.2)[..., None]
    c = warm * hexa("#e0b57c") + (1 - np.clip(warm, 0, 1)) * hexa("#3a2412") * .35
    save(picture(c).resize((512, 512), Image.LANCZOS), "wicker_c", 90)
    save(relief(*slopes(ndimage.gaussian_filter(high, 2.2, mode="wrap") * 15 + np.where(mine, grain, up) * .35)).resize((512, 512), Image.LANCZOS), "wicker_n", 90)


def far():
    """What picture_firs.py saw: under what is cut away goes the colour of the nearest bough, or the edges would go dark."""
    a = np.asarray(Image.open(CACHE / "far_firs.png").convert("RGBA"), np.float32) / 255
    near = ndimage.distance_transform_edt(a[..., 3] < .7, return_distances=False, return_indices=True)
    a[..., :3] = a[..., :3][tuple(near)]
    # Night air lies between: the darks are a cold blue-green, and the snow is a dim blue. Nothing lights these where they stand.
    light = np.where(a[..., :3] < .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
    light = light * np.array([.37, .42, .47], np.float32) + np.array([.0029, .0072, .0118], np.float32)
    a[..., :3] = np.where(light < .0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - .055)
    # The lowest boughs hang to different heights, or every tree would stand on a ruled line.
    h, w = a.shape[0] // 2, a.shape[1] // 4
    x = np.arange(w) / w - .5
    for k in range(8):
        r = np.random.default_rng(40 + k)
        lobes = sum(np.abs(np.sin(x * f + r.uniform(0, 6))) * s for f, s in ((9, .032), (17, .018), (41, .009)))
        cut = (.004 + lobes + r.random(w) * .010) * h * np.clip((np.abs(x) - .015) * 14, 0, 1)
        rows = slice(h * (k // 4), h * (k // 4 + 1))
        a[rows, w * (k % 4):w * (k % 4 + 1), 3] *= (h - 1 - np.arange(h)[:, None]) > cut[None, :]      # up from the foot of its cell
    Image.fromarray((a * 255 + .5).astype(np.uint8), "RGBA").save(OUT / "far_firs_cut.png", optimize=True)
    print("far_firs_cut", f"{(a[..., 3] > .5).mean():.2f} of it is fir")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    every = (borrowed, gingham, tartan, pine, ends, logs, chinking, fleece, crust, boughs, knitting, frost, written, plait, wicker) + ((far,) if (CACHE / "far_firs.png").exists() else ())
    for make in every:
        if len(sys.argv) < 2 or make.__name__ in sys.argv[1:]:
            make()
