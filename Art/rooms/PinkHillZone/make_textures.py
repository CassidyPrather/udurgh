"""The wool that Pink Hill Zone is made of. All of it is worked out here.

    strand_c, _n     yarn of three plies laid side by side, along v: balls, bark, whatever is wound. Repeats
    knit_c, _n       stocking stitch, 12 stitches wide and 16 rows high. Repeats
    woven_c, _n      tapestry: weft beaten down so hard that the warp only shows as ribs. 24 ribs, 60 picks. Repeats
    cord_c, _n       rope of three strands, unrolled: u goes round it and v along it. Repeats
    pile_c, _n       the ends of cut yarn, seen from above, as on a pompon. Repeats
    hill_big, _n     rows of big crocheted stitches, in the colours of the hills. Repeats
    strings_cut      leaves that are string: a fan, a tassel, a sprig, and a fuller fan, on nothing

Grey ones take their colour from what wears them. Each is as light on the whole as it was when the colours were chosen.

    "Blender 5.0/blender.exe" -b --factory-startup -P Art/rooms/PinkHillZone/make_textures.py -- [any of the names]
"""
import math
import pathlib
import sys

import bpy
import numpy as np

ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = pathlib.Path(__file__).resolve().parents[3] / "Assets/Udurgh/Rooms/PinkHillZone/Textures"
TAU = 2 * math.pi
F = np.float32
wanted = lambda name: not ONLY or name in ONLY
linear = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)


def across(n):
    line = ((np.arange(n) + .5) / n).astype(F)
    return np.meshgrid(line, line)


def half(a):
    n = a.shape[0] // 2
    return a.reshape(n, 2, n, 2, *a.shape[2:]).mean((1, 3))


def keep(name, colour, alpha=None):
    """colour[v][u], v upwards, 0 to 1."""
    h, w = colour.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    whole = np.dstack([colour, np.ones((h, w)) if alpha is None else alpha]).clip(0, 1).astype(F)
    image.pixels.foreach_set(whole.ravel())
    image.filepath_raw = str(OUT / name)
    image.file_format = "PNG" if name.endswith("png") else "JPEG"
    image.save(quality=91)
    bpy.data.images.remove(image)
    print("[textures]", name, "mean", np.round(linear(whole[..., :3]).mean((0, 1)), 4))


def keep_relief(name, height, k):
    dx, dy = np.roll(height, -1, 1) - np.roll(height, 1, 1), np.roll(height, -1, 0) - np.roll(height, 1, 0)
    n = np.dstack([-dx * k, -dy * k, np.ones_like(height)])
    keep(name, n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5)


def levelled(tone, mean):
    """As light as it is meant to be on the whole."""
    k = 1.0
    for _ in range(12):
        k *= (mean / linear(np.clip(tone * k, 0, 1)).mean()) ** (1 / 2.2)
    return tone * k


# ---------------------------------------------------------------- fibres
def cloud(seed, long, low, high, power=1.0, n=1024):
    """Noise that repeats, drawn out along v long times."""
    fx, fy = np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n))
    far = np.maximum(np.hypot(fx, fy * long), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n))) * far ** -power * (far >= low) * (far <= high)))
    return ((out - out.mean()) / out.std()).astype(F)


HAIR, SLOW = cloud(1, 14, 14, 150, .4), cloud(2, 1, 1, 9, 1.2)


def look_up(noise, u, v):
    n = noise.shape[0]
    x, y = (u % 1) * n, (v % 1) * n
    i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    a, b = x - i, y - j
    i0, j0, i1, j1 = i % n, j % n, (i + 1) % n, (j + 1) % n
    return (noise[j0, i0] * (1 - a) + noise[j0, i1] * a) * (1 - b) + (noise[j1, i0] * (1 - a) + noise[j1, i1] * a) * b


