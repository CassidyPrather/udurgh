"""A winter cottage: for SillyMe, who asked for a fireplace, log walls, snow falling outside, and maybe an aurora.

The logs lie as they would: courses half a log apart from one wall to the next, saddle-notched, and running on past every
corner. By the door stands a map of the whole building, which lights a lantern wherever somebody is. It does not say who.
Cottage/logs.py has the ways of building; Cottage/make_textures.py made the pictures."""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "lib"), str(HERE / "Cottage")]
import random

import bmesh
import furniture as f
import kit
from kit import Room, mix, place, rotation, through
from logs import BARE, SNOWED, SPRAY, UP, Walls, billet, cornerstone, crag, hewn, into, laden, lerp, masonry, rubble, smooth, stone_tint, timber
from mathutils import Matrix, Vector, noise
from usagi import bunny

# These two pictures have a grain, and the kit does not know them.
kit.GRAIN.update(pine_log="u", weathered="v")
kit.WIDE.update(nordic=.577)             # 26 stitches across and 52 up, and a stitch is a little wider than it is tall
r = Room("Cottage", seed=1206, tidy=True, finest=.015)
rng = r.random
V = Vector
sin, cos = lambda a: math.sin(math.radians(a)), lambda a: math.cos(math.radians(a))

# -- what it is made of -------------------------------------------------------------------------------------
r.mat("c_sky", shader="Sky", props={
    "_Top": "#060b1c*1.0", "_Middle": "#10243f*1.0", "_Low": "#2b4f63*0.8", "_Curve": 1.5, "_BakeBoost": 2.6,
    "_Stars": "#e6f1ff*1.5", "_StarSize": 165, "_Clouds": "#2a3a55*0.5@0.25", "_CloudScale": 1.3, "_CloudSpeed": .004,
    "_Moon": "#f4efdc*1.25", "_MoonAt": [.90, .40, .22, .05], "_Curtain": "#36ff9c*0.42"})
r.mat("c_aurora", shader="Beam", props={"_Color": "#2fff93*0.62", "_Length": 13, "_Soft": 1.5})
r.mat("c_aurora_high", shader="Beam", props={"_Color": "#8a4dff*0.42", "_Length": 25, "_Soft": 1.2})
# Black metal gives nothing back. Anything else has a sheen of whatever the nearest probe saw, which was the hearth: brown firs.
r.mat("c_far", "#000000", metal=1, tex="fieldstone", tile=15, glow="#ffffff", power=2.1, gloss=0, relief=False)
r.mat("c_wood", "#000000", tex="far_firs_cut", cutout=.45, glow="#ffffff", power=1.0, gloss=0, metal=1, twosided=True, relief=False)
r.mat("c_drift", "#000000", metal=1, tex="crust", tile=2.6, glow="#ffffff", power=.4, gloss=0, relief=False)
r.mat("c_firs", "#ffffff", tex="firs_cut", cutout=.45, gloss=.08, wrap=.7, sway=.015, twosided=True, relief=False)
r.mat("c_wall", (1.42, 1.38, 1.34), tex="logs_big", gloss=.24, relief=.9)
r.mat("c_stop", (1.45, 1.34, 1.18), tex="chink_big", gloss=.04)
r.mat("c_log", "#ffffff", tex="pine_log", tile=1.5, gloss=.34, relief=.7)
r.mat("c_end", "#ffffff", tex="log_end", gloss=.15)
r.mat("c_chink", "#cdbf9f", tex="plaster", tile=1.6, gloss=.08)
r.mat("c_floor", "#ffffff", tex="floor_worn", tile=2.2, gloss=.42, relief=.7)
r.mat("c_boards", "#ffffff", tex="roof_boards", tile=2.1, gloss=.22, relief=.8)
r.mat("c_grey", "#ffffff", tex="weathered", tile=1.4, gloss=.18, relief=.8)
r.mat("c_stone", (1.38, 1.36, 1.32), tex="fieldstone", tile=1.6, gloss=.16, relief=.9)
r.mat("c_mortar", "#bdb098", tex="plaster", tile=.42, gloss=.04, relief=1.5)
r.mat("c_soot", "#ffffff", tex="skim", tile=.8, gloss=.05)
r.mat("c_snow", (1.16, 1.18, 1.20), tex="crust", tile=2.6, gloss=.30, wrap=.5)
r.mat("c_pillow", (1.18, 1.20, 1.22), tex="crust", tile=1.5, gloss=.2, wrap=.8, twosided=True, relief=.5)
r.mat("c_ice", "#ffffff", gloss=.82, wrap=.4)
r.mat("c_icicle", "#d8efff", shader="Glass", alpha=.42, gloss=.95)
r.mat("c_pane", "#cfe4ee", shader="Glass", tex="frost_x", alpha=.05, gloss=.95)
r.mat("c_check", "#ffffff", tex="red_check", tile=.62, gloss=.06, wrap=.6, twosided=True)
r.mat("c_tartan", "#ffffff", tex="tartan", tile=.46, gloss=.05, wrap=.6, twosided=True)
r.mat("c_fleece", (1.22, 1.38, 1.66), tex="sheepskin", tile=.52, gloss=.04, wrap=.6, twosided=True)
r.mat("c_knit", "#ffffff", tex="nordic", tile=.395, gloss=.05, wrap=.7, twosided=True)
# The cloth is a mid grey, so what is said over it is lifted to come out as it was said.
r.mat("c_wool", (2.4, 2.4, 2.4), tex="cloth", tile=.45, gloss=.07, wrap=.7, twosided=True)
r.mat("c_rag", (1.35, 1.35, 1.35), tex="plait", gloss=.05, wrap=.6)
r.mat("c_seat", (.34, .52, .41), tex="cloth", tile=.5, gloss=.08, wrap=.7)
r.mat("c_sheet", (2.3, 2.16, 1.92), tex="cloth", tile=.45, gloss=.07, wrap=.7, twosided=True)
r.mat("c_wicker", "#ffffff", tex="wicker", tile=.30, gloss=.24)
r.mat("c_enamel", "#ffffff", gloss=.78)
r.mat("c_iron", "#ffffff", metal=.55, gloss=.42)
r.mat("c_embers", "#2a0f07", glow="#ff5a18", power=1.05, gloss=.05)
r.mat("c_lamp", "#ffe6bd", glow="#ffb35c", power=1.5, gloss=.6)
r.mat("c_wick", "#ff9a40", glow="#ff9434", power=1.25)
r.mat("c_mark", "#fff0d0", glow="#ffbe62", power=1.35, gloss=.4)
r.mat("c_words", "#ffffff", tex="map_words_x", gloss=.35, relief=False)
r.mat("c_water", shader="Water", colour="#27596b", alpha=.7, props={"_Deep": "#04141c@0.96", "_WaveSize": .5, "_WaveHeight": .02})
r.mat("plush", "#ffffff", tex="teddy", tile=.10, gloss=.05, wrap=.6, relief=.5)
r.mat("ceri_pink", "#d99a8a", gloss=.2)

# -- the plan --------------------------------------------------------------------------------------------------
# Six walls, no two of them parallel. The ridge runs in from the door, a little askew, and climbs as it goes.
PLAN = [(-3.6, 0), (3.5, 0), (4.1, 3.9), (3.9, 7.8), (-3.6, 8.8), (-4.8, 3.7)]
FRONT, RIGHT, RIGHT2, BACK, LEFT, LEFT2 = range(6)
S = .52
RIDGE = lambda z: V((.05 - .02 * z, 4.9 + .02 * z, z))


def roof(x, z):
    """The underside of the boards."""
    q = RIDGE(z)
    return q.y - S * abs(x - q.x)


OUTDOOR = (.45, 1.42, -1, 2.095)        # on the back wall, from the right-hand corner: the way out,
BIG = (1.62, 3.92, .67, 2.665)          # the big window,
FIRE = 5.20                             # the middle of the hearth,
CASEMENT = (6.52, 7.08, .955, 2.38)     # and a narrow window that opens
BEDSIDE = (3.0, 3.86, 1.0975, 1.9525)   # on the left wall
house = Walls(PLAN, roof, {FRONT: [(2.7, 4.5, -1, 3.30)], BACK: [OUTDOOR, BIG, CASEMENT], LEFT: [BEDSIDE]})
BM, LM, L2M, RM, R2M = (house.m(i) for i in (BACK, LEFT, LEFT2, RIGHT, RIGHT2))
spin = lambda m: math.degrees(math.atan2((m.to_3x3() @ V((0, 0, 1))).x, (m.to_3x3() @ V((0, 0, 1))).z))

honey = lambda g: mix("#fff3e2", "#dcbd9a", g.uniform(0, 1))
worn = lambda g: mix("#a48a6c", "#7d6a57", g.uniform(0, 1))
inner = r.part("logs", solid=True, smooth_angle=60)
outer = r.part("logs_outside", solid=True, smooth_angle=60)
house.build(inner, outer, rng, "c_wall", honey, worn, seen=(RIGHT, RIGHT2, BACK, LEFT), near=(BACK,), ends=((RIGHT, 1), (RIGHT2, 0), (RIGHT2, 1), (BACK, 0), (BACK, 1), (LEFT, 0), (LEFT, 1), (LEFT2, 0)),
            skip=((BACK, FIRE - .70, FIRE + .70, 9),), close=((RIGHT2, 1), (BACK, 0), (BACK, 1), (LEFT, 0)))
for k in (2, 5):                        # where two walls meet at a wide angle there is a post, as nothing can be notched
    x, z = PLAN[k][0] * .985, lerp(PLAN[k][1], 4.2, .01)
    timber(inner, (x, 0, z), (x, roof(x, z) + .02, z), .175, "c_wall", "#f4e2c8", seg=16, nu=4, seed=k, band=k, side=(1, 0, 1))     # its picture turns back every quarter of the way round: not in the middle of what faces the room
slab = r.part("chinking", solid=True)
house.slab(slab, "c_chink")
own = random.Random(77)
gaps = r.part("stopping", lm=0, smooth_angle=85)
house.stopped(gaps, "c_stop", own, range(6), skip=((BACK, FIRE - .70, FIRE + .70, 9),))
lodged = r.part("snow_in_the_wall", loose=True, lm=0, smooth_angle=85)
house.stopped(gaps, "c_stop", own, (BACK,), out=True, colour="#8f8a86", white=(lodged, "c_pillow"))
floor = r.part("floor", solid=True)
floor.prism(PLAN, .16, (0, -.16, 0), "c_floor", uv_all=lambda c: (c.z, c.x))
r.doorframe("c_log", "c_grey")

