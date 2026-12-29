"""The beach in the group's picture, for Ceri: jump into the picture and you are standing in it.

It is Whisky Bay, at Wilsons Promontory in Victoria, from photographs of the real one: granite the size of cars with
orange lichen above the reach of the salt, one rock balanced on another, wet sand, and scrub down to the edge of it. Seen
from where people land it is laid out as the picture is. Nothing of the game's is here.

A track goes up through the dune behind to a bald rock with the whole bay below it, down over a gully, through the
clearing where the wombat lives, and out again under the tea-trees. Between the two biggest boulders there is room for one.

There is no door. The picture wedged among the rocks leads back; what is on it, Textures/hall_c.jpg, is what the picture
in the hall sees: scripts/room.sh Commons --as-is --look --view -22.1,1.6,0:-10,2.0,0:84
Art/rooms/BigWalk/make_textures.py draws the leaves, the stone and the sand; Art/lib/make_bush.py the ripples."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import furniture as f
from kit import Room, mix, place, rgb, rotation, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

r = Room("BigWalk", seed=1859)
r.rig["doorless"] = True
rng = r.random
TAU = math.tau

r.mat("beach_sand", "#ffffff", tex="sand_big", tile=3.2, gloss=.06, relief=.55, twosided=True)          # twosided: or the kit gives an inside to what nobody can get under
r.mat("bank_sand", "#ffffff", tex="sand_big", tile=3.2, gloss=.06, relief=.55, twosided=True, covers=True)
r.mat("litter", "#ffffff", tex="litter_big", tile=3.0, gloss=.05, relief=.9, twosided=True)
r.mat("wet_sand", "#ffffff", tex="ripple", tile=1.7, gloss=.84, relief=.34, twosided=True)
r.mat("prints", "#ffffff", tex="feet_cut", cutout=.42, gloss=.06, relief=.9, twosided=True)
r.mat("granite", "#ffffff", tex="rock_big", tile=1.6, gloss=.12, relief=.65, twosided=True)
r.mat("granite_crust", "#ffffff", tex="rock_crust_big", gloss=.10, relief=.65, twosided=True)          # the same stone, with orange lichen on it
r.mat("granite_rings", "#ffffff", tex="rock_rings_big", gloss=.10, relief=.65, twosided=True)
r.mat("crust", "#ffffff", tex="crust_cut", cutout=.45, gloss=.05, twosided=True, relief=False)
r.mat("far_scrub", "#ffffff", tex="hill_big", tile=15, gloss=.03, relief=.9, wrap=.3)
r.mat("far_isle", "#000000", gloss=0, glow="#ffffff", power=.8)      # nothing lights them, so they are the colour of the air
r.mat("bush", "#ffffff", tex="heath_cut", cutout=.45, gloss=.16, wrap=.8, sway=.035, twosided=True, relief=False)
r.mat("coast", "#ffffff", tex="under_cut", cutout=.45, gloss=.15, wrap=.8, sway=.030, twosided=True, relief=False)
r.mat("boughs", "#ffffff", tex="trees_cut", cutout=.45, gloss=.18, wrap=.9, sway=.050, twosided=True, relief=False)
r.mat("fallen", "#ffffff", tex="tide_cut", cutout=.42, gloss=.12, twosided=True, relief=False)
r.mat("foam", "#ffffff", tex="swash_cut", cutout=.42, gloss=.25, twosided=True, relief=False)
r.mat("gum_bark", "#ffffff", tex="gumskin", tile=1.5, gloss=.16, relief=.7, twosided=True)
r.mat("old_bark", "#ffffff", tex="bark", tile=1.6, gloss=.12, twosided=True)
r.mat("weathered", "#ffffff", tex="planks", tile=1.3, gloss=.10, relief=1.0)
r.mat("silver", "#ffffff", tex="silver", gloss=.10, relief=.9)
r.mat("wombat_fur", "#ffffff", tex="teddy", tile=.17, gloss=.05, relief=.35, wrap=.7)
r.mat("feather", "#ffffff", gloss=.22, wrap=.4)
r.mat("needle", "#ffffff", gloss=.25, wrap=.7, sway=.03, twosided=True)
r.mat("towelling", "#ffffff", tex="cloth", tile=.3, gloss=.05, wrap=.6, relief=.8)
r.mat("shell", "#ffffff", gloss=.6, wrap=.4)
r.mat("cooler", "#ffffff", gloss=.5)
r.mat("ice", "#ffffff", gloss=.92, glow="#9fc6d6", power=.22)
# The sea has one colour to a material, so it has three: clear over sand, green, and blue. They run into each other.
r.mat("sea_edge", shader="Water", colour="#b7ded2", alpha=.09, props={"_Deep": "#9fd0c2@0.20", "_WaveSize": 2.6, "_WaveHeight": .20, "_WaveSpeed": .5, "_Thin": 1})
r.mat("sea", shader="Water", colour="#66c0b2", alpha=.26, props={"_Deep": "#3a9da3@0.50", "_WaveSize": 4.2, "_WaveHeight": .30, "_WaveSpeed": .5, "_Thin": 1})
r.mat("sea_far", shader="Water", colour="#2d86a0", alpha=.50, props={"_Deep": "#1b6286@0.78", "_WaveSize": 6.5, "_WaveHeight": .34, "_WaveSpeed": .5, "_Thin": 1})
r.mat("pool", shader="Water", colour="#8fc9bd", alpha=.12, props={"_Deep": "#1b4a4c@0.42", "_WaveSize": 1.1, "_WaveHeight": .07, "_WaveSpeed": .3})
r.mat("seabed", "#ffffff", gloss=.05)
r.mat("breaker", "#ffffff", tex="wave", gloss=.80, relief=.8, wrap=.5, twosided=True)
WATER_ = "#8cc4b8"                       # what the picture of a wave is at its two edges
r.mat("sky_coast", shader="Sky", props={"_Top": "#2f6cb0*0.95", "_Middle": "#74addb*1.0", "_Low": "#dfe8ea*1.05", "_Curve": 1.2, "_BakeBoost": .62,
                                        "_Clouds": "#ffffff*1.0@0.40", "_CloudScale": 1.5, "_CloudSpeed": .006})
r.mat("hall_view", shader="Painting", tex="hall", glow="#ffffff", power=.5, gloss=.35)

# -- the lie of the land ---------------------------------------------------------------------------------
SEA = -.62
TOP = (10.9, -11.6)                     # the lookout
TRACK = [(5.2, -1.4), (6.2, -4.2), (8.2, -7.0), (10.2, -9.2), (10.9, -11.6), (8.8, -14.0), (5.4, -15.3), (1.4, -15.2), (-3.0, -14.4), (-7.0, -11.6), (-8.9, -7.6), (-7.2, -4.0), (-5.2, -1.2)]
walk = [Vector((q.x, 0, q.z)) for q in through([(x, 0, z) for x, z in TRACK], 0, 6)[0]]
GLADE, CAMP, NOOK = (-5.6, -11.9), (8.4, .9), (-8.95, 8.15)


def ease(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def shore(x):
    """Where the water stops, at each x. The bay goes away to the right, to the foot of the hill."""
    return 11.6 + .55 * math.sin(x * .33) + .25 * math.sin(x * .9 + 1) + .016 * max(0, x - 5) ** 2


def coast(x):
    """The same, and on round both headlands."""
    if x > 20:
        return shore(20) + (x - 20) * 2.2 + 2.4 * math.sin((x - 20) * .36)
    if x < -14:
        return shore(-14) + 9 * math.exp(-((x + 33) / 8) ** 2) + 1.2 * math.sin(x * .7) - .5 * max(0, -46 - x)
    return shore(x)


def off_track(x, z):
    q = Vector((x, 0, z))
    best = 99
    for a, b in zip(walk, walk[1:]):
        d = b - a
        t = max(0, min(1, (q - a).dot(d) / d.length_squared))
        best = min(best, (a + d * t - q).length)
    return best


def hump(x, z, at, wide, deep):
    return math.exp(-((x - at[0]) / wide) ** 2 - ((z - at[1]) / deep) ** 2)


def level(x, z, near=None):
    d = shore(x) - z
    y = SEA + .056 * d - .012 * max(0, d - 9)
    y -= .48 * ease((1.62 - math.hypot(x - NOOK[0], z - NOOK[1])) / .5)               # room for the pool
    inland = ease((d - 12) / 9)
    y += 1.75 * inland + .035 * noise.noise(Vector((x * .8, z * .8, 3)))
    if inland > 0:
        near = off_track(x, z) if near is None else near
        away = ease((near - .7) / 1.6)
        y += inland * ((.16 + .26 * ease((near - .5) / 1.8)) * noise.noise(Vector((x * .22, z * .22, 9))) + away * (.26 + .22 * noise.noise(Vector((x * .6, z * .6, 5)))))
        y += (.62 + .3 * noise.noise(Vector((x * .35, 4, 1)))) * math.exp(-((d - 15.4) / 1.5) ** 2) * away * ease((abs(x) - 1.2) / 1.6 + .55)     # the dune
        y += 2.55 * hump(x, z, TOP, 3.9, 3.5)
        y += .56 * math.exp(-((math.hypot(x - TOP[0], z - TOP[1]) - 2.55) / 1.15) ** 2)      # and blown up against the foot of it, or it takes a jump to get on
        y -= .72 * hump(x, z, (.6, -15.1), 2.1, 2.2)                               # a gully, for the boardwalk to cross
        y -= .30 * hump(x, z, GLADE, 2.6, 2.2)
    # Level, and just over the foot of the frame; and level for three metres in front of it, because people come out running.
    return lerp(y, .163, ease((2.9 - abs(x)) / .8) * ease((z + 2.45) / .8) * ease((3.9 - z) / 1.3))


def spur(x, z):
    """1 along the back of each spur that comes down off the hill, -1 in the gullies between."""
    a, q = math.atan2(x - 66, z - 30), math.hypot(x - 66, z - 30)
    return max(-1, min(1, 1.9 * noise.noise(Vector((a * 2.6, q * .016, 5))))) * ease((q - 6) / 22)


def far(x, z):
    """Everywhere that nobody can go: a ridge behind, the hill at the end of the bay, a low headland on the left."""
    e = max(-17.2 - z, x - 20.5, -17.5 - x, 0)
    base = level(max(-17.5, min(20.5, x)), max(-17.2, min(12, z)), 9) - .34
    p = Vector((x, z, 0))
    rise = 17 * (1 - math.exp(-e / 34)) + 23 * hump(x, z, (60, 34), 23, 30) + 6 * hump(x, z, (34, 4), 9, 17) + 7.5 * hump(x, z, (-37, -6), 12, 19)
    rise *= ease((e + .3) / 5)                    # it has to begin under the sand
    if x > 20:                                    # and the hill runs down to the sea, as the ends of land do
        rise *= lerp(1, lerp(.20, 1, ease((coast(x) - z) / 2.42 / 34)), ease((x - 20) / 6))
    folds = 1 - 2 * abs(noise.noise(p * .055 + Vector((3, 1, 0)))) + .5 * (1 - 2 * abs(noise.noise(p * .12)))
    folds += .42 * spur(x, z) * ease((x - 24) / 10)
    rise *= .80 + lerp(.26, .17, ease((x - 22) / 8)) * folds
    rise /= (1 + (max(0, rise) / 27) ** 3) ** (1 / 3)                # old hills, and round on top
    y = base + rise + (.8 * noise.noise(p * .28) + .35 * noise.noise(p * .7)) * ease(e / 7)
    inland = (coast(x) - z) / (2.3 if x > 20 else 1.2)
    return lerp(SEA - 1.4, y, ease((inland + 1.2) / 7))


SAND, PATH, WET, LITTER, DEEP = "#eedfc0", "#dac7a2", "#94794f", "#b59d76", "#a9dcc8"
DAMP = .61                              # how light the picture of wet sand is


def tide(x):
    """How far up the last wave got: in scallops, as they do."""
    return 2.7 + .42 * noise.noise(Vector((x * .30, 8, 0))) + .30 * abs(math.sin(x * .62 + 1.5 * noise.noise(Vector((x * .2, 1, 0)))))


def under_trees(q):
    """1 where the leaves lie as they fell, 0 on the beach and where feet go."""
    return ease((shore(q.x) - q.z - 13) / 5) * ease((off_track(q.x, q.z) - .55 + .45 * noise.noise(q * 1.3)) / .8)


def bed_colour(q):
    d = (q.z - coast(q.x)) / (2.0 if q.x > 20 else 1)
    c = mix("#c6c6a0", DEEP, ease(d / 3))
    for upto, tone in ((8, "#5fb8b2"), (17, "#2f93a4"), (32, "#1f7092"), (60, "#1d5a80"), (100, "#2c668a")):
        c = mix(c, tone, ease(d / upto))
    weed = ease((noise.noise(Vector((q.x * .16, q.z * .30, 5))) + .5 * noise.noise(Vector((q.x * .5, q.z * .8, 5))) - .16) / .22) * ease((d - 4) / 5) * (1 - ease((d - 26) / 20))
    return mix(c, "#1b4c50", weed * .62)


def sand_colour(q):
    d = shore(q.x) - q.z
    t = tide(q.x)
    c = mix(mix(WET, "#cdbb92", ease(-d / 2)), SAND, .34 * ease((d - t + .25) / .5) + .66 * ease((d - t - .3 + .6 * noise.noise(q * .5)) / 2.2))
    if d < 0:
        c = mix(c, DEEP, ease(-d / 5))
        c = mix(c, [min(1, k / DAMP) for k in bed_colour(q)], ease((-d - 3.5) / 5))                    # and goes over into the sea's own floor
    c = mix(c, "#cfae7a", .38 * ease(.5 + 1.5 * noise.noise(Vector((q.x * .33, q.z * .5, 21)))) * ease((d - 3.5) / 2))               # not all of it has dried
    inland = ease((d - 13) / 5)
    if inland > 0:
        c = mix(c, mix(PATH, LITTER, under_trees(q)), inland)
    return mix(c, "#ffffff", .04 + .07 * noise.noise(q * .7))


X0, X1 = -20, 24
ground = r.part("beach", solid=True, lm=.8)


def strip(a, b, nv, mat):
    def at(u, v):
        x = X0 + (X1 - X0) * u
        z = shore(x) - (a(x) + (b(x) - a(x)) * v)
        # Inland its squares are pushed about, so that where the leaves give out is no straight line.
        k = .30 * ease((shore(x) - z - 13) / 2) * ease(min(x - X0, X1 - x) / 1.5) * ease((36 - shore(x) + z) / 1.5)
        x, z = x + k * noise.noise(Vector((x * 1.9, z * 1.9, 50))), z + k * noise.noise(Vector((x * 1.9, z * 1.9, 70)))
        return x, level(x, z), z
    # v goes inland, so u has to go the other way for it to face up
    ground.sheet(lambda u, v: at(1 - u, v), 74, nv, mat, colour=sand_colour)


TIDE = 2.7
strip(lambda x: -9, tide, 11, "wet_sand")
strip(tide, lambda x: 36, 51, "beach_sand")
# Off the track one walks on leaves. The two pictures are of one tone where they meet, so that only leaves are cut there.
_slot = ground._slot("litter")
sandy = lambda g: ground.slots[g.material_index] == "beach_sand" and min(v.co.z for v in g.verts) < -1
_deep = {g for g in ground.bm.faces if sandy(g) and min(under_trees(v.co) for v in g.verts) > .80}
gives_out = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in ground.bm.edges if len({g in _deep for g in e.link_faces}) == 2]
# The squares that the edge of them goes through are cut small, and then along it.
some = [g for g in ground.bm.faces if sandy(g) and min(under_trees(v.co) for v in g.verts) < .97 and max(under_trees(v.co) for v in g.verts) > .60 and off_track(*g.calc_center_median().xz) < 1.7]


def leafy(q):
    d = under_trees(q) - .80 + .42 * noise.noise(q * 1.7) + .30 * noise.noise(q * 4.1)
    return d if abs(d) > .01 else .01


some = [g for g in some if min(leafy(v.co) for v in g.verts) < .08 and max(leafy(v.co) for v in g.verts) > -.08]
bmesh.ops.subdivide_edges(ground.bm, edges=list({e for g in some for e in g.edges}), cuts=2, use_grid_fill=True)


lie, cut_ = {v: leafy(v.co) for v in ground.bm.verts if v.co.z < -.5}, []
for e in [e for e in ground.bm.edges if all(v in lie for v in e.verts) and all(sandy(g) for g in e.link_faces)]:
    a, b = e.verts
    if lie[a] * lie[b] < 0:
        cut_.append(bmesh.utils.edge_split(e, a, max(.12, min(.88, lie[a] / (lie[a] - lie[b]))))[1])
        lie[cut_[-1]] = 0
edge_of_leaves = [v.co.copy() for v in cut_]
bmesh.ops.connect_verts(ground.bm, verts=cut_)
bmesh.ops.triangulate(ground.bm, faces=[g for g in ground.bm.faces if len(g.verts) > 4])
for g in ground.bm.faces:
    if sandy(g) and all(v in lie for v in g.verts):
        leaves_ = sum(lie[v] for v in g.verts) > 0
        g.material_index = _slot if leaves_ else g.material_index
        for l in g.loops:
            l[ground.uv].uv = l.vert.co.x / (3.0 if leaves_ else 3.2), l.vert.co.z / (3.0 if leaves_ else 3.2)
            l[ground.col] = (*rgb(mix("#ffffff", "#c9b89c", ease(.45 + 1.3 * noise.noise(l.vert.co * .45))) if leaves_ else sand_colour(l.vert.co)), 0)
print("[kit] sand", len(ground.bm.faces), "cut", len(cut_))
earth = BVHTree.FromBMesh(ground.bm)


def on(x, z):
    """The height of the sand as it is drawn, which is not quite level()."""
    hit = earth.ray_cast(Vector((x, 30, z)), Vector((0, -1, 0)))[0]
    return hit.y if hit else level(x, z)


# -- sea and sky ------------------------------------------------------------------------------------------------
r.sky(125, "sky_coast", .62, (0, -8, 12), segments=28)
ROUND = 123.6


def breaking(x, k, d):
    """Where the k-th line of breakers stands, that far from the shore."""
    return shore(max(-46, min(x, 20))) - d + .9 * noise.noise(Vector((x * .16, k, 6)))


WAVES = ((-6.2, .30, 8), (-11.5, .46, 9.4), (-18.5, .62, 11))
rim_of = lambda x: 12 + math.sqrt(max(0, ROUND ** 2 - x * x))
off_shore = lambda d: lambda x: shore(max(-46, min(x, 20))) + d
# Each film of it is thin where it begins, over the one before, so that the green comes over the sand and the blue over the green by degrees.
FILMS = (("sea_edge", ((-3.2, 1), (4, 1), (9, 0))), ("sea", ((2.5, 0), (5.5, .45), (9, 1), (17, 1), (24, .6), (31, 0))), ("sea_far", ((11, 0), (17, .42), (24, .78), (31, 1), (48, 1), (72, 1), (None, 1))))
water = r.part("water", (0, SEA, 12), water=dict(deep=1.2, volume=.5, size=[60, .12, 116]), loose=True)
for mat_, stops in FILMS:
    thin_ = {}

    def film(u, v, stops=stops):
        x = -ROUND * .9995 * (1 - 2 * u) * (.45 + .55 * abs(1 - 2 * u))
        far_ = rim_of(x)
        d, much = stops[round(v * (len(stops) - 1))]
        z = (far_ if d is None else min(off_shore(d)(x), far_ - .02 * (len(stops) - round(v * (len(stops) - 1))))) - 12
        thin_[tuple(Vector((x, 0, z)))] = much
        return x, 0, z
    water.sheet(film, 48, len(stops) - 1, mat_, uv_scale=(1, 1), colour="#ffffff", sway=lambda q: thin_[tuple(q)])


def bed(u, v):
    x = 120 * (2 * u - 1) * (.35 + .65 * abs(2 * u - 1))
    far_ = 12 + math.sqrt(max(0, ROUND ** 2 - x * x))
    # Only just under the sand: further in it would lie in the dark, and that shows as a band along the shore.
    near_ = min(coast(x) + lerp(7.6, 8.75, ease(min(x + 16, 22 - x) / 2)), far_)
    z = near_ + (far_ - near_) * v ** 1.7
    return x, SEA - .53 - .24 * ease((z - near_) / 3.4), z


r.part("seabed", lm=.12).sheet(bed, 44, 12, "seabed", colour=bed_colour)


def ribbon(p, d0, d1, x0, x1, n, lift, mat="foam", rep=5.6, wander=0.0, seed=0):
    """Foam that follows the shore. The picture's foot is the edge that got furthest up the beach."""
    def at(u, v):
        x = x0 + (x1 - x0) * (1 - u)
        w = wander * noise.noise(Vector((x * .35, seed, 2)))
        d = d0 + (d1 - d0) * (1 - v) + w
        z = shore(x) - d
        return x, max(level(x, z, 9), SEA) + lift, z
    p.sheet(at, n, 4, mat, uv_scale=((x1 - x0) / rep, .492), uv_at=(seed * .137, .504))


for k, (a, b, lift, period) in enumerate(((-2.0, 1.15, .016, 7.5), (-4.9, -1.5, .030, 9.5))):
    ribbon(r.part("swash", (0, 0, 0), loose=True, idle=dict(bob=[0, .012, -.42], period=period, offset=.31 * k)), a, b, -14, 23, 104, lift, wander=.9, seed=k * 7)
# Waves that are about to be that: water that stands up out of the sea, dark at its foot and clear at the lip, and where it is
# too high for the depth, a lip that has gone over and what is tumbling down before it. The picture is as make_textures.py says.
BODY = ((-1.75, -.16, 0), (-1.25, -.06, 0), (-.86, .10, .02), (-.56, .33, .17), (-.36, .66, .03), (-.20, .92, -.20), (.12, 1.0, -.14), (.55, .84, 0), (1.10, .58, 0), (1.80, .30, 0), (2.60, .08, 0), (3.50, -.13, 0))
ALONG = [36 - 2.1 * k for k in range(8)] + [19.6 - .55 * k for k in range(52)] + [-9.4 - 2.3 * k for k in range(10)]
ALONG = ALONG[::-1]
HEAPS = ((.30, .93), (.02, 1.10), (-.34, 1.08), (-.66, .80), (-.92, .50), (-1.20, .25), (-1.60, .08), (-2.15, .03))


def bed_at(x, z):
    """The colour of whatever is on the bottom there."""
    q = Vector((x, 0, z))
    return bed_colour(q) if z - shore(x) > 8.5 or not -14 < x < 23 else tuple(k * DAMP for k in sand_colour(q))


def skin(p, rows, uvs, mat, tints):
    """Rows of points from the beach outwards, each along the shore, with a place in the picture and a colour for each."""
    b, table = bmesh.new(), {}
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in row] for row in rows]
    for i in range(len(rows) - 1):
        for j in range(len(rows[0]) - 1):
            at = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            g = b.faces.new([made[a][c] for a, c in at])
            for l, (a, c) in zip(g.loops, at):
                l[uv].uv = uvs[a][c]
                table[tuple(l.vert.co)] = tints[a][c]
    p._take(b, mat, Matrix(), uv="keep", colour=lambda q: table[tuple(q)], soft_to=89)


