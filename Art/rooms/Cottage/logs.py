"""Logs, and what else a cottage is built of: walls of them with proper corners, stones laid in mortar, firs under snow."""
import itertools
import math
import random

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


def timber(p, a, b, r, mat, colour="#ffffff", lo=-180, hi=180, seg=8, nu=3, r1=None, side=None, cut=None, caps=(False, False), end="c_end", rough=.035, at=0, tile=1.5, seed=0, band=None, shade=0,
           ease=0, tenon=None):
    """A log from a to b, or as much of its round as shows: from lo to hi degrees, where 0 is towards side and 90 is up. cut(x, z)
    is a height it stops at, as under a roof. at: how far along a longer log this piece begins, so that two pieces of one match.
    band: which of the logs in logs_big.jpg it is; if all of its round shows, that is laid on forwards and back again, so give it an
    even number of sides. shade: how much darker it gets towards lo and hi, where it goes in between its neighbours.
    ease: how much of the edge at either end is worn off, or a number for each. tenon: (radius, shoulder, shoulder), how far in from each
    end it has been whittled down to go into another."""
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
    upright = p.room.grain(mat) == "v"          # a picture whose grain runs up it: bark, and old grey wood
    if upright and full:                        # the whole of the way round once or more, so that there is no seam in it
        tile = 2 * math.pi * r / max(1, round(2 * math.pi * r / tile))
    ways = [math.radians(lo + (hi - lo) * k / seg) for k in range(seg + (0 if full else 1))]

    def point(t, w, k=1):
        f = t / long
        s = (t + at) * .9 + seed * 7.3
        rr = k * lerp(r, r1, f) * (1 + rough * noise.noise(Vector((s, math.cos(w) * 1.1, math.sin(w) * 1.1 + seed))))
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
    e0, e1 = ease if isinstance(ease, (tuple, list)) else (ease, ease)
    stops = [(1, 0, 0, 1 - e0 * .9 / r if e0 else 1)] + [(1, e0, 0, 1)] * (e0 > 0)      # (how far on, metres on, metres back, how thick)
    if tenon:
        thin = tenon[0] / r
        stops = [(1, 0, 0, thin), (1, tenon[1], 0, thin), (1, tenon[1] + (r - tenon[0]) * .9, 0, 1)] if tenon[1] else stops
    stops += [(0, i / nu, 0, 1) for i in range(1, nu)]
    if tenon and tenon[2]:
        stops += [(2, 0, tenon[2] + (r1 - tenon[0]) * .9, 1), (2, 0, tenon[2], thin), (2, 0, 0, thin)]
    else:
        stops += [(2, 0, e1, 1)] * (e1 > 0) + [(2, 0, 0, 1 - e1 * .9 / r1 if e1 else 1)]

    def run_of(stop, t0, t1):
        kind, on, back, _ = stop
        return lerp(t0, t1, on) if kind == 0 else t0 + min(on, (t1 - t0) * .5) if kind == 1 else t1 - min(back, (t1 - t0) * .5)
    nu = len(stops) - 1
    rings = [[b_.verts.new(point(run_of(stop, *ends[k]), w, stop[3])) for k, w in enumerate(ways)] for stop in stops]
    sawn = [[v.co.copy() for v in rings[i]] for i in (0, -1)]
    n = len(ways)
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
                l[uv].uv = lay(along, around) if band is not None else (around * r / tile + seed * .618, along / tile + seed * .37) if upright else (along / tile + seed * .37, around * r / tile + seed * .618)
            if turned:
                face.normal_flip()
    p._take(b_, mat, Matrix(), uv="keep", colour=colour, soft_to=75)
    for which, i, way in ((0, 0, -1), (1, nu, 1)):
        if caps[which] and full:
            b_ = bmesh.new()
            uv = b_.loops.layers.uv.new("UVMap")
            ring = [b_.verts.new(q) for q in sawn[which]]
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

    def build(self, inner, outer, rng, mat, in_tint, out_tint, seen=(), near=(), ends=(), over=.44, skip=(), close=()):
        """seen: walls that have an outside; near: those of them that people come close to. ends: (wall, 0 or 1) whose ends show, and
        close: the ones of those that people come close to."""
        rng_ = random.Random(5)                 # not the room's own, or all that comes after would move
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
                        shown = corner in close
                        timber(outer, line(s0), line(s1), r1(s0), mat, grey, -180, 180, 18 if shown else 12, 1, r1=r1(s1), side=-way, cut=roof, at=s0 + 20, seed=seed,
                               caps=[q and mix(END, "#a8967c", rng_.random()) for q in cap], band=band, rough=.055, ease=[(.016 if q else 0) if shown else 0 for q in cap])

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


