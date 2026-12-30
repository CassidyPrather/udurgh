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
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from usagi import bunny

r = Room("Burrow", seed=108, finest=.020, tidy=True)


def plainly():
    """There are two rooms full of small things here. Nobody counts the sides of a knob, so it is not given many."""
    P, lathe, tube, ball, box = kit.Part, kit.Part.lathe, kit.Part.tube, kit.Part.ball, kit.Part.box
    # But as large as a face, or held up to one, it is looked at.
    fine = dict(clock=1.6, teapot=1.4, kettle=1.4, pie_dish=1.7, window_frame=1.5, stockpot=1.4, fire_stand=1.3, poker=1.3, mantel_things=1.4, round_table=1.3)
    few = lambda p, rad, seg, steps: min(seg or 99, round(next(n for top, n in steps if rad < top) * fine.get(p.name, 1)))
    big = lambda scale: scale if isinstance(scale, (int, float)) else max(scale)

    def exactly(ours, theirs, where=3):
        """sides=: just so many, for what is held a hand's breadth from somebody's face."""
        def go(self, *a, sides=0, **k):
            if not sides:
                return ours(self, *a, **k)
            was, self.finest = self.finest, 0
            if len(a) > where:
                a = (*a[:where], sides, *a[where + 1:])
            else:
                k["seg"] = sides
            theirs(self, *a, **k)
            self.finest = was
            return self
        return go

    def lathe_(self, profile, at=(0, 0, 0), mat="ivory", seg=None, rot=(0, 0, 0), caps=True, scale=1, **k):
        seg = few(self, max(q[0] for q in profile) * big(scale), seg, ((.012, 7), (.020, 8), (.036, 14), (.06, 18), (.10, 22), (.17, 28), (.30, 40), (99, 56)))
        return lathe(self, profile, at, mat, seg, rot, caps, scale, **k)

    def tube_(self, points, r, mat="ivory", seg=None, caps=True, ends="flat", _smooth=False, **k):
        rad = r if isinstance(r, (int, float)) else max(r)
        return tube(self, points, r, mat, few(self, rad, seg, ((.0045, 5), (.0095, 6), (.014, 7), (.024, 9), (.045, 11), (99, 16))), caps, ends if rad > .008 else "flat", _smooth, **k)

    def ball_(self, r, at=(0, 0, 0), mat="ivory", scale=(1, 1, 1), seg=None, *a, **k):
        return ball(self, r, at, mat, scale, few(self, r * big(scale), seg, ((.008, 3), (.03, 8), (.05, 10), (99, 40))), *a, **k)

    def box_(self, size, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=.01, *a, **k):
        return box(self, size, at, mat, rot, bevel if bevel > .003 and min(size) > .007 else 0, *a, **k)
    P.lathe, P.tube, P.ball, P.box = exactly(lathe_, lathe), exactly(tube_, tube), exactly(ball_, ball, 4), box_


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


def beside(q, ring):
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
        if inside(q, list(border)) and beside(q, list(border)) > clear * .5 and not any(inside(q, list(h)) or beside(q, list(h)) < clear for h in holes):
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


def skin(p, hull, mat, box=(0, 0, 1, 1), holes=(), off=0, cell=.2, turn=False, but=None, **k):
    """A piece of a hull from (s, v) to (s, v), with holes, which are rings of (s, v). off: how far in front of it.
    but: another part, and which of the faces go into that one instead, by where their middles are."""
    L, W = hull.long, hull.round
    s0, v0, s1, v1 = box
    nu, nv = max(1, math.ceil((s1 - s0) * L / cell)), max(1, math.ceil((v1 - v0) * W / cell))
    S, V = [(s0 + (s1 - s0) * i / nu) * L for i in range(nu + 1)], [(v0 + (v1 - v0) * i / nv) * W for i in range(nv + 1)]
    border = [(q, V[0]) for q in S[:-1]] + [(S[-1], q) for q in V[:-1]] + [(q, V[-1]) for q in S[:0:-1]] + [(S[0], q) for q in V[:0:-1]]
    vs, fs = cut(border, [[(a * L, c * W) for a, c in h] for h in holes], [(a, c) for a in S[1:-1] for c in V[1:-1]], cell * .45)
    sv = [(q.x / L, q.y / W) for q in vs]
    pts = [hull.at(a, c, off) for a, c in sv]
    other = lambda q: but is not None and but[1](sum((pts[i] for i in q), Vector()) / len(q))
    for part_, mine in ((p, [q for q in fs if not other(q)]), (but and but[0], [q for q in fs if other(q)])):
        if mine:
            take(part_, pts, mine, mat, [(q.y, q.x) if turn else (q.x, q.y) for q in vs], lambda m: hull.frame(hull.back(m)[0])[0] + UP * .9 - m, [hull.normal(a, c) for a, c in sv], **k)


def flat(p, hull, s, mat, facing, holes=(), into=0, **k):
    """The end of a hull: an upright wall across it at s. holes: rings of (to the right, up). facing: 1 looks along it."""
    c, t, n = hull.frame(s)
    c = c + t * into
    border = []
    for i in range(65):
        q = hull.raw(s, i / 64)
        border.append(((q - hull.frame(s)[0]).dot(n) * 1.01, q.y * 1.01))  # a little into the hill: the skin has other corners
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


def keyhole(rad, up, foot, n=56, low=-.06):
    """A round opening with its foot squared off enough to walk through: from the floor on one side, over, to the other."""
    a = math.acos(foot / rad)
    y = up - math.sqrt(rad * rad - foot * foot)
    arc = [(math.cos(q) * rad, up + math.sin(q) * rad) for q in (-a + (math.pi + 2 * a) * i / n for i in range(n + 1))]
    side = [(foot, low + (y - low) * i / 3) for i in range(3)]
    return side + arc + [(-x, q) for x, q in side[::-1]]


RIM = 64  # how many sides the round window has


def circle(rad, up, n=RIM, x=0):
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
# Its foot is well up the wall and its mattress is not: whoever is in it is in it.
BED_L, BED_UP, BED_T, BED_DEEP = 1.0, 1.185, .645, HALL.wide(.81) + 1.80
bed_ring = [(math.copysign(abs(math.cos(a)) ** .55, math.cos(a)) * BED_L, BED_UP + math.copysign(abs(math.sin(a)) ** .55, math.sin(a)) * BED_T) for a in (2 * math.pi * i / 56 for i in range(56))]
bed_a = [HALL.hit(BED[0] + bed_side * l + UP * y, bed_way) for l, y in bed_ring]
# The wall does not stand quite square to it. How far out the inside of the rim is, for every place along the bed.
far_at = lambda l: (HALL.hit(BED[0] + bed_side * l + UP * .3, bed_way) - BED[0]).dot(bed_way)
LIP_K = (far_at(1.05) - far_at(-1.05)) / 2.1
LIP_0 = max(far_at(l) - LIP_K * l for l in (-1.05, -.5, 0, .5, 1.05)) + .065
lip_at = lambda l: LIP_0 + LIP_K * l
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
# What is round the bed and under it stops nobody: the wall below, the panelling, a stub of rib, the hoop.
bed_front = r.part("bed_front")
by_bed = lambda q: q.y < .95 and (q - BED[0]).dot(bed_way) > 0 and abs((q - BED[0]).dot(bed_side)) < BED_L + .02
skin(shell_, HALL, "lime", holes=[arch_hole_a, bed_hole, dig_hole], cell=.21, but=(bed_front, by_bed))
c0, t0, n0 = HALL.frame(0)
flat(shell_, HALL, 0, "lime", 1, [mouth_key])
flat(shell_, HALL, 1, "lime", -1, [circle(W_IN, W_UP)])
kitchen = r.part("kitchen", solid=True)
skin(kitchen, GALLEY, "lime_white", holes=[arch_hole_b], cell=.21)
flat(kitchen, GALLEY, 0, "lime_white", 1)
flat(kitchen, GALLEY, 1, "lime_white", -1, [circle(P_IN, P_UP, 36)])
# The mouth is as it was dug, up as far as anybody could reach with a brush.
mouth = r.part("mouth", solid=True)  # thin: what hangs on it was taken for being behind it, and not drawn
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
ring_at = lambda c, n, t, rad, up, deep, k=RIM: [c + n * x + UP * y + t * deep for x, y in circle(rad, up, k)]
tunnel(ways, [ring_at(WC, WN, WT, W_IN, W_UP, 0), ring_at(WC, WN, WT, W_IN - .05, W_UP, .16), ring_at(WC, WN, WT, W_OUT, W_UP, W_DEEP)], "lime", lambda q: WC + UP * W_UP + WT * .2, closed=True)
tunnel(ways, [ring_at(PC, PN, PT, P_IN, P_UP, 0, 36), ring_at(PC, PN, PT, P_OUT, P_UP, P_DEEP, 36)], "lime_white", lambda q: PC + UP * P_UP + PT * .2, closed=True)
# Outside the glass it is earth again.
outer = r.part("window_earth", loose=True)
rough = lambda ring, k, c: [q + (q - c).normalized() * k * noise.noise(q * 5) for q in ring]
wm, pm = WC + UP * W_UP, PC + UP * P_UP
tunnel(outer, [ring_at(WC, WN, WT, W_OUT + .02, W_UP, W_DEEP), rough(ring_at(WC, WN, WT, W_OUT + .05, W_UP, W_DEEP + .14), .05, wm), rough(ring_at(WC, WN, WT, W_OUT + .13, W_UP, W_DEEP + .27), .09, wm)], "b_earth", lambda q: wm + WT * .5, closed=True)
tunnel(outer, [ring_at(PC, PN, PT, P_OUT + .015, P_UP, P_DEEP, 36), rough(ring_at(PC, PN, PT, P_OUT + .04, P_UP, P_DEEP + .10, 36), .04, pm), rough(ring_at(PC, PN, PT, P_OUT + .10, P_UP, P_DEEP + .2, 36), .07, pm)], "b_earth", lambda q: pm + PT * .5, closed=True)
# The bed's own hole in the hill: boards all round, and as soon as it is past the wall it goes down.
nest = r.part("bed_nest")
BELLY, NEST_Y = 1.05, .045
rim_ = [BED[0] + bed_side * l + UP * y + bed_way * lip_at(l) for l, y in bed_ring]
bag_l = lambda a: math.copysign(abs(math.cos(a)) ** (.55 if math.sin(a) > 0 else .30), math.cos(a)) * BELLY * BED_L
bag = lambda deep: [BED[0] + bed_side * bag_l(a) + bed_way * (deep or lip_at(bag_l(a)) + .035)
                    + UP * (BED_UP + (abs(math.sin(a)) ** .55 * (BED_T + .03) if math.sin(a) > 0 else -abs(math.sin(a)) ** .30 * (BED_UP - NEST_Y))) for a in (2 * math.pi * i / 56 for i in range(56))]
nest_mid = lambda q: BED[0] + UP * BED_UP + bed_way * (q - BED[0]).dot(bed_way)
tunnel(nest, [bed_a, rim_], "b_oak", nest_mid, closed=True)
tunnel(nest, [rim_, bag(0)], "b_beam", lambda q: BED[0] + UP * .9 + bed_way * (LIP_0 + BED_DEEP) / 2, closed=True)
tunnel(nest, [bag(0), bag(BED_DEEP)], "b_oak", nest_mid, closed=True)
back = bag(BED_DEEP)
take(nest, back, [tuple(range(len(back)))], "b_oak", [(q.y, (q - BED[0]).dot(bed_side)) for q in back], lambda q: -bed_way)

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
        if any(inside(q, h) or beside(q, h) < wide for h in rings):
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
def up_to_it(s, n, wide=.012):
    """The runs of a rib, each right up to what it stops at, under the hoop round that."""
    return [[*q[:-1:10], q[-1]] for q in runs(HALL, [(s, v) for v in span(0, 1, n * 10)], wide)]


for s in RIBS:
    for piece in up_to_it(s, 30):
        if not by_bed(HALL.at(*piece[0], 0)) or piece[-1][1] > .3:  # none stands under the bed holding up nothing
            on(ribs, HALL, piece, -.055, .055, .085, "b_beam", 0, bevel=.012)
for s in (.26, .37, .48):  # over the arch they come down on its hoop, which carries them
    for piece in up_to_it(s, 34, .035):
        if piece[0][1] < .5 < piece[-1][1]:
            on(ribs, HALL, piece, -.055, .055, .085, "b_beam", 0, bevel=.012)
for piece in up_to_it(.80, 34):
    if piece[-1][1] > .2:
        on(ribs, HALL, piece, -.055, .055, .085, "b_beam", 0, bevel=.012)
on(ribs, HALL, [(s, .5) for s in span(0, 1, 16)], -.075, .075, .058, "b_beam", bevel=.012)
galley_ribs = r.part("kitchen_ribs", solid=True)
for s in (.02, .20, .40, .60, .80, .98):
    on(galley_ribs, GALLEY, [(s, v) for v in span(0, 1, 32)], -.045, .045, .07, "b_oak", bevel=.01)
on(galley_ribs, GALLEY, [(s, .5) for s in span(0, 1, 16)], -.065, .065, .048, "b_oak", bevel=.01)

# Panelling to the height of a chair's back: a field, stiles, a rail and a capping to put a cup on.
under_bed = r.part("bed_panels", lm=0)
panel = r.part("panelling", solid=True, lm=0)  # Bent to the wall in little pieces, which come out of a lightmap each in a light of its own.
hl, hr = [HALL.up_to(.92, right=k) for k in (False, True)]
for v0, v1 in ((0, hl), (hr, 1)):
    skin(panel, HALL, "b_oak", (0, v0, 1, v1), HOLES[id(HALL)], off=.008, cell=.24, but=(under_bed, by_bed))
for right in (False, True):
    up = lambda y: HALL.up_to(y, right=right)
    for y, w, t in ((.075, .075, .030), (.845, .045, .029), (.905, .022, .046)):
        on(panel, HALL, [(s, up(y)) for s in span(0, 1, 32)], -w, w, t, "b_oak", wide=.0)
    n = 15
    for i in range(1, n):
        if by_bed(HALL.at(i / n, up(.3))) or min(abs(i / n - q) for q in RIBS) > .02:
            on(under_bed if by_bed(HALL.at(i / n, up(.3))) else panel, HALL, [(i / n, up(y)) for y in span(.10, .84, 5)], -.035, .035, .026, "b_oak", wide=.03)


def field(p, up, s0, s1, y0, y1, lo=.0115, hi=.0215, ins=.036):
    """The middle of a panel, planed down to its edges where it goes into the frame, and bent to the wall with the rest."""
    L = HALL.long
    S, Y = [s0, s0 + ins / L, (s0 + s1) / 2, s1 - ins / L, s1], [y0, y0 + ins, y0 + ins + (y1 - y0 - 2 * ins) * .5, y1 - ins, y1]
    at = lambda i, j: i * 5 + j
    pts = [HALL.at(s, up(y), hi if 0 < i < 4 and 0 < j < 4 else lo) for i, s in enumerate(S) for j, y in enumerate(Y)]
    uvs = [(s * L, y) for s in S for y in Y]
    look = lambda m: HALL.frame(HALL.back(m)[0])[0] + UP * .9 - m
    take(p, pts, [(at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)) for i in (1, 2) for j in (1, 2)], "b_oak", uvs, look, soft_to=20)
    for edge_ in (lambda k, d: at(k, d), lambda k, d: at(k, 4 - d), lambda k, d: at(d, k), lambda k, d: at(4 - d, k)):
        q = lambda k, d: edge_(k, d)
        take(p, pts, [(q(0, 0), q(1, 0), q(1, 1)), (q(1, 0), q(2, 0), q(2, 1), q(1, 1)), (q(2, 0), q(3, 0), q(3, 1), q(2, 1)), (q(3, 0), q(4, 0), q(3, 1))], "b_oak", uvs, look, soft_to=10)


n = 15
posts = sorted([(i / n, .055 if i == 12 else .035) for i in range(1, n) if min(abs(i / n - q) for q in RIBS) > .02] + [(q, .055) for q in RIBS])
for right, hid in ((False, (.17, .53)), (True, (.575, .815))):  # not behind the fireplace and the clock, nor the books
    up = lambda y: HALL.up_to(y, right=right)
    gaps_ = [[(a * HALL.long, b * HALL.round) for a, b in h] for h in HOLES[id(HALL)]]
    for (a, wa), (b, wb) in zip(posts, posts[1:]):
        if hid[0] < (a + b) / 2 < hid[1]:
            continue
        a, b = a + (wa + .013) / HALL.long, b - (wb + .013) / HALL.long
        for top in (.787, .400):  # under the bed there is less of it
            free, best = [], []
            for s in span(a, b, 30):
                q = [(s * HALL.long, up(y) * HALL.round) for y in span(.163, top, 6)]
                free = [] if any(inside(c, h) or beside(c, h) < .125 for c in q for h in gaps_) else [*free, s]
                best = max(best, free, key=len)
            if len(best) > 1 and (best[-1] - best[0]) * HALL.long > .15:
                field(under_bed if by_bed(HALL.at((best[0] + best[-1]) / 2, up(.3))) else panel, up, best[0], best[-1], .163, top)
                break

# Round every way through, a ring of bent oak.
rings = r.part("rings", solid=True)
lath(rings, arch_a, [HALL.normal(*HALL.back(q)[:2]) for q in arch_a], -.02, .115, .105, "b_beam", away=arch_from + arch_way * HALL.wide(.37) + UP * 1.18, bevel=.014, sink=.03, back=True)
lath(rings, arch_b, [GALLEY.normal(*GALLEY.back(q)[:2]) for q in arch_b], -.02, .10, .09, "b_oak", away=arch_from + arch_way * 3.5 + UP * 1.18, bevel=.014, sink=.03, back=True)
lath(rings, m_in, [t0] * len(m_in), -.02, .12, .06, "b_beam", away=c0 + UP * 1.2, bevel=.014, sink=.03, back=True)
lath(bed_front, bed_a, [HALL.normal(*HALL.back(q)[:2]) for q in bed_a], -.02, .09, .10, "b_beam", closed=True, away=BED[0] + bed_way * HALL.wide(.8) + UP * BED_UP, bevel=.014, sink=.03, back=True)
lath(rings, ring_at(WC, WN, WT, W_IN, W_UP, 0), [-WT] * RIM, -.02, .10, .055, "b_beam", closed=True, away=wm, bevel=.014, sink=.02)
lath(rings, ring_at(PC, PN, PT, P_IN, P_UP, 0, 36), [-PT] * 36, -.015, .06, .04, "b_oak", closed=True, away=pm, bevel=.01, sink=.02)



def butterflies(p, ring, outs, t, mid, which, wide=.112, high=.050):
    """The hoops are bent out of lengths, and this is what holds one to the next. mid: how far out from the ring."""
    n, c = len(ring), sum((Vector(q) for q in ring), Vector()) / len(ring)
    for f_ in which:
        i = round(f_ * n) % n
        q, o = Vector(ring[i]), Vector(outs[i]).normalized()
        d = (Vector(ring[(i + 1) % n]) - Vector(ring[i - 1])).normalized()
        o = (o - d * o.dot(d)).normalized()
        e_ = o.cross(d)
        e_ = e_ if e_.dot(q - c) > 0 else -e_
        shape = [(-.5, -.5), (0, -.17), (.5, -.5), (.5, .5), (0, .17), (-.5, .5)]
        pts = [q + e_ * mid + d * x * wide + e_ * y * high + o * (t + h) for h in (.0032, -.006) for x, y in shape]
        flat_ = [(y * high, x * wide) for x, y in shape] * 2
        take(p, pts, [(0, 1, 4, 5), (1, 2, 3, 4)], "b_dark", flat_, lambda m, o=o: o)
        take(p, pts, [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)], "b_dark", flat_, lambda m, a=q + e_ * mid, o=o: (m - a) - o * (m - a).dot(o))


butterflies(rings, ring_at(WC, WN, WT, W_IN, W_UP, 0), [-WT] * RIM, .055, .040, [(k + .5) / 6 for k in range(6)])
butterflies(rings, arch_a, [HALL.normal(*HALL.back(q)[:2]) for q in arch_a], .108, .047, (.22, .36, .50, .64, .78))
butterflies(bed_front, bed_a, [HALL.normal(*HALL.back(q)[:2]) for q in bed_a], .10, .035, (.25, .5 + .25, .02, .5))

# The window itself: an oak hoop, a brass one in it, and bars that were bent and not cut.
yw, yp = yaw_of(WT), yaw_of(PT)
frame = r.part("window_frame")
g = wm + WT * (W_DEEP - .03)
hoop = lambda p, prof, at, mat, seg, yaw: p.lathe([*prof, prof[0]][::-1], tuple(at), mat, seg, (90, yaw, 0), caps=False)
hoop(frame, [(W_OUT - .075, -.03), (W_OUT - .075, .03), (W_OUT - .06, .045), (W_OUT + .02, .045), (W_OUT + .02, -.045), (W_OUT - .06, -.045)], g, "b_beam", 80, yw)
hoop(frame, [(W_OUT - .088, -.012), (W_OUT - .088, .012), (W_OUT - .070, .016), (W_OUT - .070, -.016)], g, "brass", 80, yw)
W_R = W_OUT - .08
def bent(line, n=22):
    """The one curve that a lath takes when it is held at all of these."""
    k = int(abs(line[0][1] - line[-1][1]) > abs(line[0][0] - line[-1][0]))  # which way it runs
    def at(t):
        return sum(q[1 - k] * math.prod((t - o[k]) / (q[k] - o[k]) for o in line if o is not q) for q in line)
    return [(at(t), t) if k else (t, at(t)) for t in span(line[0][k], line[-1][k], n)]


def bars(p, c, n, t, rad, mat, lines, w=.012, deep=.017):
    """Laths on edge, chamfered to the room, each let over the next, with a turned button where they cross."""
    put = lambda x, y: c + (n * x + UP * y) * rad * .985
    laths = [bent(q) for q in lines]
    for i, q in enumerate(laths):
        under = .0035 * (i == len(laths) - 1)
        lath(p, [put(x, y) for x, y in q], [-t] * len(q), -w, w, deep - under, mat, bevel=w * .55, sink=deep - under * 1.5, caps=False, back=True)
    for q in laths[:-1]:
        x, y = min(((x, y) for x, y in q), key=lambda e: min(math.dist(e, o) for o in laths[-1]))
        for _ in range(8):  # exactly where the one is on the other
            y = float(np.interp(x, [o[0] for o in laths[-1]], [o[1] for o in laths[-1]]))
            x = float(np.interp(y, [o[1] for o in q], [o[0] for o in q]))
        p.lathe([(w * 1.75, -.002), (w * 1.75, .004), (w * 1.45, .0075), (w * .7, .0085), (w * .55, .0115), (0, .013)], tuple(put(x, y) - t * deep), mat, 18, (90, yaw_of(-t), 0), caps=False)
# Two long curves like a pair of ears, and a sill between them.
BARS = [[(-.44, -.90), (-.26, -.30), (-.17, .30), (-.36, .94)], [(.44, -.90), (.26, -.30), (.17, .30), (.36, .94)], [(-1.0, .02), (0, -.125), (1.0, .02)]]
bars(frame, g, WN, WT, W_R, "b_beam", BARS, .0135)
g2 = pm + PT * (P_DEEP - .03)
hoop(frame, [(P_OUT - .045, -.022), (P_OUT - .045, .022), (P_OUT - .035, .032), (P_OUT + .015, .032), (P_OUT + .015, -.032), (P_OUT - .035, -.032)], g2, "b_oak", 44, yp)
bars(frame, g2, PN, PT, P_OUT - .04, "b_oak", [[(0, -1), (.02, 0), (0, 1)], [(-1, 0), (0, .02), (1, 0)]], .0085, .012)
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


heads = random.Random(31)
LOOK_FROM = Vector((1.5, 1.5, 8))


def heap(at, rad, light, dark, tip, fine=2, sprays=10, squash=.84):
    """A mass of leaves, the side of it that somebody indoors can see: lumpy, lit on its top and dark beneath, with a few sprays
    standing off it. light: 0 for the inside of a tree to 1 for the top of one."""
    at, b = Vector(at), bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=fine, radius=1)
    near = (LOOK_FROM - at).normalized()
    tone = lambda k: horizon.blend(dark, tip, k)
    lit = lambda d, q: light - .10 + .50 * d.y + .10 * d.x + .55 * noise.noise(q * (1.5 / rad)) + .45 * noise.noise(q * (4.7 / rad))
    skin_ = lambda d: at + Vector((d.x, d.y * squash, d.z)) * rad * (1 + .30 * noise.noise(d * 1.9 + at))
    keep = [g for g in b.faces if g.calc_center_median().normalized().dot(near) > -.12]
    names = {v: i for i, v in enumerate(dict.fromkeys(v for g in keep for v in g.verts))}
    pts = [skin_(v.co.normalized()) for v in names]
    far.add(pts, [tone(lit(v.co.normalized(), q)) for v, q in zip(names, pts)], [tuple(names[v] for v in g.verts) for g in keep])
    b.free()
    for _ in range(sprays):
        d = Vector((heads.gauss(0, 1), heads.gauss(.1, 1), heads.gauss(0, 1))).normalized()
        if d.dot(near) < -.2:
            d = -d
        q = skin_(d)
        k = lit(d, q) + heads.uniform(.02, .30)
        for _ in range(1):
            way = (d + Vector((heads.uniform(-.5, .5), heads.uniform(-.7, .15), heads.uniform(-.5, .5)))).normalized()
            side = way.cross(near).normalized() * rad * heads.uniform(.075, .115)
            long_ = way * rad * heads.uniform(.32, .50)
            root_ = q - way * rad * .08 + near * rad * .02
            far.add([root_, root_ + long_ * .40 + side, root_ + long_, root_ + long_ * .40 - side], [tone(k - .18), tone(k + .06), tone(k + .02), tone(k - .06)], [(0, 1, 2, 3)])


def downs(away, lean, foot, top, mist, fields, hedge):
    """A line of hills, cut into fields, with a hedge between one field and the next and trees in the hedges."""
    at = lambda a, k: Vector((math.sin(math.radians(a)) * (away + lean * k), foot + (top(a) - foot) * k ** .8, 8 + math.cos(math.radians(a)) * (away + lean * k)))
    ks = (0, .35, .7, 1)
    pick = [trees.choice(FIELDS) for _ in range(99)]
    dark = lambda f: horizon.blend("#47683a", SKY, mist * f)
    side_ = lambda m, k: max(-88, min(88, (m - 1.6 * k) * 176 / fields - 90))  # where one field ends and the next begins
    for m in range(fields + 2):
        turn = lambda k: [side_(m, k) + (side_(m + 1, k) - side_(m, k)) * i / 4 for i in range(5)]
        if side_(m + 1, 0) - side_(m, 1) < 1:
            continue
        for j in range(3):  # every row is a field of its own
            c = horizon.blend(pick[m * 3 + j], SKY, mist * (1.25 - .35 * ks[j]))
            far.strip([[at(a, k) for a in turn(k)] for k in ks[j:j + 2]], [[c] * 5, [horizon.blend(c, "#fff6c8", .10)] * 5])
            if j and m % 4 != j:
                line = [at(a, ks[j]) for a in turn(ks[j])]
                up_ = [UP * hedge * heads.uniform(.42, .70) for _ in line]
                far.strip([[q - UP * .1 for q in line], [q + u for q, u in zip(line, up_)]], [[dark(1)] * 5, [horizon.blend(dark(1), "#d2d684", .22)] * 5])
        if -86 < side_(m, .5) < 86:
            line = [side_(m, k) for k in (0, .25, .5, .75, 1)]
            half_w = math.degrees(hedge * .34 / away)
            far.strip([[at(a + e * half_w, k) + UP * h for a, k in zip(line, (0, .25, .5, .75, 1))] for e, h in ((-1, .02), (0, hedge * .5), (1, .02))], [[dark(1)] * 5, [horizon.blend(dark(1), "#d2d684", .25)] * 5, [dark(1)] * 5])
    a = -84
    while a < 86:
        k0 = trees.choice((.35, .7, 1))
        for i in range(trees.randint(1, 3)):
            b = a + i * hedge / away * 40
            q, w = at(b, k0), hedge * trees.uniform(.6, 1.1) * (1.9 if trees.random() < .2 else 1)
            heap((q.x, q.y + w * .45, q.z), w * .72, .42, dark(1), horizon.blend(dark(1), "#d2d684", .50), 1, 3)
        a += trees.uniform(12, 25)


downs(52, 26, -20, lambda a: -5.2 + wave(a, (1.6, 3, 20), (.8, 7, 80)), .10, 9, 1.1)
downs(84, 34, -12, lambda a: 1.6 + wave(a, (2.4, 2.3, 120), (1.0, 6, 10)), .26, 13, 1.5)
downs(130, 40, -10, lambda a: 9.0 + wave(a, (3.8, 2.0, 200), (1.6, 5, 40)), .46, 15, 2.0)
far.ridge((0, 0, 8), 205, lambda a: 28 + wave(a, (7.5, 2.4, 300), (2.8, 6.5, 100), (1.1, 14, 30)), -8, "#6f93ae", n=64, start=-88, sweep=176, rows=(0, .5, 1), mist=(1, .82, .70), lean=30)
# Three trees near enough to have a trunk; the trunks are with the grass.
TREES = ((-4.6, 17.0, 2.1, 1.7), (8.8, 21.5, 2.6, 2.0), (-10.5, 25, 2.6, 2.2))
for x, z, tall, k in TREES:
    mid = Vector((x + .25, hill(x, z) + tall + k * .60, z))
    heap(mid, k * .95, .02, "#35592a", "#b4c964", 1, 0)
    for i in range(12):  # a spreading crown: heaps of leaves round its boughs, the highest in most of the light
        h = .98 - 1.38 * (i + .5) / 12
        q = 1.18 * (math.sqrt(1 - (h / 1.12) ** 2) if h > 0 else 1 + .45 * h)
        heap(mid + Vector((math.cos(i * 2.4) * q, h * .92, math.sin(i * 2.4) * q)) * k, k * (.62 - .10 * abs(h)) * heads.uniform(.86, 1.12), .30 + .34 * h, "#2f5226", "#bccf68", 2, 30 if z < 24 else 18)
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
r.mat("b_book", (2.4, 2.4, 2.4), tex="cloth", tile=.4, gloss=.2)  # The cloth is a mid grey, and the books have colours of their own.
r.mat("b_wool", "#ffffff", tex="carpet", tile=.5, gloss=.04, wrap=.7)
r.mat("b_carrot", "#d9672b", tex="cloth", tile=.5, gloss=.1, wrap=.7)
r.mat("b_moss", "#4c6a4e", tex="cloth", tile=.5, gloss=.1, wrap=.7)
r.mat("b_china", "#ffffff", gloss=.72)
r.mat("b_ember", "#3a1a10", glow="#ff5a18", power=.8, gloss=.1)
r.mat("b_shade", "#e8762c", glow="#ff7a26", power=.85, gloss=.5)
r.mat("b_straw", "#e3bd78", tex="cloth", tile=.11, gloss=.14)
r.mat("b_hide", "#8a5532", tex="cloth", tile=1.2, gloss=.4)


class In:
    """A part's own shapes, measured from somewhere else on it."""
    ROT = dict(lathe=4, box=3, ball=5, prism=4, plate=4)  # where each of them takes its rot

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
            if len(a) > self.ROT.get(shape, 9):
                rot = a.pop(self.ROT[shape])
            at = a[n] if len(a) > n else k.pop("at", (0, 0, 0))
            m = self.m @ place(at, rot)
            return make(*a[:n], tuple(m.translation), *a[n + 1:], rot=euler(m), **k)
        return go


# Skins, labels, plaited straw and soup, on one sheet: Burrow/pantry.py draws it. Where each is, in pixels from the top left.
CELLS = dict(carrots=(0, 0, 1024, 384), peas=(1024, 0, 1024, 384), tomatoes=(0, 384, 1024, 384), corn=(1024, 384, 1024, 384),
             turnip=(0, 768, 768, 512), onion=(768, 768, 768, 512), garlic=(1536, 768, 512, 512), braid=(0, 1280, 2048, 128),
             soup=(0, 1408, 640, 640), broth=(640, 1408, 640, 640), bristle=(1280, 1408, 384, 640), shell=(1664, 1408, 384, 320), plain=(1664, 1728, 384, 160), gills=(1664, 1888, 384, 160))
r.mat("b_pantry", "#ffffff", tex="burrow_pantry_x", gloss=.32, relief=False)


def cell(name, u, v, pad=5):
    """A point of one of them, u across and v up. The plait goes on for ever sideways."""
    x, y, w, h = CELLS[name]
    side = u if w == 2048 else (x + pad + u * (w - 2 * pad)) / 2048
    return side, 1 - (y + h - pad - v * (h - 2 * pad)) / 2048


def spun(p, rows, n, skin, at=(0, 0, 0), rot=(0, 0, 0), shape=None, turns=1, mat="b_pantry", soft=80, **k):
    """Something that grew or was thrown round: rows of (radius, height) from the bottom up, in a skin off the sheet that goes once round
    it. shape(angle, row, radius, height) says where a point is, if not simply there."""
    part, m = (p.part, p.m) if isinstance(p, In) else (p, Matrix())
    shape = shape or (lambda a, j, x, y: (math.cos(a) * x, y, math.sin(a) * x))
    b = bmesh.new()
    layer, run = b.loops.layers.uv.new("UVMap"), [0]
    for a, c in zip(rows, rows[1:]):
        run.append(run[-1] + math.dist(a, c))
    rings = [[b.verts.new(shape(2 * math.pi * i / n, j, x, y)) for i in range(n if x > 1e-5 else 1)] for j, (x, y) in enumerate(rows)]
    for j, (lo, hi) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            e = (i + 1) % n
            vs, at_ = ([lo[0], hi[i], hi[e]], ((i + .5, j), (i, j + 1), (i + 1, j + 1))) if len(lo) == 1 else ([lo[i], hi[0], lo[e]], ((i, j), (i + .5, j + 1), (i + 1, j))) if len(hi) == 1 else (
                [lo[i], hi[i], hi[e], lo[e]], ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)))
            for l, (u, w) in zip(b.faces.new(vs).loops, at_):
                u = u / n * turns
                l[layer].uv = cell(skin, u if turns == 1 or skin == "braid" else 1 - abs(u % 2 - 1), run[w] / run[-1])  # more than once round it goes there and back
    return part._take(b, mat, m @ place(at, rot), uv="keep", soft_to=soft, **k)


