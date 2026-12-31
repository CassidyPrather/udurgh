"""Between two walls, for Fratal. Nobody is made small: everything in here is made ten times larger than it is.

A centimetre of floor is a millimetre of house, so a lath is 25 cm wide, a stud 38, a matchbox half a metre, and the
bulbs of the fairy lights are as big as your head. What a mouse has furnished it with is whatever people lose.
There is no door. The holes at the foot of the walls lead to others in other rooms; furniture.mouse_hole makes those.

What can be seen out of each hole, Textures/out_*.jpg, is a picture of the room it goes to from just there: a camera of
the central cylindrical kind, 15 cm off the floor, 136 degrees across and .6 up and down for every 1 out.

What is large has to carry what a small thing shows under a glass. MouseHole/make_textures.py paints that."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import furniture as f
from kit import Room, mix, place, rgb, through
from mathutils import Matrix, Vector, noise
from shell import along

r = Room("MouseHole", seed=406, tidy=True)
# Nobody walks in: RoomTools makes it no way out, and WorldTools pairs its holes with the ones elsewhere.
r.rig["doorless"] = True
rng = r.random
K = 10
mm = K / 1000                       # a millimetre of the house

# -- what it is made of -------------------------------------------------------------------------------
r.mat("sawn", "#ead9c6", tex="pine_big", tile=2.0, gloss=.13, relief=1)              # studs, rough from the saw
r.mat("sawn_board", "#cbb39b", tex="pine_big", tile=2.2, gloss=.14, relief=.9)       # what lies along
r.mat("lath", "#dcc8b0", tex="pine_big", tile=1.8, gloss=.1, relief=1.2)
r.mat("gnawed", "#fff4e0", tex="gnaw", tile=.52, gloss=.12, relief=1.2)
r.mat("key_plaster", "#f0e8da", tex="lime", tile=1.1, gloss=.06, relief=1.2)
r.mat("gap_dark", "#191410", gloss=.05)
r.mat("copper_pipe", "#cf8a60", tex="patina", tile=.8, metal=.8, gloss=.55, relief=.7, glossfromtex=1)
r.mat("old_iron", "#8d827c", tex="rust", tile=.35, metal=.35, gloss=.34, relief=.8)
r.mat("old_brass", "#c39a55", tex="worn", tile=.45, metal=.9, gloss=.62, relief=.6, glossfromtex=1)
r.mat("flex", "#c0a984", tex="braid", gloss=.12, relief=1)                          # cloth, from before there was plastic
r.mat("cord", "#ffffff", tex="twist", gloss=.16, wrap=.4, relief=1)
r.mat("plait", "#ffffff", tex="braid", gloss=.10, wrap=.4, relief=1)
r.mat("wool", "#ffffff", tex="knit", tile=.20, gloss=.04, wrap=.8, relief=.9)      # stitches as wide as a thumb
r.mat("thread", "#ffffff", tex="wound", tile=.20, gloss=.3, wrap=.4, relief=1)
r.mat("card_", "#ffffff", tex="pulp", tile=.5, gloss=.16, relief=.3)
r.mat("grit", "#ffffff", tex="crumb", tile=.16, gloss=.22, relief=1)
r.mat("label", "#ffffff", tex="label_big_x", gloss=.26)
r.mat("striker", "#ffffff", tex="striker", tile=.13, gloss=.1)
r.mat("matchwood", "#fff6e6", tex="aspen", tile=.8, gloss=.2, relief=.9)
r.mat("tin", "#ffffff", tex="worn", tile=.6, gloss=.72, relief=.5, glossfromtex=1)
r.mat("enamel", "#ffffff", tex="enamel", tile=.62, gloss=.66, relief=.8)
r.mat("china", "#efe6cf", gloss=.6)
r.mat("bakelite", "#ffffff", tex="worn", tile=.7, gloss=.8, relief=.35, glossfromtex=1)
r.mat("nickel", "#d6d8dc", tex="worn", tile=.4, metal=1, gloss=.70, relief=.5, glossfromtex=1)
r.mat("dimpled", "#d6d8dc", tex="dimple", metal=1, gloss=.62, relief=1.1)
r.mat("grille", "#4a4a50", tex="dimple", metal=.4, gloss=.4, relief=1.2)
r.mat("coin", "#ffffff", tex="coins", metal=.6, gloss=.58, relief=1)
r.mat("satin", "#ffffff", tex="satin", tile=.30, gloss=.42, wrap=.5, relief=.7)
r.mat("hide", "#ffffff", tex="leather", tile=.20, gloss=.38, relief=.8)
r.mat("oat", "#e6ae68", tex="crumb", tile=.13, gloss=.1, wrap=.3, relief=1.4)
r.mat("popped", "#fff8e8", gloss=.22, wrap=.8)
r.mat("fluff", "#ffffff", tex="fuzz", tile=.42, gloss=.02, wrap=1, relief=1)
r.mat("checks", "#ffffff", tex="checks", tile=.36, gloss=.1, wrap=.6, relief=.8)
r.mat("bean", "#4a2c1b", gloss=.45)
r.mat("wick_wax", "#ffffff", gloss=.4, wrap=.7)
r.mat("ruler_top", "#ffffff", tex="ruler_big_x", gloss=.38)
r.mat("lens", shader="Glass", colour="#dfeaf0", alpha=.10, gloss=.95)
r.mat("leaking", "#1a1408", glow="#ffdca4", power=.95, gloss=0)
r.mat("shaft", shader="Beam", props={"_Color": "#ffd9a0*0.20", "_Length": 2.9, "_Soft": 2.2})
r.mat("hole_haze", shader="Beam", props={"_Color": "#ffdcae*0.085", "_Length": 2.1, "_Soft": 2.6})

GLOWS = {"fairy_warm": "#ffbe72", "fairy_amber": "#ff8f34", "fairy_rose": "#ff6d7c", "fairy_sea": "#4fd6ae", "fairy_blue": "#5f9dff"}
# Painted glass with a filament behind it: brightest where that is, and least at the neck.
for name, glow in GLOWS.items():
    r.mat(name, mix(glow, "#ffffff", .25), glow=glow, glowtex="bulb_glow_x", power=1.0, gloss=.82, dims=True)
OUT = {"kitchen": .7, "hall": .62, "pictures": .9, "dinner": .9}
for name, power in OUT.items():
    r.mat("out_" + name, "#000000", glow="#ffffff", glowtex="out_" + name, power=power, gloss=0)

# What the floor is made of out there, ten times as large.
for name, colour, tex, tile in (("kitchen", "#d08a5a", "terrazzo", 9), ("hall", "#cbbfa6", "terrazzo", 9), ("pictures", "#4a3f3d", "carpet", 5), ("dinner", "#6f7a72", "marble_black", 20)):
    r.mat("floor_" + name, colour, tex=tex, tile=tile, gloss=.5 if tex != "carpet" else .05)

# -- where things are -----------------------------------------------------------------------------------
L = 16.2
plan = [(1.32, .05), (1.52, L - .12), (-1.50, L + .10), (-1.30, -.06)]
RIGHT, FAR, LEFT, NEAR = range(4)
wall = lambda i: (plan[i], plan[(i + 1) % 4])
xl = lambda z: -1.30 - .20 * z / L
xr = lambda z: 1.32 + .20 * z / L
SKIRT = 1.45                         # the back of a skirting board
LATH, GAP = 25 * mm, 7 * mm
SEE = .10                            # how far the face of a lath is from the wall it hides
STUD_W, STUD_D = 38 * mm, 80 * mm
STUDS = {LEFT: (2.3, 6.35, 10.4, 14.45), RIGHT: (4.3, 8.35, 12.4)}
TOP = 5.35                           # past the highest bit of ceiling


def on(i, s, y=0, out=0.0):
    """A place on wall i, s metres along it and out from it, and the yaw that faces the room there."""
    x, z, yaw = along(*wall(i), s, out)
    return (x, y, z), yaw


def at_z(i, z):
    """How far along a long wall a z is."""
    a, b = wall(i)
    return (z - a[1]) / (b[1] - a[1]) * math.dist(a, b)


# Where there is light on the other side and nothing in the way: which wall, how far along it, how high, how wide, and
# where the light falls. A key that dropped off, and the nail hole of a picture that hangs there no more.
LEAKS = [(RIGHT, at_z(RIGHT, 5.55), 3.10, .30, (-.55, .55, 4.75)), (LEFT, at_z(LEFT, 8.70), 2.78, .22, (.55, 0, 9.75)), (RIGHT, at_z(RIGHT, 13.55), 3.10, .26, (-.75, .45, 12.95))]
HOLES = {"kitchen": (NEAR, math.dist(*wall(NEAR)) / 2), "hall": (RIGHT, at_z(RIGHT, 6.9)), "pictures": (FAR, math.dist(*wall(FAR)) / 2), "dinner": (LEFT, at_z(LEFT, 13.2))}

# -- how it is made ----------------------------------------------------------------------------------------
def timber(p, size, at, mat, rot=(0, 0, 0), bevel=.02, step=.45, chip=.6, top=1, grain=None, colour=None, bow=0.0, front=False):
    """A piece of wood with its grain along its longest side, no two cut from the same place in the picture. Its arrises
    are knocked about: chip is how much their width varies. top: how many strips its +y side is cut in, for a colour that
    varies across it. bow: how far it is out of straight. front: only the +z side is ever seen, so only that has them."""
    k = max(range(3), key=lambda i: size[i])
    i, j = ((1, 2), (2, 0), (0, 1))[k]                 # so that i, j and along are right-handed
    a, b, long = size[i] / 2, size[j] / 2, size[k]
    n, own = max(1, round(long / step)), Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))
    bend = [rng.uniform(-1, 1) * bow for _ in range(2)]
    m = place(at, rot)
    tu, tv = r.tiles(mat)
    ou, ov = rng.random(), rng.random()
    cut = lambda w, e: bevel * max(.25, 1 + chip * 1.9 * noise.noise(own + Vector((w * 5, e * 7.7, 0))))
    b_ = bmesh.new()
    uv, flat = b_.loops.layers.uv.new("UVMap"), b_.faces.layers.int.new("flat")
    rings, across = [], None
    for q in range(n + 1):
        w = long * (q / n - .5)
        ring = []                                       # round the section, anticlockwise from where i is most and j least
        for e, (si, sj) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
            c = cut(w, e)
            rough = not front or (sj > 0 if j == 2 else si > 0 if i == 2 else True)
            c = c if rough else 0
            one, two = (si * a, sj * (b - c)), (si * (a - c), sj * b)
            ring += [(one, 1), (two, 2)] if si * sj > 0 else [(two, 1), (one, 2)]
        out = []
        for u, (c, kind) in enumerate(ring):
            out.append((c, kind))
            nxt = ring[(u + 1) % 8][0]
            if top > 1 and kind == 2 and ((i == 1 and abs(c[0] - a) < 1e-6 and abs(nxt[0] - a) < 1e-6) or (j == 1 and abs(c[1] - b) < 1e-6 and abs(nxt[1] - b) < 1e-6)):
                out += [((c[0] + (nxt[0] - c[0]) * t / top, c[1] + (nxt[1] - c[1]) * t / top), 2) for t in range(1, top)]
        t = 4 * (q / n) * (1 - q / n)
        verts = []
        for (ci, cj), _ in out:
            v = [0, 0, 0]
            v[i], v[j], v[k] = ci + bend[0] * t, cj + bend[1] * t, w
            verts.append(b_.verts.new(v))
        rings.append(verts)
        if across is None:
            across = [0]
            for u in range(len(out)):
                across.append(across[-1] + math.dist(out[u][0], out[(u + 1) % len(out)][0]))
            kinds = [e[1] for e in out]
    count = len(rings[0])
    for q in range(n):
        for u in range(count):
            w = (u + 1) % count
            vs = [rings[q][u], rings[q][w], rings[q + 1][w], rings[q + 1][u]]
            if (vs[0].co - vs[1].co).length < 1e-6 and (vs[2].co - vs[3].co).length < 1e-6:
                continue
            f_ = b_.faces.new(vs)
            f_[flat] = 2 if kinds[u] == 1 else 1
            for l, (s, t) in zip(f_.loops, ((u, q), (u + 1, q), (u + 1, q + 1), (u, q + 1))):
                l[uv].uv = (ou + long * t / n / tu, ov + across[s] / tv)
    for ring, way in ((rings[0][::-1], 0), (rings[-1], 1)):
        f_ = b_.faces.new(ring)
        f_[flat] = 1
        for l in f_.loops:
            l[uv].uv = (ou + l.vert.co[i] * .12 / tu, ov + l.vert.co[j] / tv)      # end grain, as near as it matters
    bmesh.ops.remove_doubles(b_, verts=b_.verts[:], dist=1e-6)
    p._take(b_, mat, m, uv="keep", colour=colour)


def cord(p, points, rad, colour="#ffffff", mat="cord", seg=6, lay=1.0, **kw):
    """Thread, with the twist in it to scale. lay: how many times longer than round the twist is."""
    n = len(p.bm.faces)
    p.tube(points, rad, mat, seg, _smooth=True, colour=colour, **kw)
    big = max(rad) if isinstance(rad, (list, tuple)) else rad
    p.bm.faces.ensure_lookup_table()
    for f_ in p.bm.faces[n:]:
        for l in f_.loops:
            l[p.uv].uv.y /= math.tau * big * lay


def round_from(skin, m=None):
    """Which way a lump faces at a point of it, from the shape it is meant to be and not from the few faces it is made of."""
    def facing(q):
        n = Vector(q).normalized()
        a = n.orthogonal().normalized()
        c = n.cross(a)
        e = .05
        one, two = ((n + w * e).normalized() for w in (a, c))
        back, down = ((n - w * e).normalized() for w in (a, c))
        out = (one * skin(one) - back * skin(back)).cross(two * skin(two) - down * skin(down))
        return out if out.dot(n) > 0 else -out
    return facing


def wad(p, rad, at, scale=(1, 1, 1), rot=(0, 0, 0), detail=4, lumps=.16, mat="fluff", colour="#fbf8f1", wisps=14, seed=1, thin=.0011, fine=.5, axis=1, deep=.004, hairs=0, stray=(), **kw):
    """Something soft: billows with creases between them, and a few hairs that have come away and lie close. deep: more, and the
    creases are shallow. hairs: how many stand off it all round. stray: threads of other colours that got in, for the first wisps."""
    own, off = random.Random(seed), Vector((seed * 7.3, seed * 1.9, 0))
    m = place(at, rot, scale)
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=detail, radius=rad)
    skin = lambda n: rad * (1 - lumps * .5 + lumps * .8 * noise.noise(n * 1.1 + off) + lumps * 1.9 * math.sqrt(noise.noise(n * 1.7 + off) ** 2 + deep) + lumps * fine * math.sqrt(noise.noise(n * 3.6 + off) ** 2 + deep))
    for v in b.verts:
        n = v.co.normalized()
        v.co = n * skin(n)
    # The picture goes round it like wool on a stick: axis says along which way, and that way's two ends are where it is pinched.
    uv, tu = b.loops.layers.uv.new("UVMap"), r.tiles(mat)[0]
    i, j = (axis + 1) % 3, (axis + 2) % 3
    round_ = max(1, round(math.tau * rad * sum(scale) / 3 / tu))
    for f_ in b.faces:
        c = f_.calc_center_median()
        mid = math.atan2(c[j], c[i])
        for l in f_.loops:
            q = l.vert.co
            a = math.atan2(q[j], q[i]) if math.hypot(q[i], q[j]) > .02 * rad else mid
            a += math.tau * round((mid - a) / math.tau)
            l[uv].uv = (a / math.tau * round_, math.acos(max(-1, min(1, q[axis] / q.length))) * rad / tu)
    back, plain = m.inverted(), colour

    def shaded(q):                       # greyer in the folds, where no light gets
        q_ = back @ q
        t = max(0, min(1, (q_.length / rad - 1 + lumps * .45) / (lumps * 1.0)))
        return mix("#ddd3c2" if not callable(plain) else tuple(e * .66 for e in rgb(plain(q))), plain(q) if callable(plain) else plain, t)
    p._take(b, mat, m, uv="keep", colour=shaded, soft_to=180, normal=round_from(skin), **kw)
    if hairs:
        b, lit, pale, lean = bmesh.new(), {}, {}, m.to_3x3().inverted().transposed()
        for k in range(hairs):
            h, a = 1 - 2 * (k + .5) / hairs, k * 2.39996 + own.uniform(-.4, .4)
            n = Vector((math.cos(a) * math.sqrt(1 - h * h), h, math.sin(a) * math.sqrt(1 - h * h)))
            side = Matrix.Rotation(own.uniform(0, 6.3), 3, n) @ n.orthogonal().normalized()
            root = n * (skin(n) * .985)
            long, wide = rad * own.uniform(.28, .74) / (.8 + rad), root.normalized().cross(side) * thin
            mid = root + (n * own.uniform(.35, .85) + side * .7) * long * .5
            tip = mid + (n * own.uniform(-.25, .40) + side + wide.normalized() * own.uniform(-.6, .6)) * long * .5
            for s in (1, -1):               # it has two sides, and either takes the light as what it grows on does
                off_ = wide.cross(mid - root).normalized() * .0003 * s      # a hair apart, or a ray may take the wrong one
                q = [b.verts.new(m @ (c + off_)) for c in (root - wide * s, root + wide * s, mid + wide * s * .7, mid - wide * s * .7, tip)]
                for v, far in zip(q, (0, 0, .5, .5, 1)):
                    lit[tuple(v.co)], pale[tuple(v.co)] = lean @ n, far
                b.faces.new(q[:4]), b.faces.new((q[3], q[2], q[4]))
        dye = shaded if callable(colour) else lambda q: colour
        p._take(b, mat, Matrix(), colour=lambda q: mix(dye(q), "#ffffff", .42 * pale[tuple(q)]), normal=lambda q: lit[tuple(q)])
    for i_ in range(wisps):
        n = Vector((own.gauss(0, 1), abs(own.gauss(0, 1)) * .9 - .1, own.gauss(0, 1))).normalized()
        side = n.orthogonal().normalized()
        side = side * math.cos(t := own.uniform(0, 6)) + n.cross(side) * math.sin(t)
        far, up, curl = own.uniform(.35, .95) * rad, own.uniform(.03, .11) * rad, own.uniform(-1, 1)
        path = []
        for t in (0, .3, .65, 1):
            q = (n + side * far / rad * t + n.cross(side) * curl * .6 * t * t).normalized()
            path.append(m @ (q * (skin(q) + up * math.sin(math.pi * (.03 + .78 * t)) - .003)))
        tone = stray[i_] if i_ < len(stray) else colour(path[2]) if callable(colour) else colour
        p.tube(path, [thin * .7, thin, thin * .9, thin * .3], mat, 3, caps=False, _smooth=True, colour=tone)


# -- floor and ceiling ------------------------------------------------------------------------------------
def dusty(q, shade, mid=lambda z: .06 * math.sin(z * .7)):
    """How a place on the floor is coloured."""
    far = abs(q.x - mid(q.z)) + .20 * noise.noise(Vector((q.x * 2.3, 0, q.z * 1.7)))
    t = max(0, min(1, (far - .42) / .75))
    return mix(tuple(a * (.90 + .10 * (1 - t)) for a in rgb(shade)), "#8f8577", .62 * t * t * (3 - 2 * t))


p = r.part("floor")
edges_ = (-1.98, -.62, .50, 2.02)
for i, (x0, x1) in enumerate(zip(edges_, edges_[1:])):
    z = -.5
    for z1 in ((7.4, L + .5), (4.6, 11.9, L + .5), (9.3, L + .5))[i]:
        # Whoever lives here keeps to the middle, and that has a polish; the rest has forty years of dust.
        shade = mix("#ffffff", "#cdb8a2", rng.random())
        timber(p, (x1 - x0 - .035, .30, z1 - z - .03), ((x0 + x1) / 2, -.15 - .004 * rng.random(), (z + z1) / 2), "sawn_board", (0, 0, rng.uniform(-.12, .12)), bevel=.016, step=.42, top=5, colour=lambda q, s=shade: dusty(q, s))
        # The nails that hold it, a good thumb across.
        for x in (x0 + .16, x1 - .16):
            for zz in (z + .16, z1 - .16):
                if -.2 < zz < L + .2 and abs(x) < 1.35:
                    p.lathe([(.034, -.012), (.034, -.0006), (.030, .0022), (0, .0026)], (x + rng.uniform(-.02, .02), 0, zz), "old_iron", 12, (0, rng.uniform(0, 90), 0), caps=False)
        z = z1
p.box((3.7, .1, L + 1.2), (0, -.36, L / 2), "gap_dark", bevel=0)
r.collider((4.2, .3, L + 1.6), (0, -.152, L / 2))
lid = r.part("ceiling")             # fire blocking: short timbers nailed across, never two at one height
for z0, z1, y, a in ((-.6, 4.3, 5.02, .7), (4.3, 8.35, 4.78, -.9), (8.35, 12.4, 5.10, .6), (12.4, L + .7, 4.86, -.5)):
    timber(lid, (4.1, .62, z1 - z0 + .02), (0, y + .31, (z0 + z1) / 2), "sawn_board", (0, 0, a), bevel=.03, step=.6, colour="#c4b09a")

# -- the walls, from behind ----------------------------------------------------------------------------------
p = r.part("walls")
for i in range(4):
    a, b = wall(i)
    n = math.dist(a, b)
    q, yaw = on(i, n / 2, (SKIRT - .05 + 6) / 2, -.16)
    p.box((n + .9, 6 - SKIRT + .05, .32), q, "key_plaster", (0, yaw, 0), bevel=0)
    r.collider((n + .6, 6, .3), on(i, n / 2, 2.5, -.02)[0], (0, yaw, 0))

skirting = grounds = laths = keys = studs = p
tint = lambda: mix("#ffffff", "#bda68c", rng.random())
for i in range(4):
    n = math.dist(*wall(i))
    mine = [s for w, s in HOLES.values() if w == i][0]
    # The board: a length with the hole in it, and whatever that leaves on either side.
    half = 1.05 if n > 5 else n / 2 + .12
    if n > 5:
        cuts = [(-.15, mine - half), (mine + half, n + .15)]
        for s0, s1 in cuts:
            q, yaw = on(i, (s0 + s1) / 2, (SKIRT - .02) / 2, .02)
            # Damp has come up it from the floor.
            timber(skirting, (s1 - s0 - .012, SKIRT + .02, .32), (q[0], q[1] - .01, q[2]), "sawn_board", (0, yaw, 0), bevel=.012, step=.6, top=1, colour="#e6d6c2")
    # What the plasterer worked down to.
    q, yaw = on(i, n / 2, SKIRT + .085, .06)
    timber(grounds, (n + .2, .19, .24), q, "sawn_board", (0, yaw, rng.uniform(-.15, .15)), bevel=.014, step=.5, colour="#f0e2cc")
    y, row = SKIRT + .21 + LATH / 2, 0
    marks = [0, *(at_z(i, z) for z in STUDS.get(i, ())), n]
    marks = sorted(marks)
    while y < TOP:
        joints = marks if row // 5 % 2 == 0 or len(marks) < 4 else [marks[0], *marks[1:-1:2], marks[-1]]
        dy = {}
        for s0, s1 in zip(joints, joints[1:]):
            tilt = rng.uniform(-.35, .35) if s1 - s0 < 5 else rng.uniform(-.12, .12)
            q, yaw = on(i, (s0 + s1) / 2, y + rng.uniform(-.008, .008), SEE - 3 * mm)
            timber(laths, (s1 - s0 - .02, LATH * rng.uniform(.93, 1.02), 6 * mm), q, "lath", (0, yaw, tilt), bevel=.009, step=.62 if y < 3.1 else 2.4, chip=1, colour=tint(), front=True)
        # What came through between this one and the next, and hung there until it set. Mostly it is no more than a crust
        # along the gap; here and there a tongue of it ran down over the lath below, and here and there it has dropped off.
        edge, own = y + LATH / 2 + GAP / 2, random.Random(i * 100 + row)
        near = y < 3.1
        tongues = [(own.uniform(0, n), own.uniform(.10, .42), own.uniform(.06, .17)) for _ in range(round(n * (.62 if n > 5 else .9)))]
        gone = [(own.uniform(0, n), own.uniform(.12, .38)) for _ in range(round(n * .22))]
        gone += [(at_, .24) for w, at_, high, *_ in LEAKS if w == i and abs(high - edge) < .16]
        behind = [at_z(i, z) for z in STUDS.get(i, ())]

        def hang_(s):
            """How far it hangs down below the middle of the gap, or nothing where there is none."""
            if any(abs(s - c) < w for c, w in gone) or any(abs(s - c) < STUD_W * .42 for c in behind):
                return 0
            a = .047 + .020 * noise.noise(Vector((s * 6, row, i * 9)))
            for c, w, deep in tongues:
                d = abs(s - c) / w
                if d < 1:                               # soft when it came through, so it hangs in a rounded lip
                    a = max(a, .047 + deep * (1 - d * d) ** .62 * (.80 + .55 * noise.noise(Vector((s * 3.4, row * 3, i)))))
            return a + .012 * noise.noise(Vector((s * 23, row, i)))
        cuts, s = [0], 0
        while s < n:
            a = hang_(s)
            s = min(n, s + ((.24 if a else .34) if near else (.19 if a > .075 else .38)) * own.uniform(.85, 1.15))
            cuts.append(s)
        if near:                                         # more of them where the edge of a tongue turns
            cuts += [c + w * d for c, w, _ in tongues for d in (-1, -.87, -.50, 0, .50, .87, 1) if 0 < c + w * d < n]
            cuts.sort()
            cuts = [0, *(b for a, b in zip(cuts, cuts[1:]) if b - a > .012 and n - b > .012), n]
        rows_ = []
        for s in cuts:
            a, lump = hang_(s), .5 + .5 * noise.noise(Vector((s * 3.3, row * 2, i * 5)))
            thick = .016 + (a - .04) * (.20 + .34 * lump)
            shape = [(-.055, .020), (-.050, .008), (-.048, -.004), (-.050, -.012), (-.055, -.022), (-.060, -.030)] if not a else [
                (-.050, .030), (thick * .55, .0275), (thick, .004 - a * .10), (thick * (.95 + .3 * lump), -a * .52), (thick * .72, -a * .88), (-.012, -a - .004)]
            ring = []
            for c, (out, up) in enumerate(shape):
                if a and 0 < c < 5:
                    out += .011 * noise.noise(Vector((s * 13, c * 2.7 + row, i)))
                    up += .006 * noise.noise(Vector((s * 17, c * 3.1 + row, i + 7)))
                if near or c != 3:
                    (x, yy, z), _ = on(i, s, edge + up, SEE + out)
                    ring.append((x, yy, z))
            rows_.append(ring)
        old = mix("#ffffff", "#d8cab2", rng.random())
        keys.sheet(lambda u, v, g=rows_: g[round(u * (len(g) - 1))][round(v * (len(g[0]) - 1))], len(rows_) - 1, len(rows_[0]) - 1, "key_plaster", colour=lambda q, c=old: mix(c, "#a2937f", max(0, min(1, .16 + .8 * noise.noise(q * 2.1)))))
        y += LATH + GAP
        row += 1

for i, zs in STUDS.items():
    for z in zs:
        q, yaw = on(i, at_z(i, z), 2.7, SEE + STUD_D / 2)
        lean = (rng.uniform(-.4, .4), yaw + rng.uniform(-1.5, 1.5), rng.uniform(-.5, .5))
        timber(studs, (STUD_W, 5.6, STUD_D), q, "sawn", lean, bevel=.024, step=.28, chip=.9, colour=mix("#ffffff", "#d3bda2", rng.random()))
        r.collider((STUD_W, 5.6, STUD_D), q, lean)
# A post in each corner, where the walls meet.
for i, (x, z) in enumerate(plan):
    sx, sz = (1 if x > 0 else -1), (1 if z > 5 else -1)
    timber(studs, (.52, 5.7, .52), (x - sx * .02, 2.7, z - sz * .02), "sawn", (0, sx * sz * 4, 0), bevel=.022, step=.4, colour="#e2cfb4")

# -- the ways out --------------------------------------------------------------------------------------------
# The shape is furniture.GNAWED, which has another in every room these lead to; here it is near enough to see the teeth.
ROUND, _ = through([(x * K, y * K, 0) for x, y in f.GNAWED], steps=4)
chips = r.part("shavings", lm=0)
BEANS = ((.62, .52, 20), (.74, .66, 100), (-.70, .75, 160), (.50, .80, 60))     # coffee, by the kitchen


def gnawed_through(p, wide, high, deep, back, seed):
    """A length of board standing on the floor, its foot gnawed through, from z = deep to z = -back."""
    own, off = random.Random(seed), Vector((seed * 3.7, 0, 0))
    n = len(ROUND)
    run = [0]
    for a, b in zip(ROUND, ROUND[1:]):
        run.append(run[-1] + (b - a).length)
    outward = []
    for k in range(n):
        d = ROUND[min(n - 1, k + 1)] - ROUND[max(0, k - 1)]
        outward.append(Vector((-d.y, d.x, 0)).normalized() if d.length else Vector((0, 1, 0)))
    depth = (deep, deep - .018, deep - .055, deep - .11, deep - .19, deep - .29, deep - .39, -back + .05, -back)
    flare = (.052, .030, .014, .004, 0, .002, .004, .014, .034)
    rows = []
    for z, wider in zip(depth, flare):
        row = []
        for k, (q, o) in enumerate(zip(ROUND, outward)):
            # Bites, each about as broad as three fingers, that leave a ridge between one and the next.
            bite = .5 + .5 * math.sin(run[k] * 30 + 2.4 * noise.noise(Vector((z * 5, run[k] * 2, 0)) + off) + z * 6)
            far = wider * (.80 + .4 * bite) + .016 * (bite - .6) + .014 * noise.noise(Vector((run[k] * 6, z * 9, 3)) + off)
            v = q + o * far
            row.append((v.x, max(0, v.y) if 0 < k < n - 1 else 0, z))
        rows.append(row)
    p.sheet(lambda u, v: rows[round(v * (len(rows) - 1))][round(u * (n - 1))], n - 1, len(rows) - 1, "gnawed", uv_scale=(run[-1] / .52, (deep + back) / .52), soft_to=35)
    x0, x1, c = -wide / 2, wide / 2, .02
    ou, ov = own.random(), own.random()
    lay = lambda q: (q.x + ou * 2, q.y + q.z + ov * 2)
    face = lambda points, mat="sawn_board": p.mesh(points, [range(len(points))], mat, closed=False, uv_all=lay, colour="#ecdcc8")
    front = rows[0]
    # In three, so that no face is a ring with a slit in it: left of the hole, right of it, and over it.
    left = min(range(n), key=lambda k: abs(front[k][1] - .55) + (k > n // 2) * 9)
    right = min(range(n), key=lambda k: abs(front[k][1] - .55) + (k < n // 2) * 9)
    ya, yb = front[left][1], front[right][1]
    face([(x0, 0, deep), *front[:left + 1], (x0, ya, deep)])
    face([*front[right:], (x1, 0, deep), (x1, yb, deep)])
    face([(x0, ya, deep), *front[left:right + 1], (x1, yb, deep), (x1, high - c, deep), (x0, high - c, deep)])
    face([(x0, high - c, deep), (x1, high - c, deep), (x1, high, deep - c), (x0, high, deep - c)])
    face([(x0, high, deep - c), (x1, high, deep - c), (x1, high, -back), (x0, high, -back)])
    for x, s_ in ((x0, -1), (x1, 1)):
        ring = [(x, 0, deep), (x, high - c, deep), (x, high, deep - c), (x, high, -back), (x, 0, -back)]
        p.mesh(ring if s_ < 0 else ring[::-1], [range(5)], "sawn_board", closed=False, uv_all=lambda q: (q.z * .2, q.y), colour="#ecdcc8")
    # Splinters: wood breaks along the grain, so they lie along it.
    for _ in range(9):
        k = own.randrange(3, n - 3)
        q, s_ = Vector(front[k]), own.choice((-1, 1))
        long, r_ = own.uniform(.03, .085), own.uniform(.007, .013)
        end = q + Vector((-s_ * long if abs(outward[k].x) < .6 else -math.copysign(long, outward[k].x), own.uniform(-.02, .02), own.uniform(.004, .030)))
        root = q + outward[k] * .02 + (q - end) * .4 - Vector((0, 0, .012))
        p.tube([root, q + Vector((0, 0, .002)), end], [r_, r_ * .8, .0008], "gnawed", 4, caps=False, colour="#fff0d6")
    return rows


for number, (way, (i, s)) in enumerate(HOLES.items()):
    q, yaw = on(i, s)
    n = math.dist(*wall(i))
    p = r.part("way_" + way, q, (0, yaw, 0), hole=dict(way=way, yaw=yaw, out=1.12, handle=.4), smooth_angle=50)
    # Two boards with it in the middle: the end walls are no longer than that.
    wide = 2.1 if n > 5 else n + .2
    P = lambda x, y, z: (x, y, z)
    gnawed_through(p, wide, SKIRT, .18, .34, number + 1)
    # Past it, a bit of the floor out there, and the rest of the world, which is a picture.
    p.sheet(lambda u, v: P((.5 - u) * 3.4, .006, -.30 - 1.35 * v), 1, 1, "floor_" + way)
    R = 1.55
    p.sheet(lambda u, v: P(math.sin(math.radians(68 - 136 * u)) * R * 1.12, 1.70 * v - .09, -.34 - math.cos(math.radians(68 - 136 * u)) * R * .85), 14, 1, "out_" + way, uv_scale=(1, .86), uv_at=(0, .08))
    p.mesh([P(-1.7, 1.55, -.34), P(1.7, 1.55, -.34), P(1.7, 1.55, -1.9), P(-1.7, 1.55, -1.9)], [(0, 1, 2, 3)], "gap_dark", closed=False)
    # What came out of it is still lying there.
    for _ in range(17):
        x, z = rng.gauss(0, .42), .20 + abs(rng.gauss(0, .26))
        e = rng.uniform(.012, .034)
        (cx, cy, cz), _ = on(i, s + x, 0, z)
        a = rng.uniform(0, math.tau)
        d, curl = Vector((math.cos(a), 0, math.sin(a))) * e * 1.6, rng.uniform(.2, 1.1)
        side = Vector((-math.sin(a), 0, math.cos(a))) * e * .42
        tone = mix("#ffffff", "#d9b988", rng.random())
        if any(math.hypot(cx - bx, cz - bz) < .062 + e * 1.6 for bx, bz, _ in BEANS):
            continue
        # Each is a curl off one tooth: thin where the tooth went in and where it came out.
        chips.sheet(lambda u, v: Vector((cx, .0035 + e * curl * (2 * v - 1) ** 2 + (u - .5) * e * .5 * (v - .5), cz)) + d * (v - .5) * 2 + side * (u - .5) * 2 * (1.25 * math.sin(math.pi * (.10 + .84 * v)) ** .8), 1, 3, "gnawed", both=True, colour=tone)
    x, y, z = place(q, (0, yaw, 0)) @ Vector((0, .75, -.7))
    r.light((x, y, z), {"kitchen": "#ffd9a6", "hall": "#ffe6c8", "pictures": "#ffb3a2", "dinner": "#ffcf94"}[way], .9, 3.0, bulb=.2)

# -- what gives way: glass with a web in it, what the frame keeps of it, and splinters -----------------------------------

r.mat("crack_line", "#eef5f6", gloss=.35, twosided=True)


def euler(m):
    if abs(m[1][2]) > .99999:
        return -90 * math.copysign(1, m[1][2]), math.degrees(math.atan2(-m[2][0], m[0][0])), 0
    return (math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


def clipped(poly, outline):
    """What of a flat shape lies within an outline that has no dents. Both go anticlockwise."""
    for a, b in zip(outline, outline[1:] + outline[:1]):
        side = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        kept = []
        for q, w_ in zip(poly, poly[1:] + poly[:1]):
            u, v = side(q), side(w_)
            if u >= 0:
                kept.append(q)
            if u * v < 0:
                kept.append((q[0] + (w_[0] - q[0]) * u / (u - v), q[1] + (w_[1] - q[1]) * u / (u - v)))
        poly = kept
    return poly if len(poly) > 2 else []


def flat_shapes(p, shapes, mat, z=0, both=True, **kw):
    """Flat shapes of (x, y), seen from +z, and from behind too unless nobody can get there."""
    points, faces = [], []
    for s in shapes:
        for way in (1, -1) if both else (1,):
            n = len(points)
            points += [(x, y, z - (way < 0) * .0006) for x, y in s]
            faces.append([n + i for i in range(len(s))][::way])
    if faces:
        p.mesh(points, faces, mat, closed=False, **kw)


def streak(a, b, wa, wb):
    d = math.dist(a, b) or 1
    x, y = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    return [(a[0] - x * wa, a[1] - y * wa), (b[0] - x * wb, b[1] - y * wb), (b[0] + x * wb, b[1] + y * wb), (a[0] + x * wa, a[1] + y * wa)]


def edges_(p, lines, lift):
    """Broken edges catch the light: thin and white, a little in front of the glass."""
    flat_shapes(p, [s for s in lines if s], "crack_line", lift, False)


def web(p, outline, mat, hit, own, hole=.03, spokes=8, wide=.0017, lift=.003, both=True, **kw):
    """A pane that has been hit once: a hole, cracks running out from it, and others from each of those to the next."""
    rows = [hole, hole * 2.9, hole * 7, 3 * max(math.dist(hit, q) for q in outline)]
    at = []
    for i in range(spokes):
        a = math.tau * (i + own.uniform(-.32, .32)) / spokes
        at.append([(hit[0] + math.cos(a) * q * k, hit[1] + math.sin(a) * q * k) for q, k in zip(rows, (own.uniform(.7, 1.3), own.uniform(.75, 1.25), own.uniform(.75, 1.25), 1))])
    cells, lines = [], []
    for A, B in zip(at, at[1:] + at[:1]):
        cells += [clipped([A[j], A[j + 1], B[j + 1], B[j]], outline) for j in range(3)]
        lines += [clipped(streak(A[j], A[j + 1], wide * (1, .8, .55)[j], wide * (.8, .55, .3)[j]), outline) for j in range(3)]
        lines += [clipped(streak(A[j], B[j], wide * (1.2, .7, .5)[j], wide * (1.2, .7, .5)[j]), outline) for j in range(2) if own.random() < (1, .8)[j]]
    flat_shapes(p, [c for c in cells if c], mat, 0, both, **kw)
    edges_(p, lines, lift)


def jagged(p, outline, mat, own, hit=None, spokes=8, lift=.003, both=True, **kw):
    """What the putty still has hold of when the rest is on the floor: daggers, all pointing to where it was hit."""
    if hit is None:
        k = own.uniform(.35, .65), own.uniform(.35, .65)
        hit = tuple(min(q[c] for q in outline) + k[c] * (max(q[c] for q in outline) - min(q[c] for q in outline)) for c in (0, 1))
    far = 3 * max(math.dist(hit, q) for q in outline)
    ways = [math.tau * (i + own.uniform(-.34, .34)) / spokes for i in range(spokes)]

    def to_edge(a):
        x, y = hit[0] + math.cos(a) * far, hit[1] + math.sin(a) * far
        return max(math.dist(hit, q) for q in clipped(streak(hit, (x, y), .0005, .0005), outline))
    teeth, lines = [], []
    for i, a in enumerate(ways):
        b = ways[(i + 1) % spokes] + (math.tau if i == spokes - 1 else 0)
        if own.random() < .14:
            continue
        c = a + (b - a) * own.uniform(.25, .75)
        q = [(hit[0] + math.cos(w_) * d, hit[1] + math.sin(w_) * d) for w_, d in (
            (a, to_edge(a) * own.uniform(.66, 1)), (a, far), (b, far), (b, to_edge(b) * own.uniform(.66, 1)), (c, to_edge(c) * own.choice((own.uniform(.28, .5), own.uniform(.5, .8), own.uniform(.7, .95)))))]
        teeth.append(clipped(q, outline))
        lines += [clipped(streak(q[u], q[v], .0014, .0008), outline) for u, v in ((3, 4), (4, 0))]
    flat_shapes(p, [s for s in teeth if s], mat, 0, both, **kw)
    edges_(p, lines, lift)


def slivers(p, at, spread, count, mat, own, size=.05, thick=.004, **kw):
    """Bits of it, lying where they fell. spread is how far, x and z."""
    for _ in range(count):
        s, a = size * own.uniform(.45, 1.2), own.uniform(0, 6)
        o = [(math.cos(a + t) * s * own.uniform(.5, 1), math.sin(a + t) * s * own.uniform(.35, .8)) for t in (0, 1.9, 3.9)]
        p.prism(o, thick, (at[0] + own.uniform(-1, 1) * spread[0], at[1] + .0005, at[2] + own.uniform(-1, 1) * spread[1]), mat, (own.uniform(0, 1.5), 0, own.uniform(0, 1.5)), **kw)


def glazing(name, m, lights, mat, hit, seed, both=True, spokes=8, hole=.03, keep=(), wide=.0017, **more):
    """A window as it is, as it is once something sharp has been through it, and as it is after that. m is where, +z the way
    it is looked at from; lights are its panes, as outlines; hit is where. It hands back the broken one, for bits on the sill."""
    own, at, rot = random.Random(seed), tuple(m.translation), euler(m)
    whole = r.part(name, at, rot, shatter=dict(of="glass", cracked=name + "_cracked", broken=name + "_broken", **more), turned=True, loose=True)
    cracked, broken = (r.part(name + tail, at, rot, turned=True, loose=True) for tail in ("_cracked", "_broken"))
    flat_shapes(whole, lights, mat, 0, both)
    for k, light in enumerate(lights):
        here = len(clipped([(hit[0] - .001, hit[1] - .001), (hit[0] + .001, hit[1] - .001), (hit[0], hit[1] + .001)], light)) > 2
        if here:
            web(cracked, light, mat, hit, own, hole, wide=wide, both=both)
        else:
            flat_shapes(cracked, [light], mat, 0, both)
        if k in keep:
            flat_shapes(broken, [light], mat, 0, both)
        else:
            jagged(broken, light, mat, own, hit if here else None, spokes, both=both)
    return whole, broken


# -- a few things made more than once --------------------------------------------------------------------------
def strip(p, rings, mat, **kw):
    """A skin through rings of points, not closed at either end. Rings that rise, going round from x to z, face outwards."""
    n = len(rings[0])
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    rows = [[b.verts.new(q) for q in ring] for ring in rings]
    tu, tv = r.tiles(mat)
    around = max(1, round(max(sum(math.dist(a, c) for a, c in zip(ring, ring[1:] + ring[:1])) for ring in rings) / tu))
    run = 0
    for lo, hi, one, two in zip(rows, rows[1:], rings, rings[1:]):
        step = sum(math.dist(a, c) for a, c in zip(one, two)) / n / tv
        for i in range(n):
            j = (i + 1) % n
            for l, w in zip(b.faces.new([lo[i], hi[i], hi[j], lo[j]]).loops, ((i, 0), (i, 1), (i + 1, 1), (i + 1, 0))):
                l[uv].uv = (w[0] / n * around, run + w[1] * step)
        run += step
    soft = kw.pop("soft", 60)
    flat, n0 = kw.pop("flat", None), len(p.bm.faces)
    p._take(b, mat, Matrix(), uv="keep", soft_to=soft, **kw)
    if flat:                         # a matrix that the picture is laid flat in, for what is nearer a plate than a pipe
        back = flat.inverted()
        p.bm.faces.ensure_lookup_table()
        p.bm.normal_update()
        for f_ in p.bm.faces[n0:]:
            for l in f_.loops:
                q, way = back @ l.vert.co, back.to_3x3() @ f_.normal
                # Down its sides the picture goes on over the edge, or it would be drawn out there.
                if abs(way.y) >= .55 * way.length:
                    l[p.uv].uv = (q.x / tu, q.z / tv)
                elif abs(way.x) > abs(way.z):
                    l[p.uv].uv = (q.y / tu, q.z / tv)
                else:
                    l[p.uv].uv = (q.x / tu, q.y / tv)


def match(p, a, b, burnt=False, seg=12):
    """Two millimetres square, and as long as from a to b, with its head at b. Split, not sawn, so not quite straight; its
    end has been in paraffin, and the head ran down it a little before it set."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    yaw, pitch = math.degrees(math.atan2(d.x, d.z)), -math.degrees(math.asin(max(-1, min(1, d.y))))
    long, pale, own = (b - a).length, mix("#ffffff", "#ecd6b0", rng.random()), rng.uniform(0, 99)

    def skin(q):
        t = (q - a).dot(d) / long
        if not burnt:
            return mix(pale, "#d9b277", max(0, min(1, (t - .72) * 5)))
        return mix(pale, "#1b1614", max(0, min(1, (t - .30 + .10 * noise.noise(Vector((own, t * 9, 0)))) * 5)))
    timber(p, (.0235, .0235, long), (a + b) / 2, "matchwood", (pitch, yaw, rng.uniform(0, 90)), bevel=.0024, step=long / 4.99, colour=skin, bow=.004)
    black = lambda q: mix("#1d1917", "#3a332e", .5 + noise.noise(q * 60))
    # From the wood out over the top; what is burnt has shrunk and cracked.
    k = .84 if burnt else 1
    prof = [(.0130, -.062), (.0160, -.054), (.0195 * k, -.040), (.0222 * k, -.022), (.0212 * k, -.002), (.0150 * k, .013), (.0060, .0195), (0, .0205)]
    p.lathe(prof, tuple(b), "grit", seg, (pitch + 90, yaw, 0), caps=False, colour=black if burnt else "#c23a2c", wobble=.22 if burnt else .07)


