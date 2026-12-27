"""The apartment from github.com/CassidyPrather/apartment, squeezed in. Everything that only stands there comes from
Rooms/Apartment/Editor/ApartmentImport.cs; this adds what does something: the web page, the television, the lamp, the
snacks, places to sit, and what things sound like when a hand meets them.

It is built a fifth larger than life: doors are 2.44 m and tables .90, so what is added here is too."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, place
from mathutils import Vector

r = Room("Apartment", seed=12)

r.mat("frame", "#e9e4d8", gloss=.4)
r.mat("site_night", "#050505", gloss=.9, glow="#ffffff", power=.9, glowtex="wirenook_night_big_x")
r.mat("site_day", "#050505", gloss=.9, glow="#ffffff", power=.8, glowtex="wirenook_day_big_x")
r.mat("shade", "#e9d9b4", gloss=.3, glow="#ffcf8a", power=.75)
r.mat("glaze_blue", "#2f5f86", gloss=.75)
r.mat("biscuit", "#c98d4b", gloss=.25)
r.mat("chip", "#4a2c1b", gloss=.4)
r.mat("tea", "#7a3d17", gloss=.9)
r.mat("apple_skin", "#a83a2c", gloss=.6)
r.doorframe("frame", "brass_dull")

TABLE = .901    # the top of the dining table

# -- the computer: a page on each of its two screens, and a bar under each that turns the light on it ----
for name, (x, y, z), yaw in (("left", (4.675, 1.3215, 5.709), -91.7), ("right", (4.468, 1.300, 5.064), -55.2)):
    m = place((x, y, z), (0, yaw, 0))
    for of, far in (("night", .0040), ("day", .0046)):
        r.part(f"{of}_{name}", tuple(m @ Vector((0, 0, far))), (0, yaw, 0), loose=True, lm=0).card(.714, .401, (0, 0, 0), f"site_{of}")
    b = r.part(f"page_{name}", tuple(m @ Vector((0, -.214, .012))), (0, yaw, 0), loose=True, lm=0, toggle=dict(shows=[f"night_{name}"], hides=[f"day_{name}"], on=name == "left", everyone=True, text="wirenook.net"))
    b.box((.11, .010, .009), (0, 0, 0), "brass_dull", bevel=.003, segments=2)
r.light((4.25, 1.3, 5.35), "#8fa8ff", .7, 3, bulb=.25)
r.spot("sound", (4.6, .9, 4.4), clip="loop_hum", volume=.07, reach=4, near=.6, pitch=1.4)

# What stands outside: a bush under the bedroom window, and a pot by the door.
flora.foliage(r, "garden_leaf", sway=.05)
gn = r.part("garden", (5.86, -.125, 5.55), loose=True)
for x, z, s_, n_ in ((0, 0, .52, 60), (-.02, -.50, .42, 38), (.10, .48, .40, 34)):
    flora.puff(gn, (x, s_ * .95, z), s_, "garden_leaf", count=n_, colour="#3f7a3a", tip="#9cc45e", size=.30, stem=(x * .6, 0, z * .6))
gp = r.part("garden_pot", (6.35, -.030, 7.98), loose=True)
flora.pot(gp, (0, 0, 0), .22, .40, "glaze_blue", saucer="glaze_blue")
flora.palm(gp, (0, .36, 0), .80, "garden_leaf")

# Doors that are shut say so.
for name, at, size in (("closet", (-2.065, 1.2, 4.03), [1.4, 2.3, .12]), ("cupboard", (-.526, 1.2, 4.10), [.88, 2.3, .12]), ("wardrobe", (-.15, 1.2, 7.50), [1.75, 2.3, .14])):
    r.spot("touch", at, name=name, sounds=["wood_0", "wood_1", "creak_0"], volume=.25, size=size)

# The television is a screen like any other: whatever is on is on here too.
r.part("television", (2.727, 1.614, 3.936), (0, 180, 0), loose=True, lm=0, screen=dict(light=dict(colour="#b9a0c8", power=2.2, reach=6, bulb=.4, at=[0, 0, .5]))).card(1.500, .792, (0, 0, 0), "screen")
r.spot("controls", (2.72, 1.02, 3.86), (0, 0, 0), width=.95)

# The bowl of the standing lamp. Its pole is among the furniture.
lamp = r.part("floor_lamp", (3.71, 1.94, 7.91), solid=True, smooth_angle=70, lamp=dict(bulb="shade", light=dict(colour="#ffc987", power=4.5, reach=4.5, at=[0, .25, 0], bulb=.16)))
lamp.lathe([(.020, -.012), (.060, -.004), (.103, .034), (.130, .090), (.141, .150), (.142, .190), (.137, .190), (.135, .150), (.124, .092), (.098, .040), (.055, .006), (0, .001)], (0, 0, 0), "shade", 40, caps=False)

# Something on the table that is not washing up.
f.plate(r.part("plate", (-1.66, TABLE, 2.42)), (0, 0, 0), .115, "white", "brass_dull")
for i, (x, z) in enumerate(((-1.699, 2.399), (-1.638, 2.462), (-1.626, 2.379), (-1.658, 2.417))):
    c = r.part("biscuit", (x, TABLE + .0072 + (.0150 if i == 3 else 0), z), (3 if i == 3 else 0, i * 70, 0), edible=dict(returns=25, name="Biscuit"))
    c.lathe([(.024, 0), (.031, .002), (.0335, .006), (.0325, .010), (.026, .0135), (.013, .0150), (0, .0152)], (0, 0, 0), "biscuit", 26, wobble=.07)
    for k in range(8):
        a = k * 2.4 + i
        far = .026 * ((k + .6) / 8) ** .5
        c.rock(.0046, (math.cos(a) * far, .0145 - .0022 * (far / .024) ** 3, math.sin(a) * far), "chip", (1, .7, 1), rough=.35, detail=1)
mg = r.part("tea", (-1.44, TABLE, 2.66), edible=dict(drink=True, stages=["tea_gone"], returns=30, name="Tea"))
f.mug(mg, (0, 0, 0), "glaze_blue", .102, .046, drink="tea", yaw=40)
f.mug(r.part("tea_gone", (-1.44, TABLE, 2.66), loose=True), (0, 0, 0), "glaze_blue", .102, .046, yaw=40)
r.spot("bits", (-1.44, 1.02, 2.66), of="steam", size=[.04, .02, .04], rate=1.6)
ap = r.part("apple", (-1.86, TABLE + .0375, 2.30), (0, 0, 0), smooth_angle=70, edible=dict(returns=30, name="Apple"))
ap.lathe([(0, -.030), (.010, -.036), (.022, -.037), (.034, -.026), (.042, -.006), (.043, .012), (.036, .028), (.022, .034), (.008, .029), (0, .022)], (0, 0, 0), "apple_skin", 26, (0, 0, -16), wobble=.05)
ap.curve([(.005, .020, 0), (.010, .036, .001), (.017, .046, .003)], .0017, "walnut", seg=6, steps=3)

# Things that answer.
r.spot("sender", (-3.33, .98, 1.75), tags=["Hot"], radius=.16)
r.spot("sender", (-3.33, .98, 2.12), tags=["Hot"], radius=.16)
r.spot("touch", (-3.24, 1.0, 3.02), sounds=["door_open", "door_close"], volume=.3, size=[.12, 1.8, .7], text="Fridge")
r.spot("sender", (-3.5, 1.5, 3.48), tags=["Cold", "Freezer"], radius=.35)
r.spot("sound", (-3.4, .5, 3.48), clip="loop_hum", volume=.10, reach=4, near=.7, pitch=.8)
for name, at, size, sounds, volume in (
        ("couch", (2.83, .55, .62), [2.3, .5, .9], ["cloth_0", "cloth_1"], .25), ("plushes", (4.32, 1.83, 8.0), [1.0, .66, .6], ["squeak", "cloth_0"], .35), ("games", (4.39, 1.3, 3.68), [.9, 2.0, .5], ["book_0", "book_1", "wood_0"], .3),
        ("bed", (1.62, .72, 6.6), [1.25, .3, 2.0], ["cloth_0", "cloth_1", "squeak"], .3), ("bean_bag", (4.38, .24, 2.0), [.8, .45, .9], ["cloth_0", "rustle_0"], .3), ("whale", (3.18, .25, 1.39), [1.1, .3, .4], ["squeak", "cloth_1"], .35),
        ("desk", (4.32, .84, 5.25), [1.0, .08, 2.1], ["click", "tink_0", "wood_0"], .2), ("chair", (3.54, .62, 5.59), [.6, .3, .6], ["creak_0", "creak_1", "squeak"], .25), ("ficus", (4.41, 1.7, .49), [.8, 1.6, .75], ["rustle_0", "rustle_1"], .25),
        ("counter", (-3.36, 1.20, .75), [.7, .25, 1.3], ["plate_0", "tink_0", "wood_0"], .25), ("coffee", (-3.4, 1.25, 2.62), [.6, .4, .6], ["click", "hiss"], .25), ("clothes", (1.10, 1.32, 7.68), [.3, 1.1, .9], ["cloth_0", "cloth_1"], .25),
        ("suitcase", (1.12, .22, 2.63), [.9, .4, 1.3], ["cloth_0", "wood_0"], .25), ("table", (-1.36, .87, 2.48), [1.8, .05, 1.0], ["wood_0", "wood_1"], .2), ("curtain", (-2.91, 1.33, 7.33), [1.6, 2.2, .3], ["cloth_0", "rustle_0"], .25),
        ("garden_door", (4.95, 1.22, 6.97), [.2, 2.3, 1.0], ["door_close", "wood_1"], .35)):
    r.spot("touch", at, name=name, sounds=sounds, volume=volume, size=size)
r.spot("touch", (-2.11, 1.32, .32), name="tap", sounds=["splash_0", "drip_0"], volume=.25, size=[.3, .4, .3], burst="drops")
r.spot("touch", (-3.25, .62, 5.60), name="toilet", sounds=["splash_1", "splash_2"], volume=.3, size=[.5, .5, .6], burst="drops")
r.spot("touch", (-2.91, .45, 7.86), name="bath", sounds=["splash_0", "drip_1"], volume=.15, size=[1.6, .5, .8], burst="drops")
r.spot("mirror", (-1.98, 1.74, 5.185), (0, 0, 0), name="bath_mirror", size=[.70, 1.07])

for x in (2.25, 3.35):
    r.spot("seat", (x, .52, .78), (0, 0, 0), name="couch")
r.spot("seat", (1.62, .86, 6.6), (0, 90, 0), name="bed", lie=True)
r.spot("seat", (3.52, .58, 5.59), (0, 90, 0), name="office_chair")
r.spot("seat", (4.36, .42, 2.0), (0, -90, 0), name="bean_bag", lie=True)
r.spot("seat", (2.76, .15, 2.4), (0, 0, 0), name="futon", lie=True)
for x, z, y in ((-1.95, 3.30, 180), (-1.48, 1.72, 0), (-1.17, 3.03, 180), (-.40, 2.30, -90)):
    r.spot("seat", (x, .54, z), (0, y, 0), name="dining_chair")

# Late morning, from the garden side.
for x, z, w in ((5.02, 5.68, 1.04), (5.02, 2.18, 2.13)):
    r.light((x - .06, 1.70, z), "#dfeaff", 5.5, 9, "area", rot=(0, -90, 0), size=(w, 1.78))
    r.light((x + 6.6, 8.1, z + 3.8), "#ffe9c8", 34, 22, "spot", rot=(39.8, -120, 0), angle=20, bulb=.05)
for x in (1.30, 3.11):
    r.light((x, 1.70, -.09), "#dfeaff", 5, 9, "area", rot=(0, 0, 0), size=(1.06, 1.78))
r.light((3.0, 2.5, 5.0), "#ffe9cf", 1.5, 6, bulb=.3)
r.light((4.85, 1.65, 6.97), "#dfeaff", 3.5, 7, "area", rot=(0, -90, 0), size=(.80, 1.2))
r.light((.30, 3.02, 1.98), "#ffe6c0", 2.4, 7, bulb=.2)
r.light((-.66, 3.02, 6.92), "#ffe6c0", 2.2, 6, bulb=.2)
r.light((-2.23, 2.95, 2.01), "#fff1d8", 2.4, 7, bulb=.25)
r.light((-2.3, 2.5, 6.6), "#fff1d8", 2.2, 5, bulb=.25)

r.spot("bunny", (4.38, .44, 2.0), (0, -100, 0))
r.spot("bunny", (1.45, .87, 6.25), (0, 60, 0))
r.spot("bunny", (2.9, .13, 2.7), (0, 200, 0))
f.home_mat(r, (0, .004, 1.24), 0, "velvet_blue", "brass_dull")
r.spawn((0, .03, 1.24), 0)
r.spot("bits", (1.5, 1.6, 3), of="motes", size=[6, 2.4, 6], rate=5)
r.spot("probe", (1.6, 1.7, 1.9), size=[7.2, 3.3, 4.1], centre=[0, 0, 0])
r.spot("probe", (2.8, 1.7, 6.2), size=[4.6, 3.3, 4.6], centre=[0, 0, 0])
r.spot("probe", (-2.4, 1.7, 2.2), size=[3.2, 3.3, 4.6], centre=[0, 0, 0])
r.air(ambient="#8d8a80", bounds=((.55, 1.65, 4.1), (9.2, 3.5, 8.8)))

# On the landing: what was delivered.
b = r.part("parcels", (-1.32, 0, -.50), porch=True, solid=True, touch=dict(sounds=["rustle_0", "wood_0"], volume=.25))
r.mat("card_box", "#b98d5a", tex="plaster", tile=.7, gloss=.08)
r.mat("tape", "#d9c08c", gloss=.6)
for w, h, l, y, a, dx, label in ((.42, .28, .34, 0, 8, 0, 1), (.30, .20, .26, .28, -17, .02, 0), (.20, .12, .2, .48, 25, -.03, 1)):
    q = place((dx, y, 0), (0, a, 0))
    X = lambda x, y_, z: tuple(q @ Vector((x, y_, z)))
    b.box((w, h, l), X(0, h / 2, 0), "card_box", (0, a, 0), bevel=.004, segments=2)
    b.box((w - .012, .0012, .0022), X(0, h + .0002, 0), "ink", (0, a, 0), bevel=0)  # where the flaps meet
    b.box((w + .0016, .0012, .048), X(0, h + .0006, 0), "tape", (0, a, 0), bevel=0)
    for s in (-1, 1):
        b.box((.0012, .062, .048), X(s * (w / 2 + .0003), h - .0302, 0), "tape", (0, a, 0), bevel=0)
    if label:
        b.box((.090 if h > .2 else .06, .0012, .055 if h > .2 else .04), X(-w * .24, h + .0004, l * .29), "white", (0, a + 3, 0), bevel=0)
        for i in range(7):
            b.box((.0022 + .0014 * (i * 3 % 4), .0012, .014), X(-w * .24 - .018 + i * .0062, h + .0009, l * .29 + .010), "ink", (0, a + 3, 0), bevel=0)
r.save()
