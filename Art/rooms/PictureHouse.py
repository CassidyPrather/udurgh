"""A small picture house. The rows gave up on being rows; what is on the screen here is on every other
screen in the building too, and the sound follows whoever is watching."""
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
from mathutils.bvhtree import BVHTree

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


def beanbag(p, mat, size=1.0, yaw=0, seam=.0055):
    """Six gores and a cap, slumped, with a hollow where somebody sits facing the way yaw points."""
    line = [(0, 0), (.30, 0), (.44, .035), (.53, .13), (.535, .24), (.47, .36), (.37, .47), (.26, .56), (.15, .62), (.06, .645), (0, .648)]
    pts = []
    for i in range(len(line) - 1):
        a, b, c, d = (Vector(line[max(0, min(len(line) - 1, k))]) for k in (i - 1, i, i + 1, i + 2))
        for t in ((0, .5) if i else (0,)):
            pts.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    pts.append(line[-1])
    n, w = 30, math.radians(yaw)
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
        p.tube([at_(g * 5, k) * 1.0 for k in range(3, len(pts) - 2)], seam, mat, seg=5)
    p.lathe([(.026, 0), (.024, .008), (0, .011)], tuple(at_(0, len(pts) - 1) - Vector((0, .005, 0))), mat, 18)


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


def scallop(p, at, rot, size, mat, ribs=8, nu=40, nv=5, thick=.007, deep=.62):
    """A shell to stand a light in: its foot at the wall, its two sides against it, and open above."""
    m = place(at, rot)

    def point(u, v):
        a = math.radians(84 - 168 * u)
        fan = math.cos(math.pi * ribs * u) ** 2
        L = size * (.80 + .20 * math.cos(a)) * (1 - .05 * fan * v)
        out = deep * size * math.sin(v * 1.35) * max(0, math.cos(a * 1.07)) ** .75 - .085 * size * fan * v ** .7 * math.cos(a) ** .5
        return m @ Vector((math.sin(a) * L * v, math.cos(a) * L * v, .006 + max(0, out)))
    leaf(p, point, nu, nv, mat, thick)
    return point


def popped(size):
    """A great deal of popcorn, seen from above, going on for ever."""
    some = np.random.default_rng(8)
    high = np.zeros((size, size))
    tint = np.ones((size, size))
    for i in range(1500):
        cx, cy, a = some.integers(size), some.integers(size), some.uniform(0, 6.28)
        base, shade = some.uniform(.2, .9), some.choice((1, 1, 1, .72))
        for k in range(some.integers(2, 5)):
            q = some.uniform(8, 13) * size / 512
            n = int(q) + 1
            y, x = np.mgrid[-n:n + 1, -n:n + 1]
            up = base + .55 * np.sqrt(np.clip(1 - (x * x + y * y) / (q * q), 0, 1))
            up[x * x + y * y > q * q] = 0
            at_ = np.ix_((cy + int(math.sin(a + k * 2) * 8) + y[:, 0]) % size, (cx + int(math.cos(a + k * 2) * 8) + x[0]) % size)
            over = up > high[at_]
            high[at_] = np.where(over, up, high[at_])
            tint[at_] = np.where(over, shade, tint[at_])
    light = np.clip(.50 + .36 * high + .10 * (high - np.roll(high, (3, 3), (0, 1))) / .2, .3, 1)
    return np.stack([light, light * (.55 + .42 * tint), light * (.15 + .72 * tint)], 2)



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



picture_of("veneer_c", 1024, veneer)
picture_of("popped_c", 512, popped)

r.mat("plum", "#3a1f33", tex="skim", tile=2.6, gloss=.15)
r.mat("midnight", "#141a33", tex="skim", tile=3, gloss=.1)
r.mat("pile", "#5b2436", tex="carpet", tile=1.4, gloss=.04)
r.mat("drape", "#8c2338", tex="cloth", tile=.9, gloss=.18, wrap=.6, twosided=True)
r.mat("drape_gold", "#c08a3c", tex="cloth", tile=.5, gloss=.4, wrap=.5, twosided=True)
r.mat("sofa_red", "#9b2f3f", tex="cloth", tile=.5, gloss=.15, wrap=.6)
r.mat("sofa_teal", "#1f5b63", tex="cloth", tile=.5, gloss=.15, wrap=.6)
r.mat("ochre", "#c98f3a", tex="cloth", tile=.5, gloss=.12, wrap=.6)
r.mat("padding", "#6a3358", tex="cloth", tile=.6, gloss=.15, wrap=.5)
r.mat("veneer", "#f2dcc6", tex="veneer", tile=.9, gloss=.5)
r.mat("shell_glass", "#d9b98a", gloss=.6, glow="#ffb869", power=.62)
r.mat("star", "#60594a", glow="#ffe9c0", power=1.0)
r.mat("corn", "#f4e3b0", gloss=.3, wrap=.5)
r.mat("corn_dark", "#e0b860", gloss=.3, wrap=.5)
r.mat("corn_pile", "#fff4d6", tex="popped", tile=.34, gloss=.2, wrap=.4, relief=False)
r.mat("stripe", "#c23b3b", gloss=.35)
r.mat("tub", "#f1e8d6", gloss=.35)
r.mat("crack", "#dcecee", shader="Glass", alpha=.62, gloss=.8)
r.mat("cinder", "#ffffff", gloss=.04)
r.mat("wick", "#ff9a40", glow="#ff9434", power=1.25)
r.mat("beam", shader="Beam", props={"_Color": "#c8b8e8*0.10", "_Length": 10.2})

plan = [(3.0, 0), (6.6, 2.6), (7.3, 8.2), (6.0, 13.6), (-5.6, 14.0), (-7.2, 9.0), (-6.4, 3.0), (-2.8, 0)]
h = lambda x, z: 5.7 - .028 * x * x + .25 * math.sin(z * .3)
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


