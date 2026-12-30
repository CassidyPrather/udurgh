"""A corner of Pink Hill Zone: hills somebody knitted, the tree they wound the yarn from, and a mender's house with
two needles through it. Pluck the warp.

After Cor's own world, github.com/CorVous/pink-hill-zone, a floating island of weavers, looked at for its shapes and colours;
everything here is made here."""
import bisect
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt

import flora
import furniture as f
import horizon
from kit import Room, mix, place, rgb

r = Room("PinkHillZone", seed=12)
rng = r.random
TAU = 2 * math.pi

# ---------------------------------------------------------------- what it is knitted from
# The pictures of wool are drawn by PinkHillZone/make_textures.py. The grey ones are lifted here, to be as light as white was.
lifted = lambda k, c="#ffffff": tuple(v * k for v in rgb(c))
strings = r.mat("strings", (2.3, 2.3, 2.3), tex="strings_cut", cutout=.45, gloss=.12, wrap=.9, sway=.06, twosided=True, relief=False)
r.mat("sky_teal", shader="Sky", props={
    "_Top": "#2f8494*0.85", "_Middle": "#6fb7b8*0.95", "_Low": "#f3cfae*1.08", "_Curve": 1.25, "_BakeBoost": 0.62,
    "_Clouds": "#ffe9da*0.95@0.7", "_CloudScale": 1.5, "_CloudSpeed": 0.012})
r.mat("hill", (1.24, 1.22, 1.24), tex="hill_big", tile=5.5, gloss=.08, relief=1.0, wrap=.4)
r.mat("knit", lifted(1.24), tex="knit", tile=.62, gloss=.08, relief=1.0, wrap=.5)
r.mat("woven", lifted(1.11), tex="woven", tile=.55, gloss=.08, relief=1.0, wrap=.5)
r.mat("yarn", lifted(1.15), tex="strand", tile=.30, gloss=.1, relief=1.0, wrap=.6)
r.mat("pile", lifted(1.25), tex="pile", tile=.42, gloss=.05, relief=1.0, wrap=.9)
r.mat("thread", lifted(1.22), tex="cord", tile=.042, gloss=.1, relief=False, wrap=.6)
r.mat("cord", lifted(1.25), tex="cord", tile=.36, gloss=.1, relief=1.0, wrap=.5)
r.mat("cord_fine", lifted(1.25), tex="cord", tile=.10, gloss=.1, relief=.8, wrap=.5)
r.mat("bone", "#ffffff", gloss=.55)
r.mat("lit_paper", "#3a2412", glow="#ffb863", power=.95)
r.mat("bark_plum", lifted(1.15, "#6d4a78"), tex="strand", tile=1.0, gloss=.18, relief=1.3)
r.mat("bark_gold", lifted(1.15, "#dcae6c"), tex="strand", tile=1.0, gloss=.2, relief=1.3)
r.mat("bark_rose", lifted(1.15, "#b0544c"), tex="strand", tile=1.0, gloss=.18, relief=1.3)

ROSE, WINE, BLUSH, PLUM, SAGE, GOLD, RED = "#c9547a", "#8f2c4e", "#e3a9b6", "#5b3a6b", "#94a782", "#d9a548", "#cc4a4a"
THREADS = (ROSE, WINE, GOLD, BLUSH, PLUM, RED, SAGE)
ROUND = dict(smooth_angle=80)


# ---------------------------------------------------------------- how it is knitted
def smooth(points, steps=6):
    """The line through some points, or through tuples of any length: a radius can come along as a fourth number."""
    pts, out = [tuple(q) for q in points], []
    for i in range(len(pts) - 1):
        four = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*four)))
    return out + [pts[-1]]


def limb(p, points, mat, steps=4, seg=12, **kw):
    """points are (x, y, z, radius)."""
    line = smooth(points, steps)
    p.tube([q[:3] for q in line], [max(.004, q[3]) for q in line], mat, seg=seg, **kw)
    return line


def hoop(p, points, thick, mat, axis=(0, 1, 0), seg=6, **kw):
    """A cord that joins up with itself, lying about axis."""
    pts, axis = [Vector(q) for q in points], Vector(axis).normalized()
    n, b = len(pts), bmesh.new()
    uv, tile = b.loops.layers.uv.new("UVMap"), r.tile(mat)
    rings, run = [], [0]
    for i, q in enumerate(pts):
        d = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        side = axis.cross(d).normalized()
        up = d.cross(side)
        rings.append([b.verts.new(q + (side * math.cos(a) + up * math.sin(a)) * thick) for a in (TAU * k / seg for k in range(seg))])
        run.append(run[-1] + (pts[(i + 1) % n] - q).length)
    long, wide = max(1, round(run[-1] / tile)) / run[-1], max(1, round(TAU * thick / tile))
    for i in range(n):
        for k in range(seg):
            j, m = (k + 1) % seg, (i + 1) % n
            face = b.faces.new([rings[i][k], rings[i][j], rings[m][j], rings[m][k]])
            for l, (a, v) in zip(face.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (a / seg * wide, run[v] * long)
    return p._take(b, mat, Matrix(), uv="keep", **kw)


def round_limb(p, centre, along, radius, thick, colour, mat="cord", n=18, seg=6, tilt=0.0):
    """A binding pulled tight round a limb. Gives the line it takes."""
    d = Vector(along).normalized()
    side = d.cross(Vector((.31, .2, .93))).normalized()
    up = d.cross(side)
    c = Vector(centre)
    reach = radius + thick * .55
    line = [c + (side * math.cos(a) + up * math.sin(a)) * reach + d * tilt * math.sin(a) for a in (TAU * k / n for k in range(n))]
    hoop(p, line, thick, mat, d, seg, colour=colour)
    return line


def knot(p, at, out, down, thick, colour, mat="cord"):
    """Where a binding is tied: over, under, and two ends that hang and have begun to fray."""
    at, out, down = Vector(at), Vector(out).normalized(), Vector(down).normalized()
    side, t = out.cross(down).normalized(), thick
    middle = at + out * t * .55
    hoop(p, [middle + (out * math.cos(a) + (down - side * .35).normalized() * math.sin(a)) * t * 1.55 for a in (TAU * k / 10 for k in range(10))], t * .92, mat, side + down * .35, seg=6, colour=colour)
    for s in (-1, 1):
        ends = [at + out * a * t + side * s * b * t + down * c * t for a, b, c in ((.5, .2, .2), (1.2, 1.3, .9), (1.1, 1.9 + .3 * s, 3.4), (.95, 1.5, 5.8 + 1.4 * s), (.95, 1.4, 6.7 + 1.4 * s))]
        p.tube(smooth(ends, 2), [t * k for k in (.9, .9, .9, .88, .86, .85, .92, 1.15, .55)], mat, seg=6, colour=colour)


def coil(p, points, thick, middle, mat, colour):
    """A course of rope that lies level: round where people see it, and plain on the side towards the middle."""
    pts = [Vector(q) for q in points]
    around, tile, b = max(1, round(TAU * thick / r.tile(mat))), r.tile(mat), bmesh.new()
    uv, sides_ = b.loops.layers.uv.new("UVMap"), (-100, -70, -42, -14, 14, 42, 70, 100, 150, 210)
    rings, run = [], [0]
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        out = Vector((0, 1, 0)).cross(d).normalized()
        out = out if out.dot(q - Vector(middle)) > 0 else -out
        up = Vector((0, 1, 0))
        rings.append([b.verts.new(q + (out * math.cos(math.radians(a)) + up * math.sin(math.radians(a))) * thick) for a in sides_])
        run.append(run[-1] + (pts[min(i + 1, len(pts) - 1)] - q).length)
    n = len(sides_)
    for i in range(len(pts) - 1):
        for k in range(n):
            j = (k + 1) % n
            face = b.faces.new([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]])
            for l, (a, v) in zip(face.loops, ((sides_[k], i), (sides_[j] + 360 * (j == 0), i), (sides_[j] + 360 * (j == 0), i + 1), (sides_[k], i + 1))):
                l[uv].uv = (a / 360 * around, run[v] / tile)
    for ring in (rings[0], rings[-1]):
        b.faces.new(ring)
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, mat, Matrix(), uv="keep", colour=colour, soft_to=80)


def wind(p, since, k=1.0, turned=True):
    """The wool goes round and round a stick and not along it, and is k times as fine as the bark of a tree."""
    p.bm.faces.ensure_lookup_table()
    for face in p.bm.faces[since:]:
        for l in face.loops:
            l[p.uv].uv = (l[p.uv].uv.yx if turned else l[p.uv].uv) * k


def tassel(p, at, long, colour, tie=GOLD, lean=(0, 0), thick=1.0):
    """Ends of wool, tied off below the head."""
    at, k_ = Vector(at), long / .17 * thick
    down = Vector((lean[0], -long, lean[1]))
    neck = (at + down * .27).y
    p.tube([at + down * k for k in (0, .10, .27, .40, 1)], [.007 * k_, .018 * k_, .010 * k_, .019 * k_, .026 * k_], "yarn", seg=5, colour=lambda c: tie if abs(c.y - neck) < long * .05 else colour)


