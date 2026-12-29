"""What the nest wears that nothing else does: run with
    uv run --no-project --with pillow --with numpy --with scipy python Art/rooms/CorsNest/make_textures.py

oak_big.jpg       the old tree's bark, once round it and once up it: two barks grown into each other, lichen and moss, so that
                  no knot is seen twice. oak_big_n.jpg is its relief
leafage_cut.png   sprays to cut out, stalk at the bottom: oak | beech / a tuft from above | a whole crown from far off
litter_cut.png    single leaves, stalk at the bottom, four by four: ivy / fallen oak / fallen beech and maple / more of both
plumes_x.jpg      four feathers lying along x, quill at the left: owl, kite, jay, dove
textiles_big.jpg  left half: the blanket, its feet at the bottom. Right half: cushions, two by four. And textiles_big_n.jpg
frond_cut.png     one frond of a fern, stalk at the bottom, pale, for the leaves have their own colours
down_c.jpg        wool and down, in locks, pale; and down_n.jpg
laid_c.jpg        rope; withy_c.jpg: the bark of a thin stick; each with its _n
"""
import math
import os
import pathlib
import random
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT, CACHE = REPO / "Assets/Udurgh/Rooms/CorsNest/Textures", REPO / "Art/.cache/nest"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")
OUT.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)
rng, rnd = np.random.default_rng(11), random.Random(11)


def get(name, kind):
    """A 2k map: Poly Haven's kinds are diff and nor_gl, ambientCG's are Color, NormalGL and Opacity."""
    file = f"{name}_{kind}_2k.jpg" if kind[0].islower() else f"{name}_2K-JPG_{kind}.jpg"
    at = CACHE / file
    if not at.exists():
        where = f"polyhaven/textures/{name}/textures" if kind[0].islower() else f"packs/ambientcg-materials/{name}"
        urllib.request.urlretrieve(f"{LIBRARY}/{where}/{file}", at)
    return Image.open(at)


arr = lambda im: np.asarray(im.convert("RGB"), dtype=np.float32) / 255
def save(a, name, **k):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name, **({"quality": 90} | k))
    print(name, a.shape)


def fog(w, h, size, seed, octaves=3):
    """Noise that joins up at all four edges, from 0 to 1. size: how large its lumps are, in pixels, across and up."""
    r, out = np.random.default_rng(seed), 0
    for o in range(octaves):
        sx, sy = size[0] / 2 ** o, size[1] / 2 ** o
        out = out + ndimage.gaussian_filter(r.standard_normal((h, w)).astype(np.float32), (sy, sx), mode="wrap") * math.sqrt(sx * sy) * .6 ** o
    out = (out - out.mean()) / out.std()
    return 1 / (1 + np.exp(-1.7 * out))


step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
gray = lambda a: a @ np.array([.3, .59, .11], np.float32)


# -- bark ------------------------------------------------------------------------------------------------------