def pieced(p, faces, mat, look, soft=75, **k):
    """Faces that each bring their own piece of the sheet: (points, their places on it). Turned to look(middle)."""
    b, seen = bmesh.new(), {}
    layer = b.loops.layers.uv.new("UVMap")
    for pts, uvs in faces:
        pts = [Vector(q) for q in pts]
        n, mid = (pts[1] - pts[0]).cross(pts[2] - pts[0]), sum(pts, Vector()) / len(pts)
        if n.dot(look(mid)) < 0:
            pts, uvs = pts[::-1], list(uvs)[::-1]
        vs = []
        for q in pts:
            key = tuple(round(c, 5) for c in q)
            seen[key] = seen.get(key) or b.verts.new(q)
            vs.append(seen[key])
        if len(set(vs)) == len(vs):
            try:
                g = b.faces.new(vs)
            except ValueError:
                continue
            for l, c in zip(g.loops, uvs):
                l[layer].uv = c
    return p._take(b, mat, Matrix(), uv="keep", soft_to=soft, **k)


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


def rosette(p, rows, n, mat, colour=None, at=(0, 0, 0), out=lambda a, x: 1, wave=lambda a, x: 0, soft=75, lid=False):
    """Something round that is not quite: rows of (radius, height) from its underside up to its middle. out(angle, radius) pushes it in
    and out, wave lifts it: all rows alike, so that it never folds over itself. It is closed underneath if the first row is on the ground.
    lid: it hangs down round something, so all of it faces up or out."""
    part, m = (p.part, p.m) if isinstance(p, In) else (p, Matrix())
    m = m @ Matrix.Translation(at)
    pts, fs, uvs, rings, mid = [], [], [], [], rows[0][1] - .004 if lid else (rows[0][1] + max(y for _, y in rows)) / 2
    along = [sum(math.dist(p_, q) for p_, q in zip(rows[k:], rows[k + 1:])) for k in range(len(rows))]
    for k, (x, y) in enumerate(rows):
        rings.append(range(len(pts), len(pts) + (n if x else 1)))
        for a in (2 * math.pi * i / n for i in rings[-1]):
            w = x * out(a, x)
            pts.append(Vector((math.cos(a) * w, y + (wave(a, x) if k or lid else 0), math.sin(a) * w)))
            uvs.append((math.cos(a) * along[k], math.sin(a) * along[k]))
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            fs.append((lo[i], lo[j], hi[j], hi[i]) if len(hi) > 1 else (lo[i], lo[j], hi[0]))
    if rows[0][0] and rows[0][1] <= .0005:
        fs.append(tuple(rings[0]))
    back, turn_ = m.inverted(), m.to_3x3()
    look = lambda q: turn_ @ (lambda c: Vector((c.x, (c.y - mid) * (5 if lid else 25), c.z)))(back @ Vector(q))
    return take(part, [tuple(m @ q) for q in pts], fs, mat, uvs, look, colour=colour, soft_to=soft)