def spun(b, s, plies=3, deep=.30, seed=0.0, mark=.30):
    """A yarn: b across it, -1 to 1, s along it, one for each time its plies go round. mark: how dark
    it is between two plies; much, and yarn beside yarn looks like the scales of a snake. Gives how high it stands and how light it is."""
    round_ = np.sqrt(np.clip(1 - b * b, 0, 1))
    phase = plies * (np.arcsin(np.clip(b, -1, 1)) / TAU + s)
    t = 2 * (phase % 1) - 1
    ply = np.sqrt(np.clip(1 - t * t, 0, 1))
    hair = look_up(HAIR, phase * .5 + seed, s + seed * 1.7)
    high = round_ * (1 - deep + deep * ply) + .022 * hair * round_
    light = (.44 + .56 * round_ ** 1.3) * (1 - mark + mark * ply ** .8) * (1 + .085 * hair)
    return high, light


def strays(n, many, long, seed, way=None, spread=.7, thick=1.0):
    """Fibres that came out of the yarn and lie across everything: how much of one there is at each place."""
    dice, out = np.random.default_rng(seed), np.zeros((n, n), F)
    x, y = dice.uniform(0, n, many), dice.uniform(0, n, many)
    a = dice.uniform(0, TAU, many) if way is None else way + dice.normal(0, spread, many) + np.pi * dice.integers(0, 2, many)
    bend, turn = dice.normal(0, 1.4, many), dice.normal(0, 1.8, many)
    ln, strong = long * dice.uniform(.35, 1.2, many) * n, dice.uniform(.35, 1, many)
    steps = int(long * n * 1.2 / .8) + 2
    for k in range(steps):
        t = k / steps
        way_ = a + bend * t + turn * t * t
        x, y = x + np.cos(way_) * ln / steps, y + np.sin(way_) * ln / steps
        weight = strong * min(1, 6 * (1 - t), 6 * t + .2) * (ln / steps) * thick
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        for di, wx in ((0, 1 - (x - i)), (1, x - i)):
            for dj, wy in ((0, 1 - (y - j)), (1, y - j)):
                np.add.at(out, ((j + dj) % n, (i + di) % n), (weight * wx * wy).astype(F))
    return np.clip(out, 0, 1)


def fuzzy(tone, high, hairs, light=.30, lift=.10):
    """Those fibres, over a tone: they catch the light, and a groove with some across it is not black."""
    return tone + (np.maximum(tone * 1.12, .62) - tone) * hairs * light * 2, high + lift * hairs


# ---------------------------------------------------------------- what is made of them
def draw_strand():
    n, many = 2048, 26
    u, v = across(n)
    w = u + .005 * np.sin(TAU * (v + 3 * u)) + .0025 * np.sin(TAU * (3 * v + 5 * u))
    which = np.floor(w * many).astype(int) % many
    b = 2 * ((w * many) % 1) - 1
    dice = np.random.default_rng(3)
    tint, off = dice.uniform(.84, 1.0, many).astype(F)[which], dice.uniform(0, 1, many).astype(F)[which]
    high, light = spun(b * .97, v * 7 + off, 3, .20, off, .17)
    tone = light * (.80 + .20 * np.sqrt(np.clip(1 - b * b, 0, 1)) ** .5) * tint * (1 + .05 * look_up(SLOW, u, v))
    tone, high = fuzzy(tone, high, strays(n, 5200, .075, 11, math.pi / 2, .55, 1.3))
    keep("strand_c.jpg", np.dstack([levelled(half(tone), .44)] * 3))
    keep_relief("strand_n.jpg", half(high), 5)


