"""What every piece of the bunker is made with: the room itself, its materials, and the shapes that armour and concrete need and the
kit has not got. Metres from the middle of the front door, as everywhere; the floor of the garage is G lower."""
import math
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "lib"))
import bmesh
from kit import Part, Room, mix, place, rgb, through
from mathutils import Matrix, Vector, noise

r = Room("Bunker", seed=77, finest=.013, tidy=True)
PICTURES = bool(os.environ.get("BUNKER_PICTURES"))         # the look draws ashes and splinters beside what is whole. With this set they are out of the way
rng = r.random
TAU = math.tau
UP = Vector((0, 1, 0))
sin, cos = math.sin, math.cos
V = lambda *a: Vector(a[0] if len(a) == 1 else a)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0, b=1: max(a, min(b, x))
G = -2.6


def smooth(k):
    k = clamp(k)
    return k * k * (3 - 2 * k)


n3 = lambda q, k=1.0, o=0.0: noise.noise(Vector((q[0] * k + o, q[1] * k + o * .7, q[2] * k - o)))
grey = lambda k: (k, k, k)
times = lambda a, k: tuple(x * k for x in rgb(a))

# -- thrift ---------------------------------------------------------------------------------------------------------------------
# There is a lot in here, and only so many triangles. What hands take is drawn finely. For the rest, a bar that is thinner than a finger
# has fewer sides, and an edge that nobody can see to be round is left square.
_part, _box, _tube = r.part, Part.box, Part.tube


def part_(name, at=(0, 0, 0), rot=(0, 0, 0), **words):
    words.setdefault("finest", .0125 if words.keys() & {"grab", "edible"} else .026)
    return _part(name, at, rot, **words)


def box_(self, size, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=.01, segments=1, **kw):
    fine = self.finest and self.finest < .013
    if bevel <= (.0022 if fine else .0055) or min(size) < (.006 if fine else .014):
        bevel = 0
    return _box(self, size, at, mat, rot, bevel, segments if fine else min(segments, 2), **kw)


def tube_thrift(self, points, rad, mat="ivory", seg=None, **kw):
    if self.finest:
        big = max(rad) if isinstance(rad, (list, tuple)) else rad
        seg = max(4, min(seg or 24, round(TAU * big / (self.finest * .72))))
    return _tube(self, points, rad, mat, seg, **kw)


r.part, Part.box, Part.tube = part_, box_, tube_thrift

# -- what it is made of ------------------------------------------------------------------------------------------------
r.mat("cast", "#ffffff", tex="cast", tile=2.4, gloss=.22, relief=1)
r.mat("slab", "#ffffff", tex="slab", tile=3.0, gloss=.42, relief=.8)
r.mat("armour", "#ffffff", tex="armour_big", tile=3.4, gloss=.30, relief=.9)
r.mat("enamel", "#ffffff", tex="enamel", tile=1.2, gloss=.46, relief=.9)
r.mat("bare_metal", "#ffffff", tex="bare", tile=.45, metal=.75, gloss=.52, relief=.9)
r.mat("tyre", "#ffffff", tex="tyre", tile=.35, gloss=.22, relief=.9)
r.mat("hide", "#ffffff", tex="hide", tile=.5, gloss=.36, relief=.9)
r.mat("wool", "#ffffff", tex="wool", tile=.8, gloss=.05, wrap=.5, relief=1)
r.mat("carton", "#ffffff", tex="carton", tile=.6, gloss=.10, relief=.8)
r.mat("road_paint", "#ffffff", tex="lines_cut", tile=1.0, cutout=.5, gloss=.25, relief=False)
r.mat("prints", "#ffffff", tex="prints_cut", cutout=.5, gloss=.22, relief=False)
r.mat("standing_wet", "#000000", shader="Glass", tex="wet", alpha=0, gloss=.93, props={"_Shine": .5})
r.mat("standing_water", "#ffffff", tex="mirror_cut", cutout=.5, metal=.92, gloss=.965, relief=False)
r.mat("oil_stain", "#000000", shader="Glass", tex="oil", alpha=0, gloss=.7, props={"_Shine": .5})
r.mat("thick_glass", "#24302d", shader="Glass", alpha=.05, gloss=.96)
r.mat("thick_glass_cracked", "#bfe6da", shader="Glass", tex="cracks", alpha=.12, gloss=.9)
r.mat("screen_light", "#0a0f0e", gloss=.75, glow="#7dffd8", power=.92, glowtex="screens_x")
r.mat("street_light", "#000000", gloss=0, glow="#ffffff", power=.95, glowtex="street_x")
r.mat("phosphor", "#cfeee4", glow="#7dffd8", power=.95, gloss=.5)
r.mat("sodium", "#ffe2bd", glow="#ff9a3e", power=.98, gloss=.5)
r.mat("violet_tube", "#d9ccf2", glow="#a26bff", power=1.0, gloss=.5)
r.mat("hot_tube", "#f2c6dc", glow="#ff2f92", power=1.0, gloss=.5)
r.mat("cold_tube", "#c2e6f2", glow="#27cdff", power=.98, gloss=.5)
r.mat("hologram", "#0a2630", shader="Glass", tex="holo", tile=.16, alpha=.02, gloss=.2, glow="#27cdff", power=.34, props={"_Shine": 0})
r.mat("moulded", "#ffffff", gloss=.42)
r.mat("glass_green", "#3f8f5e", shader="Glass", alpha=.42, gloss=.95)
r.mat("tarmac", "#5d6460", tex="slab", tile=2.2, gloss=.72, relief=1)
r.mat("puddle_water", "#3b5f58", shader="Water", alpha=.30, props={"_Deep": "#0b1a18@0.7"})
r.mat("puddle_frozen", "#cfeee6", shader="Glass", alpha=.62, gloss=.8)
r.mat("oilskin", "#ffffff", gloss=.40, twosided=True)          # one skin with two sides: the raincoat, which one can look into
r.mat("jar_glass", "#cfe6dc", shader="Glass", alpha=.15, gloss=.95)
r.mat("torch_flame", "#16308a", shader="Glass", alpha=.05, gloss=.1, glow="#3f86ff*2", power=1.0, props={"_Shine": 0})
r.mat("knit", "#ffffff", tex="knit", tile=.05, gloss=.04, wrap=.5, relief=1)