for k, (d, high, period) in enumerate(WAVES):
    p = r.part("wave", (0, 0, 0), loose=True, idle=dict(bob=[0, .09, -.75], period=period, offset=.37 * k))

    def swell(x):
        """How high it is there, and how much of it has broken."""
        rel = .62 + .75 * noise.noise(Vector((x * .11, k * 4.1, 1)))
        fade = ease((x + 30) / 8) * ease((36 - x) / 8)
        return high * max(.12, rel) * fade + .02, ease((rel - (.34, .50, .58)[k]) / .26) * ease((fade - .2) / .3)
    along = ALONG[::1 if k == 0 else 2]                        # the further ones in longer steps
    rows, uvs, tints = [], [], []
    for j, (out, up, curl) in enumerate(BODY):
        line = []
        for x in along:
            h, broken = swell(x)
            wide = .75 + .62 * h
            z = breaking(x, k, d) + (out - curl * broken) * wide
            y = up * h if up > 0 else up * (1 + h)
            y -= .05 * ease((x - 30) / 5)
            line.append(Vector((x, SEA + y + (.030 * noise.noise(Vector((x * .9, j * .5, k * 9))) if 2 < j < 10 else 0), z)))
        rows.append(line)
        uvs.append([(x / 8 + k * .37, j / 11) for x in along])
        in_ = ease(min(j - .6, 10.4 - j) / 1.6)                 # at both its edges it is the colour of the sea there, and lies under it
        tints.append([mix([min(1, a / b_) for a, b_ in zip(bed_at(q.x, q.z), rgb(WATER_))], ("#ffffff", "#eefafc", "#ddf2f8")[k], max(in_, ease((q.x - 14) / 3))) for q in line])
    skin(p, rows, uvs, "breaker", tints)
    runs = [[]]
    for x in along:
        runs[-1].append(x) if swell(x)[1] > .04 else runs.append([])
    for run in runs:
        if len(run) < 4:
            continue
        # Twice as close as the water under it, because it is all lumps.
        fine_ = [lerp(a, b_, s / 2) for a, b_ in zip(run, run[1:]) for s in range(2)] + [run[-1]]
        rows, uvs, tints = [], [], []
        for j, (out, up) in enumerate(HEAPS):
            line, tone = [], []
            for i, x in enumerate(fine_):
                h, broken = swell(x)
                wide = .75 + .62 * h
                some = broken ** .5 * ease(min(i, len(fine_) - 1 - i) / 3 + .08)
                lump = noise.noise(Vector((x * 1.9, j * .75, k * 7 + 3))) + .6 * noise.noise(Vector((x * 4.3, j * 1.6, k * 7 + 5)))
                top = min(1.0, .35 + j * .3, .25 + (7 - j) * .22)
                at_ = lerp(-.12, out, some) + .10 * lump * top
                line.append(Vector((x, SEA + .035 + h * (lerp(.99, up, some) if j < 6 else up) + .20 * h * lump * top * some, breaking(x, k, d) + at_ * wide)))
                tone.append(mix("#cfe3e2", "#ffffff", ease(.55 + 1.1 * lump + .25 * (3 - j) / 3)))
            rows.append(line)
            uvs.append([(x / 5.5 + k * .37, .494 - .482 * j / 7) for x in fine_])
            tints.append(tone)
        skin(p, rows[::-1], uvs[::-1], "foam", tints[::-1])

# -- what is out there --------------------------------------------------------------------------------------------
AIR = "#b9c9cf"


def scrub_colour(q):
    """The picture is green already; this is what the ground and the air do to it."""
    c = mix("#b5b592", "#8b9b76", ease(.5 + 1.1 * noise.noise(q * .06)))
    c = mix(c, "#c2b281", max(0, noise.noise(q * .15 + Vector((7, 0, 0)))) * .7)
    fold = noise.noise(Vector((q.x, q.z, 0)) * .055 + Vector((3, 1, 0)))
    if q.x > 24:
        c = mix(mix(c, "#6d8566", .62 * ease(-spur(q.x, q.z) * 1.6)), "#c6bd8b", .40 * ease(spur(q.x, q.z) * 1.5 - .4))
    c = mix(c, "#73896a", ease((abs(fold) - .20) / .2) * .6)                                          # the damp of the gullies
    low = (coast(q.x) - q.z) / (2.3 if q.x > 20 else 1.2)
    c = mix("#e6cba4", c, ease((low - 2.6 + 1.5 * noise.noise(q * .4)) / 1.6))                         # bare rock at the foot
    return mix(c, "#cfdfec", min(.32, max(0, math.hypot(q.x, q.z) - 22) * .0045))        # the fog does the rest


MID = (1.5, -2)


def around(u, v):
    a = math.radians(24 + 76 * u / .5 if u < .5 else 100 + 222 * (u - .5) / .5)          # finer where the beach looks at it
    s, c = math.sin(a), math.cos(a)
    in_ = min((20.5 - MID[0]) / s if s > .01 else 99, (17.5 + MID[0]) / -s if s < -.01 else 99, (17.2 + MID[1]) / -c if c < -.01 else 99)
    b = (MID[0] * s + (MID[1] - 12) * c)
    out = -b + math.sqrt(b * b + 104 ** 2 - MID[0] ** 2 - (MID[1] - 12) ** 2)
    q = in_ + (out - in_) * v ** 1.9
    x, z = MID[0] + s * q, MID[1] + c * q
    return x, far(x, z), z


away = r.part("hills", lm=.35)
away.sheet(around, 132, 20, "far_scrub", colour=scrub_colour, uv_all=lambda q: (q.x, q.z))


def isle(cx, cz, wide, high, seed):
    def at(u, v):
        x, z = (u - .5) * 2, (v - .5) * 2
        q = max(0, 1 - x * x - z * z)
        y = high * q ** .6 * (.72 + .5 * noise.noise(Vector((x * 1.6 + seed, z, 0))) + .22 * noise.noise(Vector((x * 5 + seed, z * 3, 2)))) if q else -.5
        return cx + x * wide, SEA + y - .1, cz + z * wide * .4
    away.sheet(lambda u, v: at(u, v * .62), 30, 4, "far_isle", colour=lambda q: mix(mix("#8f8778", mix("#6f8468", "#8d9673", .5 + noise.noise(q * .5)), ease((q.y - SEA - .55 + .5 * noise.noise(q * .9)) / .5)), "#a9c2d2", .34), soft_to=80)


for a in ((15, 91, 9, 4.6, 1), (3, 98, 10, 2.5, 5), (-20, 93, 16, 3.9, 9)):
    isle(*a)

# -- granite ---------------------------------------------------------------------------------------------------------
PALE, BUFF, GREY, RUST = "#fff0d8", "#d9cbb4", "#c3bdb1", "#d3ab82"
_balls = {}


def ball_of(n):
    """Points all round, evenly, and the triangles between: twenty for every square of n."""
    if n not in _balls:
        g = (1 + 5 ** .5) / 2
        c = [Vector(q).normalized() for q in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
        faces = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))
        points, number, tris = [], {}, []

        def corner(q):
            q = q.normalized()
            key = (round(q.x, 5), round(q.y, 5), round(q.z, 5))
            if key not in number:
                number[key] = len(points)
                points.append(q)
            return number[key]
        for a, b, d in faces:
            A, B, D = c[a], c[b], c[d]
            row = [[corner(A * (n - i - j) + B * i + D * j) for j in range(n + 1 - i)] for i in range(n + 1)]
            for i in range(n):
                for j in range(n - i):
                    tris.append((row[i][j], row[i + 1][j], row[i][j + 1]))
                    if j < n - i - 1:
                        tris.append((row[i + 1][j], row[i + 1][j + 1], row[i][j + 1]))
        _balls[n] = points, tris
    return _balls[n]


UPWARD = Vector((0, 1, 0))
# In the pictures: the box that has the lichen in it, and which point of that goes where it is wanted. The crust goes right round instead.
PLACES = dict(granite_crust=None, granite_rings=((.11, .89, .07, .51), .5, .29))
EYES = ((-13, 1.6, 12), (-8, 1.6, 17), (4, 1.6, 20), (17, 1.6, 21), (19, 1.6, 12), (13, 6, -12), (-3, 1.6, -3), (10.6, 6.9, -11.8), (-7.2, 3.6, -11.2), (-9, 3.5, -7.6), (-7, 2.9, -4), (-9, 1.6, 4))          # from about where people get to


class Tor:
    """Granite cracks into blocks and the weather takes the corners off, so it is that: some flat sides, meeting in a round."""
    all = []

    def __init__(self, x, z, size, squash=(1, 1, 1), yaw=0, sink=.2, tip=(0, 0), fine=8, line=.80, y=None, cut=None, soft=10, flat=.76, keep=True, stand=.8, scour=None):
        """stand: how nearly it comes straight down to the sand from where it is widest, as what is half buried does.
        scour: the side, as an angle, where the water has dug under it."""
        own = __import__("random").Random(hash((round(x, 2), round(z, 2), size)))
        self.soft, self.line, self.fine, self.size, self.stand, self.scour = soft, line, fine, size, stand, None if scour is None else scour - yaw
        self.sides = []
        for k in range(12):
            up = 1 - 2 * (k + .5) / 12
            a, q = k * 2.39996 + own.uniform(-.40, .40), math.sqrt(max(0, 1 - up * up))
            self.sides.append((Vector((math.sin(a) * q, up + own.uniform(-.22, .22), math.cos(a) * q)).normalized(), own.uniform(flat, 1.02)))
        if cut:                                   # where it has split clean
            self.sides.append((Vector(cut[:3]).normalized(), cut[3]))
        self.off = Vector((own.uniform(0, 60), own.uniform(0, 60), own.uniform(0, 60)))
        # Sheets of it have come away, as they do off an onion, and each has left a step.
        self.steps = [(Vector((own.uniform(-1, 1), own.uniform(-.2, 1), own.uniform(-1, 1))).normalized(), own.uniform(.15, .55), own.uniform(.018, .034)) for _ in range(2 if fine > 6 else 0)]
        self.turn = (rotation((tip[0], yaw, tip[1])) @ Matrix.Diagonal((squash[0] * size, squash[1] * size, squash[2] * size, 1))).to_3x3()
        self.back = self.turn.inverted()
        self.split = (self.turn @ Vector(cut[:3])).normalized() if cut else None
        low = min((self.turn @ (n * self.reach(n))).y for n in ball_of(5)[0])
        high = max((self.turn @ (n * self.reach(n))).y for n in ball_of(5)[0])
        self.ground = on(x, z) if y is None else y
        self.at = Vector((x, self.ground - low - sink * (high - low), z))
        self.top = self.at.y + high
        if keep:
            Tor.all.append(self)

    def reach(self, n):
        s = sum((max(0, n.dot(m)) / d) ** self.soft for m, d in self.sides) ** (-1 / self.soft)
        if n.y < 0 and self.stand:
            down = min(1 / math.sqrt(max(.05, 1 - n.y * n.y)), .96 / -n.y)
            if self.scour is not None:
                down = lerp(down, 1, ease(.5 + .8 * (n.x * math.sin(math.radians(self.scour)) + n.z * math.cos(math.radians(self.scour)))))
            s *= lerp(1, down, self.stand)
        for way, where, deep in self.steps:
            s *= 1 - deep * ease((n.dot(way) - where + .10 * noise.noise(n * 2.2 + self.off)) / .11)
        return s * (1 + .050 * noise.noise(n * 1.5 + self.off) + .020 * noise.noise(n * 4.5 + self.off))

    def point(self, n):
        return self.at + self.turn @ (n * self.reach(n))

    def facing(self, n):
        a = n.orthogonal().normalized()
        b = n.cross(a)
        o = self.point(n)
        m = (self.point((n + a * .03).normalized()) - o).cross(self.point((n + b * .03).normalized()) - o)
        return m.normalized() if m.dot(o - self.at) > 0 else -m.normalized()

    def holds(self, q, slack=.97):
        d = self.back @ (q - self.at)
        return d.length < 1e-6 or d.length < 1.3 and d.length < self.reach(d.normalized()) * slack

    def line_at(self, q):
        return self.ground + self.line + .22 * noise.noise(Vector((q.x * .5, 3, q.z * .5)) + self.off) - .10

    def paint(self, q):
        """Pale where the sea scrubs it, greyer above with a little rust in it, darker down the lines the rain takes. What is orange
        is in the pictures."""
        off = self.off
        up = ease((q.y - self.line_at(q) - .10) / .5)
        old = mix(GREY, RUST, .75 * ease((noise.noise(q * .8 + off) + .5 * noise.noise(q * 2.1 + off) - .02) / .5))
        c = mix(mix(PALE, BUFF, ease(.4 + noise.noise(q * .9 + off))), old, up)
        run = ease((noise.noise(Vector((q.x * 2.4, q.y * .25, q.z * 2.4)) + off) - .20) / .25)
        c = mix(c, "#6a5f52", run * .55 * ease((q.y - self.ground - .2) / .5))
        return mix("#8d7f68", c, ease((q.y - self.ground + .02 + .10 * noise.noise(q * 2)) / .22))                    # damp, where it goes into the sand

    def colonies(self, points, at, kept):
        """Where the lichen is: for some of the faces a picture of the same stone with lichen on it, and where in the picture each of their
        corners falls. A picture is laid on flat, over every face that its lichen comes to, so that no colony ends at an edge."""
        own = __import__("random").Random(hash((round(self.at.x, 2), round(self.at.z, 2), self.size, 7)))
        out, taken = {}, set()
        if self.line > 5 or self.size < .4:
            return out
        centre = {t: (at[t[0]] + at[t[1]] + at[t[2]]) / 3 for t in kept}
        way = {t: (self.facing(points[t[0]]) + self.facing(points[t[1]]) + self.facing(points[t[2]])).normalized() for t in kept}

        def lay(kind, n, turn, long):
            c, m = self.point(n), self.facing(n)
            up = UPWARD - m * m.y if abs(m.y) < .93 else Vector((0, 0, 1)) - m * m.z
            up = Matrix.Rotation(turn, 3, m) @ up.normalized()
            side = up.cross(m) * own.choice((-1, 1))
            (u0, u1, v0, v1), cu, cv = PLACES[kind]
            where = lambda q: (cu + (q - c).dot(side) / long, cv + (q - c).dot(up) / long)
            mine = {}
            for t in kept:
                if (centre[t] - c).length > long * 1.3 or way[t].dot(m) < -.1:
                    continue
                uv = [where(at[i]) for i in t]
                us, vs = [q[0] for q in uv], [q[1] for q in uv]
                if max(us) < u0 or min(us) > u1 or max(vs) < v0 or min(vs) > v1:
                    continue
                if t in taken or way[t].dot(m) < .24 or max(us) > u0 + 1 or min(us) < u1 - 1 or max(vs) > v0 + 1 or min(vs) < v1 - 1:
                    return False
                mine[t] = uv
            if not mine:
                return False
            hue = own.random() ** 1.5
            for t, uv in mine.items():
                out[t] = kind, uv, [hue * ease(min(u - u0, u1 - u, v - v0, v1 - v) / .16) for u, v in uv]
            taken.update(mine)
            return True

        # A band above the reach of the salt, right round and up over the shoulder: one picture, that meets itself at its ends.
        likes, start, hue = own.uniform(0, TAU), own.random(), own.random() ** 1.5
        big = min(2.1, 1.15 * self.size ** .75)
        waist = [math.hypot(q.x - self.at.x, q.z - self.at.z) for q in at if abs(q.y - self.at.y) < .3 * self.size]
        waist = .95 * self.size if self.split else sum(waist) / len(waist)
        edge = sum((at[t[0]] - at[t[1]]).length for t in kept) / len(kept)
        one = max(1.9, 5 * edge)                                  # how much rock a picture covers: a face is never as long as its bare margins
        many = max(1, round(TAU * waist / one))
        # How far it is up over the stone from the lichen's line, that way round: walked, and written down.
        ROUND_, UP_, LOW_, STEP_ = 40, 26, -1.05, 2.6 / 26
        climb = []
        for i in range(ROUND_):
            a, far_, line_, was = TAU * i / ROUND_, [0], None, None
            for j in range(UP_ + 1):
                f_ = LOW_ + STEP_ * j
                q = self.point((self.back @ Vector((math.sin(a) * math.cos(f_), math.sin(f_), math.cos(a) * math.cos(f_)))).normalized())
                if was is not None:
                    far_.append(far_[-1] + (q - was).length)
                    a_, b_ = was.y - self.line_at(was), q.y - self.line_at(q)
                    if line_ is None and b_ > 0:
                        line_ = lerp(far_[-2], far_[-1], max(0, -a_ / (b_ - a_)) if b_ > a_ else 0)
                was = q
            climb.append([s - (line_ if line_ is not None else far_[-1]) for s in far_])

        def laid(q):
            d = q - self.at
            a, f_ = math.atan2(d.x, d.z), math.atan2(d.y, math.hypot(d.x, d.z))
            i, j = a / TAU * ROUND_ % ROUND_, max(0, min(UP_ - .001, (f_ - LOW_) / STEP_))
            i0, j0 = int(i) % ROUND_, int(j)
            s = lerp(*(lerp(climb[k][j0], climb[k][j0 + 1], j - j0) for k in (i0, (i0 + 1) % ROUND_)), i - int(i))
            return a, max(0, min(1, .13 + s / one - .09 * (1 - math.cos(a - likes)) + .9 * ease((f_ - 1.02) / .38)))
        for t in kept:
            spun, vs = zip(*(laid(at[i]) for i in t))
            spun = [a - TAU * round((a - spun[0]) / TAU) for a in spun]
            if self.split and way[t].dot(self.split) > .72:        # where it broke there has been no time for any
                continue
            if max(vs) < .10 or min(vs) > .90 or max(spun) - min(spun) > 1.2:
                continue
            out[t] = "granite_crust", [(start + a * many / TAU, v) for a, v in zip(spun, vs)], [hue * ease(min(v, 1 - v) / .16) for v in vs]
            taken.add(t)
        for _ in range(round(12 * self.size)):
            n = self.around(own.uniform(0, TAU), own.uniform(.05, .97))
            c = self.point(n)
            if c.y > self.line_at(c) + .15:
                any(lay("granite_rings", n, own.uniform(0, TAU), big * s * own.uniform(.8, 1)) for s in (.9, .6, .42))
        return out

    def around(self, a, up):
        q = math.sqrt(1 - up * up)
        return (self.back @ (Vector((math.sin(a) * q, up, math.cos(a) * q)) * self.size)).normalized()

    def cover(self, p, points, at, kept):
        """Its skin, out of three pictures of the one stone."""
        face = {tuple(round(k, 4) for k in at[i]): self.facing(points[i]) for i in {i for t in kept for i in t}}
        grown = self.colonies(points, at, kept)
        # The ball is wound one way or the other, and the turn can mirror it: one face tells for all.
        a, b_, c = (at[i] for i in kept[0])
        if (b_ - a).cross(c - a).dot((a + b_ + c) / 3 - self.at) < 0:
            kept = {t: (t[0], t[2], t[1]) for t in kept}
        else:
            kept = {t: t for t in kept}
        for kind in ("granite", *PLACES):
            some = [t for t in kept if grown.get(t, ("granite",))[0] == kind]
            if not some:
                continue
            b, made = bmesh.new(), {}
            uvs = b.loops.layers.uv.new("UV")
            hue = {}
            for t in some:
                for i in t:
                    if i not in made:
                        made[i] = b.verts.new(at[i])
                g = b.faces.new([made[i] for i in kept[t]])
                if kind != "granite":
                    _, uv, warm = grown[t]
                    for l, i in zip(g.loops, kept[t]):
                        l[uvs].uv = uv[t.index(i)]
                        hue[tuple(round(k, 4) for k in at[i])] = warm[t.index(i)]

            def tone(q):
                """Some colonies are yellower than others."""
                w, c = hue.get(tuple(round(k, 4) for k in q), 0), rgb(self.paint(q))
                return (c[0] * (1 - .05 * w), c[1], c[2] * (1 - .08 * w))
            p._take(b, kind, Matrix(), uv="box" if kind == "granite" else "keep", colour=tone, soft_to=80,
                    normal=lambda q: face.get(tuple(round(k, 4) for k in q), UPWARD))

    def draw(self, p):
        points, tris = ball_of(self.fine)
        at = [self.point(n) for n in points]
        near = [t for t in Tor.all if t is not self and (t.at - self.at).length < (t.size + self.size) * 1.6]
        lost = [q.y < min(level(q.x, q.z, 9), on(q.x, q.z)) - .08 or any(t.holds(q) for t in near) for q in at]
        kept = [t for t in tris if not all(lost[i] for i in t)]
        far_off = self.at.z > 20 or self.at.x < (-11.5 if self.at.z > 0 else -15.5)
        if far_off:                               # nobody ever sees the backs of these
            kept = [t for t in kept if any((at[t[1]] - at[t[0]]).cross(at[t[2]] - at[t[0]]).dot(at[t[0]] - self.at) * (at[t[1]] - at[t[0]]).cross(at[t[2]] - at[t[0]]).dot(Vector(eye) - at[t[0]]) > 0 for eye in EYES)]
        self.cover(p, points, at, kept)


# As the picture has them. The first two stand far enough apart to get between.
Tor(-10.7, 3.7, 2.25, (1.0, 1.0, 1.12), 25, .16, (4, -6), 13, stand=.6)
Tor(-5.75, 7.6, 2.55, (1.0, 1.04, .98), 40, .13, (-5, 6), 16, 1.05, stand=.8, scour=-112)
Tor(-3.0, 9.7, 2.0, (1.0, 1.0, .95), 110, .16, (4, -3), 10, .95)
Tor(-2.5, 6.2, 1.16, (1.05, .86, .92), 60, .24, (0, 3), 12, .72)
Tor(1.35, 7.1, 1.70, (1.18, .76, .96), 15, .22, (2, -3), 13, .70)
Tor(.45, 9.8, 1.85, (1.0, .92, 1.0), 200, .16, (-3, 4), 10, .85)
Tor(5.3, 12.2, 2.12, (1.28, .66, 1.0), 30, .28, (0, 0), 12, .75)
for x, z, s, sc in ((-7.95, 2.7, .72, (1.2, .8, 1)), (-.75, 5.2, .52, (1, .85, 1)), (2.95, 5.5, .42, (1.1, .8, 1)), (3.5, 6.6, .66, (1.1, .75, .9)), (4.3, 5.4, .33, (1, .8, 1)), (4.95, 6.9, .44, (1, .9, 1)), (3.3, 10.4, .72, (1.1, .8, 1))):
    Tor(x, z, s, sc, rng.uniform(0, 360), .24, (rng.uniform(-8, 8), rng.uniform(-8, 8)), 7 if s > .5 else 5, .45)
# Cobbles, along the foot of them.
for k in range(24):
    a = rng.random()
    x, z = 2.2 + 3.9 * a + rng.gauss(0, .5), 4.3 + 1.5 * a + rng.gauss(0, .55)
    if not any(math.hypot(x - t.at.x, z - t.at.z) < t.size * .8 for t in Tor.all):
        s = rng.uniform(.09, .24)
        Tor(x, z, s, (1.2, .75, 1), rng.uniform(0, 360), .34, (0, 0), 3 if s > .15 else 2, 9, soft=8)
