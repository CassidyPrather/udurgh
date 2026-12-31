"""Pixel's room: it is bigger than the wall it is in. Nobody remembers fitting the carpet."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bpy
import bmesh
import crockery
import furniture as f
import numpy as np
from kit import REPO, Room, mix, place, rgb, through as threaded
from mathutils import Vector, noise

r = Room("PixelsOffice", seed=404)
rng = r.random
dice = random.Random(404)  # for what nobody will notice, so that it does not move what they will
fate = random.Random(17)  # and for what becomes of things that are hit, or lit

# -- tools: things the kit does not have --------------------------------------------------------------------


def stretch(mat):
    """These pictures are twice as wide as they are tall; undo that, so that nothing on them is pulled tall."""
    return 2 if r.rig["materials"].get(mat, {}).get("tex") in ("plaster", "skim", "boards") else 1


def skin(p, faces, mat, at=(0, 0, 0), rot=(0, 0, 0), apart=False, **kw):
    """Faces, as (corners, places on the texture in metres or None). Corners go round to the left, seen from outside.
    A third thing to a face is how light it is at each corner, if some are dirtier than others: see tone.
    apart: faces that look different ways share no corners, or walls cut up differently shade each other where they meet."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    tile, k, seen, boxed, washed = r.tile(mat), stretch(mat), {}, True, []

    def corner(q, side=()):
        key = (*(round(c, 5) for c in q), *side)
        if key not in seen:
            seen[key] = b.verts.new(q)
        return seen[key]
    for points, places, *tones in faces:
        side = sum((Vector(a).cross(Vector(b)) for a, b in zip(points, [*points[1:], points[0]])), Vector()).normalized() if apart else ()
        vs = [corner(q, [round(c, 1) + 0.0 for c in side]) for q in points]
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
        washed.append([tones[0][i] for i in keep] if tones else None)
    before = len(p.bm.faces)
    if any(washed) and p.col is None:
        kw.setdefault("colour", "#ffffff")
    p._take(b, mat, place(at, rot), uv="box" if boxed else "keep", **kw)
    if any(washed):
        p.bm.faces.ensure_lookup_table()
        for i, some in enumerate(washed):
            for l, c in zip(p.bm.faces[before + i].loops, some or ()):
                l[p.col] = (*c, 0)
    return p


def tone(light, warm=0.0):
    """What dirt does to a colour: how much of it is left, to the eye, and how much browner that is."""
    return tuple(max(0, min(1, light * (1 - k * warm))) ** 2.2 for k in (0, .10, .32))


def cut(points, places, us, vs):
    """A face cut along lines of its texture, in metres: us upright and vs across."""
    whole = [[(*s, *q) for q, s in zip(points, places)]]
    for axis, marks in ((0, us), (1, vs)):
        for m in marks:
            out = []
            for poly in whole:
                side = [v[axis] - m for v in poly]
                if min(side) > -2e-4 or max(side) < 2e-4:
                    out.append(poly)
                    continue
                for way in (1, -1):
                    half = []
                    for a, b, da, db in zip(poly, poly[1:] + poly[:1], side, side[1:] + side[:1]):
                        if da * way >= 0:
                            half.append(a)
                        if da * db < 0:
                            t = da / (da - db)
                            half.append(tuple(x + (y - x) * t for x, y in zip(a, b)))
                    out.append(half)
            whole = out
    return [([v[2:] for v in poly], [v[:2] for v in poly]) for poly in whole]


def steps_in(step, some, first=0.0):
    """Every so far along, between the least and the most of some."""
    lo, hi = min(some), max(some)
    return [first + step * i for i in range(math.ceil((lo - first) / step - 1e-6), math.floor((hi - first) / step + 1e-6) + 1)]


def lay(p, faces, mat, **kw):
    """Walls and floors as they are now: hung with paper, tiled or painted, and lived with since."""
    return {"paper": hung, "pool_tile": tiled, "pool_band": tiled, "ecru_wall": painted}.get(mat, skin)(p, faces, mat, **kw)


wear = random.Random(85)
STRIP = .6      # how wide the paper comes: three of its zigzags
ROWS = (.105, .28, .62, 1.2, 1.75, 2.85)
papered, bared = [], []


def drift(q, size=1.0):
    return noise.noise(Vector(q) / size + Vector((3.1, 7.7, 1.3)))


def lot(corner, u):
    """What one strip of the paper is like: how light, how warm, and how far it slipped as it was hung."""
    strip = math.floor(u / STRIP)
    own = random.Random(strip * 7919 + round((corner.x * 3 + corner.z * 5) * 10))
    own.random()
    light, warm = .945 + own.gauss(0, .007), .05 + own.uniform(0, .10)
    if own.random() < .06:
        light, warm = light - .020, .32     # from another roll
    return light, warm, own.choice((0, 0, 0, 0, .002, -.003, .004)), own.randrange(4) * .2


def aged(q, a, light, warm, up=True):
    """And what has become of it at q, which is a along the wall."""
    t, w = light + .030 * drift(q, 1.3) + .012 * drift(q, .4), warm + .25 * max(0, drift(q, 2.1))
    if up:
        t -= .13 * max(0, 1 - q[1] / .34) ** 1.5 + .045 * max(0, (q[1] - 2.85) / .5)
        w += .5 * max(0, 1 - q[1] / .34)
        near = min(math.hypot(q[0] - c[0], q[2] - c[1]) for c in CORNERS)
        t -= .075 * math.exp(-(near / .13) ** 2) * math.exp(-((q[1] - 1.2) / .42) ** 2)
        wet = math.hypot(q[0] - LEAK[0], q[2] - LEAK[1])
        if wet < 1.5:
            # Down from the ceiling in runs, some a good way further than others.
            far = (1.5 + 1.3 * noise.noise(Vector((a * 9, 1.7, 0))) + .5 * noise.noise(Vector((a * 23, 4.1, 0)))) * (1 - wet / 1.5) ** .5
            fall = max(0, 1 - (HT - q[1]) / max(.05, far))
            t, w = t - .17 * fall ** .6, w + 1.0 * fall ** .5
    return t, w


def hung(p, faces, mat, **kw):
    """Paper, in strips from the ceiling down. No two are quite of one colour, some do not meet as they should, hands have
    been round the corners, and where there were pictures it is as it was when it was new."""
    out, bare = [], []
    for points, places, *others in faces:
        P = [Vector(q) for q in points]
        i, j = next(((i, i - 1) for i in range(len(P)) if abs(places[i][1] - places[i - 1][1]) < 1e-4 and abs(places[i][0] - places[i - 1][0]) > .02))
        run = (P[i] - P[j]) / (places[i][0] - places[j][0])
        up = Vector((0, 1, 0)) if abs(run.normalized().y) < .1 and max(q.y for q in P) - min(q.y for q in P) > .01 else None
        us = steps_in(STRIP, [u for u, _ in places])
        lo, hi = min(u for u, _ in places), max(u for u, _ in places)
        rows, special = [], []
        if up:
            rows = [*ROWS, *(others[0] if others else ())]     # and wherever a hole beside it begins and ends
            papered.append((P[j], run, places[j][0], lo, hi))
            us += [lo + .16, hi - .16] if hi - lo > .5 else []
            for line, s0, s1, y0, y1, kind in MARKS:
                a, b = (Vector((*on(line, s), 0)).xzy for s in (s0, s1))
                u0, u1 = sorted(places[j][0] + (Vector((q.x, P[j].y, q.z)) - P[j]).dot(run) / run.length_squared for q in (a, b))
                middle = (a + b) / 2 - P[j]
                middle.y = 0
                if (middle - run * middle.dot(run) / run.length_squared).length > .01 or u1 < lo or u0 > hi:
                    continue
                if kind == "bare":
                    n = math.floor((u0 + u1) / 2 / STRIP)
                    u0, u1 = n * STRIP, (n + 1) * STRIP
                elif kind == "lift":
                    u0 = round(u0 / STRIP) * STRIP
                    u1 = u0 + .12
                if kind in ("bare", "lift"):
                    bared.append((kind, P[j] + run * (u0 - places[j][0]), run.copy(), u0, u1, y0, y1, P[j].copy()))
                special.append((u0, u1, y0, y1, kind))
                us += [u0, u1]
                rows += [y0, y1]
            if (P[j] - Vector((*LEAK, 0)).xzy).length < 3:
                near = places[j][0] + (Vector((LEAK[0], P[j].y, LEAK[1])) - P[j]).dot(run) / run.length_squared
                us += [near + .06 * k for k in range(-15, 16)]
        for some, spots in cut(points, places, sorted(set(us)), sorted(set(rows))):
            u, v = (sum(s[k] for s in spots) / len(spots) for k in (0, 1))
            light, warm, slip, turn_ = lot(P[j], u)
            on_ = next((k for u0, u1, y0, y1, k in special if u0 < u < u1 and y0 < v < y1), None)
            tones = []
            for q, (a, b) in zip(some, spots):
                t, w = aged(q, a, light, warm, up)
                if on_ == "ghost":
                    t, w = .992 + .008 * drift(q, .4), 0
                tones.append(tone(t, w))
            (bare if on_ in ("bare", "lift") else out).append((some, [(a + turn_, b + slip) for a, b in spots],
                                                               [tone(.74 + .16 * drift(q, .12), .9) for q in some] if on_ in ("bare", "lift") else tones))
    kw.setdefault("apart", True)
    if bare:
        skin(p, bare, "ecru_wall", **kw)
    return skin(p, out, mat, **kw)


def painted(p, faces, mat, **kw):
    """Posts: plaster, painted often, scuffed at the foot, and touched here and there by a hand. The bake darkens the foot
    of them by itself, so this is faint."""
    out = []
    rows = (.105, .17, .25, 1.0, 1.12, 1.24, 1.36, 2.85)

    def worn(q):
        foot = max(0, 1 - q[1] / .25)
        hand = max(0, 1 - abs(q[1] - 1.18) / .22) * max(0, min(1, 3 * drift(q, .21) - .25))
        return .955 + .035 * drift(q, .9) - .11 * foot * (1 + .5 * drift(q, .11)) - .05 * hand, .10 + .15 * foot + .15 * hand
    for points, places in faces:
        us = steps_in(.13, [u for u, _ in places])
        # On the one by the door there was a notice, and there are its four screws. What it kept clean fades out at the edge.
        a, b = (Vector((q[0], 0, q[1])) for q in (posts[0][3], posts[0][0]))
        new = sorted(u for q, (u, v) in zip(points, places) if v < .01) if all((Vector((q[0], 0, q[2])) - a).cross(b - a).length < .003 for q in points) else None
        kept, soft = None, .03
        if new:
            kept = [(new[0] + new[-1]) / 2 + k * (new[-1] - new[0]) for k in (-.27, .27)], (1.40, 1.80)
            us, rows_ = ([*some, *(v + s * soft / 2 for v in ends for s in (-1, 1))] for some, ends in zip((us, rows), kept))
        for some, spots in cut(points, places, sorted(us), sorted(rows_ if new else rows)):
            tones = []
            for q, s in zip(some, spots):
                light, warm = worn(q)
                if kept:
                    clean = min(max(0, min(1, .5 + min(s[k] - kept[k][0], kept[k][1] - s[k]) / soft)) for k in (0, 1))
                    light, warm = light + (.985 - light) * clean, warm * (1 - clean)
                tones.append(tone(light, warm))
            out.append((some, spots, tones))
    kw.setdefault("apart", True)
    return skin(p, out, mat, **kw)


TILE = .15
GAPS = []       # where tiles have come off


def tiled(p, faces, mat, step=TILE, smooth=False, **kw):
    """Tiles, each a little of its own colour, as they come out of a kiln; some are later ones that do not match."""
    out, backs = [], []
    for points, places in faces:
        n = (Vector(points[1]) - Vector(points[0])).cross(Vector(points[2]) - Vector(points[1])).normalized()
        for some, spots in cut(points, places, steps_in(step, [u for u, _ in places]), steps_in(step, [v for _, v in places])):
            middle = sum((Vector(q) for q in some), Vector()) / len(some)
            if any((middle - g).length < .06 for g in GAPS) and len(some) == 4:
                deep = [tuple(Vector(q) - n * .009) for q in some]
                backs.append((deep, None))
                backs += [([some[k], some[(k + 1) % 4], deep[(k + 1) % 4], deep[k]], None) for k in range(4)]
                continue
            own = random.Random(hash((*(math.floor(sum(s[k] for s in spots) / len(spots) / step) for k in (0, 1)), *(round(c * 4) for c in n), round(middle.dot(n) * 4))))
            light, warm = own.uniform(.91, .985), own.uniform(0, .10)
            if own.random() < .016:
                light, warm = own.uniform(.82, .89), own.uniform(.15, .4)
            if step > TILE:
                light, warm = .95, .05
            tones = []
            for q in some:
                damp = max(0, drift(q, .8) - .12) * max(0, 1 - q[1] / .55 if n.y < .5 else 0) + .5 * max(0, drift(q, 1.1) - .1) * max(0, (q[1] - 2.7) / .5)
                scale_ = .10 * max(0, 1 - abs(q[1] + .09) / .05) if q[1] < 0 else 0
                tones.append(tone(light - .38 * damp - .05 * max(0, drift(q, 1.6)) + scale_, warm + 1.1 * damp))
            out.append((some, spots, tones))
    if backs:
        skin(p, backs, "mortar", smooth=False, **kw)
    return skin(p, out, mat, apart=not smooth, **kw)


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


def pad(p, size, at=(0, 0, 0), mat="olive", rot=(0, 0, 0), r_=.05, puff=(.004, .018, .004), n=4, pipe=0, pipe_mat=None, dent=0, both=True, hide=(), shape=None, seam=1, **kw):
    """A stuffed box: round edges, a crown to it, and piping round the seams, which lie across y or, seam=2, z. shape bends all of it: a point in, a point out."""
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
        return tuple(shape(out) if shape else out)
    faces = []
    for a in range(3):
        j, k = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            if (a, s) in hide:      # it lies against something there
                continue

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
        b = 3 - seam        # the seam goes round across x and this
        for s in ((-1, 1) if both else (1,)):
            ring = []
            for cx, cb, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for i in range(5):
                    a = math.radians(a0 + 22.5 * i)
                    on_it = [cx * (half[0] - r_) + math.cos(a) * q, 0, 0]
                    on_it[seam], on_it[b] = s * (half[seam] - r_ + q), cb * (half[b] - r_) + math.sin(a) * q
                    ring.append(on_it)
            # Along the sides too it follows the cloth, which is full there and may be bent.
            ring = [[c + (d - c) * i / n for c, d in zip(v, w)] for k, (v, w) in enumerate(zip(ring, ring[1:] + ring[:1])) for i in range(1 if (k + 1) % 5 else n)]
            hoop(p, [m @ Vector(soft(v)) for v in ring], pipe, pipe_mat or mat, 5)
    return p


def cushion(p, m, size, mat, corner=.05, crown=.010, dent=0, shape=None, pipe=0, bend=4, along=1, inner=(.90, .62, .30), plain=False, **kw):
    """Cloth drawn over foam on a board, by its outline: round corners in plan, a tucked edge under, full sides, and a crown. It lies on
    the floor of m, with its top to +y; size is (wide, tall, deep). bend: points to a corner. along: and to a side. shape moves a point. plain: only its edge will be seen."""
    w, h_, d = size
    line = []
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(bend):
            a = math.radians(a0 + 90 * i / (bend - 1))
            line.append((sx * (w / 2 - corner), sz * (d / 2 - corner), math.cos(a), math.sin(a)))
        nx, nz = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}[a0]
        for k in range(1, along + 1):
            t = 1 - 2 * k / (along + 1)
            line.append((nz * t * (w / 2 - corner), nz * (d / 2 - corner), 0, nz) if nz else (nx * (w / 2 - corner), -nx * t * (d / 2 - corner), nx, 0))

    def ring(out, y, k=1, rise=0):
        got = []
        for cx, cz, a, b in line:
            q = ((cx + a * (corner + out)) * k, y + rise, (cz + b * (corner + out)) * k)
            got.append(m @ Vector(shape(q) if shape else q))
        return got
    s_ = min(h_ * .45, corner * .8)
    rise = lambda k: crown * (1 - k * k) - dent * math.exp(-4 * k * k)
    rings = [ring(-s_ * .55, 0), ring(-s_ * .12, h_ * .16), ring(s_ * .06, h_ * .45), ring(-s_ * .10, h_ * .80), ring(-s_ * .42, h_ * .955)]
    rings += [ring(-s_ * .6, h_, k, rise(k)) for k in inner]
    if plain:
        rings = [rings[0], rings[2], rings[4]]
    mid = m @ Vector(shape((0, h_ + crown - dent, 0)) if shape else (0, h_ + crown - dent, 0))
    n = len(line)
    faces = [([a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]], None) for a, b in zip(rings, rings[1:]) for i in range(n)]
    faces += [([rings[-1][i], mid, rings[-1][(i + 1) % n]], None) for i in range(n)] + [(rings[0], None)]
    kw.setdefault("soft_to", 70)
    skin(p, faces, mat, **kw)
    if pipe:
        hoop(p, ring(-s_ * .10 + pipe * .3, h_ * .80), pipe, mat, 5)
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


def hull(p, rings, mat, caps=(True, True), **kw):
    """A shape drawn through rings that all have as many corners, closed at its ends."""
    rings = [[Vector(q) for q in g] for g in rings]
    way = sum(rings[-1], Vector()) / len(rings[-1]) - sum(rings[0], Vector()) / len(rings[0])
    if sum((a.cross(b) for a, b in zip(rings[0], rings[0][1:] + rings[0][:1])), Vector()).dot(way) < 0:
        rings = [g[::-1] for g in rings]
    n = len(rings[0])
    faces = [([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], None) for a, b in zip(rings, rings[1:]) for k in range(n)]
    faces += [(rings[0][::-1], None)] * caps[0] + [(rings[-1], None)] * caps[1]
    return skin(p, faces, mat, **kw)


# Where each thing lies on print_x: left, right, foot and top, in pixels of 2048 counted down from its top.
PRINT = {k: (a / 2048, b / 2048, 1 - c / 2048, 1 - e / 2048) for k, (a, b, c, e) in dict(
    can=(0, 1344, 768, 0), dial=(1344, 2048, 704, 0), duster=(0, 1024, 2048, 1216), pull=(1024, 2048, 1216, 768), gauge=(1024, 1280, 2048, 1792), candle=(1356, 1972, 2036, 1804)).items()}


def wrapped(p, prof, seg, on, at=(0, 0, 0), face=0, front=.25, span=1.0, move=None, mat="print", rot=(0, 0, 0), **kw):
    """Something printed, laid round a thing that is turned: prof is (radius, height), foot to top. front is how far along the print
    is what faces face; span is how much of the way round one print goes. move(q) is what has happened to it since."""
    u0, u1, v0, v1 = PRINT[on]
    run = [0]
    for a, b in zip(prof, prof[1:]):
        run.append(run[-1] + math.dist(a, b))
    n = round(seg * span)
    a0 = math.radians(90 - face) - front * span * math.tau
    P = [[Vector((q * math.cos(a), y, q * math.sin(a))) for q, y in prof] for a in (a0 + span * math.tau * i / n for i in range(n + 1))]
    if move:
        P = [[Vector(move(q)) for q in line] for line in P]
    if span == 1:
        P[n] = P[0]
    uv = lambda i, k: (u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * run[k] / run[-1])
    skin(p, [([P[i][k], P[i][k + 1], P[i + 1][k + 1], P[i + 1][k]], [uv(i, k), uv(i, k + 1), uv(i + 1, k + 1), uv(i + 1, k)]) for i in range(n) for k in range(len(prof) - 1)], mat, at=at, rot=rot, **kw)


def printed(p, on, q, at, mat="print", seg=32, rot=(0, 0, 0)):
    """A disc of radius q with a round print on it, looking along +z before it is turned."""
    u0, u1, v0, v1 = PRINT[on]
    pt = lambda i: (math.cos(math.tau * i / seg), math.sin(math.tau * i / seg))
    uv = lambda a, b: ((u0 + u1) / 2 - a * (u1 - u0) / 2, (v0 + v1) / 2 + b * (v1 - v0) / 2)
    skin(p, [([(0, 0, 0), (q * a, q * b, 0), (q * c, q * d, 0)], [uv(0, 0), uv(a, b), uv(c, d)]) for (a, b), (c, d) in ((pt(i), pt(i + 1)) for i in range(seg))], mat, at=at, rot=rot)


def heaped(p, rings, mat, paint, **kw):
    """A skin through rings of points, each going round from x to z as one goes up; paint(ring, place) is its colour there.
    A ring may be one point."""
    n = max(len(g) for g in rings)
    rings = [[Vector(q) for q in (g if len(g) > 1 else g * n)] for g in rings]
    faces = []
    for k in range(len(rings) - 1):
        for j in range(n):
            i = (j + 1) % n
            four = [(k, j), (k + 1, j), (k + 1, i), (k, i)]
            if (rings[k][j] - rings[k][i]).length < 1e-6:
                four = four[:3]
            elif (rings[k + 1][j] - rings[k + 1][i]).length < 1e-6:
                four = [four[0], four[1], four[3]]
            faces.append(([rings[a][b] for a, b in four], None, [rgb(paint(a, b)) if isinstance(paint(a, b), str) else paint(a, b) for a, b in four]))
    return skin(p, faces, mat, **kw)