def cloth(p, f, nu, bands, thick, mat, out, hem=None):
    """Cloth that hangs: f(u, v), woven in bands of (from, to, how many rows, colour, how many times as thick). It has two sides and an edge.
    out: which way its front is where v is 0."""
    d = 1e-3
    vec = lambda u, v: Vector(f(u, v))

    def way(u, v):
        a, b = vec(min(1, u + d), v) - vec(max(0, u - d), v), vec(u, min(1, v + d)) - vec(u, max(0, v - d))
        return a.cross(b).normalized()
    sign = 1 if way(.5, .02).dot(Vector(out)) > 0 else -1
    rim = {-1: [], 1: []}
    long_u, long_v = (vec(1, .1) - vec(0, .1)).length, sum((vec(.5, (i + 1) / 20) - vec(.5, i / 20)).length for i in range(20))
    for b, (lo, hi, n, colour, layers) in enumerate(bands):
        fat = [layers] * (n + 1)
        fat[0], fat[-1] = (min(layers, bands[k][4]) if 0 <= k < len(bands) else layers for k in (b - 1, b + 1))
        grid = [(i / nu, lo + (hi - lo) * j / n) for j in range(n + 1) for i in range(nu + 1)]
        fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(n) for i in range(nu)]
        for side in (1, -1):
            told = [way(u, v) * sign * side for u, v in grid]
            pts = [vec(u, v) + q * thick * fat[i // (nu + 1)] / 2 for i, ((u, v), q) in enumerate(zip(grid, told))]
            faces_ = {tuple(round(c, 5) for c in sum((pts[i] for i in q), Vector()) / 4): told[q[0]] for q in fs}
            take(p, pts, fs, mat, [(u * long_u, v * long_v) for u, v in grid], lambda q: faces_[tuple(round(c, 5) for c in q)], normals=told, colour=colour)
            w = nu + 1
            rim[side].append((lo, hi, n, colour, pts, told))
    for (lo, hi, n, colour, a, na), (*_, b, _nb) in zip(rim[1], rim[-1]):
        w, edges_ = nu + 1, []
        for i in (0, nu):
            edges_ += [(j * w + i, (j + 1) * w + i) for j in range(n)]
        if lo == 0:
            edges_ += [(i, i + 1) for i in range(nu)]
        if hi == 1:
            edges_ += [(n * w + i, n * w + i + 1) for i in range(nu)]
        mid = sum(a, Vector()) / len(a)
        for i, j in edges_:
            q = [a[i], a[j], b[j], b[i]]
            o = (a[j] - a[i]).cross(na[i])
            inward = (a[(i // w) * w + nu // 2] if i % w in (0, nu) and i % w == j % w else a[(n // 2) * w + i % w] if n > 1 or lo == 0 and hi == 1 else a[i + w if lo == 0 else i - w]) - a[i]
            o = -o if o.dot(inward) > 0 else o
            take(p, q, [(0, 1, 2, 3)], mat, [(0, 0), (.02, 0), (.02, .003), (0, .003)], lambda c, o=o: o, colour=hem or colour)


def grown(ring, d):
    """An outline of (x, z) going round, made larger by d all the way."""
    turn_ = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) > 0 else -1
    out = []
    for a, b, c in zip(ring[-1:] + ring[:-1], ring, ring[1:] + ring[:1]):
        e, g = (Vector((q[1] - o[1], o[0] - q[0])).normalized() * turn_ for o, q in ((a, b), (b, c)))
        k = (e + g) / max(.45, 1 + e.dot(g))
        out.append((b[0] + k.x * d, b[1] + k.y * d))
    return out


def bristles(p, rows, n, seed):
    """What sweeps, tied in a bundle: rows of (height, half width, half depth) from where it is bound to its ends, which are all of different lengths."""
    luck = random.Random(seed)
    tuft_ = [luck.uniform(-1, 1) for _ in range(n)]
    long_ = rows[0][0] - rows[-1][0]
    # The outer ones, in tufts; then up between them to the shorter ones inside, which are dark.
    prof = [(0, rows[-1][0] + long_ * .16), (1, rows[-1][0] + long_ * .10), *((1, y) for y, *_ in rows[::-1])]
    wide = [(0, 0), (rows[-1][1] * .74, rows[-1][2] * .74), *((a, d) for _, a, d in rows[::-1])]

    def tuft(a, j, _x, y):
        i = round(a / (2 * math.pi) * n) % n
        t = 1 - max(0, j - 2) / (len(rows) - 1)
        w = 1 + ((.055 if i % 2 else -.055) + .035 * tuft_[i]) * (.25 + .75 * t) * (j > 0)
        return math.cos(a + .05 * tuft_[i - 1] * t) * wide[j][0] * w, y + long_ * (.075 * tuft_[i] + (.045 if i % 2 else 0)) * (j == 2), math.sin(a + .05 * tuft_[i - 1] * t) * wide[j][1] * w
    spun(p, prof, n, "bristle", shape=tuft, soft=50, turns=4)


def ear(p, foot, tip, out, wide, deep, mat, inner=None, n=8, seg=10, proud=.006):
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
hearth = r.part("hearth", tuple(hq), (0, hyaw, 0), solid=True, touch=dict(sounds=["stone_0", "stone_1", "stone_2"], volume=.4))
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
        ear(hearth, (s * PX + k * .006, .645, FRONT + .060), (s * PX + k * .036, .775 - abs(k) * .02, FRONT + .066), (0, 0, 1), .026, .018, "b_oak", n=6, seg=7)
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
# What burnt before them, in a bed of its own ash. The coals are black where the air has got at them, and glow underneath and between.
r.mat("b_food", "#ffffff", tex="skim", tile=.12, gloss=.22, relief=.6)
rosette(fire, [(.225, .064), (.200, .071), (.150, .081), (.080, .087), (0, .089)], 22, "b_food", lambda c: mix("#1d1715", "#6d645d", smooth(1.15 - math.hypot(c.x / 1.75, (c.z - .40) / .72) / .21 + .9 * noise.noise(Vector(c) * 24))),
        (0, 0, .40), lambda a, x: math.hypot(math.cos(a) * 1.75, math.sin(a) * .72) * (1 + .06 * math.sin(5 * a + 1) + .05 * math.sin(9 * a)), lambda a, x: .012 * noise.noise(Vector((math.cos(a) * x * 19, 2, math.sin(a) * x * 19))) * (x > 0), lid=True)


def coal(p, rad, at, i):
    hot = lambda c: smooth(.40 + (at[1] - c.y) / rad * .75 + .75 * noise.noise(Vector(c) * 38))
    p.ball(rad, at, "b_ember", (1.25, .78, 1), 3, (31 * i, 47 * i, 19 * i), rough=.7, colour=lambda c: mix("#170c0a", "#ffffff", hot(c)))


for i in range(26):
    a, k = i * 2.4, .06 + .030 * math.sqrt(i) * 1.25
    coal(fire, .024 + .007 * (i % 3), (math.sin(a) * k * 1.7, .090 + .013 * (i % 2), .40 + math.cos(a) * k * .8), i)
for i in range(9):
    a, k = i * 2.4 + 1.1, .10 + .032 * math.sqrt(i)
    coal(fire, .012 + .004 * (i % 2), (math.sin(a) * k * 1.7, .088 + .004 * (i % 3), .40 + math.cos(a) * k * .8), i + 40)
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
    ear(board, (s * .045, .325, .018), (s * .125, .470, .022), (0, 0, 1), .070, .034, "b_oak", "b_beam", n=7, seg=8, proud=.004)
r.spot("pictures", hat(0, PH_Y, FRONT + .008), (0, hyaw, 0), name="photo", size=[.85, .48])

MQ = c0 - n0 * 1.70 + UP * 1.40 + t0 * .004
over = r.part("moon_picture", tuple(MQ), (0, yaw_of(t0), 0), touch=dict(sounds=["wood_0"], volume=.25))
RM = .29
over.lathe([(RM - .035, 0), (RM - .035, .020), (RM - .022, .032), (RM - .004, .030), (RM + .012, .040), (RM + .030, .034), (RM + .038, .014), (RM + .036, 0), (RM - .035, 0)][::-1], (0, 0, 0), "b_beam", 44, (90, 0, 0), caps=False)
n = 56
pts = [(0, 0, .010), *((math.cos(2 * math.pi * i / n) * (RM - .03), math.sin(2 * math.pi * i / n) * (RM - .03), .010) for i in range(n))]
take(over, pts, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], "b_art", [(.25 - q[0] / (RM - .03) * .232, .75 + q[1] / (RM - .03) * .232) for q in pts], lambda q: Vector((0, 0, 1)))
over.lathe([(RM, 0), (RM, .006)], (0, 0, 0), "ink", 40, (90, 0, 0))

shelf = r.part("mantel_things", hat(0, MANTEL + .0005, FRONT + .10), (0, hyaw, 0), touch=dict(sounds=["metal_2"], volume=.3))
wicks = []
for x, h in ((-.86, .20), (-.72, .15), (.88, .18)):
    shelf.lathe([(.047, 0), (.048, .004), (.040, .012), (.018, .020), (.011, .034), (.015, .046), (.009, .060), (.009, h - .05), (.014, h - .038), (.011, h - .026), (.0255, h - .008), (.024, h - .002), (.013, h)], (x, 0, -.01 + .03 * (x < -.8)), "brass", sides=18)
    wicks.append((x, h, -.01 + .03 * (x < -.8)))
    f.candle(shelf, (x, h - .004, -.01 + .03 * (x < -.8)), .0105, .11, "ivory")
for i, (x, h, z) in enumerate(wicks):
    r.spot("flame", hat(x, MANTEL + h + .112, FRONT + .10 + z), name="mantel_candle", size=[.022, .045, .022], light=dict(colour="#ffc27a", power=.55, reach=2.6) if i != 1 else None)


def hare(p, at, yaw, s, mat):
    """A hare sitting up a long way off, in one piece of whatever it is made of. 1 is .30 m to the tips of its ears."""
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


def china_hare(p, yaw, s):
    """The same animal, by somebody who had a rabbit in front of her: haunches, forelegs that carry it, and a tail like a powder puff."""
    h, k = In(p, (0, 0, 0), (0, yaw, 0)), "b_china"
    v = lambda *q: tuple(c * s for c in q)
    body = [(.0010, -.014, .042, .060), (.0080, -.015, .051, .070), (.0290, -.017, .056, .074), (.0540, -.014, .055, .070), (.0790, -.006, .050, .060), (.1040, .005, .042, .049), (.1270, .014, .034, .039), (.1450, .019, .027, .031), (.1590, .018, .021, .026), (.1700, .014, .012, .016)]
    h.loft([oval(v(0, y, z), (a * s, 0, 0), (0, 0, b * s), 16) for y, z, a, b in body], k)
    head = [(-.0190, .1740, .0070, .0080), (-.0130, .1765, .0175, .0185), (.0000, .1790, .0260, .0265), (.0150, .1785, .0298, .0295), (.0290, .1745, .0290, .0275), (.0410, .1690, .0250, .0238), (.0510, .1650, .0205, .0195), (.0585, .1625, .0150, .0145), (.0620, .1615, .0070, .0070)]
    h.loft([oval(v(0, y, z), (a * s, 0, 0), (0, b * s, -b * s * .20), 14) for z, y, a, b in head], k)
    h.ball(.0042 * s, v(0, .1690, .0600), k, (1.3, .8, .7), 3, colour="#c98d86")
    for q in (-1, 1):
        ear(h, v(q * .0115, .190, .002), v(q * .033, .306, -.022), (q * .35, 0, 1), .034 * s, .015 * s, k, n=8, seg=7)
        h.ball(.0055 * s, v(q * .0272, .1835, .0240), k, (.50, 1, .95), 3, colour="#27303c")
        h.ball(.0420 * s, v(q * .0405, .0385, -.0140), k, (.66, .95, 1.12), rot=(-16, q * 5, 0), sides=12)
        foot = [(-.010, .0108, .0110, .0108), (.014, .0108, .0120, .0108), (.044, .0090, .0110, .0090), (.0590, .0078, .0085, .0076), (.0655, .0068, .0035, .0040)]
        h.loft([oval(v(q * .0475 - q * .06 * (z + .02) * .5, y, z), (a * s, 0, 0), (0, b * s, 0), 9) for z, y, a, b in foot], k)
        h.tube([v(q * .0150, .1270, .0140), v(q * .0225, .1040, .0350), v(q * .0240, .0790, .0475), v(q * .0225, .0480, .0560), v(q * .0215, .0220, .0600), v(q * .0215, .0110, .0620)], [.0100 * s, .0150 * s, .0145 * s, .0108 * s, .0088 * s, .0088 * s], k, _smooth=True, sides=9)
        h.ball(.0105 * s, v(q * .0215, .0078, .0670), k, (.92, .76, 1.45), sides=8)
    h.ball(.0205 * s, v(0, .0330, -.0935), k, (1, 1.02, .92), sides=11)


hr_ = r.part("china_hare", hat(.60, MANTEL + .001, FRONT + .10), (0, hyaw, 0), grab=dict(name="Hare", mass=.3, sounds=["china_1"], volume=.4), shatter=dict(of="china", broken="china_hare_bits", mends=600, count=26), turned=True, loose=True)
china_hare(hr_, 118, .82)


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
jar = r.part("spill_jar", hat(.74, MANTEL + .001, FRONT + .11), (0, hyaw, 0), touch=dict(sounds=["china_1"], volume=.3))
jar.lathe([(.026, 0), (.030, .003), (.036, .03), (.035, .06), (.028, .085), (.031, .098), (.028, .098), (.025, .085), (.030, .055), (.028, .010), (0, .008)], (0, 0, 0), "b_china", sides=26, colour="#6f93a8")
for i in range(5):
    a = i * 1.3
    jar.tube([(math.cos(a) * .010, .012, math.sin(a) * .010), (math.cos(a) * .027, .205 + .012 * (i % 3), math.sin(a) * .027)], .0017, "b_oak", 5)
taper = r.part("taper", hat(.74, MANTEL + .012, FRONT + .11), (0, hyaw, 0), grab=dict(name="Taper, lit", mass=.02, tags_out=["Fire", "Hot"], tip=[0, .245, 0], radius=.03, home_after=60), loose=True, turned=True)
taper.tube([(0, 0, 0), (.001, .12, 0), (0, .235, 0)], .0021, "b_oak", 6)
taper.tube([(0, .226, 0), (.001, .243, 0)], .0024, "ink", 6)
taper.ball(.0042, (.001, .246, 0), "b_ember", (1, 1.6, 1), 8)

# Tools for it, on a stand; the poker will do for a burglar.
tools_ = r.part("fire_stand", hat(-1.05, .001, FRONT + .20), (0, hyaw, 0), solid=True, touch=dict(sounds=["metal_0", "metal_2"], volume=.35))
tools_.lathe([(.085, 0), (.088, .005), (.080, .012), (.030, .020), (.014, .034), (.010, .05)], (0, 0, 0), "iron", 28)
tools_.tube([(0, .03, 0), (0, .62, 0)], .008, "iron", 10)
tools_.curve([(-.075, .575, .02), (-.05, .56, .014), (0, .565, 0), (.05, .56, .014), (.075, .575, .02)], .006, "iron", 8)
tools_.lathe([(.008, 0), (.015, .012), (.017, .026), (.010, .040), (0, .043)], (0, .615, 0), "brass", 16)
for x in (-.07, .07):
    tools_.tube([(x, .60, .024), (x, .585, .032), (x, .57, .026)], .005, "iron", 7)


def iron_tool(name, x, what, foot=-.50, **g):
    t = r.part(name, tools_at(x), (0, hyaw, 0), grab=dict(name=what, mass=.7, sounds=["metal_0", "metal_1"], volume=.35, **g), loose=True, turned=True)
    t.tube([(0, foot, 0), (0, .0, 0)], .0058, "iron", 8)
    t.lathe([(.006, 0), (.010, .008), (.0105, .05), (.012, .09), (.009, .10), (0, .103)], (0, -.005, 0), "brass", 14)
    return t


tools_at = lambda x: tuple(place(tools_.at, (0, hyaw, 0)) @ Vector((x, .56, .036)))
pk = iron_tool("poker", -.07, "Poker", tags_out=["Weapon", "Damage", "DamageSharp", "DamageBlunt"], tip=[0, -.49, 0], radius=.05)
pk.tube([(0, -.42, 0), (0, -.455, .016), (0, -.475, .034)], [.0058, .005, .002], "iron", 7, _smooth=True)
br = iron_tool("hearth_brush", .07, "Hearth brush", -.35)
# A turned head, hair bound into it with two rounds of wire, and worn shorter than it was.
br.lathe([(.0225, -.396), (.0262, -.3935), (.0275, -.386), (.0262, -.378), (.0190, -.370), (.0115, -.361), (.0128, -.352), (.0060, -.345)], (0, 0, 0), "b_beam", sides=18)
bristles(br, [(-.392, .0215, .0215), (-.406, .0232, .0232), (-.420, .0262, .0262), (-.455, .0345, .0330), (-.502, .0440, .0410)], 24, 4)
br.lathe([(.0225, -.3990), (.0245, -.4005), (.0236, -.4025), (.0250, -.4045), (.0230, -.4062)][::-1], (0, 0, 0), "brass", caps=False, sides=18)


def basket(p, at, rx, rz, h, mat="b_straw", rim=.012, seg=28, flare=1.14, wall=.010, rows=9):
    """Willow, woven round stakes: every other row goes the other side of each, and there is dark between the rows."""
    q = In(p, at)
    told = {}
    def skin_(levels, inner):
        rings = []
        for t, row in levels:  # row: which one is at its fullest here, or None between two
            k = (.90 + (flare - .90) * t ** .8)
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                over_ = row is not None and (i + row) % 2 == 0
                w = 0 if inner else -.0035 if row is None else .0065 if over_ else .0005
                c = (math.cos(a) * (rx * k + w - inner), .004 + h * t + inner * .4 * (t == 0), math.sin(a) * (rz * k + w - inner))
                told[tuple(round(x, 4) for x in q.q(*c))] = "#8d7350" if inner else "#5d4629" if row is None else "#fff3da" if over_ else "#b79a6c"
                ring.append(c)
            rings.append(ring)
        return rings
    out = skin_([e_ for j in range(rows) for e_ in ((j / rows, None), ((j + .5) / rows, j))] + [(1, None)], 0)
    inn = skin_([(j / 3, None) for j in range(4)], wall)
    pts, faces = [], []
    for rings_, flip in ((out, False), (inn, True)):
        o, n = len(pts), len(rings_) - 1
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
    p._take(b_, mat, Matrix(), uv="keep", soft_to=75, colour=lambda c: told.get(tuple(round(x, 4) for x in c), "#8d7350"))
    for k_, y, w in ((flare, h, rim), (.90, .008, rim * .8)):  # two rods laid round each other
        for turn_ in (0, math.pi):
            wave_ = lambda i: 2 * math.pi * i / seg * 7 + turn_
            line = [q.q(math.cos(2 * math.pi * i / seg) * (rx * k_ - wall / 2 + w * .34 * math.cos(wave_(i))), y + .004 + w * .34 * math.sin(wave_(i)), math.sin(2 * math.pi * i / seg) * (rz * k_ - wall / 2 + w * .34 * math.cos(wave_(i)))) for i in range(seg + 1)]
            p.tube(line, w * .50, mat, 5, _smooth=True, colour="#e6d2ad" if turn_ else "#fff3da")


def ash_(*a, **k):
    """f.ash, in as many faces as a heap of grey needs that is there for a minute."""
    sheet = kit.Part.sheet
    kit.Part.sheet = lambda p, point, nu, nv, *b, **c: sheet(p, point, min(nu, 30) if nu > 20 else 10 if nu > 10 else nu, 2 if 10 < nu < 20 else nv, *b, **c)
    try:
        f.ash(*a, **k)
    finally:
        kit.Part.sheet = sheet


bk_at = hat(1.28, .001, FRONT + .10)
bk = r.part("log_basket", bk_at, (0, hyaw + 12, 0), solid=True, burn=dict(takes=18, burnt="log_basket_ash", flame=1.2))
basket(bk, (0, 0, 0), .23, .17, .25)
for s in (-1, 1):
    bk.curve([(s * .245, .245, -.05), (s * .275, .32, -.03), (s * .280, .34, 0), (s * .275, .32, .03), (s * .245, .245, .05)], .0085, "b_straw", 5)
# The low ones are short, or they come through the basket. The three on top lie across the rim.
for i, (x, z, y, t, lg) in enumerate(((-.105, 0, .05, 8, .055), (.0, 0, .05, -6, .085), (.105, 0, .05, 4, .055), (-.055, .01, .14, 12, .080), (.050, -.01, .14, -9, .085),
                                      (-.085, -.02, .28, -7, .15), (.080, .01, .28, 9, .15), (-.005, .01, .36, 3, .15))):
    c, s_ = math.cos(math.radians(t)), math.sin(math.radians(t))
    settle(bk, lambda: log(bk, (x - s_ * lg, y, z - lg), (x + s_ * lg, y, z + lg), .044 - .004 * (i % 3)), tilt=9)
ash_(r, bk_at, .26, 31, "log_basket_ash")


# -- to sit in ----------------------------------------------------------------------------------------------------------------------------
def pillow(p, at, size, mat, rot=(0, 0, 0), cord=None, thick=.42, seed=0):
    """Two squares of cloth sewn together and stuffed. It lies flat until rot stands it up."""
    m, n = place(at, rot), 7
    w, d = size if isinstance(size, tuple) else (size, size)
    luck = random.Random(seed + round(w * 1000))
    a0, a1 = luck.uniform(0, 6), luck.uniform(0, 6)

    def edge(a, b):
        dip = lambda c: 1 - .050 * (1 - c * c)
        k = 1 - .055 * abs(a * b) ** 5  # the corners are stuffed round, not drawn out to a point
        return a * w / 2 * dip(b) * k, b * d / 2 * dip(a) * k

    def face_(k):
        def at_(u, v):
            a, b = 2 * u - 1 if k > 0 else 1 - 2 * u, 2 * v - 1
            a, b = math.sin(a * 1.45) / math.sin(1.45), math.sin(b * 1.45) / math.sin(1.45)
            x, z = edge(a, b)
            fat = max(0, (1 - a ** 4) * (1 - b ** 4)) ** .5
            seam = max(abs(a), abs(b)) ** 3  # it is gathered where it is sewn, and somebody has leaned on it
            y = k * min(w, d) * thick / 2 * fat * (1 + .10 * math.sin(3 * a + a0) * math.sin(2.6 * b + a1) + .13 * seam * math.sin(6 * math.atan2(b, a) + a0) - .10 * math.exp(-((a - .1 * math.sin(a1)) ** 2 + (b + .15) ** 2) * 5))
            return m @ Vector((x, y, z))
        return at_
    for k in (1, -1):
        p.sheet(face_(k), n, n, mat, soft_to=85)
    line = []
    for a, b, da, db in ((-1, -1, 1, 0), (1, -1, 0, 1), (1, 1, -1, 0), (-1, 1, 0, -1)):
        for i in range(n):
            c, e = a + da * 2 * i / n, b + db * 2 * i / n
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
        roll = [(q.x, q.y) for q in through([(x, y, 0) for x, y in prof[2:11]], 0, 2)[0]]
        prof = prof[:2] + roll + prof[11:]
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
    # Stuffed in front, and buttoned through to the back: a hollow round each one, and a pleat from one to the next.
    BUTTONS = [Vector(q) for q in ((-.13, .56), (.13, .56), (0, .66), (-.17, .74), (.17, .74))]
    pleats = [(0, 2), (1, 2), (3, 2), (4, 2), (0, 3), (1, 4)]
    front_z = lambda x, y: back_z(y) + float(np.interp(y, ys, dp)) * max(.05, 1 - min(1, abs(x) / float(np.interp(y, ys, wd))) ** 3.23) ** .31

    def stuffed(x, y, edge_):
        q = Vector((x, y))
        lift_ = .046 * edge_ - .007
        for c in BUTTONS:
            lift_ -= .025 * math.exp(-((q - c).length / .026) ** 2) * edge_
        near = 9
        for i, j in pleats:
            a, d = BUTTONS[i], BUTTONS[j] - BUTTONS[i]
            near = min(near, (a + d * max(0, min(1, (q - a).dot(d) / d.length_squared)) - q).length)
        return front_z(x, y) + max(lift_ - .009 * math.exp(-(near / .017) ** 2) * edge_, .003 if edge_ > .5 else -9)
    edge_of = lambda u, v: (1 - (2 * u - 1) ** 8) * (1 - (2 * v - 1) ** 8)

    def bolster(u, v):
        y = .455 + .355 * v
        x = (2 * u - 1) * (float(np.interp(y, ys, wd)) - .036)
        return x, y, stuffed(x, y, edge_of(u, v))
    nu_, nv_ = 18, 15
    pts = [bolster(i / nu_, j / nv_) for i in range(nu_ + 1) for j in range(nv_ + 1)]
    for c in BUTTONS:  # there is a corner of the net at each
        i = min(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - c.x, pts[i][1] - c.y))
        pts[i] = (c.x, c.y, stuffed(c.x, c.y, 1))
    take(p, pts, [q for i in range(nu_) for j in range(nv_) for a in (i * (nv_ + 1) + j,) for q in (((a, a + 1, a + nv_ + 2), (a, a + nv_ + 2, a + nv_ + 1)) if (i < nu_ / 2) == (j < 9) else ((a, a + 1, a + nv_ + 1), (a + 1, a + nv_ + 2, a + nv_ + 1)))], cloth, [q[:2] for q in pts], lambda q: Vector((0, .2, 1)), soft_to=88)
    for c in BUTTONS:
        p.ball(.0135, (c.x, c.y, stuffed(c.x, c.y, 1) + .0035), lining, (1, 1, .45), 10)
    for s in (-1, 1):
        ear(p, (s * .150, .735, back_z(.735) - .002), (s * .225, 1.165, back_z(1.165) + .075), (s * .10, 0, 1), .245, .095, cloth, lining, n=8, seg=9)
    for sx in (-1, 1):
        for sz in (-1, 1):
            f._leg(p, (sx * (.262 + .02), 0, sz * .285 + .005), (sx * .250, .168, sz * .262 + .005), .013, .024, wood, 14)
    ash_(r, at, .42, seed, name + "_ash")
    return p


armchair("fireside_chair", (-.62, 0, 4.98), -112, "b_moss", "b_carrot", seed=41)
armchair("other_chair", (-.86, 0, 2.98), -52, "b_carrot", "linen", seed=42)


def dish(p, at, rot, rad, colour, band=None, sides=26):
    d = In(p, at, rot)
    d.lathe([(rad * .66, .006), (rad * .985, .0185), (rad * .990, .0212), (rad * .81, .0163), (rad * .80, .0160), (rad * .62, .0095), (0, .007)], (0, 0, 0), "b_china", caps=False, colour=lambda co: (band if band and rad * .805 < (d.m.inverted() @ co).xz.length else colour), sides=sides)


def ear_chair(name, at, yaw, seat="b_moss", wood="b_beam", h=.455, **k):
    """A plain chair with a back like the back of a hare's head."""
    p = r.part(name, at, (0, yaw, 0), solid=True, seat=dict(at_local=[0, h, .02]), touch=dict(sounds=["wood_0"], volume=.25), **k)
    p.loft([oval((0, y, 0), (w, 0, 0), (0, 0, d), 18, .75) for y, w, d in ((h - .052, .190, .180), (h - .046, .205, .195), (h - .030, .212, .202), (h - .020, .208, .198))], wood)
    p.loft([oval((0, y, .004), (w, 0, 0), (0, 0, d), 18, .75) for y, w, d in ((h - .021, .186, .176), (h - .008, .193, .183), (h + .008, .184, .174), (h + .016, .140, .132), (h + .017, .05, .05))], seat)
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
        ring = [(.030, h - .03, -.158), (.019, h + .15, -.186), (.025, h + .32, -.222), (.055, h + .455, -.258), (.090, h + .528, -.281), (.120, h + .538, -.285), (.145, h + .500, -.276), (.158, h + .39, -.250), (.151, h + .21, -.209), (.118, h - .03, -.158)]
        p.curve([(s * x, y, z) for x, y, z in ring], [.0125, .012, .0115, .011, .0105, .0105, .011, .0115, .012, .0125], wood, 5, 3)
        mid = [(.074, h - .02, -.160), (.079, h + .17, -.194), (.092, h + .34, -.236), (.112, h + .505, -.276)]
        line, _ = through(mid, 0, 3)
        p.loft([oval((s * q.x, q.y, q.z), (s * w, 0, 0), (0, 0, .0045), 8, .7) for q, w in zip(line, [.015 + .021 * math.sin(math.pi * min(1, i / (len(line) - 1) * 1.02)) ** .8 for i in range(len(line))])], wood)
    p.tube([(-.134, h + .19, -.204), (0, h + .195, -.222), (.134, h + .19, -.204)], .0085, wood, 8, _smooth=True)
    return p


TX, TZ = 1.16, 6.62
tb = r.part("round_table", (TX, 0, TZ), (0, 0, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.3))
along_it = lambda c: (c.z + c.y * 1.3, c.x)  # boards, whichever face of them it is
tb.lathe([(.440, .686), (.470, .688), (.487, .694), (.498, .7035), (.500, .709), (.497, .7135), (.489, .7155), (.4865, .7185), (.4835, .720)], (0, 0, 0), "b_oak", 64, uv_all=along_it)
tb.lathe([(.262, .634), (.272, .637), (.277, .643), (.277, .688)], (0, 0, 0), "b_beam", 40)  # a drum, that the legs go up into
for k in range(3):
    a = math.radians(20 + 120 * k)
    s_, c_ = math.sin(a), math.cos(a)
    tb.lathe([(.0135, 0), (.0175, .005), (.0185, .05), (.0235, .22), (.0255, .235), (.0255, .252), (.0215, .262), (.0275, .42), (.0300, .54), (.0245, .572), (.0245, .580), (.0310, .592), (.0320, .640)], (s_ * .365, 0, c_ * .365), "b_beam", 14, lean=(-s_ * .150, -c_ * .150))
    tb.tube([(s_ * .308, .244, c_ * .308), (0, .244, 0)], [.0105, .0085], "b_beam", 8)
tb.lathe([(.012, .222), (.030, .230), (.034, .244), (.030, .258), (.016, .264), (.009, .276), (0, .279)], (0, 0, 0), "b_beam", 20)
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


case = r.part("bookcase", solid=True, lm=.8, touch=dict(sounds=["book_0", "book_1"], volume=.4))
SH = (.075, .42, .76, 1.08)
ca, cb, cway, cout = fitted(case, HALL, True, .588, .800, .47, SH, 1.42, "b_beam")
long_ = (cb - ca).length
lib = r.part("books", touch=dict(sounds=["book_0", "book_1"], volume=.4), lm=0)  # Thinner than a point of the lightmap.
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
clock_ = r.part("clock", tuple(kq), (0, kyaw, 0), solid=True, clock=dict(hour="clock_hour", minute="clock_minute", second="clock_second"), touch=dict(sounds=["clock_strikes"], volume=.3, cooldown=2))
clock_.box((.37, .050, .27), (0, .025, CZ), "b_dark", bevel=.010)
clock_.box((.335, .27, .235), (0, .185, CZ), "b_beam", bevel=.008)


def raised(p, x0, y0, x1, y1, z, lift, ins, mat, turn=False):
    """The middle of a flat panel, planed down to its edges. The grain goes up, or along with turn."""
    a = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    b = [(x0 + ins, y0 + ins), (x1 - ins, y0 + ins), (x1 - ins, y1 - ins), (x0 + ins, y1 - ins)]
    uv = lambda ring: [q[::-1] for q in ring] if turn else ring
    out_ = lambda q: Vector((0, 0, 1))
    take(p, [(*q, z + lift) for q in b], [(0, 1, 2, 3)], mat, uv(b), out_)
    for i in range(4):
        j = (i + 1) % 4
        take(p, [(*a[i], z), (*a[j], z), (*b[j], z + lift), (*b[i], z + lift)], [(0, 1, 2, 3)], mat, uv([a[i], a[j], b[j], b[i]]), out_)


for x, y, w, h in ((0, .070, .315, .040), (0, .300, .315, .040), (-.139, .185, .037, .190), (.139, .185, .037, .190)):  # a frame round its foot, and what is in it
    clock_.box((w, h, .012), (x, y, CZ + .1225 - .001 * (w < .1)), "b_beam", bevel=.003)
raised(clock_, -.117, .093, .117, .277, CZ + .1205, .009, .026, "b_oak")
for y, w in ((.325, .352), (.342, .315), (1.085, .315), (1.105, .350)):
    clock_.box((w, .020, .19 + (w - .25) * .6), (0, y, CZ), "b_dark", bevel=.007, segments=2)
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
clock_.lathe([(0, .070), (.146, .070), (.146, .0795), (.1150, .0800), (.1146, .0800), (.1130, .0800), (.1126, .0800), (0, .0806)], (0, DY, CZ), "b_china", 48, (90, 0, 0), caps=False, colour=lambda c: "#3c4a52" if .1128 < math.hypot(c.x, c.y - DY) < .1148 else "#f1e7d0")
for i in range(0, 60, 5):
    a = math.radians(i * 6)
    big = True
    w, h = (.0070, .026) if i % 15 == 0 else (.0042, .017)
    clock_.box((w, h, .0014), (math.sin(a) * (.1085 - h / 2), DY + math.cos(a) * (.1085 - h / 2), CZ + .0812), "ink", (0, 0, -i * 6), bevel=0, taper=1.0)
for s in (-1, 1):
    ear(clock_, (s * .075, DY + .155, CZ + .01), (s * .145, DY + .405, CZ - .005), (0, 0, 1), .115, .050, "b_beam", "b_oak", n=9, seg=11, proud=.004)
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
low_at = lambda l: BED_UP - (BED_UP - NEST_Y) * max(0, 1 - min(1, abs(l) / BELLY) ** 6.67) ** .15
bed = r.part("bed", bat(0, 0, 0), (0, bed_yaw, 0), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), lm=0)
MT = .205
front_at = lambda l: 3.1 - lip_at(l) - .042
ls = [-1.0 + 2.0 * i / 20 for i in range(21)]
prof = [(l, min(MT - .02, max(low_at(l) + .008, .055))) for l in ls] + [(l, max(MT, low_at(l) + .012)) for l in ls[::-1]]
bed.loft([[(l, y, z(l)) for l, y in prof] for z in (lambda l: BACK_Z + .012, front_at)], "linen", soft=False)
# A long roll at the back and another behind the rim, so that nobody lies against wood.
ROLL = .080
roll_z = (lambda l: BACK_Z + ROLL + .012, lambda l: front_at(l) - ROLL - .004)
for k, z in enumerate(roll_z):
    bed.tube([(-.985, MT + .10, z(-.985)), (-.955, MT + .040, z(-.955)), *((l, MT + .036 + .006 * math.sin(l * 9 + k * 5), z(l) + .004 * math.sin(l * 7)) for l in span(-.84, .84, 8)), (.955, MT + .040, z(.955)), (.985, MT + .10, z(.985))],
             [.045, .070, *[ROLL] * 9, .070, .045], "b_moss", 12, _smooth=True)


def over_rolls(l, z):
    """How high something lies that is spread over the mattress and the two rolls."""
    bump = max(math.sqrt(max(0, 1 - ((z - c(l)) / (ROLL + .014)) ** 2)) for c in roll_z)
    return max(MT + .030, MT + .036 + (ROLL + .014) * bump)


def quilt(u, v):
    l = -.955 + 1.30 * u
    z = BACK_Z + .075 + (front_at(l) - BACK_Z - .15) * v
    y = over_rolls(l, z) + .016 * noise.noise(Vector((l * 4, z * 4, 1))) + .019 * (abs(math.sin(u * math.pi * 6)) * abs(math.sin(v * math.pi * 6))) ** .7
    fat = math.sin(math.pi * min(1, max(0, (v - .08) / .84)))
    # Whoever got up last left it rumpled.
    y += fat * (.060 * math.exp(-((l + .1 + .1 * z) / .16) ** 2) + .054 * math.exp(-((l + .42 - .12 * z) / .13) ** 2) + .026 * math.exp(-((l - .16 + .35 * (z - BACK_Z - .5)) / .07) ** 2) + .016)
    return l, max(y, low_at(l) + .034), z


nu, nv = 36, 30
qp = [quilt(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]
take(bed, qp, [(i * (nv + 1) + j, i * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j + 1, (i + 1) * (nv + 1) + j) for i in range(nu) for j in range(nv)], "b_art", [(.503 + .494 * i / nu, .503 + .494 * j / nv) for i in range(nu + 1) for j in range(nv + 1)], lambda q: UP, soft_to=60)
for v in (0, 1):
    bed.tube([quilt(i / nu, v) for i in range(nu + 1)], .010, "b_carrot", 6, _smooth=True)


def turned_back(u, v):
    """The sheet, brought over the edge of the quilt and folded down on it."""
    away, up_ = through([(.030, -.030, 0), (.036, .004, 0), (.020, .026, 0), (-.05, .021, 0), (-.13, .019, 0), (-.196, .015, 0), (-.200, .004, 0)], 0, 2)[0][round(u * 12)][:2]
    z = v * .985 + .0075
    a, q = quilt(1 + min(0, away) / 1.30, z), quilt(1, z)
    y = a[1] + (q[1] - a[1]) * .35 * max(0, 1 + away / .2)
    return q[0] + away + .009 * math.sin(v * 11 + 1) * (away < -.1), y + up_ + .004 * noise.noise(Vector((away * 14, v * 9, 3))), a[2]


bed.sheet(lambda u, v: turned_back(1 - u, v), 12, 24, "b_book", soft_to=85, colour="#f3ead6")
MID_Z = sum(z(0) for z in roll_z) / 2
pillow(bed, (.80, MT + .175, MID_Z - .33), (.42, .62), "linen", (0, 5, 48), None, .40)
pillow(bed, (.80, MT + .175, MID_Z + .33), (.42, .62), "linen", (2, -6, 45), None, .40, 3)
pillow(bed, (.60, MT + .165, MID_Z + .10), .32, "b_carrot", (0, 14, 54), "b_moss", .46)
pillow(bed, (.62, MT + .150, MID_Z - .42), .27, "b_moss", (0, -18, 50), "b_carrot", .48, 7)
# Two can lie in it, heads on the pillows.
for z in (-.33, .33):
    r.spot("seat", bat(-.04, MT + .055, MID_Z + z), (0, bed_yaw - 90, 0), name="bed_seat", lie=True, text="Lie down", size=[.6, .3, 1.7])
# Nothing of the bed stops anybody, so there has to be a floor under it and an end behind it, or they would leave the hill.
r.collider((2.5, .1, 2.0), bat(0, -.05, (BACK_Z + FRONT_Z) / 2 + .05), (0, bed_yaw, 0))
r.collider((2.5, 2.6, .1), bat(0, 1.3, BACK_Z - .06), (0, bed_yaw, 0))
for s in (-1, 1):
    r.collider((.1, 2.6, 1.9), bat(s * 1.13, 1.3, (BACK_Z + FRONT_Z) / 2 - .02), (0, bed_yaw, 0))
# A rod, and half a curtain on it. The other half was eaten.
drape = r.part("curtain", bat(-.70, 1.655, FRONT_Z - .06), (0, bed_yaw, 0), touch=dict(sounds=["cloth_0"], volume=.35), lm=0)
drape.tube([(-.165, 0, 0), (1.565, 0, 0)], .008, "brass", 10)
fold = lambda u, v: (-.135 + .50 * u * (1 - .50 * math.sin(math.pi * min(1, v * 1.02)) ** 2), -.024 - .955 * v - .012 * math.cos(u * 6 * 2 * math.pi) * (v > .98), .030 * math.sin(u * 6.5 * 2 * math.pi) * (.6 + .4 * v))
drape.sheet(lambda u, v: fold(u, v), 36, 7, "b_moss", thick=.004, soft_to=80)
for i in range(7):
    x = -.128 + .079 * i
    drape.tube([(x, math.cos(a) * .0135 - .003, math.sin(a) * .0135) for a in (2 * math.pi * k / 8 for k in range(9))], .0022, "brass", 5, _smooth=True)
drape.curve([(-.155, -.50, .02), (-.04, -.53, .066), (.10, -.51, .052), (.140, -.485, 0), (.03, -.50, -.055), (-.10, -.49, -.045), (-.155, -.50, .02)], .008, "b_carrot", 7)
# Somewhere to put a book down, and a light that will not wake anybody.
ledge = r.part("bed_shelf", bat(.18, 1.26, BACK_Z), (0, bed_yaw, 0), touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
ledge.box((.80, .022, .135), (0, 0, .0675), "b_beam", bevel=.005)
for x in (-.27, .27):
    ledge.plate([(0, 0), (.09, 0), (.086, -.018), (.04, -.035), (.018, -.09), (0, -.10)], .018, (x + .009, -.011, .004), "b_beam", (0, -90, 0), bevel=.003)
f.books(ledge, (-.18, .011, .070), .30, "b_book", rng, 0, h=.17, d=.11)
r.mat("b_night", "#d9672b", glow="#ff7a2c", power=.8, gloss=.45)
night = r.part("night_light", bat(.44, 1.272, BACK_Z + .070), (0, bed_yaw, 0), finest=.028, lamp=dict(bulb="b_night", light=dict(colour="#ff9a50", power=1.1, reach=2.4, at=[0, .10, .05])), loose=True)
flora.mushroom(night, (0, 0, 0), .125, "b_night", "b_china", random.Random(2))
flora.mushroom(night, (.062, 0, .018), .070, "b_night", "b_china", random.Random(7))
r.light(bat(.40, 1.40, BACK_Z + .26), "#ffa862", .95, 3.2, bulb=.15)

# -- the window seat --------------------------------------------------------------------------------------------------------------------------------------
sy = yaw_of(-WT)
sm = place(WC, (0, sy, 0))
sat = lambda x, y, z: tuple(sm @ Vector((x, y, z)))
bench = r.part("window_seat", tuple(WC), (0, sy, 0), solid=True, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
BH, BD, BW = .395, .50, 1.12
bench.prism([(-BW, -.01), (BW, -.01), (BW, BD - .10), (BW - .03, BD - .03), (BW - .10, BD), (-BW + .10, BD), (-BW + .03, BD - .03), (-BW, BD - .10)], .034, (0, BH - .034, 0), "b_oak", bevel=.009, uv_all=lambda c: (c.z + c.y, c.x))
bench.box((2 * BW - .10, .07, BD - .07), (0, .035, (BD - .09) / 2), "b_dark", bevel=.006)
bench.box((2 * BW - .13, BH - .10, .018), (0, .07 + (BH - .10) / 2, BD - .070), "b_oak", bevel=0)
for y, h in ((.105, .07), (BH - .06, .055)):
    bench.box((2 * BW - .10, h, .030), (0, y, BD - .062), "b_oak", bevel=.005, uv_all=lambda c: (c.y, c.x))
for i in range(5):
    bench.box((.075, BH - .19, .024), ((i - 2) * (2 * BW - .175) / 4, .105 + (BH - .165) / 2, BD - .064), "b_oak", bevel=.005)
for i in range(4):
    a = ((i - 2) * (2 * BW - .175) / 4 + .0375, (i - 1) * (2 * BW - .175) / 4 - .0375)
    raised(bench, a[0] + .008, .147, a[1] - .008, BH - .0955, BD - .0580, .0070, .030, "b_oak", True)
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
read = r.part("open_book", tuple(tm @ Vector((-.12, 0, .16))), (0, 158, 0), touch=dict(sounds=["page_0"], volume=.4), lm=0)
page = lambda s: (lambda u, v: (s * (.004 + .135 * u), .012 + .016 * math.sin(math.pi * (.12 + .80 * (1 - u))) , -.10 + .20 * v))
for s in (-1, 1):
    read.sheet((lambda u, v, s=s: tuple(Vector(page(s)(u if s > 0 else 1 - u, v)) - UP * .009)), 10, 1, "b_cotta", thick=.009, colour="#f1e8d2")
    if s > 0:  # a picture on one side
        read.sheet(lambda u, v: (lambda q: (q[0], q[1] + .0032, q[2]))(page(1)(.12 + .76 * u, .5 - .26 + .52 * v)), 5, 1, "b_art", uv_scale=(-.25, -.25), uv_at=(.25, .5))
    else:  # and what it says about that on the other
        for i in range(11):
            wide_ = .78 if i % 5 != 4 else .45
            read.sheet(lambda u, v, i=i, wide_=wide_: (lambda q: (q[0], q[1] + .0032, q[2]))(page(-1)(1 - (.10 + wide_ * u), .13 + .068 * i + .018 * v)), 3, 1, "b_cotta", colour="#5f564b")
    read.box((.146, .0032, .212), (s * .074, .0035, 0), "b_book", (0, 0, s * 1.2), bevel=.001, colour="#8a4130")
    read.box((.128, .010, .196), (s * .069, .0095, 0), "b_book", bevel=.002, colour="#e6dbc0")
cup = r.part("saucer", tuple(tm @ Vector((.22, 0, .02))), (0, 30, 0), touch=dict(sounds=["china_1"], volume=.4), lm=0)
dish(cup, (0, -.0056, 0), (0, 0, 0), .070, "#e9e2cf", "#7d9fb5", 36)
r.mat("b_tea", "#7a3d18", gloss=.8)
for name, words, drink in (("table_cup", dict(edible=dict(drink=True, hot=True, stages=["table_cup_dry"], returns=25, name="Tea")), "b_tea"), ("table_cup_dry", dict(loose=True), None)):
    p = r.part(name, tuple(tm @ Vector((.22, .0072, .02))), (0, 90, 0), smooth_angle=50, **words)
    p.lathe([(.0235, 0), (.0250, .0045), (.0335, .0135), (.0385, .0290), (.0412, .0563), (.0400, .0584), (.0385, .0563), (.0350, .0270), (0, .0085)], (0, 0, 0), "b_china", sides=30, colour=lambda c: "#7d9fb5" if c.y > .0565 else "#ffffff")
    p.tube([(0, .0480, .0380), (0, .0520, .0485), (0, .0508, .0585), (0, .0435, .0645), (0, .0340, .0640), (0, .0255, .0580), (0, .0200, .0480), (0, .0165, .0330)], [.0053, .0043, .0039, .0038, .0038, .0039, .0042, .0054], "b_china", _smooth=True, sides=8)
    if drink:
        p.lathe([(.0385, .0478), (.0360, .0467), (0, .0467)], (0, 0, 0), drink, caps=False, sides=28)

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
# Bedded in a ring of mortar, or the wall shows between them.
bed_ = [q for q in mouth_ if q.y > .001]
def mortar(u, v):
    i = min(int(u * (len(bed_) - 1)), len(bed_) - 2)
    q = bed_[i].lerp(bed_[i + 1], u * (len(bed_) - 1) - i)
    away = q - Vector((0, .18, 0))
    away = (away - dig_way * away.dot(dig_way)).normalized()
    j = round(v * 3)
    aside, out = ((-.004, -.012), (.004, .013), (.076, .015), (.088 + .006 * noise.noise(q * 23), -.012))[j]
    return q + away * aside - dig_way * out
hole_way.sheet(mortar, 2 * (len(bed_) - 1), 3, "b_cotta", colour="#a8977c")
luck = random.Random(17)
count = 20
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
    hole_way.box((.044, .068 + luck.uniform(-.006, .008), .050 + luck.uniform(-.006, .006)), tuple(q + o * .040 + n_ * (.018 + .004 * (i % 2))), "b_cotta", tuple(e + luck.uniform(-3, 3) for e in euler(m)), bevel=.005, colour=mix("#e08050", "#b06c4a", luck.random()))


def root(p, pts, rad, mat="b_root", seg=5, k=1.0, fine=3, **more):
    """A root, thick to nothing, never straight."""
    line, _ = through(pts, 0, fine)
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
laid = [t for t in (run[-1] * (i + .5) / count for i in range(count)) if min(abs(t - run[3]), abs(t - run[-4])) > .085]
for k, e_ in ((3, 1), (len(mouth_key) - 4, -1)):  # where it leaves the upright it springs from a stone, that fills what the bricks leave
    q = Vector(mouth_key[k])
    foot_, top_ = [min(abs(t - run[k]) for t in laid if (t - run[k]) * e_ * s > 0) - .0415 for s in (-1, 1)]
    da, db = (Vector(mouth_key[k - e_]) - q).normalized(), (Vector(mouth_key[k + e_]) - q).normalized()
    na, nb = [d if d.x * q.x > 0 else -d for d in (Vector((da.y, -da.x)), Vector((db.y, -db.x)))]
    m_ = (na + nb).normalized()
    ring = [q + da * foot_ + na * .003, q + m_ * .003, q + db * top_ + nb * .003, q + db * top_ + nb * .212, q + m_ * .212 / m_.dot(na), q + da * foot_ + na * .212]
    c = sum(ring, Vector((0, 0))) / 6
    arch_.loft([[tuple(mc + mn * (c + (p_ - c) * s).x + UP * (c + (p_ - c) * s).y - mt * z) for p_ in ring] for s, z in ((1, .002), (1, .066), (.94, .074))], "limestone", soft=False, colour="#f3e2c2")
for i in range(count):
    t = run[-1] * (i + .5) / count
    if t not in laid:
        [luck.random() for _ in range(3)]
        continue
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
    brick = In(arch_, tuple(c), (0, yaw_of(mt), turn_))  # its corners are worn on the side that shows
    front_z = math.copysign(.0425, -(brick.m.to_3x3() @ Vector((0, 0, 1))).dot(mt))
    ring = lambda k, z: [(x * (.03375 - k), y * (long_b / 2 - k), z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::1 if front_z > 0 else -1]
    brick.loft([ring(0, -front_z * .35), ring(0, front_z * .84), ring(.007, front_z)], "b_cotta", soft=False, colour=mix("#c06a42", "#8f5b40", luck.random() ** 1.3))
lath(arch_, m_out, [-mt] * len(m_out), .007, .185, .050, "limestone", away=mc + UP * 1.2, bevel=.004, colour="#dcc9a6")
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
        root(roots, [q, MOUTH.at(max(0, min(.99, sv[0] + e * .06)), sv[1] + luck.uniform(-.02, .02), .008), MOUTH.at(max(0, min(.99, sv[0] + e * .13)), sv[1] + luck.uniform(-.05, .05), .004)], rad * .36, seg=4, fine=2)
threads = r.part("rootlets", touch=dict(sounds=["rustle_0", "rustle_1"], volume=.25), lm=0, loose=True)
for i in range(11):  # hanging in the air, well over anybody's head
    s, v = luck.uniform(.15, .95), .5 + luck.uniform(-.16, .16)
    q, n_ = MOUTH.at(s, v), luck.uniform(.10, .30)
    root(threads, [q, q - UP * n_ * .5 + Vector((luck.uniform(-.03, .03), 0, luck.uniform(-.03, .03))), q - UP * n_ + Vector((luck.uniform(-.06, .06), 0, luck.uniform(-.06, .06)))], .0045, seg=4)

# Pegs: each is a pair of ears, and somebody's coat has holes in the hood to suit.
pegs = r.part("peg_rail", solid=False, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.4))
PV = MOUTH.up_to(1.58, right=False)
lath(pegs, [MOUTH.at(s, PV) for s in span(.17, .90, 8)], [MOUTH.normal(s, PV) for s in span(.17, .90, 8)], -.042, .042, .024, "b_oak", bevel=.006)
peg_at = {}
# The hat has the most air round it: in the corner by the arch the game took it for hidden.
for i, s in enumerate((.26, .505, .665, .82)):
    q, n_ = MOUTH.at(s, PV, .022), MOUTH.normal(s, PV)
    n_ = Vector((n_.x, 0, n_.z)).normalized()
    along_ = UP.cross(n_)
    pegs.tube([tuple(q), tuple(q + n_ * .045)], .010, "b_beam", 10)
    pegs.ball(.017, tuple(q + n_ * .052), "b_beam", (1, 1, 1), 12)
    for e in (-1, 1):
        ear(pegs, tuple(q + n_ * .052 + along_ * e * .006), tuple(q + n_ * .082 + along_ * e * .026 + UP * .062), tuple(n_), .020, .012, "b_beam", n=5, seg=6)
    peg_at[i] = (q + n_ * .046, yaw_of(n_), n_)


def garment(p, rings, mat, n=26, pleat=0, k=5):
    out = []
    for j, (y, x0, z0, a, b) in enumerate(rings):
        wave_ = pleat * min(1, j / 4)
        out.append([(x0 + math.cos(t) * a * (1 + wave_ * math.sin(k * t + 1)), y, z0 + math.copysign(abs(math.sin(t)) ** .8, math.sin(t)) * b * (1 + wave_ * 2 * math.sin(k * t + 1))) for t in (2 * math.pi * i / n for i in range(n))])
    p.loft(out, mat)


q, yw_, n_ = peg_at[0]
coat = r.part("coat", tuple(q), (0, yw_, 0), swing=dict(sounds=["cloth_0", "cloth_1"], volume=.3, stiffness=26, damping=1.5, push=30, limit=18), loose=True, turned=True, smooth_angle=60)
# It hangs by the loop in its collar, so there is nobody in the shoulders: they fall away, and all of it goes down in folds.
COAT = [(-.012, .046, .028, .020), (-.034, .060, .034, .022), (-.062, .094, .041, .024), (-.098, .132, .049, .028), (-.150, .156, .055, .031), (-.240, .163, .058, .033), (-.380, .162, .059, .035), (-.520, .170, .063, .036), (-.660, .184, .069, .038),
        (-.790, .198, .075, .039), (-.900, .210, .080, .040), (-.912, .207, .078, .040), (-.905, .198, .070, .040), (-.840, .180, .058, .040)]


def coat_at(a, y, out=0):
    """A point of it: a is 0 at one side and a quarter of the way round in front."""
    ys = [-q[0] for q in COAT[:11]]
    w, d, z0 = (float(np.interp(-y, ys, [q[k] for q in COAT[:11]])) for k in (1, 2, 3))
    deep = smooth((-y - .10) / .75)
    fold = deep * (.050 * math.sin(5 * a + 1.1 + 1.2 * y) + .036 * math.sin(8 * a + 2.6 - 1.7 * y) + .020 * math.sin(13 * a + .4)) * (1 - .75 * max(0, math.sin(a)) ** 6)
    fold += .020 * math.sin(3 * a + y * 21) * smooth((-y - .06) / .08) * (1 - deep)
    s = math.sin(a)
    return math.cos(a) * w * (1 + fold) + math.cos(a) * out, y, z0 + math.copysign(abs(s) ** .8, s) * d * (1 + 1.6 * fold) + s * out


def coat_front(x, y, out=.002):
    lo, hi = 0, math.pi
    for _ in range(22):
        a = (lo + hi) / 2
        lo, hi = (a, hi) if coat_at(a, y)[0] > x else (lo, a)
    q = coat_at(lo, y)
    return x, y, q[2] + out


rings_ = []
for j, (y, w, d, z0) in enumerate(COAT):
    k = (w / COAT[10][1], d / COAT[10][2]) if j > 10 else None
    ring = [coat_at(2 * math.pi * i / 28, y if j < 11 else -.900) for i in range(28)]
    rings_.append([(x * k[0], y, z0 + (z - z0) * k[1]) for x, _, z in ring] if k else ring)
coat.loft(rings_, "b_moss")
for e in (-1, 1):
    arm = [(.104, -.118, .029, .030), (.142, -.152, .031, .044), (.170, -.215, .035, .0475), (.182, -.300, .041, .0460), (.187, -.355, .046, .0475), (.186, -.390, .050, .0415), (.189, -.430, .056, .0465), (.192, -.510, .066, .0420), (.196, -.600, .078, .0460)]
    coat.tube([(e * x, y, z) for x, y, z, _ in arm], [q[3] for q in arm], "b_moss", _smooth=True, sides=11)
    cuff = In(coat, (e * .196, -.585, .0765), (-7, 0, 0))
    cuff.lathe([(.0400, .031), (.0535, .029), (.0545, -.018), (.0465, -.017), (.0450, .004), (0, .004)], (0, 0, 0), "b_moss", caps=False, sides=14)
    cuff.lathe([(.0546, .0225), (.0560, .0255), (.0525, .0300)], (0, 0, 0), "b_carrot", caps=False, sides=14)

    def lapel(u, v, e=e):
        """Folded back from the edge: broad where it is notched, to nothing at the first button."""
        y = -.043 - .231 * v
        inner = .036 * (1 - v) ** 1.1 + .001
        wide_ = (.050 + .016 * smooth((v - .16) / .06) - .072 * max(0, v - .22)) * min(1, (1.0 - v) / .10 + .06)
        x = inner + wide_ * u
        return coat_front(e * x, y - .012 * u * (v < .9), .0050 + .0075 * math.sin(math.pi * min(1, u * .9 + .1)) * (1 - .6 * v) * smooth(v / .25))
    coat.sheet(lapel, 2, 8, "b_moss", thick=.0035)
    for x0, x1, y0, y1, out in ((.062, .150, -.560, -.690, .0045), (.058, .154, -.545, -.592, .0095)):  # a pocket, and its flap
        coat.sheet(lambda u, v: coat_front(e * (x0 + (x1 - x0) * u), y0 + (y1 - y0) * v - .008 * u - (.007 * math.sin(math.pi * u) if out > .008 and v > .5 else 0), out + .0015 * math.sin(math.pi * u)), 3, 2, "b_moss", thick=.004)
coat.sheet(lambda u, v: coat_front((u - .5) * 2 * (.040 * (1 - v) + .003), -.052 - .215 * v, .0022), 4, 5, "b_carrot")  # its lining, where it is open
coat.sheet(lambda u, v: coat_front(-.019 + .036 * u, -.268 - .636 * v, .0050), 1, 9, "b_moss", thick=.005)  # one side laps over the other
coat.sheet(lambda u, v: (math.cos(2 * math.pi * u) * .047 * (1 - v), -.0112, .020 + math.sin(2 * math.pi * u) * .029 * (1 - v)), 12, 1, "b_carrot", colour="#7a5c50")  # down inside its neck
# A collar turned down all round the neck, open in front.
roll_ = [(.046, .029, -.030), (.049, .032, -.010), (.054, .036, -.0015), (.061, .042, -.006), (.073, .050, -.030), (.079, .054, -.048)]


def collar(u, v):
    a = math.pi / 2 + .36 + u * (2 * math.pi - .72)
    k = v * (len(roll_) - 1)
    i = min(int(k), len(roll_) - 2)
    w, d, y = (roll_[i][n] + (roll_[i + 1][n] - roll_[i][n]) * (k - i) for n in range(3))
    return math.cos(a) * w, y - .016 * max(0, math.sin(a)) ** 3, .021 + math.sin(a) * d * (1.0 if math.sin(a) > 0 else .80)


coat.sheet(collar, 12, 4, "b_moss", thick=.0035)
coat.curve([(-.017, -.022, -.004), (-.0135, .002, -.014), (0, .0125, -.016), (.0135, .002, -.014), (.017, -.022, -.004)], .0024, "b_carrot", None, 2, sides=4)
for i in range(4):
    q = coat_front(0, -.292 - i * .140, .0062)
    coat.lathe([(.0128, .0000), (.0130, .0038), (.0108, .0050), (0, .0036)], q, "b_oak", rot=(86, 0, 0), sides=12)
    coat.box((.0095, .0014, .0010), (q[0], q[1], q[2] + .0044), "ink", bevel=0)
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
q, yw_, n_ = peg_at[1]
hat_ = r.part("straw_hat", tuple(q + n_ * .012 + UP * .03), (0, yw_, 0), grab=dict(name="Hat, with room for ears", mass=.15, sounds=["rustle_0"], volume=.3), loose=True, turned=True, smooth_angle=50)


def straw(p, m, many=17):
    """Plaited straw, sewn round and round with each round lying over the last, a second skin inside it, and two bound slots in the brim,
    close by the crown, for whoever needs them. m: where on p it is."""
    edge = [(0, .1150), (.024, .1145), (.046, .1120), (.066, .1060), (.080, .0950), (.0880, .0790), (.0915, .0580), (.0936, .0350), (.0962, .0185), (.1015, .0085), (.113, .0045), (.136, .0025), (.160, .0035), (.177, .0075), (.190, .0145)]
    line, _ = through([(x, y, 0) for x, y in edge], 0, 5)
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)
    long_, turn_ = run[-1], m.to_3x3()
    at = lambda t: Vector((float(np.interp(t, run, [q.x for q in line])), float(np.interp(t, run, [q.y for q in line]))))
    out_ = lambda t: (lambda d: Vector((-d.y, d.x)).normalized())(at(min(long_, t + .002)) - at(max(0, t - .002)))
    wide = long_ / many
    brim = next(k for k in range(many) if at((k + 1) * wide).x > .1005)
    slot = (brim + 1, brim + 2)

    def on_it(t, a, off):
        c = at(t) + out_(t) * off
        return m @ Vector((math.cos(a) * c.x, c.y, math.sin(a) * c.x))

    def rounds(t0, t1, n, off0, off1, way, gap=False):
        turns = max(1, round(2 * math.pi * at((t0 + t1) / 2).x / (wide * 16) * 32)) / 32
        faces = []
        for i in range(n):
            if gap and (i + 1) % (n // 2) < 2:
                continue
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            u, w = i / n * turns, (i + 1) / n * turns
            faces.append(((on_it(t0, a, off0), on_it(t1, a, off1), on_it(t1, b, off1), on_it(t0, b, off0)), (cell("braid", u, 0), cell("braid", u, 1), cell("braid", w, 1), cell("braid", w, 0))))
        mid = lambda q: (lambda c: turn_ @ ((UP if c.xz.length > .1005 or c.y > .104 else Vector((c.x, .03 + .6 * max(0, c.y - .07), c.z))) * way))(back_to @ q)
        pieced(p, faces, "b_pantry", mid, colour=(lambda c: "#fff3da" if (back_to @ Vector(c)).y > .02 else "#ffffff") if way > 0 else "#b9a888")
    back_to = m.inverted()
    for k in range(many):  # each a little way under the one before it
        n = 32 if k >= brim else max(10, min(30, 2 * round(math.pi * at((k + 1) * wide).x / .0190)))
        rounds(max(1e-4, (k - .22) * wide), (k + 1) * wide, n, -.0006, .0013, 1, k in slot)
    top_, crease = (slot[0] * wide, brim * wide)
    for t0, t1, n, gap in ((1e-4, crease * .30, 12, 0), (crease * .30, crease * .56, 16, 0), (crease * .56, crease, 18, 0), (crease, top_, 32, 0), (top_, top_ + 2 * wide, 32, 1), (top_ + 2 * wide, long_, 32, 0)):
        rounds(max(1e-4, t0 - .4 * wide), t1, n, -.0021, -.0026, -1, gap)  # each a little way behind the last, or light comes in between
    p.tube([tuple(on_it(long_, 2 * math.pi * i / 32, -.0006)) for i in range(33)], .0030, "b_straw", _smooth=True, sides=4, colour="#e8c684")
    for s in (0, math.pi):
        a0, t0, t1 = 2 * math.pi / 32, top_, top_ + 2 * wide
        ring = [(t0, -.9), (t0, 0), (t0, .9), (t0 + .10 * (t1 - t0), 1), (t0 + .5 * (t1 - t0), 1), (t1 - .10 * (t1 - t0), 1), (t1, .9), (t1, 0), (t1, -.9), (t1 - .10 * (t1 - t0), -1), (t0 + .5 * (t1 - t0), -1), (t0 + .10 * (t1 - t0), -1)]
        ring = [tuple(on_it(t, s + a * a0, -.0007)) for t, a in ring]
        p.tube([*ring, ring[0]], .0031, "b_carrot", _smooth=True, sides=6)


hm_ = place((0, -.045, .014), (78, 0, 0))
straw(hat_, hm_)
band_ = In(hat_, (0, -.045, .014), (78, 0, 0))
band_.lathe([(.0965, .0150), (.0995, .0165), (.0982, .0300), (.0963, .0440), (.0930, .0455)], (0, 0, 0), "b_carrot", caps=False, sides=36)
for s, tall_ in ((-1, .020), (1, .017)):  # tied at the side, and cut off short
    b_ = In(band_, (.0985 * math.cos(-1.05), .0300, .0985 * math.sin(-1.05)), (0, 90 + 60, 0))
    b_.loft([oval((s * x, 0, z), (0, h, 0), (0, 0, d), 8, .8) for x, z, h, d in ((.002, .004, .0050, .0030), (.012, .010, .0090, .0052), (.026, .011, .0120, .0060), (.033, .007, .0100, .0040), (.036, .003, .0050, .0015))], "b_carrot")
b_.ball(.0070, (0, 0, .0055), "b_carrot", (.85, 1.1, .8), sides=8)
q, yw_, n_ = peg_at[3]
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
stand_.lathe([(0, .002), (.095, .002), (.100, 0), (.112, .010), (.128, .10), (.132, .22), (.122, .33), (.112, .39), (.118, .412), (.124, .420), (.118, .426), (.106, .418), (.104, .39), (.116, .32), (.124, .21), (.118, .10), (.098, .022), (0, .020)], (0, 0, 0), "b_china", 22, colour=lambda co: "#cfd9d6" if co.y < .30 else "#5f8190")
stand_.curve([(-.05, .021, .02), (-.075, .45, .03), (-.080, .80, .030), (-.080, .90, .03), (-.050, .955, .03), (-.005, .935, .03), (.002, .895, .03)], [.010, .011, .0115, .012, .0125, .012, .011], "b_beam", 9)
stand_.curve([(.045, .021, -.02), (.070, .50, -.035), (.052, .75, -.030), (.075, 1.02, -.040)], [.011, .012, .013, .016], "bark", 9)
stand_.tube([(.035, .09, .035), (.05, .25, .058), (.058, .45, .073), (.063, .66, .080)], [.010, .034, .030, .010], "b_carrot", 12, _smooth=True)
stand_.curve([(.063, .64, .080), (.066, .78, .084), (.066, .85, .084), (.092, .885, .084), (.118, .855, .084)], .0085, "b_oak", 8)
bx, byaw = by(MOUTH, .52, True, 0, .20)
boots = r.part("boots", tuple(bx), (0, byaw, 0), touch=dict(sounds=["thud_1"], volume=.3), lm=0, smooth_angle=55)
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
ash_(r, (RX, 0, RZ), .5, 44, "hare_rug_ash", wood=False)

# == the kitchen =========================================================================================================================================================
r.mat("b_enamel", "#ece2c8", gloss=.78)
r.mat("b_green_in", "#5d7a68", tex="veneer", tile=.9, gloss=.25, relief=False)
r.mat("b_block", "#edd5ac", tex="veneer", tile=.55, gloss=.38, relief=False)
r.mat("b_oven", "#201c1a", gloss=.35)
r.mat("b_paper", (2.3, 2.3, 2.3), tex="cloth", tile=.35, gloss=.08)  # As with the books: the cloth in the picture is a mid grey.
r.mat("b_crumb", "#ffffff", tex="crumb", tile=.085, gloss=.05, wrap=.6, relief=1.2)  # what is inside bread and cake
r.mat("b_wax", "#ffffff", gloss=.45)
r.mat("b_cast", "#26272a", gloss=.42, metal=.55)
r.mat("b_ice", "#e2f3f8", tex="snow", tile=.35, gloss=.93)
r.mat("b_veg", tex="burrow_veg_x", gloss=.25, relief=False)
r.mat("b_coffee", "#2a140a", gloss=.8)
r.mat("b_jam", "#ffffff", glow="#ffffff", power=.28, gloss=.85)  # the colour is each jam's own, and so is the light that gets through it
# What a pan does to food. True makes the cooked and the burnt looks as well, which start hidden, and gives the raw ones their
# cook=...; False leaves all of it as it comes, to be carried about and in part eaten.
COOK = True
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
    p._take(b, "b_veg", Matrix(), uv="keep", soft_to=75, colour=colour)


def finer(kind, tris):
    """A scan with its corners taken off: made round, and then cut down again to as many triangles as it is worth."""
    d, me = VEG[kind], bpy.data.meshes.new("finer")
    me.from_pydata(d["co"], [], d["faces"])
    layer = me.uv_layers.new(name="UVMap")
    for g, uv in zip(me.polygons, d["uv"]):
        for l, c in zip(g.loop_indices, uv):
            layer.data[l].uv = c
    ob = bpy.data.objects.new("finer", me)
    bpy.context.scene.collection.objects.link(ob)
    s = ob.modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = 2
    s.uv_smooth = "PRESERVE_BOUNDARIES"
    ob.modifiers.new("t", "TRIANGULATE")
    many = sum(len(g) for g in d["faces"]) * 8
    ob.modifiers.new("d", "DECIMATE").ratio = min(1, tris / many)
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    co = [v.co.copy() for v in done.vertices]
    far = lambda pts, i: (min(q[i] for q in pts), max(q[i] for q in pts))
    fit = [(far(d["co"], i), far(co, i)) for i in range(3)]  # rounding has made it smaller
    co = [[a + (q[i] - c) * (b - a) / (e - c) for i, ((a, b), (c, e)) in enumerate(fit)] for q in co]
    uv = done.uv_layers[0].data
    VEG[kind + "_fine"] = dict(co=co, faces=[list(g.vertices) for g in done.polygons], uv=[[tuple(uv[l].uv) for l in g.loop_indices] for g in done.polygons])
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.meshes.remove(done)


for kind_, tris_ in (("cabbage", 640), ("potato", 340)):
    finer(kind_, tris_)


def turnip(p, at, rot, seed=0):
    """White, purple where the sun got at it, with a tail and the stumps of its leaves."""
    q, luck = In(p, at, rot), random.Random(seed)
    lump = lambda a, j, x, y: (lambda w: (math.cos(a) * w, y + .0016 * math.sin(2 * a + seed) * (y > .01), math.sin(a) * w))(x * (1 + .030 * math.sin(2 * a + seed) + .016 * math.sin(5 * a + 1 + seed)))
    spun(q, [(0, -.0490), (.0034, -.0480), (.0078, -.0425), (.0200, -.0355), (.0345, -.0235), (.0435, -.0090), (.0465, .0060), (.0425, .0205), (.0320, .0295), (.0190, .0322), (.0100, .0300), (0, .0300)], 20, "turnip", shape=lump)
    q.tube([(0, -.0440, 0), (.001, -.0560, .001), (.005, -.0690, .002), (.0040, -.0800, .0075), (.0100, -.0890, .0090)], [.0044, .0027, .0018, .0012, .0006], "b_wax", None, _smooth=True, sides=5, colour="#e6d6b4")
    for i in range(7):
        a, k = i * 2.4 + seed, .0034 * math.sqrt(i)
        x, z, h = math.cos(a) * k, math.sin(a) * k, luck.uniform(.008, .021)
        c = mix("#8fa457", "#8a4a68", luck.uniform(.1, .8))
        q.tube([(x, .0285, z), (x * 1.35, .031 + h * .5, z * 1.35), (x * 1.9, .031 + h, z * 1.9)], [.0031, .0026, .0024], "b_wax", None, _smooth=True, sides=5, colour=lambda co, c=c, h=h: mix(c, "#dfe0a8", smooth(((q.m.inverted() @ co).y - .031 - h * .55) / (h * .45))))


def onion(p, at, rot, s=1.0, n=20, seed=0):
    """In its skins: a beard of roots below, and above a neck that dried and was twisted shut."""
    q = In(p, at, rot)
    rows = [(0, -.0368), (.0060, -.0372), (.0155, -.0345), (.0268, -.0275), (.0355, -.0180), (.0405, -.0065), (.0414, .0050), (.0383, .0155), (.0310, .0248), (.0205, .0318), (.0115, .0375), (.0070, .0460), (.0062, .0560), (.0084, .0640), (0, .0600)]
    rows = rows if n > 16 else [rows[i] for i in (0, 2, 4, 5, 6, 7, 8, 10, 12, 13, 14)]

    def shape(a, j, x, y):
        up_ = smooth((y - .030) / .02)
        w = x * s * (1 + .016 * math.sin(2 * a + seed) + .010 * math.sin(7 * a) + up_ * .20 * math.sin(3 * a + y * 90))
        return math.cos(a) * w + up_ * .0035 * s * math.sin(y * 70 + seed), y * s + up_ * .0030 * math.sin(3 * a + seed) * (y > .06), math.sin(a) * w + up_ * .003 * s * math.cos(y * 55)
    spun(q, rows, n, "onion", shape=shape)
    for i in range(7 if n > 16 else 3):
        a, k = i * 2.4, .0021 * math.sqrt(i) * s
        q.tube([(math.cos(a) * k, -.0360 * s, math.sin(a) * k), (math.cos(a) * k * 2.4, -.0415 * s, math.sin(a) * k * 2.4), (math.cos(a) * k * 3 + .002, (-.0450 - .0012 * (i % 3)) * s, math.sin(a) * k * 3.4)], [.0009, .0007, .0004], "b_wax", None, caps=False, _smooth=True, sides=3, colour="#c9ad7c")


def garlic(p, at, rot, s=1.0, seed=0):
    """A bulb of it: five cloves under one paper."""
    def shape(a, j, x, y):
        w = x * s * (1 - .15 * (1 - abs(math.sin(2.5 * a))) ** 2 * smooth((y + .021) / .008) * smooth((.022 - y) / .012))
        return math.cos(a) * w, y * s, math.sin(a) * w
    spun(In(p, at, rot), [(0, -.0188), (.0070, -.0195), (.0190, -.0170), (.0255, -.0060), (.0245, .0060), (.0165, .0160), (.0072, .0240), (.0044, .0460)], 12, "garlic", shape=shape, soft=60)


def egg(p, colour, n=17):
    """Blunt at one end, where the air is."""
    rows = [(.0214 * math.sin(math.radians(a)) * (1 + .15 * math.cos(math.radians(a))), -.029 * math.cos(math.radians(a))) for a in ((0, 16, 35, 55, 76, 97, 118, 139, 160, 180) if n > 14 else (0, 22, 50, 80, 110, 145, 180))]
    spun(p, rows, n, "shell", rot=(90, 0, 0), colour=colour)


def clutch(a, up=0):
    """Where an egg lies in a bowl with others: three on the bottom that lean on each other, and more in the hollows between."""
    return Vector((math.cos(math.radians(a)) * (.031 if up else .029), .0217 + .036 * up, math.sin(math.radians(a)) * (.031 if up else .029))), -a


def cooked(name, at, rot, raw, done, burnt, takes=12, burns=25, sound="loop_fry", edible=True, **words):
    """A thing that changes over heat. raw, done and burnt each draw it on the part they are given, all three from the same spot."""
    p = r.part(name, at, rot, loose=True, turned=True, **words)
    raw(p)
    if COOK:
        looks = []
        for tail, make in (("done", done), ("burnt", burnt)):
            q = r.part(f"{p.name}_{tail}", at, rot, loose=True, turned=True, finest=r.finest / 3, **{k: v for k, v in words.items() if k == "smooth_angle"})
            make(q)
            looks.append(q.name)
        p.rig["cook"] = dict(done=looks[0], burnt=looks[1], takes=takes, burns=burns, sound=sound, **(dict(edible=True) if edible else {}))
    return p


def seared(base, dark, much=.4, fine=38):
    """A colour with another one on it in patches, as a pan leaves it."""
    return lambda c: mix(base, dark, smooth(much + .95 * noise.noise(Vector(c) * fine)))


def recentre(p):
    """Puts a part's own origin in the middle of it, where a hand would have it."""
    lo, hi = (Vector([k(v.co[i] for v in p.bm.verts) for i in range(3)]) for k in (min, max))
    c = (lo + hi) / 2
    for v in p.bm.verts:
        v.co -= c
    p.at = [round(q, 4) for q in place(p.at, p.rot) @ c]
    return p


def tops(p, at, rot, s=1.0, n=5, rng_=None, pairs=3):
    """The green end of a carrot: stalks that come out of one crown and hang over, each with leaflets on both sides and one at its end."""
    rng_ = rng_ or own
    luck = random.Random(int(rng_.random() * 1e6))
    for _ in range(2 * n - 1):
        rng_.random()
    m = place(at, rot)
    for i in range(n):
        long_, a, lean = .165 * s * luck.uniform(.78, 1.12), i * 2.4 + luck.uniform(-.3, .3), luck.uniform(.16, .48)
        way, off = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean))), Vector((math.cos(a), math.sin(a), 0)) * .0035 * (i > 0)
        fall = m.to_3x3().inverted() @ UP * -.30
        line = lambda t: m @ (off + (way * t + (fall + Vector((math.cos(a), math.sin(a), 0)) * .12) * t * t) * long_)
        flora._twig(p, [tuple(line(t)) for t in (0, .3, .6, .92)], [.0019 * s, .0015 * s, .0012 * s, .0007 * s], "b_leaf", "#7f9c45", 3, sway=.12)

        def leaflet(t, side, size):
            q, d = line(t), (line(t + .04) - line(t - .04)).normalized()
            up_ = (m.to_3x3() @ way.orthogonal()).normalized() if abs(d.dot(UP)) > .95 else (UP - d * d.dot(UP)).normalized()
            across = up_.cross(d)
            z = (d * (.62 if side else 1) + across * side * .85 + up_ * luck.uniform(-.10, .38)).normalized()
            x = (up_ + across * luck.uniform(-.5, .5)).cross(z).normalized()
            w = Matrix((x, z.cross(x), z)).transposed().to_4x4()
            c = mix("#36702a", "#5f9038", luck.random())
            flora.leaf(p, tuple(q), euler(w), size, size * .62, "b_leaf", c, bend=.22, fold=.30, tip=mix(c, "#a5c45c", .7), sway=.25, nu=2, nv=2, cell=flora.FERN)
        for k in range(pairs):
            t = .36 + .50 * k / pairs
            for side in (-1, 1):
                leaflet(t + .03 * side, side, long_ * (.52 - .20 * k / pairs))
        leaflet(.84, 0, long_ * .40)


def board_(p, outline, y, t, mat, way, ease=.0045):
    """A thick board, y at its top, with its upper edge eased. outline: (x, z). way: which way its grain goes."""
    ring, way = [Vector(q) for q in outline], Vector(way).normalized()
    uv = lambda q: (q.dot(Vector((-way.y, way.x))), q.dot(way))
    n, plain_ = len(ring), [tuple(q) for q in ring]
    outs = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n_ = Vector((b.y - a.y, a.x - b.x)).normalized()
        outs.append(-n_ if inside((a + b) / 2 + n_ * .002, plain_) else n_)
    top = []
    for i, q in enumerate(ring):
        m_ = (outs[i - 1] + outs[i]).normalized()
        top.append(q - m_ * ease / max(.4, m_.dot(outs[i])))
    for r_, yy, up_ in ((top, y, 1), (ring, y - t, -1)):
        vs, fs = cut([tuple(q) for q in r_], [])
        take(p, [(q.x, yy, q.y) for q in vs], fs, mat, [uv(q) for q in vs], lambda q, up_=up_: UP * up_)
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = ring[i], ring[j], top[j], top[i]
        long_ = lambda q: q.dot((b - a).normalized())
        pts = [(a.x, y - t, a.y), (b.x, y - t, b.y), (b.x, y - ease, b.y), (a.x, y - ease, a.y), (c.x, y, c.y), (d.x, y, d.y)]
        take(p, pts, [(0, 1, 2, 3), (3, 2, 4, 5)], mat, [(0, long_(a)), (0, long_(b)), (t, long_(b)), (t, long_(a)), (t + .006, long_(c)), (t + .006, long_(d))], lambda q, n_=outs[i]: Vector((n_.x, .3, n_.y)))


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
# Two lengths of it, mitred there, so that the grain follows each.
outline = [xz(q) for q in eb] + [xz(corner)] + [xz(q) for q in ef[::-1] if (END.inverted() @ q).z > DEEP + .08]
outline2 = [xz(eb[-1]), xz(end(left_l, 0, -.02)), xz(end(left_l + .04, 0, .30)), xz(end(left_l + .055, 0, DEEP)), xz(end(SW, 0, DEEP)), xz(end(SW, 0, .10)), xz(end(-SW, 0, .10)), xz(end(-SW, 0, DEEP)), xz(corner)]
counter = r.part("worktops", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.25))
board_(counter, outline, TOP, .038, "b_block", xz(ef[-1] - ef[0]))
board_(counter, outline2, TOP, .038, "b_block", xz(end(1, 0, 0) - end(0, 0, 0)))
AB = [by(GALLEY, s, True, .88, -.02)[0] for s in span(.300, .409, 3)] + [by(GALLEY, s, True, 0, DEEP)[0] for s in (.409, .300)]
board_(counter, [xz(q) for q in AB], TOP, .038, "b_block", xz(AB[4] - AB[5]))
units = r.part("cupboards", solid=True)
stores = r.part("stores", finest=.046, loose=True)  # what is in them and stays there
RUNS = {}
OPENS = dict(sound="wood_1", shuts="wood_0", seconds=.6)


