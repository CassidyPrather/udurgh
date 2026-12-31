"""The inside of a stadium for battling tops, for HermitBounce, and a couple of pieces of beat up furniture.

Everything that is plastic is made large, about twenty-four times: the bowl of a real one is 38 cm across and this is 9 m. The
furniture is as large as furniture is. Nobody has tidied up, and nobody explains it.

The frame has seven sides, so no two walls are parallel. The floor of the pockets, the shelf round the bowl and the doorstep are
all at height 0, and the bowl goes down from there. Angles are round the middle, in degrees: 0 is straight ahead from the door,
90 to the right, 180 at the door."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import furniture as f
from kit import DOOR_HEIGHT, DOOR_WIDTH, Room, mix, place, rgb, through
from mathutils import Matrix, Vector, noise
from mathutils.geometry import tessellate_polygon

r = Room("TopArena", seed=1999, tidy=True)
rng = r.random
TAU = math.tau
UP = Vector((0, 1, 0))
sin, cos = math.sin, math.cos
V = lambda *a: Vector(a)
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0, b=1: max(a, min(b, x))


def smooth(k):
    k = clamp(k)
    return k * k * (3 - 2 * k)


n3 = lambda q, k=1.0, o=0.0: noise.noise(Vector((q[0] * k + o, q[1] * k + o * .7, q[2] * k - o)))
grey = lambda k: (k, k, k)
times = lambda a, k: tuple(x * k for x in rgb(a))

# -- what it is made of ---------------------------------------------------------------------------------
# The colours of the plastics are in the pictures, because a scratch in blue plastic is not blue.
r.mat("bowl_swept", "#ffffff", tex="swept_big", gloss=.70, relief=1)
r.mat("bowl_middle", "#ffffff", tex="middle_big", gloss=.62, relief=1)
r.mat("blue_plastic", "#ffffff", tex="blue", tile=2.4, gloss=.72, relief=.9)
r.mat("frame_plastic", "#ffffff", tex="frame", tile=2.4, gloss=.62, relief=.9)
r.mat("frame_cast", "#ffffff", tex="frame", tile=2.4, gloss=.62, relief=.9, covers=True)
r.mat("lid_clear", shader="Glass", colour="#dfeaf2", alpha=.05, gloss=.95, tex="lid", tile=3.2)
r.mat("lid_rib", shader="Glass", colour="#eef5fa", alpha=.30, gloss=.95)
r.mat("bedroom", "#000000", glow="#ffffff", glowtex="bedroom_x", power=.62, gloss=0)
r.mat("top_plastic", "#ffffff", tex="chip", tile=.35, gloss=.66, relief=.8)
r.mat("top_metal", "#cfd3d8", tex="chip", tile=.30, metal=.95, gloss=.66, relief=.8)
r.mat("top_brass", "#d9ae62", tex="chip", tile=.30, metal=.95, gloss=.62, relief=.8)
r.mat("black_plastic", "#2b2d33", tex="chip", tile=.40, gloss=.45, relief=.9)
r.mat("cord_plastic", "#ffffff", tex="chip", tile=.25, gloss=.50, relief=.6)
r.mat("stuck_on", "#ffffff", tex="stickers_cut", cutout=.45, gloss=.55, relief=False)
r.mat("sticker_back", "#e6e0cf", gloss=.15)
r.mat("plaid", "#ffffff", tex="plaid", tile=.44, gloss=.06, wrap=.5, relief=1)
r.mat("plaid_plain", "#7a5534", tex="cloth", tile=.35, gloss=.06, wrap=.5)
r.mat("vinyl", "#ffffff", tex="vinyl", tile=.62, gloss=.50, relief=1)
r.mat("worn_through", "#ffffff", tex="worn_cut", cutout=.45, gloss=.06, wrap=.4, relief=False)
r.mat("silver_tape", "#ffffff", tex="tape", tile=.30, metal=.35, gloss=.55, relief=1)
r.mat("foam", "#ffffff", tex="foam", tile=.30, gloss=.03, wrap=.7, relief=1)
r.mat("lining", "#1b1a1c", tex="cloth", tile=.4, gloss=.05)
r.mat("lamp_shade", "#cdb58c", tex="shade", tile=.45, gloss=.06, glow="#ffb765", power=1.15, twosided=True)
r.mat("tarnished", "#a8874e", tex="chip", tile=.35, metal=.85, gloss=.50, relief=.7)
r.mat("coin_metal", "#c98a5e", tex="chip", tile=.40, metal=.9, gloss=.55, relief=.9)
r.mat("spring_steel", "#9a9ca0", metal=.9, gloss=.55)
r.mat("lint", "#ffffff", tex="lint", tile=.30, gloss=.02, wrap=1, relief=.8)
r.mat("cord_flex", "#3a2c22", gloss=.40)
r.mat("pillow_cord", "#4f8f86", tex="corduroy", tile=.125, gloss=.08, wrap=.7, relief=1)
r.mat("pillow_brick", "#a8503f", tex="corduroy", tile=.125, gloss=.08, wrap=.7, relief=1)

# -- where things are --------------------------------------------------------------------------------------
CX, CZ = 0.0, 5.6
APOTHEM = 5.6
SIDES = [180 - 360 / 7 * k for k in range(7)]          # which way each wall looks out; the first has the door in it
RIM = 4.50                                              # the foot of the raised wall round the bowl
DECK, LIP = .74, 1.036


def polar(q, a, y=0.0):
    a = math.radians(a)
    return V(CX + q * sin(a), y, CZ + q * cos(a))


# The bowl: how high above its bottom at each distance from the middle. Flat, then steeper and steeper up to 25 degrees, then the
# ridge, which is a step 28 degrees steep with a level shelf behind it. TopArena's tops run on these very numbers.
def _bowl():
    out, h, q = [(0.0, 0.0), (1.0, 0.0), (1.55, 0.0)], 0.0, 1.55
    slope = lambda q: .465 * smooth((q - 1.55) / 1.45)
    while q < 3.449:
        h += slope(q + .05) * .1
        q += .1
        out.append((round(q, 2), round(h, 4)))
    for q, more in ((3.48, .0145), (3.52, .034), (3.60, .0765), (3.64, .0925), (3.68, .101), (3.74, .1055), (3.82, .108), (3.95, .109)):
        out.append((q, round(h + more, 4)))
    return out


PROFILE = _bowl()
BOTTOM = -PROFILE[-1][1]


def depth(q):
    """The height of the floor at a distance from the middle."""
    if q >= PROFILE[-1][0]:
        return 0.0
    for (a, b), (c, d) in zip(PROFILE, PROFILE[1:]):
        if q <= c:
            return BOTTOM + b + (d - b) * (q - a) / (c - a)


# -- shapes this room needs that the kit has not got -----------------------------------------------------------
def skin(p, pts, mat, uv, flip=False, away=None, ring=False, **kw):
    """A surface through pts[i][j], with uv(i, j) in metres. It faces dv x du, or away from a place: away(point) is what is inside."""
    b = bmesh.new()
    lay = b.loops.layers.uv.new("UVMap")
    soft = b.edges.layers.int.new("soft")
    vs = [[b.verts.new(q) for q in row] for row in pts]
    tu, tv = r.tiles(mat)
    m, n = len(pts), len(pts[0])
    for i in range(m if ring else m - 1):
        for j in range(n - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            corner = [vs[a % m][c] for a, c in q]
            g = b.faces.new(corner)
            for l, (a, c) in zip(g.loops, q):
                w = uv(a, c)
                l[lay].uv = (w[0] / tu, w[1] / tv)
    b.normal_update()
    if away:
        flip = sum(g.normal.dot(g.calc_center_median() - Vector(away(g.calc_center_median()))) * g.calc_area() for g in b.faces) < 0
    if flip:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    kw.setdefault("soft_to", 34)
    return p._take(b, mat, Matrix(), uv="keep", **kw)


def puff(p, m, size, mat, rad=.05, step=.07, shape=None, colour=None, turn=0, off=(0, 0)):
    """Something stuffed: a box with round edges on the frame m, pushed about by shape(q). The cloth goes over the top and down
    the front in one piece. It gives at(face, a, b, lift), which finds a place on it: a and b in metres from the middle of the
    face, and on past its edge down the next one. Faces: top, front, back, left, right."""
    h = [s / 2 for s in size]
    rad = min(rad, *(v * .98 for v in h))
    ticks = []
    for v in h:
        inner = v - rad
        n = max(1, round(2 * inner / step))
        mid = [-inner + 2 * inner * i / n for i in range(n + 1)] if inner > 1e-4 else [0]
        ends = [-inner - rad, -inner - rad * .72, -inner - rad * .36]
        ticks.append(ends + mid + [-e for e in ends[::-1]])

    def rounded(q):
        core = Vector(clamp(q[i], -(h[i] - rad), h[i] - rad) for i in range(3))
        d = Vector(q) - core
        q = core + d.normalized() * rad if d.length > 1e-9 else core
        return Vector(shape(q)) if shape else q
    b = bmesh.new()
    lay = b.loops.layers.uv.new("UVMap")
    tu, tv = r.tiles(mat)
    seen = {}

    def vert(q):
        key = tuple(round(v, 5) for v in q)
        if key not in seen:
            seen[key] = b.verts.new(rounded(q))
        return seen[key]
    hx, hy, hz = h
    # axis, side, the two others, and how the cloth lies there, so that the checks meet at the edges
    faces = ((1, 1, 0, 2, lambda q: (q[0], -q[2])), (1, -1, 0, 2, lambda q: (q[0], q[2] - 2 * (hy + hz))),
             (2, 1, 0, 1, lambda q: (q[0], -(hz + hy - q[1]))), (2, -1, 0, 1, lambda q: (q[0], hz + hy - q[1])),
             (0, 1, 2, 1, lambda q: (hx + hy - q[1], -q[2])), (0, -1, 2, 1, lambda q: (-(hx + hy - q[1]), -q[2])))
    for ax, s, i, j, lie in faces:
        for a0, a1 in zip(ticks[i], ticks[i][1:]):
            for b0, b1 in zip(ticks[j], ticks[j][1:]):
                qs = []
                for a, c in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
                    q = [0, 0, 0]
                    q[ax], q[i], q[j] = s * h[ax], a, c
                    qs.append(tuple(q))
                want = [0, 0, 0]
                want[ax] = s
                e1, e2 = Vector(qs[1]) - Vector(qs[0]), Vector(qs[3]) - Vector(qs[0])
                if e1.cross(e2).dot(Vector(want)) < 0:
                    qs = qs[::-1]
                try:
                    g = b.faces.new([vert(q) for q in qs])
                except ValueError:
                    continue
                for l, q in zip(g.loops, qs):
                    u, v = lie(q)
                    if turn:
                        u, v = v, u
                    l[lay].uv = ((u + off[0]) / tu, (v + off[1]) / tv)
    tone = (lambda q, back=m.inverted(): colour(back @ q)) if colour else None
    p._take(b, mat, m, uv="keep", soft_to=180, colour=tone)

    def raw(face, a, c):
        if face == "top":
            if c > hz:
                return a, hy - (c - hz), hz
            if c < -hz:
                return a, hy - (-hz - c), -hz
            if a > hx:
                return hx, hy - (a - hx), c
            if a < -hx:
                return -hx, hy - (-hx - a), c
            return a, hy, c
        if face == "front":
            if c > hy:
                return a, hy, hz - (c - hy)
            if a > hx:
                return hx, c, hz - (a - hx)
            if a < -hx:
                return -hx, c, hz - (-hx - a)
            return a, c, hz
        if face == "back":
            return a, c, -hz
        return (hx if face == "right" else -hx), c, a

    def at(face, a, c, lift=0.0):
        q = rounded(raw(face, a, c))
        if not lift:
            return m @ q
        e = .004
        d1, d2 = rounded(raw(face, a + e, c)) - rounded(raw(face, a - e, c)), rounded(raw(face, a, c + e)) - rounded(raw(face, a, c - e))
        n = d1.cross(d2)
        n = n.normalized() if n.length > 1e-12 else Vector(UP)
        if n.dot(q) < 0 and abs(n.dot(q.normalized())) > .05 or face == "top" and abs(c) < hz * .8 and n.y < 0:
            n = -n
        return m @ (q + n * lift)
    return at


def patch(p, lie, mat, w, h, cell=None, n=(6, 6), turn=0, colour=None, tile=False):
    """Something thin on something else: lie(a, b) is a place on it, for a and b in metres from the middle of the patch."""
    ct, st = cos(math.radians(turn)), sin(math.radians(turn))
    spot = lambda u, v: Vector(lie((u - .5) * w * ct - (v - .5) * h * st, (u - .5) * w * st + (v - .5) * h * ct))
    e = .02
    face = (spot(.5, .5 + e) - spot(.5, .5 - e)).cross(spot(.5 + e, .5) - spot(.5 - e, .5))
    away = spot(.5, .5) - Vector(lie(0, 0, 0))
    flip = face.dot(away) < 0
    fn = (lambda u, v: spot(1 - u, v)) if flip else spot
    if tile:
        k = r.tile(mat)
        return p.sheet(fn, *n, mat, uv_scale=(w / k, h / k), colour=colour, soft_to=80)
    u0, v0, u1, v1 = cell
    return p.sheet(fn, *n, mat, uv_scale=((u0 - u1) if flip else (u1 - u0), v1 - v0), uv_at=(u1 if flip else u0, v0), colour=colour, soft_to=80)


def rounded(outline, times_=2, k=.22):
    """The same outline with its corners cut off, and the corners that leaves."""
    pts = [Vector(q) for q in outline]
    for _ in range(times_):
        pts = [q for a, b in zip(pts, pts[1:] + pts[:1]) for q in (a.lerp(b, k), a.lerp(b, 1 - k))]
    return [tuple(q) for q in pts]


def slab(p, outline, hole, y0, y1, bevel, mat, colour=None, dish=0.0, twist=0.0, groove=0.0):
    """A flat ring with any outline, (x, z), and a round hole: the plain layers of a top. dish: how much lower its edge is than
    its middle. twist: degrees that the top of it is turned against the bottom. groove: how deep a line runs round its side."""
    n = len(outline)
    pts = [Vector((x, 0, z)) for x, z in outline]
    inn = []
    for i in range(n):
        d = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        o = Vector((d.z, 0, -d.x))
        inn.append(-o if o.dot(pts[i]) > 0 else o)
    turned = lambda q, y: Vector((q.x * cos(t := math.radians(twist) * (y - y0) / (y1 - y0)) + q.z * sin(t), y - dish * (q.length / .3) ** 2, q.z * cos(t) - q.x * sin(t)))
    mid = lerp(y0, y1, .5)
    rows = [(bevel, y0, 0), (bevel * .3, y0 + bevel * .3, 2), (0, y0 + bevel, 2)]
    rows += [(0, mid - groove, 1), (groove, mid - groove * .4, 2), (groove, mid + groove * .4, 2), (0, mid + groove, 2)] if groove else []
    rows += [(0, y1 - bevel, 1), (bevel * .3, y1 - bevel * .3, 2), (bevel, y1, 2)]
    b = bmesh.new()
    flat = b.faces.layers.int.new("flat")
    made = [[b.verts.new(turned(q + o * k, y)) for q, o in zip(pts, inn)] for k, y, _ in rows]
    for lo, hi, (_, _, kind) in zip(made, made[1:], rows[1:]):
        for i in range(n):
            b.faces.new([lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]])[flat] = kind
    rounds = 28
    hole *= 1 + .06 * (y1 * 97 % 1)                       # no two of them in the same place
    ends = [[b.verts.new(turned(V(sin(TAU * k / rounds) * hole, 0, cos(TAU * k / rounds) * hole), y)) for k in range(rounds)] for y in (y0, y1)]
    # An outline may lean over itself, as a wave does, so the flat faces are filled and not spun.
    for row, inner in ((made[0], ends[0]), (made[-1], ends[1])):
        back = row + inner
        for t in tessellate_polygon([[Vector((v.co.x, v.co.z, 0)) for v in row], [Vector((v.co.x, v.co.z, 0)) for v in inner]]):
            g = b.faces.new([back[k] for k in t])
            g.normal_update()
            if (g.normal.y > 0) != (row is made[-1]):
                g.normal_flip()
            g[flat] = 1
    for k in range(rounds):
        e = (k + 1) % rounds
        b.faces.new([ends[0][k], ends[0][e], ends[1][e], ends[1][k]])[flat] = 1
    b.normal_update()
    hollow = lambda g: all(v in inside for v in g.verts)
    inside = set(ends[0] + ends[1])
    for g in b.faces:
        if hollow(g) and g.normal.dot(Vector((g.calc_center_median().x, 0, g.calc_center_median().z))) > 0:
            g.normal_flip()
    if sum(g.normal.dot(Vector((g.calc_center_median().x, 0, g.calc_center_median().z))) * g.calc_area() for g in b.faces if g[flat] == 1 and abs(g.normal.y) < .5 and not hollow(g)) < 0:
        bmesh.ops.reverse_faces(b, faces=[g for g in b.faces if not (g[flat] == 1 and abs(g.normal.y) > .5) and not hollow(g)])
    p._planar(b, mat, (0, 0, 0), kw := {})
    return p._take(b, mat, Matrix(), colour=colour, **kw)


# What a moulded ear, leaf and wave are when cut across: how far out, how far up, and which of two colours.
EAR = [(-1, -.1, 0), (-.93, .55, 0), (-.68, .95, 0), (-.47, .60, 0), (-.45, .52, 1), (0, .10, 1), (.45, .52, 1), (.47, .60, 0), (.68, .95, 0), (.93, .55, 0), (1, -.1, 0), (.72, -.9, 0), (-.72, -.9, 0)]
LEAF = [(-1, 0, 0), (-.95, .22, 0), (-.5, .66, 0), (-.13, .86, 0), (-.05, .34, 1), (.05, .34, 1), (.13, .86, 0), (.5, .66, 0), (.95, .22, 0), (1, 0, 0), (.85, -.40, 0), (0, -.8, 0), (-.85, -.40, 0)]
WAVE = [(-1, 0, 1), (-.90, .60, 1), (-.62, .98, 1), (-.36, .96, 1), (-.33, .90, 0), (.05, .52, 0), (.45, .30, 0), (.86, .26, 0), (1, 0, 0), (.80, -.7, 0), (-.80, -.7, 0), (-.97, -.12, 0)]


def horn(p, spine, wide, high, section, mat, one, two=None, bank=0.0, span=(0, 1), taper=False):
    """Something that grows out of a top and thins to its tip: a section carried along places (x, y, z), so wide and so high to
    each side of them. bank: degrees that it leans. span: how much of its length has the second colour in it. taper: what is in
    the middle of the section narrows to nothing at both ends."""
    n, m = len(spine), len(section)
    key = lambda q: (round(q[0], 5), round(q[1], 5), round(q[2], 5))
    look, rings, run, round_ = {}, [], [0], [0]
    for a, b in zip(spine, spine[1:]):
        run.append(run[-1] + (b - a).length)
    for a, b in zip(section, section[1:] + section[:1]):
        round_.append(round_[-1] + math.hypot(b[0] - a[0], (b[1] - a[1]) * .5) * max(wide))
    for i in range(n):
        d = (spine[min(n - 1, i + 1)] - spine[max(0, i - 1)]).normalized()
        side = d.cross(UP).normalized()
        up = side.cross(d).normalized()
        c, s = cos(math.radians(bank)), sin(math.radians(bank))
        side, up = side * c + up * s, up * c - side * s
        t = run[i] / run[-1]
        thin = max(.06, smooth(t / .34) * smooth((1 - t) / .42)) if taper else 1
        ring = [spine[i] + side * a * (thin if abs(a) < .5 else 1) * wide[i] + up * b * high[i] for a, b, _ in section]
        for q, (_, _, k) in zip(ring, section):
            look[key(q)] = two if two and k and span[0] <= run[i] / run[-1] <= 1 else one
            if two and k and i and run[i] / run[-1] > span[1]:
                look[key(q)] = one
        rings.append([*ring, ring[0]])
    rings = [[spine[0]] * (m + 1), *rings, [spine[-1]] * (m + 1)]
    along = [0, *run, run[-1]]
    return skin(p, rings, mat, lambda i, j: (round_[j], along[i]), away=lambda q: min(spine, key=lambda v: (v - q).length_squared), soft_to=100,
                colour=lambda q: look.get(key(q), one)(q))


def swirl(at, steps=3):
    """A line through (degrees, how far out, how high)."""
    return through([V(sin(math.radians(a)) * q, y, cos(math.radians(a)) * q) for a, q, y in at], 0, steps)[0]


def along_(values, n):
    """Those numbers, spread evenly over n places."""
    m = len(values) - 1
    return [lerp(values[min(m - 1, int(t))], values[min(m - 1, int(t)) + 1], t - min(m - 1, int(t))) for t in (m * i / (n - 1) for i in range(n))]


def rail(p, pts, rad, mat, seg=8, **kw):
    return p.tube(pts, rad, mat, seg=seg, _smooth=True, **kw)


# -- the bowl -----------------------------------------------------------------------------------------------------
ROUND = 144
dish = r.part("dish", solid=True, smooth_angle=60)
radii = [q for q, _ in PROFILE if q >= 1.55] + [4.07, 4.20, 4.33, 4.45]


def spun(q):
    """What years of it have done to the colour: a paler track where they run, dust where nothing goes."""
    d = math.hypot(q.x - CX, q.z - CZ)
    k = 1 + .10 * n3(q, .55, 3) + .05 * n3(q, 1.7, 9)
    k *= 1 + .10 * math.exp(-((d - 2.4) / .5) ** 2) - .10 * math.exp(-((d - 3.46) / .05) ** 2) + .16 * math.exp(-((d - 3.665) / .05) ** 2)
    return (k * .98, k, k * 1.01)


def seat_of(q, i):
    """The step round the flat middle: a groove as wide as a finger."""
    a = 360 * i / ROUND
    return polar(q, a, depth(q))


flat_ = [0.0, .5, 1.0, 1.40, 1.515, 1.532, 1.55]
skin(dish, [[seat_of(q, -i) - UP * (.006 if q == 1.532 else 0) for q in flat_] for i in range(ROUND)], "bowl_middle", lambda i, j: (0, 0), ring=True, away=lambda q: q - UP, colour=grey(1))
uv_ = dish.uv
for g in dish.bm.faces:
    for l in g.loops:
        l[uv_].uv = ((l.vert.co.x - CX) / 3.2 + .5, (l.vert.co.z - CZ) / 3.2 + .5)
skin(dish, [[seat_of(q, -i) for q in radii] for i in range(ROUND)], "bowl_swept", lambda i, j: (4 * i / ROUND, (radii[j] - 1.55) / 2.95), ring=True, away=lambda q: q - UP, colour=spun)


# -- the frame: seven walls with round corners -------------------------------------------------------------------------
def frame_path(rho=.75, step=.40):
    """From the right-hand jamb of the door round to the left-hand one and over the door back again: places, which way is in, metres run."""
    corner = [polar(APOTHEM / cos(math.pi / 7), (SIDES[k] + SIDES[(k + 1) % 7]) / 2 if k < 6 else 180 + 180 / 7) for k in range(7)]
    pts = [V(.81, 0, 0)]
    half = math.pi / 7
    cut = rho * math.tan(half)
    for k in range(7):
        c = corner[k]
        back, on = (pts[-1] - c).normalized(), ((corner[(k + 1) % 7] if k < 6 else V(-.81, 0, 0)) - c).normalized()
        a, b = c + back * cut, c + on * cut
        n = max(1, round((a - pts[-1]).length / step))
        p0 = pts[-1]
        pts += [p0.lerp(a, i / n) for i in range(1, n + 1)]
        mid = c + (back + on).normalized() * rho / cos(half)
        for i in range(1, 9):
            t = i / 8
            q = a.lerp(b, t)
            pts.append(mid + (q - mid).normalized() * rho)
    n = round((V(-.81, 0, 0) - pts[-1]).length / step)
    p0 = pts[-1]
    pts += [p0.lerp(V(-.81, 0, 0), i / n) for i in range(1, n + 1)]
    over = len(pts)
    pts += [V(x, 0, 0) for x in (-.4, 0, .4)]
    ins, run = [], [0]
    m = len(pts)
    for i in range(m):
        d = (pts[(i + 1) % m] - pts[i - 1]).normalized()
        ins.append(V(-d.z, 0, d.x))
        run.append(run[-1] + (pts[(i + 1) % m] - pts[i]).length)
    return pts, ins, run, over


PTS, INS, RUN, OVER = frame_path()
# How far the face stands in, going up it: a round foot, the draft that lets it out of the mould, the line where the two halves of
# that met, a shoulder, and the edge that the lid sits on. Then down the back.
FACE = [(.125, -.02), (.125, 0), (.070, .012), (.030, .045), (.008, .100), (0, .170), (-.006, .74), (-.014, 1.5), (-.022, 2.268), (-.020, 2.276), (-.006, 2.286), (-.006, 2.300), (-.020, 2.310), (-.023, 2.318),
        (-.032, 3.15), (-.033, 3.28), (-.028, 3.305), (.020, 3.330), (.046, 3.352), (.055, 3.385), (.052, 3.43), (.036, 3.462), (.006, 3.480), (-.030, 3.492), (-.044, 3.520), (-.050, 3.80), (-.058, 3.828), (-.080, 3.842), (-.150, 3.842), (-.20, 3.80)]
BACK = [(-.20, 3.15), (-.20, -.02)]
SHELL_ = FACE + BACK


def stand_in(y):
    for (a, b), (c, d) in zip(FACE[1:], FACE[2:]):
        if b <= y <= d:
            return a + (c - a) * (y - b) / max(1e-9, d - b)
    return -.05


def on_wall(s, y, out=0.0):
    """A place on the walls: metres round from the right-hand side of the door, height, and how far it stands off."""
    s %= RUN[-1]
    i = max(k for k in range(len(PTS)) if RUN[k] <= s + 1e-9)
    t = (s - RUN[i]) / (RUN[i + 1] - RUN[i])
    j = (i + 1) % len(PTS)
    n = INS[i].lerp(INS[j], t).normalized()
    return PTS[i].lerp(PTS[j], t) + n * (stand_in(y) + out) + UP * y


def middle_of(k):
    """How far round the middle of wall k is."""
    want = polar(APOTHEM, SIDES[k])
    return min((RUN[i] + (RUN[i + 1] - RUN[i]) * t / 20 for i in range(len(PTS)) for t in range(20)), key=lambda s: (on_wall(s, 1) - UP - want).length)


def sunned(q):
    k = 1 + .06 * n3(q, .5, 2) + .04 * n3(q, 1.9, 5)
    k *= .90 + .10 * smooth(q.y / .6)
    edge = .16 * math.exp(-((q.y - 3.385) / .05) ** 2) + .14 * math.exp(-((q.y - 3.835) / .02) ** 2) + .12 * math.exp(-((q.y - 2.293) / .008) ** 2)
    fade = .10 * smooth((q.y - 1.2) / 2)
    return (k + edge, k * (1 + fade) + edge, k * (1 + 2.4 * fade) + edge * 1.4)


walls = r.part("frame", solid=True, smooth_angle=50)
rise = [0]
for (a, b), (c, d) in zip(SHELL_, SHELL_[1:]):
    rise.append(rise[-1] + math.hypot(c - a, d - b))
grid_ = [[PTS[i] + INS[i] * o + UP * y for o, y in SHELL_] for i in range(len(PTS))]
skin(walls, grid_, "frame_plastic", lambda i, j: (RUN[i], rise[j]), ring=True, colour=sunned, flip=True)
# The doorway: nothing below the head of it.
gone = [g for g in walls.bm.faces if all(v.co.y < 3.151 for v in g.verts) and all(abs(v.co.x) < .812 and v.co.z < .3 for v in g.verts)]
bmesh.ops.delete(walls.bm, geom=gone, context="FACES")
for s in (-1, 1):
    side_ = [V(s * .81, y, o) for o, y in [q for q in SHELL_ if q[1] <= 3.151]]
    walls.mesh(side_, [tuple(range(len(side_)))[::s]], "frame_plastic", closed=False, colour=grey(1))
walls.mesh([(-.81, 3.15, -.20), (.81, 3.15, -.20), (.81, 3.15, -.032), (-.81, 3.15, -.032)], [(0, 1, 2, 3)], "frame_plastic", closed=False, colour=grey(1))

# -- the floor of the pockets, and the blocks between them, which are one with the bowl -------------------------------------
POCKETS = {"door": (180.0, 1.75), "sofa": (SIDES[2] - 180 / 7, 1.72), "chair": (SIDES[4] - 180 / 7, 1.45)}
way_out = lambda a: V(sin(math.radians(a)), 0, cos(math.radians(a)))
sideways = lambda a: V(-cos(math.radians(a)), 0, sin(math.radians(a)))    # towards smaller angles
MID = V(CX, 0, CZ)


def to_wall(a, x, over=.0):
    """How far out along the way a, moved x sideways, the wall is."""
    d, s = way_out(a), sideways(a) * x
    return min((APOTHEM + over - s.dot(way_out(k))) / d.dot(way_out(k)) for k in SIDES if d.dot(way_out(k)) > .05)


rim = r.part("rim", solid=True, smooth_angle=50)
rows = 3
floor_ = []
for i in range(ROUND):
    a = -360 * i / ROUND
    far = to_wall(a, 0, .05)
    floor_.append([polar(lerp(4.45, far, j / rows), a) for j in range(rows + 1)])


def swept_up(q):
    """Dust lies where the floor meets something."""
    d = math.hypot(q.x - CX, q.z - CZ)
    a = math.degrees(math.atan2(q.x - CX, q.z - CZ))
    near = to_wall(a, 0) - d
    k = 1 + .08 * n3(q, .7, 3)
    return mix(grey(k), (1.5, 1.05, .62), .50 * smooth((.50 - near) / .45) * (.6 + .5 * n3(q, 3, 1)))


skin(rim, floor_, "blue_plastic", lambda i, j: (0, 0), ring=True, away=lambda q: q - UP, colour=swept_up)
covered = lambda q: not any((q - MID).dot(way_out(a)) > 0 and abs((q - MID).dot(sideways(a))) < w + .14 for a, w in POCKETS.values())
bmesh.ops.delete(rim.bm, geom=[g for g in rim.bm.faces if all(covered(v.co) for v in g.verts)], context="FACES")       # under the blocks
for g in rim.bm.faces:
    for l in g.loops:
        l[rim.uv].uv = (l.vert.co.x / 2.4, l.vert.co.z / 2.4)
# Two tools made the bowl and the pockets, and this is where they met.
rail(rim, [polar(4.45, -360 * i / ROUND, -.003) for i in range(ROUND + 1)], .013, "blue_plastic", 8, colour=(1.25, 1.2, 1.15))

EDGE = [(.130, -.004), (.100, .002), (.074, .010), (.052, .021), (.033, .037), (.019, .058), (.010, .085), (.003, .115), (0, .150), (-.012, .40), (-.024, .72), (-.034, .96), (-.040, .995), (-.056, 1.024), (-.080, LIP), (-.112, LIP), (-.136, 1.024), (-.150, .995), (-.156, .96),
        (-.170, .80), (-.182, .765), (-.205, .746), (-.245, DECK)]


def block_edge(one, two):
    """The outline of the block from one pocket to the next, seen from above, with the open floor on its left; and how high the lip is."""
    (a0, w0), (a1, w1) = POCKETS[one], POCKETS[two]
    out, tall = [], []
    ends = []
    for a, w, s in ((a0, w0, 1), (a1, w1, -1)):
        far, near = to_wall(a, s * w, .07), math.sqrt(RIM ** 2 - w * w)
        ends.append((MID + sideways(a) * s * w, way_out(a), far, near, a - s * math.degrees(math.asin(w / RIM))))
    c, d, far, near, b0 = ends[0]
    cut = .46
    b1 = ends[1][4]
    if b1 > b0:
        b1 -= 360
    turn = math.degrees(cut / RIM)
    n = 4
    out += [c + d * lerp(far, near + cut, i / n) for i in range(n)]
    A, B, K = c + d * (near + cut), polar(RIM, b0 - turn), c + d * near
    out += [A * (1 - t) ** 2 + K * 2 * t * (1 - t) + B * t * t for t in (i / 9 for i in range(10))]
    first = len(out)
    long = math.radians(b0 - b1 - 2 * turn) * RIM
    n = round(long / .19)
    out += [polar(RIM, lerp(b0 - turn, b1 + turn, i / n)) for i in range(1, n)]
    last = len(out)
    c, d, far, near, _ = ends[1]
    A, B, K = c + d * (near + cut), polar(RIM, b1 + turn), c + d * near
    out += [B * (1 - t) ** 2 + K * 2 * t * (1 - t) + A * t * t for t in (i / 9 for i in range(10))]
    out += [c + d * lerp(near + cut, far, i / 4) for i in range(1, 5)]
    for i in range(len(out)):
        s = (i - first + 1) / n * long
        tall.append(.12 + .88 * smooth((min(s, long - s) - .02) / .62))
    return out, tall


def rubbed(tall_at):
    def tone(q):
        k = .97 + .07 * n3(q, .8, 4) + .05 * n3(q, 2.6, 8)
        k *= .84 + .16 * smooth(q.y / .35)
        thin = smooth((q.y - .93) / .10)                 # where it is thin some light gets through
        return (k * (1 + .55 * thin), k * (1 + .38 * thin), k * (1 + .16 * thin))
    return tone


BLOCKS, DECKS = {}, []
for one, two in (("door", "sofa"), ("sofa", "chair"), ("chair", "door")):
    line, tall = block_edge(one, two)
    m = len(line)
    outs = []
    for i in range(m):
        d = (line[min(i + 1, m - 1)] - line[max(i - 1, 0)]).normalized()
        outs.append(V(-d.z, 0, d.x))
    lift = lambda y, k: y if y <= .73 else DECK + (y - DECK) * k
    grid_ = [[line[i] + outs[i] * o + UP * lift(y, tall[i]) for o, y in EDGE] for i in range(m)]
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)
    up_ = [0]
    for (a, b), (c, d) in zip(EDGE, EDGE[1:]):
        up_.append(up_[-1] + math.hypot(c - a, d - b))
    skin(rim, grid_, "blue_plastic", lambda i, j: (run[i], up_[j]), flip=True, colour=rubbed(tall))
    BLOCKS[(one, two)] = (line, outs, tall, run)
    # The deck behind it, as far as the walls.
    inner = [row[-1] for row in grid_]
    a0 = math.degrees(math.atan2(inner[0].x - CX, inner[0].z - CZ))
    a1 = math.degrees(math.atan2(inner[-1].x - CX, inner[-1].z - CZ))
    while a1 > a0:
        a1 -= 360
    outer = []
    for k in range(-1, 14):                               # the corners of the frame that lie behind this block
        ca = 180 - 180 / 7 - 360 / 7 * k
        for turn in (360, 0, -360):
            if a1 < ca + turn < a0:
                outer.append((ca + turn, polar((APOTHEM + .04) / cos(math.pi / 7) - .05, ca, DECK)))
    outer = [q for _, q in sorted(outer, key=lambda e: e[0])]
    ring_ = inner + outer
    DECKS.append(outer)
    rim.mesh([tuple(q) for q in ring_], [tuple(range(len(ring_)))], "blue_plastic", closed=False, colour=grey(.95))
    rim.bm.faces.ensure_lookup_table()
    g = rim.bm.faces[-1]
    g.normal_update()
    if g.normal.y < 0:
        g.normal_flip()
    for l in g.loops:
        l[rim.uv].uv = (l.vert.co.x / 2.4, l.vert.co.z / 2.4)

# A bead where the decks meet the walls, no further than the blocks go.
in_pocket = lambda q, more=0.0: any((q - MID).dot(way_out(a)) > 0 and abs((q - MID).dot(sideways(a))) < w + more for a, w in POCKETS.values())
beads, s_ = [[]], 0.0
while s_ < RUN[OVER - 1]:
    q = on_wall(s_, DECK + .004, .004)
    if in_pocket(q, .03):
        beads.append([])
    else:
        beads[-1].append(q)
    s_ += .06
for line_ in beads:
    if len(line_) > 4:
        rail(rim, [line_[0], *line_[3:-3:4], line_[-1]], .026, "blue_plastic", 8, colour=grey(1.05))


def buttress(s, wide=.33, tall=.45, thick=.078):
    """A gusset that keeps the wall off the deck: straight, round at its toe and its top, and thinner upwards to leave the mould."""
    q, d = on_wall(s, DECK), (on_wall(s + .02, 1) - on_wall(s - .02, 1)).normalized()
    n = V(-d.z, 0, d.x)
    n = n if n.dot(MID - q) > 0 else -n
    prof = [(-.03, -.01), (wide, -.01), (wide, .022), (wide - .008, .042), (wide - .026, .060)] + [(lerp(wide - .026, .070, t), .060 + (tall - .105) * t ** 1.10) for t in (.25, .5, .75, 1)] + [(.060, tall - .020), (.042, tall - .005), (.018, tall), (-.03, tall)]
    rows = []
    for o, y in prof:
        rows.append((q + n * o + UP * y, lerp(1, .70, y / tall)))
    c, heart = .013, q + n * wide * .3 + UP * tall * .3
    ring = lambda out, inset: [a + d * out * k + (heart - a).normalized() * inset for a, k in rows]
    rim.loft([ring(-thick / 2, c), ring(-thick / 2 + c * .35, c * .3), ring(-thick / 2 + c, 0), ring(thick / 2 - c, 0), ring(thick / 2 - c * .35, c * .3), ring(thick / 2, c)], "blue_plastic", soft=False, soft_to=50, colour=lambda v: grey(1.0 + .22 * smooth((v.y - DECK - tall + .2) / .25)))


for k, offs in ((1, (-1.75, 1.35)), (2, (-1.75, -.20)), (3, (.30, 1.80)), (4, (-1.80, .10)), (5, (-.15, 1.75)), (6, (-1.35, 1.75))):
    for o in offs:
        buttress(middle_of(k) + o)

# What the mould leaves behind: rings where the pins pushed it out, a post for a screw that was never put in, and the gate.
for a, q in ((131, 5.06), (99, 5.05), (24, 5.02), (-25, 5.03), (263, 5.05), (229, 5.07)):
    c = polar(q, a, DECK)
    rim.lathe([(.116, -.02), (.110, .009), (.102, .009), (.096, -.02)], tuple(c), "blue_plastic", 28, caps=False, colour=grey(1.12))
for a, q in ((118, 5.28), (6, 5.18), (245, 5.24)):
    c = polar(q, a, DECK)
    rim.lathe([(.150, -.03), (.092, .012), (.080, .040), (.072, .235), (.066, .247), (.036, .247), (.031, .240), (.030, .06), (0, .06)], tuple(c), "blue_plastic", 24, caps=False, colour=lambda v: grey(.98 + .3 * smooth((v.y - DECK - .2) / .05)))
    for i in range(4):                                # and four webs that hold it up
        t = math.radians(a + 45 + 90 * i)
        out_, aside = V(sin(t), 0, cos(t)), V(cos(t), 0, -sin(t))
        web = [(.060, -.01), (.158, -.01), (.158, .016), (.150, .026), (.092, .176), (.084, .184), (.060, .184)]
        rim.loft([[c + out_ * q + UP * y + aside * w * lerp(1, .75, y / .19) for q, y in web] for w in (-.012, -.009, .009, .012)], "blue_plastic", soft=False, colour=grey(1.05))
mould = r.part("mould_marks", loose=True, lm=0)
mould.lathe([(.075, -.003), (.070, .004), (.058, .0055), (.050, .0035), (.022, .003), (.019, .012), (.012, .016), (0, .0165)], tuple(polar(0, 0, BOTTOM)), "blue_plastic", 28, caps=False, colour=(1.5, 1.4, 1.2))

# Raised borders on the walls, as there are on anything that was cheap to make look expensive.
trim = r.part("frame_trim", smooth_angle=60)


def border(k, x0, x1, y0, y1, rad=.24, thick=.020):
    s0 = middle_of(k)
    pts = []
    for cx, cy, a0 in ((x1 - rad, y0 + rad, -90), (x1 - rad, y1 - rad, 0), (x0 + rad, y1 - rad, 90), (x0 + rad, y0 + rad, 180)):
        pts += [(cx + rad * cos(math.radians(a0 + 90 * i / 7)), cy + rad * sin(math.radians(a0 + 90 * i / 7))) for i in range(8)]
    fine = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = max(1, round(math.dist(a, b) / .45))
        fine += [(lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n)) for i in range(n)]
    rail(trim, [on_wall(s0 + x, y, .002) for x, y in [*fine, fine[0]]], thick, "frame_plastic", 8, colour=grey(1.10))


for k in range(1, 7):
    border(k, -1.95, 1.95, 1.86, 3.05)

# -- the lid -------------------------------------------------------------------------------------------------------------------
lid = r.part("lid", loose=True, lm=0, smooth_angle=60)
OUTER = [PTS[i] + INS[i] * -.10 for i in range(len(PTS))]
high = lambda t: 3.846 + .035 * smooth(t / .02) + (.92 * (1 - (1 - t) ** 2.3) if t > 0 else 0)
steps = (0, .02, .05, .10, .17, .26, .37, .50, .64, .80, 1)
skin(lid, [[OUTER[i].lerp(MID, t) + UP * high(t) for t in steps] for i in range(len(OUTER))], "lid_clear", lambda i, j: (OUTER[i % len(OUTER)].lerp(MID, steps[j]).x, OUTER[i % len(OUTER)].lerp(MID, steps[j]).z), ring=True, away=lambda q: q + UP)
ribs = r.part("lid_ribs", loose=True, lm=0)
rail(ribs, [MID + polar(1.35, a * 10, 0) - V(CX, 0, CZ) + UP * (high(1 - 1.35 / 5.7) - .012) for a in range(37)], .030, "lid_rib", 8)
for k in range(7):
    c = polar((APOTHEM + .1) / cos(math.pi / 7) - .10, 180 - 180 / 7 - 360 / 7 * k)
    n = 1 - 1.35 / (c - MID).length
    ribs.tube([c.lerp(MID, n * t) + UP * (high(n * t) - .012) for t in (i / 9 for i in range(1, 10))], .026, "lid_rib", 8, _smooth=True)
# Seven hooks hold it down.
hooks = r.part("lid_hooks")
for k in range(7):
    s = middle_of(k) + (0 if k else 1.55)
    q, d = on_wall(s, 3.6), (on_wall(s + .02, 1) - on_wall(s - .02, 1)).normalized()
    n = V(-d.z, 0, d.x)
    n = n if n.dot(MID - q) > 0 else -n
    base = PTS[0] * 0 + V(q.x, 0, q.z) - n * stand_in(3.6)
    prof = [(.024, 3.546), (.036, 3.549), (.041, 3.558), (.036, 3.570), (.018, 3.598), (.011, 3.640), (.011, 3.905), (.005, 3.936), (-.012, 3.954), (-.150, 3.957), (-.165, 3.942), (-.165, 3.90), (-.035, 3.90), (-.028, 3.89), (-.028, 3.625), (-.012, 3.580)]
    slim = lambda w, y: w * (1 - .16 * smooth((3.66 - y) / .10))
    ring = lambda w, i=0: [base + d * slim(w, y) + n * (o - i * (1 if o > -.02 else -.4)) + UP * (y - i * (1 if y > 3.9 else -.4)) for o, y in prof]
    hooks.loft([ring(-.21, .010), ring(-.207, .003), ring(-.198), ring(.198), ring(.207, .003), ring(.21, .010)], "blue_plastic", soft=False, soft_to=50, colour=grey(1.05))
    for i in range(4):
        a = base + n * .011 + UP * (3.655 + .036 * i)
        rail(hooks, [a - d * .13, a + d * .13], .008, "blue_plastic", 6, colour=grey(1.2))
    hooks.tube([base - d * .262 + n * -.020 + UP * 3.872, base + d * .262 + n * -.020 + UP * 3.872], .017, "blue_plastic", 12, colour=grey(.95))          # what it turns on, and what holds that
    for s_ in (-1, 1):
        hooks.box((.030, .075, .060), tuple(base + d * s_ * .236 + n * -.040 + UP * 3.862), "blue_plastic", (0, math.degrees(math.atan2(n.x, n.z)), 0), bevel=.008, segments=2)

# And beyond it somebody's bedroom, in the evening, much too large to be in focus.
above = r.part("bedroom", (CX, 3.0, CZ), lm=0, loose=True)
SKY = 40
skin(above, [[V(SKY * sin(math.radians(90 * j / 14)) * sin(TAU * i / 48), SKY * .7 * cos(math.radians(90 * j / 14)), SKY * sin(math.radians(90 * j / 14)) * cos(TAU * i / 48)) for j in range(15)] for i in range(48)],
     "bedroom", lambda i, j: (.5 + .5 * j / 14 * sin(TAU * i / 48), .5 + .5 * j / 14 * cos(TAU * i / 48)), ring=True, away=lambda q: q * 2)


def bezel():
    """The way in is moulded like the rest: a fat rim with a gutter in it, turned round the corners overhead, and held by six screws
    that sit deep in their posts, as they do on anything a child is to have."""
    p = r.part("doorframe")
    w, h, low = DOOR_WIDTH / 2, DOOR_HEIGHT, -.02
    # Away from the opening, and out of the wall.
    front = [(0, .118), (.003, .134), (.012, .143), (.024, .145), (.033, .141), (.038, .130), (.041, .121), (.050, .119), (.058, .123), (.064, .137), (.073, .152), (.090, .162), (.120, .166),
             (.152, .163), (.172, .152), (.183, .134), (.187, .110), (.190, -.06)]
    line = [(0, -.17), *front, (.190, -.17)]
    path = [((-w, low), 180), ((-w, .5), 180), ((-w, h - .45), 180), *[((-w, h), 180 - 15 * k) for k in range(7)], ((-.25, h), 90), ((.25, h), 90), *[((w, h), 90 - 15 * k) for k in range(7)],
            ((w, h - .45), 0), ((w, .5), 0), ((w, low), 0)]
    rings = []
    for (x, y), a in path:
        way = V(cos(math.radians(a)), sin(math.radians(a)), 0)
        rings.append([V(x, y, 0) + way * u + V(0, 0, z) for u, z in line])

    def worn(q):
        """Paler where it sticks out and shoulders rub past it, grimy down in the gutter and by the floor."""
        u = max(abs(q.x) - w, q.y - h, 0)
        rubs = smooth((q.z - .150) / .016) * (.5 + .5 * n3(q, 5, 71)) * smooth((2.2 - q.y) / .8)
        k = 1 + .30 * rubs - .34 * smooth((.012 - abs(u - .048)) / .008) - .20 * smooth((.16 - q.y) / .16)
        return k, k, k
    span, run = [0.0], [0.0]
    for a, b in zip(line, line[1:]):
        span.append(span[-1] + math.dist(a, b))
    for a, b in zip(rings, rings[1:]):
        run.append(run[-1] + (a[12] - b[12]).length)
    skin(p, rings, "blue_plastic", lambda i, j: (span[j], run[i]), colour=worn, away=lambda q: V(0 if abs(q.x) < w else q.x, min(q.y, h), -.02))
    # Feet that spread, so that it stands.
    for s in (-1, 1):
        p.box((.225, .075, .30), (s * (w + .098), .0225, .025), "blue_plastic", bevel=.018, segments=3, colour=grey(.92))
    # Posts for the screws. The heads lie at the bottom of them.
    for k, (x, y, turn) in enumerate(((-w - .122, .34, 12), (-w - .122, 1.72, 71), (w + .122, .34, 40), (w + .122, 1.72, 3), (-.46, h + .122, 55), (.46, h + .122, 28))):
        at = (x, y, .160)
        p.lathe([(.0370, 0), (.0350, .0110), (.0325, .0135), (.0275, .0135), (.0250, .0120), (.0240, .0064), (0, .0062)], at, "blue_plastic", 24, (90, 0, 0), caps=False, colour=lambda q: grey(1.12 if q.z > .1705 else .42))
        p.lathe([(.0190, .0064), (.0180, .0086), (.0110, .0100), (0, .0104)], at, "spring_steel", 18, (90, 0, 0), caps=False)
        for a in (turn, turn + 90):
            p.box((.0205, .0042, .0016), (x, y, .1702), "lining", (0, 0, a), bevel=0)
    # Two arrows that show which way the lid goes on, and a sill to step over, with ribs.
    for s in (-1, 1):
        arrow = [(s * a, b) for a, b in ((.030, .038), (.115, .080), (.030, .122))]
        p.plate(rounded(arrow, 2, .16)[::s], .010, (0, h + .042, .1605), "frame_plastic", bevel=.0025)
    p.box((DOOR_WIDTH + .01, .03, .30), (0, .003, -.02), "frame_plastic", bevel=.010)
    for k in range(7):
        p.box((DOOR_WIDTH - .10, .006, .012), (0, .0195, -.130 + .036 * k), "frame_plastic", bevel=.0025, colour=grey(1.08))


bezel()

# -- the sofa -----------------------------------------------------------------------------------------------------------------
def stand(a, out, x, turn=0, y=0.0):
    """A frame on the floor of a pocket: out along its middle and x sideways, facing the bowl but for turn degrees."""
    q = MID + way_out(a) * out + sideways(a) * x + UP * y
    return (q.x, q.y, q.z), a + 180 + turn


def soiled(seed, base=1.0, spill=()):
    """What a cloth's colour is times: rubbed pale on what sticks out, greasy where heads and hands go, and what was spilt."""
    def tone(q):
        k = base * (1 + .10 * n3(q, 2.2, seed) + .07 * n3(q, 6.5, seed * 3))
        c = (k, k, k)
        old = smooth((n3(q, 3.1, seed + 40) - .22) / .14)
        c = tuple(v * lerp(1, m, .55 * old) for v, m in zip(c, (.72, .64, .55)))
        for x, y, z, rad in spill:
            d = (q - V(x, y, z)).length / rad * (1 + .25 * n3(q, 9, seed))
            ring = math.exp(-((d - .92) / .09) ** 2)
            c = tuple(v * lerp(1, m, clamp(.38 * smooth((1 - d) / .12) + .45 * ring)) for v, m in zip(c, (.60, .48, .36)))
        return c
    return tone