def reel(p, at, thread, h=.42, rad=.165, top=True):
    """A cotton reel, standing."""
    x, y, z = at
    e = h * .13
    for turn_, y0 in ((1, 0), (-1, h)):                  # turned, with a ring cut in the edge of it by the chisel
        rim = [(rad * .86, 0), (rad * .97, .006), (rad, .014), (rad, e * .36), (rad * .985, e * .42), (rad, e * .48), (rad * .99, e * .62), (rad * .72, e)]
        p.lathe([(a, y0 + turn_ * b) for a, b in rim][::turn_], at, "matchwood", 32)
    # Thread, wound in rows that do not quite lie flat.
    prof = [(rad * .60, e * .9)]
    for i in range(9):
        prof.append((rad * (.87 + .022 * math.sin(i * 2.3) - .06 * abs(2 * i / 8 - 1) ** 4), e + (h - 2 * e) * i / 8))
    prof.append((rad * .60, h - e * .9))
    p.lathe(prof, at, "thread", 32, caps=False, colour=thread, wobble=.012)
    # One turn of it that slipped, and the end, that came out of its nick.
    a0, big = rng.uniform(0, math.tau), rad * .885
    line = [(x + math.cos(a0 + t * .33) * big, y + h * (.30 + .30 * t / 19 + .02 * math.sin(t)), z + math.sin(a0 + t * .33) * big) for t in range(20)]
    cord(p, line, .0040, thread, seg=5)
    a1 = a0 + 19 * .33
    out = lambda t: Vector((math.cos(a1 + t), 0, math.sin(a1 + t)))
    base = Vector((x, y, z))
    loose_end = [Vector(line[-1]), base + out(.4) * (rad * .98) + Vector((0, h * .55, 0)), base + out(.7) * (rad * 1.12) + Vector((0, h * .30, 0)), base + out(.95) * (rad * 1.18) + Vector((0, .05, 0)), base + out(1.2) * (rad * 1.30) + Vector((0, .006, 0)), base + out(1.55) * (rad * 1.62) + Vector((0, .005, 0)), base + out(1.6) * (rad * 1.95) + Vector((0, .005, 0))]
    cord(p, through(loose_end, steps=3)[0], .0040, thread, seg=5)
    if top:
        p.cyl(rad * .24, .004, (x, y + h - .001, z), "gap_dark", seg=16)


