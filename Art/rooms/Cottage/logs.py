"""Logs, and what else a cottage is built of: walls of them with proper corners, stones laid in mortar, firs under snow."""
import itertools
import math

import bmesh
import bpy  # makes mathutils importable where bpy is a module
from kit import mix, place
from mathutils import Matrix, Vector, noise

UP = Vector((0, 1, 0))
END = "#cdbfa9"
smooth = lambda f: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, f)))
lerp = lambda a, b, f: a + (b - a) * f


def into(p, m, make):
    """Runs make(p), then moves whatever it added by m, so that a thing can be made at the origin and put down anywhere."""
    n = len(p.bm.verts)
    make(p)
    for v in itertools.islice(p.bm.verts, n, None):
        v.co = m @ v.co


BANDS, BAND = 8, .325                    # logs_big.jpg has so many logs in it, one above the other, each so many metres round
LONG = 2.6                              # and this much of the length of each


def timber(p, a, b, r, mat, colour="#ffffff", lo=-180, hi=180, seg=8, nu=3, r1=None, side=None, cut=None, caps=(False, False), end="c_end", rough=.035, at=0, tile=1.5, seed=0, band=None, shade=0):
    """A log from a to b, or as much of its round as shows: from lo to hi degrees, where 0 is towards side and 90 is up. cut(x, z)
    is a height it stops at, as under a roof. at: how far along a longer log this piece begins, so that two pieces of one match.
    band: which of the logs in logs_big.jpg it is; if all of its round shows, that is laid on forwards and back again, so give it an
    even number of sides. shade: how much darker it gets towards lo and hi, where it goes in between its neighbours."""
    a, b = Vector(a), Vector(b)
    d = b - a
    long = d.length
    d.normalize()
    side = Vector(side) if side else (UP.cross(d) if abs(d.y) < .95 else Vector((1, 0, 0)))
    side = (side - d * side.dot(d)).normalized()
    up = d.cross(side)
    if up.y < 0 or abs(d.y) > .95 and up.z < 0:
        up = -up
    full = hi - lo > 359
    if band is not None:
        turns = 1 if not full else max(1, round(2 * math.pi * r / BAND / 2)) * 2
        flip = -1 if (seed * 7) % 3 == 0 else 1

        def lay(along, w):
            f = (math.degrees(w) - lo) / (hi - lo) * turns
            f = f if not full else 1 - abs(f % 2 - 1)
            return flip * along / LONG + seed * .377, (band % BANDS + .03 + .94 * f) / BANDS
    if shade:
        plain, half = colour, (hi - lo) / 2

        def colour(c):
            q = c - a
            w = math.degrees(math.atan2(q.dot(up), q.dot(side)))
            return mix(plain(c) if callable(plain) else plain, "#0c0805", shade * smooth((abs(w - (lo + hi) / 2) / half - .55) / .45))
    r1 = r if r1 is None else r1
    ways = [math.radians(lo + (hi - lo) * k / seg) for k in range(seg + (0 if full else 1))]

    def point(t, w):
        f = t / long
        s = (t + at) * .9 + seed * 7.3
        rr = lerp(r, r1, f) * (1 + rough * noise.noise(Vector((s, math.cos(w) * 1.1, math.sin(w) * 1.1 + seed))))
        drift = Vector((noise.noise(Vector((s * .5, seed, 0))), noise.noise(Vector((s * .5, seed, 5))), 0)) * rough * .28
        return a + d * t + side * (math.cos(w) * rr + drift.x) + up * (math.sin(w) * rr + drift.y)
    ends = []
    for w in ways:
        t0, t1 = 0, long
        if cut:
            over = lambda t: (lambda q: cut(q.x, q.z) - q.y)(point(t, w))
            steps = [long * i / 40 for i in range(41)]
            best = max(steps, key=over)
            if over(best) <= 0:
                ends.append((best, best))
                continue

            def edge(out, into_):
                for _ in range(24):
                    m = (out + into_) / 2
                    out, into_ = (out, m) if over(m) > 0 else (m, into_)
                return into_
            t0, t1 = (0 if over(0) > 0 else edge(0, best)), (long if over(long) > 0 else edge(long, best))
        ends.append((t0, t1))
    if max(t1 - t0 for t0, t1 in ends) < .02:
        return
    b_ = bmesh.new()
    uv = b_.loops.layers.uv.new("UVMap")
    rings = [[b_.verts.new(point(lerp(*ends[k], i / nu), w)) for k, w in enumerate(ways)] for i in range(nu + 1)]
    n = len(ways)
    middle = lambda t: a + d * t
    for i in range(nu):
        for k in range(n if full else n - 1):
            j = (k + 1) % n
            q = [(i, k), (i, j), (i + 1, j), (i + 1, k)]
            vs = [rings[x][y] for x, y in q]
            if len({tuple(round(c, 5) for c in v.co) for v in vs}) < 3:
                continue
            face = b_.faces.new(vs)
            face.normal_update()
            if face.calc_area() < 3e-5:     # what a roof leaves of a corner
                b_.faces.remove(face)
                continue
            turned = face.normal.dot(side * math.cos(ways[k] + .01) + up * math.sin(ways[k] + .01)) < 0
            for l in face.loops:
                x, y = next(c for c, v in zip(q, vs) if v is l.vert)
                around = ways[k] + (ways[1] - ways[0]) if y == j else ways[k]
                along = (l.vert.co - a).dot(d) + at
                l[uv].uv = lay(along, around) if band is not None else (along / tile + seed * .37, around * r / tile + seed * .618)
            if turned:
                face.normal_flip()
    p._take(b_, mat, Matrix(), uv="keep", colour=colour, soft_to=75)
    for which, i, way in ((0, 0, -1), (1, nu, 1)):
        if caps[which] and full:
            t = [e[which] for e in ends]
            c = middle(sum(t) / len(t))
            b_ = bmesh.new()
            uv = b_.loops.layers.uv.new("UVMap")
            ring = [b_.verts.new(point(ends[k][which], w)) for k, w in enumerate(ways)]
            face = b_.faces.new(ring)
            face.normal_update()
            for l, w in zip(list(face.loops), ways):
                l[uv].uv = (.5 + math.cos(w + seed) * .455, .5 + math.sin(w + seed) * .455)
            if face.normal.dot(d * way) < 0:
                face.normal_flip()
            p._take(b_, end, Matrix(), uv="keep", colour=caps[which] if isinstance(caps[which], str) else "#ffffff")