def oak():
    S, T = 2048, 1024
    lay = lambda im, flip, shift: np.roll(np.tile(arr((im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im).resize((T, T), Image.LANCZOS)), (2, 2, 1)), shift, (0, 1))

    def pair(name, flip, shift):
        c, n = lay(get(name, "diff"), flip, shift), lay(get(name, "nor_gl"), flip, shift)
        if flip:
            n[..., 0] = 1 - n[..., 0]
        return c, n
    brown, mossy = pair("bark_brown_02", False, (0, 0)), pair("bark_brown_02", True, (390, 610))
    pale = pair("tree_bark_03", False, (120, 300))
    pale = (np.clip(pale[0], 0, 1) * np.array([.66, .59, .50], np.float32), pale[1])
    third = pair("bark_brown_02", False, (700, 1430))
    c, n = brown
    # One gives way to the next along its cracks.
    for (c2, n2), seed, at, size in ((mossy, 3, .52, (150, 320)), (pale, 5, .60, (170, 420)), (third, 9, .64, (120, 260))):
        m = step(fog(S, S, size, seed) + .22 * (gray(c2) - gray(c)), at - .05, at + .05)[..., None]
        c, n = c + (c2 - c) * m, n + (n2 - n) * m
    # Older and greyer in some places, redder in others, and dark in the cracks.
    tone, warm = fog(S, S, (260, 420), 21)[..., None], fog(S, S, (180, 300), 22)[..., None]
    g = gray(c)[..., None]
    c = g + (c - g) * (.75 + .5 * warm)
    c = c * (.80 + .36 * tone) * (1 + (warm - .5) * np.array([.16, .01, -.14], np.float32))
    c = c / (1 + 1.1 * np.clip(gray(c) - .36, 0, 1))[..., None] * (1 - np.clip(gray(c) - .36, 0, .4)[..., None] * np.array([0, .10, .32], np.float32))  # no patch of it white
    # Moss on one side of it, thickest low down, in the cracks first.
    moss, relief = (np.tile(arr(get("Moss002", k).resize((512, 512), Image.LANCZOS)), (4, 4, 1)) for k in ("Color", "NormalGL"))
    x, y = np.meshgrid(np.arange(S) / S, 1 - np.arange(S) / S)
    side = .5 + .5 * np.cos(2 * math.pi * (x - .30))
    m = .8 * fog(S, S, (60, 130), 31, 5) + .40 * side ** 2 - .10 - .55 * (gray(c) - .3) + .20 * np.exp(-np.minimum(y, 1 - y) * 9) + .10 * fog(S, S, (4, 4), 33, 2)
    m = (step(m, .80, 1.02) * .82)[..., None]
    hue = fog(S, S, (40, 40), 32)[..., None]
    moss = moss * (np.array([1.10, .96, .75], np.float32) * hue + np.array([1.0, 1.0, .95], np.float32) * (1 - hue)) * .82 + .02
    c, n = c + (moss - c) * m, n + (relief - n) * m
    # And lichen: pale rosettes with a brighter rim.
    d = np.full((S, S), 9., np.float32)
    for _ in range(210):
        cx, cy = rng.uniform(0, 1), rng.uniform(0, 1)
        if abs((cx - .80 + .5) % 1 - .5) > .24 and rng.random() < .75:
            continue
        rad = 5 + 19 * rng.random() ** 2.2
        px, py = int(cx * S), int(cy * S)
        k = int(rad * 1.6)
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        a = np.arctan2(yy, xx)
        q = np.hypot(xx, yy) / (rad * (1 + .10 * np.sin(a * 2 + cx * 40) + .07 * np.sin(a * 3 + cy * 70)))
        iy, ix = (np.arange(-k, k + 1) + py) % S, (np.arange(-k, k + 1) + px) % S
        d[np.ix_(iy, ix)] = np.minimum(d[np.ix_(iy, ix)], q)
    crumbs = fog(S, S, (3, 3), 41, 2)
    m = (step(d + 1.1 * (crumbs - .5), 1.0, .62) * (.30 + .42 * step(d, .3, .9)))[..., None]
    c = c + (np.array([.52, .57, .47], np.float32) * (.75 + .5 * crumbs[..., None]) - c) * m
    save(c, "oak_big.jpg", quality=88)
    n = n * 2 - 1
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    save(n / 2 + .5, "oak_big_n.jpg", quality=88)


# -- leaves ----------------------------------------------------------------------------------------------------

def leaves(name, count, turn):
    """The leaves of a scan, each by itself, stalk down."""
    colour, mask = get(name, "Color").convert("RGB"), np.asarray(get(name, "Opacity").convert("L")) > 110
    mask = ndimage.binary_opening(mask, iterations=2)
    label, n = ndimage.label(mask)
    boxes = ndimage.find_objects(label)
    size = ndimage.sum(mask, label, range(1, n + 1))
    out = []
    for i in sorted(np.argsort(-size)[:count]):
        box = tuple(slice(max(0, s.start - 2), s.stop + 2) for s in boxes[i])
        a = (label[box] == i + 1).astype(np.uint8) * 255
        c = np.asarray(colour)[box]
        near = ndimage.distance_transform_edt(a < 255, return_distances=False, return_indices=True)
        inner = ndimage.binary_erosion(a > 0, iterations=4)
        if inner.any():  # the light behind it shows round its edge, so take the colour from further in
            near = ndimage.distance_transform_edt(~inner, return_distances=False, return_indices=True)
        im = Image.fromarray(np.dstack([c[tuple(near)], a]), "RGBA")
        out.append(im.rotate(turn, expand=True, resample=Image.BICUBIC))
    return out