def leaf(p, x, y, w, h, z, yaw, ks, name="cupboard_door", mat="b_green", up=.075, frame=.058, turn=94, **more):
    """A door that opens, in the measure of p, where front() would have drawn it. ks: which side its knob is on."""
    hung = x - ks * w / 2
    d = r.part(name, p.q(hung, y, z + .020), (0, yaw, 0), hinge=dict(open=-turn * ks, axis="y", text="Open", **{**OPENS, **more}), turned=True, loose=True)
    front(In(d), ks * w / 2, 0, w, h, -.020, mat, (ks * (w / 2 - .038), h - up) if up else None, frame)
    return d


def pull(p, x, y, w, h, z, yaw, deep, knobs=(0,), frame=.032, name="drawer"):
    """A drawer, and an In of its inside: middle of the bottom at the front, z going back is less than 0."""
    d = r.part(name, p.q(x, y + h / 2, z), (0, yaw, 0), hinge=dict(slide=[0, 0, round(.56 * deep, 3)], seconds=.5, text="Open", sound="Burrow/drawer_open", shuts="Burrow/drawer_shut"), turned=True, loose=True)
    q = In(d, (0, -h / 2, 0))
    front(q, 0, 0, w, h, 0, "b_green", None, frame)
    for k in knobs:
        knob(q, (k, h / 2, .012 if len(knobs) == 1 else .010), k=1.1)
    in_ = w - .075
    for s in (-1, 1):
        q.box((.011, h - .050, deep), (s * in_ / 2, .016 + (h - .050) / 2, -deep / 2), "b_block", bevel=0)
    q.box((in_, h - .055, .011), (0, .016 + (h - .055) / 2, -deep + .006), "b_block", bevel=0)
    q.box((in_, .007, deep), (0, .020, -deep / 2), "b_block", bevel=0)
    return In(q, (0, .0238, 0)), in_ - .014


def seen_from(m):
    """The world, measured from m: for parts that go with something and are not part of it."""
    p = In(units)
    p.m = m
    return p


def run_of(name, a, b, doors, deep=.55, opens=True):
    """Cupboards from a to b, both on the line of their fronts, facing left of the way from a to b."""
    w = (b - a).length
    way = (b - a).normalized()
    out = Vector((-way.z, 0, way.x))
    if out.dot(GALLEY.frame(.6)[0] - a) < 0:
        out = -out
    m = Matrix((UP.cross(out), UP, out)).transposed().to_4x4()
    m.translation = (a + b) / 2
    p, yaw = seen_from(m), yaw_of(out)
    p.box((w - .044, .10, .016), (0, .05, -.055), "b_dark", bevel=0)
    p.box((w - .044, .022, .055), (0, .111, -.028), "b_green_in", bevel=0)
    for s in (-1, 1):
        p.box((.020, TOP - .040, deep), (s * (w / 2 - .010), (TOP - .040) / 2, -deep / 2 - .002), "b_green", bevel=0)
    each = w / doors
    if not opens:
        p.box((w - .044, TOP - .038 - .10, .020), (0, (TOP - .038 + .10) / 2, -.012), "b_green_in", bevel=0)
        for i in range(doors):
            front(p, (i + .5) * each - w / 2, .125, each - .010, .725, -.002, "b_green")
        return m
    # A bottom, a shelf, a back, and boards between, since they open.
    for y, d0 in ((.120, .030), (.400, .150), (.690, .030)):
        p.box((w - .044, .014, deep - d0 - .012), (0, y, -(deep + d0 - .012) / 2), "b_green_in", bevel=0)
    p.box((w - .044, .740, .010), (0, .490, -deep + .012), "b_green_in", bevel=0)
    for i in range(1, doors):
        p.box((.020, .745, deep - .040), (i * each - w / 2, .4925, -deep / 2 - .008), "b_green_in", bevel=0)
    xs = [(i + .5) * each - w / 2 for i in range(doors)]
    into = []
    for i, x in enumerate(xs):
        into.append(pull(p, x, .700, each - .010, .150, -.002, yaw, deep - .10))
        leaf(p, x, .125, each - .010, .560, -.002, yaw, 1 if i % 2 else -1)
    RUNS[name] = p, xs, each, into
    return m


def in_run(name, i, x, level, z):
    """A place on the shelf of a cupboard: 0 is its bottom. x is from its middle, z how far in."""
    p, xs, each, _ = RUNS[name]
    return p.q(xs[i] + x, (.1275, .4075)[level], -z)


inset = lambda q, d: q + d * .035
run_of("right", inset(ef[0], (by(GALLEY, E0, True, 0, 0)[0] - ef[0]).normalized()), inset(corner, (by(GALLEY, .9, True, 0, 0)[0] - corner).normalized()), 3)
run_of("sink", end(SW + .012, 0, DEEP - .035), end(1.88, 0, DEEP - .035), 3)
run_of("corner", end(-SW - .012, 0, DEEP - .035), end((END.inverted() @ corner).x + .02, 0, DEEP - .035), 2, opens=False)
cx_ = (END.inverted() @ corner).x  # a post where the two runs meet
units.box((.075, TOP - .04, .075), tuple(end(cx_ + .012, (TOP - .04) / 2, DEEP - .062)), "b_green", (0, yaw_of(-PT), 0), bevel=.004)
a_, b_ = AB[5], AB[4]
run_of("left", inset(a_, (AB[0] - a_).normalized()), inset(b_, (AB[3] - b_).normalized()), 1)

# A stone sink, deep enough to bath a leveret, and a brass tap that has never quite shut. Turn it and it runs.
sink = r.part("sink", tuple(PC), (0, yaw_of(-PT), 0), solid=True, touch=dict(sounds=["china_0"], volume=.3))
SY = TOP - .008
rr_ = lambda w, z0, z1, y, e=.16: [(x, y, (z0 + z1) / 2 + z) for x, _, z in (tuple(q) for q in oval((0, 0, 0), (w, 0, 0), (0, 0, (z1 - z0) / 2), 32, e))]
sink.loft([rr_(SW - .004, .112, .655, SY - .245), rr_(SW - .002, .110, .658, SY - .235), rr_(SW - .002, .110, .658, SY - .006), rr_(SW - .008, .116, .652, SY), rr_(SW - .034, .142, .626, SY), rr_(SW - .040, .148, .620, SY - .006), rr_(SW - .050, .160, .608, SY - .185), rr_(SW - .10, .21, .56, SY - .200, .3), rr_(.03, .37, .43, SY - .203, 1.0)], "b_enamel", soft=False)
sink.lathe([(.030, 0), (.034, .003), (.024, .004), (.020, .001), (0, .001)], (0, SY - .2025, .40), "brass", 20)
sink.box((2 * SW, .10, .016), (0, .05, DEEP - .09), "b_dark", bevel=0)
sink.box((2 * SW - .03, .014, .45), (0, .117, DEEP - .27), "b_green_in", bevel=0)
sink.box((2 * SW - .03, .53, .012), (0, .385, .115), "b_green_in", bevel=0)
for s in (-1, 1):
    sink.box((.014, .53, .45), (s * (SW - .010), .385, DEEP - .27), "b_green_in", bevel=0)
    leaf(seen_from(END), s * .158, .125, .306, .50, DEEP - .037, yaw_of(-PT), -s, "sink_door", up=.08, frame=.05)
# What it runs away by.
sink.curve([(0, SY - .243, .40), (0, .50, .40), (0, .435, .385), (0, .405, .345), (0, .440, .305), (0, .490, .290), (0, .475, .22), (0, .455, .12)], .019, "brass_dull", 10, 3)
sink.lathe([(.027, 0), (.027, .030), (.020, .034)], (0, SY - .280, .40), "brass_dull", 12)
taps = r.part("tap", tuple(end(0, TOP, .055)), (0, yaw_of(-PT), 0), toggle=dict(shows=["tap_runs"], everyone=True, text="Turn the tap", sound="tap_turns"))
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
FALL = TOP + .206 - (SY - .075)
stream = r.part("tap_runs", tuple(end(0, SY - .075, .235)), (0, yaw_of(-PT), 0), loose=True, sender=dict(tags=["Water", "Wet"], size=[.06, FALL, .06], at_local=[0, FALL / 2, 0]),
                sound=dict(clip="loop_pour", volume=.35, reach=6, near=.6), bits=dict(of="rain", size=[.03, .10, .03], rate=26))
stream.lathe([(.0125, 0), (.0075, .012), (.0058, .05), (.0062, .16), (.0072, .25), (.0085, FALL)], (0, 0, 0), "glass_clear", 10, caps=False, wobble=.12)
stream.lathe([(.046, .001), (.030, .004), (.014, .006)], (0, 0, 0), "glass_clear", 14, caps=False, wobble=.25)
r.spot("bits", tuple(end(0, SY - .075 + FALL / 2, .235)), name="drip", of="rain", size=[.003, FALL, .003], rate=.6)

# Tiles behind all of it: plain ones mostly, then a hare.
back_ = r.part("splashback")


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
for x, w in ((-RW / 2 + .035, .07), (.070, .12), (RW / 2 - .026, .052)):
    rg.box((w, .734, dd), (x, .09 + .367, zc), "b_enamel", bevel=.008)
rg.box((RW - .018, .10, dd - .008), (0, .09 + .05, zc), "b_enamel", bevel=.006)
rg.box((RW - .018, .19, dd - .008), (0, .735, zc), "b_enamel", bevel=.006)
rg.box((RW - .03, .74, .012), (0, .46, RD0 + .02), "b_oven", bevel=0)
# Two more doors on the right: the fire that keeps all of it hot, and somewhere to warm the plates.
for y, h in ((.196, .012), (.398, .024), (.640, .010)):
    rg.box((.312, h, dd - .010), (.275, y, zc), "b_oven", bevel=0)
for x in (.107, .443):
    rg.box((.024, .46, dd - .004), (x, .42, zc), "b_oven", bevel=0)
rg.box((.32, .46, .010), (.275, .42, RD1 - .40), "b_oven", bevel=0)
# A bed of coals on a grate, dull on top and bright in the cracks, held in by three bars.
for i in range(17):
    a, big = i * 2.4, .023 + .007 * (i * 7 % 5) / 4
    coal(rg, big, (.275 + math.cos(a) * .031 * math.sqrt(i), .426 + .010 * (i % 3) - .0012 * i, RD1 - .195 + math.sin(a) * .023 * math.sqrt(i)), i + 60)
for k in range(9):
    rg.box((.010, .012, .22), (.155 + .030 * k, .414, RD1 - .19), "iron", bevel=0)
for y in (.428, .448, .468):
    rg.tube([(.125, y, RD1 - .078), (.425, y, RD1 - .078)], .0042, "iron", 6)
for i in range(3):
    rg.lathe([(.060, 0), (.066, .003), (.108, .016), (.105, .018), (.062, .007), (0, .006)], (.275, .203 + .009 * i, RD1 - .19), "b_china", 18, caps=False, colour=("#e9e2cf", "#a9bda0", "#e9e2cf")[i])
OX, OW, OY, OH = -.200, .40, .190, .450
for y in (OY + .15, OY + .30):
    for k in range(9):
        rg.tube([(OX - OW / 2 + .02 + k * (OW - .04) / 8, y, RD0 + .06), (OX - OW / 2 + .02 + k * (OW - .04) / 8, y, RD1 - .09)], .0028, "steel", 5)
    for z in (RD0 + .06, RD1 - .09):
        rg.tube([(OX - OW / 2 - .01, y, z), (OX + OW / 2 + .01, y, z)], .0038, "steel", 6)
for x in (OX - OW / 2 - .010, OX + OW / 2 - .002):
    rg.box((.008, .46, dd - .03), (x + .006, .42, zc), "b_oven", bevel=0)
rg.box((OW + .02, .006, dd - .03), (OX, OY + .004, zc), "b_oven", bevel=0)
rg.box((OW + .02, .006, dd - .03), (OX, OY + OH - .001, zc), "b_oven", bevel=0)
# The top: black, with a bright edge, a back to stop things going down behind, and three rings.
HOB = .895
rg.box((RW + .02, .036, RD1 - RD0 + .012), (0, HOB - .018, (RD0 + RD1) / 2), "b_oven", bevel=.010, segments=2)
rg.box((RW + .024, .012, .010), (0, HOB - .022, RD1 + .004), "brass", bevel=.003)
rg.box((RW, .30, .026), (0, HOB + .14, RD0 + .018), "b_enamel", bevel=.010)
rg.box((RW + .03, .022, .15), (0, HOB + .295, RD0 + .072), "b_enamel", bevel=.007)
RINGS = ((-.29, .44), (.04, .30), (.31, .46))
for x, z in RINGS:
    rg.lathe([(.108, 0), (.112, .004), (.100, .009), (.090, .006), (.070, .006), (.064, .013), (.048, .020), (0, .024)], (x, HOB, z), "iron", 26)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        rg.box((.090, .014, .010), (x + math.cos(a) * .072, HOB + .030, z + math.sin(a) * .072), "iron", (0, -45 - 90 * k, 0), bevel=.003)
        rg.box((.010, .030, .010), (x + math.cos(a) * .110, HOB + .018, z + math.sin(a) * .110), "iron", (0, -45 - 90 * k, 0), bevel=.003)
# A rail to hang the cloth on, taps for the rings, and the little door with the fire behind it.
rg.tube([(-RW / 2 + .03, .79, RD1 + .035), (RW / 2 - .03, .79, RD1 + .035)], .0105, "brass", 12, ends="round")
for x in (-RW / 2 + .07, RW / 2 - .07):
    rg.tube([(x, .79, RD1 + .035), (x, .79, RD1 - .055)], .0085, "brass", 9)
for x, z, w, d in ((0, RD1 + .0005, RW + .012, .013), (0, RD0 + .038, RW + .012, .013), (-RW / 2, (RD0 + RD1) / 2, .013, RD1 - RD0 - .012), (RW / 2, (RD0 + RD1) / 2, .013, RD1 - RD0 - .012)):  # a lip round the top, for what boils over
    rg.box((w, .014, d), (x, HOB + .004, z), "b_oven", bevel=.004)
for i, x in enumerate((-.12, .0, .12)):
    rg.lathe([(.031, 0), (.031, .003), (.026, .006), (.018, .006)], (x * 1.6 + .02, .715, RD1 - .052), "brass", 20, (90, 0, 0), caps=False)
    rg.box((.0075, .032, .011), (x * 1.6 + .02, .715, RD1 - .021), "b_china", (0, 0, (0, 0, -62)[i]), bevel=.0025)
    rg.lathe([(.024, 0), (.024, .004), (.017, .008), (.016, .024), (.012, .028), (0, .028)], (x * 1.6 + .02, .715, RD1 - .051), "b_china", 18, (90, 0, 0))
for name, y, what in (("fire_door", .41, "Look at the fire"), ("warming_door", .155, "Open")):
    d = r.part(name, at_range(.280 + .155, y, RD1 - .029), (0, ryaw, 0), hinge=dict(open=105, axis="y", seconds=.6, text=what, sound="metal_2", shuts="metal_0"), turned=True, loose=True)
    d_ = In(d, (-.435, -y, -RD1 + .029))
    front(d_, .280, y, .31, .235, RD1 - .051, "b_enamel", None, .034, .022)
    y += .118
    d_.tube([(.180, y + .06, RD1 - .012), (.180, y - .06, RD1 - .012)], .0065, "brass", 9, ends="round")
    for e in (-1, 1):
        d_.tube([(.180, y + e * .045, RD1 - .012), (.180, y + e * .045, RD1 - .046)], .005, "brass", 7)
    if name == "fire_door":
        ear(d_, (.272, .515, RD1 - .036), (.255, .600, RD1 - .036), (0, 0, 1), .032, .012, "brass", n=8, seg=8)
        ear(d_, (.292, .515, RD1 - .036), (.309, .600, RD1 - .036), (0, 0, 1), .032, .012, "brass", n=8, seg=8)
        d_.ball(.026, (.282, .500, RD1 - .038), "brass", (1, .92, .4), 14)
r.spot("flame", at_range(.275, .432, RD1 - .20), (0, ryaw, 0), name="stove_fire", size=[.13, .15, .13], nouse=True, relights=20, light=dict(colour="#ff8a3a", power=.7, reach=1.4))
r.spot("sender", at_range(OX, OY + .22, RD1 - .33), (0, ryaw, 0), name="oven_heat", tags=["Hot"], size=[OW - .06, .36, .34])
# Its pipe goes up and out through the hill.
rg.lathe([(.090, 0), (.092, .010), (.075, .022), (.066, .030), (.066, 1.10)], (.20, HOB + .30, RD0 + .075), "iron", 24)
px_, pz_ = .20, RD0 + .075
pipe_in = [GALLEY.hit(Vector(at_range(px_ + math.cos(a) * .067, HOB + .35, pz_ + math.sin(a) * .067)), UP) for a in (2 * math.pi * i / 24 for i in range(24))]
back_m = rm.inverted()
lath(rg, [back_m @ q for q in pipe_in], [back_m.to_3x3() @ GALLEY.normal(*GALLEY.back(q)[:2]) for q in pipe_in], -.004, .020, .016, "iron", closed=True, away=back_m @ (sum(pipe_in, Vector()) / 24), bevel=.006)
for y, k in ((.42, 1), (.72, 1)):  # a joint, and a damper
    rg.lathe([(.0655, 0), (.0715, .004), (.0715, .022), (.0655, .026)], (px_, HOB + y, pz_), "iron", 22, caps=False)
rg.tube([(px_, HOB + .545, pz_ + .060), (px_, HOB + .545, pz_ + .092)], .0045, "brass", 6)
rg.tube([(px_ - .022, HOB + .532, pz_ + .092), (px_ + .030, HOB + .562, pz_ + .092)], .0060, "brass", 7, ends="round")
od = r.part("oven_door", at_range(OX - OW / 2 - .008, OY - .010, RD1 - .050), (0, ryaw, 0), hinge=dict(open=-100, axis="y", seconds=.8, text="Open", sound="metal_2"), turned=True, loose=True)
front(In(od), OW / 2 + .008, 0, OW + .020, OH + .020, .002, "b_enamel", None, .045, .026)
od.tube([(OW - .012, .30, .058), (OW - .012, .13, .058)], .0075, "brass", 10, ends="round")
for y in (.28, .15):
    od.tube([(OW - .012, y, .058), (OW - .012, y, .026)], .0055, "brass", 8)
for y in (.07, .39):
    od.tube([(-.002, y - .025, .022), (-.002, y + .025, .022)], .008, "brass", 9)
for i, (x, z) in enumerate(RINGS):
    r.spot("flame", at_range(x, HOB + .012, z), (0, ryaw, 0), name="burner", size=[.15, .035, .15], material="flame_blue", out=None if i == 2 else True)

# On it: a soup that has been on since Tuesday, and the kettle.
r.mat("b_soup", "#ffffff", tex="burrow_pantry_x", gloss=.78, relief=False)
r.mat("b_kettle", "#c4562a", gloss=.82)
sx_, sz_ = RINGS[2]
pot_ = r.part("stockpot", at_range(sx_, HOB + .040, sz_), (0, ryaw, 0), touch=dict(sounds=["metal_1", "plate_0"], volume=.35), smooth_angle=50)
pot_.lathe([(.100, 0), (.112, .006), (.118, .020), (.118, .175), (.124, .182), (.121, .188), (.113, .182), (.112, .022), (.10, .012), (0, .011)], (0, 0, 0), "copper", 36)
for s in (-1, 1):
    pot_.curve([(s * .117, .150, -.030), (s * .150, .158, -.026), (s * .158, .160, 0), (s * .150, .158, .026), (s * .117, .150, .030)], .0055, "brass_dull", 8)
