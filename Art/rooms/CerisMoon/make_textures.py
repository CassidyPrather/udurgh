"""The pictures that Ceri's room wears, all drawn here: cloth, fur, cotton wool, carpet, washi, the moon close to, the Earth.

    blender -b --factory-startup -P Art/rooms/CerisMoon/make_textures.py -- [cotton fur wool pile carved washi craters globe fan]

Writes to Assets/Udurgh/Rooms/CerisMoon/Textures. With no names, whatever is not there yet.
"""
import math
import pathlib
import sys

import numpy as np
from mathutils import Vector

FOLDER = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/CerisMoon/Textures"

# The Earth, traced by eye from memory: longitude and latitude, round the edge of each piece of land.
LAND = """
-168 66 -162 70 -150 71 -135 69 -125 70 -115 68 -108 68 -95 69 -88 68 -82 69 -82 67 -87 64 -94 60 -93 58 -85 55.5 -82 54 -80 51.5 -79 54 -77 57 -78 62 -73 62 -70 59.5 -65 60 -62 57 -56 52 -60 50 -66 50 -65 48 -61 46 -66 44 -70 43 -70 41.5 -74 40 -76 36 -81 31.5 -80 26 -82 27 -83.5 30 -89 30 -94 29.5 -97.5 26 -97.5 22 -95 18.5 -91 18.5 -90 21 -87 21.3 -88 16 -83.5 15 -83.5 11 -80 9 -77.5 8.5 -80 7.5 -83 8.5 -86 11.5 -92 14.5 -96 16 -102 18 -105.5 20.5 -106 23 -109.5 26.5 -112.5 30.5 -114.5 31.5 -112 27.5 -110 23.5 -112 25 -115 29 -117 32.5 -121 35 -124 40 -124 47 -128 51 -133 56 -140 60 -147 61 -152 59.5 -158 57 -162 55.5 -158 58.5 -164 60.5 -166 64
-80 73 -70 71 -62 66.5 -66 62.5 -73 65 -78 70 -88 73
-117 72 -105 73 -102 69.5 -114 69.5
-90 77 -75 78.5 -62 82.5 -80 83 -95 80.5
-73 78 -60 82 -35 83.5 -20 81.5 -19 76 -22 71 -32 68 -40 65 -43 60 -49 61.5 -53 66 -54 70 -58 75 -68 76
-77.5 8.5 -72 12 -67 10.7 -61 10 -57 6 -51 4.5 -50 0 -44 -2.5 -39 -3 -35 -6 -35 -9 -39 -13 -39 -18 -42 -23 -48 -25.5 -49 -29 -54 -34 -57 -35 -57 -38 -62 -39 -65 -43 -67 -46 -66 -48.5 -69 -52 -66 -55 -72 -54 -75 -50 -74 -44 -73 -38 -71 -30 -70 -20 -76 -14 -81 -6 -80 -2.5 -77.5 2 -77.5 7
-6 35.5 0 36 10 37.2 11 34 20 31 24 32 32 31 35 28 37 21 39 16 43 12 51 12 49 7 44 1.5 40 -3 39 -8 41 -15 35 -20 35.5 -24 32.5 -28 27 -33.5 20 -34.8 18 -32 15 -26 12 -18 13.5 -11 12 -5 9 -1 9.5 4 4 6.3 -4 5 -9 4.5 -13 8.5 -17 14.5 -16.5 20 -13 27 -9.5 31
49 -12.5 50.3 -16 47 -25 44 -24 44.5 -17
-9 37 -9 43 -2 43.5 -1 46 -4.5 48.3 1 50 4 52 8 54 8.5 57 10.5 57.5 10 54.5 14 54 19 54.5 21 57 24 59 30 60 22 60.5 21.5 63 25 65.5 22 65.8 17.5 62 17 60 16 56.5 12.7 56 11 59 6 58 5 62 13 66 19 70 28 71 40 67.5 33 66.5 38 64 44 66 44 68.5 54 68.5 60 69 68 68.5 67 72 73 71 80 73 90 75.5 104 77.7 113 74 130 71.5 140 72.5 160 70 170 69.5 180 69 180 65 178 62.5 170 60 163 58.5 162 55 157 51 156 57 163 61.5 155 59.5 142 59 135 54.5 141 53 140 48 135 43.5 130 42.5 127.5 39.5 129.5 36 126.5 34.5 126 37.5 121.5 39 118 39 122 37 119.5 35 122 31 120 26 114 22.3 108 21.5 106 19 109 13 106.5 10 105 8.7 100.5 13.5 99.5 10 103.5 2 101 3 98.5 8 97.5 16.5 94 17 92 22 87 21.5 80 15.5 80 10.5 77.5 8 73 17 72.5 21 69 22 66.5 25 57 25.7 54 26.7 50.5 30 48.5 29.8 50.5 26 51.5 24.5 56 26 59.5 22.5 55 17.5 45 13 42.7 15 39 21 35 28 34.5 31.5 36 36 30.5 36.5 27 37.5 26.5 40 29 41 36 42 41.5 41.5 38 44.5 39 47 34 46 31 46.5 28 44 28 41.5 24 40.7 23 38 22.5 36.5 20 40 19 42 13.5 45.3 13 43.5 18.5 40 16.5 38.2 12 41.7 9 44.3 4 43.4 3 41.7 -.5 39 -2 36.8 -5.5 36
-180 69 -170 66 -175 64.5 -180 65
-5 50 1 51.2 1.5 52.8 -1.5 55 -2 57.5 -5 58.5 -5.5 56 -3 54 -5 52
-10 52 -6.3 52.3 -6 54.5 -8.5 55 -10 54
-22 64 -14 64.7 -15 66.3 -23 66
130.5 31.5 131.5 34 136 35.7 139.5 38.5 141 41.5 142 39.5 140.5 36 137 34.7 132 33
140 42 141.5 45.3 145 43.3 143 42
95.5 5.5 104 -2 105.5 -5.8 101 -3
105.5 -6.5 114.5 -7.7 114 -8.6 106 -7.4
109 1.5 113.5 3 117 7 118.5 2 116 -3.8 110.5 -3
119.5 -5 119.5 0 124.5 1.2 121 -1 123 -4.5
131 -1 138 -1.8 147 -6 150.5 -10.3 143 -9 138 -8 133 -4
120.5 18 122.3 18 122 14 126 9 125.5 6 122 7.5 120 14
80 9.5 81.8 7.5 80.3 6
114 -22 122 -18 129 -15 132 -11.5 136.5 -12 135.5 -15 140.5 -17.5 142.5 -10.8 146 -19 153 -25 153 -30 150 -37.5 144 -38.5 138 -35 131 -31.5 124 -33 115.5 -34.5 114 -27
145 -41 148 -41 147 -43.5
173 -35 178.5 -37.8 175.5 -41.5 174 -39
173 -40.8 174 -42 169 -46.5 167 -45.5
-85 22 -74.5 20 -77 20 -82 23
-74 19.5 -68.5 18.5 -72 18
-61 -64 -56 -64 -62 -72 -75 -74 -68 -68
"""
SEAS = "47 45 53 46.5 52 41 54 37 49 37.5 50 41"
FACING = (-38, 14)      # where on it is straight above us, as near as makes no difference