def area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, [*poly[1:], poly[0]])) / 2


def shaded(p, b, m, mat, colour, shade, soft_to=58):
    """Takes b into p, moved by m, coloured; shade: how light each of its corners is."""
    dark = {tuple(round(q, 5) for q in v.co): shade[v] for v in b.verts}
    into(p, m, lambda q: q._take(b, mat, Matrix(), uv="keep", colour=lambda c: mix("#000000", colour, dark.get(tuple(round(k, 5) for k in c), 1)), soft_to=soft_to))


def fieldstone(p, m, poly, proud, mat, colour, rng, bed=0, tile=.9):
    """A stone in a wall, seen from +z of m, whose outline is poly, anticlockwise. Its face was split, not cut: broad and nearly flat, tilted a
    little, with an edge knocked off all round."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    size = area(poly)
    if size < 0:
        poly, size = poly[::-1], -size
    n = len(poly)
    c = sum((Vector((*q, 0)) for q in poly), Vector()) / n
    u0, v0, turn = rng.uniform(0, 9), rng.uniform(0, 9), rng.choice((0, math.pi)) + rng.gauss(0, .25)
    wide = math.sqrt(size)
    tilt = Vector((rng.uniform(-.05, .05), rng.uniform(-.07, .03)))
    off = Vector((u0 * 9, v0 * 9, 0))
    shade, rings = {}, []
    for sink, z, light in ((0, bed - .006, .42), (.02, lerp(bed, proud, .62), .86), (.17, proud, 1)):
        ring = []
        for q in poly:
            q = Vector((*q, 0))
            q = q.lerp(c, min(.5, sink * (.25 / wide if wide > .25 else 1) if sink > .02 else sink))
            lump = noise.noise(q * 13 + off)
            if z > bed:
                q += Vector((lump * .005, noise.noise(q * 13 - off) * .005, 0))
            q.z = z + (tilt.dot((q - c).xy) + lump * .009 if z > bed + .01 else 0)
            v = b.verts.new(q)
            shade[v] = light
            ring.append(v)
        rings.append(ring)
    top = b.verts.new((c.x, c.y, proud * 1.02 + .006 + rng.uniform(-.004, .005)))
    shade[top] = 1
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([lo[i], lo[j], hi[j], hi[i]])
    for i in range(n):
        b.faces.new([rings[-1][i], rings[-1][(i + 1) % n], top])
    b.normal_update()
    for f in b.faces:
        for l in f.loops:
            q = l.vert.co - c
            q = q.xy * (1 + max(0, proud - l.vert.co.z) / max(.03, q.xy.length))         # its sides are laid out flat round it
            l[uv].uv = ((q.x * math.cos(turn) - q.y * math.sin(turn)) / tile + u0, (q.x * math.sin(turn) + q.y * math.cos(turn)) / tile + v0)
    shaded(p, b, m, mat, colour, shade)


def cornerstone(p, at, a, b_, y0, y1, proud, mat, colour, rng, bed=0, tile=.9, edge=.016):
    """One that goes round a corner. at(t, y, d): t metres along, less than 0 on this side of the corner and more on that, y up, and d out of
    the wall. a and b_: how far it goes on either side."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    ts, ys = [-a, -a + .018, -a * .5, -.012, .012, b_ * .5, b_ - .018, b_], [y0, y0 + edge, (y0 + y1) / 2, y1 - edge, y1]
    u0, v0 = rng.uniform(0, 9), rng.uniform(0, 9)
    off, flip = Vector((u0 * 9, v0 * 9, 0)), rng.choice((-1, 1))
    skew = [rng.uniform(-.010, .010) for _ in range(4)]
    shade, grid = {}, []
    for i, t in enumerate(ts):
        row = []
        for j, y in enumerate(ys):
            rim = i in (0, 7) or j in (0, 4)
            q = Vector((t * 11, y * 11, 0)) + off
            lump = noise.noise(q)
            d = bed - .006 if rim else (proud * (.90 if i in (1, 6) or j in (1, 3) else 1.03) + lump * .008)
            tt = t + ((skew[0] if i == 0 else skew[1] if i == 7 else 0) * (j - 2) / 2 if i in (0, 7) else lump * .004)
            if i in (0, 7) and j in (0, 4):                          # its own corners are off
                tt *= .93
            v = b.verts.new(at(tt, y + (.007 * noise.noise(q * .6 + Vector((0, 0, 4)))), d))
            shade[v] = .42 if rim else .9 if i in (1, 6) or j in (1, 3) else 1
            row.append(v)
        grid.append(row)
    for i in range(7):
        for j in range(4):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            f = b.faces.new([grid[x][y] for x, y in q])
            for l, (x, y) in zip(f.loops, q):
                l[uv].uv = (flip * ts[x] / tile + u0, ys[y] / tile + v0)
    b.normal_update()
    i = 2
    out = at(ts[i] * .9, ys[2], proud + .02) - at(ts[i] * .9, ys[2], proud)
    b.faces.ensure_lookup_table()
    if b.faces[i * 4 + 1].normal.dot(out) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    shaded(p, b, Matrix(), mat, colour, shade)