pot_.tube([(.03, .155, .02), (-.05, .235, .01), (-.115, .325, 0)], .007, "b_oak", 9, ends="round")
r.spot("bits", at_range(sx_, HOB + .30, sz_), of="steam", size=[.12, .16, .12], rate=5)
r.spot("sound", at_range(sx_, HOB + .15, sz_), name="simmering", clip="Burrow/loop_simmer", volume=.22, reach=5, near=.8)

kx, kz = RINGS[0]
ke = r.part("kettle", at_range(kx, HOB + .038, kz), (0, ryaw - 48, 0), grab=dict(name="Kettle", mass=.8, pour=dict(lip=[0, .150, .195]), sounds=["metal_1"], volume=.35), loose=True, turned=True, smooth_angle=50)
ke.lathe([(0, .001), (.094, .001), (.106, .004), (.114, .020), (.116, .050), (.108, .090), (.088, .122), (.060, .140), (.052, .146)], (0, 0, 0), "b_kettle", 34, caps=False)
ke.lathe([(.056, .143), (.058, .148), (.046, .158), (.018, .166), (.010, .170), (.011, .178), (.017, .186), (.013, .197), (0, .199)], (0, 0, 0), "b_kettle", 26, caps=False)
ke.lathe([(.098, -.002), (.103, -.001), (.106, .003), (.103, .007)], (0, 0, 0), "b_cast", 30, caps=False)
ke.tube([(math.cos(a) * .0255, .060 + math.sin(a) * .0235, .108 + math.sin(a) * -.009) for a in (2 * math.pi * i / 14 for i in range(15))], .0032, "b_kettle", 5, _smooth=True)
for s in (-1, 1):  # what the handle is hinged to
    ke.ball(.0125, (0, .127, s * .0745), "b_kettle", (.75, .95, .55), 10)
ke.curve([(0, .058, .095), (0, .075, .135), (0, .118, .165), (0, .152, .200)], [.024, .019, .0145, .011], "b_kettle", 14, caps=True)
ke.curve([(0, .125, .072), (0, .205, .085), (0, .262, .035), (0, .262, -.035), (0, .205, -.085), (0, .125, -.072)], [.0050, .0050, .0055, .0055, .0050, .0050], "iron", 9)
ke.tube([(0, .2665, .042), (0, .271, 0), (0, .2665, -.042)], [.010, .0125, .010], "b_oak", 12, ends="round", _smooth=True)
cloth_ = r.part("tea_towel", at_range(-.30, .79, RD1 + .035), (0, ryaw, 0), swing=dict(sounds=["cloth_1"], volume=.25, stiffness=26, damping=1.5, push=30, limit=25), loose=True, turned=True, smooth_angle=60)


def hang(u, v):
    """Over the rail, a longer end behind, and in folds that open as they go down."""
    down = max(0, abs(v - .5) - .08) / .42
    x = (u - .5) * (.262 + .034 * smooth(down)) + .005 * math.sin(v * 9)
    fold = .5 + .33 * math.sin(u * 15.5 + .8 + .5 * down) + .17 * math.sin(u * 31 + 2)
    if .42 < v < .58:
        a = math.pi * (v - .42) / .16
        return x, .0150 * math.sin(a), .0155 * math.cos(a) + .0012 * fold * math.cos(a)
    long_ = .32 if v < .5 else .40
    droop = -.010 * down * abs(2 * u - 1) ** 1.5
    return x, -long_ * down + droop, (.0155 + .0190 * fold * smooth(down * 1.3)) if v < .5 else (-.0155 - .0050 * fold * smooth(down))


WHITE, RED_ = "#f1ead8", "#d9672b"
cloth(cloth_, hang, 12, [(0, .030, 1, WHITE, 2), (.030, .060, 1, WHITE, 1), (.060, .100, 1, RED_, 1), (.100, .125, 1, WHITE, 1), (.125, .145, 1, RED_, 1), (.145, .42, 3, WHITE, 1), (.42, .58, 5, WHITE, 1), (.58, 1, 3, WHITE, 1)], .0024, "b_paper", (0, 0, 1))

# -- pans, on a bar over the range ---------------------------------------------------------------------------------------------------------------------------------------------
PY = 1.83
bar = [by(GALLEY, s, True, 0, .47)[0] + UP * PY for s in span(.345, .655, 6)]
rail = r.part("pan_rail", touch=dict(sounds=["metal_0", "metal_2"], volume=.4))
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
    b_.lathe([(0, 0), (rad * .925, 0), (rad * .99, .0045), (rad, .013), (rad, tall - .004), (rad * 1.05, tall + .0045), (rad * 1.02, tall + .0075)], (0, 0, 0), metal, caps=False, sides=32)
    b_.lathe([(rad * 1.02, tall + .0075), (rad * .975, tall), (rad * .95, .009), (0, .006)], (0, 0, 0), "steel", caps=False, sides=32)  # tinned inside, or it would get into the soup
    b_.tube([(0, tall * .72, -rad * .98), (0, tall * .80, -rad - long_ * .45), (0, tall * .62, -rad - long_)], [.0095, .0075, .009], "iron", 8, ends="round")
    b_.lathe([(.010, 0), (.0100, .005)], (0, tall * .62 - .003, -rad - long_ - .004), "iron", 10)
    b_.box((.036, .026, .006), (0, tall * .70, -rad - .0005), "iron", bevel=.002)
    for x in (-.0125, .0125):
        b_.ball(.0036, (x, tall * .70, -rad - .0042), "brass", (1, 1, .6), 6)


for i, (s, rad, tall) in enumerate(((.455, .105, .095), (.515, .085, .080), (.570, .068, .066))):
    q, yy = pan_at(s)
    if i == 0:  # the big one comes off its hook, and is as good as a hammer
        hook(In(rail, tuple(q), (0, yy + 171, 0)))
        p = r.part("big_copper_pan", tuple(q), (0, yy + 171, 0), grab=dict(name="Copper pan", mass=1.6, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, -.30, -.04], radius=.12, sounds=["plate_0", "plate_1"], volume=.5), loose=True, turned=True, smooth_angle=50)
        saucepan(p, rad, tall, .16 + rad * .3)
        continue
    p = r.part("copper_pan", tuple(q), (0, yy + 180 + (-9, 6, 12)[i], 0), swing=dict(sounds=["plate_0", "plate_1"], volume=.5, stiffness=30, damping=.8, push=50, limit=40, margin=.02), loose=True, turned=True, smooth_angle=50)
    hook(p)
    saucepan(p, rad, tall, .16 + rad * .3)
q, yy = pan_at(.625)
col = r.part("colander", tuple(q), (0, yy + 172, 0), swing=dict(sounds=["metal_1", "metal_2"], volume=.4, stiffness=30, damping=.9, push=50, limit=40), loose=True, turned=True, smooth_angle=50)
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
fp = r.part("frying_pan", tuple(q + UP * -.030), (0, yy + 5, 0), grab=dict(name="Frying pan", mass=2.3, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, -.285, .010], radius=.15, sounds=["metal_1", "metal_3"], volume=.55), loose=True, turned=True, smooth_angle=50)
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
slab(js, [ja, jb, *(by(GALLEY, s, True, JY, -.02)[0] for s in span(s1_, s0_, 6))], UP * .026, "b_block", uv_all=lambda c: (c.x + c.y, c.z))
jway = (jb - ja).normalized()
jout = Vector((-jway.z, 0, jway.x))
jout = jout if jout.dot(GALLEY.frame(.8)[0] - ja) > 0 else -jout
for s in (.70, .81, .92):
    q = by(GALLEY, s, True, JY, .165)[0]
    w0, w1 = by(GALLEY, s, True, JY, -.01)[0], by(GALLEY, s, True, JY - .16, -.01)[0]
    slab(js, [q - jway * .012, q - UP * .022 - jway * .012, q.lerp(w1, .55) - UP * .02 - jway * .012, w1 - jway * .012, w0 - jway * .012], jway * .024, "b_block")
JAR = [(0, .0008), (.0410, .0008), (.0468, .0050), (.0480, .0110), (.0480, .0950), (.0450, .1070), (.0385, .1160)]


def jar_(p, at, fill, colour, lumps, k=1.0, lid="b_paper", dark=False, near=False):
    """Glass over what is in it, and a cloth cap tied down. near: to be looked at from the hand."""
    j = In(p, at)
    if dark:  # it lives behind a door
        j.lathe([(.043 * k, .001), (.048 * k, .012 * k), (.048 * k, .095 * k), (.038 * k, .117 * k)], (0, 0, 0), "b_wax", 10, caps=False, colour=colour)
        j.lathe([(.053 * k, .108 * k), (.041 * k, .123 * k), (.0405 * k, .132 * k), (0, .138 * k)], (0, 0, 0), lid, 10, caps=False, wobble=.05, colour=lumps or "#e9dfc4")
        return
    j.lathe([(x * k, y * k) for x, y in (JAR if near else [JAR[i] for i in (0, 1, 3, 4, 6)])], (0, 0, 0), "glass_clear", caps=False, sides=26 if near else 18)
    # Jam: the light comes through at its edges, there are whole fruit in it, and its skin dips in the middle and climbs at the glass.
    base = JAM.get(colour, colour)
    pale, deep_ = mix(base, "#ffd9a0", .30), mix(base, "#1a0508", .60)

    def whole(c):
        q = j.m.inverted() @ Vector(c)
        t, side = q.y / (fill * k), math.hypot(q.x, q.z) / (.0445 * k)
        fruit = smooth(.32 + 1.7 * noise.noise(Vector(c) * 62) + .3 * noise.noise(Vector(c) * 140))
        lit = max(0, 1 - abs(t - 1.0) / .12) * (side > .8) + .55 * max(0, 1 - t / .10)
        return mix(mix(base, deep_, fruit * .85), pale, min(1, lit) * .75)
    up_ = [fill * t for t in ((.30, .62, .90) if near else (.45, .90))]
    j.lathe([(x * k, y * k) for x, y in ((0, .0070), (.0425, .0075), *((.0444, y) for y in up_), (.0444, fill), *([(.0400, fill - .0024)] if near else []), (0, fill - .0036))], (0, 0, 0), "b_jam", colour=whole, sides=22 if near else 14)
    # A square of cloth, gathered under a string: its four corners hang lowest.
    many = 8 if near else 5
    skirt = lambda x: smooth((x / k - .0425) / .010)
    tint_ = lumps or "#e9dfc4"
    rosette(j, [(x * k, y * k) for x, y in ((.0545, .1085), (.0470, .1155), (.0408, .1235), (.0412, .1310), (.0340, .1362), (0, .1375))], many * 3, lid,
            lambda c: mix(tint_, mix(tint_, "#4a3a30", .5), smooth(1 - abs((c - j.m.translation).y / k - .1235) / .0060)),
            out=lambda a, x: 1 + skirt(x) * (.055 * math.cos(many * a) + .05 * math.cos(4 * a)) + .014 * math.cos(many * a), wave=lambda a, x: skirt(x) * k * (-.0065 * math.cos(4 * a) + .0010), lid=True)
    j.tube([(math.cos(q) * .0428 * k, .1240 * k, math.sin(q) * .0428 * k) for q in (2 * math.pi * i / 12 for i in range(13))], .0015, "b_straw", 4 if near else 3, _smooth=True)
    if near:  # tied in a bow
        for s in (-1, 1):
            j.curve([(0, .1240 * k, .0440 * k), (s * .013, .1290 * k, .0500 * k), (s * .017, .1200 * k, .0530 * k), (0, .1238 * k, .0450 * k)], .0012, "b_straw", 3, 2)
            j.tube([(0, .1238 * k, .0450 * k), (s * .006, .1130 * k, .0560 * k), (s * .010, .1010 * k, .0575 * k)], .0012, "b_straw", 3)


JAM = {"#d9672b": "#e2601a", "#7a2338": "#9c1c38", "#d8a53a": "#e39a1e", "#8c9a3e": "#93962a", "#5c2a45": "#7c1f4c", "#e0892f": "#ee7a18", "#c6402f": "#b81a22"}  # as each looks with the light behind it
FILL = [("#d9672b", "#8fae6a"), ("#7a2338", "#efe4cc"), ("#d8a53a", "#b9c9d0"), ("#8c9a3e", "#d9672b"), ("#5c2a45", "#e9dfc4"), ("#e0892f", "#7f9c8a"), ("#c6402f", "#efe4cc")]
on_shelf = lambda t: ja.lerp(jb, t) - jout * .085 + UP * .0262
stills = r.part("jars", touch=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.35), loose=True)
for i, t in enumerate((.10, .30, .62, .86)):
    c, l = FILL[i]
    jar_(stills, on_shelf(t), (.095, .080, .100, .070)[i], c, l, (1.0, 1.18, 1.05, .92)[i])
for i, t in enumerate((.20, .46, .74)):
    c, l = FILL[(i + 4) % 7]
    j = r.part("jam_jar", tuple(on_shelf(t)), (0, i * 37, 0), grab=dict(name=("Plum", "Carrot jam", "Cherry", "Piccalilli")[i], mass=.4, sounds=["tink_1"], volume=.35), shatter=dict(of="glass", broken="jam_jar_bits" + ("" if i == 0 else f"_{i + 1}"), mends=600, count=26), loose=True, turned=True)
    jar_(j, (0, 0, 0), .090, c, l, .96, near=True)
    k = sherds("jam_jar_bits", tuple(on_shelf(t)), ("#dfeeee", l), .10, 6, 20 + i, .003)
    k.lathe([(.085, 0), (.080, .003), (.066, .0055), (.03, .007), (0, .0075)], (0, .001, 0), "b_jam", 20, colour=JAM[c], caps=False, wobble=.25)

# -- the dresser ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
DC, DT, DN = GALLEY.frame(0)
dy_ = yaw_of(DT)
dm = place(DC - DN * .10, (0, dy_, 0))
dat = lambda x, y, z: tuple(dm @ Vector((x, y, z)))
dr = r.part("dresser", dat(0, 0, 0), (0, dy_, 0), solid=True, touch=dict(sounds=["china_0", "china_1"], volume=.35))
DW, DD, DH = 1.56, .46, .86
dr.box((DW - .06, .08, DD - .10), (0, .04, DD / 2), "b_dark", bevel=0)
for y in (.090, .360, .655):
    dr.box((DW - .08, .014, DD - .05 - .10 * (y == .360)), (0, y, (DD - .05 - .10 * (y == .360)) / 2 + .012), "b_green_in", bevel=0)
dr.box((DW - .08, .745, .010), (0, .455, .012), "b_green_in", bevel=0)
for s in (-1, 1):
    dr.box((.022, .745, DD - .035), (s * .2435, .455, (DD - .035) / 2 + .010), "b_green_in", bevel=0)
for s in (-1, 1):
    dr.box((.045, DH - .035, DD - .012), (s * (DW / 2 - .0225), (DH - .035) / 2, DD / 2), "b_green", bevel=.005)
dr.box((DW + .05, .036, DD + .03), (0, DH - .018, DD / 2 + .010), "b_block", bevel=.008)
for i in range(3):
    x = (i - 1) * .487
    RUNS.setdefault("dresser", []).append(pull(seen_from(dm), x, .665, .478, .145, DD - .012, dy_, DD - .075, (-.11, .11)))
    leaf(seen_from(dm), x, .100, .478, .555, DD - .012, dy_, (1, 1, -1)[i], "dresser_door", up=.115)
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
    ear(dr, (s * .05, RT + .020, RD - .02), (s * .135, RT + .185, RD - .03), (0, 0, 1), .075, .032, "b_green", "b_block", n=7, seg=8, proud=.004)
GLAZE = ("#e9e2cf", "#7d9fb5", "#d98a52", "#a9bda0")


def plate_(p, rad, band):
    """Thrown, turned a foot, and dipped: the band stops at a line inside the rim, and goes over the edge of it."""
    glazed = lambda x, y: x > rad * .98 or x > rad * .803 and y > .0159 and not rad * .955 < x < rad * .965
    p.lathe([(rad * .56, 0), (rad * .60, .0022), (rad * .96, .0172), (rad, .0199), (rad * .988, .0220), (rad * .815, .0165), (rad * .800, .0160), (rad * .62, .0098), (0, .007)], (0, 0, 0), "b_china",
            colour=lambda co: band if glazed(co.xz.length, co.y) else GLAZE[0], sides=32)


crock = r.part("crockery", dat(0, 0, 0), (0, dy_, 0), touch=dict(sounds=["china_0", "china_1"], volume=.35), loose=True)
for j, y in enumerate(RACK):
    for i in range(6):
        x = (i - 2.5) * .238
        if (i, j) in ((1, 0), (4, 0), (5, 1)):
            continue
        rad = (.108, .098)[j]
        dish(crock, (x, y + .0025 + rad * .985, .052 + .006), (76, 0, 0), rad, GLAZE[(i + j) % 2 * 1 if i % 3 else 0], GLAZE[1 + (i * 2 + j) % 3])
for i, (j, x) in enumerate(((0, -1.5), (0, 1.5), (1, 2.5))):
    rad = (.108, .098)[j]
    p = r.part("plate", dat(x * .238, RACK[j] + .0025 + rad * .985, .058), (76, dy_, 0), grab=dict(name="Plate", mass=.3, sounds=["china_0", "china_1"], volume=.4), shatter=dict(of="china", broken="plate_bits" + ("" if i == 0 else f"_{i + 1}"), mends=600, count=24), loose=True, turned=True)
    plate_(p, rad, GLAZE[1 + i % 3])
    sherds("plate_bits", dat(x * .238, RACK[j], .30), (GLAZE[0], GLAZE[1 + i % 3]), .15, 8, 60 + i, .004)
crock.lathe([(.060, 0), (.098, .055), (.1175, .0965), (.1120, .0980), (.0940, .0550)], (-.52, DH + .001, .24), "b_china", caps=False, sides=34, colour=GLAZE[1])
crock.lathe([(.050, 0), (.056, .003), (.084, .045), (.1015, .0815), (.0965, .0830), (.080, .045), (.052, .010), (0, .008)], (-.52, DH + .0135, .24), "b_china", sides=34, colour=GLAZE[0])
def mug_(p, colour):
    p.lathe([(.0215, -.0272), (.0245, -.0296), (.0285, -.0290), (.0345, -.0165), (.0388, .0050), (.0402, .0272), (.0393, .0292), (.0376, .0284), (.0354, .0050), (.0290, -.0170), (0, -.0242)], (0, 0, 0), "b_china", sides=26,
            colour=lambda c: mix(colour, "#f4ecd8", .45 * (.0280 < c.y) + .30 * (c.y < -.0265 and math.hypot(c.x, c.z) < .026)))
    p.curve([(0, .0170, .0375), (0, .0205, .0520), (0, .0120, .0655), (0, -.0060, .0655), (0, -.0160, .0500), (0, -.0150, .0335)], [.0060, .0046, .0043, .0043, .0046, .0062], "b_china", None, 2, sides=7, colour=colour)


for i, x in enumerate((-.62, -.44, .44, .62)):  # and cups on hooks, under the bottom shelf
    hk = In(crock, (x, RACK[0] - .011, RD - .055))
    hk.curve([(0, 0, 0), (0, -.012, .002), (0, -.022, .012), (0, -.016, .020)], .0022, "brass", 6, 3)
    # By its handle, which lies in the crook of the hook; so the mouth looks along the shelf, a little down.
    s, lean = (1 if i % 2 else -1), math.radians(9)
    y_, z_ = Vector((s * math.cos(lean), -math.sin(lean), 0)), Vector((s * math.sin(lean), math.cos(lean), 0))
    m = Matrix((y_.cross(z_), y_, z_)).transposed().to_4x4()
    m.translation = Vector((x, RACK[0] - .0275, RD - .0440)) - y_ * .0030 - z_ * .0664
    m = dm @ m
    c = GLAZE[(i + 1) % 4]
    mug_(r.part("mug", tuple(m.translation), euler(m), grab=dict(name="Mug", mass=.25, sounds=["mug_0", "china_1"], volume=.4), shatter=dict(of="china", broken="mug_bits" + ("" if i == 0 else f"_{i + 1}"), mends=600, count=18), loose=True, turned=True), c)
    sherds("mug_bits", dat(x, RACK[0], .30), (c, GLAZE[0]), .10, 6, 80 + i)

# -- a drink ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
KX, KZ, KY = 5.62, 5.42, -7
kt = place((KX, 0, KZ), (0, KY, 0))
TT = .755
on_table = lambda x, z, y=0: tuple(kt @ Vector((x, TT + .0008 + y, z)))
def poured(p, rad, y, skin, at=(0, 0), n=30, mat="b_soup", colour=None, turn=0):
    """Soup, level, climbing a little where it meets the side, with its picture on it."""
    q, rows = In(p, (at[0], y, at[1]), (0, turn, 0)), ((rad, .0010), (rad * .94, 0), (0, .0002))
    pts = [[(math.cos(2 * math.pi * i / n) * x, h, math.sin(2 * math.pi * i / n) * x) for i in range(n)] for x, h in rows]
    on_ = lambda c: cell(skin, .5 + c[0] / rad * .49, .5 + c[2] / rad * .49)
    faces = []
    for a, b in zip(pts, pts[1:]):
        for i in range(n):
            f_ = (a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]) if b is not pts[-1] else (a[i], a[(i + 1) % n], b[i])
            faces.append(([q.q(*c) for c in f_], [on_(c) for c in f_]))
    pieced(p.part if isinstance(p, In) else p, faces, mat, lambda _: UP, colour=colour)


def in_it(p, y, rad, what, at=(0, 0), seed=1):
    """What there is in a soup, most of it under the top: rounds of carrot, peas, and potato that has begun to go at its corners."""
    luck = random.Random(seed)
    for i, k in enumerate(what):
        a, d = i * 2.4 + luck.uniform(-.3, .3), rad * math.sqrt((i + .5) / len(what))
        q = In(p, (at[0] + math.cos(a) * d, y, at[1] + math.sin(a) * d), (luck.uniform(-11, 11), luck.uniform(0, 360), luck.uniform(-11, 11)))
        if k == "carrot":
            r_ = luck.uniform(.0088, .0112)
            back_ = q.m.inverted()
            q.lathe([(r_, -.0010), (r_ * .95, .0019), (r_ * .50, .0022), (0, .0021)], (0, 0, 0), "b_wax", caps=False, sides=12, wobble=.05, colour=lambda c, r_=r_: "#f7a640" if (back_ @ c).xz.length < r_ * .6 else "#e06a18")
        elif k == "pea":
            q.lathe([(.0047, -.0004), (.0037, .0027), (0, .0042)], (0, 0, 0), "b_wax", caps=False, sides=8, colour="#8fae3c")
        else:
            q.box((.0135, .0105, .0120), (0, -.0022, 0), "b_wax", bevel=.0031, colour="#efdc9c")


STEW = ("carrot", "pea", "potato", "carrot", "pea", "carrot", "pea", "potato", "pea")


def cuppa(p, colour, drink):
    p.lathe([(.0290, 0), (.0385, .0140), (.0420, .0360), (.0430, .0785), (.0416, .0806), (.0392, .0780), (.0386, .0340), (.0330, .0135), (0, .0090)], (0, 0, 0), "b_china", sides=28, colour=lambda c: mix(colour, "#f4ecd8", .45 * (c.y > .0795)))
    p.tube([(0, .0655, .0400), (0, .0702, .0535), (0, .0688, .0655), (0, .0600, .0730), (0, .0480, .0738), (0, .0360, .0680), (0, .0268, .0560), (0, .0212, .0372)], [.0066, .0054, .0049, .0047, .0047, .0048, .0052, .0060], "b_china", _smooth=True, sides=8, colour=colour)
    if drink:
        p.lathe([(.0389, .0656), (.0365, .0645), (0, .0645)], (0, 0, 0), drink, caps=False, sides=28)


for i, (x, z, c) in enumerate(((-.22, -.36, GLAZE[1]), (.24, .30, GLAZE[2]))):
    n_ = "tea_dry" + ("" if i == 0 else f"_{i + 1}")
    p = r.part("tea", on_table(x, z), (0, 40 + i * 110, 0), edible=dict(drink=True, hot=True, stages=[n_], returns=25, name="Tea"), smooth_angle=50)
    cuppa(p, c, "b_tea")
    p = r.part("tea_dry", on_table(x, z), (0, 40 + i * 110, 0), finest=.016, loose=True, smooth_angle=50)
    cuppa(p, c, None)

# The table: legs like a hare's hind ones, and room for four if two of them are small.
kt_ = r.part("kitchen_table", (KX, 0, KZ), (0, KY, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.3))
TWX, TWZ = .43, .70
kt_.prism([(q.x, q.z) for q in oval((0, 0, 0), (TWX, 0, 0), (0, 0, TWZ), 36, .42)], .036, (0, TT - .036, 0), "b_block", bevel=.009)
kt_.loft([[(q.x, y, q.z) for q in oval((0, 0, 0), (TWX - .075, 0, 0), (0, 0, TWZ - .085), 28, .35)] for y in (TT - .115, TT - .030)], "b_green")
for sx in (-1, 1):
    for sz in (-1, 1):
        kt_.tube(through([(sx * (TWX - .115), TT - .05, sz * (TWZ - .135)), (sx * (TWX - .085), TT - .26, sz * (TWZ - .105)), (sx * (TWX - .125), .22, sz * (TWZ - .145)), (sx * (TWX - .080), .012, sz * (TWZ - .090))], [.034, .030, .019, .023], 3)[0], through([(0, 0, 0), (0, 1, 0), (0, 2, 0), (0, 3, 0)], [.034, .030, .019, .023], 3)[1], "b_green", 9, _smooth=True)
        kt_.lathe([(.022, 0), (.027, .004), (.025, .016), (.012, .022)], (sx * (TWX - .080), 0, sz * (TWZ - .090)), "b_green", 14)
ear_chair("kitchen_chair", tuple(kt @ Vector((-.72, 0, -.22))), KY + 82, "b_carrot", "b_green")
ear_chair("kitchen_chair", tuple(kt @ Vector((.10, 0, 1.00))), KY + 186, "b_moss", "b_block")
st = r.part("kitchen_stool", tuple(kt @ Vector((.70, 0, .18))), (0, 20, 0), solid=True, seat=dict(at_local=[0, .47, 0]), touch=dict(sounds=["wood_1"], volume=.25))
st.lathe([(.150, 0), (.163, .006), (.166, .020), (.158, .031), (.10, .027), (0, .024)], (0, .44, 0), "b_block", 30)
for k in range(3):
    a = k * 2.094
    f._leg(st, (math.cos(a) * .19, 0, math.sin(a) * .19), (math.cos(a) * .105, .446, math.sin(a) * .105), .014, .021, "b_green", 12)
    st.tube([(0, .20, 0), (math.cos(a) * .155, .20, math.sin(a) * .155)], .008, "b_green", 8)

poured(pot_, .1125, .1490, "soup", n=36, turn=70)
in_it(pot_, .1488, .088, [k for k in STEW if k != "pea"], seed=5)

# On the table: something half done in flour, bread, a pie that has been cut into, tea, and what is going to be soup.
pin = r.part("rolling_pin", on_table(.13, -.590, .0225), (0, KY + 74, 0), grab=dict(name="Rolling pin", mass=1.1, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, 0, .15], radius=.10, sounds=["wood_1"], volume=.4), loose=True, turned=True)
pin.lathe([(.0, -.225), (.009, -.223), (.0135, -.214), (.0125, -.190), (.0105, -.165), (.013, -.148), (.0215, -.143), (.0225, -.138), (.0225, .138), (.0215, .143), (.013, .148), (.0105, .165), (.0125, .190), (.0135, .214), (.009, .223), (0, .225)], (0, 0, 0), "b_block", 20, (90, 0, 0), caps=False)
dough = In(kt_, (.08, TT + .0008, -.40))
for x, z, w in ((-.19, .17, .034), (.10, .205, .050), (.235, -.165, .026)):  # flour
    c_ = dough.m @ Vector((x, 0, z))  # thinner and thinner, until it is only on the wood
    dough.lathe([(w * 1.12, .0004), (w * .80, .0014), (w * .5, .0024), (0, .0030)], (x, 0, z), "b_food", 18, caps=False, wobble=.55, colour=lambda c, c_=c_, w=w: mix("#fbf3e2", "#cda06a", smooth(((c - c_).xz.length / w - .55) / .45)))
CARROT = [(0, -.036), (.0125, .004), (.016, .020), (.0100, .024), (.0085, .036), (0, .028), (-.0085, .036), (-.0100, .024), (-.016, .020), (-.0125, .004)]
turned_ = lambda x, z, a, k=1.25: [(x + (p_ * math.cos(a) + q_ * math.sin(a)) * k, z + (-p_ * math.sin(a) + q_ * math.cos(a)) * k) for p_, q_ in CARROT]
edge_ = [(-.02 + math.cos(a) * w, .02 + math.sin(a) * w) for a in (2 * math.pi * i / 42 for i in range(42)) for w in (.142 + .010 * math.sin(3 * a + 1) + .006 * math.sin(7 * a),)]
gone_ = [turned_(-.085, .02, .4), turned_(-.030, .075, 2.0), turned_(-.030, -.035, 3.3), turned_(.035, .030, .9)]
q2, f2 = cut(edge_, gone_, [(.075, -.04), (-.02, .13), (-.10, .08), (.06, .09), (-.02, .02)], .006)
q2 = [tuple(q) for q in q2]
at3 = lambda q, y: tuple(dough.m @ Vector((q[0], y, q[1])))
take(kt_, [at3(q, .0095) for q in q2], f2, "b_food", q2, lambda q: UP, colour="#f2e0b4")
for ring, s in ((edge_, 1), *((g_, -1) for g_ in gone_)):
    n_, c_ = len(ring), Vector(at3((sum(q[0] for q in ring) / len(ring), sum(q[1] for q in ring) / len(ring)), 0))
    if s > 0:  # rolled thin at its edge, and round
        rows_ = [(1, .0095), (1.016, .0080), (1.024, .0045), (1.020, 0)]
        take(kt_, [at3((-.02 + (q[0] + .02) * k, .02 + (q[1] - .02) * k), y) for k, y in rows_ for q in ring], [(j * n_ + i, j * n_ + (i + 1) % n_, (j + 1) * n_ + (i + 1) % n_, (j + 1) * n_ + i) for j in range(3) for i in range(n_)], "b_food", [q for _ in rows_ for q in ring], lambda q: Vector((q.x - c_.x, .02, q.z - c_.z)), colour="#eedaa8", soft_to=70)
        continue
    take(kt_, [at3(q, .0095) for q in ring] + [at3(q, .0) for q in ring], [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)], "b_food", [(0, 0)] * (2 * n_), lambda q: (Vector((q.x, 0, q.z)) - Vector((c_.x, 0, c_.z))) * s, colour="#e0c890")
for x, z, a in ((.215, .010, .5), (.205, .100, -.4), (.150, .185, .2)):  # and what was cut out of it
    dough.prism(turned_(x, z, a, 1.2), .0075, (0, .0006, 0), "b_food", colour="#f2e0b4")
ring = turned_(.255, -.075, 1.1, 1.32)  # with this
for k, s in ((1.0, 1), (.94, -1)):
    c_ = Vector(at3((.255, -.075), 0))
    rim = [(.255 + (q[0] - .255) * k, -.075 + (q[1] + .075) * k) for q in ring]
    n_ = len(rim)
    take(kt_, [at3(q, .0008) for q in rim] + [at3(q, .026) for q in rim], [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)], "steel", [(0, 0)] * (2 * n_), lambda q: (Vector((q.x, 0, q.z)) - Vector((c_.x, 0, c_.z))) * s)
rim = [(.255 + (q[0] - .255) * k, -.075 + (q[1] + .075) * k) for k in (1.0, .94) for q in ring]
take(kt_, [at3(q, .026) for q in rim], [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)], "steel", [(0, 0)] * (2 * n_), lambda q: UP)
LX, LZ = -.16, .30
kt_.prism([(q.x, q.z) for q in oval((0, 0, 0), (.125, 0, 0), (0, 0, .20), 24, .55)], .0175, (LX, TT + .0004, LZ), "b_oak", (0, 24, 0), bevel=.004)


def crumb(p, pts, out, colour, by_=.0030, mat="b_crumb"):
    """What the knife shows, standing a hair proud of the crust; and the edge of it, since a hair can be seen behind."""
    n, mid = len(pts), sum((Vector(q) for q in pts), Vector()) / len(pts)
    a_ = Vector(out).orthogonal().normalized()
    c_ = Vector(out).cross(a_)
    take(p, pts, [tuple(range(n))], mat, [(Vector(q).dot(a_), Vector(q).dot(c_)) for q in pts], lambda q: out, colour=colour)
    take(p, list(pts) + [tuple(Vector(q) - out * by_) for q in pts], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, [(0, 0)] * (2 * n), lambda q: (q - mid) - out * (q - mid).dot(out), colour=colour)


# Baked in a tin: straight pale sides, a shoulder where it came up over the rim, and a crust that was slashed along the middle.
HALF = [(.047, 0), (.0535, .008), (.0555, .040), (.0570, .064), (.0635, .072), (.0640, .084), (.0530, .100), (.0350, .1105), (.0185, .1130), (.0080, .1075)]


