"""The beach in the group's picture, for Ceri: jump into the picture and you are standing in it.

It is Whisky Bay, at Wilsons Promontory in Victoria, from photographs of the real one: granite the size of cars with
orange lichen on it, one rock balanced on another, wet sand, and scrub down to the edge of it. A sandy track goes round
through the bush behind. Seen from where people land it is laid out as the picture is. Nothing of the game's is here.
There is no door. The frame on the sand leads back; its picture, Textures/hall_c.jpg, is what the picture in the hall sees:
scripts/room.sh Commons --as-is --look --view -22.1,1.6,0:-10,2.0,0:84"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import flora
import furniture as f
from kit import Room, mix, place, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

r = Room("BigWalk", seed=1859)
r.rig["doorless"] = True
rng = r.random
TAU = math.tau

r.mat("beach_sand", "#ffffff", tex="shore", tile=1.6, gloss=.10, relief=.8)
r.mat("wet_sand", "#ffffff", tex="shore", tile=1.6, gloss=.80, relief=.12)
r.mat("granite", "#ffffff", tex="granite", tile=1.5, gloss=.14, relief=.9)
r.mat("far_scrub", "#ffffff", tex="scrub", tile=9, gloss=.05, relief=1.4, wrap=.3)
r.mat("scrub_heart", "#ffffff", tex="scrub", tile=.62, gloss=.04, relief=.8)
r.mat("bush", "#ffffff", tex="bush_cut", cutout=.45, gloss=.2, wrap=.8, sway=.045, twosided=True, relief=False)
r.mat("foam", "#ffffff", tex="foam_cut", cutout=.42, gloss=.25, twosided=True, relief=False)
r.mat("gum_bark", "#ffffff", tex="skim", tile=1.1, gloss=.2, relief=.6)
r.mat("weathered", "#ffffff", tex="planks", tile=1.3, gloss=.12, relief=1.0)
r.mat("wombat_fur", "#ffffff", tex="teddy", tile=.34, gloss=.06, relief=1.0, wrap=.7)
r.mat("feather", "#ffffff", gloss=.3, wrap=.4)
r.mat("towelling", "#ffffff", tex="cloth", tile=.3, gloss=.05, wrap=.6, relief=.8)
r.mat("shell", "#ffffff", gloss=.6, wrap=.4)
r.mat("cooler", "#ffffff", gloss=.5)
r.mat("sea", shader="Water", colour="#4fa7a4", alpha=.55, props={"_Deep": "#0f4a5c@0.93", "_WaveSize": 4.2, "_WaveHeight": .30, "_WaveSpeed": .5})
r.mat("breaker", "#3f8f8c", gloss=.85, wrap=.6)
r.mat("sky_coast", shader="Sky", props={"_Top": "#3f78b0*0.95", "_Middle": "#7fb0cf*1.0", "_Low": "#dfe3dc*1.05", "_Curve": 1.3, "_BakeBoost": .62,
                                        "_Clouds": "#fff4e6*1.0@0.55", "_CloudScale": 1.7, "_CloudSpeed": .006})
r.mat("hall_view", shader="Painting", tex="hall", glow="#ffffff", power=.5, gloss=.35)

# -- the lie of the land ---------------------------------------------------------------------------------
SEA = -.62
TRACK = [(5.2, -1.6), (6.6, -4.4), (8.9, -7.4), (9.4, -10.8), (6.6, -14.0), (1.4, -15.2), (-4.0, -14.2), (-7.9, -11.2), (-8.9, -7.4), (-7.0, -4.0), (-5.0, -1.4)]
walk = [Vector((q.x, 0, q.z)) for q in through([(x, 0, z) for x, z in TRACK], 0, 6)[0]]


def ease(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def shore(x):
    """Where the water stops, at each x. The bay goes away to the right, to the foot of the hill."""
    return 11.6 + .55 * math.sin(x * .33) + .25 * math.sin(x * .9 + 1) + .016 * max(0, x - 5) ** 2


def off_track(x, z):
    q = Vector((x, 0, z))
    best = 99
    for a, b in zip(walk, walk[1:]):
        d = b - a
        t = max(0, min(1, (q - a).dot(d) / d.length_squared))
        best = min(best, (a + d * t - q).length)
    return best


def level(x, z, near=None):
    d = shore(x) - z
    y = SEA + .056 * d - .012 * max(0, d - 9)
    y += .15 * math.exp(-((z + .72) / .42) ** 2) * ease((2.1 - abs(x)) / 1.1)         # sand blown against the frame
    inland = ease((d - 12) / 9)
    y += 1.75 * inland + .035 * noise.noise(Vector((x * .8, z * .8, 3)))
    if inland > 0:
        near = off_track(x, z) if near is None else near
        y += inland * ((.16 + .26 * ease((near - .5) / 1.8)) * noise.noise(Vector((x * .22, z * .22, 9))) + ease((near - .7) / 1.6) * (.26 + .22 * noise.noise(Vector((x * .6, z * .6, 5)))))
        y -= .62 * math.exp(-((x - .6) / 1.9) ** 2 - ((z + 15.1) / 2.2) ** 2)      # a gully, for the boardwalk to cross
    return y


SAND, PATH, WET, LITTER = "#fbe6bf", "#ecd5ac", "#b3966c", "#94794f"


def sand_colour(q):
    d = shore(q.x) - q.z
    c = mix(WET, SAND, ease((d - 1.2) / 3.4))
    inland = ease((d - 13) / 5)
    if inland > 0:
        k = ease((off_track(q.x, q.z) - .5 + .35 * noise.noise(q * 1.3)) / .7)
        c = mix(c, mix(PATH, LITTER, k), inland)
    return mix(c, "#ffffff", .05 + .07 * noise.noise(q * .7))


X0, X1 = -24, 28
ground = r.part("beach", solid=True, lm=.8)


def strip(a, b, nv, mat):
    def at(u, v):
        x = X0 + (X1 - X0) * u
        z = shore(x) - (a + (b - a) * v)
        return x, level(x, z), z
    # v goes inland, so u has to go the other way for it to face up
    ground.sheet(lambda u, v: at(1 - u, v), 84, nv, mat, colour=sand_colour)


strip(-9, 2.0, 16, "wet_sand")
strip(2.0, 36, 66, "beach_sand")

# -- sea and sky ------------------------------------------------------------------------------------------------
r.sky(125, "sky_coast", .62, (0, -8, 12), segments=40)
r.part("water", (0, SEA, 40), water=dict(deep=1.2, volume=.5, size=[60, .12, 60]), loose=True).sheet(lambda u, v: ((u - .5) * 150, 0, (v - .5) * 100), 8, 8, "sea", uv_scale=(1, 1))


def ribbon(p, d0, d1, x0, x1, n, lift, mat="foam", rep=4.2, wander=0.0, seed=0):
    """Foam that follows the shore. The picture's foot is the edge that got furthest up the beach."""
    def at(u, v):
        x = x0 + (x1 - x0) * (1 - u)
        w = wander * noise.noise(Vector((x * .35, seed, 2)))
        d = d0 + (d1 - d0) * (1 - v) + w
        z = shore(x) - d
        return x, max(level(x, z, 9), SEA) + lift, z
    p.sheet(at, n, 5, mat, uv_scale=((x1 - x0) / rep, 1))