SOFA_AT, SOFA_YAW = stand(POCKETS["sofa"][0], 4.96, -.27, 4)
so = r.part("sofa", SOFA_AT, (0, SOFA_YAW, 0), lm=.8, smooth_angle=60, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3, cooldown=.6))
wear = r.part("sofa_wear", SOFA_AT, (0, SOFA_YAW, 0), lm=0, loose=True, smooth_angle=70)
INNER, ARM_W = .82, .20
I4 = Matrix()
# The box of it, and the rail across the front, which has gone down in the middle.
so.box((1.62, .16, .74), (0, .205, -.03), "lining", bevel=.004)
bow = lambda q: V(q.x, q.y - .026 * (1 - (q.x / .84) ** 2), q.z + .006 * n3(q, 4))
front = puff(so, place((0, .235, .352)), (1.68, .215, .10), "plaid", .032, .10, bow, soiled(3, .92))
for y in (-.082,):
    rail(wear, [front("front", x / 20 * 1.64 - .82, y, .001) for x in range(21)], .0062, "plaid_plain", 6, colour=(1.5, 1.35, 1.1))


def arm(s):
    cx, cy, rad = .112, .548, .128
    sec = [(0, .125), (0, .22), (-.002, .33), (-.004, .42), (-.010, .478)]
    sec += [(cx + rad * cos(math.radians(a)), cy + rad * sin(math.radians(a))) for a in (196, 176, 156, 136, 116, 96, 76, 56, 36, 16, -4, -20, -33)]
    sec += [(.210, .452), (.2055, .42), (.2035, .37), (.203, .30), (.203, .20), (.203, .125)]
    zs = [-.42 + .84 * i / 13 for i in range(14)]
    # Elbows, for thirty years.
    def give(x, y, z):
        top = smooth((y - .56) / .10)
        k = .024 * math.exp(-((z - .22) / .15) ** 2) + .010 * math.exp(-((z + .12) / .1) ** 2)
        q = V(x, y - top * k, z)
        return V(s * (INNER + q.x + .006 * n3((x, y, z), 5, s * 3) + .010 * top * math.exp(-((z - .25) / .2) ** 2)), q.y + .004 * n3((x, y, z), 7, 5), z)
    grid = [[give(x, y, z) for x, y in sec] for z in zs]
    run = [0]
    for a, b in zip(sec, sec[1:]):
        run.append(run[-1] + math.dist(a, b))
    skin(so, grid, "plaid", lambda i, j: (run[j] * s + .11, zs[i]), away=lambda q: V(s * (INNER + .11), min(q.y, .54), q.z), colour=soiled(5 + s, .96, [(s * .93, .66, .05, .10)] if s > 0 else ()), soft_to=70)
    # The front of it is a panel tacked on, with a cord round.
    edge = grid[-1]
    mid = V(s * (INNER + .108), .50, .42)
    low = V(s * (INNER + .102), .28, .42)
    core = lambda q: mid if q.y > .5 else V(low.x, q.y * .92 + .02, .42)
    rings = [[q.lerp(core(q), k) + V(0, 0, o) for q in edge] for k, o in ((0, 0), (.045, .014), (.16, .022), (.55, .030), (.86, .032))]
    so.loft(rings, "plaid", uv_all=lambda q: (q.x + .13, q.y + .07), colour=soiled(9 + s, .94), soft=True)
    rail(wear, [q.lerp(core(q), .02) + V(0, 0, .009) for q in edge], .0068, "plaid_plain", 6, colour=(1.5, 1.35, 1.1))

    def on(t, z, lift=0.0):
        """t metres round the section from the foot of the inner side, z along the arm, and on down over the front of it."""
        i = max(k for k in range(len(sec) - 1) if run[k] <= clamp(t, 0, run[-1] - 1e-6))
        k = (t - run[i]) / (run[i + 1] - run[i])
        x, y = lerp(sec[i][0], sec[i + 1][0], k), lerp(sec[i][1], sec[i + 1][1], k)
        o = V(x - cx, y - cy, 0) if y > .45 else V(-1 if x < .1 else 1, 0, 0)
        o = o.normalized()
        return give(x + o.x * lift, y + o.y * lift, z)
    return on, run, sec


