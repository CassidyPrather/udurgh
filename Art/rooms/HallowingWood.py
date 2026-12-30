"""A camp in the Hallowing Wood: rain, a fire that minds the rain, a lake that does not.

A piece of the real one, with its own trees, tent and boulders. HallowingWood/bring.py fetched them, HallowingWood/models.py
puts them in, and Assets/Udurgh/Rooms/HallowingWood/CREDITS.md says whose they are."""
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "lib"), str(HERE / "HallowingWood")]
import camp
import flora
import furniture as f
import bmesh
from kit import Room, mix, place
from mathutils import Vector, noise
from models import load, put
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d

r = Room("HallowingWood", seed=31)
rng = r.random
sin, cos = lambda a: math.sin(math.radians(a)), lambda a: math.cos(math.radians(a))

r.mat("sky_dusk", shader="Sky", props={
    # No darker overhead than the fog is, or the tops of the trees would shine against it.
    "_Top": "#41565a*1.0", "_Middle": "#4f6361*1.0", "_Low": "#5b706c*1.0", "_Curve": 1.6, "_BakeBoost": 3.8,
    "_Clouds": "#64797a*0.8@0.6", "_CloudScale": 1.7, "_CloudSpeed": 0.03})
r.mat("lake", shader="Water", colour="#3d6a66", alpha=0.45, props={"_Deep": "#0a2222@0.92", "_WaveSize": 2.2, "_WaveHeight": 0.10})
# Its own pictures: Art/rooms/HallowingWood/make_textures.py and make_far.py
r.mat("ground", "#ffffff", tex="hw_duff_big", tile=2.6, gloss=.26, relief=1.3, twosided=True)  # nobody sees it from below, and this way nobody has to look whether they do
for name in ("ashes", "trail_a", "trail_b", "trail_c", "trail_d"):  # but for the picture, the same as the ground
    r.mat("scorch" if name == "ashes" else name, "#ffffff", tex=f"hw_{name}_big_x", gloss=.26, relief=1.3, twosided=True)
r.mat("hw_foot", "#ffffff", tex="hw_fir_foot_big", tile=2.2, gloss=.14, relief=1.4, twosided=True)
r.mat("hw_old_fir", "#ffffff", tex="hw_old_fir", tile=2.2, gloss=.14, relief=1.4, twosided=True)
r.mat("hw_char", "#ffffff", tex="hw_char", tile=.32, glowtex="hw_char_glow", glow="#ffd2a8", power=1.5, gloss=.1, relief=1.3, twosided=True)
r.mat("hw_cushion", "#f0ecb4", tex="moss", tile=.4, gloss=.06, wrap=.9)
r.mat("hw_pebble", "#ffffff", tex="hw_stone", tile=.45, gloss=.26, relief=1.5)
r.mat("hw_litter", "#ffffff", tex="hw_litter_cut", cutout=.45, gloss=.3, wrap=.4, twosided=True, relief=False)
r.mat("hw_frond", "#ffffff", tex="hw_frond_cut", cutout=.42, gloss=.28, wrap=.8, sway=.04, twosided=True, relief=False)
# Built of thin boards, or with gaps one can see the inside through.
THIN = ("shed", "shed_roof", "pier", "pier_poles")
for name, tint, gloss in (
        ("shed", "#ffffff", .3), ("shed_roof", "#ffffff", .35), ("shack_gable", "#c6cac6", .3), ("shack_window", "#d0d0c8", .4),
        ("shack_trim", "#c4c2ba", .3), ("shack_roof", "#c2c0ba", .35), ("notice_big_x", "#f2efe6", .25),
        ("boulder_angular", "#d1d6d1", .35), ("boulder_mound", "#c2c9bd", .3), ("boulder_mossy", "#d1d6d1", .35), ("boulder_round", "#c4cac4", .35), ("boulder_slab", "#c6cbc6", .35),
        ("rocks", "#c8ccc4", .35), ("moss", "#c4cdb4", .1), ("pit", "#cfcac2", .25),
        ("pier", "#cdc9c0", .4), ("pier_poles", "#c4c2b8", .35),
        ("fir_bark", "#c9c2b8", .15), ("wood_end", "#e0d8ca", .15), ("wood_split", "#dccfbc", .15)):
    r.mat("hw_" + name, tint, tex="hw_" + name, gloss=gloss, twosided=name in THIN)
# Sawn wood that has been out in the weather for years. A board of it is cut out of the picture by camp.lumber.
r.mat("hw_lumber", "#ffffff", tex="planks", tile=1.2, gloss=.38)
# The shack's boards, door and posts, as make_cabin.py painted them.
r.mat("hw_cabin", "#ffffff", tex="hw_cabin_big_x", gloss=.26, relief=1.3)
r.mat("hw_board_x", "#ffffff", tex="hw_board_x", gloss=.3, relief=False)
r.mat("hw_bark", "#d2c8bc", tex="hw_bark", tile=.5, gloss=.15)
r.mat("hw_kit", "#ffffff", tex="hw_kit_big", gloss=.4, twosided=True)
r.mat("hw_coals", "#ffffff", tex="hw_coals", tile=.55, glowtex="hw_coals_glow", glow="#ff7a30", power=3.2, gloss=.1)
r.mat("hw_tent", "#e8955a", tex="hw_tent", gloss=.25, wrap=1.0, twosided=True)
r.mat("hw_flannel", "#ffffff", tex="hw_flannel", tile=1, gloss=.06, wrap=.6)
r.mat("hw_ware", "#ffffff", tex="hw_ware_x", gloss=.75, relief=False)  # enamel, cocoa, vinyl: make_things.py
r.mat("hw_bag_shell", "#ffffff", tex="cloth", tile=.12, gloss=.35, wrap=.6)
r.mat("hw_tarp", "#8fa8b4", tex="hw_tarp", tile=.6, gloss=.4, wrap=1.0, twosided=True)
r.mat("hw_lantern_glass", "#4d3b22", glow="#ffb765", power=2.4, gloss=.8)
r.mat("enamel", "#ffffff", gloss=.75)
r.mat("lake_ice", "#ffffff", gloss=.72)
r.mat("wick", "#ffb060", glow="#ffa848", power=1.25)
for name, gloss, sway in (("needles", .12, .05), ("fern", .25, .05), ("grass", .2, .07), ("shrub", .25, .05), ("oxalis", .2, .02)):
    r.mat("hw_" + name, "#ffffff", tex=f"hw_{name}_cut", cutout=.4, twosided=True, wrap=.8, sway=sway, gloss=gloss)
r.mat("hw_far", "#ffffff", tex="hw_firs_far_cut", cutout=.4, twosided=True, wrap=1.0, gloss=.05)

LAKE = (8, 14.5)
STUMP = (5.7, -1.75)
FIRE = (-1.2, 7.2)
KITCHEN, TENT, SHACK, KIOSK = (3.7, 6.0), (-6.3, 8.6), (-6.4, 17.0), (-3.2, 3.3)
# Where the ground was trodden or dug flat: place, how far it is flat, how far till it is wild again, height
FLAT = [(0, 0, 2.9, 4.6, 0), (0, -2, 3.0, 4.6, 0), (*FIRE, 3.0, 5.0, 0), (*KITCHEN, 1.9, 3.2, .02), (*TENT, 1.7, 2.8, .06), (*SHACK, 4.2, 5.6, .1), (*KIOSK, .8, 1.8, .03)]
# Trees: close ones to stand under. Where, which of the models, and how large.
near = [(-6.4, 4.2, "v4_1", .74), (6.9, 4.0, "v5_1", .74), (-1.0, 16.2, "v5_2", .76), (-10.2, 11.4, "v5_2", .72),
        (7.2, -3.6, "v2_2", .7), (-6.6, -2.6, "v4_2", .74), (11.4, 2.6, "v5_2", .72), (-12.6, 7.4, "v2_2", .75), (-12.2, 15.6, "v4_2", .7),
        (-1.2, 20.6, "v5_2", .74), (9.4, -1.0, "v4_2", .66), (-10.4, .8, "v5_2", .7), (1.2, -9.4, "v2_2", .72), (2.4, 18.2, "v5_2", .6)]


def hill(x, z):
    h = 0.38 * flora.bumps(x, z, 0.17, 3) + 0.14 * flora.bumps(x, z, 0.6, 8) + .045 * flora.bumps(x, z, 1.5, 21)
    # Every tree stands on a mound of its own needles.
    h += .15 * sum(math.exp(-((x - n[0]) ** 2 + (z - n[1]) ** 2) / 1.1) for n in near)
    for cx, cz, flat, wild, y in FLAT:
        k = min(1, max(0, (math.hypot(x - cx, z - cz) - flat) / (wild - flat)))
        h = y + (h - y) * k * k * (3 - 2 * k)
    d = math.hypot((x - LAKE[0]) / 1.25, z - LAKE[1])
    return h - 1.15 * max(0, 1 - (d / 7.2) ** 2) ** 0.8 + max(0, math.hypot(x, z - 9) - 15) * 0.28


# The ground is a net of triangles, close where people walk. level() is the height of the net itself, so that what is
# put on it neither floats nor sinks.
NET = [-30, -24, -19.5, -16.5, *[-14.4 + .48 * i for i in range(61)], 16.5, 19.5, 24, 30]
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
    # Where the lake has been this week: a band of mud, wet and dark, as wide as the shore is flat.
    mud = max(0, min(1, (.17 + .10 * noise.noise(Vector((c.x * 1.3, 7, c.z * 1.3))) - (c.y + .42)) / .10))
    # Wetter, so darker, under the trees and in the hollows; no two square metres quite alike.
    shade = .5 + .9 * noise.noise(Vector((c.x * .31, 4, c.z * .31)))
    return mix(mix(mix("#ffffff", "#a9a594", max(0, min(1, shade))), "#d9c7ab", worn), mix("#6f6a5c", "#352d25", mud), wet if mud < wet else mud)


