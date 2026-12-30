"""A night berth at The Keelhouse: oxide-red ironwork over black water, awnings, and what lives under the pier.

After Cor's own world, https://github.com/CorVous/the-keelhouse. From there: the colours (oxide, peel, canvas, marine),
the drum lanterns with their red hats, the ring with its four bands, the pearly fluted trees that end in a
lip, and the yard itself, which is the long ribbed shell on the horizon with its eleven pipes."""
import math
import pathlib
import random
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1] / "lib"), str(pathlib.Path(__file__).resolve().parent / "TheKeelhouse")]
import flora
import furniture as f
import horizon
from drowned import drowned
from kit import GRAIN, Room, mix, place, through

import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

GRAIN["silvered"] = "v"
r = Room("TheKeelhouse", seed=88, tidy=True)
rng = r.random
leafy = flora.foliage(r, "seagrass", sway=0.09)
r.mat("sky_night", shader="Sky", props={
    "_Top": "#0d1230*1.0", "_Middle": "#2d2752*1.0", "_Low": "#b0567f*0.85", "_Curve": 1.5, "_BakeBoost": 1.9,
    "_Stars": "#fff2dd*2.2", "_StarSize": 150, "_Clouds": "#c56a98*0.62@0.8", "_CloudScale": 1.3, "_CloudSpeed": 0.01,
    "_Moon": "#ffe9cf*1.6", "_MoonAt": [-0.45, 0.42, 0.8, 0.045]})
# What holds the pier up is bare iron, gone brown. What is looked after is painted, and each colour is one kind of thing: the house
# and the rails are oxide, the lamps and the bell marine, the frames of the awnings canvas.
r.mat("oxide", "#dba590", tex="rust", tile=1.9, gloss=0.40, relief=.9)
r.mat("oxide_paint", "#a63a28", tex="chipped", tile=.6, gloss=0.5, relief=.8)
COURSE = 1.81  # two courses of plate, which is what the picture of it has: make_textures.hull
r.mat("plate", "#a83a29", tex="hull_big", tile=COURSE, gloss=0.46, relief=1.0)
r.mat("roof_iron", "#b98a7c", tex="rust", tile=2.1, gloss=.4, relief=.5, twosided=True)
r.mat("marine", "#2f6675", tex="chipped", tile=.6, gloss=.52, relief=.8)
r.mat("cream_paint", "#ead9b6", tex="chipped", tile=.7, gloss=.48, relief=.8)
r.mat("cast", "#55555c", tex="chipped", tile=.7, gloss=.5, relief=.8)
r.mat("deck", "#d3cec8", tex="silvered", tile=1.25, gloss=0.36, relief=1.3)
r.mat("teak", "#c8935c", tex="silvered", tile=.8, gloss=.52, relief=.8)
r.mat("turned", "#d09a62", tex="silvered", tile=.5, gloss=.62, relief=False)  # off the lathe, and oiled: what hands go round has no cracks in it
r.mat("cream", "#f0e2c6", tex="cloth", tile=.6, gloss=.2, wrap=.9, twosided=True)
r.mat("stripe", "#b0322b", tex="cloth", tile=.6, gloss=.2, wrap=.9, twosided=True)
r.mat("sail", "#ffffff", tex="sail", tile=1.0, gloss=.12, wrap=.9, relief=.9, twosided=True)
r.mat("pitch", "#c9ae90", tex="rust", tile=.35, gloss=.66, relief=1.4)
r.mat("puddle", shader="Water", colour="#4a3f52", alpha=.42, props={"_Deep": "#150d1c@0.80", "_WaveSize": .9, "_WaveHeight": .03, "_WaveSpeed": .2, "_Thin": 1})
r.mat("prism", "#2f7f79", gloss=.92, glow="#48c4b6", power=.16)
r.mat("quilt", "#ffffff", tex="cloth", tile=.5, gloss=.12, wrap=.8)
r.mat("flag", "#ffffff", tex="cloth", tile=.4, gloss=.15, wrap=.9, twosided=True, sway=.05)
r.mat("black_water", shader="Water", colour="#1f5563", alpha=.72, props={"_Deep": "#020a14@0.96", "_WaveSize": 3.1, "_WaveHeight": .2, "_Glow": "#2fd6c9*0.9", "_WaveSpeed": .3})
r.mat("jelly", "#e8dcf4", gloss=.6, wrap=1, twosided=True, glow="#7fc4f4", power=.36)
r.mat("jelly_heart", "#ffd0e4", gloss=.5, wrap=1, twosided=True, glow="#ff9fd0", power=.75)
r.mat("jelly_skin", "#cfeaff", shader="Glass", alpha=.30, gloss=.9, glow="#4fa8e8", power=.30)
r.mat("trunk", "#f4eef2", tex="trunk_big", tile=1.5, gloss=.34, wrap=.3, relief=1.1)
r.mat("beard", "#ffffff", tex="beard_cut", cutout=.45, gloss=.1, wrap=.9, sway=.07, twosided=True, relief=False)
r.mat("gills", "#cfe6e4", gloss=.4, wrap=1, twosided=True, glow="#4fb6c8", power=.22)
r.mat("reef_rock", "#8b8d94", tex="pearl", tile=.7, gloss=.3, relief=1.5)
r.mat("withy", "#b58c5e", tex="silvered", tile=.6, gloss=.25, relief=.6)
r.mat("barnacle", "#ddd6c4", tex="snow", tile=.2, gloss=.15)
# Laid rope: the picture goes once round, so each is for ropes of about one thickness.
r.mat("rope", "#efdcb4", tex="laid", tile=.13, gloss=.12, relief=1.3)
r.mat("line", "#efdcb4", tex="laid", tile=.045, gloss=.12, relief=1.1)
# Nothing lights these two: the evening is in the pictures (make_far.py), which go by its POWER.
r.mat("yard", "#000000", tex="yard_cut", cutout=.45, gloss=0, glow="#ffffff", power=1.0, twosided=True, relief=False)
r.mat("yard_light", "#ffe2b4", glow="#ffb765", power=.9)  # and the glow in a broken porthole
r.mat("far_trees", "#000000", tex="far_trees_cut", cutout=.45, gloss=0, glow="#ffffff", power=.5, twosided=True, relief=False)
r.mat("bell_brass", "#dba552", metal=.85, gloss=.68)
r.mat("hull", "#4d8799", tex="silvered", tile=1.0, gloss=.48, relief=.9)
r.mat("peel", "#d94c1c", tex="chipped", tile=.9, gloss=.55, relief=.7)
r.mat("band", "#cf4619", tex="cloth", tile=.3, gloss=.3)
r.mat("canvas_white", "#fae6bd", tex="cloth", tile=.3, gloss=.3)
r.mat("lantern_glow", "#fff0cf", glow="#ffb35c", power=1.25, gloss=.5)
r.mat("tin", "#e9e2d2", gloss=.75)

UP = Vector((0, 1, 0))
TAU = 2 * math.pi
lerp = lambda a, b, k: a + (b - a) * k
smooth = lambda k: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, k)))
V = lambda *a: Vector(a)