def cloud(dice, w, h, power, low=1, high=9999, stretch=(1, 1)):
    """Noise that joins up with itself, rough or smooth, of mean 0 and spread 1."""
    fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0], np.fft.fftfreq(h, 1 / h) * stretch[1])
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def blur(a, sigma):
    """In pixels, and round the edges."""
    kx, ky = np.meshgrid(np.fft.fftfreq(a.shape[1]), np.fft.fftfreq(a.shape[0]))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-(kx ** 2 + ky ** 2) * 2 * (np.pi * sigma) ** 2)))


def keep(name, *bands):
    import bpy
    FOLDER.mkdir(parents=True, exist_ok=True)
    h, w = bands[0].shape
    im = bpy.data.images.new(name, w, h)
    flat = np.ones((h, w, 4), "f4")
    for i, band in enumerate(bands):
        flat[..., i] = np.clip(band, 0, 1)
    im.pixels.foreach_set(flat.ravel())
    im.filepath_raw, im.file_format = str(FOLDER / name), "JPEG"
    im.save()
    bpy.data.images.remove(im)


def bumps(height, k):
    dx, dy = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k, (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * k
    n = np.dstack([dx, dy, np.ones_like(dx)])
    n = n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
    return n[..., 0], n[..., 1], n[..., 2]


def grid(n):
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    return x, y


def strands(dice, n, count, long, bend, wide=1.0, lie=None):
    """Hairs, each a bent line drawn with a soft pen: long is in pixels, lie which way they all but lie. How much of one is there."""
    out = np.zeros((n, n))
    for _ in range(count):
        a = dice.uniform(0, 2 * np.pi) if lie is None else lie + dice.normal(0, .35)
        size = long * dice.uniform(.4, 1.5)
        steps = max(4, int(size * 1.5))
        turn = np.cumsum(np.full(steps, dice.normal(0, bend) / steps) + dice.normal(0, bend * .5 / steps ** .5, steps))
        px = dice.uniform(0, n) + np.cumsum(np.cos(a + turn)) * size / steps
        py = dice.uniform(0, n) + np.cumsum(np.sin(a + turn)) * size / steps
        weight = np.sin(np.linspace(0, np.pi, steps)) ** .4 * dice.uniform(.45, 1)
        ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
        fx, fy = px - ix, py - iy
        for ox, oy, q in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            np.maximum.at(out, ((iy + oy) % n, (ix + ox) % n), weight * q)
    return blur(out, wide * .5) if wide > 1 else out


def cotton():
    """Double gauze, washed often: fine threads, some of them thicker than others, and small puckers where the two cloths are caught together."""
    dice, n = np.random.default_rng(11), 512
    x, y = grid(n)
    threads = 128
    wander = cloud(dice, n, n, 1.6, 2, 14) * .0011, cloud(dice, n, n, 1.6, 2, 14) * .0011
    u, v = (x + wander[0]) * threads, (y + wander[1]) * threads
    fat = [1 + .30 * dice.standard_normal(threads) for _ in (0, 1)]
    warp = np.abs(np.sin(np.pi * u)) * fat[0][np.floor(u).astype(int) % threads]
    weft = np.abs(np.sin(np.pi * v)) * fat[1][np.floor(v).astype(int) % threads]
    over = (np.floor(u) + np.floor(v)) % 2
    weave = np.where(over > 0, warp * (.6 + .4 * weft), weft * (.6 + .4 * warp)) * (1 + .12 * cloud(dice, n, n, .5, 20))
    pucker = -np.abs(cloud(dice, n, n, 1.5, 7, 40)) + .35 * cloud(dice, n, n, 1.2, 9, 60)
    pucker = (pucker - pucker.mean()) / pucker.std()
    keep("cotton_c.jpg", *(.925 + .045 * (weave - weave.mean()) + .004 * pucker + .006 * cloud(dice, n, n, 1.0, 8),) * 3)
    keep("cotton_n.jpg", *bumps(.42 * weave + .50 * pucker, .55))


def fur():
    """Short strokes that all but agree which way they lie."""
    dice, n = np.random.default_rng(11), 512
    hair = np.zeros((n, n))
    for _ in range(5):
        way = cloud(dice, n, n, 2.2, 1, 5) * 3
        hair = np.maximum(hair, cloud(dice, n, n, .1, 30, 170, (1, .28)) * .5 + .12 * way)
    # Nothing broad left in it: on a rug, that is seen again at every repeat.
    hair = hair - blur(hair, 22)
    hair = (hair - hair.mean()) / hair.std()
    keep("fur_c.jpg", *(.88 + .055 * hair,) * 3)
    keep("fur_n.jpg", *bumps(hair, .42))


def wool():
    """Cotton wool, as it comes off the roll: soft tufts, and fine hairs lying over them every way."""
    dice, n = np.random.default_rng(23), 512
    tuft = cloud(dice, n, n, 1.4, 6, 60)
    hair = strands(dice, n, 2600, 46, 1.6) + .7 * strands(dice, n, 1500, 90, 2.2)
    height = tuft * .55 + hair * .8 + .10 * cloud(dice, n, n, .4, 40)
    keep("wool_c.jpg", *(np.clip(.95 + .006 * tuft + .035 * (hair - hair.mean()), 0, 1),) * 3)
    keep("wool_n.jpg", *bumps(blur(height, .7), .55))


def carved():
    """The floor: the same pile with overlapping scales shorn into it, a hand and a half across, so that it is something from
    standing height too. The pile lies over a little more towards the edge of each."""
    n = 1024
    tone, height = tufts(41)
    x, y = grid(n)
    many = 4                    # scales to a repeat
    big = .5 / many
    edge, slope, done = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n), bool)
    # Each row lies on the one above it, so the lowest that covers a place is what is seen there.
    for row in range(-1, many * 4 + 3):
        cx = (np.floor((x / big - row % 2) / 2) * 2 + 1 + row % 2) * big
        d = np.hypot(x - cx, y - row * big / 2) / big
        here = (d < 1) & (y > row * big / 2) & ~done
        lines = np.exp(-((d - .945) / .060) ** 2) + .45 * np.exp(-((d - .58) / .065) ** 2)
        edge, slope = np.where(here, lines, edge), np.where(here, d, slope)
        done |= here
    edge, slope = blur(edge, 3), blur(slope, 3)
    shade = tone * (1.040 - .050 * edge - .055 * slope ** 2)
    keep("carved_c.jpg", *(np.clip(shade, 0, 1),) * 3)
    keep("carved_n.jpg", *bumps(blur(height, 1.3) - 4.0 * edge + 1.2 * slope, .70))


