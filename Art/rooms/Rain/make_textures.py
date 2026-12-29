"""What the wood beyond the porch wears: run with
    uv run --no-project --with pillow --with numpy --with scipy python Art/rooms/Rain/make_textures.py [boughs] [duff] [bark] [pads] [rock] [rope] [logend] [hearth] [knit] [coir]
and after it make_firs.py, which needs Blender.

boughs_cut.png   boughs from above, the trunk's end at the bottom, three by two: fir | fir | an old thin one / cedar | cedar | a dead limb
duff_big.jpg     three metres of the floor of a wet wood: needles, moss, twigs, and what the maples have let go of. duff_big_n.jpg is its relief
firbark_c.jpg    the bark of a fir, a metre and a half of it, and firbark_n.jpg
pads_cut.png     what floats: a lily pad, an old one / two leaves of the big maple, stalk down
wetrock_c.jpg    a boulder with moss on it, a metre of it, and wetrock_n.jpg
rope_c.jpg       one turn of a rope of three strands, and rope_n.jpg
logend_c.jpg     the sawn end of a fir, 26 cm of it, and logend_n.jpg
hearth_x.jpg     the fire in the stove, behind its mica
knit_c.jpg       wool, knitted, ten stitches across and fourteen rows up, and knit_n.jpg
coir_c.jpg       a doormat from above, 24 cm of it, and coir_n.jpg
"""
import math
import os
import pathlib
import random
import sys
import urllib.request

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT, CACHE = REPO / "Assets/Udurgh/Rooms/Rain/Textures", REPO / "Art/.cache/rain"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")
CACHE.mkdir(parents=True, exist_ok=True)
wanted = lambda name: len(sys.argv) < 2 or name in sys.argv[1:]


def get(name, kind, model=""):
    """A 2k map: Poly Haven's kinds are diff and nor_gl, ambientCG's are Color, NormalGL and Opacity. model: whose texture it is."""
    file = f"{name}_{kind}_2k.jpg" if kind[0].islower() else f"{name}_2K-JPG_{kind}.jpg"
    at = CACHE / file
    if not at.exists():
        where = f"polyhaven/models/{model}/textures" if model else f"polyhaven/textures/{name}/textures" if kind[0].islower() else f"packs/ambientcg-materials/{name}"
        urllib.request.urlretrieve(f"{LIBRARY}/{where}/{file}", at)
    return Image.open(at)


arr = lambda im: np.asarray(im.convert("RGB"), dtype=np.float32) / 255
rgb = lambda *v: np.array(v, np.float32)
gray = lambda a: a @ rgb(.3, .59, .11)
step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def save(a, name, **k):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, **({"quality": 90} | k))
    print(name, a.shape, "mean", [round(float(v), 2) for v in a.reshape(-1, a.shape[-1])[:, :3].mean(0)])


def bumps(n, name):
    n = n * 2 - 1
    save(n / np.linalg.norm(n, axis=2, keepdims=True) / 2 + .5, name, quality=88)


def fog(w, h, size, seed, octaves=3):
    """Noise that joins up at all four edges, from 0 to 1. size: how large its lumps are, in pixels, across and up."""
    r, out = np.random.default_rng(seed), 0
    for o in range(octaves):
        sx, sy = size[0] / 2 ** o, size[1] / 2 ** o
        out = out + ndimage.gaussian_filter(r.standard_normal((h, w)).astype(np.float32), (sy, sx), mode="wrap") * math.sqrt(sx * sy) * .6 ** o
    out = (out - out.mean()) / out.std()
    return 1 / (1 + np.exp(-1.7 * out))


# -- boughs ----------------------------------------------------------------------------------------------------

def pieces(colour, mask, least, turn=0, deep=3):
    """What a scan has on it, each by itself, the largest first, turned so that its stalk is down."""
    label, n = ndimage.label(ndimage.binary_dilation(mask, iterations=2))
    size, boxes = ndimage.sum(mask, label, range(1, n + 1)), ndimage.find_objects(label)
    out = []
    for i in np.argsort(-size):
        if size[i] < least:
            break
        a, c = (label[boxes[i]] == i + 1) & mask[boxes[i]], colour[boxes[i]]
        inner = ndimage.binary_erosion(a, iterations=deep) if deep else a  # what was behind it shows round its edge, so take the colour from further in
        near = ndimage.distance_transform_edt(~(inner if inner.any() else a), return_distances=False, return_indices=True)
        soft = np.clip(ndimage.gaussian_filter(a.astype(np.float32), .7) * 255, 0, 255).astype(np.uint8)
        out.append(Image.fromarray(np.dstack([c[tuple(near)], soft]), "RGBA").rotate(turn, expand=True, resample=Image.BICUBIC))
    return out