for k, (a, b, lift, period) in enumerate(((-1.7, .75, .016, 7.5), (-4.4, -1.3, .030, 9.5))):
    ribbon(r.part("swash", (0, 0, 0), loose=True, idle=dict(bob=[0, .012, -.42], period=period, offset=.31 * k)), a, b, -14, 27, 90, lift, wander=.9, seed=k * 7)
# Waves that are about to be that: a back, a face that leans over it, and what is already falling down the front.
for k, (d, high, period) in enumerate(((-6.2, .30, 8), (-11.5, .46, 9.4), (-18.5, .62, 11))):
    p = r.part("wave", (0, 0, 0), loose=True, idle=dict(bob=[0, .09, -.75], period=period, offset=.37 * k))

    def crest(x, k=k, high=high):
        return high * max(.05, .62 + .75 * noise.noise(Vector((x * .11, k * 4.1, 1))))

    def face(u, v, d=d, k=k):
        x = -30 + 66 * (1 - u)
        h, z = crest(x), shore(x) - d + .9 * noise.noise(Vector((x * .16, k, 6)))
        out, up = ((-1.2, -.10), (-.62, .16), (-.30, .66), (-.10, 1.0), (.22, .97), (.9, .58), (2.0, .16), (3.3, -.12))[round(v * 7)]
        return x, SEA + up * h, z + out * (1 + h)
    p.sheet(face, 76, 7, "breaker", colour=lambda q: mix("#ffffff", "#8fd8cc", ease((q.y - SEA) * 2.4)))

    def spill(u, v, d=d, k=k):
        x = -30 + 66 * (1 - u)
        h, z = crest(x), shore(x) - d + .9 * noise.noise(Vector((x * .16, k, 6)))
        out, up = ((-1.9, .02), (-1.1, .10), (-.60, .26), (-.28, .74), (-.06, 1.05), (.4, .98))[round(v * 5)]
        return x, SEA + up * h + .03, z + out * (1 + h) - .03
    p.sheet(spill, 76, 5, "foam", uv_scale=(66 / 4.6, 1), uv_at=(k * .37, 0))

# What is out there: two islands, and the hill at the end of the bay.
isles = r.part("islands", lm=.1, thin=True)
for x, z, w, h in ((17, 78, 8, 3.4), (6.5, 82, 5, 1.9), (-17, 80, 11, 3.0)):
    isles.rock(1, (x, SEA, z), "feather", (w, h, 3), .30, 3, (0, 0, 0), colour=lambda q: mix("#6f8791", "#a3b2b6", ease(1 - q.y / 3)))


def hill(x, z):
    a = 22 * math.exp(-((x - 50) / 21) ** 2 - ((z - 40) / 24) ** 2)
    b = 9 * math.exp(-((x - 34) / 12) ** 2 - ((z - 12) / 26) ** 2)
    y = a + b - 2.6 - 4.5 * (1 - ease(min(x - 21, z + 12, 62 - z) / 4)) + 1.1 * noise.noise(Vector((x * .09, z * .09, 4))) * min(1, (a + b) / 4)
    return y + .55 * noise.noise(Vector((x * .55, z * .55, 8))) + .35 * noise.noise(Vector((x * 1.3, z * 1.3, 2)))


def scrub_colour(q):
    c = mix("#848c58", "#566340", .5 + .8 * noise.noise(q * .10))
    c = mix(c, "#a39c62", max(0, noise.noise(q * .23 + Vector((7, 0, 0)))) * .8)
    return mix(c, "#c9d6d8", min(.35, max(0, (q - Vector((0, 0, 0))).length - 30) * .006))     # air in between


far = r.part("hill", lm=.35)
far.sheet(lambda u, v: (lambda x, z: (x, hill(x, z), z))(21 + 48 * u, -12 + 74 * v), 48, 66, "far_scrub", colour=scrub_colour)


def ridge(x, z):
    d = max(0, -z - 17.5)
    side = max(0, abs(x + 1) - 14)
    return max(level(x, z, 9) - .5, level(x, -17.5, 9) + .36 * d + .22 * side * ease(d / 3) - .10) + (.7 * noise.noise(Vector((x * .5, z * .5, 8))) + .4 * noise.noise(Vector((x * 1.4, z * 1.4, 2)))) * ease(d / 2.5) - .5 * (1 - ease(d / 2.5))


far.sheet(lambda u, v: (lambda x, z: (x, ridge(x, z), z))(-34 + 62 * u, -46 + 29.5 * v), 58, 30, "far_scrub", colour=scrub_colour)

# -- granite ---------------------------------------------------------------------------------------------------------
GREY, PALE, RUST, EMBER = "#aca291", "#d2c4a6", "#b1632c", "#cf8038"


def lichen(foot, high):
    off = Vector((rng.uniform(0, 50), rng.uniform(0, 50), 0))

    def paint(q):
        h = (q.y - foot) / high
        spots = noise.noise(q * .75 + off) + .55 * noise.noise(q * 2.3 + off) + .25 * noise.noise(q * 6 + off)
        t = ease((spots + .95 * (h - .50)) / .42)
        c = mix(PALE, GREY, ease(h * 2.6 + .3 * spots))
        c = mix(c, mix(RUST, EMBER, .5 + noise.noise(q * 3.1 + off)), t * .88)
        wet = ease((noise.noise(Vector((q.x * 2.2, q.y * .22, q.z * 2.2)) + off) - .18) / .3)          # where rain runs down
        return mix(c, "#4a443c", wet * .42 * (1 - .4 * t))
    return paint