def slab(p, point, nu, nv, mat, thick, uv_scale, **kw):
    """Cloth with two sides and an edge. The side that faces is the one Part.sheet would draw."""
    front = [[Vector(point(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    back = []
    for i in range(nu + 1):
        line = []
        for j in range(nv + 1):
            du = front[min(nu, i + 1)][j] - front[max(0, i - 1)][j]
            dv = front[i][min(nv, j + 1)] - front[i][max(0, j - 1)]
            n = dv.cross(du)
            line.append(front[i][j] - (n.normalized() * thick if n.length > 1e-9 else Vector((0, 0, 0))))
        back.append(line)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    v0, v1 = ([[b.verts.new(q) for q in line] for line in side] for side in (front, back))

    def face(corners):
        made = b.faces.new([side[i][j] for side, i, j in corners])
        for l, (_, i, j) in zip(made.loops, corners):
            l[uv].uv = i / nu * uv_scale[0], j / nv * uv_scale[1]
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            face([(v0, *c) for c in q])
            face([(v1, *c) for c in q[::-1]])
    for i in range(nu):
        face([(v0, i, 0), (v0, i + 1, 0), (v1, i + 1, 0), (v1, i, 0)])
        face([(v0, i + 1, nv), (v0, i, nv), (v1, i, nv), (v1, i + 1, nv)])
    for j in range(nv):
        face([(v0, 0, j + 1), (v0, 0, j), (v1, 0, j), (v1, 0, j + 1)])
        face([(v0, nu, j), (v0, nu, j + 1), (v1, nu, j + 1), (v1, nu, j)])
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    return p._take(b, mat, Matrix(), uv="keep", **kw)


def dye(p, since, tint):
    """Colours whole faces, so that an edge between two colours is an edge."""
    p.bm.faces.ensure_lookup_table()
    for face in p.bm.faces[since:]:
        c = rgb(tint(face.calc_center_median()))
        for l in face.loops:
            l[p.col] = (*c, l[p.col][3])


def burst(p, at, size, rng, count=26, colour=ROSE, tip=BLUSH, up=0.0, cells=(0, 3), heart=0.0, more=0):
    """String leaves, all from one knot. heart: how big a ball of wool the knot is, so that a crown has a shape from far
    off, light above and dark beneath, and not only a haze of ends."""
    if heart:
        shade, reach = mix(colour, "#5a1c3c", .35), size * heart
        p.ball(reach, at, "pile", seg=6, rough=.16, colour=lambda c: mix(shade, tip, .62 * max(0, min(1, .5 + (c.y - at[1]) / reach * .55)) ** 1.3))
    else:
        p.ball(size * .08, at, "yarn", seg=4, colour=mix(colour, "#201018", .3))
    for i in range(count + more):
        if i == count:
            rng = random.Random(round(sum(at) * 1e5))      # these few came later, and nothing that grows after them is to move
        y = 1 - 2 * (i + .5) / (count + more)
        y = y + (1 - y) * up
        d = Vector((0, y, 0))
        pitch, yaw = -math.degrees(math.asin(max(-1, min(1, d.y)))), i * 137.508 + rng.uniform(-9, 9)
        s = size * rng.uniform(.82, 1.16)
        c = mix(mix(colour, tip, max(0, min(1, .10 + .30 * (y + 1) + rng.uniform(-.12, .2)))), "#3a1030", .4 * max(0, -y))
        root = tuple(q + rng.uniform(-.045, .045) for q in at)
        flora.leaf(p, root, (pitch + rng.uniform(-8, 8), yaw, rng.uniform(-70, 70)), s, s * .95, strings, mix(c, "#4a1830", .22), bend=.16, fold=.10,
                   tip=mix(c, tip, .3), sway=.8, nu=1, nv=2, cell=rng.choice(cells))


def flower(p, at, size, colour, heart=GOLD, rot=(0, 0, 0)):
    """Five crocheted petals and a button."""
    m = place(at, rot)
    for i in range(5):
        a = TAU * i / 5
        turn_ = m @ Matrix.Rotation(a, 4, "Y")

        def petal(u, v):
            wide = (.10 + .34 * math.sin(math.pi * min(1, .12 + .80 * v)) ** .7) * (1 if v < 1 else .75)
            t = (u - .5) * 2
            return turn_ @ Vector((t * wide * size, size * (.10 + .16 * v * v + .10 * t * t * v + .07 * t), size * (.08 + .98 * v - .10 * t * t * v)))
        slab(p, petal, 2, 3, "yarn", size * .09, (.5, .6), colour=colour)
    p.lathe([(0, .02), (.24, .06), (.27, .15), (.17, .27), (0, .31)], at, "yarn", 10, rot, scale=(size, size, size), colour=heart)


r.mat("petal", (1.66, 1.66, 1.66), tex="strand", tile=.16, gloss=.08, relief=.8, wrap=.8, sway=.02, twosided=True)


def bloom(p, foot, tall, size, colour, heart, lean, yaw):
    """A flower that there can be a lot of."""
    foot, y_ = Vector(foot), math.radians(yaw)
    head = foot + Vector((math.sin(y_) * lean * tall, tall, math.cos(y_) * lean * tall))
    p.tube([foot - Vector((0, .04, 0)), foot.lerp(head, .55) - Vector((math.sin(y_), 0, math.cos(y_))) * lean * tall * .12, head], [size * .13, size * .11, size * .10], "petal", seg=5, caps=False, colour=SAGE)
    m_ = place(tuple(head), (math.degrees(math.atan(lean * 1.3)), yaw, 0))

    def petals(u, v):
        # Twenty places round: to each of five petals a gap, a shoulder, the tip and a shoulder.
        k, a = round(u * 20) % 4, TAU * u
        out = size * v * ((.44, .90, 1.06, .90)[k] if v > .6 else 1)
        return m_ @ Vector((math.sin(a) * out, size * (.10 + .26 * v ** 2 - (.10 if k == 0 else 0) * v), math.cos(a) * out))
    since = m_.to_translation()
    p.sheet(petals, 20, 2, "petal", uv_scale=(5, .5), colour=lambda c: mix(mix(colour, "#8a2f54", .3), colour, min(1, (c - since).length / size * 1.25)))
    p.ball(size * .27, tuple(m_ @ Vector((0, size * .14, 0))), "petal", (1, .7, 1), seg=5, colour=heart)


# ---------------------------------------------------------------- the lie of the land
TREE, HARP, HOUSE = (1.6, 11.5), (-3.4, 7.0), (6.2, 4.3)
HOUSE_YAW = -74


def round_tree(degrees, away):
    return TREE[0] + math.sin(math.radians(degrees)) * away, TREE[1] + math.cos(math.radians(degrees)) * away


LOOMS = [(205, 3.2, 3.0, (WINE, ROSE, GOLD, BLUSH)), (120, 2.6, 2.5, (PLUM, "#b85a3f", SAGE, WINE))]
POUFS = [(-2.0, 9.5, .42), (-3.4, 10.3, .5), (-5.5, 8.7, .46), (2.5, 5.0, .4)]
# (x, z, how far it is flat, how far it takes to join the hill, how high)
PADS = [(*TREE, 2.3, 3.0, .42), (*HARP, 1.5, 1.8, .16), (*HOUSE, 2.3, 2.4, .12), (*round_tree(205, 4.6), 1.9, 1.5, .14), (*round_tree(120, 4.6), 1.6, 1.6, .34)]
PADS += [(x, z, rad * 1.05, .9, None) for x, z, rad in POUFS]


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def rough(x, z):
    away = math.hypot(x, z - 10)
    edge = max(0, away - 12)
    h = .95 * flora.bumps(x, z, .11, 2) + .26 * flora.bumps(x, z, .33, 5) + .15 + .135 * edge ** 1.45
    # The valley ends in a row of round tops, each its own height, and goes down behind them.
    a = math.atan2(x, z - 10)
    h += (1.5 * math.sin(a * 3 + 1.1) + .9 * math.sin(a * 7 + 2.3)) * ease(edge / 9)
    over = max(0, away - 21.2 - 1.1 * math.sin(a * 5 + .4))
    return h - .30 * over ** 2 - .30 * over


def lie(x, z, pads):
    h = rough(x, z)
    for cx, cz, flat, blend, y in pads:
        d = math.hypot(x - cx, z - cz)
        if d < flat + blend:
            y = lie(cx, cz, PADS[:5]) if y is None else y
            h = y + (h - y) * ease((d - flat) / blend)
    # The doorstep, dead flat, and the way in.
    d = math.hypot(max(0, abs(x) - 1.15), max(0, z - 2.9, -.9 - z))
    return h * ease(d / 2.6)


def rows(c):
    # The rows follow the hill rather than the compass.
    return c.x + .5 * flora.bumps(c.x, c.z, .13, 4), c.z + c.x * .3 + 1.7 * flora.bumps(c.x, c.z, .12, 9) + c.y * .8


def dyed(c):
    """No two skeins came out of the pot the same: apricot in some places, lilac in others, dark where it lies low."""
    slow, quick = flora.bumps(c.x, c.z, .083, 21), flora.bumps(c.x, c.z, .19, 33)
    out = (.84, .83, .84)
    for amount, to in ((2.3 * slow - .1, (1, .84, .52)), (-2.3 * slow - .1, (.66, .62, .95)), (2.2 * quick - .35, (.60, .40, .52)), (-2.2 * quick - .4, (1, .97, .92))):
        out = mix(out, to, .85 * max(0, min(1, amount)))
    return out


def spread(t):
    t = 2 * t - 1
    return 26 * (.55 * t + .45 * t ** 3)


GRID = 72
LINE = [spread(i / GRID) for i in range(GRID + 1)]
LAND = [[lie(x, 10 + z, PADS) for z in LINE] for x in LINE]


def level(x, z):
    """Where the ground is, as it is drawn and not as it was meant."""
    x, z = max(-25.9, min(25.9, x)), max(-25.9, min(25.9, z - 10))
    i, j = bisect.bisect_right(LINE, x) - 1, bisect.bisect_right(LINE, z) - 1
    a, b = (x - LINE[i]) / (LINE[i + 1] - LINE[i]), (z - LINE[j]) / (LINE[j + 1] - LINE[j])
    lo, hi = (LAND[i + k][j] + (LAND[i + k][j + 1] - LAND[i + k][j]) * b for k in (0, 1))
    return lo + (hi - lo) * a


g = r.part("hills", solid=True, **ROUND)
g.sheet(lambda u, v: (LINE[round(u * GRID)], LAND[round(u * GRID)][round(v * GRID)], 10 + LINE[round(v * GRID)]), GRID, GRID, "hill", uv_all=rows, colour=dyed)
bmesh.ops.delete(g.bm, geom=[face for face in g.bm.faces if math.hypot(face.calc_center_median().x, face.calc_center_median().z - 10) > 24.4], context="FACES")          # past the tops of them, where they go down again
r.sky(63, "sky_teal", 0.85, (0, -2, 10), segments=36).rig["lm"] = .015
# Three more rows of hills behind, in the same stripes, that the air has more and more of: pink, then mauve, then nearly blue.
AIR = horizon.linear("#f3cfae", 1.08)
far = horizon.Far(r, "far_hills", AIR, 1.0, seed=6)


def domes(seed, many, tall, low):
    """The outline of a row of round hills, one behind another, as a height for every direction."""
    dice = random.Random(seed)
    hills = [((i + dice.uniform(-.3, .3)) * 360 / many, dice.uniform(.55, 1) * tall, dice.uniform(.62, 1.05) * 360 / many) for i in range(many)]

    def top(deg):
        best = low
        for at, high, wide in hills:
            off = abs((deg - at + 180) % 360 - 180) / wide
            if off < 1:
                best = max(best, low + (high - low) * (1 - off ** 2.2) ** .8)
        return best
    return top


for away, top, stripes, haze, trees in (
        (49, domes(4, 9, 21.5, 10.5), ("#5f57ad", "#7a66b8", "#4f55a4", "#8f6fb4"), 0, 0),
        (40.5, domes(9, 11, 15.2, 7.6), ("#a02a7c", "#c04a90", "#6f2a7e", "#b03a80", "#d0668c"), 0, 13),
        (32, domes(2, 12, 10.2, 5.4), ("#b8244f", "#d85a78", "#7a1240", "#d08a24", "#b02a56", "#de7f92", "#5a1244"), 0, 24)):
    n, m = 90, 7
    turn = [360 * i / n for i in range(n)]
    out = lambda a, d: (math.sin(math.radians(a)) * d, 10 + math.cos(math.radians(a)) * d)
    lines, tints = [], []
    for j in range(m + 1):
        k = j / m
        row = []
        for a in turn:
            x, z = out(a, away + 3.4 * k ** 1.5)
            row.append((x, top(a) * (.20 + .80 * math.sin(k * math.pi / 2)) if j else -5.0, z))      # the foot is out of sight, even over the lowest place
        lines.append(row)
        # The bands sag between one hill and the next, as knitting does.
        tints.append([horizon.blend(stripes[math.floor(j * 1.0 + 1.3 * math.sin(math.radians(a * 3 + away))) % len(stripes)], AIR, haze + .22 * (1 - k)) for a in turn])
    far.strip(lines, tints, closed=True)
    for i in range(trees):
        a = 360 * (i + far.rng.uniform(-.42, .42)) / trees
        x, z = out(a, away + 1.6)
        high = far.rng.uniform(2.6, 4.6) * away / 32
        far.fir((x, top(a) * .90 - .3, z), (0, 2, 10), high, high * far.rng.uniform(.24, .32), rgb("#123f3c"), rgb("#4f9480"), tiers=5, tips=3)
far.done()
# They are knitted too, in stitches a good metre wide: with nothing on them they looked like sand.
r.rig["materials"]["far_hills"].update(glowtex="knit_c", relief=False, power=2.13)
for face in far.part.bm.faces:
    q = face.calc_center_median()
    away, middle = math.hypot(q.x, q.z - 10), math.atan2(q.x, q.z - 10)
    round_ = 17 if away < 37.5 else 21 if away < 46 else 25
    for l in face.loops:
        c = l.vert.co
        a = middle + (math.atan2(c.x, c.z - 10) - middle + math.pi) % TAU - math.pi
        l[far.part.uv].uv = (a / TAU * round_, c.y / 9 + .06 * math.sin(a * 7))

# ---------------------------------------------------------------- the way in: a hut that is one long coil of rope
hut = r.part("hut", solid=True, **ROUND)
plan = [(.93, -.02), (1.30, .05), (1.62, -.22), (1.80, -.95), (1.66, -1.80), (1.05, -2.42), (0, -2.62)]
plan = plan + [(-x, z) for x, z in plan[-2::-1]]  # its ends go into the posts of the door
COIL, STEP = .138, .2385


def course(i):
    y, k = .12 + i * STEP, .13 * math.sin(math.pi * (i + 1) / 18) ** .8
    n = len(plan)
    out = []
    for j, (x, z) in enumerate(plan):
        loose = math.sin(math.pi * j / (n - 1)) ** .6
        out.append((x * (1 + k * loose) + (.03 * math.sin(i * 2.1 + j) * loose), y + .009 * math.sin(i * 1.7 + j * .9) * loose, z + (z - -.6) * k * loose * .6))
    # No two ends in one plane, one above another.
    for end in (0, -1):
        x, y_, z = out[end]
        out[end] = (math.copysign(.946 + .013 * (i % 2), x), y_, z)
    return out


HUT = (WINE, ROSE, GOLD, ROSE, PLUM, BLUSH, RED, SAGE, WINE, GOLD, ROSE, PLUM, BLUSH, RED)
for i in range(14):
    coil(hut, [q[:3] for q in smooth(course(i), 3)], COIL, (0, .12 + i * STEP, -1.1), "cord", HUT[i])
# A flat place for the bolt, on two battens let into the coils: nothing screws to wool.
STRAWY = "#e2c08a"
board = r.part("lock_board", smooth_angle=40)
for x in (-1.205, -1.035):
    board.box((.036, .27, .11), (x, 1.18, .144), "bark_plum", bevel=.006)
board.box((.29, .21, .024), (-1.12, 1.18, .210), "bark_rose", bevel=.007, segments=2)
wind(board, 0, 3, turned=False)
# It is sewn on: a cross through four holes at each corner, and every batten lashed to the coil behind it.
for x, y, c in ((-1.243, 1.263, GOLD), (-.997, 1.263, SAGE), (-1.243, 1.097, BLUSH), (-.997, 1.097, GOLD)):
    for s in (-1, 1):
        board.tube([(x - .0105, y - .0105 * s, .2205), (x - .006, y - .006 * s, .2262 + .0008 * s), (x + .006, y + .006 * s, .2262 + .0008 * s), (x + .0105, y + .0105 * s, .2205)], .0030, "thread", seg=5, colour=c)
for x in (-1.205, -1.035):
    for y in (1.056, 1.298):
        for k in range(1):
            hoop(board, [(x + sx * .0215, y + .0105 * k - .004 * sx, z) for sx, z in ((-1, .110), (-1, .160), (-1, .200), (-.6, .2035), (.6, .2035), (1, .200), (1, .160), (1, .110), (0, .100))], .0085, "cord_fine", (0, 1, 0), seg=5, colour=STRAWY)
r.spot("lock", (-1.12, 1.18, .2225), (0, 0, 0), name="lock")
eaves = [(q[0], q[1]) for q in smooth([(x * 1.04, z) for x, _, z in course(12)] + [(1.0, .02), (.93, -.02)], 3)]
eaves = [q for q in eaves if not (abs(q[0]) < .95 and q[1] > -.5)]
closed = eaves + [(-.95 + 1.9 * i / 8, .09) for i in range(1, 8)][::1]
hoop(hut, [(x * .98, 3.455, (z + 1.3) * .98 - 1.3) for x, z in closed], COIL, "cord", seg=7, colour=ROSE)
# Its roof is a piece of the hill, cut round, laid over and tied down.
roof = r.part("hut_roof", smooth_angle=60)
RISE, PEAK = 3.62, (0, -1.38)
around = len(closed)


def thatch(u, v):
    a = TAU * u
    rx, rz = 2.44, 1.90
    # Squarer at the bottom, to cover the corners of the hut, and round by the top.
    square = 2 + 1.4 * (1 - v)
    corner = (abs(math.sin(a)) ** square + abs(math.cos(a)) ** square) ** (-1 / square)
    out = (1 - v) ** .82 * corner
    fold = 1 + (.035 * math.sin(a * 9) + .03 * math.sin(a * 5 + 1)) * (1 - v)
    y = RISE + 1.15 * v ** 1.25 + .20 * v ** 6 + (.05 * math.sin(a * 4 + .7) - .10 * (1 - v) ** 5) * (1 - v)
    return PEAK[0] + .10 * v + math.sin(a) * rx * out * fold, y, PEAK[1] + math.cos(a) * rz * out * fold




def up_roof(c):
    """How far up the roof a place on it is, 0 to 1."""
    x, z = c.x, c.z - PEAK[1]
    a = math.atan2(x / 2.44, z / 1.90) / TAU
    lo, hi = 0.0, 1.0
    for _ in range(12):
        mid = (lo + hi) / 2
        q = thatch(a, mid)
        lo, hi = (mid, hi) if math.hypot(q[0], q[2] - PEAK[1]) > math.hypot(x, z) else (lo, mid)
    return lo


# The last coil is the one the roof lies on.
last = []
for i in range(40):
    v = 0.0
    while thatch(i / 40, v)[1] < 3.80:
        v += .01
    x, y, z = thatch(i / 40, v)
    last.append((x * .985, y - .152, (z - PEAK[1]) * .985 + PEAK[1]))
hoop(hut, last, COIL, "cord", seg=7, colour=GOLD)
slab(roof, lambda u, v: thatch(1 - u, v * .97), 40, 8, "knit", .05, (18, 4), colour="#ffffff")
LAYERS = (ROSE, ROSE, PLUM, BLUSH, BLUSH, ROSE, WINE, WINE, ROSE, BLUSH, PLUM, ROSE)
dye(roof, 0, lambda c: LAYERS[int(12 * max(0, min(.999, up_roof(c))))])
hoop(roof, [tuple(Vector(thatch(i / 54, 0)) + Vector((0, .0, 0))) for i in range(54)], .062, "cord", seg=8, colour=GOLD)
top = tuple(Vector(thatch(0, 1)) + Vector((0, .20, 0)))
roof.ball(.19, top, "pile", seg=14, rough=.12, colour="#c08a34")
burst(roof, top, .30, rng, 60, "#e2a443", "#ffe9ac")
for i in range(0, 54, 2):
    q = Vector(thatch((i + .5) / 54, 0))
    tassel(roof, q - Vector((0, .035, 0)), .21, THREADS[i // 2 % 7], THREADS[(i // 2 + 2) % 7], (q.x * .02, (q.z + 1.4) * .02), 1.1)
frame = r.doorframe("bark_gold", "brass")
for face in frame.bm.faces:
    # The strands run along the lintel, not up it.
    if face.calc_center_median().y > 3.05:
        for l in face.loops:
            l[frame.uv].uv = l[frame.uv].uv.yx

# ---------------------------------------------------------------- the tree
# Five trunks wound round one another, which is how you make rope and also this.
tx, tz = TREE
ty = level(tx, tz)
BARK = ("bark_plum", "bark_gold", "bark_rose", "bark_plum", "bark_gold")
SKIN = {"bark_plum": "#6d4a78", "bark_gold": "#dcae6c", "bark_rose": "#b0544c"}
TALL = 6.9
WAYS = (185, 225, 316, 35, 104)      # where each goes once it lets go of the others: two of them hold up each loom


def girth(h):
    return .20 + .36 * (1 - h) ** 1.15 + .10 * max(0, 1 - h / .12) ** 2


def trunk(i, h):
    a = TAU * i / 5 + h * 3.0
    out = 1.60 * girth(max(h, .12)) + 1.05 * max(0, 1 - h / .36) ** 2 + .50 * max(0, (h - .72) / .28) ** 2
    return Vector((math.sin(a) * out, -.55 + h * (TALL + .55), math.cos(a) * out))


t = r.part("loom_tree", (tx, ty, tz), solid=True, **ROUND)
crown = r.part("crown", (tx, ty, tz), lm=0, **ROUND)
polar = lambda deg, out, y: (math.sin(math.radians(deg)) * out, y, math.cos(math.radians(deg)) * out)
boughs = []
for i in range(5):
    stem = [(*trunk(i, k / 15), girth(k / 15)) for k in range(16) if k in (0, 1, 2, 3, 5, 7, 9, 11, 13, 14, 15)]
    stem = [(*(trunk(i, 0) + (trunk(i, 0) - trunk(i, .05)).normalized() * .5), girth(0) * 1.05)] + stem
    top = trunk(i, 1)
    here = math.degrees(math.atan2(top.x, top.z)) % 360
    turn = (WAYS[i] - here + 180) % 360 - 180
    far = (6.3, 6.5, 6.1, 6.6, 6.2)[i]
    way = [(*polar(here + turn * k, d, TALL + y), g_) for k, d, y, g_ in ((.30, 1.75, .75, .175), (.75, 3.2, 1.25, .14), (1, 4.85, 1.45, .10), (1.04, far, 2.05, .035))]
    t.tube([q[:3] for q in smooth(stem + way[:1], 2)], [q[3] for q in smooth(stem + way[:1], 2)], BARK[i], seg=13)
    # The bough is let into the end of the trunk, and bound there.
    thin = [(*q[:3], q[3] * k) for q, k in zip([stem[-1]] + way, (.9, .93, 1, 1, 1))]
    boughs.append((i, limb(crown, thin, BARK[i], steps=5, seg=8)))
    for k in (-.7, .7):
        d = (Vector(way[1][:3]) - Vector(stem[-1][:3])).normalized()
        round_limb(crown, Vector(way[0][:3]) + d * (.05 * k - .01), d, .178, .03, (GOLD, WINE, SAGE, RED, PLUM)[i], n=12, seg=4)
# Two more, out of the sides of those.
for i, fork, deg, far in ((4, .36, 136, 5.6), (3, .30, 68, 6.0), (2, .34, 278, 5.9)):
    whole = boughs[i][1]
    root = whole[int(len(whole) * fork)]
    a0, d0 = math.degrees(math.atan2(root[0], root[2])), math.hypot(root[0], root[2])
    turn = (deg - a0 + 180) % 360 - 180
    y = root[1]
    boughs.append((i, limb(crown, [(*root[:3], root[3] * .8), (*polar(a0 + turn * .45, d0 + 1.0, y + .30), .095), (*polar(deg, 4.75, y + .72), .072), (*polar(deg + turn * .06, far, y + 1.25), .028)], BARK[i], steps=5, seg=7)))
# Roots, which go along the top for a while before they go in.
for i in range(5):
    foot = trunk(i, .10)
    a0 = math.degrees(math.atan2(foot.x, foot.z))
    for k, (off, far, g_) in enumerate(((-16, 2.9, .17), (24, 2.3, .13))):
        # They start well inside the trunk, or the end of one shows as a cut.
        x, _, z = polar(a0 + off * .2, foot.xz.length - .12, 0)
        line = [(x, level(tx + x, tz + z) - ty + g_ * .3 + .74, z, g_ * .07)]
        for s in range(7):
            q = s / 6
            d = foot.xz.length + .10 + far * q
            x, _, z = polar(a0 + off * (.3 + q) + 8 * math.sin(q * 4 + i * 2 + k) * q, d, 0)
            thick = g_ * (1 - q) ** .8 + .03
            y = level(tx + x, tz + z) - ty + thick * .30 + .02 * math.sin(q * 7 + i)
            line.append((x, y + .40 * (1 - q) ** 7 - .16 * ease((q - .55) / .45), z, thick * (1 + .3 * (1 - q) ** 5) * (1 if s else .62)))
        limb(t, line, BARK[i], steps=2, seg=8)
# Tied: each trunk by itself near the ground, then all of them together with a rope that touches only the ones it can reach.
for i in range(5):
    for k, h in enumerate((.17, .235, .30)):
        h += .012 * ((i * 7 + k * 3) % 5)
        c = trunk(i, h)
        up_, tint_ = (trunk(i, h + .02) - trunk(i, h - .02)).normalized(), THREADS[(i * 3 + k * 2) % 7]
        line = round_limb(t, c, up_, girth(h), .042 - .006 * k, tint_, n=22, seg=6, tilt=.05 * (1 if k % 2 else -1))
        if k == 1:
            # Tied on the outside, a little to one side.
            q = max(line, key=lambda q: Vector((q.x + q.z * .4, 0, q.z - q.x * .4)).length)
            knot(t, q + (q - c).normalized() * .01, q - c, -up_, .036, tint_)


def girdle(h, tilt, face):
    """The hull of the five trunks where a tilted plane cuts them."""
    dots = []
    for i in range(5):
        for step in range(5):
            hh = h + (step - 2) * .02
            c = trunk(i, hh)
            if abs(hh - h) > .021:
                continue
            for k in range(14):
                a = TAU * k / 14
                dots.append((c.x + math.cos(a) * girth(hh), c.z + math.sin(a) * girth(hh)))
    dots = sorted(set(dots))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    hull = []
    for run in (dots, dots[::-1]):
        part = []
        for q in run:
            while len(part) > 1 and cross(part[-2], part[-1], q) <= 0:
                part.pop()
            part.append(q)
        hull += part[:-1]
    y = trunk(0, h).y
    out = []
    for a, b in zip(hull, hull[1:] + hull[:1]):
        n = max(1, round(math.dist(a, b) / .11))
        out += [(a[0] + (b[0] - a[0]) * k / n, y + tilt * math.sin(math.atan2(a[1] + (b[1] - a[1]) * k / n, a[0] + (b[0] - a[0]) * k / n) + face), a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


for k, (h, tilt, c) in enumerate(((.42, .16, GOLD), (.47, -.12, RED), (.55, .15, SAGE), (.63, -.16, BLUSH), (.70, .12, GOLD))):
    line = [Vector(q) for q in girdle(h, tilt, k * 1.9)[::-1]]
    hoop(t, line, .036, "cord", seg=7, colour=c)
    if k == 2:
        q = max(line, key=lambda q: q.x * .3 - q.z)      # where people come from
        knot(t, q, (q.x, 0, q.z), (q.x * .16, -1, q.z * .16), .034, c)
# String leaves, on twigs, on the boughs.
loose_ends = []
for n, (i, whole) in enumerate(boughs):
    size = len(whole)
    for k in range(5):
        f0 = (.40, .55, .70, .84, .97)[k]
        q = whole[min(size - 1, int(size * f0))]
        a = math.degrees(math.atan2(q[0], q[2])) + (55 if k % 2 else -55) * (1 - .5 * f0) + rng.uniform(-12, 12)
        ln = rng.uniform(.8, 1.25) * (1.1 - .3 * f0)
        dx, dz = math.sin(math.radians(a)), math.cos(math.radians(a))
        rise = rng.uniform(.45, .85)
        mid = (q[0] + dx * ln * .55, q[1] + rise * .35, q[2] + dz * ln * .55)
        end = (q[0] + dx * ln, q[1] + rise, q[2] + dz * ln)
        limb(crown, [(*q[:3], min(q[3] * .7, .05)), (*mid, .032), (*end, .014)], BARK[i], steps=2, seg=5)
        # Rose for the most part, with coral, orchid and a little sage in it.
        c, c2 = (("#e04a74", "#ffa6b6"), ("#d2488a", "#fbaecf"), ("#a9bc88", "#eef0c6"), ("#ea7058", "#ffc8a2"), ("#e04a74", "#ffb0ba"), ("#b95aac", "#efbbe4"), ("#d2488a", "#ffbccb"))[(n * 5 + k * 3) % 7]
        burst(crown, end, rng.uniform(1.38, 1.74), rng, 17, c, c2, up=.03, heart=.40, more=2)
        if k % 2 == 0:
            burst(crown, mid, rng.uniform(1.12, 1.38), rng, 11, mix(c, "#8a2a50", .2), c2, more=2, up=.06, heart=0 if k == 2 else .36)
        loose_ends.append((end, c))

# ---------------------------------------------------------------- the looms: a warp hung from the boughs, and cloth on its way up it
THREAD, ROW = .55 / 24, .55 / 30      # one rib of the cloth, and two picks of the weft: the least that can be another colour


def hare(x, y):
    """It sits up, with its back to the left. What colour it is at a place, if it is there at all; metres from its middle, at the foot."""
    def inside(cx, cy, rx, ry, lean=0.0):
        a, dx, dy = math.radians(lean), x - cx, y - cy
        return ((dx * math.cos(a) + dy * math.sin(a)) / rx) ** 2 + ((dy * math.cos(a) - dx * math.sin(a)) / ry) ** 2
    if math.hypot(x - .145, y - .335) < .016:
        return "#4a2a58"
    if min(inside(.075, .500, .013, .075, 8), inside(.150, .500, .010, .070, -7)) < 1:
        return "#e3a0ae"
    haunch = inside(-.085, .125, .135, .128)
    if .78 < haunch < 1.12 and x > -.04 and y > .06:
        return "#dcbfae"
    if min(haunch, inside(.060, .175, .092, .165, 12), inside(.118, .322, .084, .066, -12), inside(.070, .490, .032, .112, 8), inside(.150, .490, .029, .106, -7),
           inside(.115, .028, .075, .030), inside(-.03, .024, .150, .026)) < 1:
        return "#fbf3e4"
    return "#ffffff" if math.hypot(x + .225, y - .115) < .042 else None


def picture(n, x, y, wide, cols):
    """What they are weaving: these hills, by day on the large loom and by night on the small one. It goes up in steps of a stitch."""
    if abs(x) > wide / 2 - .13:
        return (cols[0], cols[2])[math.floor(y / .1375 + (.5 if x > 0 else 0)) % 2] if abs(x) < wide / 2 - .065 else cols[0]
    if y < .245:
        return cols[0]
    if y < .43:
        k = abs((x / .275) % 1 - .5) * 2
        return (GOLD if n == 0 else BLUSH_DARK) if y - .27 < .13 * k else (WINE if n == 0 else PLUM)
    if y < .475:
        return "#f0dcc0"
    # Hills, one behind another, as they are from here: how high, how they roll, their colour and the colour of their edge.
    hills = (((.70, .10, 2.3, 2.0), "#7f9a72", "#a9bb8c"), ((1.02, .15, 2.9, .3), "#d9a548", "#f0cd7c"), ((1.36, .20, 1.9, 4.4), WINE, ROSE), ((1.70, .20, 2.6, 2.6), "#dd7ba6", "#f3b9c6"),
             ((2.02, .20, 1.7, .4), "#8a6aa6", "#b79ac6")) if n == 0 else (((.72, .09, 2.6, 1.0), "#4f7564", "#7fa283"), ((1.02, .14, 2.2, 3.3), "#b85a3f", "#e39a62"), ((1.36, .16, 2.9, .2), "#7a3458", "#b4597c"))
    here = [base + tall_ * math.sin(x * fast + off) for (base, tall_, fast, off), _, _ in hills]
    # Where two colours meet, every other row of the one goes on a little into the other, which is how weavers shade.
    comb = .042 * (math.floor(y / ROW) % 2)
    # A hare, on the second hill, which is where it always is.
    hx_ = -.52 if n == 0 else 0
    fur = hare(x - hx_, y - (hills[1][0][0] + hills[1][0][1] * math.sin(hx_ * hills[1][0][2] + hills[1][0][3])) + .045)
    if fur:
        return fur
    for k, (line, (_, body, edge)) in enumerate(zip(here, hills)):
        # Firs stand on the hill, and in front of the one behind it.
        for tx_, at_, high in ((-1.18, 1, .52), (-.92, 1, .40), (1.02, 0, .46), (.92, 2, .50), (1.16, 2, .36), (-.86, 3, .34)) if n == 0 else ((.44, 1, .42), (.62, 0, .40), (-.95, 0, .42), (.95, 1, .36)):
            if at_ == k:
                up_ = (y - (hills[k][0][0] + hills[k][0][1] * math.sin(tx_ * hills[k][0][2] + hills[k][0][3])) + .05) / high
                if 0 <= up_ < 1 and abs(x - tx_) < (.035 if up_ < .16 else high * .34 * (1 - up_) + .05 * (1 - (up_ * 3.2) % 1)):
                    return ("#7a4038" if up_ < .16 else "#2f6154") if n == 0 else ("#2d2140" if up_ < .16 else "#2c4a50")
        if y < line:
            return edge if line - y < .050 + comb else mix(body, edge, .45) if .19 < line - y < .235 else body
    if n == 0:
        far = math.hypot(x + 1.02, (y - 2.28) * 1.02) + comb * .5
        return GOLD if far < .27 else "#ec8a4e" if far < .355 else "#f6c79c" if far < .43 or y < 2.10 + .1 * math.sin(x * 3) else "#74b3b0" if (y * 1.6 + .2 * math.sin(x * 4)) % .5 > .1 else "#a5cfc4"
    far, bite = math.hypot(x - .80, y - 1.50), math.hypot(x - .72, y - 1.55)
    if far < .19 and bite > .135:
        return "#fbe9c0"
    i, j = math.floor(x / .0688), math.floor(y / .0556)
    star = (i * 7 + j * 13) % 53 == 0 and abs(x - (i + .5) * .0688) < .026 and abs(y - (j + .5) * .0556) < .022
    return "#e9c46a" if star else "#3a2f66" if y < 1.56 + comb * 2 else "#2b2452"


def tapestry(p, wide, paint, fell, ripple, thick):
    """A cloth as it comes off the loom: its colours change only between one thread and the next, and its upper edge goes up in steps. A
    colour is one field however large, so a fine picture has no more faces than a coarse one had."""
    many = round(wide / THREAD)
    step = wide / many
    tops = [round(fell((i + .5) / many) / ROW) for i in range(many)]
    cell = [[paint(-wide / 2 + (i + .5) * step, (j + .5) * ROW) for j in range(tops[i])] for i in range(many)]
    what = lambda i, j: cell[i][j] if 0 <= i < many and 6 <= j < tops[i] else None        # the lowest is inside the roll
    # Every line between two colours, in as long pieces as there are.
    lines = []
    for i in range(many + 1):
        start = None
        for j in range(max(tops) + 1):
            differs = what(i - 1, j) != what(i, j)
            if differs and start is None:
                start = j
            if not differs and start is not None:
                lines.append(((i, start), (i, j)))
                start = None
    for j in range(max(tops) + 1):
        start = None
        for i in range(many + 1):
            differs = what(i, j - 1) != what(i, j)
            if differs and start is None:
                start = i
            if not differs and start is not None:
                lines.append(((start, j), (i, j)))
                start = None
    number, edges = {}, []
    for a, b in lines:
        edges.append((number.setdefault(a, len(number)), number.setdefault(b, len(number))))
    for i in range(6, many, 12):          # and some places between, for it to hang in folds
        for j in range(9, tops[i] - 3, 16):
            number.setdefault((i, j), len(number))
    dots, _, faces, *_ = delaunay_2d_cdt([Vector((i, j * ROW / step)) for i, j in number], edges, [], 0, 1e-4)
    b = bmesh.new()
    uv, tints = b.loops.layers.uv.new("UVMap"), []
    sides_ = []
    for out in (thick / 2, -thick / 2):
        sides_.append([b.verts.new((-wide / 2 + q.x * step, q.y * step, ripple(q.x / many, q.y * step) + out)) for q in dots])
    used = {}

    def face(corners, tint):
        made = b.faces.new(corners)
        for l in made.loops:
            l[uv].uv = l.vert.co.x / .55 + many / 48, l.vert.co.y / .55
        tints.append(tint)
    for tri in faces:
        middle = sum((dots[k] for k in tri), Vector((0, 0))) / 3
        tint = what(math.floor(middle.x), math.floor(middle.y * step / ROW))
        if tint is None:
            continue
        a, c, d = (dots[k] for k in tri)
        tri = list(tri) if (c - a).cross(d - a) > 0 else list(tri)[::-1]
        face([sides_[0][k] for k in tri], tint)
        face([sides_[1][k] for k in tri[::-1]], tint)
        for k, m in zip(tri, [*tri[1:], tri[0]]):
            used[k, m] = tint
    for (k, m), tint in used.items():
        if (m, k) not in used:
            face([sides_[0][m], sides_[0][k], sides_[1][k], sides_[1][m]], tint)
    since = len(p.bm.faces)
    p._take(b, "woven", Matrix(), uv="keep", colour="#ffffff")
    p.bm.faces.ensure_lookup_table()
    for made, tint in zip(p.bm.faces[since:], tints):
        for l in made.loops:
            l[p.col] = (*rgb(tint), 0)


BLUSH_DARK = "#d98a72"
for n, (ang, wide, tall, cols) in enumerate(LOOMS):
    a = math.radians(ang)
    cx, cz = round_tree(ang, 4.6)
    y0 = level(cx, cz)
    w = r.part("weaving", (cx, y0, cz), (0, ang, 0), solid=True, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.4, size=[wide, 1.9, .5], at_local=[0, 1.0, 0]), **({"burn": dict(takes=24, burnt="weaving_burnt", flame=1.8, damp=60)} if n else {}), **ROUND)
    back = place((cx, y0, cz), (0, ang, 0)).inverted()
    HIGH = 5.55
    half = wide / 2
    fell = lambda u: tall * (.60 + .25 * math.sin(u * 6.6 + .5 + n * 2.2) + .13 * math.sin(u * 13 + n))
    ripple = lambda u, y: .07 * math.sin(u * 5 + y * 1.1) * min(1, y / .5) * max(0, 1 - y / HIGH)
    tapestry(w, wide, lambda x, y: picture(n, x, y, wide, cols), fell, ripple, .026)
    # The beam the cloth is wound on, held down by two crooked pegs.
    end = half + .28
    knob_ = [(0, 0), (.056, 0), (.070, .012), (.070, .034), (.060, .052), (.085, .078)]
    w.lathe([*((q, e - end) for q, e in knob_), *((q, end - e) for q, e in knob_[::-1])], (0, .10, 0), "bark_gold", 16, (0, 0, 90))
    # The turns of cloth on it, each a little short of the one under it.
    turns_ = [(.086, .031), (.099, .029), (.0995, .013), (.112, .010)]
    w.lathe([*((q, -half - e) for q, e in turns_), *((q, half + e) for q, e in turns_[::-1])], (0, .10, 0), "woven", 16, (0, 0, 90), caps=False, colour=cols[0])
    # A bar through each end of it, against a peg: that is what keeps the warp tight.
    for s in (-1, 1):
        x = s * (half + .235)
        lean_ = Vector((0, math.cos(.62), -s * math.sin(.62)))
        c_ = Vector((x, .10, 0))
        w.tube([c_ - lean_ * .150, c_ - lean_ * .138, c_ + lean_ * .335, c_ + lean_ * .355], [.010, .0145, .0205, .012], "bark_rose", seg=7, _smooth=True)
    for s in (-1, 1):
        x = s * (half + .17)
        w.tube(smooth([(x, -.35, .13), (x, .10, .125), (x, .215, .06), (x, .205, -.06), (x, .10, -.125), (x, -.35, -.13)], 3), .032, "bark_plum", seg=8)
    # The warp: every thread goes from the cloth, in front of one stick and behind the other, over the beam.
    many = round(wide / .072)
    # The shuttle is in the lowest dip of the cloth, between the threads, where the weaver stopped.
    top = lambda x: max(fell((x + d) / wide + .5) for d in (-.22, -.11, 0, .11, .22))
    sx = min(((k / 40 - .5) * wide for k in range(9, 32)), key=top)
    sy = top(sx) + .075
    sz = ripple(sx / wide + .5, sy)
    for i in range(many + 1):
        u = .012 + .976 * i / many
        x, y, s = (u - .5) * wide, fell(u) - .10, (1 if i % 2 else -1)
        gold = i % 8 == 4
        near = []
        if abs(x - sx) < .195:
            near = [(x, sy - .10, ripple(u, sy)), (x, sy, sz + s * .046), (x, sy + .16, ripple(u, sy))]
            near = near if near[0][1] > y + .02 else near[1:]
        w.tube([(x, y, ripple(u, y)), *near, (x, 3.42, -s * .034), (x, 3.92, s * .034), (x, HIGH, .062 * s)], .0105 if gold else .0065, "cord_fine" if gold else "thread",
               seg=6 if gold else 5, caps=False, colour=GOLD if gold else (PLUM, "#74456f", "#4b3766", WINE)[i // 3 % 4])
    for y, c in ((3.42, "bark_rose"), (3.92, "bark_gold")):
        since = len(w.bm.faces)
        w.cyl(.028, wide + .5, (half + .25, y, 0), c, seg=10, rot=(0, 0, 90), bevel=.008)
        wind(w, since, 4)
    # Every thread that goes behind the lower stick hangs in a loop from it: pull the stick, and they all come forward at once.
    for i in range(1, many + 1, 2):
        x = (.012 + .976 * i / many - .5) * wide
        hoop(w, [(x, 3.42 + .036 * math.cos(t), -.010 + .047 * math.sin(t)) for t in (TAU * j / 4 for j in range(4))], .0044, "thread", (1, 0, 0), seg=3, colour="#e8d9bd")
    # The comb that beats the wool down, left standing in the warp by the shuttle, its teeth between the threads.
    pitch = .976 * wide / many
    low_ = min((i for i in range(3, many - 5) if .24 < abs((.012 + .976 * (i + 1.5) / many - .5) * wide - sx) < .62), key=lambda i: max(fell(.012 + .976 * (i + k) / many) for k in (0, 1, 2, 3)))
    x = (.012 + .976 * (low_ + 1.5) / many - .5) * wide
    y = max(fell(.012 + .976 * (low_ + k / 4) / many) for k in range(13)) + .012
    z = ripple(x / wide + .5, y)
    for k in range(6):
        w.tube([(x + (k - 2.5) * pitch / 2, y, z), (x + (k - 2.5) * pitch / 2, y + .030, z), (x + (k - 2.5) * pitch / 2, y + .100, z)], [.0030, .0062, .0072], "bark_gold", seg=4, _smooth=True, caps=False)
    w.box((pitch * 3.1, .052, .030), (x, y + .118, z), "bark_gold", bevel=.008, segments=1)
    w.tube([(x, y + .138, z), (x, y + .165, z + .004), (x, y + .275, z + .018), (x, y + .300, z + .021), (x, y + .306, z + .022)], [.020, .0135, .0185, .0155, .006], "bark_rose", seg=8, _smooth=True)
    # The small one has been left where a spark can get at it. What it hangs from is too high up to go with it.
    gone = r.part("weaving_burnt", (cx, y0, cz), (0, ang, 0), loose=True, **ROUND) if n else None
    for w in (w, gone) if n else (w,):
        w.cyl(.062, wide + .66, (half + .33, HIGH, 0), "bark_gold", seg=14, rot=(0, 0, 90), bevel=.014)
        since = len(w.bm.faces)
        w.cyl(.071, wide + .02, (half + .01, HIGH, 0), "yarn", seg=14, rot=(0, 0, 90), colour=PLUM)
        wind(w, since)
        # What the beam hangs from: a rope at each end, up to the bough that comes over it.
        for s in (-1, 1):
            x = s * (half + .22)
            best = min((q for _, whole in boughs for q in whole if q[1] > 6.8), key=lambda q: ((back @ (Vector(q[:3]) + Vector((tx, ty, tz)))).xz - Vector((x, 0))).length)
            hook = back @ (Vector(best[:3]) + Vector((tx, ty, tz)))
            w.tube([(x, HIGH, 0), tuple(hook)], .022, "cord_fine", seg=7, colour=RED if n else GOLD)
            round_limb(w, (x, HIGH, 0), (1, 0, 0), .062, .022, RED if n else GOLD, "cord_fine", 12)
            round_limb(w, (x + s * .045, HIGH, 0), (1, 0, 0), .062, .022, RED if n else GOLD, "cord_fine", 12)
            round_limb(w, hook, (hook - (back @ Vector((tx, ty + 8, tz)))).normalized(), best[3], .024, RED if n else GOLD, "cord_fine", 14)
    w = r.parts[-2] if n else w
    # The shuttle and its thread back to the cloth.
    w.lathe([(0, -.20), (.010, -.19), (.028, -.10), (.032, 0), (.028, .10), (.010, .19), (0, .20)], (sx, sy, sz), "bark_rose", 16, (0, 0, 88))
    w.lathe([(.030, -.07), (.038, -.055), (.040, 0), (.038, .055), (.030, .07)], (sx, sy, sz), "yarn", 16, (0, 0, 88), colour=cols[2])
    d = min((-1, 1), key=lambda d: fell((sx + d * .32) / wide + .5))
    ex = sx + d * .32
    ey = fell(ex / wide + .5)
    w.tube(smooth([(sx + d * .05, sy + .036, sz), (sx + d * .15, sy + .034, sz), (sx + d * .235, sy + .01, sz), (sx + d * .29, (sy + ey) / 2, sz), (ex, ey - .03, ripple(ex / wide + .5, ey))], 4), .006, "thread", seg=5, colour=cols[2])

# What fire makes of that: the bottom beam, black; the ends of the warp, at all sorts of lengths; and a long heap of ash with
# the two sticks in it.
r.mat("charred", "#1c1816", tex="strand", tile=.5, gloss=.25, relief=1.3)
r.mat("wool_ash", "#ffffff", gloss=.03, wrap=.4)
luck = random.Random(12)
gone.cyl(.075, wide + .50, (half + .25, .095, 0), "charred", seg=12, rot=(0, 0, 90), bevel=.015)
for s in (-1, 1):
    x = s * (half + .17)
    gone.tube(smooth([(x, -.35, .13), (x, .10, .115), (x, .200, .06), (x, .190, -.06), (x, .10, -.115), (x, -.35, -.13)], 3), .030, "charred", seg=8)
ground = lambda x, z: level(*(lambda q: (q.x, q.z))(place((cx, y0, cz), (0, ang, 0)) @ Vector((x, 0, z)))) - y0


def scrap(u, v):
    """The turn or two of cloth that was tight round the beam, and did not get any air."""
    a, x = TAU * u, (v - .5) * wide * .92
    k = 1 + .22 * noise.noise(Vector((x * 5, math.cos(a), math.sin(a)))) - (.35 if .02 < v < .98 else .60) * max(0, noise.noise(Vector((x * 2.3, 4, 1)))) * 1.2
    return x, .095 + math.cos(a) * .100 * k, math.sin(a) * .100 * k


gone.sheet(scrap, 12, 26, "woven", uv_scale=(1, 4), colour=lambda c: mix("#120e0d", "#5a3526", max(0, min(1, .3 + 1.6 * noise.noise(c * 6)))))


def heap(u, v):
    x, z = (u - .5) * (wide + .55), (v - .5) * 1.15
    edge = max(abs(u - .5), abs(v - .5)) * 2
    ragged = 1 + .22 * noise.noise(Vector((x * 2.2, 0, z * 2.2)))
    x, z = x * ragged, z * ragged
    high = max(0, 1 - (z / .52) ** 2) * (1 - (2 * u - 1) ** 4) * .13 * (1 + 1.1 * noise.noise(Vector((x * 3.1, 2, z * 4.2))))
    return x, ground(x, z) + (-.03 if edge > .999 else .018 + high), z


gone.sheet(heap, 26, 8, "wool_ash", colour=lambda c: mix("#1f1b1a", "#a9a29b", max(0, min(1, .42 + 1.5 * noise.noise(c * 4.3) + .3 * noise.noise(c * 19)))))
for x0, z0, x1, z1, c in ((-1.18, .30, .92, -.22, "charred"), (-.62, -.36, 1.30, .28, "charred")):
    a, b = Vector((x0, ground(x0, z0) + .13, z0)), Vector((x1, ground(x1, z1) + .11, z1))
    gone.tube([a, a.lerp(b, .5) + Vector((0, .05, 0)), b], [.020, .026, .014], c, seg=8)
for i in range(many + 1):
    u = .012 + .976 * i / many
    x, s = (u - .5) * wide, (1 if i % 2 else -1)
    if luck.random() < .16:
        continue
    y = HIGH - luck.uniform(.35, 1.25) - 1.1 * max(0, math.sin(u * 7 + 1)) * luck.random()
    line = [(x, HIGH, .062 * s), (x + luck.uniform(-.01, .01), (HIGH + y) / 2, .035 * s), (x + luck.uniform(-.03, .03), y, luck.uniform(-.03, .03))]
    was = (PLUM, "#74456f", "#4b3766", WINE)[i // 3 % 4]
    gone.tube(line, [.0065, .006, .0035], "thread", seg=4, caps=False, colour=lambda c, y=y, was=was: mix("#0f0b0b", was, min(1, max(0, (c.y - y) / .45 - .1))))

# A warp nobody has started on, under the bough at the back, pegged to the hill.
whole = boughs[2][1]
warp = r.part("warp", (tx, ty, tz), lm=0, **ROUND)
under = [q for q in whole if 2.3 < math.hypot(q[0], q[2]) < 5.6]
a, b = Vector(under[0][:3]), Vector(under[-1][:3])
flat = Vector((b.x - a.x, 0, b.z - a.z)).normalized()
peg = [a + (b - a) * k for k in (.0, 1.0)]
low = [Vector((q.x, level(tx + q.x, tz + q.z) - ty + .05, q.z)) for q in peg]
low = [low[0] - flat * .25, low[1] + flat * .25]
way_ = (low[1] - low[0]).normalized()
warp.tube([low[0], low[0] + way_ * .012, low[0] + way_ * .038, low[0] + way_ * .052, low[0] + way_ * .075, low[1] - way_ * .075, low[1] - way_ * .052, low[1] - way_ * .038, low[1] - way_ * .012, low[1]], [.046, .055, .055, .045, .060, .060, .045, .055, .055, .046], "bark_rose", seg=12, _smooth=True)
for q in low:
    out = flat.cross(Vector((0, 1, 0)))
    into = flat * (.12 if q is low[0] else -.12)
    warp.tube(smooth([tuple(q + into + out * .10 - Vector((0, .3, 0))), tuple(q + into + out * .085), tuple(q + into + Vector((0, .085, 0))), tuple(q + into - out * .085), tuple(q + into - out * .10 - Vector((0, .3, 0)))], 3), .026, "bark_plum", seg=7)
for i in range(30):
    k = (i + .5) / 30
    j = k * (len(under) - 1)
    q0, q1 = under[int(j)], under[min(len(under) - 1, int(j) + 1)]
    q = Vector(q0[:3]).lerp(Vector(q1[:3]), j % 1)
    foot = low[0].lerp(low[1], .1 + .8 * k)
    gold = i % 6 == 3
    if i % 3 == 0:                         # hitched round the beam, with the end left hanging
        c_ = GOLD if gold else THREADS[(i // 2) % 7]
        round_limb(warp, foot, way_, .0600, .0085 if gold else .0065, c_, "cord_fine" if gold else "thread", 8, 3)
        warp.tube([foot + out * .066 - Vector((0, .002, 0)), foot + out * .074 - Vector((0, .040, 0)) + way_ * .006], [.0085, .0050], "thread", seg=4, colour=c_)
    warp.tube([tuple(q), tuple(foot)], .0105 if gold else .007, "cord_fine" if gold else "thread", seg=5 if gold else 4, caps=False, colour=GOLD if gold else THREADS[(i // 2) % 7])
    if i % 3 == 0:
        round_limb(warp, q, Vector(q1[:3]) - Vector(q0[:3]), q0[3], .012, PLUM, "thread", 10, 4)
# Odd ends that hang down out of the leaves.
for (x, y, z), c in loose_ends[::3]:
    for k in range(2):
        dx, dz, ln = rng.uniform(-.1, .1), rng.uniform(-.1, .1), rng.uniform(.9, 2.0)
        crown.tube([(x, y, z), (x + dx, y - ln * .5, z + dz), (x + dx * 1.2, y - ln, z + dz * 1.2)], [.008, .008, .006], "thread", seg=4, colour=THREADS[(k + len(c)) % 7] if k else mix(c, "#301020", .3), sway=lambda co, y=y: max(0, y - co.y) * .4)
# Bobbins that somebody hung up out of the way, not very far out of it.
for i, (n, at) in enumerate(((3, .62), (5, .60), (6, .74), (1, .90))):
    whole = boughs[n][1]
    q = whole[int(len(whole) * at)]
    x, z = tx + q[0], tz + q[2]
    top = ty + q[1]
    drop = top - level(x, z) - (1.55, 1.85, 1.4, 1.7)[i]
    b = r.part("bobbin", (x, top, z), swing=dict(sounds=["wood_0", "wood_1"], volume=.4, stiffness=9, damping=.7, limit=22, push=18, size=[.3, .5, .3], at_local=[0, -drop, 0]), loose=True, **ROUND)
    b.tube([(0, 0, 0), (0, -drop + .16, 0)], .009, "cord_fine", seg=6, caps=False, colour=(GOLD, RED, SAGE, BLUSH)[i])
    wood = [(0, -.170), (.032, -.166), (.060, -.157), (.067, -.146), (.064, -.130), (.052, -.123), (.020, -.110), (.020, .110), (.052, .123), (.064, .130), (.067, .146), (.060, .157), (.030, .165), (.013, .188), (0, .197)]
    since = len(b.bm.faces)
    b.lathe(wood, (0, -drop, 0), "bark_gold", 16, colour=lambda c, drop=drop: "#b98a52" if abs(abs(c.y + drop) - .144) > .010 else "#ffffff")
    wind(b, since, 3)
    # Laid on in layers, that stop a little short of each other; and the end of it goes across them, and out over the edge.
    hue_ = (ROSE, PLUM, RED, GOLD)[i]
    fat = lambda y: .0575 + .0065 * math.sin((y + .10) * 17 + i) - .22 * max(0, abs(y) - .078)
    since = len(b.bm.faces)
    b.lathe([(.021, -.112), *((fat(y) + d, y) for y, d in ((-.102, -.004), (-.082, 0), (-.050, .0015), (-.046, -.0025), (.026, .002), (.030, -.002), (.080, 0), (.102, -.004))), (.021, .112)], (0, -drop, 0), "yarn", 16, caps=False,
            colour=lambda c, drop=drop, hue_=hue_: mix(hue_, "#ffffff", .10) if -.048 < c.y + drop < .028 else hue_)
    wind(b, since, 1.5)
    last_ = [(math.sin(a) * (fat(y) + .0035), y - drop, math.cos(a) * (fat(y) + .0035)) for a, y in ((i + k * .62, .088 - .0175 * k) for k in range(11))]
    q = Vector(last_[-1])
    out = Vector((q.x, 0, q.z)).normalized()
    b.tube([*last_, tuple(out * .0705 + Vector((0, -.122 - drop, 0))), tuple(out * .0725 + Vector((0, -.150 - drop, 0))), tuple(out * .068 + Vector((.006, -.205 - drop, 0))), tuple(out * .071 + Vector((-.004, -.262 - drop, .004)))], .0034, "thread", seg=4, colour=mix(hue_, "#ffffff", .22))
    b.ball(.0155, (0, -drop + .197, 0), "cord_fine", (1, .8, 1), seg=8, colour=(GOLD, RED, SAGE, BLUSH)[i])

# ---------------------------------------------------------------- twelve threads strung low enough to play
hx, hz = HARP
hy = level(hx, hz)
turn = (0, 35, 0)
harp = r.part("harp_frame", (hx, hy, hz), turn, solid=True, **ROUND)
neck = limb(harp, [(-1.36, .12, 0, .10), (-1.50, .75, 0, .095), (-1.42, 1.55, 0, .085), (-1.02, 2.32, 0, .080), (-.35, 2.66, 0, .076), (.35, 2.52, 0, .072), (.95, 2.10, 0, .070), (1.38, 1.90, 0, .066), (1.62, 2.02, 0, .046), (1.60, 2.20, 0, .02)], "bark_gold", steps=4, seg=12)
body = limb(harp, [(-1.62, .20, 0, .10), (-1.30, .19, 0, .135), (-.6, .17, 0, .15), (.2, .19, 0, .145), (.95, .27, 0, .12), (1.36, .40, 0, .09), (1.60, .60, 0, .05)], "bark_plum", steps=4, seg=13)
limb(harp, [(1.30, .34, 0, .075), (1.44, 1.0, 0, .058), (1.40, 1.92, 0, .055)], "bark_rose", steps=5, seg=12)
wind(harp, 0, 2, turned=False)
# It stands on two feet, tied on.
for x in (-.95, .80):
    limb(harp, [(x, -.03, -.46, .035), (x, .035, -.25, .05), (x + .01, .055, 0, .055), (x, .035, .25, .05), (x, -.03, .46, .035)], "bark_rose", steps=4, seg=10)
    for d in (-.05, .05):
        hoop(harp, [(x + d + d * .5 * math.sin(a), .13 + .185 * math.cos(a) + (.02 if x > 0 else 0), .165 * math.sin(a)) for a in (TAU * k / 15 for k in range(15))], .018, "cord_fine", (1, 0, 0), seg=5, colour=RED)
for q, d, g_ in ((neck[2], Vector((-.1, 1, 0)), .10), (neck[28], Vector((1, -.3, 0)), .070)):
    for k in range(3):
        round_limb(harp, Vector(q[:3]) + d.normalized() * (k - 1) * .036, d, g_ * .99, .018, GOLD if k == 1 else RED, "cord_fine", 18)


def over(line, x):
    """How high a limb is at x, and how thick."""
    line = [q for q in line if q[1] > 1.2] if line is neck else line
    for a, b in zip(line, line[1:]):
        if min(a[0], b[0]) <= x <= max(a[0], b[0]) and a[0] != b[0]:
            k = (x - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * k, a[3] + (b[3] - a[3]) * k
    return line[-1][1], line[-1][3]


m = place((hx, hy, hz), turn)
for i in range(12):
    x = -1.05 + i * .2
    (y1, g1), (y0, g0) = over(neck, x), over(body, x)
    # Its peg goes through the neck; the string comes off the front of the peg and is knotted into the body.
    harp.tube([(x, y1 - .01, z) for z in (.125, .120, .085, -.096, -.104, -.110)], [.0070, .0098, .0100, .0130, .0165, .0120], "bark_rose", seg=7, _smooth=True)
    harp.ball(.024, (x, y1 - .01, -.128), "bark_rose", (.36, 1, .92), seg=6, rot=(0, 0, 20 * (i % 3) - 20))
    c = THREADS[i % 7]
    for k in range(2):
        round_limb(harp, (x, y1 - .01, .094 + k * .013), (0, 0, 1), .0115, .0075, c, "thread", 8, 3)
    z1, foot = .103, y0 + g0 * .82
    harp.ball(.022, (x, foot + .004, g0 * .52), "yarn", seg=8, colour=c)
    at = m @ Vector((x + .016, y1 - .01, z1))
    s = r.part("string", tuple(at), turn, swing=dict(sounds=[f"thread_{i % 6}"], pitch=0.0 if i < 6 else 0.01, volume=.6, stiffness=420, damping=5, limit=3, push=22, burst="petals", count=3, reach=14, margin=.05), **ROUND)
    s.tube([(0, 0, 0), (-.016, foot - y1 + .01, g0 * .52 - z1)], .0095 - .0003 * i, "cord_fine", seg=8, caps=False, colour=c)

# ---------------------------------------------------------------- yarn to sit on, yarn to throw
for i, (x, z, rad) in enumerate(POUFS):
    y = level(x, z)
    burns = dict(burn=dict(takes=16, burnt="pouf_ash")) if i == 3 else {}
    b = r.part("pouf", (x, y, z), solid=True, lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35), **burns, **ROUND)
    ribs, tall = 12, rad * 1.02
    shape = smooth([(.60, -.01), (.86, .06), (1.0, .28), (1.03, .52), (.93, .78), (.70, .95), (.40, .99), (.12, .93), (.03, .915)], 2)

    def skin(u, v, rad=rad, tall=tall, shape=shape, ribs=ribs):
        k = v * (len(shape) - 1)
        q0, q1 = shape[int(k)], shape[min(len(shape) - 1, int(k) + 1)]
        out, up = q0[0] + (q1[0] - q0[0]) * (k % 1), q0[1] + (q1[1] - q0[1]) * (k % 1)
        a = TAU * u
        puffy = 1 + .055 * (abs(math.sin(a * ribs / 2)) ** .7 - .6) * min(1, out * 1.5)
        return math.sin(a) * out * rad * puffy, up * tall, math.cos(a) * out * rad * puffy
    b.sheet(lambda u, v: skin(1 - u, v), ribs * 4, 10, "knit", uv_scale=(8, 2), colour="#ffffff")
    pair = (THREADS[i % 7], THREADS[(i + 3) % 7])
    dye(b, 0, lambda c, pair=pair, ribs=ribs: pair[int((math.atan2(c.x, c.z) % TAU) / TAU * ribs) % 2])
    b.ball(rad * .13, (0, tall * .935, 0), "yarn", (1, .5, 1), seg=14, colour=THREADS[(i + 2) % 7])
    for k in range(6):                     # sewn down through the middle, by every other seam
        a = TAU * k / 6
        b.tube([(math.sin(a) * rad * q, tall * h, math.cos(a) * rad * q) for q, h in ((.115, .955), (.200, .951), (.275, .925))], .0062, "thread", seg=4, caps=False, colour=THREADS[(i + 2) % 7])
    hoop(b, [(math.sin(k / 22 * TAU) * rad * .66, .018, math.cos(k / 22 * TAU) * rad * .66) for k in range(22)][::-1], .026, "cord_fine", seg=5, colour=pair[1])
    r.spot("seat", (x, y + tall * .97, z), (0, (40, 150, 100, 0)[i], 0), name="pouf")

x, z, rad = POUFS[3]
left = r.part("pouf_ash", (x, level(x, z), z), loose=True, **ROUND)


def heap(u, v, x=x, z=z, rad=rad * 1.05):
    """It lies on the hill as the hill is, which is not flat."""
    a = -TAU * u
    q = v * rad * (1 + .26 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, 5))))
    dx, dz = math.cos(a) * q, math.sin(a) * q
    high = rad * .34 * max(0, 1 - v * v) ** 1.2 * (1 + .9 * noise.noise(Vector((dx * 6, 1, dz * 6))))
    return dx, level(x + dx, z + dz) - level(x, z) + (-.03 if v == 1 else .018 + high), dz


left.sheet(heap, 24, 6, "wool_ash", colour=lambda c: mix("#1f1b1a", "#a9a29b", max(0, min(1, .42 + 1.5 * noise.noise(c * 6) + .3 * noise.noise(c * 21)))))
for i in range(5):  # wool does not so much burn as curl up
    a, d = i * 1.3 + .4, rad * (.35 + .13 * (i % 4))
    dx, dz = math.cos(a) * d, math.sin(a) * d
    lift = level(x + dx, z + dz) - level(x, z) + .004 + rad * .34 * (1 - (d / rad) ** 2)
    left.tube(smooth([(dx + math.cos(t * 1.9 + i) * .05 * (1 - t * .14), lift + .012 * t, dz + math.sin(t * 1.9 + i) * .05 * (1 - t * .14)) for t in range(5)], 2), .010, "charred", seg=5)


def wound(b, at, size, colour, seed=0, bands=3, loose=0, seg=26):
    """A ball of wool: strands laid side by side, round and round, every which way. loose: how many of the last turns lie by
    themselves, and 2 is that and the end of the wool, which has come down."""
    at, fine = Vector(at), size / .125
    # Six patches, each wound across the last.
    for k, (way, side) in enumerate(((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1))):
        def patch(u, v, way=way, side=side):
            q = [math.tan((u - .5) * math.pi / 2), math.tan((v - .5) * math.pi / 2) * side]
            q.insert(way, side)
            return at + Vector(q).normalized() * size * .965
        b.sheet(patch if way == 1 else (lambda u, v: patch(v, u)), *(2 * [5 if loose else 4]), "yarn", uv_scale=(.80 * fine, .80 * fine), uv_at=(k * .17, k * .31), colour=mix(colour, "#1c0d18", .06 * (k % 3)))
    # And bands of it that went on last, each over the one before: round in the middle, and in among the others along its edges.
    turns, wide_ = [rotation3(seed * 47 + k * 71 + 20, k * 137 + seed * 23) for k in range(bands)], lambda k: 1.02 - .16 * (k % 3)
    swell = lambda f_, k: .872 + .140 * max(0, math.cos(f_ * math.pi)) ** .42 + .013 * k      # f_: from the middle, half is the edge
    for k in range(bands):
        def band(u, v, k=k):
            lift, a = (u - .5) * wide_(k), TAU * v
            return at + turns[k] @ Vector((math.cos(a) * math.cos(lift), math.sin(lift), -math.sin(a) * math.cos(lift))) * size * swell(u - .5, k)
        b.sheet(band, 4, seg + 4 if loose and seg > 20 else seg, "yarn", uv_scale=(.46 * fine, max(1, round(3 * fine))), uv_at=(k * .23, 0), colour=mix(colour, "#ffffff", .07 * (k % 3)))
    if not loose:
        return

    def on(d):
        """A place on the outside of all that, the way d points."""
        out = .965
        for k in range(bands):
            f_ = math.asin(max(-1, min(1, (turns[k].inverted() @ d).y))) / wide_(k)
            out = max(out, swell(f_, k) if abs(f_) < .5 else 0)
        return at + d * (out * size + .003 * fine)
    # The last turn goes over the top by itself; and with loose=2 the end of it has come off and lies on the ground.
    a = seed * 1.9 + .6
    way_, side_ = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
    line, over_ = [], (Vector((0, 1, 0)) + side_ * .45).normalized()
    for k in range(17):
        t = math.radians(214 - 252 * k / 16)
        line.append(on((way_ * math.cos(t) + over_ * math.sin(t) + side_ * .10 * math.sin(3 * t)).normalized()))
    line[0] = at + (line[0] - at) * .93
    if loose > 1:
        line += [at + (way_ * out + side_ * off + Vector((0, y, 0))) * size for out, off, y in ((.86, -.36, -.84), (.99, -.36, -.965), (1.30, -.26, -.98), (1.66, .02, -.98), (1.78, .36, -.98), (1.58, .62, -.98), (1.34, .54, -.98), (1.30, .30, -.98))]
    else:
        line[-1] = at + (line[-1] - at) * .93
    b.tube(line, .0044 * fine, "thread", seg=6 if seg > 20 else 5, caps=loose > 1, colour=mix(colour, "#ffffff", .14), soft_to=80)
    # Some of the turns below it have slipped, too, and go their own way before they dive in again.
    for k in range(2 if seg > 20 else 0):
        turn_, a0, long_ = rotation3(seed * 61 + k * 97 + 35, k * 113 + seed * 41), k * 1.7 + seed, 1.7 + .4 * (k % 2)
        slipped = [on((turn_ @ Vector((math.cos(a0 + long_ * j / 8), .16 * math.sin(3.2 * j / 8 + k) + .3 * (2 * k - 1), -math.sin(a0 + long_ * j / 8)))).normalized()) for j in range(9)]
        for e in (0, -1):
            slipped[e] = at + (slipped[e] - at) * .93
        b.tube(slipped, .0040 * fine, "thread", seg=4, caps=False, colour=mix(colour, "#ffffff" if k % 2 else "#1c0d18", .10), soft_to=80)


def rotation3(x, y):
    return (Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X"))


for i, (x, z) in enumerate([(-1.42, 4.55), (-.75, 4.95), (-.15, 4.50), (-1.05, 5.45), (.55, 5.30), (-.32, 5.95)]):
    b = r.part("yarn_ball", (x, level(x, z) + .127, z), grab=dict(name="Yarn", free=True, mass=.2, sounds=["cloth_0", "cloth_1"], volume=.5), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), **ROUND)
    wound(b, (0, 0, 0), .125, THREADS[i], i, loose=2 if i % 2 == 0 else 1)

# The basket they came out of: one rope, coiled, like the hut.
bx, bz = -2.05, 5.05
basket = r.part("basket", (bx, level(bx, bz), bz), solid=True, touch=dict(sounds=["creak_0", "creak_1"], volume=.25), **ROUND)
STRAW = ("#e2c08a", "#e2c08a", "#d3aa70", ROSE, "#e2c08a", "#d3aa70", "#e2c08a", PLUM, "#e2c08a", "#d3aa70")
belly = lambda i: .235 + .085 * math.sin(i / 9 * 2.2) - .02 * i / 9
for i in range(10):
    fine_ = 40 if i > 7 else 32           # the two that one looks down on are the roundest
    hoop(basket, [(math.sin(a) * belly(i), .028 + i * .046, math.cos(a) * belly(i)) for a in (TAU * q / fine_ for q in range(fine_))], .0275, "cord_fine", seg=7 if i > 7 else 6, colour=STRAW[i])
    # Each turn is sewn to the one below it, between the stitches of the last.
    for k in range(13 if i else 0):
        a, high = TAU * (k + .5 * (i % 2)) / 13 + i * .02, .028 + i * .046
        basket.tube([(math.sin(a + d) * (belly(i) + out), high + y, math.cos(a + d) * (belly(i) + out)) for d, out, y in ((-.030, .008, -.029), (-.014, .0275, -.012), (.014, .0275, .012), (.030, .008, .029))],
                    .0056, "thread", seg=4, caps=False, colour=WINE)
basket.cyl(.235, .035, (0, .006, 0), "cord_fine", seg=28, colour="#d3aa70")
# The handles go in under the last turn but one, and are bound where they come out.
for s in (-1, 1):
    basket.tube(smooth([(s * .290, .336, -.080), (s * .314, .376, -.086), (s * .342, .455, -.086), (s * .347, .530, -.055), (s * .349, .558, 0), (s * .347, .530, .055), (s * .342, .455, .086), (s * .314, .376, .086), (s * .290, .336, .080)], 3), .0185, "cord_fine", seg=8, colour="#d3aa70")
    for e in (-1, 1):
        for k in range(3):
            round_limb(basket, (s * (.3355 + .003 * k), .428 + k * .015, e * (.0885 - .0007 * k)), (s * .006, .07, -e * .004), .0185, .0062, WINE, "thread", 10, 4)
wound(basket, (-.10, .145, .06), .12, RED, 7, 0)
wound(basket, (.13, .16, -.02), .11, SAGE, 8, 0)
wound(basket, (-.02, .16, -.14), .10, GOLD, 9, 0)
wound(basket, (.02, .335, -.02), .115, PLUM, 10, 3, 1, seg=20)
wound(basket, (-.13, .335, .10), .085, BLUSH, 11, 3)
for (x0, y0, z0), (x1, y1, z1), c in (((.02, .22, .02), (.24, .80, -.16), "bark_rose"), ((.08, .24, .02), (-.02, .84, -.20), "bark_gold")):
    # They come out, and they have points. Its middle is where a hand goes; the point is down in the wool.
    a, b = Vector((x0, y0, z0)), Vector((x1, y1, z1))
    way = (a - b).normalized()
    at, long = Vector((bx, level(bx, bz), bz)) + b + way * .10, (a - b).length
    pin = r.part("knitting_needle", tuple(at), grab=dict(name="Needle", mass=.12, tags_out=["Weapon", "Damage", "DamageSharp"], tip=list(way * (long - .10)), radius=.05, sounds=["wood_1"], volume=.4), loose=True, **ROUND)
    # A turned knob on a collar, a shaft with two rings cut in it for its size, and a point that comes on slowly.
    turned__ = [(-.1205, .0020), (-.1200, .0055), (-.1175, .0062), (-.1165, .0100), (-.1130, .0162), (-.1080, .0198), (-.1020, .0207), (-.0965, .0188), (-.0925, .0145), (-.0900, .0100), (-.0885, .0104), (-.0875, .0135), (-.0850, .0142), (-.0825, .0135), (-.0810, .0100), (-.0800, .0095), (-.0600, .0095), (-.0595, .0086), (-.0560, .0086), (-.0555, .0095), (-.0500, .0095), (-.0495, .0086), (-.0460, .0086), (-.0455, .0095),
                (long - .190, .0095), (long - .165, .0088), (long - .140, .0070), (long - .118, .0042), (long - .105, .0021), (long - .1012, .0013), (long - .100, .0005)]
    pin.tube([way * k for k, _ in turned__], [k for _, k in turned__], c, seg=13, _smooth=True,
             colour=lambda q, way=way: "#5c3a34" if .0445 < -q.dot(way) < .0610 and q.cross(way).length < .0090 else "#6b2f3a" if -.0880 < q.dot(way) < -.0820 else mix("#ffffff", "#e6d2b4", max(0, min(1, (q.dot(way) - long + .22) * 9))) if q.dot(way) > 0 else ("#e8cf9a" if q.dot(way) < -.089 else "#ffffff"))      # its point is worn pale
    wind(pin, 0, 4, turned=False)
    if c == "bark_gold":                  # somebody has cast on, and got as far as seven
        side = way.cross(Vector((0, 1, 0))).normalized()
        up_ = side.cross(way)
        for k in range(7):
            at_ = way * (.055 + .0130 * k + .0015 * (k % 3))
            hoop(pin, [at_ + (side * math.cos(t) * (1 + .10 * (k % 2)) + up_ * (math.sin(t) - .28)) * .0140 + way * .003 * math.sin(t) for t in (TAU * j / 10 for j in range(10))], .0036, "thread", way, seg=3, colour=ROSE)
        # What they were cast on with: a cord along the foot of them, and its end.
        foot_ = lambda k: way * (.055 + .0130 * k) - up_ * (.0180 + .0012 * (-1) ** round(k))
        pin.tube([*(foot_(k) for k in range(7)), foot_(6.8) - up_ * .020 + side * .006, foot_(6.6) - up_ * .046 - side * .004, foot_(7.0) - up_ * .070], .0036, "thread", seg=5, colour=ROSE)

# ---------------------------------------------------------------- a house that is itself being mended
# After Holdfast, no. 73 in Cor's plans for the island's town: a loom house with two needles driven through it, still
# threaded. Straight parts, put together crooked. Here it is one room, and you can go in.
hx, hz = HOUSE
hy = level(hx, hz)
house_at = place((hx, hy, hz), (0, HOUSE_YAW, 0))
own = r.part("holdfast", (hx, hy, hz), (0, HOUSE_YAW, 0), solid=True, **ROUND)
ground = lambda x, z: level(*(house_at @ Vector((x, 0, z))).xz) - hy
PLAN = [(-1.62, 1.22), (1.50, 1.38), (1.36, -1.02), (-1.38, -1.42)]  # the front first; no wall runs along another
MID = (sum(x for x, _ in PLAN) / 4, sum(z for _, z in PLAN) / 4)
EAVES = [Vector((MID[0] + (x - MID[0]) * 1.25, y, MID[1] + (z - MID[1]) * 1.25)) for (x, z), y in zip(PLAN, (2.92, 2.86, 2.96, 2.88))]
RIDGE = Vector((-.62, 4.40, -.10)), Vector((.46, 4.26, .14))
SLOPES = [(EAVES[0], EAVES[1], RIDGE[1], RIDGE[0]), (EAVES[1], EAVES[2], RIDGE[1], RIDGE[1]), (EAVES[2], EAVES[3], RIDGE[0], RIDGE[1]), (EAVES[3], EAVES[0], RIDGE[0], RIDGE[0])]
CLAY, BONE = "#a5525f", "#f3e9d6"


def under_roof(x, z):
    """How high the roof is over a place."""
    out = []
    for a, b, c, d in SLOPES:
        n = (b - a).cross((c + d) / 2 - a)
        out.append(a.y - (n.x * (x - a.x) + n.z * (z - a.z)) / n.y)
    return min(out)


class Wall:
    """From one corner to the next: along it, up it, and out from it."""
    def __init__(self, i):
        self.a, b = Vector((PLAN[i][0], 0, PLAN[i][1])), Vector((PLAN[(i + 1) % 4][0], 0, PLAN[(i + 1) % 4][1]))
        d = b - self.a
        self.long, self.yaw = d.length, math.degrees(math.atan2(-d.z, d.x))
        self.m = place(tuple(self.a), (0, self.yaw, 0))

    def __call__(self, along, y, out=0):
        return tuple(self.m @ Vector((along, y, out)))


WALLS = [Wall(i) for i in range(4)]
DOOR, HALF, SPRING = 2.06, .50, 1.74      # its middle along the front, half its width, where its arch starts
arch = [(DOOR - HALF * math.cos(math.pi * k / 12), SPRING + HALF * math.sin(math.pi * k / 12)) for k in range(13)]
for i, w in enumerate(WALLS):
    deep = -.30 - .01 * i  # each its own, or their buried ends meet in one plane
    foot = [(0, deep), (DOOR - HALF, deep), *arch, (DOOR + HALF, deep), (w.long, deep)] if i == 0 else [(0, deep), (w.long, deep)]
    tops = [(w.long * k / 8, under_roof(*Vector(w(w.long * k / 8, 0)).xz) - .06) for k in range(8, -1, -1)]
    own.plate(foot + tops, .08, tuple(w.a), "woven", (0, w.yaw, 0), offset=-.04, colour=("#a86788", "#9c6182", "#965c7e", "#a26586")[i])
    # A sill and a plate, bark side out.
    own.tube([w(0, .05), w(DOOR - HALF - .03, .05)] if i == 0 else [w(0, .05), w(w.long, .05)], .075, "bark_plum", seg=9)
    if i == 0:
        own.tube([w(DOOR + HALF + .03, .05), w(w.long, .05)], .075, "bark_plum", seg=9)
    own.tube([w(k * w.long / 6, under_roof(*Vector(w(k * w.long / 6, 0)).xz) - .12) for k in range(7)], .062, "bark_plum", seg=9)
for i, (x, z) in enumerate(PLAN):
    own.tube([(x, -.45, z), (x, under_roof(x, z) - .13, z)], [.125, .100], ("bark_rose", "bark_plum")[i % 2], seg=11)
    for y, c in ((.42 + .07 * i, GOLD), (2.30 - .06 * i, (RED, GOLD, RED, SAGE)[i])):
        for k in range(3):
            round_limb(own, (x, y + k * .038, z), (0, 1, 0), .125 - .025 * (y + .45) / 3.5, .020, c, "cord_fine", 12, 4)
since = len(own.bm.faces)
own.tube([WALLS[0](DOOR - HALF, -.05), *(WALLS[0](a, y) for a, y in arch), WALLS[0](DOOR + HALF, -.05)], .062, "bark_gold", seg=11)
wind(own, since, 3)
own.prism(PLAN, .33, (0, -.26, 0), "planks_dark")
# Windows, none of them level with another. The paper in them is lit from inside.
panes = r.part("holdfast_panes", (hx, hy, hz), (0, HOUSE_YAW, 0), loose=True)
for i, a, y, wide, high, lean_ in ((0, .72, 1.42, .38, .46, 3), (1, 1.95, 1.72, .44, .36, -4), (3, .66, 1.56, .40, .50, -3)):
    m_ = WALLS[i].m @ place((a, y, 0), (0, 0, lean_))
    q_ = lambda x, y, z: tuple(m_ @ Vector((x, y, z)))
    turned_ = (0, WALLS[i].yaw, lean_)
    # Brightest at the foot, where the lamp is, and half drawn curtains that the light comes through.
    inv_ = m_.inverted()
    lit = lambda c, high=high, inv_=inv_: mix("#ffffff", "#f0bd90", max(0, min(1, (inv_ @ c).y / high + .5)))
    panes.box((wide, high, .090), q_(0, 0, 0), "lit_paper", turned_, bevel=0, colour=lit)
    for s in (-1, 1):
        for front in (1, -1):
            panes.sheet(lambda u, v: q_(s * (wide / 2 - (.02 if v < .55 else 0) - u * wide * (.20 + .24 * max(0, v - .30) / .7) - .010 * math.sin(v * 7)) , (v - .5) * high, front * (.051 + .003 * math.cos(u * 14))) if s * front < 0 else
                        q_(s * (wide / 2 - (1 - u) * wide * (.20 + .24 * max(0, v - .30) / .7) - .010 * math.sin(v * 7)), (v - .5) * high, front * (.051 + .003 * math.cos((1 - u) * 14))),
                        5, 4, "lit_paper", uv_scale=(1, 1), colour=lambda c, lit=lit: mix(lit(c), "#c24a50", .5))
    # Sticks with wool wound round them: the upright ones, then those that lie.
    since = len(own.bm.faces)
    for s in (-1, 1):
        own.box((.060, high + .11, .150), q_(s * (wide / 2 + .012), 0, 0), "bark_gold", turned_, bevel=.016)
    own.box((.026, high + .02, .124), q_(.02, 0, 0), "bark_gold", turned_, bevel=0)
    wind(own, since, 3.2)
    since = len(own.bm.faces)
    for s in (-1, 1):
        own.box((wide + .16, .060, .160), q_(.01 * s, s * (high / 2 + .012), 0), "bark_gold", turned_, bevel=.016)
    own.box((wide + .02, .026, .118), q_(0, .03, 0), "bark_gold", turned_, bevel=0)
    wind(own, since, 3.2, turned=False)

# It has been mended before. A band of pattern goes round the foot of it, there are patches, and each is sewn on by somebody else.
def band(w, a0, a1):
    """Diamonds, in cells of three threads, a little way out from the wall."""
    many = round((a1 - a0) / .0688)
    since, back = len(own.bm.faces), w.m.inverted()
    own.sheet(lambda u, v: w(a1 + (a0 - a1) * u, .10 + .55 * v, .052), many, 8, "woven", uv_scale=((a1 - a0) / .55, 1), colour="#ffffff")

    def cell(c):
        q = back @ c
        i, j = math.floor(q.x / .0688), math.floor((q.y - .10) / .0688)
        if j in (0, 7):
            return GOLD if j else PLUM
        k = abs((i % 10) - 4.5) + abs(j - 3.5)
        return "#f0dcc0" if k < 1.6 else ROSE if k < 3.1 else "#5f3557" if k < 4.2 else "#7f9a72" if k > 6.4 else "#6f3f66"
    dye(own, since, cell)
    own.tube([w(a0, .652, .046), w((a0 + a1) / 2, .658, .046), w(a1, .652, .046)], .017, "cord_fine", seg=6, colour=BLUSH)


def patch(w, a, y, wide, high, turn_, colour, thread, mat="knit", up=0):
    m_ = w.m @ place((a, y, up), (0, 0, turn_))
    skew = lambda u, v: ((.5 - u) * wide * (1 + .10 * (v - .5)), (v - .5) * high + .02 * math.sin(u * 5), 0)
    slab(own, lambda u, v: m_ @ (Vector(skew(u, v)) + Vector((0, 0, .055))), 2, 2, mat, .03, (max(1, round(wide / .3)) * .5, high * 1.7), colour=colour)
    for k in range(4):
        n_ = round((wide if k % 2 == 0 else high) / .09)
        for i in range(n_):
            f_ = (i + .5) / n_
            u, v = ((f_, 0), (1, f_), (f_, 1), (0, f_))[k]
            q, out = Vector(skew(u, v)), Vector(((0, -1, 0), (-1, 0, 0), (0, 1, 0), (1, 0, 0))[k])
            along_ = Vector((out.y, -out.x, 0)) * .012 * (1 if i % 3 else -1)
            # Over the edge: up out of the patch, and down into the wall.
            own.tube([m_ @ (q + out * d + along_ * k + Vector((0, 0, z))) for d, k, z in ((-.030, -1, .050), (-.020, -.7, .063), (.006, .1, .062), (.022, .9, .036))], .0070, "thread", seg=4, caps=False, colour=thread)


for i, w in enumerate(WALLS):
    for a0, a1 in ((.08, DOOR - HALF - .05), (DOOR + HALF + .05, w.long - .08)) if i == 0 else ((.08, w.long - .08),):
        band(w, a0, a1)
patch(WALLS[0], 1.24, 1.06, .32, .36, 5, "#d9a548", WINE)
patch(WALLS[1], .62, 1.42, .52, .44, -6, "#7f9a72", "#f3e9d6")
patch(WALLS[1], 1.02, 1.22, .34, .30, 9, ROSE, GOLD, "woven", .013)      # half over the last one
patch(WALLS[2], .70, 1.55, .46, .52, 4, "#dd7ba6", PLUM)
patch(WALLS[2], 1.95, 1.18, .60, .40, -5, "#5f7fae", "#f3e9d6")
patch(WALLS[3], 1.85, 1.62, .44, .50, 6, "#b85a3f", GOLD)
# What is by the door: skeins hung out to dry, a box of flowers under the window, and boots that somebody has got out of.
w = WALLS[0]
porch_things = r.part("by_the_door", (hx, hy, hz), (0, HOUSE_YAW, 0), smooth_angle=60)


def skein(p, w, a, y, out, long, colour, thick=.017, loops=3):
    """Wool as it comes off the swift: a slack loop, with a tie round it."""
    face = Vector(w(0, 0, 1)) - Vector(w(0, 0, 0))
    for k in range(loops):
        wide, drop = .030 + .013 * k, long * (1 - .05 * k)
        hoop(p, [w(a + wide * math.sin(t) * (1 - .35 * math.cos(t)), y - drop / 2 + drop / 2 * math.cos(t), out + .012 * (k - 1) + .010 * math.sin(t * 2 + k)) for t in (TAU * j / 14 for j in range(14))], thick, "yarn", tuple(face), seg=6,
             colour=mix(colour, "#fff2e0", .10 * k))
    hoop(p, [w(a + .062 * math.sin(t), y - long * .62, out + .036 * math.cos(t)) for t in (TAU * j / 10 for j in range(10))], .008, "thread", (0, 1, 0), seg=5, colour=BONE)


porch_things.tube([w(2.665, 2.030, .115), w(2.995, 2.045, .115)], .015, "bark_gold", seg=8)
for a in (2.685, 2.975):
    porch_things.tube([w(a, 2.035, .02), w(a, 2.037, .13)], .013, "bark_plum", seg=7)
for a, long, c in ((2.735, .46, "#5f7fae"), (2.83, .55, "#dd7ba6"), (2.925, .42, GOLD)):
    skein(porch_things, w, a, 2.055, .115, long, c)
# The box hangs on two loops of cord.
porch_things.box((.58, .15, .17), w(.72, 1.005, .135), "bark_rose", (0, w.yaw, 1.5), bevel=.014, taper=1.06)
for a in (.52, .92):
    hoop(porch_things, [w(a, 1.005 + .092 * math.cos(t), .135 + .105 * math.sin(t)) for t in (TAU * j / 14 for j in range(14))], .010, "cord_fine", tuple(Vector(w(1, 0, 0)) - Vector(w(0, 0, 0))), seg=5, colour=GOLD)
for k in range(9):
    a, o = .47 + .0625 * k, .135 + .035 * (-1) ** k
    porch_things.ball(.046, w(a, 1.082, o), "yarn", (1.1, .8, 1), seg=6, colour=mix("#66793f", SAGE, (k * 5 % 7) / 7))
    if k % 2 == 0 or k == 5:
        bloom(porch_things, w(a, 1.09, o), .075 + .05 * ((k * 3) % 4) / 3, .050, ("#fff1dc", "#f7a3bf", "#8fa7e6", "#ffd0a6")[k % 4], GOLD if k % 4 else RED, .5, HOUSE_YAW + w.yaw - HOUSE_YAW + 40 * (k - 4))


def boot(p, m, slack):
    """Felted, on a sole of rope: a heel and a toe in another wool, creases at the ankle, a cuff turned down, and room for a foot. +z is its toe."""
    def rings(rows, colours):
        table, out = {}, []
        for row, c in zip(rows, colours):
            row = [m @ Vector(q) for q in row]
            table.update({tuple(q): c for q in row})
            out.append(row)
        p.loft(out, "yarn", soft=False, colour=lambda q: table[tuple(q)], soft_to=75)
    blue, toe_, cuff, dark = "#5f7fae", "#d98f86", "#e3a9b6", "#2b1830"
    bend = lambda z: .010 * ease((z - .02) / .12)                     # the inside of a foot is straighter
    foot = ((-.060, .024, .058), (-.052, .039, .080), (-.030, .049, .104), (.010, .050, .116), (.050, .049, .100), (.072, .050, .087), (.0725, .050, .0867), (.100, .053, .074), (.126, .049, .063), (.1265, .049, .0628), (.148, .037, .051), (.160, .019, .038))
    rings([[(math.sin(a) * wide + bend(z), .012 + (high - .012) * (.5 + .5 * math.copysign(abs(math.cos(a)) ** (.55 if math.cos(a) < 0 else .9), math.cos(a))), z) for a in (TAU * k / 14 for k in range(14))] for z, wide, high in foot],
          [toe_] * 2 + [blue] * 7 + [toe_] * 3)
    leg = ((.060, .046, .050, blue), (.094, .0485, .052, blue), (.106, .0535, .057, blue), (.118, .0480, .051, blue), (.131, .0535, .056, blue), (.144, .0495, .053, blue), (.180, .0520, .055, blue), (.206, .0545, .058, blue),
           (.2065, .0660, .070, cuff), (.212, .0695, .073, cuff), (.226, .0680, .072, cuff), (.240, .0690, .073, cuff), (.249, .0630, .067, cuff), (.246, .0560, .059, cuff), (.225, .0500, .053, dark), (.120, .0440, .047, dark), (.075, .0040, .004, "#120a14"))
    rings([[(math.sin(a) * rx + slack * 60 * y * .1, y + .004 * math.sin(a + 1) * (.10 < y < .15), math.cos(a) * rz - .004 - .02 * y) for a in (TAU * k / 14 for k in range(14))] for y, rx, rz, _ in leg], [c for *_, c in leg])
    edge = [(math.sin(a) * (.0495 if math.cos(a) > 0 else .044) * (1 + .10 * math.sin(a * 1) ** 2) + bend(.05 + .11 * math.cos(a)), .010, .050 + .1125 * math.cos(a)) for a in (TAU * k / 18 for k in range(18))]
    hoop(p, [m @ Vector(q) for q in edge], .0100, "cord_fine", seg=6, colour="#e2c08a")
    p.tube([tuple(m @ Vector(q)) for q in ((-.010, .214, -.079), (-.010, .256, -.086), (0, .272, -.086), (.010, .256, -.086), (.010, .214, -.079))], .0045, "thread", seg=5, colour=GOLD)


for a, out, yaw_, lean_ in ((1.17, .27, 6, 0), (1.34, .30, -14, 7)):
    at = Vector(w(a, 0, out))
    at.y = max(ground(at.x + dx, at.z + dz) for dx in (-.09, .09) for dz in (-.09, .09)) + .004
    m_ = place(tuple(at), (0, w.yaw + yaw_, 0))
    boot(porch_things, m_ @ Matrix.Diagonal((1 if lean_ else -1, 1, 1, 1)), lean_ * .001)


def rag_rug(p, at, rx, rz, yaw, colours):
    """Plaited rags, sewn round and round."""
    n, turns_ = len(colours), 54
    m, since = place(at, (0, yaw, 0), (rx, 1, rz)), len(p.bm.faces)

    def plait(u, v):
        """Two edges and a crest to each plait, and the crest half a strand further on: that is what makes the arrows."""
        j = round(v * 2 * n)
        a = TAU * (u + .5 * (j % 2) / turns_)
        out = j / 2 / n
        return m @ Vector((math.sin(a) * out, .003 if j == 2 * n else .021 if j % 2 else .010, math.cos(a) * out))
    p.sheet(plait, turns_, 2 * n, "cord_fine", uv_scale=(12, n), colour="#ffffff", soft_to=70)
    p.bm.faces.ensure_lookup_table()
    made = p.bm.faces[since:]
    p.bm.normal_update()
    if sum(g.normal.y for g in made) < 0:
        bmesh.ops.reverse_faces(p.bm, faces=made)
    back, order = m.inverted(), {}
    for g in made:
        q = back @ g.calc_center_median()
        strand = math.floor(math.atan2(q.x, q.z) / TAU * turns_ + (.25 if int(q.xz.length * 2 * n) % 2 else -.25) + 100) % 3
        c = rgb(mix(colours[min(n - 1, int((1 - q.xz.length) * n))], ("#fff2e0", "#2a1026", "#ffffff")[strand], (.13, .16, 0)[strand]))
        for l in g.loops:
            l[p.col] = (*c, l[p.col][3])


at = Vector(w(DOOR - .02, 0, .56))
at.y = max(ground(at.x + dx, at.z + dz) for dx in (-.45, 0, .45) for dz in (-.3, 0, .3)) - .004
rag_rug(porch_things, tuple(at), .50, .33, w.yaw + 4, (PLUM, ROSE, "#f0dcc0", "#5f7fae", GOLD, ROSE))

# The roof is a rug, folded over and roped along every edge.
rug = r.part("holdfast_roof", (hx, hy, hz), (0, HOUSE_YAW, 0), smooth_angle=50)


def marbled(c):
    t_ = flora.bumps(c.x + 3, c.z - c.y * .5, .62, 11) + .35 * flora.bumps(c.x, c.z + c.y, 1.3, 4)
    return (ROSE, "#dd7ba6", PLUM, "#b8326c", BLUSH, "#7a4a92")[math.floor(t_ * 6.5) % 6]


for (a, b, c, d), many in zip(SLOPES, (34, 26, 32, 28)):
    lay = lambda u, v: a.lerp(b, u).lerp(d.lerp(c, u), v) + Vector((0, .014 * math.sin(u * 17) * math.sin(math.pi * u) * (1 - v), 0))
    since = len(rug.bm.faces)
    rug.sheet(lambda u, v: lay(1 - u, v), round(many * .8), 11, "knit", uv_scale=(many / 7, 3), colour="#ffffff")
    dye(rug, since, marbled)
    # From inside it is the back of a rug, all one colour.
    n = (b - a).cross((c + d) / 2 - a).normalized() * .05
    under = [q - n if n.y > 0 else q + n for q in (a, b, c, d)]
    rug.sheet(lambda u, v: under[0].lerp(under[1], u).lerp(under[3].lerp(under[2], u), v), 4, 3, "knit", uv_scale=(many / 7, 3), colour="#8b4a6b")
rope = lambda pts, thick, c: rug.tube([tuple(q) for q in pts], thick, "cord", seg=7, colour=c)
for i in range(4):
    a, b = EAVES[i], EAVES[(i + 1) % 4]
    rope((a, b), .052, ROSE)
    rope((a, RIDGE[0] if i in (0, 3) else RIDGE[1]), .046, BLUSH)
    n = round((b - a).length / .24)
    for k in range(n):
        q = a.lerp(b, (k + .5) / n)
        tassel(rug, q - Vector((0, .028, 0)), .19 + .035 * (k % 2), THREADS[(k + i) % 7], THREADS[(k + i + 3) % 7])
rope(RIDGE, .058, GOLD)
for q in (*EAVES, *RIDGE):
    rug.ball(.088, tuple(q), "pile", seg=12, rough=.10, colour=GOLD)

# The needles: in at the ground on one side, across, and out through the rug on the other.
pins = r.part("needles", (hx, hy, hz), (0, HOUSE_YAW, 0), solid=True, touch=dict(sounds=["wood_1", "wood_2"], volume=.35, size=[4.2, 1.5, .5], at_local=[0, .9, -.06]), **ROUND)
for s, z, top_y, c in ((1, .14, 6.75, RED), (-1, -.24, 6.45, RED)):
    lean = Vector((s * .53, .848, 0)).normalized()
    cross_ = Vector((-.05, 3.62, z))
    low = min((cross_ + lean * -k / 50 for k in range(150, 260)), key=lambda q: abs(q.y - ground(q.x, q.z) + .06))
    high = cross_ + lean * ((top_y - cross_.y) / lean.y)
    far = (high - low).length
    at = lambda k: tuple(low + lean * (far * k))
    pins.tube([at(0), at(.10), at(.24), at(.93), at(1)], [.012, .040, .058, .062, .040], "bone", seg=14, colour=BONE)
    # The eye is the end drawn out into a long ring.
    side = Vector((lean.y, -lean.x, 0))
    eye_ = high + lean * .20
    hoop(pins, [eye_ + lean * math.cos(a) * .235 + side * math.sin(a) * .066 for a in (TAU * k / 18 for k in range(18))], .029, "bone", (0, 0, 1), seg=7, colour=BONE)
    # Through the eye, round, and down beside it into the roof.
    hole = min((cross_ + lean * k / 100 for k in range(0, 200)), key=lambda q: abs(under_roof(q.x, q.z) - q.y))
    pins.tube(smooth([eye_ + side * .10 + Vector((0, -.42, -.05)), eye_ + side * .10 + Vector((0, -.16, -.06)), eye_ + lean * .10 + Vector((0, 0, -.045)), eye_ + lean * .06, eye_ + lean * .02 + Vector((0, 0, .06)),
                      high - lean * .35 + Vector((0, 0, .090)), hole + lean * .5 + Vector((0, 0, .100)), hole - lean * .15 + Vector((0, 0, .095))], 3), .021, "cord_fine", seg=6, colour=c)
    round_limb(pins, high - lean * .35, lean, .062, .024, c, "cord_fine", 14, 5)
    # Stitched where it goes through anything.
    wall = next(q for q in (low + lean * k / 100 for k in range(400)) if (q.x - WALLS[1 if s < 0 else 3].a.x) * -s <= .02)
    for q in (hole, hole + lean * .05):
        round_limb(pins, q, lean, .060, .026, c, "cord_fine", 12, 4)
    # Where it goes into the wall the hole is oversewn, like a buttonhole.
    w = WALLS[1 if s < 0 else 3]
    flat = (Vector(w(0, 0, 1)) - Vector(w(0, 0, 0))).normalized()
    q = low + lean * ((Vector(w(0, 0, .040)) - low).dot(flat) / lean.dot(flat))
    long_ = (lean - flat * lean.dot(flat)).normalized()
    wide_, stretch = flat.cross(long_), 1 / abs(lean.dot(flat))
    rim = lambda a, k: q + (long_ * math.cos(a) * stretch + wide_ * math.sin(a)) * k
    hoop(pins, [rim(TAU * k / 20, .068) + flat * .006 for k in range(20)], .017, "cord_fine", flat, seg=6, colour=c)
    for k in range(20):
        a = TAU * k / 20
        pins.tube([rim(a, .057) + flat * .010, rim(a + .03, .071) + flat * .027, rim(a + .07, .098) + flat * -.004], .0085, "thread", seg=4, caps=False, colour=c)
    # And the end of the thread, out through the wall and pegged down where anybody can pluck it.
    peg = Vector((-s * 3.02, 0, z + .34 * s))
    peg.y = ground(peg.x, peg.z)
    start = Vector((WALLS[1 if s < 0 else 3](.95 if s < 0 else 1.75, 2.22)))
    d = start - peg
    pitch, yaw_ = math.degrees(math.acos(d.normalized().y)), math.degrees(math.atan2(d.x, d.z))
    m_ = house_at @ place(tuple(peg), (0, yaw_, 0)) @ place((0, 0, 0), (pitch, 0, 0))
    e = m_.to_3x3()
    line = r.part("tail", tuple(house_at @ (peg + Vector((0, .05, 0)))), (0, HOUSE_YAW, 0), touch=dict(sounds=["thread_0", "thread_2", "thread_4"] if s > 0 else ["thread_1", "thread_3", "thread_5"], volume=.55, burst="petals", count=5, reach=14,
                                                                                                        size=[abs(d.x) * .8, d.y * .8, .22], at_local=[d.x / 2, d.y / 2, d.z / 2]), **ROUND)
    line.tube([(0, 0, 0), tuple(d - Vector((0, .05, 0)))], .017, "cord_fine", seg=7, colour=c)
    # Whittled: a head that has been hit, a notch for the thread, and a point.
    low_, high_ = Vector((s * .05, -.30, 0)), Vector((-s * .03, .165, 0))
    line.tube([low_.lerp(high_, k) for k in (0, .10, .30, .60, .655, .70, .745, .80, .945, .985, 1)], [.004, .016, .028, .030, .029, .0225, .0225, .030, .0325, .031, .025], "bark_gold", seg=10, _smooth=True, colour=lambda q: "#ffffff" if q.y < .145 else "#f0dcc0")
    round_limb(line, (0, .015, 0), (-s * .08, .46, 0), .030, .017, c, "cord_fine", 12, 5)

# Over the door is what they are mending: a warp with three wefts in it, and more to come.
w = WALLS[0]
frame_ = r.part("mending_frame", (hx, hy, hz), (0, HOUSE_YAW, 0), touch=dict(sounds=[f"thread_{k}" for k in range(6)], volume=.4, burst="petals", count=4, size=[w.long - .5, .8, .35], at_local=list(w(w.long / 2, 2.58, .20))), **ROUND)
LO, HI, OUT = 2.36, 2.90, .20
for y, c in ((LO, "bark_gold"), (HI, "bark_rose")):
    since = len(frame_.bm.faces)
    frame_.tube([w(.22, y, OUT), w(w.long - .22, y + .03, OUT)], .034, c, seg=10)
    wind(frame_, since, 4)
    for a, side in ((.22, -1), (w.long - .22, 1)):      # a cap on each end, so that nothing slides off
        p_ = Vector(w(a, y + (.03 if side > 0 else 0), OUT))
        d_ = (Vector(w(1, 0, 0)) - Vector(w(0, 0, 0))) * side
        frame_.tube([p_ + d_ * k for k in (-.004, .002, .022, .040, .050, .053)], [.036, .045, .048, .040, .022, .004], "bark_plum", seg=9, _smooth=True)
    for a in (.36, w.long - .36):
        frame_.tube([w(a, y + .015, -.02), w(a, y + .015, OUT)], .026, "bark_plum", seg=8)
many = 21
for k in range(many):
    a = .44 + (w.long - .88) * k / (many - 1)
    frame_.tube([w(a, LO, OUT), w(a, (LO + HI) / 2, OUT + .008 * (1 if k % 2 else -1)), w(a, HI + .015, OUT)], .0105, "cord_fine", seg=5, caps=False, colour=GOLD if k % 5 == 2 else BONE)
for j, c in enumerate((ROSE, BONE, WINE)):
    # As thick as a thumb, hardly spun, over one thread and under the next: a turn at each and a place between each two.
    line = []
    for k in range(-2, 4 * many - 1):      # it lies against each thread for a while and crosses quickly to the next
        a = .44 + (w.long - .88) * k / 4 / (many - 1)
        c_ = math.cos(math.pi * (k / 4 + j))
        line.append(w(a, LO + .080 + .072 * j + .012 * math.sin(a * 2.6 + j * 2) + .0016 * math.sin(k * 2.7), OUT + .0235 * math.copysign(abs(c_) ** .75, c_)))
    since = len(frame_.bm.faces)
    frame_.sweep([(.0165 * math.sin(a), .0355 * math.cos(a)) for a in (-TAU * q / 6 for q in range(6))], line, "yarn", smooth_path=True, colour=c)
    wind(frame_, since)
    # Its end, thin where it was pulled off, hangs down behind the last thread.
    e_, f_ = Vector(line[-1]), (Vector(line[-1]) - Vector(line[-3])).normalized()
    frame_.tube([e_ - f_ * .010, e_ + f_ * .024 - Vector((0, .006, 0)), e_ + f_ * .040 - Vector((0, .040, 0)), e_ + f_ * .038 - Vector((0, .075, 0))], [.017, .014, .010, .003], "yarn", seg=6, _smooth=True, colour=c)

# The door is a cloth, hitched to one side.
cloth = r.part("door_cloth", tuple(house_at @ Vector(w(DOOR - .22, 2.10, -.075))), (0, HOUSE_YAW + w.yaw, 0), swing=dict(sounds=["cloth_0", "cloth_1"], volume=.4, stiffness=16, damping=1.8, push=16, limit=24), loose=True, **ROUND)
since = len(cloth.bm.faces)
slab(cloth, lambda u, v: (-.32 + .56 * u + .10 * (1 - v) * (u - .4), -1.77 * v - .010, .030 * math.sin(u * 15) * min(1, v * 4 + .2)), 9, 20, "woven", .016, (1.0, 3.3), colour="#ffffff")
dye(cloth, since, lambda c: (BONE, BONE, RED, GOLD, BONE, "#4d5fae", ROSE, BONE)[int(-c.y / 1.9 * 15) % 8])
cloth.tube([(-.36, .02, 0), (.29, .02, 0)], .020, "bark_rose", seg=10)
for s, x in ((-1, -.372), (1, .302)):
    cloth.ball(.030, (x, .02, 0), "bark_gold", (.8, 1, 1), seg=8)
# Looped to its stick, and the ends of its warp knotted along the bottom.
for k in range(6):
    x = -.325 + .1062 * k
    hoop(cloth, [(x + .003 * math.sin(t), .006 + .034 * math.cos(t), .027 * math.sin(t)) for t in (TAU * j / 9 for j in range(9))], .0066, "thread", (1, 0, 0), seg=4, colour=RED)
for k in range(8):
    u = (k + .5) / 8
    tassel(cloth, (-.32 + .56 * u, -1.772, .030 * math.sin(u * 15) - .008), .085, BONE, BONE, (.004 * (-1) ** k, .003), .9)

# Inside: somewhere to sit and wind wool, wool, and a lantern.
w = WALLS[2]
bunk = r.part("bunk", (hx, hy, hz), (0, HOUSE_YAW, 0), solid=True, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35, size=[1.7, .4, .7], at_local=list(w(1.42, .5, -.40))), smooth_angle=48)
turned_ = (0, w.yaw, 0)
for a in (.62, 2.22):
    # A board on its edge, cut away underneath so that it stands on two feet.
    inner_ = [(.150 * math.cos(t), -.185 + .062 * math.sin(t)) for t in (math.pi * k / 8 for k in range(9))]
    bunk.plate([(-.30, -.185), *inner_[::-1], (.30, -.185), (.275, .06), (.285, .185), (-.285, .185), (-.275, .06)], .075, w(a, .24, -.40), "bark_gold", (0, w.yaw + 90, 0), bevel=.010)
for k, (o, wide_, up_) in enumerate(((-.186, .216, 0), (.036, .212, .0012), (.252, .206, -.0010))):      # three boards, a finger's width apart
    bunk.box((1.86 - .014 * (k % 2), .054, wide_), w(1.42 + .004 * k, .4175 + up_, -.40 + o - .005), "planks_dark", turned_, bevel=.010, segments=1)
    for a in (.62, 2.22):                 # pegged to the feet
        bunk.lathe([(.0125, 0), (.0105, .0035), (0, .0045)], w(a, .4442 + up_, -.40 + o - .005), "bark_gold", 9, caps=False)
bunk.tube([w(.60, .15, -.40), w(2.24, .15, -.40)], .021, "bark_plum", seg=12)
for a in (.62, 2.22):                     # the rail goes through, and a wedge holds it
    bunk.box((.022, .075, .016), w(a + (-.062 if a < 1 else .062), .152, -.40), "bark_rose", turned_, bevel=.003)


ROUND_IT = [(.298, -.030), (.298, .025), (.289, .050), *((.265 - .06625 * k, .0560) for k in range(9)), (-.289, .050), (-.298, .025), (-.298, -.030), (-.285, -.055), (0, -.060), (.285, -.055)]


def tick(u, v):
    """A sack of wool with a buttoned top, that has been slept on."""
    i, j = round(u * 18) % 18, round(v * 14)
    a = (-.89, -.875, -.84, -.70, -.525, -.35, -.175, 0, .175, .35, .525, .70, .84, .875, .89)[j] if 0 < j < 14 else math.copysign(.885, j - 7)
    slim = (.0, .72, .93)[j] if j < 3 else (.0, .72, .93)[14 - j] if j > 11 else 1
    x, y = ROUND_IT[i]
    if y > .055:
        y -= .010 * (j % 2 == 1) * (1 - abs(x) / .4) + .006 * (1 - (a / .9) ** 2)
    return w(1.42 + a, .506 + y * slim, -.40 + x * (.9 + .1 * slim) * (1 if slim else 0))


since = len(bunk.bm.faces)
bunk.sheet(tick, 18, 14, "woven", uv_scale=(2.6, 3.3), colour="#ffffff", soft_to=80)
dye(bunk, since, lambda c: BONE)
bunk.bm.faces.ensure_lookup_table()
mid_ = Vector(w(1.42, .506, -.40))
made = bunk.bm.faces[since:]
bunk.bm.normal_update()
if sum(g.normal.dot(g.calc_center_median() - mid_) * g.calc_area() for g in made) < 0:
    bmesh.ops.reverse_faces(bunk.bm, faces=made)
for g in made:                            # ticking: a stripe down it, every so often
    q = w.m.inverted() @ g.calc_center_median()
    if q.y > .54 and math.floor((q.z + .40 + .265) / .06625) % 2 and abs(q.z + .40) < .262:
        for l in g.loops:
            l[bunk.col] = (*rgb("#c98a9c"), l[bunk.col][3])
# A cord sewn in all round, where the top of the ticking meets its side.
round_ = [(a, .2925, .5520 - .003 * (1 - (a / .9) ** 2)) for a in (-.80, -.40, 0, .40, .80)]
round_ = [*round_, (.862, .280, .551), (.878, .240, .5485), *((a, -z, y) for a, z, y in ((.878, .240, .5485), (.862, .280, .551), *round_[::-1])), (-.862, -.278, .549), (-.878, -.235, .5455), (-.878, .235, .5455), (-.862, .278, .549)]
hoop(bunk, [w(1.42 + a, y, -.40 + z) for a, z, y in round_], .0068, "cord_fine", seg=5, colour="#c98a9c")
# The blanket is thrown over the front of it, and lies as it fell.
ACROSS, DOWN = 20, 13


def thrown(u, v):
    a, s = .93 + .95 * u + .030 * math.sin(v * 3 + 1) * v, .02 + .90 * v
    ridge = max(0, math.sin(a * 9.5 + s * 5 + .7)) ** 3
    if s < .50:
        out, y = -.115 - s, .5735 + .024 * ridge * math.sin(math.pi * min(1, s / .50)) + .006
    elif s < .62:                         # over the edge
        k = (s - .50) / .12 * math.pi / 2
        out, y = -.615 - .140 * math.sin(k), .5795 - .080 * (1 - math.cos(k))
    else:
        d = s - .62
        out, y = -.755 - (.010 + .026 * d / .3) * (1 + math.sin(a * 16 + .6)), .4995 - d
    return w(a, y, out)


since = len(bunk.bm.faces)
slab(bunk, lambda u, v: thrown(1 - u, v), ACROSS, DOWN, "knit", .013, (1.5, 1.5), colour="#ffffff", soft_to=80)
BANDS = {3: PLUM, 4: PLUM, 5: PLUM, 7: BONE, 9: GOLD, 10: GOLD, 11: GOLD, 13: BONE}
bunk.bm.faces.ensure_lookup_table()
for g in bunk.bm.faces[since:]:           # by the row of stitches, however it lies
    c = rgb(BANDS.get(math.floor((1 - sum(l[bunk.uv].uv.x for l in g.loops) / len(g.loops) / 1.5) * ACROSS), "#dd7ba6"))
    for l in g.loops:
        l[bunk.col] = (*c, l[bunk.col][3])
hem = [thrown(k / ACROSS, 1) for k in range(ACROSS + 1)]
bunk.tube([tuple(Vector(q) - Vector((0, .004, 0))) for q in hem], .0125, "cord_fine", seg=6, colour=WINE)


def pillow(u, v, inv=place(w(2.10, .600, -.40), (0, w.yaw + 9, 0))):
    """Two squares sewn together and stuffed, with a hollow where a head was."""
    j = round(v * 9)
    far_ = (0, .5, .82, .96, 1, .96, .84, .62, .34, 0)[j]
    a = TAU * (1 - u)
    square = (abs(math.sin(a)) ** 4 + abs(math.cos(a)) ** 4) ** -.25
    ear = 1 + .05 * (abs(math.sin(2 * a)) ** 6)
    y = (-1 if j < 4 else 1) * .068 * max(0, 1 - far_ ** 2.6) ** .6
    if j > 4:
        y = y * 1.15 - .030 * max(0, 1 - far_ / .6) + .006 * math.sin(a * 5) * far_ * (far_ < .97)
    return inv @ Vector((math.sin(a) * far_ * .165 * square * ear, max(y, -.030), math.cos(a) * far_ * .215 * square * ear))


bunk.sheet(pillow, 24, 9, "knit", uv_scale=(2.2, .9), colour=SAGE, soft_to=85)
hoop(bunk, [pillow(1 - k / 24, 4 / 9) for k in range(24)], .0085, "cord_fine", seg=5, colour="#f0dcc0")
r.spot("seat", tuple(house_at @ Vector(w(1.36, .59, -.46))), (0, HOUSE_YAW + w.yaw + 180, 0), name="bunk")
shelf = r.part("wool_shelf", (hx, hy, hz), (0, HOUSE_YAW, 0), touch=dict(sounds=["cloth_0", "wood_0"], volume=.3, size=[1.9, .35, .35], at_local=list(w(1.40, 1.62, -.16))), **ROUND)
shelf.box((1.92, .035, .24), w(1.40, 1.50, -.150), "bark_gold", (0, w.yaw, 1.6), bevel=.008)
for a in (.70, 2.10):
    shelf.tube([w(a, 1.22, -.03), w(a, 1.485 + (a - 1.40) * .028, -.22)], .022, "bark_plum", seg=8)
for k in range(8):
    a, size = .58 + .232 * k, (.082, .094, .076, .090)[k % 4]
    wound(shelf, w(a, 1.5155 + (a - 1.40) * .028 + size * .955, -.15), size, THREADS[(k * 3) % 7], 20 + k, 1, seg=22)
    if k % 3 == 1:                        # the end of this one hangs over the edge
        o, c_ = -.15 - size * .93, mix(THREADS[(k * 3) % 7], "#ffffff", .14)
        y_ = 1.5155 + (a - 1.40) * .028
        shelf.tube(smooth([w(a, y_ + size * 1.2, o + .012), w(a + .02, y_ + size * .55, o - .006), w(a + .035, y_ + .004, -.262), w(a + .040, y_ - .020, -.276), w(a + .034, y_ - .10, -.274), w(a + .046, y_ - .17 - .02 * k, -.270)], 2), .0042, "thread", seg=5, colour=c_)
# A rug, skeins on a rail, and a stool with what they put down when they went out: tea, and most of a square.
snug = r.part("snug", (hx, hy, hz), (0, HOUSE_YAW, 0), touch=dict(sounds=["cloth_0", "wood_0"], volume=.3, size=[.5, .6, .5], at_local=[.62, .38, -.30]), smooth_angle=60)
rag_rug(snug, (.02, .071, .10), .80, .58, 12, (WINE, "#f0dcc0", ROSE, PLUM, GOLD, "#5f7fae", "#f0dcc0", ROSE))
w = WALLS[3]
snug.tube([w(1.78, 1.86, -.10), w(2.50, 1.835, -.10)], .016, "bark_gold", seg=8)
for a in (1.83, 2.45):
    snug.tube([w(a, 1.848, -.02), w(a, 1.848, -.12)], .014, "bark_plum", seg=7)
for a, long, c in ((1.91, .52, SAGE), (2.025, .60, "#5f7fae"), (2.14, .48, "#e08a55"), (2.255, .57, "#e3a9b6"), (2.37, .50, "#8a6aa6")):
    skein(snug, w, a, 1.868, -.10, long, c, .021, 2)
sx_, sz_ = .62, -.30
for k in range(3):
    a = TAU * k / 3 + .5
    # Turned: a foot, a bead, a swelling where the rungs go in, a neck.
    snug.tube([(sx_ + math.sin(a) * .165, .065, sz_ + math.cos(a) * .165) if y == .065 else (sx_ + math.sin(a) * (.165 - .075 * (y - .065) / .355), y, sz_ + math.cos(a) * (.165 - .075 * (y - .065) / .355)) for y in (.065, .080, .135, .150, .280, .325, .345, .42)], [.012, .0155, .0205, .0175, .0225, .0205, .0165, .0195], "bark_plum", seg=10, _smooth=True)
for k in range(3):                       # a rung from each leg to the next, none of them level with another, and the ends of the legs showing in the seat
    ends = []
    for a, y in ((TAU * k / 3 + .5, .17 + .035 * k), (TAU * (k + 1) / 3 + .5, .175 + .035 * k)):
        out = .165 - .075 * (y - .065) / .355
        ends.append((sx_ + math.sin(a) * out, y, sz_ + math.cos(a) * out))
    snug.tube(ends, .0105, "bark_rose", seg=7, caps=False)
    a = TAU * k / 3 + .5
    snug.lathe([(.0165, .450), (.0155, .4575), (0, .4582)], (sx_ + math.sin(a) * .100, 0, sz_ + math.cos(a) * .100), "bark_plum", 9, caps=False)
snug.lathe([(.12, .405), (.165, .418), (.172, .436), (.160, .452), (.150, .4545), (.146, .4515), (.142, .4545), (0, .4555)], (sx_, 0, sz_), "bark_gold", 30)
# Thrown by somebody: a foot left bare of glaze, a belly, and a lip.
snug.lathe([(0, .003), (.024, .002), (.0255, 0), (.0285, 0), (.0295, .005), (.0345, .011), (.0350, .0115), (.0395, .026), (.0405, .046), (.0385, .066), (.0392, .082), (.0385, .0860), (.0362, .0862), (.0345, .080), (.0335, .060)], (sx_ + .075, .455, sz_ - .055), "bone", 22, caps=False,
           colour=lambda q: "#c9a27c" if q.y < .4662 else "#dfe6ee" if q.y > .5400 else "#5f7fae")
snug.lathe([(.0345, .068), (0, .068)], (sx_ + .075, .455, sz_ - .055), "bone", 24, caps=False, colour="#8a4a22")
snug.tube(smooth([(sx_ + .112, .524, sz_ - .055), (sx_ + .143, .518, sz_ - .055), (sx_ + .143, .484, sz_ - .055), (sx_ + .112, .474, sz_ - .055)], 4), .0055, "bone", seg=8, colour="#5f7fae")
slab(snug, lambda u, v: (sx_ - .135 + .17 * u, .4735 + .012 * math.sin(u * 5 + v * 3) - max(0, v - .62) ** 1.5 * .55, sz_ - .06 + .25 * min(v, .82)), 6, 9, "knit", .008, (.5, .5), colour="#e08a55")
for d, c in ((-.012, "bark_rose"), (.012, "bark_gold")):
    a, b = Vector((sx_ - .19, .486, sz_ - .060 + d)), Vector((sx_ + .052, .488, sz_ - .062 - d))
    snug.tube([a.lerp(b, k) for k in (-.055, -.045, -.015, 0, .015, .90, 1)], [.003, .0085, .0095, .0060, .0045, .0045, .0010], c, seg=8, _smooth=True)
# Every stitch of the last row is a loop over the needle. The wool goes from the end of it down to the ball.
for k in range(12):
    x, d = sx_ - .130 + .0142 * k, -.004
    z = sz_ - .060 - .012 + .024 * (x - sx_ + .19) / .242
    snug.tube([(x, .478, z + .013), (x + .002, .4895, z + .008), (x + .003, .4935, z), (x + .002, .4895, z - .007), (x, .479, z - .008)], .0034, "thread", seg=3, caps=False, colour="#e08a55")
ball_ = Vector((sx_ - .24, .0905 + .062, sz_ + .24))
wound(snug, tuple(ball_), .065, "#e08a55", 31, 2, 1, seg=14)
snug.tube(smooth([(sx_ + .028, .480, sz_ - .055), (sx_ - .05, .487, sz_ - .110), (sx_ - .165, .470, sz_ - .085), (sx_ - .205, .36, sz_ - .02), (sx_ - .225, .20, sz_ + .10), (sx_ - .235, .165, sz_ + .172), tuple(ball_ + Vector((.01, .035, -.050)))], 3), .0030, "thread", seg=5, caps=False, colour="#e08a55")
lamp_at = Vector((.30, 2.42, -.52))
hook = under_roof(lamp_at.x, lamp_at.z) - .02 - lamp_at.y
lantern = r.part("wool_lantern", tuple(house_at @ lamp_at), lamp=dict(bulb="lit_paper", also=["holdfast_panes"], light=dict(colour="#ffbd72", power=3.2, reach=4.5, at=[0, -.02, 0], bulb=.14)), loose=True, **ROUND)
lantern.ball(.125, (0, 0, 0), "lit_paper", (1, 1.12, 1), seg=20)
# Stretched between two rings of cane, and a tassel at the bottom of it.
for y, k in ((.134, .052), (-.134, .052)):
    hoop(lantern, [(math.cos(a) * k, y, math.sin(a) * k) for a in (TAU * j / 14 for j in range(14))], .0085, "bark_gold", seg=5)
tassel(lantern, (0, -.136, 0), .12, WINE, GOLD)
for k in range(4):
    a = math.pi * k / 4
    hoop(lantern, [(math.cos(a) * math.sin(b) * .131, math.cos(b) * .146, math.sin(a) * math.sin(b) * .131) for b in (TAU * j / 16 for j in range(16))], .0060, "thread", (-math.sin(a), 0, math.cos(a)), seg=4, colour=WINE)
lantern.tube([(0, .135, 0), (0, hook, 0)], .009, "cord_fine", seg=6, caps=False, colour=WINE)
lantern.ball(.030, (0, .15, 0), "yarn", seg=12, colour=GOLD)
r.light(tuple(house_at @ Vector((.10, 2.0, .10))), "#ffc685", 3.4, 5, bulb=.2)

# A running stitch in thick blue-black cord, from the mat to the tree, for anyone who is lost.
stitch = r.part("stitches", lm=0, **ROUND)
way = smooth([(.35, 3.1), (.95, 4.3), (2.3, 6.2), (3.7, 7.1), (4.1, 8.5)], 14)
walk = [0]
for a, b in zip(way, way[1:]):
    walk.append(walk[-1] + math.dist(a, b))


def along_way(s):
    for i in range(len(way) - 1):
        if walk[i + 1] >= s:
            k = (s - walk[i]) / (walk[i + 1] - walk[i])
            return way[i][0] + (way[i + 1][0] - way[i][0]) * k, way[i][1] + (way[i + 1][1] - way[i][1]) * k
    return way[-1]


s = .1
while s + .52 < walk[-1]:
    line = []
    for k in range(9):
        x, z = along_way(s + .52 * k / 8)
        line.append((x, level(x, z) - .05 + .082 * math.sin(math.pi * k / 8) ** .6, z))
    stitch.tube(line, .030, "cord_fine", seg=6, colour="#7d62d6")
    s += .86

# ---------------------------------------------------------------- what grows
def yarn_tree(x, z, tall, wide, bark, colour, tip, seed):
    """Three-ply, let out at the top like an umbrella, with string for leaves."""
    y = level(x, z)
    p = r.part("yarn_tree", (x, y, z), solid=True, **ROUND, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35))
    top = None
    for i in range(3):
        line = []
        for h in (0, .035, .07, .11, .16, .22, .29, .36, .43, .5, .58, .66, .74, .82, .91, 1):
            a = TAU * i / 3 + h * 7.5 + seed
            thick = .115 * (1 - .45 * h) + .10 * max(0, 1 - h / .12) ** 2
            out = thick * 1.12 + .16 * max(0, 1 - h / .18) ** 2
            line.append((math.sin(a) * out + .25 * math.sin(h * 2.6 + seed) * h, -.25 + h * (tall + .25), math.cos(a) * out + .20 * math.sin(h * 3 + seed * 2) * h, thick))
        limb(p, line, bark, steps=1, seg=9)
        top = line[-1]
    wind(p, 0, 2, turned=False)
    hub = (.25 * math.sin(2.6 + seed), tall, .20 * math.sin(3 + seed * 2))
    for k in range(3):
        round_limb(p, (hub[0], tall - .22 + k * .075, hub[2]), (0, 1, 0), .135, .04, THREADS[(seed + k * 2) % 7], n=14)
    leaves = r.part("yarn_leaves", (x, y, z), lm=0, **ROUND)
    for i in range(8):
        a = TAU * i / 8 + seed * .7 + rng.uniform(-.15, .15)
        ln = wide * rng.uniform(.8, 1.1)
        q = [(hub[0] + math.sin(a) * ln * d, hub[1] + yy, hub[2] + math.cos(a) * ln * d) for d, yy in ((0, -.06), (.35, .55), (.72, .72), (1, .50))]
        limb(leaves, [(*q[0], .055), (*q[1], .042), (*q[2], .028), (*q[3], .012)], bark, steps=2, seg=6)
        burst(leaves, q[3], .68, rng, 13, colour, tip, up=.02, heart=.42, more=1)
        burst(leaves, q[2], .76, rng, 12, mix(colour, "#301030", .15), tip, up=.08, heart=.40, more=1)
        if i % 2:
            burst(leaves, q[1], .66, rng, 10, colour, tip, up=.45)
    burst(leaves, (hub[0], hub[1] + .16, hub[2]), .8, rng, 16, colour, tip, up=.6, heart=.44)


yarn_tree(-7.6, 4.0, 3.5, 1.7, "bark_gold", "#ec9a5c", "#ffe0b4", 1)
yarn_tree(-8.2, 14.0, 4.3, 2.0, "bark_plum", "#c9509a", "#fbb6d4", 2)
yarn_tree(9.6, 13.6, 3.9, 1.8, "bark_rose", "#a9c088", "#f4f2c4", 3)
# Pines at the edge, going up into the light: knitted skirts on a pole, each let down over the next, bound off along the hem.
r.mat("skirt", lifted(1.24), tex="knit", tile=.62, gloss=.06, relief=1.0, wrap=.8, sway=.03, twosided=True)
HEM = (0, .48, .93, 1)


def pine(p, at, tall, wide, dice, dark, tip, hem, tiers):
    x, y, z = at
    lean, way = dice.uniform(.01, .045) * tall, dice.uniform(0, TAU)
    pole = lambda h: Vector((x + math.sin(way) * lean * max(0, h / tall) ** 1.6, y + h, z + math.cos(way) * lean * max(0, h / tall) ** 1.6))
    foot = .035 * tall ** .8 + .06
    p.tube([pole(-.4), pole(.0), pole(.25), pole(tall * .5), pole(tall * .98)], [foot * 1.7, foot * 1.45, foot * 1.05, foot * .7, foot * .28], "bark_rose", seg=6, caps=False)
    bare = dice.uniform(.13, .19)
    for t in range(tiers):
        f = t / tiers
        low = tall * (bare + (.95 - bare) * f ** .93)
        head = min(tall * .985, low + tall * (.95 - bare) / tiers * (1.75 - .3 * f))
        reach, n = wide * (1 - f) ** .82 * dice.uniform(.90, 1.10) + .10 * wide, (7, 6, 6, 5, 5, 4, 4, 4)[t]
        spin, tip_ = dice.uniform(0, TAU), dice.uniform(0, TAU)
        table, top, under = {}, pole(head), pole(low)

        def cloth(u, v):
            v = HEM[round(v * 3)] if t < 2 else (0, .93, 1)[round(v * 2)]      # what the next one up hides
            a = TAU * u
            lobe = 0 if round(u * n * 3) % 3 == 0 else 1                            # round scallops, with a nick between two
            out = reach * (.05 + .95 * v ** 1.12) * (1 - (.15 - .15 * lobe) * v ** 2)
            up = 1 - v ** .88 + (.13 * (1 - lobe) + .05 * math.sin(a + tip_)) * v ** 2 - .10 * v ** 4
            q = under.lerp(top, up) + Vector((math.sin(a + spin) * out, 0, math.cos(a + spin) * out))
            table[tuple(q)] = mix(dark, tip, .08 + .84 * v ** 1.6 * (.55 + .45 * lobe))
            rims.append(q) if v == 1 else None
            return q
        rims, since = [], len(p.bm.faces)
        p.sheet(cloth, n * 3, 3 if t < 2 else 2, "skirt", uv_scale=(max(2, round(reach * 1.7)), max(1, (head - low + reach) * .42)), colour=lambda c: table[tuple(c)], sway=lambda c: .5 * (c.y - y) / tall)
        rims = {tuple(q) for q in rims}
        p.bm.faces.ensure_lookup_table()
        for face in p.bm.faces[since:]:
            if any(tuple(v.co) in rims for v in face.verts):
                for l in face.loops:
                    l[p.col] = (*rgb(hem), l[p.col][3])
    p.ball(.05 * wide + .07, tuple(pole(tall)), "pile", seg=6, colour=hem)


pines = r.part("pines", lm=.12, **ROUND)
dice = random.Random(31)
WOOLS = (("#1c5a52", "#5da38f", "#c98a4e"), ("#2f6140", "#86b06a", "#d9b45c"), ("#24535f", "#5f9ba6", "#d78fa4"), ("#1f5a50", "#6aa780", "#c9657f"), ("#5a2f5e", "#a5659a", "#e0a35a"))
# In companies, tall ones and short ones, with the far hills to be seen between.
for a0, many in ((-152, 2), (-112, 2), (-68, 2), (-30, 3), (8, 2), (44, 3), (84, 2), (122, 2)):
    for k in range(many):
        a, d = math.radians(a0 + (k - (many - 1) / 2) * 13 + dice.uniform(-3, 3)), 16.0 + (k * 7 + many) % 3 * 1.9 + dice.uniform(-.5, .6)
        x, z = math.sin(a) * d, 10 + math.cos(a) * d
        tall = (10.6, 6.4, 8.4)[(k + many) % 3] * dice.uniform(.86, 1.14) * (.58 if a0 < -100 else 1)     # low, where the sun comes over
        pine(pines, (x, level(x, z), z), tall, tall * dice.uniform(.215, .27), dice, *WOOLS[(k * 3 + many + round(a0 / 40)) % 5 if k else abs(round(a0 / 40)) % 4], tiers=6 if tall < 7.5 else 7)
# Ends that nobody wove in: tufts of cut yarn, green where they come up and a haze where they stop. They grow in drifts.
tufts = r.part("tufts", lm=0, **ROUND)
clear = [(0, 1.6, 2.5), (*TREE, 2.4), (*HARP, 1.7), (*HOUSE, 3.0), (-.4, 4.9, 1.6), (bx, bz, .6)] + [(*round_tree(l[0], 4.6), 2.0) for l in LOOMS] + [(x, z, rad + .45) for x, z, rad in POUFS]


def free(x, z, room=0.0):
    return not (any(math.hypot(x - cx, z - cz) < away + room for cx, cz, away in clear) or (abs(x) < 2.6 and z < .8) or min(math.dist((x, z), q) for q in way) < .5 + room)


made = 0
while made < 105:
    x, z = rng.uniform(-13, 13), rng.uniform(-2.8, 22.5)
    if math.hypot(x, z - 10) > 13.6 or not free(x, z) or flora.bumps(x, z, .42, 14) < rng.uniform(.0, .28):
        continue
    made += 1
    tall = rng.uniform(.24, .46) * (1 + .9 * max(0, flora.bumps(x, z, .42, 14)))
    pink = rng.choice(("#f07fa6", "#f7a3bf", "#e0608f", "#ffb59c", "#f3c1d6", "#c78fd0"))
    for k in range(4):
        a = k * 47 + rng.uniform(-14, 14) + (180 if k % 2 else 0)
        s = tall * rng.uniform(.8, 1.12)
        o = math.radians(a)
        flora.leaf(tufts, (x + math.sin(o) * .02, level(x, z) - .035, z + math.cos(o) * .02), (-rng.uniform(66, 86), a, 0), s, s * rng.uniform(.72, .95), strings, mix("#a7b566", pink, .30), bend=rng.uniform(.06, .22), fold=.10,
                   tip=mix(pink, "#ffffff", .15), sway=.6, nu=1, nv=2, cell=rng.choice((0, 1, 1)))
# And small flowers in companies.
meadow = r.part("meadow", lm=0, **ROUND)
pegs = [tuple((place((cx, 0, cz), (0, ang, 0)) @ Vector((s * (wide / 2 + .17), 0, 0))).xz) for ang, wide, _, _ in LOOMS for cx, cz in (round_tree(ang, 4.6),) for s in (-1, 1)]
for (x0, z0), many, colour, heart in (((-2.7, 2.2), 5, "#fff1dc", GOLD), ((2.9, 1.4), 4, "#8fa7e6", "#fff1dc"), ((-5.6, 5.4), 6, "#ffd0a6", RED), ((4.3, 6.4), 5, "#fff1dc", RED), ((-1.2, 8.1), 4, "#8fa7e6", GOLD), ((-3.6, 12.2), 6, "#f7a3bf", GOLD),
                                      ((4.2, 11.0), 5, "#ffd0a6", RED), ((1.0, 15.2), 5, "#fff1dc", GOLD), ((8.8, 7.6), 5, "#8fa7e6", "#fff1dc"), ((-7.6, 9.6), 5, "#fff1dc", GOLD)):
    done = 0
    for _ in range(60):
        x, z = x0 + rng.gauss(0, .42), z0 + rng.gauss(0, .42)
        if done == many or not free(x, z, -.25):
            continue
        done += 1
        for peg in pegs:
            # Clear of the pegs that hold the beams down.
            near = math.dist((x, z), peg)
            if near < .55:
                x, z = (p_ + (q_ - p_) * .55 / max(near, .01) for p_, q_ in zip(peg, (x, z)))
        bloom(meadow, (x, level(x, z), z), rng.uniform(.14, .30), rng.uniform(.075, .11), mix(colour, "#ffffff", rng.uniform(0, .25)), heart, rng.uniform(.25, .75), 180 + math.degrees(math.atan2(x, z - 2)) + rng.uniform(-70, 70))
# Crocheted flowers, that nod.
for i, (x, z) in enumerate([(-2.9, 3.0), (3.0, 2.3)]):
    fl = r.part("flowers", (x, level(x, z) - .02, z), swing=dict(stands=True, sounds=[f"thread_{i}"], stiffness=120, damping=4, push=80, burst="petals", volume=.35, margin=.05), loose=True, **ROUND)
    for k in range(4):
        a, tall = k * 2.4 + i, .22 + .055 * ((k * 3 + i) % 5)
        ex, ez = math.sin(a) * .13, math.cos(a) * .13
        fl.tube(smooth([(ex * .25, 0, ez * .25), (ex * .5, tall * .6, ez * .5), (ex, tall, ez)], 2), .008, "cord_fine", seg=5, colour=SAGE)
        flower(fl, (ex, tall, ez), .080, (ROSE, BLUSH, "#e9dcc8", RED)[(k + i) % 4], rot=(24 * math.cos(a), 0, -24 * math.sin(a)))
        s = 1 if k % 2 else -1
        fl.ball(.034, (ex * .45 + .012 * s, tall * .42, ez * .45), "yarn", (1, .22, .55), seg=8, rot=(0, k * 60, 30 * s), colour=SAGE)

f.home_mat(r, (0, 0, 2.0), 0, "velvet_red")
r.spawn((0, .05, 2.0), 0)
r.light((-11, 13, 1), "#ffcf96", 12, 48, bulb=1.2, look=105)
# And some sky for the far side of the valley, which the sun is behind.
r.light((6, 19, 20), "#ffd6cf", 11, 42, bulb=2.5, look=105)
r.light((-9, 19, 19), "#cfe3ff", 9, 40, bulb=2.5, look=105)
r.spot("bits", (0, 4, 9), of="petals", size=[18, 8, 18], rate=9)
r.spot("sound", (tx, 5, tz), name="grass", clip="PinkHillZone/loop_grass", volume=.32, reach=34, near=10)
r.spot("probe", (0, 2.4, 9), size=[44, 14, 44], open=True)
for i in range(16):
    a = TAU * (i + .5) / 16
    r.collider((5.8, 12, .4), (math.sin(a) * 14, 4, 10 + math.cos(a) * 14), (0, math.degrees(a), 0))
r.air(ambient="#a08a90", fog=AIR, density=0.020, bounds=((0, 4, 10), (30, 14, 30)))

# ---------------------------------------------------------------- on the landing
# A spindle that somebody stood down here with the wool still on it, and flowers that did not stay on their hill.
p = r.part("porch_spindle", (-1.38, 0, -.50), porch=True, swing=dict(stands=True, stiffness=12, damping=1.1, push=9, limit=9, sounds=["wood_0", "wood_1"], volume=.45, burst="petals", count=6), **ROUND)
p.lathe([(0, 0), (.17, .004), (.20, .030), (.19, .062), (.07, .085), (.040, .12), (0, .125)], (0, 0, 0), "bark_gold", 20)
p.tube([(0, .08, 0), (0, .60, 0), (.012, 1.24, 0)], [.030, .024, .013], "bark_rose", seg=10)
cop = smooth([(.030, .13), (.105, .20), (.158, .34), (.168, .48), (.140, .66), (.085, .86), (.034, 1.03)], 3)
since = len(p.bm.faces)
p.lathe(cop, (0, 0, 0), "yarn", 22, colour="#ffffff")
dye(p, since, lambda c: (ROSE, BLUSH, PLUM, GOLD, "#dd7ba6", WINE)[math.floor(c.y * 11 + math.atan2(c.x, c.z) / TAU) % 6])
p.lathe([(.024, 1.045), (.052, 1.060), (.052, 1.080), (.020, 1.095)], (.009, 0, 0), "bark_gold", 16)
# The end of it goes once more round, through a needle, and the needle through the wool.
stuck, way_ = Vector((0, .50, 0)), Vector((.70, .62, .34)).normalized()
p.tube([tuple(stuck + way_ * k) for k in (-.34, -.24, .20, .26)], [.003, .012, .015, .010], "bone", seg=10, colour="#f3e9d6")
across_ = way_.cross(Vector((0, 1, 0))).normalized()
eye_ = stuck + way_ * .305
hoop(p, [eye_ + way_ * math.cos(a) * .055 + across_ * math.sin(a) * .017 for a in (TAU * k / 16 for k in range(16))], .0075, "bone", way_.cross(across_), seg=6, colour="#f3e9d6")
p.curve([(.020, 1.02, .030), (.11, .90, .06), tuple(eye_ + Vector((.01, .10, .015))), tuple(eye_), tuple(eye_ + Vector((.012, -.16, -.02))), tuple(eye_ + Vector((-.02, -.30, .0)))], .0065, "cord_fine", seg=6, steps=5, colour=RED)
g = r.part("porch_flowers", (1.40, 0, -.50), porch=True, **ROUND)
flora.pot(g, (0, 0, 0), .20, .30, "deco_blue_gloss")
for k in range(8):
    a, tall = k * 2.4, .20 + .035 * ((k * 5) % 7)
    out = .05 + .014 * k
    ex, ez = math.sin(a) * out, math.cos(a) * out
    lean = Vector((ex, 0, ez)) * .9
    g.tube(smooth([(ex, .25, ez), (ex + lean.x * .3, .28 + tall * .5, ez + lean.z * .3), (ex + lean.x, .28 + tall, ez + lean.z)], 2), .008, "cord_fine", seg=5, colour=SAGE)
    flower(g, (ex + lean.x, .28 + tall, ez + lean.z), .070, (ROSE, BLUSH, "#e9dcc8", "#e58fae")[k % 4], rot=(110 * ez, 0, -110 * ex))
    s = 1 if k % 2 else -1
    g.ball(.05, (ex * 1.2 + .02 * s, .33 + tall * .2, ez * 1.2), "yarn", (1, .2, .5), seg=8, rot=(0, k * 70, 28 * s), colour="#7d9468")
r.spot("bunny", (-4.4, level(-4.4, 9.4) + .01, 9.4), (0, 100, 0))
# What nobody sees: roots, pegs and posts where they are well under the hill.
for p in r.parts:
    if p.name.split("_")[0] in ("loom", "weaving", "warp", "harp", "hut", "holdfast", "yarn", "pines", "stitches", "tail") and not p.name.startswith("yarn_ball"):
        to = place(p.at, p.rot)
        deep = lambda c: abs(c.x) < 14 and abs(c.z) < 22 and c.y < level(c.x, c.z) - .05
        bmesh.ops.delete(p.bm, geom=[f_ for f_ in p.bm.faces if all(deep(to @ v.co) for v in f_.verts)], context="FACES")
r.save()