def loaf_(p, z0, z1):
    def sect(z):
        t = abs(z) / .14
        wide_, tall_ = 1 - .13 * smooth((t - .86) / .14) ** 1.5, 1 - .15 * smooth((t - .72) / .28) ** 1.4
        slash = .0125 * (1 - t ** 6)
        lump = lambda x, y: .0035 * noise.noise(Vector((x * 24, y * 20, z * 26))) * (y > .05)
        half_ = [((x + lump(x, y)) * wide_, (y + (lump(x + 1, y) if y > .08 else 0)) * tall_) for x, y in HALF]
        far_ = [(-(x + lump(-x, y)) * wide_, (y + (lump(-x + 1, y) if y > .08 else 0)) * tall_) for x, y in HALF]
        return [*half_, (0, (.1125 - slash) * tall_), *far_[::-1]]

    def crust(c):
        if abs(c.x) < .0045 and c.y > .07:
            return "#ecc583"
        k = .5 + 1.3 * noise.noise(Vector(c) * 32)
        up_ = smooth((c.y - .058) / .030)
        return mix(mix("#d7a058", "#c78a43", k), mix("#b0682a", "#7f431a", k * .8 + .35 * smooth((c.y - .095) / .02)), up_)
    zs = [z for z in (-.14, -.1365, -.127, -.108, -.080, -.050, -.020, .010, .040) if z0 <= z < z1 - .008] + [z1]
    p.loft([[(x, y, z) for x, y in sect(z)] for z in zs], "b_food", colour=crust, uv_all=lambda c: (c.x + c.y, c.z))
    for z, s in ((z0, -1), (z1, 1)):
        if abs(z) < .139:
            crumb(p, [(x * .945, .004 + y * .935, z + s * .0032) for x, y in sect(z)], Vector((0, 0, s)), "#f4e0b4")


lf = r.part("loaf", on_table(LX, LZ, .0185), (0, KY + 24, 0), edible=dict(stages=["loaf_heel"], returns=40, name="Bread", bite="bite", crumbcolour="#d99a4e"), smooth_angle=55)
loaf_(lf, -.14, .075)
lh = r.part("loaf_heel", on_table(LX, LZ, .0185), (0, KY + 24, 0), loose=True, smooth_angle=55)
loaf_(lh, -.14, -.03)
kn = r.part("bread_knife", on_table(LX + .165, LZ + .05, .006), (0, KY + 16, 90), grab=dict(name="Bread knife", mass=.2, tags_out=["Weapon", "Damage", "DamageSharp"], tip=[0, 0, .16], radius=.05, sounds=["metal_2"], volume=.35), loose=True, turned=True)
kn.loft([oval((0, 0, z), (.0062, 0, 0), (0, h, 0), 10, .8) for z, h in ((-.118, .006), (-.112, .013), (-.06, .0115), (-.01, .013), (.002, .010))], "b_dark")
kn.mesh([(-.0008, .012, 0), (.0008, .012, 0), (.0004, -.016, 0), (-.0004, -.016, 0), (-.0008, .012, .19), (.0008, .012, .19), (.0004, -.016, .19), (-.0004, -.016, .19), (0, .004, .222)], [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 8, 5), (5, 8, 6), (6, 8, 7), (7, 8, 4)], "steel")


def pie(p, left):
    """Carrot, and mostly butter. left: how much of it, in turns."""
    a0, whole = .4, 2 * math.pi * left
    prof = [(0, .012), (.098, .012), (.110, .044), (.122, .050), (.124, .056), (.116, .0615), (.103, .0600), (.086, .0680), (.050, .0775), (.022, .0805), (0, .081)]

    def baked(c):  # egg on it, and an oven that is hotter on one side
        k = .30 + 1.0 * noise.noise(Vector(c) * 30) + .6 * smooth((c.xz.length - .080) / .035) + .22 * c.x / .12
        return mix("#e6b264", "#a65f27", smooth(k))

    def round_(rows, n, crimp=0):
        """Some of the profile, taken round. crimp: how far thumbs have pushed its edge in and out."""
        n, m_, pts, fs = max(4, round(n * left)), len(rows), [], []
        for i in range(n + 1):
            a = a0 + whole * i / n
            w = math.sin(a * 20)
            pts += [(math.cos(a) * x * (1 + crimp * w * k), y + crimp * .045 * w * k, math.sin(a) * x * (1 + crimp * w * k)) for (x, y), k in zip(rows, (.3, 1, 1, .7, .0) if crimp else (0,) * m_)]
            for k in range(m_ - 1) if i else ():
                q = ((i - 1) * m_ + k, (i - 1) * m_ + k + 1, i * m_ + k + 1, i * m_ + k)
                fs.append(q[1:] if rows[k][0] == 0 else (q[0], q[1], q[3]) if rows[k + 1][0] == 0 else q)
        take(p, pts, fs, "b_food", [(q[0], q[2]) for q in pts], lambda q: Vector((q.x, q.y - .038, q.z)), colour=baked, soft_to=62)
    round_(prof[:3], 24)
    round_([(.108, .042), *prof[3:6], (.102, .0595)], 80, .034)
    round_([(.108, .0575), *prof[6:]], 26)
    if left < .99:
        for a, s in ((a0, -1), (a0 + whole, 1)):
            t_ = Vector((-math.sin(a), 0, math.cos(a))) * s
            face_ = [(math.cos(a) * x, y, math.sin(a) * x) for x, y in prof]
            take(p, face_, [tuple(range(len(prof)))], "b_food", prof, lambda q, t_=t_: t_, colour="#e9bf7c")
            inner = [(math.cos(a) * x + t_.x * .0032, y, math.sin(a) * x + t_.z * .0032) for x, y in ((.009, .018), (.094, .018), (.103, .046), (.100, .0525), (.084, .0605), (.050, .0695), (.009, .073))]
            crumb(p, inner, t_, "#d9601f", mat="b_food")
    for k in range(3):  # ears, in pastry
        a = a0 + 2 * math.pi * (.12 + k * .16)
        if (a - a0) / (2 * math.pi) < left - .08:
            for e in (-1, 1):
                b_ = a + e * .13
                p.ball(.0135, (math.cos(b_) * .057, .0765, math.sin(b_) * .057), "b_food", (1.55, .32, .50), 6, (0, -math.degrees(a + e * .42), -9), colour="#b87331")
            p.ball(.0085, (math.cos(a) * .036, .0795, math.sin(a) * .036), "b_food", (1, .45, 1), 6, colour="#b87331")


PX_, PZ_ = .16, .06
tin = r.part("pie_dish", on_table(PX_, PZ_), (0, KY, 0), touch=dict(sounds=["china_0"], volume=.3))
tin.lathe([(.092, 0), (.100, .003), (.116, .044), (.127, .049), (.127, .052), (.114, .048), (.100, .010), (0, .009)], (0, 0, 0), "b_china", 32, colour=GLAZE[1])
for name, left in (("pie", .82), ("pie_bit", .55), ("pie_heel", .28)):
    p = r.part(name, on_table(PX_, PZ_, .002), (0, KY, 0), smooth_angle=50, **(dict(edible=dict(stages=["pie_bit", "pie_heel"], returns=45, name="Carrot pie", bite="bite", crumbcolour="#d99a4c")) if name == "pie" else dict(loose=True)))
    pie(p, left)

pt = r.part("teapot", on_table(-.12, -.06), (0, KY + 150, 0), grab=dict(name="Teapot", mass=.6, pour=dict(lip=[0, .118, .148], colour="#8a4a1c"), sounds=["china_1", "mug_0"], volume=.35), loose=True, turned=True, smooth_angle=50)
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


def roast(p, k, colour):
    co = VEG[k]["co"]
    lo, hi = (e(c[2] for c in co) for e in (min, max))
    rad = max(abs(c[0]) for c in co)
    p.lathe([(rad * a, lo + (hi - lo) * t) for a, t in ((0, .006), (.62, .0), (.95, .045), (.98, .15), (.84, .36), (.66, .60), (.42, .83), (.16, .965), (0, 1))], (0, 0, 0), "b_food", 11, (90, 0, 0), wobble=.07, colour=colour)
    p.lathe([(.007, -.004), (.006, .010), (0, .012)], (0, 0, min(c[2] for c in VEG[k]["co"]) + .004), "b_food", 7, (-90, 0, 0), colour="#5c5a2c" if not isinstance(colour, str) else "#15100d")


for i, (x, z, yy, k) in enumerate(((-.27, .02, 62, "carrot"), (-.29, .10, 80, "carrot_b"), (.30, .47, -30, "carrot"))):
    n_ = "carrot_bit" + ("" if i == 0 else f"_{i + 1}")
    eats = dict(grab=dict(name="Carrot", mass=.15, sounds=["rustle_1"], volume=.25)) if COOK else dict(edible=dict(stages=[n_], returns=30, name="Carrot", bite="Burrow/crunch", crumbcolour="#e8812c"))
    cooked("carrot", on_table(x, z, .019), (0, yy, 0), lambda p: carrot(p, k), lambda p: roast(p, k, seared("#ffb27a", "#7a4524", .36, 60)), lambda p: roast(p, k, "#231914"), **eats)
    if not COOK:  # what cooks is eaten in one go
        stub(r.part("carrot_bit", on_table(x, z, .019), (0, yy, 0), loose=True, turned=True))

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
lard = r.part("larder", solid=True, touch=dict(sounds=["wood_2", "mug_0"], volume=.35))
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
goods = r.part("larder_goods", finest=.026, touch=dict(sounds=["tink_1", "cloth_0"], volume=.3), loose=True)
for i in range(4):
    jar_(goods, inl(.14 + .13 * i, LV[2], .16 + .05 * (i % 2)), .092, FILL[i][0], FILL[i][1], 1.05, dark=True)
for i in range(4):
    jar_(goods, inl(.13 + .22 * i, LV[3], .15 + .04 * (i % 2)), .080, FILL[(i * 2 + 1) % 7][0], FILL[(i * 2 + 1) % 7][1], .92, dark=True)
c = inl(.76, LV[2], .20)
goods.lathe([(.105, 0), (.112, .006), (.112, .070), (.105, .076), (0, .077)], c, "b_wax", 30, colour="#d9672b")
goods.lathe([(.079, 0), (.110, .036), (.1335, .0705), (.1320, .0750), (.1240, .0735), (.104, .040), (.074, .010), (0, .009)], inl(.30, LV[1], .23), "b_oak", sides=32)
for i in range(3):
    q, a = clutch(90 + 120 * i)
    egg(In(goods, tuple(Vector(inl(.30, LV[1], .23)) + q + UP * .0095), (0, a, 0)), ("#d9b58c", "#ead9be", "#c99a72")[i % 3], 14)
for i, (x, z, h) in enumerate(((.66, .20, .19), (.84, .22, .16))):  # flour, and oats
    q = Vector(inl(x, LV[1], z))
    garment(In(goods, tuple(q)), [(.002, 0, 0, .060, .050), (.02, 0, 0, .078, .064), (h * .55, 0, 0, .080, .066), (h * .82, 0, 0, .066, .056), (h * .90, 0, 0, .030, .028), (h * .95, 0, 0, .036, .032), (h * 1.08, 0, 0, .052, .044)], "b_paper", 14, .05)
for i in range(4):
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
milk.lathe(MB, (0, 0, 0), "glass_clear", caps=False, sides=24)
milk.lathe([(0, .004), (.031, .005), (.0325, .012), (.0325, .124), (.0275, .148), (.018, .168), (0, .169)], (0, 0, 0), "b_wax", sides=22, colour="#fbf7ea")
md = r.part("milk_dry", cat_(.28, .309, .20), (0, cy_, 0), loose=True)
md.lathe(MB, (0, 0, 0), "glass_clear", caps=False, sides=24)
md.lathe([(0, .003), (.030, .004), (.032, .010), (.028, .013), (0, .010)], (0, 0, 0), "b_wax", 16, colour="#fbf7ea")

# -- what came up this morning ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
gq, gy = by(GALLEY, .842, False, 0, .30)
gm = place(gq, (0, gy + 9, 0))
def cabbage(p, at, rot):
    """The heart of one, and two of the leaves that were round it, which have let go at their edges."""
    veg(p, "cabbage_fine", at, rot)
    m = place(at, rot)
    for a0, b0_, tall in ((35, -12, 1.0), (205, 4, .92)):
        def leaf_(u, v):
            a, b = math.radians(a0 + (u - .5) * 112 * math.sin(math.pi * (.06 + .72 * v)) ** .6), math.radians(b0_ - 62 + (112 * v - 46 * v * v * (2 * u - 1) ** 2) * tall)
            edge = max(abs(u - .5) * 2, 2 * v - 1)
            rad = .0925 + .012 * smooth((edge - .45) / .55) * v + .0040 * math.sin(a * 9 + v * 6) * smooth((edge - .5) / .4)
            return m @ Vector((math.cos(a) * math.cos(b) * rad, math.sin(b) * rad * .94, math.sin(a) * math.cos(b) * rad))
        p.sheet(leaf_, 6, 4, "b_veg", thick=.0014, uv_scale=(.13, .185), uv_at=(.045, .035), soft_to=80)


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
for i, (x, y, z, rx, ry) in enumerate(((-.20, .275, .06, 14, 20), (-.12, .285, .02, 10, 4), (-.05, .270, .08, 16, -8), (-.16, .315, -.05, 8, 32))):
    m = settle(heap, lambda: veg(heap, "carrot_b", (x, y - .012, z), (rx, ry, i * 60)), crate) @ place((x, y - .012, z), (rx, ry, 0))
    d = -(m.to_3x3() @ Vector((0, 0, 1)))
    tops(heap, tuple(m @ Vector((0, 0, -.092))), (8 - math.degrees(math.asin(d.y)), yaw_of(d), 0), 1.05, 3, pairs=2)
settle(heap, lambda: veg(heap, "cabbage_fine", (.14, .305, -.06), (-80, 20, 0)), crate)
took = []
for i, (k, x, y, z) in enumerate((("turnip", .10, .270, .115), ("turnip", .205, .268, .100), ("onion", .235, .262, .010), ("onion", .02, .262, .150))):
    p = r.part(k, tuple(gq), (0, gy + 9, 0), grab=dict(name=k.title(), mass=.25, sounds=["rustle_0"], volume=.35), loose=True, turned=True, smooth_angle=60)
    settle(p, lambda: (turnip(p, (x, y, z), (62, 40 + i * 95, 0), i) if k == "turnip" else onion(p, (x, y, z), (58, i * 80 - 20, 0), seed=i)), heap, crate, *took)
    took.append(p)
for p in took:
    recentre(p)
cab = r.part("cabbage", tuple(gm @ Vector((.427, .092, .10))), (-90, 30, 0), grab=dict(name="Cabbage", mass=.8, sounds=["rustle_1"], volume=.4), loose=True, turned=True, smooth_angle=60)
cabbage(cab, (0, 0, 0), (0, 0, 0))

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


def apart(p, make, tries=60, near=.0025):
    """Puts make(turn, lean) into p so that no face of it lies in one of what is there already. Leaves of one bunch cross as they
    like; what they may not do is lie in each other. turn and lean are degrees away from how it was meant."""
    polys = lambda fs: ([v.co.copy() for g in fs for v in g.verts], [tuple(range(a, a + n)) for a, n in runs_of([len(g.verts) for g in fs])])
    spots = lambda fs: [(sum((v.co * w for v, w in zip(t, ws)), Vector()), g.normal.copy()) for g in fs for t in ((g.verts[0], g.verts[i], g.verts[i + 1]) for i in range(1, len(g.verts) - 1))
                        for ws in ((.34, .33, .33), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8))]
    def lies_in(those, tree):
        return sum(any(abs(n.dot(o)) > .975 for _, o, _, _ in tree.find_nearest_range(q, near)) for q, n in those)
    old = p.bm.faces[:]
    there, tree = spots(old), BVHTree.FromPolygons(*polys(old))
    lot, best = random.Random(len(old)), None
    for i in range(tries + 1):
        turn, lean = (0, 0) if i == 0 else best[1] if i == tries else (lot.uniform(-1, 1) * (15 + i), lot.uniform(-1, 1) * (4 + i * .2))
        had, had_f = set(p.bm.verts), set(p.bm.faces)
        make(turn, lean)
        mine = [g for g in p.bm.faces if g not in had_f]
        p.bm.normal_update()
        bad = lies_in(spots(mine), tree) + lies_in(there, BVHTree.FromPolygons(*polys(mine)))
        if best is None or bad < best[0]:
            best = bad, (turn, lean)
        if bad == 0 or i == tries:
            return
        for v in [v for v in p.bm.verts if v not in had]:
            p.bm.verts.remove(v)


def runs_of(ns):
    a = 0
    for n in ns:
        yield a, n
        a += n


def bunch(name, s, kind, colour, tip, **k):
    q = by(GALLEY, s, False, 0, .50)[0] + UP * (POLE - .010)
    p = r.part(name, tuple(q), (0, luck.uniform(0, 360), 0), swing=dict(sounds=["rustle_0", "rustle_1"], volume=.3, stiffness=22, damping=1.2, push=40, limit=30), loose=True, turned=True, lm=0)
    p.tube([(math.cos(a) * .013, .010 + math.sin(a) * .013, 0) for a in (2 * math.pi * i / 10 for i in range(11))], .0022, "b_straw", 5)
    p.tube([(0, -.002, 0), (0, -.050, 0)], .0020, "b_straw", 5)
    if kind == "herb":
        # The stalks go through the string side by side, those that lean out furthest on the outside.
        foot = lambda a, d: (math.sin(math.radians(a)) * .0125 * d / 24, -.052, math.cos(math.radians(a)) * .0125 * d / 24)
        p.lathe([(.013, -.066), (.0155, -.062), (.0155, -.050), (.013, -.046)], (0, 0, 0), "b_straw", 12)
        for i in range(11):
            a, d = i * 137.5, luck.uniform(8, 24)
            long_s = luck.uniform(.17, .25)
            m = place(foot(a, d), (90 - d, a, 0))
            flora._twig(p, [tuple(m @ Vector((0, 0, -.03))), tuple(m @ Vector((0, 0, long_s * .85)))], .0014, "b_leaf", mix(colour, "#6b5a3a", .5), 3)
            for j in range(3):
                def one(turn, lean):
                    e = m @ place((0, 0, long_s * (.34 + .22 * j)), (0, 0, j * 110 + i * 30 + turn)) @ place((0, 0, 0), (-24 + lean, 0, 0))
                    flora.leaf(p, tuple(e.translation), euler(e), long_s * .42, long_s * .22, "b_leaf", colour, bend=.2, fold=.2, tip=tip, sway=.25, nu=2, nv=2, cell=flora.BROAD)
                apart(p, one)
        if k.get("flower"):
            for i in range(9):
                a, d = i * 137.5 + 68, 6 + 2.0 * i  # between the leaves
                def head(turn, lean):
                    m = place(foot(a + turn * .3, d + lean * .5), (90 - d - lean * .5, a + turn * .3, 0))
                    flora._twig(p, [tuple(m @ Vector((0, 0, -.02))), tuple(m @ Vector((0, 0, .236)))], .0014, "b_leaf", mix(colour, "#6b5a3a", .5), 3)
                    p.lathe([(0, -.006), (.012, 0), (.021, .006), (.012, .012), (0, .013)], tuple(m @ Vector((0, 0, .24))), "b_wax", 7, euler(m @ place((0, 0, 0), (90, 0, 0))), caps=False, colour=k["flower"])
                apart(p, head)
    elif kind == "lavender":
        # Bare stalks as thin as wire, a spike of whorled buds at the end of each, and what is left of the leaves by the string.
        p.lathe([(.013, -.066), (.0155, -.062), (.0155, -.050), (.013, -.046)], (0, 0, 0), "b_straw", 12)
        left = []
        for i in range(35):
            a, d = i * 137.5, 2.2 + 17.5 * math.sqrt((i + .5) / 35) + luck.uniform(-.7, .7)
            m = place((math.sin(math.radians(a)) * .0125 * d / 20, -.052, math.cos(math.radians(a)) * .0125 * d / 20), (90 - d, a, 0))
            long_s, spike, bow = luck.uniform(.185, .245), luck.uniform(.036, .054), luck.uniform(-.006, .006)
            flora._twig(p, [tuple(m @ Vector(q_)) for q_ in ((0, 0, -.030), (bow, 0, long_s * .5), (0, 0, long_s + .004))], .0010, "b_wax", mix(colour, "#6f6238", .5), 3)  # not of the leaf, which is drawn from behind too: as thin as this, its back flickers through its front
            whorls = 4
            prof = [(.0016, 0)]  # clear of the stalk
            for w in range(whorls):
                fat = .0052 * (1 - .13 * w) * luck.uniform(.88, 1.1)
                prof += [(fat, spike * (w + .42) / whorls), (fat * .56, spike * (w + .98) / whorls)]
            prof[-1] = (0, spike)
            hue = mix(k["flower"], mix(tip, "#6a6f86", luck.uniform(0, .6)), luck.uniform(.05, .45))
            p.lathe(prof, tuple(m @ Vector((0, 0, long_s))), "b_wax", 5, euler(m @ place((0, 0, 0), (90, 0, luck.uniform(0, 60)))), caps=False, colour=hue)
            if luck.random() < .45:
                # One whorl by itself further down, as they grow.
                p.lathe([(.0016, -.004), (.0040, 0), (.0016, .004)], tuple(m @ Vector((bow * .4, 0, long_s - luck.uniform(.012, .022)))), "b_wax", 5, euler(m @ place((0, 0, 0), (90, 0, 0))), caps=False, colour=hue)
            if i % 3 == 0:
                left.append((m, luck.uniform(.030, .085), luck.uniform(0, 360), luck.uniform(.038, .055)))
        for m, up_, round_, long_l in left:  # last, so that each is held against every stalk and bud
            def blade(turn, lean):
                e = m @ place((0, 0, up_), (0, 0, round_ + turn)) @ place((0, 0, 0), (-20 + lean, 0, 0))
                flora.leaf(p, tuple(e.translation), euler(e), long_l, .0052, "b_leaf", colour, bend=.18, fold=.35, tip=tip, sway=.2, nu=2, nv=2, cell=flora.BROAD)
            apart(p, blade)
    else:
        # Their dry necks go into a plait, and it hangs a little crooked.
        n, long_s = k["n"], .060 + k["n"] * k["gap"]
        core = lambda t: Vector((.006 * math.sin(t * 5 + n), -.030 - long_s * t, .005 * math.sin(t * 7)))
        steps, wide, rings_, k_ = round(long_s / .017), .0085, [], long_s / (.017 * 16)
        for j in range(steps + 1):
            c, w = core(j / steps), (1 + .13 * (-1) ** j) * (.72 if j in (0, steps) else 1)
            rings_.append([c + Vector((x * w * wide, 0, z * w * .0050)) for x, z in ((-1, 0), (-.55, 1), (.55, 1), (1, 0), (.55, -1), (-.55, -1))])
        faces, across = [], (0, .28, .72, 1, .72, .28, 0)
        for j in range(steps):
            for e in range(6):
                f_, v0, v1 = (e + 1) % 6, across[e], across[e + 1]
                faces.append(((rings_[j][e], rings_[j][f_], rings_[j + 1][f_], rings_[j + 1][e]), (cell("braid", j / steps * k_, v0), cell("braid", j / steps * k_, v1), cell("braid", (j + 1) / steps * k_, v1), cell("braid", (j + 1) / steps * k_, v0))))
        middle = lambda q: core(max(0, min(1, (-.030 - q.y) / long_s)))
        pieced(p, faces, "b_pantry", lambda q: q - middle(q), colour="#fff6e0" if kind == "garlic" else "#f0d8ac")
        p.tube([(math.cos(a) * .0085 + core(1).x, core(1).y + .010 + .0015 * math.sin(a), math.sin(a) * .0065 + core(1).z) for a in (2 * math.pi * i / 8 for i in range(9))], .0018, "b_carrot", 4, _smooth=True)
        for i in range(n):
            a, r_ = i * 2.2, k["out"]
            q_ = core(min(1, (.040 + i * k["gap"]) / long_s))
            hang_ = Vector((math.cos(a) * r_, -k["long"] * .72, math.sin(a) * r_))
            turn = euler((-hang_).to_track_quat("Y", "X").to_matrix().to_4x4())
            (onion if kind == "onion" else garlic)(p, tuple(q_ + hang_), turn, k["size"], **(dict(n=14) if kind == "onion" else {}), seed=i)


bunch("sage", .625, "herb", "#7c9477", "#b3c2a2")
bunch("marigolds", .680, "herb", "#55733a", "#8aa04f", flower="#e8872a")
bunch("onions", .795, "onion", "", "", n=5, gap=.046, out=.037, size=.80, long=.045)
bunch("garlic", .848, "garlic", "", "", n=7, gap=.034, out=.029, size=.90, long=.036)
bunch("lavender", .900, "lavender", "#75826b", "#8f86b8", flower="#7d68bd")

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
sp = r.part("spoon_pot", tuple(end(-.74, TOP + .0006, .22)), (0, 0, 0), finest=.013, touch=dict(sounds=["wood_1", "china_1"], volume=.35), lm=0)
sp.lathe([(.050, 0), (.055, .004), (.060, .060), (.056, .130), (.060, .140), (.055, .140), (.052, .128), (.055, .060), (.050, .010), (0, .009)], (0, 0, 0), "b_china", 24, colour=GLAZE[2])
for i in range(5):  # they lean on the rim: three spoons, and two to turn things with
    a = i * 1.26 + .4
    foot_, tip_ = Vector((math.cos(a) * .024, .014, math.sin(a) * .024)), Vector((math.cos(a) * .071, .268 + .026 * (i % 3), math.sin(a) * .071))
    d_, wood = (tip_ - foot_).normalized(), "b_block" if i % 2 else "b_oak"
    front_ = Vector((math.cos(a + 1.9 * (i % 3)), 0, math.sin(a + 1.9 * (i % 3))))
    front_ = (front_ - d_ * front_.dot(d_)).normalized()
    across_ = d_.cross(front_)
    sp.tube([tuple(foot_), tuple(foot_.lerp(tip_, .45)), tuple(foot_.lerp(tip_, .85)), tuple(tip_ + d_ * .006)], [.0056, .0050, .0044, .0050], wood, 7, _smooth=True)
    rings_ = []
    if i % 2:  # flat, and worn to a slant by the bottom of a pan
        for t_, w, h in ((-.004, .0050, .0046), (.010, .0110, .0038), (.022, .0205, .0030), (.050, .0235, .0022), (.066, .0240, .0013)):
            slant = .16 * (t_ > .04)
            rings_.append([tuple(tip_ + d_ * (t_ + slant * x * w) + across_ * x * w + front_ * z * h) for x, z in ((-1, -.3), (-.6, -1), (.6, -1), (1, -.3), (1, .3), (.6, 1), (-.6, 1), (-1, .3))])
    else:
        for k in range(8):
            t_ = k / 7
            w = .0215 * max(.10, math.sin(math.pi * (.09 + .87 * t_ ** .9))) ** .62
            deep, lip = .0125 * math.sin(math.pi * (.06 + .88 * t_)), .0026
            low = [(math.cos(q) * w, -math.sin(q) * (deep + lip)) for q in (math.pi * j / 6 for j in range(7))]
            top__ = [(-math.cos(q) * w * .86, -math.sin(q) * deep) for q in (math.pi * j / 4 for j in range(5))]
            rings_.append([tuple(tip_ + d_ * (.060 * t_ - .002) + across_ * x + front_ * (z + .004)) for x, z in low + top__])
    sp.loft(rings_, wood)

# -- what there is to cook -------------------------------------------------------------------------------------------------------------------------
things = r.part("counter_things", finest=.026, touch=dict(sounds=["wood_0", "tink_1"], volume=.3), loose=True)


def top_of(s, out):
    """A place on the long worktop, that far from the wall, and which way the room is from there."""
    q, yaw = by(GALLEY, s, True, 0, out)
    return q + UP * (TOP + .0006), yaw


def fried(p, white, rim, yolk):
    """The white ran out and set, thin and frilled at its edge, thicker round the yolk."""
    lobe = lambda a, x=0: 1 + .13 * math.sin(2 * a + .6) + .075 * math.sin(3 * a + 2) + .035 * math.sin(5 * a)
    far = lambda c: math.hypot(c.x, c.z) / lobe(math.atan2(c.z, c.x))
    rosette(p, [(.044, 0), (.0520, .0012), (.0525, .0030), (.0465, .0040), (.0340, .0042), (.0255, .0062), (0, .0070)], 25, "b_wax", lambda c: mix(white, rim, smooth((far(c) - .043) / .010)),
            (0, -.0213, 0), lobe, lambda a, x: .0014 * (1 + math.sin(8 * a + 1)) * smooth((x - .036) / .012))
    rosette(p, [(.0212, .0048), (.0208, .0095), (.0178, .0142), (.0110, .0174), (0, .0186)], 16, "b_wax", lambda c: mix(yolk, "#ffffff", .10 * smooth((c.y + .0060) / .004)), (.007, -.0213, .004))


# Two eggs for the pan, in a bowl with one that is hard already.
q, yaw = top_of(.612, .36)
bowl_at = place(q, (0, yaw, 0))
In(things, tuple(q), (0, yaw, 0)).lathe([(.0425, 0), (.0455, .0050), (.0700, .0210), (.0885, .0500), (.0878, .0525), (.0850, .0512), (.0700, .0255), (.0440, .0080), (0, .0070)], (0, 0, 0), "b_china", sides=34, colour=GLAZE[1])
eg, a_ = clutch(130)
egg(In(things, tuple(bowl_at @ (eg + UP * .0076)), (0, yaw + a_, 0)), "#dcb48c")
for a_, c in ((10, "#ead3b4"), (250, "#d2a27a")):
    eg, yy = clutch(a_)
    cooked("egg", tuple(bowl_at @ (eg + UP * .0078)), (0, yaw + yy, 0), lambda p: egg(p, c), lambda p: fried(p, "#fffdf4", "#d99c52", "#f5a21c"), lambda p: fried(p, "#5a4028", "#120d0a", "#3d2412"), smooth_angle=60, grab=dict(name="Egg", mass=.06, sounds=["tink_2"], volume=.2))


def mushroom(p, cap, gill, stem, k=1.0, n=18):
    """Cut off with a knife, the cap rolled in over gills that go in to the stem."""
    def shape(a, j, x, y):
        w = x * k * (1 + (.030 * math.sin(2 * a + 1) + .018 * math.sin(3 * a)) * (x > .012 or y > .03))
        return math.cos(a) * w, (y + .0010 * math.sin(2 * a + 2.2) * (x > .012 or y > .03)) * k, math.sin(a) * w

    def colour(c):
        far, y = math.hypot(c.x, c.z) / k, c.y / k
        if far < .0112 and y < .0195:
            return mix(stem, "#8a6a4c", .40 * (y < .0010) + .15 * smooth((y - .012) / .006))
        return cap(c) if callable(cap) else mix(cap, "#c9a884", smooth((far - .020) / .010) * .35 + .16 * noise.noise(Vector(c) * 130))
    spun(p, [(0, .0004), (.0086, 0), (.0102, .0012), (.0094, .0080), (.0096, .0186)], max(10, n - 6), "plain", shape=shape, colour=colour)
    spun(p, [(.0090, .0186), (.0190, .0166), (.0256, .0174)], n, "gills", shape=shape, colour=lambda c: gill, turns=2)
    spun(p, [(.0256, .0174), (.0285, .0198), (.0288, .0245), (.0245, .0325), (.0145, .0380), (0, .0396)], n, "plain", shape=shape, colour=colour)


def outline_carrot(k=1.0):
    return [(x * k, z * k) for x, z in ((0, -.036), (.006, -.022), (.0125, .004), (.0135, .014), (.016, .028), (.0085, .022), (.0065, .036), (0, .025), (-.0065, .036), (-.0085, .022), (-.016, .028), (-.0135, .014), (-.0125, .004), (-.006, -.022))]


# A board, a knife, and what has come in from under the trees.
q, yaw = top_of(.664, .37)
cb = place(q, (0, yaw + 4, 0))
things.prism([(q_.x, q_.z) for q_ in oval((0, 0, 0), (.205, 0, 0), (0, 0, .125), 28, .5)], .018, tuple(q), "b_oak", (0, yaw + 4, 0), bevel=.004)
for x, z, yy, k in ((-.115, -.045, 0, 1.0), (-.054, -.072, 100, .90)):
    cooked("mushroom", tuple(cb @ Vector((x, .0185, z))), (0, yaw + yy, 0), lambda p: mushroom(p, "#efe3cc", "#b98d78", "#f6efe0", k), lambda p: mushroom(p, seared("#b9793e", "#5b321a", .42, 70), "#4a2c1c", "#c69358", k * .90),
           lambda p: mushroom(p, "#1c1512", "#0f0c0b", "#2b1f18", k * .80, 12), smooth_angle=60, grab=dict(name="Mushroom", mass=.04, sounds=["rustle_1"], volume=.2))
for i in range(4):  # and two of them already in slices
    In(things, tuple(cb @ Vector((.010 + .024 * i, .0186, -.055 + .006 * (i % 2)))), (0, yaw + 80 + 9 * i, 0)).plate([(q_.x, q_.z) for q_ in through([(x, 0, z) for x, z in ((-.0062, 0), (.0062, 0), (.0058, .0128), (.0140, .0140), (.0222, .0160), (.0252, .0205), (.0236, .0268), (.0185, .0322), (.0100, .0358), (0, .0369), (-.0100, .0358), (-.0185, .0322), (-.0236, .0268), (-.0252, .0205), (-.0222, .0160), (-.0140, .0140), (-.0058, .0128), (-.0062, 0))], 0, 1)[0][:-1]], .0036, (0, .0040, 0), "b_pantry", (88, 0, 0), uv_all=cell("plain", .5, .5), colour=lambda c: "#f3e8d4")
ck = r.part("cooks_knife", tuple(cb @ Vector((.02, .0245, .055))), (0, yaw + 94, 90), grab=dict(name="Kitchen knife", mass=.25, tags_out=["Weapon", "Damage", "DamageSharp"], tip=[0, 0, .15], radius=.05, sounds=["metal_2"], volume=.35), loose=True, turned=True)
ck.loft([oval((0, 0, z), (.0062, 0, 0), (0, h, 0), 10, .8) for z, h in ((-.115, .008), (-.108, .0135), (-.05, .0105), (-.008, .0125), (.002, .011))], "b_dark")
ck.mesh([(-.0010, .013, 0), (.0010, .013, 0), (.0004, -.024, 0), (-.0004, -.024, 0), (-.0010, .012, .11), (.0010, .012, .11), (.0004, -.018, .12), (-.0004, -.018, .12), (0, .004, .185)], [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 8, 5), (5, 8, 6), (6, 8, 7), (7, 8, 4)], "steel")
q, yaw = top_of(.704, .33)
ml = r.part("mallet", tuple(q + UP * .0325), (0, yaw + 28, 0), grab=dict(name="Mallet, for nuts", mass=1.2, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, 0, .11], radius=.07, sounds=["wood_0", "wood_1"], volume=.45), loose=True, turned=True)
ml.lathe([(.026, -.052), (.0300, -.048), (.0325, -.030), (.0325, .030), (.0300, .048), (.026, .052)], (0, 0, .11), "b_beam", None, (0, 0, 90), sides=24)
ml.tube([(0, -.012, -.15), (0, -.008, -.02), (0, 0, .11)], [.0125, .0095, .0110], "b_oak", 9, ends="round", _smooth=True)
for x, y, z in ((-.05, .013, .10), (-.075, .013, .06), (.045, .013, .02)):  # nuts, some of them opened
    m = place(q, (0, yaw + 28, 0))
    things.ball(.0135, tuple(m @ Vector((x - .06, y, z))), "b_wax", (1, .95, 1.1), 6, colour="#9a6a3a")

