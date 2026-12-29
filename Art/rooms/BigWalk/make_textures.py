"""What the big walk wears, beside what Art/lib/make_bush.py draws. All of it is modelled or worked out, none of it photographed.

    trees_cut.png    a gum's foliage, hanging | the same, another      a tree fern's frond, bracken | crowns from far off, two of them
    heath_cut.png    coast tea-tree | coast wattle                     coast banksia | spinifex
    under_cut.png    a grass tree's leaves | the inside of a bush      flower and old cone of a banksia, a strip of bark | leaves that fell
    tide_cut.png     what the tide left, twice, and leaves in a drift  pigface | sticks and bark
    crust_cut.png    a crack in granite, which repeats across
    swash_cut.png    the edge of the sea / the front of a wave: both repeat across
    wave_c, _n       the water of a wave, from the foot of it up over the lip and down its back
    feet_cut, _n     somebody's bare feet, going up
    rock_big, sand_big, litter_big, hill_big and their _n; gumskin_c, _n: all repeat
    rock_crust_big, rock_rings_big and their _n: rock_big again, to the grain, with orange lichen on it. The crust goes round and round
    silver_c, _n     driftwood, which repeats on the left three quarters | the end of a log, lower right

    "Blender 5.0/blender.exe" -b --factory-startup -P Art/rooms/BigWalk/make_textures.py -- [any of the names]"""
import math
import pathlib
import random
import sys

ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.argv = [sys.argv[0], "--", "nothing"]                        # its tools, and none of its pictures
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "lib"))
import numpy as np
import make_bush as mb
from make_bush import Heap, Vector, along, bent, blend, bumps, cloud, crystals, encode, linear, obovate, save, shoot, sickly, smooth, spread

TAU = math.tau
wanted = lambda name: not ONLY or name in ONLY
mb.dice = np.random.default_rng(1770)
dice = mb.dice


def sheet(name, cells, size=1024):
    out = np.zeros((size, size, 4))
    for heap, box, (x, y, w, h) in cells:
        out[y:y + h, x:x + w] = spread(shoot(heap, box, w, h))
    save(name, out)


# -- foliage ---------------------------------------------------------------------------------------------------------------
def hanging(seed, flat=.0, many=15):
    """A gum's leaves, a metre and a half of them: the twigs go up and out and everything on them hangs straight down."""
    h, rng = Heap(seed), random.Random(seed)
    root = Vector((.5 + .01 * flat, .27 - .04 * flat, -.1))
    fork = Vector((.5, .34 - .04 * flat, -.05))
    h.rod([root, root.lerp(fork, .5) + Vector((.012, 0, 0)), fork], [.013, .011, .009], "#a08a78", tip="#96705c")
    ends = []
    for k in range(many):
        a = math.radians(-12 + 204 * (k + .5) / many) + rng.uniform(-.10, .10)
        long = (.47 + .04 * abs(math.cos(a)) * (1 + flat) - .10 * flat) * rng.uniform(.62, 1.04)
        t = bent(fork + Vector((0, 0, rng.uniform(-.1, .1))), a, long, (.5 if math.cos(a) < 0 else -.5) * rng.uniform(.2, 1.4), lift=rng.uniform(-.3, .4))
        h.rod(t, [.0062, .0055, .005, .0044, .0038, .003, .0024], "#96604a", tip="#b08a5e")
        ends.append(t)
        for j in range(2):
            p, d = along(t, rng.uniform(.4, .85))
            b = math.atan2(d.y, d.x) + rng.choice((-1, 1)) * rng.uniform(.5, 1.0)
            u = bent(p, b, long * rng.uniform(.3, .55), rng.uniform(-.6, .6), 4, lift=rng.uniform(-.3, .5))
            h.rod(u, [.0045, .004, .0035, .003, .0022], "#96604a", tip="#b08a5e")
            ends.append(u)
    hang = []
    for t in ends:
        for k in range(14):
            p, d = along(t, .10 + .90 * (k + rng.random()) / 14)
            hang.append((p.z + rng.uniform(-.12, .25), p, d))
    hang.sort(key=lambda q: q[0])
    for i, (z, p, d) in enumerate(hang):
        near = i / len(hang)                                       # the ones behind are in the shade of these
        s = rng.choice((-1, 1))
        way = Vector((d.x * .35 + s * rng.uniform(.02, .42), -.9 + .5 * max(0, d.y) * rng.random(), rng.uniform(-.2, .3))).normalized()
        long = rng.uniform(.105, .160)
        if p.y + way.y * long < .02 or not .02 < p.x + way.x * long < .98:
            continue
        g = blend("#6f8468", "#9aa574", rng.random() ** 1.4)
        if rng.random() < .07:
            g = blend(g, "#b5683f", .65)
        elif rng.random() < .16:
            g = blend(g, "#b4b98a", .6)
        g = blend("#46553f", g, .35 + .75 * near)
        h.leaf(Vector((p.x, p.y, z)), way, long, long * rng.uniform(.15, .20), g, sickly, rng.uniform(-.8, .8), rng.uniform(0, .25), .10, s * rng.uniform(.08, .30), .35, blend(g, "#c0a070", .2), 7)
    return h


def shoots(seed, leaf, size, wide, shape, tones, fresh, upright=.35, many=9, bloom=None, bark="#8a7060"):
    """The end of a branch of heath: shoots of every length, so that a bush of them has a ragged edge and holes in it."""
    h, rng = Heap(seed), random.Random(seed)
    twigs = []
    for k in range(many):
        a = math.pi / 2 + (k - (many - 1) / 2) / many * 2.15 + rng.uniform(-.10, .10)
        long = (.90 - .34 * abs(a - math.pi / 2)) * rng.uniform(.70, 1.04)
        t = bent((.5 + (k - many / 2) * .004, .0, rng.uniform(-.12, .12)), a, long, (math.pi / 2 - a) * rng.uniform(.2, .9), 8, lift=rng.uniform(-.2, .3))
        h.rod(t, [.0085 - .0008 * i for i in range(9)], bark)
        twigs.append((t, .24, long))
        for j in range(5):
            f = .30 + .13 * j + rng.uniform(-.03, .03)
            p, d = along(t, f)
            b = math.atan2(d.y, d.x) + (1 if (j + k) % 2 else -1) * rng.uniform(.35, .85)
            u = bent(p, b, long * rng.uniform(.18, .36) * (1.25 - f * .5), (math.pi / 2 - b) * upright, 5, lift=rng.uniform(-.3, .5))
            h.rod(u, [.0045, .004, .0036, .003, .0025, .002], bark)
            twigs.append((u, .04, long * .3))
    twigs.sort(key=lambda t: t[0][-1].z)
    for n_, (t, start, long) in enumerate(twigs):
        count = max(8, int(long * (1 - start) / size * 5.2))
        near = n_ / len(twigs)
        for k in range(count):
            f = start + (1 - start) * (k + .5) / count
            p, d = along(t, f)
            turn = k * 2.39996 + rng.uniform(-.3, .3)
            side = Vector((-d.y, d.x, 0)) * math.cos(turn) + Vector((0, 0, 1)) * math.sin(turn) * .8
            way = (d * (.55 + .7 * f) + side).normalized()
            s = size * rng.uniform(.75, 1.15) * (1 - .35 * max(0, f - .7) / .3)
            if not (.01 < p.x + way.x * s < .99 and .0 < p.y + way.y * s < .99):
                continue
            g = blend(tones[0], tones[1], rng.random())
            g = blend(g, fresh, max(0, f - .55) / .45 * rng.uniform(.3, 1))
            g = blend("#39432f", g, min(1, .40 + .45 * near + .35 * f))
            h.leaf(p, way, s, s * wide, g, shape, rng.uniform(-.6, .6), .2, .16, rng.uniform(-.1, .1), .25, blend(g, "#c9c290", .25), 5)
        if bloom:
            bloom(h, t, start, rng)
    return h