ARMS = {s: arm(s) for s in (-1, 1)}
CELLS = [(.004, .004, .496, .496), (.504, .004, .996, .496), (.004, .504, .496, .996), (.504, .504, .996, .996)]     # worn_cut.png
top_t = lambda s: ARMS[s][1][10]
patch(wear, lambda a, b, l=.0045: ARMS[1][0](top_t(1) + a, .245 + b, l), "worn_through", .30, .32, CELLS[0], (10, 8))
patch(wear, lambda a, b, l=.0045: ARMS[-1][0](top_t(-1) - .02 + a, .20 + b, l), "worn_through", .24, .40, CELLS[1], (9, 9), turn=8)
patch(wear, lambda a, b, l=.0045: ARMS[-1][0](top_t(-1) + a, -.13 + b, l), "silver_tape", .40, .052, n=(12, 2), turn=-7, tile=True)

# The back: three cushions that are sewn to it and to each other. They lean, and the middle one leans most.
BUTTONS = []
for i in (-1, 0, 1):
    m = place((i * .668, .600 - .012 * (i == 0), -.292 - .012 * (i == 0)), (-11 - 2 * (i == 0), 0, i * -.6))

    def shape(q, i=i):
        x, y, z = q
        front_ = smooth((z + .02) / .06)
        fat = (1 - (x / .336) ** 4) * (1 - (y / .335) ** 4)
        z += front_ * (.034 * max(0, fat) ** .6 - .012)
        z -= front_ * .040 * math.exp(-((x - .03 * i) ** 2 + (y + .03) ** 2) / .020)      # somebody's shoulders
        for bx in (-.155, .155):
            z -= front_ * .052 * math.exp(-(math.sqrt((x - bx) ** 2 + (y - .115) ** 2 + .0004) - .02) / .050)
        y -= .016 * smooth((y - .2) / .1) * (1 - (x / .34) ** 2)
        return V(x + .006 * n3(q, 5, i), y + .007 * n3(q, 6, i + 4), z + .007 * n3(q, 8, i + 9))
    at = puff(so, m, (.672, .66, .22), "plaid", .085, .036, shape, soiled(12 + i, .97, [(.10, .06, .13, .085)] if i == 1 else ()), off=(i * .668 + .06, .02))
    seam = [(-.292, -.30 + .066 * k) for k in range(9)] + [(-.244 - .048 * cos(t), .244 + .048 * sin(t)) for t in (math.pi / 8 * k for k in range(1, 5))]
    seam += [(-.244 + .061 * k, .292) for k in range(1, 5)]
    seam += [(-x, y) for x, y in reversed(seam[:-1])]
    rail(wear, [at("front", x, y, .002) for x, y in seam], .0062, "plaid_plain", 6, colour=(1.5, 1.35, 1.1))
    for bx in (-.155, .155):
        q, q2 = at("front", bx, .115, -.001), at("front", bx, .115, .02)
        if (i, bx) == (0, .155):       # that one came off, and its thread is still there
            rail(wear, [q, q + V(.004, -.012, .014), q + V(.012, -.045, .020), q + V(.004, -.075, .026)], .0016, "plaid_plain", 4, colour=(1.8, 1.7, 1.5))
            continue
        wear.lathe([(.0205, -.006), (.0215, .000), (.0195, .0045), (.012, .0075), (0, .0085)], tuple(q + (q2 - q).normalized() * .002), "plaid", 16, (79, 0, 0), caps=False, colour=(1.15, 1.1, 1.0))
        for k in range(5):                             # the cloth is gathered in to it
            t = TAU * (k + .3) / 5
            rail(wear, [at("front", bx + cos(t) * u, .115 + sin(t) * u, .0008) for u in (.020, .034, .050)], [.0030, .0022, .0006], "plaid", 4, caps=False, colour=grey(.62))
    BUTTONS.append(at)
