"""Kulvar's burrow: two low rooms dug into a hill, and one round window looking out over the rest of it.

Nothing here is a wall and a ceiling. Each room is a Hull: a line down its middle and a section that is all one curve, floor to
floor. Everything that lies on it (panelling, ribs, tiles, shelves) is measured along it, and every opening is cut where a
straight tunnel would really come through. Whoever lives here is a rabbit, and has the joinery to prove it."""
import json
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
import horizon
import kit
from kit import Room, mix, place, through
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from usagi import bunny

r = Room("Burrow", seed=108, finest=.016, tidy=True)


def plainly():
    """There are two rooms full of small things here. Nobody counts the sides of a knob, so it is not given many."""
    P, lathe, tube, ball, box = kit.Part, kit.Part.lathe, kit.Part.tube, kit.Part.ball, kit.Part.box
    few = lambda rad, seg, steps: min(seg or 99, next(n for top, n in steps if rad < top))
    big = lambda scale: scale if isinstance(scale, (int, float)) else max(scale)

    def lathe_(self, profile, at=(0, 0, 0), mat="ivory", seg=None, rot=(0, 0, 0), caps=True, scale=1, **k):
        seg = few(max(q[0] for q in profile) * big(scale), seg, ((.012, 7), (.020, 8), (.036, 14), (.06, 18), (.10, 22), (.17, 28), (.30, 40), (99, 56)))
        return lathe(self, profile, at, mat, seg, rot, caps, scale, **k)

    def tube_(self, points, r, mat="ivory", seg=None, caps=True, ends="flat", _smooth=False, **k):
        rad = r if isinstance(r, (int, float)) else max(r)
        return tube(self, points, r, mat, few(rad, seg, ((.0045, 5), (.0095, 6), (.014, 7), (.024, 9), (.045, 11), (99, 16))), caps, ends if rad > .008 else "flat", _smooth, **k)

    def ball_(self, r, at=(0, 0, 0), mat="ivory", scale=(1, 1, 1), seg=None, *a, **k):
        return ball(self, r, at, mat, scale, few(r * big(scale), seg, ((.008, 3), (.03, 8), (.05, 10), (99, 40))), *a, **k)

    def box_(self, size, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=.01, *a, **k):
        return box(self, size, at, mat, rot, bevel if bevel > .003 and min(size) > .007 else 0, *a, **k)
    P.lathe, P.tube, P.ball, P.box = lathe_, tube_, ball_, box_


plainly()
rng = r.random
own = random.Random(5)
kit.GRAIN["veneer"] = "v"

SKY = horizon.linear("#e6dfc8", .95)
r.mat("sky_hill", shader="Sky", props={"_Top": "#4f8fc4*1.0", "_Middle": "#a5cde0*1.05", "_Low": "#e6dfc8*0.95", "_Curve": 1.1, "_BakeBoost": 1.25,
                                       "_Clouds": "#fffaf0*1.0@0.75", "_CloudScale": 1.5, "_CloudSpeed": .010})
r.mat("lime", "#f1e4c8", tex="skim", tile=1.9, gloss=.12, relief=.8)
r.mat("lime_white", "#ffffff", tex="skim", tile=1.9, gloss=.15, relief=.8)
r.mat("b_earth", "#d2c8b6", tex="earth_wall", tile=1.5, gloss=.06, relief=1.2)
r.mat("b_flags", "#e2ddd2", tex="flags", tile=1.7, gloss=.42)
r.mat("b_brick", "#d9b9a0", tex="brickwork", tile=.95, gloss=.12)
r.mat("b_oak", "#e6cfa8", tex="veneer", tile=.9, gloss=.42, relief=False)
r.mat("b_boards", "#efe2ca", tex="boards", tile=1.7, gloss=.42)
r.mat("b_beam", "#a08a6c", tex="veneer", tile=.8, gloss=.34, relief=False)
r.mat("b_dark", "#75604a", tex="veneer", tile=.8, gloss=.45, relief=False)
r.mat("b_green", "#93b8a0", tex="veneer", tile=.9, gloss=.42, relief=False)
r.mat("b_art", tex="burrow_art_x", gloss=.35, relief=False)
r.mat("b_rug", tex="burrow_rug_x", gloss=.04, relief=False)
r.mat("b_turf", "#e6f2c4", tex="grass", tile=2.2, gloss=.06)
r.mat("b_path", "#d8c09a", tex="sand", tile=1.6, gloss=.06)
r.mat("b_root", "#b08d68", tex="bark", tile=.6, gloss=.12)
leafy = flora.foliage(r, "b_leaf", sway=.035)

UP = Vector((0, 1, 0))
smooth = lambda x: max(0, min(1, x)) ** 2 * (3 - 2 * max(0, min(1, x)))


# -- digging ------------------------------------------------------------------------------------------------------
class Hull:
    """A room that is one skin. s runs along it, 0 to 1. v runs over it, 0 at the floor on the left to 1 at the floor on
    the right, evenly by length; past either end it goes straight down. wide and tall are half its width, and its height."""
    P = 3.1
    _a = np.linspace(0, math.pi, 2881)
    X, Y = np.sign(np.cos(_a)) * np.abs(np.cos(_a)) ** (2 / P), np.abs(np.sin(_a)) ** (2 / P)

    def __init__(self, line, wide, tall):
        pts, _ = through([(x, 0, z) for x, z in line], 0, 60)
        run = np.cumsum([0] + [(b - a).length for a, b in zip(pts, pts[1:])])
        self.long = float(run[-1])
        s = np.linspace(0, 1, 401)
        self.c = np.stack([np.interp(s * self.long, run, [p[k] for p in pts]) for k in (0, 2)], 1)
        self.s, self.wide, self.tall = s, wide, tall
        step = np.hypot(np.diff(self.X) * wide(.5), np.diff(self.Y) * tall(.5))
        self.arc = np.concatenate([[0], np.cumsum(step)])
        self.round = float(self.arc[-1])
        self.v = 1 - self.arc / self.round

    def frame(self, s):
        """The middle of the floor there, the way along, and the way to the right."""
        i = max(0, min(399, s * 400))
        k = min(399, int(i))
        c = self.c[k] + (self.c[k + 1] - self.c[k]) * (s * 400 - k)
        lo, hi = max(0, k - 6), min(400, k + 7)
        t = self.c[hi] - self.c[lo]
        t = Vector((t[0], 0, t[1])).normalized()
        return Vector((c[0], 0, c[1])), t, Vector((t.z, 0, -t.x))

    def raw(self, s, v):
        c, t, n = self.frame(s)
        w = max(0, min(1, v))
        x, y = np.interp(1 - w, self.arc / self.round, self.X), np.interp(1 - w, self.arc / self.round, self.Y)
        drop = (max(0, v - 1) + max(0, -v)) * self.round
        return c + n * float(x) * self.wide(s) + UP * (float(y) * self.tall(s) - drop)

    def normal(self, s, v):
        """Into the room."""
        w = max(.0005, min(.9995, v))
        a, b = self.raw(s, w + .004) - self.raw(s, w - .004), self.raw(s + .004, w) - self.raw(s - .004, w)
        n = a.cross(b).normalized()
        c = self.frame(s)[0] + UP * .9
        return n if n.dot(c - self.raw(s, w)) > 0 else -n

    def at(self, s, v, off=0):
        p = self.raw(s, v)
        return p + self.normal(s, v) * off if off else p

    def back(self, p):
        """s and v of the place on the skin nearest to what was given, and how far out it is: under 0 is in the room."""
        d = (self.c[:, 0] - p[0]) ** 2 + (self.c[:, 1] - p[2]) ** 2
        s = int(np.argmin(d)) / 400
        for _ in range(3):
            c, t, n = self.frame(s)
            s += t.dot(Vector((p[0], 0, p[2])) - c) / self.long
        c, t, n = self.frame(s)
        x, y = (Vector((p[0], 0, p[2])) - c).dot(n) / self.wide(s), p[1] / self.tall(s)
        out = (abs(x) ** self.P + max(0, y) ** self.P) ** (1 / self.P) - 1
        if y <= 0:
            k = -p[1] / self.round
            return s, (1 + k if x > 0 else -k), out
        a = math.atan2(y ** (self.P / 2), math.copysign(abs(x) ** (self.P / 2), x))
        return s, float(np.interp(a, self._a, self.v)), out

    def hit(self, o, d):
        """Where a line from inside comes to the skin."""
        o, d = Vector(o), Vector(d).normalized()
        a, b = 0, .05
        while self.back(o + d * b)[2] < 0:
            a, b = b, b + .05
            if b > 12:
                raise ValueError(f"nothing that way from {tuple(o)}")
        for _ in range(30):
            m = (a + b) / 2
            if self.back(o + d * m)[2] < 0:
                a = m
            else:
                b = m
        return o + d * a

    def up_to(self, y, s=.5, right=True):
        """The v at which the skin is that high above the floor."""
        k = float(np.interp(y / self.tall(s), self.Y[:1441], self.v[:1441]))
        return k if right else 1 - k


def inside(q, ring):
    x, y, hit = q[0], q[1], False
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a:
            hit = not hit
    return hit


def near(q, ring):
    q, best = Vector(q), 9e9
    for a, b in zip(ring, ring[1:] + ring[:1]):
        a, b = Vector(a), Vector(b)
        d = b - a
        k = max(0, min(1, (q - a).dot(d) / max(1e-12, d.length_squared)))
        best = min(best, (a + d * k - q).length)
    return best


def cut(border, holes, inner=(), clear=.08):
    """Triangles over what is inside a border and outside the holes. All in two dimensions."""
    pts, edges = [], []
    for ring in (border, *holes):
        n = len(pts)
        pts += [Vector(q) for q in ring]
        edges += [(n + i, n + (i + 1) % len(ring)) for i in range(len(ring))]
    for q in inner:
        if inside(q, list(border)) and near(q, list(border)) > clear * .5 and not any(inside(q, list(h)) or near(q, list(h)) < clear for h in holes):
            pts.append(Vector(q))
    vs, _, fs, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
    out = []
    for q in fs:
        m = sum((vs[i] for i in q), Vector((0, 0))) / len(q)
        if inside(m, list(border)) and not any(inside(m, list(h)) for h in holes):
            out.append(tuple(q))
    return vs, out


def take(p, points, faces, mat, uvs, look, normals=None, **k):
    """Faces turned to look(middle of the face), with their picture laid on in metres."""
    b = bmesh.new()
    layer = b.loops.layers.uv.new("UVMap")
    vs = [b.verts.new(q) for q in points]
    tu, tv = r.tiles(mat)
    told = {}
    for q in faces:
        a, c, d = (Vector(points[i]) for i in q[:3])
        n = (c - a).cross(d - a)
        if n.length < 1e-10:
            continue
        mid = sum((Vector(points[i]) for i in q), Vector()) / len(q)
        q = q if n.dot(look(mid)) > 0 else tuple(q)[::-1]
        try:
            g = b.faces.new([vs[i] for i in q])
        except ValueError:
            continue
        for l, i in zip(g.loops, q):
            l[layer].uv = (uvs[i][0] / tu, uvs[i][1] / tv)
    for v in [v for v in b.verts if not v.link_faces]:
        b.verts.remove(v)
    if normals:
        told = {tuple(round(c, 4) for c in q): n for q, n in zip(points, normals)}
        k["normal"] = lambda co: told.get(tuple(round(c, 4) for c in co), UP)
    return p._take(b, mat, Matrix(), uv="keep", **k)


def skin(p, hull, mat, box=(0, 0, 1, 1), holes=(), off=0, cell=.2, turn=False, **k):
    """A piece of a hull from (s, v) to (s, v), with holes, which are rings of (s, v). off: how far in front of it."""
    L, W = hull.long, hull.round
    s0, v0, s1, v1 = box
    nu, nv = max(1, math.ceil((s1 - s0) * L / cell)), max(1, math.ceil((v1 - v0) * W / cell))
    S, V = [(s0 + (s1 - s0) * i / nu) * L for i in range(nu + 1)], [(v0 + (v1 - v0) * i / nv) * W for i in range(nv + 1)]
    border = [(q, V[0]) for q in S[:-1]] + [(S[-1], q) for q in V[:-1]] + [(q, V[-1]) for q in S[:0:-1]] + [(S[0], q) for q in V[:0:-1]]
    vs, fs = cut(border, [[(a * L, c * W) for a, c in h] for h in holes], [(a, c) for a in S[1:-1] for c in V[1:-1]], cell * .45)
    sv = [(q.x / L, q.y / W) for q in vs]
    pts = [hull.at(a, c, off) for a, c in sv]
    return take(p, pts, fs, mat, [(q.y, q.x) if turn else (q.x, q.y) for q in vs], lambda m: hull.frame(hull.back(m)[0])[0] + UP * .9 - m, [hull.normal(a, c) for a, c in sv], **k)


def flat(p, hull, s, mat, facing, holes=(), into=0, **k):
    """The end of a hull: an upright wall across it at s. holes: rings of (to the right, up). facing: 1 looks along it."""
    c, t, n = hull.frame(s)
    c = c + t * into
    border = []
    for i in range(65):
        q = hull.raw(s, i / 64)
        border.append(((q - hull.frame(s)[0]).dot(n), q.y))
    vs, fs = cut(border, holes)
    return take(p, [c + n * q.x + UP * q.y for q in vs], fs, mat, [tuple(q) for q in vs], lambda m: t * facing, **k)


def tunnel(p, rings, mat, middle, closed=False, tint=None, **k):
    """What lines a way through: from ring to ring, looking at the middle."""
    n = len(rings[0])
    around = [0]
    for a, b in zip(rings[0], rings[0][1:] + rings[0][:1]):
        around.append(around[-1] + (Vector(b) - Vector(a)).length)
    pts, uvs, faces = [], [], []
    m = n + 1 if closed else n
    for g in rings:
        for i in range(m):
            pts.append(Vector(g[i % n]))
            uvs.append((around[i], (Vector(g[i % n]) - Vector(rings[0][i % n])).length))
    for j in range(len(rings) - 1):
        for i in range(m - 1):
            faces.append((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i))
    if closed:
        k.setdefault("soft_to", 50)
    mid = middle if callable(middle) else (lambda q: Vector(middle))
    return take(p, pts, faces, mat, uvs, lambda q: mid(q) - q, soft_to=k.pop("soft_to", 50), **k)


