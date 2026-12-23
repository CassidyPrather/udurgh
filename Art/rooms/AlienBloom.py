"""Alien Bloom: a low tide on somewhere else. Everything here opens if you are gentle, and sulks at fire."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell, window

r = Room("AlienBloom", seed=2132)
rng = r.random
r.mat("sky_alien", shader="Sky", props={
    "_Top": "#05060f*1.0", "_Middle": "#13204a*1.0", "_Low": "#1f7a86*0.85", "_Curve": 1.4, "_BakeBoost": 2.6,
    "_Stars": "#d8f4ff*1.6", "_StarSize": 170, "_Clouds": "#7d3fa8*0.6@0.8", "_CloudScale": 1.2, "_CloudSpeed": .006,
    "_Curtain": "#38f0c8*0.55"})
r.mat("basalt", "#3b3f52", tex="cliff", tile=2.2, gloss=.5, relief=1.3)
r.mat("silt", "#4a4a68", tex="sand", tile=2, gloss=.55, trace=["#35ffd6", "#2b38d8"])
r.mat("petal", "#ffffff", gloss=.55, wrap=1, twosided=True, glow="#401030", power=.35)
r.mat("petal_edge", "#ffd3a6", gloss=.6, glow="#ff9a5c", power=.75)
r.mat("stalk", "#23675f", gloss=.55, wrap=.6, glow="#0b4a44", power=.35)
r.mat("heart", "#6d4a12", glow="#ffc65c", power=1.0)
r.mat("bead", "#0f3a44", glow="#58ffe0", power=.85)
r.mat("bead_pink", "#3a1030", glow="#ff6fc0", power=.85)
r.mat("tide", shader="Water", colour="#1d6f86", alpha=.78, props={"_Deep": "#07122c@0.95", "_WaveSize": 2.2, "_WaveHeight": .08, "_Glow": "#35ffd6*1.0", "_WaveSpeed": .2})
r.mat("frond", "#ffffff", gloss=.4, wrap=.9, twosided=True, sway=.07, glow="#06303a", power=.4)

BIG = (0.2, 8.6)
def level(x, z):
    a = math.atan2(z - 6.8, x)
    rim = 8.0 + 1.1 * math.sin(a * 3 + 1) + .7 * math.sin(a * 5)
    d = math.hypot(x, z - 6.8)
    y = .10 * flora.bumps(x, z, .5, 2) * min(1, max(0, (math.hypot(x, z - 1.5) - 1.6))) - 1.6 * max(0, (d - rim) / 2) ** 1.2
    for px, pz, pr, dp in ((-3.6, 5.2, 1.55, .55), (3.5, 6.6, 1.25, .5), (-2.4, 11.0, 1.3, .5)):
        q = math.hypot(x - px, z - pz) / pr
        y -= dp * max(0, 1 - q ** 3) if q < 1 else 0
    return y


# The ground lights up where it is trodden on, and forgets.
g = r.part("island", solid=True, trace=dict(feet=True, size=[17, 17], at_local=[0, 0, 6.8], regrow=22, pixels=768))
flora.ground(g, (30, 30), "silt", level, 74, (0, 0, 6.8), colour=lambda c: mix("#8f86b8", "#4fa39c", .5 + .5 * math.sin(c.x * .8 + c.z * .5)))
r.part("sea", (0, -.62, 8), water=dict(deep=1, volume=.5), loose=True).sheet(lambda u, v: ((u - .5) * 84, 0, (v - .5) * 84), 6, 6, "tide", uv_scale=(1, 1))
for i, (px, pz, pr) in enumerate(((-3.6, 5.2, 1.45), (3.5, 6.6, 1.15), (-2.4, 11.0, 1.2))):
    r.part("pool", (px, -.13, pz), water=dict(deep=.4, sounds=["splash_0", f"chime_{i * 2}", "splash_2"]), loose=True).lathe([(pr, 0), (0, .001)], (0, 0, 0), "tide", 28, caps=False)
rk = r.part("rocks", solid=True)
for i in range(34):
    a = rng.uniform(0, 6.283)
    d = rng.uniform(6.8, 9.2)
    x, z = math.cos(a) * d, 6.8 + math.sin(a) * d
    if math.hypot(x, z) < 2.6:
        continue
    rk.rock(rng.uniform(.35, 1.0), (x, level(x, z) - .1, z), "basalt", (1, rng.uniform(.5, 1.3), 1), .55, 2)
for px, pz, pr in ((-3.6, 5.2, 1.6), (3.5, 6.6, 1.3), (-2.4, 11.0, 1.35)):
    for k in range(13):
        a = k / 13 * 6.283 + rng.uniform(-.1, .1)
        x, z = px + math.cos(a) * pr, pz + math.sin(a) * pr
        rk.rock(rng.uniform(.13, .3), (x, level(x, z) - .02, z), "basalt", (1, .6, 1), .5, 2)
# The way back is a shell somebody left.
hut = r.part("shell", solid=True)
def nautilus(u, v):
    a = -.35 + (math.pi + .7) * u
    s = 1 + .045 * math.sin(v * 38) + .16 * v
    return (-math.cos(a) * 1.28 * s * (1 - .18 * v), max(-.3, math.sin(a) * 3.05 * (1 - .30 * v) + .72 - .2 * v), -2.6 * v - .06)
hut.sheet(lambda u, v: nautilus(u, v), 26, 30, "petal", both=True, colour=lambda c: mix("#ffe0ec", "#7f58b8", min(1, max(0, -c.z / 2.6))))
hut.tube([nautilus(i / 30, 0) for i in range(31)], .075, "petal_edge", seg=8)
hut.box((.5, 3.4, .1), (-1.05, 1.6, -.2), "basalt", bevel=.02)
hut.box((.5, 3.4, .1), (1.05, 1.6, -.2), "basalt", bevel=.02)
hut.box((2.4, .55, .1), (0, 3.40, -.2), "basalt", bevel=.02)
r.doorframe("basalt", "petal_edge")


def flower(name, at, size, n, colours, shut, open_, lean=(0, 0), big=False, note="chime_2"):
    """Petals round a heart, each hinged at its own base. Closed, they stand up and lean in."""
    x, y, z = at
    names = []
    for ring in range(2 if big else 1):
        k_ = n if ring == 0 else n - 2
        for i in range(k_):
            a = 360 * (i + .5 * ring) / k_
            ra = math.radians(a)
            rr = size * (.13 - .04 * ring)
            nm = f"{name}_petal_{ring}_{i}"
            p = r.part(nm, (x + math.sin(ra) * rr, y, z + math.cos(ra) * rr), (0, a, 0), turned=True, loose=True)
            L, W = size * (1 - .24 * ring), size * (.42 - .07 * ring)
            c0, c1, c2 = colours if ring == 0 else (colours[1], colours[2], colours[0])
            def pt(u, v, L=L, W=W):
                w = W * math.sin(math.pi * min(1, .10 + .84 * v)) ** .72
                s = (u - .5) * 2
                return (s * w, L * v * (1 - .05 * s * s) - .0, size * .16 * math.sin(v * 2.7) + s * s * w * .42 * (1 - .4 * v) * -1 + size * .02 * math.sin(v * 13) * abs(s) + size * .10 * v ** 4)
            tint = lambda c, L=L, W=W, c0=c0, c1=c1, c2=c2: mix(mix(c0, c1, min(1, max(0, c.y / L * 1.5 - .15))), c2, min(1, max(0, (c.y / L - .55) * 1.8)) * .8 + .2 * (.5 + .5 * math.sin(c.x / W * 24)))
            p.sheet(pt, 6 if big else 4, 11 if big else 7, "petal", colour=tint)
            p.tube([pt(.5 + s_ * .5, v / 12) for s_, vs in ((-1, range(1, 13)), (1, range(12, 0, -1))) for v in vs], size * .006 + .002, "petal_edge", seg=4)
            p.tube([pt(.5, v / 8) for v in range(9)], [size * .012 * (1 - v / 9) + .002 for v in range(9)], "petal_edge", seg=4)
            names.append(nm)
    h = r.part(name + "_heart", at, turned=True, loose=True)
    for i in range(34 if big else 13):
        t = (i + .5) / (34 if big else 13)
        a = i * 2.39996
        q = size * .10 * math.sqrt(t)
        h.curve([(math.cos(a) * q * .5, 0, math.sin(a) * q * .5), (math.cos(a) * q * 1.1, size * .2, math.sin(a) * q * 1.1), (math.cos(a) * q * 1.9, size * (.42 - .12 * t), math.sin(a) * q * 1.9)], size * .007 + .001, "stalk", seg=4, steps=2)
        h.ball(size * .022 + .003, (math.cos(a) * q * 1.9, size * (.42 - .12 * t), math.sin(a) * q * 1.9), "heart", seg=7)
    b = r.part(name, at, bloom=dict(petals=names, heart=name + "_heart", shut=shut, open=open_, opens=2.6 if big else 1.3, stays=16 if big else 8, sounds=[note, "rustle_0"], volume=.6, burst="petals", count=10 if big else 4,
               size=[size * 1.1, size * 1.1, size * 1.1], at_local=[0, size * .45, 0]))
    b.lathe([(size * .05, -size * .04), (size * .16, .0), (size * .15, size * .05), (0, size * .07)], (0, 0, 0), "stalk", 14)
    return b


# The one it is named for.
bx, bz = BIG
by = level(bx, bz)
root = r.part("great_stem", (bx, by, bz), solid=True)
for i in range(6):
    a = i / 6 * 6.283
    root.curve([(math.cos(a) * 2.0, -.25, math.sin(a) * 2.0), (math.cos(a + .3) * 1.05, .10, math.sin(a + .3) * 1.05), (math.cos(a + .7) * .30, .34, math.sin(a + .7) * .30), (math.cos(a + 1.3) * .14, .95, math.sin(a + 1.3) * .14)], [.05, .13, .16, .12], "stalk", seg=8, steps=5)
flower("great_bloom", (bx, by + .92, bz), 2.35, 9, ("#5d1f78", "#e0468f", "#ffb48a"), 9, 74, big=True, note="bell_deep")
r.light((bx, by + 2.6, bz), "#ff8fc0", 3.4, 10, bulb=.4)
r.spot("glow", (bx, by + 1.7, bz), colour="#ffb36a", power=3, reach=6, bulb=.3)
SMALL = [((-1.9, 3.6), .50, ("#1f5a8a", "#4fd0d8", "#e8ffd8")), ((2.0, 3.9), .62, ("#6a2a9a", "#b877ff", "#ffd0f4")), ((-5.0, 7.7), .75, ("#8a2a4a", "#ff7a5c", "#ffe08a")), ((4.9, 4.1), .55, ("#1f5a8a", "#58b8ff", "#e0f6ff")),
         ((2.7, 9.9), .7, ("#23705a", "#8af0a0", "#fff6b0")), ((-.9, 12.2), .6, ("#6a2a9a", "#ff6fc0", "#ffe0d0")), ((5.4, 8.8), .5, ("#8a2a4a", "#ff9a6c", "#fff0b0")), ((-3.0, 2.2), .42, ("#23705a", "#7ae8d0", "#f0ffe0"))]
stems = r.part("stems")
for i, ((x, z), s, c) in enumerate(SMALL):
    y = level(x, z)
    hh = s * rng.uniform(.9, 1.7)
    lx = rng.uniform(-.12, .12)
    stems.curve([(x + lx * 2, y - .1, z), (x + lx * 1.6, y + hh * .5, z + lx), (x, y + hh, z)], [s * .09, s * .06, s * .055], "stalk", seg=7)
    for k in range(3):
        a = k * 2.1 + i
        stems.sheet(lambda u, v: (x + lx * 2 + math.cos(a) * s * 1.1 * v + math.sin(a) * (u - .5) * s * .42 * math.sin(math.pi * min(1, v + .08)), y + s * .75 * math.sin(v * 2.2) * (1 - .15 * v), z + math.sin(a) * s * 1.1 * v - math.cos(a) * (u - .5) * s * .42 * math.sin(math.pi * min(1, v + .08))), 2, 7, "frond", colour="#2f8f86", sway=lambda c_: .5)
    flower("bloom", (x, y + hh, z), s, 6 + i % 3, c, 7, 70, note=f"chime_{i % 6}")
    if i < 5:
        r.light((x, y + hh + s, z), c[1], .8, 4, bulb=.12)
# Reeds that light when a hand goes by.
for i in range(26):
    a = i * 2.4
    d = 2.6 + (i % 7) * .85
    x, z = math.cos(a) * d * .95, 7.2 + math.sin(a) * d
    if math.hypot(x - bx, z - bz) < 2.2 or math.hypot(x, z - 1.4) < 1.6 or z < .6:
        continue
    pink = i % 3 == 0
    n = r.part("reed", (x, level(x, z), z), flash=dict(slot="bead_pink" if pink else "bead", colour="#ff9ad6" if pink else "#a8fff0", power=1.6, fade=2.2, sounds=[f"chime_{i % 6}"], volume=.32, size=[.42, 1.3, .42], at_local=[0, .6, 0], cooldown=.25), lm=.3)
    for k in range(4):
        t, hh = rng.uniform(0, 6.28), rng.uniform(.6, 1.35)
        q = (math.cos(t) * .16, math.sin(t) * .16)
        pts = [(q[0] * .5, -.05, q[1] * .5), (q[0], hh * .6, q[1]), (q[0] * 2.0, hh, q[1] * 2.0), (q[0] * 2.7, hh - .06, q[1] * 2.7)]
        n.curve(pts, [.014, .010, .006, .004], "stalk", seg=5, steps=3)
        n.ball(.030, pts[-1], "bead_pink" if pink else "bead", (1, 1.5, 1), 8)
fr = r.part("fronds", lm=.25)
for i in range(60):
    a, d = rng.uniform(0, 6.283), rng.uniform(4.2, 8.6)
    x, z = math.cos(a) * d, 6.8 + math.sin(a) * d
    if math.hypot(x, z) < 2.4:
        continue
    y, L, q = level(x, z), rng.uniform(.5, 1.3), rng.uniform(0, 6.283)
    c = rng.choice(("#2f9f96", "#6a4ab8", "#3f6fc8", "#a84a90"))
    fr.sheet(lambda u, v: (x + math.cos(q) * L * .55 * v ** 1.4 + math.sin(q) * (u - .5) * .16 * math.sin(math.pi * min(1, v * .9 + .1)), y + L * math.sin(v * 1.9), z + math.sin(q) * L * .55 * v ** 1.4 - math.cos(q) * (u - .5) * .16 * math.sin(math.pi * min(1, v * .9 + .1))), 1, 7, "frond",
             colour=lambda c_, c=c, y=y, L=L: mix(c, "#d8ffe8", min(1, max(0, (c_.y - y) / L)) * .55), sway=lambda c_, y=y, L=L: max(0, (c_.y - y) / L))
# Arches a long way off, and lamps that swim.
ar = r.part("far_growth", lm=.06)
for i in range(13):
    a = i / 13 * 6.283 + .2
    if abs(math.sin(a) + 1) < .1:
        continue
    d = rng.uniform(17, 27)
    x, z, hh = math.cos(a) * d, 7 + math.sin(a) * d, rng.uniform(5, 12)
    t = rng.uniform(0, 6.283)
    ar.curve([(x, -2, z), (x + math.cos(t) * 1, hh * .7, z + math.sin(t) * 1), (x + math.cos(t) * hh * .4, hh, z + math.sin(t) * hh * .4), (x + math.cos(t) * hh * .7, hh * .72, z + math.sin(t) * hh * .7)], [.7, .42, .26, .1], "stalk", seg=8)
    e = (x + math.cos(t) * hh * .7, hh * .72, z + math.sin(t) * hh * .7)
    ar.lathe([(0, -1.5), (.7, -1.25), (1.0, -.5), (.7, .2), (0, .5)], e, "petal", 12, colour=rng.choice(("#c84a9a", "#5a6ad8", "#48c8b8")))
    ar.ball(.3, (e[0], e[1] - 1.5, e[2]), "bead", seg=8)
for i in range(6):
    a = i / 6 * 6.283
    x, y, z = math.cos(a) * rng.uniform(2.6, 5.2), rng.uniform(2.0, 3.4), 7 + math.sin(a) * rng.uniform(2.6, 5.2)
    s = r.part("drifter", (x, y, z), idle=dict(bob=[.3, .22, .3], spin=[0, 14, 0], rock=[8, 0, 8], period=rng.uniform(7, 13), offset=rng.random()), flash=dict(slot="bead", colour="#c8fff4", power=1.8, fade=2.5, sounds=[f"chime_{(i * 2) % 6}"], volume=.5, burst="stars", count=8))
    s.lathe([(0, .16), (.09, .13), (.15, .04), (.17, -.04), (.13, -.02), (.0, .06)][::-1], (0, 0, 0), "petal", 14, caps=False, colour=("#ffb0dc", "#a8c8ff")[i % 2])
    s.ball(.05, (0, .03, 0), "bead", seg=9)
    for k in range(6):
        q = k / 6 * 6.283
        s.curve([(math.cos(q) * .14, -.03, math.sin(q) * .14), (math.cos(q + .4) * .15, -.22, math.sin(q + .4) * .15), (math.cos(q + .2) * .08, -.42, math.sin(q + .2) * .08)], [.006, .005, .001], "bead", seg=3, steps=3, caps=False)
r.sky(40, "sky_alien", .7, (0, -3, 7))
for x, z, y in ((-1.7, 6.3, 40), (1.9, 6.0, -35), (.3, 5.7, 5)):
    s = r.part("low_stone", (x, level(x, z), z), solid=True)
    s.rock(.42, (0, .12, 0), "basalt", (1.15, .55, 1), .25, 2)
    r.spot("seat", (x, level(x, z) + .34, z), (0, y, 0), name="low_stone")
for i in range(16):
    a = 2 * math.pi * i / 16
    r.collider((3.9, 8, .3), (math.sin(a) * 9.1, 2, 6.9 + math.cos(a) * 9.1), (0, math.degrees(a), 0))
f.home_mat(r, (0, level(0, 1.5) + .015, 1.5), 0, "velvet_blue", "petal_edge")
r.spawn((0, .06, 1.5), 0)
r.light((-3, 6, 2), "#8fb0ff", 9, 22, bulb=1.2)
r.spot("bits", (0, 2.2, 7), of="fireflies", size=[14, 4, 14], colour="#7dffe0", rate=12)
r.spot("sound", (0, 0, 14), clip="loop_sea", volume=.28, reach=30, near=10, pitch=.8)
r.spot("sound", (bx, 2, bz), clip="loop_night", volume=.25, reach=18, near=4, pitch=.7)
r.spot("probe", (0, 1.9, 6), size=[40, 20, 40], open=True)
r.air(ambient="#4a4a78", fog="#1d5668", density=.017, bounds=((0, 3, 7), (20, 10, 20)))
# On the landing: a cutting. It took.
p = r.part("porch_pot", (-1.40, 0, -.50), porch=True, solid=True)
flora.pot(p, (0, 0, 0), .20, .30, "basalt")
g = r.part("porch_bud", (-1.40, .28, -.50), porch=True, swing=dict(stands=True, stiffness=10, damping=1.0, push=11, limit=14, sounds=["chime_2", "chime_4"], volume=.4))
for k, (lean, tall) in enumerate(((.16, .62), (-.14, .46), (.03, .34))):
    z = (.02, -.05, .10)[k]
    g.curve([(0, 0, z), (lean * .3, tall * .55, z), (lean, tall, z)], [.016, .012, .010], "stalk", seg=6, steps=5)
    for j in range(6):
        a = j / 6 * 6.2832
        g.sheet(lambda u, v, a=a: (lean + math.cos(a) * math.sin(v * 2.7) * .06 + -math.sin(a) * (u - .5) * .07 * math.sin(v * math.pi) , tall - .02 + .17 * v, z + math.sin(a) * math.sin(v * 2.7) * .06 + math.cos(a) * (u - .5) * .07 * math.sin(v * math.pi)), 3, 6, "petal", both=True, colour=lambda c: ("#ff9ad0", "#8fd8ff", "#c9a2ff")[k])
    g.ball(.03, (lean, tall + .06, z), "bead", seg=10)
r.light((-1.4, .95, -.9), "#8fd8ff", .6, 2.4, bulb=.12, porch=True)
r.spot("bunny", (3.2, level(3.2, 4.4) + .02, 4.4), (0, -140, 0))
r.save()