def hull(p, rings, mat, way, **kw):
    """strip, but turned so that it faces the way that is asked for: way(the middle of a face) points off it."""
    a, b, c, d = Vector(rings[0][0]), Vector(rings[1][0]), Vector(rings[1][1]), Vector(rings[0][1])
    out = (b - a).cross(c - a) + (c - a).cross(d - a)
    strip(p, rings if out.dot(way((a + b + c + d) / 4)) > 0 else rings[::-1], mat, **kw)


skin_of = hull                       # further down that name is a piece of the launcher


def button(p, at, rad, colour, rot=(0, 0, 0), thick=.036, sewn=None, lies=False):
    """Turned from a sheet, dished, and drilled four times: one can see through it. A quarter of it is made round each hole."""
    m = place(at, rot)
    own = Vector((rad * 91, at[0] * 13, at[2] * 17))
    light = sum(rgb(colour)) > .6

    def horn(q):                         # it was poured, not painted
        t = .5 + .9 * noise.noise(own + q * 7) + .35 * noise.noise(own + q * 19)
        return mix(colour, "#8f7a58" if light else "#8fa39a", max(0, min(1, t)) * (.26 if light else .20))
    points, faces, index = [], [], {}

    def point(x, y, z):
        k = (round(x, 6), round(y, 6), round(z, 6))
        if k not in index:
            index[k] = len(points)
            points.append((x, y, z))
        return index[k]
    c, hole, inner = rad * .24, rad * .092, rad * .62
    flat_ = thick * .56
    edge = [(inner, flat_ + thick * .02), (.72 * rad, thick * .64), (.79 * rad, thick * .86), (.855 * rad, thick * .985), (.92 * rad, thick * .97), (.98 * rad, thick * .78), (rad, thick * .52), (.975 * rad, thick * .22), (.90 * rad, thick * .04), (inner, 0)]
    away = [(0, 0), *((k * inner, -45) for k in (.40, .70)), *((inner, -45 + 7.5 * k) for k in range(13)), *((k * inner, 45) for k in (.70, .40))]
    for quarter in range(4):
        turn_ = math.radians(45 + 90 * quarter)
        spun = lambda x, z: (x * math.cos(turn_) - z * math.sin(turn_), x * math.sin(turn_) + z * math.cos(turn_))
        rows = []
        for k_, (far, a) in enumerate(away):
            x, z = far * math.cos(math.radians(a)), far * math.sin(math.radians(a))
            ux, uz = -math.cos(math.tau * k_ / len(away)), -math.sin(math.tau * k_ / len(away))
            ring = [(x, z, flat_ + thick * .02 * (far / inner) ** 2), *((c + ux * hole * k, uz * hole * k, y) for k, y in ((1.30, flat_), (1.10, flat_ - .0012), (1, flat_ - .0050), (1, .0030), (1.14, 0))), (x, z, 0)]
            rows.append([point(*(lambda q: (q[0], y, q[1]))(spun(x_, z_))) for x_, z_, y in ring])
        for one, two in zip(rows, rows[1:] + rows[:1]):
            faces += [[one[k], one[k + 1], two[k + 1], two[k]] for k in range(4 if lies else 6)]      # what it lies on hides its back
    around = [[point(r_ * math.cos(math.radians(7.5 * k)), y, r_ * math.sin(math.radians(7.5 * k))) for k in range(48)] for r_, y in edge]
    for one, two in zip(around, around[1:-1] if lies else around[1:]):
        faces += [[one[k], two[k], two[(k + 1) % 48], one[(k + 1) % 48]] for k in range(48)]
    level = lambda q: Vector((0, 1, 0)) if q.y > flat_ - 1e-5 and math.hypot(q.x, q.z) < inner + 1e-5 else Vector()
    p.mesh(points, faces, "bakelite", at, rot, _round=True, colour=horn, normal=level)
    if lies:                                 # what one sees down the holes: the dark where the thread goes, or the lid it lies on
        for k in range(4):
            a = math.radians(45 + 90 * k)
            p.lathe([(hole * 1.12, .0012), (0, .0012)], m @ Vector((c * math.cos(a), 0, c * math.sin(a))), "gap_dark" if sewn else "enamel", 12, rot, caps=False)
    if sewn:
        for s in (-1, 1):
            q = [m @ Vector((x * c * .707, flat_ + y, s * x * c * .707)) for x, y in ((-1.04, -.018), (-1.0, .001), (-.5, .011 + .006 * (s > 0)), (0, .0125 + .0125 * (s > 0)), (.5, .011 + .006 * (s > 0)), (1.0, .001), (1.04, -.018))]
            for side in (-1, 1):             # twice through each hole
                cord(p, through([e + m.to_3x3() @ Vector((side * .0050 * s, 0, side * .0050)) for e in q], steps=2)[0], .0058, sewn, seg=6, caps=False)


def matchbox(p, m, size, colour, out=0.0, sleeve=True, pull=None, label=False):
    """Lies with its long side along x and its tray coming out towards +x. m: where the middle of its underside is.
    The sleeve is one piece of card bent round four times, with coloured paper on it; where it was cut the card shows. The tray
    is another, with its ends folded over double and its corners glued in."""
    w, h, d = size
    t = .007
    e = m.to_euler("YXZ")
    rot = (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))
    P = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    turned = lambda v: m.to_3x3() @ Vector(v)
    grey, inside = "#b9ad97", "#d9cdb4"
    if sleeve:
        def bent(x, off, round_):
            """The section of it at x, off in from the outside."""
            path = []
            rr = max(.0015, round_ - off)
            for k, (sy, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
                for a in (0, 30, 60, 90):
                    b_ = math.radians(180 + 90 * k + a)          # a corner from the way we came to the way we go
                    path.append(P(x, h / 2 + sy * (h / 2 - off - rr) + rr * math.cos(b_), sz * (d / 2 - off - rr) + rr * math.sin(b_)))
            return path
        mid = m @ Vector((0, h / 2, 0))
        axis = turned((1, 0, 0))
        off_ = lambda q: (q - mid) - axis * (q - mid).dot(axis)
        worn_ = lambda q: mix(colour, "#cbbfa6", max(0, min(.55, (abs((q - mid).dot(axis)) / (w / 2) - .985) * 40)) * (.5 + noise.noise(q * 31)))
        outer = [bent(x, 0, .012) for x in (-w / 2, -w / 2 + .010, w / 2 - .010, w / 2)]
        hull(p, outer, "card_", off_, colour=worn_, soft=50)
        for x in (-1, 1):                                # the cut ends of it
            hull(p, [bent(x * w / 2, 0, .012), bent(x * w / 2, t, .012)], "card_", lambda q, x=x: axis * x, colour=grey)
        hull(p, [bent(-w / 2, t, .012), bent(w / 2, t, .012)], "card_", lambda q: -off_(q), colour=grey, soft=50)
        for z in (-1, 1):
            p.box((w - .02, h * .70, .002), P(0, h / 2, z * (d / 2 + .0012)), "striker", rot, bevel=0)
        if label:                                        # what is printed on the lid, on paper of its own
            lw, ld, up = (w - .006) / 2, (d - .024) / 2, h + .0034
            p.sheet(lambda u, v: P((1 - 2 * u) * lw, up, (1 - 2 * v) * ld), 1, 1, "label", uv_scale=(1, 1))
            hull(p, [[P(x, y, z) for x, z in ((-lw, -ld), (lw, -ld), (lw, ld), (-lw, ld))] for y in (h - .001, up)], "card_", off_, colour="#d9c9a4", soft=0)
    iw, ih, id_ = w - .012, h - 2 * t - .006, d - 2 * t - .006
    y0 = t + .003 if sleeve else 0
    thumbed = lambda q: mix(inside, "#8d7a5e", max(0, min(.6, .34 * noise.noise(q * 11) + .9 * ((m.inverted() @ q).y - y0 - ih * .72) / ih)))

    def fold(a, b, thick, high):
        """A wall of the tray from a to b, (x, z), with a fold along the top."""
        a, b = Vector(a), Vector(b)
        n_ = Vector((-(b - a).y, (b - a).x)).normalized() * thick / 2
        shape = [(1, 0), (1, high - thick * .5), (.72, high - thick * .16), (0, high), (-.72, high - thick * .16), (-1, high - thick * .5), (-1, 0)]
        p.loft([[P(q.x + n_.x * k, y0 + t + y, q.y + n_.y * k) for k, y in shape] for q in (a, b)], "card_", soft=False, colour=thumbed)
    p.box((iw, t, id_), P(out, y0 + t / 2, 0), "card_", rot, bevel=0, colour=inside)
    thin, twice = .006, .011
    for z in (-1, 1):
        fold((out - iw / 2 + twice, z * (id_ - thin) / 2), (out + iw / 2 - twice, z * (id_ - thin) / 2), thin, ih - t - .003)
    for x in (-1, 1):
        fold((out + x * (iw - twice) / 2, -id_ / 2), (out + x * (iw - twice) / 2, id_ / 2), twice, ih - t)
    for z in (-1, 1):                                    # the tabs that hold a corner, glued to the inside of the end
        p.box((.004, (ih - t) * .80, .062), P(out + iw / 2 - twice - .0018, y0 + t + (ih - t) * .40, z * (id_ / 2 - thin - .031)), "card_", rot, bevel=0, colour="#c6b99e")
    if pull:
        q = P(out + iw / 2 + .020, y0 + ih / 2, 0)
        p.ball(.024, q, "bakelite", seg=18, colour=pull)
        p.lathe([(.013, .0), (.0125, .003), (.007, .005), (.006, .010)], P(out + iw / 2, y0 + ih / 2, 0), "nickel", 12, (rot[0], rot[1], rot[2] - 90))


def nail(p, a, b, rad=.016, head=True):
    """From its head at a to where it goes in, at b."""
    p.tube([a, b], rad, "old_iron", 10)
    if head:
        d = (Vector(b) - Vector(a)).normalized()
        # A round head, a little off the square, with a rim where the hammer spread it.
        big, turn_ = rad * 2.4, rng.uniform(.88, 1.0)
        p.tube([Vector(a) - d * .0135, Vector(a) - d * .012, Vector(a) - d * .009, Vector(a) + d * .006, Vector(a) + d * .010], [big * .70, big * .92 * turn_, big, big * .97, big * .6], "old_iron", 14)


# -- the fairy lights ----------------------------------------------------------------------------------------------
# One string, hooked over whatever nails there are, from the hole that somebody pulled it in by to the far corner.
side = lambda z, s, y, d=STUD_D + SEE + .05: (((xl(z) + d) if s < 0 else (xr(z) - d)), y, z)
HOOKS = [(-1.12, 3.55, .30), side(2.3, -1, 3.05), side(4.3, 1, 3.22), side(6.35, -1, 3.02), side(8.35, 1, 3.26), side(10.4, -1, 3.04), side(12.4, 1, 3.20), side(14.45, -1, 3.06), (1.17, 3.40, 15.72)]
string = r.part("string", loose=True)
nails = r.part("nails")
bulbs = []
line = [Vector((-1.24, 3.75, .10)), Vector(HOOKS[0])]
order = ["fairy_warm", "fairy_sea", "fairy_amber", "fairy_warm", "fairy_rose", "fairy_warm", "fairy_blue", "fairy_amber"]
for k, (a, b) in enumerate(zip(HOOKS, HOOKS[1:])):
    a, b = Vector(a), Vector(b)
    sag = (.34, .46, .42, .50, .40, .47, .43, .40)[k]
    hang = lambda t: a.lerp(b, t) - Vector((0, 4 * sag * t * (1 - t), 0))
    line += [hang(t / 8) for t in range(1, 9)]
    for t in ((.27, .73) if k % 3 else (.18, .50, .82)):
        bulbs.append(hang(t))
line += [Vector((1.24, 2.7, 15.80)), Vector((1.22, 2.05, 15.74))]
bulbs.append(Vector((1.22, 2.05, 15.74)))
for dx in (-.013, .013):            # two flexes, twisted round each other
    path, n = [], 0
    for a, b in zip(line, line[1:]):
        for t in range(3):
            n += 1
            path.append(a.lerp(b, t / 3) + Vector((dx * math.cos(n * 1.1), dx * math.sin(n * 1.1), 0)))
    string.tube(path + [line[-1]], .0125, "wick_wax", 5, colour="#2f5a3c")
for k, q in enumerate(HOOKS):
    q = Vector(q)
    if 0 < k < len(HOOKS) - 1:
        s = 1 if q.x > 0 else -1
        nail(nails, q + Vector((-s * .03, .055, 0)), q + Vector((s * .22, -.055, 0)), .019)
    else:
        nail(nails, q + Vector((-.06 if q.x > 0 else .06, .05, .06 if k == 0 else -.06)), q + Vector((.32 if q.x > 0 else -.32, -.03, -.02 if k == 0 else .05)), .019)
for k, q in enumerate(bulbs):
    mat = order[k % len(order)]
    lean = (rng.uniform(-9, 9), rng.uniform(0, 360), rng.uniform(-9, 9))
    b = r.part("fairy", tuple(q), swing=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.3, stiffness=22, damping=1.3, push=26, limit=28, radius=.24, at_local=[0, -.40, 0]),
               flash=dict(slot=mat, colour=GLOWS[mat], power=1.5, fade=1.8, radius=.24, at_local=[0, -.40, 0]))
    # Its holder: moulded, with two rings to pull it out by, a lip round the glass, and a saddle that the flex goes through.
    b.lathe([(.012, .040), (.040, .030), (.049, -.014), (.094, -.028), (.104, -.046), (.103, -.092), (.112, -.099), (.112, -.115), (.103, -.122), (.104, -.196), (.110, -.204), (.106, -.225), (.084, -.226)][::-1], (0, 0, 0), "wick_wax", 16, lean, colour="#2f5a3c")
    prof = [(0, -.625), (.012, -.622), (.030, -.600), (.055, -.560), (.083, -.500), (.104, -.435), (.112, -.375), (.110, -.325), (.099, -.275), (.088, -.240), (.084, -.215)]
    m = place((0, 0, 0), lean).inverted()
    b.lathe(prof, (0, 0, 0), mat, 20, lean, uv_all=lambda c, m=m: (abs(math.atan2((m @ c).z, (m @ c).x)) / math.pi, ((m @ c).y + .625) / .41))
    r.light((q.x, q.y - .42, q.z), mix(GLOWS[mat], "#ffd9a8", .45), 1.35, 5.5, bulb=.13)

# The switch that was on the cord, hung where whoever comes in can reach it. A big lamp, a small one and hardly any.
SW = Vector((.88, 1.52, 4.115))
face = place(tuple(SW), (0, 180, 0))
sw = r.part("dimmer", tuple(SW), (0, 180, 0), loose=True, dimmer=dict(levels=[1, .3, .08], knob="dimmer_knob", turn=[0, 0, 50], text="Dim the lights", handle=.3))
half = [(math.cos(a) * .165, .20 + math.sin(a) * .165) for a in (math.pi * k / 12 for k in range(13))]
around_ = [*half, *((-x, -y) for x, y in half)]
shell_ = lambda z, by: [(x * (1 - by / .165), math.copysign(abs(y) - by, y), z) for x, y in around_]
bakes = lambda q: mix("#3a2016", "#5b3420", max(0, .5 + 1.1 * noise.noise(q * 9)))        # it was pressed out of brown dust, and shows it
# Two halves, and the dark line between them where they meet.
hull(sw, [shell_(*e) for e in ((.020, .020), (.024, .010), (.033, .003), (.044, 0), (.078, 0), (.080, .0045), (.086, .0045), (.088, 0), (.128, 0), (.139, .003), (.146, .010), (.150, .020))], "bakelite", lambda q: (q.x, q.y * .5, 0), colour=lambda q: "#120a07" if .0795 < q.z < .0865 else bakes(q))
hull(sw, [shell_(.150, .020), shell_(.150, .024), shell_(.1475, .028)], "bakelite", lambda q: (0, 0, 1), colour=bakes)
for z, ring_ in ((.1475, shell_(.1475, .028)), (.020, shell_(.020, .020)[::-1])):
    sw.mesh(ring_ if z > .1 else ring_, [range(len(ring_))], "bakelite", closed=False, colour=bakes)
for y in (-.30, .30):               # what holds the two halves together
    sw.lathe([(.027, .147), (.025, .1510), (.022, .1512), (.022, .156), (.016, .160), (0, .160)], (0, y, 0), "old_brass", 18, (90, 0, 0), caps=False)
    sw.box((.034, .0050, .0020), (0, y, .1605), "ink", (0, 0, 35 if y > 0 else -20), bevel=0)
for k, size in enumerate((.021, .014, .008)):
    a = math.radians(50 * k - 50)   # clockwise for somebody looking at it, whose right is the switch's left
    sw.lathe([(size, .148), (size * .92, .1515), (size * .6, .1538), (0, .1546)], (-math.sin(a) * .128, math.cos(a) * .128, 0), "bakelite", 20, (90, 0, 0), caps=False, colour="#ffe2ae")
for y in (-1, 1):                   # where the cord goes in
    sw.lathe([(.034, 0), (.030, .05), (.018, .07)], (0, y * .355, .085), "bakelite", 14, (0 if y > 0 else 180, 0, 0), caps=False, colour="#2a1710")
knob = r.part("dimmer_knob", tuple(face @ Vector((0, 0, .150))), (0, 180, 0), turned=True, loose=True, parent=sw)
flute = lambda rad, z, deep: [(math.cos(a) * (rad + deep * math.cos(16 * a)), math.sin(a) * (rad + deep * math.cos(16 * a)), z) for a in (math.tau * k / 80 for k in range(80))]
hull(knob, [flute(*e) for e in ((.0900, 0, .0022), (.0900, .026, .0022), (.0870, .034, .0016), (.0810, .0395, 0))], "bakelite", lambda q: (q.x, q.y, 0), colour="#e9dcc0")
knob.lathe([(.0810, .0395), (.0765, .0405), (.0740, .0385), (.0700, .0380), (0, .0392)], (0, 0, 0), "bakelite", 40, (90, 0, 0), caps=False, colour="#e9dcc0")
a = math.radians(-50)
knob.box((.010, .046, .003), (-math.sin(a) * .042, math.cos(a) * .042, .0400), "ink", (0, 0, 50 - 100), bevel=0)
top, foot = face @ Vector((0, .42, .085)), face @ Vector((0, -.42, .085))
hook = Vector(HOOKS[2])
lead = [[hook + Vector((.02, -.03, -.16)), Vector((.60, 2.72, 3.98)), Vector((.86, 2.28, 4.0)), top],
        [foot, foot + Vector((.05, -.16, -.02)), Vector((1.12, 1.05, 4.0)), Vector((1.17, 1.5, 4.03)), Vector((1.15, 2.6, 4.04)), Vector((1.19, 3.9, 4.04)), Vector((1.16, 5.2, 4.06))]]
for line_ in lead:
    q, _ = through(line_, steps=6)
    for s in (-1, 1):
        string.tube([p_ + Vector((math.cos(n * .9) * .012 * s, 0, math.sin(n * .9) * .012 * s)) for n, p_ in enumerate(q)], .0125, "wick_wax", 5, colour="#2f5a3c")
nail(nails, hook + Vector((.02, .02, -.20)), hook + Vector((.10, -.02, .02)), .017)

# -- pipes, and the flex for the lights downstairs ----------------------------------------------------------------------
pipes = r.part("pipes", solid=True, touch=dict(sounds=["metal_0", "metal_1", "metal_2"], volume=.4, size=[.4, 2.6, .4], at_local=[1.13, 1.4, 15.05]))
PX, PZ = 1.13, 15.05
pipes.tube(through([(PX, 5.3, PZ), (PX, 3.0, PZ), (PX, 1.62, PZ), (PX, 1.36, PZ), (PX - .02, 1.20, PZ + .05), (PX, 1.14, PZ + .24), (PX, 1.14, PZ + 1.3)], steps=4)[0], .108, "copper_pipe", 20)
for y in (1.72, 3.9):               # where two lengths are sweated together
    pipes.lathe([(.108, -.13), (.124, -.12), (.124, .12), (.108, .13)], (PX, y, PZ), "copper_pipe", 20, caps=False)
    pipes.lathe([(.120, -.012), (.130, 0), (.120, .012)], (PX, y - .12, PZ), "nickel", 20, caps=False)
