"""A camp in the Hallowing Wood: rain, a fire that minds the rain, a lake that does not.

A piece of the real one, with its own trees, tent and boulders. HallowingWood/bring.py fetched them, HallowingWood/models.py
puts them in, and Assets/Udurgh/Rooms/HallowingWood/CREDITS.md says whose they are."""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "lib"), str(HERE / "HallowingWood")]
import flora
import furniture as f
import bmesh
from kit import Room, mix, place
from mathutils import Vector, noise
from models import load, put

r = Room("HallowingWood", seed=31)
rng = r.random
sin, cos = lambda a: math.sin(math.radians(a)), lambda a: math.cos(math.radians(a))

r.mat("sky_dusk", shader="Sky", props={
    "_Top": "#33474c*0.9", "_Middle": "#5c7273*1.0", "_Low": "#8fa39a*1.05", "_Curve": 1.6, "_BakeBoost": 2.4,
    "_Clouds": "#8a9c9b*0.8@0.75", "_CloudScale": 1.7, "_CloudSpeed": 0.03})
r.mat("lake", shader="Water", colour="#3d6a66", alpha=0.45, props={"_Deep": "#0a2222@0.92", "_WaveSize": 2.2, "_WaveHeight": 0.10})
r.mat("ground", "#c9c4b4", tex="hw_leaves", tile=2.6, gloss=0.3, relief=1.2)
r.mat("mud", (2.0, 1.8, 1.5), tex="hw_mud_cut", cutout=0.5, gloss=0.45)
r.mat("scorch", "#c8c4bc", tex="hw_scorch_cut", cutout=0.5, gloss=0.2)
# Built of thin boards, or with gaps one can see the inside through.
THIN = ("shed", "shed_roof", "trunk", "stump", "pier", "pier_poles", "hurricane")
for name, tint, gloss in (
        ("shed", "#c9c6bd", .3), ("shed_roof", "#c9ccc0", .35), ("shack_wall", "#d2d6d2", .3), ("shack_gable", "#c6cac6", .3), ("shack_window", "#d0d0c8", .4),
        ("shack_trim", "#c4c2ba", .3), ("shack_roof", "#c2c0ba", .35), ("kiosk", "#d6ccbb", .35), ("notice_big_x", "#f2efe6", .25),
        ("boulder_angular", "#d1d6d1", .35), ("boulder_mound", "#c2c9bd", .3), ("boulder_mossy", "#d1d6d1", .35), ("boulder_round", "#c4cac4", .35), ("boulder_slab", "#c6cbc6", .35),
        ("rocks", "#c8ccc4", .35), ("moss", "#c4cdb4", .1), ("pit", "#cfcac2", .25), ("stump", "#cbc6bb", .25), ("trunk", "#cfc6b8", .3),
        ("pier", "#cdc9c0", .4), ("pier_poles", "#c4c2b8", .35), ("table_top", "#dccfbf", .45), ("table_legs", "#cfc3b4", .35),
        ("hurricane", "#e6e0d6", .5), ("fir_bark", "#c9c2b8", .15), ("wood_end", "#e0d8ca", .15), ("wood_split", "#dccfbc", .15)):
    r.mat("hw_" + name, tint, tex="hw_" + name, gloss=gloss, twosided=name in THIN)
r.mat("hw_bark", "#d2c8bc", tex="hw_bark", tile=.5, gloss=.15)
r.mat("hw_kit", "#ffffff", tex="hw_kit_big", gloss=.4, twosided=True)
r.mat("hw_coals", "#ffffff", tex="hw_coals", tile=.55, glowtex="hw_coals_glow", glow="#ff7a30", power=3.2, gloss=.1)
r.mat("hw_tent", "#e8955a", tex="hw_tent", gloss=.25, wrap=1.0, twosided=True)
r.mat("hw_bag", "#ffffff", tex="hw_bag", gloss=.1)
r.mat("hw_bag_shell", "#ffffff", tex="cloth", tile=.12, gloss=.35, wrap=.6)
r.mat("hw_tarp", "#8fa8b4", tex="hw_tarp", tile=.6, gloss=.4, wrap=1.0, twosided=True)
r.mat("hw_lantern_glass", "#ffe2b0", glow="#ffb765", power=2.4, gloss=.8)
r.mat("enamel", "#ffffff", gloss=.75)
r.mat("lake_ice", "#ffffff", gloss=.72)
r.mat("wick", "#ff9a40", glow="#ff9434", power=1.25)
for name, gloss, sway in (("needles", .12, .05), ("fern", .25, .05), ("grass", .2, .07), ("shrub", .25, .05), ("oxalis", .2, .02)):
    r.mat("hw_" + name, "#ffffff", tex=f"hw_{name}_cut", cutout=.4, twosided=True, wrap=.8, sway=sway, gloss=gloss)
r.mat("hw_far", "#ffffff", tex="hw_fir_far_cut", cutout=.4, twosided=True, wrap=1.0, gloss=.05)

LAKE = (8, 14.5)
FIRE = (-1.2, 7.2)
KITCHEN, TENT, SHACK, KIOSK = (3.7, 6.0), (-6.3, 8.6), (-6.4, 17.0), (-3.2, 3.3)
# Where the ground was trodden or dug flat: place, how far it is flat, how far till it is wild again, height
FLAT = [(0, 0, 2.9, 4.6, 0), (0, -2, 3.0, 4.6, 0), (*FIRE, 3.0, 5.0, 0), (*KITCHEN, 1.9, 3.2, .02), (*TENT, 1.7, 2.8, .06), (*SHACK, 4.2, 5.6, .1), (*KIOSK, .8, 1.8, .03)]


def hill(x, z):
    h = 0.38 * flora.bumps(x, z, 0.17, 3) + 0.14 * flora.bumps(x, z, 0.6, 8)
    for cx, cz, flat, wild, y in FLAT:
        k = min(1, max(0, (math.hypot(x - cx, z - cz) - flat) / (wild - flat)))
        h = y + (h - y) * k * k * (3 - 2 * k)
    d = math.hypot((x - LAKE[0]) / 1.25, z - LAKE[1])
    return h - 1.15 * max(0, 1 - (d / 7.2) ** 2) ** 0.8 + max(0, math.hypot(x, z - 9) - 15) * 0.28


# The ground is a net of triangles, close where people walk. level() is the height of the net itself, so that what is
# put on it neither floats nor sinks.
NET = [-30, -24, -19.5, -16.5, *[-14.4 + .9 * i for i in range(33)], 16.5, 19.5, 24, 30]
tops = [[hill(x, z + 9) for z in NET] for x in NET]


