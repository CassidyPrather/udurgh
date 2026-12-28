"""Pixel's room: it is bigger than the wall it is in. Nobody remembers fitting the carpet."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bpy
import bmesh
import furniture as f
import numpy as np
from kit import REPO, Room, mix, place
from mathutils import Vector, noise

r = Room("PixelsOffice", seed=404)
rng = r.random
dice = random.Random(404)  # for what nobody will notice, so that it does not move what they will
fate = random.Random(17)  # and for what becomes of things that are hit, or lit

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
        p.tube([at(*q, 0) for q in one], [.0040, .0032, .0024, .0018], "crack", seg=3, caps=False)
        p.tube([at(*one[0], 0), at(*two[0], 0)], .0030, "crack", seg=3, caps=False)
        for k in (1, 2):
            if fate.random() < .8:
                p.tube([at(*one[k], 0), at(*two[k], 0)], .0024 / k ** .5, "crack", seg=3, caps=False)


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


def pad(p, size, at=(0, 0, 0), mat="olive", rot=(0, 0, 0), r_=.05, puff=(.004, .018, .004), n=4, pipe=0, pipe_mat=None, dent=0, both=True, **kw):
    """A stuffed box: round edges, a crown to it, and piping round the seams."""
    half = [s / 2 for s in size]
    r_ = min(r_, min(half) * .98)
    marks = []
    for h_ in half:
        inner = h_ - r_
        side = [inner, inner + .414 * r_, h_]
        mid = [-inner + 2 * inner * i / n for i in range(1, n)] if inner > .004 else []
        marks.append([-v for v in side[::-1]] + mid + side)

    def soft(q):
        core = [max(-(h_ - r_), min(h_ - r_, c)) for c, h_ in zip(q, half)]
        off = Vector([a - b for a, b in zip(q, core)])
        q = Vector(core) + (off.normalized() * r_ if off.length > 1e-9 else off)
        t = [c / h_ for c, h_ in zip(q, half)]
        out = list(q)
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            out[i] += math.copysign(puff[i], q[i]) * max(0, 1 - t[j] ** 2) * max(0, 1 - t[k] ** 2) * t[i] ** 2
        if dent and q[1] > 0:
            out[1] -= dent * math.exp(-3.5 * (t[0] ** 2 + t[2] ** 2))
        return tuple(out)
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
                for i in range(5):
                    a = math.radians(a0 + 22.5 * i)
                    ring.append(m @ Vector((cx * (half[0] - r_) + math.cos(a) * q, s * (half[1] - r_ + q), cz * (half[2] - r_) + math.sin(a) * q)))
            hoop(p, ring, pipe, pipe_mat or mat)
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
    skin(p, faces, mat, **kw)
    if pipe:
        round_ = [(a, -1) for a in t[:-1]] + [(1, b) for b in t[:-1]] + [(-a, 1) for a in t[:-1]] + [(-1, -b) for b in t[:-1]]
        hoop(p, [at_(a, b, 0) for a, b in round_], pipe, pipe_mat or mat, 5)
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


def sweep(p, path, profile, mat, closed=False, wall=False, at=(0, 0, 0), rot=(0, 0, 0), caps=True, **kw):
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
    P = lambda i, k: ((lambda q: (q[0], q[1], profile[k][1]) if wall else (q[0], profile[k][1], q[1]))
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


def cloud(size, across, along_, seed):
    """Noise that repeats, longer one way than the other. About nought, about one wide."""
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.fftfreq(size) * size, indexing="ij")
    white = np.random.default_rng(seed).normal(size=(size, size))
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * np.exp(-(fx / across) ** 2 - (fy / along_) ** 2)))
    return out / out.std()


def veneer(size):
    """Walnut, cut so that the rings run out in long flames. The grain goes along u."""
    v = np.linspace(0, 1, size, endpoint=False)[:, None]
    rings = np.sin(2 * np.pi * (9 * v + .55 * cloud(size, 1.6, 3, 1) + .05 * cloud(size, 5, 24, 2)))
    fibre = cloud(size, 10, 260, 3)
    pores = np.clip(cloud(size, 26, 420, 4) - 1.5, 0, 1)
    t = np.clip(.5 + .20 * rings + .09 * fibre + .10 * cloud(size, 2, 6, 5), 0, 1)[..., None]
    return np.array((.27, .155, .095)) * (1 - t) + np.array((.52, .335, .21)) * t - .10 * pores[..., None]

def acoustic(size):
    """Mineral fibre, the kind with worm holes. 1.2 m of it."""
    t = .93 + .018 * cloud(size, 5, 5, 1) + .012 * cloud(size, 160, 160, 2)
    some = np.random.default_rng(5)
    y, x = np.mgrid[-7:8, -7:8]
    for i in range(5200):
        cx, cy, w = some.integers(size), some.integers(size), some.uniform(.6, 1.9)
        dot = np.exp(-(x * x + y * y) / (w * w)) * some.uniform(.12, .38)
        t[np.ix_((cy + y[:, 0]) % size, (cx + x[0]) % size)] -= dot
    y, x = np.mgrid[-3:4, -3:4]
    for i in range(520):
        cx, cy, a = some.uniform(0, size), some.uniform(0, size), some.uniform(0, 6.28)
        for step in range(some.integers(5, 16)):
            a += some.uniform(-.5, .5)
            cx, cy = cx + math.cos(a) * 1.6, cy + math.sin(a) * 1.6
            t[np.ix_((int(cy) + y[:, 0]) % size, (int(cx) + x[0]) % size)] -= np.exp(-(x * x + y * y) / 1.8) * .13
    return np.maximum(t, .42)[..., None] * np.array((1, .985, .94))


def zigzag(size):
    """The house wallpaper, with its stains made to meet along the top and bottom as the pattern does."""
    image = bpy.data.images.load(str(REPO / "Assets/Udurgh/Shared/Textures/wallpaper_c.jpg"))
    a = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(a)
    a = a.reshape(size, size, 4)[..., :3].copy()
    ease = lambda n: np.clip(1 - np.arange(size) / n, 0, 1) ** 2 * .5
    k = np.ones(41) / 41
    for turned in (False, True):
        b = a.transpose(1, 0, 2) if turned else a
        step = b[-1] - b[0]
        step = np.stack([np.convolve(np.concatenate([step[-20:, c], step[:, c], step[:20, c]]), k, "valid") for c in range(3)], 1)
        b += ease(300)[:, None, None] * step - ease(300)[::-1, None, None] * step
    return a


picture_of("acoustic_c", 1024, acoustic)
picture_of("zigzag_c", 1024, zigzag)
picture_of("veneer_c", 1024, veneer)

r.mat("paper", "#f2efe3", tex="zigzag", tile=1.6, gloss=.12, relief=False)
r.mat("ecru_wall", "#e3dbc5", tex="plaster", tile=2.4, gloss=.12, relief=.5)
r.mat("office_carpet", "#d9c9a0", tex="carpet", tile=1.1, gloss=.04)
r.mat("office_ceiling", "#f4efdc", tex="acoustic", tile=1.2, gloss=.05)
r.mat("grid", "#ddd5bc", gloss=.4)
r.mat("tube_light", "#ffffff", glow="#fdf6cf", power=1.9)
r.mat("lens", "#f6f0d6", glow="#fdf3c6", power=.98, gloss=.5)
r.mat("trim", "#c8b99e", gloss=.35)
r.mat("carbon", "#202322", gloss=.45)
r.mat("void", "#16150f", gloss=.05)
r.mat("veneer", "#f2dcc6", tex="veneer", tile=.9, gloss=.42)
r.mat("pool_tile", "#c3d3cc", tex="tiles", tile=1.2, gloss=.75)
r.mat("pool_band", "#5f9a94", tex="tiles", tile=1.2, gloss=.8)
r.mat("pool_water", shader="Water", colour="#8fd6d0", alpha=.30, props={"_Deep": "#2c8c8f@0.62", "_WaveSize": 1.2, "_WaveHeight": .05})
r.mat("moon", "#e6f2ea", glow="#dcf5ea", power=.95)
r.mat("static", shader="Static")
r.mat("olive", "#918b5c", tex="cloth", tile=.6, gloss=.1, wrap=.7)
r.mat("mustard", "#e2ab4a", tex="cloth", tile=.6, gloss=.1, wrap=.7)
r.mat("putty", "#b8ad92", gloss=.4)
r.mat("key", "#d8cfb6", gloss=.35)
r.mat("screen_dark", "#0c1a14", gloss=.92)
r.mat("screen_glow", "#0c1a14", glow="#3fbf7f", power=.85, gloss=.9)
r.mat("machine_glow", "#f1e6c4", glow="#fff0b8", power=.72)
r.mat("can", "#e9ddb8", metal=.35, gloss=.7)
r.mat("rubber_pink", "#e58f8f", gloss=.7)
r.mat("rug", "#ffffff", tex="teddy", tile=.34, gloss=.05, wrap=.6)
r.mat("shade", "#c9a04e", tex="cloth", tile=.5, gloss=.1, glow="#8a5a1c", power=.35)
r.mat("book", "#ffffff", tex="cloth", tile=.4, gloss=.2)
r.mat("stock", "#ffffff", gloss=.12, wrap=.3)  # card and paper: its colour is in the mesh
r.mat("crack", "#dcecee", shader="Glass", alpha=.62, gloss=.8)
r.mat("signal_red", "#a8241c", gloss=.75)
r.mat("pool_ice", "#ffffff", gloss=.75)
r.mat("wick", "#ff9a40", glow="#ff9434", power=1.25)

HT, PH = 3.36, 3.2
plan = [(3.1, 0), (7.4, 2.1), (7.9, 11.0), (7.6, 19.2), (-3.4, 19.6), (-7.4, 16.2), (-7.8, 6.0), (-6.9, 1.6), (-2.6, 0)]
north, west, east = (plan[3], plan[4]), (plan[5], plan[6]), (plan[1], plan[2])

# -- the plan ------------------------------------------------------------------------------------------------
# Where the partitions run. One that meets an outside wall is part of the same line as the wall.
hatch_run = ((-.9, 10.4), (3.3, 10.9))
pool_south = ((3.3, 10.9), (7.85, 10.6))
pool_west = ((3.3, 10.9), (2.9, 19.4))
spur = ((-7.7, 9.7), (-3.9, 9.05))
T_ = .24
hatch_back, south_back, west_back, spur_back = (beside(*q, T_) for q in (hatch_run, pool_south, pool_west, spur))
office = [plan[0], plan[1], meet(*east, *south_back), meet(*south_back, *hatch_back), hatch_back[0], hatch_run[0], hatch_run[1],
          meet(*pool_west, *north), plan[4], plan[5], meet(*west, *spur), spur[1], spur_back[1], meet(*west, *spur_back), plan[6], plan[7], plan[8]]
pool_east = ((7.9, 11.0), (7.6, 19.2))
pool = [meet(*pool_south, *west_back), meet(*pool_south, *pool_east), plan[3], meet(*west_back, *north)]


def island(a, b, out=T_):
    c, d = beside(a, b, out)
    return [a, b, d, c]


def post(x, z, w, yaw):
    m = place((x, 0, z), (0, yaw, 0))
    return [(q.x, q.z) for q in (m @ Vector((a * w / 2, 0, b * w / 2)) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1)))]


one = island((-2.3, 2.5), (-2.75, 8.3))
five = island((-3.7, 11.9), (-4.1, 15.8))
ella, ellb = ((2.35, 4.1), (6.1, 4.65)), ((2.35, 4.1), (1.95, 7.6))
ella2, ellb2 = beside(*ella, T_), beside(*ellb, T_)
ell = [meet(*ellb, *ella2), ellb[1], ellb2[1], meet(*ellb2, *ella), ella[1], ella2[1]]
posts = [post(*q) for q in ((-.1, 5.2, .52, 9), (4.6, 7.6, .5, -7), (-5.4, 12.6, .55, 5), (.2, 14.3, .6, -12), (-1.7, 17.4, .5, 16))]
islands = [one, ell, five, *posts]


def on(line, s):
    a, b = Vector(line[0]), Vector(line[1])
    return tuple(a + (b - a).normalized() * s)



hatch, bay = (1.0, 2.9, 1.0, 2.15), (3.5, 5.4, .95, 2.2)
hatch_ends = [on(hatch_run, s) for s in hatch[:2]]
door_ends = [on(pool_south, s) for s in (1.0, 2.5)]
bay_ends = [on(pool_west, s) for s in bay[:2]]
SKIRT = [(.015, 0), (.015, .088), (.011, .098), (.005, .104), (0, .105)]
outer = r.part("walls", solid=True)
walls(outer, [(office, ["paper"] * len(office))], [
    dict(on=[(0, 16)], ends=((-.9, 0), (.9, 0)), y=(0, 3.2)), dict(on=[(0, 3), (0, 5)], ends=hatch_ends, y=hatch[2:], mat="paper"),
    dict(on=[(0, 2)], ends=door_ends, y=(0, 2.6)), dict(on=[(0, 6)], ends=bay_ends, y=bay[2:])], HT + .02, SKIRT, "trim")
box_in(outer, [*plan[:3], (7.6, 20.6), (-3.4, 21.0), *plan[5:]], -1.3, HT + .75, "void", door=8)
r.doorframe("trim", "carbon")
inner = r.part("partitions", solid=True)
walls(inner, [(one, ["paper"] * 4), (five, ["paper"] * 4), (ell, ["paper"] * 6)] + [(q, ["ecru_wall"] * 4) for q in posts], [
    dict(on=[(0, 0), (0, 2)], ends=(on(one, 2.0), on(one, 3.6)), y=(0, 2.55), mat="paper", skirt=True),
    dict(on=[(1, 0), (1, 2)], ends=(on(five, 1.2), on(five, 2.3)), y=(0, 2.5), mat="paper", skirt=True)], HT + .02, SKIRT, "trim")
floor = r.part("floor", solid=True)
floor.prism([plan[0], plan[1], (7.89, 10.49), (3.42, 10.78), (3.03, 19.45), plan[4], plan[5], plan[6], plan[7], plan[8]], .2, (0, -.2, 0), "office_carpet")

# -- the ceiling: runners, tees, tiles that lie in them, an angle round the edge ------------------------------
CELL, G0 = .6, .3
lid = r.part("ceiling")
taken = {}  # squares of the grid with something other than a tile in them


def cells(x, z, w=1, d=2):
    """The squares under a thing w by d of them, its middle at x, z."""
    i, j = round((x - w * CELL / 2 - G0) / CELL), round((z - d * CELL / 2 - G0) / CELL)
    return [(i + a, j + b) for a in range(w) for b in range(d)]


def clear(x, z, w=.6, d=1.2, by=.03):
    """Whether that much of the ceiling is free of walls."""
    n = 9
    for a in range(n):
        for b in range(n):
            q = (x + (a / (n - 1) - .5) * (w + 2 * by), z + (b / (n - 1) - .5) * (d + 2 * by))
            if not within(q, office) or any(within(q, i) for i in islands):
                return False
    return True


BAD = (-3.0, 3.9)
HOLE = (1.2, 7.2)
for c in cells(*BAD):
    taken[c] = "bad"
taken[cells(*HOLE, 1, 1)[0]] = "gone"
vents = [(-4.8, 8.4), (3.0, 2.4), (-1.2, 12.0), (.6, 16.2)]
for x, z in vents:
    taken[cells(x, z, 1, 1)[0]] = f"vent {x}"
fixtures = []
for i in range(5):
    for j in range(8):
        x, z = -6 + i * 3.0 + (.6 if j % 2 else 0), 1.5 + j * 2.4
        if (i, j) in ((1, 1), (3, 5), (0, 4), (2, 6), (4, 2), (1, 7)):
            continue
        for dx, dz in ((0, 0), (-.6, 0), (.6, 0), (0, -.6), (0, .6), (-1.2, 0), (0, 1.2)):
            if clear(x + dx, z + dz) and not any(c in taken for c in cells(x + dx, z + dz)):
                x, z = x + dx, z + dz
                break
        else:
            continue
        for c in cells(x, z):
            taken[c] = len(fixtures)
        fixtures.append((x, z))
        r.light((x, HT - .12, z), "#fdf3cc", 1.6, 6, bulb=.35)
down = lambda x0, x1, z0, z1, y: [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
shades = {"#ffffff": [], "#f3ead2": [], "#e2cfa0": []}
for i in range(-14, 13):
    for j in range(-1, 33):
        x0, z0 = G0 + i * CELL, G0 + j * CELL
        if (i, j) in taken or not any(within((x0 + a * .15, z0 + b * .15), office) for a in range(5) for b in range(5)):
            continue
        u, v, turn = dice.randrange(8) * .15, dice.randrange(8) * .15, dice.random() < .5
        spots = [(u, v), (u + .6, v), (u + .6, v + .6), (u, v + .6)]
        # Most are clean. Something has been dripping on a few.
        stain = "#e2cfa0" if (i, j) in ((1, 12), (-6, 22), (-6, 23), (-11, 14)) else "#f3ead2" if dice.random() < .16 else "#ffffff"
        shades[stain].append((down(x0, x0 + CELL, z0, z0 + CELL, HT), spots[2:] + spots[:2] if turn else spots))
for stain, some in shades.items():
    skin(lid, some, "office_ceiling", colour=stain)


def inside(line, a, b):
    """The stretches of a line across the room that are in it. line(t) for t from a to b."""
    cut = sorted(t for (px, pz), (qx, qz) in zip(office, office[1:] + office[:1]) for t in [line(px, pz, qx, qz)] if t is not None)
    return [(s - .004, t + .004) for s, t in zip(cut[::2], cut[1::2])]


def tee(x0, x1, z0, z1, y, w=.012):
    """A strip of the grid, and its two edges up to the tiles."""
    if x1 - x0 > z1 - z0:
        z0, z1 = z0 - w, z1 + w
        sides = [[(x0, HT, z0), (x1, HT, z0), (x1, y, z0), (x0, y, z0)], [(x1, HT, z1), (x0, HT, z1), (x0, y, z1), (x1, y, z1)]]
    else:
        x0, x1 = x0 - w, x1 + w
        sides = [[(x0, HT, z1), (x0, HT, z0), (x0, y, z0), (x0, y, z1)], [(x1, HT, z0), (x1, HT, z1), (x1, y, z1), (x1, y, z0)]]
    return [(q, None) for q in [down(x0, x1, z0, z1, y)] + sides]


# Narrower than a point of the lightmap, which gets nonsense there: they take the light of the air instead.
runners = r.part("ceiling_grid", lm=0)
rail = []
for i in range(-13, 14):
    x = G0 + i * CELL
    for s, t in inside(lambda px, pz, qx, qz: pz + (x - px) / (qx - px) * (qz - pz) if (px > x) != (qx > x) else None, 0, 20):
        rail += tee(x, x, s, t, HT - .007)
for j in range(0, 33):
    z = G0 + j * CELL
    for s, t in inside(lambda px, pz, qx, qz: px + (z - pz) / (qz - pz) * (qx - px) if (pz > z) != (qz > z) else None, -8, 8):
        edges = [s] + [G0 + i * CELL for i in range(-14, 14) if s + .02 < G0 + i * CELL < t - .02] + [t]
        start = s
        for a, b in zip(edges, edges[1:]):
            i = round((a - G0) / CELL) if b - a > .59 else None
            split = i is not None and (i, j) in taken and taken.get((i, j)) == taken.get((i, j - 1))
            if split:
                if a - start > .02:
                    rail += tee(start, a, z, z, HT - .0055)
                start = b
        if t - start > .02:
            rail += tee(start, t, z, z, HT - .0055)
skin(runners, rail, "grid", smooth=False)
ANGLE = [(-.002, HT - .0085), (.022, HT - .0085), (.022, HT + .001)]
for ring in [office] + islands:
    sweep(runners, ring, ANGLE, "grid", closed=True)
# Lights lie in the grid like tiles do: a frame, and a pane with two tubes behind it.
trays, panes, hot = [], [], []
for x, z in fixtures:
    a, b = .299, .599
    sweep(lid, [(x - a, z - b), (x + a, z - b), (x + a, z + b), (x - a, z + b)], [(0, HT + .003), (.033, HT + .003), (.041, HT + .018)], "trim", closed=True)
tubes = r.part("tubes", lm=.15)
for x, z in fixtures:
    for x0, x1, m in ((-.262, -.16, panes), (-.16, -.09, hot), (-.09, .09, panes), (.09, .16, hot), (.16, .262, panes)):
        m.append((down(x + x0, x + x1, z - .562, z + .562, HT + .016), None))
skin(tubes, panes, "lens")
skin(tubes, hot, "tube_light")
for x, z in vents:
    for k in range(5):
        a = .289 - .059 * k
        sweep(lid, [(x - a, z - a), (x + a, z - a), (x + a, z + a), (x - a, z + a)],
              [(0, HT + .02), (-.002, HT - .004), (.004, HT - .006), (.044, HT + .018), (.062, HT + .02)] if k < 4 else [(0, HT + .02), (0, HT - .004), (.02, HT - .004)], "putty", closed=True)
    skin(lid, [(down(x - .3, x + .3, z - .3, z + .3, HT + .02), None)], "void")
    skin(lid, [(down(x - .04, x + .04, z - .04, z + .04, HT - .001), None)], "putty")


def shaft(x, z, w, d, up=.62):
    """What is above the ceiling, seen through a hole in it."""
    x0, x1, z0, z1, a, b = x - w / 2, x + w / 2, z - d / 2, z + d / 2, HT - .001, HT + up
    skin(lid, [([(x0, a, z1), (x0, a, z0), (x0, b, z0), (x0, b, z1)], None), ([(x1, a, z0), (x1, a, z1), (x1, b, z1), (x1, b, z0)], None),
               ([(x0, a, z0), (x1, a, z0), (x1, b, z0), (x0, b, z0)], None), ([(x1, a, z1), (x0, a, z1), (x0, b, z1), (x1, b, z1)], None),
               (down(x0, x1, z0, z1, b), None)], "void", smooth=False)


# The one that is not quite right: its far end has dropped out of the grid and hangs by its flex.
shaft(*BAD, .6, 1.2)
bad = r.part("bad_tube", (BAD[0], HT, BAD[1]), solid=True, lamp=dict(bulb="tube_light", light=dict(colour="#fdf3cc", power=5, reach=5, at=[0, -.3, 0]), handle=.5))
SAG = math.degrees(math.asin(.21 / 1.18))
tray = place((0, .012, .59), (-SAG, 0, 0))
T = lambda x, y, z: tuple(tray @ Vector((x, y, z - .59)))
turn = (-SAG, 0, 0)
bar(bad, (.565, .006, 1.15), T(0, .075, 0), "grid", turn, 0)
for s in (-1, 1):
    bar(bad, (.006, .08, 1.16), T(s * .283, .038, 0), "grid", turn, 0)
    bar(bad, (.03, .005, 1.178), T(s * .273, -.002, 0), "trim", turn, .001)
    bar(bad, (.565, .08, .006), T(0, .038, s * .583), "grid", turn, 0)
    bar(bad, (.51, .005, .03), T(0, -.002, s * .5735), "trim", turn, .001)
    bad.cyl(.013, 1.108, T(s * .13, .032, -.554), "tube_light" if s < 0 else "putty", seg=12, rot=(90 - SAG, 0, 0))
    for e in (-1, 1):
        bar(bad, (.03, .065, .014), T(s * .13, .043, e * .557), "key", turn, .003)
        bad.cyl(.0152, .03, T(s * .13, .032, e * .535 - .015), "steel", seg=12, rot=(90 - SAG, 0, 0))
bar(bad, (.09, .035, .7), T(0, .056, 0), "grid", turn, .008)
bad.cyl(.02, .02, T(.1, .078, -.3), "steel", seg=12, rot=turn)
bad.curve([T(.1, .09, -.3), (.14, .20, -.34), (.05, .40, -.2), (.12, .62, -.05)], .008, "carbon", seg=6, steps=6)
for s in (-1, 1):
    bad.tube([T(s * .22, .078, -.5), (s * .22, .62, -.42)], .002, "steel", seg=4)
r.spot("sound", (0, HT, 5), clip="loop_neon", volume=.22, reach=12, near=3)
r.spot("sound", (-4, HT, 13), clip="loop_neon", volume=.22, reach=12, near=3, pitch=.93)
r.spot("sound", (0, 2, 10), clip="loop_hum", volume=.12, reach=26, near=8, pitch=.8)

# A tile has come down, and there is nothing much above it. It leans where somebody put it.
shaft(*HOLE, .6, .6)
gone = r.part("fallen", touch=dict(sounds=["plate_1", "wood_1"], volume=.3, burst="dust", count=5))
gone.cyl(.11, .9, (HOLE[0] - .45, HT + .42, HOLE[1] + .12), "steel", seg=20, rot=(0, 0, -90))
for k in range(4):
    gone.lathe([(.112, 0), (.116, .006), (.112, .012)], (HOLE[0] - .28 + .18 * k, HT + .42, HOLE[1] + .12), "steel", 20, (0, 0, -90), caps=False)
gone.curve([(HOLE[0] - .1, HT + .62, HOLE[1] - .2), (HOLE[0] - .02, HT + .1, HOLE[1] - .16), (HOLE[0] + .04, HT - .28, HOLE[1] - .12), (HOLE[0] + .10, HT - .33, HOLE[1] - .1),
            (HOLE[0] + .15, HT - .2, HOLE[1] - .1), (HOLE[0] + .16, HT + .62, HOLE[1] - .14)], .006, "carbon", seg=6, steps=6)
lean = 14
face = on(ellb, 2.55)
yaw = math.degrees(math.atan2(-(ellb[1][1] - ellb[0][1]), ellb[1][0] - ellb[0][0]))
m = place((face[0], 0, face[1]), (0, yaw, 0)) @ place((0, .002, .008 + .594 * math.sin(math.radians(lean))), (-lean, 0, 0))
bar(gone, (.594, .594, .015), tuple(m @ Vector((0, .297, 0))), "office_ceiling", (-lean, yaw, 0), .003, grain=0)
for i in range(7):
    bar(gone, (dice.uniform(.012, .05), .009, dice.uniform(.01, .035)), (HOLE[0] + dice.uniform(-.3, .3), .0045, HOLE[1] + dice.uniform(-.3, .3)), "office_ceiling", (0, dice.uniform(0, 360), 0), .002)
odds = r.part("ceiling_odds")
for x, z in ((-1.8, 1.8), (-4.2, 6.6), (4.2, 9.0), (-2.4, 9.0), (6.0, 6.0), (-5.4, 15.0), (1.8, 13.2), (.0, 17.4)):
    if clear(x, z, .1, .1) and cells(x, z, 1, 1)[0] not in taken:
        odds.lathe([(.034, .001), (.034, -.003), (.016, -.012), (.007, -.014), (.007, -.034), (.013, -.036), (.013, -.039), (0, -.04)][::-1], (x, HT, z), "steel", 12)
for x, z in ((-3.6, 6.0), (4.8, 6.6), (-3.0, 14.4)):
    if clear(x, z, .1, .1) and cells(x, z, 1, 1)[0] not in taken:
        odds.lathe([(.055, .001), (.055, -.012), (.047, -.03), (.03, -.038), (0, -.04)][::-1], (x, HT, z), "key", 20)
        odds.ball(.004, (x + .035, HT - .033, z), "rubber_pink", seg=8)


# -- the part somebody lives in -----------------------------------------------------------------------------------
def outlet(p, x, z, yaw, y=.30, plug=False):
    """A socket on a wall, and perhaps something in it. Gives back where the flex comes out."""
    m = place((x, y, z), (0, yaw, 0))
    bar(p, (.075, .115, .007), tuple(m @ Vector((0, 0, .0035))), "key", (0, yaw, 0), .003)
    for s in (-1, 1):
        bar(p, (.034, .030, .004), tuple(m @ Vector((0, s * .021, .0078))), "putty", (0, yaw, 0), .002)
        for k in (-1, 1):
            bar(p, (.003, .010, .002), tuple(m @ Vector((k * .0065, s * .021 + .003, .0110))), "carbon", (0, yaw, 0), 0)
    if plug:
        bar(p, (.028, .026, .026), tuple(m @ Vector((0, .021, .0225))), "carbon", (0, yaw, 0), .006, taper=.92)
        return m @ Vector((0, .016, .034))


def wall_at(line, q, out=0):
    """The point on a wall nearest to q, and the way the wall faces there."""
    a, b = Vector(line[0]), Vector(line[1])
    d = (b - a).normalized()
    p = a + d * (Vector(q) - a).dot(d) + Vector((-d.y, d.x)) * out
    return p.x, p.y, math.degrees(math.atan2(-d.y, d.x))


def flex(p, points, thick=.0035, mat="carbon"):
    pts, out = [Vector(q) for q in points], []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for t in (k / 7 for k in range(7)):
            q = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            out.append(Vector((q.x, max(q.y, thick + .001), q.z)))  # it lies on the carpet and not in it
    p.tube([*out, pts[-1]], thick, mat, seg=6)


wires = r.part("sockets")
den = r.part("den_rug")
RX, RZ, RW, RD = -4.95, 4.1, 2.7, 3.3
hue = ("#8a7a4a", "#e6d9b8", "#3a3d36", "#c2a25a")
wave = lambda z: 1.1 * math.sin(z * 1.9)
side = lambda x: .012 + .003 * math.sin(x * 9)
edge_l = lambda z: RX - RW / 2 + .04 * math.sin(z * 2.6)
edge_r = lambda z: RX + RW / 2 + .04 * math.sin(z * 2.6)
cloth_y = lambda x, z: .013 + .0025 * math.sin(x * 3.1 + z * 2.3)
first = math.floor((RX - RW / 2) * 1.7 + 1.1 * -1 + 30) - 1
for k in range(first, first + 12):
    def band(u, v, k=k):
        z = RZ + (v - .5) * RD
        x = (k + u - 30 - wave(z)) / 1.7
        x = max(edge_l(z), min(edge_r(z), x))
        return (x, cloth_y(x, z), z)
    spans = [band(1, v / 40)[0] - band(0, v / 40)[0] for v in range(41)]
    if max(spans) > .002:
        den.sheet(band, 4, 40, "rug", colour=hue[k % 4])
round_rug = [(edge_l(RZ + (v / 24 - .5) * RD), RZ + (v / 24 - .5) * RD) for v in range(25)][::-1]
round_rug += [(edge_r(RZ + (v / 24 - .5) * RD), RZ + (v / 24 - .5) * RD) for v in range(25)]
sweep(den, round_rug, [(.012, .0125), (.004, .0185), (-.014, .0185), (-.022, .012), (-.022, 0)], "mustard", closed=True, colour="#cdbb92")

so = r.part("sofa", (-5.6, 0, 2.95), (0, 12, 0), solid=True, lm=0)
for x in (-.86, .86):
    for z in (-.30, .30):
        so.tube([(x * 1.02, 0, z * 1.12), (x * .97, .165, z)], [.014, .022], "veneer", seg=12)
bar(so, (1.84, .035, .06), (0, .165, .30), "veneer")
bar(so, (1.84, .035, .06), (0, .165, -.30), "veneer")
pad(so, (1.80, .17, .80), (0, .262, .0), r_=.03, puff=(0, 0, .006), n=2, pipe=.005)
for s in (-1, 1):
    pad(so, (.17, .43, .85), (s * .925, .392, .0), r_=.07, puff=(.008, .012, .01), n=4, rot=(0, 0, -s * 3))
    pad(so, (.81, .15, .66), (s * .409, .413, .085), r_=.045, puff=(.004, .022, .012), n=5, pipe=.006, dent=.012, rot=(0, s * .4, 0))
    pad(so, (.80, .42, .17), (s * .409, .675, -.215), r_=.06, puff=(.004, .012, .03), n=5, pipe=.006, rot=(-13, 0, s * 1.2))
pad(so, (1.70, .60, .15), (0, .555, -.345), r_=.05, puff=(0, .008, .01), n=3, rot=(-7, 0, 0))
pillow(so, .42, (.60, .665, -.02), (-30, -14, 8), "mustard", chop=.10)


OVER = [(-.083, .500), (-.086, .55), (-.076, .594), (-.045, .617), (0, .621), (.046, .618), (.083, .594), (.098, .55), (.106, .46), (.111, .37), (.115, .27)]


def throw(u, v):
    """A blanket over the arm, further down on the outside than the in."""
    i = min(len(OVER) - 2, int(u * (len(OVER) - 1)))
    t = u * (len(OVER) - 1) - i
    x, y = (a + (b - a) * t for a, b in zip(OVER[i], OVER[i + 1]))
    hang = max(0, u - .6) / .4
    x += hang * (.010 + .010 * math.sin(v * 24 + 1.5 * u))
    return (.925 + x, y + .014 * hang * math.sin(v * 9), .07 + (v - .5) * (.44 + .05 * hang))


leaf(so, throw, 20, 24, "soft", .007, colour="#8fa197")
for v in range(27):
    q = Vector(throw(1, v / 26))
    so.tube([q + Vector((.0, .004, 0)), q + Vector((.002, -.035, .004 * math.sin(v * 5)))], [.003, .0045], "soft", seg=5, colour="#c9cdbb")


seat_at = place((-5.6, 0, 2.95), (0, 12, 0))
for x in (-.45, .45):
    r.spot("seat", tuple(seat_at @ Vector((x, .46, .02))), (0, 12, 0), name="sofa")

tv = r.part("tv_stand", (-5.2, 0, 5.75), (0, 188, 0), solid=True)
W, D = 1.15, .46
bar(tv, (W, .024, D), (0, .43, 0), "veneer", bevel=.004)
bar(tv, (W, .024, D), (0, .16, 0), "veneer", bevel=.004)
for s in (-1, 1):
    bar(tv, (.024, .246, D), (s * (W / 2 - .012), .295, 0), "veneer", bevel=.003)
    for z in (-1, 1):
        tv.tube([(s * (W / 2 - .05), 0, z * (D / 2 - .035)), (s * (W / 2 - .09), .15, z * (D / 2 - .08))], [.010, .017], "carbon", seg=12)
bar(tv, (.024, .246, D - .02), (.16, .295, 0), "veneer", bevel=.003)
bar(tv, (W - .05, .246, .006), (0, .295, -D / 2 + .008), "veneer", bevel=0)
# What plays the tapes, and the tapes.
bar(tv, (.44, .085, .30), (-.16, .218, .04), "carbon", bevel=.006)
bar(tv, (.20, .024, .004), (-.23, .232, .1915), "putty", bevel=.001)
bar(tv, (.09, .016, .002), (-.02, .236, .191), "screen_glow", bevel=0)
for k in range(5):
    bar(tv, (.012, .007, .004), (-.055 + .018 * k, .200, .1915), "key", bevel=.001)
for x in (-.33, .01):
    for z in (-.08, .15):
        tv.cyl(.012, .005, (x, .1715, z), "carbon", seg=10)
x = .20
for k in range(9):
    w = .026
    bar(tv, (w, .19, .105), (x + w / 2, .172 + .095, .10), "book", bevel=.002, colour=dice.choice(("#2c2f2d", "#d8cfb6", "#7a4a34", "#4d5b52", "#c2a25a")))
    bar(tv, (w - .008, .13, .003), (x + w / 2, .272, .153), "key", bevel=0)
    x += w + .001
# The set: a cabinet, a mask round the glass, a panel of knobs, and a hump behind for the tube.
CW, CH, CY = .82, .56, .765
bar(tv, (CW, CH, .34), (0, CY, .03), "veneer", bevel=.018, segments=3)
bar(tv, (CW - .05, CH - .05, .02), (0, CY, .205), "carbon", bevel=.006)
bar(tv, (CW - .10, CH - .10, .08), (0, CY, -.17), "carbon", bevel=.02)
bar(tv, (.46, .36, .14), (-.06, CY, -.26), "carbon", bevel=.05, segments=2)
for k in range(7):
    bar(tv, (.40, .008, .004), (-.06, CY - .10 + .034 * k, -.331), "void", bevel=0)
for x in (-.32, .32):
    for z in (-.1, .15):
        tv.cyl(.016, .045, (x, .442, z), "carbon", seg=12)
SX, SY, SW, SH = .085, CY, .53, .41


def rounded(w, h_, q, n=5, x=0, y=0):
    """A rectangle with its corners off, going round to the left."""
    out = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((x + cx * (w / 2 - q) + math.cos(a) * q, y + cy * (h_ / 2 - q) + math.sin(a) * q))
    return out


mask = [(.028, .210), (.020, .2145), (-.004, .228), (-.024, .226), (-.030, .213)]
sweep(tv, rounded(SW, SH, .05, 5, SX, SY), mask, "putty", closed=True, wall=True)
bar(tv, (.135, .49, .012), (-.300, CY, .218), "putty", bevel=.004)
for k in range(2):
    tv.lathe([(.034, 0), (.034, .004), (.0, .004)], (-.300, CY + .165 - .105 * k, .224), "carbon", 24, (90, 0, 0))
    for i in range(12):
        a = math.radians(30 * i)
        bar(tv, (.0016, .006, .001), (-.300 + math.sin(a) * .030, CY + .165 - .105 * k + math.cos(a) * .030, .2292), "key", (0, 0, -30 * i), 0)
tv.lathe([(.020, 0), (.018, .020), (.014, .023), (0, .023)], (-.300, CY + .165, .228), "brass_dull", 20, (90, 0, 0))
bar(tv, (.004, .016, .004), (-.300, CY + .173, .252), "carbon", bevel=0)
for k in range(9):
    bar(tv, (.10, .004, .003), (-.300, CY - .115 - .013 * k, .225), "carbon", bevel=0)
tv.lathe([(.055, 0), (.052, .018), (.03, .034), (0, .038)], (-.04, CY + CH / 2, -.02), "carbon", 24)
for s, x, y, z in ((-1, -.34, 1.60, -.07), (1, .25, 1.54, .0)):
    a, b = Vector((-.04 + s * .014, CY + CH / 2 + .03, -.02)), Vector((x, y, z))
    tv.tube([a, a.lerp(b, .5)], .0035, "steel", seg=8)
    tv.tube([a.lerp(b, .5), b], .0022, "steel", seg=8)
    tv.ball(.007, tuple(b), "steel", seg=10)
scr = place((-5.2, 0, 5.75), (0, 188, 0))


def glass(z, w=SW, h_=SH, bulge=.020):
    """The front of a picture tube: a little of a ball."""
    return lambda u, v: ((.5 - u) * w, (v - .5) * h_, z + bulge * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2))


at = tuple(scr @ Vector((SX, SY, .2165)))
r.part("tv_dark", at, (0, 188, 0), loose=True, shatter=dict(of="glass", broken="tv_broken", mends=600, count=40, open=True)).sheet(glass(0), 10, 8, "screen_dark", uv_scale=(1, 1))
# Put a foot through it and there is nothing in there. The nothing is in front of the snow, which would otherwise go on.
tb = r.part("tv_broken", at, (0, 188, 0), loose=True)
tb.sheet(glass(.0058), 4, 4, "void", uv_scale=(1, 1))
jagged(tb, rounded(SW - .016, SH - .016, .05, 3, 0, 0), lambda x, y, z: (x, y, .0100 + .020 * (1 - (2 * x / SW) ** 2) * (1 - (2 * y / SH) ** 2) + z), step=.075, deep=.085, thick=.0015)
strewn(tb, [(fate.uniform(-.34, .30), .0185 - SY, .33 + abs(fate.gauss(0, .16))) for _ in range(6)], .038)
r.part("tv_snow", at, (0, 188, 0), loose=True).sheet(glass(.0022), 10, 8, "static", uv_scale=(1, 1))
knob = r.part("tv_knob", tuple(scr @ Vector((-.300, CY + .06, .227))), (0, 188, 0), loose=True, toggle=dict(shows=["tv_snow"], on=True, everyone=True, text="Television"))
knob.lathe([(.021, 0), (.020, .018), (.016, .024), (0, .024)], (0, 0, 0), "brass_dull", 24, (90, 0, 0))
bar(knob, (.005, .034, .010), (0, 0, .027), "brass_dull", bevel=.002)
r.light(tuple(scr @ Vector((0, .8, .5))), "#cfe0ea", .8, 3.5, bulb=.2)
x, z, yaw = wall_at((one[2], one[3]), (-2.0, 7.4))
back = scr @ Vector((-.2, .62, -.325))
# A socket let into the floor, since no wall is near.
box_ = scr @ Vector((.25, 0, -.62))
wires.lathe([(.055, 0), (.053, .004), (.046, .006), (0, .006)], (box_.x, 0, box_.z), "brass_dull", 28)
bar(wires, (.028, .024, .028), (box_.x, .017, box_.z), "carbon", (0, 188, 0), .005)
flex(wires, [tuple(back + Vector((0, 0, -.006))), tuple(scr @ Vector((-.2, .30, -.40))), tuple(scr @ Vector((-.12, .006, -.46))), tuple(scr @ Vector((.05, .006, -.55))), tuple(scr @ Vector((.18, .010, -.60))), (box_.x, .028, box_.z)])

lamp = r.part("floor_lamp", (-4.1, 0, 2.6), solid=True, lm=0, lamp=dict(bulb="bulb_warm", light=dict(colour="#ffc37a", power=5, reach=5, at=[0, 1.35, 0], bulb=.16)))
lamp.lathe([(.145, 0), (.15, .006), (.148, .014), (.06, .026), (.02, .034), (.014, .05)], (0, 0, 0), "carbon", 32)
lamp.tube([(0, .03, 0), (0, 1.30, 0)], .009, "carbon", seg=12)
for y in (.55, 1.0):
    lamp.lathe([(.009, 0), (.013, .004), (.013, .016), (.009, .02)], (0, y, 0), "brass_dull", 16, caps=False)
lamp.lathe([(.010, 0), (.018, .006), (.018, .055), (.014, .062)], (0, 1.285, 0), "brass_dull", 20)
lamp.lathe([(.013, 0), (.016, .012), (.031, .045), (.034, .066), (.027, .088), (.012, .100), (0, .103)], (0, 1.345, 0), "bulb_warm", 20)
SHADE = [(.200, 1.30), (.1240, 1.57)]
lamp.lathe([(q, y) for q, y in SHADE], (0, 0, 0), "shade", 40, caps=False)
lamp.lathe([(q - .003, y) for q, y in SHADE[::-1]], (0, 0, 0), "shade", 40, caps=False)
for (q, y) in SHADE:
    hoop(lamp, [(math.cos(a) * (q - .0015), y, math.sin(a) * (q - .0015)) for a in (i / 40 * 2 * math.pi for i in range(40))], .0035, "mustard", 6)
for a in (0, 120, 240):
    a = math.radians(a)
    lamp.tube([(math.cos(a) * .126, 1.553, math.sin(a) * .126), (math.cos(a) * .012, 1.553, math.sin(a) * .012)], .0018, "brass_dull", seg=6)
hoop(lamp, [(math.cos(a) * .012, 1.553, math.sin(a) * .012) for a in (i / 12 * 2 * math.pi for i in range(12))], .002, "brass_dull", 6)
for s in (-1, 1):
    lamp.curve([(s * .014, 1.335, 0), (s * .050, 1.40, 0), (s * .036, 1.50, 0), (s * .012, 1.553, 0)], .0016, "brass_dull", seg=6, steps=4)
lamp.tube([(.02, 1.31, 0), (.034, 1.31, 0)], .003, "brass_dull", seg=8)
x, z, yaw = wall_at((plan[7], plan[8]), (-4.5, .7))
end = outlet(wires, x, z, yaw, plug=True)
m = place((x, 0, z), (0, yaw, 0))
flex(wires, [tuple(end), tuple(m @ Vector((0, .20, .075))), tuple(m @ Vector((.02, .006, .10))), (-4.35, .005, 1.35), (-4.02, .005, 1.95), (-4.1, .007, 2.455)])


# A desk, against the wall, with its drawers on the left hand.
x, z, dy = wall_at(west, (-7.3, 7.6), .43)
desk_at = place((x, 0, z), (0, dy, 0))
dk = r.part("desk", (x, 0, z), (0, dy, 0), solid=True)
bar(dk, (1.56, .032, .74), (0, .724, 0), "veneer", bevel=.006, segments=2)
bar(dk, (.03, .69, .66), (-.74, .363, -.01), "veneer", bevel=.003)
bar(dk, (1.05, .34, .018), (-.20, .53, -.30), "veneer", bevel=.002)
for s in (-1, 1):
    bar(dk, (.02, .66, .66), (.53 + s * .20, .378, -.01), "veneer", bevel=.002)
bar(dk, (.384, .66, .012), (.53, .378, -.33), "veneer", bevel=0)
bar(dk, (.379, .60, .010), (.53, .400, .300), "void", bevel=0)
bar(dk, (.378, .04, .60), (.53, .070, -.02), "carbon", bevel=0)
for k, (y, h_) in enumerate(((.625, .14), (.475, .14), (.250, .29))):
    bar(dk, (.374, h_, .018), (.53, y, .318), "veneer", bevel=.003, grain=0)
    for s in (-1, 1):
        dk.cyl(.004, .022, (.53 + s * .05, y + h_ * .18, .326), "brass_dull", seg=10, rot=(90, 0, 0))
    bar(dk, (.13, .010, .008), (.53, y + h_ * .18, .350), "brass_dull", bevel=.003)
for a, b in ((-.74, .30), (-.74, -.31), (.36, .30), (.70, .30), (.36, -.31), (.70, -.31)):
    dk.cyl(.012, .049 if a > 0 else .019, (a, 0, b), "carbon", seg=12)
# The computer. It has been waiting for somebody to press a key.
CX, TOP = -.20, .740
bar(dk, (.42, .115, .40), (CX, TOP + .067, -.12), "putty", bevel=.008, segments=2)
for a in (-.17, .17):
    for b in (-.28, .04):
        dk.cyl(.012, .010, (CX + a, TOP, b), "carbon", seg=10)
bar(dk, (.40, .004, .003), (CX, TOP + .047, .0805), "carbon", bevel=0)
bar(dk, (.105, .034, .004), (CX - .12, TOP + .090, .081), "key", bevel=.002)
bar(dk, (.088, .005, .003), (CX - .12, TOP + .094, .0835), "void", bevel=0)
bar(dk, (.014, .007, .008), (CX - .085, TOP + .081, .085), "putty", bevel=.001)
for k in range(9):
    bar(dk, (.10, .003, .002), (CX + .13, TOP + .062 + .008 * k, .0805), "void", bevel=0)
bar(dk, (.020, .012, .006), (CX + .02, TOP + .088, .082), "key", bevel=.002)
bar(dk, (.005, .005, .003), (CX + .05, TOP + .088, .081), "screen_glow", bevel=0)
dk.lathe([(.105, 0), (.105, .010), (.085, .016), (.055, .026), (.052, .038)], (CX, TOP + .1235, -.03), "putty", 32)
MY = TOP + .125 + .034 + .165
bar(dk, (.40, .33, .10), (CX, MY, .010), "putty", bevel=.016, segments=2)
bar(dk, (.37, .26, .30), (CX, MY - .004, -.165), "putty", (-90, 0, 0), .012, taper=.58)
for k in range(8):
    bar(dk, (.20, .003, .008), (CX, MY + .146 - .2423 * (.035 + .018 * k), -.07 - .018 * k), "void", (-13.6, 0, 0), 0)
sweep(dk, rounded(.305, .225, .022, 4, CX, MY + .012), [(.013, .057), (.006, .066), (-.014, .066), (-.018, .056)], "putty", closed=True, wall=True)
dk.sheet(lambda u, v: (CX + (.5 - u) * .30, MY + .012 + (v - .5) * .22, .0612 + .009 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)), 8, 6, "screen_dark")
for k, w in enumerate((.11, .17, .06, .19, .14, .09)):
    x0, y = CX + .118, MY + .092 - .024 * k
    lift = lambda x, y: .0628 + .009 * (1 - ((x - CX) / .15) ** 2) * (1 - ((y - MY - .012) / .11) ** 2)
    n = max(2, round(w / .022))
    for i in range(n):
        if (i * 7 + k * 3) % 5 == 4:
            continue
        a, b = x0 - w * i / n, x0 - w * (i + .8) / n
        skin(dk, [([(b, y - .005, lift(b, y - .005)), (a, y - .005, lift(a, y - .005)), (a, y + .005, lift(a, y + .005)), (b, y + .005, lift(b, y + .005))], None)], "screen_glow")
bar(dk, (.008, .008, .002), (CX - .12, MY - .125, .061), "screen_glow", bevel=0)
bar(dk, (.030, .007, .004), (CX + .12, MY - .125, .061), "key", bevel=.001)
kb = place((CX, TOP + .016, .245), (5, 0, 0))
bar(dk, (.44, .020, .155), tuple(kb @ Vector((0, .002, 0))), "putty", (5, 0, 0), bevel=.006, segments=2)
bar(dk, (.40, .012, .012), (CX, TOP + .006, .175), "carbon", bevel=0)
bar(dk, (.40, .008, .012), (CX, TOP + .004, .312), "carbon", bevel=0)
for row, (n, shift) in enumerate(((14, 0), (14, .005), (13, .009), (12, .014), (7, 0))):
    z = -.052 + .026 * row
    left_ = .205
    if row == 4:
        sizes = [.028, .022, .028, .150, .028, .022, .028]
    else:
        sizes = [.0205] * n
        sizes[0] = .0205 + shift
        sizes[-1] = .325 - sum(sizes[:-1]) - .0025 * (n - 1)
    x = left_
    for i, w in enumerate(sizes):
        bar(dk, (w, .010, .0215), tuple(kb @ Vector((x - w / 2, .0165, z))), "key" if 0 < i < len(sizes) - 1 else "ecru_wall", (5, 0, 0), bevel=0, taper=.80 if w < .06 else .96)
        x -= w + .0025
for row in range(5):
    for i in range(3):
        bar(dk, (.0205, .010, .0215), tuple(kb @ Vector((-.150 - .0235 * i, .0165, -.052 + .026 * row))), "key", (5, 0, 0), bevel=0, taper=.80)
flex(dk, [(CX + .05, TOP + .012, .172), (CX + .06, TOP + .006, .15), (CX + .235, TOP + .006, .12), (CX + .24, TOP + .006, -.2), (CX + .15, TOP + .04, -.33)], .003, "key")
bar(dk, (.21, .003, .18), (-.545, TOP + .0015, .22), "carbon", (0, 4, 0), .001)
pad(dk, (.058, .030, .096), (-.54, TOP + .018, .22), "putty", (0, 8, 0), r_=.013, puff=(0, .006, 0), n=3)
bar(dk, (.0015, .002, .036), (-.545, TOP + .037, .195), "void", (8, 8, 0), 0)
flex(dk, [(-.533, TOP + .016, .174), (-.52, TOP + .006, .13), (-.46, TOP + .005, -.02), (-.46, TOP + .005, -.25), (CX - .13, TOP + .04, -.33)], .0025, "key")
x, z, yaw = wall_at(west, (-7.8, 8.1))
end = desk_at.inverted() @ outlet(wires, x, z, yaw, plug=True)
flex(dk, [(CX - .05, TOP + .06, -.322), (CX - .04, TOP + .02, -.385), (CX - .02, .60, -.40), (-.24, .42, -.40), tuple(end)], .0035)


def book(p, at, size, colour, rot=(0, 0, 0)):
    """Boards, a spine, and pages a little smaller. It stands with its spine to +z; size is (thick, tall, deep)."""
    w, h_, d = size
    m = place(at, rot)
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    c = .0025
    for s in (-1, 1):
        bar(p, (c, h_, d), q(s * (w - c) / 2, h_ / 2, 0), "book", rot, 0, colour=colour)
    bar(p, (w, h_, c * 1.4), q(0, h_ / 2, d / 2 + c * .4), "book", rot, .001, colour=colour)
    bar(p, (w - 2 * c, h_ - .008, d - .006), q(0, h_ / 2, -.002), "stock", rot, 0, colour="#efe6cf")
    for y in (.16, .80):
        bar(p, (w + .0006, .004, c), q(0, h_ * y, d / 2 + c * 1.25), "book", rot, 0, colour="#d8c07a")


x = .62
for k in range(7):
    w = dice.uniform(.020, .042)
    lean_ = 12 if k == 6 else 0
    h_ = dice.uniform(.19, .255)
    x -= w / 2
    book(dk, (x - (.052 if lean_ else 0), TOP + (w / 2 * math.sin(math.radians(lean_)) if lean_ else 0), -.20), (w, h_, dice.uniform(.13, .17)), dice.choice(("#8e3b36", "#c9a24b", "#2f5d73", "#4f6f4a", "#6b4a6e", "#c4703f", "#1f2f46")), (0, 0, -lean_))
    x -= w / 2 + .001
bar(dk, (.004, .15, .12), (.624, TOP + .075, -.20), "carbon", bevel=.001)
bar(dk, (.10, .003, .12), (.674, TOP + .0015, -.20), "carbon", bevel=.001)


def cup(p, at, mat, drink="ink", yaw=0, h=.092, q=.041):
    """A mug with walls, a foot, and a handle a finger fits."""
    m = place(at, (0, yaw, 0))
    p.lathe([(q * .70, 0), (q * .74, .003), (q * .92, .008), (q, .022), (q, h - .002), (q * .985, h), (q * .93, h), (q * .915, h - .003), (q * .90, h * .5)], at, mat, 28)
    p.lathe([(q * .92, h * .80), (0, h * .80)], at, drink, 28, caps=False)
    p.curve([tuple(m @ Vector(v)) for v in ((0, h * .82, q * .96), (0, h * .86, q * 1.35), (0, h * .70, q * 1.78), (0, h * .42, q * 1.68), (0, h * .24, q * 1.2), (0, h * .22, q * .94))], .0052, mat, seg=8, steps=4)


cup(dk, (.18, TOP, .16), "mustard", yaw=60)
for k in range(5):
    bar(dk, (.21, .0012, .297), (.40, TOP + .0007 + .0013 * k, .08), "key" if k % 2 else "white", (0, 6 + 4 * k, 0), 0)
bar(dk, (.0075, .0075, .15), (.40, TOP + .0112, .10), "mustard", (0, 38, 0), .002)

# A candle in a jar, against the smell of the carpet. Nobody has ever seen it lit, and nobody has ever seen it out.
jar = tuple(desk_at @ Vector((.105, TOP + .0003, -.20)))
cn = r.part("candle_jar", jar, (0, dy, 0), grab=dict(name="Candle", mass=.3, tags_out=["Fire", "Hot"], tip=[0, .092, 0], radius=.04, sounds=["tink_0", "tink_1"], home_after=90))
cn.lathe([(0, .003), (.030, 0), (.0345, .004), (.036, .012), (.036, .080), (.0342, .0805), (.0335, .012), (0, .008)], (0, 0, 0), "glass_clear", 18, caps=False)
cn.lathe([(.0308, .0115), (.0308, .046), (.026, .0430), (0, .0425)], (0, 0, 0), "key", 18, caps=False)
cn.tube([(0, .042, 0), (.001, .050, 0), (.0025, .056, .0005)], .0011, "void", seg=3)
cn.lathe([(0, .0510), (.0040, .0555), (.0062, .0640), (.0052, .0740), (.0027, .0860), (.0009, .0950), (0, .0985)], (.0015, 0, 0), "wick", 8, caps=False)
# What one blows the crumbs out of a keyboard with. Upside down it comes out as frost.
du = r.part("duster", tuple(desk_at @ Vector((-.585, TOP + .0003, -.20))), (0, dy + 28, 0), smooth_angle=50,
            grab=dict(name="Compressed air", mass=.4, tags_out=["Cold", "Freezer"], tip=[0, .208, .085], radius=.05, sounds=["metal_1"], volume=.3, home_after=90))
du.lathe([(.030, 0), (.0325, .002), (.0325, .006), (.0318, .0075), (.0318, .060), (.0318, .0602), (.0318, .160), (.0325, .162), (.0325, .165), (.022, .177), (.0165, .184), (0, .184)], (0, 0, 0), "stock", 18, caps=False,
         colour=lambda c: "#c9ccca" if c.y < .007 or c.y > .1605 else "#2d6f86" if c.y < .0601 else "#e6e4da")
du.lathe([(.0130, .184), (.0118, .203), (.0100, .206), (0, .206)], (0, 0, 0), "carbon", 12, caps=False)
bar(du, (.012, .012, .020), (0, .200, .012), "carbon", bevel=0)
bar(du, (.010, .0035, .034), (0, .2085, -.006), "carbon", (-14, 0, 0), 0)
du.tube([(0, .2005, .020), (0, .2015, .060), (0, .2005, .105)], .0014, "signal_red", seg=5)

# The chair that goes with it: five feet on castors, a column, a seat and a back on a sprung arm.
dc = r.part("desk_chair", (-6.42, 0, 7.45), (0, 268, 0), solid=True)
for k in range(5):
    a = math.radians(72 * k + 20)
    way = Vector((math.sin(a), 0, math.cos(a)))
    dc.tube([way * .03 + Vector((0, .115, 0)), way * .16 + Vector((0, .105, 0)), way * .285 + Vector((0, .078, 0))], [.022, .018, .013], "carbon", seg=10)
    dc.cyl(.006, .03, tuple(way * .275 + Vector((0, .052, 0))), "steel", seg=8)
    c = place(tuple(way * .285 + Vector((0, .026, 0))), (0, 72 * k + 50 + 40 * (k % 3), 0))
    for s in (-1, 1):
        ax = c @ Vector((s * .006 if s > 0 else -.022, 0, 0))
        dc.lathe([(.018, 0), (.026, .003), (.026, .013), (.018, .016)], tuple(ax), "carbon", 16, (0, 72 * k + 50 + 40 * (k % 3), -90))
    bar(dc, (.040, .018, .034), tuple(c @ Vector((0, .024, .002))), "carbon", (0, 72 * k + 50 + 40 * (k % 3), 0), .006)
dc.lathe([(.030, .095), (.030, .20), (.024, .205), (.024, .30), (.015, .302), (.015, .40)], (0, 0, 0), "carbon", 20)
bar(dc, (.22, .03, .24), (0, .405, -.01), "carbon", bevel=.008)
dc.tube([(.10, .40, .02), (.225, .395, .03)], .005, "steel", seg=8)
dc.ball(.012, (.232, .395, .03), "carbon", seg=12)
pad(dc, (.47, .075, .45), (0, .452, 0), r_=.035, puff=(.006, .012, .012), n=5, pipe=.005, dent=.012)
dc.curve([(0, .405, -.10), (0, .41, -.24), (0, .50, -.285), (0, .70, -.275)], [.014, .014, .012, .010], "carbon", seg=10)
pad(dc, (.40, .30, .065), (0, .80, -.245), r_=.03, puff=(.004, .01, .014), n=5, pipe=.005, rot=(-6, 0, 0))
r.spot("seat", (-6.42, .47, 7.45), (0, 268, 0), name="desk_chair")
r.light((-7.02, 1.10, 7.74), "#69c795", .22, 1.8, bulb=.12)


def beanbag(p, mat, size=1.0, yaw=0, seam=.0055):
    """Six gores and a cap, slumped, with a hollow where somebody sits facing the way yaw points."""
    line = [(0, 0), (.30, 0), (.44, .035), (.53, .13), (.535, .24), (.47, .36), (.37, .47), (.26, .56), (.15, .62), (.06, .645), (0, .648)]
    pts = []
    for i in range(len(line) - 1):
        a, b, c, d = (Vector(line[max(0, min(len(line) - 1, k))]) for k in (i - 1, i, i + 1, i + 2))
        for t in ((0, .5) if i else (0,)):
            pts.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    pts.append(line[-1])
    n, w = 48, math.radians(yaw)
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
        return v * size
    faces = [([at_(i, k), at_(i + 1, k), at_(i + 1, k + 1), at_(i, k + 1)], None) for i in range(n) for k in range(len(pts) - 1)]
    skin(p, faces, mat, smooth=True)
    for g in range(6):
        p.tube([at_(g * 8, k) * 1.0 for k in range(3, len(pts) - 2)], seam, mat, seg=5)
    p.lathe([(.026, 0), (.024, .008), (0, .011)], tuple(at_(0, len(pts) - 1) - Vector((0, .005, 0))), mat, 18)


for (x, z, c, y) in ((-3.4, 6.7, "mustard", 210),):
    b = r.part("beanbag", (x, 0, z), solid=True, lm=0, touch=dict(sounds=["cloth_1"], volume=.25))
    beanbag(b, c, .95, y)
    r.spot("seat", (x, .33, z), (0, y, 0), name="beanbag", lie=True)


# -- the parts nobody does ---------------------------------------------------------------------------------------
def stacker(p, at, yaw, cloth="mustard", n=1):
    """The chair of every waiting room: two bent tubes a side, a seat and a back. You sit facing yaw."""
    m = place(at, (0, yaw, 0))
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    for s in (-1, 1):
        p.curve([q(s * .222, .008, -.255), q(s * .205, .40, -.185), q(s * .200, .60, -.205), q(s * .195, .86, -.262)], .011, "carbon", seg=8, steps=2 + (n > 1))
        p.curve([q(s * .222, .008, .235), q(s * .212, .36, .198), q(s * .206, .413, .165), q(s * .204, .420, .10), q(s * .204, .420, -.19)], .011, "carbon", seg=8, steps=2 + (n > 1))
        for z in (-.257, .236):
            p.lathe([(.013, 0), (.0155, .004), (.0145, .026), (.011, .028)], q(s * .222, 0, z), "void", 10)
    p.tube([q(-.204, .418, -.12), q(.204, .418, -.12)], .009, "carbon", seg=8)
    p.tube([q(-.204, .418, .10), q(.204, .418, .10)], .009, "carbon", seg=8)
    pad(p, (.45, .045, .42), q(0, .4525, .015), cloth, (0, yaw, 0), r_=.02, puff=(0, .010, .004), n=n)
    m2 = m @ place((0, .745, -.216), (-13, 0, 0))
    pad(p, (.395, .24, .034), tuple(m2.translation), cloth, (-13, yaw, 0), r_=.016, puff=(0, .004, .006), n=n)


ch = r.part("waiting", solid=True)
for i in range(9):
    z = 5.6 + i * .56
    if i in (4,):
        continue
    x, z, yaw = wall_at(east, (7.4, z), .34)
    yaw += dice.uniform(-3, 3)
    stacker(ch, (x, 0, z), yaw)
    if i % 3 == 0:
        r.spot("seat", (x, .47, z), (0, yaw, 0), name="waiting")
x, z, yaw = wall_at((hatch_back[1], hatch_back[0]), (2.75, 10.2), .34)
stacker(ch, (x, 0, z), yaw + 5, "olive", 1)
pile_ = r.part("stack", solid=True)
for i in range(6):
    stacker(pile_, (-6.95 + .036 * i, .070 * i, 14.7), 90 + (i % 3 - 1) * .5)

cab = r.part("cabinets", solid=True)
for i in range(4):
    x, z, yaw = wall_at(north, (-.55 - (0, .50, 1.05, 1.60)[i], 19.5), .335 + (0, 0, .03, 0)[i])
    yaw += (0, 0, 7, 0)[i]
    m = place((x, 0, z), (0, yaw, 0))
    n = 4 if i != 2 else 3
    top = .05 + .315 * n + .015
    q = lambda a, b, c: tuple(m @ Vector((a, b, c)))
    for s in (-1, 1):
        bar(cab, (.014, top - .04, .58), q(s * .228, .04 + (top - .04) / 2, -.01), "putty", (0, yaw, 0), .002)
    bar(cab, (.476, .014, .606), q(0, top, 0), "putty", (0, yaw, 0), .004)
    bar(cab, (.442, top - .05, .006), q(0, .04 + (top - .04) / 2, -.297), "putty", (0, yaw, 0), 0)
    bar(cab, (.44, .05, .54), q(0, .025, -.02), "carbon", (0, yaw, 0), 0)
    for k in range(n):
        y, out = .05 + .315 * k + .155, .33 if (i, k) == (1, 3) else 0
        bar(cab, (.436, .302, .020), q(0, y, .280 + out), "putty", (0, yaw, 0), .004, 2)
        bar(cab, (.13, .024, .003), q(0, y + .045, .2915 + out), "carbon", (0, yaw, 0), 0)
        for s in (-1, 1):
            bar(cab, (.010, .012, .024), q(s * .058, y + .045, .300 + out), "steel", (0, yaw, 0), .002)
        bar(cab, (.128, .014, .007), q(0, y + .047, .314 + out), "steel", (0, yaw, 0), .003)
        bar(cab, (.075, .040, .003), q(0, y + .100, .2915 + out), "steel", (0, yaw, 0), .001)
        bar(cab, (.065, .030, .002), q(0, y + .100, .2938 + out), "white", (0, yaw, 0), 0)
        if out:
            for s in (-1, 1):
                bar(cab, (.006, .20, .56), q(s * .20, y - .03, out - .008), "putty", (0, yaw, 0), 0)
                bar(cab, (.008, .02, .56), q(s * .212, y - .02, out - .02), "steel", (0, yaw, 0), 0)
            bar(cab, (.40, .006, .56), q(0, y - .13, out - .008), "putty", (0, yaw, 0), 0)
            for j in range(15):
                tall = .235 + dice.uniform(-.006, .012)
                bar(cab, (.36, tall, .004), q(dice.uniform(-.008, .008), y - .127 + tall / 2, .262 + out - .026 * j - .02), "stock", (dice.uniform(-5, 5), yaw, 0), 0,
                    colour=dice.choice(("#c9b27a", "#d9c795", "#b99a62", "#a9b59a")))
    cab.lathe([(.007, 0), (.007, .004), (0, .004)], q(.20, top - .035, .290 + (.33 if i == 1 else 0)), "steel", 12, (90, yaw, 0))
    if i == 0:
        # Somebody's box of things, never collected.
        t = place(q(0, top + .007, .02), (0, yaw + 12, 0))
        for s in (-1, 1):
            bar(cab, (.36, .24, .004), tuple(t @ Vector((0, .12, s * .15))), "stock", (0, yaw + 12, 0), 0, colour="#b08a58")
        for s in (-1, 1):
            bar(cab, (.004, .24, .296), tuple(t @ Vector((s * .178, .12, 0))), "stock", (0, yaw + 12, 0), 0, colour="#b08a58")
        bar(cab, (.35, .004, .29), tuple(t @ Vector((0, .003, 0))), "stock", (0, yaw + 12, 0), 0, colour="#96744a")
        book(cab, tuple(t @ Vector((-.10, .006, -.02))), (.03, .22, .15), "#2f5d73", (0, yaw + 12, 4))
        cab.ball(.055, tuple(t @ Vector((.02, .06, .03))), "rubber_pink", seg=20)
        cab.tube([t @ Vector((.10, .01, .05)), t @ Vector((.15, .36, .08))], .006, "veneer", seg=8)


# The hatch: a lining, a counter through it, a shutter half down, and a bell that nobody comes to.
def through(line, s, out, y=0):
    """A place on a wall's face, s along it and out from it."""
    x, z = on(line, s)
    d = (Vector(line[1]) - Vector(line[0])).normalized()
    return x - d.y * out, y, z + d.x * out


