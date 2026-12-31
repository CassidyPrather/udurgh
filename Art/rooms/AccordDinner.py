"""Dinner for a 2014 sedan. Eight items on linen, for a guest that arrived with its headlights on.

Quantities are for the 2.4 L engine. Cars only: this menu is poisonous to people and pets."""
import json
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
import bmesh
from kit import AXES, Room, mix, place, rotation, through
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from mathutils.interpolate import poly_3d_calc

r = Room("AccordDinner", seed=2014)
rng = r.random
r.mat("panel", "#1f4239", tex="skim", tile=2.4, gloss=.45, relief=.4)
r.mat("floor_marble", "#8f9a94", tex="marble_black", tile=3.2, gloss=.9)
r.mat("floor_pale", "#c9c1ae", tex="marble_white", tile=2.2, gloss=.86)
r.mat("panel_rich", "#28564b", tex="skim", tile=2.4, gloss=.5, relief=.3, covers=True)  # raised fields, open behind
r.mat("drape", "#8e2f37", tex="cloth", tile=.7, gloss=.12, wrap=.8, twosided=True)
r.mat("alabaster", "#ffe9c8", glow="#ffcf96", power=.75, gloss=.5)
r.mat("panel_dark", "#0f221f", gloss=.55)
r.mat("ceiling", "#cfc7b6", tex="skim", tile=3, gloss=.1)
r.mat("ceiling_field", "#6f8779", tex="skim", tile=3, gloss=.12)
r.mat("china_green", "#174a3b", gloss=.78)
r.mat("gilt", "#dca547", metal=.9, gloss=.62, tex="gilt")  # a carver's pattern sheet: see in_gilt
r.mat("mahogany", "#5a2f22", tex="boards", tile=1.2, gloss=.62)
r.mat("car_paint", "#74101d", metal=.48, gloss=.94, twosided=True)
r.mat("car_glass", "#0a1210", shader="Glass", alpha=.38, gloss=.97)
r.mat("lens_clear", "#59646c", shader="Glass", alpha=.05, gloss=.97)
r.mat("lens_red", "#8e0a10", shader="Glass", alpha=.55, gloss=.97)
r.mat("lens_amber", "#d8701a", gloss=.85, glow="#9a3c04", power=.8)
r.mat("lens_red_back", "#4a0508", gloss=.6, twosided=True)
r.mat("reverse_lamp", "#d9d2c8", gloss=.9, glow="#8a7f74", power=.35)
r.mat("lens_clear_lit", "#dfe6ea", gloss=.95, glow="#fff3d8", power=.5)
r.mat("alloy", "#ccd1d6", metal=.85, gloss=.74, twosided=True)
r.mat("alloy_dark", "#24282c", metal=.5, gloss=.5, twosided=True)
r.mat("screen_dark", "#05080a", gloss=.9, glow="#0c2a30", power=.6)
r.mat("cabin", "#26282b", tex="cloth", tile=.35, gloss=.15, twosided=True)
r.mat("cabin_light", "#a59c8c", tex="cloth", tile=.35, gloss=.1, twosided=True)
r.mat("tyre", "#17181a", tex="cloth", tile=.3, gloss=.2)
r.mat("rubber", "#17181a", tex="cloth", tile=.3, gloss=.2, twosided=True)  # the same two again for the guest, whose parts are open behind
r.mat("brightwork", "#e4e8ec", metal=1, gloss=.92, twosided=True)
r.mat("under", "#0b0b0c", gloss=.4, twosided=True)  # the dark behind a gap, and under a car
r.mat("starched", "#2c7a5e", tex="cloth", tile=.5, gloss=.12, twosided=True)
r.mat("chrome", "#e4e8ec", metal=1, gloss=.92)
r.mat("headlight", "#ffffff", glow="#fff3d8", power=1.35)
r.mat("taillight", "#5a0a0c", glow="#ff1d16", power=1.4, gloss=.8)
r.mat("shutter", "#22332e", tex="skim", tile=1.6, metal=.35, gloss=.5)
r.mat("cream_sauce", "#fff2cf", gloss=.6)
r.mat("oil", "#b0640f", gloss=.96, glow="#4a2203", power=.45)
r.mat("jus", "#3d1a0c", gloss=.95)
r.mat("coolant", "#2b8de0", shader="Glass", alpha=.58, gloss=.95, glow="#1258b0", power=.3)
r.mat("red_wine_fuel", "#d8942a", shader="Glass", alpha=.60, gloss=.95, glow="#7a4a08", power=.3)
r.mat("filter_paper", "#e8c98a", tex="cloth", tile=.2, gloss=.1)
r.mat("cast", "#8d8f92", metal=.9, gloss=.55)
r.mat("cherry", "#c9161c", glow="#ff2a1c", power=1.0, gloss=.9)
r.mat("herb", "#5c8a3a", gloss=.3)
r.mat("herb_pale", "#86a85a", gloss=.3)
r.mat("oil_ring", "#e2b010", gloss=.6)
r.mat("ice", "#e8f6fa", shader="Glass", alpha=.22, gloss=.95)
r.mat("dial", "#b9ae90", tex="dial_x", gloss=.4)
r.mat("menu", "#ffffff", tex="menu_x", gloss=.3)
r.mat("crack", "#dcecee", shader="Glass", alpha=.62, gloss=.8)
r.mat("cinder", "#ffffff", gloss=.04)
WEAVE = 1.175 / 3.5  # the repeat of the cloth: what makes its sides and its ends meet at the corners of the table
r.mat("damask", "#c4c0b6", tex="damask", tile=WEAVE, gloss=.24, twosided=True)
r.mat("family_a", "#ffffff", tex="family_x", relief=False, gloss=.42)
r.mat("family_b", "#ffffff", tex="family_later_x", relief=False, gloss=.42)
r.mat("dust_linen", "#fffaf0", tex="cloth", tile=.5, gloss=.1, twosided=True)
r.mat("coil", "#3a1208", gloss=.3, glow="#ff8a34", power=1.5)
r.mat("water_glass", "#cfe6e8", shader="Glass", alpha=.16, gloss=.97)
r.mat("bottle", "#9fcfc4", shader="Glass", alpha=.24, gloss=.97)  # pressed glass, thicker than a goblet's, and green for it

# ---------------------------------------------------------------------------------------------------
# What becomes of things that are hit, or lit.
fate = random.Random(20)  # a luck of its own, so that the rest of the room stays as it was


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




# ---------------------------------------------------------------------------------------------------
# The guest. +z is its front and +x its right-hand side, in metres from the ground below its middle.
#
# It is made the way a real one is: a smooth skin, given as sections, and pressed panels cut out of that
# skin with a gap between them, each turned in at its edge. A curve is drawn once, in whichever view shows
# it best, and both panels that meet there use it.
ZC = 8.80
L, AXLE_F, AXLE_R, WHEEL = 4.86, 1.465, -1.311, .334


class Skin:
    """A smooth surface through a net of points: net[along][up], right half only, mirrored in x. The last point
    of each row lies on the middle line."""

    def __init__(self, net, nu=12, nv=10, settle=8):
        want = [[Vector(p) for p in row] for row in net]
        n, m = len(want), len(want[0])
        flip = lambda v: Vector((-v.x, v.y, v.z))

        def reach(c, i, j):
            if i < 0 or i >= n:
                return flip(reach(c, -i if i < 0 else 2 * n - 2 - i, j))
            if j < 0:
                return 2 * c[i][0] - c[i][1]
            return flip(c[i][2 * m - 2 - j]) if j >= m else c[i][j]

        c = [list(row) for row in want]
        for _ in range(settle):
            c = [[c[i][j] + want[i][j] - sum((reach(c, i + a, j + b) * (4 if a == 0 else 1) * (4 if b == 0 else 1) for a in (-1, 0, 1) for b in (-1, 0, 1)), Vector()) / 36
                  for j in range(m)] for i in range(n)]
        ghost = {(i, j): reach(c, i, j) for i in range(-1, n + 1) for j in range(-1, m + 1)}

        def weights(t, last):
            k = min(int(t), last - 1)
            f_ = t - k
            return k, ((1 - f_) ** 3 / 6, (3 * f_ ** 3 - 6 * f_ ** 2 + 4) / 6, (-3 * f_ ** 3 + 3 * f_ ** 2 + 3 * f_ + 1) / 6, f_ ** 3 / 6)

        us = [weights(i / nu, n - 1) for i in range((n - 1) * nu + 1)]
        vs = [weights(j / nv, m - 1) for j in range((m - 1) * nv + 1)]
        co = []
        for ku, wu in us:
            rows = [[ghost[(ku - 1 + a, j)] for a in range(4)] for j in range(-1, m + 1)]
            line = [r_[0] * wu[0] + r_[1] * wu[1] + r_[2] * wu[2] + r_[3] * wu[3] for r_ in rows]
            for kv, wv in vs:
                co.append(line[kv] * wv[0] + line[kv + 1] * wv[1] + line[kv + 2] * wv[2] + line[kv + 3] * wv[3])
        wide, half = len(vs), len(co)
        co += [flip(p) for p in co]
        faces = []
        for i in range(len(us) - 1):
            for j in range(wide - 1):
                a = i * wide + j
                faces.append((a, a + 1, a + wide + 1, a + wide))
                faces.append((half + a, half + a + wide, half + a + wide + 1, half + a + 1))
        self.tree, self.co, self.faces = BVHTree.FromPolygons(co, faces, epsilon=0), co, faces
        self.normal = [Vector() for _ in co]
        for q in faces:
            w = (co[q[2]] - co[q[0]]).cross(co[q[3]] - co[q[1]])
            for i in q:
                self.normal[i] += w
        for i, w in enumerate(self.normal):
            if abs(co[i].x) < 1e-6:
                w.x = 0
            w.normalize()

    def smooth(self, co, face):
        """The skin's normal there, not the little flat's."""
        q = self.faces[face]
        return sum((self.normal[i] * k for i, k in zip(q, poly_3d_calc([self.co[i] for i in q], co))), Vector()).normalized()


class View:
    """The skin seen from one side: flat(point) is where it is in the picture, solid(place) finds it again."""

    def __init__(self, skin, way, up=(0, 1, 0)):
        self.skin, self.d = skin, Vector(way).normalized()
        self.a = Vector(up).cross(self.d).normalized()
        self.b = self.d.cross(self.a)

    def flat(self, p):
        p = Vector(p)
        return (p.dot(self.a), p.dot(self.b))

    def ray(self, q):
        return self.a * q[0] + self.b * q[1] + self.d * 6, -self.d

    def solid(self, q):
        q = (q[0] if abs(q[0]) > 1e-4 else 1e-4, q[1])  # The two halves meet at nought, and a ray can slip between.
        o, w = self.ray(q)
        co, _, face, _ = self.skin.tree.ray_cast(o, w)
        if co is None:
            for k in range(1, 60):
                for da, db in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)):
                    o, w = self.ray((q[0] + da * k * .002, q[1] + db * k * .002))
                    co, _, face, _ = self.skin.tree.ray_cast(o, w)
                    if co is not None:
                        break
                if co is not None:
                    break
            else:
                raise ValueError(f"nothing at {q}")
        n = self.skin.smooth(co, face)
        return co, (n if n.dot(w) < 0 else -n)

    def on(self, pts, steps=5):
        """A curve through places in the picture, on the skin."""
        return [self.solid(q)[0] for q in smooth2(pts, steps)]


class Round(View):
    """The same, but looking in from all round an upright line, for what wraps the ends."""

    def __init__(self, skin, zc, s):
        self.skin, self.zc, self.s = skin, zc, s

    def flat(self, p):
        return (self.s * 1.15 * math.atan2(p[0], self.s * (p[2] - self.zc)), p[1])

    def ray(self, q):
        w = Vector((self.s * math.sin(q[0] / 1.15), 0, self.s * math.cos(q[0] / 1.15)))
        return Vector((0, q[1], self.zc)) + w * 6, -w

    def at(self, x, y):
        """Where the skin is at this x and height."""
        lo, hi = 0.0, 1.8
        for _ in range(26):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if abs(self.solid((mid, y))[0].x) < abs(x) else (lo, mid)
        return (self.s * math.copysign(lo, x), y)


def smooth2(pts, steps):
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = (Vector(pts[max(0, min(len(pts) - 1, i + k))]) for k in (-1, 0, 1, 2))
        for s in range(steps):
            t = s / steps
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out + [Vector(pts[-1])]


def flipx(pts):
    return [Vector((-p[0], p[1], p[2])) for p in pts]


def both_ways(pts):
    """A curve that starts on the middle line, made into one that crosses it: from the left end to the right."""
    return flipx(pts[:0:-1]) + list(pts)


def area2(q):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])) / 2


def inside(q, loop):
    x, y, hit = q[0], q[1], False
    j = len(loop) - 1
    for i in range(len(loop)):
        (xi, yi), (xj, yj) = loop[i], loop[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def close_to(q, loop, d):
    x, y = q
    for (ax, ay), (bx, by) in zip(loop, loop[1:] + loop[:1]):
        dx, dy = bx - ax, by - ay
        n2 = dx * dx + dy * dy
        t = 0 if n2 < 1e-12 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / n2))
        if (ax + dx * t - x) ** 2 + (ay + dy * t - y) ** 2 < d * d:
            return True
    return False


def drawn_in(out, inset):
    if not inset:
        return out
    res = []
    n = len(out)
    for i in range(n):
        a, b, c_ = out[i - 1], out[i], out[(i + 1) % n]
        n1 = Vector((-(b[1] - a[1]), b[0] - a[0])).normalized()
        n2 = Vector((-(c_[1] - b[1]), c_[0] - b[0])).normalized()
        w = n1 + n2
        w = w * (inset / max(.35, w.dot(n1))) if w.length > 1e-6 else n1 * inset
        res.append((b[0] + w[0], b[1] + w[1]))
    return res


def tidy(loop, step, inset, keep=False):
    """Even spacing along an outline, corners kept, anticlockwise, drawn in by inset. keep: its own points, with more between
    where they are far apart, so that two panels sharing a curve share its points."""
    q = [tuple(p) for p in loop]
    q = [p for i, p in enumerate(q) if math.dist(p, q[i - 1]) > 1.5e-3]
    if area2(q) < 0:
        q = q[::-1]
    n = len(q)
    if keep:
        out = []
        for a, b in zip(q, q[1:] + q[:1]):
            k = max(1, round(math.dist(a, b) / step))
            out += [(a[0] + (b[0] - a[0]) * s / k, a[1] + (b[1] - a[1]) * s / k) for s in range(k)]
        return drawn_in(out, inset)
    turn = []
    for i in range(n):
        a, b, c_ = q[i - 1], q[i], q[(i + 1) % n]
        t = math.atan2(c_[1] - b[1], c_[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
        turn.append(abs((t + math.pi) % (2 * math.pi) - math.pi) > .45)
    if not any(turn):
        turn[0] = True
    first = turn.index(True)
    q, turn = q[first:] + q[:first], turn[first:] + turn[:first]
    out, run = [], [q[0]]
    for i in range(1, n + 1):
        run.append(q[i % n])
        if i == n or turn[i]:
            total = sum(math.dist(a, b) for a, b in zip(run, run[1:]))
            k = max(1, round(total / step))
            for s in range(k):
                want, done = total * s / k, 0
                for a, b in zip(run, run[1:]):
                    d = math.dist(a, b)
                    if done + d >= want - 1e-9:
                        t = (want - done) / d
                        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                        break
                    done += d
            run = [q[i % n]]
    return drawn_in(out, inset)


def panel(p, view, outline, mat, holes=(), lines=(), cell=.055, gap=.003, turn=.012, off=0.0, back=False, press=None, sides=(1,), hole_turn=None,
          hole_mat=None, step=None, edge_mat=None, guide=None, upto=None):
    """Cuts a panel out of the skin. outline and holes: points on it; lines: creases, which get edges of their own;
    turn: how deep its edge is turned in; press(point, normal): moves it, for a crease or a dome; back: seen from inside; guide: a line where the skin turns over,
    which the triangles then follow, closest together there, so that a highlight runs straight along it;
    upto: the edge above that, which the rows between them turn into by degrees."""
    step = step or cell * .62
    rim = tidy([view.flat(q) for q in outline], max(step, .05), gap, keep=True)
    cuts = [tidy([view.flat(q) for q in h_], min(step, .03), -gap) for h_ in holes]
    x0, x1 = min(q[0] for q in rim), max(q[0] for q in rim)
    y0, y1 = min(q[1] for q in rim), max(q[1] for q in rim)
    nx, ny = max(1, round((x1 - x0) / cell)), max(1, round((y1 - y0) / (cell * .87)))
    rows = []
    if guide:
        def height(way, x):
            k = min(max(1, next((i for i, q in enumerate(way) if q[0] > x), len(way) - 1)), len(way) - 1)
            a, b = way[k - 1], way[k]
            return a[1] + (b[1] - a[1]) * max(-.5, min(1.5, (x - a[0]) / max(1e-6, b[0] - a[0])))

        way = sorted(view.flat(q) for q in guide)
        edge = sorted(view.flat(q) for q in upto) if upto else None
        ys, d, gap_ = [0], 0, .017
        while d < y1 - y0:
            d += gap_
            ys += [-d] if upto else [d, -d]
            gap_ = min(cell * .87, gap_ * 1.45)
        for y in ys + ([.12, .30, .52, .76] if upto else []):
            line = []
            for i in range(-1, nx + 2):
                x = x0 + i * (x1 - x0) / nx
                line.append((x, (x, height(way, x) + ((height(edge, x) - height(way, x)) * y if upto and y > 0 else y))))
            ends = []
            for (_, a), (_, b) in zip(line, line[1:]):
                i = 0
                while i < len(rim):
                    c_, d_ = rim[i], rim[(i + 1) % len(rim)]
                    den = (b[0] - a[0]) * (d_[1] - c_[1]) - (b[1] - a[1]) * (d_[0] - c_[0])
                    if abs(den) > 1e-12:
                        t = ((c_[0] - a[0]) * (d_[1] - c_[1]) - (c_[1] - a[1]) * (d_[0] - c_[0])) / den
                        w = ((c_[0] - a[0]) * (b[1] - a[1]) - (c_[1] - a[1]) * (b[0] - a[0])) / den
                        if 0 <= t < 1 and 0 <= w < 1 and abs(den) > .35 * math.dist(a, b) * math.dist(c_, d_):
                            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                            if min(math.dist(q, c_), math.dist(q, d_)) < .007:
                                q = min(c_, d_, key=lambda e: math.dist(e, q))
                            else:
                                rim.insert(i + 1, q)
                                i += 1
                            ends.append(q)
                    i += 1
            rows.append((y, line, ends))
    keep = lambda q, d: inside(q, rim) and not close_to(q, rim, d) and not any(inside(q, c_) or close_to(q, c_, d) for c_ in cuts)
    co, edges = [], []

    def ring(loop):
        base = len(co)
        co.extend(loop)
        edges.extend((base + i, base + (i + 1) % len(loop)) for i in range(len(loop)))

    ring(rim)
    for c_ in cuts:
        ring(c_)
    tracks = []
    for line in lines:
        q = [view.flat(v) for v in line]
        total = sum(math.dist(a, b) for a, b in zip(q, q[1:]))
        # Finely, so that a crease can run right up to a hole; then only every so often is kept.
        fine, every = [], max(1, round(cell / .008))
        for a, b in zip(q, q[1:]):
            n = max(1, round(math.dist(a, b) / .008))
            fine += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n)]
        q = fine + q[-1:]
        for side in (-.011, 0, .011):
            spots = []
            for i, b in enumerate(q):
                a, c_ = q[max(0, i - 1)], q[min(len(q) - 1, i + 1)]
                w = Vector((-(c_[1] - a[1]), c_[0] - a[0])).normalized() * side
                spot = (b[0] + w[0], b[1] + w[1])
                spots.append(spot if keep(spot, .006) else None)
            prev, track = None, []
            for i, spot in enumerate(spots):
                if spot is None:
                    prev = None
                elif i % every == 0 or i in (0, len(spots) - 1) or spots[i - 1] is None or spots[i + 1] is None:
                    co.append(spot)
                    track.append(spot)
                    if prev is not None:
                        edges.append((prev, len(co) - 1))
                    prev = len(co) - 1
            if side == 0 and len(track) > 1:
                tracks.append(track)
    if not guide:
        for j in range(ny):
            for i in range(nx + 1):
                q = (x0 + (i + (.25 if j % 2 else -.25)) * (x1 - x0) / nx, y0 + (j + .5) * (y1 - y0) / ny)
                if keep(q, cell * .42) and not any(near_line(q, t, cell * .45) for t in tracks):
                    co.append(q)
    clear = lambda q: not any(inside(q, c_) or close_to(q, c_, .003) for c_ in cuts)
    for y, line, ends in rows:
        # Joined along each row and out to the rim, else the triangles reach across a narrow row and the light on it breaks up.
        near = .004 if y > 0 and upto else max(.009, .3 * abs(y) + .009)
        spots = [(x, q, True) for x, q in line if keep(q, min(cell * .42, near)) and not any(near_line(q, t, cell * .45) for t in tracks)] + [(q[0], q, False) for q in ends]
        last = None
        for x, q, free in sorted(spots):
            if free:
                co.append(q)
            k = len(co) - 1 if free else co.index(q)
            if last is not None and inside(((co[last][0] + q[0]) / 2, (co[last][1] + q[1]) / 2), rim) and all(clear([co[last][n] + (q[n] - co[last][n]) * t for n in (0, 1)]) for t in (.25, .5, .75)):
                edges.append((last, k))
            last = k
    out, _, tris, *_ = delaunay_2d_cdt([Vector(q) for q in co], edges, [], 0, 1e-6)
    cache = {}

    def lift(q):
        k = (round(q[0], 6), round(q[1], 6))
        if k not in cache:
            s, n = view.solid(q)
            if press:
                s, n = pressed(press, s, n)
            cache[k] = (s + n * off, n)
        return cache[k]

    for sx in sides:
        flip = Matrix.Diagonal((sx, 1, 1, 1))
        b = bmesh.new()
        made, normals = {}, []
        for tri in tris:
            mid = (sum(out[i][0] for i in tri) / 3, sum(out[i][1] for i in tri) / 3)
            if not inside(mid, rim) or any(inside(mid, c_) for c_ in cuts):
                continue
            for i in tri:
                if i not in made:
                    s, n = lift(out[i])
                    made[i] = b.verts.new(s)
                    normals.append(Vector((n.x * sx, n.y, n.z)) * (-1 if back else 1))
            pts = [lift(out[i]) for i in tri]
            n = (pts[1][0] - pts[0][0]).cross(pts[2][0] - pts[0][0])
            order = tri if (n.dot(pts[0][1]) > 0) != back else tri[::-1]
            try:
                b.faces.new([made[i] for i in order])
            except ValueError:
                pass
        p._take(b, mat, flip)
        remember(p, normals)
        for loop, deep, m_ in [(rim, turn, edge_mat or mat)] + [(c_[::-1], turn if hole_turn is None else hole_turn, hole_mat or mat) for c_ in cuts]:
            if not deep:
                continue
            b = bmesh.new()
            top = [b.verts.new(lift(q)[0]) for q in loop]
            low = [b.verts.new(lift(q)[0] - lift(q)[1] * deep) for q in loop]
            for i in range(len(loop)):
                j = (i + 1) % len(loop)
                b.faces.new([top[i], low[i], low[j], top[j]])
            p._take(b, m_, flip)


def pressed(press, s, n):
    """Where a point of the skin goes, and which way it faces then."""
    to = press(s, n)
    a = n.cross(Vector((0, 0, 1)) if abs(n.z) < .8 else Vector((1, 0, 0))).normalized()
    b = n.cross(a)
    slope = lambda t: ((press(s + t * .004, n) - s - t * .004).dot(n) - (press(s - t * .004, n) - s + t * .004).dot(n)) / .008
    return to, (n - a * slope(a) - b * slope(b)).normalized()


def remember(p, normals):
    """Keeps the true normals of the points just added, for exact() to put on the finished mesh."""
    layer = p.bm.verts.layers.float_vector.get("true") or p.bm.verts.layers.float_vector.new("true")
    p.bm.verts.ensure_lookup_table()
    for v, n in zip(p.bm.verts[-len(normals):], normals):
        v[layer] = n


def exact(p):
    """Paint is a mirror, so its normals come from the skin, not from an average of the triangles."""
    build, turn = p._object, (AXES @ rotation(p.rot)).to_3x3()

    def made(blend):
        ob = build(blend)
        me = ob.data
        true = me.attributes["true"].data
        normals = [n.vector.copy() for n in me.corner_normals]
        for i, l in enumerate(me.loops):
            n = true[l.vertex_index].vector
            if n.length > .5:
                normals[i] = turn @ n
        me.normals_split_custom_set(normals)
        me.attributes.remove(me.attributes["true"])
        return ob

    p._object = made


def near_line(q, track, d):
    x, y = q
    for (ax, ay), (bx, by) in zip(track, track[1:]):
        dx, dy = bx - ax, by - ay
        n2 = dx * dx + dy * dy
        t = 0 if n2 < 1e-12 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / n2))
        if (ax + dx * t - x) ** 2 + (ay + dy * t - y) ** 2 < d * d:
            return True
    return False