# The left end of the beach, that nobody gets past, and what shuts the pool off from the sea.
for x, z, s, sc in ((-14.0, 1.2, 2.6, (1, 1.0, 1.2)), (-13.7, 6.3, 2.7, (1, 1.0, 1.1)), (-12.3, 10.9, 2.2, (1.1, .9, 1)), (-8.7, 11.6, 1.7, (1.35, .82, 1)), (-16.6, 11.5, 2.9, (1.2, .8, 1)), (-17.6, 3.6, 3.5, (1, 1.1, 1.2)), (-14.0, -3.6, 2.1, (1, .95, 1.2)),
                    (-17.4, -1.8, 2.8, (1, 1.05, 1)), (-11.9, -.9, 1.05, (1, .85, 1.2)), (-21.0, 8.4, 3.4, (1, .85, 1.2)), (-14.6, 15.0, 1.8, (1.2, .75, 1)), (-19.4, 15.4, 2.2, (1.2, .8, 1))):
    Tor(x, z, s, sc, rng.uniform(0, 360), .18, (rng.uniform(-8, 8), rng.uniform(-8, 8)), 6 if x > -14.5 and z > 0 else 4, .85)
# The far end, at the foot of the hill, and out along the points.
for x, z, s in ((20.6, 14.6, 1.8), (22.6, 18.4, 2.3), (24.6, 22.6, 1.9), (19.3, 17.4, 1.0), (21.9, 11.3, 1.2), (26.5, 27.5, 2.6), (24.0, 14.8, 2.2), (30.5, 36.0, 2.8), (34.5, 45.0, 3.2), (39.5, 56.0, 3.4), (-25.5, 14.0, 2.6), (-29.5, 18.6, 3.0), (-33.5, 20.6, 2.6), (-37.5, 19.2, 3.0)):
    Tor(x, z, s, (1.25, .78, 1), rng.uniform(0, 360), .25, (rng.uniform(-8, 8), rng.uniform(-8, 8)), 4 if z < 24 else 3, .9, y=SEA + .1)
# What the way home is wedged among: one each side, one over the top and one at the back.
Tor(-2.72, -1.50, 1.45, (1, 1.05, .95), 20, .24, (0, 3), 11, .55)
Tor(2.80, -1.55, 1.50, (1, 1.05, .95), 75, .24, (0, -4), 11, .55)
Tor(0, -2.75, 1.75, (1.15, .85, .9), 10, .15, (0, 0), 6, .30)
Tor(.10, -1.72, 1.62, (1.42, .52, .82), -8, .0, (3, -2), 12, .05, y=on(0, -.6) + 1.70, stand=0)
# The lookout: a bald back coming up through the scrub, and a tor behind it that split down the middle.
Tor(TOP[0], TOP[1], 2.5, (1.05, .42, .95), 30, .70, (0, 0), 9, 9, soft=8, flat=.85)
Tor(14.15, -13.3, 1.35, (1, 1.1, 1.05), 0, .12, (0, 4), 8, .15, cut=(-1, .1, .25, .10))
Tor(12.72, -13.7, 1.25, (1, 1.0, 1.0), 0, .12, (0, -5), 8, .15, cut=(1, .05, -.25, .02))
Tor(8.4, -12.0, .62, (1.2, .8, 1), 50, .25, (0, 0), 5, .1)
Tor(13.4, -9.6, .72, (1.1, .75, 1), 20, .25, (0, 0), 5, .1)
for x, z, s in ((-9.8, -13.6, .8), (-2.2, -11.4, .55), (4.0, -9.4, .75), (-10.6, -9.6, .6), (16.6, -9.8, 1.2), (7.0, -12.4, .45)):
    Tor(x, z, s, (1.15, .8, 1), rng.uniform(0, 360), .28, (rng.uniform(-6, 6), rng.uniform(-6, 6)), 5, .08)
rocks = r.part("boulders", solid=True, lm=1.0, smooth_angle=70)
for t in Tor.all:
    n0 = len(rocks.bm.faces)
    t.draw(rocks)
    if "--count" in sys.argv:
        print("[kit] tor", round(t.at.x, 1), round(t.at.z, 1), t.size, t.fine, len(rocks.bm.faces) - n0)
rocks.bm.normal_update()
stone = BVHTree.FromBMesh(rocks.bm)


def nobodys():
    """The sides of the rocks that nobody can look at from anywhere they can get to, on the ground or up on a rock."""
    eyes = []
    for i in range(23):
        for j in range(27):
            x, z = -14.4 + 1.46 * i, -18 + 1.55 * j
            hit = stone.ray_cast(Vector((x, 20, z)), Vector((0, -1, 0)))[0]
            foot = on(x, z)
            for y in {foot, max(foot, hit.y if hit else foot)}:
                eyes += [e for e in (Vector((x, y + up, z)) for up in (.35, 1.3, 2.4)) if not any(t.holds(e) for t in Tor.all)]
    __import__("random").Random(5).shuffle(eyes)
    gone, lately = [], []
    for g in rocks.bm.faces:
        spots = [g.calc_center_median() + g.normal * .02] + [v.co.lerp(g.calc_center_median(), .1) + g.normal * .02 for v in g.verts]

        def seen(e):
            for q in spots:
                d = e - q
                far_ = d.length
                if d.dot(g.normal) > 0 and stone.ray_cast(q, d / far_, far_)[0] is None and earth.ray_cast(q, d / far_, far_)[0] is None:
                    return True
        for e in lately:
            if seen(e):
                break
        else:
            e = next((e for e in eyes if seen(e)), None)
            if e is None:
                gone.append(g)
            else:
                lately = [e] + lately[:11]
    return gone


gone = nobodys()
print("[kit] sides of rocks that nobody sees", len(gone))
bmesh.ops.delete(rocks.bm, geom=gone, context="FACES")


def top_of(x, z):
    hit = stone.ray_cast(Vector((x, 20, z)), Vector((0, -1, 0)))[0]
    return max(on(x, z), hit.y if hit else -9)


# The joints that the rock has cracked along: pictures, on a skin that lies a finger's breadth off the stone.
crust = r.part("lichen", lm=0)
CRACK = (0, 0, 1, 1)


def joint(t, axis, from_, to_, wide):
    """A crack, along the line where a plane through the middle of it comes out."""
    x = axis.orthogonal().normalized()
    y = axis.cross(x)
    count = max(6, round((to_ - from_) * t.fine * .9))
    row = []
    for i in range(count + 1):
        a = lerp(from_, to_, i / count)
        n = (x * math.cos(a) + y * math.sin(a) + axis * .06 * noise.noise(Vector((a * 1.5, t.size, 0)))).normalized()
        c, m = t.point(n), t.facing(n)
        d = ((t.point((n + axis.cross(n) * .04).normalized()) - c)).normalized()
        side = d.cross(m).normalized()
        w = wide * (.35 + .65 * math.sin(math.pi * i / count))
        pair = []
        for s in (-1, 1):
            hit, way, _, _ = stone.ray_cast(c + side * s * w / 2 + m * .5, -m, 1.0)
            pair.append(hit + (way if way.dot(m) > 0 else -way) * .012 if hit is not None and hit.y > t.ground - .1 and t.holds(hit, 1.04) else None)
        row.append(pair)
    best, run_ = [], []
    for pair in row + [[None, None]]:
        if None in pair or run_ and (pair[0] - run_[-1][0]).length > .8:
            best, run_ = max(best, run_, key=len), []
        else:
            run_.append(pair)
    if len(best) > 3:
        long = sum((a[0] - b_[0]).length for a, b_ in zip(best, best[1:]))
        n_ = len(best) - 1
        many = max(1, round(2 * wide * n_ / long))                  # quads to a length of the picture, which meets itself at its ends
        for i in range(n_):
            crust.sheet(lambda u, v: best[i + round(u)][round(v)], 1, 1, "crust", uv_scale=(CRACK[2] / many, CRACK[3]), uv_at=(CRACK[0] + CRACK[2] * (i % many) / many, CRACK[1]), colour="#ffffff", normal=lambda q: t.facing((t.back @ (q - t.at)).normalized()))


rng.getrandbits(32 * 2122)                    # as many as were drawn here once, or everything that grows would move
for k, tilt_, from_, to_ in ((0, (.9, .1, .5), .3, 2.6), (1, (.35, .15, .95), .2, 2.9), (1, (-.2, .95, .3), 2.6, 5.4), (2, (.8, .2, -.5), .3, 2.6), (4, (.95, .05, .3), .2, 2.8), (5, (.6, .3, .7), .4, 2.6), (6, (.7, .1, .7), .3, 2.8), (3, (-.3, .5, .8), .4, 2.8)):
    joint(Tor.all[k], Vector(tilt_).normalized(), from_, to_, .13 if k != 3 else .08)

print("[kit] joints", len(crust.bm.faces))

# One on top of another, as it has been for longer than anybody has been walking past.
px, pz = 5.15, 12.2
py = top_of(px, pz)
perched = r.part("balanced_rock", (px, py, pz), swing=dict(stands=True, sounds=["thud_0"], volume=.5, stiffness=70, damping=1.8, push=5, limit=2.4, at_local=[0, .6, 0], radius=1.0), lm=0, smooth_angle=70)
loose = Tor(px, pz, 1.02, (1.2, .66, .95), 25, .05, (3, -4), 9, .0, y=py, keep=False, stand=0)
loose.at -= Vector((px, py, pz))
loose.ground, loose.line = -.35, .30
points, tris = ball_of(9)
loose.cover(perched, points, [loose.point(n) for n in points], tris)

# -- what grows ------------------------------------------------------------------------------------------------------------
# Where each plant is in the pictures: left, bottom, width, height.
TEA, WATTLE, BANKSIA, SPINIFEX = (0, .5, .5, .5), (.5, .5, .5, .5), (0, 0, .5, .5), (.5, 0, .5, .5)                                      # heath_cut
SPEARS, TANGLE, CONE, OLD_CONE, STRIPS = (0, .5, .5, .5), (.5, .5, .5, .5), (0, .25, .125, .25), (.125, .25, .125, .25), (.25, 0, .25, .5)  # under_cut
GUMS, FROND, BRACKEN, CROWNS = ((0, .5, .5, .5), (.5, .5, .5, .5)), (0, 0, .25, .5), (.25, 0, .25, .5), ((.5, .252, .5, .246), (.5, .002, .5, .246))  # trees_cut
WRACK, LEAVES, PIGFACE, LOOSE = ((0, .75, .5, .25), (0, .5, .5, .25)), (.5, .5, .5, .5), (0, 0, .5, .5), (.5, 0, .5, .5)                  # tide_cut
FALLEN = (.5, 0, .5, .5)                                                                                                                # under_cut
UP = Vector((0, 1, 0))


def spray(p, at, way, face, long, wide, cell, colour, tip, bend=.2, sway=1.0, nv=2, mat="bush", about=None, soft=.75):
    """A picture of a sprig, from its stalk along way. It shows itself towards face, as near as it can. about: the middle of
    the bush it is part of, for the light to run round the bush and not flicker from leaf to leaf."""
    way = Vector(way).normalized()
    n = Vector(face)
    n = n - way * n.dot(way)
    n = n.normalized() if n.length > .05 else way.orthogonal().normalized()
    side = n.cross(way)
    at = Vector(at)
    if about is None:
        look = lambda q: n + UP * .6
    else:
        look = lambda q: n * (1 - soft) + (q - about).normalized() * soft + UP * .15
    p.sheet(lambda u, v: at + side * (u - .5) * wide + way * v * long - n * bend * v * v * long, 1, nv, mat, uv_scale=cell[2:], uv_at=cell[:2],
            colour=lambda q: mix(colour, tip, (q - at).dot(way) / long), sway=lambda q: max(0, min(1, (q - at).dot(way) / long)) * sway, normal=look)


HEATH = r.part("heath", lm=0)                      # everything out of heath_cut
SCRUB = r.part("scrub", lm=0)                      # out of under_cut
CANOPY = r.part("canopy", lm=0)                    # and out of trees_cut
FLOOR = r.part("fallen", lm=0)                     # what lies about. A lightmap leaves a thing with holes in it black
KINDS = {                                                      # part, picture, cell, dark, stalk, tip, how long, how wide
    "tea": (HEATH, "bush", TEA, "#7f8a72", "#c9d0b8", "#ffffff", .62, 1.0),
    "young": (HEATH, "bush", TEA, "#8b9468", "#dcdfae", "#fffbd2", .50, 1.0),
    "wattle": (HEATH, "bush", WATTLE, "#7e8a62", "#cfd6a8", "#ffffe2", .60, 1.0),
    "banksia": (HEATH, "bush", BANKSIA, "#79846c", "#c2cab0", "#f6f8e6", .58, 1.0),
    "dark": (HEATH, "bush", TEA, "#66725a", "#a3ae90", "#d6dcc0", .54, 1.0),
    "cushion": (HEATH, "bush", TEA, "#a9aca2", "#dfe2d8", "#ffffff", .30, 1.0),
}


def shrub(x, z, wide, high, kind, many=24, y=None, flat=0.0):
    """Tangle inside, and sprigs that start in it and reach out through the top. flat: how far up its foliage starts."""
    p, mat, cell, dark, stalk, tip, long, across = KINDS[kind]
    foot = on(x, z) - .06 if y is None else y
    mid = Vector((x, foot + high * (.42 + .3 * flat), z))
    rx, ry = wide * .5, high * (.55 - .28 * flat)
    tone = rng.uniform(.80, 1.0)
    hue = lambda c: mix(mix("#000000", c, tone), "#d9cf9a", 0)
    turn = rng.uniform(0, 180)
    for k in range(3):                              # the inside
        a = math.radians(turn + 60 * k)
        n = Vector((math.sin(a), .12, math.cos(a)))
        s = Vector((math.cos(a), 0, -math.sin(a)))
        c0 = mid - UP * ry * .96
        SCRUB.sheet(lambda u, v: c0 + s * (u - .5) * wide * .88 + UP * v * ry * 1.80 + n * .02, 1, 1, "coast", uv_scale=TANGLE[2:], uv_at=TANGLE[:2],
                    colour=lambda q: mix(mix("#4b5340", dark, .3), mix(dark, "#ffffff", .1), (q.y - c0.y) / (2 * ry)), sway=0, normal=lambda q: (q - mid).normalized() + UP * .4)
    for i in range(many):
        a = i * 2.39996 + rng.uniform(-.25, .25)
        up = 1 - (i + .5) / many * (1.30 - .35 * flat)
        q = math.sqrt(max(0, 1 - up * up))
        d = Vector((math.sin(a) * q, up, math.cos(a) * q))
        s = min(long * rng.uniform(.8, 1.2), max(.24, wide * .62))
        way = (d * .80 + UP * (.55 if kind != "cushion" else .1) + Vector((rng.uniform(-.35, .35), rng.uniform(-.2, .2), rng.uniform(-.35, .35)))).normalized()
        edge = mid + Vector((d.x * rx, d.y * ry, d.z * rx))
        at = edge - way * s * .72
        low = ease((edge.y - foot) / high * 1.15)
        turn_ = Matrix.Rotation(rng.uniform(-.95, .95), 3, way) @ (d + UP * .25)
        spray(p, at, way, turn_, s, s * across, cell, hue(mix(dark, stalk, low * .8)), hue(mix(stalk, tip, .25 + .75 * low * rng.uniform(.8, 1))), .12, .8, 1, mat, mid)


def stem_line(a, b, bow, steps=3):
    m = Vector(a).lerp(Vector(b), .5) + Vector(bow)
    return through([a, m, b], 0, steps)[0]


def stem(p, line, thick, thin, mat, seg, colour):
    radii = [lerp(thick, thin, i / (len(line) - 1)) for i in range(len(line))]
    end = Vector(line[-1])
    p.tube(list(line) + [end + (end - Vector(line[-2])).normalized() * thin * .7], radii + [thin * .3], mat, seg, colour=colour, _smooth=True, caps=False)


wood = r.part("trunks", solid=True, lm=.4, smooth_angle=60)
GREYBARK = lambda q: mix("#d6c9b8", "#9c8d7e", .5 + .9 * noise.noise(Vector((q.x * 6, q.y * 1.5, q.z * 6))))


def tea_tree(x, z, high, wide, lean=(0, 0)):
    """An old one: a few grey ropes of trunk, twisted together and apart, with a flat green top."""
    y = on(x, z)
    top = Vector((x + lean[0], y + high * .70, z + lean[1]))
    for k in range(4):
        a = TAU * k / 4 + rng.uniform(-.4, .4)
        out = Vector((math.sin(a), 0, math.cos(a)))
        foot = Vector((x, y - .12, z)) + out * .10
        knee = foot.lerp(top, .45) + out.cross(UP) * rng.uniform(-.22, .22) + out * .16
        end = top + out * wide * .30 + UP * rng.uniform(0, .25)
        line, rr = through([foot, knee, end], [.075, .055, .026], 4)
        wood.tube(list(line) + [end + (end - knee).normalized() * .38 + UP * .08], list(rr) + [.006], "old_bark", 6, colour=GREYBARK, _smooth=True, caps=False)
    shrub(x + lean[0], z + lean[1], wide, high * .52, "tea", 64, top.y - high * .16, .35)


def candle(p, at, tilt, old, k=1.0):
    """A banksia's flower: a core, and two pictures of it crossed, for the fringe."""
    at = Vector(at)
    m = place(at, tilt)
    cell = OLD_CONE if old else CONE
    lathe = [(.018, .02), (.040, .032), (.044, .075), (.042, .13), (.028, .158), (0, .165)]
    p.lathe([(a * k, b * k) for a, b in lathe], tuple(at), "coast", 8, tilt, caps=False, uv_all=(cell[0] + .0625, cell[1] + .11), colour="#ffffff" if not old else "#e6d8c8", sway=0)
    for a in (0, 90):
        q = m @ Matrix.Rotation(math.radians(a), 4, "Y")
        p.sheet(lambda u, v: q @ Vector(((u - .5) * .110 * k, v * .220 * k - .012, 0)), 1, 1, "coast", uv_scale=cell[2:], uv_at=cell[:2], colour="#ffffff", sway=0, normal=lambda c: (c - at).normalized() + UP * .3)


def banksia_tree(x, z, high, ends=7):
    y = on(x, z)
    fork = Vector((x + rng.uniform(-.2, .2), y + high * .36, z + rng.uniform(-.2, .2)))
    bark = lambda q: mix("#b9ad9c", "#7f7365", .5 + 1.1 * noise.noise(q * 5))
    stem(wood, stem_line((x, y - .15, z), fork, (rng.uniform(-.12, .12), 0, rng.uniform(-.12, .12))), .13, .085, "old_bark", 9, bark)
    tips = []
    for k in range(4):
        a = TAU * k / 4 + rng.uniform(-.4, .4)
        out = Vector((math.sin(a), 0, math.cos(a)))
        elbow = fork + out * high * rng.uniform(.16, .26) + UP * high * rng.uniform(.14, .26)
        stem(wood, stem_line(fork, elbow, out.cross(UP) * rng.uniform(-.12, .12), 2), .075, .05, "old_bark", 7, bark)
        for j in range(3 if k else ends - 4):
            b_ = a + (j - .5) * 1.1 + rng.uniform(-.3, .3)
            end = elbow + Vector((math.sin(b_), 0, math.cos(b_))) * high * rng.uniform(.10, .20) + UP * high * rng.uniform(.10, .30)
            stem(wood, stem_line(elbow, end, (0, -.04, 0), 1), .045, .025, "old_bark", 5, bark)
            tips.append(end)
    for end in tips:
        about = end - UP * .25
        for i in range(10):
            a, up = i * 2.39996, 1 - i / 10 * 1.35
            q = math.sqrt(max(0, 1 - up * up))
            d = Vector((math.sin(a) * q, up, math.cos(a) * q))
            s = rng.uniform(.40, .60)
            spray(HEATH, end - d * .05 - UP * .05, d + UP * .30, d + UP * .6 + Vector((rng.uniform(-.3, .3), 0, rng.uniform(-.3, .3))), s, s, BANKSIA, "#77826a", mix("#ffffff", "#c3cbae", max(0, -up) + rng.random() * .3), .22, .6, 1, about=about)
        if rng.random() < .85:
            candle(SCRUB, end + UP * .10, (rng.uniform(-12, 12), 0, rng.uniform(-12, 12)), rng.random() < .35, 1.05)


def tuft(p, x, z, size, colour="#b5b394", tip="#ffffff", cards=3):
    y = on(x, z) - .03
    a0 = rng.uniform(0, 180)
    for k in range(cards):
        a = math.radians(a0 + 180 * k / cards)
        n = Vector((math.sin(a), 0, math.cos(a)))
        lean = Vector((rng.uniform(-.25, .25), 1, rng.uniform(-.25, .25)))
        spray(p, (x, y, z), lean, n, size, size * 1.25, SPINIFEX, colour, tip, .10, 1.0, 1)


