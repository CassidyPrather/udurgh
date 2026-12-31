"""Staff only, for Cassidy: the corridor behind the shops of a mall, and the room at the end of it where the boards are.

No door leads here. People come out of the goods lift, which shuts behind them; the button beside it is the way back. The boards are
blank: Unity writes on them, at the spots called "dev". Sizes are from makers' sheets: block 40 by 20 cm with its joint, floor tiles of
a foot, ceiling tiles of two, a rack for 25 time cards 79 cm high, a clock 34 by 24. make_textures.py in DevRoom/ draws the pictures."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import flora
import furniture
from kit import BVHTree, Matrix, Part, Room, Vector, noise, place, rgb, rotation, through

r = Room("DevRoom", seed=11, finest=.014, tidy=True)
r.rig["doorless"] = True
rng = r.random
TAU, UP = math.tau, (0, 1, 0)

# -- what it is made of ----------------------------------------------------------------------------------------------------------
r.mat("block", "#ffffff", tex="block", gloss=.46, relief=.9)
r.mat("vct", "#ffffff", tex="vct", tile=2.44, gloss=.50, relief=.6)
r.mat("slab", "#ffffff", tex="plaster", tile=2.6, gloss=.30, relief=.6)
r.mat("ceiltile", "#ffffff", tex="ceiltile", tile=.61, gloss=.06, relief=.8)
r.mat("galv", "#ffffff", tex="galv", tile=.6, metal=.55, gloss=.42)
r.mat("tinwork", "#ffffff", tex="tinwork", tile=1.0, gloss=.40, relief=.6)
r.mat("carton", "#ffffff", tex="carton", tile=.5, gloss=.08)
r.mat("quilted", "#ffffff", tex="quilt", tile=.46, gloss=.05, wrap=.4, relief=1)
r.mat("bottle", "#4f93bd", shader="Glass", alpha=.62, gloss=.93)
r.mat("prints", "#ffffff", tex="prints_x", gloss=.16, relief=False)
r.mat("matte", "#ffffff", gloss=.16)
r.mat("tube", "#fffaf2", glow="#fff6e8", power=1.0, gloss=.4)
r.mat("tube_nook", "#fffaf2", glow="#fff7ec", power=1.0, gloss=.4)
r.mat("jar_light", "#fff0d6", glow="#ffd79a", power=1.0, gloss=.4)
r.mat("pilot", "#ffffff", glow="#ffffff", power=.95, gloss=.5)
r.mat("dark_screen", "#0b0d0e", gloss=.10)
r.mat("board_white", "#ebebe5", gloss=.16)
r.mat("cork", "#b98a58", tex="sand", tile=.55, gloss=.04)
r.mat("sheet_paper", "#f4f1e6", gloss=.05)
flora.foliage(r, "plastic_leaves", sway=.02)

CREAM, GREY, BEIGE, TEAL, OCHRE, RED = "#e6dcc4", "#9aa09c", "#cdc3a9", "#3f6f66", "#c98f3c", "#a63a2c"
INK, RUBBER, YELLOW, BLUE, STEELISH = "#1d1f20", "#26282a", "#e6b11e", "#2b4f6e", "#c9cdd0"

# -- frames ------------------------------------------------------------------------------------------------------------------------
clamp = lambda x, a=0, b=1: max(a, min(b, x))
n3 = lambda q, k=1.0, o=0.0: noise.noise(Vector((q[0] * k + o, q[1] * k + o * .7, q[2] * k - o)))
_take = Part._take


def take_(self, source, mat, xf, *a, **kw):
    m = getattr(self, "m", None)
    return _take(self, source, mat, m @ xf if m is not None else xf, *a, **kw)


Part._take = take_


class into:
    """While it lasts, shapes added to the part are placed in the frame m."""
    def __init__(self, p, m):
        self.p, self.m = p, m

    def __enter__(self):
        self.was = getattr(self.p, "m", None)
        self.p.m = self.was @ self.m if self.was is not None else self.m
        return self.p

    def __exit__(self, *_):
        self.p.m = self.was


def turn_of(m):
    e = m.to_3x3().normalized()
    x = math.asin(clamp(-e[1][2], -1, 1))
    return tuple(math.degrees(a) for a in (x, math.atan2(e[0][2], e[2][2]), math.atan2(e[1][0], e[1][1])))


def on(m, at, rot=(0, 0, 0)):
    """Where and how a part of its own goes that is thought of in the frame m."""
    q = m @ place(at, rot)
    return tuple(q.translation), turn_of(q)


# The plan, going round with the room on the left hand. Wall k runs from corner k to the next.
PLAN = [(-1.50, 0), (1.62, 0), (1.42, 12.30), (3.60, 12.55), (3.95, 17.30), (-2.35, 17.75), (-2.75, 12.40), (-1.62, 12.15),
        (-1.58, 9.30), (-2.85, 9.42), (-2.78, 6.00), (-1.52, 6.10)]
LIFT, RIGHT, RETURN_R, BOARDS_R, FAR, BENCH, RETURN_L, LEFT_B, NICHE_B, NICHE, NICHE_A, LEFT = range(12)
SLAB, GRID, GRID_END = 3.55, 2.90, 5.49


def edge(k):
    return Vector(PLAN[k]), Vector(PLAN[(k + 1) % 12])


def length(k):
    a, b = edge(k)
    return (b - a).length


def yaw_of(k):
    a, b = edge(k)
    d = b - a
    return math.degrees(math.atan2(-d.y, d.x))


def W(k, s, y=0.0, out=0.0):
    """A frame on wall k, s along it: +x goes on along the wall (to the left of whoever looks at it), +y up, +z into the room."""
    a, b = edge(k)
    p = a + (b - a).normalized() * s
    return Matrix.Translation((p.x, 0, p.y)) @ rotation((0, yaw_of(k), 0)) @ Matrix.Translation((0, y, out))


def block_on(k, s, size, y, out):
    """Something for people to bump into, against a wall."""
    at, rot = on(W(k, s), (0, y, out))
    r.collider(size, at, rot)


# -- shapes that come back ---------------------------------------------------------------------------------------------------------
def bent(pts, rad=.12, n=5):
    """A line with its corners rounded, as pipe is bent."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, v = (a - b), (c - b)
        k = min(rad, u.length * .48, v.length * .48)
        p, q = b + u.normalized() * k, b + v.normalized() * k
        out += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in (i / n for i in range(n + 1))]
    return out + [pts[-1]]


def rrect(w, d, rad, n=4):
    out = []
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((sx * (w / 2 - rad) + math.cos(a) * rad, sz * (d / 2 - rad) + math.sin(a) * rad))
    return out


def tub(p, levels, thick, mat, rad=.04, n=4, floor=None, **kw):
    """An open box with round corners: levels of (width, depth, height) from the bottom up. floor: how high its inside starts."""
    ring = lambda w, d, y, k: [(x, y, z) for x, z in rrect(w, d, k, n)]
    outer = [ring(w, d, y, rad) for w, d, y in levels]
    w1, d1, y1 = levels[-1]
    inner = [ring(w1 - 2 * thick, d1 - 2 * thick, y1, max(.004, rad - thick))]
    w0, d0, y0 = levels[0]
    base = y0 + (floor or thick)
    for w, d, y in reversed(levels[1:-1]):
        if y > base + .01:
            inner.append(ring(w - 2 * thick, d - 2 * thick, y, max(.004, rad - thick)))
    inner.append(ring(w0 - 2 * thick, d0 - 2 * thick, base, max(.004, rad - thick)))
    p.loft(outer + inner, mat, soft=False, **kw)


def surround(p, w, h, wide, z0, z1, mat, soft_=.004, at=(0, 0, 0), lip=0.0, **kw):
    """A frame round an opening w by h that faces +z, from z0 to z1. lip: how much lower its inner edge is than its outer."""
    loop = [(-w / 2, h / 2, 0), (-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0)]
    prof = [(0, z0), (wide, z0), (wide, z1 - soft_), (wide - soft_, z1), (max(soft_, lip), z1), (0, z1 - max(soft_, lip))]
    p.sweep(prof, loop, mat, up=(0, 0, 1), closed=True, at=at, **kw)


def screw(p, at, rad=.004, mat="steel", rot=(90, 0, 0), **kw):
    p.lathe([(rad, -.001), (rad, rad * .35), (rad * .55, rad * .7), (0, rad * .75)], at, mat, 8, rot, caps=False, **kw)


def printed(p, k, w, h, at, rot=(0, 0, 0), box=None):
    """Cell k of the printed sheet, w by h, seen from its +z."""
    u, v = k % 4 / 4, 1 - (k // 4 + 1) / 4
    e = .002
    p.card(w, h, at, "prints", rot, uv_box=box or (u + e, v + e, u + .25 - e, v + .25 - e))


def disc(p, k, rad, at, rot=(0, 0, 0), seg=28):
    """Cell k, cut out round."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    f = b.faces.new([b.verts.new((math.cos(TAU * i / seg) * rad, math.sin(TAU * i / seg) * rad, 0)) for i in range(seg)])
    for l in f.loops:
        l[uv].uv = (k % 4 / 4 + .125 - l.vert.co.x / rad * .123, 1 - (k // 4) / 4 - .125 + l.vert.co.y / rad * .123)
    p._take(b, "prints", place(at, rot), uv="keep", smooth=False)


def wrapped(p, k, rad, h, turn, at, n=8):
    """Cell k round something upright, over so many degrees, its middle to the front."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    row = [[b.verts.new((math.sin(a) * rad, y, math.cos(a) * rad)) for y in (-h / 2, h / 2)] for a in (math.radians(turn) * (i / n - .5) for i in range(n + 1))]
    u0, v0 = k % 4 / 4 + .002, 1 - (k // 4 + 1) / 4 + .002
    for i in range(n):
        f = b.faces.new([row[i][0], row[i + 1][0], row[i + 1][1], row[i][1]])
        for l, (a, c) in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))):
            l[uv].uv = (u0 + .246 * (1 - a / n), v0 + .246 * c)
    p._take(b, "prints", place(at), uv="keep", soft_to=80)


def castor(p, x, z, rad=.035, wide=.022, top=None, yaw=0, tone=RUBBER):
    """A wheel in its fork, on the floor, up to top."""
    top = top or rad * 2.6
    with into(p, place((x, 0, z), (0, yaw, 0))):
        p.lathe([(rad * .5, -wide / 2), (rad * .92, -wide / 2), (rad, -wide * .3), (rad, wide * .3), (rad * .92, wide / 2), (rad * .5, wide / 2)], (0, rad, 0), "matte", 18, (0, 0, 90), colour=tone)
        p.cyl(rad * .3, wide + .012, (wide / 2 + .006, rad, 0), "steel", seg=10, rot=(0, 0, 90))
        for s in (-1, 1):
            p.box((.003, top - rad * .7, rad * .9), (s * (wide / 2 + .0045), (top + rad * .7) / 2, rad * .1), "steel", bevel=.001)
        p.box((wide + .02, .004, rad * 1.5), (0, top - .002, 0), "steel", bevel=.001)