hw = r.part("hatch", solid=True)
s0, s1, y0, y1 = hatch
hx, hy, hz = through(hatch_run, (s0 + s1) / 2, -T_ / 2)
hyaw = wall_at(hatch_run, (hx, hz))[2]
H = place((hx, 0, hz), (0, hyaw, 0))
q = lambda x, y, z: tuple(H @ Vector((x, y, z)))
HW = s1 - s0
for s in (-1, 1):
    bar(hw, (.022, y1 - y0, T_ + .03), q(s * (HW / 2 - .011), (y0 + y1) / 2, 0), "trim", (0, hyaw, 0), .003)
bar(hw, (HW, .022, T_ + .03), q(0, y1 - .011, 0), "trim", (0, hyaw, 0), .003)
bar(hw, (HW + .16, .036, .56), q(0, y0 - .006, 0), "veneer", (0, hyaw, 0), .010, 3)
for z, turn_ in ((T_ / 2, 0), (-T_ / 2, 180)):
    sweep(hw, [(.004 - HW / 2, y0 + .008), (.004 - HW / 2, y1 - .004), (HW / 2 - .004, y1 - .004), (HW / 2 - .004, y0 + .008)], [(.060, 0), (.060, .010), (.048, .017), (.006, .017), (0, .012), (0, 0)], "trim", wall=True,
          at=q(0, 0, z), rot=(0, hyaw + turn_, 0))
    for s in (-.7, 0, .7):
        way = 1 if z > 0 else -1
        sweep_at = place(q(s, y0 - .024, z), (0, hyaw + turn_, 0))
        bar(hw, (.022, .13, .016), tuple(sweep_at @ Vector((0, -.065, .008))), "carbon", (0, hyaw + turn_, 0), .002)
        bar(hw, (.022, .010, .13), tuple(sweep_at @ Vector((0, -.005, .065))), "carbon", (0, hyaw + turn_, 0), .002)
        hw.tube([sweep_at @ Vector((0, -.115, .012)), sweep_at @ Vector((0, -.008, .115))], .006, "carbon", seg=8)