def lay(cell, x, z, size, yaw, lift=.028, n=3, colour="#ffffff", long=None, mat="fallen"):
    """Something flat, over whatever the sand does there."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def at(u, v):
        a, b_ = (u - .5) * size, (v - .5) * (long or size)
        q = (x + c * a + s * b_, z - s * a + c * b_)
        return q[0], on(*q) + lift, q[1]
    mine = max(size, long or 0) * .6                         # two that overlap must not be at one height
    used = {k for a, b_, c_, k in lay.down if math.hypot(a - x, b_ - z) < mine + c_}
    layer = next(k for k in range(99) if k not in used)
    lay.down.append((x, z, mine, layer))
    lift += .011 * layer + (.008 if z < -7 else 0)
    n = max(n, math.ceil(max(size, long or 0) / .36))      # often enough not to dip into the sand between
    FLOOR.sheet(at, n, n, mat, uv_scale=cell[2:], uv_at=cell[:2], colour=colour)


lay.down = []


# The planting. Kept clear: the track, the clearing, the camp, the rocks, and the view down from the lookout.
taken = [(GLADE[0], GLADE[1], 2.3), (GLADE[0] - 1.9, GLADE[1] - 1.3, 1.1), (CAMP[0], CAMP[1], 3.5), (0, -1.5, 3.6), (0, -3.2, 2.2), (TOP[0], TOP[1], 2.2), (13.4, -13.5, 1.7)]
taken += [(t.at.x, t.at.z, t.size * .85) for t in Tor.all if t.at.z < 0 and t.size > .5]
TREES = [(3.4, -11.9, 10.2, -8), (-2.6, -10.2, 8.8, 9), (-10.4, -13.2, 9.8, -11), (5.9, -17.4, 11, 5), (-4.9, -17.0, 9.4, 8), (1.0, -18.6, 10, -6), (15.6, -15.6, 9, -9), (16.4, -7.6, 7.6, 11), (-13.0, -7.4, 8.4, -8)]


def free(x, z, need, path=.75):
    return off_track(x, z) > path + need * .52 and not any(math.hypot(x - a, z - b) < c + need * .45 for a, b, c in taken)


def take(x, z, need):
    taken.append((x, z, need))


for x, z, *_ in TREES:
    take(x, z, .35)
LOG = (-3.3, -12.6)
take(*LOG, 1.3)
# Old tea-trees, that lean over the track and meet above it.
for x, z, h, w, lean in ((-10.2, -9.3, 3.5, 2.7, (.9, .3)), (-7.1, -7.9, 3.4, 2.5, (-.7, .2)), (-9.9, -6.1, 3.3, 2.6, (.8, 0)), (-6.4, -5.5, 3.1, 2.3, (-.5, .3)), (-9.0, -3.5, 2.9, 2.4, (.4, .2)), (7.3, -16.9, 3.3, 2.6, (0, .5)), (4.0, -13.6, 3.0, 2.1, (.1, -.35)), (8.0, -4.2, 2.5, 2.1, (.2, .3))):
    tea_tree(x, z, h, w, lean)
    take(x, z, .55)
for x, z, h, e in ((4.0, -3.9, 2.9, 7), (-3.4, -4.6, 3.1, 7), (-12.0, -4.6, 3.0, 6), (12.6, -4.2, 2.3, 6), (-7.6, -15.4, 3.3, 7), (2.6, -8.6, 3.2, 7)):
    banksia_tree(x, z, h, e)
    take(x, z, .7)
GRASSTREES = [(8.7, -9.1, .46), (12.9, -10.7, .30), (-1.0, -12.9, .95), (-9.3, -14.9, .7), (6.6, -7.9, .85), (-4.9, -9.3, 1.15), (10.6, -14.6, .4), (-12.3, -10.6, .5)]
for x, z, h in GRASSTREES:
    take(x, z, .6)
made = 0
for tries in range(6000):
    x, z = rng.uniform(-14.6, 20.8), rng.uniform(-20.5, 8 if tries % 4 == 0 else -.8)
    d = shore(x) - z
    if d < (14.0 if x < 17.6 else 6.5) + 1.0 * noise.noise(Vector((x * .4, 2, 0))) or abs(x) < 4.2 and z > -3.4:
        continue
    in_view = abs(x - 10.2) < 4.6 and -10.2 < z
    behind = z < -17.6
    dune = d < 17.2 or x > 17.5
    wide = rng.uniform(.8, 1.5) * (.8 if dune or in_view else 1.15 if not behind else 1.5)
    if not free(x, z, wide):
        continue
    take(x, z, wide * .42)
    made += 1
    luck, damp = rng.random(), hump(x, z, (.6, -15.1), 3.2, 2.6)
    if damp > .35:
        continue                                                # the ferns have it
    if dune:
        kind = "cushion" if luck < .22 else "young" if luck < .55 else "wattle" if luck < .70 else "dark" if luck < .82 else "banksia"
        high = wide * (.72 if kind == "cushion" else rng.uniform(.7, 1.0))
    else:
        kind = "tea" if luck < .40 else "young" if luck < .54 else "wattle" if luck < .68 else "dark" if luck < .88 else "banksia"
        high = wide * (rng.uniform(.6, .75) if in_view else rng.uniform(.95, 1.45))
    shrub(x, z, wide, high, kind, (17 if behind else 40 if kind == "cushion" else 23 if not dune and off_track(x, z) > 2.6 else 31) + int(7 * wide))
# Spinifex holds the front of the dune up, and pigface creeps out of it on to the sand.
for k in range(400):
    x = rng.uniform(-12.5, 17.5)
    z = shore(x) - rng.gauss(13.8, .9)
    if free(x, z, .3, .8) and not (abs(x) < 3.2 and z > -4.2) and math.hypot(x - CAMP[0], z - CAMP[1]) > 3.2:
        take(x, z, .16)
        tuft(HEATH, x, z, rng.uniform(.42, .80))
for k in range(200):
    x = rng.uniform(-11, 17)
    z = shore(x) - rng.gauss(12.7, .7)
    if free(x, z, .7, .9) and abs(x) > 3.0 and math.hypot(x - CAMP[0], z - CAMP[1]) > 3.0:
        take(x, z, .45)
        lay(PIGFACE, x, z, rng.uniform(.9, 1.5), rng.uniform(0, 360), .018 + .007 * (k % 4), 3, mix("#ffffff", "#d8d2b0", rng.random()))
# Tussocks along the track and through the clearing; leaves and bark where the gums drop them.
for k in range(900):
    x, z = rng.uniform(-13, 17), rng.uniform(-17.8, -3.5)
    near = off_track(x, z)
    if .74 < near < 1.6 and rng.random() < .30 or math.hypot(x - GLADE[0], z - GLADE[1]) < 2.4 and near > .7 and rng.random() < .8:
        if not any(math.hypot(x - t.at.x, z - t.at.z) < t.size for t in Tor.all) and math.hypot(x - GLADE[0] + .4, z - GLADE[1]) > .75:
            tuft(HEATH, x, z, rng.uniform(.18, .36), "#7f8660", "#e9e6b4", 2)
litter = []


def drop(x, z, size, tone="#ffffff"):
    """Leaves, where there are none already."""
    if all(math.hypot(x - a, z - b_) > (size + c) * .60 for a, b_, c in litter):
        litter.append((x, z, size))
        lay(*rng.choice(((LEAVES,), (LOOSE,), (LEAVES,))), x, z, size * 1.15, rng.uniform(0, 360), .016 + .004 * (len(litter) % 3), 4, tone)


for k in range(110):
    x, z, *_ = rng.choice(TREES)
    x, z = x + rng.gauss(0, 1.3), z + rng.gauss(0, 1.3)
    if abs(x) < 17 and z > -18 and not (abs(x - .8) < 3.2 and abs(z + 15.1) < 1.2):
        drop(x, z, rng.uniform(1.0, 1.7))
for k, q in enumerate(walk[4:-4:5]):
    if not -3.0 < q.x < 5.5:
        drop(q.x + rng.uniform(-.7, .7), q.z + rng.uniform(-.7, .7), rng.uniform(.8, 1.3), "#efe6d6")
for k in range(1500):                    # and where the leaves give out, they do it raggedly
    x, z = rng.uniform(-12, 14), rng.uniform(-18, -8)
    if .35 < under_trees(Vector((x, on(x, z), z))) < .97 and off_track(x, z) < 2.2 and not (abs(x - .8) < 3.2 and abs(z + 15.1) < 1.2) and not any(math.hypot(x - t.at.x, z - t.at.z) < t.size for t in Tor.all):
        drop(x, z, rng.uniform(1.0, 1.5), "#e2d3bc")
for a, b_ in gives_out:                  # and along the very line where they give out
    if a.z < -7.5 and off_track(*(m_ := (a + b_) / 2).xz) < 3 and not any(t.holds(m_, 1.05) for t in Tor.all) and not (abs(m_.x - .8) < 3.2 and abs(m_.z + 15.1) < 1.2):
        drop(m_.x + rng.uniform(-.1, .1), m_.z + rng.uniform(-.1, .1), rng.uniform(.95, 1.35), "#e2d3bc")
# Bracken, in the gully and wherever there is shade.
for k in range(150):
    if k < 90:
        x, z = .6 + rng.gauss(0, 1.9), -15.2 + rng.gauss(0, 1.6)
    else:
        x, z = rng.uniform(-13, 8), rng.uniform(-18, -5)
    if off_track(x, z) < .95 or any(math.hypot(x - t.at.x, z - t.at.z) < t.size for t in Tor.all) or any(math.hypot(x - a, z - b_) < .42 for a, b_, *_ in TREES) or math.hypot(x - GLADE[0] + .5, z - GLADE[1] + .3) < 2.7 or any(math.hypot(x - a, z - b_) < c * .75 for a, b_, c in taken[20:]):
        continue
    take(x, z, .40)
    y, a0, tone = on(x, z), rng.uniform(0, TAU), rng.uniform(.75, 1)
    for i in range(7):
        a = a0 + TAU * i / 7 + rng.uniform(-.3, .3)
        out = Vector((math.sin(a), 0, math.cos(a)))
        s = rng.uniform(.55, .92)
        spray(CANOPY, (x, y - .04, z), out * .62 + UP * rng.uniform(.6, 1.2), UP * 1.0 - out * .3 + out.cross(UP) * rng.uniform(-.5, .5), s * 1.2, s * .80, BRACKEN, mix("#000000", "#a3ab8c", tone), mix("#000000", "#ffffff", tone), .42, .6, 2, "boughs")
# The slopes beyond, that nobody walks on but everybody sees across: scrub that stands up.
TREELINE = r.part("far_trees", loose=True)          # loose: their shade on a slope is only triangles


slopes = BVHTree.FromBMesh(away.bm)


def slope_at(x, z):
    """As it is drawn, which is in rather large pieces."""
    hit = slopes.ray_cast(Vector((x, 80, z)), Vector((0, -1, 0)))[0]
    return hit.y if hit is not None else -99


def crown(x, z, n, big, tint, k, sunk=.16):
    side, cell = n.cross(UP), CROWNS[k % 2]
    flip = k // 2 % 2
    a, b_, y = slope_at(x + side.x * big * .42, z + side.z * big * .42), slope_at(x - side.x * big * .42, z - side.z * big * .42), slope_at(x, z)
    rise = (a - b_) / (big * .84)                                # its foot goes along the slope
    if abs(rise) > .75 or min(a, b_, y) < SEA + 1.3:
        return
    y = min(y, (a + b_) / 2) - sunk * big
    TREELINE.sheet(lambda u, v: (x + side.x * (u - .5) * big, y + v * big * .52 + (u - .5) * big * rise, z + side.z * (u - .5) * big), 1, 1, "boughs", uv_scale=(cell[2] * (-1 if flip else 1), cell[3]), uv_at=(cell[0] + (cell[2] if flip else 0), cell[1]),
                 colour=lambda p_: mix(mix("#a9b495", tint, .4), tint, (p_.y - y) / big * 2.2), sway=0, normal=lambda p_: UP + n * .5)


for k in range(1500):
    a = math.radians(rng.uniform(40, 312))
    s, c = math.sin(a), math.cos(a)
    edge = min((20.5 - MID[0]) / s if s > .01 else 99, (17.5 + MID[0]) / -s if s < -.01 else 99, (17.2 + MID[1]) / -c if c < -.01 else 99)
    q = edge + .5 + (46 * rng.random() ** 2.8 if k % 3 else rng.uniform(0, 1.6))
    x, z = MID[0] + s * q, MID[1] + c * q
    # In front of the slope, where the slope is steep, or it would be buried to the ears.
    x, z = x - s * .7, z - c * .7
    big = rng.uniform(2.2, 3.6) * (1 + q / 60) * (1 if q > edge + 2.2 else .62)
    n = Matrix.Rotation(rng.uniform(-.5, .5), 3, "Y") @ Vector((-s, 0, -c))
    side = n.cross(UP)
    tint = mix(mix("#c3c9a6", "#fbf7d8", rng.random()), "#cfdfec", min(.3, q * .0045))
    crown(x, z, n, big, tint, k)
# More of it where the hill comes down to the sand, since that is as near as anybody gets.
for k in range(420):
    x, z = 20.4 + 13 * rng.random() ** 1.6, rng.uniform(-4, 27)
    n = Matrix.Rotation(rng.uniform(-.7, .7), 3, "Y") @ Vector((-.92, 0, -.25))
    crown(x, z, n, rng.uniform(1.5, 2.6) * (1 + (x - 20) / 26), mix("#b9c09a", "#f4f0cf", rng.random()), k, .20)
# And the line where the hills meet the sky, which is trees.
own = random.Random(41)
for k in range(200):
    a = math.radians(26 + 294 * (k + own.random() * .6) / 200)
    s, c = math.sin(a), math.cos(a)
    n = Matrix.Rotation(own.uniform(-.4, .4), 3, "Y") @ Vector((-s, 0, -c))
    best = max(((far(MID[0] + s * q, MID[1] + c * q) - 1.7) / q, q) for q in range(22, 100, 3))
    if best[0] < .05:
        continue
    q = best[1]
    x, z = MID[0] + s * q, MID[1] + c * q
    big = own.uniform(.050, .095) * q
    crown(x, z, n, big, mix(mix("#b4bd98", "#e6e6c2", own.random()), "#cfdfec", min(.32, q * .0045)), k)
rng.getrandbits(32 * 1532)                    # the same again: as many as this drew when it shared them

grasstrees = r.part("grass_trees", lm=0)
for x, z, h in GRASSTREES:
    y = on(x, z)
    foot = Vector((x, min(on(x + a, z + b) for a in (-.2, .2) for b in (-.2, .2)) - .22, z))
    lean = Vector((rng.uniform(-.12, .12), 1, rng.uniform(-.12, .12)))
    head = Vector((x, y, z)) + lean * h
    rings = max(4, int(h * 9))
    grasstrees.loft([[tuple(foot.lerp(head, i / rings) + Vector((math.sin(TAU * k / 11), 0, math.cos(TAU * k / 11))) * (.132 + .030 * (i % 2) + .034 * noise.noise(Vector((k * 1.7, i * 1.3, x))) + .055 * max(0, 1 - i / 2.5))) for k in range(11)] for i in range(rings + 1)],
                    "old_bark", colour=lambda q: mix("#4d4641", "#94877a", .5 + 1.2 * noise.noise(q * 9)))       # it has been through fires
    middle = head + UP * .25
    for i in range(6):                  # fans of leaves through the middle of it, all the way round
        a = math.pi * i / 6 + rng.uniform(-.1, .1)
        out = Vector((math.sin(a), 0, math.cos(a)))
        s = rng.uniform(1.18, 1.36)
        spray(SCRUB, head - UP * .03, UP + out.cross(UP) * rng.uniform(-.12, .12), out, s, s * 1.12, SPEARS, "#8f9a80", "#ffffff", rng.uniform(-.05, .05), .25, 2, "coast", middle, .7)
    for i in range(8):                  # and more leaning out of it, that hang at the ends
        a = TAU * i / 8 + rng.uniform(-.2, .2)
        out = Vector((math.sin(a), 0, math.cos(a)))
        s = rng.uniform(.92, 1.12)
        spray(SCRUB, head + out * .07 - UP * .02, out * rng.uniform(.8, 1.3) + UP * .62, UP - out * .5, s, s, SPEARS, "#87927a", "#f6f3d2", .26, .3, 2, "coast", middle, .7)
    for i in range(9):                  # last years' leaves, for a skirt
        a = TAU * i / 9 + rng.uniform(-.2, .2)
        d = Vector((math.sin(a), 0, math.cos(a)))
        spray(SCRUB, head + d * .15 - UP * .01, d * .42 - UP, d, rng.uniform(.52, .72) * min(1, .55 + h), .62, SPEARS, "#c79f68", "#f3d9a4", -.12, .15, 1, "coast", head)
    grasstrees.lathe([(.150, -.07), (.176, -.03), (.170, .01), (.11, .05)], tuple(head), "old_bark", 12, caps=False, wobble=.12, colour="#a8875f")
    if h > .5:                          # a flower on a pole, in seed
        long = 1.25 + h * .5
        grasstrees.tube([head, head + Vector((lean.x * .5, long * .42, lean.z * .5))], .015, "feather", 7, colour="#9a8650")
        a, b_ = head + Vector((lean.x * .5, long * .40, lean.z * .5)), head + Vector((lean.x, long, lean.z))
        grasstrees.tube([a, a.lerp(b_, .06), a.lerp(b_, .8), b_], [.018, .032, .030, .012], "towelling", 10, colour=lambda q: mix("#94724e", "#e0cda8", ease((noise.noise(q * 60) - .05) / .3)))


def spun(p, rows, mat, n=20, at=None, **kw):
    """Something round whose rings may wander: rows of (radius, height, colour), of which the first two can be what they are at each
    angle. Two rows a hair apart are where one colour ends and the next begins."""
    at, table, rings = at or Matrix(), {}, []
    for r_, y_, c in rows:
        ring = []
        for i in range(n):
            a = TAU * i / n
            k = r_(a) if callable(r_) else r_
            ring.append(at @ Vector((math.sin(a) * k, y_(a) if callable(y_) else y_, math.cos(a) * k)))
            table[tuple(ring[-1])] = c
        rings.append(ring)
    p.loft(rings, mat, soft=False, colour=lambda q: table[tuple(q)], **kw)


SILVER = lambda q: mix("#fffaf0", "#cbbfae", .45 + 1.0 * noise.noise(q * 3))


def timber(p, pts, radii, seg=9, steps=4, colour=SILVER, knobs=.05, snapped=.05, mat="silver"):
    """Round wood that has been out in the weather. The grain goes along it and round it once; its ends show their rings. Nothing about it
    is quite round, nor cut quite square."""
    line, rr = through([Vector(q) for q in pts], list(radii), steps)
    line = [Vector(q) for q in line]
    b = bmesh.new()
    uvs = b.loops.layers.uv.new("UV")
    seed, n, last = line[0].x * 7.3 + line[-1].z * 3.1, len(line), len(line) - 1
    span = .75 if mat == "silver" else 1
    once = TAU * sum(rr) / n / span                           # what the whole height of the picture is long
    way = [(line[min(i + 1, last)] - line[max(i - 1, 0)]).normalized() for i in range(n)]
    side, rings, runs, run_ = way[0].orthogonal().normalized(), [], [], seed % 1

    def ring(c, w, side, rad, at_, ragged=0.0):
        up = w.cross(side)
        out = []
        for k in range(seg):
            a = TAU * k / seg
            s, c_ = math.sin(a), math.cos(a)
            k_ = 1 + knobs * (1.6 * noise.noise(Vector((c_ * .9, s * .9, at_ * 1.7 + seed))) + noise.noise(Vector((c_ * 2.2, s * 2.2, at_ * 5 + seed))))
            out.append(b.verts.new(c + (side * c_ + up * s) * rad * k_ + w * rad * ragged * noise.noise(Vector((c_ * 1.3, s * 1.3, seed + at_)))))
        return out
    for i in range(n):
        side = (side - way[i] * side.dot(way[i])).normalized()
        end = i in (0, last)
        if i:
            run_ += (line[i] - line[i - 1]).length / once
        if end and rr[i] > .03:                               # worn round at the edge
            back = 1 if i == 0 else -1
            for j in ((0, 1) if i == 0 else (1, 0)):
                rings.append(ring(line[i] + way[i] * back * rr[i] * .16 * j, way[i], side, rr[i] * (.88 if j == 0 else 1), run_, snapped * 5 * (1 - .3 * j)))
                runs.append(run_ + back * rr[i] * .16 * j / once)
        else:
            rings.append(ring(line[i], way[i], side, rr[i], run_, snapped * 5 if end else 0))
            runs.append(run_)
    for i, (a, c) in enumerate(zip(rings, rings[1:])):
        for k in range(seg):
            g = b.faces.new((a[k], a[(k + 1) % seg], c[(k + 1) % seg], c[k]))
            for l, uv in zip(g.loops, ((k, runs[i]), (k + 1, runs[i]), (k + 1, runs[i + 1]), (k, runs[i + 1]))):
                l[uvs].uv = uv[0] / seg * span, uv[1]
    for a in (rings[0], rings[-1]):
        c = b.verts.new(sum((v.co for v in a), Vector()) / seg)
        for k in range(seg):
            g = b.faces.new((a[k], a[(k + 1) % seg], c))
            for l, (q, j) in zip(g.loops, ((.1, k), (.1, k + 1), (0, 0))):
                l[uvs].uv = .875 + q * math.cos(TAU * j / seg), .119 + q * math.sin(TAU * j / seg)
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    p._take(b, mat, Matrix(), uv="keep", colour=colour, soft_to=52)
    if mat != "silver":                                       # there is no bark on an end
        p.bm.faces.ensure_lookup_table()
        for g in p.bm.faces[-2 * seg:]:
            g.material_index = p._slot("silver")


trunks = r.part("gums", solid=True, lm=.7, smooth_angle=60)


def gum_skin(foot):
    def hue(q):
        c = mix("#ffffff", "#d8cbb9", ease(.5 + 1.0 * noise.noise(Vector((q.x * 1.6, q.y * .6, q.z * 1.6)))))
        c = mix(c, "#e9c7a2", ease(noise.noise(Vector((q.x * 1.1, q.y * .35, q.z * 1.1 + 9))) * 3 - .5) * .8)                    # where it has just shed
        return mix("#86735f", c, ease((q.y - foot.y - .35 - .5 * noise.noise(Vector((q.x * 6, 0, q.z * 6)))) / .5))              # it keeps the old bark at the foot
    return hue


def foliage(at, size):
    """The end of a branch: leaves in a clump, every one of them hanging. Upright pictures, and two that lean, for whoever stands below."""
    a0, tone, about = rng.uniform(0, TAU), rng.random(), at - UP * size * .10
    for i in range(6):
        a = a0 + math.pi * i / 4 + rng.uniform(-.25, .25)
        out = Vector((math.sin(a), 0, math.cos(a)))
        s = size * rng.uniform(.82, 1.12)
        way = (UP + out * rng.uniform(-.25, .25) + out.cross(UP) * rng.uniform(-.2, .2) if i < 4 else UP * .55 + out).normalized()
        spray(CANOPY, at - way * s * .30 + out * .02 * i, way, out if i < 4 else UP - out, s, s * 1.06, rng.choice(GUMS), mix("#7d8a78", "#a3ab8c", tone), mix("#eef3dc", "#fff2cc", max(0, tone - .6) * 2), .10, .8, 1, "boughs", about, .62)


def limb(a, way, long, thick, depth, hue):
    """A gum's limbs wander, and thicken where they part."""
    pts, d = [a], way
    for i in range(3):
        d = (d + Vector((rng.uniform(-1, 1), rng.uniform(-.35, .55), rng.uniform(-1, 1))) * (.26 + .07 * depth) + UP * .07).normalized()
        pts.append(pts[-1] + d * long / 3)
    line, rr = through(pts, [thick, thick * .84, thick * .76, thick * .82], 3 if depth < 2 else 2 if depth < 3 else 1)
    if depth < 2:                                             # it closes, inside of what goes on from it
        line, rr = list(line) + [pts[-1] + d * thick * .5], list(rr) + [thick * .42]
    trunks.tube(line, rr, "gum_bark", (10, 7, 4, 3)[depth], colour=hue, _smooth=True, caps=False)
    if depth >= 3:
        return foliage(pts[-1], rng.uniform(1.25, 1.75))
    if depth == 2 and rng.random() < .55:
        foliage(pts[2] + UP * .25, rng.uniform(.95, 1.3))
    turn = rng.uniform(0, TAU)
    many = 3 if rng.random() < (.30, .35, .15)[depth] else 2
    for i in range(many):
        t = turn + TAU * i / many + rng.uniform(-.4, .4)
        open_ = rng.uniform(.18, .42) if i == 0 else rng.uniform(.55, .95)
        side = d.cross(Vector((math.sin(t), .2, math.cos(t)))).normalized()
        limb(pts[-1] - d * thick * .5, (d * math.cos(open_) + side * math.sin(open_)).normalized(), long * rng.uniform(.62, .82), thick * (rng.uniform(.70, .80) if i == 0 else rng.uniform(.52, .66)), depth + 1, hue)