# -- shapes this room needs that the kit has not got ----------------------------------------------------
def solid(p, rings, mat, caps=True, closed=True, **kw):
    """A skin over rings of points, closed at both ends, its faces outward."""
    b = bmesh.new()
    vs = [[b.verts.new(q) for q in ring] for ring in rings]
    n = len(vs[0])
    for lo, hi in zip(vs, vs[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    if caps:
        b.faces.new(vs[0][::-1])
        b.faces.new(vs[-1])
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    return p._take(b, mat, Matrix(), **kw)


def beam(p, points, section, mat, **kw):
    """A bar of any section, (across, up), along points; across is level."""
    pts = [Vector(q) for q in points]
    rings = []
    for i, q in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        x = UP.cross(d)
        x = x.normalized() if x.length > 1e-3 else V(1, 0, 0)
        y = d.cross(x)
        rings.append([q + x * a + y * b for a, b in section])
    return solid(p, rings, mat, **kw)


rect = lambda w, h, up=0, c=.006: [(-w / 2 + c, up), (w / 2 - c, up), (w / 2, up + c), (w / 2, up + h - c), (w / 2 - c, up + h), (-w / 2 + c, up + h), (-w / 2, up + h - c), (-w / 2, up + c)]


def hoop(p, c, rad, thick, mat, x=V(1, 0, 0), y=V(0, 1, 0), n=16, seg=5, a0=0, a1=TAU, **kw):
    """A ring, or a piece of one, in the plane of x and y."""
    c = Vector(c)
    whole = abs(a1 - a0 - TAU) < 1e-6
    out = lambda i: x * math.cos(lerp(a0, a1, i / n)) + y * math.sin(lerp(a0, a1, i / n))
    return p.tube([c + out(i % n if whole else i) * rad for i in range(n + 1)], thick, mat, seg=seg, _smooth=True, **kw)


def bolt(p, at, rad=.011, rot=(0, 0, 0), mat="cast", **kw):
    """The six-sided head of one."""
    p.lathe([(rad, -.001), (rad, rad * .75), (rad * .72, rad * .95), (0, rad * .95)] if rad > .012 else [(rad, -.001), (rad, rad * .8), (0, rad * .95)], at, mat, 6, rot, caps=False, facets=True, **kw)


def sag(a, b, drop, n=10):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - UP * (drop * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]


def aim(d):
    d = d.normalized()
    return math.degrees(math.acos(max(-1, min(1, d.y)))), math.degrees(math.atan2(d.x, d.z)), 0


def pillow(p, m, size, mat, thick=.17, n=10, piping=None, seed=0):
    """A stuffed square on the frame m, its seam round the middle: full nearly to its edges, creased towards its corners, and slumped a
    little on to what it stands on."""
    w, h = size
    even = lambda u: math.sin((u - .5) * math.pi) * .92 + (2 * u - 1) * .08  # the seams want more points than the middle

    def side(k):
        def at(u, v):
            a, b = even(u), even(v)
            fat = max(0, (1 - abs(a) ** 2.6) * (1 - abs(b) ** 2.6)) ** .46
            # Drawn in between the corners, and more so where it is thin.
            pull = 1 - .075 * (a * a * (1 - b * b) + b * b * (1 - a * a)) * (1.25 - .25 * fat)
            corner = abs(a * b)
            crease = .10 * math.sin(math.atan2(abs(b) + .02, abs(a) + .02) * 14 + seed) * smooth((corner - .16) / .30) * (1 - corner) * 2
            dent = 1 - .16 * math.exp(-5 * (a * a * .7 + (b - .62) ** 2)) + .10 * math.exp(-4 * (a * a * .5 + (b + .55) ** 2)) + .05 * noise.noise(Vector((a * 1.7, b * 1.7, seed + k)))
            low = .022 * (1 - b) ** 2 / 4 * (1 - a * a)
            return m @ V(a * w / 2 * pull * (1 + .02 * (1 - b)), b * h / 2 * pull - low, k * thick / 2 * fat * (dent + crease))
        return at
    # sheet faces +y for u along x and v along z; here u is along x and v along y, so the front is -z.
    p.sheet(lambda u, v: side(1)(1 - u, v), n, n, mat)
    p.sheet(lambda u, v: side(-1)(1 - u, v), n, n, mat)
    if piping:
        edge = [(i / n, 0) for i in range(n)] + [(1, i / n) for i in range(n)] + [(1 - i / n, 1) for i in range(n)] + [(0, 1 - i / n) for i in range(n + 1)]
        p.tube([side(1)(u, v) for u, v in edge], .0062, piping, seg=4, caps=False, _smooth=True)


def coil(p, x, z, rad=.28, thick=.022, tail=0, second=True):
    """Rope laid down flat, round and round into the middle, by somebody who knows how. The end has an eye in it."""
    at = lambda a, q, y=0: V(x + math.cos(a) * q, thick + y, z + math.sin(a) * q)
    pts, a, q = [at(tail - 1.15 + .23 * i, rad + thick * 2 + .30 * (1 - i / 5) ** 1.7) for i in range(5)], tail, rad + thick * 2
    while q > thick * 2.2:
        pts.append(at(a, q))
        step = .25 if q > .15 else .42 if q > .08 else .7
        a, q = a + step, q - thick * 2 * step / TAU
    p.tube(pts, thick, "rope", seg=7, _smooth=True)
    d = (pts[0] - pts[1]).normalized()
    hoop(p, pts[0] + d * (.045 + thick * .5), .045, thick * .8, "rope", V(1, 0, 0), V(0, 0, 1), n=14, seg=6)
    p.lathe([(thick * 1.02, -.03), (thick * 1.22, -.026), (thick * 1.22, .026), (thick * 1.02, .03)], pts[0] - d * .02, "oxide_paint", 10, aim(d), caps=False)
    if second:
        # The last fathoms go on top, looser.
        a, q, more = tail + 2, rad * .80, []
        while a < tail + 2 + TAU * 1.4:
            more.append(at(a, q + .012 * math.sin(a * 1.7), thick * 1.85))
            a, q = a + .42, q - thick * 2.1 * .42 / TAU
        end = more[-1] + (more[-1] - more[-2]) * .3
        p.tube(more + [end - UP * thick * .3], thick, "rope", seg=7, _smooth=True)
        d = (end - more[-1]).normalized()
        p.lathe([(thick * 1.01, -.022), (thick * 1.13, -.018), (thick * 1.13, .010), (thick * 1.01, .014)], end - d * .016 - UP * thick * .2, "line", 9, aim(d), caps=False)


# -- sky, sea and the yard ------------------------------------------------------------------------------
r.sky(64, "sky_night", .6, (0, -3, 8), segments=36).rig["lm"] = .02
# Islands with their feet in the mist, and others behind them that are hardly there. On two of them somebody is up.
AIR = horizon.linear("#b0567f", .85)
far = horizon.Far(r, "far_isles", AIR, .95, seed=4)
wander = lambda a, k: math.sin(math.radians(a * 3 + k)) * .5 + math.sin(math.radians(a * 7 + k * 2.3)) * .3 + math.sin(math.radians(a * 17 + k * 5)) * .12 + math.sin(math.radians(a * 41 + k)) * .05 + .10 * noise.noise(Vector((a * .55, k, 0))) + .06 * noise.noise(Vector((a * 1.4, k, 5)))
clear_ = lambda a: smooth((abs((a + 11 + 180) % 360 - 180) - 32) / 14)  # not behind the yard
far.ridge((0, -1.3, 8), 53, lambda a: .3 + 7.5 * smooth(.42 + .8 * wander(a, 200)) * (.35 + .65 * clear_(a)), 0, horizon.blend("#33264c", AIR, .30), n=120, mist=(1, .55, 0))
near_ = lambda a: 5.4 * smooth(.30 + .85 * wander(a, 40)) * (1 + .30 * wander(a, 90)) * clear_(a)
far.ridge((0, -1.3, 8), 40, near_, 0, "#2a2144", n=216, mist=(1, .42, 0), rows=(0, .5, 1))
for a, up in ((78, .42), (-112, .5)):
    a = max((a + k for k in range(-20, 21)), key=lambda q: near_(q - 5) + near_(q) + near_(q + 5))
    s, c, h = math.sin(math.radians(a)), math.cos(math.radians(a)), near_(a) * up - 1.3
    spot_ = lambda u, v: (s * 39.8 + c * u, h + v, 8 + c * 39.8 - s * u)
    far.add([spot_(.34 * math.cos(q), .30 * math.sin(q)) for q in (TAU * i / 10 for i in range(10))] + [spot_(0, 0)], [horizon.blend("#2a2144", AIR, .3)] * 10 + ["#ffdca0"], [(10, i, (i + 1) % 10) for i in range(10)])
far.done()
# The Keelhouse: a double shell a kilometre long, open along the top, with the flood head and its pipes at one end. It is a picture, in
# two halves, and stands a little bent, so that both ends of it look this way.
yard = r.part("yard", lm=0, loose=True)
for k in (0, 1):
    yard.sheet(lambda u, v: (-5.4 + 17 * (u - 1 + k), -1.05 + 12 * (1 - v), 36.2 - 2.2 * (u - 1 + k) ** 2), 2, 1, "yard", uv_scale=(.996, -.496), uv_at=(.002, (1, .5)[k] - .002))
# And between here and there and all round, more of what the sea has drowned.
drowned_far = r.part("far_forest", lm=0, loose=True)
own = random.Random(21)
for i, (a, q) in enumerate(((-168, 23), (-150, 18), (-141, 27), (-128, 21), (-116, 30), (-97, 19), (-88, 26), (-79, 33), (-66, 20), (-57, 28), (-49, 22), (-38, 30), (-29, 23.5), (-17, 26), (4, 24.5), (13, 28), (22, 20), (31, 26), (39, 31),
                            (52, 21), (61, 27), (69, 34), (84, 19), (93, 25), (101, 31), (117, 22), (128, 17.5), (139, 28), (152, 21), (163, 26))):
    a, q, tall = math.radians(a + own.uniform(-2, 2)), q * own.uniform(.95, 1.05), 10 * own.uniform(.70, 1.18)
    c, s = V(math.sin(a) * q, -1.09, 8 + math.cos(a) * q), V(math.cos(a), 0, -math.sin(a)) * (tall * .25 * own.choice((-1, 1)))
    drowned_far.sheet(lambda u, v: c + s * (2 * u - 1) + UP * tall * (1 - v), 1, 1, "far_trees", uv_scale=(.246, -.496), uv_at=(i * 3 % 8 % 4 * .25 + .002, 1 - .5 * (i * 3 % 8 // 4) - .002),
                      colour=(own.uniform(.75, 1),) * 3)
SEA = [0, 8, 14, 21, 29, 39, 50, 62]
r.part("water", (0, -1.05, 8), water=dict(rain=1.5, deep=1.5, volume=.6), loose=True).sheet(lambda u, v: (math.cos(TAU * u) * SEA[round(v * 7)], 0, -math.sin(TAU * u) * SEA[round(v * 7)]), 40, 7, "black_water", uv_scale=(1, 1))

# -- the pier, which narrows and turns a little as it goes out --------------------------------------------
END = 17.55
wide = lambda z: 3.6 - .035 * z + .25 * math.sin(z * .4)
mid = lambda z: .35 * math.sin(z * .22)
side = lambda s, z, inn=0.0: mid(z) + s * (wide(z) - inn)
deck = r.part("deck", solid=True)
# Boards of what lengths there were, butted over the beams, two nails to each beam, with a hollow worn down the middle.
BEAMS = (-.62, -.02, .60)
own = random.Random(12)
JOINTS = ((0,), (2,), (1,), (0, 2), (1,), (2,), (), (0,), (1,), (0, 2))


# Where people walk: from the door to the end, and off to whatever there is. Each is x, z, x, z, how broad, how much of it is worn.
PATHS = ((.1, .4, .35, 6.0, .55, 1), (.35, 6.0, .55, 12.0, .60, 1), (.55, 12.0, 0, 16.8, .55, .8), (.3, 7.0, 3.1, 8.9, .50, .8), (.2, 4.2, -1.0, 5.2, .45, .7), (.5, 11.5, 1.0, 13.4, .45, .7))
PUDDLES = ((1.75, 10.35, .62, .30), (-.95, 12.15, .50, .24), (2.05, 6.55, .44, .20), (-1.55, 7.35, .40, .26), (-.55, 16.45, .58, .22))   # x, z, half as long, half as wide


def worn(q):
    most = 0
    for x0, z0, x1, z1, broad, much in PATHS:
        dx, dz = x1 - x0, z1 - z0
        k = max(0, min(1, ((q.x - x0) * dx + (q.z - z0) * dz) / (dx * dx + dz * dz)))
        most = max(most, much * math.exp(-((math.hypot(q.x - x0 - dx * k, q.z - z0 - dz * k) + .22 * noise.noise(Vector((q.x * 1.1, 4, q.z * 1.1)))) / broad) ** 2))
    return most


ROWS = set()


def board(x0, x1, z, tone, wet):
    """One board, a little hollow on top and never quite as wide at one end as at the other."""
    ROWS.add(round(z, 4))
    n = max(2, round((x1 - x0) / .78))
    o1, o2, turn, wide = own.uniform(0, 5), own.uniform(0, 5), own.choice((-1, 1)), .143
    ends = [own.uniform(-.004, .004) for _ in range(2)]
    rings = []
    for i in range(n + 1):
        x = lerp(x0, x1, i / n)
        w, off = wide - .003 * abs(noise.noise(Vector((x * 1.7, z * 9, 0)))), lerp(*ends, i / n)
        rings.append([V(x, y, z + off + s * k) for s, k, y in ((-1, w, -.052), (-1, w, -.011), (-1, w - .010, -.0012), (-1, w * .4, -.0022), (1, w * .4, -.0022), (1, w - .010, -.0012), (1, w, -.011), (1, w, -.052))])  # and no underside: nobody can get there

    def shade(q):
        c = tone
        # Silver where feet have kept it clean, grey and then green where they have not, and black where it is wet.
        step_ = worn(q)
        c = mix(mix(c, "#8b7f7c", .42 * (1 - step_)), "#fffaf2", .50 * step_)
        near = min(q.x - side(-1, z), side(1, z) - q.x)
        damp = smooth((.75 - near) / .75) * (.55 + .45 * noise.noise(Vector((q.x * .9, 0, q.z * .8)))) + wet * smooth((1.5 - near) / 1.4)
        c = mix(c, "#5d6a5c", max(0, min(.8, damp)))
        for px, pz, a, b in PUDDLES:
            c = mix(c, "#4b4148", .75 * smooth(1.75 - math.hypot((q.x - px) / a, (q.z - pz) / b)))
        if min(q.x - x0, x1 - q.x) < .01:
            c = mix(c, "#6a5a50", .45)
        return mix(c, "#4a3c36", .6 if q.y < -.005 else 0)
    # Over the edge the picture goes on by as much as the wood goes down.
    solid(deck, rings, "deck", closed=False, colour=shade, uv_all=lambda c: ((c.z - math.copysign(c.y, c.z - z)) * turn + o1, c.x * turn + o2), soft_to=30)


# A hatch, flush with the boards, for what the boat brings: four rows wide, with an iron coaming.
HX0, HX1, HZ0, HZ1 = -.34, .98, 8.37, 9.57
seams = r.part("deck_seams", lm=0, loose=True)


def seam(x0, x1, z):
    """Pitch, run in hot over oakum: proud here and shrunk there, and gone in places, and then there is only the oakum."""
    n, k = max(1, round((x1 - x0) / .42)), own.uniform(0, 99)
    low = lambda x: -.0040 - .0045 * abs(noise.noise(Vector((x * 2.3, k, 0)))) - .016 * smooth((noise.noise(Vector((x * .8, k, 7))) - .22) / .12)
    seams.sheet(lambda u, v: (lerp(x0, x1, u), low(lerp(x0, x1, u)), z + (v - .5) * .036), n, 1, "pitch",
                colour=lambda q: mix(mix("#5e5660", "#8a808c", .5 + .5 * noise.noise(Vector((q.x * 5, k, 1)))), "#ffffff", smooth((-.013 - q.y) / .006)))


z, row = -.78, 0
while z < END - .1:
    a, b = side(-1, z) - own.uniform(-.01, .035), side(1, z) + own.uniform(-.01, .035)
    at = [mid(z) + BEAMS[k] * wide(z) for k in JOINTS[(row * 7) % 10]] if z > .1 else []
    hatch = HZ0 < z < HZ1
    if hatch:
        at = sorted([x for x in at if not HX0 - .4 < x < HX1 + .4] + [HX0, HX1])
    cuts = [a, *at, b]
    for x0, x1 in zip(cuts, cuts[1:]):
        tone = mix(("#cbbfb2", "#93857c", "#e6dacb", "#ae9282", "#bdb3b0", "#7f726e")[own.randrange(6)], "#ffffff", own.uniform(0, .32)) if own.random() > .05 or z < 1 else "#f3c78f"
        if hatch and x0 == HX0:
            continue
        board(x0 + (.003 if x0 != a else 0), x1 - (.003 if x1 != b else 0), z, tone, smooth(1 - abs(z - 8.1) / .8) if x1 == b else 0)
    for x in (side(-1, z, .115), *(mid(z) + k * wide(z) for k in BEAMS), side(1, z, .115)):
        if hatch and HX0 - .05 < x < HX1 + .05:
            continue
        for k in (-.080, .080):
            for d in ((-.026, .026) if any(abs(x - q) < .01 for q in at) else (0,)):
                # Bolts, let in, and a plug of other wood over each.
                deck.lathe([(.0125, -.0027), (0, .0002)], (x + d + own.uniform(-.006, .006), 0, z + k + own.uniform(-.008, .008)), "deck", 5, caps=False, colour=("#5a463a", "#e8cfae", "#6d5a4e", "#c9a888", "#3f332e")[own.randrange(5)])
    if z < END - .4:
        for x0, x1 in ((a, HX0 - .02), (HX1 + .02, b)) if HZ0 - .2 < z < HZ1 - .2 and z > HZ0 else ((a, b),):
            seam(x0 + .02, x1 - .02, z + .150)
    z, row = z + .300, row + 1
# Where a knot fell out or a board split, somebody has let in a piece, cut square and set on its corner.
for x, z, s, c in ((-1.2, 3.12, .050, "#e9b989"), (.62, 6.12, .062, "#f1cc9d"), (1.45, 11.52, .048, "#a87a58"), (-.3, 14.82, .058, "#e2b98f"), (-2.0, 9.42, .050, "#c89b74"), (.75, 2.22, .045, "#8d6a52")):
    deck.prism([(-s * 1.9, 0), (0, -s), (s * 1.9, 0), (0, s)], .012, (x, -.0122, z), "deck", colour=c, uv_all=lambda q: (q.z, q.x + q.z * .2))
hatch = r.part("deck_hatch")
HX, HZ, HW_, HD_ = (HX0 + HX1) / 2, (HZ0 + HZ1) / 2, HX1 - HX0, HZ1 - HZ0
for s in (-1, 1):
    hatch.box((HW_ + .012, .040, .050), (HX, -.0165, HZ + s * (HD_ / 2 - .022)), "cast", bevel=.003, colour="#a89c94")
    hatch.box((.050, .040, HD_ - .088), (HX + s * (HW_ / 2 - .022), -.0165, HZ), "cast", bevel=.003, colour="#a89c94")
for i in range(5):
    w = (HW_ - .10) / 5
    hatch.box((w - .007, .040, HD_ - .100), (HX + (i - 2) * w, -.0235 + (.0012 if i % 2 else 0), HZ), "deck", bevel=.003, colour=("#c8a98c", "#a78a76", "#dcc0a2", "#94806f", "#c2a78f")[i], uv_all=lambda q, i=i: (q.x + i * 1.3 - q.y, q.z + i * .7))
hatch.box((HW_ - .08, .012, HD_ - .08), (HX, -.0505, HZ), "pitch", bevel=0)
for s in (-1, 1):
    hatch.box((HW_ - .115, .009, .055), (HX, .0008, HZ + s * .33), "cast", bevel=.002, colour="#b5a89e")
    for i in range(5):
        for k in (-1, 1):
            bolt(hatch, (HX + (i - 2) * (HW_ - .10) / 5 + k * .07, .0050, HZ + s * .33), .010, (0, i * 17 + 31 * k, 0))
    # A ring to lift it by, lying in its cup.
    x, z = HX + s * .41, HZ
    hatch.lathe([(.060, -.004), (.060, .0015), (.052, .0025), (.047, -.0005), (0, -.0010)], (x, 0, z), "bell_brass", 18, caps=False)
    hoop(hatch, (x, .0045, z - .006), .034, .0055, "cast", V(1, 0, 0), V(0, 0, 1), n=16, seg=6)
    hatch.box((.022, .010, .016), (x, .0035, z + .030), "cast", bevel=.002)
for k in (-.13, .13):
    # Prisms, to let the day down into the hold. At night whatever is down there lets a little up.
    hatch.lathe([(.062, -.004), (.062, .0020), (.056, .0040), (.050, .0030), (.049, -.002)], (HX + k, 0, HZ), "bell_brass", 18, caps=False)
    hatch.lathe([(.050, .0008), (.030, .0040), (0, .0046)], (HX + k, 0, HZ), "prism", 6, (0, 15, 0), caps=False, facets=True)
wet_ = r.part("puddles", loose=True)
for i, (x, z, a, b) in enumerate(PUDDLES):
    # Rain, or somebody with a bucket. It lies in the hollows of the boards, so it is longer than it is wide, and has no even edge.
    edge = lambda t: 1 + .34 * noise.noise(Vector((math.cos(t) * 1.6 + i * 9, math.sin(t) * 1.6, 0))) + .12 * noise.noise(Vector((math.cos(t) * 3.4 + i * 9, math.sin(t) * 3.4, 3)))
    # It stops at every seam, as what gets that far runs through, and it is a film at its rim.
    for zb in sorted(ROWS):
        if abs(zb - z) < b * 1.5 + .14:
            def film(q, zb=zb):
                dx, dz = (q.x - x) / a, (q.z - z) / b
                return .02 + .98 * smooth((edge(math.atan2(-dz, dx)) - math.hypot(dx, dz)) / .30) * smooth((.136 - abs(q.z - zb)) / .026)
            wet_.sheet(lambda u, v: (x + (2 * u - 1) * a * 1.5, .0012, zb + (2 * v - 1) * .136), 32, 9, "puddle", uv_scale=(1, 1), sway=film)
# Where there is none of it there is nothing to draw.
bmesh.ops.delete(wet_.bm, geom=[f_ for f_ in wet_.bm.faces if all(l_[wet_.col][3] < .021 for l_ in f_.loops)], context="FACES")
r.collider((7.6, .3, 19.0), (0, -.15, 8.55))
iron = r.part("ironwork", solid=True)
stations = [-3.4 + i * 1.5 for i in range(0, 14, 2)] + [END - .02]
for k in (-.62, -.02, .60):
    beam(iron, [(mid(z) + k * wide(z), -.053, z) for z in stations], rect(.11, .187, -.187), "deck", spin_uv=False, colour="#8f8076")
for s in (-1, 1):
    # The edge beam: a channel, with its web outward.
    q = lambda z: (side(s, z, .035), -.053, z)
    beam(iron, [q(z) for z in stations], [(-.05, -.29), (.05, -.29), (.05, -.265), (.012, -.255), (.012, -.035), (.05, -.025), (.05, 0), (-.05, 0), (-.05, -.025), (-.012, -.035), (-.012, -.255), (-.05, -.265)], "oxide")
    for z in [.4 + 2.4 * i for i in range(7)]:
        iron.box((.085, .22, .016), (side(s, z, .035), -.197, z), "oxide", bevel=0)
        if s < 0 or not 4 < z < 13:
            continue
        # A splice in the web, bolted. The other side of the pier has them too, and nobody will ever know that it has not.
        iron.box((.020, .17, .30), (side(s, z + .6, .035) + s * .014, -.197, z + .6), "oxide", (0, math.degrees(math.atan2(side(s, z + .7, .035) - side(s, z + .5, .035), .2)), 0), bevel=0, colour="#d8c8c0")
        for u in (-.11, -.04, .04, .11):
            for y in (-.25, -.145):
                bolt(iron, (side(s, z + .6 + u, .035) + s * .024, y, z + .6 + u), .012, (0, 0, -90 * s), "oxide")
beam(iron, [(side(-1, END, -.01), -.07, END - .05), (side(1, END, -.01), -.07, END - .05)], rect(.09, .285, -.29), "oxide")


def tide(q):
    """Iron going down into the sea: rust, a pale line of salt, the grey of the barnacles, green weed, and then the dark."""
    y = q.y + .03 * math.sin(q.x * 31 + q.z * 23)
    for hi, lo, a, b in ((-.50, -.60, "#ffffff", "#e9ddcc"), (-.60, -.74, "#e9ddcc", "#b9b3a2"), (-.74, -.90, "#b9b3a2", "#8d9a78"), (-.90, -1.10, "#8d9a78", "#4f6e55"), (-1.10, -2.4, "#4f6e55", "#33484a")):
        if y > lo:
            return mix(a, b, max(0, (hi - y) / (hi - lo)))
    return mix("#33484a", "#33484a", 0)


weed = r.part("seagrass", lm=0)


def crust(c, rad, count, low=-1.08, high=-.58, face=None, seed=0):
    """What grows on a post between the tides: barnacles, thickest low down, and weed hanging where it is wet longest. face: the
    side of it that anybody sees, in degrees from +x to -z."""
    o = random.Random(seed)
    for i in range(count):
        a = math.radians(face + o.uniform(-110, 110)) if face is not None else i * 2.39996
        k = o.random() ** 1.7
        s = o.uniform(.009, .021) * (1 - .35 * k)
        out = V(math.cos(a), 0, -math.sin(a))
        at = V(c[0], lerp(low, high, k), c[1]) + out * rad
        top = at + out * s * .42
        weed.lathe([(s, -.003), (s * .52, s * .78), (0, s * .42)], at, "barnacle", 5, aim(out + V(o.uniform(-.2, .2), o.uniform(-.1, .3), o.uniform(-.2, .2))), caps=False,
                   colour=lambda q, top=top, s=s: "#2a2626" if (q - top).length < s * .2 else mix("#8f8c78", "#ffffff", o.uniform(.2, 1)))
    for i in range(count // 7):
        a = math.radians(face + o.uniform(-100, 100)) if face is not None else i * 2.4
        out, across = V(math.cos(a), 0, -math.sin(a)), V(math.sin(a), 0, math.cos(a))
        at, long, w = V(c[0], o.uniform(-.98, -.84), c[1]) + out * (rad - .004), o.uniform(.16, .34), o.uniform(.010, .020)
        weed.sheet(lambda u, v: at + out * (.05 * math.sin(v * 2.6)) - UP * long * v + across * (w * (2 * u - 1) * (1 - v ** 3) + .02 * math.sin(v * 5 + i)), 1, 4, leafy, uv_all=flora.solid(),
                   colour=lambda q, at=at, long=long: mix("#4f7a4c", "#1f4236", max(0, min(1, (at.y - q.y) / long))), sway=lambda q, at=at: .25 * max(0, at.y - q.y))


for zz in (-2.6, 2.0, 7.0, 12.0, 16.9):
    lo, hi = side(-1, zz, .42), side(1, zz, .42)
    beam(iron, [(side(-1, zz, .06), -.24, zz), (side(1, zz, .06), -.24, zz)], rect(.20, .22, -.22), "oxide")
    for s, x in ((-1, lo), (1, hi)):
        near_by = s == 1 and 5 < zz < 13
        iron.lathe([(.165, -5), (.155, -1.6), (.153, -1.1), *([(.152, -.98), (.151, -.88), (.151, -.76)] if near_by else [(.151, -.84)]), (.150, -.66), (.150, -.52), (.225, -.51), (.225, -.462), (0, -.458)], (x, 0, zz), "oxide", 18 if near_by else 12, caps=False, colour=tide)
        for k in range(8 if s == 1 and 5 < zz < 13 else 0):
            a = TAU * (k + .5) / 8
            bolt(iron, (x + math.cos(a) * .192, -.512, zz + math.sin(a) * .192), .015, (180, 0, 0), "oxide")
        if zz > 0:
            crust((x, zz), .152, 30 if s == 1 and 5 < zz < 13 else 10, face=180 * (s < 0) if zz > 3 else None, seed=int(zz * 10) + s)
    for a, b in ((lo, hi), (hi, lo)):
        o = .07 if a < b else -.07
        iron.tube([(a, -2.4, zz + o), (lerp(a, b, .3), -1.827, zz + o), (lerp(a, b, .6), -1.254, zz + o), (lerp(a, b, .8), -.872, zz + o), (b, -.49, zz + o)], .036, "oxide", seg=6, colour=tide)

# Rails: posts bolted to the edge, a round hand rail of teak, and two pipes under it. Brass sleeves where they meet.
# Open where the boat lies.
GAP = (7.55, 10.55)
def hand(q):
    """Oiled once, and since then weathered to silver, but for the lengths that people lean on."""
    k = noise.noise(Vector((q.x * .55, 7, q.z * .55)))
    c = mix("#ffd9b0", "#b9b0ac", smooth(.55 + 1.5 * k))
    return mix(c, "#6d5a50", max(0, min(.7, .10 + 1.1 * noise.noise(Vector((q.x * 2.7, 3, q.z * 2.7))))))


def run(s, z0, z1):
    n = max(1, round((z1 - z0) / 1.28))
    zs = [lerp(z0, z1, i / n) for i in range(n + 1)]
    fine = [lerp(z0, z1, i / (n * 3)) for i in range(n * 3 + 1)]
    iron.tube([(side(s, z, .10), 1.02, z) for z in fine], .030, "teak", seg=12, _smooth=True, colour=hand)
    for y in (.68, .36):
        iron.tube([(side(s, z, .10), y, z) for z in fine[::3]], .015, "oxide_paint", seg=7)
    for i, z in enumerate(zs):
        e = .05
        post(side(s, z, .10), z, V(side(s, z + e, .10) - side(s, z - e, .10), 0, 2 * e).normalized(), 1 if i == 0 else -1 if i == n else 0)
    # A kerb between the feet of them, on blocks, so that what is dropped does not roll into the sea.
    for a, b in zip(zs, zs[1:]):
        p0, p1 = V(side(s, a, .10), 0, a), V(side(s, b, .10), 0, b)
        d = (p1 - p0).normalized()
        p0, p1 = p0 + d * .11, p1 - d * .11
        yaw = math.degrees(math.atan2(d.x, d.z))
        iron.box((.075, .062, (p1 - p0).length), tuple((p0 + p1) / 2 + UP * .053), "deck", (0, yaw, 0), bevel=.009, colour=("#a89a8c", "#8f857c", "#bcae9e")[int(a * 7) % 3])
        for k in (.14, .86):
            q = p0.lerp(p1, k)
            iron.box((.070, .026, .10), tuple(q + UP * .010), "deck", (0, yaw, 0), bevel=0, colour="#6f655c")
            iron.lathe([(.011, 0), (0, .006)], tuple(q + UP * .0838), "cast", 6, caps=False)


def post(x, z, d, end=0):
    """d: the way the rail goes. end: 1 where it begins and -1 where it stops, and is finished with a knob."""
    foot = V(x, 0, z)
    iron.lathe([(.078, 0), (.078, .011), (.040, .015), (.036, .050), (.0245, .058), (.0235, .955)], (x, 0, z), "oxide_paint", 10, caps=False)
    q, a, b = V(x, 1.02, z), -.055 if end != 1 else .004, .055 if end != -1 else -.004
    iron.tube([q + d * a, q + d * (a + .008), q + d * (b - .008), q + d * b], [.0325, .0395, .0395, .0325], "bell_brass", seg=12)
    iron.lathe([(.026, .930), (.032, .934), (.031, .992)], (x, 0, z), "bell_brass", 12, caps=False)
    if end:
        iron.lathe([(.0395, -.003), (.044, .004), (.044, .012), (.036, .026), (.020, .036), (0, .039)], tuple(q), "bell_brass", 14, aim(d * -end), caps=False)
    for y in (.68, .36):
        iron.lathe([(.0235, -.032), (.031, -.024), (.031, .024), (.0235, .032)], (x, y, z), "oxide_paint", 8, caps=False)
        if not end:
            iron.tube([V(x, y, z) - d * .046, V(x, y, z) + d * .046], .0205, "oxide_paint", seg=6)
    for i in range(4):
        a = i * math.pi / 2 + .785
        iron.lathe([(.010, -.001), (.0092, .0085)], (x + math.sin(a) * .059, .011, z + math.cos(a) * .059), "cast", 6, (0, i * 23, 0), caps=True, facets=True)


def served(s, z, long):
    """Where the rail has split, or where everybody holds it, it is wound with cord, and that is tarred."""
    pts = [V(side(s, q, .10), 1.02, q) for q in (z, z + .012, z + long - .012, z + long)]
    iron.tube(pts, [.0305, .0355, .0355, .0305], "line", seg=14, caps=False, colour=("#a98d6a", "#8b7660")[s > 0])


run(-1, .22, END - .14)
served(-1, 7.78, .30)
served(-1, 14.36, .22)
served(1, 5.06, .26)
served(1, 12.52, .34)
run(1, .22, GAP[0])
run(1, GAP[1], END - .14)
ends = [V(lerp(side(-1, END - .14, .10), side(1, END - .14, .10), i / 9), 0, END - .14) for i in range(10)]
iron.tube([q + UP * 1.02 for q in ends], .030, "teak", seg=12, colour=hand)
for y in (.68, .36):
    iron.tube([ends[0] + UP * y, ends[-1] + UP * y], .015, "oxide_paint", seg=7)
for i in (1.8, 3.6, 5.4, 7.2):
    post(lerp(ends[0].x, ends[-1].x, i / 9), END - .14, V(1, 0, 0))
for s in (-1, 1):
    zs = [.1, 2.6, 5.1, 7.55] if s == 1 else [.1, 2.6, 5.1, 7.55, 10.55]
    zs2 = [10.55, 13, 15.3, END - .1]
    for run_ in ((zs, zs2) if s == 1 else (zs + zs2[1:],)):
        for a, b in zip(run_, run_[1:]):
            xa, xb = side(s, a, .08), side(s, b, .08)
            r.collider((.12, 1.6, math.hypot(xb - xa, b - a)), ((xa + xb) / 2, .8, (a + b) / 2), (0, math.degrees(math.atan2(xb - xa, b - a)), 0))
r.collider((6.4, 1.6, .12), (mid(END), .8, END - .1))

# A ladder down at the gap, and the two posts a boat is tied to.
lz = 7.98
lx = side(1, lz) + .10
polish = lambda q: mix(tide(q), "#ffffff", smooth((q.y + .30) / .3))
for k in (-.19, .19):
    iron.curve([(lx - .30, .012, lz + k), (lx - .10, .05, lz + k), (lx, -.05, lz + k), (lx, -.4, lz + k), (lx, -.9, lz + k), (lx, -2.3, lz + k)], .021, "cream_paint", seg=10, steps=4, colour=polish)
    iron.box((.11, .010, .075), (lx - .30, .005, lz + k), "cream_paint", bevel=.002)
    for u in (-.040, .040):
        bolt(iron, (lx - .30 + u, .0095, lz + k), .010)
    iron.box((.11, .04, .03), (lx - .045, -.22, lz + k), "cream_paint", bevel=.004)
    crust((lx, lz + k), .021, 9, -1.06, -.78, seed=int(k * 100))
for i in range(7):
    # Flat treads, each worn bright in the middle.
    iron.tube([(lx, -.22 - i * .29, lz + q) for q in (-.19, -.07, .07, .19)], .016, "cast", seg=8, colour=lambda q: mix(tide(q), "#ffffff" if abs(q.z - lz) < .1 else "#8a8a8a", .5 if q.y > -.9 else 0))
BOLLARDS = [(side(1, z, .26), z) for z in (8.62, 10.12)]
for x, z in BOLLARDS:
    # The paint has gone where ropes run, and on the crown.
    iron.box((.40, .022, .40), (x, .011, z), "cast", (0, 6, 0), bevel=.004)
    iron.lathe([(.150, .021), (.146, .030), (.112, .044), (.094, .075), (.086, .13), (.085, .19), (.092, .225), (.118, .246), (.136, .262), (.140, .280), (.134, .300), (.112, .318), (.070, .330), (0, .334)], (x, 0, z), "cast", 28, caps=False,
               colour=lambda q: mix("#8d8580", "#ffffff", max(smooth((q.y - .29) / .04), .9 * smooth(1 - abs(q.y - .15) / .09))))
    for i in range(4):
        a = math.radians(45 + 90 * i - 6)
        bolt(iron, (x + math.cos(a) * .228, .021, z + math.sin(a) * .228), .020, (0, 17 * i, 0))

# -- what gives way: glass with a web in it, what the frame keeps of it, and splinters -----------------------------------

r.mat("crack_line", "#5b3b24", gloss=.35, twosided=True)
r.mat("charred", "#ffffff", tex="cobble", tile=.14, gloss=.3, relief=1.1)


def euler(m):
    if abs(m[1][2]) > .99999:
        return -90 * math.copysign(1, m[1][2]), math.degrees(math.atan2(-m[2][0], m[0][0])), 0
    return (math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


def clipped(poly, outline):
    """What of a flat shape lies within an outline that has no dents. Both go anticlockwise."""
    for a, b in zip(outline, outline[1:] + outline[:1]):
        side = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        kept = []
        for q, w_ in zip(poly, poly[1:] + poly[:1]):
            u, v = side(q), side(w_)
            if u >= 0:
                kept.append(q)
            if u * v < 0:
                kept.append((q[0] + (w_[0] - q[0]) * u / (u - v), q[1] + (w_[1] - q[1]) * u / (u - v)))
        poly = kept
    return poly if len(poly) > 2 else []


def flat_shapes(p, shapes, mat, z=0, both=True, **kw):
    """Flat shapes of (x, y), seen from +z, and from behind too unless nobody can get there."""
    points, faces = [], []
    for s in shapes:
        for way in (1, -1) if both else (1,):
            n = len(points)
            points += [(x, y, z - (way < 0) * .0006) for x, y in s]
            faces.append([n + i for i in range(len(s))][::way])
    if faces:
        p.mesh(points, faces, mat, closed=False, **kw)


def streak(a, b, wa, wb):
    d = math.dist(a, b) or 1
    x, y = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    return [(a[0] - x * wa, a[1] - y * wa), (b[0] - x * wb, b[1] - y * wb), (b[0] + x * wb, b[1] + y * wb), (a[0] + x * wa, a[1] + y * wa)]


def edges_(p, lines, lift):
    """Broken edges catch the light: thin and white, a little in front of the glass."""
    flat_shapes(p, [s for s in lines if s], "crack_line", lift, False)


def web(p, outline, mat, hit, own, hole=.03, spokes=8, wide=.0017, lift=.003, both=True, **kw):
    """A pane that has been hit once: a hole, cracks running out from it, and others from each of those to the next."""
    rows = [hole, hole * 2.9, hole * 7, 3 * max(math.dist(hit, q) for q in outline)]
    at = []
    for i in range(spokes):
        a = math.tau * (i + own.uniform(-.32, .32)) / spokes
        at.append([(hit[0] + math.cos(a) * q * k, hit[1] + math.sin(a) * q * k) for q, k in zip(rows, (own.uniform(.7, 1.3), own.uniform(.75, 1.25), own.uniform(.75, 1.25), 1))])
    cells, lines = [], []
    for A, B in zip(at, at[1:] + at[:1]):
        cells += [clipped([A[j], A[j + 1], B[j + 1], B[j]], outline) for j in range(3)]
        lines += [clipped(streak(A[j], A[j + 1], wide * (1, .8, .55)[j], wide * (.8, .55, .3)[j]), outline) for j in range(3)]
        lines += [clipped(streak(A[j], B[j], wide * (1.2, .7, .5)[j], wide * (1.2, .7, .5)[j]), outline) for j in range(2) if own.random() < (1, .8)[j]]
    flat_shapes(p, [c for c in cells if c], mat, 0, both, **kw)
    edges_(p, lines, lift)


def jagged(p, outline, mat, own, hit=None, spokes=8, lift=.003, both=True, **kw):
    """What the putty still has hold of when the rest is on the floor: daggers, all pointing to where it was hit."""
    if hit is None:
        k = own.uniform(.35, .65), own.uniform(.35, .65)
        hit = tuple(min(q[c] for q in outline) + k[c] * (max(q[c] for q in outline) - min(q[c] for q in outline)) for c in (0, 1))
    far = 3 * max(math.dist(hit, q) for q in outline)
    ways = [math.tau * (i + own.uniform(-.34, .34)) / spokes for i in range(spokes)]

    def to_edge(a):
        x, y = hit[0] + math.cos(a) * far, hit[1] + math.sin(a) * far
        return max(math.dist(hit, q) for q in clipped(streak(hit, (x, y), .0005, .0005), outline))
    teeth, lines = [], []
    for i, a in enumerate(ways):
        b = ways[(i + 1) % spokes] + (math.tau if i == spokes - 1 else 0)
        if own.random() < .14:
            continue
        c = a + (b - a) * own.uniform(.25, .75)
        q = [(hit[0] + math.cos(w_) * d, hit[1] + math.sin(w_) * d) for w_, d in (
            (a, to_edge(a) * own.uniform(.66, 1)), (a, far), (b, far), (b, to_edge(b) * own.uniform(.66, 1)), (c, to_edge(c) * own.choice((own.uniform(.28, .5), own.uniform(.5, .8), own.uniform(.7, .95)))))]
        teeth.append(clipped(q, outline))
        lines += [clipped(streak(q[u], q[v], .0014, .0008), outline) for u, v in ((3, 4), (4, 0))]
    flat_shapes(p, [s for s in teeth if s], mat, 0, both, **kw)
    edges_(p, lines, lift)


def slivers(p, at, spread, count, mat, own, size=.05, thick=.004):
    """Bits of it, lying where they fell. spread is how far, x and z."""
    for _ in range(count):
        s, a = size * own.uniform(.45, 1.2), own.uniform(0, 6)
        o = [(math.cos(a + t) * s * own.uniform(.5, 1), math.sin(a + t) * s * own.uniform(.35, .8)) for t in (0, 1.9, 3.9)]
        p.prism(o, thick, (at[0] + own.uniform(-1, 1) * spread[0], at[1] + .0005, at[2] + own.uniform(-1, 1) * spread[1]), mat, (own.uniform(0, 1.5), 0, own.uniform(0, 1.5)))


# Lit from inside: palest in the middle, and going down to amber where the glass is in the shade of its frame.
lit_from_within = lambda q: mix("#ffffff", "#b8652f", smooth(math.hypot(q.x, q.y + .05) / .36) * .9)


def glazing(name, m, lights, mat, hit, seed, both=True, spokes=8, hole=.03, keep=(), wide=.0017, pieces=None, colour=None, **more):
    """A window as it is, as it is once something sharp has been through it, and as it is after that. m is where, +z the way
    it is looked at from; lights are its panes, as outlines; hit is where. It hands back the broken one, for bits on the sill."""
    own, at, rot = random.Random(seed), tuple(m.translation), euler(m)
    whole = r.part(name, at, rot, shatter=dict(of="glass", cracked=name + "_cracked", broken=name + "_broken", **more), turned=True, loose=True)
    cracked, broken = (r.part(name + tail, at, rot, turned=True, loose=True) for tail in ("_cracked", "_broken"))
    flat_shapes(whole, pieces or lights, mat, 0, both, colour=colour)
    for k, light in enumerate(lights):
        here = len(clipped([(hit[0] - .001, hit[1] - .001), (hit[0] + .001, hit[1] - .001), (hit[0], hit[1] + .001)], light)) > 2
        if here:
            web(cracked, light, mat, hit, own, hole, wide=wide, both=both, colour=colour)
        else:
            flat_shapes(cracked, [light], mat, 0, both, colour=colour)
        if k in keep:
            flat_shapes(broken, [light], mat, 0, both, colour=colour)
        else:
            jagged(broken, light, mat, own, hit if here else None, spokes, both=both, colour=colour)
    return whole, broken


r.mat("cabin_inside", "#4a2c1c", glow="#ff9a4a", power=.09)

# -- the pier house: the door is in its end wall ------------------------------------------------------------
house = r.part("pier_house", solid=True)
HW, HH, BACK = 3.62, 3.62, -3.35
arch = lambda x: HH + .28 + 1.18 * math.cos(x / (HW + .42) * math.pi / 2) ** .85 if abs(x) < HW + .42 else HH + .28
house.box((HW * 2 + .1, .24, 2.55), (0, -.13, -2.08), "oxide", bevel=.02)


RIVET = COURSE / 16  # and that is where the picture has them weep


def plating(s, x0, x1, i, lift, tone):
    """One plate of the wall, not quite flat any more, its lower edge over the one below. Paint keeps a record: soot under the
    windows, salt and green at the foot, and the sun has been at the rest."""
    y0, y1 = i * HH / 4 - (.0325 if i else -.004), (i + 1) * HH / 4 + .0025
    nu, nv = max(3, round((x1 - x0) / .27)) + 2, 5
    cx, cy = 2.35, 1.78

    def at(u, v):
        a, b = round(u * nu), round(v * nv)
        x = x0 if a <= 0 else x1 if a >= nu else lerp(x0 + .006, x1 - .006, (a - 1) / (nu - 2))
        y = y1 if b <= 0 else y0 if b >= nv else lerp(y1 - .006, y0 + .006, (b - 1) / (nv - 2))
        rim = a in (0, nu) or b in (0, nv)
        inner = smooth(min(x - x0, x1 - x) / .16) * smooth(min(y - y0, y1 - y) / .16)
        return V(s * x, y, -.060 if rim else -.0375 + lift - .011 * inner * (.45 + .8 * abs(noise.noise(Vector((x * 1.6 + s * 5, y * 1.6, i))))))

    def paint(q):
        n1 = noise.noise(Vector((q.x * 2.1, q.y * 2.1, 3)))
        c = mix(tone, "#ffd9c4", .22 * smooth((q.y - 1.2) / 2.4))
        c = mix(c, "#6b4a44", .55 * math.exp(-((abs(q.x) - cx) / .30) ** 2) * smooth((cy - .35 - q.y) / .2) * smooth((q.y - .5) / .9))
        c = mix(c, "#e9d2c6", .40 * smooth(1 - abs(q.y - .36 - .10 * n1) / .22))
        return mix(c, "#4a4038", .80 * smooth((.20 + .10 * n1 - q.y) / .20))
    house.sheet((lambda u, v: at(u, v)) if s > 0 else (lambda u, v: at(1 - u, v)), nu, nv, "plate", colour=paint, uv_all=lambda q: (q.x, q.y))
    for m in range(math.ceil((x0 + .05) / RIVET - .5), math.floor((x1 - .05) / RIVET - .5) + 1):
        house.lathe([(.0165, 0), (0, .0125)], (s * (m + .5) * RIVET, (i + 1) * HH / 4 - .045, -.0385 + lift), "plate", 6, (90, 0, 0), caps=False, colour="#f2d6cc")
    if x0 > 1:
        for m in range(1, 8):
            house.lathe([(.0165, 0), (0, .0125)], (s * (x0 + .036), y0 + .05 + m * .098, -.0385 + lift), "plate", 6, (90, 0, 0), caps=False, colour="#f2d6cc")


def rivets(x0, y0, x1, y1, z, n):
    for i in range(n):
        k = (i + .5) / n
        house.lathe([(.017, 0), (0, .011)], (lerp(x0, x1, k), lerp(y0, y1, k), z), "oxide_paint", 6, (90, 0, 0), caps=False)


for s in (-1, 1):
    a, b = .90, HW
    # Four courses of plate, each lapped over the one below, and their ends never over each other's.
    house.box((b - a - .02, HH - .01, .05), (s * (a + b) / 2, HH / 2, -.085), "plate", bevel=0)
    for i in range(4):
        cuts = ((a, 2.02, b), (a, 1.60, 2.94, b))[i % 2]
        for k, (x0, x1) in enumerate(zip(cuts, cuts[1:])):
            plating(s, x0, x1, i, (.0015 if (i + k) % 2 else -.0025), ("#e2d2cc", "#ffffff", "#eaddd6", "#f6eeea")[(i * 2 + k + (s > 0)) % 4])
    for x in (1.38, 3.32):
        house.box((.13, HH, .02), (s * x, HH / 2, -.030), "oxide_paint", bevel=.005)
        for k in (-.04, .04):
            rivets(s * x + k, .12, s * x + k, HH - .1, -.020, 13)
    # Corner posts and side and back walls.
    house.box((.24, HH + .10, .26), (s * (HW + .02), HH / 2 + .05, -.10), "oxide", bevel=.025)
    house.box((.32, .10, .34), (s * (HW + .02), .046, -.10), "oxide", bevel=.02)
    house.box((.33, .09, .37), (s * (HW + .02), HH + .02, -.10), "oxide", bevel=.02)
    house.box((.14, HH, 3.2), (s * (HW - .02), HH / 2, -1.75), "plate", bevel=0)
    house.box((.22, HH + .05, .22), (s * HW, HH / 2, BACK), "oxide", bevel=0)
    for y in (HH / 4, HH / 2, HH * .75):
        house.box((.025, .09, 2.98), (s * (HW + .06), y, -1.74), "oxide_paint", bevel=0)
    # A porthole you could put your head through: rim, bolts, glass set back, a bar each way.
    cx, cy = s * 2.35, 1.78
    house.lathe([(.44, 0), (.44, .022), (.425, .034), (.385, .040), (.372, .062), (.350, .066), (.332, .052), (.330, .008)], (cx, cy, -.040), "bell_brass", 32, (90, 0, 0), caps=False)
    house.lathe([(.338, 0), (0, .0001)], (cx, cy, -.0325), "cabin_inside", 20, (90, 0, 0), caps=False)
    ring_of = lambda k: [(math.cos(TAU * i / 20) * k, math.sin(TAU * i / 20) * k) for i in range(20)]
    rows = [ring_of(k) for k in (.331, .22, .11)]
    pieces = [[a[i], a[(i + 1) % 20], b_[(i + 1) % 20], b_[i]] for a, b_ in zip(rows, rows[1:]) for i in range(20)] + [rows[-1]]
    _, gone = glazing("porthole" if s < 0 else "porthole_2", place((cx, cy, -.0275), (0, 0, 0)), [[(math.cos(TAU * i / 20) * .331, math.sin(TAU * i / 20) * .331) for i in range(20)]], "lantern_glow", (.09 * s, .11), 60 + s, both=False, spokes=10, hole=.03, wide=.0032, pieces=pieces, colour=lit_from_within, count=46, open=True)
    gone.lathe([(.05, 0), (0, .0005)], (-.10 * s, -.05, -.0025), "yard_light", 12, (90, 0, 0), caps=False)
    for turn in (0, 90):
        house.box((.66, .022, .018), (cx, cy, -.012 if turn else -.014), "bell_brass", (0, 0, turn + 8 * s), bevel=.005)
    for i in range(10):
        a = TAU * i / 10
        bolt(house, (cx + math.cos(a) * .405, cy + math.sin(a) * .405, -.003), .015, (90, 0, 0), "bell_brass")
    # It opens: a hinge on one side of it, and two dogs with wings on the other.
    house.box((.075, .15, .030), (cx + s * .455, cy, -.022), "bell_brass", bevel=.005)
    house.lathe([(.017, -.085), (.017, .085)], (cx + s * .432, cy, .006), "bell_brass", 10)
    for t in (150, 210):
        a = math.radians(t) if s > 0 else math.radians(180 - t)
        o = V(math.cos(a), math.sin(a), 0)
        q = V(cx, cy, .020)
        house.tube([q + o * .375, q + o * .470], .010, "bell_brass", seg=7)
        house.lathe([(.017, -.010), (.019, 0), (.017, .022), (0, .026)], tuple(q + o * .455), "bell_brass", 9, (90, 0, 0), caps=False)
        for w in (-1, 1):
            house.box((.030, .016, .005), tuple(q + o * .455 + V(-o.y, o.x, 0) * w * .028 + V(0, 0, .014)), "bell_brass", (0, 0, t + 90), bevel=.002)
    # A hood over it, on two brackets.
    house.box((.92, .022, .15), (cx, cy + .515, .010), "marine", (-12, 0, 0), bevel=.005)
    house.box((.92, .045, .014), (cx, cy + .488, .080), "marine", bevel=.004)
    for w in (-.36, .36):
        house.mesh([(cx + w + d, cy + y, z) for d in (-.006, .006) for y, z in ((.50, -.036), (.49, .070), (.37, -.036))], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "marine")
    r.light((cx, cy, .5), "#ffae60", 1.05, 6)
    # Rain off the roof goes down a pipe.
    x = s * (HW - .28)
    house.curve([(s * (HW + .20), HH + .10, .30), (s * (HW + .05), HH - .10, .16), (x, HH - .35, .04), (x, HH - .8, .035), (x, .22, .035), (x, .10, .10)], .034, "marine", seg=12, steps=4)
    for y in (.6, 1.9, 3.0):
        house.lathe([(.034, -.02), (.042, -.018), (.042, .018), (.034, .02)], (x, y, .035), "marine", 12, caps=False)
        house.box((.03, .03, .075), (x, y, -.012), "marine", bevel=0)
house.box((2 * HW, HH, .12), (0, HH / 2, BACK), "plate", bevel=0)
house.box((2 * HW, .06, 3.2), (0, HH - .02, -1.75), "oxide_paint", bevel=0)
house.box((1.84, .33, .13), (0, HH - .155, -.105), "plate", bevel=.006)
# The end of the barrel roof, with a fan of light over the door.
FAN, FY = .92, HH + .12
xs = [HW + .30 - (2 * HW + .60) * i / 28 for i in range(29)]
low = [(-(HW + .30), HH - .01), (HW + .30, HH - .01)]
for face, z in ((1, -.10), (-1, -3.36)):
    house.plate([(x, arch(x) - .03) for x in xs] + low, .10, (0, 0, z), "plate", bevel=0)
house.box((2 * HW + .5, .13, .12), (0, HH + .05, .01), "cream_paint", bevel=.018)
beam(house, [(x, arch(x) - .10, .02) for x in xs[::-1]], [(-.055, -.13), (.055, -.13), (.055, .03), (-.055, .03)], "cream_paint")
# Whoever is up has the lamp low down and in the middle.
house.sheet(lambda u, v: (math.cos(math.pi * u) * FAN * v, FY + math.sin(math.pi * u) * FAN * v, .014), 24, 5, "lantern_glow", colour=lambda q: mix("#ffffff", "#b5602f", smooth(math.hypot(q.x, q.y - FY - .1) / FAN)))
hoop(house, (0, FY, .022), FAN, .034, "bell_brass", n=28, seg=8, a0=0, a1=math.pi)
hoop(house, (0, FY, .018), .34, .018, "bell_brass", n=14, seg=6, a0=0, a1=math.pi)
house.tube([(-FAN - .03, FY, .022), (FAN + .03, FY, .022)], .034, "bell_brass", seg=8)
for i in range(1, 7):
    a = math.pi * i / 7
    house.tube([(math.cos(a) * .34, FY + math.sin(a) * .34, .018), (math.cos(a) * FAN, FY + math.sin(a) * FAN, .018)], .014, "bell_brass", seg=6)
r.light((0, FY + .4, .7), "#ffb56a", .85, 6)
# Curved iron on top, in corrugations, with a rolled edge front and back.
XR = HW + .42
roof = lambda u, v: (lerp(-XR, XR, u), arch(lerp(-XR, XR, u)) + .018 * math.sin(v * 20 * math.pi) + .02, lerp(-3.62, .34, v))
house.sheet(roof, 16, 40, "roof_iron")
for v in (0, 1):
    house.tube([Vector(roof(i / 22, v)) for i in range(23)], .024, "oxide", seg=7)
for s in (-1, 1):
    beam(house, [(s * (XR + .05), HH + .27, -3.66), (s * (XR + .05), HH + .27, .38)], [(-.07, .03), (-.06, -.05), (0, -.08), (.06, -.05), (.07, .03), (.055, .03), (.045, -.04), (0, -.062), (-.045, -.04), (-.055, .03)], "oxide")
mast = (0, arch(0), -1.7)
house.lathe([(.12, -.04), (.12, .05), (.05, .09), (.032, .12), (.020, 2.5), (.036, 2.52), (.036, 2.56), (0, 2.60)], mast, "oxide", 12, caps=False)
flags = r.part("flags", loose=True, lm=0)
pen = V(mast[0], mast[1] + 2.36, mast[2])
# Sewn to a strip of canvas with a cord in it, and frayed where it cracks in the wind.
ends_ = lambda u, v: pen + V(.012 + 1.7 * u - .05 * u ** 6 * abs(math.sin(v * 9)), -.10 * u + (v - .5) * .42 * (1 - .93 * u) + .05 * math.sin(u * 7), .10 * (math.sin(u * 8 + .5) - math.sin(.5)))
flap = lambda q: min(1, (q.x - pen.x) / 1.2) * 1.6
flags.sheet(lambda u, v: ends_(.030 + .970 * u, v), 14, 4, "flag", sway=flap, colour=lambda q: mix("#cf4619", "#7c2411", max(.75 * smooth((.10 - (q.x - pen.x)) / .05), .5 * smooth(((q.x - pen.x) - 1.35) / .3))))
flags.sheet(lambda u, v: ends_(.032 * u, v) + V(0, 0, .004), 1, 2, "flag", colour="#fae6bd", sway=flap)
flags.tube([pen + V(.008, y, 0) for y in (-.235, 0, .235)], .0055, "line", seg=5)
for y in (-.19, .19):
    hoop(flags, pen + V(-.006, y, 0), .024, .0045, "line", V(1, 0, 0), V(0, 0, 1), n=10, seg=4)
r.doorframe("oxide", "bell_brass")


def bunting(a, b, drop, n, size=.25):
    """Signal flags on a line, made fast at both ends."""
    pts = sag(a, b, drop, 16)
    flags.tube(pts, .006, "line", seg=4)
    way = (Vector(b) - Vector(a)).normalized()
    CL = ("#cf4619", "#fae6bd", "#193343", "#edad27", "#106450")
    for i in range(n):
        k = (i + .7) / (n + .4)
        j = min(15, int(k * 16))
        q = pts[j].lerp(pts[j + 1], k * 16 - j)
        d = (pts[j + 1] - pts[j]).normalized()
        c, e = CL[(i * 2) % 5], CL[(i * 2 + 1 + i // 5) % 5]
        out = V(-d.z, 0, d.x).normalized()
        cut = i % 3 == 0

        def at(u, v):
            return q + d * ((u - .5) * size) - UP * (.004 + size * 1.05 * v) + out * (.022 * math.sin(u * 5 + i) * v + .010 * math.sin(v * 5 + i * 2) * v)
        hang = lambda p_, q=q: .1 + .9 * max(0, min(1, (q.y - p_.y) / size))
        fade = 1 - .16 * ((i * 5) % 4) / 3

        def sewn(dye):
            """Turned over and stitched all round, so darker there; and the sun has had some of them longer."""
            def tone(p_):
                k = p_ - q
                u, v = k.dot(d) / size + .5, -(k - d * k.dot(d)).y / size
                hem = max(smooth((.05 - min(u, 1 - u)) / .05), smooth((v - 1.0) / .05) if not cut else 0)
                return tuple(c_ * fade * (1 - .55 * hem) for c_ in mix(dye, dye, 0))
            return tone
        side_, whole_ = (0, .055, .35), (0, .055, .5, .945, 1)
        if cut:
            patches = [(whole_, (0, .34, .70, 1), c)]
        elif i % 3 == 1:
            patches = [(whole_, (0, .25, .5), c), (whole_, (.5, .75, .95, 1), e)]
        else:
            patches = [(side_, (0, .5, .95, 1), c), ((.35, .5, .65), (0, .5, .95, 1), e), ((.65, .945, 1), (0, .5, .95, 1), c)]
        for us, vs, dye in patches:
            flags.sheet(lambda u, v: (lambda a_, b_: at(a_, b_ * (1 - .32 * (1 - abs(2 * a_ - 1)) if cut else 1)))(us[round(u * (len(us) - 1))], vs[round(v * (len(vs) - 1))]), len(us) - 1, len(vs) - 1, "flag", colour=sewn(dye), sway=hang)
        # Its canvas edge goes round the line and is sewn to itself.
        flags.sheet(lambda u, v: q + d * ((u - .5) * size * 1.03) - UP * (.004 + (.020, -.0135, -.0135, .020)[round(v * 3)]) + out * (-.0085, -.0082, .0082, .0085)[round(v * 3)], 2, 3, "flag", colour="#e4cfa6")


# -- lanterns down the pier ----------------------------------------------------------------------------------
LAMPS = [(side(-1, 2.6, .34), 2.6, 2.4), (side(1, 5.75, .34), 5.75, 2.5), (side(-1, 9.4, .34), 9.4, 2.35), (side(1, 11.35, .34), 11.35, 2.4), (side(-1, 15.9, .34), 15.9, 2.5)]


def stander(p, h, foot=.115):
    """An iron post on a bolted foot, in three lengths with a collar where each goes into the next."""
    p.lathe([(foot, 0), (foot, .016), (foot * .66, .022), (.054, .050), (.050, .15), (.044, .17), (.037, h * .60)], (0, 0, 0), "marine", 18, caps=False)
    p.lathe([(.034, h * .60), (.028, h - .03)], (0, 0, 0), "marine", 14, caps=False)
    for y, rad, tall in ((.165, .050, .050), (h * .595, .039, .062), (h - .035, .031, .050)):
        p.lathe([(rad * .94, y), (rad * 1.2, y + .010), (rad * 1.08, y + tall * .5), (rad * 1.2, y + tall - .010), (rad * .90, y + tall)], (0, 0, 0), "bell_brass", 14, caps=False)
    p.lathe([(.031, h + .008), (.018, h + .024), (.032, h + .044), (.033, h + .060), (.020, h + .082), (0, h + .092)], (0, 0, 0), "bell_brass", 14, caps=False)
    for i in range(4):
        a = i * math.pi / 2 + .4
        bolt(p, (math.sin(a) * foot * .84, .015, math.cos(a) * foot * .84), .013, (0, 31 * i, 0))


def elsewhere(p, u, v):
    """Another piece of the same picture, so that two posts have not lost their paint in the same places."""
    for f_ in p.bm.faces:
        for l_ in f_.loops:
            l_[p.uv].uv += Vector((u, v))


for i, (x, z, h) in enumerate(LAMPS):
    p = r.part("lamp_post", (x, 0, z), solid=True, touch=dict(sounds=["metal_0", "metal_2"], volume=.35))
    s = -1 if x > 0 else 1
    stander(p, h)
    elsewhere(p, i * .37, i * .61)
    p.curve([(s * .02, h - .52, 0), (s * .07, h - .24, 0), (s * .20, h - .03, 0), (s * .36, h + .025, 0), (s * .425, h - .015, 0), (s * .42, h - .055, 0)], [.018, .018, .017, .016, .014, .013], "marine", seg=8, steps=4)
    hoop(p, (s * .155, h - .20, 0), .062, .009, "marine", n=16, seg=6)
    p.tube([(s * .03, h - .10, 0), (s * .17, h - .055, 0)], .010, "marine", seg=6)
    hoop(p, (s * .42, h - .078, 0), .022, .006, "bell_brass", n=10, seg=5)
    l = r.part("lantern", (x + s * .42, h - .094, z), swing=dict(sounds=["metal_0", "metal_1"], volume=.4, stiffness=22),
               lamp=dict(bulb="lantern_glow", light=dict(colour="#ffa95c", power=9, reach=7, bulb=.17, at=[0, -.35, 0])))
    hoop(l, (0, -.018, 0), .022, .005, "iron", V(0, 0, 1), UP, n=10, seg=4)
    l.lathe([(0, -.036), (.012, -.042), (.013, -.060), (.029, -.076), (.026, -.098), (.044, -.106), (.128, -.182), (.152, -.192), (.146, -.202), (.060, -.180)][::-1], (0, 0, 0), "peel", 22, caps=False)
    l.lathe([(0, -.418), (.086, -.418), (.094, -.40), (.094, -.36), (.094, -.325), (.094, -.285), (.094, -.25), (.094, -.21), (.080, -.186), (0, -.184)], (0, 0, 0), "lantern_glow", 24, caps=False,
            colour=lambda q: mix("#ffffff", "#a8501f", smooth(abs(q.y + .315) / .125) * .92))
    # A second roof over the vent, so that the heat gets out and the rain does not get in.
    l.lathe([(.0380, -.1010), (.0630, -.1050), (.0630, -.1000), (.0275, -.0795)], (0, 0, 0), "peel", 16, caps=False)
    for k in range(6):
        a = TAU * (k + .5) / 6
        l.lathe([(.0052, 0), (0, .0006)], (math.sin(a) * .0735, -.1302, math.cos(a) * .0735), "iron", 6, aim(V(math.sin(a) * .67, .74, math.cos(a) * .67)), caps=False)
    for y in (-.25, -.36):
        hoop(l, (0, y, 0), .107, .0048, "iron", V(1, 0, 0), V(0, 0, 1), n=20, seg=3)
    for k in range(6):
        a = TAU * k / 6
        # Both ends are inside something, the upper one between the two skins of the cap.
        l.tube([(math.cos(a) * .107, -.177, math.sin(a) * .107), (math.cos(a) * .107, -.425, math.sin(a) * .107)], .0045, "iron", seg=5, caps=False)
    l.lathe([(0, -.522), (.0095, -.517), (.0120, -.510), (.0070, -.500), (.0110, -.482)], (0, 0, 0), "iron", 8, caps=False)
    l.lathe([(0, -.492), (.016, -.482), (.024, -.462), (.112, -.442), (.118, -.430), (.112, -.416), (0, -.414)], (0, 0, 0), "iron", 24, caps=False)
    # The catch of its door, that is a third of the cage.
    a = TAU * .1667
    for y in (-.292, -.318):
        l.lathe([(.0072, -.006), (.0072, .006)], (math.cos(a) * .108, y, math.sin(a) * .108), "bell_brass", 6)
    l.lathe([(.0045, 0), (.0040, .008), (.0085, .013), (.0070, .019), (0, .021)], (math.cos(a) * .110, -.305, math.sin(a) * .110), "bell_brass", 6, aim(V(math.cos(a), 0, math.sin(a))), caps=False)
    # It throws a ring of light on the boards, and not much further.
    r.light((x + s * .42, h - .66, z), "#ff9d48", 2.5, 4.2, bulb=.09)
bunting((XR + .02, HH + .20, .34), (LAMPS[1][0], LAMPS[1][2] + .03, LAMPS[1][1]), .30, 13)


# -- awnings ---------------------------------------------------------------------------------------------------
def awning(name, cx, cz, yaw, w, d, h, n=9):
    a = r.part(name, (cx, 0, cz), (0, yaw, 0), lm=.6)
    low, half = h - .55, w * .49
    top = lambda v: h + .030 - .55 * v - .15 * math.sin(math.pi * v)
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        dye = ("#8e2f29", "#a95a49") if i % 2 else ("#c4b89f", "#d8cfb8")

        def faded(q):
            """The sun has had the top of it, and where it sags and at the hem, where it dries last, there is mildew."""
            k = smooth((q.y - low) / .55)
            c = mix(dye[0], dye[1], smooth(k * 1.2 - .1 + .5 * noise.noise(Vector((q.x * 2, 1, q.z * 2)))))
            return mix(c, "#5e5a4c", .42 * smooth(1 - k * 3.2) * (.6 + .5 * noise.noise(Vector((q.x * 7, q.y * 7, q.z * 7)))))
        # Between the lashings along the back it is drawn into scallops, and creases run down from each of them.
        pull = lambda x, v: .016 * math.cos((x / w / .96 + .5) * 8 * TAU) * (1 - v) ** 3
        roof_ = lambda u, v: (lerp(x0, x1, u), top(v) + pull(lerp(x0, x1, u), v) * smooth(v * 9) - .020 * math.sin(math.pi * u) * math.sin(math.pi * v) + .007 * noise.noise(Vector((lerp(x0, x1, u) * 3, v * 3, 0))) * math.sin(math.pi * v), (v - .5) * d)
        a.sheet(roof_, 3, 10, "sail", uv_all=lambda q, i=i: (q.x + i * .37, q.z * 1.05 + i * .61), colour=faded)
        if i in (3, 6):
            # Mended, from underneath, with cloth that has not seen so much sun.
            us, vs_ = (.80, 2 / 3, 1 / 3, .18), ((.36, .40, .465), (.62, .70, .725))[i == 6]

            def under(u, v):
                """Close against the cloth as it is drawn, whose corners are a third across and a tenth down."""
                j, k = min(2, int(u * 3 + 1e-6)), min(9, int(v * 10 + 1e-6))
                x_, y_ = u * 3 - j, v * 10 - k
                a_, b_, c_, d_ = (V(*roof_((j + m) / 3, (k + n_) / 10)) for m, n_ in ((0, 0), (1, 0), (0, 1), (1, 1)))
                return a_.lerp(b_, x_).lerp(c_.lerp(d_, x_), y_) - UP * .0035
            a.sheet(lambda u, v: under(us[round(u * 3)], vs_[round(v * 2)]), 3, 2, "sail", uv_all=lambda q: (q.z, q.x), colour=("#7a2620", "#a99c82")[i == 6])
        cloth = "sail"
        # The valance: a tongue to each stripe, hemmed, moving a little apart from its neighbours.
        swing = .035 * math.sin(i * 2.1)
        tongue = lambda u, v: (lerp(x0 + .004, x1 - .004, u), top(1) - (.06 + .20 * math.sqrt(max(0, 1 - (2 * u - 1) ** 2)) ** .8) * v, d / 2 + .034 * math.sqrt(min(1, v * 3)) + (.02 + swing) * v * v + .012 * math.sin(u * 6.3) * v)
        a.sheet(tongue, 12, 3, cloth, uv_scale=(.4, .27), uv_at=(i * .37, .4), colour=lambda q: mix(dye[0], "#5e5a4c", .45 * smooth((top(1) - .12 - q.y) / .16) * (.7 + .5 * noise.noise(q * 9))))
        a.tube([Vector(tongue(k / 12, 1)) for k in range(13)], .0055, "sail", seg=3, caps=False, colour=("#8e2f29", "#c4b89f")[i % 2])
        # The back edge is turned over the pipe and laced.
        a.sheet(lambda u, v: (lerp(x0, x1, u), h + .030 - .034 * (1 - math.cos(v * 2.4)), -d / 2 - .034 * math.sin(v * 2.4) - .001), 1, 4, cloth, uv_scale=(.4, .1), colour=dye[1])
    for z, y in ((-d / 2, h), (d / 2, low)):
        a.tube([(-w / 2 - .05, y, z), (w / 2 + .05, y, z)], .028, "cream_paint", seg=10)
        for s in (-1, 1):
            a.ball(.036, (s * (w / 2 + .055), y, z), "bell_brass", seg=8)
    for s in (-1, 1):
        for z, y in ((-d / 2, h), (d / 2, low)):
            a.lathe([(.080, 0), (.080, .014), (.046, .024), (.038, .06), (.030, .075), (.027, y - .03)], (s * half, 0, z), "cream_paint", 12, caps=False)
            # A cast elbow, clamped with two bolts.
            a.lathe([(.030, -.085), (.037, -.080), (.037, -.004), (.030, .006)], (s * half, y, z), "cast", 14, caps=False)
            a.tube([(s * half - .052, y, z), (s * half + .052, y, z)], .0365, "cast", seg=14)
            for k in (-.060, -.030):
                bolt(a, (s * half, y + k, z + math.copysign(.036, z)), .009, (math.copysign(90, z), 0, 0))
            for k in range(4):
                b = k * math.pi / 2 + .785
                a.lathe([(.010, .013), (0, .023)], (s * half + math.sin(b) * .060, 0, z + math.cos(b) * .060), "bell_brass", 6, caps=False)
            a.curve([(s * half, y - .42, z), (s * (half - .10), y - .16, z), (s * (half - .36), y - .015, z)], .013, "cream_paint", seg=6, steps=4)
        a.tube([(s * half, h - .11, -d / 2), (s * half, low - .11, d / 2)], .017, "cream_paint", seg=8)
    for k in range(9):
        x = (k / 8 - .5) * w * .96
        hoop(a, (x, h, -d / 2), .0335, .005, "line", V(0, 1, 0), V(0, 0, 1), n=8, seg=3)


awning("awning", -1.9, 5.2, 88, 3.6, 2.4, 2.95)
awning("awning", 1.62, 13.6, -96, 3.4, 2.4, 2.85)
bunting((-XR - .02, HH + .20, .34), tuple(place((-1.9, 0, 5.2), (0, 88, 0)) @ V(3.6 / 2 + .05, 2.97, -1.2)), .16, 7)

# Under the back of the same awning, where it is dry, a board for a photograph of everybody.
AW = place((-1.9, 0, 5.2), (0, 88, 0))
pb = r.part("photo_board", tuple(AW @ V(0, 1.58, -1.185)), (0, 88, 0), turned=True, lm=.6, touch=dict(sounds=["wood_0", "wood_2"], volume=.3))
for i in range(4):
    pb.box((1.58, .249, .024), (0, (i - 1.5) * .250, 0), "hull", bevel=.005, colour=("#e8eeee", "#c6d2d4", "#ffffff", "#b4c4c8")[i])
for y in (-.25, 0, .25):  # a lath behind each seam: no daylight through it
    pb.box((1.52, .045, .010), (0, y, -.0165), "hull", bevel=0)
# A teak frame, mitred, with brass over the mitres.
FRAME = [(-.79, -.50), (.79, -.50), (.79, .50), (-.79, .50)]
pb.sweep([(.0, -.014), (.045, -.014), (.045, .024), (.036, .032), (.012, .032), (.0, .024)], [(x, y, 0) for x, y in FRAME], "teak", up=(0, 0, 1), closed=True)
for x, y in FRAME:
    sx, sy = math.copysign(1, x), math.copysign(1, y)
    pb.plate([(x + sx * u, y + sy * v) for u, v in ((.037, .037), (-.075, .037), (-.075, .011), (.011, .011), (.011, -.075), (.037, -.075))], .003, (0, 0, .0325), "bell_brass", smooth=False)
    for u, v in ((-.058, .024), (.024, -.058), (.024, .024)):
        pb.lathe([(.006, 0), (0, .002)], (x + sx * u, y + sy * v, .0355), "cast", 6, (90, 0, 0), caps=False)
for x in (-.66, .66):
    pb.box((.06, .97, .020), (x, 0, -.0215), "hull", bevel=.004)
    # Two turns over the pipe, and down through the top board; and a lashing to the rail, so that it does not flap.
    hoop(pb, (x, 2.95 - 1.58, -.015), .034, .006, "line", V(0, 0, 1), UP, n=12, seg=4)
    hoop(pb, (x + .013, 2.95 - 1.58, -.015), .034, .006, "line", V(0, 0, 1), UP, n=12, seg=4)
    pb.tube([(x, 2.915 - 1.58, -.015), (x, .615, .004), (x, .588, .008)], .006, "line", seg=5)
    hoop(pb, (x, .565, .008), .018, .0045, "bell_brass", V(1, 0, 0), UP, n=14, seg=6)
    pb.box((.055, .006, .030), (x, .5475, .008), "bell_brass", bevel=.002)
    hoop(pb, (x, .590, .0075), .009, .006, "line", V(1, 0, 0), V(0, 0, 1), n=8, seg=5)
    for k in (-.375, -.125, .125, .375):
        pb.lathe([(.008, 0), (0, .003)], (x, k, .0122), "bell_brass", 6, (90, 0, 0), caps=False)
    q = AW.inverted() @ V(side(-1, (AW @ V(x, 0, 0)).z, .10), 1.02, (AW @ V(x, 0, 0)).z)
    pb.tube([(x, -.44, -.030), (q.x, q.y - 1.58 + .030, q.z + 1.185 + .02)], .006, "line", seg=5)
# And a light over it, on an arm from the same pipe.
pl = r.part("photo_lamp", tuple(AW @ V(0, 1.58, -1.185)), (0, 88, 0), turned=True, touch=dict(sounds=["metal_0", "metal_2"], volume=.35))
# A swan's neck: two halves of a clamp round the pipe, a stem, a knuckle to turn it by, and a shade that is white inside.
PY = 2.95 - 1.58
for x in (-.013, .013):
    hoop(pl, (x, PY, -.015), .0355, .0052, "bell_brass", V(0, 0, 1), UP, n=14, seg=4)
pl.box((.034, .030, .022), (0, PY - .046, -.015), "bell_brass", bevel=.004)
pl.lathe([(.0045, 0), (.0045, .012), (.0085, .014), (.0085, .020), (0, .022)], (0, PY - .046, -.004), "bell_brass", 8, (90, 0, 0), caps=False)
for s in (-1, 1):  # its wings
    pl.box((.014, .009, .003), (s * .012, PY - .046, .0125), "bell_brass", (0, 0, s * 22), bevel=.001)
neck, _ = through([V(0, PY - .055, -.012), V(0, 1.14, -.004), V(0, .98, .030), V(0, .865, .100), V(0, .800, .190), V(0, .748, .243), V(0, .712, .262)], 0, 3)
pl.tube(neck, [.0088 - .0024 * i / (len(neck) - 1) for i in range(len(neck))], "bell_brass", seg=8, _smooth=True)
for at_, rad in ((1, .0135), (len(neck) - 3, .0105)):
    pl.lathe([(rad * .72, -.010), (rad, -.007), (rad, .007), (rad * .72, .010)], neck[at_], "bell_brass", 12, aim(neck[at_ + 1] - neck[at_ - 1]), caps=False)
# The flex comes down with it, tied on here and there.
flex = [q + V(.0125 * math.cos(i * .55), 0, .0125 * math.sin(i * .55)) for i, q in enumerate(neck[:-1])] + [V(.004, .697, .262)]
pl.tube(flex, .0025, "cast", seg=4, _smooth=True)
pl.lathe([(.0125, -.0135), (.0145, -.0115), (.0145, .0115), (.0125, .0135)], (0, .706, .262), "bell_brass", 12, (0, 0, 90), caps=True)
pl.lathe([(.0080, 0), (.0110, .003), (.0065, .008), (0, .009)], (-.0135, .706, .262), "bell_brass", 8, (0, 0, 90), caps=False)
shade = place((0, .660, .245), (24, 0, 0))
for prof, mat_, n_, dye in (([(.0655, -.0560), (.0682, -.0545), (.0672, -.0520), (.0635, -.0485), (.0560, -.0290), (.0420, -.0100), (.0265, .0000), (.0225, .0060), (.0232, .0230), (.0200, .0285), (.0120, .0305), (.0105, .0440), (0, .0450)], "bell_brass", 20, None),
                            ([(0, .0010), (.0240, -.0020), (.0395, -.0120), (.0535, -.0305), (.0610, -.0495), (.0655, -.0560)], "tin", 20, "#fff2dc"),
                            ([(0, -.0530), (.0100, -.0508), (.0172, -.0440), (.0190, -.0355), (.0160, -.0250), (.0100, -.0150), (.0095, -.0040)], "lantern_glow", 12, None),
                            ([(.0125, -.0150), (.0135, -.0140), (.0135, .0000)], "bell_brass", 12, None)):
    pl.lathe(prof, tuple(shade.translation), mat_, n_, (24, 0, 0), caps=False, **(dict(colour=dye) if dye else {}))
for k in range(6):  # holes in the crown, for the heat
    a = TAU * k / 6
    q = shade @ V(math.sin(a) * .0230, .0145, math.cos(a) * .0230)
    pl.lathe([(.0036, 0), (0, .0004)], q, "cast", 6, aim(shade.to_3x3() @ V(math.sin(a), .03, math.cos(a))), caps=False)
r.light(tuple(AW @ V(0, 2.16, -.86)), "#ffd9ae", 2.0, 3.4, bulb=.06)
r.spot("pictures", tuple(AW @ V(0, 1.58, -1.185 + .0125)), (0, 88, 0), name="photo", size=[1.28, .72])

# -- under the first, a table for the crew --------------------------------------------------------------------
TABLE = place((-1.95, 0, 5.2), (0, 6, 0))
t = r.part("crew_table", (-1.95, 0, 5.2), (0, 6, 0), solid=True, touch=dict(sounds=["wood_0", "wood_2"], volume=.35))
# Seven boards cut to a round, held by a brass band, on an iron foot.
RT = .60
for i in range(7):
    x0, x1 = -RT + RT * 2 * i / 7 + .0015, -RT + RT * 2 * (i + 1) / 7 - .0015
    n = 4
    xs = [lerp(x0, x1, k / n) for k in range(n + 1)]
    reach = lambda x: math.sqrt(max(1e-4, (RT - .002) ** 2 - x * x))
    t.prism([(x, reach(x)) for x in xs] + [(x, -reach(x)) for x in xs[::-1]], .036, (0, .705, 0), "teak", bevel=.0025, colour=("#ffffff", "#dcc6b4", "#f4e2d0", "#cdb39e")[i * 3 % 4], uv_all=lambda c: (c.x + i * .37, c.z + i * .7))
t.lathe([(RT - .004, .700), (RT + .009, .702), (RT + .011, .722), (RT + .009, .740), (RT - .004, .742)], (0, 0, 0), "bell_brass", 56, caps=False)
for i in range(16):
    a = TAU * i / 16 + .1
    t.lathe([(.007, 0), (0, .003)], (math.sin(a) * (RT + .0105), .722, math.cos(a) * (RT + .0105)), "cast", 6, aim(V(math.sin(a), 0, math.cos(a))), caps=False)
t.box((1.0, .032, .09), (0, .690, .28), "teak", bevel=.006)
t.box((1.0, .032, .09), (0, .690, -.28), "teak", bevel=.006)
t.lathe([(.10, .06), (.10, .09), (.060, .12), (.044, .20), (.040, .40), (.052, .41), (.052, .44), (.040, .45), (.044, .60), (.090, .655), (.24, .667), (.24, .678), (0, .679)], (0, 0, 0), "cast", 24, caps=False)
t.box((.10, .008, .62), (0, .673, 0), "cast", bevel=.002)
for i in range(4):
    a = math.radians(45 + 90 * i)
    q = lambda k, y: (math.sin(a) * k, y, math.cos(a) * k)
    t.curve([q(.03, .115), q(.16, .125), q(.30, .060), q(.40, .030)], [.030, .028, .022, .024], "cast", seg=10, steps=4)
    t.lathe([(.040, 0), (.044, .008), (.036, .030), (.018, .044), (0, .046)], q(.40, 0), "cast", 14, caps=False)
STOOLS = [(20, 0), (115, 1), (200, 2), (300, 3)]
for a, i in STOOLS:
    x, z = math.sin(math.radians(a)) * 1.0, math.cos(math.radians(a)) * 1.0
    cloth = ("velvet_blue", "stripe")[i % 2]
    t.lathe([(0, .400), (.170, .399), (.1825, .4055), (.1840, .4250), (.1800, .4320), (.168, .4325)], (x, 0, z), "turned", 36, caps=False, soft_to=50)
    t.lathe([(.150, .4000), (.150, .3905), (.108, .3905)], (x, 0, z), "cast", 20, caps=False)  # what the legs are screwed up into

    def cushion(u, v, x=x, z=z, i=i):
        """Stuffed tight, and drawn down to a button in the middle by twelve pleats."""
        b, k = -TAU * u, 1 - v
        pleat = .5 - .5 * math.cos(b * 12)
        up = .4345 + .062 * (1 - k ** 5) ** .5 - .026 * math.exp(-(k / .16) ** 2) - .009 * (1 - pleat) ** 2 * smooth(k * 5) * smooth((.93 - k) / .3)
        q = .1815 * k + (.007 * math.sin(math.pi * min(1, (1 - k) * 6)) if k > .83 else 0)
        return x + math.cos(b) * q, up, z - math.sin(b) * q
    t.sheet(lambda u, v: cushion(u, (0, .20, .48, .78, .92, 1)[round(v * 5)]), 48, 5, cloth, soft_to=50)
    # The welt that it is sewn to its underside with.
    t.tube([(x + math.cos(TAU * (k % 32) / 32) * .1790, .4358, z + math.sin(TAU * (k % 32) / 32) * .1790) for k in range(33)], .0050, cloth, seg=4, _smooth=True, colour="#b9b0b4")
    t.lathe([(.0150, -.003), (.0136, .0022), (.0070, .0054), (0, .0060)], (x, .4765, z), "bell_brass", 12, caps=False)
    for k in range(14):
        b = TAU * k / 14
        t.lathe([(.0062, -.0006), (.0046, .0032), (0, .0045)], (x + math.cos(b) * .1838, .4168, z + math.sin(b) * .1838), "bell_brass", 6, aim(V(math.cos(b), 0, math.sin(b))), caps=False)
    legs = [math.radians(a + 45 + 90 * k) for k in range(4)]
    at = lambda b, y: V(x + math.sin(b) * lerp(.205, .120, y / .41), y, z + math.cos(b) * lerp(.205, .120, y / .41))
    for b in legs:
        t.tube([at(b, y) for y in (0, .012, .034, .146, .157, .173, .184, .378, .394)], [.0165, .0182, .0115, .0125, .0185, .0185, .0125, .0130, .0190], "cast", seg=7, _smooth=True)
    hoop(t, (x, .165, z), lerp(.205, .120, .165 / .41), .0085, "bell_brass", V(1, 0, 0), V(0, 0, 1), n=28, seg=6)
    q = TABLE @ V(x, .505, z)
    r.spot("seat", tuple(q), (0, a + 186, 0), name="stool")


RED, BLUE = "#cf4a24", "#3f7886"
MUG = {k: v for k, v in enumerate(((0, .0016), (.0345, .0016), (.0368, 0), (.0398, .0018), (.0410, .0065), (.0413, .0290), (.0414, .0325), (.0416, .0555), (.0417, .0590), (.0420, .0860), (.0425, .0915), (.0441, .0925), (.0447, .0948), (.0434, .0967), (.0410, .0962), (.0402, .0925), (.0396, .0720), (.0393, .0120), (.0355, .0046), (0, .0040)))}


def tankard(p, yaw, drink=None, seed=0):
    """Of a set with the jug: a sheet of iron, raised, rolled over at the lip and dipped. Where it has been knocked the iron shows, and
    with nothing in it there is the mark of what was."""
    own = random.Random(seed * 13 + 4)

    def dipped(dye, inside=False):
        def tone(q):
            c = dye
            if inside and not drink:
                c = mix(mix(c, "#8a5a34", .7 * math.exp(-((q.y - .072) / .006) ** 2)), "#6b3a1e", .85 * smooth((.011 - q.y) / .008))
            return mix(c, "#b9a68c", .5 * smooth((.010 - q.y) / .008) * (not inside))
        return tone
    for rows, dye, inside in (((0, 1, 2, 3, 4, 5), "#f4ecdc", 0), ((5, 6), BLUE, 0), ((6, 7), RED, 0), ((7, 8), BLUE, 0), ((8, 9, 10), "#f4ecdc", 0), ((10, 11, 12, 13, 14, 15), BLUE, 0), ((15, 16, 17, 18, 19), "#e2d8c6", 1)):
        p.sheet(lambda u, v: (lambda q: V(math.cos(TAU * u) * q[0], q[1], math.sin(TAU * u) * q[0]))(MUG[rows[round(v * (len(rows) - 1))]]), 28, len(rows) - 1, "tin", colour=dipped(dye, inside), soft_to=62)
    m = place((0, 0, 0), (0, yaw, 0))
    line, _ = through([V(0, .0800, .0416), V(0, .0835, .0505), V(0, .0800, .0640), V(0, .0660, .0715), V(0, .0480, .0690), V(0, .0330, .0560), V(0, .0265, .0412)], 0, 2)
    rings, last = [], len(line) - 1
    for i, q in enumerate(line):  # a strap with its edges turned in, wider where it is welded on
        d = (line[min(i + 1, last)] - line[max(i - 1, 0)]).normalized()
        o, w = d.cross(V(1, 0, 0)), .0062 + .0028 * abs(2 * i / last - 1) ** 4
        rings.append([m @ (q + V(a * w, 0, 0) + o * b) for a, b in ((1, -.0016), (.62, .0013), (-.62, .0013), (-1, -.0016), (-.5, -.0006), (.5, -.0006))])
    solid(p, rings, "tin", soft_to=62, colour=dipped("#f4ecdc"))
    # Two knocks, one at the lip and one at the foot, with the iron bare in them.
    for low_, high_, w in ((.0926, .0962, .0052), (.0016, .0060, .0040)):
        a0, edge = own.uniform(0, TAU), []
        for k in range(9):
            b, far_ = TAU * k / 9, own.uniform(.62, 1.1)
            y = (low_ + high_) / 2 + math.sin(b) * (high_ - low_) / 2 * min(1, far_)
            i = next(i for i in range(2, 13) if MUG[i + 1][1] >= y)
            f_ = (y - MUG[i][1]) / (MUG[i + 1][1] - MUG[i][1])
            edge.append((a0 + math.cos(b) * w / .044 * far_, lerp(MUG[i][0], MUG[i + 1][0], f_) + .0003, y))
        mid_ = (a0, max(q for _, q, _ in edge) + .0001, (low_ + high_) / 2)
        solid(p, [[V(math.cos(a) * q, y, math.sin(a) * q) for a, q, y in ring] for ring in (edge, [mid_] * 9)], "cast", caps=False, colour="#6a5148", soft_to=62)
    if drink:
        p.lathe([(.0399, .0784), (.0385, .0774), (0, .0774)], (0, 0, 0), drink, 28, caps=False)
        # Lime, against the scurvy: a wheel of it, its flesh in eight pieces with the white between them.
        a = yaw * .7 + 1
        m = place((math.cos(a) * .016, .0780, math.sin(a) * .016), (2, a * 40, 2))
        p.lathe([(.0150, -.0016), (.0164, -.0006), (.0164, .0010), (.0156, .0018), (.0148, .0019), (0, .0019)], tuple(m.translation), "tin", 24, euler(m), caps=False,
                colour=lambda q: mix("#f4f3d2", "#3f7a24", smooth(((q - m.translation).length - .0150) / .0008)))
        for k in range(8):
            b0 = TAU * k / 8
            wedge = [(b0 + .20, .0030), (b0 + .09, .0118), (b0 + .16, .0137), (b0 + TAU / 16, .0143), (b0 + TAU / 8 - .16, .0137), (b0 + TAU / 8 - .09, .0118), (b0 + TAU / 8 - .20, .0030)]
            ring = [m @ V(math.cos(b) * q, .0022, math.sin(b) * q) for b, q in wedge]
            solid(p, [ring, [sum(ring, V(0, 0, 0)) / 7 + UP * .0005] * 7], "tin", caps=False, soft_to=62, colour="#a9c94a" if k % 2 else "#b7d257")


r.mat("grog", "#6a2f16", gloss=.9)
for i, (x, z) in enumerate([(.22, .20), (-.26, -.24), (-.14, .36)]):
    at = tuple(TABLE @ V(x, .7415, z))
    m = r.part("grog", at, edible=dict(drink=True, stages=[f"grog_dry{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Grog"))
    tankard(m, 70 * i, "grog", i)
    e = r.part("grog_dry", at, loose=True)
    tankard(e, 70 * i, None, i)
j = r.part("jug", tuple(TABLE @ V(.05, .7415, -.06)), (0, 30, 0), touch=dict(sounds=["tink_0", "tink_2"], volume=.4), loose=True)
# Enamelled iron, raised from a sheet: a rolled rim drawn out into a lip to pour from, and a strap for a handle, riveted on.
JUG = [(.0600, 0), (.0665, .0015), (.0690, .0060), (.0700, .0120), (.0775, .030), (.0830, .052), (.0850, .074), (.0830, .096), (.0765, .118), (.0670, .138), (.0580, .155), (.0530, .170), (.0515, .184), (.0535, .197), (.0575, .208), (.0610, .2155)]


def jug_wall(a, k, off=0.0, over=0.0):
    """a: which way from the middle, 0 to the spout, k: how far up the profile, in points of it."""
    i = min(len(JUG) - 2, int(k))
    r_, y_ = lerp(JUG[i][0], JUG[i + 1][0], k - i), lerp(JUG[i][1], JUG[i + 1][1], k - i)
    lip = math.exp(-(((a + math.pi) % TAU - math.pi) / .40) ** 2) * smooth((y_ - .148) / .068)
    q = r_ + off + .030 * lip
    return V(math.sin(a) * q * (1 - .20 * lip), y_ + over + .008 * lip * lip, math.cos(a) * q)


turns_ = [TAU * i / 28 - .10 * math.sin(TAU * i / 28 * 2) for i in range(29)]  # closer together at the lip
dirt_ = lambda q: mix("#ffffff", "#c9b8a0", .5 * smooth((.014 - q.y) / .012) + .25 * smooth(noise.noise(q * 30) * 2))
red_, blue_ = "#cf4a24", "#3f7886"
# One skin, from under the foot up to the rim and down again inside, in the colours it was dipped in.
for rows_, off_, dye_ in (((None, 0, 1, 3, 4, 5, 5.5), 0, dirt_), ((5.5, 5.8), 0, blue_), ((5.8, 6.6, 7.4), 0, red_), ((7.4, 7.7), 0, blue_), ((7.7, 9, 10, 11, 12, 13, 14, 15), 0, dirt_), ((15, 15.001), None, blue_), ((15, 14, 12.5, 11, 9.5, None), -.0024, "#d8ccba")):
    def wall_(u, v, rows_=rows_, off_=off_):
        k = rows_[round(v * (len(rows_) - 1))]
        if k is None:
            return V(0, .0006 if off_ == 0 else .098, 0)
        return jug_wall(turns_[28 - round(u * 28)], min(k, 15), (0, -.0024)[k > 15] if off_ is None else off_)
    j.sheet(wall_, 28, len(rows_) - 1, "tin", colour=dye_, soft_to=60)
rim_ = [jug_wall(a, 15, -.0011, .0004) for a in turns_]
j.tube(rim_[:-1] + rim_[:1], .0026, "tin", seg=5, _smooth=True, colour=blue_)
way_, last_ = [V(0, .196, -.052), V(0, .2035, -.066), V(0, .2020, -.092), V(0, .182, -.1135), V(0, .150, -.1190), V(0, .116, -.1115), V(0, .092, -.0985), V(0, .074, -.0880), V(0, .058, -.0862), V(0, .046, -.0836)], 24
from_, _ = through(way_, 0, 3)
rows_ = []
for i, q in enumerate(from_):
    d = (from_[min(i + 1, last_)] - from_[max(i - 1, 0)]).normalized()
    o, w_ = d.cross(V(1, 0, 0)), .0105 + .0025 * math.cos(i / last_ * TAU)
    rows_.append([q + V(w_, 0, 0) - o * .0016, q + V(w_ * .5, 0, 0) + o * .0012, q - V(w_ * .5, 0, 0) + o * .0012, q - V(w_, 0, 0) - o * .0016, q - V(w_ * .4, 0, 0) - o * .0010, q + V(w_ * .4, 0, 0) - o * .0010])
solid(j, rows_, "tin", soft_to=60)
for k in (4, 21):  # through the strap and the wall, one above and one below
    d = (from_[k + 1] - from_[k - 1]).normalized()
    o = d.cross(V(1, 0, 0))
    o = -o if o.z > 0 else o
    j.lathe([(.0040, -.0004), (.0036, .0012), (.0022, .0021), (0, .0024)], from_[k] + o * .0015, "tin", 10, aim(o), caps=False, colour="#dcd3c2")
j.lathe([(.0565, .150), (0, .152)], (0, 0, 0), "grog", 24, caps=False)

# -- under the second, somewhere to lie and look up ---------------------------------------------------------------
BED = place((1.77, 0, 13.6), (0, -96, 0))
bed = r.part("berth", (1.77, 0, 13.6), (0, -96, 0), solid=True, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
for sx in (-1, 1):
    for sz in (-1, 1):
        x, z = sx * 1.21, sz * .81
        tall = .92 if sz < 0 else .335
        bed.lathe([(.030, 0), (.040, .010), (.043, .03), (.034, .055), (.046, .075), (.050, .095), (.050, tall - .05), (.042, tall - .035), (.050, tall - .015), (.034, tall + .004), (.028, tall + .012), (.036, tall + .024), (.041, tall + .042), (.038, tall + .060), (.024, tall + .075), (0, tall + .080)], (x, 0, z), "hull", 14, caps=False)
for sz in (-1, 1):
    bed.box((2.36, .19, .045), (0, .215, sz * .81), "hull", bevel=.008)
    bed.box((2.37, .022, .058), (0, .305, sz * .81), "bell_brass", bevel=.005)
for sx in (-1, 1):
    bed.box((.045, .19, 1.56), (sx * 1.21, .215, 0), "hull", bevel=.008)
    # Arms: a rail that comes down in a curve from the back.
    bed.curve([(sx * 1.21, .82, -.80), (sx * 1.21, .72, -.52), (sx * 1.21, .56, -.10), (sx * 1.21, .50, .34), (sx * 1.21, .345, .70)], .021, "oxide_paint", seg=9, steps=5)
    for z, y in ((-.45, .665), (-.15, .565), (.15, .515)):
        bed.tube([(sx * 1.21, .30, z), (sx * 1.21, y, z)], .012, "oxide_paint", seg=8)
bed.box((2.36, .045, .05), (0, .84, -.81), "hull", bevel=.010)
for i in range(11):
    x = (i - 5) * .212
    bed.lathe([(.012, .30), (.018, .44), (.012, .47), (.018, .60), (.012, .825)], (x, 0, -.81), "oxide_paint", 7, caps=False)
for i in range(9):
    bed.box((.18, .018, 1.56), ((i - 4) * .262, .315, 0), "teak", bevel=0)
for sz in (-1, 1):  # what they lie on, and then nothing shows between them
    bed.box((2.36, .030, .040), (0, .305, sz * .772), "teak", bevel=0, colour="#a58a74")


TUFTS = [(tx, tz) for i, tz in enumerate((-.42, -.06, .30)) for tx in ((-.92, -.46, 0, .46, .92) if i % 2 == 0 else (-.69, -.23, .23, .69))]


def mattress(p, w, d, y0, y1, mat, piping):
    """Two faces and a boxed side, piped along both edges. It is stuffed with hair and drawn down by buttons, so that it stands up in
    cushions between them, with a crease from each button to the next."""
    def down(x, z):
        dip = sum(math.exp(-math.hypot(x - a, z - b) / .042) for a, b in TUFTS)
        fold_ = 0
        for a, b in TUFTS:
            for sx in (-1, 1):
                ex, ez = .23 * sx, .36
                k = ((x - a) * ex + (z - b) * ez) / (ex * ex + ez * ez)
                if 0 < k < 1 and b < .2 and abs(a + ex) < 1:
                    fold_ = max(fold_, math.exp(-(math.hypot(x - a - ex * k, z - b - ez * k) / .024) ** 2) * (1 - .55 * math.sin(math.pi * k)))
        return .036 * min(1, dip) + .017 * fold_

    # Its points are where the buttons are, two between each and the next, and then the rim.
    xs = [-w / 2, *(k * .23 / 3 for k in range(-15, 16)), w / 2]
    zs = [-d / 2, -.735, *(-.42 + k * .12 for k in range(-2, 10)), .735, d / 2]

    def face(u, v):
        x, z = xs[round(u * (len(xs) - 1))], zs[round(v * (len(zs) - 1))]
        a, b = x / w * 2, z / d * 2
        rim = ((1 - a ** 12) * (1 - b ** 8)) ** .5
        return (x, y1 + rim * (.030 + .006 * noise.noise(Vector((x * 2, z * 2, 4)))) - down(x, z) * min(1, rim * 1.5), z)
    p.sheet(face, len(xs) - 1, len(zs) - 1, mat, colour=lambda q: mix("#ffffff", "#a8947c", smooth(down(q.x, q.z) / .036)))
    for sx, sz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        def wall(u, v):
            k = (2 * u - 1)
            puff = .016 * math.sin(math.pi * v) * (1 + .5 * math.sin(k * (8 if sz else 5) * math.pi))
            return (k * w / 2 * -sz, lerp(y0, y1, 1 - v), sz * (d / 2 + puff)) if sz else (sx * (w / 2 + puff), lerp(y0, y1, 1 - v), k * d / 2 * sx)
        p.sheet(lambda u, v: wall(1 - u, v), 32 if sz > 0 else 16, 3, mat, colour=lambda q: mix("#a08d78", "#ffffff", smooth((q.y - y0) / .06)))
    for y in (y0 + .008, y1):
        c = .02
        ring = [(-w / 2 + c, -d / 2), (w / 2 - c, -d / 2), (w / 2, -d / 2 + c), (w / 2, d / 2 - c), (w / 2 - c, d / 2), (-w / 2 + c, d / 2), (-w / 2, d / 2 - c), (-w / 2, -d / 2 + c), (-w / 2 + c, -d / 2)]
        p.tube([(x, y, z) for x, z in ring], .009, piping, seg=6, caps=False)
    for tx, tz in TUFTS:
        k = min(range(len(xs)), key=lambda i: abs(xs[i] - tx)) / (len(xs) - 1), min(range(len(zs)), key=lambda i: abs(zs[i] - tz)) / (len(zs) - 1)
        p.ball(.014, (tx, face(*k)[1] + .006, tz), piping, (1, .42, 1), 8)


mattress(bed, 2.34, 1.54, .325, .485, "cream", "stripe")
# A quilt over the foot of it, folded once along its length, with its hem down over the front. Its stripes go across.
STRIPES = ("#e2cfa8", "#e2cfa8", "#98302a", "#e2cfa8", "#e2cfa8", "#27506c")
DOWN = [V(0, .512, -.70), V(0, .520, -.35), V(0, .521, .10), V(0, .520, .50), V(0, .517, .70), V(0, .498, .795), V(0, .445, .850), V(0, .36, .872), V(0, .27, .876), V(0, .175, .872)]


def lie(v, lift):
    """Where the quilt goes on its way from the back to the hem, and which way is out of it there."""
    k = max(0, min(len(DOWN) - 1.001, v * (len(DOWN) - 1)))
    j = int(k)
    a, b, c, d = (DOWN[max(0, min(len(DOWN) - 1, j + m))] for m in (-1, 0, 1, 2))
    f = k - j
    q = .5 * ((2 * b) + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
    way = (c - b).normalized()
    out = V(1, 0, 0).cross(way) * -1
    return q + out * lift, out


for layer, (x0, x1, to, lift) in enumerate(((.560, 1.085, .955, .002), (.590, 1.105, 1.0, .024))):
    # The lower layer shows as an edge only.
    across, bands = (12 if layer else 3), 18
    runs = [i / across for i in range(across + 1)]

    def cover(u, v, x0=x0, x1=x1, to=to, lift=lift, layer=layer):
        """Quilted in squares, so that it is full between the stitches; its two edges are rolled, and it lies in slack folds."""
        square = abs(math.sin(math.pi * u * 4) * math.sin(math.pi * v * 9)) ** .5
        edge = min(1, min(u, 1 - u) * 9, (1 - v) * 16 + .02, v * 16 + .02)
        hang = smooth((v - .56) / .3)
        q, out = lie(v * to, lift + (.011 * square + .009) * edge ** .5 + hang * .010 * math.sin(u * 9 + 1) + .004 * noise.noise(Vector((u * 3, v * 7, layer))))
        x = lerp(x0, x1, u) + .012 * math.sin(v * 9 + layer * 2) + .020 * hang * (u - .5)
        return V(x, q.y, q.z)

    def inside(u, v, x0=x0, x1=x1, to=to, lift=lift, layer=layer):
        q, out = lie(v * to, lift - .006 + smooth((v - .56) / .3) * .010 * math.sin(u * 9 + 1))
        return V(lerp(x0, x1, u) + .012 * math.sin(v * 9 + layer * 2) + .020 * smooth((v - .56) / .3) * (u - .5), q.y, q.z)
    for k_ in range(bands):
        dye_ = STRIPES[(k_ + 2 * (1 - layer)) % 6]
        bed.sheet(lambda u, v: cover(u, (k_ + v) / bands), across, 2, "quilt", colour=dye_)
        for u_ in (0, 1):  # the rolled edge, down to the underside of it
            bed.sheet(lambda u, v: (inside, cover)[round(u if u_ == 0 else 1 - u)](u_, (k_ + v) / bands), 1, 2, "quilt", colour=dye_)
        bed.sheet(lambda u, v: inside(1 - u, (k_ + v) / bands), across, 2, "quilt", colour=dye_)
    bed.sheet(lambda u, v: (cover, inside)[round(v)](u, 1), across, 1, "quilt", colour="#e2cfa8")
    bed.sheet(lambda u, v: (cover, inside)[round(v)](1 - u, 0), across, 1, "quilt", colour="#e2cfa8")
for i, (c, x, sz) in enumerate((("velvet_blue", -.88, .52), ("stripe", -.36, .46), ("cream", .14, .50), ("velvet_green", .60, .44))):
    tilt = 24 + 3 * (i % 2)
    m = place((x, .500 + sz / 2 * math.cos(math.radians(tilt)) * .96, -.81 + .10 + sz / 2 * math.sin(math.radians(tilt)) * .9), (-tilt, 7 * (i - 1.5), 5 * (-1) ** i))
    pillow(bed, m, (sz, sz), c, .21, 10, "bell_brass" if c != "cream" else "stripe", seed=i * 2.7)


def bolster(p, at, rad, half, mat, piping):
    """A stuffed roll. Its ends are gathered into a button, and its own weight has flattened it underneath."""
    PROFILE = [(-half - .004, .004), (-half - .012, .30), (-half - .010, .62), (-half + .004, .90), (-half + .020, .99), (-half * .6, 1.02), (-half * .2, .985), (half * .2, .99), (half * .6, 1.02), (half - .020, .99), (half - .004, .90), (half + .010, .62), (half + .012, .30), (half + .004, .004)]

    def skin_(u, v):
        z, k = PROFILE[round(v * (len(PROFILE) - 1))]
        a = -TAU * u
        pleat = (1 + .10 * math.cos(a * 14)) if .1 < k < .8 else 1
        y = math.sin(a) * rad * k * pleat
        return at[0] + math.cos(a) * rad * k * pleat * 1.03, at[1] + (y if y > -.80 * rad else -.80 * rad + (y + .80 * rad) * .25), at[2] + z + (.006 * math.cos(a * 14) * math.copysign(1, z) if .1 < k < .8 else 0)
    p.sheet(skin_, 28, len(PROFILE) - 1, mat, soft_to=60)
    for z in (-half + .012, half - .012):
        ring = [skin_(i / 28, 4 / 13 if z < 0 else 9 / 13) for i in range(29)]
        p.tube([(lerp(at[0], x, 1.012), lerp(at[1], y, 1.012), at[2] + z * 1.012) for x, y, _ in ring], .0062, piping, seg=4, caps=False, _smooth=True)
        p.ball(.017, (at[0], at[1], at[2] + math.copysign(half + .004, z)), piping, (1, 1, .5), 10)


bolster(bed, (-1.05, .580, .16), .094, .315, "stripe", "bell_brass")
for w in (-.45, .45):
    q = BED @ V(w * 1.1, .53, .18)
    r.spot("seat", tuple(q), (0, -96, 0), name="berth", lie=True, text="Lie back")

# -- the watch bell --------------------------------------------------------------------------------------------------
bx, bz = side(-1, 12.4, .42), 12.4
bp = r.part("bell_post", (bx, 0, bz), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
stander(bp, 2.02, .13)
bp.curve([(.02, 1.50, 0), (.10, 1.80, 0), (.26, 1.95, 0), (.50, 1.985, 0), (.60, 1.975, 0)], [.022, .022, .024, .024, .018], "marine", seg=10, steps=5)
bp.tube([(.03, 1.96, 0), (.40, 1.972, 0)], .012, "marine", seg=8)
hoop(bp, (.165, 1.825, 0), .070, .010, "marine", n=18, seg=6)
bp.lathe([(.034, -.018), (.034, .018)], (.48, 1.982, 0), "marine", 14, (0, 0, 90))
hoop(bp, (.48, 1.940, 0), .026, .008, "iron", V(0, 1, 0), V(0, 0, 1), n=16, seg=7)
b = r.part("watch_bell", (bx + .48, 1.920, bz), swing=dict(sounds=["ship_bell"], volume=1, reach=40, stiffness=14, damping=.7, push=45, cooldown=.6))
hoop(b, (0, -.020, 0), .027, .008, "bell_brass", V(1, 0, 0), UP, n=16, seg=7)
b.lathe([(.022, -.078), (.022, -.044), (.012, -.038)], (0, 0, 0), "bell_brass", 14, caps=False)
b.lathe([(0, -.070), (.036, -.0705), (.060, -.075), (.079, -.085), (.091, -.101), (.097, -.122), (.102, -.170), (.114, -.230), (.136, -.290), (.170, -.338), (.196, -.360), (.200, -.370), (.192, -.376), (.176, -.366), (.150, -.336), (.122, -.290), (.102, -.230), (.090, -.170), (.082, -.120), (.060, -.092), (0, -.088)][::-1], (0, 0, 0), "bell_brass", 36, caps=False)
for y, rad in ((-.128, .0975), (-.300, .1435), (-.312, .1520)):
    b.lathe([(rad - .001, y - .004), (rad + .004, y), (rad - .001, y + .004)], (0, 0, 0), "bell_brass", 36, caps=False)
hoop(b, (0, -.098, 0), .013, .004, "iron", n=12, seg=5)
b.tube([(0, -.106, 0), (.002, -.20, 0), (0, -.335, 0)], [.006, .008, .011], "iron", seg=8)
b.lathe([(.008, -.415), (.012, -.400), (.032, -.375), (.034, -.355), (.022, -.335), (.010, -.325)], (0, 0, 0), "iron", 16)
b.curve([(0, -.405, 0), (.004, -.50, .002), (0, -.60, 0), (.003, -.70, 0)], .009, "line", seg=7, steps=3)
for y in (-.47, -.60):
    b.ball(.018, (.002, y, 0), "rope", (1, .85, 1), 10)
b.lathe([(.020, -.79), (.016, -.735), (.010, -.705)], (0, 0, 0), "rope", 10)

# -- what lives here: lanterns of their own, off the end of the rail. They like being touched --------------------------
JELLIES = [(-4.35, 1.75, 4.1, .30), (4.55, 1.55, 3.2, .34), (3.95, 1.60, 12.9, .38), (-3.95, 1.45, 14.1, .36), (-5.9, 2.7, 9.3, .50), (6.4, 2.9, 7.3, .46), (-7.4, 1.5, 6.2, .40), (5.6, 1.1, 15.6, .44), (-1.6, 2.4, 20.4, .48)]
for i, (x, y, z, s) in enumerate(JELLIES):
    j = r.part("jelly", (x, y, z), floats=True, idle=dict(bob=[.12, .28, .12], rock=[7, 0, 7], period=rng.uniform(6, 11), offset=rng.random()),
               touch=dict(sounds=[f"glow_{i % 6}"], volume=.5, pitch=.02, burst="stars", burstcolour="#a8e4ff", count=14))
    # After a sea nettle: a deep bell, sixteen dark rays on it, the hem cut in as many lappets, four frilled arms, and long threads.
    RAYS, close = 16, i < 4  # the others keep their distance
    round_ = 48 if close else 32

    def bell(u, v, k=1.0, lift=0.0):
        """From the top to the hem, which goes out a little and turns under."""
        a = TAU * u
        lobe = abs(math.sin(a * RAYS / 2)) ** .7
        th = math.pi * .5 * min(1, v / .88)
        q, h = math.sin(th) ** .90, math.cos(th) ** .82 * .78
        if v > .88:
            w = (v - .88) / .12
            q, h = 1 + .03 * math.sin(math.pi * w) - .06 * w * w, -(.03 + .115 * lobe) * w
        ray = 1 + .016 * (lobe - .5) * smooth(v * 1.5)
        return V(math.cos(a) * q * s * k * ray, (h + lift) * s * k, -math.sin(a) * q * s * k * ray)

    def rays(q):
        """Pink at the crown, then blue, darker along the rays, and light again at the hem."""
        out, a = math.hypot(q.x, q.z) / s, math.atan2(-q.z, q.x)
        c = mix("#ffd3ea", "#a9c4f2", smooth(out / .62))
        c = mix(c, "#5f78b8", .85 * (.5 + .5 * math.cos(a * RAYS)) * smooth((out - .16) / .20))
        return mix(c, "#f4fbff", .75 * smooth((.10 - q.y / s) / .13))
    skin_ = (0, .08, .20, .36, .54, .72, .88, .94, 1) if close else (0, .20, .45, .70, .88, 1)
    j.sheet(lambda u, v: bell(u, skin_[round(v * (len(skin_) - 1))]), round_, len(skin_) - 1, "jelly_skin")
    lining = (0, .10, .24, .42, .62, .80, .90) if close else (0, .20, .52, .90)
    j.sheet(lambda u, v: bell(1 - u, lining[round(v * (len(lining) - 1))], .86, .02), 40 if close else 32, len(lining) - 1, "jelly", colour=rays)
    # Four pink horseshoes show through the top.
    for k in range(4):
        a0 = TAU * k / 4 + .3
        c, o, w = V(math.cos(a0), 0, math.sin(a0)), None, V(-math.sin(a0), 0, math.cos(a0))
        pts = []
        for b in (math.radians(v) for v in range(-130, 131, 37 if close else 52)):
            q = c * s * (.36 - .15 * math.cos(b)) + w * s * .16 * math.sin(b)
            # They lie on the inner bell, under the outer one.
            pts.append(q + UP * s * (.055 + .651 * max(0, 1 - (q.length / s / .86) ** 2.1) ** .41))
        j.tube(pts, [s * .010, s * .021] + [s * .025] * (len(pts) - 4) + [s * .021, s * .010], "jelly_heart", seg=5, _smooth=True)
        # And from under each hangs an arm: a soft rib with a ruffle down either side of it.
        bend, wave = rng.uniform(-.4, .4), rng.uniform(0, 6)

        def arm(u, v, c=c, w=w, bend=bend, wave=wave, k=k):
            q = 2 * u - 1
            wide_ = s * (.19 * (1 - v) ** .65 + .004) * (.86 + .14 * math.sin(v * 9 + wave))
            ruffle = s * .080 * abs(q) ** 1.5 * (1 - .6 * v) * math.sin(v * 19 + wave + 1.5 * math.copysign(1, q))
            curl = s * (.13 + .10 * v + .10 * math.sin(v * 5.2 + k * 1.7) * v)
            return c * (curl + ruffle) + w * (q * wide_ * (1 + .22 * math.cos(v * 19 + wave + 1.5 * math.copysign(1, q))) + s * bend * v * v * .55) + UP * s * (.46 - 2.15 * v)

        def flush(q, wave=wave):
            """Pink where it hangs from, blue at the tip, and in the shade of its own ruffles."""
            v = (.46 - q.y / s) / 2.15
            c = mix(mix("#ffc4e2", "#eef4ff", smooth((v - .08) / .37)), "#7f9ad8", smooth((v - .56) / .46))
            return mix(c, "#7484c4", .62 * (.5 + .5 * math.sin(v * 19 + wave)) * smooth(v / .2))
        j.sheet(arm, 4 if close else 2, 20 if close else 9, "jelly", colour=flush)
    threads = 11 if close else 7
    for k in range(threads):
        a = TAU * (k + .5) / threads + rng.uniform(-.06, .06)
        q, ln, w = s * .835, rng.uniform(1.6, 3.0), rng.uniform(-.22, .22)
        at = lambda b, m, y: (math.cos(a + b) * q * m, -s * y, math.sin(a + b) * q * m)
        j.curve([at(0, 1, .02), at(w * .8, 1.05, ln * .22), at(w * .9, .98, ln * .50), at(-w * .5, .92, ln * .76), at(-w * .2, .86, ln)], [.0058, .0046, .0034, .0022, .0006], "jelly", seg=3, steps=3 if close else 2, caps=False,
                colour=lambda g: mix("#f2f8ff", "#7d9be0", smooth(-g.y / s / 2.4)))
    r.light((x, y, z), "#6fc6ff", .35, 4)

# -- the trees: pearly, fluted like a column, and opening at the top into a lip: Art/rooms/TheKeelhouse/drowned.py ------------------
reef = r.part("reef_trees", lm=.25)
beards = r.part("reef_growth", lm=0, loose=True)
TREES = [(-6.9, 2.4, 6.9, "fork"), (6.9, 4.6, 6.2, "lip"), (-7.2, 11.6, 7.6, "lip"), (7.0, 12.4, 7.2, "fork"), (-6.4, 17.4, 5.2, "snag"), (6.6, 18.6, 5.8, "lip"), (7.8, -1.2, 5.4, "snag"),
         (-9.6, 7.0, 8.2, "snag"), (10.2, 8.6, 8.4, "lip"), (2.6, 22.8, 6.6, "fork"), (-4.4, 24.4, 7.4, "lip"), (-12.6, 14.2, 6.4, "snag"), (12.8, 17.4, 7.0, "fork"), (-11.8, .4, 5.6, "lip")]
# No root comes up in the boat, nor under the boards.
afloat = lambda q: abs(q.x - mid(q.z)) > wide(q.z) + .35 and math.hypot((q.x - 4.66) / 1.3, (q.z - 9.1) / 2.5) > 1
for i, (x, z, h, kind) in enumerate(TREES):
    drowned(reef, (x, z), h, i, kind, i < 6, "trunk", "beard", "gills", eye=(mid(max(1, min(16, z))), max(1, min(16, z))), clear=afloat, growth=beards, roots=True)

# -- a boat at the gap in the rail ---------------------------------------------------------------------------------------
LONG = 3.7
beamy = lambda v: lerp(.43, .66, smooth(v / .42)) if v < .42 else .66 * (1 - ((v - .42) / .58) ** 2.4)
sheer = lambda v: .56 + (.17 * ((v - .35) / .65) ** 2 if v > .35 else .05 * ((.35 - v) / .35) ** 2)
keel = lambda v: .30 * max(0, (v - .74) / .26) ** 2.4 + .04 * max(0, (.2 - v) / .2) ** 2


def rib(v, u, off=0.0):
    """Half a section, from the keel at u = 0 to the gunwale at u = 1, off metres outside it."""
    b, k, s = max(.012, beamy(v)), keel(v), sheer(v)
    a = u * math.pi / 2
    x, y = b * math.sin(a) ** .80, k + (s - k) * (1 - math.cos(a)) ** .95
    nx, ny = math.sin(math.pi / 2 * min(1, .15 + u)), -math.cos(math.pi / 2 * min(1, .15 + u))
    return V(max(0, x + nx * off), y + ny * off, (v - .5) * LONG)


def breadth(v, y):
    lo, hi = 0, 1
    for _ in range(18):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if rib(v, m, -.022).y < y else (lo, m)
    return rib(v, lo, -.022).x


AFLOAT = (4.66, -1.19, 9.1)
boat = r.part("boat", AFLOAT, (0, 8, 0), idle=dict(bob=[0, .05, 0], rock=[1.4, 0, 2.6], period=5.5), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.45))
PLANKS = 6
PAINT = ("#c9d6d8", "#ffffff", "#dfe8e8", "#f2f6f6", "#d2dddd", "#ffffff")
BARE = ("#a88f7e", "#c2a48e", "#b0937e", "#cbb09a", "#bda08a", "#d3b79f")
for s in (-1, 1):
    flip = lambda q: V(q.x * s, q.y, q.z)
    for i in range(PLANKS):
        lo, hi = i / PLANKS, (i + 1) / PLANKS
        order = (lambda u: u) if s == 1 else (lambda u: 1 - u)
        # Each plank laps over the one below, outside and in, and the edge of it is a line of shade.
        boat.sheet(lambda u, v: flip(rib(v * .995, *((hi, .001), (lo, .012))[round(order(u))])), 1, 18, "hull" if i < PLANKS - 1 else "cream_paint", spin_uv=True, colour=PAINT[i])
        boat.sheet(lambda u, v: flip(rib(v * .985, *((lo, -.011), (hi, -.022))[round(order(u))])), 1, 18, "teak", uv_scale=(.17, LONG / .8), uv_at=(i * .37, i * .23 + .4 * (s > 0)), colour=lambda q, i=i: mix("#5d4a40", BARE[(i * 2 + (s > 0)) % 6], smooth((q.y - .10) / .34)))
        if i:
            boat.sheet(lambda u, v: flip(rib(v * .995, lo, (.0005, .012)[round(order(u))])), 1, 18, "hull", spin_uv=True, colour="#5c6a70")
            boat.sheet(lambda u, v: flip(rib(v * .985, lo, (-.022, -.011)[round(order(u))])), 1, 18, "teak", uv_all=lambda c: (c.y, c.z), colour="#4a372c")
    line = [flip(rib(v / 18 * .985, 1, -.008)) for v in range(19)]
    beam(boat, line, rect(.052, .034, -.012, .008), "teak", uv_all=lambda c: (c.x * s - rib(max(0, min(1, c.z / LONG / .985 + .5)), 1).x + c.y * .5, c.z))
    # Timbers, steamed and bent in: flat, and so close that a hand lies over two of them. And the riser that the thwarts sit on.
    for k in range(11):
        v = .095 + .081 * k
        rows = []
        for u in (.10, .24, .38, .52, .66, .80, .92, 1):
            a, b_ = flip(rib(v, u, -.018)), flip(rib(v, u, -.034))
            rows.append([a - V(0, 0, .0125), b_ - V(0, 0, .0105), b_ + V(0, 0, .0105), a + V(0, 0, .0125)])
        solid(boat, rows, "teak", caps=False, uv_all=lambda c: (c.z + abs(c.x) * .1, c.y + abs(c.x)), colour="#e8cdb4")
    beam(boat, [V(s * (breadth(v, .38) - .019), .378, (v - .5) * LONG) for v in (.02, .10, .2, .3, .4, .5, .6, .7, .78, .86, .92)], [(-.008, -.022), (.008, -.022), (.008, .022), (-.008, .022)], "teak", uv_all=lambda c: (c.y, c.z), colour="#d9bda4")
    # Rowlocks: a chock with its ends eased, a plate let into it, and the horns on their pin.
    q = flip(rib(.47, 1, -.008)) + UP * .021
    solid(boat, [[V(q.x + w * .5 * x, q.y + y, q.z + z) for x, y in ((-1, 0), (1, 0), (.8, h), (-.8, h))] for z, w, h in ((-.115, .040, .004), (-.055, .048, .024), (.055, .048, .024), (.115, .040, .004))], "teak", uv_all=lambda c: (c.x + c.y, c.z), colour="#e2c4a8")
    boat.box((.030, .004, .078), tuple(q + UP * .0255), "bell_brass", bevel=.0015)
    for z in (-.030, .030):
        bolt(boat, tuple(q + V(0, .0275, z)), .0045, mat="bell_brass")
    boat.lathe([(.015, .026), (.013, .034), (.0075, .038), (.0075, .064)], tuple(q), "bell_brass", 10, caps=False)
    boat.curve([q + V(0, y, z) for z, y in ((-.049, .160), (-.041, .140), (-.036, .104), (-.021, .073), (0, .064), (.021, .073), (.036, .104), (.041, .140), (.049, .160))], [.0045, .0065, .0068, .0075, .0085, .0075, .0068, .0065, .0045], "bell_brass", seg=8, steps=2)
# Transom, with a rounded head and a cap bent over it; stem and keel.
ring_ = [rib(.004, u / 10, .002) for u in range(11)]
crown = lambda x: sheer(0) + .004 + .048 * math.cos(max(-1, min(1, x / .44)) * math.pi / 2)
top_ = [(x / 10, crown(x / 10)) for x in range(-4, 5)]
board = [(q.x, q.y) for q in ring_] + top_[::-1] + [(-q.x, q.y) for q in ring_[:0:-1]]
boat.plate(board, .034, (0, 0, -LONG / 2 - .012), "teak", bevel=0, uv_all=lambda c: (c.y, c.x))
beam(boat, [(x / 10, crown(x / 10) - .004, -LONG / 2 + .006) for x in (-4.62, -3.6, -2.4, -1.2, 0, 1.2, 2.4, 3.6, 4.62)], rect(.056, .022, 0, .006), "teak", uv_all=lambda c: (c.z, c.x), colour="#f0d8c0")
stem = [V(0, keel(v) - .012, (v - .5) * LONG) for v in (.03, .3, .6, .74, .84, .91, .96)] + [V(0, .42, LONG * .492), V(0, .60, LONG * .503), V(0, .765, LONG * .511)]
beam(boat, stem, [(-.018, -.045), (.018, -.045), (.022, .0), (-.022, .0)], "teak", uv_all=lambda c: (c.x + c.z * .2, c.y + c.z))
solid(boat, [[stem[-1] + V(x * k, y, z * k - .022) for x, z in ((-.024, -.028), (.024, -.028), (.024, .028), (-.024, .028))] for y, k in ((-.018, 1), (.002, 1), (.013, .72))], "teak", colour="#f0d8c0")
beam(boat, [V(0, max(.06, keel(v)) + .020, (v - .5) * LONG * .985) for v in (.70, .80, .88, .94)] + [V(0, .46, LONG * .4785), V(0, .705, LONG * .483)], [(-.020, -.030), (.020, -.030), (.016, .016), (-.016, .016)], "teak", uv_all=lambda c: (c.x, c.y + c.z), colour="#c9ab92")


def crook(points, thick, x=None, **kw):
    """A knee sawn out of a bent branch: a flat piece of this outline, thick along z, or x and z with its height by sheer."""
    rows = [[V(a, b, z) for a, b in points] for z in (x - thick / 2, x + thick / 2)] if x is not None else [[V(a, sheer(b / LONG + .5) + y, b) for a, b in points] for y in (.016 - thick, .016)]
    solid(boat, rows, "teak", uv_all=lambda c: (c.z * .5 + c.x * .6, c.y + c.x * .5 + (c.z if x is None else 0)), colour="#dbbb9c", **kw)


# The breasthook in the bow, and a knee in each corner of the stern.
b0, b1 = .905, .972
crook([(rib(b0, 1, -.012).x, (b0 - .5) * LONG), (rib(.94, 1, -.012).x, .44 * LONG), (rib(b1, 1, -.012).x, (b1 - .5) * LONG), (-rib(b1, 1, -.012).x, (b1 - .5) * LONG), (-rib(.94, 1, -.012).x, .44 * LONG), (-rib(b0, 1, -.012).x, (b0 - .5) * LONG),
       (-.055, .428 * LONG), (0, .433 * LONG), (.055, .428 * LONG)], .026)
for s in (-1, 1):
    w = rib(0, 1, -.014).x
    crook([(s * a, -LONG / 2 + b_) for a, b_ in ((w, .020), (w + .030, .210), (w - .016, .200), (w - .050, .098), (w - .125, .052), (w - .185, .020))], .024)
for v, w, knees in ((.06, .30, False), (.30, .24, True), (.56, .24, True), (.815, .22, True)):
    # The ends of the thwarts are cut to the planking, and a knee ties each to the gunwale.
    z0, z1, y = (v - .5) * LONG - w / 2, (v - .5) * LONG + w / 2, .43
    zs = [max(-LONG / 2 + .024, z0), (z0 + z1) / 2, z1]
    half = [breadth(z / LONG + .5, y - .018) - .003 for z in zs]
    boat.prism([(h, z) for h, z in zip(half, zs)] + [(-h, z) for h, z in zip(half[::-1], zs[::-1])], .030, (0, y - .030, 0), "teak", bevel=.005, uv_all=lambda c: (c.z + v, c.x + v * 3), colour=("#e6cdb8", "#ffffff", "#f0dac6", "#d8bda6")[int(v * 7) % 4])
    for s in (-1, 1) if knees else ():
        zc = (z0 + z1) / 2
        k = zc / LONG + .5
        up = [(s * (breadth(k, a) + .003), a) for a in (.429, .49, sheer(k) - .030)]
        crook(up + [(up[2][0] - s * .042, up[2][1]), (up[1][0] - s * .046, .500), (up[0][0] - s * .072, .458), (up[0][0] - s * .150, .440), (up[0][0] - s * .160, .429)], .022, zc)
        for a in (.055, .125):
            boat.lathe([(.006, 0), (0, .003)], (up[0][0] - s * a, .451 - (a > .1) * .008, zc), "bell_brass", 6, caps=False)
for i in range(5):
    x = (i - 2) * .128
    span = [v / 60 for v in range(3, 52) if breadth(v / 60, .185) > abs(x) + .062]
    z0, z1 = (min(span) - .5) * LONG, (max(span) - .5) * LONG
    boat.box((.114, .018, z1 - z0), (x, .205, (z0 + z1) / 2), "deck", bevel=.004, colour=("#d8d0c8", "#b0a49a", "#c8beb4")[i % 3])
for z in (-1.0, -.1, .7):
    boat.box((2 * breadth(z / LONG + .5, .186) + .01, .022, .04), (0, .186, z), "teak", bevel=0)
for s in (-1, 1):
    # An oar down either side, over the thwarts: a bare grip, a loom with leather where the rowlock rubs, and a blade with a rib down it.
    a, b_ = V(s * .30, .4525, -1.42), V(s * .17, .4525, 1.18)
    d = (b_ - a).normalized()
    boat.tube([a, a + d * .008, a + d * .055, a + d * .115, a + d * .130], [.013, .0165, .0175, .0160, .0190], "teak", seg=12, _smooth=True, colour="#f0dcc6")
    boat.tube([a + d * k for k in (.128, .136, .9, 1.55, 1.93)], [.0195, .0215, .0215, .0190, .0165], "cream_paint", seg=12, _smooth=True)
    boat.tube([a + d * k for k in (1.928, 2.12, 2.34)], [.0166, .0112, .0040], "peel", seg=10, caps=False, _smooth=True)
    boat.tube([a + d * k for k in (.80, .806, 1.080, 1.086)], [.0217, .0240, .0240, .0217], "leather", seg=12)
    boat.lathe([(.0238, -.011), (.0320, -.008), (.0320, .008), (.0238, .011)], a + d * .815, "leather", 14, aim(d), caps=False, colour="#c9b4a4")
    x = UP.cross(d).normalized()
    blade = []
    for k, w, t_, lift in ((1.90, .016, .0165, 0), (2.00, .030, .0130, 0), (2.12, .052, .0095, 0), (2.27, .066, .0075, .001), (2.44, .071, .0062, .004), (2.555, .068, .0055, .008), (2.605, .058, .0050, .010), (2.62, .042, .0040, .0105)):
        c = a + d * k + UP * lift
        blade.append([c + x * w * math.cos(m) + UP * t_ * math.copysign(abs(math.sin(m)) ** .8, math.sin(m)) for m in (TAU * n_ / 12 for n_ in range(12))])
    solid(boat, blade, "peel", soft_to=55, uv_all=lambda c: (c.x, c.z), colour=lambda q: mix("#ffffff", "#8a5b48", .55 * smooth((q.z - 1.10) / .10)))
hoop(boat, (0, .66, LONG * .505 + .034), .026, .006, "bell_brass", V(1, 0, 0), UP, n=14, seg=6)
hoop(boat, (0, .636, LONG * .505 + .034), .018, .013, "rope", V(0, 0, 1), UP, n=12, seg=6)
boat.curve([(0, .625, LONG * .505 + .036), (-.040, .43, LONG * .520), (-.13, .22, LONG * .522), (-.30, .02, LONG * .510), (-.60, -.14, LONG * .490)], .013, "rope", seg=7, steps=4)
boat.curve([(.18, .228, .95), (.05, .228, .86), (-.12, .228, .92), (-.16, .228, 1.06), (-.02, .228, 1.12), (.13, .230, 1.04), (.12, .246, .90), (-.04, .254, .88), (-.13, .254, .99), (-.04, .254, 1.09), (.09, .254, 1.03)], .013, "rope", seg=7, steps=4)
for zz in (.30, .56):
    q = place(AFLOAT, (0, 8, 0)) @ V(0, .455, (zz - .5) * LONG)
    r.spot("seat", tuple(q), (0, 8, 0), name="thwart", on="boat", text="Sit in the boat")
# The line that holds her: round the post three times, over the edge, and slack into the water.
moor = r.part("mooring", lm=.2, touch=dict(sounds=["bag_0", "bag_1"], volume=.35))
x, z = BOLLARDS[1]
turns = [V(x + math.cos(k * TAU / 14) * .096, .085 + .036 * k / 14, z + math.sin(k * TAU / 14) * .096) for k in range(30)]
moor.tube(turns, .016, "rope", seg=7)
over = side(1, z + .26) + .045
moor.curve([turns[0], V(x + .13, .06, z + .08), V(side(1, z + .22) - .03, .021, z + .20), V(over, -.03, z + .27), V(over + .055, -.30, z + .32), V(over + .20, -.68, z + .42), V(over + .46, -.96, z + .56), V(over + .86, -1.16, z + .74)], .016, "rope", seg=7, steps=4)
# What is left over comes off the top turn and lies on the boards, its end bound with twine.
o = turns[-1]
rest = [o, V(x - .06, .128, z + .118), V(x - .165, .075, z + .135), V(x - .235, .030, z + .130), V(x - .345, .0165, z + .085), V(x - .440, .0165, z + .110), V(x - .500, .0165, z + .190)]
moor.curve(rest, .016, "rope", seg=7, steps=4)
d = (rest[-1] - rest[-2]).normalized()
moor.lathe([(.0162, -.022), (.0185, -.018), (.0185, .012), (.0162, .016)], rest[-1] - d * .018, "line", 9, aim(d), caps=False)
for zz in (8.62, 9.6):
    x = side(1, zz) + .10
    moor.lathe([(0, -.668), (.034, -.660), (.060, -.632), (.076, -.580), (.081, -.42), (.076, -.262), (.058, -.208), (.030, -.180), (.018, -.150), (0, -.146)], (x, 0, zz), "rope", 14, caps=False, colour=lambda q: mix("#8f8a78", "#ffffff", smooth((q.y + .68) / .34)))
    for y in (-.56, -.42, -.28):
        hoop(moor, (x, y, zz), .0815, .0085, "line", V(1, 0, 0), V(0, 0, 1), n=14, seg=4)
    moor.lathe([(.022, -.172), (.026, -.166), (.024, -.146), (.017, -.142)], (x, 0, zz), "line", 10, caps=False)
    moor.curve([(x, -.150, zz), (x - .01, -.06, zz), (x - .06, .012, zz), (x - .22, .012, zz)], .010, "line", seg=6, steps=3)
    hoop(moor, (x - .25, .010, zz), .032, .009, "bell_brass", V(1, 0, 0), V(0, 0, 1), n=14, seg=6)

# -- the odds and ends of a pier ----------------------------------------------------------------------------------------------
things = r.part("pier_things", solid=True)
coil(things, 2.42, 2.30, tail=2.4)


# Somebody has been swabbing down, and got as far as here.
bx, bz = side(-1, 7.02, .50), 7.02
staves = random.Random(12)
for k in range(14):
    a0, a1 = TAU * (k - .5) / 14, TAU * (k + .5) / 14
    ear, off = k in (0, 7), staves.uniform(0, 5)  # two are longer than the others, for the rope
    tall, tone_, e = .272 + staves.uniform(-.003, .003), staves.uniform(.80, 1.12), .024
    ring_ = lambda y: [(math.cos(a) * q, y, math.sin(a) * q) for a, q in ((a0, .1015 + .118 * (y - .0005)), (a0, .1155 + .118 * y), (a0 + e, .1185 + .118 * y), (a1 - e, .1185 + .118 * y), (a1, .1155 + .118 * y), (a1, .1015 + .118 * (y - .0005)))]
    corner = [(q[0] + bx, q[1], q[2] + bz) for y in (.0005, tall) for q in ring_(y)]
    wet = lambda q: tuple(c_ * tone_ for c_ in mix("#5d4c41", "#d2bba0", smooth((q.y + .03 * noise.noise(q * 14)) / .15)))
    HULL_ = [(6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2), (9, 10, 4, 3), (10, 11, 5, 4), (11, 6, 0, 5), (11, 10, 9, 8, 7, 6)]
    things.mesh(corner, HULL_, "withy", closed=False, colour=wet, uv_all=lambda q: ((math.atan2(q.z - bz, q.x - bx) - a0) * .13 + off, q.y))
    if ear:  # narrower where it stands above the rest
        corner = [(q[0] + bx, q[1], q[2] + bz) for y in (tall - .001, .316) for q in ring_(y)]
        mid_ = [sum(q[j] for q in corner[6:]) / 6 for j in range(3)]
        things.mesh([(lerp(mid_[0], q[0], .74), q[1], lerp(mid_[2], q[2], .74)) if q[1] > .3 else q for q in corner], HULL_, "withy", closed=False, colour=wet, uv_all=lambda q: ((math.atan2(q.z - bz, q.x - bx) - a0) * .13 + off, q.y))
    if ear:
        a = TAU * k / 14
        things.lathe([(.0125, 0), (.0125, .0022), (.0085, .0026)], (bx + math.cos(a) * .1532, .295, bz + math.sin(a) * .1532), "bell_brass", 10, aim(V(math.cos(a), -.12, math.sin(a))), caps=False)
things.lathe([(.104, .030), (0, .030)], (bx, 0, bz), "withy", 14, caps=False)
for y, rad in ((.052, .1249), (.212, .1438)):
    things.lathe([(rad, -.012), (rad + .0035, -.0115), (rad + .0062, .0115), (rad + .0028, .012)], (bx, y, bz), "bell_brass", 28, caps=False, colour="#b59a78")
    for a in (.86, .98):  # where the ends of the hoop are riveted
        things.lathe([(.0052, 0), (.0036, .0022), (0, .0028)], (bx + math.cos(a) * (rad + .0046), y, bz + math.sin(a) * (rad + .0046)), "cast", 6, aim(V(math.cos(a), 0, math.sin(a))), caps=False)
things.lathe([(.1290, .186), (.1250, .1846), (0, .1846)], (bx, 0, bz), "pitch", 20, caps=False, colour="#5a5058")
hoop(things, (bx, .295, bz), .1500, .0068, "line", V(1, 0, 0), V(0, -.34, 1.10), n=18, seg=6, a0=0, a1=math.pi)
for w in (-1, 1):  # knotted, so that it cannot come out
    things.lathe([(.006, -.0125), (.0125, -.0065), (.0125, .0045), (.006, .0105)], (bx + w * .1290, .295, bz), "line", 8, (0, 0, 90), caps=True)
foot, head = V(bx + .33, .075, bz + .40), V(side(-1, 7.55, .10) + .044, 1.06, 7.55)
way_ = (head - foot).normalized()
things.tube([foot, foot.lerp(head, .5) + V(.004, 0, 0), head + way_ * .24], [.0145, .0135, .0125], "withy", seg=8, _smooth=True, colour="#dcc6aa")
things.lathe([(.0150, -.010), (.0205, -.004), (.0215, .030), (.0165, .050), (.0150, .052)], foot + way_ * .02, "cast", 12, aim(way_), caps=False)
for y in (.004, .012, .020):  # served with twine
    things.lathe([(.0212, y), (.0236, y + .004), (.0212, y + .008)], foot + way_ * .02, "line", 12, aim(way_), caps=False, colour="#c9b48e")
flop = random.Random(4)
for k in range(28):  # and spun yarn, a great deal of it, lying as it fell
    a, out = TAU * k / 28 + flop.uniform(-.09, .09), flop.uniform(.105, .185)
    o, w = V(math.cos(a), 0, math.sin(a)), V(-math.sin(a), 0, math.cos(a)) * flop.uniform(-.045, .045)
    low_ = .0052 + .0050 * (k % 3 == 0)
    dye = flop.choice(("#cfc2aa", "#b8aa92", "#a39680", "#ddd2bc"))
    things.curve([foot + way_ * .014 + o * .010, foot + o * .034 - UP * .010 + w * .1, V(foot.x, low_ + .010, foot.z) + o * out * .62 + w * .5, V(foot.x, low_, foot.z) + o * out + w * 1.2, V(foot.x, low_, foot.z) + o * (out + .035) + w * 2.2], [.0056, .0068, .0066, .0060, .0040], "line", seg=4, steps=1,
                 colour=lambda q: mix("#6e6052", dye, smooth(((q - foot).length - .02) / .05) * (.55 + .45 * smooth((.24 - (q - foot).length) / .10))))


def crate(p, at, s, yaw, lid=True):
    """Slats on corner posts, with daylight between them."""
    m = place(at, (0, yaw, 0))
    h = s * .82
    dirt = random.Random(int(s * 1000) + yaw)

    def put(size, x, y, z, mat="deck", bevel=.004, colour="#ffffff"):
        """No two slats are nailed on alike, and what has stood on a wet deck is dark at the foot."""
        slat, off = size[1] > .03 and mat == "deck" and size[1] < h * .5, dirt.uniform(0, 9)
        tilt_ = (0, yaw, dirt.uniform(-.5, .5)) if slat and size[0] > size[2] else (0, yaw, 0)

        def grime(q):
            n1 = noise.noise(Vector((q.x * 9, q.y * 9 + off, q.z * 9)))
            c = mix(colour, "#5c4a40", .75 * smooth((.10 + .05 * n1 - (q.y - at[1])) / .10) * (at[1] < .1))
            return mix(c, "#fff2e0", max(0, .5 * n1))
        p.box(size, tuple(m @ V(x, y + (dirt.uniform(-.0015, .0015) if slat else 0), z)), mat, tilt_, bevel=bevel, colour=grime if mat == "deck" else colour)
    k = s / 2 - .030
    for x in (-1, 1):
        for z in (-1, 1):
            put((.045, h - .01, .045), x * (k - .009), h / 2 - .005, z * (k - .009), bevel=0)
    put((s - .06, .016, s - .06), 0, .030, 0, bevel=0)
    n = 4
    for i in range(n):
        y, hh = (i + .5) * h / n - (.0035 if i == 0 else 0), h / n - (.007 if i == 0 else .014)
        c = ("#f2d2a6", "#d6b48c", "#ffe6c0", "#c6a680")[(i * 3 + int(s * 10)) % 4]
        for q in (-1, 1):
            put((s, hh, .018), 0, y, q * (s / 2 - .009), colour=c, bevel=.003)
            put((.018, hh, s - .038), q * (s / 2 - .009), y, 0, colour=c, bevel=0)
    if lid:
        for i in range(4):
            put((s + .012, .018, s / 4 - .010), 0, h + .002, (i - 1.5) * s / 4, colour=("#ffe2ba", "#dab890", "#f2d2a6", "#cfae88")[i])
    for x in (-1, 1):
        for y in (.055, h - .055):
            put((.040, .034, s + .006), x * (s / 2 - .06), y, 0, "cast", 0)
            for z in (-1, 1):
                bolt(p, tuple(m @ V(x * (s / 2 - .06), y, z * (s / 2 + .003))), .0085, (90 * z, yaw if z > 0 else yaw, 0), "bell_brass")
    # A becket of rope at each end to carry it by.
    for x in (-1, 1):
        e = lambda y, z, out: m @ V(x * (s / 2 + out), h * y, z)
        p.curve([e(.72, -.085, -.004), e(.72, -.085, .012), e(.62, -.070, .026), e(.53, 0, .030), e(.62, .070, .026), e(.72, .085, .012), e(.72, .085, -.004)], .0095, "line", seg=7, steps=3)
    return h + (.011 if lid else 0)


h0 = crate(things, (2.62, 0, 3.55), .60, 11)
crate(things, (2.12, 0, 4.12), .45, -14)
# This one has nothing on it, nor in it.
crate(r.part("top_crate", (2.58, h0 + .002, 3.52), (0, 30, 0), turned=True, loose=True, shatter=dict(of="wood", broken="top_crate_broken", count=30, blow=2.6)), (0, 0, 0), .40, 0)
own = random.Random(5)
gone = r.part("top_crate_broken", (2.58, h0 + .002, 3.52), loose=True)


def broken(at, rot, long, wide, torn, dye, thick=.018, nails=()):
    """A slat, or what is left of it. torn: which of its ends gave way, -1, 1 or both: along the grain, in splinters, and pale where it did."""
    m, off = place(at, rot), own.uniform(0, 9)
    ends = {}
    for s in (-1, 1):
        if s in torn:
            n = 8
            deep = [own.uniform(-.055, -.010) if j % 2 else own.uniform(-.004, .050) for j in range(n + 1)]
            ends[s] = [(s * (long / 2 + deep[j]), (j / n - .5) * wide) for j in range(n + 1)]
        else:
            ends[s] = [(s * long / 2, -wide / 2), (s * long / 2, wide / 2)]
    back = m.inverted()

    def tone(q):
        q = back @ q
        fresh = max((smooth((s * q.x - long / 2 + .075) / .06) for s in torn), default=0)
        return mix(mix(dye, "#6a5648", .35 * smooth(noise.noise(q * 9 + V(off, 0, 0)) * 2)), "#fff0d6", .85 * fresh)
    # The splinters are thinner than the board, some at its face and some at its back.
    line = ends[-1] + ends[1][::-1]
    n, half = len(line), thick / 2
    lift = [(0 if abs(abs(x) - long / 2) < 1e-6 else max(0, (abs(x) - long / 2 + .02) / .07) * half * 1.5) for x, _ in line]
    top = [tuple(m @ V(x, half - (t if j % 4 < 2 else 0), z)) for j, ((x, z), t) in enumerate(zip(line, lift))]
    low = [tuple(m @ V(x, -half + (0 if j % 4 < 2 else t), z)) for j, ((x, z), t) in enumerate(zip(line, lift))]
    grain = lambda q: (lambda k: (k.z + k.y + off * .37, k.x + off))(back @ q)
    solid(gone, [low, top], "deck", smooth=False, colour=tone, uv_all=grain)
    for x, z, up in nails:  # still in it
        a, b = m @ V(x, half * up, z), m @ V(x + .004, (half + .030) * up, z + .003)
        gone.tube([a, a.lerp(b, .6), b], [.0019, .0019, .0008], "cast", seg=4)


DYES = ("#f2d2a6", "#d6b48c", "#ffe6c0", "#c6a680")
for i, slat in enumerate((
        # On the crate it stood on: its floor, a corner that held, and slats across each other.
        ((-.04, .010, -.02), (0, 24, 0), .37, .088, (1,), .016, ()),
        ((.07, .0105, .10), (0, 31, 0), .30, .082, (-1,), .018, ((.11, .02, 1), (.11, -.02, 1))),
        ((-.10, .0290, .06), (0, 112, 0), .33, .070, (1,), .018, ((-.13, .015, 1),)),
        ((.06, .0410, -.03), (0, -12, 4.5), .34, .076, (-1, 1), .018, ()),
        ((.15, .0105, -.13), (0, 80, 0), .16, .080, (-1,), .018, ()),
        # And on the deck, where the rest of it went.
        ((-.62, .0105 - h0, -.32), (0, 40, 0), .36, .078, (1,), .018, ((-.15, .02, 1),)),
        ((-.50, .0105 - h0, -.10), (0, -65, 0), .31, .074, (-1,), .018, ()),
        ((-.70, .0300 - h0, -.19), (0, 8, 3.4), .33, .086, (-1, 1), .018, ()),
        ((-.80, .0105 - h0, .03), (0, 64, 0), .14, .060, (-1, 1), .018, ()))):
    broken(*slat[:5], DYES[i % 4], *slat[5:])
# A corner post with its iron, and one of the rope handles.
post_ = place((-.05, .0412, -.15), (0, -28, 0))
gone.box((.30, .042, .042), tuple(post_.translation), "deck", (0, -28, 0), bevel=.003, colour="#b89878")
gone.box((.034, .003, .040), tuple(post_ @ V(-.10, .0222, 0)), "cast", (0, -28, 0), bevel=0)
bolt(gone, tuple(post_ @ V(-.10, .0235, 0)), .0085, (0, 12, 0), "bell_brass")
gone.curve([(-.44, .0105 - h0, .10), (-.47, .010 - h0, .16), (-.55, .010 - h0, .19), (-.62, .010 - h0, .15), (-.60, .010 - h0, .09), (-.645, .010 - h0, .045)], [.0095, .0095, .0095, .0095, .0095, .0110], "line", seg=7, steps=3)

# The ring, on its board, clamped to the rail.
hz = 8.75
hx = side(-1, hz, .10)
tilt = math.degrees(math.atan2(side(-1, hz + .3, .10) - side(-1, hz - .3, .10), .6))
g = r.part("life_ring", (hx + .037, .84, hz), (0, 90 + tilt, 0), touch=dict(sounds=["rubber_0", "rubber_1"], volume=.25), loose=True)


def buoy(p, c, big, small, bands=4):
    """Cork and canvas, four bands, and a grab line held off it by keepers."""
    c = Vector(c)
    for k in range(bands * 2):
        a0 = TAU * k / (bands * 2) + (.12 if k % 2 else -.20)
        a1 = TAU * (k + 1) / (bands * 2) + (-.12 if k % 2 else .20)      # the white goes on a little way under the red
        hoop(p, c, big, small * (1.0 if k % 2 == 0 else 1.05), "band" if k % 2 else "canvas_white", n=4 if k % 2 else 7, seg=13, a0=a0, a1=a1)
    for k in range(bands):
        a = TAU * (k * 2 + 1.5) / (bands * 2)
        o = V(math.cos(a), math.sin(a), 0)
        hoop(p, c + o * big, small * 1.05 + .0055, .0068, "line", o, V(0, 0, 1), n=13, seg=4)
        # Seized to the grab line, where that passes under it.
        p.lathe([(.0125, -.020), (.0150, -.015), (.0150, .015), (.0125, .020)], c + o * (big + small * 1.12 + .004) + V(0, 0, small * .1), "line", 8, aim(V(-o.y, o.x, 0)), caps=False, colour="#c9a988")
        b = a + TAU / bands
        p.tube([c + V(math.cos(lerp(a, b, i / 8)), math.sin(lerp(a, b, i / 8)), 0) * (big + small * lerp(1.12, .98, math.sin(math.pi * i / 8)) + .028 * math.sin(math.pi * i / 8)) + V(0, 0, small * .1) for i in range(9)], .007, "line", seg=6, caps=False, _smooth=True)


def hook(p, x, foot, top, wall, out, small, rad=.0075):
    """Forged: a plate with two screws, and an arm that comes out of it, goes under the ring and turns up in front, with a knob on its end.
    foot: how high the plate is, top: the underside of the ring, wall and out: how far from the middle of the board both are."""
    y0, z1, rest = foot + .012, wall + .004, top - rad - .001
    plate_ = [(x + math.cos(TAU * k / 20) * .017, foot + math.sin(TAU * k / 20) * .017 + (.017 if k % 20 < 11 and k else -.017 if 11 <= k < 20 else 0)) for k in (0, 2, 4, 6, 8, 10, 11, 13, 15, 17, 19)]
    p.plate(plate_, .0045, (0, 0, wall + .00005), "bell_brass", bevel=.0012)
    for s_ in (-1, 1):
        p.lathe([(.0052, 0), (.0046, .0016), (0, .0026)], (x, foot + s_ * .021, wall + .0043), "bell_brass", 10, (90, 0, 0), caps=False, colour="#b9a27c")
    p.lathe([(.0125, -.001), (.0118, .003), (.0092, .006), (rad, .012)], (x, y0 - .008, z1), "bell_brass", 12, (90, 0, 0), caps=False)
    end = (x, rest + small * .72, wall + out + small * 1.02)
    p.curve([(x, y0 - .008, z1), (x, y0 - .006, z1 + .018), (x, lerp(y0, rest, .62), wall + out * .55), (x, rest, wall + out * .92), (x, rest + .004, wall + out + small * .34), (x, rest + small * .30, wall + out + small * .84), end], [rad * 1.1, rad * 1.05, rad, rad, rad, rad * .92, rad * .86], "bell_brass", seg=7, steps=2)
    p.ball(rad * 1.55, end, "bell_brass", seg=10)


buoy(g, (0, 0, .078), .235, .062)
g.box((.58, .15, .016), (0, .02, .008), "hull", bevel=.004)
for s in (-1, 1):
    hook(g, s * .10, .056, .1365, .016, .062, .062)
    # Straps up the back of the board, that go round the rail.
    beam(g, [(s * .22, -.045, -.0034), (s * .22, .125, -.0034), (s * .22, .139, -.006), (s * .22, .146, -.014)], [(-.014, -.0025), (.014, -.0025), (.014, .0025), (-.014, .0025)], "bell_brass")
    hoop(g, (s * .22, .180, -.037), .0365, .0065, "bell_brass", V(0, 0, 1), UP, n=18, seg=5)

# A creel, for whatever will walk into it.
cx, cz = side(-1, 10.75, .62), 10.75
creel = r.part("creel", (cx, 0, cz), (0, 14, 0), solid=True, touch=dict(sounds=["wood_0", "creak_1"], volume=.4), burn=dict(takes=16, burnt="creel_ash", flame=1.2))
# After those that are still made by hand: a floor of laths, three bows of hazel with the knots left on, laths along them, and a net over
# all of it, with an eye at either end for what walks in and does not find the way out.
own = random.Random(75)
for i in range(6):
    creel.box((.62 + own.uniform(-.010, .010), .016, .052), (own.uniform(-.004, .004), .011, (i - 2.5) * .078), "withy", (0, own.uniform(-.6, .6), 0), bevel=.003, colour=("#ffffff", "#dccdbb", "#f3e4d0")[i % 3])
    for x in (-.29, 0, .29):
        creel.lathe([(.0042, 0), (0, .0016)], (x + own.uniform(-.004, .004), .0188, (i - 2.5) * .078), "cast", 6, caps=False)
arch = lambda x, a, off=0.0: V(x, .035 + math.sin(a) * (.330 + off), -math.cos(a) * (.205 + off))
for x in (-.29, 0, .29):
    creel.box((.034, .024, .456), (x, -.0085 + .0385, 0), "withy", bevel=.004, colour="#e6d6c0")
    bow = [arch(x + .004 * noise.noise(V(x * 9, k * .7, 1)), math.pi * k / 18, .005 * noise.noise(V(x * 9, k * .6, 5))) for k in range(19)]
    creel.tube(bow, [.0112 + .0016 * noise.noise(V(x * 9, k * .9, 9)) for k in range(19)], "withy", seg=7, _smooth=True, colour=lambda q: mix("#d8bc98", "#8d6c4c", smooth(.5 + 1.6 * noise.noise(q * 26))))
    for k in (5, 12):  # where a twig was cut off
        creel.lathe([(.0070, .004), (.0056, .0125), (0, .0135)], bow[k], "withy", 7, aim(arch(0, math.pi * k / 18 + .5) - V(0, .035, 0)), caps=False, colour=lambda q, c=bow[k]: mix("#7a5a3e", "#ecd2a4", smooth(((q - c).length - .0125) / .001)))
for k in (2, 4, 6, 8, 10):
    a = math.pi * k / 12
    creel.tube([arch(x, a, .017 + .002 * math.sin(x * 20 + k)) for x in (-.312, 0, .312)], .0082, "withy", seg=6, ends="round", _smooth=True, colour="#dcc4a4")
    for x in (-.29, 0, .29):  # tied down with a few turns
        out = (arch(0, a) - V(0, .035, 0)).normalized()
        creel.tube([arch(x, a, .0275) + V(-.010, 0, 0), arch(x, a, .004) + V(-.012, 0, 0), arch(x, a, .002) + V(.012, 0, 0), arch(x, a, .0275) + V(.010, 0, 0), arch(x, a, .0285)], .0030, "line", seg=3, caps=False, _smooth=True)
# The net: diamonds, over the bows and under the laths.
for turn in (-1, 1):
    for k in range(-3, 9):
        path = []
        for j in range(13):
            x = -.30 + .12 * (k + j * turn / 3)
            if -.301 <= x <= .301:
                path.append(arch(x, math.pi * j / 12, .0085))
        if len(path) > 1:
            creel.tube(path, .0028, "line", seg=3, caps=False, _smooth=True)
for s in (-1, 1):
    # Its ends are closed with a net too, that is drawn in to a ring, and the ring is stayed to the one across from it.
    rim_n = [arch(s * .292, math.pi * (k + .5) / 8, -.004) for k in range(8)] + [V(s * .292, .026, z) for z in (.10, -.10)]
    eye_ = V(s * .135, .165, 0)
    toward = [math.atan2(q.y - eye_.y, q.z) for q in rim_n]
    ring_at = lambda a: eye_ + V(0, math.sin(a) * .058, math.cos(a) * .058)
    for k, (q, a) in enumerate(zip(rim_n, toward)):
        a2, q2 = toward[(k + 1) % 10], rim_n[(k + 1) % 10]
        m_ = (q.lerp(ring_at(a), .5) + q2.lerp(ring_at(a2), .5)) / 2
        creel.tube([q, m_, ring_at(a)], .0026, "line", seg=3, caps=False)
        creel.tube([q2, m_, ring_at(a2)], .0026, "line", seg=3, caps=False)
    hoop(creel, eye_, .058, .0062, "line", V(0, 0, 1), UP, n=18, seg=5)
    for a in (.5, 2.6, 4.7):
        if s > 0:
            creel.tube([ring_at(a), ring_at(a) - V(.27, 0, 0)], .0024, "line", seg=3, caps=False)

f.ash(r, (cx, .001, cz), .34, 3, "creel_ash")
rib_ = r.part("creel_ribs", (cx, 0, cz), (0, 14, 0), parent=r.parts[-1], loose=True)
for x, a0, a1 in ((-.27, 0, 5), (-.02, 7, 12), (.26, 0, 8)):  # hoops go last
    rib_.tube([(x, .012 + math.sin(math.pi * k / 12) * .33, -math.cos(math.pi * k / 12) * .205) for k in range(a0, a1 + 1)], [.012 if a0 else .012 - .0014 * k for k in range(a1 - a0 + 1)][:: -1 if a0 else 1], "charred", seg=5)

# Belaying pins, in a board on the rail. A ship has forty of them, all within reach of anybody who has had enough.
pz = 11.62
px = side(-1, pz, .10)
lean = math.degrees(math.atan2(side(-1, pz + .3, .10) - side(-1, pz - .3, .10), .6))
rack = r.part("pin_rail", (px, 0, pz), (0, lean, 0), touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
rack.box((.085, .042, .46), (.078, .93, 0), "hull", bevel=.006)
for z in (-.19, .19):
    rack.curve([(.045, .905, z), (.0, .925, z), (-.036, .985, z), (-.036, 1.03, z), (0, 1.056, z), (.036, 1.03, z), (.042, .952, z)], .007, "bell_brass", seg=5, steps=2)
for z in (-.10, .02, .12):
    rack.lathe([(.014, .0002), (.026, .0004), (.024, .0035), (.0145, .0035)], (.080, .951, z), "bell_brass", 12, caps=False)
for z in (-.10, .12):
    pin = r.part("belaying_pin", tuple(place((px, 0, pz), (0, lean, 0)) @ V(.080, .9555, z)), loose=True, touch=dict(sounds=["wood_0"], volume=.25),
                 grab=dict(name="Belaying pin", mass=.6, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, -.17, 0], radius=.06, sounds=["wood_0", "wood_1"], home_after=90))
    def held(q):
        """Dark in the turned lines and where the rope has burnt it, pale and polished where hands go."""
        lines_ = max(0, 1 - abs(q.y - .0328) / .0006)
        rope_ = smooth(1 - abs(q.y - .006) / .016) * .7 + .55 * smooth(1 - abs(q.y + .055) / .028) + .25 * smooth((-.20 - q.y) / .05)
        return mix(mix("#f0dcc6", "#fff0da", smooth((q.y - .08) / .03)), "#7d5a40", min(1, rope_ + .8 * lines_))
    # Turned from one piece: a straight shank, a shoulder that it stands on, and a grip that swells to fill the hand.
    pin.lathe([(0, -.2520), (.0050, -.2514), (.0090, -.2490), (.0116, -.2445), (.0126, -.2370), (.0130, -.2200), (.0130, -.0012), (.0136, -.0002), (.0200, 0), (.0212, .0014), (.0214, .0045), (.0208, .0072), (.0190, .0084), (.0168, .0092),
               (.0156, .0130), (.0149, .0210), (.0148, .0320), (.0139, .0328), (.0148, .0336), (.0154, .0480), (.0167, .0640), (.0184, .0820), (.0200, .1000), (.0209, .1160), (.0208, .1290), (.0194, .1415), (.0166, .1515), (.0124, .1583), (.0066, .1622), (0, .1634)],
              (0, 0, 0), "turned", 20, caps=False, colour=held, soft_to=50)
    # A lanyard through the grip, so that it stays in the ship.
    pin.lathe([(.0052, 0), (.0060, .0008), (.0036, .0014)], (.0186, .134, 0), "bell_brass", 8, (0, 0, -78), caps=False)
    pin.lathe([(.0052, 0), (.0060, .0008), (.0036, .0014)], (-.0186, .134, 0), "bell_brass", 8, (0, 0, 78), caps=False)
    pin.curve([(.0165, .134, 0), (.0290, .1400, .002), (.0270, .1700, .006), (.0040, .1840, .008), (-.0210, .1740, .006), (-.0290, .1430, .002), (-.0165, .134, 0)], .0026, "line", seg=4, steps=2)
    pin.lathe([(.0030, -.0085), (.0062, -.0045), (.0062, .0045), (.0030, .0085)], (.0010, .1845, .008), "line", 7, (0, 0, 84), caps=False, colour="#d8c096")

# Glass floats in their nets, hung off the rail to dry: bottle glass, thick and full of bubbles, one green and one of brown bottles.
# What light there is stays in them, so they have a little of their own.
r.mat("float_glass", "#2c8f68", shader="Glass", alpha=.58, gloss=.95, glow="#2aa878", power=.17)
r.mat("float_amber", "#a85a14", shader="Glass", alpha=.58, gloss=.95, glow="#d07818", power=.17)
def netted(p, c, rad, mat="line", n=6, rows=5):
    """A net round a ball, as it is made: cords that start from a ring at the top and are knotted to their neighbours in rows, so that
    it is all diamonds, and drawn together underneath."""
    low, high = math.pi * .085, math.pi * .93
    knot = lambda j, k: (lerp(low, high, j / rows), TAU * k / n)
    on = lambda b, a, off=.0028: c + V(math.cos(a) * math.sin(b), math.cos(b), math.sin(a) * math.sin(b)) * (rad + off)
    for k in range(n):
        for turn in (-.5, .5):
            path = []
            for j in range(rows + 1):
                b, a = knot(j, k + turn * j)
                if j:
                    b0, a0 = knot(j - 1, k + turn * (j - 1))
                    path.append(on((b + b0) / 2, (a + a0) / 2))
                path.append(on(b, a))
            p.tube(path, .0036, mat, seg=3, caps=False, _smooth=True)
    for j in range(1, rows):
        for k in range(n):
            b, a = knot(j, k + (j % 2) * .5)
            p.lathe([(0, -.0100), (.0074, -.0040), (.0074, .0040), (0, .0100)], on(b, a, .0036), mat, 6, aim(V(-math.sin(a), .35, math.cos(a))), caps=False, colour="#ead2ac")
    p.lathe([(.0060, .0085), (.0100, .0055), (.0100, -.0010), (.0060, -.0040)][::-1], c + UP * (rad + .0015), mat, 9, caps=False)
    hoop(p, on(low, 0) * 0 + c + UP * math.cos(low) * (rad + .0022), math.sin(low) * (rad + .0022), .0040, mat, V(1, 0, 0), V(0, 0, 1), n=14, seg=5)
    end = c - UP * math.cos(high) * -1 * (rad + .0022)
    p.lathe([(.010, .012), (.0125, .004), (.0100, -.006), (.0055, -.011)][::-1], end, mat, 8, caps=False)
    for k in range(5):  # and what was left of the cord
        a = TAU * k / 5
        p.tube([end - UP * .008, end + V(math.cos(a) * .008, -.024, math.sin(a) * .008), end + V(math.cos(a) * .013, -.042 - .010 * (k % 3), math.sin(a) * .013)], [.0032, .0034, .0024], mat, seg=4, caps=False)


for i, zz in enumerate((13.18, 13.68)):
    x = side(-1, zz, .10)
    rad, glass_ = (.105, .080)[i], ("float_glass", "float_amber")[i]
    left = r.part("glass_float_broken", (x + .034, 1.045, zz), loose=True)
    q = r.part("glass_float", (x + .034, 1.045, zz), swing=dict(sounds=["float_0", "float_1"], volume=.35, stiffness=20), loose=True, shatter=dict(open=True, count=26, blow=1.6, broken=left.name, shardcolour=("#4fb48c", "#d08a3c")[i]))
    hang_, low_ = V(.024, 0, 0), -.22 - rad
    top_ = low_ + rad + .008
    for p in (q, left):
        # Made fast round the rail with two turns, and the end put under.
        for k in (-.0055, .0055):
            hoop(p, (-.034, -.025, k), .036, .0055, "line", V(1, 0, 0), UP, n=18, seg=5 if p is q else 4)
        p.lathe([(.0075, -.014), (.0098, -.009), (.0098, .009), (.0075, .014)], (.006, -.040, 0), "line", 8, caps=False)
        p.tube([(.002, -.030, 0), (.010, -.060, 0), (hang_.x, -.12, 0), (hang_.x, top_, 0)], .005, "line", seg=5)
    # The net, with nothing to be round about any more, and the bits that it kept.
    slack = lambda j, k: V(.024 + math.cos(TAU * k / 5 + i) * rad * (0, .26, .40, .30, .05)[j] * (1 + .25 * math.sin(k * 5 + j)), (top_, low_ + rad * .42, low_ - rad * .10, low_ - rad * .62, low_ - rad * 1.22)[j], math.sin(TAU * k / 5 + i) * rad * (0, .26, .40, .30, .05)[j])
    for k in range(5):
        for turn in (-.5, .5):
            left.tube([slack(j, k + turn * j) for j in range(5)], .0033, "line", seg=3, caps=False, _smooth=True)
        for j in (1, 2, 3):
            left.lathe([(0, -.0090), (.0066, 0), (0, .0090)], slack(j, k + (j % 2) * .5), "line", 5, (20 * k, 40 * j, 0), caps=False, colour="#ead2ac")
    slivers(left, (.024, low_ - rad * 1.02, 0), (.014, .014), 5, glass_, random.Random(i), .045, .005)
    c = V(hang_.x, low_, 0)
    q.lathe([(rad * math.sin(math.pi * b / 16), -rad * math.cos(math.pi * b / 16)) for b in range(17)], tuple(c), glass_, 32, caps=False)
    # It is as thick as a finger is, and thicker underneath.
    q.lathe([(rad * .92 * math.sin(math.pi * b / 8), -rad * .92 * math.cos(math.pi * b / 8) + rad * .02) for b in range(8, -1, -1)], tuple(c), glass_, 18, caps=False)
    # Where the pipe was broken off the glass is closed with a gather of its own, pressed on with a stamp. It looks out between the cords,
    # at whoever comes by.
    o_, k = V(math.sin(1.86), math.cos(1.86), 0), rad / .105
    q.lathe([(.0250 * k, -.0045), (.0244 * k, .0012), (.0210 * k, .0042), (.0165 * k, .0034), (.0145 * k, .0014), (.0105 * k, .0014), (.0080 * k, .0032), (0, .0036)], c + o_ * rad, glass_, 18, aim(o_), caps=False)
    bubbles = random.Random(20 + i)
    for _ in range(9):  # caught in it when it was blown
        b, a, s_ = bubbles.uniform(.5, 2.3), bubbles.uniform(.5, TAU - .5), bubbles.uniform(.0014, .0034)
        o_ = V(math.cos(a) * math.sin(b), math.cos(b), math.sin(a) * math.sin(b))
        q.lathe([(s_, 0), (s_ * .7, s_ * .55), (0, s_ * .8)], c + o_ * (rad + .0002), "tin", 5, aim(o_), caps=False, scale=(1, 1, 1.6), colour=("#bfeedd", "#f2d9a4")[i])
    for k in range(7):  # and what had moved in by the time it was found
        b, a, s_ = math.pi * .70 + bubbles.gauss(0, .13), 2.2 + bubbles.gauss(0, .22), bubbles.uniform(.0050, .0095)
        o_ = V(math.cos(a) * math.sin(b), math.cos(b), math.sin(a) * math.sin(b))
        q.lathe([(s_, -.001), (s_ * .58, s_ * .78), (s_ * .34, s_ * .74), (0, s_ * .34)], c + o_ * rad, "barnacle", 7, aim(o_), caps=False, colour=lambda p_, o_=o_, s_=s_, c=c, rad=rad: mix("#ffffff", "#5b524a", smooth(((s_ * .5) - ((p_ - c).dot(o_) - rad)) / (s_ * .2)) if (p_ - c - o_ * (p_ - c).dot(o_)).length < s_ * .1 else 0))
    netted(q, c, rad)

# The moon has everything the lamps have not: edges, the tops of the rails, one side of the trees. Out of doors a light is as strong as
# its reach says, which look.py does not know: hence look.
r.light((-19, 18.2, 42.5), "#aebfff", .95, 190, "spot", rot=(24.6, 150.6, 0), angle=58, bulb=.5, look=330)

# And under the pier, where it is darkest, the sea has a little light of its own.
for x, z in ((4.0, 8.4), (-4.0, 6.4), (-3.9, 12.6), (3.7, 14.6)):
    r.light((x, -.72, z), "#8d86dc", .9, 3.4, bulb=.4)

# Rocks the piles were driven between, and what grows on them.
for i in range(11):
    s = -1 if i % 2 else 1
    zz = -.6 + i * 1.8
    x = side(s, zz) + s * rng.uniform(.45, 1.7)
    if s == 1 and 6.6 < zz < 11.8:
        x += 1.9
    rad = rng.uniform(.32, .55)
    weed.rock(rad, (x, -1.33, zz), "reef_rock", (1.2, .75 if i % 3 else .98, 1), .62, 3 if s == 1 and 6 < zz < 12 else 2, soft_to=80, colour=lambda q: mix(mix("#26382f", "#5f6f52", smooth((q.y + 1.12) / .10)), "#a8a49c", smooth((q.y + 1.02) / .12) * (.6 + .4 * noise.noise(q * 6))))
    for k in range(3):
        a = k * 2.2 + i
        flora.tuft(weed, (x + math.sin(a) * rad * .5, -1.36 + rad * .50, zz + math.cos(a) * rad * .5), rng.uniform(.55, 1.0), leafy, blades=5, colour="#12484a", tip="#3fae93")
        for m in range(5):  # and thin ones among them
            b_, s_ = rng.uniform(0, 360), rng.uniform(.45, .95)
            flora.leaf(weed, (x + math.sin(a) * rad * .5 + rng.uniform(-.10, .10), -1.38 + rad * .50, zz + math.cos(a) * rad * .5 + rng.uniform(-.10, .10)), (-rng.uniform(62, 88), b_, 0), s_, s_ * .055, leafy, "#0f4044", bend=rng.uniform(.3, .9), fold=0, tip="#5fc2a0", nu=1, nv=3)

f.home_mat(r, (0, .002, 1.7), 0, "velvet_blue", "bell_brass")
r.spawn((0, .05, 1.7), 0)
r.spot("sound", (0, -1, 9), clip="loop_sea", volume=.25, reach=40, near=14)
r.spot("sound", (0, -.6, 8), name="harbour", clip="TheKeelhouse/loop_harbour", volume=.45, reach=24, near=6)
r.spot("sound", (4.8, 0, 9), clip="loop_wind", volume=.18, reach=30, near=8, pitch=.8)
r.spot("bits", (0, 1.5, 9), of="fireflies", size=[16, 4, 20], colour="#7fe8ff", rate=5)
r.spot("probe", (0, 1.8, 8), size=[60, 20, 60], open=True)
r.air(ambient="#6a5f8e", fog=AIR, density=.016, bounds=((0, 3, 8.5), (16, 12, 24)), edge=3)

# On the landing: rope, coiled by somebody who knows how, and a ring for people who fall off buildings.
p = r.part("porch_rope", (-1.38, 0, -.50), porch=True, solid=True, touch=dict(sounds=["bag_0", "bag_1"], volume=.4))
coil(p, 0, 0, .21, thick=.024, tail=-1.2, second=False)
b = r.part("porch_ring", (1.38, 0, -.46), (0, 184, 0), porch=True, touch=dict(sounds=["rubber_0", "rubber_1"], volume=.3))
b.lathe([(.17, 0), (.17, .020), (.13, .032), (.045, .040), (.032, .060), (.026, .92), (.040, .93), (.040, .95), (0, .985)], (0, 0, -.02), "marine", 24, caps=False)
b.box((.46, .12, .022), (0, .62, .014), "hull", bevel=.005)
for s in (-1, 1):
    hook(b, s * .09, .594, .520 + .1046, .025, .075, .064)
buoy(b, (0, .520, .100), .205, .064)
r.spot("bunny", (1.7, .01, 2.75), (0, -140, 0))
line_ = r._line


def cut_off():
    """Who looks down into the sea sees through it to the evening behind. So what stands in it ends a hand's breadth under the
    surface. Last of all, or the kit would give every cut end an inside, and nobody can look into those."""
    line_()
    for p in (reef, beards, weed, iron, moor):
        bmesh.ops.bisect_plane(p.bm, geom=p.bm.verts[:] + p.bm.edges[:] + p.bm.faces[:], plane_co=V(0, -1.13 - p.at[1], 0), plane_no=UP, clear_inner=True)
    # And the far side of the trees: a face that looks away from every place where anybody can be.
    eyes = [V(x, y, z) for x in (-6.4, 0, 6.5) for y in (.2, 4) for z in (-3, 3, 8, 13, 18.5)]
    reef.bm.normal_update()
    away = [f_ for f_ in reef.bm.faces if all((e - v.co).dot(f_.normal) < 0 for e in eyes for v in f_.verts)]
    print("[keelhouse] faces of far trees that nobody can see:", len(away))
    bmesh.ops.delete(reef.bm, geom=away, context="FACES")
    # Then what other things stand in front of, wherever one is: on the boards, over a rail, in the boat.
    stand = [V(mid(z) + k * wide(z), y, z) for z in (-1, 1, 3, 5, 7, 9, 11, 13, 15, 16.6) for k in (-1.12, -.6, 0, .6, 1.12) for y in (.15, 1.1, 1.75, 2.9)] + [V(x, y, z) for x in (3.9, 4.6, 5.3) for y in (-.45, .2, .9) for z in (7.4, 9.1, 10.8)]
    stand += [V(x, y, z) for x in (-6.4, 0, 6.4) for y in (.5, 1.65) for z in (-1.1, 3.7, 8.5, 13.3, 18.1)]  # and where only a camera goes
    solid_, faces_ = [], []
    for p in (deck, iron, reef):
        start = len(solid_)
        p.bm.verts.index_update()
        solid_ += [v.co.copy() for v in p.bm.verts]
        faces_ += [[start + v.index for v in f_.verts] for f_ in p.bm.faces]
    tree = BVHTree.FromPolygons(solid_, faces_)
    for p in (deck, iron, reef, weed):
        gone_ = []
        for f_ in p.bm.faces:
            n_, c_ = f_.normal, f_.calc_center_median()
            looks = [e for e in stand if (e - c_).dot(n_) > -.02]
            looks.sort(key=lambda e: (e - c_).length)
            see = False
            own_ = [v.co for v in f_.verts]
            for q in (c_, *(c_.lerp(g, .94) for g in own_), *(c_.lerp((g + h_) / 2, .94) for g, h_ in zip(own_, own_[1:] + own_[:1])), *(c_.lerp(g, .5) for g in own_)):
                q = q + n_ * .001
                for e in looks:
                    d = e - q
                    if tree.ray_cast(q, d.normalized(), d.length)[0] is None:
                        see = True
                        break
                if see:
                    break
            if not see:
                gone_.append(f_)
        print("[keelhouse] and behind something else:", p.name, len(gone_))
        bmesh.ops.delete(p.bm, geom=gone_, context="FACES")


r._line = cut_off
r.save()