pipes.box((.30, .08, .34), (xr(PZ) - .12, 2.55, PZ), "nickel", bevel=.012)
pipes.lathe([(.110, -.045), (.140, -.045), (.140, .045), (.110, .045)], (PX, 2.55, PZ), "nickel", 20, caps=False)
flex = r.part("flex", lm=.4)
for i, y0, zs in ((LEFT, 2.62, (-.1, 2.3, 4.3, 6.35, 8.4, 10.4, 12.4, 14.45, L + .1)), (RIGHT, 3.72, (-.1, 1.6, 4.3, 6.3, 8.35, 10.3, 12.4, 14.5, L + .1))):
    # Through a hole in each stud, and down between them.
    path = [Vector(on(i, at_z(i, z), y0 - (0 if z in STUDS[i] else rng.uniform(.10, .26)), .50 if z in STUDS[i] else .32)[0]) for z in zs]
    cord(flex, through(path, steps=4)[0], .046, "#ffffff", "flex", 10)
    for z in STUDS[i]:              # the sleeve it goes through
        q, yaw = on(i, at_z(i, z), y0, .50)
        flex.lathe([(.048, -.222), (.056, -.236), (.082, -.236), (.092, -.227), (.092, -.195), (.092, .195), (.092, .227), (.082, .236), (.056, .236), (.048, .222)], q, "white", 20, (90, 0, 0), caps=False)

# -- the drip ---------------------------------------------------------------------------------------------------------------------
CX, CZ = .98, 15.00
cork = r.part("bottle_top", (CX, 0, CZ), solid=True, touch=dict(sounds=["metal_1", "tink_1"], volume=.3))
# A crown cork, on its back: 32 millimetres over its twenty-one teeth, six high. Enamelled outside, lacquered inside, and
# with the ring of white rubber that kept the bottle shut.
FL = 21
crimp = lambda y, a0, wave: [((a0 + wave * math.cos(FL * t)) * math.cos(t), y, (a0 + wave * math.cos(FL * t)) * math.sin(t)) for t in (2 * math.pi * k / (FL * 5) for k in range(FL * 5))]
strip(cork, [crimp(.0035, .118, 0), crimp(.0050, .125, 0), crimp(.0100, .1315, 0), crimp(.0190, .1360, 0), crimp(.0300, .1400, .0016), crimp(.0440, .1465, .0062), crimp(.0585, .1530, .0085)], "tin", colour="#b03a32")
strip(cork, [crimp(.0585, .1530, .0085), crimp(.0600, .1518, .0085), crimp(.0585, .1503, .0083)], "nickel")
strip(cork, [crimp(.0585, .1503, .0083), crimp(.0440, .1440, .0060), crimp(.0300, .1378, .0015), crimp(.0190, .1335, 0), crimp(.0110, .1290, 0), crimp(.0075, .1230, 0)], "tin", colour="#c9ad72")
cork.lathe([(.1240, .0072), (.1225, .0125), (.1170, .0142), (.1115, .0125), (.1095, .0085), (.0900, .0080), (0, .0080)], (0, 0, 0), "white", 40, caps=False)
r.part("puddle", (CX, .034, CZ), loose=True, water=dict(deep=.025, rain=.7)).lathe([(.1385, 0), (0, .0005)], (0, 0, 0), "water_clear", 40, caps=False)
r.spot("bits", (CX, .62, CZ), name="drip", of="rain", size=[.02, 1.0, .02], rate=.7)

# -- just inside: a chest of drawers, and a light on it -----------------------------------------------------------------------
def at_right(z, out=0.0):
    return xr(z) - .19 - out


chest = r.part("matchboxes", solid=True, touch=dict(sounds=["wood_0", "rustle_0"], volume=.35))
BW, BH, BD = .58, .17, .36          # 58 mm by 36, and 17 deep
for k, (c, out, turn_) in enumerate((("#2f6b5c", .0, 1.5), ("#a8452f", .09, -2.5), ("#c8923a", .02, 2), ("#345a80", .14, -1))):
    m = place((at_right(3.15, .31), k * (BH + .0045), 3.15), (0, 180 + turn_, 0))
    matchbox(chest, m, (BW, BH, BD), c, out, pull=("#f0e2c0", "#1f4a63", "#7a2a2a", "#e0b25c")[k], label=k == 3)
for k in range(8):                   # there are some left in the top one
    a, z = rng.uniform(-.012, .012), (-.125 + k * .041, -.05, .03)[0 if k < 7 else 1]
    y = .031 if k < 7 else .056
    match(chest, m @ Vector((-.09, y, z)), m @ Vector((.375 + rng.uniform(-.02, .02), y + .001, z + a)))
CT = 4 * (BH + .0045) - .006         # so that the thimble stands on the lid
top_ = r.part("thimble", (at_right(3.21, .19), CT + .003, 3.21), touch=dict(sounds=["metal_2", "tink_0"], volume=.35), solid=True)
# Rolled over at the foot, with a turned line above that and another where the side ends.
top_.lathe([(.099, .010), (.102, .002), (.108, .000), (.113, .004), (.1145, .010), (.112, .017), (.1065, .0205), (.1045, .0225), (.1045, .0265), (.1068, .0295), (.1068, .0335), (.1035, .0360)], (0, 0, 0), "nickel", 40, caps=False)
# The dents are really there, thirty-two in a row and each row half a one on from the last, as a knurling wheel leaves them.
# The picture on them has the same dents, and lends each the roundness that six sides have not.
OUTER, _ = through([(.1035, .033, 0), (.0995, .070, 0), (.0962, .110, 0), (.0920, .140, 0), (.0850, .166, 0), (.0745, .186, 0), (.0700, .1925, 0)], steps=6)
run_ = [0]
for a, b in zip(OUTER, OUTER[1:]):
    run_.append(run_[-1] + (b - a).length)
DENTS, ROWS_ = 32, 9


def on_side(col, row, deep=0.0):
    """A place on the side of it, in dents round and rows up, and how it is seen from outside there."""
    t = max(0, min(1, (row + .72) / (ROWS_ + .44))) * run_[-1]
    k = next((k for k in range(1, len(run_)) if run_[k] >= t), len(run_) - 1)
    a, b = OUTER[k - 1], OUTER[k]
    q, d = a.lerp(b, (t - run_[k - 1]) / (run_[k] - run_[k - 1])), (b - a).normalized()
    out, turn_ = Vector((d.y, -d.x)), math.tau * col / DENTS
    rad, y = q.x - out.x * deep, q.y - out.y * deep
    return Vector((math.cos(turn_) * rad, y, math.sin(turn_) * rad)), Vector((math.cos(turn_) * out.x, out.y, math.sin(turn_) * out.x))


b = bmesh.new()
uv, there, facing_ = b.loops.layers.uv.new("UVMap"), {}, []


def corner(col, row, deep=0.0):
    k = (round(col % DENTS, 3), round(row, 3))
    if k not in there:
        q, n_ = on_side(col, row, deep)
        there[k] = b.verts.new(q)
        facing_.append(n_)
    return there[k]


HEX = ((0, -2 / 3), (.5, -1 / 3), (.5, 1 / 3), (0, 2 / 3), (-.5, 1 / 3), (-.5, -1 / 3))
for row in range(ROWS_):
    for k in range(DENTS):
        col = k + row % 2 * .5
        lip = [(col + x * .80, row + y * .80) for x, y in HEX]
        rim_ = [(col + x, row + y) for x, y in HEX]
        for i in range(6):
            j = (i + 1) % 6
            for at_, deep in (((rim_[i], lip[i], lip[j], rim_[j]), (0, .0004, .0004, 0)), ((lip[i], (col, row), lip[j]), (.0004, .0068, .0004))):
                face_ = b.faces.new([corner(*e, z_) for e, z_ in zip(at_, deep)])
                for l, (x, y) in zip(face_.loops, at_):
                    l[uv].uv = ((x + .25) / 4, (y + .5) / 2)
b.normal_update()
if sum(f_.normal.dot(Vector((f_.calc_center_median().x, 0, f_.calc_center_median().z))) for f_ in b.faces) < 0:
    bmesh.ops.reverse_faces(b, faces=b.faces[:])
facing_ = iter(facing_)                  # in the order that the points were made
top_._take(b, "dimpled", Matrix(), uv="keep", normal=lambda q: next(facing_))
top_.lathe([(.0715, .1890), (.0725, .1925), (.0705, .1965), (.0665, .1985)], (0, 0, 0), "nickel", 36, caps=False)
top_.lathe([(.0665, .1985), (.060, .2032), (.048, .2070), (.028, .2090), (.0235, .200)], (0, 0, 0), "dimpled", 36, caps=False, uv_all=lambda c: (c.x / .070, c.z / .0303))
# A birthday candle, stuck in the hole at the top.
top_.lathe([(.0390, .2050), (.0385, .2115), (.0350, .2140), (.0305, .2165), (.0287, .2230), (.0275, .60), (.022, .625), (.010, .618), (0, .617)], (0, 0, 0), "wick_wax", 16, caps=False, colour="#f4e4c8")
for s in (0, math.pi):
    top_.tube([(math.cos(s + t * .46) * .0265, .230 + t * .0146, math.sin(s + t * .46) * .0265) for t in range(26)], .0052, "wick_wax", 5, _smooth=True, colour="#cf6a6a")
for a, low, rad in ((.6, .47, .0062), (2.1, .54, .0050), (3.0, .40, .0070), (4.4, .52, .0055), (5.3, .33, .0062)):    # it has been lit before
    top_.tube([(math.cos(a) * .0265, y, math.sin(a) * .0265) for y in (.615, .58, low + .03, low + .008, low)], [.003, rad * .6, rad * .75, rad, rad * .5], "wick_wax", 6, _smooth=True, colour="#f4e4c8")
cord(top_, [(0, .61, 0), (.002, .645, 0), (.008, .662, 0)], .0040, "#2a2522", seg=6)
FX, FY, FZ = at_right(3.21, .19), CT + .003 + .650, 3.21
r.spot("flame", (FX, FY, FZ), name="birthday", size=[.055, .14, .055], relights=60, light=dict(colour="#ffb45e", power=1.0, reach=3.2, bulb=.05))
r.light((FX, FY + .08, FZ), "#ffb45e", .8, 3.2, bulb=.05)

# Hooks: a safety pin through the laths, and on it a hair tie.
pin = r.part("safety_pin", touch=dict(sounds=["tink_1", "tink_3"], volume=.4))
z0 = 1.35
q = lambda y, z, out: (xr(z) - out, y, z)
pin.tube(through([q(1.98, z0 - .30, SEE + .03), q(1.985, z0 - .1, SEE + .05), q(1.98, z0 + .23, SEE + .055)], steps=4)[0], .0105, "nickel", 8)
pin.tube(through([q(1.98, z0 - .30, SEE + .03), q(2.01, z0 - .345, SEE + .03), q(2.05, z0 - .35, SEE + .035), q(2.075, z0 - .31, SEE + .04), q(2.05, z0 - .275, SEE + .045), q(2.02, z0 - .30, SEE + .05), q(2.05, z0 - .345, SEE + .06), q(2.10, z0 - .30, SEE + .06), q(2.115, z0, SEE + .055), q(2.105, z0 + .23, SEE + .055)], steps=4)[0], .0105, "nickel", 8)
# The cap: a bit of tin folded over, with its edges rolled round the wire.
head_ = place(q(2.045, z0 + .27, SEE + .055), (90, 0, 0))
pin.lathe([(0, -.071), (.047, -.071), (.051, -.085), (.056, -.080), (.056, -.070), (.052, -.064), (.055, -.03), (.056, .02), (.050, .058), (.034, .080), (.014, .090), (0, .091)], tuple(head_.translation), "nickel", 20, (90, 0, 0), caps=False, scale=(.44, 1, 1.40))
tie = r.part("hair_tie", q(1.975, z0, SEE + .10), swing=dict(sounds=["cloth_0"], volume=.25, limit=25, stiffness=26))
loop_ = lambda a: Vector((.02 * math.sin(a * 2) + .012, -.27 + .275 * math.cos(a), .19 * math.sin(a) * (1 + .15 * math.cos(a))))
cord(tie, [loop_(3.9 + math.tau * k / 36) for k in range(37)], .027, "#86b6d2", "plait", 10, caps=False)
d_ = loop_(3.97) - loop_(3.83)       # where the two ends of it are pinched together, in a bit of tin
tie.lathe([(.026, -.034), (.0305, -.033), (.031, -.026), (.0300, .0), (.031, .026), (.0305, .033), (.026, .034)], loop_(3.9), "nickel", 14, (math.degrees(math.atan2(d_.z, d_.y)), 0, 0), caps=False)

# -- the sitting room: a mitten, and there was only ever the one ------------------------------------------------------------
MZ, MX = 4.36, xl(4.3) + .19 + .55
mit = r.part("mitten", (MX, 0, MZ), solid=True, lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), smooth_angle=70)
RED, SNOW = "#a5392f", "#efe3cb"


def knit(p, spine, seg, colour, close=True):
    """spine: (x, z, how wide, how high) from the cuff on. Flat below, where it lies on the floor."""
    rings = []
    for x, z, w, h in spine:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            c, s = math.cos(a), math.sin(a)
            y = h * (.42 + .58 * s) if s > 0 else h * .42 * (1 - abs(s) ** .55 * .985)
            ring.append((x + w * math.copysign(abs(c) ** .82, c), max(.006, y), z))
        rings.append(ring)
    strip(p, rings[::-1], "wool", colour=colour)
    return rings


def pattern(q):
    """Bands, with the colour changed between one row of stitches and the next."""
    return (RED, SNOW, RED, "#27495c", SNOW, "#27495c", RED, SNOW, RED)[sum(q.z > z for z in BANDS)]


BANDS = (.02, .07, .12, .22, .32, .42, .47, .52)
body = []
for t in sorted([i / 22 for i in range(23)] + [(z + .62 + e) / 1.66 for z in BANDS for e in (-.0012, .0012)]):
    z = -.62 + 1.66 * t
    w = .435 + .05 * math.sin(min(1, t * 1.6) * math.pi * .5)
    end = max(0, (t - .72) / .28)
    w *= math.sqrt(max(.0004, 1 - end ** 2.2))
    dip = .055 * math.exp(-((t - .42) / .16) ** 2)      # where people sit
    h = (.45 - dip) * (1 - .18 * t) * math.sqrt(max(.0004, 1 - end ** 3))
    body.append((.02 * math.sin(t * 4), z, w, h))
rings = knit(mit, body, 32, pattern)
for ring in (rings[0][::-1], rings[-1]):
    mit.mesh(ring, [range(32)], "wool", closed=False, colour=RED)
thumb = [(.30 + .46 * math.sin(t * 1.25) * .72, .02 + .50 * t, .155 * math.sqrt(max(.0004, 1 - max(0, (t - .55) / .45) ** 2.2)), .30 * math.sqrt(max(.0004, 1 - max(0, (t - .55) / .45) ** 2.4)) * (1 - .12 * t)) for t in (i / 13 for i in range(14))]
rings = knit(mit, thumb, 20, lambda q: RED)
for ring in (rings[0][::-1], rings[-1]):
    mit.mesh(ring, [range(20)], "wool", closed=False, colour=RED)
# The cuff: ribs, turned back once, and dark inside.
cuff = []
for z, k, h in ((-.60, 1.0, .455), (-.62, 1.05, .475), (-.90, 1.075, .485), (-.955, 1.06, .478), (-.965, 1.02, .455), (-.95, .97, .425), (-.80, .92, .395), (-.63, .88, .36)):
    ring = []
    for i in range(84):
        a = 2 * math.pi * i / 84
        c, s = math.cos(a), math.sin(a)
        rib = 1 + .022 * math.cos(28 * a)
        y = h * (.42 + .58 * s) if s > 0 else h * .42 * (1 - abs(s) ** .55 * .985)
        ring.append((.437 * k * rib * math.copysign(abs(c) ** .82, c), max(.004 if k >= 1 else .04, y * rib), z))
    cuff.append(ring)