# Bread to be toasted, on the board with the loaf.
CRUST = [(x, y - .054) for x, y in ((.0500, 0), (.0555, .040), (.0635, .072), (.0610, .090), (.0440, .1065), (.0185, .1130), (0, .1030))]
CRUST = [(-x, z) for x, z in CRUST[:1]] + CRUST + [(-x, z) for x, z in CRUST[-2:0:-1]]


SLICE = [(q.x, q.z) for q in through([(x, 0, z) for x, z in CRUST + CRUST[:1]], 0, 2)[0][:-1]]


def slice_(p, crust, face_c, ring=SLICE, t=.0135):
    """Cut by hand, so not quite even. The crust is a skin a few millimetres thick that stands up a little round the crumb."""
    bow_ = lambda x, z: .0011 * noise.noise(Vector((x * 26, z * 26, 4)))
    n, thin = len(ring), grown(list(ring), -.0030)
    brown = lambda c: mix(crust, mix(crust, "#3a1a0a", .55), smooth((c.z + .012) / .05 + .8 * noise.noise(Vector(c) * 42)))
    look = lambda s: lambda q: UP * s
    take(p, [(x, y + bow_(x, z), z) for y in (0, t) for x, z in ring], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "b_food", [(i * .013, y) for y in (0, t) for i in range(n)], lambda q: Vector((q.x, 0, q.z)), colour=brown, soft_to=60)
    inner = [(x + .004 * noise.noise(Vector((x * 90, z * 90, 1))), z) for x in (-.036, -.012, .012, .036) for z in (-.036, -.012, .012, .034)]
    vs, fs = cut(thin, [], inner, .012)
    for y, s in ((t, 1), (0, -1)):
        take(p, [(x, y + bow_(x, z), z) for q in (ring, thin) for x, z in q], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "b_food", [q for g in (ring, thin) for q in g], look(s), colour=brown)
        dip = lambda x, z: y + bow_(x, z) - s * (.0010 + .0010 * noise.noise(Vector((x * 60, z * 60, y * 90))))
        take(p, [(q.x, dip(q.x, q.y) if beside(q, thin) > .003 else y + bow_(q.x, q.y) - s * .0003, q.y) for q in vs], fs, "b_crumb", [tuple(q) for q in vs], look(s), colour=face_c)


lb = place(on_table(LX, LZ, .0186), (0, KY + 24, 0))
half_ = CRUST[:3] + [(.040, -.003), (.022, -.014), (.004, -.006), (-.018, -.012), (-.036, -.004)] + CRUST[-1:]
for i, (x, y, z, yy) in enumerate(((.012, .0012, .135, 8), (-.006, .0186, .128, -13))):
    at = tuple(lb @ Vector((x, y + .0009, z)))
    n_ = "bread_bit" + ("" if i == 0 else f"_{i + 1}")
    cooked("bread", at, (0, KY + 24 + yy, 0), lambda p: slice_(p, "#b9722f", "#f4e0b4"), lambda p: slice_(p, "#8a4f20", seared("#dca55c", "#a35f26", .42, 38)), lambda p: slice_(p, "#17100c", "#251a14"),
           **(dict(grab=dict(name="A slice of bread", mass=.05, sounds=["cloth_1"], volume=.2)) if COOK else dict(edible=dict(stages=[n_], returns=40, name="A slice of bread", bite="bite", crumbcolour="#e8c890"))))
    if not COOK:
        slice_(r.part("bread_bit", at, (0, KY + 24 + yy, 0), loose=True, turned=True), "#b9722f", "#f7ead0", half_)

# A small iron pan that lives on the middle ring, with batter in it. Light the ring.
sk = r.part("skillet", at_range(RINGS[1][0], HOB + .0375, RINGS[1][1]), (0, ryaw + 12, 0), solid=True, touch=dict(sounds=["metal_1"], volume=.35), loose=True, smooth_angle=50)
sk.lathe([(.082, 0), (.086, .003), (.099, .032), (.1045, .034), (.1045, .038), (.098, .037), (.084, .0075), (.074, .0055), (0, .0055)], (0, 0, 0), "b_cast", sides=32)
sk.prism([(.019, .096), (.013, .120), (.012, .165), (.0165, .200), (.012, .214), (-.012, .214), (-.0165, .200), (-.012, .165), (-.013, .120), (-.019, .096)], .010, (0, .024, 0), "b_cast", (-6, 0, 0), bevel=.003)


def pancake(p, mid, rim, fat=1.0):
    lobe = lambda a, x=0: 1 + .030 * math.sin(2 * a + .4) + .018 * math.sin(3 * a + 2) + .008 * math.sin(7 * a)
    far = lambda c: math.hypot(c.x, c.z) / lobe(math.atan2(c.z, c.x))
    # Pale where it never touched the iron, browned in a ring inside that.
    rosette(p, [(.063, 0), (.0695, .0014 * fat), (.0710, .0038 * fat), (.0690, .0062 * fat), (.0630, .0076 * fat), (.0520, .0078 * fat), (.0330, .0072 * fat), (0, .0078 * fat)], 24, "b_food",
            lambda c: mix(mid(c) if callable(mid) else mid, rim, smooth((far(c) - .056) / .010)), out=lobe, wave=lambda a, x: .0007 * math.sin(4 * a + x * 90) * fat * (0 < x < .066))


cooked("pancake", at_range(RINGS[1][0], HOB + .0375 + .0062, RINGS[1][1]), (0, ryaw, 0), lambda p: pancake(p, "#f6e8bd", "#f3e2b0", .8), lambda p: pancake(p, seared("#d08a3e", "#a55a22", .45, 55), "#f0cf8c", 1.15), lambda p: pancake(p, "#1f1612", "#0f0b09", .9),
       smooth_angle=60, grab=dict(name="Pancake", mass=.08, sounds=["cloth_1"], volume=.2))


def soup_pan(p, liquid, mat, coins, scum=None):
    """A little copper pan with something in it."""
    p.lathe([(0, 0), (.0700, 0), (.0762, .0060), (.0772, .0670), (.0815, .0716), (.0796, .0745)], (0, 0, 0), "copper", caps=False, sides=30)
    p.lathe([(.0796, .0745), (.0742, .0695), (.0738, .0490)], (0, 0, 0), "steel", caps=False, sides=30, uv_all=(0, 0))  # tinned, as far down as anybody sees
    p.tube([(0, .055, .0790), (0, .0585, .0900), (0, .066, .13), (0, .0715, .208), (0, .0722, .2165)], [.0100, .0080, .0062, .0085, .0050], "iron", None, _smooth=True, sides=8)
    p.plate([(-.0165, .046), (.0165, .046), (.0165, .066), (-.0165, .066)], .0030, (0, 0, .0760), "iron")
    for x in (-.0122, .0122):
        p.ball(.0026, (x, .056, .0792), "brass", (1, 1, .6))
    poured(p, .0738, .0500, mat, colour=liquid, mat="b_soup" if not scum else "b_food", turn=-60)
    if coins:
        in_it(p, .0500, .054, coins, seed=3)
    if scum:  # it has boiled over, and stuck
        p.lathe([(.0742, .058), (.0700, .0535), (.0400, .0528), (0, .0560)], (0, 0, 0), "b_food", 18, caps=False, wobble=.10, colour=seared(scum, "#3a2418", .3, 60))
        for i in range(5):
            a = i * 1.3 + .4
            p.tube([(math.cos(a) * .0815, .0745, math.sin(a) * .0815), (math.cos(a) * .0800, .050, math.sin(a) * .0800), (math.cos(a) * .0775, .030 - .012 * (i % 2), math.sin(a) * .0775)], [.007, .006, .004], "b_food", 5, colour=scum)


q = AB[1].lerp(AB[4], .42).lerp(AB[2].lerp(AB[3], .42), .46)
cooked("soup_pan", (q.x, TOP + .0006, q.z), (0, ryaw - 38, 0), lambda p: soup_pan(p, None, "broth", STEW), lambda p: soup_pan(p, None, "soup", STEW[:7]), lambda p: soup_pan(p, "#1a110d", "plain", (), "#130d0a"),
       takes=14, burns=30, sound="loop_simmer", edible=False, smooth_angle=50, grab=dict(name="A pan of soup", mass=.9, sounds=["metal_1"], volume=.35))


def bowl_(p, colour, full):
    p.lathe([(.0330, 0), (.0355, .0055), (.0530, .0190), (.0645, .0360), (.0702, .0515), (.0680, .0528), (.0610, .0350), (.0470, .0180), (0, .0085)], (0, 0, 0), "b_china", sides=32, colour=lambda c: mix(colour, "#f4ecd8", .45 * (c.y > .0515)))
    if full:
        poured(p, .0645, .0420, "soup", n=32)
        in_it(p, .0418, .040, ("carrot", "pea", "potato", "carrot", "pea", "carrot"), seed=2)


for i, (s, out) in enumerate(((.606, .195),)):  # clear of the post
    q, yaw = top_of(s, out)
    n_ = "soup_bowl_empty" + ("" if i == 0 else f"_{i + 1}")
    bowl_(r.part("soup_bowl", tuple(q), (0, yaw, 0), edible=dict(drink=True, hot=True, stages=[n_], returns=30, name="Carrot soup"), smooth_angle=50), GLAZE[2 + i], True)
    bowl_(r.part("soup_bowl_empty", tuple(q), (0, yaw, 0), finest=.012, loose=True, smooth_angle=50), GLAZE[2 + i], False)

# -- a bread bin, tins with lids, and biscuits for whoever finds them ----------------------------------------------------------------------------------
q, yaw = top_of(.7535, .055)  # between two of the ribs
bn = place(q, (0, yaw, 0))
binn = r.part("bread_bin", tuple(q), (0, yaw, 0), touch=dict(sounds=["metal_1"], volume=.25), loose=True, smooth_angle=60)
arc_ = lambda a, k=1.0: (.030 + .236 * k * math.sin(a), .055 + .152 * k * math.cos(a))
side_ = [(0, 0), (.262, 0), (.262, .055), *(arc_(math.radians(90 - 11.25 * i), .965) for i in range(9)), (0, .2015)]
for x in (-.200, .212):
    binn.plate(side_, .012, (x, 0, 0), "b_enamel", (0, -90, 0), bevel=.003)
binn.box((.40, .010, .255), (0, .007, .130), "b_enamel", bevel=0)
binn.box((.40, .200, .010), (0, .101, .006), "b_enamel", bevel=0)
binn.box((.414, .056, .010), (0, .028, .262), "b_enamel", bevel=.003)
binn.box((.414, .008, .036), (0, .2045, .015), "b_green", bevel=.002)
lid_ = r.part("bread_bin_lid", tuple(bn @ Vector((0, .2060, .030))), (0, yaw, 0), hinge=dict(open=-82, axis="x", seconds=.6, text="Open", sound="metal_2", shuts="metal_1"), turned=True, loose=True, smooth_angle=60)
lid_.sheet(lambda u, v: ((u - .5) * .432, arc_(v * math.pi / 2)[1] - .2060, arc_(v * math.pi / 2)[0] - .030), 1, 10, "b_enamel", thick=.0045, soft_to=60)
for s in (-1, 1):
    ear(lid_, (s * .006, -.092, .2150), (s * .030, -.038, .2050), (0, .5, 1), .030, .013, "b_green", n=6, seg=7)
lid_.tube([(-.058, -.1045, .2260), (-.054, -.1065, .2380), (-.040, -.1080, .2470), (0, -.1090, .2505), (.040, -.1080, .2470), (.054, -.1065, .2380), (.058, -.1045, .2260)], [.0052, .0046, .0050, .0064, .0050, .0046, .0052], "b_green", 8, _smooth=True)
for s in (-1, 1):  # the plate it is riveted through
    lid_.ball(.0115, (s * .058, -.1045, .2290), "b_green", (1, 1.25, .28), 8, (-12, 0, 0))


def bun(p, bitten=False):
    p.lathe([(.034, 0), (.042, .006), (.045, .018), (.039, .034), (.022, .045), (0, .048)], (0, 0, 0), "b_food", 16, wobble=.10, colour=lambda c: mix("#e3b878", "#a9622a", smooth((c.y - .008) / .026)))
    if bitten:
        for v in p.bm.verts:
            v.co.x = min(v.co.x, .010 + .010 * math.cos(v.co.z * 260))
        crumb(p, [(.0212, y, z) for z, y in ((-.036, .004), (.036, .004), (.040, .016), (.030, .033), (.010, .044), (-.010, .044), (-.030, .033), (-.040, .016))], Vector((1, 0, 0)), "#f6e6c4", .006)


for x, z, yy in ((-.115, .115, 0), (-.015, .075, 60)):
    bun(In(things, tuple(bn @ Vector((x, .0124, z))), (0, yy, 0)))
for i, (x, z) in enumerate(((.095, .100), (.005, .175))):
    n_ = "bun_bit" + ("" if i == 0 else f"_{i + 1}")
    at = tuple(bn @ Vector((x, .0124, z)))
    bun(r.part("bun", at, (0, yaw, 0), edible=dict(stages=[n_], returns=40, name="A bun", bite="bite", crumbcolour="#d99a4e"), loose=True, turned=True, smooth_angle=60))
    bun(r.part("bun_bit", at, (0, yaw, 0), loose=True, turned=True, smooth_angle=60), True)


def topper_(name, at, yaw, rad, what, mat="b_block"):
    """A lid with a knob, that comes off."""
    p = r.part(name, at, (0, yaw, 0), grab=dict(name=what, mass=.1, sounds=["wood_0"], volume=.3), loose=True, turned=True)
    p.lathe([(rad * .84, -.012), (rad * .86, 0), (rad * 1.055, .0008), (rad * 1.06, .0062), (rad * .97, .0112), (.0125, .0128)], (0, 0, 0), mat, sides=30)
    p.lathe([(.0128, .0120), (.0095, .0180), (.0150, .0268), (.0148, .0318), (.0095, .0370), (0, .0384)], (0, 0, 0), mat, caps=False, sides=15)
    return p


# Tea, coffee, sugar.
for i, (s, c, fill, h) in enumerate(((.846, "#4f6f62", "#33241a", .150), (.872, "#d9672b", "#2c170d", .135), (.898, "#e9e2cf", "#fdfaf2", .118))):
    q, yaw = top_of(s, .150)
    k = In(things, tuple(q))
    k.lathe([(.0485, 0), (.052, .005), (.052, h - .016), (.0480, h), (.0445, h), (.0450, h * .74), (0, h * .75)], (0, 0, 0), "b_china", sides=28, colour=lambda co, c=c, fill=fill, h=h, q=q: fill if co.y - q.y > h * .7 and (co - q).xz.length < .0452 and co.y - q.y < h * .8 else c)
    k.lathe([(.0534, .0300), (.0534, .0420)], (0, 0, 0), "b_china", caps=False, sides=28, colour="#f3ecda" if i < 2 else "#4f6f62")
    topper_("tin_lid", tuple(q + UP * (h + .0006)), yaw + 30 * i, .0520, "Lid")

# Biscuits: a jar of them, and three that got out.
q, yaw = top_of(.826, .330)
k = In(things, tuple(q))
k.lathe([(.054, .001), (.062, .004), (.068, .020), (.068, .095), (.058, .118), (.0555, .128), (.0585, .131)], (0, 0, 0), "glass_clear", caps=False, sides=28)
k.lathe([(.0, .0065), (.060, .0065)][::-1], (0, 0, 0), "glass_clear", 18, caps=False)


HARE_FOOD = [(0, -.0365), (.0036, -.0310), (.0070, -.0200), (.0106, -.0060), (.0133, .0060), (.0142, .0140), (.0170, .0225), (.0150, .0288), (.0096, .0252), (.0078, .0330), (.0034, .0362), (0, .0280)]
HARE_FOOD += [(-x, z) for x, z in HARE_FOOD[-2:0:-1]]
ICED = [(0, -.0300), (.0052, -.0180), (.0088, -.0050), (.0108, .0060), (.0098, .0130), (.0050, .0158), (0, .0150)]
ICED += [(-x, z) for x, z in ICED[-2:0:-1]]


def biscuit(p, bitten=False, plain=False):
    if plain:  # in the jar
        p.prism(outline_carrot(), .0085, (0, 0, 0), "b_food", bevel=0, colour="#d9a458")
        p.prism([c for c in outline_carrot(.80) if c[1] < .016], .0022, (0, .0083, 0), "b_wax", colour="#ee8a35")
        return
    out, iced = HARE_FOOD, ICED
    if bitten:  # what teeth leave
        end_ = lambda ring, y, jag: [q for q in ring[:len(ring) // 2] if q[1] < y] + jag + [q for q in ring[len(ring) // 2:] if q[1] < y]
        out = end_(out, .003, [(.0112, .0035), (.0060, .0008), (.0022, .0040), (-.0030, .0006), (-.0070, .0032), (-.0112, .0010)])
        iced = end_(iced, -.002, [(.0078, -.0008), (.0025, .0014), (-.0030, -.0022), (-.0076, -.0006)])
    # Risen a little in the oven, and browner where it is thin.
    rows = [(-.0014, 0), (.0002, .0026), (.0002, .0058), (-.0013, .0080), (-.0040, .0088)]
    p.loft([[(x, y, z) for x, z in grown(out, d)] for d, y in rows], "b_food",
           colour=lambda c: "#f0d7a0" if bitten and c.z > -.001 and .001 < c.y < .0085 else mix(mix("#e6bd78", "#c98d45", smooth(.45 + noise.noise(Vector(c) * 95))), "#a9682c", smooth((.0085 - c.y) / .006) * .75))
    # Icing: a line piped round, and the inside of it filled.
    p.loft([[(x, y, z) for x, z in grown(iced, d)] for d, y in ((.0002, .0082), (.0006, .0098), (-.0008, .0110), (-.0026, .0100))], "b_wax", colour=lambda c: "#f3943f" if c.y > .0105 else "#e67c28")
    if not bitten:
        for s, up_ in ((-1, .0265), (0, .0262), (1, .0265)):
            p.ball(.0034, (s * .0072, .0096, up_), "b_wax", (.85, .62, 2.0), 3, (0, s * 32, 0), colour="#7f9c4a")


for i in range(6):
    a = i * 2.4
    biscuit(In(k, (math.cos(a) * .026, .012 + .0098 * i, math.sin(a) * .026), (own.uniform(-10, 10), i * 77, own.uniform(-10, 10))), plain=True)
topper_("biscuit_lid", tuple(q + UP * .1316), yaw, .0600, "Lid")
q, yaw = top_of(.792, .420)
dish(things, tuple(q - UP * .0050), (0, 0, 0), .085, GLAZE[0], GLAZE[3], 36)
for i, (x, z, yy) in enumerate(((-.022, .012, 20), (.024, -.006, 150), (.004, .034, 265))):
    at = tuple(q + Vector((x, .0050 + .0088 * (i == 2), z)))
    n_ = "biscuit_bit" + ("" if i == 0 else f"_{i + 1}")
    biscuit(r.part("biscuit", at, (0, yy, 0), edible=dict(stages=[n_], returns=40, name="A carrot, more or less", bite="Burrow/crunch", crumbcolour="#d9a458"), loose=True, turned=True))
    biscuit(r.part("biscuit_bit", at, (0, yy, 0), loose=True, turned=True), True)

# -- coffee, on the other side of the sink -----------------------------------------------------------------------------------------------------------------------
cw = lambda x, z, y=.0006: tuple(end(x, TOP + y, z))
cy = yaw_of(-PT)
cp = r.part("coffee_pot", cw(1.06, .27), (0, cy - 34, 0), grab=dict(name="Coffee pot", mass=.7, pour=dict(lip=[0, .158, .122], colour="#2b1408"), sounds=["metal_1"], volume=.35), loose=True, turned=True, smooth_angle=50)
cp.lathe([(.062, 0), (.066, .003), (.065, .012), (.058, .070), (.050, .140), (.0475, .160), (.0505, .164), (.0495, .169), (.030, .180), (.010, .186), (0, .187)], (0, 0, 0), "b_china", sides=28, colour=lambda c: "#e9e2cf" if .1605 < c.y < .1695 else "#3f6579")
cp.ball(.0115, (0, .196, 0), "b_oak", (1, .95, 1), sides=10)
cp.curve([(0, .062, .052), (0, .078, .084), (0, .128, .102), (0, .162, .126)], [.0165, .0125, .0095, .0080], "b_china", 10, 4, colour="#3f6579")
cp.curve([(0, .150, -.046), (0, .160, -.082), (0, .110, -.104), (0, .050, -.092), (0, .038, -.058)], [.0062, .0070, .0075, .0070, .0062], "b_china", 7, 4, colour="#3f6579")
r.spot("bits", cw(1.06, .27, .24), of="steam", size=[.05, .08, .05], rate=2)
for i, (x, z, c, yy) in enumerate(((.86, .34, GLAZE[3], 40), (.91, .20, "#d8c8a4", 160))):
    n_ = "coffee_dry" + ("" if i == 0 else f"_{i + 1}")
    cuppa(r.part("coffee", cw(x, z), (0, yy, 0), edible=dict(drink=True, hot=True, stages=[n_], returns=25, name="Coffee"), smooth_angle=50), c, "b_coffee")
    cuppa(r.part("coffee_dry", cw(x, z), (0, yy, 0), finest=.016, loose=True, smooth_angle=50), c, None)
# Plates, drying.
rk = In(things, cw(1.47, .27), (0, cy, 0))
for z in (-.075, .075):
    rk.box((.34, .018, .020), (0, .022, z), "b_block", bevel=.003)
    for i in range(7):
        rk.tube([(-.138 + .046 * i, .028, z), (-.138 + .046 * i, .105, z * 1.12)], .0045, "b_block", 6)
for x in (-.145, .145):
    rk.box((.022, .013, .19), (x, .0065, 0), "b_block", bevel=.003)


for i, x in enumerate((-.069, .069)):
    m = place(cw(1.47, .27), (0, cy, 0)) @ place((x, .031 + .096, 0), (0, 90, 0)) @ place((0, 0, 0), (82, 0, 0))
    p = r.part("dry_plate", tuple(m.translation), euler(m), grab=dict(name="Plate", mass=.3, sounds=["china_0", "china_1"], volume=.4), shatter=dict(of="china", broken="dry_plate_bits" + ("" if i == 0 else f"_{i + 1}"), mends=600, count=24), loose=True, turned=True)
    plate_(p, .096, GLAZE[1 + i])
    sherds("dry_plate_bits", cw(1.47, .27), (GLAZE[0], GLAZE[1 + i]), .14, 7, 70 + i, .004)

# -- a carrot cake, under glass, on the dresser ------------------------------------------------------------------------------------------------------------------
CKX, CKZ, CKY = .10, .245, DH + .0008
stand = r.part("cake_stand", dat(CKX, CKY, CKZ), (0, dy_, 0), touch=dict(sounds=["china_0"], volume=.3), loose=True)
stand.lathe([(.052, 0), (.056, .004), (.026, .012), (.013, .030), (.016, .052), (.040, .062), (.112, .068), (.122, .076), (.121, .080), (.112, .0755), (0, .0745)], (0, 0, 0), "b_china", sides=36, colour=lambda c: GLAZE[3] if c.xz.length > .1125 or c.y < .006 else GLAZE[0])


def cake(p, left):
    n = max(4, round(24 * left))
    a_of = lambda i: .7 + 2 * math.pi * left * i / n
    # Spread with a knife while it turned: strokes that lean round the side, and one groove winding in over the top.
    prof = [(0, 0), (.084, 0), (.0858, .004), (.0848, .024), (.0858, .044), (.0862, .0645), (.0815, .0715), (.0735, .0722), (.0655, .0722), (.0575, .0722), (.0495, .0722), (.0415, .0724), (.0250, .0727), (0, .0730)]
    m_ = len(prof)

    def knife(i, k, x, y):
        a, calm = a_of(i), min(1, min(i, n - i) / 2)  # where it was cut it lies flat against the cut
        w = 1 + (calm * (.017 * math.sin(7 * a + y * 80) + .006 * math.sin(4 * a + 1)) if 2 <= k <= 5 else 0)
        return math.cos(a) * x * w, y + (calm * .0019 * math.cos(2 * math.pi * x / .016 - a) if 6 < k < m_ - 2 else 0), math.sin(a) * x * w
    pts = [knife(i, k, x, y) for i in range(n + 1) for k, (x, y) in enumerate(prof)]
    ring_ = lambda i, k: (i * m_ + k, i * m_ + k + 1, (i + 1) * m_ + k + 1, (i + 1) * m_ + k)
    take(p, pts, [ring_(i, k)[:3] if k == 0 else ring_(i, k)[:2] + ring_(i, k)[3:] if k == m_ - 2 else ring_(i, k) for i in range(n) for k in range(m_ - 1)], "b_wax", [(q[0], q[2]) for q in pts], lambda q: Vector((q.x, q.y - .036, q.z)), colour="#f8f0dc", soft_to=60)
    for a, s in ((a_of(0), -1), (a_of(n), 1)):
        t_ = Vector((-math.sin(a), 0, math.cos(a))) * s
        d = Vector((math.cos(a), 0, math.sin(a)))
        for y0, y1, x1, c in ((0, .0725, .0850, "#f8f0dc"), (.001, .031, .0815, "#b9692c"), (.0365, .0665, .0815, "#c27432")):
            o = t_ * (0 if y0 == 0 else .0022)
            face_ = [tuple(d * x + UP * y + o) for x, y in ((0, y0), (x1, y0), (x1, y1), (0, y1))]
            (take if y0 == 0 else crumb)(p, face_, *(([(0, 1, 2, 3)], "b_wax", [(0, 0)] * 4, lambda q, t_=t_: t_) if y0 == 0 else (t_,)), **(dict(colour=c)))
    for i in range(8):  # a carrot to each slice, in marzipan
        a = .7 + 2 * math.pi * (i + .5) / 8
        if (i + .72) / 8 < left:
            c = Vector((math.cos(a) * .058, .0775, math.sin(a) * .058))
            along = Vector((math.cos(a), 0, math.sin(a)))
            p.loft([oval(c + along * x, UP * w * .85, along.cross(UP) * w, 7) for x, w in ((-.0150, .0009), (-.0070, .0034), (.0075, .0055), (.0106, .0040))], "b_wax", colour=lambda q, c=c, along=along: "#e8772a" if (q - c).dot(along) < .004 else "#d9641c")
            for s in (-1, 1):
                p.ball(.0031, tuple(c + along * .0145 + along.cross(UP) * .0030 * s + UP * .0016), "b_wax", (.85, .75, 1.9), 3, (-18, 90 - math.degrees(a) - 26 * s, 0), colour="#6f9440")


for name, left in (("cake", .875), ("cake_half", .5), ("cake_bit", .125)):
    cake(r.part(name, dat(CKX, CKY + .0763, CKZ), (0, dy_ + 150, 0), smooth_angle=50, **(dict(edible=dict(stages=["cake_half", "cake_bit"], returns=60, name="Carrot cake", bite="bite", crumbcolour="#c98a4a")) if name == "cake" else dict(loose=True))), left)
dome = r.part("cake_dome", dat(CKX, CKY + .0770, CKZ), (0, dy_, 0), grab=dict(name="Glass cover", mass=.5, sounds=["tink_1"], volume=.4), shatter=dict(of="glass", broken="cake_dome_bits", mends=600, count=34), loose=True, turned=True)
dome.lathe([(.1045, 0), (.1060, .004), (.1045, .010), (.1035, .070), (.093, .098), (.066, .116), (.030, .124), (.009, .126)], (0, 0, 0), "glass_clear", caps=False, sides=32)
dome.lathe([(.009, .125), (.007, .132), (.0145, .142), (.011, .151), (0, .153)], (0, 0, 0), "glass_clear", 14, caps=False)
sherds("cake_dome_bits", dat(CKX, CKY, CKZ + .2), ("#dfeeee", "#eef6f4"), .15, 9, 91, .003)

# -- behind the doors ---------------------------------------------------------------------------------------------------------------------------------------------------
inside_ = lambda name, i, x, level, z, yaw=0: In(stores, in_run(name, i, x, level, z), (0, yaw_of(RUNS[name][0].m.to_3x3() @ Vector((0, 0, 1))) + yaw, 0))
run_yaw = lambda name: yaw_of(RUNS[name][0].m.to_3x3() @ Vector((0, 0, 1)))
JARL = [(.041, .001), (.048, .012), (.048, .095), (.038, .117)]
# By the range: iron that takes two hands, and trays.
kx_ = in_run("left", 0, .03, 0, .235)
cs = r.part("casserole", kx_, (0, run_yaw("left"), 0), grab=dict(name="Iron casserole", mass=4, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .06, 0], radius=.14, sounds=["metal_1", "metal_3"], volume=.55), loose=True, turned=True, smooth_angle=50)
cs.lathe([(.098, 0), (.108, .004), (.122, .040), (.125, .098), (.128, .102), (.121, .104), (.117, .098), (.114, .040), (.100, .011), (0, .010)], (0, 0, 0), "b_kettle", sides=32, colour=lambda c: "#ffffff" if c.xz.length > .1195 or c.y < .003 else "#fff0dc")
for s in (-1, 1):
    cs.tube([(s * .120, .082, -.034), (s * .152, .086, -.028), (s * .158, .087, 0), (s * .152, .086, .028), (s * .120, .082, .034)], .0070, "b_kettle", 7, _smooth=True)
cl = r.part("casserole_lid", tuple(Vector(kx_) + UP * .1045), (0, run_yaw("left"), 0), grab=dict(name="Its lid", mass=1.6, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, 0, 0], radius=.12, sounds=["metal_1", "metal_3"], volume=.5), loose=True, turned=True, smooth_angle=50)
cl.lathe([(.116, -.006), (.118, 0), (.127, .0005), (.127, .006), (.100, .016), (.045, .024), (0, .026)], (0, 0, 0), "b_kettle", sides=32)
cl.lathe([(.0125, .0240), (.0080, .0310), (.0185, .0400), (.0185, .0460), (0, .0503)], (0, 0, 0), "brass", caps=False, sides=16)
for i in range(2):
    t = inside_("left", 0, 0, 1, .29 - .004 * i)
    t.box((.36, .004, .26), (0, .004 + .011 * i, 0), "steel", bevel=0)
    for s in (-1, 1):
        t.box((.36, .012, .004), (0, .010 + .011 * i, s * .130), "steel", bevel=0)
tr = r.part("baking_tray", in_run("left", 0, .01, 1, .285), (0, run_yaw("left"), 0), grab=dict(name="Baking tray", mass=.5, tags_out=["Weapon", "Damage", "DamageBlunt"], radius=.12, sounds=["metal_0", "metal_1"], volume=.55), loose=True, turned=True)
# Pressed out of one sheet: round corners, sides that lean out, and the edge rolled over a wire. Years of fat have gone brown on it.
corner_ = lambda w, h, c, y: [(sx * (w - c) + c * math.cos(q), y, sz * (h - c) + c * math.sin(q)) for sx, sz, q0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for q in (math.radians(q0 + 30 * i) for i in range(4))]
tr.loft([corner_(w, h, c, y + .0285) for w, h, c, y in ((.160, .110, .020, 0), (.1655, .1155, .024, .0025), (.1735, .1235, .030, .0150), (.1775, .1275, .033, .0158), (.1785, .1285, .034, .0180), (.1765, .1265, .032, .0198), (.1735, .1235, .030, .0185),
         (.1650, .1150, .023, .0050), (.1590, .1090, .019, .0026), (.110, .064, .012, .0031), (.045, .022, .008, .0028))], "b_cast",
        colour=lambda c: mix("#ffffff", "#c07038", smooth(.30 + 1.1 * noise.noise(Vector(c) * 16)) * (.35 + .65 * smooth((abs(c.x) - .09) / .06))))


def tin_(p, skin, plain=False, turn=0):
    """Rolled out of tinplate: a bead round each end where the lid is folded on, ribs so that it keeps its shape, a lid pressed in rings,
    and a printed label pasted round it."""
    if plain:  # at the back, behind the others
        p.lathe([(.0365, 0), (.0336, .0045), (.0336, .0985), (.0368, .1015), (.0338, .1000), (0, .1000)], (0, 0, 0), "steel", sides=16)
    else:
        p.lathe([(.0352, 0), (.0369, .0016), (.0345, .0044), (.0352, .0082), (.0338, .0115), (.0338, .0918), (.0352, .0948), (.0345, .0986), (.0369, .1012), (.0354, .1030), (.0338, .1002), (.0294, .0996), (.0278, .1004), (0, .0999)], (0, 0, 0), "steel", sides=26)
    spun(p, [(.0352, .0125), (.0352, .0905)], 16 if plain else 26, skin, rot=(0, turn, 0))


for i, (x, z) in enumerate(((-.13, .20), (-.05, .24), (-.12, .29), (.04, .31))):
    tin_(inside_("right", 0, x, 0, z), ("tomatoes", "corn", "peas", "carrots")[i], plain=True, turn=i * 40)
for i, (x, z, y) in enumerate(((.05, .19, 0), (-.085, .245, .1036))):
    at = Vector(in_run("right", 0, x, 0, z)) + UP * y
    tin_(In(r.part("tin", tuple(at), (0, run_yaw("right") + 40 * i, 0), grab=dict(name=("Carrots, in syrup", "Peas")[i], mass=.8, tags_out=["Weapon", "Damage", "DamageBlunt"], radius=.055, sounds=["metal_0"], volume=.4), loose=True, turned=True)), ("carrots", "peas")[i])
for i, x in enumerate((-.10, .06)):
    jar_(inside_("right", 0, x, 1, .24 + .04 * (i % 2)), (0, 0, 0), .09, FILL[i + 2][0], FILL[i][1], 1.0, dark=True)