so.box((2.00, .60, .05), (0, .43, -.425), "plaid", (-6, 0, 0), bevel=.012, colour=grey(.75))

# The seats. The middle one is where everybody sat.
SEATS = []
for i, (x, deep, yaw_) in enumerate(((-.546, .040, 1.2), (0, .072, -.8), (.546, .046, -2.0))):
    m = place((x, .402 - .010 * (i == 1), .070 + .006 * i), (1.5, yaw_, (1.4, -.5, -1.6)[i]))

    def shape(q, deep=deep, i=i):
        x, y, z = q
        up = smooth((y + .05) / .10)
        y += up * (.022 * (1 - (x / .27) ** 4) * (1 - (z / .33) ** 4) - deep * math.exp(-((x + .02 * (i - 1)) ** 2 / .030 + (z - .02) ** 2 / .042)))
        y -= .012 * (1 - up) * (1 - (x / .27) ** 2)
        z += .020 * smooth((z - .2) / .1) * (1 - (y / .085) ** 2) * (1 - (x / .28) ** 4)
        for k in range(4):                         # creases, out of the hollow and into the corners
            a = .8 + k * 1.55 + i * .3
            d = abs(-(x) * sin(a) + (z) * cos(a))
            y -= up * .0065 * math.exp(-(d / .012) ** 2) * smooth((math.hypot(x, z) - .08) / .08) * (x * cos(a) + z * sin(a) > 0)
        return V(x + .005 * n3(q, 6, i), y + .005 * n3(q, 7, i + 3), z + .005 * n3(q, 6, i + 6))
    spill = [[(-.62, .48, .16, .095)], [(.09, .46, .28, .06), (-.10, .45, -.02, .13)], [(.45, .49, -.02, .07)]][i]
    at = puff(so, m, (.548, .168, .66), "plaid", .040, .042, shape, soiled(20 + i, (1.0, .92, 1.0)[i]), off=(x + .03, .05))
    SEATS.append(at)
    hx, hy, hz = .274, .084, .33
    loop = lambda up: ([at("front", hx * (k / 7 - 1), up * hy, .0015) for k in range(15)] + [at("right", hz * (1 - k / 7), up * hy, .0015) for k in range(15)] +
                       [at("back", hx * (1 - k / 7), up * hy, .0015) for k in range(15)] + [at("left", hz * (k / 7 - 1), up * hy, .0015) for k in range(15)])
    for up in (1, -1):
        pts = loop(up)
        fine = [pts[0]] + [b for a, b in zip(pts, pts[1:]) if (a - b).length > 1e-3]
        rail(wear, [*fine, fine[0]], .0066, "plaid_plain", 6, colour=(1.5, 1.35, 1.1))
S0, S1, S2 = SEATS
HZ = .33
patch(wear, lambda a, b, l=.0045: S1("top", -.03 + a, .285 + b, l), "worn_through", .42, .20, CELLS[1], (12, 9))
patch(wear, lambda a, b, l=.0045: S0("top", .10 + a, .27 + b, l), "worn_through", .22, .22, CELLS[0], (8, 9), turn=20)


def split(at, a0, a1, s0, tall, fat):
    """A seam that has gone, along the front edge: foam pushing out between two lips of cloth, and the last threads across it."""
    long = a1 - a0
    gap = lambda u: tall * sin(math.pi * clamp(u, .001, .999) ** .72) ** .60 * (1 + .60 * noise.noise(V(u * 6, s0, 3)) + .25 * noise.noise(V(u * 19, s0, 5)))
    lump = lambda u, v: at("top", a0 + long * u, s0 + gap(u) * v, -.004 + fat * sin(math.pi * u) ** .7 * (1 - v * v) ** .6 * (1 + .75 * noise.noise(V(u * 6, v * 1.7, 4)) + .45 * noise.noise(V(u * 17, v * 4, 1))))
    n = (34, 12)
    skin(wear, [[lump(i / n[0], 2 * j / n[1] - 1) for j in range(n[1] + 1)] for i in range(n[0] + 1)], "foam", lambda i, j: (long * i / n[0], tall * 2 * j / n[1]), away=lambda q: at("top", (a0 + a1) / 2, s0, -.10),
         colour=lambda q: mix("#ffffff", "#c79c50", .35 + .8 * n3(q, 11, 2)), soft_to=80)
    for v in (-1, 1):
        lip = lambda u, k: at("top", a0 + long * u, s0 + v * (gap(u) + .004 + .016 * (1 - k)), .0035 + .016 * sin(math.pi * clamp(k * .8)) * sin(math.pi * u) ** .5 * (1 + .5 * noise.noise(V(u * 9, v, 7))))
        skin(wear, [[lip(i / 18, k / 3) for k in range(4)] for i in range(19)], "plaid", lambda i, j: (a0 + long * i / 18 + .03, v * .02 * j / 3), away=lambda q: at("top", (a0 + a1) / 2, s0, -.10), colour=grey(.95), soft_to=80)
        rail(wear, [lip(i / 24, 1) for i in range(25)], [.0030 + .0016 * abs(noise.noise(V(i * .9, v, 2))) for i in range(25)], "plaid_plain", 5, colour=(1.9, 1.75, 1.45))
    for u, w in ((.10, .02), (.91, -.01)):
        a, b = at("top", a0 + long * u, s0 - gap(u) - .006, .008), at("top", a0 + long * (u + w), s0 + gap(u + w) + .006, .008)
        c = at("top", a0 + long * (u + w / 2), s0, .010 + fat * .8 * sin(math.pi * u))
        rail(wear, through([a, c, b], 0, 4)[0], .0014, "plaid_plain", 4, colour=(1.9, 1.8, 1.6))