g = r.part("ground", solid=True)
# Where people walk, pieces of it have pictures of their own: the same ground, with the paths and the fire's ash worked into it by
# make_textures.py, which has the same list. So nothing lies on it, and no path has an edge. Left, front, how wide, how deep.
PIECES = dict(scorch=(-2.88, 5.16, 3.84, 3.84), trail_a=(-1.92, .36, 3.84, 4.80), trail_b=(-2.40, 9.0, 4.32, 4.32),
              trail_c=(-6.72, 7.08, 4.32, 3.36), trail_d=(-6.72, 10.44, 4.32, 3.36))


def on_piece(name, x, z):
    left, front, wide, deep = PIECES[name]
    return (x - left) / wide, (z - front) / deep


def away(c):
    """How far a place is from where people stand and look at the lake."""
    return math.hypot(c[0] - 2.5, c[2] - 10)


def shore(tri, n=3):
    """The ground at the water's edge, finer and with small bays and tongues in it. Away from the edge it is as it was."""
    if min(c[1] for c in tri) > -.30 or max(c[1] for c in tri) < -.53 or min(map(away, tri)) > 10.5:
        return [tri]

    def corner(i, j):
        x, y, z = (tri[0][k] + (tri[1][k] - tri[0][k]) * i / n + (tri[2][k] - tri[0][k]) * j / n for k in range(3))
        near_ = max(0, 1 - abs(y + .42) / .10) * max(0, min(1, 9.7 - away((x, y, z))))
        rough = noise.noise(Vector((x * 1.5, 3, z * 1.5))) * .085 + noise.noise(Vector((x * 3.1, 9, z * 3.1))) * .022
        return round(x, 4), round(y + near_ * rough, 4), round(z, 4)
    out = []
    for i in range(n):
        for j in range(n - i):
            out.append((corner(i, j), corner(i + 1, j), corner(i, j + 1)))
            if i + j < n - 1:
                out.append((corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)))
    return out


shares = {"ground": []}
for tri in (small for large in net() for small in shore(large)):
    mid = sum(c[0] for c in tri) / 3, sum(c[2] for c in tri) / 3
    shares.setdefault(next((k for k in PIECES if all(0 < q < 1 for q in on_piece(k, *mid))), "ground"), []).append(tri)
for name, tris in shares.items():
    surface(g, name, tris, (lambda x, y, z: (x / 2.6, z / 2.6)) if name == "ground" else (lambda x, y, z: on_piece(name, x, z)), colour=trodden)
bmesh.ops.remove_doubles(g.bm, verts=g.bm.verts[:], dist=1e-4)  # or the light would show where they meet

# The paths, as in make_textures.py. What grows and what has fallen keeps off them.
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
    put(moss, "plants/moss_" + "ac"[i % 2], (x, 4.36 - abs(x) * .768 - .022 + .007 * i, rng.uniform(-3.1, -.4)), (0, 0, -37.5 if x > 0 else 37.5), rng.uniform(.5, .9))
r.doorframe("cedar_wood", "iron")

# Split wood along the side of it, and where it is split.
logs = r.part("woodpile", (2.52, 0, -1.9), solid=True, lm=0, touch=dict(sounds=["wood_0", "wood_1"], volume=.55))  # the ends are smaller than a point of the lightmap, which made them black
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
own = random.Random(131)  # for what was added later, so that the rest stays where it was
made = random.Random(1987)  # and for what people made: see camp.py


def spend(n):
    """Leaves both lines of chance where they were when something used to be built here in another way."""
    for _ in range(n):
        rng.random()