for x, z, h, lean in TREES:
    foot = Vector((x, on(x, z) - .15, z))
    hue = gum_skin(foot)
    side = Vector((math.sin(math.radians(rng.uniform(0, 360))), 0, 1)).normalized()
    over = Vector((math.tan(math.radians(lean)), 1, rng.uniform(-.10, .10)))
    r0 = h * .0205
    # A swollen foot, and a trunk that has changed its mind once or twice on the way up.
    path = [foot + over * h * f_ + side * h * w_ for f_, w_ in ((0, 0), (.035, .001), (.10, .010), (.20, .022), (.30, .010), (.40, -.012))]
    line, rr = through(path, [r0 * 1.95, r0 * 1.42, r0 * 1.12, r0 * 1.02, r0 * .96, r0 * 1.04], 3)
    way = (path[-1] - path[-2]).normalized()
    trunks.tube(list(line) + [path[-1] + way * r0 * .5, path[-1] + way * r0 * .9], list(rr) + [r0 * .90, r0 * .42], "gum_bark", 14, colour=hue, _smooth=True, caps=False)
    turn = rng.uniform(0, TAU)
    for i in range(3 if h > 9.7 else 2):
        t = turn + TAU * i / (3 if h > 9.7 else 2) + rng.uniform(-.3, .3)
        open_ = rng.uniform(.15, .35) if i == 0 else rng.uniform(.45, .75)
        limb(path[-1] - way * r0 * .95, (way * math.cos(open_) + Vector((math.sin(t), 0, math.cos(t))) * math.sin(open_)).normalized(), h * rng.uniform(.19, .25), r0 * (.80 if i == 0 else .64), 1, hue)
    for k in range(7):                  # ribbons of bark, on their way down: they catch in the forks
        q, up = rng.uniform(0, TAU), h * rng.uniform(.20, .40)
        long, wide, sway_ = rng.uniform(.9, 2.1), rng.uniform(.20, .34), rng.uniform(-.25, .25)
        long = min(long, up - .3)

        def ribbon_(u, v, q=q, up=up, long=long, wide=wide, sway_=sway_, line=line, rr=rr, foot=foot):
            """It lies round the trunk where it is still fast, and comes away as it goes down."""
            y = foot.y + up - long * v
            i = min(range(len(line) - 1), key=lambda i: abs((line[i].y + line[i + 1].y) / 2 - y))
            f_ = max(0, min(1, (y - line[i].y) / (line[i + 1].y - line[i].y)))
            c, r_ = line[i].lerp(line[i + 1], f_), lerp(rr[i], rr[i + 1], f_)
            a = q + ((u - .5) * wide * (1 + .5 * v) + sway_ * .7 * v * v) / r_
            off = r_ + .014 + .10 * long * v ** 2.2 + .022 * math.sin(v * 8 + q) * v + .05 * v * abs(2 * u - 1)
            return Vector((c.x + math.sin(a) * off, y, c.z + math.cos(a) * off))
        SCRUB.sheet(ribbon_, 2, 5, "coast", uv_scale=(STRIPS[2], -STRIPS[3]), uv_at=(STRIPS[0], STRIPS[1] + STRIPS[3]), colour=lambda q_: mix("#e8d5bd", "#a98c70", (foot.y + up - q_.y) / long),
                    sway=lambda q_: max(0, min(1, (foot.y + up - q_.y) / long)) ** 2 * .6, normal=lambda q_: Vector((q_.x - foot.x - over.x * (q_.y - foot.y), .06, q_.z - foot.z - over.z * (q_.y - foot.y))))

# Tree ferns, down in the damp.
for x, z, h in ((-.75, -13.35, 1.35), (2.35, -17.05, 1.75), (-.35, -17.2, 1.15)):
    y = on(x, z)
    head = Vector((x + rng.uniform(-.12, .12), y + h, z + rng.uniform(-.12, .12)))
    line, rr = through([Vector((x, y - .15, z)), Vector((x, y + h * .45, z)).lerp(head, .4), head], [.17, .115, .135], 4)
    wood.tube(line, rr, "old_bark", 10, colour=lambda q: mix("#4b3b2e", "#8a6f55", .5 + 1.1 * noise.noise(q * 11)), _smooth=True, caps=False)
    for i in range(20):
        old = i >= 15
        a = TAU * i / (5 if old else 15) + rng.uniform(-.14, .14)
        out = Vector((math.sin(a), 0, math.cos(a)))
        long, lift, fall = rng.uniform(1.25, 1.65), rng.uniform(.50, .95), rng.uniform(.75, 1.05)
        if old:                         # last year's, hanging against the stem
            long, lift, fall = rng.uniform(.7, 1.0), -.25, .55

        def leaf(u, v, out=out, long=long, lift=lift, fall=fall):
            w = (.5 - u) * long * .50
            return head + out * (.06 + long * v * (1 - .22 * v)) + UP * (long * (lift * v - fall * v * v) - abs(w) * .22) + out.cross(UP) * w
        CANOPY.sheet(leaf, 2, 6, "boughs", uv_scale=FROND[2:], uv_at=FROND[:2], colour=lambda q, old=old, i=i: mix("#a5784a", "#c79a62", (q - head).length) if old else mix("#87947a", ("#ffffff", "#f1f5d8", "#dfe8c8")[i % 3], (q - head).length / long),
                     sway=lambda q: (q - head).length * .5, normal=lambda q: UP + (q - head).normalized() * .5)

# -- the track ------------------------------------------------------------------------------------------------------------------
boards = r.part("boardwalk", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35, tags=["Foot", "Hand", "Finger", "Projectile"], size=[5.8, .3, 1.6], at_local=[.6, level(3.6, -14.9) + .05, -15.05]))
line = [q for q in walk if -2.3 < q.x < 4.2 and q.z < -13]
run = [0]
for a, b in zip(line, line[1:]):
    run.append(run[-1] + (b - a).length)
deck = [on(line[0].x, line[0].z) + .035, on(line[-1].x, line[-1].z) + .035]


def on_walk(s):
    i = max(0, min(len(line) - 2, next((k for k, v in enumerate(run[1:]) if v >= s), len(line) - 2)))
    t = (s - run[i]) / (run[i + 1] - run[i])
    q = line[i].lerp(line[i + 1], t)
    f_ = s / run[-1]
    return Vector((q.x, lerp(deck[0], deck[1], f_), q.z)), math.degrees(math.atan2(line[i + 1].x - line[i].x, line[i + 1].z - line[i].z))


tilt = math.degrees(math.atan2(deck[0] - deck[1], run[-1]))
for k in range(int(run[-1] / .155)):
    q, yaw = on_walk(k * .155 + .07)
    boards.box((1.16 + rng.uniform(-.04, .04), .042, .138), (q.x, q.y + (.0045 if k % 2 else -.0045) + rng.uniform(-.002, .002), q.z), "weathered", (tilt + rng.uniform(-.7, .7), yaw + rng.uniform(-1.2, 1.2), rng.uniform(-.6, .6)), bevel=.006, spin_uv=0, colour=mix("#fffaf0", "#cfc4b2", rng.random()))
for s in (-1, 1):
    pts = [on_walk(run[-1] * k / 8) for k in range(9)]
    side = [q + Vector((math.cos(math.radians(y)), 0, -math.sin(math.radians(y)))) * s * .42 for q, y in pts]
    for a, b in zip(side, side[1:]):
        m = (a + b) / 2
        boards.box((.07, .12, (b - a).length + .05), (m.x, m.y - .075, m.z), "weathered", (tilt, math.degrees(math.atan2(b.x - a.x, b.z - a.z)), 0), bevel=.006, colour="#7f7668")
    for q in side[1:-1:2]:
        timber(boards, [q - UP * .92, q - UP * .12], [.045, .045], 6, 1, lambda _: "#cfc4b2")
# Logs across the steep bits, each pegged and with the sand trodden level behind it.
steps = r.part("steps", lm=0, touch=dict(sounds=["wood_0"], volume=.25, tags=["Foot"], size=[2.2, .3, 5.0], at_local=[9.1, on(9.1, -8.0) + .05, -8.0]))
run_, behind = 0, []
for i, (a, b) in enumerate(zip(walk, walk[1:])):
    run_ += (b - a).length
    slope = abs(on(b.x, b.z) - on(a.x, a.z)) / (b - a).length
    if slope < .17 or run_ < .62 or (a - Vector((TOP[0], 0, TOP[1]))).length < 3.3 or not (a.z > -10.6 or a.x > 5.6):
        continue
    run_ = 0
    t = (b - a).normalized()
    n = Vector((t.z, 0, -t.x))
    pts = [a + n * s + Vector((0, on(*(lambda q: (q.x, q.z))(a + n * s)) + .012 + rng.uniform(-.008, .008), 0)) for s in (-.66, -.22, .22, .66)]
    w = rng.uniform(.074, .092)
    timber(steps, pts, [w * .95, w, w * 1.03, w * .92], 8, 1, lambda q, k=rng.random(): mix(mix("#fff6e6", "#d8ccb8", k), "#96897a", max(0, noise.noise(q * 4)) * .9))
    down = t if on(a.x + t.x * .3, a.z + t.z * .3) < on(a.x, a.z) else -t
    for s in (-.52, .50):
        q = a + n * s + down * .115
        timber(steps, [Vector((q.x, on(q.x, q.z) - .2, q.z)), Vector((q.x, on(a.x, a.z) + .075, q.z))], [.030, .028], 7, 1, lambda q: "#d9ccb6")
    behind.append((a.copy(), n, -down))


# Sand that has been trodden level behind them; and sand that the wind has banked up against the rocks. It ends a little over
# the beach, not in it: what lies under that is black in the bake, and the black comes up with the next texel.
drifts = r.part("drifts", lm=.8)
for a, n, back_ in behind:
    def pile(u, v, a=a, n=n, back_=back_):
        q = a + n * (u - .5) * 1.28 + back_ * v * .66
        return q.x, on(q.x, q.z) + .003 + (.085 + .03 * noise.noise(q * 3)) * (1 - v) ** 1.5 * ease((1 - abs(2 * u - 1)) / .3), q.z
    drifts.sheet(pile, 8, 3, "bank_sand", colour=sand_colour)
for t in Tor.all:
    if t.size < .5 or not -13.5 < t.at.x < 8 or not 1.2 < shore(t.at.x) - t.at.z < 13.6 or not t.holds(Vector((t.at.x, on(t.at.x, t.at.z), t.at.z))):
        continue

    def foot_of(a, t=t):
        """How far out from the middle of it the stone goes into the sand, that way."""
        lo, hi = 0, 2.4 * t.size
        for _ in range(12):
            q = Vector((t.at.x + math.sin(a) * (lo + hi) / 2, 0, t.at.z + math.cos(a) * (lo + hi) / 2))
            q.y = on(q.x, q.z) + .04
            lo, hi = ((lo + hi) / 2, hi) if t.holds(q, 1) else (lo, (lo + hi) / 2)
        return lo
    many = 22 if t.size > .9 else 14
    out_ = [foot_of(TAU * k / many) for k in range(many)]

    def bank(u, v, t=t, out_=out_, many=many):
        a = TAU * u
        way_ = Vector((math.sin(a), 0, math.cos(a)))
        some = max(0, min(1, .45 + 1.1 * noise.noise(way_ * 1.3 + t.off)))
        q = Vector((t.at.x, 0, t.at.z)) + way_ * (out_[round(u * many) % many] + (-.03 if v == 0 else v * (.16 + .46 * some)))
        dry = ease((shore(q.x) - q.z - tide(q.x) - .2) / .8)
        return q.x, on(q.x, q.z) + .003 + (.02 + .13 * some) * dry * (1 - v) ** 1.7, q.z
    drifts.sheet(bank, many, 3, "bank_sand", colour=sand_colour)
bmesh.ops.delete(drifts.bm, geom=[g for g in drifts.bm.faces if all(v.co.y < on(v.co.x, v.co.z) - .008 for v in g.verts)], context="FACES")          # what stayed under
drifts.bm.normal_update()
bmesh.ops.reverse_faces(drifts.bm, faces=[g for g in drifts.bm.faces if g.normal.y < 0])

log = r.part("log", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4), smooth_angle=60)
lx, lz = LOG
ly = on(lx, lz)
timber(log, [Vector((lx - 1.05, on(lx - 1.05, lz - .55) + .20, lz - .55)), Vector((lx - .3, ly + .26, lz - .15)), Vector((lx + .45, ly + .25, lz + .22)), Vector((lx + 1.15, on(lx + 1.15, lz + .7) + .19, lz + .7))], [.27, .245, .235, .19], 16, 4, lambda q: mix("#d6c8b2", "#8b7f70", .5 + .9 * noise.noise(Vector((q.x * 2, q.y * 6, q.z * 2)))), .07, .05, "gum_bark")
timber(log, [Vector((lx + .6, ly + .34, lz + .30)), Vector((lx + .85, ly + .66, lz + .20)), Vector((lx + 1.2, ly + .88, lz + .38))], [.07, .05, .03], 9, 3, lambda q: "#b5a893", .06, .08, "gum_bark")
for t in (-.42, .30):
    r.spot("seat", (lx + t, ly + .50, lz + t * .5 + .02), (0, -30, 0), name="log seat")

# -- the lookout --------------------------------------------------------------------------------------------------------------------
tx, tz = TOP
high = top_of(tx, tz)
bench = r.part("lookout_bench", solid=True, lm=.8, touch=dict(sounds=["wood_0"], volume=.3), smooth_angle=60)
BX, BZ, BYAW = tx + .75, tz - .85, -14
m = place((BX, 0, BZ), (0, BYAW, 0))
by = top_of(BX, BZ) + .40
half = [(-.76, 0), *[(math.cos(a) * .0 + x_, y_) for x_, y_, a in ((-.76, -.05, 0), (.76, -.05, 0), (.76, 0, 0))]]
arc = [(math.cos(math.pi + math.pi * k / 9) * .19, math.sin(math.pi + math.pi * k / 9) * .13) for k in range(10)]
bench.loft([[tuple(m @ Vector((x_, by + (b_ if b_ < -.001 else 0) + .012 * math.sin(x_ * 4), a_ * w))) for a_, b_ in arc] for x_, w in ((-.80, .94), (-.4, 1.02), (0, 1), (.4, 1.04), (.80, .95))], "weathered", colour=lambda q: mix("#fff5e4", "#cdbfa8", .5 + noise.noise(q * 5)), soft=False, spin_uv=90)
for s in (-.52, .52):
    q = m @ Vector((s, 0, 0))
    g = top_of(q.x, q.z)
    bench.cyl(.13, by - .10 - g + .08, (q.x, g - .08, q.z), "gum_bark", r2=.12, seg=12, colour="#c9b9a2")
for s in (-.36, .36):
    q = m @ Vector((s, 0, .02))
    r.spot("seat", (q.x, by + .015, q.z), (0, BYAW, 0), name="lookout seat")
# Everybody who gets here adds a stone.
cx_, cz_ = tx - 1.55, tz - .35
cairn = r.part("cairn", (cx_, top_of(cx_, cz_) - .01, cz_), swing=dict(stands=True, sounds=["thud_1", "tink_0"], volume=.35, stiffness=80, damping=2.2, push=6, limit=3, radius=.24, at_local=[0, .22, 0]), lm=0, smooth_angle=70)
h_ = 0
for k, s in enumerate((.17, .145, .12, .095, .075, .05, .032)):
    cairn.rock(s, (rng.uniform(-.018, .018), h_ + s * .40, rng.uniform(-.018, .018)), "granite", (1.15, .52, 1.0), .16, 3 if k < 3 else 2, colour=mix("#c9bca6", "#94897a", rng.random()), soft_to=80)
    h_ += s * .82
# A tree that died standing, and who sits in it.
stag = r.part("stag", solid=True, lm=.6, smooth_angle=60)
gx, gz = 14.9, -11.5
gh = on(gx, gz)
pale = lambda q: mix("#efe8da", "#a79d90", .5 + 1.0 * noise.noise(Vector((q.x * 5, q.y * 1.2, q.z * 5))))
timber(stag, [(gx, gh - .15, gz), (gx - .08, gh + 1.0, gz + .05), (gx - .02, gh + 2.2, gz + .12), (gx - .25, gh + 3.3, gz + .05)], [.17, .13, .10, .035], 11, 4, pale)
PERCH = [Vector((gx - .05, gh + 1.75, gz + .10)), Vector((gx - .55, gh + 2.10, gz + .42)), Vector((gx - 1.10, gh + 2.16, gz + .62)), Vector((gx - 1.55, gh + 2.42, gz + .72))]
timber(stag, PERCH, [.070, .050, .036, .014], 8, 4, pale)
timber(stag, [(gx - .02, gh + 2.2, gz + .12), (gx + .4, gh + 2.75, gz - .12), (gx + .55, gh + 3.3, gz - .05)], [.06, .04, .012], 7, 3, pale)
timber(stag, [(gx - .60, gh + 2.11, gz + .43), (gx - .66, gh + 2.5, gz + .35), (gx - .9, gh + 2.8, gz + .42)], [.032, .022, .007], 6, 3, pale)

# -- who lives here -----------------------------------------------------------------------------------------------------------------


def hoops(m, spine, n):
    """Ovals along a line: each (point, half width, half height), square to the way the line goes there."""
    out = []
    for i, (c, a, b_) in enumerate(spine):
        c = Vector(c)
        d = (Vector(spine[min(i + 1, len(spine) - 1)][0]) - Vector(spine[max(i - 1, 0)][0])).normalized()
        side = Vector((1, 0, 0))
        up = side.cross(d) * -1
        out.append([tuple(m @ (c + side * math.sin(TAU * k / n) * a + up * math.cos(TAU * k / n) * b_)) for k in range(n)])
    return out


wx, wz = GLADE[0] - .4, GLADE[1]
wy = on(wx, wz)
w = r.part("wombat", (wx, wy, wz), swing=dict(stands=True, sounds=["rustle_0", "cloth_0"], volume=.3, stiffness=46, damping=2.4, push=16, limit=7, radius=.5, at_local=[0, .3, 0], burst="dust", count=5), lm=0, smooth_angle=80)
m = place((0, 0, 0), (0, 58, 0))
back_ = m.inverted()


def FUR(q):
    p_ = back_ @ q
    c = mix("#6f5a47", "#b59c7d", ease(.15 + q.y * 1.5 + .55 * noise.noise(Vector((p_.x * 7, p_.y * 7, p_.z * 3)))))
    c = mix(c, "#8f7a66", ease((p_.z - .42) / .1) * .6)
    return mix(c, "#4d3d31", ease((.16 - q.y) / .14) * .7)


w.loft(hoops(m, [((0, .24, -.515), .035, .035), ((0, .255, -.50), .115, .115), ((0, .272, -.455), .180, .172), ((0, .285, -.36), .228, .212), ((0, .290, -.20), .250, .232), ((0, .287, 0), .252, .232), ((0, .287, .17), .232, .215),
                 ((0, .294, .29), .200, .188), ((0, .300, .38), .172, .166), ((0, .300, .46), .166, .154), ((0, .288, .54), .156, .134), ((0, .270, .61), .134, .109), ((0, .256, .655), .102, .082), ((0, .250, .685), .066, .054), ((0, .250, .697), .02, .02)], 22), "wombat_fur", colour=FUR)
for s in (-1, 1):
    for z_, out_ in ((-.33, .150), (.215, .140)):               # short legs that come out of a shoulder and a ham, broad feet, long claws
        ham = 1.18 if z_ < 0 else 1.0
        w.loft([[tuple(m @ Vector((s * out_ * k_ + math.cos(TAU * i / 14) * a_, y_ + .02 * math.sin(TAU * i / 14 + (0 if z_ < 0 else 3)) * (y_ > .1), z_ + dz + math.sin(TAU * i / 14) * b_))) for i in range(14)]
                for y_, a_, b_, dz, k_ in ((.004, .056, .074, .024, 1), (.018, .068, .088, .022, 1), (.045, .068, .084, .016, 1), (.085, .064, .070, .002, 1), (.135, .076 * ham, .084 * ham, -.006, .97), (.195, .090 * ham, .108 * ham, -.010, .90), (.26, .092 * ham, .116 * ham, -.008, .84), (.33, .070, .096, 0, .78), (.38, .030, .05, 0, .70))],
               "wombat_fur", colour=lambda q: mix("#4b3a2b", FUR(q), ease((q.y - .03) / .17)))
        for c in (-1, 0, 1):
            w.tube([m @ Vector((s * out_ + c * .032, .026, z_ + .10)), m @ Vector((s * out_ + c * .036, .018, z_ + .128)), m @ Vector((s * out_ + c * .038, .004, z_ + .145))], [.010, .008, .002], "feather", 6, colour="#2e2622")
    ear = m @ place((s * .105, .425, .435), (-18, s * 24, -s * 20))
    w.loft([[tuple(ear @ Vector((math.cos(TAU * i / 12) * a_, y_, math.sin(TAU * i / 12) * b_ + dz))) for i in range(12)] for y_, a_, b_, dz in ((-.02, .046, .026, 0), (.012, .049, .021, 0), (.032, .044, .015, .002), (.048, .031, .010, .004), (.057, .014, .006, .005))], "wombat_fur", colour=lambda q: mix("#6a5543", "#9c8468", noise.noise(q * 20) * .5 + .3))
    w.ball(.0150, tuple(m @ Vector((s * .129, .334, .578))), "shell", (.8, 1, 1), 12, colour="#120d0b")
    w.ball(.024, tuple(m @ Vector((s * .118, .336, .570))), "wombat_fur", (.8, 1, 1), 12, colour="#4a3a2e")
nose = lambda q: mix("#2b221e", "#4a3b33", .5 + noise.noise(q * 40))
w.loft([[tuple(m @ Vector((math.cos(TAU * i / 14) * a_, .272 + math.sin(TAU * i / 14) * b_ * (.75 if math.sin(TAU * i / 14) < 0 else 1), z_))) for i in range(14)] for z_, a_, b_ in ((.655, .055, .040), (.688, .052, .036), (.704, .040, .026), (.709, .018, .010))], "shell", colour=nose)
for s in (-1, 1):
    w.ball(.008, tuple(m @ Vector((s * .022, .268, .7025))), "feather", (1, .7, .5), 8, (0, 58, 0), colour="#0b0807")
# Its front door, dug out from under a rock.
bx, bz = GLADE[0] - 2.0, GLADE[1] - 1.5
burrow = r.part("burrow", smooth_angle=80)
m = place((bx, on(bx, bz), bz), (0, 48, 0))


# From the dark end out: how wide, how high and how far forward each hoop is, over the roof of it and along the floor. Over the top it is the
# bank it was dug into; along the bottom, what came out of it, trodden flat.
ROOF = ((.10, .13, -1.10), (.21, .23, -.72), (.26, .30, -.34), (.275, .325, -.10), (.30, .345, .0), (.37, .40, .035), (.52, .47, -.03), (.82, .52, -.30), (1.14, .36, -.74), (1.44, -.12, -1.15))
APRON = ((.10, .05, -1.10), (.21, .045, -.72), (.26, .04, -.34), (.275, .04, -.10), (.33, .045, .06), (.44, .06, .24), (.60, .075, .47), (.80, .06, .76), (.98, .02, 1.05), (1.10, -.07, 1.30))


def burrow_ring(k, i, n=36):
    a = TAU * i / n
    s, c = math.sin(a), math.cos(a)
    (w0, h0, z0), (w1, h1, z1) = ROOF[k], APRON[k]
    roof = ease((c + .16) / .46)
    up = lerp(h1, h0 * max(0, c) ** .55 - (.07 if k > 6 else 0), roof)
    up = max(up, .035) if k < 6 else up
    q = m @ Vector((s * lerp(w1, w0, roof), 0, lerp(z1, z0, roof)))
    loose_ = (0, 0, .006, .012, .02, .035, .055, .08, .08, .05)[k] * (.45 + .55 * roof)
    p_ = Vector((q.x, up, q.z))
    q += Vector((noise.noise(p_ * 3.1), 0, noise.noise(p_ * 3.1 + Vector((9, 0, 0))))) * loose_
    return q.x, on(q.x, q.z) + up + loose_ * (noise.noise(p_ * 2.6) + .7 * noise.noise(p_ * 6.5)), q.z