def level(x, z):
    find = lambda v: next(i for i in range(len(NET) - 1) if v <= NET[i + 1])
    i, j = find(x), find(z - 9)
    u, v = (x - NET[i]) / (NET[i + 1] - NET[i]), (z - 9 - NET[j]) / (NET[j + 1] - NET[j])
    a, b, c, d = tops[i][j], tops[i + 1][j], tops[i][j + 1], tops[i + 1][j + 1]
    return a + (b - a) * u + (d - b) * v if u >= v else a + (d - c) * u + (c - a) * v


def net(near=None):
    """The triangles of the ground, or those with a corner that near(x, z) takes."""
    for i in range(len(NET) - 1):
        for j in range(len(NET) - 1):
            p, q, s, t = ((NET[a], tops[a][b], NET[b] + 9) for a, b in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)))
            for tri in ((p, t, q), (p, s, t)):
                if near is None or any(near(c[0], c[2]) for c in tri) or near(sum(c[0] for c in tri) / 3, sum(c[2] for c in tri) / 3):
                    yield tri


def surface(part, mat, triangles, uv, **kw):
    b = bmesh.new()
    layer = b.loops.layers.uv.new("UVMap")
    made = {}
    for tri in triangles:
        face = b.faces.new([made.setdefault(c, None) or made.__setitem__(c, b.verts.new(c)) or made[c] for c in tri])
        for l, c in zip(face.loops, tri):
            l[layer].uv = uv(*c)
    return part._take(b, mat, place(), uv="keep", **kw)


def trodden(c):
    worn = max(0, 1 - math.hypot(c.x - FIRE[0], c.z - FIRE[1]) / 4.5)
    wet = max(0, min(1, (-.05 - c.y) * 3))
    return mix(mix("#ffffff", "#c8b79c", worn), "#6f6a5c", wet)


g = r.part("ground", solid=True)
surface(g, "ground", net(), lambda x, y, z: (x / 2.6, z / 2.6), colour=trodden)

# Paths of mud, laid on the same net a finger's breadth up.
PATHS = [[(0, 1.0), (-.1, 3.0), (-.6, 5.0), (-1.2, 7.2)], [(-1.2, 7.2), (-.6, 9.8), (.4, 11.9)], [(-1.2, 7.2), (-3.6, 9.6), (-5.0, 12.4)]]


def along(x, z, path):
    """How far off a path a place is (left is less than 0), and how far along."""
    best, gone = None, 0
    for (ax, az), (bx, bz) in zip(path, path[1:]):
        ln = math.hypot(bx - ax, bz - az)
        dx, dz = (bx - ax) / ln, (bz - az) / ln
        t = (x - ax) * dx + (z - az) * dz
        # Past an end the strip runs straight on; at a bend the nearer piece has it.
        k = min(ln, max(0, t))
        off = math.hypot(x - ax - dx * k, z - az - dz * k)
        side = (x - ax) * dz - (z - az) * dx
        if best is None or off < best[0]:
            best = (off, side, gone + t)
        gone += ln
    return best[1], best[2], best[0], gone


mud = r.part("mud_path")
WIDE = 1.15
for n, path in enumerate(PATHS):
    fine = []
    for tri in net(lambda x, z: along(x, z, path)[2] < WIDE + .3):
        a, b, c = (Vector(p) for p in tri)
        d, e, g_ = (a + b) / 2, (b + c) / 2, (c + a) / 2
        fine += [tuple((p.x, p.y + .006 + .003 * n, p.z) for p in t) for t in ((a, d, g_), (d, b, e), (g_, e, c), (d, e, g_))]
    keep = [t for t in fine if min(along(p[0], p[2], path)[2] for p in t) < WIDE and all(-.1 < along(p[0], p[2], path)[1] < along(p[0], p[2], path)[3] + .1 for p in t)]
    surface(mud, "mud", keep, lambda x, y, z: (.5 + along(x, z, path)[0] / WIDE / 2, along(x, z, path)[1] / WIDE / 2 + .3 * n))
r.sky(48, "sky_dusk", 0.75, (0, -2, 9))

# The lake, and rain on it.
r.part("lake", (LAKE[0], -0.42, LAKE[1]), water=dict(rain=9, deep=0.6, volume=0.5), freeze=dict(ice="lake_ice", thaws=180), loose=True).sheet(
    lambda u, v: ((u - .5) * 17, 0, (v - .5) * 14), 2, 2, "lake", uv_scale=(1, 1))
# A root beer out of the cold box is quite cold enough. It bears.
ice = r.part("lake_ice", (LAKE[0], -0.42, LAKE[1]), solid=True, loose=True)


def rime(c):
    """Dark where it is clear, pale where it froze with snow in it, and paler along the old cracks."""
    q = Vector((c.x * .42, 0, c.z * .42))
    white = .5 + .75 * noise.noise(q) + .35 * noise.noise(q * 3.1)
    crack = max(0, 1 - abs(noise.noise(q * .55 + Vector((9, 0, 4)))) * 16)
    return mix("#5f8088", "#d3e0e2", max(0, min(1, .75 * white + .45 * crack)))


ice.sheet(lambda u, v: ((u - .5) * 17, .012, (v - .5) * 14), 27, 22, "lake_ice", uv_scale=(1, 1), colour=rime)

# The door is in the end of the old woodshed.
S = 1.34
shed = r.part("shed", solid=True)
opening = ((-.93, -.2, -3), (.93, 3.27, 1))
put(shed, "shed/walls", (0, -.03, .10 - 1.47 * S), scale=S, hole=opening)
put(shed, "shed/roof", (0, -.03, .10 - 1.47 * S), scale=S)
moss = r.part("shed_moss")
for i in range(5):
    x = rng.uniform(.3, 1.6) * rng.choice((-1, 1))
    put(moss, "plants/moss_" + "ac"[i % 2], (x, 4.36 - abs(x) * .768 - .022, rng.uniform(-3.1, -.4)), (0, 0, -37.5 if x > 0 else 37.5), rng.uniform(.5, .9))
r.doorframe("cedar_wood", "iron")

# Split wood along the side of it, and where it is split.
logs = r.part("woodpile", (2.52, 0, -1.9), solid=True)
for row in range(3):
    for i in range(9 - row):
        kind = ("round", "half", "quarter_a", "round", "quarter_b")[(i * 2 + row) % 5]
        z = -.86 + (i + row / 2) * .212
        if kind == "round":
            put(logs, "wood/round", (.22 + rng.uniform(-.03, .03), .10 + row * .178, z), (rng.uniform(0, 360), 0, 90), (1, 1.08, 1))
        else:
            # Bark down, split side up: the next row lies in the hollows.
            turn, drop = {"half": (0, 0), "quarter_a": (45, .0), "quarter_b": (-45, .0)}[kind]
            put(logs, "wood/" + kind, (.22 + rng.uniform(-.03, .03), .10 + row * .178, z), (180 + turn, 0, 90), (1, 1.08, 1))
