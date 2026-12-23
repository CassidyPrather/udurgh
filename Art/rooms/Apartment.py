"""The apartment from github.com/CassidyPrather/apartment, squeezed in. Its walls and furniture come from
Rooms/Apartment/Editor/ApartmentImport.cs; this adds the parts that do something."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector

r = Room("Apartment", seed=12)
rng = r.random

r.mat("frame", "#e9e4d8", gloss=.4)
r.mat("site_night", "#050505", gloss=.9, glow="#ffffff", power=.9, glowtex="wirenook_night_big_x")
r.mat("site_day", "#050505", gloss=.9, glow="#ffffff", power=.8, glowtex="wirenook_day_big_x")
r.mat("shade", "#e9d9b4", tex="linen", tile=.5, gloss=.05, glow="#ffcf8a", power=.55)
r.mat("glaze_blue", "#2f5f86", gloss=.75)
r.mat("biscuit", "#c98d4b", gloss=.25)
r.mat("chip", "#4a2c1b", gloss=.4)
r.mat("tea", "#7a3d17", gloss=.9)
r.doorframe("frame", "brass_dull")

# The computer. The page is wirenook.net as it stood in December 2026; tap it for night or day.
for name, z, yaw in (("right", 5.041, -83.1), ("left", 5.663, -96.9)):
    m = place((4.6275, 1.307, z), (0, yaw, 0))
    at = tuple(m @ Vector((0, 0, .006)))
    r.part(f"night_{name}", at, (0, yaw, 0), loose=True, lm=0).card(.622, .350, (0, 0, 0), "site_night")
    r.part(f"day_{name}", at, (0, yaw, 0), loose=True, lm=0).card(.622, .350, (0, 0, 0), "site_day")
    b = r.part(f"page_{name}", tuple(m @ Vector((0, -.187, .012))), (0, yaw, 0), loose=True, lm=0, toggle=dict(shows=[f"night_{name}"], hides=[f"day_{name}"], on=name == "left", everyone=True, text="wirenook.net"))
    b.box((.10, .008, .006), (0, 0, 0), "brass_dull", bevel=.002)
r.light((4.25, 1.3, 5.35), "#8fa8ff", .7, 3, bulb=.25)
r.spot("sound", (4.6, .9, 4.6), clip="loop_hum", volume=.07, reach=4, near=.6, pitch=1.4)

# The television is a screen like any other: whatever is on is on here too.
r.part("television", (2.72, 1.627, 3.926), (0, 180, 0), loose=True, lm=0, screen=dict(light=dict(colour="#b9a0c8", power=2.2, reach=6, bulb=.4, at=[0, 0, .5]))).card(1.468, .806, (0, 0, 0), "screen")
r.spot("controls", (2.72, 1.02, 3.90), (0, 0, 0), width=.95)

lamp = r.part("floor_lamp", (3.65, 0, 8.01), solid=True, lamp=dict(bulb="shade", light=dict(colour="#ffc987", power=4.5, reach=4.5, at=[0, 1.6, 0], bulb=.18)))
f.standing_lamp(lamp, (0, 0, 0), 1.7, .2, "shade", "ink")

# Something on the table that is not washing up.
f.plate(r.part("plate", (-1.62, .905, 2.42)), (0, 0, 0), .115, "white", "brass_dull")
for i, (x, z) in enumerate(((-1.655, 2.40), (-1.60, 2.455), (-1.59, 2.38), (-1.625, 2.42))):
    c = r.part("biscuit", (x, .917 + (.017 if i == 3 else 0), z), (0, i * 70, 0), edible=dict(returns=25, name="Biscuit"))
    c.lathe([(.026, 0), (.032, .005), (.030, .012), (0, .015)], (0, 0, 0), "biscuit", 14, wobble=.06)
    for k in range(5):
        a = k * 2.4 + i
        c.ball(.0045, (math.cos(a) * .017 * (k % 3 + .4) / 2, .0135, math.sin(a) * .017 * (k % 3 + .4) / 2), "chip", seg=6)
mg = r.part("tea", (-1.12, .905, 2.66), edible=dict(drink=True, stages=["tea_gone"], returns=30, name="Tea"))
f.mug(mg, (0, 0, 0), "glaze_blue", drink="tea", yaw=40)
f.mug(r.part("tea_gone", (-1.12, .905, 2.66), loose=True), (0, 0, 0), "glaze_blue", drink="glaze_blue", yaw=40)
r.spot("bits", (-1.12, 1.02, 2.66), of="steam", size=[.04, .02, .04], rate=1.6)

# Things that answer.
r.spot("sender", (-3.33, .98, 1.75), tags=["Hot"], radius=.16)
r.spot("sender", (-3.33, .98, 2.12), tags=["Hot"], radius=.16)
r.spot("touch", (-3.24, 1.0, 3.02), sounds=["door_open", "door_close"], volume=.3, size=[.12, 1.8, .7], text="Fridge")
r.spot("sender", (-3.5, 1.5, 3.48), tags=["Cold", "Freezer"], radius=.35)
r.spot("sound", (-3.4, .5, 3.48), clip="loop_hum", volume=.10, reach=4, near=.7, pitch=.8)
r.spot("touch", (1.65, .60, 6.72), sounds=["cloth_0", "cloth_1", "squeak"], volume=.3, size=[1.35, .22, 2.0])
r.spot("touch", (2.83, .52, .70), sounds=["cloth_0", "cloth_1"], volume=.25, size=[2.2, .25, .8])
r.spot("touch", (4.34, 2.11, 7.97), sounds=["squeak", "cloth_0"], volume=.35, size=[.79, .67, .46])
r.spot("touch", (-3.25, .62, 5.64), sounds=["splash_1", "splash_2"], volume=.3, size=[.5, .5, .6], burst="drops")
r.spot("touch", (-.57, 1.1, 5.60), sounds=["metal_0", "metal_1", "metal_2"], volume=.2, size=[.73, 2.1, .82])
r.spot("touch", (4.39, 1.5, 3.72), sounds=["book_0", "book_1", "wood_0"], volume=.3, size=[1.0, 1.6, .6])
r.spot("mirror", (-1.99, 1.76, 5.19), (0, 0, 0), name="bath_mirror", size=[.70, 1.12])

for x in (2.25, 3.35):
    r.spot("seat", (x, .47, .72), (0, 0, 0), name="couch")
r.spot("seat", (1.65, .62, 6.6), (0, 90, 0), name="bed", lie=True)
r.spot("seat", (3.34, .50, 5.59), (0, 90, 0), name="office_chair")
r.spot("seat", (4.40, .36, 2.70), (0, -90, 0), name="bean_bag", lie=True)
for x, z, y in ((-1.14, 2.95, 180), (-2.33, 2.53, 90), (-.40, 2.53, -90), (-1.52, 1.83, 0)):
    r.spot("seat", (x, .49, z), (0, y, 0), name="dining_chair")

# Late morning, from the garden side.
for x, z, w in ((5.02, 5.68, 1.04), (5.02, 2.18, 2.13)):
    r.light((x - .06, 1.70, z), "#dfeaff", 5.5, 9, "area", rot=(0, -90, 0), size=(w, 1.78))
    r.light((x + 6.6, 8.1, z + 3.8), "#ffe9c8", 34, 22, "spot", rot=(39.8, -120, 0), angle=20, bulb=.05)
for x in (1.30, 3.11):
    r.light((x, 1.70, -.09), "#dfeaff", 5, 9, "area", rot=(0, 0, 0), size=(1.06, 1.78))
r.light((4.85, 1.83, 6.97), "#dfeaff", 3.5, 7, "area", rot=(0, -90, 0), size=(1.11, 1.1))
r.light((.30, 3.02, 1.98), "#ffe6c0", 2.4, 7, bulb=.2)
r.light((-.66, 3.02, 6.92), "#ffe6c0", 2.2, 6, bulb=.2)
r.light((-2.23, 2.95, 2.01), "#fff1d8", 2.4, 7, bulb=.25)
r.light((-2.3, 2.5, 6.6), "#fff1d8", 2.2, 5, bulb=.25)

r.spot("bunny", (4.43, .56, 2.71), (0, -100, 0))
r.spot("bunny", (.75, .62, 7.2), (0, 60, 0))
r.spot("bunny", (4.35, .90, 6.18), (0, -70, 0))
f.home_mat(r, (0, .004, 1.0), 0, "velvet_blue", "brass_dull")
r.spawn((0, .03, 1.1), 0)
r.spot("bits", (1.5, 1.6, 3), of="motes", size=[6, 2.4, 6], rate=5)
r.spot("probe", (1.6, 1.7, 1.9), size=[7.2, 3.3, 4.1], centre=[0, 0, 0])
r.spot("probe", (2.8, 1.7, 6.2), size=[4.6, 3.3, 4.6], centre=[0, 0, 0])
r.spot("probe", (-2.4, 1.7, 2.2), size=[3.2, 3.3, 4.6], centre=[0, 0, 0])
r.air(ambient="#8d8a80", bounds=((.55, 1.65, 4.1), (9.2, 3.5, 8.8)))

# On the landing: what was delivered.
b = r.part("parcels", (-1.32, 0, -.50), porch=True, solid=True)
r.mat("card_box", "#b98d5a", gloss=.1)
r.mat("tape", "#d9c08c", gloss=.6)
for w, h, d, y, a, dx in ((.42, .28, .34, 0, 8, 0), (.30, .20, .26, .28, -17, .02), (.20, .12, .2, .48, 25, -.03)):
    b.box((w, h, d), (dx, y + h / 2, 0), "card_box", (0, a, 0), bevel=.006)
    b.box((.05, h + .003, d + .003), (dx, y + h / 2, 0), "tape", (0, a, 0), bevel=0)
r.save()