b0 = inside_("right", 1, -.02, 0, .24)  # bowls, one in another
for i, (rad, c) in enumerate(((.140, GLAZE[0]), (.118, GLAZE[1]), (.096, GLAZE[2]))):
    b0.lathe([*([(rad * .5, 0), (rad * .55, .003), (rad * .9, .05)] if i == 0 else [(rad * .94, .070 + .008 * i)]), (rad, .092 + .008 * i), (rad * .965, .093 + .008 * i), (rad * .85, .052 + .008 * i), (0, .012 + .006 * i)], (0, 0, 0), "b_china", 22, colour=c)
garment(inside_("right", 2, -.03, 0, .25), [(.002, 0, 0, .095, .080), (.03, 0, 0, .118, .095), (.13, 0, 0, .120, .098), (.19, 0, 0, .108, .090), (.205, 0, 0, .112, .094), (.198, 0, 0, .098, .082), (.165, 0, 0, .09, .075)], "b_paper", 12, .04)
for i in range(4):
    In(stores, tuple(Vector(in_run("right", 2, -.075 + .032 * i, 0, .235 + .02 * (i % 2))) + UP * .10), (-6 + 4 * i, i * 50, 8 - 5 * i)).lathe([(.006, 0), (.0165, .115), (.013, .126), (0, .128)], (0, 0, 0), "b_wax", 9, colour="#e07a2e")
for i, x in enumerate((-.09, .07)):
    jar_(inside_("right", 2, x, 1, .26), (0, 0, 0), .09, FILL[6 - i][0], FILL[i + 1][1], .95, dark=True)

# By the sink: something cold, cloths, plates.
BB = [(.031, 0), (.035, .003), (.036, .012), (.036, .150), (.030, .176), (.0165, .205), (.0140, .250), (.0170, .252), (.0170, .262), (.0140, .262)]
for name, words, full in (("elderflower", dict(edible=dict(drink=True, cold=True, stages=["elderflower_dry"], returns=30, name="Elderflower")), True), ("elderflower_dry", {}, False)):
    p = r.part(name, in_run("sink", 0, .06, 0, .18), (0, 0, 0), loose=True, **words)
    p.lathe(BB, (0, 0, 0), "glass_clear", caps=False, sides=22)
    p.lathe([(.0368, .055), (.0368, .110)], (0, 0, 0), "b_paper", sides=22, caps=False, colour="#cfd9b0")
    if full:
        p.lathe([(0, .004), (.0325, .005), (.0335, .012), (.0335, .149), (.0275, .174), (.0140, .204), (0, .206)], (0, 0, 0), "b_wax", sides=18, colour="#dfe3a0")
for i, x in enumerate((-.13, -.045, .04)):
    s0 = inside_("sink", 0, x, 0, .27)
    s0.lathe([BB[0], *BB[2:5], (.0165, .205), (.0150, .262), (0, .262)], (0, 0, 0), "b_wax", 12, colour=("#5b7a4a", "#6a4a34", "#c9cf8e")[i])
folded = lambda I, cols, w=.24, d=.17, h=.026: [I.box((w - .008 * (i % 2), h, d), (0, h / 2 + (h + .0006) * i, 0), "b_paper", (0, 3 * (-1) ** i, 0), bevel=0 if h > .03 else .006, colour=c) for i, c in enumerate(cols)]
folded(inside_("sink", 0, 0, 1, .27), ("#e9dfc8", "#d9672b", "#7d9fb5", "#e9dfc8"))
p0 = inside_("sink", 1, 0, 1, .27)
for i in range(4):
    p0.lathe([(.060, 0), (.066, .003), (.108, .016), *([(.105, .018), (.062, .007), (0, .006)] if i == 3 else [(.095, .0135)])], (0, .0092 * i, 0), "b_china", 20, caps=False, colour=GLAZE[(0, 1, 0, 3)[i]])
inside_("sink", 1, 0, 0, .27).lathe([(.085, 0), (.092, .004), (.142, .085), (.150, .088), (.147, .093), (.136, .088), (.085, .012), (0, .010)], (0, 0, 0), "b_block", 20, scale=(1, 1, .86))
for i in range(4):
    In(stores, tuple(Vector(in_run("sink", 1, -.055 + .036 * i, 0, .24 + .05 * (i % 2))) + UP * (.030 + .016 * (i % 2))), (12, i * 70, 9)).lathe([(.008, 0), (.030, .016), (.034, .032), (.020, .054), (.005, .066), (0, .080)], (0, 0, 0), "b_wax", 10, colour="#b8703a")
j0 = inside_("sink", 2, .02, 0, .25)  # a crock of something that is not ready
j0.lathe([(.085, 0), (.095, .008), (.115, .08), (.112, .17), (.085, .205), (.088, .215), (.0, .215)], (0, 0, 0), "b_china", 24, colour=lambda c: "#8a6a4a" if c.y - j0.m.translation.y > .115 else "#cdbb98")
garment(In(j0, (0, .206, 0)), [(-.030, 0, 0, .118, .118), (-.004, 0, 0, .094, .094), (.012, 0, 0, .090, .090), (.018, 0, 0, .040, .040)], "b_paper", 12, .05)
for i in range(2):
    jar_(inside_("sink", 2, -.09 + .15 * i, 1, .26), (0, 0, 0), .09, FILL[(i * 3) % 7][0], FILL[i + 3][1], .98, dark=True)
bk_ = r.part("bucket", tuple(end(-.13, .125, DEEP - .22)), (0, cy + 20, 0), grab=dict(name="Bucket", mass=.9, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .08, 0], radius=.11, sounds=["metal_0", "metal_1"], volume=.5), loose=True, turned=True, smooth_angle=50)
# Two swages to stiffen it, a foot to stand on, a rolled rim, and a bail that hooks through riveted ears.
bk_.lathe([(.079, .007), (.0835, 0), (.0862, .0015), (.0848, .011), (.0903, .054), (.0932, .060), (.0918, .066), (.1010, .136), (.1042, .142), (.1030, .148), (.1052, .164), (.1100, .1670), (.1086, .1730), (.1045, .1715), (.0826, .014), (0, .012)], (0, 0, 0), "steel", sides=26)
for s in (-1, 1):
    bk_.plate([(-.013, .118), (.013, .118), (.013, .148), (.007, .160), (-.007, .160), (-.013, .148)], .0025, (s * .1045, 0, 0), "steel", (0, s * 90, 0))
    for z, y in ((-.0075, .126), (.0075, .126)):
        bk_.ball(.0030, (s * .1072, y, z), "steel", (.6, 1, 1), 3)
    bk_.tube([(s * .1160, .1440, 0), (s * .1085, .1455, 0), (s * .1150, .1505, .002)], .0030, "iron", 5)
bk_.curve([(-.1150, .1505, .002), (-.1150, .1700, .036), (-.082, .1840, .088), (0, .1880, .116), (.082, .1840, .088), (.1150, .1700, .036), (.1150, .1505, .002)], .0030, "iron", 5, 3)
bk_.tube([(-.040, .1872, .1085), (0, .1880, .1160), (.040, .1872, .1085)], [.0072, .0085, .0072], "b_beam", 8, _smooth=True)
sb = In(stores, tuple(end(.16, .125, DEEP - .20)), (0, cy, 0))
sb.box((.14, .020, .050), (0, .032, 0), "b_block", (0, 24, 0), bevel=0)
sb.box((.13, .022, .042), (0, .011, 0), "b_straw", (0, 24, 0), bevel=0)
sb.box((.075, .028, .048), (.02, .014, -.10), "b_wax", (0, -12, 0), bevel=.008, colour="#b9cf9a")

# The dresser: cloths, games for when it rains, glasses for afterwards.
ds = lambda x, y, z: In(stores, dat(x, y, z), (0, dy_, 0))
folded(ds(-.487, .3675, .20), ("#e9dfc8", "#4f6f62", "#e9dfc8", "#d9672b"), .30, .21, .024)
folded(ds(-.487, .0975, .22), ("#8f5b40", "#e9dfc8", "#3d7a86"), .32, .26, .050)
for i, (w, h, c) in enumerate(((.34, .045, "#4f6f62"), (.30, .038, "#b5442f"), (.32, .030, "#dcae52"))):
    g = ds(0, .3675 + (0, .0455, .0840)[i], .20)
    g.box((w, h, .24), (0, h / 2, 0), "b_paper", (0, (3, -5, 2)[i], 0), bevel=0, colour=c)
    g.box((w * .7, h * .6, .002), (0, h / 2, .1225), "b_paper", (0, (3, -5, 2)[i], 0), bevel=0, colour="#f1e8d2")
for i in range(3):
    ds(-.13 + .13 * i, .0975, .22).lathe([(.050, 0), (.054, .004), (.056, .11), (.030, .150), (.022, .175), (.026, .180), (0, .182)], (0, 0, 0), "b_china", 16, colour=("#8a6a4a", "#cdbb98", "#5f8190")[i])
for i in range(2):
    ds(.42 + .11 * i, .3675, .22 - .04 * (i % 2)).lathe([(.013, 0), (.0105, .02), (.004, .045), (.0045, .075), (.026, .095), (.030, .125), (.0275, .150), (.026, .150), (0, .098)], (0, 0, 0), "b_wax", 12, colour=("#cfe0dc", "#e6d3b4")[i % 2])
garment(ds(.56, .0975, .22), [(.002, 0, 0, .070, .060), (.03, 0, 0, .085, .072), (.11, 0, 0, .086, .072), (.165, 0, 0, .050, .045), (.175, 0, 0, .030, .028), (.20, 0, 0, .046, .040)], "b_paper", 12, .06)


# And in the drawers.
def cutlery(I, w):
    for x in (-w / 6, w / 6):
        I.box((.006, .036, .30), (x, .018, -.22), "b_block", bevel=0)
    for j in range(3):
        for i in range(3):
            x, z = (j - 1) * w / 3 + (i - 1) * .026, -.20 - .008 * (i % 2)
            I.box((.009, .003, .13), (x, .0045, z - .02), "steel", (0, own.uniform(-3, 3), 0), bevel=0, taper=.7)
            if j == 0:
                I.ball(.013, (x, .006, z + .058), "steel", (1, .35, 1.5), 8)
            elif j == 1:
                for k in (-1, 0, 1):
                    I.box((.0026, .003, .05), (x + k * .0055, .0045, z + .068), "steel", bevel=0)
            else:
                I.box((.016, .002, .08), (x, .0045, z + .080), "steel", bevel=0)


def cloths(I, w, cols=("#e9dfc8", "#7d9fb5", "#d9672b")):
    for i, c in enumerate(cols):
        I.box((w / 3 - .014, .034, .20), ((i - 1) * w / 3, .018, -.17), "b_paper", (0, own.uniform(-3, 3), 0), bevel=.010, colour=c)
        I.box((w / 3 - .008, .036, .018), ((i - 1) * w / 3, .0205, -.11), "b_paper", bevel=0, colour="#f6efe0" if i else "#d9672b")


def packets(I, w):
    """Seeds, in the order that they go in."""
    for i in range(6):
        I.box((.070, .096, .003), (-w / 2 + .055 + (i % 3) * (w - .11) / 2, .040, -.10 - .10 * (i // 3)), "b_paper", (58, own.uniform(-8, 8), 0), bevel=0, colour=("#d9672b", "#6f9440", "#c6402f", "#dcae52", "#8f86b8", "#4f6f62")[i])
    I.ball(.028, (w / 2 - .06, .029, -.33), "b_straw", (1, 1, 1), 12)


def spoons(I, w):
    for i in range(4):
        x, a = -w / 2 + .05 + i * .045, own.uniform(-5, 5)
        I.tube([(x, .008, -.36), (x + .012, .009, -.14)], [.0045, .0055], "b_paper", 6, colour=("#7a4c2a", "#c9955c")[i % 2])
        I.ball(.020, (x + .014, .010, -.105), "b_paper", (1, .36, 1.5), 10)
    x = w / 2 - .07  # a whisk
    I.tube([(x, .024, -.36), (x, .024, -.25)], .0075, "b_oak", 7, ends="round")
    for k in range(2):
        a = k * math.pi / 2
        I.curve([(x, .024, -.25), (x + math.cos(a) * .024, .024 + math.sin(a) * .020, -.19), (x, .024, -.125), (x - math.cos(a) * .024, .024 - math.sin(a) * .020, -.19), (x, .024, -.25)], .0016, "steel", 4, 2)


def candles(I, w):
    for i in range(4):
        I.tube([(-w / 2 + .05 + .026 * i, .012, -.30), (-w / 2 + .05 + .026 * i, .012, -.10)], .0095, "b_wax", 8, colour=("#f3ead2", "#d9672b", "#f3ead2")[i % 3])
    I.box((.080, .026, .11), (w / 2 - .075, .0135, -.18), "b_paper", (0, 14, 0), bevel=0, colour="#3d7a86")
    I.lathe([(.022, 0), (.022, .030)], (w / 2 - .06, .0004, -.32), "b_straw", 12)


for (name, i), fill in {("left", 0): cutlery, ("right", 0): spoons, ("right", 1): cloths, ("right", 2): packets, ("sink", 0): cloths, ("sink", 1): candles, ("sink", 2): packets}.items():
    fill(*RUNS[name][3][i])
for i, fill in enumerate((candles, cloths, lambda I, w: cloths(I, w, ("#4f6f62", "#e9dfc8", "#c6402f")))):
    fill(*RUNS["dresser"][i])

# The larder has things to take as well: eggs for throwing, cheese, potatoes.
for i, c in enumerate(("#ead9be", "#c99a72")):
    q, yaw = clutch(30 + 120 * i, 1)
    q += Vector(inl(.30, LV[1], .23)) + UP * .0095
    p = r.part("fresh_egg", tuple(q), (0, yaw, 0), grab=dict(name="Egg, fresh", mass=.06, sounds=["tink_2"], volume=.2), shatter=dict(of="china", broken="egg_mess" + ("" if i == 0 else f"_{i + 1}"), mends=300, count=10, shardcolour="#f3e3c8"), loose=True, turned=True)
    egg(p, c)
    p = r.part("egg_mess", tuple(q), loose=True, turned=True)
    p.lathe([(.058, .0004), (.052, .002), (.020, .003), (0, .0032)], (0, 0, 0), "b_wax", 16, caps=False, wobble=.40, colour="#efe6c0")
    p.lathe([(.022, .002), (.018, .009), (.008, .013), (0, .0135)], (.008, 0, -.006), "b_wax", 12, caps=False, wobble=.12, colour="#f2a01e")
    for k in range(2):
        a = k * 2.6 + i
        p.lathe([(.0025, .004), (.012, .009), (.015, .017), (.0140, .0165), (.011, .0100), (0, .0055)], (math.cos(a) * .036, .001, math.sin(a) * .036), "b_wax", 7, (own.uniform(-50, 50), 0, own.uniform(-50, 50)), caps=False, colour=c)
cz = inl(.60, LV[2], .20)
wedge = [(0, 0), (.095, -.030), (.102, 0), (.095, .030)]
for name, ring, words in (("cheese", wedge, dict(edible=dict(stages=["cheese_bit"], returns=40, name="Cheese", bite="bite", crumbcolour="#efc75e"))), ("cheese_bit", [(.040, -.0125), (.095, -.030), (.102, 0), (.095, .030), (.046, .0145), (.054, .004), (.046, -.004)], {})):
    p = r.part(name, cz, (0, lyaw + 200, 0), loose=True, turned=True, **words)
    # From a wheel that was dipped in wax. It was cut with a wire, sweats a little by the rind, and crumbles at the corners.
    arc = [(math.cos(a) * .1000, math.sin(a) * .1000) for a in (math.radians(17.5 * (i - 3) / 3) for i in range(7))]
    rind = [(math.cos(a) * .1000, math.sin(a) * .1000) for a in (math.radians(18.1 * (i - 3) / 3) for i in range(7))]  # a little proud of the cut
    side = [(.0745, .0232), (.0490, .0153), (.0255, .0078)]
    tip = [(.0042, .0018), (.0042, -.0018)] if name == "cheese" else [(.0480, .0125), (.0545, .0060), (.0480, .0004), (.0530, -.0065), (.0465, -.0122)]
    ring = [*arc, *(q for q in side if name == "cheese" or q[0] > .06), *tip, *((x, -z) for x, z in side[::-1] if name == "cheese" or x > .06)]
    nick = lambda x, y, z: .0011 * smooth((.090 - x) / .015) * noise.noise(Vector((x * 70, y * 70, z * 70 + 3)))
    p.loft([[(x + nick(x, y, z), y + nick(z, x, y) * (y > .04), z + nick(y, z, x)) for x, z in grown(ring, d)] for d, y in ((-.0018, .0004), (0, .0020), (.0003, .0180), (-.0004, .0350), (0, .0500), (-.0018, .0520))], "b_food",
           colour=lambda c: mix(mix("#f3d27a", "#e2ac45", smooth((c.x - .066) / .034)), "#fff0b8", .5 * smooth(.35 + 1.4 * noise.noise(Vector(c) * 60))))
    p.loft([[(x, y, z) for x, z in [*((a * k, b * k) for a, b in rind for k in (1.026,)), *((a * .950, b * .950) for a, b in rind[::-1])]] for y in (.0006, .0530)], "b_wax", colour="#c8502a", soft=False)
for i, (x, z) in enumerate(((.50, .12), (.42, .15))):
    p = r.part("potato", tuple(Vector(inl(x, LV[0], z)) + UP * .028), (0, 40 + 90 * i, 0), grab=dict(name="Potato", mass=.3, sounds=["rustle_1"], volume=.3), loose=True, turned=True, smooth_angle=60)
    veg(p, "potato_fine", (0, 0, 0))

# -- and what grows on it ----------------------------------------------------------------------------------------------------------------------
wild = random.Random(21)
r.mat("b_fur", "#94704a", tex="carpet", tile=.3, gloss=.05, wrap=.6)
grow = r.part("growing", loose=True, lm=0)
here = lambda x, z: Vector((x, hill(x, z) - .02, z))


def blade(q, tall, lean, c, tip, wide=.062, yaw=None, nv=2):
    flora.leaf(grow, tuple(q), (-lean, wild.uniform(0, 360) if yaw is None else yaw, 0), tall, tall * wide + .005, "b_leaf", c, bend=wild.uniform(.08, .5), fold=0, tip=tip, nu=1, nv=nv, cell=None, sway=.6)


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
for i in range(130):
    d = .10 + 4.2 * wild.random() ** 1.9
    x = WC.x + wild.uniform(-1, 1) * (1.05 + .62 * d)
    if d > 1.4 and abs(x - path_x(OUT + d)) < .42:
        continue
    q, tall = here(x, OUT + d), wild.uniform(.12, .24) + .10 * smooth(abs(x - WC.x) - .35)
    for _ in range(4 if d < 1.5 else 3):
        blade(q + Vector((wild.uniform(-.05, .05), -.012, wild.uniform(-.05, .05))), tall * wild.uniform(.6, 1.15), wild.uniform(60, 86), *wild.choice(GR), nv=2 if d < .5 else 1)
thick_ = random.Random(77)
for i in range(120):  # and short, between that and the fence, where it is only seen as not being bare
    d = 1.0 + 9.0 * thick_.random() ** 1.3
    x = WC.x + thick_.uniform(-1, 1) * (1.0 + .72 * d)
    if abs(x - path_x(OUT + d)) < .5 or -5.3 < x < -1.6 and OUT + d > 11.9:
        continue
    q, tall = here(x, OUT + d), thick_.uniform(.12, .22) + .018 * d
    for k in range(3 if d < 4 else 2):
        flora.leaf(grow, tuple(q + Vector((thick_.uniform(-.10, .10), -.012, thick_.uniform(-.06, .06)))), (-thick_.uniform(52, 82), thick_.uniform(0, 360), 0), tall * thick_.uniform(.7, 1.1), tall * .13, "b_leaf", GR[k][0], bend=.3, fold=0, tip=GR[k][1], nu=1, nv=1, cell=None, sway=.4)
for i in range(34):  # clover, four leaves only the once
    q = here(WC.x + wild.uniform(-1.0, 1.0), OUT + wild.uniform(.05, .55))
    up_ = wild.uniform(.035, .075)
    for k in range(4 if i == 17 else 3):
        flora.leaf(grow, tuple(q + UP * up_), (-12, i * 50 + k * (90 if i == 17 else 120), 0), .030, .032, "b_leaf", "#4d8a3a", bend=0, fold=.1, tip="#86b85a", nu=1, nv=1, sway=.3)
for i in range(50):  # and by the little one
    q = here(PC.x + wild.uniform(-1.3, 1.1), OUT + .35 + 3.2 * wild.random() ** 1.5)
    for _ in range(3):
        blade(q + Vector((wild.uniform(-.06, .06), -.012, wild.uniform(-.06, .06))), wild.uniform(.16, .36), wild.uniform(60, 84), *wild.choice(GR))
KINDS = ("daisy", "daisy", "buttercup", "clover", "cornflower", "daisy", "buttercup", "poppy")
for i in range(62):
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
    for k in range(17):
        t = k / 16
        a = k * 137.5 + i * 40
        m = place(tuple(q.lerp(top_, .48 + .50 * t)), (112, a, 0))
        s = 1 - .72 * t
        grow.lathe([(.008 * s, 0), (.028 * s, .034 * s), (.040 * s, .085 * s)], tuple(m.translation), "b_leaf", 6, (112, a, 0), caps=False, colour=mix("#d774ae", "#f3cfe2", t), uv_all=flora.solid(), sway=.3)
for x, z, tall, k in TREES:
    q = here(x, z)
    top_ = q + Vector((.25, tall, -.1))
    grow.curve([tuple(q - UP * .2), tuple(q + Vector((-.06, tall * .4, 0))), tuple(top_), tuple(top_ + Vector((.2, k * .7, .1)))], [.24, .16, .13, .05], "b_root", 7, 2)
    for e in (-1, 1):
        grow.curve([tuple(q + UP * tall * .8 + Vector((.18, 0, 0))), tuple(top_ + Vector((e * k * .4, k * .25, .1 * e))), tuple(top_ + Vector((e * k * .7, k * .55, .2 * e)))], [.09, .06, .03], "b_root", 5, 1)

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
                yond.tube([tuple(stand_at(xs[i - 1]) + UP * (h_ + wild.uniform(-.04, .04)) - Vector((0, 0, .05))), tuple(stand_at(x) + UP * (h_ + wild.uniform(-.04, .04)) - Vector((0, 0, .05)))], .042, "b_root", 4)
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
        yond.lathe([(.026, -.02), (.024, .02), (0, .03)], tuple(q - UP * .015), "b_carrot", 5)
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
yond.lathe([(.26, 1.7), (.24, 2.75), (.32, 2.8), (.32, 2.9), (.17, 2.92), (.15, 3.25), (.12, 3.25), (.12, 3.0)], tuple(HM + Vector((1.1, 0, .3))), "b_cotta", 12, caps=False, colour="#a8674a")
r.spot("bits", tuple(HM + Vector((1.1, 3.6, .3))), of="smoke", size=[.2, .4, .2], rate=2)
for i in range(6):
    t = (i + .5) / 6
    q = here(face_.x + (gx - face_.x) * t ** 1.2, face_.z - .5 - (face_.z - 20.2) * t)
    yond.rock(.34, tuple(q + UP * .02), "limestone", (1.2, .2, .9), detail=1, colour="#d9cfb6")
hare(yond, tuple(here(1.05, 12.0)), 200, 1.9, "b_fur")
hare(yond, tuple(here(-1.35, 13.6)), -75, 1.7, "b_fur")

# Six tiles that were left over from the hearth, too good to throw away.
fc, ft, fn = HALL.frame(0)
spare = r.part("spare_tiles", tuple(fc + fn * 1.70 + UP * 1.46), (0, yaw_of(ft), 1.2), touch=dict(sounds=["china_1"], volume=.3))
spare.box((2 * TW + .032, 3 * TW + .032, .008), (0, 0, .0085), "b_dark", bevel=0)  # let into the frame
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
def hang2(u, v):
    """The bib is held flat by its strap; from the waist down it falls in folds, deepest at the hem."""
    k, fall = 2 * u - 1, smooth((v - .30) / .55)
    wide = (.095 + .150 * smooth((v - .22) / .16)) * (1 - .13 * v)
    return k * wide, -.19 - .70 * v + .015 * math.cos(k * 3) - .012 * fall * math.cos(k * 9.5 + .6), .031 + .005 * math.sin(k * 2.2 + 1) * (1 - fall) + fall * (.012 + .015 * math.sin(k * 9.5 + .6) + .006 * math.sin(k * 17 + 2))


cloth(apr, hang2, 16, [(0, .045, 1, "#e9dfc8", 2), (.045, .24, 2, "#e9dfc8", 1), (.24, .44, 4, "#e9dfc8", 1), (.44, .945, 4, "#e9dfc8", 1), (.945, 1, 1, "#4f6f62", 2)], .0026, "b_paper", (0, 0, 1))
for s in (0, 1):  # bound along both sides
    apr.tube([hang2(s, v) for v in (0, .10, .22, .27, .32, .38, .50, .65, .80, 1)], .0034, "b_paper", 4, _smooth=True, colour="#4f6f62")
on_apron = lambda u, v, out: (lambda q: (q[0], q[1], q[2] + out))(hang2(u, v))
apr.sheet(lambda u, v: on_apron(.25 + .50 * (1 - u) - .025 * (1 - 2 * u) * v, .47 + .24 * v - .012 * abs(2 * u - 1) * v, .0085), 6, 4, "b_paper", thick=.003, colour="#d9672b")
apr.sheet(lambda u, v: on_apron(.245 + .51 * (1 - u), .455 + .030 * v, .0125), 6, 1, "b_paper", thick=.003, colour="#f6ecd4")
for ring, c in ((CARROT[:3] + CARROT[3:5] + CARROT[-2:], "#f3b25c"), ([(-.0085, .022), (-.0065, .036), (0, .025), (.0065, .036), (.0085, .022), (0, .018)], "#6f9440")):  # a carrot sewn on the pocket
    pts = [on_apron(.5 + x * 1.75 * 2.0, .59 - z * 1.9, .0155) for x, z in ring]
    take(apr, pts, [tuple(range(len(pts)))], "b_paper", [(0, 0)] * len(pts), lambda q: Vector((0, 0, 1)), colour=c)
for s in (-1, 1):  # strings
    a = on_apron(.5 + .49 * s, .36, .004)
    apr.curve([a, (a[0] + s * .022, a[1] - .045, a[2] - .004), (a[0] + s * .012, a[1] - .16, a[2] + .008), (a[0] + s * .026, a[1] - .30 - .04 * s, a[2])], .0042, "b_carrot", 5, 3)
broom = r.part("broom", dat(-1.36, 0, .27), (0, dy_, 0), grab=dict(name="Broom", mass=.8, sounds=["wood_1"], volume=.35), loose=True, turned=True, smooth_angle=60)
br_ = In(broom, (0, -.020, 0), (-10, 0, 5))
br_.tube([(0, .30, 0), (.006, .85, .003), (0, 1.36, 0)], [.0135, .0125, .0135], "b_oak", 9, _smooth=True)
bristles(br_, [(.380, .017, .017), (.320, .031, .028), (.262, .060, .0325), (.222, .084, .036), (.110, .131, .044), (.030, .152, .050)], 28, 9)
for y, a, d in ((.225, .0855, .0365), (.262, .062, .034), (.30, .040, .031)):
    br_.tube([(math.cos(t) * a, y, math.sin(t) * d) for t in (2 * math.pi * i / 16 for i in range(17))], .0042, "b_carrot", 5, _smooth=True)

# -- light and air ----------------------------------------------------------------------------------------------------------------
r.sky(76, "sky_hill", .8, (0, -5.3, 8), segments=24).rig["lm"] = .02
r.light((10, 13, 30), "#ffe2ae", 34, 70, bulb=1.6, look=130)
r.light((.1, 2.05, 4.6), "#ffe6c4", 2.2, 7, bulb=.4)
r.light((-.1, 1.9, 7.0), "#f2ecdc", 1.9, 5, bulb=.4)
r.light((5.75, 2.0, 4.0), "#fff0da", 1.3, 6, bulb=.35)
r.light((5.5, 2.0, 6.9), "#f4eede", 1.3, 6, bulb=.35)
r.air(ambient="#4a443a", fog=SKY, density=.0035, bounds=((1.8, 1.6, 4.35), (13.2, 4.4, 8.9)))
r.spot("probe", (.08, 1.45, 5.1), size=[5.4, 2.8, 7.4], centre=[0, -.05, 0])
r.spot("probe", (5.75, 1.45, 5.2), size=[4.6, 2.7, 6.6], centre=[0, -.1, 0])
r.spot("bits", (.1, 1.4, 5.6), of="motes", size=[4, 1.8, 5], rate=4)
r.spot("bits", (5.7, 1.4, 5.4), of="motes", size=[3, 1.8, 4.5], rate=3)
r.spot("bunny", (4.55, .01, 6.55), (0, 130, 0))
r.spawn((.05, 0, 2.6), 0)


# -- what nobody sees -----------------------------------------------------------------------------------------------------------------
OUTSIDE = ("growing", "over_the_way", "far_hills", "turf")  # only ever looked at through the two windows


def nobody_sees():
    """kit leaves out the faces that a thing hides from itself. Here the things that never move do as much for each other: the back
    of a rib on its wall, the foot of a book on its shelf. A face stays if there are 6 cm of air anywhere before it.
    And a tree 40 m off that is looked at from two windows has no other side."""
    still = {"solid", "loose", "touch", "lm", "seat", "idle", "smooth_angle", "clock"}
    told = json.dumps([p.rig for p in r.parts if p.rig], default=str)
    later = {p.name for p in r.parts if f'"{p.name}"' in told}  # what something else turns into: it is not there yet
    kept = [p for p in r.parts if not set(p.rig) - still and not p.parent and p.name not in later and p.name != "window_cushions"]
    walls = {"parlour", "kitchen", "mouth", "floor", "bed_front", "bed_panels", "ways_through", "panelling", "wall_front"}  # what shows between two things on it is never missed
    clear = lambda m, *more: any(r._spec(m).get(k) for k in ("alpha", "cutout", "sway", *more)) or r._spec(m).get("shader") not in (None, "Surface")
    points, faces = [], []
    for p in kept:
        to = place(p.at, p.rot)
        for g in p.bm.faces:
            if not clear(p.slots[g.material_index]):
                faces.append(range(len(points), len(points) + len(g.verts)))
                points.extend(to @ v.co for v in g.verts)
    tree = BVHTree.FromPolygons(points, [tuple(q) for q in faces])
    # Every place a head could be, right up to the glass and leaning into it.
    eyes = [Vector((x, y, z)) for x, zs in ((-1.7, (3.4, 5.0, 6.6, 7.8)), (0, (2.5, 4.5, 6.5, 8.0)), (1.7, (3.4, 5.0, 6.6, 7.8)), (4.4, (4.5, 6.0, 7.2)), (5.7, (3.6, 5.2, 6.6, 7.4)), (6.9, (4.5, 6.0, 7.2))) for z in zs for y in (.5, 1.2, 1.9)]
    for c, t, n, rad, deep in ((wm, WT, WN, W_OUT, W_DEEP), (pm, PT, PN, P_OUT, P_DEEP)):
        eyes += [c + t * d + (n * math.cos(a) + UP * math.sin(a)) * rad * k for d in (-.5, -.1, deep - .06) for k in (.45, .92) for a in (math.pi * i / 4 for i in range(8))]
    rays = [(math.sqrt(1 - h * h), h, k * 2.39996) for k in range(18) for h in (.97 - .77 * k / 17,)]
    P, unseen, lost = kit.Part, kit.Part._unseen, [0]

    def through_a_window(q, n, both):
        for e in eyes:
            way = q - e
            if not both and n.dot(way) >= 0:
                continue
            _, _, _, far = tree.ray_cast(e, way.normalized(), way.length - .03)
            if far is None:
                return True
        return False

    def in_the_air(q, n):
        side = n.orthogonal().normalized()
        up = n.cross(side)
        for out, h, turn in rays:
            d = side * (out * math.cos(turn)) + up * (out * math.sin(turn)) + n * h
            hit, m, _, far = tree.ray_cast(q + n * .0006, d, 3)
            if hit is None or far > .06 and m.dot(d) < 0:
                return True
        return False

    def unseen_(self, bm):
        gone = unseen(self, bm)
        if self not in kept or self.name in walls:
            return gone
        had, to = set(gone), place(self.at, self.rot)
        turn = to.to_3x3()
        for g in bm.faces:
            if g in had or self.name not in OUTSIDE and clear(self.slots[g.material_index], "twosided"):
                continue
            n, c = (turn @ g.normal), [to @ v.co for v in g.verts]
            if n.length < .5:
                continue
            mid = sum(c, Vector()) / 3
            long_ = max((a - b).length for a, b in zip(c, c[1:] + c[:1]))
            if long_ > .30 and self.name not in OUTSIDE:
                continue
            k = max(2, math.ceil(long_ / .022))
            spots = [mid, *(q.lerp(mid, .06) for q in c)]
            if self.name in OUTSIDE:
                spots += [c[i].lerp(c[i - 1], .5).lerp(mid, .1) for i in range(3)]
                seen = any(through_a_window(q, n, r._spec(self.slots[g.material_index]).get("twosided")) for q in spots)
            else:
                spots += [(c[0] + (c[1] - c[0]) * ((i + .3) / (k + .1)) + (c[2] - c[0]) * ((j + .3) / (k + .1))) for i in range(k) for j in range(k - i)]
                spots += [a.lerp(b, (i + .5) / k).lerp(mid, .04) for a, b in zip(c, c[1:] + c[:1]) for i in range(k)]
                seen = any(in_the_air(q, n) for q in spots)
            if not seen:
                gone.append(g)
        lost[0] += len(gone) - len(had)
        return gone
    P._unseen = unseen_
    return lost


# kit looks from places over a floor to see what needs an inside. Up between the ceiling and the hill is not one of them, though
# the top of the chimney breast is a floor of a kind, so for as long as that takes there is a lid on it.
look_round = r._line


def with_a_lid():
    global hidden
    lid = r.part("lid")
    take(lid, [(-6, 2.58, -1), (12, 2.58, -1), (12, 2.58, 8.9), (-6, 2.58, 8.9)], [(0, 1, 2, 3)], "lime", [(0, 0)] * 4, lambda q: -UP)
    look_round()
    r.parts.remove(lid)
    hidden = nobody_sees()


r._line = with_a_lid
r.save()
print(f"[kit] {r.id}: {hidden[0]} faces that nobody sees")
