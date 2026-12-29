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
from kit import GRAIN, Room, mix, place

import bmesh
from mathutils import Matrix, Vector, noise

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


def pillow(p, m, size, mat, thick=.17, n=7, piping=None):
    """A stuffed square on the frame m, its seam round the middle."""
    w, h = size

    def side(k):
        def at(u, v):
            a, b = (2 * u - 1) * k, 2 * v - 1
            fat = max(0, (1 - a ** 4) * (1 - b ** 4)) ** .5
            pull = 1 - .10 * (a * a * (1 - b * b) + b * b * (1 - a * a)) * (1 if abs(a) > .99 or abs(b) > .99 else .8)
            dent = 1 - .10 * math.exp(-8 * (a * a + (b - .55) ** 2))
            return m @ V(a * w / 2 * pull, b * h / 2 * pull, k * thick / 2 * fat * dent)
        return at
    # sheet faces +y for u along x and v along z; here u is along x and v along y, so the front is -z.
    p.sheet(lambda u, v: side(1)(1 - u, v), n, n, mat)
    p.sheet(lambda u, v: side(-1)(1 - u, v), n, n, mat)
    if piping:
        edge = [(i / n, 0) for i in range(n)] + [(1, i / n) for i in range(n)] + [(1 - i / n, 1) for i in range(n)] + [(0, 1 - i / n) for i in range(n + 1)]
        p.tube([side(1)(u, v) for u, v in edge], .007, piping, seg=4, caps=False)