bar(hw, (HW - .052, .17, .15), q(0, y1 - .107, .0), "putty", (0, hyaw, 0), .012, 2)
for s in (-1, 1):
    bar(hw, (.03, y1 - y0 - .03, .035), q(s * (HW / 2 - .036), (y0 + y1) / 2 - .01, 0), "putty", (0, hyaw, 0), .003)
SLATS = 9
for k in range(SLATS):
    bar(hw, (HW - .08, .034, .010), q(0, y1 - .21 - .036 * k, 0), "key", (0, hyaw, 0), .004, 2)
low = y1 - .21 - .036 * SLATS
bar(hw, (HW - .08, .036 * SLATS + .03, .003), q(0, y1 - .19 - .018 * SLATS, 0), "key", (0, hyaw, 0), 0)
bar(hw, (HW - .078, .040, .022), q(0, low, 0), "putty", (0, hyaw, 0), .005, 2)
hw.tube([q(-.07, low, -.008), q(-.07, low, -.032), q(.07, low, -.032), q(.07, low, -.008)], .005, "steel", seg=8)
bell = r.part("desk_bell", q(.45, y0 + .012, -.19), touch=dict(sounds=["ding"], volume=.5, cooldown=.4), loose=True)
bell.lathe([(.042, 0), (.043, .004), (.036, .010), (.010, .012)], (0, 0, 0), "carbon", 28)
bell.lathe([(.040, .012), (.0400, .018), (.0385, .025), (.0350, .033), (.0295, .0395), (.022, .044), (.014, .0468), (.006, .048)], (0, 0, 0), "steel", 32)
bell.lathe([(.0385, .013), (.033, .033), (0, .045)][::-1], (0, 0, 0), "carbon", 28, caps=False)
bell.lathe([(.006, .046), (.006, .054), (.009, .055), (.009, .060), (0, .061)], (0, 0, 0), "steel", 16)
pap = place(q(-.40, y0 + .012, -.17), (0, hyaw + 9, 0))
bar(hw, (.22, .004, .31), tuple(pap @ Vector((0, .002, 0))), "veneer", (0, hyaw + 9, 0), .001, grain=2)
for k in range(2):
    bar(hw, (.205, .002, .285), tuple(pap @ Vector((.002 * k, .005 + .0019 * k, -.004))), "white" if k else "key", (0, hyaw + 9 + k, 0), 0)