def draw_knit():
    n = 2048
    u, v = across(n)
    x, y = u * 12, v * 16
    s, side = np.abs(x % 1 - .5), np.where(x % 1 > .5, 1, -1)
    high, tone = np.full((n, n), .04, F), np.full((n, n), .42, F)
    lean = math.radians(24)
    dice = np.random.default_rng(4)
    shade, off = dice.uniform(.93, 1.05, (16, 24)).astype(F), dice.uniform(0, 1, (16, 24)).astype(F)
    for dy in (-1, 0, 1):
        px, py = s - .25, (y % 1) - .5 - dy
        a, b = px * math.sin(lean) + py * math.cos(lean), px * math.cos(lean) - py * math.sin(lean)
        row, col = (np.floor(y).astype(int) + dy) % 16, (np.floor(x).astype(int) * 2 + (side > 0)) % 24
        # A leg of a stitch is thickest a little above its middle, and goes in under the one above.
        wide = .262 * np.sqrt(np.clip(1 - (a / .78) ** 2, 0, 1)) + 1e-4
        lift, light = spun(np.clip(b / wide, -1, 1), a * .82 + off[row, col], 3, .18, off[row, col], .13)
        end = np.sqrt(np.clip(1 - (a / .78) ** 2, 0, 1))
        lift = lift * end ** .6 * .92 - a * .13
        here = (np.abs(b) < wide) & (np.abs(a) < .78) & (lift > high)
        high[here], tone[here] = lift[here], (light * (.70 + .30 * end) * shade[row, col])[here]
    # Between one column and the next it is darkest, or nobody could tell which two legs belong together.
    tone = tone * (1 - .26 * np.exp(-((.5 - s) / .075) ** 2))
    tone, high = fuzzy(tone, high, strays(n, 5200, .06, 12, math.pi / 2, .8, 1.2), .34)
    keep("knit_c.jpg", np.dstack([levelled(half(tone), .50)] * 3))
    keep_relief("knit_n.jpg", half(high), 4)


def draw_woven():
    n, ribs, picks = 2048, 24, 60
    u, v = across(n)
    x, y = u * ribs, v * picks + .10 * np.sin(TAU * (u * 2 + v)) + .07 * np.sin(TAU * (u * 5 - v * 2))
    high, tone = np.zeros((n, n), F), np.full((n, n), .3, F)
    dice = np.random.default_rng(6)
    shade, off = dice.uniform(.84, 1.06, picks).astype(F), dice.uniform(0, 1, (picks, ribs)).astype(F)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            i, j = np.floor(x).astype(int) + di, np.floor(y).astype(int) + dj
            over = (i + j) % 2 == 0      # and under the next
            a, b = x - i - .5, (y - j - .5) / (1.02 - .16 * np.abs(x - i - .5))
            lift, light = spun(np.clip(b, -1, 1), a * .42 + off[j % picks, i % ribs], 2, .12, off[j % picks, i % ribs], .12)
            bump = np.cos(np.clip(a / 1.04, -1, 1) * math.pi / 2)
            lift = lift * (.35 + .25 * bump) + .62 * bump
            here = over & (np.abs(a) < 1.04) & (np.abs(b) < 1) & (lift > high)
            high[here], tone[here] = lift[here], (light * (.56 + .44 * bump ** .7) * shade[j % picks])[here]
    tone = tone * (1 + .05 * look_up(SLOW, u, v))
    tone, high = fuzzy(tone, high, strays(n, 4600, .05, 13, 0, .8, 1.1), .28, .06)
    keep("woven_c.jpg", np.dstack([levelled(half(tone), .46)] * 3))
    keep_relief("woven_n.jpg", half(high), 4)


def draw_cord():
    n = 1024
    u, v = across(n)
    b = 2 * ((3 * (v - u)) % 1) - 1
    strand = np.sqrt(np.clip(1 - b * b, 0, 1))
    # In rope the yarns of a strand lie along the rope, not along the strand.
    yarn = 18 * u + 1 * v + .10 * np.sin(TAU * (v * 2 + u))
    c = 2 * (yarn % 1) - 1
    thread = np.sqrt(np.clip(1 - c * c, 0, 1))
    tint = np.random.default_rng(9).uniform(.90, 1.04, 18).astype(F)[np.floor(yarn).astype(int) % 18]
    hair = look_up(HAIR, u * 3 + v, v * 2)
    high = strand * (.80 + .20 * thread) + .012 * hair
    tone = (.36 + .64 * strand ** 1.35) * (.72 + .28 * thread ** .7) * tint * (1 + .08 * hair)
    tone, high = fuzzy(tone, high, strays(n, 1100, .11, 14, math.pi / 2, .6, 1.1), .30, .08)
    keep("cord_c.jpg", np.dstack([levelled(half(tone), .52)] * 3))
    keep_relief("cord_n.jpg", half(high), 5)