def lath(p, pts, outs, lo, hi, t, mat, closed=False, away=None, bevel=.006, sink=.012, caps=True, back=False, **k):
    """A stick laid along points on some surface, with outs the way that the surface faces there. It is from lo to hi across, to
    the left of the way it goes, and stands t proud. away: a place that the hi side is to be further from."""
    pts, outs = [Vector(q) for q in pts], [Vector(q).normalized() for q in outs]
    n = len(pts)
    ways = []
    for i in range(n):
        a, b = pts[i - 1] if i or closed else pts[0], pts[(i + 1) % n] if i < n - 1 or closed else pts[-1]
        ways.append((b - a).normalized())
    sides = [(o.cross(d)).normalized() for o, d in zip(outs, ways)]
    if away is not None:
        a = Vector(away)
        if sum((q - a).normalized().dot(e) for q, e in zip(pts, sides)) < 0:
            sides = [-e for e in sides]
    b_ = min(bevel, t * .45, abs(hi - lo) * .3)
    prof = [(lo, -sink), (lo, t - b_), (lo + b_, t), (hi - b_, t), (hi, t - b_), (hi, -sink)]
    m = len(prof)
    b = bmesh.new()
    layer = b.loops.layers.uv.new("UVMap")
    soft = b.edges.layers.int.new("soft")
    rings, runs = [], [own.uniform(0, 5)]
    for i in range(n):
        rings.append([b.verts.new(pts[i] + sides[i] * x + outs[i] * y) for x, y in prof])
        if i:
            runs.append(runs[-1] + (pts[i] - pts[i - 1]).length)
    if closed:
        rings.append(rings[0])
        runs.append(runs[-1] + (pts[0] - pts[-1]).length)
    across = [own.uniform(0, 3)]
    for a, c in zip(prof, prof[1:] + prof[:1]):
        across.append(across[-1] + math.dist(a, c))
    tu, tv = r.tiles(mat)
    long_u = r.grain(mat) == "u"
    for i in range(len(rings) - 1):
        for j in range(m if back else m - 1):
            g = b.faces.new([rings[i][j], rings[i][(j + 1) % m], rings[i + 1][(j + 1) % m], rings[i + 1][j]])
            for l, (x, y) in zip(g.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[layer].uv = (runs[y] / tu, across[x] / tv) if long_u else (across[x] / tu, runs[y] / tv)
    for g in rings[1:-1] if not closed else rings[:-1]:
        for j in range(m - 1):
            e = b.edges.get((g[j], g[j + 1]))
            if e:
                e[soft] = 1
    if caps and not closed:
        for g in (rings[0], rings[-1]):
            h = b.faces.new(g)
            for l, (x, y) in zip(h.loops, prof):
                l[layer].uv = (x / tu, y / tv)
    b.normal_update()
    # Which way round it came out: the broad face has to look out.
    e = next(iter(rings[0][2].link_faces))
    i = n // 2
    top = next(g for g in rings[min(i, len(rings) - 2)][2].link_faces if rings[min(i, len(rings) - 2)][3] in g.verts and len(g.verts) == 4)
    if top.normal.dot(outs[min(i, n - 1)]) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
        b.normal_update()
    if caps and not closed:
        for g, d in ((rings[0], -ways[0]), (rings[-1], ways[-1])):
            for h in list(b.faces):
                if len(h.verts) == m and all(v in h.verts for v in g) and h.normal.dot(d) < 0:
                    h.normal_flip()
    return p._take(b, mat, Matrix(), uv="keep", **k)


def keyhole(rad, up, foot, n=44, low=-.06):
    """A round opening with its foot squared off enough to walk through: from the floor on one side, over, to the other."""
    a = math.acos(foot / rad)
    y = up - math.sqrt(rad * rad - foot * foot)
    arc = [(math.cos(q) * rad, up + math.sin(q) * rad) for q in (-a + (math.pi + 2 * a) * i / n for i in range(n + 1))]
    side = [(foot, low + (y - low) * i / 3) for i in range(3)]
    return side + arc + [(-x, q) for x, q in side[::-1]]


def circle(rad, up, n=48, x=0):
    return [(x + math.cos(2 * math.pi * i / n) * rad, up + math.sin(2 * math.pi * i / n) * rad) for i in range(n)]


def euler(m):
    if abs(m[1][2]) > .99999:
        return -90 * math.copysign(1, m[1][2]), math.degrees(math.atan2(-m[2][0], m[0][0])), 0
    return (math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


yaw_of = lambda d: math.degrees(math.atan2(d.x, d.z))

# -- the plan --------------------------------------------------------------------------------------------------------
bow = lambda a, m, b: (lambda s: a + (b - a) * s + 4 * (m - (a + b) / 2) * s * (1 - s))
MOUTH = Hull([(0, -.01), (.01, .8), (.03, 1.66)], lambda s: 1.62 + .05 * s, lambda s: 3.72)
HALL = Hull([(.06, 1.86), (.20, 4.0), (.10, 6.2), (-.24, 8.45)], bow(2.32, 2.78, 2.28), bow(2.50, 2.64, 2.47))
GALLEY = Hull([(5.98, 2.35), (5.92, 4.2), (5.74, 6.1), (5.42, 8.02)], bow(2.02, 2.26, 1.98), bow(2.44, 2.56, 2.40))

# The round window, and a small one like it over the sink.
W_IN, W_OUT, W_UP, W_DEEP = .90, .79, 1.34, .50
P_IN, P_OUT, P_UP, P_DEEP = .43, .34, 1.52, .62
WC, WT, WN = HALL.frame(1)
PC, PT, PN = GALLEY.frame(1)
# Through the earth from one room into the other.
ARCH = HALL.frame(.37)
arch_way = (ARCH[2] + Vector((0, 0, .06))).normalized()
arch_side = Vector((-arch_way.z, 0, arch_way.x))
arch_key = keyhole(1.06, 1.18, .74)
arch_from = ARCH[0]
arch_a = [HALL.hit(arch_from + arch_side * l + UP * y, arch_way) for l, y in arch_key]
arch_b = [GALLEY.hit(arch_from + arch_way * 5.6 + arch_side * l + UP * y, -arch_way) for l, y in arch_key]
arch_hole_a = [HALL.back(q)[:2] for q in arch_a]
arch_hole_b = [GALLEY.back(q)[:2] for q in arch_b]
# The bed is in the thickness of the hill, further along on the other side.
BED = HALL.frame(.81)
bed_way = -BED[2]
bed_side = Vector((-bed_way.z, 0, bed_way.x))
BED_L, BED_UP, BED_T, BED_DEEP = 1.0, 1.13, .70, HALL.wide(.81) + .98
bed_ring = [(math.copysign(abs(math.cos(a)) ** .55, math.cos(a)) * BED_L, BED_UP + math.copysign(abs(math.sin(a)) ** .55, math.sin(a)) * BED_T) for a in (2 * math.pi * i / 56 for i in range(56))]
bed_a = [HALL.hit(BED[0] + bed_side * l + UP * y, bed_way) for l, y in bed_ring]
bed_hole = [HALL.back(q)[:2] for q in bed_a]
mouth_key = keyhole(1.10, 1.20, .86)
# And a way that is on no plan, for a neighbour who does not knock.
DIG = HALL.frame(.575)
dig_way = -DIG[2]
dig_side = Vector((-dig_way.z, 0, dig_way.x))
dig_key = keyhole(.225, .20, .185, 18, low=-.03)
dig_a = [HALL.hit(DIG[0] + UP * .3 + dig_side * l + UP * (y - .3), dig_way) if y > 0 else HALL.hit(DIG[0] + dig_side * l + UP * .002, dig_way) + UP * y for l, y in dig_key]
dig_hole = [HALL.back(q)[:2] for q in dig_a]

# -- the skin of it -----------------------------------------------------------------------------------------------------
wf = r.wall_with_door(4.0, 4.1, "lime", left=2.0)
shell_ = r.part("parlour", solid=True)
skin(shell_, HALL, "lime", holes=[arch_hole_a, bed_hole, dig_hole], cell=.21)
c0, t0, n0 = HALL.frame(0)
flat(shell_, HALL, 0, "lime", 1, [mouth_key])
flat(shell_, HALL, 1, "lime", -1, [circle(W_IN, W_UP)])
kitchen = r.part("kitchen", solid=True)
skin(kitchen, GALLEY, "lime_white", holes=[arch_hole_b], cell=.21)
flat(kitchen, GALLEY, 0, "lime_white", 1)
flat(kitchen, GALLEY, 1, "lime_white", -1, [circle(P_IN, P_UP, 36)])
# The mouth is as it was dug, up as far as anybody could reach with a brush.
mouth = r.part("mouth", solid=True)
dug = lambda co: mix("#f4e8d0", "#a98a68", smooth((co.y - 1.5 - .35 * noise.noise(co * 1.7)) * 1.3))
skin(mouth, MOUTH, "b_earth", cell=.2, colour=dug)
flat(mouth, MOUTH, 1, "b_earth", -1, [mouth_key], colour=dug)

mc, mt, mn = MOUTH.frame(1)
m_out = [mc + mn * l + UP * y for l, y in mouth_key]
m_in = [c0 + n0 * l + UP * y for l, y in mouth_key]
mids = lambda a, b, k: [Vector(p).lerp(Vector(q), k) for p, q in zip(a, b)]
ways = r.part("ways_through", solid=True)
tunnel(ways, [m_out, m_in], "lime", lambda q: Vector((q.x * .0 + mc.x, 1.2, q.z)))
arch_mid = lambda q: arch_from + arch_way * (q - arch_from).dot(arch_way) + UP * 1.18
tunnel(ways, [arch_a, mids(arch_a, arch_b, .33), mids(arch_a, arch_b, .67), arch_b], "lime", arch_mid)
# The window's reveal, splayed so that it lets more in than it takes out of the wall.
ring_at = lambda c, n, t, rad, up, deep, k=48: [c + n * x + UP * y + t * deep for x, y in circle(rad, up, k)]
tunnel(ways, [ring_at(WC, WN, WT, W_IN, W_UP, 0), ring_at(WC, WN, WT, W_IN - .05, W_UP, .16), ring_at(WC, WN, WT, W_OUT, W_UP, W_DEEP)], "lime", lambda q: WC + UP * W_UP + WT * .2, closed=True)
tunnel(ways, [ring_at(PC, PN, PT, P_IN, P_UP, 0, 36), ring_at(PC, PN, PT, P_OUT, P_UP, P_DEEP, 36)], "lime_white", lambda q: PC + UP * P_UP + PT * .2, closed=True)
# Outside the glass it is earth again.
outer = r.part("window_earth", loose=True)
rough = lambda ring, k, c: [q + (q - c).normalized() * k * noise.noise(q * 5) for q in ring]
wm, pm = WC + UP * W_UP, PC + UP * P_UP
tunnel(outer, [ring_at(WC, WN, WT, W_OUT + .02, W_UP, W_DEEP), rough(ring_at(WC, WN, WT, W_OUT + .05, W_UP, W_DEEP + .14), .05, wm), rough(ring_at(WC, WN, WT, W_OUT + .13, W_UP, W_DEEP + .27), .09, wm)], "b_earth", lambda q: wm + WT * .5, closed=True)
tunnel(outer, [ring_at(PC, PN, PT, P_OUT + .015, P_UP, P_DEEP, 36), rough(ring_at(PC, PN, PT, P_OUT + .04, P_UP, P_DEEP + .10, 36), .04, pm), rough(ring_at(PC, PN, PT, P_OUT + .10, P_UP, P_DEEP + .2, 36), .07, pm)], "b_earth", lambda q: pm + PT * .5, closed=True)
# The bed's own hole in the hill: boards all round.
nest = r.part("bed_nest", solid=True)
plane = lambda deep, k=1.0: [BED[0] + bed_side * l * k + UP * (BED_UP + (y - BED_UP) * k) + bed_way * deep for l, y in bed_ring]
nest_mid = lambda q: BED[0] + UP * BED_UP + bed_way * (q - BED[0]).dot(bed_way)
tunnel(nest, [bed_a, plane(BED_DEEP)], "b_oak", nest_mid, closed=True)
back = plane(BED_DEEP)
take(nest, back, [tuple(range(len(back)))], "b_oak", [(q[1], q[0]) for q in bed_ring], lambda q: -bed_way)

# -- floors ------------------------------------------------------------------------------------------------------------------
def floor(p, hull, mat, turn=False, over=.05):
    n = 30
    pts, uvs, fs = [], [], []
    for i in range(n + 1):
        c, t, side = hull.frame(i / n)
        for k in (-1, 0, 1):
            q = c + side * k * (hull.wide(i / n) + over)
            pts.append(q)
            u, v = k * (hull.wide(i / n) + over), i / n * hull.long
            uvs.append((v, u) if turn else (u, v))
        if i:
            a = i * 3
            fs += [(a - 3, a - 2, a + 1, a), (a - 2, a - 1, a + 2, a + 1)]
    take(p, pts, fs, mat, uvs, lambda q: UP)


floors = r.part("floor", solid=True)
floor(floors, HALL, "b_boards", True)
floor(floors, GALLEY, "b_flags")
floor(floors, MOUTH, "b_flags")
flag = lambda ring_a, ring_b, w: take(floors, [Vector((q.x, .006, q.z)) for q in (ring_a[0] - w * 0, ring_a[-1], ring_b[-1], ring_b[0])], [(0, 1, 2, 3)], "b_flags", [(q.x, q.z) for q in (ring_a[0], ring_a[-1], ring_b[-1], ring_b[0])], lambda q: UP)
ext = lambda ring, d: [q + d for q in ring]
flag(ext(m_out, -mt * .02), ext(m_in, t0 * .16), Vector())
flag(ext(arch_a, -arch_way * .10), ext(arch_b, arch_way * .04), Vector())

# -- timber -----------------------------------------------------------------------------------------------------------------
HOLES = {id(HALL): [arch_hole_a, bed_hole, dig_hole], id(GALLEY): [arch_hole_b]}


def runs(hull, line, wide=.05):
    """The parts of a line of (s, v) that are not in one of the hull's holes, or as near to one as wide."""
    L, W = hull.long, hull.round
    rings = [[(a * L, b * W) for a, b in h] for h in HOLES.get(id(hull), [])]
    out, now = [], []
    for s, v in line:
        q = (s * L, v * W)
        if any(inside(q, h) or near(q, h) < wide for h in rings):
            if len(now) > 1:
                out.append(now)
            now = []
        else:
            now.append((s, v))
    return out + ([now] if len(now) > 1 else [])


def on(p, hull, line, lo, hi, t, mat, wide=.05, off=0, **k):
    for piece in runs(hull, line, wide):
        lath(p, [hull.at(s, v, off) for s, v in piece], [hull.normal(s, v) for s, v in piece], lo, hi, t, mat, **k)


span = lambda a, b, n: [a + (b - a) * i / n for i in range(n + 1)]
ribs = r.part("ribs", solid=True)
RIBS = (.018, .165, .565, .665, .982)
for s in RIBS:
    on(ribs, HALL, [(s, v) for v in span(0, 1, 30)], -.055, .055, .085, "b_beam", bevel=.012)
for s in (.26, .37, .48):  # over the arch they stop at its top
    on(ribs, HALL, [(s, v) for v in span(0, 1, 34)], -.055, .055, .085, "b_beam", bevel=.012)
for s in (.80,):
    on(ribs, HALL, [(s, v) for v in span(0, 1, 34)], -.055, .055, .085, "b_beam", bevel=.012)
on(ribs, HALL, [(s, .5) for s in span(0, 1, 16)], -.075, .075, .058, "b_beam", bevel=.012)
galley_ribs = r.part("kitchen_ribs", solid=True)
for s in (.02, .20, .40, .60, .80, .98):
    on(galley_ribs, GALLEY, [(s, v) for v in span(0, 1, 32)], -.045, .045, .07, "b_oak", bevel=.01)
on(galley_ribs, GALLEY, [(s, .5) for s in span(0, 1, 16)], -.065, .065, .048, "b_oak", bevel=.01)

# Panelling to the height of a chair's back: a field, stiles, a rail and a capping to put a cup on.
panel = r.part("panelling", solid=True)
hl, hr = [HALL.up_to(.92, right=k) for k in (False, True)]
for v0, v1 in ((0, hl), (hr, 1)):
    skin(panel, HALL, "b_oak", (0, v0, 1, v1), HOLES[id(HALL)], off=.008, cell=.24)
for right in (False, True):
    up = lambda y: HALL.up_to(y, right=right)
    for y, w, t in ((.075, .075, .030), (.845, .045, .024), (.905, .022, .046)):
        on(panel, HALL, [(s, up(y)) for s in span(0, 1, 32)], -w, w, t, "b_oak", wide=.0)
    n = 15
    for i in range(1, n):
        if min(abs(i / n - q) for q in RIBS) > .02:
            on(panel, HALL, [(i / n, up(y)) for y in span(.10, .84, 5)], -.035, .035, .020, "b_oak", wide=.03)

# Round every way through, a ring of bent oak.
rings = r.part("rings", solid=True)
lath(rings, arch_a, [HALL.normal(*HALL.back(q)[:2]) for q in arch_a], -.02, .115, .105, "b_beam", away=arch_from + arch_way * HALL.wide(.37) + UP * 1.18, bevel=.014, sink=.03, back=True)
lath(rings, arch_b, [GALLEY.normal(*GALLEY.back(q)[:2]) for q in arch_b], -.02, .10, .09, "b_oak", away=arch_from + arch_way * 3.5 + UP * 1.18, bevel=.014, sink=.03, back=True)
lath(rings, m_in, [t0] * len(m_in), -.02, .12, .06, "b_beam", away=c0 + UP * 1.2, bevel=.014, sink=.03, back=True)
lath(rings, bed_a, [HALL.normal(*HALL.back(q)[:2]) for q in bed_a], -.02, .09, .10, "b_beam", closed=True, away=BED[0] + bed_way * HALL.wide(.8) + UP * BED_UP, bevel=.014, sink=.03)
lath(rings, ring_at(WC, WN, WT, W_IN, W_UP, 0), [-WT] * 48, -.02, .10, .055, "b_beam", closed=True, away=wm, bevel=.014, sink=.02)
lath(rings, ring_at(PC, PN, PT, P_IN, P_UP, 0, 36), [-PT] * 36, -.015, .06, .04, "b_oak", closed=True, away=pm, bevel=.01, sink=.02)

# The window itself: an oak hoop, a brass one in it, and bars that were bent and not cut.
yw, yp = yaw_of(WT), yaw_of(PT)
frame = r.part("window_frame")
g = wm + WT * (W_DEEP - .03)
hoop = lambda p, prof, at, mat, seg, yaw: p.lathe([*prof, prof[0]][::-1], tuple(at), mat, seg, (90, yaw, 0), caps=False)
hoop(frame, [(W_OUT - .075, -.03), (W_OUT - .075, .03), (W_OUT - .06, .045), (W_OUT + .02, .045), (W_OUT + .02, -.045), (W_OUT - .06, -.045)], g, "b_beam", 64, yw)
hoop(frame, [(W_OUT - .088, -.012), (W_OUT - .088, .012), (W_OUT - .070, .016), (W_OUT - .070, -.016)], g, "brass", 64, yw)
W_R = W_OUT - .08
def bars(p, c, n, t, rad, mat, lines, w=.012):
    for line in lines:
        p.tube([tuple(c + n * q.x * rad * .985 + UP * q.y * rad * .985) for q in through([(x, y, 0) for x, y in line], 0, 7)[0]], w, mat, seg=8, _smooth=True)
# Two long curves like a pair of ears, and a sill between them.
BARS = [[(-.44, -.90), (-.26, -.30), (-.17, .30), (-.36, .94)], [(.44, -.90), (.26, -.30), (.17, .30), (.36, .94)], [(-1.0, .02), (-.6, -.08), (-.22, -.12), (.22, -.12), (.6, -.08), (1.0, .02)]]
bars(frame, g, WN, WT, W_R, "b_beam", BARS, .014)
g2 = pm + PT * (P_DEEP - .03)
hoop(frame, [(P_OUT - .045, -.022), (P_OUT - .045, .022), (P_OUT - .035, .032), (P_OUT + .015, .032), (P_OUT + .015, -.032), (P_OUT - .035, -.032)], g2, "b_oak", 44, yp)
bars(frame, g2, PN, PT, P_OUT - .04, "b_oak", [[(0, -1), (.02, 0), (0, 1)], [(-1, 0), (0, .02), (1, 0)]], .009)
r.part("window_pane", tuple(g), (0, yw, 0), shatter=dict(of="glass", count=70, mends=600)).lathe([(W_R + .004, -.003), (W_R + .004, .003)], (0, 0, 0), "glass_clear", 48, (90, 0, 0))
r.part("small_pane", tuple(g2), (0, yp, 0), shatter=dict(of="glass", count=30, mends=600)).lathe([(P_OUT - .042, -.003), (P_OUT - .042, .003)], (0, 0, 0), "glass_clear", 36, (90, 0, 0))
for c, rad, yy in ((wm + WT * (W_DEEP + .10), W_OUT, yw), (pm + PT * (P_DEEP + .06), P_OUT, yp)):
    r.collider((rad * 2.1, rad * 2.1, .06), tuple(c), (0, yy, 0))

# -- the hill ------------------------------------------------------------------------------------------------------------------
OUT = WC.z + W_DEEP + .10
path_x = lambda z: 1.9 + 2.6 * math.sin((z - 11) * .17) + (z - 10) * .10


def hill(x, z):
    d = z - OUT
    y = .47 - .045 * d - .0125 * d * d if d < 14 else .47 - .63 - 2.45 - .395 * (d - 14)
    y += .10 * noise.noise(Vector((x * .5, z * .5, 3))) * smooth(d / 1.5) + .34 * noise.noise(Vector((x * .13, z * .13, 7))) * smooth(d / 6)
    # It goes up on both sides of a window, and over it.
    scoop = min(smooth((abs(x - WC.x - .02) - .90) / 1.3), smooth((abs(x - PC.x - .1) - .50) / 1.3))
    y += scoop * 2.2 * smooth(1 - d / 1.6)
    if d > 1.5:  # trodden
        y -= .07 * smooth(1 - abs(x - path_x(z)) / .8) * smooth((d - 1.5) / 2)
    y += .012 * x * smooth(d / 4)
    return y


def lie(x, z, d=.12):
    return (hill(x, z), Vector((hill(x - d, z) - hill(x + d, z), 2 * d, hill(x, z - d) - hill(x, z + d))).normalized())


turf = r.part("turf", loose=True)
rows = [0, .12, .25, .4, .55, .72, .9, 1.1, 1.35, 1.7, 2.1, 2.6, 3.2, 3.9, 4.7, 5.6, 6.6, 7.8, 9.2, 11, 13, 15.5, 18.5, 22, 27, 34, 48]
cols = [-75, -44, -28, -20, -14.5, -10.5, -7.6, -5.6, -4.2, -3.2, -2.5, -2, -1.6, -1.3, -1.05, -.6, -.15, .3, .7, 1, 1.3, 1.65, 2.1, 2.7, 3.4, 4, 4.45, 4.8, 5.15, 5.5, 5.85, 6.2, 6.6, 7.2, 8, 9.2, 11.2, 14.5, 19, 26, 40, 78]
sun = lambda co: mix(mix("#86b257", "#bdd272", .5 + .8 * noise.noise(co * .35)), "#c8b98a", smooth(1.15 - abs(co.x - path_x(co.z)) / .62) * smooth((co.z - OUT - 1.2) / 2))
turf.sheet(lambda u, v: (cols[round(u * (len(cols) - 1))], hill(cols[round(u * (len(cols) - 1))], OUT - .05 + rows[round(v * (len(rows) - 1))]), OUT - .05 + rows[round(v * (len(rows) - 1))]), len(cols) - 1, len(rows) - 1, "b_turf", colour=sun)

far = horizon.Far(r, "far_hills", SKY, .9, 4)
wave = lambda a, *q: sum(h * math.sin(math.radians(a * k + o)) for h, k, o in q)
trees = random.Random(8)
FIELDS = ("#7f9c48", "#9aa64e", "#688c44", "#b8a554", "#74984f")


def downs(away, lean, foot, top, mist, fields, hedge, n=60):
    """A line of hills in three rows, cut into fields, with a hedge between one field and the next and trees in the hedges."""
    turn = [-88 + 176 * i / n for i in range(n + 1)]
    at = lambda a, k: Vector((math.sin(math.radians(a)) * (away + lean * k), foot + (top(a) - foot) * k ** .8, 8 + math.cos(math.radians(a)) * (away + lean * k)))
    ks = (0, .35, .7, 1)
    pick = [trees.choice(FIELDS) for _ in range(99)]
    tint = lambda a, k: horizon.blend(pick[int((a + 90) / 176 * fields + k * 1.6) % 99], SKY, mist * (1.25 - .35 * k))
    far.strip([[at(a, k) for a in turn] for k in ks], [[tint(a, k) for a in turn] for k in ks])
    dark = lambda f: horizon.blend("#47683a", SKY, mist * f)
    a = -84
    while a < 86:
        k0 = trees.choice((.35, .7, 1))
        for i in range(trees.randint(2, 4)):
            b = a + i * hedge / away * 40
            q, w = at(b, k0), hedge * trees.uniform(.6, 1.1) * (1.9 if trees.random() < .2 else 1)
            far.crown((q.x, q.y + w * .35, q.z), (0, 1.5, 8), w, dark(1), horizon.blend(dark(1), "#d2d684", .42), lobes=2, leaves=4, squash=.85)
        a += trees.uniform(12, 25)


downs(52, 26, -20, lambda a: -5.2 + wave(a, (1.6, 3, 20), (.8, 7, 80)), .10, 9, 1.1)
downs(84, 34, -12, lambda a: 1.6 + wave(a, (2.4, 2.3, 120), (1.0, 6, 10)), .26, 13, 1.5)
downs(130, 40, -10, lambda a: 9.0 + wave(a, (3.8, 2.0, 200), (1.6, 5, 40)), .46, 15, 2.0)
far.ridge((0, 0, 8), 205, lambda a: 28 + wave(a, (7.5, 2.4, 300), (2.8, 6.5, 100), (1.1, 14, 30)), -8, "#6f93ae", n=64, start=-88, sweep=176, rows=(0, .5, 1), mist=(1, .82, .70), lean=30)
# Three trees near enough to have a trunk; the trunks are with the grass.
TREES = ((-4.6, 17.0, 2.1, 1.7), (8.8, 21.5, 2.6, 2.0), (-10.5, 25, 2.6, 2.2))
for x, z, tall, k in TREES:
    y = hill(x, z) + tall
    for dx, dy, dz, w in ((-.55, .55, .3, .80), (.75, .50, .2, .78), (.15, 1.10, .1, .82), (.10, .45, -.45, .92)):
        far.crown((x + .25 + dx * k, y + dy * k, z + dz * k), (-.2, 1.5, 7), k * w * 1.15, "#3f6a2c", "#b4c964", lobes=8, leaves=7, squash=.9)
# The next rooms stand 160 m off, and a sky gives light: so what is further than 48 m is drawn in along the line of sight to
# within 66, with as much more of the air in it as it loses.
eye = Vector((0, 1.6, 8))
for i, q in enumerate(far.points):
    d = (q - eye).length
    if d > 48:
        near = 48 + (min(d, 260) - 48) * 18 / 212
        far.points[i] = eye + (q - eye) * near / d
        far.colours[i] = horizon.blend(far.colours[i], SKY, 1 - math.exp(-.0035 * (d - near)))
far.done()

# -- what the furniture is made with ------------------------------------------------------------------------------------------------
r.mat("b_cloth", "#ffffff", tex="cloth", tile=.45, gloss=.08, wrap=.7)
r.mat("b_book", "#ffffff", tex="cloth", tile=.4, gloss=.2)
r.mat("b_wool", "#ffffff", tex="carpet", tile=.5, gloss=.04, wrap=.7)
r.mat("b_carrot", "#d9672b", tex="cloth", tile=.5, gloss=.1, wrap=.7)
r.mat("b_moss", "#4c6a4e", tex="cloth", tile=.5, gloss=.1, wrap=.7)
r.mat("b_china", "#ffffff", gloss=.72)
r.mat("b_ember", "#3a1a10", glow="#ff5a18", power=.8, gloss=.1)
r.mat("b_shade", "#e8762c", glow="#ff7a26", power=.85, gloss=.5)
r.mat("b_straw", "#e3bd78", tex="cloth", tile=.11, gloss=.14)
r.mat("b_hide", "#8a5532", tex="cloth", tile=1.2, gloss=.4)


class In:
    """A part's own shapes, measured from somewhere else on it. at is always given; rot is always named."""

    def __init__(self, part, at=(0, 0, 0), rot=(0, 0, 0)):
        self.part, m = (part.part, part.m) if isinstance(part, In) else (part, Matrix())
        self.m = m @ place(at, rot)
        self.room = r

    def q(self, x, y, z):
        return tuple(self.m @ Vector((x, y, z)))

    def __getattr__(self, shape):
        make = getattr(self.part, shape)
        if shape in ("tube", "curve"):
            return lambda points, *a, **k: make([self.q(*p) for p in points], *a, **k)
        if shape == "sheet":
            return lambda point, *a, **k: make(lambda u, v: self.q(*point(u, v)), *a, **k)
        if shape == "loft":
            return lambda rings, *a, **k: make([[self.q(*p) for p in ring] for ring in rings], *a, **k)
        n = 2 if shape in ("cyl", "prism", "plate", "card") else 1

        def go(*a, rot=(0, 0, 0), **k):
            a = list(a)
            at = a[n] if len(a) > n else k.pop("at", (0, 0, 0))
            m = self.m @ place(at, rot)
            return make(*a[:n], tuple(m.translation), *a[n + 1:], rot=euler(m), **k)
        return go


def by(hull, s, right, y=0, out=0):
    """A place that far out from the wall at that height, and the yaw of something with its back to the wall there."""
    c, t, n = hull.frame(s)
    k = 1 if right else -1
    x = float(np.interp(y / hull.tall(s), hull.Y[:1441], hull.X[:1441])) * hull.wide(s)
    return c + n * k * (x - out) + UP * y, yaw_of(-n * k)


def came_in(hull, s, y):
    """How far the wall leans in over the floor at that height."""
    return hull.wide(s) * (1 - float(np.interp(y / hull.tall(s), hull.Y[:1441], hull.X[:1441])))


def oval(c, a, b, n=20, e=1.0):
    """A ring about c with a and b its half axes. e under 1 is squarer."""
    c, a, b = Vector(c), Vector(a), Vector(b)
    p = lambda v: math.copysign(abs(v) ** e, v)
    return [c + a * p(math.cos(q)) + b * p(math.sin(q)) for q in (2 * math.pi * i / n for i in range(n))]


def slab(p, pts, by_, mat, **k):
    """Any flat outline in space, made as thick as by_."""
    n, by_ = len(pts), Vector(by_)
    pts = [Vector(q) for q in pts]
    p.mesh([*pts, *(q + by_ for q in pts)], [tuple(range(n)), tuple(range(n, 2 * n)), *((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))], mat, **k)


def ear(p, foot, tip, out, wide, deep, mat, inner=None, n=10, seg=11, proud=.006):
    """An ear, stuffed or carved: from its foot to its tip, wide at a third of the way up, opening towards out. inner lines it."""
    foot, tip, out = Vector(foot), Vector(tip), Vector(out)
    d = tip - foot
    side = d.cross(out).normalized()
    out = side.cross(d).normalized()
    shape = lambda t: max(.0, math.sin(math.pi * (.16 + .84 * t) ** .82)) ** .72
    at = lambda t: foot + d * t - out * (.10 * d.length * t * t)
    rings = [oval(at(t), side * wide / 2 * max(.05, shape(t)), out * deep / 2 * max(.12, shape(t) ** .6), seg, .8) for t in (i / n for i in range(n + 1))]
    p.loft(rings, mat)
    if inner:
        rows = [.10 + .80 * i / 6 for i in range(7)]
        half = lambda t: wide / 2 * .62 * shape(t) * math.sin(math.pi * min(1, max(0, (t - .06) / .90))) ** .35
        lift = lambda t: deep / 2 * shape(t) ** .6
        p.loft([oval(at(t) + out * (lift(t) * .80), side * max(.002, half(t)), out * (lift(t) * .20 + proud), 10, .8) for t in rows], inner)


# -- by the fire -----------------------------------------------------------------------------------------------------------------------
HS = .32
hq, hyaw = by(HALL, HS, False)
hearth = r.part("hearth", tuple(hq), (0, hyaw, 0), solid=True)
FRONT, TOPY = .60, 2.36
half = lambda y: .90 - .055 * y
face = lambda y: FRONT - .02 * y
OPEN_W, OPEN_Y0, OPEN_Y1 = .4585, .065, .720
vs, fs = cut([(-half(0) + .07, 0), (half(0) - .07, 0), (half(TOPY) - .07, TOPY), (-half(TOPY) + .07, TOPY)], [[(-OPEN_W, -.01), (OPEN_W, -.01), (OPEN_W, OPEN_Y1), (-OPEN_W, OPEN_Y1)]])
take(hearth, [(q.x, q.y, face(q.y)) for q in vs], fs, "lime", [tuple(q) for q in vs], lambda q: Vector((0, 0, 1)))
for s in (-1, 1):  # corners that somebody has rounded with the flat of a trowel
    def side(u, v, s=s):
        y = TOPY * v
        a = min(1, u / .5) * math.pi / 2
        x, z = half(y) - .07 + .07 * math.sin(a), face(y) - .07 + .07 * math.cos(a)
        return (s * x, y, z if u <= .5 else z - (z + .05) * (u - .5) * 2)
    pts = [side(i / 12, j / 6) for i in range(13) for j in range(7)]
    run = [0]
    for i in range(12):
        run.append(run[-1] + math.dist(side(i / 12, 0), side((i + 1) / 12, 0)))
    take(hearth, pts, [(i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7) for i in range(12) for j in range(6)], "lime", [(run[i], TOPY * j / 6) for i in range(13) for j in range(7)], lambda q, s=s: Vector((s, 0, .8)), soft_to=40)
# The fireplace goes back into the hill, narrower as it goes.
box_ring = lambda w, y0, y1, z: [(w, y0, z), (w, y1, z), (-w, y1, z), (-w, y0, z)]
r0, r1 = box_ring(OPEN_W, .058, OPEN_Y1, FRONT + .001), box_ring(.35, .058, .64, .14)
for i in range(4):
    j = (i + 1) % 4
    q = [r0[i], r0[j], r1[j], r1[i]]
    a = Vector(r0[j]) - Vector(r0[i])
    take(hearth, q, [(0, 1, 2, 3)], "b_brick", [(0, 0), (a.length, 0), (a.length, .47), (0, .47)] if i in (1, 3) else [(0, 0), (0, a.length), (.47, a.length), (.47, 0)], lambda m: Vector((0, .35, .35)) - m, colour=lambda co: mix("#ffffff", "#2a221e", smooth((.62 - co.z) * 2.2 + (co.y - .3) * .4)))
take(hearth, r1, [(0, 1, 2, 3)], "b_brick", [(q[0], q[1]) for q in r1], lambda m: Vector((0, 0, 1)), colour="#4a3c34")
hearth.box((1.96, .062, FRONT + .42), (0, .031, (FRONT + .42) / 2), "b_flags", bevel=.012)
hearth.box((.94, .012, .42), (0, .0635, .40), "b_brick", bevel=.003, colour="#6a5a50")
# Hares, carrots and clover, a hundred and thirty millimetres square.
TW, GAP = .131, .0025


def glaze(p, x, y, z, kind, w=TW, deep=.012, yaw=0, tilt=0):
    e, c = w / 2 - GAP, .0035
    u0, v0 = kind * .25, .25
    m = place((x, y, z), (tilt, yaw, 0))
    pts = [(-e, -e, 0), (e, -e, 0), (e, e, 0), (-e, e, 0), (-e, -e, deep - c), (e, -e, deep - c), (e, e, deep - c), (-e, e, deep - c), (-e + c, -e + c, deep), (e - c, -e + c, deep), (e - c, e - c, deep), (-e + c, e - c, deep)]
    uv = lambda q: (u0 + .25 * min(.995, max(.005, .5 - q[0] / w)), v0 + .25 * min(.995, max(.005, .5 + q[1] / w)))
    faces = [(8, 9, 10, 11), *((4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4)), *((i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4))]
    mid = m @ Vector((0, 0, -.05))
    take(p, [m @ Vector(q) for q in pts], faces, "b_art", [uv(q) for q in pts], lambda q: q - mid)


hand = random.Random(3)
grid = [(s * (OPEN_W + TW * (k + .5)), OPEN_Y0 + TW * (j + .5)) for s in (-1, 1) for k in (0, 1) for j in range(5)] + [(TW * (i - 5), OPEN_Y0 + TW * 5.5) for i in range(11)]
for i, (x, y) in enumerate(grid):
    glaze(hearth, x, y, face(y) + .002, (0, 3, 2, 1, 3, 0, 2, 3)[(i * 5 + i // 3) % 8], tilt=hand.uniform(-.5, .5), deep=.013)
# An iron hood, to persuade the smoke.
hood = lambda u, v: ((u - .5) * 2 * (OPEN_W - .012), OPEN_Y1 + .004 - (.075 + .055 * (2 * u - 1) ** 2) * v - .015 * v, FRONT - .012 + .075 * math.sin(v * math.pi * .55) * (1 - .55 * (2 * u - 1) ** 4))
hearth.sheet(lambda u, v: hood(1 - u, 1 - v), 14, 5, "iron", thick=.005)
hearth.tube([hood(i / 14, 1) for i in range(15)], .006, "brass", 6, _smooth=True)
for s in (-1, 1):
    hearth.box((.014, OPEN_Y1 - .06, .016), (s * (OPEN_W - .005), (OPEN_Y1 + .06) / 2, FRONT + .012), "iron", bevel=.004)
# Oak round it: two posts with a carrot carved in each, a beam that was a tree, and a shelf.
PX = OPEN_W + TW * 2 + .055
for s in (-1, 1):
    hearth.box((.10, .84, .075), (s * PX, .062 + .42, FRONT + .020), "b_beam", bevel=.01)
    hearth.box((.125, .13, .098), (s * PX, .062 + .065, FRONT + .030), "b_beam", bevel=.01)
    hearth.lathe([(0, 0), (.010, .02), (.021, .16), (.026, .30), (.022, .335), (.010, .35), (0, .352)], (s * PX, .30, FRONT + .056), "b_oak", 14, scale=(1, 1, .7))
    for k in (-1, 0, 1):
        ear(hearth, (s * PX + k * .006, .645, FRONT + .060), (s * PX + k * .036, .775 - abs(k) * .02, FRONT + .066), (0, 0, 1), .026, .018, "b_oak", n=8, seg=8)
beam = [(-1.0, .885), (-.96, .87), (-.4, .868), (.3, .862), (.95, .872), (1.0, .885), (1.0, .985), (.97, 1.012), (.2, 1.018), (-.5, 1.012), (-.97, 1.014), (-1.0, .985)]
hearth.plate(beam, .16, (0, 0, FRONT - .02), "b_beam", bevel=.014, uv_all=lambda c: (c.y + c.z, c.x))
MANTEL = 1.062
hearth.box((2.10, .042, .27), (0, MANTEL - .021, FRONT + .085), "b_beam", bevel=.012, uv_all=lambda c: (c.y + c.z, c.x))

fire = r.part("fire", tuple(hq), (0, hyaw, 0), solid=False, loose=True)
for s in (-1, 1):  # dogs
    x = s * .25
    fire.tube([(x, .10, .20), (x, .115, .40), (x, .10, .60)], .011, "iron", 8)
    fire.tube([(x - .05, .071, .60), (x - .03, .10, .60), (x, .115, .60), (x + .03, .10, .60), (x + .05, .071, .60)], .009, "iron", 7, _smooth=True)
    fire.tube([(x, .10, .60), (x, .26, .60)], .010, "iron", 8)
    ear(fire, (x - .008, .25, .60), (x - .034, .35, .595), (0, 0, 1), .034, .018, "iron", n=8, seg=8)
    ear(fire, (x + .008, .25, .60), (x + .034, .35, .595), (0, 0, 1), .034, .018, "iron", n=8, seg=8)
    fire.ball(.021, (x, .245, .60), "iron", (1, 1.1, 1), 12)


def settle(p, make, *under, lift=.3, tilt=16, shift=.008, tries=90):
    """What make() puts into p comes down on what is already there, and on under, which are parts measured from the same
    spot. Of the ways it could lie, near enough to how it was held, it takes the lowest. What it did to it comes back."""
    before = set(p.bm.verts)
    make()
    mine = [v for v in p.bm.verts if v not in before]
    names = {v: i for i, v in enumerate(mine)}
    mid = sum((v.co for v in mine), Vector()) / len(mine)
    shape = BVHTree.FromPolygons([v.co - mid for v in mine], [[names[v] for v in g.verts] for g in p.bm.faces if g.verts[0] in names])
    pts, polys = [], []
    for q in (p, *under):
        for g in q.bm.faces:
            if q is p and g.verts[0] in names:
                continue
            polys.append(range(len(pts), len(pts) + len(g.verts)))
            pts += [v.co.copy() for v in g.verts]
    ground = BVHTree.FromPolygons(pts, [tuple(q) for q in polys])
    wide = max((v.co - mid).length for v in mine) + shift
    near = [q for q in pts if math.hypot(q.x - mid.x, q.z - mid.z) < wide and q.y < mid.y + lift]
    lot, best = random.Random(round(mid.x * 1e4) * 31 + round(mid.z * 1e4)), None
    for i in range(tries):
        k = 1 if i else 0
        m = Matrix.Translation(mid + Vector((lot.uniform(-1, 1) * shift * k, lift, lot.uniform(-1, 1) * shift * k))) @ place((0, 0, 0), (lot.uniform(-1, 1) * tilt * k, 0, lot.uniform(-1, 1) * tilt * k))
        back = m.inverted()
        up_ = back.to_3x3() @ UP
        gaps = [h[3] for h in (ground.ray_cast(m @ (v.co - mid), -UP) for v in mine) if h[0]]
        gaps += [h[3] for h in (shape.ray_cast(back @ q, up_) for q in near) if h[0]]
        if gaps and (best is None or m.translation.y - min(gaps) < best[0]):
            best = (m.translation.y - min(gaps), m)
    y, m = best
    m = Matrix.Translation((0, y - m.translation.y - .0015, 0)) @ m @ Matrix.Translation(-mid)
    for v in mine:
        v.co = m @ v.co
    p.bm.normal_update()
    return m


def log(p, a, b, rad, bark="bark", end="b_oak", seg=11, k=1):
    """A length of branch, sawn at both ends."""
    a, b = Vector(a), Vector(b)
    d = b - a
    pts = [a.lerp(b, t) + Vector((noise.noise(a * 9 + Vector((t * 3, 0, 0))), noise.noise(a * 7 + Vector((0, t * 3, 0))), 0)) * rad * .3 for t in (0, .33, .67, 1)]
    p.tube(pts, [rad * 1.03, rad * .97, rad * 1.02, rad * .98], bark, seg, caps=False)
    for q, w in ((pts[0], pts[0] - pts[1]), (pts[-1], pts[-1] - pts[-2])):
        w = w.normalized()
        m = w.to_track_quat("Y", "X").to_matrix().to_4x4()
        p.lathe([(rad * 1.07, -.004), (rad * .98, .0012), (rad * .55, .0015), (0, .0015)], tuple(q), end, seg, euler(m), caps=False, colour=None)


log(fire, (-.36, .165, .47), (.36, .160, .49), .052)
log(fire, (-.33, .160, .33), (.35, .168, .31), .047)
log(fire, (-.24, .262, .44), (.22, .235, .34), .042)
for i in range(26):
    a, k = i * 2.4, .06 + .030 * math.sqrt(i) * 1.25
    fire.ball(.026 + .007 * (i % 3), (math.sin(a) * k * 1.7, .082 + .012 * (i % 2), .40 + math.cos(a) * k * .8), "b_ember", (1.3, .7, 1), 3, (0, 47 * i, 0), rough=.5)
hm = place(hq, (0, hyaw, 0))
hat = lambda x, y, z: tuple(hm @ Vector((x, y, z)))
r.spot("flame", hat(0, .20, .40), (0, hyaw, 0), name="log_fire", size=[.30, .46, .30], relights=40, light=dict(colour="#ff9a45", power=4.6, reach=6.5, bulb=.3))
r.spot("flame", hat(-.18, .18, .38), (0, hyaw, 0), name="log_fire", size=[.20, .32, .20], relights=40, nouse=True)
r.spot("flame", hat(.19, .18, .42), (0, hyaw, 0), name="log_fire", size=[.19, .28, .19], relights=40, nouse=True)
r.spot("sound", hat(0, .3, .45), name="fire_sound", clip="loop_fire", volume=.42, reach=8, near=1)
r.spot("bits", hat(0, .45, .42), of="embers", size=[.5, .5, .2], rate=4)
r.light(hat(0, .42, .72), "#ff9a4a", 2.6, 5.5, bulb=.3)

# On the shelf: the moon in a ring of oak, brass candlesticks, a hare looking for the door, tapers in a jar.
# (The photograph is somebody's own and is not here: this is the board that it hangs on.)
PH_Y = 1.60
board = r.part("photo_board", hat(0, PH_Y, FRONT - .035), (0, hyaw, 0), touch=dict(sounds=["wood_0"], volume=.25))
board.box((1.06, .69, .050), (0, 0, .017), "b_oak", bevel=.010)
for s in (-1, 1):
    ear(board, (s * .045, .325, .018), (s * .125, .470, .022), (0, 0, 1), .070, .034, "b_oak", "b_beam", n=9, seg=10, proud=.004)
r.spot("pictures", hat(0, PH_Y, FRONT + .008), (0, hyaw, 0), name="photo", size=[.85, .48])

MQ = c0 - n0 * 1.70 + UP * 1.40 + t0 * .004
over = r.part("moon_picture", tuple(MQ), (0, yaw_of(t0), 0), touch=dict(sounds=["wood_0"], volume=.25))
RM = .29
over.lathe([(RM - .035, 0), (RM - .035, .020), (RM - .022, .032), (RM - .004, .030), (RM + .012, .040), (RM + .030, .034), (RM + .038, .014), (RM + .036, 0), (RM - .035, 0)][::-1], (0, 0, 0), "b_beam", 56, (90, 0, 0), caps=False)
n = 56
pts = [(0, 0, .010), *((math.cos(2 * math.pi * i / n) * (RM - .03), math.sin(2 * math.pi * i / n) * (RM - .03), .010) for i in range(n))]
take(over, pts, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], "b_art", [(.25 - q[0] / (RM - .03) * .232, .75 + q[1] / (RM - .03) * .232) for q in pts], lambda q: Vector((0, 0, 1)))
over.lathe([(RM, 0), (RM, .006)], (0, 0, 0), "ink", 40, (90, 0, 0))

shelf = r.part("mantel_things", hat(0, MANTEL + .0005, FRONT + .10), (0, hyaw, 0), touch=dict(sounds=["tink_0", "tink_1"], volume=.3))
wicks = []
for x, h in ((-.86, .20), (-.72, .15), (.88, .18)):
    shelf.lathe([(.046, 0), (.048, .004), (.040, .012), (.018, .020), (.011, .034), (.015, .046), (.009, .060), (.009, h - .05), (.014, h - .038), (.011, h - .026), (.024, h - .010), (.026, h - .004), (.013, h), (.0115, h)], (x, 0, -.01 + .03 * (x < -.8)), "brass", 20)
    wicks.append((x, h, -.01 + .03 * (x < -.8)))
    f.candle(shelf, (x, h - .004, -.01 + .03 * (x < -.8)), .0105, .11, "ivory")
for i, (x, h, z) in enumerate(wicks):
    r.spot("flame", hat(x, MANTEL + h + .112, FRONT + .10 + z), name="mantel_candle", size=[.022, .045, .022], light=dict(colour="#ffc27a", power=.55, reach=2.6) if i != 1 else None)


def hare(p, at, yaw, s, mat):
    """A hare sitting up, in one piece of whatever it is made of. 1 is .30 m to the tips of its ears."""
    h = In(p, at, (0, yaw, 0))
    v = lambda *q: tuple(c * s for c in q)
    body = [((0, .004, -.012), .046, .060), ((0, .020, -.014), .054, .070), ((0, .055, -.012), .052, .064), ((0, .095, .004), .041, .049), ((0, .130, .018), .030, .036), ((0, .155, .026), .024, .029), ((0, .165, .030), .012, .014)]
    h.loft([oval(v(*c), (a * s, 0, 0), (0, 0, b * s), 12) for c, a, b in body], mat)
    head = [((0, .168, -.006), .010, .010), ((0, .172, .006), .023, .023), ((0, .172, .026), .027, .028), ((0, .166, .048), .021, .022), ((0, .160, .066), .013, .013), ((0, .158, .073), .005, .005)]
    h.loft([oval(v(*c), (a * s, 0, 0), (0, b * s, 0), 10) for c, a, b in head], mat)
    for q in (-1, 1):
        ear(h, v(q * .010, .186, .012), v(q * .026, .300, -.014), (q * .3, 0, 1), .028 * s, .013 * s, mat, n=6, seg=7)
        h.loft([oval(v(q * .038, y, z), (a * s, 0, 0), (0, 0, b * s), 9) for y, z, a, b in ((.004, .000, .018, .040), (.022, -.004, .024, .046), (.052, -.010, .021, .036), (.074, -.012, .010, .018))], mat)
        h.loft([oval(v(q * .034, y, .044), (.011 * s, 0, 0), (0, 0, b * s), 7) for y, b in ((.001, .024), (.009, .026), (.015, .016))], mat)
        h.tube([v(q * .019, .105, .034), v(q * .021, .055, .046), v(q * .022, .010, .050)], [.012 * s, .009 * s, .009 * s], mat, 9, _smooth=True)
        h.loft([oval(v(q * .022, y, .054), (.010 * s, 0, 0), (0, 0, b * s), 7) for y, b in ((.001, .016), (.008, .016), (.012, .010))], mat)
    h.ball(.018 * s, v(0, .034, -.084), mat, seg=12)


hr_ = r.part("china_hare", hat(.60, MANTEL + .001, FRONT + .10), (0, hyaw, 0), grab=dict(name="Hare", mass=.3, sounds=["tink_1"], volume=.4), shatter=dict(of="china", broken="china_hare_bits", mends=600, count=26), turned=True, loose=True)
hare(hr_, (0, 0, 0), 118, .82, "b_china")


def sherds(name, at, colours, across, n=7, seed=1, thick=.004, mat="b_china"):
    """What is left of something made of china, lying as it would on a floor."""
    p = r.part(name, at, loose=True, turned=True)
    luck = random.Random(seed)
    for i in range(n):
        a, d = i * 2.4 + luck.random(), across * math.sqrt((i + .4) / n) * .8
        rad = across * luck.uniform(.18, .34)
        k = luck.randint(4, 6)
        out = [(math.cos(2 * math.pi * j / k + a) * rad * luck.uniform(.6, 1.1), math.sin(2 * math.pi * j / k + a) * rad * luck.uniform(.6, 1.1)) for j in range(k)]
        p.prism(out, thick, (math.cos(a) * d, .002 + luck.uniform(0, .006), math.sin(a) * d), mat, (luck.uniform(-14, 14), 0, luck.uniform(-14, 14)), colour=colours[i % len(colours)])
    return p


sherds("china_hare_bits", hat(.60, MANTEL + .001, FRONT + .10), ("#ffffff", "#f3efe6"), .09, 8, 2)
jar = r.part("spill_jar", hat(.74, MANTEL + .001, FRONT + .11), (0, hyaw, 0), touch=dict(sounds=["tink_2"], volume=.3))
jar.lathe([(.026, 0), (.030, .003), (.036, .03), (.035, .06), (.028, .085), (.031, .098), (.028, .098), (.025, .085), (.030, .055), (.028, .010), (0, .008)], (0, 0, 0), "b_china", 20, colour="#6f93a8")
for i in range(5):
    a = i * 1.3
    jar.tube([(math.cos(a) * .010, .012, math.sin(a) * .010), (math.cos(a) * .027, .205 + .012 * (i % 3), math.sin(a) * .027)], .0017, "b_oak", 5)
taper = r.part("taper", hat(.74, MANTEL + .012, FRONT + .11), (0, hyaw, 0), grab=dict(name="Taper, lit", mass=.02, tags_out=["Fire", "Hot"], tip=[0, .245, 0], radius=.03, home_after=60), loose=True, turned=True)
taper.tube([(0, 0, 0), (.001, .12, 0), (0, .235, 0)], .0021, "b_oak", 6)
taper.tube([(0, .226, 0), (.001, .243, 0)], .0024, "ink", 6)
taper.ball(.0042, (.001, .246, 0), "b_ember", (1, 1.6, 1), 8)

# Tools for it, on a stand; the poker will do for a burglar.
tools_ = r.part("fire_stand", hat(-1.05, .001, FRONT + .20), (0, hyaw, 0), solid=True)
tools_.lathe([(.085, 0), (.088, .005), (.080, .012), (.030, .020), (.014, .034), (.010, .05)], (0, 0, 0), "iron", 28)
tools_.tube([(0, .03, 0), (0, .62, 0)], .008, "iron", 10)
tools_.curve([(-.075, .575, .02), (-.05, .56, .014), (0, .565, 0), (.05, .56, .014), (.075, .575, .02)], .006, "iron", 8)
tools_.lathe([(.008, 0), (.015, .012), (.017, .026), (.010, .040), (0, .043)], (0, .615, 0), "brass", 16)
for x in (-.07, .07):
    tools_.tube([(x, .60, .024), (x, .585, .032), (x, .57, .026)], .005, "iron", 7)


def iron_tool(name, x, what, **g):
    t = r.part(name, tools_at(x), (0, hyaw, 0), grab=dict(name=what, mass=.7, sounds=["metal_0", "metal_1"], volume=.35, **g), loose=True, turned=True)
    t.tube([(0, -.50, 0), (0, .0, 0)], .0058, "iron", 8)
    t.lathe([(.006, 0), (.010, .008), (.0105, .05), (.012, .09), (.009, .10), (0, .103)], (0, -.005, 0), "brass", 14)
    return t


tools_at = lambda x: tuple(place(tools_.at, (0, hyaw, 0)) @ Vector((x, .56, .036)))
pk = iron_tool("poker", -.07, "Poker", tags_out=["Weapon", "Damage", "DamageSharp", "DamageBlunt"], tip=[0, -.49, 0], radius=.05)
pk.tube([(0, -.42, 0), (0, -.455, .016), (0, -.475, .034)], [.0058, .005, .002], "iron", 7, _smooth=True)
br = iron_tool("hearth_brush", .07, "Hearth brush")
br.lathe([(.012, -.40), (.026, -.392), (.027, -.37), (.012, -.355)], (0, 0, 0), "b_beam", 18)
br.lathe([(.040, -.505), (.043, -.50), (.027, -.392), (.0, -.39)], (0, 0, 0), "b_straw", 18, wobble=.10)


def basket(p, at, rx, rz, h, mat="b_straw", rim=.012, seg=24, flare=1.14, wall=.010):
    """Willow, woven round stakes: every other row goes the other side of each."""
    q = In(p, at)
    n = 7
    def skin_(inner):
        rings = []
        for j in range(n + 1):
            t = j / n
            k = (.90 + (flare - .90) * t ** .8)
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                w = 1 + .013 * math.cos(math.pi * (i + j)) * (0 < j < n)
                ring.append((math.cos(a) * (rx * k * w - inner), .004 + h * t + inner * .4 * (t == 0), math.sin(a) * (rz * k * w - inner)))
            rings.append(ring)
        return rings
    out, inn = skin_(0), skin_(wall)
    pts, faces = [], []
    for rings_, flip in ((out, False), (inn, True)):
        o = len(pts)
        pts += [c for g in rings_ for c in g]
        for j in range(n):
            for i in range(seg):
                a, b = o + j * seg + i, o + j * seg + (i + 1) % seg
                w = (a, a + seg, b + seg, b)
                faces.append(w[::-1] if flip else w)
        faces.append(tuple(range(o, o + seg)) if not flip else tuple(range(o, o + seg))[::-1])
    b_ = bmesh.new()
    layer = b_.loops.layers.uv.new("UVMap")
    vs_ = [b_.verts.new(q.q(*c)) for c in pts]
    per = math.pi * (rx + rz)
    tu, tv = r.tiles(mat)
    for w in faces:
        g = b_.faces.new([vs_[i] for i in w])
        for l, i in zip(g.loops, w):
            c = pts[i]
            u = math.atan2(c[2], c[0]) / (2 * math.pi) * per
            l[layer].uv = (u / tu, c[1] / tv) if len(w) == 4 else (c[0] / tu, c[2] / tv)
        us = [l[layer].uv.x for l in g.loops]
        if len(w) == 4 and max(us) - min(us) > per / tu / 2:
            for l in g.loops:
                if l[layer].uv.x < 0:
                    l[layer].uv.x += per / tu
    p._take(b_, mat, Matrix(), uv="keep", soft_to=60)
    for k_, y, w in ((flare, h, rim), (.90, .008, rim * .8)):
        line = [q.q(math.cos(2 * math.pi * i / seg) * (rx * k_ - wall / 2), y + .004 + w * .22 * math.sin(i * math.pi * .5), math.sin(2 * math.pi * i / seg) * (rz * k_ - wall / 2)) for i in range(seg + 1)]
        p.tube(line, w * .72, mat, 5, _smooth=True)


bk_at = hat(1.28, .001, FRONT + .10)
bk = r.part("log_basket", bk_at, (0, hyaw + 12, 0), solid=True, burn=dict(takes=18, burnt="log_basket_ash", flame=1.2))
basket(bk, (0, 0, 0), .23, .17, .25)
for s in (-1, 1):
    bk.curve([(s * .245, .245, -.05), (s * .275, .32, -.03), (s * .280, .34, 0), (s * .275, .32, .03), (s * .245, .245, .05)], .0085, "b_straw", 7)
# The low ones are short, or they come through the basket. The three on top lie across the rim.
for i, (x, z, y, t, lg) in enumerate(((-.105, 0, .05, 8, .055), (.0, 0, .05, -6, .085), (.105, 0, .05, 4, .055), (-.055, .01, .14, 12, .080), (.050, -.01, .14, -9, .085),
                                      (-.085, -.02, .28, -7, .15), (.080, .01, .28, 9, .15), (-.005, .01, .36, 3, .15))):
    c, s_ = math.cos(math.radians(t)), math.sin(math.radians(t))
    settle(bk, lambda: log(bk, (x - s_ * lg, y, z - lg), (x + s_ * lg, y, z + lg), .044 - .004 * (i % 3)), tilt=9)
f.ash(r, bk_at, .26, 31, "log_basket_ash")


# -- to sit in ----------------------------------------------------------------------------------------------------------------------------
def pillow(p, at, size, mat, rot=(0, 0, 0), cord=None, thick=.42, seed=0):
    """Two squares of cloth sewn together and stuffed. It lies flat until rot stands it up."""
    m, n = place(at, rot), 7
    w, d = size if isinstance(size, tuple) else (size, size)
    luck = random.Random(seed + round(w * 1000))
    a0, a1 = luck.uniform(0, 6), luck.uniform(0, 6)

    def edge(a, b):
        dip = lambda c: 1 - .085 * (1 - c * c)
        return a * w / 2 * dip(b), b * d / 2 * dip(a)

    def face_(k):
        def at_(u, v):
            a, b = 2 * u - 1 if k > 0 else 1 - 2 * u, 2 * v - 1
            a, b = math.sin(a * 1.45) / math.sin(1.45), math.sin(b * 1.45) / math.sin(1.45)
            x, z = edge(a, b)
            fat = max(0, (1 - a ** 4) * (1 - b ** 4)) ** .5
            y = k * min(w, d) * thick / 2 * fat * (1 + .10 * math.sin(3 * a + a0) * math.sin(2.6 * b + a1))
            return m @ Vector((x, y, z))
        return at_
    for k in (1, -1):
        p.sheet(face_(k), n, n, mat, soft_to=85)
    line = []
    for a, b, da, db in ((-1, -1, 1, 0), (1, -1, 0, 1), (1, 1, -1, 0), (-1, 1, 0, -1)):
        for i in range(6):
            c, e = a + da * 2 * i / 6, b + db * 2 * i / 6
            c, e = math.sin(c * 1.45) / math.sin(1.45), math.sin(e * 1.45) / math.sin(1.45)
            x, z = edge(c, e)
            line.append(m @ Vector((x * .995, 0, z * .995)))
    p.tube([*line, line[0]], .0052, cord or mat, 5, _smooth=True)


def armchair(name, at, yaw, cloth, lining, wood="b_dark", seed=1):
    """A wing chair whose wings went up instead of round."""
    p = r.part(name, at, (0, yaw, 0), solid=True, lm=0, seat=dict(at_local=[0, .435, .05], text="Sit by the fire"), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35),
               burn=dict(takes=20, burnt=name + "_ash", flame=1.0))
    x_ = Vector((1, 0, 0))
    # What it all stands on, and the front edge you hook your heels under.
    p.loft([oval((0, y, z), (w, 0, 0), (0, 0, d), 20, .42) for y, z, w, d in ((.155, 0, .300, .325), (.170, 0, .325, .345), (.285, .005, .332, .350), (.300, .005, .318, .338))], cloth)
    f._pad(p, (.545, .155, .60), (0, .368, .055), cloth, 0, crown=.42, cord=lining, n=6)
    # Arms, rolled over outwards.
    for s in (-1, 1):
        prof = [(.268, .20), (.262, .36), (.266, .50), (.272, .555), (.292, .598), (.328, .618), (.372, .610), (.402, .578), (.405, .538), (.384, .508), (.366, .488), (.362, .40), (.360, .20)]
        rows = []
        for t, k, up in ((-.33, .94, .020), (-.10, 1, .010), (.15, 1, .0), (.32, 1, -.004), (.345, .97, -.006), (.360, .86, -.008)):
            mid = (.325, .42)
            rows.append([(s * (mid[0] + (x - mid[0]) * k), mid[1] + (y - mid[1]) * k + up * (y > .45), t) for x, y in prof])
        p.loft(rows, cloth)
        front_ = [(s * x, y, .349) for x, y in prof]
        p.tube([*front_, front_[0]], .0058, lining, 5, _smooth=True)
        p.lathe([(.022, 0), (.019, .006), (.008, .010), (0, .011)], (s * .335, .560, .358), "brass", 14, (90, 0, 0))
    # The back leans as far as is polite. Then it is ears.
    back_z = lambda y: -.245 - .20 * (y - .30) - .10 * max(0, y - .55) ** 2
    ys = [.20, .30, .42, .54, .66, .76, .83, .865]
    wd = [.30, .315, .325, .325, .315, .292, .235, .13]
    dp = [.070, .080, .085, .083, .078, .070, .056, .030]
    p.loft([oval((0, y, back_z(y)), (w, 0, 0), (0, .02, d), 20, .62) for y, w, d in zip(ys, wd, dp)], cloth)
    for i, (x, y) in enumerate(((-.13, .56), (.13, .56), (0, .66), (-.17, .74), (.17, .74))):
        p.ball(.0125, (x, y, back_z(y) + (.083 if y < .7 else .070)), lining, (1, 1, .5), 10)
    for s in (-1, 1):
        ear(p, (s * .150, .735, back_z(.735) - .002), (s * .225, 1.165, back_z(1.165) + .075), (s * .10, 0, 1), .245, .095, cloth, lining, n=9, seg=10)
    for sx in (-1, 1):
        for sz in (-1, 1):
            f._leg(p, (sx * (.262 + .02), 0, sz * .285 + .005), (sx * .250, .168, sz * .262 + .005), .013, .024, wood, 14)
    f.ash(r, at, .42, seed, name + "_ash")
    return p


armchair("fireside_chair", (-.62, 0, 4.98), -112, "b_moss", "b_carrot", seed=41)
armchair("other_chair", (-.86, 0, 2.98), -52, "b_carrot", "linen", seed=42)


def dish(p, at, rot, rad, colour, band=None, seg=22):
    d = In(p, at, rot)
    d.lathe([(rad * .66, .006), (rad * .985, .018), (rad * .985, .0215), (rad * .80, .0155), (rad * .62, .0095), (0, .007)], (0, 0, 0), "b_china", seg, caps=False, colour=lambda co: (band if band and rad * .79 < (d.m.inverted() @ co).xz.length else colour))


def ear_chair(name, at, yaw, seat="b_moss", wood="b_beam", h=.455, **k):
    """A plain chair with a back like the back of a hare's head."""
    p = r.part(name, at, (0, yaw, 0), solid=True, seat=dict(at_local=[0, h, .02]), touch=dict(sounds=["wood_0"], volume=.25), **k)
    p.loft([oval((0, y, 0), (w, 0, 0), (0, 0, d), 22, .75) for y, w, d in ((h - .052, .190, .180), (h - .046, .205, .195), (h - .030, .212, .202), (h - .020, .208, .198))], wood)
    p.loft([oval((0, y, .004), (w, 0, 0), (0, 0, d), 22, .75) for y, w, d in ((h - .021, .186, .176), (h - .008, .193, .183), (h + .008, .184, .174), (h + .016, .140, .132), (h + .017, .05, .05))], seat)
    feet = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, b = (sx * .205, 0, sz * .20 - .01), (sx * .150, h - .040, sz * .140)
            f._leg(p, a, b, .012, .0185, wood, 12)
            feet.append(Vector(a).lerp(Vector(b), .36))
    for i, j in ((0, 1), (2, 3)):
        p.tube([tuple(feet[i]), tuple((feet[i] + feet[j]) / 2), tuple(feet[j])], [.007, .0105, .007], wood, 8, _smooth=True)
    p.tube([tuple((feet[0] + feet[1]) / 2), tuple((feet[2] + feet[3]) / 2)], .008, wood, 8)
    for s in (-1, 1):  # each ear is one stick, steamed and brought back to where it began
        ring = [(.030, h - .03, -.158), (.018, h + .16, -.188), (.028, h + .33, -.224), (.072, h + .47, -.262), (.118, h + .535, -.284), (.150, h + .50, -.280), (.156, h + .36, -.244), (.140, h + .18, -.204), (.118, h - .03, -.158)]
        p.curve([(s * x, y, z) for x, y, z in ring], [.0125, .012, .0115, .011, .0105, .011, .0115, .012, .0125], wood, 6, 2)
        mid = [(.074, h - .02, -.160), (.079, h + .17, -.194), (.092, h + .34, -.236), (.112, h + .505, -.276)]
        line, _ = through(mid, 0, 3)
        p.loft([oval((s * q.x, q.y, q.z), (s * w, 0, 0), (0, 0, .0045), 8, .7) for q, w in zip(line, [.015 + .021 * math.sin(math.pi * min(1, i / (len(line) - 1) * 1.02)) ** .8 for i in range(len(line))])], wood)
    p.tube([(-.134, h + .19, -.204), (0, h + .195, -.222), (.134, h + .19, -.204)], .0085, wood, 8, _smooth=True)
    return p


TX, TZ = 1.16, 6.62
tb = r.part("round_table", (TX, 0, TZ), (0, 0, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.3))
f.round_table(tb, (0, 0, 0), .50, .72, "b_oak", "b_beam", yaw=20, thick=.034)
ear_chair("chair_a", (TX - .30, 0, TZ + .70), 158, "b_carrot")
ear_chair("chair_b", (TX + .42, 0, TZ - .74), -32, "b_moss")

# -- books, in shelves that were cut to the wall ------------------------------------------------------------------------------------------------
def fitted(p, hull, right, s0, s1, deep, levels, top, mat, end=.030, plinth=.07, back=True):
    """Shelves let in against a wall that leans over them: upright in front, whatever shape is left behind. Gives the front corners."""
    a, b = by(hull, s0, right, 0, deep)[0], by(hull, s1, right, 0, deep)[0]
    way = (b - a).normalized()
    out = Vector((-way.z, 0, way.x))
    if out.dot(hull.frame((s0 + s1) / 2)[0] - a) < 0:
        out = -out
    def wall_(s, y):
        return by(hull, s, right, y, -.01)[0]
    for s, q, d in ((s0, a, way), (s1, b, -way)):
        slab(p, [q, q + UP * top, *(wall_(s, top * (1 - i / 10)) for i in range(11))], d * end, mat, uv_all=lambda c: (c.dot(out), c.y))
    for y, t, lip in [*((y, .024, .0) for y in levels), (top, .034, .022)]:
        o = way * (lip * 1.2 or -.012)  # housed in the ends, or over them
        ed = [wall_(s1 + (s0 - s1) * i / 8, y) + o * (1 - i / 4) for i in range(9)]
        slab(p, [a + UP * y + out * lip - o, b + UP * y + out * lip + o, *ed], UP * t, mat, uv_all=lambda c: (c.dot(out) + c.y, c.dot(way)))
    c, d = a + way * .012 - out * .02, b - way * .012 - out * .02
    slab(p, [c, d, d + UP * (levels[0] + .004), c + UP * (levels[0] + .004)], -out * .02, mat, uv_all=lambda c: (c.y, c.dot(way)))
    # A face frame, and a rail under the top.
    for q, d in ((a, way), (b, -way)):
        slab(p, [q + d * w + out * .001 + UP * h for w, h in ((.003, 0), (.05, 0), (.05, top - .003), (.003, top - .003))], out * .014, mat, uv_all=lambda c: (c.dot(way), c.y))
    slab(p, [a + way * .05 + UP * (top - .062) + out * .001, b - way * .05 + UP * (top - .062) + out * .001, b - way * .05 + UP * top + out * .001, a + way * .05 + UP * top + out * .001], out * .011, mat, uv_all=lambda c: (c.y, c.dot(way)))
    return a, b, way, out


case = r.part("bookcase", solid=True, lm=.8)
SH = (.075, .42, .76, 1.08)
ca, cb, cway, cout = fitted(case, HALL, True, .588, .800, .47, SH, 1.42, "b_beam")
long_ = (cb - ca).length
lib = r.part("books", touch=dict(sounds=["book_0", "book_1"], volume=.4), lm=.5)
for i, y in enumerate(SH):
    w = long_ - .16
    room_up = (SH[i + 1] if i < 3 else 1.42) - y - .024
    for k, (c0_, w_) in enumerate((((-w / 4, w * .42), (w / 4, w * .40)) if i % 2 else ((-w * .20, w * .54), (w * .34, w * .24)))):
        q = (ca + cb) / 2 + cway * c0_ - cout * .115 + UP * (y + .0245)
        if (i, k) in ((0, 1), (2, 1)):  # the ones that are being read
            for j, (bw, bd, bt, c) in enumerate(((.25, .18, .034, "#5f3b33"), (.225, .165, .026, "#8b8a5a"), (.20, .15, .040, "#3f5a68"))[:3 if i else 2]):
                m = place(tuple(q + UP * (.0004 + sum((.0345, .0265)[:j]))), (0, yaw_of(cout) + 90 + (4, -7, 11)[j], 0))
                tome = In(lib, tuple(m.translation), (0, yaw_of(cout) + (4, -7, 11)[j], 0))
                for y in (.0015, bt - .0015):
                    tome.box((bw, .003, bd), (0, y, 0), "b_book", bevel=0, colour=c)
                tome.box((bw, bt - .001, .004), (0, bt / 2, bd / 2 + .001), "b_book", bevel=0, colour=c)
                tome.box((bw - .010, bt - .005, bd - .006), (0, bt / 2, 0), "b_book", bevel=0, colour="#e6dbc0")
            continue
        f.books(lib, tuple(q), w_, "b_book", rng, yaw_of(cout), h=min(.25, room_up - .055), d=.17)
topper = r.part("bookcase_top", tuple((ca + cb) / 2 - cout * .13 + UP * 1.4545), (0, yaw_of(cout), 0), touch=dict(sounds=["rustle_0", "rustle_1"], volume=.3), lm=0)
flora.pot(topper, (-.42, 0, 0), .085, .13, "b_china", saucer="b_china")
ivy = random.Random(6)
for k in range(6):
    a = k * 1.05 + .4
    dx, dz = math.sin(a) * .16, abs(math.cos(a)) * .16
    flora.vine(topper, [(-.42, .115, 0), (-.42 + dx * .5, .16, dz * .5 + .02), (-.42 + dx * 1.2, .10, dz + .07), (-.42 + dx * 1.7, -.10 - .10 * (k % 3), .185 + .01 * k)], "b_leaf", rng=ivy, spacing=.05, size=.058, r=.0032)
f.books(topper, (.30, 0, .0), .26, "b_book", rng, 0, h=.20, d=.14)
# -- the clock, which has ears too ---------------------------------------------------------------------------------------------------------------
kq, kyaw = by(HALL, .494, False)
km = place(kq, (0, kyaw, 0))
kat = lambda x, y, z: tuple(km @ Vector((x, y, z)))
CZ = .295
clock_ = r.part("clock", tuple(kq), (0, kyaw, 0), solid=True, clock=dict(hour="clock_hour", minute="clock_minute", second="clock_second"), touch=dict(sounds=["bell_deep"], volume=.3, cooldown=2))
clock_.box((.37, .050, .27), (0, .025, CZ), "b_dark", bevel=.010)
clock_.box((.335, .27, .235), (0, .185, CZ), "b_beam", bevel=.008)
clock_.box((.215, .165, .014), (0, .185, CZ + .121), "b_oak", bevel=.006)
for y, w in ((.325, .352), (.342, .315), (1.085, .315), (1.105, .350)):
    clock_.box((w, .020, .19 + (w - .25) * .6), (0, y, CZ), "b_dark", bevel=.007)
# The case is open in front, behind an oval of glass.
TR = [(-.125, .35), (.125, .35), (.125, 1.077), (-.125, 1.077)]
hole_ = [(math.cos(a) * .072, .74 + math.sin(a) * .245) for a in (2 * math.pi * i / 40 for i in range(40))]
vs, fs = cut(TR, [hole_])
take(clock_, [(q.x, q.y, CZ + .090) for q in vs], fs, "b_beam", [tuple(q) for q in vs], lambda q: Vector((0, 0, 1)))
tunnel(clock_, [[(x, y, CZ + .090) for x, y in hole_], [(x, y, CZ + .074) for x, y in hole_]], "b_dark", (0, .74, CZ + .05), closed=True)
for x in (-.125, .125):
    take(clock_, [(x, .35, CZ - .09), (x, .35, CZ + .09), (x, 1.077, CZ + .09), (x, 1.077, CZ - .09)], [(0, 1, 2, 3)], "b_beam", [(0, .35), (.18, .35), (.18, 1.077), (0, 1.077)], lambda q, x=x: Vector((x, 0, 0)))
clock_.box((.25, .727, .012), (0, .7135, CZ - .082), "b_dark", bevel=0)
for x in (-.112, .112):
    clock_.box((.004, .727, .15), (x, .7135, CZ), "b_dark", bevel=0)
clock_.tube([(x * 1.03, .74 + (y - .74) * 1.01, CZ + .092) for x, y in [*hole_, hole_[0]]], .0055, "brass", 7, _smooth=True)
# The head: a round box, a brass ring, a dial, and what everything here has on top.
DY, DR = 1.335, .118
clock_.lathe([(.186, -.115), (.192, -.108), (.192, .080), (.186, .092), (.150, .095), (.146, .086)], (0, DY, CZ), "b_beam", 48, (90, 0, 0), caps=False)
clock_.lathe([(0, -.115), (.186, -.115)][::-1], (0, DY, CZ), "b_beam", 48, (90, 0, 0), caps=False)
clock_.box((.33, .085, .20), (0, 1.155, CZ), "b_beam", bevel=.010)
hoop(clock_, [(.120, .078), (.120, .092), (.128, .104), (.142, .104), (.150, .094), (.150, .078)], (0, DY, CZ), "brass", 48, 0)
clock_.lathe([(.146, 0), (.146, .080)], (0, DY, CZ), "ivory", 48, (90, 0, 0))
for i in range(0, 60, 5):
    a = math.radians(i * 6)
    big = True
    clock_.box((.0055 if big else .0018, .016 if big else .007, .0012), (math.sin(a) * (.106 - .005 * big), DY + math.cos(a) * (.106 - .005 * big), CZ + .0806), "ink", (0, 0, -i * 6), bevel=0)
for s in (-1, 1):
    ear(clock_, (s * .075, DY + .155, CZ + .01), (s * .145, DY + .405, CZ - .005), (0, 0, 1), .115, .050, "b_beam", "b_oak", n=12, seg=14, proud=.004)
for name, z, ln, w, mat in (("clock_hour", .0835, .062, .0085, "ink"), ("clock_minute", .0875, .096, .0060, "ink"), ("clock_second", .0910, .098, .0016, "b_carrot")):
    h_ = r.part(name, kat(0, DY, CZ + z), (0, kyaw, 0), turned=True, loose=True, parent=clock_)
    h_.plate([(-w * .5, -.018), (w * .5, -.018), (w * .55, ln * .55), (w * 1.1, ln * .72), (0, ln), (-w * 1.1, ln * .72), (-w * .55, ln * .55)] if w > .002 else [(-w, -.024), (w, -.024), (w * .5, ln), (-w * .5, ln)], .0016, (0, 0, 0), mat)
    h_.lathe([(.007, 0), (.006, .002), (0, .0025)], (0, 0, 0), "brass", 12, (90, 0, 0))
pend = r.part("pendulum", kat(0, 1.06, CZ + .02), (0, kyaw, 0), turned=True, loose=True, idle=dict(rock=[0, 0, 3.2], period=2.154))
pend.tube([(0, 0, 0), (0, -.42, 0)], .003, "brass", 8)
pend.lathe([(0, -.010), (.030, -.0085), (.046, 0), (.030, .0085), (0, .010)], (0, -.42, 0), "brass", 28, (90, 0, 0))
r.spot("sound", kat(0, .9, CZ + .1), name="ticking", clip="Burrow/loop_tick", volume=.30, reach=5.5, near=.7)

# -- the bed in the wall ------------------------------------------------------------------------------------------------------------------------------
bm_ = place(BED[0] + bed_way * 3.1, (0, yaw_of(-bed_way), 0))
bat = lambda x, y, z: tuple(bm_ @ Vector((x, y, z)))
bed_yaw = yaw_of(-bed_way)
FRONT_Z = 3.1 - HALL.wide(.81)
BACK_Z = 3.1 - BED_DEEP
low_at = lambda l: BED_UP - BED_T * max(0, 1 - min(1, abs(l) / BED_L) ** 3.64) ** .275
bed = r.part("bed", bat(0, 0, 0), (0, bed_yaw, 0), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), lm=0)
ls = [-.965 + 1.93 * i / 24 for i in range(25)]
prof = [(l, max(low_at(l) + .008, .44)) for l in ls] + [(l, .640 + .012 * math.cos(l * 1.6) - .05 * smooth((abs(l) - .90) / .08) * 0) for l in ls[::-1]]
prof = [(l, min(y, .64) if i < 25 else max(y, low_at(l) + .012)) for i, (l, y) in enumerate(prof)]
mid_y = .55
bed.loft([[(l * k, mid_y + (y - mid_y) * k2, z) for l, y in prof] for z, k, k2 in ((BACK_Z + .012, .985, .8), (BACK_Z + .03, 1, .97), (0, 1, 1), (FRONT_Z - .04, 1, .97), (FRONT_Z - .012, .985, .8))], "linen")


def quilt(u, v):
    l, w = -.90 + 1.24 * u, v
    z = BACK_Z + .03 + (FRONT_Z - BACK_Z - .015) * min(1, w / .90)
    y = max(.668, low_at(l) + .034) + .013 * noise.noise(Vector((l * 4, z * 4, 1))) + .010 * abs(math.sin(l * math.pi / .2067)) * abs(math.sin(z * math.pi / .1633))
    y += .05 * math.exp(-((l + .1 + .1 * z) / .16) ** 2) + .045 * math.exp(-((l + .42 - .12 * z) / .13) ** 2)
    if w > .90:
        k = (w - .90) / .10
        z += .030 * math.sin(k * 1.57)
        y -= .13 * k ** 1.3
    if u > .93:  # turned back at the top
        y += .022 * smooth((u - .93) / .03)
    return l, y, z


nu, nv = 28, 16
qp = [quilt(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]
take(bed, qp, [(i * (nv + 1) + j, i * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j) for i in range(nu) for j in range(nv)], "b_art", [(.503 + .494 * i / nu, .503 + .494 * j / nv) for i in range(nu + 1) for j in range(nv + 1)], lambda q: Vector((0, .8, .4)), soft_to=60)
hem = [quilt(i / nu, 1) for i in range(nu + 1)]
bed.tube([(x, y, z) for x, y, z in hem], .009, "b_carrot", 6, _smooth=True)
head = [quilt(1, j / nv) for j in range(nv + 1)]
bed.tube(head, .011, "b_carrot", 6, _smooth=True)
pillow(bed, (.70, .775, -.12), (.40, .56), "linen", (0, 6, 50), None, .40)
pillow(bed, (.62, .775, .06), (.38, .52), "linen", (4, -9, 44), None, .40, 3)
pillow(bed, (.44, .805, .06), .30, "b_carrot", (0, 14, 56), "b_moss", .46)
r.spot("seat", bat(.05, .70, .10), (0, bed_yaw, 0), name="bed_seat", lie=True, text="Lie down")
# A rod, and half a curtain on it. The other half was eaten.
drape = r.part("curtain", bat(-.70, 1.655, FRONT_Z - .06), (0, bed_yaw, 0), touch=dict(sounds=["cloth_0"], volume=.35), lm=0)
drape.tube([(-.165, 0, 0), (1.565, 0, 0)], .008, "brass", 10)
fold = lambda u, v: (-.135 + .50 * u * (1 - .50 * math.sin(math.pi * min(1, v * 1.02)) ** 2), -.024 - .955 * v - .012 * math.cos(u * 6 * 2 * math.pi) * (v > .98), .030 * math.sin(u * 6.5 * 2 * math.pi) * (.6 + .4 * v))
drape.sheet(lambda u, v: fold(u, v), 40, 7, "b_moss", thick=.004, soft_to=80)
for i in range(7):
    x = -.128 + .079 * i
    drape.tube([(x, math.cos(a) * .0135 - .003, math.sin(a) * .0135) for a in (2 * math.pi * k / 12 for k in range(13))], .0022, "brass", 5, _smooth=True)
drape.curve([(-.155, -.50, .02), (-.04, -.53, .066), (.10, -.51, .052), (.140, -.485, 0), (.03, -.50, -.055), (-.10, -.49, -.045), (-.155, -.50, .02)], .008, "b_carrot", 7)
# Somewhere to put a book down, and a light that will not wake anybody.
ledge = r.part("bed_shelf", bat(.18, 1.26, BACK_Z), (0, bed_yaw, 0))
ledge.box((.80, .022, .135), (0, 0, .0675), "b_beam", bevel=.005)
for x in (-.27, .27):
    ledge.plate([(0, 0), (.09, 0), (.086, -.018), (.04, -.035), (.018, -.09), (0, -.10)], .018, (x + .009, -.011, .004), "b_beam", (0, -90, 0), bevel=.003)
f.books(ledge, (-.18, .011, .070), .30, "b_book", rng, 0, h=.17, d=.11)
r.mat("b_night", "#d9672b", glow="#ff7a2c", power=.8, gloss=.45)
night = r.part("night_light", bat(.44, 1.272, BACK_Z + .070), (0, bed_yaw, 0), lamp=dict(bulb="b_night", light=dict(colour="#ff9a50", power=1.1, reach=2.4, at=[0, .10, .05])), loose=True)
flora.mushroom(night, (0, 0, 0), .125, "b_night", "b_china", random.Random(2))
flora.mushroom(night, (.062, 0, .018), .070, "b_night", "b_china", random.Random(7))
r.light(bat(.40, 1.36, BACK_Z + .22), "#ffa862", .7, 2.6, bulb=.15)

# -- the window seat --------------------------------------------------------------------------------------------------------------------------------------
sy = yaw_of(-WT)
sm = place(WC, (0, sy, 0))
sat = lambda x, y, z: tuple(sm @ Vector((x, y, z)))
bench = r.part("window_seat", tuple(WC), (0, sy, 0), solid=True)
BH, BD, BW = .395, .50, 1.12
bench.prism([(-BW, -.01), (BW, -.01), (BW, BD - .10), (BW - .03, BD - .03), (BW - .10, BD), (-BW + .10, BD), (-BW + .03, BD - .03), (-BW, BD - .10)], .034, (0, BH - .034, 0), "b_oak", bevel=.009, uv_all=lambda c: (c.z + c.y, c.x))
bench.box((2 * BW - .10, .07, BD - .07), (0, .035, (BD - .09) / 2), "b_dark", bevel=.006)
bench.box((2 * BW - .13, BH - .10, .018), (0, .07 + (BH - .10) / 2, BD - .070), "b_oak", bevel=0)
for y, h in ((.105, .07), (BH - .06, .055)):
    bench.box((2 * BW - .10, h, .030), (0, y, BD - .062), "b_oak", bevel=.005, uv_all=lambda c: (c.y, c.x))
for i in range(5):
    bench.box((.075, BH - .19, .024), ((i - 2) * (2 * BW - .175) / 4, .105 + (BH - .165) / 2, BD - .064), "b_oak", bevel=.005)
for s in (-1, 1):
    bench.box((.020, BH - .04, BD - .06), (s * (BW - .053), (BH - .04) / 2 + .012, (BD - .078) / 2), "b_oak", bevel=.004)
pads = r.part("window_cushions", tuple(WC), (0, sy, 0), touch=dict(sounds=["cloth_1"], volume=.3), lm=0)
for s in (-1, 1):
    f._pad(pads, (BW - .035, .085, BD - .03), (s * (BW - .035) / 2 * 1.004, BH + .042, BD / 2 + .002), "b_carrot", 0, crown=.35, cord="b_moss", n=5)
pillow(pads, (-.86, BH + .285, .125), .42, "b_moss", (74, 14, 4), "b_carrot", .40)
pillow(pads, (.87, BH + .285, .125), .42, "linen", (74, -12, -5), None, .40, 2)
pillow(pads, (.60, BH + .235, .235), .33, "b_moss", (66, -26, 8), "b_carrot", .44, 4)
for x in (-.48, .42):
    r.spot("seat", sat(x, BH + .075, .27), (0, sy, 0), name="window_seat")


# -- lamps that are carrots ----------------------------------------------------------------------------------------------------------------------------------
def sconce(name, at, yaw, stand=.12):
    """at is on the wall. The shade is orange glass; it still has its leaves on."""
    p = r.part(name, tuple(at), (0, yaw, 0), lamp=dict(bulb="b_shade", light=dict(colour="#ffac62", power=2.6, reach=4.2, at=[0, .02, stand + .10])), loose=True)
    p.lathe([(.046, 0), (.050, .004), (.044, .012), (.020, .017), (.012, .026), (0, .028)], (0, .055, 0), "brass_dull", 28, (90, 0, 0))
    p.curve([(0, .055, .02), (0, .075, stand * .5), (0, .165, stand * .85), (0, .150, stand), (0, .105, stand)], .0055, "brass_dull", 8)
    p.lathe([(0, -.215), (.004, -.210), (.012, -.165), (.022, -.10), (.0335, -.035), (.043, .02), (.047, .055), (.042, .080), (.030, .092)], (0, 0, stand), "b_shade", 30, caps=False, wobble=.03)
    for y, k in ((-.06, .030), (.0, .040), (.035, .0455), (-.12, .0195)):
        p.lathe([(k - .001, -.002), (k + .0016, 0), (k - .001, .002)], (0, y, stand), "b_shade", 24, caps=False)
    p.lathe([(.034, .084), (.030, .098), (.012, .106), (0, .107)], (0, 0, stand), "brass_dull", 20, caps=False)
    for i in range(6):
        a = i * 60 + 20
        flora.leaf(p, (0, .100, stand), (-50 + 12 * (i % 2), a, 0), .135, .062, "b_leaf", "#3f7a2e", bend=.6, fold=.15, tip="#8db84c", sway=0, cell=flora.FERN, nu=2, nv=4)
    return p


sq, sw = by(HALL, .566, True, 1.50, .004)
sconce("carrot_lamp", sq, sw)
r.light(tuple(sq + Vector((-.32, .05, 0))), "#ffb873", 1.0, 3.4, bulb=.12)
e2 = WC + WN * 1.52 + UP * 1.52 - WT * .004
sconce("carrot_lamp", e2, sy)
r.light(tuple(e2 - WT * .32), "#ffb873", 1.0, 3.4, bulb=.12)

# On the round table: whoever sits here is part of the way through a book, and a carrot.
tm = place((TX, .7205, TZ), (0, 0, 0))
read = r.part("open_book", tuple(tm @ Vector((-.12, 0, .16))), (0, 158, 0), touch=dict(sounds=["book_0"], volume=.4), lm=0)
page = lambda s: (lambda u, v: (s * (.004 + .135 * u), .012 + .016 * math.sin(math.pi * (.12 + .80 * (1 - u))) , -.10 + .20 * v))
for s in (-1, 1):
    read.sheet((lambda u, v, s=s: tuple(Vector(page(s)(u if s > 0 else 1 - u, v)) - UP * .009)), 10, 1, "b_book", thick=.009, colour="#f1e8d2")
    if s > 0:  # a picture on one side
        read.sheet(lambda u, v: (lambda q: (q[0], q[1] + .0032, q[2]))(page(1)(.12 + .76 * u, .5 - .26 + .52 * v)), 5, 1, "b_art", uv_scale=(-.25, -.25), uv_at=(.25, .5))
    else:  # and what it says about that on the other
        for i in range(11):
            wide_ = .78 if i % 5 != 4 else .45
            read.sheet(lambda u, v, i=i, wide_=wide_: (lambda q: (q[0], q[1] + .0032, q[2]))(page(-1)(1 - (.10 + wide_ * u), .13 + .068 * i + .018 * v)), 3, 1, "b_book", colour="#7d7264")
    read.box((.146, .0032, .212), (s * .074, .0035, 0), "b_book", (0, 0, s * 1.2), bevel=.001, colour="#8a4130")
    read.box((.128, .010, .196), (s * .069, .0095, 0), "b_book", bevel=.002, colour="#e6dbc0")
cup = r.part("table_cup", tuple(tm @ Vector((.22, 0, .02))), (0, 30, 0), touch=dict(sounds=["tink_0"], volume=.4), lm=0)
dish(cup, (0, -.0056, 0), (0, 0, 0), .070, "#e9e2cf", "#7d9fb5")
r.mat("b_tea", "#7a3d18", gloss=.8)
f.mug(cup, (0, .0072, 0), "b_china", .058, .040, 60, "b_tea")

# -- the tunnel, which nobody in here has ever mentioned -----------------------------------------------------------------------------------------------------
r.mat("b_cotta", "#ffffff", tex="skim", tile=.4, gloss=.12)
dig_yaw = yaw_of(-dig_way)
dq = sum((q for q in (dig_a[0], dig_a[-1])), Vector()) / 2
dq.y = 0
hole_way = r.part("bunny_tunnel", tuple(dq), (0, 0, 0), hole=dict(way="burrow", yaw=dig_yaw, out=1, handle=.35), smooth_angle=60)
mouth_ = [q - dq for q in dig_a]
lumpy = lambda q, k: q + Vector((noise.noise(q * 9), noise.noise(q * 9 + Vector((5, 0, 0))), noise.noise(q * 9 + Vector((0, 5, 0))))) * k
gone = []
for deep, k, aside, drop in ((-.012, 1.0, 0, 0), (.14, .98, .02, 0), (.30, .93, .07, -.012), (.46, .86, .16, -.03), (.62, .76, .29, -.06)):
    c = Vector((0, .20, 0))
    gone.append([lumpy(c + (q - c) * k + dig_way * deep + dig_side * aside + UP * drop, .028 * min(1, max(0, deep) / .14)) for q in mouth_])
earthy = lambda co: mix("#d8bd9a", "#1a120c", smooth((co.dot(dig_way) - .04) / .52))
tunnel(hole_way, gone, "b_earth", lambda q: dig_way * q.dot(dig_way) + dig_side * .25 * max(0, q.dot(dig_way) - .1) + UP * .2, closed=True, colour=earthy)
take(hole_way, gone[-1], [tuple(range(len(gone[-1])))], "black", [(0, 0)] * len(gone[-1]), lambda q: -dig_way)
# Set round with whatever bricks were left over, and two roots that were there first.
run = [0]
for a, b in zip(dig_key, dig_key[1:]):
    run.append(run[-1] + math.dist(a, b))
luck = random.Random(17)
count = 15
for i in range(count):
    t = run[-1] * (i + .5) / count
    k = max(j for j in range(len(run)) if run[j] <= t)
    k = min(k, len(dig_key) - 2)
    a, b = mouth_[k], mouth_[k + 1]
    q = a.lerp(b, (t - run[k]) / max(1e-6, run[k + 1] - run[k]))
    if q.y < .02:
        continue
    d = (b - a).normalized()
    n_ = -dig_way
    o = d.cross(n_).normalized()
    if o.dot(q - Vector((0, .18, 0))) < 0:
        o = -o
    m = Matrix((o.cross(n_), o, n_)).transposed().to_4x4()
    hole_way.box((.044, .068 + luck.uniform(-.006, .008), .050 + luck.uniform(-.006, .006)), tuple(q + o * .040 + n_ * (.018 + .004 * (i % 2))), "b_cotta", tuple(e + luck.uniform(-3, 3) for e in euler(m)), bevel=.005, colour=mix("#c4693f", "#8e5a3c", luck.random()))


def root(p, pts, rad, mat="b_root", seg=5, k=1.0, **more):
    """A root, thick to nothing, never straight."""
    line, _ = through(pts, 0, 3)
    n = len(line) - 1
    line = [q + Vector((noise.noise(q * 6), noise.noise(q * 6 + Vector((9, 0, 0))), noise.noise(q * 6 + Vector((0, 9, 0))))) * rad * 1.1 * min(1, i / 3) for i, q in enumerate(line)]
    p.tube(line, [max(.0012, rad * (1 - i / n) ** .8 * (1 + .18 * noise.noise(line[i] * 11))) for i in range(n + 1)], mat, seg, _smooth=True, **more)


root(hole_way, [mouth_[14] + UP * .10 - dig_way * .012, mouth_[11] + UP * .115 - dig_way * .040, mouth_[7] + UP * .085 - dig_way * .045 + dig_side * .0, mouth_[4] - dig_way * .035 + (mouth_[4] - Vector((0, .2, 0))) * .42, mouth_[2] - dig_way * .03 + (mouth_[2] - Vector((0, .2, 0))) * .55 - UP * .05], .017)
root(hole_way, [mouth_[12] + UP * .12 - dig_way * .012, mouth_[15] + UP * .09 - dig_way * .036, mouth_[18] - dig_way * .03 + (mouth_[18] - Vector((0, .2, 0))) * .45], .011, seg=7)
for i in range(16):
    a, side_ = luck.uniform(.06, .22), 1 if i % 2 else -1
    q = -dig_way * a * .8 + dig_side * side_ * luck.uniform(.17, .34)
    hole_way.rock(luck.uniform(.010, .026), (q.x, .006, q.z), "b_earth", (1.2, .6, 1), detail=1, colour="#b3987a")

# -- the way in -----------------------------------------------------------------------------------------------------------------------------------------------------
r.doorframe("b_beam", "brass_dull")
f.home_mat(r, (0, 0, .62), 0, "velvet_green", "brass_dull", "brass_line")
arch_ = r.part("brick_arch", solid=False)
run = [0]
for a, b in zip(mouth_key, mouth_key[1:]):
    run.append(run[-1] + math.dist(a, b))
count = round(run[-1] / .079)
for i in range(count):
    t = run[-1] * (i + .5) / count
    k = min(max(j for j in range(len(run)) if run[j] <= t), len(mouth_key) - 2)
    a, b = Vector(mouth_key[k]), Vector(mouth_key[k + 1])
    q = a.lerp(b, (t - run[k]) / max(1e-6, run[k + 1] - run[k]))
    if q.y < .035:
        continue
    d = (b - a).normalized()
    o = Vector((d.y, -d.x))
    if o.dot(q - Vector((0, 1.2 if q.y > .5 else q.y))) < 0:
        o = -o
    long_b = .205 + luck.uniform(-.008, .010)
    turn_ = math.degrees(math.atan2(o.y, o.x)) - 90
    c = mc + mn * (q.x + o.x * (long_b / 2 + .003)) + UP * (q.y + o.y * (long_b / 2 + .003)) - mt * (.017 + .005 * (i % 2) + luck.uniform(0, .0015))
    arch_.box((.0675, long_b, .085), tuple(c), "b_cotta", (0, yaw_of(mt), turn_), bevel=.007, colour=mix("#c06a42", "#8f5b40", luck.random() ** 1.3))
lath(arch_, m_out, [-mt] * len(m_out), .011, .185, .030, "limestone", away=mc + UP * 1.2, bevel=.004)
roots = r.part("roots", loose=False, lm=0)
for s0, v0, steps, rad in ((.95, .30, 6, .040), (.98, .72, 7, .034), (.62, .43, 6, .030), (.40, .62, 7, .036), (.12, .50, 5, .026), (.75, .55, 6, .022), (.25, .36, 6, .024)):
    s, v, line = s0, v0, []
    for k in range(steps):
        line.append(MOUTH.at(max(-.0, min(.995, s)), v, rad * .45 * (1 - k / steps)))
        s += luck.uniform(-.16, .05) if s0 > .5 else luck.uniform(-.05, .17)
        v += (.062 if v0 >= .5 else -.062) * luck.uniform(.6, 1.3)
    root(roots, line, rad)
    for k in range(1, steps - 1):  # and what comes off it
        q, sv = line[k], MOUTH.back(line[k])
        e = luck.choice((-1, 1))
        root(roots, [q, MOUTH.at(max(0, min(.99, sv[0] + e * .06)), sv[1] + luck.uniform(-.02, .02), .008), MOUTH.at(max(0, min(.99, sv[0] + e * .13)), sv[1] + luck.uniform(-.05, .05), .004)], rad * .36, seg=5)
threads = r.part("rootlets", touch=dict(sounds=["rustle_0", "rustle_1"], volume=.25), lm=0, loose=True)
for i in range(11):  # hanging in the air, well over anybody's head
    s, v = luck.uniform(.15, .95), .5 + luck.uniform(-.16, .16)
    q, n_ = MOUTH.at(s, v), luck.uniform(.10, .30)
    root(threads, [q, q - UP * n_ * .5 + Vector((luck.uniform(-.03, .03), 0, luck.uniform(-.03, .03))), q - UP * n_ + Vector((luck.uniform(-.06, .06), 0, luck.uniform(-.06, .06)))], .0045, seg=4)

# Pegs: each is a pair of ears, and somebody's coat has holes in the hood to suit.
pegs = r.part("peg_rail", solid=False)
PV = MOUTH.up_to(1.58, right=False)
lath(pegs, [MOUTH.at(s, PV) for s in span(.24, .93, 8)], [MOUTH.normal(s, PV) for s in span(.24, .93, 8)], -.042, .042, .024, "b_oak", bevel=.006)
peg_at = {}
for i, s in enumerate((.32, .50, .68, .86)):
    q, n_ = MOUTH.at(s, PV, .022), MOUTH.normal(s, PV)
    n_ = Vector((n_.x, 0, n_.z)).normalized()
    along_ = UP.cross(n_)
    pegs.tube([tuple(q), tuple(q + n_ * .045)], .010, "b_beam", 10)
    pegs.ball(.017, tuple(q + n_ * .052), "b_beam", (1, 1, 1), 12)
    for e in (-1, 1):
        ear(pegs, tuple(q + n_ * .052 + along_ * e * .006), tuple(q + n_ * .082 + along_ * e * .026 + UP * .062), tuple(n_), .020, .012, "b_beam", n=7, seg=7)
    peg_at[i] = (q + n_ * .046, yaw_of(n_), n_)


def garment(p, rings, mat, n=26, pleat=0, k=5):
    out = []
    for j, (y, x0, z0, a, b) in enumerate(rings):
        wave_ = pleat * min(1, j / 4)
        out.append([(x0 + math.cos(t) * a * (1 + wave_ * math.sin(k * t + 1)), y, z0 + math.copysign(abs(math.sin(t)) ** .8, math.sin(t)) * b * (1 + wave_ * 2 * math.sin(k * t + 1))) for t in (2 * math.pi * i / n for i in range(n))])
    p.loft(out, mat)


q, yw_, n_ = peg_at[1]
coat = r.part("coat", tuple(q), (0, yw_, 0), swing=dict(sounds=["cloth_0", "cloth_1"], volume=.3, stiffness=26, damping=1.5, push=30, limit=18), loose=True, turned=True, smooth_angle=60)
garment(coat, [(-.005, 0, .012, .020, .018), (-.030, 0, .020, .060, .030), (-.075, 0, .024, .150, .046), (-.125, 0, .028, .196, .058), (-.22, 0, .032, .190, .066), (-.42, 0, .034, .200, .070), (-.66, .004, .036, .232, .078), (-.90, .008, .038, .262, .086), (-.915, .008, .038, .256, .080)], "b_moss", 20, .07)
for e in (-1, 1):
    coat.tube([(e * .150, -.105, .030), (e * .222, -.25, .040), (e * .232, -.42, .055), (e * .222, -.585, .075)], [.052, .056, .050, .052], "b_moss", 12, _smooth=True)
    coat.lathe([(.053, -.018), (.0565, -.014), (.0565, .014), (.053, .018)], (e * .2215, -.575, .0735), "b_carrot", 14, (-6, 0, 0))
    ear(coat, (e * .040, -.045, .055), (e * .085, -.245, .098), (0, .1, 1), .075, .030, "b_moss", "b_carrot", n=9, seg=10)
    coat.box((.105, .115, .012), (e * .118, -.565, .106), "b_moss", (-7, e * 12, 0), bevel=.005)
for i in range(4):
    y = -.27 - i * .145
    coat.lathe([(.013, 0), (.013, .004), (.010, .006), (0, .005)], (.004, y, .102 + .0072 * i), "b_oak", 12, (82, 0, 0))
q, yw_, n_ = peg_at[2]
scarf = r.part("scarf", tuple(q), (0, yw_, 0), swing=dict(sounds=["cloth_1"], volume=.25, stiffness=24, damping=1.4, push=34, limit=24), loose=True, turned=True, smooth_angle=60)
for e, long_s in ((-1, .74), (1, .60)):
    w = .058
    ring_at_ = lambda t: [(e * (.010 + .034 * min(1, t * 6)) + x * w * (.55 + .45 * min(1, t * 5)) + .010 * math.sin(t * 7 + e), .010 * (t < .01) - long_s * t, .012 + z + .010 * math.sin(x * 5 + t * 4)) for x, z in ((-1, 0), (0, .006), (1, .002), (1, -.006), (0, -.003), (-1, -.008))]
    many = round(long_s / .055)
    for k in range(many):
        scarf.loft([ring_at_(k / many), ring_at_((k + 1) / many)], "b_wool", colour="#d9672b" if k % 2 else "#e8dcbc")
    for i in range(8):
        x = e * .044 + (i - 3.5) * .0145
        scarf.tube([(x + .010 * math.sin(7 + e), -long_s + .004, .014), (x + .010 * math.sin(7 + e) + .003 * math.sin(i), -long_s - .055, .014)], [.0030, .0022], "b_wool", 4, colour="#d9672b" if i % 2 else "#e8dcbc")
q, yw_, n_ = peg_at[3]
hat_ = r.part("straw_hat", tuple(q + n_ * .012 + UP * .03), (0, yw_, 0), grab=dict(name="Hat, with room for ears", mass=.15, sounds=["rustle_0"], volume=.3), loose=True, turned=True, smooth_angle=50)
hat_.lathe([(.060, -.002), (.100, .001), (.176, -.002), (.182, .001), (.178, .004), (.108, .010), (.096, .018), (.090, .070), (.074, .098), (.040, .108), (0, .109)], (0, -.045, .010), "b_straw", 40, (78, 0, 0), caps=False)
hat_.lathe([(.0985, .012), (.0965, .036), (.0940, .036), (.095, .012)], (0, -.045, .010), "b_carrot", 36, (78, 0, 0), caps=False)
q, yw_, n_ = peg_at[0]
lan = r.part("lantern", tuple(q), (0, yw_, 0), swing=dict(sounds=["metal_2"], volume=.25, stiffness=34, damping=1.2, push=40, limit=26), lamp=dict(bulb="bulb_warm", light=dict(colour="#ffd09a", power=1.8, reach=4.5, at=[0, -.24, .16])), loose=True, turned=True)
lan.curve([(0, .004, .0), (-.052, -.05, .055), (-.062, -.12, .055), (-.054, -.150, .055)], .0028, "brass_dull", 6)
lan.curve([(0, .004, .0), (.052, -.05, .055), (.062, -.12, .055), (.054, -.150, .055)], .0028, "brass_dull", 6)
lan.lathe([(0, -.108), (.012, -.112), (.018, -.124), (.034, -.134), (.058, -.150), (.060, -.156), (.050, -.158), (.0, -.157)][::-1], (0, 0, .055), "brass_dull", 24)
lan.lathe([(0, -.330), (.056, -.330), (.060, -.325), (.058, -.312), (.046, -.306), (0, -.305)], (0, 0, .055), "brass_dull", 24)
for i in range(4):
    a = math.radians(45 + 90 * i)
    lan.tube([(math.cos(a) * .052, -.31, .055 + math.sin(a) * .052), (math.cos(a) * .052, -.155, .055 + math.sin(a) * .052)], .0030, "brass_dull", 6)
lan.lathe([(.046, -.306), (.050, -.27), (.050, -.20), (.044, -.158)], (0, 0, .055), "glass_clear", 24, caps=False)
lan.lathe([(0, -.300), (.010, -.294), (.017, -.27), (.015, -.24), (.006, -.212), (0, -.202)], (0, 0, .055), "bulb_warm", 14)
r.light(tuple(q + n_ * .55 - UP * .02), "#ffd09a", 1.1, 4.6, bulb=.2)

# Across from it: boots, and sticks for the hill.
bx, byaw = by(MOUTH, .80, True, 0, .20)
stand_ = r.part("stick_stand", tuple(bx), (0, byaw, 0), solid=True, touch=dict(sounds=["wood_1"], volume=.3))
stand_.lathe([(0, .002), (.095, .002), (.100, 0), (.112, .010), (.128, .10), (.132, .22), (.122, .33), (.112, .39), (.118, .412), (.124, .420), (.118, .426), (.106, .418), (.104, .39), (.116, .32), (.124, .21), (.118, .10), (.098, .022), (0, .020)], (0, 0, 0), "b_china", 34, colour=lambda co: "#cfd9d6" if co.y < .30 else "#5f8190")
stand_.curve([(-.05, .021, .02), (-.075, .45, .03), (-.080, .80, .030), (-.080, .90, .03), (-.050, .955, .03), (-.005, .935, .03), (.002, .895, .03)], [.010, .011, .0115, .012, .0125, .012, .011], "b_beam", 9)
stand_.curve([(.045, .021, -.02), (.070, .50, -.035), (.052, .75, -.030), (.075, 1.02, -.040)], [.011, .012, .013, .016], "bark", 9)
stand_.tube([(.035, .09, .035), (.05, .25, .058), (.058, .45, .073), (.063, .66, .080)], [.010, .034, .030, .010], "b_carrot", 12, _smooth=True)
stand_.curve([(.063, .64, .080), (.066, .78, .084), (.066, .85, .084), (.092, .885, .084), (.118, .855, .084)], .0085, "b_oak", 8)
bx, byaw = by(MOUTH, .52, True, 0, .20)
boots = r.part("boots", tuple(bx), (0, byaw, 0), touch=dict(sounds=["rustle_1"], volume=.3), lm=0, smooth_angle=55)
r.mat("b_rubber", "#3f5a3f", gloss=.55)
for e, tn, x in ((-1, 10, -.075), (1, -16, .085)):
    b_ = In(boots, (x, 0, 0), (0, tn, 0))
    b_.loft([oval(c, (a, 0, 0), (0, 0, d), 18, .85) for c, a, d in (((0, .001, .030), .046, .122), ((0, .018, .030), .049, .126))], "ink")
    b_.loft([oval(c, (a, 0, 0), (0, sl, d), 18, .92) for c, a, d, sl in (((0, .018, .030), .046, .121, 0), ((0, .045, .028), .047, .118, 0), ((0, .078, .010), .045, .096, -.010), ((0, .115, -.018), .043, .066, -.012), ((0, .165, -.030), .044, .054, -.004), ((0, .26, -.030), .050, .058, 0), ((0, .335, -.030), .055, .062, .004), ((0, .340, -.030), .049, .056, .004), ((0, .26, -.030), .044, .052, 0))], "b_rubber")
    b_.tube(oval((0, .334, -.030), (.0555, 0, 0), (0, .004, .0625), 20) + [Vector((.0555, .334, -.030))], .0035, "b_carrot", 5, _smooth=True)

# -- a rug with hares running round it --------------------------------------------------------------------------------------------------------------------------------
RX, RZ, RY = -.56, 6.42, 98
rugp = r.part("hare_rug", (RX, 0, RZ), (0, RY, 0), touch=dict(sounds=["cloth_1"], volume=.2, tags=["Hand", "Finger"]), burn=dict(takes=12, burnt="hare_rug_ash", flame=.9), lm=.6)
rw, rd = 1.62, 1.12
ripple = lambda x, z: .0035 + .0022 * noise.noise(Vector((x * 3, z * 3, 2)))
rugp.sheet(lambda u, v: ((u - .5) * rw, .010 + ripple((u - .5) * rw, (v - .5) * rd), (v - .5) * rd), 12, 8, "b_rug", uv_scale=(1, 1))
rugp.sweep([(-.006, 0), (.004, 0), (.004, .0155), (.0, .0170), (-.006, .0125)], [(-rw / 2, 0, -rd / 2), (rw / 2, 0, -rd / 2), (rw / 2, 0, rd / 2), (-rw / 2, 0, rd / 2)], "b_carrot", closed=True)
for e in (-1, 1):
    for i in range(30):
        z = (i - 14.5) * rd / 30
        rugp.box((.052, .005, .013), (e * (rw / 2 + .030), .0045, z), "b_wool", (0, luck.uniform(-9, 9), 0), bevel=0, colour="#e6d9b6", taper=.5)
f.ash(r, (RX, 0, RZ), .5, 44, "hare_rug_ash")

# == the kitchen =========================================================================================================================================================
r.mat("b_enamel", "#ece2c8", gloss=.78)
r.mat("b_green_in", "#5d7a68", tex="veneer", tile=.9, gloss=.25, relief=False)
r.mat("b_block", "#edd5ac", tex="veneer", tile=.55, gloss=.38, relief=False)
r.mat("b_oven", "#201c1a", gloss=.35)
r.mat("b_paper", "#ffffff", tex="cloth", tile=.35, gloss=.08)
r.mat("b_food", "#ffffff", tex="skim", tile=.12, gloss=.22, relief=.6)
r.mat("b_wax", "#ffffff", gloss=.45)
r.mat("b_cast", "#26272a", gloss=.42, metal=.55)
r.mat("b_ice", "#e2f3f8", tex="snow", tile=.35, gloss=.93)
r.mat("b_veg", tex="burrow_veg_x", gloss=.25, relief=False)
TOP = .90
VEG = json.loads((pathlib.Path(__file__).resolve().parent / "Burrow/veg.json").read_text())


def veg(p, kind, at, rot=(0, 0, 0), s=1.0, colour=None):
    """One of the scanned ones, on its middle, its length along z."""
    d, m = VEG[kind], place(at, rot, s)
    b = bmesh.new()
    layer = b.loops.layers.uv.new("UVMap")
    vs_ = [b.verts.new(m @ Vector(c)) for c in d["co"]]
    for q, uv in zip(d["faces"], d["uv"]):
        try:
            g = b.faces.new([vs_[i] for i in q])
        except ValueError:
            continue
        for l, c in zip(g.loops, uv):
            l[layer].uv = c
    p._take(b, "b_veg", Matrix(), uv="keep", soft_to=75)


def tops(p, at, rot, s=1.0, n=5, rng_=None):
    """The green end of a carrot."""
    rng_ = rng_ or own
    m = place(at, rot)
    for i in range(n):
        a = i * 137.5
        w = m @ place((0, 0, 0), (0, 0, a)) @ place((0, 0, 0), (rng_.uniform(8, 26), 0, 0))
        flora.leaf(p, tuple(w.translation), euler(w), .19 * s * rng_.uniform(.8, 1.15), .085 * s, "b_leaf", "#3f7a2e", bend=.25, fold=.15, tip="#86b049", sway=.25, nu=2, nv=3, cell=flora.FERN)


def board_(p, outline, holes, y, t, mat, turn=False):
    """A flat thing with holes in it, y at its top. outline: (x, z)."""
    vs, fs = cut(outline, holes)
    for yy, up_ in ((y, 1), (y - t, -1)):
        take(p, [(q.x, yy, q.y) for q in vs], fs, mat, [(q.y, q.x) if turn else tuple(q) for q in vs], lambda q, up_=up_: UP * up_)
    for ring, sign in ((outline, 1), *((h, -1) for h in holes)):
        ring = [Vector(q) for q in ring]
        mid = sum(ring, Vector((0, 0))) / len(ring)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            d = b - a
            n_ = Vector((d.y, -d.x))
            probe = (a + b) / 2 + n_.normalized() * .002
            if inside(probe, [tuple(q) for q in ring]) == (sign > 0):
                n_ = -n_
            take(p, [(a.x, y - t, a.y), (b.x, y - t, b.y), (b.x, y, b.y), (a.x, y, a.y)], [(0, 1, 2, 3)], mat, [(0, 0), (d.length, 0), (d.length, t), (0, t)], lambda q, n_=n_: Vector((n_.x, 0, n_.y)))


def knob(p, at, rot=(90, 0, 0), k=1.0, mat="brass"):
    p.lathe([(.006 * k, 0), (.006 * k, .010 * k), (.014 * k, .016 * k), (.016 * k, .024 * k), (.010 * k, .031 * k), (0, .032 * k)], at, mat, 14, rot=rot)


def front(p, x, y, w, h, z, mat="b_green", knob_at=None, frame=.058, deep=.020):
    """A framed door or the face of a drawer, its middle at x, its foot at y, its back at z. p is in the cupboard's own measure."""
    for s in (-1, 1):
        p.box((frame, h, deep), (x + s * (w - frame) / 2, y + h / 2, z + deep / 2), mat, bevel=.0035)
        p.box((w - 2 * frame + .004, frame, deep - .0025), (x, y + h / 2 + s * (h - frame) / 2, z + deep / 2 - .00125), mat, bevel=0, uv_all=lambda c: (c.y, c.x + c.z))
    p.box((w - 2 * frame + .006, h - 2 * frame + .006, .010), (x, y + h / 2, z + .0055), mat, bevel=0)
    if knob_at:
        knob(p, (x + knob_at[0], y + knob_at[1], z + deep))


# -- the worktop goes round the corner, under the little window ----------------------------------------------------------------------------------------------------------
END = place(PC, (0, yaw_of(-PT), 0))  # +z out of the end wall into the room; +x is to the left of somebody at the sink
end = lambda x, y, z: END @ Vector((x, y, z))
DEEP = .60
E0, E1 = .592, .965
eb = [by(GALLEY, s, True, .88, -.02)[0] for s in span(E0, 1.0, 8)]
ef = [by(GALLEY, s, True, 0, DEEP)[0] for s in (E0, E1)]
ef = [ef[0].lerp(ef[1], i / 8) for i in range(9)]
eb.append(eb[-1] + PT * .03)
left_l = 1.93
SW, SD = .33, .48
xz = lambda q: (q.x, q.z)
# Where the front of one run meets the front of the other.
nf = lambda x: end(x, 0, DEEP)
corner = min((q for q in (ef[0].lerp(ef[-1], i / 200) for i in range(201))), key=lambda q: abs((END.inverted() @ q).z - DEEP))
outline = [xz(q) for q in eb] + [xz(end(left_l, 0, -.02)), xz(end(left_l + .04, 0, .30)), xz(end(left_l + .055, 0, DEEP)), xz(end(SW, 0, DEEP)), xz(end(SW, 0, .10)), xz(end(-SW, 0, .10)), xz(end(-SW, 0, DEEP)), xz(corner)] + [xz(q) for q in ef[::-1] if (END.inverted() @ q).z > DEEP + .08]
counter = r.part("worktops", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.25))
board_(counter, outline, [], TOP, .038, "b_block")
AB = [by(GALLEY, s, True, .88, -.02)[0] for s in span(.300, .409, 3)] + [by(GALLEY, s, True, 0, DEEP)[0] for s in (.409, .300)]
board_(counter, [xz(q) for q in AB], [], TOP, .038, "b_block")
units = r.part("cupboards", solid=True, touch=dict(sounds=["Burrow/drawer_shut"], volume=.3, cooldown=1))


def run_of(a, b, doors, deep=.55, drawers=True, open_=()):
    """Cupboards from a to b, both on the line of their fronts, facing left of the way from a to b."""
    w = (b - a).length
    way = (b - a).normalized()
    out = Vector((-way.z, 0, way.x))
    if out.dot(GALLEY.frame(.6)[0] - a) < 0:
        out = -out
    m = Matrix((UP.cross(out), UP, out)).transposed().to_4x4()
    m.translation = (a + b) / 2
    p = In(units)
    p.m = m
    p.box((w - .044, .10, .016), (0, .05, -.055), "b_dark", bevel=0)
    p.box((w - .044, TOP - .038 - .10, .020), (0, (TOP - .038 + .10) / 2, -.012), "b_green_in", bevel=0)
    p.box((w - .044, .022, .055), (0, .111, -.028), "b_green_in", bevel=0)
    for s in (-1, 1):
        p.box((.020, TOP - .040, deep), (s * (w / 2 - .010), (TOP - .040) / 2, -deep / 2 - .002), "b_green", bevel=0)
    each = w / doors
    for i in range(doors):
        x = (i + .5) * each - w / 2
        if drawers:
            front(p, x, .700, each - .010, .150, -.002, "b_green", None, .032)
            knob(p, (x, .775, .010), k=1.1)
        h = .560 if drawers else .735
        front(p, x, .125, each - .010, h, -.002, "b_green", ((each / 2 - .045) * (1 if i % 2 else -1), h - .075))
    return m


inset = lambda q, d: q + d * .035
run_of(inset(ef[0], (by(GALLEY, E0, True, 0, 0)[0] - ef[0]).normalized()), inset(corner, (by(GALLEY, .9, True, 0, 0)[0] - corner).normalized()), 3)
run_of(end(SW + .012, 0, DEEP - .035), end(1.88, 0, DEEP - .035), 3)
run_of(end(-SW - .012, 0, DEEP - .035), end((END.inverted() @ corner).x + .02, 0, DEEP - .035), 2)
cx_ = (END.inverted() @ corner).x  # a post where the two runs meet
units.box((.075, TOP - .04, .075), tuple(end(cx_ + .012, (TOP - .04) / 2, DEEP - .062)), "b_green", (0, yaw_of(-PT), 0), bevel=.004)
a_, b_ = AB[5], AB[4]
run_of(inset(a_, (AB[0] - a_).normalized()), inset(b_, (AB[3] - b_).normalized()), 1)

# A stone sink, deep enough to bath a leveret, and a brass tap that has never quite shut.
sink = r.part("sink", tuple(PC), (0, yaw_of(-PT), 0), solid=True, touch=dict(sounds=["tink_0"], volume=.3))
SY = TOP - .008
rr_ = lambda w, z0, z1, y, e=.16: [(x, y, (z0 + z1) / 2 + z) for x, _, z in (tuple(q) for q in oval((0, 0, 0), (w, 0, 0), (0, 0, (z1 - z0) / 2), 32, e))]
sink.loft([rr_(SW - .004, .112, .655, SY - .245), rr_(SW - .002, .110, .658, SY - .235), rr_(SW - .002, .110, .658, SY - .006), rr_(SW - .008, .116, .652, SY), rr_(SW - .034, .142, .626, SY), rr_(SW - .040, .148, .620, SY - .006), rr_(SW - .050, .160, .608, SY - .185), rr_(SW - .10, .21, .56, SY - .200, .3), rr_(.03, .37, .43, SY - .203, 1.0)], "b_enamel", soft=False)
sink.lathe([(.030, 0), (.034, .003), (.024, .004), (.020, .001), (0, .001)], (0, SY - .2025, .40), "brass", 20)
front(In(sink, (0, 0, 0)), -.158, .125, .306, .50, DEEP - .037, "b_green", (.10, .42), .05)
front(In(sink, (0, 0, 0)), .158, .125, .306, .50, DEEP - .037, "b_green", (-.10, .42), .05)
sink.box((2 * SW, .10, .016), (0, .05, DEEP - .09), "b_dark", bevel=0)
sink.box((2 * SW, .56, .016), (0, .375, DEEP - .050), "b_green_in", bevel=0)
taps = r.part("tap", tuple(end(0, TOP, .055)), (0, yaw_of(-PT), 0), touch=dict(sounds=["squeak"], volume=.35))
taps.lathe([(.032, 0), (.034, .003), (.026, .010), (.017, .018), (.015, .05)], (0, 0, 0), "brass", 24)
taps.curve([(0, .04, 0), (0, .20, 0), (0, .275, .03), (0, .300, .10), (0, .275, .165), (0, .225, .180)], [.014, .0125, .012, .0115, .0115, .012], "brass", 12)
taps.lathe([(.013, -.012), (.0155, -.010), (.0155, .006), (.012, .010)], (0, .222, .180), "brass", 16)
for s in (-1, 1):
    taps.tube([(0, .075, 0), (s * .075, .082, 0)], .009, "brass", 10)
    taps.lathe([(.013, 0), (.014, .012), (.008, .020), (.008, .034)], (s * .075, .074, 0), "brass", 14)
    for k in range(4):
        a = k * math.pi / 2 + .4 * s
        taps.tube([(s * .075, .108, 0), (s * .075 + math.cos(a) * .030, .110, math.sin(a) * .030)], [.0055, .0045], "brass", 7, ends="round")
    taps.lathe([(0, .100), (.011, .103), (.011, .115), (0, .117)], (s * .075, 0, 0), "b_china", 12)
r.part("sink_water", tuple(end(0, SY - .075, .384)), (0, yaw_of(-PT), 0), water=dict(deep=.12, sounds=["splash_0", "drip_0"]), freeze=dict(ice="sink_ice", thaws=90), loose=True).sheet(lambda u, v: ((u - .5) * .562, 0, (v - .5) * .444), 6, 5, "water_clear")
ice = r.part("sink_ice", tuple(end(0, SY - .075, .384)), (0, yaw_of(-PT), 0), loose=True, solid=True)
ice.loft([rr_(.279, -.220, .220, y, .22) for y in (-.05, .004)] + [[(x * .7, .009, z * .7) for x, _, z in rr_(.279, -.220, .220, 0, .22)]], "b_ice")
r.spot("bits", tuple(end(0, TOP + .20, .235)), of="drip", size=[.004, .004, .004], rate=.6)

# Tiles behind all of it: plain ones mostly, then a hare.
back_ = r.part("splashback", touch=dict(sounds=["tink_1"], volume=.25))


def plain(p, m, w, kind=None, deep=.009, h=None):
    e, g, c = w / 2 - .0018, (h or w) / 2 - .0018, .003
    pts = [(-e, -g, -.004), (e, -g, -.004), (e, g, -.004), (-e, g, -.004), (-e, -g, deep - c), (e, -g, deep - c), (e, g, deep - c), (-e, g, deep - c), (-e + c, -g + c, deep), (e - c, -g + c, deep), (e - c, g - c, deep), (-e + c, g - c, deep)]
    if kind is None:
        uv = lambda q: (.75 + .25 * (.36 + q[0] / w * .10), .25 + .25 * (.88 + q[1] / w * .06))
    else:
        uv = lambda q: (kind * .25 + .25 * min(.995, max(.005, .5 - q[0] / w)), .25 + .25 * min(.995, max(.005, .5 + q[1] / w)))
    faces = [(8, 9, 10, 11), *((4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4))]
    mid = m @ Vector((0, 0, -.05))
    take(p, [m @ Vector(q) for q in pts], faces, "b_art", [uv(q) for q in pts], lambda q: q - mid)


T2 = .125
hits = 0
n = int((1.0 - .300) * GALLEY.long / T2)
for i in range(n):
    s = .302 + (i + .5) * T2 / GALLEY.long
    for j in range(3):
        v = GALLEY.up_to(TOP + (j + .5) * T2)
        q, z_ = GALLEY.at(s, v), GALLEY.normal(s, v)
        x_ = Vector((z_.z, 0, -z_.x)).normalized()
        m = Matrix((x_, z_.cross(x_), z_)).transposed().to_4x4()
        m.translation = q
        hits += 1
        plain(back_, m, T2, (0, 1, 2, 3)[(i // 3 + j) % 4] if (i * 2 + j * 3) % 7 == 0 else None)
for i in range(-14, 15):
    x = (i + .5) * T2
    if abs(x) < 1.86:
        plain(back_, END @ place((x, TOP + T2 / 2, 0)), T2, (2, 0, 3, 1)[i % 4] if i % 4 == 0 else None)

# -- the range ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
RS = .5
rq, ryaw = by(GALLEY, RS, True, 0, 0)
rm = place(rq, (0, ryaw, 0))
at_range = lambda x, y, z: tuple(rm @ Vector((x, y, z)))
RW, RD0, RD1 = .97, .05, .69
rg = r.part("range", tuple(rq), (0, ryaw, 0), solid=True, touch=dict(sounds=["metal_1"], volume=.2))
zc, dd = (RD0 + RD1 - .05) / 2, RD1 - .05 - RD0
rg.box((RW - .06, .09, dd - .08), (0, .045, zc - .02), "b_oven", bevel=.004)
# The carcase is a frame round an oven that is really there.
for x, w in ((-RW / 2 + .035, .07), (.055, .09), (RW / 2 - .02, .04)):
    rg.box((w, .734, dd), (x, .09 + .367, zc), "b_enamel", bevel=.008)
rg.box((RW - .018, .10, dd - .008), (0, .09 + .05, zc), "b_enamel", bevel=.006)
rg.box((RW - .018, .19, dd - .008), (0, .735, zc), "b_enamel", bevel=.006)
rg.box((RW - .03, .74, .012), (0, .46, RD0 + .02), "b_oven", bevel=0)
rg.box((.36, .46, dd - .004), (.275, .42, zc), "b_enamel", bevel=0)
OX, OW, OY, OH = -.200, .40, .190, .450
for y in (OY + .15, OY + .30):
    for k in range(9):
        rg.tube([(OX - OW / 2 + .02 + k * (OW - .04) / 8, y, RD0 + .06), (OX - OW / 2 + .02 + k * (OW - .04) / 8, y, RD1 - .09)], .0028, "steel", 5)
    for z in (RD0 + .06, RD1 - .09):
        rg.tube([(OX - OW / 2 - .01, y, z), (OX + OW / 2 + .01, y, z)], .0038, "steel", 6)
for x in (OX - OW / 2 - .010, OX + OW / 2 - .002):
    rg.box((.008, .46, dd - .03), (x + .006, .42, zc), "b_oven", bevel=0)
rg.box((OW + .02, .006, dd - .03), (OX, OY + .004, zc), "b_oven", bevel=0)
rg.box((OW + .02, .006, dd - .03), (OX, OY + OH + .003, zc), "b_oven", bevel=0)
# The top: black, with a bright edge, a back to stop things going down behind, and three rings.
HOB = .895
rg.box((RW + .02, .036, RD1 - RD0 + .012), (0, HOB - .018, (RD0 + RD1) / 2), "b_oven", bevel=.010, segments=2)
rg.box((RW + .024, .012, .010), (0, HOB - .022, RD1 + .004), "brass", bevel=.003)
rg.box((RW, .30, .026), (0, HOB + .14, RD0 + .018), "b_enamel", bevel=.010)
rg.box((RW + .03, .022, .15), (0, HOB + .295, RD0 + .072), "b_enamel", bevel=.007)
RINGS = ((-.29, .44), (.04, .30), (.31, .46))
for x, z in RINGS:
    rg.lathe([(.108, 0), (.112, .004), (.100, .009), (.092, .006), (.070, .006), (.066, .012), (.050, .018), (.046, .022), (.020, .024), (0, .024)], (x, HOB, z), "iron", 30)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        rg.box((.090, .014, .010), (x + math.cos(a) * .072, HOB + .030, z + math.sin(a) * .072), "iron", (0, -45 - 90 * k, 0), bevel=.003)
        rg.box((.010, .030, .010), (x + math.cos(a) * .110, HOB + .018, z + math.sin(a) * .110), "iron", (0, -45 - 90 * k, 0), bevel=.003)
# A rail to hang the cloth on, taps for the rings, and the little door with the fire behind it.
rg.tube([(-RW / 2 + .03, .79, RD1 + .035), (RW / 2 - .03, .79, RD1 + .035)], .0105, "brass", 12, ends="round")
for x in (-RW / 2 + .07, RW / 2 - .07):
    rg.tube([(x, .79, RD1 + .035), (x, .79, RD1 - .055)], .0085, "brass", 9)
for i, x in enumerate((-.12, .0, .12)):
    rg.lathe([(.024, 0), (.024, .004), (.017, .008), (.016, .024), (.012, .028), (0, .028)], (x * 1.6 + .02, .715, RD1 - .051), "b_china", 18, (90, 0, 0))
front(In(rg), .280, .41, .31, .235, RD1 - .051, "b_enamel", None, .034, .022)
front(In(rg), .280, .155, .31, .235, RD1 - .051, "b_enamel", None, .034, .022)
for y in (.53, .27):
    rg.tube([(.180, y + .06, RD1 - .012), (.180, y - .06, RD1 - .012)], .0065, "brass", 9, ends="round")
    for e in (-1, 1):
        rg.tube([(.180, y + e * .045, RD1 - .012), (.180, y + e * .045, RD1 - .046)], .005, "brass", 7)
ear(rg, (.272, .515, RD1 - .036), (.255, .600, RD1 - .036), (0, 0, 1), .032, .012, "brass_dull", n=8, seg=8)
ear(rg, (.292, .515, RD1 - .036), (.309, .600, RD1 - .036), (0, 0, 1), .032, .012, "brass_dull", n=8, seg=8)
rg.ball(.026, (.282, .500, RD1 - .038), "brass_dull", (1, .92, .4), 14)
# Its pipe goes up and out through the hill.
rg.lathe([(.090, 0), (.092, .010), (.075, .022), (.066, .030), (.066, 1.10)], (.20, HOB + .30, RD0 + .075), "iron", 24)
px_, pz_ = .20, RD0 + .075
pipe_in = [GALLEY.hit(Vector(at_range(px_ + math.cos(a) * .067, HOB + .35, pz_ + math.sin(a) * .067)), UP) for a in (2 * math.pi * i / 24 for i in range(24))]
back_m = rm.inverted()
lath(rg, [back_m @ q for q in pipe_in], [back_m.to_3x3() @ GALLEY.normal(*GALLEY.back(q)[:2]) for q in pipe_in], -.004, .036, .012, "brass_dull", closed=True, away=back_m @ (sum(pipe_in, Vector()) / 24), bevel=.004)
od = r.part("oven_door", at_range(OX - OW / 2 - .008, OY - .010, RD1 - .050), (0, ryaw, 0), hinge=dict(open=-100, axis="y", seconds=.8, text="Open", sound="metal_2"), turned=True, loose=True)
front(In(od), OW / 2 + .008, 0, OW + .020, OH + .020, .002, "b_enamel", None, .045, .026)
od.tube([(OW - .012, .30, .058), (OW - .012, .13, .058)], .0075, "brass", 10, ends="round")
for y in (.28, .15):
    od.tube([(OW - .012, y, .058), (OW - .012, y, .026)], .0055, "brass", 8)
for y in (.07, .39):
    od.tube([(-.002, y - .025, .022), (-.002, y + .025, .022)], .008, "brass", 9)
for i, (x, z) in enumerate(RINGS):
    r.spot("flame", at_range(x, HOB + .012, z), (0, ryaw, 0), name="burner", size=[.15, .035, .15], material="flame_blue", out=True if i == 0 else None)

# On it: a soup that has been on since Tuesday, and the kettle.
r.mat("b_soup", "#b8571d", gloss=.75)
r.mat("b_kettle", "#c4562a", gloss=.82)
sx_, sz_ = RINGS[2]
pot_ = r.part("stockpot", at_range(sx_, HOB + .040, sz_), (0, ryaw, 0), touch=dict(sounds=["metal_1", "plate_0"], volume=.35), smooth_angle=50)
pot_.lathe([(.100, 0), (.112, .006), (.118, .020), (.118, .175), (.124, .182), (.121, .188), (.113, .182), (.112, .022), (.10, .012), (0, .011)], (0, 0, 0), "copper", 36)
for s in (-1, 1):
    pot_.curve([(s * .117, .150, -.030), (s * .150, .158, -.026), (s * .158, .160, 0), (s * .150, .158, .026), (s * .117, .150, .030)], .0055, "brass_dull", 8)
pot_.lathe([(.1125, .148), (.08, .150), (0, .151)], (0, 0, 0), "b_soup", 28, caps=False)
for i in range(9):
    a = i * 2.4
    q = .028 * math.sqrt(i + .5)
    pot_.lathe([(.012, 0), (.013, .004), (.010, .006), (0, .0065)], (math.cos(a) * q, .1475, math.sin(a) * q), "b_wax", 10, (rng.uniform(-12, 12), 0, rng.uniform(-12, 12)), colour=("#e8842e", "#e8842e", "#c9cf86", "#efe2b8")[i % 4])
pot_.tube([(.03, .155, .02), (-.05, .235, .01), (-.115, .325, 0)], .007, "b_oak", 9, ends="round")
r.spot("bits", at_range(sx_, HOB + .30, sz_), of="steam", size=[.12, .16, .12], rate=5)
r.spot("sound", at_range(sx_, HOB + .15, sz_), name="simmering", clip="Burrow/loop_simmer", volume=.22, reach=5, near=.8)

kx, kz = RINGS[0]
ke = r.part("kettle", at_range(kx, HOB + .038, kz), (0, ryaw - 48, 0), grab=dict(name="Kettle", mass=.8, pour=dict(lip=[0, .150, .195]), sounds=["metal_1"], volume=.35), loose=True, turned=True, smooth_angle=50)
ke.lathe([(0, .001), (.094, .001), (.106, .004), (.114, .020), (.116, .050), (.108, .090), (.088, .122), (.060, .140), (.052, .146)], (0, 0, 0), "b_kettle", 34, caps=False)
ke.lathe([(.056, .143), (.058, .148), (.046, .158), (.018, .166), (.010, .170), (.011, .178), (.017, .186), (.013, .197), (0, .199)], (0, 0, 0), "b_kettle", 26, caps=False)
ke.curve([(0, .058, .095), (0, .075, .135), (0, .118, .165), (0, .152, .200)], [.024, .019, .0145, .011], "b_kettle", 14, caps=True)
ke.curve([(0, .125, .072), (0, .205, .085), (0, .262, .035), (0, .262, -.035), (0, .205, -.085), (0, .125, -.072)], [.0050, .0050, .0055, .0055, .0050, .0050], "iron", 9)
ke.tube([(0, .2665, .042), (0, .271, 0), (0, .2665, -.042)], [.010, .0125, .010], "b_oak", 12, ends="round", _smooth=True)
cloth_ = r.part("tea_towel", at_range(-.30, .79, RD1 + .035), (0, ryaw, 0), swing=dict(sounds=["cloth_1"], volume=.25, stiffness=26, damping=1.5, push=30, limit=25), loose=True, turned=True, smooth_angle=60)
hang = lambda u, v: ((u - .5) * .30 + .004 * math.sin(v * 9), (.0150 * math.sin(math.pi * min(1, max(0, (v - .42) / .16))) if .42 < v < .58 else -.32 * (.42 - v) / .42 if v <= .42 else -.40 * (v - .58) / .42), (-.0155 if v >= .58 else .0155 if v <= .42 else .0155 * math.cos(math.pi * (v - .42) / .16)) + .006 * math.sin(u * 14) * (abs(v - .5) * 2))
for lo, hi, n_, c in ((0, .06, 1, "#f1ead8"), (.06, .10, 1, "#d9672b"), (.10, .13, 1, "#f1ead8"), (.13, .15, 1, "#d9672b"), (.15, .42, 2, "#f1ead8"), (.42, .58, 5, "#f1ead8"), (.58, 1, 3, "#f1ead8")):
    cloth_.sheet(lambda u, v, lo=lo, hi=hi: hang(u, lo + (hi - lo) * v), 7, n_, "b_paper", thick=.0025, colour=c)

# -- pans, on a bar over the range ---------------------------------------------------------------------------------------------------------------------------------------------
PY = 1.83
bar = [by(GALLEY, s, True, 0, .47)[0] + UP * PY for s in span(.345, .655, 6)]
rail = r.part("pan_rail")
rail.tube([tuple(q) for q in bar], .009, "brass", 12, ends="round", _smooth=True)
for s in (.375, .5, .625):
    q = by(GALLEY, s, True, 0, .47)[0] + UP * PY
    w = GALLEY.hit(q, (by(GALLEY, s, True, 0, 0)[0] - by(GALLEY, s, True, 0, 1)[0]).normalized())
    rail.tube([tuple(q), tuple(w)], .0075, "brass", 10)
    d = (w - q).normalized()
    rail.lathe([(.030, 0), (.028, .008), (.010, .014)], tuple(w + d * .012), "brass", 18, euler((-d).to_track_quat("Y", "X").to_matrix().to_4x4()))


def hook(p):
    p.curve([(0, -.008, -.010), (0, .010, -.012), (0, .0165, 0), (0, .008, .013), (0, -.020, .008), (0, -.045, .0), (0, -.058, .008), (0, -.050, .020)], .0026, "iron", 6, 3)


def pan_at(s):
    q = by(GALLEY, s, True, 0, .47)[0] + UP * PY
    return q, by(GALLEY, s, True)[1]


def saucepan(p, rad, tall, long_, metal="copper"):
    """Hung up by the end of its handle, looking at the wall."""
    b_ = In(p, (0, -long_ - rad - .035, .010 - tall * .62), (90, 0, 0))
    b_.lathe([(rad * .93, 0), (rad, .008), (rad * 1.0, tall), (rad * 1.05, tall + .004), (rad * 1.03, tall + .008), (rad * .975, tall), (rad * .965, .012), (rad * .88, .006), (0, .006)][::1], (0, 0, 0), metal, 30)
    b_.tube([(0, tall * .72, -rad * .98), (0, tall * .80, -rad - long_ * .45), (0, tall * .62, -rad - long_)], [.0095, .0075, .009], "iron", 8, ends="round")
    b_.lathe([(.010, 0), (.0100, .005)], (0, tall * .62 - .003, -rad - long_ - .004), "iron", 10)


for i, (s, rad, tall) in enumerate(((.455, .105, .095), (.515, .085, .080), (.570, .068, .066))):
    q, yy = pan_at(s)
    p = r.part("copper_pan", tuple(q), (0, yy + 180 + (-9, 6, 12)[i], 0), swing=dict(sounds=["plate_0", "plate_1"], volume=.5, stiffness=30, damping=.8, push=50, limit=40, margin=.02), loose=True, turned=True, smooth_angle=50)
    hook(p)
    saucepan(p, rad, tall, .16 + rad * .3)
q, yy = pan_at(.625)
col = r.part("colander", tuple(q), (0, yy + 172, 0), swing=dict(sounds=["metal_1", "plate_1"], volume=.4, stiffness=30, damping=.9, push=50, limit=40), loose=True, turned=True, smooth_angle=50)
hook(col)
cb_ = In(col, (0, -.200, -.088), (90, 0, 0))
cb_.lathe([(.045, .000), (.085, .016), (.112, .055), (.120, .092), (.130, .096), (.128, .100), (.116, .096), (.108, .058), (.082, .021), (0, .006)], (0, 0, 0), "b_enamel", 30)
for i in range(30):
    a, k = i * 2.4, .25 + .7 * (i / 30) ** .6
    rad_ = .100 * k
    y_ = .003 + .050 * (rad_ / .112) ** 2.4
    cb_.lathe([(.0036, 0), (0, .0005)], (math.cos(a) * rad_, y_ + .0025 - .012 * (0 if rad_ < .05 else 1) * (rad_ / .1), math.sin(a) * rad_), "ink", 6, rot=(0, 0, 0), caps=False)
cb_.curve([(-.022, .096, -.128), (-.018, .098, -.146), (0, .098, -.152), (.018, .098, -.146), (.022, .096, -.128)], .004, "b_enamel", 6, 3)

# The blunt instruments. Ten inches of cast iron, just over two kilos of it, where a hand finds it on the way in.
q, yy = pan_at(.392)
fp = r.part("frying_pan", tuple(q + UP * -.030), (0, yy + 5, 0), grab=dict(name="Frying pan", mass=2.3, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, -.285, .010], radius=.15, sounds=["metal_1", "bell_deep"], volume=.55), loose=True, turned=True, smooth_angle=50)
b_ = In(fp, (0, -.276, -.030), (90, 0, 0))
b_.lathe([(.108, 0), (.112, .004), (.128, .044), (.1355, .047), (.1355, .051), (.128, .051), (.123, .046), (.108, .009), (.098, .0065), (0, .0065)], (0, 0, 0), "b_cast", 36)
hd = [(.021, -.118), (.016, -.150), (.0145, -.180), (.017, -.225), (.0195, -.252), (.017, -.268), (.0, -.274), (-.017, -.268), (-.0195, -.252), (-.017, -.225), (-.0145, -.180), (-.016, -.150), (-.021, -.118)]
eye_ = [(math.cos(2 * math.pi * i / 12) * .0085, -.252 + math.sin(2 * math.pi * i / 12) * .0105) for i in range(12)]
hb = b_
vs, fs = cut(hd, [eye_])
for y_, sgn in ((.046, 1), (.034, -1)):
    take(fp, [hb.q(v.x, y_, v.y) for v in vs], fs, "b_cast", [tuple(v) for v in vs], lambda c, sgn=sgn: hb.m.to_3x3() @ Vector((0, sgn, 0)))
for ring_, sgn in ((hd, 1), (eye_, -1)):
    mid = Vector((0, -.2)) if sgn > 0 else Vector((0, -.252))
    for a, b in zip(ring_, ring_[1:] + ring_[:1]):
        m2 = (Vector(a) + Vector(b)) / 2 - (mid if sgn < 0 else Vector((0, (a[1] + b[1]) / 2)))
        take(fp, [hb.q(a[0], .034, a[1]), hb.q(b[0], .034, b[1]), hb.q(b[0], .046, b[1]), hb.q(a[0], .046, a[1])], [(0, 1, 2, 3)], "b_cast", [(0, 0), (.01, 0), (.01, .01), (0, .01)], lambda c, m2=m2, sgn=sgn, a=a, b=b: hb.m.to_3x3() @ Vector(((m2.x, 0, m2.y) if abs(m2.x) > .004 or sgn < 0 else (0, 0, -1))) * sgn)
for e in (-1, 1):  # a lip to pour from, each side
    b_.ball(.016, (e * .133, .0455, 0), "b_cast", (.8, .35, 1.2), 10)
hook(In(rail, tuple(q), (0, yy + 5, 0)))

# -- the shelf after it, with everything that was put by in the autumn -----------------------------------------------------------------------------------------------------------------
JY = 1.42
js = units
s0_, s1_ = .672, .945
ja, jb = by(GALLEY, s0_, True, JY, .185)[0], by(GALLEY, s1_, True, JY, .185)[0]
slab(js, [ja, jb, *(by(GALLEY, s, True, JY, -.02)[0] for s in span(s1_, s0_, 6))], UP * .026, "b_block", uv_all=lambda c: (c.x, c.z))
jway = (jb - ja).normalized()
jout = Vector((-jway.z, 0, jway.x))
jout = jout if jout.dot(GALLEY.frame(.8)[0] - ja) > 0 else -jout
for s in (.70, .81, .92):
    q = by(GALLEY, s, True, JY, .165)[0]
    w0, w1 = by(GALLEY, s, True, JY, -.01)[0], by(GALLEY, s, True, JY - .16, -.01)[0]
    slab(js, [q - jway * .012, q - UP * .022 - jway * .012, q.lerp(w1, .55) - UP * .02 - jway * .012, w1 - jway * .012, w0 - jway * .012], jway * .024, "b_block")
JAR = [(0, .001), (.041, .001), (.048, .012), (.048, .095), (.037, .117), (.037, .130)]


def jar_(p, at, fill, colour, lumps, k=1.0, lid="b_paper", dark=False):
    """Glass over what is in it, and a cloth cap tied down."""
    j = In(p, at)
    if dark:  # it lives behind a door
        j.lathe([(.043 * k, .001), (.048 * k, .012 * k), (.048 * k, .095 * k), (.038 * k, .117 * k)], (0, 0, 0), "b_wax", 12, caps=False, colour=colour)
    else:
        j.lathe([(x * k, y * k) for x, y in JAR], (0, 0, 0), "glass_clear", 16, caps=False)
        j.lathe([(0, .004 * k), (.0445 * k, .006 * k), (.0455 * k, fill * k), (0, (fill + .004) * k)], (0, 0, 0), "b_food", 14, colour=colour)
    j.lathe([(.053 * k, .108 * k), (.041 * k, .123 * k), (.0405 * k, .132 * k), (0, .138 * k)], (0, 0, 0), lid, 14, caps=False, wobble=.05, colour=lumps or "#e9dfc4")
    if not dark:
        j.lathe([(.0415 * k, .1215 * k), (.0436 * k, .1235 * k), (.0415 * k, .1255 * k)], (0, 0, 0), "b_wax", 12, caps=False, colour="#b98a4a")


FILL = [("#d9672b", "#8fae6a"), ("#7a2338", "#efe4cc"), ("#d8a53a", "#b9c9d0"), ("#8c9a3e", "#d9672b"), ("#5c2a45", "#e9dfc4"), ("#e0892f", "#7f9c8a"), ("#c6402f", "#efe4cc")]
on_shelf = lambda t: ja.lerp(jb, t) - jout * .085 + UP * .0262
stills = r.part("jars", touch=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.35), loose=True)
for i, t in enumerate((.10, .30, .62, .86)):
    c, l = FILL[i]
    jar_(stills, on_shelf(t), (.095, .080, .100, .070)[i], c, l, (1.0, 1.18, 1.05, .92)[i])
for i, t in enumerate((.20, .46, .74)):
    c, l = FILL[(i + 4) % 7]
    j = r.part("jam_jar", tuple(on_shelf(t)), (0, i * 37, 0), grab=dict(name=("Plum", "Carrot jam", "Cherry", "Piccalilli")[i], mass=.4, sounds=["tink_1"], volume=.35), shatter=dict(of="glass", broken="jam_jar_bits" + ("" if i == 0 else f"_{i + 1}"), mends=600, count=26), loose=True, turned=True)
    jar_(j, (0, 0, 0), .090, c, l, .96)
    k = sherds("jam_jar_bits", tuple(on_shelf(t)), ("#dfeeee", l), .10, 6, 20 + i, .003)
    k.lathe([(.085, 0), (.075, .004), (.04, .007), (0, .008)], (0, .001, 0), "b_wax", 14, colour=c, caps=False, wobble=.25)

# -- the dresser ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
DC, DT, DN = GALLEY.frame(0)
dy_ = yaw_of(DT)
dm = place(DC - DN * .10, (0, dy_, 0))
dat = lambda x, y, z: tuple(dm @ Vector((x, y, z)))
dr = r.part("dresser", dat(0, 0, 0), (0, dy_, 0), solid=True, touch=dict(sounds=["Burrow/drawer_open", "Burrow/drawer_shut"], volume=.35, cooldown=1))
DW, DD, DH = 1.56, .46, .86
dr.box((DW - .06, .08, DD - .10), (0, .04, DD / 2), "b_dark", bevel=0)
dr.box((DW - .02, DH - .115, .02), (0, .08 + (DH - .115) / 2, DD - .022), "b_green_in", bevel=0)
for s in (-1, 1):
    dr.box((.045, DH - .035, DD - .012), (s * (DW / 2 - .0225), (DH - .035) / 2, DD / 2), "b_green", bevel=.005)
dr.box((DW + .05, .036, DD + .03), (0, DH - .018, DD / 2 + .010), "b_block", bevel=.008)
for i in range(3):
    x = (i - 1) * .487
    front(dr, x, .665, .478, .145, DD - .012, "b_green", None, .032)
    for e in (-1, 1):
        knob(dr, (x + e * .11, .737, DD - .002), k=1.0)
    front(dr, x, .100, .478, .555, DD - .012, "b_green", ((.195, .185, -.195)[i], .44))
RACK = (1.225, 1.560)
RT, RD = 1.86, .205
for s in (-1, 1):
    edge = [(.0, DH), (RD + .02, DH), (RD + .015, DH + .10), (RD - .03, DH + .17), (RD, DH + .26), (RD, RACK[1] + .02), (RD - .02, RACK[1] + .10), (RD, RT), (0, RT)]
    dr.plate(edge, .024, (s * (DW / 2 - .022) + .012, 0, .004), "b_green", (0, -90, 0), bevel=.003)
for i in range(9):
    dr.box((DW / 9 - .004, RT - DH + .004, .012), ((i - 4) * (DW - .05) / 9, (RT + DH) / 2, .010), "b_green_in", bevel=.003)
for y in RACK:
    dr.box((DW - .05, .022, RD - .012), (0, y, RD / 2 + .008), "b_block", bevel=.004)
    dr.box((DW - .05, .012, .008), (0, y + .034, RD - .018), "b_block", bevel=.003)
dr.box((DW + .06, .030, RD + .05), (0, RT + .012, RD / 2 + .015), "b_green", bevel=.008)
dr.plate([(-DW / 2 + .02, 0), (DW / 2 - .02, 0), (DW / 2 - .02, -.045), *((x, -.050 - .032 * abs(math.sin(x * 2 * math.pi / .50))) for x in (DW / 2 - .02 - (DW - .04) * i / 36 for i in range(37))), (-DW / 2 + .02, -.045)], .014, (0, RT, RD - .010), "b_green", bevel=0)
for s in (-1, 1):
    ear(dr, (s * .05, RT + .020, RD - .02), (s * .135, RT + .185, RD - .03), (0, 0, 1), .075, .032, "b_green", "b_block", n=9, seg=10, proud=.004)
GLAZE = ("#e9e2cf", "#7d9fb5", "#d98a52", "#a9bda0")


crock = r.part("crockery", dat(0, 0, 0), (0, dy_, 0), touch=dict(sounds=["tink_0", "tink_2"], volume=.35), loose=True)
for j, y in enumerate(RACK):
    for i in range(6):
        x = (i - 2.5) * .238
        if (i, j) in ((1, 0), (4, 0), (5, 1)):
            continue
        rad = (.108, .098)[j]
        dish(crock, (x, y + .0025 + rad * .985, .052 + .006), (76, 0, 0), rad, GLAZE[(i + j) % 2 * 1 if i % 3 else 0], GLAZE[1 + (i * 2 + j) % 3])
for i, (j, x) in enumerate(((0, -1.5), (0, 1.5), (1, 2.5))):
    rad = (.108, .098)[j]
    p = r.part("plate", dat(x * .238, RACK[j] + .0025 + rad * .985, .058), (76, dy_, 0), grab=dict(name="Plate", mass=.3, sounds=["tink_2"], volume=.4), shatter=dict(of="china", broken="plate_bits" + ("" if i == 0 else f"_{i + 1}"), mends=600, count=24), loose=True, turned=True)
    p.lathe([(rad * .52, 0), (rad * .58, 0), (rad * .66, .006), (rad * .97, .017), (rad, .020), (rad * .97, .0215), (rad * .66, .0115), (rad * .56, .0075), (0, .007)], (0, 0, 0), "b_china", 30, colour=lambda co, rad=rad, i=i: GLAZE[1 + i % 3] if rad * .80 < co.xz.length < rad * .985 else GLAZE[0])
    sherds("plate_bits", dat(x * .238, RACK[j], .30), (GLAZE[0], GLAZE[1 + i % 3]), .15, 8, 60 + i, .004)
crock.lathe([(.055, 0), (.062, .003), (.098, .055), (.115, .095), (.118, .098), (.112, .098), (.094, .055), (.058, .010), (0, .008)], (-.52, DH + .001, .24), "b_china", 30, colour=GLAZE[1])
crock.lathe([(.050, 0), (.056, .003), (.084, .045), (.099, .080), (.102, .083), (.096, .083), (.080, .045), (.052, .010), (0, .008)], (-.52, DH + .0135, .24), "b_china", 28, colour=GLAZE[0])
for i, x in enumerate((-.62, -.44, .44, .62)):  # and cups on hooks, under the bottom shelf
    hk = In(crock, (x, RACK[0] - .011, RD - .055))
    hk.curve([(0, 0, 0), (0, -.012, .002), (0, -.022, .012), (0, -.016, .020)], .0022, "brass", 6, 3)
    c = In(crock, (x, RACK[0] - .078, RD - .050), (0, 90 * (1 if i % 2 else -1), 62))
    c.lathe([(.022, 0), (.026, .002), (.037, .020), (.040, .055), (.0385, .056), (.034, .020), (0, .006)], (0, -.028, 0), "b_china", 18, colour=GLAZE[(i + 1) % 4])
    c.curve([(0, .020, .036), (0, .024, .056), (0, .004, .062), (0, -.012, .036)], .0040, "b_china", 6, 3, colour=GLAZE[(i + 1) % 4])

# -- a drink ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
KX, KZ, KY = 5.62, 5.42, -7
kt = place((KX, 0, KZ), (0, KY, 0))
TT = .755
on_table = lambda x, z, y=0: tuple(kt @ Vector((x, TT + .0008 + y, z)))
def cuppa(p, colour, drink):
    p.lathe([(.027, .002), (.030, 0), (.034, .003), (.042, .030), (.043, .078), (.0415, .081), (.039, .078), (.038, .032), (.031, .010), (0, .009)], (0, 0, 0), "b_china", 22, colour=colour)
    p.curve([(0, .066, .042), (0, .072, .064), (0, .052, .074), (0, .026, .062), (0, .018, .040)], [.0058, .005, .005, .005, .006], "b_china", 7, 3, colour=colour)
    if drink:
        p.lathe([(.0392, .0655), (.036, .0645), (0, .0645)], (0, 0, 0), drink, 20, caps=False)


for i, (x, z, c) in enumerate(((-.22, -.36, GLAZE[1]), (.24, .30, GLAZE[2]))):
    n_ = "tea_dry" + ("" if i == 0 else f"_{i + 1}")
    p = r.part("tea", on_table(x, z), (0, 40 + i * 110, 0), edible=dict(drink=True, hot=True, stages=[n_], returns=25, name="Tea"), smooth_angle=50)
    cuppa(p, c, "b_tea")
    p = r.part("tea_dry", on_table(x, z), (0, 40 + i * 110, 0), loose=True, smooth_angle=50)
    cuppa(p, c, None)

# The table: legs like a hare's hind ones, and room for four if two of them are small.
kt_ = r.part("kitchen_table", (KX, 0, KZ), (0, KY, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.3))
TWX, TWZ = .43, .70
kt_.prism([(q.x, q.z) for q in oval((0, 0, 0), (TWX, 0, 0), (0, 0, TWZ), 36, .42)], .036, (0, TT - .036, 0), "b_block", bevel=.009)
kt_.loft([[(q.x, y, q.z) for q in oval((0, 0, 0), (TWX - .075, 0, 0), (0, 0, TWZ - .085), 28, .35)] for y in (TT - .115, TT - .030)], "b_green")
for sx in (-1, 1):
    for sz in (-1, 1):
        kt_.tube(through([(sx * (TWX - .115), TT - .05, sz * (TWZ - .135)), (sx * (TWX - .085), TT - .26, sz * (TWZ - .105)), (sx * (TWX - .125), .22, sz * (TWZ - .145)), (sx * (TWX - .080), .012, sz * (TWZ - .090))], [.034, .030, .019, .023], 3)[0], through([(0, 0, 0), (0, 1, 0), (0, 2, 0), (0, 3, 0)], [.034, .030, .019, .023], 3)[1], "b_green", 12, _smooth=True)
        kt_.lathe([(.022, 0), (.027, .004), (.025, .016), (.012, .022)], (sx * (TWX - .080), 0, sz * (TWZ - .090)), "b_green", 14)
ear_chair("kitchen_chair", tuple(kt @ Vector((-.72, 0, -.22))), KY + 82, "b_carrot", "b_green")
ear_chair("kitchen_chair", tuple(kt @ Vector((.10, 0, 1.00))), KY + 186, "b_moss", "b_block")
st = r.part("kitchen_stool", tuple(kt @ Vector((.70, 0, .18))), (0, 20, 0), solid=True, seat=dict(at_local=[0, .47, 0]), touch=dict(sounds=["wood_1"], volume=.25))
st.lathe([(.150, 0), (.163, .006), (.166, .020), (.158, .031), (.10, .027), (0, .024)], (0, .44, 0), "b_block", 30)
for k in range(3):
    a = k * 2.094
    f._leg(st, (math.cos(a) * .19, 0, math.sin(a) * .19), (math.cos(a) * .105, .446, math.sin(a) * .105), .014, .021, "b_green", 12)
    st.tube([(0, .20, 0), (math.cos(a) * .155, .20, math.sin(a) * .155)], .008, "b_green", 8)

# On the table: something half done in flour, bread, a pie that has been cut into, tea, and what is going to be soup.
pin = r.part("rolling_pin", on_table(.13, -.46, .0225), (0, KY + 74, 0), grab=dict(name="Rolling pin", mass=.6, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, 0, .15], radius=.10, sounds=["wood_1"], volume=.4), loose=True, turned=True)
pin.lathe([(.0, -.225), (.009, -.223), (.0135, -.214), (.0125, -.190), (.0105, -.165), (.013, -.148), (.0215, -.143), (.0225, -.138), (.0225, .138), (.0215, .143), (.013, .148), (.0105, .165), (.0125, .190), (.0135, .214), (.009, .223), (0, .225)], (0, 0, 0), "b_block", 20, (90, 0, 0), caps=False)
dough = In(kt_, (.08, TT + .0008, -.40))
dough.lathe([(.135, .0005), (.137, .005), (.125, .009), (.06, .0095), (0, .010)], (-.02, 0, .02), "b_food", 28, caps=False, wobble=.12, colour="#f0dfb8")
for i in range(5):
    a = i * 1.35 + .3
    dough.lathe([(.026, .0005), (.026, .006), (.020, .0085), (0, .009)], (-.02 + math.cos(a) * .185, 0, .10 + math.sin(a) * .11), "b_food", 14, caps=False, wobble=.10, colour="#e9cf98")
LX, LZ = -.16, .30
kt_.prism([(q.x, q.z) for q in oval((0, 0, 0), (.125, 0, 0), (0, 0, .20), 24, .55)], .0175, (LX, TT + .0004, LZ), "b_oak", (0, 24, 0), bevel=.004)


def crumb(p, pts, out, colour, by_=.0030):
    """What the knife shows, standing a hair proud of the crust; and the edge of it, since a hair can be seen behind."""
    n, mid = len(pts), sum((Vector(q) for q in pts), Vector()) / len(pts)
    take(p, pts, [tuple(range(n))], "b_food", [(0, 0)] * n, lambda q: out, colour=colour)
    take(p, list(pts) + [tuple(Vector(q) - out * by_) for q in pts], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "b_food", [(0, 0)] * (2 * n), lambda q: (q - mid) - out * (q - mid).dot(out), colour=colour)


def loaf_(p, z0, z1):
    prof = lambda t: 1 - .16 * abs(t) ** 6
    sect = [(-.050, 0), (.050, 0), (.055, .030), (.062, .055), (.055, .083), (.030, .098), (0, .101), (-.030, .098), (-.055, .083), (-.062, .055), (-.055, .030)]
    zs = span(z0, z1, 5)
    p.loft([[(x * prof(z / .14), y * prof(z / .14), z) for x, y in sect] for z in zs], "b_food", colour=lambda c: "#b9722f" if c.y > .05 else "#cf9148")
    for z, s in ((z0, -1), (z1, 1)):
        if abs(z) < .139:
            crumb(p, [(x * .94 * prof(z / .14), .004 + y * .94 * prof(z / .14), z + s * .0032) for x, y in sect], Vector((0, 0, s)), "#f3e3bd")


lf = r.part("loaf", on_table(LX, LZ, .0185), (0, KY + 24, 0), edible=dict(stages=["loaf_heel"], returns=40, name="Bread", bite="bite", crumbcolour="#d99a4e"), smooth_angle=55)
loaf_(lf, -.14, .075)
lh = r.part("loaf_heel", on_table(LX, LZ, .0185), (0, KY + 24, 0), loose=True, smooth_angle=55)
loaf_(lh, -.14, -.03)
kn = r.part("bread_knife", on_table(LX + .165, LZ + .05, .006), (0, KY + 16, 90), grab=dict(name="Bread knife", mass=.2, tags_out=["Weapon", "Damage", "DamageSharp"], tip=[0, 0, .16], radius=.05, sounds=["metal_2"], volume=.35), loose=True, turned=True)
kn.loft([oval((0, 0, z), (.0062, 0, 0), (0, h, 0), 10, .8) for z, h in ((-.118, .006), (-.112, .013), (-.06, .0115), (-.01, .013), (.002, .010))], "b_dark")
kn.mesh([(-.0008, .012, 0), (.0008, .012, 0), (.0004, -.016, 0), (-.0004, -.016, 0), (-.0008, .012, .19), (.0008, .012, .19), (.0004, -.016, .19), (-.0004, -.016, .19), (0, .004, .222)], [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 8, 5), (5, 8, 6), (6, 8, 7), (7, 8, 4)], "steel")


def pie(p, left):
    """Carrot, and mostly butter. left: how much of it, in turns."""
    n = max(6, round(30 * left))
    a0 = .4
    seg_ = [a0 + 2 * math.pi * left * i / n for i in range(n + 1)]
    prof = [(0, .012), (.098, .012), (.112, .046), (.120, .050), (.119, .058), (.108, .060), (.090, .066), (.045, .073), (0, .075)]
    pts = [(math.cos(a) * x * (1 + .018 * math.sin(a * 20) * (3 <= k <= 5)), y, math.sin(a) * x * (1 + .018 * math.sin(a * 20) * (3 <= k <= 5))) for a in seg_ for k, (x, y) in enumerate(prof)]
    m_ = len(prof)
    take(p, pts, [(i * m_ + k, i * m_ + k + 1, (i + 1) * m_ + k + 1, (i + 1) * m_ + k)[:4 if k < m_ - 2 else 2] + (((i + 1) * m_ + k,) if k == m_ - 2 else ()) for i in range(n) for k in range(m_ - 1)], "b_food", [(q[0], q[2]) for q in pts], lambda q: Vector((q.x, q.y - .038, q.z)), colour=lambda c: "#a9632a" if c.xz.length > .1 and c.y > .045 else "#d99a4c", soft_to=50)
    if left < .99:
        for a, s in ((seg_[0], -1), (seg_[-1], 1)):
            t_ = Vector((-math.sin(a), 0, math.cos(a))) * s
            face_ = [(math.cos(a) * x * k, y, math.sin(a) * x * k) for x, y, k in ((x, y, 1 + .018 * math.sin(a * 20) * (3 <= i <= 5)) for i, (x, y) in enumerate(prof))]
            take(p, face_, [tuple(range(m_))], "b_food", prof, lambda q, t_=t_: t_, colour="#e0a35a")
            inner = [(math.cos(a) * x + t_.x * .0032, y, math.sin(a) * x + t_.z * .0032) for x, y in ((.009, .020), (.094, .020), (.103, .047), (.088, .057), (.045, .064), (.009, .066))]
            crumb(p, inner, t_, "#d9601f")
    for k in range(3):  # ears, in pastry
        a = a0 + 2 * math.pi * (.12 + k * .16)
        if (a - a0) / (2 * math.pi) < left - .08:
            p.lathe([(.013, 0), (.010, .004), (0, .005)], (math.cos(a) * .055, .0715, math.sin(a) * .055), "b_food", 9, colour="#c07f38", caps=False)


PX_, PZ_ = .16, .06
tin = r.part("pie_dish", on_table(PX_, PZ_), (0, KY, 0), touch=dict(sounds=["tink_2"], volume=.3))
tin.lathe([(.092, 0), (.100, .003), (.116, .044), (.127, .049), (.127, .052), (.114, .048), (.100, .010), (0, .009)], (0, 0, 0), "b_china", 32, colour=GLAZE[1])
for name, left in (("pie", .82), ("pie_bit", .55), ("pie_heel", .28)):
    p = r.part(name, on_table(PX_, PZ_, .002), (0, KY, 0), smooth_angle=50, **(dict(edible=dict(stages=["pie_bit", "pie_heel"], returns=45, name="Carrot pie", bite="bite", crumbcolour="#d99a4c")) if name == "pie" else dict(loose=True)))
    pie(p, left)

pt = r.part("teapot", on_table(-.12, -.06), (0, KY + 150, 0), grab=dict(name="Teapot", mass=.6, pour=dict(lip=[0, .118, .148], colour="#8a4a1c"), sounds=["tink_0"], volume=.35), loose=True, turned=True, smooth_angle=50)
pt.lathe([(.040, 0), (.046, .003), (.050, .008), (.074, .030), (.086, .062), (.080, .096), (.058, .120), (.040, .126), (.0, .126)], (0, 0, 0), "b_china", 32, colour=GLAZE[3])
pt.lathe([(.043, .125), (.042, .130), (.024, .141), (.009, .146), (.0075, .152), (.0, .153)], (0, 0, 0), "b_china", 24, caps=False, colour=GLAZE[3])
for e in (-1, 1):
    ear(pt, (e * .004, .150, 0), (e * .018, .188, -.004), (0, 0, 1), .016, .010, "b_china", n=6, seg=7)
pt.curve([(0, .042, .070), (0, .055, .108), (0, .095, .126), (0, .122, .152)], [.019, .0145, .0105, .0080], "b_china", 12, 4, colour=GLAZE[3])
pt.curve([(0, .098, -.072), (0, .114, -.112), (0, .078, -.132), (0, .042, -.108), (0, .036, -.076)], [.0085, .0072, .0070, .0070, .0085], "b_china", 9, 4, colour=GLAZE[3])
r.spot("bits", on_table(-.12, -.06, .20), of="steam", size=[.05, .08, .05], rate=2)

# Carrots. One bite, and there is half of one.
def carrot(p, k, bitten=False):
    veg(p, k, (0, 0, 0))
    long_ = VEG[k]["co"]
    zs = [c[2] for c in long_]
    tops(p, (0, 0, min(zs) + .006), (0, 180, 0), .85, 4)


def stub(p):
    p.lathe([(0, -.050), (.012, -.049), (.020, -.040), (.021, -.020), (.0185, .012), (.0175, .016), (.012, .013), (0, .016)], (0, 0, 0), "b_food", 14, (90, 0, 0), caps=False, colour="#e8812c", wobble=.05)
    tops(p, (0, 0, -.045), (0, 180, 0), .85, 4)


for i, (x, z, yy, k) in enumerate(((-.27, .02, 62, "carrot"), (-.29, .10, 80, "carrot_b"), (.30, .47, -30, "carrot"))):
    n_ = "carrot_bit" + ("" if i == 0 else f"_{i + 1}")
    p = r.part("carrot", on_table(x, z, .019), (0, yy, 0), edible=dict(stages=[n_], returns=30, name="Carrot", bite="Burrow/crunch", crumbcolour="#e8812c"), loose=True)
    carrot(p, k)
    stub(r.part("carrot_bit", on_table(x, z, .019), (0, yy, 0), loose=True))

# Over it, the one lamp in the place that hangs.
top_at = GALLEY.at(float(GALLEY.back(Vector((KX, 1, KZ)))[0]), .5)
pd = r.part("pendant", tuple(top_at - UP * .046), (0, 0, 0), swing=dict(stiffness=14, damping=.7, push=30, limit=14, sounds=["metal_2"], volume=.2), lamp=dict(bulb="bulb_warm", light=dict(colour="#ffdca8", power=3.4, reach=5.5, at=[0, -.62, 0])), loose=True, turned=True)
drop = .47
pd.lathe([(.040, -.022), (.042, -.018), (.042, 0)], (0, 0, 0), "brass_dull", 22)
pd.tube([(0, -.02, 0), (0, -drop, 0)], .0035, "ink", 7)
pd.lathe([(.200, -.150), (.203, -.146), (.196, -.130), (.150, -.078), (.080, -.044), (.036, -.032), (.032, .006), (.012, .020)], (0, -drop, 0), "b_enamel", 40, caps=False)
pd.lathe([(.032, -.036), (.078, -.050), (.146, -.084), (.190, -.132), (.200, -.150)], (0, -drop, 0), "b_wax", 40, caps=False)
pd.lathe([(.019, -.066), (.021, -.060), (.021, -.028), (.034, -.024)], (0, -drop, 0), "brass_dull", 16, caps=False)
pd.lathe([(0, -.150), (.020, -.144), (.034, -.118), (.032, -.094), (.018, -.062), (.016, -.040)], (0, -drop, 0), "bulb_warm", 18, caps=False)
r.light((KX, 1.46, KZ), "#ffe2b8", .75, 4.5, bulb=.2)

# -- the larder -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
lard = r.part("larder", solid=True)
LV = (.095, .52, .92, 1.26)
LT = 1.62
la, lb, lway, lout = fitted(lard, GALLEY, True, .045, .235, .52, LV, LT, "b_green")
lyaw = yaw_of(lout)
lw = (lb - la).length
for e, q0, d in ((1, la, 1), (-1, lb, -1)):
    # Each leaf is hung on the outside of the frame.
    hinge_ = q0 + lway * d * .052 + lout * .017 + UP * .100
    leaf_w = lw / 2 - .054
    dl = r.part("larder_door", tuple(hinge_), (0, lyaw, 0), hinge=dict(open=95 * d * (1 if lway.dot(place((0, 0, 0), (0, lyaw, 0)).to_3x3() @ Vector((1, 0, 0))) > 0 else -1) * -1, axis="y", seconds=.8, text="Open", sound="creak_1", shuts="wood_0"), turned=True, loose=True)
    k = d * (1 if lway.dot(place((0, 0, 0), (0, lyaw, 0)).to_3x3() @ Vector((1, 0, 0))) > 0 else -1)
    front(In(dl), k * leaf_w / 2, .0, leaf_w - .004, .72, 0, "b_green", (k * (leaf_w / 2 - .045), .56), .062, .022)
    front(In(dl), k * leaf_w / 2, .725, leaf_w - .004, .725, 0, "b_green", None, .062, .022)
    knob(dl, (k * (leaf_w - .045), .80, .022))
    for y in (.10, 1.33):
        dl.tube([(0, y - .03, .026), (0, y + .03, .026)], .0065, "brass", 8)
inl = lambda x, y, z: tuple(la + lway * x * lw + UP * (y + .0245) - lout * z)
goods = r.part("larder_goods", touch=dict(sounds=["tink_1", "cloth_0"], volume=.3), loose=True)
for i in range(4):
    jar_(goods, inl(.14 + .13 * i, LV[2], .16 + .05 * (i % 2)), .092, FILL[i][0], FILL[i][1], 1.05, dark=True)
for i in range(5):
    jar_(goods, inl(.13 + .175 * i, LV[3], .15 + .04 * (i % 2)), .080, FILL[(i * 2 + 1) % 7][0], FILL[(i * 2 + 1) % 7][1], .92, dark=True)
c = inl(.76, LV[2], .20)
goods.lathe([(.105, 0), (.112, .006), (.112, .070), (.105, .076), (0, .077)], c, "b_wax", 30, colour="#d9672b")
goods.prism([(0, 0), (.09, -.028), (.095, .0), (.09, .028)], .060, inl(.60, LV[2], .12), "b_food", (0, 40, 0), bevel=.004, colour="#efc75e")
basket(goods, inl(.30, LV[1], .23), .14, .11, .085, seg=20)
for i in range(5):
    a = i * 2.4
    q = Vector(inl(.30, LV[1], .23)) + Vector((math.cos(a) * .030 * math.sqrt(i + .3), .034 + .010 * (i < 3), math.sin(a) * .030 * math.sqrt(i + .3)))
    goods.lathe([(0, -.028), (.013, -.024), (.0205, -.008), (.0195, .010), (.011, .024), (0, .028)], tuple(q), "b_wax", 12, (80, i * 71, 0), caps=False, colour=("#d9b58c", "#ead9be", "#c99a72")[i % 3])
for i, (x, z, h) in enumerate(((.66, .20, .19), (.84, .22, .16))):  # flour, and oats
    q = Vector(inl(x, LV[1], z))
    garment(In(goods, tuple(q)), [(.002, 0, 0, .060, .050), (.02, 0, 0, .078, .064), (h * .55, 0, 0, .080, .066), (h * .82, 0, 0, .066, .056), (h * .90, 0, 0, .030, .028), (h * .95, 0, 0, .036, .032), (h * 1.08, 0, 0, .052, .044)], "b_paper", 18, .05)
for i in range(8):
    a = i * 2.4
    q = Vector(inl(.27 + .05 * (i % 5), LV[0], .14 + .07 * (i % 3))) + UP * (.030 + .038 * (i > 4))
    settle(goods, lambda: veg(goods, "potato", tuple(q), (i * 40, i * 77, 0), .95 + .1 * (i % 3)), lard, lift=.12, tilt=30)
settle(goods, lambda: veg(goods, "cabbage", tuple(Vector(inl(.74, LV[0], .22)) + UP * .078), (-90, 30, 0), .95), lard, lift=.12)

# -- the cold box -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
cq_, cy_ = by(GALLEY, .672, False, 0, .06)
cm_ = place(cq_, (0, cy_, 0))
cat_ = lambda x, y, z: tuple(cm_ @ Vector((x, y, z)))
CW, CD, CH = .82, .50, .62
cbx = r.part("ice_chest", tuple(cq_), (0, cy_, 0), solid=True, touch=dict(sounds=["wood_0"], volume=.25))
for s in (-1, 1):
    cbx.box((.045, CH - .09, CD), (s * (CW / 2 - .0225), .09 + (CH - .09) / 2, CD / 2), "b_block", bevel=.006)
for z in (.0225, CD - .0225):
    cbx.box((CW - .088, CH - .09, .044), (0, .09 + (CH - .09) / 2, z), "b_block", bevel=0)
cbx.box((CW - .06, .03, CD - .06), (0, .105, CD / 2), "b_block", bevel=0)
cbx.box((CW - .084, .012, CD - .084), (0, .30, CD / 2), "steel", bevel=0)
for s in (-1, 1):
    cbx.box((.004, .32, CD - .09), (s * (CW / 2 - .047), .455, CD / 2), "steel", bevel=0)
for z in (.0465, CD - .0465):
    cbx.box((CW - .092, .32, .004), (0, .455, z), "steel", bevel=0)
for sx in (-1, 1):
    for z in (.05, CD - .05):
        f._leg(cbx, (sx * (CW / 2 - .05), 0, z), (sx * (CW / 2 - .05), .10, z), .020, .028, "b_dark", 12)
front(In(cbx), 0, .135, CW - .10, .44, CD - .002, "b_block", None, .055, .018)
for x in (-CW / 2 + .012, CW / 2 - .012):
    for y in (.16, .54):
        cbx.box((.006, .050, .10), (x + math.copysign(.0135, x), y, CD - .06), "brass_dull", bevel=.002)
lid = r.part("ice_chest_lid", cat_(0, CH + .003, .012), (0, cy_, 0), hinge=dict(open=-80, axis="x", seconds=.8, text="Open", sound="creak_0", shuts="wood_1"), turned=True, loose=True)
lid.box((CW + .03, .045, CD + .015), (0, .0225, (CD + .015) / 2 - .002), "b_block", bevel=.010)
lid.box((CW - .10, .018, CD - .10), (0, -.008, CD / 2 - .012), "steel", bevel=.004)
lid.box((.09, .055, .010), (0, .012, CD + .018), "brass", bevel=.004)
for x in (-.25, .25):
    lid.tube([(x - .04, .012, -.004), (x + .04, .012, -.004)], .008, "brass", 9)
for i, (x, y, z, rot, s) in enumerate(((-.21, .361, .19, 8, .11), (-.05, .358, .30, -20, .105))):
    p = r.part("ice_block", cat_(x, y, z), (0, cy_ + rot, 0), grab=dict(name="Ice", mass=.8, tags_out=["Cold", "Freezer"], radius=.09, sounds=["tink_0"], volume=.35), loose=True, turned=True, smooth_angle=30)
    p.box((s * 1.25, s, s), (0, 0, 0), "b_ice", bevel=.012, segments=2, colour="#ffffff")
    p.wonk(.006, 9)
milk = r.part("milk", cat_(.28, .309, .20), (0, cy_, 0), edible=dict(drink=True, cold=True, returns=25, name="Milk", stages=["milk_dry"]), loose=True)
MB = [(.030, .0), (.034, .003), (.035, .012), (.035, .125), (.030, .150), (.020, .172), (.0175, .195), (.0195, .200), (.0195, .206), (.016, .206)]
milk.lathe(MB, (0, 0, 0), "glass_clear", 20, caps=False)
milk.lathe([(0, .004), (.031, .005), (.0325, .012), (.0325, .124), (.0275, .148), (.018, .168), (0, .169)], (0, 0, 0), "b_wax", 18, colour="#fbf7ea")
md = r.part("milk_dry", cat_(.28, .309, .20), (0, cy_, 0), loose=True)
md.lathe(MB, (0, 0, 0), "glass_clear", 20, caps=False)
md.lathe([(0, .003), (.030, .004), (.032, .010), (.028, .013), (0, .010)], (0, 0, 0), "b_wax", 16, colour="#fbf7ea")

# -- what came up this morning ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
gq, gy = by(GALLEY, .842, False, 0, .30)
gm = place(gq, (0, gy + 9, 0))
crate = r.part("vegetable_crate", tuple(gq), (0, gy + 9, 0), solid=True, touch=dict(sounds=["wood_1"], volume=.3), smooth_angle=60)
GW, GD, GH = .62, .42, .30
for s in (-1, 1):
    for k in range(3):
        crate.box((GW, .082, .012), (0, .052 + k * .098, s * (GD / 2 - .006)), "b_oak", (0, 0, luck.uniform(-.5, .5)), bevel=.002)
        crate.box((.012, .082, GD - .03), (s * (GW / 2 - .018), .052 + k * .098, 0), "b_oak", bevel=.002)
    for z in (-1, 1):
        crate.box((.030, GH, .030), (s * (GW / 2 - .040), GH / 2, z * (GD / 2 - .028)), "b_oak", bevel=.003)
crate.box((GW - .03, .010, GD - .03), (0, .135, 0), "b_oak", bevel=0)
heap = r.part("vegetables", tuple(gq), (0, gy + 9, 0), touch=dict(sounds=["rustle_0", "rustle_1"], volume=.3), loose=True, smooth_angle=60)
heap.lathe([(.27, .140), (.22, .19), (.10, .215), (0, .22)], (0, 0, 0), "soil", 16, caps=False, scale=(1, 1, .66), wobble=.1)
for i, (x, y, z, rx, ry) in enumerate(((-.20, .275, .06, 14, 20), (-.12, .285, .02, 10, 4), (-.05, .270, .08, 16, -8), (-.16, .315, -.05, 8, 32), (-.03, .320, -.02, 6, -22))):
    m = settle(heap, lambda: veg(heap, "carrot_b", (x, y - .012, z), (rx, ry, i * 60)), crate) @ place((x, y - .012, z), (rx, ry, 0))
    d = -(m.to_3x3() @ Vector((0, 0, 1)))
    tops(heap, tuple(m @ Vector((0, 0, -.092))), (8 - math.degrees(math.asin(d.y)), yaw_of(d), 0), 1.05, 4)
settle(heap, lambda: veg(heap, "cabbage", (.14, .305, -.06), (-80, 20, 0), 1.0), crate)
for i, (k, x, y, z) in enumerate((("turnip", .10, .270, .115), ("turnip", .205, .268, .100), ("onion", .235, .262, .010), ("onion", .02, .262, .150))):
    settle(heap, lambda: veg(heap, k, (x, y, z), (-70 + i * 20, i * 80, 0)), crate)
cab = r.part("cabbage", tuple(gm @ Vector((.44, .092, .10))), (-90, 30, 0), grab=dict(name="Cabbage", mass=.8, sounds=["rustle_1"], volume=.4), loose=True, turned=True, smooth_angle=60)
veg(cab, "cabbage", (0, 0, 0))

# Drying, on a pole along the wall: sage, thyme, marigolds, something for coughs. Then onions, and garlic against the wrong sort of guest.
POLE = 1.93
pl = [by(GALLEY, s, False, 0, .50)[0] + UP * POLE for s in span(.585, .925, 6)]
pole = r.part("drying_pole", smooth_angle=60)
pole.tube([tuple(q) for q in pl], .012, "bark", 9, ends="round", _smooth=True)
for s in (.61, .90):
    q = by(GALLEY, s, False, 0, .50)[0] + UP * POLE
    w = GALLEY.at(GALLEY.back(q)[0], GALLEY.up_to(POLE + .28, right=False))
    pole.tube([tuple(q + UP * .014), tuple(w)], .0035, "b_straw", 6)
    pole.tube([tuple(q + Vector((0, math.cos(a) * .0155, 0)) + (q - w).normalized().cross(UP).cross(UP).normalized() * math.sin(a) * .0155) for a in (2 * math.pi * k / 12 for k in range(13))], .0033, "b_straw", 5)


def bunch(name, s, kind, colour, tip, **k):
    q = by(GALLEY, s, False, 0, .50)[0] + UP * (POLE - .010)
    p = r.part(name, tuple(q), (0, luck.uniform(0, 360), 0), swing=dict(sounds=["rustle_0", "rustle_1"], volume=.3, stiffness=22, damping=1.2, push=40, limit=30), loose=True, turned=True, lm=0)
    p.tube([(math.cos(a) * .013, .010 + math.sin(a) * .013, 0) for a in (2 * math.pi * i / 10 for i in range(11))], .0022, "b_straw", 5)
    p.tube([(0, -.002, 0), (0, -.050, 0)], .0020, "b_straw", 5)
    if kind == "herb":
        p.lathe([(.013, -.066), (.0155, -.062), (.0155, -.050), (.013, -.046)], (0, 0, 0), "b_straw", 12)
        for i in range(11):
            a, d = i * 137.5, luck.uniform(8, 24)
            long_s = luck.uniform(.17, .25)
            m = place((0, -.052, 0), (90 - d, a, 0))
            flora._twig(p, [tuple(m @ Vector((0, 0, -.03))), tuple(m @ Vector((0, 0, long_s * .85)))], .0014, "b_leaf", mix(colour, "#6b5a3a", .5), 3)
            for j in range(3):
                e = m @ place((0, 0, long_s * (.34 + .22 * j)), (0, 0, j * 110 + i * 30)) @ place((0, 0, 0), (-22, 0, 0))
                flora.leaf(p, tuple(e.translation), euler(e), long_s * .42, long_s * .22, "b_leaf", colour, bend=.2, fold=.2, tip=tip, sway=.25, nu=2, nv=2, cell=flora.BROAD)
        if k.get("flower"):
            for i in range(9):
                a, d = i * 137.5, 6 + 2.0 * i
                m = place((0, -.052, 0), (90 - d, a, 0))
                flora._twig(p, [tuple(m @ Vector((0, 0, -.02))), tuple(m @ Vector((0, 0, .236)))], .0014, "b_leaf", mix(colour, "#6b5a3a", .5), 3)
                p.lathe([(0, -.006), (.012, 0), (.021, .006), (.012, .012), (0, .013)], tuple(m @ Vector((0, 0, .24))), "b_wax", 9, euler(m @ place((0, 0, 0), (90, 0, 0))), caps=False, colour=k["flower"])
    else:
        n = k["n"]
        p.tube([(0, -.04, 0), (0, -.05 - n * k["gap"], 0)], .006, "b_straw", 7)
        for i in range(n):
            a = i * 2.2
            r_ = k["out"]
            veg(p, kind, (math.cos(a) * r_, -.075 - i * k["gap"], math.sin(a) * r_), (-90 + 24 * math.sin(a), 0, 24 * math.cos(a)), k["size"])


bunch("sage", .625, "herb", "#7c9477", "#b3c2a2")
bunch("marigolds", .680, "herb", "#55733a", "#8aa04f", flower="#e8872a")
bunch("onions", .795, "onion", "", "", n=5, gap=.046, out=.036, size=.86)
bunch("garlic", .848, "garlic", "", "", n=7, gap=.034, out=.026, size=.92)
bunch("lavender", .900, "herb", "#6f8268", "#8f86b8", flower="#8d7cc4")

# Matches, by the range, on the end of the worktop: a box, and one of them already going.
mq = (AB[1] + AB[4].lerp(AB[5], .35)) / 2
mt_ = Vector((mq.x, TOP + .0006, mq.z))
mb = r.part("matchbox", tuple(mt_), (0, ryaw + 24, 0), touch=dict(sounds=["rustle_0"], volume=.3))
mb.box((.056, .016, .036), (0, .008, 0), "b_paper", bevel=.0008, colour="#d9672b")
mb.box((.030, .0135, .032), (.028, .0078, 0), "b_paper", bevel=.0006, colour="#e8dcbc")
mb.box((.052, .012, .0012), (0, .008, .0190), "b_paper", bevel=0, colour="#5a3a30")
for i in range(5):
    mb.box((.040, .0018, .0018), (.030, .0160 + .0004 * (i % 2), -.010 + i * .005), "b_paper", (0, luck.uniform(-3, 3), 0), bevel=0, colour="#ecd7a8")
    mb.ball(.0021, (.0505, .0162 + .0004 * (i % 2), -.010 + i * .005), "b_paper", (1.4, 1, 1), 6, colour="#a8322a")
match = r.part("match", (mt_.x - .02, mt_.y + .0030, mt_.z + .085), (0, 38, 0), grab=dict(name="Match, lit", mass=.01, tags_out=["Fire", "Hot"], tip=[0, 0, .075], radius=.03, home_after=45), loose=True, turned=True)
match.box((.0026, .0026, .095), (0, 0, .020), "b_paper", bevel=0, colour="#ecd7a8")
match.ball(.0036, (0, .0006, .068), "b_ember", (1, 1, 1.6), 8)
# And a pot of spoons, on the side with the sink.
sp = r.part("spoon_pot", tuple(end(-.74, TOP + .0006, .22)), (0, 0, 0), touch=dict(sounds=["wood_1", "tink_1"], volume=.35), lm=0)
sp.lathe([(.050, 0), (.055, .004), (.060, .060), (.056, .130), (.060, .140), (.055, .140), (.052, .128), (.055, .060), (.050, .010), (0, .009)], (0, 0, 0), "b_china", 24, colour=GLAZE[2])
for i in range(5):
    a = i * 1.26 + .4
    foot_, tip_ = Vector((-math.cos(a) * .022, .014, -math.sin(a) * .022)), Vector((math.cos(a) * .075, .285 + .03 * (i % 3), math.sin(a) * .075))
    sp.tube([tuple(foot_), tuple(tip_)], [.0050, .0056], "b_block" if i % 2 else "b_oak", 7)
    m = (tip_ - foot_).normalized().to_track_quat("Y", "Z").to_matrix().to_4x4()
    sp.ball(.021, tuple(tip_ + (tip_ - foot_).normalized() * .020), "b_block" if i % 2 else "b_oak", (1, 1.45, .32), 12, euler(m))

# -- and what grows on it ----------------------------------------------------------------------------------------------------------------------
wild = random.Random(21)
r.mat("b_fur", "#94704a", tex="carpet", tile=.3, gloss=.05, wrap=.6)
grow = r.part("growing", loose=True, lm=0)
here = lambda x, z: Vector((x, hill(x, z) - .02, z))


def blade(q, tall, lean, c, tip, wide=.062, yaw=None):
    flora.leaf(grow, tuple(q), (-lean, wild.uniform(0, 360) if yaw is None else yaw, 0), tall, tall * wide + .005, "b_leaf", c, bend=wild.uniform(.08, .5), fold=0, tip=tip, nu=1, nv=2, cell=None, sway=.6)


def stalk(q, tall, c="#5d8a3c"):
    """Up from q, not quite straight. Gives its top."""
    top_ = q + Vector((wild.uniform(-.14, .14) * tall, tall, wild.uniform(-.14, .14) * tall))
    flora._twig(grow, [tuple(q - UP * .02), tuple(q.lerp(top_, .5) + Vector((wild.uniform(-.02, .02), 0, wild.uniform(-.02, .02)))), tuple(top_)], .0024, "b_leaf", c, 3, .5)
    return top_


def bloom(q, kind, k=1.0):
    rot = (wild.uniform(-38, -8), wild.uniform(-30, 30), 0)
    one = lambda prof, c, seg=8, **m: grow.lathe([(a * k, b * k) for a, b in prof], tuple(q), "b_leaf", seg, rot, caps=False, colour=c, uv_all=flora.solid(), sway=.5, **m)
    if kind == "daisy":
        one([(0, 0), (.021, .004)], "#fbf8ee", wobble=.25)
        one([(.0075, .002), (0, .007)], "#f0b92e")
    elif kind == "buttercup":
        one([(0, 0), (.009, .004), (.014, .013)], "#f4cf2c")
    elif kind == "cornflower":
        one([(0, 0), (.006, .010), (.020, .019)], "#4a6cd6", wobble=.5)
        one([(.008, .013), (0, .018)], "#6a3f9c")
    elif kind == "poppy":
        one([(0, 0), (.022, .009), (.034, .031)], "#dc4326", wobble=.3)
        one([(.009, .008), (0, .016)], "#2c2230")
    else:  # clover
        one([(0, 0), (.012, .005), (.013, .013), (0, .022)], "#d58db4", 7)


# Right up to the glass, thick, and thinner as it goes away. Somebody has to be able to see over it, so it is tallest at the sides.
GR = (("#4f8030", "#a9c65a"), ("#5f8f38", "#c3d06c"), ("#6f9440", "#d9cf86"))
for i in range(225):
    d = .10 + 4.2 * wild.random() ** 1.9
    x = WC.x + wild.uniform(-1, 1) * (1.05 + .62 * d)
    if d > 1.4 and abs(x - path_x(OUT + d)) < .42:
        continue
    q, tall = here(x, OUT + d), wild.uniform(.12, .24) + .10 * smooth(abs(x - WC.x) - .35)
    for _ in range(4 if d < 1.5 else 3):
        blade(q + Vector((wild.uniform(-.05, .05), -.012, wild.uniform(-.05, .05))), tall * wild.uniform(.6, 1.15), wild.uniform(60, 86), *wild.choice(GR))
for i in range(34):  # clover, four leaves only the once
    q = here(WC.x + wild.uniform(-1.0, 1.0), OUT + wild.uniform(.05, .55))
    up_ = wild.uniform(.035, .075)
    for k in range(4 if i == 17 else 3):
        flora.leaf(grow, tuple(q + UP * up_), (-12, i * 50 + k * (90 if i == 17 else 120), 0), .030, .032, "b_leaf", "#4d8a3a", bend=0, fold=.1, tip="#86b85a", nu=1, nv=1, sway=.3)
for i in range(60):  # and by the little one
    q = here(PC.x + wild.uniform(-1.3, 1.1), OUT + .35 + 3.2 * wild.random() ** 1.5)
    for _ in range(3):
        blade(q + Vector((wild.uniform(-.06, .06), -.012, wild.uniform(-.06, .06))), wild.uniform(.16, .36), wild.uniform(60, 84), *wild.choice(GR))
KINDS = ("daisy", "daisy", "buttercup", "clover", "cornflower", "daisy", "buttercup", "poppy")
for i in range(74):
    d = .16 + 3.4 * wild.random() ** 1.6
    x = WC.x + wild.uniform(-1, 1) * (1.0 + .6 * d)
    if d > 1.4 and abs(x - path_x(OUT + d)) < .4:
        continue
    kind = KINDS[i % len(KINDS)]
    bloom(stalk(here(x, OUT + d), wild.uniform(.09, .17) + (.10 if kind in ("poppy", "cornflower") else 0) + .12 * smooth(abs(x - WC.x) - .5)), kind, 1.0 + .25 * d)
for i in range(64):  # it hangs over the edge as well, with the earth showing behind it
    a = math.radians(wild.uniform(12, 168))
    ring_ = wm + WT * (W_DEEP + wild.uniform(.10, .24)) + WN * math.cos(a) * (W_OUT + .095) + UP * math.sin(a) * (W_OUT + .095)
    out_ = WN * math.cos(a) + UP * math.sin(a)
    blade(ring_, wild.uniform(.08, .22), -math.degrees(math.asin(max(-1, min(1, .55)))), *wild.choice(GR), .05, yaw=yaw_of(WT) + wild.uniform(-50, 50))
for i, (x, z, tall) in enumerate(((-.16, .80, 1.22), (.12, 1.0, 1.40), (.34, .75, 1.02))):
    q = here(PC.x + x, OUT + z)  # foxgloves, at the little window
    top_ = q + Vector((wild.uniform(-.05, .05), tall, wild.uniform(-.05, .05)))
    flora._twig(grow, [tuple(q), tuple(q.lerp(top_, .5) + Vector((.02, 0, 0))), tuple(top_)], .006, "b_leaf", "#6c8f4a", 4, .3)
    for k in range(6):
        flora.leaf(grow, tuple(q + UP * .06 * k), (-35 + 4 * k, k * 137, 0), .24 - .02 * k, .10, "b_leaf", "#4f7d3c", bend=.5, fold=.2, tip="#86a860", nu=2, nv=2, sway=.2)
    for k in range(21):
        t = k / 20
        a = k * 137.5 + i * 40
        m = place(tuple(q.lerp(top_, .48 + .50 * t)), (112, a, 0))
        s = 1 - .72 * t
        grow.lathe([(.008 * s, 0), (.028 * s, .034 * s), (.040 * s, .085 * s)], tuple(m.translation), "b_leaf", 7, (112, a, 0), caps=False, colour=mix("#d774ae", "#f3cfe2", t), uv_all=flora.solid(), sway=.3)
for x, z, tall, k in TREES:
    q = here(x, z)
    top_ = q + Vector((.25, tall, -.1))
    grow.curve([tuple(q - UP * .2), tuple(q + Vector((-.06, tall * .4, 0))), tuple(top_), tuple(top_ + Vector((.2, k * .7, .1)))], [.24, .16, .13, .05], "b_root", 9, 3)
    for e in (-1, 1):
        grow.curve([tuple(q + UP * tall * .8 + Vector((.18, 0, 0))), tuple(top_ + Vector((e * k * .4, k * .25, .1 * e))), tuple(top_ + Vector((e * k * .7, k * .55, .2 * e)))], [.09, .06, .03], "b_root", 6, 2)

# Further down: a fence, with a gate for the path; next year's carrots; and whoever lives over the way.
yond = r.part("over_the_way", loose=True)
FZ = lambda x: 19.4 + .055 * x + .4 * math.sin(x * .3)
gx = path_x(19.6)
stand_at = lambda x: here(x, FZ(x))
for lo_, hi_ in ((-17.5, gx - .75), (gx + .75, gx + 17)):
    n_ = round((hi_ - lo_) / 2.1)
    xs = [lo_ + (hi_ - lo_) * i / n_ for i in range(n_ + 1)]
    for i, x in enumerate(xs):
        yond.box((.12, 1.35, .10), tuple(stand_at(x) + UP * .42), "b_root", (wild.uniform(-3, 3), wild.uniform(-14, 14), wild.uniform(-3, 3)), bevel=0, taper=.86)
        if i:
            for h_ in (.42, .80):
                yond.tube([tuple(stand_at(xs[i - 1]) + UP * (h_ + wild.uniform(-.04, .04)) - Vector((0, 0, .05))), tuple(stand_at(x) + UP * (h_ + wild.uniform(-.04, .04)) - Vector((0, 0, .05)))], .042, "b_root", 5)
ga, gb = stand_at(gx - .66), stand_at(gx + .66)
for k in range(5):
    yond.tube([tuple(ga + UP * (.16 + .19 * k)), tuple(gb + UP * (.16 + .19 * k))], .026, "b_beam", 5)
for q0, q1 in ((ga + UP * .1, ga + UP * 1.0), (gb + UP * .1, gb + UP * 1.0), (ga + UP * .16, gb + UP * .92)):
    yond.tube([tuple(q0 - Vector((0, 0, .03))), tuple(q1 - Vector((0, 0, .03)))], .030, "b_beam", 5)
for k in range(3):
    z = 12.3 + k * .75
    yond.tube([tuple(here(x, z + .06 * math.sin(x * 2)) - UP * .03) for x in (-5.0, -4.2, -3.4, -2.6, -1.9)], [.10, .17, .16, .17, .09], "soil", 8, _smooth=True)
    for i in range(9):
        x = -4.75 + i * .33 + wild.uniform(-.05, .05)
        q = here(x, z + .06 * math.sin(x * 2)) + UP * .11
        for j in range(4):
            flora.leaf(grow, tuple(q), (-wild.uniform(48, 74), j * 90 + wild.uniform(-20, 20), 0), wild.uniform(.22, .32), .15, "b_leaf", "#3f7a2e", bend=.35, fold=.1, tip="#8db84c", nu=1, nv=2, cell=flora.FERN, sway=.4)
        yond.lathe([(.026, -.02), (.024, .02), (0, .03)], tuple(q - UP * .015), "b_carrot", 7)
HM = here(-2.2, 24.6)
yond.lathe([(4.3, -1.6), (3.9, -.6), (3.4, .5), (2.6, 1.45), (1.4, 2.05), (0, 2.25)], tuple(HM), "b_turf", 30, caps=False, wobble=.10, colour="#a9c46c")
face_ = HM + Vector((.35, .72, -3.45))
yond.lathe([(1.12, -1.4), (1.12, 0), (1.06, .07), (.90, .07), (.88, 0), (.88, -.10)], tuple(face_), "limestone", 30, (-90, -8, 0), caps=False)
yond.lathe([(.90, -.09), (.86, -.07), (0, -.07)], tuple(face_), "b_book", 28, (-90, -8, 0), caps=False, colour="#3d7a86")
yond.ball(.06, tuple(face_ + Vector((.05, 0, .06))), "brass", seg=8)
for x, y in ((-1.75, .25), (1.95, .15)):
    q = face_ + Vector((x, y, .42))
    yond.lathe([(.42, -.9), (.42, 0), (.38, .05), (.30, .05), (.29, -.02)], tuple(q), "limestone", 20, (-90, -8 - 14 * x, 0), caps=False)
    yond.lathe([(.30, -.015), (0, -.015)], tuple(q), "bulb_warm", 18, (-90, -8 - 14 * x, 0), caps=False)
yond.lathe([(.26, 1.7), (.24, 2.75), (.32, 2.8), (.32, 2.9), (.17, 2.92), (.15, 3.25), (.12, 3.25), (.12, 3.0)], tuple(HM + Vector((1.1, 0, .3))), "b_cotta", 12, caps=False)
r.spot("bits", tuple(HM + Vector((1.1, 3.6, .3))), of="smoke", size=[.2, .4, .2], rate=2)
for i in range(6):
    t = (i + .5) / 6
    q = here(face_.x + (gx - face_.x) * t ** 1.2, face_.z - .5 - (face_.z - 20.2) * t)
    yond.rock(.34, tuple(q + UP * .02), "limestone", (1.2, .2, .9), detail=1, colour="#d9cfb6")
hare(yond, tuple(here(1.05, 12.0)), 200, 1.9, "b_fur")
hare(yond, tuple(here(-1.35, 13.6)), -75, 1.7, "b_fur")

# Six tiles that were left over from the hearth, too good to throw away.
fc, ft, fn = HALL.frame(0)
spare = r.part("spare_tiles", tuple(fc + fn * 1.70 + UP * 1.46), (0, yaw_of(ft), 1.2), touch=dict(sounds=["tink_1"], volume=.3))
spare.box((2 * TW + .012, 3 * TW + .012, .014), (0, 0, .009), "b_dark", bevel=0)
for i in range(6):
    glaze(spare, (i % 2 - .5) * TW, (i // 2 - 1) * TW, .015, (2, 0, 1, 3, 0, 2)[i])
fw, fh = TW + .006, 1.5 * TW + .006
spare.sweep([(0, .002), (.034, .002), (.034, .022), (.026, .032), (.008, .034), (0, .028)], [(-fw, -fh, 0), (fw, -fh, 0), (fw, fh, 0), (-fw, fh, 0)], "b_beam", up=(0, 0, 1), closed=True)

# -- the bare end of that wall: an apron, and a broom for the crumbs -------------------------------------------------------------------------------------------------
aq = Vector(dat(-1.19, 1.62, .0))
aw = GALLEY.frame(0)[0]
aq = aq - DT * (aq - aw).dot(DT)
apr = r.part("apron", tuple(aq), (0, dy_, 0), swing=dict(sounds=["cloth_0"], volume=.25, stiffness=26, damping=1.5, push=30, limit=18, stands=True), loose=True, turned=True, smooth_angle=60)
apr.tube([(0, .012, 0), (0, .012, .045)], .009, "b_beam", 8)
apr.ball(.015, (0, .012, .052), "b_beam", seg=8)
apr.curve([(-.085, -.20, .030), (-.05, -.06, .034), (0, .022, .040), (.05, -.06, .034), (.085, -.20, .030)], .005, "b_carrot", 6, 4)
hang2 = lambda u, v: ((2 * u - 1) * (.095 + (.150 * smooth((v - .22) / .16))) * (1 - .10 * v), -.19 - .70 * v + .015 * math.cos((2 * u - 1) * 3), .030 + .016 * math.sin(u * 15 + v * 2) * (.3 + v))
apr.sheet(lambda u, v: hang2(1 - u, v), 14, 9, "b_paper", thick=.003, colour="#e9dfc8")
apr.sheet(lambda u, v: (lambda q: (q[0], q[1], q[2] + .0085))(hang2(.27 + .46 * (1 - u), .47 + .24 * v)), 6, 3, "b_paper", thick=.003, colour="#d9672b")
broom = r.part("broom", dat(-1.36, 0, .27), (0, dy_, 0), grab=dict(name="Broom", mass=.8, sounds=["wood_1"], volume=.35), loose=True, turned=True, smooth_angle=60)
br_ = In(broom, (0, -.020, 0), (-10, 0, 5))
br_.tube([(0, .30, 0), (.006, .85, .003), (0, 1.36, 0)], [.0135, .0125, .0135], "b_oak", 9, _smooth=True)
br_.loft([oval((0, y, 0), (a, 0, 0), (0, 0, d), 16, .9) for y, a, d in ((.035, .150, .050), (.10, .135, .046), (.22, .085, .036), (.32, .030, .028), (.38, .017, .017))], "b_straw")
for y, a, d in ((.225, .0855, .0365), (.262, .062, .034), (.30, .040, .031)):
    br_.tube([(math.cos(t) * a, y, math.sin(t) * d) for t in (2 * math.pi * i / 16 for i in range(17))], .0042, "b_carrot", 5, _smooth=True)

# -- light and air ----------------------------------------------------------------------------------------------------------------
r.sky(76, "sky_hill", .8, (0, -5.3, 8), segments=32).rig["lm"] = .02
r.light((10, 13, 30), "#ffe2ae", 34, 70, bulb=1.6, look=130)
r.light((.1, 2.05, 4.6), "#ffe6c4", 2.2, 7, bulb=.4)
r.light((-.1, 1.9, 7.0), "#f2ecdc", 1.9, 5, bulb=.4)
r.light((5.75, 2.0, 4.0), "#fff0da", 1.3, 6, bulb=.35)
r.light((5.5, 2.0, 6.9), "#f4eede", 1.3, 6, bulb=.35)
r.air(ambient="#4a443a", fog=SKY, density=.0035, bounds=((2.6, 1.6, 4.35), (11.6, 4.4, 8.9)))
r.spot("probe", (.08, 1.45, 5.1), size=[5.4, 2.8, 7.4], centre=[0, -.05, 0])
r.spot("probe", (5.75, 1.45, 5.2), size=[4.6, 2.7, 6.6], centre=[0, -.1, 0])
r.spot("bits", (.1, 1.4, 5.6), of="motes", size=[4, 1.8, 5], rate=4)
r.spot("bits", (5.7, 1.4, 5.4), of="motes", size=[3, 1.8, 4.5], rate=3)
r.spot("bunny", (4.55, .01, 6.55), (0, 130, 0))
r.spawn((.05, 0, 2.6), 0)


# kit looks from places over a floor to see what needs an inside. Up between the ceiling and the hill is not one of them, though
# the top of the chimney breast is a floor of a kind, so for as long as that takes there is a lid on it.
look_round = r._line


def with_a_lid():
    lid = r.part("lid")
    take(lid, [(-6, 2.58, -1), (12, 2.58, -1), (12, 2.58, 8.9), (-6, 2.58, 8.9)], [(0, 1, 2, 3)], "lime", [(0, 0)] * 4, lambda q: -UP)
    look_round()
    r.parts.remove(lid)


r._line = with_a_lid
r.save()