strip(mit, cuff, "wool", colour="#7d2a24")
# The first row of it, cast on round the edge of the cuff: a cord of loops, one to each rib.
mit.tube([Vector(cuff[4][i % 84]) + Vector((0, .004 * (-1) ** (i // 3) if cuff[4][i % 84][1] > .02 else .004, -.004)) for i in range(0, 87, 3)], .0135, "wool", 5, caps=False, _smooth=True, colour="#93372e")
mit.mesh(cuff[-1][::-1], [range(84)], "gap_dark", closed=False)
mit.mesh(cuff[0], [range(84)], "gap_dark", closed=False)
for s, z in ((0, -.28), (1, .42)):
    r.spot("seat", (MX + .05, .40, MZ + z), (0, 90, 0), name="mitten seat", text="Sit")
# Cotton wool, for cushions.
wool = r.part("cotton_wool", lm=0, touch=dict(sounds=["cloth_1"], volume=.2), smooth_angle=80)
for x, y, z, rad in ((MX - .27, .555, MZ - .36, .20), (MX - .29, .50, MZ + .42, .185), (MX - .10, .472, MZ + .78, .13)):
    wad(wool, rad, (x, y, z), (1, .86, 1.05), detail=4 if rad > .15 else 3, lumps=.125, wisps=5, seed=round(rad * 1000), fine=.10, axis=2, deep=.020, thin=.0015, hairs=round(620 * rad))

# A jam jar's lid on a reel, for a table, and buttons on reels to sit on.
TX, TZ = -.32, 5.62
tab = r.part("table", (TX, 0, TZ), solid=True, touch=dict(sounds=["lid_0", "metal_0"], volume=.3))
reel(tab, (0, 0, 0), "#d9a441", .52, .20, top=False)
N_ = 144                             # forty-eight ridges, to turn it by
knurl = lambda rad, y, deep: [((rad + deep * math.cos(k * math.tau / 3)) * math.cos(math.tau * k / N_), y, (rad + deep * math.cos(k * math.tau / 3)) * math.sin(math.tau * k / N_)) for k in range(N_)]
strip(tab, [knurl(*e) for e in ((.345, .505, 0), (.353, .500, 0), (.361, .507, 0), (.361, .525, 0), (.352, .535, 0), (.352, .543, .0032), (.352, .592, .0032), (.351, .601, 0))], "enamel")
tab.lathe([(.3530, .5995), (.3485, .622), (.340, .640), (.325, .651), (.312, .6535), (.300, .651), (.292, .642), (.250, .6415), (.215, .6415), (.205, .6445), (.150, .6445), (0, .6440)], (0, 0, 0), "enamel", 48, caps=False)
tab.lathe([(0, .515), (.340, .515), (.3467, .5042)][::-1], (0, 0, 0), "tin", 44, caps=False, colour="#d8c48a")
SEATS = ((-.90, 5.98, "#4f7d8c", "#e8dcc0"), (.38, 5.05, "#b5563c", "#23443f"), (.70, 8.98, "#77854a", "#c9923e"))
for k, (x, z, thread, c) in enumerate(SEATS):
    s = r.part("stool", (x, 0, z), (0, k * 40, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.3))
    reel(s, (0, 0, 0), thread, .42, .175, top=False)
    button(s, (0, .421, 0), .192, c, sewn=mix(thread, "#ffffff", .3), lies=True)
    r.spot("seat", (x, .46, z), (0, (95, -80, -95)[k], 0), name="stool seat")
# Breakfast, on a button.
dish = r.part("button_plate", (TX, .6455, TZ), touch=dict(sounds=["china_1", "tink_0"], volume=.25))
button(dish, (.02, 0, .02), .165, "#e9e3d3", (0, 20, 0), .030, lies=True)


def hoop(p, part=1.0, seed=0):
    """One of those oat rings, or as much as is left of it: puffed, so that it is all blisters and burst ones, brown on what
    stood out in the oven and pale in the pits. Where somebody bit it, it is froth."""
    off = Vector((seed * 5.3, seed * 2.1, seed))
    heart = lambda a: Vector((math.cos(a) * .043, .0200 + .0022 * math.sin(a * 3 + seed), math.sin(a) * .043))

    def puff(q):
        c = heart(math.atan2(q.z, q.x))
        k = 1.01 + .15 * noise.noise(q * 32 + off) + .075 * noise.noise(q * 62 + off) - .30 * max(0, noise.noise(q * 50 - off) - .20)
        return c + (q - c) * k * (1 if part == 1 else .93), k          # what is left of it lies inside the whole one until then

    def toasted(q):
        k = puff(Vector(q))[1] + .14 * noise.noise(Vector(q) * 26 - off)
        return mix("#fff6e2", "#c08c52", max(0, min(1, (k - .86) / .34)))
    n, rows = (30, 14) if part == 1 else (17, 14)
    first = len(p.bm.verts)
    if part == 1:
        p.tube([heart(math.tau * i / n) for i in range(n)] + [heart(0)], .0205, "oat", rows, _smooth=True, colour=toasted)
    else:
        arc = [math.tau * part * i / n for i in range(n + 1)]
        spoke = lambda a: Vector((math.cos(a), 0, math.sin(a)))
        ring = lambda a, w, out=0: [heart(a) + (spoke(a) * math.cos(t) + Vector((0, math.sin(t), 0))) * .0205 * w + Vector((-math.sin(a), 0, math.cos(a))) * out for t in (math.tau * j / rows for j in range(rows))]
        hull(p, [ring(a, 1) for a in arc], "oat", lambda q: q - heart(math.atan2(q.z, q.x)), colour=toasted)
        for a, s in ((0, -1), (arc[-1], 1)):
            pts = [q + Vector((-math.sin(a), 0, math.cos(a))) * s * (0 if w == 1 else .0012 + .0065 * noise.noise(q * 130 + off)) for w in (1, .70, .36) for q in ring(a, w)] + [heart(a)]
            faces = [(k * rows + j, k * rows + (j + 1) % rows, (k + 1) * rows + (j + 1) % rows, (k + 1) * rows + j) for k in range(2) for j in range(rows)] + [(2 * rows + j, 2 * rows + (j + 1) % rows, 3 * rows) for j in range(rows)]
            one, two, three = (pts[i] for i in faces[0][:3])
            if (two - one).cross(three - one).dot(Vector((-math.sin(a), 0, math.cos(a)))) * s < 0:
                faces = [f_[::-1] for f_ in faces]
            p.mesh(pts, faces, "oat", closed=False, _round=True, colour=lambda q: mix("#fff8e6", "#dcb27a", max(0, min(1, .4 + 1.6 * noise.noise(q * 120)))))
    p.bm.verts.ensure_lookup_table()
    for v in p.bm.verts[first:]:
        v.co = puff(v.co)[0]


for k, (x, y, z, rx) in enumerate(((-.045, .0195, .03, 0), (.075, .0195, -.035, 0), (.055, .0195, .095, 0), (.015, .0600, .025, 9))):
    tail = "" if k == 0 else f"_{k + 1}"
    c = r.part("oat_ring", (TX + x, .6455 + y, TZ + z), (rx, k * 50, 0), edible=dict(stages=["oat_ring_bit" + tail], returns=30, name="Oat ring", bite="bite", crumbcolour="#cf9a55"), smooth_angle=180)
    hoop(c, seed=k + 1)
    c = r.part("oat_ring_bit", (TX + x, .6455 + y, TZ + z), (rx, k * 50, 0), loose=True, smooth_angle=140)
    hoop(c, part=.55, seed=k + 1)
rug = r.part("rug", lm=.6, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.3))          # a square that somebody knitted and lost interest in
RX, RZ = -.22, 4.42
sq = lambda u, v: (RX + (u - .5) * .92 + .012 * math.sin(v * 21), .006 + .016 * max(0, 1 - abs(2 * u - 1) ** 24) * max(0, 1 - abs(2 * v - 1) ** 24) + .003 * noise.noise(Vector((u * 4, v * 4, 3))), RZ + (v - .5) * 1.35)
ROWS = sorted([0, 1, *(k / 12 + e for k in range(1, 12) for e in (-.0006, .0006)), *((k + .5) / 12 for k in range(12))])
rug.sheet(lambda u, v: sq(u, ROWS[round(v * (len(ROWS) - 1))]), 18, len(ROWS) - 1, "wool", colour=lambda q: ("#d8c79f", "#31586a", "#c98a3d", "#31586a")[int((q.z - RZ + .675) / .1125) % 4])
# A cord crocheted on round the edge, so that it does not curl; where the two ends met it was finished with a knot.
edge_ = [sq(k / 9, 0) for k in range(9)] + [sq(1, k / 20) for k in range(20)] + [sq(1 - k / 9, 1) for k in range(9)] + [sq(0, 1 - k / 20) for k in range(20)]
cord(rug, [Vector(q) + Vector((0, .0065, 0)) for q in (*edge_, edge_[0])], .0125, "#31586a", "wool", 5, lay=2.2)

# -- a bed, in what somebody's glasses came in -----------------------------------------------------------------------------
BX, BZ = xl(9.1) + .19 + .59, 9.12
case = r.part("glasses_case", (BX, 0, BZ), solid=True, lm=.8, touch=dict(sounds=["cloth_1", "wood_1"], volume=.25), smooth_angle=60)
HALF_W, HALF_L = .44, 1.02


def oval(k, y, dx=0, n=44):
    """Going round from x to z. A rounded oblong, k times as big as the case."""
    out = []
    for i in range(n):
        a = math.tau * i / n
        c, s = math.cos(a), math.sin(a)
        out.append(((HALF_W * k + dx) * math.copysign(abs(c) ** .62, c), y, (HALF_L * k + dx) * math.copysign(abs(s) ** .5, s)))
    return out


# Leather outside, a brass lip, and satin in it.
strip(case, [oval(.70, .004), oval(.88, .010), oval(.965, .05), oval(1, .13), oval(1, .285)], "hide", colour="#27493f")
strip(case, [oval(1, .283), oval(1, .283, .010), oval(1, .300, .012), oval(1, .306, 0), oval(1, .300, -.014), oval(1, .278, -.016)], "old_brass")
strip(case, [oval(1, .281, -.010), oval(.955, .19), oval(.90, .165)], "satin", colour="#c8a24c")
case.mesh(oval(.70, .004), [range(44)], "hide", closed=False, colour="#27493f")
lid_ = place((-HALF_W - .012, .30, 0), (0, 0, 74)) @ place((HALF_W + .012, 0, 0))
turned_ = lambda rings: [[tuple(lid_ @ Vector(q)) for q in ring] for ring in rings]
strip(case, turned_([oval(1, .012), oval(1, .065), oval(.965, .105), oval(.86, .130), oval(.45, .142), oval(.001, .144)]), "hide", colour="#27493f", flat=lid_)
strip(case, turned_([oval(.001, .126), oval(.45, .124), oval(.84, .114), oval(.935, .092), oval(.965, .060), oval(1, .012, -.014)]), "satin", colour="#c8a24c", flat=lid_)
strip(case, turned_([oval(1, .012, -.018), oval(1, -.004, -.014), oval(1, -.004, .008), oval(1, .012, .011), oval(1, .024, 0)]), "old_brass")
# Sewn along both edges, a hinge of five knuckles at the back, and a snap at the front.
def sewn_(p, y, m, every=.052, long=.034):
    q = [m @ Vector(e) for e in oval(1, y, .0016)]
    walk, pts_, faces_ = every / 2, [], []
    for a, b in zip(q, q[1:] + q[:1]):
        d = b - a
        while walk < d.length:
            t = d.normalized()
            c, up = a + t * walk, (m.to_3x3() @ Vector((0, 1, 0))) * .0040
            k = len(pts_)
            pts_ += [c - t * long / 2 - up, c + t * long / 2 - up, c + t * long / 2 + up, c - t * long / 2 + up]
            faces_.append((k + 3, k + 2, k + 1, k))
            walk += every
        walk -= d.length
    p.mesh(pts_, faces_, "thread", closed=False, colour="#d9b777")


sewn_(case, .262, Matrix())
sewn_(case, .040, lid_)
for k in range(5):
    z_ = (k - 2) * .165
    case.lathe([(.0150, -.081), (.0175, -.078), (.0175, .078), (.0150, .081)], (-HALF_W - .0135, .3035, z_), "old_brass", 12, (90, 0, 0), colour="#ffffff" if k % 2 else "#e6d9c0")
case.lathe([(.034, 0), (.033, .005), (.026, .010), (.013, .0118), (.010, .0095), (0, .0095)], (HALF_W - .0005, .205, 0), "old_brass", 24, (0, 0, -90), caps=False)
# A mattress of the same stuff, and a corner of a handkerchief to sleep under.
bed = r.part("bedding", (BX, 0, BZ), lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.2), smooth_angle=70)
strip(bed, [oval(.90, .150), oval(.925, .200), oval(.90, .238), oval(.80, .252), oval(.45, .258), oval(.001, .260)], "satin", colour="#dbbd74", flat=Matrix())
# Piped round its edge, as a cushion is.
piped = oval(.927, .204, n=44)
bed.tube([*piped, piped[0], piped[1]], .0085, "cord", 5, caps=False, _smooth=True, colour="#b98f3f")


def sheet_(u, v):
    x, z = (u - .5) * 2, v
    fold = .012 * math.sin(z * 14 + 3 * x) * (.4 + .6 * abs(x)) + .010 * math.sin(x * 7 - z * 5)
    fall = max(0, abs(x) - .80) / .20
    y = .305 + .055 * (1 - x * x) * (.6 + .4 * math.sin(z * 3.0)) + fold * (1 - .6 * fall) - .028 * fall ** 1.5
    y = max(y, .284 - .010 * abs(x))                    # it lies on the mattress, not in it
    return (x * (HALF_W * .865 - .02 * (1 if z > .9 else 0)) + .01 * math.sin(z * 8), y, .52 - 1.38 * z + .02 * math.sin(x * 6))


bed.sheet(sheet_, 18, 28, "checks", thick=.012)
# Its hem, rolled between two fingers and sewn down.
hem_ = [(k / 9, 0) for k in range(9)] + [(1, k / 14) for k in range(14)] + [(1 - k / 9, 1) for k in range(9)] + [(0, 1 - k / 14) for k in range(14)]
bed.tube([Vector(sheet_(*e)) - Vector((0, .006, 0)) for e in (*hem_, hem_[0])], .0112, "satin", 6, caps=False, _smooth=True, colour=lambda q: "#7d9bb0" if math.sin(q.x * 47) * math.sin(q.z * 47) > 0 else "#e9e6dc")
wad(bed, .21, (.0, .350, .72), (1.35, .52, .85), detail=4, lumps=.07, wisps=12, seed=5, fine=.12, axis=0)
r.spot("seat", (BX + .12, .37, BZ - .15), (0, 90, 0), name="bed seat")

# The clock: a wristwatch, by its strap, on a nail. It is right, wherever you are.
WZ = 7.05
wq, wyaw = on(LEFT, at_z(LEFT, WZ), 2.05, SEE + .20)
w = r.part("watch", wq, (0, wyaw, 0), touch=dict(sounds=["tink_1", "click"], volume=.3), clock=dict(hour="hour_hand", minute="minute_hand", second="second_hand"))
w.lathe([(0, -.039), (.132, -.039), (.140, -.036), (.158, -.035), (.172, -.027), (.1775, -.010), (.1775, .010), (.172, .027), (.166, .034), (.150, .038), (.1485, .036), (.1485, .0215), (0, .0215)], (0, 0, 0), "old_brass", 44, (90, 0, 0), caps=False)
w.lathe([(.1478, .0222), (.120, .0238), (0, .0242)], (0, 0, 0), "china", 44, (90, 0, 0), caps=False)
# The dial: a bar for each hour, let in and bevelled, two at the top, and round the outside a railway for the minutes.
def bar(a, r0, r1, half, up, mat, off=0.0, **kw):
    """Along a ray from the middle, straight out, with a ridge down it."""
    ray, across = Vector((math.sin(a), math.cos(a), 0)), Vector((math.cos(a), -math.sin(a), 0))
    q = lambda far, x, z: tuple(ray * far + across * (x + off) + Vector((0, 0, z)))
    w.mesh([q(r0, -half, .0236), q(r0, half, .0236), q(r1, half, .0236), q(r1, -half, .0236), q(r0 + half, 0, up), q(r1 - half, 0, up)],
           [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (3, 2, 1, 0)], mat, **kw)


for i in range(12):
    for off in ((-.0085, .0085) if i == 0 else (0,)):
        bar(math.tau * i / 12, .092 if i % 3 else .084, .124, .0050 if i % 3 else .0062, .0285, "old_brass", off)
inked = []
for i in range(60):
    a, half_a, inner_ = math.tau * i / 60, .0085 if i % 5 == 0 else .0045, .130
    inked.append([(-math.sin(a + e) * r_, math.cos(a + e) * r_) for e, r_ in ((-half_a, inner_), (half_a, inner_), (half_a * .93, .141), (-half_a * .93, .141))])
flat_shapes(w, inked, "ink", .0262, False)
# The crown, with a milled edge, and the four horns that the strap hangs in.
crown_ = lambda rad, x, deep: [(-x, (rad + deep * math.cos(12 * a)) * math.cos(a), (rad + deep * math.cos(12 * a)) * math.sin(a)) for a in (math.tau * k / 48 for k in range(48))]
hull(w, [crown_(*e) for e in ((.0125, .172, 0), (.0125, .184, 0), (.0235, .1855, 0), (.0260, .188, .0016), (.0260, .206, .0016), (.0225, .2095, 0), (.0100, .2115, 0), (.0004, .2118, 0))], "old_brass", lambda q: (0, q.y, q.z), soft=40)
for sx_ in (-1, 1):
    for sy_ in (-1, 1):
        horn_ = [Vector((sx_ * .094, sy_ * .130, -.006)), Vector((sx_ * .099, sy_ * .158, -.004)), Vector((sx_ * .100, sy_ * .182, -.012)), Vector((sx_ * .099, sy_ * .203, -.026))]
        w.tube(through(horn_, steps=2)[0], [.019, .0185, .0175, .016, .0145, .0125, .010], "old_brass", 8, _smooth=True, ends="round")
    w.tube([(-.104, sx_ * .190, -.018), (.104, sx_ * .190, -.018)], .0065, "nickel", 8)
for s, ln in ((1, .66), (-1, .92)):
    # Leather, curved as a wrist left it.
    w.sheet(lambda u, v, s=s, ln=ln: ((u - .5) * (.170 - .035 * v) * s, s * (.165 + ln * v), -.028 + .030 * math.sin(v * 2.6)), 2, 12, "hide", thick=.022, colour="#5a3524", soft_to=50)
    # Turned over the bar between the horns, and sewn down.
    w.loft([[(x, s * .190 + math.cos(a) * .0165 * s, -.0185 + math.sin(a) * .0165) for a in (math.tau * k / 12 for k in range(12))] for x in (-.083, .083)], "hide", colour="#5a3524")
    for x in (-1, 1):                # sewn down both edges with waxed thread
        for k in range(int(ln / .046)):
            v0, v1 = (.03 + k * .046) / ln, (.03 + k * .046 + .030) / ln
            a, b = (Vector((x * (.085 - .0175 * v - .0115), s * (.165 + ln * v), -.0262 + .030 * math.sin(v * 2.6))) for v in (v0, v1))
            w.tube([a - Vector((0, 0, .003)), a.lerp(b, .5) + Vector((0, 0, .0012)), b - Vector((0, 0, .003))], .0032, "wick_wax", 4, caps=False, colour="#d8c39a")
w.box((.176, .034, .036), (0, -.40, -.004), "hide", (4, 0, 0), bevel=.008, colour="#4d2c1d")    # what the end is tucked under
for k in range(5):
    at_ = (0, -.55 - k * .085, -.028 + .030 * math.sin((.385 + k * .085) / .92 * 2.6))
    w.lathe([(.0185, .0004), (.0150, .0036), (.0122, .0042), (.0105, .0030)], at_, "hide", 18, (90, 0, 0), caps=False, colour="#472719")    # the leather stands up round it
    w.lathe([(.0112, .0026), (0, .0026)], at_, "gap_dark", 18, (90, 0, 0), caps=False)
w.lathe([(.1655, .0335), (.1672, .041), (.1650, .048), (.1600, .0525), (.1550, .0515), (.1530, .0465), (.1500, .0330), (.1485, .0235)], (0, 0, 0), "old_brass", 44, (90, 0, 0), caps=False)
# The glass, which a pin goes through and a marble goes through better.
glazing("watch_glass", place(wq, (0, wyaw, 0)) @ Matrix.Translation((0, 0, .0485)), [[(math.cos(math.tau * i / 40) * .1535, math.sin(math.tau * i / 40) * .1535) for i in range(40)]], "lens", (.045, .06), 4, both=False, spokes=11, hole=.011, wide=.0011, count=24, open=True)
nail(nails, on(LEFT, at_z(LEFT, WZ), 2.05 + .775, SEE + .27)[0], on(LEFT, at_z(LEFT, WZ), 2.05 + .745, -.1)[0], .017)
# All at twelve, for Clock.cs to turn.
for name, out, ln, wd in (("hour_hand", .0290, .078, .015), ("minute_hand", .0335, .112, .010)):
    hand = r.part(name, on(LEFT, at_z(LEFT, WZ), 2.05, SEE + .20 + out)[0], (0, wyaw, 0), turned=True, loose=True, parent=w)
    # Pointed at both ends, broadest a third of the way along, with a ridge down the middle.
    wd, tail_, wide_ = wd * .62, -ln * .16, ln * .30
    hand.mesh([(0, tail_, 0), (wd, wide_, 0), (0, ln, 0), (-wd, wide_, 0), (0, wide_ * .4, .0030), (0, ln * .93, .0014)], [(0, 1, 4), (1, 2, 5), (1, 5, 4), (2, 3, 5), (3, 4, 5), (3, 0, 4), (3, 2, 1, 0)], "ink")
    hand.lathe([(.0125, 0), (.0125, .0022), (.0100, .0034), (0, .0036)], (0, 0, 0), "ink", 20, (90, 0, 0), caps=False)
tick = r.part("second_hand", on(LEFT, at_z(LEFT, WZ), 2.05, SEE + .20 + .0405)[0], (0, wyaw, 0), turned=True, loose=True, parent=w)
tick.mesh([(-.0030, -.040, 0), (.0030, -.040, 0), (.0008, .126, 0), (-.0008, .126, 0), (0, -.039, .0018), (0, .125, .0010)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (3, 2, 1, 0)], "tin", colour="#b03a32")
tick.lathe([(.0085, -.001), (.0085, .0022), (.0065, .0036), (0, .0040)], (0, 0, 0), "tin", 18, (90, 0, 0), caps=False, colour="#b03a32")

# -- a shelf, thirteen centimetres and a bit of it -----------------------------------------------------------------------------
SZ, SY = 10.35, 1.28
sx = lambda out: xr(SZ) - .19 - out
sh = r.part("ruler", solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.4))
timber(sh, (.30, .030, 1.72), (sx(.165), SY - .015, SZ), "matchwood", (0, -.7, .6), bevel=.005, step=.5, colour=lambda q: "#ebca92")
rm = place((sx(.165), SY - .015, SZ), (0, -.7, .6))
sh.sheet(lambda u, v: rm @ Vector((-.1455 + .291 * v, .0164, (.5 - u) * 1.706)), 1, 1, "ruler_top", uv_scale=(1, 1))
sh.box((.004, .034, 1.70), (sx(.3185), SY - .015, SZ), "old_brass", (0, -.7, .6), bevel=0)
# The hole that it hung by in the shop, with an eyelet pressed into it from both sides.
sh.lathe([(.020, -.0205), (.0245, -.0205), (.0255, -.0185), (.0250, -.0140)][::-1], rm @ Vector((-.095, 0, -.800)), "old_brass", 20, (0, -.7, .6), caps=False)
sh.lathe([(.0250, .0140), (.0255, .0190), (.0245, .0210), (.0205, .0210), (.0180, .0172)][::-1], rm @ Vector((-.095, 0, -.800)), "old_brass", 20, (0, -.7, .6), caps=False)
for y_ in (.0179, -.0172):
    sh.lathe([(.0200, y_), (0, y_)][::1 if y_ > 0 else -1], rm @ Vector((-.095, 0, -.800)), "gap_dark", 16, (0, -.7, .6), caps=False)
for z in (SZ - .62, SZ + .60):
    nail(sh, (sx(.36), SY - .020, z), (sx(-.25), SY - .054, z), .018)
shelf_y = SY + .003


def domino(p, at, rot, a, b):
    m = place(at, rot)
    p.box((.24, .48, .075), at, "bakelite", rot, bevel=.014, segments=2, colour="#1b1c20")
    dots = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)], 6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}
    p.box((.19, .008, .002), m @ Vector((0, 0, .0386)), "bakelite", rot, bevel=0, colour="#e8dcc0")
    for n, y0 in ((a, .12), (b, -.12)):
        for x, y in dots.get(n, []):
            p.lathe([(.021, 0), (.0195, .0028), (0, .0032)], m @ Vector((x * .062, y0 + y * .062, .0370)), "bakelite", 12, (rot[0] + 90, rot[1], rot[2]), caps=False, colour="#e8dcc0")


books = r.part("dominoes", solid=True, touch=dict(sounds=["wood_3", "tink_2"], volume=.35))
z = SZ - .76
for k in range(6):                  # on end, like books, and the last one leaning
    domino(books, (sx(.150 + rng.uniform(-.01, .01)), shelf_y + .2395, z), (0, 180, 0), *[(3, 5), (6, 1), (2, 2), (4, 6), (5, 0), (1, 3)][k])
    z += .0785
m_ = 13
domino(books, (sx(.15), shelf_y + .2385 * math.cos(math.radians(m_)) + .0375 * math.sin(math.radians(m_)) + .001, z + .068), (m_, 180, 0), 6, 4)
def coin(p, at, rot, rad, t, colour, side=0, turn_=0.0, face=True, milled=False):
    """side: 0 for the hare, 1 for the oak. Only the one on top is worth looking at; what is under it is plain, but it is there.
    milled: its edge is grooved, as silver was so that nobody could clip it."""
    m, c, s = place(at, rot), math.cos(turn_), math.sin(turn_)
    back = m.inverted()
    n = 48 if face else 30
    prof = [(rad - .004, 0), (rad, .0015), (rad, t - .0015), (rad - .003, t)] if not face else [(rad - .004, 0), (rad, .0015), (rad, t - .0015), (rad - .003, t), (rad - .0075, t), (rad - .0095, t - .0026)]
    edge = lambda q: (.02 + .1 * (q.x + q.z), .985)
    if milled:
        rings = [[m @ Vector(((a - (.0022 if k % 2 and 0 < j < 3 else 0)) * math.cos(math.tau * k / 150), y, (a - (.0022 if k % 2 and 0 < j < 3 else 0)) * math.sin(math.tau * k / 150))) for k in range(150)] for j, (a, y) in enumerate(prof[:4])]
        hull(p, rings, "coin", lambda q: q - m @ Vector((0, t / 2, 0)), colour=colour, soft=20)
        p.lathe(prof[3:], at, "coin", n, rot, caps=False, colour=colour, uv_all=edge)
    else:
        p.lathe(prof, at, "coin", n, rot, caps=False, colour=colour, uv_all=edge)

    def lay(q):
        q = back @ q
        x, z = (q.x * c - q.z * s) / (rad - .0095), (q.x * s + q.z * c) / (rad - .0095)
        return ((side + .5 + x * .475) / 2, .5 + z * .475)
    disc = lambda y, r_, way: [m @ Vector((math.sin(math.tau * k / n) * r_, y, math.cos(math.tau * k / n) * r_)) for k in range(n)][::way]
    p.mesh(disc(t - .0026, rad - .0095, 1) if face else disc(t, rad - .003, 1), [range(n)], "coin", closed=False, colour=colour, uv_all=lay if face else edge)
    p.mesh(disc(0, rad - .004, -1), [range(n)], "coin", closed=False, colour=colour, uv_all=edge)


coins = r.part("coins", touch=dict(sounds=["metal_1", "metal_2", "tink_0"], volume=.35))
y = shelf_y
for k in range(9):
    c, rad, t = [("#b9714a", .095, .0155), ("#d3d6da", .106, .0195), ("#c79d52", .100, .018)][(k * 5) % 3]
    coin(coins, (sx(.16 + rng.uniform(-.012, .012)), y, SZ + .02 + rng.uniform(-.012, .012)), (0, 0, 0), rad, t, c, 0, 1.75, k == 8, k == 8)
    y += t + .0004