def stone_tint(rng):
    return mix(mix(rng.choice(STONES), rng.choice(STONES), rng.uniform(0, .5)), "#ffffff", rng.uniform(0, .12))


def rubble(p, m, levels, span, mat, seed, proud=(.045, .068), joint=.017, wide=(.17, .40), bed=0, keep=lambda q: q, tries=1, wave=.010):
    """Stones brought to rough courses: levels are where the courses meet, and wave how far from level they are. span(i) gives the stretch, or
    stretches, that course i may use. Two that lie next to each other share the line between them, so every joint is about as wide as every other.
    keep(q): puts a point where a stone may be, such as out of an arch. tries: lays it so often, and keeps the one with the fewest holes."""
    best = None
    for k in range(tries):
        rng = random.Random(seed * 1000 + k)
        line = lambda i, x: levels[i] + (wave * noise.noise(Vector((x * 2.7, i * 7.3, seed))) if 0 < i < len(levels) - 1 else 0)
        laid, lost = [], 0
        for i in range(len(levels) - 1):
            tall = levels[i + 1] - levels[i]
            for a, b in span(i):
                x, lean0 = a, 0
                while x < b - .02:
                    w = rng.uniform(*wide) * (.62 + .38 * tall / .2)
                    if b - (x + w) < wide[0] * .8:
                        w = b - x if b - x < wide[1] * 1.15 else (b - x) / 2
                    x1 = x + w
                    lean1 = rng.uniform(-.022, .022) if x1 < b - .001 else 0
                    f = rng.uniform(.38, .62)
                    low, top = (lambda q, i=i: line(i, q)), (lambda q, i=i: line(i + 1, q))
                    tip = rng.uniform(-.10, .10)
                    mid = lambda q, x=x, w=w, f=f, low=low, top=top, tip=tip: lerp(low(q), top(q), f + tip * (q - x) / w)
                    parts = [(low, mid), (mid, top)] if tall > .150 and w < .34 and rng.random() < .30 else [(low, top)]
                    for lo, hi in parts:
                        h = tall / len(parts)
                        j = joint / 2 * rng.uniform(.8, 1.35)
                        side = lambda g, e: lerp(x - lean0, x + lean0, g) + j if e == 0 else lerp(x1 - lean1, x1 + lean1, g) - j
                        cut = min(.42, rng.uniform(.018, .05) / w), min(.36, rng.uniform(.018, .045) / h)
                        poly = []
                        for g, e in ((0, cut[0]), (0, .5), (0, 1 - cut[0])):
                            q = lerp(side(0, 0), side(0, 1), e)
                            poly.append((q, lo(q) + j))
                        poly += [(side(e, 1), lerp(lo(x1), hi(x1), e)) for e in (cut[1], 1 - cut[1])]
                        for e in (1 - cut[0], .5, cut[0]):
                            q = lerp(side(1, 0), side(1, 1), e)
                            poly.append((q, hi(q) - j))
                        poly += [(side(e, 0), lerp(lo(x), hi(x), e)) for e in (1 - cut[1], cut[1])]
                        was = area(poly)
                        poly = [keep(q) for q in poly]
                        now = area(poly)
                        box = [max(q[z] for q in poly) - min(q[z] for q in poly) for z in (0, 1)]
                        half_way = [((q[0] + e[0]) / 2, (q[1] + e[1]) / 2) for q, e in zip(poly, [*poly[1:], poly[0]])]
                        across = any(math.dist(q, keep(q)) > .02 for q in half_way)             # it would lie over the hole
                        if across or now < .0045 or now < .28 * was or min(box) < .045:
                            continue
                        lost += .02 * max(0, .5 - now / (box[0] * box[1])) - now     # a sliver is nearly as bad as a hole
                        laid.append((poly, rng.uniform(*proud), stone_tint(rng), rng.randrange(1 << 30)))
                    x, lean0 = x1, lean1
        if best is None or lost < best[0]:
            best = lost, laid
    for poly, d, tint, own in best[1]:
        fieldstone(p, m, poly, d, mat, tint, random.Random(own), bed=bed)