def boulder(p, x, z, size, scale=(1, .8, 1), turn=(0, 0, 0), detail=4, sink=.22, rough=.30, y=None):
    foot = level(x, z) if y is None else y
    high = size * scale[1]
    p.rock(size, (x, foot + high * (1 - 2 * sink), z), "granite", scale, rough, detail, turn, colour=lichen(foot, high * 2 * (1 - sink)), soft_to=80)


rocks = r.part("boulders", solid=True, lm=1.0, smooth_angle=70)
boulder(rocks, -9.6, 4.0, 2.2, (1.0, .82, 1.2), (6, 20, -10), 4)              # the slabs at the left edge
boulder(rocks, -5.9, 7.7, 2.5, (.98, 1.02, 1.0), (-8, 40, 14), 5, .16, .34)   # the big one, that somebody stands behind
boulder(rocks, -3.0, 9.6, 1.9, (1.0, .92, .95), (10, 110, -8), 4)
boulder(rocks, -2.5, 6.4, 1.12, (1.05, .80, .9), (0, 60, 4), 4, .28)
boulder(rocks, 1.35, 7.0, 1.55, (1.15, .70, .95), (3, 15, -4), 5, .27, .22)     # low enough to sit on
boulder(rocks, .35, 9.6, 1.75, (1.0, .86, 1.0), (-5, 200, 6), 4)
boulder(rocks, 5.3, 12.2, 2.0, (1.25, .62, 1.0), (0, 30, 0), 4, .30, .2)
for x, z, s, sc in ((-7.6, 3.2, .8, (1.2, .7, 1)), (-.75, 5.4, .55, (1, .8, 1)), (2.9, 5.6, .42, (1.1, .75, 1)), (3.5, 6.5, .62, (1.1, .7, .9)), (4.2, 5.3, .30, (1, .7, 1)), (3.0, 4.5, .22, (1.2, .7, 1)),
                      (4.9, 6.9, .40, (1, .8, 1)), (5.6, 5.9, .24, (1, .7, 1.2)), (2.4, 3.9, .15, (1, .7, 1)), (-4.2, 5.3, .36, (1.2, .7, 1)), (-8.2, 10.6, 1.5, (1, .8, 1.1)), (3.2, 10.4, .7, (1.1, .7, 1))):
    boulder(rocks, x, z, s, sc, (rng.uniform(-8, 8), rng.uniform(0, 360), rng.uniform(-8, 8)), 4 if s > .7 else 3, .25)
# The left end of the beach, that nobody gets past.
for x, z, s, sc in ((-13.2, 1.2, 2.7, (1, .95, 1.2)), (-13.6, 6.0, 3.0, (1, .92, 1.1)), (-12.0, 10.2, 2.5, (1.1, .8, 1)), (-15.8, 11.0, 3.0, (1.2, .8, 1)), (-17.0, 3.6, 3.7, (1, 1.05, 1.2)), (-13.6, -3.4, 2.2, (1, .9, 1.2)),
                      (-16.6, -1.8, 3.0, (1, 1, 1)), (-11.4, -1.0, 1.1, (1, .8, 1.2)), (-20.5, 8.0, 3.8, (1, .8, 1.2)), (-15.0, 14.6, 1.9, (1.2, .7, 1))):
    boulder(rocks, x, z, s, sc, (rng.uniform(-10, 10), rng.uniform(0, 360), rng.uniform(-10, 10)), 4 if x > -14 and z > 0 else 3, .2, .32)
# The far end, at the foot of the hill.
for x, z, s in ((20.5, 14.5, 1.9), (23.0, 17.5, 2.4), (25.5, 21.0, 2.0), (18.8, 17.2, 1.1), (21.6, 11.4, 1.0), (28, 25, 2.6), (24.5, 14.2, 2.2)):
    boulder(rocks, x, z, s, (1.2, .75, 1), (rng.uniform(-10, 10), rng.uniform(0, 360), rng.uniform(-10, 10)), 3, .25, .32)
stone = BVHTree.FromBMesh(rocks.bm)


def top_of(x, z):
    hit = stone.ray_cast(Vector((x, 20, z)), Vector((0, -1, 0)))[0]
    return max(level(x, z), hit.y if hit else -9)


# One on top of another, as it has been for longer than anybody has been walking past.
perched = r.part("balanced_rock", (5.1, top_of(5.1, 12.3) + .52, 12.3), swing=dict(stands=True, sounds=["wood_1"], volume=.5, stiffness=70, damping=1.8, push=5, limit=2.4, at_local=[0, .1, 0], radius=1.0), lm=0, smooth_angle=70)
perched.rock(.92, (0, 0, 0), "granite", (1.15, .66, .9), .24, 4, (4, 25, -5), colour=lichen(-.6, 1.2), soft_to=80)

# -- bush ------------------------------------------------------------------------------------------------------------------
GUM, TEA, BANKSIA, GRASS = range(4)


def sprig(p, at, rot, long, cell, colour, tip, wide=1.0, bend=.25, sway=1.0):
    flora.leaf(p, at, rot, long, long * wide, "bush", colour, bend=bend, fold=0, tip=tip, sway=sway, nu=1, nv=2, cell=cell)


def spine(p, at, rot, long, wide, colour, tip, bend=.3, sway=.6):
    """A narrow leaf of its own shape."""
    m = place(at, rot)
    p.sheet(lambda u, v: m @ Vector(((u - .5) * wide * (1 - v) ** .5, -bend * long * v * v, long * v)), 1, 3, "bush", uv_all=(.02, .021),
            colour=lambda q: mix(colour, tip, max(0, min(1, (m.inverted() @ q).z / long))), sway=lambda q: max(0, (m.inverted() @ q).z / long) * sway)


