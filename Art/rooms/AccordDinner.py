"""Dinner for a 2014 sedan. Eight items on linen, for a guest that arrived with its headlights on.

Quantities are for the 2.4 L engine. Cars only: this menu is poisonous to people and pets."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place

from mathutils import Vector

r = Room("AccordDinner", seed=2014)
rng = r.random
r.mat("panel", "#1f4239", tex="plaster", tile=2.4, gloss=.45, relief=.4)
r.mat("floor_marble", "#8f9a94", tex="marble_black", tile=4.5, gloss=.9)
r.mat("panel_dark", "#0f221f", gloss=.55)
r.mat("ceiling", "#d8cbb2", tex="plaster", tile=3, gloss=.1)
r.mat("paint", "#9ba6b0", metal=.72, gloss=.86)
r.mat("car_glass", "#0a0e12", gloss=.96)
r.mat("tyre", "#17181a", tex="cloth", tile=.3, gloss=.2)
r.mat("chrome", "#e4e8ec", metal=1, gloss=.92)
r.mat("headlight", "#ffffff", glow="#fff3d8", power=7)
r.mat("taillight", "#5a0a0c", glow="#ff1d16", power=1.4, gloss=.8)
r.mat("shutter", "#7d8488", tex="plaster", tile=1.6, metal=.6, gloss=.5)
r.mat("cream_sauce", "#fff2cf", gloss=.6)
r.mat("oil", "#c8861d", gloss=.95, glow="#5a2f04", power=.5)
r.mat("jus", "#0b0908", gloss=.95)
r.mat("coolant", "#2b8de0", gloss=.95, glow="#1258b0", power=.9)
r.mat("red_wine_fuel", "#d8a53a", gloss=.95, glow="#7a4a08", power=.6)
r.mat("filter_paper", "#e8c98a", tex="cloth", tile=.2, gloss=.1)
r.mat("cast", "#8d8f92", metal=.9, gloss=.55)
r.mat("cherry", "#c9161c", glow="#ff2a1c", power=1.0, gloss=.9)
r.mat("herb", "#5c8a3a", gloss=.3)
r.mat("dial", "#f6ecd2", tex="dial_x", gloss=.4)
r.mat("menu", "#ffffff", tex="menu_x", gloss=.3)

W, D, H = 9.6, 13.2, 4.6
fl = r.part("floor", solid=True)
fl.box((W + 1, .2, D + 1), (0, -.1, D / 2), "floor_marble", bevel=0)
fl.lathe([(1.7, 0), (1.72, .004), (1.78, .004), (1.8, 0)], (0, .0005, 5.0), "brass", 48, caps=False)
r.wall_with_door(W, H, "panel")
walls = r.part("walls", solid=True)
# The side walls are not parallel; the far end is a little narrower, as a car would like it.
skew = .55
for s in (-1, 1):
    walls.box((.2, H, D + .4), (s * (W / 2 - skew / 2 + .1), H / 2, D / 2), "panel", (0, s * -math.degrees(math.atan(skew / D)), 0), bevel=0)
walls.box((W, .9, .2), (0, H - .45, D + .1), "panel", bevel=0)
for s in (-1, 1):
    walls.box((1.4, H, .2), (s * (W / 2 - .7), H / 2, D + .1), "panel", bevel=0)
sh = r.part("shutter", solid=True)
sh.box((W, H, .1), (0, H / 2, D + .14), "panel_dark", bevel=0)
for i in range(21):
    sh.box((W - 2.6, .165, .05), (0, .09 + i * .178, D + .02 + .02 * (i % 2)), "shutter", (8, 0, 0), bevel=.02)
cl = r.part("ceiling")
for i in range(3):
    k = 1 - i * .16
    cl.box((W * k, .12, D * k), (0, H + .04 + i * .16, D / 2), "ceiling" if i % 2 == 0 else "brass_dull", bevel=.03)
# Panelling: arches, each a little taller than the last, walking towards the guest.
trim = r.part("panelling")
for s in (-1, 1):
    for i in range(5):
        z = 1.5 + i * 2.45
        x = s * (W / 2 - skew * (z / D) - .015)
        h = 2.7 + .13 * i
        arc = [(x, .5, z - .85)] + [(x, h - .85 + .85 * math.sin(a), z - .85 * math.cos(a)) for a in [math.pi * k / 14 for k in range(15)]] + [(x, .5, z + .85)]
        trim.tube(arc, .022, "brass", seg=6)
        trim.tube([(x, .5, z - .85), (x, .5, z + .85)], .022, "brass", seg=6)
        lampz = z + 1.22
        if i < 4:
            xx = s * (W / 2 - skew * (lampz / D) - .02)
            trim.lathe([(.0, -.16), (.05, -.14), (.09, .0), (.12, .16), (.11, .16)], (xx - s * .1, 1.95, lampz), "brass", 14)
            trim.ball(.06, (xx - s * .1, 2.12, lampz), "bulb_warm", seg=12)
            r.light((xx - s * .28, 2.3, lampz), "#ffbf78", 2.6, 7)
    trim.box((.05, .16, D), (s * (W / 2 - skew / 2 - .03), .08, D / 2), "panel_dark", (0, s * -math.degrees(math.atan(skew / D)), 0), bevel=.01)
drape = r.part("drapes")
for s in (-1, 1):
    drape.sheet(lambda u, v: (s * (2.25 + u * 1.5) * (1 + .0 * v), .02 + (H - .3) * v, D - .28 - .11 * math.sin(u * 32) - .05 * math.sin(u * 13 + 1)), 60, 5, "velvet_red", both=True)
r.doorframe("panel_dark", "brass")

# The guest. Its front end faces the table.
ZC = 9.35
car = r.part("guest", (0, 0, ZC), (0, 180, 0), guest=dict(mouth=[0, .62, -2.5], needle="needle", courses=8), smooth_angle=50)
L = 4.86


def lerp_pts(pts, x):
    for (a, b), (c, d) in zip(pts, pts[1:]):
        if x <= c:
            f_ = (x - a) / (c - a)
            f_ = f_ * f_ * (3 - 2 * f_)
            return b + (d - b) * f_
    return pts[-1][1]


top = [(-2.43, .84), (-2.2, 1.0), (-1.7, 1.03), (-.8, .98), (.9, .95), (1.25, .92), (2.0, .80), (2.3, .70), (2.43, .56)]
wide = [(-2.43, .70), (-2.25, .84), (-1.6, .915), (0, .925), (1.5, .915), (2.05, .87), (2.3, .76), (2.43, .62)]
low = [(-2.43, .36), (-2.2, .24), (-1.5, .19), (1.5, .17), (2.2, .2), (2.43, .30)]


def body(u, v):
    z = -L / 2 + L * v
    a = math.pi * (1 - u)
    w, y0, y1 = lerp_pts(wide, z), lerp_pts(low, z), lerp_pts(top, z)
    c, s = math.cos(a), math.sin(a)
    x = w * math.copysign(abs(c) ** .30, c)
    y = y0 + (y1 - y0) * s ** .42
    # The shoulder crease, and a tuck under it.
    x *= 1 - .035 * max(0, (y - .74) * 5) - .03 * max(0, (.42 - y) * 5)
    return (x, y, z)


car.sheet(lambda u, v: body(u, v), 26, 34, "paint")
car.sheet(lambda u, v: tuple(p * q for p, q in zip(body(u, 1), (1, 1, 1)))[:2] + (L / 2 - .001,) if v > .5 else (body(u, 1)[0], .3, L / 2 - .001), 22, 1, "paint", both=True)
car.sheet(lambda u, v: body(u, 0)[:2] + (-L / 2 + .001,) if v > .5 else (body(u, 0)[0], .36, -L / 2 + .001), 22, 1, "paint", both=True)
roof = [(-1.95, 1.0), (-1.55, 1.12), (-.95, 1.36), (-.35, 1.455), (.15, 1.455), (.55, 1.36), (1.0, 1.10), (1.28, .93)]


def cabin(u, v, grow=0.0, lo=-1.95, hi=1.28):
    z = lo + (hi - lo) * v
    y1 = lerp_pts(roof, z)
    a = math.pi * u
    c, s = math.cos(a), math.sin(a)
    base = .80 - .10 * max(0, (abs(z + .3) - .9))
    y = .93 + max(0, y1 - .93) * s ** .55 + grow * s
    k = (y - .93) / .54
    return ((base + grow) * math.copysign(abs(c) ** .42, c) * (1 - .22 * k), y, z)


car.sheet(lambda u, v: cabin(1 - u, v), 20, 24, "car_glass")
car.sheet(lambda u, v: cabin(.83 - .66 * u, v, .008, -1.0, .5), 14, 12, "paint", both=True)
for s in (.12, .88):
    for lo, hi in ((-1.95, -.95), (.45, 1.28)):
        car.tube([cabin(s + (.05 if s < .5 else -.05) * (1 if lo > 0 else .7), v, .004, lo, hi) for v in (0, .25, .5, .75, 1)], .032, "paint", seg=6)
    car.tube([cabin(s * .4 if s < .5 else 1 - (1 - s) * .4, v, .006, -1.75, 1.15) for v in [i / 10 for i in range(11)]], .012, "chrome", seg=5)
    e = 1 if s < .5 else -1
    car.tube([(e * .80, .95, -.32), (e * .635, 1.40, -.36)], .035, "ink", seg=6)
for sx in (-1, 1):
    for z in (1.42, -1.37):
        car.cyl(.375, .2, (sx * .76, .335, z), "ink", seg=26, rot=(0, 0, 90 * sx))
        car.lathe([(.21, 0), (.30, .0), (.325, .04), (.325, .17), (.30, .21), (.21, .21)], (sx * .725, .325, z), "tyre", 28, (0, 0, -90 * sx), caps=False)
        car.lathe([(0, .15), (.05, .165), (.06, .15), (.19, .185), (.215, .19)], (sx * .725, .325, z), "chrome", 28, (0, 0, -90 * sx), caps=False)
        for k in range(10):
            a = k / 10 * 6.283
            car.tube([(sx * .895, .325 + .05 * math.cos(a), z + .05 * math.sin(a)), (sx * .91, .325 + .2 * math.cos(a + .1), z + .2 * math.sin(a + .1))], [.018, .012], "chrome", seg=5)
        arch = [(sx * (lerp_pts(wide, z) + .004), .32 + .375 * math.sin(a), z + .385 * math.cos(a)) for a in [math.pi * k / 14 for k in range(15)]]
        car.tube(arch, .018, "paint", seg=6)
    # Lamps, mirrors, door shuts.
    car.ball(.2, (sx * .64, .665, 2.22), "headlight", (.95, .32, .34), 14, (0, sx * 26, sx * -6))
    car.ball(.22, (sx * .66, .665, 2.17), "car_glass", (1.0, .36, .36), 14, (0, sx * 26, sx * -6))
    car.ball(.2, (sx * .68, .86, -2.24), "taillight", (.9, .42, .34), 14, (0, sx * -28, 0))
    car.ball(.09, (sx * .98, 1.0, .82), "paint", (1.15, .75, .55), 12)
    for z0 in (.95, -.28, -1.2):
        car.tube([body(.02 if sx > 0 else .98, .5 + z0 / L)] + [((lerp_pts(wide, z0) + .002) * sx * (1 - .03 * (y > .8)), y, z0 - .03 * y) for y in (.3, .55, .74, .92)], .0045, "ink", seg=4)
    for z0 in (.02, -1.02):
        car.tube([(sx * .922, .82, z0), (sx * .94, .825, z0 - .08), (sx * .92, .82, z0 - .17)], .012, "chrome", seg=6)
car.box((1.0, .2, .06), (0, .56, 2.40), "ink", (-8, 0, 0), bevel=.03)
for i in range(4):
    car.box((.96 - i * .05, .016, .05), (0, .64 - i * .045, 2.435 - i * .002), "chrome", bevel=.006)
car.box((1.12, .035, .06), (0, .69, 2.40), "chrome", bevel=.014)
car.box((1.3, .11, .05), (0, .32, 2.40), "ink", bevel=.03)
car.box((.32, .11, .012), (0, .42, 2.475), "white", bevel=.004)
car.text("TABLE 1", .075, (0, .42, 2.483), "ink", depth=.002)
r.collider((1.9, 1.0, 4.7), (0, .5, ZC))
r.collider((1.5, .6, 2.6), (0, 1.15, ZC + .3))
for sx in (-1, 1):
    r.light((sx * .62, .68, ZC - 2.6), "#fff0d0", 5, 11, kind="spot", rot=(6, 180 + sx * 4, 0), angle=70)

# The table: linen to the floor, and it hangs like linen.
TZ = 4.9
tb = r.part("table", (0, 0, TZ), solid=True)
tw, td, th = 3.5, 1.15, .80


def cloth(u, v):
    a = u * 2 * math.pi
    ex = lambda c, p: math.copysign(abs(c) ** p, c)
    fold = 1 + .035 * v * math.sin(a * 17) + .02 * v * math.sin(a * 29 + 2)
    return (ex(math.cos(a), .35) * tw / 2 * fold, th - (th - .02) * v, -ex(math.sin(a), .35) * td / 2 * fold)


tb.sheet(lambda u, v: cloth(1 - u, 1 - v), 150, 4, "linen")
tb.sheet(lambda u, v: (cloth(u, 0)[0] * v, th + .001, cloth(u, 0)[2] * v), 60, 3, "linen")
for i, x in enumerate((-1.05, .02, 1.1)):
    h = (.30, .36, .27)[i]
    tb.lathe([(.055, 0), (.06, .008), (.012, .03), (.010, h - .05), (.026, h - .02), (.02, h)], (x, th, .06), "brass", 16)
    y = f.candle(tb, (x, th + h - .01, .06), .012, .2, "white")
    r.spot("flame", (x, y[1], TZ + .06), name="candle", size=[.028, .075, .028], light=dict(colour="#ffb060", power=1.1, reach=3.2, bulb=.05))
    r.light((x, y[1] + .12, TZ + .06), "#ffb060", .55, 4)
for i, x in enumerate((-1.45, -.52, .52, 1.45)):
    tb.box((.2, .012, .09), (x, th + .008, -.36), "velvet_green", (0, 4 * (-1) ** i, 0), bevel=.004)
    for k, d in enumerate((-.12, .13)):
        tb.box((.014, .004, .2), (x + d, th + .004, -.32), "chrome", (0, 2 * (-1) ** k, 0), bevel=.0015)

names = []


def dish(name, x, z, food, r_=.15, rim="brass", drink=False, **kw):
    """A plate of something, and the plate after it has been."""
    n = f"dish_{name}"
    p = r.part(n, (x, th + .004, TZ + z), edible=dict(stages=[n + "_gone"], returns=25, name="", drink=drink or None, crumbs="sparks" if not drink else "drops", **kw))
    if not drink:
        f.plate(p, (0, 0, 0), r_, "white", rim)
    food(p)
    q = r.part(n + "_gone", (x, th + .004, TZ + z), loose=True)
    if drink:
        food(q, empty=True)
    else:
        f.plate(q, (0, 0, 0), r_, "white", rim)
        for k in range(5):
            q.ball(.004, (rng.uniform(-.06, .06), .013, rng.uniform(-.06, .06)), "jus", seg=6)


def steak(p):
    p.lathe([(.02, .012), (.10, .012), (.09, .015), (0, .015)], (0, 0, 0), "jus", 20, wobble=.35)
    p.tube([(math.sin(a) * .085, .036, math.cos(a) * .085) for a in [i / 12 * 2.1 - 1 for i in range(13)]], .026, "tyre", seg=8)
    for i in range(11):
        a = i / 10 * 1.9 - .9
        p.box((.05, .006, .007), (math.sin(a) * .085, .062, math.cos(a) * .085), "ink", (0, math.degrees(a) + (18 if i % 2 else -18), 0), bevel=.001)
    p.box((.022, .012, .022), (.03, .07, .075), "cream_sauce", (0, 30, 6), bevel=.004)
    p.ball(.03, (-.05, .02, .0), "cream_sauce", (1.3, .6, 1), 10, rough=.3)
    for i in range(3):
        p.box((.05, .002, .004), (.07, .02, -.05 + .012 * i), "herb", (0, 20 * i, 12), bevel=0)


def soup(p):
    p.lathe([(.05, .012), (.10, .035), (.115, .06), (.11, .06), (.095, .04)], (0, 0, 0), "white", 26, caps=False)
    p.cyl(.104, .002, (0, .049, 0), "oil", seg=26)
    p.tube([(-.02, .05, .0), (.1, .075, .02), (.19, .13, .04)], .003, "chrome", seg=5)
    p.tube([(math.cos(a) * .018 + .205, .137 + math.sin(a) * .018, .043) for a in [i / 10 * 6.283 for i in range(11)]], .004, "oil", seg=5)


def peas(p):
    p.lathe([(.05, .012), (.09, .03), (.095, .035), (.0, .02)][:3], (0, 0, 0), "white", 20, caps=False)
    for i in range(20):
        a, q = i * 2.4, .018 * math.sqrt(i)
        p.lathe([(.0125, 0), (.0125, .012), (.009, .02), (0, .022)], (math.sin(a) * q, .018 + .018 * (i < 7), math.cos(a) * q), "chrome", 6, (rng.uniform(-30, 30), a * 57, rng.uniform(-30, 30)))
    p.box((.02, .01, .02), (.005, .06, 0), "cream_sauce", (4, 20, 8), bevel=.004)


def asparagus(p):
    for i in range(4):
        x = -.045 + i * .03
        p.cyl(.0085, .045, (x, .022, -.085), "white", seg=10, rot=(90, 0, 0))
        p.cyl(.011, .014, (x, .022, -.04), "chrome", seg=6, rot=(90, 0, 0))
        p.cyl(.0075, .055, (x, .022, -.028), "cast", seg=10, rot=(90, 0, 0))
        p.curve([(x, .022, .027), (x, .022, .038), (x + .008, .022, .04)], .002, "chrome", seg=4, steps=2)
        for k in range(3):
            p.ball(.007, (x, .024, .046 + k * .011), "herb", (.9 - k * .2, .8, 1.3), 8)
    p.tube([(-.07, .034, -.02), (0, .037, -.012), (.07, .034, -.024)], .011, "cream_sauce", seg=7)


def waffles(p):
    for k in range(2):
        for i in range(15):
            p.box((.15, .026, .003), (.006 * k, .028 + .03 * k, -.07 + i * .01), "filter_paper", (20 if i % 2 else -20, 0, 0), bevel=0)
        for s in (-1, 1):
            p.box((.17, .03, .01), (.006 * k, .028 + .03 * k, s * .08), "tyre", (0, 0, 0), bevel=.003)
    p.box((.024, .012, .024), (0, .083, 0), "cream_sauce", (0, 24, 0), bevel=.004)
    p.tube([(-.05, .076, .03), (.02, .079, .0), (.09, .06, -.03), (.10, .02, -.05)], .006, "oil", seg=6)


def glass87(p, empty=False):
    p.lathe([(.034, 0), (.036, .003), (.005, .008), (.004, .085), (.02, .10), (.040, .14), (.042, .17), (.034, .205)], (0, 0, 0), "glass_clear", 20, caps=False)
    if not empty:
        p.lathe([(.004, .092), (.02, .102), (.038, .138), (.0385, .15), (0, .15)], (0, 0, 0), "red_wine_fuel", 18, caps=False)


def spritz(p, empty=False):
    p.lathe([(.03, 0), (.034, .004), (.036, .14), (.034, .14)], (0, 0, 0), "glass_clear", 18, caps=False)
    if not empty:
        p.lathe([(.029, .006), (.0325, .11), (0, .11)], (0, 0, 0), "coolant", 18)
        for k in range(3):
            p.box((.022, .022, .022), (.006 * (-1) ** k, .098 + .008 * k, .008 * (k - 1)), "glass_clear", (20 * k, 30 * k, 12), bevel=.003)
        p.tube([(.01, .02, 0), (.028, .19, .01)], .0028, "cherry", seg=5)


def torte(p):
    p.lathe([(.035, .014), (.108, .014), (.11, .02), (.11, .026), (.035, .026)], (0, 0, 0), "cast", 30, caps=False)
    p.lathe([(.035, .036), (.11, .036), (.11, .046), (.035, .046)], (0, 0, 0), "cast", 30, caps=False)
    for k in range(24):
        a = k / 24 * 6.283
        p.box((.004, .012, .06), (math.sin(a) * .07, .031, math.cos(a) * .07), "cast", (0, math.degrees(a), 0), bevel=0)
    for k in range(30):
        a = k * .42
        rr = .05 + .045 * ((k % 3) / 2)
        p.cyl(.003, .001, (math.sin(a) * rr, .0463, math.cos(a) * rr), "ink", seg=6)
    for k in range(8):
        a = k / 8 * 6.283
        p.lathe([(.012, 0), (.011, .006), (.004, .016), (0, .02)], (math.sin(a) * .092, .046, math.cos(a) * .092), "cream_sauce", 8)
    p.lathe([(.035, .03), (.04, .05), (.03, .066), (0, .072)], (0, 0, 0), "cream_sauce", 14)
    p.ball(.014, (0, .08, 0), "cherry", seg=10)


dish("steak", -1.38, -.02, steak, .16)
dish("soup", -.82, -.14, soup, .13)
dish("peas", -.44, .16, peas, .11)
dish("asparagus", -.24, -.22, asparagus, .13)
dish("waffles", .34, -.14, waffles, .14)
dish("torte", 1.44, -.04, torte, .15)
dish("glass87", .74, .1, glass87, drink=True)
dish("spritz", .86, -.24, spritz, drink=True)

# The gauge, where the guest and the kitchen can both see it.
g = r.part("gauge", (-2.95, 0, 5.9), (0, 146, 0), solid=True)
g.lathe([(.24, 0), (.25, .02), (.06, .06), (.035, .1), (.03, 1.25), (.05, 1.3)], (0, 0, 0), "brass", 20)
g.lathe([(.0, 0), (.36, 0), (.385, .02), (.385, .07), (.36, .085), (.35, .07)], (0, 1.62, -.05), "brass", 36, (90, 0, 0), caps=False)
g.sheet(lambda u, v: (math.cos(u * 2 * math.pi) * .352 * v, 1.62 + math.sin(u * 2 * math.pi) * .352 * v, .012), 40, 1, "dial", uv_all=lambda c: ((.352 - c.x) / .704, (c.y - 1.268) / .704))
m = place((-2.95, 0, 5.9), (0, 146, 0))
n = r.part("needle", tuple(m @ Vector((0, 1.56, .02))), (0, 146, 0), turned=True, loose=True)
n.box((.014, .26, .004), (0, .11, 0), "cherry", taper=.3, bevel=.001)
n.cyl(.022, .012, (0, 0, -.004), "brass", seg=14, rot=(90, 0, 0))
# The menu stands by the door, because the guest cannot hold one.
mn = r.part("menu_stand", (1.75, 0, 1.55), (0, 205, 0), solid=True)
mn.lathe([(.2, 0), (.21, .015), (.02, .04), (.016, 1.05)], (0, 0, 0), "brass", 18)
mn.box((.46, .62, .02), (0, 1.32, .02), "panel_dark", (-16, 0, 0), bevel=.006)
mn.card(.42, .58, (0, 1.32, .034), "menu", (-16, 0, 0))
# Chairs, for the staff.
ch = r.part("chairs", solid=True)
for i, (x, z, y) in enumerate(((-3.4, 1.4, 60), (-3.55, 2.6, 84), (3.5, 3.2, -80), (3.35, 7.3, -110))):
    f.chair(ch, (x, 0, z), y, "velvet_red", "brass")
    r.spot("seat", (x, .47, z), (0, y, 0), name="chair")

# A chandelier of piston rings, which is only fair.
c = r.part("chandelier", (0, H - .02, TZ - .1), swing=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.6, stiffness=12, damping=.8, push=14, limit=14, size=[1.6, .8, 1.6], at_local=[0, -1.35, 0]),
           lamp=dict(bulb="bulb_warm", notap=True, handle=.4, light=dict(colour="#ffc27a", power=9, reach=9, bulb=.4, at=[0, -1.4, 0])))
c.tube([(0, 0, 0), (0, -1.0, 0)], .012, "brass", seg=6)
for k, (rad, y) in enumerate(((.78, -1.35), (.52, -1.12), (.28, -.95))):
    c.lathe([(rad, 0), (rad, .035), (rad - .03, .035), (rad - .03, 0), (rad, 0)], (0, y, 0), "brass", 36, caps=False)
    for i in range(3):
        a = i / 3 * 6.283 + k
        c.tube([(math.sin(a) * (rad - .015), y + .03, math.cos(a) * (rad - .015)), (0, -.72, 0)], .004, "brass", seg=4)
    cnt = (12, 8, 4)[k]
    for i in range(cnt):
        a = i / cnt * 6.283
        c.lathe([(.0, -.09), (.018, -.07), (.022, -.04), (.012, 0)], (math.sin(a) * (rad - .015), y, math.cos(a) * (rad - .015)), "bulb_warm", 8)
r.light((0, H - 1.5, TZ - .1), "#ffc992", 7, 14, bulb=.5)

f.home_mat(r, (0, .005, 1.35), 0, "velvet_red", "brass_dull")
r.spawn((0, .02, 1.35), 0)
r.spot("sound", (0, 3, 6), clip="loop_hum", volume=.05, reach=14, pitch=.5)
r.spot("bits", (0, 2.2, 5), of="motes", size=[6, 3, 7], rate=6)
r.spot("probe", (0, 1.6, 5.2), size=[W, H, D + .4], centre=[0, H / 2 - 1.6, D / 2 - 5.2], resolution=256)
r.air(ambient="#6e5c4a", bounds=((0, 2.3, D / 2), (W + .4, 5, D + .6)))
# On the landing: the coat check. One tyre, folded napkin, reservation for one.
p = r.part("porch_tyre", (-1.40, 0, -.50), porch=True, solid=True)
p.lathe([(.19, .02), (.30, 0), (.33, .05), (.33, .16), (.30, .21), (.19, .19), (.185, .10), (.19, .02)], (0, 0, 0), "tyre", 30, caps=False)
p.lathe([(.19, .05), (.12, .07), (.0, .075)][::-1], (0, 0, 0), "chrome", 20, caps=False)
f.plate(p, (0, .215, 0), .20, "white", "brass")
for k in range(9):
    a = math.radians(-60 + 15 * k)
    p.sheet(lambda u, v, a=a: (math.sin(a) * .17 * v + (u - .5) * .045 * v * math.cos(a), .235 + math.cos(a) * .17 * v, (u - .5) * .02 * (1 if k % 2 else -1)), 2, 3, "linen", both=True)
s = r.part("porch_stand", (1.38, 0, -.48), porch=True)
s.lathe([(.15, 0), (.14, .02), (.02, .05), (.015, 1.0), (0, 1.0)], (0, 0, 0), "brass", 16)
s.box((.26, .34, .012), (0, 1.16, -.01), "brass", (-12, 180, 0), bevel=.005)
s.card(.22, .30, (0, 1.16, -.018), "menu", (-12, 180, 0))
r.spot("bunny", (3.4, .02, 7.4), (0, -110, 0))
r.save()