def coil(p, x, z, rad=.28, thick=.022, tail=0, second=True):
    """Rope laid down flat, round and round into the middle, by somebody who knows how. The end has an eye in it."""
    at = lambda a, q, y=0: V(x + math.cos(a) * q, thick + y, z + math.sin(a) * q)
    pts, a, q = [at(tail - 1.15 + .23 * i, rad + thick * 2 + .30 * (1 - i / 5) ** 1.7) for i in range(5)], tail, rad + thick * 2
    while q > thick * 2.2:
        pts.append(at(a, q))
        step = .30 if q > .15 else .45 if q > .08 else .7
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
    seams.sheet(lambda u, v: (lerp(x0, x1, u), low(lerp(x0, x1, u)), z + (v - .5) * .0205), n, 1, "pitch",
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
            wet_.sheet(lambda u, v: (x + (2 * u - 1) * a * 1.5, .0012, zb + (2 * v - 1) * .136), 36, 10, "puddle", uv_scale=(1, 1), sway=film)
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
        weed.lathe([(s, -.003), (s * .52, s * .78), (0, s * .42)], at, "barnacle", 6, aim(out + V(o.uniform(-.2, .2), o.uniform(-.1, .3), o.uniform(-.2, .2))), caps=False,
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
        bolt(iron, (x + math.sin(a) * .059, .011, z + math.cos(a) * .059), .010, (0, i * 23, 0))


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
flags.sheet(lambda u, v: pen + V(.012 + 1.7 * u, -.10 * u + (v - .5) * .42 * (1 - .93 * u) + .05 * math.sin(u * 7), .10 * (math.sin(u * 8 + .5) - math.sin(.5))), 14, 2, "flag", colour="#cf4619", sway=lambda q: min(1, (q.x - pen.x) / 1.2) * 1.6)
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

        def at(u, v, tail=0):
            return q + d * ((u - .5) * size) - UP * (.004 + size * 1.05 * v) + out * (.022 * math.sin(u * 5 + i) * v)
        hang = lambda p_, q=q: .1 + .9 * max(0, min(1, (q.y - p_.y) / size))
        if i % 3 == 0:
            flags.sheet(lambda u, v: at(u, v * (1 - .32 * (1 - abs(2 * u - 1)))), 6, 3, "flag", colour=c, sway=hang)
        elif i % 3 == 1:
            for h0, h1, cc in ((0, .5, c), (.5, 1, e)):
                flags.sheet(lambda u, v: at(u, lerp(h0, h1, v)), 4, 2, "flag", colour=cc, sway=hang)
        else:
            for h0, h1, cc in ((0, .34, c), (.34, .67, e), (.67, 1, c)):
                flags.sheet(lambda u, v: at(lerp(h0, h1, u), v), 2, 3, "flag", colour=cc, sway=hang)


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
    p = r.part("lamp_post", (x, 0, z), solid=True)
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
    for y in (-.25, -.36):
        hoop(l, (0, y, 0), .107, .0045, "iron", V(1, 0, 0), V(0, 0, 1), n=18, seg=3)
    for k in range(6):
        a = TAU * k / 6
        # Both ends are inside something, the upper one between the two skins of the cap.
        l.tube([(math.cos(a) * .107, -.177, math.sin(a) * .107), (math.cos(a) * .107, -.425, math.sin(a) * .107)], .0045, "iron", seg=5, caps=False)
    l.lathe([(0, -.492), (.016, -.482), (.024, -.462), (.112, -.442), (.118, -.430), (.112, -.416), (0, -.414)], (0, 0, 0), "iron", 24, caps=False)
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
            u0, v0, us, vs_ = .18, (.36, .62)[i == 6], .62, .105
            a.sheet(lambda u, v: V(*roof_(u0 + us * (1 - u), v0 + vs_ * v)) - UP * .0045, 3, 2, "sail", uv_all=lambda q: (q.z, q.x), colour=("#7a2620", "#a99c82")[i == 6])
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
pb = r.part("photo_board", tuple(AW @ V(0, 1.58, -1.185)), (0, 88, 0), turned=True, lm=.6)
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
pl = r.part("photo_lamp", tuple(AW @ V(0, 1.58, -1.185)), (0, 88, 0), turned=True)
hoop(pl, (0, 2.95 - 1.58, -.015), .036, .008, "bell_brass", V(0, 0, 1), UP, n=12, seg=5)
pl.curve([(0, 1.335, -.01), (0, 1.12, .02), (0, .80, .10), (0, .72, .22), (0, .66, .245)], .009, "bell_brass", seg=7, steps=3)
pl.lathe([(0, .012), (.020, .008), (.030, -.010), (.058, -.052), (.052, -.050), (.026, -.014), (0, -.010)][::-1], (0, .66, .245), "bell_brass", 16, (24, 0, 0), caps=False)
pl.ball(.021, (0, .641, .2365), "lantern_glow", seg=8)
r.light(tuple(AW @ V(0, 2.16, -.86)), "#ffd9ae", 2.0, 3.4, bulb=.06)
r.spot("pictures", tuple(AW @ V(0, 1.58, -1.185 + .0125)), (0, 88, 0), name="photo", size=[1.28, .72])

# -- under the first, a table for the crew --------------------------------------------------------------------
TABLE = place((-1.95, 0, 5.2), (0, 6, 0))
t = r.part("crew_table", (-1.95, 0, 5.2), (0, 6, 0), solid=True)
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
    t.lathe([(0, .400), (.158, .398), (.180, .404), (.184, .418), (.180, .431), (.172, .433)], (x, 0, z), "teak", 28, caps=False)

    def cushion(u, v, x=x, z=z, i=i):
        """Stuffed tight, and drawn down to a button in the middle by twelve pleats."""
        b, k = TAU * u, 1 - v
        pleat = .5 - .5 * math.cos(b * 12)
        up = .432 + .062 * (1 - k ** 5) ** .5 - .026 * math.exp(-(k / .16) ** 2) - .009 * (1 - pleat) ** 2 * smooth(k * 5) * smooth((.93 - k) / .3)
        q = .183 * k + (.006 * math.sin(math.pi * min(1, (1 - k) * 6)) if k > .83 else 0)
        return x + math.cos(b) * q, up, z - math.sin(b) * q
    t.sheet(cushion, 36, 5, cloth, soft_to=50)
    t.ball(.014, (x, .4745, z), "bell_brass", (1, .5, 1), 10)
    for k in range(20):
        b = TAU * k / 20
        t.lathe([(.006, 0), (0, .004)], (x + math.cos(b) * .1835, .4205, z + math.sin(b) * .1835), "bell_brass", 5, aim(V(math.cos(b), 0, math.sin(b))), caps=False)
    legs = [math.radians(a + 45 + 90 * k) for k in range(4)]
    at = lambda b, y: V(x + math.sin(b) * lerp(.205, .120, y / .41), y, z + math.cos(b) * lerp(.205, .120, y / .41))
    for b in legs:
        t.tube([at(b, y) for y in (0, .015, .040, .15, .165, .18, .402)], [.014, .0165, .0115, .0135, .018, .0135, .014], "cast", seg=8, _smooth=True)
    hoop(t, (x, .165, z), lerp(.205, .120, .165 / .41), .0085, "bell_brass", V(1, 0, 0), V(0, 0, 1), n=20, seg=5)
    q = TABLE @ V(x, .505, z)
    r.spot("seat", tuple(q), (0, a + 186, 0), name="stool")


def tankard(p, yaw, drink=None):
    """Tin, with a rolled lip and a strap for a handle."""
    p.lathe([(.037, 0), (.0412, .003), (.0405, .012), (.0415, .090), (.0430, .094), (.0405, .0965), (.0385, .090), (.0375, .010), (0, .008)], (0, 0, 0), "tin", 24, caps=False)
    for y in (.022, .076):
        p.lathe([(.0402, y - .004), (.0428, y), (.0402, y + .004)], (0, 0, 0), "bell_brass", 24, caps=False)
    a = math.radians(yaw)
    d, s = V(math.sin(a), 0, math.cos(a)), V(math.cos(a), 0, -math.sin(a))
    path = [d * k + UP * y for k, y in ((.0405, .080), (.058, .082), (.071, .070), (.072, .050), (.062, .032), (.0405, .026))]
    fine = []
    for i in range(len(path) - 1):
        p0, p1, p2, p3 = path[max(i - 1, 0)], path[i], path[i + 1], path[min(i + 2, len(path) - 1)]
        fine += [.5 * ((2 * p1) + (p2 - p0) * k + (2 * p0 - 5 * p1 + 4 * p2 - p3) * k * k + (3 * p1 - p0 - 3 * p2 + p3) * k ** 3) for k in (0, .5)]
    fine.append(path[-1])
    rings = []
    for i, q in enumerate(fine):
        w = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        o = w.cross(s)
        rings.append([q + s * .0065 + o * .0018, q - s * .0065 + o * .0018, q - s * .0065 - o * .0018, q + s * .0065 - o * .0018])
    solid(p, rings, "tin")
    if drink:
        p.lathe([(.0381, .0775), (0, .0775)], (0, 0, 0), drink, 24, caps=False)


r.mat("grog", "#6a2f16", gloss=.9)
for i, (x, z) in enumerate([(.22, .20), (-.26, -.24), (-.14, .36)]):
    at = tuple(TABLE @ V(x, .7415, z))
    m = r.part("grog", at, edible=dict(drink=True, stages=[f"grog_dry{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Grog"))
    tankard(m, 70 * i, "grog")
    e = r.part("grog_dry", at, loose=True)
    tankard(e, 70 * i)
j = r.part("jug", tuple(TABLE @ V(.05, .7415, -.06)), (0, 30, 0), touch=dict(sounds=["tink_0", "tink_2"], volume=.4), loose=True)
j.lathe([(.060, 0), (.068, .003), (.082, .040), (.084, .080), (.070, .130), (.052, .165), (.050, .185), (.060, .212), (.062, .216), (.058, .217), (.047, .188), (.047, .165), (.064, .130), (.077, .080), (.074, .040), (.060, .014), (0, .012)], (0, 0, 0), "tin", 24, caps=False)
j.lathe([(.0825, .061), (.0868, .068), (.0868, .084), (.0795, .093)], (0, 0, 0), "peel", 24, caps=False)
j.curve([(0, .190, -.050), (0, .205, -.085), (0, .170, -.115), (0, .110, -.108), (0, .072, -.081)], [.008, .008, .009, .008, .007], "tin", seg=8, steps=4)
j.lathe([(.0555, .150), (0, .152)], (0, 0, 0), "grog", 24, caps=False)

# -- under the second, somewhere to lie and look up ---------------------------------------------------------------
BED = place((1.77, 0, 13.6), (0, -96, 0))
bed = r.part("berth", (1.77, 0, 13.6), (0, -96, 0), solid=True)
for sx in (-1, 1):
    for sz in (-1, 1):
        x, z = sx * 1.21, sz * .81
        tall = .92 if sz < 0 else .335
        bed.lathe([(.030, 0), (.040, .010), (.043, .03), (.034, .055), (.046, .075), (.050, .095), (.050, tall - .05), (.042, tall - .035), (.050, tall - .015), (.036, tall + .01), (.040, tall + .03), (0, tall + .06)], (x, 0, z), "hull", 10, caps=False)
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


def mattress(p, w, d, y0, y1, mat, piping):
    """Two faces and a boxed side, piped along both edges, tufted."""
    def face(u, v):
        a, b = 2 * u - 1, 2 * v - 1
        tuft = sum(math.exp(-((a * w / 2 - tx) ** 2 + (b * d / 2 - tz) ** 2) / .0085) for tx in (-.84, -.28, .28, .84) for tz in (-.38, .20))
        return (a * w / 2, y1 + .018 * ((1 - a ** 8) * (1 - b ** 6)) ** .5 - .020 * min(1, tuft), b * d / 2)
    p.sheet(face, 25, 14, mat)
    for sx, sz in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        def wall(u, v):
            k = (2 * u - 1)
            puff = .014 * math.sin(math.pi * v)
            return (k * w / 2 * -sz, lerp(y0, y1, 1 - v), sz * (d / 2 + puff)) if sz else (sx * (w / 2 + puff), lerp(y0, y1, 1 - v), k * d / 2 * sx)
        p.sheet(lambda u, v: wall(1 - u, v), 12, 4, mat)
    for y in (y0 + .008, y1):
        c = .02
        ring = [(-w / 2 + c, -d / 2), (w / 2 - c, -d / 2), (w / 2, -d / 2 + c), (w / 2, d / 2 - c), (w / 2 - c, d / 2), (-w / 2 + c, d / 2), (-w / 2, d / 2 - c), (-w / 2, -d / 2 + c), (-w / 2 + c, -d / 2)]
        p.tube([(x, y, z) for x, z in ring], .009, piping, seg=6, caps=False)
    for tx in (-.84, -.28, .28, .84):
        for tz in (-.38, .20):
            p.ball(.013, (tx, y1 + .002, tz), piping, (1, .5, 1), 8)


mattress(bed, 2.34, 1.54, .325, .485, "cream", "stripe")
# A quilt, folded in three at the foot, and thick. Its stripes go across it.
STRIPES = ("#e2cfa8", "#98302a", "#e2cfa8", "#e2cfa8", "#27506c", "#e2cfa8")
for i in range(3):
    y, k = .521 + i * .043, i * .014

    def fold(u, v, y=y, k=k, i=i):
        a = TAU * u
        x = math.copysign(abs(math.cos(a)) ** .5, math.cos(a)) * (.25 - k + .008 * math.sin(v * 11 + i * 2))
        puff = .0225 * math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) * (.86 + .14 * abs(math.sin(v * math.pi * 7)))
        return (.84 + x, y + puff + .005 * math.sin(v * 8 + i) * (i > 0), (v - .5) * (1.48 - .03 * i) + .012 * math.sin(a * 2 + i))
    n = 14
    for k_ in range(n):
        rows = [[Vector(fold(1 - j / 14, lerp(k_, k_ + 1, t) / n)) for j in range(14)] for t in (0, .5, 1)]
        for end, row in ((0, 0), (n - 1, -1)):  # closed with a point, a little in
            if k_ == end:
                rows.insert(0 if row == 0 else 3, [sum(rows[row], Vector()) / 14] * 14)
        solid(bed, rows, "quilt", caps=False, soft_to=60, colour=STRIPES[(k_ + i) % 6])
for i, (c, x, sz) in enumerate((("velvet_blue", -.88, .52), ("stripe", -.36, .46), ("cream", .14, .50), ("velvet_green", .60, .44))):
    tilt = 24 + 3 * (i % 2)
    m = place((x, .500 + sz / 2 * math.cos(math.radians(tilt)) * .96, -.81 + .10 + sz / 2 * math.sin(math.radians(tilt)) * .9), (-tilt, 7 * (i - 1.5), 5 * (-1) ** i))
    pillow(bed, m, (sz, sz), c, .19, 7, "bell_brass" if c != "cream" else "stripe")
bed.lathe([(0, -.33), (.055, -.325), (.092, -.30), (.098, 0), (.092, .30), (.055, .325), (0, .33)], (-1.06, .590, .16), "stripe", 20, (90, 0, 0), caps=False)
for w in (-.45, .45):
    q = BED @ V(w * 1.1, .53, .18)
    r.spot("seat", tuple(q), (0, -96, 0), name="berth", lie=True, text="Lie back")

# -- the watch bell --------------------------------------------------------------------------------------------------
bx, bz = side(-1, 12.4, .42), 12.4
bp = r.part("bell_post", (bx, 0, bz), solid=True)
stander(bp, 2.02, .13)
bp.curve([(.02, 1.50, 0), (.10, 1.80, 0), (.26, 1.95, 0), (.50, 1.985, 0), (.60, 1.975, 0)], [.022, .022, .024, .024, .018], "marine", seg=10, steps=5)
bp.tube([(.03, 1.96, 0), (.40, 1.972, 0)], .012, "marine", seg=8)
hoop(bp, (.165, 1.825, 0), .070, .010, "marine", n=18, seg=6)
bp.lathe([(.034, -.018), (.034, .018)], (.48, 1.982, 0), "marine", 14, (0, 0, 90))
hoop(bp, (.48, 1.940, 0), .026, .008, "iron", V(0, 1, 0), V(0, 0, 1), n=16, seg=7)
b = r.part("watch_bell", (bx + .48, 1.920, bz), swing=dict(sounds=["bell_deep"], volume=1, reach=40, stiffness=14, damping=.7, push=45, cooldown=.6))
hoop(b, (0, -.020, 0), .027, .008, "bell_brass", V(1, 0, 0), UP, n=16, seg=7)
b.lathe([(.022, -.078), (.022, -.044), (.012, -.038)], (0, 0, 0), "bell_brass", 14, caps=False)
b.lathe([(0, -.070), (.058, -.074), (.084, -.090), (.096, -.118), (.102, -.170), (.114, -.230), (.136, -.290), (.170, -.338), (.196, -.360), (.200, -.370), (.192, -.376), (.176, -.366), (.150, -.336), (.122, -.290), (.102, -.230), (.090, -.170), (.082, -.120), (.060, -.092), (0, -.088)][::-1], (0, 0, 0), "bell_brass", 28, caps=False)
for y, rad in ((-.128, .0975), (-.300, .1435), (-.312, .1520)):
    b.lathe([(rad - .001, y - .004), (rad + .004, y), (rad - .001, y + .004)], (0, 0, 0), "bell_brass", 28, caps=False)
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
               touch=dict(sounds=[f"chime_{i % 6}"], volume=.5, pitch=.02, burst="stars", burstcolour="#a8e4ff", count=14))
    LAPPETS = 8

    def bell(u, v, k=1.0, lift=0.0):
        """From the top to the hem, which is cut in lappets and turns under."""
        a = TAU * u
        lobe = abs(math.sin(a * 6))
        th = math.pi * .5 * min(1, v / .86)
        q, h = math.sin(th) ** .86, math.cos(th) ** .9 * .74
        if v > .86:
            w = (v - .86) / .14
            q, h = 1 - .07 * w * w, -(.05 + .10 * lobe) * w
        rib = 1 + .018 * math.cos(a * 12) * smooth(v * 1.6)
        return (math.cos(a) * q * s * k * rib, (h + lift) * s * k, -math.sin(a) * q * s * k * rib)
    round_ = 24 if i < 4 else 18  # the others keep their distance
    j.sheet(lambda u, v: bell(u, v), round_, 6, "jelly_skin")
    j.sheet(lambda u, v: bell(1 - u, .12 + .80 * v, .84, .02), round_, 4, "jelly")
    j.sheet(lambda u, v: bell(1 - u, .30 * v, .84, .02), 12, 1, "jelly")
    # Four pink horseshoes show through the top.
    for k in range(4):
        a0 = TAU * k / 4 + .3
        c, o, w = V(math.cos(a0), 0, math.sin(a0)), None, V(-math.sin(a0), 0, math.cos(a0))
        pts = []
        for b in (math.radians(v) for v in range(-130, 131, 52)):
            q = c * s * (.36 - .15 * math.cos(b)) + w * s * .16 * math.sin(b)
            # They lie on the inner bell, under the outer one.
            pts.append(q + UP * s * (.03 + .622 * max(0, 1 - (q.length / s / .84) ** 2.33) ** .45))
        j.tube(pts, [s * .022] + [s * .040] * (len(pts) - 2) + [s * .022], "jelly_heart", seg=4)
        # And a frilled arm hangs from under each.
        bend = rng.uniform(-.4, .4)

        def arm(u, v, c=c, w=w, bend=bend, k=k):
            q = 2 * u - 1
            wide_ = s * (.15 * (1 - v) ** .7 + .012) * (1 + .22 * math.sin(v * 15 + q * 2))
            curl = s * .10 * math.sin(v * 7 + k * 1.7) * v
            return c * (s * (.13 + .10 * v) + curl + s * .05 * q * math.sin(v * 19)) + w * (q * wide_ + s * bend * v * v * .5) + UP * s * (.42 - 2.0 * v)
        j.sheet(arm, 2, 14 if i < 4 else 10, "jelly")
    for k in range(LAPPETS):
        a = TAU * (k + .5) / LAPPETS + .02
        q = s * .972
        ln = rng.uniform(1.5, 2.7)
        w = rng.uniform(-.25, .25)
        j.curve([(math.cos(a) * q, -s * .015, math.sin(a) * q), (math.cos(a + w) * q * .98, -s * ln * .4, math.sin(a + w) * q * .98), (math.cos(a - w) * q * .84, -s * ln * .75, math.sin(a - w) * q * .84), (math.cos(a + w * .5) * q * .80, -s * ln, math.sin(a + w * .5) * q * .80)],
                [.006, .0045, .003, .0012], "jelly", seg=3, steps=3 if i < 2 else 2, caps=False)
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
boat = r.part("boat", AFLOAT, (0, 8, 0), idle=dict(bob=[0, .05, 0], rock=[1.4, 0, 2.6], period=5.5), solid=True)
STRAKES = 6
lap = []
for i in range(STRAKES):
    lap += [(i / STRAKES, .012), ((i + 1) / STRAKES, .001)]
for s in (-1, 1):
    flip = lambda q: V(q.x * s, q.y, q.z)
    order = (lambda u: u) if s == 1 else (lambda u: 1 - u)
    for lo, hi, mat in ((0, len(lap) - 3, "hull"), (len(lap) - 3, len(lap) - 1, "cream_paint")):
        boat.sheet(lambda u, v: flip(rib(v * .995, *lap[lo + round((1 - order(u)) * (hi - lo))])), hi - lo, 14, mat, spin_uv=True, smooth=True)
    boat.sheet(lambda u, v: flip(rib(v * .985, order(u), -.022)), 10, 16, "teak", spin_uv=True, colour=lambda q: mix("#6e5a50", "#d8c4b2", smooth((q.y - .1) / .5)))
    line = [flip(rib(v / 16 * .985, 1, -.008)) for v in range(17)]
    beam(boat, line, rect(.052, .036, -.012, .008), "teak")
    for v in (.16, .30, .44, .58, .70, .81):
        boat.tube([flip(rib(v, u / 7, -.026)) for u in range(1, 8)], .011, "teak", seg=5, caps=False, colour="#fff0dc")
    # Rowlocks.
    q = flip(rib(.47, 1, -.008))
    boat.box((.05, .02, .12), tuple(q + UP * .030), "teak", bevel=.005)
    boat.cyl(.010, .05, tuple(q + UP * .036), "bell_brass", seg=8)
    hoop(boat, q + UP * .118, .036, .0075, "bell_brass", V(0, 0, 1), UP, n=12, seg=6, a0=math.pi * .92, a1=math.pi * 2.08)
# Transom, stem and keel.
ring_ = [rib(.004, u / 10, .002) for u in range(11)]
board = [(q.x, q.y) for q in ring_] + [(-q.x, q.y) for q in ring_[:0:-1]]
boat.plate(board, .034, (0, 0, -LONG / 2 - .012), "teak", bevel=0)
boat.box((.90, .036, .060), (0, sheer(0) + .012, -LONG / 2 + .008), "teak", bevel=.008)
stem = [V(0, keel(v) - .012, (v - .5) * LONG) for v in (.03, .3, .6, .74, .84, .91, .96)] + [V(0, .42, LONG * .492), V(0, .60, LONG * .505), V(0, .80, LONG * .515)]
beam(boat, stem[:-3] + stem[-3:], [(-.018, -.045), (.018, -.045), (.022, .02), (-.022, .02)], "teak")
for v, w in ((.06, .30), (.30, .24), (.56, .24), (.815, .22)):
    y = .43
    half = min(breadth(max(.01, v - w / 2 / LONG), y - .035), breadth(v + w / 2 / LONG, y - .035)) + .008
    boat.box((half * 2, .032, w), (0, y - .016, (v - .5) * LONG), "teak", bevel=.007, spin_uv=False)
    for s in (-1, 1):
        boat.box((.03, .12, .05), (s * (half - .028), y - .090, (v - .5) * LONG), "teak", (0, 0, s * -24), bevel=.005)
for i in range(5):
    x = (i - 2) * .128
    span = [v / 60 for v in range(3, 52) if breadth(v / 60, .185) > abs(x) + .062]
    z0, z1 = (min(span) - .5) * LONG, (max(span) - .5) * LONG
    boat.box((.114, .018, z1 - z0), (x, .205, (z0 + z1) / 2), "deck", bevel=.004, colour=("#d8d0c8", "#b0a49a", "#c8beb4")[i % 3])
for z in (-1.0, -.1, .7):
    boat.box((2 * breadth(z / LONG + .5, .186) + .01, .022, .04), (0, .186, z), "teak", bevel=0)
for s in (-1, 1):
    # An oar down either side, over the thwarts.
    a, b_ = V(s * .30, .449, -1.42), V(s * .17, .449, 1.18)
    d = (b_ - a).normalized()
    boat.tube([a, a + d * .02, a + d * .16, a + d * .20, a + d * 1.9, a + d * 2.05], [.012, .017, .017, .022, .021, .018], "cream_paint", seg=10)
    boat.tube([a + d * k for k in (.86, .88, 1.10, 1.12)], [.0215, .0245, .0245, .0215], "leather", seg=12)
    x = UP.cross(d).normalized()
    blade = []
    for k, w, t_ in ((1.95, .020, .018), (2.10, .046, .012), (2.30, .070, .008), (2.55, .074, .006), (2.62, .060, .005)):
        c = a + d * k
        blade.append([c + x * w * math.cos(m) + UP * t_ * math.sin(m) for m in (TAU * n_ / 10 for n_ in range(10))])
    solid(boat, blade, "peel")
hoop(boat, (0, .66, LONG * .505 + .034), .026, .006, "bell_brass", V(1, 0, 0), UP, n=14, seg=6)
boat.curve([(0, .636, LONG * .505 + .036), (-.10, .42, LONG * .52), (-.26, .16, LONG * .50), (-.36, -.12, LONG * .47)], .013, "rope", seg=6, steps=4)
boat.curve([(.18, .222, .95), (.05, .232, .86), (-.12, .222, .92), (-.16, .232, 1.06), (-.02, .245, 1.12), (.13, .240, 1.04), (.10, .250, .92), (-.04, .255, .95)], .013, "rope", seg=6, steps=4)
for zz in (.30, .56):
    q = place(AFLOAT, (0, 8, 0)) @ V(0, .455, (zz - .5) * LONG)
    r.spot("seat", tuple(q), (0, 8, 0), name="thwart", on="boat", text="Sit in the boat")
# The line that holds her: round the post three times, over the edge, and slack into the water.
moor = r.part("mooring", lm=.2)
x, z = BOLLARDS[1]
turns = [V(x + math.cos(k * TAU / 14) * .096, .085 + .036 * k / 14, z + math.sin(k * TAU / 14) * .096) for k in range(30)]
moor.tube(turns, .016, "rope", seg=6)
moor.curve([turns[0], V(x + .13, .06, z + .08), V(side(1, z + .22) - .03, .021, z + .20), V(side(1, z + .26) + .045, -.03, z + .27), V(side(1, z + .3) + .08, -.42, z + .33), V(side(1, z + .3) + .22, -1.02, z + .44), V(side(1, z + .3) + .40, -1.30, z + .56)], .016, "rope", seg=6, steps=4)
for zz in (8.62, 9.6):
    x = side(1, zz) + .10
    moor.lathe([(0, -.66), (.05, -.65), (.075, -.60), (.080, -.42), (.075, -.24), (.05, -.19), (0, -.18)], (x, 0, zz), "rope", 12, caps=False)
    for y in (-.56, -.42, -.28):
        hoop(moor, (x, y, zz), .080, .009, "line", V(1, 0, 0), V(0, 0, 1), n=12, seg=3)
    moor.curve([(x, -.19, zz), (x - .01, -.06, zz), (x - .06, .012, zz), (x - .22, .012, zz)], .010, "line", seg=6, steps=3)
    hoop(moor, (x - .25, .010, zz), .032, .009, "bell_brass", V(1, 0, 0), V(0, 0, 1), n=14, seg=6)

# -- the odds and ends of a pier ----------------------------------------------------------------------------------------------
things = r.part("pier_things", solid=True)
coil(things, 2.42, 2.30, tail=2.4)


# Somebody has been swabbing down, and got as far as here.
bx, bz = side(-1, 7.02, .50), 7.02
things.lathe([(0, .012), (.112, .012), (.112, .0005), (.118, .0005), (.146, .27), (.134, .27), (.112, .06), (0, .058)], (bx, 0, bz), "withy", 16, caps=False, colour=lambda q: mix("#6b594c", "#c9b299", smooth(q.y / .16)))
for y, rad in ((.055, .1235), (.205, .1392)):
    things.lathe([(rad, -.012), (rad + .0045, -.011), (rad + .0070, .011), (rad + .0026, .012)], (bx, y, bz), "bell_brass", 20, caps=False, colour="#b59a78")
things.lathe([(.1275, .185), (0, .186)], (bx, 0, bz), "pitch", 16, caps=False, colour="#3a3540")
hoop(things, (bx, .245, bz), .147, .0065, "line", V(1, 0, 0), V(0, -.42, .91), n=14, seg=5, a0=0, a1=math.pi)
for w in (-1, 1):
    things.lathe([(.016, -.008), (.016, .008), (0, .010)], (bx + w * .142, .240, bz), "bell_brass", 8, (0, 0, -90 * w), caps=False)
foot, head = V(bx + .33, .075, bz + .40), V(side(-1, 7.55, .10) + .044, 1.06, 7.55)
way_ = (head - foot).normalized()
things.tube([foot, foot.lerp(head, .5) + V(.004, 0, 0), head + way_ * .24], [.0145, .0135, .0125], "withy", seg=8, _smooth=True, colour="#dcc6aa")
things.lathe([(.017, -.02), (.024, -.012), (.024, .035), (.016, .045)], foot + way_ * .02, "line", 10, aim(way_), caps=False)
for k in range(15):
    a, out = TAU * k / 15 + .2 * (k % 3), .10 + .05 * ((k * 7) % 5) / 4
    o = V(math.cos(a), 0, math.sin(a))
    things.curve([foot + way_ * .01 + o * .013, foot + o * .035 - UP * .012, foot * 1 + o * out * .8 - UP * (foot.y - .016), foot + o * out * 1.35 - UP * (foot.y - .010) + V(-o.z, 0, o.x) * .03 * (k % 3 - 1)], [.0085, .0105, .0105, .0075], "rope", seg=4, steps=2, colour="#b3a896")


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
for i, (x, y, z, yaw, tilt) in enumerate(((-.05, .011, -.10, 20, 0), (.06, .013, .09, -35, 0), (-.02, .036, .00, 70, 5), (.08, .058, -.03, 10, -9), (-.12, .050, .07, 118, 7),
                                          (-.60, .012 - h0, -.30, 40, 0), (-.52, .013 - h0, -.10, -65, 0), (-.72, .034 - h0, -.16, 12, 6))):
    long = own.uniform(.24, .38)
    gone.box((long, .018, .085), (x, y, z), "deck", (0, yaw, tilt), bevel=0, taper=own.uniform(.8, 1), colour=("#ffffff", "#dcc4b6", "#efdccd", "#cdb5a8")[i % 4])
    e = place((x, y, z), (0, yaw, tilt))
    for q in (-.024, .008):  # a torn end
        gone.mesh([tuple(e @ V(long / 2 - .004, k, q)) for k in (.0085, -.0085)] + [tuple(e @ V(long / 2 + own.uniform(.03, .07), 0, q + .012))] + [tuple(e @ V(long / 2 - .004, k, q + .026)) for k in (.0085, -.0085)],
                  [(0, 2, 3), (4, 2, 1), (1, 2, 0), (3, 2, 4)], "deck", closed=False, colour="#f0dcc8")

# The ring, on its board, clamped to the rail.
hz = 8.75
hx = side(-1, hz, .10)
tilt = math.degrees(math.atan2(side(-1, hz + .3, .10) - side(-1, hz - .3, .10), .6))
g = r.part("life_ring", (hx + .037, .84, hz), (0, 90 + tilt, 0), touch=dict(sounds=["squeak", "bell_deep"], volume=.25), loose=True)


def buoy(p, c, big, small, bands=4):
    """Cork and canvas, four bands, and a grab line held off it by keepers."""
    c = Vector(c)
    for k in range(bands * 2):
        a0 = TAU * k / (bands * 2) + (.12 if k % 2 else -.20)
        a1 = TAU * (k + 1) / (bands * 2) + (-.12 if k % 2 else .20)      # the white goes on a little way under the red
        hoop(p, c, big, small * (1.0 if k % 2 == 0 else 1.08), "band" if k % 2 else "canvas_white", n=5, seg=12, a0=a0, a1=a1)
    for k in range(bands):
        a = TAU * (k * 2 + 1.5) / (bands * 2)
        o = V(math.cos(a), math.sin(a), 0)
        hoop(p, c + o * big, small * 1.07, .008, "line", o, V(0, 0, 1), n=12, seg=4)
        b = a + TAU / bands
        p.tube([c + V(math.cos(lerp(a, b, i / 8)), math.sin(lerp(a, b, i / 8)), 0) * (big + small * lerp(1.12, .98, math.sin(math.pi * i / 8)) + .028 * math.sin(math.pi * i / 8)) + V(0, 0, small * .1) for i in range(9)], .007, "line", seg=6, caps=False, _smooth=True)


buoy(g, (0, 0, .078), .235, .062)
g.box((.58, .15, .016), (0, .02, .008), "hull", bevel=.004)
for s in (-1, 1):
    g.curve([(s * .10, .150, .016), (s * .10, .124, .045), (s * .10, .118, .10), (s * .10, .160, .152)], .007, "bell_brass", seg=6, steps=3)
    g.box((.03, .20, .012), (s * .10, .13, .013), "bell_brass", bevel=.002)
    hoop(g, (s * .22, .180, -.037), .036, .007, "bell_brass", V(0, 0, 1), UP, n=14, seg=5)

# A creel, for whatever will walk into it.
cx, cz = side(-1, 10.75, .62), 10.75
creel = r.part("creel", (cx, 0, cz), (0, 14, 0), solid=True, touch=dict(sounds=["wood_0", "creak_1"], volume=.4), burn=dict(takes=16, burnt="creel_ash", flame=1.2))
for i in range(5):
    creel.box((.62, .018, .055), (0, .012, (i - 2) * .092), "withy", bevel=.003)
for x in (-.29, 0, .29):
    creel.box((.03, .022, .44), (x, .032, 0), "withy", bevel=.003)
    creel.tube([(x, .035 + math.sin(math.pi * k / 12) * .33, -math.cos(math.pi * k / 12) * .205) for k in range(13)], .011, "withy", seg=7)
for k in range(1, 12):
    a = math.pi * k / 12
    creel.tube([(-.30, .035 + math.sin(a) * .335, -math.cos(a) * .209), (.30, .035 + math.sin(a) * .335, -math.cos(a) * .209)], .0045 if k % 3 else .009, "rope" if k % 3 else "withy", seg=5)
for x in (-.22, -.145, -.072, .072, .145, .22):
    creel.tube([(x, .035 + math.sin(math.pi * k / 8) * .335, -math.cos(math.pi * k / 8) * .209) for k in range(9)], .0045, "line", seg=3, caps=False)
for s in (-1, 1):
    for k in range(6):
        a = math.pi * (k + .5) / 6
        creel.tube([(s * .29, .035 + math.sin(a) * .325, -math.cos(a) * .20), (s * .16, .16 + math.sin(a) * .05, -math.cos(a) * .06)], .004, "line", seg=4)
    hoop(creel, (s * .16, .175, 0), .062, .007, "line", V(0, 0, 1), UP, n=14, seg=5)

f.ash(r, (cx, .001, cz), .34, 3, "creel_ash")
rib_ = r.part("creel_ribs", (cx, 0, cz), (0, 14, 0), parent=r.parts[-1], loose=True)
for x, a0, a1 in ((-.27, 0, 5), (-.02, 7, 12), (.26, 0, 8)):  # hoops go last
    rib_.tube([(x, .012 + math.sin(math.pi * k / 12) * .33, -math.cos(math.pi * k / 12) * .205) for k in range(a0, a1 + 1)], [.012 if a0 else .012 - .0014 * k for k in range(a1 - a0 + 1)][:: -1 if a0 else 1], "charred", seg=5)

# Belaying pins, in a board on the rail. A ship has forty of them, all within reach of anybody who has had enough.
pz = 11.62
px = side(-1, pz, .10)
lean = math.degrees(math.atan2(side(-1, pz + .3, .10) - side(-1, pz - .3, .10), .6))
rack = r.part("pin_rail", (px, 0, pz), (0, lean, 0))
rack.box((.085, .042, .46), (.078, .93, 0), "hull", bevel=.006)
for z in (-.19, .19):
    rack.curve([(.045, .905, z), (.0, .925, z), (-.036, .985, z), (-.036, 1.03, z), (0, 1.056, z), (.036, 1.03, z), (.042, .952, z)], .007, "bell_brass", seg=5, steps=2)
for z in (-.10, .02, .12):
    rack.lathe([(.014, .0002), (.026, .0004), (.024, .0035), (.0145, .0035)], (.080, .951, z), "bell_brass", 12, caps=False)
for z in (-.10, .12):
    pin = r.part("belaying_pin", tuple(place((px, 0, pz), (0, lean, 0)) @ V(.080, .9555, z)), loose=True, touch=dict(sounds=["wood_0"], volume=.25),
                 grab=dict(name="Belaying pin", mass=.6, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, -.17, 0], radius=.06, sounds=["wood_0", "wood_1"], home_after=90))
    pin.lathe([(0, -.252), (.009, -.249), (.0125, -.235), (.0128, 0), (.0185, .003), (.0190, .010), (.0150, .022), (.0165, .060), (.0205, .105), (.0195, .138), (.0120, .156), (0, .161)], (0, 0, 0), "teak", 12, caps=False)