def mound(p, x, z, wide, high, cell, colours, count, long):
    """A bush: a dark heart, and sprigs all over it that point the way it bulges."""
    y = level(x, z) - .12
    dark, colour, tip = colours
    p.ball(1, (x, y + high * .25, z), "scrub_heart", (wide * .38, high * .30, wide * .38), 10, (0, rng.uniform(0, 360), 0), rough=.16, colour=mix(dark, colour, .30))
    for i in range(count):
        a, up = i * 2.39996 + rng.uniform(-.2, .2), 1 - (i + .5) / count * 1.55
        q = math.sqrt(max(0, 1 - up * up))
        d = Vector((math.sin(a) * q, up, math.cos(a) * q))
        s = long * rng.uniform(.8, 1.25)
        # Laid like shingles, rising across the heart. One that points straight at you is a line, and hides nothing.
        at = Vector((x, y + high * .33, z)) + Vector((d.x * wide * .40, d.y * high * .34, d.z * wide * .40))
        sprig(p, tuple(at), (-math.degrees(math.asin(max(-1, min(1, d.y * .85 + .30)))) + rng.uniform(-18, 14), math.degrees(a) + rng.uniform(-14, 14), rng.uniform(-60, 60)), s, cell, mix(dark, colour, rng.uniform(.45, 1)), tip, 1.0, .2)


TEAS = (("#4c6638", "#7b9c50", "#bccd6c"), ("#52693f", "#89a259", "#d0d076"), ("#476240", "#6d955c", "#a6c47c"))
HEATH = r.part("heath", lm=0, thin=True)
BANK = r.part("banksias", lm=0, thin=True)
spots = []


def room_for(x, z, need):
    if off_track(x, z) < .85 + need * .62 or any(math.hypot(x - a, z - b) < (need + c) * .66 for a, b, c in spots):
        return False
    spots.append((x, z, need))
    return True


TREES = [(11.2, -8.6, 9.5, 14), (3.6, -11.2, 10.5, -8), (-3.4, -10.6, 8.6, 10), (-10.9, -12.4, 9.8, -12), (8.6, -16.4, 11, 5), (-5.4, -17.0, 9.2, 9), (1.9, -18.2, 10, -6), (13.6, -13.2, 9, -10)]
for x, z, *_ in TREES:
    spots.append((x, z, .45))
WOMBAT, LOG = (-6.1, -11.6), (6.1, -10.9)
spots += [(WOMBAT[0], WOMBAT[1], 1.3), (WOMBAT[0] + 1.2, WOMBAT[1] - .6, 1.2), (WOMBAT[0] - 1.5, WOMBAT[1] - 1.2, 1.5), (LOG[0], LOG[1], 1.7)]
GRASSTREES = [(7.0, -8.0, .75), (11.2, -11.6, 1.1), (4.0, -16.9, .5), (-1.2, -12.6, .95), (-9.6, -9.6, .7), (-10.8, -6.2, .4), (-6.5, -7.6, 1.2), (8.3, -4.6, .35), (.6, -8.2, .8)]
for x, z, h in GRASSTREES:
    spots.append((x, z, .8))
made = 0
for tries in range(4000):
    x, z = rng.uniform(-15, 18), rng.uniform(-20, .2)
    d = shore(x) - z
    if d < 14.2 + 1.2 * noise.noise(Vector((x * .4, 2, 0))) or abs(x) < 2.6 and z > -4.4:
        continue
    wide = rng.uniform(.62, 1.35) * (.75 if d < 16 else 1)
    if not room_for(x, z, wide):
        continue
    made += 1
    kind = rng.random()
    if kind < .70:
        mound(HEATH, x, z, wide, wide * rng.uniform(1.05, 1.6), TEA, rng.choice(TEAS), 34 if z > -17 else 17, .62 if z > -17 else .85)
    elif kind < .86:
        mound(BANK, x, z, wide, wide * rng.uniform(1.3, 1.9), BANKSIA, ("#4a5f42", "#6f8c58", "#a5b878"), 30, .62)
        for k in range(rng.randint(2, 5)):              # candles, some of them over
            a, up = rng.uniform(0, TAU), rng.uniform(.5, .95)
            at = (x + math.sin(a) * wide * .66 * math.sqrt(1 - up * up), level(x, z) + wide * 1.35 * (.40 + .50 * up), z + math.cos(a) * wide * .66 * math.sqrt(1 - up * up))
            old = rng.random() < .3
            BANK.lathe([(.010, -.02), (.036, .0), (.041, .05), (.038, .11), (.022, .145), (0, .15)], at, "towelling", 6, (rng.uniform(-14, 14), 0, rng.uniform(-14, 14)), caps=False, colour="#6b4f34" if old else rng.choice(("#e2c955", "#d9b43f", "#e6d684")))
    else:
        for k in range(5):
            a = rng.uniform(0, 360)
            o = (x + rng.uniform(-.4, .4) * wide, z + rng.uniform(-.4, .4) * wide)
            sprig(HEATH, (o[0], level(*o) - .04, o[1]), (-rng.uniform(66, 86), a, 0), rng.uniform(.5, .95), GRASS, "#7a7c3c", "#cbb96c", 1.1, .3)
# Marram along the top of the beach, and bracken where it is damp.
for k in range(150):
    x = rng.uniform(-10.5, 18)
    z = shore(x) - rng.uniform(12.4, 15.6)
    if off_track(x, z) > .75 and (abs(x) > 1.5 or z < -2.4):
        sprig(HEATH, (x, level(x, z) - .05, z), (-rng.uniform(64, 86), rng.uniform(0, 360), 0), rng.uniform(.4, .8), GRASS, "#a3a25e", "#e6d79c", 1.0, .35)
leafy = flora.foliage(r, "bracken", sway=.03)
FERNS = r.part("ferns", lm=0, thin=True)
for k in range(24):
    a = rng.uniform(0, TAU)
    x, z = .6 + math.sin(a) * rng.uniform(.4, 2.5), -15.2 + math.cos(a) * rng.uniform(.95, 2.3)
    if off_track(x, z) > .85:
        flora.fern(FERNS, (x, level(x, z) - .03, z), rng.uniform(.5, .85), leafy, fronds=6, colour="#4b6a2f", tip="#9aa854")