for x, z, c in ((.17, SZ + .28, "#3f86a8"), (.13, SZ + .47, "#b8552f")):
    b = r.part("marble", (sx(x), shelf_y + .080, z), grab=dict(name="Marble", mass=.5, sounds=["china_1", "tink_3"], home_after=60), touch=dict(sounds=["china_1"], volume=.2))
    # China, with ribbons of colour wound into it from one end to the other.
    lie = place((0, 0, 0), (0, -14 if c == "#3f86a8" else 22, 0)) @ place((0, 0, 0), (74, 0, 0))
    for a, wide, n, hue in ((0, .10, 2, c), (.10, .07, 2, "#e6ebe2"), (.17, .035, 1, c), (.205, .315, 6, "#e6ebe2"), (.52, .12, 3, c), (.64, .36, 7, "#e6ebe2")):
        def ribbon(u, v, a=a, wide=wide):
            e, down = 2 * math.pi * (a + wide * u), math.pi * v
            turn_ = e + 4.4 * v + .10 * noise.noise(Vector((math.cos(e) * 2.2, math.sin(e) * 2.2, v * 7 + len(hue + c) * .1)))
            return lie @ Vector((math.cos(turn_) * math.sin(down), math.cos(down), -math.sin(turn_) * math.sin(down))) * .080
        b.sheet(lambda u, v: ribbon(u, .035 + .93 * v), n, 30, "bakelite", colour=hue, normal=lambda q: q.normalized(), uv_scale=(wide, .5), uv_at=(a, 0))
    # Where it was cut off the cane and ground, at both ends; and the moons that other marbles left on it.
    for s in (0, 180):
        b.lathe([(.0098, .07935), (.0088, .0801), (.0062, .0802), (.0050, .0797), (0, .0796)], (0, 0, 0), "china", 18, euler(lie @ place((0, 0, 0), (s, 0, 0))), caps=False, colour="#cfd2c4")
    for k in range(7):
        chip = place((0, 0, 0), (k * 47 - 60, k * 129 + 10, k * 71))
        b.sheet(lambda u, v, w=.0045 + .0011 * (k % 3): chip @ (Vector((math.cos(2.4 * (u - .5)) * w * (1 - .42 * v * math.cos(math.pi * (u - .5))), .0802, math.sin(2.4 * (u - .5)) * w)).normalized() * .0802), 5, 1, "china", colour="#a79c86", normal=lambda q: q.normalized())
cup = r.part("cup", (sx(.15), shelf_y + .0005, SZ + .70), solid=True, touch=dict(sounds=["metal_2"], volume=.3))
cup.lathe([(.024, .0), (.060, .005), (.082, .024), (.095, .090), (.103, .195), (.112, .202), (.114, .214), (.108, .219), (.104, .214), (.098, .195), (.090, .090), (.076, .030), (0, .018)], (0, 0, 0), "old_brass", 32, caps=False)
for k, (a, b) in enumerate(((20, .30), (140, .33), (260, .28))):
    match(cup, (0, .035, 0), (math.sin(math.radians(a)) * .115, .035 + b + .10, math.cos(math.radians(a)) * .115), k == 2, 16)

# One earbud, the left. It still has the other person's music on.
EZ = 9.35
eb = r.part("earbud", (sx(.02), 1.62, EZ), (0, -90, 0), swing=dict(sounds=["click"], volume=.3, limit=22, stiffness=24))
nail(nails, (sx(.09), 1.99, EZ), (sx(-.28), 1.96, EZ), .016)
eb.tube(through([(0, .37, .03), (.022, .315, .028), (.004, .262, .021), (0, .215, .02)], steps=4)[0], .0135, "white", 10, _smooth=True)
# It hangs by its lead, so the stem is up: two halves glued along a groove, and a boot of rubber where the lead goes in.
eb.lathe([(0, -.118), (.020, -.114), (.0295, -.098), (.0315, -.060), (.0300, .060), (.0282, .136), (.0262, .139), (.0262, .143), (.0278, .146), (.0262, .164), (.0215, .168)], (0, .0, .02), "white", 18, caps=False)
eb.lathe([(.0215, .166), (.0232, .174), (.0222, .181), (.0178, .184), (.0178, .190), (.0212, .193), (.0202, .200), (.0166, .203), (.0166, .209), (.0192, .212), (.0178, .222), (.0125, .226)], (0, .0, .02), "white", 14, caps=False, colour="#b9b4aa")
eb.ball(.0052, (0, .098, .0495), "white", (1, 1, .55), 8, colour="#c9c4ba")         # a dot to feel for: this is the left one
head_ = (0, -.045, .10)
eb.lathe([(.034, -.095), (.050, -.090), (.070, -.076), (.084, -.053), (.0905, -.0300), (.0912, -.0250)], head_, "white", 30, (90, 0, 0), caps=False)
eb.lathe([(.0912, -.0250), (.0890, -.0235), (.0890, -.0205), (.0918, -.0190)], head_, "ink", 30, (90, 0, 0), caps=False)
eb.lathe([(.0918, -.0190), (.0930, -.0130), (.0912, .0020), (.0868, .0095), (.0835, .0100)], head_, "white", 30, (90, 0, 0), caps=False)
eb.lathe([(.0845, .0080), (.0838, .0135), (.0800, .0160), (.0770, .0140)], head_, "nickel", 30, (90, 0, 0), caps=False)
eb.lathe([(.0780, .0135), (.0640, .0185), (.0360, .0225), (0, .0240)], head_, "grille", 30, (90, 0, 0), caps=False, uv_all=lambda q: (q.x / .045, q.y / .0195))
for a in (-34, 0, 34):                    # it breathes through these
    s_, c_ = math.sin(math.radians(a)), math.cos(math.radians(a))
    eb.box((.017, .0050, .0040), (s_ * .0855, -.045 - c_ * .0855, .1 - .046), "ink", (0, 0, a), bevel=0)
eb.tube(through([(0, .37, .03), (-.05, .30, .02), (-.075, .05, .015), (-.045, -.25, .01), (-.08, -.52, .012)], steps=5)[0], .0135, "white", 10, _smooth=True)
r.spot("sound", (sx(.16), 1.55, EZ), name="somebody's music", clip="loop_orchestra", volume=.13, reach=4.5, near=.4, pitch=1.3)

# Two pencils and some matches, to get up to the next floor by.
lad = r.part("ladder", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
LZ, LEAN = 11.55, 13
def pencil(p, m, colour, long=1.955, flat_=.0325, cone=.37, seg=24):
    """One that has been sharpened: where its six sides meet the cone the paint ends in scallops."""
    six_ = lambda a: min(flat_ / math.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6), .0368)
    ring = lambda fn: [tuple(m @ Vector(fn(math.tau * k / seg))) for k in range(seg)]
    at_ = lambda a, rad, y: (math.cos(a) * rad, y, math.sin(a) * rad)
    p.loft([ring(lambda a: at_(a, six_(a), six_(a) / cone)), ring(lambda a: at_(a, six_(a), long))], "bakelite", soft=False, colour=colour)
    n0 = len(p.bm.faces)
    strip(p, [ring(lambda a: at_(a, .0125, .0125 / cone)), ring(lambda a: at_(a, six_(a) - .0003, six_(a) / cone - .0002))], "matchwood")
    p.bm.faces.ensure_lookup_table()
    for f_ in p.bm.faces[n0:]:       # its grain runs to the point
        for l in f_.loops:
            l[p.uv].uv = (l[p.uv].uv.y, l[p.uv].uv.x * .3)


for s, c in ((-1, "#d0a13a"), (1, "#3c6a86")):
    m = place((sx(.62), .002, LZ + s * .20), (0, 0, -LEAN))
    rt = (0, 0, -LEAN)
    pencil(lad, m, c)
    lad.lathe([(.036, 1.955), (.0395, 1.96), (.0395, 1.985), (.0365, 1.99), (.0365, 2.01), (.0395, 2.015), (.0395, 2.04), (.036, 2.045)], m @ Vector((0, 0, 0)), "old_brass", 20, rt)
    lad.lathe([(.034, 2.04), (.0365, 2.075), (.0355, 2.108), (.029, 2.128), (.014, 2.134), (0, 2.135)], m @ Vector((0, 0, 0)), "grit", 16, rt, caps=False, colour="#d9958f", wobble=.05)
    lad.lathe([(0, 0), (.004, .0035), (.0125, .0340)], m @ Vector((0, 0, 0)), "ink", 12, rt, caps=False)
m = place((sx(.62), .002, LZ), (0, 0, -LEAN))
for k in range(6):
    y = .33 + k * .28
    dz = rng.uniform(-.02, .02)
    match(lad, m @ Vector((-.046, y, -.27 + dz)), m @ Vector((-.046, y + rng.uniform(-.015, .015), .25 + dz)), k == 3)
    for s in (-1, 1):               # tied on
        for j in (-1, 0, 1):
            q = m @ Vector((-.010, y + j * .012, s * .20))
            ring_m = place(q, (0, 0, -LEAN + j * 3))
            cord(lad, [ring_m @ Vector((math.cos(a) * .0545, .004 * math.sin(a * 2 + j), math.sin(a) * .0425)) for a in (math.tau * e / 11 for e in range(12))], .0056, "#e6dcc4", seg=4)

# -- what hangs and what is lying about ---------------------------------------------------------------------------------------------
KZ = 10.4
kq = (xl(KZ) + SEE + STUD_D + .045, 1.86, KZ)
key_ = r.part("key", kq, swing=dict(sounds=["metal_1", "metal_2", "tink_2"], volume=.4, limit=30, stiffness=24, damping=1.1))
nail(nails, (kq[0] + .05, kq[1] + .010, KZ), (kq[0] - .30, kq[1] - .02, KZ), .017)
R_ = (0, 90, 0)
ring_ = [(math.cos(a) * .115, -.095 + math.sin(a) * .105) for a in (math.tau * k / 24 for k in range(24))]
hole_ = [(math.cos(a) * .028, -.028 + math.sin(a) * .028) for a in (math.tau * k / 24 for k in range(24))]
pm = place((-.011, 0, 0), R_)
flat = [[tuple(pm @ Vector((x, y, z))) for x, y in o] for o, z in ((ring_, 0), (ring_, .022), (hole_, .022), (hole_, 0), (ring_, 0))]
b_ = [q for ring in flat[:4] for q in ring]
key_.mesh(b_, [(j * 24 + i, j * 24 + (i + 1) % 24, (j + 1) % 4 * 24 + (i + 1) % 24, (j + 1) % 4 * 24 + i) for j in range(4) for i in range(24)], "old_brass")
# The blade: thick at the back, milled thin along a groove so that no other lock will have it, and then the side that is cut.
for shape, thick_, z in (([(-.040, -.190), (-.040, -.55), (-.022, -.5735), (-.020, -.5727), (-.020, -.190)], .022, 0), ([(-.022, -.190), (-.022, -.5725), (-.004, -.5630), (-.004, -.190)], .009, .0065),
                         ([(-.006, -.190), (-.006, -.5634), (.002, -.56), (.014, -.525), (.030, -.505), (.018, -.480), (.036, -.450), (.022, -.425), (.036, -.390), (.014, -.360), (.034, -.325), (.026, -.295), (.040, -.270), (.040, -.190)], .022, 0)):
    key_.plate(shape, thick_, (-.011 + z, 0, 0), "old_brass", R_, bevel=.0022 if thick_ > .01 else 0)
key_.box((.13, .030, .030), (0, -.200, 0), "old_brass", R_, bevel=.005)
for ring, rad in ((ring_, .0135), (hole_, .0060)):    # its edges are rounded, and the bow has a bead round it
    if ring is ring_:
        key_.tube([tuple(pm @ Vector((x * .985, (y + .095) * .985 - .095, .011))) for x, y in ring + ring[:1]], rad, "old_brass", 8, caps=False, _smooth=True)
    else:
        for z in (.0225, -.0005):
            key_.tube([tuple(pm @ Vector((x * 1.16, (y + .028) * 1.16 - .028, z))) for x, y in ring + ring[:1]], rad, "old_brass", 6, caps=False, _smooth=True)
for z, s_ in ((.022, -1), (0, 1)):   # and a number, for whoever has the lock
    for a, b in (((-.022, -.125), (.022, -.125)), ((.022, -.125), (-.006, -.172))):
        key_.tube([tuple(pm @ Vector((x * s_, y, z))) for x, y in (a, b)], .0032, "ink", 5)

stray = r.part("strays", touch=None)
for x, z, a, ln, b in ((-.35, 7.30, 40, .47, True), (.72, 5.75, -62, .47, False), (.30, 11.6, 14, .44, True), (.88, 12.95, 71, .47, False)):
    d = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))) * ln / 2
    match(stray, Vector((x, .0125, z)) - d, Vector((x, .0125, z)) + d, b)
# Coffee, by the kitchen.
def bean_(p, x, z, yaw):
    """On its back: the flat side has a fold down it, that never runs quite straight, with a bit of silver skin in it."""
    m, b = place((x, 0, z), (0, yaw, 0)), bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    S, T_ = (-1, -.80, -.50, -.24, -.12, 0, .12, .24, .50, .80, 1), (-1, -.86, -.58, -.2, .2, .58, .86, 1)

    def at_(s, t, top_side):
        X, Z = s * math.sqrt(1 - t * t / 2), t * math.sqrt(1 - s * s / 2)
        in_ = max(0, 1 - X * X - Z * Z)
        X += -.14 * math.sin(Z * 2.7) * (1 - s * s) ** 2
        y = .030 + (.0135 * in_ ** .45 - .0150 * max(0, 1 - abs(s) / .24) ** .8 * in_ ** .3 if top_side else -.0295 * in_ ** .5)
        return Vector((X * .043, y, Z * .062))
    grid = [{(i, j): b.verts.new(at_(s, t, side_)) for i, s in enumerate(S) for j, t in enumerate(T_) if side_ or (0 < i < 10 and 0 < j < 7)} for side_ in (True, False)]
    grid[1] = {**grid[0], **grid[1]}
    for side_, g in enumerate(grid):
        for i in range(10):
            for j in range(7):
                f_ = b.faces.new([g[e] for e in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))][::-1 if side_ else 1])
    back = m.inverted()

    def roast(q):
        q = back @ q
        far = abs(q.x + .14 * .043 * math.sin(q.z / .062 * 2.7) * (1 - (q.x / .043) ** 2))
        return mix("#4d342a", "#ffffff", min(1, far / .0060)) if q.y > .022 else "#ffffff"
    p._take(b, "bean", m, uv="box", soft_to=180, colour=roast)


for x, z, a in BEANS:
    bean_(stray, x, z, a)
# A penny leaning on the wall, and one that is lying where it fell.
penny = r.part("penny", touch=dict(sounds=["metal_2", "tink_1"], volume=.35))
for at, rot in (((at_right(4.86, .035), .093, 4.86), (0, 0, 76)), ((.86, .001, 4.92), (0, 0, 0))):
    coin(penny, at, rot, .095, .0155, "#b0683f" if rot[2] else "#8f5a3c", 0 if rot[2] else 1, 1.57 if rot[2] else -.5)
# Something of the car's, by its hole; something off the cart, by the other.
nut = r.part("lug_nut", (-.72, 0, 12.25), solid=True, touch=dict(sounds=["metal_0", "metal_1"], volume=.4))
# Six sides, its corners turned off at both ends, and a round hole, coned where it sits on the wheel, with the thread in it.
flats, N6, H6, BORE = .102, 48, .225, .0560
around6 = [math.radians(12 + 360 * k / N6) for k in range(N6)]
six6 = [flats / math.cos((math.radians(360 * k / N6) % (math.pi / 3)) - math.pi / 6) for k in range(N6)]
ring6 = lambda rads, ys: [(math.cos(a) * r_, y, math.sin(a) * r_) for a, r_, y in zip(around6, rads, ys)]
turned6 = flats * 1.005                  # how wide the ends are where the corners have been taken off
low6 = [max(0, r_ - turned6) * .62 for r_ in six6]
from_axis = lambda q: Vector((q.x, 0, q.z))
hull(nut, [ring6([turned6 - .004] * N6, [0] * N6), ring6([turned6] * N6, [.0012] * N6), ring6(six6, [e + .0012 for e in low6]), ring6(six6, [H6 - .0012 - e for e in low6]), ring6([turned6] * N6, [H6 - .0012] * N6), ring6([turned6 - .004] * N6, [H6] * N6)], "nickel", lambda q: from_axis(q), soft=24)
nut.lathe([(turned6 - .004, H6), (.0800, H6), (.0775, H6 - .0010), (BORE + .0036, H6 - .0165)], (0, 0, 0), "nickel", N6, caps=False)
thread6 = [[(math.cos(math.tau * k / 24) * (BORE + (.0045 if j % 2 == 0 else -.0010)), H6 - .0165 - j * .0085 - .0170 * k / 24 * (0 < j), math.sin(math.tau * k / 24) * (BORE + (.0045 if j % 2 == 0 else -.0010))) for k in range(25)] for j in range(13)]
for lo6, hi6 in zip(thread6, thread6[1:]):       # it climbs, so where it has been once round it is a turn further on
    nut.mesh([*lo6, *hi6], [(25 + k, 26 + k, k + 1, k) for k in range(24)], "nickel", closed=False, colour=lambda q: "#4a4745" if math.hypot(q.x, q.z) > BORE + .001 else "#b9b7b4")
nut.lathe([(BORE + .006, .110), (0, .110)], (0, 0, 0), "gap_dark", 24, caps=False)
pop = r.part("popcorn_pouf", (.70, 0, 14.25), solid=True, lm=0, touch=dict(sounds=["cloth_1", "pop"], volume=.3, burst="crumbs", burstcolour="#fff0cc"), smooth_angle=80, burn=dict(takes=15, burnt="popcorn_burnt"))
# It burst every way at once, and each way in bubbles that set as they were: smooth, crowded, with a yellow crease between
# any two. What is left of the hull is in the middle of it.
def bubble(p, rad, at, scale, rot, seed, detail, burnt=False):
    own, m = random.Random(seed), place(at, rot, scale)
    few = 9
    turn_, own_ = own.uniform(0, 6), Vector((seed * 3.1, seed * 5.7, 0))
    ways = []
    for k in range(few):
        h = 1 - 2 * (k + .5) / few
        a = k * 2.39996 + turn_
        ways.append((Vector((math.cos(a) * math.sqrt(1 - h * h), h, math.sin(a) * math.sqrt(1 - h * h))) + Vector([own.uniform(-.28, .28) for _ in range(3)])).normalized())
    size = [own.uniform(.62, .98) for _ in ways]

    def skin(n):
        """The outermost of several balls that have their middles a little way out."""
        far = [.46 * (c := n.dot(w_)) + math.sqrt(max(0, (.60 * s_) ** 2 - .2116 * (1 - c * c))) for w_, s_ in zip(ways, size)]
        far.sort()
        a, b_ = far[-1], far[-2]
        h = max(0, .10 - (a - b_)) / .10
        return rad * (max(a, .52) + h * h * .025 + .035 * noise.noise(n * 5.2 + own_))

    def tone(q):
        n = (back @ Vector(q))
        if burnt:                      # to coal in the hollows, brown where it only caught, and grey where it glowed last
            e = noise.noise(Vector(q) * 17) + .5 * noise.noise(Vector(q) * 41)
            c = mix("#16110e", "#84532a", max(0, min(1, (n.length / rad - .72) * 2.4 + 1.1 * e)))
            return mix(c, "#9a9188", max(0, min(.8, (q.y / .24 - .62) * 1.6 + 1.1 * e)))
        return mix("#e9cf98", "#fffcf4", max(0, min(1, (n.length / rad - .70) * 5.5)))
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=detail, radius=rad)
    back = m.inverted()
    for v in b.verts:
        n = v.co.normalized()
        v.co = n * skin(n)
    p._take(b, "popped", m, colour=tone, soft_to=180, normal=round_from(skin))


bubble(pop, .195, (0, .180, 0), (1, .92, 1), (0, 0, 0), 3, 3)
for k, (x, y, z, rad) in enumerate(((.115, .235, .050, .155), (-.095, .245, .075, .160), (-.020, .240, -.125, .150), (.165, .130, -.075, .130), (.040, .115, .175, .135), (-.175, .125, -.030, .135), (-.120, .110, .160, .110), (.060, .100, -.190, .110), (-.110, .100, -.160, .105))):
    bubble(pop, rad, (x, max(y, rad * .94), z), (1, .93, 1), (k * 31, k * 77, 0), 20 + k, 4 if k < 2 else 3)
for x, y, z, rot, s_ in ((.040, .268, -.025, (24, 30, -20), .72), (-.045, .262, .000, (-18, 160, 24), .60)):    # hull
    m = place((x, y, z), rot, s_)
    pop.sheet(lambda u, v, m=m: m @ Vector(((u - .5) * .085 * (1 - .55 * (2 * v - 1) ** 2), .060 - 9 * ((u - .5) * .085) ** 2 - 5 * ((v - .5) * .13) ** 2, (v - .5) * .13)), 4, 6, "bean", thick=.0035, colour="#e08a3c")
r.spot("seat", (.70, .37, 14.25), (0, -110, 0), name="popcorn seat")

# A leaf that came in under a door.
lf = r.part("leaf", touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35, burst="dust", count=3), lm=.6, burn=dict(takes=7, burnt="leaf_ash", flame=1.6))
r.mat("dry_leaf", "#ffffff", tex="leaf_x", gloss=.25, wrap=.5, relief=1)
lm_ = place((.16, -.004, 7.95), (0, 38, 0))
leaf_wide = lambda t: .165 * math.sin(math.pi * min(1, t * 1.02) ** .8) ** .85 * (1 + .07 * math.sin(t * 40)) + .004
leafy = lambda u, v: tuple(lm_ @ Vector(((u - .5) * 2 * leaf_wide(v), .010 + .055 * abs(u - .5) ** 1.5 * 2 + .035 * (v - .4) ** 2 * 4 + .006 * math.sin(v * 25), (v - .5) * .66)))
lf.sheet(leafy, 14, 40, "dry_leaf", thick=.004, uv_scale=(1, 1), colour=lambda q: mix("#d9b49a", "#ffffff", .6 + .9 * noise.noise(q * 6)))
lf.tube([lm_ @ Vector((0, .016 + .035 * (v - .4) ** 2 * 4, (v - .5) * .66)) for v in (-.20, -.185, -.08, 0, .2, .4, .6, .8, .96)], [.013, .0125, .0085, .009, .008, .007, .006, .005, .003], "grit", 7, _smooth=True, colour="#8a5a34")

# Dust, which in a wall has had time to become somebody.
for k, (x, z, s, yaw) in enumerate(((-.98, 15.55, 1.0, 150), (1.02, 12.98, .72, -100), (-1.00, 1.45, .82, 75), (.98, 7.92, .60, -120))):
    b = r.part("dust_bunny", (x, 0, z), swing=dict(stands=True, sounds=["cloth_0", "rustle_0"], volume=.22, stiffness=60, damping=2.6, push=50, limit=16, burst="dust", count=6), lm=0, smooth_angle=80)
    m = place((0, 0, 0), (0, yaw, 0), s)
    c = lambda q: mix("#6a645c", "#b5aea2", max(0, min(1, .4 + q.y * 1.6 + .5 * noise.noise(q * 9))))
    wad(b, .20 * s, m @ Vector((0, .165, 0)), (1, .86, 1.12), (0, yaw, 0), 3, .16, colour=c, wisps=7, seed=k * 4 + 1, thin=.0014, fine=.20, deep=.012, hairs=105, stray=("#9c4a3c", "#48708a", "#c09a4a"))
    wad(b, .115 * s, m @ Vector((0, .285, .15)), (1, .95, 1), (0, yaw, 0), 3, .11, colour=c, wisps=4, seed=k * 4 + 2, thin=.0013, fine=.35, deep=.012, hairs=50, stray=("#48708a",))
    for e in (-1, 1):
        wad(b, .05 * s, m @ Vector((e * .055, .42, .11)), (.62, 2.0, .5), (-16, yaw, -e * 11), 2, .10, colour=c, wisps=0, seed=k * 4 + 3 + e, thin=.0008, fine=.2, hairs=12)
        b.ball(.0100 * s, m @ Vector((e * .050, .306, .2535)), "ink", seg=12)