bar(hw, (.10, .012, .022), tuple(pap @ Vector((0, .012, .143))), "steel", (0, hyaw + 9, 0), .004)
bar(hw, (.0075, .0075, .145), tuple(pap @ Vector((.02, .0118, -.03))), "carbon", (0, hyaw + 50, 0), .002)

# -- a club, with strips -------------------------------------------------------------------------------------------
# On the hatch's counter: three slices of toast 115 mm square, cut once from corner to corner, and too much chicken.
r.mat("lunch", "#ffffff", gloss=.30, wrap=.45)
plate_at = place(q(.06, y0 + .012, -.10), (0, hyaw + 180, 0))
pl = r.part("club_plate", tuple(plate_at @ Vector((0, 0, 0))), (0, hyaw + 180, 0), lm=0, smooth_angle=50)
pl.lathe([(.085, 0), (.088, .003), (.142, .016), (.146, .019), (.142, .020), (.092, .008), (0, .007)], (0, 0, 0), "white", 48, caps=False)
pl.lathe([(.024, 0), (.030, .026), (.032, .027), (.029, .027), (.027, .020), (0, .021)], (0, .0075, -.075), "lunch", 24, caps=False, colour=lambda co: "#d99a26" if (co.x ** 2 + (co.z + .075) ** 2) ** .5 < .0275 else "#f4efe2")
CLUB, TOAST = .081, .0120
PALE, DARK = (.90, .64, .27), (.71, .40, .11)