def pile():
    tone, height = tufts(37)
    keep("pile_c.jpg", *(np.clip(tone, 0, 1),) * 3)
    keep("pile_n.jpg", *bumps(blur(height, 1.3), .70))


def tufts(seed):
    """A deep pile carpet: tufts of a finger's width, leaning a little together where feet have been, with nothing large
    in it, since anything large is seen again at every repeat. Its tone, and how high it stands."""
    dice, n = np.random.default_rng(seed), 1024
    count = 11000
    px, py = dice.uniform(0, n, count), dice.uniform(0, n, count)
    # A tuft to each place: the nearest of the points, done in cells.
    cell = 16
    where = {}
    for i, (a, b) in enumerate(zip(px, py)):
        where.setdefault((int(a // cell), int(b // cell)), []).append(i)
    y, x = np.mgrid[0:n, 0:n] + .5
    warp = 2.2 * cloud(dice, n, n, 1.2, 8, 90), 2.2 * cloud(dice, n, n, 1.2, 8, 90)
    x, y = x + warp[0], y + warp[1]
    best, nxt = np.full((n, n), 1e9), np.full((n, n), 1e9)
    who = np.zeros((n, n), int)
    cells = n // cell
    cx, cy = np.floor(x / cell).astype(int), np.floor(y / cell).astype(int)
    for (gx, gy), some in where.items():
        near = np.zeros((n, n), bool)
        rows = np.arange((gy - 1) * cell - 24, (gy + 2) * cell + 24) % n
        cols = np.arange((gx - 1) * cell - 24, (gx + 2) * cell + 24) % n
        block = np.ix_(rows, cols)
        for i in some:
            dx, dy = np.abs(x[block] - px[i]) % n, np.abs(y[block] - py[i]) % n
            d = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy))
            b0, n0 = best[block], nxt[block]
            closer = d < b0
            nxt[block] = np.where(closer, b0, np.minimum(n0, d))
            best[block] = np.where(closer, d, b0)
            w0 = who[block]
            who[block] = np.where(closer, i, w0)
    dome = np.clip((nxt - best) / 8, 0, 1)
    each = dice.normal(0, 1, count)[who]
    hair = cloud(dice, n, n, .2, 90, 330)
    height = dome * 1.2 + .12 * each + .12 * hair
    return .90 + .055 * dome + .008 * each + .012 * hair, height


def washi():
    """Kozo paper: thick and thin as the mould shook, with the long fibres left in it. Lit from behind, the fibres are what you see."""
    dice, n = np.random.default_rng(41), 1024
    formed = cloud(dice, n, n, 1.3, 7, 60)
    long_ = strands(dice, n, 520, 130, 2.0, 2.0)
    fine = strands(dice, n, 2600, 44, 1.6)
    knots = strands(dice, n, 60, 16, 1.0, 2.6)
    tooth = cloud(dice, n, n, .5, 60)
    long_, knots = long_ / long_.max(), knots / knots.max()
    tone = .925 + .005 * formed + .065 * long_ + .030 * fine + .008 * tooth
    # Warm where it is thick: a flake of the bark here and there.
    keep("washi_c.jpg", tone, tone * (1 - .012 * long_) - .10 * knots, tone * (1 - .030 * long_) - .16 * knots)
    height = .5 * formed + 1.5 * long_ + .5 * fine + .16 * tooth
    keep("washi_n.jpg", *bumps(blur(height, .8), .50))


def craters():
    """The moon from close to: seas that are a little darker, craters of every size with the small ones far the most, sharp
    young ones on top of worn old ones, and two so young that what they threw out still lies about them in rays."""
    dice, n = np.random.default_rng(5), 1024
    x, y = grid(n)
    seas = np.clip(.42 + .60 * cloud(dice, n, n, 1.9, 1.5, 60), 0, 1)
    seas = seas * seas * (3 - 2 * seas)
    height = .030 * cloud(dice, n, n, 1.9) + .010 * cloud(dice, n, n, .9, 40)
    bright = np.zeros((n, n))
    sizes = np.sort(np.minimum(.105, .0062 * (1 - dice.random(620)) ** (-1 / 1.75)))[::-1]
    for k, big in enumerate(sizes):
        cx, cy = dice.random(2)
        # Fewer on the seas, which are younger.
        if big < .05 and seas[int(cy * n) % n, int(cx * n) % n] > .6 and dice.random() < .65:
            continue
        reach = int(min(n // 2, big * n * 2.6)) + 2
        rows, cols = np.arange(int(cy * n) - reach, int(cy * n) + reach) % n, np.arange(int(cx * n) - reach, int(cx * n) + reach) % n
        block = np.ix_(rows, cols)
        dx, dy = (x[block] - cx + .5) % 1 - .5, (y[block] - cy + .5) % 1 - .5
        a = np.arctan2(dy, dx)
        worn = sum(q * np.sin(m * a + p) for m, q, p in zip((2, 3, 4, 5, 7), dice.normal(0, .022, 5), dice.uniform(0, 6.28, 5)))
        d = np.hypot(dx, dy) / (big * (1 + worn))
        age = dice.uniform(.25, 1) ** 1.5
        # A flat floor, a steep wall, a rim that stands up, and an apron that runs out. Large ones have a hill in the middle.
        floor = np.clip((d - .45) / .55, 0, 1)
        bowl = np.where(d < 1, -.62 + floor ** 2 * .92, .30 * np.exp(-((d - 1) / .30)))
        hill = .30 * np.exp(-(d / .15) ** 2) if big > .035 else 0
        # What was there before is gone from inside it.
        old, gone = height[block], np.exp(-(d / .95) ** 8) * age
        height[block] = old * (1 - .8 * gone) + big * 6.0 * age * (bowl + hill)
        bright[block] = bright[block] * (1 - .8 * gone) + age * (.022 * np.exp(-((d - 1.0) / .22) ** 2) - .030 * np.exp(-(d / .75) ** 6))
    for cx, cy, big in ((.27, .66, .022), (.76, .24, .016)):
        dx, dy = (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5
        d, a = np.hypot(dx, dy) / big, np.arctan2(dy, dx)
        spokes = sum(np.clip(np.cos(a - q) - (1 - .010 * w), 0, 1) / (.010 * w) * e for q, w, e in zip(dice.uniform(0, 6.28, 15), dice.uniform(.15, .8, 15), dice.uniform(.2, 1, 15)))
        bright += .055 * np.clip(spokes, 0, 1.2) * np.exp(-d / 6) * np.clip(d - .9, 0, 1) + .05 * np.exp(-(d / 1.6) ** 2)
    # The light on it from up and to the left, faintly, for a room that has light from everywhere.
    lie = blur(height, 1.0)
    slope = np.clip(((np.roll(lie, -1, 1) - np.roll(lie, 1, 1)) - (np.roll(lie, -1, 0) - np.roll(lie, 1, 0))) * 16, -1, 1)
    tone = .87 - .105 * seas + bright + .115 * slope + .010 * cloud(dice, n, n, .8, 20)
    tone = np.clip(tone, .35, 1)
    keep("craters_c.jpg", tone * (1 - .015 * seas), tone * (.965 - .045 * seas), tone * (.915 + .015 * seas))
    keep("craters_glow.jpg", *(np.clip(tone * 1.30 - .27, 0, 1),) * 3)
    keep("craters_n.jpg", *bumps(height, 2.6))


def globe():
    """All of the Earth, with the day on it as it is seen from the room: only one side of it is ever towards us."""
    dice = np.random.default_rng(19)
    w, h = 2048, 1024
    lat, lon = np.mgrid[0:h, 0:w]
    lon, lat = (lon + .5) / w * 360 - 180, (lat + .5) / h * 180 - 90
    ragged = [cloud(dice, w, h, 1.35, 6, 300) * .85 for _ in (0, 1)]
    X, Y = lon + ragged[0] / np.maximum(.3, np.cos(np.radians(lat))), lat + ragged[1] * .8

    def within(line):
        q = np.array([float(v) for v in line.split()]).reshape(-1, 2)
        inside = np.zeros((h, w), bool)
        for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
            if y0 != y1:
                inside ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
        return inside

    land = np.zeros((h, w), bool)
    for line in LAND.strip().splitlines():
        land |= within(line)
    land &= ~within(SEAS)
    land |= Y < -71 + 3 * np.sin(np.radians(lon * 2 + 40)) + 2 * np.sin(np.radians(lon * 5))
    # How near the shore, for shallow water: the land, blurred.
    kx, ky = np.meshgrid(np.fft.fftfreq(w), np.fft.fftfreq(h))
    near = np.real(np.fft.ifft2(np.fft.fft2(land.astype(float)) * np.exp(-(kx ** 2 + ky ** 2) * 2 * (np.pi * 7) ** 2)))
    patch = cloud(dice, w, h, 1.5, 4, 200)
    blob = lambda x0, y0, rx, ry: np.exp(-(((lon - x0) / rx) ** 2 + ((lat - y0) / ry) ** 2) ** 1.5)
    dry = np.clip(sum(blob(*b) for b in ((8, 23, 27, 9.5), (30, 22, 12, 9), (46, 24, 13, 9), (60, 33, 14, 7), (72, 42, 18, 6), (100, 42, 17, 6), (84, 38, 10, 5), (71, 27, 5, 5), (132, -25, 17, 8), (-110, 33, 9, 9),
                                         (-68, -43, 5, 9), (21, -24, 9, 7), (-70, -22, 3, 7), (47, 6, 5, 6))) + .10 * patch, 0, 1)
    lush = np.clip(1.15 - np.abs(lat + 1) / 17, 0, 1)
    cold = np.clip((np.abs(lat) - 47) / 14, 0, 1)
    c = lambda q: np.array(q, "f4")
    lerp = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
    ground = np.broadcast_to(c((.37, .50, .27)), (h, w, 3))
    ground = lerp(ground, c((.15, .39, .20)), lush)
    ground = lerp(ground, c((.29, .43, .30)), cold)
    ground = lerp(ground, c((.90, .77, .52)), dry * 1.15)
    ground = lerp(ground, c((.72, .62, .46)), np.clip(blob(88, 33, 13, 5) + blob(-70, -18, 4, 16) + .5 * blob(-112, 43, 7, 12), 0, 1) * .7)
    ground = ground * (1 + .05 * patch[..., None])
    ice = np.clip((np.abs(lat) - 70 + 2.5 * patch) / 5, 0, 1)
    ice = np.maximum(ice, np.clip(blob(-42, 73, 17, 11) * 2.2 - .5, 0, 1))
    ground = lerp(ground, c((.96, .97, 1.0)), ice)
    sea = lerp(np.broadcast_to(c((.055, .20, .50)), (h, w, 3)), c((.17, .46, .66)), np.clip(near * 2.0, 0, 1) ** 1.8)
    sea = sea * (1 + .05 * cloud(dice, w, h, 1.9, 2, 60)[..., None])
    sea = lerp(sea, c((.90, .95, 1.0)), np.clip((lat - 80 + 3 * patch) / 4, 0, 1))
    globe = np.where(land[..., None], ground, sea)
    # Weather: a belt of it at the equator, clear air either side of that, and beyond, storms that wind it up into commas.
    stir = cloud(dice, w, h, 2.6, 3, 26)
    flow_x, flow_y = np.gradient(stir, axis=0) * 260, -np.gradient(stir, axis=1) * 260
    belt = 1.05 * np.exp(-((lat - 5) / 6) ** 2) + .85 * np.exp(-((np.abs(lat) - 54) / 15) ** 2) - .95 * np.exp(-((np.abs(lat) - 22) / 10) ** 2)
    arms = np.zeros((h, w))
    for x0, y0, wide in ((-46, 47, 13), (-22, 60, 11), (-78, 40, 9), (-12, -46, 14), (-42, -55, 12), (18, -52, 13), (-85, -48, 13), (-57, 24, 5.5), (20, 56, 9), (150, 45, 13), (100, -48, 13)):
        dx, dy = ((lon - x0 + 180) % 360 - 180) * np.cos(np.radians(y0)), lat - y0
        far, turn = np.hypot(dx, dy) / wide, np.arctan2(dy, dx) * np.sign(y0)
        spin = np.exp(-far * 1.1) * wide * 1.6 * -np.sign(y0)
        flow_x, flow_y = flow_x + dy / wide * spin * .20, flow_y - dx / wide * spin * .20
        # One long arm that trails towards the equator, and a clear slot inside it.
        wound = np.cos(turn + 2.5 * np.log(far + .22) + 1.2)
        arms += np.exp(-(far / 1.15) ** 2) * (1.9 * np.clip(wound, -.6, 1) ** 1 + .3) + .8 * np.exp(-(far / .16) ** 2)
    air = cloud(dice, w, h, 1.30, 3, 500, (1, 1.5)) + .9 * belt + arms
    jj, ii = np.mgrid[0:h, 0:w].astype(float)
    for _ in range(14):
        x, y = (ii - flow_x) % w, np.clip(jj - flow_y, 0, h - 1.001)
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - x0, y - y0
        x1 = (x0 + 1) % w
        x0 %= w
        air = (air[y0, x0] * (1 - fx) + air[y0, x1] * fx) * (1 - fy) + (air[y0 + 1, x0] * (1 - fx) + air[y0 + 1, x1] * fx) * fy
    air += .22 * cloud(dice, w, h, .9, 40, 500)
    cover = np.clip((air - .62) * .62, 0, 1)
    cover = cover * cover * (3 - 2 * cover) * np.clip(.90 + .10 * cloud(dice, w, h, 1.2, 12, 300), .5, 1)
    globe = globe * (1 - .22 * np.roll(cover, (-3, 4), (0, 1)))[..., None]
    globe = lerp(globe, c((1, 1, 1)), cover * .93)
    # Lit from the left and above; night comes round the other side, a little blue.
    lo, la = np.radians(lon - FACING[0]), np.radians(lat)
    mid = np.radians(FACING[1])
    east, north = np.cos(la) * np.sin(lo), np.sin(la) * np.cos(mid) - np.cos(la) * np.cos(lo) * np.sin(mid)
    toward = np.sin(la) * np.sin(mid) + np.cos(la) * np.cos(lo) * np.cos(mid)
    sun = Vector((-.62, .34, .71)).normalized()
    day = np.clip((east * sun.x + north * sun.y + toward * sun.z) * 1.9 + .22, 0, 1)
    dusk = np.exp(-((day - .30) / .20) ** 2)[..., None] * c((.10, .03, .02))
    globe = globe * (day ** .8)[..., None] + c((.030, .034, .075)) + dusk
    # The air, seen edge on.
    edge = np.clip(1 - np.maximum(toward, 0), 0, 1) ** 3.2
    globe = lerp(globe, c((.62, .82, 1.0)) * (day ** .7)[..., None] + c((.03, .04, .09)), edge * .85)
    keep("globe_big_x.jpg", globe[..., 0], globe[..., 1], globe[..., 2])


def fan():
    """What is painted on the paper fan: a rabbit on a cloud, with a violet moon behind it. The ribs show through the paper. A corner that
    the paper does not reach has the cane in it. The picture is 27 cm across, and begins 11 cm above the foot of the fan."""
    dice, n = np.random.default_rng(5), 1024
    u, v = grid(n)
    x, y, px = (u - .5) * .27, .11 + v * .27, .27 / n
    hue = lambda h: np.array([(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)])
    lay = lambda under, d, c: under + (c - under) * np.clip(.5 - d / (1.4 * px), 0, 1)[..., None]
    egg = lambda cx, cy, rx, ry, turn=0: (lambda a, b: (np.hypot(a / rx, b / ry) - 1) * min(rx, ry))(*(lambda q, w, t: (q * np.cos(t) + w * np.sin(t), -q * np.sin(t) + w * np.cos(t)))(x - cx, y - cy, np.radians(turn)))
    far = np.clip(np.hypot(x / .125, (y - .25) / .115), 0, 1.2)[..., None]
    out = hue("#fff0f5") + (hue("#ffc3d8") - hue("#fff0f5")) * far ** 2.2
    for sx, sy, size in ((-.082, .286, .0062), (-.064, .318, .0042), (-.093, .250, .0040), (.088, .300, .0058), (.097, .262, .0038), (.066, .334, .0044), (-.028, .345, .0050), (.030, .349, .0034), (-.072, .232, .0032)):
        a, q = np.arctan2(x - sx, y - sy), np.hypot(x - sx, y - sy)
        out = lay(out, q - size * (.72 + .28 * np.cos(5 * a)), hue("#f0b75c"))
    moon = np.hypot(x - .006, y - .272)
    out = lay(out, np.abs(moon - .0655) - .0006, hue("#e8b25e"))
    wash = np.clip((y - .21) / .12 + .10 * cloud(dice, n, n, 2.0, 2, 30), 0, 1)[..., None]
    out = lay(out, moon - .060, hue("#a78cf0") + (hue("#7b60cc") - hue("#a78cf0")) * wash)
    for cx, cy, q in ((-.026, .298, .0085), (.034, .306, .0060), (.040, .262, .0100), (-.012, .318, .0045)):
        out = lay(out, np.hypot(x - cx, y - cy) - q, out * .93 + .02)
    # The rabbit, sitting sideways and looking up.
    fur, shade = hue("#fffafc"), hue("#e3cdf0")
    out = lay(out, egg(.0215, .2885, .0050, .0185, 14), shade)
    out = lay(out, egg(-.0225, .2190, .0075, .0070), fur)
    body = np.minimum.reduce([egg(-.004, .2290, .0200, .0205, 12), egg(.0075, .2360, .0130, .0190, -18), egg(.0135, .2130, .0110, .0048), egg(-.0030, .2115, .0160, .0052), egg(.0170, .2620, .0148, .0125, -8), egg(.0265, .2590, .0070, .0062), egg(.0105, .2880, .0052, .0190, 10)])
    out = lay(out, body, fur + (shade - fur) * np.clip((.245 - y) / .05, 0, .55)[..., None])
    out = lay(out, egg(.0105, .2885, .0025, .0140, 10), hue("#ff9dbb"))
    haunch = np.hypot((x + .0060), (y - .2240)) - .0135
    out = lay(out, np.where((x + .006 > -.004) & (y > .216), np.abs(haunch) - .00055, 1), hue("#c3a5dc"))
    out = lay(out, egg(.0225, .2645, .0021, .0025), hue("#2c2236"))
    out = lay(out, np.hypot(x - .0231, y - .2653) - .0007, hue("#ffffff"))
    out = lay(out, egg(.0205, .2580, .0034, .0024), hue("#ffb3cb"))
    out = lay(out, egg(.0330, .2605, .0014, .0011), hue("#ff7fa6"))
    # Clouds in front, each a heap of rounds with a line inside its edge.
    for heap, top in (([(-.090, .196, .022), (-.062, .200, .019), (-.040, .190, .018), (.050, .198, .020), (.078, .206, .024), (.104, .200, .020), (.028, .188, .014)], "#e9dcfb"),
                      ([(-.072, .176, .021), (-.044, .184, .020), (-.016, .186, .021), (.012, .184, .020), (.040, .180, .021), (.066, .178, .019), (-.095, .170, .018), (.090, .176, .018), (0, .160, .030)], "#fffdfe")):
        d = np.minimum.reduce([np.hypot(x - a, y - b) - q for a, b, q in heap])
        d = np.minimum(d, np.maximum(y - .180, np.abs(x) - .11))
        c = hue(top) + (hue("#ffbfd6") - hue(top)) * np.clip((.196 - y) / .055, 0, .8)[..., None]
        out = lay(out, d, hue("#d98ab8"))
        out = lay(out, d + .0008, c)
        for a, b, q in heap[::2]:  # a curl in every other one
            t = np.arctan2(y - b, x - a)
            out = lay(out, np.where((t > .3) & (t < 2.7), np.abs(np.hypot(x - a, y - b) - q * .62) - .0004, 1), hue("#e3a3c8"))
    way, long = np.arctan2(x, y - .10), np.hypot(x, y - .10)
    off = (way / .045 - np.round(way / .045)) * .045 * long
    rib = 1 - .115 * np.exp(-(off / .00062) ** 2) + .05 * np.exp(-((off - .0011) / .0006) ** 2)
    out = out * (rib * (1 + .010 * cloud(dice, n, n, .8, 20, 400)))[..., None]
    cane = hue("#e6c58c") * (1 + .055 * cloud(dice, n, n, 1.0, 8, 300, (1, 14)) + .03 * np.sin(u * 900))[..., None]
    out = np.where(((u < .13) & (v < .13))[..., None], cane, out)
    keep("fan_x.jpg", out[..., 0], out[..., 1], out[..., 2])


MAKES = dict(cotton="cotton_c.jpg", fur="fur_c.jpg", wool="wool_c.jpg", pile="pile_c.jpg", carved="carved_c.jpg", washi="washi_c.jpg", craters="craters_c.jpg", globe="globe_big_x.jpg", fan="fan_x.jpg")

if __name__ == "__main__":
    asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [k for k, f in MAKES.items() if not (FOLDER / f).exists()]
    for name in asked:
        globals()[name]()
        print("[textures]", name)