def draw_pile():
    n, many = 2048, 44
    u, v = across(n)
    x, y = u * many, v * many
    dice = np.random.default_rng(21)
    jx, jy, shade, off = (dice.uniform(0, 1, (many, many)).astype(F) for _ in range(4))
    best, tone = np.full((n, n), -9, F), np.full((n, n), .30, F)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            i, j = np.floor(x).astype(int) + di, np.floor(y).astype(int) + dj
            at = (j % many, i % many)
            dx, dy = x - i - .1 - .8 * jx[at], y - j - .1 - .8 * jy[at]
            d = np.hypot(dx, dy)
            turn = np.arctan2(dy, dx)
            edge = .74 + .07 * np.sin(turn * 7 + off[at] * 40) + .05 * np.sin(turn * 13 + off[at] * 90)
            top = np.sqrt(np.clip(1 - (d / edge) ** 2, 0, 1))
            lift = top * .7 + .5 * shade[at]
            here = (d < edge) & (lift > best)
            # An end that was cut: three plies, each a tuft of fibres that has come open.
            ends = .5 + .5 * np.cos(turn * 3 + off[at] * TAU) * np.clip(d * 3, 0, 1)
            grain = look_up(HAIR, turn / TAU * .5 + off[at], d * .12 + jx[at])
            best[here], tone[here] = lift[here], ((.42 + .58 * top) * (.86 + .14 * ends) * (.74 + .32 * shade[at]) * (1 + .06 * grain))[here]
    tone, high = fuzzy(tone, np.maximum(best, 0), strays(n, 3600, .035, 15, None, .8, 1.2), .34)
    keep("pile_c.jpg", np.dstack([levelled(half(tone), .44)] * 3))
    keep_relief("pile_n.jpg", half(high), 3.5)


