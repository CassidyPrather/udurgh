"""Cor's room: a nest high in an old tree. Whoever lives here comes and goes by the balcony, and not on foot."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell, window

r = Room("CorsNest", seed=21)
rng = r.random
leafy = flora.foliage(r, sway=.07)
r.mat("sky_canopy", shader="Sky", props={
    "_Top": "#5f9fae*1.0", "_Middle": "#a9cfae*1.1", "_Low": "#ecdca0*0.95", "_Curve": 1.2, "_BakeBoost": 1.1,
    "_Clouds": "#fff8dc*1.0@0.6", "_CloudScale": 1.6, "_CloudSpeed": .012})
r.mat("trunk", "#fff0d8", tex="bark", tile=1.7, gloss=.15, relief=1.4)
r.mat("twig", "#c79f74", tex="cedar", tile=.8, gloss=.15)
r.mat("twig_pale", "#c4a47a", tex="cedar", tile=.8, gloss=.15)
r.mat("boards_old", "#a98660", tex="planks", tile=2.1, gloss=.3, relief=1.2)
r.mat("shingle", "#b39c74", tex="planks_dark", tile=1.4, gloss=.15)
r.mat("feather", "#ffffff", gloss=.35, wrap=.7, twosided=True)
r.mat("cloth_", "#ffffff", tex="cloth", tile=.5, gloss=.08, wrap=.7)
r.mat("green_paint", "#3c6b4c", tex="planks", tile=1.6, gloss=.35)
r.mat("map", tex="treemap_x", gloss=.12, twosided=True)
r.mat("book", "#ffffff", tex="cloth", tile=.4, gloss=.2)
r.mat("blade", "#c8d0d6", metal=1, gloss=.82)
r.mat("gourd", "#d98a35", gloss=.45)
r.mat("gourd_in", "#f2c777", gloss=.2)
r.mat("valley", "#7f9a58", tex="grass", tile=5, gloss=.05)
r.mat("amber_lamp", "#a87a3a", glow="#ffb35a", power=1.05)

N = 11
C0 = (0, 4.55)
R = 4.62
a0 = math.radians(-90 - 180 / N)
plan = [(C0[0] + math.cos(a0 + 2 * math.pi * i / N) * R * (1 + .05 * math.sin(i * 2.3)), C0[1] + math.sin(a0 + 2 * math.pi * i / N) * R * (1 + .04 * math.sin(i * 1.7))) for i in range(N)]
# The front edge has to be the wall the door is in.
plan[0], plan[1] = (-1.75, 0), (1.75, 0)
TR = (2.1, 5.3)
roof_h = lambda x, z: 5.7 - .54 * math.hypot(x - .3, z - 4.8) + .07 * math.sin(math.atan2(z - 4.8, x - .3) * 5)
eave = lambda x, z: min(3.72, roof_h(x, z) + .03)
ln = lambda i: math.dist(plan[i], plan[(i + 1) % N])
holes = {i: [(.14, ln(i) - .14, 0, 2.95)] for i in (5, 6)}
holes[4] = [(.14, ln(4) - .14, .85, 2.7)]
holes[7] = [(.14, ln(7) - .14, .85, 2.6)]
holes[2] = [(.6, 1.9, 1.15, 2.35)]
holes[9] = [(.5, 1.7, 1.2, 2.3)]
shell(r, plan, eave, "boards_old", "boards_old", "shingle", holes, ceiling=False)
r.doorframe("trunk", "twig_pale")
rf = r.part("roof")
for flip in (0, 1):
    rf.sheet(lambda u, v: (lambda a, d: (.3 + math.cos(a) * d, roof_h(.3 + math.cos(a) * d, 4.8 + math.sin(a) * d) + .1 * flip, 4.8 + math.sin(a) * d))(2 * math.pi * (u if flip == 0 else -u), .05 + 5.45 * v), 44, 9, "shingle")
frame = r.part("branches", solid=True)
for i, p in enumerate(plan):
    if i in (0, 1):
        continue
    x, z = p
    q = roof_h(x, z)
    frame.curve([(x * 1.02, -.6, z), (x + rng.uniform(-.06, .06), 1.5, z + rng.uniform(-.06, .06)), (x, q, z), (.3 + (x - .3) * .55, roof_h(.3 + (x - .3) * .55, 4.8 + (z - 4.8) * .55) - .1, 4.8 + (z - 4.8) * .55), (.35, 5.45, 4.85)],
                [.15, .12, .11, .085, .06], "trunk", seg=8, steps=4)
for i in range(2, N):
    a, b = plan[i], plan[(i + 1) % N]
    n = 7
    frame.curve([(a[0] + (b[0] - a[0]) * k / n, eave(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) - .05 + rng.uniform(-.04, .04), a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)], .075, "trunk", seg=7, steps=2)
# The tree itself comes up through the floor and goes out through the roof, and was here first.
tr = r.part("old_tree", (TR[0], 0, TR[1]), solid=True)
def trunk(u, v):
    a, y = 2 * math.pi * u, -5 + 13 * v
    rad = .56 + .45 * math.exp(-max(0, y + .3) * 1.6) * (y > -.6) + (.12 if y < -.6 else 0)
    rad *= 1 + .11 * math.sin(a * 5 + y * .5) + .05 * math.sin(a * 11 - y)
    return (math.cos(a) * rad + .12 * math.sin(y * .6), y, math.sin(a) * rad + .1 * math.cos(y * .5))
tr.sheet(trunk, 34, 40, "trunk")
for a, y, L in ((200, 2.7, 1.7), (80, 3.2, 1.5), (310, 2.3, 1.2)):
    q = math.radians(a)
    tr.curve([(math.sin(q) * .4, y, math.cos(q) * .4), (math.sin(q) * L * .6, y + .35, math.cos(q) * L * .6), (math.sin(q + .3) * L, y + .95, math.cos(q + .3) * L)], [.17, .11, .05], "trunk", seg=8)
for k in range(4):
    y = 1.35 + .17 * k
    tr.tube([(-.70 + .02 * k, y + .1, .22 - .06 * k), (-.68, y - .13, -.02 - .06 * k)], .012, "ink", seg=4)
over = r.part("overgrowth", lm=.25)
P = lambda i, f_, y, out=.06: (lambda q: (q[0], y, q[1]))(along(plan[i], plan[(i + 1) % N], ln(i) * f_, out))
for i in (2, 3, 4, 5, 6, 7, 8, 9, 10):
    for k in range(3 if i in (4, 5, 6, 7) else 2):
        f0 = rng.uniform(.05, .95)
        e = eave(*(lambda q: (q[0], q[2]))(P(i, f0, 0)))
        d = rng.uniform(.5, 1.0) if i in (5, 6) else rng.uniform(.8, 2.1)
        flora.vine(over, [P(i, f0 - .1, e - .05), P(i, f0, e - .2, .12), P(i, f0 + .04, e - d * .6, .10), P(i, f0 + rng.uniform(-.1, .1), e - d, .07)], leafy, stem="twig", spacing=.10, size=.17, colour="#386f33", tip="#9cc25a")
for k in range(5):
    a = k * 1.25
    pts = [(TR[0] + math.cos(a + h * .9) * (.66 + .5 * math.exp(-h * 1.7)), h, TR[1] + math.sin(a + h * .9) * (.66 + .5 * math.exp(-h * 1.7))) for h in [i * .55 for i in range(8)]]
    flora.vine(over, pts, leafy, stem="twig", spacing=.13, size=.18, colour="#3c7a38", tip="#a6c862")
for (x, z) in ((TR[0] - .9, TR[1] - .75), (TR[0] + .2, TR[1] - 1.1), (3.3, 2.3), (-3.75, 6.3)):
    flora.fern(over, (x, 0, z), rng.uniform(.45, .7), leafy, colour="#2f6b38", tip="#9ac25c")
for i in range(9):
    a = i * .9
    flora.mushroom(over, (TR[0] - .65 + .09 * i * math.cos(a), .02, TR[1] - .85 - .05 * i * math.sin(a)), rng.uniform(.07, .16), "gourd", "white")

# The nest. It is a bed the way a harbour is a car park.
nx, nz = -1.95, 5.35
nest = r.part("nest", (nx, 0, nz), solid=True)
for i in range(120):
    a, span = rng.uniform(0, 6.283), rng.uniform(.7, 1.6)
    lay = rng.random()
    rad = 1.22 + .20 * math.sin(lay * math.pi) + rng.uniform(-.1, .12)
    y0, y1 = .06 + .54 * lay + rng.uniform(-.06, .06), .06 + .54 * lay + rng.uniform(-.09, .14)
    pts = [(math.cos(a + span * t) * (rad + .07 * math.sin(t * 9 + i)), y0 + (y1 - y0) * t, math.sin(a + span * t) * (rad + .07 * math.sin(t * 9 + i)) * .92) for t in (0, .33, .66, 1)]
    nest.tube(pts, [.017, .023, .021, .008], "twig" if i % 3 else "twig_pale", seg=5)
nest.lathe([(1.36, 0), (1.42, .3), (1.24, .55), (1.12, .40), (1.0, .34)], (0, 0, 0), "twig", 26, caps=False, scale=(1, 1, .92), wobble=.12)
nest.lathe([(1.12, .30), (1.0, .37), (.6, .345), (0, .36)], (0, 0, 0), "teddy", 26, caps=False, scale=(1, 1, .92), wobble=.1)
for i, (x, z, c, s, y) in enumerate([(-.62, .35, "#7a4a33", .56, 40), (-.72, -.18, "#cfa75c", .46, 80), (-.28, .66, "#4d7a55", .5, 10), (.18, .74, "#e8dcc0", .42, -14)]):
    nest.box((s, s * .92, .2), (x, .40 + s * .38, z), "cloth_", (-28, y + 180, 6 * (-1) ** i), bevel=.085, segments=3, colour=c)
nest.sheet(lambda u, v: (-.35 + 1.55 * u, .42 + .05 * math.sin(u * 9 + v * 4) + .16 * max(0, u - .72) * 5 * (.7 + .3 * math.sin(v * 5)), -.78 + 1.0 * v + .1 * math.sin(u * 7)), 24, 16, "cloth_", both=True,
           colour=lambda c: ("#35604a", "#d8c594", "#a8502f")[int((c.x * 4.4 + c.z * 2.2 + 40)) % 3])


def feather(p, at, rot, L, base, tip, bend=.25):
    m = place(at, rot)
    def pt(u, v):
        w = L * .15 * math.sin(math.pi * min(1, v * .86 + .1)) ** .7 * (1 - .55 * v)
        return tuple(m @ Vector(((u - .5) * 2 * w, -bend * L * v * v - abs(u - .5) * w * .5, L * v)))
    p.sheet(pt, 2, 7, "feather", colour=lambda c: mix(base, tip, min(1, max(0, (m.inverted() @ c).z / L * 1.7 - .35 + .22 * math.sin((m.inverted() @ c).z / L * 26)))))
    p.tube([tuple(m @ Vector((0, .002, -L * .16))), tuple(m @ Vector((0, .003 - bend * L * .2, L * .45))), tuple(m @ Vector((0, .002 - bend * L * .9, L * .95)))], [.0045, .003, .001], "white", seg=4)


FE = (("#e9dcc0", "#6b4a34"), ("#c98f4e", "#4a2f24"), ("#5f8f7d", "#22403d"), ("#f4ead6", "#b06a3c"))
fl = r.part("shed_feathers")
for i in range(17):
    a, d = rng.uniform(0, 6.283), rng.uniform(.9, 1.6)
    onrim = i < 9
    x, z = nx + math.cos(a) * (1.24 if onrim else d + .7), nz + math.sin(a) * (1.12 if onrim else d + .4)
    if not onrim and (abs(x) > 3.4 or z > 8.4):
        continue
    feather(fl, (x, .60 if onrim else .012, z), (-38 if onrim else -1, rng.uniform(0, 360), rng.uniform(-9, 9)), rng.uniform(.24, .42), *FE[i % 4], bend=.25 if onrim else .02)
for i in range(3):
    g = r.part("quill", (nx + (.25, .45, .1)[i], .47, nz + (-.2, .12, .3)[i]), (0, 40 * i, 0), grab=dict(name="A very large feather", mass=.1, floats=True, tags_out=["Brush"]), touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35))
    feather(g, (0, 0, -.1), (0, 0, 0), .5, *FE[i], bend=.1)
for x, z, y, t in ((-.35, -.1, 60, True), (.3, .3, -150, True)):
    r.spot("seat", (nx + x, .44, nz + z), (0, y, 0), name="nest", lie=t, text="Settle in")

# A wall for the things that were won, and shelves for the things that were merely found.
def sword(p, at, rot, L, w, hilt, gem):
    m = place(at, rot)
    q = lambda x, y, z=0: tuple(m @ Vector((x, y, z)))
    p.box((w, L, .012), q(0, L / 2 + .02), "blade", rot, bevel=.005, taper=.55)
    p.box((w * .55, w * 1.3, .012), q(0, L + .02 + w * .1), "blade", rot, bevel=.005, taper=.02)
    p.curve([q(-w * 2.2, .05), q(-w, .0), q(w, .0), q(w * 2.2, .05)], .013, hilt, seg=7)
    p.tube([q(0, 0), q(0, -.19)], .015, "leather", seg=7)
    p.ball(.024, q(0, -.205), gem, seg=10)


wall_i = 3
for k, (f_, y, t, L, w, h_, g_) in enumerate(((.32, 1.42, -24, .82, .055, "brass", "cherry"), (.55, 1.40, 6, 1.02, .07, "iron", "green_paint"), (.78, 1.46, 27, .66, .045, "brass_dull", "glass_amber"))):
    if k == 0:
        r.mat("cherry", "#a3202a", gloss=.9)
    x, z, yaw = along(plan[wall_i], plan[wall_i + 1], ln(wall_i) * f_, .06)
    s = r.part("sword", (x, y, z), (0, yaw, t), grab=dict(name="Sword", mass=1.2, still=True, tags_out=["Weapon", "DamageSharp"], sounds=["metal_0", "metal_1", "metal_2"], tip=[0, L * .7, 0], radius=.2, home_after=30), turned=True)
    sword(s, (0, 0, 0), (0, 0, 0), L, w, h_, g_)
    pegs = r.part("pegs")
    for s_ in (-1, 1):
        px, pz, _ = along(plan[wall_i], plan[wall_i + 1], ln(wall_i) * f_ - .05 * s_, 0)
        qx, qz, _ = along(plan[wall_i], plan[wall_i + 1], ln(wall_i) * f_ - .05 * s_, .1)
        pegs.tube([(px, y - .035, pz), (qx, y - .015, qz)], .011, "twig_pale", seg=6)
# Something to try them on.
gp = r.part("gourd", (1.55, 3.35, 7.55), swing=dict(sounds=["wood_0", "wood_1"], volume=.4, stiffness=10, damping=.6, push=22, limit=35, size=[.34, .5, .34], at_local=[0, -1.55, 0]))
gp.tube([(0, 0, 0), (0, -1.28, 0)], .008, "twig_pale", seg=5)
gp.lathe([(0, -1.86), (.13, -1.84), (.185, -1.7), (.16, -1.54), (.075, -1.42), (.085, -1.34), (.05, -1.28), (0, -1.27)], (0, 0, 0), "gourd", 16)
for k in range(3):
    gp.tube([(.18, -1.62 - k * .05, -.04), (.17, -1.67 - k * .05, .06)], .005, "gourd_in", seg=4)
wf = r.part("window_frames")
window(wf, plan[2], plan[3], holes[2][0], "twig_pale", (2, 1), sill=.08)
window(wf, plan[9], plan[10], holes[9][0], "twig_pale", (2, 2), sill=.08)
sh = r.part("shelves", solid=True)
for k, (y, f0, f1) in enumerate(((1.05, .1, .92), (1.52, .22, .86), (1.98, .12, .7))):
    x0, z0, yaw = along(plan[8], plan[9], ln(8) * (f0 + f1) / 2, .15)
    L = ln(8) * (f1 - f0)
    sh.box((L, .04, .27), (x0, y, z0), "twig_pale", (0, yaw, (-1.6, 1.2, -.8)[k]), bevel=.012)
    for s_ in (-.38, .38):
        x1, z1, _ = along(plan[8], plan[9], ln(8) * (f0 + f1) / 2 + s_ * L, .02)
        x2, z2, _ = along(plan[8], plan[9], ln(8) * (f0 + f1) / 2 + s_ * L, .24)
        sh.curve([(x1, y - .22, z1), (x1, y - .06, z1), (x2, y - .03, z2)], .016, "twig", seg=6)
S8 = lambda f_, y, out=.15: (lambda q: (q[0], y, q[1]))(along(plan[8], plan[9], ln(8) * f_, out))
yw8 = along(plan[8], plan[9], 0)[2]
f.books(sh, S8(.27, 1.065), .55, "book", rng, yw8, .2, .15)
f.books(sh, S8(.66, 1.54), .42, "book", rng, yw8, .19, .14)
f.bottle(sh, S8(.36, 1.545), .22, "glass_amber")
f.bottle(sh, S8(.43, 1.545), .17, "glass_blue")
for i, q in enumerate(((.52, 1.075, .11, "#8fb9c9"), (.60, 1.075, .08, "#e4d6b4"), (.25, 2.0, .1, "#cfe0c4"))):
    sh.ball(q[2] * .62, S8(q[0], q[1] + q[2] * .7), "feather", (1, 1.3, 1), 12, colour=q[3])
sh.ball(.075, S8(.44, 2.08), "brass", seg=14)
sh.lathe([(.05, 0), (.055, .01), (.01, .03), (.01, .06)], S8(.44, 1.99), "brass", 12)
for i in range(4):
    k_ = r.part("trinket", S8(.72 + .045 * i, 1.09), grab=dict(name="Something shiny", mass=.1, sounds=["tink_0", "tink_1"]), touch=dict(sounds=[f"tink_{i % 3}"], volume=.4))
    (k_.ball(.028, (0, .028, 0), "brass", seg=10) if i % 2 else k_.lathe([(.0, 0), (.022, .02), (.0, .055)], (0, 0, 0), ("glass_blue", "glass_amber")[i // 2], 6))

# The green dresser; one of its drawers never did shut.
dx, dz, dy = along(plan[9], plan[10], ln(9) * .52, .27)
dr = r.part("dresser", (dx, 0, dz), (0, dy, 0), solid=True)
dr.box((1.15, .78, .46), (0, .48, 0), "green_paint", bevel=.02)
dr.box((1.24, .045, .52), (0, .895, .01), "twig_pale", bevel=.012)
for s_ in (-1, 1):
    for z in (-.17, .17):
        dr.tube([(s_ * .5, .12, z), (s_ * .53, 0, z * 1.2)], [.035, .022], "twig", seg=7)
for row in range(3):
    for s_ in (-1, 1):
        if row == 1 and s_ == 1:
            continue
        dr.box((.51, .21, .025), (s_ * .275, .24 + .245 * row, .235), "green_paint", bevel=.012)
        dr.ball(.018, (s_ * .275, .24 + .245 * row, .262), "brass", seg=9)
dr.box((.51, .21, .025), (.275, .485, .40), "green_paint", (0, 4, 0), bevel=.012)
dr.box((.48, .16, .18), (.275, .47, .31), "twig", (0, 3, 0), bevel=.005)
dr.sheet(lambda u, v: (.1 + .3 * u, .58 + .03 * math.sin(u * 9) - .34 * max(0, v - .45), .27 + .2 * min(1, v * 1.6)), 10, 8, "cloth_", both=True, colour="#a8502f")
dm = place((dx, 0, dz), (0, dy, 0))
lm = r.part("dresser_lamp", tuple(dm @ Vector((-.36, .92, .0))), lamp=dict(bulb="amber_lamp", light=dict(colour="#ffb657", power=5, reach=5.5, at=[0, .2, 0])))
lm.lathe([(.07, 0), (.075, .012), (.02, .03), (.015, .09)], (0, 0, 0), "twig", 12)
lm.lathe([(.06, .09), (.085, .16), (.08, .26), (.05, .32), (0, .33)], (0, 0, 0), "amber_lamp", 9, smooth=False)
r.light(tuple(dm @ Vector((-.36, 1.25, .2))), "#ffb657", 2.6, 6, bulb=.12)
mp = r.part("map_on_wall")
x, z, yaw = along(plan[10], plan[0], ln(10) * .5, .035)
mp.sheet(lambda u, v: (lambda q: (q[0], 1.18 + 1.02 * v + .02 * math.sin(u * 5), q[1]))(along(plan[10], plan[0], ln(10) * .5 - .72 + 1.44 * u, .03 + .05 * (abs(2 * u - 1) ** 5) * (1 - v) + .012 * math.sin(v * 8 + u * 5))), 14, 10, "map", both=True, uv_scale=(1, 1))
for s_ in (-1, 1):
    q = along(plan[10], plan[0], ln(10) * .5 + s_ * .64, .05)
    mp.ball(.014, (q[0], 2.14, q[1]), "brass", seg=8)

# The balcony, which is the front door as far as the occupant is concerned.
bal = r.part("balcony", solid=True)
B = lambda i: (0 + math.cos(math.radians(i)) * 3.05, 9.0 + math.sin(math.radians(i)) * 2.75)
bal.prism([(-2.75, 8.55), (2.75, 8.55)] + [B(a) for a in range(0, 181, 15)], .16, (0, -.17, 0), "boards_old")
line = [B(a) for a in range(-6, 187, 12)]
bal.curve([(x, 1.02 + .05 * math.sin(i * 1.9), z) for i, (x, z) in enumerate(line)], .052, "trunk", seg=7, steps=3)
bal.curve([(x, .5 + .06 * math.sin(i * 2.6), z) for i, (x, z) in enumerate(line)], .024, "twig", seg=6, steps=2)
for i, (x, z) in enumerate(line):
    if i % 2 == 0:
        bal.curve([(x, -.5, z), (x + rng.uniform(-.05, .05), .4, z), (x, 1.1, z)], [.06, .05, .035], "trunk", seg=7, steps=2)
    if i < len(line) - 1:
        x2, z2 = line[i + 1]
        r.collider((math.dist((x, z), (x2, z2)) + .1, 2.4, .1), ((x + x2) / 2, 1.0, (z + z2) / 2), (0, math.degrees(math.atan2(-(z2 - z), x2 - x)), 0))
for i in range(1, len(line) - 1, 1):
    x, z = line[i]
    x2, z2 = line[i + 1]
    flora.vine(over, [(x, 1.08, z), ((x + x2) / 2, .98 + rng.uniform(-.1, .1), (z + z2) / 2), (x2, 1.05, z2)], leafy, stem="twig", spacing=.12, size=.17, colour="#3f7d3a", tip="#b2cf67")
    if i % 2:
        flora.vine(over, [(x, 1.0, z), (x * 1.02, .4, z + .05), (x * 1.0, -.5, z + .1)], leafy, stem="twig", spacing=.12, size=.11, colour="#34702f", tip="#94bd55")
# A perch, out past the rail, worn smooth.
bal.curve([(1.7, .1, 11.1), (1.9, 1.3, 11.9), (1.2, 1.62, 12.6), (-.2, 1.55, 12.9)], [.11, .09, .075, .06], "trunk", seg=8)
for k in range(5):
    bal.tube([(.9 - .16 * k, 1.665, 12.62 + .02 * k), (.88 - .16 * k, 1.60, 12.76 + .02 * k)], .007, "ink", seg=4)
hc = r.part("hanging_perch", (-1.6, 3.3, 8.0), swing=dict(sounds=["creak_0", "creak_1"], volume=.3, stiffness=8, damping=.4, push=9, limit=14, size=[.9, .4, .9], at_local=[0, -2.3, 0]))
for s_ in (-1, 1):
    hc.tube([(0, 0, 0), (s_ * .42, -2.32, 0)], .012, "twig_pale", seg=5)
hc.curve([(-.58, -2.30, 0), (0, -2.36, .03), (.58, -2.30, 0)], .045, "trunk", seg=8)
r.spot("seat", (-1.6, .98, 8.0), (0, 0, 0), name="hanging_perch", on="hanging_perch", text="Perch")
wc = r.part("bone_chime", (2.35, 3.0, 8.35), swing=dict(sounds=["wood_0", "wood_1", "tink_0"], volume=.5, stiffness=15, damping=.7, push=26, limit=26, margin=.06))
wc.tube([(-.16, -.25, 0), (.16, -.22, 0)], .014, "twig_pale", seg=6)
wc.tube([(0, 0, 0), (0, -.24, 0)], .003, "ink", seg=4)
for i in range(5):
    wc.tube([(-.13 + .065 * i, -.24, 0), (-.13 + .065 * i, -.42, 0)], .002, "ink", seg=3)
    feather(wc, (-.13 + .065 * i, -.42 - .02 * (i % 2), 0), (88, 0, 0), .24, *FE[i % 4], bend=.02)

# All the rest of the forest.
can = r.part("canopy", lm=.1)
for i in range(38):
    a = math.radians(rng.uniform(-35, 215))
    d = rng.uniform(10.5, 24)
    x, z = math.cos(a) * d, 5 + math.sin(a) * d
    y = rng.uniform(-6, 2.2) - 1.5 * (math.sin(a) > .75) + d * .06
    rad = rng.uniform(1.4, 2.9)
    flora.puff(can, (x, y, z), rad, leafy, count=95, heart=.6, colour=("#3d7434", "#547f33", "#2f6a43")[i % 3], tip=("#b4cc5a", "#d6cf6a", "#8ec062")[i % 3], size=.46, squash=.62)
    if i % 3 == 0:
        can.curve([(x, y - 9, z), (x + .3, y - 3, z), (x, y, z)], [.5, .34, .2], "trunk", seg=7, steps=3)
for (x, y, z, rad) in ((3.2, 6.6, 5.8, 1.5), (-.4, 7.4, 6.2, 1.5), (1.4, 7.0, 3.2, 1.3), (4.6, 3.9, 8.3, 1.5), (-4.3, 4.2, 7.8, 1.5)):
    flora.puff(can, (x, y, z), rad, leafy, count=80, colour="#447a34", tip="#c0d062", size=.36, squash=.5)
ground_ = r.part("valley", lm=.1)
flora.ground(ground_, (90, 90), "valley", lambda x, z: -13 + 2.5 * flora.bumps(x, z, .06, 4) + .10 * max(0, math.hypot(x, z - 12) - 14), 26, (0, 0, 12))
r.sky(44, "sky_canopy", .7, (0, -4, 8))
r.light((-14, 17, 26), "#ffe0a0", 26, 60, bulb=1.4)
r.light((-.3, 3.2, 3.4), "#ffd29a", 5.5, 10, bulb=.5)
r.light((-1.6, 2.6, 6.6), "#fff0c4", 5, 8, bulb=.6)
r.light((2.6, 2.4, 2.4), "#ffd29a", 4, 7, bulb=.4)
ln_ = r.part("lantern", (-.35, 4.6, 3.35), swing=dict(sounds=["wood_0"], volume=.3, stiffness=16), lamp=dict(bulb="amber_lamp", light=dict(colour="#ffbf6e", power=6, reach=7, at=[0, -1.55, 0])))
ln_.tube([(0, 0, 0), (0, -1.3, 0)], .008, "twig", seg=5)
for i in range(8):
    a = i / 8 * 6.283
    ln_.curve([(0, -1.28, 0), (math.sin(a) * .17, -1.44, math.cos(a) * .17), (math.sin(a) * .13, -1.68, math.cos(a) * .13), (0, -1.74, 0)], .007, "twig_pale", seg=4, steps=3)
ln_.ball(.095, (0, -1.52, 0), "amber_lamp", (1, 1.15, 1), 12)
f.home_mat(r, (0, .005, 1.3), 0, "velvet_green", "twig_pale")
r.spawn((0, .03, 1.3), 0)
r.spot("bits", (0, 3, 9.5), of="leaves", size=[9, 6, 7], rate=2)
r.spot("bits", (0, 2, 5), of="motes", size=[7, 3, 8], rate=9)
r.spot("sound", (0, 4, 9), clip="loop_leaves", volume=.5, reach=26, near=8)
r.spot("sound", (0, 3, 13), clip="loop_wind", volume=.22, reach=30, near=8)
r.spot("probe", (0, 1.7, 4.3), size=[9.6, 6, 9.6])
r.spot("probe", (0, 1.8, 10), size=[40, 26, 34], open=True)
r.air(ambient="#7f8a62", fog="#cfd9a4", density=.017, bounds=((0, 2, 6), (11, 9, 14)))
# On the landing: somebody was carrying these and got distracted.
p = r.part("porch_books", (-1.40, 0, -.50), porch=True, solid=True)
y = 0
for k in range(6):
    t_, w = rng.uniform(.03, .055), rng.uniform(.19, .26)
    p.box((w, t_, w * .72), (rng.uniform(-.02, .02), y + t_ / 2, rng.uniform(-.02, .02)), "book", (0, rng.uniform(-25, 25), 0), bevel=.004, colour=("#7a3b2e", "#2f5a48", "#b98a3a", "#33507a", "#6b4a78", "#a9502f")[k])
    y += t_
n = r.part("porch_nest", (-1.40, y, -.50), porch=True)
for k in range(46):
    a, q = k * 2.4, .13 + .022 * math.sin(k * 5)
    n.tube([(math.cos(a) * q, .02 + .012 * (k % 5), math.sin(a) * q), (math.cos(a + .7) * (q + .02), .035 + .013 * (k % 5), math.sin(a + .7) * (q + .02))], .005, "twig" if k % 3 else "twig_pale", seg=4)
for a in (0, 2.1, 4.2):
    n.ball(.035, (math.cos(a) * .045, .045, math.sin(a) * .045), "feather", (1, 1.25, 1), seg=10, colour="#bfe0da")
r.spot("bunny", (-2.4, .01, 3.0), (0, 110, 0))
r.save()