def crumbed(co):
    t = .5 + .5 * math.sin(co.x * 610 + co.z * 420 + co.y * 530)
    return "#" + "".join(f"{round(255 * (d + (l - d) * t)):02x}" for d, l in zip(DARK, PALE))


def club(p, bitten=False):
    """Half of one, lying down. The cut faces +z, and what is in it comes out there."""
    leg = lambda t: (t, -(CLUB - abs(t)))
    cut = [(-CLUB, 0), *([(.022, 0), (.016, -.013), (.028, -.023), (.022, -.034), leg(.040)] if bitten else [(CLUB, 0)]), (0, -CLUB)]
    ends = -CLUB, .040 if bitten else CLUB
    for k in range(3):
        y = .042 * k
        p.prism(cut, TOAST, (0, y, 0), "lunch", colour=("#e2b871", "#eccb8c", "#d9a75c")[k])
        for e in ends:
            s = math.copysign(.0035, e)
            a, b = leg(e), (0, -CLUB)
            p.prism([a, b, (b[0] + s * .3, b[1] - .0045), (a[0] + s, a[1] - .0035)], TOAST + .0012, (0, y - .0006, 0), "lunch", colour="#8f5423")
    for k in range(2):
        y = TOAST + .042 * k
        # A leaf, wider than the bread and never flat at the edge.
        edge = [(-CLUB - .004, .008), *((x * .001, .009 + .004 * math.sin(x * .55 + k)) for x in range(-72, 17 if bitten else 73, 8)), *([(.020, -.02), (.036, -.040)] if bitten else [(CLUB + .004, .006)]), (.004, -CLUB - .003), (-.004, -CLUB - .003)]
        p.prism(edge, .0022, (0, y + .0005, 0), "lunch", colour="#7fae3c" if k else "#93bd4b")
        for i, x in enumerate((-.051, -.0195, .0115, .0425)):
            if bitten and i > 1:
                continue
            back, out = -(CLUB - abs(x)) + .012, .010 + .009 * ((i * 2 + k) % 3) / 2
            steps = [back + (out - back) * j / 5 for j in range(6)]
            wob = lambda j, m: .0016 * math.sin(j * 2.3 + i * 1.7 + k * 2.9 + m)
            p.tube([(x + wob(j, 0), y + .0150 + wob(j, 2), z) for j, z in enumerate(steps)], [.0062, .0112, .0122, .0110, .0118, .0066], "lunch", seg=9,
                   colour=lambda co: crumbed(co))
        for x in ((-.030,) if bitten else (-.030, .028)):
            p.lathe([(.020, 0), (.0235, .0005), (.0235, .0028), (.020, .0033)], (x, y + .0265, -.013), "lunch", 20, colour="#c93a24")
    p.tube([(-.012, .060, -.030), (-.012, .128, -.030)], .0012, "lunch", seg=6, colour="#dcb67c")
    p.ball(.0085, (-.012, .116, -.030), "lunch", (1, 1.2, 1), seg=12, colour="#7c8b2e")


for i, a in enumerate((-45, 45)):
    tail = "" if i == 0 else "_2"
    lie_ = tuple(plate_at @ Vector((math.sin(math.radians(a)) * (CLUB + .010), .0100, math.cos(math.radians(a)) * (CLUB + .010))))
    turn_ = 0, hyaw + 180 + a, 0
    club(r.part("club", lie_, turn_, smooth_angle=40, edible=dict(stages=["club_bit" + tail, "club_pick" + tail], returns=30, name="Chicken strip club", bite="bite", crumbcolour="#d99a4e")))
    club(r.part("club_bit", lie_, turn_, smooth_angle=40, loose=True), True)
    left = r.part("club_pick", lie_, turn_, smooth_angle=40, loose=True)
    left.tube([(-.040, .0012, -.030), (.028, .0012, -.030)], .0012, "lunch", seg=6, colour="#dcb67c")
    left.prism([(-.030, -.046), (0, -.076), (.012, -.064), (.004, -.056), (-.004, -.060), (-.022, -.040)], .010, (0, 0, 0), "lunch", colour="#b9793a")

# Four minutes past four, as it was yesterday.
clock = r.part("clock", through((hatch_back[1], hatch_back[0]), 2.25, 0, 2.62), (0, wall_at((hatch_back[1], hatch_back[0]), (1, 10))[2], 0), touch=dict(sounds=["tink_1"], volume=.25))
clock.lathe([(.165, 0), (.168, .010), (.166, .032), (.158, .040), (.150, .036), (.148, .024)], (0, 0, 0), "carbon", 48, (90, 0, 0), caps=False)
clock.lathe([(.150, .024), (0, .024)], (0, 0, 0), "white", 48, (90, 0, 0), caps=False)
for k in range(60):
    a = math.radians(6 * k)
    big = k % 5 == 0
    bar(clock, (.006 if big else .0022, .022 if big else .009, .0012), (math.sin(a) * (.134 if big else .140), math.cos(a) * (.134 if big else .140), .0252), "carbon", (0, 0, -6 * k), 0)
for deg, long, wide, z in ((122, .078, .008, .028), (24, .118, .005, .031)):
    # Clockwise for somebody looking at it, whose right is the clock's left.
    a = math.radians(-deg)
    bar(clock, (wide, long, .0015), (math.sin(a) * long * .40, math.cos(a) * long * .40, z), "carbon", (0, 0, deg), .0004)
clock.lathe([(.008, .024), (.008, .034), (0, .035)], (0, 0, 0), "carbon", 16, (90, 0, 0))