grasstrees = r.part("grass_trees", lm=0, thin=True)
for x, z, h in GRASSTREES:
    y = level(x, z)
    lean = Vector((rng.uniform(-.12, .12), 1, rng.uniform(-.12, .12)))
    head = Vector((x, y, z)) + lean * h
    grasstrees.tube([(x, y - .15, z), tuple(Vector((x, y, z)) + lean * h * .5), tuple(head)], [.15, .125, .14], "bark", 10, colour="#8a7768")
    for i in range(100):
        a, f_ = i * 137.508, i / 100
        pitch = -86 + 118 * f_ ** 1.1 + rng.uniform(-7, 7)
        spine(grasstrees, tuple(head + Vector((0, .05 - .1 * f_, 0))), (pitch, a, 0), rng.uniform(.62, .84), .017, "#5d7a3a", "#a9b562", rng.uniform(.10, .34))
    for i in range(34):                 # last years' leaves, for a skirt
        spine(grasstrees, tuple(head - Vector((0, .06, 0))), (rng.uniform(48, 80), i * 137.508, 0), rng.uniform(.4, .62), .020, "#8d6f42", "#c2a468", .1, .2)
    if h > .6:                          # and a flower on a pole
        long = 1.3 + h * .6
        grasstrees.tube([tuple(head), tuple(head + Vector((lean.x * .5, long * .45, lean.z * .5)))], .014, "feather", 6, colour="#a08a55")
        grasstrees.tube([tuple(head + Vector((lean.x * .5, long * .45, lean.z * .5))), tuple(head + Vector((lean.x, long, lean.z)))], [.027, .017], "towelling", 8, colour="#c9a866")

trunks = r.part("gums", solid=True, lm=.7, smooth_angle=60)
crowns = r.part("gum_leaves", lm=0, thin=True)


def bark(q):
    v = noise.noise(Vector((q.x * 4.0, q.y * .55, q.z * 4.0)))
    c = mix("#e9dfcd", "#c4ad92", ease(.5 + 1.3 * v))
    c = mix(c, "#9aa09a", ease((noise.noise(Vector((q.x * 6, q.y * .9, q.z * 6 + 9))) - .12) / .25) * .7)
    return mix(c, "#7a5a41", ease((noise.noise(Vector((q.x * 5 + 3, q.y * .5, q.z * 5))) - .30) / .14) * .75)


def limb(a, way, long, thick, depth):
    b = a + way * long
    knee = a.lerp(b, .5) + Vector((rng.uniform(-1, 1), 0, rng.uniform(-1, 1))) * long * .09
    line, rr = through([a, knee, b], [thick, thick * .82, thick * .66], 3)
    trunks.tube(line, rr, "gum_bark", max(4, 11 - depth * 3), colour=bark, _smooth=True)
    if depth >= 3 or thick < .022:
        for i in range(8):
            a_, back = i * 137.5 + rng.uniform(-20, 20), rng.uniform(0, .5)
            g = rng.random()
            sprig(crowns, tuple(b.lerp(a, back)), (rng.uniform(-35, 62), a_, rng.uniform(-40, 40)), rng.uniform(.75, 1.15), GUM, mix("#4d6a3c", "#7c8f55", g), mix("#8fa463", "#b58a5a", max(0, g - .7) * 2), 1.0, .5)
        return
    many = 3 if depth == 0 or rng.random() < .35 else 2
    turn = rng.uniform(0, TAU)
    for i in range(many):
        t = turn + TAU * i / many + rng.uniform(-.35, .35)
        open_ = rng.uniform(.38, .78) if depth else rng.uniform(.28, .55)
        side = Vector((math.sin(t), 0, math.cos(t)))
        limb(b - way * thick * .3, (way * math.cos(open_) + side * math.sin(open_) + Vector((0, .16, 0))).normalized(), long * rng.uniform(.58, .76), thick * rng.uniform(.58, .70), depth + 1)


for x, z, h, lean in TREES:
    a = math.radians(rng.uniform(0, 360))
    foot = Vector((x, level(x, z) - .15, z))
    way = Vector((math.sin(math.radians(lean)), 1, .10 * math.cos(a))).normalized()
    trunks.lathe([(h * .034, 0), (h * .024, .22), (h * .0195, .55)], tuple(foot), "gum_bark", 13, caps=False, wobble=.05, colour=bark)
    limb(foot + way * .1, way, h * .40, h * .0205, 0)
    for k in range(5):                  # what it has dropped
        q, b_ = rng.uniform(0, TAU), rng.uniform(.4, 1.3)
        s = (x + math.sin(q) * b_, z + math.cos(q) * b_)
        trunks.sheet(lambda u, v, s=s, q=q, m=rng.uniform(.3, .7): (s[0] + math.sin(q) * (v - .5) * m + math.cos(q) * (u - .5) * .09, level(s[0], s[1]) + .02 + .05 * abs(u - .5) + .05 * v, s[1] + math.cos(q) * (v - .5) * m - math.sin(q) * (u - .5) * .09), 2, 4, "gum_bark", both=True, colour="#a9805a")

# -- the track ------------------------------------------------------------------------------------------------------------------
boards = r.part("boardwalk", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35, tags=["Foot", "Hand", "Finger", "Projectile"], size=[5.8, .3, 1.6], at_local=[.6, level(3.6, -14.9) + .05, -15.05]))
line = [q for q in walk if -2.6 < q.x < 4.4 and q.z < -13]
run = [0]
for a, b in zip(line, line[1:]):
    run.append(run[-1] + (b - a).length)
deck = min(level(line[0].x, line[0].z), level(line[-1].x, line[-1].z)) + .045


def on_walk(s):
    i = max(0, min(len(line) - 2, next((k for k, v in enumerate(run[1:]) if v >= s), len(line) - 2)))
    t = (s - run[i]) / (run[i + 1] - run[i])
    return line[i].lerp(line[i + 1], t), math.degrees(math.atan2(line[i + 1].x - line[i].x, line[i + 1].z - line[i].z))


for k in range(int(run[-1] / .155)):
    q, yaw = on_walk(k * .155 + .07)
    boards.box((1.16 + rng.uniform(-.04, .04), .042, .138), (q.x, deck + (.0045 if k % 2 else -.0045) + rng.uniform(-.002, .002), q.z), "weathered", (rng.uniform(-.7, .7), yaw + rng.uniform(-1.2, 1.2), rng.uniform(-.6, .6)), bevel=.006, spin_uv=0, colour=mix("#ffffff", "#d3cabb", rng.random()))
for s in (-1, 1):
    pts = [on_walk(run[-1] * k / 8) for k in range(9)]
    side = [q + Vector((math.cos(math.radians(y)), 0, -math.sin(math.radians(y)))) * s * .42 for q, y in pts]
    for a, b in zip(side, side[1:]):
        m = (a + b) / 2
        boards.box((.07, .12, (b - a).length + .05), (m.x, deck - .082, m.z), "weathered", (0, math.degrees(math.atan2(b.x - a.x, b.z - a.z)), 0), bevel=.006, colour="#7f7668")
    for q in side[1:-1:2]:
        boards.cyl(.045, .8, (q.x, deck - .50, q.z), "weathered", seg=9, colour="#cfc4b2")