# Paints. White enamel is about .7, so these are what one sees.
GREEN, DARK, CREAM, ORANGE, RUST = "#6f7d70", "#33393a", "#c9c3ae", "#d8742a", "#7a4a2e"
INK, BLACKISH = "#23282a", "#17191a"


# -- frames ------------------------------------------------------------------------------------------------------------------
def frame(at, rot=(0, 0, 0)):
    m = place(at, rot)
    return m, lambda x, y, z: tuple(m @ Vector((x, y, z)))


def on(m, at, rot=(0, 0, 0)):
    """Where and how a part of its own goes that is thought of in the space m."""
    q = m @ place(at, rot)
    return tuple(q.translation), turn_of(q)


def spare(name, at, rot=(0, 0, 0), **words):
    """A part that is there only after something has happened to another."""
    return r.part(name, (at[0], at[1] - (60 if PICTURES else 0), at[2]), rot, loose=True, turned=True, **words)


def ash(at, across, seed, name):      # cloth and paper, both of them: rags, no sticks
    import furniture
    return furniture.ash(r, (at[0], at[1] - (60 if PICTURES else 0), at[2]), across, seed, name, wood=False)


def yaw_of(d):
    """Which way something faces that looks along d."""
    return math.degrees(math.atan2(d[0], d[2]))


def turn_of(m):
    """The three angles of the kit for a matrix."""
    e = m.to_3x3().normalized()
    x = math.asin(clamp(-e[1][2], -1, 1))
    return tuple(math.degrees(a) for a in (x, math.atan2(e[0][2], e[2][2]), math.atan2(e[1][0], e[1][1])))


def facing(n, up=UP):
    """A frame whose z is n and whose y is as near to up as that allows."""
    z = Vector(n).normalized()
    x = Vector(up).cross(z)
    x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0))
    return Matrix((x, z.cross(x), z)).transposed()


def about(at, n, up=UP):
    return Matrix.Translation(Vector(at)) @ facing(n, up).to_4x4()


# -- shapes ------------------------------------------------------------------------------------------------------------------
def normal_of(pts):
    pts = [Vector(q) for q in pts]
    return sum((a.cross(b) for a, b in zip(pts, pts[1:] + pts[:1])), Vector()).normalized()


def inset(pts, k):
    """The same flat shape, k smaller on every side."""
    pts = [Vector(q) for q in pts]
    n, out = normal_of(pts), []
    for i, q in enumerate(pts):
        a, b = (q - pts[i - 1]).normalized(), (pts[(i + 1) % len(pts)] - q).normalized()
        u, v = n.cross(a), n.cross(b)
        out.append(q + (u + v) / max(.3, 1 + u.dot(v)) * k)
    return out


