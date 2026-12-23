"""What the friends put in Pixel's building. The building itself is Assets/Scenes/Carre_Commons.unity;
here the middle of the dome is x = z = 0 and the ground floor is at y = 0.4475."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place
from mathutils import Vector
from usagi import bunny, star

r = Room("Commons", seed=9)
r.rig["dressing"] = True
rng = r.random
G, L1, L2 = .4475, 4.9475, 9.4475
D = math.sqrt(.5)
foliage = flora.foliage(r, sway=.02)
r.mat("group_art", "#ffffff", tex="group_art", gloss=.35, relief=False)
r.mat("plush", "#ffffff", tex="teddy", tile=.3, gloss=.05, wrap=.6)
r.mat("ceri_pink", "#ff9fc0", tex="cloth", tile=.4, gloss=.1, wrap=.6)
r.mat("enamel", "#ffffff", gloss=.75)
r.mat("tile_wall", "#d9efe6", tex="tiles", tile=.8, gloss=.75)
r.mat("bread", "#d99a4e", gloss=.25)
r.mat("choc", "#4a2a1c", gloss=.5)
r.mat("cream", "#fff4e2", gloss=.4)
r.mat("lamp_glass", "#fff3dc", glow="#ffcf93", power=.85, gloss=.5)
r.mat("deco_glass", "#dff3ff", glow="#9fd0f0", power=.55, gloss=.6)
r.mat("neon_pink", "#ffd3e6", glow="#ff4f9a", power=1.0)
r.mat("neon_teal", "#d6fffb", glow="#2fe0cf", power=.9)
r.mat("neon_green", "#e2ffd8", glow="#58e052", power=.8)
r.mat("ember", "#3a1a10", glow="#ff5a18", power=.8, gloss=.1)
r.mat("brick", "#8c4a38", tex="cobble", tile=1.1, gloss=.15)
r.mat("board", "#ffffff", gloss=.2)
r.mat("backstage", "#160f0c", gloss=.05)
r.mat("backstage_glow", "#ffcf8a", glow="#ffb35c", power=.95)

NW, NE, SW, SE = (-1, 1), (1, 1), (-1, -1), (1, -1)

# -- the picture ------------------------------------------------------------------------------------
# The first wall you pass, opposite the lift.
gx, gy, gw = -22.40, G + 2.12, 4.7
gh = gw * 9 / 16
p = r.part("group_art", (gx, gy, 0), (0, 90, 0), lm=1.5)
p.card(gw, gh, (0, 0, .05), "group_art")
for s in (-1, 1):
    p.box((gw + .22, .11, .09), (0, s * (gh / 2 + .055), .035), "brass", bevel=.02)
    p.box((.11, gh, .09), (s * (gw / 2 + .055), 0, .035), "brass", bevel=.02)
p.box((gw + .5, gh + .5, .02), (0, 0, 0), "deco_blue", bevel=.006)
for x in (-1.5, 0, 1.5):
    p.curve([(x, gh / 2 + .11, .03), (x, gh / 2 + .3, .16), (x, gh / 2 + .3, .34)], .009, "brass", seg=6, steps=4)
    p.cyl(.032, .5, (x - .25, gh / 2 + .27, .36), "brass", rot=(0, 0, -90), seg=12)
    r.light((gx + .85, gy + gh / 2 + .28, -x), "#ffe9cc", 2.6, 5, "spot", rot=(58, -90, 0), angle=95, bulb=.2)

# -- light ------------------------------------------------------------------------------------------
# Late sun through the dome, painted by the glass, and the day's own light from the vaults.
r.light((-15, 40, 12), "#fff1da", 46, 90, "spot", rot=(math.degrees(math.atan2(39.5, math.hypot(17.5, 13.5))), math.degrees(math.atan2(17.5, -13.5)), 0), angle=27, bulb=.05, cookie="stained_x.jpg", bounce=1.6)
r.light((0, 15.4, 0), "#bcd8f2", 1.5, 40, "area", size=(11, 11), bounce=1.5)
for x, z in ((13.3, 0), (-13.3, 0), (0, 13.3), (0, -13.3)):
    r.light((x, 13.9, z), "#cfe0f5", 1.7, 30, "area", size=(12, 2.4) if x else (2.4, 12), bounce=1.4)


def chandelier(at, drop):
    """Stepped glass and brass, the shape of a cake hung upside down."""
    c = r.part("chandelier", at, thin=True)
    c.cyl(.09, .04, (0, -.04, 0), "brass", seg=16)
    c.tube([(0, 0, 0), (0, -drop, 0)], .014, "brass", seg=6)
    for i in range(3):
        a = i * 2 * math.pi / 3
        c.tube([(0, -drop + .55, 0), (math.sin(a) * .52, -drop, math.cos(a) * .52)], .006, "brass", seg=4)
    y = -drop
    for k, (rad, h) in enumerate(((.62, .17), (.46, .17), (.30, .17), (.15, .2))):
        c.lathe([(rad * .93, y - h), (rad, y - h * .2), (rad, y)], (0, 0, 0), "lamp_glass" if k % 2 == 0 else "deco_glass", 24, caps=False)
        c.lathe([(rad * .3, y - h), (rad * .93, y - h)][::-1], (0, 0, 0), "lamp_glass", 24, caps=False)
        c.lathe([(rad + .001, y - .012), (rad + .022, y), (rad + .001, y + .014)], (0, 0, 0), "brass", 24, caps=False)
        c.lathe([(rad, y), (rad * .3, y)], (0, 0, 0), "brass", 24, caps=False)
        y -= h
    c.ball(.04, (0, y - .02, 0), "brass", seg=12)
    r.light((at[0], at[1] + y - .25, at[2]), "#ffd6a0", 5.5, 13, bulb=.35)


for x, z in ((13.0, 0), (-13.0, 0), (0, 13.0), (0, -13.0)):
    chandelier((x, 13.86, z), 5.1)
for x, z in ((19.6, 0), (-19.4, 0), (0, 19.6), (0, -19.6)):
    for y in (G, L1, L2):
        # a shallow bowl on the ceiling of each crossing
        b = r.part("bowl", (x if abs(x) < 19.5 else x * .98, y + 4.22, z))
        b.cyl(.05, .03, (0, -.03, 0), "brass", seg=12)
        b.lathe([(.05, -.24), (.24, -.20), (.33, -.11), (.34, -.09)], (0, 0, 0), "lamp_glass", 24)
        b.lathe([(.335, -.10), (.355, -.085), (.335, -.07), (.05, -.03)], (0, 0, 0), "brass", 24, caps=False)
        r.light((b.at[0], y + 3.35, b.at[2]), "#ffdfb8", 3.0, 9, bulb=.3)
# The ends of the ground floor's arms, which nothing else reaches.
for at in ((-20.7, 0), (.3, 22.4), (-.3, -22.4), (20.3, 3.3), (20.3, -3.3)):
    r.light((at[0], G + 2.7, at[1]), "#ffe4c4", 2.6, 7.5, bulb=.35)
# Pixel's pendants, one in the middle of each bay.
for sx, sz, tint in ((-1, -1, "#ffc98a"), (1, -1, "#e9a8ff"), (1, 1, "#ffd2a0"), (-1, 1, "#ffe2b8")):
    for x, z in ((15.3, 7.6), (7.6, 15.3), (9.4, 9.4)):
        r.light((x * sx, G + 2.0, z * sz), tint, 3.6, 8.5, bulb=.3)
for sz in (-1, 1):
    for y in (G + 3.2, L1 + 2.2, L2 + 2.6):
        r.light((-3.0, y, sz * 25.4), "#ffe0bb", 2.4, 8, bulb=.25)

# -- front doors ------------------------------------------------------------------------------------
LOWER = ((-5.20, -15.10), (-7.91, -7.91), (-15.10, -5.20), (15.10, -5.20), (7.91, -7.91), (5.20, -15.10), (5.20, 15.10), (7.91, 7.91), (15.10, 5.20), (-15.10, 5.20), (-7.91, 7.91), (-5.20, 15.10))
UPPER = ((-4.40, -14.70), (-7.11, -7.11), (-14.70, -4.40), (14.70, -4.40), (7.11, -7.11), (4.40, -14.70), (4.40, 14.70), (7.11, 7.11), (14.70, 4.40), (-14.70, 4.40), (-7.11, 7.11), (-4.40, 14.70))
YAW = (-90, 225, 180, 180, 135, 90, 90, 45, 0, 0, -45, -90)
DOORS = {f"L{k + 1}-{i + 1:02}": ((x, (L1, L2)[k], z), YAW[i]) for k, row in enumerate((LOWER, UPPER)) for i, (x, z) in enumerate(row)}
PHANTOM = "L2-09"


def leaf(p, x0, colour):
    """A front door, its hinges at x0, facing out over the gallery (-z)."""
    w, h = 1.50, 3.08
    c = x0 + w / 2 if x0 < 0 else x0 - w / 2
    p.box((w, h, .05), (c, h / 2 + .005, 0), colour, bevel=.004)
    for y, hh in ((.55, .78), (1.62, 1.10), (2.63, .62)):
        for s in (-1, 1):
            p.box((w * .37, hh, .02), (c + s * w * .225, y, -.028), colour, bevel=.012)
    for k in range(5):
        p.box((.016, .52 - abs(k - 2) * .13, .012), (c + (k - 2) * .07, 2.62, -.044), "brass", bevel=.003)
    p.lathe([(.0, 0), (.036, .004), (.03, .03), (.014, .036), (.012, .055)][::-1], (c + w * .42 * (1 if x0 < 0 else -1), 1.05, -.025), "brass", 14, (-90, 0, 0))
    p.lathe([(.055, -.008), (.066, 0), (.055, .008)], (c, 1.52, -.055), "brass", 18, (90, 0, 0), caps=False)
    p.ball(.018, (c, 1.585, -.045), "brass", seg=8)


for name, (at, yaw) in DOORS.items():
    m = place(at, (0, yaw, 0))
    q = lambda x, y, z, m=m: tuple(m @ Vector((x, y, z)))
    upper = name[1] == "2"
    # A lamp each side.
    lamp = r.part("sconce", at, (0, yaw, 0))
    for s in (-1, 1):
        x = s * 1.32
        lamp.box((.07, .46, .02), (x, 2.05, -.19), "brass", bevel=.008)
        lamp.lathe([(.022, 0), (.05, .05), (.075, .22), (.08, .235)], (x, 1.98, -.27), "lamp_glass", 12)
        lamp.lathe([(.0, -.02), (.02, -.012), (.026, .004)], (x, 1.98, -.27), "brass", 10)
        lamp.box((.02, .02, .08), (x, 2.0, -.225), "brass", bevel=0)
    r.light(q(0, 2.7, -1.2), "#ffe0b8", 1.9, 6, bulb=.3)
    if name == PHANTOM:
        continue
    d = r.part("vacant " + name, q(0, 0, .02), (0, yaw, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.6, cooldown=.18))
    leaf(d, -.75, "deco_blue" if upper else "verdigris")

# -- don't look at that -------------------------------------------------------------------------------
at, yaw = DOORS[PHANTOM]
m = place(at, (0, yaw, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
back = r.part("backstage", at, (0, yaw, 0))
for size, c in (((2.0, 3.5, .05), (0, 1.7, 1.5)), ((.05, 3.5, 1.4), (-1.0, 1.7, .85)), ((.05, 3.5, 1.4), (1.0, 1.7, .85)), ((2.0, .05, 1.4), (0, 3.4, .85)), ((2.0, .05, 1.5), (0, -.02, .85))):
    back.box(size, c, "backstage", bevel=0)
glow = r.part("backstage_glow", q(0, 0, 1.44), (0, yaw, 0), loose=True)
glow.card(1.9, 3.2, (0, 1.6, 0), "backstage_glow", (0, 180, 0))
# Somebody is conducting. It is only ever a shape.
sh = lambda x, y, rad, sc=(1, 1, .1): glow.ball(rad, (x, y, -.05), "black", sc, 12)
sh(.18, 1.62, .11); sh(.18, 1.25, .2, (.9, 1.5, .1)); sh(.18, .75, .2, (.8, 2.2, .1))
glow.tube([(.05, 1.4, -.05), (-.2, 1.55, -.05), (-.38, 1.85, -.05), (-.52, 2.15, -.05)], [.05, .04, .03, .006], "black", seg=6)
glow.tube([(.3, 1.4, -.05), (.52, 1.3, -.05), (.62, 1.5, -.05)], [.05, .04, .03], "black", seg=6)
hinge = q(-.75, 0, .02)
d = r.part("phantom_door", hinge, (0, yaw, 0), turned=True, shy=dict(ajar=22, clip="loop_orchestra", volume=.75, reach=20, mark=[.75, 1.5, -.25], nerve=7, sliver="backstage_glow",
           light=dict(colour="#ffb760", power=3, reach=5, at=[0, .2, 1.1], bulb=.3)))
leaf(d, 0, "deco_blue")
r.collider((1.5, 3.1, .1), q(0, 1.55, .05), (0, yaw, 0))

# -- green things -----------------------------------------------------------------------------------------
# They stand along one side of each arm, turning with the building, and never opposite one another.
turn = lambda x, z, n: ((x, z), (-z, x), (-x, -z), (z, -x))[n]
for i in range(4):
    for j, spot in enumerate(((8.15, -4.15), (18.75, 4.2 if i != 0 else -4.2))):
        k = i * 2 + j
        x, z = turn(*spot, i)
        t = r.part("planter", (x, G, z), solid=True)
        flora.pot(t, (0, 0, 0), .33, .56, ("deco_blue_gloss", "verdigris_gloss", "enamel")[k % 3])
        t.lathe([(.318, .40), (.334, .415), (.322, .43)], (0, 0, 0), "brass", 20, caps=False)
        g = r.part("plant", (x, G + .47, z), swing=dict(stands=True, sounds=["rustle_0", "rustle_1"], volume=.35, stiffness=16, damping=2, push=9, limit=7), loose=True)
        if k % 3 == 0:
            flora.rubber_plant(g, (0, 0, 0), 1.7, foliage, leaves=30)
        elif k % 3 == 1:
            flora.palm(g, (0, 0, 0), 2.0, foliage, fronds=12)
        else:
            flora.snake_plant(g, (0, 0, 0), 1.25, "leaf_dark", blades=14)
# Tall ones where the arms meet the middle, so that you never quite see all of it at once.
for i in range(4):
    x, z = turn(8.25, 3.95, i)
    t = r.part("big_tub", (x, G, z), solid=True)
    t.box((.98, .62, .98), (0, .31, 0), "deco_blue_gloss", (0, 45, 0), bevel=.05)
    for y in (.10, .53):
        t.box((1.0, .025, 1.0), (0, y, 0), "brass", (0, 45, 0), bevel=.008)
    t.box((.86, .02, .86), (0, .625, 0), "soil", (0, 45, 0), bevel=0)
    g = r.part("ficus", (x, G + .6, z), thin=True, loose=True)
    lean = rng.uniform(-.2, .2)
    g.curve([(0, 0, 0), (lean, .9, .1), (-.05, 1.8, -.05), (.05, 2.5, 0)], [.07, .055, .045, .03], "bark", seg=8)
    for a in range(5):
        b = a * 2.51
        g.curve([(0, 1.7, 0), (math.cos(b) * .4, 2.2, math.sin(b) * .4), (math.cos(b) * .75, 2.5 + .1 * a, math.sin(b) * .75)], [.03, .02, .012], "bark", seg=5, steps=3)
        flora.puff(g, (math.cos(b) * .72, 2.6 + .12 * a, math.sin(b) * .72), .55, foliage, count=46, size=.34, colour="#2d6b3c", tip="#7fb45a")
    flora.puff(g, (0, 3.35, 0), .62, foliage, count=56, size=.34, colour="#2d6b3c", tip="#8fc466")
    for a in range(7):
        b = a * .9 + i
        flora.fern(g, (math.cos(b) * .32, .04, math.sin(b) * .32), .42, foliage, fronds=6)

# -- the kitchen --------------------------------------------------------------------------------------------
# North-east. The counter was Pixel's; the hands behind it are the kitchen from Hallowing Wood, tidied.
kx = 19.86                          # the end wall, facing -x
m = place((kx, G, 7.45), (0, -90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
k = r.part("kitchen", (kx, G, 7.45), (0, -90, 0), solid=True)
W = 4.5
k.box((W, .10, .54), (0, .05, .29), "ink", bevel=0)
k.box((W, .78, .60), (0, .49, .31), "verdigris", bevel=.004)
k.box((W + .04, .045, .68), (0, .90, .335), "walnut", bevel=.012)
k.box((W, .72, .03), (0, 1.285, .02), "tile_wall", bevel=0)
k.box((W, .02, .04), (0, 1.655, .03), "brass", bevel=.004)
for i in range(7):
    x = -W / 2 + W / 7 * (i + .5)
    if i in (2, 3):
        continue
    k.box((W / 7 - .05, .66, .025), (x, .50, .62), "verdigris", bevel=.012)
    k.box((W / 7 - .19, .50, .012), (x, .50, .636), "verdigris_gloss", bevel=.006)
    k.tube([(x + .16, .72, .636), (x + .16, .72, .665), (x + .16, .60, .665), (x + .16, .60, .636)], .006, "brass", seg=6)
# the range
x0 = -W / 2 + W / 7 * 3
k.box((1.22, .84, .64), (x0, .50, .335), "enamel", bevel=.02, colour="#22344d")
k.box((1.26, .05, .70), (x0, .905, .345), "iron", bevel=.012)
for s in (-1, 1):
    k.box((.50, .42, .03), (x0 + s * .29, .42, .665), "enamel", bevel=.012, colour="#22344d")
    k.box((.32, .20, .012), (x0 + s * .29, .44, .682), "ember", bevel=.004)
    k.tube([(x0 + s * .29 - .19, .68, .67), (x0 + s * .29 - .19, .68, .71), (x0 + s * .29 + .19, .68, .71), (x0 + s * .29 + .19, .68, .67)], .009, "brass", seg=6)
for i in range(5):
    k.lathe([(0, .03), (.018, .028), (.022, 0)][::-1], (x0 - .4 + .2 * i, .79, .66), "brass", 12, (90, 0, 0))
for i, (bx, bz) in enumerate(((-.36, .20), (0, .20), (.36, .20), (-.36, .50), (0, .50), (.36, .50))):
    k.lathe([(.10, .0), (.105, .012), (.09, .016)], (x0 + bx, .93, bz), "ink", 16, caps=False)
    r.spot("flame", q(x0 + bx, .935, bz), name="burner", size=[.13, .045, .13], material="flame_blue", out=None if i in (1, 3) else True)
hood = r.part("hood", (kx, G, 7.45), (0, -90, 0))
hood.prism([(-.72, 0), (.72, 0), (.72, .62), (-.72, .62)], .16, (x0, 2.05, .01), "copper", bevel=.01)
hood.sheet(lambda u, v: (x0 - (u - .5) * (1.40 - 1.0 * v), 2.21 + 1.4 * v, .60 - .32 * v), 6, 6, "copper")
for s in (-1, 1):
    hood.sheet(lambda u, v, s=s: (x0 + s * (.70 - .50 * v), 2.21 + 1.4 * v, .01 + (.59 - .32 * v) * (1 - u if s < 0 else u)), 4, 6, "copper")
hood.box((.42, .75, .28), (x0, 3.9, .15), "copper", bevel=.01)
hood.tube([(x0 - .74, 2.13, .64), (x0 + .74, 2.13, .64)], .010, "brass", seg=6)
for i in range(5):
    x = x0 - .58 + .29 * i
    pan = r.part("copper_pan", q(x, 2.12, .64), (0, -90, 0), swing=dict(sounds=["plate_0", "plate_1", "bell_deep"][:2], volume=.5, stiffness=30, damping=.8, push=50, limit=45, margin=.02), loose=True)
    rad = .15 - .016 * i
    pan.box((.022, .20, .007), (0, -.115, 0), "brass", bevel=.002)
    pan.lathe([(0, 0), (rad * .9, .002), (rad, .012), (rad * 1.03, .055)], (0, -.21 - rad, .03), "copper", 20, (-90, 0, 0), caps=False)
    pan.lathe([(0, 0), (rad * .9, .002), (rad, .012), (rad * 1.03, .055)][::-1], (0, -.21 - rad, .028), "steel", 20, (-90, 0, 0), caps=False)
# a pot of something, and the kettle
pt = r.part("stock_pot", q(x0, .95, .20), solid=True, touch=dict(sounds=["plate_1"], volume=.4))
pt.lathe([(.13, 0), (.14, .01), (.14, .17), (.148, .175)], (0, 0, 0), "copper", 22)
for s in (-1, 1):
    pt.curve([(0, .13, s * .138), (.05, .14, s * .18), (-.05, .14, s * .18), (0, .13, s * .138)], .007, "brass", seg=5, steps=4)
r.part("stew", q(x0, 1.10, .20), water=dict(deep=.1, sounds=["drip_1", "drip_2"], send=["Hot", "Consumable", "ConsumableFood"]), loose=True).lathe([(.135, 0), (0, .001)], (0, 0, 0), "choc", 20, caps=False)
r.spot("bits", q(x0, 1.32, .20), of="steam", size=[.2, .3, .2], rate=5)
ke = r.part("kettle", q(x0 - .36, .955, .50), (0, -60, 0), grab=dict(name="Kettle", mass=.7, pour=dict(lip=[0, .16, .17]), sounds=["plate_0"], volume=.4), loose=True, turned=True)
ke.lathe([(.09, 0), (.115, .02), (.11, .09), (.07, .15), (.045, .16), (.0, .172)], (0, 0, 0), "enamel", 22, colour="#c23343")
ke.ball(.014, (0, .18, 0), "ink", seg=8)
ke.curve([(0, .06, .095), (0, .09, .145), (0, .155, .17)], [.02, .015, .011], "enamel", seg=8, colour="#c23343")
ke.curve([(0, .13, .06), (0, .235, .05), (0, .235, -.05), (0, .13, -.06)], .008, "ink", seg=6)
# the sink
sx_ = W / 2 - W / 7 * 1.5
k.box((.66, .03, .46), (sx_, .925, .34), "enamel", bevel=.01)
k.box((.56, .012, .36), (sx_, .939, .34), "steel", bevel=.004)
r.part("sink_water", q(sx_, .950, .34), (0, -90, 0), water=dict(deep=.15, sounds=["splash_0", "drip_0"]), loose=True).lathe([(.17, 0), (0, .001)], (0, 0, 0), "water_clear", 24, caps=False)
k.lathe([(.17, .0), (.178, .006), (.186, .0)], (sx_, .946, .34), "steel", 24, caps=False)
k.curve([(sx_, .93, .09), (sx_, 1.24, .09), (sx_, 1.30, .20), (sx_, 1.20, .30)], .013, "brass", seg=8)
for s in (-1, 1):
    k.lathe([(.02, 0), (.022, .05), (.01, .055)], (sx_ + s * .13, .93, .09), "brass", 10)
    k.tube([(sx_ + s * .13 - .035, .995, .09), (sx_ + s * .13 + .035, .995, .09)], .006, "brass", seg=5)
r.spot("bits", q(sx_, 1.18, .30), of="drip", size=[.01, .05, .01], rate=1.2)
# shelves of cups; a cup rings if you brush it
for y in (1.92, 2.28):
    for x1, x2 in ((-W / 2, x0 - .86), (x0 + .86, W / 2)):
        k.box((x2 - x1, .03, .24), ((x1 + x2) / 2, y, .13), "walnut", bevel=.008)
        for x in (x1 + .12, x2 - .12):
            k.curve([(x, y - .16, .015), (x, y - .03, .06), (x, y - .015, .21)], .008, "brass", seg=5, steps=3)
        n = int((x2 - x1) / .15)
        for i in range(n):
            x = x1 + .10 + i * .15
            c = ("#efe6d2", "#c23343", "#1f5f86", "#2f7d63", "#d9a64e", "#e58fb0")[rng.randrange(6)]
            if rng.random() < .6:
                k.lathe([(.034, 0), (.042, .01), (.044, .085), (.039, .085), (.036, .02)], (x, y + .015, .13), "enamel", 12, caps=False, colour=c)
                k.curve([(x + .042, y + .08, .13), (x + .075, y + .07, .13), (x + .07, y + .035, .13), (x + .042, y + .03, .13)], .005, "enamel", seg=4, steps=3, colour=c)
            else:
                k.lathe([(.05, 0), (.052, .1), (.045, .13), (.03, .135), (0, .15)], (x, y + .015, .13), "enamel", 12, colour=c)
r.spot("touch", q(-W / 2 + .5, 2.05, .14), (0, -90, 0), name="cups", size=[1.0, .5, .24], sounds=["tink_0", "tink_1", "tink_2"], volume=.35)
hb = r.part("herbs", q(W / 2 - .28, .925, .20), swing=dict(stands=True, sounds=["rustle_1"], volume=.3, stiffness=20, damping=2, push=10, limit=9), loose=True)
flora.pot(hb, (0, 0, 0), .075, .12, "copper")
flora.puff(hb, (0, .19, 0), .11, foliage, count=40, size=.35, colour="#3f7d3a", tip="#9cc95c")
# bread, on a board
bd = r.part("bread_board", q(-W / 2 + .5, .925, .36), (0, -78, 0))
bd.box((.5, .02, .28), (0, .01, 0), "oak", bevel=.008)
lf = r.part("loaf", q(-W / 2 + .5, .945, .36), (0, -78, 0), edible=dict(stages=["loaf_heel"], returns=40, name="Bread", bite="bite", crumbcolour="#d99a4e"))
for i in range(6):
    lf.ball(.075, (-.13 + .052 * i, .055, 0), "bread", (.62, .8, 1.05), 12)
r.part("loaf_heel", q(-W / 2 + .5, .945, .36), (0, -78, 0), loose=True).ball(.075, (-.13, .055, 0), "bread", (.62, .8, 1.05), 12)
r.light(q(x0, 2.0, .55), "#ffd9a5", 1.6, 3.5, bulb=.15)
r.light(q(0, 2.9, 1.4), "#ffe0b4", 3.4, 7, bulb=.25)

# the counter: coffee for whoever is awake, and things from the oven
m = place((9.91, 1.488, 9.91), (0, 225, 0))      # +z is towards the middle of the building
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
for i in range(3):
    x = -.55 - .27 * i
    for n_, dry in (("coffee", False), ("coffee_dry", True)):
        name = n_ + ("" if i == 0 else f"_{i + 1}")
        kw = dict(loose=True) if dry else dict(edible=dict(drink=True, hot=True, stages=["coffee_dry" + ("" if i == 0 else f"_{i + 1}")], returns=25, name="Coffee"))
        c = r.part(n_, q(x, 0, .22), (0, 40 * i, 0), **kw)
        f.mug(c, (0, 0, 0), ("deco_blue_gloss", "verdigris_gloss", "cream")[i], .085, .042, yaw=40 * i, drink=None if dry else "choc")
st_ = r.part("cake_stand", q(.62, 0, .08))
st_.lathe([(.09, 0), (.095, .01), (.02, .03), (.018, .13), (.05, .15)], (0, 0, 0), "brass", 18)
st_.lathe([(.19, .15), (.21, .158), (.205, .166), (0, .164)], (0, 0, 0), "white", 28)
for i in range(6):
    a = i / 6 * 6.283
    p_ = q(.62 + .115 * math.cos(a), .167, .08 + .115 * math.sin(a))
    c = r.part("croissant", p_, (0, 60 * i, 0), edible=dict(stages=["croissant_bit" + ("" if i == 0 else f"_{i + 1}")], returns=30, name="Croissant", bite="bite", crumbcolour="#d99a4e"))
    c.curve([(-.055, .012, .02), (-.03, .024, -.008), (0, .028, -.016), (.03, .024, -.008), (.055, .012, .02)], [.008, .021, .027, .021, .008], "bread", seg=8, steps=3)
    h = r.part("croissant_bit", p_, (0, 60 * i, 0), loose=True)
    h.curve([(0, .028, -.016), (.03, .024, -.008), (.055, .012, .02)], [.024, .021, .008], "bread", seg=8, steps=3)
bell = r.part("counter_bell", q(1.28, 0, .2), touch=dict(sounds=["ding"], volume=.6, cooldown=.15, margin=.03))
bell.lathe([(.05, 0), (.052, .01), (.045, .014)], (0, 0, 0), "ink", 18)
bell.lathe([(.046, .016), (.044, .034), (.028, .052), (.006, .058), (.006, .066), (0, .068)], (0, 0, 0), "brass", 20)
r.spot("bits", q(-1.0, .2, -.15), of="steam", size=[.3, .3, .2], rate=3)

# -- the hearth --------------------------------------------------------------------------------------------------
# South-west, at the far end of the velvet lounge.
m = place((-19.84, G, -7.5), (0, 90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
h = r.part("hearth", (-19.84, G, -7.5), (0, 90, 0), solid=True)
for s in (-1, 1):
    h.box((.42, 1.28, .52), (s * .78, .64, .26), "limestone", bevel=.02)
    h.box((.30, 1.0, .03), (s * .78, .62, .53), "verdigris", bevel=.01)
    h.box((.02, .8, .012), (s * .78, .62, .548), "brass", bevel=.002)
h.box((1.18, .34, .52), (0, 1.11, .26), "limestone", bevel=.01)
h.box((2.26, .09, .68), (0, 1.325, .32), "walnut", bevel=.02)
h.box((1.16, .95, .03), (0, .47, .03), "brick", bevel=0)
for s in (-1, 1):
    h.box((.03, .95, .46), (s * .56, .47, .26), "brick", bevel=0)
h.box((2.3, .06, 1.0), (0, .03, .5), "marble_black", bevel=.01)
h.prism([(-.9, 0), (.9, 0), (.9, .40), (-.9, .40)], 2.8, (0, 1.37, .0), "limestone", bevel=.01)
for i in range(9):
    a = math.radians(-60 + 15 * i)
    h.box((.022, .50 - .03 * abs(i - 4), .014), (math.sin(a) * .52, 2.15 + math.cos(a) * .52, .41), "brass", (0, 0, -math.degrees(a)), bevel=.003)
h.lathe([(.0, .02), (.14, .02), (.16, .0)][::-1], (0, 2.15, .40), "brass", 24, (90, 0, 0), caps=False)
for i, (x, y, z, yw, tl) in enumerate(((-.12, .16, .26, 12, 4), (.14, .16, .30, -14, -3), (0, .27, .27, 80, 10), (.02, .30, .22, -30, -8))):
    a, b = math.radians(yw), math.radians(tl)
    d_ = Vector((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b))) * .29
    h.tube([tuple(Vector((x, y, z)) - d_), tuple(Vector((x, y, z)) + d_)], .055, "bark", seg=9)
h.ball(.3, (0, .09, .27), "ember", (1.2, .25, .6), 12)
for i, (x, z, s) in enumerate(((0, .27, .50), (-.2, .3, .34), (.21, .26, .38))):
    r.spot("flame", q(x, .17, z), (0, 90, 0), name="log_fire", size=[s * .55, s, s * .55], relights=40, nouse=None if i == 0 else True,
           **(dict(light=dict(colour="#ff9a45", power=5, reach=6, bulb=.3)) if i == 0 else {}))
r.spot("sound", q(0, .4, .5), clip="loop_fire", volume=.45, reach=8, near=1)
r.spot("bits", q(0, .8, .3), of="embers", size=[.6, .8, .2], rate=5)
r.light(q(0, .55, .9), "#ff9a4a", 2.6, 5.5, bulb=.3)
for i, x in enumerate((-.72, -.5, .62)):
    cn = r.part("mantel_candle", q(x, 1.37, .34))
    f.candle(cn, (0, 0, 0), .028, (.16, .10, .13)[i], "cream", "brass")
    r.spot("flame", q(x, 1.374 + (.16, .10, .13)[i] * .98, .34), name="mantel_flame", size=[.022, .05, .022], light=dict(colour="#ffb868", power=.35, reach=1.6, bulb=.03) if i == 0 else None)
for i, (x, c) in enumerate(((-.2, "#c23343"), (.08, "#2f7d63"), (.34, "#1f5f86"))):
    sk = r.part("stocking", q(x * 1.9 - .05, 1.31, .665), (0, 90, 0), swing=dict(sounds=["cloth_0", "cloth_1"], volume=.4, stiffness=22, damping=1.6, push=36, limit=40), loose=True)
    sk.plate([(-.06, 0), (.06, 0), (.065, -.22), (.075, -.30), (.17, -.33), (.17, -.40), (.03, -.42), (-.06, -.36), (-.065, -.2)], .05, (0, 0, -.02), "board", bevel=.012, colour=c)
    sk.box((.15, .07, .075), (0, -.02, .005), "plush", bevel=.02)
for s, yw in ((-1, 62), (1, 118)):
    ax, ay, az = q(s * 1.42, 0, 2.05)
    ch = r.part("armchair", (ax, G, az), solid=True)
    f.sofa(ch, (0, 0, 0), yaw=yw + 90 if s < 0 else yw + 90, width=.95, cloth="velvet_red", feet="brass")
f.rug(r.part("hearth_rug", q(0, .003, 1.9)), (0, 0, 0), (2.6, 1.9), "carpet_cream", "velvet_green", yaw=90)

# -- the mirror ------------------------------------------------------------------------------------------------------
m = place((-7.5, G, -19.84), (0, 0, 0))
mr = r.part("mirror_frame", (-7.5, G, -19.84))
for s in (-1, 1):
    mr.box((.10, 2.7, .08), (s * 1.42, 1.42, .04), "brass", bevel=.02)
mr.box((2.94, .10, .08), (0, .12, .04), "brass", bevel=.02)
for i, w in enumerate((2.94, 2.3, 1.6, .9)):
    mr.box((w, .10, .08 - .012 * i), (0, 2.80 + .10 * i, .04), "brass" if i % 2 == 0 else "deco_blue_gloss", bevel=.015)
mr.box((2.76, 2.64, .012), (0, 1.44, .012), "ink", bevel=0)
r.spot("mirror", (-7.5, G + 1.44, -19.80), (0, 0, 0), name="lounge_mirror", size=[2.74, 2.58])
for s in (-1, 1):
    gl = r.part("mirror_lamp", (-7.5 + s * 1.62, G + 1.9, -19.84), lamp=dict(bulb="lamp_glass", light=dict(colour="#ffdcb0", power=1.1, reach=3.2, at=[0, 0, .2], bulb=.1)))
    gl.box((.06, .5, .02), (0, 0, .01), "brass", bevel=.006)
    gl.cyl(.045, .40, (0, -.2, .09), "lamp_glass", seg=14, bevel=.015)
r.light((-7.5, G + 2.6, -18.4), "#ffe3c0", 1.8, 4, bulb=.2)

# -- the arcade ---------------------------------------------------------------------------------------------------------
# A rabbit in lights, on the chamfered wall behind the machines.
m = place((11.30, G + 2.62, -11.30), (0, -45, 0))
nz = r.part("neon_usagi", (11.30, G + 2.62, -11.30), (0, -45, 0), lamp=dict(bulb="neon_pink", text="Neon", light=dict(colour="#ff5aa6", power=3.2, reach=5, at=[0, 0, .5], bulb=.4)))
P = lambda pts: [(x, y, .05) for x, y in pts]
head = [(math.cos(a) * .34, math.sin(a) * .28 - .1) for a in [math.radians(128 + 284 * i / 24) for i in range(25)]]
nz.tube(P(head), .013, "neon_pink", seg=7)
for s in (-1, 1):
    nz.curve(P([(s * .20, .12), (s * .30, .45), (s * .22, .72), (s * .10, .66), (s * .06, .30), (s * .045, .17)]), .013, "neon_pink", seg=7)
    nz.ball(.022, (s * .13, -.06, .05), "neon_pink", seg=8)
    nz.tube(P([(s * .22, -.17), (s * .42, -.14)]), .007, "neon_pink", seg=5)
nz.curve(P([(-.05, -.16), (-.025, -.19), (0, -.16), (.025, -.19), (.05, -.16)]), .009, "neon_pink", seg=6)
nz.box((.9, .02, .015), (0, .0, .01), "ink", bevel=0)
lk = r.part("neon_leek", (10.32, G + 2.55, -12.28), (0, -45, 0), lamp=dict(bulb="neon_teal", text="Neon", light=dict(colour="#35e0cc", power=1.6, reach=4, at=[0, 0, .4], bulb=.3)))
lk.tube(P([(-.02, -.45), (-.02, .12)]), .013, "neon_teal", seg=7)
lk.tube(P([(.05, -.45), (.05, .12)]), .013, "neon_teal", seg=7)
lk.curve(P([(-.02, .12), (-.10, .34), (-.24, .46)]), .013, "neon_teal", seg=7)
lk.curve(P([(.015, .14), (.02, .36), (-.02, .56)]), .013, "neon_teal", seg=7)
lk.curve(P([(.05, .12), (.14, .32), (.27, .40)]), .013, "neon_teal", seg=7)
for x, z, c in ((8.0, -15.3, "#ff6fb0"), (15.3, -8.0, "#53d8d0"), (9.6, -9.6, "#b08cff")):
    r.light((x, G + 1.3, z), c, 2.2, 5, bulb=.3)

# A claw machine with nothing in it but rabbits. The front is real glass.
m = place((19.42, G, -7.4), (0, -90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
cl = r.part("claw_machine", (19.42, G, -7.4), (0, -90, 0), solid=True)
cl.box((1.16, .80, .96), (0, .40, 0), "enamel", bevel=.03, colour="#e58fb0")
cl.box((1.16, .26, .96), (0, 2.08, 0), "enamel", bevel=.03, colour="#e58fb0")
cl.box((1.02, .03, .84), (0, .81, 0), "cream", bevel=0)
cl.box((1.02, 1.18, .02), (0, 1.40, -.44), "deco_blue", bevel=0)
for sx in (-1, 1):
    for sz in (-1, 1):
        cl.box((.05, 1.18, .05), (sx * .54, 1.38, sz * .44), "brass", bevel=.008)
cl.box((.66, .06, .22), (0, .74, .56), "ink", (14, 0, 0), bevel=.015)
cl.box((.34, .28, .02), (-.28, .30, .485), "ink", bevel=.01)
cl.text("USAGI", .20, (0, 2.08, .485), "neon_pink", depth=.02)
cl.lathe([(.012, 0), (.012, .10)], (.18, .77, .57), "steel", 8)
cl.ball(.03, (.18, .89, .57), "neon_pink", seg=12)
cl.ball(.035, (-.14, .775, .60), "neon_teal", (1, .5, 1), 12)
for i in range(11):
    x, z = rng.uniform(-.38, .38), rng.uniform(-.28, .1)
    bunny(cl, (x, .82, z), rng.uniform(-60, 60), rng.uniform(.19, .25), ("#ffffff", "#ffd0df", "#c9efe2", "#dccbff", "#ffe6b0")[i % 5], tilt=rng.uniform(-25, 10), seg=8)
cw = r.part("claw", q(.05, 1.94, .0), swing=dict(sounds=["creak_0"], volume=.2, stiffness=12, damping=.6, push=30, limit=25), idle=None, loose=True)
cw.tube([(0, 0, 0), (0, -.34, 0)], .006, "ink", seg=5)
cw.lathe([(.05, -.42), (.06, -.38), (.03, -.33)], (0, 0, 0), "steel", 14)
for i in range(3):
    a = i * 2.094
    cw.curve([(math.sin(a) * .04, -.41, math.cos(a) * .04), (math.sin(a) * .13, -.47, math.cos(a) * .13), (math.sin(a) * .05, -.59, math.cos(a) * .05)], .009, "steel", seg=6, steps=4)
r.part("claw_pane", q(0, 1.38, .445), (0, -90, 0), shatter=dict(count=60, blow=2.4, mends=40)).box((1.02, 1.12, .012), (0, 0, 0), "glass_clear", bevel=0)
for sx in (-1, 1):
    r.part("claw_side", q(sx * .545, 1.38, 0), (0, -90, 0), loose=True).box((.012, 1.12, .84), (0, 0, 0), "glass_clear", bevel=0)
for i, (x, c) in enumerate(((-.2, "#ffffff"), (.06, "#ffd0df"), (.31, "#c9efe2"))):
    b = r.part("prize", q(x, .83, .27), (0, -90 + 12 * (i - 1), 0), grab=dict(name="Usagi", mass=.3, sounds=["squeak"], volume=.4), loose=True)
    bunny(b, (0, 0, 0), 0, .25, c, seg=10)
r.light(q(0, 1.9, .2), "#fff0f6", 1.1, 2.2, bulb=.12)
# A prize shelf at the other end, where the machine that takes your money would like you to look.
m = place((7.5, G, -19.84), (0, 0, 0))
ps = r.part("prize_wall", (7.5, G, -19.84), solid=True)
ps.box((3.0, .96, .5), (0, .48, .25), "paint_gloss", bevel=.02, colour="#30205c")
ps.box((3.06, .05, .58), (0, .985, .27), "marble_black", bevel=.01)
ps.box((3.0, 2.0, .04), (0, 2.05, .02), "paint", bevel=.01, colour="#30205c")
for i, y in enumerate((1.55, 2.05, 2.55)):
    ps.box((2.8, .035, .28), (0, y, .16), "brass_dull", bevel=.008)
    for j in range(7 - i % 2):
        x = -1.2 + .4 * j + .2 * (i % 2)
        if (i + j) % 3:
            bunny(ps, (x, y + .018, .16), rng.uniform(-20, 20), rng.uniform(.18, .25), ("#ffffff", "#ffd0df", "#c9efe2", "#dccbff", "#ffe6b0", "#bfe3ff")[(i * 3 + j) % 6], seg=8)
        else:
            star(ps, (x, y + .14, .16), (0, rng.uniform(-20, 20), 0), .12, ("brass", "ceri_pink")[j % 2], .07)
r.light((7.5, G + 3.0, -18.7), "#ffd0ee", 2.4, 4, bulb=.2)

# -- games ------------------------------------------------------------------------------------------------------------------
m = place((-7.5, G + 1.75, 19.84), (0, 180, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
db = r.part("dartboard", (-7.5, G + 1.75, 19.84), (0, 180, 0), touch=dict(tags=["Projectile", "Weapon", "Hand", "Finger"], sounds=["wood_1"], volume=.6, cooldown=.05, radius=.26, at_local=[0, 0, -.06]))
db.lathe([(.42, 0), (.45, .015), (.44, .05), (.40, .055)], (0, 0, 0), "walnut", 32, (90, 0, 0))
for i in range(20):
    a0, a1 = math.radians(18 * i - 9), math.radians(18 * i + 9)
    for j, (ra, rb) in enumerate(((.016, .10), (.10, .115), (.115, .175), (.175, .19))):
        c = (("#1a1d22", "#efe6d2"), ("#a83240", "#2f7d63"))[j % 2][i % 2]
        db.prism([(math.sin(a0) * ra, -math.cos(a0) * ra), (math.sin(a1) * ra, -math.cos(a1) * ra), (math.sin(a1) * rb, -math.cos(a1) * rb), (math.sin(a0) * rb, -math.cos(a0) * rb)], .012, (0, 0, .05), "board", (90, 0, 0), colour=c)
db.lathe([(.26, .048), (.26, .058), (.19, .058)], (0, 0, 0), "ink", 32, (90, 0, 0), caps=False)
db.cyl(.016, .016, (0, 0, .05), "board", rot=(90, 0, 0), seg=14, colour="#a83240")
rk = r.part("dart_rack", q(.75, -.1, 0), (0, 180, 0))
rk.box((.36, .06, .09), (0, 0, .045), "walnut", bevel=.01)
for i in range(3):
    d = r.part("dart", q(.65 + .1 * i, -.055, .05), (0, 180, 0), grab=dict(name="Dart", mass=.05, tags_out=["Projectile", "DamageSharp"], tip=[0, -.07, 0], radius=.03, point=[0, -1, 0], sounds=["tink_1"], volume=.2), loose=True)
    d.tube([(0, -.08, 0), (0, -.03, 0)], [.001, .002], "steel", seg=5)
    d.tube([(0, -.03, 0), (0, .03, 0)], .005, "brass", seg=8)
    d.tube([(0, .03, 0), (0, .08, 0)], .0025, "ink", seg=5)
    for s in (0, 90):
        d.card(.034, .045, (0, .085, 0), "ribbon_", (0, s, 0), both=True)
r.mat("ribbon_", ("#c23343"), gloss=.4, twosided=True)
r.light(q(0, 1.0, 1.2), "#ffe6c0", 2.0, 4, bulb=.15)
# The far end of the games: a window seat with no window and a great many cushions.
m = place((-19.84, G, 7.5), (0, 90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
ws = r.part("nook", (-19.84, G, 7.5), (0, 90, 0), solid=True)
ws.box((3.6, .38, .86), (0, .19, .43), "walnut", bevel=.012)
ws.box((3.5, .14, .80), (0, .45, .43), "velvet_blue", bevel=.045, segments=2)
for i in range(6):
    f.cushion(ws, (-1.45 + .58 * i, .70, .16 + .04 * (i % 2)), .46, ("velvet_red", "velvet_green", "carpet_cream", "ceri_pink")[i % 4], (-14, 0, rng.uniform(-14, 14)))
for i in range(11):
    a = (i - 5) / 5
    ws.box((.03, .9 - .5 * abs(a), .02), (a * 1.35, 1.95 - .10 * abs(a), .015), "brass", bevel=.005)
for x in (-1.1, 0, 1.1):
    r.spot("seat", q(x, .53, .5), (0, 90, 0), name="nook")
r.light(q(0, 2.5, 1.3), "#ffdca8", 2.2, 5, bulb=.2)

# -- the board -----------------------------------------------------------------------------------------------------------------
# Fingers and chalk draw, palms and the sponge rub out. Whatever is on it is gone in a quarter of an hour.
m = place((9.80, G + 1.17, 16.9), (0, -90, 1.1))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
cb = r.part("chalkboard", (9.80, G + 1.17, 16.9), (0, -90, 1.1), solid=True)
cb.box((2.5, 1.02, .03), (0, 0, .015), "paint", bevel=.004, colour="#1f3a35")
for s in (-1, 1):
    cb.box((2.62, .06, .055), (0, s * .53, .025), "walnut", bevel=.014)
    cb.box((.06, 1.10, .055), (s * 1.28, 0, .025), "walnut", (0, 0, s * .6), bevel=.014)
cb.box((1.3, .022, .10), (.2, -.565, .075), "walnut", bevel=.006)
r.part("chalk_marks", q(0, 0, .034), (0, -90, 1.1), trace=dict(chalk=True, regrow=900, pixels=1024), loose=True, turned=True).card(2.44, .96, (0, 0, 0), "chalk")
for i, (x, c) in enumerate(((-.2, "#fff8ec"), (-.08, "#ffd0df"), (.02, "#bfe3ff"))):
    r.part("chalk_stick", q(x, -.545, .085), (0, -90, 88 + 5 * i), grab=dict(name="Chalk", mass=.02, tags_out=["Brush"], tip=[0, .04, 0], radius=.012, home_after=60), loose=True, turned=True).cyl(.006, .08, (0, 0, 0), "paint", seg=8, bevel=.002, colour=c)
r.part("sponge", q(.55, -.53, .085), (0, -84, 0), grab=dict(name="Wet sponge", mass=.05, tags_out=["Wet"], radius=.06, sounds=["cloth_0"], volume=.3, home_after=60), loose=True).box((.13, .045, .08), (0, 0, 0), "soft", bevel=.012, colour="#e8c15a")
r.light(q(0, 1.6, 1.3), "#ffe6c0", 1.6, 3.2, bulb=.15)

f.paper_fan(r, (-18.9, G + .53, 6.4), (90, 70, 0), home_after=60)

# -- odds and ends ------------------------------------------------------------------------------------------------------------------
f.home_mat(r, (-14.6, G + .006, -3.6), 90, "velvet_blue", "brass_dull")
rn = r.part("runner", (0, G + .004, 0))
rn.box((8.6, .012, 2.3), (-13.2, .004, 0), "brass_dull", bevel=.003)
rn.box((8.5, .014, 2.2), (-13.2, .005, 0), "velvet_blue", bevel=.003)
for i in range(9):
    for s in (-1, 1):
        rn.box((.52, .003, .02), (-17.0 + .95 * i, .0135, s * .55), "brass_line", (0, s * 45, 0), bevel=0)
r.spawn((-17.2, G + .05, 0), 90)
for i, (at, yw) in enumerate((((-17.9, G, 3.9), 120), ((17.8, G, 3.6), -100), ((3.4, G, -17.5), 10), ((-9.0, L1, -5.1), 30), ((8.8, L2, 4.6), 210))):
    r.spot("bunny", at, (0, yw, 0))
r.spot("cabbage", (-6.4, 15.2, -5.6), to=[6.2, 17.6, 5.8], degree=5, size=1.5, period=780, crossing=260, offset=0, reach=12)
r.spot("cabbage", (5.8, 16.4, -6.2), to=[-6.0, 14.9, 6.0], degree=3, size=1.2, period=1100, crossing=300, offset=430, reach=12)
r.spot("sound", (0, 8, 0), clip="loop_wind", volume=.035, reach=45, near=25)
r.spot("probe", (0, 8.2, 0), size=[45, 16, 45], centre=[0, 0, 0], open=True, resolution=256)
for sx, sz in (NE, SE, SW, NW):
    r.spot("probe", (15.3 * sx, G + 1.7, 7.4 * sz), size=[9.4, 4.4, 5.4])
    r.spot("probe", (7.4 * sx, G + 1.7, 15.3 * sz), size=[5.4, 4.4, 9.4])
    r.spot("probe", (9.2 * sx, G + 1.7, 9.2 * sz), size=[7.4, 4.4, 7.4])
r.air(ambient="#3a4048", bounds=((0, 11, 0), (46, 24, 60)))
# -- brass on the blank walls --------------------------------------------------------------------------------
# A peacock either side of the lift, and one over the art. They are the same drawing and never the same bird.
def peacock(name, at, yaw, R, seed, feathers=11):
    p = r.part(name, at, (0, yaw, 0))
    w = lambda k: math.sin(seed * 3.7 + k * 2.3)
    for k in range(feathers):
        a = math.radians(-74 + 148 * k / (feathers - 1) + 2.5 * w(k))
        L = R * (.86 + .14 * math.cos(a) + .035 * w(k + 9))
        d = Vector((math.sin(a), math.cos(a), 0))
        side = Vector((math.cos(a), -math.sin(a), 0))
        p.tube([tuple(d * t * L + side * .02 * math.sin(t * 5 + seed) + Vector((0, 0, .012 + .02 * t))) for t in (.14, .4, .7, .86)], [.007, .009, .008, .005], "brass", seg=6)
        c_ = d * L * .92
        for q, mat, z in ((.105, "brass", .010), (.085, "deco_blue_gloss" if k % 2 else "verdigris_gloss", .018), (.042, "brass", .026), (.022, "ink", .034)):
            q *= R / 1.25 * (1 + .12 * w(k + 4))
            p.cyl(q, .012, (c_.x, c_.y, z), mat, seg=20, rot=(90, 0, 0), bevel=0)
        if k:
            b = math.radians(-74 + 148 * (k - .5) / (feathers - 1))
            e = Vector((math.sin(b), math.cos(b), 0)) * R * (.60 + .03 * w(k))
            p.tube([tuple(e * t + Vector((0, 0, .012))) for t in (.25, .6, 1)], .005, "brass_dull", seg=5)
            p.cyl(.032 * R, .01, (e.x, e.y, .012), "brass", seg=14, rot=(90, 0, 0), bevel=0)
    p.lathe([(.17 * R, 0), (.16 * R, .02), (.10 * R, .045), (0, .055)], (0, 0, 0), "brass", 26, (90, 0, 0))
    return p


for z, R, sd in ((3.62, .98, 1), (-3.58, 1.04, 2)):
    peacock("peacock", (22.38, G + 1.55, z), -90, R, sd)
r.save()
