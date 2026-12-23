"""Things that grow. Each takes a Part and adds to it."""
import math

import bpy  # makes mathutils importable where bpy is a module
from mathutils import Vector, noise

from kit import mix, place

GREENS = ("#3f7a34", "#6c9c3c", "#2f5f3a")


def foliage(room, name="foliage", sway=0.05, **more):
    """The leaf material: its colour comes from the leaves themselves."""
    return room.mat(name, "#ffffff", tex="leaves_cut", cutout=0.45, gloss=0.22, wrap=0.8, sway=sway, twosided=True, relief=False, **more)


FIR, FERN, BROAD, IVY = range(4)


def solid(cell=BROAD):
    """A spot of the leaf sheet that is all leaf, for shapes that are not leaves."""
    return (0.25, 0.25)


def leaf(p, at, rot, length, width, mat, colour, bend=0.5, fold=0.12, tip=None, sway=1.0, nu=2, nv=4, root=0.0, cell=BROAD):
    """One leaf, growing along +z from its stalk and bending down by bend (of its length). cell says
    which of the four in the leaf sheet; None is a plain blade, for a material without the sheet."""
    tip = tip or colour
    m = place(at, rot)
    lo, hi = root, 1.0

    def point(u, v):
        s = (u - 0.5) * 2
        w = width * 0.5 * (1 if cell is not None else math.sin(math.pi * min(1, (v * 0.94 + 0.04)) ** 0.75))
        z = length * v
        y = -bend * length * v * v + abs(s) * fold * width
        return m @ Vector((s * w, y, z))

    inv = m.inverted()

    def tint(co):
        return mix(colour, tip, max(0, min(1, (inv @ co).z / length)))

    def move(co):
        return (lo + (hi - lo) * max(0, min(1, (inv @ co).z / length))) * sway

    x, y = ((cell % 2) * 0.5, 0.5 - (cell // 2) * 0.5) if cell is not None else (0, 0)
    k = 0.5 if cell is not None else 1
    p.sheet(point, nu, nv, mat, colour=tint, sway=move, uv_scale=(k, k), uv_at=(x, y))


def conifer(p, at, height, spread, mat, bark="bark", rng=None, tiers=12, boughs=8, colour="#234a32", tip="#4d7d4a", bare=0.18):
    """A Douglas fir as it stands in the rain: a dark pole, and boughs that have given up holding themselves out."""
    rng = rng or p.room.random
    x, y, z = at
    lean = (rng.uniform(-0.03, 0.03) * height, rng.uniform(-0.03, 0.03) * height)
    top = height
    p.tube([(x, y - 0.3, z), (x + lean[0] * 0.3, y + height * 0.4, z + lean[1] * 0.3), (x + lean[0], y + top, z + lean[1])],
           [height * 0.022 + 0.05, height * 0.013 + 0.02, 0.015], bark, seg=7)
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
            leaf(p, (x + lean[0] * h / top, y + h, z + lean[1] * h / top), (rng.uniform(-8, 12), a, rng.uniform(-12, 12)), k, k * 0.92, mat,
                 c, bend=rng.uniform(0.3, 0.5), fold=-0.2, tip=mix(c, tip, 0.8), sway=0.7, nu=2, nv=3, cell=FIR)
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
        o = (at[0] + rng.uniform(-.3, .3) * size * .4, at[1], at[2] + rng.uniform(-.3, .3) * size * .4)
        leaf(p, o, (-rng.uniform(60, 85), a, 0), s, s * 0.11, mat, colour, bend=rng.uniform(0.2, 0.6), fold=0, tip=tip, nu=1, nv=3)


def puff(p, at, r, mat, rng=None, count=70, colour="#4f8a3a", tip="#93bd55", size=0.3, squash=0.8, sway=0.6, cell=BROAD, heart=0.74):
    """A crown of leaves: a dark heart with leaves turned out from it."""
    rng = rng or p.room.random
    p.rock(r * heart, at, mat, (1, squash, 1), 0.35, 2, colour=mix(colour, "#102010", 0.45), sway=sway * 0.4, uv_all=solid())
    for i in range(count):
        y = 1 - 2 * (i + 0.5) / count
        a = i * 137.508 + rng.uniform(-8, 8)
        q = math.sqrt(max(0, 1 - y * y))
        d = Vector((q * math.sin(math.radians(a)), y, q * math.cos(math.radians(a))))
        at2 = (at[0] + d.x * r * 0.74, at[1] + d.y * r * 0.74 * squash, at[2] + d.z * r * 0.74)
        s = r * size * rng.uniform(0.8, 1.35)
        pitch = -math.degrees(math.asin(max(-1, min(1, d.y)))) + rng.uniform(-25, 30)
        leaf(p, at2, (pitch, a, rng.uniform(-30, 30)), s * 1.35, s, mat, mix(colour, tip, rng.random() * 0.6 + 0.2 * (d.y + 1)),
             bend=0.35, fold=0.15, tip=tip, sway=sway, nu=2, nv=2, cell=cell)


def vine(p, points, mat, stem="bark", rng=None, spacing=0.12, size=0.09, colour="#3f7a34", tip="#7fae49", r=0.008, sway=0.4):
    """Ivy along a line, leaves on alternate sides."""
    rng = rng or p.room.random
    pts = [Vector(q) for q in points]
    p.curve(points, r, stem, seg=4, steps=4, caps=False)
    k = 0
    for a, b in zip(pts, pts[1:]):
        d = b - a
        n = max(1, int(d.length / spacing))
        for i in range(n):
            q = a + d * ((i + rng.random() * 0.6) / n)
            k += 1
            yaw = math.degrees(math.atan2(d.x, d.z)) + (90 if k % 2 else -90) + rng.uniform(-50, 50)
            s = size * rng.uniform(0.6, 1.3)
            leaf(p, tuple(q), (rng.uniform(-10, 60), yaw, rng.uniform(-20, 20)), s, s * 0.85, mat, mix(colour, tip, rng.random()), bend=0.3,
                 fold=0.1, tip=tip, sway=sway, nu=2, nv=2, cell=IVY)


def pot(p, at, r, h, mat, soil="soil", foot=0.72, seg=20):
    p.lathe([(r * foot * 0.9, 0), (r * foot, 0.01), (r * 0.96, h * 0.85), (r * 1.04, h * 0.88), (r * 1.04, h), (r * 0.93, h), (r * 0.9, h * 0.88)],
            at, mat, seg)
    p.cyl(r * 0.92, 0.02, (at[0], at[1] + h * 0.86, at[2]), soil, seg=seg)


def rubber_plant(p, at, height, mat, rng=None, colour="#1f4d33", tip="#3f7d4d", leaves=22):
    rng = rng or p.room.random
    x, y, z = at
    for stem in range(3):
        a = rng.uniform(0, 360)
        lx, lz = 0.16 * height * math.sin(a), 0.16 * height * math.cos(a)
        h = height * rng.uniform(0.75, 1.0)
        p.curve([(x, y, z), (x + lx * 0.4, y + h * 0.5, z + lz * 0.4), (x + lx, y + h, z + lz)], [0.016, 0.012, 0.006], "bark", seg=5)
        for i in range(leaves // 3):
            f = 0.3 + 0.7 * i / (leaves // 3)
            s = height * 0.24 * rng.uniform(0.8, 1.2)
            leaf(p, (x + lx * f, y + h * f, z + lz * f), (-rng.uniform(5, 50), i * 137.5 + stem * 50, 0), s, s * 0.66, mat, colour, bend=0.35, tip=tip, sway=0.5)


def palm(p, at, height, mat, rng=None, fronds=11, colour="#2f6b3c", tip="#7aa84a"):
    rng = rng or p.room.random
    x, y, z = at
    lx = rng.uniform(-.12, .12) * height
    p.curve([(x, y, z), (x + lx * 0.4, y + height * 0.3, z), (x + lx, y + height * 0.55, z)], [0.055, 0.045, 0.04], "bark", seg=7)
    for i in range(fronds):
        a = i * 137.5
        s = height * 0.6 * rng.uniform(0.8, 1.15)
        leaf(p, (x + lx, y + height * 0.55, z), (-rng.uniform(25, 72), a, rng.uniform(-8, 8)), s, s * 0.42, mat, colour, bend=rng.uniform(0.45, 0.8),
             fold=0.45, tip=tip, nu=2, nv=6, cell=FERN)


def snake_plant(p, at, height, mat, rng=None, blades=10, colour="#2b5a3d", tip="#c9c46a"):
    rng = rng or p.room.random
    for i in range(blades):
        s = height * rng.uniform(0.6, 1.0)
        o = (at[0] + rng.uniform(-.06, .06), at[1], at[2] + rng.uniform(-.06, .06))
        leaf(p, o, (-rng.uniform(74, 88), i * 137.5, 0), s, s * 0.13, mat, colour, bend=0.02, fold=0.25, tip=tip, sway=0.12, nu=2, nv=4)


def mushroom(p, at, size, cap, stalk, rng=None, glow=None):
    rng = rng or p.room.random
    t = (rng.uniform(-10, 10), 0, rng.uniform(-10, 10))
    p.lathe([(size * 0.13, 0), (size * 0.09, size * 0.5), (size * 0.11, size * 0.72)], at, stalk, 8, t)
    p.lathe([(size * 0.1, size * 0.62), (size * 0.42, size * 0.58), (size * 0.46, size * 0.66), (size * 0.34, size * 0.88), (size * 0.14, size), (0, size * 1.02)],
            at, cap, 12, t)


def ground(p, size, mat, height, n=28, at=(0, 0, 0), **kw):
    """Ground over size (x, z), its height from height(x, z)."""
    sx, sz = size
    x0, y0, z0 = at
    return p.sheet(lambda u, v: (x0 + (u - .5) * sx, y0 + height(x0 + (u - .5) * sx, z0 + (v - .5) * sz), z0 + (v - .5) * sz), n, int(n * sz / sx), mat, **kw)


def bumps(x, z, scale=0.3, seed=0):
    return noise.noise(Vector((x * scale + seed, z * scale, seed * 1.7)))