def hewn(p, a, b, w, h, mat, colour="#ffffff", n=8, rough=.012, seed=0, chamfer=.18, up=UP, tile=1.4):
    """A beam squared with an adze: from a to b, w wide and h tall, its corners off and no face of it quite flat."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    long = (b - a).length
    side = Vector(up).cross(d).normalized()
    top = d.cross(side)
    c = min(w, h) * chamfer
    prof = [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]
    rings = []
    for i in range(n + 1):
        ring = []
        for k, (x, y) in enumerate(prof):
            q = Vector((i * 1.7 + seed * 3.1, k * .9, seed))
            ring.append(a + d * long * i / n + side * (x + rough * noise.noise(q)) + top * (y + rough * noise.noise(q + Vector((0, 0, 9)))))
        rings.append(ring)
    grain = p.room.grain(mat)
    run = lambda q: ((q - a).dot(d), (q - a).dot(side) + (q - a).dot(top) * 1.0)
    p.loft(rings, mat, soft=False, colour=colour, uv_all=lambda q: run(q)[::-1] if grain == "v" or mat == "c_grey" else run(q))


# -- walls ----------------------------------------------------------------------------------------------
class Walls:
    """Log walls round a plan. A course lies half a log higher on every second wall, and each log runs on past the corner over
    the one below it: a saddle notch. What lies between two logs is chinking, on a slab that goes through the middle of the wall."""
    COURSE, R, BACK = .285, .15, -.03

    def __init__(self, plan, h, holes):
        self.plan, self.h, self.holes = plan, h, holes

    def edge(self, i):
        a, b = self.plan[i], self.plan[(i + 1) % len(self.plan)]
        return a, b, math.dist(a, b)

    def m(self, i):
        """Along the wall, up, and into the room."""
        a, b, _ = self.edge(i)
        return place((a[0], 0, a[1]), (0, math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0])), 0))

    def yaw(self, i):
        a, b, _ = self.edge(i)
        return math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))

    def wide(self, k):
        """Whether the corner is nearly no corner, so that a log run on past it would come out in the room."""
        n = len(self.plan)
        a, b, c = (Vector(self.plan[(k + j) % n]) for j in (-1, 0, 1))
        return (b - a).normalized().dot((c - b).normalized()) > .8

    def courses(self, i):
        y = .10 + (self.COURSE / 2 if i % 2 else 0) - self.COURSE
        while y < 6:
            if y + self.R > .02:
                yield y
            y += self.COURSE

    def free(self, i, y, s0, s1):
        """The stretches of a course from s0 to s1 that no window or door takes."""
        left = [(s0, s1)]
        for h0, h1, lo, hi in self.holes.get(i, []):
            if lo < y < hi:
                left = [q for a, b in left for q in ((a, min(b, h0)), (max(a, h1), b)) if q[1] - q[0] > .01]
        return left

    def build(self, inner, outer, rng, mat, in_tint, out_tint, seen=(), near=(), ends=(), over=.44, skip=()):
        """seen: walls that have an outside; near: those of them that people come close to. ends: (wall, 0 or 1) whose ends show."""
        for i in range(len(self.plan)):
            m = self.m(i)
            _, _, long = self.edge(i)
            way = (m.to_3x3() @ Vector((0, 0, 1)))
            roof = lambda x, z: self.h(x, z) + .012
            last = None
            for n, y in enumerate(self.courses(i)):
                seed = i * 31 + n
                # A tree is thicker at one end, and they are laid with their butts at one corner and the other by turns.
                r = self.R * rng.uniform(.985, 1.025)
                thin, r1 = (.965, 1.02)[n % 2], lambda s: r * lerp(thin, 1.985 - thin, s / long)
                tint, grey = in_tint(rng), out_tint(rng)
                band = rng.choice([k for k in range(BANDS) if k != last])
                last = band
                line = lambda s: m @ Vector((s, y, self.BACK))
                for s0, s1 in self.free(i, y, *(q * (0 if self.wide(c) or e in ends else 1) + w for q, c, w, e in ((-.10, i, 0, (i, 0)), (.10, i + 1, long, (i, 1))))):
                    for q0, q1 in self.but(i, s0, s1, skip, y):
                        timber(inner, line(q0), line(q1), r1(q0), mat, tint, -60, 60, 7, max(1, round((q1 - q0) / 1.0)), r1=r1(q1), side=way, cut=roof, at=q0 + 20, seed=seed, band=band, shade=.62)
                if i in seen:
                    for s0, s1 in self.free(i, y, 0, long):
                        timber(outer, line(s0), line(s1), r1(s0), mat, grey, -60, 60, 7 if i in near else 4, max(1, round((s1 - s0) / (1.2 if i in near else 2.4))), r1=r1(s1), side=-way, cut=roof, at=s0 + 20, seed=seed, band=band, shade=.62)
                for corner, s0, s1, cap in (((i, 0), -over * rng.uniform(.9, 1.1), 0, (END, False)), ((i, 1), long, long + over * rng.uniform(.9, 1.1), (False, END))):
                    if corner in ends and not self.wide(i + corner[1]):
                        timber(outer, line(s0), line(s1), r1(s0), mat, grey, -180, 180, 14, 1, r1=r1(s1), side=-way, cut=roof, at=s0 + 20, seed=seed, caps=cap, band=band)

    def stopped(self, p, mat, rng, walls, out=False, skip=(), colour="#b9ae9e", deep=.100, white=None):
        """What is pressed into the gaps, a strip in each, on the side that you see: in the room, or outside. Its edges are in the logs.
        white: a part and a material for what snow has lodged there."""
        way = -1 if out else 1
        for i in walls:
            m = self.m(i)
            _, _, long = self.edge(i)
            for n, low in enumerate(self.courses(i)):
                y = low + self.COURSE / 2
                clear = lambda s: (lambda q: self.h(q.x, q.z))(m @ Vector((s, 0, self.BACK))) - y > .0
                for a, b in self.free(i, y, .02, long - .02):
                    for q0, q1 in self.but(i, a, b, skip, y):
                        steps = max(2, round((q1 - q0) / .55))
                        at = [q0 + (q1 - q0) * k / steps for k in range(steps + 1)]
                        at = [s for s in at if clear(s)]
                        if len(at) < 2:
                            continue
                        kind = rng.choice((0, 0, 1, 1, 1, 3, 3, 4) if y > .5 else (0, 3, 4, 4))
                        slide, turned = rng.uniform(0, 1), rng.choice((-1, 1))
                        bmesh_ = bmesh.new()
                        uv = bmesh_.loops.layers.uv.new("UVMap")
                        rows = []
                        for s in at:
                            row = []
                            for k, (up, sink) in enumerate(((-.043, .004), (0, 0), (.043, .006))):
                                q = Vector((s * 2.3, k * 1.7, i * 9 + n))
                                row.append(bmesh_.verts.new(m @ Vector((s, y + up, self.BACK + way * (deep - sink + .0035 * noise.noise(q))))))
                            rows.append(row)
                        for j in range(len(at) - 1):
                            for k in range(2):
                                q = [(j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1)]
                                face = bmesh_.faces.new([rows[x][z] for x, z in q])
                                for l, (x, z) in zip(face.loops, q):
                                    l[uv].uv = (turned * at[x] / 1.6 + slide, (kind + .02 + .96 * z / 2) / 6)
                                face.normal_update()
                                if face.normal.dot(m.to_3x3() @ Vector((0, 0, way))) < 0:
                                    face.normal_flip()
                        p._take(bmesh_, mat, Matrix(), uv="keep", colour=mix(colour, "#8d8272", rng.random()) if kind < 4 else "#ffffff", soft_to=80)
                if white:
                    self.lodged(white[0], white[1], rng, i, low, way)

    def lodged(self, p, mat, rng, i, low, way):
        """Snow on the shoulder of a log, where the one above keeps the wind off it: more of it lower down."""
        m = self.m(i)
        _, _, long = self.edge(i)
        s = rng.uniform(0, 1.2)
        while s < long - .3:
            run = rng.uniform(.6, 2.6)
            a, b = s, min(long, s + run)
            s = b + rng.expovariate(1 / (.3 + .9 * max(0, low)))
            if not any(lo < low + self.COURSE / 2 < hi and a < h1 + .13 and b > h0 - .13 for h0, h1, lo, hi in self.holes.get(i, [])) and low < 2.2:
                k, seed = max(8, round((b - a) / .085)), rng.uniform(0, 50)

                def at(u, v):
                    x = u * (b - a)
                    lump = .62 + .55 * noise.noise(Vector((x * 2.6, seed, 0))) + .30 * noise.noise(Vector((x * 9, seed, 3)))
                    full = max(.02, min(1, math.sin(math.pi * u) ** .55 * lump))
                    turn = math.radians(lerp(53, 51 - 30 * full, v))          # from the gap out over the shoulder
                    rad = self.R * 1.02 + .034 * full ** .7 * math.sin(math.pi * (.08 + .92 * v) ** .8) - .010 * (v > .99) - .004
                    return m @ Vector((lerp(a, b, u if way < 0 else 1 - u), low + rad * math.sin(turn), self.BACK + way * rad * math.cos(turn)))
                p.sheet(at, k, 4, mat, colour="#ffffff")

    def but(self, i, s0, s1, skip, y):
        """Leaves out what stands behind something: (wall, from, to, up to)."""
        left = [(s0, s1)]
        for w, h0, h1, top in skip:
            if w == i and y < top:
                left = [q for a, b in left for q in ((a, min(b, h0)), (max(a, h1), b)) if q[1] - q[0] > .01]
        return left

    def slab(self, p, mat, half=.09):
        """The chinking."""
        n = len(self.plan)

        def moved(out):
            """The plan, drawn in by out; and how far along each wall its corner is then."""
            points = []
            for i in range(n):
                (a, b, _), (c, d, _) = self.edge(i - 1), self.edge(i)
                n0, n1 = (Vector((-(q[1] - o[1]), q[0] - o[0])).normalized() for o, q in ((a, b), (c, d)))
                k = Vector(c) + (n0 + n1) * (out / (1 + n0.dot(n1)))
                points.append(k)
            return points
        inside = moved(self.BACK + half)
        for i in range(n):
            m = self.m(i)
            back = m.inverted()
            s0, s1 = ((back @ Vector((q.x, 0, q.y))).x for q in (inside[i], inside[(i + 1) % n]))
            cuts = sorted({s0, s1, *(v for q in self.holes.get(i, []) for v in q[:2])})
            top = lambda s: (lambda q: self.h(q.x, q.z) + .03)(m @ Vector((s, 0, self.BACK)))

            def panel(a, b, lo, hi):
                k = max(1, round((b - a) / .5))
                over = [(b, hi), (a, hi)] if hi is not None else [(b + (a - b) * j / k, top(b + (a - b) * j / k)) for j in range(k + 1)]
                into(p, m, lambda q: q.plate([(a, lo), (b, lo), *over], half * 2, (0, 0, 0), mat, offset=self.BACK - half))
            for a, b in zip(cuts, cuts[1:]):
                holes = [q for q in self.holes.get(i, []) if q[0] < (a + b) / 2 < q[1]]
                if holes:
                    if holes[0][2] > -.1:
                        panel(a, b, -.3, holes[0][2])
                    panel(a, b, holes[0][3], None)
                else:
                    panel(a, b, -.3, None)


# -- stones -----------------------------------------------------------------------------------------------
def stone(p, m, x, y, w, h, proud, mat, colour, rng, n=9, tile=.9, bed=0):
    """One stone in a wall, seen from +z of m: a rough outline that comes forward and is fullest off its middle. bed: how far forward
    the mortar comes that it lies in. It begins just behind that, for what is buried bakes black and the black creeps out."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    u0, v0, turn = rng.uniform(0, 9), rng.uniform(0, 9), rng.uniform(0, 6.28)
    k = [rng.uniform(.90, 1.04) for _ in range(n)]
    cx, cy = rng.uniform(-.12, .12) * w, rng.uniform(-.12, .12) * h
    lie = .22 if not bed else .05
    tilt = rng.uniform(-lie, lie), rng.uniform(-lie, lie)

    def ring(f, z):
        out = []
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n
            c, s = math.cos(a), math.sin(a)
            q = Vector((math.copysign(abs(c) ** .42, c) * w / 2 * k[i], math.copysign(abs(s) ** .42, s) * h / 2 * k[(i * 3 + 1) % n], 0))
            q = q.lerp(Vector((cx, cy, 0)), 1 - f)
            q.z = z + (tilt[0] * q.x + tilt[1] * q.y if z > bed else 0)
            q += Vector((x, y, 0))
            lump = noise.noise(q * 9 + Vector((u0, v0, 0))) * (1 if bed < z else 0)
            q.x, q.y, q.z = q.x + lump * .010, q.y + lump * .008, q.z + lump * .012
            out.append(b.verts.new(q))
        return out
    rings = [ring(1, bed - .006 if bed else -.02), ring(1, lerp(bed, proud, .42)), ring(.93, lerp(bed, proud, .80)), ring(.70, proud)]
    top = b.verts.new((x + cx, y + cy, proud * 1.06 + tilt[0] * cx + tilt[1] * cy))
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    for i in range(n):
        b.faces.new([rings[-1][i], rings[-1][(i + 1) % n], top])
    b.normal_update()
    b.faces.ensure_lookup_table()
    if b.faces[-1].normal.z < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    for f in b.faces:
        for l in f.loops:
            c = l.vert.co
            q = Vector((c.x - x, c.y - y + c.z * .8))
            l[uv].uv = ((q.x * math.cos(turn) - q.y * math.sin(turn)) / tile + u0, (q.x * math.sin(turn) + q.y * math.cos(turn)) / tile + v0)
    into(p, m, lambda q: q._take(b, mat, Matrix(), uv="keep", colour=colour, soft_to=62))