# -- firewood -------------------------------------------------------------------------------------------------
def billet(p, a, b, r, seed, kind="split", bark="#a8968a", wood="#f0d6ac", end="#f6e4c4", nu=4, lay=None):
    """A log as it goes on a fire: whole, halved, or split in four or so. lay: which way up it lies, in degrees."""
    own = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    long = (b - a).length
    side = (UP.cross(d) if abs(d.y) < .95 else Vector((1, 0, 0))).normalized()
    side = (side - d * side.dot(d)).normalized()
    up = d.cross(side)
    turn = math.radians(own.uniform(0, 360) if lay is None else lay)
    if kind == "whole":
        prof = [(math.cos(k * math.pi / 5), math.sin(k * math.pi / 5), 1) for k in range(10)]
    elif kind == "half":
        prof = [(math.cos(k * math.pi / 6), math.sin(k * math.pi / 6) - .32, 1) for k in range(7)] + [(.0, -.36, 0)]
    else:
        prof = [(math.cos(q) - .52, math.sin(q), 1) for q in (math.radians(e) for e in (-52, -26, 0, 26, 52))] + [(-.02, .40, 0), (-.50, .03, 0), (-.05, -.44, 0)]
        prof = [(x * 1.12, y * 1.12, k) for x, y, k in prof]
    n = len(prof)
    spin_ = lambda x, y: (x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn))
    bow = own.uniform(-.10, .10) * r, own.uniform(-.10, .10) * r

    def at(i, k):
        x, y, _ = prof[k]
        f = i / nu
        s = 1 + .10 * noise.noise(Vector((x * 1.6, y * 1.6, f * long * 5 + seed))) + (own_twist * (f - .5) * (1 if k % 2 else -1) if prof[k][2] == 0 else 0)
        x, y = spin_(x * r * s, y * r * s)
        q = math.sin(math.pi * f)
        return a + d * (long * f + (.02 * noise.noise(Vector((k * .8, seed, i))) if i in (0, nu) else 0)) + side * (x + bow[0] * q) + up * (y + bow[1] * q)
    own_twist = own.uniform(-.12, .12)
    pts = [[at(i, k) for k in range(n)] for i in range(nu + 1)]
    round_ = [k for k in range(n) if prof[k][2] and prof[(k + 1) % n][2]] if kind != "whole" else list(range(n))
    t = .55
    run = [0]
    for k in range(n):
        run.append(run[-1] + (pts[0][(k + 1) % n] - pts[0][k]).length)
    whole = run[-1] if kind == "whole" else None
    for mat, tint, ks in ((bark_mat, bark, round_), ("c_log", wood, [k for k in range(n) if k not in round_])):
        if not ks:
            continue
        b_ = bmesh.new()
        uv = b_.loops.layers.uv.new("UVMap")
        vs = {}
        for i in range(nu):
            for k in ks:
                q = [(i, k, k), (i, (k + 1) % n, k + 1), (i + 1, (k + 1) % n, k + 1), (i + 1, k, k)]
                for x, y, _ in q:
                    if (x, y) not in vs:
                        vs[(x, y)] = b_.verts.new(pts[x][y])
                f = b_.faces.new([vs[(x, y)] for x, y, _ in q])
                f.normal_update()
                c = f.calc_center_median() - (a + d * (f.calc_center_median() - a).dot(d))
                if f.normal.dot(c - side * bow[0] * .5) < 0:
                    f.normal_flip()
                for l in f.loops:
                    x, _, w = next(z for z in q if vs[(z[0], z[1])] is l.vert)
                    across, along = run[w] / (whole or t), x / nu * long
                    l[uv].uv = (across + seed * .37, along / t + seed * .21) if mat == bark_mat else (along / 1.2 + seed * .3, run[w] / 1.2 + seed * .61)
        p._take(b_, mat, Matrix(), uv="keep", colour=tint, soft_to=40)
    for i, way in ((0, -1), (nu, 1)):
        b_ = bmesh.new()
        uv = b_.loops.layers.uv.new("UVMap")
        f = b_.faces.new([b_.verts.new(q) for q in pts[i]])
        f.normal_update()
        for l, k in zip(list(f.loops), range(n)):
            l[uv].uv = (.5 + (prof[k][0] + (.52 if kind == "split" else 0)) * .42, .5 + (prof[k][1] + (.32 if kind == "half" else 0)) * .42)
        if f.normal.dot(d * way) < 0:
            f.normal_flip()
        p._take(b_, "c_end", Matrix(), uv="keep", colour=end)