def loft(p, rings, mat, ends=(True, True), closed=True, **kw):
    """A skin over rings of points, all the same length, each anticlockwise seen from the far end."""
    b = bmesh.new()
    vs = [[b.verts.new(q) for q in ring] for ring in rings]
    n = len(vs[0])
    for lo, hi in zip(vs, vs[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            try:
                b.faces.new([lo[i], lo[j], hi[j], hi[i]])
            except ValueError:
                pass
    if ends[0]:
        b.faces.new(vs[0][::-1])
    if ends[1]:
        b.faces.new(vs[-1])
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-6)
    return p._take(b, mat, Matrix(), **kw)


def woven(p, rows, uvs, mat, shade=None, around=False, turn=False, soft_to=85):
    """A cloth over a net of points, rows[along][across], with its own place in the weave, in metres, and how light it is at each.
    around: the last row is joined to the first, and uvs has one row more. turn: seen from the other side."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    tu, tv = p.room.tiles(mat)
    vs = [[b.verts.new(q) for q in row] for row in rows]
    tone = {}
    if shade:
        for row, k in zip(vs, shade):
            for v, s in zip(row, k):
                tone[tuple(v.co)] = (s,) * 3
    n = len(rows)
    for i in range(n if around else n - 1):
        for j in range(len(rows[0]) - 1):
            at = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)][::-1 if turn else 1]
            f_ = b.faces.new([vs[a % n][c] for a, c in at])
            for l, (a, c) in zip(f_.loops, at):
                l[uv].uv = (uvs[a][c][0] / tu, uvs[a][c][1] / tv)
    return p._take(b, mat, Matrix(), uv="keep", soft_to=soft_to, colour=(lambda c: tone.get(tuple(c), (1, 1, 1))) if shade else None)


def laid(p, outline, y, mat, tracks=(), touch=(), edge=None):
    """A level cloth, cut up so that it can be darker where something stands on it: nothing bakes a shadow for what is not in the
    lightmap. outline: (x, z) all round; tracks: lines across it that stand up a little, as (points, height); touch: (x, z, radius of
    the foot, how far the dark goes, how dark)."""
    co, edges, lift = [], [], {}

    def light(q):
        k = 1.0
        for x, z, foot, far, dark in touch:
            t = min(1, max(0, (math.hypot(q[0] - x, q[1] - z) - foot) / (far - foot)))
            k = min(k, dark + (1 - dark) * t ** .7)
        return k

    def ring(pts, high=0.0, shut=True):
        base, last = len(co), None
        for i, q in enumerate(pts):
            ok = shut is None or inside(q, outline) and not close_to(q, outline, .004) or pts is outline
            if ok:
                lift[len(co)] = high
                co.append(tuple(q))
                if last is not None:
                    edges.append((last, len(co) - 1))
            last = len(co) - 1 if ok else None
        if shut and len(co) - base == len(pts):
            edges.append((len(co) - 1, base))

    ring(outline)
    if edge:
        for i, h_ in edge.items():
            lift[i] = h_
    for pts, high in tracks:
        ring(pts, high, None)
    for x, z, foot, far, dark in touch:
        n = 8 if far < .05 else 18
        for rr in (foot, far) if far < .05 else (foot, (foot * 2 + far) / 3, far):
            ring([(x + rr * math.cos(a), z + rr * math.sin(a)) for a in [(i + .5) / n * 2 * math.pi for i in range(n)]])
    out, _, tris, came, *_ = delaunay_2d_cdt([Vector(q) for q in co], edges, [], 1, 1e-5)
    b = bmesh.new()
    vs, shade = [], {}
    for q, from_ in zip(out, came):
        v = b.verts.new((q[0], y + max((lift[i] for i in from_), default=0), q[1]))
        vs.append(v)
        shade[tuple(v.co)] = (light(q),) * 3
    for tri in tris:
        pts = [out[i] for i in tri]
        flip = (pts[1] - pts[0]).cross(pts[2] - pts[0]) > 0
        try:
            b.faces.new([vs[i] for i in (tri[::-1] if flip else tri)])
        except ValueError:
            pass
    return p._take(b, mat, Matrix(), uv_all=lambda c: (c.x, c.z), colour=lambda c: shade.get(tuple(c), (1, 1, 1)), soft_to=60)


def thin(curve, step):
    """The same curve with a point only every so often, more where it bends."""
    curve = list(curve)
    out, run = [curve[0]], 0
    for i in range(1, len(curve) - 1):
        run += (curve[i] - curve[i - 1]).length
        bend = (curve[i] - out[-1]).angle(curve[i + 1] - curve[i], 0)
        if run >= step or (bend > .16 and run > step * .3):
            out.append(curve[i])
            run = 0
    return out + [curve[-1]]


def ribbon(p, view, curve, wide, off, mat, sides=(1,)):
    """A flat strip lying along a curve on the skin: the dark behind a gap, a seal, a trim."""
    curve = thin(curve, .09)
    pts = [view.solid(view.flat(q)) for q in curve]
    rows = []
    for i, (s, n) in enumerate(pts):
        d = (curve[min(i + 1, len(pts) - 1)] - curve[max(i - 1, 0)]).normalized()
        w = n.cross(d).normalized() * wide / 2
        s = s + n * off
        rows.append((s - w, s + w, n))
    for sx in sides:
        b = bmesh.new()
        vs = [[b.verts.new(q) for q in row[:2]] for row in rows]
        for i, (lo, hi) in enumerate(zip(vs, vs[1:])):
            face = b.faces.new([lo[1], lo[0], hi[0], hi[1]])
            face.normal_update()
            if face.normal.dot(rows[i][2]) < 0:
                face.normal_flip()
        p._take(b, mat, Matrix.Diagonal((sx, 1, 1, 1)))


def door_side(z, y4, y5, y6, y7, y8, spine, top, tuck=0.0):
    """One upright section of the middle of the body."""
    return [(.70, .185, z), (.862 - tuck, .205, z), (.893 - tuck, .30, z), (.902, .43, z), (.918, y4, z), (.925, y5, z), (.912, y6, z), (.868, y7, z), (.79, y8, z),
            (.42, top - .012, (z + spine) / 2), (0, top, spine)]


BODY = Skin([
    [(0, .195, 2.24), (0, .21, 2.35), (0, .30, 2.415), (0, .43, 2.432), (0, .56, 2.43), (0, .665, 2.408), (0, .758, 2.355), (0, .818, 2.21), (0, .877, 1.96), (0, .922, 1.73), (0, .944, 1.55)],
    [(.42, .195, 2.21), (.42, .21, 2.325), (.43, .30, 2.39), (.44, .43, 2.407), (.44, .56, 2.402), (.43, .665, 2.376), (.41, .758, 2.322), (.38, .816, 2.185), (.33, .875, 1.94), (.20, .919, 1.71), (0, .949, 1.50)],
    [(.68, .195, 2.08), (.715, .215, 2.20), (.755, .30, 2.265), (.775, .43, 2.285), (.780, .56, 2.272), (.770, .665, 2.235), (.735, .758, 2.17), (.665, .824, 2.03), (.56, .878, 1.85), (.33, .925, 1.64), (0, .956, 1.40)],
    [(.76, .19, 1.86), (.845, .21, 1.93), (.885, .30, 1.965), (.900, .43, 1.98), (.905, .56, 1.97), (.900, .685, 1.945), (.874, .787, 1.895), (.815, .853, 1.81), (.715, .892, 1.70), (.40, .934, 1.50), (0, .967, 1.28)],
    [(.72, .185, 1.465), (.855, .205, 1.465), (.885, .30, 1.465), (.905, .43, 1.465), (.922, .60, 1.465), (.922, .73, 1.465), (.904, .835, 1.46), (.852, .904, 1.44), (.762, .939, 1.40), (.42, .968, 1.26), (0, .983, 1.10)],
    door_side(.95, .60, .735, .845, .926, .962, .75, 1.0),
    door_side(.10, .60, .74, .85, .935, .972, .05, 1.01),
    door_side(-.70, .61, .755, .867, .953, .990, -.70, 1.03),
    door_side(-1.31, .62, .772, .885, .972, 1.008, -1.25, 1.05),
    [(.78, .20, -1.80), (.85, .23, -1.84), (.885, .32, -1.87), (.900, .46, -1.88), (.905, .62, -1.88), (.90, .78, -1.87), (.878, .90, -1.86), (.83, .98, -1.83), (.755, 1.02, -1.78), (.42, 1.045, -1.68), (0, 1.06, -1.55)],
    [(.70, .21, -2.10), (.73, .25, -2.17), (.76, .34, -2.215), (.775, .48, -2.235), (.775, .63, -2.22), (.765, .78, -2.185), (.745, .905, -2.155), (.71, .995, -2.125), (.64, 1.035, -2.05), (.36, 1.055, -1.87), (0, 1.065, -1.65)],
    [(.42, .21, -2.22), (.42, .25, -2.32), (.43, .34, -2.375), (.44, .48, -2.395), (.44, .63, -2.375), (.435, .78, -2.34), (.43, .91, -2.315), (.42, 1.005, -2.295), (.39, 1.045, -2.22), (.22, 1.058, -2.0), (0, 1.067, -1.75)],
    [(0, .21, -2.26), (0, .25, -2.36), (0, .34, -2.415), (0, .48, -2.43), (0, .63, -2.41), (0, .78, -2.37), (0, .915, -2.345), (0, 1.012, -2.325), (0, 1.052, -2.25), (0, 1.062, -2.03), (0, 1.068, -1.82)],
])
CABIN = Skin([
    [(0, .90, 1.30), (0, 1.02, 1.03), (0, 1.17, .70), (0, 1.30, .42), (0, 1.395, .17), (0, 1.445, -.05), (0, 1.462, -.20)],
    [(.45, .90, 1.24), (.43, 1.02, .97), (.40, 1.17, .64), (.375, 1.30, .36), (.35, 1.39, .12), (.25, 1.44, -.07), (0, 1.464, -.25)],
    [(.745, .90, 1.02), (.715, 1.01, .78), (.665, 1.145, .50), (.622, 1.270, .27), (.580, 1.364, .05), (.41, 1.428, -.12), (0, 1.465, -.32)],
    [(.790, .90, .72), (.765, .995, .55), (.715, 1.12, .30), (.664, 1.248, .12), (.612, 1.355, -.04), (.43, 1.430, -.19), (0, 1.466, -.38)],
    [(.805, .90, -.25), (.785, 1.0, -.26), (.735, 1.13, -.28), (.684, 1.268, -.30), (.622, 1.374, -.32), (.43, 1.440, -.36), (0, 1.468, -.48)],
    [(.800, .90, -1.0), (.775, 1.0, -.96), (.725, 1.12, -.88), (.678, 1.248, -.82), (.612, 1.350, -.77), (.42, 1.427, -.70), (0, 1.462, -.62)],
    [(.785, .92, -1.60), (.75, 1.0, -1.48), (.70, 1.10, -1.32), (.654, 1.215, -1.17), (.588, 1.314, -1.03), (.41, 1.397, -.90), (0, 1.452, -.76)],
    [(.70, .93, -1.88), (.665, 1.01, -1.72), (.625, 1.10, -1.52), (.586, 1.205, -1.36), (.530, 1.298, -1.19), (.36, 1.385, -1.02), (0, 1.442, -.85)],
    [(.42, .94, -2.0), (.40, 1.02, -1.83), (.375, 1.11, -1.62), (.35, 1.212, -1.45), (.32, 1.305, -1.25), (.22, 1.386, -1.05), (0, 1.436, -.91)],
    [(0, .945, -2.05), (0, 1.025, -1.87), (0, 1.115, -1.66), (0, 1.22, -1.48), (0, 1.312, -1.28), (0, 1.389, -1.08), (0, 1.431, -.96)],
])
# Seen from the side a place is (z, y); a View's own first axis runs the other way.
SIDE, WING, HIP, TOP = View(BODY, (1, 0, 0)), View(BODY, (.70, .50, .50)), View(BODY, (.62, .46, -.63)), View(BODY, (0, 1, 0), (0, 0, 1))
DECK, NOSE, TAIL = View(BODY, (0, .7, -.7)), Round(BODY, 1.15, 1), Round(BODY, -1.15, -1)
GLASS_SIDE, SCREEN, BACKLIGHT = View(CABIN, (1, 0, 0)), View(CABIN, (0, .85, .53)), View(CABIN, (0, .8, -.6))
ROOF, RAIL, AHEAD, ASTERN = View(CABIN, (0, 1, 0), (0, 0, 1)), View(CABIN, (.82, .57, .02)), View(CABIN, (0, 0, 1)), View(CABIN, (0, 0, -1))


def side(pts, steps=5, view=SIDE):
    return view.on([(-z, y) for z, y in pts], steps)


def above(pts, steps=5, view=TOP):
    return view.on([(x * (1 if view.a.x > 0 else -1), z) for x, z in pts], steps)


def nose(pts, steps=5):
    return NOSE.on([NOSE.at(*q) if q[0] else (0, q[1]) for q in pts], steps)


def tail(pts, steps=5):
    return TAIL.on([TAIL.at(*q) if q[0] else (0, q[1]) for q in pts], steps)


def arch(axle, a, b, n=22, r_=.378):
    return side([(axle + r_ * math.cos(math.radians(a + (b - a) * i / n)), .345 + r_ * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)], 1)


def join(*curves):
    """Curves end to end as one outline; the ends meet, so each start after the first is dropped if it is already there."""
    out = []
    for c_ in curves:
        for k, q in enumerate(c_):
            if out and k == 0 and .04 < (q - out[-1]).length < .30:
                # Follow the skin across, not the chord.
                a, n = out[-1], int((q - out[-1]).length / .02)
                near = [BODY.tree.find_nearest(a.lerp(q, i / n))[0] for i in range(1, n)]
                out += [s for i, s in enumerate(near, 1) if (s - a.lerp(q, i / n)).length < .03]
            if not out or (q - out[-1]).length > 2e-3:
                out.append(q)
    while (out[0] - out[-1]).length < 2e-3:
        out.pop()
    return out


ease = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(max(0, min(1, (t - a) / (b - a))))
waist = lambda z: .822 - .031 * z
hem = lambda z: .405 - .022 * z
rib = lambda z: .30 + .155 * (2.25 - z) / 1.15


def press(s, n):
    """The creases: a waistline through the handles, a hollow above the sill, two ribs down the bonnet."""
    z, y, x = s.z, s.y, abs(s.x)
    if x > .6 and n.y < .75:
        fade = ease(1.80, 1.45, z) * ease(-2.05, -1.75, z)
        s = s + n * (.0085 * math.exp(-abs(y - waist(z)) / .042) * fade - .010 * math.exp(-((y - .56) / .11) ** 2) * ease(.98, .72, z) * ease(-.95, -.65, z))
        s = s + n * .006 * math.exp(-abs(y - hem(z)) / .035) * ease(1.0, .8, z) * ease(-.88, -.7, z)
    if n.y > .5 and z > .9:
        s = s + n * .0065 * math.exp(-abs(x - rib(z)) / .06) * ease(2.27, 1.95, z)
    return s


def turning(view, places, steep=.62):
    """Where the skin turns over from upright to level, at each of these places along it."""
    out = []
    for q in places:
        lo, hi = q[1], q[2]
        for _ in range(16):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if view.solid((q[0], mid))[1].y < steep else (lo, mid)
        out.append(view.solid((q[0], lo))[0])
    return out


shoulder = turning(SIDE, [(-z / 20, .72, .72 + .30 * (1 if z < 24 else .7)) for z in range(-41, 37, 3)])
lip = turning(TAIL, [(TAIL.at(x, .95)[0], .90, 1.045) for x in (.02, .15, .3, .42, .52, .60, .66)])


# The curves the panels meet at.
arch_f = lambda a, b, n=22: arch(AXLE_F, a, b, n)
arch_r = lambda a, b, n=22: arch(AXLE_R, a, b, n)
SILL = .295
cut_ = lambda c_: thin(c_, .042)  # Both panels that meet at a curve use the same points of it.


def belt_x(z):
    """How far out the doors end: a finger's breadth outside the glass."""
    z, x = min(z, .64), .80
    for _ in range(5):
        x = GLASS_SIDE.solid((-z, TOP.solid((-x, z))[0].y + .008))[0].x + .021
    return x


DOOR = .912
door_f = cut_(side([(1.022, SILL), (1.015, .45), (1.0, .62), (.988, .78), (.965, .875), (.945, .918)]) + above([(.842, .928), (belt_x(DOOR), DOOR)], 3))
door_b = cut_(side([(-.135, SILL), (-.14, .5), (-.15, .75), (-.165, .963)]))
door_r = cut_(side([(-.862, SILL), (-.875, .43), (-.925, .585), (-1.02, .705), (-1.16, .80), (-1.30, .885), (-1.395, .955), (-1.42, .992)]))
belt = lambda a, b: above([(belt_x(a + (b - a) * i / 18), a + (b - a) * i / 18) for i in range(19)], 1)
sill = lambda a, b: side([(a + (b - a) * i / 6, SILL) for i in range(7)], 1)
hood_side = cut_(above([(.745, .99), (.735, 1.40), (.712, 1.74), (.672, 1.95)]))
hood_lamp = cut_(above([(.672, 1.95), (.60, 2.12), (.492, 2.262)]))
hood_lip = cut_(above([(.492, 2.262), (.25, 2.330), (0, 2.343)]))
hood_front = hood_lamp + hood_lip[1:]
hood_back = cut_(above([(0, 1.205), (.40, 1.165), (.66, 1.045), (.745, .99)]))
lamp_tip, lamp_low = (1.745, .815), (1.950, .690)
lamp_top = cut_(join(side([lamp_tip, (1.80, .828)], 4), above([(.790, 1.858), (.672, 1.95)], 4)))
LAMP = View(BODY, (.55, .25, .80))
lamp_rear = cut_(side([lamp_low, (1.862, .742), lamp_tip]))
lamp_under = cut_(join([SIDE.solid((-lamp_low[0], lamp_low[1]))[0]], nose([(.84, .676), (.72, .666), (.60, .660), (.488, .660)])))
lamp_inner = nose([(.488, .660), (.496, .71)], 3) + [hood_lip[0]]
seam_f = cut_(arch_f(42, 42, 1)[:1] + side([(1.80, .615), (1.89, .650), lamp_low]))

boot_side = cut_(join(above([(.640, -1.775), (.655, -1.93), (.650, -2.06)]), tail([(.643, 1.005), (.640, .985), (.638, .964)], 4)))
boot_lamp = cut_(tail([(.638, .964), (.632, .90), (.622, .80)]))
boot_foot = cut_(tail([(.622, .800), (.600, .715)], 5))
boot_front = cut_(above([(0, -1.835), (.40, -1.825), (.640, -1.775)]))
boot_low = cut_(tail([(.600, .715), (.58, .705), (.30, .700), (0, .698)]))
lamp_r = tail([(.622, .800), (.70, .797)], 4) + side([(-2.10, .800), (-1.99, .822), (-1.915, .892), (-1.955, .938), (-2.07, .957)])[1:] + tail([(.72, .962), (.638, .964)], 4)
lamp_r = cut_(join(lamp_r[:5], lamp_r[5:-5], lamp_r[-5:]))
seam_r = cut_(join(side([(-1.592, .598), (-1.70, .632), (-1.85, .668), (-2.02, .690)]), tail([(.74, .700), (.600, .715)], 5)))
belt_r = cut_(above([(belt_x(-1.42), -1.42), (.72, -1.425)], 3) + above([(.72, -1.425), (.66, -1.60), (.61, -1.735), (.640, -1.775)]))


def rounded(pts, r_, n=4):
    """A polygon with its corners taken off."""
    out = []
    for i, b in enumerate(pts):
        a, b, c_ = Vector(pts[i - 1]), Vector(b), Vector(pts[(i + 1) % len(pts)])
        d0, d1 = a - b, c_ - b
        k = min(r_, d0.length * .48, d1.length * .48)
        p0, p1 = b + d0.normalized() * k, b + d1.normalized() * k
        out += [tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1) for t in [j / n for j in range(n + 1)]]
    return out


def clip(loop, a, b):
    """What is left of the line from a to b."""
    f_ = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
    out = []
    for i, q in enumerate(loop):
        q0 = loop[i - 1]
        s0, s1 = f_(q0), f_(q)
        if (s0 > 0) != (s1 > 0):
            t = s0 / (s0 - s1)
            out.append((q0[0] + (q[0] - q0[0]) * t, q0[1] + (q[1] - q0[1]) * t))
        if s1 > 0:
            out.append(q)
    return out


def inner(view, loop, d):
    """The same outline, drawn in by d."""
    return [view.solid(q)[0] for q in tidy([view.flat(q) for q in loop], .04, d)]


def walls_in(p, view, loop, deep, mat, gap=.003, sides=(1,), step=.03):
    """The sides of a pocket, seen from in front of it."""
    rim = tidy([view.flat(q) for q in loop], step, gap)[::-1]
    at = [view.solid(q) for q in rim]
    for sx in sides:
        b = bmesh.new()
        top, low = [b.verts.new(s) for s, _ in at], [b.verts.new(s - n * deep) for s, n in at]
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            b.faces.new([top[i], low[i], low[j], top[j]])
        p._take(b, mat, Matrix.Diagonal((sx, 1, 1, 1)))


def trim_on(p, view, curve, high, deep, off, mat, seg=8, sides=(1,), closed=False, taper=None):
    """A moulding with a rounded section, lying along a curve on the skin."""
    curve = list(curve) if closed else thin(curve, .055)
    n_ = len(curve)
    rings = []
    for i, q in enumerate(curve):
        s, n = view.solid(view.flat(q))
        a, c_ = (curve[i - 1], curve[(i + 1) % n_]) if closed else (curve[max(0, i - 1)], curve[min(n_ - 1, i + 1)])
        d = (c_ - a).normalized()
        w = d.cross(n).normalized()
        k = taper(i / (n_ - 1)) if taper else 1
        rings.append([s + n * (off + deep * k * math.copysign(abs(math.sin(t)) ** .7, math.sin(t))) + w * (high * k * math.copysign(abs(math.cos(t)) ** .7, math.cos(t)))
                      for t in [2 * math.pi * j / seg for j in range(seg)]])
    if closed:
        rings.append(rings[0])
    for sx in sides:
        b = bmesh.new()
        vs = [[b.verts.new(q) for q in r_] for r_ in rings]
        for lo, hi in zip(vs, vs[1:]):
            for i in range(seg):
                b.faces.new([lo[i], lo[(i + 1) % seg], hi[(i + 1) % seg], hi[i]])
        if not closed:
            b.faces.new(vs[0][::-1])
            b.faces.new(vs[-1])
        bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-6)
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        p._take(b, mat, Matrix.Diagonal((sx, 1, 1, 1)))