split(S2, -.205, .125, HZ + .062, .023, .017)
# Two lengths of tape, on the middle one, one of them put on in a hurry. They go over the edge and hold the front to the top.
for a0, turn, w in ((-.115, 5, .30), (-.030, -16, .34)):
    k = 0 if a0 < -.1 else .0022
    patch(wear, lambda a, b, l=0.0: S1("top", a0 + a, HZ + .02 + b, .0060 + k + l + .0014 * abs(noise.noise(V(a * 60, b * 40, a0 * 9)))), "silver_tape", .050, w, n=(3, 16), turn=turn, tile=True)

# What it stands on. One leg went, and what was found for it is three coins.
for x, z in ((-.92, .33), (.92, -.36), (-.92, -.36)):
    so.lathe([(.020, 0), (.023, .004), (.026, .05), (.033, .108), (.036, .126)], (x, 0, z), "walnut", 14, lean=(-.012 * math.copysign(1, x), 0), colour=grey(.8))
    so.lathe([(.0205, -.001), (.0245, .002), (.0245, .008), (.0215, .010)], (x, 0, z), "tarnished", 14, caps=False)
COIN = .040


def coin(p, m, seed=0):
    """Nobody's money: a hare on it, and beads round the edge."""
    prof = [(0, .0035), (.150, .0035), (.170, .0045), (.178, .0015), (.190, 0), (.200, .003), (.204, .010), (.204, COIN - .010), (.200, COIN - .003), (.190, COIN), (.178, COIN - .0015), (.170, COIN - .0045), (.150, COIN - .0035), (0, COIN - .0035)]
    tone = lambda q: mix("#6f4a34", "#ffffff", smooth(.62 + .7 * n3(q, 7, seed)))
    n = len(p.bm.verts)
    p.lathe(prof, (0, 0, 0), "coin_metal", 40, colour=tone)
    oval = lambda cx, cz, rx, rz, turn=0, k=28: [(cx + cos(turn) * a + sin(turn) * b, cz - sin(turn) * a + cos(turn) * b) for a, b in ((sin(t) * rx, cos(t) * rz) for t in (TAU * i / k for i in range(k)))]
    for flip in (0,) if seed == 2 else ():             # of the others only the edge is to be seen
        y = COIN - .0037 if not flip else .0037 - .0050
        for high, o in zip((.0050, .0062, .0056), (oval(-.012, -.040, .052, .044, .3), oval(.020, .045, .017, .066, .30), oval(.056, .030, .015, .062, .72))):
            p.prism(o, high, (0, y, 0), "coin_metal", bevel=.0014, colour=grey(1.05))
        for i in range(30):
            t = TAU * i / 30
            p.lathe([(.0062, 0), (.0045, .0026), (0, .0032)][:: 1], (cos(t) * .160, COIN - .0040 if not flip else .0040, sin(t) * .160), "coin_metal", 10, (180 * flip, 0, 0), caps=False)
    p.bm.verts.ensure_lookup_table()
    for v in p.bm.verts[n:]:
        v.co = m @ v.co


coins = r.part("coins", tuple(place(SOFA_AT, (0, SOFA_YAW, 0)) @ V(.905, 0, .335)), (0, SOFA_YAW, 0), lm=.6, touch=dict(sounds=["metal_1", "tink_1"], volume=.35))
for i, (dx, dz, turn) in enumerate(((0, 0, 20), (.012, -.010, 95), (-.010, .008, 200))):
    coin(coins, place((dx, i * (COIN + .0004), dz), (0, turn, 0)), i)
coins.lathe([(.034, 3 * COIN), (.034, .128)], (0, 0, 0), "walnut", 28, colour=grey(.6))

# A spring that has had enough. Knock it and it says so.
sp = r.part("spring", tuple(place(SOFA_AT, (0, SOFA_YAW, 0)) @ V(-.36, .150, .318)), (0, SOFA_YAW, 0), loose=True, swing=dict(sounds=["twang", "creak_0"], volume=.45, stiffness=60, damping=.8, push=60, limit=22))
rail(sp, [V((.034 + .004 * t) * cos(TAU * 4.3 * t), -.006 - .122 * t + .012 * t * t, .010 + .030 * t + (.034 + .004 * t) * sin(TAU * 4.3 * t)) for t in (i / 96 for i in range(97))], .0034, "spring_steel", 7)

SM = place(SOFA_AT, (0, SOFA_YAW, 0))
box_ = lambda size, at, rot=0: r.collider(size, tuple(SM @ V(*at)), (0, SOFA_YAW, 0))
box_((1.66, .45, .80), (0, .225, .0))
box_((2.02, .85, .24), (0, .425, -.34))
for s in (-1, 1):
    box_((.25, .66, .86), (s * .935, .33, 0))
for x, what in ((-.546, "Sit"), (.546, "Sit")):
    r.spot("seat", tuple(SM @ V(x, .47, .10)), (0, SOFA_YAW, 0), name="sofa_seat", text=what)
r.spot("seat", tuple(SM @ V(0, .47, .06)), (0, SOFA_YAW + 90, 0), name="sofa_bed", lie=True, text="Lie down", size=[.30, .3, .55])
for i, x in enumerate((-.546, 0, .546)):
    r.spot("touch", tuple(SM @ V(x, .47, .07)), (0, SOFA_YAW, 0), name=f"sofa_spring_{i + 1}", sounds=["creak_0", "creak_1"], volume=.35, reach=7, size=[.46, .12, .5], cooldown=1.2)

# Two cushions, neither of them the sofa's.
def pillow(p, s, fat, mat, seed, n=26):
    """Two squares of cloth sewn together with a cord between them, round at the corners and not quite filled there. What is in it has slid down,
    its top has been knocked in with the edge of a hand, and somebody's back has left a hollow in the front."""
    R_ = .20                                                     # how round a corner is, against half a side

    def plan(u, v):
        out = []
        dx, dz = (max(0, abs(k) - (1 - R_)) / R_ for k in (u, v))
        for k, a, b in ((u, dx, dz), (v, dz, dx)):
            out.append(math.copysign(1 - R_ + R_ * a * math.sqrt(1 - b * b / 2), k) if a else k)
        x, z = out
        return x * (1 - .055 * (1 - v * v)), z * (1 - .055 * (1 - u * u))
    lean_ = .10 if seed % 2 else -.14
    chop = lambda u, v: math.exp(-((u - lean_ - .10 * (v + 1)) / .17) ** 2) * smooth((.02 - v) / .75)

    def spot(u, v, up):
        x, z = plan(u, v)
        near = min(1 - abs(u), 1 - abs(v))                           # to the seam
        along = v if 1 - abs(u) < 1 - abs(v) else u
        k = max(0, (1 - u ** 2) * (1 - v ** 2)) ** .40
        k *= 1 + .20 * v + .10 * n3((u, v, up), 1.3, seed)
        k *= 1 - .52 * chop(u, v)
        if up > 0:
            k *= 1 - .20 * math.exp(-((u + .15) / .55) ** 2 - ((v - .10) / .45) ** 2)
        y = fat * k
        y += .0032 * math.sin(along * 12 + 2.2 * n3((along, up, 0), 2, seed)) * math.exp(-((near - .13) / .11) ** 2) * (1 - along ** 4)     # gathered by its seam
        for cu, cv in ((-1, -1), (-1, 1), (1, -1), (1, 1)):          # and pleats that run in from the corners
            dx, dz = u - cu, v - cv
            far = math.hypot(dx, dz)
            y += .010 * min(1, k * 2.5) * math.sin(math.atan2(-dz * cv, -dx * cu) * 6 + seed + cu) * math.exp(-((far - .42) / .26) ** 2)
        z += (.115 * math.exp(-((u - lean_) / .30) ** 2) + .02 * (1 - u * u)) * max(0, -v) ** 3                                             # the top edge has gone down with it
        return V(s / 2 * x + .003 * n3((u, v, 0), 2, seed), up * max(0, y) + .006 * math.sin(3 * u + seed) * (1 - near), s / 2 * z)

    place_ = lambda i: math.sin(math.pi / 2 * (2 * i / n - 1)) * .55 + (2 * i / n - 1) * .45

    def side(up):
        return [[spot(place_(i), place_(j), up) for j in range(n + 1)] for i in range(n + 1)]
    for up in (1, -1):
        rows = side(up)
        # The cloth is laid by how far it goes, not as seen from above, or its ribs run together at the seams.
        us, vs = [[0] * (n + 1) for _ in rows], [[0] * (n + 1) for _ in rows]
        h = n // 2
        for a in range(n + 1):
            for b in range(h, n):
                us[b + 1][a] = us[b][a] + (rows[b + 1][a] - rows[b][a]).length
                vs[a][b + 1] = vs[a][b] + (rows[a][b + 1] - rows[a][b]).length
            for b in range(h, 0, -1):
                us[b - 1][a] = us[b][a] - (rows[b][a] - rows[b - 1][a]).length
                vs[a][b - 1] = vs[a][b] - (rows[a][b] - rows[a][b - 1]).length
        tone = {}
        for i in range(n + 1):                                       # darker in a fold and by the seam, and rubbed where it stands out
            for j in range(n + 1):
                ring = [rows[a][b].y * up for a in range(max(0, i - 2), min(n, i + 2) + 1) for b in range(max(0, j - 2), min(n, j + 2) + 1)]
                rise = (rows[i][j].y * up - sum(ring) / len(ring)) / .010
                u, v = place_(i), place_(j)
                k = 1.06 + .34 * max(-1, min(1, rise)) - .34 * math.exp(-min(1 - abs(u), 1 - abs(v)) / .07) - .16 * chop(u, v) + .10 * n3(rows[i][j], 6, seed)
                if seed == 8 and up > 0:                             # tea, once, and it was not blotted
                    d = math.hypot(u - .28, (v - .34) * 1.2) / (.36 + .07 * n3((u, v, 5), 3, 4))
                    k *= 1 - .20 * smooth((1.04 - d) / .10) - .24 * math.exp(-((d - .93) / .10) ** 2)
                tone[tuple(rows[i][j])] = grey(max(.35, k))
        skin(p, rows, mat, lambda i, j: (us[i][j] + seed, vs[i][j]), away=lambda q: V(0, -up * .3, 0), soft_to=180, colour=lambda q: tone[tuple(q)])
    e = side(1)
    edge = [e[i][0] for i in range(n)] + [e[n][j] for j in range(n)] + [e[n - i][n] for i in range(n)] + [e[0][n - j] for j in range(n)]
    rail(p, [*edge, edge[0]], .0052, mat, 6, colour=lambda q: grey(1.18 + .25 * n3(q, 14, seed)))


for name, at, rot, size, mat in (("cushion", (.60, .640, -.048), (66, -16, 4), .42, "pillow_cord"), ("cushion_stained", (-.66, .625, -.046), (62, 24, -8), .38, "pillow_brick")):
    m = SM @ place(at)
    c = r.part(name, tuple(SM @ V(*at)), (rot[0], SOFA_YAW + rot[1], rot[2]), loose=True, turned=True, grab=dict(name="Cushion", mass=.3, lands="soft", home_after=240), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35))
    pillow(c, size, size * .20, mat, 3 if name == "cushion" else 8)

# -- the recliner, which has lost what it was for ----------------------------------------------------------------------------------
CHAIR_AT, CHAIR_YAW = stand(POCKETS["chair"][0], 5.02, .10, -13)
ch = r.part("recliner", CHAIR_AT, (0, CHAIR_YAW, 0), lm=.8, smooth_angle=60, touch=dict(sounds=["cloth_1", "creak_1"], volume=.3, cooldown=.8))
torn_ = r.part("recliner_wear", CHAIR_AT, (0, CHAIR_YAW, 0), lm=0, loose=True, smooth_angle=70)
hide = lambda seed, base=1.0: (lambda q: tuple(base * v * (1 + .14 * n3(q, 2.4, seed) + .08 * n3(q, 7, seed + 5)) for v in (1, 1, 1)))
ch.box((.76, .055, .78), (0, .030, -.02), "black_plastic", bevel=.012)
puff(ch, place((0, .19, -.02)), (.70, .27, .80), "vinyl", .035, .10, None, hide(2, .72))
def welt(at, w, h, d, up, mat="vinyl", rad=.0056, tone=grey(.62), n=9, sides=("front", "right", "back", "left"), lift=.0015):
    """A cord sewn into the edge of something stuffed, w, h and d across, as high as up says (-1 to 1)."""
    x, y, z = w / 2, up * h / 2, d / 2
    way = dict(front=lambda t: ("front", x * t, y, lift), right=lambda t: ("right", -z * t, y, lift), back=lambda t: ("back", -x * t, y, lift), left=lambda t: ("left", z * t, y, lift))
    line = []
    for s in sides:
        for k in range(n):
            q = at(*way[s](2 * k / (n - 1) - 1))
            if not line or (q - line[-1]).length > 2e-3:
                line.append(q)
    rail(torn_, [*line, line[0]] if len(sides) == 4 else line, rad, mat, 6, colour=tone)


def panel(at, face, w, h, rad=.05, lift=.0015, thick=.0052, tone=grey(.62)):
    """The same round a panel that is sewn into one face."""
    line = [(cx + rad * cos(math.radians(a0 + 30 * i)), cy + rad * sin(math.radians(a0 + 30 * i))) for cx, cy, a0 in ((w / 2 - rad, h / 2 - rad, 0), (rad - w / 2, h / 2 - rad, 90), (rad - w / 2, rad - h / 2, 180), (w / 2 - rad, rad - h / 2, 270)) for i in range(4)]
    fine = []
    for a, b in zip(line, line[1:] + line[:1]):
        k = max(1, round(math.dist(a, b) / .12))
        fine += [(lerp(a[0], b[0], i / k), lerp(a[1], b[1], i / k)) for i in range(k)]
    rail(torn_, [at(face, *q, lift) for q in [*fine, fine[0]]], thick, "vinyl", 6, colour=tone)


for s in (-1, 1):
    side_ = puff(ch, place((s * .415, .315, -.01)), (.155, .515, .84), "vinyl", .055, .08, lambda q, s=s: V(q.x + s * .012 * (1 - (q.y / .26) ** 2) * (1 - (q.z / .42) ** 4), q.y, q.z + .004 * n3(q, 6, s)), hide(4 + s, .86), turn=1)
    panel(side_, "front", .112, .455, .030)
    panel(side_, "right" if s > 0 else "left", .770, .450, .060)

    def pad_(q, s=s):
        x, y, z = q
        up = smooth(y / .05)
        y += up * (.018 * (1 - (x / .115) ** 2) - .020 * math.exp(-((z - .20) / .13) ** 2) - .012 * math.exp(-((z + .06) / .02) ** 2))
        return V(x, y + .004 * n3(q, 9, s), z)
    top_ = puff(ch, place((s * .420, .600, .015), (0, 0, s * -1.5)), (.225, .125, .84), "vinyl", .056, .055, pad_, hide(7 + s), turn=1)
    welt(top_, .225, .125, .84, -.70, n=8)
    if s > 0:
        patch(torn_, lambda a, b, l=.0045: top_("top", a, .25 + b, l), "worn_through", .22, .34, CELLS[2], (8, 12))
        patch(torn_, lambda a, b, l=.0045: top_("top", a * 1.0, -.10 + b, l), "silver_tape", .30, .052, n=(12, 2), turn=9, tile=True)
    else:
        patch(torn_, lambda a, b, l=.0045: top_("top", a, .19 + b, l), "worn_through", .20, .44, CELLS[3], (8, 14), turn=90)


def bum(q):
    x, y, z = q
    up = smooth((y + .04) / .10)
    y += up * (.030 * (1 - (x / .32) ** 4) * (1 - (z / .34) ** 4) - .062 * math.exp(-(x ** 2 / .040 + (z - .0) ** 2 / .045)))
    y -= up * .014 * math.exp(-((z - .205) / .010) ** 2) * (1 - (x / .34) ** 4)              # a seam across
    for k in range(5):
        a = .5 + k * 1.25
        d = abs(-x * sin(a) + z * cos(a))
        y -= up * .007 * math.exp(-(d / .012) ** 2) * smooth((math.hypot(x, z) - .10) / .08) * (x * cos(a) + z * sin(a) > 0)
    return V(x, y, z + .018 * smooth((z - .2) / .1) * (1 - (y / .1) ** 2))