# What fell when the plaster went on, along the foot of the walls.
crumbs = r.part("crumbs", lm=.4)
clear = [(HOLES["hall"][1], RIGHT), (HOLES["dinner"][1], LEFT)]
for k in range(64):
    i = (RIGHT, LEFT)[k % 2]
    n = math.dist(*wall(i))
    s = rng.uniform(.4, n - .4)
    if any(w == i and abs(s - c) < .75 for c, w in clear):
        continue
    q, _ = on(i, s, 0, .19 + abs(rng.gauss(0, .10)))
    e = rng.uniform(.018, .052)
    crumbs.rock(e, (q[0], e * .30, q[2]), "key_plaster", (1.2, .62, 1), .75, 2 if e > .044 else 1, colour=mix("#ffffff", "#c9bda8", rng.random()))

# Lint, which drifts along the foot of the walls and stays; and in it whatever is long and thin: hairs, and ends of thread.
lint = r.part("lint", lm=0)
# It lies round what stands on the floor and does not go through it.
STANDS = [(CX, CZ, .17), (-.72, 12.25, .13), (.70, 14.25, .30), (TX, TZ, .20), (.86, 4.92, .105), *((x, z, .19) for x, z, *_ in SEATS), *((x, z, .07) for x, z, _ in BEANS), (-.98, 15.55, .24), (1.02, 12.98, .18), (-1.00, 1.45, .20), (.98, 7.92, .15)]
free = lambda path, more=0.0: all(math.hypot(q.x - x, q.z - z) > far + more for q in path for x, z, far in STANDS)
for k in range(20):
    i = (RIGHT, LEFT)[k % 2]
    s = rng.uniform(.4, 15.8)
    if any(w == i and abs(s - c) < .80 for c, w in clear):
        continue
    big = rng.uniform(.05, .12)
    q, _ = on(i, s, 0, .16 + big * rng.uniform(.6, 1.4))
    tone, long = mix("#7b6a56", "#a59580", rng.random()), rng.uniform(1.0, 1.7)
    for _ in range(round(60 * big) + 4):                        # a nest of it, and nothing in the middle
        a, r0, h0, bend = rng.uniform(0, math.tau), big * rng.uniform(.15, .8), big * rng.uniform(.10, .55), rng.choice((-1, 1)) * rng.uniform(1.6, 3.4)
        path = [Vector((q[0] + math.cos(a + bend * t) * r0 * long * (.7 + .6 * t), .003 + h0 * math.sin(math.pi * t), q[2] + math.sin(a + bend * t) * r0 * (1.2 - .5 * t))) for t in (0, .25, .5, .75, 1)]
        c = mix(tone, "#cfc3b0", rng.random() * .4)
        if free(path):
            lint.tube(path, [.0010, .0025, .0029, .0025, .0008], "fluff", 3, caps=False, _smooth=True, colour=c)
for k in range(20):
    i = (RIGHT, LEFT)[k % 2]
    q, _ = on(i, rng.uniform(.5, 15.6), 0, .20 + abs(rng.gauss(0, .22)))
    a, turn_, step, path = rng.uniform(0, 6), rng.gauss(0, .55), rng.uniform(.035, .085), [Vector((q[0], .006, q[2]))]
    for e in range(9):
        a += turn_ + rng.gauss(0, .22)
        path.append(path[-1] + Vector((math.cos(a) * step, 0, math.sin(a) * step)))
        path[-1].y = .006 + .035 * abs(noise.noise(Vector((k * 3.3, e * .45, 0))))
    if not free(path, .006):
        continue
    if k % 4:
        lint.tube(through(path, steps=2)[0], .0017, "fluff", 3, caps=False, _smooth=True, colour=("#3b2f26", "#6e5a44", "#241f1c")[k % 3])
    else:
        cord(lint, through(path, steps=2)[0], .0050, ("#b5563c", "#4f7d8c", "#d9a441")[k // 4 % 3], seg=5)
# What spiders left between the studs and the laths, long ago: it has more dust on it than web.
for z, i, sgn, high in ((6.35, LEFT, 1, 3.65), (12.4, RIGHT, -1, 3.75), (2.3, LEFT, -1, 3.55)):
    s0 = at_z(i, z) + sgn * STUD_W / 2 * 1.02 * (1 if i == RIGHT else -1)
    way_ = sgn * (1 if i == RIGHT else -1)
    spokes_ = []
    for k in range(6):
        t = k / 5
        a = Vector(on(i, s0 + way_ * (.10 + .75 * t), high + .55 * (1 - t) ** 2, SEE + .012)[0])
        b = Vector(on(i, s0, high + .10 + .28 * t, SEE + .10 + .60 * t)[0])
        spokes_.append([a.lerp(b, e / 6) - Vector((0, .055 * math.sin(math.pi * e / 6) * (.6 + t), 0)) for e in range(7)])
    grey = lambda: mix("#6b645a", "#8d857a", rng.random())
    for path in spokes_:
        lint.tube(path, [.0022, .0018, .0030, .0018, .0026, .0018, .0022], "fluff", 3, caps=False, _smooth=True, colour=grey())
    for e in range(1, 6):
        across = [path[e] for path in spokes_]
        lint.tube([p_ if j % 2 == 0 else p_ - Vector((0, .012, 0)) for j, p_ in enumerate(across)], .0017, "fluff", 3, caps=False, _smooth=True, colour=grey())

# Light that gets in where it can, and the dust in it.
beams = r.part("shafts", loose=True, lm=0)
for i, s, high, wide, to in LEAKS:
    # The gap it comes through is the one nearest to that height.
    row = round((high - (SKIRT + .21 + LATH + GAP / 2)) / (LATH + GAP))
    y = SKIRT + .21 + LATH + GAP / 2 + row * (LATH + GAP)
    a, b = Vector(on(i, s, y, SEE - .030)[0]), Vector(to)
    d = (b - a).normalized()
    pitch, yaw = math.degrees(math.asin(-d.y)), math.degrees(math.atan2(d.x, d.z))
    torn = [on(i, s + (e / 12 - .5) * wide, y + sgn * (.026 * math.sin(math.pi * e / 12) ** .5 * (.75 + .5 * noise.noise(Vector((e * 1.7, sgn * 4, i)))) + .0005), SEE - .036)[0] for sgn, order in ((1, range(12, -1, -1)), (-1, range(1, 12))) for e in order]
    beams.mesh(torn, [range(len(torn))], "leaking", closed=False)
    beams.lathe([(1 + .16 * t, 2.6 * t) for t in (0, .15, .4, .7, 1)], tuple(a - d * .01), "shaft", 28, (90 + pitch, yaw, 0), caps=False, scale=(wide * .42, 1, .034))
    r.light(tuple(a + d * .10), "#ffd9a0", 5, 4.2, kind="spot", rot=(pitch, yaw, 0), angle=13, bulb=.02)
    r.spot("bits", tuple(a.lerp(b, .5)), (pitch, yaw, 0), name="dust in the light", of="motes", size=[wide * .8, .10, (b - a).length * .85], rate=5)
for way, (i, s) in HOLES.items():
    q, yaw = on(i, s)
    beams.lathe([(.36 + .20 * t, 1.7 * t) for t in (0, .2, .5, 1)], on(i, s, .52, .12)[0], "hole_haze", 28, (90 + 9, yaw, 0), caps=False)

# -- arriving, air and sound ------------------------------------------------------------------------------------------------------------------
f.home_mat(r, (.22, .001, 1.85), 0, "velvet_green", "brass_dull")
r.spawn((.22, .03, 1.85), 0)
r.spot("sound", (0, 3.0, 5), name="the house", clip="loop_draught", volume=.06, reach=16, near=5, pitch=.7)
r.spot("sound", (xr(12) - .3, 2.6, 12), name="wires", clip="loop_hum", volume=.05, reach=7, near=1, pitch=.8)
r.spot("bits", (0, 2.0, 4.2), name="dust 1", of="motes", size=[1.8, 3, 7], rate=5)
r.spot("bits", (0, 2.0, 11.8), name="dust 2", of="motes", size=[1.8, 3, 7], rate=5)
r.spot("bunny", (-.75, .02, 2.95), (0, 60, 0))
r.spot("probe", (.1, 1.7, 7.4), size=[3.4, 5.6, L + .6], centre=[-.1, .9, L / 2 - 7.4], resolution=256)
r.air(ambient="#3b3128", bounds=((0, 2.4, L / 2), (3.1, 5.2, L + .3)))

# -- something to shoot with, and something to shoot at ------------------------------------------------------------------------
def needle(p, point, way, colour, seg=10, long=.40):
    """A glass-headed pin. point: its sharp end, way: from there to the head. Thirty-four to forty millimetres, by six tenths."""
    point, way = Vector(point), Vector(way).normalized()
    fine = seg > 12                      # for the ones that somebody holds
    p.tube([point, point + way * .012, point + way * .034, point + way * (long - .024)] if fine else [point, point + way * .030, point + way * (long - .024)], [.0003, .0016, .0030, .0030] if fine else [.0005, .0030, .0030], "nickel", 7 if fine else 5, _smooth=fine)
    yaw, pitch = math.degrees(math.atan2(way.x, way.z)), -math.degrees(math.asin(max(-1, min(1, way.y))))
    if fine:                             # the glass drew itself out down the wire as it set
        p.lathe([(.0020, -.0285), (.0042, -.0262), (.0066, -.0218), (.0112, -.0170), *((.020 * math.cos(math.radians(a)), .020 * math.sin(math.radians(a))) for a in (-34, -12, 10, 32, 52, 71)), (0, .020)], point + way * (long - .020), "bakelite", seg, (pitch + 90, yaw, 0), caps=False, colour=colour)
    else:
        p.ball(.020, point + way * (long - .020), "bakelite", seg=seg, rot=(pitch + 90, yaw, 0), colour=colour)


GLASS = "#3d8fa6"                   # the ones that are shot
# It hangs by its bow from two spent matches, nose up. Everything below is in its own axes: +z the way it shoots,
# +y up, and nought where the hand closes.
LS = at_z(LEFT, 11.27)
lq, lyaw = on(LEFT, LS, 1.13, .275)
lrot = (-90, lyaw + 180, 0)
AXIS, ROOF, NOTCH = .100, .1585, .285    # the middle of the pencil, the top of the rails, where the bow goes through
LOAD = ROOF + .0183                      # a head of 20 lies this high in a groove of 16
BACK = .0595                             # where the back of the head is, against the band
TIP = BACK + .40
bow = r.part("launcher", lq, lrot, turned=True, loose=True, smooth_angle=50, launcher=dict(muzzle=[0, round(LOAD, 4), round(TIP, 4)], ready="launcher_ready", pin="launcher_pin", name=""))

# The stock: the last six centimetres of a pencil. Where the paint stops it goes in and out, as sharpening leaves it.
FLAT, SIDES_ = .035, 24
six = lambda a: min(FLAT / math.cos((a - math.pi / 2 + math.pi / 6) % (math.pi / 3) - math.pi / 6), .0398)
CONE = .27                               # how fast the point narrows
mouth = lambda a: .335 - (six(a) - FLAT) / CONE
ring_at = lambda f_: [f_(math.tau * k / SIDES_) for k in range(SIDES_)]
polar = lambda a, rad, z: (math.cos(a) * rad, AXIS + math.sin(a) * rad, z)
def paint(q):
    """Rubbed through to the wood along its edges, where it has lain among keys, and most by the hand."""
    out = math.hypot(q.x, q.y - AXIS)
    worn = max(0, out - .0385) * 700 * max(0, noise.noise(Vector((q.x * 40, q.y * 40, q.z * 13 + 4))) + .22)
    return mix(mix("#3c7f6c", "#2f6556", max(0, noise.noise(q * 17))), "#d9b98a", min(.9, worn))
bow.loft([ring_at(lambda a, t=t: polar(a, six(a), -.1025 + (mouth(a) + .1025) * t)) for t in (0, .22, .42, .62, .81, 1)], "bakelite", soft=False, colour=paint)
# Stamped in gold leaf on two of its sides: how hard it is, and two lines round the end.
for z0, z1 in ((-.0975, -.0945), (-.0920, -.0850)):
    bow.loft([ring_at(lambda a, z=z: polar(a, six(a) + .0009, z)) for z in (z0, z1)], "old_brass", soft=False)
for s in (-1, 1):
    side_ = place((0, AXIS, 0), (0, 0, 120 * s))
    def leaf_(pts, z0, wide=.0030):
        """A stroke of the stamp, on the flat that looks down and out. pts: (along, across)."""
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            one, two = Vector((b0, FLAT + .0009, z0 + a0)), Vector((b1, FLAT + .0009, z0 + a1))
            d_ = (two - one).normalized() * wide / 2
            e_ = Vector((d_.z, 0, -d_.x))
            quad = [side_ @ q for q in (one - d_ - e_, one - d_ + e_, two + d_ + e_, two + d_ - e_)]
            look = (quad[1] - quad[0]).cross(quad[2] - quad[1]).dot(quad[0] - Vector((0, AXIS, quad[0].z)))
            bow.mesh(quad, [(0, 1, 2, 3) if look > 0 else (3, 2, 1, 0)], "old_brass", closed=False)
    k = -s
    for z0, strokes in ((.118, [[(0, -.010), (0, .010)], [(.016, -.010), (.016, .010)], [(0, 0), (.016, 0)]]),
                        (.146, [[(0, -.010), (0, .010), (.011, .009), (.013, .005), (.009, .000), (.013, -.005), (.011, -.009), (0, -.010)], [(0, 0), (.009, 0)]])):
        for one in strokes:
            leaf_([(a * k, b) for a, b in one], z0 if k > 0 else .280 - z0)
strip(bow, [ring_at(lambda a: polar(a, rad(a), z(a))) for rad, z in (
    (lambda a: .0115, lambda a: .335 + (FLAT - .0115) / CONE), (lambda a: six(a) - .0002, lambda a: mouth(a) + .0002))], "matchwood")
bow.lathe([(.0117, .4215), (.0065, .4405), (.0035, .4435), (0, .4445)], (0, AXIS, 0), "ink", 18, (90, 0, 0), caps=False)
bow.lathe([(.0372, -.172), (.0392, -.168), (.0392, -.152), (.0372, -.148), (.0372, -.142), (.0392, -.137), (.0392, -.126), (.0378, -.121), (.0416, -.112), (.0418, -.105), (.0405, -.1018), (.034, -.1016)], (0, AXIS, 0), "old_brass", 24, (90, 0, 0), caps=False)
# Its rubber, worn round on one side and grey with what it has taken out; and the prick punches that hold the brass on.
bow.lathe([(0, -.2300), (.014, -.2302), (.024, -.2280), (.0315, -.2215), (.0352, -.2110), (.0362, -.1960), (.0362, -.1680)], (0, AXIS, 0), "wick_wax", 24, (90, 0, 0), caps=False, wobble=.03,
          colour=lambda q: mix("#cf8580", "#6d5557", max(0, min(.8, (-.205 - q.z) * 26 + 1.1 * noise.noise(q * 55)))))
for k in range(8):
    a = math.tau * k / 8 + .2
    bow.lathe([(.0034, .0002), (.0022, -.0004), (0, -.0010)], (math.cos(a) * .0386, AXIS + math.sin(a) * .0386, -.1450), "ink", 5, (0, 0, math.degrees(a) - 90), caps=False)

# Two matches make the groove. Their heads are what one aims between.
for s in (-1, 1):
    timber(bow, (.0235, .0235, .412), (s * .01975, ROOF - .01175, .124), "matchwood", bevel=.002, step=.2, chip=.2, colour="#fff2da")
    bow.lathe([(.0105, .046), (.0145, .036), (.0163, .022), (.0168, .006), (.0160, -.010), (.0118, -.0190), (.0055, -.0232), (0, -.0240)][::-1], (s * .0205, ROOF - .0100, -.084), "grit", 14, (90, 0, 0), caps=False, wobble=.05, colour=lambda q: mix("#a83226", "#7a2119", max(0, noise.noise(q * 90))))

# The bow: a hairpin, opened out. It is let into the pencil under the matches.
half_ = [(0, .127, NOTCH), (.055, .1275, NOTCH + .001), (.110, .136, .272), (.165, .149, .247), (.215, .163, .214), (.246, .172, .180), (.262, LOAD, .150), (.277, LOAD, .137), (.291, LOAD, .143), (.297, LOAD, .158)]
limb, _ = through(half_, steps=5)
wire = []
for k, q in enumerate(limb):
    t = (k - 11) / 13                    # the crimps that hold hair
    wire.append(q + Vector((.35, 0, 1)).normalized() * (.0065 * math.sin(t * math.tau * 2.5) * math.sin(math.pi * t) ** .5 if 0 < t < 1 else 0))
flip = lambda q: Vector((-q[0], q[1], q[2]))
wire = [q for k, q in enumerate(wire) if 10 < k < 26 or k % 2 == 0 or k > 34]
bow.tube([flip(q) for q in wire[:0:-1]] + wire, .0080, "old_brass", 8, _smooth=True)
for s in (1, -1):
    bow.ball(.0135, (s * .297, LOAD, .163), "bakelite", seg=14, colour="#2a1a14")

# The band goes round both ends of it, and back behind the two fingers of the catch.
POST = (.0465, .065)                     # the fingers, x and z
hold = Vector((.262, LOAD, .150))
to = Vector((hold.x - POST[0], 0, hold.z - POST[1])).normalized()       # from a finger to the end of the bow
square = Vector((to.z, 0, -to.x))        # behind it, and level
path = []                                # middle, which way is outward, which way is broad
UP = Vector((0, 1, 0))
for a in (90, 45, 0, -45, -90):
    o = to * math.cos(math.radians(a)) + UP * math.sin(math.radians(a))
    path.append((hold + o * .0118, o, square))
def quarter(low):
    """From one end of the bow to the middle, over (1) or under (-1)."""
    end, turn_ = hold + UP * .0118 * low, Vector((POST[0], LOAD + .0062 * low, POST[1]))
    out = []
    for a in (0, 1):
        n_ = (square * (1 - a) + Vector((0, 0, -1)) * a).normalized()
        out.append((turn_ + n_ * .0092, n_, UP))
    first = out[0][0]
    for t in (.75, .4):
        n_ = (square * t + UP * low * (1 - t)).normalized()
        out.insert(0, (end.lerp(first, t), n_, n_.cross(to)))
    return out
under, over = quarter(-1), quarter(1)
mirror = lambda e: (flip(e[0]), flip(e[1]), flip(e[2]))
loop = path + under + [mirror(e) for e in under[::-1]] + [mirror(e) for e in path[::-1]] + [mirror(e) for e in over] + over[::-1]
points, last = [], None
for c, o, w_ in loop:
    o = o.normalized()
    w_ = (w_ - o * w_.dot(o)).normalized()
    if last is not None and w_.dot(last) < 0:
        w_ = -w_
    last = w_
    points.append((c, o, w_))
twist_ = points[0][2].dot(points[-1][2]) < 0
verts = [c + o * .0036 * math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) + w_ * .0058 * math.copysign(abs(math.cos(a)) ** .7, math.cos(a)) for c, o, w_ in points for a in (math.tau * (k + .5) / 6 for k in range(6))]
faces_ = []
for i in range(len(points)):
    for k in range(6):
        j, e = (i + 1) % len(points), (k + 1) % 6
        # Half a turn too many comes to the same, for a thing with two sides alike.
        far_ = [(q + 3) % 6 if twist_ and j == 0 else q for q in (k, e)]
        faces_.append((i * 6 + k, i * 6 + e, j * 6 + far_[1], j * 6 + far_[0]))
bow.mesh(verts, faces_, "wick_wax", _round=True, colour="#c98d55")

# The catch and the trigger: one paper clip, round a pin that goes through the pencil. Pull it and the fingers bow.
clip_ = [(POST[0], LOAD + .024, POST[1] - .003), (POST[0], LOAD + .016, POST[1]), (POST[0], AXIS + .012, POST[1])]
for k in range(9):                       # once round
    a = math.radians(140 - 40 * k)
    clip_.append((POST[0] + .0115 * (k + 1) / 9, AXIS + math.sin(a) * .0097, POST[1] + .0097 + math.cos(a) * .0097))
clip_ += through([(.0585, .080, .067), (.055, .062, .075), (.038, .046, .084), (.018, .036, .088), (.0115, .018, .085), (.0100, -.008, .078)], steps=2)[0] + [Vector((.0088, -.0185, .0772)), Vector((.0055, -.0245, .0774)), Vector((0, -.0268, .0775))]
bow.tube(clip_ + [tuple(flip(q)) for q in clip_[-2::-1]], .0055, "nickel", 7, _smooth=True, ends="round")
PIVOT = POST[1] + .0097
bow.tube([(-.069, AXIS, PIVOT), (.069, AXIS, PIVOT)], .0042, "iron", 7)
for s in (-1, 1):
    bow.ball(.0105, (s * .072, AXIS, PIVOT), "bakelite", seg=12, colour="#e8dcc0")

# Thread, wound round pencil and matches both. The nose of a pin lies on it.
THREAD, YARN = .0041, "#dccfae"
hull = [(.0315, ROOF), (-.0315, ROOF), (-.0398, AXIS), (-.0200, AXIS - FLAT), (.0200, AXIS - FLAT), (.0398, AXIS)]


def winding(z0, turns, layer=0):
    """Round and round, from z0 on. The ends go in under it."""
    n, off, one = len(hull), THREAD + layer * .0071, []
    for i, (x, y) in enumerate(hull):
        (x0, y0), (x1, y1) = hull[i - 1], hull[(i + 1) % n]
        ways_ = [(ay / math.hypot(ax, ay), -ax / math.hypot(ax, ay)) for ax, ay in ((x - x0, y - y0), (x1 - x, y1 - y))]
        if y == AXIS:                    # hardly a corner: one bend will do
            m_ = Vector(ways_[0]) + Vector(ways_[1])
            ways_ = [m_ / m_.length_squared * 2]
        one += [(x + w_[0] * off, y + w_[1] * off) for w_ in ways_]
    line_ = [Vector((*one[k % len(one)], z0 + k / len(one) * THREAD * 2)) for k in range(5, 5 + turns * len(one) + 1)]
    dip = lambda q: Vector((q.x * .5, AXIS + (q.y - AXIS) * .5, q.z))
    return [dip(line_[0]), *line_, dip(line_[-1])]


for z0, turns, layer in ((.2480, 3, 0), (.2521, 2, 1), (.2935, 3, 0), (.2976, 2, 1), (-.062, 3, 0)):
    cord(bow, winding(z0, turns, layer), THREAD, YARN, seg=5, caps=False)
for s in (1, -1):                        # and round the bow, close up on either side
    a_, b_ = limb[4], limb[7]
    d_ = (b_ - a_).normalized()
    e_ = d_.cross(UP).normalized()
    u_ = e_.cross(d_)
    coil = [a_ + d_ * THREAD * 2 * k / 8 + (e_ * math.cos(math.tau * k / 8) + u_ * math.sin(math.tau * k / 8)) * (.0084 + THREAD) for k in range(21)]
    coil = [Vector((.034, .134, NOTCH - .018)), *coil, Vector((.034, .120, NOTCH + .017))]
    cord(bow, [q if s > 0 else flip(q) for q in coil], THREAD, YARN, seg=5, caps=False)

# The grip: four matches in a bundle, bound, and stuck on with a drop of candle.
RAKE = 14.8
gm = place((0, 0, 0), (RAKE, 0, 0))
for k, (x, z) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
    low = (-.086, -.090, -.083, -.088)[k]
    bow.box((.0214, .070 - low, .0214), gm @ Vector((x * .0108, (.070 + low) / 2, z * .0108)), "matchwood", (RAKE, 0, 0), bevel=.002, colour=lambda q, c=("#ffffff", "#f3deb8", "#fff4e0", "#ecd2a2")[k], b=k == 2: mix(c, "#2a211c", max(0, min(1, (-.060 - q.y) * 45))) if b else c)      # one of them was used
bow.lathe([(.0150, -.0650), (.0270, -.0665), (.0325, -.0650), (.0340, -.0610), (.0325, -.0570), (.0322, -.0550), (.0338, -.030), (.0345, 0), (.0330, .028), (.0322, .0400), (.0340, .0440), (.0325, .0485), (.0150, .0490)], (0, 0, 0), "thread", 22, (RAKE, 0, 0), caps=False, colour=lambda q: mix("#c8963c", "#8d6426", max(0, min(.7, .15 + 1.2 * noise.noise(q * 24) + 9 * max(0, -.045 - (gm.inverted() @ q).y)))))
# The last turn goes down slantwise over all the others and is tucked in at the foot; its end sticks out.
coil = [gm @ Vector((math.cos(a) * (.0352 + .0012 * (k in (0, 13))), .038 - .092 * k / 13, math.sin(a) * (.0352 + .0012 * (k in (0, 13))))) for k in range(14) for a in (1.9 + k * .43,)]
cord(bow, [gm @ Vector((.012, .042, .030)), *coil, gm @ Vector((.0365, -.060, .012)), gm @ Vector((.042, -.074, .020))], .0026, "#dba94c", seg=5, caps=True)
bow.ball(1, gm @ Vector((0, .063, 0)), "wick_wax", (.039, .0185, .044), 16, (RAKE * .4, 0, 0), colour="#efe3c8")
for x, z, down in ((.0235, .0250, .026), (-.0300, .0110, .016)):     # and two drops that ran down before they set
    bow.lathe([(.0052, 0), (.0040, -down * .45), (.0046, -down * .80), (.0050, -down * .93), (.0036, -down * 1.08), (0, -down * 1.14)][::-1], gm @ Vector((x * 1.06, .056, z * 1.06)), "wick_wax", 8, (RAKE, 0, 0), caps=False, colour="#efe3c8")

ready = r.part("launcher_ready", lq, lrot, turned=True, loose=True, smooth_angle=50, parent=bow)
needle(ready, (0, LOAD, TIP), (0, 0, -1), GLASS, 16)

# Two matches to hang it on, let into the board, and a slice of cork with the rest of the pins.
hang = place(lq, lrot)
rack = r.part("launcher_rack", smooth_angle=50, touch=dict(sounds=["wood_0", "tink_1"], volume=.25, radius=.17, at_local=list(on(LEFT, LS - .56, 1.20, .30)[0])))
for s in (-1, 1):
    i = min(range(len(limb)), key=lambda k: abs(limb[k].x - .088))
    q = limb[i]
    d_ = (limb[i + 1] - limb[i - 1]).normalized()
    down = Vector((d_.z, 0, -d_.x)) * (.008 + .0118)
    at_ = hang @ (q + down if s > 0 else flip(q + down))
    way = Vector((math.sin(math.radians(lyaw)), 0, math.cos(math.radians(lyaw))))
    match(rack, at_ - way * .31, at_ + way * .058, s < 0, 16)
cq, cyaw = on(LEFT, LS - .56, 1.20, .178)
rack.lathe([(.118, 0), (.126, .006), (.128, .050), (.126, .094), (.119, .100), (0, .101)], cq, "grit", 28, (90, cyaw, 0), caps=False, colour="#c99e6e")
cm = place(cq, (0, cyaw, 0))
for x, y, wide_ in ((-.082, -.018, 0), (-.030, .088, 1), (.078, -.048, 1), (.030, -.092, 0), (.010, -.012, 0), (-.092, .040, 1)):   # what makes it look like cork
    rack.lathe([(.011, .1005), (.009, .1032), (0, .1032)], cm @ Vector((x, y, 0)), "bean", 6, (90, cyaw, 0), caps=False, colour="#ffffff", scale=(1, 1, .5) if wide_ else (.45, 1, 1))
SPARE = (((-.055, .045), (-9, 17), "#e6d9b8"), ((.060, .020), (13, 21), "#c8923a"), ((-.020, -.062), (-4, 9), "#b5563c"))
def stuck(at_, lean, deep=.035):
    """Where the point of a pin in the cork is, and which way its head is."""
    a, b = (math.radians(e) for e in lean)
    way = Vector((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)))
    return cm @ (Vector((*at_, .101)) - way * deep), cm.to_3x3() @ way
