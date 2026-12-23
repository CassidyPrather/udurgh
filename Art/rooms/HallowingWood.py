"""A camp in the Hallowing Wood: rain, a fire that minds the rain, a lake that does not.

Made from memory of the place, not from its files."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix

r = Room("HallowingWood", seed=31)
rng = r.random
leafy = flora.foliage(r, sway=0.045)
r.mat("sky_dusk", shader="Sky", props={
    "_Top": "#33474c*0.9", "_Middle": "#5c7273*1.0", "_Low": "#8fa39a*1.05", "_Curve": 1.6, "_BakeBoost": 2.4,
    "_Clouds": "#8a9c9b*0.8@0.75", "_CloudScale": 1.7, "_CloudSpeed": 0.03})
r.mat("ground", "#b9bca4", tex="forest", tile=3.2, gloss=0.3, relief=1.3)
r.mat("mud", "#8d8474", tex="sand", tile=2.2, gloss=0.55)
r.mat("stone", "#8b908c", tex="cobble", tile=1.4, gloss=0.35, relief=0.8)
r.mat("lake", shader="Water", colour="#3d6a66", alpha=0.45, props={"_Deep": "#0a2222@0.92", "_WaveSize": 2.2, "_WaveHeight": 0.10})
r.mat("canvas", "#c98b3f", tex="cloth", tile=0.9, gloss=0.2, wrap=1.0, twosided=True)
r.mat("canvas_glow", "#ffb765", tex="cloth", tile=0.9, glow="#ff9a3d", power=0.55, twosided=True)
r.mat("enamel", "#2f5f73", gloss=0.75)
r.mat("cap_red", "#b2422f", gloss=0.6)
r.mat("embers", "#1a0d08", glow="#ff5a1e", power=5)
r.mat("wet_wood", "#8a6f5c", tex="planks", tile=1.6, gloss=0.55)

LAKE = (6.5, 13.5)
FIRE = (-1.2, 7.2)


def level(x, z):
    h = 0.35 * flora.bumps(x, z, 0.17, 3) + 0.12 * flora.bumps(x, z, 0.6, 8)
    # A trodden place round the fire and up to the door, and a bowl for the lake.
    for cx, cz, rad in ((*FIRE, 4.2), (0, 1.2, 2.6), (0, 4, 2)):
        h *= min(1, max(0, (math.hypot(x - cx, z - cz) - rad * 0.55) / rad))
    d = math.hypot((x - LAKE[0] - 1.5) / 1.25, z - LAKE[1] - 1)
    h -= 1.15 * max(0, 1 - (d / 7.2) ** 2) ** 0.8
    edge = max(0, math.hypot(x, z - 9) - 15)
    return h + edge * 0.16


g = r.part("ground", solid=True)
flora.ground(g, (46, 46), "ground", level, 46, (0, 0, 9), colour=lambda c: mix("#ffffff", "#c9b490", max(0, 1 - math.hypot(c.x - FIRE[0], c.z - FIRE[1]) / 4)))
r.sky(30, "sky_dusk", 0.7, (0, -2, 9))

# The lake, and rain on it.
r.part("lake", (LAKE[0] + 1.5, -0.42, LAKE[1] + 1), water=dict(rain=9, deep=0.6, volume=0.5), loose=True).sheet(
    lambda u, v: ((u - .5) * 17, 0, (v - .5) * 14), 2, 2, "lake", uv_scale=(1, 1))

# The door is in the end of a woodshed.
shed = r.part("shed", solid=True)
for s in (-1, 1):
    shed.box((0.82, 3.5, 0.12), (s * 1.27, 1.75, -0.1), "wet_wood", (0, 0, s * 0.8))
    shed.box((0.14, 3.7, 1.5), (s * 1.72, 1.8, -0.75), "wet_wood", (0, 0, s * -0.7))
shed.box((3.5, 0.62, 0.12), (0, 3.45, -0.1), "wet_wood", (0, 0, 0.6))
shed.box((4.3, 0.09, 2.6), (0.05, 3.98, -0.45), "wet_wood", (-9, 0, 1.4))
moss = r.part("shed_moss")
for i in range(16):
    moss.rock(rng.uniform(.1, .26), (rng.uniform(-2, 2), 4.05, rng.uniform(-1.4, .6)), "moss", (1, 0.28, 1), 0.5, 1)
for i in range(7):
    flora.fern(moss, (rng.uniform(-1.9, 1.9), 4.05, rng.uniform(-1.2, .4)), 0.4, leafy)
r.doorframe("cedar_wood", "iron")
logs = r.part("woodpile", solid=True)
for row in range(5):
    for i in range(7 - row % 2):
        rad = rng.uniform(.07, .1)
        logs.cyl(rad, 0.62, (2.15 + rng.uniform(-.03, .03), 0.1 + row * 0.165, -1.2 + i * 0.2 + (row % 2) * 0.1), "bark", seg=9, rot=(rng.uniform(-3, 3), 0, -90 + rng.uniform(-2, 2)))

# Trees: close ones to stand under, then a wall of them going grey.
near = [(-6.5, 3.5, 13), (-8, 9, 16), (-5.2, 14.5, 12), (4.6, 4.2, 15), (9.5, 5.5, 13), (-1.5, 17.5, 17), (-11, 14, 18), (12.5, 1.5, 16), (-10, -1, 15), (3.4, -4.5, 14), (-4.5, -4, 17)]
for i, (x, z, h) in enumerate(near):
    t = r.part("fir", (x, level(x, z), z), lm=0.35)
    flora.conifer(t, (0, 0, 0), h, h * 0.19, leafy, tiers=17, boughs=9, bare=0.27)
    r.collider((0.5, 6, 0.5), (x, 3, z))
    for k in range(3):
        a = rng.uniform(0, 6.28)
        flora.fern(t, (math.sin(a) * .7, level(x + math.sin(a) * .7, z + math.cos(a) * .7) - level(x, z), math.cos(a) * .7), rng.uniform(.5, .8), leafy)
far = r.part("far_firs", lm=0.12)
for i in range(46):
    a = 2 * math.pi * i / 46 + rng.uniform(-.05, .05)
    d = rng.uniform(16, 21.5)
    x, z = math.sin(a) * d, 9 + math.cos(a) * d
    if LAKE[0] - 3 < x < LAKE[0] + 9 and z > 20:
        d += 4
        x, z = math.sin(a) * d, 9 + math.cos(a) * d
    flora.conifer(far, (x, level(x, z), z), rng.uniform(9, 17), rng.uniform(1.7, 2.6), leafy, tiers=8, boughs=6, bare=0.1, colour="#1d3b30", tip="#3b6350")
under = r.part("undergrowth", lm=0.2)
n = 0
while n < 74:
    x, z = rng.uniform(-13, 13), rng.uniform(-3, 21)
    if math.hypot(x - FIRE[0], z - FIRE[1]) < 3.4 or (abs(x) < 1.7 and z < 6) or level(x, z) < -0.36 or (abs(x) < 2.6 and z < 0.6):
        continue
    n += 1
    y = level(x, z)
    if n % 3:
        flora.fern(under, (x, y, z), rng.uniform(.45, .95), leafy, fronds=7)
    else:
        flora.tuft(under, (x, y, z), rng.uniform(.3, .5), leafy, blades=8)
for i in range(26):
    a = rng.uniform(0, 6.28)
    x, z = LAKE[0] + 1.5 + math.sin(a) * 8.0, LAKE[1] + 1 + math.cos(a) * 6.5
    flora.tuft(under, (x, level(x, z) - .05, z), rng.uniform(.6, 1.1), leafy, blades=7, colour="#5a6b35", tip="#b7b36b")
stones = r.part("stones", solid=True)
for i in range(30):
    a = rng.uniform(0, 6.28)
    x, z = LAKE[0] + 1.5 + math.sin(a) * rng.uniform(6.8, 8.6), LAKE[1] + 1 + math.cos(a) * rng.uniform(5.6, 7)
    stones.rock(rng.uniform(.1, .42), (x, level(x, z), z), "stone", detail=2 if i < 12 else 1)
# Mushrooms, which chime if you tap them.
for i, (x, z) in enumerate([(-4.6, 4.6), (-4.2, 5.0), (-4.75, 5.2), (2.9, 5.7), (3.3, 5.4), (-3.4, 11.2)]):
    m = r.part("mushroom", (x, level(x, z), z), swing=dict(stands=True, sounds=[f"chime_{i}"], stiffness=160, damping=5, push=90, burst="dust", volume=0.4, margin=.05))
    flora.mushroom(m, (0, 0, 0), 0.2 + 0.05 * (i % 3), "cap_red", "white")

# The fire.
fx, fz = FIRE
pit = r.part("fire_pit", (fx, 0, fz), solid=True)
for i in range(11):
    a = 2 * math.pi * i / 11
    pit.rock(rng.uniform(.13, .18), (math.sin(a) * .62, 0.05, math.cos(a) * .62), "stone", detail=2)
pit.lathe([(0.55, 0.03), (0.3, 0.07), (0, 0.08)], (0, 0, 0), "embers", 14, wobble=0.4)
for i in range(6):
    a = 60 * i + 11
    pit.tube([(math.sin(math.radians(a)) * .5, .06, math.cos(math.radians(a)) * .5), (math.sin(math.radians(a)) * .06, .44, math.cos(math.radians(a)) * .06)], [.055, .035], "bark", seg=7)
r.spot("flame", (fx, 0.12, fz), name="campfire", size=[0.62, 1.05, 0.62], relights=25,
       light=dict(colour="#ff8a3c", power=9, reach=11, bulb=0.35))
r.spot("bits", (fx, 1.6, fz), of="embers", size=[.5, 1, .5])
r.spot("sound", (fx, .4, fz), clip="loop_fire", volume=.6, reach=11)
r.light((fx, 0.9, fz), "#ff8f45", 3.2, 11, bulb=0.3)

# Somewhere to sit, all of it slightly downhill.
for i, (a, dist, ln) in enumerate([(-70, 2.1, 1.7), (25, 2.3, 1.9), (150, 2.2, 1.6)]):
    x, z = fx + math.sin(math.radians(a)) * dist, fz + math.cos(math.radians(a)) * dist
    s = r.part("log_seat", (x, 0, z), (0, a, 0), solid=True)
    s.cyl(0.23, ln, (-ln / 2, 0.2, 0), "bark", r2=0.2, seg=12, rot=(0, 0, -90 + rng.uniform(-2, 2)))
    s.box((ln * 0.86, 0.05, 0.28), (0, 0.41, 0), "wet_wood", (0, 0, rng.uniform(-1.5, 1.5)), bevel=.015)
    for k in (-.45, .45):
        yaw = a + 180
        ox, oz = math.cos(math.radians(a)) * k, -math.sin(math.radians(a)) * k
        r.spot("seat", (x + ox, 0.45, z + oz), (0, yaw, 0), name="log")

# The tent, lit from inside.
tent = r.part("tent", (-6.3, level(-6.3, 8.6) + .02, 8.6), (0, 104, 0))
W, H, D = 2.3, 1.75, 2.7
sag = lambda u, v: 0.10 * math.sin(math.pi * u) * math.sin(math.pi * v)
tent.sheet(lambda u, v: (-W / 2 * (1 - u), H * u - sag(u, v), (v - .5) * D), 5, 6, "canvas_glow", uv_scale=(2, 2.6))
tent.sheet(lambda u, v: (W / 2 * u, H * (1 - u) - sag(u, v), (v - .5) * D), 5, 6, "canvas_glow", uv_scale=(2, 2.6))
tent.plate([(-W / 2, 0), (W / 2, 0), (0, H)], .01, (0, 0, -D / 2), "canvas")
tent.sheet(lambda u, v: (-W / 2 + u * W * .34, (H * (u * .68)) * v, D / 2 + .1 * math.sin(v * 3)), 3, 4, "canvas", uv_scale=(.6, 1.5))
tent.tube([(0, 0, D / 2 + .02), (0, H + .1, D / 2 + .02)], .02, "wet_wood", seg=6)
tent.tube([(0, H, D / 2), (0, 0, D / 2 + 1.1)], .006, "white", seg=4)
tent.box((W * .84, .12, D * .8), (0, .07, 0), "teddy", bevel=.05, segments=2)
tent.box((.62, .13, .4), (-.45, .19, -.85), "velvet_red", (4, 8, 0), bevel=.05, segments=2)
r.light((-6.1, .9, 8.5), "#ffb060", 1.3, 4)
r.spot("seat", (-6.2, level(-6.3, 8.6) + .25, 8.6), (0, 104, 0), name="tent", text="Get in out of the rain")

# The camp kitchen: a stove whose rings light, a kettle, mugs that can be drunk from.
kx, kz = 2.6, 8.6
kit_ = r.part("camp_kitchen", (kx, 0, kz), (0, -62, 0), solid=True)
f.table(kit_, (0, 0, 0), (1.7, .84, .7), "wet_wood", "iron")
kit_.box((.72, .1, .42), (-.35, .89, 0), "iron", bevel=.02)
kit_.box((.72, .4, .02), (-.35, 1.1, -.27), "enamel", (-12, 0, 0), bevel=.01)
for sx in (-.53, -.17):
    kit_.lathe([(.1, 0), (.11, .012), (.09, .018)], (sx, .94, .02), "steel", 16)
kit_.box((.5, .34, .42), (.52, 1.01, -.05), "enamel", (0, 6, 0), bevel=.03, segments=2)
kit_.box((.52, .05, .44), (.52, 1.2, -.05), "white", (0, 6, 0), bevel=.02)
c, s_ = math.cos(math.radians(-62)), math.sin(math.radians(-62))
at = lambda lx, y, lz: (kx + lx * c + lz * s_, y, kz - lx * s_ + lz * c)
r.spot("flame", at(-.17, .955, .02), name="ring", size=[.15, .07, .15], material="flame_blue", out=True)
r.spot("flame", at(-.53, .955, .02), name="ring2", size=[.15, .07, .15], material="flame_blue")
kettle = r.part("kettle", at(-.53, 1.03, .02), grab=dict(name="Kettle", pour=dict(lip=[.18, .14, 0]), sounds=["metal_0", "metal_1"], home_after=60))
kettle.lathe([(.09, 0), (.115, .02), (.11, .09), (.06, .14), (.02, .15), (.02, .165), (0, .17)], (0, 0, 0), "enamel", 18)
kettle.curve([(.1, .06, 0), (.16, .09, 0), (.18, .14, 0)], [.016, .012, .01], "enamel", seg=7)
kettle.curve([(-.07, .12, 0), (-.06, .23, 0), (.05, .23, 0), (.07, .12, 0)], .008, "ink", seg=5)
r.spot("bits", at(-.53, 1.3, .02), of="steam", size=[.05, .1, .05])
for i in range(3):
    m = r.part("cocoa", at(.12 + i * .13, .85, .22 - .05 * i), edible=dict(drink=True, hot=True, stages=[f"cocoa_empty{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Cocoa"))
    f.mug(m, (0, 0, 0), ("enamel", "cap_red", "white")[i], yaw=40 * i, drink="walnut")
    e = r.part("cocoa_empty", at(.12 + i * .13, .85, .22 - .05 * i), loose=True)
    f.mug(e, (0, 0, 0), ("enamel", "cap_red", "white")[i], yaw=40 * i)

# A jetty that has settled at one corner.
jet = r.part("jetty", (3.4, -.12, 13.1), (0, 68, 0), solid=True)
for i in range(15):
    jet.box((1.25 + rng.uniform(-.05, .05), .05, .24), (rng.uniform(-.02, .02), .0 - i * .004, i * .27), "wet_wood", (0, rng.uniform(-1.6, 1.6), 1.2 + rng.uniform(-.8, .8)), bevel=.012)
for z in (0.1, 1.9, 3.7):
    for s in (-1, 1):
        jet.cyl(.06, 1.9, (s * .62, -1.35, z), "bark", seg=8, rot=(rng.uniform(-4, 4), 0, s * 3))
r.spot("seat", (6.75, -.1, 14.4), (0, 68, 0), name="jetty_end", text="Dangle your feet")

# Lanterns between the trees; they swing and they switch.
posts = [(-3.6, 2.0), (2.4, 2.6), (3.2, 6.1), (-5.0, 11.4), (2.2, 11.6)]
for i, (x, z) in enumerate(posts):
    y = level(x, z)
    p = r.part("lantern_post", (x, y, z), solid=True)
    p.curve([(0, -.2, 0), (.03, 1.3, 0), (.0, 2.05, 0), (.28, 2.2, .05)], [.05, .04, .035, .02], "bark", seg=7)
    l = r.part("lantern", (x + .28, y + 2.17, z + .05), swing=dict(sounds=["metal_0", "metal_1"], volume=.35, stiffness=26),
               lamp=dict(bulb="bulb_warm", light=dict(colour="#ffb765", power=5, reach=7, at=[0, -.3, 0])))
    l.tube([(0, 0, 0), (0, -.14, 0)], .006, "iron", seg=5)
    l.lathe([(.03, -.14), (.1, -.19), (.1, -.205)][::-1], (0, 0, 0), "iron", 8)
    l.cyl(.062, .17, (0, -.385, 0), "bulb_warm", seg=8)
    l.cyl(.09, .025, (0, -.41, 0), "iron", seg=8, bevel=.005)
    for k in range(4):
        a = math.pi / 2 * k + .4
        l.tube([(math.sin(a) * .08, -.4, math.cos(a) * .08), (math.sin(a) * .08, -.19, math.cos(a) * .08)], .005, "iron", seg=4)
    r.light((x + .28, y + 1.85, z + .05), "#ffb765", .8, 4.5)

f.home_mat(r, (0, 0.03, 2.1), 0, "velvet_green")
r.spawn((0, 0.05, 2.1), 0)
r.spot("bits", (0, 5.5, 8), of="rain", size=[20, 11, 22], rate=520)
r.spot("sender", (3, 1.4, 10), name="rainfall", size=[4, 2.8, 5], tags=["Water", "Wet"])
r.spot("sound", (2, 5, 8), clip="loop_rain", volume=.4, reach=40, near=18)
r.spot("sound", (-9, 5, 12), clip="loop_leaves", volume=.25, reach=30, near=8)
r.spot("probe", (0, 2.2, 8), size=[44, 14, 44], open=True)
# The edge of the wood.
for i in range(16):
    a = 2 * math.pi * (i + .5) / 16
    r.collider((6.2, 9, .4), (math.sin(a) * 15, 4, 9 + math.cos(a) * 15), (0, math.degrees(a), 0))
r.air(ambient="#46585a", fog="#5f7572", density=0.034, bounds=((0, 4, 9), (32, 14, 32)))
# On the landing: a little of the wood has got out.
p = r.part("porch_stump", (-1.38, 0, -.52), porch=True, solid=True)
p.lathe([(.27, 0), (.21, .08), (.19, .34), (.18, .36), (0, .355)], (0, 0, 0), "bark", 14, wobble=.10)
p.cyl(.165, .012, (0, .355, 0), "wet_wood", seg=14)
for a in (.4, 1.9, 3.1, 4.6):
    p.curve([(math.cos(a) * .17, .10, math.sin(a) * .17), (math.cos(a) * .30, .03, math.sin(a) * .30), (math.cos(a + .2) * .42, 0, math.sin(a + .2) * .42)], [.06, .04, .01], "bark", seg=6, steps=3)
for x, z, s in ((.24, .16, .09), (.31, .07, .06), (-.22, .20, .075)):
    flora.mushroom(p, (x, 0, z - .2), s, "cap_red", "white", rng)
l = r.part("porch_lantern", (-1.38, .367, -.52), porch=True, lamp=dict(bulb="canvas_glow", light=dict(colour="#ffb866", power=1.6, reach=3, at=[0, .13, 0], bulb=.06)))
l.lathe([(.075, 0), (.08, .02), (.06, .04)], (0, 0, 0), "enamel", 14)
l.lathe([(.05, .04), (.065, .09), (.062, .15), (.045, .19)], (0, 0, 0), "canvas_glow", 14, caps=False)
l.lathe([(.055, .19), (.07, .20), (.04, .25), (0, .26)], (0, 0, 0), "enamel", 14)
l.tube([(-.07, .17, 0), (-.05, .32, 0), (.05, .32, 0), (.07, .17, 0)], .004, "steel", seg=4)
g = r.part("porch_fern", (1.40, 0, -.50), porch=True)
flora.fern(g, (0, .02, 0), .52, leafy, rng, fronds=9)
flora.fern(g, (.14, .02, .18), .34, leafy, rng, fronds=7)
r.spot("bunny", (-3.2, level(-3.2, 7.5) + .01, 7.5), (0, 120, 0))
r.spot("bunny", (4.6, level(4.6, 12) + .01, 12), (0, -150, 0))
r.save()