def tone(im, k, tint=(1, 1, 1)):
    a = np.asarray(im).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * k * np.array(tint), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def put(sheet, im, root, ang, long):
    """Lays a leaf with its stalk at root, pointing ang degrees from up, clockwise."""
    k = long / im.height
    im = im.resize((max(2, round(im.width * k)), max(2, round(im.height * k))), Image.LANCZOS)
    big = Image.new("RGBA", (im.height * 2 + 4,) * 2, (0, 0, 0, 0))
    big.paste(im, (big.width // 2 - im.width // 2, big.height // 2 - im.height))
    big = big.rotate(-ang, resample=Image.BICUBIC)
    sheet.alpha_composite(big, (max(0, round(root[0] - big.width / 2)), max(0, round(root[1] - big.height / 2)))) if min(root[0] - big.width / 2, root[1] - big.height / 2) >= 0 else \
        sheet.paste(big, (round(root[0] - big.width / 2), round(root[1] - big.height / 2)), big)


def spray(kinds, n, seed, long=170, lean=1.0):
    """A twig that forks, leaves on alternate sides of it, the ones behind in the shade of the ones in front."""
    r, S = random.Random(seed), 1024
    sheet = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(sheet)
    twigs = []

    def grow(p, ang, length, wide, depth):
        pts, bend = [p], r.uniform(-14, 14)
        for i in range(8):
            a = math.radians(ang + bend * i / 8)
            pts.append((pts[-1][0] + math.sin(a) * length / 8, pts[-1][1] - math.cos(a) * length / 8))
        twigs.append((pts, wide, ang))
        if depth:
            for i, q in enumerate((.18, .34, .5, .66, .82)):
                s = (-1) ** (i + depth)
                grow(pts[round(q * 8)], ang + s * r.uniform(34, 56) * lean, length * r.uniform(.42, .60) * (1.12 - .5 * q), wide * .55, depth - 1)
    grow((S / 2, S - 4), r.uniform(-5, 5), S * .74, 9, 1)
    todo = []
    for pts, wide, ang in twigs:
        for a, b in zip(pts, pts[1:]):
            d.line([a, b], fill=(84, 66, 44, 255), width=max(2, round(wide)))
        for i in range(2, 9):
            if i < 8 and r.random() < .14:
                continue
            here = math.degrees(math.atan2(pts[min(i, 8)][0] - pts[i - 1][0], pts[i - 1][1] - pts[min(i, 8)][1]))
            todo.append((pts[i], here + (0 if i == 8 else (-1) ** i * r.uniform(38, 74))))
    todo = todo * max(1, math.ceil(n / len(todo)))
    r.shuffle(todo)
    todo = todo[:n]
    for k, (p, a) in enumerate(todo):
        f = k / len(todo)
        size = long * r.uniform(.72, 1.12)
        x, y = p[0] + math.sin(math.radians(a)) * size, p[1] - math.cos(math.radians(a)) * size
        size *= min(1, max(.45, min(x, S - x, y, S - y) / size + .75)) if min(x, S - x, y, S - y) < 0 else 1
        put(sheet, tone(r.choice(kinds), (.50 + .52 * f) * r.uniform(.88, 1.1), (r.uniform(.92, 1.12), 1, r.uniform(.8, 1.05))), (p[0], p[1]), a + r.uniform(-12, 12) * (f > .5), size)
    return sheet


def tuft(kinds, seed):
    """The end of a branch, looked at from outside the tree: rounds of leaves, the light on the inner ones."""
    r, S = random.Random(seed), 1024
    sheet = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for ring, n, size, k in ((270, 17, 215, .50), (225, 15, 215, .66), (150, 12, 205, .82), (75, 8, 190, .96), (12, 7, 150, 1.05)):
        off = r.uniform(0, 360)
        for i in range(n):
            a = off + 360 * i / n + r.uniform(-9, 9)
            q = ring * r.uniform(.8, 1.12)
            put(sheet, tone(r.choice(kinds), k * r.uniform(.86, 1.12), (r.uniform(.95, 1.12), 1, r.uniform(.8, 1))), (S / 2 + math.sin(math.radians(a)) * q, S / 2 - math.cos(math.radians(a)) * q), a + r.uniform(-28, 28), size * r.uniform(.8, 1.1))
    return sheet


def crown(kinds, seed):
    """A tree a long way off: heaps of leaves, each heap lit from above."""
    r, S = random.Random(seed), 1024
    sheet = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    small = [k.resize((k.width * 64 // k.height, 64), Image.LANCZOS) for k in kinds]
    heaps = [(512 + r.uniform(-1, 1) * 300 * math.sqrt(max(0, 1 - ((y - 470) / 430) ** 2)), y, r.uniform(120, 190)) for y in (r.uniform(180, 780) for _ in range(26))]
    heaps.sort(key=lambda h: h[1] - h[2] * .4)
    for x, y, rad in heaps:
        lift = .62 + .40 * (1 - y / 900)
        for i in range(78):
            a, q = r.uniform(0, 6.283), rad * math.sqrt(r.random())
            dx, dy = math.cos(a) * q, math.sin(a) * q * .72
            light = lift * (.88 - .42 * dy / rad) * r.uniform(.82, 1.14)
            px, py = x + dx, y + dy
            if not (60 < px < S - 60 and 60 < py < S - 60):
                continue
            put(sheet, tone(r.choice(small), light, (1.05, 1, .85)), (px, py), math.degrees(math.atan2(dx, -dy * .3 - rad * .1)) + r.uniform(-50, 50), r.uniform(40, 62))
    return sheet


def sheets():
    oaks, beech = leaves("LeafSet016", 6, 0), leaves("LeafSet024", 9, 0)[:6] + leaves("LeafSet014", 6, 0)[:4]
    beech = [tone(b, 1, (1.05, 1.0, .9)) for b in beech]
    out = Image.new("RGBA", (2048, 2048))
    for i, c in enumerate((spray(oaks, 74, 3), spray(beech, 86, 8, 150), tuft(oaks[:2] + beech, 5), crown(oaks + beech, 6))):
        out.paste(c, (1024 * (i % 2), 1024 * (i // 2)))
    keep(out.resize((1024, 1024), Image.LANCZOS), "leafage_cut.png")

    ivy, dead, brown, maple = leaves("LeafSet029", 9, 90), leaves("LeafSet012", 8, -90), leaves("LeafSet011", 6, 0), leaves("LeafSet028", 16, 90)
    for name, k in (("ivy", ivy), ("dead", dead), ("brown", brown), ("maple", maple)):
        print(name, [i.size for i in k])
    pick = ivy[:4] + dead[:4] + brown[:3] + [maple[3]] + [ivy[5], ivy[7], maple[7], brown[4]]
    out = Image.new("RGBA", (1024, 1024))
    for i, im in enumerate(pick):
        k = min(236 / im.width, 246 / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        out.paste(im, (256 * (i % 4) + 128 - im.width // 2, 256 * (i // 4) + 253 - im.height))
    keep(out, "litter_cut.png")


def keep(im, name):
    """Under what is cut away, the colour of the nearest leaf, or the edges go dark."""
    a = np.asarray(im).copy()
    near = ndimage.distance_transform_edt(a[..., 3] < 160, return_distances=False, return_indices=True)
    a[..., :3] = a[..., :3][tuple(near)]
    Image.fromarray(a, "RGBA").save(OUT / name, optimize=True)
    print(name, a.shape, f"{(a[..., 3] > 128).mean():.2f} of it is leaf")


# -- feathers --------------------------------------------------------------------------------------------------

def plumes():
    W, H = 1024, 256
    x, y = np.meshgrid(np.arange(W) / W, (np.arange(H) + .5) / H * 2 - 1)
    hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    rows = []
    for k in range(4):
        # Barbs leave the shaft at a slant and bend towards the tip; everything on a feather is drawn along them.
        s = x - .085 * np.abs(y) - .035 * y * y
        r = np.random.default_rng(50 + k)
        streak = np.interp((s * 420) % 512, np.arange(512), r.random(512)) * .6 + np.interp((s * 190 + 3 * np.sign(y)) % 512, np.arange(512), r.random(512)) * .4
        wob = ndimage.gaussian_filter1d(r.standard_normal(256), 9)
        wob = np.interp(np.abs(y) * 120 + 128 * (y > 0), np.arange(256), wob / wob.std())
        t = np.clip(s + .0045 * wob, 0, 1)[..., None]
        edge = (np.abs(y) ** 2)[..., None]
        if k == 0:  # an owl's: bars of brown on cream, crumbling at their edges
            c = hexa("#e6d6b6") + (hexa("#b58d5e") - hexa("#e6d6b6")) * (.25 + .5 * edge)
            bar = .5 + .5 * np.sin(t * 46 + .5 * np.sign(y)[..., None])
            c = c + (hexa("#553a26") - c) * step(bar + .5 * (streak[..., None] - .5), .52, .78) * (.35 + .65 * step(t, .16, .4))
        elif k == 1:  # a kite's: rust, going dark at the tip, with thin bars
            c = hexa("#e2c49a") + (hexa("#b56432") - hexa("#e2c49a")) * step(t, .10, .42)
            c = c + (hexa("#5b2f1c") - c) * step(np.sin(t * 60), .72, .95) * .55 * step(t, .2, .35)
            c = c + (hexa("#2c1a14") - c) * step(t, .74, .90)
        elif k == 2:  # a jay's: blue and black ladder on the broad side, black on the other
            blue = hexa("#2f7fae") + (hexa("#a9dcec") - hexa("#2f7fae")) * step(np.sin(t * 78 + 1.2), -.2, .9)
            blue = blue + (hexa("#101620") - blue) * step(np.sin(t * 78), .35, .72)
            dark = hexa("#26303a") + (hexa("#3f5b66") - hexa("#26303a")) * edge
            c = np.where((y < 0)[..., None], blue, dark)
            c = c + (hexa("#e8ebe6") - c) * step(t, .93, .985)
        else:  # a dove's: pearl, slate at the end and a white tip
            c = hexa("#efe9dd") + (hexa("#a7a9ae") - hexa("#efe9dd")) * step(t, .25, .65)
            c = c + (hexa("#474a55") - c) * step(t, .66, .80) + (hexa("#f4efe4") - hexa("#474a55")) * step(t, .90, .95)
        c = c * (.80 + .34 * streak[..., None]) * (1 - .10 * edge)
        # Down at the bottom, where it was warm.
        fluff = (step(.17 - x + .05 * (streak - .5), 0, .05))[..., None]
        c = c + (hexa("#ded6c8") * (.80 + .3 * r.random((H, W, 1)).astype(np.float32)) - c) * fluff
        shaft = np.exp(-(y * H / 2 / 5.) ** 2)[..., None]
        c = c * (1 - .35 * np.exp(-((np.abs(y) * H / 2 - 9) / 6) ** 2))[..., None]
        c = c + (hexa("#efe4cc") * (1 - .45 * x[..., None]) - c) * step(shaft, .3, .7)
        rows.append(c.astype(np.float32))
    save(np.concatenate(rows[::-1]), "plumes_x.jpg", quality=92)  # the owl's at the bottom, where v is 0


# -- cloth -----------------------------------------------------------------------------------------------------

def woven(design, per=4, seed=1, twill=False, rough=.10):
    """Threads over and under each other, per pixels each. design: colours, one for every thread each way. Gives colour and height."""
    h, w = design.shape[:2]
    r = np.random.default_rng(seed)
    c = np.repeat(np.repeat(design, per, 0), per, 1)
    y, x = np.mgrid[:h * per, :w * per]
    i, j = x // per, y // per
    over = ((i + j) % 4 < 2) if twill else ((i + j) % 2 == 0)
    fx, fy = (x % per + .5) / per * 2 - 1, (y % per + .5) / per * 2 - 1
    high = np.where(over, 1 - .8 * fy * fy - .35 * fx * fx, .75 - .8 * fx * fx - .35 * fy * fy).astype(np.float32)
    # Handspun: thick and thin.
    weft = ndimage.gaussian_filter1d(r.standard_normal((h, w * per)), per * 5, axis=1)
    warp = ndimage.gaussian_filter1d(r.standard_normal((h * per, w)), per * 5, axis=0)
    spun = np.where(over, np.repeat(weft / weft.std(), per, 0), np.repeat(warp / warp.std(), per, 1))
    high = high + .16 * spun
    fuzz = ndimage.gaussian_filter(r.standard_normal(high.shape), .8)
    c = c * (.62 + .42 * np.clip(high, 0, 1) + rough * spun * .5 + .05 * fuzz / fuzz.std())[..., None]
    return c.astype(np.float32), high.astype(np.float32)


def textiles():
    hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    cream, green, rust, dark, gold, blue = map(hexa, ("#dccaa0", "#356450", "#a9532f", "#1f3a33", "#c79543", "#3f6f86"))
    # The blanket: 512 threads across, 1024 along. Stripes run along it, as they always did, and birds between them.
    d = np.zeros((1024, 512, 3), np.float32) + green
    at = 0
    for c, wide in ((cream, .05), (green, .16), (rust, .05), (cream, .06), (rust, .05), (green, .26), (rust, .05), (cream, .06), (rust, .05), (green, .16), (cream, .05)):
        a, b = round(at * 512), round((at + wide) * 512)
        d[:, a:b] = c
        at += wide

    def bird(w=62, h=44):
        """One that walks: a body like a drop, a cocked tail, a beak. 1 is the bird, 2 its wing and its eye, that are left out of it."""
        im = Image.new("L", (w * 8, h * 8), 0)
        p = ImageDraw.Draw(im)
        at_ = lambda q: [(x * 8, y * 8) for x, y in q]
        p.polygon(at_([(3, 9), (9, 5), (24, 19), (18, 27)]), fill=90)  # tail
        p.ellipse([15 * 8, 13 * 8, 45 * 8, 34 * 8], fill=90)
        p.polygon(at_([(33, 18), (43, 6), (51, 13), (44, 27)]), fill=90)  # neck
        p.ellipse([41 * 8, 2 * 8, 53 * 8, 14 * 8], fill=90)
        p.polygon(at_([(51, 5), (60, 9), (51, 11)]), fill=90)
        for x, dx in ((27, -2), (35, 1)):
            p.line(at_([(x, 32), (x + dx, 41), (x + dx + 5, 42)]), fill=90, width=14)
        p.polygon(at_([(19, 20), (34, 18), (37, 23), (29, 29), (22, 27)]), fill=200)  # wing
        p.line(at_([(19, 22), (35, 22)]), fill=90, width=8)
        p.line(at_([(21, 25.5), (33, 25.5)]), fill=90, width=8)
        p.ellipse([47 * 8, 6 * 8, 49.6 * 8, 8.6 * 8], fill=200)
        a = np.asarray(im.resize((w, h), Image.BOX), np.float32)
        return np.where(a > 150, 2, np.where(a > 42, 1, 0))

    def stamp(shape, x, y, *colours):
        for j, i in zip(*np.nonzero(shape)):
            if 0 <= y + j < 1024:
                d[y + j, x + i] = colours[shape[j, i] - 1]
    small = np.array([[1 if 5 < abs(i - 8) + abs(j - 8) <= 8 else 2 if abs(i - 8) + abs(j - 8) <= 2 else 0 for i in range(17)] for j in range(17)])
    one = bird()
    for n in range(11):  # turned to lie along it, and going to and fro
        walks = np.rot90(one) if n % 2 else np.rot90(one)[:, ::-1]
        c = cream if n % 3 else gold
        stamp(walks, 234, 22 + n * 92, c, rust if n % 3 else dark)
        for x in (226, 283):
            stamp(small[4:13, 4:13] * 0 + (np.add.outer(abs(np.arange(9) - 4), abs(np.arange(9) - 4)) <= 3), x - 5, 22 + n * 92 + 70, rust, rust)
    for n in range(26):
        for x in (54, 442):
            stamp(small, x - 8 + 8 * (x > 256), 12 + n * 39, gold if n % 2 else cream, rust)
    for n in range(0, 1024, 12):  # beads of the other colour along the narrow stripes
        for x in (112, 138, 374, 400):
            d[n:n + 6, x - 2:x + 2] = dark
    for a, b in ((0, 14), (1010, 1024)):
        d[a:b] = d[a:b] * .55 + rust * .45
    left = woven(d, 2, 1)

    def cushion(k):
        e = np.zeros((128, 128, 3), np.float32)
        x, y = np.meshgrid(np.arange(128), np.arange(128))
        u, v = np.abs(x - 63.5), np.abs(y - 63.5)
        if k == 0:  # rust, with lozenges
            e[:] = hexa("#8a4630")
            q = (u + v) % 32
            e[q < 3], e[(q > 13) & (q < 17)] = hexa("#c9a46a"), hexa("#5e2c22")
        elif k == 1:  # ochre, checked
            e[:] = hexa("#c39a4c")
            e[(x // 8) % 4 == 0] *= hexa("#a77a50")[None]
            e[(x // 8) % 4 == 0] *= 1.35
            e[(y // 8) % 4 == 0] = e[(y // 8) % 4 == 0] * .55 + hexa("#7a4c2c") * .45
        elif k == 2:  # green, one feather down the middle of it
            e[:] = hexa("#47745a")
            t = (118 - y) / 108
            body = 26 * np.sin(np.pi * np.clip(t * .92 + .08, 0, 1)) ** .7
            on = (t > 0) & (t < 1) & (u < body) & ((y + u * .9).astype(int) % 5 < 3)
            e[on] = hexa("#d9c79a")
            e[(u < 1.2) & (y > 12) & (y < 122)] = hexa("#e9dcb8")
        else:  # undyed, with a border of blue
            e[:] = hexa("#d5c5a2")
            m = np.maximum(u, v)
            e[(m > 44) & (m < 48) | (m > 51) & (m < 53)] = hexa("#3f6f86")
            e[((x // 4 + y // 4) % 2 == 0) & (m > 53) & (m < 58)] = hexa("#8fb0b4")
        return e
    cells = []
    for row in range(4):
        front = np.repeat(np.repeat(cushion(row), 2, 0), 2, 1)
        back = np.zeros_like(front) + front.mean((0, 1)) * (.9 + .1 * (np.arange(256) // 4 % 2))[None, :, None]
        cells.append([woven(front, 2, 10 + row, row % 2 == 1), woven(back.astype(np.float32), 2, 20 + row, True)])
    c = np.concatenate([left[0], np.concatenate([np.concatenate([q[0] for q in row], 1) for row in cells])], 1)
    high = np.concatenate([left[1], np.concatenate([np.concatenate([q[1] for q in row], 1) for row in cells])], 1)
    # Worn: a little faded in patches.
    old = fog(2048, 2048, (90, 90), 61)[..., None]
    c = c * (.92 + .20 * old) + .03 * old
    save(c * 1.12, "textiles_big.jpg", quality=88)
    relief(high, 1.1, "textiles_big_n.jpg")


def relief(high, k, name):
    """Heights as a normal map, with y up."""
    dx, dy = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) * k * .5, (np.roll(high, 1, 0) - np.roll(high, -1, 0)) * k * .5
    n = np.dstack([-dx, -dy, np.ones_like(high)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    save(n / 2 + .5, name, quality=88)


def down():
    """Wool and down: hairs that all run the way their neighbours do, in curls, and lie in soft heaps."""
    S = 1024
    r = np.random.default_rng(8)
    soft = lambda size: (lambda q: (q - q.mean()) / q.std())(ndimage.gaussian_filter(r.standard_normal((S, S)).astype(np.float32), size, mode="wrap"))
    turn = soft(34) * 1.5 + soft(90) * 1.2 + soft(14) * .35
    dx, dy = np.cos(turn), np.sin(turn)
    y0, x0 = np.mgrid[:S, :S].astype(np.float32)

    def hairs(noise_, long):
        """The noise drawn out along the way that they lie."""
        total, weight = noise_.copy(), 1.
        for way in (1, -1):
            x, y = x0.copy(), y0.copy()
            for i in range(long):
                iy, ix = (y + .5).astype(int) % S, (x + .5).astype(int) % S
                x, y = x + way * dx[iy, ix], y + way * dy[iy, ix]
                k = 1 - i / long
                total += k * ndimage.map_coordinates(noise_, [y, x], order=1, mode="grid-wrap")
                weight += k
        total /= weight
        return (total - total.mean()) / total.std()
    fine, locks = hairs(soft(.7), 26), hairs(soft(3.2), 46)
    # Where the hairs turn sharply one lock ends and the next begins, and it is dark between them.
    bend = np.hypot(ndimage.sobel(dx, 0, mode="wrap") + ndimage.sobel(dy, 0, mode="wrap"), ndimage.sobel(dx, 1, mode="wrap") + ndimage.sobel(dy, 1, mode="wrap"))
    gap = ndimage.gaussian_filter(step(bend, .28, .75), 2.0, mode="wrap")
    heaps = soft(26)
    high = .30 * fine + .75 * locks + .9 * heaps - 1.6 * gap
    c = .76 * (1 + .075 * fine + .085 * locks + .045 * heaps - .20 * gap)
    save(np.dstack([c, c * .985, c * .955]), "down_c.jpg", quality=86)
    relief(ndimage.gaussian_filter(.26 * fine + .9 * locks + 5.0 * heaps - 1.4 * gap, .8, mode="wrap"), .55, "down_n.jpg")


def frond():
    """Male fern: some twenty-eight pairs of leaflets, the longest a third of the way up, and each cut nearly to its rib into lobes."""
    W, H, K = 512, 1024, 3
    im = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = random.Random(5)
    tint = lambda k: tuple(int(max(0, min(255, 255 * k * q))) for q in (.93, 1, .86)) + (255,)
    n = 28
    todo = []
    for i in range(n):
        t = i / (n - 1)
        reach = (.52 + .48 * min(1, t / .30)) if t < .30 else (1 - ((t - .30) / .70) ** 1.7) * .985 + .03
        for side in (-1, 1):
            todo.append((.085 + .885 * t ** .96 + .006 * (side > 0), side, reach * W * .485, 78 - 34 * t, t))
    todo.sort(key=lambda q: -q[0])  # the lower over the upper
    for up, side, long, ang, t in todo:
        x0, y0 = W / 2, H * (1 - up)
        a = math.radians(ang + r.uniform(-3, 3))
        go, thick = (side * math.sin(a), -math.cos(a)), H * .885 / n * (.60 - .16 * t)
        nrm = (-go[1], go[0])
        k0 = r.uniform(.84, 1.0)
        lobes = max(4, int(long / 13))
        sag = r.uniform(-.02, .05) * long
        mid = lambda f: (x0 + go[0] * long * f, y0 + go[1] * long * f + sag * f * f)
        for j in range(lobes, -1, -1):
            f = j / (lobes + .6)
            c = mid(f)
            half = thick * (1 - f ** 2.6) ** .8 * (.80 if j == 0 else 1) + 1.2
            wide = long / lobes * .62
            for s in (-1, 1):
                k = k0 * (.80 + .22 * f + .05 * s * side) * r.uniform(.95, 1.05)
                tip = (c[0] + nrm[0] * s * half + go[0] * half * .42, c[1] + nrm[1] * s * half + go[1] * half * .42)
                q = []
                for m in range(13):  # a blunt lobe, leaning towards the end
                    b = math.pi * m / 12
                    e = math.sin(b) ** .55
                    w = math.cos(b) * wide
                    q.append(((c[0] + (tip[0] - c[0]) * e + go[0] * w) * K, (c[1] + (tip[1] - c[1]) * e + go[1] * w) * K))
                d.polygon(q, fill=tint(k))
                d.line([(c[0] * K, c[1] * K), ((c[0] + (tip[0] - c[0]) * .8) * K, (c[1] + (tip[1] - c[1]) * .8) * K)], fill=tint(k * .80), width=K)
        d.line([tuple(v * K for v in mid(0)), tuple(v * K for v in mid(.93))], fill=tint(.62), width=int(2.2 * K))
    d.polygon([(W / 2 * K - 7 * K, H * K), (W / 2 * K + 7 * K, H * K), (W / 2 * K + 1.5 * K, H * .03 * K), (W / 2 * K - 1.5 * K, H * .03 * K)], fill=(150, 142, 96, 255))
    keep(im.resize((W, H), Image.LANCZOS), "frond_cut.png")


def small():
    save(arr(get("Rope001", "Color").resize((512, 256), Image.LANCZOS)), "laid_c.jpg")
    save(arr(get("Rope001", "NormalGL").resize((512, 256), Image.LANCZOS)), "laid_n.jpg")
    # Bark of thin wood, nearly without colour, since every stick has its own; with the slits that young bark breathes by.
    S = 512
    a, b = (arr(get(n, "Color").resize((S, S), Image.LANCZOS)) for n in ("Bark003", "Bark014"))
    n0, n1 = (arr(get(n, "NormalGL").resize((S, S), Image.LANCZOS)) for n in ("Bark003", "Bark014"))
    m = step(fog(S, S, (30, 60), 71), .45, .62)[..., None]
    a = gray(a)[..., None] * .55 + a * .45
    c = a / a.mean() * .72 * (1 - m) + (gray(b)[..., None] * .5 + b * .5) / b.mean() * .66 * m
    n = n0 * (1 - m) + n1 * m
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    for _ in range(170):
        x, y, w = rnd.randrange(S), rnd.randrange(S), rnd.uniform(3, 11)
        d.ellipse([x - w, y - 1.6, x + w, y + 1.6], fill=255)
    slits = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), np.float32)[..., None] / 255
    c = c + (np.array([.93, .86, .74], np.float32) - c) * slits * .55
    save(c, "withy_c.jpg")
    save(n, "withy_n.jpg")


if __name__ == "__main__":
    oak()
    sheets()
    plumes()
    textiles()
    down()
    frond()
    small()
