"""Not a place: every shared piece on one floor, to look at after changing Art/lib. Never put it in the world.

    scripts/room.sh _Showroom --faults --look --parts
    scripts/room.sh _Showroom --as-is --look --part sofa
    rm -r Assets/Udurgh/Rooms/_Showroom        when you are done
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room
from shell import along, shell, window
from usagi import bunny, star

r = Room("_Showroom", seed=3)
leafy = flora.foliage(r, sway=.05)
r.mat("plush", "#ffffff", tex="teddy", tile=.3, gloss=.05, wrap=.6)
r.mat("ceri_pink", "#ff9fc0", tex="cloth", tile=.4, gloss=.1, wrap=.6)
r.mat("book", "#ffffff", tex="cloth", tile=.4, gloss=.2)
r.mat("art", "#ffffff", tex="prints_x", relief=False)
r.mat("tea", "#7a3d17", gloss=.9)
r.mat("cap_red", "#b3372c", gloss=.5)
r.mat("wet_glass", shader="Glass", alpha=.2)
r.mat("roof_boards", "#c89f74", tex="boards", tile=1.7, gloss=.3)
r.mat("daylight", shader="Sky", props={"_Top": "#6fa3c4*1.0", "_Middle": "#b9d6dc*1.0", "_Low": "#ffe6c0*1.0", "_BakeBoost": 2.4})
r.sky(40, "daylight", .7, (0, -6, 9))

plan = [(8, 0), (9, 9), (8, 18), (-8, 18.6), (-9, 9), (-8, 0)]
h = lambda x, z: 4.4 - .1 * abs(x)
holes = {1: [(2, 5, .8, 2.8)], 2: [(3, 5, .8, 2.6), (9, 12, .6, 2.8)], 3: [(3, 6, .8, 2.8)]}
shell(r, plan, h, "ivory", "parquet", "roof_boards", holes, skirting="walnut", mats={3: "roof_boards"})
w = r.part("windows")
for i, qs in holes.items():
    for k, q in enumerate(qs):
        window(w, plan[i], plan[i + 1], q, ("deco_blue", "walnut", "oak")[i - 1], ((3, 2), (2, 1), (2, 2), (3, 2))[i + k - 1], "wet_glass")
r.doorframe("deco_blue", "brass")


def at(col, row):
    return (-6.4 + 1.6 * col, 0, 2.2 + 1.75 * row)


def show(name, col, row, up=0, **rig):
    x, y, z = at(col, row)
    return r.part(name, (x, y + up, z), **rig)


# Row 0: chairs and tables.
f.chair(show("chair", 0, 0), (0, 0, 0), 160)
f.chair(show("chair_office", 1, 0), (0, 0, 0), 20, "velvet_green", "iron")
f.stool(show("stool", 2, 0), (0, 0, 0))
f.stool(show("stool_three", 2.5, 0), (0, 0, 0), .18, .47, "velvet_red", "brass", legs=3)
f.round_table(show("round_table", 5.8, 0), (0, 0, 0), .3, .5, "walnut", "walnut", trim="brass_dull")
f.round_table(show("round_table_big", 6.8, 0), (0, 0, 0), .58, .74, "oak", "iron", trim="brass", legs=4)
f.table(show("table", 8, 0), (0, 0, 0), (1.5, .73, .68), "walnut", "walnut", yaw=80)
# Row 1: soft things.
f.sofa(show("sofa", .3, 1.2), (0, 0, 0), 160, 2.0, "velvet_blue", "brass", ("velvet_red", "ceri_pink", "velvet_green"))
f.sofa(show("armchair", 2, 1.2), (0, 0, 0), 200, 1.05, "velvet_green", "walnut")
f.sofa(show("armchair_small", 3, 1.2), (0, 0, 0), 180, .95, "velvet_red", "brass")
f.rug(show("rug", 5, 1.2, .002), (0, 0, 0), (2.0, 1.3), "velvet_green", "carpet_cream", 10)
f.rug(show("rug_plain", 6.6, 1.2, .002), (0, 0, 0), (.8, 1.2), "velvet_red")
f.rug(show("rug_round", 7.6, 1.2, .002), (0, 0, 0), .55, "velvet_blue", "carpet_cream", round_=True)
f.home_mat(r, at(4, .3), 0)
# Row 2: a long bench of small things.
b = show("bench", 1.5, 2.4)
f.table(b, (0, 0, 0), (4.2, .8, .7), "oak", "iron")
for i, (mat, drink) in enumerate((("deco_blue_gloss", "tea"), ("white", None), ("ceri_pink", "ceri_pink"))):
    f.mug(r.part("mug", (at(1.5, 2.4)[0] - 1.9 + .22 * i, .8, at(1.5, 2.4)[2] - .1)), (0, 0, 0), mat, yaw=60 + 50 * i, drink=drink)


def small(name, x, z=0, up=0):
    q = at(1.5, 2.4)
    return r.part(name, (q[0] + x, .8 + up, q[2] + z))


f.plate(small("plate", -1.15), (0, 0, 0), .13, "white", "brass")
f.bottle(small("bottle", -.85), (0, 0, 0), .28, "glass_amber", "ivory")
f.bottle(small("bottle_small", -.72, .1), (0, 0, 0), .17, "glass_blue")
f.candle(small("candle", -.5), (0, 0, 0), dish="brass")
f.candle(small("candle_thin", -.36), (0, 0, 0), .012, .2)
f.books(small("books", .1), (0, 0, 0), .6, "book", r.random)
flora.pot(small("pot", .65), (0, 0, 0), .1, .15, "copper")
flora.mushroom(small("mushroom", .9), (0, 0, 0), .16, "cap_red", "white")
bunny(small("bunny", 1.2), (0, 0, 0), 180, .25, "#ffd0df")
bunny(small("bunny_small", 1.5), (0, 0, 0), 200, .2, "#c9efe2", seg=8)
star(small("star", 1.8, 0, .085), (0, 0, 0), (0, 10, 0), .11, "brass", .06)
f.paper_fan(r, (at(1.5, 2.4)[0] + .22, .805, at(1.5, 2.4)[2] - .25), (90, 40, 0))
# Lamps, hung from a bar.
bar = show("lamp_bar", 5, 2.4)
bar.tube([(-.6, 0, 0), (-.6, 2.4, 0), (1.0, 2.4, 0), (1.0, 0, 0)], .02, "iron", 12)
x, y, z = at(5, 2.4)
f.pendant(r.part("pendant", (x, 2.38, z)), .19, .9, "brass")
f.pendant(r.part("pendant_small", (x + .6, 2.38, z)), .1, .5, "deco_blue_gloss")
f.standing_lamp(show("standing_lamp", 6.2, 2.4), (0, 0, 0))
f.standing_lamp(show("standing_lamp_tall", 6.8, 2.4), (0, 0, 0), 1.7, .2, "velvet_red", "ink")
f.bookcase(show("bookcase", 8, 2.6), (0, 0, 0), (1.3, 1.75, .3), "walnut", "book", r.random, 270, 5, 1)
f.bookcase(show("bookcase_tall", 7.6, 3.6), (0, 0, 0), (.8, 2.1, .28), "oak", "book", r.random, 180, 6, .9)
for i in range(3):
    f.cushion(show("cushion", 3.6 + .3 * i, 2.2), (0, .16, 0), .45, ("velvet_red", "velvet_green", "linen")[i], (80, 40 * i, 0))
# Row 4: plants.
for i, (name, grow) in enumerate((
        ("rubber_plant", lambda p: flora.rubber_plant(p, (0, .5, 0), 1.5, leafy, leaves=30)),
        ("palm", lambda p: flora.palm(p, (0, .5, 0), 1.9, leafy, fronds=12)),
        ("snake_plant", lambda p: flora.snake_plant(p, (0, .5, 0), 1.1, "leaf_dark", blades=14)),
        ("herb", lambda p: flora.puff(p, (0, .85, 0), .4, leafy, count=60, size=.3)),
        ("fern", lambda p: flora.fern(p, (0, .5, 0), .6, leafy)))):
    p = show(name, .2 + 1.05 * i, 4)
    flora.pot(p, (0, 0, 0), .28, .56, ("deco_blue_gloss", "verdigris_gloss", "copper")[i % 3])
    grow(p)
flora.puff(show("puff", 5.6, 4), (0, .8, 0), .8, leafy, count=90)
flora.conifer(show("conifer", 1, 6), (0, 0, 0), 3.6, .9, leafy, tiers=12)
flora.tuft(show("tuft", 2, 5), (0, 0, 0), .4, leafy)
flora.fern(show("fern_ground", 2.7, 5), (0, 0, 0), .7, leafy)
flora.mushroom(show("mushroom_big", 3.4, 5), (0, 0, 0), .3, "cap_red", "white")
q = along(plan[3], plan[4], 7.8)
flora.vine(r.part("vine"), [(q[0] + .10, 0, q[1] - .4), (q[0] + .12, .9, q[1]), (q[0] + .10, 1.7, q[1] + .3), (q[0] + .08, 2.6, q[1] + .1)], leafy)
# Row 6: bare shapes of the kit.
s = show("shapes", 6.4, 5.3)
s.box((.3, .3, .3), (0, .15, 0), "deco_blue_gloss", (0, 20, 0), bevel=.03)
s.box((.3, .3, .3), (.5, .15, 0), "walnut", taper=.6, bevel=.01)
s.cyl(.15, .3, (1.0, 0, 0), "brass", bevel=.02)
s.cyl(.1, .3, (1.4, 0, 0), "walnut", r2=.05)
s.ball(.15, (1.8, .15, 0), "copper")
s.prism([(math.cos(k) * .15, math.sin(k) * .15) for k in (math.radians(20 * i) for i in range(18))], .3, (2.2, 0, 0), "walnut", bevel=.02)
s.prism([(0, 0), (.3, 0), (.3, .1), (.1, .1), (.1, .3), (0, .3)], .25, (.0, 0, .5), "oak", bevel=.015)
s.plate([(-.15, 0), (.15, 0), (.15, .2), (0, .35), (-.15, .2)], .06, (.6, 0, .5), "oak", bevel=.01)
s.rock(.2, (1.0, .1, .6), "cobble")
s.tube([(1.3, .02, .5), (1.3, .4, .5), (1.6, .4, .5), (1.6, .02, .5)], .02, "copper")
s.curve([(1.8, 0, .5), (1.9, .4, .5), (2.1, .3, .5), (2.2, 0, .5)], .025, "brass")
s.sheet(lambda u, v: ((u - .5) * .4 + .1, .15 + .1 * math.sin(u * 6), 1.0 + (v - .5) * .4), 16, 6, "linen", thick=.02)
s.sheet(lambda u, v: ((u - .5) * .4 + .1, .2 + .0 * u, 1.5 + (v - .5) * .4), 2, 2, "walnut", thick=.03)
s.lathe([(.001, 0), (.1, 0), (.12, .1), (.05, .2), (.07, .3), (.06, .3), (.04, .2), (.105, .1), (.09, .015), (0, .012)], (.7, 0, 1.0), "verdigris_gloss")
s.box((.12, .9, .05), (1.2, .45, 1.0), "walnut", bevel=.008)
s.box((1.2, .05, .12), (1.7, .92, 1.0), "walnut", (0, 0, 0), bevel=.008)
s.box((.12, .9, .05), (2.2, .45, 1.0), "cedar_wood", bevel=.008)
s.tube([(1.45, 0, 1.0), (1.45, .9, 1.0)], .03, "walnut")
s.tube([(1.8, 0, 1.0), (1.8, .9, 1.0)], .03, "cedar_wood")
q = along(plan[0], plan[1], 5, .001)
f.picture(r.part("picture"), (q[0], 1.7, q[1]), (.7, .5), "art", yaw=q[2])
q = along(plan[0], plan[1], 6.3, .001)
f.picture(r.part("picture_tilted"), (q[0], 1.6, q[1]), (.3, .45), "art", "walnut", yaw=q[2], tilt=2, mount="white")
r.light((-4, 3.4, 4), "#fff0dc", 5, 9, bulb=.4)
r.light((4, 3.4, 5), "#fff0dc", 5, 9, bulb=.4)
r.light((-4, 3.4, 12), "#fff0dc", 5, 9, bulb=.4)
r.light((4, 3.4, 13), "#fff0dc", 5, 9, bulb=.4)
r.spawn((0, .02, 1.4))
r.air(ambient="#a09c94", bounds=((0, 2.2, 9), (18, 5, 18.6)))
r.save()