STONES = ("#b9b2a6", "#a39c92", "#c9bfae", "#8f8c88", "#b0a08c", "#9aa0a2", "#c2b49c", "#7f7a76")


def masonry(p, m, y0, y1, spans, mat, rng, rows=(.15, .27), wide=(.17, .42), proud=(.03, .07), gap=.016, tint=1.0, n=9, bed=0):
    """Lays stones from y0 to y1. spans(lo, hi) are the stretches of wall that a course between those heights may use."""
    y = y0
    while y < y1 - .05:
        h = rng.uniform(*rows)
        if y1 - (y + h) < rows[0] * .7:
            h = y1 - y
        for a, b in spans(y, y + h):
            x = a
            while x < b - .04:
                w = rng.uniform(*wide) * (.8 + .5 * h / rows[1])
                if b - (x + w) < wide[0] * .62:
                    w = b - x
                if h > rows[1] * .82 and w < wide[1] * .7 and rng.random() < .35:  # two small ones, one on the other
                    f = rng.uniform(.4, .6)
                    parts = [(y, h * f), (y + h * f, h * (1 - f))]
                else:
                    parts = [(y, h)]
                for yy, hh in parts:
                    stone(p, m, x + w / 2, yy + hh / 2, w - gap, hh - gap, rng.uniform(*proud), mat, mix("#000000", mix(rng.choice(STONES), "#ffffff", rng.uniform(0, .15)), tint), rng, n, bed=bed)
                x += w
        y += h