def blob(p, balls, voxel, faces, mat, smooth=6, cut=None, **kw):
    """Several balls (middle, radii, turn) run into one skin, as something cast in a mould has."""
    b = bmesh.new()
    for at, radii, *turn in balls:
        q = bmesh.new()
        bmesh.ops.create_uvsphere(q, u_segments=28, v_segments=18, radius=1)
        q.transform(place(at, turn[0] if turn else (0, 0, 0), radii))
        me = bpy.data.meshes.new("q")
        q.to_mesh(me)
        q.free()
        b.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("blob")
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new("blob", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("a", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    m = ob.modifiers.new("b", "SMOOTH")
    m.factor, m.iterations = .5, smooth
    dg = bpy.context.evaluated_depsgraph_get()
    count = len(ob.evaluated_get(dg).data.polygons) * 2
    m = ob.modifiers.new("c", "DECIMATE")
    m.ratio = min(1, faces / count)
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    b = bmesh.new()
    b.from_mesh(out)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(out)
    if cut is not None:                                          # sawn off level at that height, and closed
        g = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, cut, 0), plane_no=(0, 1, 0), clear_inner=True)
        bmesh.ops.holes_fill(b, edges=[e for e in g["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    return p._take(b, mat, Matrix(), uv="box", soft_to=75, **kw)


# -- walls, floor, ceiling -----------------------------------------------------------------------------------------------------
DOOR_W, DOOR_H = .92, 2.13
LIFT_S, LIFT_W, LIFT_H = 1.40, 1.80, 2.30
DOORS = {RIGHT: (2.60, 6.85), LEFT: (1.25,)}


def wall(p, k, holes=()):
    """Painted block. Its picture is as high as the wall, wear and all; over 2.8 m four courses of it come again."""
    far, turn = length(k), k * 1.6
    xs = {0, far, *(h[0] for h in holes), *(h[1] for h in holes)}
    ys = {0, .10, .35, .8, 1.2, 1.4, 2.1, 2.8, SLAB, *(h[3] for h in holes)}
    for a, c in zip(sorted(xs), sorted(xs)[1:]):
        n = max(1, round((c - a) / .55))
        xs |= {a + (c - a) * i / n for i in range(n)}
    xs, ys = sorted(xs), sorted(ys)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            if any(x0 > h[0] - 1e-6 and x1 < h[1] + 1e-6 and y0 > h[2] - 1e-6 and y1 < h[3] + 1e-6 for h in holes):
                continue
            f = b.faces.new([b.verts.new((x, y, 0)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
            down = .8 if y0 > 2.79 else 0
            for l in f.loops:
                l[uv].uv = ((l.vert.co.x + turn) / 4.8, (l.vert.co.y - down) / 3.2)
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    b.normal_update()
    if b.faces[:][0].normal.z < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "block", W(k, 0), uv="keep", smooth=False, colour=lambda q: (lambda t: (t, t, t))(1.0 + .10 * n3(q, .8, k)))


walls = r.part("walls", lm=1)
half, high = DOOR_W / 2 + .04, DOOR_H + .04
for k in range(12):
    holes = [(s - half, s + half, 0, high) for s in DOORS.get(k, ())]
    if k == LIFT:
        holes = [(LIFT_S - LIFT_W / 2 - .10, LIFT_S + LIFT_W / 2 + .10, 0, LIFT_H + .10)]
    wall(walls, k, holes)
    at, rot = on(W(k, length(k) / 2), (0, SLAB / 2, -.15))
    r.collider((length(k) + .5, SLAB, .30), at, rot)
r.collider((9, .4, 19.4), (.6, -.2, 8.9))
r.collider((9, .3, 19.4), (.6, SLAB + .15, 8.9))


def path(z):
    """Where trolleys go, down the middle, and never quite straight."""
    return .05 + .12 * math.sin(z * .55 + .4)


def tiles_at(u, v):
    z = -.32 + v * 12.54
    c = path(z)
    xs = [-3.0, -2.6, -2.2, -1.8, -1.5, -1.25, -.98, -.72, c - .43]
    for t in (c - .25, c + .27):
        xs += [t - .034, t - .015, t + .013, t + .031] if t < c else [t - .031, t - .013, t + .015, t + .034]
        if t < c:
            xs += [c - .09, c + .10]
    xs += [c + .45, .84, 1.08, 1.32, 1.52, 1.95]
    return (xs[round(u * 24)], 0, z)


def trodden(q):
    c = path(q.z)
    t = min(abs(q.x - c + .251), abs(q.x - c - .271))
    dirt = clamp((abs(q.x - c) - .55) / .75)
    k = 1.06 - .24 * dirt * (.75 + .6 * n3(q, 1.2)) + .10 * n3(q, .6, 4)
    if t < .0165:
        k *= 1 - .42 * clamp(.45 + 1.5 * n3((q.x * .2, 0, q.z), .8, 8))
    return (k, k * (1 - .02 * dirt), k * (1 - .06 * dirt))


floor = r.part("floor")
floor.sheet(tiles_at, 24, 64, "vct", colour=trodden, uv_all=lambda c: (c.x, c.z))
floor.sheet(lambda u, v: (-3.2 + 7.6 * u, 0, 12.22 + 6.0 * v), 19, 15, "slab", colour=lambda q: tuple(c * (.92 + .28 * n3(q, .7, 2) + .1 * n3(q, 2.4)) for c in rgb("#8f958c")), uv_all=lambda c: (c.x, c.z))
floor.box((3.40, .010, .085), (-.25, .0045, 12.215), "steel", (0, -1.2, 0), bevel=.003)
for x in (-1.72, -.98, -.25, .48, 1.2):
    screw(floor, (x, .0093, 12.215 + .021 * (x + .25)), rot=(0, 0, 0))
# Keep clear: what is painted on the floor before the switchgear.
with into(floor, W(BOARDS_R, .92)):
    for size, at in (((1.70, .0032, .07), (0, .0016, 1.0)), ((.07, .0032, .93), (-.815, .0016, .50)), ((.07, .0032, .93), (.815, .0016, .50))):
        floor.box(size, at, "matte", bevel=0, colour=lambda q: tuple(c * (.86 + .3 * n3(q, 3)) for c in rgb("#d3a526")))
# A drain, where the floor of the plant room is lowest.
floor.lathe([(.105, 0), (.105, .004), (.098, .006), (.086, .006), (.084, .003), (0, .003)], (-.35, 0, 13.6), "steel", 28, caps=False)
for k in range(-3, 4):
    floor.box((2 * math.sqrt(.078 ** 2 - (k * .021) ** 2), .0015, .010), (-.35, .0036, 13.6 + k * .021), "black", bevel=0)

top = r.part("slab_over", lm=.5)
top.sheet(lambda u, v: (-3.2 + 7.6 * v, SLAB, -.4 + 18.8 * u), 26, 11, "slab", colour=lambda q: tuple(c * (.95 + .3 * n3(q, .5, 7) + .08 * n3(q, 3)) for c in rgb("#dcd8cc")), uv_all=lambda c: (c.x, c.z))
for z in (7.05, 10.45, 13.95, 16.25):
    prof = [(-.06, 0), (.06, 0), (.06, .012), (.006, .018), (.006, .182), (.06, .188), (.06, .202), (-.06, .202), (-.06, .188), (-.006, .182), (-.006, .018), (-.06, .012)]
    top.sweep(prof, [(-3.1, 3.35, z), (4.2, 3.35, z)], "paint", colour="#a8a596")


def run(p, prof, start, end, mat, y=0.0, **kw):
    """A moulding along the foot of the walls, or higher, from (wall, how far along) to another such place, going round."""
    pts, k = [W(*start).translation], start[0]
    while k != end[0] or len(pts) == 1 and end[0] == start[0] and end[1] < start[1]:
        k = (k + 1) % 12
        pts.append(W(k, 0).translation)
    pts.append(W(*end).translation)
    p.sweep(prof, [(q.x, y, q.z) for q in pts], mat, **kw)


trim = r.part("trim", lm=0)
COVE = [(-.004, 0), (.016, 0), (.0135, .004), (.0065, .014), (.0045, .030), (.0045, .098), (.003, .102), (-.004, .102)]
gap = DOOR_W / 2 + .052
for start, end in (((LIFT, LIFT_S + 1.032), (RIGHT, DOORS[RIGHT][0] - gap)), ((RIGHT, DOORS[RIGHT][0] + gap), (RIGHT, DOORS[RIGHT][1] - gap)),
                   ((RIGHT, DOORS[RIGHT][1] + gap), (LEFT, DOORS[LEFT][0] - gap)), ((LEFT, DOORS[LEFT][0] + gap), (LIFT, LIFT_S - 1.032))):
    run(trim, COVE, start, end, "matte", colour="#3a332d")
# The rail that trolleys lean on: a rubber nose in an aluminium channel.
CHANNEL = [(-.004, 0), (.014, 0), (.018, .004), (.018, .022), (.010, .026), (.010, .104), (.018, .108), (.018, .126), (.014, .130), (-.004, .130)]
NOSE = [(.008, .024), (.022, .024), (.036, .032), (.044, .046), (.047, .065), (.044, .084), (.036, .098), (.022, .106), (.008, .106)]
for k, a, b in ((RIGHT, .13, DOORS[RIGHT][0] - gap - .02), (RIGHT, DOORS[RIGHT][0] + gap + .02, DOORS[RIGHT][1] - gap - .02), (RIGHT, DOORS[RIGHT][1] + gap + .02, 12.18),
                (LEFT_B, .12, length(LEFT_B) - .12), (LEFT, .12, DOORS[LEFT][0] - gap - .02), (LEFT, DOORS[LEFT][0] + gap + .02, 2.22)):
    with into(trim, W(k, 0, .80)):
        trim.sweep(CHANNEL, [(a, 0, 0), (b, 0, 0)], "steel")
        trim.sweep(NOSE, [(a + .012, 0, 0), (b - .012, 0, 0)], "matte", colour=RUBBER)
        for x in (a + .004, b - .004):
            trim.box((.016, .138, .050), (x, .065, .022), "matte", bevel=.006, segments=2, colour=RUBBER)
# Steel on every corner that sticks out.
for k in (RIGHT + 1, RETURN_L + 1, LEFT_B + 1, NICHE_A + 1):
    a, b = W((k - 1) % 12, length((k - 1) % 12)), W(k, 0)
    c, u, v = b.translation, a.to_3x3() @ Vector((-1, 0, 0)), b.to_3x3() @ Vector((1, 0, 0))
    m, n = a.to_3x3() @ Vector((0, 0, 1)), b.to_3x3() @ Vector((0, 0, 1))
    t, w = .0035, .078
    tip = c + (m + n) / (1 + m.dot(n)) * t
    flat_ = [c + u * w - m * .001, c + u * w + m * t, tip, c + v * w + n * t, c + v * w - n * .001, c - (m + n) / (1 + m.dot(n)) * .001]
    trim.prism([(q.x, q.z) for q in flat_], 1.32, (0, .104, 0), "steel", bevel=.0012)
    for y in (.20, .76, 1.34):
        for way, out in ((u, m), (v, n)):
            q = c + way * .052 + out * t
            screw(trim, (q.x, y, q.z), .0045, rot=(90, math.degrees(math.atan2(out.x, out.z)), 0))

# -- the ceiling of the front half: tees, and tiles laid on them -----------------------------------------------------------------
P = .61
lay = r.part("lay_in", lm=.6)
bars = r.part("tees", lm=0)
for k in range(-2, 3):
    bars.box((.024, .030, GRID_END + .02), (k * P, GRID + .012, GRID_END / 2), "paint_gloss", bevel=0, colour="#e9e6db")
XS = [-1.56, -1.22, -.61, 0, .61, 1.22, 1.66]
GONE = {(2, 4), (1, 4), (3, 7), (1, 6)}
GRILLE, STAINED, AJAR = (1, 2), {(4, 3): .7, (2, 7): 1.0, (1, 1): .5}, (4, 6)
for j in range(10):
    z = j * P
    for i, (x0, x1) in enumerate(zip(XS, XS[1:])):
        if j:
            bars.box((x1 - x0 - .024, .028, .024), ((x0 + x1) / 2, GRID + .0116, z), "paint_gloss", bevel=0, colour="#e9e6db")
        if j == 9 or (i, j) in GONE or (i, j) == GRILLE:
            continue
        mid = ((x0 + x1) / 2, GRID + .0085, z + P / 2)
        own = .97 + .05 * rng.random()
        if (i, j) == AJAR:
            lay.box((P - .03, .015, P - .03), (mid[0] + .05, GRID + .125, mid[2] - .02), "ceiltile", (4, 9, 20.5), bevel=.001, colour=(own, own, own))
        elif (i, j) in STAINED:
            k, cx, cz = STAINED[(i, j)], mid[0] + rng.uniform(-.1, .1), mid[2] + rng.uniform(-.1, .1)

            def damp(q, k=k, cx=cx, cz=cz):
                d = math.hypot(q.x - cx, q.z - cz) * (1 + .35 * n3(q, 5, 3)) / (.27 * k ** .5)
                t = clamp((1.04 - d) / .10) * (.30 + .7 * clamp(1 - abs(d - .9) / .13)) + .35 * clamp(1 - abs(d - .52) / .09)
                return tuple(a + (b - a) * clamp(t * .9) for a, b in zip((own, own, own), rgb("#b98a4c")))
            lay.sheet(lambda u, v: (mid[0] + (v - .5) * (P - .022), GRID + .001, mid[2] + (u - .5) * (P - .022)), 26, 26, "ceiltile", colour=damp, uv_all=lambda c: (c.x, c.z))
            lay.box((P - .022, .013, P - .022), (mid[0], GRID + .0095, mid[2]), "ceiltile", bevel=0)
        else:
            lay.box((x1 - x0 - .022, .015, P - .022), mid, "ceiltile", bevel=0, colour=(own, own, own * .99))
bars.box((3.3, .055, .006), (.05, GRID + .0245, GRID_END + .014), "paint_gloss", bevel=0, colour="#e9e6db")
for x in (-.61, .61):
    for z in (1.2, 3.0, 5.2):
        bars.tube([(x, GRID + .02, z), (x + .02, SLAB, z + .03)], .0016, "steel", seg=4)
# Where the air comes out of it: four frames, one in the other, each a little higher.
gx, gz = (XS[1] + XS[2]) / 2, GRILLE[1] * P + P / 2
with into(bars, place((gx, GRID, gz), (90, 0, 0))):
    for k in range(5):
        w = P - .03 - k * .118
        surround(bars, w - .085, w - .085, .0425, -.030, -.004 if k else .0, "paint_gloss", .003, lip=.018 if k == 0 else .004, colour="#dedbd0")
    bars.box((P - .03, P - .03, .003), (0, 0, -.034), "black", bevel=0)
    for turn in (45, -45):
        bars.box((.66, .008, .012), (0, 0, -.0270), "paint_gloss", (0, 0, turn), bevel=0, colour="#b9b6ab")

# -- what runs over the ceiling -----------------------------------------------------------------------------------------------------
plant = r.part("ducts", lm=.6)
DX, DY = -.72, 3.145
z0, z1 = .12, 14.62
cuts = [z0, 1.7, 3.2, 4.4, 5.6, 6.8, 8.0, 9.2, 10.4 - .28, 11.4, 12.6, 13.7, z1]
for a, b in zip(cuts, cuts[1:]):
    plant.box((.60, .30, b - a - .012), (DX, DY, (a + b) / 2), "galv", bevel=.004)
for z in cuts:
    plant.box((.655, .355, .034), (DX, DY, z), "galv", bevel=.003, colour="#d9dbdb")
    if z > .5:
        zz = z + .09
        plant.box((.80, .026, .030), (DX, DY - .1915, zz), "galv", bevel=.002, colour="#c4c6c6")
        for s in (-1, 1):
            plant.tube([(DX + s * .375, DY - .225, zz), (DX + s * .375, SLAB, zz)], .005, "steel", seg=6)
            plant.cyl(.010, .008, (DX + s * .375, DY - .2125, zz), "steel", seg=6, facets=True)
# Its end, and two registers in its side for the plant room.
for m, w, h in ((place((DX, DY, z1 + .017)), .46, .20), (place((DX + .3, DY, 13.15), (0, 90, 0)), .56, .18), (place((DX + .3, DY, 8.6), (0, 90, 0)), .56, .18)):
    with into(plant, m):
        surround(plant, w, h, .028, 0, .012, "paint_gloss", .003, colour="#cfccc0")
        plant.box((w + .01, h + .01, .004), (0, 0, .0025), "black", bevel=0)
        for k in range(6):
            plant.box((w - .002, .020, .003), (0, (k - 2.5) * h / 6, .0085), "paint_gloss", (38, 0, 0), bevel=0, colour="#cfccc0")

pipes = r.part("pipes", lm=0)
PIPE = "#9c3527"
SX, SY = .42, 3.225
main = bent([(SX, SY, .06), (SX, SY, 17.38), (-2.08, SY, 17.38), (-2.08, .02, 17.42)], .10)
pipes.tube(main, .034, "paint_gloss", seg=16, colour=PIPE, _smooth=True)
collar = [(.034, -.034), (.047, -.034), (.049, -.030), (.049, -.012), (.042, -.009), (.042, .009), (.049, .012), (.049, .030), (.047, .034), (.034, .034)]
for z in (2.2, 4.9, 7.6, 11.1, 13.1, 15.6):
    pipes.lathe(collar, (SX, SY, z), "paint_gloss", 18, (90, 0, 0), caps=False, colour="#8b2e22")
    pipes.tube([(SX, SY + .02, z + .30), (SX, SLAB, z + .30)], .005, "steel", seg=6)
    pipes.lathe([(.0345, -.012), (.039, -.012), (.039, .012), (.0345, .012)], (SX, SY, z + .30), "steel", 16, (90, 0, 0), caps=False)
for x in (-.9,):
    pipes.lathe(collar, (x, SY, 17.38), "paint_gloss", 18, (0, 0, 90), caps=False, colour="#8b2e22")


for z, x, down in ((1.62, .915, True), (4.42, .915, True), (8.9, 1.02, False), (12.75, 1.55, False), (15.3, 1.55, False), (15.3, -1.35, False)):
    s = -1 if down else 1
    low = GRID + .004 if down else SY + .09
    pipes.lathe([(.0345, -.03), (.044, -.03), (.044, .03), (.0345, .03)], (SX, SY, z), "paint_gloss", 16, (90, 0, 0), caps=False, colour="#8b2e22")
    pipes.tube(bent([(SX, SY, z), (x, SY, z), (x, low, z)], .035, 4), .0165, "paint_gloss", seg=10, colour=PIPE, _smooth=True)
    with into(pipes, place((x, low, z), (0, 0, 180 if down else 0))):
        if down:
            pipes.lathe([(.018, .012), (.040, .010), (.041, .0075), (.018, .0075)][::-1], (0, -.002, 0), "steel", 18, caps=False)
        pipes.cyl(.0145, .022, (0, -.004 if not down else .006, 0), "brass_dull", seg=8)
        for q in (-1, 1):
            pipes.tube([(q * .010, .018, 0), (q * .017, .034, 0), (q * .012, .050, 0), (0, .056, 0)], .0026, "brass_dull", seg=5)
        pipes.cyl(.0032, .026, (0, .024, 0), "pilot", seg=6, colour="#7a1610")
        pipes.lathe([(.004, 0), (.019, .0016), (.019, .0034), (0, .0034)], (0, .055, 0), "brass_dull", 14)
# The riser: a valve with a wheel, a gauge, and a foot that goes into the floor.
with into(pipes, place((-2.08, 0, 17.42))):
    pipes.lathe([(.034, 0), (.082, 0), (.082, .006), (.074, .012), (.034, .013)], (0, .0004, 0), "steel", 24, caps=False)
    for y in (.30, 1.02, 1.30, 2.3):
        pipes.lathe([(.034, -.022), (.074, -.022), (.076, -.019), (.076, -.003), (.0745, 0), (.076, .003), (.076, .019), (.074, .022), (.034, .022)], (0, y, 0), "paint_gloss", 24, caps=False, colour="#8b2e22")
        for i in range(6):
            a = TAU * i / 6
            pipes.cyl(.0075, .058, (math.cos(a) * .060, y - .029, math.sin(a) * .060), "steel", seg=6, facets=True)
    pipes.lathe([(.034, 1.04), (.055, 1.07), (.062, 1.16), (.055, 1.25), (.034, 1.28)], (0, 0, 0), "paint_gloss", 20, caps=False, colour=PIPE)
    with into(pipes, place((0, 1.16, 0), (0, 155, 0))):
        pipes.lathe([(.040, .045), (.040, .085), (.052, .088), (.052, .100), (.024, .104), (.016, .150)], (0, 0, 0), "paint_gloss", 16, (90, 0, 0), colour=PIPE)
        pipes.cyl(.007, .12, (0, 0, .145), "steel", seg=10, rot=(90, 0, 0))
        ring = [(math.cos(TAU * i / 24) * .085, math.sin(TAU * i / 24) * .085, .232) for i in range(25)]
        ring[-1] = ring[0]
        pipes.tube(ring, .0085, "paint_gloss", seg=8, _smooth=True, colour="#b23a28")
        pipes.cyl(.018, .022, (0, 0, .220), "paint_gloss", seg=12, rot=(90, 0, 0), colour="#b23a28")
        for i in range(5):
            a = TAU * i / 5
            pipes.tube([(0, 0, .231), (math.cos(a) * .082, math.sin(a) * .082, .232)], .006, "paint_gloss", seg=6, colour="#b23a28")
    with into(pipes, place((0, 1.72, 0), (0, 165, 0))):
        pipes.tube(bent([(0, 0, .03), (0, 0, .075), (0, .04, .075)], .02), .007, "brass_dull", seg=8)
        pipes.lathe([(.0, .058), (.045, .058), (.048, .062), (.048, .088), (.045, .092), (.0415, .092), (.0415, .088)], (0, .085, 0), "steel", 24, (90, 0, 0), caps=False)
        disc(pipes, 14, .0425, (0, .085, .0885))
        pipes.box((.0025, .040, .0015), (-.010, .096, .0895), "matte", (0, 0, 35), bevel=0, colour=INK)

# Conduit, in a row on struts, then down to the switchgear.
wall_x = lambda z: 3.60 + .35 * (z - 12.55) / 4.75
for k, (zt, rad) in enumerate(((14.05, .0135), (13.97, .0135), (13.28, .0175), (12.98, .0135))):
    x, y = .86 + k * .062, 3.262
    dn = 1.944 if zt > 13.5 else 1.900
    pipes.tube(bent([(x, y, .06), (x, y, zt), (wall_x(zt) - .058, y, zt), (wall_x(zt) - .058, dn, zt)], .13, 6), rad, "steel", seg=9, _smooth=True, colour="#c2c6c7")
    pipes.lathe([(rad, 0), (rad + .009, 0), (rad + .009, .012), (rad + .003, .014), (rad + .003, .030), (rad, .030)], (wall_x(zt) - .058, dn, zt), "steel", 12, caps=False)
    for z in (4.0, 8.2, 12.0):
        pipes.lathe([(rad, -.026), (rad + .0045, -.026), (rad + .0045, .026), (rad, .026)], (x, y, z + k * .06), "steel", 12, (90, 0, 0), caps=False)
for z in (2.6, 5.0, 7.4, 9.8, 12.2):
    pipes.box((.33, .030, .032), (.953, 3.229, z), "galv", bevel=.002)
    for s in (-1, 1):
        pipes.tube([(.953 + s * .148, 3.205, z), (.953 + s * .148, SLAB, z)], .0045, "steel", seg=6)

# A tray of cables: a ladder that lies down.
tray = r.part("cable_tray", lm=0)
TY, TW = 3.03, .24


def ladder(m, far):
    with into(tray, m):
        for s in (-1, 1):
            tray.sweep([(-.012, 0), (.003, 0), (.003, .064), (-.012, .064), (-.012, .061), (0, .061), (0, .003), (-.012, .003)], [(s * TW / 2, 0, 0), (s * TW / 2, 0, far)][::s], "galv")
        for k in range(int(far / .29) + 1):
            tray.box((TW + .003, .012, .024), (0, .010, min(far - .02, .02 + k * .29)), "galv", bevel=0)


ladder(place((1.255, TY, 4.95)), 8.86)
ladder(place((1.375, TY + .001, 13.69), (0, 90, 0)), 2.19)
for z in (6.2, 8.4, 10.6, 12.8):
    tray.box((.36, .026, .030), (1.255, TY - .0135, z), "galv", bevel=.002)
    for s in (-1, 1):
        tray.tube([(1.255 + s * .158, TY - .04, z), (1.255 + s * .158, SLAB, z)], .0045, "steel", seg=6)
for x in (2.1, 3.2):
    tray.box((.030, .026, .36), (x, TY - .0125, 13.69), "galv", bevel=.002)
    for s in (-1, 1):
        tray.tube([(x, TY - .04, 13.69 + s * .158), (x, SLAB, 13.69 + s * .158)], .0045, "steel", seg=6)
for k, (c, rad) in enumerate((("#2f5c86", .0075), ("#2f5c86", .0075), ("#7b8084", .0095), ("#1e2022", .012), ("#b9632b", .006), ("#2f5c86", .0075), ("#c9c4b4", .0065), ("#1e2022", .0085))):
    off = -.088 + k * .025
    pts = [(1.255 + off + .010 * math.sin(z * 1.7 + k * 2), TY + .017 + rad, z) for z in (4.7, 5.8, 6.9, 8.0, 9.1, 10.2, 11.3, 12.4, 13.2)]
    zt = 13.69 - off
    turned_ = bent([pts[-1], (1.255 + off, TY + .017 + rad, zt), (1.7, TY + .017 + rad, zt)], .10, 4)
    pts += turned_[1:]
    pts += [(x, TY + .017 + rad, zt + .008 * math.sin(x * 3 + k)) for x in (2.3, 2.9)]
    zw = 13.52 - (k - 3.5) * .022
    up_ = TY + .017 + rad
    if k < 5:                                                    # to the cabinet, side by side down the wall
        zd = 13.16 - (k - 2) * .024
        end = bent([(3.30, up_, zt), (wall_x(zw) - .034 - rad, up_ - .002 * k, zw), (wall_x(zw) - .030 - rad, 2.60, zw), (wall_x(zd) - .030 - rad, 2.22, zd), (wall_x(zd) - .030 - rad, 1.896, zd)], .10, 4)
    else:                                                        # along it, and down behind the television
        yh = 2.36 + (k - 6) * .026
        end = bent([(3.30, up_, zt), (wall_x(13.9) - .034 - rad, up_, 13.80 + (k - 5) * .03), (wall_x(13.9) - .028 - rad, yh, 13.86 + (k - 5) * .03), (wall_x(15.1) - .028 - rad, yh, 15.12 - (k - 6) * .03), (wall_x(15.1) - .028 - rad, 1.0, 15.12 - (k - 6) * .03)], .09, 4)
    pts, _ = through(pts, 0, 3)
    pts = list(pts) + end
    tray.tube(pts, rad, "matte", seg=6, _smooth=True, colour=c)

for z in (14.25, 14.80):
    tray.box((.014, .100, .020), (wall_x(z) - .0465, 2.36, z), "steel", (0, 4.2, 0), bevel=.002)
for x, z, w_ in ((3.60, 13.16, .135),):
    tray.box((.014, .020, .160), (wall_x(z) - .0485, 2.06, z), "steel", (0, 4.2, 0), bevel=.002)

# -- light --------------------------------------------------------------------------------------------------------------------------
fit = r.part("battens", lm=0)
tubes = r.part("corridor_tubes", loose=True, lm=0)
nook_tubes = r.part("nook_tubes", loose=True, lm=0)


def batten(m, lit, mat, hood=False, cage=False, hang=0.0):
    """Four feet of fluorescent light, two tubes: along z, its back at y 0. hang: how far up its wires go."""
    with into(fit, m):
        fit.sweep([(-.062, 0), (-.062, -.030), (-.030, -.056), (.030, -.056), (.062, -.030), (.062, 0)][::-1], [(0, 0, -.62), (0, 0, .62)], "paint_gloss", colour="#e8e5da")
        for s in (-1, 1):
            for e in (-1, 1):
                fit.box((.030, .056, .020), (s * .047, -.066, e * .606), "paint_gloss", bevel=.004, segments=2, colour="#dcd8cb")
                fit.cyl(.0192, .016, (s * .047, -.076, e * .592 - .008), "steel", seg=14, rot=(90, 0, 0))
        if hood:
            for s in (-1, 1):
                fit.mesh([(s * .062, -.004, -.625), (s * .062, -.004, .625), (s * .165, -.070, .625), (s * .165, -.070, -.625), (s * .062, -.0015, -.625), (s * .062, -.0015, .625), (s * .167, -.069, .625), (s * .167, -.069, -.625)],
                         [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "paint_gloss", colour="#efece2")
        if cage:
            hoop = [(-.105, .000), (-.108, -.060), (-.080, -.112), (0, -.128), (.080, -.112), (.108, -.060), (.105, .000)]
            for k in range(9):
                fit.tube([(x, y, -.60 + k * .15) for x, y in hoop], .0026, "steel", seg=5)
            for x, y in hoop[1:-1]:
                fit.tube([(x, y - .003, -.606), (x, y - .003, .606)], .0026, "steel", seg=5)
            for s in (-1, 1):
                fit.box((.050, .004, 1.225), (s * .082, .0005, 0), "steel", bevel=0)
        if hang:
            for e in (-1, 1):
                fit.tube([(0, -.004, e * .5), (0, .05, e * .5)], .009, "steel", seg=8)
                fit.tube([(0, .05, e * .5), (0, hang, e * .5)], .0024, "steel", seg=5)
                fit.lathe([(.030, 0), (.030, -.010), (.010, -.016)][::-1], (0, hang, e * .5), "steel", 14)
    with into(lit, m):
        for s in (-1, 1):
            lit.cyl(.019, 1.168, (s * .047, -.076, -.584), mat, seg=14, rot=(90, 0, 0), caps=False)


NEUTRAL = "#fff8ee"
for x, y, z in ((0, GRID - .0035, 1.75), (0, GRID - .0035, 4.27)):
    batten(place((x, y, z)), tubes, "tube")
    r.light((x, y - .13, z), NEUTRAL, 5.2, 7, kind="area", rot=(90, 0, 0), size=(.16, 1.2))
    r.light((x, y - .45, z), NEUTRAL, 1.0, 5, bulb=.25)
for x, y, z, yaw, cage in ((.03, 2.76, 7.75, 2, False), (.0, 2.76, 10.75, -3, True)):
    batten(place((x, y, z), (0, yaw, 0)), tubes, "tube", hood=not cage, cage=cage, hang=SLAB - y)
    r.light((x, y - .13, z), NEUTRAL, 5.2, 7, kind="area", rot=(90, 0, 0), size=(.16, 1.2))
    r.light((x, y - .30, z), NEUTRAL, 1.3, 6, bulb=.25)
yf = yaw_of(FAR)
NOOK = [(.02, 2.74, 16.22, yf + 90), (2.30, 2.76, 15.0, 4), (-1.05, 2.76, 14.5, -5)]
for x, y, z, yaw in NOOK:
    batten(place((x, y, z), (0, yaw, 0)), nook_tubes, "tube_nook", hood=True, hang=SLAB - y)
    dim = .62 if z > 16 else 1.0                                 # near enough to the board to glare on it
    r.light((x, y - .13, z), NEUTRAL, 5.6 * dim, 8, kind="area", rot=(90, yaw, 0), size=(.16, 1.2))
    r.light((x, y - .30, z), NEUTRAL, 1.3 * dim, 6, bulb=.25)

# -- the lift -----------------------------------------------------------------------------------------------------------------------
L = W(LIFT, LIFT_S)
lf = r.part("lift_frame", lm=.6)
with into(lf, L):
    w, h = LIFT_W / 2, LIFT_H
    prof = [(0, -.22), (.13, -.22), (.13, .024), (.126, .028), (.006, .028), (0, .022)]
    lf.sweep(prof, [(w, 0, 0), (w, h, 0), (-w, h, 0), (-w, 0, 0)], "tinwork", up=(0, 0, 1), colour="#7f8b8b")
    lf.box((LIFT_W + .1, LIFT_H + .1, .02), (0, h / 2, -.19), "black", bevel=0)
    # The sill, with grooves that the doors' guides run in.
    lf.box((LIFT_W - .002, .014, .27), (0, .006, -.075), "steel", bevel=.003, colour="#b4b6b4")
    for z in (-.135, -.075, -.045, -.015, .015):
        lf.box((LIFT_W - .02, .004, .008), (0, .0136, z), "black", bevel=0)
    # Which floor it is at: five lamps and the one that is lit.
    lf.box((.46, .078, .010), (0, h + .066, .032), "steel", bevel=.003)
    for k in range(5):
        lf.lathe([(.017, 0), (.020, .001), (.020, .005), (.016, .007)][::1], (-.16 + k * .08, h + .066, .036), "brass_dull", 18, (90, 0, 0), caps=False)
        lf.lathe([(.0165, .003), (.012, .0065), (0, .008)], (-.16 + k * .08, h + .066, .036), "pilot" if k == 1 else "paint_gloss", 16, (90, 0, 0), caps=False, colour="#ffab3d" if k == 1 else "#7a5c33")
    for s in (-1, 1):
        screw(lf, (s * .215, h + .066, .037))
doors = r.part("lift_doors", lm=.8, touch=dict(sounds=["metal_0", "hollow_0", "hollow_1"], volume=.5, size=[1.8, 2.2, .2], at_local=[LIFT_S - 1.5, 1.15, -.05]))
SHEET = lambda q: tuple(c * (.90 + .16 * n3(q, 1.6) - .10 * clamp(1 - abs(q.y - .62) / .4)) for c in rgb("#a9b0b0"))
with into(doors, L):
    for y0, y1 in ((.018, 1.142), (1.172, LIFT_H - .002)):
        mid, tall = (y0 + y1) / 2, y1 - y0
        doors.box((LIFT_W - .008, tall, .030), (0, mid, -.085), "tinwork", bevel=.002, colour=SHEET)
        for y in (y0 + .045, y1 - .045):
            doors.box((LIFT_W - .012, .086, .024), (0, y, -.060), "tinwork", bevel=.006, colour=SHEET)
        for x in (-LIFT_W / 2 + .052, -.30, .30, LIFT_W / 2 - .052):
            doors.box((.074, tall - .182, .020), (x, mid, -.0615), "tinwork", bevel=.006, colour=SHEET)
    doors.box((LIFT_W - .010, .027, .060), (0, 1.157, -.070), "matte", bevel=.008, segments=2, colour=RUBBER)
    # A window with wire in it, too high to see in by. It is dark: the lift is somewhere else.
    surround(doors, .16, .26, .030, -.070, -.044, "steel", .004, at=(0, 1.70, 0), lip=.008)
    doors.box((.165, .265, .006), (0, 1.70, -.064), "dark_screen", bevel=0)
    for y in (.063, 2.253):
        doors.tube(bent([(-.10, y, -.052), (-.10, y, -.022), (.10, y, -.022), (.10, y, -.052)], .014, 3), .0065, "steel", seg=8)
    # The strap to pull it down by.
    line, _ = through([(0, 1.236, -.047), (0, 1.20, -.030), (0, 1.09, -.024), (0, .97, -.021), (0, .955, -.030), (0, .97, -.040), (0, 1.05, -.043)], 0, 4)
    doors.sweep([(-.0013, -.021), (.0013, -.021), (.0013, .021), (-.0013, .021)], line, "matte", up=(1, 0, 0), smooth_path=True, colour="#b5602b")
    doors.box((.062, .030, .008), (0, 1.236, -.0445), "steel", bevel=.002)
    for s in (-1, 1):
        screw(doors, (s * .024, 1.236, -.0405))

# The call plate and its button. What the button does is Unity's to say.
cp = r.part("call_plate", *on(L, (1.34, 1.10, 0)), lm=0)
cp.box((.125, .270, .010), (0, 0, .004), "steel", bevel=.004, segments=2)
for x in (-.048, .048):
    for y in (-.120, .120):
        screw(cp, (x, y, .009))
cp.lathe([(.0445, 0), (.0445, .005), (.042, .008), (.0375, .008), (.0365, .004), (.0365, 0)], (0, -.030, .008), "brass_dull", 30, (90, 0, 0), caps=False)
cp.lathe([(.011, 0), (.011, .003), (.008, .005), (0, .0055)], (0, .075, .0085), "pilot", 16, (90, 0, 0), caps=False, colour="#ffab3d")
lb = r.part("lift_button", *on(L, (1.34, 1.07, .010)), turned=True, loose=True, lm=0)
lb.lathe([(.0345, -.004), (.0345, .010), (.0325, .0135), (.027, .0150), (.012, .0142), (0, .0138)], (0, 0, 0), "paint_gloss", 30, (90, 0, 0), caps=False, colour="#e9e2cc")
lb.plate([(-.011, -.0075), (.011, -.0075), (0, .0115)][::1], .0016, (0, 0, .0136), "paint_gloss", colour="#2e6b58")

# The certificate that every lift has, in its frame.
cf = r.part("certificate", *on(L, (1.34, 1.58, 0)), lm=.5)
surround(cf, .30, .22, .022, 0, .020, "walnut", .004, lip=.006)
cf.box((.304, .224, .009), (0, 0, .0055), "sheet_paper", bevel=0)
at, rot = on(L, (1.34, 1.58, .010))
r.spot("dev", at, rot, name="stamp", size=[.30, .22])

# The only word in the place.
ex = r.part("exit_sign", *on(L, (0, 2.655, 0)), lm=0)
ex.box((.340, .200, .070), (0, 0, .036), "paint_gloss", bevel=.008, segments=2, colour="#e6e2d6")
ex.box((.310, .170, .003), (0, 0, .0712), "paint_gloss", bevel=0, colour="#f2efe6")
ex.text("EXIT", .150, (0, 0, .0732), "pilot", depth=.004, colour="#ff2b1a")
ex.tube([(0, .099, .036), (0, GRID - 2.655 + .02, .036)], .011, "steel", seg=10)

# -- doors to the backs of shops -----------------------------------------------------------------------------------------------------
frames = r.part("door_frames", lm=.5)


def service(k, s, name, tone, side, sounds):
    """A steel door, shut. side: 1 if its hinges are on the left of whoever looks at it."""
    m = W(k, s)
    with into(frames, m):
        w, h = DOOR_W / 2, DOOR_H
        frames.sweep([(0, -.115), (.050, -.115), (.050, .014), (.046, .018), (.004, .018), (0, .014)], [(w, 0, 0), (w, h, 0), (-w, h, 0), (-w, 0, 0)], "tinwork", up=(0, 0, 1), colour="#6f7672")
        frames.box((DOOR_W + .04, DOOR_H + .04, .010), (0, h / 2, -.088), "black", bevel=0)
        frames.box((DOOR_W - .002, .009, .10), (0, .004, -.040), "steel", bevel=.003)
        # A bell for whoever brings things.
        frames.box((.050, .082, .022), (-side * .60, 1.27, .010), "paint_gloss", bevel=.005, segments=2, colour="#d8d2c0")
        frames.lathe([(.013, 0), (.013, .003), (.010, .006), (0, .0065)], (-side * .60, 1.285, .0205), "paint_gloss", 16, (90, 0, 0), caps=False, colour="#8b2e22")
    at, rot = on(m, (0, 0, 0))
    d = r.part(name, at, rot, turned=True, lm=.7, touch=dict(sounds=sounds, volume=.5, size=[DOOR_W, DOOR_H, .12], at_local=[0, DOOR_H / 2, -.01]))
    base_ = rgb(tone)
    yy = lambda q: tuple(c * (.92 + .16 * n3(q, 1.3, s)) for c in base_)
    d.box((DOOR_W - .007, DOOR_H - .016, .044), (0, DOOR_H / 2 + .004, -.034), "tinwork", bevel=.0025, colour=yy)
    d.box((DOOR_W - .06, .255, .003), (0, .150, -.0108), "steel", bevel=.001, colour="#b9bbb8")
    for x in (-.40, 0, .40):
        for y in (.045, .255):
            screw(d, (x, y, -.0095), .0035)
    x = -side * (DOOR_W / 2 - .070)
    d.lathe([(.027, 0), (.027, .006), (.023, .010), (.011, .011), (.0105, .046), (0, .046)], (x, 1.02, -.012), "steel", 22, (90, 0, 0), caps=False)
    d.tube(bent([(x, 1.02, .020), (x, 1.02, .038), (x + side * .118, 1.016, .038), (x + side * .120, 1.016, .016)], .016, 4), .0088, "steel", seg=10, _smooth=True, ends="round")
    d.lathe([(.024, 0), (.024, .008), (.021, .012), (.0, .012)], (x, 1.20, -.012), "steel", 20, (90, 0, 0), caps=False)
    d.box((.003, .012, .002), (x, 1.20, .0005), "black", bevel=0)
    d.lathe([(.010, 0), (.010, .003), (.005, .004), (.004, .001), (0, .001)], (0, 1.52, -.012), "steel", 14, (90, 0, 0), caps=False)
    for y in (.24, 1.05, 1.88):
        for j in range(3):
            d.cyl(.0085, .034, (side * (DOOR_W / 2 - .0005), y + j * .0352, .010), "steel", seg=10, bevel=.001)
    # A closer: its case on the door, its arm on the frame.
    d.box((.225, .058, .046), (side * .235, DOOR_H - .075, .010), "paint_gloss", bevel=.006, segments=2, colour="#8c8574")
    e_ = (side * .055, DOOR_H - .036, .135)
    d.cyl(.011, .016, (side * .270, DOOR_H - .048, .012), "steel", seg=12)
    d.tube([(side * .270, DOOR_H - .036, .012), e_], .0055, "steel", seg=8, ends="round")
    d.tube([e_, (side * .100, DOOR_H + .026, .026)], .0050, "steel", seg=8, ends="round")
    d.cyl(.009, .014, (e_[0], e_[1] - .007, e_[2]), "steel", seg=12)
    d.box((.070, .030, .012), (side * .100, DOOR_H + .026, .0225), "steel", bevel=.003)
    return d


service(RIGHT, DOORS[RIGHT][0], "shop_door_a", "#8a948e", 1, ["metal_0", "hollow_0"])
service(RIGHT, DOORS[RIGHT][1], "shop_door_b", "#8a948e", -1, ["metal_1", "hollow_1"])
service(LEFT, DOORS[LEFT][0], "shop_door_c", "#a85b3e", 1, ["metal_0", "hollow_1"])

# -- along the corridor ------------------------------------------------------------------------------------------------------------
# A mover's blanket on hooks by the lift, for whatever must not be scratched.
bl = W(LEFT, 5.28)
hk = r.part("blanket_rail", *on(bl, (0, 2.03, 0)), lm=0)
hk.box((1.28, .062, .018), (0, 0, .009), "oak", bevel=.004)
for k in range(5):
    x = -.52 + k * .26
    hk.tube(bent([(x, .012, .016), (x, .012, .050), (x, -.012, .062), (x, .010, .078)], .014, 3), .0042, "steel", seg=7, ends="round")
    hk.box((.020, .044, .004), (x, .006, .019), "steel", bevel=.001)


def quilt(u, v):
    x, y = (v - .5) * 1.16, 2.025 - u * 1.50
    hang = abs(math.sin((x + .52) / .26 * math.pi))                      # it sags between its hooks
    fold = math.sin(x * 13 + .8) * .5 + math.sin(x * 7.3) * .5
    return (x * (1 - .015 * u) + .010 * u * math.sin(y * 4), y - .034 * hang * (1 - u) ** 2 - .012 * u * math.sin(x * 5), .046 + (.012 + .024 * u) * (1 + fold) - .010 * (1 - u) + .004 * math.sin(y * 9 + x * 3))


bk = r.part("blanket", lm=0, smooth_angle=80, touch=dict(sounds=["cloth_0", "cloth_2"], volume=.4, size=[.3, 1.5, 1.2], at_local=[-1.43, 1.25, .82]))
with into(bk, bl):
    bk.sheet(lambda u, v: quilt(1 - u, v), 24, 30, "quilted", thick=.009, soft_to=80, colour="#5f8fb8", uv_all=lambda c: (c.z, c.y))
    hem = [quilt(0, i / 30) for i in range(31)] + [quilt(i / 24, 1) for i in range(1, 25)] + [quilt(1, 1 - i / 30) for i in range(1, 31)] + [quilt(1 - i / 24, 0) for i in range(1, 25)]
    bk.tube([(x, y, z - .0045) for x, y, z in hem], .0085, "soft", seg=6, _smooth=True, colour="#c9a66a")
    for k in range(5):
        q = quilt(.022, .5 + (-.52 + k * .26) / 1.16)
        bk.lathe([(.008, 0), (.015, .001), (.015, .003), (.008, .004)], (q[0], q[1], q[2] - .0005), "brass_dull", 14, (90, 0, 0), caps=False)

# The mop sink: a basin on the floor, tin on the wall behind it, and a tap with a bucket hook.
sk = W(LEFT, 3.93)
ms = r.part("mop_sink", *on(sk, (0, 0, .016)), lm=.6)
with into(ms, place((0, 0, .315))):
    tub(ms, [(.60, .60, 0), (.62, .62, .26), (.63, .63, .285)], .045, "terrazzo", .035, 4, floor=.09)
    ms.lathe([(.045, .0905), (.045, .0935), (.036, .095), (.034, .092), (0, .092)], (0, 0, 0), "steel", 20, caps=False)
ms.box((.66, .80, .003), (0, .69, -.013), "steel", bevel=.001, colour="#c3c6c5")
for x in (-.31, 0, .31):
    for y in (.32, 1.06):
        screw(ms, (x, y, -.0115))
tap = r.part("mop_tap", *on(sk, (0, .92, .004)), turned=True, lm=0, touch=dict(sounds=["tap_turns", "drip_0", "drip_1"], volume=.5, radius=.16, at_local=[0, 0, .08], burst="drops", count=5, burstcolour="#cfe6ee"))
for s in (-1, 1):
    tap.lathe([(.030, 0), (.030, .004), (.018, .010), (.013, .012), (.013, .050)], (s * .10, 0, 0), "brass_dull", 18, (90, 0, 0))
    tap.lathe([(.016, -.030), (.018, -.024), (.018, .024), (.012, .032), (.008, .050)], (s * .10, 0, .052), "brass_dull", 16)
    for i in range(4):
        a = TAU * (i + .3 * s) / 4
        tap.tube([(s * .10, .056, .052), (s * .10 + math.cos(a) * .030, .057, .052 + math.sin(a) * .030)], [.006, .0075], "paint_gloss", seg=8, ends="round", colour="#a63a2c" if s > 0 else "#2b4f6e")
tap.tube([(-.10, 0, .052), (.10, 0, .052)], .0125, "brass_dull", seg=14)
tap.tube(bent([(0, 0, .052), (0, .035, .060), (0, .040, .215), (0, -.050, .235)], .035), [.0125] * 14, "brass_dull", seg=14, _smooth=True)
tap.lathe([(.0125, 0), (.0165, .002), (.0165, .020), (.0125, .022)][::-1][::-1], (0, -.066, .2375), "brass_dull", 14)

# What hangs by it: a board with grips, a broom, a dustpan.
rk = W(LEFT, 2.72)
br = r.part("broom_rail", *on(rk, (0, 1.62, 0)), lm=0)
br.box((.86, .070, .016), (0, 0, .008), "galv", bevel=.003)
for x in (-.32, -.10, .12, .33):
    br.box((.052, .050, .012), (x, 0, .021), "matte", bevel=.003, colour=INK)
    for s in (-1, 1):
        br.lathe([(.007, -.017), (.012, -.016), (.0125, 0), (.012, .016), (.007, .017)], (x + s * .0265, -.004, .042), "matte", 14, caps=False, colour=RUBBER)
        br.box((.010, .006, .034), (x + s * .024, .016, .032), "steel", bevel=.001)
bm_ = r.part("broom", *on(rk, (-.10, 1.62, .046)), loose=True, turned=True, lm=0, grab=dict(name="Broom", mass=.7, sounds=["wood_0", "wood_2"], home_after=90, tags_out=["Brush"], tip=[0, -1.36, 0], radius=.14))
bm_.tube([(0, .06, 0), (0, -1.24, 0)], .0118, "paint_gloss", seg=12, ends="round", colour="#b8432f")
bm_.box((.30, .052, .056), (0, -1.255, 0), "oak", bevel=.010, segments=2)
for i in range(22):
    for j in range(4):
        x, z = -.137 + i * .013, -.018 + j * .012
        bm_.box((.0105, .098, .010), (x * 1.06, -1.327, z * 1.25), "matte", (z * -260, 0, x * 60), bevel=0, taper=1.0, colour=("#d7b569", "#c9a452", "#e0c07a")[(i * 3 + j) % 3])
dp = r.part("dustpan", *on(rk, (.23, 1.62, .034)), loose=True, turned=True, lm=0, grab=dict(name="Dustpan", mass=.4, sounds=["metal_2", "metal_3"], home_after=90))
dp.tube([(0, .02, .004), (0, -.62, .004)], .0095, "steel", seg=10, ends="round")
dp.tube([(-.06, .03, .004), (.06, .03, .004)], .011, "matte", seg=10, ends="round", colour=INK)
dp.box((.280, .240, .003), (0, -.742, -.010), "paint_gloss", bevel=0, colour="#3f6f66")
dp.box((.280, .003, .082), (0, -.6225, .0295), "paint_gloss", bevel=0, colour="#3f6f66")
for x in (-.1385, .1415):
    dp.plate([(-.0100, -.624), (.0700, -.624), (-.0100, -.862)], .003, (x, 0, 0), "paint_gloss", (0, -90, 0), colour="#356058")

# The bucket: yellow, on castors, with its wringer and the mop in it.
BX, BZ, BYAW = -.98, 3.02, 74
bu = r.part("mop_bucket", (BX, 0, BZ), (0, BYAW, 0), loose=True, lm=0, touch=dict(sounds=["hollow_0", "splash_0"], volume=.4))
tub(bu, [(.36, .25, .075), (.375, .262, .09), (.435, .315, .37), (.450, .330, .376), (.450, .330, .392)], .006, "paint_gloss", .050, 5, colour=YELLOW)
for sx in (-1, 1):
    for sz in (-1, 1):
        castor(bu, sx * .150, sz * .092, .028, .018, .078, yaw=30 * sx * sz)
bu.prism(rrect(.382, .266, .045, 5), .003, (0, .215, 0), "dark_screen")
bu.tube(bent([(-.2235, .345, 0), (-.262, .40, 0), (-.262, .52, 0)][::-1], .02), .006, "steel", seg=8)
wr = [(.215, .275, .235), (.215, .275, .37), (.235, .300, .395), (.235, .300, .44)]
with into(bu, place((.095, 0, 0))):
    ring = lambda w, d, y, k: [(x, y, z) for x, z in rrect(w, d, k, 4)]
    bu.loft([ring(.150, .235, .250, .02), ring(.205, .292, .391, .02), ring(.230, .346, .3925, .02), ring(.230, .346, .446, .02), ring(.205, .300, .450, .02), ring(.185, .270, .40, .02), ring(.140, .225, .262, .02)], "paint_gloss", soft=False, colour="#d79d12")
    bu.box((.012, .13, .262), (-.060, .352, 0), "paint_gloss", (0, 0, 18), bevel=.004, colour="#c48d0e")
    for s in (-1, 1):
        bu.cyl(.017, .018, (.02, .430, s * .155 - .009), "steel", seg=14, rot=(90, 0, 0))
    bu.tube(bent([(.02, .430, .170), (.055, .60, .185), (.14, .82, .185)], .05), .009, "steel", seg=10)
    bu.tube([(.115, .755, .185), (.150, .846, .185)], .0145, "matte", seg=12, ends="round", colour=INK)
MOP = W(LEFT, 2.98)
mp_foot = place((BX, 0, BZ), (0, BYAW, 0)) @ Vector((-.085, .20, .01))
mp_head = MOP @ Vector((.02, 1.47, .060))
way = (mp_head - mp_foot).normalized()
x_ = way.cross(Vector((0, 0, 1))).normalized()
mm = Matrix((x_, way, x_.cross(way))).transposed().to_4x4()
mm = Matrix.Translation(mp_foot) @ mm
mo = r.part("mop", *on(mm, (0, .20, 0)), loose=True, turned=True, lm=0, grab=dict(name="Mop", mass=.8, sounds=["splash_0", "wood_1"], home_after=90, tags_out=["Water", "Wet", "Brush"], tip=[0, -.14, 0], radius=.12))
long_ = (mp_head - mp_foot).length - .20
mo.tube([(0, -.02, 0), (0, long_, 0)], .0118, "oak", seg=12, ends="round")
mo.box((.110, .036, .030), (0, .0, 0), "paint_gloss", bevel=.007, segments=2, colour="#2b4f6e")
for i in range(26):
    a, k = TAU * i / 26, .55 + .45 * rng.random()
    x, z = math.cos(a) * .048, math.sin(a) * .010
    mo.curve([(x * .8, -.008, z), (x * 1.25, -.05, z * 2.4 + .006 * math.sin(i)), (x * 1.15 * k, -.115, z * 3.0 * k), (x * .9 * k, -.165 + .03 * rng.random(), z * 2.6)], [.0055, .0065, .0065, .005], "soft", seg=5, steps=3, colour=("#d9d3c2", "#c4bda9", "#e6e1d3")[i % 3])

# Mind: it is slippery.
wf = r.part("wet_floor_sign", (.50, 0, 3.92), (0, 188, 0), loose=True, turned=True, lm=0, grab=dict(name="Wet floor", mass=.6, sounds=["hollow_0", "rubber_1"], home_after=60))
for s in (-1, 1):
    with into(wf, place((0, .6295, s * .010), (-13, 0 if s > 0 else 180, 0))):
        out = [(-.150, -.645), (-.095, -.645), (-.080, -.610), (.080, -.610), (.095, -.645), (.150, -.645), (.112, -.012), (.100, 0), (.046, 0), (.040, -.030), (-.040, -.030), (-.046, 0), (-.100, 0), (-.112, -.012)]
        wf.plate(out, .009, (0, 0, -.006), "paint_gloss", bevel=.0025, colour=YELLOW)
        printed(wf, 3, .175, .175, (0, -.300, .0062))
wf.box((.098, .016, .034), (0, .618, 0), "paint_gloss", bevel=.005, colour="#d79d12")

# The clock that everybody's day begins and ends at, with the cards of all who are in and all who are out.
TC = W(RIGHT, 4.55)
tc = r.part("time_clock", *on(TC, (0, 1.42, 0)), lm=0, touch=dict(sounds=["ding", "click"], volume=.4), clock=dict(hour="time_hour", minute="time_minute", second="time_second"))
tc.plate([(-.120, -.170), (.120, -.170), (.120, .085), (.116, .112), (.104, .136), (.085, .155), (.060, .167), (.030, .172), (-.030, .172), (-.060, .167), (-.085, .155), (-.104, .136), (-.116, .112), (-.120, .085)], .150, (0, 0, .002), "tinwork", bevel=.010, colour="#7f8f86")
tc.box((.205, .080, .060), (0, -.125, .165), "tinwork", bevel=.012, segments=2, colour="#7f8f86")
tc.box((.098, .007, .012), (0, -.110, .1925), "black", bevel=0)
tc.box((.084, .070, .0010), (0, -.076, .1925), "matte", bevel=0, colour="#ead9a8")
tc.lathe([(.082, 0), (.090, .002), (.090, .012), (.084, .018), (.0785, .018), (.0775, .006)], (0, .052, .151), "steel", 36, (90, 0, 0), caps=False)
tc.lathe([(.0785, .004), (0, .0041)], (0, .052, .151), "paint_gloss", 36, (90, 0, 0), caps=False, colour="#f1ecdc")
for i in range(12):
    a = TAU * i / 12
    tc.box((.0045 if i % 3 else .007, .013, .0008), (math.sin(a) * .066, .052 + math.cos(a) * .066, .1556), "matte", (0, 0, -math.degrees(a)), bevel=0, colour=INK)
for name, long, wide_, z, c in (("time_hour", .040, .0060, .1572, INK), ("time_minute", .061, .0042, .1590, INK), ("time_second", .064, .0018, .1606, "#a63a2c")):
    at, rot = on(TC, (0, 1.42 + .052, z))
    hnd = r.part(name, at, rot, parent=tc, turned=True, loose=True, lm=0)
    hnd.plate([(-wide_ / 2, -.010), (wide_ / 2, -.010), (wide_ / 2 * .7, long), (-wide_ / 2 * .7, long)], .0011, (0, 0, 0), "matte", colour=c)
    hnd.cyl(.005 if long < .06 else .004, .0012, (0, 0, 0), "matte", seg=12, rot=(90, 0, 0), colour=c)
racks = r.part("card_racks", lm=0)
cards = r.part("time_cards", lm=0, loose=True, touch=dict(sounds=["page_0", "rustle_1"], volume=.35, size=[.3, .8, .75], at_local=[1.50, 1.42, 4.55]))
for s in (-1, 1):
    m = W(RIGHT, 4.55 + s * .245, 1.42)
    with into(racks, m):
        racks.box((.112, .800, .010), (0, 0, .007), "tinwork", bevel=.002, colour="#59605c")
        for x in (-1, 1):
            racks.box((.0025, .800, .038), (x * .0555, 0, .021), "tinwork", bevel=0, colour="#59605c")
        for i in range(24):
            y = -.392 + i * .0325
            racks.box((.1085, .028, .0016), (0, y + .012, .0245), "tinwork", (18, 0, 0), bevel=0, colour="#6b736e")
    with into(cards, m):
        for i in range(24):
            if rng.random() < (.72 if s < 0 else .45):
                y = -.392 + i * .0325
                cards.box((.083, .062, .0007), (rng.uniform(-.008, .008), y + .022 + rng.uniform(-.003, .005), .0224), "matte", (18, 0, rng.uniform(-2.5, 2.5)), bevel=0, colour=rng.choice(["#ead9a8", "#ead9a8", "#e3cf98", "#dcc5a6"]))

# A telephone that takes coins.
ph = r.part("pay_phone", *on(W(RIGHT, 5.72), (0, 1.36, 0)), lm=0, finest=.007, touch=dict(sounds=["dial_tone"], volume=.35, reach=4, cooldown=2.5))
ph.box((.255, .600, .012), (0, 0, .006), "steel", bevel=.004, colour="#b7babb")
ph.box((.195, .535, .125), (0, 0, .074), "tinwork", bevel=.012, segments=2, colour="#2b2f33")
ph.box((.172, .235, .008), (0, .125, .137), "steel", bevel=.003)
ph.box((.172, .205, .008), (0, -.135, .137), "steel", bevel=.003)
for i in range(4):
    for j in range(3):
        ph.box((.021, .018, .010), (.028 - j * .029, .150 - i * .026, .1445), "paint_gloss", bevel=.003, colour="#d9dad6")
ph.box((.046, .004, .003), (-.045, .216, .1415), "black", bevel=0)
ph.box((.060, .030, .008), (-.045, .216, .1395), "steel", bevel=.003)
ph.box((.058, .052, .004), (.044, -.196, .1415), "black", bevel=.001)
ph.box((.052, .040, .004), (.044, -.200, .1448), "steel", (-14, 0, 0), bevel=.001)
ph.lathe([(.013, 0), (.013, .005), (.009, .007), (0, .007)], (-.048, -.10, .141), "steel", 16, (90, 0, 0), caps=False)
printed(ph, 12, .088, .050, (0, -.045, .1424))
for y in (.222, .058):
    for s in (-1, 1):
        ph.box((.012, .020, .040), (.072 + s * .022, y, .156), "matte", bevel=.004, colour=INK)
hs = place((.072, .140, .182), (0, 0, 0))
with into(ph, hs):
    ph.tube(through([(0, -.075, .006), (0, -.045, .020), (0, .045, .020), (0, .075, .006)], [.013, .0145, .0145, .013], 5)[0], .0142, "matte", seg=14, _smooth=True, colour=INK)
    for s in (-1, 1):
        ph.lathe([(.0, -.022), (.026, -.020), (.029, -.014), (.029, .004), (.022, .014), (.0, .018)], (0, s * .082, -.002), "matte", 20, (90 - s * 12, 0, 0), colour=INK)
cord = [(.072, .048, .182), (.074, -.02, .190), (.080, -.20, .182), (.078, -.40, .135), (.050, -.46, .115), (.020, -.40, .100), (.010, -.262, .085)]
ph.curve(cord, .0062, "steel", seg=8, steps=7, colour="#9aa0a2")

# A fire extinguisher on its bracket.
fe = r.part("extinguisher", *on(W(RIGHT, 1.45), (0, 1.0, .095)), lm=0, touch=dict(sounds=["metal_1", "hiss"], volume=.35))
fe.lathe([(.060, .0), (.074, .006), (.077, .016), (.077, .345), (.072, .375), (.055, .405), (.030, .422), (.024, .428), (.024, .446)], (0, 0, 0), "paint_gloss", 30, colour="#b02a20")
fe.cyl(.019, .040, (0, .440, 0), "steel", seg=16, bevel=.003)
fe.box((.020, .012, .120), (0, .490, .022), "steel", (-14, 0, 0), bevel=.003)
fe.box((.020, .010, .100), (0, .470, .030), "steel", (8, 0, 0), bevel=.003)
fe.lathe([(.016, 0), (.016, .007), (.013, .008), (0, .008)], (.018, .458, 0), "steel", 16, (0, 0, -90), caps=False)
fe.curve([(-.016, .458, 0), (-.060, .462, .010), (-.094, .40, .030), (-.096, .27, .034), (-.090, .17, .034)], .0085, "matte", seg=9, steps=6, colour=INK)
fe.lathe([(.010, 0), (.020, -.075), (.017, -.075), (.008, -.004)][::-1], (-.090, .172, .034), "matte", 16, caps=False, colour=INK)
wrapped(fe, 7, .0795, .100, 52, (0, .215, 0))
fe.box((.040, .46, .008), (0, .215, -.090), "steel", bevel=.002)
for y in (.10, .30):
    fe.lathe([(.0775, -.012), (.0798, -.012), (.0798, .012), (.0775, .012)], (0, y, 0), "steel", 30, caps=False)
    fe.box((.028, .024, .013), (0, y, -.0815), "steel", bevel=.002)
fe.box((.10, .006, .10), (0, -.004, -.045), "steel", bevel=.002)

# A platform truck with flattened cartons on it.
tr = r.part("cardboard_truck", *on(W(RIGHT, 8.93), (0, 0, .345)), lm=.4, touch=dict(sounds=["rustle_0", "rustle_2", "thud_1"], volume=.4))
tr.box((1.16, .032, .58), (0, .190, 0), "planks", bevel=.005)
tr.sweep([(-.020, -.022), (.005, -.022), (.005, .018), (-.020, .018)], [(-.58, .190, -.29), (.58, .190, -.29), (.58, .190, .29), (-.58, .190, .29)], "tinwork", closed=True, colour="#56616a")
for x in (-.44, .44):
    for z in (-.20, .20):
        castor(tr, x, z, .062, .032, .169, yaw=(8 if x > 0 else 0) + (24 if x < 0 and z > 0 else 0))
tr.tube(bent([(-.555, .20, -.235), (-.585, .95, -.235), (-.585, .95, .235), (-.555, .20, .235)], .085, 6), .0155, "steel", seg=12, _smooth=True)
tr.tube([(-.571, .62, -.232), (-.571, .62, .232)], .011, "steel", seg=10)
y = .2075
SHEETS = []
for k in range(17):
    w, d = rng.uniform(.70, 1.02), rng.uniform(.42, .60)
    t = rng.choice([.006, .006, .010])
    yaw, dx, dz = rng.uniform(-5, 5), rng.uniform(-.02, .07), rng.uniform(-.03, .03)
    tone = rng.uniform(.80, 1.08)
    c_, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    SHEETS.append([(dx + a * w / 2 * c_ + b * d / 2 * s_, dz - a * w / 2 * s_ + b * d / 2 * c_, y, y + t) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    with into(tr, place((dx, y + t / 2, dz), (0, yaw, 0))):
        tr.box((w, t, d), (0, 0, 0), "carton", bevel=0, colour=(tone, tone, tone * .97))
        if k in (5, 11, 16):
            printed(tr, 13, .20, .20, (-.18, t / 2 + .0021, .02), (-90, 0, 0))
        if k % 3 == 1:
            tr.box((.055, .0022, d + .002), (.05, t / 2 + .0010, 0), "paint_gloss", bevel=0, colour="#c9a878")
    y += t + .0024
for x in (-.20, .27):                                            # string, drawn tight round whatever sticks out the furthest
    pts = []
    for four in SHEETS:
        for p, q in zip(four, four[1:] + four[:1]):
            if (p[0] - x) * (q[0] - x) < 0:
                z = p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])
                pts += [(z, p[2]), (z, p[3])]
    pts = sorted(set(pts))
    hull = []
    for way in (pts, pts[::-1]):
        half = []
        for p in way:
            while len(half) > 1 and (half[-1][0] - half[-2][0]) * (p[1] - half[-2][1]) - (half[-1][1] - half[-2][1]) * (p[0] - half[-2][0]) <= 0:
                half.pop()
            half.append(p)
        hull += half[:-1]
    zm, ym = sum(p[0] for p in hull) / len(hull), sum(p[1] for p in hull) / len(hull)
    hull = [(x, b + (.0018 if b > ym else 0), a + math.copysign(.0018, a - zm)) for a, b in hull]
    tr.tube(hull + hull[:1], .0026, "matte", seg=6, colour="#e3ddcb")
    tr.ball(.0065, (x, max(p[1] for p in hull) + .003, .06), "matte", (1.3, .8, 1), 10, colour="#e3ddcb")

# Colleagues of the month.
for k, (s, y) in enumerate(((10.30, 1.70), (10.78, 1.71), (11.26, 1.695))):
    em = r.part("colleague", *on(W(RIGHT, s), (0, y, 0), (0, 0, (.8, -1.2, .5)[k])), lm=0, touch=dict(sounds=["wood_3", "tink_1"], volume=.3))
    surround(em, .270, .320, .026, 0, .022, ("walnut", "walnut", "walnut")[k], .005, lip=.008)
    em.box((.274, .324, .008), (0, 0, .005), "paint_gloss", bevel=0, colour="#efe9da")
    printed(em, k, .215, .215, (0, .028, .0105))
    em.box((.110, .024, .003), (0, -.120, .0100), "brass_dull", bevel=.001)

# The machine that polishes the floor, with its flex wound on its handle.
FB = W(LEFT_B, 1.72, 0, .42)
fb = r.part("floor_polisher", *on(FB, (0, 0, 0), (0, 28, 0)), lm=.3, touch=dict(sounds=["metal_1", "rubber_0"], volume=.4))
fb.lathe([(.195, .004), (.200, .010), (.200, .026), (.150, .030)], (0, 0, .06), "matte", 40, colour="#8e2f2b")
fb.lathe([(.150, .028), (.222, .030), (.226, .036), (.226, .085), (.216, .105), (.150, .128), (.120, .132)], (0, 0, .06), "paint_gloss", 40, colour="#c9cdc9")
fb.lathe([(.2262, .050), (.231, .052), (.231, .066), (.2262, .068)], (0, 0, .06), "matte", 40, caps=False, colour=RUBBER)
fb.lathe([(.122, .128), (.122, .235), (.116, .262), (.095, .290), (.050, .305), (0, .308)], (0, 0, .06), "paint_gloss", 32, colour="#2b4f6e")
for k in range(4):
    fb.lathe([(.1222, .150 + k * .018), (.1255, .152 + k * .018), (.1255, .157 + k * .018), (.1222, .159 + k * .018)], (0, 0, .06), "matte", 32, caps=False, colour=INK)
for s in (-1, 1):
    fb.box((.016, .11, .055), (s * .052, .15, -.115), "steel", bevel=.004)
    fb.lathe([(.030, -.013), (.052, -.013), (.055, -.008), (.055, .008), (.052, .013), (.030, .013)], (s * .135, .055, -.215), "matte", 22, (0, 0, 90), colour=RUBBER)
fb.cyl(.008, .27, (.135, .055, -.215), "steel", seg=10, rot=(0, 0, 90))
fb.box((.060, .045, .13), (0, .092, -.180), "steel", bevel=.006)
foot_, grip = Vector((0, .10, -.150)), Vector((0, 1.02, -.335))
fb.tube([foot_, grip], .0165, "steel", seg=14)
fb.box((.120, .085, .070), tuple(grip + Vector((0, .02, -.004))), "matte", (-11, 0, 0), bevel=.016, segments=2, colour=INK)
for s in (-1, 1):
    fb.tube(bent([tuple(grip + Vector((s * .05, .03, -.005))), tuple(grip + Vector((s * .155, .035, -.010))), tuple(grip + Vector((s * .185, -.005, -.035)))], .03), .0135, "matte", seg=12, ends="round", colour=RUBBER)
fb.box((.030, .010, .030), tuple(grip + Vector((0, .064, .006))), "paint_gloss", bevel=.004, colour="#a63a2c")
for s, y in ((1, .44), (-1, .90)):
    q = foot_.lerp(grip, (y - .10) / .92)
    fb.tube(bent([tuple(q), tuple(q + Vector((0, .012, -.075))), tuple(q + Vector((0, .012 - s * .05, -.080)))], .02), .006, "steel", seg=8, ends="round")
loop_ = []
for i in range(6 * 18 + 1):
    a = TAU * i / 18
    t = .5 + .5 * math.sin(a)
    q = foot_.lerp(grip, (lerp_ := (.44 + (.90 - .44) * t) - .10) / .92)
    k = i / 108
    loop_.append((math.cos(a) * (.034 + .010 * math.sin(k * 21)), q.y + .010 * math.sin(k * 40), q.z - .034 - .028 * k + .006 * math.sin(a * 3 + k * 9)))
fb.tube(loop_, .0052, "matte", seg=6, _smooth=True, colour="#d0701f")

# Keys on hooks. Nobody has asked what they are all for.
KB = W(LEFT_B, .62)
kb = r.part("key_board", *on(KB, (0, 1.52, 0)), lm=.4)
kb.box((.50, .36, .018), (0, 0, .009), "oak", bevel=.005, segments=2)
keys = r.part("keys", *on(KB, (0, 1.52, 0)), lm=0, loose=True, touch=dict(sounds=["chain_0", "tink_0", "tink_2"], volume=.4))
for i in range(6):
    for j in range(3):
        x, y = -.195 + i * .078, .120 - j * .112
        kb.tube(bent([(x, y, .016), (x, y - .002, .036), (x, y + .010, .040)], .006, 3), .0021, "brass_dull", seg=6)
        kb.lathe([(.006, 0), (.006, .0015), (.003, .003)], (x, y, .0178), "brass_dull", 10, (90, 0, 0))
        if (i, j) in ((3, 1), (0, 2), (5, 0)):
            continue
        ring = [(x + math.cos(TAU * n / 12) * .010, y - .009 + math.sin(TAU * n / 12) * .010, .0345) for n in range(13)]
        ring[-1] = ring[0]
        keys.tube(ring, .0009, "steel", seg=4)
        for n in range(rng.choice([1, 1, 2, 3])):
            with into(keys, place((x, y - .018, .0335 - n * .0022), (0, 0, rng.uniform(-11, 11) + (n - .5) * 9))):
                brassy = rng.choice(["brass_dull", "steel", "brass_dull"])
                keys.lathe([(.0035, -.0008), (.0090, -.0008), (.0090, .0008), (.0035, .0008)], (0, -.0085, 0), brassy, 14, (90, 0, 0), caps=False)
                keys.plate([(-.0028, -.0165), (-.0028, -.044), (0, -.047), (.0030, -.043), (.0018, -.039), (.0032, -.035), (.0018, -.031), (.0032, -.027), (.0030, -.0165)], .0016, (0, 0, -.0008), brassy)
        if rng.random() < .6:
            keys.box((.020, .034, .0024), (x + .003, y - .038, .0375), "paint_gloss", (0, 0, rng.uniform(-9, 9)), bevel=.0008, colour=rng.choice(["#a63a2c", "#2b4f6e", "#c98f3c", "#3f6f66", "#e6dcc4"]))

# -- the niche, where the mall keeps what it is too fond of to throw away -------------------------------------------------------------
# A ride for a coin. It has not gone anywhere since the coin was a quarter.
RIDE = place((-2.10, 0, 8.52), (0, 122, 0))
rb = r.part("ride_base", *on(RIDE, (0, 0, 0)), lm=.6)
rb.prism(rrect(.56, 1.02, .10, 6), .062, (0, 0, 0), "matte", bevel=.004, colour=INK)
rb.prism(rrect(.60, 1.06, .12, 6), .235, (0, .060, 0), "paint_gloss", bevel=.012, colour="#2b5f73")
rb.prism(rrect(.606, 1.066, .123, 6), .022, (0, .120, 0), "paint_gloss", colour="#c98f3c")
rb.prism(rrect(.606, 1.066, .123, 6), .022, (0, .152, 0), "paint_gloss", colour="#b8584a")
rb.prism(rrect(.606, 1.066, .123, 6), .022, (0, .184, 0), "paint_gloss", colour="#e6dcc4")
rb.prism(rrect(.52, .98, .09, 6), .006, (0, .2945, 0), "matte", bevel=.002, colour="#4a4d4c")
rb.lathe([(.095, 0), (.095, .010), (.060, .020), (.047, .050), (.045, .30)], (0, .298, -.04), "steel", 26, caps=False)
rb.lathe([(.050, 0), (.066, .012), (.050, .024), (.066, .036), (.050, .048), (.066, .060), (.050, .072), (.066, .084), (.050, .096)], (0, .425, -.04), "matte", 24, caps=False, colour=RUBBER)
with into(rb, place((-.215, .29, .40))):
    rb.tube([(0, 0, 0), (0, .36, 0)], .020, "steel", seg=14)
    rb.box((.135, .245, .115), (0, .455, 0), "tinwork", bevel=.012, segments=2, colour="#c9cdc9")
    rb.box((.095, .062, .006), (0, .505, .0580), "steel", bevel=.002)
    rb.box((.004, .034, .003), (.018, .505, .0610), "black", bevel=0)
    rb.lathe([(.013, 0), (.013, .008), (.010, .010), (0, .010)], (-.020, .505, .0600), "paint_gloss", 16, (90, 0, 0), caps=False, colour="#b8332a")
    rb.box((.060, .050, .004), (0, .400, .0575), "black", bevel=0)
    rb.box((.054, .036, .004), (0, .392, .0600), "steel", (-12, 0, 0), bevel=.001)
rd = r.part("rabbit_ride", *on(RIDE, (0, .02, 0)), turned=True, smooth_angle=80, lm=0, seat=dict(at_local=[0, .90, -.06], text="Ride"), touch=dict(sounds=["hollow_0", "toy_0", "toy_2"], volume=.35, size=[.45, .8, .9], at_local=[0, .75, 0]))
FUR, PINK = rgb("#ece5d6"), rgb("#dc9f95")


def fur(q):
    """Paint from a spray gun: soft at its edges. Its knees and its nose have been loved the most."""
    k = 0
    for s in (-1, 1):
        ear = Vector(((q.x - s * .068) / .021, (q.y - 1.33) / .145, 0)).length
        if q.z > .285 - (q.y - 1.18) * .30:
            k = max(k, clamp((1.20 - ear) / .55))
        k = max(k, .55 * clamp(1.15 - (Vector((q.x - s * .085, q.y - 1.005, q.z - .50)).length) / .055))
    rub = clamp(.35 + 1.4 * n3(q, 7, 2)) * .16
    return tuple((a + (b - a) * k) * (1 - rub * c) for a, b, c in zip(FUR, PINK, (.5, .8, 1.2)))


blob(rd, [((0, .72, -.06), (.185, .195, .33)), ((0, .77, .17), (.155, .185, .17)), ((0, .92, .27), (.110, .150, .115), (24, 0, 0)), ((0, 1.065, .375), (.138, .128, .150)),
          ((0, 1.020, .485), (.078, .062, .070)), ((-.034, 1.004, .515), (.042, .036, .040)), ((.034, 1.004, .515), (.042, .036, .040)),
          ((-.068, 1.315, .285), (.040, .185, .026), (-17, -8, 7)), ((.068, 1.315, .285), (.040, .185, .026), (-17, 8, -7)), ((0, .77, -.405), (.078, .075, .070)),
          ((-.135, .635, -.19), (.090, .150, .165)), ((.135, .635, -.19), (.090, .150, .165)), ((-.150, .470, -.07), (.048, .042, .150)), ((.150, .470, -.07), (.048, .042, .150)),
          ((-.105, .605, .255), (.050, .130, .055), (-24, 0, 0)), ((.105, .605, .255), (.050, .130, .055), (-24, 0, 0)), ((-.105, .500, .335), (.043, .036, .075)), ((.105, .500, .335), (.043, .036, .075))],
     .0125, 9000, "paint_gloss", smooth=7, colour=fur)
skin_ = BVHTree.FromBMesh(rd.bm)


def on_face(x, y, way=(0, 0, -1), start=None):
    """Where a line from in front of it meets its face, and which way the skin looks there."""
    at, n, *_ = skin_.ray_cast(Vector(start or (x, y, 1.2)), Vector(way).normalized())
    return at, n


rd.finest = .0045
for s in (-1, 1):
    at, n = on_face(0, 0, (-s * .80, 0, -.60), (s * .80, 1.092, 1.045))
    with into(rd, Matrix.Translation(at) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4()):
        rd.ball(.0225, (0, 0, -.002), "black", (.86, 1.0, .42), 26)
        rd.ball(.0058, (s * -.004, .0085, .0062), "white", (1, 1, .5), 12)
    for x, y in ((.030, 1.018), (.042, 1.006), (.036, .994)):
        at, n = on_face(s * x, y)
        rd.ball(.0026, tuple(at), "matte", seg=8, colour="#6d5147")
    pts = [on_face(s * x, y)[0] + Vector((0, 0, .0006)) for x, y in ((.001, 1.006), (.006, .999), (.014, .996), (.022, .999), (.027, 1.006))]
    rd.tube(pts, .0024, "matte", seg=6, ends="round", _smooth=True, colour="#6d5147")
at, n = on_face(0, 1.031)
rd.ball(.0165, tuple(at), "paint_gloss", (1.15, .72, .60), 20, colour="#a8584f")
rd.finest = .014

def saddle(u, v, lift=0.0):
    a, t = (u - .5) * 2.15, (v - .5) * 2
    z = -.075 + t * .150
    w = 1 - .10 * t * t
    rise = .030 * abs(t) ** 3 * math.cos(a * .9)
    base_ = math.sqrt(max(.05, 1 - ((z + .06) / .33) ** 2))
    return (math.sin(a) * (.185 * base_ + .006 + lift) * (1.02 + .03 * t), .72 + math.cos(a) * (.195 * base_ + .004 + lift) + rise, z)


rd.sheet(lambda u, v: saddle(u, 1 - v, .010), 26, 16, "paint_gloss", thick=.020, colour="#2f6f7a", soft_to=70)
for v in (.035, .965):
    rd.tube([saddle(i / 18, v, .010) for i in range(19)], .0085, "paint_gloss", seg=8, ends="round", _smooth=True, colour="#c98f3c")
rd.tube(bent([(-.215, .985, .185), (-.13, .930, .225), (.13, .930, .225), (.215, .985, .185)], .03), .0125, "steel", seg=12, _smooth=True)
for s in (-1, 1):
    rd.tube([(s * .160, .951, .211), (s * .232, .996, .177)], .0185, "matte", seg=14, ends="round", colour="#a63a2c")
r.collider((.62, .31, 1.08), *on(RIDE, (0, .155, 0)))
r.collider((.36, .60, .86), *on(RIDE, (0, .72, 0)))

# A palm that needs no water, in a tub from the fountain court.
PT = (-2.32, 0, 6.68)
pt = r.part("planter", PT, lm=.6)
flora.pot(pt, (0, 0, 0), .30, .46, "terrazzo", "bark", foot=.78, seg=40)
pl = r.part("palm", PT, loose=True, lm=0, touch=dict(sounds=["rustle_3", "rustle_1"], volume=.35, size=[1.0, 1.3, 1.0], at_local=[0, 1.45, 0]))
flora.palm(pl, (0, .41, 0), 1.72, "plastic_leaves", rng, 12, colour="#3a7a4c", tip="#7fae5e")


def kept_in(q):
    """What would grow through a wall bends along it."""
    p = Vector(q) + Vector(PT)
    for k in (NICHE, NICHE_A):
        m = W(k, 0)
        n = m.to_3x3() @ Vector((0, 0, 1))
        d = (p - m.translation).dot(n)
        if d < .10:
            p += n * (.022 + .078 * math.exp((d - .10) / .30) - d)
    return p - Vector(PT)


pl.bend(kept_in)
r.collider((.52, .46, .52), (PT[0], .23, PT[2]))

# Half of somebody who used to stand in a window, with a hat on for safety.
MN = place((-1.92, 0, 7.28), (0, 98, 0))
mn = r.part("mannequin", *on(MN, (0, 0, 0)), turned=True, smooth_angle=80, lm=0, touch=dict(sounds=["hollow_1", "wood_1"], volume=.35, size=[.45, .8, .35], at_local=[0, 1.2, 0]))
mn.lathe([(.165, 0), (.168, .004), (.165, .012), (.060, .020), (.020, .032), (.0125, .060), (.0125, .90)], (0, 0, 0), "steel", 36, caps=False)
mn.lathe([(.0125, .60), (.021, .602), (.021, .640), (.0125, .642)], (0, 0, 0), "steel", 16, caps=False)
mn.tube([(.019, .621, 0), (.050, .621, 0)], .0045, "steel", seg=8, ends="round")
SKIN = lambda q: tuple(c * (.97 + .07 * n3(q, 5)) for c in rgb("#d8c3a5"))


def bust(y, wide, front, back, n=40):
    """A slice through somebody, at that height: wide from side to side, and how far to the front and to the back."""
    out = []
    for i in range(n):
        a = TAU * i / n
        c, s = math.cos(a), math.sin(a)
        x = math.copysign(abs(c) ** .86, c) * wide
        z = math.copysign(abs(s) ** .92, s) * (front if s > 0 else back)
        for side in (-1, 1):
            z += .046 * math.exp(-((x - side * .072) / .046) ** 2 - ((y - .335) / (.050 if y > .335 else .038)) ** 2) * max(0, s) ** .6
        out.append((x, y, z))
    return out


SLICES = [(-.115, .150, .098, .108), (-.100, .158, .104, .116), (-.040, .166, .106, .120), (.020, .160, .100, .108), (.080, .138, .090, .088), (.130, .121, .084, .076), (.165, .117, .083, .074), (.205, .121, .086, .078),
          (.250, .132, .091, .086), (.290, .142, .093, .092), (.315, .147, .094, .095), (.335, .150, .094, .097), (.355, .154, .093, .098), (.385, .160, .089, .099), (.415, .168, .082, .097), (.440, .174, .073, .091), (.460, .172, .062, .082),
          (.475, .158, .053, .073), (.487, .132, .046, .065), (.498, .100, .043, .059), (.510, .073, .043, .053), (.525, .057, .044, .047), (.550, .049, .044, .042), (.585, .046, .042, .040), (.612, .047, .043, .041)]
with into(mn, place((0, 1.00, 0))):
    mn.loft([bust(*q) for q in SLICES], "paint_gloss", colour=SKIN)
    mn.lathe([(.150, -.124), (.156, -.121), (.156, -.113), (.150, -.110)], (0, 0, -.004), "oak", 36, scale=(1.0, 1, .72))
    for s in (-1, 1):                                            # where its arms would go on
        mn.lathe([(.042, -.010), (.042, .004), (.038, .007), (0, .007)], (s * .163, .418, -.008), "steel", 24, (0, 0, -s * 78), scale=(1.0, 1, .86), caps=False)
        mn.lathe([(.010, .006), (.010, .012), (0, .013)], (s * .163, .418, -.008), "steel", 12, (0, 0, -s * 78), caps=False)
    mn.lathe([(.049, .608), (.053, .612), (.053, .624), (.030, .632), (.018, .642), (.020, .654), (.042, .678), (.054, .712), (.047, .746), (.022, .766), (0, .769)], (0, 0, .001), "oak", 28)
    # Its hat.
    with into(mn, place((.004, .640, .004), (-5, 8, 7))):
        dome = [(.132, .000), (.136, .004), (.134, .040), (.124, .078), (.100, .110), (.062, .130), (0, .138)]
        mn.lathe(dome, (0, 0, 0), "paint_gloss", 36, scale=(.90, 1, 1.10), caps=False, colour="#d79d12")
        mn.lathe([(.128, .002), (.130, .040), (.120, .074), (.097, .104), (.060, .123), (0, .131)][::-1], (0, 0, 0), "matte", 30, scale=(.90, 1, 1.10), caps=False, colour="#8f7a40")
        mn.lathe([(.128, .002), (.128, -.001), (.150, -.004), (.152, .000), (.150, .004), (.134, .006)][::1], (0, 0, .006), "paint_gloss", 36, scale=(.90, 1, 1.14), caps=False, colour="#d79d12")
        for x in (-.030, 0, .030):
            mn.curve([(x, .094 - abs(x) * .3, .100), (x * 1.0, .137 - abs(x) * .16, .040), (x, .1395 - abs(x) * .16, -.020), (x, .118 - abs(x) * .3, -.088)], .0065, "paint_gloss", seg=6, steps=4, ends="round", colour="#d79d12")
r.collider((.36, 1.0, .30), *on(MN, (0, 1.2, 0)))

# You were here. Its lamps are out.
DS = W(NICHE, 1.86, 0, .095)
ds = r.part("directory", *on(DS, (0, .0, 0), (0, 0, 0)), lm=.7, touch=dict(sounds=["hollow_0", "tink_3"], volume=.35))
for s in (-1, 1):
    ds.box((.065, 1.98, .085), (s * .545, .990, 0), "tinwork", bevel=.010, segments=2, colour="#5b4a3a")
    ds.box((.110, .018, .165), (s * .545, .009, 0), "tinwork", bevel=.004, colour="#5b4a3a")
ds.box((1.022, 1.10, .066), (0, 1.38, -.003), "tinwork", bevel=.004, colour="#5b4a3a")
surround(ds, .93, .93, .040, .028, .046, "brass_dull", .004, at=(0, 1.38, 0), lip=.010)
ds.card(.935, .935, (0, 1.38, .0335), "prints", uv_box=(.002, .252, .498, .748))
ds.box((1.022, .055, .060), (0, .30, -.003), "tinwork", bevel=.006, colour="#5b4a3a")
r.collider((1.16, 1.98, .17), *on(DS, (0, .99, 0)))

# Cartons, one of them open, with the big lights for December in it.
cb = r.part("cartons", lm=.4)
CT = place((-2.32, 0, 7.62), (0, 86, 0))


def carton_(m, w, h, d, tone, mark=True):
    with into(cb, m):
        cb.box((w, h, d), (0, h / 2, 0), "carton", bevel=.003, colour=(tone, tone, tone * .98))
        cb.box((.052, .0030, d + .0050), (0, h + .0010, 0), "paint_gloss", bevel=0, colour="#c9a878")
        for s in (-1, 1):
            cb.box((.052, .085, .0030), (0, h - .042, s * (d / 2 + .0010)), "paint_gloss", bevel=0, colour="#c9a878")
        if mark:
            printed(cb, 13, h * .42, h * .42, (-w * .27, h * .42, d / 2 + .0025))


carton_(CT, .56, .30, .40, .96)
carton_(CT @ place((.03, .3026, -.01), (0, 7, 0)), .42, .24, .32, 1.06)
r.collider((.58, .55, .42), *on(CT, (0, .275, 0)))

# A light over it all, in a jar.
jl = r.part("jar_lamp", *on(W(NICHE, 1.72), (0, 2.42, 0)), turned=True, lm=0, lamp=dict(bulb="jar_light", light=dict(colour="#ffd2a0", power=1.4, reach=4, at=[0, -.05, .25])))
jl.lathe([(.048, .108), (.060, .100), (.062, .060), (.056, .030), (.036, .008), (0, .002)][::-1], (0, -.012 - .20, .105), "jar_light", 24, caps=False)
jl.lathe([(.066, 0), (.070, .004), (.070, .040), (.060, .052), (.036, .060), (.036, .085), (.028, .092), (0, .092)], (0, -.110, .105), "tinwork", 26, colour="#8c9290")
jl.tube(bent([(0, -.030, .105), (0, .030, .105), (0, .030, .010)], .045), .0125, "tinwork", seg=12, colour="#8c9290")
jl.lathe([(.055, 0), (.055, .020), (.048, .030), (0, .030)], (0, .030, 0), "tinwork", 24, (90, 0, 0), caps=False, colour="#8c9290")
for i in range(5):
    a = TAU * i / 5
    jl.tube([(math.cos(a) * .067, -.105, .105 + math.sin(a) * .067), (math.cos(a) * .070, -.180, .105 + math.sin(a) * .070), (math.cos(a) * .048, -.222, .105 + math.sin(a) * .048), (0, -.236, .105)], .0024, "steel", seg=5)
ring = [(math.cos(TAU * i / 20) * .0705, -.160, .105 + math.sin(TAU * i / 20) * .0705) for i in range(21)]
ring[-1] = ring[0]
jl.tube(ring, .0024, "steel", seg=5)
at, _ = on(W(NICHE, 1.72), (0, 2.14, .20))
r.light(at, "#ffd6a6", 1.9, 5, bulb=.12)

# -- the boards ----------------------------------------------------------------------------------------------------------------------
# What wants testing. Its middle is what one sees from the lift, at the end of it all.
WB = W(FAR, 3.98)
WBY = .90 + 1.35 / 2
wb = r.part("whiteboard", *on(WB, (0, WBY, 0)), lm=1)
wb.box((2.43, 1.38, .014), (0, 0, .007), "board_white", bevel=0)
surround(wb, 2.40, 1.35, .030, .0, .026, "steel", .004, lip=.006, colour="#d3d6d6")
for x in (-1.215, 1.215):
    for y in (-.690, .690):
        wb.box((.050, .050, .030), (x, y, .0145), "matte", bevel=.007, segments=2, colour="#5a5f61")
wb.sweep([(.0, 0), (.078, 0), (.082, .004), (.082, .018), (.078, .018), (.076, .006), (.004, .006), (.0, .022)], [(-.95, -.731, .002), (.95, -.731, .002)], "steel", colour="#d3d6d6")
for s in (-1, 1):
    wb.box((.010, .026, .084), (s * .952, -.720, .042), "matte", bevel=.003, colour="#5a5f61")
at, rot = on(WB, (0, WBY, .014))
r.spot("dev", at, rot, name="tests", size=[2.40, 1.35])
for k, (x, c) in enumerate(((-.62, "#23282b"), (-.50, "#a63a2c"), (-.31, "#2b4f6e"), (.58, "#3f6f66"))):
    pen = r.part("marker", *on(WB, (x, WBY - .731 + .0160, .040 + .004 * (k % 2)), (0, (3, -5, 2, 8)[k], 0)), loose=True, turned=True, lm=0, grab=dict(name="Marker", mass=.05, sounds=["click", "rubber_1"], home_after=60))
    pen.lathe([(.0085, -.062), (.0095, -.060), (.0095, .022), (.0082, .024)], (0, 0, 0), "paint_gloss", 16, (0, 0, 90), colour="#ecebe4")
    pen.lathe([(.0096, .020), (.0102, .022), (.0102, .060), (.0080, .066), (0, .066)], (0, 0, 0), "paint_gloss", 16, (0, 0, 90), colour=c)
    pen.lathe([(.0094, -.052), (.0108, -.051), (.0108, -.012), (.0094, -.011)], (0, 0, 0), "paint_gloss", 16, (0, 0, 90), caps=False, colour=c)
er = r.part("eraser", *on(WB, (.30, WBY - .731 + .0065, .040), (0, 4, 0)), loose=True, turned=True, lm=0, grab=dict(name="Eraser", mass=.1, sounds=["rubber_0", "cloth_1"], home_after=60))
er.box((.130, .017, .048), (0, .0085, 0), "soft", bevel=.003, colour="#4a4d50")
er.box((.132, .020, .050), (0, .0268, 0), "paint_gloss", bevel=.007, segments=2, colour="#2b4f6e")

# What is broken: a big sheet pinned to cork.
CB = W(FAR, 1.50)
CBY = 1.52
cb_ = r.part("cork_board", *on(CB, (0, CBY, 0)), lm=.9)
cb_.box((1.560, 1.160, .012), (0, 0, .006), "cork", bevel=0)
surround(cb_, 1.545, 1.145, .036, 0, .026, "oak", .005, lip=.004)
cb_.box((1.300, .900, .0016), (0, -.010, .0130), "sheet_paper", bevel=0)
for k, (x, y) in enumerate(((-.630, .420), (.632, .424), (-.628, -.440), (.630, -.436))):
    with into(cb_, place((x, y, .0136), (90 + (k % 3 - 1) * 9, (k % 2 - .5) * 14, 0))):
        cb_.lathe([(.0060, 0), (.0062, .002), (.0036, .004), (.0034, .010), (.0054, .013), (.0054, .015), (0, .016)], (0, 0, 0), "paint_gloss", 14, colour=("#a63a2c", "#2b4f6e", "#c98f3c", "#3f6f66")[k])
at, rot = on(CB, (0, CBY - .010, .0138))
r.spot("dev", at, rot, name="issues", size=[1.30, .90])

# How many, how long, how often: a television as big as a wardrobe, from the window of the shop that sold them.
TV = W(BOARDS_R, 3.13, 0, .03)
tv = r.part("television", *on(TV, (0, 0, 0)), turned=True, lm=.8, touch=dict(sounds=["hollow_0", "click"], volume=.3, size=[1.8, .7, .6], at_local=[0, .42, .33]))
CASE = "#33302d"
tv.plate([(0, .075), (.600, .075), (.600, 1.800), (.360, 1.800), (.075, 1.12), (0, 1.02)], 1.800, (.900, 0, 0), "matte", (0, -90, 0), bevel=.012, colour=CASE)
surround(tv, 1.60, .90, .080, .590, .634, "matte", .012, at=(0, 1.235, 0), lip=.022, colour="#26241f")
tv.box((1.606, .906, .014), (0, 1.235, .602), "dark_screen", bevel=0)
at, rot = on(TV, (0, 1.235, .609))
r.spot("dev", at, rot, name="numbers", size=[1.60, .90])
tv.box((1.700, .520, .026), (0, .410, .606), "matte", bevel=.010, segments=2, colour="#1f1d1b")
for k in range(19):
    tv.box((1.640, .012, .010), (0, .195 + k * .0238, .6215), "matte", bevel=.004, colour="#2d2a27")
tv.box((1.700, .062, .030), (0, .7055, .606), "matte", bevel=.006, segments=2, colour=CASE)
for k in range(6):
    tv.box((.030, .012, .010), (.60 + k * .040, .7055, .6235), "paint_gloss", bevel=.003, colour="#77736a")
tv.lathe([(.005, 0), (.005, .003), (0, .004)], (.52, .7055, .6205), "pilot", 12, (90, 0, 0), caps=False, colour="#ff3a24")
tv.box((.075, .012, .003), (0, 1.735, .6345), "steel", bevel=.001)
for x in (-.80, .80):
    for z in (.08, .52):
        castor(tv, x, z, .030, .026, .080)
# On top of it, two ears to hear with, and the tapes.
ea = r.part("aerial", *on(TV, (-.30, 1.8005, .46), (0, 12, 0)), lm=0, touch=dict(sounds=["twang", "tink_1"], volume=.3))
ea.lathe([(.062, 0), (.064, .006), (.058, .022), (.030, .034), (0, .036)], (0, 0, 0), "matte", 26, colour=INK)
for s in (-1, 1):
    ea.ball(.011, (s * .016, .038, 0), "steel", seg=14)
    ea.tube([(s * .016, .040, 0), (s * .110, .26, -.012), (s * .205, .485, -.030)], [.0030, .0024, .0016], "steel", seg=7)
    ea.ball(.0050, (s * .2055, .487, -.0302), "steel", seg=10)
for k in range(5):
    x, yw = .46 + rng.uniform(-.010, .010), rng.uniform(-6, 6)
    with into(tv, place((x, 1.8003 + k * .0262 + .0128, .475), (0, yw, 0))):
        tv.box((.190, .0252, .104), (0, 0, 0), "matte", bevel=.0025, colour=(INK, "#2a2c30", "#1b1d20")[k % 3])
        tv.box((.140, .017, .0030), (0, 0, .0525), "sheet_paper", bevel=0, colour=("#ffffff", "#f3c98a", "#cfe0dc", "#ffffff", "#e9b0a2")[k])
block_on(BOARDS_R, 3.13, (1.80, 1.80, .62), .90, .34)

# How the server is: a cabinet with one small screen, and lamps for whoever cannot read.
HC = W(BOARDS_R, .50)
HY = 1.50
hc = r.part("health_cabinet", *on(HC, (0, HY, 0)), lm=.8, touch=dict(sounds=["metal_1", "click"], volume=.3))
hc.box((.780, .800, .150), (0, 0, .077), "tinwork", bevel=.006, segments=2, colour="#8f9a98")
hc.box((.744, .764, .016), (0, 0, .159), "tinwork", bevel=.006, segments=2, colour="#a1aba8")
surround(hc, .500, .360, .024, .164, .180, "matte", .004, at=(.090, .110, 0), lip=.008, colour=INK)
hc.box((.505, .365, .006), (.090, .110, .1665), "dark_screen", bevel=0)
at, rot = on(HC, (.090, HY + .110, .1695))
r.spot("dev", at, rot, name="health", size=[.50, .36])
for k in range(6):
    c, lit = (("#46e07a", 1), ("#46e07a", 1), ("#46e07a", 1), ("#ffb02e", 1), ("#6a2219", 0), ("#46e07a", 1))[k]
    y = .255 - k * .058
    hc.lathe([(.0165, 0), (.0175, .002), (.0175, .008), (.0135, .010)], (-.265, y, .1665), "steel", 18, (90, 0, 0), caps=False)
    hc.lathe([(.0132, .006), (.0120, .014), (.007, .0185), (0, .0200)], (-.265, y, .1665), "pilot" if lit else "paint_gloss", 16, (90, 0, 0), caps=False, colour=c)
for k in range(9):
    hc.box((.300, .006, .008), (.090, -.170 - k * .0175, .1665), "tinwork", (30, 0, 0), bevel=0, colour="#6f7a78")
for k in range(3):
    with into(hc, place((-.265, -.175 - k * .066, .1665), (90, 0, 0))):
        hc.lathe([(.024, 0), (.024, .004), (.017, .006), (.0155, .020), (.013, .022), (0, .022)], (0, 0, 0), "matte", 20, caps=False, colour=INK)
        hc.box((.004, .0015, .014), (0, .0224, -.006), "paint_gloss", bevel=0, colour="#e9e2cc")
hc.box((.018, .090, .016), (-.352, 0, .172), "steel", bevel=.004)
for y in (-.28, .28):
    hc.cyl(.009, .070, (.384, y - .035, .158), "steel", seg=12, bevel=.002)

# The breakers. One of them is for the lights in here, and somebody has left the door of it open.
PB = W(BOARDS_R, 1.36)
PY = 1.47
pb = r.part("breaker_panel", *on(PB, (0, PY, 0)), turned=True, lm=.6, touch=dict(sounds=["metal_1", "metal_3"], volume=.3, size=[.10, .9, .45], at_local=[.30, 0, .33]))
tub_ = [(-.200, .450, 0), (-.200, -.450, 0), (.200, -.450, 0), (.200, .450, 0)]
pb.box((.455, .955, .092), (0, 0, .046), "tinwork", bevel=.004, colour="#7d8683")
surround(pb, .400, .900, .030, .088, .118, "tinwork", .003, colour="#8f9895")
pb.box((.404, .904, .010), (0, 0, .094), "tinwork", bevel=0, colour="#a9b1ae")
surround(pb, .200, .660, .012, .096, .1035, "steel", .002, at=(0, -.030, 0))
pb.box((.202, .662, .004), (0, -.030, .0985), "black", bevel=0)
for i in range(12):
    for s in (-1, 1):
        y = .265 - i * .0535
        if s > 0 and i == 6:
            continue
        pb.box((.094, .050, .016), (s * .0490, y, .1080), "matte", bevel=.003, colour="#1f2123")
        off = (s, i) == (-1, 8)
        pb.box((.026, .017, .016), (s * (.030 if not off else .058), y, .1205), "matte", (0, s * (20 if not off else -20), 0), bevel=.003, colour="#34373a")
        pb.box((.012, .030, .0008), (s * .082, y, .1163), "sheet_paper", bevel=0, colour="#e9dfc2")
pb.box((.105, .062, .018), (0, .372, .1070), "matte", bevel=.004, colour="#1f2123")
pb.box((.050, .024, .020), (0, .372, .1230), "matte", (16, 0, 0), bevel=.004, colour="#b9442c")
for x in (-.180, .180):
    for y in (-.420, .420):
        screw(pb, (x, y, .0988))
with into(pb, place((.231, 0, .110), (0, -68, 0))):              # the door, on its hinges on the left
    pb.box((.010, .930, .012), (0, 0, .004), "steel", bevel=.002)
    m2 = place((0, 0, 0), (0, 0, 0))
    pb.box((.452, .956, .010), (.226, 0, .012), "tinwork", bevel=.003, colour="#8f9895")
    pb.box((.250, .350, .0024), (.226, .140, .0180), "sheet_paper", bevel=0)
    printed(pb, 12, .230, .330, (.226, .140, .0214))
    pb.box((.030, .075, .012), (.415, 0, .0015), "steel", bevel=.004)
    pb.box((.026, .050, .008), (.415, 0, .0200), "steel", bevel=.002)
bs = r.part("breaker", *on(PB, (.0490, PY + .265 - 6 * .0535, .1000)), lm=0, loose=True, lamp=dict(bulb="tube_nook", also=["nook_tubes"], text="Lights", tough=True, dry=True, light=dict(at=list(Vector((.5, 2.35, 15.3)) - Vector(on(PB, (.0490, PY - .056, .1000))[0])), colour="#fff4e6", power=3, reach=8)))
bs.lathe([(.0050, 0), (.0050, .002), (0, .003)], (.034, 0, .0162), "tube_nook", 12, (90, 0, 0), caps=False)
bs.box((.094, .050, .016), (0, 0, .0080), "matte", bevel=.003, colour="#2a2d30")
bs.box((.030, .020, .022), (-.014, 0, .0225), "paint_gloss", (0, 20, 0), bevel=.004, segments=2, colour="#d0701f")

# -- the bench ------------------------------------------------------------------------------------------------------------------------
BN = W(BENCH, 2.52)
bn = r.part("bench", *on(BN, (0, 0, 0)), lm=.7)
BW, BD, BT = 2.30, .74, .885
bn.box((BW, .045, BD), (0, BT - .0225, BD / 2 + .012), "oak", bevel=.006, segments=2)
for x in (-BW / 2 + .06, BW / 2 - .06):
    for z in (.075, BD - .055):
        bn.box((.050, BT - .047, .050), (x, (BT - .047) / 2 + .002, z), "tinwork", bevel=.004, colour="#4d6470")
        bn.box((.080, .008, .080), (x, .004, z), "tinwork", bevel=.002, colour="#4d6470")
    bn.box((.040, .040, BD - .18), (x, .20, BD / 2 + .010), "tinwork", bevel=.003, colour="#4d6470")
    bn.box((.046, .070, BD - .10), (x, BT - .080, BD / 2 + .010), "tinwork", bevel=.003, colour="#4d6470")
for z in (.075, BD - .055):
    bn.box((BW - .16, .070, .030), (0, BT - .0805, z), "tinwork", bevel=.003, colour="#4d6470")
bn.box((BW - .125, .022, .50), (0, .231, BD / 2 - .04), "planks", bevel=.004)
# What stands on its shelf.
with into(bn, place((.66, .2425, .30), (0, -5, 0))):
    bn.box((.44, .30, .34), (0, .15, 0), "carton", bevel=.003, colour=(.98, .98, .95))
    printed(bn, 13, .13, .13, (.10, .13, .1726))
with into(bn, place((.05, .2425, .31), (0, 4, 0))):              # a tool box
    bn.box((.46, .165, .215), (0, .0825, 0), "paint_gloss", bevel=.007, segments=2, colour="#a63a2c")
    bn.plate([(-.108, .166), (.108, .166), (.100, .200), (.045, .222), (-.045, .222), (-.100, .200)], .462, (.231, 0, 0), "paint_gloss", (0, -90, 0), bevel=.005, colour="#9a3427")
    bn.tube(bent([(-.10, .215, 0), (-.10, .262, 0), (.10, .262, 0), (.10, .215, 0)], .02), .0075, "steel", seg=10)
    for s in (-1, 1):
        bn.box((.030, .050, .006), (s * .14, .165, .1095), "steel", bevel=.002)
for k in range(3):                                               # tins of the colours of the walls
    with into(bn, place((-.42 - k * .20, .2425, .28 + .05 * (k % 2)))):
        bn.lathe([(.084, 0), (.087, .003), (.087, .185), (.089, .188), (.089, .194), (.080, .194), (.079, .188), (0, .188)], (0, 0, 0), "steel", 32)
        bn.lathe([(.0888, .025), (.0888, .150)], (0, 0, 0), "paint_gloss", 32, caps=False, colour="#e9e4d6")
        bn.lathe([(.0906, .060), (.0906, .118)], (0, 0, 0), "paint_gloss", 32, caps=False, colour=("#5f8a80", "#c98f3c", "#e9dfc6")[k])
        bn.tube([(math.sin(t) * .092, .165 - .085 * math.cos(t * 1.0) * 0 - .10 * (1 - abs(t) / 1.57), math.cos(t) * .092) for t in (-1.57, -1.2, -.8, -.4, 0, .4, .8, 1.2, 1.57)], .0018, "steel", seg=5)

# A vice at the end of it.
vc = r.part("vice", *on(BN, (.92, BT, .60), (0, 0, 0)), lm=0, touch=dict(sounds=["metal_1", "metal_3"], volume=.35))
vc.lathe([(.062, 0), (.064, .004), (.064, .014), (.046, .020), (.040, .042), (.040, .050)], (0, 0, -.02), "paint_gloss", 28, colour="#3f6f66")
vc.box((.072, .050, .150), (0, .074, -.020), "paint_gloss", bevel=.010, segments=2, colour="#3f6f66")
vc.box((.112, .062, .036), (0, .118, .016), "paint_gloss", bevel=.008, segments=2, colour="#3f6f66")
vc.box((.050, .036, .130), (0, .078, .100), "steel", bevel=.003)
vc.box((.112, .104, .036), (0, .097, .092), "paint_gloss", bevel=.008, segments=2, colour="#3f6f66")
for z in (.0365, .0715):
    vc.box((.104, .030, .008), (0, .131, z), "steel", bevel=.001)
vc.cyl(.010, .060, (0, .078, .160), "steel", seg=14, rot=(90, 0, 0))
vc.lathe([(.010, .0), (.016, .003), (.016, .022), (.010, .025)], (0, .078, .205), "steel", 16, (90, 0, 0))
vc.tube([(-.080, .092, .217), (.080, .064, .217)], .0050, "steel", seg=8)
for s in (-1, 1):
    vc.ball(.0085, (s * .080, .078 - s * .014, .217), "steel", seg=12)

# The terminal: what the server says to itself.
TM = BN @ place((-.38, BT, .30), (0, 7, 0))
tm = r.part("terminal", *on(TM, (0, 0, 0)), turned=True, lm=0, touch=dict(sounds=["key_0", "key_2", "key_4"], volume=.3, size=[.55, .5, .7], at_local=[0, .25, .06]))
tm.lathe([(.130, 0), (.134, .004), (.130, .016), (.080, .024), (.074, .075)], (0, 0, -.02), "paint_gloss", 32, colour=BEIGE)
sq = lambda w, h, z, y, k: [(x, y + v, z) for x, v in rrect(w, h, k, 4)]
CY = .270
tm.loft([sq(.500, .430, .180, CY, .018), sq(.512, .442, .172, CY, .022), sq(.512, .442, .090, CY, .022), sq(.480, .412, .070, CY, .030), sq(.360, .310, -.150, CY - .010, .035), sq(.340, .290, -.160, CY - .010, .030)], "paint_gloss", soft=False, colour=BEIGE)
surround(tm, .420, .320, .036, .178, .194, "paint_gloss", .004, at=(0, CY + .018, 0), lip=.013, colour="#d6ccb3")
tm.box((.424, .324, .005), (0, CY + .018, .1808), "dark_screen", bevel=0)
at, rot = on(TM, (0, CY + .018, .1833))
r.spot("dev", at, rot, name="log", size=[.42, .32])
tm.box((.500, .030, .010), (0, CY - .1945, .180), "paint_gloss", bevel=.003, colour="#d6ccb3")
tm.box((.022, .012, .008), (-.20, CY - .1945, .186), "paint_gloss", bevel=.002, colour="#8f8872")
tm.lathe([(.0035, 0), (.0035, .002), (0, .003)], (-.170, CY - .1945, .1848), "pilot", 10, (90, 0, 0), caps=False, colour="#46e07a")
KBD = BN @ place((-.37, BT, .625), (0, 5, 0))
kd = r.part("keyboard", *on(KBD, (0, 0, 0)), lm=0, touch=dict(sounds=["key_1", "key_3", "key_5"], volume=.35))
kd.plate([(-.082, 0), (.082, 0), (.082, .016), (-.082, .036)], .470, (.235, 0, 0), "paint_gloss", (0, -90, 0), bevel=.004, colour=BEIGE)
for row in range(5):
    n = (15, 14, 13, 12, 5)[row]
    z = -.052 + row * .0205
    yk = .0262 - (z / .164) * .020 + .0040
    cells = [1.0] * n if row < 4 else [1.5, 1.5, 6.5, 1.5, 1.5]
    if row < 4:
        cells[0] = cells[-1] = (15.6 - (n - 2)) / 2
    unit = .425 / sum(cells)
    x = .2125
    for j, c in enumerate(cells):
        w = c * unit
        kd.box((w - .003, .011, .0175), (x - w / 2, yk, z), "matte", (7, 0, 0), bevel=.0025, taper=.86, colour="#a59c86" if (j in (0, len(cells) - 1) and row) or row == 4 and j != 2 else "#e4dcc6")
        x -= w
kd.curve([(-.10, .020, -.082), (-.13, .012, -.13), (-.06, .006, -.17), (.02, .006, -.215), (.04, .006, -.27)], .0032, "matte", seg=6, steps=6, colour=BEIGE)

# The board over the bench. Everything has its outline, so that one can see what somebody has not brought back.
PG = W(BENCH, 2.62)
PGY = 1.84
pg = r.part("tool_board", *on(PG, (0, PGY, 0)), lm=.6)
pg.box((1.62, .74, .014), (0, 0, .018), "matte", bevel=0, colour="#c7ab7c")
surround(pg, 1.60, .72, .026, .002, .034, "oak", .004)
SHADE = "#efe6cf"


def peg(p, x, y, out=.055):
    p.tube(bent([(x, y, .024), (x, y, out), (x, y + .012, out + .004)], .006, 3), .0026, "steel", seg=6, ends="round")


def outline(pts, x, y, turn=0.0):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    pg.plate([(x + a * c - b * s, y + a * s + b * c) for a, b in pts], .0030, (0, 0, .0248), "matte", colour=SHADE)


def round_(cx, cy, rx, ry, n=16, turn=0.0):
    t = math.radians(turn)
    return [(cx + math.cos(TAU * i / n) * rx * math.cos(t) - math.sin(TAU * i / n) * ry * math.sin(t), cy + math.cos(TAU * i / n) * rx * math.sin(t) + math.sin(TAU * i / n) * ry * math.cos(t)) for i in range(n)]


def spanner(p, long, mat="steel"):
    """A ring at the top, jaws at the bottom, lying in the xy plane; it hangs from its ring at the origin."""
    k = long / .24
    p.lathe([(.0095 * k, -.0045 * k), (.0165 * k, -.0045 * k), (.0180 * k, -.003 * k), (.0180 * k, .003 * k), (.0165 * k, .0045 * k), (.0095 * k, .0045 * k)], (0, 0, 0), mat, 22, (90, 0, 0), caps=False)
    p.lathe([(.0095 * k, .0045 * k), (.0095 * k, -.0045 * k)], (0, 0, 0), mat, 22, (90, 0, 0), caps=False)
    p.box((.0125 * k, .170 * k, .0052 * k), (0, -.099 * k, 0), mat, bevel=.0016)
    jaw = [(-.007, -.172), (.007, -.172), (.021, -.190), (.024, -.206), (.017, -.224), (.0085, -.228), (.0085, -.204), (.004, -.198), (-.004, -.198), (-.0085, -.204), (-.0085, -.228), (-.017, -.224), (-.024, -.206), (-.021, -.190)]
    p.plate([(x * k, y * k) for x, y in jaw], .0070 * k, (0, 0, -.0035 * k), mat, bevel=.0012)


SP = [(-.011, .015), (.011, .015), (.021, 0), (.011, -.018), (.010, -.165), (.026, -.190), (.028, -.210), (.018, -.232), (-.018, -.232), (-.028, -.210), (-.026, -.190), (-.010, -.165), (-.011, -.018), (-.021, 0)]
for x, long in ((.70, .24), (.625, .20), (.56, .165)):
    outline([(a * long / .24 * 1.05, b * long / .24 * 1.02) for a, b in SP], x, .20)
    peg(pg, x, .20 + .002)
    if long == .24:
        wr_ = r.part("wrench", *on(PG, (x, PGY + .1985, .0400)), loose=True, turned=True, lm=0, grab=dict(name="Wrench", mass=.6, sounds=["metal_0", "metal_2"], home_after=90, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, -.20, 0], radius=.06))
        spanner(wr_, long)
    else:
        with into(pg, place((x, .1985, .0400))):
            spanner(pg, long)
# A hammer over two pegs.
outline([(-.020, .055), (.020, .055), (.020, -.255), (-.020, -.255)], .43, .19)
outline([(-.066, .055), (-.022, .055), (-.022, .010), (-.066, .018)], .43, .19)
outline([(.022, .055), (.066, .046), (.066, .018), (.022, .010)], .43, .19)
hm = r.part("hammer", *on(PG, (.43, PGY + .19, .052)), loose=True, turned=True, lm=0, grab=dict(name="Hammer", mass=.7, sounds=["metal_3", "wood_1"], home_after=90, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .03, 0], radius=.07))
hm.box((.028, .030, .025), (0, .032, 0), "steel", bevel=.004)
hm.lathe([(.0095, .012), (.0095, .034), (.0135, .038), (.0135, .052), (.0120, .055)], (0, .032, 0), "steel", 18, (0, 0, 90))
hm.mesh([(.012, .044, -.011), (.012, .020, -.011), (.012, .020, .011), (.012, .044, .011), (.040, .040, -.012), (.040, .022, -.012), (.040, .022, .012), (.040, .040, .012), (.064, .020, -.012), (.064, .015, -.012), (.064, .015, .012), (.064, .020, .012)],
        [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 8, 9, 5), (5, 9, 10, 6), (6, 10, 11, 7), (7, 11, 8, 4), (8, 11, 10, 9)], "steel")
hm.loft([[(x, y, z) for x, z in rrect(w, d, .007, 3)] for w, d, y in ((.021, .017, .050), (.021, .017, .010), (.022, .018, -.060), (.028, .022, -.130), (.026, .021, -.200), (.030, .024, -.238), (.024, .020, -.246))], "oak", colour="#e0b27c")
for s in (-1, 1):
    peg(pg, .43 + s * .021, .19 + .013, .068)
# Screwdrivers through a rail, a coil of flex, and a shape that nobody can account for.
pg.box((.250, .012, .036), (.18, .245, .042), "steel", bevel=.002)
for k, c in enumerate(("#a63a2c", "#c98f3c", "#2b4f6e", "#3f6f66")):
    x = .275 - k * .063
    pg.lathe([(.0, .092), (.010, .090), (.0135, .080), (.0125, .040), (.0140, .015), (.0100, .004), (.0065, 0), (.0065, -.004)], (x, .252, .044), "paint_gloss", 14, colour=c)
    pg.tube([(x, .250, .044), (x, .250 - .075 - .030 * (k % 3), .044)], .0032, "steel", seg=8)
for part_ in (round_(0, -.020, .052, .046, 20), round_(0, .052, .034, .032, 18), round_(-.018, .112, .0125, .040, 14, 8), round_(.018, .112, .0125, .040, 14, -8), round_(.052, -.036, .017, .016, 12)):
    outline(part_, .10, -.10)
peg(pg, .10, .02)
for k in range(5):
    ring = [(-.20 + math.cos(TAU * i / 26) * (.088 + .004 * k), .10 + math.sin(TAU * i / 26) * (.095 + .003 * k) - .018, .034 + .0065 * k + .003 * math.sin(i * .9 + k)) for i in range(27)]
    ring[-1] = ring[0]
    pg.tube(ring, .0040, "matte", seg=6, _smooth=True, colour="#d0701f")
for x in (-.225, -.175):
    peg(pg, x, .170, .080)
tp = r.part("tape_roll", *on(PG, (-.42, PGY + .118, .054)), loose=True, turned=True, lm=0, grab=dict(name="Tape", mass=.2, sounds=["zip_0", "rubber_1"], home_after=90))
tp.lathe([(.038, -.024), (.064, -.024), (.065, -.022), (.065, .022), (.064, .024), (.038, .024)], (0, 0, 0), "matte", 34, (90, 0, 0), caps=False, colour="#8f9699")
tp.lathe([(.0382, .0245), (.0362, .0245), (.0362, -.0245), (.0382, -.0245)], (0, 0, 0), "carton", 34, (90, 0, 0), caps=False)
peg(pg, -.42, .118 + .0325, .086)
printed(pg, 10, .200, .200, (-.655, .165, .0276))
printed(pg, 11, .200, .180, (-.655, -.028, .0276))
printed(pg, 15, .180, .180, (-.42, -.16, .0276), (0, 0, 2))
pg.box((.024, .010, .003), (-.655, .262, .0275), "steel", bevel=.001)

# A lamp clamped to the bench, for whoever stays late.
CL = BN @ place((-1.00, BT, .16), (0, 24, 0))
cl = r.part("bench_lamp", *on(CL, (0, 0, 0)), turned=True, lm=0, lamp=dict(bulb="bulb_warm", blow=4.5, light=dict(colour="#ffc98a", power=1.6, reach=3, at=[.10, .36, .30], bulb=.06)))
cl.lathe([(.075, 0), (.078, .004), (.078, .014), (.070, .022), (.016, .028), (.012, .040)], (0, 0, 0), "paint_gloss", 32, colour="#3f6f66")
a_, b_, c_ = Vector((0, .035, 0)), Vector((-.045, .315, -.040)), Vector((.055, .500, .140))
for p0, p1 in ((a_, b_), (b_, c_)):
    for s in (-1, 1):
        cl.tube([p0 + Vector((s * .009, 0, 0)), p1 + Vector((s * .009, 0, 0))], .0042, "steel", seg=8, ends="round")
for q in (a_, b_, c_):
    cl.cyl(.012, .030, (q.x + .015, q.y, q.z), "paint_gloss", seg=16, rot=(0, 0, 90), bevel=.002, colour="#3f6f66")
sh = Matrix.Translation(c_ + Vector((0, -.004, .012))) @ rotation((-28, 10, 0))
with into(cl, sh):
    cl.lathe([(.086, -.145), (.089, -.144), (.082, -.100), (.055, -.045), (.030, -.022), (.028, .010), (.020, .016), (0, .016)], (0, 0, 0), "paint_gloss", 32, caps=False, colour="#3f6f66")
    cl.lathe([(.086, -.145), (.079, -.100), (.052, -.048), (.026, -.026), (0, -.024)], (0, 0, 0), "white", 32, caps=False)
    cl.ball(.030, (0, -.088, 0), "bulb_warm", (1, 1.12, 1), 18)
    cl.cyl(.014, .040, (0, -.062, 0), "brass_dull", seg=14)
at, _ = on(CL @ sh, (0, -.18, 0))
r.light(at, "#ffcf98", .5, 2.6, bulb=.05)

# On the bench: a mug, a clipboard, a magnet dish.
mg = r.part("bench_mug", *on(BN, (-.02, BT + .0003, .50), (0, 140, 0)), loose=True, turned=True, lm=0, grab=dict(name="Mug", mass=.3, sounds=["mug_0", "china_0"], volume=.4, home_after=60))
furniture.mug(mg, (0, 0, 0), "paint_gloss", .095, .041, 0, "soil")
cbd = r.part("clipboard", *on(BN, (.36, BT + .0004, .44), (0, -14, 0)), loose=True, turned=True, lm=0, grab=dict(name="Clipboard", mass=.3, sounds=["page_0", "wood_3"], home_after=60))
cbd.prism(rrect(.230, .320, .010, 4), .0032, (0, 0, 0), "planks", bevel=.0008)
cbd.box((.210, .0016, .286), (.001, .0044, .010), "sheet_paper", (0, .8, 0), bevel=0)
printed(cbd, 7, .208, .280, (.001, .0068, .010), (-90, .8, 0))
cbd.box((.110, .004, .030), (0, .0070, -.138), "steel", bevel=.0015)
cbd.sweep([(-.006, 0), (.006, 0), (.004, .010), (-.004, .010)], [(-.045, .0085, -.142), (.045, .0085, -.142)], "steel")

# -- where one sits --------------------------------------------------------------------------------------------------------------------
CH = BN @ place((-.42, 0, 1.30), (0, 180 + 24, 0))
ch = r.part("swivel_chair", *on(CH, (0, 0, 0)), solid=True, turned=True, lm=0, seat=dict(at_local=[0, .485, .02], text="Sit"), touch=dict(sounds=["creak_0", "cloth_1"], volume=.3))
for i in range(5):
    a = TAU * i / 5 + .3
    d = Vector((math.sin(a), 0, math.cos(a)))
    ch.tube([d * .030 + Vector((0, .125, 0)), d * .17 + Vector((0, .110, 0)), d * .295 + Vector((0, .082, 0))], [.022, .0185, .0145], "matte", seg=12, ends="round", _smooth=True, colour=INK)
    castor(ch, d.x * .290, d.z * .290, .026, .034, .074, yaw=math.degrees(a) + 60)
ch.lathe([(.036, .095), (.038, .100), (.038, .150), (.027, .158), (.027, .275), (.020, .280), (.020, .395)], (0, 0, 0), "matte", 22, colour=INK)
ch.box((.20, .026, .22), (0, .400, 0), "matte", bevel=.006, colour=INK)
ch.tube([(.08, .400, .02), (.20, .400, .02), (.235, .394, .02)], .0055, "steel", seg=8, ends="round")
CLOTH = lambda q: tuple(c * (.9 + .25 * n3(q, 9)) for c in rgb("#7f5a3c"))
pad = lambda w, d, y, k: [(x, y + .012 * (z / .22) ** 2 * (1 if z < 0 else -1.2), z) for x, z in rrect(w, d, k, 6)]
ch.loft([pad(.40, .39, .412, .07), pad(.455, .445, .420, .085), pad(.465, .455, .445, .09), pad(.450, .440, .472, .09), pad(.37, .36, .485, .08), pad(.18, .18, .482, .05)], "soft", colour="#a8603a")
ch.loft([pad(.405, .395, .4105, .07), pad(.462, .452, .4165, .086), pad(.462, .452, .4215, .086)], "matte", soft=False, colour=INK)
ch.tube(bent([(0, .398, -.10), (0, .392, -.27), (0, .82, -.262)], .06, 6), .0145, "steel", seg=10, _smooth=True)
bk_ = lambda w, h, z, k: [(x, .765 + y, -.205 + z - .16 * x * x * -3.2 - .10 * y) for x, y in rrect(w, h, k, 6)]
ch.loft([bk_(.26, .17, .026, .06), bk_(.37, .265, .022, .085), bk_(.405, .300, .004, .10), bk_(.405, .300, -.012, .10), bk_(.36, .26, -.030, .085), bk_(.22, .14, -.034, .05)], "soft", colour="#a8603a")
ch.box((.090, .110, .014), (0, .770, -.2475), "matte", (6, 0, 0), bevel=.004, colour=INK)

# A round step, that holds still when it is stood on.
st = r.part("kick_step", (2.88, 0, 16.72), (0, 20, 0), solid=True, lm=.4, seat=dict(at_local=[0, .37, 0], yaw=170, text="Sit"), touch=dict(sounds=["metal_0", "hollow_0"], volume=.3))
st.lathe([(.200, .002), (.206, 0), (.208, .006), (.208, .046), (.202, .054), (.190, .060)], (0, 0, 0), "matte", 40, colour=RUBBER)
st.lathe([(.190, .056), (.186, .070), (.170, .196), (.172, .200), (.172, .206), (.160, .210), (.156, .216), (.142, .330), (.145, .336), (.145, .346)], (0, 0, 0), "paint_gloss", 40, colour="#8b3a2a")
st.lathe([(.145, .342), (.150, .344), (.151, .352), (.146, .358), (.132, .3585), (0, .3585)], (0, 0, 0), "matte", 40, caps=False, colour=RUBBER)
for rad in (.045, .075, .105, .130):
    st.lathe([(rad - .006, .3583), (rad - .004, .3605), (rad + .004, .3605), (rad + .006, .3583)], (0, 0, 0), "matte", 36, caps=False, colour="#34373a")

# -- and what makes the building go ------------------------------------------------------------------------------------------------------
TF = W(RETURN_R, 1.62)
tf = r.part("transformer", *on(TF, (0, 0, .03)), lm=.6, touch=dict(sounds=["metal_1", "spark"], volume=.3))
for x in (-.28, .28):
    tf.box((.060, .080, .48), (x, .040, .25), "tinwork", bevel=.004, colour="#4f5653")
tf.box((.74, .92, .50), (0, .540, .26), "tinwork", bevel=.006, segments=2, colour="#76827e")
tf.box((.70, .60, .010), (0, .600, .512), "tinwork", bevel=.004, colour="#84908c")
for y0 in (.120, .925):
    for k in range(4 if y0 < .5 else 2):
        tf.box((.60, .030, .016), (0, y0 + .020 + k * .036, .514), "tinwork", (28, 0, 0), bevel=.002, colour="#76827e")
tf.box((.80, .016, .56), (0, 1.007, .26), "tinwork", bevel=.004, colour="#84908c")
for x in (-.32, .32):
    for y in (.33, .87):
        screw(tf, (x, y, .517), .006)
tf.plate([(-.090, 0), (.090, 0), (0, .156)], .0022, (0, .60, .5172), "paint_gloss", colour="#1d1b18")
tf.plate([(-.076, .008), (.076, .008), (0, .140)], .0022, (0, .60, .5185), "paint_gloss", colour=YELLOW)
tf.plate([(.010, .108), (-.022, .062), (-.003, .062), (-.012, .024), (.022, .072), (.003, .072)], .0022, (0, .60, .5198), "paint_gloss", colour="#1d1b18")
tf.tube([(-.22, 1.010, .12), (-.22, 3.20, .12)], .022, "steel", seg=14)
tf.tube([(-.10, 1.010, .12), (-.10, 3.20, .12)], .022, "steel", seg=14)
for x in (-.22, -.10):
    tf.lathe([(.022, 0), (.034, 0), (.034, .016), (.026, .018), (.026, .040), (.022, .040)], (x, 1.0145, .12), "steel", 16, caps=False)
    tf.lathe([(.022, 0), (.026, 0), (.026, .028), (.034, .030), (.034, .046), (.022, .046)], (x, 3.15, .12), "steel", 16, caps=False)
tf.box((.34, .32, .20), (-.16, 3.35, .12), "tinwork", bevel=.005, colour="#8f9895")
block_on(RETURN_R, 1.62, (.80, 1.03, .56), .51, .29)
r.spot("sound", on(TF, (0, .6, .3))[0], name="transformer_hum", clip="loop_hum", volume=.10, reach=4.5, near=.7)
r.spot("sound", (DX, 2.9, 8.6), name="air", clip="loop_draught", volume=.07, reach=8, near=1.5)

# Tubes for the lights in the carton that they come in, and a mop's worth of spare tiles.
sp = r.part("spares", lm=.4)
with into(sp, W(RETURN_R, .62, 0, .045) @ place((0, 0, .17), (-6.5, 0, 0))):
    sp.box((.235, 1.24, .130), (0, .632, 0), "carton", bevel=.003, colour=(.93, .95, .97))
    sp.box((.241, .030, .136), (0, .86, 0), "paint_gloss", bevel=.001, colour="#2b5f73")
    sp.box((.241, .012, .136), (0, .828, 0), "paint_gloss", bevel=.001, colour="#c98f3c")
    printed(sp, 13, .150, .150, (0, 1.02, .0672))
    for k in range(3):
        for j in range(2):
            x, z = -.072 + k * .072, -.030 + j * .060
            sp.lathe([(.0190, 0), (.0190, .040 + .02 * ((k + j) % 3)), (.0170, .043 + .02 * ((k + j) % 3)), (0, .044 + .02 * ((k + j) % 3))], (x, 1.2515, z), "steel", 16)
            sp.lathe([(.0285, 0), (.0285, .003), (0, .0032)], (x, 1.2515, z), "black", 16, caps=False)

# Water, in a bottle upside down.
WC = W(RETURN_L, .56, 0, .03)
wc = r.part("water_cooler", *on(WC, (0, 0, 0)), lm=.5)
wc.box((.315, .955, .315), (0, .4775, .165), "paint_gloss", bevel=.014, segments=2, colour="#dcd6c4")
wc.box((.250, .170, .010), (0, .720, .3200), "matte", bevel=.004, colour="#4a4640")
wc.box((.230, .014, .090), (0, .625, .355), "matte", bevel=.004, colour="#4a4640")
for k in range(5):
    wc.box((.200, .003, .008), (0, .6330, .325 + k * .015), "steel", bevel=0)
for x in (-.05, .05):
    wc.lathe([(.013, 0), (.013, .034), (.010, .038), (0, .038)], (x, .745, .322), "paint_gloss", 16, (90, 0, 0), colour="#efece2")
    wc.lathe([(.007, 0), (.009, .004), (.010, .034)], (x, .706, .348), "paint_gloss", 14, colour="#efece2")
    wc.box((.020, .010, .044), (x, .762, .352), "paint_gloss", (14, 0, 0), bevel=.003, colour="#a63a2c" if x > 0 else "#2b4f6e")
wc.lathe([(.125, 0), (.135, .004), (.135, .024), (.112, .034), (.036, .031), (.031, .022), (.031, 0)], (0, .953, .165), "paint_gloss", 32, caps=False, colour="#dcd6c4")
bt = r.part("water_bottle", *on(WC, (0, .955, .165)), loose=True, lm=0, touch=dict(sounds=["plunge_0", "plunge_1"], volume=.35, burst="bubbles", count=6))
bt.lathe([(.028, .012), (.028, .040), (.050, .062), (.110, .100), (.133, .130), (.135, .190), (.129, .198), (.129, .206), (.135, .214), (.135, .275), (.129, .283), (.129, .291), (.135, .299), (.135, .375), (.122, .396), (.090, .402), (.060, .392), (0, .388)], (0, 0, 0), "bottle", 36, caps=False)
with into(wc, place((.195, .80, .165))):
    wc.lathe([(.040, 0), (.043, .004), (.043, .300), (.040, .304), (0, .304)], (0, 0, 0), "paint_gloss", 22, colour="#c9c3b2")
    wc.lathe([(.036, -.022), (.031, .020)][::1], (0, -.004, 0), "sheet_paper", 22)
    for y in (.06, .24):
        wc.box((.034, .020, .030), (-.036, y, 0), "steel", bevel=.002)
block_on(RETURN_L, .56, (.32, 1.3, .32), .65, .19)

# Lockers for three people. One does not shut.
LK = W(BENCH, 4.42)
lk = r.part("lockers", *on(LK, (0, 0, .012)), lm=.6)
LT = "#5f8a80"
lk.box((.93, .098, .36), (0, .050, .185), "tinwork", bevel=.004, colour="#3a4442")
for x in (-.465, -.155, .155, .465):
    lk.box((.012, 1.70, .381), (x, .950, .1940), "tinwork", bevel=.002, colour=LT)
lk.box((.918, 1.70, .010), (0, .950, .006), "tinwork", bevel=0, colour="#4d7269")
for y in (.105, 1.795):
    lk.box((.950, .014, .386), (0, y, .1935), "tinwork", bevel=.002, colour=LT)
lk.box((.299, .010, .36), (0, 1.480, .190), "tinwork", bevel=.002, colour=LT)
lk.box((.230, .110, .150), (.015, 1.5405, .20), "paint_gloss", bevel=.012, segments=2, colour="#b8584a")          # somebody's lunch
lk.tube(bent([(-.045, 1.595, .20), (-.045, 1.625, .20), (.075, 1.625, .20), (.075, 1.595, .20)], .012), .0050, "steel", seg=8)
printed(lk, 1, .120, .120, (-.02, 1.30, .0122), (0, 0, 4))
for s in (-1, 1):
    lk.tube(bent([(s * .06, 1.40, .010), (s * .06, 1.395, .045), (s * .06, 1.415, .052)], .008, 3), .003, "steel", seg=6, ends="round")
coat = [(-.115, 0), (.115, 0)]
lk.sheet(lambda u, v: ((v - .5) * (.13 + .13 * min(1, (1 - u) * 1.8)), 1.405 - (1 - u) * .74, .052 + .028 * math.sin(v * 15 + (1 - u) * 2) * (.25 + (1 - u)) + .018 * math.sin(v * math.pi)), 16, 22, "soft", thick=.007, soft_to=80, colour=lambda q: tuple(c * (.85 + .3 * n3(q, 6)) for c in rgb("#c9762e")))


def locker_door(p, x0):
    """A door from its hinges at x0, .306 wide to its right as the wall runs."""
    x = x0 + .1515
    p.box((.300, 1.672, .014), (x, 0, 0), "tinwork", bevel=.003, colour=LT)
    for y0 in (.62, -.72):
        for k in range(5):
            p.box((.150, .020, .010), (x, y0 + k * .030, .0075), "tinwork", (26, 0, 0), bevel=.001, colour="#547c72")
    p.box((.050, .130, .008), (x + .108, .02, .0090), "steel", bevel=.003)
    p.box((.016, .060, .018), (x + .108, .02, .0190), "steel", bevel=.005, segments=2)
    p.box((.070, .030, .004), (x, .50, .0085), "steel", bevel=.001)
    p.box((.060, .020, .002), (x, .50, .0110), "sheet_paper", bevel=0)
    for y in (-.62, 0, .62):
        p.cyl(.006, .070, (x0 + .002, y - .035, .0035), "steel", seg=8)


with into(lk, place((0, .950, .3945))):
    for x0 in (-.4615, .1585):
        locker_door(lk, x0)
ld = r.part("locker_door", *on(LK, (-.1515, .950, .4065), (0, -24, 0)), turned=True, loose=True, lm=0, hinge=dict(open=-72, axis="y", seconds=.6, text="Open", sound="metal_2", shuts="metal_0"))
locker_door(ld, 0)
block_on(BENCH, 4.42, (.94, 1.80, .40), .90, .21)

# -- things to bump into -----------------------------------------------------------------------------------------------------------------
block_on(BENCH, 2.52, (2.30, .89, .75), .445, .385)
block_on(RIGHT, 8.93, (1.22, .60, .62), .30, .345)
block_on(LEFT, 3.93, (.64, .32, .64), .16, .33)
r.collider((.40, .42, .30), (BX, .21, BZ), (0, BYAW, 0))
r.collider((.42, .40, .46), *on(FB, (0, .20, .03), (0, 28, 0)))

# -- people, light and air ----------------------------------------------------------------------------------------------------------------
furniture.home_mat(r, (-.1, .001, .72), 0, "velvet_green", "brass_dull")
r.spawn((-.02, 0, 1.2), 0)
r.spot("lock", *on(W(RIGHT, .60), (0, 1.20, 0)))
r.spot("bunny", (-1.98, .01, 9.10), (0, 110, 0))
r.spot("probe", (0, 1.55, 6.1), size=[3.4, 3.6, 12.6], centre=[0, .2, 0])
r.spot("probe", (.55, 1.55, 14.9), name="probe_nook", size=[7.4, 3.7, 5.8], centre=[0, .25, 0])
r.air(ambient="#8d877a", bounds=((.55, 1.75, 8.9), (8.4, 4.1, 19.0)))
# The board has a light of its own, thrown on it from the reflector over it.
at, rot = on(WB, (0, 2.62, 1.30), (0, 180, 0))
r.light(at, "#fff8f0", 1.6, 5, kind="spot", rot=(34, yaw_of(FAR) + 180, 0), angle=105, bulb=.3)
r.light(on(CB, (0, 2.35, 1.0))[0], "#fff2e0", 1.6, 3.5, bulb=.2)
r.save()
