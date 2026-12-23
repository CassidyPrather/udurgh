"""A corner of Pink Hill Zone: hills somebody wove, under the tree they wove them from. Pluck the warp."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place

r = Room("PinkHillZone", seed=12)
rng = r.random
leafy = flora.foliage(r, sway=0.05)
r.mat("sky_teal", shader="Sky", props={
    "_Top": "#2f8494*0.85", "_Middle": "#6fb7b8*0.95", "_Low": "#f3cfae*1.15", "_Curve": 1.25, "_BakeBoost": 0.62,
    "_Clouds": "#ffe9da*0.95@0.7", "_CloudScale": 1.5, "_CloudSpeed": 0.012})
r.mat("hill", "#ffffff", tex="weave", tile=5.5, gloss=0.08, relief=1.2, wrap=0.4)
r.mat("weave", "#ffffff", tex="carpet", tile=0.8, gloss=0.08, relief=1.6, wrap=0.4)
r.mat("yarn", "#ffffff", tex="cloth", tile=0.25, gloss=0.1, relief=1.5, wrap=0.6)
r.mat("bark_plum", "#a88296", tex="bark", tile=1.5, gloss=0.2)
r.mat("bark_gold", "#ffd9a0", tex="cedar", tile=1.5, gloss=0.25)
r.mat("bark_rose", "#d79a8c", tex="cedar", tile=1.3, gloss=0.25)

ROSE, WINE, BLUSH, PLUM, SAGE, GOLD = "#bf4f73", "#8a2a4a", "#dda3b0", "#5b3a63", "#94a782", "#cf9f45"
THREADS = (ROSE, WINE, GOLD, BLUSH, PLUM, "#cc4a4a", SAGE)
TREE = (1.6, 11.5)


def level(x, z):
    h = 0.9 * flora.bumps(x, z, 0.11, 2) + 0.28 * flora.bumps(x, z, 0.33, 5)
    for cx, cz, rad in ((0, 1.5, 3.4), (*TREE, 3.4), (-3.4, 7, 2.4)):
        h *= min(1, max(0, (math.hypot(x - cx, z - cz) - rad * 0.4) / rad))
    edge = max(0, math.hypot(x, z - 10) - 12)
    return h + 0.11 * edge ** 1.45


def rows(c):
    # Rows of the weaving, which follow the hill rather than the compass.
    return c.x + 0.5 * flora.bumps(c.x, c.z, 0.13, 4), c.z + c.x * 0.3 + 2.2 * flora.bumps(c.x, c.z, 0.12, 9) + c.y * 1.3


g = r.part("hills", solid=True)
flora.ground(g, (52, 52), "hill", level, 84, (0, 0, 10), uv_all=rows)
r.sky(30, "sky_teal", 0.7, (0, -2, 10))

# The door: a hut that is mostly yarn.
hut = r.part("hut", solid=True)
for i in range(15):
    w = 1.6 + 0.34 * math.sin(math.pi * (i + 1) / 17)
    y = 0.13 + i * 0.262
    c = THREADS[i % len(THREADS)]
    for s in (-1, 1):
        inner = 0.94
        if y < 3.35:
            hut.curve([(s * inner, y, -0.02), (s * w, y + .02, -0.1), (s * (w + .1), y, -0.9), (s * w * .8, y, -1.7)], 0.145, "yarn", seg=8, steps=3, colour=c)
        elif s == 1:
            k = max(.2, 1 - (y - 3.35) * 0.75)
            hut.curve([(-w * k, y, -.1), (0, y + .05, .0), (w * k, y, -.1), (w * k, y, -1.5)], 0.145, "yarn", seg=8, steps=3, colour=c)
hut.ball(0.26, (0, 4.3, -.6), "yarn", colour=GOLD)
r.doorframe("bark_gold", "brass")

# The tree: five trunks wound round one another, which is how you make rope and also this.
tx, tz = TREE
t = r.part("loom_tree", (tx, 0, tz), solid=True)
tops = []
for i in range(5):
    a0 = 2 * math.pi * i / 5
    pts, rad = [], []
    for k in range(9):
        h = k / 8
        a = a0 + h * 3.0
        spread = 1.35 * (1 - h) ** 2.2 + 0.34 + 0.45 * h ** 3
        pts.append((math.sin(a) * spread, -0.3 + h * 7.2, math.cos(a) * spread))
        rad.append(0.42 * (1 - h) ** 1.2 + 0.17)
    t.curve(pts, rad, ("bark_plum", "bark_gold", "bark_rose", "bark_plum", "bark_gold")[i], seg=9, steps=3)
    tops.append((pts[-1], a0 + 3.0))
for k in range(7):
    h = 0.6 + k * 0.62
    a = k * 1.9
    rr = 1.35 * (1 - h / 7) ** 2.2 + 0.72
    ring = [(math.sin(a + j / 12 * 6.283) * rr, h + 0.16 * math.sin(j / 12 * 6.283 + a), math.cos(a + j / 12 * 6.283) * rr) for j in range(13)]
    t.tube(ring, 0.045, "yarn", seg=6, colour=THREADS[k % len(THREADS)])
crown = r.part("crown", (tx, 0, tz), lm=0.25)
anchors = []
for i, (p0, a) in enumerate(tops):
    for b in range(3):
        ang = a + (b - 1) * 0.55 + rng.uniform(-.1, .1)
        ln = rng.uniform(3.4, 6.2)
        p1 = (p0[0] + math.sin(ang) * ln * .5, p0[1] + 0.9 + rng.uniform(-.3, .3), p0[2] + math.cos(ang) * ln * .5)
        p2 = (p0[0] + math.sin(ang) * ln, p0[1] + rng.uniform(.7, 1.9), p0[2] + math.cos(ang) * ln)
        crown.curve([p0, p1, p2], [.17, .11, .05], "bark_plum" if b % 2 else "bark_rose", seg=7, steps=4)
        anchors += [p1, p2]
        for q in (p1, p2):
            flora.puff(crown, (q[0], q[1] + .3, q[2]), rng.uniform(.85, 1.35), leafy, count=54, colour="#a02545", tip="#f06d86" if rng.random() < .75 else "#d8cf9a",
                       size=0.42, squash=0.55, cell=flora.FIR)

# The warp: threads from the branches to the hill, closer than looks sensible.
warp = r.part("warp", (tx, 0, tz), lm=0, thin=True)
for i, p in enumerate(anchors[1::2]):
    for k in range(5):
        x, z = p[0] * .9 + rng.uniform(-.55, .55), p[2] * .9 + rng.uniform(-.55, .55)
        x2, z2 = x * 1.05, z * 1.05
        warp.tube([(x, p[1] - .1, z), (x2, level(tx + x2, tz + z2) - .05, z2)], 0.009, "yarn", seg=3, caps=False, colour=THREADS[(i + k) % len(THREADS)])

# Two weavings still on it, with the tops not beaten down yet.
for n, (ang, wide, tall, cols) in enumerate([(200, 3.2, 3.0, (WINE, ROSE, GOLD)), (120, 2.6, 2.4, (PLUM, "#b85a3f", SAGE))]):
    a = math.radians(ang)
    cx, cz = tx + math.sin(a) * 4.6, tz + math.cos(a) * 4.6
    w = r.part("weaving", (cx, level(cx, cz), cz), (0, ang, 0), solid=True)
    top = lambda u: tall * (0.62 + 0.24 * math.sin(u * 7 + n * 2) + 0.14 * math.sin(u * 15 + n))
    w.sheet(lambda u, v: ((u - .5) * wide, top(u) * v, .25 * math.sin(u * 5 + v * 2)), 22, 18, "weave", both=True,
            colour=lambda c, cols=cols: cols[int((c.y * 2.6 + .5 * math.sin(c.x * 3)) % 3)])
    for i in range(23):
        u = i / 22
        w.tube([((u - .5) * wide, top(u) * .97, .25 * math.sin(u * 5 + 2)), ((u - .5) * wide * 1.02, 5.6, 0)], .008, "yarn", seg=3, caps=False, colour=THREADS[i % 7])
    w.tube([(-wide * .56, 5.62, 0), (wide * .56, 5.66, 0)], .06, "bark_gold", seg=8)
    for s in (-1, 1):
        w.tube([(s * wide * .54, -.2, 0), (s * wide * .52, 5.8, 0)], [.09, .06], "bark_gold", seg=8)

# Twelve threads strung low enough to play.
harp = r.part("harp_frame", (-3.4, 0, 7), (0, 35, 0), solid=True)
harp.curve([(-1.25, -.1, 0), (-1.4, 1.2, 0), (-1.0, 2.5, 0), (.1, 2.75, 0), (1.3, 2.05, 0)], [.13, .1, .09, .08, .06], "bark_gold", seg=9)
harp.curve([(-1.35, .16, 0), (0, .1, 0), (1.5, .2, 0), (1.3, 2.05, 0)], [.12, .11, .09, .06], "bark_plum", seg=9)
m = place((-3.4, 0, 7), (0, 35, 0))
from mathutils import Vector
for i in range(12):
    x = -1.05 + i * .2
    hi = 2.62 - .11 * max(0, i - 5) - .06 * abs(i - 5) * (i < 5)
    at = m @ Vector((x, hi, 0))
    s = r.part("string", tuple(at), (0, 35, 0), swing=dict(sounds=[f"chime_{i % 6}"], pitch=0.0 if i < 6 else 0.01, volume=.6, stiffness=420, damping=5, limit=3, push=22, burst="petals", count=3, reach=14, margin=.05))
    s.tube([(0, 0, 0), (0, -(hi - .2), 0)], .011, "yarn", seg=5, caps=False, colour=THREADS[i % 7])

# Yarn to sit on, yarn to throw.
for i, (x, z, rad) in enumerate([(-1.6, 8.8, .42), (-3.0, 9.6, .5), (-5.1, 8.7, .46), (1.2, 6.6, .4)]):
    b = r.part("pouf", (x, level(x, z), z), solid=True)
    for k in range(5):
        a = k / 5 * math.pi
        b.ball(rad, (0, rad * .55, 0), "yarn", (1, .62, 1), rot=(0, k * 36, 0), colour=THREADS[(i + k) % 7]) if k == 0 else None
        ring = [(math.cos(j / 14 * 6.283) * rad * 1.0 * math.cos(a), rad * .55 + math.sin(j / 14 * 6.283) * rad * .64, math.cos(j / 14 * 6.283) * rad * math.sin(a)) for j in range(15)]
        b.tube(ring, .035, "yarn", seg=5, colour=THREADS[(i + k + 2) % 7])
    r.spot("seat", (x, level(x, z) + rad * 1.14, z), (0, (40, 150, 100, 0)[i], 0), name="pouf")
for i in range(6):
    x, z = -1.2 + .55 * (i % 3) + rng.uniform(-.1, .1), 4.4 + .5 * (i // 3)
    b = r.part("yarn_ball", (x, level(x, z) + .14, z), grab=dict(name="Yarn", free=True, mass=.2, sounds=["cloth_0", "cloth_1"], volume=.5), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3))
    b.ball(.125, (0, 0, 0), "yarn", seg=14, colour=THREADS[i])
    for k in range(6):
        pl = place((0, 0, 0), (k * 37, k * 71, 0))
        b.tube([tuple(pl @ Vector((math.cos(j / 12 * 6.283) * .125, math.sin(j / 12 * 6.283) * .125, 0))) for j in range(13)], .012, "yarn", seg=4, colour=THREADS[i])
# Pines at the edge, going up into the light.
pines = r.part("pines", lm=.12)
for i in range(24):
    a = 2 * math.pi * i / 24 + rng.uniform(-.08, .08)
    d = rng.uniform(15.5, 20)
    x, z = math.sin(a) * d, 10 + math.cos(a) * d
    flora.conifer(pines, (x, level(x, z), z), rng.uniform(6, 13), rng.uniform(1.4, 2.4), leafy, bark="bark_rose", tiers=9, boughs=6, colour="#7f9a84", tip="#cfdcb8", bare=.22)
tufts = r.part("tufts", lm=.15)
for i in range(90):
    x, z = rng.uniform(-11, 11), rng.uniform(-1, 21)
    if math.hypot(x, z - 2) < 2.6 or math.hypot(x - tx, z - tz) < 2.2 or math.hypot(x + 3.4, z - 7) < 1.6:
        continue
    flora.tuft(tufts, (x, level(x, z) - .02, z), rng.uniform(.18, .42), leafy, blades=6, colour="#b5476b", tip="#ffd3c4")

f.home_mat(r, (0, level(0, 2.0) + .02, 2.0), 0, "velvet_red")
r.spawn((0, .05, 2.0), 0)
r.light((-11, 13, 1), "#ffcf96", 12, 48, bulb=1.2)
r.spot("bits", (0, 4, 9), of="petals", size=[18, 8, 18], rate=9)
r.spot("sound", (tx, 5, tz), clip="loop_wind", volume=.35, reach=34, near=10)
r.spot("probe", (0, 2.4, 9), size=[44, 14, 44], open=True)
for i in range(16):
    a = 2 * math.pi * (i + .5) / 16
    r.collider((5.8, 12, .4), (math.sin(a) * 14, 4, 10 + math.cos(a) * 14), (0, math.degrees(a), 0))
r.air(ambient="#a08a90", fog="#f3cfb8", density=0.021, bounds=((0, 4, 10), (30, 14, 30)))
# On the landing: a ring for whoever gets here first, and flowers that did not stay on their hill.
p = r.part("porch_ring", (-1.38, .62, -.50), porch=True, idle=dict(spin=[0, 95, 0]), touch=dict(sounds=["chime_5", "chime_3"], volume=.5, burst="stars", count=14))
p.tube([(math.cos(a) * .19, math.sin(a) * .19, 0) for a in [k / 28 * 6.2832 for k in range(29)]], .032, "brass", seg=10)
g = r.part("porch_flowers", (1.40, 0, -.50), porch=True)
flora.pot(g, (0, 0, 0), .20, .30, "deco_blue_gloss")
flora.puff(g, (0, .48, 0), .30, leafy, rng, count=44, colour="#ff8fb4", tip="#ffd9e2", size=.16)
flora.tuft(g, (.03, .28, .06), .34, leafy, rng, blades=9)
r.spot("bunny", (-4.0, level(-4.0, 9) + .01, 9), (0, 100, 0))
r.spot("bunny", (3.6, level(3.6, 13.5) + .01, 13.5), (0, -160, 0))
r.save()
