"""Ceri's room: cosy, cloudy, yumekawa, tenkawa. The skylight has the Earth in it, because heaven is the moon."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell, window
from usagi import bunny, star

r = Room("CerisMoon", seed=91)
rng = r.random
r.mat("sky_dream", shader="Sky", props={
    "_Top": "#2a2456*1.0", "_Middle": "#7a5fa8*1.0", "_Low": "#ffb0cf*1.15", "_Curve": 1.35, "_BakeBoost": .85,
    "_Stars": "#fff4e0*2.4", "_StarSize": 120, "_Clouds": "#ffc4dd*0.95@0.75", "_CloudScale": 1.5, "_CloudSpeed": .008})
r.mat("cloud", "#fffafd", gloss=.04, wrap=1, glow="#ffcfe2", power=.16)
r.mat("cloud_soft", "#b3a2c9", gloss=.05, wrap=1)
r.mat("moonstone", "#f4e9f4", tex="plaster", tile=2.4, gloss=.35, relief=.4)
r.mat("pink_wall", "#ffc3d6", tex="plaster", tile=2.6, gloss=.2, relief=.35)
r.mat("ceri_pink", "#ff91af", gloss=.12, wrap=.9)
r.mat("lilac", "#cdb8f2", gloss=.12, wrap=.9)
r.mat("mint", "#b9efdd", gloss=.12, wrap=.9)
r.mat("cream", "#fff1d2", gloss=.08, wrap=.9)
r.mat("plush", "#ffffff", tex="teddy", tile=.45, gloss=.05, wrap=.9)
r.mat("gold", "#f3cf8a", metal=.9, gloss=.72)
r.mat("star_glow", "#8a7038", glow="#ffdc8c", power=.85)
r.mat("moon_glow", "#7d6a48", glow="#ffe2a8", power=.72)
r.mat("fairy", "#ffffff", glow="#ffc9e2", power=1.4)
r.mat("cloud_floor", "#ffffff", tex="carpet", tile=1.4, gloss=.05, relief=.5, trace=["#b04a86", "#4a3f8f"])
r.mat("earth", shader="Unlit/Texture", tex="earth_x")
r.mat("water_dream", shader="Water", colour="#ffc6e6", alpha=.55, props={"_Deep": "#8d74d8@0.9", "_WaveSize": 1.0, "_WaveHeight": .05, "_Glow": "#ffb3e0*0.4"})
r.mat("crystal", "#d9f4ff", gloss=.95, glow="#7ad3ff", power=.35)
r.mat("ribbon", "#ff91af", gloss=.35, twosided=True, wrap=.6)

C = (0, 4.7)
R = 4.75
N = 18
a0 = -90 - 360 / N / 2
pt = lambda i, rad=R: (C[0] + math.cos(math.radians(a0 + 360 * i / N)) * rad, C[1] + math.sin(math.radians(a0 + 360 * i / N)) * rad)
plan = [pt(i) for i in range(N)]
plan[0], plan[1] = (-1.35, 0), (1.35, 0)
plan[17], plan[2] = (-2.55, 1.05), (2.55, 1.05)
H = lambda x, z: 3.42
shell(r, plan, H, "pink_wall", "cloud_floor", "pink_wall", {}, ceiling=False)
next(p for p in r.parts if p.name == "floor").rig["trace"] = dict(feet=True, regrow=14)
r.doorframe("moonstone", "gold")
# Clouds up to about the knee, where a skirting board would have been.
low = r.part("cloud_skirting", solid=True)
for i in range(2, N):
    a, b = plan[i], plan[(i + 1) % N]
    if i == N - 1:
        continue
    for k in range(4):
        t = (k + rng.uniform(.2, .8)) / 4
        x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        s = rng.uniform(.26, .5)
        low.ball(s, (x * .985, s * .32, C[1] + (z - C[1]) * .985), "cloud", (1.15, .85, .8), 12, (0, rng.uniform(0, 180), 0), colour=mix("#ffffff", "#ffd3e4", rng.random() * .7))
# A band of scallops, and above it nothing at all but sky.
rim = r.part("rim")
for i in range(1, N):
    a, b = plan[i], plan[(i + 1) % N]
    x0, z0, yaw = along(a, b, math.dist(a, b) / 2, .02)
    n = math.dist(a, b)
    for k in range(3):
        x, z, _ = along(a, b, n * (k + .5) / 3, .03)
        rim.lathe([(n / 6 * 1.02, 0), (n / 6 * .96, .035), (0, .04)], (x, 3.2, z), "moonstone", 14, (90, yaw, 0), caps=False)
        rim.ball(.024, (x, 3.02, z), "gold", seg=8)
    rim.box((n + .05, .16, .26), (x0, 3.42, z0), "moonstone", (0, yaw, 0), bevel=.03)
    rim.box((n + .03, .03, .3), (x0, 3.32, z0), "gold", (0, yaw, 0), bevel=.01)
q0, q1 = plan[0], plan[1]
rim.box((2.75, .16, .26), (0, 3.42, .02), "moonstone", bevel=.03)
dome = lambda a, t: (C[0] + math.cos(a) * R * 1.0 * math.cos(t), 3.45 + 3.0 * math.sin(t), C[1] + math.sin(a) * R * 1.0 * math.cos(t))
ribs = r.part("ribs")
for i in range(9):
    a = math.radians(a0 + 360 / 9 * i + 10)
    ribs.tube([dome(a, t * math.pi / 2 / 10 * .93) for t in range(11)], .042, "moonstone", seg=7)
for t in (.42, .86, 1.23):
    ribs.tube([dome(2 * math.pi * k / 36, t) for k in range(37)], .02, "gold", seg=6)
ribs.lathe([(.36, 0), (.40, .04), (.30, .07)], (C[0], 6.38, C[1]), "gold", 24, caps=False)

# What the skylight is for.
E = (5.5, 24, 22.5)
er = 7.2
ea = r.part("earth", E, (12, 0, 18), loose=True, lm=0)
sun_side = .82
def lonlat(c):
    d = Vector(c).normalized()
    look = Vector((E[0] - 0, E[1] - 1.6, E[2] - 4)).normalized()
    # The seam goes round the back, and the lit half looks down and to the left.
    side = Vector((0, 1, 0)).cross(look).normalized()
    up = look.cross(side)
    x, y, z = d.dot(side), d.dot(up), -d.dot(look)
    return .5 * sun_side + .10 + math.atan2(x, z) / (2 * math.pi), .5 + math.asin(max(-1, min(1, y))) / math.pi
ea.ball(er, (0, 0, 0), "earth", seg=40, uv_all=lonlat)
r.sky(46, "sky_dream", .8, (0, -5, 5))
sea = r.part("sea_of_clouds", lm=.1)
for i in range(70):
    a, d = rng.uniform(0, 6.283), rng.uniform(6.6, 30)
    s = rng.uniform(1.0, 2.1) * (1 + d * .05)
    sea.ball(s, (math.cos(a) * d, -1.6 - rng.uniform(0, 1.4) + d * .05, 5 + math.sin(a) * d), "cloud_soft", (1.5, .62, 1.2), 12, (0, rng.uniform(0, 180), 0), colour=mix("#ffffff", ("#ffc0da", "#d8c4ff", "#c6ecff")[i % 3], rng.uniform(.2, .8)))

# The bed is a cloud that agreed to it.
bx, bz = -2.05, 6.0
bed = r.part("cloud_bed", (bx, 0, bz), (0, 128, 0), solid=True)
bed.box((1.75, .34, 2.15), (0, .27, 0), "cloud", bevel=.15, segments=3)
for i in range(22):
    a = i / 22 * 6.283
    s = .26 + .08 * math.sin(i * 2.7)
    bed.ball(s, (math.cos(a) * .92, .2 + .03 * math.sin(i * 1.9), math.sin(a) * 1.12), "cloud", (1, .8, 1), 12, colour=mix("#ffffff", "#ffd0e4", .5 + .5 * math.sin(i * 1.3)))
for i, (x, y, z, s) in enumerate([(-.75, .75, -1.12, .4), (-.32, .98, -1.2, .5), (.22, 1.05, -1.2, .52), (.70, .82, -1.14, .42), (-.98, .5, -.95, .33), (.98, .52, -.95, .35)]):
    bed.ball(s, (x, y, z), "cloud", (1, .95, .6), 14, colour=mix("#ffffff", "#ffc6dc", i * .1))
bed.box((1.55, .2, 1.95), (0, .47, .03), "cream", bevel=.09, segments=3)
bed.sheet(lambda u, v: ((u - .5) * 1.72, .645 + .03 * math.sin(u * 13 + v * 4) * math.sin(v * 9) - .30 * max(0, abs(u - .5) * 2 - .86) * 5 * .6, -.18 + 1.2 * v), 26, 18, "ceri_pink", both=True)
bed.sheet(lambda u, v: ((u - .5) * 1.74, .672 + .03 * math.sin(u * 13) - .30 * max(0, abs(u - .5) * 2 - .86) * 5 * .6, -.32 + .24 * v), 26, 3, "cream", both=True)
for i, (x, c, y) in enumerate(((-.42, "lilac", 12), (.36, "mint", -10))):
    bed.box((.62, .40, .19), (x, .73, -.72), c, (-26, y, 3), bevel=.085, segments=3)
star(bed, (-.02, .82, -.50), (-30, 0, 8), .27, "cream", .2, .62)
bm_ = place((bx, 0, bz), (0, 128, 0))
for x in (-.38, .38):
    p = bm_ @ Vector((x, .6, -.1))
    r.spot("seat", tuple(p), (0, 128, 0), name="cloud_bed", lie=True, text="Lie in the cloud")

for i, (x, y, z, yaw, s, c) in enumerate(((.46, .63, -.40, -30, .34, "#ffffff"), (-.62, .63, -.42, 26, .27, "#ffe1ec"))):
    p = bm_ @ Vector((x, y, z))
    b = r.part("plush", tuple(p), (0, 128 + yaw, 0), grab=dict(name="Usagi", free=True, mass=.3, sounds=["cloth_0"]), touch=dict(sounds=["squeak"], volume=.35, burst="notes", count=2))
    bunny(b, (0, 0, 0), 0, s, c)

# A moon to sit in.
m0 = r.part("moon_swing", (1.95, 5.0, 6.2), (0, 205, 0), turned=True, swing=dict(sounds=["creak_1"], volume=.12, stiffness=5, damping=.3, push=8, limit=14, size=[1.7, 1.2, .6], at_local=[0, -3.9, 0]))
arc = []
for k in range(27):
    t = k / 26
    a = math.radians(-152 + 236 * t)
    arc.append((math.cos(a) * .92, -3.55 + math.sin(a) * .92, 0, .24 * math.sin(math.pi * t) ** .8 + .006))
m0.tube([q[:3] for q in arc], [q[3] for q in arc], "moon_glow", seg=14)
m0.box((.78, .1, .40), (-.02, -4.18, 0), "ceri_pink", (0, 0, 2), bevel=.045, segments=2)
for q in (arc[1], arc[-2]):
    m0.tube([(0, 0, 0), q[:3]], .008, "gold", seg=5)
for i, x in enumerate((-.36, .4, .1)):
    star(m0, (x * .6, -1.6 - .33 * i, 0), (0, 20 * i, 10), .075, "star_glow", .05)
r.spot("seat", (1.95, .92, 6.2), (0, 205, 0), name="moon_swing", on="moon_swing", text="Sit in the moon")
r.light((1.9, 1.7, 5.7), "#ffe2b0", 1.8, 5, bulb=.3)
r.spot("glow", (1.8, 1.8, 5.7), colour="#ffe2b0", power=1.6, reach=3.6, bulb=.3)

# Stars on strings. Each has a note.
for i in range(13):
    a, d = i * 2.4, .7 + .24 * i
    x, z = C[0] + math.cos(a) * d * .95, C[1] + math.sin(a) * d * .95
    if math.hypot(x, z - 1.3) < 1.0 or math.hypot(x - 1.95, z - 6.2) < 1.1:
        continue
    top = 3.45 + 3.0 * math.sqrt(max(0, 1 - (math.hypot(x - C[0], z - C[1]) / R) ** 2)) - .03
    drop = top - rng.uniform(2.05, 2.75)
    s = r.part("star", (x, top, z), swing=dict(sounds=[f"chime_{i % 6}"], volume=.45, stiffness=14, damping=.9, push=18, limit=18, burst="stars", count=5, margin=.05), lm=0, thin=True)
    s.tube([(0, 0, 0), (0, -drop + .1, 0)], .0025, "gold", seg=3, caps=False)
    star(s, (0, -drop, 0), (0, rng.uniform(0, 180), rng.uniform(-14, 14)), rng.uniform(.09, .15), ("star_glow", "ceri_pink", "star_glow", "lilac")[i % 4], .07)

# Fairy lights round the rim, on one switch.
ff = r.part("fairy_lights", (0, 0, 0), lamp=dict(bulb="fairy", handle=.12, notap=True, light=dict(colour="#ffb8d8", power=5, reach=8, at=[0, 3.0, 4.7], bulb=.4)))
pts = [plan[i] for i in range(1, N)] + [plan[0]]
for i in range(len(pts) - 1):
    a, b = pts[i], pts[i + 1]
    P = lambda t, a=a, b=b: (a[0] + (b[0] - a[0]) * t, 2.92 - .16 * math.sin(math.pi * t), C[1] + (a[1] + (b[1] - a[1]) * t - C[1]) * .985)
    ff.tube([P(k / 5) for k in range(6)], .004, "gold", seg=3, caps=False)
    for k in range(4):
        q = P((k + .5) / 4)
        ff.ball(.022, (q[0] * .985, q[1] - .02, q[2]), "fairy", seg=7)
r.light((0, 3.1, 4.7), "#ffdbe6", 4.2, 9, bulb=.6)
r.light((-2.4, 2.0, 3.0), "#e8c8ff", 2.5, 7, bulb=.5)

# A vanity, a pool of something nice, a low table with cake on it.
vx, vz, vy = along(plan[15], plan[16], .82, .34)
va = r.part("vanity", (vx, 0, vz), (0, vy, 0), solid=True)
va.box((1.15, .055, .5), (0, .74, 0), "moonstone", bevel=.025, segments=2)
va.box((1.05, .13, .42), (0, .66, -.01), "pink_wall", bevel=.02)
for x in (-1, 1):
    for z in (-1, 1):
        va.curve([(x * .47, .62, z * .16), (x * .52, .35, z * .19), (x * .44, .0, z * .15)], [.034, .022, .026], "moonstone", seg=8)
    va.ball(.018, (x * .25, .66, .215), "gold", seg=8)
va.lathe([(.40, 0), (.43, .02), (.40, .04)], (0, 1.27, -.17), "gold", 32, (90, 0, 0), caps=False)
for x in (-1, 1):
    va.curve([(x * .16, .76, -.17), (x * .3, .82, -.17), (x * .31, .96, -.165)], .014, "gold", seg=6)
star(va, (0, 1.72, -.14), (0, 0, 0), .1, "star_glow", .06)
for i, (x, h_, m_) in enumerate(((-.42, .14, "glass_blue"), (-.32, .1, "crystal"), (.4, .16, "crystal"))):
    va.lathe([(.03, 0), (.038, .02), (.038, h_ * .6), (.012, h_ * .75), (.012, h_ * .86), (.022, h_), (0, h_ * 1.1)], (x, .77, .02), m_, 12)
vm = place((vx, 0, vz), (0, vy, 0))
r.spot("mirror", tuple(vm @ Vector((0, 1.27, -.145))), (0, vy, 0), name="vanity_mirror", size=[.8, .8], round=True, off=True)
st = r.part("pouf", tuple(vm @ Vector((0, 0, .62))), solid=True)
st.lathe([(.2, 0), (.25, .05), (.255, .34), (.21, .42), (0, .44)], (0, 0, 0), "ceri_pink", 22)
st.lathe([(.257, .32), (.268, .335), (.257, .35)], (0, 0, 0), "gold", 22, caps=False)
r.spot("seat", tuple(vm @ Vector((0, .45, .62))), (0, vy + 180, 0), name="vanity_pouf")
pool = r.part("dream_pool", (2.95, 0, 3.25), solid=True)
for i in range(15):
    a = i / 15 * 6.283
    pool.ball(.23 + .05 * math.sin(i * 2.2), (math.cos(a) * .78, .13, math.sin(a) * .74), "cloud", (1, .8, 1), 12, colour=mix("#ffffff", "#d9c8ff", .5 + .5 * math.sin(i)))
r.part("dream_water", (2.95, .19, 3.25), water=dict(deep=.2, sounds=["chime_0", "splash_1", "chime_3"]), loose=True).lathe([(.74, 0), (0, .001)], (0, 0, 0), "water_dream", 26, caps=False)
for i in range(3):
    fl = r.part("float_star", (2.95 + .3 * math.cos(i * 2.1), .22, 3.25 + .3 * math.sin(i * 2.1)), idle=dict(bob=[.02, .02, .02], spin=[0, 9, 0], period=4 + i), touch=dict(sounds=[f"chime_{i + 2}"], volume=.3, burst="stars", count=4))
    star(fl, (0, 0, 0), (90, 40 * i, 0), .085, "star_glow", .05)
r.spot("bits", (2.95, .5, 3.25), of="bubbles", size=[1, .5, 1], rate=2)
tb = r.part("tea_table", (.35, 0, 7.0), solid=True)
tb.lathe([(.26, 0), (.28, .02), (.06, .06), (.05, .32), (.12, .36)], (0, 0, 0), "moonstone", 20)
tb.lathe([(.50, .36), (.53, .375), (.53, .395), (.51, .405), (0, .405)], (0, 0, 0), "moonstone", 32)
tb.lathe([(.532, .372), (.54, .385), (.532, .398)], (0, 0, 0), "gold", 32, caps=False)
f.paper_fan(r, (.60, .412, 6.78), (90, 40, 0), colour="#ffe3ee", mark="#8d74d8", home_after=60)
ck = lambda p, bite: (p.lathe([(.105, 0), (.105, .075), (.09, .09), (0, .092)], (0, .012, 0), "cream", 20) if not bite else p.prism([(math.cos(a) * .105, math.sin(a) * .105) for a in [i / 12 * 3.6 for i in range(13)]] + [(0, 0)], .08, (0, .012, 0), "cream"),
                       [p.ball(.016, (math.cos(a) * .078, .11, math.sin(a) * .078), "ceri_pink", seg=8) for a in [i / 8 * 6.283 for i in range(8 if not bite else 4)]])
for n_, b_ in (("cake", 0), ("cake_half", 1)):
    p = r.part(n_, (.2, .408, 6.92), **(dict(edible=dict(stages=["cake_half", "cake_gone"], returns=30, name="Cake", bite="bite")) if n_ == "cake" else dict(loose=True)))
    f.plate(p, (0, 0, 0), .15, "white", "gold")
    ck(p, b_)
f.plate(r.part("cake_gone", (.2, .408, 6.92), loose=True), (0, 0, 0), .15, "white", "gold")
for i, x in enumerate((.52, .60)):
    z = 6.85 + .3 * i
    p = r.part("milk_tea", (x, .408, z), edible=dict(drink=True, hot=True, stages=["milk_tea_dry" + ("" if i == 0 else "_2")], returns=25, name="Milk tea"))
    f.mug(p, (0, 0, 0), ("ceri_pink", "lilac")[i], .08, .042, yaw=50 * i, drink="cream")
    f.mug(r.part("milk_tea_dry", (x, .408, z), loose=True), (0, 0, 0), ("ceri_pink", "lilac")[i], .08, .042, yaw=50 * i)
for i, (x, z, c, y) in enumerate(((-.35, 7.55, "lilac", 140), (1.05, 7.65, "mint", 215), (.35, 6.05, "cream", 0))):
    p = r.part("floor_cushion", (x, 0, z), solid=True)
    p.lathe([(.24, 0), (.32, .05), (.32, .1), (.22, .15), (0, .13)], (0, 0, 0), c, 22)
    p.ball(.025, (0, .13, 0), "gold", seg=8)
    r.spot("seat", (x, .16, z), (0, y, 0), name="floor_cushion")
# A cloud rug whose clouds light up underfoot.
for i, (x, z, s, c) in enumerate(((-.5, 3.2, .62, "#ff91af"), (.55, 3.55, .7, "#c9b2f0"), (-.15, 4.3, .74, "#a9dcff"), (.85, 4.6, .55, "#ffd9a0"), (-1.15, 4.05, .5, "#b4ecd9"))):
    p = r.part("cloud_step", (x, .01, z), flash=dict(colour=c, power=.7, fade=2.4, sounds=[f"chime_{i}"], volume=.3, tags=["Foot", "Hand", "Finger"], size=[s * 1.7, .3, s * 1.5]), loose=True)
    for k in range(7):
        a = k / 7 * 6.283
        p.ball(s * .40, (math.cos(a) * s * .55, .0, math.sin(a) * s * .45), "cloud", (1, .10, 1), 12, colour=mix("#ffffff", c, .25))
    p.ball(s * .6, (0, 0, 0), "cloud", (1, .10, 1), 14, colour=mix("#ffffff", c, .25))
# Shelves of small rabbits, not one of which is for sale.
for i, (seg_i, y) in enumerate(((4, 1.45), (5, 1.85), (13, 1.6))):
    n = math.dist(plan[seg_i], plan[seg_i + 1])
    x, z, yaw = along(plan[seg_i], plan[seg_i + 1], n / 2, .14)
    p = r.part("cloud_shelf")
    for k in range(6):
        q = along(plan[seg_i], plan[seg_i + 1], n * (.16 + .136 * k), .12)
        p.ball(.15 + .03 * math.sin(k * 2), (q[0], y - .06, q[1]), "cloud", (1.1, .62, .9), 12, (0, yaw, 0))
    p.box((n * .82, .03, .24), (x, y + .035, z), "moonstone", (0, yaw, 0), bevel=.01)
    for k in range(4):
        q = along(plan[seg_i], plan[seg_i + 1], n * (.22 + .185 * k), .14)
        bunny(p, (q[0], y + .05, q[1]), yaw + rng.uniform(-25, 25), rng.uniform(.17, .24), ("#ffffff", "#ffd0df", "#dccbff", "#fff0c9", "#c9efe2")[(i * 2 + k) % 5])
bow = r.part("bow")
for s in (-1, 1):
    bow.sheet(lambda u, v: (s * .55 * u, 3.62 + (v - .5) * (.08 + .46 * math.sin(u * 2.4)), .17 + .13 * math.sin(math.pi * u) * math.sin(math.pi * v)), 10, 8, "ribbon", both=True)
    bow.sheet(lambda u, v: (s * (.05 + .30 * v + (u - .5) * .2), 3.6 - .62 * v, .18 + .04 * math.sin(v * 9)), 4, 10, "ribbon", both=True)
bow.ball(.1, (0, 3.62, .23), "ribbon", (1, 1.1, .7), 12)

f.home_mat(r, (0, .005, 1.2), 0, "ceri_pink", "gold")
r.spawn((0, .03, 1.2), 0)
r.spot("bits", (0, 3.5, 4.8), of="stars", size=[7, 5, 7], rate=9)
r.spot("sound", (0, 5, 5), clip="loop_night", volume=.13, reach=18, near=6)
r.spot("probe", (0, 1.9, 4.7), size=[9.6, 10, 9.6], centre=[0, 2, 0])
r.air(ambient="#c39ac0", fog="#e6b4d6", density=.006, bounds=((0, 3, 4.7), (10.4, 7.6, 10.4)))
# On the landing: a small moon, on a small cloud, on a short lead.
p = r.part("porch_moon", (-1.38, 0, -.50), porch=True, swing=dict(stands=True, stiffness=12, damping=1.2, push=9, limit=10, sounds=["chime_4"], volume=.4))
for x, z, q in ((0, 0, .17), (.16, .04, .12), (-.17, .02, .13), (.06, -.12, .12), (-.08, .12, .11)):
    p.ball(q, (x, q * .72, z), "cloud", (1, .8, 1), seg=12)
p.tube([(0, .2, 0), (.03, .55, 0), (0, .80, 0)], .008, "gold", seg=6)
p.plate([(math.cos(a) * .17, math.sin(a) * .17) for a in [math.radians(50 + k * 260 / 22) for k in range(23)]] + [(math.cos(a) * .125 + .055, math.sin(a) * .135) for a in [math.radians(290 - k * 220 / 18) for k in range(19)]], .05, (0, .98, 0), "moon_glow", bevel=.012)
star(p, (.05, .97, 0), (0, 0, 14), .05, "star_glow", .03)
r.light((-1.38, 1.0, -.95), "#ffd9a8", .7, 2.4, bulb=.15, porch=True)
g = r.part("porch_rabbit", (1.38, 0, -.46), porch=True)
bunny(g, (0, 0, 0), 200, .30, "#ffd6e4", seg=10)
r.spot("bunny", (2.4, .02, 3.2), (0, -130, 0))
r.save()