# Sleepers across the steep bits.
steps = r.part("steps", solid=True)
for i, a in enumerate(walk):
    if i % 3 == 1 and a.z > -9.5:
        b = walk[min(i + 1, len(walk) - 1)]
        yaw = math.degrees(math.atan2(b.x - a.x, b.z - a.z))
        turn = math.radians(yaw)
        ends = [level(a.x + math.cos(turn) * s * .62, a.z - math.sin(turn) * s * .62) for s in (-1, 1)]
        steps.box((1.28, .16, .15), (a.x, max(sum(ends) / 2, level(a.x, a.z)) - .035, a.z), "weathered", (0, yaw, math.degrees(math.atan2(ends[1] - ends[0], 1.24))), bevel=.018, colour=mix("#ffffff", "#e2d6c4", rng.random()))

log = r.part("log", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4), smooth_angle=60)
lx, lz = LOG
ly = level(lx, lz)
line = [Vector((lx - 1.05, ly + .20, lz + .95)), Vector((lx - .2, ly + .27, lz + .12)), Vector((lx + .5, ly + .25, lz - .6)), Vector((lx + 1.15, ly + .20, lz - 1.25))]
log.curve(line, [.25, .235, .225, .19], "gum_bark", seg=16, steps=5, colour=lambda q: mix("#b7ab98", "#7d7263", .5 + .9 * noise.noise(Vector((q.x * 2, q.y * 6, q.z * 2)))))
log.curve([Vector((lx + .6, ly + .3, lz - .7)), Vector((lx + .85, ly + .62, lz - .62)), Vector((lx + 1.2, ly + .85, lz - .75))], [.07, .05, .03], "gum_bark", seg=9, colour="#8d8272")
for t, y in ((-.35, 40), (.35, 40)):
    r.spot("seat", (lx + t * 1.0 + .05, ly + .50, lz - t * .95 - .02), (0, y, 0), name="log seat")

# -- who lives here -----------------------------------------------------------------------------------------------------------------
wx, wz = WOMBAT
wy = level(wx, wz)
w = r.part("wombat", (wx, wy, wz), swing=dict(stands=True, sounds=["rustle_0", "cloth_0"], volume=.3, stiffness=46, damping=2.4, push=16, limit=7, radius=.5, at_local=[0, .3, 0], burst="dust", count=5), lm=0, smooth_angle=80)
m = place((0, 0, 0), (0, 118, 0))
FUR = lambda q: mix("#6b5140", "#a58a6c", min(1, max(0, .25 + (q.y - .1) * 1.0 + .5 * noise.noise(q * 9))))
ring = lambda z, y, a, b, n=18: [tuple(m @ Vector((math.sin(TAU * k / n) * a, y + math.cos(TAU * k / n) * b, z))) for k in range(n)]
w.loft([ring(-.50, .30, .05, .05), ring(-.47, .30, .14, .13), ring(-.38, .305, .205, .19), ring(-.20, .31, .245, .225), ring(.02, .305, .25, .225), ring(.20, .30, .225, .205), ring(.32, .30, .185, .175),
        ring(.42, .295, .165, .150), ring(.52, .275, .145, .125), ring(.60, .25, .105, .090), ring(.645, .235, .055, .05)], "wombat_fur", colour=FUR)
for s in (-1, 1):
    for z in (-.32, .20):               # short legs, broad feet
        w.lathe([(.075, 0), (.082, .03), (.072, .09), (.085, .20)], tuple(m @ Vector((s * .135, -.005, z))), "wombat_fur", 12, colour="#5a4335")
        for c in (-1, 0, 1):
            w.ball(.012, tuple(m @ Vector((s * .135 + c * .03, .016, z + .078))), "feather", (1, .8, 1.9), 8, (0, 118, 0), colour="#2b2420")
    w.ball(.045, tuple(m @ Vector((s * .105, .42, .43))), "wombat_fur", (.75, 1.05, .45), 12, (-12, 118, -s * 22), colour="#7a5f4a")
    w.ball(.014, tuple(m @ Vector((s * .098, .325, .545))), "feather", seg=12, colour="#0e0b0a")
w.ball(.044, tuple(m @ Vector((0, .262, .632))), "feather", (1.15, .8, .6), 14, (0, 118, 0), colour="#2a211d")
# Its front door, under a banksia.
bx, bz = wx - 1.5, wz - 1.2
burrow = r.part("burrow", smooth_angle=80)
MOUTH = (.34, .24)                      # half as wide, half as high


def heap(u, v):
    """A hump of dug sand, pushed in where the way in is."""
    a, up = TAU * (1 - u), v * math.pi / 2
    d = Vector((math.sin(a) * math.cos(up), math.sin(up), math.cos(a) * math.cos(up)))
    q = Vector((d.x * 1.15, d.y * .74, d.z * (1.25 if d.z > 0 else 1.0))) * (1 + .10 * noise.noise(d * 2 + Vector((bx, 0, 0))))
    into = max(0, 1 - math.hypot(q.x / MOUTH[0], (q.y - .16) / MOUTH[1])) if d.z > 0 else 0
    q.z -= .85 * ease(into * 1.5)
    q = place((0, 0, 0), (0, 62, 0)) @ q
    x, z = bx + q.x, bz + q.z
    return x, level(x, z) - .05 + q.y, z


def dug(q):
    p_ = place((bx, 0, bz), (0, 62, 0)).inverted() @ Vector((q.x, 0, q.z))
    h = q.y - level(q.x, q.z) + .05
    dark = ease((1.15 - math.hypot(p_.x / MOUTH[0], (h - .16) / MOUTH[1])) / .45) if p_.z > 0 else 0
    return mix(mix("#d2b283", "#b8976a", .5 + noise.noise(q * 3)), "#1c140d", dark)


burrow.sheet(heap, 60, 24, "beach_sand", colour=dug)


