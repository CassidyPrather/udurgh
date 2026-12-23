"""Pixel's room: it is bigger than the wall it is in. Nobody remembers fitting the carpet."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell, wall, window

r = Room("PixelsOffice", seed=404)
rng = r.random
r.mat("paper", "#f2efe3", tex="wallpaper", tile=2.6, gloss=.12, relief=False)
r.mat("ecru_wall", "#e3dbc5", tex="plaster", tile=2.4, gloss=.12, relief=.5)
r.mat("office_carpet", "#d9c9a0", tex="carpet", tile=1.1, gloss=.04)
r.mat("office_ceiling", "#f4efdc", tex="ceiling", tile=1.2, gloss=.08)
r.mat("tube_light", "#ffffff", glow="#fdf6cf", power=1.9)
r.mat("trim", "#c8b99e", gloss=.35)
r.mat("carbon", "#202322", gloss=.45)
r.mat("pool_tile", "#c3d3cc", tex="tiles", tile=1.2, gloss=.75)
r.mat("pool_water", shader="Water", colour="#8fd6d0", alpha=.30, props={"_Deep": "#2c8c8f@0.62", "_WaveSize": 1.2, "_WaveHeight": .05})
r.mat("static", shader="Static")
r.mat("olive", "#6f6a45", tex="cloth", tile=.6, gloss=.1, wrap=.7)
r.mat("mustard", "#b98a3a", tex="cloth", tile=.6, gloss=.1, wrap=.7)
r.mat("putty", "#b8ad92", gloss=.4)
r.mat("screen_glow", "#0c1a14", glow="#3fbf7f", power=.55, gloss=.9)
r.mat("machine_glow", "#40381f", glow="#fff0b8", power=.95)
r.mat("can", "#e9ddb8", metal=.35, gloss=.7)
r.mat("rubber_pink", "#e58f8f", gloss=.7)
r.mat("book", "#ffffff", tex="cloth", tile=.4, gloss=.2)

HT = 3.36
h = lambda x, z: HT
plan = [(3.1, 0), (7.4, 2.1), (7.9, 11.0), (7.6, 19.2), (-3.4, 19.6), (-7.4, 16.2), (-7.8, 6.0), (-6.9, 1.6), (-2.6, 0)]
shell(r, plan, h, "paper", "office_carpet", "office_ceiling", skirting="trim", mats={2: "pool_tile"})
r.doorframe("trim", "carbon")
inner = r.part("partitions", solid=True)
runs = [((-2.3, 2.5), (-2.75, 8.3), [(2.0, 3.6, 0, 2.55)]), ((2.35, 4.1), (6.1, 4.65), []), ((2.35, 4.1), (1.95, 7.6), []), ((-7.7, 9.7), (-3.9, 9.05), []),
        ((-.9, 10.4), (3.3, 10.9), [(1.0, 2.9, 1.0, 2.15)]), ((-3.7, 11.9), (-4.1, 15.8), [(1.2, 2.3, 0, 2.5)]), ((3.3, 10.9), (7.85, 10.6), [(1.0, 2.5, 0, 2.6)]), ((3.3, 10.9), (3.0, 16.9), [(3.5, 5.4, .95, 2.2)])]
for a, b, hs in runs:
    pool = a == (3.3, 10.9)
    wall(inner, a, b, h, "paper", hs, .24)
    n = math.dist(a, b)
    gaps = sorted((q[0], q[1]) for q in hs if q[2] < .1)
    s = 0
    for g0, g1 in gaps + [(n, n)]:
        for side in (.012, -.252):
            x, z, yaw = along(a, b, (s + g0) / 2, side)
            inner.box((g0 - s, .12, .024), (x, .06, z), "trim", (0, yaw, 0), bevel=.005)
        s = g1
    # Ends of walls, which are where a place like this gives itself away.
    for e in (0, n):
        x, z, yaw = along(a, b, e, -.12)
        inner.box((.05, HT, .30), (x, HT / 2, z), "trim", (0, yaw, 0), bevel=.012)
for (x, z, w, y) in ((-.1, 5.2, .52, 9), (4.6, 7.6, .5, -7), (-5.4, 12.6, .55, 5), (.2, 14.3, .6, -12), (-1.7, 17.4, .5, 16)):
    inner.box((w, HT, w), (x, HT / 2, z), "ecru_wall", (0, y, 0), bevel=.012)
    inner.box((w + .05, .12, w + .05), (x, .06, z), "trim", (0, y, 0), bevel=.008)
tubes = r.part("tubes", lm=.15)
spots = []
for i in range(5):
    for j in range(8):
        x, z = -6 + i * 3.0 + (.6 if j % 2 else 0), 1.5 + j * 2.4
        if (i, j) in ((1, 1), (3, 5), (0, 4), (2, 6), (4, 2), (1, 7)):
            continue
        if z < 2.6 and abs(x) > 5 or (z > 17 and x < -3.5):
            continue
        tubes.box((.60, .03, 1.2), (x, HT - .005, z), "tube_light", bevel=0)
        for s in (-1, 1):
            tubes.box((.03, .04, 1.24), (x + s * .315, HT - .012, z), "trim", bevel=0)
            tubes.box((.64, .04, .03), (x, HT - .012, z + s * .615), "trim", bevel=0)
        r.light((x, HT - .12, z), "#fdf3cc", 2.1, 6, bulb=.35)

# The one that is not quite right.
bad = r.part("bad_tube", (-3.0, HT, 4.1), (0, 7, 3), solid=True, lamp=dict(bulb="tube_light", light=dict(colour="#fdf3cc", power=5, reach=5, at=[0, -.3, 0]), handle=.5))
bad.box((.6, .05, 1.2), (0, -.09, 0), "tube_light", (5, 0, 4), bevel=0)
bad.tube([(.2, 0, .4), (.24, -.08, .42)], .006, "carbon", seg=5)
r.spot("sound", (0, HT, 5), clip="loop_neon", volume=.22, reach=12, near=3)
r.spot("sound", (-4, HT, 13), clip="loop_neon", volume=.22, reach=12, near=3, pitch=.93)
r.spot("sound", (0, 2, 10), clip="loop_hum", volume=.12, reach=26, near=8, pitch=.8)

# The part somebody lives in.
den = r.part("den_rug")
den.sheet(lambda u, v: (-4.95 + (u - .5) * 2.7 + .05 * math.sin(v * 9), .014 + .004 * math.sin(u * 9 + v * 7), 4.1 + (v - .5) * 3.3 + .06 * math.sin(u * 7)), 18, 22, "teddy",
          colour=lambda c: ("#8a7a4a", "#e6d9b8", "#3a3d36", "#c2a25a")[int((c.x * 1.7 + 1.1 * math.sin(c.z * 1.9) + 30)) % 4])
f.sofa(r.part("sofa", (-5.6, 0, 2.95), (0, 12, 0), solid=True), (0, 0, 0), 0, 2.0, "olive", "walnut")
for x in (-.45, .45):
    p = place((-5.6, 0, 2.95), (0, 12, 0)) @ Vector((x, .46, .02))
    r.spot("seat", tuple(p), (0, 12, 0), name="sofa")
tv = r.part("tv_stand", (-5.2, 0, 5.75), (0, 188, 0), solid=True)
tv.box((1.05, .42, .46), (0, .25, 0), "walnut", bevel=.02)
for s in (-1, 1):
    tv.tube([(s * .45, .06, 0), (s * .47, 0, 0)], .02, "carbon", seg=6)
tv.box((.80, .62, .46), (0, .78, -.02), "carbon", bevel=.05, segments=2)
tv.box((.50, .42, .22), (0, .78, -.32), "carbon", bevel=.05)
tv.box((.66, .50, .02), (-.04, .79, .215), "putty", bevel=.015)
for k in range(3):
    tv.cyl(.018, .02, (.345, .94 - .07 * k, .21), "brass_dull", seg=10, rot=(90, 0, 0))
tv.tube([(-.05, 1.08, 0), (-.32, 1.62, -.05)], .004, "steel", seg=4)
tv.tube([(.05, 1.08, 0), (.27, 1.56, .02)], .004, "steel", seg=4)
scr = place((-5.2, 0, 5.75), (0, 188, 0))
r.part("tv_dark", tuple(scr @ Vector((-.04, .79, .229))), (0, 188, 0), loose=True).card(.60, .44, (0, 0, 0), "carbon")
r.part("tv_snow", tuple(scr @ Vector((-.04, .79, .231))), (0, 188, 0), loose=True).card(.60, .44, (0, 0, 0), "static")
r.part("tv_knob", tuple(scr @ Vector((.345, .64, .235))), (0, 188, 0), loose=True, toggle=dict(shows=["tv_snow"], on=True, everyone=True, text="Television")).cyl(.03, .03, (0, 0, -.015), "putty", seg=14, rot=(90, 0, 0))
r.light(tuple(scr @ Vector((0, .8, .5))), "#cfe0ea", .8, 3.5, bulb=.2)
fl = r.part("floor_lamp", (-4.1, 0, 2.6), solid=True, lamp=dict(bulb="bulb_warm", light=dict(colour="#ffc37a", power=5, reach=5, at=[0, 1.35, 0], bulb=.16)))
f.standing_lamp(fl, (0, 0, 0), 1.5, .2, "mustard", "carbon")
dk = r.part("desk", (-6.55, 0, 7.6), (0, 96, 0), solid=True)
f.table(dk, (0, 0, 0), (1.5, .73, .68), "walnut", "carbon")
dk.box((.46, .38, .42), (-.2, .95, -.06), "putty", bevel=.035)
dk.box((.36, .28, .015), (-.2, .96, .155), "screen_glow", (0, 0, 0), bevel=.01)
dk.box((.42, .1, .38), (-.2, .78, -.06), "putty", bevel=.02)
dk.box((.44, .025, .15), (-.18, .755, .22), "putty", (4, 3, 0), bevel=.008)
for row in range(4):
    dk.box((.40, .012, .024), (-.18, .772 - .002 * row, .172 + .031 * row), "ecru_wall", (4, 3, 0), bevel=.003)
f.books(dk, (.46, .735, -.12), .34, "book", rng, 0, .22, .16)
f.mug(dk, (.32, .735, .16), "mustard", drink="ink")
f.chair(r.part("desk_chair", (-5.8, 0, 7.45), (0, 280, 0), solid=True), (0, 0, 0), 0, "olive", "carbon")
r.spot("seat", (-5.8, .47, 7.45), (0, 280, 0), name="desk_chair")
r.light((-6.0, 1.1, 7.6), "#69c795", .5, 2.6, bulb=.15)
for (x, z, c, y) in ((-3.4, 6.7, "mustard", 210),):
    b = r.part("beanbag", (x, 0, z), solid=True)
    b.lathe([(.36, 0), (.50, .12), (.47, .32), (.30, .52), (.1, .62), (0, .63)], (0, 0, 0), c, 20, wobble=.16)
    r.spot("seat", (x, .33, z), (0, y, 0), name="beanbag", lie=True)

# The parts nobody does. A great many chairs have been told to wait.
ch = r.part("waiting", solid=True)
for i in range(9):
    z = 5.6 + i * .56
    if i in (4,):
        continue
    f.chair(ch, (7.35 - .02 * i, 0, z), -92 + rng.uniform(-3, 3), "mustard", "carbon")
    if i % 3 == 0:
        r.spot("seat", (7.35 - .02 * i, .47, z), (0, -92, 0), name="waiting")
f.chair(ch, (3.05, 0, 9.9), 4, "olive", "carbon")
for i in range(7):
    f.chair(ch, (-6.2 + .05 * i, .36 * i * 0 + .0 + i * .105, 14.7), 90 + i * 1.5, "mustard", "carbon")
cab = r.part("cabinets", solid=True)
for i in range(4):
    x, z, yaw = along(plan[3], plan[4], 5.2 + i * .52, .32)
    top = 1.35 if i != 2 else 1.02
    cab.box((.47, top, .6), (x, top / 2, z), "putty", (0, yaw + (0, 0, 7, 0)[i], 0), bevel=.012)
    for k in range(4 if i != 2 else 3):
        m = place((x, .19 + .33 * k, z), (0, yaw + (0, 0, 7, 0)[i], 0))
        cab.box((.42, .29, .02), tuple(m @ Vector((0, 0, .305))), "putty", (0, yaw + (0, 0, 7, 0)[i], 0), bevel=.008)
        cab.box((.14, .022, .03), tuple(m @ Vector((0, .05, .322))), "carbon", (0, yaw + (0, 0, 7, 0)[i], 0), bevel=.006)
# A machine that only sells the one thing, and it is almond water.
vm = place((1.35, 0, 18.95), (0, 181, 0))
v = r.part("machine", (1.35, 0, 18.95), (0, 181, 0), solid=True)
v.box((1.0, 1.95, .72), (0, .99, 0), "carbon", bevel=.03)
v.box((.66, 1.28, .02), (.12, 1.18, .355), "machine_glow", bevel=.01)
for k in range(4):
    v.box((.66, .018, .10), (.12, .66 + .29 * k, .39), "steel", bevel=.003)
    for j in range(6):
        if (k, j) in ((1, 2), (2, 5), (3, 0)):
            continue
        v.cyl(.036, .13, (-.14 + .105 * j, .67 + .29 * k, .405), "can", seg=12, bevel=.008)
v.box((.62, .2, .05), (.1, .26, .36), "ink", bevel=.01)
r.light(tuple(vm @ Vector((.1, 1.2, .8))), "#fff0c0", 1.6, 4, bulb=.25)
r.spot("sound", tuple(vm @ Vector((0, 1, 0))), clip="loop_hum", volume=.25, reach=5, near=1, pitch=1.3)
for i in range(4):
    p = tuple(vm @ Vector((-.15 + .13 * i, .235, .42 + .02 * (i % 2))))
    c = r.part("almond_water", p, edible=dict(drink=True, stages=[f"almond_empty{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Almond water"))
    c.lathe([(.024, 0), (.033, .008), (.033, .105), (.026, .118), (0, .116)], (0, 0, 0), "can", 14)
    c.lathe([(.0335, .03), (.0335, .08)], (0, 0, 0), "mustard", 14, caps=False)
    e = r.part("almond_empty", p, loose=True)
    e.lathe([(.024, 0), (.033, .008), (.029, .055), (.033, .105), (.026, .118), (0, .112)], (0, 0, 0), "can", 14, wobble=.1)

# And then, round a corner, for no reason, a swimming pool.
x0, x1, z0, z1 = 3.52, 7.72, 12.3, 19.3
pl = r.part("pool_deck", solid=True)
pl.box((x1 - x0, .02, 1.5), ((x0 + x1) / 2, .011, 11.55), "pool_tile", bevel=0)
for k in range(3):
    pl.box((x1 - x0 + .2, .2, .30 + .02), ((x0 + x1) / 2, .1 + .2 * k - .0, z0 + .3 * k), "pool_tile", bevel=.012)
    if k:
        pl.box((x1 - x0 + .2, .2 * k, .32), ((x0 + x1) / 2, .1 * k, z0 + .3 * k), "pool_tile", bevel=0)
bx0, bx1, bz0, bz1 = 4.15, 7.05, 13.7, 18.5
for (cx, cz, sx, sz) in (((x0 + bx0) / 2 - .1, 16.1, bx0 - x0 + .2, 6.9), ((x1 + bx1) / 2 + .1, 16.1, x1 - bx1 + .2, 6.9), ((bx0 + bx1) / 2, (12.95 + bz0) / 2, bx1 - bx0, bz0 - 12.95), ((bx0 + bx1) / 2, (bz1 + 19.5) / 2, bx1 - bx0, 19.5 - bz1)):
    pl.box((sx, .6, sz), (cx, .3, cz), "pool_tile", bevel=0)
pl.box((bx1 - bx0, .02, bz1 - bz0), ((bx0 + bx1) / 2, .03, (bz0 + bz1) / 2), "pool_tile", bevel=0)
for k in range(2):
    pl.box((bx1 - bx0, .2, .32), ((bx0 + bx1) / 2, .12 + .2 * (1 - k), bz0 + .16 + .32 * k), "pool_tile", bevel=0)
tl = r.part("pool_walls")
for a, b in (((3.36, 11.1), (3.06, 16.9)),):
    x, z, yaw = along(a, b, math.dist(a, b) / 2, 0)
wt = r.part("water", ((bx0 + bx1) / 2, .50, (bz0 + bz1) / 2), water=dict(deep=.5, volume=.7), loose=True)
wt.sheet(lambda u, v: ((u - .5) * (bx1 - bx0), 0, (v - .5) * (bz1 - bz0)), 8, 12, "pool_water")
rg = r.part("ring", (5.5, .53, 15.9), (0, 0, 0), grab=dict(name="Rubber ring", mass=.4, floats=True, tags_out=[]), touch=dict(sounds=["squeak"], volume=.4))
rg.tube([(math.cos(a) * .36, 0, math.sin(a) * .36) for a in [i / 24 * 6.283 for i in range(25)]], .105, "rubber_pink", seg=12)
for x in (4.35, 4.75):
    pl.tube([(x, .1, 18.75), (x, 1.35, 18.72), (x, 1.5, 18.55), (x, 1.42, 18.4), (x, .1, 18.34)], .022, "steel", seg=8)
for k in range(3):
    pl.tube([(4.35, .25 + .22 * k, 18.36), (4.75, .25 + .22 * k, 18.36)], .02, "steel", seg=8)
r.light((5.6, 2.9, 16), "#d4f2ea", 1.3, 7, bulb=.4)
r.spot("sender", (5.5, HT - .1, 14.5), tags=["Water"], radius=.05)
r.spot("bits", (5.5, 1.8, 14.5), of="rain", size=[.02, 2.8, .02], rate=.8)

f.home_mat(r, (0, .005, 1.3), 0, "mustard", "carbon")
r.spawn((0, .03, 1.3), 0)
r.spot("bits", (0, 1.7, 9), of="motes", size=[13, 2.6, 16], rate=9)
r.spot("probe", (0, 1.6, 5.4), size=[15.4, HT, 10.6], centre=[0, HT / 2 - 1.6, 0])
r.spot("probe", (5.5, 1.9, 15.5), size=[4.6, HT, 8.4], centre=[0, HT / 2 - 1.9, 0])
r.spot("probe", (-2, 1.6, 14.8), size=[11, HT, 9], centre=[0, HT / 2 - 1.6, 0])
r.air(ambient="#8f8768", fog="#d6cba0", density=.022, bounds=((0, 1.7, 9.8), (16.4, 3.8, 20.4)))
# On the landing: the water cooler, where the rumours are.
p = r.part("porch_cooler", (-1.42, 0, -.46), (0, 180, 0), porch=True, solid=True, touch=dict(sounds=["drip_0", "drip_1", "drip_2"], volume=.6, burst="bubbles", count=6))
p.box((.30, .92, .30), (0, .47, 0), "putty", bevel=.02)
p.box((.22, .16, .02), (0, .74, .146), "carbon", bevel=.006)
for s, c in ((-.05, "screen_glow"), (.05, "rubber_pink")):
    p.box((.03, .03, .05), (s, .78, .17), c, bevel=.004)
r.mat("bottle", "#a9d6e6", shader="Glass", alpha=.34)
b = r.part("porch_bottle", (-1.42, .94, -.46), porch=True, loose=True)
b.lathe([(.05, 0), (.06, .03), (.13, .09), (.135, .20), (.128, .22), (.135, .24), (.135, .36), (.11, .40), (0, .41)], (0, 0, 0), "bottle", 20)
r.spot("sender", (-1.42, .78, -.68), porch=True, tags=["Water", "Cold"], radius=.06)
c = r.part("porch_chair", (1.40, 0, -.46), porch=True)
f.chair(c, (0, 0, 0), 176, "mustard", "carbon")
r.spot("seat", (1.40, .47, -.46), (0, 180, 0), name="porch_chair", porch=True)
r.spot("bunny", (6.3, .02, 6.0), (0, -120, 0))
r.spot("bunny", (-6.2, .02, 13.2), (0, 60, 0))
r.save()