seat_ = puff(ch, place((0, .405, .060), (-3, 0, 0)), (.660, .205, .70), "vinyl", .062, .045, bum, hide(11))
for up in (.80, -.80):
    welt(seat_, .660, .205, .70, up, sides=("left", "front", "right"))
patch(torn_, lambda a, b, l=.0045: seat_("top", .05 + a, .27 + b, l), "worn_through", .40, .26, CELLS[2], (12, 10), turn=90)
patch(torn_, lambda a, b, l=.0045: seat_("top", -.16 + a, .02 + b, l), "worn_through", .22, .16, CELLS[3], (8, 7), turn=30)
LEAN = place((0, .48, -.235), (-24, 0, 0))
puff(ch, LEAN @ place((0, .27, -.105)), (.66, .80, .10), "vinyl", .040, .10, None, hide(13, .7))
for k, (y, tall, fat, w, dent) in enumerate(((.045, .235, .165, .655, .030), (.270, .245, .180, .675, .024), (.525, .285, .215, .690, .046))):
    def roll(q, tall=tall, w=w, dent=dent, k=k):
        x, y, z = q
        fr = smooth((z + .02) / .06)
        z += fr * (.030 * (1 - (y / tall * 2) ** 2) - dent * math.exp(-(x ** 2 / .030 + y ** 2 / .008)))
        for j in range(-3, 4):                     # gathered along its seams
            z -= fr * .010 * math.exp(-((x - j * .095 - .02 * sin(k + j)) / .012) ** 2) * smooth((abs(y) / tall * 2 - .45) / .4)
        return V(x * (1 - .04 * (y / tall * 2) ** 2), y, z + .004 * n3(q, 7, k))
    back_ = puff(ch, LEAN @ place((0, y, .0)), (w, tall, fat), "vinyl", .072, .042, roll, hide(15 + k, (1, 1, .88)[k]))
    if k == 2:
        patch(torn_, lambda a, b, l=.0045: back_("front", -.10 + a, .03 + b, l), "worn_through", .26, .20, CELLS[3], (9, 8), turn=12)

# Where the footrest was: two pairs of iron scissors, still willing, with nothing on the end of them. Pull and they fold.
CM = place(CHAIR_AT, (0, CHAIR_YAW, 0))
works = r.part("footrest_works", tuple(CM @ V(0, .175, .372)), (0, CHAIR_YAW, 0), turned=True, loose=True, smooth_angle=30, hinge=dict(open=52, axis="x", seconds=.5, text="Put your feet up", sound="creak_1", shuts="metal_0"))


def bar(p, a, b, wide=.030, thick=.005, mat="spring_steel", x=0.0):
    """A flat strip of iron from a to b, both (y, z), round at its ends, on edge at x."""
    d = V(0, b[0] - a[0], b[1] - a[1]).normalized()
    side = V(0, -d.z, d.y)
    A, B = V(x, *a), V(x, *b)
    out = [A - side * cos(t) * wide / 2 - d * sin(t) * wide / 2 for t in (math.pi * i / 6 for i in range(7))] + [B + side * cos(t) * wide / 2 + d * sin(t) * wide / 2 for t in (math.pi * i / 6 for i in range(7))]
    p._pushed([tuple(q) for q in out], (thick, 0, 0), (0, 0, 0), mat, (0, 0, 0), .0012, colour=lambda q: mix("#ffffff", "#8a5a3c", .35 + .6 * n3(q, 16, 3)))


for s in (-1, 1):
    x = s * .235
    bar(works, (-.02, -.10), (.040, .185), x=x)
    bar(works, (-.09, -.08), (-.035, .150), x=x + s * .011)
    bar(works, (.060, .100), (-.060, .235), x=x - s * .011)
    bar(works, (.032, .165), (.070, .345), x=x + s * .011)
    bar(works, (-.040, .215), (.040, .335), x=x)
    for y, z in ((.035, .165), (-.043, .213), (.0115, .150), (.0405, .322), (-.036, .140)):
        works.lathe([(.0085, -.016), (.0085, .016), (.006, .021), (0, .022)], (x + .003, y, z), "spring_steel", 10, (0, 0, 90), caps=False)
        works.lathe([(.0085, -.004), (.006, .003), (0, .004)], (x - .013, y, z), "spring_steel", 10, (0, 0, 90), caps=False)
    # The plate that the pad was screwed to. One screw is still in it.
    works.box((.036, .15, .006), (x + s * .002, .075, .352), "spring_steel", (-12, 0, 2 * s), bevel=.0015, colour=(.8, .62, .5))
    for y in (.030, .120):
        works.lathe([(.0075, 0), (.0075, .0012), (0, .0012)], (x + s * .002, y, .3565 - .012 * (y - .075) / .045), "lining", 10, (78, 0, 0), caps=False)
works.lathe([(.0085, 0), (.0085, .003), (.004, .005), (.004, .030), (0, .032)][::1], (-.237, .120, .345), "spring_steel", 10, (72, 0, 0), caps=False)
rail(works, [V(-.235, .004, .02), V(.235, .004, .02)], .008, "spring_steel", 8)
lever = r.part("recliner_lever", tuple(CM @ V(.505, .30, .10)), (0, CHAIR_YAW, 0), turned=True, loose=True, hinge=dict(open=-48, axis="x", seconds=.35, text="Pull", sound="metal_2", shuts="metal_1"))
lever.lathe([(0, -.012), (.026, -.012), (.030, -.009), (.032, -.004), (.032, .004), (.029, .008), (.012, .010), (.011, .013), (0, .014)], (0, 0, 0), "spring_steel", 30, (0, 0, -90), caps=False)
rail(lever, through([(.010, 0, 0), (.022, .02, .05), (.026, .050, .11)], 0, 4)[0], .0075, "spring_steel", 8)
lever.tube(through([(.025, .044, .098), (.028, .074, .150), (.028, .100, .185)], [.0125, .0150, .0115], 4)[0], through([(0, 0, 0), (0, 1, 0), (0, 2, 0)], [.0125, .0150, .0115], 4)[1], "black_plastic", 12, ends="round", _smooth=True)
box2 = lambda size, at: r.collider(size, tuple(CM @ V(*at)), (0, CHAIR_YAW, 0))
box2((.68, .46, .80), (0, .23, .02))
for s in (-1, 1):
    box2((.21, .65, .84), (s * .42, .325, 0))
box2((.70, 1.10, .30), (0, .55, -.44))
r.spot("seat", tuple(CM @ V(0, .47, .10)), (0, CHAIR_YAW, 0), name="recliner_seat", text="Sit back")

# -- the lamp -------------------------------------------------------------------------------------------------------------------------
LAMP_AT, LAMP_YAW = stand(POCKETS["sofa"][0], 5.02, 1.17, 0)
lp = r.part("lamp_stand", LAMP_AT, (0, LAMP_YAW, 0), lm=.6, touch=dict(sounds=["metal_1"], volume=.3))
lp.lathe([(.150, 0), (.158, .004), (.160, .012), (.154, .020), (.120, .028), (.070, .038), (.034, .056), (.022, .080), (.018, .100)], (0, 0, 0), "tarnished", 32, colour=lambda q: mix("#ffffff", "#5b6a58", .35 + .8 * n3(q, 9, 2)))
bent = through([(0, .09, 0), (.004, .45, 0), (.018, .85, .006), (.052, 1.18, .014), (.060, 1.42, .018)], 0, 6)[0]
rail(lp, bent, .0115, "tarnished", 10, colour=lambda q: mix("#ffffff", "#5b6a58", .25 + .8 * n3(q, 7, 6)))
for y in (.30, .85):
    i = min(range(len(bent)), key=lambda k: abs(bent[k].y - y))
    lp.lathe([(.0118, -.014), (.017, -.010), (.0185, 0), (.017, .010), (.0118, .014)], tuple(bent[i]), "tarnished", 14, caps=False)
TOP_ = bent[-1]
lp.lathe([(.012, -.03), (.022, -.022), (.024, .030), (.020, .036), (0, .037)], tuple(TOP_), "tarnished", 16)
# Its flex goes all the way to a plug, and the plug is on the floor.
flex = r.part("lamp_flex", LAMP_AT, (0, LAMP_YAW, 0), lm=0, loose=True)
way_ = through([(-.13, .016, -.05), (-.20, .0065, -.07), (-.25, .0065, .06), (-.16, .0065, .22), (.02, .0065, .28), (.10, .0065, .42), (-.02, .0065, .52), (-.14, .0065, .47), (-.15, .0065, .60), (-.04, .0065, .72)], 0, 6)[0]
rail(flex, way_, .0060, "cord_flex", 7)
d_ = (way_[-1] - way_[-2]).normalized()
yaw_ = math.degrees(math.atan2(d_.x, d_.z))
flex.box((.036, .024, .040), tuple(way_[-1] + d_ * .018 + UP * .0065), "black_plastic", (0, yaw_, 0), bevel=.006, segments=2)
for s in (-1, 1):
    flex.box((.0016, .0065, .020), tuple(way_[-1] + d_ * .047 + V(d_.z, 0, -d_.x) * s * .0065 + UP * .0065), "tarnished", (0, yaw_, 0), bevel=0)
# The shade has been sat on, or fallen on, and was put back.
SH = r.part("lamp_shade", tuple(place(LAMP_AT, (0, LAMP_YAW, 0)) @ (TOP_ + UP * .03)), (0, LAMP_YAW, 0), loose=True, smooth_angle=70,
            swing=dict(limit=9, stiffness=46, damping=1.2, push=36, sounds=["creak_0"], volume=.15, stands=True),
            lamp=dict(bulb="lamp_shade", light=dict(colour="#ffae62", power=2.7, reach=6.5, bulb=.13, at=[0, .06, 0])))
TILT = place((0, 0, 0), (7, 0, -11))


def shade_at(u, v, out=0.0):
    a = TAU * u
    rad = lerp(.205, .115, v) + .004 * sin(a * 9) * (1 - v) + out
    y = lerp(-.115, .155, v)
    dent = math.exp(-((cos(a - 1.15) - 1) / .10) ** 2) * math.exp(-((v - .28) / .30) ** 2)
    rad *= 1 - .34 * dent
    return TILT @ V(cos(a) * rad, y + .010 * dent * sin(a * 3), sin(a) * rad)


SH.sheet(lambda u, v: shade_at(u, v), 60, 12, "lamp_shade", uv_scale=(3, .6),
         colour=lambda q: (lambda k: mix("#7a4a22", "#ffffff", k))(clamp(1.05 - ((TILT.inverted() @ q).y - .015) ** 2 / .022 + .10 * n3(q, 9, 2))))
SH.ball(.030, tuple(TILT @ V(0, .005, 0)), "lamp_shade", (1, 1.15, 1), 16, uv_all=(.5, .5), colour=(3.2, 3.0, 2.6))
SH.lathe([(.013, -.075), (.016, -.070), (.016, -.030), (.012, -.026)], tuple(TILT @ V(0, 0, 0)), "tarnished", 12, (7, 0, -11), caps=False)
for v, rad in ((0, .0030), (1, .0030)):
    rail(SH, [shade_at(i / 60, v) for i in range(61)], rad, "tarnished", 6)
for v in (.010, .985):                         # the binding, coming off along one side
    SH.sheet(lambda u, w: shade_at(u, v + (w - .5) * .050, .0035 if u < .86 else .0035 + .030 * sin((u - .86) / .14 * math.pi)), 60, 1, "plaid_plain", both=True, colour=(1.1, .95, .8))
for i in range(3):
    a = i / 3 + .1
    rail(SH, [TILT @ V(cos(TAU * a) * .014, -.028, sin(TAU * a) * .014), TILT @ V(cos(TAU * a) * .06, .11, sin(TAU * a) * .06), shade_at(a, 1)], .0022, "tarnished", 5)
r.light(tuple(place(LAMP_AT, (0, LAMP_YAW, 0)) @ (TOP_ + V(0, .10, 0))), "#ffb878", 2.4, 6, bulb=.14)
r.collider((.10, 1.5, .10), tuple(V(*LAMP_AT) + UP * .75))

# -- three tops, and what lets them go ----------------------------------------------------------------------------------------------
def lobes(k, blade, start=0.0):
    """An outline that repeats k times: blade is (how far round its share, radius)."""
    out = []
    for i in range(k):
        for t, q in blade:
            a = math.radians(start) + TAU * (i + t) / k
            out.append((sin(a) * q, cos(a) * q))
    return out


ground = lambda c, seed, by=.10: (lambda q: times(c, 1.5 * (1 + by * n3(q, 6, seed))))     # chip_c is two thirds grey
HARE = [(-.92, .20), (-.78, -.06), (-.46, -.28), (-.16, -.40), (.02, -.78), (.40, -1.16), (.98, -1.30), (.76, -.92), (.42, -.62), (.30, -.46), (.72, -.66), (1.22, -.62), (.92, -.34), (.52, -.16), (.44, .06),
        (.50, .34), (.34, .62), (.06, .74), (.10, .48), (-.12, .44), (-.44, .50), (-.74, .44)]
LEAFLET = [(0, -1.0), (.10, -.72), (.40, -.55), (.62, -.20), (.66, .16), (.50, .52), (.24, .82), (0, 1.12), (-.24, .82), (-.50, .52), (-.66, .16), (-.62, -.20), (-.40, -.55), (-.10, -.72)]
CREST = [(-1.05, .55), (-1.0, .10), (-.72, -.42), (-.25, -.75), (.25, -.74), (.62, -.45), (.70, -.05), (.48, .22), (.20, .14), (.30, -.10), (.22, -.30), (-.05, -.28), (-.22, .02), (-.06, .28), (.36, .38), (1.05, .55)]


def emblem(p, shape, k, y, mat, colour, at=(0, 0), turn=0.0, h=.006):
    c, s = cos(math.radians(turn)), sin(math.radians(turn))
    p.prism([(at[0] + k * (a * c - b * s), at[1] - k * (a * s + b * c)) for a, b in rounded(shape, 1)], h, (0, y, 0), mat, bevel=.0014, colour=colour)


def driver(p, tip, flare, y, mat, colour, sharp=.016):
    """What it stands on: a point, and the cone that carries the rest."""
    p.lathe([(0, 0), (sharp * .55, .0015), (sharp, .008), (sharp * 1.15, .020), (sharp * 1.2, .050)], (0, 0, 0), tip, 18, caps=False)
    p.lathe([(sharp * 1.18, .034), (.036, .036), (.040, .044), (.046, .062), (.080, .082), (.086, .090), (flare * .92, y - .020), (flare, y - .010), (flare, y)], (0, 0, 0), mat, 30, caps=False, colour=colour)
    for i in range(3):
        a = TAU * i / 3
        p.box((.012, .042, .050), (sin(a) * .064, .082, cos(a) * .064), mat, (0, math.degrees(a), 0), bevel=.003, colour=colour)


def hub(p, y, mat, colour, cap, capcolour, rad=.098):
    """The middle, with two notches that the launcher takes hold of."""
    p.lathe([(rad + .022, y - .012), (rad + .022, y + .010), (rad + .014, y + .020), (rad, y + .024), (rad - .004, y + .052), (rad - .012, y + .060), (.074, y + .060), (.072, y + .052), (.0, y + .052)], (0, 0, 0), mat, 36, caps=False, colour=colour)
    p.lathe([(.068, y + .050), (.068, y + .060), (.062, y + .066), (0, y + .068)], (0, 0, 0), cap, 6, caps=False, facets=True, colour=capcolour)
    for s in (-1, 1):
        p.box((.030, .016, .016), (s * (rad + .004), y + .030, 0), "black_plastic", bevel=.003)
        p.box((.012, .020, .034), (0, y + .034, s * (rad + .001)), mat, bevel=.003, colour=colour)
    return y + .068