def rosella(name, at, yaw, k=1.0):
    """Red, with blue cheeks and shoulders, and a long blue tail. Thirty-six centimetres."""
    p = r.part(name, at, swing=dict(stands=True, sounds=["rustle_1", "chime_5"], volume=.3, stiffness=60, damping=1.6, push=30, limit=22, radius=.16, at_local=[0, .1, 0], burst="petals", burstcolour="#b3242e", count=2), lm=0, smooth_angle=80)
    m = place((0, 0, 0), (0, yaw, 0))
    ring = lambda z, y, a, n=14: [tuple(m @ Vector((math.sin(TAU * i / n) * a, y + math.cos(TAU * i / n) * a, z))) for i in range(n)]
    red = lambda q: mix("#c22430", "#7d1420", max(0, min(1, .5 - (q.y - .1) * 4)))
    p.loft([ring(-.075, .062, .012), ring(-.05, .070, .030), ring(0, .100, .043), ring(.032, .138, .040), ring(.045, .168, .030)], "feather", colour=red)
    p.ball(.031, tuple(m @ Vector((0, .190, .050))), "feather", seg=16, colour="#c8252f")
    p.ball(.012, tuple(m @ Vector((0, .186, .081))), "shell", (.8, 1.2, .9), 10, (20, yaw, 0), colour="#d8d0c0")
    for s in (-1, 1):
        p.ball(.014, tuple(m @ Vector((s * .020, .176, .062))), "feather", (.7, .9, 1), 10, (0, yaw, 0), colour="#2b57c4")
        p.ball(.0042, tuple(m @ Vector((s * .0275, .197, .064))), "feather", seg=8, colour="#0c0a0a")
        p.ball(.05, tuple(m @ Vector((s * .036, .098, -.012))), "feather", (.28, .62, 1.25), 14, (38, yaw, 0), colour=lambda q, s=s: mix("#2648b0", "#1a1a26", max(0, min(1, .3 + 9 * noise.noise(q * 60) * .2))))
        p.tube([tuple(m @ Vector((s * .015, .055, .004))), tuple(m @ Vector((s * .016, .0, .012)))], .004, "feather", 6, colour="#6a625c")
    p.sheet(lambda u, v: m @ Vector(((u - .5) * (.040 + .012 * v), .066 - .085 * v - .012 * abs(u - .5) * 2, -.055 - .165 * v)), 4, 5, "feather", thick=.004, colour="#2c55b8")


rosella("rosella", (LOG[0] + 1.2, ly + .895, LOG[1] - .75), -60)
rosella("rosella_2", (-6.1, top_of(-6.1, 7.2) - .004, 7.2), 150)

# -- what people brought -------------------------------------------------------------------------------------------------------------
towel = r.part("towels", touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35, size=[2.6, .3, 2.2], at_local=[-3.6, level(-3.6, 2.8) + .1, 2.8]))
for x, z, yaw, a, b in ((-3.05, 2.9, -14, "#2f6f8f", "#efe6cf"), (-4.25, 2.7, 9, "#c4553a", "#f0d9a0")):
    m = place((x, 0, z), (0, yaw, 0))

    def lie(u, v, m=m):
        q = m @ Vector(((u - .5) * .82, 0, (v - .5) * 1.75))
        return q.x, level(q.x, q.z) + .036 + .008 * noise.noise(q * 4), q.z
    inv = m.inverted()
    towel.sheet(lie, 14, 28, "towelling", thick=.010, colour=lambda q, inv=inv, a=a, b=b: a if int(((inv @ q).z + 5) / .125) % 2 else b)
    c = m @ Vector((0, 0, -.25))
    r.spot("seat", (c.x, level(c.x, c.z) + .04, c.z), (0, yaw, 0), name="towel seat", lie=True, text="Lie in the sun")
r.spot("seat", (1.35, top_of(1.35, 6.75) - .01, 6.75), (0, 200, 0), name="rock seat")
ice = r.part("cooler", (-2.2, level(-2.2, 2.1), 2.1), (0, 24, 0), solid=True, touch=dict(sounds=["plate_0", "tink_0"], volume=.35))
ice.box((.52, .27, .32), (0, .135, 0), "cooler", bevel=.03, segments=2, colour="#2b6cae")
ice.box((.54, .085, .34), (0, .310, 0), "cooler", bevel=.028, segments=2, colour="#f1efe8")
ice.tube([(-.285, .26, 0), (-.292, .40, 0), (0, .415, 0), (.292, .40, 0), (.285, .26, 0)], .011, "cooler", 8, colour="#e9e6dd")
# Beach cricket: three bits of driftwood, a bat and a ball.
cx, cz = 8.4, 3.6
for k in range(3):
    q = (cx + (k - 1) * .115, cz + rng.uniform(-.01, .01))
    s = r.part("stump", (q[0], level(*q), q[1]), swing=dict(stands=True, sounds=["wood_0", "wood_1"], volume=.6, stiffness=30, damping=1.2, push=34, limit=38, radius=.12, at_local=[0, .4, 0]), lm=0)
    s.tube([(0, -.12, 0), (rng.uniform(-.01, .01), .35, .006), (rng.uniform(-.015, .015), .70 + rng.uniform(-.03, .03), 0)], [.019, .017, .013], "weathered", 9, colour=mix("#d8cdb9", "#a99c86", rng.random()))
bat = r.part("bat", (cx + .9, level(cx + .9, cz - .5) + .034, cz - .5), (0, 35, 0), grab=dict(name="Bat", mass=1.0, tags_out=["Weapon", "DamageBlunt"], tip=[0, 0, .30], radius=.12, sounds=["wood_0", "wood_1"], home_after=90), loose=True, turned=True)
bat.box((.106, .042, .54), (0, 0, .20), "matte_wood" if False else "oak", bevel=.012, segments=2)
bat.prism([(-.045, -.0), (.045, 0), (0, .16)], .024, (0, -.012, -.07), "oak", (0, 180, 0))
bat.tube([(0, .002, -.07), (0, .002, -.38)], .0165, "towelling", 10, ends="round", colour="#1f3d5c")
ball = r.part("ball", (cx - .7, level(cx - .7, cz - 1.0) + .034, cz - 1.0), grab=dict(name="Ball", mass=.12, tags_out=["Projectile"], sounds=["pop"], home_after=60), touch=dict(sounds=["pop"], volume=.35), loose=True)
ball.ball(.0335, (0, 0, 0), "towelling", seg=16, colour="#cfe04a")
for k, (x, z) in enumerate(((.9, 3.6), (-1.7, 4.9), (6.4, 5.2), (10.4, 4.4), (4.0, 2.4))):
    c = ("#f0e2cb", "#e6b9a0", "#d9cdb8", "#c9a58f", "#efe9dc")[k]
    s = r.part("shell_" + "abcde"[k], (x, level(x, z) + .012, z), grab=dict(name="Shell", mass=.05, sounds=["tink_0"], home_after=120), loose=True)
    if k % 2:                            # a whelk
        s.tube([(math.cos(t) * .024 * (1 - t / 17), .005 + .0042 * t * .35, math.sin(t) * .024 * (1 - t / 17)) for t in (i * .5 for i in range(32))], [.013 * (1 - i / 36) for i in range(32)], "shell", 8, colour=c)
    else:                                # half a pipi
        s.sheet(lambda u, v: ((math.sin((u - .5) * 2.5) * .034 * v), .016 * math.sin(math.pi * v * .82) * (1 - 1.2 * (u - .5) ** 2) - .004, .046 * v * math.cos((u - .5) * 2.1) - .02), 12, 8, "shell", thick=.0022, colour=lambda q, c=c: mix(c, "#a5755c", .5 + .5 * math.sin(q.length * 900) if q.length > .012 else .4))