def dug(q):
    q = Vector(q)
    p_, up = m.inverted() @ q, q.y - on(q.x, q.z)
    c = mix(mix("#dfc091", "#b08c5e", .5 + noise.noise(q * 3)), "#8a6540", .55 * ease((.16 - abs(p_.z - .02)) / .12) * ease((up - .08) / .15))      # damp, where it is cut
    c = mix(c, sand_colour(q), ease((math.hypot(p_.x, p_.z) - .42) / .40))
    return mix(c, "#120c08", ease((-.02 - p_.z) / .5) if abs(p_.x) < .31 and up < .37 else 0)


pts = [[burrow_ring(k, i) for i in range(36)] for k in range(10)]
flat = [q for ring in pts for q in ring]
burrow.mesh(flat, [(k * 36 + i, k * 36 + (i + 1) % 36, (k + 1) * 36 + (i + 1) % 36, (k + 1) * 36 + i) for k in range(9) for i in range(36)], "beach_sand", closed=False, _round=True, colour=dug)
if sum(g.normal.dot(Vector((0, 1, 0))) for g in burrow.bm.faces if (burrow.bm.normal_update() or True) and g.calc_center_median().y > on(bx, bz) + .40) < 0:
    bmesh.ops.reverse_faces(burrow.bm, faces=burrow.bm.faces[:])
bank_ = BVHTree.FromBMesh(burrow.bm)
for g in burrow.bm.faces:                         # leaves have come down on it since
    c = g.calc_center_median()
    p_ = m.inverted() @ c
    if p_.z + .22 * noise.noise(c * 3.3) < -.09 and (abs(p_.x) > .33 or c.y - on(c.x, c.z) > .36) or abs(p_.x) > .72 and p_.z + .3 * noise.noise(c * 2.4) < .40:
        g.material_index = burrow._slot("litter")
        for l in g.loops:
            l[burrow.uv].uv = l.vert.co.x / 3.0, l.vert.co.z / 3.0
            l[burrow.col] = (*rgb(mix("#ffffff", "#c9b89c", ease(.45 + 1.3 * noise.noise(l.vert.co * .45)))), 0)
own = random.Random(12)
for k in range(7):                                # roots, that it had to go round
    x_, lean_ = -.21 + .07 * k + own.uniform(-.02, .02), own.uniform(-.07, .07)
    line = [m @ Vector(q) for q in ((x_, .43, -.02), (x_ + lean_ * .4, .40 - abs(x_) * .3, .085), (x_ + lean_, .30 - abs(x_) * .35, .095), (x_ + lean_ * 2.2, .23 - abs(x_) * .4 - own.uniform(0, .07), .045 + own.uniform(0, .05)))]
    burrow.tube([q + UP * on(q.x, q.z) for q in line], [.012, .010, .007, .002], "old_bark", 5, caps=False, colour="#8f7458")
for x_, z_, s_ in ((-.50, -.12, .34), (.30, -.20, .30), (.62, -.16, .38), (-.18, -.30, .26), (-.86, .05, .30)):
    q = m @ Vector((x_, 0, z_))
    hit = bank_.ray_cast(Vector((q.x, 20, q.z)), Vector((0, -1, 0)))[0]
    for k in range(3):
        a = math.radians(60 * k + 40 * x_)
        spray(HEATH, hit - UP * .03, (own.uniform(-.25, .25), 1, own.uniform(-.25, .25)), (math.sin(a), 0, math.cos(a)), s_, s_ * 1.25, SPINIFEX, "#7f8660", "#e9e6b4", .10, 1.0, 1)


def toes(p, m, at, long, thick, colour, spread=28, many=3, back=False):
    for k in range(many):
        a = math.radians((k - (many - 1) / 2) * spread)
        tip = Vector(at) + Vector((math.sin(a), 0, math.cos(a))) * long
        p.tube([m @ Vector(at), m @ (Vector(at).lerp(tip, .55) + Vector((0, thick * .4, 0))), m @ (tip - Vector((0, thick * .3, 0)))], [thick, thick * .9, thick * .35], "feather", 6, colour=colour)
    if back:
        p.tube([m @ Vector(at), m @ (Vector(at) + Vector((0, 0, -long * .6)))], [thick, thick * .4], "feather", 6, colour=colour)


def rosella(name, at, yaw):
    """Red, with blue cheeks and shoulders, and a long blue tail. Thirty-six centimetres."""
    p = r.part(name, at, swing=dict(stands=True, sounds=["rosella_0", "rosella_1"], volume=.3, stiffness=60, damping=1.6, push=30, limit=22, radius=.16, at_local=[0, .1, 0], burst="petals", burstcolour="#b3242e", count=2), lm=0, smooth_angle=80)
    m = place((0, 0, 0), (0, yaw, 0))
    red = lambda q: mix("#cf2a35", "#8a1722", max(0, min(1, .5 - (q.y - .1) * 4)))
    p.loft(hoops(m, [((0, .040, -.085), .008, .008), ((0, .056, -.060), .026, .024), ((0, .080, -.030), .038, .036), ((0, .108, .002), .043, .042), ((0, .138, .022), .038, .037), ((0, .162, .032), .029, .029), ((0, .180, .040), .029, .029), ((0, .200, .046), .026, .025), ((0, .213, .048), .013, .011), ((0, .216, .048), .002, .002)], 14), "feather", colour=red)
    p.loft([[tuple(m @ Vector((math.cos(TAU * i / 8) * a, y_ + math.sin(TAU * i / 8) * a * 1.1, z_))) for i in range(8)] for y_, z_, a in ((.188, .066, .012), (.186, .078, .010), (.180, .086, .006), (.171, .087, .001))], "shell", colour="#d8d0c0")
    for s in (-1, 1):
        p.ball(.014, tuple(m @ Vector((s * .020, .174, .056))), "feather", (.7, .9, 1), 10, (0, yaw, 0), colour="#2b57c4")
        p.ball(.0042, tuple(m @ Vector((s * .0238, .196, .058))), "shell", seg=8, colour="#0c0a0a")
        wing = m @ place((s * .038, .100, -.012), (-52, s * 4, 0))
        p.loft([[tuple(wing @ Vector((s * math.cos(TAU * i / 10) * .012 * k, math.sin(TAU * i / 10) * .034 * k, z_))) for i in range(10)] for z_, k in ((.062, .15), (.045, .8), (.0, 1.0), (-.05, .75), (-.095, .3), (-.11, .05))],
               "feather", colour=lambda q, s=s: mix("#17151c", "#3a63c8", ease(.55 + 1.6 * noise.noise(q * 55))) if (m.inverted() @ q).y < .125 else "#2c57c0")
        p.tube([m @ Vector((s * .014, .070, .012)), m @ Vector((s * .015, .030, .020)), m @ Vector((s * .015, .006, .018))], [.007, .004, .004], "feather", 6, colour="#6a625c")
        toes(p, m, (s * .015, .006, .018), .022, .0036, "#6a625c", 34, 2, True)
    p.sheet(lambda u, v: m @ Vector(((u - .5) * (.034 + .014 * v), .052 - .100 * v - .010 * abs(u - .5) * 2, -.068 - .150 * v)), 4, 5, "feather", thick=.004, colour="#2c55b8")


rosella("rosella", (lx + 1.18, ly + .868 + .024, lz + .372), -70)
rosella("rosella_2", (-2.5, top_of(-2.5, 6.0) + .002, 6.0), 165)


def cockatoo(at, yaw):
    """Sulphur-crested: half a metre of white bird that knows what it thinks of you."""
    p = r.part("cockatoo", at, swing=dict(stands=True, sounds=["cockatoo_0", "cockatoo_1"], volume=.4, stiffness=50, damping=1.5, push=26, limit=18, radius=.24, at_local=[0, .2, 0], burst="petals", burstcolour="#fff8dc", count=4), lm=0, smooth_angle=80)
    m = place((0, 0, 0), (0, yaw, 0))
    inv = m.inverted()

    def white(q):
        p_ = inv @ q
        fluff = noise.noise(Vector((p_.x * 60, p_.y * 26, p_.z * 60)))
        return mix(mix("#fdfbf2", "#cfcdc6", ease(.35 - p_.y * 1.2 + .5 * fluff)), "#fff0b0", ease((p_.y - .33) / .05) * ease((.10 - abs(p_.z - .06)) / .08) * .35)
    p.loft(hoops(m, [((0, .035, -.095), .012, .010), ((0, .060, -.072), .040, .034), ((0, .100, -.040), .062, .056), ((0, .150, -.008), .073, .068), ((0, .205, .014), .070, .066), ((0, .250, .026), .056, .055), ((0, .285, .034), .046, .047),
                     ((0, .315, .044), .045, .047), ((0, .342, .052), .044, .046), ((0, .366, .056), .035, .036), ((0, .380, .056), .018, .018), ((0, .384, .056), .003, .003)], 18), "feather", colour=white)
    # The bill, deep and hooked, most of it upper half.
    p.loft([[tuple(m @ Vector((math.cos(TAU * i / 12) * a, y_ + math.sin(TAU * i / 12) * b_, z_))) for i in range(12)] for y_, z_, a, b_ in ((.330, .084, .021, .025), (.329, .102, .018, .023), (.319, .118, .013, .018), (.303, .125, .008, .012), (.288, .122, .003, .005))], "shell", colour=lambda q: mix("#3a393b", "#5b595a", .5 + noise.noise(q * 50)))
    p.ball(.013, tuple(m @ Vector((0, .303, .094))), "shell", (1, .75, 1.1), 10, colour="#2f2e30")
    for s in (-1, 1):
        p.ball(.0105, tuple(m @ Vector((s * .0385, .343, .070))), "feather", (.45, 1, 1), 12, (0, yaw + s * 10, 0), colour="#c9d3da")
        p.ball(.0066, tuple(m @ Vector((s * .0425, .343, .0715))), "shell", (.7, 1, 1), 10, colour="#0d0a0a")
        wing = m @ place((s * .064, .175, -.026), (-62, s * 6, s * 3))
        for k, (l_, w_, o_) in enumerate(((.150, .062, 0), (.125, .050, .006), (.085, .038, .011))):              # coverts over primaries over the wing itself
            p.loft([[tuple(wing @ Vector((s * (o_ + math.cos(TAU * i / 12) * .013 * q_), .012 * k + math.sin(TAU * i / 12) * w_ * q_, .085 + z_ * l_))) for i in range(12)] for z_, q_ in ((0, .1), (-.12, .62), (-.5, 1.0), (-1.0, .86), (-1.35, .42), (-1.50, .06))], "feather", colour=white)
        p.tube([m @ Vector((s * .026, .072, .000)), m @ Vector((s * .027, .030, .010)), m @ Vector((s * .027, .008, .010))], [.020, .009, .008], "feather", 8, colour=lambda q: mix("#55565a", "#f2efe6", ease((q.y - .035) / .02)))
        toes(p, m, (s * .027, .007, .010), .038, .0060, "#5a5b60", 36, 2, True)
    # The crest: six feathers, each curling forward at the tip.
    for k in range(6):
        t = k / 5
        root = Vector((0, .383 - .012 * t * t * 3, .074 - .046 * t))
        long = .078 + .050 * math.sin(math.pi * (.25 + .6 * t))
        pts = [root + Vector((0, math.sin(a) * long * v, 0)) + Vector((0, 0, -math.cos(a) * long * v + .040 * v ** 3)) for v, a in ((0, 1.4 - .75 * t), (.4, 1.35 - .75 * t), (.75, 1.35 - .7 * t), (1.0, 1.45 - .7 * t))]
        for s in (-1, 1):
            q_ = [m @ (a + Vector((s * .0035 * (1 + 2 * i / 3), 0, 0))) for i, a in enumerate(pts)]
            p.tube(q_, [.0055, .0075, .0065, .0015], "feather", 6, colour="#f3d13c")
    p.sheet(lambda u, v: m @ Vector(((u - .5) * (.055 + .040 * v), .052 - .135 * v - .012 * abs(u - .5) * 2, -.080 - .062 * v)), 5, 4, "feather", thick=.006, colour=white)


q = PERCH[1].lerp(PERCH[2], .75)
cockatoo((q.x, q.y + .034, q.z), -52)


def penguin(name, at, yaw, look=0.0, k=1.0):
    """A little penguin: thirty-three centimetres, the smallest there is, and the only blue one."""
    p = r.part(name, at, swing=dict(stands=True, sounds=["peep_0", "peep_1"], volume=.3, stiffness=42, damping=1.4, push=24, limit=16, radius=.18 * k, at_local=[0, .17 * k, 0], burst="drops", count=3), lm=0, smooth_angle=80)
    m = place((0, 0, 0), (0, yaw, 0), k)
    head = m @ place((0, .262, .010), (0, look, 0)) @ place((0, -.262, -.010))
    inv, hin = m.inverted(), head.inverted()

    def coat(q, face=False):
        p_ = (hin if face else inv) @ q
        a = abs(math.atan2(p_.x, p_.z - .004))
        edge = 1.12 if p_.y < .215 else lerp(1.12, .80, ease((p_.y - .215) / .05))
        front = ease((edge - a) / .16) * (1 if p_.y < .268 else ease((.283 - p_.y) / .012))
        blue = mix("#3d5f88", "#6f93b5", ease(.5 + 1.2 * noise.noise(Vector((p_.x * 70, p_.y * 60, p_.z * 70)))))
        blue = mix(blue, "#8f9fae", ease((.05 - abs(p_.y - .283)) / .04) * ease((a - .5) / .4) * ease((1.9 - a) / .5) * .5)            # grey about the eye
        return mix(blue, "#f4f3ee", front)
    ring = lambda m_, y_, a, b_, z_, n=20: [tuple(m_ @ Vector((math.sin(TAU * i / n) * a, y_, z_ + math.cos(TAU * i / n) * b_))) for i in range(n)]
    p.loft([ring(m, .020, .016, .016, -.012), ring(m, .028, .044, .042, -.008), ring(m, .050, .062, .061, -.002), ring(m, .085, .071, .070, .004), ring(m, .125, .073, .071, .007), ring(m, .165, .068, .065, .007), ring(m, .200, .058, .055, .006), ring(m, .228, .047, .046, .006), ring(m, .250, .041, .041, .008)], "feather", colour=coat)
    p.loft([ring(head, .243, .041, .041, .007), ring(head, .262, .040, .042, .011), ring(head, .282, .040, .045, .016), ring(head, .302, .036, .042, .017), ring(head, .318, .026, .032, .015), ring(head, .328, .013, .017, .012), ring(head, .331, .002, .002, .011)], "feather", colour=lambda q: coat(q, True))
    p.loft([[tuple(head @ Vector((math.cos(TAU * i / 10) * a, y_ + math.sin(TAU * i / 10) * b_, z_))) for i in range(10)] for y_, z_, a, b_ in ((.284, .050, .0115, .0125), (.283, .066, .0090, .0105), (.281, .082, .0065, .0085), (.277, .094, .0040, .0060), (.269, .098, .0010, .0020))], "shell", colour=lambda q: mix("#2a2b2f", "#4d4a4b", ease(.4 + noise.noise(q * 60))))
    for s in (-1, 1):
        p.ball(.0058, tuple(head @ Vector((s * .0355, .296, .036))), "feather", (.6, 1, 1), 10, colour="#b9c6cc")
        p.ball(.0044, tuple(head @ Vector((s * .0388, .296, .0372))), "shell", (.7, 1, 1), 8, colour="#0b0a0c")
        fin = m @ place((s * .062, .192, .002), (10, 0, s * 17))
        p.loft([[tuple(fin @ Vector((s * math.sin(TAU * i / 12) * .0055 * th, y_, z_ + math.cos(TAU * i / 12) * w_))) for i in range(12)] for y_, w_, z_, th in ((.012, .010, .004, 1), (.0, .018, .002, 1.3), (-.030, .0215, -.004, 1.2), (-.068, .0190, -.010, 1.0), (-.098, .0120, -.017, .8), (-.114, .0030, -.023, .4))],
               "feather", colour=lambda q, fin=fin: mix("#46688f", "#f1f1ee", ease((-.011 - (fin.inverted() @ q).z + (fin.inverted() @ q).y * .1) / .005)))
        p.ball(.017, tuple(m @ Vector((s * .032, .012, .018))), "feather", (1, .6, 1.3), 10, (0, yaw, 0), colour="#e9ddd4")
        toes(p, m, (s * .032, .008, .026), .034, .0062, "#e4d3c9", 24, 3)
    p.loft([[tuple(m @ Vector((math.cos(TAU * i / 8) * a, y_ + math.sin(TAU * i / 8) * .006, z_))) for i in range(8)] for y_, z_, a in ((.045, -.055, .026), (.026, -.076, .018), (.012, -.090, .006))], "feather", colour="#3f5a7c")


# -- the pool ---------------------------------------------------------------------------------------------------------------------
# Behind the two big rocks: a shelf the tide leaves full, and whoever comes ashore there.
NX, NZ = NOOK
SHELF = SEA + .056 * (shore(NX) - NZ) + .19
WATER = SHELF - .055


def basin(x, z):
    """How far inside the edge of the pool, in metres or so."""
    a = math.atan2(x - NX, z - NZ)
    return 1.02 + .16 * math.sin(a * 2 + 1) + .11 * math.sin(a * 3) + .07 * math.sin(a * 7 + 2) - math.hypot((x - NX) * 1.12, z - NZ)


def shelf(x, z):
    d = basin(x, z)
    lip = SHELF + .045 * noise.noise(Vector((x * 1.6, z * 1.6, 7))) + .020 * noise.noise(Vector((x * 5, z * 5, 7)))
    lip -= .52 * ease((-.36 - d) / .44)                                  # and away under the sand
    return lip - (.33 + .07 * noise.noise(Vector((x * 3, z * 3, 1)))) * ease((d + .02) / .52) + .03 * noise.noise(Vector((x * 9, z * 9, 3))) * ease(d * 4)


def rock_pool(q):
    d = basin(q.x, q.z)
    c = mix("#b9ab95", "#8f8270", .5 + noise.noise(q * 3))
    c = mix(c, "#6a6a45", ease((d + .20) / .14) * ease((noise.noise(q * 5) + .35) / .3) * .8)            # weed at the edge
    inside = ease((d - .02) / .12)
    floor = mix("#d49aa6", "#8f5c70", .5 + 1.2 * noise.noise(q * 7))                                      # pink, as coralline weed is
    floor = mix(floor, "#d9cba6", ease((d - .52) / .22) * ease((noise.noise(q * 2.5) + .3) / .3))         # with sand in the bottom
    return mix(c, floor, inside)


pool = r.part("rock_shelf", solid=True, lm=1.2, smooth_angle=70)
pool.sheet(lambda u, v: (lambda x, z: (x, shelf(x, z), z))(NX + (u - .5) * 3.7, NZ + (v - .5) * 3.7), 38, 38, "granite", colour=rock_pool)
gone = [g for g in pool.bm.faces if all(v.co.y < on(v.co.x, v.co.z) - .03 or any(t.holds(v.co) for t in Tor.all) for v in g.verts)]
bmesh.ops.delete(pool.bm, geom=gone, context="FACES")
# It ends inside the lip, or it would hang out over the sand where that falls away.
edge_of = lambda a: (basin(NX + math.sin(a) * .01, NZ + math.cos(a) * .01) + .20) / math.hypot(math.sin(a) * 1.12, math.cos(a))
r.part("pool_water", (NX, WATER, NZ), water=dict(deep=.3, volume=.35, size=[1.7, .1, 1.8]), loose=True).sheet(
    lambda u, v: (lambda a, k: (math.sin(a) * k, 0, math.cos(a) * k))(TAU * u, v * edge_of(TAU * u)), 36, 2, "pool", uv_scale=(1, 1))
inside = lambda dx, dz: (NX + dx, shelf(NX + dx, NZ + dz), NZ + dz)


