"""A small picture house. The rows gave up on being rows; what is on the screen here is on every other
screen in the building too, and the sound follows whoever is watching."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bpy
import bmesh
import flora
import furniture as f
import numpy as np
import usagi
from kit import REPO, Room, mix, place, rotation, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

r = Room("PictureHouse", seed=24)
rng = r.random
dice = random.Random(24)  # for what nobody will notice, so that it does not move what they will

# -- tools: things the kit does not have --------------------------------------------------------------------


def stretch(mat):
    """These pictures are twice as wide as they are tall; undo that, so that nothing on them is pulled tall."""
    return 2 if r.rig["materials"].get(mat, {}).get("tex") in ("plaster", "skim", "boards") else 1


def skin(p, faces, mat, at=(0, 0, 0), rot=(0, 0, 0), **kw):
    """Faces, as (corners, places on the texture in metres or None). Corners go round to the left, seen from outside."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    tile, k, seen, boxed = r.tile(mat), stretch(mat), {}, True

    def corner(q):
        key = tuple(round(c, 5) for c in q)
        if key not in seen:
            seen[key] = b.verts.new(q)
        return seen[key]
    for points, places in faces:
        vs = [corner(q) for q in points]
        keep = [i for i in range(len(vs)) if vs[i] is not vs[i - 1]]
        if len({vs[i] for i in keep}) < 3 or len({vs[i] for i in keep}) < len(keep):
            continue
        try:
            f = b.faces.new([vs[i] for i in keep])
        except ValueError:
            continue
        if places:
            boxed = False
            for l, i in zip(f.loops, keep):
                l[uv].uv = (places[i][0] / tile, places[i][1] * k / tile)
    return p._take(b, mat, place(at, rot), uv="box" if boxed else "keep", **kw)


def bar(p, size, at=(0, 0, 0), mat="veneer", rot=(0, 0, 0), bevel=.005, segments=1, grain=None, taper=1.0, **kw):
    """A box whose grain runs the long way, as wood is cut."""
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    uv = b.loops.layers.uv.new("UVMap")
    for v in b.verts:
        t = 1 + (taper - 1) * (v.co.y + .5)
        v.co = Vector((v.co.x * size[0] * t, v.co.y * size[1], v.co.z * size[2] * t))
    if bevel:
        bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bevel, min(size) * .45), segments=segments, profile=.7, affect="EDGES", clamp_overlap=True)
    b.normal_update()
    g = grain if grain is not None else max(range(3), key=lambda i: size[i])
    o1, o2, tile, k = dice.uniform(0, 3), dice.uniform(0, 3), r.tile(mat), stretch(mat)
    for f in b.faces:
        n = max(range(3), key=lambda i: abs(f.normal[i]))
        a = g if n != g else (g + 1) % 3
        c = 3 - n - a
        for l in f.loops:
            l[uv].uv = ((l.vert.co[a] + o1) / tile, (l.vert.co[c] + o2) * k / tile)
    return p._take(b, mat, place(at, rot), uv="keep", **kw)


def pad(p, size, at=(0, 0, 0), mat="olive", rot=(0, 0, 0), r_=.05, puff=(.004, .018, .004), n=4, pipe=0, pipe_mat=None, dent=0, both=True, give=None, **kw):
    """A stuffed box: round edges, a crown to it, and piping round the seams. give(x, y, z): what use has done to it."""
    half = [s / 2 for s in size]
    r_ = min(r_, min(half) * .98)
    marks = []
    for h_ in half:
        inner = h_ - r_
        side = [inner, inner + .414 * r_, h_]
        mid = [-inner + 2 * inner * i / n for i in range(1, n)] if inner > .004 else []
        marks.append([-v for v in side[::-1]] + mid + side)

    def crown(q):
        t = [c / h_ for c, h_ in zip(q, half)]
        out = list(q)
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            out[i] += math.copysign(puff[i], q[i]) * max(0, 1 - t[j] ** 2) * max(0, 1 - t[k] ** 2) * t[i] ** 2
        if dent and q[1] > 0:
            out[1] -= dent * math.exp(-3.5 * (t[0] ** 2 + t[2] ** 2))
        return tuple(give(*out)) if give else tuple(out)

    def soft(q):
        core = [max(-(h_ - r_), min(h_ - r_, c)) for c, h_ in zip(q, half)]
        off = Vector([a - b for a, b in zip(q, core)])
        return crown(Vector(core) + (off.normalized() * r_ if off.length > 1e-9 else off))
    faces = []
    for a in range(3):
        j, k = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            def at_(u, v):
                q = [0, 0, 0]
                q[a], q[j], q[k] = s * half[a], u, v
                return soft(q)
            for u0, u1 in zip(marks[j], marks[j][1:]):
                for v0, v1 in zip(marks[k], marks[k][1:]):
                    quad = [at_(u0, v0), at_(u1, v0), at_(u1, v1), at_(u0, v1)]
                    faces.append((quad if s > 0 else quad[::-1], None))
    skin(p, faces, mat, at, rot, **kw)
    if pipe:
        m, q = place(at, rot), r_ * .707
        for s in ((-1, 1) if both else (1,)):
            ring = []
            for cx, cz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for i in range(4):
                    a = math.radians(a0 + 30 * i)
                    at_ = (cx * (half[0] - r_) + math.cos(a) * q, s * (half[1] - r_ + q), cz * (half[2] - r_) + math.sin(a) * q)
                    ring.append(Vector(at_))
            if give:
                # Between its corners the cord follows the cushion, that is not straight there.
                ring = [ring[i].lerp(ring[(i + 1) % 16], t) for i in range(16) for t in ((0, .2, .5, .8) if i % 4 == 3 else (0,))]
            ring = [m @ Vector(crown(v)) for v in ring]
            hoop(p, ring, pipe, pipe_mat or mat, 4)
    return p


def hoop(p, ring, thick, mat, seg=6, **kw):
    """A tube round a closed line."""
    ring = [Vector(q) for q in ring]
    n, faces, rows = len(ring), [], []
    middle = sum(ring, Vector()) / n
    flat = sum(((a - middle).cross(b - middle) for a, b in zip(ring, ring[1:] + ring[:1])), Vector()).normalized()
    run = [0]
    for i in range(n):
        d = (ring[(i + 1) % n] - ring[i - 1]).normalized()
        side = d.cross(flat).normalized()
        up = side.cross(d)
        rows.append([ring[i] + (side * math.cos(a) + up * math.sin(a)) * thick for a in (2 * math.pi * k / seg for k in range(seg))])
        run.append(run[-1] + (ring[(i + 1) % n] - ring[i]).length)
    for i in range(n):
        for k in range(seg):
            j, l = (i + 1) % n, (k + 1) % seg
            faces.append(([rows[i][k], rows[j][k], rows[j][l], rows[i][l]],
                          [(run[i], k * .01), (run[i + 1], k * .01), (run[i + 1], (k + 1) * .01), (run[i], (k + 1) * .01)]))
    return skin(p, faces, mat, **kw)


def pillow(p, size, at, rot, mat, thick=.32, n=7, pipe=.006, pipe_mat=None, chop=0, **kw):
    """Two squares of cloth sewn round the edge with too much in it. It stands facing z."""
    m = place(at, rot)
    w, h_ = size if isinstance(size, (tuple, list)) else (size, size)
    s_ = min(w, h_)

    def edge(a, b):
        pinch = 1 - .13 * (1 - (1 - a * a) * (1 - b * b)) * (1 - abs(a * b))
        return a * w / 2 * pinch, b * h_ / 2 * pinch

    def at_(a, b, k):
        x, y = edge(a, b)
        fat = max(0, (1 - a * a) * (1 - b * b)) ** .45      # full in the middle and round to the seam
        crease = .012 * s_ * math.sin(9 * math.atan2(b, a)) * (a * a + b * b) * fat
        y -= chop * h_ * math.exp(-(a / .28) ** 2) * max(0, b) ** 2 * (1 if abs(b) < 1 else 1)
        return m @ Vector((x, y, k * s_ * thick / 2 * fat + crease))
    # Closer together towards the seam, where it turns.
    t = [-math.cos(math.pi * i / n) for i in range(n + 1)]
    faces = []
    for k in (1, -1):
        for i in range(n):
            for j in range(n):
                quad = [at_(t[i], t[j], k), at_(t[i + 1], t[j], k), at_(t[i + 1], t[j + 1], k), at_(t[i], t[j + 1], k)]
                # A corner is creased from its tip inwards; across, front and back would lie in one place there.
                two = {(0, 0): ((0, 1, 2), (0, 2, 3)), (n - 1, n - 1): ((0, 1, 2), (0, 2, 3)), (n - 1, 0): ((0, 1, 3), (1, 2, 3)), (0, n - 1): ((0, 1, 3), (1, 2, 3))}.get((i, j), ((0, 1, 2, 3),))
                faces += [([quad[q] for q in (f_ if k > 0 else f_[::-1])], None) for f_ in two]
    kw.setdefault("soft_to", 100)
    if mat != "plaid":
        # Rubbed pale where it bulges, and dark into the seam.
        flat_ = m.inverted()
        kw.setdefault("colour", lambda c: (lambda q: (.74 + .26 * (1 - max(abs(q.x) / w, abs(q.y) / h_) * 1.9) + .05 * noise.noise(q * 9),) * 3)(flat_ @ c))
    skin(p, faces, mat, **kw)
    if pipe:
        round_ = [(a, -1) for a in t[:-1]] + [(1, b) for b in t[:-1]] + [(-a, 1) for a in t[:-1]] + [(-1, -b) for b in t[:-1]]
        hoop(p, [at_(a, b, 0) for a, b in round_], pipe, pipe_mat or mat, 4)
    return p