def tone(im, k, tint=(1, 1, 1)):
    a = np.asarray(im).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * k * np.array(tint), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def put(sheet, im, root, ang, long, wide=1.0):
    """Lays a piece with its stalk at root, pointing ang degrees from up, clockwise."""
    k = long / im.height
    im = im.resize((max(2, round(im.width * k * wide)), max(2, round(im.height * k))), Image.LANCZOS)
    big = Image.new("RGBA", (im.height * 2 + im.width,) * 2, (0, 0, 0, 0))
    big.paste(im, (big.width // 2 - im.width // 2, big.height // 2 - im.height))
    big = big.rotate(-ang, resample=Image.BICUBIC)
    layer = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
    layer.paste(big, (round(root[0] - big.width / 2), round(root[1] - big.height / 2)))
    sheet.alpha_composite(layer)


CW, CH, SS = 341, 512, 3


def limb(seed, lean=1.0, wide=11, bend=5, colour=(74, 60, 48, 255)):
    """The wood of it, and where along it things grow."""
    r, w, h = random.Random(seed), CW * SS, CH * SS
    sheet = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pts, a = [(w / 2, h + 6)], r.uniform(-3, 3)
    for i in range(24):
        a += r.uniform(-bend, bend) - .25 * a
        pts.append((pts[-1][0] + math.sin(math.radians(a)) * h * .90 / 24, pts[-1][1] - math.cos(math.radians(a)) * h * .90 / 24))
    d = ImageDraw.Draw(sheet)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        d.line([p, q], fill=colour, width=max(4, round(wide * SS * (1 - i / 30))))
    return r, sheet, d, lambda f: (lambda x, i: tuple(u + (v - u) * (x - i) for u, v in zip(pts[i], pts[min(i + 1, 24)])))(f * 24, min(23, int(f * 24)))


def fir(twigs, seed, full=1.0):
    """Side shoots in one plane, longest a third of the way out, each a spray of shoots of its own; last year's in the shade below them."""
    r, sheet, d, at = limb(seed)
    half = CW * SS / 2
    big, small = twigs[:3], twigs[3:]
    reach = lambda f: half * .98 * min(1, .50 + 1.5 * f) * (1 - f ** 2.4) ** .8 + .07 * half
    todo = []
    for layer, many in ((0, 15), (1, 17), (2, 12)):
        for i in range(many):
            f = .05 + .93 * (i + r.uniform(-.3, .3)) / many
            for s in (-1, 1):
                if r.random() > full * (1 if f > .25 else .75):
                    continue
                long, ang = reach(max(0, f)) * r.uniform(.72, 1.0) * (1, .92, .55)[layer], r.uniform(48, 66) - 22 * f
                todo.append((layer, max(.01, f), s * ang, long / max(.35, math.sin(math.radians(ang)))))
    for layer in range(3):
        for _, f, ang, long in sorted((t for t in todo if t[0] == layer), key=lambda t: t[1]):
            x, y = at(min(.97, f))
            k = (.36, .70, 1.05)[layer] * r.uniform(.84, 1.14)
            tint = (r.uniform(.90, 1.08), 1, r.uniform(.86, 1.05))
            a = math.radians(ang)
            long = min(long, max(40, (y - 8) / max(.2, math.cos(a) + .25)))
            d_ = ImageDraw.Draw(sheet)
            d_.line([(x, y), (x + math.sin(a) * long * .8, y - math.cos(a) * long * .8)], fill=(66, 54, 42, 255), width=2 * SS)
            put(sheet, tone(r.choice(big), k, tint), (x, y), ang, long * .74, .92)
            put(sheet, tone(r.choice(big), k * 1.04, tint), (x + math.sin(a) * long * .42, y - math.cos(a) * long * .42), ang + r.uniform(-9, 9), long * .60, .95)
    for f in (.12, .30, .47, .63, .78):
        put(sheet, tone(r.choice(big), .95 * r.uniform(.9, 1.1)), at(f), r.uniform(-12, 12), CH * SS * .25, .8)
    put(sheet, tone(big[0], 1.06), at(.80), r.uniform(-5, 5), CH * SS * .185, .95)
    return sheet


def cedar(sprays, seed):
    """Flat sprays like the fronds of a fern, one over the next like tiles."""
    r, sheet, d, at = limb(seed, wide=9, colour=(92, 66, 48, 255))
    half = CW * SS / 2
    for layer, k in ((0, .34), (1, .62), (2, .90)):
        n = (13, 12, 9)[layer]
        for i in range(n):
            f = .04 + .84 * (i + r.uniform(-.3, .3)) / n
            for s in (-1, 1):
                ang = s * (r.uniform(36, 62) - 18 * f)
                long = half * (1.18 - .10 * layer) * min(1, .62 + f) * (1 - f ** 3 * .45) * r.uniform(.78, 1.05)
                x, y = at(max(.01, f))
                long = min(long, max(60, (y - 8) / max(.2, math.cos(math.radians(ang)))))
                put(sheet, tone(r.choice(sprays), k * r.uniform(.86, 1.1), (r.uniform(1.0, 1.2), .86, r.uniform(.72, .9))), (x, y), ang, long, .92)
    put(sheet, tone(sprays[0], 1.0, (1.1, .86, .8)), at(.72), 3, CH * SS * .25, .95)
    return sheet


def dead(seed):
    """One that the shade has killed: grey, forked, and hung with lichen. It is seen from the side, and down is to the right."""
    r, sheet, d, at = limb(seed, wide=9, bend=9, colour=(92, 84, 74, 255))

    def fork(p, ang, long, wide, depth):
        x, y = p
        for i in range(8):
            a = math.radians(ang)
            q = (x + math.sin(a) * long / 8, y - math.cos(a) * long / 8)
            d.line([(x, y), q], fill=tuple(int(v * r.uniform(.85, 1.1)) for v in (98, 90, 80)) + (255,), width=max(2 * SS, round(wide * (1 - i / 12))))
            if depth and i in (2, 4, 6):
                fork(q, ang + r.choice((-1, 1)) * r.uniform(28, 58), long * r.uniform(.30, .5), wide * .7, depth - 1)
            if r.random() < (.5 if depth else .3):
                beard(q, r.uniform(40, 120))
            x, y = q
            ang += r.uniform(-9, 9)

    def beard(p, long):
        k = r.uniform(.7, 1.05)
        c = tuple(int(v * k) for v in (112, 124, 92)) + (255,)
        for _ in range(7):
            x, y = p[0] + r.uniform(-6, 6), p[1] + r.uniform(-14, 14)
            n = r.randint(4, 8)
            for i in range(n):
                q = (x + long / 7, y + r.uniform(-4, 4) + (p[1] - y) * .10)
                d.line([(x, y), q], fill=c, width=round(SS * (2.6 - 1.2 * i / n)))
                x, y = q
    for i in range(11):
        f = .12 + .8 * i / 11
        fork(at(f), (-1) ** i * r.uniform(38, 68), CW * SS * .46 * (1.05 - .6 * f) * r.uniform(.6, 1), 4 * SS, 1)
    return sheet


def keep(im, name):
    """Under what is cut away, the colour of the nearest leaf, or the edges go dark."""
    a = np.asarray(im).copy()
    near = ndimage.distance_transform_edt(a[..., 3] < 160, return_distances=False, return_indices=True)
    a[..., :3] = a[..., :3][tuple(near)]
    Image.fromarray(a, "RGBA").save(OUT / name, optimize=True)
    print(name, a.shape, f"{(a[..., 3] > 128).mean():.2f} of it is leaf, mean", a[..., :3][a[..., 3] > 128].mean(0).round())


def boughs():
    im = get("fir_sapling_medium_twigs", "diff", "fir_sapling_medium")
    a = np.asarray(im.convert("RGB"))
    mask = (a.max(2) > 34) & (np.indices(a.shape[:2])[1] > 330) & (np.indices(a.shape[:2])[0] < 1690)  # it lies on black, among bark and single needles
    twigs = pieces(a, mask, 9000, deep=0)
    print("twigs", [t.size for t in twigs])
    twigs = [twigs[i] for i in range(min(5, len(twigs)))]
    im, cut = get("LeafSet019", "Color"), np.asarray(get("LeafSet019", "Opacity").convert("L")) > 120
    sprays = pieces(np.asarray(im.convert("RGB")), cut, 20000, -90)
    print("sprays", [t.size for t in sprays])
    out = Image.new("RGBA", (1024, 1024))
    for i, c in enumerate((fir(twigs, 3), fir(twigs, 11), fir(twigs, 23, .62), cedar(sprays, 5), cedar(sprays, 14), dead(8))):
        c = np.asarray(c).astype(np.float32)
        c = c.reshape(CH, SS, CW, SS, 4)
        w = c[..., 3:]
        c = np.concatenate([(c[..., :3] * w).sum((1, 3)) / np.maximum(w.sum((1, 3)), 1), w.mean((1, 3))], 2)
        c[:, [0, 1, -1, -2], 3] = 0
        c[:2, :, 3] = 0
        out.paste(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), "RGBA"), (CW * (i % 3), CH * (i // 3)))
    keep(out, "boughs_cut.png")


# -- the ground ------------------------------------------------------------------------------------------------

def duff():
    S = 2048
    lay = lambda name, kind, times, shift=(0, 0): np.roll(np.tile(arr(get(name, kind).resize((S // times, S // times), Image.LANCZOS)), (times, times, 1)), shift, (0, 1))
    pair = lambda a, times, shift, kinds=("diff", "nor_gl"): (lay(a, kinds[0], times, shift), lay(a, kinds[1], times, shift))
    c, n = pair("forrest_ground_03", 2, (0, 0))          # needles
    c2, n2 = pair("forrest_ground_01", 1, (300, 900))    # moss with twigs in it
    c3, n3 = pair("Moss002", 4, (0, 0), ("Color", "NormalGL"))
    c = c * rgb(.50, .46, .42)
    c2 = c2 * rgb(.56, .60, .52)
    g = gray(c3)[..., None]
    c3 = (g + (c3 - g) * .72) * rgb(.86, .84, .74)
    m = step(fog(S, S, (150, 150), 4, 5) + .9 * (gray(c2) - gray(c2).mean()), .36, .66)[..., None]
    c, n = c + (c2 - c) * m, n + (n2 - n) * m
    m = step(fog(S, S, (95, 95), 7, 5) + .9 * (gray(c3) - gray(c3).mean()), .60, .86)[..., None]
    c, n = c + (c3 - c) * m, n + (n3 - n) * m
    # Leaves of the big maples, a hand across and more, weeks old: brown, some still yellow, and sunk into the rest.
    r = random.Random(4)
    leaves = maples()
    print("leaves", len(leaves))
    P = 220
    sheet = Image.new("RGBA", (S + 2 * P,) * 2, (0, 0, 0, 0))
    where = [(r.uniform(0, S), r.uniform(0, S)) for _ in range(26)]
    for k in range(120):
        a = r.choice(where)
        x, y = (a[0] + r.gauss(0, 130)) % S, (a[1] + r.gauss(0, 130)) % S
        q = r.choice(leaves)
        grey = r.random()
        q = tone(q, r.uniform(.34, .62), (.92 - .20 * grey, .92, .95 + .5 * grey))
        size, turn = r.uniform(62, 120), r.uniform(0, 360)
        q = q.resize((round(size * q.width / q.height), round(size)), Image.LANCZOS).rotate(turn, expand=True, resample=Image.BICUBIC)
        for dx in (-S, 0, S):
            for dy in (-S, 0, S):
                px, py = round(x + dx + P - q.width / 2), round(y + dy + P - q.height / 2)
                if -q.width < px < S + 2 * P and -q.height < py < S + 2 * P and px >= 0 and py >= 0:
                    sheet.alpha_composite(q, (px, py)) if px + q.width <= S + 2 * P and py + q.height <= S + 2 * P else None
    q = np.asarray(sheet.crop((P, P, S + P, S + P))).astype(np.float32) / 255
    crumbs = fog(S, S, (9, 9), 12, 3)
    a = q[..., 3] * step(crumbs, .10, .28)
    shade = np.clip(ndimage.gaussian_filter(q[..., 3], 5, mode="wrap") - q[..., 3], 0, 1)[..., None]
    c = c * (1 - .55 * shade)
    c = c + (q[..., :3] - c) * a[..., None]
    high = ndimage.gaussian_filter(a, 1.6, mode="wrap") * 2.2 + .5 * gray(q[..., :3]) * a
    dx, dy = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) * .5, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) * .5
    n = n * 2 - 1
    n[..., 0] = n[..., 0] * (1 - .6 * a) - dx * 1.2
    n[..., 1] = n[..., 1] * (1 - .6 * a) - dy * 1.2
    # Darker where the water stands in it.
    wet = fog(S, S, (210, 210), 31, 4)
    c = c * (.74 + .42 * wet)[..., None]
    save(c * 1.12, "duff_big.jpg", quality=88)
    bumps(n / 2 + .5, "duff_big_n.jpg")


def bark():
    S = 1024
    c, n = (arr(get("fir_tree_01_bark", k, "fir_tree_01").resize((S, S), Image.LANCZOS)) for k in ("diff", "nor_gl"))
    g = gray(c)[..., None]
    c = g + (c - g) * 1.25
    c = np.clip((c - .5 * c.mean((0, 1))) * 1.75, 0, 1) * rgb(1.04, .98, .90)
    save(c, "firbark_c.jpg")
    bumps(n, "firbark_n.jpg")


def maples():
    im, cut = get("LeafSet028", "Color"), np.asarray(get("LeafSet028", "Opacity").convert("L")) > 120
    found = [m for m in pieces(np.asarray(im.convert("RGB")), cut, 2500, 90) if .55 < m.width / m.height < 1.8]
    return found + [m.transpose(Image.FLIP_LEFT_RIGHT) for m in found]


def pads():
    S, r = 1024, np.random.default_rng(5)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S * 2 - 1
    q, a = np.hypot(x, y), np.arctan2(y, x)
    out = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    for k, (young, rim, old) in enumerate((((.20, .33, .12), (.33, .36, .13), .55), ((.25, .30, .10), (.42, .22, .12), .95))):
        n = 15 + 2 * k
        # The ribs leave the middle straight and fork on the way out.
        def rib(count, wide, start, shift):
            t = np.abs(((a / math.tau * count + shift + .10 * np.sin(q * 5 + a * 3)) % 1) - .5) / count * math.tau * q
            return np.exp(-(t / wide) ** 2) * step(q, start, start + .12)
        ribs = np.maximum(rib(n, .012, .0, .5), .75 * rib(n * 2, .008, .42, 0))
        blot, fine = fog(S, S, (70, 70), 40 + k, 4), fog(S, S, (7, 7), 50 + k, 3)
        c = rgb(*young) * (.78 + .34 * blot + .16 * fine)[..., None]
        c = c + (rgb(*rim) - c) * (step(q + .16 * (blot - .5), .70, .98) * .75)[..., None]
        brown = step(blot * .7 + fine * .4 + .35 * step(q, .5, 1) , 1.18 - .22 * old, 1.36 - .22 * old)[..., None]
        c = c + (rgb(.22, .14, .07) - c) * brown * .85
        c = c * (1 - .16 * step(np.abs(np.sin(a * n / 2 + 1.57)), .3, 1) * step(q, .1, .5))[..., None]
        c = c + (rgb(.40, .47, .22) - c) * (ribs * .55)[..., None]
        for _ in range(120):  # rain standing on it
            cx, cy, rad = r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(.006, .020)
            d = np.hypot(x - cx, y - cy) / rad
            m = step(d, 1.25, .8)[..., None]
            c = c * (1 - .35 * m) + m * (step(np.hypot(x - cx + rad * .3, y - cy + rad * .35) / rad, .42, .12) * .75)[..., None]
        c = np.dstack([c, np.ones((S, S))])
        out.paste(Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8), "RGBA").resize((512, 512), Image.LANCZOS), (512 * k, 0))
    leaves = maples()
    print("maples", [m.size for m in leaves])
    for k, m in enumerate(leaves[:2]):
        m = tone(m, 1, ((.74, .72, .8), (.52, .50, .75))[k])
        s = 492 / max(m.size)
        m = m.resize((round(m.width * s), round(m.height * s)), Image.LANCZOS)
        out.paste(m, (512 * k + 256 - m.width // 2, 1024 - 6 - m.height))
    keep(out, "pads_cut.png")


def rock():
    S = 1024
    c, n = (arr(get("Rock046S", k).resize((S, S), Image.LANCZOS)) for k in ("Color", "NormalGL"))
    g = gray(c)[..., None]
    c = np.clip((g + (c - g) * .85) * rgb(.62, .66, .66) - .06, 0, 1)
    save(c, "wetrock_c.jpg")
    bumps(n, "wetrock_n.jpg")


# -- drawn here from nothing ---------------------------------------------------------------------------------------

def relief(high, strong):
    """The bumps of a height that joins up at its edges."""
    dx, dy = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) * strong, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) * strong
    return np.dstack([-dx, -dy, np.ones_like(high)]) / 2 + .5


def rope():
    """Once round a rope of three strands, and as far along it as a strand takes to come round."""
    S = 512
    v, u = np.mgrid[0:S, 0:S].astype(np.float32) / S
    t = (u * 3 + v * 3) % 1 - .5
    k = np.floor(u * 3 + v * 3)
    round_ = np.sqrt(np.clip(1 - (2 * t) ** 2, 0, 1))
    yarn = .5 + .5 * np.sin(math.tau * (u * 24 - v * 6))
    hair = fog(S, S, (3, 26), 2, 2)
    high = round_ * 26 + yarn * round_ * 5 + hair * 3
    c = (.24 + .76 * round_ ** .8) * (.80 + .20 * yarn) * (.84 + .32 * hair) * (.95 + .05 * np.sin(k * 2.1))
    save(np.clip(c, 0, 1)[..., None] * rgb(.72, .69, .63), "rope_c.jpg")
    bumps(relief(high, .16), "rope_n.jpg")


def logend():
    """The sawn end of a fir, 26 cm of it: rings, wider where it was young, the marks of the saw, and cracks from drying."""
    S, r = 1024, np.random.default_rng(6)
    y, x = (np.mgrid[0:S, 0:S].astype(np.float32) / S - .5) * 26
    a = np.arctan2(y, x)
    q = np.hypot(x, y) * (1 + .035 * np.sin(a * 2 + .7) + .02 * np.sin(a * 5 + 2)) + .22 * (fog(S, S, (120, 120), 3, 3) - .5)
    ring = (q / .27) ** .95 + .5 * np.sin(q * 1.3)
    f = ring % 1
    late = step(f, .45, .92) * (1 - step(f, .95, 1.0))      # pale in spring, dark by autumn, and then it stops
    year = np.random.default_rng(8).uniform(.65, 1.1, 64)[np.clip(ring, 0, 63).astype(int)]
    heart = 1 - step(q + 1.6 * (fog(S, S, (90, 90), 33, 2) - .5), 4.0, 6.4)
    c = rgb(.80, .62, .41) * (1 - .10 * heart)[..., None] - rgb(.02, .07, .09) * heart[..., None]
    c = c * (1 - .27 * late * year)[..., None]
    saw = .5 + .5 * np.sin((x * .94 + y * .34 + .5 * np.sin(y * .4)) * 9 + 3 * fog(S, S, (300, 40), 14, 2))
    grain = fog(S, S, (5, 5), 21, 3)
    c = c * (.90 + .07 * saw + .12 * grain)[..., None]
    high = -late * .8 + saw * .5 + grain * .9
    for i in range(11):
        b, long, wide = r.uniform(0, math.tau), r.uniform(2.5, 9), r.uniform(.03, .11)
        start = r.uniform(0, 3.2) if i > 2 else 0
        off = np.abs(((a - b + .05 * np.sin(q * .9 + i) + .012 * np.sin(q * 5 + i * 2) + math.pi) % math.tau) - math.pi) * q
        w = wide * step(q, start, start + .6) * (1 - step(q, start + long * .4, start + long))
        crack = np.clip(1.4 - off / np.maximum(w, 1e-3), 0, 1) * (w > .01)
        c = c * (1 - .80 * crack)[..., None]
        high = high - crack * 5
    pith = np.exp(-(q / .16) ** 2)[..., None]
    c = c * (1 - .6 * pith)
    c = c * (.80 + .36 * fog(S, S, (170, 170), 30, 3))[..., None]
    save(c, "logend_c.jpg")
    bumps(relief(high, .22), "logend_n.jpg")


def hearth():
    """A fire that has burnt low, seen through mica: two logs on a bed of embers, and what flames are left. Its left edge, a
    finger wide, is plain orange, for the end of a poker."""
    W, H, r = 1024, 720, np.random.default_rng(3)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    up = (H - y) / H
    hot = np.zeros((H, W), np.float32)
    # Flames: tongues that lean on each other, hollow at the foot, thin at the tip.
    n1, n2 = fog(W, H, (60, 130), 5, 3), fog(W, H, (22, 60), 9, 3)
    for cx, wide, tall in ((230, 95, .52), (345, 80, .74), (455, 105, .60), (560, 85, .88), (668, 110, .66), (790, 90, .50), (880, 60, .36)):
        t = np.clip((up - .16) / tall, 0, 1)
        bend = (n1 - .5) * 130 * t + 26 * np.sin(up * 11 + cx)
        half = wide * (1 - t) ** .72 * (.55 + 1.1 * t * (1 - t) * 2 + .25)
        body = np.clip(1 - np.abs(x - cx - bend) / np.maximum(half, 1), 0, 1) * (up > .16 - .1) * (up < .16 + tall)
        hot = np.maximum(hot, body ** .75 * (1 - .55 * t) * (.70 + .5 * n2))
    hot = ndimage.gaussian_filter(hot, 5) * (.72 + .42 * n2)
    ramp = lambda h: np.dstack([np.interp(h, *zip((0, .010), (.12, .10), (.30, .62), (.55, .95), (1, 1.0))), np.interp(h, *zip((0, .004), (.12, .012), (.30, .13), (.55, .42), (.8, .70), (1, .84))), np.interp(h, *zip((0, .003), (.30, .012), (.55, .06), (.8, .22), (1, .44)))])
    c = ramp(hot * .92) + rgb(.10, .022, .006) * np.exp(-((up - .30) / .32) ** 2)[..., None]

    def lumps(p, q, size, seed):
        """How far into a gap between lumps each place is, 0 to 1, and a number for each lump. p and q: where it is, in pixels."""
        from scipy.spatial import cKDTree
        g = np.random.default_rng(seed)
        nx, ny = int((p.max() - p.min()) / size) + 3, int((q.max() - q.min()) / size) + 3
        i, j = np.meshgrid(np.arange(nx), np.arange(ny))
        pts = np.dstack([i + g.uniform(-.38, .38, i.shape) + .5 * (j % 2), j + g.uniform(-.38, .38, i.shape)]).reshape(-1, 2) * size + (p.min() - size, q.min() - size)
        d, k = cKDTree(pts).query(np.dstack([p, q]).reshape(-1, 2), 2)
        return (d[:, 1] - d[:, 0]).reshape(H, W) / size, g.uniform(0, 1, len(pts))[k[:, 0]].reshape(H, W)
    wob, wob2 = (fog(W, H, (26, 26), s, 3) - .5 for s in (41, 42))
    ash = fog(W, H, (9, 9), 43, 3)
    # The bed: embers no bigger than a walnut, most of them alight, grey where they are not.
    bed = up < .17 + .035 * np.sin(x / 80 + 1) + .07 * (fog(W, H, (60, 40), 17, 2) - .5)
    apart, own = lumps(x + wob * 30, (y + wob2 * 24) * 1.25, 30, 4)
    alive = np.clip(own * 1.15 - .18, 0, 1) * (.55 + .7 * fog(W, H, (90, 50), 18, 2))
    k = ramp(np.clip(alive * (.42 + .55 * ash) * (.55 + .8 * np.clip(apart, 0, .6)), 0, .82)) + (.045 * ash * (1 - alive))[..., None] * rgb(1, .82, .70)
    c = np.where(bed[..., None], k * (.35 + .65 * step(apart, .0, .16))[..., None], c)
    for x0, y0, x1, y1, rad in ((110, .185, 800, .30, 60), (935, .175, 360, .385, 52)):
        a, b = np.array([x0, H * (1 - y0)]), np.array([x1, H * (1 - y1)])
        long = np.linalg.norm(b - a)
        way = (b - a) / long
        s = (x - a[0]) * way[0] + (y - a[1]) * way[1]
        t = (-(x - a[0]) * way[1] + (y - a[1]) * way[0]) * (1 if way[0] > 0 else -1)
        edge = rad * (1 + .30 * (fog(W, H, (60, 60), int(x0), 2) - .5))
        log_ = (np.abs(t) < edge) & (s > 10 * np.sin(t / 9)) & (s < long + 12 * np.sin(t / 8 + 1))
        # Burnt wood cracks into bricks, longer than they are high. The cracks glow where the draught gets in, which is underneath.
        apart, own = lumps(s * .62 + wob * 16, np.arcsin(np.clip(t / rad / 1.2, -1, 1)) * rad + wob2 * 14, 25, int(x0))
        shape = np.sqrt(np.clip(1 - (t / rad / 1.08) ** 2, 0, 1))
        draught = np.clip(.10 + 1.0 * np.clip(t / rad + .25, 0, 1) + 1.1 * (fog(W, H, (70, 50), int(x0) + 1, 2) - .62), 0, 1)
        crack = np.clip(1 - apart / .16, 0, 1)
        char = (.012 + .040 * shape * np.clip(.55 - t / rad * .6, 0, 1.2) * (.5 + own)) * (.5 + ash)
        k = char[..., None] * rgb(1, .80, .68) * (1 - .75 * crack)[..., None] + ramp(np.clip(crack * draught * .85 + .55 * np.clip(draught - .55, 0, 1) * ash, 0, .85))
        c = np.where(log_[..., None], k, c)
    # Smoke has browned the mica towards its edges.
    e = np.minimum(np.minimum(x - 40, W - x) / 150, np.minimum(up, 1 - up) * H / 120)
    c = c * (.30 + .70 * step(e, -.05, 1))[..., None]
    c = np.clip(c, 0, 1) ** (1 / 2.2)
    c[:, :28] = rgb(1, .58, .22)
    save(c, "hearth_x.jpg", quality=92)


def knit():
    """Plain knitting from its right side: every stitch a V, its two legs coming up out of the one below. Pale, to be dyed."""
    S, across, up = 512, 10, 14
    v, u = np.mgrid[0:S, 0:S].astype(np.float32) / S
    wob = (fog(S, S, (40, 40), 61, 2) - .5) * .16
    x = (u * across + wob) % 1 - .5
    way = np.abs(x) * 2                                   # 0 where the legs of a stitch meet, 1 at the next column
    y = (v * up + .95 * way + wob * .6) % 1
    leg = np.sqrt(np.clip(1 - ((way - .5) / .52) ** 2, 0, 1)) * np.sqrt(np.clip(1 - ((y - .5) / .56) ** 2, 0, 1))
    ply = .5 + .5 * np.sin(math.tau * (y * 2.0 + way * 1.4))
    fuzz = fog(S, S, (2.2, 5), 62, 2)
    high = leg * 9 + ply * leg * 1.2 + fuzz * 1.4
    c = (.20 + .72 * leg ** .8) * (.86 + .14 * ply) * (.86 + .26 * fuzz)
    save(np.clip(c, 0, 1)[..., None] * rgb(.96, .94, .90), "knit_c.jpg")
    bumps(relief(high, .30), "knit_n.jpg")


def coir():
    """Husk of coconut, cut short and standing up: tufts in rows, every one of them a bunch of ends."""
    S, r = 1024, random.Random(63)
    im, tall = Image.new("RGB", (S, S), (46, 29, 16)), Image.new("L", (S, S), 20)
    d, t = ImageDraw.Draw(im), ImageDraw.Draw(tall)
    rows = 26
    for k in range(15000):
        level = k / 15000
        j = r.randrange(rows)
        x, y = r.uniform(0, S), (j + .5 + r.gauss(0, .24)) * S / rows
        a, long = r.gauss(0, 1.0) + (math.pi / 2 if r.random() < .5 else -math.pi / 2), r.uniform(12, 36) * (1.1 - .4 * level)
        tint = r.uniform(.62, 1.12) * (.62 + .56 * level)
        c = tuple(int(min(255, q * tint)) for q in r.choice(((176, 124, 72), (150, 98, 54), (196, 150, 96), (128, 82, 46))))
        dx, dy = math.cos(a) * long, math.sin(a) * long
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                p = (x + ox, y + oy, x + ox + dx, y + oy + dy)
                if max(p[0], p[2]) > -8 and min(p[0], p[2]) < S + 8 and max(p[1], p[3]) > -8 and min(p[1], p[3]) < S + 8:
                    d.line(p, fill=c, width=5)
                    t.line(p, fill=int(40 + 190 * level), width=5)
    c = np.asarray(im, np.float32) / 255 * (.80 + .36 * fog(S, S, (110, 110), 64, 3))[..., None]
    high = ndimage.gaussian_filter(np.asarray(tall, np.float32) / 255, 1.0, mode="wrap")
    im = Image.fromarray((np.clip(np.dstack([c, high]), 0, 1) * 255).astype(np.uint8), "RGBA").resize((512, 512), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    save(a[..., :3], "coir_c.jpg")
    bumps(relief(a[..., 3], 1.6), "coir_n.jpg")


if wanted("rope"):
    rope()
if wanted("knit"):
    knit()
if wanted("coir"):
    coir()
if wanted("logend"):
    logend()
if wanted("hearth"):
    hearth()
if wanted("pads"):
    pads()
if wanted("rock"):
    rock()
if wanted("boughs"):
    boughs()
if wanted("duff"):
    duff()
if wanted("bark"):
    bark()