def top_hare(p):
    red, white, ink = ground("#c23327", 1), ground("#efe6d2", 2, .06), ground("#23242a", 3)
    steel = lambda q: grey(1.0 + .15 * n3(q, 9, 4))
    driver(p, "top_metal", .150, .118, "top_plastic", ink)
    slab(p, rounded(lobes(3, [(0, .168), (.12, .176), (.30, .200), (.46, .205), (.54, .178), (.62, .166), (.85, .164)]), 1), .06, .108, .148, .008, "top_plastic", red)
    # The weight of it: three long shoulders, each with a step cut in its back.
    slab(p, rounded(lobes(3, [(0, .204), (.05, .222), (.16, .236), (.30, .244), (.44, .246), (.50, .242), (.515, .226), (.64, .222), (.80, .220), (.92, .216), (.95, .204)]), 1), .08, .150, .196, .006, "top_metal", colour=steel, groove=.005)
    slab(p, rounded(lobes(3, [(0, .192), (.25, .204), (.50, .210), (.75, .204)], 20), 1), .08, .190, .222, .008, "top_plastic", red)
    slab(p, rounded(lobes(3, [(0, .150), (.15, .176), (.40, .196), (.65, .190), (.85, .160)]), 1), .08, .218, .252, .009, "top_plastic", white, dish=.006)
    # Three pairs of ears, laid back.
    for i in range(3):
        for a, far, tip, y, long in ((0, .303, 40, .236, 1.0), (30, .276, 74, .247, .86)):
            a += 120 * i
            line = swirl([(a, .118, y), (a + tip * .22, .186, y + .008), (a + tip * .50, .240, y + .012), (a + tip * .78, lerp(.240, far, .72), y + .002), (a + tip, far, y - .016)], 4)
            n = len(line)
            horn(p, line, [k * long for k in along_([.020, .034, .044, .048, .045, .034, .010], n)], along_([.022, .023, .023, .021, .018, .014, .007], n), EAR, "top_plastic", white, red, bank=-7, taper=True)
    y = hub(p, .262, "top_plastic", red, "top_plastic", white)
    emblem(p, HARE, .036, y - .003, "top_plastic", ink, (-.003, .004))
    return y + .003


def top_leaf(p):
    green, pale, brown = ground("#3d8a4c", 5, .12), ground("#b9cf6a", 6), ground("#4a3324", 7)
    driver(p, "top_brass", .135, .104, "top_plastic", brown, .030)
    slab(p, rounded(lobes(4, [(0, .150), (.25, .172), (.50, .180), (.75, .172), (.94, .150)]), 1), .06, .096, .126, .007, "top_plastic", pale)
    slab(p, rounded(lobes(8, [(0, .206), (.15, .224), (.5, .231), (.85, .224), (.95, .200)]), 1), .08, .128, .168, .006, "top_brass", colour=lambda q: grey(1.0 + .2 * n3(q, 8, 5)), groove=.005)
    slab(p, rounded(lobes(4, [(0, .150), (.5, .176)]), 2), .08, .164, .204, .008, "top_plastic", brown)
    # Four leaves, each overlapping the next, thin at the edge: light comes through there. And four that have only just opened.
    saw = lambda values, n, by: [k * (1 + by * (1 if j % 2 else -1) * (0 if j in (0, 1, n - 1, n - 2) else 1)) for j, k in enumerate(along_(values, n))]
    for i in range(4):
        a = 90 * i
        line = swirl([(a, .118, .196), (a + 8, .170, .206), (a + 20, .228, .204), (a + 33, .276, .190), (a + 46, .305, .166)], 4)
        horn(p, line, saw([.018, .050, .074, .078, .066, .040, .004], len(line), .035), along_([.016, .018, .018, .016, .013, .009, .004], len(line)), LEAF, "top_plastic",
             lambda q: times(green(q), 1 + .75 * smooth((math.hypot(q.x, q.z) - .20) / .09)), pale, bank=-9, taper=True)
        a += 52
        line = swirl([(a, .108, .228), (a + 8, .150, .237), (a + 20, .198, .236), (a + 32, .238, .224)], 4)
        horn(p, line, saw([.016, .036, .046, .042, .028, .003], len(line), .035), along_([.013, .014, .013, .012, .008, .004], len(line)), LEAF, "top_plastic", pale, green, bank=-8, taper=True)
    y = hub(p, .230, "top_plastic", brown, "top_brass", grey(1.0), .094)
    emblem(p, LEAFLET, .046, y - .003, "top_plastic", green, (0, -.002), 24)
    return y + .003


def top_wave(p):
    sea, foam_, dark = ground("#1f7f98", 8, .10), ground("#e8e2cc", 9, .06), ground("#4b2f6e", 10)
    driver(p, "top_metal", .160, .150, "top_plastic", dark, .012)
    slab(p, rounded(lobes(5, [(0, .150), (.2, .186), (.45, .196), (.6, .190), (.75, .160), (.88, .150)]), 1), .06, .138, .172, .008, "top_plastic", dark)
    slab(p, rounded(lobes(12, [(0, .220), (.2, .237), (.7, .237), (.9, .220)]), 1), .08, .176, .228, .006, "top_metal", colour=lambda q: grey(.92 + .15 * n3(q, 9, 7)), groove=.006)
    slab(p, rounded(lobes(6, [(0, .176), (.5, .196)]), 2), .08, .224, .262, .009, "top_plastic", sea)
    # Six waves, one behind another, each about to break and white along its back; and six smaller ones that go round above them.
    for i in range(6):
        a = 60 * i
        line = swirl([(a - 38, .150, .250), (a - 22, .206, .256), (a - 8, .250, .259), (a + 5, .282, .257), (a + 14, .299, .252), (a + 20.5, .296, .247), (a + 22.5, .283, .243), (a + 19, .273, .241)], 3)
        n = len(line)
        horn(p, line, along_([.030, .044, .050, .045, .035, .023, .014, .005], n), along_([.024, .027, .027, .024, .019, .014, .009, .004], n), WAVE, "top_plastic", sea, foam_, bank=-7, span=(.30, 1))
        a += 30
        line = swirl([(a - 34, .108, .280), (a - 18, .152, .287), (a - 4, .192, .290), (a + 9, .219, .288), (a + 17, .222, .284), (a + 19, .211, .281), (a + 14, .204, .279)], 3)
        n = len(line)
        horn(p, line, along_([.018, .030, .034, .029, .020, .012, .003], n), along_([.011, .014, .014, .012, .010, .007, .003], n), WAVE, "top_plastic", foam_, sea, bank=-4, span=(.35, 1))
    y = hub(p, .298, "top_plastic", dark, "top_plastic", foam_)
    emblem(p, CREST, .034, y - .003, "top_plastic", sea, (0, .008))
    emblem(p, [(x, z) for x, z in ((-1.2, .75), (1.2, .75), (1.0, 1.05), (-1.0, 1.05))], .034, y - .003, "top_plastic", sea, (0, .004))
    return y + .003


launch = r.part("launchers", smooth_angle=45, lm=.7)
GRIP = 1.16
TALL = {"top_a": 1.17, "top_b": 1.26, "top_c": 1.12}
TOPS = []
for (name, build, angle, tint) in (("top_a", top_hare, 113.5, "#b83226"), ("top_b", top_leaf, -7.0, "#4a8a52"), ("top_c", top_wave, 246.5, "#22788f")):
    m = place(polar(4.03, angle, GRIP), (0, angle + 180, 0))
    into = lambda *q: tuple(m @ V(*q))
    yaw = angle + 180
    shell_, dark_ = ground("#3a3d46", 11), ground("#1c1d21", 12)
    # The body: a round case with a gear in it, in two halves that do not quite meet, and the slot that the cord goes through.
    grip_ = ground("#5a5e68", 13)
    launch.lathe([(.086, -.050), (.104, -.047), (.112, -.036), (.113, .002), (.1095, .0045), (.1095, .0085), (.1155, .011), (.1155, .048), (.111, .062), (.100, .070), (.091, .072), (.088, .0685), (.080, .068)], into(0, 0, 0), "top_plastic", 40, colour=grip_)
    launch.lathe([(.082, .062), (.082, .074), (.076, .081), (0, .083)], into(0, 0, 0), "top_plastic", 32, caps=False, colour=ground(tint, 14))
    shape, size_ = {"top_a": (HARE, .043), "top_b": (LEAFLET, .054), "top_c": (CREST, .048)}[name]
    launch.prism([(x * size_, z * size_) for x, z in rounded(shape, 1)], .0075, into(0, .0805, 0), "top_plastic", (0, yaw + 180, 0), bevel=.002, colour=ground("#efe6d2", 15, .05))
    square = lambda x, h, w, k=.36: [into(x, .004 + math.copysign(abs(sin(t)) ** k, sin(t)) * h, math.copysign(abs(cos(t)) ** k, cos(t)) * w) for t in (TAU * (i + .5) / 20 for i in range(20))]
    launch.loft([square(-.210, .034, .027), square(-.206, .039, .032), square(-.176, .039, .032), square(-.168, .033, .026), square(.168, .033, .026), square(.176, .039, .032), square(.206, .039, .032), square(.210, .034, .027)], "top_plastic", soft=False, soft_to=30, colour=grip_)
    for i in range(11):                             # for a thumb and a finger
        t = math.radians(-60 + 12 * i)
        launch.box((.0085, .034, .012), into(sin(t) * .1145, .0295, cos(t) * .1145), "top_plastic", (0, yaw + math.degrees(t), 0), bevel=.003, colour=dark_)
    for s in (-1, 1):                               # the mouths of the slot
        launch.box((.0040, .050, .024), into(s * .2115, .004, 0), "lining", (0, yaw, 0), bevel=0)
        for z in (-.046, .046):                     # and four screws, each in its own post
            launch.lathe([(0, -.040), (.020, -.040), (.023, -.036), (.023, .024), (.020, .028), (.0165, .028), (.0165, .0225), (0, .0225)], into(s * .137, 0, z), "top_plastic", 16, caps=False, colour=grip_)
            launch.lathe([(.0150, .021), (.0145, .0262), (.011, .0282), (0, .0290)], into(s * .137, 0, z), "top_metal", 14, caps=False)
            for q in (0, 90):
                launch.box((.017, .0030, .0036), into(s * .137, .0290, z), "lining", (0, yaw + q + 25 * s, 0), bevel=0)
    # Under it the wheel that the cord turns, and two hooks.
    launch.lathe([(.040, -.098), (.060, -.097), (.066, -.090), (.066, -.079), (.062, -.0765), (.062, -.0715), (.066, -.069), (.066, -.061), (.060, -.055), (.054, -.053), (.054, -.040)], into(0, 0, 0), "top_plastic", 28, caps=True, colour=ground(tint, 16))
    # An arm back to the wall, and a clamp over the lip of it.
    launch.loft([[into(x, y, z) for x, y in ((-w, y0), (w, y0), (w + .006, y0 + .012), (w + .006, y1 - .012), (w, y1), (-w, y1), (-w - .006, y1 - .012), (-w - .006, y0 + .012))]
                 for w, y0, y1, z in ((.075, -.030, .050, -.070), (.055, -.036, .040, -.16), (.042, -.062, .004, -.30), (.042, -.090, -.030, -.42), (.050, -.1262, -.070, -.50), (.056, -.1262, -.070, -.672))], "top_plastic", soft=False, colour=shell_)
    launch.box((.090, .150, .030), into(0, -.175, -.4850), "top_plastic", (0, yaw, 0), bevel=.007, colour=shell_)
    launch.box((.090, .150, .030), into(0, -.175, -.6440), "top_plastic", (0, yaw, 0), bevel=.007, colour=shell_)
    launch.lathe([(.013, -.010), (.013, .060), (.030, .062), (.034, .068), (.034, .090), (.030, .096), (0, .097)], into(0, -.205, -.659), "top_plastic", 16, (-90, yaw, 0), caps=False, colour=ground(tint, 17))
    # The top. It hangs from the hooks by its notches.
    probe = r.part(name, tuple(polar(4.03, angle, 0)), (0, yaw, 0), turned=True, loose=True, smooth_angle=40)
    tall = build(probe) * TALL[name]
    for v in probe.bm.verts:
        v.co.y *= TALL[name]
    probe.at = [round(v, 4) for v in polar(4.03, angle, GRIP - .098 - tall + .0015)]
    TOPS.append((name, tuple(probe.at), tall))
    for s in (-1, 1):
        x = s * .104
        launch.loft([[into(x + dx, y, dz) for dx, dz in ((-.009, -.020), (.009, -.020), (.009, .020), (-.009, .020))] for y, x in ((-.080, s * .050), (-.094, s * .118), (-.110, s * .1245), (-.098 - .046, s * .1245))], "top_plastic", soft=False, colour=dark_)
    # The cord: teeth all along it, and a handle for two fingers.
    c = r.part(name.replace("top_", "cord_"), into(.315, .004, 0), (0, yaw + 90, 0), turned=True, loose=True, smooth_angle=35)
    teeth, long, pitch = [], .74, .0185
    n = int((long - .09) / pitch)
    for k in range(n):
        z = -.075 - k * pitch
        teeth += [(-.0165, z), (-.0105, z - pitch * .18), (-.0105, z - pitch * .52), (-.0165, z - pitch * .70)]
    end = -.075 - n * pitch
    outline = [(.0165, -.045), (-.0165, -.045)] + teeth + [(-.0165, end), (-.008, end - .016), (.008, end - .016), (.0165, end)]
    c._pushed([(-.0045, y, z) for y, z in outline], (.009, 0, 0), (0, 0, 0), "cord_plastic", (0, 0, 0), 0, colour=ground("#f7e3b4", 18, .05))
    c.box((.0155, .0070, long - .075), (0, .0090, -.045 - (long - .06) / 2), "cord_plastic", bevel=.002, colour=ground("#f7e3b4", 18, .05))
    loop = [(0, -.050), (.040, -.046), (.074, -.018), (.080, .014), (.058, .036), (0, .042), (-.058, .036), (-.080, .014), (-.074, -.018), (-.040, -.046), (0, -.050)]
    rail(c, through([(0, y, z) for y, z in loop], 0, 4)[0], .0125, "cord_plastic", 9, colour=ground(tint, 19))
    c.box((.020, .058, .022), (0, 0, -.054), "cord_plastic", bevel=.005, colour=ground(tint, 19))
    # Somebody standing at it answers for the floor there too: nothing solid hangs lower than the hooks.
    r.collider((.42, .16, .22), into(0, .01, 0), (0, yaw, 0))

# -- stickers ----------------------------------------------------------------------------------------------------------------------------
stuck = r.part("stickers", lm=0, loose=True, smooth_angle=70)


def on_rim(a, y, out=0.0):
    o = next((lerp(p0[0], p1[0], (y - p0[1]) / (p1[1] - p0[1])) for p0, p1 in zip(EDGE, EDGE[1:]) if p0[1] <= y <= p1[1]), 0)
    return polar(RIM - o - out, a, y)


long_ = lambda a0, y0: (lambda a, b, l=.004: on_rim(a0 + math.degrees(a / RIM), y0 + b, l))
patch(stuck, long_(10.2, .475), "stuck_on", 1.90, .47, (.004, .004, .996, .246), (24, 6), turn=1.5)
patch(stuck, long_(94, .500), "stuck_on", 1.70, .32, (.004, .270, .996, .450), (20, 5), turn=-2)
wall_ = lambda s0, y0: (lambda a, b, l=.004: on_wall(s0 - a, y0 + b, l))
on_field_ = lambda s0, y0: (lambda a, b, l=.004: on_wall(s0 - a, y0 + b, lerp(-.0205, -.0295, (y0 + b - 1.98) / .95) - stand_in(y0 + b) + .020 + l))
patch(stuck, on_field_(middle_of(5) - .75, 2.44), "stuck_on", .84, .84, (.504, .480, .996, .974), (6, 6), turn=9)
patch(stuck, on_field_(middle_of(2) + .95, 2.45), "stuck_on", 1.45, .27, (.004, .270, .996, .450), (8, 3), turn=-4)
# A hare that somebody has begun to pick off. The corner lifts further if it is asked to.
PEEL, PR, FOLD = (middle_of(4) + 1.42, 1.42), .36, .17
hare_uv = lambda a, b: (.0 + .254 + a / PR * .240, .7305 + b / PR * .240)