for z in (-1.02, 1.0):
    logs.tube([(0, -.3, z), (.02, .78, z)], [.03, .024], "hw_bark", seg=7)
x, z = 3.75, .15
block = r.part("chopping_block", (x, level(x, z) - .05, z), solid=True)
# A round sawn off something thick, level enough to stand a log on.
RIM = [(.246, 0), (.232, .05), (.222, .20), (.224, .395), (.217, .424)]
block.lathe(RIM, (0, 0, 0), "hw_bark", 28, wobble=.09, caps=False)
b = bmesh.new()
layer = b.loops.layers.uv.new("UVMap")
sawn = [Vector((cos(a), 0, sin(a))) for a in (360 * i / 28 for i in range(28))][::-1]
sawn = [(q, RIM[-1][0] * (1 + .09 * noise.noise(Vector((q.x * 1.7, RIM[-1][1] * 3 + len(RIM) - 1, q.z * 1.7))))) for q in sawn]
top = b.faces.new([b.verts.new((q.x * k, RIM[-1][1], q.z * k)) for q, k in sawn])
for l, (q, k) in zip(top.loops, sawn):
    l[layer].uv = (.5 + q.x * .398, .5 + q.z * .398)
block._take(b, "hw_wood_end", place(), uv="keep")
axe = r.part("axe", (x - .02, level(x, z) + .40, z + .02), (0, 30, 0), grab=dict(name="Axe", mass=1.2, tags_out=["Projectile", "Weapon", "Damage", "DamageSharp"], tip=[0, 0, 0], radius=.05, sounds=["wood_0", "wood_1"]))
put(axe, "camp/axe", (0, .41, -.387), (125, 0, 0))
# The next one to be split. It stands clear of the axe, which would otherwise see to it by itself.
x, z = 3.70, .56
log = (x, level(x, z) - .006, z)
put(r.part("log", log, (0, 20, 0), shatter=dict(of="wood", broken="log_split", mends=300, count=34)), "wood/round")
split = r.part("log_split", log, loose=True)
for dx, dz, yaw, roll in ((-.15, .06, 24, 12), (.17, .13, -38, -30)):
    # Fallen open, the clean side up.
    put(split, "wood/half", (dx + sin(yaw) * .2, .112, dz + cos(yaw) * .2), (-90, yaw, 0), turn=roll)
for dx, dz, yaw in ((.02, .34, 50), (-.33, .20, 110), (.40, -.02, 15)):
    put(split, "wood/quarter_a", (dx, .012, dz), (-90, yaw, 0), (.13, .16, .13), turn=135)

# Trees: close ones to stand under, then a wall of them going grey.
near = [(-6.4, 4.2, "v4_1", .74), (6.9, 4.0, "v5_1", .74), (-1.0, 16.2, "v5_2", .76), (-10.2, 11.4, "v5_2", .72),
        (7.2, -3.6, "v2_2", .7), (-6.6, -2.6, "v4_2", .74), (11.4, 2.6, "v5_2", .72), (-12.6, 7.4, "v2_2", .75), (-12.2, 15.6, "v4_2", .7),
        (-1.2, 20.6, "v5_2", .74), (9.4, -1.0, "v4_2", .66), (-10.4, .8, "v5_2", .7), (1.2, -9.4, "v2_2", .72), (2.4, 18.2, "v5_2", .6)]
for i, (x, z, kind, s) in enumerate(near):
    t = r.part("fir", (x, level(x, z), z), lm=0.35)
    put(t, "firs/" + kind, (0, 0, 0), (0, 77 * i, 0), s, mat={"hw_needles": "hw_needles"}, colour="#dfe4d6", weld=False,
        sway=lambda c: min(1, math.hypot(c.x, c.z) / 4) * .5)
    r.collider((0.6, 6, 0.6), (x, 3, z))