def pad(p, size, at, mat, rot=(0, 0, 0), square=.42, seg=16, **kw):
    """Something stuffed: a ball on its way to being a box."""
    b = bmesh.new()
    e = lambda v: math.copysign(abs(v) ** square, v)
    rows = seg // 2
    vs = [[b.verts.new((e(math.cos(t)) * e(math.sin(k)) * size[0] / 2, -e(math.cos(k)) * size[1] / 2, e(math.sin(t)) * e(math.sin(k)) * size[2] / 2))
           for t in [2 * math.pi * (i + .5) / seg for i in range(seg)]] for k in [math.pi * j / rows for j in range(1, rows)]]
    for lo, hi in zip(vs, vs[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            b.faces.new([lo[i], hi[i], hi[j], lo[j]])
    b.faces.new(vs[0])
    b.faces.new(vs[-1][::-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    return p._take(b, mat, place(at, rot), **kw)




squash = lambda v, e: math.copysign(abs(v) ** e, v)

W, D, H = 9.6, 13.2, 4.6
SKEW = .55  # The side walls are not parallel; the far end is a little narrower, as a car would like it.
TZ = 4.9
MOUTH_W, MOUTH_H = 3.05, 3.55  # Half the garage door, and its height.
side_x = lambda z: W / 2 - SKEW * z / D
lean = math.degrees(math.atan(SKEW / D))
plan = [(-side_x(0), .02), (-side_x(D), D), (side_x(D), D), (side_x(0), .02)]


def run(p, path, profile, mat, closed=False, **kw):
    """A moulding along the walls: path in (x, z) with the room on its right-hand side, profile in (out from the wall, height)."""
    n = len(path)
    rings = []
    for i, q in enumerate(path):
        q = Vector(q)
        d0 = (q - Vector(path[i - 1])).normalized() if closed or i else None
        d1 = (Vector(path[(i + 1) % n]) - q).normalized() if closed or i < n - 1 else None
        d0, d1 = d0 or d1, d1 or d0
        n0, n1 = Vector((d0.y, -d0.x)), Vector((d1.y, -d1.x))
        m_ = (n0 + n1).normalized()
        m_ = m_ / max(.3, m_.dot(n0))
        rings.append([(q.x + m_.x * o, y, q.y + m_.y * o) for o, y in profile])
    if closed:
        rings.append(rings[0])
    b = bmesh.new()
    vs = [[b.verts.new(q) for q in ring] for ring in rings]
    for lo, hi in zip(vs, vs[1:]):
        for i in range(len(profile) - 1):
            b.faces.new([lo[i], lo[i + 1], hi[i + 1], hi[i]])
    if not closed:
        for ends, a, b_ in ((vs[0], path[1], path[0]), (vs[-1], path[-2], path[-1])):
            face = b.faces.new(ends)
            face.normal_update()
            if face.normal.dot(Vector((b_[0] - a[0], 0, b_[1] - a[1]))) < 0:
                face.normal_flip()
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    return p._take(b, mat, Matrix(), **kw)


# The floor: a field of slabs, no two cut from the same place, a pale band round it, and a wheel of two marbles under the table.
MZ, SLAB, FIELD = 5.0, .95, .62
luck = random.Random(7)
fl = r.part("floor", solid=True)
fl.box((W + 1, .16, D + 1), (0, -.087, D / 2), "panel_dark", bevel=0)  # just under the stones: it is what one sees in the joints
inset = lambda d: [(-side_x(0) + d, d + .02), (-side_x(D) + d, D - d), (side_x(D) - d, D - d), (side_x(0) - d, d + .02)]


def within(loop, frame_):
    """What is left of a slab inside a four-sided frame, given as going round with the inside on its right."""
    for a, b_ in zip(frame_, frame_[1:] + frame_[:1]):
        loop = clip(loop, b_, a)
        if len(loop) < 3:
            return []
    return loop


def under_guest(c):
    """How dark the floor is there, for the car that stands on it: nothing bakes a shadow for what can move."""
    dx, dz = max(0, abs(c.x) - .62), max(0, abs(c.z - ZC) - 2.0)
    return .10 + .90 * min(1, math.hypot(dx, dz) / .62) ** 1.2


def slab(loop, mat, tint=None, fine=1):
    """One stone, cut from somewhere of its own in the block, and turned some way of its own."""
    ox, oz, turn_, k = luck.uniform(0, 9), luck.uniform(0, 9), luck.randrange(4) * math.pi / 2 + luck.uniform(-.1, .1), luck.uniform(.74, 1.16) if tint is None else tint
    lay = lambda c: (ox + c.x * math.cos(turn_) - c.z * math.sin(turn_), oz + c.x * math.sin(turn_) + c.z * math.cos(turn_))
    colour = lambda c: (k * under_guest(c),) * 3
    if fine > 1:
        x0, x1, z0, z1 = min(q[0] for q in loop), max(q[0] for q in loop), min(q[1] for q in loop), max(q[1] for q in loop)
        fl.sheet(lambda u, v: (x0 + (x1 - x0) * u, 0, z0 + (z1 - z0) * v), fine, fine, mat, uv_all=lay, colour=colour)
        return
    if sum(a[0] * b_[1] - b_[0] * a[1] for a, b_ in zip(loop, loop[1:] + loop[:1])) > 0:
        loop = loop[::-1]
    fl.mesh([(x, 0, z) for x, z in loop], [range(len(loop))], mat, closed=False, uv_all=lay, colour=colour)


field = inset(FIELD)
for i in range(-5, 5):
    for j in range(-6, 10):
        x0, z0 = i * SLAB, MZ + j * SLAB
        if -2 <= i < 2 and -2 <= j < 2:
            continue
        x1, z1, x0, z0 = x0 + SLAB - .002, z0 + SLAB - .002, x0 + .002, z0 + .002  # a joint as wide as a coin is thick
        whole = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
        left_ = within(whole, field)
        if len(left_) > 2 and abs(area2(left_)) > 1e-3:
            near_ = abs(x0 + SLAB / 2) < 1.5 and abs(z0 + SLAB / 2 - ZC) < 3.1
            slab(left_ if not near_ else whole, "floor_marble", fine=5 if near_ else 1)
# The band, in lengths, and the dark edge beyond it, which goes under the skirting.
for d0, d1, mat, long_ in ((FIELD - .035, FIELD - .20, "floor_pale", 1.2), (FIELD - .20, -.12, "floor_marble", 1.7)):
    a, b_ = inset(d0), inset(d1)
    for k in range(4):
        (ax, az), (bx, bz), (cx, cz), (dx, dz) = a[k], a[(k + 1) % 4], b_[(k + 1) % 4], b_[k]
        n = round(math.dist(a[k], a[(k + 1) % 4]) / long_)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            slab([(ax + (bx - ax) * t0, az + (bz - az) * t0), (ax + (bx - ax) * t1, az + (bz - az) * t1), (dx + (cx - dx) * t1, dz + (cz - dz) * t1), (dx + (cx - dx) * t0, dz + (cz - dz) * t0)], mat, luck.uniform(.48, .60) if mat == "floor_marble" else None)
run(fl, inset(FIELD - .035), [(0, -.004), (.035, -.004), (.033, .004), (.002, .004), (0, -.004)], "brass", closed=True)
# The wheel. Between it and the slabs, four corners.
ROUND = 1.80
at_round = lambda rr, t: (rr * math.sin(t), MZ + rr * math.cos(t))
for q in range(4):
    arc = [q * math.pi / 2 + math.pi / 2 * k / 14 for k in range(15)]
    sx, sz = (1 if q in (0, 1) else -1), (1 if q in (0, 3) else -1)
    corner_ = (sx * 2 * SLAB, MZ + sz * 2 * SLAB)
    ends_ = [(0 if q in (0, 2) else sx * 2 * SLAB, MZ + (sz * 2 * SLAB if q in (0, 2) else 0)), (sx * 2 * SLAB if q in (0, 2) else 0, MZ + (0 if q in (0, 2) else sz * 2 * SLAB))]
    pts_ = [ends_[0]] + [at_round(ROUND, t) for t in arc] + [ends_[1]]
    ox = luck.uniform(0, 9)
    for a, b_ in zip(pts_, pts_[1:]):
        fl.mesh([(x, 0, z) for x, z in (corner_, b_, a)], [range(3)], "floor_marble", closed=False, uv_all=lambda c, ox=ox: (c.z + ox, c.x), colour=lambda c: (.95,) * 3)
for k in range(16):
    t0, t1 = [(k + d) / 16 * 2 * math.pi for d in (0, 1)]
    bend_ = [t0 + (t1 - t0) * i / 4 for i in range(5)]
    slab([(0, MZ)] + [at_round(1.62, t) for t in bend_], "floor_marble", .52 if k % 2 else None)
    slab([at_round(1.62, t) for t in bend_] + [at_round(ROUND, t) for t in bend_[::-1]], "floor_pale", 1)
for a, b_ in ((1.635, 1.605), (1.815, 1.785)):
    fl.lathe([(a, -.004), (a - .002, .0045), (b_ + .002, .0045), (b_, -.004), (a, -.004)], (0, 0, MZ), "brass", 80, caps=False)
r.wall_with_door(W, H, "panel")
walls = r.part("walls", solid=True)
for s in (-1, 1):
    walls.box((.2, H + .03, D + .4), (s * (W / 2 - SKEW / 2 + .1), H / 2 + .015, D / 2 + .1), "panel", (0, -s * lean, 0), bevel=0)
    walls.box((side_x(D) - MOUTH_W + .1, H, .2), (s * (MOUTH_W + side_x(D) + .1) / 2, H / 2, D + .1), "panel", bevel=0)
walls.box((2 * MOUTH_W, H - MOUTH_H, .2), (0, (H + MOUTH_H) / 2, D + .1), "panel", bevel=0)

# The way the guest came in: a roller door, drawn down behind it.
sh = r.part("shutter", solid=True)
SLAT = .0915
slat = []
for i in range(39):
    y = .075 + i * SLAT
    slat += [(y, 0), (y + .008, -.012), (y + .035, -.020), (y + .062, -.019), (y + .080, -.010), (y + .0865, .0)]
slat = [(y, z) for y, z in slat if y < MOUTH_H + .06]
sh.sheet(lambda u, v: (MOUTH_W * (2 * u - 1), slat[round(v * (len(slat) - 1))][0], D + .09 + slat[round(v * (len(slat) - 1))][1]), 1, len(slat) - 1, "shutter")
sh.box((2 * MOUTH_W - .02, .075, .05), (0, .042, D + .085), "brass_dull", bevel=.008)
sh.box((2 * MOUTH_W - .03, .012, .04), (0, .004, D + .085), "ink", bevel=0)
for x in (-1.2, 1.2):
    sh.tube([(x - .09, .05, D + .055), (x - .09, .055, D + .015), (x + .09, .055, D + .015), (x + .09, .05, D + .055)], .008, "chrome", seg=8)
for s in (-1, 1):
    # A channel each side for it to run in, bolted to the wall, with a mouth to guide it.
    sh.box((.10, MOUTH_H, .014), (s * (MOUTH_W + .035), MOUTH_H / 2, D - .007), "alloy_dark", bevel=.003)
    sh.box((.014, MOUTH_H, .12), (s * (MOUTH_W - .008), MOUTH_H / 2, D + .046), "alloy_dark", bevel=.003)
    for k in range(5):
        sh.lathe([(.013, 0), (.012, .005), (.0, .008)], (s * (MOUTH_W + .055), .35 + .75 * k, D - .014), "chrome", 6, (-90, 0, 0), caps=False)
sh.box((2 * MOUTH_W + .4, MOUTH_H + .3, .06), (0, MOUTH_H / 2, D + .24), "panel_dark", bevel=0)
hood_ = [(D + .02, 3.52), (D - .20, 3.52), (D - .27, 3.60), (D - .29, 3.74), (D - .25, 3.88), (D - .16, 3.95), (D + .02, 3.95)]
loft(sh, [[(x, y, z) for z, y in hood_] for x in (-MOUTH_W - .1, MOUTH_W + .1)], "shutter")
for x in (-MOUTH_W - .1, -1.0, 1.0, MOUTH_W + .1):
    sh.box((.03, .47, .315), (x, 3.735, D - .1465), "alloy_dark", bevel=.004)

# Ceiling: a flat border, a cove with a brass bead, and a shallow vault with the chandelier in the middle of it.
cl = r.part("ceiling")
mid = Vector((0, D / 2 + .05))
ring_at = lambda k, y: [(mid.x + (x - mid.x) * k * (1 if k < .99 else 1.03), y, mid.y + (z - mid.y) * (1 - (1 - k) * .72) * (1 if k < .99 else 1.03)) for x, z in plan]
steps_ = [(1.0, H), (.76, H), (.75, H - .03), (.735, H - .03), (.725, H + .02), (.71, H + .16), (.67, H + .27), (.60, H + .32), (.40, H + .40), (.20, H + .44)]
tops = [ring_at(k, y) for k, y in steps_]


def between(lo, hi, mat, cut=8):
    b = bmesh.new()
    for i in range(4):
        j = (i + 1) % 4
        a, c_, d, e = (Vector(q) for q in (lo[i], lo[j], hi[j], hi[i]))
        n = cut if i in (0, 2) else cut // 2
        row0 = [b.verts.new(a.lerp(c_, k / n)) for k in range(n + 1)]
        row1 = [b.verts.new(e.lerp(d, k / n)) for k in range(n + 1)]
        for k in range(n):
            b.faces.new([row0[k], row1[k], row1[k + 1], row0[k + 1]])
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    b.normal_update()
    cl._take(b, mat, Matrix())


for i in range(len(tops) - 1):
    between(tops[i], tops[i + 1], "brass_dull" if i in (1, 2, 3) else "ceiling" if i < 7 else "ceiling_field")
b = bmesh.new()
b.faces.new([b.verts.new(q) for q in tops[-1][::-1]])
cl._take(b, "ceiling_field", Matrix())
run(cl, [(q[0], q[2]) for q in tops[7]], [(-.045, H + .335), (-.040, H + .300), (-.012, H + .282), (.020, H + .290), (.036, H + .312), (.052, H + .345)], "ceiling", closed=True)
run(cl, [(q[0], q[2]) for q in ring_at(.575, 0)], [(-.014, H + .345), (-.008, H + .322), (.010, H + .322), (.016, H + .350)], "brass_dull", closed=True)
# A rose of plaster, for the chandelier to come out of.
ROSE = (0, H + .437, TZ - .1)
cl.lathe([(.690, .004), (.700, -.012), (.730, -.016), (.760, -.026), (.790, -.018), (.800, .004), (.690, .004)], ROSE, "ceiling", 56, caps=False)
cl.lathe([(.112, .004), (.120, -.034), (.225, -.030), (.236, -.036), (.262, -.044), (.290, -.030), (.300, .004), (.112, .004)], ROSE, "ceiling", 40, caps=False)
for k in range(16):
    # Leaves, turned over at the tip.
    m = place(ROSE, (0, 360 / 16 * (k + .5), 0))
    leaf_ = [(.27, .034, -.022), (.36, .060, -.030), (.46, .073, -.036), (.55, .064, -.045), (.61, .043, -.057), (.645, .021, -.066), (.660, .002, -.070)]
    for s in (-1, 1):
        # Both halves the way round that faces down; a groove along the middle, and the edge curled up.
        cl.sheet(lambda u, v, s=s: (lambda q, u: m @ Vector((s * q[1] * u, q[2] * (1 - .55 * u * u) + .009 * (1 - min(1, u * 2)), q[0])))(leaf_[round(v * 6)], 1 - u if s > 0 else u), 2, 6, "ceiling", both=False, soft_to=60)
cl.box((W + 1, .1, D + 1.2), (0, H + .62, D / 2), "panel_dark", bevel=0)
for s in (-1, 1):
    cl.box((.9, .555, D + 1.0), (s * (W / 2 + .1), H + .2975, D / 2), "panel_dark", bevel=0)
    cl.box((W - .7, .555, .97), (0, H + .3025, D / 2 + s * (D / 2 + .05)), "panel_dark", bevel=0)

# Panelling. Skirting, a rail at the height of a chair, a cornice; and arches walking towards the guest, each a
# little taller than the last.
trim = r.part("panelling")
JAMB = 1.06
round_wall = [(JAMB, .02), (side_x(0), .02), (side_x(D), D), (MOUTH_W + .10, D)]
SKIRT = [(.030, 0), (.030, .128), (.0285, .1335), (.0245, .1355), (.0245, .1395), (.0275, .1425), (.0285, .1475), (.0265, .1530), (.0215, .1560), (.0165, .1620), (.0140, .1700), (.0130, .1790), (.0095, .1850), (-.01, .185)]
RAIL_ = [(-.01, .915), (.006, .9155), (.010, .9185), (.0115, .9235), (.0125, .9330), (.0160, .9425), (.0220, .9490), (.0270, .9515), (.0270, .9545), (.0315, .9570), (.0345, .9620), (.0350, .9675), (.0330, .9730), (.0285, .9765), (.0225, .9780), (.0225, .9805), (.0180, .9850), (.0100, .9880), (-.01, .989)]
CORNICE = [(-.01, H - .275), (.010, H - .275), (.0145, H - .272), (.0165, H - .266), (.0165, H - .260), (.0145, H - .254), (.012, H - .250), (.012, H - .20), (.0135, H - .182), (.0190, H - .168), (.0290, H - .158), (.0360, H - .155), (.0360, H - .150), (.0400, H - .149), (.0420, H - .135),
           (.0480, H - .112), (.0600, H - .088), (.0760, H - .070), (.0920, H - .060), (.0920, H - .055), (.0990, H - .052), (.1070, H - .042), (.1110, H - .028), (.1110, H + .005)]
for s in (-1, 1):
    path = [(s * x, z) for x, z in round_wall]
    path = path[::-1] if s > 0 else path
    run(trim, path, SKIRT, "panel_dark")
    run(trim, path, RAIL_, "brass_dull")
run(trim, plan, CORNICE, "ceiling", closed=True)
# A row of small blocks under the cornice, as there is on anything that wishes to be taken for a temple.
for k in range(4):
    a, b_ = Vector(plan[k]), Vector(plan[(k + 1) % 4])
    d = b_ - a
    n = int((d.length - .30) / .31)
    turn_, out = -math.degrees(math.atan2(d.y, d.x)), Vector((d.y, -d.x)).normalized()
    for i in range(n + 1):
        q = a + d * ((.15 + (d.length - .30) * i / n) / d.length) + out * .042
        m = place((q.x, H - .196, q.y), (0, turn_, 0))
        a_, b2, c_, d_, e_, g_, h_, i_ = [m @ Vector((x, y, z)) for z in (-.030, .030) for x, y in ((-.075, -.028), (.075, -.028), (.075, .028), (-.075, .028))]
        front = (e_, g_, h_, i_) if out.dot(Vector((m[0][2], m[2][2]))) > 0 else (a_, b2, c_, d_)
        for quad in (front, (a_, b2, g_, e_), (b2, c_, h_, g_), (a_, e_, i_, d_)):  # its back and its top are in the plaster
            away = sum(quad, Vector()) / 4 - m.translation
            trim.mesh(quad if (quad[1] - quad[0]).cross(quad[2] - quad[0]).dot(away) > 0 else quad[::-1], [range(4)], "ceiling", closed=False)


def on_wall(s, z):
    """The frame of a place on a side wall: x along it, y up, z out into the room."""
    return place((s * side_x(z), 0, z), (0, -s * (90 + lean), 0))


def framed(m, w, y0, y1, arched, field="panel_rich"):
    """A moulding round a raised field."""
    top_ = [(-w * math.cos(a), y1 - w + w * math.sin(a)) for a in [math.pi * k / 21 for k in range(22)]] if arched else [(-w, y1), (w, y1)]
    outline = [(-w, y0)] + top_ + [(w, y0)]
    q = lambda x, y, z: m @ Vector((x, y, z))
    n = len(outline)
    prof = [(.0, -.004), (.0025, .0110), (.0090, .0150), (.0150, .0110), (.0165, .0070), (.0275, .0055), (.0300, -.004)]  # a round, a fillet and a hollow
    rings = []
    for i, p_ in enumerate(outline):
        a, b_, c_ = Vector(outline[i - 1]), Vector(p_), Vector(outline[(i + 1) % n])
        d0, d1 = (b_ - a).normalized(), (c_ - b_).normalized()
        n0, n1 = Vector((d0.y, -d0.x)), Vector((d1.y, -d1.x))
        w_ = (n0 + n1).normalized()
        w_ = w_ / max(.4, w_.dot(n0))
        rings.append([q(b_.x + w_.x * o, b_.y + w_.y * o, z) for o, z in prof])
    b = bmesh.new()
    vs = [[b.verts.new(v) for v in ring] for ring in rings]
    for i in range(n):
        for k in range(len(prof) - 1):
            b.faces.new([vs[i][k], vs[i][k + 1], vs[(i + 1) % n][k + 1], vs[(i + 1) % n][k]])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if sum((f_.normal.dot(m.to_3x3() @ Vector((0, 0, 1)))) for f_ in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    trim._take(b, "brass", Matrix())
    inner_ = []
    cx, cy = 0, (y0 + y1) / 2
    for i, p_ in enumerate(outline):
        a, b_, c_ = Vector(outline[i - 1]), Vector(p_), Vector(outline[(i + 1) % n])
        d0, d1 = (b_ - a).normalized(), (c_ - b_).normalized()
        n0, n1 = Vector((d0.y, -d0.x)), Vector((d1.y, -d1.x))
        w_ = (n0 + n1).normalized()
        w_ = w_ / max(.4, w_.dot(n0))
        inner_.append((b_, w_))
    b = bmesh.new()
    # Cut down all round as a joiner does it: a long bevel, and a small step up to the field.
    loops = [[b.verts.new(q(b_.x + w_.x * o, b_.y + w_.y * o, z)) for b_, w_ in inner_] for o, z in ((.066, -.002), (.118, .0065), (.1195, .0105))]
    for lo, hi in zip(loops, loops[1:]):
        for i in range(n):
            b.faces.new([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]])
    b.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if sum(f_.calc_area() * (f_.normal.dot(m.to_3x3() @ Vector((0, 0, 1)))) for f_ in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    trim._take(b, field, Matrix())


for s in (-1, 1):
    front = place((s * 2.93, 0, 0.02), (0, 0, 0))
    framed(front, 1.0, 1.12, 3.55, True)
    framed(front, 1.0, .29, .82, False)
    for i in range(5):
        z = 1.5 + i * 2.45
        m = on_wall(s, z)
        framed(m, 1.0, 1.12, 2.82 + .13 * i + .25, True)
        framed(m, 1.0, .29, .82, False)
        lampz = z + 1.225
        if i < 4:
            # A sconce: a back plate, an arm that comes out and up, a pan, and a bowl of alabaster lit from inside.
            m = on_wall(s, lampz)
            q = lambda x, y, z_: tuple(m @ Vector((x, y, z_)))
            tilt = (90, -s * (90 + lean), 0)
            trim.lathe([(.055, 0), (.0545, .008), (.046, .0095), (.036, .0165), (.020, .0195), (0, .030)], q(0, 1.86, -.002), "brass", 18, tilt, caps=False, scale=(1, 1, 1.7))
            trim.curve([q(0, 1.845, .022), q(0, 1.806, .040), q(0, 1.797, .085), q(0, 1.826, .130), q(0, 1.895, .150)], [.013, .0095, .0085, .0085, .0100], "brass", seg=6, steps=3)
            trim.lathe([(0, -.026), (.0095, -.019), (.006, -.011), (.0165, -.003), (.0140, .007), (.036, .014), (.0655, .040), (.056, .0405)], q(0, 1.895, .150), "brass", 16, caps=False)
            trim.lathe([(.050, .034), (.0820, .061), (.104, .101), (.1195, .1525), (.1150, .1515), (.094, .092), (0, .050)], q(0, 1.895, .150), "alabaster", 20, caps=False)
            trim.lathe([(.016, .046), (.020, .062), (.028, .085), (.020, .112), (0, .120)], q(0, 1.895, .150), "bulb_warm", 8, caps=False)
            r.light(q(0, 2.22, .30), "#ffd2a0", 2.3, 7)

# The family, oldest by the door. They hang in the arches, a wall each by turns, and all look towards the guest.
family = r.part("family", lm=2)
ART = (1.50, .95)


# The rows of ornament on the sheet of gilding, as fractions from its foot: see make_textures.py. And the section of a frame, from the
# picture out: (out, height), and which row lies between this place and the next.
ROWS = dict(leaf=(.875, 1), egg=(.75, .875), bead=(.6875, .75), plain=(.5625, .6875), dirty=(.5, .5625))
SECTION = [((0, .004), "plain"), ((0, .0195), "bead"), ((.0030, .0250), "bead"), ((.0076, .0250), "bead"), ((.0106, .0195), "plain"),
           ((.0220, .0205), "plain"), ((.0340, .0260), "plain"), ((.0440, .0355), "plain"), ((.0510, .0490), "plain"), ((.0545, .0500), "leaf"), ((.0600, .0595), "leaf"), ((.0702, .0630), "leaf"),
           ((.0804, .0595), "leaf"), ((.0850, .0500), "plain"), ((.0890, .0490), "egg"), ((.0965, .0450), "egg"), ((.1020, .0360), "dirty"), ((.1045, .0290), "plain"), ((.1100, .0290), "plain"), ((.1100, 0), None)]


def in_gilt(p, m, turn, w, h_, light=True):
    """A frame as deep as a hand is wide, carved and gilded: beads along the picture, a hollow, a bound torus of laurel, egg and dart
    going back to the wall, a flower over each mitre, a name plate, and a lamp to see it by."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    corner = [(-1, 1), (-1, -1), (1, -1), (1, 1)]
    vs = [[b.verts.new(m @ Vector((sx * (w / 2 + o), sy * (h_ / 2 + o), z))) for (o, z), _ in SECTION] for sx, sy in corner]
    across, k = [], 0
    while k < len(SECTION) - 1:  # how far across its row each strip begins and ends
        e = k
        while SECTION[e][1] == SECTION[k][1]:
            e += 1
        far = [0]
        for i in range(k, e):
            far.append(far[-1] + math.dist(SECTION[i][0], SECTION[i + 1][0]))
        lo, hi = ROWS[SECTION[k][1]]
        across += [(lo + .004 + (hi - lo - .008) * far[i] / far[-1], lo + .004 + (hi - lo - .008) * far[i + 1] / far[-1]) for i in range(e - k)]
        k = e
    for c in range(4):
        long_ = h_ if c % 2 == 0 else w
        for k, (v0, v1) in enumerate(across):
            f_ = b.faces.new([vs[c][k], vs[(c + 1) % 4][k], vs[(c + 1) % 4][k + 1], vs[c][k + 1]])
            for l, (s, i, v) in zip(f_.loops, ((-1, k, v0), (1, k, v0), (1, k + 1, v1), (-1, k + 1, v1))):
                l[uv].uv = (s * (long_ / 2 + SECTION[i][0][0]) / .32, v)
    b.normal_update()
    if sum((f_.normal.dot(m.to_3x3() @ Vector((0, 0, 1)))) * f_.calc_area() for f_ in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "gilt", Matrix(), uv="keep", soft_to=50)
    p.box((w + .1, h_ + .1, .008), tuple(m @ Vector((0, 0, .004))), "ink", (0, turn, 0), bevel=0)
    for sx, sy in corner:
        # Eight petals: out to the tip of each and in again between, high in the middle, down over the moulding at the edge.
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        rings = [[(rr * (1 if i % 2 else dip) * math.cos(a), rr * (1 if i % 2 else dip) * math.sin(a), z) for a in [i / 16 * 2 * math.pi for i in range(16)]] for rr, dip, z in ((1.0, .80, .030), (.95, .84, .0585), (.52, .92, .0735))] + [[(0, 0, .0775)]]
        made = [[(b.verts.new(m @ Vector((sx * (w / 2 + .054) + x * .066, sy * (h_ / 2 + .054) + y * .066, z))), (.25 + x * .244, .25 + y * .244)) for x, y, z in ring] for ring in rings]
        for lo, hi in zip(made, made[1:]):
            for i in range(16):
                j = (i + 1) % 16
                quad = [lo[i], lo[j], hi[j], hi[i]] if len(hi) > 1 else [lo[i], lo[j], hi[0]]
                f_ = b.faces.new([v for v, _ in quad])
                for l, (_, at_) in zip(f_.loops, quad):
                    l[uv].uv = at_
        b.normal_update()
        if sum(f_.normal.dot(m.to_3x3() @ Vector((0, 0, 1))) for f_ in b.faces) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "gilt", Matrix(), uv="keep", soft_to=50)
    # The plate sits in the hollow, over two pins.
    p.box((.20, .026, .012), tuple(m @ Vector((0, -h_ / 2 - .032, .0300))), "brass", (-24, turn, 0), bevel=.002)
    for s in (-1, 1):
        p.lathe([(.0035, 0), (0, .0022)], tuple(m @ Vector((s * .090, -h_ / 2 - .0296, .0352))), "brass", 6, (66, turn, 0), caps=False)
    if light:
        top_ = h_ / 2 + .11
        for sx in (-.16, .16):
            p.curve([tuple(m @ Vector(q)) for q in ((sx, top_ - .02, .03), (sx, top_ + .07, .07), (sx, top_ + .10, .17), (sx, top_ + .07, .235))], .006, "brass", seg=6, steps=1)
        p.tube([tuple(m @ Vector((x, top_ + .065, .245))) for x in (-.31, .31)], .020, "brass", seg=10)
        p.box((.58, .006, .020), tuple(m @ Vector((0, top_ + .046, .238))), "bulb_warm", (0, turn, 0), bevel=0)


for n in range(8):
    s, i = (1, -1)[n % 2], n // 2
    turn = -s * (90 + lean)
    m = on_wall(s, 1.5 + i * 2.45) @ Matrix.Translation((0, 2.0 + .06 * i, .011))
    in_gilt(family, m, turn, *ART)
    family.card(*ART, tuple(m @ Vector((0, 0, .012))), "family_a" if n < 6 else "family_b", (0, turn, 0),
                uv_box=(n % 2 / 2 + .002, 1 - (n // 2 + 1) / 3 + .003, n % 2 / 2 + .498, 1 - n // 2 / 3 - .003) if n < 6 else (.004, 1 - (n - 5) / 3 + .003, .996, 1 - (n - 6) / 3 - .003))
    r.light(tuple(m @ Vector((0, .72, .40))), "#ffd9a0", .55, 3)

for n, colour in enumerate(("gold", "pale blue", "cream", "tan", "green", "red", "slate", "silver")):
    s, i = (1, -1)[n % 2], n // 2
    m = on_wall(s, 1.5 + i * 2.45) @ Matrix.Translation((0, 2.0 + .06 * i, .023))
    r.spot("art", tuple(m.translation), (0, -s * (90 + lean), 0), name=f"family {n + 1}", size=list(ART), framed=False, title=f"Family portrait in {colour}")
# Three panels have nothing in them yet.
r.spot("art", (2.93, 2.15, .03), (0, 0, 0), name="by the door", size=[.9, 1.2])
for s in (-1, 1):
    r.spot("art", tuple(on_wall(s, 1.5 + 4 * 2.45) @ Vector((0, 2.15, .01))), (0, -s * (90 + lean), 0), name="behind the car " + ("left" if s < 0 else "right"), size=[.9, 1.2])

# And the next one, who is not to be seen yet. The sheet has slipped a little, and it is a very dry sheet.
HEIR = (-2.93, 2.12, .032)
heir = r.part("heir", HEIR, lm=0, touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
in_gilt(heir, Matrix(), 0, 1.14, .70, light=False)
heir.card(1.14, .70, (0, 0, .018), "family_b", uv_box=(.004, .003, .996, 1 / 3 - .003))


FELL = json.loads((pathlib.Path(__file__).with_suffix("") / "dust_sheet.json").read_text(encoding="utf-8"))  # see make_dust_sheet.py
NC, NR = FELL["cols"], FELL["rows"]
fell = lambda key, n, i, j: Vector(FELL[key][(i * NR + j) * n:][:n])


def lies_at(key, n, u, v):
    """The sheet between the places that were kept of it, u and v counted in those."""
    i, j = min(int(u), NC - 2), min(int(v), NR - 2)
    s, t = u - i, v - j
    return (fell(key, n, i, j) * (1 - s) + fell(key, n, i + 1, j) * s) * (1 - t) + (fell(key, n, i, j + 1) * (1 - s) + fell(key, n, i + 1, j + 1) * s) * t


def dust_sheet(p):
    """Heavy cotton. A hem an inch deep down both sides and along the foot: turned over twice, so that it stands up a little, with its
    stitches drawn in along the inside, and as thick at the edge as cloth folded three times is."""
    hem = [(0, 0, .84), (.10, .0016, 1), (.66, .0017, 1), (.76, .0003, .60), (.86, .0014, .94), (1, 0, .82)]  # in from the edge, how high, how light
    tu, tv = p.room.tiles("dust_linen")
    b, tone = bmesh.new(), {}
    uv = b.loops.layers.uv.new("UVMap")
    cols = [(u, h_, k) for u, h_, k in hem] + [(u, 0, 1) for u in range(2, NC - 2)] + [(NC - 1 - u, h_, k) for u, h_, k in hem[::-1]]
    rows = [(v, 0, 1) for v in range(NR - 2)] + [(NR - 1 - v, h_, k) for v, h_, k in hem[::-1]]

    def spot(u, v, h_, k):
        n = lies_at("faces", 3, u, v).normalized()
        w = b.verts.new(lies_at("at", 3, u, v) / 1e4 + n * h_)
        tone[tuple(w.co)] = (k,) * 3
        q = lies_at("weave", 2, u, v) / 1e4
        return w, (q.x / tu, q.y / tv)

    def skin(net, lo, hi):
        for i in range(len(net) - 1):
            for j in range(len(net[0]) - 1):
                at = [net[i][j], net[i][j + 1], net[i + 1][j + 1], net[i + 1][j]]
                f_ = b.faces.new([w for w, _ in at])
                for l, (_, q) in zip(f_.loops, at):
                    l[uv].uv = q

    net = [[spot(u, v, max(h_, g_), min(k, l_)) for v, g_, l_ in rows] for u, h_, k in cols]
    skin(net, 0, 0)
    # The edge, and the back of the hem: down the one side, along the foot and up the other.
    round_ = [(0, j) for j in range(len(rows))] + [(i, len(rows) - 1) for i in range(1, len(cols))] + [(len(cols) - 1, j) for j in range(len(rows) - 2, -1, -1)]
    back = []
    for i, j in round_:
        u, v = cols[i][0], rows[j][0]
        iu, iv = min(max(u, 1), NC - 2), min(v, NR - 2)
        back.append([spot(iu, iv, -.0003, .7), spot(u + (iu - u) * .12, v + (iv - v) * .12, -.0028, .85), net[i][j]])
    skin(back, 0, 0)
    p._take(b, "dust_linen", Matrix(), uv="keep", soft_to=70, colour=lambda c: tone.get(tuple(c), (1, 1, 1)))


dust_sheet(r.part("dust_sheet", HEIR, smooth_angle=60, lm=1.5, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35), burn=dict(takes=11, burnt="dust_sheet_ash", flame=1.2)))
f.ash(r, (HEIR[0] + .05, 0, .40), .27, 12, name="dust_sheet_ash", wood=False)
gone = r.parts[-1]
# One corner is still up there, over the frame, as it lay, charred along where it burnt off.
left_ = [i for i in range(1, NC - 1) if .26 < fell("at", 3, i, 0).x / 1e4 < .67]
rag = []
for n, i in enumerate(left_):
    burnt_ = (.040 + .200 * (n / (len(left_) - 1)) ** 1.8) * (1 + .20 * math.sin(n * 2.3) + .12 * math.sin(n * 5.1))  # how much of it hangs there yet
    long_ = next((k / 8 for k in range(1, 8 * (NR - 1)) if fell("at", 3, i, 0).y / 1e4 - lies_at("at", 3, i, k / 8).y / 1e4 > burnt_), NR - 1)
    rag.append([lies_at("at", 3, i, long_ * t) / 1e4 + HEIR_ - Vector(gone.at) + lies_at("faces", 3, i, long_ * t).normalized() * (.006 * t ** 4 * math.sin(n * 1.9)) for HEIR_ in (Vector(HEIR),) for t in (0, .3, .55, .75, .9, 1)])
tone = {tuple(Vector(q)): t for row in rag for q, t in zip(row, (0, .1, .3, .6, .9, 1))}
for flip in (0, 1):
    b = bmesh.new()
    vs = [[b.verts.new(q - Vector((0, 0, .0012 * flip))) for q in row] for row in rag]
    for lo, hi in zip(vs, vs[1:]):
        for j in range(5):
            b.faces.new([lo[j], lo[j + 1], hi[j + 1], hi[j]][::-1 if flip else 1])
    shade_ = {tuple(v.co): t for row in vs for v, t in zip(row, (0, .1, .3, .6, .9, 1))}
    gone._take(b, "cinder", Matrix(), soft_to=70, colour=lambda c: mix("#a39a88", "#0f0d0c", min(1, shade_.get(tuple(c), 1) * 1.15)))

# Curtains either side of the garage door, on rings, on a pole.
drape = r.part("drapes", smooth_angle=85)
POLE = (4.17, D - .42)
drape.tube([(-4.02, *POLE), (4.02, *POLE)], .022, "brass", seg=14)
for s in (-1, 1):
    drape.lathe([(.022, 0), (.030, .008), (.024, .020), (.040, .042), (.044, .062), (.030, .088), (0, .096)], (s * 4.02, *POLE), "brass", 18, (0, 0, -90 * s), caps=False)
    for x in (2.18, 3.98):
        drape.curve([(s * x, POLE[0] - .10, D - .002), (s * x, POLE[0] - .085, D - .20), (s * x, POLE[0] - .03, POLE[1])], .010, "brass", seg=8, steps=4)
        drape.lathe([(.035, 0), (.033, .008), (.012, .014)], (s * x, POLE[0] - .10, D), "brass", 16, (-90, 0, 0), caps=False)

    def cloth_(u, v, back=0.0, s=s):
        # Pinched at the top, full at the foot, and held in at the waist by a cord.
        tie = math.exp(-((v - .30) / .11) ** 2)
        hold = .16 * math.exp(-((v - .30) / .20) ** 2)
        x = 2.28 + 1.58 * (u * (1 - .55 * tie) + .55 * tie * .93)
        deep = .064 * (1 - .55 * tie)
        z = POLE[1] - .002 + deep * math.sin(u * 11 * 2 * math.pi) * (.75 + .25 * v) + .03 * (1 - v) * math.sin(u * 23 + 1)
        return (s * x, .012 + (POLE[0] - .062) * v + .02 * abs(math.sin(u * 11 * math.pi)) * (v > .99), z + hold * .3 + back)

    cols, tiers = 66, [0, .13, .21, .27, .32, .375, .43, .49, .56, .67, 1]
    drape.sheet(lambda u, v, s=s: cloth_(u if s > 0 else 1 - u, tiers[round(v * 10)]), cols, 10, "drape")
    for k in range(11):
        u = (k + .25) / 11
        x, y, z = cloth_(u, 1)
        drape.box((.010, .052, .012), (x, POLE[0] - .058, POLE[1]), "brass", bevel=0)
    ty = .012 + (POLE[0] - .062) * .30
    x0, x1 = 2.28 + 1.58 * .511, 2.28 + 1.58 * .961
    xm, half_w = (x0 + x1) / 2, (x1 - x0) / 2 + .03
    zc = POLE[1] + .048
    loop_ = [(s * (xm + half_w * math.cos(a)), ty + .05 * math.cos(a), zc + .115 * math.sin(a)) for a in [j / 28 * 2 * math.pi for j in range(29)]]
    drape.tube(loop_, .013, "brass_dull", seg=6, caps=False)
    drape.tube([(s * (xm + half_w), ty + .05, zc), (s * (xm + half_w + .05), ty + .10, D - .15), (s * (xm + half_w + .06), ty + .12, D - .004)], .010, "brass_dull", seg=8)
    drape.lathe([(.030, 0), (.028, .010), (0, .014)], (s * (xm + half_w + .06), ty + .12, D), "brass", 14, (-90, 0, 0), caps=False)
    drape.lathe([(.0, -.20), (.022, -.19), (.020, -.08), (.016, -.05), (.020, -.03), (.012, 0)], (s * xm, ty + .008, zc - .118), "brass_dull", 14, caps=False)
# A pelmet over the whole opening: three swags and the tails between them, on a board that hides the roller.
PEL = (4.115, D - .50)
drape.box((4.86, .05, .27), (0, PEL[0] + .010, D - .52), "drape", bevel=.012)
def swag(u, v, x0, wide, deep, out):
    # Hung from its two ends: every fold is a chain, and each hangs a little lower than the one above.
    t = 2 * u - 1
    sag = (1 - t * t) * (.80 + .20 * math.cos(t * math.pi / 2))
    low = .05 + deep * v
    # Each fold is round on its lower side and tucked in sharply above, and they are deepest in the middle.
    turn_ = v * 4.5 % 1
    crease_ = math.sin(math.pi * turn_ ** 1.7) - .5
    pinch = 1 - .12 * v
    return (x0 + wide / 2 * t * pinch, PEL[0] - .045 * v * abs(t) ** 3 - low * sag * v ** .85 - .02 * v, PEL[1] - out - (.045 + .075 * math.sin(v * math.pi * .72)) * (.35 + .65 * (1 - t * t)) - .052 * crease_ * (1 - t ** 4) * min(1, v * 9))


SWAG = [(k + d) / 4.5 for k in range(5) for d in (0, .22, .46, .68, .88) if (k + d) / 4.5 < .99][:22] + [1]
for x0, wide, out in ((-1.55, 1.78, .0), (1.55, 1.78, .0), (0, 1.78, .070)):
    drape.sheet(lambda u, v: swag(1 - u, SWAG[round(v * 22)], x0, wide, .76, out), 16, 22, "drape", soft_to=62, colour=lambda c: (1 - .45 * max(0, min(1, (c.z - (PEL[1] - out - .06)) / .07)),) * 3)
    drape.tube([Vector(swag(i / 20, 1, x0, wide, .76, out)) + Vector((0, -.010, 0)) for i in range(21)], .016, "brass_dull", seg=6)
for x0, long_, wide in ((-2.42, 1.25, .30), (2.42, 1.25, .30), (-.775, .88, .22), (.775, .88, .22)):
    # A tail: pleats that end one after another.
    s = 1 if x0 > 0 else -1
    drape.sheet(lambda u, v: (x0 + wide * (.5 - u) * (.55 + .45 * v), PEL[0] - .01 - v * long_ * (.45 + .55 * (1 - u if s > 0 else u)) if abs(x0) > 1 else PEL[0] - .01 - v * long_ * (.55 + .45 * math.sin(math.pi * u)),
                              PEL[1] - .135 - .026 * math.sin(u * 3.5 * 2 * math.pi) * (.6 + .4 * v) - .03 * math.sin(math.pi * u)), 21, 7, "drape", soft_to=85)
r.doorframe("panel_dark", "brass")

car = r.part("guest", (0, 0, ZC), (0, 180, 0), guest=dict(mouth=[0, .62, -2.5], needle="needle", courses=8), smooth_angle=50)
exact(car)
BOTH = (1, -1)

# Bonnet, wings, doors, sills, bumpers, boot.
rib_line = above([(rib(z), z) for z in (1.16, 1.5, 1.85, 2.15, 2.26)], 6)
panel(car, TOP, join(both_ways(hood_front[::-1]), hood_side[::-1], hood_back[::-1], flipx(hood_back), flipx(hood_side)), "car_paint", lines=[rib_line, flipx(rib_line)], cell=.078, press=press)
crease = lambda a, b, f_: side([(a + (b - a) * i / 8, f_(a + (b - a) * i / 8)) for i in range(9)], 4)
panel(car, WING, join(arch_f(187.6, 42), seam_f, lamp_rear, lamp_top, hood_side[::-1], above([(.745, .99), (.712, .955), (.694, DOOR), (belt_x(DOOR), DOOR)], 3), door_f[::-1], sill(1.022, 1.092)), "car_paint",
      lines=[crease(1.72, 1.0, waist)], sides=BOTH, press=press, guide=shoulder, upto=hood_side)
grip = lambda z0: side([(z0 + .062 * math.cos(a), waist(z0) - .012 + .023 * math.sin(a)) for a in [k / 16 * 2 * math.pi for k in range(17)]], 1)[:-1]
GRIPS = (-.022, -1.045)
panel(car, SIDE, join(door_f, belt(DOOR, -.165), door_b[::-1], sill(-.135, 1.022)), "car_paint", cell=.105, holes=[grip(GRIPS[0])], hole_turn=.024, lines=[crease(1.0, -.17, waist), crease(.99, -.14, hem)], sides=BOTH, press=press, guide=shoulder, upto=belt(DOOR, -.165))
panel(car, SIDE, join(door_b, belt(-.165, -1.42), door_r[::-1], sill(-.862, -.135)), "car_paint", cell=.105, holes=[grip(GRIPS[1])], hole_turn=.024, lines=[crease(-.14, -1.32, waist), crease(-.15, -.86, hem)], sides=BOTH, press=press, guide=shoulder, upto=belt(-.165, -1.42))
for z0 in GRIPS:
    panel(car, SIDE, grip(z0), "car_paint", off=-.022, turn=0, sides=BOTH, gap=-.006)
flap = side([(-1.54 + .080 * squash(math.cos(a), .45), .862 + .068 * squash(math.sin(a), .45)) for a in [k / 28 * 2 * math.pi for k in range(29)]], 1)[:-1]
quarter = join(door_r, belt_r, boot_side, lamp_r[::-1], boot_foot, seam_r[::-1], arch_r(138, -7.6), sill(-.936, -.862))
panel(car, HIP, quarter, "car_paint", lines=[crease(-1.24, -1.90, waist)], press=press, guide=shoulder, cell=.082)
panel(car, HIP, quarter, "car_paint", lines=[crease(-1.24, -1.90, waist)], press=press, guide=shoulder, sides=(-1,), holes=[flap], cell=.082)
panel(car, SIDE, flap, "car_paint", sides=(-1,), gap=.004, press=press, off=.0005)
panel(car, SIDE, join(side([(1.092, SILL), (-.936, SILL)], 14), arch_r(-7.6, -21), side([(-.958, .21), (1.112, .207)], 14), arch_f(201, 187.6)), "car_paint", cell=.12, sides=BOTH)

nose_low = nose([(0, .207), (.42, .207), (.68, .210)]) + [arch_f(-21, -21, 1)[0]]
half = join(nose_low, arch_f(-21, 42), seam_f, lamp_under, lamp_inner, hood_lip)
MOUTH = rounded([(-.462, .738), (0, .752), (.462, .738), (.440, .668), (.350, .606), (0, .590), (-.350, .606), (-.440, .668)], .025)
under_lip = lambda x: min(hood_lip, key=lambda q: abs(q.x - abs(x))).y - .0075  # it meets the bonnet all the way across
MASK = rounded([*[(x, under_lip(x)) for x in (-.489, -.37, -.25, -.12, 0, .12, .25, .37, .489)], (.482, .652), (.385, .570), (0, .550), (-.385, .570), (-.482, .652)], .02)
INTAKE = rounded([(-.40, .425), (0, .430), (.40, .425), (.525, .292), (0, .284), (-.525, .292)], .022)
FOG = rounded([(.580, .425), (.800, .440), (.815, .392), (.770, .330), (.625, .322)], .02)
on_nose = lambda pts: [NOSE.solid(NOSE.at(*q) if abs(q[0]) > 1e-6 else (0, q[1]))[0] for q in pts]
panel(car, NOSE, half + flipx(half[::-1]), "car_paint", holes=[on_nose([(x * 1.035, .671 + (y - .671) * 1.13) for x, y in MOUTH]), on_nose(INTAKE), on_nose(FOG), flipx(on_nose(FOG))], hole_turn=.075, hole_mat="under", cell=.068)
panel(car, NOSE, on_nose(MOUTH), "under", off=-.072, turn=0, cell=.14, gap=-.006)
panel(car, NOSE, on_nose(INTAKE), "under", off=-.072, turn=0, cell=.14, gap=-.006)
panel(car, NOSE, on_nose(FOG), "under", off=-.040, turn=0, cell=.12, sides=BOTH, gap=-.006)
wide_on = lambda x, y0, y1, n=14: on_nose([(x * (i / n * 2 - 1), y0 + (y1 - y0) * (i / n * 2 - 1) ** 2) for i in range(n + 1)])
# The chrome round the grille, broad at the foot and running out to the lamps, and three dark bars with a bright edge each.
panel(car, NOSE, on_nose(MASK), "brightwork", holes=[on_nose(MOUTH)], off=.007, turn=.016, hole_turn=.030, hole_mat="brightwork", cell=.05, gap=0, step=.03)
for x, y in ((.452, .706), (.436, .664), (.392, .626)):
    trim_on(car, NOSE, wide_on(x, y, y - .010), .0125, .022, -.040, "under", 6)
    trim_on(car, NOSE, wide_on(x, y + .007, y - .003), .0042, .008, -.019, "brightwork", 6)
for x, y in ((.436, .395), (.468, .360), (.502, .325)):
    trim_on(car, NOSE, wide_on(x, y, y), .006, .014, -.034, "alloy_dark", 6)
trim_on(car, NOSE, wide_on(.530, .274, .278, 16), .0075, .010, .001, "brightwork", 8)

# Boot lid with its lip, its hollow for the plate, and the back bumper.
half = join(boot_front, boot_side, boot_lamp, boot_foot, boot_low)
PLATE = rounded([(-.215, .895), (.215, .895), (.200, .722), (-.200, .722)], .02)
on_tail = lambda pts: [TAIL.solid(TAIL.at(*q) if abs(q[0]) > 1e-6 else (0, q[1]))[0] for q in pts]
LAMP_B = rounded([(.430, .934), (.630, .956), (.618, .800), (.335, .786)], .016)
panel(car, DECK, half + flipx(half[::-1]), "car_paint", holes=[on_tail(PLATE), on_tail(LAMP_B), flipx(on_tail(LAMP_B))], hole_turn=.028, press=press, cell=.10, guide=flipx(lip[::-1]) + lip)
panel(car, TAIL, on_tail(PLATE), "car_paint", off=-.026, turn=0, cell=.10, gap=-.006)
half = join(tail([(0, .235), (.42, .235), (.70, .235)]) + [arch_r(199, 199, 1)[0]], arch_r(199, 138), seam_r, boot_low)
LOW = rounded([(-.60, .345), (.60, .345), (.55, .243), (-.55, .243)], .02)
panel(car, TAIL, half + flipx(half[::-1]), "car_paint", holes=[on_tail(LOW)], hole_turn=.04, hole_mat="under", cell=.10)
panel(car, TAIL, on_tail(LOW), "under", off=-.03, turn=0, cell=.14, gap=-.006)
panel(car, TOP, join(above([(0, -1.64), (.40, -1.64), (.62, -1.60)]), above([(.64, -1.70), (.640, -1.775)], 2), boot_front[::-1])
      + flipx(join(above([(0, -1.64), (.40, -1.64), (.62, -1.60)]), above([(.64, -1.70), (.640, -1.775)], 2), boot_front[::-1])[::-1]), "under", off=-.004, turn=0, cell=.1)

# The glasshouse: screen, back light, roof, and the frame round the side windows.
front_on = lambda pts, steps=5: AHEAD.on(pts, steps)
back_on = lambda pts, steps=5: ASTERN.on([(-x, y) for x, y in pts], steps)
over = lambda pts, steps=5: above(pts, steps, ROOF)
beside = lambda pts, steps=1: side(pts, steps, GLASS_SIDE)
screen_side = cut_(front_on([(.722, .955), (.715, .985), (.655, 1.13), (.60, 1.25), (.553, 1.342)]))
screen_top = cut_(front_on([(.553, 1.342), (.515, 1.383), (.40, 1.407), (.2, 1.419), (0, 1.423)]))
screen_low = cut_(front_on([(0, .952), (.40, .952), (.722, .955)]))
light_side = cut_(back_on([(.640, 1.02), (.600, 1.09), (.548, 1.19), (.495, 1.275)]))
light_top = cut_(back_on([(.495, 1.275), (.45, 1.318), (.30, 1.345), (0, 1.362)]))
light_low = cut_(back_on([(0, 1.02), (.40, 1.02), (.640, 1.02)]))
e0, e1 = screen_side[-1], light_side[-1]
ditch = cut_(over([(e0.x, e0.z), (.566, -.15), (.576, -.38), (.566, -.70), (.532, -1.02), (e1.x, e1.z)]))
half = join(screen_low, screen_side, screen_top)
screen = half + flipx(half[-2:0:-1])
half = join(light_low, light_side, light_top)
light = half + flipx(half[-2:0:-1])
half = join(screen_top[::-1], ditch, light_top)
panel(car, ROOF, half + flipx(half[-2:0:-1]), "car_paint", cell=.13, turn=.010)
for view, loop in ((SCREEN, screen), (BACKLIGHT, light)):
    panel(car, view, loop, "car_glass", turn=0, off=-.002, cell=.12)
    panel(car, view, loop, "under", holes=[inner(view, loop, .042)], turn=0, hole_turn=0, off=-.006, cell=.09)
DLO = [(.725, .972), (.55, 1.056), (.30, 1.178), (.10, 1.273), (-.06, 1.324), (-.30, 1.350), (-.60, 1.348), (-.86, 1.318), (-1.05, 1.258), (-1.18, 1.180), (-1.262, 1.090)]
DLO = [tuple(q) for q in smooth2(DLO, 3)] + rounded([(-1.262, 1.090), (-1.262, 1.012), (-1.15, 1.006)], .035)[5:10] + [(-.70, .994), (-.2, .982), (.30, .972), (.66, .966)]
DLO = tidy(DLO, .045, 0)
GAP = tidy(DLO, .05, -.028)
FRONT, REAR = clip(GAP, (-.165, .5), (-.165, 2)), clip(GAP, (-.165, 2), (-.165, .5))
if min(q[0] for q in FRONT) < -.3:
    FRONT, REAR = REAR, FRONT


def meets(z):
    """Where the pillar comes down through the shoulder of the body, at z."""
    lo, hi = .58, .79
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ROOF.solid((-mid, z))[0].y > TOP.solid((-mid, z))[0].y else (lo, mid)
    return ROOF.solid((-lo - .004, z))[0]


# It ends just under that line, so that the two meet in a clean curve.
base = [meets(-1.67 + .03 * i) for i in range(12)] + side([(-1.26, .945), (-1.0, .935), (.0, .925), (.6, .925), (.88, .935)], 4, GLASS_SIDE)
panel(car, RAIL, join(screen_side, ditch, light_side[::-1], base), "car_paint", holes=[beside(GAP)], sides=BOTH, hole_turn=.02, cell=.12)
cut = lambda loop, z0, z1: clip(clip(loop, (z0, .5), (z0, 2)), (z1, 2), (z1, .5))
if not any(True for q in cut(DLO, 0, .2)):
    cut = lambda loop, z0, z1, c_=clip: c_(c_(loop, (z0, 2), (z0, .5)), (z1, .5), (z1, 2))
SASH = tidy(DLO, .045, .004)
panel(car, GLASS_SIDE, beside(FRONT), "car_paint", holes=[beside(tidy(cut(SASH, -.110, 2), .045, 0))], sides=BOTH, hole_turn=.016, cell=.06)
panel(car, GLASS_SIDE, beside(REAR), "car_paint", holes=[beside(tidy(cut(SASH, -2, -.220), .045, 0))], sides=BOTH, hole_turn=.016, cell=.06)
SEAL = tidy(DLO, .045, .016)
panes = [tidy(cut(SEAL, -.098, 2), .045, 0), tidy(cut(SEAL, -.930, -.232), .045, 0), tidy(cut(SEAL, -2, -.962), .045, 0)]
panel(car, GLASS_SIDE, beside(tidy(cut(SASH, -.110, 2), .045, -.002)), "under", holes=[beside(panes[0])], off=-.006, turn=0, hole_turn=.006, sides=BOTH, cell=.06)
panel(car, GLASS_SIDE, beside(tidy(cut(SASH, -2, -.220), .045, -.002)), "under", holes=[beside(q) for q in panes[1:]], off=-.006, turn=0, hole_turn=.006, sides=BOTH, cell=.06)
for q in panes:
    panel(car, GLASS_SIDE, beside(tidy(q, .035, -.004)), "car_glass", off=-.011, turn=0, sides=BOTH, cell=.12, gap=0)
for z0, z1 in ((-.162, -.108), (-.222, -.168)):
    panel(car, GLASS_SIDE, beside(tidy(cut(tidy(DLO, .035, .002), z0, z1), .03, 0)), "under", off=.0025, turn=.003, sides=BOTH, cell=.06, gap=0)
trim_on(car, GLASS_SIDE, beside(tidy(DLO, .066, -.002)), .0065, .005, .001, "brightwork", 4, sides=BOTH, closed=True)
# The little blind corner that carries the mirror.
SAIL = clip(tidy(DLO, .035, .001), (.555, .5), (.555, 2))
SAIL = SAIL if max(q[0] for q in SAIL) > .7 else clip(tidy(DLO, .035, .001), (.555, 2), (.555, .5))
panel(car, GLASS_SIDE, beside(SAIL), "under", off=.0015, turn=.006, sides=BOTH, cell=.06, gap=0)
# Rubber in the groove between the doors and the windows, and dark behind every gap.
for sx in BOTH:
    rings, seal = [], []
    for i in range(21):
        z = .880 - i * (.880 + 1.430) / 20
        b0 = TOP.solid((-belt_x(z), z))[0]
        g0 = GLASS_SIDE.solid((-z, b0.y + .010))[0]
        g0.x = min(g0.x, b0.x - .004)
        mx, my = b0.x + (g0.x - b0.x) * .55, b0.y + (g0.y - b0.y) * .55 + .002
        for ring, out in (([(b0.x + .003, b0.y - .001), (mx, my), (mx, my - .02), (b0.x - .004, b0.y - .02)], rings), ([(mx + .001, my - .003), (g0.x - .004, g0.y + .002), (g0.x - .004, b0.y - .02), (mx + .001, b0.y - .02)], seal)):
            sink = .017 * max(0, (-1.24 - z) / .19) ** 1.4  # behind the window it goes down into the shoulder and is gone
            out.append([Vector((sx * x, y - sink, z)) for x, y in (ring if sx > 0 else ring[::-1])])
    loft(car, rings[::-1], "car_paint")
    loft(car, seal[::-1], "under")
# A black foot fills the corner between the door, the wing and the screen pillar; the mirror's arm grows out of it.
for sx in BOTH:
    rings = []
    for z, h_ in ((.56, .000), (.62, .010), (.70, .017), (.80, .018), (.87, .014), (.901, .010)):
        b0 = TOP.solid((-belt_x(z), z))[0]
        g0 = CABIN.tree.ray_cast(Vector((3, b0.y + .012 + h_, z)), Vector((-1, 0, 0)))[0]
        ring = [(b0.x - .002, b0.y - .022), (b0.x - .001, b0.y + h_ * .25), (b0.x - .006, b0.y + h_ * .7), (g0.x - .004, b0.y + .012 + h_), (g0.x - .012, b0.y - .022)]
        rings.append([Vector((sx * x, y, z)) for x, y in (ring if sx > 0 else ring[::-1])])
    loft(car, rings, "under")
for curve in (door_f, door_b, door_r, hood_side, sill(1.09, -.936)):
    ribbon(car, WING if curve is hood_side else SIDE, curve[1:-1], .034, -.012, "under", BOTH)
ribbon(car, TOP, both_ways(hood_front[::-1])[2:-2], .034, -.012, "under")
panel(car, SIDE, flap, "under", off=-.011, turn=0, sides=(-1,), gap=-.012, cell=.09)
ribbon(car, NOSE, seam_f, .03, -.012, "under", BOTH)
ribbon(car, HIP, seam_r[1:], .034, -.012, "under", BOTH)
ribbon(car, DECK, both_ways(boot_front), .04, -.012, "under")
ribbon(car, DECK, boot_side + boot_lamp[1:] + boot_foot[1:], .034, -.012, "under", BOTH)
ribbon(car, TAIL, both_ways(boot_low[::-1]), .04, -.012, "under")
ribbon(car, ROOF, ditch, .03, -.006, "under", BOTH)
gapline = beside(tidy(GAP, .05, 0))
ribbon(car, GLASS_SIDE, [q for q in gapline if q.z < .70], .03, -.012, "under", BOTH)
ribbon(car, GLASS_SIDE, beside([(-.165, .97), (-.165, 1.15), (-.165, 1.345)], 4), .03, -.006, "under", BOTH)
# Under the wipers.
half = join(above([(0, 1.02), (.40, .98), (.70, .80), (.79, .80)]), above([(.79, .80), (.785, .895), (.745, .99)], 3), hood_back[::-1])
for off, back in ((-.010, False), (-.014, True)):
    panel(car, TOP, half + flipx(half[-2:0:-1]), "under", off=off, turn=0, cell=.12, gap=0, back=back)

# Lamps: a pocket, what stands in it, and a clear cover.
lamp = join(lamp_rear, lamp_top, hood_lamp, lamp_inner[::-1], lamp_under[::-1])
lamp_back = join(lamp_r, boot_lamp)
for view, loop, deep, lens, sides_ in ((LAMP, lamp, .060, "lens_clear", BOTH), (HIP, lamp_back, .035, "lens_red", BOTH), (DECK, on_tail(LAMP_B), .028, "lens_red", BOTH)):
    panel(car, view, loop, lens, turn=.004, cell=.08, sides=sides_, gap=.004)
    panel(car, view, loop, "alloy_dark" if deep > .05 else "lens_red_back", off=-deep, turn=0, cell=.09, sides=sides_, gap=-.004)
    walls_in(car, view, loop, deep, "alloy_dark" if deep > .05 else "lens_red_back", .003, sides_)
# Two projectors side by side, a reflector for the long beam next to the grille, and the amber out at the corner.
EYES = ((.704, .738, .034), (.622, .734, .035), (.543, .722, .032))
eyes = []
for x, y, r_ in EYES:
    s, n = NOSE.solid(NOSE.at(x, y))
    u0, v0 = LAMP.flat(s)
    eyes.append([LAMP.solid((u0 + r_ * math.cos(a), v0 + r_ * math.sin(a)))[0] for a in [k / 24 * 2 * math.pi for k in range(24)]])
s, n = NOSE.solid(NOSE.at(.825, .762))
u0, v0 = LAMP.flat(s)
corner = [LAMP.solid((u0 + x, v0 + y))[0] for x, y in rounded([(-.050, -.016), (.034, -.026), (.050, .016), (-.024, .030)] if LAMP.flat((1, 0, 0))[0] < 0 else [(.050, -.016), (-.034, -.026), (-.050, .016), (.024, .030)], .010)]
panel(car, LAMP, lamp, "under", holes=eyes, off=-.026, turn=0, gap=.004, hole_turn=.026, hole_mat="brightwork", cell=.075, step=.012, sides=BOTH)
panel(car, LAMP, corner, "lens_amber", off=-.018, turn=.006, cell=.05, gap=0, sides=BOTH)
trim_on(car, LAMP, corner, .0035, .005, -.0155, "brightwork", 5, sides=BOTH, closed=True)
for k in (-1, 0, 1):  # ribs in the amber
    trim_on(car, LAMP, [LAMP.solid((u0 + k * .021 + dx * (.8 if k else 1), v0 + dy))[0] for dx, dy in ((-.003, -.015), (.003, .017))], .0030, .004, -.0175, "lens_amber", 4, sides=BOTH)
# A bright brow inside the lamp, stepped down behind it like stairs.
brow_ = [LAMP.flat(q) for q in join(lamp_top, hood_lamp)]
mid_u, mid_v = [sum(LAMP.flat(q)[i] for q in lamp) / len(lamp) for i in (0, 1)]
for k, high_ in ((.80, .0042), (.68, .0022), (.58, .0022)):
    trim_on(car, LAMP, [LAMP.solid((mid_u + (u - mid_u) * k, mid_v + (v - mid_v) * k))[0] for u, v in brow_], high_, .005, -.0225, "brightwork" if k == .80 else "alloy_dark", 5, sides=BOTH)
for sx in BOTH:
    for (x, y, r_), glow in zip(EYES, ("headlight", "headlight", None)):
        r_ -= .003
        s, n = NOSE.solid(NOSE.at(x, y))
        yaw = sx * (30, 22, 12)[EYES.index((x, y, r_ + .003))]
        # As far back as it takes for the whole of it to be behind the cover, which runs away towards the wing.
        way = Vector((math.sin(math.radians(yaw)), 0, math.cos(math.radians(yaw))))
        across = Vector((way.z, 0, -way.x))
        p_, n = LAMP.solid(LAMP.flat(s))
        seat_ = p_ - n * .026  # the middle of its hole
        for push in range(40):
            at = Vector((sx * seat_.x, seat_.y, seat_.z)) - way * (.040 + .002 * push)
            rim_ = [at + way * h_ + (across * math.cos(a) + Vector((0, 1, 0)) * math.sin(a)) * r_ * k for h_, k in ((.040, 1), (.057, .3)) for a in [j / 8 * 2 * math.pi for j in range(8)]]
            if all(NOSE.solid(NOSE.at(abs(q.x), q.y))[0].z - q.z > .005 for q in rim_):
                break
        at = tuple(at)
        car.lathe([(r_ * .72, .0), (r_ * .80, .030), (r_, .040), (r_, .032), (r_ * .98, .0)], at, "brightwork", 24, (90, yaw, 0), caps=False)
        trim_on(car, LAMP, [LAMP.solid((LAMP.flat(s)[0] + (r_ + .005) * math.cos(a), LAMP.flat(s)[1] + (r_ + .005) * math.sin(a)))[0] for a in [k / 18 * 2 * math.pi for k in range(18)]], .0030, .005, -.0235, "brightwork", 4, sides=(sx,), closed=True)
        if glow:
            # A lens as thick as a marble: brightest in the middle, with a dark edge.
            c_ = Vector(at)
            car.lathe([(r_ * .72, .020), (r_ * .70, .036), (r_ * .58, .046), (r_ * .34, .054), (0, .057)], at, glow, 24, (90, yaw, 0), caps=False,
                      colour=lambda q, c_=c_, r_=r_: mix("#f4f6f2", "#1c232a", max(0, min(1, math.hypot(q.x - c_.x, q.y - c_.y) / r_ * 1.75 - .35))))
        else:
            car.lathe([(r_ * .74, .030), (r_ * .55, .014), (r_ * .25, .006), (0, .004)], at, "brightwork", 20, (90, yaw, 0), caps=False)
            car.ball(.008, (at[0], at[1], at[2] + .016), "headlight", (1, 1, 1.4), 8)
# The lights of the day, a string of them along the foot of the lamp; and low down, a long lamp in each corner.
trim_on(car, NOSE, nose([(.82, .690), (.72, .681), (.60, .674), (.505, .673)]), .0050, .006, -.020, "headlight", 6, sides=BOTH)
low_lamp = on_nose(rounded([(.628, .398), (.768, .408), (.752, .362), (.640, .354)], .012))
panel(car, NOSE, low_lamp, "lens_clear_lit", off=-.020, turn=.022, cell=.05, gap=0, sides=BOTH)
trim_on(car, NOSE, nose([(.600, .412), (.70, .420), (.792, .427)]), .0036, .010, -.014, "brightwork", 6, sides=BOTH)
# Where a badge would be, a dish with its cover on.
s, n = NOSE.solid((0, .668))
at = Vector((0, .668, s.z - .012))
car.lathe([(.047, -.012), (.047, .006), (.0445, .009), (.0425, .0075)], tuple(at), "brightwork", 32, (90, 0, 0), caps=False, scale=(1.12, 1, .86))
car.lathe([(.0425, .0075), (0, .0075)], tuple(at), "under", 32, (90, 0, 0), caps=False, scale=(1.12, 1, .86))
car.plate([(-.026, -.0155), (.026, -.0155), (.026, -.0115), (-.026, -.0115)], .004, tuple(at + Vector((0, 0, .0070))), "brightwork", bevel=.001)
car.plate([(.0215 * math.cos(a), -.0095 + .0215 * math.sin(a)) for a in [math.pi * k / 14 for k in range(15)]], .005, tuple(at + Vector((0, 0, .0070))), "brightwork", bevel=.0015)
car.ball(.0032, tuple(at + Vector((0, .0150, .0100))), "brightwork", seg=8)
for y0, y1 in ((.872, .874), (.832, .838)):
    trim_on(car, TAIL, tail([(.655, y0), (.735, y1)], 4) + side([(-2.12, y1 + .002), (-2.02, (y1 * 3 + .895) / 4)], 3)[1:], .0085, .014, -.026, "taillight", 6, sides=BOTH)
for y0, x0 in ((.868, .425), (.826, .395)):
    trim_on(car, TAIL, tail([(x0, y0 - .006), (.605, y0)], 4), .0085, .012, -.020, "taillight", 6, sides=BOTH)
# The clear upper third, for going backwards.
trim_on(car, TAIL, tail([(.462, .915), (.605, .921)], 4), .013, .012, -.014, "reverse_lamp", 8, sides=BOTH)
trim_on(car, TAIL, tail([(.660, .924), (.735, .923)], 4) + side([(-2.12, .920), (-2.03, .914)], 3)[1:], .013, .012, -.020, "reverse_lamp", 8, sides=BOTH)
trim_on(car, TAIL, both_ways(tail([(0, .926), (.20, .926), (.415, .921)])), .013, .014, .001, "brightwork", 10)
for sx in BOTH:
    s, n = TAIL.solid(TAIL.at(sx * .60, .455))
    trim_on(car, TAIL, tail([(.50, .440), (.68, .447)], 5), .014, .004, .001, "lens_red_back", 8, sides=(sx,))


class Dish:
    """The face of a wheel, as a View has it: seen along x, hollowed towards the middle."""

    def __init__(self, z):
        self.at = Vector((.7925, WHEEL - .002, z))

    def flat(self, p):
        return (self.at.z - p[2], p[1] - self.at.y)

    def deep(self, x, y):
        r_ = math.hypot(x, y)
        h_ = .052 + .044 * (r_ / .2) ** 1.6 + .006 * max(0, 1 - r_ / .034)
        # Every spoke is a blade: high along its middle, falling away to the windows on both sides.
        k = (math.degrees(math.atan2(x, y)) % 72 - 36) / 36
        spoke = 1 - min(1, abs(abs(k) - .48) / .30)
        return h_ + .0085 * spoke * min(1, max(0, (r_ - .058) / .04)) * min(1, max(0, (.2 - r_) / .03))

    def solid(self, q):
        x, y, e = q[0], q[1], .0025
        h_ = self.deep(x, y)
        n = Vector((1, -(self.deep(x, y + e) - self.deep(x, y - e)) / (2 * e), (self.deep(x + e, y) - self.deep(x - e, y)) / (2 * e)))
        return self.at + Vector((h_, y, -x)), n.normalized()


def polar(dish, r_, a):
    return dish.solid((r_ * math.sin(a), r_ * math.cos(a)))[0]


for z in (AXLE_F, AXLE_R):
    dish = Dish(z)
    windows = []
    for k in range(10):
        # Five pairs of spokes: a narrow window inside each pair and a wide one between.
        mid, wide = math.radians(36 * k), math.radians(6.5 if k % 2 else 15.5)
        r0, r1 = (.088, .191) if k % 2 else (.074, .193)
        shape = [(r0 * math.sin(s * wide * .62), r0 * math.cos(s * wide * .62)) for s in (-1, 1)] + [(r1 * math.sin(s * wide), r1 * math.cos(s * wide)) for s in (1, .33, -.33, -1)]
        shape = rounded(shape, .009, 3)
        windows.append([dish.solid((x * math.cos(mid) + y * math.sin(mid), y * math.cos(mid) - x * math.sin(mid)))[0] for x, y in shape])
    panel(car, dish, [polar(dish, .204, -a / 48 * 2 * math.pi) for a in range(48)], "alloy", holes=windows, hole_turn=.030, hole_mat="alloy_dark", turn=0, cell=.034, step=.022, gap=0, sides=BOTH)
    for sx in BOTH:
        at, tilt = (sx * dish.at.x, dish.at.y, z), (0, 0, -90 * sx)
        car.lathe([(.224, -.092), (.319, -.098), (.334, -.066), (.334, -.030), (.326, -.027), (.326, -.018), (.334, -.015), (.334, .015), (.326, .018), (.326, .027),
                   (.334, .030), (.334, .066), (.319, .098), (.290, .1075), (.264, .1070), (.224, .092)],
                  at, "rubber", 38, tilt, caps=False)
        car.lathe([(.222, .088), (.2255, .098), (.2225, .1045), (.2150, .1050), (.2035, .0970)], at, "alloy", 48, tilt, caps=False)
        for rr, w_ in ((.252, .0012), (.296, .0014)):  # two ribs round the side of the tyre
            car.lathe([(rr - .004, .1050), (rr, .1075 + w_), (rr + .004, .1050)], at, "rubber", 30, tilt, caps=False)
        car.lathe([(.205, .095), (.196, .070), (.186, .020), (.186, -.085), (.21, -.095)], at, "alloy_dark", 24, tilt, caps=False, scale=(1, 1, 1))
        # Disc, bell and caliper, then the hub's back plate, which shuts off the view.
        car.lathe([(.148, .012), (.148, .034), (.090, .034), (.086, .050), (0, .050)], at, "cast", 18, tilt, caps=False)
        car.lathe([(.187, -.014), (.187, -.012), (0, -.012)], at, "under", 14, tilt, caps=False)
        car.lathe([(.225, -.090), (.06, -.080), (.055, -.16), (0, -.16)][::-1], at, "under", 12, tilt, caps=False)
        back = 1 if z > 0 else -1
        for k in range(5):
            a = k / 5 * 2 * math.pi + .3
            q = polar(dish, .042, a)
            car.lathe([(.0088, -.01), (.0088, .010), (.006, .0135), (0, .0135)], (sx * q.x, q.y, q.z), "brightwork", 6, tilt, caps=False)
        car.lathe([(.027, .0), (.026, .005), (.018, .009), (0, .010)], (sx * (dish.at.x + .056), at[1], z), "alloy_dark", 16, tilt, caps=False)
        cal = [[Vector((sx * (dish.at.x + h_), at[1] + rr * math.sin(a), z - back * rr * math.cos(a))) for rr, h_ in ((.092, .044), (.158, .040), (.158, .004), (.092, .004))] for a in [math.radians(-26 + 13 * j) for j in range(5)]]
        b = bmesh.new()
        vs = [[b.verts.new(q) for q in ring] for ring in cal]
        for lo, hi in zip(vs, vs[1:]):
            for i in range(4):
                b.faces.new([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]])
        b.faces.new(vs[0]), b.faces.new(vs[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        car._take(b, "alloy", Matrix())
        # The liner over the wheel, and the wall behind it.
        ring = [(z + .387 * math.cos(a), .345 + .387 * math.sin(a)) for a in [math.radians(-21 + 222 * k / 20) for k in range(21)]]
        brim = [SIDE.solid((-zz, max(y, .212)))[0].x - .009 for zz, y in ring]
        car.sheet(lambda u, v: (lambda k: (sx * (.56 + (brim[k] - .56) * (v if sx < 0 else 1 - v)), ring[k][1], ring[k][0]))(round(u * 20)), 20, 1, "under")
        b = bmesh.new()
        b.faces.new([b.verts.new((sx * .561, y, zz)) for zz, y in (ring if sx < 0 else ring[::-1])])
        b.normal_update()
        if b.faces[:][0].normal.x * sx < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        car._take(b, "under", Matrix())
        if z < 0:
            # Its other side, which is in the way of the back seat as it is in any car.
            over = [(zz + .012 * math.cos(a), y + .012 * math.sin(a)) for (zz, y), a in zip(ring, [math.radians(-21 + 222 * k / 20) for k in range(21)])]
            car.sheet(lambda u, v: (lambda k: (sx * (.550 + .252 * (v if sx > 0 else 1 - v)), over[k][1], over[k][0]))(round(u * 20)), 20, 1, "cabin")
            b = bmesh.new()
            b.faces.new([b.verts.new((sx * .550, y, zz)) for zz, y in over])
            b.normal_update()
            if b.faces[:][0].normal.x * sx > 0:
                bmesh.ops.reverse_faces(b, faces=b.faces[:])
            car._take(b, "cabin", Matrix())
        car.tube([(sx * .30, .235, z), (sx * .70, .27, z)], .022, "alloy_dark", seg=8)
        car.tube([(sx * .585, .66, z - back * .02), (sx * .655, .34, z)], .026, "alloy_dark", seg=8)

# Underneath: the floor, the silencer and its pipes.
tray = [(0, 2.31), (.42, 2.27), (.68, 2.13), (.79, 1.90), (.80, 1.816), (.555, 1.816), (.555, 1.114), (.843, 1.114), (.843, -.96), (.555, -.96), (.555, -1.67), (.76, -1.67), (.745, -1.80), (.63, -2.06), (.40, -2.18), (0, -2.22)]
car.prism(tray + [(-x, z) for x, z in tray[-2:0:-1]], .012, (0, .199, 0), "under")
car.tube([(.06, .165, 1.0), (.06, .165, -1.5), (.0, .175, -1.80)], .026, "cast", seg=10)
car.lathe([(.05, -.34), (.085, -.32), (.09, -.30), (.09, .30), (.085, .32), (.05, .34)], (0, .200, -1.92), "cast", 16, (0, 0, 90), scale=(.72, 1, 1.1))
for sx in BOTH:
    car.curve([(sx * .32, .19, -1.95), (sx * .40, .20, -2.06), (sx * .42, .262, -2.26), (sx * .42, .282, -2.33)], .024, "cast", seg=10, steps=4)
    car.lathe([(.024, -.04), (.036, -.02), (.038, .070), (.034, .072), (.033, .060)], (sx * .42, .285, -2.345), "brightwork", 20, (-90, 0, 0), caps=False, scale=(1.25, 1, .85))
    car.lathe([(.034, .064), (.030, .0), (0, -.01)], (sx * .42, .285, -2.345), "under", 16, (-90, 0, 0), caps=False, scale=(1.25, 1, .85))
for z in (.6, -.45, -1.2):
    car.box((.05, .036, .05), (.06, .188, z), "alloy_dark", bevel=.006)

# Door handles, mirrors, wipers, aerial.
for z0 in GRIPS:
    rings = []
    for i in range(10):
        t = i / 9
        s, n = SIDE.solid((-(z0 + .105 - .21 * t), waist(z0) - .008 - .004 * t))
        lift_ = .003 + .027 * math.sin(math.pi * t) ** .55
        k = .55 + .45 * math.sin(math.pi * t) ** .5
        c_ = s + n * lift_
        rings.append([c_ + Vector((math.cos(a) * .0065 * k, math.sin(a) * .0125 * k, 0)) for a in [j / 8 * 2 * math.pi for j in range(8)]])
    for sx in BOTH:
        b = bmesh.new()
        vs = [[b.verts.new(q) for q in ring] for ring in rings]
        for lo, hi in zip(vs, vs[1:]):
            for i in range(8):
                b.faces.new([lo[i], lo[(i + 1) % 8], hi[(i + 1) % 8], hi[i]])
        b.faces.new(vs[0]), b.faces.new(vs[-1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        car._take(b, "brightwork", Matrix.Diagonal((sx, 1, 1, 1)))
for sx in BOTH:
    shell_ = []
    for j_ in range(9):
        t = math.radians(-8 + 11.4 * j_)
        k, z = max(.12, math.cos(t)) ** .75, .668 + .118 * math.sin(max(0, t)) - .016 * (j_ == 0)
        # The outer end sweeps back, and the whole narrows to the front.
        shell_.append([(sx * (.962 - .030 * (1 - k) + .116 * k * squash(math.cos(a), .60)), 1.046 - .010 * (1 - k) + .079 * k * squash(math.sin(a), .64), z - .040 * k * (.5 + .5 * math.cos(a)) ** 2)
                       for a in [j / 22 * 2 * math.pi for j in range(22)]])
    if sx < 0:
        shell_ = [q[::-1] for q in shell_]
    loft(car, shell_, "car_paint", ends=(False, True))
    rim_ = shell_[0]
    mid = Vector([sum(q[i] for q in rim_) / 22 for i in range(3)])
    b = bmesh.new()
    vs = [[b.verts.new(mid + (Vector(q) - mid) * k + Vector((0, 0, dz))) for q in rim_] for k, dz in ((1, 0), (.93, .002), (.90, .014), (.885, .020))]
    for j, (lo, hi) in enumerate(zip(vs, vs[1:])):
        for i in range(22):
            b.faces.new([lo[(i + 1) % 22], lo[i], hi[i], hi[(i + 1) % 22]])
    car._take(b, "under", Matrix())
    b = bmesh.new()
    b.faces.new([b.verts.new(mid + (Vector(q) - mid) * .895 + Vector((0, 0, .0160))) for q in rim_[::-1]])
    car._take(b, "brightwork", Matrix())
    loft(car, [q if sx > 0 else q[::-1] for q in [[(sx * x, y + .017 * math.sin(a) * k, z + .040 * math.cos(a) * k) for a in [-j / 10 * 2 * math.pi for j in range(10)]]
         for x, y, z, k in ((.752, .993, .632, 1.15), (.800, 1.000, .655, .95), (.90, 1.012, .705, .85))]], "under")
for x0, y0, x1, y1, px in ((-.64, .990, -.03, 1.012, -.52), (.02, .992, .56, .995, .10)):
    blade = front_on([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + .004), (x1, y1)], 6)
    trim_on(car, AHEAD, blade, .006, .009, .004, "under", 6)
    m0 = AHEAD.solid(((x0 + x1) / 2, (y0 + y1) / 2 + .004))
    q0 = TOP.solid((-px, .955))[0]
    car.tube([q0, q0 + Vector((0, .024, .006)), m0[0] + m0[1] * .016], [.013, .010, .005], "under", seg=6)
b = bmesh.new()
fin = [(.0, 0), (.012, .3), (.013, .7), (.008, 1)]
vs = [[b.verts.new((sx * w * (1 - v) ** .6, 1.4205 - .012 * u * u + .052 * v * (.25 + .75 * u ** .7), -.90 - .13 * u - .035 * v)) for u in (0, .15, .4, .7, 1) for w in (.0165 * (4 * u * (1 - u)) ** .5 * .9 + .001,)] for sx in BOTH for v in (0, .5, 1)]
for k in (0, 3):
    for j in range(2):
        for i in range(4):
            b.faces.new([vs[k + j][i], vs[k + j][i + 1], vs[k + j + 1][i + 1], vs[k + j + 1][i]])
bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-4)
bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
car._take(b, "car_paint", Matrix())


def number_plate(at, face):
    """Blank but for a fork and a knife, face up the road or down it."""
    m = place(at, face)
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    car.box((.316, .164, .012), q(0, 0, -.004), "under", face, bevel=.004)
    car.plate(rounded([(-.1525, -.076), (.1525, -.076), (.1525, .076), (-.1525, .076)], .012, 3), .003, q(0, 0, .002), "white", face)
    car.plate(rounded([(-.144, -.068), (.144, -.068), (.144, .068), (-.144, .068)], .009, 3), .002, q(0, 0, .0050), "velvet_green", face)
    car.plate(rounded([(-.140, -.064), (.140, -.064), (.140, .064), (-.140, .064)], .008, 3), .002, q(0, 0, .0074), "white", face)
    for s in (-1, 1):
        for y in (-.058, .058):
            car.lathe([(.004, 0), (.004, .002), (0, .003)], q(s * .10, y, .0088), "brightwork", 8, (90, face[1], 0), caps=False)
    # Knife to the right of the fork as you read it, which is towards -x.
    car.plate([(.036, -.046), (.043, -.046), (.043, .012), (.036, .012)], .0030, q(0, 0, .0092), "under", face)
    for x in (.0305, .0365, .0425, .0485):
        car.plate([(x - .0015, .010), (x + .0015, .010), (x + .0015, .046), (x - .0015, .046)], .0030, q(0, 0, .0092), "under", face)
    car.plate([(.029, .012), (.0395, .000), (.050, .012), (.050, .016), (.029, .016)], .0030, q(0, 0, .0092), "under", face)
    car.plate([(-.044, -.046), (-.037, -.046), (-.037, -.004), (-.044, -.004)], .0030, q(0, 0, .0092), "under", face)
    car.plate([(-.050, -.006), (-.037, -.006), (-.037, .046), (-.043, .042), (-.049, .020)], .0030, q(0, 0, .0092), "under", face)


# At the front it has its napkin instead, tucked in under the grille.
def bib(u, v):
    # Tucked in behind the lowest bar, over the chrome, and down: a square of cloth hung by a corner that has been folded away.
    w_ = .172 + .174 * min(1, max(0, v - .03) / .28) ** 1.05 if v < .31 else .338 * (1 - (v - .31) / .69) ** .95 + .008
    x = w_ * (2 * u - 1)
    lip = .590 + .016 * min(1, abs(x) / .35) ** 2  # the foot of the grille
    # Over the lip in a round: in under the bar, up, across and down.
    over = [(0, .010, -.070), (.012, .023, -.034), (.022, .0245, -.004), (.030, .016, .016), (.040, 0, .022)]
    k = next((i for i in range(4) if v <= over[i + 1][0]), None)
    (v0, up0, out0), (v1, up1, out1) = (over[k], over[k + 1]) if k is not None else (over[3], over[4])
    t = min(1, (v - v0) / (v1 - v0))
    y = lip + up0 + (up1 - up0) * t - max(0, v - .040) * .455
    s = NOSE.solid(NOSE.at(x, max(y, .47)) if abs(x) > 1e-4 else (0, max(y, .47)))[0].z
    out = out0 + (out1 - out0) * t
    hang = max(0, v - .09)
    fold = (.017 * math.sin(x * 34 + .8 * math.sin(v * 5)) + .008 * math.sin(x * 71 + 2)) * min(1, hang * 3.2) + .004 * math.sin(u * 44) * math.exp(-((v - .10) / .10) ** 2)
    return (x, y - .010 * abs(math.sin(x * 17)) * hang, s + out + fold + .020 * min(1, hang * 4))


bib_v = [0, .012, .022, .030, .040, .075, .12, .19, .28, .40, .54, .68, .82, .93, 1]
woven(car, [[Vector(bib(u / 28, v)) for v in bib_v] for u in range(29)], [[(bib(u / 28, v)[0], v * .455 + WEAVE * .30) for v in bib_v] for u in range(29)], "damask", turn=True)
for flip_ in (0, 1):
    edge = [Vector(bib(flip_, v)) for v in bib_v[2:]]
    car.tube([q + Vector((0, 0, .0015)) for q in edge], .0028, "velvet_green", seg=5)
s, n = TAIL.solid((0, .806))
number_plate((0, .806, s.z + .006), (-6, 180, 0))
car.box((.34, .012, .02), (0, .892, TAIL.solid((0, .892))[0].z + .010), "brightwork", bevel=.004)

# Inside. Everything a face at the window can see.
# First what shuts the cabin off from the front of the car, up to the edge of the bonnet.
wall_ = both_ways(hood_back)
car.sheet(lambda u, v: wall_[round(u * (len(wall_) - 1))] + Vector((0, -.012 - .50 * v, .016)), len(wall_) - 1, 1, "cabin")
panel(car, ROOF, (lambda h_: h_ + flipx(h_[-2:0:-1]))(join(screen_top[::-1], ditch, light_top)), "cabin_light", off=-.03, turn=0, cell=.22, back=True, gap=-.02)
panel(car, RAIL, join(screen_side, ditch, light_side[::-1], base), "cabin_light", holes=[beside(DLO)], off=-.03, turn=0, hole_turn=0, cell=.12, back=True, sides=BOTH, gap=-.01)
panel(car, GLASS_SIDE, beside(tidy(cut(DLO, -.245, -.085), .04, 0)), "cabin_light", off=-.028, turn=0, back=True, sides=BOTH, cell=.1)
panel(car, HIP, join(above([(.755, -1.24), (.785, -1.36), (.78, -1.56), (.75, -1.78), (.57, -1.78), (.55, -1.62), (.60, -1.44), (.62, -1.24)], 1)), "cabin", off=-.018, turn=0, back=True, sides=BOTH, cell=.16, gap=0)  # Under the shoulder, behind the back seat.
# And across, from the back seat out to the skin, so that nobody sees through into the boot.
wall_ = bmesh.new()
row_ = [(wall_.verts.new((x, .72, -1.52)), wall_.verts.new((x, TOP.solid((-x, -1.52))[0].y - .006, -1.52))) for x in (.55, .66, .72, .775, .83)]
for (a, b_), (c_, d_) in zip(row_, row_[1:]):
    wall_.faces.new([a, c_, d_, b_])
for sx in BOTH:
    car._take(wall_.copy(), "cabin", Matrix.Diagonal((sx, 1, 1, 1)))
house = [(AXLE_R + .398 * math.cos(a), .345 + .398 * math.sin(a)) for a in [math.radians(104 - 114 * k / 9) for k in range(10)]]  # round the wheel
panel(car, SIDE, side([(.98, .28), (.98, .60), (.93, .93), (.40, .958), (-.4, .968), (-1.41, .985)] + house, 1), "cabin", off=-.095, turn=0, back=True, sides=BOTH, cell=.2, gap=0)
for sx in BOTH:
    loft(car, [[(sx * x, y, z) for x, y in ((.748, .955), (.752, .925), (.772, .830))][:: (-1 if sx > 0 else 1)] for z in (.86, 0, -1.42)], "cabin", ends=(False, False), closed=False)
    loft(car, [[(sx * (.80 - .06 * k), y, z) for z, y in ((.80, .960 - .018 * k), (.0, .975 - .018 * k), (-1.42, .995 - .018 * k))][:: (1 if sx > 0 else -1)] for k in (0, 1)], "cabin", ends=(False, False), closed=False)
    for z0 in (.12, -.84):
        car.box((.07, .05, .46), (sx * .800, .70, z0), "cabin", bevel=.016)
        car.tube([(sx * .825, .775, z0 + .14), (sx * .795, .785, z0 + .10), (sx * .795, .785, z0 + .02), (sx * .825, .775, z0 - .02)], .007, "brightwork", seg=6)
car.box((1.66, .02, 2.01), (0, .30, .085), "cabin", bevel=0)
car.box((1.10, .02, .61), (0, .30, -1.225), "cabin", bevel=0)
car.box((1.50, .60, .02), (0, .61, 1.02), "cabin", bevel=0)
car.box((.22, .22, 1.10), (0, .42, .28), "cabin", bevel=.03, segments=2)
car.box((.17, .02, .34), (0, .54, .32), "alloy_dark", bevel=.006)
car.tube([(0, .54, .40), (0, .62, .385)], .009, "brightwork", seg=8)
pad(car, (.045, .06, .045), (0, .64, .382), "cabin", seg=10)
for x in (-.37, .37):
    pad(car, (.52, .20, .54), (x, .47, -.05), "cabin_light", (-6, 0, 0), .45, 12)
    pad(car, (.50, .66, .17), (x, .80, -.40), "cabin_light", (-17, 0, 0), .42, 14)
    pad(car, (.27, .17, .11), (x, 1.185, -.525), "cabin_light", (-10, 0, 0), .5, 12)
    for s in (-1, 1):
        car.tube([(x + s * .06, 1.05, -.475), (x + s * .06, 1.16, -.51)], .006, "brightwork", seg=6)
    car.box((.40, .10, .42), (x, .345, -.05), "cabin", bevel=.01)
for x, w in ((-.335, .42), (0, .27), (.335, .42)):  # between the wheels
    pad(car, (w, .20, .52), (x, .49, -1.00), "cabin_light", (-5, 0, 0), .4, 10)
    pad(car, (w, .62, .18), (x, .77, -1.32), "cabin_light", (-22, 0, 0), .4, 10)
for sx in BOTH:  # and over them, what is left of the back of the seat
    pad(car, (.20, .24, .16), (sx * .645, .885, -1.385), "cabin_light", (-22, 0, 0), .4, 10)
car.box((1.36, .02, .50), (0, 1.000, -1.60), "cabin", bevel=.006)
car.box((1.10, .72, .02), (0, .64, -1.44), "cabin", (-16, 0, 0), bevel=0)
car.box((1.44, .24, .02), (0, .871, -1.510), "cabin", (-16, 0, 0), bevel=0)
dash = [(1.02, .952), (.80, .958), (.56, .945), (.475, .915), (.455, .86), (.50, .74), (.52, .60), (1.02, .60)]
loft(car, [[(x * k, y - .012 * abs(x / .74) ** 3, z) for z, y in dash] for x, k in ((.74, 1), (.40, 1), (.12, 1), (-.12, 1), (-.40, 1), (-.74, 1))], "cabin", closed=True)
loft(car, [[(x, y + .042 * math.exp(-((x + .37) / .14) ** 2), z) for z, y in ((.62, .935), (.50, .945), (.455, .925), (.50, .90))] for x in [-.14 - .046 * k for k in range(11)]], "cabin")
car.box((.30, .13, .012), (0, .845, .452), "alloy_dark", (8, 0, 0), bevel=.005)
car.box((.24, .085, .006), (0, .852, .4455), "screen_dark", (8, 0, 0), bevel=.002)
for s in (-1, 1):
    car.box((.10, .05, .010), (s * .215, .850, .452), "alloy_dark", (8, 0, 0), bevel=.004)
    car.box((.10, .05, .010), (s * .63, .850, .462), "alloy_dark", (8, 0, 0), bevel=.004)
m = place((-.37, .84, .285), (-24, 0, 0))
car.tube([m @ Vector((math.cos(a) * .185, math.sin(a) * .185, 0)) for a in [k / 26 * 2 * math.pi for k in range(27)]], .015, "cabin", seg=8, caps=False)
pad(car, (.16, .13, .05), tuple(m @ Vector((0, -.005, .012))), "cabin", (-24, 0, 0), .5, 12)
for a in (0, 180, 270):
    v = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
    car.tube([m @ (v * .05 + Vector((0, 0, .012))), m @ (v * .180)], [.017, .011], "alloy_dark", seg=6)
car.tube([m @ Vector((0, 0, .02)), m @ Vector((0, -.01, .22))], .03, "cabin", seg=10)
s, n = AHEAD.solid((0, 1.355))
pad(car, (.24, .065, .03), (0, s.y - .035, s.z - .075), "under", (12, 0, 0), .5, 12)
car.tube([s - n * .01, (0, s.y - .03, s.z - .07)], .008, "under", seg=6)


def grounded(p, reach=.55, rays=22, keep=("headlight", "lens_clear_lit", "taillight", "screen_dark", "reverse_lamp", "damask")):
    """Nothing bakes light on to what moves, so the dark under a sill and behind a wheel is painted on, in the points."""
    bm = p.bm
    bm.normal_update()
    bm.verts.index_update()
    tree = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f_.verts] for f_ in bm.faces])
    ways = [Vector((math.sqrt(1 - h_ * h_) * math.cos(k * 2.39996), math.sqrt(1 - h_ * h_) * math.sin(k * 2.39996), h_)) for k in range(rays) for h_ in (.97 - .82 * k / (rays - 1),)]
    dark = {}
    for v in bm.verts:
        n = v.normal
        if n.length < .5:
            continue
        side_ = n.orthogonal().normalized()
        up_ = n.cross(side_)
        shut = 0
        for w_ in ways:
            d = side_ * w_.x + up_ * w_.y + n * w_.z
            _, _, _, far = tree.ray_cast(v.co + n * .012, d, reach)
            ground = (v.co.y / -d.y) if d.y < -1e-3 else 9
            far = min(far if far is not None else 9, ground * 1.6)
            shut += max(0, 1 - far / reach) * w_.z
        dark[v] = max(.16, 1 - 1.25 * shut / sum(w_.z for w_ in ways))
    if p.col is None:
        p.col = bm.loops.layers.float_color.new("Col")
        for f_ in bm.faces:
            for l in f_.loops:
                l[p.col] = (1, 1, 1, 0)
    for f_ in bm.faces:
        if p.slots[f_.material_index] in keep:
            continue
        for l in f_.loops:
            k, c_ = dark.get(l.vert, 1), l[p.col]
            l[p.col] = (c_[0] * k, c_[1] * k, c_[2] * k, c_[3])




def only_seen(p, rays=90, near=1.0):
    """Leaves out of a car what nobody can see from anywhere they can stand: the backs of its tyres, what lies under its boot. Looks from
    every face, both ways, through the glass, for a way out; a way that meets the floor within a stride of the face is none."""
    bm = p.bm
    bm.verts.index_update()
    clear = {i for i, s in enumerate(p.slots) if s == "car_glass" or s.startswith("lens")}
    faces = [f_ for f_ in bm.faces if f_.material_index not in clear]
    tree = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f_.verts] for f_ in faces])
    ways = [Vector((math.sqrt(1 - h_ * h_) * math.cos(k * 2.39996), h_, math.sqrt(1 - h_ * h_) * math.sin(k * 2.39996))) for k in range(rays) for h_ in (1 - (2 * k + 1) / rays,)]

    def seen(f_):
        c = f_.calc_center_median()
        for q in [c] + [c.lerp(v.co, t) for v in f_.verts for t in (.9, .5)]:
            for w_ in ways:
                o = q + f_.normal * (.0006 if f_.normal.dot(w_) > 0 else -.0006)
                if w_.y < 0 and o.y / -w_.y * math.hypot(w_.x, w_.z) < near:
                    continue
                if tree.ray_cast(o, w_)[0] is None:
                    return True
        return False

    bmesh.ops.delete(bm, geom=[f_ for f_ in faces if not seen(f_)], context="FACES")


grounded(car)
only_seen(car)
r.collider((1.80, .85, 4.7), (0, .60, ZC))
r.collider((1.5, .5, 2.5), (0, 1.20, ZC + .45))
for sx in (-1, 1):
    r.light((sx * .62, .68, ZC - 2.6), "#fff0d0", 1.3, 11, kind="spot", rot=(6, 180 + sx * 4, 0), angle=70)

# The table: linen to the floor, and it hangs like linen.
tb = r.part("table", (0, 0, TZ), solid=True, lm=0)
tw, td, th = 3.5, 1.15, .80


EDGE = []  # The table's own outline, evenly along: place, which way is out, and how much of a corner it is.
for cx, cz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
    rad = .17
    for k in range(25):
        a = math.radians(a0 + 90 * k / 24)
        EDGE.append((Vector((cx * (tw / 2 - rad) + rad * math.cos(a), 0, cz * (td / 2 - rad) + rad * math.sin(a))), Vector((math.cos(a), 0, math.sin(a))), math.sin(math.pi * k / 24)))
walk = [0]
for (a, *_), (b_, *_) in zip(EDGE, EDGE[1:] + EDGE[:1]):
    walk.append(walk[-1] + (b_ - a).length)


def rim_at(s):
    """The outline, s metres along it."""
    s %= walk[-1]
    k = max(i for i in range(len(EDGE)) if walk[i] <= s)
    a, b_ = EDGE[k], EDGE[(k + 1) % len(EDGE)]
    t = (s - walk[k]) / max(1e-9, walk[k + 1] - walk[k])
    return a[0].lerp(b_[0], t), a[1].lerp(b_[1], t).normalized(), a[2] + (b_[2] - a[2]) * t


# It was ironed in a square and laid out: that leaves a fold across it here and there, which stands up by the thickness of a thumbnail.
CREASES = (-.875, 0, .875)
drop = [0, .013, .045, .10, .20, .33, .48, .63, .77, .90, .9447, .9475, .9503, 1]
FOLDS = 2 * round(walk[-1] / .58)
TURN = 2 * math.pi / walk[-1]  # what goes with the place along the edge comes back to where it began
along_ = [k / 178 * walk[-1] for k in range(178)]
ironed = {}
for i, (a, _, _) in enumerate(EDGE):
    b_ = EDGE[(i + 1) % len(EDGE)][0]
    for x in CREASES:
        if (a.x - x) * (b_.x - x) < 0 and abs(a.z - b_.z) < 1e-6:
            s = walk[i] + abs(x - a.x)
            along_ = [q for q in along_ if abs(q - s) > .012] + [s - .007, s, s + .007]
            ironed[s] = x
along_.sort()


def weave_at():
    """Where in the weave each place along the edge is, so that the figure runs over the edge without a break, and round the corners with
    only as much stretch as there is cloth to spare. What makes that possible: see the end of make_textures.py."""
    knots, shift = [], (0, 0, .5, .5)
    for i, s in enumerate(walk[:-1]):
        if i % 25 in (0, 24):
            at, side_ = EDGE[i][0], (i + 1) // 25 % 4  # 0: the end at +x, 1: +z, 2: -x, 3: -z
            u = (at.z, -at.x, -at.z, at.x)[side_] / WEAVE + (.5 if side_ % 2 == 0 else 0)
            if knots:
                far = (s - knots[-1][0]) / WEAVE
                u += round(knots[-1][1] + far - u)
            knots.append((s, u))
    knots.append((walk[-1], knots[0][1] + round(knots[-1][1] + (walk[-1] - knots[-1][0]) / WEAVE - knots[0][1])))
    return knots


KNOTS = weave_at()


def across_weave(s):
    for (s0, u0), (s1, u1) in zip(KNOTS, KNOTS[1:]):
        if s <= s1 + 1e-9:
            return (u0 + (u1 - u0) * (s - s0) / (s1 - s0)) * WEAVE


def cloth(s, t):
    """Down from the edge to the floor, and how light it is there. Folds start at the edge as nothing, gather where the cloth has too far to go, at the corners, and break on the floor."""
    at, n, corner = rim_at(s)
    ph = s / walk[-1] * FOLDS * 2 * math.pi + .9 * math.sin(3 * TURN * s) + .5 * math.sin(7 * TURN * s + 1) + .5 * t * math.sin(4 * TURN * s)
    wave = math.sin(ph) + .28 * math.sin(2 * ph + .7) + .25 * math.sin(ph * .5 + 2)
    fall = max(0, t - .02) ** .85
    deep = fall * (.026 + .040 * corner + .008 * math.sin(2 * TURN * s))
    turn_ = min(1, t / .045)
    out = -.022 + .022 * math.sin(turn_ * math.pi / 2) + deep * wave + .030 * t * t + (.030 * max(0, wave) * corner + .012) * max(0, t - .9) * 10
    if s in ironed:
        out += .0016
    y = th - .022 * (1 - math.cos(turn_ * math.pi / 2)) - (th - .022 - .001) * max(0, t - .045) / .955
    # The hem: turned up, and stitched.
    out += .0016 * (t > .9474)
    stitch = .74 if abs(t - .9475) < .001 else 1
    q = at + n * out
    return Vector((q.x, y, q.z)), (1 - .40 * fall * max(0, -wave + .1) / 1.2) * (1 - .30 * max(0, t - .72) / .28) * stitch


hung = [[cloth(s, t) for t in drop] for s in along_]
fallen = []
for row in hung:
    far = [0]
    for (a, _), (b_, _) in zip(row, row[1:]):
        far.append(far[-1] + abs(b_.y - a.y) + (.022 * .43 if a.y > th - .02 else 0))
    fallen.append(far)
woven(tb, [[q for q, _ in row] for row in hung], [[(across_weave(s), td / 2 + d) for d in far] for s, far in zip(along_ + [walk[-1]], fallen + fallen[:1])], "damask",
      shade=[[k for _, k in row] for row in hung], around=True, turn=False)

# What stands on it for good, and where.
PLACES = (-1.36, -.50, .50, 1.36)
ON_CLOTH = [(0, .330, .140, .262, .60)] + [q for x in PLACES for q in ((x, -.405, .080, .165, .62), (x - .200, -.240, .044, .095, .66), (x + .160, -.240, .032, .046, .80), (x + .235, -.280, .027, .040, .80))] + [
    (.60, .27, .032, .060, .66), (-.44, .13, .064, .130, .62), (-.12, -.20, .075, .155, .62), (1.44, -.04, .087, .180, .62), (-1.40, -.02, .093, .190, .62), (.92, -.15, .032, .050, .74), (.36, .02, .081, .165, .62), (-.79, -.015, .075, .155, .62)]
top_ = [row[0][0] for row in hung]
laid(tb, [(q.x, q.z) for q in top_], th, "damask", touch=ON_CLOTH, edge={i: .0009 for i, s in enumerate(along_) if s in ironed},
     tracks=[([(x + d, z) for z in (-.56, -.40, -.2, 0, .2, .40, .56)], .0009 if d == 0 else 0) for x in CREASES for d in (-.007, 0, .007)])
# The runner. It hangs over both ends, and comes to a point with a tassel on it.
RUN = .0026
ON_RUN = [(x, z, foot, far, dark) for x, z, foot, far, dark in ON_CLOTH if abs(z) < .22 and far > .049] + [(-1.085, .06, .062, .095, .55), (1.115, .06, .062, .095, .55), (.74, .02, .034, .052, .72)]
laid(tb, [(-1.730, -.160), (-1.730, .160), (1.730, .160), (1.730, -.160)], th + RUN, "velvet_green", touch=ON_RUN)
for s in (-1, 1):
    # Its binding stands a little proud of it, and goes down to the cloth.
    tb.sweep([(-.006, -.0010), (.0065, -.0010), (.0065, .0012), (.0045, .0026), (-.0045, .0026), (-.006, .0012)], [(-1.735, th + .0008, s * .165), (1.735, th + .0008, s * .165)], "brass_dull", caps=False)
for s in (-1, 1):
    def over_end(u, v, half_, lift_, s=s):
        t = [0, .03, .07, .12, .55, 1][round(v * 5)]
        k = min(1, t / .12)
        x = 1.730 + .036 * math.sin(k * math.pi / 2) + .010 * t + 2.7 * lift_ * (t > .02)
        y = th + (RUN if lift_ else .0010) - .024 * (1 - math.cos(k * math.pi / 2)) - max(0, t - .12) * .40 * (1 if t < .56 else .58 + .42 * (1 - abs(2 * u - 1)))
        return (s * x, y, half_ * (1 - 2 * u) * s)
    tb.sheet(lambda u, v: over_end(u, v, .1715, 0), 8, 5, "brass_dull", soft_to=80)
    tb.sheet(lambda u, v: over_end(u, v, .160, .0030), 8, 5, "velvet_green", soft_to=80)
    tip = Vector((s * 1.785, over_end(.5, 1, .16, .003)[1] + .004, 0))
    # A tassel: a knot, a head, a cord round its neck, and a skirt of threads.
    tb.lathe([(0, .004), (.0055, .002), (.0065, -.003), (.0040, -.008), (.0085, -.012), (.0115, -.018), (.0105, -.025), (.0070, -.0285), (.0085, -.0300), (.0085, -.0335), (.0070, -.0350), (.0105, -.045), (.0135, -.070), (.0140, -.088), (0, -.0865)][::-1],
             tuple(tip), "brass_dull", 14, caps=False, wobble=.10)
LAID = th + RUN + .0001
for x, h in ((-1.085, .34), (1.115, .31)):  # one to each side, so that the hosts and the guest can see each other
    # A stepped foot with a hollow in it, a baluster upside down between two knops, a pan for the wax and a socket.
    tb.lathe([(.060, 0), (.0655, .0015), (.0665, .005), (.0640, .0085), (.0575, .0100), (.0560, .0125), (.0520, .0145), (.0380, .0170), (.0270, .0225), (.0205, .0310), (.0190, .0370)], (x, LAID, .06), "brass", 32, caps=False)
    mid_ = h - .052
    line_ = [(0, .0190), (.004, .0120), (.008, .0105), (.013, .0170), (.019, .0205), (.025, .0170), (.030, .0105), (.036, .0092), (.050, .0100), (.40 * mid_, .0112), (.56 * mid_, .0150), (.66 * mid_, .0178), (.72 * mid_, .0165), (.755 * mid_, .0100),
             (.77 * mid_, .0095), (.785 * mid_, .0145), (.81 * mid_, .0165), (.835 * mid_, .0145), (.85 * mid_, .0092), (.89 * mid_, .0078), (.95 * mid_, .0085), (mid_ - .004, .0120)]
    tb.lathe([(rr, .0370 + y) for y, rr in line_ if y < mid_ - .036] + [(.0100, h - .044), (.0125, h - .038), (.0220, h - .032), (.0345, h - .0275), (.0385, h - .0225), (.0375, h - .0210), (.0330, h - .0235), (.0215, h - .0265), (.0165, h - .0245),
              (.0150, h - .0170), (.0162, h - .0060), (.0185, h - .0015), (.0180, h), (.0140, h - .0010), (.0135, h - .012)], (x, LAID, .06), "brass", 22, caps=False)
    # The candle has burned a hollow in itself, and its lip has begun to go on one side.
    base_ = LAID + h - .012
    tb.lathe([(.0128, 0), (.0120, .020), (.0116, .188), (.0108, .198), (.0088, .200), (.0050, .1935), (0, .1925)], (x, base_, .06), "white", 18, wobble=.04, caps=False)
    tb.curve([(x, base_ + .1915, .06), (x + .0004, base_ + .201, .06), (x + .002, base_ + .206, .061)], .0013, "ink", seg=6, steps=2)
    y = (x, base_ + .200, .06)
    r.spot("flame", (x, y[1], TZ + .06), name="candle", size=[.028, .075, .028], light=dict(colour="#ffb060", power=1.1, reach=3.2, bulb=.05))
    r.light((x, y[1] + .12, TZ + .06), "#ffb060", .55, 4)


def sweep(p, m, stations, mat, seg=7):
    """A flat bar of cutlery: stations of (along, half width, half thickness, height)."""
    loft(p, [[m @ Vector((w * squash(math.cos(a), .8), y + t * squash(math.sin(a), .8), z)) for a in [(j + .5) / seg * 2 * math.pi for j in range(seg)]] for z, w, t, y in stations], mat, soft_to=62)


# The end that is held is the same on all of them: a rounded tongue, narrowing to a stalk that arches off the cloth.
TONGUE = [(-.1000, .0030, .0007, .0018), (-.0985, .0068, .0011, .0018), (-.0940, .0093, .0014, .0018), (-.0850, .0102, .0016, .0020), (-.0680, .0086, .0017, .0026), (-.0420, .0057, .0018, .0049), (.0000, .0033, .0019, .0100)]


def fork(p, at, yaw=0, k=1.0):
    """Handle towards you, tines away."""
    m = place((at[0], at[1] + .0012, at[2]), (0, yaw, 0), k)
    sweep(p, m, TONGUE + [(.0190, .0034, .0019, .0106), (.0290, .0050, .0016, .0099), (.0365, .0088, .0013, .0081), (.0440, .0116, .0011, .0060), (.0530, .0124, .0010, .0042), (.0600, .0122, .0009, .0034), (.0616, .0115, .0003, .0033)], "chrome")
    for x in (-.0101, -.0034, .0034, .0101):
        sweep(p, m @ Matrix.Translation((x, 0, 0)), [(.0590, .0022, .0009, .0034), (.0740, .0021, .0011, .0028), (.0880, .0016, .0010, .0044), (.0995, .0004, .0004, .0080)], "chrome", 5)


def knife(p, at, yaw=0, k=1.0, blade=-1):
    """blade: which side its edge is on. A hollow handle, a bolster, and a blade that is thick along the back and nothing at the edge."""
    m = place((at[0], at[1] + .0012, at[2]), (0, yaw, 0), k)
    sweep(p, m, [(-.1120, .0030, .0010, .0046), (-.1105, .0068, .0030, .0046), (-.1050, .0092, .0042, .0046), (-.0900, .0098, .0046, .0046), (-.0600, .0088, .0044, .0046), (-.0300, .0074, .0039, .0046), (-.0130, .0062, .0033, .0046),
                 (-.0110, .0072, .0040, .0046), (-.0060, .0072, .0040, .0046), (-.0030, .0056, .0028, .0046), (.0050, .0050, .0015, .0046)], "chrome", 8)
    ring = []
    for z, back, edge in ((.0020, -.0046, .0046), (.0100, -.0056, .0078), (.0250, -.0060, .0103), (.0550, -.0060, .0111), (.0820, -.0058, .0107), (.0980, -.0051, .0092), (.1080, -.0037, .0066), (.1145, -.0016, .0032), (.1165, .0002, .0012)):
        t = .0011 if z < .11 else .0006
        row = [(back, t), (back + (edge - back) * .45, t * .9), (edge, .0002), (edge, -.0002), (back + (edge - back) * .45, -t * .9), (back, -t)]
        ring.append([m @ Vector((blade * x, .0046 + y, z)) for x, y in (row if blade < 0 else row[::-1])])
    loft(p, ring, "chrome", soft_to=40)


def spoon(p, at, yaw=0, k=1.0):
    m = place((at[0], at[1] + .0012, at[2]), (0, yaw, 0), k)
    sweep(p, m, TONGUE + [(.0200, .0034, .0019, .0108), (.0320, .0042, .0017, .0100), (.0385, .0062, .0014, .0090), (.0430, .0085, .0009, .0083), (.0455, .0092, .0004, .0080)], "chrome")
    # The bowl: an egg, blunt end to the stalk, its lip dipping towards the point.
    n = 18

    def bowl(rr, low):
        return [m @ Vector((.0208 * rr * math.cos(a) * (1 - .10 * math.sin(a)), .0070 - .0012 * rr * math.sin(a) - .0058 * (1 - rr * rr) - low, .0725 + .0315 * rr * math.sin(a))) for a in [j / n * 2 * math.pi for j in range(n)]]
    p.loft([[bowl(0, .0010)[0]], bowl(.62, .0010), bowl(.985, .0008), bowl(1, .0001), bowl(.965, 0), bowl(.74, 0), bowl(.40, 0), [bowl(0, 0)[0]]], "chrome")


def china(p, at, r_, rim=True, seg=46, foot=True):
    """A plate as it is thrown: a foot to stand on, a well, a green border and a gilded lip."""
    if not rim:
        p.lathe([(r_ * .54, 0), (r_ * .58, 0), (r_ * .61, .0045), (r_ * .96, .0165), (r_, .0200), (r_ * .992, .0222), (r_ * .955, .0205), (r_ * .68, .0100), (r_ * .60, .0082), (0, .0082)], at, "white", seg)
        return
    p.lathe(([(0, .0042), (r_ * .505, .0040), (r_ * .530, .0004), (r_ * .550, 0), (r_ * .570, .0006)] if foot else [(0, .0040), (r_ * .515, .0038), (r_ * .560, 0)] if seg == 30 else [(r_ * .585, 0)]) + [(r_ * .61, .0045), (r_ * .985, .0186)], at, "white", seg, caps=False, colour=lambda q: "#c9c3b8" if (foot or seg == 30) and math.hypot(q.x - at[0], q.z - at[2]) < r_ * .535 else "#ffffff")
    p.lathe([(r_ * .985, .0186), (r_, .0204), (r_ * .974, .0217)], at, "brass", seg, caps=False)
    p.lathe([(r_ * .974, .0217), (r_ * .84, .0160)], at, "china_green", seg, caps=False)
    p.lathe([(r_ * .84, .0160), (r_ * .825, .0157)], at, "brass", seg, caps=False)
    p.lathe([(r_ * .825, .0157), (r_ * .70, .0104), (r_ * .60, .0082), (0, .0082)], at, "white", seg, caps=False)


def standing_napkin(p, at, yaw, k=1.0):
    """A bishop's mitre: starched, folded to two points, one leaf tucked slantwise into the other, and opened below until it stands."""
    m, N, T = place(at, (0, yaw, 0), k), 24, p.room.tiles("starched")[0]

    def wall(a, y, out):
        """Round the hat, at a height: wider than it is deep, bellied, and its two leaves leaning together above."""
        t = y / .140
        wide, deep = .0500 * (1 - .10 * t) + out, .0325 * (1 + .55 * t - .85 * t * t) + out
        return m @ Vector((wide * squash(math.cos(a), .92), y, deep * squash(math.sin(a), .92)))

    peak = lambda a: .050 + .090 * (1 - abs(math.degrees(a) % 180 - 90) / 90) ** 1.08
    ways = [i / N * 2 * math.pi for i in range(N)]
    run_ = [i / N * .270 for i in range(N + 1)]
    # Outside: a cuff turned up round the foot, the wall, a hem along the slope of both leaves; then over the edge and down inside.
    rows, uvs, shade = [], [], []
    for a, s in zip(ways + ways[:1], run_):
        h_ = peak(a)
        line = [(0, .0030, .62), (.0060, .0034, .86), (.0232, .0032, .98), (.0242, .0004, .66), (.0320, 0, .90)]
        line += [(.032 + (h_ - .032) * v, 0, c_) for v, c_ in ((.45, .96), (.905, 1), (.920, .74), (.935, 1), (1, 1))]
        line += [(h_ - .0006, -.0022, .92), (.032 + (h_ - .032) * .5, -.0022, .52), (.020, -.0022, .22)]
        rows.append([wall(a, y, out) for y, out, _ in line])
        shade.append([c_ for *_, c_ in line])
        uvs.append([(s, y if j < 11 else .30 - y) for j, (y, *_) in enumerate(line)])
    woven(p, rows[:-1], uvs, "starched", shade=shade[:-1], around=True, turn=True, soft_to=48)
    p.mesh([wall(a, .021, -.0020) for a in ways], [range(N)], "starched", closed=False, colour="#4a4a4a")
    # The corner of one leaf, across the front and into the other.
    flap = []
    for i in range(9):
        a = math.radians(158 - 136 * i / 8)
        up_ = min(.030 + .066 * i / 8, peak(a) - .010)
        flap.append([(a, .0236, .0024), (a, (.0236 + up_) / 2, .0027), (a, up_ - .0065, .0027), (a, up_ - .0055, .0027), (a, up_ - .0045, .0027), (a, up_, .0025), (a, up_, .0002)])
    woven(p, [[wall(*q) for q in row] for row in flap], [[(.27 * (q[0] / 6.283) + q[1] * .7, q[1]) for q in row] for row in flap], "starched", shade=[[.86, 1, 1, .74, 1, .97, .62]] * 9, turn=False, soft_to=48)


def brim(p, at, y, r_, w, seg):
    """Where glass is seen on its edge it is bright: a rounded rim, r_ from the middle and w each way."""
    p.lathe([(r_ + w, y - w * 1.1), (r_ + w * .7, y + w * .5), (r_ - w, y)], at, "crack", seg, caps=False)


def goblet(p, at, h, r_, fill=None):
    """Blown in one: a foot that rises to the stem, a waist, a bowl that closes a little towards its lip, and an inside to match."""
    p.lathe([(r_ * .95, 0), (r_ * .93, .0022), (r_ * .42, .0046), (.0056, .0100), (.0034, h * .20), (.0040, h * .38), (.0074, h * .420), (r_ * .46, h * .460), (r_ * .78, h * .540), (r_ * .97, h * .660),
             (r_, h * .770), (r_ * .895, h), (r_ * .862, h * .999), (r_ * .965, h * .770), (r_ * .89, h * .625), (r_ * .52, h * .490), (0, h * .452)], at, "glass_clear", 20, caps=False)
    brim(p, at, h, r_ * .8785, r_ * .0165, 20)
    if fill:
        p.lathe([(0, h * .455), (r_ * .51, h * .492), (r_ * .88, h * .627), (r_ * .938, h * .706), (0, h * .702)], at, fill, 20, caps=False)


# A place for each of four hosts, along the side that looks at the guest. From the outside in, as one eats: on the left the fork
# for the salad, then the one for the dinner; on the right the spoon, then the knife with its edge to the plate. Bread is on
# the left, over the forks, with a small knife across it; what one drinks from is on the right, over the knife. All of it an inch from the edge.
for i, x in enumerate(PLACES):
    z = -.405
    china(tb, (x, th, z), .135, seg=44, foot=False)
    standing_napkin(tb, (x, th + .0085, z - .005), 180)
    fork(tb, (x - .165, th, z - .022), 0, 1.0)
    fork(tb, (x - .197, th, z - .034), 0, .88)
    knife(tb, (x + .163, th, z - .012), 0, 1.0)
    spoon(tb, (x + .197, th, z - .030), 0, .95)
    china(tb, (x - .200, th, z + .165), .075, seg=32, foot=False)
    knife(tb, (x - .195, th + .0085, z + .165), 62, .60)
    goblet(tb, (x + .160, th, z + .165), .178, .037, "water_glass")
    goblet(tb, (x + .235, th, z + .125), .165, .031)


# The guest's own place, laid from its side of the table, in its size.
place_ = place((0, th, .385), (0, 180, 0))


def folded(p, y=.0149, at=(0, 0), yaw=180):
    """The guest's napkin, drawn through its ring: a fan of pleats on the one side, two shorter ones over it, and a tuft on the other."""
    m = place((at[0], y - .0067, at[1]), (0, yaw, 0), (1.32, 1.15, 1.32))

    def fan(way, long_, spread, pleats, high, low, hem):
        """way: 1 towards the one who sits there, -1 away. high: how far off the plate it starts, and low, where it ends."""
        n, rows, uvs, shade = 4 * pleats, [], [], []
        steps = [0, .16, .42, .72, .91, .935, .96, 1] if way > 0 and pleats > 4 else [0, .30, .70, 1]
        for i in range(n + 1):
            u = i / n * 2 - 1
            a, fold = u * math.radians(spread), math.sin(i / 4 * 2 * math.pi)
            row, tone, at_ = [], [], []
            for t in steps:
                far = .006 + long_ * t * (1 - .10 * u * u) + .004 * fold * t
                deep = (.0022 + .0052 * min(1, t * 1.6)) * (1 - .25 * t)
                x = u * .0125 * (1 - t) + math.sin(a) * far
                rest = low + (high - low) * (1 - min(1, t / .55)) ** 1.8 + .0045 * max(0, math.hypot(x, far) / .10 - .78) * 4
                row.append(m @ Vector((x, rest + deep * (1 + fold), way * math.cos(a) * far)))
                tone.append((.74 + .24 * (1 + fold)) * (.55 + .45 * min(1, t * 2.5)) * (.76 if t == .935 and hem else 1))
                at_.append((u * .10 * (.3 + .7 * t), far))
            rows.append(row), shade.append(tone), uvs.append(at_)
        woven(p, rows, uvs, "starched", shade=shade, turn=way > 0, soft_to=75)

    fan(1, .100, 40, 7, .0100, .0004, True)
    fan(1, .082, 25, 4, .0140, .0062, True)
    fan(-1, .052, 44, 5, .0110, .0010, True)
    # The gathers go through the ring, and the ring is a band with a bead along each edge.
    p.loft([[m @ Vector((w * math.cos(a) * (1 + .10 * math.cos(6 * a)), .0118 + h_ * math.sin(a), z)) for a in [k / 12 * 2 * math.pi for k in range(12)]] for z, w, h_ in ((-.018, .0135, .0085), (-.008, .0125, .0100), (.008, .0125, .0100), (.018, .0135, .0085))], "starched", colour="#b0b0b0")
    p.lathe([(.0148, -.0100), (.0168, -.0112), (.0180, -.0098), (.0165, -.0076), (.0165, .0076), (.0180, .0098), (.0168, .0112), (.0148, .0100), (.0148, -.0100)], tuple(m @ Vector((0, .0122, 0))), "brass", 20, (90, yaw - 180, 0), caps=False, scale=(1.05, 1, .72))


def in_pieces(p, r_, n=6, m=6):
    """The same plate, dropped: it broke from where it struck, in wedges and a few bits of the middle, and each lies a little out from its place."""
    luck = random.Random(4)
    crown_ = [(.31, .0082), (.60, .0082), (.70, .0104), (.825, .0157), (.84, .0160), (.974, .0217), (1.0, .0204)]
    glaze = ["white", "white", "white", "brass", "china_green", "brass"]
    under = [(.31, .0014), (.56, .0010), (.985, .0186)]

    def shard(top, bottom, a, b, m_, way):
        """Between two cracks, each a way round for every ring of it."""
        on = lambda q, t, y: way @ Vector((math.cos(t) * q * r_, y, math.sin(t) * q * r_))
        at_ = lambda edge, q: edge[0] + (edge[1] - edge[0]) * q + edge[2] * math.sin(q * edge[3] + edge[4])
        def put(pts, faces, mat, out, **kw):
            i, j, k = faces[0][:3]
            turn = (pts[j] - pts[i]).cross(pts[k] - pts[i]).dot(way.to_3x3() @ Vector(out)) < 0
            p.mesh(pts, [f_[::-1] if turn else f_ for f_ in faces], mat, closed=False, uv="box", **kw)

        rows = {s: [[on(q, at_(a, q) + (at_(b, q) - at_(a, q)) * i / m_, y) for i in range(m_ + 1)] for q, y in ring] for s, ring in ((1, top), (0, bottom))}
        strip = lambda lo, hi: (lo + hi, [(i, i + 1, m_ + 2 + i, m_ + 1 + i) for i in range(m_)])
        mid_ = (at_(a, 1) + at_(b, 1)) / 2
        far = (math.cos(mid_), 0, math.sin(mid_))
        for k, mat in enumerate(glaze[:len(top) - 1]):
            put(*strip(rows[1][k], rows[1][k + 1]), mat, (0, 1, 0))
        for k in range(len(bottom) - 1):
            put(*strip(rows[0][k], rows[0][k + 1]), "white", (0, -1, 0))
        put(*strip(rows[0][0], rows[1][0]), "white", [-c for c in far])
        put(*strip(rows[0][-1], rows[1][-1]), "brass", far)
        for i, s in ((0, 1), (m_, -1)):  # the broken edge
            ring = [row[i] for row in rows[1]] + [row[i] for row in rows[0]][::-1]
            t_ = at_(a if i == 0 else b, .6)
            put(ring, [list(range(len(ring)))], "white", (s * math.sin(t_), 0, -s * math.cos(t_)), colour="#d8d0c0")

    cut = [((j + luck.uniform(-.26, .26)) / n * 6.283, j / n * 6.283 + luck.uniform(-.28, .28), luck.uniform(.03, .07), luck.uniform(4, 8), luck.uniform(0, 6)) for j in range(n)]
    cut = [(a0, a0 + (a1 - a0) * .5, *rest) for a0, a1, *rest in cut]
    for j in range(n):
        a, b = cut[j], cut[(j + 1) % n]
        if j == n - 1:
            b = (b[0] + 6.283, b[1] + 6.283, *b[2:])
        mid, out = (a[1] + b[1]) / 2, luck.uniform(.012, .034)
        shard(crown_, under, a, b, m, place((math.cos(mid) * out, .0004, math.sin(mid) * out), (luck.uniform(-1.5, 1.5), luck.uniform(-9, 9), luck.uniform(-1.5, 1.5))))
    for j in range(3):
        a, b = [((j + d) * 2.094 + .5, (j + d) * 2.094 + .4, .10, 7, (j + d) % 3) for d in (0, 1)]
        shard([(.012, .0082), (.30, .0082)], [(.012, .0014), (.30, .0014)], a, b, 3, place((math.cos((j + .5) * 2.094 + .5) * .006, .0002, math.sin((j + .5) * 2.094 + .5) * .006), (0, luck.uniform(-6, 6), 0)))


# A plate to stand the plate on, of brass, as the first thing that is laid and the last that goes.
tb.lathe([(.150, 0), (.160, 0), (.168, .0030), (.226, .0085), (.2335, .0076), (.2362, .0086), (.2362, .0104), (.2335, .0118), (.2300, .0110), (.2270, .0098), (.2220, .0106), (.2190, .0100), (.170, .0050), (0, .0046)], (0, th, .385 - .055), "brass", 60)
HERE_ = (0, th + .0049, TZ + .385 - .055)
gp = r.part("guest_plate", HERE_, loose=True, shatter=dict(of="china", broken="guest_plate_broken", mends=600, count=26, open=True))
china(gp, (0, 0, 0), .165, seg=52)
folded(gp)
gb = r.part("guest_plate_broken", HERE_, loose=True, smooth_angle=30)
in_pieces(gb, .165)
folded(gb, .0245, (.012, -.006), 163)
fork(tb, tuple(place_ @ Vector((-.268, 0, .005))), 180, 1.35)
fork(tb, tuple(place_ @ Vector((-.314, 0, -.010))), 180, 1.18)
knife(tb, tuple(place_ @ Vector((.266, 0, .010))), 180, 1.35)
spoon(tb, tuple(place_ @ Vector((.312, 0, -.004))), 180, 1.28)
# Its card: a fold of stiff paper with the shape of it on, since it cannot read.
m = place((.335, th, .175), (0, 172, 0))
card_ = [(0, .0226), (.0140, .0196), (.0350, .0112), (.0520, .0034), (.0565, .0010), (.0578, 0)]                 # how far out it is, so high up: it bows a little
tb.loft([[m @ Vector((x, y, z)) for y, z in card_] + [m @ Vector((x, y, -z)) for y, z in card_[-2::-1]] + [m @ Vector((x, y - .0004 - .0012 * (y > .05), -max(0, z - .0011))) for y, z in card_[:-1]] + [m @ Vector((x, y - .0004 - .0012 * (y > .05), max(0, z - .0011))) for y, z in card_[-2::-1]] for x in (-.050, .050)],
        "white", soft=False, soft_to=40)
out_at = lambda y: next(z0 + (z1 - z0) * (y - y0) / (y1 - y0) for (y0, z0), (y1, z1) in zip(card_, card_[1:]) if y <= y1)
up_ = lambda x, y: m @ Vector((x, y, out_at(y) + .0012))
car_ = [(-.036, .020), (-.037, .029), (-.030, .032), (-.021, .033), (-.011, .042), (.006, .043), (.016, .035), (.030, .032), (.036, .027), (.037, .020)]
tb.mesh([up_(x, y) for x, y in car_], [range(len(car_))], "ink", closed=False)
for x in (-.021, .021):
    tb.mesh([up_(x + .0070 * math.cos(a), .0195 + .0070 * math.sin(a)) + Vector((0, 0, 0)) for a in [k / 12 * 2 * math.pi for k in range(12)]], [range(12)], "ink", closed=False)


# A carving fork for whoever has to deal with the brake disc. It is as sharp as it looks.
cf = r.part("carving_fork", (-.955, th + .0003, TZ - .40), (0, 4, 0), smooth_angle=50,
            grab=dict(name="Carving fork", mass=.15, tags_out=["Projectile", "Weapon", "Damage", "DamageSharp"], tip=[0, .012, .13], radius=.03, sounds=["tink_1", "metal_1"], volume=.3))
m = Matrix()
sweep(cf, m, [(-.150, .003, .003, .0075), (-.147, .0095, .0062, .0075), (-.110, .0110, .0072, .0075), (-.060, .0085, .0064, .0075), (-.032, .0090, .0066, .0075), (-.030, .0060, .0050, .0075)], "ink", 10)
cf.lathe([(.0085, 0), (.0100, .002), (.0100, .009), (.0085, .011)], (0, .0075, -.035), "brass", 14, (90, 0, 0))
sweep(cf, m, [(-.026, .0052, .0045, .0075), (.000, .0040, .0036, .0078), (.018, .0060, .0030, .0082), (.030, .0150, .0026, .0084), (.040, .0168, .0024, .0082)], "chrome", 8)
for s in (-1, 1):
    sweep(cf, Matrix.Translation((s * .0132, 0, 0)), [(.036, .0034, .0024, .0082), (.070, .0030, .0022, .0068), (.110, .0024, .0019, .0082), (.140, .0014, .0013, .0125), (.148, .0004, .0004, .0140)], "chrome", 6)
# Water, for the staff, or for accidents.
cr = r.part("carafe", (-.80, th + .0003, TZ + .23), grab=dict(name="Water", mass=.8, pour=dict(lip=[0, .232, .036], tags=["Water", "Wet"]), sounds=["glass_0", "glass_1"], volume=.4, home_after=60),
            shatter=dict(of="glass", broken="carafe_broken", mends=300, count=30))
cr.lathe([(0, .004), (.036, .0), (.044, .002), (.052, .016), (.0555, .050), (.050, .092), (.032, .132), (.0215, .165), (.0205, .190), (.0265, .218), (.0335, .232), (.0322, .2334),
          (.0250, .219), (.0188, .190), (.0198, .166), (.0300, .1335), (.0478, .093), (.0532, .050), (.0500, .020), (.040, .0110), (0, .0095)], (0, 0, 0), "bottle", 34, caps=False)
brim(cr, (0, 0, 0), .2322, .0329, .0009, 40)
cr.lathe([(.0205, .1700), (.0222, .1712), (.0230, .1735), (.0222, .1758), (.0203, .1770)], (0, 0, 0), "crack", 36, caps=False)                       # a ring round its neck, to hold it by
cr.lathe([(.0370, .0004), (.0440, .0016), (.0490, .0070)], (0, 0, 0), "crack", 40, caps=False)                                                       # and all the glass there is in its foot
cr.lathe([(.0315, .1310), (.0303, .1296), (.0270, .1290), (0, .1290)], (0, 0, 0), "crack", 36, caps=False, scale=(.985, 1, .985))
cr.lathe([(0, .0105), (.0395, .0118), (.0488, .0206), (.0520, .050), (.0466, .092), (.0303, .1285)], (0, 0, 0), "water_glass", 32, caps=False)
# Dropped, it is its own foot, a puddle and splinters. This is laid wherever that happened.
cb = r.part("carafe_broken", (-.80, th + .0003, TZ + .23), loose=True)
cb.lathe([(.150, .0008), (.146, .0022), (0, .0024)], (.02, 0, .01), "water_glass", 26, caps=False, wobble=.22)
cb.lathe([(0, .0060), (.036, .0052), (.044, .0055), (.052, .0190), (.0500, .0200), (.040, .0105), (0, .0105)], (0, 0, 0), "bottle", 36, caps=False)
brim(cb, (0, 0, 0), .0200, .0510, .0009, 36)
strewn(cb, [(math.cos(k * 2.4) * (.07 + .012 * k), .0022, math.sin(k * 2.4) * (.07 + .012 * k)) for k in range(10)], .026)
# And what the guest lights its cigars with: pushed in, waited for, and popped out again. It stands on its knob, and it is hot.
tb.lathe([(.030, 0), (.0405, .0008), (.0450, .0040), (.0468, .0072), (.0474, .0086), (.0462, .0096), (.0440, .0062), (.0405, .0036), (0, .0032)], (.60, th, .27), "brass", 48, caps=False)
lg = r.part("car_lighter", (.60, th + .0034, TZ + .27), grab=dict(name="Cigarette lighter", mass=.05, tags_out=["Fire", "Hot"], tip=[0, .044, 0], radius=.035, sounds=["click"], home_after=90))
lg.lathe([(0, 0), (.0088, 0), (.0112, .0014), (.0118, .004), (.0118, .0125), (.0104, .0142), (.0088, .0142)], (0, 0, 0), "ink", 32, caps=False)
lg.lathe([(.0088, .0142), (.0121, .0143), (.0125, .0147), (.0125, .0159), (.0121, .0163), (.0092, .0166), (.0092, .0328), (.0100, .0336), (.0101, .0414), (.0098, .0423), (.0093, .0423), (.0090, .0414), (.0088, .0382)], (0, 0, 0), "chrome", 32, caps=False)
lg.lathe([(.0088, .0384), (0, .0384)], (0, 0, 0), "ink", 32, caps=False)
# What glows is a ribbon wound on its edge, six times round, with dark between; hottest halfway out, and hardly at all where it is held.
wound = [k * math.tau / 14 for k in range(6 * 14 + 1)]
hot = lambda q: mix(mix("#ffd08a", "#e04a22", max(0, min(1, abs(math.hypot(q.x, q.z) - .0042) / .0040))), "#3a0c06", max(0, min(1, (.0406 - q.y) / .0020)) * .85)
for a, b in (((-.00034, .0406), (.00034, .0406)), ((.00034, .0406), (.00034, .0386)), ((-.00034, .0386), (-.00034, .0406))):                            # its edge, and its two sides
    lg.mesh([(math.cos(t) * (.0011 + .00113 * t / math.tau + d), y, math.sin(t) * (.0011 + .00113 * t / math.tau + d)) for t in wound for d, y in (a, b)],
            [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(len(wound) - 1)], "coil", closed=False, colour=hot)
lg.lathe([(.0010, .0384), (.0010, .0408), (.0007, .0411), (0, .0412)], (0, 0, 0), "chrome", 10, caps=False)


def poured(p, path, mat, high=.0030, bridge=.026, steps=4):
    """A sauce, let run from a spoon: it lies on whatever is under it, closes a narrow gap, and goes down to nothing at its edges.
    path: (x, z, half of how wide it is there)."""
    under = BVHTree.FromBMesh(p.bm)
    line, wide = through([(x, 0, z) for x, z, _ in path], [w for *_, w in path], steps)
    n, across = len(line), (-1, -.62, 0, .62, 1)
    way = [(line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized() for i in range(n)]
    side = [Vector((-t.z, 0, t.x)) for t in way]
    run_ = [0]
    for a, b in zip(line, line[1:]):
        run_.append(run_[-1] + (b - a).length)
    rows = []
    for c in across:
        hit = []
        for q, w, s in zip(line, wide, side):
            down = under.ray_cast(q + s * c * w + Vector((0, .3, 0)), Vector((0, -1, 0)))[0]
            hit.append(down.y if down else .009)
        top = [max([hit[i]] + [hit[j] - 2.2 * abs(run_[i] - run_[j]) for j in range(n)] +
                   [hit[j] + (hit[k] - hit[j]) * (run_[i] - run_[j]) / (run_[k] - run_[j]) - .0003 for j in range(i) for k in range(i + 1, n) if run_[k] - run_[j] < bridge]) for i in range(n)]
        for _ in range(2):
            top = [top[0]] + [max(hit[i], (top[i - 1] + 2 * top[i] + top[i + 1]) / 4) for i in range(1, n - 1)] + [top[-1]]
        rows.append([y + .0004 + (high * (1 - c * c) ** .5 if abs(c) < 1 else 0) * min(1, wide[i] / .006) for i, y in enumerate(top)])
    for edge_, beside in ((0, 1), (4, 3)):  # against something higher it ends in that, or its underside would come through its top
        rows[edge_] = [min(a, b) for a, b in zip(rows[edge_], rows[beside])]
    p.loft([[tuple(line[i] + side[i] * c * wide[i] + Vector((0, rows[k][i], 0))) for k, c in enumerate(across)] + [tuple(line[i] + Vector((0, min(rows[2][i] - high, rows[0][i], rows[4][i]) - .0012, 0)))] for i in range(n)], mat)


def swipe(p, path, mat, seed=1, lanes=4, high=.0007):
    """What a knife, or a tongue, leaves of a sauce: a few thin lanes side by side, and no two as long."""
    luck, wide = random.Random(seed), sum(w for *_, w in path) / len(path)
    line, _ = through([(x, 0, z) for x, z, _ in path], 0, 2)
    n = len(line)
    for k in range(lanes):
        off, lo, hi = (k / (lanes - 1) - .5) * 2 * wide, luck.randrange(0, max(1, n // 3)), n - luck.randrange(0, max(1, n // 3))
        lane = []
        for i in range(lo, hi):
            d = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized()
            t = (i - lo) / max(1, hi - lo - 1)
            lane.append((line[i].x - d.z * off * (1 - .25 * t), line[i].z + d.x * off * (1 - .25 * t), max(.0008, wide / lanes * luck.uniform(.8, 1.35) * (1 - .75 * t ** 2) * (.5 if i == lo else 1))))
        poured(p, lane, mat, high, steps=1)


def puddle(p, x, z, far, mat, high=.0026, seed=1, slope=1.1, n=20):
    """Something that melted where it lies: over whatever is under it, with an edge that is round and not a circle."""
    under, off = BVHTree.FromBMesh(p.bm), seed * 1.7
    spots = [(0, 0)] + [(k, i) for k in (.38, .68, .90, 1) for i in range(n)]
    at = []
    for k, i in spots:
        a = i / n * 2 * math.pi
        d = k * far * (1 + .13 * math.sin(2 * a + off) + .09 * math.sin(3 * a + 2 * off) + .05 * math.sin(5 * a + off))
        at.append(Vector((x + math.cos(a) * d, 0, z + math.sin(a) * d)))
    hit = [(lambda h_: h_.y if h_ else 0)(under.ray_cast(q + Vector((0, .3, 0)), Vector((0, -1, 0)))[0]) for q in at]
    top = [max(h_ - slope * (q - w).length for w, h_ in zip(at, hit)) + .0003 + high * (1 - k ** 3) ** .6 for q, (k, _) in zip(at, spots)]
    ring = lambda k, i: 1 + k * n + i % n
    faces = [(0, ring(0, i + 1), ring(0, i)) for i in range(n)] + [(ring(k, i), ring(k, i + 1), ring(k + 1, i + 1), ring(k + 1, i)) for k in range(3) for i in range(n)]
    p.mesh([(q.x, y, q.z) for q, y in zip(at, top)], faces, mat, closed=False, _round=True)


def dish(name, x, z, food, left=None, r_=.15, drink=False, **kw):
    """A plate of something, and the plate after it has been."""
    n = f"dish_{name}"
    on = LAID if abs(z) < .10 else th + .0002
    p = r.part(n, (x, on, TZ + z), edible=dict(stages=[n + "_gone"], returns=25, name="", drink=drink or None, crumbs="sparks" if not drink else "drops", **kw), smooth_angle=50)
    if not drink:
        china(p, (0, 0, 0), r_)
    food(p)
    q = r.part(n + "_gone", (x, on, TZ + z), loose=True)
    if drink:
        food(q, empty=True)
    else:
        china(q, (0, 0, 0), r_, seg=30, foot=False)
        left(q)


def butter(p, at, rot=(0, 24, 0), k=1.0):
    p.box((.024 * k, .011 * k, .022 * k), at, "cream_sauce", rot, bevel=.003, segments=2)


def tyre_slab(p, a0, a1, m=Matrix(), blocks=0, sear=()):
    """Some of a tyre, laid on its side and cut across: black outside, rare within, with its two belts showing at the cut."""
    # Its section, out from the axle and up: bead, side, shoulder, tread, shoulder, side, bead; then the inside, where the meat is.
    rind = [(.046, 0), (.056, -.001), (.074, .001), (.088, .005), (.0915, .012), (.0920, .029), (.088, .036), (.074, .040), (.056, .042), (.046, .041), (.046, .036), (.060, .035), (.074, .033), (.0815, .029), (.0815, .012), (.074, .008), (.060, .006), (.046, .005)]
    flesh = [(.0475, .0045), (.060, .0055), (.074, .0075), (.0820, .0115), (.0820, .0295), (.074, .0335), (.060, .0355), (.0475, .0365)]
    turn_ = lambda a, q: m @ Vector((math.sin(a) * q[0], .0120 + q[1], math.cos(a) * q[0] - .058))
    n = max(1, round((a1 - a0) / .15))
    loft(p, [[turn_(a0 + (a1 - a0) * i / n, q) for q in rind] for i in range(n + 1)][::-1], "tyre")
    home, mid = m.inverted(), (.0665, .0205)

    def rare(c):
        v = home @ c
        x, y = math.hypot(v.x, v.z + .058) - mid[0], v.y - .012 - mid[1]
        k = max(abs(x) / .017, abs(y) / .0155)
        k += .10 * math.sin(x * 900 + y * 500)
        return mix("#d4525c", "#6e3a2c", max(0, min(1, (k - .35) / .6)))
    into = lambda k: [(mid[0] + (x - mid[0]) * k, mid[1] + (y - mid[1]) * k) for x, y in flesh]
    e = .010 if a1 - a0 < .3 else .008
    p.loft([[turn_(a, q) for q in into(k)] for a, k in ((a0 + .002, .42), (a0 + .003, .80), (a0 + e, 1), (a1 - e, 1), (a1 - .003, .80), (a1 - .002, .42))], "cream_sauce", colour=rare)
    for a, s in ((a0, -1), (a1, 1)):
        for lo, hi, m_ in ((.0832, .0848, "brass"), (.0872, .0888, "cast")):
            line = [turn_(a + s * .012, (rr, y)) for rr, y in ((lo, .013), (lo, .028), (hi, .028), (hi, .013))]
            b = bmesh.new()
            b.faces.new([b.verts.new(q) for q in line])
            b.normal_update()
            if b.faces[:][0].normal.dot(turn_(a + s * .1, (.07, .02)) - turn_(a, (.07, .02))) < 0:
                bmesh.ops.reverse_faces(b, faces=b.faces[:])
            p._take(b, m_, Matrix())
    for i in range(blocks):
        a = a0 + (a1 - a0) * (i + .5) / blocks
        for j, y in enumerate((.0125, .0205, .0285)):
            aa = a + (.035 if j == 1 and blocks > 1 else 0)
            q = m @ place((math.sin(aa) * .0928, .012 + y, math.cos(aa) * .0928 - .058), (0, math.degrees(aa), 14 * (j - 1)))
            p.mesh([tuple(q @ Vector((x * k, y_ * k, z_))) for z_, k in ((-.0020, 1), (.0022, .80)) for x, y_ in ((-.0052, -.0029), (.0052, -.0029), (.0052, .0029), (-.0052, .0029))],
                   [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "tyre", closed=False)
    for a in sear:
        p.box((.0045, .0030, .034), tuple(turn_(a, (.066, .0418))), "ink", (4, math.degrees(a) + 32, 0), bevel=.0005)
    return turn_


def steak(p):
    """A slab cut out of a tyre and laid on its side, seared, and carved as far as somebody got: three slices have gone over."""
    puddle(p, -.004, .002, .073, "jus", .0032, 1, n=36)
    turn_ = tyre_slab(p, -1.05, .16, blocks=8, sear=[-.86 + .27 * i for i in range(4)])
    for a, tip in ((.40, 27), (.66, 35), (.93, 42)):
        foot = turn_(a, (.069, 0))
        lie = Matrix.Translation(foot) @ Matrix.Rotation(math.radians(tip), 4, Vector((math.sin(a), 0, math.cos(a)))) @ Matrix.Translation(-foot)
        tyre_slab(p, a - .042, a + .042, lie, blocks=1)
    butter(p, tuple(turn_(-.36, (.068, .0465))), (4, 40, 3))
    # Mash, piped from a star nozzle in one go, and a sprig.
    rosette(p, (-.004, .0090, -.056), .0290, 0, 1.25, 18, 9)
    for a, k in ((35, .0125), (150, .0115), (262, .0120)):
        rosette(p, (-.004 + .036 * math.cos(math.radians(a)), .0088, -.056 + .036 * math.sin(math.radians(a))), k, a)
    sprig(p, (.054, .012, -.066), 30)


def steak_left(p):
    """What there is of a bone in it: the bead, two turns of cord with the rubber gnawed off. A swipe of gravy and the last of the mash."""
    swipe(p, [(-.074, .030, .014), (-.046, .056, .014), (-.004, .064, .014), (.038, .052, .014), (.066, .028, .014)], "jus", 3)
    puddle(p, .052, -.030, .017, "jus", .0014, 2, n=14)
    turn_ = lambda a, rr, y: (math.sin(a) * rr, .0112 + y, math.cos(a) * rr - .058)
    for k in (0, math.pi):
        p.tube([turn_(-1.0 + 1.9 * i / 26, .062 + .0019 * math.cos(i * 1.1 + k), .0015 + .0019 * math.sin(i * 1.1 + k)) for i in range(27)], .0017, "cast", seg=5, _smooth=True)
    for a0, a1 in ((-1.02, -.74), (.62, .92)):
        ends = [(.0035, .002), (.0066, .006), (.0052, .011), (.0072, .017), (.0050, .022), (.0025, .026)]
        p.tube([turn_(a0 + (a1 - a0) * i / 5, .062, .002) for i in range(6)], [w for w, _ in ends], "tyre", seg=7, _smooth=True)
    swipe(p, [(-.056, -.052, .010), (-.030, -.070, .010), (.008, -.078, .010)], "cream_sauce", 5, 4, .0012)
    rosette(p, (-.046, .0088, -.060), .0125, 20, .60)
    sprig(p, (.054, .010, -.066), 30, n=4)
    crumbs(p, .11, "tyre", 9)


def crumbs(p, far, mat, n, seed=3, y=.0086, size=.0021):
    luck = random.Random(seed)
    for _ in range(n):
        a, d, s = luck.uniform(0, 6.28), far * luck.uniform(.2, .8), size * luck.uniform(.5, 1.2)
        q = place((math.cos(a) * d, y + s * .4, math.sin(a) * d), (luck.uniform(-30, 30), luck.uniform(0, 90), luck.uniform(-30, 30)))
        p.mesh([tuple(q @ Vector(c)) for c in ((s, 0, 0), (-s * .8, 0, s * .7), (-s * .5, 0, -s), (0, s * .9, 0), (0, -s * .7, .2 * s))], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (1, 0, 4), (2, 1, 4), (0, 2, 4)], mat)


def sprig(p, at, yaw, n=9, k=1.0):
    m = place(at, (0, yaw, 0), k)
    p.tube([m @ Vector((-.026 + .0065 * i, .0015 + .004 * math.sin(i * .5), .002 * math.sin(i))) for i in range(9)], .0008, "herb", seg=5)
    for i in range(n):
        t = i / (n - 1)
        s = 1 if i % 2 else -1
        q = Vector((-.020 + .046 * t, .0032 + .0040 * math.sin(t * 4), 0))
        w = .0075 * (1.15 - .6 * t)
        leaf_ = [q, q + Vector((w * .5, .0016, s * w * .55)), q + Vector((w * 1.3, .0010, s * w * 1.1)), q + Vector((w * 1.15, .0014, s * w * .25))]
        for back in (0, 1):
            b = bmesh.new()
            vs = [b.verts.new(m @ v) for v in leaf_]
            b.faces.new(vs if (s > 0) ^ bool(back) else vs[::-1])
            p._take(b, "herb", Matrix())


def deep_plate(p, seg=42):
    p.lathe([(.040, .0084), (.044, .0084), (.047, .014), (.080, .026), (.104, .046), (.112, .062)], (0, 0, 0), "white", seg, caps=False)
    p.lathe([(.112, .062), (.1138, .0652), (.1122, .0668), (.1098, .0655)], (0, 0, 0), "brass", seg, caps=False)
    p.lathe([(.1098, .0655), (.107, .060), (.098, .044), (.076, .029), (0, .024)], (0, 0, 0), "white", seg, caps=False)


def dipstick(p, a, b, wet=.35):
    """Flat steel with its two marks, dark as far as the oil came, and a ring to pull it by. From a to b, and lying as they do."""
    a, b = Vector(a), Vector(b)
    line = lambda t: a + (b - a) * t
    loft(p, [[line(t) + Vector((0, y, z)) for y, z in ((-.0007, -.0030), (.0007, -.0030), (.0007, .0030), (-.0007, .0030))] for t in (0, wet, wet + .01, .5, .75, 1)], "chrome")
    for t in (.14, .30):
        p.box((.0014, .0020, .0068), tuple(line(t)), "ink", bevel=0)
    e, lean_ = line(1), math.degrees(math.atan2((b - a).y, math.hypot((b - a).x, (b - a).z)))
    p.lathe([(.0035, -.004), (.0050, 0), (.0050, .014), (.0038, .018)], tuple(e), "oil_ring", 12, (0, 0, -90 + lean_), caps=True)
    p.tube([(e.x + .033 + .0165 * math.cos(a), e.y + .0030 + .002 * math.cos(a), e.z + .0165 * math.sin(a)) for a in [i / 20 * 2 * math.pi for i in range(21)]], .0030, "oil_ring", seg=8, caps=False)


def soup(p):
    """Motor oil bisque, with its own dipstick, which lies across the rim."""
    deep_plate(p)
    p.lathe([(.1027, .0506), (.1005, .0492), (.0950, .0490), (0, .0490)], (0, 0, 0), "oil", 36, caps=False)  # it climbs a little where it meets the china
    swirl = [((.006 + .0044 * k) * math.cos(k * .62), .0490, (.006 + .0044 * k) * math.sin(k * .62)) for k in range(17)]
    p.curve(swirl, [.0002 + .0030 * math.sin(math.pi * min(1, k / 16)) ** .7 for k in range(17)], "cream_sauce", seg=6, steps=2)
    for x, z, k in ((.079, -.016, .0034), (.074, -.030, .0024), (.066, -.041, .0016), (-.070, -.046, .0028), (-.080, -.032, .0018)):                     # and what dripped off the spoon
        p.lathe([(k, .0489), (k * .8, .0497), (0, .0500)], (x, 0, z), "cream_sauce", 12, caps=False)
    dipstick(p, (-.062, .0495, .030), (.228, .0800, .060))


def soup_left(p):
    """Drunk down to a film, a line round the bowl where it had stood, and the stick to say so."""
    deep_plate(p, 40)
    puddle(p, .006, -.004, .044, "oil", .0016, 2, n=24)
    p.lathe([(.1000, .0476), (.0972, .0444), (.0962, .0442)], (0, 0, 0), "oil", 30, caps=False, colour="#c8a070")
    p.curve([(-.012, .0278, .010), (.002, .0278, .015), (.013, .0278, .007), (.008, .0278, -.004)], [.0006, .0016, .0014, .0005], "cream_sauce", seg=6, steps=3)
    dipstick(p, (-.050, .0310, -.040), (.150, .0800, .030), .22)


def bowl_of(p, seg=42):
    p.lathe([(.050, .0084), (.056, .012), (.086, .024), (.094, .038)], (0, 0, 0), "white", seg, caps=False)
    p.lathe([(.094, .038), (.0958, .0405), (.0942, .0420), (.0920, .0408)], (0, 0, 0), "brass", seg, caps=False)
    p.lathe([(.0920, .0408), (.083, .028), (.054, .0145), (0, .0125)], (0, 0, 0), "white", seg, caps=False)


def peas(p):
    """Twenty lug nuts, five to a wheel."""
    bowl_of(p)
    spots = [(0, 0, 0)] + [(.0265, a, 0) for a in range(0, 360, 60)] + [(.050, a + 14, .1) for a in range(0, 360, 45)] + [(.0150, a + 30, 1.55) for a in (0, 120, 240)] + [(.032, 75, 1.62), (.034, 215, 1.62)]
    for i, (rr, a, up_) in enumerate(spots):
        a = math.radians(a)
        tip = (rng.uniform(-9, 9), rng.uniform(0, 60), rng.uniform(-9, 9)) if up_ < 1 else (rng.uniform(-28, 28), rng.uniform(0, 60), rng.uniform(-28, 28))
        nut(p, (rr * math.cos(a), .0135 + .0115 * up_ + (.004 if rr > .04 else 0), rr * math.sin(a)), tip, .92)
    puddle(p, .005, .002, .021, "cream_sauce", .0020, 4, 1.6, 16)
    butter(p, (.004, .0455, .003), (6, 20, 9))


def peas_left(p):
    """Two that rolled under the edge, in what was the butter."""
    bowl_of(p, 40)
    puddle(p, .004, .003, .040, "cream_sauce", .0012, 3)
    nut(p, (-.030, .0150, .022), (4, 20, -5), .92)
    nut(p, (.026, .0225, -.018), (94, 40, 0), .92)


def nut(p, at, rot=(0, 0, 0), k=1.0):
    """An acorn nut: a hexagon with its corners eased, a washer face and a domed cap."""
    s = lambda q: [(a * k, b * k) for a, b in q]
    p.lathe(s([(.0098, 0), (.0118, .0014), (.0118, .0098), (.0100, .0112)]), at, "chrome", 6, rot)
    p.lathe(s([(.0092, .0108), (.0086, .0150), (.0062, .0185), (.0030, .0202), (0, .0206)]), at, "chrome", 8, rot, caps=False)


def spear(p, x, y, yaw, bitten=False):
    """A spark plug, and what grows out of it. bitten: as far as somebody got."""
    m = place((x, y, 0), (0, yaw, 0))
    q = lambda z: tuple(m @ Vector((0, 0, z)))
    rot = (90, yaw, 0)
    p.lathe([(.0030, 0), (.0046, .001), (.0046, .0055), (.0030, .0065), (.0030, .0085), (.0046, .0095), (.0046, .0105)], q(-.108), "cast", 10, rot)
    p.lathe([(.0050, .0100), (.0066, .0110), (.0066, .0130), (.0056, .0140), (.0066, .0150), (.0066, .0178), (.0056, .0195), (.0068, .0230), (.0072, .0460)], q(-.108), "white", 10, rot, caps=False)
    p.lathe([(.0078, .0455), (.0085, .0465), (.0085, .0500)], q(-.108), "chrome", 12, rot)
    p.lathe([(.0104, .0500), (.0118, .0512), (.0118, .0610), (.0104, .0622)], q(-.108), "chrome", 6, rot)
    p.lathe([(.0095, .0620), (.0095, .0655), (.0072, .0660)], q(-.108), "chrome", 12, rot, caps=False)
    thread = []
    for k in range(3):
        thread += [(.0062, .0660 + k * .0060), (.0072, .0684 + k * .0060)]
    p.lathe(thread + [(.0062, .0842)], q(-.108), "cast", 10, rot)
    p.tube([m @ Vector((.0054, 0, -.025)), m @ Vector((.0054, 0, -.018)), m @ Vector((.003, 0, -.0165)), m @ Vector((-.002, 0, -.0165))], .0011, "cast", seg=6)
    if bitten:  # through, and not straight: pale inside, with a few threads
        p.loft([[m @ Vector((rr * math.cos(a), rr * math.sin(a), z - .108 + (.0022 * math.sin(2 * a + 1) + .0015 * math.cos(3 * a) if z > .10 else 0))) for a in [k / 10 * 2 * math.pi for k in range(10)]]
                for rr, z in ((.0034, .0820), (.0058, .0860), (.0062, .1040), (.0061, .1180), (.0048, .1172), (.0016, .1155))], "herb_pale", colour=lambda c: mix("#8fae70", "#ffffff", max(0, min(1, ((m.inverted() @ c).z - .0065) / .004))))
        return
    p.lathe([(.0034, .0820), (.0058, .0860), (.0062, .1050), (.0060, .1500), (.0066, .1650), (.0074, .1760), (.0062, .1880), (.0034, .1980), (0, .2020)], q(-.108), "herb", 10, rot, caps=False)
    for k in range(11):
        a, z = k * 2.4, .006 + (k / 10) ** .8 * .083
        rr = .0062 if z < .05 else .0070 * (1 - max(0, (z - .070) / .034) ** 2)
        if math.sin(a) < -.45:
            continue  # under it
        c_ = m @ Vector((math.cos(a) * rr * .82, math.sin(a) * rr * .82, z))
        p.lathe([(0, -.001), (.0027, .004), (0, .0125)], tuple(c_), "herb_pale" if k % 3 else "herb", 5, (90, yaw, 0), caps=False, scale=(1, 1, .8))


def asparagus(p):
    """Four spark plugs, a spear on the end of each, under hollandaise. They lie across the lip of the plate."""
    for i in range(4):
        spear(p, -.042 + i * .028, .0300 + (.0016 if i % 2 else 0), (-3, 2, -1, 4)[i])
    poured(p, [(-.076, -.022, .004), (-.066, -.012, .014), (-.042, .003, .0205), (-.014, -.005, .0180), (.014, .006, .0215), (.040, .000, .0175), (.060, -.008, .0115), (.079, -.018, .004)], "cream_sauce", .0050)


def asparagus_left(p):
    """Nobody eats that end of it."""
    swipe(p, [(-.058, .026, .013), (-.030, .044, .013), (.006, .047, .013), (.040, .032, .013), (.058, .012, .013)], "cream_sauce", 7)
    spear(p, -.012, .0300, -17, True)
    crumbs(p, .07, "herb_pale", 5, 8)


def waffles(p):
    """Two panel air filters, stacked: pleated paper in a rubber frame. Butter, syrup."""
    y = .0135
    for k, (dx, yaw) in enumerate(((0, -4), (.006, 5))):
        m = place((dx, y + k * .0260, 0), (0, yaw, 0))
        q = lambda *v: m @ Vector(v)
        w, d, h_ = .150, .165, .0235
        n = 17
        fold = [(-.066 + .132 * i / (2 * n), .0035 if i % 2 else .0195) for i in range(2 * n + 1)]
        p.sheet(lambda u, v: q(fold[round(u * 2 * n)][0], fold[round(u * 2 * n)][1], (v - .5) * (d - .024)), 2 * n, 1, "filter_paper", both=True)
        for s in (-1, 1):
            p.box((.0115, h_, d), tuple(q(s * (w / 2 - .0055), h_ / 2, 0)), "tyre", (0, yaw, 0), bevel=.003)
            p.box((w - .021, h_, .0115), tuple(q(0, h_ / 2, s * (d / 2 - .0060))), "tyre", (0, yaw, 0), bevel=.003)
        for z in (-.036, .036):
            p.box((.134, .0022, .0030), tuple(q(0, .0206, z)), "cream_sauce", (0, yaw, 0), bevel=.0006)
    top_ = y + .0260 + .0195
    puddle(p, .008, .002, .036, "oil", .0036, 5, .06, 32)
    for path in ([(.030, .008, .006), (.052, .014, .0065), (.074, .020, .0055), (.086, .023, .0050), (.0905, .0242, .0055), (.098, .026, .010), (.106, .028, .004)],
                 [(-.010, -.012, .006), (-.030, -.042, .0065), (-.046, -.070, .0055), (-.0515, -.0850, .0050), (-.0530, -.0905, .0055), (-.056, -.099, .010), (-.058, -.107, .004)]):
        poured(p, path, "oil", .0026, .030, 3)
    butter(p, (.008, top_ + .0085, .002), (0, 24, 0), 1.25)


def waffles_left(p):
    """A corner of the crust, some pleats still in it, in the syrup."""
    puddle(p, -.004, -.002, .060, "oil", .0018, 6, n=26)
    m = place((-.020, .0098, -.012), (0, 24, 0))
    q = lambda *v: m @ Vector(v)
    chew = lambda a, k: 1 + .10 * math.sin(a * 5 + k) + .05 * math.sin(a * 11 + 2 * k)
    for (ax, az), (bx, bz) in (((-.050, -.052), (-.050, .034)), ((-.050, -.052), (.040, -.052))):  # two sides of the frame, gnawed at the ends
        ring = lambda t, k: [q(ax + (bx - ax) * t + (c * k if ax == bx else 0), .0118 + h_ * k, az + (bz - az) * t + (c * k if az == bz else 0)) for c, h_ in ((-.0058, -.0098), (-.0058, .0098), (-.0036, .0117), (.0036, .0117), (.0058, .0098), (.0058, -.0098), (.0036, -.0117), (-.0036, -.0117))]
        p.loft([ring(t, k) for t, k in ((-.06, .9), (0, 1), (.62, 1), (.80, .97), (.90, .80), (.96, .84), (1, .45))], "tyre", soft=False)
    n = 7
    fold = [(-.042 + .0072 * i / 2 * 1.08, .0035 if i % 2 else .0195) for i in range(2 * n + 1)]
    p.sheet(lambda u, v: q(fold[round(u * 2 * n)][0], fold[round(u * 2 * n)][1], -.045 + v * (.070 - .050 * u) * chew(u * 6, 1)), 2 * n, 2, "filter_paper", both=True, colour=lambda c: mix("#ffffff", "#a8742c", max(0, min(1, ((m.inverted() @ c).z + .012) / .03))))
    crumbs(p, .11, "tyre", 7, 5)


def glass87(p, empty=False):
    """The house 87, in a wine glass."""
    if empty:  # the last of it, in the point of the bowl
        p.lathe([(0, .0926), (.0070, .0938), (.0125, .0955), (.0150, .0972), (0, .0965)], (0, 0, 0), "red_wine_fuel", 24, caps=False)
    else:  # it climbs the glass a little, all round
        p.lathe([(0, .0926), (.0125, .0955), (.0215, .1025), (.0282, .1105), (.0345, .1225), (.0376, .1315), (.0390, .1420), (.0391, .1452), (.0375, .1440), (.0330, .1434), (0, .1434)], (0, 0, 0), "red_wine_fuel", 30, caps=False)
    p.lathe([(.036, 0), (.037, .0015), (.030, .0030), (.010, .0056), (.0042, .0130), (.0034, .070), (.0085, .0885), (.0225, .0985), (.0350, .1160), (.040, .130), (.0415, .150), (.0390, .174), (.0345, .200),
             (.0335, .2008), (.0332, .1995), (.0376, .173), (.0400, .150), (.0385, .131), (.0338, .1170), (.0215, .1010), (0, .0920)], (0, 0, 0), "glass_clear", 24 if empty else 32)
    brim(p, (0, 0, 0), .2000, .0339, .0006, 24 if empty else 32)


def cube(p, at, s, rot):
    """Ice out of a tray: narrower below, its edges gone, and a dip in the top where it swelled and sank."""
    q = place(at, rot)
    ring = lambda k, y, c=.30: [q @ Vector((s / 2 * k * x, y * s, s / 2 * k * z)) for x, z in ((1, -1 + c), (1, 1 - c), (1 - c, 1), (-1 + c, 1), (-1, 1 - c), (-1, -1 + c), (-1 + c, -1), (1 - c, -1))]
    p.loft([ring(.62, -.48), ring(.84, -.40), ring(.98, .36), ring(.82, .48), ring(.45, .42)], "ice")


def spritz(p, empty=False):
    """Blue coolant over ice."""
    if empty:
        for at, s, rot in (((.008, .0205, .009), .015, (10, 20, 12)), ((-.011, .0190, -.006), .012, (-14, 50, 6))):
            cube(p, at, s, rot)
        p.lathe([(0, .0116), (.0312, .0130), (.0316, .0190), (.0300, .0182), (0, .0182)], (0, 0, 0), "coolant", 28, caps=False)
    else:
        for at, s, rot in (((.011, .1130, .010), .023, (16, 20, 8)), ((-.014, .1115, -.002), .023, (-12, 50, 18)), ((.007, .1105, -.017), .022, (8, 75, -14)), ((-.004, .0880, .013), .022, (30, 10, 24)), ((.010, .0850, -.010), .022, (-20, 60, 9)), ((-.013, .0660, -.007), .021, (14, 35, -22))):
            cube(p, at, s, rot)
        p.lathe([(0, .0116), (.0312, .0130), (.0336, .1130), (.0322, .1121), (.0290, .1118), (0, .1118)], (0, 0, 0), "coolant", 28, caps=False)
    # A straw of steel, bent, with a hole down it.
    straw = [(-.017, .014, .010), (.022, .140, -.004), (.0300, .1660, -.0070), (.036, .178, -.0088), (.046, .187, -.0112), (.060, .194, -.0142)]
    p.tube(straw, .0027, "chrome", seg=9, caps=False, _smooth=True)
    p.tube([Vector(straw[-1]) + (Vector(straw[-2]) - Vector(straw[-1])) * t for t in (.9, 0)], .0021, "ink", seg=9, caps=False)
    a, d = Vector(straw[-1]), (Vector(straw[-1]) - Vector(straw[-2])).normalized()
    u_ = d.cross(Vector((0, 1, 0))).normalized()
    w_ = d.cross(u_)
    lip = [[tuple(a + (u_ * math.cos(t) + w_ * math.sin(t)) * rr) for t in [k / 9 * 2 * math.pi for k in range(9)]] for rr in (.0027, .0021)]
    p.mesh(lip[0] + lip[1], [(k, (k + 1) % 9, 9 + (k + 1) % 9, 9 + k) for k in range(9)], "chrome", closed=False)
    # A slice of orange with a cut in it, astride the rim: peel, pith, and eight segments that stand up a little between their skins.
    c_ = Vector((-.0360, .1470, .004))
    on = lambda rr, t, z: tuple(c_ + Vector((rr * math.cos(t), rr * math.sin(t), z)))
    p.lathe([(.0205, -.0026), (.0220, -.0015), (.0223, 0), (.0220, .0015), (.0205, .0026)], tuple(c_), "cream_sauce", 28, (90, 0, 0), caps=False, colour="#f0861c")
    for s in (-1, 1):
        p.lathe([(.0205, .0026), (.0192, .0025), (0, .0022)], tuple(c_), "cream_sauce", 28, (90 * s, 0, 0), caps=False)
        for k in range(8):
            a0, a1 = k * math.pi / 4 + .30, (k + 1) * math.pi / 4 + .30
            am = (a0 + a1) / 2
            rim = [(.0034, am), (.0110, a0 + .10), (.0168, a0 + .085), (.0182, a0 + .20), (.0186, am), (.0182, a1 - .20), (.0168, a1 - .085), (.0110, a1 - .10)]
            pts = [on(rr, t, s * .0024) for rr, t in rim] + [on(.0052 + (rr - .0052) * .80, am + (t - am) * .72, s * .0036) for rr, t in rim]
            faces = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [tuple(range(8, 16))]
            p.mesh(pts, [f_[::s] for f_ in faces], "cream_sauce", closed=False, _round=True, colour=lambda c: mix("#f07a18", "#ffb648", max(0, min(1, (math.hypot(c.x - c_.x, c.y - c_.y) - .006) / .012))))
    p.lathe([(.029, 0), (.0325, .0015), (.0335, .005), (.0365, .1380), (.0360, .1400), (.0350, .1395), (.0322, .0125), (0, .0110)], (0, 0, 0), "glass_clear", 24 if empty else 32)
    brim(p, (0, 0, 0), .1394, .0357, .0008, 24 if empty else 32)
    p.lathe([(.029, .0004), (.0325, .0018), (.0335, .0050), (.0337, .0110)], (0, 0, 0), "crack", 24 if empty else 32, caps=False)


class Flat(View):
    """A level face, for cutting holes in: looked at from above."""

    def __init__(self, y):
        self.y = y

    def flat(self, p):
        return (-p[0], p[2])

    def solid(self, q):
        return Vector((-q[0], self.y, q[1])), Vector((0, 1, 0))


def torte(p):
    """A brake disc: two faces with vanes between them, drilled through, and a hub in the middle to fill with cream."""
    ring = lambda r_, y, n, x=0, z=0: [Vector((x + r_ * math.cos(a), y, z + r_ * math.sin(a))) for a in [k / n * 2 * math.pi for k in range(n)]]
    holes = []
    for k in range(24):
        a, rr = k / 24 * 2 * math.pi, .066 + .0155 * (k % 3)
        holes.append(ring(.0032, .0470, 8, rr * math.cos(a), rr * math.sin(a)))
    panel(p, Flat(.0470), ring(.1080, .0470, 40), "cast", holes=[ring(.0500, .0470, 28)] + holes, hole_turn=.009, turn=0, gap=0, cell=.042, step=.017)
    p.lathe([(.1080, .0370), (.1095, .0382), (.1095, .0458), (.1080, .0470)], (0, 0, 0), "cast", 40, caps=False)
    p.lathe([(.050, .0370), (.1080, .0370)], (0, 0, 0), "cast", 40, caps=False)
    p.lathe([(.106, .0140), (.1095, .0155), (.1095, .0235), (.1080, .0250), (.050, .0250)], (0, 0, 0), "cast", 40, caps=False)
    for k in range(24):
        a = k / 24 * 2 * math.pi
        p.box((.0040, .0130, .054), (math.sin(a) * .0795, .0310, math.cos(a) * .0795), "cast", (0, math.degrees(a) + 8, 0), bevel=0)
    p.lathe([(.0500, .0370), (.0500, .0100), (.0560, .0088), (.0560, .0140)][::-1], (0, 0, 0), "cast", 32, caps=False)
    p.lathe([(.0500, .0360), (.0500, .0560), (.0480, .0585), (.0210, .0585), (.0200, .0560)], (0, 0, 0), "cast", 36, caps=False)
    for k in range(5):
        a = k / 5 * 2 * math.pi
        p.lathe([(.0088, 0), (.0088, .0016), (.0062, .0024)], (math.cos(a) * .0355, .0590, math.sin(a) * .0355), "ink", 14, caps=True)
    for k in range(9):
        a = (k + .5) / 9 * 2 * math.pi
        rosette(p, (math.sin(a) * .1005 * .985, .0468, math.cos(a) * .1005 * .985), .0095, k * 20)
    rosette(p, (0, .0560, 0), .0230, 0, 1.0)
    p.ball(.0125, (0, .0560 + .0320, 0), "cherry", seg=14)
    p.curve([(0, .0985, 0), (.004, .112, .002), (.014, .122, .004)], [.0009, .0008, .0011], "herb", seg=6, steps=4)


def torte_left(p):
    """A crust: a piece of the rim with its vanes, a smear of cream, and the stalk."""
    q = place((.062, 0, -.052), (0, 16, 0))
    arc = lambda rr, y, a: q @ Vector((math.sin(a) * rr - .080, y, math.cos(a) * rr))
    a0, a1, n = 1.18, 1.92, 7
    wide = lambda t: .0290 * (.55 + .45 * math.sin(t * 7 + 1) ** 2) * (.45 + .55 * math.sin(math.pi * (.12 + .76 * t)))
    for lo, hi in ((.0088, .0180), (.0290, .0382)):
        p.loft([[arc(rr, y, a0 + (a1 - a0) * i / n) for rr, y in ((.1090 - wide(i / n), lo + .001), (.1080, lo), (.1095, lo + .0014), (.1095, hi - .0014), (.1080, hi), (.1090 - wide(i / n) * 1.08, hi))] for i in range(n + 1)], "cast", soft=False)
    for i in range(5):
        a = a0 + .10 + (a1 - a0 - .20) * i / 4
        p.box((.0040, .0130, .017), tuple(arc(.0990, .0235, a)), "cast", (0, math.degrees(a) + 16, 0), bevel=0)
    rosette(p, tuple(arc(.1010, .0380, 1.70)), .0095, 20)
    swipe(p, [(-.070, .030, .012), (-.044, .042, .012), (-.010, .040, .012), (.030, .050, .012)], "cream_sauce", 9)
    puddle(p, -.062, .024, .012, "cream_sauce", .0030, 4, n=12)
    p.curve([(-.050, .0096, -.030), (-.036, .0110, -.040), (-.020, .0100, -.046)], [.0009, .0008, .0012], "herb", seg=6, steps=4)
    p.ball(.0032, (-.052, .0110, -.0285), "jus", (1.2, .8, 1), seg=8)  # and the stone
    crumbs(p, .10, "cast", 8, 6)


def rosette(p, at, k, yaw, tall=1.15, n=12, rows=5):
    """Cream from a star nozzle. With more rows than a few, it went round more than once."""
    b = bmesh.new()
    vs, turns = [], 2.5 if rows > 5 else 0
    for j in range(rows):
        t = j / (rows - 1)
        rr = k * (1 - t) ** .75 * (1.0 if j else .92) * (1 + (.13 * math.sin(t * turns * 2 * math.pi) if turns else 0))
        vs.append([b.verts.new((rr * (1 + .16 * (-1) ** i) * math.cos(i / n * 2 * math.pi + t * 1.1), k * tall * t, rr * (1 + .16 * (-1) ** i) * math.sin(i / n * 2 * math.pi + t * 1.1))) for i in range(n)] if j < rows - 1 else [b.verts.new((0, k * tall, 0))])
    for lo, hi in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([lo[i], hi[i], hi[j], lo[j]] if len(hi) > 1 else [lo[i], hi[0], lo[j]])
    p._take(b, "cream_sauce", place(at, (0, yaw, 0)), soft_to=52 if rows > 5 else 0)


dish("steak", -1.40, -.02, steak, steak_left, .16)
dish("soup", -.79, -.015, soup, soup_left, .13)
dish("peas", -.44, .13, peas, peas_left, .11)
dish("asparagus", -.12, -.20, asparagus, asparagus_left, .13)
dish("waffles", .36, .02, waffles, waffles_left, .14)
dish("torte", 1.44, -.04, torte, torte_left, .15)
dish("glass87", .74, .02, glass87, drink=True)
dish("spritz", .92, -.15, spritz, drink=True)

# The gauge, where the guest and the kitchen can both see it. The dial is an object with a turn of its own, seen
# from its -z side, because the needle is set by its angle within whatever it hangs from.
GX, GZ, GY = -2.95, 5.9, 1.62
g = r.part("gauge", (GX, 0, GZ), (0, -34, 0), solid=True, touch=dict(sounds=["metal_0", "metal_2"], volume=.4))
g.lathe([(.240, 0), (.250, .006), (.250, .016), (.236, .024), (.150, .040), (.070, .058), (.046, .080), (.034, .110), (.030, .130), (.038, .142), (.038, .156), (.026, .170), (.021, .200), (.019, .66), (.028, .675), (.032, .690), (.028, .705),
         (.019, .72), (.018, 1.18), (.026, 1.195), (.034, 1.215), (.034, 1.250)], (0, 0, 0), "brass", 22)
dl = r.part("gauge_dial", (GX, GY, GZ), (0, -34, 0), turned=True)
dl.lathe([(0, -.055), (.300, -.055), (.350, -.045), (.376, -.020), (.384, .010), (.384, .032), (.372, .046), (.356, .046), (.352, .036), (.352, .012)], (0, 0, 0), "brass", 48, (-90, 0, 0), caps=False)
dl.box((.10, .10, .06), (0, -.385, .008), "brass", bevel=.012)
dl.sheet(lambda u, v: (math.cos(u * -2 * math.pi) * .353 * v, math.sin(u * -2 * math.pi) * .353 * v, -.0125), 48, 1, "dial", uv_all=lambda c_: ((c_.x + .352) / .704, (c_.y + .352) / .704))
# The glass over it is only glass.
gg = r.part("gauge_glass", (GX, GY, GZ), (0, -34, 0), turned=True, loose=True, shatter=dict(of="glass", cracked="gauge_glass_cracked", broken="gauge_glass_broken", mends=600, count=40, open=True))
gg.lathe([(.351, 0), (.250, .0055), (.120, .0095), (0, .0105)], (0, 0, -.034), "glass_clear", 40, (-90, 0, 0), caps=False)
over = lambda x, y, z: (-x, y, -.034 - .0105 * (1 - min(1, math.hypot(x, y) / .351) ** 2) - z)
round_ = [(math.cos(a) * .351, math.sin(a) * .351) for a in [k / 32 * 2 * math.pi for k in range(32)]]
cracked(r.part("gauge_glass_cracked", (GX, GY, GZ), (0, -34, 0), turned=True, loose=True), round_, (.10, .07), over, hole=.022, rays=12)
out_ = r.part("gauge_glass_broken", (GX, GY, GZ), (0, -34, 0), turned=True, loose=True)
jagged(out_, round_, over, step=.10, deep=.11)
strewn(out_, [(fate.uniform(-.34, .34), -GY, -.30 - fate.uniform(0, .38)) for _ in range(11)], .045)
m = place((GX, GY, GZ), (0, -34, 0))
n = r.part("needle", tuple(m @ Vector((0, -.0605, -.0190))), (0, -34, 70), turned=True, loose=True, parent=dl)
n.plate([(-.010, -.055), (.010, -.055), (.0045, .0), (.0018, .212), (-.0018, .212), (-.0045, .0)], .0028, (0, 0, -.0014), "cherry")
n.lathe([(.020, -.0030), (.020, .0045), (.016, .0065), (0, .0072)], (0, 0, 0), "brass", 24, (-90, 0, 0), caps=False)
n.lathe([(.0045, 0), (.0045, .0075)], (0, 0, 0), "brass", 12, (90, 0, 0))

# The menu stands by the door, because the guest cannot hold one.
mn = r.part("menu_stand", (1.75, 0, 1.55), (0, 205, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4))


def easel(p, w, h_, y, frame, back_=0.0, paper=None):
    """A card in a frame on a post: a foot, a stem, a swivel, a ledge. paper: what the card itself is part of, if not of the stand."""
    p.lathe([(.195, 0), (.205, .005), (.205, .014), (.190, .020), (.110, .030), (.045, .046), (.026, .070), (.018, .095), (.0145, .13), (.0135, y - .10), (.020, y - .092), (.020, y - .060), (.012, y - .052), (.0105, y)], (0, 0, -.045), "brass", 19)
    m = place((0, y, 0), (-16, 0, 0))
    q = lambda *v: tuple(m @ Vector(v))
    p.lathe([(.022, -.018), (.022, .018)], q(0, -.004, -.036), "brass", 18, (0, 0, 90))
    p.box((.060, .110, .014), q(0, 0, -.020), "brass", (-16, 0, 0), bevel=.003)
    p.box((w + .012, h_ + .012, .010), q(0, 0, -.0055), "panel_dark", (-16, 0, 0), bevel=.002)
    for s in (-1, 1):
        p.box((.022, h_ + .040, .020), q(s * (w / 2 + .010), 0, -.002), frame, (-16, 0, 0), bevel=.004, segments=2)
        p.box((w - .002, .022, .016), q(0, s * (h_ / 2 + .010), -.001), frame, (-16, 0, 0), bevel=.004, segments=2)
    p.box((w * .55, .010, .034), q(0, -h_ / 2 - .024, .010), "brass", (-16, 0, 0), bevel=.003)
    (paper or p).card(w, h_, q(0, 0, .0035), "menu", (-16, 0, 0))
    return q


q = easel(mn, .42, .58, 1.32, "walnut", paper=r.part("menu", mn.at, mn.rot, burn=dict(takes=7, burnt="menu_ash", flame=.7)))
# Burnt, it is a black edge along the bottom of the frame, and what fell off the ledge.
stood = place(mn.at, mn.rot)
fell = stood @ Vector((-.05, 0, .27))
f.ash(r, tuple(fell), .10, 13, name="menu_ash", wood=False)
ma = r.parts[-1]
top_ = [(-.21 + .42 * k / 12, -.29 + .05 + .05 * abs(math.sin(k * 1.9)) + .035 * (k % 3 == 0)) for k in range(13)]
for (x0, y0), (x1, y1) in zip(top_, top_[1:]):
    ma.mesh([tuple(stood @ Vector(c) - fell) for c in (q(x0, -.29, .0040), q(x1, -.29, .0040), q(x1, y1, .0062), q(x0, y0, .0062))], [range(4)], "cinder", closed=False,
            colour=lambda c: mix("#7d6a4c", "#0f0d0c", max(0, min(1, (c.y - 1.052) * 22))))
# Chairs. Four are at the table, where the hosts sit across from the guest; the rest stand along the walls, as spare ones do.
ch = r.part("chairs", solid=True, smooth_angle=50)


def dining_chair(p, at, yaw, wall=False):
    """Turned legs in brass shoes, sabre legs behind that run on up into the back, a stuffed seat, and a stuffed back in a moulded frame."""
    m = place(at, (0, yaw, 0))
    q = lambda *v: tuple(m @ Vector(v))
    home = m.inverted()
    for sx in (-1, 1):
        p.lathe([(.0125, 0), (.0150, .006), (.0150, .036), (.0168, .041), (.0140, .046)], q(sx * .205, 0, .205), "brass", 9, caps=False)
        p.lathe([(.0132, .045), (.0205, .270), (.0230, .308), (.0165, .323), (.0165, .330), (.0245, .335), (.0258, .343), (.0180, .351), (.0180, .356), (.0245, .364)], q(sx * .205, 0, .205), "mahogany", 11, caps=False)
        p.box((.052, .072, .052), q(sx * .205, .397, .205), "mahogany", (0, yaw, 0), bevel=.004)
        for face, turn in (((sx * .205, .397, .231), yaw), ((sx * .231, .397, .205), yaw + sx * 90)):  # a stud on both faces that are seen
            p.lathe([(.0155, -.001), (.0125, .0022), (.0080, .0052), (0, .0068)], q(*face), "brass", 9, (90, turn, 0), caps=False)
        p.curve([q(sx * .196, 0, -.302), q(sx * .197, .11, -.262), q(sx * .199, .26, -.232), q(sx * .202, .43, -.222), q(sx * .2065, .610, -.2465)], [.0125, .0150, .0185, .0205, .0150], "mahogany", seg=7, steps=2)
    p.box((.36, .058, .024), q(0, .402, .212), "mahogany", (0, yaw, 0), bevel=.004)
    p.box((.36, .058, .024), q(0, .402, -.205), "mahogany", (0, yaw, 0), bevel=.004)
    p.box((.36, .009, .008), q(0, .3795, .2250), "mahogany", (0, yaw, 0), bevel=0)  # a bead along the foot of the front rail
    for sx in (-1, 1):
        p.box((.024, .058, .39), q(sx * .207, .402, 0), "mahogany", (0, yaw, 0), bevel=.004)
        p.box((.008, .009, .36), q(sx * .2200, .3795, 0), "mahogany", (0, yaw, 0), bevel=0)

    def nap(c):
        """Velvet, sat on: paler where the pile is pressed, darker down at the cord and where nobody leans."""
        v = home @ c
        k = .82 + .07 * math.sin(v.x * 23 + at[0] * 5) * math.sin(v.y * 19 + v.z * 21 + yaw)
        if v.y < .54:
            k += .26 * math.exp(-(v.x / .15) ** 2 - ((v.z - .02) / .13) ** 2) + .10 * math.exp(-((v.z - .19) / .03) ** 2)
            return (k * min(1, .62 + (v.y - .428) / .05),) * 3
        return (k + .20 * math.exp(-(v.x / .13) ** 2 - ((v.y - .76) / .10) ** 2),) * 3

    # The seat: a tight cushion with a cord round its foot, and a hollow that has been sat into it.
    ring_ = []
    for cx, cz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        wide = .238 if cz > 0 else .208
        ring_ += [(cx * (wide - .045) + .045 * math.cos(math.radians(a0 + d)), cz * .190 + (.012 if cz > 0 else -.004) + .045 * math.sin(math.radians(a0 + d))) for d in (0, 22.5, 45, 67.5, 90)]
    p.loft([[q(x * k, y, z * k) for x, z in ring_] for k, y in ((.975, .428), (1.002, .444), (.990, .471), (.935, .488), (.78, .4990), (.40, .5005))], "velvet_red", soft=True, colour=nap)
    p.tube([q(x * 1.008, .434, z * 1.008) for x, z in ring_ + ring_[:1]], .0052, "brass_dull", seg=4, _smooth=True)
    # The back leans a little. A frame with a round outside and a bead within, and a pad in it that stands out on both sides.
    b_ = m @ place((0, .555, -.236), (-11, 0, 0))
    lie = (-11, yaw, 0)
    crown = [(-.2120 * math.cos(a), .335 + .115 * math.sin(a)) for a in [math.atan2(.115 * math.sin(t), .212 * math.cos(t)) for t in [math.pi * k / 13 for k in range(13 + 1)]]]  # as many corners where it turns quickly as where it does not
    line = [(-.182, .0075), (-.1985, .0165), (-.2065, .034)] + crown + [(.2065, .034), (.1985, .0165), (.182, .0075), (0, -.001)]
    p.sweep([(-.0125, .0120), (-.0165, .0050), (-.0165, -.0090), (-.0095, -.0150), (.0095, -.0150), (.0160, -.0090), (.0160, .0060), (.0060, .0160)][::-1], [(x, y, 0) for x, y in line], "mahogany", up=(0, 0, 1), closed=True,
            at=tuple(b_.translation), rot=lie, smooth_path=True, soft_to=50)
    for z in (.0135,) if wall else (.0135, -.0150):  # nobody sees the back of one that stands against a wall
        p.tube([tuple(b_ @ Vector((x * .922, .0185 + y * .924, z))) for x, y in line + line[:1]], .0036, "brass_dull", seg=3, _smooth=True)
    c_ = Vector((0, .225))
    p.loft([[tuple(b_ @ Vector((c_.x + (x - c_.x) * k, c_.y + (y - c_.y) * k, z))) for x, y in line] for k, z in ((.60, -.027), (.90, -.017), (.925, .010), (.86, .030), (.62, .0425), (.30, .0455))], "velvet_red", soft=True, colour=nap)


for x, yaw, back_ in ((PLACES[0], 5, .30), (PLACES[1], -3, .26), (PLACES[2], 2, .33), (PLACES[3], -7, .30)):
    at_ = (x, 0, TZ - td / 2 - back_ - .05)
    dining_chair(ch, at_, yaw)
    r.spot("seat", (x, .49, at_[2]), (0, yaw, 0), name="chair")
for s in (-1, 1):
    for z in (2.725, 7.625):
        at_ = (s * (side_x(z) - .40), 0, z)
        dining_chair(ch, at_, -s * (90 + lean), wall=True)
        r.spot("seat", (at_[0], .49, z), (0, -s * (90 + lean), 0), name="chair")

# A lamp for the guest: a bar as long as a table for billiards has, with three bowls of the same alabaster as the walls'.
gl = r.part("guest_lamp", (0, 0, 0), touch=dict(sounds=["metal_0", "metal_2"], volume=.35))
GY, GZ0 = 2.86, ZC - .75
gl.tube([(-1.25, GY + .34, GZ0), (1.25, GY + .34, GZ0)], .020, "brass", seg=12)
for s in (-1, 1):
    gl.lathe([(.020, 0), (.030, .006), (.024, .016), (.034, .032), (.022, .052), (0, .060)], (s * 1.25, GY + .34, GZ0), "brass", 14, (0, 0, -90 * s), caps=False)
    gl.tube([(s * .50, GY + .34, GZ0), (s * .50, H + .45, GZ0)], .009, "brass", seg=8)
    gl.lathe([(.0, -.050), (.016, -.046), (.034, -.030), (.070, -.012), (.074, .004)], (s * .50, H + .437, GZ0), "brass", 20, caps=False)
for d in (-1.0, 0, 1.0):
    gl.lathe([(.010, .02), (.010, .235), (.022, .245), (.022, .262), (.030, .280), (.030, .345), (.018, .366), (0, .370)], (d, GY, GZ0), "brass", 14, caps=False)
    gl.lathe([(0, -.052), (.10, -.044), (.19, -.018), (.262, .030), (.285, .062)], (d, GY, GZ0), "alabaster", 26, caps=False)
    gl.lathe([(.283, .056), (.294, .058), (.294, .074), (.283, .076), (.10, .100), (.010, .105)], (d, GY, GZ0), "brass", 26, caps=False)
    r.light((d, GY - .16, GZ0), "#ffe6c6", 1.5, 6, bulb=.25)

# A chandelier of piston rings, which is only fair. Each has the gap that a ring has.
CY = H + .437
c = r.part("chandelier", (0, CY, TZ - .1), swing=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.6, stiffness=12, damping=.8, push=14, limit=14, size=[1.6, .8, 1.6], at_local=[0, -1.62, 0]),
           lamp=dict(bulb="bulb_warm", notap=True, handle=.4, light=dict(colour="#ffc27a", power=9, reach=9, bulb=.4, at=[0, -1.7, 0])))
c.lathe([(.0115, -.078), (.020, -.075), (.030, -.066), (.050, -.050), (.095, -.030), (.115, -.012), (.118, .004)], (0, 0, 0), "brass", 28, caps=False)
c.lathe([(.012, -.97), (.012, -.06)], (0, 0, 0), "brass", 12, caps=False)
for y in (-.36, -.66):
    c.lathe([(.012, -.018), (.019, -.010), (.019, .010), (.012, .018)], (0, y, 0), "brass", 14, caps=False)
c.lathe([(0, -1.075), (.010, -1.070), (.016, -1.052), (.010, -1.038), (.022, -1.028), (.046, -1.010), (.050, -.992), (.046, -.976), (.022, -.962), (.012, -.945)], (0, 0, 0), "brass", 24, caps=False)
for k, (rad, y) in enumerate(((.78, -1.62), (.52, -1.39), (.28, -1.20))):
    gap_ = .030 / rad
    sect = [(rad - .034, 0), (rad, 0), (rad + .003, .005), (rad + .003, .0205), (rad - .003, .0225), (rad - .003, .0315), (rad + .003, .0335), (rad + .003, .049), (rad, .054), (rad - .034, .054)]
    a0 = (.6, 2.7, 4.6)[k]
    n = (64, 48, 32)[k]
    loft(c, [[(rr * math.cos(a), y + yy, rr * math.sin(a)) for rr, yy in sect] for a in [a0 + gap_ + (2 * math.pi - gap_) * i / n for i in range(n + 1)]], "brass")
    for i in range(3):
        a = i / 3 * 6.283 + k * .7
        e = Vector((math.sin(a) * (rad - .017), y + .054, math.cos(a) * (rad - .017)))
        c.lathe([(.012, -.002), (.012, .004), (.0085, .007), (.0070, .017)], tuple(e), "brass", 8)
        # A rod, with a barrel halfway to take up what it has stretched.
        up_ = Vector((math.sin(a) * .044, -.992, math.cos(a) * .044))
        foot = e + Vector((0, .010, 0))
        c.tube([foot, foot.lerp(up_, .44), foot.lerp(up_, .45), foot.lerp(up_, .54), foot.lerp(up_, .55), up_], [.0048, .0048, .0088, .0088, .0048, .0048], "brass", seg=6)
    cnt = (12, 8, 4)[k]
    for i in range(cnt):
        a = (i + .5) / cnt * 6.283
        q = (math.sin(a) * (rad - .017), y, math.cos(a) * (rad - .017))
        c.lathe([(.0135, -.036), (.0172, -.033), (.0150, -.026), (.0150, -.009), (.0190, .001)], q, "brass", 8, caps=False)
        c.lathe([(0, -.1200), (.0130, -.1165), (.0222, -.1045), (.0245, -.0885), (.0205, -.0710), (.0140, -.0520), (.0125, -.0320)], q, "bulb_warm", 10, caps=False)
r.light((0, 2.72, TZ - .1), "#ffdcba", 3.6, 13, bulb=.5)
# And from up by the chandelier, on to the face of the guest and what is laid for it.
for s in (-1, 1):
    r.light((s * 1.5, 4.35, 4.3), "#ffe8cc", 2.1, 9, kind="spot", rot=(math.degrees(math.atan2(3.7, 2.9)) - 8, -s * 24, 0), angle=52)

f.home_mat(r, (0, .005, 1.35), 0, "velvet_red", "brass_dull")
f.mouse_hole(r, "dinner", (-4.579, 0, 4.6), 92.3)
r.spawn((0, .02, 1.35), 0)
r.spot("sound", (0, 3, 6), clip="loop_hum", volume=.05, reach=14, pitch=.5)
# It is the gauge that ticks.
r.spot("sound", (-2.95, 1.62, 5.9), name="clock", clip="AccordDinner/loop_diningroom", volume=.22, reach=14, near=2.5)
r.spot("bits", (0, 2.2, 5), of="motes", size=[6, 3, 7], rate=6)
r.spot("probe", (0, 1.6, 5.2), size=[W, H, D + .4], centre=[0, H / 2 - 1.6, D / 2 - 5.2], resolution=256)
r.air(ambient="#6e5c4a", bounds=((0, 2.3, D / 2), (W + .4, 5, D + .6)))

# On the landing: the coat check. One tyre, folded napkin, reservation for one.
p = r.part("porch_tyre", (-1.40, 0, -.50), porch=True, solid=True, touch=dict(sounds=["rubber_0", "rubber_1"], volume=.5))
p.lathe([(.205, .004), (.262, .0), (.312, .010), (.332, .032), (.334, .058), (.326, .060), (.326, .070), (.334, .072), (.334, .144), (.326, .146), (.326, .156), (.334, .158), (.332, .184),
         (.312, .206), (.285, .214), (.264, .2155), (.260, .2135), (.240, .213), (.205, .208), (.198, .196), (.214, .170), (.290, .150), (.300, .108), (.290, .066), (.214, .046), (.198, .020), (.205, .004)], (0, 0, 0), "tyre", 32, caps=False)
lug = [(-.026, -.0165), (.020, -.0165), (.026, -.0050), (.026, .0165), (-.020, .0165), (-.026, .0050)]  # a block of the tread, its corners cut aslant
for k in range(56):
    y, s = ((.0445, 1), (.1715, -1))[k % 2]
    q = place((0, y, 0), (0, k / 56 * 360, 0)) @ Matrix.Translation((0, 0, .3335)) @ Matrix.Rotation(math.radians(-6 * s), 4, "X")
    p.mesh([tuple(q @ Vector((x * k_, y_ * k_ * s, z_))) for z_, k_ in ((-.004, 1), (.0075, .90)) for x, y_ in lug], [tuple(range(6, 12))[::s]] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i)[::s] for i in range(6)], "tyre", closed=False)
for k in range(44):  # and the thin cuts across the middle of it
    y, s = ((.092, 1), (.124, -1))[k % 2]
    a = k / 44 * 2 * math.pi
    q = place((math.sin(a) * .3335, y, math.cos(a) * .3335), (0, math.degrees(a), 0)) @ Matrix.Rotation(math.radians(32 * s), 4, "Z")
    p.mesh([tuple(q @ Vector(c)) for c in ((-.0016, -.014, .0030), (.0016, -.014, .0030), (.0016, .014, .0030), (-.0016, .014, .0030))], [range(4)], "ink", closed=False)
china(p, (0, .1955, 0), .215, foot=False)
m = place((0, .2037, .02), (0, 180, 0))
FAN = 15
pleats, folds_, tone_ = [], [], []
for i in range(2 * FAN + 1):  # one cloth, seen from both sides; each valley is darker than its ridge, and the hem is stitched
    a, up_ = math.radians(-74 + 148 * i / (2 * FAN)), 1 if i % 2 else -1
    pleats.append([m @ Vector((math.sin(a) * rr, .016 + math.cos(a) * rr, (.05 * (rr - .016) + .002) * up_ - .2 * (rr - .016))) for rr in (.016, .050, .105, .152, .156, .166)])
    pleats[-1].insert(0, m @ Vector((math.sin(a) * .013, .006, .002 * up_)))
    folds_.append([(i * .012, rr) for rr in (.004, .016, .050, .105, .152, .156, .166)])
    tone_.append([(.80 + .20 * up_) * k for k in (.5, .6, .85, 1, 1, .78, 1)])
woven(p, pleats, folds_, "damask", shade=tone_, soft_to=30)
p.lathe([(.020, -.010), (.022, -.006), (.022, .006), (.020, .010), (.018, .0)], tuple(m @ Vector((0, .021, -.004))), "brass", 20, (90, 0, 0), caps=False, scale=(1.15, 1, .75))
s = r.part("porch_stand", (1.38, 0, -.52), (0, 180, 0), porch=True)
easel(s, .235, .325, 1.16, "brass")
r.spot("bunny", (3.4, .02, 7.4), (0, -110, 0))
# What lies against something else of its own part is left out; but only when everything open has been given its inside.
_line = r._line
def _lined():
    _line()
    r.tidy = True
    for p in r.parts:
        if p.name.startswith(("carafe", "car_lighter")):
            p._unseen = lambda bm: []  # what is held is looked into
r._line = _lined
r.save()
