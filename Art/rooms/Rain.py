"""For somebody who just likes rain: a warm room, a big wet window, a porch with a tin roof, and nothing to do."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from shell import along, shell, window

r = Room("Rain", seed=5)
rng = r.random
leafy = flora.foliage(r, sway=.06)
r.mat("sky_wet", shader="Sky", props={
    "_Top": "#27343f*1.0", "_Middle": "#4a5d68*1.0", "_Low": "#8398a0*0.95", "_Curve": 1.1, "_BakeBoost": 2.1,
    "_Clouds": "#9fb0b6*0.75@0.95", "_CloudScale": 2.3, "_CloudSpeed": .03})
r.mat("wall_teal", "#4f6f6c", tex="plaster", tile=2.4, gloss=.15, relief=.8)
r.mat("wall_boards", "#b9c2ae", tex="boards", tile=1.5, gloss=.25)
r.mat("roof_boards", "#c89f74", tex="boards", tile=1.7, gloss=.3)
r.mat("floor_boards", "#b58a63", tex="boards", tile=1.9, gloss=.42)
r.mat("wet_deck", "#8b8478", tex="planks", tile=2.1, gloss=.78)
r.mat("tin", "#6d7a7c", tex="rust", tile=2.6, metal=.5, gloss=.6)
r.mat("wet_glass", shader="RainGlass", props={"_Low": "#1d2b30", "_High": "#4a5f69", "_LightA": "#ffb768*1.1", "_LightB": "#7fc7d8*0.6", "_Horizon": -.15, "_Rain": .8, "_Scale": 5})
r.mat("puddle", shader="Water", colour="#5d7d80", alpha=.55, props={"_Deep": "#0d1b1e@0.92", "_WaveSize": 1.1, "_WaveHeight": .07})
r.mat("stove", "#24282b", metal=.5, gloss=.45)
r.mat("ember_glass", "#ff7a2a", glow="#ff6a1c", power=2.4)
r.mat("quilt", "#ffffff", tex="cloth", tile=.5, gloss=.08, wrap=.7)
r.mat("book", "#ffffff", tex="cloth", tile=.4, gloss=.2)
r.mat("tea", "#7a3a16", gloss=.9)
r.mat("rubber", "#e3b23a", gloss=.75)
r.mat("umbrella", "#a63a3a", gloss=.4, twosided=True)
r.mat("vinyl", "#101114", gloss=.8)
r.mat("wet_leaf_ground", "#8f9f7a", tex="grass", tile=2.6, gloss=.4)

plan = [(2.7, 0), (3.5, 4.4), (2.3, 7.3), (-1.9, 7.7), (-3.8, 4.4), (-2.9, 0)]
h = lambda x, z: 4.35 - .30 * abs(x - .15) - .055 * z + .05 * math.sin(z * .9)
porch_hole, big, side = (1.35, 3.25, 0, 2.45), (.45, 3.75, .72, 2.72), (.75, 3.0, .95, 2.35)
shell(r, plan, h, "wall_teal", "floor_boards", "roof_boards", {0: [porch_hole], 2: [big], 3: [side]}, skirting="walnut", mats={0: "wall_boards", 2: "wall_boards"})
r.doorframe("walnut", "brass_dull")
trim = r.part("window_frames", solid=True)
# It is warm in here and wet out there, so the panes fog, and a finger clears them.
for a, b, hole, bars, sill in ((plan[2], plan[3], big, (4, 2), .1), (plan[3], plan[4], side, (3, 2), .12)):
    P = window(trim, a, b, hole, "walnut", bars, "wet_glass", sill=sill)
    s0, s1, y0, y1 = hole
    r.part("fog", P(0, (y0 + y1) / 2, -.004), (0, along(a, b, 0)[2], 0), trace=dict(regrow=70, pixels=1024), loose=True, turned=True).card(s1 - s0, y1 - y0, (0, 0, 0), "fogged")
x, z, yaw = along(plan[0], plan[1], 2.3)
P0 = lambda s, y, out=0: (lambda q: (q[0], y, q[1]))(along(plan[0], plan[1], 2.3 + s, out))
for s in (-1, 1):
    trim.box((.1, 2.5, .26), P0(s * .98, 1.25, -.09), "walnut", (0, yaw, s * .6), bevel=.015)
trim.box((2.2, .12, .28), P0(0, 2.5, -.09), "walnut", (0, yaw, .8), bevel=.015)
beams = r.part("beams")
for zz in (1.7, 3.6, 5.5):
    for s in (-1, 1):
        beams.tube([(.15, h(.15, zz) - .07, zz), (s * 3.7, h(s * 3.7, zz) - .07, zz + .12 * s)], .075, "walnut", seg=6)
beams.tube([(.15, h(.15, -.1) - .05, -.1), (.12, h(.15, 7.8) - .05, 7.8)], .1, "walnut", seg=6)

# The seat in the window. It is the room; everything else is where you keep your cup.
seat = r.part("window_seat", solid=True)
xs, zs, ys = along(plan[2], plan[3], 2.1, .5)
seat.box((3.7, .4, .95), (xs, .2, zs), "wall_boards", (0, ys, 0), bevel=.02)
seat.box((3.78, .05, 1.02), (xs, .42, zs), "walnut", (0, ys, 0), bevel=.012)
seat.box((3.6, .15, .88), (xs, .515, zs), "quilt", (0, ys, 0), bevel=.055, segments=3, colour="#40586a")
m = place((xs, 0, zs), (0, ys, 0))
S = lambda x, y, z: tuple(m @ Vector((x, y, z)))
for i, (x, c, s, t) in enumerate([(-1.55, "#c78a3b", .52, 24), (-1.2, "#e7dcc3", .44, 8), (1.5, "#7d3f42", .54, -20), (1.12, "#3f6d68", .46, -6), (.72, "#d9b48a", .4, 5)]):
    seat.box((s, s, .17), S(x, .57 + s * .48, -.24), "quilt", (-15, ys + t, 6 * (-1) ** i), bevel=.075, segments=3, colour=c)
seat.sheet(lambda u, v: S(-.75 + 1.25 * u + .06 * math.sin(v * 9), .640 + .02 * math.sin(u * 14) * math.sin(v * 8) - (0 if v < .68 else (v - .68) * 1.5), -.38 + 1.42 * min(v, .68) + .04 + .025 * math.sin(u * 20) * v + (0 if v < .68 else .03)), 22, 18, "quilt", both=True,
           colour=lambda c: ("#b5533f", "#e9d9b7", "#2f5a5c", "#d79b45")[(int((c.x + 9) * 5.2) + 3 * int((c.z + c.y * .8 + 9) * 5.2)) % 4])
for x, t in ((-1.05, 40), (.95, -44)):
    r.spot("seat", S(x, .6, -.1), (0, ys + t, 0), name="window_seat", lie=x < 0, text="Curl up")

# The stove, and the kettle that is always just off the boil.
sx, sz = -2.75, 2.35
st = r.part("stove", (sx, 0, sz), (0, 82, 0), solid=True)
st.box((1.25, .06, 1.1), (0, .03, 0), "cobble", (0, 3, 0), bevel=.02)
for a in (45, 135, 225, 315):
    q = math.radians(a)
    st.tube([(math.sin(q) * .3, .06, math.cos(q) * .3), (math.sin(q) * .24, .26, math.cos(q) * .24)], [.03, .022], "stove", seg=6)
st.lathe([(.27, .24), (.31, .3), (.315, .7), (.29, .78), (.33, .8), (.33, .83), (0, .84)], (0, 0, 0), "stove", 18)
st.box((.32, .26, .06), (0, .5, .295), "stove", bevel=.03)
st.box((.23, .16, .05), (0, .5, .31), "ember_glass", bevel=.02)
st.tube([(.19, .43, .32), (.19, .57, .33)], .011, "brass_dull", seg=6)
st.tube([(0, .8, -.12), (0, 2.1, -.12), (-.05, 2.5, -.2), (-.05, 4.2, -.22)], .075, "stove", seg=10)
m2 = place((sx, 0, sz), (0, 82, 0))
hot = tuple(m2 @ Vector((0, .55, .4)))
r.spot("glow", hot, colour="#ff8a3c", power=2.6, reach=5.5, bulb=.12)
r.light(tuple(m2 @ Vector((0, .6, .6))), "#ff8a3c", 3.4, 7, bulb=.2)
r.spot("sender", tuple(m2 @ Vector((0, .84, 0))), tags=["Hot"], radius=.3)
r.spot("sound", hot, clip="loop_fire", volume=.35, reach=6, near=1)
k = r.part("kettle", tuple(m2 @ Vector((.06, .845, .03))), (0, 30, 0), grab=dict(name="Kettle", mass=1, pour=dict(lip=[.17, .16, 0]), sounds=["metal_1"], home_after=40), touch=dict(sounds=["metal_0", "metal_1"], volume=.3), turned=True)
k.lathe([(.10, 0), (.115, .02), (.105, .1), (.06, .15), (.035, .155), (.03, .17), (0, .175)], (0, 0, 0), "copper", 20)
k.ball(.013, (0, .185, 0), "ink", seg=8)
k.curve([(.09, .06, 0), (.15, .1, 0), (.17, .16, 0)], [.022, .015, .011], "copper", seg=8)
k.curve([(-.08, .13, 0), (-.05, .24, 0), (.05, .24, 0), (.08, .13, 0)], .008, "ink", seg=6)
r.spot("bits", tuple(m2 @ Vector((.12, 1.1, .1))), of="steam", size=[.08, .05, .08], rate=5)

# A chair by it, a small table, the lamp, books, and a radio that only gets the one station.
f.sofa(r.part("armchair", (-1.95, 0, 4.75), (0, 118, 0), solid=True), (0, 0, 0), 0, 1.05, "velvet_green", "walnut", depth=.86)
r.spot("seat", (-1.95, .46, 4.75), (0, 118, 0), name="armchair", text="Sit by the stove")
tb = r.part("side_table", solid=True)
f.round_table(tb, (-1.15, 0, 5.75), .3, .5, "walnut", "walnut", trim="brass_dull")
lamp = r.part("reading_lamp", (-2.75, 0, 5.55), solid=True, lamp=dict(bulb="bulb_warm", light=dict(colour="#ffc27e", power=6, reach=6, at=[0, 1.42, 0], bulb=.16)))
f.standing_lamp(lamp, (0, 0, 0), 1.55, .21, "linen", "brass_dull")
r.light((-2.75, 1.5, 5.55), "#ffc27e", 4.5, 7, bulb=.2)
case = r.part("bookcase", solid=True)
bx, bz, by = along(plan[4], plan[5], 3.55, .17)
f.bookcase(case, (bx, 0, bz), (1.3, 1.75, .3), "walnut", "book", rng, by, 5, .85)
for i, (x, z, y) in enumerate(((-1.23, 5.68, .5), (.35, 6.72, .6))):
    n = r.part("tea", (x, y, z), edible=dict(drink=True, hot=True, stages=[f"tea_dry{'' if i == 0 else '_2'}"], returns=25, name="Tea"))
    f.mug(n, (0, 0, 0), ("ivory", "deco_blue_gloss")[i], yaw=60, drink="tea")
    f.mug(r.part("tea_dry", (x, y, z), loose=True), (0, 0, 0), ("ivory", "deco_blue_gloss")[i], yaw=60)
rug_ = r.part("rug")
rug_.sheet(lambda u, v: (-.2 + 1.45 * v * math.cos(2 * math.pi * u) * (1 + .03 * math.sin(u * 8 * math.pi)), .012 + .006 * (v < .99), 3.6 - 1.25 * v * math.sin(2 * math.pi * u)), 40, 10, "teddy",
           colour=lambda c: ("#a9543f", "#e6d4b0", "#3d6260", "#d29a4a", "#e6d4b0")[int(math.hypot((c.x + .2) / 1.45, (c.z - 3.6) / 1.25) * 9.9) % 5])
# Where the roof does not quite work, three things catch it, and each has its note.
for i, (x, z, rad, hh, mt) in enumerate(((.95, 2.0, .15, .24, "tin"), (1.55, 5.35, .12, .13, "copper"), (.2, 4.9, .1, .12, "ivory"))):
    b = r.part("pail", (x, 0, z), solid=True, touch=dict(sounds=[f"chime_{i * 2}"], volume=.45, cooldown=.3))
    b.lathe([(rad * .8, .0), (rad * .82, .006), (rad, hh), (rad * 1.04, hh), (rad * .95, hh - .01), (rad * .78, .012), (0, .012)], (0, 0, 0), mt, 20)
    w = r.part("caught", (x, hh * .62, z), water=dict(rain=.9, sounds=["drip_0", "drip_1", "drip_2"], volume=.7, deep=.1), loose=True)
    w.lathe([(rad * .94, 0), (0, .001)], (0, 0, 0), "puddle", 20, caps=False)
    r.spot("bits", (x, h(x, z) / 2, z), of="rain", size=[.015, h(x, z) - .3, .015], rate=1.3)
    r.spot("sound", (x, hh, z), clip="drip_" + str(i), volume=.0001, reach=2)
c = r.part("coats", solid=True)
cx, cz, cy = along(plan[5], plan[0], .75, .02)
c.box((1.0, .1, .025), (cx, 1.72, cz + .012), "walnut", (0, 0, 1.2), bevel=.01)
for i in range(4):
    c.curve([(cx - .36 + i * .24, 1.72, cz + .03), (cx - .36 + i * .24, 1.70, cz + .1), (cx - .36 + i * .24, 1.745, cz + .12)], .009, "brass_dull", seg=5)
c.sheet(lambda u, v: (cx - .36 + (u - .5) * (.12 + .44 * v), 1.73 - 1.0 * v, cz + .06 + .10 * math.sin(math.pi * u) + .02 * math.sin(u * 22) * v), 18, 8, "rubber", both=True)
for s in (0, .13):
    c.lathe([(.05, .0), (.052, .05), (.045, .1), (.055, .3), (.05, .3)], (cx + .1 + s, 0, cz + .2), "rubber", 12, (0, 0, 2 if s else -3))
    c.ball(.052, (cx + .1 + s, .04, cz + .29), "rubber", (.95, .8, 1.5), 10)
u_ = r.part("umbrella", (1.75, .02, .42), grab=dict(name="Umbrella", mass=.5, upright=True, tags_out=["Shield"]), touch=dict(sounds=["cloth_0"], volume=.4))
u_.tube([(0, .1, 0), (0, 1.0, 0)], .008, "ink", seg=6)
u_.curve([(0, .1, 0), (0, .02, 0), (.045, -.0, 0), (.08, .05, 0)], .013, "walnut", seg=6)
u_.lathe([(.56, .74), (.50, .85), (.32, .96), (.1, 1.02), (0, 1.03)], (0, 0, 0), "umbrella", 8, caps=False, smooth=False)

# The porch.
deck = r.part("porch", solid=True)
for i in range(17):
    deck.box((.27, .05, 4.9), (3.15 + i * .285, -.03 - .006 * i, 2.55), "wet_deck", (0, 1.4, rng.uniform(-.4, .4)), bevel=.01)
roof = lambda x, z: 2.95 - .13 * (x - 3) + .03 * z
def rib(u, v, k=0):
    z = -.1 + 5.5 * v
    w = 2.86 + .182 * z
    x = w + (7.85 - w) * u
    return (x, roof(x, z) + .022 * math.sin(z * 34) + k, z)
tin = r.part("tin_roof")
tin.sheet(lambda u, v: rib(1 - u, v), 3, 130, "tin")
tin.sheet(lambda u, v: rib(u, v, .03), 3, 130, "tin")
posts = r.part("porch_posts", solid=True)
for z in (.25, 2.75, 5.05):
    posts.tube([(7.45, -.6, z), (7.5, roof(7.5, z), z)], .06, "walnut", seg=7)
    posts.tube([(3.0 + .182 * z, roof(3, z) - .06, z), (7.8, roof(7.8, z) - .06, z)], .045, "walnut", seg=6)
for z0, z1 in ((.25, 2.75), (2.75, 5.05)):
    for y in (.45, .92):
        posts.tube([(7.46, y, z0), (7.5, y - .03, (z0 + z1) / 2), (7.46, y, z1)], .026, "walnut", seg=6)
for zz in (.25, 5.05):
    posts.tube([(3.3, .92, zz), (7.46, .92, zz)], .026, "walnut", seg=6)
r.collider((.15, 3, 5.4), (7.6, 1.2, 2.6))
r.collider((4.8, 3, .15), (5.3, 1.2, .1))
r.collider((4.8, 3, .15), (5.3, 1.2, 5.2))
bench = r.part("porch_swing", (5.35, roof(5.35, 4.3) - .1, 4.35), swing=dict(sounds=["creak_0", "creak_1"], volume=.35, stiffness=9, damping=.5, push=9, limit=10, size=[1.5, .5, .6], at_local=[0, -2.1, 0]))
for s in (-1, 1):
    bench.tube([(s * .66, 0, 0), (s * .66, -1.65, -.06)], .008, "iron", seg=5)
    bench.tube([(s * .66, -1.65, -.2), (s * .66, -1.65, .26)], .02, "walnut", seg=6)
    bench.tube([(s * .66, -1.65, .2), (s * .66, -2.12, .2)], .02, "walnut", seg=6)
    bench.tube([(s * .66, -1.65, -.16), (s * .66, -2.12, -.16)], .02, "walnut", seg=6)
for i in range(5):
    bench.box((1.4, .028, .085), (0, -2.12, -.17 + i * .1), "wet_deck", bevel=.008)
for i in range(4):
    bench.box((1.4, .08, .02), (0, -1.98 + i * .11, .24 + .015 * i), "wet_deck", (8, 0, 0), bevel=.006)
for x in (-.32, .32):
    r.spot("seat", (5.35 + x, roof(5.35, 4.3) - 2.2, 4.33), (0, 180, 0), name="porch_swing", on="porch_swing", text="Sit and swing")
lan = r.part("porch_lantern", (4.2, roof(4.2, 2.2) - .08, 2.2), swing=dict(sounds=["metal_0"], volume=.3, stiffness=22), lamp=dict(bulb="bulb_warm", light=dict(colour="#ffb163", power=5, reach=6, at=[0, -.4, 0])))
lan.tube([(0, 0, 0), (0, -.2, 0)], .006, "iron", seg=5)
lan.lathe([(.13, -.3), (.05, -.22), (.02, -.19)], (0, 0, 0), "tin", 12)
lan.lathe([(.07, -.52), (.09, -.42), (.07, -.3)], (0, 0, 0), "bulb_warm", 12)
lan.lathe([(.05, -.55), (.09, -.53), (.08, -.51)], (0, 0, 0), "tin", 12)
r.light((4.2, 2.0, 2.2), "#ffb163", 4, 8, bulb=.15)
chime = r.part("wind_chime", (7.1, roof(7.1, 1.4) - .08, 1.4), swing=dict(sounds=["chime_0", "chime_1", "chime_2", "chime_3", "chime_4"], volume=.6, stiffness=16, damping=.7, push=26, limit=25, margin=.06))
chime.lathe([(.07, -.22), (.075, -.2), (.0, -.19)], (0, 0, 0), "walnut", 14)
chime.tube([(0, 0, 0), (0, -.62, 0)], .003, "ink", seg=4)
chime.ball(.03, (0, -.44, 0), "walnut", (1, .5, 1), 10)
for i in range(6):
    a = i / 6 * 6.283
    L = .28 + .045 * i
    chime.tube([(math.sin(a) * .055, -.24, math.cos(a) * .055), (math.sin(a) * .055, -.24 - L, math.cos(a) * .055)], .008, "copper", seg=7)

# The garden, which is having a lovely time.
low = lambda x, z: -.62 + .22 * flora.bumps(x, z, .35, 3) - .25 * math.exp(-((x - 10.2) ** 2 + (z - 2.6) ** 2) / 4) + .1 * max(0, math.hypot(x - 8, z - 3) - 7)
g = r.part("garden")
flora.ground(g, (26, 30), "wet_leaf_ground", low, 34, (15.6, 0, 3))
pd = r.part("pond", (10.3, -.66, 2.6), water=dict(rain=8, deep=.4), loose=True)
pd.sheet(lambda u, v: (2.6 * v * math.cos(2 * math.pi * u), 0, -2.2 * v * math.sin(2 * math.pi * u)), 28, 4, "puddle")
st_ = r.part("stones", lm=.4)
for i in range(22):
    a = i / 22 * 6.283
    st_.rock(rng.uniform(.18, .36), (10.3 + math.cos(a) * 2.55, -.66, 2.6 + math.sin(a) * 2.15), "cobble", (1, .6, 1), .4, 2)
pl = r.part("planting", lm=.25)
for i in range(34):
    a, d = rng.uniform(-1.5, 1.5), rng.uniform(3, 9)
    x, z = 7.6 + math.cos(a) * d, 2.6 + math.sin(a) * d
    if math.hypot((x - 10.3) / 2.8, (z - 2.6) / 2.4) < 1:
        continue
    flora.fern(pl, (x, low(x, z), z), rng.uniform(.5, .95), leafy, fronds=7, colour="#2c5a3a", tip="#88b061")
for i in range(5):
    a = i * 1.3
    x, z = 10.3 + math.cos(a) * 1.3, 2.6 + math.sin(a) * 1.1
    pl.lathe([(.26, .02), (.24, .008), (0, .012)], (x, -.65, z), leafy, 12, caps=False, colour="#47794a", uv_all=flora.solid())
for i in range(17):
    a = -1.55 + 3.1 * i / 16
    d = rng.uniform(11, 14.5)
    x, z = 7 + math.cos(a) * d, 2.6 + math.sin(a) * d
    flora.conifer(pl, (x, low(x, z), z), rng.uniform(6, 10), rng.uniform(1.6, 2.6), leafy, tiers=9, boughs=6, colour="#1f3f34", tip="#4a7560", bare=.08)
r.sky(27, "sky_wet", .7, (8, -2, 3))
r.spot("bits", (12, 3.5, 2.7), of="rain", size=[8.4, 9, 13], rate=420)
r.spot("bits", (5.4, 2.5, 7.4), of="rain", size=[5, 6, 4], rate=60)
r.spot("bits", (5.4, 2.5, -1.8), of="rain", size=[5, 6, 3.4], rate=60)
r.spot("sender", (12, 1, 2.7), tags=["Water", "Wet"], size=[8, 5, 12])
r.spot("sound", (7.5, 2.4, 2.6), clip="loop_rain", volume=.8, reach=16, near=4)
r.spot("sound", (0, 3.6, 4), clip="loop_rain", volume=.32, reach=12, near=5, pitch=.72)
# Grey light from the windows, which are painted and let nothing in themselves.
for (e0, e1, hole, pw) in ((2, 3, big, 14), (3, 4, side, 9)):
    x, z, yw = along(plan[e0], plan[e1], (hole[0] + hole[1]) / 2, .12)
    r.light((x, (hole[2] + hole[3]) / 2, z), "#a9c6d2", pw, 9, kind="area", rot=(0, yw, 0), size=(hole[1] - hole[0], hole[3] - hole[2]))
r.light((.1, 3.1, 3.4), "#ffcf9a", 5.5, 9, bulb=.4)
f.home_mat(r, (0, .005, 1.25), 0, "velvet_blue", "brass_dull")
r.spawn((0, .03, 1.25), 0)
r.spot("bits", (0, 1.8, 4), of="motes", size=[5, 2.5, 6], rate=4)
r.spot("probe", (0, 1.6, 3.8), size=[7.6, 4.4, 8.2], centre=[-.1, .5, 0])
r.spot("probe", (5.8, 1.2, 2.6), size=[24, 12, 26], open=True)
r.air(ambient="#76807c", fog="#5e7078", density=.012, bounds=((3, 2, 3.8), (15, 8, 11)))
# On the landing: umbrellas, and what they brought in with them.
p = r.part("porch_stand", (-1.40, 0, -.50), porch=True, solid=True)
p.lathe([(.13, 0), (.14, .02), (.13, .44), (.14, .46), (.125, .46), (.12, .03), (0, .03)], (0, 0, 0), "tin", 18)
for k, (a, c) in enumerate(((.3, "umbrella"), (2.3, "rubber"), (4.4, "wall_teal"))):
    d = Vector((math.cos(a) * .085, 0, math.sin(a) * .085))
    p.lathe([(.006, .04), (.035, .22), (.045, .52), (.02, .72), (.008, .74)], (d.x * .5, 0, d.z * .5), c, 9, (math.degrees(d.z) * .9, 0, -math.degrees(d.x) * .9))
    top = Vector((d.x * 1.7, .74, d.z * 1.7))
    p.curve([tuple(top + Vector(q)) for q in ((0, -.02, 0), (0, .12, 0), (.03, .16, 0), (.06, .12, 0))], .009, "walnut", seg=6, steps=3)
w = r.part("porch_puddle", (-1.22, .006, -.72), porch=True, loose=True)
w.sheet(lambda u, v: (math.cos(6.2832 * u) * .34 * v * (1 + .18 * math.sin(12.566 * u + 1)), 0, -math.sin(6.2832 * u) * .22 * v), 24, 2, "vinyl")
r.spot("touch", (-1.22, .05, -.72), porch=True, sounds=["splash_0", "splash_1"], volume=.35, size=[.6, .12, .4], burst="drops", tags=["Foot", "Hand", "Finger"])
r.spot("sender", (-1.22, .05, -.72), porch=True, tags=["Water", "Wet"], radius=.2)
b = r.part("porch_boots", (1.38, 0, -.46), porch=True)
for s in (-1, 1):
    b.lathe([(.055, 0), (.058, .02), (.05, .10), (.055, .28), (.06, .30), (.05, .30)], (s * .075, 0, .04), "rubber", 14)
    b.ball(.055, (s * .078, .04, -.05), "rubber", (1, .72, 1.7), seg=12)
r.spot("bunny", (1.9, .01, 2.0), (0, -150, 0))
r.save()