# -- walls, floor, ceiling ------------------------------------------------------------------------------------
w = r.part("walls", solid=True)
walls(w, [(plan, ["plum"] * len(plan))], [dict(on=[(0, 7)], ends=((-.9, 0), (.9, 0)), y=(0, 3.2))], h)
box_in(w, plan, -.3, 6.4, "black", door=7)
r.part("floor", solid=True).prism(plan, .2, (0, -.2, 0), "pile")
r.doorframe("walnut", "brass")

lid = r.part("ceiling")
b = bmesh.new()
b.faces.new([b.verts.new((x, 0, z)) for x, z in plan])
for axis, lo, hi in ((0, -7.2, 7.3), (2, 0, 14)):
    n = round((hi - lo) / .75)
    for i in range(1, n):
        at_, way = [0, 0, 0], [0, 0, 0]
        at_[axis], way[axis] = lo + (hi - lo) * i / n, 1
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=at_, plane_no=way)
sky = [[(v.co.x, h(v.co.x, v.co.z), v.co.z) for v in q.verts] for q in b.faces]
b.free()
sky = [q if (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[0])).y < 0 else q[::-1] for q in sky]
skin(lid, [(q, [(x, z) for x, y, z in q]) for q in sky], "midnight")
CROWN = [(0, -.21), (.016, -.205), (.020, -.180), (.030, -.172), (.048, -.120), (.080, -.080), (.094, -.050), (.106, -.046), (.110, -.020), (.110, .03)]
sweep(lid, finer(plan, .8, True), CROWN, "plum", closed=True, lift=h)
sweep(lid, finer(plan, .8, True), [(.0195, -.183), (.028, -.180), (.028, -.170), (.029, -.168)], "brass_dull", closed=True, lift=h)

# Panelling to the height of a hand, with a cap on it; and above it padding, to keep the sound in.
dado = r.part("dado")
line = [(.935, 0), *plan, (-.935, 0)]
sweep(dado, line, [(.030, 0), (.030, .125), (.026, .140), (.014, .148), (.014, .930), (.022, .940), (.030, .950), (.030, .985), (.024, 1.0), (0, 1.0)], "veneer")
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
            sweep(dado, [(half, .30), (-half, .30), (-half, -.30), (half, -.30)], [(0, 0), (0, .004), (-.006, .009), (-.016, .010), (-.020, .005), (-.026, .004), (-.026, 0)], "veneer", closed=True, wall=True, at=tuple(m.translation), rot=(0, yaw_of(e), 0))


def quilt(e, s, wide, y0=1.10, y1=3.42):
    """A panel of padding in upright rolls, with a brass bead round it."""
    m = spot_on(e, s)
    n = max(3, round(wide / .15))
    roll = wide / n
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    cols = []
    for i in range(n):
        for k in range(4 if i < n - 1 else 5):
            t = -1 + 2 * k / 4
            cols.append((-wide / 2 + roll * (i + k / 4), .012 + .048 * math.sqrt(max(0, 1 - t * t * .96))))
    rows = [(y0, .3), (y0 + .03, 1), (y1 - .03, 1), (y1, .3)]
    faces = []
    for (xa, za), (xb, zb) in zip(cols, cols[1:]):
        for (ya, ka), (yb, kb) in zip(rows, rows[1:]):
            faces.append(([q(xa, ya, za * ka), q(xb, ya, zb * ka), q(xb, yb, zb * kb), q(xa, yb, za * kb)], [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]))
    skin(padding, faces, "padding")
    sweep(padding, rounded(wide + .004, y1 - y0 + .004, .012, 2, 0, (y0 + y1) / 2), [(0, 0), (0, .020), (-.006, .026), (-.016, .026), (-.022, .020), (-.022, 0)], "brass_dull", closed=True, wall=True,
          at=tuple(m.translation), rot=(0, yaw_of(e), 0))


padding = r.part("padding")
for e, s, wide in ((0, 1.02, 1.35), (0, 3.45, 1.45), (1, 1.28, 1.6), (1, 3.70, 1.05), (2, .95, 1.35), (2, 2.75, 1.35), (4, 2.95, 1.2), (4, 4.45, 1.2), (5, .62, .95), (5, 3.0, 1.75), (5, 5.45, .95), (6, .98, 1.4), (6, 3.42, 1.35)):
    quilt(e, s, wide, y1=3.42 if e != 2 else 3.3)