far = r.part("far_firs", lm=0.12)
for i in range(54):
    a = 360 * i / 54 + rng.uniform(-2.5, 2.5)
    d = rng.uniform(17.5, 25)
    x, z = sin(a) * d, 9 + cos(a) * d
    tall, cell, turn = rng.uniform(17, 25), rng.randrange(8), rng.uniform(0, 90)
    box = ((cell % 4) / 4 + .002, (1 - cell // 4) / 2 + .001, (cell % 4 + 1) / 4 - .002, (2 - cell // 4) / 2 - .002)
    for k in (0, 90):
        far.card(tall / 2, tall, (x, level(x, z) - .55, z), "hw_far", (0, turn + k, 0), uv_box=box, base=True, colour=mix("#ffffff", "#b9c8c4", (d - 16) / 9))

# What grows under them.
under = r.part("undergrowth", lm=0)


def free(x, z, gap=0):
    if math.hypot(x - FIRE[0], z - FIRE[1]) < 3.3 + gap or (abs(x) < 2.7 + gap and z < .5) or level(x, z) < -.36:
        return False
    if any(along(x, z, p)[2] < .8 + gap for p in PATHS):
        return False
    for cx, cz, reach in ((*KITCHEN, 2.1), (*TENT, 1.9), (SHACK[0], SHACK[1], 3.4), (*KIOSK, .9), (2.7, -1.9, 1.2), (3.75, .15, .8), *((n[0], n[1], .45) for n in near)):
        if math.hypot(x - cx, z - cz) < reach + gap:
            return False
    return True


def scatter(kinds, count, small, big, gap=0, sink=.01, colour="#ffffff", reach=13, **kw):
    done = 0
    while done < count:
        x, z = rng.uniform(-reach, reach), rng.uniform(-3.5, 21)
        if free(x, z, gap):
            put(under, "plants/" + kinds[done % len(kinds)], (x, level(x, z) - sink, z), (0, rng.uniform(0, 360), 0), rng.uniform(small, big), colour=colour, **kw)
            done += 1


leafy = dict(weld=False, sway=lambda c: max(0, min(1, (c.y + .2) * .8)))
scatter(("fern_b", "fern_c", "fern_d", "fern_b", "fern_a"), 9, 1.7, 2.5, .3, reach=9, **leafy)
for x, z in ((-6.9, 4.6), (6.4, 4.6), (-1.9, 15.6), (-4.4, 2.6), (-2.75, .7)):
    put(under, "plants/fern_" + rng.choice("bcd"), (x, level(x, z) - .01, z), (0, rng.uniform(0, 360), 0), rng.uniform(1.6, 2.2), **leafy)
scatter(("grass_e", "grass_d", "grass_c"), 16, 1.3, 2.1, **leafy)
scatter(("oxalis_c",), 9, 1.0, 1.6, .1, reach=8, weld=False)
for i in range(12):
    a = rng.uniform(150, 330)
    x, z = LAKE[0] + sin(a) * 8.1, LAKE[1] + cos(a) * 6.4
    put(under, "plants/grass_" + "ecd"[i % 3], (x, level(x, z) - .02, z), (0, rng.uniform(0, 360), 0), rng.uniform(1.6, 2.6), colour="#d9d2a4", **leafy)

big = r.part("boulders", solid=True)
for kind, x, z, s, yaw, sink in (("mound", -9.6, 6.6, .62, 60, .15), ("angular", 6.0, 1.6, .62, 200, .1), ("round", 1.0, 14.4, .62, 20, .1), ("slab", -3.2, 12.9, .62, 70, .16), ("mossy", 10.6, 6.4, .5, 250, .12)):
    put(big, "boulders/" + kind, (x, level(x, z) - sink * (1 if kind != "round" else 1.4), z), (0, yaw, 0), s)
stones = r.part("stones", solid=True)
for i in range(6):
    a = 150 + 180 * i / 6 + rng.uniform(-6, 6)
    x, z = LAKE[0] + sin(a) * rng.uniform(7.2, 8.4), LAKE[1] + cos(a) * rng.uniform(5.8, 6.8)
    if abs((x - .4) * cos(68) - (z - 11.9) * sin(68)) > 1.4:
        s = rng.uniform(.35, .8)
        put(stones, "rocks/rock_0" + "78"[i % 2], (x, level(x, z) - .30 * s, z), (rng.uniform(-6, 6), rng.uniform(0, 360), rng.uniform(-6, 6)), s)

# Mushrooms, which chime if you tap them.
def mushroom(m, s, at=(0, 0, 0)):
    m.lathe([(0, -.02), (.17, -.02), (.15, .1), (.10, .3), (.085, .52), (.1, .62)], at, "enamel", 12, scale=s, wobble=.06, colour="#e9dfc8", caps=False)
    m.lathe([(.08, .56), (.30, .52), (.44, .50), (.47, .53), (.44, .64), (.33, .78), (.17, .87), (0, .89)], at, "enamel", 18, scale=s, wobble=.05, caps=False,
            colour=lambda c: mix("#a8371f", "#cf6a35", max(0, min(1, ((c.y - at[1]) / s - .5) * 2.4))) if (c.y - at[1]) / s > .515 else "#d8c7a4")
    for k in range(7):
        a, d = k * 137.5 + 20, .04 + .055 * k
        y = .888 - .12 * d - (d / .44) ** 2 * .2
        w = (.034 + .014 * (k % 2)) * s
        m.lathe([(w, -.012 * s), (w * .7, .014 * s), (0, .02 * s)], (at[0] + sin(a) * d * s, at[1] + y * s, at[2] + cos(a) * d * s), "enamel", 7, (d * 170, a, 0), colour="#efe6d2", caps=False)


for i, (x, z) in enumerate([(-4.6, 4.6), (-4.2, 5.0), (-4.75, 5.2), (2.2, 4.3), (1.8, 4.0), (-4.4, 11.6)]):
    m = r.part("mushroom", (x, level(x, z), z), swing=dict(stands=True, sounds=[f"chime_{i}"], stiffness=160, damping=5, push=90, burst="dust", volume=0.4, margin=.05))
    mushroom(m, .17 + .05 * (i % 3))

# The fire, in a ring of stones on scorched ground.
fx, fz = FIRE
scorch = r.part("scorch", (fx, 0, fz))
b = bmesh.new()
layer = b.loops.layers.uv.new("UVMap")
rim = [(sin(a) * 1.75, .018, cos(a) * 1.75) for a in range(0, 360, 15)]
for f_ in [b.faces.new([b.verts.new(p) for p in rim])]:
    for l in f_.loops:
        l[layer].uv = (.5 + l.vert.co.x / 3.5, .5 + l.vert.co.z / 3.5)
scorch._take(b, "scorch", place(), uv="keep")
pit = r.part("fire_pit", (fx, 0, fz), solid=True)
put(pit, "wood/pit", (0, -.045, 0))
pit.lathe([(.36, -.02), (.32, .03), (.14, .05), (0, .055)], (0, 0, 0), "hw_coals", 24, wobble=.12, caps=False)
char = lambda c: mix("#1d1815", "#b8aca0", max(0, min(1, (math.hypot(c.x, c.z) - .16) * 5)))
for i, kind in enumerate(("quarter_a", "quarter_b", "half", "quarter_a", "quarter_b", "quarter_a")):
    a = 60 * i + 14 + 9 * (i % 2)
    # Each leans on the others at the top, its foot in the coals.
    put(pit, "wood/" + kind, (sin(a) * .33, .02, cos(a) * .33), (-37 + 3 * (i % 2), a, 0), (.68, 1.22, .68), colour=char, turn={"half": 180, "quarter_a": 135, "quarter_b": -135}[kind])
for i, (kind, a) in enumerate((("stick_a", 40), ("stick_a", 170), ("stick_a", 285))):
    put(pit, "wood/" + kind, (sin(a) * .42, .06, cos(a) * .42), (36, a + 180, 0), (1.3, 1.3, .95), colour=char)
r.spot("flame", (fx, 0.12, fz), name="campfire", size=[0.62, 1.05, 0.62], relights=25,
       light=dict(colour="#ff8a3c", power=9, reach=11, bulb=0.35))
r.spot("bits", (fx, 1.6, fz), of="embers", size=[.5, 1, .5])
# A stick with its end in it, to carry some of it somewhere else. The grab is by the cold end.
BRAND = 205
way = Vector((-sin(BRAND), 0, -cos(BRAND)))  # inward
foot = Vector((fx, 0, fz)) - way * 1.25
brand = r.part("brand", (foot.x, level(foot.x, foot.z) + .006, foot.z), (0, BRAND + 180, 0), smooth_angle=50,
               grab=dict(name="Burning stick", mass=.3, tags_out=["Fire", "Hot"], tip=[0, .50, .84], radius=.05, sounds=["wood_0", "wood_1"], home_after=60))
wood = [(.002, .012, 0), (-.006, .125, .20), (.008, .235, .42), (.002, .352, .62), (0, .462, .80)]
brand.curve(wood, [.013, .0155, .0145, .0135, .011], "hw_bark", seg=8, steps=4, colour=lambda c: mix("#ffffff", "#1b1512", max(0, min(1, (c.z - .50) * 5))))
brand.curve([(.006, .20, .355), (.050, .262, .395), (.072, .312, .392)], [.0075, .006, .004], "hw_bark", seg=6, steps=3)
brand.lathe([(0, -.022), (.0145, -.014), (.0165, .004), (.0125, .020), (0, .027)], wood[-1], "hw_coals", 9, (60, 0, 0), caps=False, wobble=.2)
for dx, dz, k in ((0, 0, 1), (.012, -.030, .62), (-.010, -.052, .42)):
    brand.lathe([(0, -.012), (.013, .004), (.019, .030), (.0165, .058), (.0085, .092), (.003, .122), (0, .134)], (dx, .462 + dz * .58, .80 + dz), "wick", 10, scale=k, caps=False, lean=(.004, .003))
r.spot("sound", (fx, .4, fz), clip="loop_fire", volume=.6, reach=11)
r.light((fx, 0.9, fz), "#ff8f45", 5.0, 13, bulb=0.3)

# Somewhere to sit: two fallen logs, and two stools somebody brought.
for i, (a, dist) in enumerate([(-70, 2.1), (25, 2.3), (150, 2.2)]):
    x, z = fx + sin(a) * dist, fz + cos(a) * dist
    s = r.part("log_seat", (x, level(x, z), z), (0, a, 0), solid=True)
    if i < 2:
        # The thick end was held up by nothing but its own broken bough; here it is let down till it lies.
        put(s, "wood/trunk", (.05, -.19, .06 if i else -.06), (0, 8 if i else 184, 8.5), .66)
    else:
        for k, turn in ((-.42, 12), (.42, -20)):
            put(s, "camp/stool", (k, 0, 0), (0, turn, 0))
    for k in (-.45, .45):
        r.spot("seat", (x + cos(a) * k, (.32, .35, .44)[i], z - sin(a) * k), (0, a + 180, 0), name="log")

# The tent, lit from inside.
ty = level(*TENT) + .005
tent = r.part("tent", (TENT[0], ty, TENT[1]), (0, -74, 0), burn=dict(takes=24, burnt="tent_ash", also=["sleeping_bags"], flame=1.3))
put(tent, "tent/body")
def seam(c):
    """The long seams over the outside, and not the frames of the door and the windows, which show from inside too."""
    m = min(abs(c.x), abs(c.z))
    return c.y > (.65 if m > .86 else .82 if m > .48 else 1.02)


def frames(p, by=.005):
    """The rest of the trim. The frames that go round the door and the windows on the outside are strips no more than
    a millimetre off the cloth: they come out by so much, with an edge to them down to the cloth. The inside stays."""
    corners, groups, _ = load("tent")["trim"]
    for mat, faces in groups.items():
        b = bmesh.new()
        layer, made = b.loops.layers.uv.new("UVMap"), {}
        for vi, uvs in faces:
            if seam(sum((corners[i] for i in vi), Vector()) / len(vi)):
                continue
            made.update({i: b.verts.new(corners[i]) for i in vi if i not in made})
            one = b.faces.new([made[i] for i in vi])
            for l, t in zip(one.loops, uvs):
                l[layer].uv = t
        bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
        b.normal_update()
        left = set(b.faces)
        while left:
            strip, todo = set(), [left.pop()]
            while todo:
                strip.add(todo[-1])
                near = {g for v in todo.pop().verts for g in v.link_faces} & left
                left -= near
                todo += near
            edges = [e for g in strip for e in g.edges if len(e.link_faces) == 1]
            if not edges or sum(g.normal.dot(Vector((q.x, .3, q.z)).normalized()) > .5 for g in strip for q in (g.calc_center_median(),)) < .9 * len(strip):
                continue
            way = {v: v.normal.copy() for g in strip for v in g.verts}
            foot = {v: b.verts.new(v.co - way[v] * .002) for e in edges for v in e.verts}
            for v, n in way.items():
                v.co += n * by
            for e in edges:
                l = e.link_loops[0]
                one, two = l.vert, l.link_loop_next.vert
                for k in b.faces.new([two, one, foot[one], foot[two]]).loops:
                    k[layer].uv = l[layer].uv
        p._take(b, mat, place(), uv="keep")


frames(tent)
put(tent, "tent/trim", scale=1.0015, keep=seam)  # a hair larger, so that they stand clear of the cloth
put(tent, "tent/poles")
tent.box((2.44, .02, 2.44), (0, .012, 0), "ink", bevel=0)
for sx in (-1, 1):
    for sz in (-1, 1):
        put(tent, "tent/stake", (sx * 1.44, -.02, sz * 1.44), (sz * 18, 0, -sx * 18))
        tent.tube([(sx * 1.27, .05, sz * 1.27), (sx * 1.44, .07, sz * 1.44)], .005, "ink", seg=5)
bags = r.part("sleeping_bags", (TENT[0], ty + .02, TENT[1]), (0, -74, 0))
put(bags, "bag/bag", (.55, .0, .12), (0, 183, 0), (.98, 1.1, 1), only=["hw_bag"])
put(bags, "bag/bag", (.55, .0, .12), (0, 183, 0), (.98, 1.1, 1), only=["hw_bag_shell"], colour="#a03a2c")
put(bags, "bag/bag", (-.52, .0, .15), (0, 176, 0), (.98, 1.1, 1), colour="#5f8aa8")
put(bags, "camp/sack", (.55, .10, .98), (0, 4, 0), (1, .95, 1), colour="#b0503a")
# What is left if somebody brings the fire over: the poles, down and bent, and the pegs.
f.ash(r, (TENT[0], ty, TENT[1]), .60, 31, name="tent_ash")
r.mat("ash_heap", "#5d5651", gloss=.05)  # darker than elsewhere: the lantern in there is still baked on the ground
gone = r.parts[-1]
for k, (a, d, w) in enumerate(((35, .70, .34), (100, .78, .24), (165, .66, .38), (232, .80, .28), (300, .72, .36))):
    gone.lathe([(w * 1.12, -.05), (w, .004), (w * .7, w * .10), (w * .3, w * .17), (0, w * .18)], (sin(a) * d, 0, cos(a) * d), "ash_heap", 11, caps=False, wobble=.45)
for a, lift in ((20, .30), (104, .24), (236, .34), (300, .20)):
    foot, tip = Vector((sin(a) * 1.27, .012, cos(a) * 1.27)), Vector((sin(a + 28) * -.25, .13, cos(a + 28) * -.25))
    gone.curve([tuple(foot), tuple(foot.lerp(tip, .35) + Vector((0, lift, 0))), tuple(foot.lerp(tip, .7) + Vector((.1, lift * .8, .06))), tuple(tip)], .008, "ash_char", seg=5, steps=3)
r.light((TENT[0], ty + .85, TENT[1]), "#ffb060", 1.3, 4)
r.spot("seat", (TENT[0], ty + .10, TENT[1]), (0, 106, 0), name="tent", text="Get in out of the rain")

# The camp kitchen under its tarp: a stove whose rings light, a kettle, mugs that can be drunk from.
TOP = .748
kyaw = -78
kx, ky, kz = KITCHEN[0], level(*KITCHEN), KITCHEN[1]
frame = place((kx, ky, kz), (0, kyaw, 0))
at = lambda *p: tuple(frame @ Vector(p))
kit_ = r.part("camp_kitchen", (kx, ky, kz), (0, kyaw, 0), solid=True)
put(kit_, "camp/picnic", rot=(0, 90, 0))
BLUE, CREAM = "#2f5f73", "#e6dcc4"
sx, sz = -.95, .02
kit_.box((.60, .07, .34), (sx, TOP + .05, sz), "enamel", bevel=.014, segments=2, colour=BLUE)
kit_.box((.55, .006, .29), (sx, TOP + .087, sz), "steel", bevel=.002)
kit_.box((.60, .34, .012), (sx, TOP + .255, sz - .205), "enamel", (-10, 0, 0), bevel=.005, segments=2, colour=BLUE)
for s in (-1, 1):
    kit_.box((.008, .20, .26), (sx + s * .291, TOP + .185, sz - .055), "enamel", (0, s * 6, 0), bevel=.003, colour=BLUE)
    kit_.tube([(sx + s * .22, TOP + .085, sz - .168), (sx + s * .22, TOP + .10, sz - .178)], .009, "steel", seg=8)
    for fz_ in (-.13, .13):
        kit_.cyl(.014, .018, (sx + s * .26, TOP, sz + fz_), "ink", seg=12)
    # A burner in its bowl, the grate over it, and its tap.
    bx = sx + s * .145
    kit_.lathe([(.088, 0), (.092, .004), (.086, .006), (.06, .002)], (bx, TOP + .089, sz), "steel", 28, caps=False)
    kit_.lathe([(.03, 0), (.034, .014), (.028, .022), (.010, .024), (0, .021)], (bx, TOP + .088, sz), "brass_dull", 24)
    for k in range(4):
        kit_.tube([(bx + sin(k * 90 + 45) * .115, TOP + .088, sz + cos(k * 90 + 45) * .115), (bx + sin(k * 90 + 45) * .11, TOP + .125, sz + cos(k * 90 + 45) * .11), (bx + sin(k * 90 + 45) * .035, TOP + .125, sz + cos(k * 90 + 45) * .035)], .0042, "iron", seg=6)
    kit_.tube([(bx + sin(t) * .078, TOP + .1255, sz + cos(t) * .078) for t in range(0, 361, 20)], .0042, "iron", seg=6, caps=False)
    kit_.cyl(.019, .022, (bx, TOP + .052, sz + .168), "ink", seg=20, rot=(90, 0, 0), bevel=.004)
    kit_.box((.005, .024, .008), (bx, TOP + .052, sz + .193), "steel", (0, 0, 25 * s), bevel=.001)
kit_.lathe([(0, .012), (.045, .004), (.054, .016), (.055, .17), (.047, .20), (.022, .215), (.018, .235), (0, .236)], (sx - .47, TOP - .004, sz - .08), "enamel", 28, colour="#8f3a24")
kit_.curve([(sx - .47, TOP + .232, sz - .08), (sx - .465, TOP + .275, sz - .06), (sx - .40, TOP + .20, sz + .0), (sx - .345, TOP + .07, sz + .02), (sx - .29, TOP + .055, sz + .02)], .006, "ink", seg=8, steps=5)
r.spot("flame", at(sx + .145, TOP + .112, sz), (0, 0, 0), name="ring", size=[.15, .07, .15], material="flame_blue", out=True)
r.spot("flame", at(sx - .145, TOP + .112, sz), (0, 0, 0), name="ring2", size=[.15, .07, .15], material="flame_blue")
kettle = r.part("kettle", at(sx - .145, TOP + .130, sz), (0, kyaw, 0), grab=dict(name="Kettle", pour=dict(lip=[.18, .14, 0]), sounds=["metal_0", "metal_1"], home_after=60))
kettle.lathe([(0, .002), (.088, 0), (.104, .008), (.110, .03), (.106, .07), (.090, .108), (.066, .130), (.058, .134)], (0, 0, 0), "enamel", 32, colour=BLUE)
kettle.lathe([(.064, .130), (.064, .137), (.05, .146), (.022, .154), (.008, .156), (.008, .164), (.017, .172), (.015, .184), (0, .188)], (0, 0, 0), "enamel", 28,
             colour=lambda c: CREAM if c.y > .157 else BLUE)
kettle.curve([(.092, .045, 0), (.125, .062, 0), (.150, .105, 0), (.176, .140, 0)], [.024, .020, .014, .011], "enamel", seg=14, steps=5, colour=BLUE)
for s in (-1, 1):
    kettle.cyl(.009, .010, (0, .118, s * .072), "steel", seg=12, rot=(s * 72, 0, 0), bevel=.002)
kettle.curve([(0, .123, -.080), (0, .20, -.088), (0, .262, -.045), (0, .262, .045), (0, .20, .088), (0, .123, .080)], .0035, "steel", seg=8, steps=6)
kettle.tube([(0, .266, -.042), (0, .270, 0), (0, .266, .042)], [.010, .012, .010], "walnut", seg=14)
r.spot("bits", at(sx - .145 + .18, TOP + .30, sz), of="steam", size=[.05, .1, .05])
put(kit_, "camp/pan", (-.30, TOP, .05), (0, 115, 0), 1.05)
for i in range(3):
    where, turn = at(.12 + i * .17, TOP + .001, .20 - .11 * (i % 2)), kyaw + 70 + 75 * i
    tint = (BLUE, "#9c2f20", CREAM)[i]
    m = r.part("cocoa", where, (0, turn, 0), edible=dict(drink=True, hot=True, stages=[f"cocoa_empty{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Cocoa"))
    e = r.part("cocoa_empty", where, (0, turn, 0), loose=True)
    for cup in (m, e):
        # Enamelled tin, white inside, with a rim of bare steel.
        cup.lathe([(0, .003), (.034, .002), (.038, .005), (.040, .014), (.0415, .086)], (0, 0, 0), "enamel", 28, colour=tint, caps=False)
        cup.lathe([(.0415, .086), (.0428, .0875), (.0425, .0895), (.0405, .0895), (.0398, .087)], (0, 0, 0), "steel", 28, caps=False)
        cup.lathe([(.0398, .087), (.0378, .012), (.034, .007), (0, .0065)], (0, 0, 0), "enamel", 28, colour="#efeadd", caps=False)
        cup.curve([(.0395, .072, 0), (.058, .074, 0), (.066, .056, 0), (.060, .032, 0), (.0385, .024, 0)], [.0048, .0045, .0045, .0045, .0048], "enamel", seg=8, steps=4, colour=tint)
    m.lathe([(.0392, 0), (.03, .0008), (0, .001)], (0, .076, 0), "walnut", 28, caps=False)
rain = r.part("tarp", at(0, 0, 0), (0, kyaw, 0), touch=dict(sounds=["cloth_0", "cloth_1"], burst="drops", count=14, volume=.5))
W, D = 4.1, 2.9
corner = lambda u, v: 2.42 - .42 * (1 - v) + .07 * u


def cloth(u, v):
    a, b = (u - .5) * 2, (v - .5) * 2
    pull = 1 - .06 * (1 - b * b), 1 - .08 * (1 - a * a)
    return (a * W / 2 * pull[0], corner(u, v) - .20 * (1 - a * a) * (1 - b * b) - .05 * (1 - (a * b) ** 2), b * D / 2 * pull[1])


rain.sheet(cloth, 16, 12, "hw_tarp", uv_scale=(W / .6, D / .6))
for u in (0, 1):
    for v in (0, 1):
        x, y, z = cloth(u, v)
        px, pz = x * 1.03, z * 1.045
        foot = lambda a, b: level(*at(a, 0, b)[::2]) - ky
        rain.tube([(px * 1.012, foot(px * 1.012, pz * 1.02) - .25, pz * 1.02), (px, y + .10, pz)], [.036, .027], "hw_bark", seg=9)
        rain.tube([(x, y, z), (px, y + .03, pz)], .005, "ink", seg=5)
        gx, gz = px + (1 if u else -1) * .55, pz + (1 if v else -1) * .65
        rain.tube([(px, y + .03, pz), (gx, foot(gx, gz) + .03, gz)], .004, "ink", seg=5)
        put(rain, "tent/stake", (gx, foot(gx, gz) - .01, gz), ((1 if v else -1) * 16, 0, (-1 if u else 1) * 14), 1.1)

# What people brought, some of it within reach of the stools.
cx, cz = .62, 4.9
crate = r.part("crate", (cx, level(cx, cz) - .005, cz), (0, 196, 0), solid=True)
put(crate, "camp/crate")
box_ = r.part("boombox", (cx, level(cx, cz) + .335, cz), (0, 192, 0), touch=dict(sounds=["click", "chime_1", "chime_3", "chime_4"], burst="notes", count=6, volume=.45))
put(box_, "camp/boombox", (0, 0, 0), scale=.95)
sides = [c.z for c in load("camp")["cassette"][0] if c.y > .028]
thin = min(sides), max(sides)
for i, (x, z, turn) in enumerate(((.98, .10, 30), (1.12, -.10, -50), (1.20, .16, 80), (.99, .105, 8))):
    # Lying on the table, the last on top of the first.
    t = r.part("tape", at(x, TOP + (.007 if i < 3 else .021), z), (-90, kyaw, 0), grab=dict(name="Tape", mass=.1, sounds=["click"]))
    put(t, "camp/cassette", rot=(0, 0, turn))
    for side in (0, 1):
        t.card(.0865, .0165, tuple(place(rot=(0, 0, turn)) @ Vector((0, .0185, thin[side] + (.0014 if side else -.0014)))), "hw_kit", (0, 0 if side else 180, turn if side else -turn),
               uv_box=(.752, .25 - (i + 1) * .0625 + .008, .998, .25 - i * .0625 - .002))
# A cold box whose lid goes up, with something to drink in it.
cool = at(1.95, 0, -.15)
cool = (cool[0], level(cool[0], cool[2]) - .003, cool[2])
cyaw = kyaw + 24
box_ = r.part("cooler", cool, (0, cyaw, 0), solid=True, toggle=dict(shows=["cooler_lid_open"], hides=["cooler_lid"], text="Cold box", everyone=True, sound="creak_0"))
put(box_, "camp/cooler")
put(r.part("cooler_lid", cool, (0, cyaw, 0), loose=True), "camp/cooler_lid")
hinge = Vector((0, .30, -.215))
lid = r.part("cooler_lid_open", cool, (0, cyaw, 0), loose=True)
turn = place(rot=(-104, 0, 0))
put(lid, "camp/cooler_lid", tuple(hinge - turn @ hinge), (-104, 0, 0))
for i in range(2):
    where = tuple(place(cool, (0, cyaw, 0)) @ Vector((-.12 + i * .2, .022, .02 - i * .05)))
    e = r.part("soda_empty", where, loose=True)
    m = r.part("soda", where, edible=dict(drink=True, cold=True, stages=["soda_empty" + ("_2" if i else "")], returns=30, name="Root beer"))
    for bottle in (m, e):
        bottle.lathe([(0, .004), (.026, 0), (.030, .006), (.030, .115), (.026, .14), (.014, .175), (.0125, .205), (.0145, .208), (.0145, .216), (.010, .217)], (0, 0, 0), "glass_amber", 24, caps=False)
        bottle.lathe([(.0302, .043), (.0315, .046), (.0315, .097), (.0302, .100)], (0, 0, 0), "enamel", 24, caps=False, colour=CREAM)
    m.lathe([(.0155, .206), (.016, .214), (.012, .220), (0, .2205)], (0, 0, 0), "steel", 20, caps=False)

# A pail of water that will put the fire out, and the spade for afterwards.
bx, bz = 1.35, 8.1
pail = r.part("bucket", (bx, level(bx, bz), bz), (0, 40, 0), grab=dict(name="Pail of water", mass=1.0, pour=dict(lip=[0, .31, .17]), sounds=["wood_0", "wood_1"], home_after=60))
put(pail, "camp/bucket")
pail.lathe([(.148, 0), (.07, .001), (0, 0)], (0, .245, 0), "water_clear", 24, caps=False)
sx, sz = -2.75, 5.35
spade = r.part("spade", (sx, level(sx, sz) - .15, sz), (0, 200, 0), grab=dict(name="Spade", mass=1.0, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .10, 0], radius=.09, sounds=["metal_0", "metal_1"]))
put(spade, "camp/spade", (0, .665, -.10), (82, 0, 0))

# The caretaker's shack over the way. Nobody is in; there is no harm in knocking.
sy = level(*SHACK) - .02
shack = r.part("shack", (SHACK[0], sy, SHACK[1]), (0, 150, 0), solid=True)
put(shack, "shack/shack")
shack.box((.97, 1.2, .02), (.2, 3.61, 2.63), "ink", bevel=0)  # the loft is open, and dark
knock = place((SHACK[0], sy, SHACK[1]), (0, 150, 0)) @ Vector((-.62, 1.2, 3.0))
r.spot("touch", tuple(knock), (0, 150, 0), name="shack_door", size=[.9, 1.8, .3], sounds=["wood_0", "wood_1"], volume=.7, cooldown=.25)

# The notice board, for those who made what is here.
K = 1.2
board = r.part("notice_board", (KIOSK[0], level(*KIOSK) - .03, KIOSK[1]), (0, 112, 0), solid=True)
put(board, "kiosk/kiosk", scale=K)
board.box((.664 * K, .83 * K, .004), (.19 * K, .815 * K, .054 * K), "white", bevel=0)
board.card(.66 * K, .825 * K, (.19 * K, .815 * K, .054 * K + .0045), "hw_notice_big_x")
for x in (-.31, .31):
    for y in (-.39, .39):
        board.ball(.008, ((.19 + x) * K, (.815 + y) * K, .054 * K + .005), "steel", seg=10)

# A jetty that has settled at one corner.
Q = .85
jet = r.part("jetty", (.4, 0, 11.9), (0, 68, 0), solid=True)
put(jet, "pier/deck", (0, -3.315 * Q, .9), (0, 0, 0), Q, above=-1.9)
put(jet, "pier/landing", (.02, -3.215 * Q - .03, 4.52), (0, 0, 1.1), Q, above=-2.2)
out = lambda *p: tuple(place((.4, 0, 11.9), (0, 68, 0)) @ Vector(p))
r.spot("seat", out(0, -.19, 5.7), (0, 68, 0), name="jetty_end", text="Dangle your feet")
# Toys for the water.
toy = dict(floats=True, home_after=90)
duck = r.part("duck", out(-.55, .0, 3.4), (0, 200, 0), grab=dict(name="Duck", mass=.1, sounds=["squeak"], **toy))
put(duck, "camp/duck", scale=1.5)
boat = r.part("sailboat", out(1.75, -.455, 3.0), (0, 30, 0), grab=dict(name="Sailing boat", mass=.2, sounds=["wood_0"], **toy))
put(boat, "camp/sailboat", scale=1.25)
bx, bz = 1.5, 10.0
ball = r.part("ball", (bx, level(bx, bz) - .01, bz), (0, 30, 0), grab=dict(name="Ball", mass=.2, sounds=["pop"], **toy))
put(ball, "camp/ball", scale=.75)

# Lanterns between the trees; they swing and they switch.
for i, (x, z) in enumerate([(-2.6, 1.7), (2.4, 2.6), (5.9, 7.95), (-5.4, 11.2), (1.2, 10.6)]):
    y = level(x, z)
    p = r.part("lantern_post", (x, y, z), solid=True)
    p.tube([(0, -.3, 0), (.015, .8, .01), (0, 1.7, 0), (.01, 2.36, .01)], [.052, .047, .042, .036], "hw_bark", seg=10)
    p.tube([(-.10, 2.13, -.02), (.12, 2.20, .02), (.36, 2.26, .05)], [.022, .021, .017], "hw_bark", seg=8)
    p.curve([(.30, 2.27, .05), (.30, 2.20, .05), (.292, 2.172, .05), (.274, 2.168, .05), (.264, 2.186, .05)], .004, "iron", seg=6, steps=3)
    l = r.part("lantern", (x + .282, y + 2.174, z + .05), (0, 90 + 40 * i, 0), swing=dict(sounds=["metal_0", "metal_1"], volume=.35, stiffness=26),
               lamp=dict(bulb="hw_lantern_glass", light=dict(colour="#ffb765", power=5, reach=7, at=[0, -.3, 0])))
    if i == 1:
        put(l, "camp/hurricane", (0, -.288 * 1.2, 0), scale=1.2)
    else:
        put(l, "camp/lantern", scale=1.2)
    r.light((x + .28, y + 1.95, z + .05), "#ffb765", 1.6, 6)

f.home_mat(r, (0, 0.03, 2.1), 0, "velvet_green")
r.spawn((0, 0.05, 2.1), 0)
r.spot("bits", (0, 5.5, 8), of="rain", size=[20, 11, 22], rate=520)
r.spot("sender", (3, 1.4, 10), name="rainfall", size=[4, 2.8, 5], tags=["Water", "Wet"])
r.spot("sound", (2, 5, 8), clip="loop_rain", volume=.4, reach=40, near=18)
# The original's own night: wind in the spruces, frogs over the water, the lake at the pier.
r.spot("sound", (-4, 7, 9), clip="HallowingWood/loop_night", volume=.4, reach=45, near=18)
r.spot("sound", (LAKE[0] + 5, .4, LAKE[1] + 4), clip="HallowingWood/loop_frogs", volume=.22, reach=28, near=6)
r.spot("sound", (LAKE[0], .1, LAKE[1] - 3), clip="HallowingWood/loop_lake", volume=.35, reach=13, near=3)
r.spot("probe", (0, 2.2, 8), size=[44, 14, 44], open=True)
# The edge of the wood.
for i in range(16):
    a = 360 * (i + .5) / 16
    r.collider((6.2, 9, .4), (sin(a) * 15, 4, 9 + cos(a) * 15), (0, a, 0))
r.air(ambient="#46585a", fog="#5f7572", density=0.034, bounds=((0, 4, 9), (32, 14, 32)))

# On the landing: a little of the wood has got out.
p = r.part("porch_stump", (-1.38, 0, -.52), porch=True, solid=True)
put(p, "wood/block", scale=(1.72, .9, 1.72))
for x, z, s in ((.25, -.04, .10), (.31, -.13, .07), (-.24, .02, .085)):
    mushroom(p, s, (x, 0, z))
l = r.part("porch_lantern", (-1.38, .36, -.52), (0, 30, 0), porch=True, lamp=dict(bulb="hw_lantern_glass", light=dict(colour="#ffb866", power=1.6, reach=3, at=[0, .13, 0], bulb=.06)))
put(l, "camp/lantern", (0, .272, 0))
g = r.part("porch_fern", (1.40, 0, -.50), porch=True)
flora.pot(g, (0, 0, 0), .17, .22, "bark")
put(g, "plants/fern_d", (0, .17, 0), scale=1.35, **leafy)
r.spot("bunny", (-4.1, level(-4.1, 6.4) + .01, 6.4), (0, 120, 0))
r.spot("bunny", (2.7, level(2.7, 9.2) + .01, 9.2), (0, -150, 0))
r.save()