def leaf(p, point, nu, nv, mat, thick, **kw):
    """A sheet with a thickness to it: point(u, v) is the face seen, and the rest is behind."""
    P = [[Vector(point(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    N = [[(P[i][min(j + 1, nv)] - P[i][max(j - 1, 0)]).cross(P[min(i + 1, nu)][j] - P[max(i - 1, 0)][j]) for j in range(nv + 1)] for i in range(nu + 1)]
    B = [[P[i][j] - (N[i][j] if N[i][j].length > 1e-9 else N[i][min(j + 1, nv)] if j < nv else N[i][j - 1]).normalized() * thick for j in range(nv + 1)] for i in range(nu + 1)]
    faces = []
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            faces += [([P[a][c] for a, c in q], None), ([B[a][c] for a, c in q[::-1]], None)]
        faces += [([P[i][0], P[i + 1][0], B[i + 1][0], B[i][0]], None), ([P[i + 1][nv], P[i][nv], B[i][nv], B[i + 1][nv]], None)]
    for j in range(nv):
        faces += [([P[0][j + 1], P[0][j], B[0][j], B[0][j + 1]], None), ([P[nu][j], P[nu][j + 1], B[nu][j + 1], B[nu][j]], None)]
    return skin(p, faces, mat, **kw)


def sweep(p, path, profile, mat, closed=False, wall=False, lift=None, at=(0, 0, 0), rot=(0, 0, 0), caps=True, **kw):
    """A moulding along a line, its corners mitred. path is (x, z) on the floor, or (x, y) with wall=True. profile
    is (how far to the left of the way it runs, how far up), from its lower edge round to its upper."""
    n = len(path)
    d = [Vector((path[(i + 1) % n][0] - path[i][0], path[(i + 1) % n][1] - path[i][1])).normalized() for i in range(n if closed else n - 1)]
    left = [Vector((-v.y, v.x)) for v in d]
    m = []
    for i in range(n):
        a = left[i - 1] if closed or i else left[0]
        b = left[i] if closed or i < n - 1 else left[-1]
        m.append((a + b) / max(.2, 1 + a.dot(b)))
    P = lambda i, k: ((lambda q: (q[0], q[1], profile[k][1]) if wall else (q[0], profile[k][1] + (lift(*path[i % n]) if lift else 0), q[1]))
                      (Vector(path[i % n]) + m[i % n] * profile[k][0]))
    v = [0]
    for a, b in zip(profile, profile[1:]):
        v.append(v[-1] + math.dist(a, b))
    faces, run = [], 0
    for i in range(len(d)):
        w = run + math.dist(path[i], path[(i + 1) % n])
        for k in range(len(profile) - 1):
            quad = [P(i, k), P(i + 1, k), P(i + 1, k + 1), P(i, k + 1)]
            spots = [(run, v[k]), (w, v[k]), (w, v[k + 1]), (run, v[k + 1])]
            faces.append((quad[::-1], spots[::-1]) if wall else (quad, spots))
        run = w
    if caps and not closed:
        for i, way in ((0, -d[0]), (n - 1, d[-1])):
            ring = [P(i, k) for k in range(len(profile))]
            nrm = sum((Vector(a).cross(Vector(b)) for a, b in zip(ring, ring[1:] + ring[:1])), Vector())
            out = Vector((way.x, way.y, 0) if wall else (way.x, 0, way.y))
            spots = [(q[1] if wall else q[0] + q[2], q[2] if wall else q[1]) for q in ring]
            faces.append((ring, spots) if nrm.dot(out) > 0 else (ring[::-1], spots[::-1]))
    return skin(p, faces, mat, at, rot, **kw)


def meet(a, b, c, d):
    """Where the line through a and b crosses the one through c and d."""
    a, b, c, d = (Vector(q) for q in (a, b, c, d))
    u, v = b - a, d - c
    t = ((c.x - a.x) * v.y - (c.y - a.y) * v.x) / (u.x * v.y - u.y * v.x)
    return tuple(a + u * t)


def beside(a, b, out):
    """The line from a to b, moved to the right."""
    d = (Vector(b) - Vector(a)).normalized() * out
    return (a[0] + d.y, a[1] - d.x), (b[0] + d.y, b[1] - d.x)


def within(q, ring):
    x, z = q
    inside = False
    for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
        if (az > z) != (bz > z) and x < ax + (z - az) / (bz - az) * (bx - ax):
            inside = not inside
    return inside


def walls(p, loops, holes, top, skirt=None, skirt_mat=None, step=.5):
    """The faces of walls, all of them at once, so that paper runs on round every corner and skirting is mitred.
    loops: [(corners, a material for each side, None for none)], with the room on the left of the way round.
    holes: dict(on=[(loop, side), ...one or two], ends=(point, point), y=(low, high), mat, skirt)."""
    cuts, holes = {}, [dict(hole, at=[], u=[]) for hole in holes]
    for hole in holes:
        for i, e in hole["on"]:
            ring = loops[i][0]
            a, b = Vector(ring[e]), Vector(ring[(e + 1) % len(ring)])
            d = (b - a).normalized()
            s = sorted((Vector(q) - a).dot(d) for q in hole["ends"])
            hole["at"].append((a, d, s))
            cuts.setdefault((i, e), []).append((*s, *hole["y"], hole))
    segments = []
    for i, (ring, mats) in enumerate(loops):
        n = len(ring)
        lengths = [math.dist(ring[e], ring[(e + 1) % n]) for e in range(n)]
        tile = r.tile(next((m for m in mats if m), ""))
        whole = sum(lengths)
        k = max(1, round(whole / tile)) * tile / whole
        start = 0
        faces = {}
        for e in range(n):
            a, L, mat = Vector(ring[e]), lengths[e], mats[e]
            d = (Vector(ring[(e + 1) % n]) - a).normalized()
            mine = cuts.get((i, e), [])
            for c in mine:
                c[4]["u"].append(((start + c[0]) * k, (start + c[1]) * k))
            if mat:
                marks = sorted({0, L, *(v for c in mine for v in c[:2])})
                for s0, s1 in zip(marks, marks[1:]):
                    over = next((c for c in mine if c[0] < (s0 + s1) / 2 < c[1]), None)
                    for lo, hi in (((0, over[2]), (over[3], None)) if over else ((0, None),)):
                        if hi is not None and hi - lo < 1e-3:
                            continue
                        m = max(1, round((s1 - s0) / step)) if callable(top) else 1
                        line = [(s0, lo), (s1, lo)]
                        for t in range(m + 1):
                            s = s1 + (s0 - s1) * t / m
                            q = a + d * s
                            line.append((s, hi if hi is not None else top(*q) if callable(top) else top))
                        faces.setdefault(mat, []).append(([(*(a + d * s), y) for s, y in line], [((start + s) * k, y) for s, y in line]))
                gaps = sorted((c[0], c[1]) for c in mine if c[2] < .1) if skirt else []
                s = 0
                for g0, g1 in gaps + [(L, L)]:
                    if g0 - s > .01:
                        segments.append((tuple(a + d * s), tuple(a + d * g0)))
                    s = g1
            start += L
        for mat, some in faces.items():
            skin(p, [([(x, y, z) for x, z, y in line], spots) for line, spots in some], mat)
    for hole in holes:
        if len(hole["at"]) < 2:
            continue
        (a, d, s), (b, c, t) = hole["at"]
        A0, A1, B0, B1 = a + d * s[0], a + d * s[1], b + c * t[1], b + c * t[0]
        (lo, hi), u = hole["y"], hole["u"][0]
        deep = (B0 - A0).length
        if hole.get("mat"):
            up = lambda q, y: (q.x, y, q.y)
            faces = [([up(A0, lo), up(B0, lo), up(B0, hi), up(A0, hi)], [(u[0], lo), (u[0] + deep, lo), (u[0] + deep, hi), (u[0], hi)]),
                     ([up(B1, lo), up(A1, lo), up(A1, hi), up(B1, hi)], [(u[1] - deep, lo), (u[1], lo), (u[1], hi), (u[1] - deep, hi)]),
                     ([up(B0, hi), up(B1, hi), up(A1, hi), up(A0, hi)], [(u[0], hi + deep), (u[1], hi + deep), (u[1], hi), (u[0], hi)])]
            if lo > .1:
                faces.append(([up(A0, lo), up(A1, lo), up(B1, lo), up(B0, lo)], [(u[0], lo), (u[1], lo), (u[1], lo - deep), (u[0], lo - deep)]))
            skin(p, faces, hole["mat"])
        if hole.get("skirt") and lo < .1:
            segments += [(tuple(A0), tuple(B0)), (tuple(B1), tuple(A1))]
    chains = []
    key = lambda q: (round(q[0], 3), round(q[1], 3))
    after = {key(a): (a, b) for a, b in segments}
    ends = {key(b) for _, b in segments}
    for first in [k for k in after if k not in ends] + list(after):
        if first not in after:
            continue
        line = [after[first][0]]
        at_ = first
        while at_ in after:
            _, b = after.pop(at_)
            line.append(b)
            at_ = key(b)
        shut = at_ == first
        chains.append((line[:-1] if shut else line, shut))
    if skirt:
        for line, shut in chains:
            sweep(p, line, skirt, skirt_mat, closed=shut)
    return chains


def box_in(p, ring, lo, hi, mat, out=.18, door=None):
    """The outside of the room, so that no daylight finds its way in."""
    n = len(ring)
    d = [(Vector(ring[(i + 1) % n]) - Vector(ring[i])).normalized() for i in range(n)]
    right = [Vector((v.y, -v.x)) for v in d]
    far = [Vector(ring[i]) + (right[i - 1] + right[i]) / (1 + right[i - 1].dot(right[i])) * out for i in range(n)]
    faces = []
    for i in range(n):
        a, b = far[(i + 1) % n], far[i]
        if door is not None and i == door:
            for x0, x1, y0 in ((a.x, .9, lo), (.9, -.9, 3.2), (-.9, b.x, lo)):
                faces.append(([(x0, y0, a.y), (x1, y0, a.y), (x1, hi, a.y), (x0, hi, a.y)], [(0, 0), (1, 0), (1, 1), (0, 1)]))
            faces += [([(-.9, 0, -out), (-.9, 0, 0), (-.9, 3.2, 0), (-.9, 3.2, -out)][::-1], None), ([(.9, 0, 0), (.9, 0, -out), (.9, 3.2, -out), (.9, 3.2, 0)][::-1], None),
                      ([(-.9, 3.2, 0), (.9, 3.2, 0), (.9, 3.2, -out), (-.9, 3.2, -out)][::-1], None)]
        else:
            faces.append(([(a.x, lo, a.y), (b.x, lo, b.y), (b.x, hi, b.y), (a.x, hi, a.y)], [(0, 0), (1, 0), (1, 1), (0, 1)]))
    faces.append(([(q.x, hi, q.y) for q in far][::-1], [(q.x, q.y) for q in far][::-1]))
    skin(p, faces, mat, smooth=False)


def picture_of(name, size, paint):
    """A texture of this room's own, painted the first time it is wanted. paint gives rows of rgb, 0 to 1."""
    out = REPO / "Assets/Udurgh/Rooms" / r.id / "Textures" / (name + ".jpg")
    if out.exists():
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    a = np.ones((size, size, 4), np.float32)
    a[..., :3] = np.clip(paint(size), 0, 1)
    image = bpy.data.images.new(name, size, size)
    image.pixels.foreach_set(a.ravel())
    image.filepath_raw, image.file_format = str(out), "JPEG"
    image.save(quality=88)


def rounded(w, h_, q, n=5, x=0, y=0):
    """A rectangle with its corners off, going round to the left."""
    out = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((x + cx * (w / 2 - q) + math.cos(a) * q, y + cy * (h_ / 2 - q) + math.sin(a) * q))
    return out


def outlet(p, x, z, yaw, y=.30, plug=False):
    """A socket on a wall, and perhaps something in it. Gives back where the flex comes out."""
    m = place((x, y, z), (0, yaw, 0))
    bar(p, (.075, .115, .007), tuple(m @ Vector((0, 0, .0035))), "brass_dull", (0, yaw, 0), .003)
    for s in (-1, 1):
        bar(p, (.034, .030, .004), tuple(m @ Vector((0, s * .021, .0078))), "ink", (0, yaw, 0), .002)
        for k in (-1, 1):
            bar(p, (.003, .010, .002), tuple(m @ Vector((k * .0065, s * .021 + .003, .0110))), "brass", (0, yaw, 0), 0)
    if plug:
        bar(p, (.028, .026, .026), tuple(m @ Vector((0, .021, .0225))), "ink", (0, yaw, 0), .006, taper=.92)
        return m @ Vector((0, .016, .034))


def wall_at(line, q, out=0):
    """The point on a wall nearest to q, and the way the wall faces there."""
    a, b = Vector(line[0]), Vector(line[1])
    d = (b - a).normalized()
    p = a + d * (Vector(q) - a).dot(d) + Vector((-d.y, d.x)) * out
    return p.x, p.y, math.degrees(math.atan2(-d.y, d.x))


def flex(p, points, thick=.0035, mat="ink"):
    p.curve(points, thick, mat, seg=6, steps=7)


def beanbag(p, mat, size=1.0, yaw=0, seam=.0065, trim=None):
    """Six gores and a cap, slumped, with a hollow where somebody sits facing the way yaw points."""
    line = [(0, 0), (.30, 0), (.44, .035), (.53, .13), (.535, .24), (.47, .36), (.37, .47), (.26, .56), (.15, .62), (.06, .645), (0, .648)]
    pts = []
    for i in range(len(line) - 1):
        a, b, c, d = (Vector(line[max(0, min(len(line) - 1, k))]) for k in (i - 1, i, i + 1, i + 2))
        for t in ((0, .5) if i else (0,)):
            pts.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    pts.append(line[-1])
    n, w = 36, math.radians(yaw)
    front = Vector((math.sin(w), 0, math.cos(w)))

    def at_(i, k):
        a = 2 * math.pi * i / n
        q, y = pts[k]
        gore = abs(math.sin(3 * a))
        q *= 1 + .045 * (gore - .6) * min(1, y * 8) + .05 * math.sin(2 * a + 1) + .02 * math.sin(5 * a)
        v = Vector((math.sin(a) * q, y, math.cos(a) * q))
        ahead = v.dot(front)
        # Higher behind than before, and pressed in the middle.
        v.y += y * (-.55 * ahead) * (1 if y > .2 else y * 5)
        v.y -= .17 * math.exp(-((ahead - .10) ** 2 + (v - front * ahead).xz.length_squared) / .055) * max(0, min(1, (y - .3) * 4))
        v.y += .008 * math.sin(7 * a + 9 * y) * min(1, y * 5)
        # Creases that run into the hollow, and one all round where it folds over its foot.
        v += v.normalized() * (.014 * noise.noise(Vector((a * 2.2, y * 9, 1))) * min(1, y * 6) - .012 * math.exp(-((y - .085) / .03) ** 2))
        return v * size
    faces = [([at_(i, k), at_(i + 1, k), at_(i + 1, k + 1), at_(i, k + 1)], None) for i in range(n) for k in range(len(pts) - 1)]
    hollow = front * .10 * size

    def rubbed(c):
        d = ((c - hollow).x ** 2 + (c - hollow).z ** 2) ** .5
        k = (.70 + .26 * math.exp(-(d / .30) ** 2) * ease(.2, .4, c.y)) * (.72 + .28 * ease(.01, .16, c.y)) * (1 + .14 * noise.noise(c * 2.6))
        return k, k, k
    skin(p, faces, mat, smooth=True, soft_to=80, colour=rubbed)
    top_ = at_(0, len(pts) - 1)
    for g in range(6):
        p.tube([at_(g * n // 6, k) for k in range(3, len(pts) - 1)] + [top_ + (at_(g * n // 6, len(pts) - 2) - top_) * .3 + Vector((0, .003, 0))], seam, trim or mat, seg=5, caps=False)
    p.lathe([(.032, -.004), (.031, .006), (.022, .012), (0, .014)], tuple(top_), trim or mat, 18)


def softer(path, q, n=4, closed=False):
    """The same line with its corners rounded off, each by up to q."""
    out, count = [], len(path)
    for i, p in enumerate(path):
        p = Vector(p)
        if not closed and i in (0, count - 1):
            out.append(tuple(p))
            continue
        a, b = Vector(path[i - 1]), Vector(path[(i + 1) % count])
        u, v = (a - p), (b - p)
        w = min(q, u.length * .45, v.length * .45)
        s, e = p + u.normalized() * w, p + v.normalized() * w
        for k in range(n + 1):
            t = k / n
            out.append(tuple(s * (1 - t) ** 2 + p * 2 * t * (1 - t) + e * t * t))
    return out


def finer(path, step, closed=False):
    """The same line in shorter pieces."""
    out = []
    for i in range(len(path) if closed else len(path) - 1):
        a, b = Vector(path[i]), Vector(path[(i + 1) % len(path)])
        n = max(1, round((b - a).length / step))
        out += [tuple(a.lerp(b, k / n)) for k in range(n)]
    return out if closed else out + [tuple(path[-1])]


def settle(p, add, sink=.02):
    """Adds something to a part, then lets it down until it lies on what was there, and a little in."""
    tree, old = BVHTree.FromBMesh(p.bm), set(p.bm.verts)
    add()
    new = [v for v in p.bm.verts if v not in old]
    under = []
    for v in new:
        hit = tree.ray_cast(Vector((v.co.x, 3, v.co.z)), Vector((0, -1, 0)))[0]
        if hit:
            under.append(v.co.y - hit.y)
    for v in new:
        v.co.y -= min(under) + sink


def scallop(p, at, rot, size, mat, ribs=8, nu=40, nv=5, thick=.007, deep=.62, **kw):
    """A shell to stand a light in: its foot at the wall, its two sides against it, and open above."""
    m = place(at, rot)

    def point(u, v):
        a = math.radians(84 - 168 * u)
        fan = math.cos(math.pi * ribs * u) ** 2
        L = size * (.80 + .20 * math.cos(a)) * (1 - .05 * fan * v)
        out = deep * size * math.sin(v * 1.35) * max(0, math.cos(a * 1.07)) ** .75 - .085 * size * fan * v ** .7 * math.cos(a) ** .5
        return m @ Vector((math.sin(a) * L * v, math.cos(a) * L * v, .006 + max(0, out)))
    leaf(p, point, nu, nv, mat, thick, **kw)
    return point


def popped(size):
    """A great deal of popcorn, seen from above, going on for ever. It is laid from the bottom up: each piece darkens what is
    round it, and has four or five white lobes, tan where they fold into one another."""
    some = np.random.default_rng(8)
    u, sun = size / 512, np.array((-.42, -.50, .757))
    colour = np.full((size, size, 3), (.30, .17, .07))
    for i in range(1250):
        cx, cy, a = some.integers(size), some.integers(size), some.uniform(0, 6.28)
        high, many = .62 + .38 * min(1, i / 900), some.integers(4, 6)
        white = np.array(((1, .965, .86), (1, .955, .83), (1, .90, .68), (.98, .80, .47))[some.choice(4, p=(.46, .34, .14, .06))]) * high
        n = int(27 * u)
        y, x = np.mgrid[-n:n + 1, -n:n + 1] / u
        at_ = np.ix_((cy + np.arange(-n, n + 1)) % size, (cx + np.arange(-n, n + 1)) % size)
        near = np.hypot(x - 2.5, y - 3)
        colour[at_] *= 1 - np.array((.38, .48, .58)) * np.clip((25 - near) / 12, 0, 1)[..., None]
        up, tone = np.full(x.shape, -1.0), np.zeros((*x.shape, 3))
        for k in range(many + 1):
            q, far = some.uniform(7.5, 10.5), (0 if k == many else some.uniform(7.5, 10.5))
            lx, ly = math.cos(a + k * 6.28 / many) * far, math.sin(a + k * 6.28 / many) * far
            d = ((x - lx) ** 2 + (y - ly) ** 2) / (q * q)
            dome = np.sqrt(np.clip(1 - d, 0, 1))
            level = dome * q + (3.0 if k == many else some.uniform(0, 3))
            over = (d < 1) & (level > up)
            lit = np.clip((x - lx) / q * sun[0] + (y - ly) / q * sun[1] + dome * sun[2], 0, 1)
            fold = np.clip(dome * 1.9 - .15, 0, 1)[..., None]
            here = (np.array((.60, .53, .42)) + np.array((.48, .54, .62)) * lit[..., None]) * (white * fold + np.array((.80, .54, .25)) * high * (1 - fold))
            up, tone = np.where(over, level, up), np.where(over[..., None], here, tone)
        colour[at_] = np.where(up[..., None] > 0, tone, colour[at_])
    return np.clip(colour, 0, 1) ** .50



def evenly(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def cloth(p, point, us, vs, mat, lay=None, **kw):
    """A hanging whose threads are closer together where it turns: point(u, v) for each of us and vs. lay(u, v) says where on the
    stuff that is, in metres. It faces the way Part.sheet would."""
    P = [[tuple(point(u, v)) for v in vs] for u in us]
    L = [[lay(u, v) for v in vs] for u in us] if lay else None
    faces = []
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            faces.append(([P[a][c] for a, c in q], [L[a][c] for a, c in q] if L else None))
    kw.setdefault("soft_to", 70)
    return skin(p, faces, mat, **kw)


def quilt(p, ring, at, step, high, mat, sub=2, **kw):
    """Velvet buttoned down in diamonds, all over the inside of a ring that goes round to the left. Its folds lie where the picture
    has them if step is an eighth of the material's tile. at(x, y, h) puts a place on it, h above the buttons."""
    fine, line = step / sub, [Vector(q) for q in finer(ring, step, True)]
    edge = [(a, b - a) for a, b in zip(line, line[1:] + line[:1])]
    off = lambda q: min((q - a - d * max(0, min(1, (q - a).dot(d) / max(1e-9, d.dot(d))))).length for a, d in edge)
    xs, ys = [v.x for v in line], [v.y for v in line]
    points, nodes = [], {}
    for i in range(math.floor(min(xs) / fine), math.ceil(max(xs) / fine) + 1):
        for j in range(math.floor(min(ys) / fine), math.ceil(max(ys) / fine) + 1):
            q = Vector((i * fine, j * fine))
            if within(q, line) and off(q) > .38 * fine:
                nodes[i, j] = len(points)
                points.append(q)
    folds = [(k, nodes[to]) for (i, j), k in nodes.items() for on, to in ((i + j, (i + 1, j - 1)), (i - j, (i + 1, j + 1))) if on % (2 * sub) == 0 and to in nodes]
    n, first = len(line), len(points)
    out = delaunay_2d_cdt(points + line, folds + [(first + i, first + (i + 1) % n) for i in range(n)], [], 0, 1e-6)

    def up(q):
        a, b = math.pi * (q.x + q.y) / (2 * step), math.pi * (q.x - q.y) / (2 * step)
        return high * abs(math.sin(a) * math.sin(b)) ** .42 * (0 if off(q) < 1e-5 else min(1, off(q) / (.5 * step) + .15))
    made = [at(q.x, q.y, up(q)) for q in out[0]]
    faces = []
    for f in out[2]:
        a, b, c = (out[0][k] for k in f)
        if within((a + b + c) / 3, line):
            f = f if (b - a).cross(c - a) > 0 else f[::-1]
            faces.append(([made[k] for k in f], [tuple(out[0][k]) for k in f]))
    kw.setdefault("soft_to", 100)
    skin(p, faces, mat, **kw)


def laid(p, add, ahead=None, sink=.03, droop=0):
    """Adds something soft to a part and lets it lie there: it comes down, goes ahead until it leans on something, and gives way
    where it touches. droop: how much of the way down its edges hang, if it lies flat. add says where it is and how wide."""
    tree, old, up = BVHTree.FromBMesh(p.bm), set(p.bm.verts), Vector((0, 1, 0))
    where, wide = add()
    new = [v for v in p.bm.verts if v not in old]
    level, stuff = where.inverted(), new[0].link_faces[0].material_index
    out = {v: min(1, max(abs(q.x), abs(q.y)) * 2 / wide) for v in new for q in (level @ v.co,)}
    above = {v: v.co.y - (where @ Vector((q.x, q.y, 0))).y for v in new for q in (level @ v.co,)}
    floor = lambda v, over=3: tree.ray_cast(Vector((v.co.x, over, v.co.z)), -up)[0]
    foot = min(v.co.y for v in new) + .12
    low = min(v.co.y - hit.y for v in new if v.co.y < foot and (hit := floor(v)))
    for v in new:
        v.co.y -= low + sink
    if ahead:
        # What it leans on is the side of the pit, and that is all there is above this height.
        high = [v for v in new if v.co.y > .32]
        free = [far - .5 for v in high if (far := tree.ray_cast(v.co - ahead * .5, ahead, 1)[3]) is not None]
        for v in new:
            v.co += ahead * (min(free, default=0) + .035)
        for v in high:
            hit = tree.ray_cast(v.co - ahead * .22, ahead, .22)[0]
            if hit:
                v.co = hit - ahead * .003
    for v in new:
        hit = tree.ray_cast(v.co + up * .16, -up, 1)[0]
        if not hit:
            continue
        if droop:
            v.co.y -= droop * out[v] ** 3 * max(0, v.co.y - above[v] - hit.y - .012)
        if v.co.y < hit.y + .009:
            # Pressed flat, but what was above still is: a cushion and its cord would else be in one place.
            v.co.y = hit.y + .003 + .006 * math.exp((v.co.y - hit.y - .009) / .012) + (.003 if v.link_faces[0].material_index != stuff else 0)


def tassel(p, at, k=1, mat="drape_gold"):
    """A head turned in wood and wound with silk, and a skirt of cords."""
    x, y, z = at
    p.lathe([(0, 0), (.010, -.002), (.019, -.014), (.021, -.026), (.014, -.040), (.012, -.046), (.017, -.050), (.017, -.058), (.012, -.061)][::-1], at, mat, 14, scale=k)
    rows, n = [(.012, -.058, .86), (.0235, -.072, .74), (.027, -.110, .45), (.0295, -.165, .02)], 14
    ring = lambda q, h_, i: (x + math.cos(2 * math.pi * i / n) * q * k, y + (h_ + (.004 * math.sin(i * 2.3) if h_ < -.16 else 0)) * k, z + math.sin(2 * math.pi * i / n) * q * k)
    skin(p, [([ring(b, hb, i), ring(a, ha, i), ring(a, ha, i + 1), ring(b, hb, i + 1)], [(i / n * .75, vb), (i / n * .75, va), ((i + 1) / n * .75, va), ((i + 1) / n * .75, vb)])
             for (a, ha, va), (b, hb, vb) in zip(rows, rows[1:]) for i in range(n)], "fringe")


# -- what becomes of things that are hit, or lit --------------------------------------------------------------
fate = random.Random(1909)  # a luck of its own, so that the rest of the room stays as it was


def cracked(p, loop, hit, at, glass="glass_clear", hole=.03, rays=11, thick=.0015):
    """Glass that something sharp has been through: a hole, cracks out from it to the edge, and more across those. loop is the
    edge of the pane, going round to the left as (x, y); at(x, y, z) puts a place on it, and z in front of it, in the part."""
    n, spokes = rays, []
    for i in range(n):
        a = (i + fate.uniform(-.3, .3)) / n * 2 * math.pi
        dx, dy, far = math.cos(a), math.sin(a), 9
        for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
            ex, ey = x1 - x0, y1 - y0
            den = dx * ey - dy * ex
            if abs(den) > 1e-9:
                t, s = ((x0 - hit[0]) * ey - (y0 - hit[1]) * ex) / den, ((x0 - hit[0]) * dy - (y0 - hit[1]) * dx) / den
                if t > 1e-6 and -1e-6 <= s <= 1 + 1e-6:
                    far = min(far, t)
        near = min(hole * fate.uniform(.6, 1.35), far * .4)
        row = [(near, 0), *((near + (far - near) * k * fate.uniform(.85, 1.15), fate.uniform(-.11, .11)) for k in (.26, .60)), (far, 0)]
        spokes.append((a, [(hit[0] + q * math.cos(a + w), hit[1] + q * math.sin(a + w)) for q, w in row]))
    for i, (a, one) in enumerate(spokes):
        b, two = spokes[(i + 1) % n]
        span = (b - a) % (2 * math.pi)
        turn = lambda q: (math.atan2(q[1] - hit[1], q[0] - hit[0]) - a) % (2 * math.pi)
        rim = sorted((q for q in loop if 1e-4 < turn(q) < span - 1e-4), key=turn)
        for cell in ([one[0], one[1], two[1], two[0]], [one[1], one[2], two[2], two[1]], [one[2], one[3], *rim, two[3], two[2]]):
            for z in (thick, -thick):
                p.mesh([at(*q, z) for q in (cell if z > 0 else cell[::-1])], [range(len(cell))], glass, closed=False)
        p.tube([at(*q, 0) for q in one], [.0040, .0032, .0024, .0018], "crack", seg=4, caps=False)
        p.tube([at(*one[0], 0), at(*two[0], 0)], .0030, "crack", seg=4, caps=False)
        for k in (1, 2):
            if fate.random() < .8:
                p.tube([at(*one[k], 0), at(*two[k], 0)], .0024 / k ** .5, "crack", seg=4, caps=False)


def splinter(p, corners, at, glass="glass_clear", thick=.002, dull=()):
    """One flat piece of glass, its edges white where it broke. dull: which edges are in the frame, and are not drawn."""
    n = len(corners)
    for z in (thick, -thick):
        p.mesh([at(*q, z) for q in (corners if z > 0 else corners[::-1])], [range(n)], glass, closed=False)
    for i in range(n):
        if i not in dull:
            a, b = corners[i], corners[(i + 1) % n]
            p.mesh([at(*a, thick), at(*a, -thick), at(*b, -thick), at(*b, thick)], [range(4)], "crack", closed=False)


def jagged(p, loop, at, glass="glass_clear", step=.10, deep=.12, thick=.002):
    """What stays in the frame when the rest is out: teeth, long and short, and here and there none."""
    line = []
    for a, b in zip(loop, loop[1:] + loop[:1]):
        n = max(1, round(math.dist(a, b) / step))
        cuts = [0, *(sorted((i + fate.uniform(-.3, .3)) / n for i in range(1, n)))]
        line += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in cuts]
    for a, b in zip(line, line[1:] + line[:1]):
        if fate.random() < .14:
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        long, tall = math.hypot(dx, dy), deep * fate.choice((.18, .3, .45, .7, 1)) * fate.uniform(.75, 1.25)
        put = lambda s, k: (a[0] + dx * s - dy / long * tall * k, a[1] + dy * s + dx / long * tall * k)
        s = fate.uniform(.2, .8)
        splinter(p, [a, b, put(s, 1)] if fate.random() < .6 else [a, b, put(min(1, s + .25), 1), put(max(0, s - .2), fate.uniform(.4, .8))], at, glass, thick, dull=(0,))


def strewn(p, places, size, glass="glass_clear", thick=.002):
    """And what is out, lying where it fell: places are (x, y, z) in the part."""
    for x, y, z in places:
        n, turn = fate.choice((3, 3, 4, 5)), fate.uniform(0, 6.28)
        ways = [(turn + (i + fate.uniform(-.25, .25)) / n * 6.283, size * fate.uniform(.45, 1.15)) for i in range(n)]
        q = [(math.cos(a) * far, math.sin(a) * far * .8) for a, far in ways]
        tilt = fate.uniform(-.05, .05)
        splinter(p, q, lambda a, b, h: (x + a, y + thick + .001 + abs(tilt) * size * 1.3 + h + a * tilt, z - b), glass, thick)

# Where each row of the cast plaster is on its picture; make_textures.py says the same.
ROWS = dict(frieze=(0, 224), eggs=(224, 336), rope=(336, 400), guilloche=(400, 528), leaves=(528, 608), flutes=(608, 672), shaft=(672, 1024))


def row_of(name):
    """The bottom and the top of a row, as places on the picture."""
    a, b = ROWS[name]
    return 1 - (b - 2) / 1024, 1 - (a + 2) / 1024


def courses(p, at, runs, steps, turn=False, motif=8, **kw):
    """Mouldings one above another along a line. at(i, y, o) is the i-th place on the line, y up and o out from it, and
    runs is how far along each is. steps: ((y, o), (y, o), a row of the plaster or None, material), from the bottom up.
    It goes round to the left as seen from in front; turn if it goes the other way. motif: how many of a thing to a row."""
    for (y0, o0), (y1, o1), row, mat in steps:
        high = math.dist((y0, o0), (y1, o1))
        if row:
            v0, v1 = row_of(row)
            a, b = ROWS[row]
            whole = runs[-1] / (high * 1024 / (b - a))
            k = max(1, round(whole * motif)) / motif / runs[-1]
        else:
            k, v0, v1 = 1, 0, high
        faces = []
        for i in range(len(runs) - 1):
            quad = [at(i, y0, o0), at(i + 1, y0, o0), at(i + 1, y1, o1), at(i, y1, o1)]
            uv = [(runs[i] * k, v0), (runs[i + 1] * k, v0), (runs[i + 1] * k, v1), (runs[i] * k, v1)]
            faces.append((quad[::-1], uv[::-1]) if turn else (quad, uv))
        skin(p, faces, mat, **kw)


def lengths(points):
    run = [0]
    for a, b in zip(points, points[1:]):
        run.append(run[-1] + math.dist(a, b))
    return run


def block(p, m, lo, hi, mat, faces="fblrt", **kw):
    """A plain box given by two of its corners, in the axes of m. faces: front, back, left, right, top, under."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    every = dict(f=([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 0, 1), b=([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], 0, 1),
                 l=([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], 2, 1), r=([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], 2, 1),
                 t=([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], 0, 2), u=([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], 0, 2))
    skin(p, [([q(*c) for c in every[f][0]], [(c[every[f][1]], c[every[f][2]]) for c in every[f][0]]) for f in faces], mat, smooth=False, **kw)


picture_of("popped_c", 512, popped)

# Everything else that has a picture has it from PictureHouse/make_textures.py.
r.mat("stucco", "#cdb596", tex="stucco", tile=3.2, gloss=.12, relief=.9)
r.mat("cast", "#cdb08a", tex="ornament", gloss=.16)
r.mat("giltwork", "#dc9c48", tex="ornament", metal=.80, gloss=.48)
r.mat("gold_leaf", "#f0dcc0", tex="leaf", tile=.6, metal=.80, gloss=.52)
r.mat("trellis", "#c9b79c", tex="trellis", tile=.46, gloss=.25)
r.mat("tiles_red", "#a4603e", tex="stucco", tile=1.1, gloss=.15)
r.mat("night", "#3c3c40", glow="#ffffff", power=.105, gloss=0)
r.mat("pile", "#a9a9a9", tex="axminster", tile=2.4, gloss=.03, wrap=.3)
r.mat("pile_edge", "#a9a9a9", tex="axborder", gloss=.03, wrap=.3)
r.mat("buttoned", "#1f5a52", tex="buttoned", tile=1.12, gloss=.22, wrap=.8)
r.mat("drape", "#b02633", tex="nap", tile=1.1, gloss=.16, wrap=.8, twosided=True)
r.mat("drape_gold", "#c08a3c", tex="cloth", tile=.5, gloss=.4, wrap=.5, twosided=True)
r.mat("fringe", "#b9853c", tex="bullion", gloss=.38, wrap=.4, twosided=True)
r.mat("sofa_red", "#b8353f", tex="nap", tile=.9, gloss=.18, wrap=.9)
r.mat("sofa_teal", "#227279", tex="nap", tile=.9, gloss=.18, wrap=.9)
r.mat("ochre", "#d99b40", tex="nap", tile=.8, gloss=.14, wrap=.7)
r.mat("ochre_buttoned", "#c98f3a", tex="buttoned", tile=1.7, gloss=.14, wrap=.7)
r.mat("moss_velvet", "#5f7f54", tex="nap", tile=.8, gloss=.14, wrap=.7)
r.mat("plaid", "#ffffff", tex="plaid", tile=.75, gloss=.06, wrap=.6)
r.mat("veneer", "#e6cdb4", tex="veneer", tile=.9, gloss=.5)
r.mat("ebonised", "#1a1411", gloss=.52)
r.mat("pane_amber", "#40240c", glow="#ff9636", power=.30, gloss=.75)
r.mat("pane_night", "#0c1830", glow="#28468a", power=.13, gloss=.8)
r.mat("foot_glass", "#8a7a5c", glow="#ffb869", power=.30, gloss=.6)
r.mat("signs", "#ffffff", tex="labels_x", gloss=.35, relief=False)
r.mat("exit_glass", "#9a9a9a", tex="labels_x", glow="#ffffff", glowtex="labels_x", power=.30, gloss=.6, relief=False)
r.mat("soda", "#ffffff", gloss=.85, glow="#ffffff", power=.05)  # each has its own colour on it
r.mat("wicker", "#ffffff", tex="wicker", tile=.24, gloss=.28, relief=.9)

r.mat("shell_glass", "#a98d68", gloss=.6, glow="#ffc68a", power=1.15)  # as bright as this only by the bulb: see through_glass
r.mat("orangeade", "#e8740c", shader="Glass", alpha=.72, gloss=.95, glow="#a04806", power=.22)
r.mat("lemonade", "#ecd050", shader="Glass", alpha=.60, gloss=.95, glow="#94801c", power=.22)
r.mat("cherryade", "#a80f24", shader="Glass", alpha=.74, gloss=.95, glow="#6c0612", power=.22)
r.mat("star", "#60594a", glow="#ffe9c0", power=1.0)
r.mat("corn", "#f4e3b0", gloss=.3, wrap=.5)
r.mat("corn_dark", "#e0b860", gloss=.3, wrap=.5)
r.mat("corn_pile", "#fff4d6", tex="popped", tile=.40, gloss=.2, wrap=.4, relief=False)
r.mat("stripe", "#c23b3b", gloss=.35)
r.mat("tub", "#f1e8d6", gloss=.35)
r.mat("cart_red", "#c43c38", tex="paint", tile=.9, gloss=.36)
r.mat("cart_cream", "#f4ead6", tex="paint", tile=.9, gloss=.36)
r.mat("crack", "#dcecee", shader="Glass", alpha=.62, gloss=.8)
r.mat("cinder", "#ffffff", gloss=.04)
r.mat("wick", "#201408", glow="#ffffff", power=1.12)  # blue at its foot, white within: see its own colours
r.mat("beam", shader="Beam", props={"_Color": "#c8b8e8*0.10", "_Length": 10.2})

plan = [(3.0, 0), (6.6, 2.6), (7.3, 8.2), (6.0, 13.6), (-5.6, 14.0), (-7.2, 9.0), (-6.4, 3.0), (-2.8, 0)]
# The line that the curtains hang from, and the sky, which is higher.
h = lambda x, z: 5.7 - .028 * x * x + .25 * math.sin(z * .3)
sky = lambda x, z: 6.3 - .022 * x * x + .08 * math.sin(z * .3)
SW, SH_, SY, SZ = 7.2, 4.05, 3.05, 13.05
WZ = 13.07  # the wall the screen hangs on


def spot_on(e, s, y=0, out=0):
    """Along one wall, as a place to stand things with their backs to it."""
    a, b = Vector(plan[e]), Vector(plan[(e + 1) % len(plan)])
    d = (b - a).normalized()
    p = a + d * s + Vector((-d.y, d.x)) * out
    return place((p.x, y, p.y), (0, yaw_of(e), 0))


def yaw_of(e):
    """The way a wall faces."""
    a, b = plan[e], plan[(e + 1) % len(plan)]
    return math.degrees(math.atan2(a[1] - b[1], b[0] - a[0]))


def flat(p, ring, y, mat, **kw):
    """A level face, seen from above."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    ring = ring[::-1] if area > 0 else ring
    skin(p, [([(x, y, z) for x, z in ring], [(x, z) for x, z in ring])], mat, smooth=False, **kw)


# -- a courtyard: plaster walls as high as a house, and above them the evening ----------------------------------
TOP = 3.90       # of the cornice; from there on it is sky
FRONT = 12.0     # where the arch round the stage stands
DEEP = .13       # how far the openings go back


def ease(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def shade(v):
    """Walls are darker towards the picture, so that they give none of it back, and dirty at the foot and under ledges."""
    k = 1 - .62 * ease(5.5, 12.0, v.z)
    k *= .80 + .20 * ease(1.0, 1.9, v.y)
    k *= 1 - .16 * ease(3.0, 3.45, v.y) * (v.y < 3.6)
    warm = Vector((1, .97, .93)).lerp(Vector((.80, .92, 1)), ease(6, 12, v.z))
    return tuple(k * c for c in warm)


def arch(w, spring, rise, n=14):
    """Over the top of an opening, from right to left."""
    return [(w / 2 * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


# Which wall, how far along it, how wide, where the round part starts and how high that is, and what is in it.
BAYS = [(0, 1.195, 1.25, 2.52, .62, "pad"), (0, 3.225, 1.30, 2.52, .64, "pad"),
        (1, 1.045, 1.00, 2.60, .50, "pad"), (1, 2.81, 1.10, 2.56, .55, "lit"), (1, 4.575, 1.00, 2.60, .50, "pad"),
        (2, 1.02, 1.00, 2.58, .50, "night"), (2, 2.575, .80, 2.66, .44, "organ"),
        (4, 2.825, .52, 2.76, .36, "organ"), (4, 4.23, 1.00, 2.58, .50, "night"),
        (5, 1.135, 1.15, 2.54, .58, "pad"), (5, 3.025, 1.02, 2.58, .51, "hare"), (5, 4.915, 1.15, 2.54, .58, "pad"),
        (6, 1.265, 1.25, 2.52, .62, "pad"), (6, 3.42, 1.35, 2.50, .66, "pad")]
PIERS = [(0, .19), (0, 2.20), (0, 4.25), (1, .19), (1, 1.90), (1, 3.72), (1, 5.45), (2, .19), (2, 1.85), (2, 3.30), (4, 2.25), (4, 3.40), (4, 5.06),
         (5, .19), (5, 2.08), (5, 3.97), (5, 5.86), (6, .19), (6, 2.34), (6, 4.50), (7, .22), (7, 5.58)]
SILL = 1.20

w = r.part("walls", solid=True)
stone, count = [], len(plan)
begun = 0
for e in range(count):
    long = math.dist(plan[e], plan[(e + 1) % count])
    if e == 3:
        begun += long
        continue
    m = spot_on(e, 0)
    q = lambda s, y, z=0: tuple(m @ Vector((s, y, z)))
    put = lambda some: stone.append(([q(s, y) for s, y in some], [(begun + s, y) for s, y in some]))
    marks = sorted((s - wide / 2, s + wide / 2, s, wide, spring, rise) for e_, s, wide, spring, rise, _ in BAYS if e_ == e)
    if e == 7:
        put([(1.9, 3.2), (3.7, 3.2), (3.7, TOP), (1.9, TOP)])
        marks = [(1.9, 3.7, None, 0, 0, 0)]
    last = 0
    for s0, s1, s, wide, spring, rise in [*marks, (long, long, None, 0, 0, 0)]:
        put([(last, 0), (s0, 0), (s0, TOP), (last, TOP)])
        last = s1
        if s is None:
            continue
        put([(s0, 0), (s1, 0), (s1, SILL), (s0, SILL)])
        over = [(s + x, y) for x, y in arch(wide, spring, rise)]
        for (xa, ya), (xb, yb) in zip(over, over[1:]):
            put([(xb, yb), (xa, ya), (xa, TOP), (xb, TOP)])
        ring = [(s1, SILL), *over, (s0, SILL)]
        run = lengths(ring)
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            u0, u1 = run[i], run[i] + math.dist(a, b)
            stone.append(([q(*a), q(*b), q(*b, -DEEP), q(*a, -DEEP)], [(0, u0), (0, u1), (DEEP, u1), (DEEP, u0)]))
    begun += long
skin(w, stone, "stucco", colour=shade)
box_in(w, plan, -.3, 6.7, "black", door=7)

# The floor: a border along the walls, and fans all over the rest.
fl_ = r.part("floor", solid=True)
fl_.prism(plan, .15, (0, -.2, 0), "black")
way = [(Vector(plan[(i + 1) % count]) - Vector(plan[i])).normalized() for i in range(count)]
left = [Vector((-v.y, v.x)) for v in way]
mitre = [(left[i - 1] + left[i]) / (1 + left[i - 1].dot(left[i])) for i in range(count)]
inner = [Vector(plan[i]) + mitre[i] * .56 for i in range(count)]
flat(fl_, [tuple(v) for v in inner], 0, "pile")
strip = []
for i in range(count):
    a, b, c, d = Vector(plan[i]), Vector(plan[(i + 1) % count]), inner[(i + 1) % count], inner[i]
    # Whole waves to a wall, and a crest in every corner, so that it meets itself there.
    n = max(1, round((b - a).length / 2.2 * 4)) / 4
    on = lambda v: (v - a).dot(way[i]) / (b - a).length * n + 1 / 16
    strip.append(([(v.x, 0, v.y) for v in (a, d, c, b)], [(on(a), 0), (on(d), 1), (on(c), 1), (on(b), 0)]))
skin(fl_, strip, "pile_edge", smooth=False)
r.doorframe("walnut", "brass")

# The sky comes down behind the walls, and is lighter there. It is one dish, all rounded, so that nobody finds an edge.
lid = r.part("ceiling")
round_ = finer(plan, .55, True)
many = len(round_)


def inward(q, out):
    """The same place, further from the wall by out, going towards the middle."""
    v = Vector((.2, 7.0)) - Vector(q)
    e = min(range(count), key=lambda i: abs((Vector(q) - Vector(plan[i])).dot(left[i])) + (0 if -.01 < (Vector(q) - Vector(plan[i])).dot(way[i]) < math.dist(plan[i], plan[(i + 1) % count]) + .01 else 9))
    return Vector(q) + v * (out / max(.5, v.normalized().dot(left[e]) * v.length))


COVE = 1.0
rows = []
for y in (TOP, 4.2, 4.5):
    rows.append([Vector((x, y, z)) for x, z in round_])
for k in range(0, 7):
    a = math.radians(90 * k / 6)
    row = []
    for q in round_:
        at_ = inward(q, COVE * (1 - math.cos(a)))
        row.append(Vector((at_.x, sky(*at_) - COVE * .55 * (1 - math.sin(a)), at_.y)))
    rows.append(row)
for t in (.22, .44, .64, .82, 1):
    rows.append([Vector((x, sky(x, z), z)) for x, z in (tuple(inward(q, COVE).lerp(Vector((.2, 7.0)), t)) for q in round_)])


def evening(v):
    """Colours of the sky: blue going to black overhead, a last light low down behind the door side and none by the picture."""
    low = 1 - ease(3.9, 6.0, v.y)
    away = 1 - .80 * ease(7.5, 13, v.z)
    west = ease(-.2, 1, (-v.x * .8 - (v.z - 7) * .6) / 8) * away
    c = Vector((.028, .042, .150)).lerp(Vector((.130, .230, .700)) * away + Vector((.02, .03, .09)), low ** 1.5)
    c = c.lerp(Vector((.62, .30, .42)), .62 * west * low ** 3.2)
    return tuple(c * (1 + .10 * noise.noise(v * .55) + .05 * noise.noise(v * 1.7)))


skin(lid, [([rows[k][i], rows[k][(i + 1) % many], rows[k + 1][(i + 1) % many], rows[k + 1][i]], None) for k in range(len(rows) - 1) for i in range(many)], "night", colour=evening, soft_to=100)

# Panelling to the height of a hand, with a cap on it.
dado = r.part("dado")
line = [(.935, 0), *plan, (-.935, 0)]
sweep(dado, line, [(.030, 0), (.030, .118), (.026, .128), (.018, .134)], "ebonised")
sweep(dado, line, [(.018, .132), (.014, .148), (.014, .930), (.022, .940), (.030, .950), (.030, .985), (.024, 1.0), (0, 1.0)], "veneer")
sweep(dado, line, [(.0295, .960), (.034, .962), (.034, .972), (.0295, .974)], "brass_dull")
for e in range(8):
    if e == 3:
        continue
    a, b = Vector(plan[e]), Vector(plan[(e + 1) % 8])
    L = (b - a).length
    for s0, s1 in ([(0, 1.86), (3.74, L)] if e == 7 else [(0, L)]):
        n = max(1, round((s1 - s0 - .1) / .95))
        for i in range(n):
            wide = (s1 - s0 - .1) / n
            m = spot_on(e, s0 + .05 + wide * (i + .5), .54, .0135)
            half = (wide - .13) / 2
            sweep(dado, [(half, .30), (-half, .30), (-half, -.30), (half, -.30)], [(0, 0), (0, .004), (-.006, .009), (-.016, .010), (-.020, .005), (-.026, .004), (-.026, 0)], "ebonised", closed=True, wall=True, at=tuple(m.translation), rot=(0, yaw_of(e), 0))
            # The figure stands upright in the panel, and is matched down the middle.
            wide_, tall_, u0 = half - .004, .296, dice.uniform(0, 3)
            for s in (-1, 1):
                some = [(0, -tall_), (s * wide_, -tall_), (s * wide_, tall_), (0, tall_)]
                skin(dado, [([tuple(m @ Vector((x, y, .0030))) for x, y in (some if s > 0 else some[::-1])], [(u0 + y, abs(x) + .2) for x, y in (some if s > 0 else some[::-1])])], "veneer", smooth=False)

# The cornice, all the way round from one side of the stage to the other.
ends = tuple((spot_on(4, 1.95)).translation.xz), tuple((spot_on(2, 3.95)).translation.xz)
path = [Vector(q) for q in (ends[0], *plan[5:], *plan[:3], ends[1])]
ways = [(b - a).normalized() for a, b in zip(path, path[1:])]
side = [Vector((-v.y, v.x)) for v in ways]
turns = [side[0], *((a + b) / (1 + a.dot(b)) for a, b in zip(side, side[1:])), side[-1]]
run = lengths(path)
# Cut finer than its corners, so that it can darken on the way.
fine = [(i, t / 4) for i in range(len(path) - 1) for t in range(4)] + [(len(path) - 2, 1)]


def along(k, y, o):
    i, t = fine[k]
    a, b = path[i] + turns[i] * o, path[i + 1] + turns[i + 1] * o
    q = a.lerp(b, t)
    return q.x, y, q.y


runs = [run[i] + (run[i + 1] - run[i]) * t for i, t in fine]
cor = r.part("cornice")
courses(cor, along, runs, [((3.46, 0), (3.47, .034), None, "stucco"), ((3.47, .034), (3.525, .034), None, "stucco"), ((3.525, .034), (3.53, .046), None, "stucco"),
                          ((3.53, .046), (3.665, .046), "guilloche", "cast"), ((3.665, .046), (3.675, .062), None, "gold_leaf"), ((3.675, .062), (3.70, .066), None, "gold_leaf"),
                          ((3.70, .066), (3.775, .120), "eggs", "cast"), ((3.775, .120), (3.785, .185), None, "stucco"), ((3.785, .185), (3.845, .190), None, "stucco"),
                          ((3.845, .190), (3.885, .215), None, "stucco"), ((3.885, .215), (TOP, .215), None, "stucco"), ((TOP, .215), (TOP + .004, 0), None, "stucco")], colour=shade)

def turned_back(x, z):
    """Out from a wall, along and back again, for a moulding that goes round something that stands on it."""
    return [(-x, 0), (-x, z), (x, z), (x, 0)]


def volute(p, m, x, y, z, q, way, deep=.022, **kw):
    """A scroll at the corner of a capital, seen from the front, rolled up towards way."""
    pts, n = [], 10
    for i in range(n + 1):
        t = i / n
        a, r_ = math.pi * (.62 - 2.75 * t), q * (1 - .78 * t)
        pts.append((Vector((x + way * math.cos(a) * r_, y + math.sin(a) * r_)), Vector((x + way * math.cos(a) * max(0, r_ - .30 * q), y + math.sin(a) * max(0, r_ - .30 * q)))))
    faces = []
    w_ = lambda v, d: tuple(m @ Vector((v.x, v.y, z + d)))
    for i, ((a, b), (c, d)) in enumerate(zip(pts, pts[1:])):
        up = lambda k: .006 * k / n     # the eye stands out furthest
        faces += [([w_(a, up(i)), w_(b, up(i)), w_(d, up(i + 1)), w_(c, up(i + 1))][::way], None), ([w_(a, up(i)), w_(c, up(i + 1)), w_(c, -deep), w_(a, -deep)][::way], None)]
    skin(p, faces, "gold_leaf", **kw)


def console(p, m, x, y0, y1, out, wide, **kw):
    """A bracket that comes out of the wall in an S."""
    t, o = y1 - y0, out
    line = [(0, 0), (.16 * o, .01 * t), (.34 * o, .10 * t), (.37 * o, .24 * t), (.32 * o, .38 * t), (.42 * o, .54 * t), (.72 * o, .66 * t), (.94 * o, .76 * t), (o, .88 * t), (.96 * o, t)]
    v = lambda s, k: tuple(m @ Vector((x + s * wide / 2, y0 + line[k][1], line[k][0])))
    n, foot = len(line), lambda s: tuple(m @ Vector((x + s * wide / 2, y1, 0)))
    faces = [([v(-1, k), v(1, k), v(1, k + 1), v(-1, k + 1)], [(0, line[k][1]), (wide, line[k][1]), (wide, line[k + 1][1]), (0, line[k + 1][1])]) for k in range(n - 1)]
    skin(p, faces, "stucco", soft_to=60, **kw)
    skin(p, [([foot(s), *(v(s, k) for k in range(n))][::s], None) for s in (-1, 1)], "stucco", smooth=False, **kw)


ATTIC = [(.022, .994), (.022, 1.050), (.007, 1.052), (.016, 1.057), (.022, 1.068), (.016, 1.080), (.007, 1.088), (.001, 1.097), (-.001, 1.107), (.003, 1.116), (.008, 1.119), (.012, 1.127), (.008, 1.135), (.003, 1.137), (.003, 1.144), (-.002, 1.150)]
for j, (e, s) in enumerate(PIERS):
    # A pilaster: a bed for it on the panelling, a base of two rolls and a hollow, leaves and shells up the middle in a sunk
    # panel, a palmette for a head and a scroll at either corner. Two that meet in a corner are not quite as high as each
    # other, so that their ledges do not share a face.
    m = spot_on(e, s, .004 * (j % 2))
    half, out = (.17, .070) if e != 7 else (.15, .070)
    round_it = dict(at=tuple(m.translation), rot=(0, yaw_of(e), 0), caps=False)
    sweep(dado, turned_back(half + .022, out + .022), [(-.085, .876), (-.062, .884), (-.040, .904), (-.030, .930), (-.012, .944), (.006, .948), (.011, .958), (.011, .984), (.005, .9935), (-.088, .9945)], "veneer", **round_it)
    sweep(cor, turned_back(half, out), ATTIC, "stucco", colour=shade, **round_it)
    block(cor, m, (-half, 1.15, -.002), (half, 3.20, out), "stucco", "lr", colour=shade)
    v0, v1 = row_of("shaft")
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    ys = [1.149 + 2.051 * i / 4 for i in range(5)]
    across = [(-half, out), (-half + .013, out), (-half + .022, out - .010), (half - .022, out - .010), (half - .013, out), (half, out)]
    on = lambda x, y: ((y - 1.15) / 2.05 * 2, v1 + (v0 - v1) * (x + half) / 2 / half)
    skin(cor, [([q(xa, a, za), q(xb, a, zb), q(xb, b, zb), q(xa, b, za)], [on(xa, a), on(xb, a), on(xb, b), on(xa, b)]) for a, b in zip(ys, ys[1:]) for (xa, za), (xb, zb) in zip(across, across[1:])], "cast", colour=shade)
    v0, v1 = row_of("frieze")
    rows_ = [(t, 3.20 + .22 * t, .055 * t ** 2.1) for t in (0, .34, .66, 1)]
    bell = []
    for (ta, ya, oa), (tb, yb, ob) in zip(rows_, rows_[1:]):
        va, vb = v0 + (v1 - v0) * ta, v0 + (v1 - v0) * tb
        bell.append(([q(-half - oa, ya, out + oa), q(half + oa, ya, out + oa), q(half + ob, yb, out + ob), q(-half - ob, yb, out + ob)], [(.02 - .02 * ta, va), (.23 + .02 * ta, va), (.23 + .02 * tb, vb), (.02 - .02 * tb, vb)]))
        for s_ in (-1, 1):
            bell.append(([q(s_ * (half + oa), ya, 0), q(s_ * (half + oa), ya, out + oa), q(s_ * (half + ob), yb, out + ob), q(s_ * (half + ob), yb, 0)][::-s_], [(.08, va), (.17, va), (.17, vb), (.08, vb)][::-s_]))
    skin(cor, bell, "giltwork", colour=shade)
    for s_ in (-1, 1):
        volute(cor, m, s_ * (half + .024), 3.376, out + .062, .042, s_, colour=shade)
    sweep(cor, turned_back(half + .058, out + .062), [(-.10, 3.417), (0, 3.418), (.003, 3.428), (.008, 3.436), (.013, 3.440), (.015, 3.450), (.012, 3.462), (-.10, 3.463)], "stucco", colour=shade, **round_it)
    sweep(cor, turned_back(half, out), [(-.002, 3.180), (.008, 3.183), (.012, 3.193), (.008, 3.203), (-.002, 3.207)], "gold_leaf", colour=shade, **round_it)
for (e0, s0), (e1, s1) in zip(PIERS, PIERS[1:] + PIERS[:1]):
    # Where two of them meet there would be a slit between, that nobody could have plastered.
    if e1 != e0 and (e0, e1) != (2, 4):
        a, b = spot_on(e0, s0), spot_on(e1, s1)
        ha, hb = (.17 if e != 7 else .15 for e in (e0, e1))
        A_, B_ = (lambda y: a @ Vector((ha, y, .058))), (lambda y: b @ Vector((-hb, y, .058)))
        if (B_(0) - A_(0)).dot(a.to_3x3() @ Vector((1, 0, 0))) > .003:
            skin(cor, [([tuple(A_(1.05)), tuple(B_(1.05)), tuple(B_(3.40)), tuple(A_(3.40))], None)], "stucco", smooth=False, colour=shade)

# What is in the arches. Buttoned velvet in most, to keep the sound in.
padding = r.part("padding")
face = r.part("arches")
for e, s, wide, spring, rise, kind in BAYS:
    m = spot_on(e, s)
    q = lambda x, y, z=0, m=m: tuple(m @ Vector((x, y, z)))
    over = arch(wide, spring, rise)
    # A border of eggs over the arch, a rope inside that, and a ledge under it.
    ring = [(wide / 2, SILL), *over, (-wide / 2, SILL)]
    outer = [(wide / 2 + .115, SILL), *((x * (1 + .23 / wide), spring + (y - spring) * (rise + .115) / rise) for x, y in over), (-wide / 2 - .115, SILL)]
    runs_ = lengths(ring)
    grow = lambda i, f: Vector(ring[i]).lerp(Vector(outer[i]), f)
    k = .115
    courses(face, lambda i, y, o: q(*grow(i, y / k), o), runs_, [((0, 0), (.004, .026), None, "gold_leaf"), ((.004, .026), (.026, .030), "rope", "giltwork"), ((.026, .030), (.034, .020), None, "stucco"),
                                                              ((.034, .020), (.090, .034), "eggs", "cast"), ((.090, .034), (.112, .038), None, "stucco"), ((.112, .038), (.115, 0), None, "stucco")], turn=True, colour=shade)
    sweep(face, turned_back(wide / 2 + .12, .045), [(-.049, SILL - .100), (0, SILL - .098), (.003, SILL - .086), (.013, SILL - .070), (.021, SILL - .062), (.034, SILL - .058), (.040, SILL - .050), (.040, SILL - .014), (.034, SILL - .006), (.027, SILL + .004), (-.049, SILL + .004)], "stucco",
          at=tuple(m.translation), rot=(0, yaw_of(e), 0), caps=False, colour=shade)
    for s_ in (-1, 1):
        # Brackets under the ledge, longer ones where there is a balcony on it.
        if kind in ("night", "lit"):
            console(face, m, s_ * (wide / 2 - .02), SILL - .196, SILL - .008, .19, .075, colour=shade)
        else:
            console(face, m, s_ * (wide / 2 + .02), SILL - .196, SILL - .097, .062, .080, colour=shade)
    # And a keystone over it all, that leans out and rolls over at the top.
    v0, v1 = row_of("shaft")
    top_ = spring + rise
    stone_ = [(0, .040), (.05, .054), (.16, .058), (.34, .054), (.55, .056), (.74, .068), (.88, .084), (.96, .084), (1, .072)]
    kw_ = lambda t: .050 + .022 * t
    key_ = lambda s_, t, o: q(s_ * kw_(t), top_ - .02 + .175 * t, o)
    skin(face, [([key_(-1, a, oa), key_(1, a, oa), key_(1, b, ob), key_(-1, b, ob)], [(.24 + .22 * a, v1 - .06 + .04 * a), (.24 + .22 * a, v0 + .06 - .04 * a), (.24 + .22 * b, v0 + .06 - .04 * b), (.24 + .22 * b, v1 - .06 + .04 * b)]) for (a, oa), (b, ob) in zip(stone_, stone_[1:])], "giltwork", soft_to=60, colour=shade)
    skin(face, [([key_(s_, 0, 0), *(key_(s_, t, o) for t, o in stone_), key_(s_, 1, 0)][::s_], [(.3 + .02 * k / 11, .1 + .03 * (k % 2)) for k in range(11)]) for s_ in (-1, 1)]
         + [([key_(-1, 0, 0), key_(1, 0, 0), key_(1, 0, .040), key_(-1, 0, .040)], [(.3, .1), (.32, .1), (.32, .13), (.3, .13)]),
            ([key_(-1, 1, .072), key_(1, 1, .072), key_(1, 1, 0), key_(-1, 1, 0)], [(.3, .1), (.32, .1), (.32, .13), (.3, .13)])], "giltwork", smooth=False, colour=shade)
    back_ = -DEEP + .002
    if kind == "pad":
        # Stuffed: it goes back at the edge, where there is a row of nails.
        mid = Vector((0, (SILL + spring) / 2 + .1))
        shrink = lambda pts, d: [Vector(v) + Vector((-math.copysign(min(abs(v[0]), d), v[0]), d if v[1] < SILL + .01 else -d * ease(spring - .2, spring + rise, v[1]))) for v in pts]
        nest_ = [(ring, back_), (shrink(ring, .012), back_ + .030), (shrink(ring, .034), back_ + .052), (shrink(ring, .075), back_ + .064)]
        faces = []
        n = len(ring)
        for (a, za), (b, zb) in zip(nest_, nest_[1:]):
            for i in range(n):
                j = (i + 1) % n
                quad = [a[i], a[j], b[j], b[i]]
                faces.append(([q(*v, z) for v, z in zip(quad, (za, za, zb, zb))], [tuple(v) for v in quad]))
        # The middle is buttoned down as it looks, a finger deep.
        quilt(padding, [tuple(v) for v in nest_[-1][0]], lambda x, y, h_, q=q: q(x, y, nest_[-1][1] - .001 + h_), .14, .024, "buttoned", 1)
        skin(padding, faces, "buttoned", soft_to=80)
    elif kind == "organ":
        skin(face, [([q(*v, back_) for v in ring], [tuple(v) for v in ring])], "trellis", smooth=False, colour=shade)
        # Bars in front of the trellis: uprights that part into two small arches and a ring.
        for x in ((0,) if wide > .7 else ()):
            face.tube([q(x, SILL, back_ + .030), q(x, spring - .10, back_ + .030)], .016, "gold_leaf", 8, colour=shade)
        if wide > .7:
            for c in (-wide / 4, wide / 4):
                face.tube([q(c + (wide / 4 - .008) * math.cos(a), spring - .10 + (wide / 4) * math.sin(a), back_ + .030) for a in (math.pi * i / 10 for i in range(11))], .014, "gold_leaf", 8, colour=shade)
            hoop(face, [q(math.cos(a) * .160, spring + .228 + math.sin(a) * .160, back_ + .030) for a in (2 * math.pi * i / 24 for i in range(24))], .014, "gold_leaf", 6, colour=shade)
        for y in (SILL + .30, SILL + .86):
            bar(face, (wide, .022, .020), q(0, y, back_ + .024), "gold_leaf", (0, yaw_of(e), 0), 0, colour=shade)
    elif kind in ("night", "lit"):
        # A window with nobody at it: eight panes, bars, and a small iron balcony.
        glass = "pane_amber" if kind == "lit" else "pane_night"
        # Somebody has a lamp on, a good way in from the window.
        heart, n = Vector((.12, SILL + .62)), len(ring)
        lamp_ = lambda v, m=m: (lambda p: tuple([.18 + .82 * math.exp(-((p.x - .12) / .34) ** 2 - ((p.y - SILL - .62) / .55) ** 2)] * 3))(m.inverted() @ v)
        nests = [[heart.lerp(Vector(v), t) for v in ring] for t in (1, .72, .46, .22)]
        skin(face, [([q(*a[i], back_ + .004), q(*a[(i + 1) % n], back_ + .004), q(*b[(i + 1) % n], back_ + .004), q(*b[i], back_ + .004)], None) for a, b in zip(nests, nests[1:]) for i in range(n)]
             + [([q(*v, back_ + .004) for v in nests[-1]], None)], glass, smooth=False, colour=lamp_)
        frame_ = [(wide / 2 - .001, SILL), *((x * .998, y) for x, y in over), (-wide / 2 + .001, SILL)]
        sweep(face, frame_, [(0, .052), (.042, .052), (.050, .044), (.050, .006)], "ebonised", closed=True, wall=True, at=q(0, 0, -DEEP), rot=(0, yaw_of(e), 0))
        for x, y0, y1, thick in ((0, SILL, spring + rise - .02, .052), (-wide / 4, SILL, spring + rise * .82, .020), (wide / 4, SILL, spring + rise * .82, .020)):
            bar(face, (thick, y1 - y0, .040 if x == 0 else .026), q(x, (y0 + y1) / 2, back_ + (.024 if x == 0 else .017)), "ebonised", (0, yaw_of(e), 0), .003)
        for y in (SILL + .46, SILL + .92, spring):
            bar(face, (wide - .04, .020 if y != spring else .046, .024 if y != spring else .036), q(0, y, back_ + (.0165 if y != spring else .022)), "ebonised", (0, yaw_of(e), 0), .003)
        bow = lambda t, d=.24, w_=wide / 2 + .10: (w_ * t, .086 + (d - .086) * (1 - abs(t) ** 4))
        for y, thick in ((SILL + .055, .008), (SILL + .50, .012)):
            face.tube([q(bow(t)[0], y, bow(t)[1]) for t in (-1 + i / 8 for i in range(17))], thick, "iron", 6)
        for i in range(13):
            x, z = bow(-.96 + .16 * i)
            belly = .045 if i % 3 else 0
            face.tube([q(x, SILL + .055, z), q(x, SILL + .16, z + belly), q(x, SILL + .28, z + belly * .3), q(x, SILL + .50, z)], .0055, "iron", 5)
        block(face, m, (-wide / 2 - .11, SILL - .010, .030), (wide / 2 + .11, SILL + .046, .225), "stucco", colour=shade)
    else:
        # A niche with a shell for a head, and the hare of the house in it.
        nich = lambda u, v: (lambda a: q(math.cos(a) * wide / 2 * .999, SILL + (spring - SILL) * v, -math.sin(a) * (DEEP - .004)))(math.pi * u)
        # Painted, or a plaster hare is not to be seen before plaster.
        face.sheet(lambda u, v: nich(u, v), 14, 1, "stucco", colour=lambda v: tuple(k_ * c for k_, c in zip((.06, .27, .42), shade(v))))

        def head_(u, v):
            a, ribs = math.pi * u, 1 - .30 * abs(math.sin(math.pi * u * 7)) ** .5
            return q(math.cos(a) * wide / 2 * .999 * v, spring + math.sin(a) * rise * .999 * v, -(DEEP - .004) * math.sqrt(max(0, 1 - v * v)) * ribs)
        face.sheet(lambda u, v: head_(u, v), 42, 4, "gold_leaf", colour=lambda v: tuple(.85 * c for c in shade(v)))
        face.lathe([(.15, 0), (.17, .02), (.17, .05), (.12, .07), (.10, .20), (.14, .24), (.18, .27), (.18, .31), (0, .31)], q(0, SILL + .004, .015), "stucco", 24, scale=(1, 1, .8), colour=shade)
        turn_ = place(q(0, SILL + .312, .02), (0, yaw_of(e) + 14, 0), .62)
        pts, tris = usagi._skin(1500)
        # Not in the lightmap, where a thing this round and this small is one even brown.
        hare = r.part("niche_hare", lm=0, touch=dict(sounds=["stone_0", "stone_1", "stone_2"], volume=.4)).mesh([turn_ @ v for v in pts], tris, "stucco", _round=True, colour="#fff6e8")
        # The walls have cracks and it has none: it is of a better place in the plaster.
        on_ = hare.bm.loops.layers.uv.active
        for part_ in hare.bm.faces:
            for l in part_.loops:
                l[on_].uv += Vector((.17, -.235))


# -- along the top of the walls: balusters, tiles, gables, and what grows there ---------------------------------
par = r.part("parapet", lm=0)


def finial(p, m, x, y, z, k=1, kind="urn"):
    at_ = tuple(m @ Vector((x, y, z)))
    if kind == "urn":
        p.lathe([(.075, 0), (.075, .03), (.030, .05), (.026, .08), (.070, .12), (.105, .19), (.098, .235), (.070, .25), (.085, .27), (.060, .30), (.022, .335), (.030, .365), (0, .40)], at_, "stucco", 11, scale=k, colour=shade)
    else:
        p.lathe([(.085, 0), (.085, .04), (.055, .05), (.066, .09), (.062, .11), (.050, .12), (.018, .40)], at_, "stucco", 4, (0, 45, 0), scale=k, facets=True, colour=shade)
        p.ball(.036, tuple(m @ Vector((x, y + .42 * k, z))), "gold_leaf", seg=8, scale=(k, k, k), colour=shade)


def fronts(m, n, p=None, way=(0, 0, 1), k=-.30):
    """Of what was added to a part since it had n faces, only what looks into the room: there is nowhere to stand behind it."""
    p = p or par
    way = m.to_3x3() @ Vector(way)
    p.bm.normal_update()
    p.bm.faces.ensure_lookup_table()
    bmesh.ops.delete(p.bm, geom=[f_ for f_ in p.bm.faces[n:] if f_.normal.dot(way) < k], context="FACES")


def balusters(e, s0, s1, posts, kind="urn", tall=.30):
    m = spot_on(e, 0)
    block(par, m, (s0, TOP - .01, .045), (s1, TOP + .055, .185), "stucco", "fblrt", colour=shade)
    block(par, m, (s0, TOP + .055 + tall, .040), (s1, TOP + .115 + tall, .190), "stucco", "fblrtu", colour=shade)
    stops, n0 = sorted([s0, *posts, s1]), len(par.bm.faces)
    for s in posts:
        block(par, m, (s - .11, TOP - .008, .032), (s + .11, TOP + .135 + tall, .198), "stucco", "fblrt", colour=shade)
        finial(par, m, s, TOP + .135 + tall, .115, .9, kind)
    for a, b in zip(stops, stops[1:]):
        a, b = a + (.11 if a in posts else 0), b - (.11 if b in posts else 0)
        n = max(0, round((b - a) / .185))
        for i in range(n):
            par.lathe([(.034, 0), (.034, .025), (.018, .045), (.043, .115), (.017, .23), (.030, .27), (.030, tall)], tuple(m @ Vector((a + (b - a) * (i + .5) / n, TOP + .055, .115))), "stucco", 7, colour=shade)
    fronts(m, n0)


def tiled(m, x0, x1, ridge, eave):
    """A lean-to roof of barrel tiles in two courses. ridge and eave are (y, out)."""
    (y0, o0), (y1, o1) = ridge, eave
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    fall = Vector((0, y1 - y0, o1 - o0))
    up = Vector((0, o1 - o0, y0 - y1)).normalized()
    pt = lambda x, t, lift=0: q(*(Vector((x, y0, o0)) + fall * t + up * lift))
    skin(par, [([pt(x0, 1), pt(x1, 1), pt(x1, 0), pt(x0, 0)], None)], "tiles_red", colour=lambda v: tuple(.55 * c for c in shade(v)))
    skin(par, [([pt(x0, 0, -.03), pt(x1, 0, -.03), pt(x1, 1, -.03), pt(x0, 1, -.03)], None), ([pt(x0, 1, -.03), pt(x1, 1, -.03), pt(x1, 1), pt(x0, 1)], None),
               ([pt(x0, 0, -.03), pt(x0, 1, -.03), pt(x0, 1), pt(x0, 0)], None), ([pt(x1, 1, -.03), pt(x1, 0, -.03), pt(x1, 0), pt(x1, 1)], None)], "veneer", smooth=False, colour="#9a9a9a")
    n = round((x1 - x0) / .185)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        for t0, t1, lift in ((.42, 1.05, 0), (0, .50, .022)):
            j, tone = dice.uniform(-.006, .006), dice.uniform(.72, 1.08)
            rows_ = []
            for t, r_ in ((t0, .062), (t1, .078)):
                rows_.append([pt(x + j - math.cos(a) * r_, t, lift + math.sin(a) * r_) for a in (math.pi * k / 6 for k in (0, 1.2, 2.4, 3.6, 4.8, 6))])
            faces = [([rows_[1][k], rows_[1][k + 1], rows_[0][k + 1], rows_[0][k]], None) for k in range(5)]
            faces.append((rows_[1][::-1], None))
            skin(par, faces, "tiles_red", colour=lambda v, tone=tone: tuple(tone * c for c in shade(v)))
    for i in range(max(2, round((x1 - x0) / .42)) + 1):
        # The ends of the rafters.
        x = x0 + .06 + (x1 - x0 - .12) * i / max(2, round((x1 - x0) / .42))
        skin(par, [
            ([pt(x - .027, .02, -.095), pt(x + .027, .02, -.095), pt(x + .027, .95, -.095), pt(x - .027, .95, -.095)], None),
            ([pt(x - .027, .95, -.095), pt(x + .027, .95, -.095), pt(x + .027, .95, -.029), pt(x - .027, .95, -.029)], None),
            ([pt(x - .027, .02, -.095), pt(x - .027, .95, -.095), pt(x - .027, .95, -.029), pt(x - .027, .02, -.029)], None),
            ([pt(x + .027, .95, -.095), pt(x + .027, .02, -.095), pt(x + .027, .02, -.029), pt(x + .027, .95, -.029)], None)], "veneer", smooth=False, colour="#8a8a8a")


def gable(e, s, half, tall, hole=True):
    """The top of a wall as the Spanish cut it, with a coping, and a round window high up."""
    m = spot_on(e, s)
    right = [(half, 0), (half, .16), (half * .80, .20), (half * .70, tall * .46), (half * .47, tall * .52), (half * .40, tall * .80), (half * .20, tall * .95), (0, tall)]
    line_ = softer([*right, *((-x, y) for x, y in right[-2::-1])], .13, 4)
    yaw = yaw_of(e)
    par.plate([(x, y) for x, y in line_], .11, tuple(m @ Vector((0, TOP - .004, .055))), "stucco", (0, yaw, 0), colour=shade)
    sweep(par, line_, [(0, .185), (-.030, .185), (-.050, .165), (-.050, .055), (-.030, .035), (0, .035)], "stucco", wall=True, at=tuple(m @ Vector((0, TOP - .004, 0))), rot=(0, yaw, 0), colour=shade)
    n0 = len(par.bm.faces)
    finial(par, m, 0, TOP + tall + .035, .11, .8)
    for x in (-half + .03, half - .03):
        finial(par, m, x, TOP + .19, .11, .7, "point")
    fronts(m, n0)
    if hole:
        c = lambda a, q, z=.175: tuple(m @ Vector((math.cos(a) * q, TOP + tall * .56 + math.sin(a) * q, z)))
        hoop(par, [c(2 * math.pi * i / 24, .135) for i in range(24)], .026, "stucco", 6, colour=shade)
        skin(par, [([c(2 * math.pi * i / 24, .13, .170) for i in range(24)], None)], "pane_night", smooth=False)
        for a in (0, math.pi / 2):
            par.tube([c(a, .13, .175), c(a + math.pi, .13, .175)], .009, "iron", 5, caps=False)


balusters(5, 0, 6.05, (.19, 2.08, 3.97, 5.86))
block(par, spot_on(1, 0), (.10, TOP - .008, -.01), (5.52, TOP + .47, .045), "stucco", "flr", colour=lambda v: tuple(.8 * c for c in shade(v)))
tiled(spot_on(1, 0), .16, 5.46, (TOP + .52, .02), (TOP + .10, .52))
balusters(2, 0, 3.92, (.19, 1.85, 3.30), "point")
balusters(4, 2.0, 5.25, (2.25, 3.40, 5.06), "point")
gable(0, 2.22, 1.72, .92)
gable(6, 2.35, 1.50, .98)
block(par, spot_on(0, 0), (0, TOP - .008, .05), (4.44, TOP + .12, .17), "stucco", "fblrt", colour=shade)
block(par, spot_on(6, 0), (0, TOP - .008, .05), (4.69, TOP + .12, .17), "stucco", "fblrt", colour=shade)
# Cypresses that stand in the garden behind, which is as deep as a hand.
trees = r.part("cypresses", loose=True, lm=0)
for e, s, tall in ((6, .42, .85), (6, .72, 1.12), (0, 4.20, 1.05), (5, 5.25, 1.10), (5, 4.72, .84), (4, 4.50, .74), (2, .80, .86), (2, 1.12, .62), (5, 1.30, .92)):
    m = spot_on(e, s)
    trees.lathe([(.02, 0), (.115, .12), (.140, .34), (.115, .62), (.060, .86), (.018, .98), (0, 1)], tuple(m @ Vector((0, TOP - .02, .035))), "leaf_dark", 9, (0, yaw_of(e), dice.uniform(-2, 2)), scale=(.9 * tall ** .5, tall, .22), wobble=.55, caps=False, colour=lambda v: tuple(.7 * c for c in shade(v)))
flora.foliage(r, "creeper", sway=.012)
climb = r.part("creepers", loose=True, lm=0)
for e, pts in ((5, [(2.9, TOP + .40, .22), (3.3, TOP + .30, .25), (3.62, TOP + .02, .27), (3.70, 3.62, .23), (3.56, 3.30, .10), (3.62, 2.95, .07), (3.55, 2.62, .06)]),
               (5, [(3.3, TOP + .30, .24), (2.75, TOP + .10, .26), (2.42, 3.80, .26), (2.40, 3.52, .13), (2.46, 3.2, .06)]),
               (0, [(3.0, TOP + .36, .20), (3.5, TOP + .16, .22), (3.95, TOP + .02, .27), (4.02, 3.58, .20), (3.96, 3.25, .06), (4.02, 2.8, .06)]),
               (2, [(.5, TOP + .42, .23), (1.0, TOP + .38, .24), (1.45, TOP + .06, .26), (1.62, 3.62, .23), (1.60, 3.25, .06)]),
               (6, [(3.4, TOP + .30, .20), (2.9, TOP + .12, .22), (2.72, 3.86, .27), (2.70, 3.50, .16), (2.64, 3.2, .06), (2.68, 2.9, .06)])):
    m = spot_on(e, 0)
    flora.vine(climb, [tuple(m @ Vector(q)) for q in pts], "creeper", rng=dice, spacing=.062, size=.115, colour="#2f5a34", tip="#6f8f4a", r=.006, sway=.2)

# Over the door, the box that the pictures come out of: a little house with two small windows and a ledge.
hut = r.part("projection_box")
m = place((0, 0, 0), (0, 0, 0))
skin(hut, [([(-1.36, TOP - .01, .10), (1.36, TOP - .01, .10), (1.36, 5.42, .10), (-1.36, 5.42, .10)], [(0, 0), (2.72, 0), (2.72, 1.52), (0, 1.52)]),
           ([(1.36, TOP, .10), (1.36, TOP, 0), (1.36, 5.42, 0), (1.36, 5.42, .10)], [(0, 0), (.1, 0), (.1, 1.52), (0, 1.52)]),
           ([(-1.36, TOP, 0), (-1.36, TOP, .10), (-1.36, 5.42, .10), (-1.36, 5.42, 0)], [(0, 0), (.1, 0), (.1, 1.52), (0, 1.52)])], "stucco", smooth=False, colour=shade)
for x in (-1.27, 1.27):
    block(hut, m, (x - .11, TOP - .008, 0), (x + .11, 5.12, .135), "stucco", "flr", colour=shade)
    block(hut, m, (x - .13, 5.04, 0), (x + .13, 5.12, .155), "stucco", "flrtu", colour=shade)
tiled(m, -1.55, 1.55, (5.52, .02), (5.20, .46))
over = arch(.98, 4.72, .32, 12)
ring = [(.49, 4.345), *over, (-.49, 4.345)]
skin(hut, [([(x, y, .104) for x, y in ring], None)], "black", smooth=False)
wide_ = [(.575, 4.345), *((x * 1.17, 4.72 + (y - 4.72) * 1.26) for x, y in over), (-.575, 4.345)]
courses(hut, lambda i, y, o: (*Vector(ring[i]).lerp(Vector(wide_[i]), y / .085), .10 + o), lengths(ring), [((0, 0), (.004, .022), None, "stucco"), ((.004, .022), (.080, .026), "eggs", "cast"), ((.080, .026), (.085, 0), None, "stucco")], colour=shade)
# The ledge, on three brackets, and a rail each side of the lens and none in front of it.
block(hut, m, (-.72, 4.235, 0), (.72, 4.342, .90), "stucco", "flrtu", colour=shade)
block(hut, m, (-.68, 4.185, 0), (.68, 4.235, .84), "stucco", "flru", colour=shade)
for x in (-.50, 0, .50):
    hut.plate([(0, 0), (.72, 0), (.70, -.06), (.50, -.10), (.34, -.20), (.24, -.27), (0, -.28)][::-1], .12, (x + .06, 4.186, .08), "stucco", (0, -90, 0), colour=shade)
for s_ in (-1, 1):
    pts = [(s_ * .70, .12), (s_ * .70, .87), (s_ * .27, .87)]
    for y in (4.40, 4.62):
        hut.tube([(x, y, z) for x, z in pts], .010, "iron", 6)
    for i in range(11):
        t = i / 10 * 1.18
        x, z = (s_ * .70, .12 + t) if t < .75 else (s_ * (.70 - (t - .75)), .87)
        hut.tube([(x, 4.342, z), (x, 4.62, z)], .006, "iron", 5)
for x, y, lit_ in ((-.93, 4.66, True), (.93, 4.66, False)):
    # A port is a foot square, with a steel shutter above it on a chain, for when the film catches fire.
    skin(hut, [([(x - .15, y - .15, .106), (x + .15, y - .15, .106), (x + .15, y + .15, .106), (x - .15, y + .15, .106)], None)], "pane_amber" if lit_ else "black", smooth=False)
    sweep(hut, rounded(.30, .30, .012, 2, x, y), [(0, .004), (0, .030), (-.008, .036), (-.030, .036), (-.040, .024), (-.040, 0)], "brass_dull", closed=True, wall=True, at=(0, 0, .10))
    for k in (-1, 1):
        bar(hut, (.018, .62, .020), (x + k * .185, y + .10, .112), "iron", bevel=.003)
    bar(hut, (.372, .20, .008), (x, y + .30, .124), "iron", bevel=.002)
    bar(hut, (.10, .018, .016), (x, y + .235, .134), "iron", bevel=.004)
# Whoever works there has come to the window.
ear = lambda x0, y0, turn, long, w_: [(x0 + math.cos(a) * w_ * math.cos(turn) - (math.sin(a) * long / 2 + long / 2) * math.sin(turn), y0 + math.cos(a) * w_ * math.sin(turn) + (math.sin(a) * long / 2 + long / 2) * math.cos(turn)) for a in (2 * math.pi * i / 16 for i in range(16))]
for z_, some in ((.1085, [(-.96 + math.cos(a) * .062, 4.585 + math.sin(a) * .052) for a in (2 * math.pi * i / 20 for i in range(20))]), (.1090, ear(-.985, 4.62, .16, .125, .017)), (.1095, ear(-.945, 4.62, -.22, .120, .017)),
                 (.1100, [(-1.066, 4.513), (-.854, 4.513), (-.875, 4.548), (-.935, 4.560), (-.985, 4.560), (-1.045, 4.548)])):
    skin(hut, [([(x, y, z_) for x, y in some], None)], "black", smooth=False)

# The way out: a glass box on the cornice. It is told in one picture, and it is as dim as they are allowed to be.
ex = r.part("way_out")
bar(ex, (.44, .245, .085), (0, 3.600, .262), "brass_dull", bevel=.008, segments=2)
ex.card(.39, .195, (0, 3.600, .3085), "exit_glass", uv_box=(.004, .804, .246, .925))
for x in (-.15, .15):
    bar(ex, (.030, .030, .20), (x, 3.62, .13), "brass_dull", bevel=.004)
r.light((0, 3.55, .62), "#5fbf8c", .10, 1.6, bulb=.1)

# What has been on, or will be, either side of the door, each with its own small lamp.
r.mat("prints", "#ffffff", tex="prints_x", relief=False, gloss=.4)
bills = r.part("bills")
for x, k in ((-1.86, 3), (1.95, 15)):
    f.picture(bills, (x, 2.16, .002), (1.0, 1.0), "black", "brass", border=.075, deep=.04)
    bills.card(1.0, 1.0, (x, 2.16, .0185), "prints", uv_box=(k % 4 / 4 + .002, 1 - (k // 4 + 1) / 4 + .002, k % 4 / 4 + .248, 1 - k // 4 / 4 - .002))
    bills.tube([(x, 2.80, .004), (x, 2.86, .10), (x, 2.84, .17)], .008, "brass", 6, caps=False)
    bills.tube([(x - .22, 2.83, .175), (x + .22, 2.83, .175)], .024, "brass", 10)
    r.light((x, 2.72, .42), "#ffd9a8", .5, 2.4, bulb=.12)


# -- the screen, and the arch it is seen through -------------------------------------------------------------------
r.part("picture", (0, SY, SZ), (0, 180, 0), loose=True, lm=0, screen=dict(light=dict(colour="#aeb0c4", power=11, reach=15, bulb=1.4, at=[0, 0, 1.4]))).card(SW, SH_, (0, 0, 0), "screen")
back = r.part("proscenium", solid=True)
xs = [-5.93, -5.4, -4.9, -4.4, -3.93] + [-3.93 + 7.86 * i / 16 for i in range(1, 16)] + [3.93, 4.4, 4.9, 5.5, 6.16]
skin(back, [([(a, .55, WZ), (a, h(a, WZ) + .03, WZ), (b, h(b, WZ) + .03, WZ), (b, .55, WZ)], [(a, .55), (a, h(a, WZ)), (b, h(b, WZ)), (b, .55)]) for a, b in zip(xs, xs[1:])], "black", smooth=False)
# A black lid behind the arch, or the evening would show over the top of the picture from low down.
skin(back, [([(a, h(a, 12.3) + .06, 12.13), (a, h(a, WZ) + .03, WZ + .01), (b, h(b, WZ) + .03, WZ + .01), (b, h(b, 12.3) + .06, 12.13)][::-1], None) for a, b in zip(xs, xs[1:])], "black", smooth=False)
# And down either side, behind the towers, where there was a slit with evening in it.
skin(back, [([(x, .55, z0), (x, .55, z1), (x, h(x, z1) + .03, z1), (x, h(x, 12.3) + .05, z0)][::s], None) for x, s, z0, z1 in ((5.84, 1, 12.13, WZ + .01), (5.86, -1, 12.13, WZ + .01), (-5.84, -1, 12.13, WZ + .01), (-5.86, 1, 12.13, WZ + .01))], "black", smooth=False)
# Black round the picture, and a thin dull line outside that. Nothing here shines.
r.mat("masking", "#0a0a0b", tex="cloth", tile=.5, gloss=.02)
sweep(back, rounded(SW + .044, SH_ + .044, .010, 2, 0, SY), [(0, 0), (0, .036), (-.005, .042), (-.060, .042), (-.066, .036), (-.066, 0)], "masking", closed=True, wall=True, at=(0, 0, WZ), rot=(0, 180, 0))
for s in (-1, 1):
    # Three steps either side, reeded, each lower than the last.
    for x, wide, deep, top in ((4.07, .26, .20, 4.92), (4.32, .24, .145, 4.66), (4.55, .22, .09, 4.34)):
        bar(back, (wide, top - .61, deep + .02), (s * x, (top + .61) / 2, WZ - deep / 2 + .01), "ebonised", bevel=.008, grain=1)
        bar(back, (wide + .024, .035, deep + .036), (s * x, top + .0175, WZ - deep / 2 + .002), "gold_leaf", bevel=.006, colour="#6a6a6a")
        bar(back, (wide - .004, .20, deep + .034), (s * x, .72, WZ - deep / 2 - .002), "ebonised", bevel=.008)
        for k in (-1, 0, 1):
            back.cyl(.021, top - .62 - .28, (s * x + k * .062, .84, WZ - deep), "ebonised", seg=8, bevel=.012)

# The arch, a yard in front of the curtains: a shallow curve of cast plaster on two towers, and the organ is in those.
F = place((0, 0, FRONT), (0, 180, 0))
front_ = r.part("arch")
HX = 5.42
xs = [-HX + 2 * HX * i / 28 for i in range(29)]
low = lambda x: h(x, 12.3) - .10
GOLD = lambda v: tuple(min(1, 1.9 * c) for c in shade(v))
band = [((0, -.14), (0, .030), None, "stucco"), ((0, .030), (.060, .034), "rope", "giltwork"), ((.060, .034), (.070, 0), None, "stucco"), ((.070, 0), (.290, 0), "frieze", "giltwork"),
        ((.290, 0), (.300, .016), None, "stucco"), ((.300, .016), (.365, .070), "eggs", "cast"), ((.365, .070), (.375, .105), None, "stucco"), ((.375, .105), (.420, .110), None, "stucco"),
        ((.420, .110), (.424, -.14), None, "stucco"), ((.424, -.14), (0, -.14), None, "stucco")]
courses(front_, lambda i, y, o: tuple(F @ Vector((xs[i], low(xs[i]) + y, o))), lengths([(x, low(x)) for x in xs]), band, motif=4, colour=GOLD)
crown_ = [(x, low(x) + .424) for x in xs]
for x in (-4.05, -2.70, -1.35, 1.35, 2.70, 4.05):
    y = low(x) + .420
    block(front_, F, (x - .085, y - .01, -.10), (x + .085, y + .07, .07), "stucco", "fblrt", colour=GOLD)
    finial(front_, F, x, y + .07, -.015, .60, "point")
# A shell in the middle of it, and leaves going out to either side.
y = low(0) + .420
block(front_, F, (-.30, y - .01, -.12), (.30, y + .045, .09), "stucco", "fblrt", colour=GOLD)
scallop(front_, tuple(F @ Vector((0, y + .040, .0))), (0, 180, 0), .32, "gold_leaf", 9, 45, 4, .012, .34, colour=GOLD)
for s in (-1, 1):
    front_.curve([tuple(F @ Vector((s * a, y + b, .02))) for a, b in ((.26, .05), (.42, .16), (.58, .13), (.60, .05), (.52, .045), (.50, .09))], [.030, .034, .028, .024, .018, .012], "gold_leaf", seg=7, steps=4, colour=GOLD)
    front_.curve([tuple(F @ Vector((s * a, y + b, .01))) for a, b in ((.54, .10), (.72, .06), (.95, .02), (1.18, -.03))], [.026, .022, .016, .006], "gold_leaf", seg=6, steps=3, colour=GOLD)
for s, far_ in ((1, 6.44), (-1, 6.30)):
    # A tower: a base, an arch with the pipes behind it, and the same mouldings on top.
    x0, x1 = (HX, far_) if s < 0 else (-far_, -HX)
    q = lambda x, y, z=0: tuple(F @ Vector((x, y, z)))
    c, wide, sill, spring, rise, top = (x0 + x1) / 2 - s * .02, .50, 1.66, 3.36, .25, low(HX)
    over = [(c + x, y) for x, y in arch(wide, spring, rise, 12)]
    some = [[(x0, .60), (x1, .60), (x1, sill), (x0, sill)], [(x0, sill), (c - wide / 2, sill), (c - wide / 2, top), (x0, top)], [(c + wide / 2, sill), (x1, sill), (x1, top), (c + wide / 2, top)]]
    some += [[b, a, (a[0], top), (b[0], top)] for a, b in zip(over, over[1:])]
    faces = [([q(*v) for v in one], [tuple(v) for v in one]) for one in some]
    ring = [(c + wide / 2, sill), *over, (c - wide / 2, sill)]
    faces += [([q(*a), q(*b), q(*b, -.10), q(*a, -.10)], [(0, a[1]), (0, b[1]), (.1, b[1]), (.1, a[1])]) for a, b in zip(ring, ring[1:] + ring[:1])]
    inn = x0 if s < 0 else x1
    side_ = [(inn, .60, -.14), (inn, .60, 0), (inn, top, 0), (inn, top, -.14)]
    faces.append(([q(*v) for v in (side_ if s < 0 else side_[::-1])], [(v[2], v[1]) for v in (side_ if s < 0 else side_[::-1])]))
    faces.append(([q(x1, .60, -.14), q(x0, .60, -.14), q(x0, top, -.14), q(x1, top, -.14)], None))
    skin(front_, [(a, b or [(0, 0), (1, 0), (1, 4), (0, 4)]) for a, b in faces], "stucco", colour=shade)
    skin(front_, [([q(*v, -.098) for v in ring], [tuple(v) for v in ring])], "trellis", smooth=False, colour=shade)
    # The pipes, which are only for show, as they mostly were.
    for i in range(5):
        x = c - .19 + .095 * i
        foot, tall_ = sill + .20 - .05 * abs(i - 2), spring + .12 - .10 * abs(i - 2)
        front_.lathe([(.008, sill - foot + .02), (.036, 0), (.036, .06), (.036, .061), (.036, tall_ - foot)], q(x, foot, -.052), "gold_leaf", 10, caps=False, colour=lambda v: tuple(.80 * k for k in shade(v)))
        skin(front_, [([q(x - .020, foot + .07, -.0145), q(x + .020, foot + .07, -.0145), q(x + .014, foot + .14, -.0145), q(x - .014, foot + .14, -.0145)], None)], "ebonised", smooth=False)
    front_.tube([q(c - wide / 2, sill + .95, -.030), q(c + wide / 2, sill + .95, -.030)], .016, "ebonised", 6, caps=False)
    outer = [(c + wide / 2 + .10, sill), *((c + (x - c) * 1.40, spring + (y - spring) * 1.40) for x, y in over), (c - wide / 2 - .10, sill)]
    courses(front_, lambda i, y, o: q(*Vector(ring[i]).lerp(Vector(outer[i]), y / .10), o), lengths(ring), [((0, 0), (.004, .024), None, "gold_leaf"), ((.004, .024), (.030, .028), "rope", "giltwork"), ((.030, .028), (.095, .030), "eggs", "cast"), ((.095, .030), (.10, 0), None, "stucco")], turn=True, colour=GOLD)
    block(front_, F, (c - .37, sill - .05, -.004), (c + .37, sill + .004, .075), "stucco", "flrtu", colour=shade)
    block(front_, F, (x0 - (.03 if s < 0 else 0), .60, 0), (x1 + (.03 if s > 0 else 0), .84, .035), "stucco", "flrt", colour=shade)
    if True:
        a, b, half = .98, 1.50, .30
        v0, v1 = row_of("frieze")
        skin(front_, [([q(c - half, a, .004), q(c + half, a, .004), q(c + half, b, .004), q(c - half, b, .004)], [(.125 - .145, v0), (.125 + .145, v0), (.125 + .145, v1), (.125 - .145, v1)])], "giltwork", smooth=False, colour=GOLD)
        sweep(front_, [(half, b), (-half, b), (-half, a), (half, a)], [(0, 0), (0, .012), (-.012, .020), (-.028, .016), (-.034, 0)], "gold_leaf", closed=True, wall=True, at=q(c, 0, .003), rot=(0, 180, 0), colour=GOLD)
    ends_ = [(x0 - (.0 if s > 0 else .03), top), (x1 + (.0 if s < 0 else .03), top)]
    courses(front_, lambda i, y, o: q(ends_[i][0], top + y, o + .03), lengths(ends_), band, motif=4, colour=GOLD)
    x = x0 - .03 if s < 0 else x1 + .03
    face_ = [(x, top, -.14), (x, top, .06), (x, top + .37, .09), (x, top + .424, .14), (x, top + .424, -.14)]
    skin(front_, [([q(*v) for v in (face_ if s < 0 else face_[::-1])], [(v[2], v[1]) for v in (face_ if s < 0 else face_[::-1])])], "stucco", smooth=False, colour=shade)
    block(front_, F, (c - .10, top + .41, -.10), (c + .10, top + .47, .10), "stucco", "fblrt", colour=GOLD)
    finial(front_, F, c, top + .47, 0, .62)

# The stage: boards, a rounded nosing, and shells along the front with the lamps on the picture's side.
r.mat("boards_dark", "#8a5a3c", tex="boards", tile=2.0, gloss=.4)
front = softer([(6.40, 12.05), (3.4, 11.5), (-3.2, 11.45), (-6.25, 12.05)], .9, 6)
stage = r.part("stage", solid=True)
flat(stage, [*front, (-5.93, 13.2), (6.16, 13.2)], .62, "boards_dark")
sweep(stage, front, [(-.03, 0), (-.03, .07), (0, .075), (0, .12), (.004, .125), (.004, .50), (0, .505), (0, .565), (.014, .575), (.014, .590)], "veneer")
sweep(stage, front, [(0, .586), (.030, .588), (.038, .597), (.038, .611), (.030, .622), (-.028, .623), (-.028, .618)], "brass")
reach, spans = 0, []
for a, b in zip(front, front[1:]):
    spans.append((reach, Vector(a), Vector(b)))
    reach += math.dist(a, b)


def along_front(s, out=0):
    for at_, a, b in spans[::-1]:
        if s >= at_:
            d = (b - a).normalized()
            q = a + d * (s - at_) + Vector((-d.y, d.x)) * out
            return q, math.degrees(math.atan2(-d.y, d.x))


# Palmettes along the front of it, between the two mouldings.
bend = [Vector(v) for v in front]
way_ = [(b - a).normalized() for a, b in zip(bend, bend[1:])]
off_ = [Vector((-v.y, v.x)) for v in way_]
off_ = [off_[0], *((a + b) / (1 + a.dot(b)) for a, b in zip(off_, off_[1:])), off_[-1]]
courses(stage, lambda i, y, o: ((bend[i] + off_[i] * (o + .010)).x, y, (bend[i] + off_[i] * (o + .010)).y), lengths(front), [((.150, 0), (.470, 0), "frieze", "giltwork")], motif=4, colour=lambda v: (.95, .92, .86))
sweep(stage, front, [(.004, .125), (.013, .132), (.013, .148), (.005, .154)], "gold_leaf", colour="#7a7a7a")
sweep(stage, front, [(.005, .466), (.013, .472), (.013, .488), (.004, .495)], "gold_leaf", colour="#7a7a7a")

feet = r.part("footlights", touch=dict(sounds=["tink_0", "tink_1"], volume=.25, size=[2.9, .2, .5], at=[0, .72, 11.75]))
for i in range(9):
    q, yaw = along_front(1.35 + (reach - 2.7) * i / 8, -.16)
    m = place((q.x, .62, q.y), (0, yaw, 0))
    scallop(feet, tuple(m @ Vector((0, .010, -.012))), (0, yaw, 0), .105, "brass_dull", 7, 28, 2, .003, .5)
    bar(feet, (.17, .010, .07), tuple(m @ Vector((0, .006, -.028))), "brass_dull", (0, yaw, 0), .003)
    feet.lathe([(.008, 0), (.010, .012), (.017, .028), (.014, .042), (0, .050)], tuple(m @ Vector((0, .010, -.030))), "foot_glass", 8)

# -- cloth -----------------------------------------------------------------------------------------------------
TZ, TIE = 12.45, 1.25
for s in (-1, 1):
    # The one by the fire bucket is the one that burns. It was never treated for it.
    d = r.part("drape", (s * 4.35, .62, TZ), loose=False, touch=dict(sounds=["cloth_0", "cloth_1", "rustle_0"], volume=.4),
               burn=dict(takes=16, burnt="drape_ash", flame=2.2) if s > 0 else None)

    def gathered(y, X=None):
        """How far aside it is drawn at this height: 1 at the cord."""
        t = (y - TIE) / (4.55 - .138 - .62 - TIE) if X is None else (y - TIE) / (h(X, TZ) - .138 - .62 - TIE)
        return max(0, math.cos(max(0, t) * math.pi / 2)) ** 1.6 if t > 0 else .55 + .45 * (y / TIE) ** 2

    def fold(u, v, s=s):
        """Eleven pleats, drawn aside at the height of an elbow. u goes from the picture to the wall."""
        X = 3.97 + 1.75 * u
        y = v * (h(X, TZ) - .138 - .62)
        pull, across_ = gathered(y, X), 2 * u - 1
        X = 3.97 + .93 * pull + (1.75 - 1.20 * pull) * u
        # Round enough at the cord to lie inside it, and full above it, where the weight of the cloth rests.
        round_ = 1 - pull ** 6 * (1 - math.sqrt(max(0, 1 - .97 * across_ ** 2)))
        full = math.exp(-((y - TIE - .40) / .24) ** 2) * (1 - across_ ** 2)
        z = (.040 + .040 * pull) * round_ * math.sin(u * 22 * math.pi) * (1 + .15 * math.sin(5 * u + 3 * v)) - .03 * pull - .050 * full
        # The pleats are round where there is room for it. Drawn together they are not, or each would go through itself.
        return Vector((s * (X - 4.35 + .010 * (1 - .686 * pull) ** 2 * math.sin(u * 44 * math.pi)), .002 + y, z))

    def aged(c):
        """Light has bleached the front of every pleat, and dust lies in behind and along the foot."""
        pull = gathered(c.y)
        front = max(0, min(1, .5 - (c.z + .03 * pull) / (.10 + .08 * pull)))
        k = (.46 + .50 * front) * (.80 + .20 * ease(.05, .75, c.y)) * (1 - .22 * ease(3.0, 3.9, c.y)) * (1 + .08 * noise.noise(c * 1.7))
        return k, k * (.94 + .06 * front), k * (.94 + .06 * front)
    # A gold edge on the side of the picture, and a hand of fringe along the foot. Its threads are closest about the cord.
    heights = (.026, .075, .135, .19, .235, .265, .288, .312, .34, .385, .45, .56, .72, .87, 1)
    some = lambda a, b, n: evenly(a, b, n) if s > 0 else evenly(b, a, n)
    d_lay = lambda u, v: (u * 2.9, v * 4.4)
    cloth(d, fold, some(.034, 1, 77), heights, "drape", d_lay, colour=aged)
    cloth(d, fold, some(0, .034, 3), heights, "drape_gold", d_lay, colour=aged)
    cloth(d, fold, some(0, 1, 77), (0, .026), "fringe", lambda u, v: (u * 11, v / .026), colour=aged)
    # The band that holds it: a crescent, stiffened, with a cord along either edge.
    tall = lambda k: .036 + .022 * max(0, -math.sin(2 * math.pi * k / 28)) ** .7
    band = [(5.175 + .305 * math.cos(a), .120 * math.sin(a) - .03) for a in (2 * math.pi * k / 28 for k in range(28))]
    lean_ = lambda X: .10 * (X - 5.175)
    rows = [[(s * (X - 4.35), TIE + way_y * tall(k) + lean_(X), z) for k, (X, z) in enumerate(band)] for way_y in (-1, 1)]
    faces = [[rows[0][k], rows[0][(k + 1) % 28], rows[1][(k + 1) % 28], rows[1][k]] for k in range(28)]
    skin(d, [(q if s < 0 else q[::-1], None) for q in faces], "drape_gold")
    for row in rows:
        hoop(d, row, .010, "drape_gold", 6)
    d.tube([(s * 1.12, TIE + .03, .04), (s * 1.16, TIE + .035, .30), (s * 1.16, TIE + .035, WZ - TZ)], .008, "brass", seg=8)
    d.lathe([(.035, 0), (.033, .008), (.010, .012)], (s * 1.16, TIE + .035, WZ - TZ), "brass", 20, (-90, 0, 0))
    for x, drop, k in ((.70, .115, 1.25), (.775, .055, 1.05)):
        # Two tassels, on a cord that comes over the band.
        z = -.03 - .120 * math.sqrt(1 - ((x - .825) / .305) ** 2) - .016
        y = TIE + lean_(x + 4.35)
        d.curve([(s * x, y + .062, z + .026), (s * x, y + .052, z - .004), (s * x, y - .02, z - .006), (s * x, y - .06 - drop, z - .012)], .0055, "drape_gold", seg=6, steps=3)
        tassel(d, (s * x, y - .058 - drop, z - .012), k)
    if s > 0:
        # Afterwards: a black rag along the rail, the hook that held the cord, and a good deal of ash on the boards.
        # The heap keeps off the edge of the stage, and the rag is measured from the heap.
        f.ash(r, (s * 4.35 + .45, .6225, TZ - .02), .38, 14, name="drape_ash", wood=False)
        da = r.parts[-1]
        hx, hy, hz = s * 4.35 - da.at[0], .62 - da.at[1], TZ - da.at[2]
        low = lambda u: .915 - .055 * abs(math.sin(u * 9 + 1)) - .045 * noise.noise(Vector((u * 11, 0, 3))) - .10 * max(0, u - .8)
        da.sheet(lambda u, v: tuple(Vector(fold(u, low(u) + (1 - low(u)) * v)) + Vector((hx, hy, hz))), 52, 2, "drape", uv_scale=(2.9 / .9, .5),
                 colour=lambda c: mix("#17100f", "#8a6a60", max(0, min(1, (c.y - hy - 3.86) * 3.2))))
        da.tube([(hx + s * 1.12, hy + TIE + .03, hz + .04), (hx + s * 1.16, hy + TIE + .035, hz + .30), (hx + s * 1.16, hy + TIE + .035, WZ - da.at[2])], .008, "brass", seg=6)
        da.lathe([(.035, 0), (.033, .008), (.010, .012)], (hx + s * 1.16, hy + TIE + .035, WZ - da.at[2]), "brass", 16, (-90, 0, 0))

val = r.part("valance")
curve_ = lambda z, drop, n=30, x0=-6.12, x1=6.28: [(x0 + (x1 - x0) * k / n, h(x0 + (x1 - x0) * k / n, z) - drop, z) for k in range(n + 1)]
val.tube(curve_(TZ, .10), .014, "brass", seg=10)
for i in range(11):
    x = -5.8 + 1.16 * i + (.12 if i else 0)
    val.tube([(x, h(x, TZ) + .02, TZ + .045), (x, h(x, TZ) - .10, TZ + .045), (x, h(x, TZ) - .10, TZ)], .007, "brass", seg=6)
BZ = 12.30
q = [[(x, y + a, BZ + c) for a, c in ((.02, -.022), (-.07, -.022), (-.07, .022), (.02, .022))] for x, y, _ in curve_(BZ, 0, 24)]
skin(val, [([q[i][k], q[i + 1][k], q[i + 1][k + 1], q[i][k + 1]], None) for i in range(24) for k in range(3)], "veneer")


def swag(xa, xb, deep):
    """Cloth pleated at both ends and let hang between them: every fold falls further than the one above it, and the last one ends
    at the very corner."""
    half, mid = (xb - xa) / 2, (xa + xb) / 2
    FOLDS = 5

    def point(u, v):
        U = 2 * u - 1
        x = mid - half * U * (.80 + .20 * v)
        hang = 1 - abs(U) ** 2.1
        lap = (v * FOLDS) % 1 if v < 1 else 1
        y = h(x, BZ) - .012 - (.02 + deep * (v ** .92)) * hang
        out = .030 + .055 * math.sin(v * 2.5) * hang + (.012 + .034 * hang ** .6) * math.sin(math.pi * lap) ** .8
        return Vector((x, y, BZ - out))

    def shade_(c):
        """Dark in under every fold."""
        U = (c.x - mid) / half
        hang = max(.05, 1 - min(1, abs(U)) ** 2.1)
        v = max(0, min(1, (h(c.x, BZ) - .032 - c.y) / (deep * hang))) ** 1.09
        k = .50 + .46 * abs(math.sin(math.pi * v * FOLDS)) ** .7
        return (k * (1 - .25 * abs(U) ** 6),) * 3
    vs = [min(1, (k + t) / FOLDS) for k in range(FOLDS) for t in (0, .22, .5, .78)] + [1]
    cloth(val, point, evenly(0, 1, 20), vs, "drape", lambda u, v: (u * 2 * half + v * .07, v * (deep + .5)), soft_to=100, colour=shade_)
    cloth(val, lambda u, v: point(u, 1) - Vector((0, v * .085 - .008, .012)), evenly(0, 1, 20), (0, 1), "fringe", lambda u, v: (u * round(2 * half / .2), 1 - v))


for xa, xb, deep in ((-1.38, 1.38, .47), (1.26, 3.98, .36), (-3.98, -1.26, .36), (3.86, 6.20, .52), (-6.04, -3.86, .52)):
    swag(xa, xb, deep)
for x0, wide, long_, lop, flutes in ((3.92, .23, 1.02, .55, 4), (-3.92, .23, 1.02, .55, 4), (1.32, .17, .56, 0, 3), (-1.32, .17, .56, 0, 3)):
    # A tail wherever two of them meet, gathered to a knob and fluted, longer on the side of the wall where it hangs by one.
    s = 1 if x0 > 0 else -1

    def tail(u, v, x0=x0, wide=wide, long_=long_, lop=lop, flutes=flutes, s=s):
        U = 1 - 2 * u
        fall = long_ * (1 - .30 * U * U + lop * .5 * U * s)
        X = x0 + U * wide * (.42 + .58 * v ** .7)
        return Vector((X, h(X, BZ) - .012 - v * fall, BZ - .095 - .012 * v - (.012 + .020 * v) * math.cos(u * 2 * flutes * math.pi)))
    dark = lambda c: ((.56 + .42 * max(0, min(1, (BZ - .085 - c.z) / .040))),) * 3
    us = evenly(0, 1, flutes * 6)
    cloth(val, tail, us, (0, .12, .4, .7, 1), "drape", lambda u, v, w_=wide, l_=long_: (u * w_ * 3, v * l_), colour=dark)
    cloth(val, lambda u, v: tail(u, 1) - Vector((0, v * .085 - .008, .009)), us, (0, 1), "fringe", lambda u, v, w_=wide: (u * round(w_ * 14), 1 - v))
    val.lathe([(0, .030), (.022, .026), (.034, .012), (.030, 0), (.036, -.008), (.030, -.016), (.012, -.018), (.012, -.066)][::-1], (x0, h(x0, BZ) - .050, BZ - .118), "drape_gold", 14, (-90, 0, 0))


# -- somewhere to be ------------------------------------------------------------------------------------------
# A nest: a mattress with a bolster round it, in ten pieces with piping between, and too many cushions.
CX, CZ = .2, 8.3
nest = r.part("nest", (CX, 0, CZ), solid=True, lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.25, size=[3, .5, 3], at=[0, .3, 0]))


def rim(a, out=0):
    return Vector((math.cos(a) * (2.55 + out) * (1 + .06 * math.sin(3 * a)), 0, math.sin(a) * (1.75 + out) * (1 + .08 * math.cos(2 * a))))


LAIN = ((-1.1, -.25), (.15, -.45), (1.2, -.1))
lain = lambda x, z: min(1, sum(math.exp(-((x - a) ** 2 + (z - b) ** 2) / .16) for a, b in LAIN))


def bed(x, y, up):
    """The mattress: buttoned down in diamonds as deep as a thumb, and lain on in the middle."""
    return x, .232 + up * (1 - .35 * lain(x, -y)) - .040 * lain(x, -y) + .012 * noise.noise(Vector((x, 0, -y)) * 2.3), -y


quilt(nest, [(v.x, -v.z) for v in (rim(-2 * math.pi * k / 60, -.10) for k in range(60))], bed, 1.7 / 8, .052, "ochre_buttoned",
      colour=lambda c: ((.80 + .20 * lain(c.x, c.z)) * (1 - .30 * ease(.72, .92, math.hypot(c.x / 2.55, c.z / 1.75))) * (1 + .10 * noise.noise(c * 1.3)),) * 3)
SIDES, ALONG = 20, (0, .02, .06, .13, .23, .36, .5, .64, .77, .87, .94, .98, 1)
WELTS = (3, 7)      # which of its sides the seams run along, on the shoulder outside and in


def bolster(k, f_, g, out=0, pleat=0):
    """On the bolster: which of its ten pieces, how far along that, and how far round, from the outside over the top. It is
    broader than a pipe is, with shoulders to it, and hollow where people have sat on it."""
    a = 2 * math.pi * (k + f_) / 10
    c, way = rim(a), (rim(a + .01) - rim(a - .01)).normalized()
    away, cs, sn = Vector((way.z, 0, -way.x)), math.cos(g), math.sin(g)
    e = abs(2 * f_ - 1)
    q = (abs(cs) ** 2.5 + abs(sn) ** 2.5) ** -.4 * (1 - .135 * e ** 9) * (1 + .03 * math.sin(k * 2.1))
    q *= 1 + pleat * e ** 4 + .024 * noise.noise(Vector((k * 3 + f_ * 5, cs * 1.3, sn * 1.3 + 2)))
    sat = (.022 + .018 * math.sin(k * 1.7 + 1)) * max(0, sn) ** 3 * math.sin(math.pi * f_) ** 2
    return c + away * cs * (.280 * q + out) + Vector((0, max(.004, .235 + sn * (.262 * q + out) - sat), 0))


def leant_on(c):
    """Pale along the top, where arms and necks have been, and dark by the floor, where shoes have."""
    k = (.72 + .26 * ease(.36, .49, c.y)) * (.70 + .30 * ease(.02, .20, c.y)) * (1 + .12 * noise.noise(c * 1.9))
    return k, k, k


for k in range(10):
    # Gathered where it is sewn, and drawn in along its two seams.
    rows = [[bolster(k, f_, 2 * math.pi * i / SIDES, -.009 if i in WELTS else 0, .034 * (1 if i % 2 else -1)) for i in range(SIDES)] for f_ in ALONG]
    skin(nest, [([rows[t][i], rows[t][(i + 1) % SIDES], rows[t + 1][(i + 1) % SIDES], rows[t + 1][i]], None) for t in range(len(ALONG) - 1) for i in range(SIDES) if not 13 <= i <= 16], "sofa_teal", soft_to=80, colour=leant_on)  # but for what it lies on
    n0 = len(nest.bm.faces)
    hoop(nest, [v if v.y > .012 else Vector((v.x, .012, v.z)) for v in (bolster(k, 0, 2 * math.pi * i / SIDES, .006) for i in range(SIDES))], .0145, "drape_gold", 4)
    for i in WELTS:
        nest.tube([bolster(k, f_, 2 * math.pi * i / SIDES, -.003) for f_ in ALONG], .0075, "drape_gold", seg=4, caps=False)
    # The half of a cord that is sunk in the stuff is left out.
    nest.bm.normal_update()
    nest.bm.faces.ensure_lookup_table()
    heart = [rim(2 * math.pi * (k + f_) / 10) + Vector((0, .235, 0)) for f_ in ALONG]
    sunk = lambda f_: (lambda c: f_.normal.dot((c - min(heart, key=lambda q: (q - c).length)).normalized()) < -.40)(f_.calc_center_median())
    bmesh.ops.delete(nest.bm, geom=[f_ for f_ in nest.bm.faces[n0:] if sunk(f_)], context="FACES")
COLOURS = ("sofa_red", "drape_gold", "plaid", "velvet_blue", "ochre", "moss_velvet", "sofa_teal")
for i in range(14):
    a = i * 2.39996 + .5
    if i < 9:
        # Leaning on the bolster, looking in.
        q, up = rim(a, -.50), dice.uniform(-50, -36)
        yaw = math.degrees(math.atan2(-q.x, -q.z)) + dice.uniform(-22, 22)
    else:
        q, up = rim(a, 0) * dice.uniform(.18, .62), dice.uniform(-86, -76)
        yaw = dice.uniform(0, 360)
    size = .42 + .055 * (i % 4)
    mat = COLOURS[i % 7]

    def one_more():
        """A cushion with a button in it, and on some a tassel at each corner."""
        spin = (up, yaw, dice.uniform(-12, 12))
        pillow(nest, size, (q.x, 1.2, q.z), spin, mat, thick=.46, n=7, pipe=.0065, pipe_mat="drape_gold" if mat != "drape_gold" else "sofa_red")
        m = place((q.x, 1.2, q.z), spin)
        if i % 3 == 0:
            for s in (-1, 1):
                nest.lathe([(.020, 0), (.017, .008), (0, .012)], tuple(m @ Vector((0, 0, s * (size * .23 - .008)))), "drape_gold" if mat != "drape_gold" else "sofa_red", 10, (up + s * 90, yaw, 0))
        return m, size
    laid(nest, one_more, Vector((q.x, 0, q.z)).normalized() if i < 9 else None, .035, 0 if i < 9 else .85)
# A travelling rug that somebody has thrown over the side.


def thrown(u, v):
    a = 2 * math.pi * (.905 + .060 * (u - .5) * (1 + .10 * math.sin(v * 5)))
    g = math.pi * (-.10 + 1.02 * v) + .05 * math.sin(u * 7)
    c, way = rim(a), (rim(a + .01) - rim(a - .01)).normalized()
    out = Vector((way.z, 0, -way.x))
    fold_ = .010 * math.sin(u * 5.5 * math.pi + v * 2) + .006 * math.sin(u * 13 + v * 9)
    cs, sn = math.cos(g), math.sin(g)
    q = (abs(cs) ** 2.5 + abs(sn) ** 2.5) ** -.4 * 1.03
    y = max(.012 + abs(fold_), .235 + sn * (.262 * q + .030 + fold_))
    return c + out * cs * (.280 * q + .030 + fold_) + Vector((0, y, 0))


nest.sheet(thrown, 17, 12, "plaid", thick=.007, uv_scale=(1.05, 1.25), soft_to=80)
for end in (0, 1):
    fringe_ = [thrown(k / 26, end) for k in range(27)]
    drop = (thrown(.5, end) - thrown(.5, abs(end - .06))).normalized()
    for k in range(27):
        nest.tube([fringe_[k], fringe_[k] + Vector((drop.x * .045 + .004 * math.sin(k * 9), min(0, drop.y) * .045 if fringe_[k].y > .06 else .0, drop.z * .045))], [.0045, .0025], "ochre", seg=3)
for x, z in ((-.9, 7.9), (.35, 7.6), (1.4, 8.1)):
    r.spot("seat", (x, .36, z), (0, 0, 0), name="nest", lie=True)

# Two tiers at the back, so that whoever is on a sofa sees over whoever is on the floor.
dk = r.part("balcony", solid=True)


def tier(path, back_, high):
    """A platform. path is the edge people meet, with the platform on its right; back_ is the rest of the way round."""
    flat(dk, [*path, *back_], high, "pile")
    sweep(dk, path, [(-.022, 0), (-.022, .045), (0, .050), (0, high - .040), (.012, high - .030), (.012, high - .024)], "veneer")
    sweep(dk, path, [(0, high - .026), (.024, high - .024), (.028, high - .018), (.028, high - .004), (.022, high + .003), (-.034, high + .004), (-.034, high - .001)], "brass")


for s, path in ((-1, [(-6.82, 5.9), (-1.75, 5.6), (-2.1, 3.9), (-6.47, 3.3)]), (1, [(6.68, 3.1), (2.0, 3.6), (1.9, 5.3), (7.04, 6.0)])):
    tier(softer(path, .22), [], .36)
    a, b = Vector(path[1]), Vector(path[2])
    d = (b - a).normalized()
    n, mid = Vector((-d.y, d.x)), (a + b) / 2
    tier(softer([tuple(mid - d * .52 - n * .02), tuple(mid - d * .52 + n * .34), tuple(mid + d * .52 + n * .34), tuple(mid + d * .52 - n * .02)], .06), [], .18)
    for t in (.22, .5, .78) if s < 0 else (.25, .55, .80):
        # Small lamps in the face of it, so that nobody misses the edge in the dark.
        p0, p1 = (Vector(path[0]), Vector(path[1])) if s < 0 else (Vector(path[2]), Vector(path[3]))
        e_ = (p1 - p0).normalized()
        q = p0.lerp(p1, t)
        yaw = math.degrees(math.atan2(-e_.y, e_.x))
        dk.lathe([(.036, 0), (.036, .006), (.028, .010), (.024, .004)], (q.x, .19, q.y), "brass_dull", 24, (90, yaw, 0), caps=False)
        dk.lathe([(.026, .004), (.015, .007), (0, .008)], (q.x, .19, q.y), "shell_glass", 20, (90, yaw, 0), caps=False)

def settee(at, yaw, cloth, piping):
    """Three seats, a back in eleven upright rolls, arms rolled over and pleated in front, and a fringe down to the floor."""
    p = r.part("sofa", at, (0, yaw, 0), solid=True, lm=0, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))

    def worn(c):
        """Bald where people sit, lean and put their hands; darker low down, and in where nobody reaches."""
        k = .74 + .10 * noise.noise(Vector((c.x * 2.3 + yaw, c.y * 3, c.z * 2.7)))
        seat = max(math.exp(-((c.x - x) / .20) ** 2) for x in (-.6, 0, .6))
        k += .20 * seat * math.exp(-((c.y - .47) / .07) ** 2) * ease(-.10, .38, c.z)
        k += .20 * ease(.63, .70, c.y) * (abs(c.x) > .92) * ease(-.30, .30, c.z) + .12 * ease(.84, .96, c.y) * (c.z < -.2)
        k *= (.76 + .24 * ease(.17, .36, c.y)) * (1 - .22 * math.exp(-((c.y - .42) / .05) ** 2) * (c.z < .0))
        return k, k, k
    for x in (-.98, .98):
        for z in (-.30, .34):
            p.lathe([(.020, 0), (.026, .008), (.030, .030), (.022, .045), (.034, .075), (.040, .162)], (x, .002, z), "ebonised", 10, caps=False)
    pad(p, (1.88, .21, .79), (0, .262, -.002), cloth, r_=.03, puff=(0, 0, .010), n=2, colour=worn)
    skin(p, [([(-1.08, .166, -.41), (1.08, .166, -.41), (1.08, .166, .39), (-1.08, .166, .39)], None)], "ebonised", smooth=False)
    # The fringe hangs from a cord, all the way round.
    hem = softer([(-1.094, -.440), (-1.094, .408), (1.094, .408), (1.094, -.440)], .05, 3, closed=True)
    run_ = lengths([*hem, hem[0]])
    k = round(run_[-1] / .22) / run_[-1]

    def hang(t, y):
        """The fringe does not hang quite straight: it is thicker here and there, and its end goes in and out a little."""
        s = run_[-1] * (t % 1)
        i = max(0, min(len(hem) - 1, sum(x <= s for x in run_) - 1))
        a, b = Vector(hem[i]), Vector(hem[(i + 1) % len(hem)])
        d = (b - a).normalized()
        c = a + d * (s - run_[i])
        out = (1 - y) * (.007 * math.sin(s * 17 + 2 * math.sin(s * 5)) + .007)
        return Vector((c.x - d.y * out, .020 + .145 * y + (1 - y) * .003 * math.sin(s * 11), c.y + d.x * out))
    many_ = 120
    skin(p, [([hang(i / many_, y0), hang((i + 1) / many_, y0), hang((i + 1) / many_, y1), hang(i / many_, y1)], [(run_[-1] * (i + j) / many_ * k, y) for j, y in ((0, y0), (1, y0), (1, y1), (0, y1))]) for i in range(many_) for y0, y1 in ((0, .8), (.8, 1))], "fringe",
         colour=lambda v: tuple((.62 + .38 * ease(.03, .15, v.y)) * c for c in (.90, .84, .76)))
    hoop(p, [(x, .168, z) for x, z in hem], .010, piping, 6)
    # What closes it in between the cord and the sofa, that is a little smaller than its hem.
    skin(p, [([(x, .1715, z) for x, z in hem][::-1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(hem, hem[1:] + hem[:1])) > 0 else 1], None)], cloth, smooth=False, colour=worn)
    # An arm is one shape from the floor up and over: a neck, and a roll at the top of it. Its face is one piece of stuff, gathered
    # to a button in the middle of the roll, and has its cord all the way round.
    XA, YA, R, FACE = 1.045, .600, .108, .396
    arm = [(1.082, .168), (1.084, .30), (1.087, .42), (1.099, .492)] + [(XA + R * math.cos(math.radians(a)), YA + R * math.sin(math.radians(a))) for a in range(-50, 206, 15)] + [(.936, .500), (.931, .42), (.930, .30), (.930, .168)]
    along_ = lengths(arm)
    for s in (-1, 1):
        rows = [[(s * x, y + (.010 * math.sin(math.pi * (z + .40) / .8) if y > .62 else 0) - (.012 * math.exp(-((z - .12) / .14) ** 2) if y > .66 else 0), z) for x, y in arm] for z in (-.405, -.28, -.10, .08, .24, FACE)]
        skin(p, [([rows[j + 1][i], rows[j][i], rows[j][i + 1], rows[j + 1][i + 1]][::s], [(along_[a], rows[b][0][2]) for a, b in ((i, j + 1), (i, j), (i + 1, j), (i + 1, j + 1))][::s]) for j in range(len(rows) - 1) for i in range(len(arm) - 1)], cloth, soft_to=60, colour=worn)
        skin(p, [([(s * x, y, -.405) for x, y in arm][::-s], None)], cloth, smooth=False, colour=worn)
        edge_ = [*arm, (.960, .168), (.991, .168), (1.021, .168), (1.052, .168)]
        reach_ = (0, .10, .22, .42, .72, 1)

        def gathered_(i, t):
            x, y = edge_[i % len(edge_)]
            far = math.dist((x, y), (XA, YA)) * t
            z = FACE + .026 * (1 - t ** 3) - .020 * math.exp(-(far / .022) ** 2) + (.0065 if i % 2 else -.0065) * math.exp(-(far / .085) ** 1.5) * min(1, far / .012) * (t < 1)
            return s * (XA + (x - XA) * t), YA + (y - YA) * t, z
        skin(p, [([gathered_(i, a), gathered_(i, b), gathered_(i + 1, b), gathered_(i + 1, a)][::s], None) for a, b in zip(reach_, reach_[1:]) for i in range(len(edge_))], cloth, soft_to=75, colour=worn)
        p.lathe([(.017, 0), (.014, .008), (0, .012)], (s * XA, YA, FACE + .004), piping, 12, (90, 0, 0))
        p.tube([(s * x, y, FACE + .002) for x, y in arm], .0068, piping, seg=5)
    n0 = len(p.bm.faces)
    for k, (deep, dx, turn_) in zip((-1, 0, 1), ((.026, .03, .8), (.018, -.02, -.5), (.030, -.04, -1.1))):
        # Down and feathers: full, but for the place where somebody always sits.
        def sat_in(x, y, z, deep=deep, dx=dx, k=k):
            top_ = ease(-.02, .06, y)
            return x, y + top_ * (.006 * math.sin(3 * x + 2 * k) - deep * math.exp(-((x - dx) / .17) ** 2 - ((z + .02) / .20) ** 2)), z + .008 * math.sin(4 * x + k) * (z > 0)
        pad(p, (.610, .155, .67), (k * .614, .416, .088 + .004 * k), cloth, (0, turn_, 0), r_=.045, puff=(.003, .036, .016), n=4, pipe=.0068, pipe_mat=piping, give=sat_in, colour=worn)
    fronts(Matrix(), n0, p, (0, 1, 0), -.55)  # what they lie on nobody sees
    ROLLS, half = 11, .955
    crest = lambda x: .905 + .085 * math.cos(math.pi * x / (2 * half)) ** .8

    def rolls(u, v):
        """The back, from the seat up over the top and a little way down behind."""
        x = -half + 2 * half * u
        full = abs(math.sin(math.pi * ROLLS * u)) ** .55
        top_ = crest(x)
        if v < .62:
            t = v / .62
            y, z, ny, nz = .40 + (top_ - .06 - .40) * t, -.165 - .125 * t, .18, .98
        elif v < .90:
            a = math.pi * (v - .62) / .28
            y, z, ny, nz = top_ - .06 + .058 * math.sin(a), -.353 + .063 * math.cos(a), math.sin(a), math.cos(a)
        else:
            y, z, ny, nz = top_ - .06 - .10 * (v - .90) / .10, -.416, 0, -1
        out = .040 * full * (1 if v < .62 else max(0, 1 - (v - .62) / .30) ** .7)
        return x, y + ny * out, z + nz * out

    def in_the_folds(c):
        """Dust in the furrows between the rolls."""
        k = .66 + .34 * abs(math.sin(math.pi * ROLLS * (c.x + half) / 2 / half)) ** .6
        return tuple(min(1, 1.12 * k * a) for a in worn(c))
    p.sheet(lambda u, v: rolls(1 - u, v), ROLLS * 5, 12, cloth, uv_scale=(2.2, .9), soft_to=75, colour=in_the_folds)
    # Behind: one piece, stretched from the cord under the rolls to the one at the floor.
    cols = [(-.958, -.350), (-.958, -.420), (-.72, -.429), (-.36, -.434), (0, -.436), (.36, -.434), (.72, -.429), (.958, -.420), (.958, -.350)]
    rise_ = lambda x, t: .170 + (crest(max(-.94, min(.94, x))) - .110 - .170) * t
    slack = lambda x, z, t: z - .006 * math.sin(math.pi * t) * (abs(x) < .9)
    skin(p, [([(xb, rise_(xb, a), slack(xb, zb, a)), (xa, rise_(xa, a), slack(xa, za, a)), (xa, rise_(xa, b), slack(xa, za, b)), (xb, rise_(xb, b), slack(xb, zb, b))], None) for (xa, za), (xb, zb) in zip(cols, cols[1:]) for a, b in ((0, .4), (.4, .8), (.8, 1))], cloth, soft_to=30, colour=worn)
    p.tube([(x, rise_(x, 1), z - .002) for x, z in ((x, -.420 - .016 * (1 - (x / .95) ** 2)) for x in (-.95 + 1.9 * i / 14 for i in range(15)))], .0068, piping, seg=5)
    for s in (-1, 1):
        p.tube([(s * .957, rise_(.957, t), -.421) for t in (0, .5, 1)], .0060, piping, seg=5)
        # Closed at the sides, where the rolls end over the arm.
        side_ = [rolls(0 if s < 0 else 1, v) for v in (0, .2, .4, .62, .70, .76, .83, .90, 1)]
        skin(p, [(([*side_, (side_[-1][0], .40, side_[-1][2])])[::s], None)], cloth, smooth=False, colour=worn)
        p.tube(side_[:-1], .0068, piping, seg=5)
    for dx in (-.6, 0, .6):
        r.spot("seat", tuple(place(at, (0, yaw, 0)) @ Vector((dx, .46, .02))), (0, yaw, 0), name="sofa")
    return p


one = settee((-3.9, .36, 4.75), 8, "sofa_red", "drape_gold")
two = settee((4.15, .36, 4.55), -11, "sofa_teal", "drape_gold")
settle(one, lambda: pillow(one, .40, (-.78, 1.3, .02), (-28, 16, 9), "sofa_teal", chop=.08, pipe_mat="drape_gold"), .02)
settle(two, lambda: pillow(two, .42, (.76, 1.3, .02), (-28, -18, -7), "ochre", chop=.08, pipe_mat="sofa_red"), .02)
settle(two, lambda: pillow(two, .36, (.50, 1.3, .10), (-34, 10, 14), "plaid", pipe_mat="drape_gold"), .02)


def over_arm(u, v):
    """The other rug, over the arm of a sofa: up the outside, round the roll and a little way down inside."""
    g = math.pi * (1.30 - 1.42 * v)
    w_ = .23 * (u - .5) * 2 * (1 + .06 * math.sin(v * 6))
    fold_ = .006 * math.sin(u * 4.5 * math.pi + v * 3)
    q = .126 + fold_
    x, y = 1.045 + math.cos(math.pi - g) * q, .600 + math.sin(g) * q
    if g > math.pi:
        x, y = 1.045 + q + .004, .600 - (g - math.pi) * .42
    elif g < 0:
        x, y = 1.045 - q - .004, .600 + g * .3
    return x, y, .02 + w_


one.sheet(lambda u, v: over_arm(u, v), 10, 14, "plaid", thick=.006, uv_scale=(.6, .9), soft_to=80)
for x, z, c, y in ((-4.85, 8.9, "ochre", 40), (4.7, 8.9, "sofa_red", -40), (-3.75, 7.05, "sofa_teal", 30)):
    b = r.part("beanbag", (x, 0, z), solid=True, lm=0, touch=dict(sounds=["cloth_1"], volume=.25))
    beanbag(b, c, 1.0, y, trim="drape_gold")
    r.spot("seat", (x, .35, z), (0, y, 0), name="beanbag", lie=True)

pops = random.Random(31)


def kernel(p, at, size, mat, fine=True, lies=False):
    """Popped corn. It turned itself inside out: four or five white lobes, tan where they fold into each other, and a scrap of the skin
    in the middle of one side. lies: on others, so that nobody sees it from below."""
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=2 if fine else 1, radius=1)
    turn = rotation((pops.uniform(0, 360), pops.uniform(0, 360), pops.uniform(0, 360))).to_3x3()
    lobes = [(turn @ Vector(q).normalized(), pops.uniform(.80, 1.12)) for q in ((1, .1, .2), (-.5, .2, .9), (-.5, -.1, -.85), (.05, 1, -.05), (.55, -.55, .75))[:5 if fine else 4]]
    skin_ = turn @ Vector((.1, -1, -.1)).normalized()
    c, tone = Vector(at), {}
    for v in b.verts:
        d = v.co.normalized()
        # Out to whichever of the round lobes is farthest that way, or to the heart of it where there is none.
        far = max([.50] + [.52 * d.dot(q) + math.sqrt(k_) for q, w in lobes for k_ in (d.dot(q) ** 2 * .2704 - .2704 + (.56 * w) ** 2,) if k_ > 0 and d.dot(q) > 0])
        v.co = d * far * size
        k = max(0, min(1, (far - .58) / .36))
        tone[tuple(c + v.co)] = mix("#8a5420", "#c89048", k) if d.dot(skin_) > .80 else mix("#dfb878", "#ffffff", k)
    if lies:
        b.normal_update()
        bmesh.ops.delete(b, geom=[f_ for f_ in b.faces if f_.normal.y < -.30], context="FACES")
    p._take(b, mat, Matrix.Translation(c), soft_to=180, colour=lambda q: tone.get(tuple(q), min(tone.items(), key=lambda e: (Vector(e[0]) - q).length)[1]))


def bucket(p, corn, at=(0, 0, 0)):
    """A striped tub with some corn in it."""
    lo, hi, tall, n = .045, .062, .130, 16
    q = lambda k, y: (at[0] + math.cos(2 * math.pi * k / n / 2) * (lo + (hi - lo) * y / tall), at[1] + y, at[2] + math.sin(2 * math.pi * k / n / 2) * (lo + (hi - lo) * y / tall))
    for c, mat in enumerate(("stripe", "tub")):
        skin(p, [([q(k, .002), q(k, tall), q(k + 1, tall), q(k + 1, .002)], None) for k in range(2 * n) if (k // 2) % 2 == c], mat)
    p.lathe([(0, .004), (.044, .004), (.045, .002)], at, "tub", 24, caps=False)
    p.lathe([(.0605, .130), (.0438, .008), (0, .008)], at, "tub", 24, caps=False)
    hoop(p, [(at[0] + math.cos(a) * .0615, at[1] + .130, at[2] + math.sin(a) * .0615) for a in (2 * math.pi * k / 28 for k in range(28))], .0022, "tub", 4)
    if corn > .5:
        p.lathe([(.0585, .118), (.045, .134), (.022, .146), (0, .150)], at, "corn_pile", 16, caps=False)
        for i in range(14):
            a, g = i * 2.4, (i / 14) ** .5
            kernel(p, (at[0] + math.cos(a) * .046 * g, at[1] + .137 + .024 * (1 - g * g), at[2] + math.sin(a) * .046 * g), .0158, "corn" if i % 4 else "corn_dark", lies=True)
    elif corn:  # as far down as an arm goes
        p.lathe([(.0480, .036), (.030, .043), (0, .040)], at, "corn_pile", 16, caps=False)
        for i in range(7):
            a, g = i * 2.4, ((i + .3) / 7) ** .5
            kernel(p, (at[0] + math.cos(a) * .037 * g, at[1] + .047, at[2] + math.sin(a) * .037 * g), .0145, "corn" if i % 3 else "corn_dark", lies=True)


def ice_cube(p, at, s, rot, mat="glass_clear"):
    """Ice out of a tray: narrower below, its edges gone, and a dip in the top."""
    q = place(at, rot)
    ring = lambda k, y, c=.30: [tuple(q @ Vector((s / 2 * k * x, y * s, s / 2 * k * z))) for x, z in ((1, -1 + c), (1, 1 - c), (1 - c, 1), (-1 + c, 1), (-1, 1 - c), (-1, -1 + c), (-1 + c, -1), (1 - c, -1))]
    p.loft([ring(.62, -.48), ring(.84, -.40), ring(.98, .36), ring(.82, .48), ring(.45, .42)], mat)


# A little table at the end of each sofa.
for x, z, y in ((-5.62, 4.45, 0), (5.72, 4.95, 0)):
    t = r.part("side_table", (x, .362, z), solid=True, touch=dict(sounds=["wood_1", "tink_1"], volume=.25))
    t.lathe([(.150, 0), (.152, .006), (.146, .014), (.050, .026), (.020, .040)], (0, 0, 0), "brass_dull", 28)
    t.lathe([(.016, .030), (.013, .20), (.020, .24), (.020, .26), (.013, .30), (.014, .47), (.040, .492), (.075, .500)], (0, 0, 0), "brass", 12)
    t.lathe([(.190, .500), (.200, .505), (.200, .518), (.194, .524), (0, .524)], (0, 0, 0), "veneer", 40)
    hoop(t, [(math.cos(a) * .200, .512, math.sin(a) * .200) for a in (2 * math.pi * k / 40 for k in range(40))], .0045, "brass", 6)
    if x < 0:
        bucket(t, 1, (.03, .524, -.04))
    else:
        # Half of something brown, going flat, on a mat out of the bar.
        cola = lambda c: mix("#35130a", "#8a4320", max(0, min(1, (c.y - .575) / .022)))
        t.lathe([(.0312, .5355), (.0322, .545), (.0346, .592), (.0349, .5945), (.0325, .5930), (0, .5930)], (-.04, 0, .03), "soda", 24, colour=cola)
        for at_, s_, tip_ in (((-.050, .5965, .022), .020, (14, 20, 10)), ((-.027, .5955, .036), .019, (-12, 55, 16)), ((-.047, .5950, .045), .017, (20, 80, -8))):
            ice_cube(t, at_, s_, tip_)
        t.lathe([(.030, .5275), (.033, .5330), (.038, .6250), (.0368, .6262), (.0355, .6250), (.0315, .5370), (0, .5355)], (-.04, 0, .03), "glass_clear", 28, caps=False)
        straw_ = [Vector((-.055, .540, .035)).lerp(Vector((-.012, .700, .018)), k / 9) for k in range(10)]
        for k in range(9):  # paper, with a band round it
            t.tube(straw_[k:k + 2], .0029, "stripe" if k % 2 else "tub", seg=8, caps=False)
        t.lathe([(.0500, .5243), (.0512, .5250), (.0512, .5265), (.0500, .5272), (.0470, .5273)], (-.04, 0, .03), "tub", 28, caps=False)
        u0, v0, u1, v1 = .003, .253, .247, .497
        skin(t, [([(-.04 + math.cos(a) * .0470, .5273, .03 + math.sin(a) * .0470) for a in (2 * math.pi * k / 28 for k in range(28))][::-1],
                  [((u0 + u1) / 2 + math.cos(a) * .12, (v0 + v1) / 2 + math.sin(a) * .12) for a in (2 * math.pi * k / 28 for k in range(28))][::-1])], "signs", smooth=False)
        # Somebody has left their lighter, and left it alight. There is a bucket for that, by the stage.
        li = r.part("lighter", (x + .085, .3625 + .524, z - .065), (0, -28, 0), smooth_angle=50,
                    grab=dict(name="Lighter", mass=.06, tags_out=["Fire", "Hot"], tip=[0, .088, 0], radius=.035, sounds=["click"], home_after=90))
        def cased(m, h_, open_):
            """Half of a case, pressed out of sheet: closed at the one end, its corners round, and at the other a rim and an inside."""
            ring = lambda d, y: [m @ Vector((x, y, z)) for x, z in rounded(.0375 - 2 * d, .0125 - 2 * d, .0034 - d * .8, 3)][::-1]
            li.loft([ring(.0016, 0), ring(.0005, .0005), ring(0, .0016), ring(0, h_ - .0004), ring(.0004, h_)] + ([ring(.0011, h_), ring(.0013, .0030)] if open_ else [ring(.0010, h_)]), "steel", soft=False, soft_to=50,
                    colour=lambda c: mix("#ffffff", "#6d655c", .85 if open_ and any(abs(q.x) < .0166 and abs(q.z) < .0049 and q.y > .0015 for q in (m.inverted() @ c,)) else .12 + .3 * noise.noise(c * 160)))
        cased(Matrix(), .0350, False)
        bar(li, (.0345, .0030, .0098), (0, .0362, 0), "steel", bevel=.0008)
        bar(li, (.0200, .0165, .0088), (-.0045, .0455, 0), "steel", bevel=.0030, segments=3)                       # the chimney round the wick
        for k in (-1, 0, 1):
            for up in (.0425, .0480):
                li.cyl(.0013, .0092, (-.0045 + k * .0052, up, -.0046), "ink", seg=6, rot=(90, 0, 0))
        cut = lambda z, k: [(.0105 + math.cos(math.tau * i / 28) * (.0047 - .0005 * (i % 2)) * k, .0470 + math.sin(math.tau * i / 28) * (.0047 - .0005 * (i % 2)) * k, z) for i in range(28)]
        li.loft([cut(.0028, .78), cut(.0024, 1), cut(-.0024, 1), cut(-.0028, .78)], "iron", soft=False)  # the wheel, cut to strike with, and what it is held by
        bar(li, (.0040, .0080, .0070), (.0108, .0405, 0), "steel", bevel=.0008)
        lid_ = place((.0190, .0352, 0), (0, 0, -98))
        cased(lid_ @ place((-.0188, .0193, 0), (180, 0, 0)), .0190, True)
        bar(li, (.0040, .0100, .0060), (.0192, .0350, 0), "steel", bevel=.0010)
        li.cyl(.0016, .0042, (-.0045, .0535, 0), "tub", seg=8, colour="#4a3c30")
        lit = [("#2038a8", .0540), ("#3a50c0", .0565), ("#e07a28", .0605), ("#ffc060", .0650), ("#ffe8b0", .0700), ("#ffd890", .0765), ("#ffb048", .0850), ("#ff8a2c", .0970)]
        def flame(c):
            """Blue where it leaves the wick, whitest a little way up, and orange to its tip."""
            k = next((j for j in range(1, len(lit)) if c.y <= lit[j][1]), len(lit) - 1)
            return mix(lit[k - 1][0], lit[k][0], max(0, min(1, (c.y - lit[k - 1][1]) / (lit[k][1] - lit[k - 1][1]))))
        li.lathe([(.0012, .0535), (.0030, .0548), (.0046, .0575), (.0056, .0612), (.0059, .0650), (.0056, .0692), (.0047, .0745), (.0035, .0800), (.0022, .0858), (.0011, .0912), (0, .0965)], (-.0045, 0, 0), "wick", 16, caps=False, lean=(.0015, .0008), colour=flame)

# -- to keep warm with, and the tray that comes round -----------------------------------------------------------
hamper = r.part("hamper", (3.42, 0, 10.05), (0, 24, 0), solid=True, touch=dict(sounds=["wicker_0", "wicker_1"], volume=.6))
HN = 36
at_y = lambda y: .194 + .040 * (y / .318) ** .85


def willow(q):
    """Where hands and boots have been, it is darker; and so is a basket towards its foot."""
    return (min(1, .62 + q.y * 1.3 + .10 * math.sin(math.atan2(q.z, q.x) * 3 + q.y * 9)),) * 3


def wrapped(rows, inside=False):
    """The weave goes round it a whole number of times, whatever its width is there."""
    round_ = lambda i, rr, y: (math.cos(2 * math.pi * i / HN) * rr, y, math.sin(2 * math.pi * i / HN) * rr)
    run = lengths([(rr, y) for rr, y in rows])
    skin(hamper, [([round_(i, *rows[k]), round_(i, *rows[k + 1]), round_(i + 1, *rows[k + 1]), round_(i + 1, *rows[k])][::-1 if inside else 1], [(i / HN * .24 * 6, run[k]), (i / HN * .24 * 6, run[k + 1]), ((i + 1) / HN * .24 * 6, run[k + 1]), ((i + 1) / HN * .24 * 6, run[k])][::-1 if inside else 1])
                  for k in range(len(rows) - 1) for i in range(HN)], "wicker", colour=(lambda q: tuple(c * .62 for c in willow(q))) if inside else willow, soft_to=80)


wrapped([(at_y(0) - .010, .004), (at_y(.03), .030), (at_y(.12), .120), (at_y(.22), .220), (at_y(.316), .316)])
wrapped([(at_y(.316) - .010, .316), (at_y(.16) - .012, .160), (.186, .034)], True)
hamper.lathe([(.187, .034), (0, .034)], (0, 0, 0), "ebonised", 24, caps=False)


def plait(y, rr, thick, turns, n, strands=2, seg=4):
    """Rods laid round and round each other: the foot, the band and the border of a basket."""
    for s in range(strands):
        ph = 2 * math.pi * s / strands
        ring = [(math.cos(a) * (rr + thick * .62 * math.cos(a * turns + ph)), y + thick * .62 * math.sin(a * turns + ph), math.sin(a) * (rr + thick * .62 * math.cos(a * turns + ph))) for a in (2 * math.pi * i / n for i in range(n))]
        hamper.tube(ring + ring[:1], thick, "wicker", seg=seg, caps=False, _smooth=True, uv_all=(.004, .975), colour=("#e8c496", "#c8a070")[s % 2])


plait(.012, at_y(0) - .002, .0085, 11, 44, seg=3)
plait(.322, at_y(.318) - .004, .0100, 13, 60)
for s in (-1, 1):  # two rods, bent over and wound round each other, with their ends pushed down into the weave
    for ph in (0, math.pi):
        path = [(s * .2235, .215, -.062), (s * .238, .262, -.060), (s * .262, .312, -.048), (s * .272, .336, -.018), (s * .272, .336, .018), (s * .262, .312, .048), (s * .238, .262, .060), (s * .2235, .215, .062)]
        line, _ = through(path, 0, 2)
        hamper.tube([Vector(q) + Vector((math.cos(k * 1.3 + ph), math.sin(k * 1.3 + ph) * .5, math.sin(k * 1.3 + ph))) * .0046 for k, q in enumerate(line)], .0056, "wicker", seg=4, _smooth=True, uv_all=(.004, .975), colour="#e0b888" if ph else "#c09868")


def rolled(at, rot, mat, edge):
    """A blanket, rolled and strapped."""
    p = r.part("blanket", at, rot, smooth_angle=60, grab=dict(name="Blanket", mass=.6, sounds=["cloth_0", "cloth_1"], volume=.4, home_after=240))
    n, long = 26, .46
    around = [(1 + .035 * math.sin(3 * a + 1) + .02 * math.sin(7 * a), a) for a in (2 * math.pi * i / n for i in range(n))]
    ring = lambda y, q: [(math.cos(a) * q * k, y, math.sin(a) * q * k) for k, a in around]
    rows = [ring(-long / 2 + .010, .0665), ring(-long / 2, .0690), ring(-long / 2 + .009, .0765), ring(-.16, .079), ring(-.12, .071), ring(-.08, .079), ring(.08, .079), ring(.12, .071), ring(.16, .079), ring(long / 2 - .009, .0765), ring(long / 2, .0690), ring(long / 2 - .010, .0665)]
    skin(p, [([rows[k][i], rows[k + 1][i], rows[k + 1][(i + 1) % n], rows[k][(i + 1) % n]], [(i / n * .5, rows[k][i][1]), (i / n * .5, rows[k + 1][i][1]), ((i + 1) / n * .5, rows[k + 1][i][1]), ((i + 1) / n * .5, rows[k][i][1])]) for k in range(len(rows) - 1) for i in range(n)], mat, soft_to=70)
    for s in (-1, 1):
        # How it was rolled shows at the ends.
        # Four times folded edge beside folded edge, each a cushion of its own, with the dark between; the middle of it sticks out a little.
        wind, turns = [], 4
        for i in range(turns * 16 + 1):
            a, t = math.tau * i / 16, i / (turns * 16)
            k = around[round(a / math.tau * n) % n][0]
            wind.append([(math.cos(a) * q * k, s * (long / 2 + up + .010 * (1 - t) - .001), math.sin(a) * q * k) for q, up in ((max(.0004, .0660 * t - .0085), -.0100), (max(.0008, .0660 * t + .0008), .0024), (.0660 * t + .0088 * (1 - t), -.0100))])
        skin(p, [([wind[i][j], wind[i][j + 1], wind[i + 1][j + 1], wind[i + 1][j]][::-s], [(.06 * i / 16 + d, .016 * j_) for d, j_ in ((0, j), (0, j + 1), (.06 / 16, j + 1), (.06 / 16, j))][::-s]) for i in range(len(wind) - 1) for j in range(2)], mat, soft_to=120,
             colour=lambda c, s=s: (.34 + .66 * max(0, min(1, (s * c.y - (long / 2 - .008)) / .0085)),) * 3)
        skin(p, [(rows[-1 if s > 0 else 0][::(-1 if s > 0 else 1)], None)], mat, at=(0, 0, 0), smooth=False, colour="#3a3a3a")
        p.lathe([(.0735, -.011), (.0765, -.009), (.0765, .009), (.0735, .011)], (0, s * .12, 0), "leather", 22, caps=False)
        # A buckle: a frame, a tongue across it, and the end of the strap through and out again, with its holes.
        hoop(p, [(.012 * sx, s * .12 + .0155 * sy, .0800) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .0022, "brass_dull", 5)
        p.tube([(-.011, s * .12, .0805), (.013, s * .12, .0825)], .0014, "brass_dull", seg=5)
        lies = lambda a, up: (math.sin(a) * (.0775 + up), math.cos(a) * (.0775 + up))
        tongue = [(-.10, .0005, 1), (.16, .0040, 1), (.40, .0030, 1), (.70, .0045, 1), (.88, .0110, .9), (.95, .0140, .45)]
        p.loft([[(lies(a, up + d)[0], s * .12 + w * .0085 * k, lies(a, up + d)[1]) for w, d in ((-1, 0), (1, 0), (1, .0022), (-1, .0022))] for a, up, k in tongue], "leather")
        for a in (.40, .52, .64):
            x, z = lies(a, .0064)
            p.lathe([(.0016, 0), (0, .0002)], (x, s * .12, z), "ink", 6, (90 - math.degrees(a) * 0, math.degrees(a), 0), caps=False)
    # The last turn of it does not lie quite down, and has a fringe.
    a0, m_ = math.radians(208), 10
    flap = lambda u, v: Vector((math.cos(a0 + .62 * v) * (.0800 + .013 * v ** 2), (u - .5) * (long - .030), math.sin(a0 + .62 * v) * (.0800 + .013 * v ** 2) + .0030 * math.sin(u * 17) * v))
    for lift, flip in ((0, 1), (-.0045, -1)):
        skin(p, [([flap(i / m_, j / 3) * (1 + lift / .08) for i, j in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))][::flip], [(j / 3 * .05 + .02, flap(i / m_, 0).y) for i, j in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))][::flip]) for i in range(m_) for j in range(3)], mat, soft_to=70)
    hem = [flap(i / m_, 1) * .972 for i in range(m_ + 1)]
    p.tube(hem, .0030, edge, seg=5, _smooth=True)
    way = Vector((-math.sin(a0 + .62), 0, math.cos(a0 + .62)))
    for i in range(24):  # they stand on end in the hamper, so it hangs along the roll
        q, s = flap((i + .5) / 24, 1) * .972, math.sin(i * 2.1)
        p.tube([q, q + way * (.0070 + .001 * s) + Vector((0, -.0025, 0)), q + way * (.0150 + .002 * s) + Vector((0, -.0100 - .002 * s, 0))], [.0024, .0030, .0014], edge, seg=3, caps=False)
    return p


rolled((3.36, .285, 10.02), (12, 10, 9), "plaid", "ochre")
rolled((3.47, .285, 10.12), (-9, 80, -7), "sofa_red", "drape_gold")
rolled((3.46, .270, 9.97), (10, 150, 8), "moss_velvet", "ochre")

# An usherette's tray, put down on its stand for a moment.
TRAY = spot_on(0, 1.20, 0, .46)
ty = yaw_of(0) - 8
tm = place(tuple(TRAY.translation), (0, ty, 0))
tray = r.part("tray", tuple(TRAY.translation), (0, ty, 0), solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.4))
for s in (-1, 1):
    for z0, z1 in ((-.19, .19), (.19, -.19)):
        tray.tube([(s * (.215 if z0 < 0 else .190), .006, z0), (s * (.215 if z0 < 0 else .190), .770, z1)], .013, "veneer", 8)
    tray.cyl(.007, .050, (s * .226, .388, 0), "brass_dull", seg=10, rot=(0, 0, s * 90))
for y, z, x in ((.10, -.142, .215), (.10, .142, .190), (.762, .186, .215), (.762, -.186, .190)):
    tray.tube([(-x, y, z), (x, y, z)], .010, "veneer", 8)
bar(tray, (.600, .012, .400), (0, .782, 0), "veneer", bevel=.003)
for x, z, w_, d_ in ((0, .194, .600, .012), (0, -.194, .600, .012), (.294, 0, .012, .376), (-.294, 0, .012, .376)):
    bar(tray, (w_, .085 if z <= 0 or x else .055, d_), (x, .788 + (.0425 if z <= 0 or x else .0275), z), "veneer", bevel=.003)
for s in (-1, 1):
    for z in (-.194, .194):
        bar(tray, (.030, .030, .020), (s * .287, .80, z), "brass_dull", bevel=.004)
    tray.curve([(s * .302, .850, -.10), (s * .335, .80, -.12), (s * .330, .62, -.15), (s * .20, .50, -.215), (0, .46, -.235)][::s], [.010, .009, .009, .009, .009], "leather", seg=6, steps=5)
# The lamp on it, that she reads the change by. It shines down.
tray.curve([(-.20, .87, -.194), (-.20, .96, -.190), (-.14, 1.01, -.16), (-.08, 1.00, -.12)], .006, "brass_dull", seg=6, steps=4)
tray.lathe([(.010, .040), (.018, .036), (.034, .006), (.036, 0)][::-1], (-.08, .965, -.12), "brass_dull", 16)
tray.lathe([(0, .004), (.020, .008), (.026, .012)], (-.08, .965, -.12), "shell_glass", 12, caps=False)
r.light(tuple(tm @ Vector((-.08, .93, -.11))), "#ffc27a", .16, 1.1, bulb=.03)


def cell_of(i):
    """One of the sixteen small pictures, as a box on the sheet."""
    return i % 4 / 4 + .003, 1 - (i // 4 + 1) / 4 + .003, i % 4 / 4 + .247, 1 - i // 4 / 4 - .003


def paddle(p, tip, way, up=(0, 1, 0), long=.074):
    """The flat spoon that comes with it: birch, cut like a figure of eight pulled long, with its edges rubbed round."""
    tip, z = Vector(tip), Vector(way).normalized()
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    line = [(0, .0020), (.018, .0046), (.06, .0066), (.13, .0077), (.23, .0076), (.35, .0055), (.48, .0041), (.64, .0043), (.80, .0056), (.92, .0061), (.975, .0048), (1, .0022)]
    ring = lambda t, w: [tuple(tip + z * long * t + x * w * a + y * (b + .0016 * math.sin(t * 5))) for a, b in ((-.8, -.0008), (.8, -.0008), (1, 0), (.8, .0008), (-.8, .0008), (-1, 0))]
    p.loft([ring(t, w) for t, w in line], "tub", soft=False, colour=lambda c: mix("#e6bd8c", "#d0a070", .5 + .5 * math.sin((c - tip).dot(x) * 2600 + (c - tip).dot(z) * 40)))


FLAVOUR = {1: ("#ffd2ce", "#e88a84"), 2: ("#dcf2cc", "#98c084"), 3: ("#fff6de", "#dcb87c")}


def tub_of(p, i, lid, left=1):
    """A tub of ice, with its lid on, or with a flat wooden spoon in it. A card cup with a rolled lip, and a band of what is in it."""
    u0, v0, u1, v1 = cell_of(i)
    b0, w0, b1, w1 = cell_of(11 + i)
    n, lo, hi, tall = 24, .0265, .0340, .048
    wide_at = lambda y: lo + (hi - lo) * y / tall
    on = lambda k, rr, y: (math.cos(2 * math.pi * k / n) * rr, y, math.sin(2 * math.pi * k / n) * rr)
    # The picture goes round it three times.
    skin(p, [([on(k, wide_at(0), 0), on(k, wide_at(tall), tall), on(k + 1, wide_at(tall), tall), on(k + 1, wide_at(0), 0)],
              [(b0 + (b1 - b0) * (k * 3 % n) / n, w0), (b0 + (b1 - b0) * (k * 3 % n) / n, w1), (b0 + (b1 - b0) * (k * 3 % n + 3) / n, w1), (b0 + (b1 - b0) * (k * 3 % n + 3) / n, w0)]) for k in range(n)], "signs")
    p.lathe([(0, .0030), (lo - .0016, .0030), (lo - .0010, .0002), (lo, 0)], (0, 0, 0), "tub", n, caps=False, colour=lambda c: "#ffffff" if c.y < .001 else "#cfc6b4")
    if lid:
        # A lid with a skirt that goes down over the lip, a sunk top with the picture on, and an ear to pull.
        # Its skirt is the same paper, pressed down over the rim: a pleat to every third of an inch, deepest at its hem, and gone at the top.
        m_ = 2 * n
        fold = lambda k, rr, y, d: (math.cos(math.tau * k / m_) * (rr - d * (k % 2)), y, math.sin(math.tau * k / m_) * (rr - d * (k % 2)))
        pleats = [[fold(k, *q) for k in range(m_)] for q in ((hi + .0006, tall - .0082, .0002), (hi + .0036, tall - .0082, .0018), (hi + .0033, tall + .0018, .0008))]
        skin(p, [([a[k], b_[k], b_[(k + 1) % m_], a[(k + 1) % m_]], None) for a, b_ in zip(pleats, pleats[1:]) for k in range(m_)], "tub", smooth=False, colour=lambda c: mix("#ffffff", "#b9ad98", max(0, min(1, (hi + .0030 + (c.y - tall) * .03 - math.hypot(c.x, c.z)) / .0014))))
        p.lathe([(hi + .0029, tall + .0018), (hi + .0026, tall + .0034), (hi + .0012, tall + .0040), (hi - .0006, tall + .0016)], (0, 0, 0), "tub", n, caps=False)
        circle = [on(k, 1, 0) for k in range(n)]
        skin(p, [([(x * (hi - .0006), tall + .0016, z * (hi - .0006)) for x, _, z in circle][::-1], [((u0 + u1) / 2 - x * (u1 - u0) / 2 * .98, (v0 + v1) / 2 + z * (v1 - v0) / 2 * .98) for x, _, z in circle][::-1])], "signs", smooth=False)
        ear = [(math.cos(a) * .0078, max(0, math.sin(a)) * .0100) for a in (math.pi * k / 8 for k in range(9))]                                           # folded up at the rim, to pull it by
        for d, way in ((0, -1), (.0007, 1)):
            skin(p, [([(x, tall + .0034 + z * .55 + d, hi + .0012 + z) for x, z in ear][::-way], None)], "tub", smooth=False, colour="#ffffff" if d else "#d8cfbc")
        paddle(p, (-.026, tall + .0030, -.022), (.70, .015, .62))
        return
    p.lathe([(hi, tall - .0030), (hi + .0022, tall - .0014), (hi + .0018, tall + .0014), (hi - .0006, tall + .0016), (hi - .0014, tall - .0004)], (0, 0, 0), "tub", n, caps=False)
    y = tall * (.86 if left > .6 else .40)
    q = wide_at(y) - .0014
    pale, deep = FLAVOUR[i]
    p.lathe([(hi - .0014, tall - .0004), ((hi - .0014 + q) / 2, (tall + y) / 2), (q, y - .001)], (0, 0, 0), "ice_cream", n, caps=False, colour=lambda c: mix(pale, "#f1e8d6", max(0, min(1, (c.y - y - .003 - .004 * math.sin(math.atan2(c.z, c.x) * 3 + i)) / .010))))

    def lies(x, z):
        """Scraped from one side to the other: a trough, the curl in front of it, and ripples; melted where it meets the card."""
        far = min(1, math.hypot(x, z) / q)
        if left > .6:
            trough = -.0100 * math.exp(-((z - .004) / .0085) ** 2) * (1 - max(0, (x - .004) / .020) ** 2 if x > .004 else 1)
            curl = .0075 * math.exp(-((x - .017) / .0050) ** 2 - ((z - .004) / .0100) ** 2)
            return y + (.0035 + trough + curl + .0011 * math.sin(x * 620 + z * 90)) * (1 - far ** 6) - .0005
        lump = .0125 * math.exp(-((x + .008) / .0095) ** 2 - ((z + .005) / .0085) ** 2) * (1 + .22 * math.sin(x * 700 + z * 300))
        return y + lump * (1 - far ** 4) - .0010

    def tone(c):
        h_ = (c.y - y) / .010
        return mix(deep, pale, max(0, min(1, .72 + .42 * h_ + (.10 * math.sin(c.x * 620 + c.z * 90) if left > .6 else 0))))
    rings = (0, .30, .55, .80, 1)
    p.sheet(lambda a, d: (lambda x, z: (x, lies(x, z), z))(math.cos(-2 * math.pi * a) * q * rings[round(d * 4)], math.sin(-2 * math.pi * a) * q * rings[round(d * 4)]), n, 4, "ice_cream", colour=tone)
    if left > .6:
        paddle(p, (-.020, y - .0050, .004), (.050, tall + .0050 - y + .0050, .004))
    else:
        paddle(p, (-.017, y - .0020, .006), (.048, tall + .0045 - y, -.004))


r.mat("ice_cream", "#f2dfb8", gloss=.30, wrap=.5)
TY = .7885
for k, (x, z, i) in enumerate(((.225, .120, 1), (.140, .125, 2), (.225, .030, 3), (.135, .035, 1))):
    at_ = tuple(tm @ Vector((x, TY, z)))
    n = "" if k == 0 else f"_{k + 1}"
    tub_of(r.part("ice", at_, (0, ty + k * 70, 0), edible=dict(stages=[f"ice_open{n}", f"ice_low{n}"], returns=20, cold=True, name="Ice cream"), smooth_angle=60), i, True)
    tub_of(r.part("ice_open", at_, (0, ty + k * 70, 0), loose=True), i, False, 1)
    tub_of(r.part("ice_low", at_, (0, ty + k * 70, 0), loose=True), i, False, .4)


def bottle_of(p, i, full):
    """A small bottle of something that fizzes, with a straw in it."""
    n = 20
    shape = [(.0272, .0085), (.0265, .040), (.0275, .095), (.0245, .117), (.0140, .1500), (.0122, .1690), (.0138, .1720), (.0138, .1755), (.0122, .1775), (.0122, .1850)]
    drink, top = {4: "orangeade", 5: "lemonade", 6: "cherryade"}[i], .139 if full > .5 else .040 if full else .0085
    # Up to where it stands, and a little higher where it touches the glass.
    side_ = [(0, .0062), (.0205, .0066), (.0242, .0110), (.0243, .040), (.0252, .095), (.0222, .117), (.0150, .139)]
    k = next(j for j in range(1, 7) if side_[j][1] >= top)
    (r0, y0), (r1, y1) = side_[k - 1], side_[k]
    r2 = r0 + (r1 - r0) * (top - y0) / (y1 - y0)
    p.lathe(side_[:k] + [(r2, top), (r2 - .0004, top + .0012), (r2 - .0030, top), (0, top)], (0, 0, 0), drink, n, caps=False)
    if full:  # it fizzes: a ring of small bubbles where it meets the glass
        for k in range(6):
            a = k * 2.4
            p.lathe([(.0012, 0), (0, .0008)], (math.cos(a) * (r2 - .0018), top + .0002, math.sin(a) * (r2 - .0018)), "crack", 5, caps=False)
    p.lathe(shape, (0, 0, 0), "glass_clear", n, caps=False)
    p.lathe([(0, .0030), (.0170, .0026), (.0205, 0), (.0262, .0030), (.0272, .0085)], (0, 0, 0), "crack", n, caps=False)  # its foot is the thickest of it
    # A crown cork, put back on when the straw had gone through: pressed over the lip in fifteen flutes.
    m_ = 30
    flute = lambda q, y, d: [(math.cos(math.tau * k / m_) * (q - d * (k % 2)), y, math.sin(math.tau * k / m_) * (q - d * (k % 2))) for k in range(m_)]
    p.loft([flute(.0158, .1812, .0016), flute(.0142, .1868, .0004), [(x * .84, .1886, z * .84) for x, _, z in flute(.0140, 0, 0)]], "brass", soft=False, soft_to=50)
    p.lathe([(.0110, .1884), (0, .1891)], (0, 0, 0), "stripe", 18, caps=False, colour="#ffffff" if i == 6 else "#f0c0a0")
    u0, v0, u1, v1 = cell_of(i)
    r_ = .0289
    skin(p, [([(math.cos(a) * r_, .046, math.sin(a) * r_), (math.cos(a) * r_, .088, math.sin(a) * r_), (math.cos(b) * r_, .088, math.sin(b) * r_), (math.cos(b) * r_, .046, math.sin(b) * r_)], [(u0 + (u1 - u0) * (k % 10) / 10, v1 - (v1 - v0) * .76), (u0 + (u1 - u0) * (k % 10) / 10, v1 - (v1 - v0) * .22), (u0 + (u1 - u0) * (k % 10 + 1) / 10, v1 - (v1 - v0) * .22), (u0 + (u1 - u0) * (k % 10 + 1) / 10, v1 - (v1 - v0) * .76)])
             for k, a, b in ((k, 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n) for k in range(n))], "signs")
    p.tube([(-.010, .012, .004), (.0030, .1880, -.0010), (.0050, .2060, -.0018), (.0072, .2110, -.0026), (.018, .2240, -.0066)], .0024, "stripe", seg=7, _smooth=True)


for k, (x, z, i) in enumerate(((-.235, .125, 4), (-.165, .130, 5), (-.232, .050, 6))):
    at_ = tuple(tm @ Vector((x, TY, z)))
    n = "" if k == 0 else f"_{k + 1}"
    bottle_of(r.part("pop", at_, (0, ty + k * 50, 0), loose=True, edible=dict(stages=[f"pop_low{n}", f"pop_gone{n}"], returns=25, drink=True, cold=True, name="Fizzy drink"), smooth_angle=60), i, 1)
    bottle_of(r.part("pop_low", at_, (0, ty + k * 50, 0), loose=True, smooth_angle=60), i, .4)
    bottle_of(r.part("pop_gone", at_, (0, ty + k * 50, 0), loose=True, smooth_angle=60), i, 0)
# Bars of chocolate, leaning in a row, and a roll of tickets.
for k in range(5):
    at_ = Vector((-.032 + .003 * (k % 2), TY + .037, .150 - .018 * k))
    # Card round it, and gold paper folded in at both ends. Somebody has been at the one in front: eight squares, less one.
    lean_ = place(tuple(at_), (-16, 0, 0))
    open_ = k == 0
    x0 = -.030 if open_ else -.066
    skin(tray, [([(x0, y0, z0), (.066, y0, z0), (.066, y1, z1), (x0, y1, z1)], None) for y0, z0, y1, z1 in ((.0335, .0045, .0350, .0025), (.0350, .0025, .0350, -.0025), (.0350, -.0025, .0335, -.0045), (.0335, -.0045, -.0335, -.0045), (-.0335, -.0045, -.0350, -.0025), (-.0350, -.0025, -.0350, .0025), (-.0350, .0025, -.0335, .0045))],
         "signs", tuple(at_), (-16, 0, 0), smooth=False, uv_all=(.30 * .5, .30 * .5))
    skin(tray, [([(x0, -.0335, .0045), (.066, -.0335, .0045), (.066, .0335, .0045), (x0, .0335, .0045)], [(.253 + (.244 * (x0 + .066) / .132), .30), (.497, .30), (.497, .45), (.253 + (.244 * (x0 + .066) / .132), .45)])], "signs", tuple(at_), (-16, 0, 0), smooth=False)
    for s in (1,) if open_ else (-1, 1):
        tray.loft([[tuple(lean_ @ Vector((s * x, y * w, z * h_))) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, w, h_ in ((.0655, .0345, .0043), (.0715, .0325, .0032), (.0750, .0300, .0010))], "drape_gold", soft=False)
    if open_:
        tray.loft([[tuple(lean_ @ Vector((x + .004 * math.sin(y * 260), y, z))) for y, z in ((-.0345, -.0040), (.0345, -.0040), (.0345, .0040), (0, .0041), (-.0345, .0040))] for x in (-.0270, -.0400)], "drape_gold", soft=False)
        for a in range(2):
            for b in range(4):
                if (a, b) != (1, 3):
                    q = lambda x, y, z: tuple(lean_ @ Vector((-.0475 - .0165 * a + x, -.0252 + .0168 * b + y, z)))
                    tray.loft([[q(sx * w, sy * w, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((.0083, -.0034), (.0083, .0012), (.0062, .0034))], "soda", soft=False, colour="#4a2414")
tray.lathe([(.034, 0), (.034, .018)], (.040, TY, -.110), "signs", 24, caps=False, uv_all=(.80, .62))
for k in range(4):  # the turns of it, and the card tube it is on
    tray.lathe([(.034 - .0054 * k, .018 - .0004 * (k % 2)), (.0286 - .0054 * k, .018 - .0004 * (k % 2) - .0003)], (.040, TY, -.110), "signs", 24, caps=False, uv_all=(.80, .62), colour="#ffffff" if k % 2 else "#c8b0a0")
tray.lathe([(.0124, .0185), (.0108, .0185), (.0108, .0036), (0, .0036)], (.040, TY, -.110), "tub", 16, caps=False, colour="#b8a888")
tray.sheet(lambda u, v: (.070 + .001 + .15 * u, TY + .0036 + .010 * math.sin(math.pi * u) * u + .006 * (1 - u) ** 2, -.119 + .018 * v), 10, 1, "signs", thick=.0006, uv_scale=(.94, .24), uv_at=(.755, .505))

# -- popcorn: the cart does not stop ---------------------------------------------------------------------------
CART = ((-2.55, 0, 2.05), (0, 62, 0))
ct = place(*CART)
c = r.part("cart", *CART, solid=True, touch=dict(sounds=["metal_1", "metal_3"], volume=.35))
BW, BD, B0, B1 = .92, .56, .325, .872
def handled(c):
    """Paint that has been out in the rain and in and out of doors: dull at the foot, and under the counter."""
    k = (.72 + .28 * ease(.34, .62, c.y)) * (1 - .20 * ease(.80, .87, c.y) * (c.y < .9)) * (1 + .08 * noise.noise(c * 3.1))
    return k, k * .985, k * .96


SIDES_ = (((-BW / 2, -BD / 2), (BW / 2, -BD / 2), 9), ((BW / 2, -BD / 2), (BW / 2, BD / 2), 5), ((BW / 2, BD / 2), (-BW / 2, BD / 2), 9), ((-BW / 2, BD / 2), (-BW / 2, -BD / 2), 5))
for faces_ in (0, 1):
    # Boards, red and cream by turns, all the way round, each with its edges taken off.
    some = []
    for a, b, n in SIDES_:
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        in_ = Vector((-d.y, d.x)) * .0035
        for k in range(n):
            if k % 2 != faces_:
                continue
            p, q, g_, o = a.lerp(b, k / n), a.lerp(b, (k + 1) / n), d * .0045, dice.uniform(0, 9)
            line_ = [p + in_, p + g_, q - g_, q + in_]
            for i in range(3):
                u, v = line_[i], line_[i + 1]
                some.append(([(u.x, B0, u.y), (u.x, B1, u.y), (v.x, B1, v.y), (v.x, B0, v.y)], [((u - p).dot(d) + o, B0), ((u - p).dot(d) + o, B1), ((v - p).dot(d) + o, B1), ((v - p).dot(d) + o, B0)]))
    skin(c, some, "cart_cream" if faces_ else "cart_red", smooth=False, colour=handled)
bar(c, (BW - .012, .012, BD - .012), (0, B0 + .008, 0), "veneer", bevel=0)
# A rail along the foot of it, and two small doors behind, where the corn and the oil are kept.
sweep(c, rounded(BW + .002, BD + .002, .008, 1), [(.004, B0 + .0195), (-.011, B0 + .0195), (-.012, B0 + .056), (-.006, B0 + .064), (.004, B0 + .066)][::-1], "cart_red", closed=True, colour=handled)
for x in (-.205, .205):
    sweep(c, [(.180, .180), (-.180, .180), (-.180, -.180), (.180, -.180)], [(0, 0), (0, .006), (-.004, .010), (-.020, .010), (-.024, .005), (-.024, 0)], "cart_red", closed=True, wall=True, at=(x, .632, -BD / 2), rot=(0, 180, 0), colour=handled)
    c.lathe([(.013, 0), (.007, .004), (.006, .012), (.013, .018), (.012, .026), (0, .029)], (x - math.copysign(.150, x), .640, -BD / 2 + .001), "brass", 12, (-90, 0, 0))
for x in (-1, 1):
    for z in (-1, 1):
        c.cyl(.013, B1 - B0 + .006, (x * BW / 2, B0 - .004, z * BD / 2), "brass", seg=12)
for y in (B0 + .006, B1 - .016):
    sweep(c, rounded(BW + .01, BD + .01, .012, 2), [(0, y - .010), (-.008, y - .008), (-.008, y + .008), (0, y + .010)][::-1], "brass", closed=True)
bar(c, (.98, .024, .62), (0, .884, 0), "steel", bevel=.006, segments=2)
# Two wheels it leans on, two legs it stands on, and a handle to walk it by.
c.cyl(.011, .74, (.22, .27, -.37), "steel", seg=12, rot=(90, 0, 0))
for z in (-.19, .19):
    bar(c, (.07, .075, .045), (.22, .290, z), "ink", bevel=.006)
for s in (-1, 1):
    z = s * .335
    hoop(c, [(.22 + math.cos(a) * .254, .27 + math.sin(a) * .254, z) for a in (2 * math.pi * k / 36 for k in range(36))], .016, "ink", 8)
    hoop(c, [(.22 + math.cos(a) * .236, .27 + math.sin(a) * .236, z) for a in (2 * math.pi * k / 36 for k in range(36))], .010, "brass", 4)
    for k in range(10):
        a = 2 * math.pi * k / 10 + .1
        c.tube([(.22 + math.cos(a) * .022, .27 + math.sin(a) * .022, z), (.22 + math.cos(a) * .232, .27 + math.sin(a) * .232, z)], [.007, .005], "brass", seg=6, caps=False)
    c.lathe([(.030, -.022), (.034, -.014), (.034, .014), (.030, .022), (.016, .026), (.016, .036), (0, .040)] if s > 0 else [(.012, -.022), (.030, -.022), (.034, -.014), (.034, .014), (.030, .022), (.012, .022)], (.22, .27, z), "brass", 20, (90 , 0, 0))
    if s < 0:
        c.lathe([(.016, .022), (.016, .036), (0, .040)], (.22, .27, z), "brass", 20, (-90, 0, 0))
    c.tube([(-.38, .34, s * .22), (-.405, .012, s * .235)], [.016, .012], "brass", seg=10)
    c.lathe([(.020, 0), (.022, .006), (.018, .022), (.012, .026)], (-.406, 0, s * .235), "ink", 14)
    c.curve([(-.45, .78, s * .20), (-.52, .79, s * .20), (-.64, .84, s * .20), (-.74, .90, s * .20)], .011, "brass", seg=8, steps=4)
    c.lathe([(.024, 0), (.022, .006), (.012, .010)], (-BW / 2, .78, s * .20), "brass", 18, (0, 0, 90))
c.tube([(-.74, .90, -.20), (-.74, .90, .20)], .010, "brass", seg=8)
c.lathe([(.012, -.15), (.017, -.145), (.019, 0), (.017, .145), (.012, .15)], (-.74, .90, 0), "veneer", 16, (90, 0, 0))
for s in (-1, 1):
    c.ball(.014, (-.74, .90, s * .203), "brass", seg=12)
# The case: four posts, a rail, a roof like a tent.
for x in (-1, 1):
    for z in (-1, 1):
        c.tube([(x * .42, .890, z * .25), (x * .42, 1.660, z * .25)], .013, "brass", seg=12)
        c.lathe([(.022, 0), (.020, .008), (.013, .012)], (x * .42, .895, z * .25), "brass", 16)
for y in (.905, 1.610):
    for s in (-1, 1):
        bar(c, (.83, .018, .014), (0, y, s * .25), "brass", bevel=.003)
        bar(c, (.014, .018, .49), (s * .42, y, 0), "brass", bevel=.003)
EX, EZ, RX, RZ, Y0, Y1 = .55, .37, .20, .07, 1.655, 1.900
bar(c, (2 * EX - .02, .022, 2 * EZ - .02), (0, Y0 - .004, 0), "tub", bevel=.004)
for tone in (0, 1):
    roof, flaps = [], []
    for ax, az, bx, bz, n in ((-1, -1, 1, -1, 11), (1, -1, 1, 1, 7), (1, 1, -1, 1, 11), (-1, 1, -1, -1, 7)):
        for k in range(n):
            if k % 2 != tone:
                continue
            L = lambda t, X, Z, y: Vector(((ax + (bx - ax) * t) * X, y, (az + (bz - az) * t) * Z))
            t0, t1 = k / n, (k + 1) / n
            # It is a tent: steep at the top, and it flattens out towards its edge.
            line_ = [[L(t, EX + (RX - EX) * w_, EZ + (RZ - EZ) * w_, Y0 + (Y1 - Y0) * w_ ** 1.42) for t in (t0, t1)] for w_ in (0, .14, .30, .50, .74, 1)]
            roof += [([p_[0], q_[0], q_[1], p_[1]], None) for p_, q_ in zip(line_, line_[1:])]
            half = lambda out: [L(t0, EX + out, EZ + out, Y0)] + [L(t1 + (t0 - t1) * (.5 - .5 * math.cos(math.pi * i / 8)), EX + out, EZ + out, Y0 - .055 * math.sin(math.pi * i / 8) ** .7) for i in range(7, 0, -1)] + [L(t1, EX + out, EZ + out, Y0)]
            flaps += [(half(.004)[::-1], None), (half(-.001), None)]
    for some in (roof, flaps):
        # Smoke from the kettle at the top of it, and rain along the edge.
        skin(c, some, "tub" if tone else "stripe", soft_to=50, colour=lambda v: ((.62 + .38 * ease(Y0 - .05, Y0 + .05, v.y)) * (1 - .30 * ease(Y0 + .10, Y1, v.y)) * (1 + .10 * noise.noise(v * 4)),) * 3)
for x in (-1, 1):
    for z in (-1, 1):
        # A cord along each of its corners.
        c.tube([(x * (EX + (RX - EX) * w_), Y0 + (Y1 - Y0) * w_ ** 1.42 + .002, z * (EZ + (RZ - EZ) * w_)) for w_ in (0, .14, .30, .50, .74, 1)], .0065, "brass", seg=6, caps=False)
sweep(c, rounded(2 * EX + .008, 2 * EZ + .008, .004, 1), [(0, Y0 - .010), (-.010, Y0 - .006), (-.010, Y0 + .006), (0, Y0 + .010)][::-1], "brass", closed=True)
bar(c, (2 * RX + .03, .020, 2 * RZ + .03), (0, Y1 + .004, 0), "brass", bevel=.006)
c.lathe([(.030, 0), (.022, .012), (.012, .022), (.012, .040), (.034, .062), (.040, .085), (.030, .108), (.010, .122), (0, .150)], (0, Y1 + .012, 0), "brass", 24)
for x in (-.28, .28):
    c.lathe([(.018, .10), (.018, .072), (.014, .064)][::-1], (x, Y0 - .115, 0), "brass_dull", 16)
    c.lathe([(0, 0), (.016, .008), (.025, .026), (.022, .046), (.013, .066)], (x, Y0 - .115, 0), "bulb_warm", 20, caps=False)
# The kettle, hung from the roof, tipped a little, with its lid up.
km = place((-.08, 1.40, 0), (0, 0, -14))
kp = tuple(km.translation)
c.lathe([(0, -.115), (.040, -.1138), (.072, -.104), (.098, -.084), (.114, -.054), (.121, -.012), (.118, .045), (.122, .052), (.122, .060), (.114, .060), (.112, .045), (.114, -.008), (.10, -.062), (.05, -.10), (0, -.103)], kp, "steel", 24, (0, 0, -14))
for s in (-1, 1):
    c.tube([(-.08, 1.40, s * .118), (-.08, 1.40, s * .150), (-.08, 1.654, s * .150)], .006, "steel", seg=8)
c.lathe([(.118, .0), (.090, .018), (.020, .030), (.012, .036), (.014, .048), (0, .054)], tuple(km @ Vector((-.114, .066, 0))), "steel", 24, (0, 0, 76))
c.lathe([(.112, .001), (.088, .014), (0, .026)][::-1], tuple(km @ Vector((-.114, .066, 0))), "steel", 24, (0, 0, 76), caps=False)
c.curve([(-.10, 1.52, .150), (-.20, 1.56, .19), (-.30, 1.62, .20), (-.32, 1.655, .20)], .004, "ink", seg=6, steps=4)
hoop(c, [tuple(km @ Vector((math.cos(a) * .124, .030, math.sin(a) * .124))) for a in (2 * math.pi * k / 24 for k in range(24))], .0045, "brass", 4)
# What it is tipped by, and what stirs it.
c.curve([(-.08, 1.40, .150), (-.08, 1.40, .176), (-.04, 1.375, .186), (.045, 1.335, .188)], .0052, "steel", seg=6, steps=3)
c.lathe([(.008, 0), (.011, .010), (.0105, .055), (.007, .066)], (.040, 1.337, .188), "veneer", 12, (0, 0, -115))
c.tube([(-.08, 1.650, 0), (-.08, 1.345, 0)], .0055, "steel", seg=6)
bar(c, (.10, .040, .060), (-.08, 1.625, 0), "ink", bevel=.006)


def heap(u, v):
    a = 2 * math.pi * u
    x, z = math.cos(a) * .395 * v, math.sin(a) * .228 * v
    if v > .5:
        # It fills the corners of the case.
        k = 1 + (min(.395 / max(1e-6, abs(math.cos(a)) * .395), .228 / max(1e-6, abs(math.sin(a)) * .228)) - 1) * (v - .5) * 1.5
        x, z = x * k, z * k
    return Vector((x, .893 + .25 * (1 - v ** 1.7) + .017 * math.sin(x * 83 + z * 31) * math.sin(z * 97 - x * 17) * min(1, 4 - 4 * v), z))


corn = r.part("cart_corn", *CART, smooth_angle=50)
LOOSE = 92
for i in range(LOOSE):  # as large as those in the boxes; and the heap under them is a picture of the same
    a, g = i * 2.39996, ((i + .5) / LOOSE) ** .5
    q = heap(a / 2 / math.pi, g * .97)
    kernel(corn, (q.x, q.y + .006, q.z), dice.uniform(.0150, .0185), "corn" if i % 7 else "corn_dark", lies=True)
corn.sheet(lambda u, v: heap(1 - u, v), 34, 7, "corn_pile")
g = r.part("cart_glass", *CART, loose=True, shatter=dict(of="glass", cracked="cart_glass_cracked", broken="cart_glass_broken", mends=600, count=60))
g_ = r.part("cart_glass_cracked", *CART, loose=True)
go = r.part("cart_glass_broken", *CART, loose=True)
for x, z, wide, y, hit in ((0, .25, .814, 180, (-.13, .09)), (0, -.25, .814, 0, None), (.42, 0, .474, -90, None), (-.42, 0, .474, 90, (.06, -.05))):
    g.box((wide, .69, .005), (x, 1.2575, z), "glass_clear", (0, y, 0), bevel=0)
    pane_ = place((x, 1.2575, z), (0, y, 0))
    on_ = lambda a, b, c, m=pane_: tuple(m @ Vector((a, b, c)))
    edge_ = [(-wide / 2, -.345), (wide / 2, -.345), (wide / 2, .345), (-wide / 2, .345)]
    if hit:
        cracked(g_, edge_, hit, on_, rays=8)
    else:
        g_.box((wide, .69, .005), (x, 1.2575, z), "glass_clear", (0, y, 0), bevel=0)
    jagged(go, edge_, on_, step=.17, deep=.17)
strewn(go, [(fate.uniform(-.42, .42), .8965, fate.choice((-1, 1)) * fate.uniform(.272, .285)) for _ in range(6)], .020)
strewn(go, [(fate.uniform(-.55, .5), 0, .56 + abs(fate.gauss(0, .16))) for _ in range(9)], .048)
strewn(go, [(-.56 - abs(fate.gauss(0, .1)), 0, fate.uniform(-.3, .3)) for _ in range(5)], .036)
r.spot("bits", tuple(ct @ Vector((0, 1.30, 0))), of="snow", size=[.5, .5, .25], rate=.10)
r.spot("sender", tuple(ct @ Vector((0, 1.1, 0))), tags=["Hot"], radius=.25)
r.light(tuple(ct @ Vector((0, 1.5, 0))), "#ffc774", 1.5, 3.6, bulb=.08)
sh_ = r.part("shelf", *CART, solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
bar(sh_, (.86, .016, .170), (0, .872, .395), "steel", bevel=.004)
for x in (-.36, .36):
    bar(sh_, (.018, .010, .165), (x, .859, .392), "brass", bevel=.002)
    sh_.curve([(x, .70, .286), (x, .755, .330), (x, .82, .42), (x, .856, .455)], .006, "brass", seg=8, steps=4)
    bar(sh_, (.022, .18, .008), (x, .77, .287), "brass", bevel=.002)
hoop(sh_, [(x, .900, z) for x, z in rounded(.84, .155, .02, 3, 0, .397)], .004, "brass", 6)
for x in (-.41, -.14, .14, .41):
    sh_.cyl(.0035, .024, (x, .878, .4745), "brass", seg=8)
for i in range(4):
    x, y, z = ct @ Vector((-.30 + .2 * i, .8802, .397))
    n = "" if i == 0 else f"_{i + 1}"
    bucket(r.part("popcorn", (x, y, z), (0, i * 33, 0), edible=dict(stages=[f"popcorn_low{n}"], returns=15, name="Popcorn", crumbcolour="#f4e3b0"), smooth_angle=60), 1)
    bucket(r.part("popcorn_low", (x, y, z), (0, i * 33, 0), loose=True), .4)

# A fire bucket, as there was in every house like this. Round underneath, so that nobody borrows it to stand on a floor.
bm_ = spot_on(2, 3.69, 1.24, .185)
fb = r.part("fire_bucket", tuple(bm_.translation), (0, yaw_of(2), 0), smooth_angle=50,
            grab=dict(name="Fire bucket", mass=1.2, pour=dict(lip=[0, .27, .15], tags=["Water", "Wet"]), sounds=["metal_1", "metal_2"], volume=.4, home_after=60), turned=True)
def knocked(c):
    """Red paint over tin: rubbed off along the lip and the swages, and where it has been set down."""
    a = math.atan2(c.z, c.x)
    edge_ = max(0, 1 - abs(c.y - .269) / .007) + .8 * max(0, 1 - abs(c.y - .010) / .022)
    k = edge_ * (.42 + .38 * math.sin(a * 3 + 1) * math.sin(a * 7)) + .10 * math.sin(a * 5 + c.y * 40)
    return mix("#ffffff", "#5c4a44", max(0, min(1, k)))


out_at = lambda y: .078 + .062 * (y - .044) / .214
fb.lathe([(0, 0), (.036, .004), (.062, .018), (.078, .044), (out_at(.078), .078), (out_at(.084) + .0026, .084), (out_at(.090), .090), (out_at(.206), .206), (out_at(.212) + .0026, .212), (out_at(.218), .218), (.140, .258), (.1405, .262)], (0, 0, 0), "stripe", 30, caps=False, colour=knocked)
fb.lathe([(.1405, .262), (.1455, .264), (.1475, .269), (.1450, .274), (.1400, .2735), (.1365, .268)], (0, 0, 0), "stripe", 30, caps=False, colour=knocked)
# It was a flat sheet: the seam, folded over and beaten down.
fb.loft([[(math.cos(a) * (out_at(y) + d), y, math.sin(a) * (out_at(y) + d)) for a, d in ((1.50, 0), (1.505, .0024), (1.575, .0024), (1.58, 0))] for y in (.046, .15, .258)], "stripe", colour="#d8c8c4")
fb.lathe([(.1365, .268), (.114, .188), (.082, .060), (.050, .022), (0, .010)], (0, 0, 0), "tub", 30, caps=False, colour=lambda c: mix("#8f8a7e", "#ffffff", max(0, min(1, (c.y - .02) / .20))))
fb.lathe([(.1155, 0), (.07, .001), (0, 0)], (0, .190, 0), "water_clear", 30, caps=False)
for s in (-1, 1):
    bar(fb, (.0050, .040, .034), (s * .1395, .238, 0), "steel", (0, 0, -s * 16), .002)
    for y_, z_ in ((.226, -.010), (.226, .010)):
        fb.lathe([(.0036, 0), (.0028, .0016), (0, .0022)], (s * (.1420 - (.238 - y_) * .287), y_, z_), "steel", 7, (0, 0, -s * 106), caps=False)
    fb.cyl(.006, .012, (s * .140, .243, 0), "steel", seg=10, rot=(0, 0, -s * 90))
fb.curve([(-.151, .243, 0), (-.152, .30, 0), (-.105, .375, 0), (0, .408, 0), (.105, .375, 0), (.152, .30, 0), (.151, .243, 0)], .0042, "steel", seg=8, steps=4)
hk = lambda x, y, z: tuple(bm_ @ Vector((x, y, z)))
bar(padding, (.050, .110, .012), hk(0, .425, -.179), "brass", (0, yaw_of(2), 0), .003)
padding.curve([hk(0, .440, -.175), hk(0, .425, -.10), hk(0, .396, -.02), hk(0, .397, .012), hk(0, .425, .026)], .0065, "brass", seg=6, steps=3)

# -- light: shells on the pilasters, all of them behind whoever is watching, and the evening ---------------------
def through_glass(co):
    """Pressed glass with a bulb behind it: white by the bulb, red and dim out at the rim, and darker where it is thick, on
    the back of every rib and in the bead along its edge."""
    far = math.dist((co.x, co.y * .92), (0, .205 * .92))
    a = math.atan2(co.x, max(co.y, 1e-4))
    u = .5 - math.degrees(a) / 168
    rib = math.cos(math.pi * 8 * u) ** 2 * min(1, math.hypot(co.x, co.y) / .16)
    lit = (.30 + .70 * math.exp(-(far / .21) ** 2)) * (1 - .34 * rib)
    return (lit, lit * (.76 + .24 * lit), lit * (.50 + .50 * lit))


for e, s, y in ((1, 1.90, 2.30), (1, 3.72, 2.30), (5, 2.08, 2.30), (5, 3.97, 2.30), (6, 2.34, 2.30), (0, 2.20, 2.30)):
    m, yaw = spot_on(e, s, y, .0715), yaw_of(e)
    p = r.part("shell", tuple(m.translation), (0, yaw, 0), touch=dict(sounds=["tink_0", "tink_2"], volume=.3),
               lamp=dict(bulb="shell_glass", light=dict(colour="#ffbe82", power=1.8, reach=6, bulb=.2, at=[round(v, 3) for v in place((0, 0, 0), (0, yaw, 0)) @ Vector((0, .48, .56))])))
    shape = scallop(p, (0, 0, 0), (0, 0, 0), .40, "shell_glass", 8, 48, 4, colour=through_glass)
    p.tube([shape(i / 32, 1) + Vector((0, 0, -.003)) for i in range(33)], .0055, "shell_glass", seg=5, colour=(.34, .24, .13))
    p.lathe([(.062, -.013), (.062, .008), (.050, .014), (.040, .014)], (0, .150, 0), "brass", 20, (90, 0, 0))
    p.tube([(0, .150, .010), (0, .150, .070), (0, .165, .078)], .010, "brass", seg=6)
    p.lathe([(.016, 0), (.020, .006), (.020, .034), (.015, .038)], (0, .160, .078), "brass", 12)
    p.lathe([(.013, 0), (.030, .034), (.028, .058), (.012, .072), (0, .075)], (0, .195, .078), "shell_glass", 12)  # of the same stuff as the shell, so that both go out
    # Leading in the furrows, as far as the foot.
    for i in range(1, 8):
        p.tube([shape((i) / 8, v) + Vector((0, 0, .002)) for v in (.12, .4, .7, 1)], .0035, "brass", seg=4, _smooth=True)
    # A brass foot that the fan grows out of, screwed to the wall.
    p.lathe([(0, -.050), (.018, -.046), (.026, -.032), (.018, -.020), (.036, -.006), (.050, .022), (.046, .034)], (0, 0, 0), "brass", 20, scale=(1.2, 1, 1))
    r.light(tuple(m @ Vector((0, .48, .56))), "#ffbe82", 2.7, 8, bulb=.2)
st = r.part("stars", lm=0)
HARE = [(-.34, .50), (-.50, .82), (-.54, 1.15), (-.40, 1.52), (-.20, 1.12), (-.10, .60), (.10, .60), (.20, 1.05), (.42, 1.36), (.64, 1.20), (.50, .85), (.34, .50),
        (.58, .12), (.52, -.32), (.22, -.62), (-.22, -.62), (-.52, -.32), (-.58, .12), (-.22, .02), (.22, .02), (0, -.24)]
placed = [(.3 + x * 1.05, 6.6 - y * 1.05, .024 if i < 18 else .030) for i, (x, y) in enumerate(HARE)]
while len(placed) < 128:
    x, z = rng.uniform(-6.3, 6.4), rng.uniform(.5, 11.9)
    if not within((x, z), [(.2 + (a - .2) * .84, 7 + (b - 7) * .84) for a, b in plan]) or min(math.dist((x, z), q[:2]) for q in placed) < .22 or (abs(x - .3) < 1.0 and abs(z - 6.2) < 1.5 and rng.random() < .8):
        continue
    placed.append((x, z, rng.choice((.008, .010, .013, .018))))
for x, z, size in placed:
    st.lathe([(0, -size * .7), (size, 0)], (x, sky(x, z) - size * .15, z), "star", 7, caps=False)

# The projector, on a bracket over the door, pointing at the middle of the picture.
pj = r.part("projector", (0, 4.62, .62), (0, 0, 0), touch=dict(sounds=["click", "metal_1"], volume=.3))
DIP = math.degrees(math.atan2(4.62 - SY, SZ - .62))
pm = place((0, 0, 0), (DIP, 0, 0))
at_ = lambda x, y, z: tuple(pm @ Vector((x, y, z)))
tip = (DIP, 0, 0)
bar(pj, (.26, .30, .46), at_(0, 0, 0), "ink", tip, .022, 3)
bar(pj, (.22, .22, .20), at_(0, .02, -.32), "ink", tip, .016, 2)
for k in range(5):
    for s in (-1, 1):
        bar(pj, (.004, .008, .13), at_(s * .111, -.045 + .034 * k, -.32), "steel", tip, 0)
pj.lathe([(.052, 0), (.052, .06), (.060, .064), (.060, .074), (.036, .090)], at_(0, .125, -.32), "ink", 24, tip)
pj.lathe([(.078, 0), (.078, .020), (.062, .026), (.062, .075), (.067, .079), (.067, .110), (.062, .114), (.062, .150), (.056, .152), (.053, .146), (.053, .135)], at_(0, -.02, .226), "brass", 24, (90 + DIP, 0, 0), caps=False)
r.mat("lens_lit", "#6d6a80", gloss=.95, glow="#e8dcff", power=.9)
pj.lathe([(.054, .136), (.030, .143), (0, .146)], at_(0, -.02, .226), "lens_lit", 32, (90 + DIP, 0, 0), caps=False)
bar(pj, (.012, .20, .30), at_(-.133, -.01, .03), "brass_dull", tip, .004)
pj.lathe([(.020, 0), (.022, .004), (.022, .016), (.018, .020), (0, .020)], at_(-.139, -.06, .10), "ink", 20, (DIP, 0, 90))
pj.lathe([(.020, 0), (.022, .004), (.022, .016), (.018, .020), (0, .020)], at_(-.139, .04, .10), "ink", 20, (DIP, 0, 90))
for (y, z), wound in (((.33, .15), .135), ((.30, -.24), .085)):
    # A reel: a hub, film wound on it, two cheeks with holes, an arm that holds it.
    c0 = pm @ Vector((.163, y, z))
    ax_ = (DIP, 0, 90)
    pj.lathe([(wound, -.014), (wound, .014)], tuple(c0), "ink", 28, ax_)
    for s in (-1, 1):
        ring = lambda q: [tuple(c0 + pm.to_3x3() @ Vector((s * .017, math.cos(a) * q, math.sin(a) * q))) for a in (2 * math.pi * k / 28 for k in range(28))]
        hoop(pj, ring(.170), .0050, "steel", 4)
        hoop(pj, ring(.045)[::2], .0050, "steel", 4)
        for k in range(5):
            a = 2 * math.pi * k / 5 + z
            m = pm @ place((.163 + s * .017, y + math.cos(a) * .107, z + math.sin(a) * .107), (math.degrees(a), 0, 0))
            bar(pj, (.004, .126, .034), tuple(m.translation), "steel", (DIP + math.degrees(a), 0, 0), 0)
    pj.cyl(.010, .070, at_(.195, y, z), "steel", seg=12, rot=ax_)
    pj.lathe([(.022, 0), (.022, .008), (.012, .012), (0, .012)], at_(.186, y, z), "brass", 18, (DIP, 0, -90))
    bar(pj, (.014, y - .06, .034), at_(.130, (y + .10) / 2, z * .92), "steel", tip, .004)
pj.tube([at_(.163, .33 - .135 * .6, .15 + .135 * .8), at_(.150, .10, .200), at_(.140, -.02, .180)], .003, "ink", seg=5)
SHELF = -.262
bar(pj, (.44, .028, .86), (0, SHELF, -.175), "veneer", bevel=.006)
for x in (-.15, .15):
    for z in (-.34, .16):
        foot = pm @ Vector((x * .72, -.146 if z > -.2 else -.085, z))
        pj.tube([(foot.x, SHELF + .014, foot.z), tuple(foot + Vector((0, .012, 0)))], .013, "steel", seg=12)
        pj.lathe([(.024, 0), (.024, .006), (.013, .010)], (foot.x, SHELF + .014, foot.z), "ink", 18)
end = outlet(pj, -.40, -.515, 0, y=-.02, plug=True)
flex(pj, [tuple(end), (-.40, -.10, -.455), (-.34, SHELF + .05, -.42), (-.18, SHELF + .022, -.42), at_(-.05, -.04, -.415)], .005)
far = pm @ Vector((0, -.02, .372))
beam = r.part("beam", (0, 0, 0), loose=True, lm=0)
beam.lathe([(.045 + (3.0 - .045) * t, 10.2 * t) for t in (0, .08, .25, .5, .75, 1)], (0, 4.62 + far.y, .62 + far.z), "beam", 48, (90 + DIP, 0, 0), caps=False, scale=(1, 1, SH_ / SW))
r.spot("sound", (0, 4.6, .7), name="projector_sound", clip="PictureHouse/loop_projector", volume=.16, reach=8, near=1)
# The evening, falling on whatever looks up; and what little comes round the shells along the stage.
r.light((0, 5.5, 6.2), "#8fa6dc", 7, 12, kind="area", rot=(90, 0, 0), size=(7, 7))
r.light((0, .95, 11.0), "#ffb066", .5, 4, bulb=.4)

# Where you choose what is on: low, so that it is in nobody's way.
LECT = ((1.75, .985, 6.0), (40, -6, 0))
lm_ = place(*LECT)
r.spot("controls", tuple(lm_ @ Vector((0, 0, -.0195))), LECT[1], width=1.15)
post = r.part("lectern", (1.75, 0, 6.0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4))
lp = lambda x, y, z: tuple(place((0, .985, 0), LECT[1]) @ Vector((x, y, z)))
post.lathe([(.200, 0), (.204, .008), (.196, .020), (.150, .034), (.060, .052), (.036, .080)], (0, 0, 0), "brass_dull", 32)
post.lathe([(.030, .050), (.026, .30), (.032, .34), (.040, .36), (.032, .38), (.024, .42), (.021, .80), (.030, .84), (.036, .86), (.028, .90), (.028, .925)], (0, 0, 0), "brass", 18)
bar(post, (.30, .20, .022), lp(0, 0, .026), "brass_dull", LECT[1], .005)
post.ball(.040, (0, .935, .020), "brass", seg=20)
bar(post, (1.25, .42, .030), lp(0, 0, 0), "veneer", LECT[1], .006, 2)
sweep(post, rounded(1.20, .345, .012, 2), [(0, 0), (0, .008), (-.004, .011), (-.013, .011), (-.018, .007), (-.018, 0)], "brass", closed=True, wall=True, at=lp(0, 0, -.0145), rot=(-LECT[1][0], LECT[1][1] + 180, 0))
bar(post, (1.25, .016, .040), lp(0, -.216, -.012), "veneer", LECT[1], .005)

r.spot("bunny", (-5.3, 0, 11.0), (0, 140, 0))
r.spot("bunny", (4.15, .82, 4.4), (0, 0, 0))
r.spot("bunny", (.9, .62, 12.0), (0, 175, 0))
f.home_mat(r, (0, .005, 1.25), 0, "drape", "brass_dull")
# Behind the popcorn, naturally.
f.mouse_hole(r, "pictures", (-5.032, 0, 1.899), 39.7)
r.spawn((0, .03, 1.3), 0)
r.spot("bits", (0, 3, 7), of="motes", size=[9, 4, 9], rate=8)
r.spot("probe", (0, 2.2, 6.6), size=[14.6, 6.3, 14.2], centre=[0, .95, .4])
r.air(ambient="#5c5a60", bounds=((0, 2.8, 7), (14.8, 6.2, 14.4)))

# On the landing: a rope that is not keeping anybody out, and a tub somebody dropped.
v = r.part("rope", porch=True, touch=dict(sounds=["chain_0", "chain_1"], volume=.4))
for x, s in ((-1.68, 1), (-1.16, -1)):
    v.lathe([(.130, 0), (.134, .006), (.130, .018), (.090, .030), (.034, .046), (.022, .070), (.018, .10), (.017, .82), (.024, .832), (.024, .842), (.017, .852), (.017, .885), (.030, .896), (.042, .920), (.040, .946), (.022, .968), (0, .974)], (x, 0, -.55), "brass", 22)
    ey = Vector((x + s * .030, .862, -.55))
    hoop(v, [ey + Vector((math.cos(a) * .014, math.sin(a) * .014, 0)) for a in (2 * math.pi * k / 14 for k in range(14))], .0035, "brass", 5)
    v.curve([tuple(ey + Vector((s * .008, -.010, 0))), tuple(ey + Vector((s * .020, -.026, 0))), tuple(ey + Vector((s * .030, -.045, 0)))], .0045, "brass", seg=8, steps=4)
    v.lathe([(.010, 0), (.021, .006), (.021, .040), (.017, .044)], tuple(ey + Vector((s * .049, -.084, 0))), "brass", 18, (0, 0, s * 24))
# Heavy, and hung a good deal longer than the way across: a chain's curve.
hang = lambda t: (-1.42 + .183 * t, .785 - .235 * (math.cosh(2.05) - math.cosh(2.05 * t)) / (math.cosh(2.05) - 1), -.55)
v.tube([hang(math.sin(k / 9 * math.pi / 2)) for k in range(-9, 10)], .0175, "drape", seg=11, _smooth=True)
lie = math.degrees(math.atan((.062 - .045) / .130))
t = r.part("dropped", (1.36, .0475, -.62), (0, 30, 90 - lie), porch=True)
bucket(t, 0)
fl = r.part("spill", (1.36, 0, -.62), porch=True)
for i in range(18):
    a, q = i * 2.4, .05 + .20 * (i / 18)
    kernel(fl, (-.20 + math.cos(a) * q, .0125, -.11 + math.sin(a) * q), .0150, "corn" if i % 4 else "corn_dark", i % 5 < 3)
# What lies against something else of its own part is left out; but only when everything open has been given its inside.
_line = r._line
def _lined():
    _line()
    r.tidy = True
    for p in r.parts:
        if p.name not in ("cart", "parapet", "arches", "projector", "projection_box", "proscenium", "sofa", "sofa_2", "arch", "cornice", "valance"):
            p._unseen = lambda bm: []  # what is held is looked into
r._line = _lined
r.save()