def strap(p, path, wide, thick, mat, **kw):
    """A flat bar bent along a line of (up, in), its width across."""
    path = [Vector((0, *q)) for q in path]
    rings = []
    for i, q in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        out = Vector((1, 0, 0)).cross(d) * thick / 2
        x = Vector((wide / 2, 0, 0))
        rings.append([q + x + out, q - x + out, q - x - out, q + x - out])
    return hull(p, rings, mat, **kw)


def pillow(p, size, at, rot, mat, thick=.32, n=9, pipe=.006, pipe_mat=None, chop=0, slump=0, lie=None, slept=0, **kw):
    """Two squares of cloth sewn round the edge with too much in it. It stands facing z. chop: somebody has hit it on the top
    edge. slump: how much more of what is in it has gone to the bottom. lie: what it rests on does this to a point of it. slept: it has a
    hollow in it, and creases that run in from the corners."""
    m = place(at, rot)
    w, h_ = size if isinstance(size, (tuple, list)) else (size, size)
    s_ = min(w, h_)

    def edge(a, b):
        # The sides are drawn in by what is behind them, and no corner can be turned out to a point.
        blunt = 1 - .05 * abs(a * b) ** 9
        return a * w / 2 * (1 - .055 * (1 - b * b) * a * a) * blunt, b * h_ / 2 * (1 - .055 * (1 - a * a) * b * b) * blunt

    def at_(a, b, k):
        x, y = edge(a, b)
        fat = max(0, (1 - a * a) * (1 - b * b)) ** .45      # full in the middle and round to the seam
        rim_ = min(1, a * a + b * b) * fat
        crease = .010 * s_ * math.sin(9 * math.atan2(b, a) + k) * rim_ + .05 * s_ * noise.noise(Vector((a * 1.9 + at[0], b * 1.9, k * 4))) * fat * (.35 + rim_)
        y -= chop * h_ * math.exp(-(a / .52) ** 2) * max(0, b) ** 2
        z = k * s_ * thick / 2 * fat * (1 - slump * b) + crease
        if slept:
            tip = min(math.hypot(a - i, b - j) for i in (-1, 1) for j in (-1, 1))
            z += k * slept * (.016 * math.sin(11 * math.atan2(1 - abs(b), 1 - abs(a)) + 3 * a + k) * math.exp(-(tip - .55) ** 2 / .10) * fat ** .5
                              + .010 * math.sin(7 * a + 5 * b * (1 + .4 * a) + at[2] * 9) * fat * (.4 + abs(a)) - .030 * (k > 0) * math.exp(-((a + .08) ** 2 + (b * .8) ** 2) / .22))
        return m @ Vector(lie((x, y, z)) if lie else (x, y, z))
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