# -- the roof ----------------------------------------------------------------------------------------------------
Z0, Z1, XL, XR = -.42, 9.78, -5.35, 4.85
FF, FB = FIRE - .74, FIRE + .74          # where the chimney goes through
lid = r.part("roof", solid=True)
for side, x in ((-1, XL), (1, XR)):
    under = [RIDGE(Z0), RIDGE(Z1), V((x, roof(x, Z1), Z1)), V((x, roof(x, Z0), Z0))]
    lid.mesh([*under, *(q + UP * .055 for q in under)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "c_boards", uv_all=lambda c: (c.z, c.x * 1.13))
    # A board on the edge, and one up each gable, for the snow to lean on.
    lid.box((.035, .17, Z1 - Z0 + .06), (x + side * .0205, roof(x, (Z0 + Z1) / 2) + .0, (Z0 + Z1) / 2), "c_grey", (-math.degrees(math.atan(.02 - side * .0104)), 0, 0), bevel=.006, colour="#b9a892")
    a, b = RIDGE(Z1), V((x, roof(x, Z1), Z1))
    hewn(lid, a + V((0, .0, .022)), b + V((side * .02, 0, .022)), .040, .21, "c_grey", "#b9a892", n=3, rough=.004)
poles = r.part("rafters", smooth_angle=60)
tone = lambda: mix("#f3d2a4", "#c79a68", rng.random())
timber(poles, RIDGE(-.30) - UP * .30, RIDGE(9.40) - UP * .30, .16, "c_wall", tone(), -200, 20, 8, 7, seed=3, band=2)
timber(poles, RIDGE(9.40) - UP * .30, RIDGE(9.66) - UP * .30, .165, "c_log", worn(rng), seg=10, nu=1, seed=3, caps=(False, "#d8c8b4"))
for n, d in enumerate((-3.15, -1.62, 1.56, 3.02)):
    q = lambda z: (lambda c: V((c.x + d, c.y - S * abs(d) - .225, z)))(RIDGE(z))
    timber(poles, q(-.30), q(9.30), .122, "c_wall", tone(), -200, 20, 7, 6, seed=10 + n, band=(6, 4, 7, 1)[n])
    timber(poles, q(9.30), q(9.58), .126, "c_log", worn(rng), seg=9, nu=1, seed=10 + n, caps=(False, "#d8c8b4"))
bx = BM @ V((FIRE, 0, 0))
for n in range(13):
    z = .34 + n * .74
    for side, x in ((-1, XL + .06), (1, XR - .06)):
        c = RIDGE(z)
        a, b = V((c.x, c.y - .052, z)), V((x, roof(x, z) - .052, z))
        # The chimney has the place of one or two of them.
        if side < 0 and bx.z - .75 < z < bx.z + .30:
            a = V((bx.x - .82, roof(bx.x - .82, z) - .052, z))
        timber(poles, a, b, .050, "c_log", tone(), -215, 35, 5, 2, seed=30 + n * 2 + side)
for n, (z, y) in enumerate(((2.75, 2.62), (5.95, 2.66))):
    # From plate to plate, and what the lantern hangs from.
    x0 = -4.8 + 1.2 * (3.7 - z) / 3.7 if z < 3.7 else -3.6 - 1.2 * (8.8 - z) / 5.1
    x1 = 3.5 + .6 * z / 3.9 if z < 3.9 else 4.1 - .2 * (z - 3.9) / 3.9
    timber(poles, (x0 - .02, y, z - .06), (x1 + .02, y - .02, z + .07), .135, "c_wall", tone(), seg=12, nu=6, seed=60 + n, r1=.120, band=(3, 6)[n])

snowy = r.part("roof_snow", lm=.4)
ROUND = ((.035, .02), (.11, .045), (.135, .14), (.055, .245), (-.16, .305))         # how far out past the edge, and how high over the boards
IN_X, IN_Z = 17, 10
NX, NZ = 2 * len(ROUND) + IN_X - 1, 3 + IN_Z + len(ROUND) - 1


def drift(u, v):
    """A week of it: it has crept out over the edges and hangs there, round, and is thinner where the wind gets at it."""
    i, j = round(u * NX), round(v * NZ)
    n = len(ROUND)
    e, side = (i, -1) if i < n else (NX - i, 1)
    f_ = NZ - j
    wild = lambda a, b, q: 1 + .55 * noise.noise(V((a * .9, b, q))) + .3 * noise.noise(V((a * 2.6, b, 6 + q)))
    # How far along: at a corner the rounds of the two edges meet in a mitre.
    x = lerp(XL + .34, XR - .34, max(0, min(1, (i - n) / (IN_X - 1))))
    z = lerp(Z0 + .30, Z1 - .34, max(0, min(1, (j - 3) / (IN_Z - 1))))
    if f_ < n and e < n:
        if e < f_:
            z = Z1 + lerp(ROUND[e][0], -.34, (f_ - e) / (n - e))
        else:
            x = (XL if side < 0 else XR) + side * lerp(ROUND[f_][0], -.34, (e - f_) / (n - f_))
    if j < 3:
        z = Z0 + (0, .012, .10)[j]
    top = [9]
    if e < n and (f_ >= n or e <= f_):
        k = wild(z, side * 4, 1)
        x = (XL if side < 0 else XR) + side * ROUND[e][0] * (k if e in (1, 2, 3) else 1)
        top.append(ROUND[e][1] * (1 if e < 2 else .80 + .22 * k))
    if f_ < n and (e >= n or f_ <= e):              # the gable you see from the yard,
        k = wild(x, 8, 1)
        z = Z1 + .01 + ROUND[f_][0] * (k if f_ in (1, 2, 3) else 1)
        top.append(ROUND[f_][1] * (1 if f_ < 2 else .80 + .22 * k))
    elif j < 3:                                     # and the one that nobody does
        top.append((.02, .17, .28)[j])
    deep = .31 + .11 * noise.noise(V((x * .55, z * .5, 3))) + .04 * noise.noise(V((x * 1.7, z * 1.4, 5))) - .10 * math.exp(-((x - RIDGE(z).x) / .5) ** 2)
    return V((x, roof(x, z) + min(deep, *top), z))


snowy.sheet(drift, NX, NZ, "c_snow")

# -- the ground outside, before the windows, which look on it ----------------------------------------------------------
YARD, RAD = V((.6, 0, 15.3)), (8.3, 6.5)
POND, PR = V((-3.2, 0, 16.4)), (2.7, 2.1)
ICE = -.50
out_of = lambda x, z: math.hypot((x - YARD.x) / RAD[0], (z - YARD.z) / RAD[1])
PATH = [V((3.0, 0, 9.6)), V((2.6, 0, 11.4)), V((1.2, 0, 12.8)), V((-.6, 0, 14.4))]


def path_off(x, z):
    best = 9
    for a, b in zip(PATH, PATH[1:]):
        d = b - a
        t = max(0, min(1, ((x - a.x) * d.x + (z - a.z) * d.z) / (d.x * d.x + d.z * d.z)))
        best = min(best, math.hypot(x - a.x - d.x * t, z - a.z - d.z * t))
    return best


def hill(x, z):
    h = -.30 + .16 * noise.noise(V((x * .33, z * .33, 2))) + .05 * noise.noise(V((x * 1.1, z * 1.1, 5)))
    h += .055 * (1 - abs(noise.noise(V((x * .45 + z * .30, z * 1.35 - x * .35, 7))))) ** 3        # ridges that the wind has cut
    h -= .12 * smooth(1 - path_off(x, z) / .85)
    e = out_of(x, z)
    bank = smooth((e - .93) / .30)
    h += bank * (1.55 + .5 * noise.noise(V((x * .25, z * .25, 8)))) + max(0, e - 1.2) * 1.5
    near = min(1, math.hypot(max(0, abs(x + .3) - 4.9), max(0, z - 8.9, -3 - z)) / 1.4)
    h = lerp(-.34, h, smooth(near))                                  # flat under the cottage and its step
    d = math.hypot((x - POND.x) / PR[0], (z - POND.z) / PR[1])
    return h if d > 1.45 else lerp(ICE - .22, h, smooth((d - .92) / .5))


GX = [-40, -30, -20, -15, -12, -10, *[-8.6 + .55 * i for i in range(35)], 11, 13, 16, 21, 30, 40]
GZ = [-22, -10, -5, -2.5, 1, 4, 6.5, 8, *[9 + .50 * i for i in range(27)], 23.2, 25, 28, 33, 40, 48]
high = [[hill(x, z) for z in GZ] for x in GX]


def level(x, z):
    """The height of the net itself, so that what stands on it neither floats nor sinks."""
    i = next(k for k in range(len(GX) - 1) if x <= GX[k + 1])
    j = next(k for k in range(len(GZ) - 1) if z <= GZ[k + 1])
    u, v = (x - GX[i]) / (GX[i + 1] - GX[i]), (z - GZ[j]) / (GZ[j + 1] - GZ[j])
    a, b, c, d = high[i][j], high[i + 1][j], high[i][j + 1], high[i + 1][j + 1]
    return min(a + (b - a) * u + (d - b) * v, a + (d - c) * u + (c - a) * v) if abs(a + d - b - c) > .02 else a + (b - a) * u + (c - a) * v


on = lambda x, z, up=0: V((x, level(x, z) + up, z))
ground = r.part("snowfield", solid=True, smooth_angle=80, lm=.6)
ground.sheet(lambda u, v: V((GX[round(u * (len(GX) - 1))], high[round(u * (len(GX) - 1))][round(v * (len(GZ) - 1))], GZ[round(v * (len(GZ) - 1))])), len(GX) - 1, len(GZ) - 1, "c_snow")
# All of this is baked, and the next room is 160 m off: so the far things are small and near, and look as if they were not.
FROM, PULL = V((0, 1.6, 10)), .8
nearer = lambda q: FROM + (q - FROM) * PULL
r.sky(62, "c_sky", .85, (0, -6, 10), segments=36).rig["lm"] = .02

# Mountains, and the forest between: dark at the foot, and white where the moon gets at them.
far = r.part("mountains", loose=True, lm=0)
RING = 96


def ridge(k, row):
    a = 2 * math.pi * k / RING
    way = V((math.sin(a), 0, math.cos(a)))
    tall = 7.5 + 9 * abs(noise.noise(way * 1.9 + V((3, 0, 1)))) ** .8 * 1.6 + 3.2 * noise.noise(way * 7) + 1.1 * noise.noise(way * 19)
    rad, y = ((50, -2), (52, .24 * tall + 1.0 * noise.noise(way * 11)), (54.5, .52 * tall + 1.5 * noise.noise(way * 13 + V((0, 0, 4)))), (57, .76 * tall + 1.0 * noise.noise(way * 17)), (59, tall))[row]
    return nearer(V((0, 0, 10)) + way * rad + UP * y)


def moonlit(c):
    q = noise.noise(c * .23) + .6 * noise.noise(c * .7)
    f_ = max(0, min(1, (c.y / PULL - 3.0) / 8 + q * .55))
    side = .5 + .5 * noise.noise(V((c.x * .16, c.y * .3, c.z * .16)))
    return mix(mix("#07101b", "#0d1a29", side), mix("#22384f", "#4a6886", side), f_)


far.sheet(lambda u, v: ridge(round(u * RING), round(v * 4)), RING, 4, "c_far", colour=moonlit)


def distant(x, z, tall, lit):
    """One of a great many: a picture of a fir, that faces the yard. picture_firs.py took it, and its foot is .15 up in 8.2."""
    k, cell = tall / 7.1, rng.randrange(8)
    foot = level(x, z) - .10 - .08 * k
    air = lerp(.70, 1, lit)                                      # the picture has the night air in it: more of that, further off
    u, v = (cell % 4) / 4, (cell // 4) / 2
    turn = math.degrees(math.atan2(YARD.x - x, 11 - z)) + rng.uniform(-9, 9)
    box = (u + .004, v + .002, u + .246, v + .498) if rng.random() < .5 else (u + .246, v + .002, u + .004, v + .498)
    woods.card(4.1 * k * rng.uniform(.92, 1.12), 8.2 * k, (x, foot, z), "c_wood", (0, turn, 0), base=True, uv_box=box, colour=(air * .96, air, air))
    if out_of(x, z) < 2.7 and z > 9:                             # the snow has drifted up against the nearest
        d = V((x - YARD.x, 0, z - 11)).normalized()
        by = random.Random(round(x * 100))                       # not the room's own, or all that comes after would move
        s, long, h_, own = V((d.z, 0, -d.x)), 1.75 * k * by.uniform(.8, 1.1), .42 * k * by.uniform(.7, 1.2), by.uniform(0, 50)

        def drift(u, v):
            q = V((x, 0, z)) + s * ((2 * u - 1) * long) + d * lerp(-1.15 * k, .35, v)
            lump = math.sin(math.pi * u) ** .8 * (.8 + .8 * noise.noise(V((u * 3, v, own))))
            return on(q.x, q.z, lerp(-.06, h_, smooth(v * 1.15)) * lump - .02)

        def dim(c):
            """It is out of reach of the light volume, so it brings its own light: that of the field where it begins, less towards the trees."""
            t = max(0, min(1, (c.y - level(c.x, c.z)) / h_)) + .12 * noise.noise(V((c.x, 0, c.z)) * 1.3)
            seen = mix("#4a687f", "#34495a", max(0, min(1, t)))              # as it is to look like at night,
            return tuple(a / (b * .4) for a, b in zip(seen, (.585, .611, .663)))    # through the picture and the power of c_drift
        banked.append((drift, dim))


banked = []
woods = r.part("woods", loose=True, lm=0, smooth_angle=70)
n = 0
while n < 130:
    a, d = rng.uniform(0, 360), rng.uniform(1.95, 3.8)
    x, z = YARD.x + sin(a) * RAD[0] * d, YARD.z + cos(a) * RAD[1] * d
    if (abs(x) < 7.5 and z < 9) or z < -12 or (abs(x) < 5 and z < 1):
        continue
    distant(x, z, rng.uniform(4.6, 9.2) * (1 if z > 6 else .8), max(0, min(1, (d - 1.9) / 1.9 + rng.uniform(-.2, .2))))
    n += 1
for drift, dim in banked:
    woods.sheet(drift, 6, 2, "c_drift", colour=dim)

# The curtains of light. The sky has its own that drift; these hang in front of them, in folds, and are brightest where a
# fold faces you, so that each comes out in rays. They fade where they turn away.
LENGTH = {"c_aurora": 13, "c_aurora_high": 25}


def curtain(name, mat, turns, rad, foot, tall, folds, seed, period, n=150, fringe=1.5):
    p = r.part(name, (0, 0, 8), loose=True, lm=0, floats=True, smooth_angle=89, idle=dict(rock=[0, 1.2, 0], period=period, offset=seed))

    def at(u):
        t = 2 * u - 1
        end = abs(t)                    # at either end it turns and goes straight away from you, and so goes out
        a = lerp(turns[0], turns[1], .5 + .25 * (3 * t - t ** 3)) + 7 * noise.noise(V((u * 3.1, seed, 0))) * (1 - end ** 4)
        d = rad + 5.5 * noise.noise(V((u * 4.2, seed, 3))) + 15 * max(0, (end - .72) / .28) ** 1.6
        a += (1 - end ** 6) * 1.7 * math.sin(u * folds * 6.28 + 2.5 * noise.noise(V((u * 9, seed, 6)))) + (1 - end ** 6) * .55 * math.sin(u * folds * 2.7 * 6.28 + seed)
        q = (a - turns[0]) / (turns[1] - turns[0])           # by where it is, not by how far along: so two folds that overlap end level
        return far_off(V((sin(a) * d, foot + d * .06 - 2.7 + 2.4 * noise.noise(V((q * 5, seed, 9))) + 1.2 * math.sin(q * 5 + seed), cos(a) * d)))
    far_off = lambda q: nearer(q + V((0, 0, 8))) - V((0, 0, 8))
    thin = lambda u: 1 - .93 * smooth((abs(2 * u - 1) - .70) / .30)        # it goes out in a wisp at either end
    lean = V((0, 1, .10)).normalized()
    # Up from the foot it goes from bright to nothing over its length; below, over a metre or so.
    p.sheet(lambda u, v: at(u) + lean * (PULL * tall * v * thin(u)), n, 2, mat, uv_scale=(1, tall), soft_to=180)
    p.sheet(lambda u, v: at(u) - UP * (PULL * fringe * (1 - v) * thin(u)), n, 1, mat, uv_scale=(1, -LENGTH[mat]), uv_at=(0, LENGTH[mat]), soft_to=180)


curtain("aurora", "c_aurora", (-58, 44), 45, 13.5, 13, 17, 1, 41)
curtain("aurora_high", "c_aurora_high", (-66, 60), 47, 15.5, 25, 13, 4, 57, n=110, fringe=3)
curtain("aurora_far", "c_aurora", (22, 112), 49, 15, 11, 12, 7, 49, n=110)

# -- the pond, and the fall that froze on its way into it --------------------------------------------------------------
pond = r.part("pond", solid=True, lm=.5)


def rime(c):
    """Black where it is clear, white along the old cracks and where snow has blown over it."""
    q = V((c.x * .55, 0, c.z * .55))
    e = math.hypot((c.x - POND.x) / PR[0], (c.z - POND.z) / PR[1])
    crack = max(0, 1 - abs(noise.noise(q * .8 + V((9, 0, 4)))) * 13)
    return mix("#2a4d5c", "#dcebf2", max(0, min(1, .30 + .55 * noise.noise(q * 1.3) + .5 * crack + smooth((e - .72) / .4))))


HOLE = V((-2.35, ICE, 15.75))
HR = .30


def sheet_of_ice(u, v):
    a = 2 * math.pi * (1 - u)
    rim = V((HOLE.x + math.cos(a) * HR, ICE, HOLE.z + math.sin(a) * HR))
    edge = V((POND.x + math.cos(a) * PR[0] * 1.22, ICE, POND.z + math.sin(a) * PR[1] * 1.22))
    return rim.lerp(edge, v ** 1.4)


pond.sheet(sheet_of_ice, 56, 14, "c_ice", colour=rime)


def chunk(p, at, size, seed):
    """Ice that an axe let go: flat where it broke, its edges already going round, clear below and white with frost on top."""
    own = random.Random(seed + 60)
    b = bmesh.new()
    for i in range(9):                  # no two of its corners close together, or it would come out as a pebble
        a, up = 137.5 * i + own.uniform(-22, 22), (i + .5) / 9 * 2 - 1
        wide = math.sqrt(1 - up * up * .72)
        b.verts.new((cos(a) * wide * size * own.uniform(.92, 1.25), up * size * own.uniform(.50, .72), sin(a) * wide * size * own.uniform(.66, .92)))
    hull = bmesh.ops.convex_hull(b, input=b.verts[:])
    bmesh.ops.delete(b, geom=[v for v in {*hull["geom_interior"], *hull["geom_unused"]} if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    p._round_edges(b, size * .085)
    bmesh.ops.triangulate(b, faces=[q for q in b.faces if len(q.verts) > 4])
    low = min(v.co.y for v in b.verts)
    flat = b.faces.layers.int.verify()
    kind = {}
    for v in b.verts:
        kind[v] = max((q.normal.y for q in v.link_faces if q[flat] == 1), default=0)
    p._take(b, "c_ice", place(tuple(at + UP * (-low - .006)), (own.uniform(-7, 7), own.uniform(0, 360), own.uniform(-7, 7))), colour=lambda c: mix(mix("#4f93ad", "#a9d6e6", smooth((c.y - at.y) / (size * .9))), "#ffffff", max(0, min(1, .30 + 1.3 * noise.noise(c * 13) + .5 * smooth((c.y - at.y - size * .55) / (size * .4))))))

pond.lathe([(HR, 0), (HR * .985, -.05), (HR * .97, -.24)], tuple(HOLE), "c_ice", 56, caps=False, colour="#8fbccc")
# What was cut out to make it, and the slush.
pond.lathe([(.27, 0), (.285, .02), (.28, .13), (.26, .15), (0, .152)], tuple(HOLE + V((-.62, .045, .28))), "c_ice", 22, (8, 0, 5), wobble=.06, colour="#b9dbe6")
for k in range(9):
    a, d = k * 40 + rng.uniform(-12, 12), HR * rng.uniform(1.12, 1.45)
    size = rng.uniform(.035, .075)
    [rng.random() for _ in range(3)]    # what it took to turn a round one
    chunk(pond, HOLE + V((sin(a) * d, 0, cos(a) * d)), size, k)
water = r.part("fishing_hole", tuple(HOLE - UP * .09), water=dict(deep=.4, volume=.5), freeze=dict(ice="skin_of_ice", thaws=90), loose=True)
water.lathe([(HR * .99, 0), (0, .0005)], (0, 0, 0), "c_water", 28, caps=False)
skin = r.part("skin_of_ice", tuple(HOLE - UP * .035), solid=True, loose=True)
skin.lathe([(HR * .992, -.02), (HR * .992, 0), (HR * .5, .004), (0, .002)], (0, 0, 0), "c_ice", 28, caps=False, colour=lambda c: mix("#8fc0d0", "#eef8fb", max(0, min(1, .5 + noise.noise(c * 9)))))

CLIFF = V((-6.5, 0, 17.6))
rocks = r.part("rocks", solid=True, smooth_angle=50, lm=.5)
for k, (dx, dz, y, s, sx, sy) in enumerate(((-.6, -.2, .3, 1.35, 1, 1.05), (-1.1, 1.3, .5, 1.3, 1.1, 1.0), (-.1, 1.1, .1, .85, 1, .9), (.05, -1.25, .0, .8, 1, .9), (-1.2, -1.6, .4, 1.25, 1, 1.0), (.7, 1.9, -.2, .55, 1.1, .7), (.62, -1.75, -.2, .5, 1, .7))):
    q = CLIFF + V((dx, 0, dz))
    crag(rocks, (q.x, level(q.x, q.z) * .4 + y - .25, q.z), (1.24 * s * sx, 1.18 * s * sy, 1.24 * s), "c_stone",
         lambda c: mix("#000000", mix("#565c61", "#8a8c88", max(0, min(1, .5 + .7 * noise.noise(c * 1.7) + .3 * noise.noise(V((c.x, c.y * 6, c.z)))))), .80), 70 + k, snow=(rocks, "c_snow"), deep=.10 + .05 * s)
fall = r.part("frozen_fall", solid=True, smooth_angle=60, lm=.5, touch=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.4, burst="shards", count=4, burstcolour="#e4f5ff"))
# It came over in many ropes, that froze to one another: pipes and hollows from the lip to the pond.
fw, fs = V((1, 0, -.42)).normalized(), V((.42, 0, 1)).normalized()
own = random.Random(16)
FW = 1.12


def pipes(s):
    """How full it is there, from 0 in the hollows to 1."""
    big, small = abs(math.sin(s * 11 + 1.7 * noise.noise(V((s * 2.3, 0, 1))))) ** .7, abs(math.sin(s * 31 + 2.2 * noise.noise(V((s * 5, 0, 4))))) ** .8
    return .68 * big + .32 * small


def veil(u, v):
    s = lerp(-FW, FW, u)
    rim = 1 - (abs(s) / FW) ** 5
    q = pipes(s)
    lip = 1.40 - .24 * abs(s) + .05 * noise.noise(V((s * 3, 5, 0)))
    out = (.50 + .16 * math.cos(s * 2.2)) * (.30 + .70 * rim)
    line = ((-.62, lip - .10), (-.15, lip + .02), (out * .45, lip - .05), (out * .82, lip - .30), (out * .96, lerp(lip, ICE, .48)), (out * 1.0, lerp(lip, ICE, .80)), (out * 1.16 + .05 * q, ICE - .04))
    t = v * (len(line) - 1)
    i = min(len(line) - 2, int(t))
    (a0, b0), (a1, b1) = line[i], line[i + 1]
    t = smooth(t - i) * .4 + (t - i) * .6
    a, b = lerp(a0, a1, t), lerp(b0, b1, t)
    swell = (.030 + .115 * smooth((v - .15) / .35)) * q * rim * (1 + .35 * noise.noise(V((s * 6, b * 2.2, 3))))
    return V((CLIFF.x, 0, CLIFF.z)) + fs * (s + .025 * noise.noise(V((s * 3, b * 1.6, 8)))) + fw * (a + swell * min(1, 2 * v)) + UP * (b + swell * (.5 if v < .4 else 0))


def frozen(c):
    s = (c - CLIFF).dot(fs)
    return mix("#5fa3bd", "#f3fbff", max(0, min(1, .10 + .78 * pipes(s) + .35 * noise.noise(V((c.x * 4, c.y * 1.5, c.z * 4))) + .25 * smooth((c.y - .95) * 3))))


fall.sheet(lambda u, v: veil(1 - u, v), 58, 14, "c_ice", colour=frozen)
rocks.sheet(lambda u, v: (lambda s: V((CLIFF.x, 0, CLIFF.z)) + fs * s + fw * lerp(-.80, .12 + .05 * noise.noise(V((s * 3, 1, 1))), v) + UP * (1.36 - .24 * abs(s) + .23 * max(0, 1 - (2 * v - 1) ** 4) ** .6 * max(0, 1 - (abs(s) / 1.18) ** 6) * (1 + .35 * noise.noise(V((s * 2.2, v * 2, 6)))) - .03))(lerp(1.18, -1.18, u)), 18, 7, "c_snow")
for k in range(8):
    q = CLIFF + fs * ((k - 3.5) * .30) + fw * rng.uniform(.62, .86)
    fall.rock(rng.uniform(.13, .24), (q.x, ICE + .02, q.z), "c_ice", (1, .55, 1), .35, 2, colour="#d3eaf2")
r.spot("glow", tuple(CLIFF + fw * 1.5 + UP * .5), colour="#5fe8c0", power=.5, reach=4, bulb=.4)

# A stool, and a stick with a line on it, for whoever has the patience.
q = HOLE + V((.86, .004, -.42))
st = r.part("ice_stool", tuple(q), solid=True, lm=0, smooth_angle=60)
st.lathe([(0, .399), (.150, .40), (.166, .408), (.170, .425), (.166, .440), (.150, .446), (0, .447)], (0, 0, 0), "c_log", 28, caps=False, colour="#d9b890")
for k in range(3):
    timber(st, (sin(120 * k) * .19, 0, cos(120 * k) * .19), (sin(120 * k) * .10, .405, cos(120 * k) * .10), .017, "c_log", "#b9966c", seg=9, nu=1, seed=k)
r.spot("seat", tuple(q + UP * .45), (0, -64, 0), name="ice_stool", text="Wait for a bite", size=[.4, .2, .4])
rod = r.part("ice_rod", tuple(HOLE + V((.36, .003, .10))), (0, -72, 0), turned=True, loose=True, grab=dict(name="Stick and line", mass=.2, sounds=["wood_0"], volume=.3))
# A hazel switch that somebody peeled where it is held, notched, and wound with more line than this pond will ever want; a forked twig
# to lie in; and at the end of the line a float, turned and dipped in red, a shot to sink it, and a bent pin.
switch, girth = through([(0, .012, -.100), (.003, .038, -.048), (0, .066, .008), (-.004, .118, .110), (.003, .172, .215), (0, .235, .340)], [.0112, .0106, .0100, .0084, .0062, .0034], 4)
for k, more in ((4, .0008), (9, .0022), (10, .0010), (13, .0020), (17, .0014)):     # where its twigs were cut off
    girth[k] += more
rod.tube(switch, girth, "c_grey", seg=8, _smooth=True, colour=lambda c: mix("#ffe2b4", "#b39474", smooth((c.z + .034) / .006)))
rod.tube([switch[13] + V((-.001, .004, 0)), switch[13] + V((-.004, .016, .010))], [.0040, .0026], "c_grey", seg=6, _smooth=True, colour="#d8b98c")
turn_ = lambda a, b, n, rad: [switch[0].lerp(switch[4], 1) + V((cos(360 * k_) * rad, 0, 0)) + V((0, .906, -.424)) * (sin(360 * k_) * rad) + V((0, .424, .906)) * lerp(a, b, k_ / n) for k_ in (i / 7 for i in range(7 * n + 1))]
rod.tube(turn_(.004, .024, 5, .0128), .0023, "c_enamel", seg=4, _smooth=True, colour="#d9c9a0")
rod.tube(turn_(.026, .008, 3, .0158), .0022, "c_enamel", seg=4, _smooth=True, colour="#cdbb90")
rod.tube([switch[4] + V((.010, .018, .020)), switch[9] + V((0, .012, 0)), switch[14] + V((0, .0095, 0)), switch[-1] + V((0, .0045, -.004))], .0007, "ink", seg=3, caps=False)
for k in (-9, -3, -.6):                 # whipped with red thread, so as not to split
    q = switch[-1].lerp(switch[-2], -k / 14)
    rod.lathe([(.0040, -.0028), (.0052, -.0018), (.0052, .0018), (.0040, .0028)], tuple(q), "c_enamel", 9, (63, 0, 0), caps=False, colour="#a63a32")
rod.tube([(0, .2385, .3385), (0, .2300, .3445), (0, .150, .3580), (0, .078, .3690)], .0008, "ink", seg=3)
rod.lathe([(0, -.0300), (.0016, -.0290), (.0020, -.0170), (.0062, -.0130), (.0128, -.0040), (.0140, .0020), (.0142, .0030), (.0118, .0105), (.0062, .0165), (.0030, .0200), (.0024, .0330), (0, .0340)], (0, .045, .370), "c_enamel", 16,
          (6, 0, 3), caps=False, colour=lambda c: "#f3ead6" if c.y < .0475 else "#c23a34" if c.y < .064 else "#33261c")
rod.tube([(0, .016, .3700), (.001, -.004, .3705)], .0007, "ink", seg=3)
rod.lathe([(0, -.0034), (.0030, -.0016), (.0032, .0010), (0, .0032)], (.0004, .008, .3702), "c_iron", 8, caps=False)
rod.tube([(.001, -.002, .3705), (.001, -.014, .3705), (.001, -.0185, .3728), (.001, -.0185, .3765), (.001, -.0130, .3790)], .0008, "brass_dull", seg=4, _smooth=True)
fork = switch[8] - UP * .010
for s in (-1, 1):
    rod.curve([tuple(fork + V((s * .015, .022, -.003))), tuple(fork + V((s * .010, .003, 0))), tuple(fork + V((s * .010, -.022, .002))), (s * .036, .0, fork.z + .012 * s)], [.0040, .0052, .0062, .0066], "c_grey", seg=7, steps=2, colour="#c4a582")

# -- firs, close to ---------------------------------------------------------------------------------------------------
# All of each is inside the light volume (r.air, at the end). A bough beyond it is lit like the hearth.
near = r.part("firs", lm=0, smooth_angle=75)
for a, d, tall, wide in ((-78, 1.36, 5.6, 1.75), (-62, 1.54, 6.9, 1.8), (-22, 1.34, 5.2, 1.6), (-3, 1.42, 6.6, 1.9), (30, 1.33, 4.7, 1.5), (52, 1.40, 6.9, 2.0), (76, 1.34, 5.4, 1.7), (103, 1.36, 6.2, 1.8), (-38, 1.55, 6.4, 1.8)):
    x, z = YARD.x + sin(a) * RAD[0] * d, YARD.z + cos(a) * RAD[1] * d
    laden(near, "c_firs", tuple(on(x, z, -.34)), tall, wide, rng, tiers=13 if tall > 6 else 11, boughs=7)      # its lowest boughs lie on the snow
for x, z, tall, wide in ((-7.9, 5.4, 4.6, 1.5), (-8.8, 7.6, 5.8, 1.7), (1.55, 19.6, 1.9, .8)):
    laden(near, "c_firs", tuple(on(x, z, -.30 if tall > 3 else -.12)), tall, wide, rng, tiers=9 if tall > 3 else 7, boughs=7)

# -- a fence, up to its knees ---------------------------------------------------------------------------------------------
fence = r.part("fence", solid=True, lm=0, smooth_angle=75)
posts = []
for a in range(-104, 130, 17):
    k = .965 + .02 * math.sin(a)
    x, z = YARD.x + sin(a) * RAD[0] * k, YARD.z + cos(a) * RAD[1] * k
    bare = math.hypot(x - CLIFF.x, z - CLIFF.z) < 1.9 or (abs(x) < 5.6 and z < 10.0)
    posts.append(None if bare else on(x, z))
for k, q in enumerate(posts):
    if q is None:
        continue
    top = q + V((rng.uniform(-.05, .05), .98 + rng.uniform(-.06, .06), rng.uniform(-.05, .05)))
    timber(fence, q - UP * .4, top, .060, "c_grey", worn(rng), seg=10, nu=2, seed=k, r1=.050, caps=(False, "#b9a892"))
    fence.lathe([(.060, -.02), (.078, .012), (.070, .052), (.040, .084), (0, .094)], tuple(top), "c_snow", 10, caps=False, wobble=.08)
    b = posts[k + 1] if k + 1 < len(posts) else None
    if b is None:
        continue
    for h_ in (.42, .80):
        lo, hi = q + UP * (h_ + rng.uniform(-.05, .05)), b + UP * (h_ + rng.uniform(-.05, .05))
        d = (hi - lo).normalized()
        timber(fence, lo - d * .16, hi + d * .16, .038, "c_grey", worn(rng), seg=7, nu=2, seed=k + 40, r1=.032, caps=("#b9a892", "#b9a892"))
        # Snow lies along the top of each.
        fence.sheet(lambda u, v: lo.lerp(hi, .03 + .94 * u) + UP * (.030 + (.045 + .02 * noise.noise(V((u * 6, k, h_)))) * (1 - (2 * v - 1) ** 2) * min(1, 9 * u, 9 * (1 - u))) + d.cross(UP) * ((.5 - v) * .066), 7, 3, "c_pillow", colour="#ffffff")
# And what really stops people, where the fence and the banks are.
for k in range(24):
    a = 15 * k
    x, z = YARD.x + sin(a) * RAD[0] * 1.03, YARD.z + cos(a) * RAD[1] * 1.03
    if abs(x) < 4.2 and z < 9.2:
        continue
    way = V((RAD[0] * cos(a), 0, -RAD[1] * sin(a)))
    r.collider((way.length * math.radians(15) * 1.25, 9, .3), (x, 3, z), (0, math.degrees(math.atan2(-way.z, way.x)), 0))

# Nor round the corners of the cottage: it has drifted up there, higher than anybody would want to wade.
drifts = r.part("drifts", solid=True, lm=.5, smooth_angle=80)
for cx, cz, rx, rz, tall in ((5.75, 8.05, 2.15, 2.5, 1.85), (-5.75, 9.0, 2.45, 2.0, 1.75)):
    def mound(u, v):
        a, d = 2 * math.pi * (1 - u), v
        q = noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, cx)))
        x, z = cx + math.cos(a) * rx * d * (1 + .16 * q), cz + math.sin(a) * rz * d * (1 + .16 * q)
        cut_ = .09 * noise.noise(V((x * 2.3, z * 2.3, 6))) * min(1, 4 * (1 - d)) + .17 * (1 - abs(noise.noise(V((x * .8 + z * .9, z * 1.9 - x * .7, 4))))) ** 3 * math.sin(math.pi * min(1, d * 1.1))
        return V((x, cut_ + lerp(level(x, z) - .12, tall - .34 + .13 * noise.noise(V((x * 1.4, z * 1.4, 2))), (.5 + .5 * math.cos(math.pi * d)) ** .85), z))
    drifts.sheet(mound, 30, 11, "c_snow")
r.collider((.3, 9, 2.8), (4.55, 3, 8.75), (0, 27, 0))
r.collider((2.4, 9, .3), (-4.75, 3, 9.35), (0, -24, 0))

# -- the way out: the step, its door, and the window beside it ------------------------------------------------------------------
stoop = r.part("stoop", solid=True, smooth_angle=50)
DS0, DS1, DD = -.05, 4.02, 1.62
for k in range(9):
    z, y = -.21 - (k + .5) * DD / 9, -.052 + rng.uniform(-.004, .004)
    into(stoop, BM, lambda p: hewn(p, (DS0 + rng.uniform(-.03, .03), y, z), (DS1 + rng.uniform(-.03, .03), y, z), DD / 9 - .012, .055, "c_grey", mix("#d8c6ae", "#a8937a", rng.random()), n=4, rough=.003, seed=k))
for s in (DS0 + .10, (DS0 + DS1) / 2, DS1 - .10):
    into(stoop, BM, lambda p: hewn(p, (s, -.165, -.20), (s, -.165, -.17 - DD), .12, .17, "c_grey", "#8d7a66", n=2))
into(stoop, BM, lambda p: hewn(p, (.30, -.245, -.36 - DD), (2.10, -.245, -.34 - DD), .34, .10, "c_grey", "#b9a48a", n=4, seed=4))
into(stoop, BM, lambda p: p.box((OUTDOOR[1] - OUTDOOR[0], .06, .27), (sum(OUTDOOR[:2]) / 2, -.026, -.105), "c_grey", bevel=.008, colour="#b9a48a"))
# Swept, but not lately: snow in the corners, and against the wall.
swept = r.part("deck_snow", lm=.5, smooth_angle=80)
for s, z, w, d, h_ in ((3.42, -.78, .52, .55, .15), (DS0 + .36, -1.35, .30, .40, .10), (2.05, -.44, .75, .17, .07)):
    def heap(u, v):
        a, b = 2 * u - 1, 2 * v - 1
        a, b = a * math.sqrt(1 - b * b / 2), b * math.sqrt(1 - a * a / 2)          # a square made round
        k = max(0, 1 - a * a - b * b)
        far_ = 1 + .30 * noise.noise(V((a * 1.6, b * 1.6, s * 3))) + .12 * noise.noise(V((a * 5, b * 5, s * 3)))
        return BM @ V((s + a * w * far_, -.032 + h_ * k ** .85 * (1 + .5 * noise.noise(V((a * 2.4, b * 2.4, s)))), z + b * d * min(1, far_)))
    swept.sheet(heap, 14, 10, "c_snow")
for s in (DS0 + .05, DS1 - .05):       # a post at each corner, and a rail to one side
    into(stoop, BM, lambda p: timber(p, (s, -.5, -.14 - DD), (s, .98, -.14 - DD), .062, "c_log", worn(rng), seg=12, nu=2, seed=int(s * 9), caps=(False, "#d8c8b4")))
    swept.lathe([(.064, -.020), (.082, -.004), (.088, .022), (.080, .056), (.054, .088), (.024, .102), (0, .105)], tuple(BM @ V((s, .98, -.14 - DD))), "c_snow", 16, caps=False, wobble=.06, lean=(.01, -.012))
for y, rad in ((.80, .040), (.40, .034)):
    into(stoop, BM, lambda p: timber(p, (DS1 - .05, y, -.16), (DS1 - .05, y, -.10 - DD), rad, "c_log", worn(rng), seg=10, nu=2, seed=3 + int(y * 9)))
stoop.sheet(lambda u, v: BM @ V((DS1 - .05 + (v - .5) * .07, .83 + .05 * (1 - (2 * v - 1) ** 2) * min(1, 8 * u, 8 * (1 - u)), -.26 - u * (DD - .28))), 8, 4, "c_pillow", colour="#ffffff")


def lining(p, m, hole):
    """What a hole in a log wall is finished with: four planks as deep as the wall, and flat boards round it on both faces."""
    s0, s1, y0, y1 = hole
    foot = y0 < 0
    y0 = max(0, y0)
    deep, mid, t = .345, -.030, .042
    wood, pale = "c_grey", "#dcc7a6"

    def make(q):
        for s, k in ((s0, 1), (s1, -1)):
            q.box((t, y1 - y0, deep), (s + k * t / 2, (y0 + y1) / 2, mid), wood, bevel=.004, colour=pale)
        for y in (y1 - t / 2,) if foot else (y1 - t / 2, y0 + t / 2):
            q.box((s1 - s0 - 2 * t - .002, t, deep), ((s0 + s1) / 2, y, mid), wood, bevel=.004, colour=pale)
        for face, tint in ((1, pale), (-1, "#b7a386")):
            z = mid + face * (deep / 2 + .011)
            for s, k in ((s0, -1), (s1, 1)):
                q.box((.115, y1 - y0 + (0 if foot else .02), .028), (s + k * .040, (y0 + y1) / 2 - (0 if foot else .01), z), wood, bevel=.006, colour=tint)
            q.box((s1 - s0 + .27, .135, .034), ((s0 + s1) / 2, y1 + .050, z + face * .002), wood, (0, 0, .5), bevel=.006, colour=tint, taper=.985)
            if not foot:
                q.box((s1 - s0 + .24, .045, .10 if face > 0 else .085), ((s0 + s1) / 2, y0 - .010, z + face * .030), wood, bevel=.010, colour=tint)
                q.box((s1 - s0 + .12, .075, .024), ((s0 + s1) / 2, y0 - .070, z - face * .001), wood, bevel=.006, colour=tint)
    into(p, m, make)


def sash(p, w, h, bars, at=(0, 0, 0), stile=.062, deep=.042, foot=.085, mat="c_log", tint="#e8c89c", bar=.026):
    """A frame with bars, its lower corner at at, seen from both sides. It says where its panes go: middle and size."""
    x, y, z = at
    for s in (stile / 2, w - stile / 2):
        p.box((stile, h, deep), (x + s, y + h / 2, z), mat, bevel=.005, colour=tint, spin_uv=1)
    p.box((w - 2 * stile + .002, stile, deep - .002), (x + w / 2, y + h - stile / 2, z), mat, bevel=.005, colour=tint)
    p.box((w - 2 * stile + .002, foot, deep - .002), (x + w / 2, y + foot / 2, z), mat, bevel=.005, colour=tint)
    iw, ih = w - 2 * stile, h - stile - foot
    for i in range(1, bars[0]):
        p.box((bar, ih + .004, deep * .7), (x + stile + iw * i / bars[0], y + foot + ih / 2, z), mat, bevel=.005, colour=tint, spin_uv=1)
    for i in range(1, bars[1]):
        p.box((iw + .004, bar, deep * .62), (x + w / 2, y + foot + ih * i / bars[1], z), mat, bevel=.005, colour=tint)
    return [(x + stile + iw * (i + .5) / bars[0], y + foot + ih * (j + .5) / bars[1], iw / bars[0] - bar * .9, ih / bars[1] - bar * .9) for i in range(bars[0]) for j in range(bars[1])]


def snow_on(p, m, s0, s1, y, z, d=.05, h_=.06, n=9, seed=0):
    """A line of it along a ledge."""
    p.sheet(lambda u, v: m @ V((lerp(s0, s1, u), y + h_ * (1 - (2 * v - 1) ** 2) * min(1, 7 * u, 7 * (1 - u)) * (1 + .4 * noise.noise(V((u * 7, seed, 0)))), z + (v - .5) * d)), n, 4, "c_pillow", colour="#ffffff")


# And banked against the bottom log, where nobody walks.
swept.sheet(lambda u, v: BM @ V((lerp(6.05, 3.98, u), -.44 + .42 * (1 - smooth(v)) * (.86 + .5 * noise.noise(V((u * 5, v * 2, 3)))), -.12 - v * (.86 + .3 * noise.noise(V((u * 4, 0, 8)))))), 12, 5, "c_snow")
frames = r.part("window_frames", solid=True, smooth_angle=40)
for m, hole in ((BM, OUTDOOR), (BM, BIG), (BM, CASEMENT), (LM, BEDSIDE)):
    lining(frames, m, hole)
T = .042
panes = r.part("panes", loose=True)


def glaze(m, hole, bars, z=-.06):
    s0, s1, y0, y1 = hole
    cells = []
    into(frames, m, lambda p: cells.extend(sash(p, s1 - s0 - 2 * T, y1 - y0 - 2 * T, bars, (s0 + T, y0 + T, z))))
    into(panes, m, lambda p: [p.card(w, h_, (x, y, z), "c_pane", both=True) for x, y, w, h_ in cells])
    for i in range(1, bars[1]):    # what has blown on to the bars outside
        snow_on(frames, m, s0 + T + .06, s1 - T - .06, y0 + T + .085 + (cells[1][1] - cells[0][1]) * i + .010, z - .024, .030, .022, 18, i)
    snow_on(frames, m, s0 + T + .01, s1 - T - .01, y0 + T - .003, -.142, .110, .055, 16, 5)


glaze(BM, BIG, (3, 2))
glaze(LM, BEDSIDE, (2, 1))
s0, s1, y0, y1 = BEDSIDE
r.part("breath_on_glass", tuple(LM @ V(((s0 + s1) / 2, (y0 + y1) / 2 + .012, -.026))), (0, spin(LM), 0), trace=dict(regrow=70, pixels=512), floats=True, loose=True, turned=True).card(s1 - s0 - 2 * T - .13, y1 - y0 - 2 * T - .15, (0, 0, 0), "fogged")

