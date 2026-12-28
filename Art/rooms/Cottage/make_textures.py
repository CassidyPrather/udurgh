"""The cottage's pictures. Wood, stone and cloth come from Poly Haven by way of the CC0 mirror, and are made smaller, lighter
and less orange here; the knitting, the frost, the sawn ends and what is written on the map are drawn.

    uv run --no-project --with pillow --with numpy python Art/rooms/Cottage/make_textures.py
"""
import math
import os
import pathlib
import random
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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
            ("rough_wood", "weathered", 1024, dict(gamma=.85, grey=.2, mean=(150, 136, 120)), "diff"),
            ("fabric_pattern_07", "red_check", 512, dict(gamma=1, grey=.05), "col_1"),
            ("wool_boucle", "tartan", 512, dict(gamma=.9, grey=.1), "diff"),
            ("curly_teddy_natural", "sheepskin", 512, dict(gamma=1, grey=.25), "diff")):
        c, n = fetch(name, colour)
        save(graded(c, size, **how), out + "_c")
        save(n.resize((size, size), Image.LANCZOS), out + "_n", 90)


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
    """The sawn end of a log: rings a little out of round, and the cracks it got as it dried."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1
    a, d = np.arctan2(y, x), np.hypot(x * 1.02, y)
    wob = d * (1 + .03 * np.sin(a * 3 + 1) + .018 * np.sin(a * 7 + 2))
    ring = .5 + .5 * np.sin(wob * 95 + 2.4 * np.sin(wob * 9))
    v = .80 + .16 * ring - .10 * np.clip(wob, 0, 1) ** 3
    heart = np.clip(1 - wob * 2.4, 0, 1)
    c = np.stack([v * (1 - .06 * heart), v * (.80 - .12 * heart), v * (.58 - .16 * heart)], -1)
    c *= (1 - .55 * np.clip((wob - .93) / .05, 0, 1))[..., None]
    im = Image.fromarray((np.clip(c, 0, 1) * 235).astype("uint8"))
    d_ = ImageDraw.Draw(im)
    for t, long in ((.6, .9), (2.7, .62), (4.4, .74), (5.4, .45)):
        p = [(n / 2 + math.cos(t + .03 * math.sin(k)) * k / 12 * long * n / 2, n / 2 + math.sin(t + .03 * math.sin(k)) * k / 12 * long * n / 2) for k in range(13)]
        for k in range(12):
            d_.line([p[k], p[k + 1]], fill=(66, 44, 28), width=1 + k // 3)
    save(im.filter(ImageFilter.GaussianBlur(.7)), "log_end_c")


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


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    borrowed()
    pine()
    ends()
    knitting()
    frost()
    written()
