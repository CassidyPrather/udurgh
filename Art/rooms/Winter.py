"""What stands in the middle of the commons for Christmas. When the season turns, make another of
these and name it in Assets/Udurgh/World/world.json; nothing else has to change."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
from kit import Room, mix, place
from mathutils import Vector
from usagi import bunny, star

r = Room("Winter", seed=25)
r.rig["dressing"] = True
rng = r.random
fir = flora.foliage(r, "fir", sway=.012)
r.mat("bauble", "#ffffff", gloss=.9, metal=.75)
r.mat("fairy_warm", "#fff0cf", glow="#ffc56e", power=1.0, gloss=.4)
r.mat("star_gold", "#ffe2a0", glow="#ffb84a", power=.85, gloss=.5)
r.mat("plush", "#ffffff", tex="teddy", tile=.3, gloss=.05, wrap=.6)
r.mat("ceri_pink", "#ff9fc0", tex="cloth", tile=.4, gloss=.1, wrap=.6)
r.mat("paper", "#ffffff", gloss=.35)
r.mat("ribbon", "#ffffff", gloss=.7, twosided=True)
r.mat("skirt", "#7d1f2b", tex="cloth", tile=.8, gloss=.1, wrap=.6)
r.mat("bauble_glass", "#ffd9e4", shader="Glass", alpha=.42)

H, S = 9.3, 2.75
t = r.part("tree", (0, .32, 0), thin=True, lm=0, loose=True)
flora.conifer(t, (0, 0, 0), H, S, fir, tiers=21, boughs=15, colour="#1d4a34", tip="#3f7d54", bare=.105)
# The low boughs are the ones people stand next to, so they get twigs.
for i in range(150):
    h = H * (.105 + .27 * (i / 150))
    a, k = i * 2.39996, S * (1 - (h / H - .105) / .895) ** .8 * rng.uniform(.42, .98)
    x, y, z = math.sin(a) * k, h - k * .30 + rng.uniform(-.10, .06), math.cos(a) * k
    for s in (-1, 0, 1):
        flora.leaf(t, (x, y, z), (rng.uniform(-22, 26), math.degrees(a) + s * 38 + rng.uniform(-10, 10), rng.uniform(-24, 24)), rng.uniform(.30, .46), .15, fir, "#1f4f38", tip="#5b9a63", sway=.5, cell=flora.FIR)
reach = lambda h: max(.05, S * max(0, 1 - (h / H - .105) / .895) ** .8)

pot = r.part("tub", (0, 0, 0), solid=True)
pot.lathe([(.62, 0), (.68, .05), (.60, .12), (.66, .5), (.74, .56), (.74, .62), (.66, .62), (.64, .54), (0, .54)], (0, 0, 0), "deco_blue_gloss", 28)
for y, rad in ((.07, .70), (.53, .725)):
    pot.lathe([(rad, y - .02), (rad + .018, y), (rad, y + .02)], (0, 0, 0), "brass", 28, caps=False)
sk = r.part("skirt")
sk.sheet(lambda u, v: (math.cos(2 * math.pi * u) * (.7 + 1.0 * v) * (1 + .03 * math.sin(u * 63) * v), .16 * (1 - v) ** 2 + .012 + .012 * math.sin(u * 63) * v, -math.sin(2 * math.pi * u) * (.7 + 1.0 * v) * (1 + .03 * math.sin(u * 63) * v)), 72, 5, "skirt")
sk.lathe([(1.68, .012), (1.73, .035), (1.68, .05)], (0, 0, 0), "plush", 48, caps=False)

# Lights in one long string, bottom to top, on one switch.
ff = r.part("tree_lights", (0, .32, 0), lamp=dict(bulb="fairy_warm", handle=.1, notap=True, size=[1.2, .6, 1.2], at_local=[0, 1.0, 0], light=dict(colour="#ffcf94", power=9, reach=11, at=[0, 3.6, 0], bulb=1.2)))
N = 330
for i in range(N):
    f = i / N
    h = H * (.12 + .84 * f ** 1.15)
    a = f ** .8 * 11.5 * 2 * math.pi + rng.uniform(-.08, .08)
    k = reach(h) * rng.uniform(.86, 1.02)
    ff.ball(.026 if f < .7 else .021, (math.sin(a) * k, h - k * .30 + rng.uniform(-.05, .05), math.cos(a) * k), "fairy_warm", seg=5)

# Baubles. The high ones are one object; the ones in reach hang by themselves and ring.
COL = ("#c23343", "#d9a64e", "#1f5f86", "#efe6d2", "#2f7d63", "#e58fb0")
hi = r.part("baubles", (0, .32, 0), loose=True)
n = 0
for i in range(150):
    f = i / 150
    h = H * (.15 + .78 * f)
    a = i * 2.39996
    k = reach(h) * rng.uniform(.80, 1.0)
    y = h - k * .34
    x, z = math.sin(a) * k, math.cos(a) * k
    rad = rng.uniform(.045, .085) * (1 - .35 * f)
    c = COL[i % 6]
    if y < 1.75 and n < 16:
        n += 1
        if n % 5 == 0:
            b = r.part("glass_bauble", (x, .32 + y, z), shatter=dict(open=True, count=22, blow=.6, mends=30))
            b.ball(.10, (0, -.13, 0), "bauble_glass", seg=16)
            b.cyl(.02, .03, (0, -.045, 0), "brass", seg=8)
            continue
        b = r.part("bauble", (x, .32 + y, z), swing=dict(sounds=[f"chime_{n % 6}", "tink_1"], volume=.3, stiffness=26, damping=1.1, push=40, limit=40, margin=.05), loose=True)
        b.tube([(0, 0, 0), (0, -.06, 0)], .0025, "brass", seg=4, caps=False)
        b.ball(.085, (0, -.14, 0), "bauble", seg=16, colour=c)
        b.cyl(.017, .022, (0, -.066, 0), "brass", seg=8)
    else:
        hi.ball(rad, (x, y - rad, z), "bauble", seg=10, colour=c)
for i in range(26):
    f = (i + .5) / 26
    h = H * (.2 + .7 * f)
    a = i * 2.39996 + 1.1
    k = reach(h) * .95
    star(hi, (math.sin(a) * k, h - k * .3 - .1, math.cos(a) * k), (0, math.degrees(a), rng.uniform(-12, 12)), .085, "star_gold", .04)

# Ceri asked to be on top of the tree. Pixel was supposed to. Here we are.
top = r.part("ceri", (0, .32 + H - .10, 0), (0, -90, 0), idle=dict(rock=[0, 7, 0], period=9), touch=dict(sounds=["chime_5", "chime_2"], volume=.6, burst="stars", count=30, reach=30, radius=.8, at_local=[0, .5, 0]))
top.lathe([(.02, -.16), (.16, -.06), (.20, .03), (.10, .06)], (0, 0, 0), "brass", 18)
bunny(top, (0, .04, 0), 0, .74, "#ffffff")
star(top, (0, .58, -.26), (0, 0, 8), .50, "star_gold", .10, .46)
star(top, (.235, .42, .235), (-10, 0, -12), .13, "star_gold", .05)
for s in (-1, 1):
    top.sheet(lambda u, v: (s * .17 * u, .445 + (v - .5) * (.03 + .13 * u), .225 + .03 * math.sin(math.pi * u)), 5, 4, "ceri_pink", both=True)
top.ball(.028, (0, .445, .245), "ceri_pink", seg=8)
r.light((0, H + 2.2, 0), "#ffd9a0", 1.6, 5, bulb=.5)

# Presents, a few of them light enough to carry off.
def present(p, at, size, yaw, paper, ribbon):
    m = place(at, (0, yaw, 0))
    w, h, d = size
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    p.box((w, h, d), q(0, h / 2, 0), "paper", (0, yaw, 0), bevel=.006, colour=paper)
    p.box((w * 1.012, h * 1.008, min(w, d) * .13), q(0, h / 2, 0), "ribbon", (0, yaw, 0), bevel=0, colour=ribbon)
    p.box((min(w, d) * .13, h * 1.008, d * 1.012), q(0, h / 2, 0), "ribbon", (0, yaw, 0), bevel=0, colour=ribbon)
    for a in (35, 145, 215, 325):
        c, s = math.cos(math.radians(a + yaw)), math.sin(math.radians(a + yaw))
        L = min(w, d) * .32
        p.curve([(q(0, h, 0)[0], at[1] + h, q(0, h, 0)[2]), (at[0] + c * L * .7, at[1] + h + L * .55, at[2] + s * L * .7), (at[0] + c * L, at[1] + h + L * .2, at[2] + s * L), (at[0], at[1] + h + .004, at[2])], min(w, d) * .035, "ribbon", seg=4, steps=3, colour=ribbon)


PAPER = (("#a83240", "#efe6d2"), ("#1f5f86", "#d9a64e"), ("#efe6d2", "#c23343"), ("#2f7d63", "#efe6d2"), ("#e58fb0", "#ffffff"), ("#22344d", "#e58fb0"), ("#d9a64e", "#1f5b4c"))
pile = r.part("presents", solid=True)
for i in range(13):
    a = math.radians(i * 137.5 + 20)
    d = rng.uniform(1.05, 1.42)
    present(pile, (math.sin(a) * d, .06, math.cos(a) * d), (rng.uniform(.24, .5), rng.uniform(.14, .42), rng.uniform(.24, .46)), rng.uniform(0, 90), *PAPER[i % 7])
for i, a in enumerate((52, 128, 231, 309)):
    x, z = math.sin(math.radians(a)) * 1.78, math.cos(math.radians(a)) * 1.78
    g = r.part("present", (x, .03, z), (0, a * 1.7, 0), grab=dict(name="A present", free=True, mass=.5, sounds=["cloth_1", "wood_1"], volume=.4), loose=True)
    present(g, (0, 0, 0), ((.26, .2, .26), (.34, .12, .24), (.2, .3, .2), (.3, .16, .3))[i], 0, *PAPER[(i * 2 + 1) % 7])

# A train. It has been going round since the first of December.
R = 2.35
tr = r.part("track", (0, .005, 0))
for k in (-.05, .05):
    tr.lathe([(R + k - .006, 0), (R + k - .004, .028), (R + k + .004, .028), (R + k + .006, 0)], (0, 0, 0), "steel", 72, caps=False)
for i in range(72):
    a = i / 72 * 2 * math.pi
    tr.box((.17, .012, .035), (math.sin(a) * R, .006, math.cos(a) * R), "walnut", (0, math.degrees(a), 0), bevel=0)
tn = r.part("train", (0, .035, 0), idle=dict(spin=[0, 13, 0]), loose=True)


def car(k, build):
    """Things on the track, k metres behind the front, heading clockwise from above."""
    a = -k / R
    m = place((math.sin(a) * R, 0, math.cos(a) * R), (0, math.degrees(a) + 90, 0))
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    yaw = math.degrees(a) + 90
    build(q, yaw)
    for z in (-.09, .09):
        for x in (-1, 1):
            tn.lathe([(.034, 0), (.036, .008), (.03, .014), (0, .016)], q(x * .052, .034, z), "ink", 12, (0, yaw, -90 * x))


def loco(q, yaw):
    tn.box((.12, .05, .32), q(0, .075, 0), "deco_blue_gloss", (0, yaw, 0), bevel=.01)
    tn.cyl(.052, .2, q(0, .145, -.04), "deco_blue_gloss", seg=16, rot=(90, yaw, 0), bevel=.01)
    tn.lathe([(.054, 0), (.058, .01), (.054, .02)], q(0, .145, .14), "brass", 16, (90, yaw, 0))
    tn.box((.13, .15, .11), q(0, .17, -.10), "velvet_red", (0, yaw, 0), bevel=.012)
    tn.box((.16, .016, .14), q(0, .25, -.10), "ink", (0, yaw, 0), bevel=.005)
    tn.lathe([(.012, 0), (.014, .05), (.026, .08), (.02, .08)], q(0, .19, .1), "brass", 12)
    tn.ball(.02, q(0, .205, .02), "brass", seg=10)
    tn.ball(.017, q(0, .15, .172), "fairy_warm", seg=8)


def wagon(i):
    def build(q, yaw):
        tn.box((.13, .02, .26), q(0, .07, 0), "ink", (0, yaw, 0), bevel=.004)
        tn.box((.13, .08, .25), q(0, .115, 0), ("velvet_red", "verdigris_gloss", "deco_blue_gloss")[i], (0, yaw, 0), bevel=.012)
        tn.box((.012, .012, .1), q(0, .072, .17), "brass", (0, yaw, 0), bevel=0)
        if i == 1:
            bunny(tn, q(0, .13, -.02), yaw, .15, "#ffffff")
        else:
            for j in range(3):
                x, y, z = q(rng.uniform(-.02, .02), .15, -.08 + .08 * j)
                tn.box((.07, .06, .065), (x, y + .025, z), "paper", (0, rng.uniform(0, 90), 0), bevel=.003, colour=PAPER[(i + j) % 7][0])
    return build


car(0, loco)
for i in range(3):
    car(.36 + i * .33, wagon(i))
r.spot("sound", (0, .2, 0), clip="loop_hum", volume=.05, reach=5, near=1)

# Four curved benches with the ways through left open between them.
for i in range(4):
    c = math.radians(45 + 90 * i)
    b = r.part("bench", solid=True)
    seat = lambda r0, r1, y0, y1, mat, half=.56, nu=16: b.prism([(math.sin(c + half * (2 * k / nu - 1)) * r1, math.cos(c + half * (2 * k / nu - 1)) * r1) for k in range(nu + 1)] + [(math.sin(c - half * (2 * k / nu - 1)) * r0, math.cos(c - half * (2 * k / nu - 1)) * r0) for k in range(nu + 1)], y1 - y0, (0, y0, 0), mat, bevel=.012)
    seat(3.12, 3.46, 0, .36, "verdigris", .53)
    seat(3.02, 3.60, .36, .43, "walnut")
    seat(3.462, 3.475, .05, .075, "brass", .53)
    seat(3.462, 3.475, .29, .315, "brass", .53)
    seat(3.08, 3.52, .43, .49, "velvet_blue", .54)
    for k in (-.34, 0, .34):
        a = c + k
        r.spot("seat", (math.sin(a) * 3.32, .50, math.cos(a) * 3.32), (0, math.degrees(a), 0), name="bench")
r.spot("bits", (0, 6.5, 0), of="snow", size=[11, 12, 11], rate=22)
r.air(bounds=((0, 5, 0), (8, 11, 8)))
r.save()