for at_, lean, c in SPARE:
    needle(rack, *stuck(at_, lean), c, 12)
point, way = stuck((.018, .062), (3, 27))
shot = r.part("launcher_pin", point, (math.degrees(math.asin(way.y)), math.degrees(math.atan2(-way.x, -way.z)), 0), turned=True, loose=True, smooth_angle=50)
needle(shot, (0, 0, 0), (0, 0, -1), GLASS, 16)

# What there is to hit: the tomato that everybody's grandmother had, crown outwards, down at the far end.
TR, TD = .345, .40
FS = math.dist(*wall(FAR)) / 2
tq, tyaw = on(FAR, FS, 1.95, .17)
tm = place(tq, (0, tyaw, 0)) @ place((0, 0, 0), (84, 0, 0))    # its +y comes out into the room, and a little down
tom = r.part("pincushion", solid=True, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), smooth_angle=60)


def plump(a, t):
    """A place on it: a round the crown, t from the back (0) to the crown (1)."""
    b = math.pi * (t - .5)
    out = abs(math.cos(b)) ** .72
    pinch = 1 - .115 * (1 - abs(math.sin(a * 4)) ** .62) * min(1, out * 1.6)
    up = TD / 2 * (1 + math.copysign(abs(math.sin(b)) ** .86, b))
    return Vector((math.cos(a) * TR * out * pinch, up - .055 * max(0, 1 - out / .55) ** 1.5 * (t > .5) - .030 * (1 - pinch) / .115 * (t > .5) * out, math.sin(a) * TR * out * pinch))


steps_ = (.16, .35, .48, .60, .71, .81, .895, .96, .9995)
strip(tom, [[tuple(tm @ plump(math.tau * k / 40, t)) for k in range(40)] for t in steps_], "satin", colour="#cc4030")
tom.mesh([tuple(tm @ plump(math.tau * k / 40, .16)) for k in range(40)], [range(40)], "satin", closed=False, colour="#cc4030")
for k in range(8):                       # pulled in with thread
    cord(tom, [tm @ ((plump(math.tau * k / 8, t) - Vector((0, TD / 2, 0))) * 1.012 + Vector((0, TD / 2, 0))) for t in steps_[1:-1]], .0066, "#4f8a54", seg=5, caps=False)
crown = tm @ plump(0, .9995)
for k in range(6):                       # a star of felt
    a = math.tau * (k + .5) / 6 + .12
    rows_ = []
    for t, wd in ((0, .030), (.35, .044), (.7, .030), (1, .002)):
        rad = .012 + .150 * t
        b_ = next((e / 200 for e in range(200, 100, -1) if math.hypot(*plump(a, e / 200).xz) >= rad), .8)
        for s in (-1, 0, 1):
            q = plump(a, b_)
            rows_.append(Vector((math.cos(a) * rad - math.sin(a) * wd * s, q.y + .011 + .010 * t + (.003 if s == 0 else 0), math.sin(a) * rad + math.cos(a) * wd * s)))
    tom.sheet(lambda u, v, g=rows_: tuple(tm @ g[round(v * 3) * 3 + round(u * 2)]), 2, 3, "fluff", thick=.007, colour="#4d7a45")
tom.ball(.026, crown + tm.to_3x3() @ Vector((0, .016, 0)), "fluff", (1, 1, .7), 10, colour="#3f6a3c")
# Its loop, its nail, and the strawberry, which is for sharpening.
top_q = Vector(on(FAR, FS + .02, 2.44, SEE + .20)[0])
nail(nails, top_q + Vector((0, .015, 0)), Vector(on(FAR, FS + .02, 2.42, -.10)[0]), .017)
high = max((math.pi / 2, -math.pi / 2), key=lambda a: (tm @ plump(a, .42)).y)
rim = [tm @ plump(high + d, .42) for d in (-.22, .22)]
cord(tom, through([rim[0] - Vector((0, .02, 0)), rim[0].lerp(top_q, .55), top_q + Vector((-.026 if rim[0].x < rim[1].x else .026, .012, 0)), top_q + Vector((0, .040, 0)), top_q + Vector((.026 if rim[0].x < rim[1].x else -.026, .012, 0)), rim[1].lerp(top_q, .55), rim[1] - Vector((0, .02, 0))], steps=2)[0], .0085, "#4f8a54", seg=6)
berry = tm @ plump(high + math.pi + .40, .42)
cord(tom, [berry + Vector((0, .03, 0)), berry - Vector((0, .085, 0))], .0062, "#4f8a54", seg=5, caps=False)
tom.lathe([(0, -.265), (.012, -.260), (.034, -.225), (.054, -.180), (.062, -.140), (.054, -.110), (.030, -.096), (0, -.092)], berry, "satin", 12, caps=False, colour="#cc4030")
cap = lambda rad, y: [tuple(berry + Vector((math.cos(math.tau * k / 12) * rad[k % 2], y[k % 2], math.sin(math.tau * k / 12) * rad[k % 2]))) for k in range(12)]
strip(tom, [cap((.071, .0625), (-.152, -.114)), cap((.0605, .0605), (-.107, -.107)), cap((.036, .036), (-.091, -.091)), cap((.0005, .0005), (-.084, -.084))], "fluff", colour="#4d7a45")
needles = ((1.15, .84, .10), (2.75, .72, -.12), (4.45, .80, .16), (5.60, .66, .05))
for (a, t, skew), c in zip(needles, ("#e6d9b8", "#c8923a", "#5b7f4a", "#e6d9b8")):
    q = plump(a, t)
    n_ = (plump(a + .05, t) - plump(a - .05, t)).cross(plump(a, t + .02) - plump(a, t - .02)).normalized()
    n_ = n_ if n_.dot(q - Vector((0, TD * .4, 0))) > 0 else -n_
    n_ = (n_ + Vector((skew, .55, -skew))).normalized()
    needle(tom, tm @ (q - n_ * .13), tm.to_3x3() @ n_, c)
# To one side of it a bit of a lolly stick on two nails, with whatever glass has rolled under the skirting. To the other a
# button on a thread. Neither is there for any reason but the pins.
GLASSY = dict(alpha=.55, gloss=.96)
r.mat("bead_glass", "#ffffff", shader="Glass", **GLASSY)
LY = 1.605
gm = place(on(FAR, FS + .80, LY)[0], (0, tyaw, 0))
stick_ = r.part("ledge", smooth_angle=50, touch=dict(sounds=["wood_0", "wood_2"], volume=.35))
# Pressed out of a sheet of birch, the free end of it round, the other cut to fit by the post, and every edge a little rubbed; what was on it has left it darker here and there.
about_ = [(s_ * (.430 + (.095 if s_ < 0 else .002) * math.cos(a)), s_ * .095 * math.sin(a)) for s_ in (1, -1) for a in (math.radians(-90 + 11.25 * k) for k in range(17))]
flat_ = lambda y_, by: [gm @ Vector((x + (math.copysign(.430, x) - x) * by / .095, y_, .205 + z_ * (1 - by / .095))) for x, z_ in about_]
licked = lambda q: mix("#f0d8ae", "#d6a884", max(0, min(.8, .35 + .9 * noise.noise(q * 5))))
off_mid = lambda q: q - gm @ Vector((max(-.43, min(.43, (gm.inverted() @ q).x)), 0, .205))
skin_of(stick_, [flat_(*e) for e in ((-.0110, .0060), (-.0090, .0015), (-.0055, 0), (.0055, 0), (.0090, .0015), (.0110, .0060))], "matchwood", off_mid, colour=licked)
for y_, s_ in ((.0110, 1), (-.0110, -1)):
    ring_ = [*flat_(y_, .0060)]
    lengths = [(k, 33 - k) for k in range(17)]      # long faces from one side to the other, and nothing meets in the middle
    stick_.mesh(ring_, [(lengths[k][0], lengths[k][1], lengths[k + 1][1], lengths[k + 1][0])[::s_] for k in range(16)], "matchwood", closed=False, colour=licked)
for x in (-.27, .26):
    nail(stick_, gm @ Vector((x, -.027, .335)), gm @ Vector((x, -.031, -.1)), .015)


def round_jag(p, mat, prof, seg, own, colour, low, high):
    """The bottom of a round glass thing, as far up as it still goes. prof: height to radius."""
    top = [own.uniform(low, high) for _ in range(seg)]
    for way in (1, -1):
        p.sheet(lambda u, v: (math.cos(math.tau * u * -way) * prof(v * top[round(u * seg * way) % seg]), .001 + v * top[round(u * seg * way) % seg], math.sin(math.tau * u * -way) * prof(v * top[round(u * seg * way) % seg])), seg, 3, mat, colour=colour)


for k, (x, rad, c) in enumerate(((-.32, .074, "#4fb0c8"), (-.12, .060, "#e0a23c"), (.09, .082, "#c8506a"))):
    own, at_ = random.Random(k), gm @ Vector((x, .0, .205))
    b = r.part("bead", at_, (0, 40 * k, 0), loose=True, shatter=dict(open=True, count=20, blow=1.4, broken="bead_broken" + ("", "_2", "_3")[k], shardcolour=c))
    # Wound hot round a wire: the glass bulges over its own middle, and what kept it off the wire is still in the hole.
    slope = lambda t, rad=rad: (rad * math.cos(t) ** .82, rad * (.88 + .88 * math.sin(t)))
    b.lathe([(.0145, .13 * rad), *(slope(math.radians(t)) for t in (-74, -54, -33, -11, 11, 33, 54, 74)), (.0145, 1.63 * rad)], (0, 0, 0), "bead_glass", 26, caps=False, colour=c)
    def core(p, rad=rad, c=c, seg=18):
        """The heart of it, wound first, of a glass that light does not get through; the clear one went over that."""
        low, high, dark = .10 * rad, 1.66 * rad, mix(c, "#3a1c14", .25)
        p.lathe([(.0095, low + .008), (.0108, low), (.0145, low + .002), *((.66 * rad * math.cos(math.radians(t)) ** .8, rad * (.88 + .66 * math.sin(math.radians(t)))) for t in (-66, -42, -14, 14, 42, 66)), (.0145, high - .002), (.0108, high), (.0095, high - .008)], (0, 0, 0), "bakelite", seg, caps=False,
                colour=lambda q: mix(dark, c, max(0, min(1, .5 + 2.4 * noise.noise(Vector((q.y * 60, math.atan2(q.z, q.x) * .4, 0)))))))   # wound on in turns, no two of them as hot
        p.lathe([(.0097, high - .007), (0, high - .007)], (0, 0, 0), "gap_dark", 10, caps=False)
    core(b)
    round_ = lambda t, a, out=1.0: Vector((slope(t)[0] * out * math.cos(a), slope(t)[1], slope(t)[0] * out * math.sin(a)))
    if k == 0:                        # a thread of cream, trailed round it and not quite meeting itself
        b.tube([round_(.24 * math.sin(a * 4), a, .995) for a in (math.tau * i / 40 for i in range(40))], [.0012, .0030, *[.0036] * 35, .0044, .0040, .0016], "bakelite", 4, _smooth=True, colour="#efe0bd")
    elif k == 1:                      # drops, pressed flat while they were soft
        for i in range(6):
            q = round_(.10 if i % 2 else -.12, math.tau * i / 6, .985)
            b.ball(.0135, q, "bakelite", (1, 1, .42), 10, (0, 90 - 60 * i, 0), colour="#7c3527" if i % 2 else "#f0e2c0")
    else:                             # a ribbon that sank in
        for s in (0, math.pi):
            b.sheet(lambda u, v: Vector((math.cos(s + 5.2 * u), 0, math.sin(s + 5.2 * u))) * slope(-.85 + 1.7 * u)[0] * .78 + Vector((0, slope(-.85 + 1.7 * u)[1] * .9 + .05 * rad + (v - .5) * .015 * math.sin(math.pi * (.08 + .84 * u)), 0)), 16, 1, "bakelite", both=True, colour="#f3d9c4")
    b = r.part("bead_broken", at_, loose=True)
    round_jag(b, "bead_glass", lambda y, rad=rad: math.sqrt(max(0, rad * rad - (y - .88 * rad) ** 2)), 13, own, c, .45 * rad, 1.5 * rad)
    core(b, rad * .97, seg=14)
    slivers(b, (0, 0, .03), (.085, .045), 6, "bead_glass", own, .026, .005, colour=c)
own, at_ = random.Random(9), gm @ Vector((.31, 0, .200))
b = r.part("vial", at_, loose=True, shatter=dict(open=True, count=26, blow=1.4, broken="vial_broken", shardcolour="#cfe6d8"))
b.lathe([(0, .012), (.044, .012), (.044, .20), (.020, .235), (.020, .262), (.027, .268), (.027, .276), (.024, .280), (.031, .280), (.034, .270), (.028, .258), (.028, .240), (.0335, .228), (.0455, .2180), (.0520, .2090), (.054, .198), (.054, .010), (.0515, .003), (.046, 0), (.036, .0015), (0, .0045)][::-1], (0, 0, 0), "bead_glass", 24, caps=False, colour="#cfe6d8")
b.lathe([(0, .012), (.043, .013), (.043, .0870), (.0405, .0852), (0, .0850)][::-1], (0, 0, 0), "bakelite", 24, caps=False, colour=lambda q: mix("#a8702a", "#d9a24c", max(0, min(1, (q.y - .070) * 40))))
b.lathe([(0, .2245), (.0175, .225), (.0192, .229), (.0198, .28), (.0275, .291), (.0288, .298), (.0284, .320), (.0265, .3255), (0, .327)], (0, 0, 0), "grit", 16, caps=False, colour="#c99e6e")
b = r.part("vial_broken", at_, loose=True)
round_jag(b, "bead_glass", lambda y: .054, 9, own, "#cfe6d8", .03, .13)
b.lathe([(0, .0025), (.075, .0025), (.10, .001)][::-1], (.02, 0, .0), "bakelite", 14, caps=False, colour="#a8702a", wobble=.12)  # and what was in it
b.lathe([(0, 0), (.019, .001), (.0195, .055), (.029, .075), (.028, .10), (0, .102)], (-.10, .0285, .05), "grit", 16, (90, 60, 0), caps=False, colour="#c99e6e")
slivers(b, (0, .003, .03), (.09, .05), 7, "bead_glass", own, .032, .006, colour="#cfe6d8")

bm_ = place(on(FAR, FS - .78, 2.62, .27)[0], (0, tyaw, 0))
nail(nails, bm_ @ Vector((0, .012, .06)), bm_ @ Vector((0, -.010, -.3)), .016)
b = r.part("target", bm_ @ Vector((0, 0, 0)), (0, tyaw, 0), swing=dict(sounds=["china_0", "china_1", "tink_1"], volume=.5, stiffness=9, damping=.6, push=60, limit=50))
button(b, (0, -.50, -.02), .19, "#e4d6b4", (90, 0, 0), .04)
for s in (-1, 1):
    cord(b, [(s * .012, .012, 0), (s * .025, -.25, .016), (s * .030, -.306, .0265), (s * .031, -.345, .0275), (s * .19 * .17, -.50 + .19 * .17 + .012, .0095), (s * .19 * .17, -.50 + .19 * .17, .003), (s * .19 * .17, -.50 + .19 * .17, -.03)], .006, "#d0694c", seg=6)

# What a leaf leaves, and popcorn, which was never far from it.
f.ash(r, (.16, 0, 7.95), r=.25, seed=8, name="leaf_ash", wood=False)
b = r.part("popcorn_burnt", (.70, 0, 14.25), loose=True, smooth_angle=80)
for k, (x, y, z, rad) in enumerate(((0, .125, 0, .150), (.140, .095, .080, .115), (-.130, .095, .090, .118), (.030, .085, -.150, .110), (-.090, .205, -.045, .092), (.075, .215, .035, .090), (.275, .040, -.070, .055), (-.225, .038, -.150, .050))):
    bubble(b, rad, (x, y, z), (1, .84, 1), (k * 41, k * 67, 0), 40 + k, 3 if k < 4 else 2, burnt=True)

# What the string of lights sends into the corners where these are.
r.light((-.42, 2.05, 11.15), "#ffd2a0", .55, 2.6, bulb=.12)
r.light((.10, 2.35, 14.75), "#ffd2a0", .6, 2.6, bulb=.12)
# There is no front door, so whoever wants to be alone in here does it by the kitchen hole.
lock_, lyaw_ = on(NEAR, HOLES["kitchen"][1] + .86, 1.18, .182)
r.spot("lock", lock_, (0, lyaw_, 0))
# Planed sides of studs, which is all the flat wall there is in here. To the house these are miniatures, five by seven centimetres.
r.spot("art", (-.87, 1.45, 6.17), (0, 180, 0), name="near stud", size=[.5, .7])
r.spot("art", (.90, 1.75, 8.16), (0, 180, 0), name="far stud", size=[.5, .7])
r.save()