# The narrow one opens. Do not leave it.
s0, s1, y0, y1 = CASEMENT
w, h_ = s1 - s0 - 2 * T - .006, y1 - y0 - 2 * T - .006
CAS_AT = BM @ V((s0 + T + .003, y0 + T + .003, .060))
cas = r.part("casement", tuple(CAS_AT), (0, spin(BM), 0), turned=True, loose=True, solid=True, smooth_angle=40,
             hinge=dict(open=-105, axis="y", seconds=.8, text="Open the window", sound="creak_0", shuts="wood_1"))
cells = sash(cas, w, h_, (1, 3), stile=.055, foot=.07)
cg = r.part("casement_glass", tuple(CAS_AT), (0, spin(BM), 0), turned=True, loose=True, parent=cas)
for x, y, a, b in cells:
    cg.card(a, b, (x, y, 0), "c_pane", both=True)
cas.box((.020, .085, .008), (w - .028, h_ * .46, .025), "c_iron", bevel=.002, colour="#4a4a4c")
cas.tube([(w - .028, h_ * .46, .028), (w - .028, h_ * .46, .050), (w - .075, h_ * .455, .054)], [.006, .006, .0045], "c_iron", seg=8, colour="#4a4a4c", ends="round")

# Out into the snow.
s0, s1, _, y1 = OUTDOOR
w, h_ = s1 - s0 - 2 * T - .008, y1 - T - .016
DOOR_AT = BM @ V((s0 + T + .004, .010, .085))
door = r.part("snow_door", tuple(DOOR_AT), (0, spin(BM), 0), turned=True, loose=True, solid=True, smooth_angle=40,
              hinge=dict(open=-94, axis="y", seconds=1.0, text="Open or shut", sound="creak_1", shuts="door_close"))
cells = sash(door, w, h_ - .92, (2, 2), (0, .92, 0), stile=.095, foot=.06, deep=.050, tint="#d8ab74")
for k in range(5):                      # planks below, and the ledge and brace that hold them
    a, b = w * k / 5, w * (k + 1) / 5
    door.box((b - a - .004, .925, .040), ((a + b) / 2, .4625, 0), "c_log", bevel=.004, colour=mix("#d8ab74", "#b98a58", rng.random()), spin_uv=1)
for face in (-1, 1):
    for y in (.13, .80):
        door.box((w - .06, .105, .022), (w / 2, y, face * .030), "c_log", bevel=.005, colour="#c1925f")
        door.box((w * .52, .034, .006), (w * .27, y, face * .043), "c_iron", bevel=.002, colour="#3c3d40", taper=.9)    # strap hinges
        for x in (.05, .16, .30, .43):
            door.ball(.0075, (x * w + .02, y, face * .046), "c_iron", seg=8, colour="#55575a")
    hewn(door, V((.10, .185, face * .0275)), V((w - .10, .745, face * .0275)), .020, .095, "c_log", "#c1925f", n=1, rough=0)
    door.box((.032, .17, .007), (w - .047, 1.02, face * .029), "c_iron", bevel=.002, colour="#3c3d40")
    door.curve([(w - .047, 1.075, face * .031), (w - .047, 1.07, face * .070), (w - .047, 1.02, face * .078), (w - .047, .97, face * .070), (w - .047, .963, face * .031)], .0065, "c_iron", seg=8, steps=3, colour="#3c3d40")
dg = r.part("snow_door_glass", tuple(DOOR_AT), (0, spin(BM), 0), turned=True, loose=True, parent=door)
for x, y, a, b in cells:
    dg.card(a, b, (x, y, 0), "c_pane", both=True)

# -- the hearth ---------------------------------------------------------------------------------------------------------------
# In its own axes: x along the wall from the middle of the fire (left is more), y up, z into the room.
H = BM @ Matrix.Translation((FIRE, 0, 0))
HY = spin(BM)
hp = lambda x, y, z: tuple(H @ V((x, y, z)))
DEEP, UPPER_DEEP, WIDE, NARROW, MANTEL = .54, .40, 1.03, .79, 1.62
OPEN, SPRING, RAD_, CY = .52, .60, .725, .095
SLAB = .11                                                      # the top of the hearthstone
back_to = H.inverted()
arch = [(RAD_ * sin(a), CY + RAD_ * cos(a)) for a in (45.8, 36, 27, 18, 9, 0, -9, -18, -27, -36, -45.8)]
hearth = r.part("fireplace", solid=True, smooth_angle=50, lm=1.4)
# The mortar was raked out while it was soft, and lies two fingers behind the faces of the stones. It is a part of its own and not in the
# bake, where strips as narrow as these are black.
BED = .030
FACES = dict(proud=(.040, .049), bed=BED)
mortar = r.part("mortar", lm=0, smooth_angle=50)
W_ = WIDE + .009 + BED
into(mortar, H, lambda p: p.plate([(-W_, 0), (-OPEN, 0), (-OPEN, SPRING), *arch[1:-1][::-1], (OPEN, SPRING), (OPEN, 0), (W_, 0), (W_, MANTEL - .125), (-W_, MANTEL - .125)], DEEP + .1 + BED, (0, 0, 0), "c_mortar", offset=-.1,
                                  colour=lambda c: mix("#3a322b", "#ffffff", smooth((max(abs(c.x) - .515, c.y - .80)) / .04))))

# The firebox: bricks on edge round three sides of it, that lean in towards the back, and black above.
BOX = [(.503, DEEP - .10), (.40, .13), (-.40, .13), (-.503, DEEP - .10)]
sooty = random.Random(12)
into(mortar, H, lambda p: p.sheet(lambda u, v: V((BOX[round(u * 3)][0], lerp(.0, .84, v), BOX[round(u * 3)][1])), 3, 1, "c_soot", colour="#17120f", soft_to=1))
for (x0, z0), (x1, z1) in zip(BOX, BOX[1:]):
    run, ends_at = V((x1 - x0, 0, z1 - z0)), math.hypot(x1 - x0, z1 - z0)
    run.normalize()
    out_ = V((-run.z, 0, run.x)) * (-1 if V((-run.z, 0, run.x)).z < 0 else 1)
    if abs(x1 - x0) < .5:
        out_ = V((-math.copysign(abs(out_.x), x0), 0, abs(out_.z)))
    for row in range(11):
        y0, s = SLAB + .012 + .066 * row, -.113 * (row % 2) - .02
        while s < ends_at:
            a, b = max(.002, s + .004), min(ends_at - .002, s + .222)
            s += .226
            if b - a < .03:
                continue
            q = lambda t, y, d: V((x0, 0, z0)) + run * t + UP * y + out_ * d
            hot = sooty.uniform(-.12, .12) + smooth((y0 - .10) / .46)          # it burns clean low down, and is black higher up
            pts = [q(a, y0, .001), q(b, y0, .001), q(b, y0 + .058, .001), q(a, y0 + .058, .001)]
            lip = [q(a + .004, y0 + .004, .009), q(b - .004, y0 + .004, .009), q(b - .004, y0 + .054, .009), q(a + .004, y0 + .054, .009)]
            faces_ = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            if (lip[1] - lip[0]).cross(lip[3] - lip[0]).dot(out_) < 0:
                faces_ = [k[::-1] for k in faces_]
            into(mortar, H, lambda p: p.mesh([*pts, *lip], faces_, "c_soot", closed=False, colour=mix(mix("#70483a", "#4e362d", sooty.random()), "#130f0d", max(0, min(.96, hot)))))
hearth.sheet(lambda u, v: H @ V((lerp(-.514, .514, u), .835 - .10 * (1 - v), lerp(.10, DEEP - .05, v))), 2, 2, "c_soot", colour="#0d0b0a")
into(hearth, H, lambda p: p.box((2 * OPEN - .01, .03, DEEP - .10), (0, SLAB + .003, DEEP / 2 + .05), "c_soot", bevel=0, colour="#2c2623"))

# Fieldstone, split and laid to rough courses. The ones at the corners go round them, by turns long on one side and on the other, and so do
# those at the mouth of the fire. The arch is of wedges.
LV = [SLAB, .275, .445, SPRING, .80, 1.00, 1.22, 1.47]
W0, JT, ring_r = WIDE + .009, .0085, RAD_ + .188
OUT_A, OUT_B, JAMB = (.235, .165, .245, .17, .30, .16, .29), (.17, .33, .15, .31, .17, .34, .18), (.27, .155, .26)
lay = random.Random(41)


def clear_of_arch(q):
    x, y = q
    rad, a = math.hypot(x, y - CY), math.degrees(math.atan2(abs(x), y - CY))
    if rad < ring_r + JT and a < 46.6:
        if ring_r + JT - rad < rad * sin(46.6 - a):
            k = (ring_r + JT) / max(rad, .01)
            return x * k, CY + (y - CY) * k
        return math.copysign(rad * sin(46.6), x), CY + rad * cos(46.6)
    return q


def corner(s, wide_, deep_, a, b):
    """Round the corner at x = s * wide_, from the front, which is at deep_, to the side."""
    return lambda t, y, d: H @ (V((s * (wide_ + d * (1 + t / a) + t), y, deep_ + d)) if t < 0 else V((s * (wide_ + d), y, deep_ + d * (1 - t / b) - t)))


def mouth(s, a, b):
    """Round the corner of the opening, and in."""
    thin = lambda d: (d - BED) * .55
    return lambda t, y, d: H @ (V((s * (OPEN - thin(d) * (1 + t / a) - t), y, DEEP + d)) if t < 0 else V((s * (OPEN - thin(d)), y, DEEP + d * (1 - t / b) - t)))


def wedge(a, b):
    thin = lambda d: (d - BED) * .55

    def at(t, y, d):
        rr, z = (RAD_ - t - thin(d) * (1 + t / a), DEEP + d) if t < 0 else (RAD_ - thin(d), DEEP + d * (1 - t / b) - t)
        return H @ V((rr * math.sin(y / RAD_), CY + rr * math.cos(y / RAD_), z))
    return at


for i, (lo, hi) in enumerate(zip(LV, LV[1:])):
    for s in (-1, 1):
        a, b = OUT_A[(i + (s > 0) * (i > 2)) % 7], OUT_B[(i + (s > 0) * (i > 2)) % 7]
        cornerstone(hearth, corner(s, W0, DEEP, a - JT, b - JT), a - JT, b - JT, lo + JT, hi - JT, lay.uniform(.052, .066), "c_stone", stone_tint(lay), lay, bed=BED)
        if i < 3:
            cornerstone(hearth, mouth(s, JAMB[i] - JT, .135), JAMB[i] - JT, .135, lo + JT, hi - JT, lay.uniform(.052, .066), "c_stone", stone_tint(lay), lay, bed=BED)
turn_at = [0]
for k in range(9):
    turn_at.append(turn_at[-1] + (1.14 if k == 4 else lay.uniform(.86, 1.12)))
turn_at = [(q / turn_at[-1] - .5) * 2 * math.radians(45.8) * RAD_ for q in turn_at]
for k in range(9):
    a = .205 if k == 4 else lay.uniform(.168, .185)
    cornerstone(hearth, wedge(a, .14), a, .14, turn_at[k] + .004, turn_at[k + 1] - .004, .090 if k == 4 else lay.uniform(.066, .080), "c_stone", mix(stone_tint(lay), "#cbbfa9", .35), lay, bed=BED, edge=.009)


def front_of(i):
    left, right = OUT_A[i % 7], OUT_A[(i + (i > 2)) % 7]
    if i > 2:
        gap = ring_r ** 2 - (LV[i + 1] - CY) ** 2                    # how far apart the arch keeps them at the top of the course
        return [(-W0 + left, W0 - right)] if gap <= 0 else [(-W0 + left, -math.sqrt(gap)), (math.sqrt(gap), W0 - right)]
    return [(a, b) for a, b in ((-W0 + left, -OPEN - JAMB[i]), (OPEN + JAMB[i], W0 - right)) if b - a > .04]


rubble(hearth, H @ Matrix.Translation((0, 0, DEEP)), LV, front_of, "c_stone", 7, proud=(.048, .066), joint=2 * JT, wide=(.16, .36), bed=BED, keep=clear_of_arch, tries=300)
flank = lambda s, wide_: H @ Matrix.Translation((s * wide_, 0, 0)) @ Matrix.Rotation(math.radians(90 * s), 4, "Y")
along_ = lambda s, z0, z1: [(-z1, -z0) if s > 0 else (z0, z1)]
for s in (-1, 1):
    rubble(hearth, flank(s, W0), LV, lambda i: along_(s, .02, DEEP - OUT_B[(i + (s > 0) * (i > 2)) % 7]), "c_stone", 20 + s, joint=2 * JT, wide=(.16, .32), bed=BED)
sky_at = lambda x: (lambda q: roof(q.x, q.z))(H @ V((x, 0, UPPER_DEEP)))
N_ = NARROW + BED
into(mortar, H, lambda p: p.plate([(-N_, MANTEL - .12), (N_, MANTEL - .12), (N_, sky_at(N_) + .035), (-N_, sky_at(-N_) + .035)], UPPER_DEEP + .06 + BED, (0, 0, 0), "c_mortar", offset=-.06))      # its back is not in the plane of the stack's
UP_ = [MANTEL - .012]
while UP_[-1] < 4.9:
    UP_.append(UP_[-1] + lay.uniform(.19, .29))
under_roof = lambda q: (q[0], min(q[1], sky_at(q[0]) + .03))
UA, UB = (.31, .18, .27, .17), (.17, .28, .16, .27)
for s in (-1, 1):
    top_ = sky_at(s * NARROW) + .03
    for i, (lo, hi) in enumerate(zip(UP_, UP_[1:])):
        a, b, hi = UA[(i + (s > 0)) % 4], UB[(i + (s > 0)) % 4], min(hi, top_)
        if hi - lo > .07:
            cornerstone(hearth, corner(s, NARROW, UPPER_DEEP, a - JT, b - JT), a - JT, b - JT, lo + JT, hi - JT, lay.uniform(.044, .054), "c_stone", stone_tint(lay), lay, bed=BED)
    rubble(hearth, flank(s, NARROW), UP_, lambda i: along_(s, .0, UPPER_DEEP - UB[(i + (s > 0)) % 4]) if UP_[i + 1] < top_ + .08 else [], "c_stone", 30 + s, joint=2 * JT, wide=(.16, .30), bed=BED, keep=lambda q: (q[0], min(q[1], top_)))
rubble(hearth, H @ Matrix.Translation((0, 0, UPPER_DEEP)), UP_, lambda i: [(-NARROW + UA[i % 4], NARROW - UA[(i + 1) % 4])], "c_stone", 9, proud=(.042, .054), joint=2 * JT, wide=(.17, .42), bed=BED, keep=under_roof, tries=12)
# Hearthstone: four flags, thick ones, and none of them quite square.
for x0, x1, k in ((-1.30, -.52, .02), (-.505, .14, -.02), (.155, .74, .015), (.755, 1.30, -.01)):
    into(hearth, H, lambda p: p.prism([(x0, .10), (x1, .10), (x1 + k, 1.24 + k), (lerp(x0, x1, .5), 1.27 - k), (x0 + k, 1.22)], SLAB + .1, (0, -.1, 0), "c_stone", bevel=.014, colour=mix("#c3b7a3", "#9d9488", rng.random())))
# Where the smoke has come out instead of going up.
for fc, col in [(fc, p.col) for p in (hearth, mortar) for fc in p.bm.faces]:
    for l in fc.loops:
        q = back_to @ l.vert.co
        if q.y > SLAB + .02 and q.z > UPPER_DEEP - .02 and abs(q.x) < WIDE:
            above = max(0, 1 - (q.x / .74) ** 2 - ((q.y - .82) / (.70 if q.y > .82 else .22)) ** 2) * (.85 + .5 * noise.noise(q * 5))
            t = 1 - .74 * smooth(above * 1.45)
            c = l[col]
            l[col] = (c[0] * t, c[1] * t * (.97 + .03 * t), c[2] * t * (.94 + .06 * t), c[3])
beam = r.part("mantel", solid=True, smooth_angle=40)
into(beam, H, lambda p: hewn(p, (-1.27, MANTEL - .085, .42), (1.27, MANTEL - .080, .43), .56, .165, "c_grey", "#9b7a58", n=12, rough=.018, seed=5, chamfer=.14))
for x in (-.84, .84):
    into(beam, H, lambda p: p.prism([(x - .09, .50), (x + .09, .50), (x + .08, .69), (x - .08, .69)], .20, (0, MANTEL - .365, 0), "c_stone", bevel=.02, colour="#b7ab98"))

fire = r.part("grate", solid=True, lm=0, smooth_angle=55)
for x in (-.27, .27):                   # a pair of dogs
    fire.tube([hp(x, SLAB + .02, .50), hp(x, SLAB + .115, .47), hp(x, SLAB + .115, .16), hp(x, SLAB + .02, .14)], .012, "c_iron", seg=8, colour="#2f2e2e")
    fire.lathe([(.016, 0), (.012, .05), (.020, .07), (.012, .09), (.013, .27), (.022, .285), (.013, .30), (.030, .325), (.033, .345), (.020, .372), (0, .378)], hp(x, SLAB + .015, .52), "c_iron", 14, colour="#3b3937")
    fire.tube([hp(x - .07, SLAB + .018, .56), hp(x, SLAB + .06, .52), hp(x + .07, SLAB + .018, .56)], .011, "c_iron", seg=8, colour="#2f2e2e", _smooth=True)


def charred(pale, black):
    """Burnt through the middle, and as it was at the ends."""
    def tone_(c):
        x = abs((back_to @ c).x)
        return mix(black, pale, max(0, min(1, (x - .33) / .10 + .7 * noise.noise(c * 9)))) if noise.noise(c * 31) < .24 else mix(black, "#8f8982", .4)
    return tone_


stack_ = random.Random(3)
LOGS = (((-.41, .20), (.38, .25), .080, .205, .205, "whole", 0), ((-.37, .40), (.41, .365), .092, .200, .195, "half", 52), ((-.30, .245), (.34, .39), .088, .325, .330, "split", 150), ((.24, .22), (-.31, .345), .066, .416, .441, "half", 20))
for k, (a, b, rad, y0, y1, kind, lay_) in enumerate(LOGS):
    billet(fire, hp(a[0], SLAB + y0, a[1]), hp(b[0], SLAB + y1, b[1]), rad, 60 + k, kind, bark=charred("#8a7563", "#15100e"), wood=charred("#b98f62", "#0f0c0b"), end="#7d5f45", nu=6, lay=lay_)
coals = r.part("embers", loose=True, lm=0, smooth_angle=40)
for k in range(58):                     # on what fell through, a bed of it: bright inside, and going grey where the air gets at it
    x, z = stack_.gauss(0, .16), .30 + stack_.gauss(0, .065)
    if abs(x) < .42 and .17 < z < .46:
        h_ = .044 * math.exp(-(x / .24) ** 2 - ((z - .30) / .10) ** 2)
        k_ = stack_.uniform(.35, 1)
        dead = k % 4 == 3
        (fire if dead else coals).rock(stack_.uniform(.017, .034), hp(x, SLAB + .024 + h_ + stack_.uniform(0, .014), z), "c_soot" if dead else "c_embers", (1, .75, 1), .55, 1,
                                       colour="#1d1816" if dead else lambda c, k_=k_: (lambda g: (k_ * g, k_ * g * g * .9, k_ * g * g * .7))(max(.16, min(1, .62 + 1.5 * noise.noise(c * 60)))))
for k, (a, b, rad, y0, y1, _, _) in enumerate(LOGS[:3]):                 # and it has got into the undersides of the logs
    for j in range(8):
        t, w = stack_.uniform(.24, .76), stack_.uniform(-50, 30)
        k_ = .93 if k == 0 else .45
        c_ = V((lerp(a[0], b[0], t), SLAB + lerp(y0, y1, t) - rad * k_ * cos(w), lerp(a[1], b[1], t) + rad * k_ * sin(w)))
        coals.rock(stack_.uniform(.016, .027), hp(*c_), "c_embers", (1.3, .55, 1), .4, 1, colour=lambda c: (lambda g: (g, g * g * .85, g * g * .6))(max(.14, min(.9, .5 + 1.6 * noise.noise(c * 70)))))


def ash_bed(u, v):
    x, z = (2 * u - 1) * lerp(.40, .485, v), lerp(.145, .475, v)
    edge = min(1, 6 * u, 6 * (1 - u), 5 * v, 5 * (1 - v))
    return H @ V((x, SLAB + .013 + edge * (.014 + .042 * math.exp(-(x / .25) ** 2 - ((z - .30) / .11) ** 2) + .012 * noise.noise(V((x * 9, z * 9, 2)))), z))


fire.sheet(ash_bed, 14, 7, "c_mortar", colour=lambda c: mix("#3b3633", "#a19b94", max(0, min(1, .5 + 1.1 * noise.noise(c * 8) + .3 * noise.noise(c * 40)))))
r.spot("flame", hp(0, SLAB + .30, .30), (0, HY, 0), name="hearth_fire", size=[.40, .56, .28], relights=60, light=dict(colour="#ff9440", power=3.6, reach=6.5, bulb=.3))
r.spot("flame", hp(-.23, SLAB + .25, .33), (0, HY, 0), name="hearth_fire", size=[.24, .36, .2], relights=60, nouse=True)
r.spot("flame", hp(.24, SLAB + .25, .28), (0, HY, 0), name="hearth_fire", size=[.26, .40, .2], relights=60, nouse=True)
r.spot("sound", hp(0, .4, .5), clip="loop_fire", volume=.55, reach=8, near=1.6)
r.spot("bits", hp(0, .75, .30), of="embers", size=[.4, .3, .15], rate=3)



def braid(p, line, rad, goes, side, colour, seg=6):
    """Three withies plaited, along a line: the rim of a basket, or its handle. goes: how many times the picture. side(c): the
    way that its face looks."""
    n = len(line) - 1
    ring = (line[0] - line[-1]).length < 1e-4

    def at(u, v):
        k = round(u * n)
        t = (line[(k + 1) % n if ring else min(n, k + 1)] - line[(k - 1) % n if ring else max(0, k - 1)]).normalized()
        a = side(line[k])
        a = (a - t * a.dot(t)).normalized()
        b = 360 * v - 180
        return line[k] + (a * cos(b) + t.cross(a) * sin(b)) * rad
    p.sheet(at, n, seg, "c_rag", uv_scale=(goes, 1), colour=colour)


def rim_of(p, c, rx, rz, y, rad, n=26, colour="#d9a868"):
    braid(p, [c + V((sin(360 * k / n) * rx, y, cos(360 * k / n) * rz)) for k in range(n + 1)], rad, max(1, round(4 * (rx + rz) / (rad * 34))), lambda q: V((q.x - c.x, .03, q.z - c.z)), colour, 5)


def mug(p, h, colour, cocoa=None):
    """Good china, as big as f.mug's and with its handle, and a band of colour under the glaze. cocoa: True for a full one, False
    for the ring that the last mouthful left."""
    white = "#f6f1e6"

    def glaze(c):
        far = math.hypot(c.x, c.z)
        if .0298 < c.y < .0582 and .0402 < far < .0445 and abs(c.x) + abs(c.z) > 0:
            return colour
        if cocoa is False and far < .0392 and c.y > .004:
            return mix("#4a2a18", "#8a5a38", .5 + noise.noise(c * 60)) if c.y < .0095 else mix(white, "#a87850", .75) if c.y < .017 else white
        return white
    p.lathe([(.0290, .0030), (.0312, 0), (.0332, .0030), (.0385, .0075), (.0412, .0145), (.0417, .0296), (.0418, .0300), (.0425, .0580), (.0425, .0584), (.0430, h - .0030), (.0419, h), (.0400, h - .0016),
             (.0383, .0165), (.0345, .0090), (0, .0072)], (0, 0, 0), "c_enamel", 28, caps=False, colour=glaze)
    p.curve([(0, h * a, b) for a, b in ((.80, .0410), (.835, .0585), (.70, .0740), (.42, .0731), (.225, .0568), (.20, .0405))], [.0072, .0053, .0050, .0050, .0053, .0076], "c_enamel", seg=6, steps=3, caps=False, colour=white)
    if cocoa:
        # Skinned over and paler where it froths against the china, and in it what the children asked for, going soft at the edges.
        froth = lambda c: mix("#5a3320", "#c49a72", max(0, min(1, (math.hypot(c.x, c.z) - .024) / .013 + 1.1 * noise.noise(c * 95) - .10)))
        p.sheet(lambda u, v: V((sin(-360 * u) * .0394 * (1 - v ** 1.5), h * .79 + (.0016 if v == 0 else 0) + .0005 * noise.noise(V((sin(360 * u) * 3, v * 5, cos(360 * u) * 3))) * (v > 0), cos(-360 * u) * .0394 * (1 - v ** 1.5))), 28, 3, "c_enamel", soft_to=180, colour=froth)
        soft_ = random.Random(round(h * 1e4))
        for j, (a, d) in enumerate(((10, .019), (95, .021), (160, .006), (205, .024), (300, .020))):
            p.lathe([(0, -.0052), (.0062, -.0048), (.0080, -.0026), (.0079, .0030), (.0058, .0056), (0, .0057)], (sin(a) * d, h * .79 + .0024, cos(a) * d), "white", 12,
                    (soft_.uniform(-24, 24) if j % 3 else 78, soft_.uniform(0, 360), soft_.uniform(-20, 20)), caps=False, wobble=.04)


# On the mantel. The mugs are good china and the hearth is stone.
top = MANTEL + .001
MUG = ("#b43a34", "#e9dcc0", "#2f6a5c")
for k, x in enumerate((-.60, -.43, -.27)):
    n_ = "mantel_mug" + (f"_{k + 1}" if k else "")
    p = r.part(n_, hp(x, top, .56 + .02 * (k % 2)), (0, HY + 40 + 35 * k, 0), grab=dict(name="Mug", mass=.3, sounds=["mug_0"], volume=.4), shatter=dict(of="china", broken=n_ + "_bits", mends=600, count=24, blow=3.2), loose=True, turned=True)
    mug(p, .095, MUG[k])
    b = r.part(n_ + "_bits", hp(x, top, .56 + .02 * (k % 2)), (0, HY, 0), loose=True, turned=True, smooth_angle=30)
    # What is left standing is its foot, and the side that has the handle. The rest lies about, and is as round as it was.
    glaze = lambda c, k=k: MUG[k] if .030 < c.y < .058 else "#f6f1e6"
    left = lambda a: .016 + .008 * noise.noise(V((sin(a) * 2.5, cos(a) * 2.5, k))) + .066 * math.exp(-((a + 180) % 360 - 180) ** 2 / 900) + .004 * sin(a * 7)
    ys = (.0110, .0296, .0304, .0576, .0584, .0950)
    wall = [(0, .0006, 0), (.030, 0, 0), (.036, .0012, 0), *((.0418, y, 1) for y in ys), *((.0388, y, 1) for y in ys[::-1]), (.034, .0085, 0), (0, .0075, 0)]

    def stump(u, v):
        rad, y, cut = wall[round(v * (len(wall) - 1))]
        a = -360 * u
        if cut:                         # it widens a little on its way up
            y = min(y, max(.0112, left(a)))
            rad += .012 * (y - .01)
        return V((sin(a) * rad, y, cos(a) * rad))
    b.sheet(stump, 22, len(wall) - 1, "c_enamel", colour=glaze)
    b.curve([(0, .076, .041), (0, .079, .0585), (0, .0665, .074), (0, .040, .073), (0, .0214, .0568), (0, .019, .0405)], [.0062, .0052, .005, .005, .0052, .0065], "c_enamel", seg=6, steps=2, colour="#f6f1e6")
    chip = random.Random(k + 40)
    for j, (a, d, ys, half, up) in enumerate(((40, .080, (.050, .0576, .0584, .078, .094), 30, 1), (118, .070, (.022, .0296, .0304, .050), 24, -1), (196, .088, (.036, .0576, .0584, .072), 33, 1), (252, .066, (.066, .080, .0945), 27, -1), (312, .092, (.018, .0296, .0304, .045), 20, 1))):
        a, tip = a + 47 * k, chip.uniform(-5, 5)

        def bit(u, v, ys=ys, half=half, j=j):
            row = round(v * (len(ys) - 1))
            q = (2 * u - 1) * half + 5 * noise.noise(V((u * 3, row * .9, j + k * 7)))
            y = ys[row] + (.010 * noise.noise(V((u * 2.7, row, j + k * 5))) + .006 * (2 * u - 1) * (1 if j % 2 else -1)) * (row in (0, len(ys) - 1) and ys[row] < .09)
            y = max(.0308, min(.0572, y)) if .0304 < ys[row] < .0576 else min(.0288, y) if ys[row] < .0296 else y    # the glaze changes at its own line
            return V((sin(q) * .0425, y, cos(q) * .0425))
        low = .0425 * cos(half) - .0050 if up > 0 else -.0440
        into(b, place((sin(a) * d, -low * up if up > 0 else .0440, cos(a) * d), (-90 * up + tip, chip.uniform(0, 360), 0)) @ place((0, -(ys[0] + ys[-1]) / 2, 0)), lambda q: q.sheet(bit, 3, len(ys) - 1, "c_enamel", colour=glaze, thick=.003))