def disc_part(p, spot_, a0, a1, mat, uv, n=10, k=12, flip=False):
    rows = []
    for i in range(n + 1):
        a = lerp(a0, a1, i / n)
        half = math.sqrt(max(1e-6, PR * PR - a * a))
        rows.append([(a, half * (2 * j / k - 1)) for j in range(k + 1)])
    tu, tv = r.tiles(mat)
    face = lambda q: q - (NORMAL_ if not flip else -NORMAL_)
    return skin(p, [[spot_(a, b) for a, b in row] for row in rows], mat, lambda i, j: uv(*rows[i][j]), away=face, soft_to=80)


NORMAL_ = (on_wall(*PEEL, .1) - on_wall(*PEEL, 0)).normalized()
disc_part(stuck, lambda a, b: wall_(*PEEL)(a, b, .004), -PR + .002, FOLD, "stuck_on", hare_uv)
hinge_at = on_wall(PEEL[0] - FOLD, PEEL[1], .005)
fy = math.degrees(math.atan2(NORMAL_.x, NORMAL_.z))
corner_ = r.part("sticker_corner", tuple(hinge_at), (0, fy, 0), turned=True, loose=True, smooth_angle=70, hinge=dict(open=46, axis="y", seconds=.35, text="Pick at it", sound="page_0", shuts="page_0"))


def curl(a, b, out=0.0):
    """Off the wall: a is measured along the paper from the fold, and it bends towards you as it goes."""
    s, x, z, n = a - FOLD, 0.0, 0.0, 12
    for i in range(n):
        t = (i + .5) / n * s
        phi = .22 + 11.5 * t + 1.2 * b * t
        x -= cos(phi) * s / n
        z += sin(phi) * s / n
    phi = .22 + 11.5 * s + 1.2 * b * s
    return V(x + sin(phi) * out, b, z + cos(phi) * out)


NORMAL_ = V(0, 0, 1)
rows_ = [[(lerp(FOLD, PR - .002, i / 8), 0) for _ in range(9)] for i in range(9)]
rows_ = [[(a, math.sqrt(PR * PR - a * a) * (2 * j / 8 - 1)) for j, (a, _) in enumerate(row)] for row in rows_]
for mat, out, back in (("stuck_on", .0008, False), ("sticker_back", -.0008, True)):
    skin(corner_, [[curl(a, b, out) for a, b in row] for row in rows_], mat, lambda i, j: hare_uv(*rows_[i][j]), flip=back != (True), soft_to=80)

# -- what gathers in corners ------------------------------------------------------------------------------------------------------------------
fluff = r.part("lint", lm=0, loose=True, touch=dict(sounds=["rustle_0"], volume=.12, size=[.3, .2, .3]))
fluff.at = [round(v, 4) for v in MID + way_out(POCKETS["chair"][0]) * 5.42 + sideways(POCKETS["chair"][0]) * -1.10]


def wad(p, c, rad, seed, wisps=80):
    own = random.Random(seed)
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=4 if wisps > 40 else 3, radius=1)
    skin_ = lambda n: rad * .60 * (.95 + .30 * noise.noise(n * 1.3 + V(seed, 0, 0)) + .20 * abs(noise.noise(n * 2.3 + V(0, seed, 0))) + .10 * abs(noise.noise(n * 6 + V(0, 0, seed))))
    squash = V(1.25, .62, 1.0)
    for v in b.verts:
        n = v.co.normalized()
        q = n * skin_(n)
        v.co = V(q.x * squash.x, max(-rad * .30, q.y * squash.y), q.z * squash.z)
    p._take(b, "lint", Matrix.Translation(c + UP * rad * .30), colour=lambda q: mix("#b4aea2", "#efe9dc", .55 + .9 * n3(q, 14, seed)), soft_to=180)
    for _ in range(wisps):
        n = V(own.gauss(0, 1), abs(own.gauss(0, 1)) * .8 + .1, own.gauss(0, 1)).normalized()
        side = n.orthogonal().normalized()
        side = side * cos(t := own.uniform(0, 6)) + n.cross(side) * sin(t)
        line, high_, far_ = [], own.uniform(.05, .95), own.uniform(.5, 1.7)
        for k in range(8):
            t = k / 7
            d = (n + side * far_ * t).normalized()
            q = d * (skin_(d) * (.97 + high_ * sin(math.pi * t * .8)))
            line.append(c + V(q.x * squash.x, max(.002 - rad * .3, q.y * squash.y) + rad * .30, q.z * squash.z))
        rail(p, line, [.0012, .0012, .0012, .0012, .0011, .0010, .0007, .0003], "lint", 3, caps=False, colour=times(mix("#b8b2a6", "#efe9dc", own.random()), 1.25))


wad(fluff, V(0, 0, 0), .105, 3)
wad(fluff, V(.20, 0, .07), .045, 8, 14)
still = r.part("lint_still", lm=0, loose=True)
wad(still, V(1.56, 0, .20), .055, 5, 18)
for a, q, y, rad, s in ((127, 5.42, DECK, .07, 12), (-10, 5.34, DECK, .055, 21), (232, 5.72, DECK, .08, 30), (58.5, 5.52, 0, .075, 17)):
    wad(still, polar(q, a, y), rad, s, 18)

# On the landing, one as large as they really are, with a top still in it.
small = 1 / 24
po = r.part("porch_arena", (1.36, 0, -.52), (0, 17, 0), porch=True, solid=True, touch=dict(sounds=["plate_0", "tink_0"], volume=.3))
tiny = lambda q: V((q.x - CX) * small, .036 + q.y * small, (q.z - CZ) * small)
fast_uv = lambda q: (q.x * 6, q.z * 6)
turns_ = [i for i in range(len(PTS)) if INS[i].angle(INS[(i + 1) % len(PTS)]) > .01 or INS[i].angle(INS[i - 1]) > .01][::2]          # only where it bends
wall_ = [(.10, -.862), (.06, 0), (0, .17), (-.022, 2.268), (-.004, 2.293), (-.023, 2.318), (-.033, 3.28), (.05, 3.36), (.036, 3.462), (-.044, 3.52), (-.058, 3.828), (-.15, 3.842), (-.20, 3.80), (-.20, -.862)]
skin(po, [[tiny(PTS[i] + INS[i] * o + UP * y) for o, y in wall_] for i in turns_], "frame_plastic", lambda i, j: ((RUN[turns_[i]] if i < len(turns_) else RUN[-1]) * .25, wall_[j][1] * .25), ring=True, colour=grey(1), flip=True)
circles = [0, 1.55, 2.1, 2.6, 3.0, 3.40, 3.60, 3.70, 3.95, 4.45, 99]
skin(po, [[tiny(polar(min(q, to_wall(-7.5 * i, 0, -.05)), -7.5 * i, depth(q))) for q in circles] for i in range(48)], "blue_plastic", lambda i, j: (i * .1, min(5, circles[j]) * .25), ring=True, away=lambda q: q - UP,
     colour=lambda q: grey(1.45 if math.hypot(q.x, q.z) < 1.56 * small else 1.0))
for (line, outs, tall, run), outer in zip(BLOCKS.values(), DECKS):
    some = sorted({*range(0, len(line), 3), len(line) - 1})
    cut_ = [EDGE[k] for k in (0, 5, 8, 11, 13, 14, 15, 17, 20, 22)]
    grid_ = [[tiny(line[i] + outs[i] * o + UP * (y if y <= .73 else DECK + (y - DECK) * tall[i])) for o, y in cut_] for i in some]
    skin(po, grid_, "blue_plastic", lambda i, j: (run[some[i]] * .25, j * .1), flip=True, colour=grey(1.05))
    top_of = [row[-1] for row in grid_] + [tiny(q) for q in outer]
    top_faces = [t if (top_of[t[1]] - top_of[t[0]]).cross(top_of[t[2]] - top_of[t[0]]).y > 0 else t[::-1] for t in tessellate_polygon([[V(q.x, q.z, 0) for q in top_of]])]
    po.mesh([tuple(q) for q in top_of], top_faces, "blue_plastic", closed=False, colour=grey(.95))
lying_ = place((.05, .036 + depth(1.2) * small + .0022, .02), (0, 0, 62))
po.lathe([(0, 0), (.0009, .0008), (.005, .005), (.0095, .0062), (.0095, .008), (.0102, .0084), (.0104, .0095), (.0070, .0104), (.0045, .0116), (.0042, .0140), (0, .0142)], tuple(lying_.translation), "top_plastic", 14, (0, 0, 62), caps=False, colour=times("#c23327", 1.5))
po.prism([(x * small, z * small) for x, z in rounded(lobes(3, [(0, .19), (.14, .23), (.30, .295), (.36, .285), (.40, .22), (.62, .27), (.70, .275), (.74, .19)]), 1)], .0018, tuple(lying_ @ V(0, .0086, 0)), "top_plastic", (0, 0, 62), colour=times("#efe6d2", 1.5))


# -- what was cast in the walls: which three come in the box, and which way they go ----------------------------------------------------
def raised(p, outline, spot_, h=.012, bevel=.005, mat="frame_cast", **kw):
    pts = [V(x, y, 0) for x, y in outline]
    n = len(pts)
    around = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))
    inn = []
    for i in range(n):
        d = (pts[(i + 1) % n] - pts[i - 1]).normalized() * (1 if around > 0 else -1)
        inn.append(V(-d.y, d.x, 0))
    rows = [[spot_(q.x, q.y, -.016) for q in pts], [spot_(q.x, q.y, h - bevel) for q in pts], [spot_(q.x + o.x * bevel, q.y + o.y * bevel, h) for q, o in zip(pts, inn)]]
    faces = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(2) for i in range(n)]
    faces += [[2 * n + k for k in t] for t in tessellate_polygon([[q + o * bevel for q, o in zip(pts, inn)]])]
    b = [tuple(q) for row in rows for q in row]
    f0 = len(p.bm.faces)
    p.mesh(b, faces, mat, closed=False, soft_to=24, colour=kw.get("colour", grey(1.10)), **({"uv_all": kw["uv_all"]} if "uv_all" in kw else {}))
    p.bm.faces.ensure_lookup_table()                  # open at the back, against the wall, so it cannot tell its outside by itself
    new, out = p.bm.faces[f0:], V(*spot_(0, 0, 1)) - V(*spot_(0, 0, 0))
    bmesh.ops.recalc_face_normals(p.bm, faces=new)
    p.bm.normal_update()
    if sum(g.normal.dot(out) * g.calc_area() for g in new) < 0:
        bmesh.ops.reverse_faces(p.bm, faces=new)


def plane_(s0, y0):
    """As wall_, but it takes no notice of the line across the wall, which goes under these."""
    def spot_(a, b, l=0.0):
        y = y0 + b
        return on_wall(s0 - a, y, lerp(-.0205, -.0295, (y - 1.98) / .95) - stand_in(y) + l)
    return spot_


relief = r.part("frame_relief", smooth_angle=28, lm=3)
FIELD = .020                                          # each wall has a raised field, which also hides where the halves of the mould met
def on_field(k, x=0.0):
    spot_ = plane_(middle_of(k) + x, 2.455)
    return lambda a, b, l=0.0: spot_(a, b, l + FIELD)


for k in range(1, 7):
    corner, far_ = [], [(1.83 - .16, .475 - .16, 0), (-1.83 + .16, .475 - .16, 90), (-1.83 + .16, -.475 + .16, 180), (1.83 - .16, -.475 + .16, 270)]
    for x, y, a0 in far_:
        corner += [(x + .16 * cos(math.radians(a0 + 15 * i)), y + .16 * sin(math.radians(a0 + 15 * i))) for i in range(7)]
    run_ = (on_wall(middle_of(k) + .1, 1) - on_wall(middle_of(k) - .1, 1)).normalized()
    raised(relief, corner, plane_(middle_of(k), 2.455), FIELD, .009, colour=sunned, uv_all=lambda q, run_=run_: (q.dot(run_), q.y))
for k, (shape, size) in enumerate(((HARE, .165), (LEAFLET, .22), (CREST, .20))):
    spot_ = on_field(3, -1.12 + 1.12 * k)
    raised(relief, [(x * size, -y * size) for x, y in rounded(shape, 2, .18 if k == 0 else .25)], spot_, .022, .006)
    rail(trim, [spot_(.345 * sin(TAU * i / 40), .345 * cos(TAU * i / 40), .004) for i in range(41)], .012, "frame_plastic", 6, colour=grey(1.10))
    if k == 1:                                        # the ribs of the leaf
        rail(trim, [spot_(0, y, .021) for y in (.17, .06, -.06, -.17, -.225)], [.008, .008, .007, .005, .003], "frame_plastic", 6, colour=grey(1.12))
        for y in (.085, .0, -.085):
            for s in (-1, 1):
                rail(trim, [spot_(s * .004, y, .021), spot_(s * .050, y - .026, .021), spot_(s * (.118 - .25 * abs(y - .01)), y - .070, .021)], [.006, .005, .003], "frame_plastic", 6, colour=grey(1.12))
    if k == 0:                                        # an eye
        relief.lathe([(.017, -.004), (.017, .004), (.012, .008), (0, .009)], tuple(spot_(-.055, -.004, .021)), "frame_plastic", 14, (90, math.degrees(math.atan2((MID - spot_(0, 0)).x, (MID - spot_(0, 0)).z)), 0), caps=False, colour=grey(1.10))
for w in (1, 4):
    spot_ = on_field(w)
    for k in range(2):
        a0 = math.pi * k + .3
        pol = lambda q, a: (q * sin(-a), q * cos(-a))
        line = [pol(.355, a0 + t * 2.05) for t in (i / 13 for i in range(14))] + [pol(.42, a0 + 2.05), pol(.30, a0 + 2.58), pol(.18, a0 + 2.05)] + [pol(.245, a0 + t * 2.05) for t in (1 - i / 13 for i in range(14))]
        raised(relief, rounded(line, 1, .12), spot_, .022)
    for s in (-1, 1):                               # speed, as toys draw it
        for i, long_x in enumerate((.62, .80, .50)):
            y = .19 - .19 * i
            raised(relief, rounded([(s * .62, y - .026), (s * (.62 + long_x), y - .007), (s * (.62 + long_x), y + .007), (s * .62, y + .026)], 1, .10), spot_, .020, .006)
star = [((.36 if i % 2 == 0 else .165) * sin(math.pi * i / 5), (.36 if i % 2 == 0 else .165) * cos(math.pi * i / 5)) for i in range(10)]
raised(relief, rounded(star, 2, .10), on_field(6), .024, .008)
for s in (-1, 1):
    raised(relief, rounded([(s * .85 + x * .55, y * .55) for x, y in star], 2, .10), on_field(6), .021, .006)


# -- light, air, and where people arrive ----------------------------------------------------------------------------------------
KEY = V(1.2, 3.62, 7.2)
r.light(tuple(KEY), "#e9ecff", 4.4, 15, bulb=.7)
f.home_mat(r, (0, .004, .80), 0, "velvet_green", "brass_dull")
r.spot("tops", (CX, BOTTOM, CZ), name="tops", profile=[[round(a, 4), round(b, 4)] for a, b in PROFILE], wide=.30, tops=["top_a", "top_b", "top_c"], cords=["cord_a", "cord_b", "cord_c"])
r.spawn((0, 0, 1.3))
# Either side of the way in the plastic is smooth and has nothing on it: a place each for a picture.
for s in (-1, 1):
    r.spot("art", (s * 1.72, 1.55, -.01), (0, 0, 0), name="door left" if s < 0 else "door right", size=[.6, .8])
r.spot("probe", (0, 1.7, CZ), size=[12.4, 6, 11.9], centre=[0, .3, 0], resolution=256)
r.spot("sound", (0, 5.5, CZ), name="the bedroom", clip="TopArena/loop_arena", volume=.22, reach=26, near=6)
r.air(ambient="#333a4a", bounds=((0, 1.9, CZ), (12.6, 6, 12.0)))
_l = r._line


def _lined():
    """Nobody gets behind the plastic, so what the kit would put there is dropped."""
    old = {p.name: set(p.bm.faces) for p in r.parts if p.name in ("dish", "rim", "frame", "bedroom")}
    _l()
    for p in r.parts:
        if p.name in old:
            bmesh.ops.delete(p.bm, geom=[g for g in p.bm.faces if g not in old[p.name]], context="FACES")


r._line = _lined
r.save()