x, z = 3.75, .15
block = r.part("chopping_block", (x, level(x, z) - .05, z), solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
# A round sawn off something thick, level enough to stand a log on.
RIM = [(.246, 0), (.232, .05), (.222, .20), (.224, .395), (.217, .424)]
block.lathe(RIM, (0, 0, 0), "hw_bark", 28, wobble=.09, caps=False)
sawn = [Vector((cos(a), 0, sin(a))) for a in (360 * i / 28 for i in range(28))][::-1]
sawn = [(q, RIM[-1][0] * (1 + .09 * noise.noise(Vector((q.x * 1.7, RIM[-1][1] * 3 + len(RIM) - 1, q.z * 1.7))))) for q in sawn]
small = random.Random(77)  # and for what was made anew after that
# Where the axe has been, over and over, and three cracks from when it dried. The first is the one the axe is in.
hits = [(-.02, .02, 30, .118, .011, .020)]
while len(hits) < 11:
    d, a = .125 * math.sqrt(small.random()), small.uniform(0, 360)
    q = (sin(a) * d, cos(a) * d, small.uniform(8, 62) if len(hits) % 4 else small.uniform(100, 150), small.uniform(.05, .11), small.uniform(.004, .009), small.uniform(.006, .016))
    if all(math.hypot(q[0] - h[0], q[1] - h[1]) > .043 and abs(q[2] - h[2]) < 14 or math.hypot(q[0] - h[0], q[1] - h[1]) > .062 for h in hits):
        hits.append(q)
hits += [(sin(a) * .168, cos(a) * .168, a, .075, .005, .014) for a in (215, 338, 71)]
camp.sawn(block, [(q.x * k, q.z * k) for q, k in sawn], RIM[-1][1], .398 / .2226, hits)
axe = r.part("axe", (x - .02, level(x, z) + .354, z + .02), (0, 30, 0), smooth_angle=50, grab=dict(name="Axe", mass=1.2, tags_out=["Projectile", "Weapon", "Damage", "DamageSharp"], tip=[0, 0, 0], radius=.05, sounds=["wood_0", "wood_1"]))
camp.axe(axe, made)
# The next one to be split. It stands clear of the axe, which would otherwise see to it by itself.
x, z = 3.70, .56
log = (x, level(x, z) - .006, z)
camp.round_log(r.part("log", log, (0, 20, 0), shatter=dict(of="wood", broken="log_split", mends=300, count=34)), .113, .402, made,
               cracks=[(sin(a) * d, cos(a) * d, a, long, wide, .012) for a, d, long, wide in ((20, .050, .078, .0040), (152, .038, .056, .0030), (262, .062, .064, .0034))])
split = r.part("log_split", log, loose=True)
for dx, dz, yaw, lean in ((-.15, .06, 24, 8), (.17, .13, -38, -11)):
    # Fallen open, the clean side up.
    way = Vector((sin(yaw), 0, cos(yaw))) * .2
    camp.billet(split, Vector((dx, .108, dz)) - way, Vector((dx, .108, dz)) + way, .112, 90 + lean, 270 + lean, made, n=14, ridges=.007)
for dx, dz, yaw in ((.02, .34, 50), (-.33, .20, 110), (.40, -.02, 15)):  # chips
    way = Vector((sin(yaw), 0, cos(yaw))) * made.uniform(.05, .08)
    camp.billet(split, Vector((dx, .012, dz)) - way, Vector((dx, .014, dz)) + way, .030, 150, 215, made, n=3)


def grid(p, rows, uvs, mat, **k):
    """A skin over rows of points, with a place in the picture for each. It faces the way kit's sheet does."""
    b = bmesh.new()
    layer = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
            for l, (a, c) in zip(b.faces.new([made[a][c] for a, c in q]).loops, q):
                l[layer].uv = uvs[a][c]
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    p._take(b, mat, place(), uv="keep", soft_to=75, **k)


def leaf(p, root, long, up, h, w, mat, cell, grid_=(4, 4), colour="#ffffff", bend=.2, curl=0, nu=1, nv=2, **k):
    """A leaf or a spray, cut out of a sheet: its stalk at root, going the way of long, its face towards up. bend: how far it
    droops, of its length; curl: how far its sides rise, of its width."""
    g_ = Vector(long).normalized()
    n = Vector(up) - g_ * g_.dot(Vector(up))
    n = n.normalized() if n.length > 1e-4 else g_.orthogonal().normalized()
    s, root, (across, down) = n.cross(g_), Vector(root), grid_
    p.sheet(lambda u, v: root + s * ((u - .5) * w) + g_ * (h * v) - n * (bend * h * v * v - curl * w * abs(2 * u - 1) ** 2), nu, nv, mat, colour=colour,
            uv_scale=(1 / across, 1 / down), uv_at=(cell % across / across, 1 - (cell // across + 1) / down), **k)


# How thick the trunk of each model is at a height, and how far from its middle: they stand under these boughs.
POLES = {"v5": ((1.4, .375, 0, -.07), (8.7, .29, -.02, -.05), (15.5, .205, .05, .02), (22.1, .12, -.02, -.06), (28.6, .015, -.06, -.08)),
         "v4": ((1.4, .41, 0, -.07), (9.5, .315, 0, -.09), (17, .225, .03, -.06), (24.3, .13, .15, -.04), (31.5, .015, .05, -.22)),
         "v2": ((1.7, .49, 0, -.08), (10.5, .38, -.03, -.06), (18.7, .27, .04, -.01), (26.6, .155, -.11, -.11), (34.5, .02, 0, -.01))}


def pole(kind, y):
    line = POLES[kind[:2]]
    for a, b in zip(line, line[1:]):
        if y <= b[0]:
            k = max(-.2, (y - a[0]) / (b[0] - a[0]))
            return [a[i] + (b[i] - a[i]) * k for i in (1, 2, 3)]
    return line[-1][1:]


mossy = r.part("fir_moss", lm=0)


def trunk(p, thin, x, z, kind, s, yaw, close):
    """The trunk of an old fir: furrowed, wide where it goes into the ground, with roots that run off over it."""
    turn, seed = place(rot=(0, yaw, 0)), own.uniform(0, 90)
    roots = [360 * i / 6 + own.uniform(-17, 17) for i in range(6)] if close else [72 * i + own.uniform(-20, 20) for i in range(5)]
    reach = [own.uniform(.6, 1.15) for _ in roots]

    def ring(y, n):
        thick, cx, cz = pole(kind, y / s)
        mid, out = turn @ Vector((cx * s, 0, cz * s)), []
        for i in range(n + 1):
            a = -360 * (i % n) / n
            e = 0
            for b, k in zip(roots, reach):
                e += k * math.exp(-(((a - b + 180) % 360 - 180) / 17) ** 2)
            low = math.exp(-max(0, y) / .30)
            q = noise.noise(Vector((sin(a) * 2.2 + seed, y * .5, cos(a) * 2.2)))
            w = thick * s * 1.07 * (1 + .16 * q + .30 * math.exp(-max(0, y) / .55)) + .27 * e * low * low
            out.append((mid.x + sin(a) * w, y, mid.z + cos(a) * w))
        return out
    n = 24 if close else 12
    for mat, heights, m in (("hw_foot", (-.30, 0, .10, .22, .40, .70, 1.2, 2.2) if close else (-.30, 0, .25, .7, 2.2), n), ("hw_old_fir", (2.2, 3.4, 4.8), n), ("hw_old_fir", (4.7, 8, 12, 16.5, 21, pole_top(kind) * s), 10)):
        grid(p, [ring(y, m) for y in heights], [[(i / m, max(.004, y / 2.2) if mat == "hw_foot" else y / 2.2) for i in range(m + 1)] for y in heights], mat)
    if not close:
        return
    thick, base = pole(kind, 0)[0] * s, level(x, z)
    for a, k in zip(roots, reach):
        long, way, pts, rr = own.uniform(1.0, 1.7) * k + .4, a, [], []
        px, pz = sin(a) * (thick + .10), cos(a) * (thick + .10)
        for j in range(6):
            w = (.105 + .03 * k) * (1 - j / 5.6)
            # It begins well inside the trunk, so that its end does not show.
            pts.append((px, level(x + px, z + pz) - base + w * .42 - (.05 if j == 5 else 0), pz) if j else (sin(a) * thick * .62, .09, cos(a) * thick * .62))
            rr.append(w)
            way += own.uniform(-26, 26)
            px, pz = px + sin(way) * long / 5, pz + cos(way) * long / 5
        p.tube(pts, rr, "hw_old_fir", seg=6, _smooth=True, colour=lambda c: mix("#a9b07c", "#d8cfc0", max(0, min(1, .5 + 1.6 * noise.noise(c * 2.1)))))
    for i in range(5):  # moss, in the crotches between them
        a, w = roots[i] + own.uniform(22, 38), own.uniform(.10, .17)
        d = thick * 1.35 + .10
        camp.cushion(mossy, (x + sin(a) * d, level(x + sin(a) * d, z + cos(a) * d), z + cos(a) * d), (sin(a) * .35, 1, cos(a) * .35), w * 1.05, w * .75, made, mix("#ffffff", "#b9a878", own.random()))
        spend(3)
    for i in range(7):  # and the limbs that died for want of light
        y, a, long = own.uniform(1.9, 4.6), own.uniform(0, 360), own.uniform(.25, 1.15)
        w, cx, cz = pole(kind, y / s)
        q = turn @ Vector((cx * s, y, cz * s)) + Vector((sin(a), 0, cos(a))) * w * s * .9
        out = Vector((sin(a), own.uniform(-.35, .05), cos(a)))
        bent = Vector((own.uniform(-.2, .2), own.uniform(-.25, .1), own.uniform(-.2, .2)))
        thin.tube([q, q + out * long * .55, q + (out + bent) * long], [.026, .016, .006], "hw_old_fir", seg=5, colour="#a39c90")


def pole_top(kind):
    return POLES[kind[:2]][-1][0] * .93


for i, (x, z, kind, s) in enumerate(near):
    t = r.part("fir", (x, level(x, z), z), lm=0)
    yaw, close = 77 * i, math.hypot(x, z - 9) < 15.5
    put(t, "firs/" + kind, (0, 0, 0), (0, yaw, 0), s, colour="#dfe4d6", weld=False, only=["hw_needles"],
        sway=lambda c: min(1, math.hypot(c.x, c.z) / 4) * .5)
    if kind.endswith("_1"):  # the twigs that hold them; the trunk is another
        put(t, "firs/" + kind, (0, 0, 0), (0, yaw, 0), s, weld=False, only=["hw_fir_bark"], keep=lambda c, kind=kind: c.y > 1.6 and math.hypot(c.x, c.z) > pole(kind, c.y)[0] * 1.4 + .1)
    trunk(r.part("fir_trunk", (x, level(x, z), z), lm=.8 if close else .35), t, x, z, kind, s, yaw, close)
    r.collider((0.6, 6, 0.6), (x, 3, z))

# Then a wall of them, going grey. The nearer ones have bare trunks to look between.
FAR_BARE = {1: .26, 2: .12, 3: .36, 4: .30, 7: .42}
far = r.part("far_firs", lm=0.12)
for i in range(66):
    inner = i % 2
    a = 360 * i / 66 + own.uniform(-2.4, 2.4)
    d = own.uniform(16.6, 19) if inner else own.uniform(19.5, 26)
    x, z = sin(a) * d, 9 + cos(a) * d
    tall, turn = own.uniform(17, 26), own.uniform(0, 90)
    cell = own.choice((1, 3, 4, 7, 2)) if inner else own.choice((0, 1, 2, 5, 6, 0, 5))
    box = ((cell % 4) / 4 + .003, (1 - cell // 4) / 2 + .002, (cell % 4 + 1) / 4 - .003, (2 - cell // 4) / 2 - .002)
    for k in (0, 90):
        far.card(tall / 2 * own.uniform(.9, 1.1), tall, (x, level(x, z) - .05 * tall - .35, z), "hw_far", (0, turn + k, 0), uv_box=box, base=True, colour=mix("#ffffff", "#aebdb8", (d - 16) / 10))
    if cell in FAR_BARE:  # a trunk that is round, over the one in the two pictures, as far up as it is bare
        foot, w = level(x, z), tall * .0190
        far.tube([(x, foot - .5, z), (x, foot + 1.1, z), (x, foot + tall * FAR_BARE[cell], z)], [w * 1.75, w * 1.14, w], "hw_old_fir", seg=6, caps=False, _smooth=True, colour=mix("#c9c0b4", "#8f9690", (d - 16) / 10))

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
for x, z in ((-6.9, 4.6), (6.4, 4.6), (-1.9, 15.6), (-4.4, 2.6), (-2.75, .7)):
    put(under, "plants/fern_" + rng.choice("bcd"), (x, level(x, z) - .01, z), (0, rng.uniform(0, 360), 0), rng.uniform(1.6, 2.2), **leafy)
scatter(("grass_e", "grass_d", "grass_c"), 12, 1.3, 2.1, **leafy)
scatter(("oxalis_c",), 13, 1.0, 1.7, .1, reach=8, weld=False)


def sword(p, x, z, size, count, near_=True, lift=0):
    """Sword fern, which is most of what grows under these trees: fronds a metre long out of one crown, up and then over,
    and last year's lying brown beneath them."""
    foot, off = Vector((x, level(x, z) - .02 + lift, z)), own.uniform(0, 360)
    for i in range(count):
        dead = near_ and i >= count - 2
        a, long = off + 137.5 * i + own.uniform(-12, 12), size * own.uniform(.72, 1.1)
        rise = own.uniform(4, 14) if dead else own.uniform(48, 80) - 16 * (i % 3 == 0)
        fall = 12 if dead else own.uniform(70, 105)
        out, side, w, n = Vector((sin(a), 0, cos(a))), Vector((cos(a), 0, -sin(a))), long * .25, 5 if near_ else 4
        spine, e = [foot + out * .03], 0
        for k in range(n):
            e = rise - fall * ((k + .5) / n) ** 1.35
            spine.append(spine[-1] + (out * cos(e) + Vector((0, 1, 0)) * sin(e)) * long / n)
        light = mix("#ffffff", "#9fb08c", own.random()) if not dead else "#c9b8a4"
        cell = 0 if dead else own.randrange(3)
        if lift == 0 and any(math.hypot(q.x - STUMP[0], q.z - STUMP[1]) < .60 for q in spine):
            continue  # it would come up through the old stump
        for q in spine:  # none of it goes into the ground
            q.y = max(q.y, level(q.x, q.z) + .012 + lift * (q - foot).length * 0)
        fold = .16 if near_ else 0
        p.sheet(lambda u, v: spine[round(v * n)] + side * (.5 - u) * w + Vector((0, 1, 0)) * fold * w * abs(2 * u - 1), 2 if near_ else 1, n, "hw_frond", colour=light,
                uv_scale=(.25, 1), uv_at=(.75 if dead else .25 * cell, 0), sway=lambda c, f=foot, l=long: min(1, (c - f).length / l) * .7)


# In drifts, not dotted about: where one can stand, others can.
swords = r.part("sword_fern", lm=0)
drifts = [(-5.4, 5.3), (-8.6, 3.2), (-8.3, 6.0), (-4.6, 1.2), (-3.4, -1.6), (4.3, -2.8), (5.6, 1.6), (8.2, 1.8), (9.4, 4.6), (-9.6, 9.6), (-3.2, 15.4), (.6, 15.8), (-9.3, 13.4), (6.2, -.2), (-9.0, .2), (3.2, 16.6)]
done = 0
while done < 88:
    if done < 46:
        x, z = own.choice(drifts)
        x, z = x + own.gauss(0, .85), z + own.gauss(0, .85)
    else:  # and on, into the fog, where nobody goes
        a, d = own.uniform(0, 360), own.uniform(11.5, 17.5)
        x, z = sin(a) * d, 9 + cos(a) * d
    if (free(x, z, .25) if math.hypot(x, z - 9) < 14 else level(x, z) > -.30) and abs(x) + abs(z + 1.5) > 4.2:
        sword(swords, x, z, own.uniform(.68, 1.12), 13 if done < 46 else 9, done < 46)
        done += 1


def sapling(p, x, z, high, lift=0):
    """Young hemlock and fir, in the light that comes in over the clearing."""
    foot, lean = Vector((x, level(x, z) - .03 + lift, z)), Vector((own.uniform(-.08, .08), 1, own.uniform(-.08, .08)))
    p.tube([foot, foot + lean * high * .5, foot + lean * high * .93], [high * .011 + .004, high * .007 + .003, .003], "hw_old_fir", seg=5, colour="#5b5148", sway=lambda c: .4 * max(0, (c.y - foot.y) / high) ** 2)
    rows, off = max(8, round(high * 7.5)), own.uniform(0, 360)
    green = mix("#c9d2bd", "#93a083", own.random())

    def spray(root, long, up, h, w, bend, nv, sway):
        u0, v0, u1, v1 = 578, 522, 766, 752  # the small one in the firs' picture; the others are as thick as a hedge
        g_ = Vector(long).normalized()
        n_ = (Vector(up) - g_ * g_.dot(Vector(up))).normalized()
        s_ = n_.cross(g_)
        p.sheet(lambda u, v: root + s_ * ((u - .5) * w) + g_ * (h * v) - n_ * (bend * h * v * v), 1, nv, "hw_needles", colour=green, sway=sway,
                uv_scale=((u1 - u0) / 1024, (v1 - v0) / 1024), uv_at=(u0 / 1024, 1 - v1 / 1024))
    for i in range(rows):
        t = .12 + .78 * i / (rows - 1)
        for k in range(5 if t < .5 else 4):
            a = off + i * 47 + k * (72 if t < .5 else 90) + own.uniform(-14, 14)
            long = high * (.42 - .33 * t) * own.uniform(.72, 1.15)
            # Turned a little about itself, and its sides hang: seen from the side it is still a bough, and not a line.
            roll = own.uniform(-38, 38)
            spray(foot + lean * high * t, (sin(a), .55 * t - .10, cos(a)), (cos(a) * sin(roll), cos(roll), -sin(a) * sin(roll)), long, long * .84, own.uniform(.20, .46), 2,
                  lambda c, f=foot: min(1, .25 + math.hypot(c.x - f.x, c.z - f.z)) * .5)
    for a in (0, 90):
        spray(foot + lean * high * .78, lean, (sin(a), 0, cos(a)), high * .24, high * .18, 0, 1, .4)


young = r.part("saplings", lm=0)
for x, z, high in ((-8.9, 4.9, 1.7), (-7.9, 1.5, 1.1), (5.3, .0, 1.25), (8.9, 3.3, 1.9), (-2.6, 17.4, 1.5), (-9.8, 8.6, 2.2), (-4.4, -2.7, 1.6), (4.9, -4.6, 2.3), (12.3, 5.0, 2.0), (-8.6, 13.0, 1.2),
                   (1.6, 16.6, 1.8), (-12.3, 3.6, 2.4), (4.6, 20.2, 2.4), (-9.4, 18.8, 2.3)):
    sapling(young, x, z, high)

# A nurse log: it came down before anybody camped here, and ferns and a hemlock have made their beds on it.
NURSE = [Vector((-11.7, 0, 3.9)), Vector((-10.2, 0, 3.05)), Vector((-8.7, 0, 2.3)), Vector((-7.3, 0, 1.75))]
log_ = r.part("nurse_log", solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
rings, uvs, n = [], [], 18
for j in range(13):
    t = j / 12
    k = min(2, int(t * 3))
    q = NURSE[k].lerp(NURSE[k + 1], t * 3 - k)
    way = (NURSE[3] - NURSE[0]).normalized()
    side, thick = Vector((way.z, 0, -way.x)), .37 - .10 * t
    q.y = level(q.x, q.z) + thick * .72
    ring = []
    for i in range(n + 1):
        a = 360 * (i % n) / n
        w = thick * (1 + .20 * noise.noise(Vector((cos(a) * 1.6, sin(a) * 1.6, t * 6 + 3))))
        jag = .07 * noise.noise(Vector((cos(a) * 3, sin(a) * 3, 9 + t))) * (3 if j in (0, 12) else 0)
        ring.append(q + side * cos(a) * w + Vector((0, 1, 0)) * sin(a) * w + way * jag)
    rings.append(ring)
    uvs.append([(i / n, t * 2.1) for i in range(n + 1)])
mossed = lambda c: mix("#b9a98f", "#9aa565", max(0, min(1, (c.y - level(c.x, c.z)) * 1.7 - .35 + noise.noise(c * 2.4))))
grid(log_, rings[::-1], uvs[::-1], "hw_old_fir", colour=mossed)
for ring, way_ in ((rings[0], -1), (rings[-1], 1)):  # rotten at the ends, and hollow
    mid = sum(ring[:n], Vector()) / n
    deep = mid - way * way_ * .30
    rows = [ring, [mid + (q - mid) * .74 - way * way_ * .05 for q in ring], [deep + (q - mid) * .5 for q in ring], [deep] * (n + 1)]
    grid(log_, rows if way_ < 0 else rows[::-1], [[(i / n, j * .06 + .1) for i in range(n + 1)] for j in range(4)][::way_ * -1], "hw_old_fir", colour=lambda c, m=mid: mix("#b08a62", "#3a2b20", min(1, abs((c - m).dot(way)) * 3.6)))
beds = r.part("nurse_moss", lm=0)
for i in range(15):
    t = own.uniform(.04, .96)
    k = min(2, int(t * 3))
    q = NURSE[k].lerp(NURSE[k + 1], t * 3 - k)
    thick, a = .37 - .10 * t, own.uniform(50, 130)
    q.y = level(q.x, q.z) + thick * .72
    out = side * cos(a) + Vector((0, 1, 0)) * sin(a)
    w = own.uniform(.13, .24)
    camp.cushion(beds, q + out * thick * .97, out, w * .95, w * .55, made, mix("#ffffff", "#b9a878", own.random()), n=13)
    spend(3)
for t, size in ((.22, .5), (.58, .62), (.83, .45)):
    q = NURSE[0].lerp(NURSE[3], t)
    sword(swords, q.x, q.z, size, 8, False, lift=.55 - .1 * t)
sapling(young, *NURSE[0].lerp(NURSE[3], .42).xz, .95, lift=.58)

# Older still: cut by hand, by the look of it.
x, z = STUMP
old = r.part("old_stump", (x, level(x, z) - .10, z), (0, 40, 0), solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
camp.stump(old, level, made)

# What has come down since. Thin things lie on the ground as it slopes; none is flat enough to flicker.
fallen = r.part("litter", lm=0)


def slope(x, z, e=.07):
    return Vector(((level(x - e, z) - level(x + e, z)) / (2 * e), 1, (level(x, z - e) - level(x, z + e)) / (2 * e))).normalized()


done = 0
while done < 430:
    x, z = (own.gauss(-.6, 3.4), own.gauss(6.2, 3.6)) if done % 3 else (own.uniform(-11, 11), own.uniform(-3, 19))
    fire_ = math.hypot(x - FIRE[0], z - FIRE[1])
    if level(x, z) < -.34 or fire_ < 1.25 or abs(x) < 2.8 and z < .4 or math.hypot(x - TENT[0], z - TENT[1]) < 1.9 or math.hypot(x - SHACK[0], z - SHACK[1]) < 3.3 or math.hypot(x, z - 2.1) < .9:
        continue
    a, up = own.uniform(0, 360), slope(x, z)
    cell = own.choice((0, 1, 2, 3, 0, 1, 3, 4, 5, 6, 7, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15))
    size = own.uniform(.13, .24) if cell < 4 else own.uniform(.09, .15) if cell < 12 else own.uniform(.16, .38)
    flat = cell >= 12
    way_ = Vector((sin(a), 0, cos(a)))
    way_ = (way_ - up * way_.dot(up) + up * (0 if flat else own.uniform(.02, .12))).normalized()
    q = Vector((x, level(x, z) + .010, z)) - way_ * size / 2
    leaf(fallen, q, way_, up + Vector((own.uniform(-.14, .14), 0, own.uniform(-.14, .14))), size, size, "hw_litter", cell, (4, 4), mix("#ffffff", "#8f8371", own.random()),
         0 if flat else -own.uniform(.02, .12), curl=0 if flat else own.uniform(.04, .20), nu=1 if flat else 2, nv=1 if flat else 2)
    done += 1
for i in range(11):  # boughs the wind took off
    x, z = own.uniform(-10, 10), own.uniform(-2, 18)
    while not free(x, z, .1):
        x, z = own.uniform(-10, 10), own.uniform(-2, 18)
    a = own.uniform(0, 360)
    long = own.uniform(.55, .9)
    tip = level(x + sin(a) * long, z + cos(a) * long) - level(x, z)
    put(under, "wood/stick_" + "bc"[i % 2], (x, level(x, z) + .028, z), (-math.degrees(math.atan2(tip, long)), a, 0), (.9, .9, long), colour="#d6c8b4", weld=False)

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

# Some lie half in the mud and half in the water, and reeds stand where it is shallow. None of it by the jetty.
tide = random.Random(404)


def edge(a, y):
    """Where the shore is so high, looking a degrees from the middle of the lake."""
    lo, hi = 3.0, 8.5
    for _ in range(24):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if level(LAKE[0] + sin(a) * 1.25 * k, LAKE[1] + cos(a) * k) < y else (lo, k)
    return LAKE[0] + sin(a) * 1.25 * lo, LAKE[1] + cos(a) * lo


clear = lambda x, z: abs((x - .4) * cos(68) - (z - 11.9) * sin(68)) > 1.5
for a in (188, 193, 199, 206, 210, 219, 300, 311):
    x, z = edge(a, -.42 + tide.uniform(-.08, .015))
    w = .10 + .17 * tide.random() ** 1.4
    if clear(x, z):
        camp.stone(stones, (x, max(level(x, z), -.47) + w * .16, z), (w * 1.25, w * .72, w), tide.uniform(0, 360), tide, detail=2, cuts=7,
                   colour=lambda c: mix("#38352f", "#8d8778", max(0, min(1, (c.y + .36 + .03 * noise.noise(c * 9)) * 16))))
for a, n in ((191, 15), (203, 20), (223, 17), (235, 12), (303, 18), (316, 14)):
    x, z = edge(a, -.50)
    if clear(x, z):
        camp.reeds(under, (x, z), level, tide, n, n // 5)

small_ = r.part("pebbles", lm=0)
for i in range(44):  # and the small ones the water has washed clean
    a = own.uniform(150, 335)
    k = own.uniform(.83, .99)
    x, z = LAKE[0] + sin(a) * 9 * k, LAKE[1] + cos(a) * 7.2 * k
    if abs((x - .4) * cos(68) - (z - 11.9) * sin(68)) > 1.2:
        w = .05 + .11 * own.random() ** 2.5
        small_.rock(w, (x, level(x, z) + w * .12, z), "hw_pebble", (1.2, .62, 1), .45, 2,
                    colour=lambda c, dry=mix("#cfcabd", "#6e7468", own.random()): mix("#403c34", dry, max(0, min(1, (c.y + .37) * 9))))

# Mushrooms, which chime if you tap them.
def mushroom(m, s, at=(0, 0, 0), age=1):
    camp.agaric(m, s, at, age, small)
    for _ in range(13):
        made.random()  # see spend


for i, (x, z) in enumerate([(-4.6, 4.6), (-4.2, 5.0), (-4.75, 5.2), (2.2, 4.3), (1.8, 4.0), (-4.4, 11.6)]):
    m = r.part("mushroom", (x, level(x, z), z), swing=dict(stands=True, sounds=[f"glow_{i}"], stiffness=160, damping=5, push=90, burst="dust", volume=0.4, margin=.05))
    mushroom(m, .17 + .05 * (i % 3), age=(0, 1, 2, 2, 0, 1)[i])

# The fire, in a ring of stones on scorched ground.
fx, fz = FIRE
hearth = r.part("fire_stones", (fx, 0, fz), solid=True, lm=2, touch=dict(sounds=["stone_0", "stone_1", "stone_2"], volume=.4))
pit = r.part("fire_pit", (fx, 0, fz), solid=True, lm=0)
# Black where the fire licks them, grey behind.
SOOT = lambda c: mix("#241f1c", "#9a958c", max(0, min(1, (math.hypot(c.x, c.z) - .575 + .11 * noise.noise(c * 7)) * 5.5)))
turn = 8
for wide in (.205, .150, .180, .235, .140, .190, .165, .225, .150, .200, .175, .130):
    # Laid by hand, big and small, each against the last. They sit in the ash and lean as they like.
    a = turn + wide * 76
    turn += wide * 152 + 1.5
    d, own_ = .705 + made.uniform(-.025, .03), made.uniform(.88, 1.12)
    h, t = wide * made.uniform(.62, .92), wide * made.uniform(.66, .86)
    camp.stone(hearth, (sin(a) * d, h * .50, cos(a) * d), (wide * 1.09, h * 1.06, t * 1.08), a + made.uniform(-14, 14), made, colour=lambda c, k=own_: tuple(v * k for v in SOOT(c)))


def ember_bed(u, v):
    a, d = 2 * math.pi * -u, v * .56
    x, z = math.sin(a) * d, math.cos(a) * d
    # It comes out of the ground at a slant: a rim lying on it would show as a line.
    return x, -.016 + (.032 + .074 * (1 - v ** 2) + .020 * noise.noise(Vector((x * 9, 5, z * 9)))) * min(1, (1 - v) * 5), z


bed = lambda x, z: ember_bed(-math.atan2(x, z) / 2 / math.pi, min(1, math.hypot(x, z) / .56))[1]
# It wears the same picture as the ground round it, so that nobody can say where the one stops.
pit.sheet(ember_bed, 30, 8, "scorch", uv_all=lambda c: on_piece("scorch", c.x + fx, c.z + fz), colour=lambda c: mix("#5a524c", "#ffffff", max(0, min(1, .6 + 1.4 * noise.noise(c * 9) + 1.2 * (math.hypot(c.x, c.z) - .34)))))


def heart(u, v):
    """The middle of it is all coals."""
    a = 2 * math.pi * -u
    d = v * (.25 + .07 * noise.noise(Vector((math.sin(a) * 1.7, 3, math.cos(a) * 1.7))))
    x, z = math.sin(a) * d, math.cos(a) * d
    return x, bed(x, z) + (.016 + .018 * noise.noise(Vector((x * 24, 1, z * 24)))) * (1 - v ** 3) - .008 * v ** 4, z


pit.sheet(heart, 24, 7, "hw_char", uv_all=lambda c: (c.x, c.z))
for i in range(46):  # what the wood falls into: lumps of charcoal, alight underneath
    a, d = own.uniform(0, 360), .46 * own.random() ** (.55 if i % 3 else 1.6)
    w = own.uniform(.014, .040)
    x, z = sin(a) * d, cos(a) * d
    pit.rock(w, (x, bed(x, z) + w * .30, z), "hw_char", (1.25, .72, 1), .7, 2 if w > .032 else 1)


def burning(p, foot, tip, w, half=False, burnt=.45, own_=0):
    """A stick of firewood from foot to tip with its far end in the fire: bark and clean wood first, then black, cracked into
    squares and thinner, with the fire in the cracks. half: it was split, and lies on its back."""
    foot, tip = Vector(foot), Vector(tip)
    way, long = (tip - foot).normalized(), (tip - foot).length
    side = way.cross(Vector((0, 1, 0))).normalized()
    up = side.cross(way)
    n, m = 14, 11

    def ring(t, lay=0):
        out, black = [], max(0, min(1, (t - burnt) * 5))
        for i in range(n + 1):
            a = 360 * (i % n) / n
            q = Vector((cos(a), sin(a)))
            if half and q.y > .12:
                q = Vector((q.x * (1 - .12 * q.y), .12 + .05 * q.y))
            k = w * (1 + .10 * noise.noise(Vector((q.x * 2, q.y * 2, t * 5 + own_))) - black * (.16 + .30 * max(0, t - .62) + .16 * noise.noise(Vector((q.x * 3.4, q.y * 3.4, t * 9 + own_)))))
            # It never chars to a line: here it has eaten further along, there it hangs back.
            jag = .75 / m * noise.noise(Vector((q.x * 2.6, q.y * 2.6, own_ + 5))) * math.exp(-((t * m - line) / 1.1) ** 2)
            out.append(foot + way * (long * (t + jag)) + side * q.x * k + up * q.y * k)
        return out
    line = 1 + round(burnt * m)
    ts = [j / m for j in range(m + 1)]
    scorched = lambda c: mix("#ffffff", "#17120f", max(0, min(1, ((c - foot).dot(way) / long - burnt + .20) * 6)))
    raw, black = ts[:line + 1], ts[line:]
    split = [i for i in range(n) if half and sin(360 * (i + .5) / n) > .12]
    for flat in (False, True) if half else (False,):
        lo, hi = (min(split), max(split) + 1) if flat else (max(split) + 1 - n, min(split)) if half else (0, n)
        idx = list(range(lo, hi + 1))
        rows = [[ring(t)[i % n] for i in idx] for t in raw]
        s0, s1 = camp.STRIPS[int(own_) % 7]
        uv = [[(s0 + (s1 - s0) * k / (len(idx) - 1), t * long * camp.METRE + own_) if flat else (k / n * 2 * math.pi * w / .5, t * long / .5) for k, _ in enumerate(idx)] for t in raw]
        grid(p, rows, uv, "hw_lumber" if flat else "hw_bark", colour=(lambda c: tuple(a * b for a, b in zip(scorched(c), (.50, .32, .17)))) if flat else scorched)
    grid(p, [ring(t) for t in black], [[(i / n * 2 * math.pi * w / .32 + own_, t * long / .32) for i in range(n + 1)] for t in black], "hw_char",
         colour=lambda c: mix("#2a231f", "#ffffff", max(0, min(1, (((c - foot).dot(way) / long) * m - line - .1) * .9))))
    for t, mat, back in ((0, "hw_wood_end", False), (1, "hw_char", True)):
        r_, mid = ring(t), sum(ring(t)[:n], Vector()) / n
        rows, uv = [[mid] * (n + 1), r_], [[(.5, .5)] * (n + 1), [(.5 + .40 * cos(360 * i / n), .5 + .40 * sin(360 * i / n)) for i in range(n + 1)]]
        grid(p, rows[::-1] if back else rows, uv[::-1] if back else uv, mat)


# As people do lay them: two across each other on the coals, the rest leaning in on those, all with their far ends burning. The
# side where the stick is taken from is left open.
for k, (a, d0, y0, b, d1, y1, w, half) in enumerate((
        (18, .50, .085, 196, .17, .100, .058, False), (118, .50, .115, 292, .16, .185, .052, True), (268, .50, .110, 84, .10, .265, .054, False),
        (322, .47, .085, 150, .03, .345, .046, True), (66, .47, .080, 250, .02, .330, .043, False), (166, .45, .090, 350, .03, .325, .036, True))):
    burning(pit, (sin(a) * d0, y0, cos(a) * d0), (sin(b) * d1, y1, cos(b) * d1), w, half, (.34, .26, .38, .24, .32, .20)[k], k * 3.7)
for a, d, y in ((96, .40, .10), (232, .38, .10), (300, .30, .13)):
    put(pit, "wood/stick_a", (sin(a) * d, y, cos(a) * d), (24, a + 160, 0), (1.2, 1.2, .62), colour="#2a221d")
r.spot("flame", (fx, 0.12, fz), name="campfire", size=[0.50, 0.98, 0.50], relights=25,
       light=dict(colour="#ff8a3c", power=9, reach=11, bulb=0.35))
# Fire comes up between the logs in several places, and not to one height.
for dx, dy, dz, w, h in ((-.17, .13, .07, .32, .56), (.16, .12, .10, .28, .46), (.05, .13, -.18, .30, .62)):
    r.spot("flame", (fx + dx, dy, fz + dz), name="campfire", size=[w, h, w], relights=25, nouse=True)
r.spot("bits", (fx, 1.6, fz), of="embers", size=[.5, 1, .5])
# A stick with its end in it, to carry some of it somewhere else. The grab is by the cold end.
BRAND = 205
way = Vector((-sin(BRAND), 0, -cos(BRAND)))  # inward
foot = Vector((fx, 0, fz)) - way * 1.25
brand = r.part("brand", (foot.x, level(foot.x, foot.z) + .006, foot.z), (0, BRAND + 180, 0), smooth_angle=50,
               grab=dict(name="Burning stick", mass=.3, tags_out=["Fire", "Hot"], tip=[0, .50, .84], radius=.05, sounds=["wood_0", "wood_1"], home_after=60))
wood = [(.002, .012, 0), (-.006, .125, .20), (.008, .235, .42), (.002, .352, .62), (0, .462, .80)]
camp.burning_stick(brand, wood, random.Random(205))
brand.lathe([(0, -.022), (.0125, -.014), (.0140, .002), (.0112, .014), (.0050, .021), (0, .023)], wood[-1], "hw_coals", 10, (60, 0, 0), caps=False, wobble=.2)
# Tongues of it, each bent its own way: pale where it leaves the wood, red at the tip.
for dx, dz, k, bx_, bz_ in ((0, .002, .92, .016, -.012), (.011, -.020, .70, .030, .010), (-.011, -.028, .78, -.024, -.018), (.003, -.056, .56, .010, -.026), (-.006, -.086, .38, -.014, .004)):
    root = Vector((dx, .455 + dz * .58, .80 + dz))
    brand.curve([root + Vector((bx_ * t * t + .006 * math.sin(t * 7 + dz * 90), .150 * k * t, bz_ * t * t)) for t in (0, .2, .45, .72, 1)], [.009 * k, .0165 * k, .0130 * k, .0065 * k, .0008], "wick", seg=7, steps=3,
                colour=lambda c, y=root.y, k=k: mix("#fff0b0", "#ff5a20", max(0, min(1, (c.y - y) / (.150 * k)))))
r.spot("sound", (fx, .4, fz), clip="loop_fire", volume=.6, reach=11)
r.light((fx, 0.9, fz), "#ff8f45", 5.0, 13, bulb=0.3)

# Somewhere to sit: two fallen logs, and two stools somebody brought.
for i, (a, dist) in enumerate([(-70, 2.1), (25, 2.3), (150, 2.2)]):
    x, z = fx + sin(a) * dist, fz + cos(a) * dist
    s = r.part("log_seat", (x, level(x, z), z), (0, a, 0), solid=True)
    if i < 2:
        # Both were sawn off something the wind brought down, rolled here, and sat on ever since.
        run = lambda t, lift, bend: (t, level(x + cos(a) * t, z - sin(a) * t) - level(x, z) + lift, bend)
        if i:
            camp.felled(s, [run(-1.22, .168, .07), run(-.42, .172, -.01), run(.45, .165, -.02), run(1.30, .150, .06)], [.205, .196, .188, .172], made, stubs=((.80, 62, .07), (.13, -48, .04)), worn=(.31, .66), mossy=.42)
        else:
            camp.felled(s, [run(-1.28, .135, -.09), run(-.45, .150, .0), run(.45, .155, .03), run(1.16, .165, -.02)], [.165, .180, .186, .200], made, stubs=((.17, 40, .10),), worn=(.33, .69), mossy=.55)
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
# Sewn, not only cut: the fly has a hem turned over a cord, and the door has a zip.
ROPE, THREAD_ = "#cdbd93", "#e6c79c"


def rim_of(low, many):
    """The edge of a piece of the tent that goes round and is at least so high, in order."""
    corners, groups, _ = load("tent")["body"]
    where, spare = lambda i: tuple(round(v, 3) for v in corners[i]), {}
    for faces in groups.values():
        for vi, _ in faces:
            for i, j in zip(vi, [*vi[1:], vi[0]]):
                e = frozenset((where(i), where(j)))
                if len(e) == 2:
                    spare[e] = spare.get(e, 0) + 1
    near = {}
    for e, n in spare.items():
        if n == 1:
            a, b = sorted(e)
            near.setdefault(a, []).append(b)
            near.setdefault(b, []).append(a)
    found, seen = [], set()
    for s in sorted(near):
        line = [s] if s not in seen else []
        seen.add(s)
        while line and (n := [q for q in near[line[-1]] if q not in seen]):
            line.append(n[0])
            seen.add(n[0])
        if len(line) > 1 and min(q[1] for q in line) > low and len(line) == many:
            found.append(line)
    return found



def sewn_up(tent):
    """The hem of the fly and the zip of the door."""
    hem = max(rim_of(.6, 64), key=lambda line: sum(q[1] for q in line))
    turns_at = [k for k in range(64) if abs(abs(hem[k][0]) - abs(hem[k][2])) < .03]
    line = [Vector(q) - Vector((0, .002, 0)) for k, q in enumerate(hem) if any((k - t) % 64 in (0, 1, 2, 63, 62) or (k - t) % 2 == 0 for t in turns_at[:1])]
    tent.tube([*line, line[0]], .0070, "hw_tent", seg=4, _smooth=True, caps=False, colour="#a08a80")
    tent.bm.normal_update()
    sewn = BVHTree.FromBMesh(tent.bm)
    door = next(line for line in rim_of(.1, 42) if abs(max(q[0] for q in line) - .4) < .02 and max(q[2] for q in line) < -.8)
    door = sorted((q for q in door if q[0] < .398), key=lambda q: math.atan2(q[1] - .56, -(q[0] - .398) + .001))
    door = [Vector(q) for q in door]
    face_ = Vector((0, .42, -.91))
    tent.tube(door[::2] + door[-1:], .0040, "ink", seg=4, _smooth=True, caps=False)
    camp.dashes(tent, sewn, door, face_, -.0070, .0215, (.0112, .0065), "steel", "#ffffff")
    camp.dashes(tent, sewn, door, face_, .0100, .0300, (.0190, .0017), "white", THREAD_)
    # The zip's slider is at the bottom, where whoever opened it let go, with a tab to pull.
    low = door[0] if door[0].y < door[-1].y else door[-1]
    low = low + Vector((-.030, .004, -.006))
    tent.box((.024, .017, .010), tuple(low), "steel", (-25, 0, 5), bevel=.002, segments=1)
    tent.box((.012, .036, .0035), tuple(low + Vector((.002, -.022, -.013))), "steel", (-8, 0, 5), bevel=0)
    tent.box((.018, .030, .0050), tuple(low + Vector((.003, -.050, -.016))), "ink", (-4, 0, 5), bevel=0)


sewn_up(tent)
tent.box((2.584, .018, 2.584), (0, .011, 0), "ink", bevel=0)      # up to the walls: no daylight comes in under them
# A woven mat on that, bound along its edges, not quite flat.
tent.sheet(lambda u, v: ((u - .5) * 2.30, .0235 + .0022 * math.sin(u * 9 + v * 4) * math.sin(v * 13), (v - .5) * 2.24), 5, 5, "hw_flannel", uv_scale=(2.3, 2.24), colour="#c9b79a")
tent.tube([(sx * 1.150, .0245, sz * 1.120) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], .0065, "soft", seg=5, colour="#8a4a34")
for sx in (-1, 1):
    for sz in (-1, 1):
        put(tent, "tent/stake", (sx * 1.44, -.02, sz * 1.44), (sz * 18, 0, -sx * 18))
        # A strap of webbing from the corner, sewn into a loop that the peg goes through.
        a_, b_, wide_ = Vector((sx * 1.268, .048, sz * 1.268)), Vector((sx * 1.478, .073, sz * 1.478)), Vector((sz * .0095, 0, -sx * .0095))
        tent.sheet(lambda u, v: a_.lerp(b_, v) + wide_ * (2 * u - 1) * (1 - .25 * v), 1, 3, "ink", thick=.0035)
# A line from the middle of each side of the fly, drawn out to a peg with a slide on it.
for sx, sz in ((1, 0), (-1, 0), (0, 1)):  # the door is on the fourth
    top = max((c for c in load("tent")["trim"][0] if c.y > 1.02 and abs(c.x * sz + c.z * sx) < .14), key=lambda c: c.x * sx + c.z * sz)
    peg = Vector((sx * 1.86, .04, sz * 1.86 + (.10 if sx else 0)))
    peg.y = level(*(place((TENT[0], ty, TENT[1]), (0, -74, 0)) @ peg).xz) - ty + .055
    # It hangs a little: rope, through an eye on the fly, down to the slide, round the peg and back up to the slide.
    way_ = (peg - top).normalized()
    side_ = way_.cross(Vector((0, 1, 0))).normalized()
    flat_ = side_.cross(way_)
    hang = lambda t: top.lerp(peg, t) - Vector((0, .034 * 4 * t * (1 - t), 0))
    tent.tube([top + way_ * .014 + side_ * (.011 * math.sin(t)) + way_ * (.011 * -math.cos(t)) for t in (math.tau * k / 8 for k in range(9))], .0030, "steel", seg=3, _smooth=True)
    tent.tube([top + way_ * .020, *(hang(t) for t in (.12, .24, .36, .48, .60))], .0044, "soft", seg=5, _smooth=True, colour=ROPE)
    slide = hang(.62)
    along = (hang(.66) - hang(.58)).normalized()
    ends = [slide + along * d + side_ * s * w_ for d, s, w_ in ((-.026, -1, .010), (-.026, 1, .010), (.026, 1, .014), (.026, -1, .014))]
    up_ = side_.cross(along) * .0028
    tent.mesh([*(q - up_ for q in ends), *(q + up_ for q in ends)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "steel")
    loop = [slide + along * .020 - side_ * .008, peg.lerp(slide, .5) - side_ * .007 - Vector((0, .008, 0)), peg - side_ * .007 - way_ * .01, peg + way_ * .006, peg + side_ * .007 - way_ * .01, peg.lerp(slide, .5) + side_ * .007 - Vector((0, .006, 0)), slide + along * .020 + side_ * .008]
    tent.tube(loop, .0042, "soft", seg=4, _smooth=True, colour=ROPE)
    tent.ball(.0085, tuple(slide - along * .016 + flat_ * .005), "soft", (1, .8, 1), seg=6, colour=ROPE)      # the knot that keeps it there
    put(tent, "tent/stake", tuple(peg - Vector((0, .065, 0))), (sz * 18, 0, -sx * 18))
bags = r.part("sleeping_bags", (TENT[0], ty + .02, TENT[1]), (0, -74, 0), touch=dict(sounds=["zip_0", "cloth_1", "cloth_2"], volume=.5))
camp.sleeping_bag(bags, (.50, 0, .10), 3, "#a03a2c", small)
camp.sleeping_bag(bags, (-.49, 0, .12), -4, "#4f7f9e", small)
put(bags, "camp/sack", (.53, .150, .88), (0, 7, 0), (1, .95, 1), colour="#b0503a")
# What is left if somebody brings the fire over: the poles, down and bent, and the pegs.
f.ash(r, (TENT[0], ty, TENT[1]), 1.0, 31, name="tent_ash", ground=lambda x, z: level(x, z) + .004, wood=False)
gone = r.parts[-1]
for a, lift in ((20, .30), (104, .24), (236, .34), (300, .20)):
    foot, tip = Vector((sin(a) * 1.27, .012, cos(a) * 1.27)), Vector((sin(a + 28) * -.25, .13, cos(a + 28) * -.25))
    gone.curve([tuple(foot), tuple(foot.lerp(tip, .35) + Vector((0, lift, 0))), tuple(foot.lerp(tip, .7) + Vector((.1, lift * .8, .06))), tuple(tip)], .008, "ash_char", seg=5, steps=3, colour="#4a423c")
r.light((TENT[0], ty + .85, TENT[1]), "#ffb060", 1.3, 4)
r.spot("seat", (TENT[0], ty + .10, TENT[1]), (0, 106, 0), name="tent", text="Get in out of the rain")

# The camp kitchen under its tarp: a stove whose rings light, a kettle, mugs that can be drunk from.
TOP = .748
kyaw = -78
kx, ky, kz = KITCHEN[0], level(*KITCHEN), KITCHEN[1]
frame = place((kx, ky, kz), (0, kyaw, 0))
at = lambda *p: tuple(frame @ Vector(p))
kit_ = r.part("camp_kitchen", (kx, ky, kz), (0, kyaw, 0), solid=True, touch=dict(sounds=["metal_0", "metal_1"], volume=.4))
camp.table(kit_, made, TOP)
BLUE, CREAM = "#2f5f73", "#e6dcc4"
sx, sz = -.95, .02
camp.stove(kit_, sx, TOP, sz, BLUE)
r.spot("flame", at(sx + .145, TOP + .112, sz), (0, 0, 0), name="ring", size=[.15, .07, .15], material="flame_blue", out=True)
r.spot("flame", at(sx - .145, TOP + .112, sz), (0, 0, 0), name="ring2", size=[.15, .07, .15], material="flame_blue")
kettle = r.part("kettle", at(sx - .145, TOP + .130, sz), (0, kyaw, 0), grab=dict(name="Kettle", pour=dict(lip=[.18, .14, 0]), sounds=["metal_0", "metal_1"], home_after=60))
camp.kettle(kettle)
r.spot("bits", at(sx - .145 + .18, TOP + .30, sz), of="steam", size=[.05, .1, .05])
camp.skillet(kit_, (-.30, TOP + .0005, .05), 115)
for i in range(3):
    where, turn = at(.12 + i * .17, TOP + .001, .20 - .11 * (i % 2)), kyaw + 70 + 75 * i
    m = r.part("cocoa", where, (0, turn, 0), edible=dict(drink=True, hot=True, stages=[f"cocoa_empty{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Cocoa"))
    e = r.part("cocoa_empty", where, (0, turn, 0), loose=True)
    camp.mug(m, i, True, small)
    camp.mug(e, i, False, small)
rain = r.part("tarp", at(0, 0, 0), (0, kyaw, 0), touch=dict(sounds=["cloth_0", "cloth_1"], burst="drops", count=14, volume=.5, size=[4.1, .6, 2.9], at_local=[0, 2.25, 0]))
W, D = 4.1, 2.9
ropes = r.part("tarp_ropes", at(0, 0, 0), (0, kyaw, 0), lm=0)
for gx, gy, gz, u, v in camp.tarp(rain, ropes, W, D, lambda u, v: 2.42 - .42 * (1 - v) + .07 * u, lambda a, b: level(*at(a, 0, b)[::2]) - ky, made):
    put(ropes, "tent/stake", (gx, gy - .01, gz), ((1 if v else -1) * 16, 0, (-1 if u else 1) * 14), 1.1)

# What people brought, some of it within reach of the stools.
cx, cz = .62, 4.9
crate = r.part("crate", (cx, level(cx, cz) - .005, cz), (0, 196, 0), solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.5))
camp.crate(crate, made)
box_ = r.part("boombox", (cx, level(cx, cz) + .335, cz), (0, 192, 0), touch=dict(sounds=["click", "key_1", "key_3", "key_4"], burst="notes", count=6, volume=.45))
camp.boombox(box_)
sides = [c.z for c in load("camp")["cassette"][0] if c.y > .028]
thin = min(sides), max(sides)
for i, (x, z, turn) in enumerate(((.98, .10, 30), (1.12, -.10, -50), (1.20, .16, 80), (.99, .105, 8))):
    # Lying on the table, the last on top of the first.
    t = r.part("tape", at(x, TOP + (.007 if i < 3 else .021), z), (-90, kyaw, 0), grab=dict(name="Tape", mass=.1, sounds=["click"]))
    put(t, "camp/cassette", rot=(0, 0, turn))
    camp.spool(t, turn)
    for side in (0, 1):
        t.card(.0865, .0165, tuple(place(rot=(0, 0, turn)) @ Vector((0, .0185, thin[side] + (.0014 if side else -.0014)))), "hw_kit", (0, 0 if side else 180, turn if side else -turn),
               uv_box=(.752, .25 - (i + 1) * .0625 + .008, .998, .25 - i * .0625 - .002))
# A cold box whose lid goes up, with something to drink in it.
cool = at(1.95, 0, -.15)
cool = (cool[0], level(cool[0], cool[2]) - .003, cool[2])
cyaw = kyaw + 24
box_ = r.part("cooler", cool, (0, cyaw, 0), solid=True, toggle=dict(shows=["cooler_lid_open"], hides=["cooler_lid"], text="Cold box", everyone=True, sound="creak_0"))
# Red outside; white within, as they are, with a bead round the mouth of it, a drain at one end and its plug on a strap.
inner = lambda c: .0204 < c.y < .2715 and abs(c.x) < .327 + .09 * c.y and abs(c.z) < .1895 + .06 * c.y
put(box_, "camp/cooler", keep=lambda c: not inner(c))
put(box_, "camp/cooler", mat="enamel", keep=inner, colour="#d6d3c6")
mouth_ = [(x, .2795, z) for x, z in camp.rrect(.698, .409, .045, 3)]
box_.tube(mouth_ + mouth_[:1], .0075, "enamel", seg=6, _smooth=True, colour="#dedacb")
box_.lathe([(.021, -.004), (.021, .005), (.017, .008), (.013, .008), (.012, .017), (.009, .019), (0, .019)], (-.372, .062, .115), "enamel", 14, (0, 0, 81), caps=False, colour="#d6d3c6")
camp.ice(box_, (0, .058, 0), .69, .345, small)
put(r.part("cooler_lid", cool, (0, cyaw, 0), loose=True), "camp/cooler_lid")
hinge = Vector((0, .30, -.215))
lid = r.part("cooler_lid_open", cool, (0, cyaw, 0), loose=True)
turn = place(rot=(-104, 0, 0))
put(lid, "camp/cooler_lid", tuple(hinge - turn @ hinge), (-104, 0, 0))
for i in range(2):
    where = tuple(place(cool, (0, cyaw, 0)) @ Vector((-.12 + i * .2, .022, .02 - i * .05)))
    e = r.part("soda_empty", where, loose=True)
    m = r.part("soda", where, edible=dict(drink=True, cold=True, stages=["soda_empty" + ("_2" if i else "")], returns=30, name="Root beer"))
    camp.soda(m, True)
    camp.soda(e, False)

# A pail of water that will put the fire out, and the spade for afterwards.
bx, bz = 1.35, 8.1
pail = r.part("bucket", (bx, level(bx, bz), bz), (0, 40, 0), grab=dict(name="Pail of water", mass=1.0, pour=dict(lip=[0, .31, .17]), sounds=["wood_0", "wood_1"], home_after=60))
camp.pail(pail, made)
pail.lathe([(.149, 0), (.07, .001), (0, 0)], (0, .245, 0), "water_clear", 24, caps=False)
sx, sz = -2.75, 5.35
spade = r.part("spade", (sx, level(sx, sz) - .15, sz), (0, 200, 0), grab=dict(name="Spade", mass=1.0, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .10, 0], radius=.09, sounds=["metal_0", "metal_1"]))
camp.spade(spade, random.Random(82))

# The caretaker's shack over the way. Nobody is in; there is no harm in knocking.
sy = level(*SHACK) - .02
shack = r.part("shack", (SHACK[0], sy, SHACK[1]), (0, 150, 0), solid=True)
put(shack, "shack/shack", only=["hw_shack_gable", "hw_shack_trim", "hw_shack_roof"])
put(shack, "shack/shack", only=["hw_shack_window"], keep=lambda c: not (1.7 < c.y < 2.8 and c.z > 2.8 and (.05 < c.x < .21 or -1.40 < c.x < -1.24)))  # all but what holds the porch roof
camp.shack(shack, made)
shack.box((.97, 1.2, .02), (.2, 3.61, 2.63), "ink", bevel=0)  # the loft is open, and dark
knock = place((SHACK[0], sy, SHACK[1]), (0, 150, 0)) @ Vector((-.62, 1.2, 3.0))
r.spot("touch", tuple(knock), (0, 150, 0), name="shack_door", size=[.9, 1.8, .3], sounds=["wood_0", "wood_1"], volume=.7, cooldown=.25)

# The notice board, for those who made what is here.
K = 1.2
board = r.part("notice_board", (KIOSK[0], level(*KIOSK) - .03, KIOSK[1]), (0, 112, 0), solid=True)
camp.kiosk(board, K, made)
board.box((.664 * K, .83 * K, .004), (.19 * K, .815 * K, .0245), "white", bevel=0)  # pinned flat on the boards
board.card(.66 * K, .825 * K, (.19 * K, .815 * K, .0245 + .0045), "hw_notice_big_x")
for x in (-.31, .31):
    for y in (-.39, .39):
        board.ball(.008, ((.19 + x) * K, (.815 + y) * K, .0245 + .005), "steel", seg=10)

# A jetty that has settled at one corner.
Q = .85
jet = r.part("jetty", (.4, 0, 11.9), (0, 68, 0), solid=True)
put(jet, "pier/deck", (0, -3.315 * Q, .9), (0, 0, 0), Q, above=-1.9)
put(jet, "pier/landing", (.02, -3.215 * Q - .03, 4.52), (0, 0, 1.1), Q, above=-2.2)

def nailed(jet):
    """What time and use put on a jetty."""
    # What holds it: two nails at each end of every plank, the rings of the posts, and rope about those that boats were tied to.
    jet.bm.normal_update()
    planks, own = BVHTree.FromBMesh(jet.bm), random.Random(77)
    PIER = ((place((0, -3.315 * Q, .9)), (1.095, -.895, -.23, .895, 1.80, -.675, 1.335, 1.56, -.46, .69, .05, .45), ((-.975, -.69, .125), (1.0, -.67, .12))),
            (place((.02, -3.215 * Q - .03, 4.52), (0, 0, 1.1)), (.11, -1.89, .815, .35, -1.21, -1.67, 1.06, -.09, .57, -1.45, -.97, -.295, -.765, -.53, 1.24), ((-.955, 1.255, .085), (1.0, -1.70, .115), (-1.13, 1.26, .09), (.975, 1.265, .095), (-.96, -1.705, .13))))
    for m, rows, posts in PIER:
        for z in rows:
            for x in (-.775, .795):
                for d in (-.052, .052):
                    q = m @ (Vector((x + own.uniform(-.014, .014), 0, z + d + own.uniform(-.010, .010))) * Q)
                    hit, n, _, _ = planks.ray_cast(Vector((q.x, .055, q.z)), Vector((0, -1, 0)), .14)
                    if hit and n.y > .85:
                        jet.lathe([(.0082, 0), (0, .0032)], tuple(hit + Vector((0, .0003, 0))), "iron", 5, (math.degrees(n.z), 0, -math.degrees(n.x)), caps=False, colour="#8a5b45")
        for x, z, rad in posts:
            q = m @ (Vector((x, 0, z)) * Q)
            hit, n, _, _ = planks.ray_cast(Vector((q.x, 1.4, q.z)), Vector((0, -1, 0)), 1.5)
            if hit and x == -.955:                 # boats were tied to this one
                c = Vector((q.x, hit.y - .175, q.z))
                about = []
                for k in range(36):
                    way = Vector((math.cos(math.tau * k / 36), 0, math.sin(math.tau * k / 36)))
                    side_, *_ = planks.ray_cast(c + way * .24, -way, .24)
                    if side_:
                        about.append((side_ + way * .0066).xz)
                about = [about[k] for k in convex_hull_2d(about)]                       # rope goes straight from corner to corner
                about = [q_ for k, q_ in enumerate(about) if (q_ - about[k - 1]).length > .022]
                turn_ = [Vector((q_.x, c.y + .0158 * (j + k / len(about)), q_.y)) for j in range(3) for k, q_ in enumerate(about)]
                turn_ += [turn_[-1] + Vector((.004, -.055, 0)), turn_[-1] + Vector((.002, -.20, .010))]
                jet.tube(turn_, .0078, "soft", seg=4, _smooth=True, colour="#8f8468")
    # The tops of the posts are sawn: the rings of the tree on them, and not its side.
    jet.bm.normal_update()
    tops = [g for g in jet.bm.faces if g.normal.y > .5 and g.calc_center_median().y > .10 and jet.slots[g.material_index] == "hw_pier_poles"]
    b_ = bmesh.new()
    uv_ = b_.loops.layers.uv.new("UVMap")
    for g in tops:
        near_ = [h for h in tops if (h.calc_center_median() - g.calc_center_median()).xz.length < .10]
        mid = sum((h.calc_center_median() * h.calc_area() for h in near_), Vector()) / sum(h.calc_area() for h in near_)
        for l in b_.faces.new([b_.verts.new(v.co) for v in g.verts]).loops:
            l[uv_].uv = .5 + (l.vert.co.x - mid.x) / .24, .5 + (l.vert.co.z - mid.z) / .24
    bmesh.ops.delete(jet.bm, geom=tops, context="FACES")
    bmesh.ops.remove_doubles(b_, verts=b_.verts[:], dist=1e-5)
    jet._take(b_, "hw_wood_end", place(), uv="keep", colour="#77716a")


nailed(jet)
out = lambda *p: tuple(place((.4, 0, 11.9), (0, 68, 0)) @ Vector(p))
r.spot("seat", out(0, -.19, 5.7), (0, 68, 0), name="jetty_end", text="Dangle your feet")
# Toys for the water.
toy = dict(floats=True, home_after=90)
duck = r.part("duck", out(-.55, .0, 3.4), (0, 200, 0), grab=dict(name="Duck", mass=.1, sounds=["duck_0", "duck_1"], lands="soft", **toy))
camp.duck(duck, .95)
boat = r.part("sailboat", out(1.75, -.455, 3.0), (0, 30, 0), grab=dict(name="Sailing boat", mass=.2, sounds=["wood_0"], **toy))
camp.sailboat(boat)
bx, bz = 1.5, 10.0
ball = r.part("ball", (bx, level(bx, bz) - .01, bz), (0, 30, 0), grab=dict(name="Ball", mass=.2, sounds=["ball_0", "ball_1"], **toy))
camp.beach_ball(ball, .15, (0, .15, 0), (31, 0, -17))

# Lanterns between the trees; they swing and they switch.
for i, (x, z) in enumerate([(-2.6, 1.7), (2.4, 2.6), (5.9, 7.95), (-5.4, 11.2), (1.2, 10.6)]):
    y = level(x, z)
    p = r.part("lantern_post", (x, y, z), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4))
    camp.post(p, random.Random(70 + i))
    p.curve([(.30, 2.27, .05), (.30, 2.20, .05), (.292, 2.172, .05), (.274, 2.168, .05), (.264, 2.186, .05)], .004, "iron", seg=5, steps=2)
    l = r.part("lantern", (x + .282, y + 2.174, z + .05), (0, 90 + 40 * i, 0), swing=dict(sounds=["metal_0", "metal_1"], volume=.35, stiffness=26),
               lamp=dict(bulb="hw_lantern_glass", light=dict(colour="#ffb765", power=5, reach=7, at=[0, -.3, 0])))
    if i == 1:
        camp.hurricane(l)
        l.bend(lambda c: c - Vector((0, .352, 0)))  # it was made standing up
    else:
        camp.lantern(l, 1.2)
    r.light((x + .28, y + 1.95, z + .05), "#ffb765", 2.4 if i < 2 else 1.6, 7.5 if i < 2 else 6)  # the first two light the shed too

# What comes in from the sky over the clearing. Without it whatever turns its back to the fire is black from a metre away.
r.light((.6, 5.2, 4.6), "#9dbab6", 1.5, 10, bulb=1.2)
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
# By 8 m a fourteenth of it is fog, by 15 m a quarter, by 22 m nearly half, by 36 m three quarters.
r.air(ambient="#46585a", fog="#4f6361", density=0.034, bounds=((0, 4, 9), (32, 14, 32)))

# On the landing: a little of the wood has got out.
p = r.part("porch_stump", (-1.38, 0, -.52), porch=True, solid=True)
put(p, "wood/block", scale=(1.72, .9, 1.72))
for x, z, s in ((.25, -.04, .10), (.31, -.13, .07), (-.24, .02, .085)):
    mushroom(p, s, (x, 0, z), 0 if s < .08 else 1)
l = r.part("porch_lantern", (-1.38, .36, -.52), (0, 30, 0), porch=True, lamp=dict(bulb="hw_lantern_glass", light=dict(colour="#ffb866", power=1.6, reach=3, at=[0, .13, 0], bulb=.06)))
camp.lantern(l, at=(0, .2695, 0))
g = r.part("porch_fern", (1.40, 0, -.50), porch=True, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.45))
flora.pot(g, (0, 0, 0), .17, .22, "bark")
put(g, "plants/fern_d", (0, .17, 0), scale=1.35, **leafy)
r.spot("bunny", (-4.1, level(-4.1, 6.4) + .01, 6.4), (0, 120, 0))
r.spot("bunny", (2.7, level(2.7, 9.2) + .01, 9.2), (0, -150, 0))


def under(p, c):
    """Whether that place on a part is two fingers deep in the ground, by the net that is drawn."""
    q = place(p.at, p.rot) @ c
    return abs(q.x) < 29 and abs(q.z - 9) < 29 and q.y < level(q.x, q.z) - .02


# What nobody sees: the undersides of stones and the feet of trees, below the ground.
for p in r.parts:
    if p.name.split("_")[0] in ("boulders", "stones", "jetty", "pebbles", "fire", "old", "nurse", "fir", "saplings", "lake", "camp", "notice", "tent"):
        bmesh.ops.delete(p.bm, geom=[f_ for f_ in p.bm.faces if all(under(p, v.co) for v in f_.verts)], context="FACES")
r.save()
