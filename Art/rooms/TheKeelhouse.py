"""A night berth at The Keelhouse: oxide-red ironwork over black water, awnings, and what lives under the pier."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place

from mathutils import Vector

r = Room("TheKeelhouse", seed=88)
rng = r.random
leafy = flora.foliage(r, "seagrass", sway=0.09)
r.mat("sky_night", shader="Sky", props={
    "_Top": "#0d1230*1.0", "_Middle": "#2d2752*1.0", "_Low": "#b0567f*0.85", "_Curve": 1.5, "_BakeBoost": 4,
    "_Stars": "#fff2dd*2.2", "_StarSize": 150, "_Clouds": "#c56a98*0.62@0.8", "_CloudScale": 1.3, "_CloudSpeed": 0.01,
    "_Moon": "#ffe9cf*1.6", "_MoonAt": [-0.45, 0.42, 0.8, 0.045]})
r.mat("oxide", "#b5472f", tex="rust", tile=2.4, gloss=0.42, relief=.8)
r.mat("oxide_paint", "#8f2f22", tex="plaster", tile=1.7, gloss=0.5, relief=.7)
r.mat("deck", "#a8604a", tex="planks", tile=2.2, gloss=0.5, relief=1.1)
r.mat("cream", "#f0e2c6", tex="cloth", tile=.6, gloss=.2, wrap=.9, twosided=True)
r.mat("stripe", "#b0322b", tex="cloth", tile=.6, gloss=.2, wrap=.9, twosided=True)
r.mat("black_water", shader="Water", colour="#1f5563", alpha=.72, props={"_Deep": "#020a14@0.96", "_WaveSize": 3.1, "_WaveHeight": .2, "_Glow": "#2fd6c9*0.9", "_WaveSpeed": .3})
r.mat("jelly", "#ffe6f2", gloss=.6, wrap=1, twosided=True, glow="#8fd8ff", power=.55)
r.mat("coral_pale", "#d9e6e4", tex="snow", tile=.8, gloss=.3, wrap=.5, glow="#1c4f5c", power=.35)
r.mat("rope", "#cdb083", tex="cloth", tile=.2, gloss=.1, relief=1.6)
r.mat("hills", "#2a2440", gloss=.05)
r.mat("bell_brass", "#c98f3c", metal=1, gloss=.7)
r.mat("hull", "#214a57", tex="planks", tile=1.6, gloss=.5)

Y = 0.0
r.sky(42, "sky_night", .6, (0, -3, 8))
far = r.part("far_hills", lm=.05)
for i in range(18):
    a = 2 * math.pi * i / 18
    far.rock(rng.uniform(5, 9), (math.sin(a) * 38, -3.2, 8 + math.cos(a) * 38), "hills", (1.5, .75, .8), .5, 2)
r.part("water", (0, -1.05, 8), water=dict(rain=1.5, deep=1.5, volume=.6), loose=True).sheet(lambda u, v: ((u - .5) * 78, 0, (v - .5) * 78), 6, 6, "black_water", uv_scale=(1, 1))

# The deck, which narrows and turns a little as it goes out.
deck = r.part("deck", solid=True)
z = -.2
i = 0
edge = lambda z: (3.6 - .035 * z + .25 * math.sin(z * .4), .35 * math.sin(z * .22))
while z < 17.5:
    w, off = edge(z)
    deck.box((w * 2, .07, .30), (off, -.035, z), "deck", (0, 1.2 * math.sin(z), rng.uniform(-.25, .25)), bevel=.012, spin_uv=True)
    z += .315
    i += 1
r.collider((7.6, .3, 18.5), (0, -.15, 8.8))
iron = r.part("ironwork", solid=True)
for s in (-1, 1):
    pts = [(edge(z)[1] + s * (edge(z)[0] - .05), -.24, z) for z in range(-1, 19)]
    iron.tube(pts, .11, "oxide", seg=8)
    rail = [(p[0], 1.02 + .02 * math.sin(p[2] * 2), p[2]) for p in pts[1:]]
    mid = [(p[0], .55, p[2]) for p in pts[1:]]
    gap = [k for k, p in enumerate(rail) if not (s == 1 and 7.5 < p[2] < 10.5)]
    for line, rad in ((rail, .035), (mid, .018)):
        run = []
        for k in range(len(line) + 1):
            if k < len(line) and k in gap:
                run.append(line[k])
            else:
                if len(run) > 1:
                    iron.tube(run, rad, "oxide_paint", seg=7)
                run = []
    for k in gap[::2]:
        p = rail[k]
        iron.tube([(p[0] + s * .02, -.3, p[2]), (p[0], 1.03, p[2])], [.045, .028], "oxide_paint", seg=7)
        iron.ball(.05, (p[0], 1.07, p[2]), "bell_brass", seg=10)
for zz in (2, 7, 12, 17):
    w, off = edge(zz)
    for s in (-1, 1):
        iron.cyl(.16, 5, (off + s * (w - .4), -5.1, zz), "oxide", r2=.13, seg=10)
    iron.tube([(off - w + .4, -2.2, zz), (off + w - .4, -.3, zz)], .05, "oxide", seg=6)
    iron.tube([(off + w - .4, -2.2, zz), (off - w + .4, -.3, zz)], .05, "oxide", seg=6)
for s in (-1, 1):
    r.collider((.12, 1.6, 7.6 if s == 1 else 18), (s * 3.5, .8, 3.7 if s == 1 else 9))
r.collider((.12, 1.6, 7), (3.3, .8, 14))
r.collider((7, 1.6, .12), (-.2, .8, 17.6))
r.collider((1.2, 1.6, .12), (4.1, .8, 7.6))

# The pier house: the door is in its end wall.
house = r.part("pier_house", solid=True)
for s in (-1, 1):
    house.box((2.9, 4.0, .16), (s * 2.31, 2.0, -.12), "oxide_paint", bevel=.02)
    house.box((.2, 4.3, .3), (s * 3.7, 2.05, -.1), "oxide", (0, 0, s * .8), bevel=.03)
    house.lathe([(.36, 0), (.38, .05), (.36, .1)], (s * 2.35, 1.85, -.02), "bell_brass", 24, (90, 0, 0), caps=False)
    house.cyl(.35, .02, (s * 2.35, 1.85, .0), "bulb_warm", seg=24, rot=(90, 0, 0))
    r.light((s * 2.35, 1.85, .5), "#ffb56a", 1.0, 6)
house.box((1.75, .85, .16), (0, 3.6, -.12), "oxide_paint", bevel=.02)
house.box((8.0, .22, .7), (0, 4.1, .06), "oxide", (0, 0, .7), bevel=.05)
r.doorframe("oxide", "bell_brass")


def awning(name, cx, cz, yaw, w, d, h, n=9):
    a = r.part(name, (cx, 0, cz), (0, yaw, 0), lm=.6)
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        droop = lambda v: h - .55 * v - .16 * math.sin(math.pi * v)
        a.sheet(lambda u, v: (x0 + (x1 - x0) * u, droop(v) + .03 * math.sin(math.pi * u), (v - .5) * d), 2, 7, "stripe" if i % 2 else "cream", uv_scale=(.3, 1.6))
        a.sheet(lambda u, v: (x0 + (x1 - x0) * u, droop(1) - .24 * v * (1 - (2 * u - 1) ** 2 * .75), d / 2 + .015), 5, 2, "stripe" if i % 2 else "cream", uv_scale=(.3, .2))
    for s in (-1, 1):
        a.tube([(s * w * .49, 0, d * .46), (s * w * .49, droop(1) + .04, d * .47)], .032, "oxide_paint", seg=7)
        a.tube([(s * w * .49, 0, -d * .46), (s * w * .49, droop(0) + .04, -d * .47)], .032, "oxide_paint", seg=7)
    a.tube([(-w / 2, droop(0), -d / 2), (w / 2, droop(0), -d / 2)], .028, "oxide_paint", seg=7)
    a.tube([(-w / 2, droop(1), d / 2), (w / 2, droop(1), d / 2)], .028, "oxide_paint", seg=7)


awning("awning", -1.9, 5.2, 88, 3.6, 2.5, 2.95)
awning("awning", 1.6, 13.6, -96, 3.4, 2.4, 2.85)

# Under the first, a table for the crew; under the second, somewhere to lie and look up.
t = r.part("crew_table", (-1.95, 0, 5.2), (0, 6, 0), solid=True)
f.round_table(t, (0, 0, 0), .58, .74, "deck", "oxide", trim="bell_brass", legs=4)
for i, a in enumerate((20, 115, 200, 300)):
    x, z = math.sin(math.radians(a)) * .98, math.cos(math.radians(a)) * .98
    f.stool(t, (x, 0, z), .18, .47, ("velvet_blue", "stripe")[i % 2], "oxide", yaw=a)
    p = place((-1.95, 0, 5.2), (0, 6, 0)) @ Vector((x, .5, z))
    r.spot("seat", tuple(p), (0, a + 186, 0), name="stool")
bed = r.part("berth", (1.75, 0, 13.6), (0, -96, 0), solid=True)
bed.box((2.5, .26, 1.7), (0, .2, 0), "hull", bevel=.04)
bed.box((2.36, .2, 1.56), (0, .4, 0), "cream", bevel=.08, segments=2)
for i, c in enumerate(("velvet_blue", "stripe", "teddy", "velvet_green")):
    f.cushion(bed, (-.95 + i * .6, .68, -.55), .5, c, (-24, 8 * (i - 1.5), 6 * (-1) ** i))
r.spot("seat", (1.5, .53, 13.2), (0, -96, 0), name="berth", lie=True, text="Lie back")
r.spot("seat", (1.6, .53, 14.3), (0, -96, 0), name="berth", lie=True, text="Lie back")

# Lanterns down the pier.
for i, (x, z, h) in enumerate([(-3.2, 2.6, 2.4), (3.1, 5.6, 2.5), (-3.25, 9.6, 2.35), (2.7, 11.2, 2.4), (-2.9, 15.8, 2.5)]):
    post = r.part("lamp_post", (x, 0, z), solid=True)
    s = -1 if x > 0 else 1
    post.curve([(0, 0, 0), (0, h * .8, 0), (s * .1, h, 0), (s * .42, h - .02, 0)], [.05, .035, .03, .02], "oxide_paint", seg=7)
    l = r.part("lantern", (x + s * .42, h - .04, z), swing=dict(sounds=["metal_0", "metal_1"], volume=.4, stiffness=22),
               lamp=dict(bulb="bulb_warm", light=dict(colour="#ffa95c", power=5, reach=7, at=[0, -.35, 0])))
    l.tube([(0, 0, 0), (0, -.15, 0)], .007, "iron", seg=5)
    l.lathe([(.12, -.24), (.05, -.16), (.02, -.14)], (0, 0, 0), "bell_brass", 10)
    l.lathe([(.075, -.47), (.095, -.36), (.075, -.25)], (0, 0, 0), "bulb_warm", 10)
    l.lathe([(.05, -.5), (.09, -.48), (.08, -.46)], (0, 0, 0), "bell_brass", 10)
    r.light((x + s * .42, h - .55, z), "#ffa95c", 1.1, 6)

# The watch bell.
bp = r.part("bell_post", (-2.7, 0, 12.4), solid=True)
bp.curve([(0, 0, 0), (0, 1.6, 0), (.12, 1.95, 0), (.5, 1.98, 0)], [.06, .05, .04, .03], "oxide", seg=8)
b = r.part("watch_bell", (-2.24, 1.94, 12.4), swing=dict(sounds=["bell_deep"], volume=1, reach=40, stiffness=14, damping=.7, push=45, cooldown=.6))
b.tube([(0, 0, 0), (0, -.09, 0)], .012, "iron", seg=5)
b.lathe([(.19, -.36), (.165, -.33), (.115, -.25), (.095, -.15), (.05, -.09), (0, -.08)], (0, 0, 0), "bell_brass", 24)
b.lathe([(.18, -.36), (.1, -.22), (0, -.13)][::-1], (0, 0, 0), "ink", 24, caps=False)
b.tube([(0, -.2, 0), (0, -.38, 0)], .01, "iron", seg=5)
b.ball(.032, (0, -.39, 0), "iron", seg=8)
b.tube([(0, -.42, 0), (.01, -.62, 0)], .009, "rope", seg=5)

# What lives here: lanterns of their own, off the end of the rail. They like being touched.
for i in range(9):
    a = rng.uniform(0, 6.28)
    d = rng.uniform(4.9, 8.4)
    x, z = (math.copysign(d, math.sin(a)), rng.uniform(3, 18)) if i > 3 else (rng.choice((-1, 1)) * rng.uniform(3.9, 4.4), 4 + i * 3.6)
    y = rng.uniform(.3, 2.8) if i > 3 else rng.uniform(1.2, 1.9)
    s = rng.uniform(.26, .5)
    j = r.part("jelly", (x, y, z), idle=dict(bob=[.12, .28, .12], rock=[7, 0, 7], period=rng.uniform(6, 11), offset=rng.random()),
               touch=dict(sounds=[f"chime_{i % 6}"], volume=.5, pitch=.02, burst="stars", burstcolour="#a8e4ff", count=14))
    j.lathe([(s * .96, -s * .08), (s, .0), (s * .93, s * .28), (s * .66, s * .56), (s * .3, s * .7), (0, s * .73)], (0, 0, 0), "jelly", 18, caps=False)
    j.lathe([(0, s * .5), (s * .5, s * .36), (s * .8, .0)], (0, 0, 0), "jelly", 14, caps=False)
    for k in range(9):
        aa = k / 9 * 6.283
        q = s * .8
        j.curve([(math.sin(aa) * q, 0, math.cos(aa) * q), (math.sin(aa + .3) * q * .9, -s * .9, math.cos(aa + .3) * q * .9), (math.sin(aa - .2) * q * .7, -s * rng.uniform(1.6, 2.4), math.cos(aa - .2) * q * .7)], [.012, .008, .002], "jelly", seg=3, steps=3, caps=False)
    r.light((x, y, z), "#6fc6ff", .35, 4)
reef = r.part("reef_trees", lm=.25)
for i in range(14):
    a = rng.uniform(0, 6.28)
    x, z = math.copysign(rng.uniform(6, 15), math.sin(a)), rng.uniform(-3, 26)
    h = rng.uniform(2.5, 6.5)
    lean = (rng.uniform(-.8, .8), rng.uniform(-.8, .8))
    reef.curve([(x, -2.5, z), (x + lean[0] * .3, h * .3, z), (x + lean[0], h, z + lean[1])], [.42, .26, .1], "coral_pale", seg=8, steps=4)
    for k in range(5):
        hh = h * rng.uniform(.35, .95)
        b0 = (x + lean[0] * hh / h, hh, z + lean[1] * hh / h)
        aa = rng.uniform(0, 6.28)
        ln = rng.uniform(.7, 1.7)
        b1 = (b0[0] + math.sin(aa) * ln * .6, hh + ln * .35, b0[2] + math.cos(aa) * ln * .6)
        b2 = (b0[0] + math.sin(aa) * ln, hh + ln * .95, b0[2] + math.cos(aa) * ln)
        reef.curve([b0, b1, b2], [.11, .08, .035], "coral_pale", seg=6, steps=3)
        reef.ball(.09, b2, "coral_pale", (1, .5, 1), 8)

# A boat at the gap in the rail, and the odds and ends of a pier.
boat = r.part("boat", (4.95, -.86, 9.1), (0, 8, 0), idle=dict(bob=[0, .05, 0], rock=[1.4, 0, 2.6], period=5.5), solid=True)
hull = lambda u, v, k: ((u - .5) * 2 * 1.35 * .5 * math.sin(math.pi * min(1, v * .94 + .06)) ** .55 * k, .62 - .62 * (1 - abs(2 * u - 1) ** 2.4) * k + .16 * (2 * v - 1) ** 2, (v - .5) * 3.6)
boat.sheet(lambda u, v: hull(1 - u, v, 1), 12, 14, "hull")
boat.sheet(lambda u, v: tuple(a * b + c for a, b, c in zip(hull(u, v, .94), (1, 1, .97), (0, .03, 0))), 12, 14, "deck")
for zz in (-.8, .15, 1.0):
    boat.box((1.05, .05, .28), (0, .42, zz), "deck", bevel=.012)
for zz in (-.8, .15):
    r.spot("seat", (4.95 + zz * .14, -.4, 9.1 + zz), (0, 8, 0), name="thwart", on="boat", text="Sit in the boat")
coil = r.part("pier_things", solid=True)
for (x, z) in ((2.5, 2.3), (-2.8, 7.4)):
    for k in range(5):
        coil.tube([(x + math.cos(j / 16 * 6.283) * (.27 - k * .012), .03 + k * .05, z + math.sin(j / 16 * 6.283) * (.27 - k * .012)) for j in range(17)], .027, "rope", seg=6)
for x, z, s, y in ((2.75, 3.4, .6, 11), (2.35, 3.95, .45, -14), (2.7, 3.45, .4, 30)):
    top = .6 if s == .4 else 0
    coil.box((s, s * .85, s), (x, top + s * .425, z), "deck", (0, y, 0), bevel=.015)
    for k in (-1, 1):
        coil.box((s * 1.03, .06, s * 1.03), (x, top + s * .425 + k * s * .33, z), "oxide_paint", (0, y, 0), bevel=.01)
for i, (x, y, z) in enumerate([(-1.75, .745, 5.4), (-2.2, .745, 4.95), (-2.1, .745, 5.55)]):
    m = r.part("grog", (x, y, z), edible=dict(drink=True, stages=[f"grog_dry{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Grog"))
    f.mug(m, (0, 0, 0), "bell_brass", .1, .042, yaw=70 * i, drink="walnut")
    e = r.part("grog_dry", (x, y, z), loose=True)
    f.mug(e, (0, 0, 0), "bell_brass", .1, .042, yaw=70 * i)
weed = r.part("seagrass", lm=.1)
for i in range(40):
    w, off = edge(rng.uniform(0, 17))
    s = rng.choice((-1, 1))
    zz = rng.uniform(0, 17)
    flora.tuft(weed, (edge(zz)[1] + s * (edge(zz)[0] + rng.uniform(.3, 2)), -1.5, zz), rng.uniform(.7, 1.3), leafy, blades=6, colour="#12484a", tip="#3fae93")

f.home_mat(r, (0, .02, 1.7), 0, "velvet_blue", "bell_brass")
r.spawn((0, .05, 1.7), 0)
r.spot("sound", (0, -1, 9), clip="loop_sea", volume=.5, reach=40, near=14)
r.spot("sound", (4.8, 0, 9), clip="loop_wind", volume=.18, reach=30, near=8, pitch=.8)
r.spot("bits", (0, 1.5, 9), of="fireflies", size=[16, 4, 20], colour="#7fe8ff", rate=5)
r.spot("probe", (0, 1.8, 8), size=[60, 20, 60], open=True)
r.air(ambient="#6a5f8e", fog="#3d2f55", density=.013, bounds=((0, 3, 8.5), (16, 12, 24)))
# On the landing: rope, coiled by somebody who knows how, and a ring for people who fall off buildings.
p = r.part("porch_rope", (-1.38, 0, -.50), porch=True, solid=True)
p.tube([(math.cos(k * .42) * (.21 - .0006 * k), .035 + .0013 * k * 1.15, math.sin(k * .42) * (.21 - .0006 * k)) for k in range(112)], .030, "rope", seg=6)
p.curve([(.18, .17, .06), (.34, .10, .02), (.42, .03, -.16), (.34, .03, -.30)], .030, "rope", seg=6, steps=4)
b = r.part("porch_ring", (1.38, .33, -.42), (-14, 0, 0), porch=True, touch=dict(sounds=["squeak", "bell_deep"], volume=.3))
for k in range(8):
    a0 = k / 8 * 6.2832
    b.tube([(math.cos(a0 + j / 6 * .7854) * .25, math.sin(a0 + j / 6 * .7854) * .25, 0) for j in range(7)], .075, "stripe" if k % 2 else "cream", seg=10, caps=False)
r.spot("bunny", (2.8, .03, 3.4), (0, -140, 0))
r.save()