bark_mat = "bark"


# -- boulders -------------------------------------------------------------------------------------------------
def crag(p, at, size, mat, colour, seed, snow=None, faces=11, detail=3, deep=.13):
    """A boulder that frost has broken: flat sides at odd angles with worn edges between. snow: a part and a material for what lies on it."""
    own = random.Random(seed)
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=detail, radius=1)
    cuts = []
    for k in range(faces):
        h = 1 - 2 * (k + .5) / faces
        w = k * 2.39996 + own.uniform(-.5, .5)
        cuts.append((Vector((math.sqrt(1 - h * h) * math.cos(w), h + own.uniform(-.2, .2), math.sqrt(1 - h * h) * math.sin(w))).normalized(), own.uniform(.62, .86)))
    for v in b.verts:
        q = v.co.copy()
        for _ in range(2):
            for way, far in cuts:
                over = q.dot(way) - far
                if over > 0:
                    q -= way * over * .94
        q *= 1 + .05 * noise.noise(q * 3 + Vector((seed, 0, 0)))
        v.co = Vector((q.x * size[0], q.y * size[1], q.z * size[2])) + Vector(at)
    b.normal_update()
    if snow:
        lay = {v: max(0, min(1, (v.normal.y - .42) / .34)) * (.75 + .5 * noise.noise(v.co * 1.7)) for v in b.verts}
        s = bmesh.new()
        made = {}
        for f in b.faces:
            if max(lay[v] for v in f.verts) > .02:
                for v in f.verts:
                    if v not in made:
                        w = lay[v]
                        made[v] = s.verts.new(v.co + UP * (deep * w ** .6) + v.normal * (.03 * w - .02 * (w <= 0)) - UP * (.03 * (w <= 0)))
                s.faces.new([made[v] for v in f.verts])
        snow[0]._take(s, snow[1], Matrix(), colour="#ffffff", soft_to=80)
    p._take(b, mat, Matrix(), colour=colour, soft_to=38)