# -- a machine that only sells the one thing, and it is almond water ---------------------------------------------
def tin(p, at=(0, 0, 0), empty=False, seg=20):
    """A drinks can: necked at both ends, a lid set down in its rim, a ring to pull."""
    band = [(.033, .024), (.0300, .040), (.0322, .052), (.0290, .066), (.033, .080)] if empty else [(.033, .024), (.033, .080)]
    fine = seg > 14
    p.lathe([(0, .0045), (.018, .004), (.0225, 0), (.0245, .0005), (.033, .011), (.033, .024)][0 if fine else 3:], at, "can", seg, caps=False)
    p.lathe(band, at, "mustard", seg, caps=False)
    p.lathe([(.033, .080), (.033, .104), (.0275, .1145), (.0272, .1175), (.0262, .1178), (.0252, .1150), (0, .1150)] if fine else [(.033, .080), (.033, .104), (.0272, .1165), (.0252, .1150), (0, .1150)], at, "can", seg, caps=False)
    if seg > 14:
        x, y, z = at
        if empty:
            p.lathe([(.0095, .1164), (0, .1165)], (x, y, z + .010), "void", 14, caps=False, scale=(1, 1, 1.1))
        hoop(p, [(x + math.cos(a) * .0068, y + .1172, z - .008 + math.sin(a) * .0095) for a in (i / 12 * 2 * math.pi for i in range(12))], .0011, "steel", 5)
        bar(p, (.008, .0012, .006), (x, y + .1168, z + .002), "steel", bevel=0)


x, z, yaw = wall_at(north, (1.35, 19.4), .42)
vm = place((x, 0, z), (0, yaw, 0))
v = r.part("machine", (x, 0, z), (0, yaw, 0), solid=True)
MW, MH, MD, B = 1.0, 1.90, .72, .035
F_ = MD / 2
for s in (-1, 1):
    bar(v, (B, MH, MD), (s * (MW / 2 - B / 2), B + MH / 2, 0), "carbon", bevel=.010, segments=2)
bar(v, (MW - .01, B, MD - .004), (0, MH + B / 2 - .003, 0), "carbon", bevel=.008)
bar(v, (MW - .02, .045, MD - .02), (0, B + .0225, 0), "carbon", bevel=.004)
bar(v, (MW - .02, MH - .02, .012), (0, B + MH / 2, -F_ + .012), "carbon", bevel=0)
for a in (-.44, .44):
    for b in (-.3, .3):
        v.lathe([(.022, 0), (.022, .008), (.009, .010), (.009, .04)], (a, 0, b), "steel", 14)
# The window, its frame, the lit inside.
X0, X1, Y0, Y1 = -.235, .435, .60, 1.80
GX, GY = (X0 + X1) / 2, (Y0 + Y1) / 2
sweep(v, rounded(X1 - X0, Y1 - Y0, .03, 4, GX, GY), [(-.045, F_ - .010), (-.045, F_ + .008), (-.038, F_ + .014), (-.004, F_ + .014), (0, F_ + .008), (0, F_ - .03)][::-1], "ink", closed=True, wall=True)
skin(v, [([(X1, Y0, F_ - .03), (X1, Y1, F_ - .03), (X1, Y1, -.02), (X1, Y0, -.02)], None), ([(X0, Y0, -.02), (X0, Y1, -.02), (X0, Y1, F_ - .03), (X0, Y0, F_ - .03)], None),
         ([(X0, Y0, -.02), (X0, Y0, F_ - .03), (X1, Y0, F_ - .03), (X1, Y0, -.02)], None), ([(X0, Y1, F_ - .03), (X0, Y1, -.02), (X1, Y1, -.02), (X1, Y1, F_ - .03)], None)], "putty", smooth=False)
v.card(X1 - X0, Y1 - Y0, (GX, GY, -.018), "machine_glow")
SH4, COLS = .285, 6
for k in range(4):
    y = Y0 + .045 + SH4 * k
    bar(v, (X1 - X0 - .004, .008, .34), (GX, y, .155), "steel", bevel=.002)
    bar(v, (X1 - X0 - .004, .030, .006), (GX, y + .006, .327), "putty", bevel=.002)
    for j in range(COLS):
        cx = X1 - .062 - .1092 * j
        bar(v, (.030, .014, .002), (cx, y + .006, .331), "white", bevel=0)
        v.tube([(cx + math.cos(t * .5236 - 1.2) * .041, y + .050 + math.sin(t * .5236 - 1.2) * .041, .324 - .0062 * t) for t in range(25)], .0019, "steel", seg=3)
        for row in range(2):
            if (k, j) in ((1, 2), (2, 5), (3, 0)) and row > 0 or (k, j) == (1, 2):
                continue
            tin(v, (cx, y + .0042, .273 - .076 * row), seg=(14, 10)[row])
pane = r.part("machine_glass", (x, 0, z), (0, yaw, 0), loose=True, shatter=dict(of="glass", cracked="machine_glass_cracked", broken="machine_glass_broken", mends=600, count=50))
pane.card(X1 - X0, Y1 - Y0, (GX, GY, F_ + .004), "glass_clear")
edge_ = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
cracked(r.part("machine_glass_cracked", (x, 0, z), (0, yaw, 0), loose=True), edge_, (GX - .07, GY + .13), lambda a, b, c: (a, b, F_ + .004 + c), rays=7)
out_ = r.part("machine_glass_broken", (x, 0, z), (0, yaw, 0), loose=True)
jagged(out_, edge_, lambda a, b, c: (a, b, F_ + .004 + c), step=.17, deep=.15)
strewn(out_, [(fate.uniform(X0 - .1, X1 + .1), .001, F_ + .10 + abs(fate.gauss(0, .17))) for _ in range(6)], .048)
# The door round it, in pieces: over, under, and a column of buttons.
bar(v, (.70, .125, .022), (GX, Y1 + .067, F_ - .0055), "carbon", bevel=.004)
bar(v, (.216, 1.86, .022), (-.349, 1.005, F_ - .0085), "carbon", bevel=.006)
bar(v, (.70, .13, .022), (GX, Y0 - .068, F_ - .0055), "carbon", bevel=.004)
bar(v, (.71, .13, .022), (GX, .135, F_ - .0055), "carbon", bevel=.004)
bar(v, (.026, 1.86, .022), (.455, 1.005, F_ - .0085), "carbon", bevel=.004)
for s in (-1, 1):
    bar(v, (.045, .264, .021), (GX + s * .334, .3335, F_ - .0105), "carbon", bevel=.004)
bar(v, (.17, .60, .010), (-.349, 1.38, F_ + .006), "putty", bevel=.004)
bar(v, (.12, .045, .006), (-.349, 1.62, F_ + .012), "ink", bevel=.002)
bar(v, (.055, .012, .002), (-.330, 1.62, F_ + .0155), "screen_glow", bevel=0)
for k in range(6):
    for s in (-1, 1):
        v.lathe([(.0165, 0), (.0165, .006), (.013, .009), (0, .0095)], (-.349 + s * .030, 1.545 - .050 * k, F_ + .010), "key", 18, (90, 0, 0))
        v.lathe([(.0195, 0), (.0195, .002), (.0168, .003)], (-.349 + s * .030, 1.545 - .050 * k, F_ + .010), "steel", 18, (90, 0, 0), caps=False)
bar(v, (.10, .055, .012), (-.349, 1.185, F_ + .014), "steel", bevel=.004)
bar(v, (.004, .032, .002), (-.349, 1.185, F_ + .0205), "void", bevel=0)
bar(v, (.13, .10, .014), (-.349, 1.02, F_ + .008), "steel", bevel=.004)
bar(v, (.085, .008, .003), (-.349, 1.03, F_ + .015), "void", bevel=0)
bar(v, (.13, .11, .010), (-.349, .74, F_ + .006), "steel", bevel=.004)
bar(v, (.09, .07, .004), (-.349, .735, F_ + .011), "void", bevel=0)
v.lathe([(.011, 0), (.011, .012), (.006, .014), (0, .014)], (-.349, .90, F_ + .002), "steel", 18, (90, 0, 0))
for k in range(9):
    bar(v, (.60, .005, .004), (GX, .095 + .010 * k, F_ + .0065), "void", bevel=0)
# Where they drop. The flap has swung in and stayed there.
BY, BX0, BX1 = .225, GX - .308, GX + .308
skin(v, [([(BX0, BY, F_), (BX1, BY, F_), (BX1, BY, .06), (BX0, BY, .06)], None), ([(BX0, BY, .06), (BX1, BY, .06), (BX1, .475, .06), (BX0, .475, .06)], None),
         ([(BX0, BY, .06), (BX0, .475, .06), (BX0, .475, F_), (BX0, BY, F_)], None), ([(BX1, BY, F_), (BX1, .475, F_), (BX1, .475, .06), (BX1, BY, .06)], None),
         ([(BX0, .475, F_), (BX0, .475, .06), (BX1, .475, .06), (BX1, .475, F_)], None)], "ink", smooth=False)
bar(v, (.616, .035, .020), (GX, BY + .001, F_ - .004), "steel", bevel=.005)
bar(v, (.606, .20, .008), (GX, .400, F_ - .075), "ink", (52, 0, 0), .003)
v.tube([(BX0, .462, F_ - .012), (BX1, .462, F_ - .012)], .005, "steel", seg=8)
r.light(tuple(vm @ Vector((.1, 1.2, .8))), "#fff0c0", 1.6, 4, bulb=.25)
r.spot("sound", tuple(vm @ Vector((0, 1, 0))), clip="loop_hum", volume=.25, reach=5, near=1, pitch=1.3)
for i in range(4):
    p = tuple(vm @ Vector((GX - .17 + .11 * i, BY + .001, .262 + .012 * (i % 2))))
    c = r.part("almond_water", p, edible=dict(drink=True, stages=[f"almond_empty{'' if i == 0 else '_' + str(i + 1)}"], returns=20, name="Almond water"))
    tin(c)
    e = r.part("almond_empty", p, loose=True)
    tin(e, empty=True)
wx, wz, wy = wall_at(north, (.70, 19.4))
end = outlet(wires, wx, wz, wy, y=.32, plug=True)
flex(wires, [tuple(vm @ Vector((-.42, .10, -F_ + .008))), tuple(vm @ Vector((-.47, .02, -F_ - .025))), tuple(vm @ Vector((-.56, .012, -F_ - .01))), tuple(end + Vector((.02, -.20, 0))), tuple(end)], .005)
# A bin beside it. It has never been emptied and never been full.
bn = r.part("bin", tuple(vm @ Vector((.78, 0, -.08))), solid=True, touch=dict(sounds=["metal_1", "metal_2"], volume=.3), burn=dict(takes=12, burnt="bin_burnt", flame=1.1))
bn.lathe([(0, .012), (.135, .012), (.14, 0), (.145, .004), (.172, .56), (.180, .565), (.180, .578), (.166, .578), (.164, .565), (.140, .03), (0, .03)], (0, 0, 0), "putty", 36)
for i, (a, q_) in enumerate(((20, .055), (150, .062), (260, .070), (330, .03))):
    bn.rock(.042 + .006 * (i % 3), (math.sin(a) * q_, .068 + (.05 if i == 3 else 0), math.cos(a) * q_), "white", (1, .85, 1), .35, 2, smooth=False)
# It is now empty.
bb = r.part("bin_burnt", tuple(vm @ Vector((.78, 0, -.08))), loose=True)
bb.lathe([(.139, .070), (.10, .088), (.04, .102), (0, .104)], (0, 0, 0), "stock", 12, caps=False, wobble=.12, colour="#6f6a65")
bb.lathe([(.14, 0), (.151, .20), (.161, .38), (.172, .56), (.180, .565), (.180, .578), (.166, .578), (.153, .34), (.140, .03), (0, .03)], (0, 0, 0), "stock", 20, caps=False,
                  colour=lambda c: mix("#14110f", "#b8ad92", max(0, min(1, (.43 - c.y) * 2.6 + .5 * noise.noise(c * 9))) if math.hypot(c.x, c.z) > .139 + .0415 * max(0, c.y) else 0))


# -- and then, round a corner, for no reason, a swimming pool -----------------------------------------------------
wet = r.part("pool_walls", solid=True)
walls(wet, [(office, [None] * len(office)), (pool, ["pool_tile", "pool_tile", None, "pool_tile"])], [
    dict(on=[(0, 2), (1, 0)], ends=door_ends, y=(0, 2.6), mat="pool_tile"), dict(on=[(0, 6), (1, 3)], ends=bay_ends, y=bay[2:], mat="pool_tile")], PH + .02)


def recess(p, a, b, at, wide, spring, deep, mat, top):
    """A wall from a to b with a round-headed recess in it, at metres along."""
    a, b = Vector(a), Vector(b)
    L, d = (b - a).length, (b - a).normalized()
    away = Vector((d.y, -d.x)) * deep
    q = lambda s, y, into=0: (a.x + d.x * s + away.x * into, y, a.y + d.y * s + away.y * into)
    s0, s1, R = at - wide / 2, at + wide / 2, wide / 2
    arc = [(at + math.cos(t) * R, spring + math.sin(t) * R) for t in (math.pi * i / 20 for i in range(21))]
    faces = [([q(0, 0), q(s0, 0), q(s0, top), q(0, top)], [(0, 0), (s0, 0), (s0, top), (0, top)]),
             ([q(s1, 0), q(L, 0), q(L, top), q(s1, top)], [(s1, 0), (L, 0), (L, top), (s1, top)])]
    rim = [(s1, 0), *arc, (s0, 0)]
    run = 0
    for (s, y), (t, z) in zip(arc, arc[1:]):
        faces.append(([q(t, z), q(s, y), q(s, top), q(t, top)], [(t, z), (s, y), (s, top), (t, top)]))
        faces.append(([q(t, z, 1), q(s, y, 1), q(s, 0, 1), q(t, 0, 1)][::-1], [(t, z), (s, y), (s, 0), (t, 0)][::-1]))
    inner_ = []
    for (s, y), (t, z) in zip(rim, rim[1:]):
        w = run + math.dist((s, y), (t, z))
        inner_.append(([q(s, y), q(t, z), q(t, z, 1), q(s, y, 1)], [(0, run), (0, w), (deep, w), (deep, run)]))
        run = w
    faces += inner_
    faces.append(([q(s0, 0), q(s1, 0), q(s1, 0, 1), q(s0, 0, 1)], [(s0, 0), (s1, 0), (s1, -deep), (s0, -deep)]))
    skin(p, faces, mat)
    return q


alcove = recess(wet, pool[2], pool[3], 2.05, 1.35, 1.35, 1.05, "pool_tile", PH + .02)
x, y, z = alcove(2.05, 1.50, 1)
yaw = wall_at((pool[2], pool[3]), (x, z))[2]
wet.lathe([(.225, 0), (.225, .022), (.205, .034), (.182, .034), (.172, .016)], (x, y, z), "steel", 40, (90, yaw, 0), caps=False)
wet.lathe([(.172, .016), (.10, .026), (0, .030)], (x, y, z), "moon", 40, (90, yaw, 0), caps=False)
for k in range(8):
    a = math.radians(45 * k + 20)
    m = place((x, y, z), (0, yaw, 0)) @ Vector((math.cos(a) * .194, math.sin(a) * .194, .033))
    wet.ball(.006, tuple(m), "steel", seg=8)
r.light(tuple(place((x, y, z), (0, yaw, 0)) @ Vector((0, .1, .5))), "#cfeee4", .9, 4, bulb=.2)
skin(wet, [([(q[0], PH, q[1]) for q in pool], [q for q in pool])], "pool_tile")
moons = [(5.6, 12.1), (5.6, 16.0)]
for x, z in moons:
    wet.lathe([(.30, .004), (.30, -.012), (.285, -.022), (.262, -.022), (.255, -.008)][::-1], (x, PH, z), "steel", 48, caps=False)
    wet.lathe([(.257, -.008), (.14, -.030), (0, -.038)][::-1], (x, PH, z), "moon", 48, caps=False)

