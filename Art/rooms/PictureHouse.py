"""A small picture house. The rows gave up on being rows; what is on the screen here is on every other
screen in the building too, and the sound follows whoever is watching."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell
r = Room("PictureHouse", seed=24)
rng = r.random

r.mat("plum", "#3a1f33", tex="plaster", tile=2.6, gloss=.15)
r.mat("midnight", "#141a33", tex="plaster", tile=3, gloss=.1)
r.mat("pile", "#5b2436", tex="carpet", tile=1.4, gloss=.04)
r.mat("drape", "#8c2338", tex="cloth", tile=.9, gloss=.18, wrap=.6, twosided=True)
r.mat("drape_gold", "#c08a3c", tex="cloth", tile=.5, gloss=.4, wrap=.5, twosided=True)
r.mat("sofa_red", "#9b2f3f", tex="cloth", tile=.5, gloss=.15, wrap=.6)
r.mat("sofa_teal", "#1f5b63", tex="cloth", tile=.5, gloss=.15, wrap=.6)
r.mat("ochre", "#c98f3a", tex="cloth", tile=.5, gloss=.12, wrap=.6)
r.mat("shell_glass", "#d9b98a", gloss=.6, glow="#ffb869", power=.85)
r.mat("star", "#60594a", glow="#ffe9c0", power=1.0)
r.mat("corn", "#f4e3b0", gloss=.3, wrap=.5)
r.mat("corn_dark", "#e0b860", gloss=.3, wrap=.5)
r.mat("stripe", "#c23b3b", gloss=.35)
r.mat("tub", "#f1e8d6", gloss=.35)
r.mat("beam", shader="Beam", props={"_Color": "#c8b8e8*0.10"})

plan = [(3.0, 0), (6.6, 2.6), (7.3, 8.2), (6.0, 13.6), (-5.6, 14.0), (-7.2, 9.0), (-6.4, 3.0), (-2.8, 0)]
h = lambda x, z: 5.7 - .028 * x * x + .25 * math.sin(z * .3)
shell(r, plan, h, "plum", "pile", "midnight", skirting="brass_dull")
r.doorframe("walnut", "brass")

# The screen, and the wall it hangs in.
SW, SH_, SY, SZ = 7.2, 4.05, 3.05, 13.05
r.part("picture", (0, SY, SZ), (0, 180, 0), loose=True, lm=0, screen=dict(light=dict(colour="#c79ac0", power=14, reach=15, bulb=1.4, at=[0, 0, 1.4]))).card(SW, SH_, (0, 0, 0), "screen")
back = r.part("proscenium", solid=True)
back.box((SW + .3, SH_ + .3, .1), (0, SY, SZ + .07), "black", bevel=.01)
back.prism([(-5.4, 11.95), (-3.2, 11.45), (3.4, 11.5), (5.6, 12.05), (5.6, 13.6), (-5.4, 13.6)][::-1], .62, (0, 0, 0), "walnut", bevel=.03)
back.tube([(-5.35, .60, 11.95), (-3.2, .60, 11.44), (3.4, .60, 11.49), (5.55, .60, 12.03)], .03, "brass", seg=8)
for s in (-1, 1):
    # A deco arch either side, no two ribs alike.
    for k in range(4):
        w = .22 - .035 * k
        back.box((w, 5.1 - .22 * k, .24 - .04 * k), (s * (SW / 2 + .33 + .26 * k), 2.55 - .11 * k, SZ - .02 + .03 * k), ("brass", "walnut", "brass_dull", "walnut")[k], (0, s * (3 + 4 * k), s * (.6 * k)), bevel=.02)
for s in (-1, 1):
    d = r.part("drape", (s * 4.35, .62, 12.55), loose=False, touch=dict(sounds=["cloth_0", "cloth_1", "rustle_0"], volume=.4))
    def fold(u, v, s=s):
        x = s * ((u - .5) * 1.7 * (1 - .28 * math.sin(math.pi * min(1, v * 1.35)) * (1 - u if s > 0 else u)))
        return (x, 4.7 * v, .13 * math.sin(u * 37 + 1.3 * v) * (.55 + .45 * (1 - v)) - .10 * math.sin(math.pi * v))
    d.sheet(fold, 60, 10, "drape", both=False)
    d.tube([fold(k / 30, .34) for k in range(31)], .035, "drape_gold", seg=6)
val = r.part("valance")
def swag(u, v):
    x = (u - .5) * 11.2
    q = abs(math.sin(u * math.pi * 5))
    return (x, 5.42 - (.42 + .36 * q) * v, 12.18 + .05 * math.sin(u * 160) * v - .10 * q * v - .02 * x * x * .3)
val.sheet(swag, 120, 5, "drape")
val.tube([swag(k / 120, 1) for k in range(121)], .028, "drape_gold", seg=5)

# Somewhere to be. A sunken sort of nest in the middle that is not actually sunken, and sofas behind it.
CX, CZ = .2, 7.9
nest = r.part("nest", (CX, 0, CZ), solid=True, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.25, size=[4.2, .5, 3.2], at=[0, .3, 0]))
def rim(k, n=40):
    a = k / n * 2 * math.pi
    return (math.cos(a) * 2.55 * (1 + .06 * math.sin(3 * a)), .24 + .03 * math.sin(5 * a), math.sin(a) * 1.75 * (1 + .08 * math.cos(2 * a)))
nest.tube([rim(k) for k in range(41)], .27, "sofa_teal", seg=12)
nest.sheet(lambda u, v: (math.cos(2 * math.pi * u) * 2.5 * v, .20 + .05 * math.sin(v * 9 + 5 * u), -math.sin(2 * math.pi * u) * 1.72 * v), 28, 6, "ochre")
for i in range(11):
    a = i * 2.39
    q = .35 + .55 * (i / 11) ** .6
    f.cushion(nest, (math.cos(a) * 2.1 * q, .34 + .03 * (i % 3), math.sin(a) * 1.4 * q), .46 + .1 * (i % 3), ("sofa_red", "drape_gold", "sofa_teal", "velvet_blue", "ochre")[i % 5], (70 + rng.uniform(-25, 15), rng.uniform(0, 360), 0))
for x, z in ((-.9, 7.5), (.35, 7.2), (1.4, 7.7)):
    r.spot("seat", (x, .36, z), (0, 0, 0), name="nest", lie=True)
dk = r.part("balcony", solid=True)
for s, pts in ((-1, [(-6.7, 3.3), (-2.1, 3.9), (-1.75, 5.6), (-6.95, 5.9)]), (1, [(6.75, 3.1), (2.0, 3.6), (1.9, 5.3), (6.95, 6.0)])):
    dk.prism(pts if s < 0 else pts[::-1], .36, (0, 0, 0), "walnut", bevel=.025)
    top = [(x * .985, .375, z) for x, z in (pts[1], pts[2], pts[3])]
    dk.tube(top, .02, "brass", seg=6)
    a, b = pts[1], pts[2]
    dk.box((.42, .18, 1.0), ((a[0] + b[0]) / 2 - s * .22, .09, (a[1] + b[1]) / 2), "walnut", (0, s * 8, 0), bevel=.015)
for (x, z, yaw, w, c) in ((-3.9, 4.75, 8, 2.2, "sofa_red"), (4.15, 4.55, -11, 2.2, "sofa_teal")):
    f.sofa(r.part("sofa", (x, .36, z), (0, yaw, 0), solid=True), (0, 0, 0), 0, w, c, "brass")
    for dx in (-.6, 0, .6):
        r.spot("seat", tuple(place((x, .36, z), (0, yaw, 0)) @ Vector((dx, .46, .02))), (0, yaw, 0), name="sofa")
for x, z, c, y in ((-4.6, 8.6, "ochre", 24), (4.7, 8.9, "sofa_red", -28), (-3.6, 10.1, "sofa_teal", 18)):
    b = r.part("beanbag", (x, 0, z), solid=True, touch=dict(sounds=["cloth_1"], volume=.25))
    b.lathe([(.40, 0), (.56, .13), (.52, .34), (.33, .54), (.1, .64), (0, .65)], (0, 0, 0), c, 22, wobble=.14)
    r.spot("seat", (x, .35, z), (0, y, 0), name="beanbag", lie=True)

# Popcorn. The cart does not stop.
ct = place((-2.55, 0, 2.05), (0, 62, 0))
c = r.part("cart", (-2.55, 0, 2.05), (0, 62, 0), solid=True)
c.box((.92, .55, .56), (0, .60, 0), "stripe", bevel=.03)
for k in range(5):
    c.box((.07, .50, .575), (-.36 + .18 * k, .60, 0), "tub", bevel=.004)
for s in (-1, 1):
    for z in (-.2, .2):
        c.tube([(s * .40, .33, z), (s * .42, .02, z * 1.1)], .022, "brass", seg=8)
        c.tube([(s * .42, .88, z * 1.25), (s * .42, 1.62, z * 1.25)], .016, "brass", seg=8)
c.tube([(-.62, .34, .30), (.62, .34, .30)], .012, "brass", seg=6)
c.lathe([(.62, 0), (.60, .05), (.30, .26), (.06, .34), (.05, .42), (0, .44)], (0, 1.62, 0), "stripe", 8)
c.box((.80, .02, .50), (0, .885, 0), "steel", bevel=.004)
def heap(u, v):
    a = 2 * math.pi * u
    return (math.cos(a) * .36 * v, .90 + .24 * (1 - v ** 2) + .018 * math.sin(a * 9 + v * 14), -math.sin(a) * .22 * v)
c.sheet(heap, 30, 7, "corn", colour=lambda p: "#fff6d8" if math.sin(p.x * 90) * math.sin(p.z * 80) > 0 else "#e8c878")
for i in range(46):
    a, q = rng.uniform(0, 6.28), rng.uniform(.1, 1) ** .6
    c.ball(rng.uniform(.012, .019), (math.cos(a) * .35 * q, .905 + .24 * (1 - q * q) + .008, math.sin(a) * .21 * q), "corn" if i % 4 else "corn_dark", seg=5, rough=.4)
g = r.part("cart_glass", (-2.55, 0, 2.05), (0, 62, 0), loose=True, touch=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.3, size=[.9, .75, .56], at=[0, 1.25, 0]))
for (x, z, w, y) in ((0, .25, .82, 0), (0, -.25, .82, 0), (.42, 0, .48, 90), (-.42, 0, .48, 90)):
    g.box((w, .72, .006), (x, 1.25, z), "glass_clear", (0, y, 0), bevel=0)
r.spot("bits", tuple(ct @ Vector((0, 1.30, 0))), of="snow", size=[.5, .5, .25], rate=.10)
r.spot("sender", tuple(ct @ Vector((0, 1.1, 0))), tags=["Hot"], radius=.25)
r.light(tuple(ct @ Vector((0, 1.5, 0))), "#ffc774", 1.5, 3.6, bulb=.08)
def tub(p, full):
    p.lathe([(.045, 0), (.062, .13), (.058, .13), (.044, .02)], (0, 0, 0), "tub", 18)
    for k in range(6):
        a = k / 6 * 6.283
        p.box((.022, .124, .002), (math.cos(a) * .0545, .066, math.sin(a) * .0545), "stripe", (0, 90 - math.degrees(a), 0), bevel=0)
    if full:
        for i in range(26):
            a, q = i * 2.4, (i / 26) ** .5
            p.ball(.0135, (math.cos(a) * .05 * q, .132 + .028 * (1 - q * q), math.sin(a) * .05 * q), "corn" if i % 4 else "corn_dark", seg=5, rough=.4)
for i, (x, y, z) in enumerate([tuple(ct @ Vector((-.30 + .2 * k, .895, .40))) for k in range(4)]):
    sh_ = r.part("shelf" if i == 0 else "shelf_", (x, .872, z), (0, 62, 0))
    sh_.box((.2, .02, .16), (0, 0, -.02), "steel", bevel=.004)
    n = "" if i == 0 else f"_{i + 1}"
    p = r.part("popcorn", (x, .885, z), (0, i * 33, 0), edible=dict(stages=[f"popcorn_low{n}"], returns=15, name="Popcorn"))
    tub(p, True)
    tub(r.part("popcorn_low", (x, .885, z), (0, i * 33, 0), loose=True), False)

# Light: shells up the walls, on one switch, and a ceiling that remembers being outdoors.
shells = []
for i, (e, s_, y) in enumerate(((1, 2.6, 2.5), (1, 4.8, 2.62), (5, 1.6, 2.55), (5, 4.4, 2.45), (6, 2.2, 2.6), (0, 2.2, 2.52))):
    x, z, yaw = along(plan[e], plan[(e + 1) % len(plan)], s_, .03)
    shells.append((x, y, z, yaw))
for i, (x, y, z, yaw) in enumerate(shells):
    p = r.part("shell", (x, y, z), (0, yaw, 0))
    for k in range(9):
        a = math.radians(-64 + 16 * k)
        L = .34 + .10 * math.cos(a)
        p.sheet(lambda u, v, a=a, L=L: (math.sin(a) * L * v + math.cos(a) * (u - .5) * .10 * v, math.cos(a) * L * v - math.sin(a) * (u - .5) * .10 * v, .05 + .14 * math.sin(v * 1.9) + .012 * math.cos((u - .5) * 3)), 3, 6, "shell_glass", both=True)
    p.ball(.05, (0, 0, .07), "brass", seg=10)
    r.light(tuple(place((x, y, z), (0, yaw, 0)) @ Vector((0, .45, .32))), "#ffbe82", 6.0, 8, bulb=.2)
st = r.part("stars", lm=0)
for i in range(130):
    x, z = rng.uniform(-5.4, 5.4), rng.uniform(1.4, 11.2)
    if abs(x) > 2.7 + z * .75:
        continue
    st.ball(rng.uniform(.008, .022), (x, h(x, z) - .035, z), "star", seg=4)
r.part("beam", (0, 0, 0), loose=True, lm=0).sheet(lambda u, v: (0 + (u - .5) * (.1 + 5.5 * v), 4.55 - 1.4 * v, 1.2 + 10.4 * v), 2, 8, "beam", both=True)
pj = r.part("projector", (0, 4.62, .62), (0, 0, 0), touch=dict(sounds=["click", "metal_1"], volume=.3))
pj.box((.42, .34, .5), (0, 0, 0), "ink", (4, 3, 0), bevel=.03)
pj.cyl(.08, .16, (0, -.03, .26), "brass", seg=16, rot=(94, 0, 0))
for s, q in ((.10, .20), (-.16, .16)):
    pj.cyl(q, .04, (.18, .26, s), "steel", seg=24, rot=(0, 0, 90), bevel=.004)
pj.tube([(0, .17, 0), (0, .75, -.1)], .025, "ink", seg=8)
r.spot("sound", (0, 4.6, .7), clip="loop_hum", volume=.10, reach=7, near=1, pitch=1.7)
r.light((0, 4.4, 8), "#7f8ccc", 8, 14, bulb=.8)
r.light((0, 1.0, 11.3), "#ffb066", 1.8, 5, bulb=.4)

r.spot("controls", (2.62, 1.42, 6.62), (32, 24, 0), width=1.15)
post = r.part("lectern", (2.62, 0, 6.70), solid=True)
post.tube([(0, 0, .02), (.02, .7, .02), (0, 1.30, 0)], .03, "brass", seg=10)
post.lathe([(.22, 0), (.20, .03), (.05, .07)], (0, 0, 0), "brass_dull", 20)
post.box((1.24, .40, .03), (0, 1.40, .0), "walnut", (32, 24, 0), bevel=.012)

r.spot("bunny", (-5.3, 0, 11.0), (0, 140, 0))
r.spot("bunny", (4.15, .82, 4.4), (0, 0, 0))
r.spot("bunny", (.9, .62, 12.0), (0, 175, 0))
f.home_mat(r, (0, .005, 1.25), 0, "drape", "brass_dull")
r.spawn((0, .03, 1.3), 0)
r.spot("bits", (0, 3, 7), of="motes", size=[9, 4, 9], rate=8)
r.spot("probe", (0, 2.2, 6.6), size=[14.6, 5.9, 14.2], centre=[0, .75, .4])
r.air(ambient="#6e5c78", bounds=((0, 2.8, 7), (14.8, 6.2, 14.4)))

# On the landing: a rope that is not keeping anybody out, and a tub somebody dropped.
v = r.part("rope", porch=True)
for x in (-1.62, -1.18):
    v.lathe([(.12, 0), (.11, .02), (.02, .05), (.018, .84), (.035, .87), (.03, .92), (0, .94)], (x, 0, -.55), "brass", 14)
v.curve([(-1.62, .82, -.55), (-1.40, .52, -.60), (-1.18, .82, -.55)], .02, "drape", seg=7, steps=8)
t = r.part("dropped", (1.36, .05, -.62), (0, 30, 88), porch=True)
tub(t, False)
fl = r.part("spill", (1.36, 0, -.62), porch=True)
for i in range(18):
    a, q = i * 2.4, .05 + .22 * (i / 18)
    fl.ball(.013, (-.12 + math.cos(a) * q, .012, math.sin(a) * q), "corn" if i % 4 else "corn_dark", seg=5, rough=.4)
r.save()