def sea_star(name, at, arms, size, colour, spots, yaw, web=.70):
    """web: how far out the skin between two arms comes. The eight-armed ones have short blunt arms, and are more of a biscuit."""
    p = r.part(name, (at[0], at[1] + size * .06, at[2]), grab=dict(name="Sea star", mass=.08, sounds=["splash_0"], home_after=40), loose=True, smooth_angle=80)
    n = arms * 8
    rows, table = [], {}
    for ring in (0, .24, .46, .66, .84, .95, 1.0, .90):
        row = []
        for i in range(n if ring else 1):
            a = TAU * i / n
            t = abs(((i / 8) + .5) % 1 - .5) * 2                   # 0 along an arm, 1 between two
            reach = web + (1 - web) * (1 - t ** 1.7) * (.97 + .06 * noise.noise(Vector((i // 8 * 3.1, size * 90, 0))))
            plump = .30 * math.sqrt(max(0, 1 - ring ** 2.2)) * (1 - .30 * t * t * ease((ring - .30) / .5)) + .014 * noise.noise(Vector((math.sin(a) * ring * 9, size * 50, math.cos(a) * ring * 9)))
            q = Vector((math.sin(a) * ring * reach, plump if ring < 1 else 0, math.cos(a) * ring * reach)) * size
            if len(rows) == 7:                                      # and in underneath
                q.y = -.035 * size
            row.append(q)
            fleck = noise.noise(Vector((math.sin(a) * ring * reach * 6.5, size * 70, math.cos(a) * ring * reach * 6.5)))
            c = mix(colour, spots, ease((fleck + .10) / .16) * (.35 + .65 * ring))
            table[tuple(q)] = mix(mix(c, "#2c2320", .35 * ease((.3 - ring) / .3)), "#f0d9b8", (.40 * ease((ring - .80) / .15) if len(rows) < 7 else .7))
        rows.append(row)
    pts = [q for row in rows for q in row]
    faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for k in range(6):
        faces += [(1 + k * n + i, 1 + (k + 1) * n + i, 1 + (k + 1) * n + (i + 1) % n, 1 + k * n + (i + 1) % n) for i in range(n)]
    faces.append(tuple(1 + 6 * n + i for i in range(n))[::-1])
    turn = place((0, 0, 0), (0, yaw, 0))
    table = {tuple(turn @ Vector(k)): v for k, v in table.items()}
    p.mesh([turn @ q for q in pts], faces, "shell", _round=True, colour=lambda q: table.get(tuple(q)) or min(table.items(), key=lambda kv: (Vector(kv[0]) - q).length)[1])


sea_star("sea_star", inside(-.36, .32), 8, .082, "#4f7f8c", "#d98a4a", 10)
sea_star("sea_star_2", inside(.42, .10), 8, .070, "#c98a56", "#3f8f8a", 40)
sea_star("sea_star_3", inside(.04, -.52), 5, .090, "#b0522f", "#e0a060", 25, .40)
life = r.part("tide_life", touch=dict(sounds=["drip_0", "splash_0"], volume=.25, burst="bubbles", count=6, size=[1.8, .4, 1.8], at_local=[NX, WATER - .1, NZ]), lm=0, smooth_angle=70)
for dx, dz, s in ((-.66, -.10, .034), (-.60, .02, .026), (.64, -.36, .036), (.20, .70, .030), (.30, .66, .022)):        # waratah anemones, open
    x, y, z = inside(dx, dz)
    life.lathe([(s, -.01), (s * 1.05, s * .3), (s * .95, s * .8), (s * .55, s * 1.0), (0, s * .8)], (x, y, z), "shell", 12, colour="#8f1f24")
    for k in range(14):
        a, out = k * 2.39996, .55 + .45 * (k % 3) / 2
        d = Vector((math.sin(a) * out, .85, math.cos(a) * out))
        o = Vector((x, y + s * .85, z)) + Vector((d.x, 0, d.z)) * s * .7
        life.tube([o, o + d * s * .55, o + d * s * .85 + Vector((d.x, -.2, d.z)) * s * .35], [s * .13, s * .11, s * .04], "shell", 4, caps=False, colour="#c93a35")
for dx, dz in ((-.12, .60), (.02, .66), (.56, .36)):                       # urchins
    x, y, z = inside(dx, dz)
    life.ball(.030, (x, y + .014, z), "shell", (1, .7, 1), 12, colour="#4a2350")
    for k in range(28):
        up = 1 - (k + .5) / 28 * 1.15
        a, q_ = k * 2.39996, math.sqrt(max(0, 1 - up * up))
        d = Vector((math.sin(a) * q_, up, math.cos(a) * q_))
        life.tube([Vector((x, y + .014, z)) + d * .024, Vector((x, y + .014, z)) + d * rng.uniform(.052, .064)], [.0022, .0005], "shell", 3, caps=False, colour=mix("#6b3a78", "#a06ab0", rng.random()))
for k in range(9):                                                          # Neptune's necklace, on the rim of it
    a = TAU * k / 9 + rng.uniform(-.2, .2)
    q = Vector((NX + math.sin(a) * .98, 0, NZ + math.cos(a) * 1.0))
    for j in range(2):
        b_, p_ = a + rng.uniform(-1.4, 1.4) + math.pi, q.copy()
        for i in range(6):
            p_ += Vector((math.sin(b_), 0, math.cos(b_))) * .019
            b_ += rng.uniform(-.5, .5)
            life.ball(.0095 * rng.uniform(.8, 1.1), (p_.x, max(shelf(p_.x, p_.z), WATER - .02) + .008, p_.z), "shell", seg=4, colour=mix("#7f7a3a", "#a9a254", rng.random()))
for k in range(26):                                                         # limpets and winkles
    a = rng.uniform(0, TAU)
    x, z = NX + math.sin(a) * rng.uniform(1.0, 1.35), NZ + math.cos(a) * rng.uniform(1.0, 1.35)
    if not any(t.holds(Vector((x, shelf(x, z) + .02, z)), 1.02) for t in Tor.all):
        s = rng.uniform(.010, .021)
        life.lathe([(s, -.003), (s * .62, s * .42), (0, s * .72)], (x, shelf(x, z), z), "shell", 8, (rng.uniform(-8, 8), 0, rng.uniform(-8, 8)), caps=False, colour=rng.choice(("#d9ccb2", "#8a8f9c", "#b59a7a", "#6f7684")))
fish = r.part("minnows", (NX, WATER - .13, NZ), idle=dict(spin=9, bob=[0, .012, 0], period=5), loose=True, smooth_angle=80)
for k in range(5):
    a, out = .5 * k + .3 * (k % 2), .30 + .05 * k
    mf = place((math.sin(a) * out, -.015 * (k % 3), math.cos(a) * out), (0, math.degrees(a) + 90, 0))
    fish.loft(hoops(mf, [((0, 0, .030), .001, .002), ((0, 0, .022), .0040, .0060), ((0, 0, .008), .0052, .0084), ((0, 0, -.010), .0036, .0060), ((0, 0, -.024), .0014, .0026), ((0, 0, -.036), .0008, .0090)], 8), "shell", colour=lambda q: "#4a5a50" if q.y > -.014 else "#c9d6cf")
penguin("little_penguin", (NX + 1.02, shelf(NX + 1.02, NZ - .98) - .004, NZ - .98), 205, 24)
penguin("little_penguin_2", (NX + .62, shelf(NX + .62, NZ - 1.22) - .004, NZ - 1.22), 158, -20, .93)

# -- what people brought, and what they made of what the sea did -----------------------------------------------------------------------
FX, FZ = 7.5, 1.75
fy = on(FX, FZ)
fire = r.part("fire_ring", solid=True, lm=.8, smooth_angle=70, touch=dict(sounds=["stone_0", "stone_1", "stone_2"], volume=.4))
for k in range(10):
    a = TAU * k / 10 + rng.uniform(-.08, .08)
    x, z = FX + math.sin(a) * .47, FZ + math.cos(a) * .47
    s = rng.uniform(.115, .15)
    fire.rock(s, (x, on(x, z) + s * .32, z), "granite", (1.2, .74, .95), .22, 2, (rng.uniform(-10, 10), math.degrees(a) + rng.uniform(-15, 15), rng.uniform(-10, 10)), colour=lambda q: mix("#cdbfa8", "#3f3833", ease((.50 - math.hypot(q.x - FX, q.z - FZ)) / .16) * .85), soft_to=80)
bmesh.ops.delete(fire.bm, geom=[g for g in fire.bm.faces if all(v.co.y < on(v.co.x, v.co.z) - .01 for v in g.verts)], context="FACES")
fire.sheet(lambda u, v: (lambda a, k: (FX + math.sin(a) * k, on(FX + math.sin(a) * k, FZ + math.cos(a) * k) + .022 + .035 * (1 - (k / .43) ** 2) + .012 * noise.noise(Vector((math.sin(a) * k * 9, math.cos(a) * k * 9, 1))), FZ + math.cos(a) * k))(TAU * u, v * .43), 20, 5, "beach_sand",
           colour=lambda q: mix("#8b8580", "#2c2725", ease(.5 + 1.6 * noise.noise(q * 11))))
charred = lambda q: mix("#cbbfae", "#171310", ease((.33 - math.hypot(q.x - FX, q.z - FZ)) / .12 + .4 * noise.noise(q * 14)))
for k in range(6):
    a = TAU * k / 6 + rng.uniform(-.2, .2)
    o = Vector((math.sin(a), 0, math.cos(a)))
    s = rng.uniform(.027, .040)
    timber(fire, [Vector((FX, fy + .035, FZ)) + o * rng.uniform(.33, .40), Vector((FX, fy + .19, FZ)) + o * .16 + o.cross(UP) * .02, Vector((FX, fy + .37 + .02 * k, FZ)) - o * .05], [s, s * .9, s * .55], 8, 2, charred)
r.spot("flame", (FX, fy + .07, FZ), size=[.42, .58, .42], out=True, light=dict(colour="#ff9a45", power=3.4, reach=5), name="camp fire")
seats = r.part("camp_logs", solid=True, lm=.8, touch=dict(sounds=["wood_0", "wood_1"], volume=.35, size=[3.2, .5, 2.4], at_local=[7.5, fy + .2, 2.6]), smooth_angle=60)
for a, long, thick in ((-68, 1.5, .185), (28, 1.75, .20)):
    o = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
    c, t = Vector((FX, 0, FZ)) + o * 1.32, o.cross(UP)
    pts = [c + t * long * s + o * (.10 * (2 * s) ** 2) for s in (-.5, -.17, .17, .5)]
    pts = [q + UP * (on(q.x, q.z) + thick * .72) for q in pts]
    timber(seats, pts, [thick * .92, thick, thick * 1.02, thick * .80], 14, 4)
    timber(seats, [pts[2] + UP * thick * .5 + o * .05, pts[2] + UP * thick * 1.5 + o * .16, pts[2] + UP * thick * 1.9 + o * .30], [.045, .035, .018], 7, 2)
    for s in (-.30, .16):
        q = c + t * long * s
        r.spot("seat", (q.x, on(q.x, q.z) + thick * 1.70, q.z), (0, a + 180, 0), name="log by the fire")

# A roof of whatever the sea brought, leant against itself.
SX, SZ, SYAW = 9.75, -.55, -44
m = place((SX, 0, SZ), (0, SYAW, 0))


def at_(x, up, z):
    q = m @ Vector((x, 0, z))
    return Vector((q.x, on(q.x, q.z) + up, q.z))


hut = r.part("driftwood_shelter", solid=True, lm=.9, touch=dict(sounds=["wood_0", "wood_1", "creak_0"], volume=.4, size=[2.2, 1.6, 2.4], at_local=[SX, on(SX, SZ) + .9, SZ]), smooth_angle=60)
RIDGE = [at_(.05, 1.78, 1.22), at_(-.02, 1.62, .2), at_(.03, 1.25, -.9), at_(0, .55, -1.75)]
timber(hut, RIDGE, [.050, .062, .060, .045], 9, 4)
for s in (-1, 1):                       # two pairs of legs, crossed at the top
    timber(hut, [at_(s * .98, -.12, 1.12), at_(s * .50, .92, 1.10), at_(-s * .12, 1.98 + .06 * s, 1.02 + .05 * s)], [.062, .055, .035], 8, 3)
    timber(hut, [at_(s * .86, -.10, -.45), at_(s * .42, .80, -.44), at_(-s * .10, 1.62, -.40)], [.050, .045, .028], 7, 2)
    for k in range(12):                 # and the rest leaning on the ridge
        z_ = .98 - .222 * k + rng.uniform(-.05, .05)
        t = (1.22 - z_) / 2.97
        ridge = lerp(1.80, .62, max(0, t) ** 1.35)
        wide = lerp(1.04, .52, max(0, t))
        s_ = rng.uniform(.026, .044)
        foot = at_(s * (wide + rng.uniform(-.05, .08)), -.08, z_ + rng.uniform(-.06, .06))
        head_ = at_(-s * rng.uniform(.04, .16), ridge + rng.uniform(.08, .30), z_ + rng.uniform(-.05, .05))
        mid_ = foot.lerp(head_, .5) + Vector((rng.uniform(-.04, .04), rng.uniform(-.03, .05), rng.uniform(-.04, .04)))
        timber(hut, [foot, mid_, head_], [s_, s_ * .95, s_ * .55], 6, 2)
    lash = at_(0, 1.72, 1.12)
hut.tube([lash + Vector((math.cos(a) * .078, .012 * k_ * .3 - .03, math.sin(a) * .078)) for k_ in range(25) for a in (k_ * TAU / 8,)], .011, "towelling", 5, colour="#3d6f8f")          # tied with somebody's rope
for k in range(5):
    a, long = rng.uniform(-60, 60), rng.uniform(.5, .9)
    q = at_(rng.uniform(-1.7, -1.1) if k % 2 else rng.uniform(1.15, 1.7), 0, rng.uniform(-.6, 1.0))
    t = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))) * long / 2
    ends = [q - t, q, q + t]
    timber(hut, [Vector((e.x, on(e.x, e.z) + .03, e.z)) for e in ends], [.03, .035, .018], 7, 2)
c = at_(0, 0, .30)
rug_ = r.part("blanket", lm=.8, touch=dict(sounds=["cloth_0"], volume=.3))
STRIPE = ("#8f3b34", "#e9ddc4", "#2f5f6f", "#e9ddc4", "#c98f3f")


def woven(v, many):
    """Rows in pairs, a hair apart where one stripe ends and the next begins, or the colours would run."""
    j = round(v * (2 * many - 1))
    return (j + 1) // 2 / many + (.0012 if j % 2 == 0 else -.0012)


rug_.sheet(lambda u, v: (lambda q: (q.x, on(q.x, q.z) + .017 + .012 * abs(noise.noise(Vector((q.x * 3, q.z * 3, 4)))), q.z))(m @ Vector(((u - .5) * 1.05, 0, .10 + (woven(v, 20) - .5) * 1.75))), 5, 39, "towelling", thick=.012,
           colour=lambda q: STRIPE[int(((m.inverted() @ q).z - .10 + .875) / .0875 + 1e-6) % 5])
r.spot("seat", (c.x, c.y + .05, c.z), (0, SYAW, 0), name="under the driftwood", text="Out of the wind")


def rounded(w_, d_, rad, y, n=5):
    out = []
    for cx, cz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n):
            a = math.radians(a0 + 90 * i / (n - 1))
            out.append((cx * (w_ / 2 - rad) + math.cos(a) * rad, y, cz * (d_ / 2 - rad) + math.sin(a) * rad))
    return out


# The esky. Fifty litres, half of it ice.
EX, EZ, EYAW = 6.15, .62, 38
ey = on(EX, EZ) - .012
box = r.part("esky", (EX, ey, EZ), (0, EYAW, 0), solid=True, lm=.6, touch=dict(sounds=["thud_1"], volume=.3))
blue = "#2a6db0"
box.loft([rounded(.560, .330, .035, .004), rounded(.585, .355, .045, .020), rounded(.610, .380, .050, .300)], "cooler", colour=blue)
bmesh.ops.delete(box.bm, geom=[g for g in box.bm.faces if all(v.co.y > .299 for v in g.verts)], context="FACES")
rim = [rounded(.610, .380, .050, .3035), rounded(.640, .410, .055, .306), rounded(.640, .410, .055, .342), rounded(.628, .398, .050, .350), rounded(.560, .330, .040, .350), rounded(.550, .320, .040, .338), rounded(.530, .300, .040, .160)]
box.mesh([q for ring in rim for q in ring], [(k * 20 + i, k * 20 + (i + 1) % 20, (k + 1) * 20 + (i + 1) % 20, (k + 1) * 20 + i) for k in range(6) for i in range(20)], "cooler", closed=False, _round=True, colour="#f1efe8")
if next(g for g in box.bm.faces if (box.bm.normal_update() or True) and abs(g.calc_center_median().y - .324) < .01 and g.calc_center_median().z > .2).normal.z < 0:
    bmesh.ops.reverse_faces(box.bm, faces=[g for g in box.bm.faces if g.calc_center_median().y > .29 or abs(g.calc_center_median().y - .249) < .01])
for s in (-1, 1):
    box.tube([(s * .306, .245, -.11), (s * .345, .245, -.10), (s * .352, .232, 0), (s * .345, .245, .10), (s * .306, .245, .11)], .011, "cooler", 8, colour="#f1efe8")
    box.box((.055, .030, .014), (s * .17, .320, .211), "cooler", bevel=.004, colour="#d8d5cc")
box.lathe([(.016, 0), (.016, .016), (.009, .020), (0, .020)], (-.306, .050, -.09), "cooler", 12, (0, 0, 90), colour="#f1efe8")
own = place((EX, ey, EZ), (0, EYAW, 0))
for k in range(46):                     # ice, as it comes out of a bag
    s = rng.uniform(.028, .040)
    box.box((s, s * .9, s), (rng.uniform(-.235, .235), .225 + .028 * rng.random() + (.012 if k % 3 else 0), rng.uniform(-.118, .118)), "ice", (rng.uniform(-40, 40), rng.uniform(0, 90), rng.uniform(-40, 40)), bevel=.006, colour=mix("#dcecf2", "#ffffff", rng.random()))
box.box((.525, .10, .295), (0, .170, 0), "ice", bevel=0, colour="#cfe3ea")
lid = r.part("esky_lid", tuple(own @ Vector((0, .354, -.196))), (0, EYAW, 0), turned=True, loose=True, hinge=dict(open=-112, axis="x", seconds=.55, text="Open", sound="thud_1"))
lid.loft([rounded(.640, .410, .055, .0), rounded(.656, .426, .060, .006), rounded(.656, .426, .060, .036), rounded(.630, .400, .055, .052), rounded(.600, .370, .050, .054)], "cooler", at=(0, 0, .205), colour="#f1efe8")
lid.loft([rounded(.480, .250, .040, .0535), rounded(.470, .240, .040, .062), rounded(.440, .210, .035, .063)], "cooler", at=(0, 0, .205), colour=blue)
for x_ in (-.18, .18):
    lid.tube([(x_ - .035, .004, -.004), (x_ + .035, .004, -.004)], .010, "cooler", 8, colour="#d8d5cc")
for k, (x_, z_, a, b_) in enumerate(((-.20, .07, 24, 14), (-.09, -.06, 14, -20), (.02, .08, -22, 10))):
    for tail in ("", "_empty"):
        name = f"stubby{tail}" + (f"_{k + 1}" if k else "")
        p = r.part(name, tuple(own @ Vector((x_, .195, z_))), (a, EYAW, b_), loose=True, turned=True, **({} if tail else dict(edible=dict(drink=True, cold=True, stages=["stubby_empty" + (f"_{k + 1}" if k else "")], returns=45, name="Ginger beer"))))
        glass, deep_ = ("#5a3416", "#3d210c") if not tail else ("#7d4d24", "#5f3917")
        spun(p, [(.0225, .0035, deep_), (.0262, .0006, deep_), (.0300, .0024, deep_), (.0310, .009, glass), (.0310, .098, glass), (.0296, .108, glass), (.0245, .121, glass), (.0186, .134, "#7d4d24"), (.0150, .146, "#8a5a2c"), (.0136, .158, "#8a5a2c"), (.0134, .170, "#8a5a2c"),
                 (.0152, .1712, "#8a5a2c"), (.0154, .1755, "#8a5a2c"), (.0140, .1768, "#8a5a2c"), (.0139, .1815, "#8a5a2c"), (.0128, .1826, "#a8743c"), *([] if not tail else [(.0104, .1820, "#a8743c"), (.0100, .160, "#4a2a12"), (.0112, .148, "#241208"), (.0010, .147, "#120904")])], "cooler", 16, soft_to=50)
        hills_ = lambda a: .0520 + .0050 * math.sin(2 * a + .4) + .0022 * math.sin(5 * a)
        up_by = lambda f_, by: (lambda a: f_(a) + by)
        green, paper = "#2f6b4a", "#f2e2b4"
        spun(p, [(.0304, .0296, green), (.0318, .0300, green), (.0318, .0350, green), (.0318, .0353, "#c98a3a"), (.0318, hills_, "#d9a24e"), (.0318, up_by(hills_, .0003), "#8f5a24"), (.0318, up_by(hills_, .0016), "#8f5a24"), (.0318, up_by(hills_, .0019), paper),
                 (.0318, .0752, paper), (.0318, .0755, green), (.0318, .0815, green), (.0304, .0819, green)], "cooler", 16)
        spun(p, [(.0140, .1474, green), (.0164, .1478, green), (.0161, .1500, paper), (.0151, .1585, paper), (.0134, .1588, green)], "cooler", 16)
        if not tail:                    # a crown, with its twenty-one points
            tin = "#d9b24a"
            spun(p, [(lambda a: .0160 + .0008 * math.cos(21 * a), .1772, tin), (lambda a: .0158 + .0005 * math.cos(21 * a), .1800, "#c79c38"), (.0140, .1856, "#e6c566")], "cooler", 42, soft_to=50)
for k, (x_, z_, a, b_, tone) in enumerate(((.13, -.05, 8, 16, "#c8402f"), (.21, .06, -14, -12, "#2f8f86"))):
    for tail in ("", "_empty"):
        name = f"can{tail}" + (f"_{k + 1}" if k else "")
        p = r.part(name, tuple(own @ Vector((x_, .225, z_))), (a, EYAW, b_), loose=True, turned=True, **({} if tail else dict(edible=dict(drink=True, cold=True, stages=["can_empty" + (f"_{k + 1}" if k else "")], returns=45, name="Lemon squash" if k else "Creaming soda"))))
        metal_, dark_ = "#c9ccd0", mix(tone, "#000000", .55)
        lo_ = lambda a: .0360 + .0085 * math.sin(2 * a + .6)
        hi_ = lambda a: .0640 + .0060 * math.sin(2 * a - .5) + .0040 * math.sin(a)
        by_ = lambda f_, d_: (lambda a: f_(a) + d_)
        spun(p, [(.0205, .0055, metal_), (.0236, .0012, metal_), (.0252, .0010, metal_), (.0318, .0110, metal_), (.0330, .0150, metal_), (.0330, .0153, tone), (.0330, lo_, tone), (.0330, by_(lo_, .0003), dark_), (.0330, by_(lo_, .0017), dark_), (.0330, by_(lo_, .0020), "#f4efe2"),
                 (.0330, hi_, "#f4efe2"), (.0330, by_(hi_, .0003), dark_), (.0330, by_(hi_, .0017), dark_), (.0330, by_(hi_, .0020), tone), (.0330, .0975, tone), (.0328, .0978, metal_), (.0272, .1085, metal_), (.0283, .1108, "#e3e6ea"), (.0268, .1112, "#e3e6ea"), (.0250, .1052, metal_), (.0225, .1056, metal_)], "cooler", 20)
        p.tube([(math.sin(a) * .0068, .1070 + .0004 * math.cos(a), .0010 + math.cos(a) * .0088) for a in (TAU * i / 12 for i in range(13))], .0011, "cooler", 5, colour="#e3e6ea")          # the ring one pulls, and what holds it
        p.lathe([(.0034, .1054), (.0030, .1072), (0, .1076)], (0, 0, .0105), "cooler", 8, caps=False, colour="#d3d6da")
        if tail:
            p.lathe([(.0088, .1050), (.0086, .1062), (.0074, .1060), (0, .1059)], (0, 0, -.0125), "cooler", 14, caps=False, scale=(1.05, 1, .95), colour=lambda q: "#101010" if math.hypot(q.x, q.z + .0125) < .0080 else "#b9bcc0")
for k, (x_, z_) in enumerate(((-.05, .02), (.09, .05), (-.15, -.02), (.16, -.10))):
    q = own @ Vector((x_, .285, z_))
    p = r.part("ice_cube" + (f"_{k + 1}" if k else ""), tuple(q), (12, 30 * k, 8), loose=True, turned=True, grab=dict(name="Ice", mass=.05, tags_out=["Cold", "Freezer"], sounds=["tink_0", "tink_1"], home_after=60, radius=.05))
    points, tris = ball_of(4)

    def frozen(n, k=k):
        """Out of a tray: narrower below, hollow on top where it froze last, and its corners gone."""
        q = n / (abs(n.x) ** 7 + abs(n.y) ** 7 + abs(n.z) ** 7) ** (1 / 7)
        slim = 1 + .10 * q.y
        return Vector((q.x * .0205 * slim, q.y * .0180 - .0035 * max(0, q.y - .6) / .4 * max(0, 1 - 1.1 * math.hypot(q.x, q.z)) + .0007 * noise.noise(q * 2 + Vector((k * 9, 0, 0))), q.z * .0205 * slim))
    # Cloudy in the middle, where the air went, and clear at its edges.
    white_ = lambda q: mix("#ffffff", "#b4d9e8", ease((sorted((abs(q.x) / .0205, abs(q.y) / .018, abs(q.z) / .0205))[1] - .25) / .6))
    p.mesh([frozen(n) for n in points], tris, "ice", _round=True, colour=white_)