for _ in range(378):                    # what they once took of the common luck, so that all that comes after lies where it did
    rng.random()
for x, h_ in ((.55, .17), (.68, .11), (.93, .14)):
    q = f.candle(beam, hp(x, top, .52 + .05 * (h_ < .12)), .031, h_, "ivory", "brass_dull")
    r.spot("flame", hp(x, top + h_ + .016, .52 + .05 * (h_ < .12)), name="mantel_candle", size=[.022, .05, .022], light=dict(colour="#ffb765", power=.5, reach=2.4, bulb=.03) if h_ > .15 else None)

# A wreath over it, out of what the firs dropped.
wreath = r.part("wreath", hp(0, 2.62, UPPER_DEEP + .085), (0, HY, 0), turned=True, loose=True, smooth_angle=70, swing=dict(stiffness=40, damping=2.4, push=9, limit=9, sounds=["rustle_0"], volume=.3, size=[.7, .7, .2], at_local=[0, -.33, 0]))
WC, WR = V((0, -.31, 0)), .235
wreath.tube([WC + V((sin(a) * WR, cos(a) * WR, 0)) for a in range(0, 361, 20)], .020, "bark", seg=7, _smooth=True)
wreath.tube([(0, .0, -.02), (0, -.08, .004)], .004, "c_iron", seg=6, colour="#333333")
for k in range(120):
    a = k * 137.5
    ring = rng.uniform(-90, 200)
    root = WC + V((sin(a), cos(a), 0)) * (WR + .014 * cos(ring)) + V((0, 0, .014 * sin(ring)))
    tang = V((cos(a), -sin(a), 0))
    out = (tang * rng.uniform(.6, .95) + V((sin(a), cos(a), 0)) * rng.uniform(-.55, .75) + V((0, 0, rng.uniform(.05, .55)))).normalized()
    side = out.cross(V((0, 0, 1))).normalized()
    L_, w = rng.uniform(.13, .19), rng.uniform(.075, .10)
    wreath.sheet(lambda u, v: root + out * (L_ * v) + side * ((u - .5) * w) - V((0, 0, .03 * v * v)), 1, 2, "c_firs", uv_scale=(.5, .5), uv_at=SPRAY if k % 3 else BARE, colour=mix((.42, .55, .45), (1, 1, .9), rng.random()))
for k in range(16):
    a = k * 137.5 + 40
    wreath.ball(.0115, WC + V((sin(a), cos(a), 0)) * (WR + rng.uniform(-.03, .03)) + V((0, 0, .045 + rng.uniform(0, .015))), "c_enamel", seg=8, colour="#b5242a")
for sx in (-1, 1):                      # and a bow
    wreath.sheet(lambda u, v: WC + V((sx * (.015 + .115 * math.sin(math.pi * u) ** .8 * (1 if u < .5 else .9)), -WR + .02 + .055 * math.sin(2 * math.pi * u) + (v - .5) * .040, .062 + .028 * math.sin(math.pi * u))), 10, 1, "c_check")
    wreath.sheet(lambda u, v: WC + V((sx * (.012 + .07 * v) + (u - .5) * .042, -WR + .01 - .17 * v, .060 + .005 * (sx > 0) + .014 * math.sin(v * 7 + 1))), 2, 6, "c_check")
wreath.ball(.024, WC + V((0, -WR + .02, .078)), "c_check", scale=(1, .9, .6), seg=10)

# Socks, on a line under it, to dry.
line_at = lambda t: V((lerp(-1.10, -.34, t), MANTEL - .16 - .05 * math.sin(math.pi * t), DEEP + .19))
hearth.tube([H @ line_at(k / 8) for k in range(9)], .0028, "linen", seg=5, _smooth=True)
for t in (0, 1):
    hearth.tube([H @ (line_at(t) - V((0, 0, .05))), H @ (line_at(t) + V((0, 0, .012)))], .006, "c_iron", seg=7, colour="#333333")
for k, t in enumerate((.20, .52, .82)):
    s = (1, .92, .72)[k]
    p = r.part("sock" + (f"_{k + 1}" if k else ""), tuple(H @ (line_at(t) + V((0, 0, .004)))), (0, HY, 0), turned=True, loose=True, smooth_angle=80,
               swing=dict(stiffness=14, damping=1.1, push=22, limit=28, sounds=["cloth_0"], volume=.25, size=[.16, .3, .1], at_local=[0, -.15, 0]), burn=dict(takes=9, returns=120))
    # Knitted round: its back edge, its front edge, and half as thick as it is there. It has kept some of the foot.
    SOCK = [((-.038, .008), (.038, .008), .012), ((-.040, -.02), (.040, -.02), .019), ((-.041, -.06), (.041, -.06), .022), ((-.042, -.10), (.041, -.10), .024), ((-.044, -.14), (.041, -.135), .025), ((-.046, -.178), (.043, -.158), .027),
            ((-.045, -.212), (.049, -.173), .029), ((-.031, -.242), (.057, -.184), .029), ((-.002, -.258), (.068, -.191), .028), ((.030, -.260), (.080, -.196), .027), ((.060, -.257), (.091, -.201), .025), ((.086, -.250), (.101, -.207), .020), ((.103, -.238), (.109, -.215), .012), ((.110, -.227), (.111, -.225), .001)]

    def knitted(rows, k=k, s=s):
        def at(u, v):
            (bx, by), (fx, fy), deep = rows[round(v * (len(rows) - 1))]
            a = 360 * u + 180
            q = .5 + .5 * sin(a)
            c = V((lerp(bx, fx, q), lerp(by, fy, q), deep * math.copysign(abs(cos(a)) ** .8, cos(a))))
            crease = .0035 * math.exp(-((c.y + .165) / .05) ** 2) * math.sin(c.y * 210 + c.x * 60) + .003 * noise.noise(c * 22 + V((k, 0, 0)))
            return V((c.x, c.y, c.z + math.copysign(crease, cos(a)) * abs(cos(a)))) * s
        return at
    WOOL = ("#e6d3ae", "#5f9180", "#c98a3c")[k]
    p.sheet(knitted(SOCK[:11]), 14, 10, "c_knit", uv_scale=(1, 1.1), uv_at=(.25, .08 * k), colour=("#ffffff", "#c9e0d0", "#ffe9c9")[k])
    p.sheet(knitted(SOCK[10:]), 14, 3, "c_wool", colour=WOOL)

    def ribs(u, v):
        """The top of it, turned down: knit two, purl two."""
        n_, row = round(u * 24), round(v * 4)
        a, (deep, y) = 360 * n_ / 24, ((.012, .010), (.017, .013), (.0205, .004), (.0235, -.020), (.0205, -.036))[row]
        grow = .0022 * (n_ % 2) * (row > 1)
        return V((sin(a) * (.0405 + .004 * (row > 1) + grow), y, cos(a) * (deep + grow))) * s
    p.sheet(ribs, 24, 4, "c_wool", colour=WOOL)
    p.box((.012, .045, .016), (0, .020, 0), "c_grey", bevel=.003, colour="#d9b98c")

# Kettle, on its trivet at the edge of the fire: red enamel, squat, chipped where it is always put down.
tr = r.part("trivet", hp(-.86, SLAB, .86), solid=True, lm=0)
for rad in (.115, .07):
    tr.tube([(sin(a) * rad, .075, cos(a) * rad) for a in range(0, 361, 24)], .006, "c_iron", seg=7, _smooth=True, colour="#333231")
for a in (30, 150, 270):
    tr.tube([(sin(a) * .05, .075, cos(a) * .05), (sin(a) * .118, .072, cos(a) * .118), (sin(a) * .135, .006, cos(a) * .135)], .0065, "c_iron", seg=7, colour="#333231")
ke = r.part("kettle", hp(-.86, SLAB + .082, .86), (0, HY - 60, 0), grab=dict(name="Kettle", mass=.8, pour=dict(lip=[0, .142, .178], tags=["Water", "Hot"]), sounds=["metal_1", "lid_0"], volume=.4, home_after=90), loose=True, turned=True, smooth_angle=50)
red = lambda c: "#2a1e1c" if c.y < .006 else "#a92c2a"
ke.lathe([(.094, 0), (.110, .004), (.120, .025), (.118, .070), (.100, .108), (.070, .130), (.060, .134)], (0, 0, 0), "c_enamel", 36, colour=red)
ke.lathe([(.064, .133), (.066, .137), (.040, .150), (.014, .156), (.010, .160), (.016, .170), (.013, .180), (0, .183)], (0, 0, 0), "c_enamel", 28, caps=False, colour=lambda c: "#1d1b1b" if c.y > .157 else "#a92c2a")
ke.tube([(0, .050, .100), (0, .072, .136), (0, .112, .158), (0, .142, .178)], [.022, .018, .013, .011], "c_enamel", seg=14, _smooth=True, colour="#a92c2a")
ke.tube([(0, .1425, .1782), (0, .1445, .1795)], .0085, "ink", seg=10)
ke.curve([(-.085, .108, 0), (-.100, .165, 0), (-.060, .232, 0), (0, .246, 0), (.060, .232, 0), (.100, .165, 0), (.085, .108, 0)], .0055, "c_iron", seg=8, steps=4, colour="#3a3837")
ke.cyl(.012, .085, (0, .246, 0), "c_grey", rot=(0, 0, 90), seg=12, colour="#8c6844", bevel=.003)
r.spot("bits", hp(-.80, SLAB + .26, .99), of="steam", size=[.04, .05, .04], rate=2)

# Irons. The poker comes away in the hand.
ix, iz = 1.12, 1.0
stand = r.part("fire_irons", hp(ix, SLAB, iz), solid=True, lm=0, smooth_angle=55, touch=dict(sounds=["metal_2", "metal_3"], volume=.4))
stand.lathe([(.115, 0), (.118, .010), (.10, .022), (.03, .034), (.012, .05), (.010, .60), (.020, .615), (.010, .63), (.012, .70), (.024, .715), (.026, .735), (0, .755)], (0, 0, 0), "c_iron", 24, colour="#383634")
stand.tube([(sin(a) * .075, .60, cos(a) * .075) for a in range(-50, 231, 20)], .006, "c_iron", seg=7, _smooth=True, colour="#383634")
stand.tube([(0, .60, 0), (sin(90) * .075, .60, 0)], .006, "c_iron", seg=7, colour="#383634")
for a, kind in ((20, "shovel"), (160, "brush")):
    x, z = sin(a) * .082, cos(a) * .082
    stand.tube([(x, .13, z), (x, .66, z)], .0055, "c_iron", seg=8, colour="#383634")
    stand.lathe([(.008, 0), (.011, .02), (.009, .06), (.012, .085), (0, .095)], (x, .655, z), "brass_dull", 12)
    if kind == "shovel":
        stand.sheet(lambda u, v: V((x + (u - .5) * .095 * (1 - .12 * (1 - v)), .175 - .145 * v, z + .012 + .020 * (1 - (2 * u - 1) ** 2) * -1 + .012 * v)), 6, 3, "c_iron", colour="#383634", thick=.003)
    else:
        # A turned block, and bristles bound under it that have spread with use.
        stand.lathe([(.017, .118), (.021, .124), (.019, .142), (.010, .160), (.0075, .172)], (x, 0, z), "c_log", 14, caps=False, colour="#b07c4c")
        stand.lathe([(0, .044), (.018, .040), (.031, .038), (.036, .043), (.030, .080), (.0215, .108), (.0175, .121)], (x, 0, z), "c_grey", 18, caps=False, wobble=.10, colour=lambda c: mix("#d9b67c", "#6a4a2c", smooth((c.y - .085) / .035)))
        stand.tube([(x + sin(a_) * .0235, .108, z + cos(a_) * .0235) for a_ in range(0, 361, 40)], .0032, "c_enamel", seg=5, _smooth=True, colour="#9c2f2c")
pk = r.part("poker", hp(ix - .102, SLAB + .015, iz), (0, HY + 20, 0), turned=True, loose=True, grab=dict(name="Poker", mass=.9, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .02, .02], radius=.05, sounds=["metal_0", "metal_2"], volume=.5, home_after=90), smooth_angle=55)
pk.tube([(0, .03, .055), (0, .022, .035), (0, .055, .012), (0, .09, 0), (0, .60, 0)], [.003, .006, .0075, .0065, .0065], "c_iron", seg=9, _smooth=True, colour="#3d3b39")
pk.tube([(0, .055, .012), (0, .010, .0)], [.0065, .002], "c_iron", seg=8, colour="#3d3b39")
pk.lathe([(.0075, 0), (.013, .008), (.010, .03), (.012, .075), (.017, .10), (.013, .118), (0, .123)], (0, .59, 0), "brass_dull", 14)

# Logs for the evening, in a basket, under the narrow window.
bq = hp(1.60, 0, .52)
basket = r.part("log_basket", bq, (0, HY + 8, 0), solid=True, lm=0, smooth_angle=60, burn=dict(burnt=f.ash(r, (bq[0], 0, bq[2]), .32, seed=12, name="basket_ash"), takes=16, returns=300))
basket.lathe([(.20, .0), (.235, .012), (.262, .12), (.285, .30), (.296, .325), (.290, .342), (.272, .335), (.250, .12), (.215, .03), (0, .03)], (0, 0, 0), "c_wicker", 36, scale=(1.18, 1, .86))
rim_of(basket, V(), .288 * 1.18, .288 * .86, .336, .017, 32)
rim_of(basket, V(), .238 * 1.18, .238 * .86, .012, .012, 24, "#b98a54")
for sx in (-1, 1):
    ear, _ = through([V((sx * .326, .30, -.085)), V((sx * .350, .375, -.075)), V((sx * .362, .418, -.030)), V((sx * .362, .418, .030)), V((sx * .350, .375, .075)), V((sx * .326, .30, .085))], .012, 3)
    braid(basket, ear, .013, 1, lambda q, sx=sx: V((sx, .2, 0)), "#cf9c5e")
for k, (x, y, z, a) in enumerate(((-.12, .10, .0, 12), (.03, .10, .09, -8), (.12, .10, -.06, 5), (-.02, .11, -.10, -14), (-.07, .22, .06, 18), (.07, .235, .0, -12), (-.02, .34, -.03, 30))):
    d = V((sin(a) * .20, .20 + .05 * sin(k * 77), cos(a) * .06))
    billet(basket, V((x, y, z)) - d * .3, V((x, y, z)) + d * 1.25, .060 + .008 * sin(k * 50), 20 + k, ("split", "half", "split", "whole", "half", "split", "split")[k], nu=3)