# The floor, with a hole in it a whole number of tiles each way.
BX0, BX1, BZ0, BZ1, DEEP = 4.2, 7.05, 13.5, 18.3, .90


def keep_side(ring, axis, at, sign):
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        u, w = (a[axis] - at) * sign, (b[axis] - at) * sign
        if u >= 0:
            out.append(a)
        if (u > 0) != (w > 0) and abs(u - w) > 1e-9 and u * w < 0:
            t = u / (u - w)
            q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
            q[axis] = at
            out.append(tuple(q))
    return out


deck = r.part("pool_deck", solid=True)
front_, behind = keep_side(pool, 1, BZ0, -1), keep_side(pool, 1, BZ1, 1)
middle = keep_side(keep_side(pool, 1, BZ0, 1), 1, BZ1, -1)
pieces = []
for ring in (front_, behind):
    full = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        full.append(a)
        if abs(a[1] - b[1]) < 1e-6 and a[1] in (BZ0, BZ1):
            full += [(v, a[1]) for v in sorted((BX0, BX1), reverse=b[0] < a[0])]
    pieces.append(full)
pieces += [keep_side(middle, 0, BX0, -1), keep_side(middle, 0, BX1, 1)]
skin(deck, [([(x, 0, z) for x, z in ring][::-1], ring[::-1]) for ring in pieces], "pool_tile")
# And under the foot of each wall, or there is light along it a hair wide.
hub_ = sum((Vector(q) for q in pool), Vector((0, 0))) / len(pool)
for a, b in zip(pool, pool[1:] + pool[:1]):
    along_ = (Vector(b) - Vector(a)).normalized()
    out_ = Vector((along_.y, -along_.x))
    out_ *= math.copysign(1, out_.dot(Vector(a) - hub_))
    foot = [Vector(a) - out_ * .03, Vector(b) - out_ * .03, Vector(b) + out_ * .05, Vector(a) + out_ * .05]
    if (foot[1] - foot[0]).cross(foot[2] - foot[1]) > 0:
        foot.reverse()
    skin(deck, [([(q.x, -.004, q.y) for q in foot], [tuple(q) for q in foot])], "pool_tile")
sill = [on(pool_south, 1.0), on(pool_south, 2.5)]
sill_b = [on(south_back, (Vector(sill[1]) - Vector(south_back[0])).dot((Vector(south_back[1]) - Vector(south_back[0])).normalized())),
          on(south_back, (Vector(sill[0]) - Vector(south_back[0])).dot((Vector(south_back[1]) - Vector(south_back[0])).normalized()))]
mid = lambda a, b, t: tuple(Vector(a) + (Vector(b) - Vector(a)) * t)
skin(deck, [([(q[0], 0, q[1]) for q in (sill[0], mid(sill[0], sill_b[1], .5), mid(sill[1], sill_b[0], .5), sill[1])][::-1],
             [sill[0], mid(sill[0], sill_b[1], .5), mid(sill[1], sill_b[0], .5), sill[1]][::-1])], "pool_tile")
c, d = mid(sill[0], sill_b[1], .5), mid(sill[1], sill_b[0], .5)
strip = Vector(((c[0] + d[0]) / 2, 0, (c[1] + d[1]) / 2))
sy = math.degrees(math.atan2(-(d[1] - c[1]), d[0] - c[0]))
bar(deck, (math.dist(c, d), .006, .045), (strip.x, .002, strip.z), "steel", (0, sy, 0), .002)
# The basin: a band of darker tile at the water line, four steps down across the near end.
band, W4 = -.15, .30
basin = [(BX0, BZ0), (BX1, BZ0), (BX1, BZ1), (BX0, BZ1)]


def panel(a, b, lo, hi, mat):
    u = (lambda q: q[0]) if abs(a[1] - b[1]) < 1e-6 else (lambda q: q[1])
    skin(deck, [([(a[0], lo, a[1]), (b[0], lo, b[1]), (b[0], hi, b[1]), (a[0], hi, a[1])], [(u(a), lo), (u(b), lo), (u(b), hi), (u(a), hi)])], mat)


for a, b in ((basin[0], basin[1]), (basin[1], basin[2]), (basin[2], basin[3]), (basin[3], basin[0])):
    panel(a, b, band, 0, "pool_band")
panel(basin[2], basin[3], -DEEP, band, "pool_tile")
steps = 5
for k in range(steps):
    z0, y = BZ0 + W4 * k, band * (k + 1)
    skin(deck, [([(BX0, y, z0), (BX0, y, z0 + W4), (BX1, y, z0 + W4), (BX1, y, z0)], [(BX0, z0), (BX0, z0 + W4), (BX1, z0 + W4), (BX1, z0)])], "pool_tile")
    panel((BX0, z0 + W4), (BX1, z0 + W4), y - .15, y, "pool_tile")
    bar(deck, (BX1 - BX0, .012, .040), ((BX0 + BX1) / 2, y - .002, z0 + W4 - .015), "pool_band", bevel=.004)
    if k:
        panel((BX1, z0), (BX1, z0 + W4), y, band, "pool_tile")
        panel((BX0, z0 + W4), (BX0, z0), y, band, "pool_tile")
zs = BZ0 + W4 * steps
panel((BX1, zs), (BX1, BZ1), -DEEP, band, "pool_tile")
panel((BX0, BZ1), (BX0, zs), -DEEP, band, "pool_tile")
skin(deck, [([(BX0, -DEEP, zs), (BX0, -DEEP, BZ1), (BX1, -DEEP, BZ1), (BX1, -DEEP, zs)], [(BX0, zs), (BX0, BZ1), (BX1, BZ1), (BX1, zs)])], "pool_tile")
sweep(deck, basin, [(0, -.034), (.012, -.034), (.021, -.022), (.021, -.004), (.012, .010), (-.004, .014), (-.140, .014), (-.150, .0)], "pool_band", closed=True)
# A drain, a skimmer, a lamp under the water, and a ladder at the deep end.
for x, z in ((5.625, 17.1),):
    deck.lathe([(.11, 0), (.105, .008), (.09, .010), (0, .012)], (x, -DEEP, z), "steel", 32)
    for k in range(-3, 4):
        bar(deck, (.010, .002, .15 - .012 * abs(k) * abs(k) * .5), (x + .022 * k, -DEEP + .0135, z), "void", bevel=0)
deck.lathe([(.115, 0), (.115, .014), (.095, .022), (.080, .022), (.074, .010)], (5.9, -.48, BZ1), "steel", 36, (-90, 0, 0), caps=False)
deck.lathe([(.074, .010), (.04, .018), (0, .021)], (5.9, -.48, BZ1), "moon", 36, (-90, 0, 0), caps=False)
r.light((5.9, -.45, BZ1 - .35), "#a8f0e2", .9, 5, bulb=.15)
LX = (4.55, 5.03)
for x in LX:
    deck.curve([(x, .0, BZ1 + .33), (x, .50, BZ1 + .33), (x, .80, BZ1 + .26), (x, .89, BZ1 + .10), (x, .80, BZ1 - .05), (x, .50, BZ1 - .105), (x, .0, BZ1 - .105), (x, -.74, BZ1 - .105)], .0195, "steel", seg=14, steps=6)
    deck.lathe([(.050, 0), (.048, .008), (.026, .020), (.0205, .022)], (x, 0, BZ1 + .33), "steel", 24, caps=False)
    deck.tube([(x, -.68, BZ1 - .105), (x, -.68, BZ1 - .012)], .012, "steel", seg=12)
    deck.lathe([(.024, 0), (.024, .010), (.014, .014)], (x, -.68, BZ1), "void", 16, (-90, 0, 0))
for k in range(3):
    y = -.18 - .24 * k
    bar(deck, (LX[1] - LX[0] + .03, .022, .075), ((LX[0] + LX[1]) / 2, y, BZ1 - .105), "steel", bevel=.007, segments=2)
    for j in range(-2, 3):
        bar(deck, (LX[1] - LX[0] - .05, .002, .005), ((LX[0] + LX[1]) / 2, y + .0125, BZ1 - .105 + .012 * j), "void", bevel=0)
wt = r.part("water", ((BX0 + BX1) / 2, -.09, (BZ0 + BZ1) / 2), water=dict(deep=.5, volume=.7), freeze=dict(ice="pool_ice", thaws=180), loose=True)
wt.sheet(lambda u, v: ((u - .5) * (BX1 - BX0 - .001), 0, (v - .5) * (BZ1 - BZ0 - .001)), 8, 12, "pool_water")


def rime(c):
    """Clear and dark in places, white in others, and whiter along the old cracks."""
    q = Vector((c.x * .8, 0, c.z * .8))
    return mix("#5f9a9a", "#d6e8e6", max(0, min(1, .35 + .6 * noise.noise(q) + .3 * noise.noise(q * 3.3) + .5 * max(0, 1 - abs(noise.noise(q * .7 + Vector((5, 0, 2)))) * 14))))


r.part("pool_ice", wt.at, solid=True, loose=True).sheet(lambda u, v: ((u - .5) * (BX1 - BX0 - .001), .010, (v - .5) * (BZ1 - BZ0 - .001)), 8, 14, "pool_ice", uv_scale=(1, 1), colour=rime)
rg = r.part("ring", (5.5, -.055, 15.9), (0, 0, 0), grab=dict(name="Rubber ring", mass=.4, floats=True, tags_out=[]), touch=dict(sounds=["squeak"], volume=.4))
for k in range(8):
    # Eight pieces, pink and not, sealed where they meet.
    a0 = 2 * math.pi * k / 8
    round_ = lambda t, j, fat=.10: (math.cos(a0 + math.pi / 4 * t / 6) * (.355 + math.cos(2 * math.pi * j / 20) * fat), math.sin(2 * math.pi * j / 20) * fat, math.sin(a0 + math.pi / 4 * t / 6) * (.355 + math.cos(2 * math.pi * j / 20) * fat))
    skin(rg, [([round_(t, j), round_(t, j + 1), round_(t + 1, j + 1), round_(t + 1, j)], None) for t in range(6) for j in range(20)], "rubber_pink" if k % 2 else "white", smooth=True)
    hoop(rg, [round_(0, j, .1005) for j in range(20)], .0022, "white", 3)
hoop(rg, [(math.cos(a) * .256, 0, math.sin(a) * .256) for a in (i / 48 * 2 * math.pi for i in range(48))], .0035, "rubber_pink", 6)
rg.lathe([(.013, 0), (.011, .010), (.008, .012), (.008, .020), (0, .021)], (.355, .096, 0), "white", 14)
r.light((5.6, 2.9, 16), "#d4f2ea", 1.3, 7, bulb=.4)
r.light((5.6, 2.9, 12.1), "#d4f2ea", .8, 5, bulb=.4)
# What drips: a copper pipe across the ceiling, with a valve on it that was never shut quite tight.
e1, e2 = wall_at((pool[3], pool[0]), (3.4, 14.5)), wall_at((pool[1], pool[2]), (7.8, 14.5))
wet.tube([(e1[0] - .02, PH - .09, e1[1]), (e2[0] + .02, PH - .09, e2[1])], .014, "copper", seg=14)
for x, z, yaw in (e1, e2):
    wet.lathe([(.034, 0), (.032, .005), (.016, .009)], (x, PH - .09, z), "copper", 24, (90, yaw, 0))
for x in (4.3, 5.1, 6.0, 7.0):
    bar(wet, (.016, .075, .004), (x, PH - .036, 14.5), "steel", bevel=0)
    wet.lathe([(.0165, -.008), (.0165, .008)], (x, PH - .09, 14.5), "steel", 14, (0, 0, 90), caps=False)
wet.lathe([(.018, -.030), (.021, -.026), (.021, .026), (.018, .030)], (5.5, PH - .09, 14.5), "brass_dull", 20, (0, 0, 90))
wet.lathe([(.008, -.052), (.014, -.052), (.014, -.036), (.010, -.034), (.010, 0)], (5.5, PH - .09, 14.5), "brass_dull", 18)
wet.tube([(5.5, PH - .09, 14.5), (5.5, PH - .09, 14.45)], .006, "brass_dull", seg=10)
wet.lathe([(.026, 0), (.028, .003), (.026, .006)], (5.5, PH - .09, 14.45), "rubber_pink", 20, (-90, 0, 0))
r.spot("sender", (5.5, PH - .16, 14.5), tags=["Water"], radius=.05)
r.spot("bits", (5.5, (PH - .15 - .09) / 2, 14.5), of="rain", size=[.012, PH - .15 + .09, .012], rate=.8)
# The window on to all this, and the way in.
bw = r.part("bay", solid=True)
for line, turn_ in ((pool_west, 0), ((west_back[1], west_back[0]), 0)):
    w0 = wall_at(line, bay_ends[0])
    w1 = wall_at(line, bay_ends[1])
    cx, cz = (w0[0] + w1[0]) / 2, (w0[1] + w1[1]) / 2
    sweep(bw, [(-(bay[1] - bay[0]) / 2, bay[2]), (-(bay[1] - bay[0]) / 2, bay[3]), ((bay[1] - bay[0]) / 2, bay[3]), ((bay[1] - bay[0]) / 2, bay[2])],
          [(.055, 0), (.055, .010), (.045, .016), (-.010, .016), (-.014, .010), (-.014, 0)], "trim", closed=True, wall=True, at=(cx, 0, cz), rot=(0, w0[2], 0))
    bar(bw, (bay[1] - bay[0] + .20, .026, .10), tuple(place((cx, 0, cz), (0, w0[2], 0)) @ Vector((0, bay[2] - .010, .030))), "trim", (0, w0[2], 0), .007, 2)
pm = (Vector(on(pool_west, (bay[0] + bay[1]) / 2)) + Vector(on(west_back, (bay[0] + bay[1]) / 2))) / 2
bm_ = place((pm.x, (bay[2] + bay[3]) / 2, pm.y), (0, w0[2], 0))
GW, GH = bay[1] - bay[0], bay[3] - bay[2]
for x, y, w, h_ in ((0, GH / 2 - .02, GW, .04), (0, -GH / 2 + .02, GW, .04), (GW / 2 - .02, 0, .04, GH - .08), (-GW / 2 + .02, 0, .04, GH - .08), (.21, 0, .035, GH - .08)):
    bar(bw, (w, h_, .05), tuple(bm_ @ Vector((x, y, 0))), "carbon", (0, w0[2], 0), .004)
bp = r.part("bay_glass", tuple(bm_.translation), (0, w0[2], 0), loose=True, shatter=dict(of="glass", cracked="bay_glass_cracked", broken="bay_glass_broken", mends=600, count=70))
bc, bo = (r.part("bay_glass_" + n, tuple(bm_.translation), (0, w0[2], 0), loose=True) for n in ("cracked", "broken"))
for x, w in ((-GW / 2 + .04 + (GW / 2 + .21 - .0575) / 2, GW / 2 + .21 - .0575), (.2275 + (GW / 2 - .04 - .2275) / 2, GW / 2 - .04 - .2275)):
    bar(bp, (w, GH - .08, .006), (x, 0, 0), "glass_clear", bevel=0)
    edge_ = [(x - w / 2, .04 - GH / 2), (x + w / 2, .04 - GH / 2), (x + w / 2, GH / 2 - .04), (x - w / 2, GH / 2 - .04)]
    if x < 0:
        cracked(bc, edge_, (x + .12, .06), lambda a, b, c: (a, b, c), hole=.04, rays=9, thick=.003)
    else:
        bar(bc, (w, GH - .08, .006), (x, 0, 0), "glass_clear", bevel=0)
    jagged(bo, edge_, lambda a, b, c: (a, b, c), step=.24, deep=.22, thick=.003)