towel = r.part("towels", touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35, size=[2.6, .3, 2.2], at_local=[-3.3, on(-3.3, 2.5) + .1, 2.5]), smooth_angle=75)
for x, z, yaw, a, b in ((-2.75, 2.6, -14, "#2f6f8f", "#efe6cf"), (-3.95, 2.45, 9, "#c4553a", "#f0d9a0")):
    m = place((x, 0, z), (0, yaw, 0))

    def lie(u, v, m=m):
        v = woven(v, 14)
        q = m @ Vector(((u - .5) * .82, 0, (v - .5) * 1.75))
        # It was thrown down: ridges that run across it from where a hand let go, and one end that has rucked up.
        ruck = max(0, 1 - abs(((q.x * .5 + q.z * .9) * 2.1 + .8 * noise.noise(q * 1.7)) % 1 - .5) * 4.4) * max(0, noise.noise(q * 1.3 + Vector((3, 0, 8))) + .12)
        q += m.to_3x3() @ Vector((.022 * noise.noise(Vector((v * 3.1, u * .7, x))), 0, .028 * noise.noise(Vector((u * 2.4, v * .6, z)))))
        return q.x, on(q.x, q.z) + .017 + .075 * ruck + .008 * abs(noise.noise(q * 3)) + (.022 * ease((v - .88) / .12) * abs(math.sin(u * 7))), q.z
    inv, since = m.inverted(), len(towel.bm.faces)
    towel.sheet(lie, 11, 27, "towelling", thick=.010, colour=b)
    towel.bm.faces.ensure_lookup_table()
    for g in towel.bm.faces[since:]:                             # by whole faces, so that a stripe ends where it ends
        if int(((inv @ g.calc_center_median()).z + .875) / .125) % 2:
            for l in g.loops:
                l[towel.col] = (*rgb(a), 0)
    c = m @ Vector((0, 0, -.25))
    r.spot("seat", (c.x, on(c.x, c.z) + .04, c.z), (0, yaw, 0), name="towel seat", lie=True, text="Lie in the sun")
r.spot("seat", (1.30, top_of(1.30, 6.85) - .01, 6.85), (0, 200, 0), name="rock seat")
# Beach cricket: three bits of driftwood, a bat and a ball.
cx, cz = 11.6, 6.3
for k in range(3):
    q = (cx + (k - 1) * .115, cz + rng.uniform(-.01, .01))
    s = r.part("stump", (q[0], on(*q), q[1]), swing=dict(stands=True, sounds=["wood_0", "wood_1"], volume=.6, stiffness=30, damping=1.2, push=34, limit=38, radius=.12, at_local=[0, .4, 0]), lm=0)
    timber(s, [(0, -.12, 0), (rng.uniform(-.01, .01), .35, .006), (rng.uniform(-.015, .015), .70 + rng.uniform(-.03, .03), 0)], [.019, .017, .013], 8, 2, lambda q, c=mix("#f6ecd9", "#cabda6", rng.random()): c)
toe, heel_ = (on(cx + .9 + math.sin(math.radians(35)) * k, cz - .5 + math.cos(math.radians(35)) * k) + up for k, up in ((.44, .0136), (-.36, .0170)))
bat = r.part("bat", (cx + .9, lerp(heel_, toe, .45) + .001, cz - .5), (math.degrees(math.atan2(heel_ - toe, .80)), 35, 0), grab=dict(name="Bat", mass=1.0, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, 0, .30], radius=.12, sounds=["wood_0", "wood_1"], home_after=90), loose=True, turned=True)
# Flat in front but for a little bow, a spine down the back with a hollow on each side of it, and shoulders that run up into the handle. The
# handle is cane, and goes down into the willow in a long V.
rings, tone_ = [], {}
for z_, w_, up, s_ in ((.478, .043, .008, .0004), (.470, .0525, .016, .0004), (.40, .054, .029, .0004), (.30, .054, .035, .0004), (.18, .054, .031, .0004), (.095, .0538, .027, .0004), (.02, .0532, .023, .0052), (-.040, .0475, .019, .0094), (-.066, .036, .0165, .0112), (-.088, .0205, .0150, .0125)):
    low, thin = -.0105 * min(1, up / .015), up * .60
    slope_ = lambda x_: lerp(up, thin, x_ / (w_ * .55))
    e_ = .0003
    ring = [(-w_, low), (-s_ - e_, low * 1.24), (-s_ + e_, low * 1.24), (s_ - e_, low * 1.24), (s_ + e_, low * 1.24), (w_, low), (w_ * 1.012, 0), (w_, .0055), (w_ * .55, thin), (s_ + e_, slope_(s_)), (s_ - e_, slope_(s_)), (-s_ + e_, slope_(s_)), (-s_ - e_, slope_(s_)), (-w_ * .55, thin), (-w_, .0055), (-w_ * 1.012, 0)]
    rings.append([Vector((x_, y_, z_)) for x_, y_ in ring])
    for q in rings[-1]:
        worn = ease((z_ - .36) / .12)
        tone_[tuple(q)] = "#b07c3c" if abs(q.x) < s_ else mix(mix("#f0d3a0", "#d9b47c", ease((-z_ + .05) / .15)), "#9a7f5c", .75 * worn if abs(q.x) > .04 or z_ > .45 else .35 * worn)
willow = dict(uv_all=lambda q: (.30 + q.x * 1.3 + q.y * .7, q.z * .95))          # the grain goes the way the bat does
bat.loft(rings, "silver", soft=False, colour=lambda q: tone_[tuple(q)], **willow)
for k in range(4):                      # twine, round where the two meet
    bat.tube([(0, .002, -.0935 - .0052 * k), (0, .002, -.0983 - .0052 * k)], [.0166, .0166], "towelling", 12, colour="#e6dcc2")
grip = [(-.114, .0150), (-.116, .0168)] + [(-.122 - .0164 * k - .0060 * s, (.0164, .0175)[s]) for k in range(14) for s in range(2)] + [(-.352, .0182), (-.364, .0184), (-.372, .0165), (-.375, .011)]
bat.tube([(0, .002, z_) for z_, _ in grip], [k for _, k in grip], "cooler", 10, colour=lambda q: "#1d2f45" if q.z < -.349 else "#28496b", _smooth=True)
ball = r.part("ball", (cx - .7, on(cx - .7, cz - 1.0) + .034, cz - 1.0), grab=dict(name="Ball", mass=.12, tags_out=["Projectile"], sounds=["rubber_0", "rubber_1"], home_after=60), touch=dict(sounds=["rubber_0"], volume=.3), loose=True)
ball.ball(.0335, (0, 0, 0), "towelling", seg=22, colour=lambda q: mix("#cfe04a", "#a9a83c", ease(.1 + 1.6 * noise.noise(q * 60))))
seam = [Vector((.75 * math.cos(t) + .25 * math.cos(3 * t), .866 * math.sin(2 * t), .75 * math.sin(t) - .25 * math.sin(3 * t))).normalized() for t in (TAU * i / 52 for i in range(52))]


def rubbed(u, v):
    """The seam: one line, that goes round it in four bends and meets itself."""
    i = round(u * 52)
    q = seam[i % 52]
    side = q.cross(seam[(i + 1) % 52] - seam[i - 1]).normalized()
    return (q + side * (v - .5) * .10).normalized() * (.0341 if .1 < v < .9 else .0332)


ball.sheet(rubbed, 52, 2, "towelling", colour="#f1eee0", soft_to=89, both=False)
ball.bm.normal_update()
bmesh.ops.reverse_faces(ball.bm, faces=[g for g in ball.bm.faces if g.normal.dot(g.calc_center_median()) < 0])


def pipi(p, tone, band):
    """Half of one: a wedge, longer one way than the other, that has grown by rings about its beak. White and lilac inside."""
    beak, n = Vector((-.0080, 0, -.0125)), 22
    edge_ = [Vector((.0050 + .0325 * math.cos(a) * (1 - .10 * math.sin(a)), 0, .0025 + .0205 * math.sin(a) * (1 + .16 * math.cos(a)))) for a in (TAU * i / n for i in range(n))]
    rings, table = [], {}
    for inner, k in [(False, k) for k in (.004, .10, .24, .30, .44, .50, .64, .70, .82, .90, .96, 1.0)] + [(True, k) for k in (.985, .86, .62, .3, .01)]:
        number, ring = len(rings), []
        for i in range(n):
            q = beak.lerp(edge_[i], k * (.93 if inner and k < .98 else 1))
            q.y = .0165 * max(0, 1 - k ** 2.1) ** .72 + (.0005 if number % 2 and .05 < k < .95 and not inner else 0) - (.0014 * min(1, 5 * (1 - k)) if inner else 0)
            if number == 12:                                      # just in from the lip
                q.y = .0002
            if inner:
                c = mix("#c9b3d6", "#fbf6ee", ease(k * 1.1))
            else:
                c = mix(mix(tone, band, (.85 if number in (2, 3, 6, 7) else .12) * (.55 + .45 * k)), "#fffaf0", ease((k - .90) / .1) * .5)
            ring.append(q)
            table[tuple(q)] = c
        rings.append(ring)
    p.loft(rings, "shell", soft=False, colour=lambda q: table[tuple(q)], soft_to=80)


def whelk(p, tone, band):
    """Lying on its side: five turns, each half as big again as the one before, and the door that somebody lived behind."""
    axis, across = Vector((.92, .02, .39)).normalized(), Vector((0, 1, 0))
    other = axis.cross(across).normalized()
    across = other.cross(axis)
    line, rr, table = [], [], []
    for i in range(35):
        t = i / 34
        g_ = math.exp(2.35 * (t - 1))
        a = t * TAU * 4.1 + 2.5
        line.append(axis * (.036 * g_ - .018) + (across * math.cos(a) + other * math.sin(a)) * .0118 * g_)
        rr.append(.0112 * g_ + .0004)
    low = min(q.y - k for q, k in zip(line, rr))
    line = [q - Vector((0, low, 0)) for q in line]

    def banded(q):
        i = min(range(35), key=lambda i: (line[i] - q).length / rr[i])
        s = (q - line[i]).dot(axis) / rr[i]
        return mix(mix(tone, band, .9 * ease((.34 - abs(abs(s - .15) - .42)) / .22)), "#fff6ea", .55 * ease((.10 - abs(noise.noise(q * 260))) / .1) * (s > .5))
    p.tube(line, rr, "shell", 10, caps=False, _smooth=True, colour=banded)
    way_, end = (line[-1] - line[-2]).normalized(), line[-1]
    k = rr[-1]
    spun(p, [(.0005, -.003, tone), (k * .90, -.0028, tone), (k * 1.07, -.0010, tone), (k * 1.09, .0045, "#fdf3e4"), (k * 1.13, .0068, "#fdf3e4"), (k * 1.04, .0080, "#fdf3e4"), (k * .86, .0064, "#e9b48f"), (k * .70, .0035, "#a5603f"), (k * .40, .0012, "#3a1d14"), (.0005, .0004, "#1c0d08")], "shell", 12,
         at=Matrix.Translation(end) @ UPWARD.rotation_difference(way_).to_matrix().to_4x4(), soft_to=60)


for k, (x, z) in enumerate(((.9, 3.4), (-1.7, 4.6), (6.6, 5.0), (10.4, 7.6), (4.4, 3.0))):
    c, band = (("#f0e2cb", "#c9a3a8"), ("#ecd6b8", "#a8623f"), ("#d9d3b4", "#a89a78"), ("#d8c3a8", "#6f5a55"), ("#f3ebe2", "#cdb2cf"))[k]
    s = r.part("shell_" + "abcde"[k], (x, on(x, z) + .0015, z), grab=dict(name="Shell", mass=.05, sounds=["tink_0"], home_after=120), loose=True, smooth_angle=75)
    whelk(s, c, band) if k % 2 else pipi(s, c, band)

# -- where the last tide got to -----------------------------------------------------------------------------------------------------------
for line_, (d0, many, big) in enumerate(((.55, 26, 1.0), (2.5, 13, .75))):
    for k in range(many):
        x = -6.5 + 29.0 * (k + rng.random()) / many
        if noise.noise(Vector((x * .30, line_ * 5, 3))) < -.12:
            continue                                                                          # it comes in heaps, with nothing between
        z = shore(x) - tide(x) - d0 - .30 * noise.noise(Vector((x * .5, line_ * 9, 0)))
        slope = (shore(x + .3) - tide(x + .3) - shore(x - .3) + tide(x - .3)) / .6
        s = big * rng.uniform(.65, 1.35)
        if not any(t.holds(Vector((x, on(x, z) + .05, z)), 1.05) for t in Tor.all):
            lay(WRACK[k % 2], x, z, s, -math.degrees(math.atan(slope)) + rng.uniform(-16, 16), .018, 3, mix("#ffffff", "#b9a98c", rng.random()), long=s * rng.uniform(.42, .62))
kelp = r.part("kelp", touch=dict(sounds=["splash_0"], volume=.2, size=[2.2, .3, 1.4], at_local=[8.6, on(8.6, shore(8.6) - 3.2) + .1, shore(8.6) - 3.2]), lm=0, smooth_angle=80)
KX, KZ = 8.6, shore(8.6) - 3.2
kelp.lathe([(.075, -.02), (.085, .02), (.05, .055), (0, .06)], (KX - .35, on(KX - .35, KZ), KZ), "shell", 12, wobble=.3, colour="#6b4a22")
for k in range(11):                     # bull kelp: straps as thick as a belt, that all come off one stalk
    a = math.radians(40 + 11 * k + rng.uniform(-9, 9))
    long, turn_, w_ = rng.uniform(.8, 1.7), rng.uniform(-1.1, 1.1), rng.uniform(.05, .085)

    def strap(u, v, a=a, long=long, turn_=turn_, w_=w_, k=k):
        t = a + turn_ * v
        o = Vector((KX - .35, 0, KZ)) + Vector((math.sin(a + turn_ * v * .5), 0, math.cos(a + turn_ * v * .5))) * long * v
        side = Vector((math.cos(t), 0, -math.sin(t)))
        q = o + side * (u - .5) * 2 * w_ * min(1, .22 + 2.4 * v) * (1 - .75 * max(0, v - .8) / .2)
        ruffle = .020 * abs(u - .5) * 2 * (1 + math.sin(v * 17 + k)) * min(1, 4 * v)
        return q.x, on(q.x, q.z) + .014 + .008 * k * (1 - .6 * v) + ruffle + .03 * (1 - v) ** 6, q.z
    kelp.sheet(strap, 2, 17, "shell", both=True, soft_to=89, colour=lambda q: mix("#3f2c15", "#7d5b24", ease(.45 + .9 * noise.noise(q * 3))))


def trail(points, wide=.75, k=1.0, start=0.0):
    """Somebody's bare feet, one after the other."""
    pts = through([(x, 0, z) for x, z in points], 0, 8)[0]
    far_ = [0]
    for a, b in zip(pts, pts[1:]):
        far_.append(far_[-1] + (b - a).length)
    many = int(far_[-1] / (.75 * k))

    def on_line(s):
        i = max(0, min(len(pts) - 2, next((j for j, v in enumerate(far_[1:]) if v >= s), len(pts) - 2)))
        t = (pts[i + 1] - pts[i]).normalized()
        return pts[i].lerp(pts[i + 1], (s - far_[i]) / (far_[i + 1] - far_[i])), t
    for n_ in range(many):
        def step(u, v, n_=n_):
            q, t = on_line(min(far_[-1] - .001, (n_ + .22 + v * .5) * .75 * k))
            # The picture runs up from the foot of it, and is seen from above.
            q = q + Vector((t.z, 0, -t.x)) * (u - .5) * wide * k
            return q.x, on(q.x, q.z) + .011, q.z
        FLOOR.sheet(step, 5, 4, "prints", uv_scale=(1, .25), uv_at=(0, .06 + .5 * (n_ % 2) + .055), colour=sand_colour)


trail([(6.6, 9.4), (6.9, 7.8), (6.2, 5.6), (5.9, 3.4), (6.2, 1.6)])
trail([(1.6, 2.0), (3.4, 1.0), (4.7, -.2), (5.2, -1.4)])
trail([(-1.6, 1.7), (-4.8, .8), (-7.0, 1.4), (-8.3, 2.7), (-8.0, 4.4), (-8.1, 5.0)])

# -- the way back -----------------------------------------------------------------------------------------------------------------------------
# It stands where it always stood, but the rocks have closed round it. In front is flat sand, right up to the paint.
PW, PH = 2.3, 1.5
at = Vector((0, .8594, -.6))
view = r.part("way_back", tuple(at), (0, 0, 0), turned=True, lm=.6, hole=dict(way="painting", size=[PW, PH], out=1.75, down=PH / 2 + .16 - .02))
view.card(PW, PH, (0, 0, 0), "hall_view")
frame = r.part("frame", solid=True)
MOULD = ((0, -.012), (0, .030), (.018, .038), (.030, .028), (.062, .050), (.096, .056), (.116, .040), (.118, -.05))
for k in range(4):
    turn_ = Matrix.Translation(at) @ Matrix.Rotation(k * math.pi / 2, 4, "Z")
    a, b_ = (PW / 2, PH / 2) if k % 2 == 0 else (PH / 2, PW / 2)
    n_ = len(MOULD) - 1
    frame.sheet(lambda u, v: turn_ @ Vector(((a + MOULD[round(v * n_)][0]) * (1 - 2 * u), b_ + MOULD[round(v * n_)][0], MOULD[round(v * n_)][1])), 1, n_, "brass")
frame.box((PW + .232, PH + .232, .03), tuple(at + Vector((0, 0, -.040))), "weathered", bevel=.004, colour="#b79c74")
# A post that somebody drove in beside it, for the bolt.
BOLT = Vector((1.56, on(1.56, -.18), -.18))
post = r.part("post", solid=True, lm=0, touch=dict(sounds=["wood_0"], volume=.3), smooth_angle=60)
timber(post, [BOLT - UP * .25, BOLT + UP * .55 + Vector((.012, 0, 0)), BOLT + UP * 1.32], [.066, .060, .056], 12, 3, lambda q: mix("#f3e9d8", "#a99c88", .5 + noise.noise(Vector((q.x * 8, q.y * 2, q.z * 8)))))
post.box((.115, .20, .026), tuple(BOLT + Vector((.004, 1.10, .058))), "weathered", bevel=.006, colour="#d9ccb6")
r.spot("lock", tuple(BOLT + Vector((.004, 1.10, .074))), (0, 0, 0))
f.home_mat(r, (2.45, on(2.45, .85) + .010, .85), -8, "velvet_green", "brass_dull")

# -- arriving, air and sound ------------------------------------------------------------------------------------------------------------------------
r.spawn((0, on(0, 1.2) + .03, 1.2), 0)
# The sun, well up, behind whoever has just landed and over their left shoulder.
# Far enough that both ends of the beach get as much of it.
r.light((-39, 53, -32), "#fff0d4", 5.6, 260, "spot", rot=(46, 47, 0), angle=98, bulb=.5, look=600)
r.light((NX, 3.4, NZ - .3), "#ffe7cc", 1.8, 6, bulb=1.2)          # what comes back off the rocks, into the pool
r.light((10, 16, 26), "#bcd8ea", 2.0, 60, bulb=4)
r.spot("sound", (2, 0, 15), name="shore", clip="BigWalk/loop_shore", volume=.52, reach=46, near=9)
r.spot("sound", (NX, .1, NZ), clip="loop_pour", volume=.05, reach=5, near=1)
r.spot("sound", (0, 5, -12), name="bush", clip="BigWalk/loop_bush", volume=.28, reach=26, near=8)
r.spot("sound", (6, 4, 4), clip="loop_wind", volume=.16, reach=40, near=14)
r.spot("bits", (0, 5, -11), of="leaves", size=[18, 5, 10], rate=1.4)
# The sand on these beaches squeaks.
for k, (x, z) in enumerate(((0, 3.2), (4.4, 1.6), (-5.4, 1.0), (9.4, 6.0))):
    r.spot("touch", (x, on(x, z) + .02, z), name="squeaky sand " + "abcd"[k], size=[4.4, .10, 4.0], tags=["Foot"], sounds=["sand_0", "sand_1"], volume=.14, cooldown=.35)
r.spot("bunny", (9.3, on(9.3, -7.4) + .01, -7.4), (0, -120, 0))
r.spot("probe", (0, 1.9, 2), size=[70, 30, 70], open=True)
r.spot("probe", (0, 3, 60), size=[250, 30, 110], open=True)  # the sea mirrors the sky over it, not the rocks on the beach
# Nobody swims past their waist, or walks off the end of the beach.
for x in range(-16, 24, 4):
    a, b = Vector((x, 0, shore(x) + 7.5)), Vector((x + 4, 0, shore(x + 4) + 7.5))
    r.collider((.4, 14, (b - a).length + .5), tuple((a + b) / 2 + Vector((0, 5, 0))), (0, math.degrees(math.atan2(b.x - a.x, b.z - a.z)), 0))
r.collider((.4, 16, 44), (18.0, 6, 4))
r.collider((.4, 16, 44), (-14.6, 6, 0))
r.collider((36, 16, .4), (1, 7, -18.4))
r.air(ambient="#8aa6bd", fog="#d3e1ea", density=.0072, bounds=((1.5, 4.5, 2.5), (45, 17, 44)))
print("[kit] bushes", made, "heights", {k: round(top_of(*v), 2) for k, v in dict(top=TOP, glade=(-4.2, -10.6), half=(8.2, -7.0), tunnel=(-8.6, -6.8), gully=(3.4, -15.3), camp=(5, 4)).items()})
# And single leaves, all along the edge of where they lie.
own, strewn = random.Random(23), []
for v in edge_of_leaves:
    if off_track(v.x, v.z) < 1.5 and all(math.hypot(a - v.x, b_ - v.z) > .25 + .8 * c for a, b_, c, _ in lay.down) and all((v - q).length > .42 for q in strewn) and not any(t.holds(v, 1.05) for t in Tor.all) and not (abs(v.x - .8) < 3.2 and abs(v.z + 15.1) < 1.2):
        strewn.append(v)
        lay(LEAVES if own.random() < .6 else LOOSE, v.x, v.z, own.uniform(.50, .72), own.uniform(0, 360), .022, 2, mix("#e2d3bc", "#ffffff", own.random()))
print("[kit] strewn", len(strewn))
# What lies where the sand has banked up lies on top of that.
banked = BVHTree.FromBMesh(drifts.bm)
for v in FLOOR.bm.verts:
    hit = banked.ray_cast(v.co + UP * .4, -UP, .8)[0]
    low = on(v.co.x, v.co.z)
    if hit is not None and hit.y > low - .004:
        v.co.y += hit.y - low + .004
# Two leaves that happen to lie in one plane would flicker, so one of them moves over.
moved = 0
for p, close, over in ((HEATH, .008, .021), (SCRUB, .008, .021), (CANOPY, .008, .021), (TREELINE, .04, .13)):
    for go in range(8):
        p.bm.normal_update()
        faces, tree, shifted = p.bm.faces[:], BVHTree.FromBMesh(p.bm), set()
        for f_ in faces:
            mid = f_.calc_center_median()
            for q in [mid] + [v.co.lerp(mid, .3) for v in f_.verts]:
                if any(g != f_.index and abs(n.dot(f_.normal)) > .999 and not set(faces[g].verts) & set(f_.verts) and not set(faces[g].verts) & shifted for _, n, g, _ in tree.find_nearest_range(q, close)):
                    card, todo = set(f_.verts), list(f_.verts)
                    while todo:
                        for e in todo.pop().link_edges:
                            for v in e.verts:
                                if v not in card:
                                    card.add(v)
                                    todo.append(v)
                    if not card & shifted:
                        push = f_.normal * over * rng.uniform(1, 1.6)
                        for v in card:
                            v.co += push
                        shifted |= card
                        moved += 1
                    break
        if not shifted:
            break
print("[kit] leaves moved over", moved)
if "--count" in sys.argv:
    print("[kit]", sorted(((sum(len(f_.verts) - 2 for f_ in p.bm.faces), p.name) for p in r.parts), reverse=True)[:34])
r.save()