def plate(p, pts, thick, mat, bevel=.006, colour=None, segments=1, out=None, **kw):
    """A flat piece with any outline in space. The points are on its face; it is as thick as said behind that. out: roughly where the face looks."""
    pts = [Vector(q) for q in pts]
    n = normal_of(pts)
    if out is not None and n.dot(Vector(out)) < 0:
        pts, n = pts[::-1], -n
    b = bmesh.new()
    top = [b.verts.new(q) for q in pts]
    low = [b.verts.new(q - n * thick) for q in pts]
    m = len(pts)
    b.faces.new(top)
    b.faces.new(low[::-1])
    for i in range(m):
        j = (i + 1) % m
        b.faces.new([low[i], low[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    if bevel:
        p._round_edges(b, min(bevel, thick * .45), segments)
    return p._take(b, mat, Matrix(), colour=colour, **kw)


def ring_plate(p, outline, hole, m, thick, mat, bevel=.004, colour=None, uv="box", **kw):
    """A flat piece in the xy of a frame m with a hole of any shape in it, thick towards -z."""
    from mathutils.geometry import tessellate_polygon
    out = [Vector((*q, 0)) for q in outline]
    inn = [Vector((*q, 0)) for q in hole]
    area = lambda c: sum(a.x * b.y - b.x * a.y for a, b in zip(c, c[1:] + c[:1]))
    out = out if area(out) > 0 else out[::-1]
    inn = inn if area(inn) < 0 else inn[::-1]
    b = bmesh.new()
    flat = b.faces.layers.int.new("flat")

    def inset(c, k):
        res = []
        for i in range(len(c)):
            d0, d1 = (c[i] - c[i - 1]).normalized(), (c[(i + 1) % len(c)] - c[i]).normalized()
            a, e = Vector((-d0.y, d0.x, 0)), Vector((-d1.y, d1.x, 0))
            res.append(c[i] + (a + e) / max(.35, 1 + a.dot(e)) * k)
        return res
    rows = []
    for c in (out, inn):
        rows.append([[b.verts.new(q + Vector((0, 0, z))) for q in inset(c, k)] for k, z in ((bevel, -thick), (0, -thick + bevel), (0, -bevel), (bevel, 0))])
    for loops in rows:
        for lo, hi, kind in zip(loops, loops[1:], (2, 1, 2)):
            for i in range(len(lo)):
                j = (i + 1) % len(lo)
                b.faces.new([lo[i], lo[j], hi[j], hi[i]])[flat] = kind
    for k, turn in ((3, 1), (0, -1)):
        both = rows[0][k] + rows[1][k]
        for t in tessellate_polygon([[v.co for v in rows[0][k]], [v.co for v in rows[1][k]]]):
            tri = [both[i] for i in t]
            f = b.faces.new(tri)
            f.normal_update()
            if f.normal.z * turn < 0:
                f.normal_flip()
            f[flat] = 1
    b.normal_update()
    return p._take(b, mat, m, colour=colour, uv=uv, **kw)


def weld(p, pts, rad=.010, mat="armour", colour=None, seg=4, step=.05):
    """A bead along a join, no two centimetres of it the same."""
    line = []
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, round((b - a).length / step / 1.8))
        line += [a.lerp(b, i / n) for i in range(n)]
    line.append(Vector(pts[-1]))
    return _tube(p, line, [rad * (1 + .22 * n3(q, 31, 2)) for q in line], mat, seg, _smooth=True, colour=colour)


def stand(n):
    """The turn that lays the upright axis of a lathe along n."""
    return turn_of(about((0, 0, 0), n) @ Matrix.Rotation(math.pi / 2, 4, "X"))


def spread(a, b, c, d, nu, nv):
    """The corners of the pieces that a four-sided face falls into: rows from a-b to d-c."""
    q = lambda u, v: Vector(a).lerp(Vector(b), u).lerp(Vector(d).lerp(Vector(c), u), v)
    return [[q(i / nu, j / nv), q((i + 1) / nu, j / nv), q((i + 1) / nu, (j + 1) / nv), q(i / nu, (j + 1) / nv)] for j in range(nv) for i in range(nu)]


def inward(p, faces, mat, middle, colour=None):
    """The inside of a hollow: flat faces that all look at its middle."""
    for f in faces:
        f = [Vector(q) for q in f]
        n = normal_of(f)
        if n.dot(Vector(middle) - sum(f, Vector()) / len(f)) < 0:
            f = f[::-1]
        b = bmesh.new()
        b.faces.new([b.verts.new(q) for q in f])
        p._take(b, mat, Matrix(), colour=colour)


def rub_edges(p, mat, narrow=.014, by=1.45, scale=5):
    """Paint wears off along edges first: the narrow faces that round an edge are made paler, here and there."""
    if p.col is None or mat not in p.slots:
        return
    slot = p.slots.index(mat)
    for f in p.bm.faces:
        if f.material_index == slot and len(f.edges) < 5 and min(e.calc_length() for e in f.edges) < narrow:
            for l in f.loops:
                k = lerp(1, by, smooth(.5 + 1.3 * n3(l.vert.co, scale, 5)))
                l[p.col] = tuple(x * k for x in l[p.col][:3]) + (l[p.col][3],)


def bolt(p, at, n, rad=.016, mat="bare_metal", colour=None, washer=True, high=.65):
    """A head with six sides on a washer, on a surface that looks along n."""
    m = about(at, n) @ Matrix.Rotation(math.pi / 2, 4, "X")
    e = turn_of(m)
    if washer and rad > .0125:
        p.lathe([(rad * 1.5, -.002), (rad * .9, rad * .26)], tuple(at), mat, 8, e, caps=False, colour=colour)
    p.lathe([(rad, -.002), (rad * .94, rad * (high + .1)), (0, rad * (high + .16))], tuple(at), mat, 6, e, caps=False, colour=colour, facets=True)


def bolts(p, a, b, count, n, rad=.016, mat="bare_metal", colour=None, ends=True, **kw):
    a, b = Vector(a), Vector(b)
    for i in range(count):
        bolt(p, a.lerp(b, i / (count - 1) if ends and count > 1 else (i + .5) / count), n, rad, mat, colour, **kw)


def rounded(outline, times_=2, k=.22):
    pts = [Vector(q) for q in outline]
    for _ in range(times_):
        pts = [q for a, b in zip(pts, pts[1:] + pts[:1]) for q in (a.lerp(b, k), a.lerp(b, 1 - k))]
    return [tuple(q) for q in pts]


def corners(w, h, rad, n=4):
    """A rectangle with round corners, about its middle, anticlockwise."""
    out = []
    for cx, cy, a0 in ((w / 2 - rad, h / 2 - rad, 0), (-w / 2 + rad, h / 2 - rad, 90), (-w / 2 + rad, -h / 2 + rad, 180), (w / 2 - rad, -h / 2 + rad, 270)):
        out += [(cx + rad * cos(math.radians(a0 + 90 * i / n)), cy + rad * sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return out


def hang(a, b, sag, n=9):
    """Places along something that hangs between two."""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - UP * sag * 4 * (i / n) * (1 - i / n) for i in range(n + 1)]


def cable(p, pts, rad=.008, colour="#16181a", mat="moulded", seg=6, steps=4, **kw):
    return p.curve(pts, rad, mat, seg=seg, steps=steps, colour=colour, **kw)


# -- what hands hold ---------------------------------------------------------------------------------------------------------
# Paint, china and plastic are smooth at this size, so they are "paint_gloss" and "moulded". "enamel" is for what is as large as a door.
GLAZE = .72                                      # and as "enamel" darkens a colour and those do not, they get less of it
glaze = lambda c, k=GLAZE: times(c, k)


class finely:
    """While it lasts, a part is drawn for eyes that are 30 cm away. k: the shortest facet, in metres."""
    def __init__(self, p, k=.0098):
        self.p, self.k = p, k

    def __enter__(self):
        self.was, self.p.finest = self.p.finest, self.k
        return self.p

    def __exit__(self, *_):
        self.p.finest = self.was


def strap(p, pts, wide, thick, side, mat, colour=None, steps=4, n=8, square=.7, **kw):
    """A band along a smooth line, wide along side: the handle of a mug, a trigger, an ear. wide and thick: numbers, or one for each point."""
    many = lambda q: [q] * len(pts) if isinstance(q, (int, float)) else list(q)
    line, w = through(pts, many(wide), steps)
    _, t = through(pts, many(thick), steps)
    side, rings = Vector(side).normalized(), []
    pw = lambda q: math.copysign(abs(q) ** square, q)
    for i, q in enumerate(line):
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        s = (side - d * side.dot(d)).normalized()
        up = d.cross(s)
        rings.append([tuple(q + s * pw(cos(TAU * (k + .5) / n)) * w[i] / 2 + up * pw(sin(TAU * (k + .5) / n)) * t[i] / 2) for k in range(n)])
    return p.loft(rings, mat, colour=colour, **kw)


def turned(p, profile, at, mat, seg, rot=(0, 0, 0), steps=3, **kw):
    """A lathe through a smooth line."""
    pts = through([(a, b, 0) for a, b in profile], 0, steps)[0]
    return p.lathe([(max(0, q.x), q.y) for q in pts], at, mat, seg, rot, caps=False, **kw)


def eased(pts, bend=8, far=1.4, steps=14):
    """A smooth line through these, with points only where it bends, or nothing has been for a while."""
    line = through(pts, 0, steps)[0]
    out, way, since = [line[0]], (line[1] - line[0]).normalized(), 0
    for i in range(1, len(line) - 1):
        since += (line[i] - line[i - 1]).length
        d = (line[i + 1] - line[i]).normalized()
        if way.angle(d, 0) > math.radians(bend) or since > far:
            out.append(line[i])
            way, since = d, 0
    return out + [line[-1]]


def cup(p, at, h, rad, yaw=0, drink=None, colour="#e9e4d6", foot="#8d7a63", rim=None, seg=26):
    """A mug that somebody threw: a foot without glaze, a wall that thins to its rim, a handle pulled flat. yaw: where the handle is."""
    x, y, z = at
    tone = lambda q: rgb(foot) if q[1] < y + .0034 else rgb(rim) if rim and q[1] > y + h - .0042 else rgb(colour)
    p.lathe([(0, .0030), (rad * .70, .0004), (rad * .78, .0004), (rad * .80, .0036), (rad * .93, .0100), (rad, h * .30), (rad * .998, h - .0045), (rad * .995, h - .0036), (rad * .960, h),
             (rad * .920, h - .0040), (rad * .900, h * .22), (rad * .72, h * .080), (0, h * .068)], at, "paint_gloss", seg, caps=False, colour=tone)
    a = math.radians(yaw)
    d = lambda k, yy: V(x + sin(a) * k, y + yy, z + cos(a) * k)
    strap(p, [d(rad * .95, h * .785), d(rad * 1.22, h * .845), d(rad * 1.60, h * .765), d(rad * 1.74, h * .55), d(rad * 1.58, h * .345), d(rad * 1.25, h * .235), d(rad * .95, h * .215)],
          [.0185, .0135, .0120, .0115, .0115, .0120, .0165], [.0100, .0072, .0062, .0058, .0060, .0070, .0100], (cos(a), 0, -sin(a)), "paint_gloss", colour, 2, 6)
    if drink:
        p.lathe([(rad * .918, h * .800), (rad * .87, h * .790), (0, h * .790)], at, "paint_gloss", seg, caps=False, colour=drink)


def glass_jar(p, at, h, rad, seg=26, mat="jar_glass", walls=True):
    """A jar with walls, a thick bottom and a neck for its lid. walls: not on a shelf, where nobody can tell."""
    if not walls:
        p.lathe([(0, .0), (rad * .94, .0), (rad, .0060), (rad, h * .77), (rad * .955, h * .855), (rad * .83, h * .93), (rad * .83, h * .97)], at, mat, seg, caps=False)
        return
    p.lathe([(0, .0020), (rad * .90, .0), (rad, .0060), (rad, h * .77), (rad * .955, h * .855), (rad * .83, h * .925), (rad * .83, h), (rad * .77, h),
             (rad * .77, h * .92), (rad * .93, h * .78), (rad * .93, .0120), (0, .0070)], at, mat, seg, caps=False)


def screw_lid(p, at, rad, h, colour, seg=30, ribs=0):
    """A screw cap: a rolled skirt, ribs for the fingers, a top that is pressed in."""
    c = colour
    if ribs:
        ring = lambda y, k: [(k * (1 - (.03 if i % 2 else 0)) * rad * cos(TAU * i / ribs) + at[0], at[1] + y, k * (1 - (.03 if i % 2 else 0)) * rad * sin(TAU * i / ribs) + at[2]) for i in range(ribs)]
        p.loft([ring(0, .97), ring(h * .08, 1), ring(h * .86, 1), ring(h, .93)], "paint_gloss", soft=False, colour=c)
    else:
        p.lathe([(0, h * .12), (rad * .90, 0), (rad * 1.015, h * .02), (rad * 1.015, h * .13), (rad * .985, h * .17), (rad * .98, h * .90), (rad * .93, h), (rad * .87, h), (rad * .84, h * .93), (0, h * .93)], at, "paint_gloss", seg, caps=False, colour=c)


def flagon(p, at, h, mat, rad=.034, label=CREAM, stripe=ORANGE, cap=CREAM, holds=None, seg=26):
    """A bottle: a heel, shoulders, a lip, a cap that has been screwed; a paper round it, and what is in it."""
    x, y, z = at
    p.lathe([(0, h * .015), (rad * .88, 0), (rad, h * .025), (rad, h * .54), (rad * .97, h * .60), (rad * .86, h * .665), (rad * .60, h * .745), (rad * .42, h * .82), (rad * .37, h * .905),
             (rad * .46, h * .908), (rad * .46, h * .925), (0, h * .930)], at, mat, seg, caps=False)
    if holds:                                    # full to the shoulder: it is what gives a dark bottle its colour
        p.lathe([(0, h * .025), (rad * .93, h * .035), (rad * .93, h * .54), (rad * .89, h * .60), (rad * .74, h * .68), (0, h * .68)], at, "paint_gloss", seg, caps=False, colour=holds)
    p.lathe([(rad * .40, h * .930), (rad * .53, h * .930), (rad * .53, h * .945), (rad * .50, h * .949), (rad * .50, h * .990), (rad * .45, h), (0, h)], at, "paint_gloss", 20, caps=False, colour=cap)
    if label:
        e = rad + .0014
        for a, b, c in ((.17, .205, stripe), (.205, .40, label), (.40, .415, stripe)):
            p.lathe([(e, h * a), (e, h * b)], at, "paint_gloss", seg, caps=False, colour=c)


def crumbs(p, at, k, mat="soil", colour=None, own=rng):
    """A lump of earth, half sunk."""
    q = [V(at) + V(*d) * k * own.uniform(.7, 1.3) for d in ((1, -.4, 0), (-.5, -.4, .87), (-.5, -.4, -.87), (0, .8, 0))]
    p.mesh([tuple(v) for v in q], [(0, 3, 1), (1, 3, 2), (2, 3, 0)], mat, closed=False, colour=colour)


def lie_flat(p, at, w, d, mat, yaw=0, cell=(0, 0, 1, 1), lift=.004, colour=None, cuts=1):
    """A picture on the floor. at: its middle."""
    m = place(at, (0, yaw, 0))
    u0, v0, u1, v1 = cell
    return p.sheet(lambda u, v: m @ Vector(((u - .5) * w, lift, (v - .5) * d)), cuts, cuts, mat, uv_scale=(u1 - u0, v1 - v0), uv_at=(u0, v0), colour=colour)


# The cells of the pictures: stickers and posters, and what is on the screens.
STICKER = [((k % 4) / 4 + .004, 1 - .5 - (k // 4 + 1) / 4 + .004, (k % 4 + 1) / 4 - .004, 1 - .5 - (k // 4) / 4 - .004) for k in range(8)]
POSTER = [((k * 341 + 3) / 1024, .5 + .006, (k * 341 + 337) / 1024, 1 - .003) for k in range(3)]
SCREEN = [((k % 4) / 4 + .003, 1 - (k // 4 + 1) / 2 + .003, (k % 4 + 1) / 4 - .003, 1 - (k // 4) / 2 - .003) for k in range(8)]


def sticker(p, k, m, size, turn=0.0, lift=.004, tall=None):
    """Sticker k flat on the xy of a frame, seen from its +z."""
    q = m @ Matrix.Translation((0, 0, lift)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    p.card(size, tall or size, tuple(q.translation), "prints", turn_of(q), uv_box=STICKER[k])


def worn(base, scale=1.6, low=.82, high=1.12, seed=0.0, dirt=None, floor=None, reach=.6):
    """A colour that is not the same all over; and dirtier near the floor, if one is given."""
    c = Vector(rgb(base))

    def tone(q):
        k = lerp(low, high, .5 + .9 * n3(q, scale, seed + 3.1))
        out = c * k
        if floor is not None:
            f = smooth(1 - (q[1] - floor) / reach) * (.55 + .6 * n3(q, 2.3, seed))
            out = out.lerp(Vector(rgb(dirt or "#8a7658")), clamp(f, 0, .8))
        return tuple(out)
    return tone