# Kelp, where the last tide left it.
kelp = r.part("kelp", touch=dict(sounds=["splash_0"], volume=.2, size=[2.4, .3, 1.4], at_local=[7.4, level(7.4, 9.0) + .1, 9.0]), lm=.5)
for k in range(17):
    x, z = 7.4 + rng.gauss(0, .55), 9.0 + rng.gauss(0, .22)
    a, ln = rng.uniform(0, TAU), rng.uniform(.6, 1.3)
    side = Vector((math.cos(a), 0, -math.sin(a)))

    def lay(u, v, x=x, z=z, a=a, ln=ln, side=side, k=k):
        q = Vector((x, 0, z)) + Vector((math.sin(a + v * .9), 0, math.cos(a + v * .9))) * (v - .5) * ln + side * (u - .5) * .12 * math.sin(math.pi * min(1, v + .08))
        return q.x, level(q.x, q.z) + .012 + .004 * k + .010 * abs(math.sin(v * 13 + k)), q.z
    kelp.sheet(lay, 2, 14, "shell", both=True, colour=lambda q: mix("#4a3518", "#7a5c22", .5 + .7 * noise.noise(q * 5)))

# -- the way back -----------------------------------------------------------------------------------------------------------------------------
PW, PH = 2.3, 1.5
gy = level(0, -.6) - .22
at = Vector((0, gy + PH / 2 + .16, -.6))
view = r.part("way_back", tuple(at), (0, 0, 0), turned=True, lm=.6, hole=dict(way="painting", size=[PW, PH], out=1.75, down=PH / 2 + .16 - .02))
view.card(PW, PH, (0, 0, 0), "hall_view")
frame = r.part("frame", solid=True)
MOULD = ((0, -.012), (0, .030), (.018, .038), (.030, .028), (.062, .050), (.096, .056), (.116, .040), (.118, -.05))
for k in range(4):
    turn_ = Matrix.Translation(at) @ Matrix.Rotation(k * math.pi / 2, 4, "Z")
    a, b_ = (PW / 2, PH / 2) if k % 2 == 0 else (PH / 2, PW / 2)
    n_ = len(MOULD) - 1
    frame.sheet(lambda u, v: turn_ @ Vector(((a + MOULD[round(v * n_)][0]) * (1 - 2 * u), b_ + MOULD[round(v * n_)][0], MOULD[round(v * n_)][1])), 1, n_, "brass")
frame.box((PW + .20, PH + .20, .03), tuple(at + Vector((0, 0, -.040))), "weathered", bevel=.004, colour="#b79c74")
for s in (-1, 1):                       # what props it up
    frame.box((.05, 1.75, .045), tuple(at + Vector((s * .72, -.10, -.36))), "weathered", (22, 0, 0), bevel=.006, colour="#a78d68")
f.home_mat(r, (2.0, level(2.0, .7) + .004, .7), 0, "velvet_green", "brass_dull")

# -- arriving, air and sound ------------------------------------------------------------------------------------------------------------------------
r.spawn((0, level(0, 1.2) + .03, 1.2), 0)
# The sun, low and behind whoever has just landed, over their left shoulder.
# Far enough that both ends of the beach get as much of it.
r.light((-47, 50, -39), "#ffe3bc", 6.4, 260, "spot", rot=(38, 45, 0), angle=62, bulb=.9, look=600)
r.light((10, 16, 26), "#bcd8ea", 2.0, 60, bulb=4)
r.spot("sound", (2, 0, 15), clip="loop_sea", volume=.60, reach=46, near=9)
r.spot("sound", (0, 5, -12), clip="loop_leaves", volume=.32, reach=26, near=8)
r.spot("sound", (6, 4, 4), clip="loop_wind", volume=.16, reach=40, near=14)
r.spot("bits", (0, 5, -11), of="leaves", size=[18, 5, 10], rate=1.4)
# The sand on these beaches squeaks.
for k, (x, z) in enumerate(((0, 3.2), (4.4, 1.6), (-5.4, 1.0), (9.4, 6.0))):
    r.spot("touch", (x, level(x, z) + .02, z), name="squeaky sand " + "abcd"[k], size=[4.4, .10, 4.0], tags=["Foot"], sounds=["squeak"], volume=.10, pitch=.35, cooldown=.35)
r.spot("bunny", (10.2, level(10.2, -9.0) + .01, -9.0), (0, -120, 0))
r.spot("probe", (0, 1.9, 2), size=[70, 30, 70], open=True)
# Nobody swims past their waist, or walks off the end of the beach.
for x in range(-16, 24, 4):
    a, b = Vector((x, 0, shore(x) + 7.5)), Vector((x + 4, 0, shore(x + 4) + 7.5))
    r.collider((.4, 9, (b - a).length + .5), tuple((a + b) / 2 + Vector((0, 3, 0))), (0, math.degrees(math.atan2(b.x - a.x, b.z - a.z)), 0))
r.collider((.4, 9, 44), (18.0, 3, 4))
r.collider((.4, 12, 44), (-14.6, 4, 0))
r.collider((36, 12, .4), (1, 5, -18.4))
r.air(ambient="#8fa3ad", fog="#d5dfe0", density=.0065, bounds=((1.5, 4.5, 2.5), (45, 17, 44)))
print("[kit] bushes", made)
if "--count" in sys.argv:
    print("[kit]", sorted(((sum(len(f_.verts) - 2 for f_ in p.bm.faces), p.name) for p in r.parts), reverse=True)[:16])
r.save()