# -- firs ----------------------------------------------------------------------------------------------------
BARE, SNOWED, LADEN, SPRAY = (0, 0), (.5, 0), (0, .5), (.5, .5)         # where they are in firs_cut.png


def laden(p, leaf, at, height, spread, rng, tiers=11, boughs=8, bare=.07, bark="bark"):
    """A fir that has been snowed on for a week: every bough bent under what lies on it, dark below, with loose sprays that hang out."""
    x, y, z = at
    lean = rng.uniform(-.02, .02) * height, rng.uniform(-.02, .02) * height
    pole = lambda h: Vector((x + lean[0] * h / height, y + h, z + lean[1] * h / height))
    p.tube([pole(h) for h in (-.4, height * .3, height * .97)], [height * .017 + .03, height * .012 + .02, .010], bark, seg=7, caps=False, _smooth=True, colour="#8d8078")

    def spread_out(root, a, k, wide, pitch, sag, cell, colour, nu=2, nv=3, drop=0, hump=0, roll=0):
        out, side = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
        own = rng.uniform(0, 9)

        def point(u, v):
            s = 2 * u - 1
            bent = root + out * (k * v * (1 - .12 * v)) + UP * (k * (pitch * v - sag * v * v) - drop)
            bent += side * (s * wide / 2) + UP * (s * roll * wide - abs(s) ** 1.5 * .20 * wide * (.4 + .6 * v) + hump * k * (1 - s * s) * math.sin(math.pi * min(1, v * .95 + .05)))
            return bent + UP * (.035 * k * noise.noise(Vector((v * 3, s * 1.5, own))))
        p.sheet(point, nu, nv, leaf, colour=colour, sway=.15, uv_scale=(.5, .5), uv_at=cell)
    for t in range(tiers):
        f = t / (tiers - 1)
        h = height * (bare + (.95 - bare) * f ** .80)
        long = spread * (1 - f) ** .80 + .10 + .03 * height
        n = max(4, round(boughs * (1 - .30 * f)))
        off = rng.uniform(0, 360)
        for i in range(n):
            a = math.radians(off + 360 * i / n + rng.uniform(-13, 13))
            k = long * rng.uniform(.74, 1.18)
            root = pole(min(height * .985, h + rng.uniform(-.42, .42) * height / tiers * (1 - .8 * f)))
            pitch, sag, roll = -.02 + 1.05 * f ** 2.2 + rng.uniform(-.05, .05), rng.uniform(.26, .50) * (1 - .4 * f), rng.uniform(-.10, .10)
            wide = k * rng.uniform(.92, 1.10)
            deep = .62 + .38 * f + rng.uniform(-.08, .08)                 # it is darker in under the lower ones
            spread_out(root, a, k, wide, pitch, sag, rng.choice((SNOWED, LADEN, LADEN)), mix("#000000", "#f4f8ff", min(1, deep * 1.25)), nv=2, hump=.05, roll=roll)
            spread_out(root, a, k * 1.03, wide * 1.04, pitch, sag, BARE, mix("#1c2a2a", "#7d9a90", deep), nu=2, nv=2 if f < .4 else 1, drop=.035 + .025 * k, roll=roll)
            if f < .9 and rng.random() < .4:                            # one that has let go of its snow, and hangs
                spread_out(root + UP * -.04 * k, a + rng.choice((-1, 1)) * rng.uniform(.3, .55), k * rng.uniform(.75, 1.0), k * .62, pitch - .12, sag * 1.3, SPRAY, mix("#24342f", "#93ab9c", deep), nu=2, nv=2, drop=.05)
    for turn in (0, 90):                 # the top of it
        a = math.radians(turn + rng.uniform(0, 90))
        side = Vector((math.cos(a), 0, -math.sin(a)))
        w = .05 * height + .06
        p.sheet(lambda u, v: pole(height * (.90 + .115 * v)) + side * ((u - .5) * w), 1, 1, leaf, colour="#aebfbd", uv_scale=(.5, .5), uv_at=SPRAY if turn else SNOWED)