def leaf(p, point, nu, nv, mat, thick, paint=None, **kw):
    """A sheet with a thickness to it: point(u, v) is the face seen, and the rest is behind. paint: a colour for each row of it."""
    P = [[Vector(point(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    N = [[(P[i][min(j + 1, nv)] - P[i][max(j - 1, 0)]).cross(P[min(i + 1, nu)][j] - P[max(i - 1, 0)][j]) for j in range(nv + 1)] for i in range(nu + 1)]
    B = [[P[i][j] - (N[i][j] if N[i][j].length > 1e-9 else N[i][min(j + 1, nv)] if j < nv else N[i][j - 1]).normalized() * thick for j in range(nv + 1)] for i in range(nu + 1)]
    faces = []
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            dye = [[rgb(paint(i))] * 4] if paint else []
            faces += [([P[a][c] for a, c in q], None, *dye), ([B[a][c] for a, c in q[::-1]], None, *dye)]
        faces += [([P[i][0], P[i + 1][0], B[i + 1][0], B[i][0]], None, *dye), ([P[i + 1][nv], P[i][nv], B[i][nv], B[i + 1][nv]], None, *dye)]
    first, last = ([[rgb(paint(i))] * 4] if paint else [] for i in (0, nu - 1))
    for j in range(nv):
        faces += [([P[0][j + 1], P[0][j], B[0][j], B[0][j + 1]], None, *first), ([P[nu][j], P[nu][j + 1], B[nu][j + 1], B[nu][j]], None, *last)]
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
            if profile[0][0] > 0 and profile[-1][0] == 0 and not wall:
                # Skirting: its end goes back to the foot of the wall.
                x, z = path[i]
                ring.append((x, profile[0][1], z))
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
    holes: dict(on=[(loop, side), ...one or two], ends=(point, point), y=(low, high), mat, skirt, cased: how wide a casing the skirting stops at)."""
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
                        faces.setdefault(mat, []).append(([(*(a + d * s), y) for s, y in line], [((start + s) * k, y) for s, y in line], *([[y for c in mine for y in c[2:4]]] if mat == "paper" else [])))
                gaps = sorted((c[0] - c[4].get("cased", 0), c[1] + c[4].get("cased", 0)) for c in mine if c[2] < .1) if skirt else []
                s = 0
                for g0, g1 in gaps + [(L, L)]:
                    if g0 - s > .01:
                        segments.append((tuple(a + d * s), tuple(a + d * g0)))
                    s = g1
            start += L
        for mat, some in faces.items():
            lay(p, [([(x, y, z) for x, z, y in line], *others) for line, *others in some], mat)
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
            lay(p, faces, hole["mat"])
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
            fine = []
            for a, b in zip(line, line[1:] + line[:1] if shut else line[1:]):
                m = max(1, round(math.dist(a, b) / .45))
                fine += [tuple(Vector(a) + (Vector(b) - Vector(a)) * k / m) for k in range(m)]
            sweep(p, fine if shut else [*fine, line[-1]], skirt, skirt_mat, closed=shut, colour=scuffed)
    return chains


def scuffed(q):
    """Skirting: what shoes and hoovers leave on it."""
    return tone(.93 + .05 * drift(q, .5) - .20 * max(0, 1 - q[1] / .03) - .16 * max(0, drift(q, .23) - .15), .2 + .3 * max(0, drift(q, .7)))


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
    t = .93 + .005 * cloud(size, 5, 5, 1) + .012 * cloud(size, 160, 160, 2)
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


def as_normals(h, strong):
    """A height made into a normal map. Both repeat."""
    dy, dx = (np.roll(h, -1, a) - np.roll(h, 1, a) for a in (0, 1))
    n = np.stack([-dx * strong, -dy * strong, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5


def linen(size):
    """What vinyl paper is embossed with, so that it looks like cloth."""
    return .5 * cloud(size, 220, 26, 11) + .5 * cloud(size, 26, 220, 12)


def strip(size):
    """0.8 m of the house wallpaper, each way: four zigzags across and three down, and a dot in every bend."""
    y, x = np.mgrid[0:size, 0:size] / size * .8
    m = size / .8
    t = (y / (.8 / 3)) % 1
    bend = .1 + .0984 * (1 - np.abs(2 * t - 1))
    off = lambda c: np.abs((x - c + .1) % .2 - .1)
    ink = lambda d, w: np.clip((w - d) * m * .7 + .5, 0, 1)[..., None]
    knot = lambda h_: np.hypot(off(.1), np.abs((y - h_ + .4 / 3) % (.8 / 3) - .4 / 3))
    a = np.ones((size, size, 3)) * (.945, .902, .775)
    print_ = 1 + .05 * cloud(size, 60, 60, 21)[..., None]
    d = off(bend) * .805
    paint_ = lambda a, k, c: a * (1 - k) + np.array(c) * k
    a = paint_(a, .30 * ink(np.abs(d - .0235), .0011) * print_, (.80, .72, .52))
    a = paint_(a, .92 * ink(d, .0157) * print_, (.862, .795, .605))
    a = paint_(a, .55 * ink(np.abs(d - .0145), .0012), (.78, .70, .50))
    a = paint_(a, .75 * ink(knot(0), .0150) * print_, (.80, .725, .53))
    a = paint_(a, .75 * ink(knot(.4 / 3), .0150) * print_, (.875, .82, .655))
    return a * (1 + .013 * linen(size) + .006 * cloud(size, 9, 9, 22))[..., None]


def loops(size):
    """Half a metre of loop pile, a hundred rows of it: how high, and which loop."""
    y, x = np.mgrid[0:size, 0:size] / size
    some = np.random.default_rng(31)
    row = (x * 100).astype(int)
    along_ = y * 128 + some.random(100)[row] + .25 * np.sin(2 * np.pi * (3 * y + some.random(100)[row]))
    high = np.abs(np.sin(np.pi * x * 100)) ** .7 * (.30 + .70 * np.abs(np.sin(np.pi * along_)) ** .7)
    return high, (row, np.floor(along_).astype(int) % 128), some


def pile(size):
    """A carpet tile. The yarn is of five colours, which is what hides the coffee."""
    high, which, some = loops(size)
    yarn = np.array([(.87, .845, .77), (.835, .81, .735), (.795, .765, .685), (.70, .655, .565), (.92, .90, .84)])
    pick = some.choice(5, (100, 128), p=(.38, .30, .18, .06, .08))
    a = yarn[pick][which] * (.70 + .36 * high)[..., None] * (1 + .02 * cloud(size, 14, 14, 32))[..., None]
    y, x = np.mgrid[0:size, 0:size]
    edge = np.minimum(np.minimum(x, size - 1 - x), np.minimum(y, size - 1 - y)) + .8 * cloud(size, 90, 90, 33)
    return a * (1 - .20 * np.exp(-(np.maximum(edge, 0) / 2.4) ** 2))[..., None]


def tufts(size):
    """A third of a metre of cut pile, seen from above: how high, and what is seen of the yarn."""
    n, some = 76, np.random.default_rng(61)
    y, x = np.mgrid[0:size, 0:size] / size * n
    jx, jy, lift = (some.random((n, n)) for _ in range(3))
    near, which = np.full((size, size), 9.0), np.zeros((size, size))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            cx, cy = np.floor(x).astype(int) + i, np.floor(y).astype(int) + j
            wx, wy = cx % n, cy % n
            d = np.hypot(cx + .15 + .7 * jx[wy, wx] - x, cy + .15 + .7 * jy[wy, wx] - y)
            which = np.where(d < near, lift[wy, wx], which)
            near = np.minimum(near, d)
    high = np.clip(1 - near / .95, 0, 1) ** .6 * (.75 + .25 * which) + .035 * cloud(size, 130, 130, 62)
    return high, which


def rug(size):
    high, which = tufts(size)
    return ((.50 + .38 * high + .09 * which + .02 * cloud(size, 200, 200, 63))[..., None] * np.array((1, .985, .95)))


def drips(size):
    """Four ceiling tiles that have been wet: a quarter of a big ring, two rings, some drops, and one wet through more
    than once. It dries from the edge, so the edge is the brown of it."""
    a, half = acoustic(size), size // 2
    y, x = np.mgrid[0:half, 0:half] / half
    rough = lambda n: .5 * cloud(half, 2, 2, n) + .28 * cloud(half, 6, 6, n + 1) + .12 * cloud(half, 18, 18, n + 2)

    def ring(cx, cy, q, seed, strong=1.0, tides=(.09, .19), calm=False):
        dx, dy = x - cx, y - cy
        give = rough(seed) * q * .13 * (np.sin(2 * np.arctan2(dy, dx)) ** 2 if calm else 1)
        d = q - np.hypot(dx, dy) + give
        into = np.clip(d / .022, 0, 1)
        some = into * (.20 + .24 * np.exp(-np.maximum(d, 0) / .10)) + .50 * np.exp(-((d - .012) / .011) ** 2)
        for i, k in enumerate(tides):
            some = some + .24 / (1 + i) * np.exp(-((d - k - .02 * rough(seed + 5)) / .012) ** 2)
        return some * strong
    sheets = (ring(0, 0, .70, 41, 1, (.12, .27), calm=True), np.maximum(ring(.58, .44, .27, 51), ring(.36, .62, .17, 61, .8, (.05,))),
              np.maximum.reduce([ring(.3, .3, .10, 71, .9, ()), ring(.47, .38, .05, 81, .8, ()), ring(.72, .71, .13, 91, .7, (.05,)), ring(.62, .2, .035, 95, .8, ())]),
              np.maximum(ring(.5, .52, .47, 101, 1, (.07, .16, .28)), ring(.44, .56, .22, 111, 1.15, (.06,))))
    for i, some in enumerate(sheets):
        r0, c0 = (i // 2) * half, (i % 2) * half
        a[r0:r0 + half, c0:c0 + half] *= 1 - np.clip(some, 0, 1)[..., None] * np.array((.36, .55, .80))
    return a


def behind_lens(size):
    """What shows of two tubes through a prismatic pane, in four strips: as it should be, with one of them gone, old, and off."""
    v, u = np.mgrid[0:size, 0:size] / size
    k, u = (u * 4).astype(int), (u * 4) % 1
    lobe = lambda c: np.exp(-((u - c) / .105) ** 2)
    end = np.clip(np.minimum(v, 1 - v) / .07, 0, 1)
    warm, white, old = np.array((.965, .925, .765)), np.array((1, .985, .90)), np.array((.95, .86, .66))
    body = lambda left, right: .84 + .16 * np.maximum(lobe(.27) * left, lobe(.73) * right)
    good = body(1, 1) * (.90 + .10 * end)
    half = (.62 + .30 * lobe(.73) + .12 * u) * (.88 + .12 * end)
    aged = body(1, 1) * (.72 + .22 * np.clip(np.minimum(v, 1 - v) / .16, 0, 1))
    dark = .20 + .035 * (lobe(.27) + lobe(.73))
    a = np.select([(k == i)[..., None] for i in range(4)], [good[..., None] * (warm + (white - warm) * np.maximum(lobe(.27), lobe(.73))[..., None]), half[..., None] * warm,
                  aged[..., None] * old, dark[..., None] * np.array((1, .95, .80))])
    # Flies get in, and do not get out.
    some = np.random.default_rng(77)
    for _ in range(26):
        cu, cv, c = some.uniform(.1, .9), some.choice((.05, .95)) + some.normal(0, .035), some.integers(4)
        a *= 1 - .55 * np.exp(-(((u - cu) * 150 / 1.5) ** 2 + ((v - cv) * 300 / 1.7) ** 2))[..., None] * (k == c)[..., None]
    return a


picture_of("acoustic_c", 1024, acoustic)
picture_of("strip_c", 1024, strip)
picture_of("strip_n", 1024, lambda n: as_normals(linen(n), .22))
picture_of("pile_c", 1024, pile)
picture_of("pile_n", 1024, lambda n: as_normals(loops(n)[0], 1.4))
picture_of("drips_c", 1024, drips)
picture_of("lens_x", 512, behind_lens)
picture_of("tuft_c", 512, rug)
picture_of("tuft_n", 512, lambda n: as_normals(tufts(n)[0], .9))
picture_of("veneer_c", 1024, veneer)

r.mat("paper", "#fbf8ec", tex="strip", tile=.8, gloss=.16, relief=.7)
r.mat("ecru_wall", "#e3dbc5", tex="skim", tile=1.6, gloss=.16, relief=.6)
r.mat("office_carpet", "#dccca3", tex="pile", tile=.5, gloss=.03, relief=.8)
r.mat("office_ceiling", "#f4efdc", tex="acoustic", tile=1.2, gloss=.05)
r.mat("ceiling_wet", "#f4efdc", tex="drips", tile=1.2, gloss=.05)
r.mat("vinyl", "#b9ae92", gloss=.42)
r.mat("mortar", "#8d9088", tex="skim", tile=.5, gloss=.05)
r.mat("grid", "#ddd5bc", gloss=.4)
r.mat("tube_light", "#ffffff", glow="#fdf6cf", power=1.9)
r.mat("lens", "#d8d3bd", glow="#ffffff", power=1.06, glowtex="lens_x", gloss=.5)
r.mat("coping", "#6aa59e", gloss=.82)
r.mat("glaze", "#ffffff", gloss=.75)  # what is fired and glazed; its colour is in the mesh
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
r.mat("print", "#ffffff", tex="print_x", metal=.08, gloss=.62)  # what is printed, on tin or on paper: make_textures.py
r.mat("rubber_pink", "#e58f8f", gloss=.7)
r.mat("rug", "#ffffff", tex="tuft", tile=.34, gloss=.05, wrap=.6)
r.mat("shade", "#c9a04e", tex="cloth", tile=.5, gloss=.1, glow="#8a5a1c", power=.35)
r.mat("book", (2.4, 2.4, 2.4), tex="cloth", tile=.4, gloss=.2)  # The cloth is a mid grey, and the books have colours of their own.
r.mat("stock", "#ffffff", gloss=.12, wrap=.3)  # card and paper: its colour is in the mesh
r.mat("crack", "#dcecee", shader="Glass", alpha=.62, gloss=.8)
r.mat("signal_red", "#a8241c", gloss=.75)
r.mat("pool_ice", "#ffffff", gloss=.75)
r.mat("wick", "#ffdc96", glow="#ffdc96", power=1.15)  # A flame; how red it is lies in the mesh.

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
# Beyond the bend in the far wall there is a round room, that is on nobody's plan of the building.
far_wall = (plan[4], plan[5])
DR, DOOR, WALL = 4.1, (2.15, 3.65), .30     # how wide it is from the middle, where along the wall the way in is, and how thick that is


def past(s, out):
    """A place s along the far wall and that far behind it."""
    a, b = Vector(far_wall[0]), Vector(far_wall[1])
    d = (b - a).normalized()
    return a + d * s + Vector((d.y, -d.x)) * out


_half = 1.1
DM = past(sum(DOOR) / 2, WALL + math.sqrt(DR ** 2 - _half ** 2))
_a = past(sum(DOOR) / 2 - _half, WALL) - DM
_start = math.atan2(_a.y, _a.x)
_sweep = 2 * math.pi - 2 * math.asin(_half / DR)
# The flat side of it first, against the office.
drum = [tuple(past(sum(DOOR) / 2 + _half, WALL)), *(tuple(DM + Vector((math.cos(a), math.sin(a))) * DR) for a in (_start + _sweep * k / 56 for k in range(56)))]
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
# Vinyl, 100 mm high and 3 thick, with a toe that runs out on to the carpet.
SKIRT = [(.019, 0), (.0185, .003), (.010, .008), (.005, .018), (.0036, .034), (.0034, .097), (.002, .1025), (0, .104)]
CORNERS = [*one, *five, *(ell[i] for i in (0, 1, 2, 4, 5)), spur[1], spur_back[1], *hatch_ends, *door_ends, hatch_run[0], hatch_back[0],
           *(on(q, s) for q, some in ((one, (2.0, 3.6)), (five, (1.2, 2.3))) for s in some)]
LEAK = (3.3, 9.9)   # it comes through the ceiling here, where four tiles meet
# Where pictures hung, and where the paper is off: along a wall's line from one place to another, and from one height to another.
MARKS = [((plan[7], plan[8]), 1.55, 2.17, 1.50, 1.96, "ghost"), ((plan[7], plan[8]), 2.42, 2.76, 1.42, 1.88, "ghost"), (ellb, .95, 1.75, 1.38, 1.95, "ghost"),
         (hatch_back[::-1], .40, 1.0, 2.78, HT + .02, "bare"), (pool_west, 6.55, 6.62, .95, 1.85, "lift")]
outer = r.part("walls", solid=True)
walls(outer, [(office, ["paper"] * len(office)), (drum, ["paper"] * len(drum))], [
    dict(on=[(0, 8), (1, 0)], ends=(on(far_wall, DOOR[0]), on(far_wall, DOOR[1])), y=(0, 2.55), mat="paper", skirt=True),
    dict(on=[(0, 16)], ends=((-.9, 0), (.9, 0)), y=(0, 3.2)), dict(on=[(0, 3), (0, 5)], ends=hatch_ends, y=hatch[2:], mat="paper"),
    dict(on=[(0, 2)], ends=door_ends, y=(0, 2.6), cased=.072), dict(on=[(0, 6)], ends=bay_ends, y=bay[2:])], HT + .02, SKIRT, "trim")
box_in(outer, [*plan[:3], (7.6, 20.6), (-3.4, 21.0), (DM.x + DR + .3, DM.y + DR + .35), (DM.x - DR - .3, DM.y + DR + .3), (DM.x - DR - .35, plan[5][1] + .1), *plan[5:]], -1.3, HT + .75, "void", door=11)
r.doorframe("trim", "carbon")
inner = r.part("partitions", solid=True)
walls(inner, [(one, ["paper"] * 4), (five, ["paper"] * 4), (ell, ["paper"] * 6)] + [(q, ["ecru_wall"] * 4) for q in posts], [
    dict(on=[(0, 0), (0, 2)], ends=(on(one, 2.0), on(one, 3.6)), y=(0, 2.55), mat="paper", skirt=True),
    dict(on=[(1, 0), (1, 2)], ends=(on(five, 1.2), on(five, 2.3)), y=(0, 2.5), mat="paper", skirt=True)], HT + .02, SKIRT, "trim")
floor = r.part("floor", solid=True)
floor_plan = [plan[0], plan[1], (7.89, 10.478), (3.42, 10.768), (3.03, 19.45), plan[4], plan[5], plan[6], plan[7], plan[8]]
ways_in = [tuple(past(s, out)) for s, out in ((DOOR[0], 0), (DOOR[0], WALL), (DOOR[1], WALL), (DOOR[1], 0))]
for ring in (floor_plan, drum, ways_in):
    floor.prism(ring, .2, (0, -.2, 0), "void")
floor.bm.normal_update()
bmesh.ops.delete(floor.bm, geom=[f_ for f_ in floor.bm.faces if f_.normal.y > .9], context="FACES_ONLY")

# Carpet tiles, half a metre square, each turned a quarter from the next. People go the same few ways over them.
SQUARE, CX0, CZ0 = .5, .12, .05
WAYS = [([(0, 0), (.35, 3.2), (1.0, 9.4)], 1.0), ([(0, .6), (-1.4, 3.4), (-2.6, 5.3), (-4.6, 6.9), (-6.1, 7.6)], .75), ([(1.0, 9.6), (-1.5, 9.4), (-1.7, 11.2), (.4, 12.6), (1.05, 18.2)], .9),
        ([(-1.7, 11.2), (-2.9, 16.8), tuple(past(2.9, -.4)), tuple(past(2.9, .8))], .7), ([tuple(DM + Vector((math.cos(a), math.sin(a))) * 2.0) for a in (k * math.pi / 10 for k in range(21))], .5),
        ([(1.9, 9.7), (4.6, 9.6), (5.0, 10.7)], .8), ([(6.4, 5.4), (6.5, 9.4), (5.2, 9.9)], .5), ([(-1.8, 11.4), (-4.4, 11.6), (-5.4, 11.2)], .5), ([(.6, 13.4), (-1.2, 18.4)], .4)]
STOOD = [((1.0, 9.75), .55, .7), ((1.05, 18.1), .55, 1.0), ((-6.35, 7.5), .5, .8), ((5.0, 10.5), .6, .7), ((.0, 1.1), .8, .5)]
RAISED = (-5, 29)    # one whose corner has come up
LATE = {(1, 13): .95, (2, 13): .96, (-4, 24): .80, (-3, 8): .97, (9, 12): .98}  # new ones, from the box in the cupboard, and one that was never right


def trodden(x, z):
    """How much a carpet has been walked on, about 0 to 1."""
    q, most = Vector((x, z)), 0
    for line, much in WAYS:
        for a, b in zip(line, line[1:]):
            a, b = Vector(a), Vector(b)
            t = max(0, min(1, (q - a).dot(b - a) / (b - a).length_squared))
            most = max(most, much * math.exp(-((q - a.lerp(b, t)).length / (.42 + .12 * drift((x, 0, z), 1.2))) ** 2))
    return most + sum(much * .6 * math.exp(-((q - Vector(c)).length / w) ** 2) for c, w, much in STOOD)


b = bmesh.new()
for ring in (floor_plan, drum, ways_in):
    b.faces.new([b.verts.new((x, 0, z)) for x, z in ring])
for axis, first, line in ((0, CX0, range(-54, 34)), (2, CZ0, range(-2, 104))):
    for k in line:
        at = [0, 0, 0]
        at[axis] = first + k * SQUARE / 2
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=at, plane_no=[float(i == axis) for i in range(3)], dist=1e-5)
b.normal_update()
laid = []
for f_ in b.faces:
    points = [tuple(v.co) for v in (f_.verts if f_.normal.y > 0 else reversed(f_.verts))]
    middle = f_.calc_center_median()
    i, j = math.floor((middle.x - CX0) / SQUARE), math.floor((middle.z - CZ0) / SQUARE)
    own = random.Random(i * 7919 + j * 104729)
    own.random()
    quarter = (i + j) % 2 + 2 * own.randrange(2) + (own.random() < .03)
    light, warm = .94 + own.gauss(0, .010) + (.010 if quarter % 2 else -.010), own.uniform(0, .12)
    spots, tones = [], []
    for x, _, z in points:
        s, t = (x - CX0) / SQUARE - i, (z - CZ0) / SQUARE - j
        for _ in range(quarter % 4):
            s, t = t, 1 - s
        spots.append((s * SQUARE, t * SQUARE))
        much = trodden(x, z)
        if (i, j) in LATE:
            tones.append(tone(LATE[i, j] - .03 * much, 0 if LATE[i, j] > .9 else .7))
            continue
        damp = math.exp(-(math.hypot(x - 5.0, z - 10.6) / .8) ** 2) + .8 * math.exp(-(math.hypot(x - LEAK[0], z - LEAK[1]) / .55) ** 2)
        tones.append(tone(light + .025 * drift((x, 0, z), 2.0) - .125 * much - .10 * damp, warm + .25 * much + .5 * damp) if (i, j) != RAISED else tone(.42, 1))
    laid.append((points, spots, tones))
b.free()
skin(floor, laid, "office_carpet")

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
ASKEW = (-1.2, 13.8)
taken[cells(*ASKEW, 1, 1)[0]] = "askew"
wet_at = round((LEAK[0] - G0) / CELL), round((LEAK[1] - G0) / CELL)
vents = [(-4.8, 8.4), (3.0, 2.4), (-1.2, 12.0), (.6, 16.2)]
for x, z in vents:
    taken[cells(x, z, 1, 1)[0]] = f"vent {x}"
fixtures, state, POWER = [], [], (1.6, 1.05, 1.4, .4)
old = random.Random(12)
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
        # Most have both their tubes. The one by the door does.
        state.append(0 if z < 4 and abs(x) < 2 else old.choices((0, 1, 2), (66, 13, 21))[0])
        r.light((x, HT - .12, z), "#fdf3cc" if state[-1] < 2 else "#f8e3b0", POWER[state[-1]], 6, bulb=.35)
# Over the bed somebody has turned one a little, until it went out.
if clear(-6.0, 11.1) and not any(c in taken for c in cells(-6.0, 11.1)):
    for c in cells(-6.0, 11.1):
        taken[c] = len(fixtures)
    fixtures.append((-6.0, 11.1))
    state.append(3)
    r.light((-6.0, HT - .3, 11.1), "#fdf3cc", POWER[3], 5, bulb=.35)
down = lambda x0, x1, z0, z1, y: [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
# Which of the wet tiles goes where. The first is a quarter of a ring, and four of them round a point are all of it.
WET = {(1, 12): 1, (-6, 22): 2, (-6, 23): 3, (-11, 14): 1, (-3, 4): 2, (7, 7): 2, (2, 21): 3, (3, 21): 2, (-9, 19): 2}
WET |= {(wet_at[0] - a, wet_at[1] - b): 0 for a in (0, 1) for b in (0, 1)}
up_there, wet_ones = [], []
for i in range(-14, 13):
    for j in range(-1, 33):
        x0, z0 = G0 + i * CELL, G0 + j * CELL
        if (i, j) in taken or not any(within((x0 + a * .15, z0 + b * .15), office) for a in range(5) for b in range(5)):
            continue
        u, v, turn = dice.randrange(8) * .15, dice.randrange(8) * .15, dice.random() < .5
        odd = (i, j) not in ((1, 12), (-6, 22), (-6, 23), (-11, 14)) and dice.random() < .16
        light, warm = .945 + old.gauss(0, .010), old.uniform(0, .10)
        if odd:
            light, warm = light - .022, warm + .22
        elif old.random() < .03:
            light, warm = 1, 0      # a new one
        # Damp, their own weight and forty years: some hang in the middle.
        sag = old.uniform(.006, .016) if old.random() < (.5 if (i, j) in WET else .10) and clear(x0 + .3, z0 + .3, .5, .5) else 0
        n = 4 if sag else 1
        wet = WET.get((i, j))
        for a in range(n):
            for c in range(n):
                spots, tones, points = [], [], []
                for s, t in ((a, c), (a + 1, c), (a + 1, c + 1), (a, c + 1)):
                    s, t = s / n, t / n
                    x, z = x0 + s * CELL, z0 + t * CELL
                    points.append((x, HT - sag * (1 - (2 * s - 1) ** 2) * (1 - (2 * t - 1) ** 2), z))
                    if wet is None:
                        spots.append((u + (1 - s if turn else s) * .6, v + (1 - t if turn else t) * .6))
                    else:
                        s, t = (s if i >= wet_at[0] else 1 - s, t if j >= wet_at[1] else 1 - t) if wet == 0 else (1 - s, t) if turn else (s, t)
                        s, t = max(.004, min(.996, s)), max(.004, min(.996, t))
                        spots.append(((wet % 2 + s) * .6, (wet // 2 + t) * .6))
                    soot = max(math.exp(-(max(0, math.hypot(x - a_, z - b_) - .36) / .28) ** 2) for a_, b_ in vents)
                    tones.append(tone(light - .10 * soot + .02 * drift((x, 0, z), 2.5), warm + .2 * soot))
                (up_there if wet is None else wet_ones).append((points, spots, tones))
skin(lid, up_there, "office_ceiling")
skin(lid, wet_ones, "ceiling_wet")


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
rusty = lambda q: mix("#ffffff", "#a8743c", max(0, min(.85, 1.25 - math.hypot(q[0] - LEAK[0], q[2] - LEAK[1]) / .5 + .5 * drift(q, .08))))
skin(runners, rail, "grid", smooth=False, colour=rusty)
ANGLE = [(-.002, HT - .0085), (.022, HT - .0085), (.022, HT + .001)]
for ring in [office] + islands:
    sweep(runners, ring, ANGLE, "grid", closed=True)
# Lights lie in the grid like tiles do: a frame, and a pane with two tubes behind it.
for x, z in fixtures:
    a, b = .299, .599
    sweep(lid, [(x - a, z - b), (x + a, z - b), (x + a, z + b), (x - a, z + b)], [(0, HT + .003), (.033, HT + .003), (.041, HT + .018)], "trim", closed=True)
tubes = r.part("tubes", lm=.15)
skin(tubes, [(down(x - .262, x + .262, z - .562, z + .562, HT + .016), [(k / 4 + s, t) for s, t in ((.002, .002), (.248, .002), (.248, .998), (.002, .998))]) for (x, z), k in zip(fixtures, state)], "lens")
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
odds = r.part("ceiling_odds", lm=0)
gone = r.part("fallen", touch=dict(sounds=["thud_0", "thud_1"], volume=.25, burst="dust", count=5))
gone.cyl(.11, .9, (HOLE[0] - .45, HT + .42, HOLE[1] + .12), "steel", seg=20, rot=(0, 0, -90))
for k in range(4):
    gone.lathe([(.112, 0), (.116, .006), (.112, .012)], (HOLE[0] - .28 + .18 * k, HT + .42, HOLE[1] + .12), "steel", 20, (0, 0, -90), caps=False)
odds.curve([(HOLE[0] - .1, HT + .62, HOLE[1] - .2), (HOLE[0] - .02, HT + .1, HOLE[1] - .16), (HOLE[0] + .04, HT - .28, HOLE[1] - .12), (HOLE[0] + .10, HT - .33, HOLE[1] - .1),
            (HOLE[0] + .15, HT - .2, HOLE[1] - .1), (HOLE[0] + .16, HT + .62, HOLE[1] - .14)], .006, "carbon", seg=6, steps=6)
lean = 14
face = on(ellb, 2.55)
yaw = math.degrees(math.atan2(-(ellb[1][1] - ellb[0][1]), ellb[1][0] - ellb[0][0]))
m = place((face[0], 0, face[1]), (0, yaw, 0)) @ place((0, .002, .008 + .594 * math.sin(math.radians(lean))), (-lean, 0, 0))
bar(gone, (.594, .594, .015), tuple(m @ Vector((0, .297, 0))), "office_ceiling", (-lean, yaw, 0), .003, grain=0)
for i in range(7):
    bar(odds, (dice.uniform(.012, .05), .009, dice.uniform(.01, .035)), (HOLE[0] + dice.uniform(-.3, .3), .0045, HOLE[1] + dice.uniform(-.3, .3)), "office_ceiling", (0, dice.uniform(0, 360), 0), .002)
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


wires = r.part("sockets", lm=0)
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

# The arm from the front, from its outer foot up and over: it is fuller outside than in, and leans out a little.
ARM = [(.070, .178), (.082, .188), (.089, .24), (.094, .34), (.095, .43), (.0925, .495), (.086, .545), (.075, .578), (.057, .599), (.031, .6115), (0, .6140), (-.029, .6105),
       (-.052, .598), (-.068, .577), (-.0765, .548), (-.080, .49), (-.079, .40), (-.077, .29), (-.074, .19), (-.064, .178)]


def arm_rest(p, s):
    """One piece of cloth over the length of it, and a facing sewn in at each end, with a cord in the seam."""
    ways = []
    for i, (x, y) in enumerate(ARM):
        (a, b), (c, d) = ARM[i - 1], ARM[(i + 1) % len(ARM)]
        ways.append((Vector((c - a, d - b)).orthogonal() * -1).normalized())
    if ways[4].x < 0:
        ways = [-v for v in ways]
    slack = lambda i, z: .0035 * noise.noise(Vector((i * .5, z * 5, s * 3))) + .004 * math.cos(z * 3.6)
    ring = lambda z, into, loose=0: [Vector((s * (.925 + x - n_.x * (into - loose * slack(i, z))), y - n_.y * (into - loose * slack(i, z)), z)) for i, ((x, y), n_) in enumerate(zip(ARM, ways))]
    middle = lambda z: [Vector((s * (.925 + .008), .40, z))]
    body = [ring(z, into, 1 if abs(z) < .4 else 0) for z, into in ((-.431, .009), (-.420, .001), (-.27, 0), (-.09, 0), (.09, 0), (.27, 0), (.412, .001), (.421, .005), (.424, .012))]
    edge_ = ring(.424, .010)
    face = [edge_, *([q.lerp(middle(.424)[0], k) + Vector((0, 0, up)) for q in edge_] for k, up in ((.06, .007), (.28, .013)))]
    for rings in (body, face):
        faces = [([a[k], a[(k + 1) % len(ARM)], b[(k + 1) % len(ARM)], b[k]], None) for a, b in zip(rings, rings[1:]) for k in range(len(ARM))]
        if rings is face:
            faces += [([rings[-1][k], rings[-1][(k + 1) % len(ARM)], middle(.440)[0]], None) for k in range(len(ARM))]
        else:
            faces += [([rings[0][(k + 1) % len(ARM)], rings[0][k], middle(-.433)[0]], None) for k in range(len(ARM))]
        skin(p, [(q if s > 0 else q[::-1], w) for q, w in faces], "olive", soft_to=60)
    hoop(p, ring(.4235, .004), .0055, "olive", 5)


so = r.part("sofa", (-5.6, 0, 2.95), (0, 12, 0), solid=True, lm=0)
for x in (-.86, .86):
    for z in (-.30, .30):
        so.tube([(x * 1.02, 0, z * 1.12), (x * .97, .165, z)], [.014, .022], "veneer", seg=12)
bar(so, (1.84, .035, .06), (0, .165, .30), "veneer")
bar(so, (1.84, .035, .06), (0, .165, -.30), "veneer")
pad(so, (1.80, .17, .80), (0, .262, .0), r_=.03, puff=(0, 0, .006), n=2, pipe=.005, hide=((1, 1),))
for s in (-1, 1):
    arm_rest(so, s)
    pad(so, (.835, .15, .66), (s * .421, .413, .085), r_=.045, puff=(.004, .022, .012), n=5, pipe=.006, dent=.012, rot=(0, s * .4, 0), hide=((1, -1),))
    pad(so, (.825, .42, .17), (s * .418, .675, -.215), r_=.06, puff=(.004, .012, .03), n=5, pipe=.006, rot=(-13, 0, s * 1.2), both=False)
pad(so, (1.72, .60, .15), (0, .555, -.345), r_=.05, puff=(0, .008, .01), n=3, rot=(-7, 0, 0), pipe=.006, both=False)
pillow(so, .42, (.60, .665, -.02), (-30, -14, 8), "mustard", n=12, chop=.10, slump=.22)


OVER = [(-.083, .500), (-.086, .55), (-.076, .594), (-.045, .617), (0, .621), (.046, .618), (.083, .594), (.098, .55), (.106, .46), (.111, .37), (.115, .27)]


OVER = [tuple(q)[:2] for q in threaded([(*q, 0) for q in OVER], 0, 4)[0]]


def throw(u, v):
    """A blanket over the arm, further down on the outside than the in."""
    i = min(len(OVER) - 2, int(u * (len(OVER) - 1)))
    t = u * (len(OVER) - 1) - i
    x, y = (a + (b - a) * t for a, b in zip(OVER[i], OVER[i + 1]))
    hang = max(0, u - .6) / .4
    x += hang * (.010 + .010 * math.sin(v * 24 + 1.5 * u))
    y += .0035 * max(0, noise.noise(Vector((u * 5, v * 7, 2.2)))) * (1 - hang)
    return (.925 + x, y + .014 * hang * math.sin(v * 9), .07 + (v - .5) * (.44 + .05 * hang) + .006 * math.sin(u * 7) * (1 - hang))


# A band woven across it, near the end that hangs.
leaf(so, throw, 24, 24, "soft", .007, paint=lambda i: {19: "#d3cdb4", 20: "#6f8579", 21: "#6f8579", 22: "#d3cdb4"}.get(i, "#8fa197"))
for v in range(27):
    q = Vector(throw(1, v / 26))
    so.tube([q + Vector((.0, .004, 0)), q + Vector((.002, -.035, .004 * math.sin(v * 5)))], [.003, .0045], "soft", seg=5, colour="#c9cdbb")


seat_at = place((-5.6, 0, 2.95), (0, 12, 0))
for x in (-.45, .45):
    r.spot("seat", tuple(seat_at @ Vector((x, .46, .02))), (0, 12, 0), name="sofa")

tv = r.part("tv_stand", (-5.2, 0, 5.75), (0, 188, 0), solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.4))
W, D = 1.15, .46
bar(tv, (W, .024, D), (0, .43, 0), "veneer", bevel=.004)
bar(tv, (W, .024, D), (0, .16, 0), "veneer", bevel=.004)
for s in (-1, 1):
    bar(tv, (.024, .246, D), (s * (W / 2 - .012), .295, 0), "veneer", bevel=.003)
    for z in (-1, 1):
        tv.tube([(s * (W / 2 - .05), 0, z * (D / 2 - .035)), (s * (W / 2 - .09), .15, z * (D / 2 - .08))], [.010, .017], "carbon", seg=12)
bar(tv, (.024, .246, D - .02), (.16, .295, 0), "veneer", bevel=.003)
bar(tv, (W - .05, .246, .006), (0, .295, -D / 2 + .008), "veneer", bevel=0)
# What plays the tapes, and the tapes, which are too thin for the lightmap.
tapes = r.part("tapes", (-5.2, 0, 5.75), (0, 188, 0), solid=True, lm=0, touch=dict(sounds=["book_0", "book_1"], volume=.35))
VX, VY, VZ = -.16, .2165, .190
bar(tapes, (.430, .074, .285), (VX, VY, VZ - .156), "carbon", bevel=.002)
bar(tapes, (.440, .005, .296), (VX, VY + .0405, VZ - .150), "carbon", bevel=.002)
bar(tapes, (.440, .078, .016), (VX, VY - .001, VZ - .008), "carbon", bevel=.004, segments=2)
for k in range(12):
    bar(tapes, (.005, .002, .085), (VX + .15 - .027 * k, VY + .0432, VZ - .20), "void", bevel=0)
# The flap that the tape goes in at, in its frame, and the line where it is hinged.
bar(tapes, (.206, .038, .003), (VX + .085, VY + .013, VZ + .0008), "steel", bevel=.001)
bar(tapes, (.198, .030, .005), (VX + .085, VY + .013, VZ + .0015), "carbon", bevel=.0015)
bar(tapes, (.180, .0015, .001), (VX + .085, VY + .022, VZ + .0042), "void", bevel=0)
bar(tapes, (.436, .0025, .002), (VX, VY - .0115, VZ + .0005), "steel", bevel=0)
bar(tapes, (.112, .032, .003), (VX - .090, VY + .013, VZ + .0005), "screen_dark", bevel=.001)


def digit(p, at, which, tall=.015, thick=.0021):
    """One figure of seven strokes, for somebody who looks along -z."""
    w, h_ = tall * .52, tall / 2
    for stroke in {0: "abcdef", 1: "bc", 2: "abged"}[which]:
        x, y, flat = dict(a=(0, h_, 1), g=(0, 0, 1), d=(0, -h_, 1), b=(-w / 2, h_ / 2, 0), c=(-w / 2, -h_ / 2, 0), e=(w / 2, -h_ / 2, 0), f=(w / 2, h_ / 2, 0))[stroke]
        a, b = (w * .36, thick / 2) if flat else (thick / 2, h_ * .42)
        x, y, z = at[0] + x, at[1] + y, at[2]
        skin(p, [([(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)], None)], "screen_glow")


# Nobody has ever set it.
for x, n in ((.034, 1), (.017, 2), (-.017, 0), (-.034, 0)):
    digit(tapes, (VX - .090 + x, VY + .013, VZ + .0034), n)
for y in (-.0035, .0035):
    skin(tapes, [([(VX - .090 + a, VY + .013 + y + b, VZ + .0034) for a, b in ((-.001, -.001), (.001, -.001), (.001, .001), (-.001, .001))], None)], "screen_glow")
for k in range(6):
    bar(tapes, (.021 if k == 2 else .015, .008, .005), (VX + .170 - .021 * k - (.003 if k > 2 else 0) - (.0015 if k == 2 else 0), VY - .024, VZ + .0012), "key", bevel=.001)
for k in range(2):
    tapes.lathe([(.0055, 0), (.0055, .003), (.0032, .0035), (.0030, .0008), (0, .0008)], (VX - .13 - .022 * k, VY - .024, VZ - .0005), "steel", 12, (90, 0, 0), caps=False)
tapes.lathe([(.0095, 0), (.0090, .010), (.0075, .0115), (0, .0115)], (VX - .19, VY - .022, VZ - .0005), "steel", 16, (90, 0, 0), caps=False)
for x in (-.33, .01):
    for z in (-.08, .15):
        tapes.cyl(.012, .008, (x, .1715, z), "carbon", seg=10)
# The tapes stand in card sleeves, a band or two of colour round each, and two have lost theirs. The last leans on the rest.
x = .187
for k, (card, bands) in enumerate((("#d9cfb4", ((.020, .012, "#b5602f"), (.036, .012, "#c9a24b"), (.052, .012, "#5d7a55"))), ("#24302c", ((.120, .034, "#d9cfb4"),)), (None, ()),
                                   ("#a8442c", ((.028, .050, "#e6dcc0"), (.150, .006, "#e6dcc0"))), ("#d9cfb4", ((.020, .012, "#b5602f"), (.036, .012, "#c9a24b"), (.052, .012, "#5d7a55"))),
                                   ("#3f5f68", ((.095, .060, "#d9cfb4"), (.030, .004, "#c9a24b"), (.040, .004, "#c9a24b"))), (None, ()), ("#c9a24b", ((.018, .080, "#3a2f22"),)), ("#24302c", ((.120, .034, "#d9cfb4"),)))):
    w, tall, deep = (.0285, .191, .106) if card else (.025, .187, .103)
    lean_ = 9.5 if k == 8 else 0
    m = place((x, .1722, .112 - (.004 if k in (3, 6) else 0)), (0, 0, lean_)) @ place((w / 2, 0, 0))
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    turn_ = 0, 0, lean_
    if card:
        bar(tapes, (w, tall, deep), q(0, tall / 2, -deep / 2 + .05), "stock", turn_, .0012, colour=card)
        for y, h_, c in bands:
            bar(tapes, (w - .0022, h_, .0020), q(0, y + h_ / 2, .0504), "stock", turn_, 0, colour=c)
    else:
        bar(tapes, (w, tall, deep), q(0, tall / 2, -deep / 2 + .05), "carbon", turn_, .0015)
        bar(tapes, (w - .008, .150, .0020), q(0, .098, .0504), "stock", turn_, 0, colour="#e9e0c8")
        bar(tapes, (w - .002, .0012, .0010), q(0, .012, .0502), "void", turn_, 0)
    x += w + (.0008 if k < 7 else .032)
# The set: a cabinet, a mask round the glass, a panel of knobs, and a hump behind for the tube.
CW, CH, CY = .82, .56, .765
bar(tv, (CW, CH, .34), (0, CY, .03), "veneer", bevel=.018, segments=3)
bar(tv, (CW - .05, CH - .05, .02), (0, CY, .205), "carbon", bevel=.006)


def rounded(w, h_, q, n=5, x=0, y=0):
    """A rectangle with its corners off, going round to the left."""
    out = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((x + cx * (w / 2 - q) + math.cos(a) * q, y + cy * (h_ / 2 - q) + math.sin(a) * q))
    return out


# Behind, one moulding: a rim screwed to the cabinet, a shoulder, a box for the tube, and a cap on the end of its neck.
hull(tv, [[(a, b, z) for a, b in rounded(w, h_, q, 4, x, CY)] for w, h_, q, z, x in (
    (.765, .505, .030, -.139, 0), (.765, .505, .030, -.147, 0), (.752, .492, .026, -.151, 0), (.712, .452, .040, -.151, 0), (.698, .438, .046, -.196, 0), (.680, .420, .050, -.206, 0),
    (.472, .372, .055, -.240, -.06), (.448, .350, .055, -.304, -.06), (.424, .326, .050, -.318, -.06))], "carbon", caps=(False, True))
hull(tv, [[(a, b, z) for a, b in rounded(w, w, .045, 4, -.06, CY + .01)] for w, z in ((.176, -.317), (.168, -.340), (.152, -.349))], "carbon", caps=(False, True))
for s in (-1, 1):
    for k in range(9):
        # A slot and the lip over it, either side of the cap.
        y = CY - .118 + .029 * k
        bar(tv, (.088, .009, .004), (-.06 + s * .147, y, -.3175), "void", bevel=0)
        bar(tv, (.092, .005, .009), (-.06 + s * .147, y + .0065, -.3185), "carbon", (-18, 0, 0), 0)
    for k in range(9):
        bar(tv, (.007, .006, .030), (s * (.060 + .030 * k), CY + .2212, -.174), "void", (-9, 0, 0), 0)
    for y in (-.236, .236):
        tv.lathe([(.0065, 0), (.0055, .0025), (0, .003)], (s * .362, CY + y, -.1505), "steel", 10, (-90, 0, 0), caps=False)
    tv.lathe([(.0065, 0), (.0055, .0025), (0, .003)], (s * .12, CY - .238, -.1505), "steel", 10, (-90, 0, 0), caps=False)
# Where the aerial is screwed on, and its lead, over the back edge of the top.
bar(tv, (.075, .046, .016), (.262, CY - .095, -.223), "putty", (0, 11, 0), .002)
for s in (-1, 1):
    tv.lathe([(.006, 0), (.006, .004), (0, .005)], (.262 + s * .017, CY - .095, -.2305 - s * .003), "brass_dull", 10, (-90, 0, 0), caps=False)
tv.curve([(.262, CY - .090, -.236), (.258, CY + .06, -.238), (.235, CY + .200, -.226), (.200, CY + CH / 2 - .012, -.160), (.170, CY + CH / 2 + .0035, -.118), (.08, CY + CH / 2 + .003, -.085), (.004, CY + CH / 2 + .006, -.040)], .0028, "carbon", seg=5, steps=4)
# And one down to what plays the tapes, through the back of the stand.
tv.lathe([(.016, 0), (.014, .004), (.006, .005), (0, .005)], (.02, .325, -.2245), "carbon", 14, (-90, 0, 0), caps=False)
tv.curve([(.262, CY - .102, -.236), (.235, CY - .200, -.262), (.14, .475, -.272), (.05, .385, -.258), (.02, .325, -.228)], .0028, "carbon", seg=5, steps=4)
for x in (-.32, .32):
    for z in (-.1, .15):
        tv.cyl(.016, .045, (x, .442, z), "carbon", seg=12)
SX, SY, SW, SH = .085, CY, .53, .41
mask = [(.028, .210), (.020, .2145), (-.004, .228), (-.024, .226), (-.030, .213)]
sweep(tv, rounded(SW, SH, .05, 8, SX, SY), mask, "putty", closed=True, wall=True)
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

lamp = r.part("floor_lamp", (-4.1, 0, 2.25), solid=True, lm=0, lamp=dict(bulb="bulb_warm", light=dict(colour="#ffc37a", power=5, reach=5, at=[0, 1.35, 0], bulb=.16)))
lamp.lathe([(.146, 0), (.1505, .004), (.1505, .010), (.1465, .0145), (.075, .0225), (.024, .031), (.0165, .038), (.0155, .053), (.009, .055)], (0, 0, 0), "carbon", 44)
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
flex(wires, [tuple(end), tuple(m @ Vector((0, .20, .075))), tuple(m @ Vector((.02, .006, .10))), (-4.35, .005, 1.25), (-4.02, .005, 1.72), (-4.1, .007, 2.105)])


# A desk, against the wall, with its drawers on the left hand.
x, z, dy = wall_at(west, (-7.3, 7.6), .43)
desk_at = place((x, 0, z), (0, dy, 0))
dk = r.part("desk", (x, 0, z), (0, dy, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4))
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
dk.lathe([(.0030, 0), (.0024, .0020), (0, .0026)], (CX + .05, TOP + .088, .0800), "screen_glow", 10, (90, 0, 0), caps=False)
dk.lathe([(.105, 0), (.105, .010), (.085, .016), (.055, .026), (.052, .038)], (CX, TOP + .1235, -.03), "putty", 32)
MY = TOP + .125 + .034 + .165
bar(dk, (.40, .33, .10), (CX, MY, .010), "putty", bevel=.016, segments=2)
bar(dk, (.37, .26, .30), (CX, MY - .004, -.165), "putty", (-90, 0, 0), .012, taper=.58)
for k in range(8):
    bar(dk, (.20, .003, .008), (CX, MY + .146 - .2423 * (.035 + .018 * k), -.07 - .018 * k), "void", (-13.6, 0, 0), 0)
sweep(dk, rounded(.305, .225, .022, 4, CX, MY + .012), [(.013, .057), (.006, .066), (-.014, .066), (-.018, .056)], "putty", closed=True, wall=True)
dk.sheet(lambda u, v: (CX + (.5 - u) * .30, MY + .012 + (v - .5) * .22, .0612 + .009 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)), 8, 6, "screen_dark")
lift = lambda x, y: .0628 + .009 * (1 - ((x - CX) / .15) ** 2) * (1 - ((y - MY - .012) / .11) ** 2)
# Words of it, a letter a block; then where the next one would go.
for k, words in enumerate(((4, 7, 3), (2, 5, 9), (), (6, 3), (2, 8, 4, 2), (2, 5), (), (1,))):
    x0, y = CX + .122, MY + .096 - .0205 * k
    for n in words:
        for i in range(n):
            a, b, h_ = x0 - .0088 * i, x0 - .0088 * i - (.0066 if k < 7 else .0085), .0042 + .0012 * ((i * 5 + k * 3 + n) % 4 == 1)
            skin(dk, [([(b, y - .0042, lift(b, y)), (a, y - .0042, lift(a, y)), (a, y + h_, lift(a, y)), (b, y + h_, lift(b, y))], None)], "screen_glow")
        x0 -= .0088 * (n + 1)
dk.lathe([(.0036, 0), (.0028, .0022), (0, .0028)], (CX - .12, MY - .125, .0605), "screen_glow", 10, (90, 0, 0), caps=False)
bar(dk, (.030, .007, .004), (CX + .12, MY - .125, .061), "key", bevel=.001)
# What is on it: too small and thin for the lightmap, which would leave it black.
dt = r.part("desk_things", tuple(desk_at.translation), (0, dy, 0), solid=True, lm=0)
kb = place((CX, TOP + .016, .245), (5, 0, 0))
bar(dt, (.44, .020, .155), tuple(kb @ Vector((0, .002, 0))), "putty", (5, 0, 0), bevel=.006, segments=2)
bar(dt, (.40, .012, .012), (CX, TOP + .006, .175), "carbon", bevel=0)
bar(dt, (.40, .008, .012), (CX, TOP + .004, .312), "carbon", bevel=0)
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
        bar(dt, (w, .010, .0215), tuple(kb @ Vector((x - w / 2, .0165, z))), "key" if 0 < i < len(sizes) - 1 else "putty", (5, 0, 0), bevel=0, taper=.80 if w < .06 else .96)
        x -= w + .0025
for row in range(5):
    for i in range(3):
        bar(dt, (.0205, .010, .0215), tuple(kb @ Vector((-.150 - .0235 * i, .0165, -.052 + .026 * row))), "key", (5, 0, 0), bevel=0, taper=.80)
flex(dt, [(CX + .05, TOP + .012, .172), (CX + .06, TOP + .006, .15), (CX + .235, TOP + .006, .12), (CX + .24, TOP + .006, -.2), (CX + .15, TOP + .04, -.33)], .003, "key")
dt.prism([(sx * (.105 - .012) + .012 * math.cos(math.radians(a)), sz * (.09 - .012) + .012 * math.sin(math.radians(a))) for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in (a0, a0 + 45, a0 + 90)],
         .0032, (-.545, TOP + .0002, .22), "carbon", (0, 4, 0), .0008)
dice.random(), dice.random()  # What draws from this next goes on as it was.
pad(dt, (.058, .030, .096), (-.54, TOP + .018, .22), "putty", (0, 8, 0), r_=.013, puff=(0, .006, 0), n=3)
bar(dt, (.0015, .002, .036), (-.545, TOP + .037, .195), "void", (8, 8, 0), 0)
flex(dt, [(-.533, TOP + .016, .174), (-.527, TOP + .0065, .145), (-.508, TOP + .0045, .09), (-.472, TOP + .0045, .02), (-.452, TOP + .0045, -.06), (-.458, TOP + .0045, -.15), (-.452, TOP + .0045, -.235), (-.425, TOP + .010, -.295), (CX - .13, TOP + .04, -.33)], .0025, "key")
x, z, yaw = wall_at(west, (-7.8, 8.1))
end = desk_at.inverted() @ outlet(wires, x, z, yaw, plug=True)
flex(dt, [(CX - .05, TOP + .06, -.322), (CX - .04, TOP + .02, -.385), (CX - .02, .60, -.40), (-.24, .42, -.40), tuple(end)], .0035)


def book(p, at, size, colour, rot=(0, 0, 0)):
    """Boards, a spine, and pages a little smaller. It stands with its spine to +z; size is (thick, tall, deep)."""
    w, h_, d = size
    m = place(at, rot)
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    c = .0025
    for _ in range(12):  # What draws from this next goes on as it was.
        dice.random()
    for s in (-1, 1):
        p.box((c, h_, d), q(s * (w - c) / 2, h_ / 2, 0), "book", rot, .0008, colour=colour)
    p.box((w - 2 * c, h_ - .008, d - .006), q(0, h_ / 2, -.002), "stock", rot, 0, colour="#efe6cf")
    # The back is round, with a gutter down each side where the boards hinge; the bands go over it.
    deep = min(.008, w * .26)
    back = [(-w / 2 + .0006, d / 2 - .001), (-w / 2 + .0022, d / 2 - .0022)] + [(math.sin(a) * (w / 2 - .0022), d / 2 - .001 + math.cos(a) * deep) for a in (math.radians(-76 + 38 * i) for i in range(5))] + [(w / 2 - .0022, d / 2 - .0022), (w / 2 - .0006, d / 2 - .001)]
    col = lambda y, out=0: [q(x * (1 + out * 26), y, z + (out if 1 < i < 7 else 0)) for i, (x, z) in enumerate(back)]
    strip_ = lambda a, b: [([a[i], a[i + 1], b[i + 1], b[i]][::-1], None) for i in range(len(a) - 1)]
    skin(p, strip_(col(.0006), col(h_ - .0006)) + [(col(h_ - .0006)[::-1], None), (col(.0006), None)], "book", colour=colour)
    for y, tall, out, dye in ((.11, .0022, .0014, "#d8c07a"), (.72, .0022, .0014, "#d8c07a"), (.80, h_ * .11, .0014, mix(colour, "#14100c", .55)), (.935, .0022, .0014, "#d8c07a")):
        lo, hi = col(h_ * y - tall / 2, out)[2:7], col(h_ * y + tall / 2, out)[2:7]
        skin(p, strip_(lo, hi), "book", colour=dye)


dice = random.Random(288616)
x = .62
for k in range(7):
    w = dice.uniform(.020, .042)
    lean_ = 12 if k == 6 else 0
    h_ = dice.uniform(.19, .255)
    x -= w / 2
    book(dt, (x - (.052 if lean_ else 0), TOP + (w / 2 * math.sin(math.radians(lean_)) if lean_ else 0), -.20), (w, h_, dice.uniform(.13, .17)), dice.choice(("#8e3b36", "#c9a24b", "#2f5d73", "#4f6f4a", "#6b4a6e", "#c4703f", "#1f2f46")), (0, 0, -lean_))
    x -= w / 2 + .001
bar(dt, (.004, .15, .12), (.624, TOP + .075, -.20), "carbon", bevel=.001)
bar(dt, (.10, .003, .12), (.674, TOP + .0015, -.20), "carbon", bevel=.001)


def cup(p, at, mat, drink="ink", yaw=0, h=.092, q=.041, **kw):
    """A mug with walls, a foot, and a handle a finger fits."""
    m = place(at, (0, yaw, 0))
    p.lathe([(q * .70, 0), (q * .74, .003), (q * .92, .008), (q, .022), (q, h - .002), (q * .985, h), (q * .93, h), (q * .915, h - .003), (q * .90, h * .5)], at, mat, 28, **kw)
    p.lathe([(q * .92, h * .80), (0, h * .80)], at, drink, 28, caps=False)
    p.curve([tuple(m @ Vector(v)) for v in ((0, h * .82, q * .96), (0, h * .86, q * 1.35), (0, h * .70, q * 1.78), (0, h * .42, q * 1.68), (0, h * .24, q * 1.2), (0, h * .22, q * .94))], .0052, mat, seg=8, steps=4, **kw)


# Glazed, down to a finger from the foot, where the clay shows.
crockery.crock(dt, "63", (.18, TOP, .16), (0, -30, 0))
dt.lathe([(crockery.across("63", .074) + .0005, .074), (0, .074)], (.18, TOP, .16), "ink", 28, caps=False)
for k in range(5):
    bar(dt, (.21, .0012, .297), (.40, TOP + .0007 + .0013 * k, .08), "key" if k % 2 else "white", (0, 6 + 4 * k, 0), 0)
pencil = place((.40, TOP + .0112, .10), (0, 38, 0))
for z0, z1, r0, r1, c in ((-.078, -.068, .0033, .0033, "#d98a86"), (-.068, -.056, .0036, .0036, "#b9a06a"), (-.056, .062, .0037, .0037, "#d29a35"), (.062, .078, .0037, .0011, "#d9b98a"), (.078, .083, .0011, .0003, "#2a2a28")):
    dt.tube([pencil @ Vector((0, 0, z0)), pencil @ Vector((0, 0, z1))], [r0, r1], "glaze", seg=6, caps=c != "#d29a35", colour=c)

# A candle in a jar, against the smell of the carpet. Nobody has ever seen it lit, and nobody has ever seen it out.
jar = tuple(desk_at @ Vector((.105, TOP + .0003, -.20)))
cn = r.part("candle_jar", jar, (0, dy, 0), grab=dict(name="Candle", mass=.3, tags_out=["Fire", "Hot"], tip=[0, .092, 0], radius=.04, sounds=["tink_0", "tink_1"], home_after=90))
cn.lathe([(0, .003), (.030, 0), (.0345, .0035), (.036, .012), (.036, .078), (.0368, .0800), (.0364, .0820), (.0346, .0818), (.0338, .012), (0, .008)], (0, 0, 0), "glass_clear", 24, caps=False)
# The wax has gone down with a rim left standing, wet round the wick; a run of it has set down the inside.
cn.lathe([(.0315, .0105), (.0326, .0140), (.0326, .0500), (.0314, .0508), (.0290, .0468), (.0200, .0432), (.0105, .0424), (0, .0424)], (0, 0, 0), "key", 22, caps=False,
         colour=lambda c: mix("#fff4da", "#e8c07c", max(0, 1 - math.hypot(c.x, c.z) / .024)) if c.y < .0445 and math.hypot(c.x, c.z) < .025 else "#fbf0da")
cn.tube([(0, .042, 0), (.0008, .048, 0), (.0024, .0530, .0004), (.0046, .0560, .0006)], [.0012, .0012, .0011, .0008], "void", seg=5)
FLAME = [(0, .0480), (.0034, .0505), (.0054, .0550), (.0062, .0605), (.0057, .0670), (.0045, .0740), (.0030, .0810), (.0014, .0880), (0, .0945)]
cn.lathe(FLAME, (.0022, 0, 0), "wick", 12, caps=False, soft_to=80, colour=lambda c: mix("#5a5f86", "#ffd9a0", min(1, (c.y - .048) / .010)) if c.y < .058 else mix("#ffffff", "#ff9a3a", max(0, (c.y - .066) / .028) ** .8))
wrapped(cn, [(.0369, .020), (.0369, .0445)], 24, "candle", face=0, front=.5, span=.45)
# What one blows the crumbs out of a keyboard with. Upside down it comes out as frost.
du = r.part("duster", tuple(desk_at @ Vector((-.585, TOP + .0003, -.20))), (0, dy + 28, 0), smooth_angle=50,
            grab=dict(name="Compressed air", mass=.4, tags_out=["Cold", "Freezer"], tip=[0, .208, .085], radius=.05, sounds=["metal_1"], volume=.3, home_after=90))
# A drawn tin: a rolled seam at the foot, print from there to the shoulder, a dome crimped on, a cup in that, and the trigger.
du.lathe([(0, .004), (.024, .0035), (.0285, .0005), (.0312, 0), (.0327, .0016), (.0327, .0052), (.0316, .0068)], (0, 0, 0), "steel", 22, caps=False)
wrapped(du, [(.0316, .0064), (.0318, .0090), (.0318, .1580), (.0314, .1612)], 22, "duster", face=0)
du.lathe([(.0312, .1604), (.0327, .1618), (.0327, .1650), (.0310, .1664), (.0296, .1700), (.0250, .1765), (.0190, .1808), (.0172, .1812), (.0172, .1840), (.0158, .1848), (.0142, .1822), (0, .1822)], (0, 0, 0), "steel", 22, caps=False)
du.lathe([(.0136, .1815), (.0136, .1870), (.0118, .1905), (.0098, .2010), (.0092, .2030), (0, .2030)], (0, 0, 0), "carbon", 14, caps=False)
bar(du, (.0125, .0130, .0230), (0, .1985, .0100), "carbon", bevel=.002)
strap(du, [(.2040, .0175), (.2078, .0120), (.2100, .0020), (.2092, -.0100), (.2040, -.0190), (.1965, -.0232)], .0130, .0026, "carbon", caps=(True, True))
du.lathe([(.0036, 0), (.0036, .0040), (.0022, .0046)], (0, .2002, .0212), "void", 8, (90, 0, 0), caps=False)
du.tube([(0, .2002, .020), (0, .2008, .055), (.0006, .2000, .108)], .0014, "signal_red", seg=6)

# The chair that goes with it: five feet on castors, a column, a seat and a back on a sprung arm.
dc = r.part("desk_chair", (-6.42, 0, 7.45), (0, 268, 0), solid=True)
for k in range(5):
    turn_ = 72 * k + 20
    arm = place((0, 0, 0), (0, turn_, 0))
    hull(dc, [[arm @ Vector((w * a, y + h_ * b, z)) for a, b in ((-.44, -.5), (.44, -.5), (.5, -.30), (.5, .06), (.40, .34), (.20, .48), (-.20, .48), (-.40, .34), (-.5, .06), (-.5, -.30))]
              for z, y, w, h_ in ((.030, .098, .062, .042), (.120, .097, .050, .036), (.220, .086, .040, .028), (.284, .074, .037, .025), (.301, .0705, .033, .021), (.309, .068, .022, .012))], "carbon", caps=(False, True), soft_to=60)
    stem = arm @ Vector((0, 0, .290))
    way_ = turn_ + 50 + 40 * (k % 3)
    c = place((stem.x, .025, stem.z), (0, way_, 0))     # it trails a little behind its stem
    dc.cyl(.0055, .024, (stem.x, .042, stem.z), "steel", seg=8)
    for s in (0, 1):
        dc.lathe([(.0225, 0), (.025, .003), (.025, .013), (.0225, .016)], tuple(c @ Vector((.0045 if s else -.0205, 0, -.017))), "carbon", 18, (0, way_, -90))
    arch = [(math.cos(a), math.sin(a)) for a in (math.radians(-8 + 18 * i) for i in range(10))]
    hull(dc, [[c @ Vector((x, y * R, -.017 + z * R)) for x, R in ((-.022, .0272), (.022, .0272), (.022, .0305), (-.022, .0305))] for z, y in arch], "carbon")
    bar(dc, (.007, .030, .034), tuple(c @ Vector((0, .010, -.012))), "carbon", (0, way_, 0), 0)
dc.lathe([(.030, .072), (.040, .084), (.043, .116), (.036, .124), (.0335, .126), (.0325, .196), (.0275, .200), (.0265, .270), (.0215, .274), (.0205, .330), (.0140, .333), (.0140, .402)], (0, 0, 0), "carbon", 20)
# Under the seat: the works, with a paddle to raise it by, and the pan that the cushion sits in.
bar(dc, (.17, .030, .23), (0, .394, -.02), "carbon", bevel=.007)
dc.curve([(.08, .392, .03), (.17, .388, .035), (.215, .394, .04)], .0045, "steel", seg=8, steps=3)
bar(dc, (.050, .007, .026), (.232, .396, .041), "carbon", (0, -6, 8), .003)
sat = lambda q: (q[0], q[1] - 1.5 * max(0, q[2] - .07) ** 2 - .16 * abs(q[0]) ** 2, q[2])     # it falls away under the knees
bar(dc, (.420, .030, .400), (0, .421, -.012), "carbon", bevel=.012, taper=1.06)
cushion(dc, place((0, .4300, 0)), (.485, .056, .465), "olive", .075, .014, .016, sat, .0045, bend=7, along=3, inner=(.93, .80, .60, .34))
# The back is bent round whoever sits there, in a shell, on a flat steel spring.
bent = lambda q: (q[0], q[1] + .95 * q[0] ** 2 - .25 * max(0, -q[2] - .05) ** 2, q[2])
backs = place((0, .80, -.262), (84, 0, 0))
cushion(dc, backs, (.408, .044, .316), "olive", .070, .015, 0, bent, .0045, bend=7, along=3, inner=(.90, .66, .34))
cushion(dc, backs @ place((0, .004, 0), (0, 0, 180)), (.392, .018, .300), "carbon", .062, .004, 0, lambda q: (q[0], q[1] - .95 * q[0] ** 2 + .25 * max(0, -q[2] - .05) ** 2, q[2]), bend=5, along=3, inner=(.72, .36))
strap(dc, [tuple(q)[1:] for q in threaded([(0, .4035, -.05), (0, .4035, -.20), (0, .414, -.268), (0, .462, -.306), (0, .56, -.310), (0, .70, -.296), (0, .748, -.2865), (0, .775, -.278)], 0, 4)[0]], .048, .007, "carbon")
bar(dc, (.086, .150, .022), (0, .755, -.284), "carbon", (-6, 0, 0), .006, 2)
dc.lathe([(.008, 0), (.008, .012), (.021, .014), (.023, .018), (.023, .027), (.019, .031), (0, .032)], (0, .655, -.300), "carbon", 14, (-90, 0, 0), caps=False)
r.spot("seat", (-6.42, .47, 7.45), (0, 268, 0), name="desk_chair")
r.light((-7.02, 1.10, 7.74), "#69c795", .22, 1.8, bulb=.12)


def beanbag(p, mat, size=1.0, yaw=0, seam=.0055):
    """Six gores and a cap, slumped, with a hollow where somebody sits facing the way yaw points."""
    line = [(0, 0), (.33, 0), (.455, .030), (.535, .12), (.540, .23), (.485, .35), (.385, .465), (.27, .56), (.155, .625), (.06, .655), (0, .660)]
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
        gore = abs(math.sin(3 * a)) ** .8
        q *= 1 + .050 * (gore - .7) * min(1, y * 8) + .05 * math.sin(2 * a + 1) + .02 * math.sin(5 * a)
        v = Vector((math.sin(a) * q, y, math.cos(a) * q))
        ahead = v.dot(front)
        # Higher behind than before, and pressed in the middle.
        v.y += y * (-.55 * ahead) * (1 if y > .2 else y * 5)
        v.y -= .17 * math.exp(-((ahead - .10) ** 2 + (v - front * ahead).xz.length_squared) / .055) * max(0, min(1, (y - .3) * 4))
        # Slack where the weight has gone out of it: under the hollow and along the ground.
        slack = min(1, y * 6) * max(0, 1 - y / .5)
        v += v.normalized() * (.034 * noise.noise(Vector((3 * math.sin(a), 3 * math.cos(a), 11 * y))) + .010 * noise.noise(Vector((7 * math.sin(a), 7 * math.cos(a), 18 * y)))) * slack * (.3 + .7 * gore)
        # It gives where somebody sat: a fold each side of the hollow, and one behind it.
        v.y -= .020 * math.exp(-((ahead + .20) / .045) ** 2) * max(0, min(1, (y - .3) * 4)) * (1 - min(1, abs(v.dot(Vector((front.z, 0, -front.x)))) / .4))
        v.y += .008 * math.sin(7 * a + 9 * y) * min(1, y * 5)
        return v * size

    def dirt(i, k):
        """Darker down in the seams and by the floor, and paler where people sit."""
        return tone(.80 + .16 * min(1, abs(math.sin(6 * math.pi * i / n)) * 1.6) + .04 * min(1, k / 8) - .10 * max(0, 1 - k / 3), .15)
    faces = [([at_(i, k), at_(i + 1, k), at_(i + 1, k + 1), at_(i, k + 1)], None, [dirt(i, k), dirt(i + 1, k), dirt(i + 1, k + 1), dirt(i, k + 1)]) for i in range(n) for k in range(len(pts) - 1)]
    skin(p, faces, mat, smooth=True)
    for g in range(6):
        p.tube([at_(g * 8, k) * 1.0 for k in range(2, len(pts) - 1)], seam, mat, seg=5, colour=tone(.86, .15))
    top = at_(0, len(pts) - 1)
    p.lathe([(.046, -.010), (.046, .000), (.042, .004), (.018, .007), (0, .0075)], tuple(top - Vector((0, .004, 0))), mat, 24, caps=False, colour=tone(.92, .1))
    # A loop to carry it by, sewn down on the cap at both ends.
    web = [top + Vector((x, y, z)) for x, y, z in ((-.036, .0045, .006), (-.020, .0055, .006), (-.004, .014, .008), (.004, .033, .014), (-.006, .046, .021), (-.022, .046, .026), (-.030, .033, .024), (-.022, .014, .017), (-.004, .0055, .012), (.030, .0045, .010))]
    web = threaded(web, 0, 3)[0]
    for d in (.0011, -.0011):
        faces = [([web[i] + Vector((0, d, -.011)), web[i] + Vector((0, d, .011)), web[i + 1] + Vector((0, d, .011)), web[i + 1] + Vector((0, d, -.011))][::1 if d > 0 else -1], None) for i in range(len(web) - 1)]
        skin(p, faces, mat, soft_to=80, colour=tone(.80, .15))


for (x, z, c, y) in ((-3.4, 6.7, "mustard", 210),):
    b = r.part("beanbag", (x, 0, z), solid=True, lm=0, touch=dict(sounds=["cloth_1", "rustle_3"], volume=.25))
    beanbag(b, c, .95, y)
    r.spot("seat", (x, .33, z), (0, y, 0), name="beanbag", lie=True)


# -- the parts nobody does ---------------------------------------------------------------------------------------
def stacker(p, at, yaw, cloth="mustard", n=1, under=False):
    """The chair of every waiting room: two bent tubes a side, a seat and a back. You sit facing yaw."""
    m = place(at, (0, yaw, 0))
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    for s in (-1, 1):
        p.curve([q(s * .222, .008, -.255), q(s * .205, .40, -.185), q(s * .200, .60, -.205), q(s * .195, .86, -.262)], .011, "carbon", seg=8, steps=2 + (n > 1))
        p.curve([q(s * .222, .008, .235), q(s * .212, .36, .198), q(s * .206, .413, .165), q(s * .204, .420, .10), q(s * .204, .420, -.19)], .011, "carbon", seg=8, steps=2 + (n > 1))
        for z in (-.257, .236):
            p.lathe([(0, 0), (.0152, 0), (.0146, .027), (.0105, .029)], q(s * .222, 0, z), "void", 8, caps=False)
        # A plug in the end of the tube.
        p.lathe([(.0112, -.002), (.0118, .002), (.0085, .0055), (0, .0065)], q(s * .195, .86, -.262), "void", 8, (-13, yaw, 0), caps=False)
    p.tube([q(-.204, .418, -.12), q(.204, .418, -.12)], .009, "carbon", seg=8)
    p.tube([q(-.204, .418, .10), q(.204, .418, .10)], .009, "carbon", seg=8)
    m2 = m @ place((0, .745, -.216), (-13, 0, 0))
    sit = lambda v: (v[0], v[1] - 1.6 * max(0, v[2] - .10) ** 2, v[2])      # it falls away under the knees,
    hold = lambda v: (v[0], v[1] + .55 * (v[0] ** 2 - .02), v[2])            # and is bent round the back
    if under:
        # One with another on it: only the edges of it show.
        cushion(p, m @ place((0, .429, .015)), (.452, .040, .422), cloth, .055, .006, 0, sit, bend=3, plain=True)
        cushion(p, m2 @ place((0, 0, -.018), (90, 0, 0)), (.398, .034, .245), cloth, .045, .004, 0, hold, bend=3, plain=True)
        return
    cushion(p, m @ place((0, .429, .015)), (.452, .040, .422), cloth, .055, .013, .009, sit, bend=4 + (n > 1), along=2, inner=(.88, .55))
    cushion(p, m2 @ place((0, 0, -.018), (90, 0, 0)), (.398, .034, .245), cloth, .045, .007, 0, hold, bend=4 + (n > 1), along=2, inner=(.85, .45))
    # What holds the back to the tubes. The others stand with theirs to a wall.
    for s in (-1, 1) if n > 1 else ():
        for y in (-.07, .07):
            p.lathe([(.0062, 0), (.0050, .0022), (0, .0030)], tuple(m2 @ Vector((s * .1975, y, -.0275))), "steel", 7, (-103, yaw, 0), caps=False)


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
pile_ = r.part("stack", solid=True, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.4))
for i in range(6):
    stacker(pile_, (-6.95 + .036 * i, .070 * i, 14.7), 90 + (i % 3 - 1) * .5, under=i < 5)

cab = r.part("cabinets", solid=True, touch=dict(sounds=["cabinet_0", "cabinet_1"], volume=.6))
papers = r.part("papers", solid=True, lm=0)  # Folders, a box of card, a clipboard: thin again.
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
        bar(cab, (.075, .040, .003), q(0, y + .100, .2915 + out), "steel", (0, yaw, 0), 0)
        bar(cab, (.065, .030, .002), q(0, y + .100, .2938 + out), "white", (0, yaw, 0), 0)
        if out:
            for s in (-1, 1):
                bar(cab, (.006, .20, .56), q(s * .20, y - .03, out - .008), "putty", (0, yaw, 0), 0)
                bar(cab, (.008, .02, .56), q(s * .212, y - .02, out - .02), "steel", (0, yaw, 0), 0)
            bar(cab, (.40, .006, .56), q(0, y - .13, out - .008), "putty", (0, yaw, 0), 0)
            for j in range(15):
                tall = .235 + dice.uniform(-.006, .012)
                bar(papers, (.36, tall, .004), q(dice.uniform(-.008, .008), y - .127 + tall / 2, .262 + out - .026 * j - .02), "stock", (dice.uniform(-5, 5), yaw, 0), 0,
                    colour=dice.choice(("#c9b27a", "#d9c795", "#b99a62", "#a9b59a")))
    cab.lathe([(.007, 0), (.007, .004), (0, .004)], q(.20, top - .035, .290 + (.33 if i == 1 else 0)), "steel", 12, (90, yaw, 0))
    if i == 0:
        # Somebody's box of things, never collected.
        t = place(q(0, top + .007, .02), (0, yaw + 12, 0))
        for s in (-1, 1):
            bar(papers, (.36, .24, .004), tuple(t @ Vector((0, .12, s * .15))), "stock", (0, yaw + 12, 0), 0, colour="#b08a58")
        for s in (-1, 1):
            bar(papers, (.004, .24, .296), tuple(t @ Vector((s * .178, .12, 0))), "stock", (0, yaw + 12, 0), 0, colour="#b08a58")
        bar(papers, (.35, .004, .29), tuple(t @ Vector((0, .003, 0))), "stock", (0, yaw + 12, 0), 0, colour="#96744a")
        book(papers, tuple(t @ Vector((-.10, .006, -.02))), (.03, .22, .15), "#2f5d73", (0, yaw + 12, 4))
        papers.ball(.055, tuple(t @ Vector((.02, .06, .03))), "rubber_pink", seg=20)
        papers.tube([t @ Vector((.10, .01, .05)), t @ Vector((.15, .36, .08))], .006, "veneer", seg=8)


# The hatch: a lining, a counter through it, a shutter half down, and a bell that nobody comes to.
def through(line, s, out, y=0):
    """A place on a wall's face, s along it and out from it."""
    x, z = on(line, s)
    d = (Vector(line[1]) - Vector(line[0])).normalized()
    return x - d.y * out, y, z + d.x * out


hw = r.part("hatch", solid=True, touch=dict(sounds=["wood_0", "wood_2"], volume=.4))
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
bar(papers, (.22, .004, .31), tuple(pap @ Vector((0, .002, 0))), "veneer", (0, hyaw + 9, 0), .001, grain=2)
for k in range(2):
    bar(papers, (.205, .002, .285), tuple(pap @ Vector((.002 * k, .005 + .0019 * k, -.004))), "white" if k else "key", (0, hyaw + 9 + k, 0), 0)
bar(papers, (.10, .012, .022), tuple(pap @ Vector((0, .012, .143))), "steel", (0, hyaw + 9, 0), .004)
bar(papers, (.0075, .0075, .145), tuple(pap @ Vector((.02, .0118, -.03))), "carbon", (0, hyaw + 50, 0), .002)

# -- a club, with strips -------------------------------------------------------------------------------------------
# On the hatch's counter: three slices of toast 115 mm square, cut once from corner to corner, and too much chicken.
r.mat("lunch", (1.45, 1.45, 1.45), tex="teddy", tile=.055, gloss=.16, wrap=.45, relief=.5)  # crumb, and what is fried in it. What is wet is glaze.
plate_at = place(q(.06, y0 + .012, -.10), (0, hyaw + 180, 0))
pl = r.part("club_plate", tuple(plate_at @ Vector((0, 0, 0))), (0, hyaw + 180, 0), lm=0, smooth_angle=50)
# Canteen china: a green line and a thin one round the rim, and a foot to stand on.
pl.lathe([(.079, 0), (.085, 0), (.087, .0035), (.142, .0160), (.1462, .0186), (.1440, .0204), (.1395, .0192), (.1325, .0172), (.1305, .0166), (.1270, .0156), (.0950, .0082), (.0880, .0072), (0, .0070)], (0, 0, 0), "glaze", 40, caps=False,
         colour=lambda c: "#f1ecdd" if not (.1320 < math.hypot(c.x, c.z) < .1400 and c.y > .0165) else "#5f8f7c")
for i in range(9):  # Crumbs.
    a, q_ = 2.4 * i + .5, .098 + .020 * ((i * 5) % 4) / 3
    heaped(pl, [[(0, 0, 0)], *[[(.0024 * k_ * math.cos(t), y, .0019 * k_ * math.sin(t)) for t in (j * math.tau / 5 for j in range(5))] for k_, y in ((1, .0006), (.7, .0026))], [(0, .0030, 0)]], "lunch",
           lambda k, j, i=i: ("#c98a45", "#8f5423", "#e6b76c")[i % 3], at=(math.cos(a) * q_, .0072 + max(0, q_ - .095) * .26, math.sin(a) * q_), rot=(0, 40 * i, 0))
# And a pot of something, which comes up its sides a little.
pl.lathe([(.022, 0), (.0238, .0012), (.0262, .0075), (.0255, .0088), (.0278, .0160), (.0272, .0172), (.0298, .0262), (.0312, .0274), (.0308, .0288), (.0288, .0284), (.0276, .0222)], (0, .0075, -.075), "glaze", 26, caps=False, colour="#f4efe2")
pl.lathe([(.0278, .0232), (.0266, .0216), (.0200, .0208), (.0100, .0216), (0, .0210)], (0, .0075, -.075), "glaze", 26, caps=False, wobble=.03, colour=lambda c: "#e0a02c" if math.hypot(c.x, c.z + .075) < .024 else "#b8761c")
CLUB, TOAST = .081, .0120
PALE, DARK = "#eebd6a", "#a2561a"


def crumbed(co):
    t = .5 + 1.1 * noise.noise(co * 95) + .5 * noise.noise(co * 260)
    return mix(DARK, PALE, max(0, min(1, t)))


def toast(p, cut, y, seed):
    """A slice, cut: crust down the two sides that had it, crumb where the knife went, and browned on its faces."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(cut, cut[1:] + cut[:1]))
    line, crust = [], []
    onleg = lambda q: q[1] < -.004 and abs(CLUB - abs(q[0]) + q[1]) < .007
    for a, b in zip(cut, cut[1:] + cut[:1]):
        rind = (onleg(a) or a[1] == 0) and (onleg(b) or b[1] == 0) and not (a[1] == 0 and b[1] == 0)
        n = max(1, round(math.dist(a, b) / .022))
        for i in range(n):
            line.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
            crust.append(rind)
    if area < 0:
        line, crust = line[::-1], (crust[::-1][1:] + crust[::-1][:1])
    rind = [crust[j] or crust[j - 1] for j in range(len(line))]
    cx, cz = (sum(q[i] for q in line) / len(line) for i in (0, 1))
    ring = lambda k_, h_: [(cx + (x - cx) * k_, y + h_ + .0009 * noise.noise(Vector((x * 40, z * 40, seed))), cz + (z - cz) * k_) for x, z in line]
    brown = lambda j, k: .84 + .22 * noise.noise(Vector((line[j][0] * 45, line[j][1] * 45, seed + k)))

    def paint(k, j):
        c = "#dca45c" if k in (0, 5, 6) else ("#7a421a" if k in (1, 4) else "#9a5a28") if rind[j] else "#dda95e" if k in (1, 4) else "#f6e4bd"
        return tuple(v * min(1, brown(j, k)) for v in rgb(c))
    heaped(p, [[(cx, y + .0004, cz)], ring(.985, .0004), ring(1, .0028), ring(1, TOAST - .0028), ring(.985, TOAST - .0002), ring(.80, TOAST + .0003), [(cx, y + TOAST + .0005, cz)]], "lunch", paint)


def fried(p, x, y, back, out, seed, sliced):
    """A strip of chicken: flattened, knobbly, and crumbed. sliced: the knife went through it too, and it is white inside."""
    ends = [(.0, 0), (.025, .55), (.12, .90), (.32, 1.02), (.55, .94), (.78, 1.03)] + ([(.97, 1), (1, .95)] if sliced else [(.91, .84), (.98, .46), (1, 0)])
    many = 12
    rings = []
    for t, k_ in ends:
        z = back + (out - back) * t
        mid = Vector((x + .0022 * math.sin(t * 5 + seed), y + .0014 * math.sin(t * 7 + 2 * seed), z))
        ring = []
        for j in range(many):
            a = j * math.tau / many
            way = Vector((math.sin(a), math.cos(a), t * 2.2))
            lump = 1 + .30 * noise.noise(way * 1.5 + Vector((seed * 3.7, 0, 0))) + .16 * noise.noise(way * 3.9 + Vector((0, seed * 2.3, 0)))
            ring.append(mid + Vector((math.sin(a) * .0150, math.cos(a) * .0112, 0)) * k_ * lump)
        rings.append(ring if k_ else [mid])
    heaped(p, rings, "lunch", lambda k, j: crumbed(rings[k][j % len(rings[k])]), soft_to=80)
    if sliced:
        # White inside, in long grains, and a darker line where the crumb begins.
        mid = sum(rings[-1], Vector()) / many
        lap = [mid + (q - mid) * .90 + Vector((0, 0, .0004 + .0009 * noise.noise(q * 300 + Vector((seed, 0, 0))))) for q in rings[-1]]
        heaped(p, [rings[-1], lap, [mid + Vector((0, 0, .0010))]], "glaze", lambda k, j: "#c08a4c" if k == 0 else mix("#e2c69c", "#f6ead4", .5 + noise.noise(Vector((j * 1.7, seed, k)))) if k == 1 else "#f4e6cc")


def lettuce(p, y, seed, right):
    """One leaf, wider than the bread, thin, and frilled where it comes out."""
    nu, nv = 22, 3
    top_, under_ = [], []
    for i in range(nu + 1):
        x = -CLUB - .003 + (right + CLUB + .003) * i / nu
        back = -(CLUB - min(CLUB, abs(x))) - .0016 - .0016 * math.sin(x * 170 + 2 * seed) - .0009 * math.sin(x * 420)  # It hangs over the crust behind.
        out = .0075 + .0045 * math.sin(x * 92 + seed) + .0025 * math.sin(x * 211 + 2 * seed)
        col = []
        for j in range(nv + 1):
            t = (j / nv) ** .7
            frill = max(0, t - .55) / .45
            col.append(Vector((x + .0016 * frill * math.sin(x * 390 + seed), y + (.0014 if j else -.0024) + frill * (.0034 * math.sin(x * 262 + seed) - .0022), back + (out - back) * t)))
        top_.append(col)
        under_.append([q - Vector((0, .0009 if 0 < j < nv and 0 < i < nu else 0, 0)) for j, q in enumerate(col)])
    dye = lambda i, j: mix(("#a9c65c", "#8fb548", "#6d9c36", "#4f8428")[j], "#dbe6a0", .35 * max(0, noise.noise(Vector((i * .7, j, seed)))))
    faces = []
    for i in range(nu):
        for j in range(nv):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            faces += [([top_[a][b] for a, b in q], None, [rgb(dye(a, b)) for a, b in q]), ([under_[a][b] for a, b in q[::-1]], None, [rgb(dye(a, b)) for a, b in q[::-1]])]
    skin(p, faces, "glaze", soft_to=70)


def club(p, bitten=False):
    """Half of one, lying down. The cut faces +z, and what is in it comes out there."""
    leg = lambda t: (t, -(CLUB - abs(t)))
    cut = [leg(-CLUB + .0060), (-CLUB + .0024, -.0028), (-CLUB + .0040, -.0008), (-CLUB + .0085, 0), *([(.022, 0), (.0165, -.006), (.0170, -.014), (.0270, -.021), (.0205, -.028), (.0235, -.036), leg(.040)] if bitten else [(CLUB - .0085, 0), (CLUB - .0040, -.0008), (CLUB - .0024, -.0028), leg(CLUB - .0060)]), (.0085, -CLUB + .0085), (0, -CLUB + .0050), (-.0085, -CLUB + .0085)]
    for k in range(3):
        toast(p, cut, .042 * k, k + 1)
    for k in range(2):
        y = TOAST + .042 * k
        lettuce(p, y, k + 1.3, .021 if bitten else CLUB + .003)
        for i, x in enumerate((-.0505, -.0185, .0135, .0450)):
            if bitten and i > 1:
                continue
            back, out = -(CLUB - abs(x)) + .012, .009 + .008 * ((i * 2 + k) % 3) / 2
            sliced = (i + k) % 2 == 1
            fried(p, x, y + .0148, back, .0035 if sliced else out, 3 * k + i + 1, sliced)
        for i, x in enumerate((-.032,) if bitten else (-.032, .026)):
            q = math.hypot
            p.lathe([(0, 0), (.0205, 0), (.0232, .0006), (.0236, .0020), (.0222, .0032), (.0205, .0034), (.0120, .0032), (0, .0034)], (x, y + .0262, -.0125), "glaze", 18, caps=False,
                    colour=lambda c, x=x: "#a9281a" if q(c.x - x, c.z + .0125) > .0215 else "#e2694c" if q(c.x - x, c.z + .0125) > .016 else "#c93f28")
    p.tube([(-.012, .060, -.030), (-.012, .1265, -.030), (-.012, .1300, -.030)], [.0012, .0012, .0003], "stock", seg=6, colour="#dcb67c")
    p.lathe([(0, .1050), (.0045, .1058), (.0078, .1092), (.0086, .1140), (.0074, .1192), (.0042, .1226), (.0022, .1232), (.0016, .1224), (0, .1224)], (-.012, 0, -.030), "glaze", 14, caps=False,
            colour=lambda c: "#c2402a" if c.y > .1215 and math.hypot(c.x + .012, c.z + .030) < .0030 else mix("#6f8026", "#94a03c", .5 + noise.noise(c * 160)))


for i, a in enumerate((-45, 45)):
    tail = "" if i == 0 else "_2"
    lie_ = tuple(plate_at @ Vector((math.sin(math.radians(a)) * (CLUB + .010), .0100, math.cos(math.radians(a)) * (CLUB + .010))))
    turn_ = 0, hyaw + 180 + a, 0
    club(r.part("club", lie_, turn_, smooth_angle=40, edible=dict(stages=["club_bit" + tail, "club_pick" + tail], returns=30, name="Chicken strip club", bite="bite", crumbcolour="#d99a4e")))
    club(r.part("club_bit", lie_, turn_, smooth_angle=40, loose=True), True)
    left = r.part("club_pick", lie_, turn_, smooth_angle=40, loose=True)
    left.tube([(-.040, .0012, -.030), (.026, .0012, -.030), (.0295, .0012, -.030)], [.0012, .0012, .0003], "stock", seg=6, colour="#dcb67c")
    left.prism([(-.030, -.046), (0, -.076), (.012, -.064), (.004, -.056), (-.004, -.060), (-.022, -.040)], .010, (0, 0, 0), "lunch", colour="#b9793a")

# Four minutes past four, as it was yesterday.
clock = r.part("clock", through((hatch_back[1], hatch_back[0]), 2.25, 0, 2.62), (0, wall_at((hatch_back[1], hatch_back[0]), (1, 10))[2], 0), touch=dict(sounds=["tink_1"], volume=.25))
clock.lathe([(.160, 0), (.167, .003), (.1695, .010), (.1690, .028), (.1650, .037), (.1590, .0405), (.1545, .0390), (.1520, .0340), (.1512, .0250)], (0, 0, 0), "carbon", 48, (90, 0, 0), caps=False)
printed(clock, "dial", .1520, (0, 0, .0258), seg=40)
# Broad hands with their tails, and a thin red one that has stopped where it was.
for deg, long, wide, thin, z in ((122, .112, .0125, .60, .0290), (24, .158, .0095, .55, .0318)):
    # Clockwise for somebody looking at it, whose right is the clock's left.
    a = math.radians(-deg)
    bar(clock, (wide, long, .0016), (math.sin(a) * long * .30, math.cos(a) * long * .30, z), "carbon", (0, 0, deg), .0004, taper=thin)
a = math.radians(-222)
bar(clock, (.0022, .165, .0010), (math.sin(a) * .049, math.cos(a) * .049, .0342), "signal_red", (0, 0, 222), 0)
clock.lathe([(.0085, 0), (.0080, .0010), (0, .0010)], (-math.sin(a) * .033, -math.cos(a) * .033, .0338), "signal_red", 14, (90, 0, 0), caps=False)
clock.lathe([(.0095, .0258), (.0095, .0325), (.0060, .0335), (.0060, .0360), (.0045, .0372), (0, .0374)], (0, 0, 0), "carbon", 16, (90, 0, 0), caps=False)

# -- a machine that only sells the one thing, and it is almond water ---------------------------------------------
def tin(p, at=(0, 0, 0), empty=False, seg=20, face=None):
    """A drinks can: printed from the foot to the shoulder, a rolled rim, a lid set down in it, a ring to pull. The almonds look
    towards face. empty: somebody has had it, and given it a squeeze."""
    fine = seg > 17
    foot, top = (.0305, .0065), [(.0318, .1070), (.0275, .1145)]
    prof = [foot, (.0330, .0130), *((.0330, y) for y in ((.030, .044, .056, .068, .084, .1010) if empty else (.1010,))), *top] if seg > 11 else [(.0326, .0045), (.0330, .1040), (.0268, .1160)]
    tipped = (-7, 0, 6) if empty else (0, 0, 0)
    lid = place((.0025, .1062, -.002), tipped) @ place((0, -.1145, 0)) if empty else place((0, 0, 0))

    def squeezed(q):
        a, dent = math.atan2(q.z, q.x), .34 * math.exp(-((q.y - .060) / .021) ** 2)
        k = 1 - dent * (.5 + .5 * math.cos(2 * a + q.y * 30)) - .16 * dent * math.cos(5 * a + q.y * 60)
        w = Vector((q.x * k, q.y, q.z * k))
        return w.lerp(lid @ w, max(0, min(1, (q.y - .034) / .064)))
    wrapped(p, prof, seg, "can", at=at, face=face or 0, front=230 / 1344, move=squeezed if empty else None, **(dict(soft_to=40) if empty else {}))
    if seg < 12:
        p.lathe([(.0268, .1160), (0, .1155)], at, "steel", seg, caps=False)
        return
    q = lambda x, y, z: tuple(Vector(at) + lid @ Vector((x, y, z)))
    p.lathe([(.0272, .1138), (.0283, .1165), (.0270, .1182), (.0256, .1166), (.0246, .1132), (.0215, .1148), (0, .1148)] if fine else [(.0275, .1143), (.0270, .1180), (.0248, .1136), (0, .1140)],
            q(0, 0, 0), "steel", seg, tipped, caps=False)
    if not fine:
        return
    p.lathe([(0, .0045), (.018, .004), (.0225, 0), (.0245, .0005), (.0305, .0063), (.0308, .0082)], at, "steel", seg, caps=False)
    round_ = lambda rx, rz, y, z, n: [q(math.cos(a) * rx, y, z + math.sin(a) * rz) for a in (i / n * math.tau for i in range(n))]
    if empty:
        skin(p, [(round_(.0092, .0076, .1152, .0112, 14)[::-1], None)], "void")
        hoop(p, round_(.0096, .0080, .1150, .0112, 14), .0006, "steel", 4)
    else:
        hoop(p, round_(.0094, .0078, .1146, .0112, 14), .0005, "steel", 4)
    # The ring, its nose over the mouth, and the rivet.
    hoop(p, round_(.0066, .0068, .1164, -.0092, 12), .0012, "steel", 5)
    heaped(p, [[(q_ * math.cos(a) * .0072, y, .0006 + q_ * math.sin(a) * .0066) for a in (i / 10 * math.tau for i in range(10))] for q_, y in ((1, .1156), (1.04, .1166), (.90, .1172), (0, .1172))], "steel",
           lambda k, j: (1, 1, 1), at=q(0, 0, 0), rot=tipped)
    p.lathe([(.0026, .1168), (.0024, .1180), (0, .1184)], q(0, 0, 0), "steel", 8, tipped, caps=False)


x, z, yaw = wall_at(north, (1.35, 19.4), .42)
vm = place((x, 0, z), (0, yaw, 0))
v = r.part("machine", (x, 0, z), (0, yaw, 0), solid=True, touch=dict(sounds=["cabinet_0", "metal_0"], volume=.5))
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
# Six trays of them, each can in a turn of its spring. The wire goes over in the gap before a can and under the middle of it.
SOLD = {(3, 2): 0, (1, 5): 1, (4, 0): 1, (2, 3): 1}
for k in range(6):
    y = Y0 + .036 + .193 * k
    bar(v, (X1 - X0 - .004, .006, .34), (GX, y, .155), "steel", bevel=0)
    bar(v, (X1 - X0 - .004, .030, .006), (GX, y + .003, .327), "putty", bevel=.0015)
    for j in range(6):
        cx = X1 - .062 - .1092 * j
        bar(v, (.030, .014, .002), (cx, y + .003, .331), "white", bevel=0)
        wire = [(cx + math.cos(a) * .0405, y + .046 + math.sin(a) * .0405, .3115 - .076 * (a / math.tau - .25)) for a in (math.radians(78 + 30 * t) for t in range(14))]
        v.tube(wire, .0018, "steel", seg=3, caps=False)
        for row in range(SOLD.get((k, j), 2)):
            tin(v, (cx, y + .0066, .2735 - .076 * row), seg=(14, 10)[row], face=0 if row == 0 else None)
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
        v.lathe([(.0165, 0), (.0165, .006), (.013, .009), (0, .0095)], (-.349 + s * .030, 1.545 - .050 * k, F_ + .010), "key", 14, (90, 0, 0))
        v.lathe([(.0195, 0), (.0195, .002), (.0168, .003)], (-.349 + s * .030, 1.545 - .050 * k, F_ + .010), "steel", 14, (90, 0, 0), caps=False)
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
    tin(c, face=yaw)
    e = r.part("almond_empty", p, loose=True)
    tin(e, empty=True, face=yaw)
wx, wz, wy = wall_at(north, (.70, 19.4))
end = outlet(wires, wx, wz, wy, y=.32, plug=True)
flex(wires, [tuple(vm @ Vector((-.42, .10, -F_ + .008))), tuple(vm @ Vector((-.47, .02, -F_ - .025))), tuple(vm @ Vector((-.56, .012, -F_ - .01))), tuple(end + Vector((.02, -.20, 0))), tuple(end)], .005)
# A bin beside it. It has never been emptied and never been full.
bn = r.part("bin", tuple(vm @ Vector((.78, 0, -.08))), solid=True, touch=dict(sounds=["metal_1", "metal_2"], volume=.3), burn=dict(takes=12, burnt="bin_burnt", flame=1.1))


def pail(p, mat, **kw):
    """Pressed out of sheet: a foot, two beads round it so that it keeps its shape, a rolled rim, and the lap down one side."""
    wall_ = lambda y: .1405 + .0325 * y / .56
    prof = [(0, .010), (.128, .010), (.133, 0), (.1415, 0), (.1450, .006), (.1450, .020), (.1416, .026)]
    for y in (.150, .405):
        prof += [(wall_(y), y), (wall_(y) + .0048, y + .008), (wall_(y) + .0048, y + .016), (wall_(y), y + .024)]
    prof += [(.1722, .550), (.1795, .555), (.1822, .565), (.1795, .575), (.1735, .578), (.1690, .572), (.1680, .555), (.1385, .030), (0, .030)]
    p.lathe(prof, (0, 0, 0), mat, 32, caps=False, **kw)
    m = place((0, 0, 0), (0, 152, 0))
    for lo, hi in ((.030, .148), (.176, .403), (.431, .548)):
        bar(p, (.020, hi - lo, .0030), tuple(m @ Vector((0, (lo + hi) / 2, wall_((lo + hi) / 2) + .0004))), mat, (3.32, 152, 0), 0, **kw)


pail(bn, "putty")
for i, (a, q_) in enumerate(((20, .055), (150, .062), (260, .070), (330, .03))):
    bn.rock(.042 + .006 * (i % 3), (math.sin(a) * q_, .068 + (.05 if i == 3 else 0), math.cos(a) * q_), "white", (1, .85, 1), .35, 2, smooth=False)
# A bag in it, turned down over the rim and never quite straight.
def bag(j, k, q_, y, much):
    """Where the bag is at a point round it, in one of the rings below: gathers that run down it, and a hem that is nowhere level."""
    a = j * math.tau / 48
    round_ = Vector((2 * math.cos(a), 2 * math.sin(a), 0))
    fold = .55 * noise.noise(round_ * 1.6 + Vector((0, 0, k * .22))) + .30 * math.sin(11 * a + 1.3 * math.sin(3 * a) + k * .15) + .22 * math.sin(17 * a + 2 * math.sin(2 * a))
    out = q_ + much * (fold - (1.0 if k < 4 else -.8))
    hem_ = max(0, k - 5) / 2
    return out * math.cos(a), y + hem_ * (.030 * noise.noise(round_ + Vector((0, 0, 7))) + .0035 * math.sin(9 * a)), out * math.sin(a)


BAG = ((.1360, .060, .011), (.1500, .300, .009), (.1655, .545, .0025), (.1690, .582, .0012), (.1770, .5875, .0006), (.1845, .582, .0012), (.1862, .560, .0030), (.1868, .520, .0050), (.1838, .5185, .0045))
heaped(bn, [[bag(j, k, *ring_) for j in range(48)][::-1] for k, ring_ in enumerate(BAG)], "stock",
       lambda k, j: tone((.62, .74, .84, .93, .98, .97, .93, .88, .70)[k], .10), soft_to=70)
# It is now empty.
bb = r.part("bin_burnt", tuple(vm @ Vector((.78, 0, -.08))), loose=True)
bb.lathe([(.137, .070), (.10, .088), (.04, .102), (0, .104)], (0, 0, 0), "stock", 12, caps=False, wobble=.12, colour="#6f6a65")
pail(bb, "stock", colour=lambda c: mix("#14110f", "#b8ad92", max(0, min(1, (.43 - c.y) * 2.6 + .5 * noise.noise(c * 9))) if math.hypot(c.x, c.z) > .137 + .0325 * max(0, c.y) / .56 else 0))

# -- and then, round a corner, for no reason, a swimming pool -----------------------------------------------------
wet = r.part("pool_walls", solid=True)
for z, y in ((12.225, 1.125), (12.225, .975), (12.375, .975), (15.675, 2.325)):
    x, z, _ = wall_at(pool_east, (7.8, z))
    GAPS.append(Vector((x, y, z)))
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
    lay(p, inner_, mat, smooth=True)
    faces.append(([q(s0, 0), q(s1, 0), q(s1, 0, 1), q(s0, 0, 1)], [(s0, 0), (s1, 0), (s1, -deep), (s0, -deep)]))
    lay(p, faces, mat)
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
tiled(wet, [([(q[0], PH, q[1]) for q in pool], [q for q in pool])], "pool_tile", step=.6)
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
lay(deck, [([(x, 0, z) for x, z in ring][::-1], ring[::-1]) for ring in pieces], "pool_tile")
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
lay(deck, [([(q[0], 0, q[1]) for q in (sill[0], mid(sill[0], sill_b[1], .5), mid(sill[1], sill_b[0], .5), sill[1])][::-1],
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
    lay(deck, [([(a[0], lo, a[1]), (b[0], lo, b[1]), (b[0], hi, b[1]), (a[0], hi, a[1])], [(u(a), lo), (u(b), lo), (u(b), hi), (u(a), hi)])], mat)


for a, b in ((basin[0], basin[1]), (basin[1], basin[2]), (basin[2], basin[3]), (basin[3], basin[0])):
    panel(a, b, band, 0, "pool_band")
panel(basin[2], basin[3], -DEEP, band, "pool_tile")
steps = 5
for k in range(steps):
    z0, y = BZ0 + W4 * k, band * (k + 1)
    lay(deck, [([(BX0, y, z0), (BX0, y, z0 + W4), (BX1, y, z0 + W4), (BX1, y, z0)], [(BX0, z0), (BX0, z0 + W4), (BX1, z0 + W4), (BX1, z0)])], "pool_tile")
    panel((BX0, z0 + W4), (BX1, z0 + W4), y - .15, y, "pool_tile")
    bar(deck, (BX1 - BX0, .012, .040), ((BX0 + BX1) / 2, y - .002, z0 + W4 - .015), "pool_band", bevel=.004)
    if k:
        panel((BX1, z0), (BX1, z0 + W4), y, band, "pool_tile")
        panel((BX0, z0 + W4), (BX0, z0), y, band, "pool_tile")
zs = BZ0 + W4 * steps
panel((BX1, zs), (BX1, BZ1), -DEEP, band, "pool_tile")
panel((BX0, BZ1), (BX0, zs), -DEEP, band, "pool_tile")
lay(deck, [([(BX0, -DEEP, zs), (BX0, -DEEP, BZ1), (BX1, -DEEP, BZ1), (BX1, -DEEP, zs)], [(BX0, zs), (BX0, BZ1), (BX1, BZ1), (BX1, zs)])], "pool_tile")
# The edge: glazed pieces 0.3 m long with a round nose, 4 mm of grout between them, and one that turns at each corner.
NOSE = [(0, -.034), (.010, -.034), (.0165, -.031), (.0205, -.024), (.0215, -.014), (.020, -.003), (.015, .006), (.006, .012), (-.004, .014), (-.142, .014), (-.148, .011), (-.150, .004), (-.150, 0)]
sweep(deck, basin, [(max(-.147, min(.017, a - math.copysign(.003, a + .06))) if a else 0, max(-.031, min(.0105, b))) for a, b in NOSE], "mortar", closed=True)
for i in range(4):
    a, b = Vector(basin[i]), Vector(basin[(i + 1) % 4])
    way, before_ = (b - a).normalized(), (a - Vector(basin[i - 1])).normalized()
    glaze = lambda: tone(wear.uniform(.90, 1), wear.uniform(0, .10))
    sweep(deck, [a - before_ * .148, a, a + way * .148], NOSE, "coping", colour=glaze())
    many = round(((b - a).length - .30) / .3)
    long = ((b - a).length - .30) / many
    for k in range(many):
        s = .15 + long * k
        if (i, k) == (1, 9):
            continue        # and one is gone
        sweep(deck, [a + way * (s + .002), a + way * (s + long - .002)], NOSE, "coping", colour=glaze())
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
    # Bent in one go over a former: straight, round, and straight again down into the water.
    deck.tube([(x, 0, BZ1 + .33), (x, .55, BZ1 + .33), *[(x, .66 + .235 * math.sin(a), BZ1 + .1125 + .2175 * math.cos(a)) for a in (math.radians(9 * i) for i in range(21))], (x, .55, BZ1 - .105), (x, -.74, BZ1 - .105)], .0195, "steel", seg=16, _smooth=True)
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
rg = r.part("ring", (5.5, -.055, 15.9), (0, 0, 0), grab=dict(name="Rubber ring", mass=.4, floats=True, tags_out=[]), touch=dict(sounds=["rubber_0", "rubber_1"], volume=.4))
for k in range(8):
    # Eight pieces, pink and not, sealed where they meet.
    a0 = 2 * math.pi * k / 8
    round_ = lambda t, j, fat=.10: (math.cos(a0 + math.pi / 4 * t / 6) * (.355 + math.cos(2 * math.pi * j / 20) * fat), math.sin(2 * math.pi * j / 20) * fat, math.sin(a0 + math.pi / 4 * t / 6) * (.355 + math.cos(2 * math.pi * j / 20) * fat))
    skin(rg, [([round_(t, j), round_(t, j + 1), round_(t + 1, j + 1), round_(t + 1, j)], None) for t in range(6) for j in range(20)], "rubber_pink" if k % 2 else "white", smooth=True)
    hoop(rg, [round_(0, j, .1005) for j in range(20)], .0022, "white", 3)
hoop(rg, [(math.cos(a) * .256, 0, math.sin(a) * .256) for a in (i / 48 * 2 * math.pi for i in range(48))], .0035, "rubber_pink", 6)
rg.lathe([(.013, 0), (.011, .010), (.008, .012), (.008, .020), (0, .021)], (.355, .096, 0), "white", 14)
# A coved tile along the foot of the walls, darker, so that it can be hosed down.
nook = on((pool[2], pool[3]), 2.05 - .675), on((pool[2], pool[3]), 2.05 + .675)
for line in ([door_ends[1], pool[1], pool[2], nook[0]], [nook[1], pool[3], pool[0], door_ends[0]]):
    line = [Vector(q) for q in line]
    line[0] += (line[1] - line[0]).normalized() * .004
    line[-1] += (line[-2] - line[-1]).normalized() * .004
    sweep(wet, line, [(.036, 0), (.022, .003), (.011, .010), (.005, .021), (.0035, .036), (.0035, .148), (0, .151)], "pool_band")
r.light((5.6, 2.9, 16), "#d4f2ea", 1.7, 8, bulb=.4)
r.light((5.6, 2.9, 12.1), "#d4f2ea", 1.3, 7, bulb=.4)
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
          [(.055, 0), (.055, .010), (.045, .016), (-.010, .016), (-.014, .010), (-.014, 0), (.003, 0)], "trim", closed=True, wall=True, at=(cx, 0, cz), rot=(0, w0[2], 0))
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
fx_.lathe([(0, .008), (.057, 0), (.0655, .0012), (.0722, .0070), (.0745, .0170), (.0745, .3380), (.0736, .3600), (.0695, .3820), (.0610, .4000), (.0480, .4135), (.0340, .4215), (.0256, .4245), (.0250, .4310)], (0, 0, 0), "signal_red", 24, caps=False)
for s in (-1, 1):  # The hose hangs between the two halves of the label.
    wrapped(fx_, [(.0762, .1500), (.0762, .2600)], 24, "pull", face=90 * s, front=.5, span=.5)
fx_.lathe([(.0270, .4280), (.0270, .4400), (.0245, .4425), (.0245, .4470), (.0165, .4490), (.0165, .4690), (.0140, .4715), (0, .4715)], (0, 0, 0), "brass_dull", 16, caps=False)
bar(fx_, (.0200, .0170, .0300), (0, .4590, .0080), "brass_dull", bevel=.002)
# What one carries it by, and what one squeezes against that, on a pin through two cheeks.
strap(fx_, [(.4705, -.0180), (.4735, .0050), (.4735, .0420), (.4680, .0740), (.4570, .0960), (.4500, .1010)], .0215, .0030, "steel")
strap(fx_, [(.4860, -.0240), (.4960, -.0060), (.5030, .0300), (.5120, .0760), (.5130, .0980), (.5070, .1070)], .0200, .0030, "steel")
for s in (-1, 1):
    bar(fx_, (.0022, .0340, .0260), (s * .0120, .4830, -.0100), "steel", bevel=0)
fx_.tube([(-.0150, .4900, -.0140), (.0150, .4900, -.0140)], .0028, "steel", seg=8)
# The pin that has to come out first, on its ring, and a bit of plastic to show that nobody has.
fx_.tube([(-.0190, .4840, .0020), (.0210, .4840, .0020)], .0017, "steel", seg=6)
hoop(fx_, [(.0222 + .0020 * math.cos(a), .4735 + .0112 * math.cos(a), .0020 + .0112 * math.sin(a)) for a in (i / 14 * math.tau for i in range(14))], .0013, "steel", 5)
hoop(fx_, [(-.0165, .4745 + .0105 * math.cos(a), .0020 + .0045 * math.sin(a)) for a in (i / 10 * math.tau for i in range(10))], .0009, "key", 4)
# How hard it is pressed.
fx_.lathe([(.0060, 0), (.0060, .0040), (.0145, .0045), (.0162, .0060), (.0162, .0135), (.0150, .0150), (.0138, .0138), (.0138, .0125)], (.0155, .4590, .0020), "brass_dull", 18, (0, 0, -90), caps=False)
printed(fx_, "gauge", .0140, (.0155 + .0128, .4590, .0020), seg=18, rot=(0, 90, 0))
fx_.lathe([(.0110, 0), (.0110, .0080), (.0098, .0090)], (0, .4590, .0220), "steel", 12, (90, 0, 0), caps=False)
fx_.curve([(0, .4590, .0240), (0, .4570, .0560), (0, .4180, .0900), (0, .3300, .0935), (0, .2400, .0920), (0, .2000, .0920)], .0085, "carbon", seg=7, steps=3)
fx_.lathe([(.0045, -.0560), (.0078, -.0700), (.0082, -.0690), (.0062, -.0500), (.0098, -.0120), (.0100, .0060), (.0118, .0080), (.0118, .0300), (.0100, .0320), (.0092, .0330)], (0, .2000, .0920), "carbon", 12, caps=False)
strap(fx_, [(.2900, .0750), (.2900, .0800), (.2900, .0830)], .0300, .0150, "steel")
fx_.lathe([(.0100, 0), (.0108, .0010), (.0108, .0130), (.0100, .0140)], (0, .2830, .0928), "steel", 12, caps=False)
for y in (.10, .30):
    bar(bw, (.045, .035, .030), tuple(place((ex, .62 + y, ez), (0, eyaw, 0)) @ Vector((0, 0, -.0845))), "carbon", (0, eyaw, 0), 0)
dw = [wall_at((south_back[1], south_back[0]), q) for q in door_ends]
cx, cz, yaw = (dw[0][0] + dw[1][0]) / 2, (dw[0][1] + dw[1][1]) / 2, dw[0][2]
sweep(bw, [(-.75, 0), (-.75, 2.6), (.75, 2.6), (.75, 0)], [(.075, 0), (.075, .012), (.060, .020), (.010, .020), (-.006, .014), (-.006, 0), (.003, 0)], "trim", wall=True, at=(cx, 0, cz), rot=(0, yaw, 0))


# The mat is the kind that lies inside every office: a rubber tray with a sloping edge, and ribs of pile that people wipe
# their feet on. They have done it in the same two places for a long time.
hm_ = f.home_mat(r, (0, .005, 1.3), 0, "mustard", "carbon")
bmesh.ops.delete(hm_.bm, geom=hm_.bm.verts[:], context="VERTS")
hm_.sweep([(-.003, -.0046), (.004, -.0030), (.028, .0075), (.034, .0102), (.041, .0102), (.0425, .0040)], [(a, 0, b) for a, b in ((-.475, -.300), (.475, -.300), (.475, .300), (-.475, .300))], "carbon", closed=True)
hm_.box((.870, .0036, .520), (0, .0032, 0), "mustard", bevel=0, colour="#5d4a35")
RIBS, LONG = 27, 8


def trod(x, z):
    """How much is left of the pile there: least where the feet go, in the middle of either way in."""
    worn = max(math.exp(-((x - s * .14) / .10) ** 2 - ((z + .03) / .19) ** 2) for s in (-1, 1))
    return worn * (.75 + .5 * noise.noise(Vector((x * 9, z * 9, 3))))


for k in range(RIBS):
    z = (k - (RIBS - 1) / 2) * .0190
    faces, dark = [], k % 9 in (2, 6)
    for i in range(LONG):
        at_ = [(-.4345, -.420, *(-.420 + .84 * n / (LONG - 2) for n in range(1, LONG - 1)), .4345)[i + e] for e in (0, 1)]
        dye = [[tuple(a * b for a, b in zip(rgb("#7d6444" if dark else "#ffffff"), tone(k_ * (1 - .42 * trod(x, z)) * (.93 + .14 * noise.noise(Vector((x * 14, k, 1)))), .5 * trod(x, z)))) for k_ in (.72, 1)] for x in at_]
        ridge = [.0040 if abs(x) > .43 else .0118 - .0026 * trod(x, z) for x in at_]
        for s in (-1, 1):
            q = [(at_[0], .0040, z + s * .0090), (at_[0], ridge[0], z), (at_[1], ridge[1], z), (at_[1], .0040, z + s * .0090)]
            c = [dye[0][0], dye[0][1], dye[1][1], dye[1][0]]
            faces.append((q[::-s], None, c[::-s]))
    skin(hm_, faces, "mustard", soft_to=100)
r.spawn((0, .03, 1.3), 0)

# Bare paper, where a painting could hang: along a wall's line, and how high its middle is. The server says whether one does.
def hangs(name, line, s, w, h_, y=1.55, out=0.0):
    a, b = Vector(line[0]), Vector(line[1])
    d = (b - a).normalized()
    q, n = a + d * s, Vector((-d.y, d.x))
    r.spot("art", (q.x + n.x * out, y, q.y + n.y * out), (0, math.degrees(math.atan2(n.x, n.y)), 0), name=name, size=[w, h_])


hangs("by the door", (plan[7], plan[8]), 3.75, .75, 1.0)
hangs("by the rug", (plan[6], plan[7]), 2.35, .9, 1.2)
hangs("round the corner", ellb, 2.60, .8, 1.05)
hangs("by the window", pool_west, 1.45, 1.3, 1.0)
hangs("waiting room", south_back[::-1], 1.40, .9, 1.2)
hangs("round room", (drum[29], drum[30]), .21, .6, .8, out=.005)  # the drum has flat sides, .43 m long
r.spot("bits", (0, 1.7, 9), of="motes", size=[13, 2.6, 16], rate=9)
r.spot("probe", (0, 1.6, 5.4), size=[15.4, HT, 10.6], centre=[0, HT / 2 - 1.6, 0])
r.spot("probe", (5.5, 1.9, 15.5), size=[4.6, PH, 8.8], centre=[0, PH / 2 - 1.9, 0])
r.spot("probe", (-2, 1.6, 14.8), size=[11, HT, 9], centre=[0, HT / 2 - 1.6, 0])
# No darker or lighter than the far wall is, so that it takes the edge off the far end and glows nowhere.
r.spot("probe", (DM.x, 1.6, DM.y), size=[2 * DR + .3, 4.0, 2 * DR + .3], centre=[0, .4, 0])
r.air(ambient="#8f8768", fog="#b3a676", density=.030, bounds=((-2.3, 1.55, 12.6), (21.0, 5.1, 26.2)))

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
# The bottle sits down in this by its shoulders.
p.lathe([(.139, 0), (.138, .040), (.131, .064), (.117, .075), (.108, .072), (.062, .024), (.042, .008), (.042, -.006)], (0, .913, 0), "carbon", 36, caps=False)
# Paper cones, in a tube on its side.
p.lathe([(.034, .0), (.036, .30), (.033, .30), (.031, .006)], (.194, .56, .02), "glass_clear", 20, caps=False)
for y in (.60, .82):
    bar(p, (.022, .022, .030), (.160, y, .02), "carbon", bevel=.004)
    hoop(p, [(.194 + math.cos(a) * .0375, y, .02 + math.sin(a) * .0375) for a in (i / 20 * 2 * math.pi for i in range(20))], .003, "carbon", 6)
for k in range(6):
    y = .568 + .022 * k
    p.lathe([(.004, .0), (.029, .062), (.0305, .062), (.029, .0635), (.0275, .062), (.004, .004)], (.194, y - .062, .02), "white", 18, caps=False)
r.mat("bottle", "#a9d6e6", shader="Glass", alpha=.34)
b = r.part("porch_bottle", (-1.42, .912, -.46), porch=True, loose=True)
b.lathe([(.026, -.055), (.028, -.050), (.028, .010), (.034, .030), (.100, .075), (.133, .115), (.136, .135), (.136, .175), (.131, .182), (.131, .192), (.136, .200), (.136, .245), (.131, .252), (.131, .262),
         (.136, .270), (.136, .345), (.128, .372), (.105, .385), (.09, .380), (0, .378)], (0, 0, 0), "bottle", 36)
b.lathe([(.130, .300), (0, .300)], (0, 0, 0), "bottle", 36, caps=False)
r.spot("sender", (-1.42, .72, -.54), porch=True, tags=["Water", "Cold"], radius=.06)
c = r.part("porch_chair", (1.40, 0, -.46), porch=True)
stacker(c, (0, 0, 0), 176, n=2)
r.spot("seat", (1.40, .47, -.46), (0, 180, 0), name="porch_chair", porch=True)
r.spot("bunny", (6.3, .02, 6.0), (0, -120, 0))
r.spot("bunny", (-6.2, .02, 13.2), (0, 60, 0))

# -- and a room with a hole in it ---------------------------------------------------------------------------------------
# Somebody put the chairs in a ring, and turned the lights off to see it better. It leaks a little: that is beach sand.
r.mat("plaster_dome", "#d9cfb4", tex="skim", tile=1.6, gloss=.08, relief=.5)
r.mat("blown_sand", "#fff0d2", tex="../../BigWalk/Textures/sand_big", tile=3.2, gloss=.06, relief=.55)  # the same sand as over there
OVER, BALL = 1.5, 1.05
towards_ = math.atan2((past(2.9, 0) - DM).y, (past(2.9, 0) - DM).x)
r.spot("wormhole", (DM.x, OVER, DM.y), (0, math.degrees(math.atan2(*(past(0, 0) - past(0, 1)))), 0), way="beach", radius=BALL, over=OVER, sound="cloth_2")
r.light((DM.x, OVER + .25, DM.y), "#e6eff5", 3.0, 8, bulb=.95)
r.light((DM.x, OVER - .55, DM.y), "#f6dfb8", .8, 5, bulb=.6)
dome = r.part("dome")
flat = [(DR + .12, HT - .02), (DR - .50, HT - .02), (DR - .53, HT - .005), (DR - .53, HT + .05), (DR - .56, HT + .065)]
dome.lathe([*flat, *((( DR - .56) * math.cos(a), HT + .065 + .55 * math.sin(a)) for a in (math.pi / 2 * k / 9 for k in range(1, 10)))][::-1], (DM.x, 0, DM.y), "plaster_dome", 56, caps=False)


def reach(a):
    """How far the sand has got, that way."""
    return 1.50 + .42 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, 2))) + .22 * noise.noise(Vector((math.cos(a) * 3.4, math.sin(a) * 3.4, 7))) + .07 * noise.noise(Vector((math.cos(a) * 11, math.sin(a) * 11, 3)))


def drifted(x, z):
    """How deep the sand is that has come through."""
    q = Vector((x - DM.x, z - DM.y))
    k = max(0, 1 - (q.length / reach(math.atan2(q.y, q.x))) ** 2)
    return .085 * k ** 1.5 * (1 + .35 * noise.noise(Vector((x * 1.7, z * 1.7, 4)))) + .006 * k * noise.noise(Vector((x * 7, z * 7, 1)))


sand = r.part("drift", solid=True, touch=dict(sounds=["sand_0", "sand_1"], volume=.2, tags=["Foot"], size=[2.6, .16, 2.6], at_local=[DM.x, .05, DM.y]))
# It ends in the pile of the carpet, not on top of it.
sand.sheet(lambda u, v: (lambda a, k: (DM.x + math.cos(a) * k, .0035 * min(1, (1 - v) * 12) - .003 * (v == 1) + drifted(DM.x + math.cos(a) * k, DM.y + math.sin(a) * k), DM.y + math.sin(a) * k))(-u * 2 * math.pi, reach(-u * 2 * math.pi) * v ** .8), 88, 14, "blown_sand",
           colour=lambda q: tone(.84 + .05 * drift((q.x, 0, q.z), .4) - .10 * max(0, 1 - drifted(q.x, q.z) / .012), .08 + .2 * max(0, 1 - drifted(q.x, q.z) / .012)))
# And where shoes have taken it.
strewn = r.part("strewn_sand", lm=0)
for k in range(26):
    a, d_ = fate.uniform(0, 2 * math.pi), fate.uniform(1.75, 3.6)
    if d_ > 2.4 and abs((a - towards_ + math.pi) % (2 * math.pi) - math.pi) > 1.1:
        continue
    at_, big = (DM.x + math.cos(a) * d_, DM.y + math.sin(a) * d_), fate.uniform(.03, .10)
    rim = [big * (1 + .35 * math.sin(3 * t + k) + .2 * math.sin(5 * t + 2 * k)) for t in (2 * math.pi * j / 14 for j in range(14))]
    strewn.sheet(lambda u, v, at_=at_, rim=rim: (lambda j: (at_[0] + math.cos(-u * 2 * math.pi) * rim[j] * v, .0035 * (1 - v) - .0008 * v, at_[1] + math.sin(-u * 2 * math.pi) * rim[j] * v))(round(u * 14) % 14), 14, 2, "blown_sand", colour=lambda q: tone(.95, .12))
ring = r.part("ring_of_chairs", solid=True, touch=dict(sounds=["cloth_0", "creak_0"], volume=.25, size=[6, .5, 6], at_local=[DM.x, .5, DM.y]))
CHAIRS = []
for k in range(9):
    a = towards_ + 2 * math.pi * (k + 1) / 10 + (0, .03, -.02, .05, 0, -.04, .02, 0, -.03)[k]
    if k == 5:
        continue        # that one went through: see the beach
    out = 2.92 + (0, .05, -.04, .10, .02, 0, -.06, .04, 0)[k]
    x, z = DM.x + math.cos(a) * out, DM.y + math.sin(a) * out
    yaw = math.degrees(math.atan2(DM.x - x, DM.y - z)) + (0, 4, -3, 9, 0, 0, 5, -14, 2)[k]
    stacker(ring, (x, 0, z), yaw)
    CHAIRS.append((x, z, yaw))
    r.spot("seat", (x, .47, z), (0, yaw, 0), name="by the hole")
# Whoever sits here has been through. The towel is dry by now.
x, z, yaw = CHAIRS[2]
cm = place((x, 0, z), (0, yaw, 0))
tw = r.part("beach_towel", lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35))


def hung_over(u, v):
    """Over the back of the chair: a longer end behind than in front."""
    s, wide = v * 1.02 - .46, (u - .5) * .44
    fold = .010 * math.sin(u * 15 + 2 * s) * min(1, abs(s) * 4)
    if abs(s) < .035:
        y, d = .885 + .012 * math.cos(s / .035 * math.pi / 2), -.262 - s * .6
    else:
        y, d = .885 - (abs(s) - .035), -.262 + (-.021 if s > 0 else .021) + (-.10 if s > 0 else .13) * (abs(s) - .035) * .6 + fold
    return tuple(cm @ Vector((wide * (1 - .03 * math.sin(u * 9 + s * 6)), y, d)))


tw.sheet(hung_over, 12, 30, "stock", thick=.006, colour=lambda q: rgb("#efe6cf") if int(((cm.inverted() @ q).x + 1) / .055) % 2 else rgb("#2f6f8f"))
# Thongs, kicked off, and still sandy.
th = r.part("thongs", lm=0, touch=dict(sounds=["rubber_0"], volume=.3))
for s, dx, dz, turn in ((-1, .30, .42, 12), (1, .47, .36, -31)):
    m = cm @ place((dx, 0, dz), (0, turn, 0))
    sole = [(.036 * s * .4 + math.cos(a) * (.040 + .010 * math.sin(a)), math.sin(a) * .128) for a in (2 * math.pi * k / 24 for k in range(24))]
    th.prism(sole, .016, tuple(m.translation + Vector((0, .002, 0))), "deco_blue_gloss", (0, yaw + turn, 0), .004)
    toe = Vector((.014 * s, .017, .078))
    for e in (-1, 1):
        th.curve([tuple(m @ q) for q in (toe, toe + Vector((e * .018, .028, -.030)), Vector((e * .040 + .012 * s, .034, -.004)), Vector((e * .045 + .012 * s, .008, -.045)))], .0042, "rubber_pink", seg=6, steps=4)
# And a hat, to borrow.
x, z, yaw = CHAIRS[5]
hat = r.part("sun_hat", (x, .470, z), (0, yaw + 20, 0), loose=True, turned=True, grab=dict(name="Sun hat", mass=.12, home_after=180, sounds=["wicker_0", "wicker_1"], radius=.18))
r.mat("straw", "#e4c68a", tex="cloth", tile=.12, gloss=.1, relief=1.0, twosided=True)
hat.lathe([(.205, .004), (.200, -.003), (.150, .004), (.098, .014), (.092, .022), (.088, .070), (.076, .100), (.045, .113), (0, .116)], (0, .004, 0), "straw", 40, caps=False)
hat.lathe([(.0935, .022), (.0925, .046), (.0905, .046)], (0, .004, 0), "carbon", 40, caps=False)

# -- a mirror by the bed ----------------------------------------------------------------------------------------------
# Long enough to see all of yourself, across from an opening. There is nobody else here. See Lurker.cs.
x, z, yaw = wall_at(west, (-7.5, 13.65))
mw, mh, my = .95, 1.95, 1.17
FRAME = [(-.055, 0), (-.055, .024), (-.0515, .031), (-.044, .035), (-.036, .036), (-.029, .034), (-.024, .029), (-.018, .0255), (-.008, .025), (-.001, .0275), (.003, .0265), (.004, .022), (.004, .016)]
fr = r.part("tall_mirror_frame", (x, my, z), (0, yaw, 0), lm=0)
bar(fr, (mw + .02, mh + .02, .016), (0, 0, .008), "screen_dark", bevel=0)
# Four lengths of one moulding, mitred: a lip over the glass, a hollow, a round, and a flat back against the wall.
sweep(fr, [(mw / 2, -mh / 2), (mw / 2, mh / 2), (-mw / 2, mh / 2), (-mw / 2, -mh / 2)], FRAME, "veneer", closed=True, wall=True, soft_to=50)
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
MX, MZ, MT = .450, .940, DECK - .009 + .150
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
    drop *= 1 - .24 * min(1, 2 * (way.x * way.y) ** 2)      # the corners are cut round
    return Vector((cx + way.x * (R - fold + out), LIE + fall - drop, cz + way.y * (R - fold + out)))


# The quilt: patches of whatever there was, sewn through at every seam, so that each stands up a little.
PATCH, FINE, NX, NZ = .168, 4, 8, 9
HEAD_ = MZ + .205 - NZ * PATCH
puffed = lambda t: abs(math.sin(math.pi * t)) ** .6
# It lies flatter where the sheet is turned down over it.
sew = lambda i, j: (.006 + .021 * (.5 if j < 6 else 1) * puffed(i / FINE) * puffed(j / FINE), (i / FINE - NX / 2) * PATCH, HEAD_ + j / FINE * PATCH)
rows, cols = NZ * FINE, NX * FINE
top_ = [[drape(a, b, up) for up, a, b in (sew(i, j) for j in range(rows + 1))] for i in range(cols + 1)]
under_ = [[drape(a, b, .001) for up, a, b in (sew(i, j) for j in range(rows + 1))] for i in range(cols + 1)]
HUES = ("#a9bcb2", "#e8b659", "#f6eed8", "#8a9270", "#d08d5c")
needle = random.Random(9)
bolt = [[tone(needle.uniform(.90, 1), needle.uniform(0, .16)) for _ in range(NZ)] for _ in range(NX)]     # no two from the same shirt


def patch(i, j, a, b):
    """The colour of the cloth at a corner of a face of it: its own, and dimmer where it goes down into a seam."""
    down = tone(.70 + .30 * (puffed(a / FINE) * puffed(b / FINE)) ** .5, .12)
    return tuple(x * y * z for x, y, z in zip(rgb(HUES[(i // FINE * 2 + j // FINE) % 5]), bolt[i // FINE][j // FINE], down))


skin(bd, [([top_[a][b] for a, b in four], None, [patch(i, j, a, b) for a, b in four])
          for i in range(cols) for j in range(rows) for four in [((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]], "soft", smooth=True, soft_to=62)
# Its wrong side, as far in as anybody can see up under it.
back_ = [([under_[a][b] for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], None) for i in range(cols) for j in range(rows)
         if not (6 < i < cols - 7 and 3 < j < rows - 7)]
skin(bd, back_, "soft", colour="#cfc4a4", smooth=True)
hem = [(i, 0) for i in range(cols)] + [(cols, j) for j in range(rows)] + [(i, rows) for i in range(cols, 0, -1)] + [(0, j) for j in range(rows, 0, -1)]
hoop(bd, [(top_[i][j] + under_[i][j]) / 2 for i, j in hem], .0062, "mustard", 5)


def turned(u, v):
    """The sheet, folded back over the top of the quilt."""
    b = HEAD_ - .055 + .265 * v
    rise = min(1, v / .22)
    return drape((u - .5) * (NX * PATCH - .05), b, .006 + .022 * rise * rise * (3 - 2 * rise) + .0015 * math.sin(u * 40 + v * 5) + .009 * rise * max(0, noise.noise(Vector((u * 6, v * 2.4, 8.1)))))


leaf(bd, turned, 26, 8, "linen", .004)
# Two pillows, one up on the other.
pillow(bd, (.70, .44), (-.015, LIE + .052, -.690), (-88, 2, 0), "linen", thick=.36, n=14, pipe=.0025, slept=.8, lie=lambda q: (q[0], q[1], q[2] - .16 * q[0] ** 2 * (1 + q[1])))
# This one is bent over the other, and its corners hang.
pillow(bd, (.66, .42), (.030, LIE + .160, -.800), (-52, -4, 2), "linen", thick=.36, n=14, pipe=.0025, slump=.3, slept=1, colour="#f3ecd8", lie=lambda q: (q[0], q[1] - .30 * q[0] ** 2 * (q[1] > 0) * q[1] * 4, q[2] - .9 * max(0, q[1] - .02) ** 2 - .9 * max(0, -q[1] - .05) ** 2 - .10 * q[0] ** 2))
r.spot("seat", tuple(bed_at @ Vector((0, LIE + .01, .05))), (0, yaw, 0), name="bed", lie=True, text="Lie down")


# -- and what forty years have done to the place ----------------------------------------------------------------------
fit = r.part("fittings", solid=False, lm=0)
L_ = lambda line, s, out=0: (lambda q: (q[0], q[2]))(through(line, s, out))
front = (office[16], office[0])
# Sockets, every so often, where nobody thought to put a desk. One is on its side and one is where no plug would reach.
for line, s, y, spin in ((ellb, 2.9, .30, 0), (ella2[::-1], 1.7, .30, 0), (east, 1.5, .30, 0), (hatch_run, 3.55, .30, 0), (pool_west, 1.1, .30, 0), (pool_west, 7.2, .30, 0),
                         (north, 9.3, .30, 0), ((plan[4], plan[5]), .9, .30, 0), ((five[2], five[3]), .6, 2.62, 0), ((one[0], one[1]), .9, .30, 90), ((plan[0], plan[1]), 2.0, .30, 0)):
    x, _, z = through(line, s, .0002)
    yaw = wall_at(line, (x, z))[2]
    m = place((x, y, z), (0, yaw, 0)) @ place((0, 0, 0), (0, 0, spin))
    bar(fit, (.075, .115, .006), tuple(m @ Vector((0, 0, .003))), "key", (0, yaw, spin), .0025)
    for e in (-1, 1):
        bar(fit, (.034, .029, .004), tuple(m @ Vector((0, e * .021, .0075))), "putty", (0, yaw, spin), .002)
        for k in (-1, 1):
            bar(fit, (.003, .010, .002), tuple(m @ Vector((k * .0065, e * .021 + .003, .0110))), "carbon", (0, yaw, spin), 0)
# Switches for lights that have never been off, one of them the other way up from the rest.
x, _, z = through(front, 1.35 - front[0][0], .0002)
yaw = wall_at(front, (x, z))[2]
m = place((x, 1.22, z), (0, yaw, 0))
bar(fit, (.256, .115, .006), tuple(m @ Vector((0, 0, .003))), "key", (0, yaw, 0), .0025)
for k in range(5):
    lean_ = -24 if k == 3 else 24
    bar(fit, (.012, .026, .003), tuple(m @ Vector((.092 - .046 * k, 0, .0070))), "putty", (0, yaw, 0), .001)
    bar(fit, (.009, .010, .018), tuple(m @ Vector((.092 - .046 * k, .004 if lean_ < 0 else -.004, .013))), "key", (lean_, yaw, 0), .001)
    for e in (-1, 1):
        fit.cyl(.0024, .001, tuple(m @ Vector((.092 - .046 * k, e * .042, .0058))), "steel", seg=8, rot=(90, yaw, 0))
# A thermostat, which is not connected to anything.
x, _, z = through(ellb, .42, .0002)
yaw = wall_at(ellb, (x, z))[2]
m = place((x, 1.5, z), (0, yaw, 0))
bar(fit, (.080, .118, .032), tuple(m @ Vector((0, 0, .016))), "key", (0, yaw, 0), .006, 2)
bar(fit, (.050, .020, .002), tuple(m @ Vector((0, .028, .0325))), "carbon", (0, yaw, 0), 0)
bar(fit, (.0016, .016, .0015), tuple(m @ Vector((-.009, .028, .0342))), "signal_red", (0, yaw, 0), 0)
fit.lathe([(.017, 0), (.0165, .006), (.014, .008), (0, .008)], tuple(m @ Vector((0, -.018, .031))), "putty", 20, (90, yaw, 0))
# A nail for each picture that is not there.
for line, s0, s1, y0, y1, kind in MARKS:
    if kind == "ghost":
        a, b = (Vector(through(line, (s0 + s1) / 2, d, y1 - .035 + e)) for d, e in ((-.004, 0), (.016, .005)))
        fit.tube([a, b], .0013, "steel", seg=6)
a, b = (Vector((q[0], 0, q[1])) for q in (posts[0][3], posts[0][0]))
for s, y in ((.25, 1.42), (.75, 1.42), (.25, 1.78), (.75, 1.78)):
    c, way = a.lerp(b, s) + Vector((0, y, 0)), Vector((0, 1, 0)).cross(b - a).normalized()
    fit.tube([c - way * .002, c + way * .003], .0035, "steel", seg=8)
# Angles on the corners of the posts, as high as a trolley. They stay out of the bake: the wall under them came out black
# in it, and that ran across the whole of a post as high as they go.
guards = r.part("post_guards", loose=True)
for q in posts:
    for i in range(4):
        c, a, b = Vector(q[i]), (Vector(q[i - 1]) - Vector(q[i])).normalized(), (Vector(q[(i + 1) % 4]) - Vector(q[i])).normalized()
        o, w = -(a + b) * .0028, .030
        guards.prism([tuple(v) for v in (c + a * w, c + a * w - b * .0028, c + o, c + b * w - a * .0028, c + b * w, c)], 1.22, (0, .104, 0), "vinyl", colour=scuffed)

# Paper that has let go: a strip that has come down from the top, and a seam that has opened. (kind, foot of it, along, u...)
flap = r.part("loose_paper", lm=0)
for kind, foot, run, u0, u1, y0, y1, corner in bared:
    way = run.normalized()
    out = Vector((0, 1, 0)).cross(way)
    foot = Vector((foot.x, 0, foot.z))
    here = Vector((*(LEAK if kind == "bare" else (1.5, 17.5)), 0)).xzy
    if (here - foot).dot(out) < 0:
        out = -out
    wide, tall = (u1 - u0) * run.length, y1 - y0
    grid_ = []
    if kind == "bare":
        nu, nv = 10, 30
        for i in range(nu + 1):
            a, line, y, d, turn_ = i / nu, [], y0, .0005, 0       # where it still holds it lies on the wall
            long = tall * (1 + .07 * noise.noise(Vector((a * 5.3, 2.2, 0))) - .05 * (i % 2))     # and torn off, not cut
            for j in range(nv + 1):
                line.append((foot + way * (a * wide) + out * d + Vector((0, y, 0)), (u0 + a * (u1 - u0), y0 + long * j / nv)))
                t = j / nv
                # Over it goes, sooner at one side than the other, hangs, and at the end is still rolled as it came.
                turn_ = math.radians(168) * min(1, max(0, (t - .08 - .12 * a) / .34)) ** 1.1 + .16 * math.sin(a * 6 + t * 5) * t
                turn_ -= math.radians(150) * max(0, (t - .70 + .10 * a) / .30) ** 1.6
                y += math.cos(turn_) * long / nv
                d += math.sin(turn_) * long / nv + (.0037 if j == 0 else 0)
            grid_.append(line)
    else:
        nu, nv = 7, 16
        for i in range(nu + 1):
            line = []
            for j in range(nv + 1):
                t, back = j / nv, 1 - i / nu
                bow = 1.45 * math.sin(math.pi * t) ** 1.4 * (1 + .2 * math.sin(t * 9))
                # Rolled away from the seam: round, more the nearer the seam.
                s = back * wide
                q_ = max(1e-3, bow * back)
                line.append((foot + way * (wide - s * math.sin(q_) / q_) + out * ((.0042 if i < nu else .0005) + s * (1 - math.cos(q_)) / q_) + Vector((0, y0 + tall * t, 0)), (u0 + (1 - back) * (u1 - u0), y0 + tall * t)))
            grid_.append(line)
    fronts, backs = [], []
    # The back of it is 2 mm behind the front.
    lean_on = lambda i, j: (grid_[min(i + 1, len(grid_) - 1)][j][0] - grid_[max(i - 1, 0)][j][0]).cross(grid_[i][min(j + 1, len(line) - 1)][0] - grid_[i][max(j - 1, 0)][0]).normalized()
    flip = way.cross(Vector((0, 1, 0))).dot(out) < 0
    light, warm, slip, turned = lot(corner, (u0 + u1) / 2)

    def dyed(i, j):
        """Where it still holds it is of one piece with the wall."""
        q, (a, _) = grid_[i][j]
        off = min(1, j / 7) if kind == "bare" else min(1, (nu - i) / 3)
        t, w = aged(q, a, light, warm)
        return tone(t + (.93 - t) * off, w + (.2 - w) * off)
    for i in range(len(grid_) - 1):
        for j in range(len(grid_[0]) - 1):
            four = [grid_[i][j], grid_[i + 1][j], grid_[i + 1][j + 1], grid_[i][j + 1]]
            four = four[::-1] if flip else four
            n = (four[1][0] - four[0][0]).cross(four[3][0] - four[0][0]).normalized()
            dyes = [dyed(i, j), dyed(i + 1, j), dyed(i + 1, j + 1), dyed(i, j + 1)]
            fronts.append(([tuple(q) for q, _ in four], [(a + turned, b + slip) for _, (a, b) in four], dyes[::-1] if flip else dyes))
            behind_ = [grid_[a][c][0] - lean_on(a, c) * (-.002 if flip else .002) for a, c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            backs.append(([tuple(q) for q in (behind_ if flip else behind_[::-1])], None))
    skin(flap, fronts, "paper", smooth=True)
    skin(flap, backs, "stock", smooth=True, colour=lambda q: tone(.80 + .08 * drift(q, .07), .8))

# A tile that was put back in a hurry.
shaft(*ASKEW, .6, .6)
bar(lid, (.594, .015, .594), (ASKEW[0] + .055, HT + .021, ASKEW[1] - .035), "office_ceiling", (1.2, 8, -1.0), .002)
# And one of the carpet's, whose corner has come up.
cx, cz = CX0 + RAISED[0] * SQUARE, CZ0 + RAISED[1] * SQUARE


def curling(u, v):
    k = max(0, u + v - 1.15) / .85
    return (cx + .003 + u * (SQUARE - .006) - .10 * k ** 2 * .35, .0045 + .058 * k ** 1.8, cz + .003 + v * (SQUARE - .006) - .10 * k ** 2 * .35)


up_ = r.part("carpet_corner", lm=0)
n = 10
for some, colour in ((lambda i, j: curling(i / n, j / n), None), (lambda i, j: tuple(Vector(curling(i / n, j / n)) - Vector((0, .0035, 0))), "#4a4338")):
    faces = []
    for i in range(n):
        for j in range(n):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            if colour:
                faces.append(([some(*c) for c in q[::-1]], None))
            else:
                faces.append(([some(*c) for c in q], [(c[0] / n * SQUARE, c[1] / n * SQUARE) for c in q], [tone(.90, .1)] * 4))
    skin(up_, faces, "stock" if colour else "office_carpet", smooth=True, **(dict(colour=colour) if colour else {}))
rim_ = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]
skin(up_, [([tuple(Vector(curling(a / n, b / n)) - Vector((0, d, 0))) for (a, b), d in ((q0, 0), (q1, 0), (q1, .0035), (q0, .0035))], None) for q0, q1 in zip(rim_, rim_[1:] + rim_[:1])],
     "stock", colour="#8a7c5e")

# Coffee, and by the machine something that is not. They have dried in, so they are only a darker carpet.
spilt = r.part("spills", lm=0)
for x, z, size, seed, dark in ((.55, 17.55, .21, 1, .79), (.98, 17.35, .07, 2, .82), (.30, 17.25, .045, 3, .83), (-6.0, 6.85, .15, 4, .80), (1.75, 9.35, .11, 5, .82)):
    M = 44
    edge_ = [(1 + .55 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, seed * 5.3))) + .22 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, seed * 3.1)))) * size
             for a in (i / M * 2 * math.pi for i in range(M))]
    ring_ = lambda k: [(x + math.cos(i / M * 2 * math.pi) * e * k, .0024, z + math.sin(i / M * 2 * math.pi) * e * k) for i, e in enumerate(edge_)]
    faces = []
    base = (x - CX0) // SQUARE * SQUARE, (z - CZ0) // SQUARE * SQUARE
    spot_ = lambda q: (q[0] - CX0 - base[0], q[2] - CZ0 - base[1])
    for (k0, t0), (k1, t1) in zip(((0, dark + .08), (.80, dark + .05), (.93, dark - .05)), ((.80, dark + .05), (.93, dark - .05), (1, dark + .09))):
        a_, b_ = ring_(k0), ring_(k1)
        for i in range(M):
            quad = [a_[i], a_[(i + 1) % M], b_[(i + 1) % M], b_[i]]
            faces.append((quad, [spot_(q) for q in quad], [tone(t0, .8)] * 2 + [tone(t1, .8)] * 2))
    skin(spilt, faces, "office_carpet")

# How deep it is. They do not agree.
for text_, x, z, yaw in (("3 FT", 5.625, BZ0 - .240, 180), ("3 FT", BX0 - .240, 15.9, -90), ("13 FT", 6.25, BZ1 + .240, 0)):
    m = place((x, 0, z), (0, yaw, 0))
    bar(deck, (.148 if len(text_) < 5 else .298, .006, .148), (x, .0015, z), "white", (0, yaw, 0), .0015)
    deck.text(text_, .064 if len(text_) < 5 else .085, (x, .0068, z), "ink", (-90, yaw, 0), depth=.0008)
# Where the deck drains to, and three of the tiles that came off the wall.
for x, z in ((3.72, 12.6), (7.42, 17.1)):
    deck.lathe([(.075, 0), (.073, .004), (.064, .005), (0, .005)], (x, 0, z), "steel", 28)
    for k in range(-2, 3):
        bar(deck, (.009, .002, .10 - .012 * k * k), (x + .021 * k, .0058, z), "void", bevel=0)
for x, z, yaw, lean_ in ((7.62, 12.10, 14, 0), (7.52, 12.42, 57, 0), (7.735, 12.62, 92, -62)):
    bar(deck, (.146, .008, .146), (x, .0045 if not lean_ else .069, z), "glaze", (0, yaw, lean_), .0015, colour="#bccbc4")
r.save()