def draw_hill():
    """Rows of big crocheted stitches, in rose, blush, wine and gold."""
    n, rows, cols = 4096, 32, 40
    bands = "d9849c d9849c cf6f8d e3a5b4 e3a5b4 e9bcc4 b4506f 8a3355 d9849c c9a45e d9849c e3a5b4 cf6f8d b4506f 6a3f66 cf6f8d".split()
    paint = np.array([[int(b[i:i + 2], 16) / 255 for i in (0, 2, 4)] for b in bands], F)
    shade = np.random.default_rng(5).uniform(.87, 1.09, (rows, cols)).astype(F)
    off = np.random.default_rng(7).uniform(0, 1, (rows, cols)).astype(F)
    u, v = across(n)
    ragged = .030 * look_up(HAIR, u * 9, v * 9) + .025 * look_up(SLOW, u * 6, v * 6)      # wool has no clean edge
    x, y = u * cols, v * rows
    colour = np.broadcast_to(np.array([.36, .15, .22], F), (n, n, 3)).copy()
    height = np.full((n, n), .1, F)
    for dr in (-1, 0, 1, 2, -2):
        row = np.floor(y) + dr
        inside = (row % rows).astype(int)
        for dc in (-1, 0, 1):
            shift = .5 * (inside % 2)
            col = np.floor(x - shift) + dc
            cx = col + shift + .5
            cy = row + .5 + .55 * np.sin(cx / cols * TAU * 2 + inside * TAU / rows * 2)
            slant = np.where(inside % 2, .28, -.28)
            a = (x - cx) / .60
            b = (y - cy - slant * a) / .56
            d = a * a + b * b
            at = (inside, (col % cols).astype(int))
            top = np.sqrt(np.clip(1 - d, 0, 1)) * .8 + .2
            # Plies turning about each other, and the fibres in them.
            across_ = np.clip(b / np.sqrt(np.clip(1 - a * a, .04, 1)), -1, 1)
            _, light = spun(across_ * .92, a * .50 + off[at], 4, .30, off[at])
            phase = 4 * (np.arcsin(across_ * .92) / TAU + a * .50 + off[at])
            ply = np.sqrt(np.clip(1 - (2 * (phase % 1) - 1) ** 2, 0, 1))
            hair = look_up(HAIR, phase * .5 + off[at], a * .4 + off[at])
            lift = top * (.76 + .24 * ply) + .012 * hair
            here = (d + ragged < 1) & (lift > height)
            c = paint[(inside // 2) % len(bands)] * shade[at][..., None]
            colour[here] = (c * ((.60 + .44 * top) * (.50 + .56 * light) * (1 + .05 * hair))[..., None])[here]
            height[here] = lift[here]
    hairs = strays(n, 26000, .011, 16, None, .9, 1.4)[..., None]
    # Each has the colour of the wool about it, made lighter.
    colour, height = half(colour + (np.maximum(colour * 1.16, np.array([.70, .42, .48], F) * .85) - colour) * hairs * .55), half(height + .07 * hairs[..., 0])
    for k, mean in enumerate((.3975, .1508, .1945)):
        colour[..., k] = levelled(colour[..., k], mean)
    keep("hill_big.jpg", colour)
    keep_relief("hill_big_n.jpg", half(height), 3.2)


def draw_strings():
    n, cell = 1024, 512
    alpha, tone = np.zeros((n, n)), np.full((n, n), .8)
    dice = np.random.default_rng(8)

    def string(ox, oy, points, w0, w1):
        a, b, c = np.array(points, float)
        steps, shade = 260, dice.uniform(.70, 1)
        t = np.linspace(0, 1, steps)
        line = ((1 - t) ** 2)[:, None] * a + (2 * t * (1 - t))[:, None] * b + (t ** 2)[:, None] * c
        for i, (x, y) in enumerate(line):
            # It frays where it was cut.
            w = (w0 + (w1 - w0) * t[i]) * (1 + .35 * max(0, (t[i] - .93) / .07))
            px, py, k = x * cell, y * cell, int(w) + 2
            x0, x1, y0, y1 = int(max(2, px - k)), int(min(cell - 2, px + k + 1)), int(max(0, py - k)), int(min(cell - 2, py + k + 1))
            if x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5 - px, np.arange(y0, y1) + .5 - py)
            d = np.sqrt(gx * gx + gy * gy)
            cover = np.clip(w - d + .5, 0, 1)
            block = (slice(oy + y0, oy + y1), slice(ox + x0, ox + x1))
            # Two plies, that go round each other.
            twist = .84 + .16 * np.sin(i * .62 + gx / w * 1.5)
            tone[block] = np.where(cover > .3, shade * twist * (1 - .38 * np.clip(d / w, 0, 1) ** 2) * (.66 + .34 * t[i]), tone[block])
            alpha[block] = np.maximum(alpha[block], cover)

    def fan(ox, oy, many, wide):
        for i in dice.permutation(many):
            a = (i / (many - 1) - .5) * wide + dice.uniform(-.05, .05)
            curl = dice.normal(0, .16)
            ln = min(dice.uniform(.66, .97) * (1 - .15 * abs(a)), .475 / max(.01, abs(math.sin(a + curl))))      # or the edge of the cell cuts it
            string(ox, oy, [(.5, 0), (.5 + math.sin(a) * ln * .55, ln * .55 * math.cos(a)), (.5 + math.sin(a + curl) * ln * .98, math.cos(a + curl) * ln)], 7.5, 4.6)
    fan(0, cell, 34, 1.80)
    fan(cell, 0, 44, 2.15)
    for i in range(21):
        x = .5 + (i - 10) * .037
        string(cell, cell, [(.5 + (i - 10) * .010, 0), (x, .3), (x + dice.normal(0, .035), dice.uniform(.72, .97))], 7, 5)
    string(0, 0, [(.5, 0), (.51, .5), (.5, .97)], 8, 4)
    for i in range(30):
        y, s = .06 + i * .028, 1 if i % 2 else -1
        ln = (.44 * (1 - y) ** .6 + .04) * dice.uniform(.85, 1.05)
        string(0, 0, [(.5, y), (.5 + s * ln * .6, y + .03), (.5 + s * ln, y + dice.uniform(.09, .18))], 6, 4.2)
    keep("strings_cut.png", np.dstack([tone] * 3), alpha)


for name, draw in (("strand", draw_strand), ("knit", draw_knit), ("woven", draw_woven), ("cord", draw_cord), ("pile", draw_pile), ("hill", draw_hill), ("strings", draw_strings)):
    if wanted(name):
        draw()