def tea_flowers(h, t, start, rng):
    if rng.random() < .24:
        p, _ = along(t, rng.uniform(.45, .95))
        mb.flower(h, p + Vector((rng.uniform(-.015, .015), rng.uniform(-.015, .015), .06)), rng.uniform(.020, .026))


def wattle_rods(h, t, start, rng):
    if rng.random() < .22:
        p, d = along(t, rng.uniform(.35, .85))
        a = math.atan2(d.y, d.x) + rng.uniform(-.9, .9)
        long = rng.uniform(.07, .11)
        for i in range(15):
            q = p + Vector((math.cos(a), math.sin(a), .25)) * long * i / 14
            h.blob(q + Vector((rng.uniform(-.004, .004), rng.uniform(-.004, .004), .05)), .0085 * rng.uniform(.8, 1.1), blend("#dccb7c", "#eee3a8", rng.random()), n=6, under="#a08c48")


def frond(seed, tall, wide, pairs, profile, tone, lobes):
    """A fern, from its stalk at the bottom, in a box half as wide as it is tall. Its leaflets are lobed and never cut to threads."""
    h, rng = Heap(seed), random.Random(seed)
    spine = [Vector((.25 + .012 * math.sin(i * .5), .995 * i / 20, .02)) for i in range(21)]
    h.rod(spine, [.0065 * (1 - i / 24) for i in range(21)], "#6f5a35", tip="#8f9455")
    for k in range(pairs):
        f = .06 + .92 * (k / (pairs - 1)) ** .92
        reach = profile(f) * wide
        if reach < .008:
            continue
        for s in (-1, 1):
            p, d = along(spine, f + (0 if s > 0 else .35 / pairs))
            way = Vector((s, .34 + .5 * f, rng.uniform(-.25, .05))).normalized()
            g = blend(tone[0], tone[1], min(1, .15 + .7 * f + rng.uniform(-.15, .15)))
            shape = lambda v, n=max(4, int(lobes * reach / wide)): (1 - v ** 2.2) ** .8 * (.74 + .26 * abs(math.sin(math.pi * v * n))) * min(1, .55 + v * 5)
            h.leaf(p, way, reach * rng.uniform(.93, 1.04), min(1.12 / pairs, reach * .5), g, shape, rng.uniform(-.25, .25), .22, .20, s * -.10, .30, blend(g, "#c0c07c", .25), max(10, 5 * max(4, int(lobes * reach / wide))))
    return h


def crowns(seed, tones, gaps=0.0):
    """A clump of trees across a valley: lumps with light on top of them and shade below, and no leaf that could be told apart."""
    h, rng = Heap(seed), random.Random(seed)
    lumps = []
    for k in range(64):
        x = rng.uniform(.22, 1.78)
        top = (.80 - .62 * abs(x - 1 + .15 * math.sin(seed)) ** 2.2 + .10 * math.sin(x * 9 + seed)) * rng.uniform(.80, 1.02)
        lumps.append((x, rng.uniform(.04, max(.08, top - .06)), rng.uniform(-.3, .3), rng.uniform(.10, .17)))
    lumps.sort(key=lambda q: q[2] - q[1])
    for x, y, z, r in lumps:
        tone = blend(tones[0], tones[1], rng.random())
        for i in range(190):
            a, q = rng.uniform(0, TAU), math.sqrt(rng.random())
            up = math.sin(a) * q
            p = Vector((x + math.cos(a) * q * r * 1.15, y + up * r, z + r * math.sqrt(1 - q * q)))
            if not (.03 < p.x < 1.97 and -.02 < p.y < .97):
                continue
            out = Vector((math.cos(a) * q, up, math.sqrt(1 - q * q)))
            c = blend(blend("#2f3a2a", tone, .45 + .55 * (up * .5 + .5)), "#cfd29a", max(0, up) * .30 * rng.random())
            h.leaf(p, Vector((rng.uniform(-1, 1), rng.uniform(-1, .6), .2)), rng.uniform(.036, .058), rng.uniform(.024, .038), c, obovate, 0, .2, .1, rib=0, n=3, toward=(out + Vector((0, .5, .2))).normalized())
    for k in range(7):                                             # a few bare limbs among them
        x = rng.uniform(.4, 1.6)
        h.rod([Vector((x, 0, -.2)), Vector((x + rng.uniform(-.08, .08), .30, -.1)), Vector((x + rng.uniform(-.2, .2), .55, 0))], [.012, .009, .005], "#a79c8a", 5)
    return h


def spears(seed):
    """A grass tree's leaves: hundreds, each as straight as a wire till its own weight takes the end of it."""
    h, rng = Heap(seed), random.Random(seed)
    for k in range(120):
        a = math.radians(rng.uniform(7, 173))
        out = abs(a - math.pi / 2) / (math.pi / 2)
        long = rng.uniform(.70, .97) * (1 - .47 * out ** 3)
        t = bent((.5 + rng.uniform(-.02, .02), 0, rng.uniform(-.1, .1)), a, long, (-1 if a < math.pi / 2 else 1) * out * rng.uniform(.10, .55), 9)
        t = [q for q in t if .012 < q.x < .988 and q.y > -.01]
        if len(t) < 5:
            continue
        g = blend("#4f6d4d", "#8ba066", rng.random())
        if rng.random() < .10:
            g = blend(g, "#c2a368", .7)
        rows, cols = [], []
        for i, p in enumerate(t):
            f = i / (len(t) - 1)
            d = (t[min(i + 1, len(t) - 1)] - t[max(i - 1, 0)]).normalized()
            w = Vector((-d.y, d.x, 0)) * .0036 * (1 - .55 * f)
            c = blend(blend(g, "#37452f", .6 * (1 - f) ** 2), "#c9c788", f ** 3 * .6)
            rows.append([p - w, p + Vector((0, 0, .003)), p + w])
            cols.append([c, blend(c, "#ffffff", .16), blend(c, "#22301f", .2)])
        h.grid(rows, cols)
    return h


# -- what lies about ----------------------------------------------------------------------------------------------------------
def dead_leaf(h, rng, p, size=1.0, wet=0.0):
    a = rng.uniform(0, TAU)
    long = rng.uniform(.095, .165) * size
    c = blend(rng.choice(("#a98058", "#8d6747", "#b59a78", "#9c8a74", "#9a6a50", "#bba684", "#7a6350")), "#8a9068", .6 if rng.random() < .07 else 0)
    h.leaf(p, (math.cos(a), math.sin(a), rng.uniform(-.10, .16)), long, long * rng.uniform(.15, .21), blend(c, "#4a3a2b", wet), sickly, rng.uniform(-.9, .9), rng.uniform(-.2, .35), rng.uniform(.05, .3), rng.choice((-1, 1)) * rng.uniform(.05, .32), .3, blend(c, "#6a5240", .4), 8)


def bark_strip(h, rng, p, long, wide, a=None, curl=None, torn=False):
    """It dries as it falls and rolls up along its length. torn: it hangs, from its far end, and tapers to where it tore."""
    a = rng.uniform(0, TAU) if a is None else a
    line = bent(p, a, long, rng.uniform(-.7, .7) if curl is None else curl, 12)
    tone = rng.choice(("#b98f68", "#a3785a", "#c7aa88", "#94755c", "#b7a48e"))
    rows, cols = [], []
    w0, roll = wide / 2, rng.uniform(.5, 1.6)
    for i, q in enumerate(line):
        f = i / (len(line) - 1)
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        x = Vector((-d.y, d.x, 0))
        w = w0 * (.55 + .45 * math.sin(math.pi * min(1, .12 + f * .9))) * (1 + .12 * math.sin(f * 21 + a))
        if torn:
            w *= min(1, .04 + 1.5 * f) ** .8 * (1 + .22 * math.sin(f * 37 + 2 * a + p.x * 40))
        row, col = [], []
        for k in range(7):
            s = (k - 3) / 3
            row.append(q + x * s * w + Vector((0, 0, abs(s) ** 2 * w * roll + .004)))
            col.append(blend(blend(tone, "#5d4636", .5 * (1 - abs(s))), "#e0cfb4", .35 if k in (0, 6) else .08 * ((k * 7 + i * 3) % 5)))
        rows.append(row)
        cols.append(col)
    h.grid(rows, cols)