# Glass floats in their nets, hung off the rail to dry.
r.mat("float_glass", "#5fb8a4", shader="Glass", alpha=.42, gloss=.95)
for i, zz in enumerate((13.35, 13.66)):
    x = side(-1, zz, .10)
    rad = (.105, .080, .095)[i]
    left = r.part("glass_float_broken", (x + .034, 1.045, zz), loose=True)
    q = r.part("glass_float", (x + .034, 1.045, zz), swing=dict(sounds=["tink_0", "glass_0"], volume=.35, stiffness=20), loose=True, shatter=dict(open=True, count=26, blow=1.6, broken=left.name, shardcolour="#8fd8c8"))
    hoop(q, (-.034, -.025, 0), .036, .006, "line", V(1, 0, 0), UP, n=14, seg=5)
    low_ = -.22 - rad
    q.tube([(0, -.030, 0), (.004, -.12, 0), (.004, low_ + rad * 1.10, 0)], .005, "line", seg=5)
    c = V(.004 + .02, low_, 0)
    # The net, with nothing to be round about any more, and the bits that it kept.
    hoop(left, (-.034, -.025, 0), .036, .006, "line", V(1, 0, 0), UP, n=10, seg=4)
    left.tube([(0, -.030, 0), (.004, -.12, 0), (.004, low_ + rad * 1.10, 0)], .005, "line", seg=4)
    for k in range(7):
        a, w_ = TAU * k / 7 + i, rad * (.16 + .10 * (k % 3))
        left.tube([V(.004, low_ + rad * 1.10, 0), V(.004 + math.cos(a) * w_ * .6, low_ + rad * .3, math.sin(a) * w_ * .6), V(.004 + math.cos(a + .4) * w_, low_ - rad * .5, math.sin(a + .4) * w_), V(.004, low_ - rad * 1.25, 0)], .0028, "line", seg=3, caps=False)
    slivers(left, (.004, low_ - rad * 1.12, 0), (.016, .016), 5, "float_glass", random.Random(i), .045, .005)
    q.ball(rad, tuple(c), "float_glass", seg=18)
    for k in range(5):
        for turn in (-1, 1):
            q.tube([c + V(math.cos(a) * math.sin(b), math.cos(b), math.sin(a) * math.sin(b)) * (rad + .003) for b, a in ((math.pi * m / 7, TAU * k / 5 + turn * m * .38) for m in range(8))], .0028, "line", seg=3, caps=False)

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
    weed.rock(rad, (x, -1.33, zz), "reef_rock", (1.2, .75, 1), .62, 3 if s == 1 and 6 < zz < 12 else 2, colour=lambda q: mix(mix("#26382f", "#5f6f52", smooth((q.y + 1.12) / .10)), "#a8a49c", smooth((q.y + 1.02) / .12) * (.6 + .4 * noise.noise(q * 6))))
    for k in range(3):
        a = k * 2.2 + i
        flora.tuft(weed, (x + math.sin(a) * rad * .5, -1.36 + rad * .50, zz + math.cos(a) * rad * .5), rng.uniform(.55, 1.0), leafy, blades=7, colour="#12484a", tip="#3fae93")