# -- firs ----------------------------------------------------------------------------------------------------
BARE, SNOWED, LADEN, SPRAY = (0, 0), (.5, 0), (0, .5), (.5, .5)         # where they are in firs_cut.png


def laden(p, leaf, at, height, spread, rng, tiers=11, boughs=8, bare=.07, bark="bark"):
    """A fir that has been snowed on for a week: every bough bent under what lies on it, dark below, with loose sprays that hang out."""
    x, y, z = at
    lean = rng.uniform(-.02, .02) * height, rng.uniform(-.02, .02) * height
    pole = lambda h: Vector((x + lean[0] * h / height, y + h, z + lean[1] * h / height))
    p.tube([pole(h) for h in (-.4, height * .3, height * .97)], [height * .017 + .03, height * .012 + .02, .010], bark, seg=7, caps=False, _smooth=True, colour="#8d8078")

    def spread_out(root, a, k, wide, pitch, sag, cell, colour, nu=2, nv=3, drop=0, hump=0, roll=0, like=None):
        out, side = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
        own = rng.uniform(0, 9)
        own = own if like is None else like         # what lies under another waves as it does, or they would cross

        def point(u, v):
            s = 2 * u - 1
            bent = root + out * (k * v * (1 - .12 * v)) + UP * (k * (pitch * v - sag * v * v) - drop)
            bent += side * (s * wide / 2) + UP * (s * roll * wide - abs(s) ** 1.5 * .20 * wide * (.4 + .6 * v) + hump * k * (1 - s * s) * math.sin(math.pi * min(1, v * .95 + .05)))
            return bent + UP * (.035 * k * noise.noise(Vector((v * 3, s * 1.5, own))))
        p.sheet(point, nu, nv, leaf, colour=colour, sway=.15, uv_scale=(.5, .5), uv_at=cell)
        return own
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
            wave = spread_out(root, a, k, wide, pitch, sag, rng.choice((SNOWED, LADEN, LADEN)), mix("#000000", "#f4f8ff", min(1, deep * 1.25)), nv=2, hump=.05, roll=roll)
            spread_out(root, a, k * 1.03, wide * 1.04, pitch, sag, BARE, mix("#1c2a2a", "#7d9a90", deep), nu=2, nv=2 if f < .4 else 1, drop=.035 + .025 * k, roll=roll, like=wave)
            if f < .9 and rng.random() < .4:                            # one that has let go of its snow, and hangs
                spread_out(root + UP * -.04 * k, a + rng.choice((-1, 1)) * rng.uniform(.3, .55), k * rng.uniform(.75, 1.0), k * .62, pitch - .12, sag * 1.3, SPRAY, mix("#24342f", "#93ab9c", deep), nu=2, nv=2, drop=.05)
    for turn in (0, 90):                 # the top of it
        a = math.radians(turn + rng.uniform(0, 90))
        side = Vector((math.cos(a), 0, -math.sin(a)))
        w = .05 * height + .06
        p.sheet(lambda u, v: pole(height * (.90 + .115 * v)) + side * ((u - .5) * w), 1, 1, leaf, colour="#aebfbd", uv_scale=(.5, .5), uv_at=SPRAY if turn else SNOWED)