def stick(h, rng, p, long, r):
    a = rng.uniform(0, TAU)
    line = bent(p, a, long, rng.uniform(-.6, .6), 7)
    h.rod(line, [r * (1 - .07 * i) for i in range(8)], rng.choice(("#8e7f70", "#6f5f50", "#a4968a")), 6)
    if long > .15:
        q, d = along(line, .5)
        h.rod(bent(q, a + rng.choice((-1, 1)) * .7, long * .4, .2, 4), [r * .6, r * .5, r * .45, r * .4, r * .3], "#83746a", 5)


def drift(seed, wide, tall, many, bark=6):
    """Leaves that the wind has put together, thick in the middle and one by one at the edge."""
    h, rng = Heap(seed), random.Random(seed)
    for k in range(many):
        x, y = rng.gauss(0, .17), rng.gauss(0, .17)
        q = math.hypot(x, y) * (1 + .5 * math.sin(math.atan2(y, x) * 3 + seed))
        p = Vector((wide * (.5 + x), tall * (.5 + y), .10 * math.exp(-(q / .16) ** 2) * rng.random()))
        if .09 < p.x < wide - .09 and .09 < p.y < tall - .09:
            dead_leaf(h, rng, p, .78)
    for k in range(bark):
        p = Vector((wide * rng.uniform(.3, .6), tall * rng.uniform(.3, .7), .06))
        bark_strip(h, rng, p, rng.uniform(.14, .26), rng.uniform(.016, .034))
    for k in range(5):
        stick(h, rng, Vector((wide * rng.uniform(.3, .6), tall * rng.uniform(.3, .7), .05)), rng.uniform(.12, .25), .0045)
    return h


def wrack(seed):
    """A handful of what the tide left, one metre by a half: ribbons of weed, bladders, a stick or two."""
    h, rng = Heap(seed), random.Random(seed)
    for k in range(190):
        x = rng.gauss(0, .19)
        p = Vector((.5 + x, .25 + rng.gauss(0, .052) + .05 * math.sin(x * 9 + seed), rng.uniform(0, .05)))
        long = rng.uniform(.06, .19)
        a = rng.gauss(0, .6) + (math.pi if rng.random() < .5 else 0)
        t = [q for q in bent(p, a, long, rng.uniform(-1.6, 1.6), 7) if .02 < q.x < .98 and .02 < q.y < .48]
        if len(t) < 3:
            continue
        c = blend(rng.choice(("#5a4526", "#77592c", "#3f3522", "#8c7344", "#6d6a3e", "#a08c62")), "#c7b48c", rng.random() * .35)
        w = rng.uniform(.0045, .010)
        rows, cols = [], []
        for i, q in enumerate(t):
            d = (t[min(i + 1, len(t) - 1)] - t[max(i - 1, 0)]).normalized()
            v = Vector((-d.y, d.x, .3)) * w * (1 - .5 * abs(2 * i / (len(t) - 1) - 1) ** 3)
            rows.append([q - v, q + Vector((0, 0, .005)), q + v])
            cols.append([c, blend(c, "#ffffff", .10), blend(c, "#1a130a", .25)])
        h.grid(rows, cols)
    for k in range(16):
        p = Vector((.5 + rng.gauss(0, .17), .25 + rng.gauss(0, .05), .055))
        if .03 < p.x < .97:
            h.blob(p, rng.uniform(.006, .012), rng.choice(("#8f8a4a", "#6f5a2c", "#d9cdb4")), n=8, under="#4a3a1c")
    for k in range(3):
        stick(h, rng, Vector((.5 + rng.gauss(0, .12), .25, .05)), rng.uniform(.08, .16), .005)
    return h


if wanted("trees"):
    sheet("trees_cut.png", [(hanging(11), (0, 0, 1, 1), (0, 0, 512, 512)), (hanging(23, .8, 17), (0, 0, 1, 1), (512, 0, 512, 512)),
                            (frond(3, 1, .235, 27, lambda f: min(1, 2.4 * f + .22) * (1 - f ** 3.2) ** .8, ("#4d6b34", "#93a955"), 11), (0, 0, .5, 1), (0, 512, 256, 512)),
                            (frond(5, 1, .240, 15, lambda f: (1 - f) ** .85 * min(1, .55 + 5 * f), ("#5d7434", "#aab162"), 13), (0, 0, .5, 1), (256, 512, 256, 512)),
                            (crowns(4, ("#5b6b43", "#8b9160")), (0, 0, 2, 1), (512, 512, 512, 256)), (crowns(9, ("#53663f", "#7d8a55")), (0, 0, 2, 1), (512, 768, 512, 256))])
if wanted("heath"):
    sheet("heath_cut.png", [(shoots(5, "tea", .050, .40, obovate, ("#76885a", "#97a26a"), "#c3c684", bloom=tea_flowers), (0, 0, 1, 1), (0, 0, 512, 512)),
                            (shoots(6, "wattle", .112, .21, obovate, ("#6d8750", "#93a45c"), "#c6cc7c", many=8, bloom=wattle_rods), (0, 0, 1, 1), (512, 0, 512, 512)),
                            (shoots(9, "banksia", .205, .165, mb.strap, ("#5f7850", "#7f9262"), "#b9c08c", many=6), (0, 0, 1, 1), (0, 512, 512, 512)), (mb.spinifex(4), (0, 0, 1, 1), (512, 512, 512, 512))])
if wanted("under"):
    strip, rng = Heap(3), random.Random(3)
    for k, (x, foot, wide) in enumerate(((.09, .22, .070), (.155, .02, .085), (.27, .33, .050), (.335, .09, .095), (.425, .40, .060))):
        bark_strip(strip, rng, Vector((x, foot, .01 * (k % 2))), .985 - foot, wide, math.pi / 2, (.16, -.22, .10, .14, -.10)[k], True)
    sheet("under_cut.png", [(spears(7), (0, 0, 1, 1), (0, 0, 512, 512)), (mb.tangle(2), (-.05, -.05, 1.05, 1.05), (512, 0, 512, 512)),
                            (mb.cone(1, False), (0, 0, .5, 1), (0, 512, 128, 256)), (mb.cone(2, True), (0, 0, .5, 1), (128, 512, 128, 256)), (strip, (0, 0, .5, 1), (256, 512, 256, 512)),
                            (drift(5, 1, 1, 330), (0, 0, 1, 1), (512, 512, 512, 512))])
if wanted("tide"):
    loose, rng = Heap(8), random.Random(8)
    for k in range(7):
        bark_strip(loose, rng, Vector((.5 + rng.gauss(0, .06), .5 + rng.gauss(0, .06), .01 * k)), rng.uniform(.26, .42), rng.uniform(.03, .055))
    for k in range(9):
        stick(loose, rng, Vector((.5 + rng.gauss(0, .08), .5 + rng.gauss(0, .08), .05)), rng.uniform(.16, .30), rng.uniform(.005, .008))
    for k in range(40):
        dead_leaf(loose, rng, Vector((.5 + rng.gauss(0, .15), .5 + rng.gauss(0, .15), rng.uniform(0, .08))))
    sheet("tide_cut.png", [(wrack(3), (0, 0, 1, .5), (0, 0, 512, 256)), (wrack(14), (0, 0, 1, .5), (0, 256, 512, 256)), (drift(12, 1, 1, 150, 3), (0, 0, 1, 1), (512, 0, 512, 512)),
                           (mb.pigface(4), (0, 0, 1, 1), (0, 512, 512, 512)), (loose, (0, 0, 1, 1), (512, 512, 512, 512))])

# -- what repeats, and what is only a shape ------------------------------------------------------------------------------------------
col = lambda h: np.array(encode(np.array(linear(h))))
lay = lambda under, over, k: under * (1 - k[..., None]) + over * k[..., None]


