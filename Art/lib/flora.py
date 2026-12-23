"""Things that grow. Each takes a Part and adds to it."""
import math
import random

import bpy  # makes mathutils importable where bpy is a module
from mathutils import Vector, noise

from kit import mix, place, rgb, through

GREENS = ("#3f7a34", "#6c9c3c", "#2f5f3a")


def foliage(room, name="foliage", sway=0.05, **more):
    """The leaf material: its colour comes from the leaves themselves."""
    return room.mat(name, "#ffffff", tex="leaves_cut", cutout=0.45, gloss=0.22, wrap=0.8, sway=sway, twosided=True, relief=False, **more)


FIR, FERN, BROAD, IVY = range(4)


def solid(cell=BROAD):
    """A spot of the leaf sheet that is all leaf, for shapes that are not leaves."""
    return (0.335, 0.262)


def leaf(p, at, rot, length, width, mat, colour, bend=0.5, fold=0.12, tip=None, sway=1.0, nu=2, nv=4, root=0.0, cell=BROAD, edge=None, shape=None):
    """One leaf, growing along +z from its stalk and bending down by bend (of its length). cell says
    which of the four in the leaf sheet; None is a plain blade, which is also what a material without the sheet gets.
    edge: a colour for its margins, if they are another. shape: how wide a plain blade is, 0 to 1, along its length."""
    tip = tip or colour
    spec = p.room._spec(mat)
    if "cutout" not in spec:
        # The material is a colour already: ours becomes how much of it there is, so that green on green is not black.
        cell, own = None, [max(.004, c) for c in rgb(spec.get("colour", "#ffffff"))]
        full = max(1, *(c / o for c, o in zip(mix(colour, tip, .5), own))) * 1.15
        colour, tip, edge = (tuple(min(1, max(.3, c / o / full + .12)) for c, o in zip(rgb(q), own)) if q else q for q in (colour, tip, edge))
    m = place(at, rot)
    lo, hi = root, 1.0
    if cell is not None:
        shape = lambda v: 1
    shape = shape or (lambda v: max(0, math.sin(math.pi * min(1, v * .94 + .06))) ** .75)

    def point(u, v):
        s = (u - 0.5) * 2
        w = width * .5 * shape(v)
        z = length * v
        y = -bend * length * v * v + abs(s) * fold * width * shape(v)
        return m @ Vector((s * w, y, z))

    inv = m.inverted()

    def tint(co):
        q = inv @ co
        c = mix(colour, tip, max(0, min(1, q.z / length)))
        if edge:
            v = max(0, min(1, q.z / length))
            wide = width * .5 * max(.02, shape(v))
            return edge if abs(q.x) > wide * .8 else c
        return c

    def move(co):
        return (lo + (hi - lo) * max(0, min(1, (inv @ co).z / length))) * sway

    if cell is None and "cutout" in spec:
        p.sheet(point, nu, nv, mat, colour=tint, sway=move, uv_all=solid())
        return
    x, y = ((cell % 2) * 0.5, 0.5 - (cell // 2) * 0.5) if cell is not None else (0, 0)
    k = 0.5 if cell is not None else 1
    p.sheet(point, nu, nv, mat, colour=tint, sway=move, uv_scale=(k, k), uv_at=(x, y))


TWIG = "#5b4633"


def _twig(p, points, r, mat, colour=TWIG, seg=5, sway=0.0):
    """A stalk out of the leaf material itself, so that a crown stays one material: it is coloured, not textured."""
    leafy = "cutout" in p.room._spec(mat)
    p.tube(points, r, mat, seg=seg, caps=False, colour=colour, sway=sway, _smooth=True, **({"uv_all": solid()} if leafy else {}))


def conifer(p, at, height, spread, mat, bark="bark", rng=None, tiers=12, boughs=8, colour="#234a32", tip="#4d7d4a", bare=0.18):
    """A Douglas fir as it stands in the rain: a dark pole, and boughs that have given up holding themselves out."""
    rng = rng or p.room.random
    own = random.Random(hash(rng.getstate()))
    near = tiers > 10  # the ones further off keep to what can be seen of them from here
    x, y, z = at
    lean = (rng.uniform(-0.03, 0.03) * height, rng.uniform(-0.03, 0.03) * height)
    top = height
    thick = height * 0.022 + 0.05

    def pole(h):
        """The middle of the trunk at a height: straight lines between these, as the trunk is made."""
        knots = ((-.3, 0), (0, 0), (.4 * height, .3), (.72 * height, .66), (height, 1))
        for (h0, k0), (h1, k1) in zip(knots, knots[1:]):
            if h <= h1:
                k = k0 + (k1 - k0) * (h - h0) / (h1 - h0)
                break
        return Vector((x + lean[0] * k, y + h, z + lean[1] * k))
    # It spreads where it goes into the ground.
    line = [(-.3, thick * 1.75), (0, thick * 1.5), (height * .018, thick * 1.2), (height * .05, thick * 1.04), (height * .1, thick * .95), (.4 * height, height * 0.013 + 0.02), (.72 * height, height * .006 + .014), (height, .006)]
    line = line if near else [line[i] for i in (0, 2, 5, 7)]
    p.tube([pole(h) for h, _ in line], [w for _, w in line], bark, seg=(12 if height > 2 else 8) if near else 7, caps=False, _smooth=True)
    if near and height > 5:
        for i in range(5):  # roots
            a = own.uniform(0, 6.28) if i == 0 else a + 6.28 / 5 + own.uniform(-.25, .25)
            q = lambda k, up: (x + math.sin(a) * thick * k, y + up, z + math.cos(a) * thick * k)
            p.tube([q(.5, thick * 1.5), q(1.25, thick * .55), q(2.1, thick * .05), q(2.9, -thick * .5)], [thick * .34, thick * .36, thick * .26, thick * .12], bark, seg=7, _smooth=True)
        for i in range(7):  # and the stumps of the boughs it has dropped
            h, a, k = height * bare * own.uniform(.35, 1.0), own.uniform(0, 6.28), own.uniform(.25, .8)
            q = pole(h)
            p.tube([q, q + Vector((math.sin(a) * k, own.uniform(-.12, .1), math.cos(a) * k))], [.035, .012], bark, seg=6)
    for t in range(tiers):
        f = t / (tiers - 1)
        h = height * (bare + (1 - bare) * f ** 0.9) * 0.985
        r = spread * (1 - f) ** 0.8 + 0.12
        n = max(4, round(boughs * (1 - f * 0.45)))
        off = rng.uniform(0, 360)
        for i in range(n):
            a = off + 360 * i / n + rng.uniform(-9, 9)
            c = mix(colour, tip, rng.uniform(0, 0.6))
            k = r * rng.uniform(0.85, 1.2)
            # Not all of one tier grow from one height: a whorl is a loose thing.
            q = pole(max(0, h - own.uniform(-.25, .65) * height * (1 - bare) / tiers * (1 if f < .9 else .3)))
            leaf(p, tuple(q), (rng.uniform(-8, 12) + own.uniform(-7, 7) - 70 * max(0, f - .8), a, rng.uniform(-12, 12)), k, k * 0.92, mat,
                 c, bend=rng.uniform(0.3, 0.5) * (1.15 - .5 * f), fold=-0.2, tip=mix(c, tip, 0.8), sway=0.7, nu=2, nv=3, cell=FIR)
        if near and .55 < f < 1:  # near the top a whorl is short, so it takes more of them to hide the pole
            for i in range(max(3, n // 2)):
                k, c = r * own.uniform(.7, 1.0), mix(colour, tip, own.uniform(0, .6))
                q = pole(h - own.uniform(.4, .8) * height * (1 - bare) / tiers)
                leaf(p, tuple(q), (own.uniform(-20, 4), off + 180 / n + 360 * i / max(3, n // 2) + own.uniform(-15, 15), own.uniform(-12, 12)), k, k * .8, mat, c, bend=.35, fold=-.2, tip=mix(c, tip, .8), sway=.7, nu=2, nv=2, cell=FIR)
    for i in range(2 if near else 0):  # the leader
        leaf(p, tuple(pole(height * .955)), (-88, 90 * i, 0), height * .075, height * .035, mat, mix(colour, tip, .4), bend=0, fold=0, tip=tip, sway=.7, nu=2, nv=2, cell=FIR)
    return p


def fern(p, at, size, mat, rng=None, fronds=8, colour="#35662e", tip="#86ad4a"):
    rng = rng or p.room.random
    off = rng.uniform(0, 360)
    for i in range(fronds):
        a = off + 360 * i / fronds + rng.uniform(-14, 14)
        s = size * rng.uniform(0.75, 1.1)
        leaf(p, at, (-rng.uniform(38, 62), a, 0), s, s * 0.46, mat, colour, bend=rng.uniform(0.55, 0.8), fold=0.16, tip=tip, nu=2, nv=5, cell=FERN)


def tuft(p, at, size, mat, rng=None, blades=7, colour="#466f2c", tip="#a3bd55"):
    rng = rng or p.room.random
    for i in range(blades):
        a = rng.uniform(0, 360)
        s = size * rng.uniform(0.6, 1.1)
        o = (at[0] + rng.uniform(-.3, .3) * size * .4, at[1] - size * .05, at[2] + rng.uniform(-.3, .3) * size * .4)
        leaf(p, o, (-rng.uniform(60, 85), a, 0), s, s * 0.11, mat, colour, bend=rng.uniform(0.2, 0.6), fold=0, tip=tip, nu=1, nv=3)


def puff(p, at, r, mat, rng=None, count=70, colour="#4f8a3a", tip="#93bd55", size=0.3, squash=0.8, sway=0.6, cell=BROAD, heart=0.74, stem=None, twig=TWIG):
    """A crown of leaves: twigs going out from at, leaves on the twigs, and more leaves in the shade between them.
    heart: how far out the shade goes. stem: a place for a stalk to come up from, if nothing of yours reaches at."""
    rng = rng or p.room.random
    own = random.Random(hash(rng.getstate()))
    for hi in (99, 99, 360):  # the dark ball that used to be in here took this much luck
        p.room.random.uniform(0, hi)
    middle = Vector(at)
    flat = Vector((1, squash, 1))

    def way(k, n):
        y = 1 - 2 * (k + 0.5) / n
        q = math.sqrt(max(0, 1 - y * y))
        a = math.radians(k * 137.508)
        return Vector((q * math.sin(a), y, q * math.cos(a)))

    def turn(d):
        return -math.degrees(math.asin(max(-1, min(1, d.y)))), math.degrees(math.atan2(d.x, d.z))
    if stem:
        a = Vector(stem)
        _twig(p, through([a, a.lerp(middle, .55) + Vector((own.uniform(-.06, .06) * r, 0, own.uniform(-.06, .06) * r)), middle], 0, 3)[0], max(.003, r * .035), mat, twig, 6)
    limbs = []
    n = max(7, round(count / 7))
    stalk = 5 if r < .3 else 4 if r < .8 else 3
    for k in range(n):
        d = (way(k, n) + Vector((own.uniform(-.2, .2), own.uniform(-.1, .2), own.uniform(-.2, .2)))).normalized()
        end = middle + d * flat * (r * .8)
        knee = middle + (d * .42 + Vector((0, .07, 0))) * flat * r
        limbs.append((d, knee, end))
        _twig(p, [middle, knee, end], [max(.0022, r * .022), max(.0018, r * .014), max(.0012, r * .005)], mat, twig, stalk, sway=sway * .5)
    for i in range(count):
        y = 1 - 2 * (i + 0.5) / count
        a = i * 137.508 + rng.uniform(-8, 8)
        q = math.sqrt(max(0, 1 - y * y))
        d = Vector((q * math.sin(math.radians(a)), y, q * math.cos(math.radians(a))))
        s = r * size * rng.uniform(0.8, 1.35)
        # It reaches for where it would be on the outside, from the twig that is nearest.
        e, knee, end = max(limbs, key=lambda l: l[0].dot(d))
        f = max(0, min(1, 1 - 1.1 * math.acos(max(-1, min(1, e.dot(d))))))
        root = knee.lerp(end, f)
        out = middle + d * flat * (r * .74) + d * s * 1.35 - root
        long = min(out.length, s * 2.1)
        pitch, yaw = turn(out.normalized())
        leaf(p, tuple(root), (pitch + rng.uniform(-25, 30) * .7, yaw, rng.uniform(-30, 30)), long, max(s, long * .62), mat, mix(colour, tip, rng.random() * 0.6 + 0.2 * (d.y + 1)),
             bend=0.35, fold=0.15, tip=tip, sway=sway, nu=2, nv=2, cell=cell)
    dark = mix(colour, "#16301c", 0.45)
    m = max(8, count // 3)
    for i in range(m):
        d = way(i + .37, m + 1)
        pitch, yaw = turn(d)
        s = r * heart * own.uniform(.85, 1.15)
        leaf(p, tuple(middle + d * flat * r * .06), (pitch + own.uniform(-20, 20), yaw, own.uniform(-40, 40)), s, s * .8, mat, mix(dark, colour, own.random() * .3), bend=.25, fold=.12,
             tip=mix(dark, colour, .55), sway=sway * .5, nu=2 if r < .3 else 1, nv=2, cell=cell)


def vine(p, points, mat, stem="bark", rng=None, spacing=0.12, size=0.09, colour="#3f7a34", tip="#7fae49", r=0.008, sway=0.4):
    """Ivy along a line, leaves on alternate sides."""
    rng = rng or p.room.random
    pts = [Vector(q) for q in points]
    steps = 4
    line, _ = through(points, 0, steps)
    n = len(line) - 1
    p.tube(line, [r * (1 - .6 * i / n) for i in range(n + 1)], stem, seg=6 if r > .012 else 4, _smooth=True)
    k = 0
    for part, (a, b) in enumerate(zip(pts, pts[1:])):
        d = b - a
        n = max(1, int(d.length / spacing))
        for i in range(n):
            f = min(.999, (i + rng.random() * 0.6) / n) * steps
            q = line[part * steps + int(f)].lerp(line[part * steps + int(f) + 1], f % 1)
            k += 1
            yaw = math.degrees(math.atan2(d.x, d.z)) + (90 if k % 2 else -90) + rng.uniform(-50, 50)
            s = size * rng.uniform(0.6, 1.3)
            leaf(p, tuple(q), (rng.uniform(-10, 60), yaw, rng.uniform(-20, 20)), s, s * 0.85, mat, mix(colour, tip, rng.random()), bend=0.3,
                 fold=0.1, tip=tip, sway=sway, nu=2, nv=2, cell=IVY)


def pot(p, at, r, h, mat, soil="soil", foot=0.72, seg=30, saucer=None):
    """Soil lies a little under the rim, at about .86 of h, heaped in the middle. saucer: a material for a dish under it."""
    x, y, z = at
    if saucer:
        p.lathe([(r * foot * 1.1, 0), (r * foot * 1.3, .004), (r * foot * 1.38, h * .06), (r * foot * 1.33, h * .062), (r * foot * 1.24, .010), (0, .009)], at, saucer, seg)
        y, h = y + .009, h - .009
    lip = min(.012, r * .06)
    p.lathe([(r * foot * .8, .004), (r * foot * .84, 0), (r * foot * 0.95, 0), (r * foot, h * .025), (r * 0.955, h * 0.83), (r * 1.04, h * 0.85), (r * 1.045, h * .97),
             (r * 1.03, h), (r * 1.04 - lip * 2, h), (r * 0.925, h * 0.80)], (x, y, z), mat, seg, caps=False)
    p.lathe([(0, .004), (r * foot * .8, .004)][::-1], (x, y, z), mat, seg, caps=False)
    up = min(.03, h * .09)
    p.lathe([(r * .935, h * .855), (r * .8, h * .86 + up * .45), (r * .45, h * .86 + up * .95), (0, h * .86 + up)], (x, y, z), soil, seg, caps=False, wobble=.10)


def rubber_plant(p, at, height, mat, rng=None, colour="#1f4d33", tip="#3f7d4d", leaves=22):
    rng = rng or p.room.random
    x, y, z = at
    for stem in range(3):
        a = rng.uniform(0, 360)
        lx, lz = 0.16 * height * math.sin(a), 0.16 * height * math.cos(a)
        h = height * rng.uniform(0.75, 1.0)
        foot = (x + lx * .12, y, z + lz * .12)
        line, radii = through([(foot[0], y - .03, foot[2]), (x + lx * 0.4, y + h * 0.5, z + lz * 0.4), (x + lx, y + h, z + lz)], [height * .012, height * .009, height * .005], 4)
        p.tube(line, radii, "bark", seg=7, _smooth=True)

        def on(f):
            f = min(.9999, max(0, f)) * (len(line) - 1)
            return line[int(f)].lerp(line[int(f) + 1], f % 1)
        for i in range(leaves // 3):
            f = 0.3 + 0.7 * i / (leaves // 3)
            s = height * 0.24 * rng.uniform(0.8, 1.2)
            leaf(p, tuple(on(f)), (-rng.uniform(5, 50), i * 137.5 + stem * 50, 0), s * 1.12, s * 0.86, mat, colour, bend=0.45, fold=.09, tip=tip, sway=0.5, nu=2, nv=5)
        # The next leaf, still rolled up in its red sheath.
        e = line[-1]
        _twig(p, [e - Vector((0, .01, 0)), e + Vector((lx * .06, height * .035, lz * .06)), e + Vector((lx * .1, height * .085, lz * .1))], [height * .0045, height * .006, height * .001], mat, "#8a3b2c", 6, .5)


def palm(p, at, height, mat, rng=None, fronds=11, colour="#2f6b3c", tip="#7aa84a"):
    rng = rng or p.room.random
    x, y, z = at
    lx = rng.uniform(-.12, .12) * height
    line, _ = through([(x, y - .03, z), (x + lx * 0.4, y + height * 0.3, z), (x + lx, y + height * 0.55, z)], 0, 7)
    k = height / 2
    # Every frond that has gone has left a ring.
    path, radii = [], []
    for i, (a, b) in enumerate(zip(line, line[1:])):
        w = (.055 - .017 * i / (len(line) - 2)) * k
        path += [a, a.lerp(b, .82)]
        radii += [w * 1.1 if i else w * 1.25, w * .93]
    p.tube([*path, line[-1], line[-1] + Vector((0, .05 * k, 0))], [*radii, .043 * k, .012 * k], "bark", seg=10, caps=False)
    head = line[-1]
    for i in range(fronds):
        a = i * 137.5
        s = height * 0.6 * rng.uniform(0.8, 1.15)
        lift, roll = rng.uniform(25, 72), rng.uniform(-8, 8)
        out = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))) * .022 * k
        leaf(p, tuple(head + out * (1 - lift / 90)), (-lift, a, roll), s, s * 0.42, mat, colour, bend=rng.uniform(0.45, 0.8),
             fold=0.45, tip=tip, nu=2, nv=6, cell=FERN)


def _sword(v):
    return (.55 + .45 * min(1, v / .4)) * (1 if v < .66 else max(0, 1 - ((v - .66) / .34) ** 1.7))


def snake_plant(p, at, height, mat, rng=None, blades=10, colour="#2b5a3d", tip="#c9c46a"):
    rng = rng or p.room.random
    for i in range(blades):
        s = height * rng.uniform(0.6, 1.0)
        o = (at[0] + rng.uniform(-.06, .06), at[1] - .02, at[2] + rng.uniform(-.06, .06))
        leaf(p, o, (-rng.uniform(74, 88), i * 137.5, 0), s, s * 0.13, mat, colour, bend=0.02, fold=0.25, tip=mix(colour, tip, .35), sway=0.12, nu=4, nv=7, cell=None, edge=mix(tip, tip, 0), shape=_sword)


def mushroom(p, at, size, cap, stalk, rng=None, glow=None):
    rng = rng or p.room.random
    own = random.Random(hash(rng.getstate()))
    t = (rng.uniform(-10, 10), 0, rng.uniform(-10, 10))
    k = size
    n, wide = (16, 24) if size > .18 else (10, 16)
    p.lathe([(k * .02, -k * .03), (k * 0.14, 0), (k * .155, k * .06), (k * .115, k * .17), (k * 0.09, k * 0.45), (k * 0.1, k * 0.72)], at, stalk, n, t)
    # The skirt it was born in, and gills under the cap.
    p.lathe([(k * .150, k * .425), (k * .158, k * .432), (k * .145, k * .475), (k * .115, k * .52), (k * .09, k * .56)], at, stalk, n, t, caps=False)
    p.lathe([(k * .088, k * .545), (k * .138, k * .472), (k * .150, k * .426)], at, stalk, n, t, caps=False)
    p.lathe([(k * .09, k * .665), (k * .25, k * .60), (k * .425, k * .592)], at, stalk, wide, t, caps=False)
    dome = [(k * .415, k * .597), (k * 0.45, k * 0.585), (k * .468, k * .615), (k * 0.455, k * 0.69), (k * .40, k * .80), (k * 0.31, k * 0.90), (k * .20, k * .97), (k * 0.09, k * 1.01), (0, k * 1.02)]
    p.lathe(dome, at, cap, wide, t, caps=False)
    if size > .06 and cap != stalk:
        m = place(at, t)
        for i in range(9):  # warts
            f = own.uniform(3, 7.4)
            (r0, y0), (r1, y1) = dome[int(f)], dome[int(f) + 1]
            rr, yy, a = r0 + (r1 - r0) * (f % 1), y0 + (y1 - y0) * (f % 1), i * 2.4
            p.ball(k * own.uniform(.022, .042), tuple(m @ Vector((math.sin(a) * rr, yy, math.cos(a) * rr))), stalk, (1, .6, 1), seg=5)


def ground(p, size, mat, height, n=28, at=(0, 0, 0), **kw):
    """Ground over size (x, z), its height from height(x, z)."""
    sx, sz = size
    x0, y0, z0 = at
    return p.sheet(lambda u, v: (x0 + (u - .5) * sx, y0 + height(x0 + (u - .5) * sx, z0 + (v - .5) * sz), z0 + (v - .5) * sz), n, int(n * sz / sx), mat, **kw)


def bumps(x, z, scale=0.3, seed=0):
    return noise.noise(Vector((x * scale + seed, z * scale, seed * 1.7)))