strewn(bo, [(fate.uniform(-.8, .8), .001 - bm_.translation.y, s * (.24 + abs(fate.gauss(0, .16)))) for s in (-1, 1) for _ in range(4)], .07, thick=.003)
# Beside it, what one would break it with. Full of water, as they were, and heavy.
ex, ez, eyaw = wall_at(pool_west, (3.2, 13.55), .092)
fx_ = r.part("extinguisher", (ex, .62, ez), (0, eyaw, 0), smooth_angle=50, sender=dict(tags=["Weapon", "Damage", "DamageBlunt"], at_local=[0, .03, 0], radius=.09),
             grab=dict(name="Fire extinguisher", mass=2.5, tags_out=["DamageBlunt"], pour=dict(lip=[0, .13, .085], tags=["Water", "Wet"]), sounds=["metal_0", "metal_1"], volume=.5, home_after=90))
fx_.lathe([(0, .008), (.062, 0), (.0735, .010), (.0745, .355), (.070, .382), (.056, .404), (.024, .420), (.024, .430)], (0, 0, 0), "signal_red", 18, caps=False)
fx_.lathe([(.0740, .1495), (.0775, .151), (.0775, .274), (.0740, .2755)], (0, 0, 0), "key", 18, caps=False)
fx_.lathe([(.027, .428), (.027, .446), (.019, .450), (.019, .468), (0, .468)], (0, 0, 0), "brass_dull", 12, caps=False)
bar(fx_, (.022, .008, .118), (0, .472, .034), "steel", (4, 0, 0), 0)
bar(fx_, (.022, .008, .128), (0, .502, .036), "steel", (-13, 0, 0), 0)
bar(fx_, (.014, .040, .012), (0, .484, -.018), "steel", bevel=0)
fx_.lathe([(.014, 0), (.0145, .007), (.0125, .009), (0, .009)], (.019, .458, 0), "key", 12, (0, 0, -90))
fx_.curve([(0, .455, .016), (0, .452, .055), (0, .415, .092), (0, .330, .0935), (0, .240, .092), (0, .200, .092)], .0085, "carbon", seg=6, steps=3)
fx_.lathe([(.0115, .085), (.0125, 0), (.0095, -.012), (.0060, -.050), (.0075, -.070)][::-1], (0, .200, .092), "carbon", 10)
bar(fx_, (.034, .014, .022), (0, .284, .0820), "steel", bevel=0)
for y in (.10, .30):
    bar(bw, (.045, .035, .030), tuple(place((ex, .62 + y, ez), (0, eyaw, 0)) @ Vector((0, 0, -.0845))), "carbon", (0, eyaw, 0), 0)
dw = [wall_at((south_back[1], south_back[0]), q) for q in door_ends]
cx, cz, yaw = (dw[0][0] + dw[1][0]) / 2, (dw[0][1] + dw[1][1]) / 2, dw[0][2]
sweep(bw, [(-.75, 0), (-.75, 2.6), (.75, 2.6), (.75, 0)], [(.075, 0), (.075, .012), (.060, .020), (.010, .020), (-.006, .014), (-.006, 0)], "trim", wall=True, at=(cx, 0, cz), rot=(0, yaw, 0))


f.home_mat(r, (0, .005, 1.3), 0, "mustard", "carbon")
r.spawn((0, .03, 1.3), 0)
r.spot("bits", (0, 1.7, 9), of="motes", size=[13, 2.6, 16], rate=9)
r.spot("probe", (0, 1.6, 5.4), size=[15.4, HT, 10.6], centre=[0, HT / 2 - 1.6, 0])
r.spot("probe", (5.5, 1.9, 15.5), size=[4.6, PH, 8.8], centre=[0, PH / 2 - 1.9, 0])
r.spot("probe", (-2, 1.6, 14.8), size=[11, HT, 9], centre=[0, HT / 2 - 1.6, 0])
r.air(ambient="#8f8768", fog="#d6cba0", density=.022, bounds=((0, 1.35, 9.9), (16.4, 4.7, 20.8)))

# On the landing: the water cooler, where the rumours are.
p = r.part("porch_cooler", (-1.42, 0, -.46), (0, 180, 0), porch=True, solid=True, touch=dict(sounds=["drip_0", "drip_1", "drip_2"], volume=.6, burst="bubbles", count=6))
for a in (-.12, .12):
    for b in (-.12, .12):
        p.lathe([(.018, 0), (.018, .012), (.008, .014), (.008, .035)], (a, 0, b), "carbon", 16)
for s in (-1, 1):
    bar(p, (.018, .87, .30), (s * .146, .465, -.004), "putty", bevel=.006, segments=2)
bar(p, (.28, .87, .012), (0, .465, -.145), "putty", bevel=.002)
bar(p, (.274, .035, .286), (0, .049, -.004), "carbon", bevel=.004)
bar(p, (.278, .50, .020), (0, .315, .138), "key", bevel=.006, segments=2)
bar(p, (.014, .12, .012), (-.105, .46, .156), "steel", bevel=.004)
for y in (.41, .51):
    bar(p, (.012, .012, .012), (-.105, y, .150), "steel", bevel=.002)
bar(p, (.278, .012, .23), (0, .575, .030), "carbon", bevel=.003)
for k in range(8):
    bar(p, (.20, .004, .006), (0, .583, .015 + .014 * k), "steel", bevel=0)
bar(p, (.278, .30, .012), (0, .73, .010), "carbon", bevel=.002)
bar(p, (.320, .060, .318), (0, .886, -.002), "putty", bevel=.012, segments=3)
bar(p, (.278, .045, .012), (0, .845, .140), "key", bevel=.003)
for s, c in ((-1, "deco_blue_gloss"), (1, "rubber_pink")):
    p.lathe([(.017, 0), (.017, .010), (.011, .012), (.011, .070)], (s * .06, .775, .014), "white", 18, (90, 0, 0))
    p.lathe([(.008, 0), (.010, .004), (.012, .034)], (s * .06, .735, .078), "white", 16)
    p.lathe([(.013, 0), (.013, .016), (.008, .020), (0, .020)], (s * .06, .768, .078), c, 18)
    bar(p, (.022, .007, .045), (s * .06, .790, .092), c, (12, 0, 0), .003)
p.lathe([(.120, 0), (.120, .012), (.100, .020), (.070, .010), (.060, -.020)], (0, .913, 0), "carbon", 36, caps=False)
# Paper cones, in a tube on its side.
p.lathe([(.034, .0), (.036, .30), (.033, .30), (.031, .006)], (.194, .56, .02), "glass_clear", 20, caps=False)
for y in (.60, .82):
    bar(p, (.022, .022, .030), (.160, y, .02), "carbon", bevel=.004)
    hoop(p, [(.194 + math.cos(a) * .0375, y, .02 + math.sin(a) * .0375) for a in (i / 20 * 2 * math.pi for i in range(20))], .003, "carbon", 6)
for k in range(6):
    y = .568 + .022 * k
    p.lathe([(.004, .0), (.029, .062), (.0305, .062), (.029, .0635), (.0275, .062), (.004, .004)], (.194, y - .062, .02), "white", 18, caps=False)
r.mat("bottle", "#a9d6e6", shader="Glass", alpha=.34)
b = r.part("porch_bottle", (-1.42, .94, -.46), porch=True, loose=True)
b.lathe([(.026, -.055), (.028, -.050), (.028, .010), (.034, .030), (.100, .075), (.133, .115), (.136, .135), (.136, .175), (.131, .182), (.131, .192), (.136, .200), (.136, .245), (.131, .252), (.131, .262),
         (.136, .270), (.136, .345), (.128, .372), (.105, .385), (.09, .380), (0, .378)], (0, 0, 0), "bottle", 36)
b.lathe([(.130, .300), (0, .300)], (0, 0, 0), "bottle", 36, caps=False)
r.spot("sender", (-1.42, .72, -.54), porch=True, tags=["Water", "Cold"], radius=.06)
c = r.part("porch_chair", (1.40, 0, -.46), porch=True)
stacker(c, (0, 0, 0), 176, n=2)
r.spot("seat", (1.40, .47, -.46), (0, 180, 0), name="porch_chair", porch=True)
r.spot("bunny", (6.3, .02, 6.0), (0, -120, 0))
r.spot("bunny", (-6.2, .02, 13.2), (0, 60, 0))

# -- a mirror by the bed ----------------------------------------------------------------------------------------------
# Long enough to see all of yourself, across from an opening. There is nobody else here. See Lurker.cs.
x, z, yaw = wall_at(west, (-7.5, 13.65))
mw, mh, my = .95, 1.95, 1.17
fr = r.part("tall_mirror_frame", (x, my, z), (0, yaw, 0), lm=0)
bar(fr, (mw + .02, mh + .02, .016), (0, 0, .008), "screen_dark", bevel=0)
for s in (-1, 1):
    bar(fr, (.055, mh + .11, .036), (s * (mw / 2 + .0275), 0, .018), "veneer", bevel=.004)
    bar(fr, (mw, .055, .034), (0, s * (mh / 2 + .0275), .017), "veneer", bevel=.004)
r.spot("mirror", tuple(place((x, my, z), (0, yaw, 0)) @ Vector((0, 0, .022))), (0, yaw, 0), name="tall_mirror", size=[mw, mh], lurks=True)

# -- and round the back of the desk, a bed ------------------------------------------------------------------------
# One from a sickbay or a hostel: bent tube, enamelled, 0.93 by 1.96, made for a mattress of 0.90 by 1.88 by 0.15.
# Its head is to the wall and there is a way round the rest of it. It stands quite still.
x, z, yaw = wall_at(spur, (-6.28, 9.5), 1.045)
bed_at = place((x, 0, z), (0, yaw, 0))
bd = r.part("bed", (x, 0, z), (0, yaw, 0), solid=True, lm=0,
            touch=dict(sounds=["cloth_0", "cloth_1", "creak_0"], volume=.3, cooldown=.8, size=[1.0, .30, 1.9], at_local=[0, .45, 0]))
BW, BL, DECK = .452, .985, .285
for s, tall, n in ((-1, .93, 5), (1, .67, 5)):
    q_, arch = .13, []
    for cx, a0 in ((1, 0), (-1, 90)):
        for i in range(7):
            a = math.radians(a0 + 15 * i)
            arch.append((cx * (BW - q_) + math.cos(a) * q_, tall - q_ + math.sin(a) * q_, s * BL))
    bd.tube([(BW, .02, s * BL), *arch, (-BW, .02, s * BL)], .0145, "putty", seg=10, _smooth=True)
    low_ = DECK + .02
    bd.tube([(-BW, low_, s * BL), (BW, low_, s * BL)], .011, "putty", seg=10)
    bd.tube([(-BW, tall - .15, s * BL), (BW, tall - .15, s * BL)], .009, "putty", seg=10)
    for i in range(n):
        u = (i - (n - 1) / 2) * .148
        bd.tube([(u, low_, s * BL), (u, tall - .15, s * BL)], .0065, "putty", seg=6)
    for e in (-1, 1):
        bd.lathe([(.017, 0), (.0215, .004), (.0205, .038), (.0155, .042)], (e * BW, 0, s * BL), "void", 14)
        # Where the side hooks on to the end.
        bar(bd, (.034, .070, .030), (e * BW, DECK - .012, s * (BL - .004)), "putty", bevel=.004)
for e in (-1, 1):
    bar(bd, (.005, .042, BL * 2 - .03), (e * (BW - .004), DECK - .012, 0), "putty", bevel=.001)
    bar(bd, (.036, .005, BL * 2 - .03), (e * (BW - .024), DECK - .031, 0), "putty", bevel=.001)
for i in range(11):
    bar(bd, (BW * 2 - .03, .004, .038), (0, DECK - .0245, (i - 5) * .172), "steel", bevel=0)
MX, MZ, MT = .450, .940, DECK - .021 + .150
pad(bd, (MX * 2, .150, MZ * 2), (0, MT - .075, 0), "linen", r_=.045, puff=(.002, .010, .002), n=5, pipe=.0035)
LIE = MT + .012


def drape(a, b, lift):
    """Where a point of a cloth goes that is laid over the bed: flat on it, round its edge, and down in folds."""
    R, fold = .07, .055
    cx, cz = max(R - MX, min(MX - R, a)), max(R - MZ, min(MZ - R, b))
    over = Vector((a - cx, b - cz))
    if over.length < 1e-6:
        return Vector((a, LIE + lift, b))
    # Measured nearly as a square is, so that the corners do not hang to the floor.
    far = (over.x ** 4 + over.y ** 4) ** .25
    way, past = over / far, far - (R - fold)
    if past <= 0:
        return Vector((a, LIE + lift, b))
    turn_ = min(past / fold, math.pi / 2)
    out, fall = math.sin(turn_) * (fold + lift), (fold + lift) * math.cos(turn_) - fold
    drop = max(0, past - fold * math.pi / 2)
    # Fuller towards the hem at the sides; the end is close against the foot of the bed.
    side_ = abs(way.x)
    along_ = b * 21 + 2.1 * math.sin(b * 5 + a) + math.atan2(way.y, way.x) * 1.5
    full = min(1, drop / .16)
    out += full * side_ * (.012 + .013 * math.sin(along_)) + .002
    return Vector((cx + way.x * (R - fold + out), LIE + fall - drop, cz + way.y * (R - fold + out)))


# The quilt: patches of whatever there was, sewn through at every seam, so that each stands up a little.
PATCH, FINE, NX, NZ = .168, 3, 8, 9
HEAD_ = MZ + .205 - NZ * PATCH
puffed = lambda t: abs(math.sin(math.pi * t)) ** .7
sew = lambda i, j: (.007 + .015 * puffed(i / FINE) * puffed(j / FINE), (i / FINE - NX / 2) * PATCH, HEAD_ + j / FINE * PATCH)
rows, cols = NZ * FINE, NX * FINE
top_ = [[drape(a, b, up) for up, a, b in (sew(i, j) for j in range(rows + 1))] for i in range(cols + 1)]
under_ = [[drape(a, b, .001) for up, a, b in (sew(i, j) for j in range(rows + 1))] for i in range(cols + 1)]
HUES = ("#a9bcb2", "#e8b659", "#f6eed8", "#8a9270", "#d08d5c")
patches = {c: [] for c in HUES}
for i in range(cols):
    for j in range(rows):
        c = HUES[(i // FINE * 2 + j // FINE) % 5]
        patches[c].append(([top_[i][j], top_[i][j + 1], top_[i + 1][j + 1], top_[i + 1][j]], None))
for c, some in patches.items():
    skin(bd, some, "soft", colour=c, smooth=True)
# Its wrong side, as far in as anybody can see up under it.
back_ = [([under_[a][b] for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], None) for i in range(cols) for j in range(rows)
         if not (4 < i < cols - 5 and 2 < j < rows - 5)]
skin(bd, back_, "soft", colour="#cfc4a4", smooth=True)
hem = [(i, 0) for i in range(cols)] + [(cols, j) for j in range(rows)] + [(i, rows) for i in range(cols, 0, -1)] + [(0, j) for j in range(rows, 0, -1)]
hoop(bd, [(top_[i][j] + under_[i][j]) / 2 for i, j in hem], .0062, "mustard", 5)


def turned(u, v):
    """The sheet, folded back over the top of the quilt."""
    b = HEAD_ - .055 + .265 * v
    rise = min(1, v / .22)
    return drape((u - .5) * (NX * PATCH - .05), b, .006 + .022 * rise * rise * (3 - 2 * rise) + .0015 * math.sin(u * 40 + v * 5))


leaf(bd, turned, 26, 8, "linen", .004)
# Two pillows, one up on the other.
pillow(bd, (.70, .44), (-.015, LIE + .052, -.690), (-88, 2, 0), "linen", thick=.34, n=8, pipe=.003)
pillow(bd, (.66, .42), (.030, LIE + .172, -.800), (-52, -4, 2), "linen", thick=.32, n=8, pipe=.003, colour="#f3ecd8")
r.spot("seat", tuple(bed_at @ Vector((0, LIE + .01, .05))), (0, yaw, 0), name="bed", lie=True, text="Lie down")
r.save()