def half(a):
    h, w = a.shape
    return a.reshape(h // 2, 2, w // 2, 2).mean((1, 3))


if wanted("rock"):
    # Wilsons Promontory granite, a metre and six tenths of it, a pixel to not quite a millimetre: feldspar in crystals of five to ten of those, glassier quartz
    # between them, and flakes of black mica in nests. Over that, what a few thousand years of weather have done.
    # Three pictures of the one stone, the same to the grain but for the lichen on two of them, so that a rock can go from one to another
    # anywhere that nothing grows: rock_big has none, rock_crust_big a curtain of it, rock_rings_big single rosettes.
    N, F = 2048, 4096
    def stone():
        """Drawn twice as fine and halved, or the edges of the crystals would be stairs."""
        jag = [cloud(F, .7, 90, 1400) for _ in "xy"]

        def grains(across, rough):
            px, py = dice.random((across, across)), dice.random((across, across))
            y, x = np.mgrid[0:F, 0:F].astype(np.float32) * across / F
            x, y = x + rough * jag[0], y + rough * jag[1]
            ix, iy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
            best, second, who = np.full((F, F), 9., np.float32), np.full((F, F), 9., np.float32), np.zeros((F, F), np.int32)
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    cx, cy = (ix + a) % across, (iy + b) % across
                    d = np.hypot(ix + a + px[cy, cx] - x, iy + b + py[cy, cx] - y).astype(np.float32)
                    near = d < best
                    second, who, best = np.where(near, best, np.minimum(second, d)), np.where(near, cy * across + cx, who), np.where(near, d, best)
            return best, second, who
        best, second, who = grains(230, .26)
        n = who.max() + 1
        luck, own = dice.random(n)[who], dice.normal(0, 1, n)[who]
        nests, flush = cloud(F, 1.0, 12, 160), cloud(F, 1.2, 5, 60)
        vein = cloud(F, .5, 300, 1500)
        quartz = luck < .34 + .05 * flush
        pink = (luck > .80) & ~quartz
        rgb = np.where(quartz[..., None], np.array([.610, .595, .565]) + .030 * own[..., None], np.where(pink[..., None], np.array([.830, .725, .625]), np.array([.835, .795, .720])) + .030 * own[..., None])
        rgb = rgb * (1 + np.where(quartz, .020, .034) * vein)[..., None]
        rgb = rgb * (1 - .20 * (1 - smooth(second - best, 0, .14)))[..., None]
        _, _, flake = grains(520, .55)
        mica = dice.random(flake.max() + 1)[flake] < np.clip(.085 + .085 * nests, .008, .36)
        rgb = np.where(mica[..., None], np.array([.285, .260, .235]) * (1 + .12 * vein)[..., None], rgb)
        high = np.where(quartz, .25, .55) + .10 * own - .55 * mica - .35 * (1 - smooth(second - best, 0, .22))
        take = lambda a: a.reshape(N, 2, N, 2, *a.shape[2:]).mean((1, 3))
        return take(rgb), take(high)
    rgb, grain = stone()
    blot, mid, pit, grit, fine = cloud(N, 1.8, 2, 30), cloud(N, 1.3, 8, 120), cloud(N, .9, 24, 200), cloud(N, .4, 120), cloud(N, .1, 300)
    hollow = smooth(pit + .15 * grit, 1.7, 2.9)
    rgb *= (1 + .030 * grit + .045 * blot + .045 * mid)[..., None]
    crust = np.zeros((N, N))
    # Its other lichens, that are grey or nearly black. They begin as specks, and only where the specks have met are they a patch.
    for low, high, cut, colour, how in ((5, 90, .85, (.470, .455, .425), .60), (10, 160, 1.25, (.840, .835, .780), .58), (14, 200, 1.55, (.330, .322, .312), .66)):
        k = cloud(N, 1.25, low, high) + .42 * grit + .30 * fine
        k = smooth(k, cut, cut + .50) * how
        rgb = lay(rgb, np.array(colour) * (1 + .05 * fine[..., None]), k)
        crust += k
    rgb *= (1 - .45 * hollow)[..., None]
    # The salt has eaten pits in it, some as wide as a thumb and some as a fist, and thin sheets have come off between.
    pits = np.zeros((N, N))
    for across, some, deep in ((13, .30, 1.0), (31, .24, .62), (70, .17, .34)):
        d, _, who = crystals(N, across, warp=.16)
        n = who.max() + 1
        pits = np.maximum(pits, deep * smooth(1 - d / (dice.uniform(.20, .42, n)[who]), 0, .55) * (dice.random(n)[who] < some))
    sheets, lip = np.zeros((N, N)), np.zeros((N, N))
    ragged = cloud(N, 1.9, 2, 16) + .22 * cloud(N, 1.2, 16, 160)
    for cut in (-.95, .15, 1.15):
        sheets += smooth(ragged, cut, cut + .10)
        lip = np.maximum(lip, np.exp(-((ragged - cut - .02) / .035) ** 2) * smooth(blot + .4 * mid, -.6, .8))
    rgb *= (1 - .17 * pits ** 1.5 - .20 * lip + .022 * (sheets - 1.5))[..., None]
    relief = grain * .95 + crust * 1.2 + mid * 1.3 + blot * 2.2 + grit * .18 - hollow * 5.0 - pits * 17 + sheets * 5.5
    save("rock_big.jpg", np.clip(rgb, 0, 1), 92)
    bumps("rock_big_n.jpg", half(relief), .34)

    # Caloplaca. A colony starts as a speck, grows outward in lobes, and dies in the middle first, which makes rings of the old ones; where
    # there are many they run into each other. Deep orange in the sun and the salt, yellower where it is young.
    V = 1 - (np.arange(N) + .5) / N                                        # rows go down here, and the band goes up
    U = (np.arange(N) + .5) / N
    lobes, crumb, nibble, gaps, hues = cloud(N, .9, 40, 220), cloud(N, .5, 90, 700), cloud(N, 1.2, 10, 90), cloud(N, 1.0, 22, 260), cloud(N, 1.5, 4, 60)

    def lichen(name, thick, many, sizes, box, rings, yellow, round_=False):
        """thick(u, v): how much of the rock it has, 0 to 1. box: beyond this there is none, so that the stone can change pictures there.
        yellow: how far it is from orange, 0 to 1. round_: it goes on from the right edge to the left one."""
        cover, hue, rim, body = np.full((N, N), -9., np.float32), np.zeros((N, N), np.float32), np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)
        u0, u1, v0, v1 = box
        for _ in range(many):
            u, v = dice.uniform(u0, u1), dice.uniform(v0, v1)
            here = thick(u, v)
            if dice.random() > here:
                continue
            R = (sizes[0] + (sizes[1] - sizes[0]) * dice.random() ** 3.2) * (.45 + .75 * here)        # in pixels, which are millimetres
            R = min(R, (min(*((9, 9) if round_ else (u - u0, u1 - u)), v - v0, v1 - v) * N) / 1.35)
            if R < 2.2:
                continue
            k = int(R * 1.5) + 3
            cx, cy = int(u * N), int((1 - v) * N)
            y, x = np.mgrid[max(0, cy - k):min(N, cy + k), cx - k:cx + k] if round_ else np.mgrid[max(0, cy - k):min(N, cy + k), max(0, cx - k):min(N, cx + k)]
            ys, xs = y, x % N
            a = np.arctan2(y - cy, x - cx)
            q = np.hypot(x - cx, y - cy) / R * (1 + .07 * np.sin(a * 2 + u * 90) + .05 * np.sin(a * 5 + v * 80))
            q = q + (.13 * lobes[ys, xs] + .07 * crumb[ys, xs]) * min(1, 9 / R + .35)
            inner = dice.uniform(.45, .80) if R > 17 and dice.random() < rings else 0
            edge = np.minimum(1 - q, (q - inner) * 1.3 + .10 * lobes[ys, xs]) if inner else 1 - q
            mine = edge > cover[ys, xs]
            tone = dice.random()
            cover[ys, xs] = np.where(mine, edge, cover[ys, xs])
            hue[ys, xs] = np.where(mine, tone, hue[ys, xs])
            rim[ys, xs] = np.where(mine, 1 - smooth(edge * R, 1.5, 7), rim[ys, xs])
            body[ys, xs] = np.where(mine, min(1, R / 20), body[ys, xs])
        inside = (np.ones(N) if round_ else smooth(U, u0, u0 + .012) * (1 - smooth(U, u1 - .012, u1))) * (smooth(V, v0, v0 + .012) * (1 - smooth(V, v1 - .012, v1)))[:, None]
        on_ = smooth(cover + .035 * crumb - .55 * smooth(gaps + .35 * nibble, .55, 1.7), .0, .055) * inside              # it has gaps, where the stone looks through
        deep, gold, dry = np.array([.715, .375, .145]), np.array([.835, .620, .250]), np.array([.560, .315, .175])
        c = deep + (gold - deep) * np.clip(yellow + hue * .55 + .24 * hues + .10 * nibble + .25 * rim - .28, 0, 1)[..., None]
        c = lay(c, dry, np.clip(.34 * (1 - rim) * body + .04 * crumb, 0, .5))
        c = c * (1 + .05 * crumb + .07 * lobes)[..., None] * (1 - .12 * smooth(-crumb, .8, 1.8))[..., None]
        # Under and about it the stone is stained by what washes off, though never as far as the edge.
        near = cover * 0 + on_
        for k in (3, 9, 27):
            near = sum(np.roll(np.roll(near, a * k, 0), b * k, 1) for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9
        near = near * inside
        out = rgb * (1 - np.clip(near * .8, 0, .6)[..., None] * np.array([.02, .16, .34]))
        out = lay(out, c, on_ * .97)
        save(f"rock_{name}_big.jpg", np.clip(out, 0, 1), 92)
        bumps(f"rock_{name}_big_n.jpg", half(relief * (1 - .6 * on_) + on_ * (2.4 + .9 * crumb + .6 * lobes - 1.2 * rim)), .34)
        print("[walk]", name, "covers", round(float(on_.mean()), 3))
    warp = lambda v, seed: .035 * math.sin(v * 9 + seed) + .02 * math.sin(v * 23 + seed * 2)
    bell = lambda x, a, b, c, d: float(smooth(np.float64(x), a, b) * (1 - smooth(np.float64(x), c, d)))

    where = cloud(N, 1.6, 2, 12)

    def curtain(u, v):
        """It stops all at once at the bottom, where the salt begins, in tongues; and gives out upward little by little. It goes right
        round a rock, and round again."""
        foot = .165 + .030 * math.sin(u * TAU * 2 + 1) + .026 * math.sin(u * TAU * 5) + .020 * math.sin(u * TAU * 11 + 2) + .012 * math.sin(u * TAU * 23)
        top = .66 + .09 * math.sin(u * TAU * 2 + 4) + .05 * math.sin(u * TAU * 5 + 2)
        some = .30 + .70 * float(smooth(np.float64(where[int((1 - v) * N) % N, int(u * N) % N]), -1.3, .1))
        return bell(v, foot, foot + .06, top - .26, top + .14) ** 1.3 * some + .012
    lichen("crust", curtain, 15000, (3, 50), (0, 1, .10, .90), .30, .10, True)
    lichen("rings", lambda u, v: .75 * bell(math.hypot((u - .40) / .24, (v - .28) / .15), -1, 0, .35, 1.15) + .55 * bell(math.hypot((u - .70) / .15, (v - .33) / .13), -1, 0, .2, 1.1) + .05, 1500, (3, 58), (.115, .885, .075, .505), .62, .38)

if wanted("sand"):
    # Three metres of beach that has been rained on, blown about and walked over, all of it since the last big tide.
    N = 2048
    grain, soft_, big = cloud(N, .10, 260), cloud(N, 1.5, 6, 60), cloud(N, 1.9, 1, 7)
    y, x = np.mgrid[0:N, 0:N] / N * TAU
    wind = np.sin(y * 34 + x * 3 + 1.8 * cloud(N, 2.0, 2, 18)) * smooth(cloud(N, 1.8, 1, 8), -.1, 1.3)
    dents = np.zeros((N, N))
    for across, size, how in ((9, .33, .62), (21, .34, .42), (52, .36, .22)):
        d, _, who = crystals(N, across, warp=.30)
        dents = np.maximum(dents, np.clip(1 - d / size, 0, 1) ** 1.4 * how * dice.uniform(-.5, 1, who.max() + 1).clip(0)[who])
    rim = smooth(dents, .02, .12) * (1 - smooth(dents, .12, .35))
    fleck = dice.random((N, N))
    dark, pale = fleck > .9994, fleck < .0004
    for _ in range(2):
        dark, pale = dark | np.roll(dark, 1, 1), pale | np.roll(pale, 1, 0) | np.roll(pale, 1, 1)
    tone = .84 + .055 * grain + .020 * soft_ + .018 * big - .15 * dents + .035 * rim + .026 * wind
    rgb = np.dstack([tone, tone * .985, tone * .955])
    rgb = np.where(dark[..., None], rgb * .55, np.where(pale[..., None], .97, rgb))
    save("sand_big.jpg", np.clip(rgb, 0, 1), 91)
    bumps("sand_big_n.jpg", half(grain * .30 + soft_ * 2.2 - dents * 13 + rim * 2.0 + wind * 2.4), .34)

if wanted("litter"):
    # What is under the trees: three metres of sandy ground with a few years of leaves on it.
    W, N = 3.0, 2048
    h, rng = Heap(31), random.Random(31)
    g = 90
    rough = cloud(g, 1.5, 1, 40)
    pts = [[(W * (i / g) * 1.2 - .1 * W, W * (j / g) * 1.2 - .1 * W, .012 * rough[int(i * 1.2 - .1 * g) % g, int(j * 1.2 - .1 * g) % g] - .03) for j in range(g + 1)] for i in range(g + 1)]
    ground = [[blend("#b59c78", "#8f7758", .5 + .28 * rough[int(i * 1.2 - .1 * g) % g, int(j * 1.2 - .1 * g) % g]) for j in range(g + 1)] for i in range(g + 1)]
    thick = lambda x, y: math.sin(x / W * TAU + 1) * .5 + math.sin(y / W * TAU + 2.1 * math.sin(x / W * TAU)) * .5
    for k in range(9500):                                              # what has gone to crumbs
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        a, s = rng.uniform(0, TAU), rng.uniform(.012, .034)
        c = blend(rng.choice(("#7a6248", "#9b8468", "#5f4c3a", "#b39f84", "#8a5f45")), "#6d5a45", rng.random() * .5)
        h.leaf((x, y, rng.uniform(-.025, -.005)), (math.cos(a), math.sin(a), rng.uniform(-.1, .1)), s, s * rng.uniform(.25, .5), c, obovate, rng.uniform(-.5, .5), .2, .1, rib=0, n=3)
    for k in range(5200):
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        if rng.random() < .66 + .40 * thick(x, y):
            dead_leaf(h, rng, Vector((x, y, rng.uniform(0, .05))), .90, rng.random() * .55)
    for k in range(34):
        bark_strip(h, rng, Vector((rng.uniform(0, W), rng.uniform(0, W), .02)), rng.uniform(.18, .55), rng.uniform(.018, .045))
    for k in range(60):
        stick(h, rng, Vector((rng.uniform(0, W), rng.uniform(0, W), .02)), rng.uniform(.08, .40), rng.uniform(.003, .006))
    for k in range(120):                                               # gumnuts
        h.blob((rng.uniform(0, W), rng.uniform(0, W), .012), rng.uniform(.006, .009), "#8a7058", n=8, under="#3f3024")
    v, f, c = list(h.v), list(h.f), list(h.c)
    for dx in (-W, 0, W):
        for dy in (-W, 0, W):
            if dx or dy:
                keep = [i for i, q in enumerate(v) if -.3 < q[0] + dx < W + .3 and -.3 < q[1] + dy < W + .3]
                new = {i: len(h.v) + k for k, i in enumerate(keep)}
                h.v += [(v[i][0] + dx, v[i][1] + dy, v[i][2]) for i in keep]
                h.c += [c[i] for i in keep]
                h.f += [tuple(new[i] for i in q) for q in f if all(i in new for i in q)]
    h.grid(pts, ground)
    look = shoot(h, (0, 0, W, W), N, N, .75, 1.35)[..., :3]
    look *= (1 + .10 * cloud(N, .2, 200))[..., None]
    save("litter_big.jpg", encode(look * 1.15), 90)
    high = shoot(h, (0, 0, W, W), N // 2, N // 2, depth=(-.05, .10))[..., 0]
    bumps("litter_big_n.jpg", high * 26 + .25 * cloud(N // 2, .3, 100), .34)

if wanted("hill"):
    # Fifteen metres of coastal scrub from straight above, for the slopes round the bay: domes of tea-tree and wattle pruned by the wind,
    # crowded into each other, low heath in the gaps. Modelled in tufts, with the sun where the bay has it, to the left and below.
    W, N = 15.0, 2048
    h, rng = Heap(77), random.Random(77)
    heath = lambda x, y: math.sin(x / W * TAU + 1.3 * math.sin(y / W * TAU)) * .5 + math.sin(y / W * TAU * 2 + 2 + math.sin(x / W * TAU)) * .5
    domes = []
    apart = lambda a, b: math.hypot((a[0] - b[0] + W / 2) % W - W / 2, (a[1] - b[1] + W / 2) % W - W / 2)
    for many, small, large, close in ((22, .95, 1.45, .80), (120, .55, .90, .74), (420, .28, .50, .72), (700, .14, .26, .70)):
        for _ in range(many):
            for go in range(14):
                q = (rng.uniform(0, W), rng.uniform(0, W), rng.uniform(small, large))
                if rng.random() < .55 + .45 * heath(q[0], q[1]) + (.35 if large < .6 else 0) and all(apart(q, d) > (q[2] + d[2]) * close for d in domes):
                    domes.append(q)
                    break
    tones = ("#5d6d3c", "#6c7a42", "#55683f", "#7d8447", "#667548", "#878a52", "#4f6138", "#73804f")
    for x, y, r in domes:
        tone, tall, squash, spin = rng.choice(tones), r * rng.uniform(.62, .95), rng.uniform(.75, 1.0), rng.uniform(0, TAU)
        tone = blend(tone, "#8f8a5a", .5 * rng.random() ** 3)
        c, s = math.cos(spin), math.sin(spin)
        lumps = [(rng.uniform(0, TAU), rng.uniform(.3, .75), rng.uniform(.10, .26)) for _ in range(3 + int(r * 6))]
        h.blob((x, y, 0), 1, blend("#3d4a2b", tone, .55), (r * .97, tall * .86, r * .97 * squash), 14, "#1f2718", mb.Matrix.Rotation(spin, 3, "Z") @ mb.Matrix.Rotation(math.pi / 2, 3, "X"))
        for i in range(int(30 + 620 * r * r)):
            a, q = rng.uniform(0, TAU), rng.random() ** .55
            up = math.sqrt(max(0, 1 - q * q))
            u, v = math.cos(a) * q, math.sin(a) * q
            bump = max(0, *(k * (1 - math.hypot(u - math.cos(b) * f, v - math.sin(b) * f) / .42) for b, f, k in lumps))
            edge = 1 + .12 * math.sin(a * 3 + spin) + .07 * math.sin(a * 7 + x)
            px, py = u * r * edge, v * r * edge * squash
            p = Vector((x + px * c - py * s, y + px * s + py * c, tall * (up * .85 + bump)))
            out = Vector((u, v, up + .25)).normalized()
            g = blend(blend("#222b1a", tone, .22 + .78 * up ** .8 + .5 * bump), "#b9ba78", .34 * rng.random() ** 2 * up)
            size = rng.uniform(.060, .10) * (1 + .55 * min(1, r))
            h.leaf(p, (rng.uniform(-1, 1), rng.uniform(-1, 1), .1), size, size * rng.uniform(.6, .9), g, obovate, 0, .2, .1, rib=.1, n=2, toward=(out + Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), 0))).normalized())
        if r > .5 and rng.random() < .04:                              # what the last fire left of one
            for k in range(5):
                a = rng.uniform(0, TAU)
                h.rod([Vector((x, y, tall * .8)), Vector((x + math.cos(a) * r * .5, y + math.sin(a) * r * .5, tall * 1.1)), Vector((x + math.cos(a + .3) * r * .9, y + math.sin(a + .3) * r * .9, tall * 1.15))], [.014, .010, .005], "#a79f92", 5)
    for k in range(17000):                                             # heath, knee high, and grass gone yellow
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        g = blend(rng.choice(("#5b6540", "#6f7348", "#8b8558", "#4e5a3a")), "#a59a6a", max(0, -heath(x, y)) * rng.random())
        size = rng.uniform(.05, .10)
        h.leaf((x, y, rng.uniform(0, .10)), (rng.uniform(-1, 1), rng.uniform(-1, 1), .5), size, size * .6, g, obovate, rng.uniform(-.6, .6), .2, .1, rib=.1, n=2)
    v, f, c = list(h.v), list(h.f), list(h.c)
    for dx in (-W, 0, W):
        for dy in (-W, 0, W):
            if dx or dy:
                keep = [i for i, q in enumerate(v) if -1.6 < q[0] + dx < W + 1.6 and -1.6 < q[1] + dy < W + 1.6]
                new = {i: len(h.v) + k for k, i in enumerate(keep)}
                h.v += [(v[i][0] + dx, v[i][1] + dy, v[i][2]) for i in keep]
                h.c += [c[i] for i in keep]
                h.f += [tuple(new[i] for i in q) for q in f if all(i in new for i in q)]
    h.grid([[(W * 1.3 * (i / 40) - .15 * W, W * 1.3 * (j / 40) - .15 * W, -.04) for j in range(41)] for i in range(41)], [[linear("#4d4a30")] * 41 for _ in range(41)])
    # The studio's sun is above on the left; the bay's is below on the left. So everything is laid out upside down, and turned over after.
    look = shoot(h, (0, 0, W, W), N, N, .80, 1.50)[::-1, :, :3]
    print("[walk] hill, mean", encode(look).mean((0, 1)))
    save("hill_big.jpg", np.clip(encode(look * np.array([1.30, 1.24, 1.10])), 0, 1), 90)
    high = shoot(h, (0, 0, W, W), N // 2, N // 2, depth=(-.05, 1.7))[::-1, :, 0]
    bumps("hill_big_n.jpg", high * 34, .30)

if wanted("silver"):
    # Wood that has been in the sea: grey, combed along the grain, and split where it dried. The left three quarters go round a log once and
    # repeat both ways; at the lower right is the end of one, sawn or snapped a long time ago.
    N, G = 1024, 768
    y, x = np.mgrid[0:N, 0:G].astype(float)
    push = np.zeros((N, G))
    knots = []
    for k in range(5):
        kx, ky, kr = dice.uniform(0, G), dice.uniform(0, N), dice.uniform(9, 22)
        dx, dy = (x - kx + G / 2) % G - G / 2, (y - ky + N / 2) % N - N / 2
        push += np.sign(dx) * kr * .9 * np.exp(-np.abs(dx) / (kr * 2.2)) * np.exp(-(dy / (kr * 3.4)) ** 2)      # the grain goes round it
        knots.append(np.hypot(dx / kr, dy / (kr * 1.25)))
    knot = np.min(knots, axis=0)
    wander = 9 * cloud(G, 2.0, 1, 4, m=N) + push
    fibre = np.zeros((N, G))
    for low, high, how in ((3, 14, .5), (14, 60, .8), (60, 300, .8)):              # lines of every width, the whole length of it
        line = np.fft.fft(dice.standard_normal(G * 4))
        at = np.minimum(np.arange(G * 4), G * 4 - np.arange(G * 4)) / 4
        line = np.real(np.fft.ifft(line * (at >= low) * (at <= high) / np.maximum(at, 1) ** .35))
        line = line[:G] * 0 + np.real(np.fft.ifft(np.fft.fft(dice.standard_normal(G)) * (lambda q: (q >= low) * (q <= high) / np.maximum(q, 1) ** .35)(np.minimum(np.arange(G), G - np.arange(G)))))
        line = (line - line.mean()) / line.std()
        at = (x - wander) % G
        i = np.floor(at).astype(int) % G
        fibre += how * (line[i] * (1 - at % 1) + line[(i + 1) % G] * (at % 1))
    fibre = fibre / fibre.std() * (1 + .25 * cloud(G, 1.6, 2, 20, m=N)) + .35 * cloud(G, .6, 40, 400, (1, 5), m=N)
    split = smooth(cloud(G, 1.0, 5, 120, (1, 11), m=N) + .25 * fibre, 1.95, 2.45)
    grey = .74 + .050 * np.clip(fibre, -2.6, 2.2) + .030 * cloud(G, 1.8, 1, 9, m=N)
    warm = .5 + .5 * np.tanh(cloud(G, 1.7, 1, 12, m=N))
    rgb = np.dstack([grey * 1.02, grey * (.975 - .010 * warm), grey * (.930 - .050 * warm)])
    rgb = rgb * (1 - .52 * split)[..., None]
    inside = 1 - smooth(knot, .80, 1.15)
    rgb = rgb * (1 - .38 * inside * (.8 + .2 * np.sin(knot * 14 + .8 * fibre)) - .25 * np.exp(-((knot - 1.08) / .10) ** 2))[..., None]
    rise = fibre * 1.5 - split * 11 - 2.5 * np.exp(-((knot - 1.08) / .10) ** 2)
    out, tall = np.ones((N, N, 3)) * np.array([.70, .66, .60]), np.zeros((N, N))
    out[:, :G], tall[:, :G] = rgb, rise
    out[:, G:G + 10], out[:, -10:], tall[:, G:G + 10], tall[:, -10:] = rgb[:, :10], rgb[:, -10:], rise[:, :10], rise[:, -10:]
    ey, ex = np.mgrid[0:236, 0:236] - 118.0
    a, q = np.arctan2(ey, ex), np.hypot(ex, ey) / 108
    drift_ = cloud(236, 1.6, 1, 14)
    ring = np.sin((q + .030 * np.sin(a * 2 + 1) + .018 * np.sin(a * 5) + .012 * drift_) ** .85 * TAU * 11)
    star = np.zeros_like(q)
    for k in range(13):
        b, far_, w = dice.uniform(-math.pi, math.pi), dice.uniform(.35, 1.1), dice.uniform(.010, .030)
        off = np.abs((a - b - .10 * np.sin(q * 7 + k) + math.pi) % TAU - math.pi) * np.maximum(q, .05)
        start = 0 if k < 4 else dice.uniform(.2, .6)
        star = np.maximum(star, (1 - smooth(off, w * .4, w)) * smooth(q, start - .1, start + .1) * (1 - smooth(q, far_ - .15, far_)))
    face = .69 + .055 * ring + .030 * drift_ + .02 * cloud(236, .5, 20) - .08 * smooth(q, .86, 1.0)
    end = np.dstack([face * 1.02, face * .96, face * .87]) * (1 - .60 * star)[..., None]
    out[N - 240:N - 4, 778:1014], tall[N - 240:N - 4, 778:1014] = end, ring * 1.6 - star * 10
    save("silver_c.jpg", np.clip(out, 0, 1), 92)
    bumps("silver_n.jpg", tall, .30)

if wanted("gumskin"):
    # A gum that sheds: cream where the bark came off last summer, grey where it came off before that, a few freckles, and where the
    # moths' young ate their way about under it, their handwriting.
    N = 1024
    long_ = lambda low, high, cut, wide=.12: smooth(cloud(N, 1.9, low, high, (1.0, 3.4)) + .05 * cloud(N, .8, 30, 300, (1, 2)), cut, cut + wide)
    rgb = np.ones((N, N, 3)) * np.array([.905, .872, .800])
    rgb = lay(rgb, np.array([.93, .84, .72]), .75 * long_(1, 14, .2, 1.4))
    under = np.zeros((N, N))
    for low, high, cut, colour, deep in ((3, 60, .95, (.735, .725, .695), 1), (5, 90, 1.30, (.80, .725, .640), 1), (4, 90, 1.60, (.640, .630, .605), 2), (9, 120, 2.35, (.50, .39, .31), 3)):
        k = long_(low, high, cut, .30)
        rgb = lay(rgb, np.array(colour), k * (.85 + .10 * smooth(cloud(N, 1.0, 10, 200), -1, 1)))
        under = under * (1 - k) + deep * k
    ink = np.zeros((N, N))
    walk = random.Random(5)
    for s in range(44):
        # It eats its way across, doubles back beside where it has been, a little wider each time as it grows, and one day it stops.
        x, y, wide, step = walk.uniform(0, N), walk.uniform(0, N), walk.uniform(4, 9), walk.uniform(6, 10)
        lean, phase, turns, grow = walk.uniform(-.5, .5), walk.uniform(0, TAU), walk.randrange(5, 17), walk.uniform(.3, 1.4)
        down = walk.choice((-1, 1))
        uneven = [walk.uniform(.45, 1.35) for _ in range(turns + 2)]
        for i in range(turns * 60):
            t = i / 60
            w = (wide + grow * t) * (uneven[int(t)] * (1 - t % 1) + uneven[int(t) + 1] * (t % 1))
            a, b = x + math.sin(math.pi * t + phase) * w + lean * step * t + 5 * math.sin(t * .7 + phase), y + down * step * t + 2.2 * math.sin(t * 2.3 + phase * 3)
            ink[int(b) % N, int(a) % N] = 1
            ink[int(b) % N, int(a + 1) % N] = 1
    ink = (ink + np.roll(ink, 1, 0) * .7) / 1.7
    rgb = lay(rgb, np.array([.42, .29, .20]), np.clip(ink, 0, 1) * .8)
    wrinkle = cloud(N, .9, 8, 200, (3.2, 1.0))
    rgb *= (1 + .020 * cloud(N, .6, 60) + .012 * wrinkle)[..., None]
    save("gumskin_c.jpg", np.clip(rgb, 0, 1), 92)
    bumps("gumskin_n.jpg", -under * 1.7 + .22 * cloud(N, .6, 60) + .30 * wrinkle - ink * 1.2, .35)

if wanted("crust"):
    # A joint in the stone, which the weather has opened: it repeats across, and is seen by its shadow.
    n, m = 512, 256
    y = np.arange(m)[:, None] / m - .5
    wander = .075 * cloud(n, 1.9, 1, 14)[0] + .012 * cloud(n, 1.3, 6, 60)[1]
    wide = .085 + .030 * cloud(n, 1.8, 1, 14)[3]
    away = np.abs(y - wander[None, :]) + .010 * cloud(n, 1.2, 6, 80)[:m]
    dark = 1 - smooth(away / np.maximum(wide, .03)[None, :], .25, 1.0)
    rgb = lay(np.ones((m, n, 3)) * np.array([.42, .36, .29]), np.array([.13, .11, .09]), dark)
    a = 1 - smooth(away / np.maximum(wide, .03)[None, :], .75, 1.15)
    a[:2], a[-2:] = 0, 0
    save("crust_cut.png", np.dstack([rgb ** 2.2, a]))

if wanted("swash"):
    # The lace is broad and the holes are big: a thread of it is wider than a pixel for as far off as anybody sees it.
    n = 1024
    out = np.zeros((n, n, 4))
    best, second, _ = crystals(n, 9, warp=.42)
    v = np.linspace(1, 0, 512)[:, None]                                 # 1 where the wave came from, 0 where it stops
    mess, fine = cloud(n, 1.5, 2, 40)[:512], cloud(n, .9, 12, 160)[:512]
    across = np.arange(n) / n                                           # it stops in lobes, round towards the beach, that meet in points towards the sea
    lobes = ((.05, .0, .10), (.20, .5, .08), (.35, .1, .10), (.50, .6, .07), (.64, .2, .09), (.79, .0, .10), (.93, .5, .07))
    rag = (np.min([((across - c + .5) % 1 - .5) ** 2 / w ** 2 * 1.3 + o for c, o, w in lobes], axis=0) - .9 + .10 * cloud(n, 1.6, 6, 60)[0])[None, :]
    wall = (second - best)[:512] + .05 * fine
    lip = v - .17 - .055 * rag
    thick = .30 - .17 * smooth(v, .15, .85) + .07 * mess                      # how wide the threads are
    lace = 1 - smooth(wall, thick, thick + .10)
    lace *= 1 - smooth(v + .10 * mess, .62, .95)
    front = np.exp(-(lip / .070) ** 2) * 1.2 + .5 * smooth(-lip, -.11, 0) * (lip > -.06)
    a = np.clip(np.maximum(lace, front) * smooth(lip, -.075, -.045), 0, 1)
    grey = np.clip(.90 + .05 * mess + .05 * fine, .7, 1) ** 2.2
    out[:512] = np.dstack([grey, grey * 1.0, grey, a])
    # The front of a wave: heads of foam on heads of foam, in fingers that run down in front, and full of holes where it runs out.
    mess, fine = cloud(n, 1.4, 3, 50, (1, .8))[:512], cloud(n, 1.0, 10, 150)[:512]
    heads = np.zeros((n, n))
    for across_, high in ((13, 1.0), (31, .52), (71, .24)):
        near_ = crystals(n, across_, warp=.16)[0]
        heads += high * np.sqrt(np.clip(1 - (near_ / .80) ** 2, 0, 1))
    slope = (np.roll(heads, -3, 0) - np.roll(heads, 3, 0)) * 1.0 + (np.roll(heads, -3, 1) - np.roll(heads, 3, 1)) * .35      # rows go down: light from above
    heads, slope = heads[:512], slope[:512]
    best, second, _ = crystals(n, 26, warp=.4)
    holes = (second - best)[:512]
    fingers = .5 * cloud(n, 1.3, 5, 40, (1, 3.2))[:512]
    low = v - .30 - .13 * fingers - .06 * mess
    a = smooth(low, -.05, .0) * smooth(.93 - v + .035 * mess + .03 * heads, .02, .06)
    a = np.maximum(a * smooth(.42 * smooth(low, 0, .26) + .10 - holes * (1 - smooth(low, .10, .34)), -.02, .05), smooth(low, .22, .30) * smooth(.93 - v + .035 * mess + .03 * heads, .02, .06))
    a = a * smooth(v, .02, .07) * (1 - smooth(v, .95, .98))
    tone = np.clip(.88 + .10 * (heads - .9) + .60 * slope + .02 * fine, .60, 1)
    out[512:] = np.dstack([tone ** 2.6, tone ** 2.25, tone ** 2.2, np.clip(a, 0, 1)])
    save("swash_cut.png", out)

if wanted("feet"):
    # One left, one right, going up. Only the hollow is drawn: the sand round it is the beach's own.
    n, m = 512, 1024
    y, x = np.mgrid[0:m, 0:n].astype(float)
    x, y = x / n * .75, (1 - y / m) * 1.5
    wob, grain = cloud(n, 1.4, 4, 60, m=m), cloud(n, .15, 120, m=m)

    def oval(cx, cy, rx, ry, a=0.0):
        c, s = math.cos(a), math.sin(a)
        u, w = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
        return np.hypot(u / rx, w / ry)
    deep = np.zeros((m, n))
    for side, cx, cy in ((1, .47, .36), (-1, .28, 1.11)):
        foot = [(oval(cx, cy - .085, .038, .044), 1.0), (oval(cx + side * .016, cy + .0, .030, .078, side * .05), .62), (oval(cx, cy + .056, .054, .046, side * .15), .95)]
        foot += [(oval(cx - side * (.036 - .0190 * k), cy + .121 - .0040 * k * k + .002 * k, .0175 - .0016 * k, .0200 - .0020 * k), .8) for k in range(5)]
        for d, how in foot:
            deep = np.maximum(deep, how * (1 - smooth(d + .05 * wob, .50, 1.12)))
    lit = np.roll(deep, 5, 0) - np.roll(deep, -5, 0)                          # the far wall of it has the sun on it
    tone = np.clip(.80 + .045 * grain - .20 * deep + .16 * lit, 0, 1)
    out = np.dstack([np.dstack([tone, tone * .975, tone * .93]) ** 2.2, np.clip(deep * 3.2 - .15, 0, 1)])
    save("feet_cut.png", out)
    bumps("feet_cut_n.jpg", grain * .2 - deep * 16, .32)

if wanted("wave"):
    # The water of a wave, from the sea before it (below) over the lip (LIP) to the sea behind it: eight metres that repeat. At its foot
    # and at its back it is WATER, which the room dyes to be the sea. BigWalk.py knows both.
    n, m, LIP, WATER = 1024, 512, 5 / 12, "#8cc4b8"
    v = np.linspace(1, 0, m)[:, None] * np.ones((1, n))
    mess, fine, slow = cloud(n, 1.5, 2, 40, m=m), cloud(n, .9, 14, 200, m=m), cloud(n, 1.8, 1, 5, m=m)
    at = v + .012 * mess
    stops = ((0, WATER), (.09, WATER), (.20, "#3f8f86"), (.27, "#36857c"), (.35, "#68b3a2"), (LIP, "#a6d9c9"), (.47, "#8fcabd"), (.60, "#82bfb4"), (.86, WATER), (1, WATER))
    base = np.dstack([np.interp(at, [k for k, _ in stops], [linear(c)[i] for _, c in stops]) for i in range(3)])
    # Foam that was lying there is drawn up the face in lines, that fan out as they climb.
    fan = np.arange(n)[None, :] + 26 * slow + 60 * (v - .2) * np.sin(np.arange(n)[None, :] / n * TAU * 3 + 1)
    pull = lambda a: np.take_along_axis(a, (fan.astype(int)) % n, 1)
    lines = 1 - np.abs(pull(cloud(n, 1.0, 9, 120, (1, 9), m=m)))
    drawn = smooth(lines + .28 * slow + .10 * fine, .78, .99) * smooth(v, .09, .20) * (1 - smooth(v, .37, .44))
    # Behind the lip lies what broke there: lace, close at first and then in rags, and longer than it is wide.
    best, second, _ = crystals(n, 26, m, .5)
    wall = second - best + .05 * fine
    far = smooth(v, LIP - .01, .90)
    lace = (1 - smooth(wall, .27 - .24 * far + .07 * mess, .36 - .22 * far + .07 * mess)) * smooth(v, LIP - .03, LIP + .02) * (1 - smooth(v + .07 * slow, .72, .93))
    lace *= smooth(slow + .5 * mess, -1.5 + 2.2 * far, -.6 + 2.2 * far)
    rags = (1 - smooth(wall, .05, .13)) * smooth(v, .03, .07) * (1 - smooth(v, .14, .24)) * smooth(slow + .6 * mess, .2, .9)
    lip = np.exp(-((v - LIP - .010 * mess - .008 * fine) / (.014 + .012 * smooth(slow, -.6, 1))) ** 2) * smooth(slow + .5 * mess, -1.3, -.3)
    foam = np.clip(np.maximum.reduce([.80 * drawn, .92 * lace, .8 * rags, 1.1 * lip]), 0, 1)
    white = np.array(linear("#f3faf7")) * (1 + .05 * fine[..., None])
    look = base * (1 - foam[..., None]) + white * foam[..., None]
    save("wave_c.jpg", encode(np.clip(look, 0, 1)), 92)
    bumps("wave_n.jpg", foam * 2.2 + .35 * fine * foam + 1.6 * pull(cloud(n, 1.5, 4, 50, (1, 3), m=m)) * smooth(v, .1, .2) * (1 - smooth(v, .4, .5)) + 1.8 * cloud(n, 1.7, 3, 40, m=m), .30)
print("[bush] done")