# What has been on, or will be, either side of the door, each with its own small lamp.
r.mat("prints", "#ffffff", tex="prints_x", relief=False, gloss=.4)
bills = r.part("bills", thin=True)
for x, k in ((-1.86, 3), (1.95, 15)):
    f.picture(bills, (x, 2.16, .002), (1.0, 1.0), "black", "brass", border=.075, deep=.04)
    bills.card(1.0, 1.0, (x, 2.16, .0185), "prints", uv_box=(k % 4 / 4 + .002, 1 - (k // 4 + 1) / 4 + .002, k % 4 / 4 + .248, 1 - k // 4 / 4 - .002))
    bills.tube([(x, 2.80, .004), (x, 2.86, .10), (x, 2.84, .17)], .008, "brass", 6, caps=False)
    bills.tube([(x - .22, 2.83, .175), (x + .22, 2.83, .175)], .024, "brass", 10)
    r.light((x, 2.72, .42), "#ffd9a8", .5, 2.4, bulb=.12)

# -- the screen, and the wall it hangs on ----------------------------------------------------------------------
r.part("picture", (0, SY, SZ), (0, 180, 0), loose=True, lm=0, screen=dict(light=dict(colour="#c79ac0", power=14, reach=15, bulb=1.4, at=[0, 0, 1.4]))).card(SW, SH_, (0, 0, 0), "screen")
back = r.part("proscenium", solid=True)
xs = [-5.93, -5.4, -4.9, -4.4, -3.93] + [-3.93 + 7.86 * i / 16 for i in range(1, 16)] + [3.93, 4.4, 4.9, 5.5, 6.16]
for mat, want in (("black", lambda x: abs(x) < 3.93), ("plum", lambda x: abs(x) > 3.93)):
    skin(back, [([(a, .55, WZ), (a, h(a, WZ) + .03, WZ), (b, h(b, WZ) + .03, WZ), (b, .55, WZ)], [(a, .55), (a, h(a, WZ)), (b, h(b, WZ)), (b, .55)]) for a, b in zip(xs, xs[1:]) if want((a + b) / 2)], mat, smooth=False)
sweep(back, rounded(SW + .044, SH_ + .044, .010, 2, 0, SY), [(0, 0), (0, .036), (-.005, .042), (-.017, .042), (-.023, .036), (-.023, 0)], "brass", closed=True, wall=True, at=(0, 0, WZ), rot=(0, 180, 0))
for s in (-1, 1):
    # Three steps either side, reeded, each lower than the last.
    for x, wide, deep, top in ((4.07, .26, .20, 4.92), (4.32, .24, .145, 4.66), (4.55, .22, .09, 4.34)):
        bar(back, (wide, top - .61, deep + .02), (s * x, (top + .61) / 2, WZ - deep / 2 + .01), "veneer", bevel=.008, grain=1)
        bar(back, (wide + .024, .035, deep + .036), (s * x, top + .0175, WZ - deep / 2 + .002), "brass", bevel=.006)
        bar(back, (wide - .004, .20, deep + .034), (s * x, .72, WZ - deep / 2 - .002), "veneer", bevel=.008)
        for k in (-1, 0, 1):
            back.cyl(.021, top - .62 - .28, (s * x + k * .062, .84, WZ - deep), "brass_dull" if k == 0 else "veneer", seg=10, bevel=.012)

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


for i in range(15):
    q, yaw = along_front(.35 + (reach - .7) * i / 14, .004)
    bar(stage, (.05, .375, .016), (q.x, .3125, q.y), "veneer", (0, yaw, 0), .004, grain=1)
    if i < 14:
        q, yaw = along_front(.35 + (reach - .7) * (i + .5) / 14, .004)
        stage.lathe([(.050, 0), (.050, .006), (.040, .012), (0, .008)], (q.x, .3125, q.y), "brass_dull", 18, (90, yaw, 0))
feet = r.part("footlights", touch=dict(sounds=["tink_0", "tink_1"], volume=.25, size=[2.9, .2, .5], at=[0, .72, 11.75]))
for i in range(9):
    q, yaw = along_front(1.35 + (reach - 2.7) * i / 8, -.16)
    m = place((q.x, .62, q.y), (0, yaw, 0))
    scallop(feet, tuple(m @ Vector((0, .010, -.012))), (0, yaw, 0), .105, "brass", 7, 14, 3, .003, .5)
    bar(feet, (.17, .010, .07), tuple(m @ Vector((0, .006, -.028))), "brass_dull", (0, yaw, 0), .003)
    feet.lathe([(.008, 0), (.010, .012), (.017, .028), (.014, .042), (0, .050)], tuple(m @ Vector((0, .010, -.030))), "bulb_warm", 8)

# -- cloth -----------------------------------------------------------------------------------------------------
TZ, TIE = 12.45, 1.25
for s in (-1, 1):
    # The one by the fire bucket is the one that burns. It was never treated for it.
    d = r.part("drape", (s * 4.35, .62, TZ), loose=False, touch=dict(sounds=["cloth_0", "cloth_1", "rustle_0"], volume=.4),
               burn=dict(takes=16, burnt="drape_ash", flame=2.2) if s > 0 else None)

    def fold(u, v, s=s):
        """Eleven pleats, drawn aside at the height of an elbow. u goes from the picture to the wall."""
        X = 3.97 + 1.75 * u
        y = v * (h(X, TZ) - .138 - .62)
        t = (y - TIE) / (h(X, TZ) - .138 - .62 - TIE)
        pull = math.cos(max(0, t) * math.pi / 2) ** 1.6 if t > 0 else .55 + .45 * (y / TIE) ** 2
        X = 3.97 + .93 * pull + (1.75 - 1.20 * pull) * u
        z = (.040 + .040 * pull) * math.sin(u * 22 * math.pi) * (1 + .15 * math.sin(5 * u + 3 * v)) - .03 * pull
        return Vector((s * (X - 4.35 + .010 * math.sin(u * 44 * math.pi)), .002 + y, z))
    d.sheet(lambda u, v: fold(u if s > 0 else 1 - u, .022 + .978 * v), 77, 13, "drape", uv_scale=(2.9 / .9, 4.4 / .9))
    d.sheet(lambda u, v: fold(u if s > 0 else 1 - u, v * .022), 77, 1, "drape_gold")
    band = [(5.175 + .305 * math.cos(a), .118 * math.sin(a) - .03) for a in (2 * math.pi * k / 28 for k in range(28))]
    lean_ = lambda X: .10 * (X - 5.175)
    rows = [[(s * (X - 4.35), TIE + dy + lean_(X), z) for X, z in band] for dy in (-.045, .045)]
    faces = [[rows[0][k], rows[0][(k + 1) % 28], rows[1][(k + 1) % 28], rows[1][k]] for k in range(28)]
    skin(d, [(q if s < 0 else q[::-1], None) for q in faces], "drape_gold")
    for row in rows:
        hoop(d, row, .009, "drape_gold", 6)
    d.tube([(s * 1.12, TIE + .03, .04), (s * 1.16, TIE + .035, .30), (s * 1.16, TIE + .035, WZ - TZ)], .008, "brass", seg=8)
    d.lathe([(.035, 0), (.033, .008), (.010, .012)], (s * 1.16, TIE + .035, WZ - TZ), "brass", 20, (-90, 0, 0))
    x, y, z = s * .66, TIE - .05, -.125
    d.tube([(x, y + .03, z + .02), (x, y - .10, z)], .006, "drape_gold", seg=6)
    d.lathe([(.034, -.17), (.030, -.06), (.016, -.030), (.024, -.012), (.012, .010), (0, .014)], (x, y - .10, z), "drape_gold", 18)
    if s > 0:
        # Afterwards: a black rag along the rail, the hook that held the cord, and a good deal of ash on the boards.
        # The heap keeps off the edge of the stage, and the rag is measured from the heap.
        f.ash(r, (s * 4.35 + .45, .6225, TZ - .02), .38, 14, name="drape_ash")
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
for s in (-1, 1):
    for i in range(12):
        x = s * (3.99 + 1.72 * i / 11)
        y = h(x, TZ) - .1165
        hoop(val, [(x, y + math.cos(a) * .031, TZ + math.sin(a) * .031) for a in (2 * math.pi * k / 11 for k in range(11))], .0032, "brass_dull", 3)
BZ = 12.30
q = [[(x, y + a, BZ + c) for a, c in ((.02, -.022), (-.07, -.022), (-.07, .022), (.02, .022))] for x, y, _ in curve_(BZ, 0, 24)]
skin(val, [([q[i][k], q[i + 1][k], q[i + 1][k + 1], q[i][k + 1]], None) for i in range(24) for k in range(3)], "veneer")


def swag(xa, xb, deep):
    def point(u, v):
        x = xb + (xa - xb) * u
        full = max(0, math.sin(math.pi * u)) ** .7
        y = h(x, BZ) - .012 - v * (.05 + deep * full)
        return Vector((x, y, BZ - .030 - .10 * full * math.sin(v * 2.7) - .020 * full * math.sin(v * 7.5 * math.pi) * (.4 + .6 * v)))
    val.sheet(point, 18, 15, "drape")
    val.tube([point(k / 18, 1) for k in range(19)], .009, "drape_gold", seg=6)
    val.sheet(lambda u, v: point(u, 1) - Vector((0, v * .055, .003 * math.sin(u * 140))), 30, 1, "drape_gold")


for xa, xb, deep in ((-1.32, 1.32, .47), (1.32, 3.92, .33), (-3.92, -1.32, .33), (3.92, 6.20, .52), (-6.04, -3.92, .52)):
    swag(xa, xb, deep)
for s in (-1, 1):
    def tail(u, v, s=s):
        X = 3.90 + .40 * u
        return Vector((s * X, h(X, BZ) - .012 - v * (.62 + .75 * u), BZ - .075 - .035 * math.sin(u * 7 * math.pi) - .02 * v))
    val.sheet(lambda u, v: tail(1 - u if s > 0 else u, v), 28, 4, "drape")
    val.tube([tail(k / 28, 1) for k in range(29)], .008, "drape_gold", seg=4)
for x in (-3.98, -1.32, 1.32, 3.98):
    val.lathe([(.062, 0), (.062, .020), (.050, .032), (.040, .026), (.020, .040), (0, .044)], (x, h(x, BZ) - .075, BZ - (.12 if abs(x) > 2 else .028)), "drape_gold", 16, (-90, 0, 0))
    if abs(x) > 2:
        val.cyl(.03, .10, (x, h(x, BZ) - .075, BZ - .125), "drape_gold", seg=12, rot=(90, 0, 0))


# -- somewhere to be ------------------------------------------------------------------------------------------
# A nest: a mattress with a bolster round it, in ten pieces with piping between, and too many cushions.
CX, CZ = .2, 8.3
nest = r.part("nest", (CX, 0, CZ), solid=True, lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.25, size=[3, .5, 3], at=[0, .3, 0]))


def rim(a, out=0):
    return Vector((math.cos(a) * (2.55 + out) * (1 + .06 * math.sin(3 * a)), 0, math.sin(a) * (1.75 + out) * (1 + .08 * math.cos(2 * a))))


def bed(u, v):
    """The mattress: stitched round and across, in line with the bolster, and stuffed in between."""
    q = rim(2 * math.pi * u, -.12) * v
    return (q.x, .20 + .062 * abs(math.sin(5 * math.pi * v)) ** .6 * (.25 + .75 * abs(math.sin(10 * math.pi * u)) ** .4), q.z)


nest.sheet(lambda u, v: bed(1 - u, v), 80, 15, "ochre")
for i in range(10):
    for v in (.4, .8):
        nest.lathe([(.020, -.012), (.017, .006), (0, .011)], bed(i / 10, v), "drape_gold", 8)
SIDES = 14
for k in range(10):
    rows = []
    for t in range(7):
        a = 2 * math.pi * (k + t / 6) / 10
        c, way = rim(a), (rim(a + .01) - rim(a - .01)).normalized()
        out = Vector((way.z, 0, -way.x))
        fat = .262 * (1 - .10 * abs(2 * t / 6 - 1) ** 5) * (1 + .03 * math.sin(k * 2.1))
        row = []
        for i in range(SIDES):
            g = 2 * math.pi * i / SIDES
            y = .235 + math.sin(g) * fat
            row.append(c + out * math.cos(g) * fat * 1.06 + Vector((0, max(.004, y), 0)))
        rows.append(row)
    skin(nest, [([rows[t][i], rows[t][(i + 1) % SIDES], rows[t + 1][(i + 1) % SIDES], rows[t + 1][i]], None) for t in range(6) for i in range(SIDES)], "sofa_teal", soft_to=80)
    hoop(nest, [q + Vector((0, .004, 0)) for q in rows[0]], .010, "drape_gold", 4)
COLOURS = ("sofa_red", "drape_gold", "sofa_teal", "velvet_blue", "ochre", "padding")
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
    settle(nest, lambda: pillow(nest, size, (q.x, 1.2, q.z), (up, yaw, dice.uniform(-12, 12)), COLOURS[i % 6], thick=.40, n=7, pipe=.006, pipe_mat="drape_gold" if i % 6 != 1 else "sofa_red"), .018)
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
    """Three seats, a rounded back, brass toes."""
    p = r.part("sofa", at, (0, yaw, 0), solid=True, lm=0)
    for x in (-1.0, 0, 1.0):
        for z in (-.30, .31):
            p.lathe([(.013, 0), (.017, .006), (.026, .095), (.034, .110)], (x, .002, z), "brass", 10)
    bar(p, (2.12, .045, .72), (0, .130, 0), "veneer", bevel=.006)
    pad(p, (2.10, .20, .80), (0, .245, .0), cloth, r_=.03, puff=(0, 0, .006), n=2)
    for s in (-1, 1):
        pad(p, (.20, .47, .86), (s * 1.035, .385, .0), cloth, r_=.085, puff=(.008, .012, .012), n=3, rot=(0, 0, -s * 4))
    for k in (-1, 0, 1):
        pad(p, (.612, .15, .66), (k * .616, .413, .09), cloth, r_=.045, puff=(.003, .020, .012), n=3, pipe=.006, pipe_mat=piping, dent=.012)
        pad(p, (.606, .46 + (.03 if k == 0 else 0), .17), (k * .616, .690 + (.015 if k == 0 else 0), -.215), cloth, both=False, r_=.06, puff=(.003, .012, .03), n=3, pipe=.006, pipe_mat=piping, rot=(-13, 0, 0))
    pad(p, (1.98, .62, .15), (0, .565, -.350), cloth, r_=.06, puff=(0, .03, .01), n=4, rot=(-7, 0, 0))
    for dx in (-.6, 0, .6):
        r.spot("seat", tuple(place(at, (0, yaw, 0)) @ Vector((dx, .46, .02))), (0, yaw, 0), name="sofa")
    return p


one = settee((-3.9, .36, 4.75), 8, "sofa_red", "drape_gold")
two = settee((4.15, .36, 4.55), -11, "sofa_teal", "drape_gold")
settle(one, lambda: pillow(one, .40, (-.78, 1.3, .02), (-28, 16, 9), "sofa_teal", chop=.08, pipe_mat="drape_gold"), .02)
settle(two, lambda: pillow(two, .42, (.76, 1.3, .02), (-28, -18, -7), "ochre", chop=.08, pipe_mat="sofa_red"), .02)
for x, z, c, y in ((-4.85, 8.9, "ochre", 40), (4.7, 8.9, "sofa_red", -40), (-3.75, 7.05, "sofa_teal", 30)):
    b = r.part("beanbag", (x, 0, z), solid=True, lm=0, touch=dict(sounds=["cloth_1"], volume=.25))
    beanbag(b, c, 1.0, y)
    r.spot("seat", (x, .35, z), (0, y, 0), name="beanbag", lie=True)


def kernel(p, at, size, mat, lobes=3):
    """Popped corn: three lobes and a bit of the skin."""
    a = dice.uniform(0, 6.28)
    for k in range(lobes):
        g = a + k * 2.1
        p.ball(size * dice.uniform(.55, .75), (at[0] + math.cos(g) * size * .5, at[1] + dice.uniform(-.2, .3) * size, at[2] + math.sin(g) * size * .5), mat, seg=3)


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
        for i in range(17):
            a, g = i * 2.4, (i / 17) ** .5
            kernel(p, (at[0] + math.cos(a) * .046 * g, at[1] + .135 + .024 * (1 - g * g), at[2] + math.sin(a) * .046 * g), .0140, "corn" if i % 4 else "corn_dark")
    elif corn:
        for i in range(6):
            a, g = i * 2.4, (i / 6) ** .5
            kernel(p, (at[0] + math.cos(a) * .030 * g, at[1] + .016, at[2] + math.sin(a) * .030 * g), .0115, "corn" if i % 3 else "corn_dark")


# A little table at the end of each sofa.
for x, z, y in ((-5.62, 4.45, 0), (5.72, 4.95, 0)):
    t = r.part("side_table", (x, .362, z), solid=True, touch=dict(sounds=["wood_1", "tink_1"], volume=.25))
    t.lathe([(.150, 0), (.152, .006), (.146, .014), (.050, .026), (.020, .040)], (0, 0, 0), "brass_dull", 28)
    t.lathe([(.016, .030), (.013, .20), (.020, .24), (.020, .26), (.013, .30), (.014, .47), (.040, .492), (.075, .500)], (0, 0, 0), "brass", 14)
    t.lathe([(.190, .500), (.200, .505), (.200, .518), (.194, .524), (0, .524)], (0, 0, 0), "veneer", 40)
    hoop(t, [(math.cos(a) * .200, .512, math.sin(a) * .200) for a in (2 * math.pi * k / 40 for k in range(40))], .0045, "brass", 6)
    if x < 0:
        bucket(t, 1, (.03, .524, -.04))
    else:
        t.lathe([(.030, .5245), (.033, .530), (.038, .622), (.0355, .622), (.031, .534), (0, .534)], (-.04, 0, .03), "glass_clear", 28)
        t.lathe([(.0355, .602), (0, .602)], (-.04, 0, .03), "drape_gold", 28, caps=False)
        t.tube([(-.055, .537, .035), (-.012, .700, .018)], .0028, "stripe", seg=8)
        t.lathe([(.052, .524), (.052, .527), (0, .527)], (-.04, 0, .03), "drape", 28)
        # Somebody has left their lighter, and left it alight. There is a bucket for that, by the stage.
        li = r.part("lighter", (x + .085, .3625 + .524, z - .065), (0, -28, 0), smooth_angle=50,
                    grab=dict(name="Lighter", mass=.06, tags_out=["Fire", "Hot"], tip=[0, .088, 0], radius=.035, sounds=["click"], home_after=90))
        bar(li, (.0375, .0350, .0125), (0, .0175, 0), "steel", bevel=.0026)
        bar(li, (.0345, .0030, .0098), (0, .0362, 0), "steel", bevel=.0008)
        bar(li, (.0200, .0165, .0088), (-.0045, .0455, 0), "steel", bevel=.0030)                       # the chimney round the wick
        for k in (-1, 0, 1):
            for up in (.0425, .0480):
                li.cyl(.0013, .0092, (-.0045 + k * .0052, up, -.0046), "ink", seg=6, rot=(90, 0, 0))
        li.cyl(.0046, .0052, (.0105, .0470, -.0026), "steel", seg=12, rot=(90, 0, 0), facets=True)     # the wheel, and what it is held by
        bar(li, (.0040, .0080, .0070), (.0108, .0405, 0), "steel", bevel=.0008)
        lid_ = place((.0190, .0352, 0), (0, 0, -98))
        bar(li, (.0375, .0190, .0125), tuple(lid_ @ Vector((-.0188, .0098, 0))), "steel", (0, 0, -98), .0026)
        bar(li, (.0040, .0100, .0060), (.0192, .0350, 0), "steel", bevel=.0010)
        li.lathe([(0, .0520), (.0034, .0560), (.0056, .0640), (.0050, .0730), (.0028, .0840), (.0010, .0930), (0, .0965)], (-.0045, 0, 0), "wick", 10, caps=False, lean=(.0015, .0008))

# -- popcorn: the cart does not stop ---------------------------------------------------------------------------
CART = ((-2.55, 0, 2.05), (0, 62, 0))
ct = place(*CART)
c = r.part("cart", *CART, solid=True)
BW, BD, B0, B1 = .92, .56, .325, .872
for faces_ in (0, 1):
    # Painted boards, red and cream by turns, all the way round.
    some = []
    for a, b, n in (((-BW / 2, -BD / 2), (BW / 2, -BD / 2), 9), ((BW / 2, -BD / 2), (BW / 2, BD / 2), 5), ((BW / 2, BD / 2), (-BW / 2, BD / 2), 9), ((-BW / 2, BD / 2), (-BW / 2, -BD / 2), 5)):
        for k in range(n):
            if k % 2 != faces_:
                continue
            p, q = Vector(a).lerp(Vector(b), k / n), Vector(a).lerp(Vector(b), (k + 1) / n)
            some.append(([(p.x, B0, p.y), (p.x, B1, p.y), (q.x, B1, q.y), (q.x, B0, q.y)], None))
    skin(c, some, "tub" if faces_ else "stripe", smooth=False)
bar(c, (BW - .004, .012, BD - .004), (0, B0 + .008, 0), "veneer", bevel=0)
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
            mid = [L(t, EX * .72 + RX * .28, EZ * .72 + RZ * .28, Y0 + (Y1 - Y0) * .20) for t in (t0, t1)]
            roof.append(([L(t0, EX, EZ, Y0), mid[0], mid[1], L(t1, EX, EZ, Y0)], None))
            roof.append(([mid[0], L(t0, RX, RZ, Y1), L(t1, RX, RZ, Y1), mid[1]], None))
            half = lambda out: [L(t0, EX + out, EZ + out, Y0)] + [L(t1 + (t0 - t1) * (.5 - .5 * math.cos(math.pi * i / 8)), EX + out, EZ + out, Y0 - .055 * math.sin(math.pi * i / 8) ** .7) for i in range(7, 0, -1)] + [L(t1, EX + out, EZ + out, Y0)]
            flaps += [(half(.004)[::-1], None), (half(-.001), None)]
    for some in (roof, flaps):
        skin(c, some, "tub" if tone else "stripe", smooth=False)
sweep(c, rounded(2 * EX + .008, 2 * EZ + .008, .004, 1), [(0, Y0 - .010), (-.010, Y0 - .006), (-.010, Y0 + .006), (0, Y0 + .010)][::-1], "brass", closed=True)
bar(c, (2 * RX + .03, .020, 2 * RZ + .03), (0, Y1 + .004, 0), "brass", bevel=.006)
c.lathe([(.030, 0), (.022, .012), (.012, .022), (.012, .040), (.034, .062), (.040, .085), (.030, .108), (.010, .122), (0, .150)], (0, Y1 + .012, 0), "brass", 24)
for x in (-.28, .28):
    c.lathe([(.018, .10), (.018, .072), (.014, .064)][::-1], (x, Y0 - .115, 0), "brass_dull", 16)
    c.lathe([(0, 0), (.016, .008), (.025, .026), (.022, .046), (.013, .066)], (x, Y0 - .115, 0), "bulb_warm", 20, caps=False)
# The kettle, hung from the roof, tipped a little, with its lid up.
km = place((-.08, 1.40, 0), (0, 0, -14))
kp = tuple(km.translation)
c.lathe([(0, -.115), (.060, -.110), (.108, -.070), (.122, -.010), (.118, .045), (.122, .052), (.122, .060), (.114, .060), (.112, .045), (.114, -.008), (.10, -.062), (.05, -.10), (0, -.103)], kp, "steel", 24, (0, 0, -14))
for s in (-1, 1):
    c.tube([(-.08, 1.40, s * .118), (-.08, 1.40, s * .150), (-.08, 1.654, s * .150)], .006, "steel", seg=8)
c.lathe([(.118, .0), (.090, .018), (.020, .030), (.012, .036), (.014, .048), (0, .054)], tuple(km @ Vector((-.114, .066, 0))), "steel", 24, (0, 0, 76))
c.lathe([(.112, .001), (.088, .014), (0, .026)][::-1], tuple(km @ Vector((-.114, .066, 0))), "steel", 24, (0, 0, 76), caps=False)
c.curve([(-.10, 1.52, .150), (-.20, 1.56, .19), (-.30, 1.62, .20), (-.32, 1.655, .20)], .004, "ink", seg=6, steps=4)


def heap(u, v):
    a = 2 * math.pi * u
    x, z = math.cos(a) * .395 * v, math.sin(a) * .228 * v
    if v > .5:
        # It fills the corners of the case.
        k = 1 + (min(.395 / max(1e-6, abs(math.cos(a)) * .395), .228 / max(1e-6, abs(math.sin(a)) * .228)) - 1) * (v - .5) * 1.5
        x, z = x * k, z * k
    return Vector((x, .893 + .25 * (1 - v ** 1.7) + .017 * math.sin(x * 83 + z * 31) * math.sin(z * 97 - x * 17) * min(1, 4 - 4 * v), z))


corn = r.part("cart_corn", *CART, smooth_angle=50)
for i in range(74):
    a, g = i * 2.39996, ((i + .5) / 74) ** .5
    q = heap(a / 2 / math.pi, g * .97)
    kernel(corn, (q.x, q.y + .008, q.z), dice.uniform(.019, .026), "corn" if i % 5 else "corn_dark", 2)
corn.sheet(lambda u, v: heap(1 - u, v), 40, 8, "corn_pile")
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
sh_ = r.part("shelf", *CART, solid=True)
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
    bucket(r.part("popcorn", (x, y, z), (0, i * 33, 0), edible=dict(stages=[f"popcorn_low{n}"], returns=15, name="Popcorn"), smooth_angle=60), 1)
    bucket(r.part("popcorn_low", (x, y, z), (0, i * 33, 0), loose=True), .4)

# A fire bucket, as there was in every house like this. Round underneath, so that nobody borrows it to stand on a floor.
bm_ = spot_on(2, 3.86, 1.24, .185)
fb = r.part("fire_bucket", tuple(bm_.translation), (0, yaw_of(2), 0), smooth_angle=50,
            grab=dict(name="Fire bucket", mass=1.2, pour=dict(lip=[0, .27, .15], tags=["Water", "Wet"]), sounds=["metal_1", "metal_2"], volume=.4, home_after=60), turned=True)
fb.lathe([(0, 0), (.036, .004), (.062, .018), (.078, .044), (.140, .258), (.1405, .262)], (0, 0, 0), "stripe", 20, caps=False)
fb.lathe([(.1405, .262), (.1455, .264), (.1475, .269), (.1450, .274), (.1400, .2735), (.1365, .268)], (0, 0, 0), "stripe", 20, caps=False)
fb.lathe([(.1365, .268), (.114, .188), (.096, .125)], (0, 0, 0), "tub", 20, caps=False)
fb.lathe([(.1155, 0), (.07, .001), (0, 0)], (0, .190, 0), "water_clear", 20, caps=False)
for s in (-1, 1):
    bar(fb, (.006, .040, .030), (s * .1395, .238, 0), "steel", (0, 0, -s * 16), .002)
    fb.cyl(.006, .012, (s * .140, .243, 0), "steel", seg=10, rot=(0, 0, -s * 90))
fb.curve([(-.151, .243, 0), (-.152, .30, 0), (-.105, .375, 0), (0, .408, 0), (.105, .375, 0), (.152, .30, 0), (.151, .243, 0)], .0042, "steel", seg=5, steps=3)
hk = lambda x, y, z: tuple(bm_ @ Vector((x, y, z)))
bar(padding, (.050, .110, .012), hk(0, .425, -.179), "brass", (0, yaw_of(2), 0), .003)
padding.curve([hk(0, .440, -.175), hk(0, .425, -.10), hk(0, .396, -.02), hk(0, .397, .012), hk(0, .425, .026)], .0065, "brass", seg=6, steps=3)

# -- light: shells up the walls, and a ceiling that remembers being outdoors -------------------------------------
for e, s, y in ((1, 2.6, 2.5), (1, 4.8, 2.62), (5, 1.6, 2.55), (5, 4.4, 2.45), (6, 2.2, 2.6), (0, 2.2, 2.52)):
    m, yaw = spot_on(e, s, y), yaw_of(e)
    p = r.part("shell", tuple(m.translation), (0, yaw, 0), touch=dict(sounds=["tink_0", "tink_2"], volume=.3),
               lamp=dict(bulb="shell_glass", light=dict(colour="#ffbe82", power=2.4, reach=6, bulb=.2, at=[round(v, 3) for v in place((0, 0, 0), (0, yaw, 0)) @ Vector((0, .45, .32))])))
    shape = scallop(p, (0, 0, 0), (0, 0, 0), .40, "shell_glass")
    p.lathe([(.062, 0), (.062, .008), (.050, .014), (.040, .014)], (0, .150, 0), "brass", 20, (90, 0, 0))
    p.tube([(0, .150, .010), (0, .150, .070), (0, .165, .078)], .010, "brass", seg=6)
    p.lathe([(.016, 0), (.020, .006), (.020, .034), (.015, .038)], (0, .160, .078), "brass", 12)
    p.lathe([(.013, 0), (.030, .034), (.028, .058), (.012, .072), (0, .075)], (0, .195, .078), "shell_glass", 12)  # of the same stuff as the shell, so that both go out
    # Leading in the furrows, as far as the foot.
    for i in range(1, 8):
        p.tube([shape((i) / 8, v) + Vector((0, 0, .002)) for v in (.12, .4, .7, 1)], .0035, "brass", seg=5)
    # A brass foot that the fan grows out of, screwed to the wall.
    p.lathe([(0, -.050), (.018, -.046), (.026, -.032), (.018, -.020), (.036, -.006), (.050, .022), (.046, .034)], (0, 0, 0), "brass", 20, scale=(1.2, 1, 1))
    r.light(tuple(m @ Vector((0, .45, .32))), "#ffbe82", 3.8, 8, bulb=.2)
st = r.part("stars", lm=0)
HARE = [(-.34, .50), (-.50, .82), (-.54, 1.15), (-.40, 1.52), (-.20, 1.12), (-.10, .60), (.10, .60), (.20, 1.05), (.42, 1.36), (.64, 1.20), (.50, .85), (.34, .50),
        (.58, .12), (.52, -.32), (.22, -.62), (-.22, -.62), (-.52, -.32), (-.58, .12), (-.22, .02), (.22, .02), (0, -.24)]
placed = [(.3 + x * 1.05, 6.6 - y * 1.05, .024 if i < 18 else .030) for i, (x, y) in enumerate(HARE)]
while len(placed) < 128:
    x, z = rng.uniform(-6.3, 6.4), rng.uniform(.5, 11.9)
    if not within((x, z), [(a * .955, .25 + b * .96) for a, b in plan]) or min(math.dist((x, z), q[:2]) for q in placed) < .22 or (abs(x - .3) < 1.0 and abs(z - 6.2) < 1.5 and rng.random() < .8):
        continue
    placed.append((x, z, rng.choice((.008, .010, .013, .018))))
for x, z, size in placed:
    st.ball(size, (x, h(x, z) - size * .25, z), "star", seg=3)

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
    bar(pj, (.030, .34, .010), (x, SHELF - .180, -.614), "brass", bevel=.003)
    bar(pj, (.030, .010, .52), (x, SHELF - .018, -.355), "brass", bevel=.003)
    pj.curve([(x, SHELF - .33, -.608), (x, SHELF - .24, -.54), (x, SHELF - .10, -.33), (x, SHELF - .022, -.12)], .010, "brass", seg=10, steps=5)
end = outlet(pj, -.44, -.62, 0, y=-.10, plug=True)
flex(pj, [tuple(end), (-.44, -.17, -.555), (-.36, SHELF + .05, -.50), (-.18, SHELF + .022, -.46), at_(-.05, -.04, -.415)], .005)
far = pm @ Vector((0, -.02, .372))
beam = r.part("beam", (0, 0, 0), loose=True, lm=0)
beam.lathe([(.045 + (3.0 - .045) * t, 10.2 * t) for t in (0, .08, .25, .5, .75, 1)], (0, 4.62 + far.y, .62 + far.z), "beam", 48, (90 + DIP, 0, 0), caps=False, scale=(1, 1, SH_ / SW))
r.spot("sound", (0, 4.6, .7), clip="loop_hum", volume=.10, reach=7, near=1, pitch=1.7)
r.light((0, 4.4, 8), "#7f8ccc", 8, 14, bulb=.8)
r.light((0, 1.0, 11.3), "#ffb066", 1.8, 5, bulb=.4)

# Where you choose what is on: low, so that it is in nobody's way.
LECT = ((1.75, .985, 6.0), (40, -6, 0))
lm_ = place(*LECT)
r.spot("controls", tuple(lm_ @ Vector((0, 0, -.0195))), LECT[1], width=1.15)
post = r.part("lectern", (1.75, 0, 6.0), solid=True)
lp = lambda x, y, z: tuple(place((0, .985, 0), LECT[1]) @ Vector((x, y, z)))
post.lathe([(.200, 0), (.204, .008), (.196, .020), (.150, .034), (.060, .052), (.036, .080)], (0, 0, 0), "brass_dull", 40)
post.lathe([(.030, .050), (.026, .30), (.032, .34), (.040, .36), (.032, .38), (.024, .42), (.021, .80), (.030, .84), (.036, .86), (.028, .90), (.028, .925)], (0, 0, 0), "brass", 24)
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
r.spot("probe", (0, 2.2, 6.6), size=[14.6, 5.9, 14.2], centre=[0, .75, .4])
r.air(ambient="#6e5c78", bounds=((0, 2.8, 7), (14.8, 6.2, 14.4)))

# On the landing: a rope that is not keeping anybody out, and a tub somebody dropped.
v = r.part("rope", porch=True)
for x, s in ((-1.68, 1), (-1.16, -1)):
    v.lathe([(.130, 0), (.134, .006), (.130, .018), (.090, .030), (.034, .046), (.022, .070), (.018, .10), (.017, .82), (.024, .832), (.024, .842), (.017, .852), (.017, .885), (.030, .896), (.042, .920), (.040, .946), (.022, .968), (0, .974)], (x, 0, -.55), "brass", 20)
    ey = Vector((x + s * .030, .862, -.55))
    hoop(v, [ey + Vector((math.cos(a) * .014, math.sin(a) * .014, 0)) for a in (2 * math.pi * k / 14 for k in range(14))], .0035, "brass", 5)
    v.curve([tuple(ey + Vector((s * .008, -.010, 0))), tuple(ey + Vector((s * .020, -.026, 0))), tuple(ey + Vector((s * .030, -.045, 0)))], .0045, "brass", seg=8, steps=4)
    v.lathe([(.010, 0), (.021, .006), (.021, .040), (.017, .044)], tuple(ey + Vector((s * .049, -.084, 0))), "brass", 18, (0, 0, s * 24))
v.curve([(-1.603, .785, -.55), (-1.55, .66, -.55), (-1.42, .575, -.55), (-1.29, .66, -.55), (-1.237, .785, -.55)], .0175, "drape", seg=12, steps=5)
lie = math.degrees(math.atan((.062 - .045) / .130))
t = r.part("dropped", (1.36, .0475, -.62), (0, 30, 90 - lie), porch=True)
bucket(t, 0)
fl = r.part("spill", (1.36, 0, -.62), porch=True)
for i in range(18):
    a, q = i * 2.4, .05 + .20 * (i / 18)
    kernel(fl, (-.20 + math.cos(a) * q, .0125, -.11 + math.sin(a) * q), .0150, "corn" if i % 4 else "corn_dark")
r.save()
