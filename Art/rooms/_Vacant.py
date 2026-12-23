"""An empty room with good light, for whoever moves in next. Copy this file to Art/rooms/<YourRoom>.py,
change the id on the Room(...) line, and start taking things away."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell, window

r = Room("_Vacant", seed=1)
plan = [(2.9, 0), (3.4, 3.6), (2.6, 6.4), (-2.2, 6.7), (-3.3, 3.8), (-2.7, 0)]
h = lambda x, z: 3.7 - .12 * abs(x)
hole = (.9, 3.9, .7, 2.5)
shell(r, plan, h, "ivory", "parquet", "ivory", {2: [hole]}, skirting="deco_blue")
r.doorframe("deco_blue", "brass")
w = r.part("window")
r.mat("daylight", shader="Sky", props={"_Top": "#6fa3c4*1.0", "_Middle": "#b9d6dc*1.0", "_Low": "#ffe6c0*1.0", "_BakeBoost": 2.4})
window(w, plan[2], plan[3], hole, "deco_blue", (3, 2))
r.sky(20, "daylight", .7, (0, -3, 3))
lamp = r.part("pendant", (.1, h(0, 3.2) - .02, 3.2), swing=dict(sounds=["metal_0"], volume=.3), lamp=dict(bulb="bulb_warm", light=dict(colour="#ffd2a0", power=5, reach=7, at=[0, -1.1, 0])))
f.pendant(lamp, .19, .9, "brass")
r.light((.1, 2.4, 3.2), "#ffd2a0", 3, 7, bulb=.3)
bx = r.part("boxes", solid=True)
for x, y, z, s, t in ((-2.0, 0, 5.2, .55, 14), (-1.95, .47, 5.25, .42, -9), (-1.4, 0, 5.75, .4, 33)):
    bx.box((s, s * .85, s * .9), (x, y + s * .425, z), "cedar_wood", (0, t, 0), bevel=.01)
f.home_mat(r, (0, .005, 1.25))
r.spawn((0, .03, 1.25))
r.spot("probe", (0, 1.6, 3.2), size=[7, 3.8, 7])
r.air(ambient="#8f8a80", bounds=((0, 1.8, 3.3), (7.4, 4, 7.4)))
r.save()