f.home_mat(r, (0, .002, 1.7), 0, "velvet_blue", "bell_brass")
r.spawn((0, .05, 1.7), 0)
r.spot("sound", (0, -1, 9), clip="loop_sea", volume=.25, reach=40, near=14)
r.spot("sound", (0, -.6, 8), name="harbour", clip="TheKeelhouse/loop_harbour", volume=.45, reach=24, near=6)
r.spot("sound", (4.8, 0, 9), clip="loop_wind", volume=.18, reach=30, near=8, pitch=.8)
r.spot("bits", (0, 1.5, 9), of="fireflies", size=[16, 4, 20], colour="#7fe8ff", rate=5)
r.spot("probe", (0, 1.8, 8), size=[60, 20, 60], open=True)
r.air(ambient="#6a5f8e", fog=AIR, density=.016, bounds=((0, 3, 8.5), (16, 12, 24)), edge=3)

# On the landing: rope, coiled by somebody who knows how, and a ring for people who fall off buildings.
p = r.part("porch_rope", (-1.38, 0, -.50), porch=True, solid=True)
coil(p, 0, 0, .21, thick=.024, tail=-1.2, second=False)
b = r.part("porch_ring", (1.38, 0, -.46), (0, 184, 0), porch=True, touch=dict(sounds=["squeak", "bell_deep"], volume=.3))
b.lathe([(.17, 0), (.17, .020), (.13, .032), (.045, .040), (.032, .060), (.026, .92), (.040, .93), (.040, .95), (0, .985)], (0, 0, -.02), "marine", 24, caps=False)
b.box((.46, .12, .022), (0, .62, .014), "hull", bevel=.005)
for s in (-1, 1):
    b.curve([(s * .09, .640, .030), (s * .09, .610, .060), (s * .09, .606, .115), (s * .09, .655, .178)], .008, "bell_brass", seg=7, steps=3)
    b.box((.03, .09, .010), (s * .09, .67, .028), "bell_brass", bevel=.002)
buoy(b, (0, .520, .100), .205, .064)
r.spot("bunny", (1.7, .01, 2.75), (0, -140, 0))
line_ = r._line


def cut_off():
    """Who looks down into the sea sees through it to the evening behind. So what stands in it ends a hand's breadth under the
    surface. Last of all, or the kit would give every cut end an inside, and nobody can look into those."""
    line_()
    for p in (reef, beards, weed, iron, moor):
        bmesh.ops.bisect_plane(p.bm, geom=p.bm.verts[:] + p.bm.edges[:] + p.bm.faces[:], plane_co=V(0, -1.13 - p.at[1], 0), plane_no=UP, clear_inner=True)


r._line = cut_off
r.save()