# -- somewhere to sit --------------------------------------------------------------------------------------------------------------
FELT = ("#8f2f33", "#d9c7a2", "#3f6b5c", "#c98a3c", "#5a4a66")
SX, SZ, SY = .62, 4.72, -9              # the settle: poles, pegged, and as deep as a bed
SM = place((SX, 0, SZ), (0, SY, 0))
sp = lambda x, y, z: SM @ V((x, y, z))
SW, SD = 2.12, .98
settle = r.part("settle", solid=True, lm=.5, smooth_angle=60, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
pole = lambda a, b, rad, k, tint="#e0b27c", seg=14, caps=(False, "#f0dcba"), r1=None, nu=2, **how: timber(settle, sp(*a), sp(*b), rad, "c_log", tint, seg=seg, nu=nu, seed=k, caps=caps, r1=r1, **how)
# Whatever goes into a post is whittled to a peg first, and each arm lies on its post, whose own peg comes up through it.
for sx in (-1, 1):
    x, zf = sx * (SW / 2), SD / 2 - .05
    pole((x, 0, zf), (x, .575, zf), .062, 1 + sx, caps=(False, False), r1=.058)
    pole((x, .60, zf), (x, .6665, zf), .026, 31 + sx, "#d2a06a", 12, ease=(0, .004), nu=1)
    pole((x, 0, -SD / 2 + .06), (x, .985, -SD / 2 - .02), .062, 5 + sx, r1=.055, ease=(0, .016))
    pole((x, .600, -SD / 2 + .02), (x, .608, SD / 2 + .075), .056, 9 + sx, r1=.053, ease=(0, .016), tenon=(.030, .078, 0), nu=3)
    pole((x, .20, -SD / 2 + .05), (x, .20, zf), .046, 13 + sx, caps=(False, False), tenon=(.026, .078, .078))
    for k in range(3):
        z = lerp(-.24, .24, k / 2)
        pole((x, .22, z), (x, .575, z), .025, 20 + k, seg=10, caps=(False, False), tenon=(.014, .042, .042), nu=1)
for y, z, rad in ((.20, SD / 2 - .05, .058), (.22, -SD / 2 + .05, .05), (.90, -SD / 2 - .015, .052), (.52, -SD / 2 + .015, .04)):
    pole((-SW / 2, y, z), (SW / 2, y, z), rad, int(y * 50), caps=(False, False), tenon=(rad * .55, .080, .080), nu=4)
into(settle, SM, lambda p: p.box((SW - .06, .035, SD - .14), (0, .245, 0), "c_grey", bevel=.004, colour="#c7ad8a"))
into(settle, SM, lambda p: p.box((SW - .08, .46, .035), (0, .68, -SD / 2 + .035), "c_grey", (-5, 0, 0), bevel=.004, colour="#c7ad8a"))
for sx in (-1, 1):
    into(settle, SM, lambda p: f._pad(p, (.985, .205, .86), (sx * .497, .37, .02), "c_seat", crown=.32, cord="leather", n=9))
for sx in (-1, 1):
    m = SM @ place((sx * .497, .705, -.285), (72, 0, sx * 1.5))
    into(settle, m, lambda p: f._pad(p, (.955, .20, .50), (0, 0, 0), "c_seat", crown=.40, cord="leather", n=8))
into(settle, SM, lambda p: f.cushion(p, (-.80, .66, -.02), .44, "c_knit", (62, 38, 0), .50))
into(settle, SM, lambda p: f.cushion(p, (.42, .665, -.10), .42, "c_check", (64, -10, 6), .50))
into(settle, SM, lambda p: f.cushion(p, (.82, .655, .02), .40, "c_knit", (60, -36, 0), .50))


def thrown(p, m, path, w, mat, n=8, colour="#ffffff", wave=.02, seed=0, fringe=None, thick=.012):
    """A cloth laid over things: path is what it follows, (y, z) from one end to the other; x is across it."""
    line, _ = through([V((0, *q)) for q in path], [0] * len(path), 2)
    nv = len(line) - 1

    def at(u, v):
        q = line[round(v * nv)]
        ends = abs(2 * v - 1) ** 2
        return m @ V(((u - .5) * w * (1 - .06 * ends) + .02 * noise.noise(V((v * 4, seed, 1))), q.y + wave * .5 * noise.noise(V((u * 5, v * 4, seed))), q.z + wave * (.35 + ends) * math.sin(u * 14 + seed + 2 * noise.noise(V((u * 3, v * 3, seed))))))
    p.sheet(at, n, nv, mat, thick=thick, colour=colour)
    if fringe:                          # twisted by the finger's breadth, and each hangs its own way
        many = max(4, round(w / .021))
        for v in (0, 1):
            for k in range(many):
                q = at((k + .5) / many, v) - UP * .002
                own = random.Random(k * 7 + v + seed)
                end = q + V((own.uniform(-.010, .010), -own.uniform(.050, .066), own.uniform(-.008, .008)))
                p.tube([q, q.lerp(end, .5) + V((own.uniform(-.004, .004), 0, own.uniform(-.004, .004))), end], [.0040, .0052, .0030], "c_wool", seg=3, caps=False, _smooth=True, colour=mix(fringe, "#000000", own.uniform(0, .3)))


def keyed(t, *keys):
    """What lies between (t, value) pairs, smoothly."""
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return lerp(x, y, smooth((t - a) / (b - a)))
    return keys[-1][1]


def pelt(p, m, path, half, mat, colour, seed, nu=8, nv=30, locks=230):
    """A sheepskin laid over things: path as for thrown, half(t): how wide it is to either side, from one end of it to the other."""
    line, _ = through([V((0, *q)) for q in path], [0] * len(path), 4)
    far = [0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + (b - a).length)

    def on_path(v):
        d = v * far[-1]
        k = next(k for k in range(1, len(far)) if d <= far[k] + 1e-9)
        way = (line[k] - line[k - 1]).normalized()
        return line[k - 1].lerp(line[k], (d - far[k - 1]) / max(1e-6, far[k] - far[k - 1])), way, V((0, way.z, -way.y))

    def at(u, v, lift=1):
        q, way, up = on_path(v)
        s = 2 * u - 1
        x = s * half(v) * (1 + .07 * noise.noise(V((v * 9, s > 0, seed)))) + .012 * noise.noise(V((v * 5, seed, 1)))
        full = (1 - abs(s) ** 5) * min(1, 9 * v, 9 * (1 - v))
        return q + V((x, 0, 0)) + up * (lift * (.004 + .024 * full + .012 * full * noise.noise(V((x * 9, v * 14, seed))) + .008 * full * noise.noise(V((x * 21, v * 31, seed)))))
    p.sheet(lambda u, v: m @ at(u, v), nu, nv, mat, colour=colour)
    own = random.Random(seed)
    for k in range(locks):
        if k % 8 == 0:                  # at the ends,
            v = own.choice((0, 1))
            u, out = own.random(), on_path(v)[1] * (1 if v else -1)
        else:                           # and down the sides
            u, v = own.choice((0, 1)), own.random()
            out = V((1 if u else -1, 0, 0))
        root, across = at(u, v), on_path(v)[1] if k % 8 else V((1, 0, 0))
        up = on_path(v)[2]
        out = (out + across * own.uniform(-.55, .55) - UP * .30).normalized()
        across = out.cross(up).normalized() * own.uniform(.011, .017)
        long, shift = own.uniform(.012, .027), V((own.random(), 0, own.random()))
        p.sheet(lambda a, b: m @ (root - out * .020 + out * long * b + across * ((2 * a - 1) * (1 - .62 * b * b)) + up * (.008 * (1 - b) + .001 * (k % 4))), 1, 2, mat, colour=colour, uv_all=lambda c: (c.x + c.y + shift.x, c.z + c.y + shift.z))


throws = r.part("throws", loose=True, lm=0, smooth_angle=80, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
thrown(throws, SM @ place((SW / 2, 0, 0), (0, 90, 0)), [(.27, .098), (.50, .094), (.655, .062), (.676, .0), (.655, -.062), (.53, -.094), (.500, -.18), (.505, -.40)], .62, "c_tartan", 9, wave=.016, seed=3, fringe="#7c3b34")
fur = lambda c: mix("#fff6e6", "#e9d6b8", max(0, min(1, .5 + noise.noise(c * 6))))
pelt(throws, SM @ place((-.36, 0, 0)), [(.43, -SD / 2 - .088), (.80, -SD / 2 - .090), (.975, -SD / 2 - .050), (1.005, -SD / 2 + .045), (.945, -.250), (.64, -.090), (.512, .0), (.500, .30), (.478, .462), (.33, .500)],
     lambda t: keyed(t, (0, .10), (.05, .23), (.11, .29), (.17, .40), (.23, .36), (.32, .30), (.58, .31), (.70, .34), (.78, .41), (.85, .37), (.90, .22), (.96, .13), (1, .05)), "c_fleece", fur, 7)
r.spot("seat", tuple(sp(-.50, .47, .10)), (0, SY, 0), name="settle_seat", text="Sink into it", size=[.8, .3, .7])
r.spot("seat", tuple(sp(.50, .47, .10)), (0, SY, 0), name="settle_seat", text="Sink into it", size=[.8, .3, .7])

# A knitted pouf, for feet or for a third.
PF = V((1.25, 0, 6.75))
pouf = r.part("pouf", tuple(PF), solid=True, loose=True, lm=0, smooth_angle=80, burn=dict(burnt=f.ash(r, tuple(PF), .26, seed=4, name="pouf_ash", wood=False), takes=12, returns=240))
pf = [(.20, 0), (.262, .035), (.292, .11), (.298, .19), (.280, .27), (.225, .335), (.12, .368), (0, .372)]


skin_, _ = through([V((a, b, 0)) for a, b in pf], [0] * len(pf), 2)
RIBS = 20


def rib(k):
    """One of the plaits it is knitted in, from under it to the button on top."""
    def at(u, v):
        c = skin_[min(len(skin_) - 1, round(u * (len(skin_) - 1)))]
        a = 2 * math.pi * (k + v) / RIBS + .9 * (c.y / .37)
        fat = min(1, c.x * 7) * math.sqrt(max(0, 1 - (2 * v - 1) ** 2))
        rr = c.x + .020 * fat * (1 if c.y < .33 else .5)
        return V((math.cos(a) * rr, c.y + .012 * fat * smooth((c.y - .28) / .08), -math.sin(a) * rr))
    return at


wine = lambda c: mix("#8f2f2c", "#c9574a", max(0, min(1, c.y * 2.0 + .25 * noise.noise(c * 14))))
for k in range(RIBS):
    pouf.sheet(rib(k), len(skin_) - 1, 4, "c_rag", uv_scale=(2, 1), uv_at=(k * .13, 0), colour=wine)
pouf.lathe([(.034, .366), (.036, .374), (.022, .383), (0, .385)], (0, 0, 0), "c_wool", 14, caps=False, colour="#e6d3ae")
r.spot("seat", tuple(PF + UP * .36), (0, HY + 158, 0), name="pouf_seat", size=[.5, .2, .5])

# A slice of the tree that the ridge came from, stood on end.
TX, TZ_ = 2.02, 4.98
table = r.part("stump", (TX, 0, TZ_), solid=True, lm=.5, smooth_angle=50, touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
timber(table, (0, 0, 0), (0, .43, 0), .232, "bark", "#b7a08a", seg=28, nu=4, seed=9, r1=.215, rough=.09, caps=(False, "#d9c09a"))
table.prism([(sin(-a) * .212 * (1 + .03 * sin(a * 3)), cos(-a) * .212 * (1 + .03 * sin(a * 3))) for a in range(0, 360, 10)], .022, (0, .4245, 0), "c_end", bevel=.006, uv_all=lambda c: (.5 + c.x * 2.0, .5 + c.z * 2.0), colour="#f0dcbc")
TT = .447
gl = lambda p, y, h_, rad, mat: p.lathe([(rad * .80, y), (rad, y + h_ * .22), (rad, y + h_ * .72), (rad * .72, y + h_)], (0, 0, 0), mat, 20, caps=False)


def storm(name, at, yaw=0, hang=0, **words):
    """An oil lantern: a tin tank, four wires, a glass, a hat with holes in. hang: how long the hook over it is."""
    p = r.part(name, at, (0, yaw, 0), loose=True, smooth_angle=50, **words)
    tin = lambda q: (lambda c: "#a02c2a" if c.y - at[1] + q < .052 or c.y - at[1] + q > .190 else "#3c3a39")
    y0 = -hang - .285 if hang else 0
    into(p, Matrix.Translation((0, y0, 0)), lambda q: (
        q.lathe([(.062, 0), (.066, .006), (.066, .036), (.058, .046), (.030, .052), (.026, .066), (0, .066)], (0, 0, 0), "c_enamel", 26, colour="#a22d2a"),
        q.lathe([(.040, .188), (.050, .196), (.047, .204), (.034, .212), (.032, .232), (.040, .238), (.026, .252), (0, .256)], (0, 0, 0), "c_enamel", 26, colour="#a22d2a"),
        gl(q, .062, .130, .046, "glass_clear"),
        q.lathe([(.0, .066), (.010, .068), (.0125, .088), (.007, .112), (0, .130)], (0, 0, 0), "c_lamp", 10, caps=False),
        [q.curve([(sx * .060, .040, 0), (sx * .071, .075, 0), (sx * .071, .165, 0), (sx * .044, .200, 0)], .0040, "c_iron", seg=7, steps=3, colour="#4a4745") for sx in (-1, 1)],
        [q.tube([(sin(a) * .0495, y, cos(a) * .0495) for a in range(0, 361, 24)], .0018, "c_iron", seg=5, _smooth=True, colour="#4a4745") for y in (.095, .150)],
        q.curve([(-.047, .200, 0), (-.050, .245, 0), (0, .290, 0), (.050, .245, 0), (.047, .200, 0)], .0024, "c_iron", seg=6, steps=4, colour="#4a4745")))
    if hang:
        p.tube([(0, 0, 0), (0, -hang + .02, 0), (.012, -hang + .002, 0), (.010, -hang - .012, 0), (-.004, -hang - .010, 0)], .0036, "c_iron", seg=7, _smooth=True, colour="#3a3837")
    return p


storm("table_lantern", (TX - .06, TT, TZ_ + .10), 30, lamp=dict(bulb="c_lamp", light=dict(colour="#ffbe78", power=1.3, reach=3.2, bulb=.05, at=[0, .1, 0])))
for k, (x, z) in enumerate(((.09, -.05), (-.10, -.09))):
    n_ = "cocoa" + (f"_{k + 1}" if k else "")
    p = r.part(n_, (TX + x, TT, TZ_ + z), (0, 40 + 130 * k, 0), edible=dict(drink=True, hot=True, stages=[n_ + "_gone"], returns=25, name="Cocoa"), smooth_angle=50)
    mug(p, .088, ("#2f6a5c", "#b43a34")[k], True)
    p = r.part(n_ + "_gone", (TX + x, TT, TZ_ + z), (0, 40 + 130 * k, 0), smooth_angle=50)
    mug(p, .088, ("#2f6a5c", "#b43a34")[k], False)
    r.spot("bits", (TX + x, TT + .11, TZ_ + z), of="steam", size=[.03, .04, .03], rate=1.2)

# A rag rug, plaited and then wound: every turn its own old shirt.
RAGS = ("#8f2f33", "#d9c7a2", "#3e5f56", "#c08a48", "#d9c7a2", "#6d3a3a", "#7f8f86", "#d2b88c", "#8f2f33", "#36495a", "#d9c7a2")
RG, RGY = V((-.52, .0, 6.28)), HY - 10
rag = r.part("rag_rug", tuple(RG), (0, RGY, 0), smooth_angle=80, lm=.6, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
nr = len(RAGS)
for k in range(nr):
    a0, a1 = .06 + .84 * k / nr, .06 + .84 * (k + 1) / nr
    tone = lambda c, k=k: mix(RAGS[k], RAGS[(k + 4) % nr], smooth(noise.noise(V((math.atan2(c.x, c.z) * 1.4, k * 3.1, 0))) * 8 - 2))

    def turn_of(u, v):
        a, q = 2 * math.pi * (1 - u), v * 2 - 1
        rad = lerp(a0, a1, v) + .0015
        return V((math.cos(a) * rad * 1.62, .003 + .014 * max(0, 1 - q * q) ** .6, math.sin(a) * rad))
    rag.sheet(turn_of, 50 if k > 6 else 34, 3, "c_rag", uv_scale=(max(2, round((a0 + a1) * math.pi * 1.32 / .30)), 1), uv_at=(k * .37, 0), colour=tone)
rag.lathe([(.062, .008), (.03, .0145), (0, .015)], (0, 0, 0), "c_wool", 24, caps=False, scale=(1.62, 1, 1), colour=RAGS[1])

# A fleece, to lie on, as near the fire as is wise.
FL = V((-2.42, 0, 6.62))
FY = 28
fleece = r.part("fleece", tuple(FL), (0, FY, 0), loose=True, lm=0, smooth_angle=85, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
hide = [(0, .86), (.17, .84), (.26, .72), (.44, .78), (.52, .66), (.40, .42), (.38, .10), (.40, -.24), (.56, -.44), (.50, -.60), (.30, -.62), (.16, -.80), (0, -.84)]
hide += [(-x, z) for x, z in hide[-2:0:-1]]
hide, _ = through([V((x, 0, z)) for x, z in [*hide, hide[0]]], [0] * (len(hide) + 1), 2)
hide = [(q.x, q.z) for q in hide[:-1]]


def woolly(u, v):
    t = u * len(hide)
    i = int(t) % len(hide)
    a, b = hide[i], hide[(i + 1) % len(hide)]
    x, z = lerp(a[0], b[0], t - int(t)), lerp(a[1], b[1], t - int(t))
    k = v ** .8 * (1.02 + .055 * noise.noise(V((x * 13, z * 13, 5))) * v)
    x, z = x * k, z * k
    y = .006 + .042 * (1 - v ** 5) + (.016 * noise.noise(V((x * 8, z * 8, 2))) + .010 * noise.noise(V((x * 19, z * 19, 7)))) * (1 - v ** 3)
    return V((x, y if v < .99 else .003, z))


fleece.sheet(woolly, 66, 9, "c_fleece", colour=fur)
for k in range(170):                    # locks that hang over the edge of it, or the edge would be cut with scissors
    u = (k + rng.random()) / 170
    o = woolly(u, 1)
    out = V((o.x, 0, o.z)).normalized()
    out = (out + V((-out.z, 0, out.x)) * rng.uniform(-.8, .8)).normalized()
    across, long = V((-out.z, 0, out.x)) * -rng.uniform(.008, .013), rng.uniform(.022, .050)
    at_ = V((rng.random(), 0, rng.random()))
    fleece.sheet(lambda u, v: V((o.x, 0, o.z)) - out * .022 + out * long * v + across * ((2 * u - 1) * (1 - .85 * v * v)) + UP * (.0075 * (1 - v ** 2) + .0022 + .0015 * (k % 3)), 1, 2, "c_fleece",
                 colour=fur, uv_all=lambda c, at_=at_: ((c.x + at_.x), (c.z + at_.z)))
r.spot("seat", tuple(FL + UP * .05), (0, FY, 0), name="fleece_seat", lie=True, text="Lie by the fire", size=[.8, .15, 1.5])

# -- the bunk ----------------------------------------------------------------------------------------------------------------------------
B0, B1, BD, BH = 2.30, 4.42, .98, .50
bunk = r.part("bunk", solid=True, lm=.6, smooth_angle=60, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
lp = lambda s, y, z: LM @ V((s, y, z))
for s in (B0, B1):
    for z in (.17, BD):
        timber(bunk, lp(s, 0, z), lp(s, 2.12, z), .055, "c_log", "#dcae78", seg=12, nu=3, seed=int(s * 7 + z * 9), caps=(False, "#f0dcba"), ease=(0, .014))
    timber(bunk, lp(s, 2.02, .12), lp(s, 2.02, BD + .10), .042, "c_log", "#dcae78", seg=10, nu=2, seed=int(s * 11), caps=(False, "#f0dcba"), tenon=(.026, .06, 0), ease=(0, .012))
    into(bunk, LM, lambda p: p.box((.035, .42, BD - .24), (s, .74, (BD + .17) / 2), "c_log", bevel=.006, colour="#d4a672"))
timber(bunk, lp(B0 - .10, 2.10, BD), lp(B1 + .10, 2.10, BD), .044, "c_log", "#dcae78", seg=12, nu=3, seed=77, caps=("#f0dcba", "#f0dcba"), ease=.014)
into(bunk, LM, lambda p: p.box((B1 - B0 - .09, .20, .040), ((B0 + B1) / 2, BH - .06, BD), "c_log", bevel=.008, colour="#d4a672"))
into(bunk, LM, lambda p: p.box((B1 - B0 - .09, .03, BD - .16), ((B0 + B1) / 2, BH - .15, (BD + .16) / 2), "c_grey", bevel=0, colour="#a58e70"))
for k in range(2):                      # drawers under it
    s = lerp(B0, B1, .27 + .46 * k)
    into(bunk, LM, lambda p: (p.box((.94, .25, .030), (s, .185, BD - .022), "c_log", bevel=.008, colour="#c99a64"),
                              [p.ball(.018, (s + e * .22, .19, BD + .010), "brass_dull", seg=12, scale=(1, 1, .8)) for e in (-1, 1)]))
into(bunk, LM, lambda p: p.box((B1 - B0 - .10, .035, BD - .20), ((B0 + B1) / 2, .055, (BD + .15) / 2), "c_grey", bevel=0, colour="#5d5043"))
bed = r.part("bedding", loose=True, lm=0, smooth_angle=80, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
into(bed, LM, lambda p: f._pad(p, (B1 - B0 - .12, .17, BD - .13), ((B0 + B1) / 2, BH + .025, (BD + .13) / 2 - .01), "linen", crown=.12, n=8))
NU_, NV_ = 8, 5


def bedtop(s, t):
    """The top of the quilt: s along the bunk, t across it from the wall, past the edge and down."""
    t0 = BD - .10
    y = BH + .142 + .030 * math.exp(-((t - .52) / .28) ** 2) * (1 + .5 * noise.noise(V((s * 1.6, t * 2, 3)))) + .012 * noise.noise(V((s * 5, t * 5, 1)))
    if t > t0:
        k = (t - t0) / .30
        return V((s, y - .30 * k ** 1.35, t0 + .165 * min(1, k * 2.2) ** .6 + .012 * math.sin(s * 11) * k))
    return V((s, y, t))


QUILT = [("c_check", "#ffffff"), ("c_wool", "#e9dcc0"), ("c_tartan", "#ffffff"), ("c_wool", "#3f6b5c"), ("c_wool", "#a8433c"), ("c_wool", "#3b4d60"), ("c_wool", "#c98f4a")]
q0, q1 = B0 + .07, B1 - .52
for i in range(NU_):
    for j in range(NV_):
        mat, tint = QUILT[(i * 3 + j * 5 + (i * j) % 3) % 7]

        def patch(u, v):
            q = bedtop(lerp(q0, q1, (i + u) / NU_), lerp(.20, BD + .19, (j + v) / NV_))
            e = 16 * u * (1 - u) * v * (1 - v)
            out = UP if (j + v) / NV_ < .72 else V((0, .4, .9))
            return LM @ (q + out * (.016 * e ** .7))
        tu, tv = r.tiles(mat)
        bed.sheet(patch, 3, 3, mat, colour=tint, uv_scale=((q1 - q0) / NU_ / tu, 1.10 / NV_ / tv), uv_at=(i * .37 + j * .11, j * .29 + i * .17))
hem = lambda k: LM @ (bedtop(lerp(q0, q1, k / 16), BD + .19) + V((0, .004, -.004)))
bed.tube([hem(k) for k in range(17)], .011, "c_wool", seg=6, _smooth=True, colour="#8f2f33")
# The sheet, turned down over it.
bed.sheet(lambda u, v: LM @ (bedtop(q1 - .13 + .17 * u, lerp(.19, BD + .197, v)) + V((0, .023 + .014 * math.sin(math.pi * u), .024 * smooth((v - .55) / .2)))), 4, 12, "c_sheet", thick=.006)
into(bed, LM, lambda p: f.cushion(p, (B1 - .27, BH + .215, .42), .50, "linen", (0, 4, 16), .44))
into(bed, LM, lambda p: f.cushion(p, (B1 - .25, BH + .235, .74), .40, "c_check", (0, -12, 20), .46))
bunny(bed, tuple(lp(B1 - .58, BH + .175, .36)), spin(LM) + 18, .17, "#cdb79c", plush="plush")
r.spot("seat", tuple(lp((B0 + B1) / 2, BH + .18, .55)), (0, house.yaw(LEFT) - 90, 0), name="bunk_seat", lie=True, text="Under the quilt", size=[1.7, .3, .8])
for e, (s, w) in enumerate(((B0 + .09, .30), (B1 - .10, .26))):      # its curtains, drawn back
    def pleat(u, v):
        wide = w * (1 - .45 * math.exp(-((v - .56) / .16) ** 2)) if e == 0 else w * (1 - .40 * math.exp(-((v - .56) / .16) ** 2))
        way = 1 if e == 0 else -1
        return LM @ V((s + way * (u * wide - .02), lerp(2.05, .695, v), BD + .004 + .030 * math.sin(u * 6.28 * 4) * (.55 + .45 * v)))
    bed.sheet(pleat if e == 0 else (lambda u, v: pleat(1 - u, v)), 24, 8, "c_check", uv_scale=(w * 3.3, 2.2))       # it is more than twice as wide as the place it has
    # A band round its waist, that is pulled tight and hooked to the post.
    waist = [(-.030, .010), (.02, .036), (.30, .041), (.70, .041), (.98, .036), (1.03, .010), (.98, -.020), (.50, -.024), (.02, -.020), (-.030, .010)]

    def sash_of(u, v):
        k = u * (len(waist) - 1)
        a, b = waist[min(8, int(k))], waist[min(9, int(k) + 1)]
        x, z = lerp(a[0], b[0], k - int(k)), lerp(a[1], b[1], k - int(k))
        return lp(s + (1 if e == 0 else -1) * (w * .575 * x - .02), 1.291 + (.018 + .003 * math.sin(x * 9)) * (1 - 2 * v) + .020 * (x - .5) * (1 if e else -1), BD + .004 + z)
    bed.sheet(sash_of, 18, 1, "c_wool", colour="#e6d3ae")
for k in range(9):
    s = lerp(B0 + .08, B0 + .36, k / 4) if k < 5 else lerp(B1 - .36, B1 - .10, (k - 5) / 3)
    bed.tube([lp(s, 2.10 + .052 * cos(a), BD + .052 * sin(a)) for a in range(0, 361, 40)], .0045, "brass_dull", seg=6, _smooth=True)
# Snowshoes, hung over nothing in particular.
shoes = r.part("snowshoes", loose=True, lm=0, smooth_angle=60, touch=dict(sounds=["wicker_0", "wood_2"], volume=.4))
for k, (s, tilt) in enumerate(((1.30, 14), (1.62, -12))):
    m = LM @ place((s, 1.66, .145 + .022 * k), (0, 0, tilt))
    rim = [(0, .44), (.075, .42), (.125, .32), (.135, .16), (.115, -.02), (.065, -.20), (.022, -.36), (.010, -.50), (-.010, -.50), (-.022, -.36), (-.065, -.20), (-.115, -.02), (-.135, .16), (-.125, .32), (-.075, .42), (0, .44)]
    hoop, _ = through([V((x, y, .030 * smooth((y - .28) / .16))) for x, y in rim], [0] * len(rim), 2)            # bent out of one ash lath, its toe turned up
    into(shoes, m, lambda p: p.tube(hoop, .0105, "c_grey", seg=7, _smooth=True, colour="#b98a58"))

    def across(y):
        for (x0, y0), (x1, y1) in zip(rim, rim[1:8]):
            if y1 <= y <= y0:
                return lerp(x0, x1, (y0 - y) / (y0 - y1))
        return .02
    for y in (.235, -.075):
        into(shoes, m, lambda p: p.box((2 * across(y), .022, .012), (0, y, 0), "c_grey", bevel=.003, colour="#a97c4e"))
    for j in range(17):                 # rawhide, both ways on the slant
        c = -.30 + .042 * j
        for sl in (-1, 1):
            t = [(x_, c + sl * x_ * 1.1) for x_ in (lerp(-.14, .14, i / 28) for i in range(29))]
            t = [q for q in t if -.36 < q[1] < .43 and abs(q[0]) < across(q[1])]
            hole_at = [abs(q[0]) < .045 and .155 < q[1] < .226 for q in t]                   # where the toe goes through
            for piece in ([t] if not any(hole_at) else [t[:hole_at.index(True)], t[len(t) - hole_at[::-1].index(True):]]):
                if len(piece) > 2:
                    lift = lambda q: (*q, .003 * sl + .030 * smooth((q[1] - .28) / .16))
                    into(shoes, m, lambda p: p.tube([lift(piece[0]), lift(piece[-1])], .0021, "linen", seg=3, colour="#cdb48a"))
    into(shoes, m, lambda p: (p.tube([(sx * .046, .226 - .070 * (j > 0), .002) for sx, j in ((-1, 0), (-1, 1), (1, 1), (1, 0))], .0036, "linen", seg=5, colour="#a98f66"),
                              p.tube([(-across(.150), .152, .002), (across(.150), .152, .002)], .0046, "linen", seg=5, colour="#a98f66"),
                              # A strap over the toes, and one that goes round the heel.
                              p.sheet(lambda u, v: V((lerp(-.056, .056, u), .150 - .040 * v + .006 * math.sin(math.pi * u), .006 + .052 * math.sin(math.pi * u) ** .7)), 8, 1, "leather", thick=.003),
                              p.curve([(-.053, .130, .010), (-.056, .060, .030), (-.040, -.030, .040), (0, -.062, .040), (.040, -.030, .040), (.056, .060, .030), (.053, .130, .010)], .0052, "leather", seg=6, steps=3),
                              p.tube([(.050, .070, .036), (.062, .070, .036), (.062, .046, .038), (.048, .046, .038), (.050, .070, .036)], .0016, "brass_dull", seg=4)))
    shoes.tube([m @ V((0, .4225, -.12)), m @ V((0, .4225, .056))], .007, "c_iron", seg=7, colour="#3a3837")

# -- under the big window: a chest to sit on ------------------------------------------------------------------------------------------
W0, W1, WD, WH = 1.64, 3.84, .60, .40
chest = r.part("window_seat", solid=True, lm=.6, smooth_angle=50)
into(chest, BM, lambda p: (
    p.box((W1 - W0, WH - .09, .035), ((W0 + W1) / 2, .06 + (WH - .09) / 2, WD - .03), "c_grey", bevel=.004, colour="#c2a988"),
    [p.box((.035, WH - .03, WD - .16), (s, (WH - .03) / 2, .12 + (WD - .16) / 2), "c_grey", bevel=.004, colour="#b89f7e") for s in (W0 + .018, W1 - .018)],
    hewn(p, (W0 - .02, WH - .02, .375), (W1 + .02, WH - .02, .375), .53, .045, "c_grey", "#d8c0a0", n=6, rough=.004, seed=3, chamfer=.12),
    [p.box((.07, WH - .06, .022), (s, WH / 2 - .02, WD - .004), "c_grey", bevel=.005, colour="#d8c0a0") for s in (W0 + .035, (W0 + W1) / 2, W1 - .035)],
    p.box((W1 - W0, .07, .022), ((W0 + W1) / 2, .035, WD + .0005), "c_grey", bevel=.005, colour="#d8c0a0")))
soft_ = r.part("window_cushions", loose=True, lm=0, smooth_angle=80)
into(soft_, BM, lambda p: f._pad(p, (W1 - W0 - .06, .10, .44), ((W0 + W1) / 2, WH + .048, .385), "c_check", crown=.25, cord="c_wool", n=10))
into(soft_, BM, lambda p: f.cushion(p, (W0 + .22, WH + .285, .27), .40, "c_seat", (68, 24, 4), .5))
into(soft_, BM, lambda p: f.cushion(p, (W1 - .24, WH + .285, .28), .42, "c_knit", (68, -20, -5), .5))
into(soft_, BM, lambda p: f._book(p, place((W1 - .72, WH + .118, .42), (0, 30, 90)), .032, .20, .14, "c_wool", mix("#3f6b5c", "#3f6b5c", 0), rng))
bunny(soft_, tuple(BM @ V((W0 + .56, WH + .098, .30))), HY - 14, .20, "#efe6d6", plush="plush")
for k, s in enumerate((W0 + .75, W1 - .70)):
    r.spot("seat", tuple(BM @ V((s, WH + .11, .42))), (0, HY, 0), name="window_seat", text="Sit in the window", size=[.8, .3, .45])

# -- by the way out: a bench, boots, coats -------------------------------------------------------------------------------------------------
E0, E1 = .55, 1.95
wet = r.part("boot_bench", solid=True, lm=.6, smooth_angle=60)
into(wet, R2M, lambda p: (hewn(p, (E0, .435, .34), (E1, .43, .33), .34, .060, "c_log", "#e0b47e", n=5, rough=.010, seed=8, chamfer=.3),
                          [timber(p, (s + d * .03, 0, z), (s, .42, .335 + (z - .335) * .6), .028, "c_log", "#c99a64", seg=8, nu=1, seed=int(s * 9)) for s, d in ((E0 + .16, -1), (E1 - .16, 1)) for z in (.21, .46)],
                          hewn(p, (E0 - .1, 1.70, .135), (E1 + .25, 1.70, .135), .035, .13, "c_grey", "#c7ad8a", n=4, rough=.004, seed=2)))
PEGS = [E0 + .05 + .30 * k for k in range(6)]
for s in PEGS:
    into(wet, R2M, lambda p: timber(p, (s, 1.685, .14), (s, 1.735, .255), .013, "c_log", "#e8c594", seg=8, nu=1, seed=int(s * 50), caps=(False, "#f4e2c4")))
r.spot("seat", tuple(R2M @ V((1.25, .47, .34))), (0, spin(R2M), 0), name="boot_seat", text="Boots off", size=[.9, .25, .4])


def boot(p, m, s, tone_, cuff, seed):
    """One of a pair, its toe towards +z of m, with a bit of a slouch."""
    rings = []
    for y, z, w, d in ((.009, .055, .046, .128), (.018, .055, .050, .134), (.045, .052, .049, .126), (.075, .035, .046, .098), (.105, .004, .044, .064), (.16, -.006, .045, .056), (.225, -.008, .050, .060), (.262, -.004, .053, .063)):
        rings.append([V(((w + .004 * noise.noise(V((sin(k * 22.5) * 1.3, y * 14, seed + cos(k * 22.5))))) * sin(a := k * 22.5), y, z + (d * (1.0 if cos(a) > 0 else .62)) * cos(a) + .010 * noise.noise(V((y * 12, seed, 1))) * (y > .1))) * s for k in range(16)])
    into(p, m, lambda q: (q.loft(rings, "leather" if tone_ is None else "c_enamel", colour=tone_ or "#ffffff"),
                          q.tube([V((sin(a) * .055, .262, -.004 + cos(a) * .064)) * s for a in range(0, 361, 36)], .017 * s, "c_fleece", seg=6, _smooth=True, colour=cuff),
                          q.lathe([(0, .264 * s), (.046 * s, .266 * s)][::-1], (0, 0, -.004 * s), "ink", 12, caps=False),
                          q.prism([(sin(a) * .054 * s, (.055 + cos(a) * (.140 if cos(a) > 0 else .088)) * s) for a in range(0, 360, 24)], .016 * s, (0, -.001, 0), "ink"),
                          [q.tube([V((-.030, y, z)) * s, V((0, y + .008, z + .008)) * s, V((.030, y, z)) * s], .0032 * s, "linen", seg=5) for y, z in ((.10, .058), (.13, .051), (.165, .041), (.20, .046))]))


boots = r.part("boots", solid=True, lm=0, smooth_angle=75, touch=dict(sounds=["boot_0", "boot_1"], volume=.55))
for k, (s, z, a, big, tone_, cuff) in enumerate(((.74, .47, 4, 1.10, None, "#efe2c8"), (.89, .455, -5, 1.10, None, "#efe2c8"), (1.16, .60, 12, .95, "#8c2b2b", "#fff6e6"), (1.30, .57, -2, .95, "#8c2b2b", "#fff6e6"), (1.62, .50, -8, .68, "#3f6b5c", "#fff6e6"), (1.73, .53, 9, .68, "#3f6b5c", "#fff6e6"))):
    boot(boots, R2M @ place((s, .001, z), (0, a, 0)), big, tone_, cuff, k)
melt = r.part("puddle", loose=True, lm=0)
melt.lathe([(.24, .0032), (0, .0036)], tuple(R2M @ V((1.24, 0, .68))), "c_icicle", 20, (0, spin(R2M), 0), caps=False, wobble=.35, scale=(1, 1, .56))

coats = r.part("coats", loose=True, lm=0, smooth_angle=80, touch=dict(sounds=["cloth_1", "cloth_2", "zip_0"], volume=.45))


def coat(s, long, wide, mat, tint, seed, trim="#efe2c8", dark=.45):
    """Hung by the loop in its collar, so all of it falls from one place: narrow shoulders, and folds that open as they go down."""
    def body(a, t, out=0):
        w = wide * keyed(t, (0, .30), (.07, .46), (.20, .82), (.55, .88), (1, 1.0))
        d = keyed(t, (0, .040), (.12, .062), (.35, .078), (1, .105))
        open_ = smooth((t - .12) / .7)
        fold = open_ * (.55 * cos(a * 4 + seed * 50) + .45 * cos(a * 7 + seed * 90 + 40 * t) + .5 * noise.noise(V((a * .02, t * 1.6, seed))))
        k = 1 + .34 * fold * smooth(t * 2 - .2) + out
        y = 1.688 - long * t - .085 * abs(sin(a)) ** 1.6 * smooth(t * 5) * (1 - t) ** 1.5 + .010 * cos(a * 3 + seed * 40) * open_
        return V((s + w * sin(a) * (1 + .07 * fold) + .018 * t * math.sin(seed * 2.1), y, .232 + max(-.080, d * cos(a) * k)))

    def shaded(c):
        q = noise.noise(V((c.x * 17, c.y * 2.6, c.z * 14 + seed)))
        return mix(tint, "#000000", max(0, min(dark, .12 - 1.15 * q + .25 * (c.z < .20) + .9 * (c.y > 1.683) - 2.2 * (c.z - .315) * (c.y < 1.45))))
    into(coats, R2M, lambda p: p.loft([[body(a * 360 / 28, k / 10) for a in range(28)] for k in range(11)], mat, colour=shaded))
    hem = lambda t, k: into(coats, R2M, lambda p: p.tube([body(a, t, .015) for a in range(-100, 101, 10)], k, mat, seg=5, _smooth=True, colour=mix(tint, "#000000", .28)))
    hem(.985, .0055)
    front = lambda t, x=0: body(math.degrees(math.asin(max(-1, min(1, x / (wide * .85))))), t)
    # One side of it laps over the other, and there are pockets.
    into(coats, R2M, lambda p: p.sheet(lambda u, v: front(lerp(.07, .985, v), .030 * (2 * u - 1) + .012) + V((0, 0, .0075 * (1 - (2 * u - 1) ** 6) + .0025)), 5, 14, mat, colour=lambda c: mix(shaded(c), "#000000", .06)))
    for sx in (-1, 1):
        px = sx * wide * .50
        into(coats, R2M, lambda p: (p.sheet(lambda u, v: front(lerp(.575, .73, v), px + (u - .5) * wide * .42) + V((0, 0, .007 * min(1, 9 * u, 9 * (1 - u), 9 * (1 - v)) + .003)), 5, 4, mat, colour=lambda c: mix(shaded(c), "#000000", .10)),
                                    p.sheet(lambda u, v: front(lerp(.56, .615, v), px + (u - .5) * wide * .46) + V((0, 0, .013 * min(1, 9 * u, 9 * (1 - u), .55 + v) + .003)), 5, 2, mat, colour=lambda c: mix(shaded(c), "#000000", .16))))
        # A sleeve: it hangs straight from the shoulder, breaks at the elbow, and is flat for having no arm in it.
        top, drop = V((s + sx * wide * .50, 1.688 - long * .13, .236)), min(.60, long * .72)
        rings = [[top + V((-sx * wide * .36 + .014 * sin(a), .052 + .010 * cos(a), -.004)) for a in range(0, 360, 36)]]
        for k in range(11):
            t = k / 10
            c = top + V((sx * (wide * .52 * smooth(t * 1.9) + .012 * math.sin(t * 5 + seed)), -drop * t + .035 * smooth(t * 4) * (1 - t), .030 * smooth(t * 2) + .030 * smooth((t - .5) * 2)))
            a_, b_ = lerp(.066, .046, t) * (1 if k else .72), lerp(.050, .032, t) * (1 if k else .80)
            crumple = .13 * math.exp(-((t - .52) / .16) ** 2) + .05
            rings.append([c + V((a_ * sin(a) * (1 + crumple * math.sin(t * 38 + a * .035 + seed)), .010 * sin(a) * sx, b_ * cos(a) * (1 + crumple * 1.5 * math.sin(t * 38 + 1.2 + a * .02 + seed)))) for a in range(0, 360, 36)])
        into(coats, R2M, lambda p: p.loft(rings, mat, colour=shaded))
        end = sum(rings[-1], V()) / 10
        into(coats, R2M, lambda p: p.tube([end + V((.046 * sin(a), .004 * cos(a * 2), .034 * cos(a))) for a in range(0, 361, 30)], .017, "c_fleece", seg=7, _smooth=True, colour=trim))
    # The collar lies open on the shoulders. It hangs from its loop, and the loop from the peg.
    ruff = [V((s + sin(a) * (.082 + .020 * cos(a)), 1.700 - .050 * max(0, cos(a)) ** 2 - .020 * abs(sin(a)), .240 + .062 * cos(a))) for a in range(0, 361, 24)]
    into(coats, R2M, lambda p: (p.tube([q + V((0, .004 * noise.noise(q * 60), 0)) for q in ruff], [.027 + .008 * noise.noise(q * 45 + V((seed, 0, 0))) for q in ruff], "c_fleece", seg=8, _smooth=True, colour=trim),
                                p.tube([V((s - .020, 1.700, .205)), V((s - .008, 1.742, .222)), V((s + .008, 1.742, .222)), V((s + .020, 1.700, .205))], .0035, "leather", seg=5, _smooth=True)))
    for t in (.24, .38, .52):           # toggles of horn, in loops of cord
        q = front(t, .012) + V((0, 0, .017))
        into(coats, R2M, lambda p: (p.tube([q + V((-.021, -.003, .003)), q + V((0, 0, .006)), q + V((.021, .003, .003))], [.0045, .0065, .0045], "c_grey", seg=7, _smooth=True, colour="#ecd2a6"),
                                    p.tube([q + V((.055, .004, -.006)), q + V((.020, .008, .002)), q + V((.004, .006, .010)), q + V((.004, -.006, .010)), q + V((.020, -.007, .002)), q + V((.055, -.005, -.006))], .0028, "leather", seg=5, _smooth=True),
                                    p.tube([q + V((-.050, .003, -.006)), q + V((-.012, .001, .002))], .0028, "leather", seg=5)))


coat(PEGS[1], .92, .200, "c_wool", "#7c2f33", 1)
coat(PEGS[3] + .02, .70, .168, "c_wool", "#b98237", 5)
# A scarf, folded once along itself, one end longer than the other.
thrown(coats, R2M @ place((PEGS[4] + .055, 0, .215)), [(1.10, .042), (1.40, .050), (1.68, .044), (1.755, .012), (1.70, -.028), (1.46, -.040), (1.28, -.035)], .135, "c_knit", 6, wave=.018, seed=5, fringe="#d9c7a2", thick=.016)
thrown(coats, R2M @ place((PEGS[4] + .020, 0, .215)), [(1.00, .020), (1.40, .024), (1.68, .024), (1.742, .010), (1.70, -.012), (1.55, -.016)], .115, "c_knit", 5, wave=.016, seed=9, fringe="#d9c7a2", thick=.016)
hat_ = [(.108, 0), (.116, .012), (.116, .055), (.108, .064), (.104, .10), (.080, .145), (.040, .168), (0, .172)]
into(coats, R2M, lambda p: (p.lathe(hat_, (PEGS[5], 1.60, .235), "c_knit", 22, (24, 0, 0), caps=False), p.lathe([(.100, .06), (.112, 0)], (PEGS[5], 1.60, .235), "c_wool", 22, (24, 0, 0), caps=False, colour="#5a1f22"), p.ball(.036, tuple(place((PEGS[5], 1.60, .235), (24, 0, 0)) @ V((0, .185, 0))), "c_fleece", seg=12)))

# -- where the cocoa is made ------------------------------------------------------------------------------------------------------------------
C0, C1, CD, CH = .42, 2.52, .60, .88
galley = r.part("counter", solid=True, lm=.7, smooth_angle=50)
into(galley, L2M, lambda p: (
    hewn(p, (C0 - .03, CH - .03, .375), (C1 + .03, CH - .03, .37), .52, .062, "c_log", "#f0cfa0", n=8, rough=.007, seed=6, chamfer=.18),
    [p.box((.045, CH - .07, CD - .18), (s, (CH - .07) / 2, .12 + (CD - .18) / 2), "c_grey", bevel=.004, colour="#b89f7e") for s in (C0 + .03, 1.18, C1 - .03)],
    p.box((C1 - C0 - .05, .035, CD - .20), ((C0 + C1) / 2, .12, .12 + (CD - .20) / 2), "c_grey", bevel=.004, colour="#a98f70"),
    p.box((C1 - 1.18 - .08, .030, CD - .21), ((1.18 + C1) / 2, .47, .12 + (CD - .21) / 2), "c_grey", bevel=.004, colour="#b89f7e"),
    p.box((C1 - C0, CH - .1, .02), ((C0 + C1) / 2, CH / 2, .135), "c_grey", bevel=0, colour="#6f5b46"),
    [p.box((.168, CH - .25, .028), (C0 + .15 + .176 * k, .14 + (CH - .25) / 2, CD - .062), "c_grey", bevel=.004, colour=mix("#7f9a8c", "#5f7a6c", rng.random())) for k in range(4)],
    [p.box((.66, .085, .020), (C0 + .413, y, CD - .040), "c_grey", bevel=.004, colour="#6d897b") for y in (.24, .66)],
    p.curve([(C0 + .69, .52, CD - .052), (C0 + .69, .52, CD - .020), (C0 + .69, .42, CD - .020), (C0 + .69, .42, CD - .052)], .006, "c_iron", seg=7, steps=3, colour="#3a3837")))
into(galley, L2M, lambda p: (hewn(p, (C0 + .05, 1.52, .225), (C1 - .15, 1.52, .225), .215, .040, "c_log", "#e6bf8c", n=6, rough=.005, seed=9, chamfer=.2),
                             [p.prism([(s - .02, .11), (s + .02, .11), (s + .015, .30), (s - .015, .30)], .10, (0, 1.40, 0), "c_grey", bevel=.012, colour="#b89f7e") for s in (C0 + .25, C1 - .38)]))
pots = r.part("larder", loose=True, lm=0, smooth_angle=50, touch=dict(sounds=["wood_2", "china_0"], volume=.35))
yy = CH + .001
JAR = ((.60, "#7a2230", "#c23a34"), (.70, "#c8862a", "#e9dcc0"), (.795, "#5d7a34", "#c23a34"), (.90, "#4a1c30", "#e9dcc0"), (1.00, "#b5522a", "#c23a34"))


def label(p, s, y, z, rad, h_, wide=50, colour="#ecdfc2"):
    """A bit of paper stuck round something."""
    p.sheet(lambda u, v: V((s + (rad + .002) * sin(lerp(wide, -wide, u)), y + h_ * v, z + (rad + .002) * cos(lerp(wide, -wide, u)))), 6, 1, "paint", colour=colour)
    for k in range(3):
        p.sheet(lambda u, v: V((s + (rad + .004) * sin(lerp(wide, -wide, .22 + u * (.56 - .12 * k))), y + h_ * (.70 - .22 * k + .07 * v), z + (rad + .004) * cos(lerp(wide, -wide, .22 + u * (.56 - .12 * k))))), 3, 1, "ink")


into(pots, L2M, lambda p: (
    [(p.lathe([(.030, 0), (.038, .004), (.040, .020), (.040, .075), (.030, .092), (.030, .098)], (s, 1.541, .235), "c_enamel", 18, caps=False, colour=lambda c, c_=c_, s=s: mix(c_, "#000000", max(0, .25 + .5 * noise.noise(c * 55)))),
      p.lathe([(.046 + .003 * (s * 100 % 2), .088), (.035, .099), (.034, .112), (0, .114)], (s, 1.541, .235), "c_check" if t_ == "#c23a34" else "c_wool", 16, caps=False, colour="#ffffff" if t_ == "#c23a34" else t_, wobble=.05),
      label(p, s, 1.566, .235, .040, .040)) for s, c_, t_ in JAR],
    f.books(p, (1.42, 1.541, .225), .50, "c_wool", rng, 0, .22, .15),
    p.lathe([(.054, 0), (.095, .016), (.098, .0185), (.095, .0215), (.066, .009), (0, .007)], (2.05, 1.574, .225), "c_enamel", 26), [p.lathe([(.080, .011), (.098, .0185), (.090, .0215)], (2.05, 1.541 + .011 * j, .225), "c_enamel", 26, caps=False) for j in range(3)],
    p.lathe([(.055, 0), (.075, .004), (.080, .05), (.076, .056), (.070, .05), (.052, .012), (0, .010)], (2.05, 1.5815, .225), "c_enamel", 24, colour="#a92c2a"),
    # A cocoa tin, a pan, a loaf that somebody has begun.
    p.box((.105, .150, .075), (.66, yy + .075, .27), "c_enamel", (0, 14, 0), bevel=.008, colour="#5a2f24"), p.box((.088, .012, .058), (.66, yy + .156, .27), "brass_dull", (0, 14, 0), bevel=.004),
    into(p, place((.66, yy, .27), (0, 14, 0)), lambda q: (q.box((.074, .070, .002), (0, .080, .0395), "paint", bevel=0, colour="#e6d2a2"), q.box((.058, .012, .002), (0, .098, .0425), "c_enamel", bevel=0, colour="#a2302c"),
                                                          [q.box((.046 - .010 * k, .004, .002), (0, .078 - .012 * k, .0425), "ink", bevel=0) for k in range(3)])),
    p.lathe([(.090, 0), (.098, .006), (.102, .078), (.106, .080), (.106, .084), (.099, .084), (.094, .010), (0, .009)], (.94, yy, .36), "c_enamel", 28, colour="#e9dcc0"), p.lathe([(.0965, .052), (0, .052)], (.94, yy, .36), "soil", 28, caps=False),
    p.tube([(1.04, yy + .066, .39), (1.12, yy + .078, .42), (1.21, yy + .082, .455)], .009, "c_enamel", seg=9, _smooth=True, colour="#e9dcc0"),
    p.tube([(.92, yy + .030, .34), (.86, yy + .20, .25)], .0065, "c_log", seg=8, colour="#d9b07c"),
    p.tube([(.94 + .104 * sin(a), yy + .0835, .36 + .104 * cos(a)) for a in range(0, 361, 15)], .0030, "c_enamel", seg=5, _smooth=True, colour="#2f4a63"),
    p.prism([(1.42, .24), (1.86, .23), (1.87, .46), (1.41, .455)], .022, (0, yy, 0), "c_log", bevel=.006, colour="#c89a66"),
    p.box((.17, .022, .0025), (1.60, yy + .026, .435), "steel", (90, 12, 0), bevel=.001), p.box((.10, .020, .015), (1.735, yy + .030, .408), "c_grey", (0, 12, 0), bevel=.004, colour="#5d4632"),
    # Below: flour, a crock, blankets.
    p.lathe([(.12, 0), (.135, .01), (.14, .12), (.12, .22), (.105, .235), (.112, .25), (.100, .25), (0, .22)], (1.42, .138, .35), "c_enamel", 26, colour=lambda c: "#c9b48e" if c.y < .30 else "#7a4b2c"),
    [p.box((.44, .062, .30), (2.10, .172 + .066 * j, .34), m_, (0, 3 * j - 3, 0), bevel=.024, segments=2, colour=c_) for j, (m_, c_) in enumerate((("c_wool", "#8f2f33"), ("c_wool", "#d9c7a2"), ("c_tartan", "#ffffff"), ("c_wool", "#3f6b5c")))],
    [p.ball(.062 - .006 * j, (1.44 + .13 * j, .486 + .058 - .006 * j, .36 - .03 * (j % 2)), "c_wool", seg=14, rough=.03, colour=c_) for j, c_ in enumerate(("#a8433c", "#e6d3ae", "#3f6b5c"))],
    p.lathe([(.085, 0), (.10, .008), (.115, .11), (.12, .17), (.110, .172), (.10, .02), (0, .015)], (2.18, .486, .34), "c_wicker", 24), rim_of(p, V((2.18, .486, .34)), .115, .115, .172, .0095, 20)))


# The loaf, risen and slashed, and what has been cut off it.
def crust_of(a, w, h_):
    return V((math.copysign(abs(sin(a)) ** .80, sin(a)) * w / 2, max(0, h_ * (.44 + .56 * cos(a))), 0))


def loaf(p, s0, s1, y, z, w, h_):
    rings = []
    for k in range(21):
        t = 0 if k == 0 else (k - .82) / 19.18
        q = max(0, 1 - max(0, (t - .30) / .71) ** 2.6) ** .5
        ring = []
        for a in range(0, 360, 20):
            c = crust_of(a, w * max(.05, q), h_ * max(.06, q))
            top = max(0, cos(a))
            slash = abs(((t * 3.6 + c.x * 5) % 1) - .5) * 2
            c.y += top * h_ * (.075 * smooth((slash - .1) * 2.2) - .055 * (slash < .16)) * (.05 < t < .93)
            c += V((noise.noise(V((a * .05, t * 4, 1))), noise.noise(V((a * .05, t * 4, 6))), 0)) * .005
            ring.append(V((lerp(s0, s1, t), y + c.y, z + c.x)))
        rings.append(ring)

    def baked(c):
        t = (c.x - s0) / (s1 - s0)
        if t < .003:
            return mix("#ecd9ae", "#cfae78", max(0, .4 + .8 * noise.noise(c * 160)))
        slash = abs(((t * 3.6 + (c.z - z) * 5) % 1) - .5) * 2
        high_ = (c.y - y) / h_
        up_ = smooth((high_ - .55) * 3)
        crust = mix(mix("#8a4a1c", "#5d2c10", max(0, noise.noise(c * 30))), "#c98a44", max(0, min(1, .45 - .5 * high_ + .7 * noise.noise(c * 19))))
        return mix(crust, "#efd6a2", up_ * (1 - smooth(slash * 2.3 - .25)) * .85 + .22 * up_ * max(0, noise.noise(c * 70) + .2))
    p.loft(rings, "paint", colour=baked)


def slice_of(p, m, w, h_, t=.013):
    mid = V((0, h_ * .45, 0))
    ring = lambda k, d: [mid + (crust_of(a, w, h_) - mid) * k + V((0, 0, d)) for a in range(0, 360, 20)]
    into(p, m, lambda q: q.loft([[mid], ring(.93, 0), ring(.995, .001), ring(.995, t - .001), ring(.93, t), [mid + V((0, 0, t))]], "paint",
                                colour=lambda c: "#b06a30" if ((c.x / w * 2) ** 2 + ((c.y - mid.y) / h_ * 1.86) ** 2) > .80 and abs(c.z - t / 2) < t / 2 - .0005 else mix("#f0deb6", "#d8b984", max(0, .3 + .8 * noise.noise(c * 150)))))


into(pots, L2M, lambda p: (loaf(p, 1.575, 1.835, yy + .0215, .345, .150, .112),
                           slice_of(p, Matrix.Translation((1.545, yy + .024, .345)) @ rotation((0, 90, 0)).to_4x4() @ rotation((-24, 0, 0)).to_4x4(), .146, .108),
                           slice_of(p, Matrix.Translation((1.50, yy + .023, .350)) @ rotation((0, 94, 0)).to_4x4() @ rotation((-83, 0, 0)).to_4x4(), .146, .108),
                           [p.box((.004 + .003 * (k % 3), .003, .004), (1.47 + .013 * ((k * 7) % 11), yy + .0235, .30 + .012 * ((k * 5) % 13)), "paint", (0, 40 * k, 0), bevel=0, colour="#d9b070") for k in range(12)]))

# Over the counter, on a rail: what is used most.
RAIL, RZ = 1.382, .238
hook = lambda p, s: p.tube([(s - .002, RAIL + .004, RZ - .012), (s, RAIL + .015, RZ), (s, RAIL + .004, RZ + .012), (s, RAIL - .020, RZ + .004), (s, RAIL - .044, RZ - .004), (s, RAIL - .052, RZ + .006), (s, RAIL - .044, RZ + .014)], .0026, "c_iron", seg=5, _smooth=True, colour="#2e2c2b")
CAST = lambda c: mix("#1b1918", "#3a3431", max(0, min(1, .4 + noise.noise(c * 24))))


def skillet(p, s, rad):
    y = RAIL - .050 - .135 - rad
    p.lathe([(rad * .80, 0), (rad * .87, .005), (rad * .985, .040), (rad * 1.01, .046), (rad * .965, .046), (rad * .85, .010), (0, .009)], (s, y, RZ - .040), "c_iron", 26, (90, 0, 0), colour=CAST)
    grip = [(.013, -.004), (.010, .035), (.013, .095), (.016, .122), (.009, .137), (-.009, .137), (-.016, .122), (-.013, .095), (-.010, .035), (-.013, -.004)]
    p.plate([(x, y_) for x, y_ in grip], .010, (s, y + rad * .985, RZ - .003), "c_iron", bevel=.003, colour=CAST)
    p.plate([(rad * .20, -.014), (rad * .10, .012), (-rad * .10, .012), (-rad * .20, -.014)], .006, (s, y - rad * 1.0, RZ - .002), "c_iron", bevel=.002, colour=CAST)
    hook(p, s)


def spoon(p, s, kind):
    y = RAIL - .050
    tin = "#b9b6b0"
    p.tube([(s, y + .006, RZ), (s, y - .05, RZ + .002), (s, y - .16, RZ + .004), (s, y - .235, RZ - .004)], [.0036, .0052, .0040, .0046], "c_iron", seg=7, _smooth=True, colour=tin)
    if kind == "ladle":
        p.lathe([(0, 0), (.022, .003), (.036, .016), (.041, .034), (.0385, .034), (.033, .017), (.019, .0055), (0, .0035)], (s, y - .268, RZ + .032), "c_iron", 18, caps=False, colour=tin)
    else:
        for k in range(4):
            p.box((.0095, .082, .003), (s - .0225 + .015 * k, y - .278, RZ - .004), "c_iron", bevel=.001, colour=tin)
        for e in (0, .088):
            p.box((.057, .012, .0036), (s, y - .234 - e, RZ - .004), "c_iron", bevel=.001, colour=tin)
    hook(p, s)


def towel(p, s, w, front, back, mat):
    """Over the rail, and pulled a little to one side the last time it was used."""
    def at(u, v):
        x = (u - .5) * w * (1 - .10 * math.sin(math.pi * u))
        d = (v - .42) * (front + back)
        f_ = smooth(abs(d) / .12)
        y = RAIL + .0125 - max(0, abs(d) - .012) + .012 * (u - .5) * f_
        z = RZ + math.copysign(.0125 + .010 * f_, d) * min(1, abs(d) / .012) + f_ * (.008 * math.sin(u * 15 + 1) + .005 * noise.noise(V((u * 5, v * 6, s))))
        return V((s - x, y, z))
    p.sheet(at, 12, 16, mat)


into(pots, L2M, lambda p: (
    p.curve([(.665, 1.425, RZ), (.665, RAIL, RZ), (.70, RAIL, RZ)], .0065, "c_iron", seg=9, steps=4, colour="#2e2c2b"), p.curve([(2.10, RAIL, RZ), (2.140, RAIL, RZ), (2.140, 1.425, RZ)], .0065, "c_iron", seg=9, steps=4, colour="#2e2c2b"),
    p.tube([(.70, RAIL, RZ), (2.10, RAIL, RZ)], .0065, "c_iron", seg=9, colour="#2e2c2b"),
    spoon(p, .79, "ladle"), spoon(p, 1.035, "slice"), skillet(p, 1.215, .092), skillet(p, 1.48, .125),
    [(into(p, place((s, RAIL - .052, RZ + .004), (4, 0, 78)), lambda q: (f.mug(q, (0, -.045, 0), "c_enamel", .082, .040, 0), q.tube([(.0405 * sin(a), .037, .0405 * cos(a)) for a in range(0, 361, 30)], .0018, "c_enamel", seg=4, _smooth=True, colour="#24384c"))), hook(p, s)) for s in (1.715, 1.835)],
    towel(p, 1.985, .20, .40, .30, "c_check")))

# On the counter besides: spoons in a crock, a board against the wall, eggs, a jug.
into(pots, L2M, lambda p: (
    p.lathe([(.046, 0), (.054, .005), (.057, .05), (.055, .115), (.058, .125), (.054, .128), (.050, .120), (.050, .03), (0, .028)], (.535, yy, .245), "c_enamel", 24, colour=lambda c: mix("#cdb78e", "#8a5a34", smooth((c.y - yy - .085) / .02))),
    [(p.tube([(.535 + dx * .10, yy + .04, .245 + dz * .1), (.535 + dx, yy + h_, .245 + dz)], .0055, "c_log", seg=7, colour=tone_), p.ball(.0235, (.535 + dx * 1.13, yy + h_ + .028, .245 + dz * 1.13), "c_log", scale=(.92, 1.45, .36), seg=12, rot=(0, 30 * k, -dx * 260), colour=tone_)) for k, (dx, dz, h_, tone_) in enumerate(((-.052, .020, .235, "#d6a970"), (.030, -.030, .262, "#a8743e"), (.050, .030, .215, "#c4935a"), (-.012, .046, .245, "#8f5f33")))],
    into(p, place((2.262, yy, .222), (-9, 0, 2)), lambda q: q.plate([(.118, .004), (.120, .20), (.108, .245), (.060, .262), (.026, .272), (.024, .325), (.012, .340), (-.012, .340), (-.024, .325), (-.026, .272), (-.060, .262), (-.108, .245), (-.120, .20), (-.118, .004)], .020, (0, 0, 0), "c_log", bevel=.004, colour="#b98350", uv_all=lambda c: (c.y, c.x))),
    p.lathe([(.034, 0), (.038, .005), (.058, .028), (.070, .050), (.073, .053), (.069, .055), (.055, .032), (0, .012)], (1.300, yy, .445), "c_enamel", 26, colour=lambda c: "#2f5f78" if c.y - yy > .050 else "#e9e2d2"),
    [p.ball(.0205, (1.300 + .031 * sin(a), yy + .043 + u_, .445 + .031 * cos(a)), "paint", scale=(1, 1.26, 1), seg=10, rot=(70, a * 1.7, 0), colour=c_) for a, u_, c_ in ((10, 0, "#c98f66"), (100, .002, "#e2bd98"), (190, 0, "#b97a50"), (280, .002, "#ead2b4"), (330, .026, "#d3a079"))],
    p.lathe([(.046, 0), (.058, .006), (.072, .045), (.070, .085), (.052, .145), (.046, .172), (.054, .205), (.058, .208), (.054, .210), (.042, .174), (.044, .15), (0, .14)], (2.425, yy, .235), "c_enamel", 28, colour=lambda c: mix("#e8dfcb", "#2f4a63", smooth((c.y - yy - .198) / .004))),
    p.curve([(2.468, yy + .185, .243), (2.520, yy + .190, .252), (2.528, yy + .120, .254), (2.492, yy + .070, .246)], .0075, "c_enamel", seg=8, steps=4, colour="#2f4a63"),
    f.bottle(p, (.760, yy, .195), .235, "glass_amber")))

# A second shelf, for what is used at the solstice; it has begun to sag.
S2 = 1.865
into(galley, L2M, lambda p: (hewn(p, (C0 + .26, S2, .215), (C1 - .42, S2, .215), .185, .034, "c_log", "#d9ae7a", n=8, rough=.005, seed=14, chamfer=.2),
                             [p.prism([(s - .018, .11), (s + .018, .11), (s + .013, .27), (s - .013, .27)], .085, (0, S2 - .10, 0), "c_grey", bevel=.010, colour="#a98f70") for s in (C0 + .40, C1 - .58)]))
sy = S2 + .0185
TIN = (("#3f6b5c", .148), ("#a2302c", .122), ("#d9c08a", .098))
into(pots, L2M, lambda p: (
    [(p.lathe([(.044, 0), (.047, .003), (.047, h_ - .03), (.044, h_ - .028), (.0495, h_ - .028), (.0495, h_ - .004), (.040, h_ + .004), (0, h_ + .006)], (.80 + .108 * k, sy, .215), "c_enamel", 24, colour=c_), label(p, .80 + .108 * k, sy + .022, .215, .047, h_ * .46, 62)) for k, (c_, h_) in enumerate(TIN)],
    # A jug for cider, and a coffee pot that has been dropped.
    p.lathe([(.062, 0), (.070, .008), (.074, .09), (.066, .140), (.034, .175), (.024, .190), (.024, .212), (.029, .216), (.029, .226), (.020, .228), (0, .226)], (1.235, sy, .215), "c_enamel", 26, colour=lambda c: mix("#d2bd92", "#7a4b2c", smooth((c.y - sy - .125) / .012))),
    p.lathe([(.016, .222), (.019, .245), (0, .246)], (1.235, sy, .215), "c_log", 12, caps=False, colour="#b98350"),
    p.curve([(1.258, sy + .200, .215), (1.300, sy + .205, .215), (1.312, sy + .160, .215), (1.290, sy + .125, .215)], .008, "c_enamel", seg=8, steps=4, colour="#7a4b2c"),
    p.lathe([(.066, 0), (.071, .005), (.069, .012), (.050, .135), (.052, .139), (.050, .143), (.044, .158), (.018, .172), (.006, .175), (.011, .188), (0, .194)], (1.470, sy, .215), "c_enamel", 28, colour=lambda c: mix("#2f5470", "#dfe6ea", max(0, min(1, (noise.noise(c * 130) - .34) * 6)))),
    p.tube([(1.420, sy + .045, .222), (1.385, sy + .075, .232), (1.362, sy + .128, .238)], [.016, .011, .007], "c_enamel", seg=10, _smooth=True, colour="#2f5470"),
    p.curve([(1.518, sy + .125, .212), (1.572, sy + .130, .205), (1.572, sy + .060, .205), (1.530, sy + .030, .210)], .0065, "c_enamel", seg=8, steps=4, colour="#1f2a33"),
    # Bowls, one in another, and a basket.
    [p.lathe([(.034, .0), (.064 - .003 * j, .045), (.066 - .003 * j, .048), (.061 - .003 * j, .047), *([(.034, .010), (0, .009)] if j == 3 else [])], (1.700, sy + .017 * j, .220), "c_enamel", 22, caps=False, colour=c_) for j, c_ in enumerate(("#e9dcc0", "#a2302c", "#3f6b5c", "#e9dcc0"))],
    p.lathe([(.070, 0), (.080, .006), (.092, .075), (.096, .080), (.090, .084), (.076, .012), (0, .010)], (1.890, sy, .215), "c_wicker", 24), rim_of(p, V((1.890, sy, .215)), .093, .093, .080, .0075, 18)))

# Onions in a plait, and rosemary and yarrow drying from the shelf.
OX = 2.66
into(pots, L2M, lambda p: (
    p.tube([(OX, 1.70, .115), (OX, 1.705, .175)], .0045, "c_iron", seg=6, colour="#2e2c2b"),
    p.tube([(OX + .010 * math.sin(k * 1.9), 1.705 - .052 * k, .162 + .006 * math.cos(k * 1.9)) for k in range(11)], [.009, *[.015] * 8, .011, .006], "linen", seg=7, _smooth=True, colour="#c7a468"),
    [(p.lathe([(0, -.030), (.018, -.026), (.031, -.006), (.030, .010), (.013, .027), (.004, .046)], (OX + (.030 if k % 2 else -.030) * (1 - .3 * (k > 9)), 1.62 - .0385 * k, .178 + .012 * (k % 3)), "c_enamel", 11, (18, 40 * k, 62 if k % 2 else -62), caps=False, colour=mix("#b5702a", "#7d3a22", rng.random()))) for k in range(12)]))
for s, z, tint_, k in ((.545, .305, "#8c9a78", 0), (2.34, .300, "#a99a6a", 1)):
    into(pots, L2M, lambda p: (p.tube([(s, 1.505, z), (s, 1.44, z)], .0016, "linen", seg=4), p.lathe([(.010, -.012), (.0125, 0), (.010, .012)], (s, 1.432, z), "linen", 9, caps=False),
                               [p.sheet(lambda u, v, a=a: V((s, 1.462 - .235 * v - .012 * (a % 7) * v, z)) + V((cos(a), 0, sin(a))) * ((u - .5) * (.040 + .115 * v)) + V((-sin(a), 0, cos(a))) * (.030 * v * (a % 3 - 1)), 1, 2, "c_firs", uv_scale=(.5, .5), uv_at=SPRAY if k == 0 else BARE, colour=tint_) for a in (8, 65, 121)]))
# Straps to the door of the cupboard.
into(galley, L2M, lambda p: [p.plate([(C0 + .080, -.013), (C0 + .080, .013), (C0 + .27, .006), (C0 + .295, 0), (C0 + .27, -.006)], .004, (0, y, CD - .0305), "c_iron", bevel=.001, colour="#2e2c2b") for y in (.24, .66)])


def clementine(p, o):
    def skin(u, v):
        t = 180 * v
        d = V((sin(-360 * u) * sin(t), -cos(t), cos(-360 * u) * sin(t)))
        # Loose in its skin, so that it is a little quilted over the segments, and gathered where the stalk went in.
        rad = .036 * (1 + .025 * noise.noise(d * 1.4 + o * 40) + .008 * math.cos(math.radians(360 * u * 8)) * sin(t) ** 2 * (t > 60))
        return o + V((d.x * rad, d.y * .0315 - .0052 * math.exp(-((180 - t) / 21) ** 2) + .0022 * math.exp(-(t / 18) ** 2), d.z * rad))
    p.sheet(skin, 22, 10, "paint", soft_to=180, colour=lambda c: mix(mix("#e2761c", "#f39a38", .5 + 1.2 * noise.noise(c * 45)), "#b7a03c", .55 * smooth((c.y - o.y - .0235) / .006)))
    p.lathe([(.0072, .0268), (.0066, .0286), (.0036, .0280), (.0019, .0282), (.0016, .0312), (0, .0318)], tuple(o), "paint", 10, caps=False, colour=lambda c: "#8d7a48" if c.y - o.y > .030 else "#6f8a3e")


def quarters(p, keep):
    """The skin of one, opened in four from the top. keep: how much of its roundness it still has."""
    rows, long = 7, 2.85
    line, rad, y = [(0, -.0312, 0)], 0, -.0312
    for k in range(rows * 6):
        lean = keep * long * (k + .5) / (rows * 6)
        rad, y = rad + math.cos(lean) * .036 * long / (rows * 6), y + math.sin(lean) * .036 * long / (rows * 6)
        if k % 6 == 5:
            line.append((rad, y, lean))
    # Out along the skin of it and back along the pith.
    ring = [(-1, 0), (-.5, 0), (0, 0), (.5, 0), (1, 0), (.86, 1), (0, 1), (-.86, 1), (-1, 0)]
    for k in range(4):
        pith = set()

        def lobe(u, v):
            row, (q, within) = round(v * rows), ring[round(u * 8)]
            rad, y, lean = line[row]
            half = 44 * min(1, .036 * math.sin(long * v) / max(rad, 1e-6)) * (1 + .10 * noise.noise(V((v * 5, k, q * 2)))) if row else 44
            a, lift = 90 * k + 20 - q * half, .0020 * within * (row < rows)
            c = V((sin(a) * (rad - math.sin(lean) * lift), y + math.cos(lean) * lift, cos(a) * (rad - math.sin(lean) * lift)))
            if lift:
                pith.add(tuple(round(w, 5) for w in c))
            return c
        p.sheet(lobe, 8, rows, "paint", soft_to=180, colour=lambda c: "#f7e2b8" if tuple(round(w, 5) for w in c) in pith else "#e98226")


def segment(p, a):
    """One of the nine, with its pith along the thin edge."""
    rings = []
    for t in (0, 26, 56, 90, 124, 154, 180):
        q, y = .0318 * sin(t), .0258 * cos(t) - .002
        rings.append([V((0, y, 0)) + V((sin(a), 0, cos(a))) * .004] if t in (0, 180) else [V((sin(a + b) * q * d, y, cos(a + b) * q * d)) for d, b in ((.10, 0), (.55, -18), (.92, -15.5), (1, 0), (.92, 15.5), (.55, 18))])
    p.loft(rings, "paint", colour=lambda c: mix("#fbe3b4", "#f4942c", smooth((math.hypot(c.x, c.z) - .004) / .010)))


BO = L2M @ V((2.18, yy, .36))
bowl = r.part("bowl", tuple(BO), loose=True, solid=True, lm=0, smooth_angle=50, touch=dict(sounds=["wood_0", "wood_2"], volume=.35))
# Turned from one block, so that the grain runs straight across it, with a foot, a bead under the rim and a thick round lip.
bowl.lathe([(.052, .003), (.058, 0), (.066, .001), (.068, .010), (.094, .023), (.124, .049), (.1430, .0750), (.1480, .0820), (.1440, .0880), (.1385, .0860), (.1190, .0580), (.0850, .0340), (0, .0240)], (0, 0, 0), "c_log", 40, caps=False,
           uv_all=lambda c: (c.x * 1.3 + .31, (c.z + .35 * c.y) * 1.3 + .22), colour=lambda c: mix("#a06c3c", "#d2a06a", .5 + .5 * smooth((c.y - .010) / .07) - .25 * (c.y > .083)))
for j, (x, y, z) in enumerate(((-.05, .062, .025), (.052, .064, .022), (0, .062, -.055), (.0, .112, .0))):
    n_ = "clementine" + (f"_{j + 1}" if j else "")
    words = dict(edible=dict(stages=[n_ + "_half", n_ + "_peel"], returns=40, name="Clementine", crumbs="drops")) if j else {}
    c_ = bowl if not j else r.part(n_, tuple(BO + V((x, y, z))), loose=True, smooth_angle=70, **words)
    o = V((x, y, z)) if not j else V()
    clementine(c_, o)
    if j:
        h1 = r.part(n_ + "_half", tuple(BO + V((x, y, z))), loose=True, smooth_angle=60)
        quarters(h1, .80)
        for a in range(5):
            segment(h1, 40 * a + 25 * j)
        h2 = r.part(n_ + "_peel", tuple(BO + V((x, y, z))), loose=True, smooth_angle=60)
        quarters(h2, .36)
r.spot("touch", tuple(L2M @ V((.94, yy + .06, .36))), tags=["Hand"], sounds=["plate_0", "metal_1"], volume=.3, radius=.12)

# Something on the front wall, which is a long one. The bolt has its own stretch of it, by the door.
weave = r.part("wall_blanket", (-2.62, 2.12, .185), loose=True, lm=0, smooth_angle=80, burn=dict(takes=12, returns=240))
timber(weave, (-.66, 0, 0), (.66, 0, 0), .020, "c_log", "#e6bf8c", seg=9, nu=3, seed=4, caps=("#f4e2c4", "#f4e2c4"))
weave.sheet(lambda u, v: V((lerp(.56, -.56, u) * 1.0, .024 - 1.20 * v, .024 + .012 * math.sin(u * 19) * v + .008 * noise.noise(V((u * 4, v * 4, 2))))), 14, 8, "c_knit")
for k in range(26):
    x = lerp(-.55, .55, k / 25)
    weave.tube([(x, -1.172, .024 + .012 * math.sin((.5 - x / 1.12) * 19)), (x + .005 * sin(k * 90), -1.245, .026)], .0055, "c_wool", seg=4, colour="#e6d3ae")
weave.tube([(-.60, .018, 0), (0, .20, -.03), (.60, .018, 0)], .0035, "linen", seg=5)
timber(galley, (-2.62, 2.318, .06), (-2.62, 2.325, .185), .012, "c_log", "#e8c594", seg=8, nu=1, caps=(False, "#f4e2c4"))
# Skis, and the sledge that is too good to use.
ski = r.part("skis", solid=True, lm=0, smooth_angle=60, touch=dict(sounds=["wood_2", "wood_3"], volume=.45))
for k, (x, a, tint) in enumerate(((2.72, 3, "#d9a464"), (2.90, -4, "#d9a464"))):
    m = place((x, .0, .50), (-9.5, 0, a))
    path = [V((0, y, z)) for y, z in ((.0, 0), (.5, .010), (1.0, .018), (1.5, .010), (1.72, .0), (1.84, .018), (1.93, .065), (1.965, .10))]
    line, wide = through(path, [.036, .034, .031, .035, .038, .036, .024, .008], 2)
    into(ski, m, lambda p: p.loft([[q + V((sx * w, 0, sz * .006 * (1.4 if .7 < q.y < 1.2 else 1))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, w in zip(line, wide)], "c_log", soft=False, colour=tint, uv_all=lambda c: (c.y, c.x)))
    into(ski, m, lambda p: (p.box((.062, .20, .022), (0, .93, .034), "leather", bevel=.006), p.tube([(-.040, .98, .024), (-.034, .99, .075), (.034, .99, .075), (.040, .98, .024)], .008, "leather", seg=7, _smooth=True)))
for x, a in ((2.50, 6), (3.10, -5)):
    m = place((x, .0, .46), (-9, 0, a))
    into(ski, m, lambda p: (p.tube([(0, 0, 0), (0, 1.28, 0)], .0085, "c_log", seg=8, colour="#caa06c"), p.tube([(0, 1.14, 0), (0, 1.285, 0)], .013, "leather", seg=9, ends="round"),
                            p.tube([(sin(b) * .062, .11, cos(b) * .062) for b in range(0, 361, 30)], .0045, "c_grey", seg=6, _smooth=True, colour="#b98a58"), [p.tube([(0, .125, 0), (sin(b) * .062, .11, cos(b) * .062)], .0028, "leather", seg=4) for b in range(0, 360, 90)],
                            p.tube([(.005, 1.24, .01), (.045, 1.12, .03), (0, 1.02, .035), (-.045, 1.12, .03), (-.005, 1.24, .01)], .0035, "leather", seg=5, _smooth=True)))


def sledge(p, m, tint="#c98a50", red_="#9c2f2c"):
    """Its runners along z, 1.02 long, standing on y = 0."""
    def make(q):
        for sx in (-1, 1):
            run = [(sx * .19, .018, -.50), (sx * .19, .012, -.2), (sx * .19, .012, .25), (sx * .19, .05, .42), (sx * .19, .15, .52), (sx * .19, .23, .50)]
            q.tube(run, .016, "c_grey", seg=8, _smooth=True, colour=red_)
            for z in (-.36, 0, .30):
                q.tube([(sx * .19, .02, z), (sx * .165, .185, z)], .013, "c_grey", seg=7, colour=tint)
            q.box((.030, .022, .92), (sx * .165, .186, -.03), "c_grey", bevel=.004, colour=red_)
        for z in (-.36, 0, .30):
            q.box((.35, .020, .034), (0, .190, z), "c_grey", bevel=.004, colour=tint)
        for k_ in range(5):
            q.box((.068, .014, .98), (-.156 + .078 * k_, .206, -.02), "c_grey", (.4 * (k_ % 2), 0, 0), bevel=.005, colour=mix(tint, "#e6c196", .25 * (k_ % 3)), spin_uv=1)
        q.tube([(-.19, .22, .505), (.19, .22, .505)], .014, "c_grey", seg=8, colour=tint)
        q.tube([(-.17, .215, .50), (-.12, .10, .62), (0, .03, .70), (.12, .10, .62), (.17, .215, .50)], .006, "linen", seg=6, _smooth=True)
    into(p, m, make)


old = r.part("old_sledge", loose=True, lm=0, smooth_angle=60, touch=dict(sounds=["wood_0", "metal_3"], volume=.4))
sledge(old, RM @ place((2.95, 1.42, .335), (-90, 0, 0)))
for s in (2.76, 3.14):
    into(old, RM, lambda p: p.tube([(s, 1.10, .06), (s, 1.10, .19), (s, 1.135, .20)], .008, "c_iron", seg=7, colour="#3a3837"))

# Knitting, down by the settle, where it was dropped.
KN = sp(-SW / 2 - .30, 0, .02)
kb = r.part("knitting", tuple(KN), loose=True, lm=0, smooth_angle=70, touch=dict(sounds=["wicker_0", "wicker_1"], volume=.45))
kb.lathe([(.12, 0), (.14, .008), (.165, .12), (.172, .19), (.164, .195), (.152, .12), (.125, .02), (0, .018)], (0, 0, 0), "c_wicker", 26)
rim_of(kb, V(), .168, .168, .192, .0115, 26)
for j, (x, y, z, c_) in enumerate(((-.05, .15, .04, "#a8433c"), (.06, .15, .02, "#e6d3ae"), (0, .15, -.07, "#c98f4a"), (.0, .21, .0, "#3f6b5c"))):
    kb.ball(.066, (x, y, z), "c_wool", seg=14, rough=.03, colour=c_)
for a in (20, -35):
    kb.tube([(.0, .15, .0), (sin(a) * .13, .42, .06)], .0036, "c_log", seg=7, colour="#e6c9a0")
    kb.ball(.008, (sin(a) * .13, .422, .06), "c_enamel", seg=8, colour="#9c2f2c")
thrown(kb, place((.13, 0, .05), (0, 60, 0)), [(.17, -.06), (.215, .0), (.205, .05), (.12, .085), (.02, .10), (.006, .20)], .17, "c_knit", 5, wave=.008, seed=2, thick=.008)

# Two lanterns, from the beams.
for k, (x, y, z) in enumerate(((1.35, 2.505, 2.80), (-1.75, 2.53, 5.92))):
    storm("hanging_lantern" + ("_2" if k else ""), (x, y, z), 40 * k, .14, swing=dict(stiffness=14, damping=.7, push=10, limit=22, sounds=["metal_1"], volume=.25, size=[.2, .4, .2], at_local=[0, -.3, 0]),
          lamp=dict(bulb="c_lamp", notap=True, light=dict(colour="#ffcf96", power=2.0, reach=5, bulb=.06, at=[0, -.30, 0])))
f.home_mat(r, (0, 0, 1.72), 0, "velvet_red", "c_wool", "brass_line")

# -- the map ---------------------------------------------------------------------------------------------------------------------------------
# A tree holds up three slices of another, and on each is one floor of the building, whittled: every room is a small pen with a
# lantern in it. The real floors lie flat; these lean towards whoever is looking, each by as much as it takes for all three to be
# seen from the same slant, and for none to hide the next. Doors are where Commons.py has them, and it is turned the way it stands.
KP, KY_ = V((2.42, 0, 2.52)), -135
KB = place((0, 0, 0), (0, KY_, 0))
kiosk_words = dict(marks={})
kiosk = r.part("kiosk", tuple(KP), solid=True, lm=1.2, smooth_angle=50, whereabouts=kiosk_words)
K = .0205                               # a metre of the building
ON = lambda x, z: ((x + z) * .70711 * K, (z - x) * .70711 * K)       # its plan, on a slice
LOWER = ((-5.20, -15.10), (-7.91, -7.91), (-15.10, -5.20), (15.10, -5.20), (7.91, -7.91), (5.20, -15.10), (5.20, 15.10), (7.91, 7.91), (15.10, 5.20), (-15.10, 5.20), (-7.91, 7.91), (-5.20, 15.10))
GALLERY = ((-4.40, -14.70), (-7.11, -7.11), (-14.70, -4.40), (14.70, -4.40), (7.11, -7.11), (4.40, -14.70), (4.40, 14.70), (7.11, 7.11), (14.70, 4.40), (-14.70, 4.40), (-7.11, 7.11), (-4.40, 14.70))
WAYS = (-90, 225, 180, 180, 135, 90, 90, 45, 0, 0, -45, -90)
TRAYS = {"G": (.62, .22, 10), "L1": (1.15, .02, 24), "L2": (1.72, -.12, 40)}
SLICE, THICK = .478, .036
word = lambda i: ((i % 8) / 8 + .012, 1 - (i // 8 + 1) / 8 + .012, (i % 8 + 1) / 8 - .012, 1 - (i // 8) / 8 - .012)

into(kiosk, KB, lambda p: (
    timber(p, (0, 0, -.50), (.01, 2.36, -.505), .092, "bark", "#c2ad96", seg=16, nu=9, seed=21, r1=.070, rough=.10, caps=(False, "#e8d2b0")),
    [timber(p, (sin(a) * .04, .20, -.50 + cos(a) * .04), (sin(a) * .36, .015, -.50 + cos(a) * .30), .062, "bark", "#b8a28a", seg=9, nu=3, seed=30 + a, r1=.030, rough=.12) for a in (-100, -38, 24, 85, 150, 205)],
    [timber(p, (sx * .02, y - drop, -.47), place((0, y, z), (lean, 0, 0)) @ V((sx * .17, -THICK - .014, -.10)), .040, "bark", "#c2ad96", seg=9, nu=3, seed=40 + int(y * 9) + sx, r1=.026, rough=.10) for (y, z, lean), drop in zip(TRAYS.values(), (.16, .24, .30)) for sx in (-1, 1)]))


def pen(p, x, z, yaw, w, floor_, rail, d=None, h=.017, t=.0045):
    """A room with no lid."""
    d = d or w
    m = place((x, 0, z), (0, yaw, 0))
    sq = lambda k, y: [V((sx * (w / 2 - k), y, sz * (d / 2 - k))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pts = [*sq(0, .001), *sq(0, h), *sq(t, h), *sq(t, .0045)]
    side = lambda a, b: [(a + j, a + (j + 1) % 4, b + (j + 1) % 4, b + j) for j in range(4)]
    into(p, m, lambda q: (q.mesh(pts, [*side(0, 4), *side(4, 8), *side(8, 12), (0, 1, 2, 3)], "c_log", colour=rail),
                          q.mesh([V((c.x, .0045, c.z)) for c in sq(t, 0)], [(0, 3, 2, 1)], "paint", closed=False, colour=floor_)))


def lamp_at(p, x, z):
    """The lantern of a room where nobody is."""
    p.lathe([(.0125, .0045), (.0125, .0085), (.0085, .0095)], (x, 0, z), "c_iron", 7, caps=False, colour="#2c2b2a")
    p.lathe([(.0082, .0090), (.0092, .019), (.0082, .0290)], (x, 0, z), "c_enamel", 7, caps=False, colour="#56636a")
    p.lathe([(.0130, .0285), (.0125, .0315), (.0060, .0385), (.0028, .0440), (0, .0445)], (x, 0, z), "c_iron", 7, caps=False, colour="#2c2b2a")


def mark(name, T, x, z, w, d, yaw, lx, lz):
    """And of one where somebody is: the same lantern lit, and its light on the floor."""
    at = T @ V((lx, .019, lz))
    n_ = "mark_" + name.replace("-", "_")
    p = r.part(n_, tuple(at), loose=True, lm=0, smooth_angle=80)
    into(p, Matrix.Translation(-at) @ T, lambda q: (
        q.lathe([(.0096, .0096), (.0112, .019), (.0096, .0284)], (lx, 0, lz), "c_mark", 9, caps=False),
        into(q, place((x, 0, z), (0, yaw, 0)), lambda s: s.mesh([(sx * (w / 2 - .0052), .0078, sz * (d / 2 - .0052)) for sx, sz in ((-1, -1), (-1, 1), (1, 1), (1, -1))], [(0, 1, 2, 3)], "c_mark", closed=False, colour="#e0c08c"))))
    kiosk_words["marks"][name] = n_


def plaque(p, x, z, i, w=.040, lean=-28, y=.0045):
    m = place((x, y, z), (lean, 0, 0))
    into(p, m, lambda q: (q.box((w, w * .92, .005), (0, w * .46, 0), "c_enamel", bevel=0, colour="#c9a468" if i > 11 else "#7b5a3c"),
                          q.card(w - .004, w * .92 - .004, (0, w * .46, .0056), "c_words", uv_box=word(i))))


FLOORS = {"L1": ("#7fa99b", "#e7cfa4"), "L2": ("#b98a9a", "#e7cfa4")}
for level_, (ty, tz, lean) in TRAYS.items():
    T_ = KB @ place((0, ty, tz), (lean, 0, 0))
    TW = Matrix.Translation(KP) @ T_
    rimmed = [(SLICE * (1 + .018 * sin(a * 3 + ty * 300) + .010 * sin(a * 7)) * sin(a), SLICE * (1 + .018 * sin(a * 3 + ty * 300) + .010 * sin(a * 7)) * cos(a)) for a in range(0, 360, 9)]

    def slab_of(p):
        p.prism(rimmed, THICK, (0, -THICK, 0), "c_end", uv_all=lambda c: (.5 + c.x * .90, .5 + c.z * .90), colour="#f3e0c2")
        belt = ((.998, .001), (1.030, THICK * .4), (.99, THICK + .002))

        def bark_(u, v):
            (x, z), (k, down) = rimmed[round(u * 40) % 40], belt[round(v * 2)]
            return V((x * k, -down, z * k))
        p.sheet(bark_, 40, 2, "bark", colour="#a38d76")
    into(kiosk, T_, slab_of)
    w_ = 4.4 if level_ == "L2" else 5.2
    ends_ = {a: 21.4 for a in range(4)}
    if level_ == "G":
        ends_[3] = 17.4                 # room for the beach, which is behind a painting at that end
    q_ = []
    for a in range(4):                  # +z, +x, -z, -x: the end of each arm, and the slanted wall on the way to the next
        fx, fz = ((0, 1), (1, 0), (0, -1), (-1, 0))[a]
        sx, sz = fz, -fx
        far_, near_ = ends_[a], 15.82 - w_ if level_ != "L2" else 14.22 - w_
        q_ += [(fx * far_ - sx * w_, fz * far_ - sz * w_), (fx * far_ + sx * w_, fz * far_ + sz * w_), (fx * near_ + sx * w_, fz * near_ + sz * w_)]
        gx, gz = ((1, 0), (0, -1), (-1, 0), (0, 1))[a]
        q_ += [(gx * near_ + fx * w_, gz * near_ + fz * w_)]
    into(kiosk, T_, lambda p: p.prism([ON(x, z) for x, z in q_], .0055, (0, -.001, 0), "paint", colour="#d9c7a0", bevel=.001))
    eight = lambda rad: [ON(rad * sin(a), rad * cos(a)) for a in range(22, 382, 45)]
    if level_ != "G":                   # where the hall goes on down, and a rail round it
        into(kiosk, T_, lambda p: (p.prism(eight(4.6), .0035, (0, .0045, 0), "c_iron", colour="#2b2622"),
                                   p.tube([(x, .016, z) for x, z in [*eight(4.9), eight(4.9)[0]]], .0022, "brass_dull", seg=6),
                                   [p.tube([(x, .004, z), (x, .016, z)], .0018, "brass_dull", seg=5) for x, z in eight(4.9)]))
    # The great tree goes up through all of them.
    G_ = "#5c9a76"
    if level_ != "L2":
        skirts = ((.012, .070, .052), (.036, .060, .044), (.060, .050, .040)) if level_ == "G" else ((.006, .040, .040), (.030, .030, .036), (.052, .021, .036))
        for y, rad, tall in skirts:
            into(kiosk, T_, lambda p: (p.lathe([(rad * .5, y + .010), (rad * 1.04, y), (rad * .55, y + tall * .42)], (0, 0, 0), "c_wool", 14, caps=False, wobble=.10, colour=G_),
                                       p.lathe([(rad * .74, y + tall * .26), (rad * .30, y + tall * .82), (0, y + tall)], (0, 0, 0), "c_snow", 14, caps=False, wobble=.10)))
        into(kiosk, T_, lambda p: p.cyl(.011, .02, (0, .001, 0), "bark", seg=9))
    else:
        into(kiosk, T_, lambda p: (p.lathe([(.013, .008), (.005, .024), (0, .036)], (0, 0, 0), "c_snow", 10, caps=False), p.ball(.0065, (0, .038, 0), "brass", seg=10)))
    # The lift at one end, stairs at two.
    into(kiosk, T_ @ place((ON(19.9, 0)[0], .0045, ON(19.9, 0)[1]), (0, 135, 0)), lambda p: (p.box((.052, .034, .030), (0, .017, 0), "c_log", bevel=.002, colour="#8d6a48"), p.box((.030, .026, .004), (0, .014, -.0165), "brass", bevel=.001)))
    for s in (-1, 1):
        for j in range(5):
            x, z = ON(0, s * (18.4 + .62 * j))
            h_ = .004 + .0036 * j
            into(kiosk, T_ @ place((x, .0045, z), (0, 45, 0)), lambda p: p.box((.082, h_, .0126), (0, h_ / 2, 0), "c_log", bevel=0, colour="#c79f6e"))
    # A letter on the edge of each, and the lantern of the floor itself.
    into(kiosk, T_, lambda p: plaque(p, 0, SLICE - .052, {"G": 12, "L1": 13, "L2": 14}[level_], .066, -24, 0))
    hx, hz = ON(0, 13.2)
    into(kiosk, T_, lambda p: (lamp_at(p, hx, hz), p.lathe([(.034, .0045), (.034, .0065), (.030, .0072), (0, .0072)][:3], (hx, 0, hz), "brass_dull", 20, caps=False)))
    at = TW @ V((hx, .019, hz))
    p = r.part("mark_" + level_, tuple(at), loose=True, lm=0, smooth_angle=80)
    into(p, Matrix.Translation(-at) @ TW, lambda q: (q.lathe([(.0096, .0096), (.0112, .019), (.0096, .0284)], (hx, 0, hz), "c_mark", 9, caps=False), q.lathe([(.0295, .0085), (0, .0085)], (hx, 0, hz), "c_mark", 18, caps=False, colour="#e0c08c")))
    kiosk_words["marks"][level_] = "mark_" + level_
    if level_ == "G":
        continue
    for i, ((dx, dz), way) in enumerate(zip(GALLERY if level_ == "L2" else LOWER, WAYS)):
        slant = way % 90 != 0
        out = 2.62 if slant else 2.56
        cx, cz = dx + sin(way) * out, dz + cos(way) * out
        if not slant:                   # a little along, clear of the room in the corner
            cx, cz = (cx, cz + math.copysign(1.0, cz)) if abs(dz) > abs(dx) else (cx + math.copysign(1.0, cx), cz)
        x, z = ON(cx, cz)
        name, here = f"{level_}-{i + 1:02d}", level_ == "L2" and i == 5
        w = .104
        into(kiosk, T_, lambda p: pen(p, x, z, way + 45, w, "#f1f5fb" if here else FLOORS[level_][0], "#c2302c" if here else FLOORS[level_][1], h=.021 if here else .017))
        lx, lz = (x, z - .034) if not slant else (x + .026, z - .026)
        into(kiosk, T_, lambda p: (lamp_at(p, lx, lz), plaque(p, x, z + (.028 if not slant else .036), i, .045)))
        mark(name, TW, x, z, w, w, way + 45, lx, lz)
        if here:                        # this very cottage, and a flag on it
            def tiny(p):
                b = V((x - .030, .0045, z - .006))
                m = place(tuple(b), (0, 45, 0))
                into(p, m, lambda q: (q.plate([(-.013, 0), (.013, 0), (.013, .013), (0, .022), (-.013, .013)], .026, (0, 0, -.013), "c_log", colour="#c98d52"),
                                      [q.box((.0215, .0035, .032), (s * .0085, .0195, 0), "c_snow", (0, 0, -s * 36), bevel=.001) for s in (-1, 1)]))
                p.tube([(x + .012, .004, z - .050), (x + .012, .118, z - .050)], .0024, "brass", seg=8)
                p.ball(.0052, (x + .012, .120, z - .050), "brass", seg=10)
                into(p, place((x + .013, .096, z - .050), (-14, 0, 0)), lambda q: (q.box((.148, .038, .0035), (-.0755, 0, 0), "c_enamel", bevel=.001, colour="#a82826"), q.card(.146, .036, (-.0755, 0, .0050), "c_words", uv_box=(.012, .637, .488, .738))))
            into(kiosk, T_, tiny)
# The two rooms with no door. One is a beach, behind the painting at the west end of the hall; the other is in the walls.
T_ = KB @ place((0, TRAYS["G"][0], TRAYS["G"][1]), (TRAYS["G"][2], 0, 0))
TW = Matrix.Translation(KP) @ T_
bx_, bz_ = ON(-20.1, 0)
into(kiosk, T_, lambda p: (pen(p, bx_, bz_, -45, .100, "#e8cf95", "#d9b25c", d=.094), lamp_at(p, *ON(-19.0, 1.1))))
into(kiosk, T_ @ place((bx_, 0, bz_), (0, -45, 0)), lambda p: (
    p.mesh([(-.0452, .0112, .014), (.0452, .0112, .006), (.0452, .0112, .0422), (-.0452, .0112, .0422)], [(0, 3, 2, 1)], "c_enamel", closed=False, colour="#3f9fb4"),
    p.tube([(-.0452 + .0113 * k, .0118, .014 - .001 * k + .0022 * (k % 2)) for k in range(9)], .0016, "c_snow", seg=5, _smooth=True),
    p.tube([(-.026, .0045, -.018), (-.024, .036, -.016)], .0012, "white", seg=6), p.lathe([(.0165, .031), (.009, .0365), (0, .0385)], (-.0245, 0, -.016), "c_check", 10, caps=False),
    # The frame that it is seen through from the hall.
    [p.box((.0055, .060, .008), (s * .047, .031, -.0525), "brass", bevel=.001) for s in (-1, 1)], [p.box((.0995, .0055, .008), (0, y, -.0525), "brass", bevel=.001) for y in (.0035, .060)]))
mark("BigWalk", TW, bx_, bz_, .100, .094, -45, *ON(-19.0, 1.1))
mx, mz = 0, .286
into(kiosk, T_, lambda p: (pen(p, mx, mz, 0, .092, "#cdb9a2", "#e7cfa4", d=.072), lamp_at(p, mx + .024, mz + .004)))
hole_ = lambda s, y0=0: [(-.0095 * s, y0), (.0095 * s, y0), *[(.0095 * s * cos(a), .013 * s + .0095 * s * sin(a)) for a in range(0, 181, 20)]]
into(kiosk, T_ @ place((mx, .0045, mz - .031), (0, 0, 0)), lambda p: (p.box((.092, .040, .010), (0, .020, 0), "c_log", bevel=.0015, colour="#e7cfa4"), p.box((.092, .008, .003), (0, .004, .0066), "c_log", bevel=0, colour="#8d6a48"),
                                                              p.plate(hole_(1.25), .0035, (0, .0005, .0050), "c_log", colour="#a97a4a"), p.plate(hole_(1), .0010, (0, .001, .0118), "ink")))
bunny(kiosk, tuple(T_ @ V((mx - .026, .0045, mz + .004))), KY_ + 20, .017, "#8d8378", plush="c_wool", seg=8)
mark("MouseHole", TW, mx, mz, .092, .072, 0, mx + .024, mz + .004)
# And one that is in a letterbox, on the wall where those are: a brass one, with a slot.
qx, qz = ON(-17.6, 7.2)
into(kiosk, T_, lambda p: (pen(p, qx, qz, 45, .058, "#d8b888", "#c9a468", h=.013), lamp_at(p, qx + .010, qz - .008)))
into(kiosk, T_ @ place((qx, .0045, qz), (0, 45, 0)), lambda p: (p.box((.054, .042, .008), (0, .021, .0240), "brass_dull", bevel=.0015), p.box((.032, .005, .0100), (0, .031, .0240), "ink", bevel=0)))
mark("Letterbox", TW, qx, qz, .058, .058, 45, qx + .010, qz - .008)
# What it is, on a board over it, under a shingle and a bit of a ridge.
into(kiosk, KB @ place((0, 2.225, -.40), (9, 0, 0)), lambda p: (
    p.box((.86, .272, .026), (0, 0, 0), "c_grey", bevel=.006, colour="#a5835c"), p.card(.80, .225, (0, 0, .0165), "c_words", uv_box=(0, 1 - 736 / 1024, 1, 1 - 448 / 1024)),
    [p.box((.88, .016, .095), (0, .158 - .030 * j, -.018 + .040 * j), "c_grey", (24, 0, 0), bevel=.004, colour=mix("#8f7354", "#b99871", j / 2)) for j in range(3)],
    [p.box((.030, .30, .045), (s * .36, 0, -.034), "c_grey", bevel=.006, colour="#8f7354") for s in (-1, 1)], hewn(p, (-.38, -.02, -.075), (.38, -.02, -.075), .05, .06, "c_grey", "#8f7354", n=2, rough=.003)))

# -- out in it ----------------------------------------------------------------------------------------------------------------------------------
CZ, BACK = .155, .222                   # clear of the outside of the gable, and behind the face of the chimney indoors
smoke_at = H @ V((0, 0, CZ))
stack = r.part("chimney", solid=True, lm=.4, smooth_angle=50)
CB, CT = roof(smoke_at.x, smoke_at.z) - .36, 5.72
into(stack, H @ Matrix.Translation((0, 0, CZ)), lambda p: p.box((1.0 + 2 * BED, CT - CB, 2 * (BACK + BED)), (0, (CT + CB) / 2, 0), "c_mortar", bevel=0, colour="#cfc8bc"))
for a, w, d in ((0, 1.0, BACK), (90, 2 * BACK, .50), (180, 1.0, BACK), (270, 2 * BACK, .50)):
    masonry(stack, H @ Matrix.Translation((0, 0, CZ)) @ Matrix.Rotation(math.radians(a), 4, "Y") @ Matrix.Translation((0, 0, d)), CB + (.0 if a != 180 else .1), CT, lambda lo, hi: [(-w / 2 - .03, w / 2 + .03)], "c_stone", rng, rows=(.22, .33), wide=(.28, .50), n=7, **FACES)
into(stack, H @ Matrix.Translation((0, CT, CZ)), lambda p: (p.box((1.22, .075, .72), (0, .036, 0), "c_stone", bevel=.02, colour="#a39a8d"), p.lathe([(.15, .07), (.165, .09), (.135, .12), (.125, .36), (.150, .38), (.150, .41), (.115, .41), (.105, .30), (0, .28)], (-.12, 0, 0), "c_enamel", 20, caps=False, colour=lambda c: "#3a2a22" if c.y > CT + .40 else "#a4603f")))
stack.sheet(lambda u, v: H @ V((lerp(-.58, .58, u), CT + .058 + .10 * (1 - (2 * u - 1) ** 6) * (1 - (2 * v - 1) ** 6) * (1 + .3 * noise.noise(V((u * 3, v * 3, 1)))), CZ + lerp(-.33, .33, v))), 10, 6, "c_snow")
r.spot("bits", tuple(H @ V((-.12, CT + .75, CZ))), of="smoke", size=[.15, .3, .15], rate=3, colour="#8fa3b8")

ice = r.part("icicles", loose=True, lm=0, smooth_angle=80)
for k in range(60):
    if k < 40:                          # along the eave you see from the yard, and up the gable
        z = lerp(9.72, 5.4, (k % 20) / 20 + rng.uniform(-.015, .015))
        x = XL - .02 if k < 20 else XR + .02
        top = V((x, roof(x, z) - .068, z))
    else:
        x = rng.uniform(XL + .1, XR - .1)
        top = V((x, roof(x, Z1) - .076, Z1 + .024))
    long = rng.uniform(.08, .34) * (1 if k < 40 else .62)
    ice.lathe([(0, -long), (.006, -long * .72), (.013, -long * .30), (.021, 0)], tuple(top), "c_icicle", 5, caps=False, wobble=.25)

# The wood that is left, against the wall where the eave keeps it dry.
pile = r.part("woodpile", solid=True, lm=0, smooth_angle=55, touch=dict(sounds=["wood_0", "wood_1"], volume=.5))
for row in range(5):
    for k in range(9 - row % 2):
        rad = rng.uniform(.079, .087)
        s, y = 6.02 + .165 * k + .082 * (row % 2), -.26 + row * .142
        into(pile, BM, lambda p: timber(p, (s, y, -.27), (s + rng.uniform(-.01, .01), y + rng.uniform(-.008, .008), -.68 + rng.uniform(-.04, .04)), rad, "bark", "#a8968a", seg=9, nu=1, seed=row * 9 + k, caps=(False, mix("#fff0d4", "#d2b48c", rng.random())), rough=.10))
snow_on(pile, BM, 5.93, 7.42, .395, -.47, .50, .10, 16, 3)

# Who lives here.
SN = on(4.15, 13.7)
SNY = math.degrees(math.atan2(-1.6 - SN.x, 12.0 - SN.z))
man = r.part("snowman", tuple(SN), (0, SNY, 0), solid=True, lm=.5, smooth_angle=75, touch=dict(sounds=["thud_0", "thud_1"], volume=.3))
BALLS = ((.30, .43, .86), (.88, .315, .90), (1.34, .215, .95))


def rolled(d, k):
    """Rolled, so that each has its flats and its lumps. d: which way from its middle."""
    y, rad, sq = BALLS[k]
    f_ = 1 + .075 * noise.noise(d * 1.5 + V((y * 9, 0, 0))) + .030 * noise.noise(d * 4.5 + V((0, y * 9, 0))) + .012 * noise.noise(d * 11)
    return V((d.x * rad * f_, y + d.y * rad * sq * f_, .01 + d.z * rad * f_))


for k in range(3):
    man.sheet(lambda v, u, k=k: rolled(V((cos(360 * u) * sin(180 * v), -cos(180 * v), -sin(360 * u) * sin(180 * v))), k), (15, 13, 11)[k], (32, 28, 24)[k], "c_snow", soft_to=180)
# Packed by hand where one sits on another.
man.lathe([(.280, .560), (.266, .600), (.240, .640), (.236, .676), (.244, .715)], (0, 0, .01), "c_snow", 26, caps=False, wobble=.05)
for ball_, x, y, big in ((2, -.075, 1.40, .022), (2, .078, 1.405, .022), *[(1, .012 * k, 1.03 - .125 * k, .022) for k in range(3)], *[(2, .028 * k, 1.268 + .006 * k * k, .011) for k in range(-2, 3)]):
    b = BALLS[ball_]
    d = V((x / b[1], (y - b[0]) / (b[1] * b[2]), 0))
    man.ball(big, tuple(rolled(V((d.x, d.y, math.sqrt(1 - d.x ** 2 - d.y ** 2))), ball_)), "ink", seg=10, rough=.10)
man.tube([(0, 1.345, .19), (.006, 1.340, .30), (.0, 1.325, .41)], [.030, .021, .004], "c_enamel", seg=10, _smooth=True, colour="#dd7a2a", ends="round")
twig = random.Random(5)
for sx, tip in ((-1, (.80, 1.22, .16)), (1, (.74, 1.02, .30))):         # two sticks of birch, with what grew on them
    a, b = V((sx * .20, .93, .02)), V((sx * tip[0], tip[1], tip[2]))
    limb = [a.lerp(b, q) + V((0, -.045 * math.sin(math.pi * q) + twig.uniform(-.022, .022) * (0 < k < 5), twig.uniform(-.02, .02) * (0 < k < 5))) for k, q in enumerate((0, .2, .42, .62, .82, 1))]
    man.tube(limb, [.019, .017, .0155, .012, .009, .005], "bark", seg=7, _smooth=True, colour="#8b7362")
    for k, long, up_ in ((2, .13, .8), (3, .20, .55), (3, .16, -.45), (4, .13, .75), (4, .12, -.35)):
        way = (limb[k + 1] - limb[k]).normalized()
        out = (way + V((0, up_, twig.uniform(-.4, .5)))).normalized()
        man.tube([limb[k], limb[k] + out * long * .5, limb[k] + (out + way * .25) * long], [.008, .0065, .003], "bark", seg=5, _smooth=True, colour="#8b7362")
man.lathe([(.265, 1.515), (.270, 1.525), (.175, 1.535), (.168, 1.55), (.178, 1.76), (.160, 1.775), (0, 1.78)], (0, 0, -.012), "c_wool", 26, (-6, 0, 4), colour="#2c2a30")
man.lathe([(.171, 1.552), (.174, 1.556), (.1755, 1.598), (.171, 1.602)], (0, 0, -.012), "c_check", 26, (-6, 0, 4), caps=False)


def wound(u, v):
    """A long scarf, once round and lapped over where it began."""
    a, b = 6 + 398 * v, 360 * u
    over = smooth((a - 300) / 90)
    rad = .204 + .022 * over + .006 * math.sin(a * .11) + (.021 + .004 * math.sin(b * .0524 + a * .05)) * cos(b)
    return V((sin(a) * rad, 1.138 + .018 * cos(a * 2) + .016 * over + (.047 - .008 * math.sin(a * .043)) * sin(b), .005 + cos(a) * rad))


man.sheet(wound, 9, 25, "c_knit", uv_scale=(1, 3.2))
man.ball(.050, (.072, 1.122, .236), "c_knit", (.95, 1.05, .62), seg=12, rot=(8, 16, 24), rough=.10)
thrown(man, place((.045, 0, .004), (0, 6, 0)), [(1.13, .240), (1.09, .292), (.98, .326), (.90, .338), (.845, .334)], .10, "c_knit", 4, wave=.007, seed=8, fringe="#d9c7a2")
thrown(man, place((.09, 0, 0), (0, 14, 0)), [(1.145, .225), (1.10, .285), (.95, .325), (.80, .335), (.70, .332)], .11, "c_knit", 4, wave=.006, seed=3, fringe="#d9c7a2")



def packed(p, at, rad, nu, nv, seed):
    """Snow, pressed between two mittens: nearly round, with the flats that the hands left."""
    def skin(u, v):
        d = V((sin(-360 * u) * sin(180 * v), -cos(180 * v), cos(-360 * u) * sin(180 * v)))
        dent = sum(.10 * max(0, d.dot(way) - .72) for way in (V((.6, .5, .62)), V((-.75, .25, .61)), V((.1, -.6, -.79)), V((-.2, .93, -.3)))) if nv > 7 else 0
        return V(at) + d * rad * (1.01 + .045 * noise.noise(d * 1.6 + V((seed, 0, 0))) + .022 * noise.noise(d * 5 + V((0, seed, 0))) - dent)
    p.sheet(skin, nu, nv, "c_snow", soft_to=180)


# Ammunition.
BL_ = on(5.75, 12.3)
heap_ = r.part("snowball_heap", tuple(BL_), solid=True, lm=0, smooth_angle=80)
for y, n_, rad in ((.055, 7, .15), (.055, 1, 0), (.150, 4, .085), (.232, 1, 0)):
    for k in range(n_):
        packed(heap_, (sin(360 * k / n_ + y * 300) * rad, y, cos(360 * k / n_ + y * 300) * rad), .066 * rng.uniform(.93, 1.05), 10, 6, y * 40 + k)
for k in range(5):
    a, d = 40 + 62 * k, .30 + .04 * (k % 2)
    q = on(BL_.x + sin(a) * d, BL_.z + cos(a) * d, .052)
    packed(r.part("snowball" + (f"_{k + 1}" if k else ""), tuple(q), loose=True, lm=0, smooth_angle=80, grab=dict(name="Snowball", mass=.2, home_after=20, tags_out=["Cold", "Freezer"], radius=.08, sounds=["Cottage/snow_0", "Cottage/snow_2"], volume=.6),
           touch=dict(sounds=["Cottage/snow_1", "Cottage/snow_3"], volume=.5, burst="snow", count=9, cooldown=.4)), (0, 0, 0), .062, 16, 9, k * 7.3)

# Ice lanterns: a bucket of water left out overnight, tipped out before it froze to the middle.
for k, (x, z) in enumerate(((3.55, 11.2), (.55, 13.55), (-1.05, 18.6))):
    q = on(x, z, .0)
    n_ = "ice_lantern" + (f"_{k + 1}" if k else "")
    icy = lambda c: mix("#8fd0e4", "#f3fbff", max(0, min(1, .5 + .8 * noise.noise(c * 14))))
    p = r.part(n_, tuple(q), loose=True, solid=True, lm=0, smooth_angle=70, shatter=dict(of="ice", broken=n_ + "_bits", mends=300, count=30, blow=2.6))
    p.lathe([(.105, 0), (.118, .012), (.140, .27), (.137, .285), (.112, .288), (.106, .275), (.088, .05), (0, .045)], (0, 0, 0), "c_icicle", 22, wobble=.05)
    p.lathe([(.110, .001), (.122, .014), (.128, .075), (.108, .078)], (0, 0, 0), "c_ice", 22, caps=False, colour=icy)
    b = r.part(n_ + "_bits", tuple(q), loose=True, lm=0)
    for j in range(9):
        a, d = j * 40 + rng.uniform(-10, 10), rng.uniform(.05, .20)
        b.rock(rng.uniform(.03, .055), (sin(a) * d, .012, cos(a) * d), "c_ice", (1, .5, .8), .5, 1, colour="#c8e8f2")
    f.candle(stoop, tuple(q + UP * .046), .026, .085, "linen")
    r.spot("flame", tuple(q + UP * .148), name="ice_candle", size=[.022, .055, .022], relights=45, light=dict(colour="#ffb765", power=1.0, reach=3, bulb=.05))
    r.light(tuple(q + UP * .30), "#ffb765", .7, 3.5, bulb=.1)

# A log to sit on, that faces the lights, and the sledge that does get used.
BN, BNY = on(1.0, 17.0), -6
seat_ = r.part("log_bench", tuple(BN), (0, BNY, 0), solid=True, lm=.5, smooth_angle=60)
timber(seat_, (-.98, .31, 0), (.98, .32, .01), .185, "bark", "#a8968a", -180, 0, 12, 6, seed=3, rough=.07)
seat_.box((1.955, .036, .378), (0, .310, .003), "c_log", bevel=.010, colour="#d9b486", uv_all=lambda c: (c.x, c.z))
for sx in (-1, 1):
    seat_.plate([(sin(a) * .182, .31 - .182 * cos(a)) for a in range(-90, 91, 18)], .012, (sx * .975, 0, 0), "c_end", (0, 90, 0), offset=-.006, uv_all=lambda c: (.5 + c.x * 2.3, .5 + (c.y - .31) * 2.3), colour="#e2cba6")
    timber(seat_, (sx * .62, -.02, -.20), (sx * .62, .045, .20), .10, "bark", "#94837a", seg=10, nu=2, seed=5 + sx, caps=("#e2cba6", "#e2cba6"))


def cap_of_snow(u, v):
    a, b = 2 * u - 1, 2 * v - 1
    x, z = a * math.sqrt(1 - b * b / 2), b * math.sqrt(1 - a * a / 2)
    return V((.76 + .20 * x * (1 + .2 * noise.noise(V((z * 2, 1, 0)))), .322 + .06 * max(0, 1 - x * x - z * z) ** .55, .15 * z))


seat_.sheet(lambda u, v: cap_of_snow(u, v), 8, 8, "c_snow")
thrown(seat_, place((-.42, 0, 0)), [(.13, -.215), (.27, -.200), (.338, -.150), (.340, .0), (.338, .150), (.27, .200), (.15, .215)], .60, "c_tartan", 8, wave=.010, seed=8, fringe="#7c3b34")
for k, x in enumerate((-.42, .20)):
    r.spot("seat", tuple(place(tuple(BN), (0, BNY, 0)) @ V((x, .36, .02))), (0, BNY, 0), name="aurora_seat", text="Look up", size=[.5, .25, .4])
used = r.part("sledge", solid=True, lm=0, smooth_angle=60, touch=dict(sounds=["wood_0", "metal_3"], volume=.4))
sledge(used, place(tuple(on(5.45, 10.75, .012)), (3, -62, 0)), "#b98a58", "#2f5f6b")

# Something has been across, on its way to the wood.
tracks = r.part("tracks", floats=True, loose=True, lm=0, smooth_angle=80)
way_ = [V((5.6, 0, 11.6)), V((4.9, 0, 14.6)), V((3.9, 0, 16.6)), V((4.6, 0, 18.4)), V((6.2, 0, 19.9))]
dots, _ = through(way_, [0] * 5, 5)


def pressed(c, d, long, w, n, sole=0, crumbs=.016):
    """Where something trod: dark at the bottom, with what it pushed aside standing round it. d: which way it went."""
    s = V((d.z, 0, -d.x))
    ks, ups = (0, .80, 1.04, 1.40), (.005, .006, crumbs, -.010)

    def at(u, v):
        a, i = 360 * u, round(v * 3)
        k = ks[i] * (1 + (.10 * noise.noise(V((c.x * 9 + u * 7, c.z * 9, i)))) * (i > 1))
        waist = 1 - sole * math.exp(-((cos(a) + .12) / .26) ** 2) - sole * .5 * max(0, -cos(a))
        q = c + d * (long * cos(a) * k) + s * (w * sin(a) * k * waist)
        return on(q.x, q.z, ups[i])

    def deep(q):
        e = q - c
        k = math.hypot((e.x * d.x + e.z * d.z) / long, (e.x * s.x + e.z * s.z) / w)
        return mix("#6d86a6", "#f2f7ff", smooth((k - .62) / .36))
    tracks.sheet(at, n, 3, "c_snow", colour=deep)


for a, b in zip(dots, dots[1:]):
    d = (b - a).normalized()
    s = V((d.z, 0, -d.x))
    for along_, over, long, w in ((.0, -.055, .062, .022), (.0, .055, .062, .022), (-.17, -.020, .030, .018), (-.25, .020, .030, .018)):
        pressed(a + d * along_ + s * over, d, long, w, 6, crumbs=.007)
# And somebody in boots, from the step to the pond and back, not quite the same way.
for legs, off in (([V((2.75, 0, 9.75)), *PATH[1:3], V((-.9, 0, 14.35))], .12), ([V((-.2, 0, 14.15)), V((1.5, 0, 12.35)), V((2.95, 0, 11.1)), V((3.45, 0, 9.75))], -.55)):
    line, _ = through(legs, [0] * 4, 24)
    gone, foot = 0, 1
    for a, b in zip(line, line[1:]):
        gone += (b - a).length
        if gone > .56:
            gone, foot = 0, -foot
            d = (b - a).normalized()
            s = V((d.z, 0, -d.x))
            toe = (d + s * foot * .16 + s * rng.uniform(-.06, .06)).normalized()
            c = a + s * (foot * .105 + off * .3)
            if math.hypot(c.x - .55, c.z - 13.55) > .34:             # round the lantern, not through it
                pressed(c, toe, .150, .056, 12, sole=.24)
bunny(near, tuple(on(6.35, 20.0, .02)), 205, .24, "#f3f6fa", plush="plush", seg=10)

# -- what it sounds and feels like ------------------------------------------------------------------------------------------------------------------
r.spot("sound", (.6, 2.2, 16), clip="loop_wind", volume=.30, reach=20, near=6)
r.spot("sound", (-7.2, 2, 6.0), clip="loop_draught", volume=.12, reach=6, near=1)
r.spot("bits", (.6, 4.6, 16.6), of="snow", size=[15, 9.5, 10.2], rate=120)
r.spot("bits", (-7.7, 3.0, 6.2), of="snow", size=[2.4, 6, 4], rate=16)
r.spot("bits", (-.6, 1.6, 5.4), of="motes", size=[5, 2.4, 5], rate=4)
for x, z in ((3.0, 11.7), (.3, 12.4), (5.9, 13.6), (3.2, 14.5), (.4, 15.2), (5.4, 16.4), (2.6, 17.4), (-.2, 18.1), (-4.6, 12.7), (-2.2, 12.6)):
    r.spot("touch", (x, level(x, z) + .10, z), name="crunch", size=[2.75, .5, 2.75], tags=["Foot"], sounds=[f"Cottage/snow_{k}" for k in range(5)], volume=.14, pitch=.25, cooldown=.33)
r.spot("probe", (0, 1.8, 5.0), size=[9, 5, 9], centre=[-.3, .4, -.6])
r.spot("probe", (.6, 2.2, 15.3), size=[30, 12, 20], centre=[0, 2.5, 4.4])      # or the snow has the hearth in it
r.spot("bunny", tuple(BM @ V((W1 - .42, WH + .11, .36))), (0, HY, 0))
r.spot("bunny", tuple(on(-.3, 17.2, .01)), (0, 160, 0))
r.spot("bunny", (TX - .55, .02, TZ_ + 1.1), (0, -40, 0))

# -- light. The fire has most of the room, the lanterns the rest of it; the moon and the sky have the snow. ----------------------------------------------
r.light(hp(0, .62, .95), "#ffb67a", 5.6, 9, bulb=.32)
r.light((1.35, 1.98, 2.80), "#ffeedd", 3.3, 9, bulb=.14)
r.light((-1.75, 2.0, 5.92), "#ffeedd", 2.9, 9, bulb=.14)
r.light(tuple(BM @ V((2.77, 1.75, .55))), "#a9c4ff", 1.0, 6, bulb=.6)          # what comes in at the window
r.light((TX - .06, TT + .16, TZ_ + .10), "#ffd3a0", 1.0, 3.5, bulb=.06)
# Out of doors a light is as strong as its reach says, which look.py does not know: hence look.
r.light((36, 21, 20), "#b4cdff", 2.0, 75, "spot", rot=(28, -100, 0), angle=74, bulb=.8, look=560)
r.light((-2, 11, 24), "#7ff0c0", .42, 30, bulb=4, look=20)
r.light((6, 10, 12), "#9fc0ff", .32, 30, bulb=3, look=13)
r.light(tuple(KP + KB @ V((.35, 1.25, 1.25))), "#ffe6c6", .9, 3.0, bulb=.25)       # so that the ground floor is not in the shade of the others
r.air(ambient="#2a3a4c", fog="#142433", density=.004, bounds=((.6, 4, 11.6), (28, 10, 31)))
r.spawn((0, 0, 1.30), 4)
r.save()
