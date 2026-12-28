"""Logs, and what else a cottage is built of: walls of them with proper corners, stones laid in mortar, firs under snow."""
import itertools
import math

import bmesh
import bpy  # makes mathutils importable where bpy is a module
from kit import mix, place
from mathutils import Matrix, Vector, noise

UP = Vector((0, 1, 0))
smooth = lambda f: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, f)))
lerp = lambda a, b, f: a + (b - a) * f


def into(p, m, make):
    """Runs make(p), then moves whatever it added by m, so that a thing can be made at the origin and put down anywhere."""
    n = len(p.bm.verts)
    make(p)
    for v in itertools.islice(p.bm.verts, n, None):
        v.co = m @ v.co


def timber(p, a, b, r, mat, colour="#ffffff", lo=-180, hi=180, seg=8, nu=3, r1=None, side=None, cut=None, caps=(False, False), end="c_end", rough=.035, at=0, tile=1.5, seed=0):
    """A log from a to b, or as much of its round as shows: from lo to hi degrees, where 0 is towards side and 90 is up. cut(x, z)
    is a height it stops at, as under a roof. at: how far along a longer log this piece begins, so that two pieces of one match."""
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
                l[uv].uv = (along / tile + seed * .37, around * r / tile + seed * .618)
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
            for n, y in enumerate(self.courses(i)):
                seed = i * 31 + n
                r = self.R * rng.uniform(.975, 1.03)
                tint, grey = in_tint(rng), out_tint(rng)
                line = lambda s: m @ Vector((s, y, self.BACK))
                for s0, s1 in self.free(i, y, *(q * (0 if self.wide(c) or e in ends else 1) + w for q, c, w, e in ((-.10, i, 0, (i, 0)), (.10, i + 1, long, (i, 1))))):
                    for q0, q1 in self.but(i, s0, s1, skip, y):
                        timber(inner, line(q0), line(q1), r, mat, tint, -60, 60, 9, max(1, round((q1 - q0) / .8)), side=way, cut=roof, at=q0 + 20, seed=seed)
                if i in seen:
                    for s0, s1 in self.free(i, y, 0, long):
                        timber(outer, line(s0), line(s1), r, mat, grey, -60, 60, 8 if i in near else 5, max(1, round((s1 - s0) / (1.0 if i in near else 2.4))), side=-way, cut=roof, at=s0 + 20, seed=seed)
                for corner, s0, s1, cap in (((i, 0), -over * rng.uniform(.9, 1.1), 0, (grey, False)), ((i, 1), long, long + over * rng.uniform(.9, 1.1), (False, grey))):
                    if corner in ends and not self.wide(i + corner[1]):
                        timber(outer, line(s0), line(s1), r, mat, grey, -180, 180, 16, 1, side=-way, cut=roof, at=s0 + 20, seed=seed, caps=cap)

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
def stone(p, m, x, y, w, h, proud, mat, colour, rng, n=9, tile=.9):
    """One stone in a wall, seen from +z of m: a rough outline that comes forward and is fullest off its middle."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    u0, v0, turn = rng.uniform(0, 9), rng.uniform(0, 9), rng.uniform(0, 6.28)
    k = [rng.uniform(.90, 1.04) for _ in range(n)]
    cx, cy = rng.uniform(-.12, .12) * w, rng.uniform(-.12, .12) * h
    tilt = rng.uniform(-.22, .22), rng.uniform(-.22, .22)

    def ring(f, z):
        out = []
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n
            c, s = math.cos(a), math.sin(a)
            q = Vector((math.copysign(abs(c) ** .42, c) * w / 2 * k[i], math.copysign(abs(s) ** .42, s) * h / 2 * k[(i * 3 + 1) % n], 0))
            q = q.lerp(Vector((cx, cy, 0)), 1 - f)
            q.z = z + (tilt[0] * q.x + tilt[1] * q.y if z > 0 else 0)
            q += Vector((x, y, 0))
            lump = noise.noise(q * 9 + Vector((u0, v0, 0))) * (1 if 0 < z else 0)
            q.x, q.y, q.z = q.x + lump * .010, q.y + lump * .008, q.z + lump * .012
            out.append(b.verts.new(q))
        return out
    rings = [ring(1, -.02), ring(1, proud * .42), ring(.93, proud * .80), ring(.70, proud)]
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


def masonry(p, m, y0, y1, spans, mat, rng, rows=(.15, .27), wide=(.17, .42), proud=(.03, .07), gap=.016, tint=1.0, n=9):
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
                    stone(p, m, x + w / 2, yy + hh / 2, w - gap, hh - gap, rng.uniform(*proud), mat, mix("#000000", mix(rng.choice(STONES), "#ffffff", rng.uniform(0, .15)), tint), rng, n)
                x += w
        y += h


# -- firs ----------------------------------------------------------------------------------------------------
def laden(p, leaf, at, height, spread, green, white, rng, tiers=11, boughs=9, bare=.08):
    """A fir that has been snowed on for a week: every bough bent under its own pillow, and green where it hangs out from under."""
    x, y, z = at
    lean = rng.uniform(-.02, .02) * height, rng.uniform(-.02, .02) * height
    pole = lambda h: Vector((x + lean[0] * h / height, y + h, z + lean[1] * h / height))
    p.tube([pole(h) for h in (-.4, height * .3, height * .97)], [height * .024 + .03, height * .017 + .02, .012], "bark", seg=7, caps=False, _smooth=True)
    for t in range(tiers):
        f = t / (tiers - 1)
        h = height * (bare + (.93 - bare) * f ** .92)
        long = spread * (1 - f) ** .82 + .16
        n = max(4, round(boughs * (1 - .45 * f)))
        off = rng.uniform(0, 360)
        for i in range(n):
            a = math.radians(off + 360 * i / n + rng.uniform(-10, 10))
            k = long * rng.uniform(.80, 1.16)
            root = pole(h + rng.uniform(-.34, .34) * height / tiers * (1 - f))
            out, side = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
            pitch, sag, w = .06 + .55 * f, rng.uniform(.34, .56), k * rng.uniform(.62, .80) + .05 * min(1, spread / 1.6)
            line = lambda v: root + out * (k * v * (1 - .10 * v)) + UP * (k * (pitch * v - sag * v * v))
            shade = mix("#1a3a30", "#35694a", rng.uniform(0, 1))
            tip = mix(shade, "#a9c8c4", .45)

            def needles(u, v):
                s = 2 * u - 1
                return line(v * 1.06) + side * (s * w / 2) - UP * (abs(s) * .13 * w)
            p.sheet(needles, 2, 3, leaf, colour=lambda c, root=root, k=k, shade=shade, tip=tip: mix(shade, tip, min(1, (c - root).length / k) ** 2), sway=.25, uv_scale=(.5, .5), uv_at=(0, .5))
            wob = rng.uniform(0, 9)

            def pillow(u, v):
                s = 2 * u - 1
                v = .06 + .82 * v
                round_ = max(0, 1 - abs(2 * (v - .47) / .84) ** 3) ** .5         # it ends as snow does, not in a point
                wide = w * (.16 + .50 * round_) * (1 + .40 * noise.noise(Vector((v * 5, wob, s))))
                deep = (.05 * min(1, spread / 1.6) + .085 * k) * (1 - s * s) * round_ * (1 + .5 * noise.noise(Vector((v * 6, wob, 3)))) + .018
                return line(v) + side * (s * wide / 2 + .05 * w * noise.noise(Vector((v * 4, wob, 7)))) - UP * (abs(s) * .13 * wide - deep)
            p.sheet(pillow, 4, 4, white, colour="#ffffff")
    top = pole(height * .93)
    p.lathe([(.05 + .008 * height, -.03), (.06 + .010 * height, height * .012), (.03 + .005 * height, height * .045), (0, height * .062)], tuple(top), white, 9, caps=False, wobble=.2)
