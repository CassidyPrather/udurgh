"""The cat tower, for Nimblecat, who asked for a life-size one. Life size is the size that makes you the cat.

Everything here is four and a half times as large as it is: a rope is as thick as two thumbs, the skirting board comes
up to your belt, and the door you came in by is the flap in a door. K is that number. Whatever says big() is a thing from
furniture.py, made as large as it would be at home and then blown up.

The tower goes up by ramps, so nobody has to jump: right side, behind, over the roof of the box, right side again, and
behind again to the dish at the top. Its floors are boxes of r.collider and never switch off with the furniture.

The pictures it is made of come from Art/rooms/CatTower/make_textures.py, and its noises from make_sounds.py beside it."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import furniture as f
import flora
import horizon
import shell as sh
from kit import DOOR_WIDTH, Room, mix, place, rotation, through
from mathutils import Matrix, Vector, noise
from shell import along, shell

r = Room("CatTower", seed=1804, finest=.02, tidy=True)
rng = r.random
K = 4.5
cm = K / 100                        # a centimetre of the house
V = Vector
sin, cos, tau = math.sin, math.cos, math.tau

# -- what it is made of ---------------------------------------------------------------------------------
r.mat("fans", tex="fans", tile=2.7, gloss=.12, relief=False)
r.mat("trim_cream", "#ebe3cf", tex="skim", tile=3.4, gloss=.5, relief=.2)
r.mat("door_cream", "#e4dcc6", tex="skim", tile=3.0, gloss=.5, relief=.3)
r.mat("plank", "#ffffff", tex="plank", tile=3.3, gloss=.42, relief=.45)
r.mat("pile", "#ffffff", tex="pile", tile=.85, gloss=.03, wrap=.6, relief=.5)
r.mat("wool_rug", "#ffffff", tex="pile", tile=.62, gloss=.03, wrap=.5, relief=.8)
r.mat("sisal", "#dcb87c", tex="sisal", tile=.60, gloss=.10, wrap=.2, relief=1)
r.mat("fibre", "#e6c78d", gloss=.1, wrap=.8, twosided=True)
r.mat("fleece", "#ffffff", tex="pile", tile=.42, gloss=.02, wrap=.8, relief=.8)
r.mat("kraft", "#cda06d", tex="kraft", tile=1.5, gloss=.14, relief=.35)
r.mat("flutes", "#d3a878", tex="flutes", tile=.034, gloss=.08, relief=False)
r.mat("sofa_cloth", "#c2714e", tex="cloth", tile=1.5, gloss=.1, wrap=.6, relief=1)
r.mat("knit", "#ffffff", tex="knit", tile=.34, gloss=.04, wrap=.8, relief=.9)
r.mat("page_edge", "#ffffff", tex="pages", tile=.5, gloss=.08, relief=False)
r.mat("buckram", "#ffffff", tex="cloth", tile=.7, gloss=.25, relief=.6)
r.mat("china", "#ffffff", gloss=.82)
r.mat("terracotta", "#c07650", tex="plaster", tile=.9, gloss=.12, relief=.6)
r.mat("felt", "#ffffff", tex="pile", tile=.16, gloss=.02, wrap=.8, relief=.5)
r.mat("tuft", "#ffffff", gloss=.04, wrap=.9, twosided=True)
r.mat("yarn", "#ffffff", tex="sisal", tile=.42, gloss=.05, wrap=.8, relief=.7)
r.mat("drape", "#4b8592", tex="cloth", tile=1.3, gloss=.1, wrap=.6, relief=.9, twosided=True)
r.mat("blind", "#eadfc6", tex="cloth", tile=1.6, gloss=.08, wrap=.8, relief=.5)
r.mat("blind_lit", "#eadfc6", tex="cloth", tile=1.6, gloss=.08, wrap=.8, relief=.5, glow="#e8d3a8", power=.30)
r.mat("feathers", "#ffffff", gloss=.25, wrap=.8, twosided=True)
r.mat("leafy", "#ffffff", gloss=.3, wrap=.8, twosided=True)
r.mat("clay_print", "#ffffff", gloss=.2)
r.mat("tile_gap", "#15120f", gloss=.05)
r.mat("wall_art", tex="wall_art_x", gloss=.35, relief=False)
r.mat("biscuit", "#ffffff", tex="sand", tile=.16, gloss=.15, wrap=.3, relief=.8)
r.mat("plastic", "#ffffff", gloss=.72)
r.mat("ember", "#2a1a14", glow="#ff5a1c", power=1.6)
r.mat("laser", "#ff2a2a", glow="#ff2418", power=2.4)
r.mat("night_shade", "#fff0d6", glow="#ffc987", power=.85)
r.mat("pane", shader="Glass", colour="#d9e8ea", alpha=.07, gloss=.95)
r.mat("tumbler", shader="Glass", colour="#d4e6ea", alpha=.20, gloss=.96)
r.mat("still_water", shader="Glass", colour="#a9cfd8", alpha=.30, gloss=.9)
r.mat("ice", "#d9edf4", gloss=.86, wrap=.5)
r.mat("ash", "#5b5650", tex="sand", tile=.5, gloss=.03, relief=.9)
r.mat("char", "#1b1715", gloss=.12)
r.mat("shaft", shader="Beam", props={"_Color": "#ffe0a6*0.085", "_Length": 7.6})
r.mat("sky_morning", shader="Sky", props={"_Top": "#5e97c6*1.05", "_Middle": "#a5cbdd*1.1", "_Low": "#f1e6cb*1.15", "_BakeBoost": 1.6})

CREAM, TEAL, OCHRE, BRICK, NAVY = "#eadfc8", "#33616a", "#c4943f", "#a8583a", "#1f3f5c"

# -- tools ------------------------------------------------------------------------------------------------
def into(p, m, draw, uv=1.0):
    """Whatever draw() adds to the part, carried off by the matrix m. uv: how many times finer its pictures get."""
    n, k = len(p.bm.verts), len(p.bm.faces)
    out = draw()
    turn = m.to_3x3()
    p.bm.verts.ensure_lookup_table()
    p.bm.faces.ensure_lookup_table()
    for v in p.bm.verts[n:]:
        v.co = m @ v.co
        if v[p.given].length > .5:
            v[p.given] = (turn @ v[p.given]).normalized()
    if uv != 1:
        for g in p.bm.faces[k:]:
            for l in g.loops:
                l[p.uv].uv *= uv
    return out


def big(p, at, yaw, draw, uv=K, k=K):
    """A thing out of furniture.py, as large as a cat finds it."""
    return into(p, place(at, (0, yaw, 0), k), draw, uv)


def rounded(pts, rad, n=5):
    """The corners of an outline, taken off: for each point of it, where it turns about and which way it lies from there."""
    out = []
    for i, b in enumerate(pts):
        a, b, c = V(pts[i - 1]), V(b), V(pts[(i + 1) % len(pts)])
        d0, d1 = (b - a).normalized(), (c - b).normalized()
        n0, n1 = V((d0.y, -d0.x)), V((d1.y, -d1.x))    # outwards, for one that goes round anticlockwise
        half = math.acos(max(-1, min(1, n0.dot(n1)))) / 2
        mid = (n0 + n1).normalized()
        q = b - mid * (rad / math.cos(half))
        a0, a1 = math.atan2(n0.y, n0.x), math.atan2(n1.y, n1.x)
        a1 += tau * round((a0 - a1) / tau)
        for k in range(n + 1):
            t = a0 + (a1 - a0) * k / n
            out.append((q, V((cos(t), sin(t)))))
    return out


def slab(p, pts, top, thick, mat, rad=.17, bulge=.014, soft=.05, colour=None, lumps=.006):
    """A board with carpet pulled round it and stapled underneath: no hard edge anywhere. pts go round anticlockwise as
    (x, z); top is the height of the top of it."""
    line = rounded(pts, rad)
    ring = lambda inset, y: [(q.x + d.x * (rad - inset), y + lumps * noise.noise(V((q.x + d.x, y, q.y + d.y)) * 5), q.y + d.y * (rad - inset)) for q, d in line]
    t = top - thick
    p.loft([ring(.085, t), ring(.02, t + .008), ring(-bulge * .6, t + .035), ring(-bulge, t + thick * .5), ring(-bulge * .4, top - soft * .7), ring(soft * .35, top - soft * .14), ring(soft, top)], mat, colour=colour)


def rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def basis(a, b):
    """Along z from a to b, x level, y up from it."""
    z = (V(b) - V(a)).normalized()
    x = V((0, 1, 0)).cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = V(a)
    return m


def tilt(a, b):
    """The same as the angles that a collider wants."""
    d = V(b) - V(a)
    return -math.degrees(math.atan2(d.y, math.hypot(d.x, d.z))), math.degrees(math.atan2(d.x, d.z))


def blade(points, faces, root, way, long, wide, side):
    n = len(points)
    points += [root - side * wide, root + side * wide, root + way * long]
    faces.append((n, n + 1, n + 2))


def fluff(p, spots, mat, colour=None):
    """Loose hairs: spots are (root, way, length, width)."""
    pts, faces = [], []
    for root, way, long, wide in spots:
        side = way.cross(V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))).normalized()
        blade(pts, faces, V(root), V(way).normalized(), long, wide, side)
    p.mesh(pts, faces, mat, closed=False, colour=colour)


def ball_of_hair(p, at, rad, colour, n=1600, core=.91):
    """A pompom: wool cut short, all of it pointing outwards."""
    root, tip = mix(colour, "#241a12", .22), mix(colour, "#ffffff", .12)
    p.ball(rad * core, at, "tuft", seg=14, rough=.04, colour=root)
    at, b = V(at), bmesh.new()
    for i in range(n):
        y = 1 - 2 * (i + .5) / n
        q = math.sqrt(1 - y * y)
        d = V((q * cos(i * 2.39996), y, q * sin(i * 2.39996)))
        d = (d + V([rng.uniform(-.10, .10) for _ in range(3)])).normalized()
        side = d.cross(V([rng.uniform(-1, 1) for _ in range(3)])).normalized() * rad * .034
        a = at + d * rad * core * .96
        b.faces.new([b.verts.new(a - side), b.verts.new(a + side), b.verts.new(at + (d + side * 2 / rad * rng.uniform(-1, 1)).normalized() * rad * rng.uniform(.95, 1.06))])
    p._take(b, "tuft", Matrix(), colour=lambda co: mix(root, tip, max(0, min(1, ((co - at).length / rad - core) / (1 - core)))), normal=lambda co: (co - at).normalized())


def smoother(p, draw):
    """Runs draw() with every outline that goes into p rounded off: at this size the corners of a sofa show."""
    loft, tube = p.loft, p.tube

    def ease(ring):
        n = len(ring)
        if n < 9:
            return ring
        shut = (V(ring[0]) - V(ring[-1])).length < 1e-4
        q = [V(c) for c in (ring[:-1] if shut else ring)]
        n = len(q)
        out = []
        for i in range(n):
            a, b, c, d = q[i - 1], q[i], q[(i + 1) % n], q[(i + 2) % n]
            out += [b, (b + c) * .5625 - (a + d) * .0625 if (c - b).length < 2.2 * min((b - a).length, (d - c).length) + 1e-6 else (b + c) / 2]
        return out + [out[0]] if shut else out
    p.loft = lambda rings, *a, **k: loft([ease(c) for c in rings], *a, **k)
    p.tube = lambda pts, *a, **k: tube(ease(list(pts)), *a, **k)
    try:
        return draw()
    finally:
        del p.loft, p.tube


def pillow(p, m, wide, tall, fat, mat, colour, n=14, seed=1):
    """A scatter cushion standing in m on its lower edge, leaning wherever m leans: two skins that meet in a corded seam."""
    own = random.Random(seed)
    turn = [own.uniform(0, tau) for _ in range(3)]

    def edge(a, b):
        pinch = 1 - .075 * (1 - abs(a * b)) * max(abs(a), abs(b)) ** 2
        return a * wide / 2 * pinch, tall / 2 + b * tall / 2 * pinch
    line = [math.copysign(1 - (1 - abs(s)) ** 1.5, s) for s in (2 * i / n - 1 for i in range(n + 1))]
    for s in (1, -1):
        def at(u, v):
            a, b = line[round(u * n)] * s, line[round(v * n)]
            x, y = edge(a, b)
            full = max(0, (1 - a ** 4) * (1 - b ** 4)) ** .6
            pucker = .030 * fat * sin(9 * math.atan2(b, a) + turn[0]) * max(abs(a), abs(b)) ** 2 * full
            return m @ V((x, y, s * (fat / 2 * full * (1 - .12 * cos(a * 2 + turn[1])) + pucker)))
        p.sheet(lambda u, v: at(1 - u, v), n, n, mat, colour=colour)
    seam = [edge(line[i], -1) for i in range(n)] + [edge(1, line[i]) for i in range(n)] + [edge(-line[i], 1) for i in range(n)] + [edge(-1, -line[i]) for i in range(n)]
    p.tube([m @ V((x, y, 0)) for x, y in [*seam, seam[0]]], .020, mat, 6, colour=mix(colour, "#ffffff", .18), _smooth=True)


def dust(p, at, rad, seed):
    """A dust bunny: fluff that has met other fluff."""
    own = random.Random(seed)
    for k in range(3):
        a, s = tau * k / 3 + own.uniform(0, 1), rad * own.uniform(.42, .60)
        ball_of_hair(p, (at[0] + cos(a) * rad * .42, at[1] + s * .92, at[2] + sin(a) * rad * .36), s, mix("#8f8a81", "#a89d8f", own.random()), 260, .84)


def skin(p, rings, mat, **kw):
    """Rings of points, open at both ends, and round to the light."""
    b = bmesh.new()
    rows = [[b.verts.new(q) for q in ring] for ring in rings]
    n = len(rings[0])
    for lo, hi in zip(rows, rows[1:]):
        for i in range(n):
            b.faces.new([lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]])
    kw.setdefault("soft_to", 60)
    p._take(b, mat, Matrix(), **kw)


def holed(p, w, h, at, rad, thick, out, inside, n=40, colour=None, colour2=None):
    """A board, w by h, from its lower left corner, facing -z, with a round hole through it. Outside and in differ."""
    cx, cy = at
    turns = sorted({tau * i / n for i in range(n)} | {math.atan2(y - cy, x - cx) % tau for x in (0, w) for y in (0, h)})
    edge = []
    for a in turns:
        dx, dy = cos(a), sin(a)
        reach = min([(w - cx) / dx if dx > 1e-9 else 1e9, -cx / dx if dx < -1e-9 else 1e9, (h - cy) / dy if dy > 1e-9 else 1e9, -cy / dy if dy < -1e-9 else 1e9])
        edge.append((cx + dx * reach, cy + dy * reach))
    hole = [(cx + cos(a) * rad, cy + sin(a) * rad) for a in turns]
    m = len(turns)
    pts = [(x, y, 0) for x, y in edge + hole]
    p.mesh(pts, [(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)], out, closed=False, colour=colour)
    pts = [(x, y, thick) for x, y in edge + hole]
    p.mesh(pts, [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)], inside, closed=False, colour=colour2)
    pts = [(x, y, z) for z in (0, thick) for x, y in hole]
    p.mesh(pts, [(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)], out, closed=False, colour=colour)


def sun_way():
    """Which way the sunlight goes."""
    e, a = math.radians(43), math.radians(-141)
    return V((sin(a) * cos(e), -sin(e), cos(a) * cos(e)))


# -- the corner of a living room ----------------------------------------------------------------------------
P = [(-5.9, 0), (-2.15, 0), (1.95, 0), (6.1, 0), (7.1, 7.4), (3.3, 13.4), (-5.4, 12.4)]
LEFTOF, DOORS, RIGHTOF, RIGHT, WINDOW, BACK, LEFT = range(7)
wall = lambda i: (P[i], P[(i + 1) % 7])
h = lambda x, z: 9.55 + .05 * x + .045 * z


def on(i, s, y=0.0, out=0.0):
    x, z, yaw = along(*wall(i), s, out)
    return (x, y, z), yaw


long_ = lambda i: math.dist(*wall(i))
W0, W1, SILL, HEAD = .95, 6.0, 1.95, 7.95
shell(r, P, h, "fans", "plank", "ivory", holes={WINDOW: [(W0, W1, SILL, HEAD)]}, mats={DOORS: "door_cream"}, floor=False, eaves=.25)

# Boards as wide as you are, nailed down once and never since. Cut to the walls.
fl = r.part("floor", lm=1.3)
FLOOR_YAW = 4.0
fm = place((0, 0, 0), (0, FLOOR_YAW, 0))


def clipped(shape):
    """What of an outline is inside the walls, or just under them."""
    for (x0, z0), (x1, z1) in (wall(i) for i in range(7)):
        n = V((z1 - z0, x0 - x1)).normalized()
        c = n.dot(V((x0, z0))) + .10
        kept = []
        for q, w in zip(shape, [*shape[1:], *shape[:1]]):
            a, b = c - n.dot(V(q)), c - n.dot(V(w))
            if a >= 0:
                kept.append(q)
            if (a < 0) != (b < 0):
                g = a / (a - b)
                kept.append((q[0] + (w[0] - q[0]) * g, q[1] + (w[1] - q[1]) * g))
        shape = kept
        if len(shape) < 3:
            return []
    return shape


BOARD, row = 12.5 * cm, 0
x = -7.4
while x < 8.6:
    z = -2.2 - rng.uniform(0, 3)
    while z < 14.8:
        z1 = z + rng.uniform(4.5, 8.5)
        q = [fm @ V((a, 0, b)) for a, b in ((x + .005, z + .005), (x + BOARD - .005, z + .005), (x + BOARD - .005, z1 - .005), (x + .005, z1 - .005))]
        shape = clipped([(c.x, c.z) for c in q])
        if len(shape) > 2 and abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, shape[1:] + shape[:1]))) > .02:
            c = mix(mix("#b98352", "#8d5f3b", rng.random()), "#ffffff", rng.uniform(0, .06))
            ox, oz = rng.uniform(0, 9), rng.uniform(0, 9)
            fl.prism(shape, .10, (0, -.10, 0), "plank", bevel=.006, colour=c, uv_all=lambda co, ox=ox, oz=oz: (co.z + ox, co.x + oz + co.y))
        z = z1
    x += BOARD
fl.prism([(a * 1.03, b * 1.02 - .1) for a, b in P], .06, (0, -.162, 0), "tile_gap")
r.collider((15, .4, 14.6), (.6, -.2, 6.95))
r.doorframe("walnut", "brass")

# Skirting, up to the belt, and a rail to hang pictures from. Then the moulding at the top.
DL, DR, DT = -2.10, 1.90, 8.72        # the great door: its edges and its top
trim = r.part("trim", lm=.6)
SKIRT = [(-.02, -.02), (.085, -.02), (.085, .47), (.066, .485), (.066, .505), (.080, .525), (.074, .565), (.040, .620), (.026, .660), (-.02, .660)]
ring_ = [(DR + .385, 0), P[3], P[4], P[5], P[6], P[0], (DL - .385, 0)]
trim.sweep(SKIRT, [(a, 0, b) for a, b in ring_], "trim_cream")
RAIL = [(-.02, 0), (.05, .01), (.085, .05), (.085, .09), (.055, .12), (.075, .15), (.055, .185), (-.02, .19)]
rail_y = lambda x, z: h(x, z) - 1.55
near_window = [(*along(*wall(WINDOW), s)[:2],) for s in (W0 - .30, W1 + .30)]
trim.sweep(RAIL, [(a, rail_y(a, b), b) for a, b in (ring_[0], P[3], P[4], near_window[0])], "trim_cream")
trim.sweep(RAIL, [(a, rail_y(a, b), b) for a, b in (near_window[1], P[5], P[6], P[0], ring_[-1])], "trim_cream")
CORNICE = [(a * 3.6, b * 3.6) for a, b in sh.CORNICE]
pts = []
for i in range(7):
    k = max(1, round(long_(i) / 2))
    pts += [on(i, long_(i) * j / k)[0] for j in range(k)]
trim.sweep(CORNICE, [(a, h(a, b), b) for a, _, b in pts], "trim_cream", closed=True)

# -- the door that ours is the flap of ------------------------------------------------------------------------
gd = r.part("great_door", lm=.7)
face = .02                          # where the wall is; the panels lie there, and the bolt needs them to
arch = [(-.02, 0), (.42, 0), (.42, .075), (.39, .115), (.345, .115), (.315, .085), (.13, .070), (.10, .095), (.055, .095), (.03, .06), (-.02, .05)]
gd.sweep([(a - .02, b) for a, b in arch], [(DR, -.02, face - .005), (DR, DT, face - .005), (DL, DT, face - .005), (DL, -.02, face - .005)], "trim_cream", up=(0, 0, 1))


def bar(x0, x1, y0, y1, deep=.062):
    gd.box((x1 - x0, y1 - y0, deep), ((x0 + x1) / 2, (y0 + y1) / 2, face + deep / 2 - .004), "door_cream", bevel=.012, segments=2)


JAMB = DOOR_WIDTH / 2 + .19           # past the posts of our own
S = .50                             # a stile
bar(DL + .035, DL + S, .05, DT - .035)
bar(DR - S, DR - .035, .05, DT - .035)
bar(DL + S - .004, -JAMB, .05, .98, .058)
bar(JAMB, DR - S + .004, .05, .98, .058)
bar(DL + S - .004, DR - S + .004, 3.52, 4.42, .058)
bar(DL + S - .004, DR - S + .004, DT - .56, DT - .035, .058)
MID = (DL + DR) / 2
bar(MID - .23, MID + .23, 4.41, DT - .55, .054)
for x0, x1, y0, y1 in ((DL + S, MID - .23, 4.42, DT - .56), (MID + .23, DR - S, 4.42, DT - .56)):
    loop = [(x1, y0, face - .004), (x1, y1, face - .004), (x0, y1, face - .004), (x0, y0, face - .004)]
    gd.sweep([(-.01, 0), (.075, 0), (.070, .016), (.05, .022), (.03, .050), (-.01, .056)][::1], loop, "door_cream", up=(0, 0, 1), closed=True)
    gd.box((x1 - x0 - .50, y1 - y0 - .50, .034), ((x0 + x1) / 2, (y0 + y1) / 2, face + .012), "door_cream", bevel=.016)
for a, b, c, d in ((DL - .012, DL + .035, 0, DT), (DR - .035, DR + .012, 0, DT), (DL, DR, DT - .035, DT + .012)):   # the dark all round it
    gd.box((b - a, d - c, .010), ((a + b) / 2, (c + d) / 2, face + .003), "tile_gap", bevel=0)
# A knob, its rose, and a keyhole you could put an arm through.
kx, ky = DR - .27, 4.62
gd.lathe([(.150, 0), (.156, .010), (.145, .028), (.10, .036), (.062, .048), (.052, .10), (.058, .135), (.118, .165), (.152, .215), (.146, .262), (.105, .300), (.05, .314), (0, .316)], (kx, ky, face + .056), "brass", 30, (90, 0, 0), caps=False)
gd.lathe([(.098, 0), (.102, .008), (.09, .020), (0, .021)], (kx, ky - .62, face + .056), "brass", 24, (90, 0, 0), caps=False, scale=(1, 1, 1.5))
gd.lathe([(.030, 0), (.028, .003), (0, .003)], (kx, ky - .585, face + .0800), "tile_gap", 16, (90, 0, 0), caps=False)
gd.plate([(-.010, .02), (-.028, -.085), (.028, -.085), (.010, .02)], .0045, (kx, ky - .60, face + .0800), "tile_gap")
for y in (1.55, 7.55):
    gd.lathe([(.030, 0), (.048, .01), (.048, .47), (.030, .48)], (DL - .005, y, face + .078), "brass_dull", 14)
    for k in range(1, 5):
        gd.lathe([(.0485, 0), (.0505, .004), (.0485, .008)], (DL - .005, y + .094 * k, face + .078), "tile_gap", 14, caps=False)

# -- the window ----------------------------------------------------------------------------------------------------
DEEP = .92                          # how thick the house is
win = r.part("window_frames", lm=.7)
(ax, _, az), wyaw = on(WINDOW, W0, 0, -DEEP)
WIDE = W1 - W0
wm = place((ax, 0, az), (0, wyaw, 0))         # x along the wall, z into the room, from the near corner of the frame
big(win, (ax, 0, az), wyaw, lambda: sh.window(win, (0, 0), (WIDE / K, 0), (0, WIDE / K, SILL / K, HEAD / K), "trim_cream", bars=(2, 3), glass=None, sill=None, metal="brass_dull"), uv=1.4)
gl = r.part("window_glass", loose=True)
gl.card(WIDE - .5, HEAD - SILL - .5, wm @ V((WIDE / 2, (SILL + HEAD) / 2, -.36)), "pane", (0, wyaw, 0), both=True)
# The sill comes out into the room and round the ends, as deep as a bed.
OUT = .56
into(win, wm, lambda: win.prism([(-.02, .10), (WIDE + .02, .10), (WIDE + .02, DEEP - .001), (WIDE + .12, DEEP - .001), (WIDE + .12, DEEP + OUT), (-.48, DEEP + OUT), (-.48, DEEP - .001), (-.02, DEEP - .001)], .177, (0, SILL - .17, 0), "trim_cream", bevel=.035))
into(win, wm, lambda: win.sweep([(0, 0), (.13, 0), (.12, -.05), (.07, -.09), (.05, -.16), (0, -.20)][::-1], [(-.40, SILL - .165, DEEP - .010), (WIDE + .06, SILL - .165, DEEP - .010)][::-1], "trim_cream"))
for s, side in ((0, 1), (WIDE, -1)):
    into(win, wm, lambda: win.box((.10, HEAD - SILL + .1, DEEP - .06), (s - side * .048, (SILL + HEAD) / 2, DEEP / 2 + .035), "trim_cream", bevel=0))
    for lo, hi in ((SILL + .30, SILL + 2.2), (SILL + 2.5, HEAD - .35)):    # panelled
        loop = [(s + side * .001, lo, .26), (s + side * .001, hi, .26), (s + side * .001, hi, DEEP - .16), (s + side * .001, lo, DEEP - .16)]
        into(win, wm, lambda: win.sweep([(0, 0), (.05, 0), (.045, .016), (.02, .026), (0, .020)], loop if side < 0 else loop[::-1], "trim_cream", up=(side, 0, 0), closed=True))
into(win, wm, lambda: win.box((WIDE + .3, .10, DEEP - .06), (WIDE / 2, HEAD + .048, DEEP / 2 + .035), "trim_cream", bevel=0))
# An architrave up both sides and over the top.
into(win, wm, lambda: win.sweep([(-a, b) for a, b in arch][::-1], [(.02, SILL - .001, DEEP - .022), (.02, HEAD - .02, DEEP - .022), (WIDE - .02, HEAD - .02, DEEP - .022), (WIDE - .02, SILL - .001, DEEP - .022)], "trim_cream", up=(0, 0, 1)))
wc = lambda size, at, rot=0: r.collider(size, tuple(wm @ V(at)), (0, wyaw + rot, 0))
wc((WIDE + .70, .20, DEEP + OUT + .1), (WIDE / 2 - .13, SILL - .093, (DEEP + OUT) / 2 - .05))
wc((WIDE + .4, HEAD - SILL + .4, .2), (WIDE / 2, (SILL + HEAD) / 2, -.12))
wc((.2, HEAD - SILL + .4, DEEP), (-.10, (SILL + HEAD) / 2, DEEP / 2))
wc((.2, HEAD - SILL + .4, DEEP), (WIDE + .10, (SILL + HEAD) / 2, DEEP / 2))

# A blind, three parts up, with an acorn on its cord. The acorn is what matters.
bl = r.part("blind", loose=True, lm=0)
into(bl, wm, lambda: bl.lathe([(.10, 0), (.125, .01), (.125, WIDE - .33), (.10, WIDE - .32)], (WIDE - .16, HEAD - .20, .34), "blind_lit", 18, (0, 0, 90)))
BH = 1.28
into(bl, wm, lambda: bl.box((WIDE - .36, BH, .016), (WIDE / 2, HEAD - .20 - BH / 2, .462), "blind_lit", (0, 0, .35), bevel=0))
into(bl, wm, lambda: bl.box((WIDE - .34, .12, .045), (WIDE / 2, HEAD - .20 - BH - .02, .462), "trim_cream", (0, 0, .35), bevel=.016))
AC = wm @ V((WIDE / 2, HEAD - .20 - BH - .078, .462))
ac = r.part("acorn", tuple(AC), swing=dict(sounds=["wood_0", "wood_1"], volume=.35, stiffness=9, damping=.6, push=14, limit=26, radius=.28, at_local=[0, -2.62, 0]), loose=True, thin=True)
ac.tube([(0, .02, 0), (0, -2.42, 0)], .011, "yarn", 6, colour="#e9e0cc")
ac.lathe([(0, .004), (.022, 0), (.070, -.02), (.098, -.075), (.104, -.115), (.090, -.120), (.086, -.115)][::-1], (0, -2.40, 0), "walnut", 18, caps=False)
ac.lathe([(0, -.365), (.014, -.350), (.026, -.335), (.062, -.285), (.086, -.215), (.092, -.150), (.088, -.108)], (0, -2.40, 0), "plank", 18, caps=False, colour="#c98f4e")

# One long curtain, pushed to the far end. It has been climbed.
rod = r.part("curtain_rod", lm=.4)
RY = 8.32
a_, b_ = V(on(WINDOW, .55, RY, .52)[0]), V(on(WINDOW, long_(WINDOW) - .16, RY, .52)[0])
rod.tube([a_, b_], .062, "brass_dull", 16)
d_ = (b_ - a_).normalized()
rod.ball(.135, a_ - d_ * .10, "brass_dull", seg=18)
rod.lathe([(.062, -.02), (.085, 0), (.085, .03), (.062, .05)], a_, "brass_dull", 18, (0, math.degrees(math.atan2(d_.x, d_.z)), 0) if False else (90, math.degrees(math.atan2(d_.x, d_.z)), 0))
for s in (.80, long_(WINDOW) - .32):
    q, yy = on(WINDOW, s, RY, 0)
    rod.tube([V(q), V(on(WINDOW, s, RY, .52)[0])], .035, "brass_dull", 10)
    rod.lathe([(.12, 0), (.125, .012), (.09, .03), (.035, .036)], q, "brass_dull", 20, (90, yy, 0))
CS0, CS1 = 6.32, 6.99
cq, cyaw = on(WINDOW, (CS0 + CS1) / 2, RY, .52)
curtain_ash = f.ash(r, (cq[0], .001, cq[2]), .62, 5)
cu = r.part("curtain", cq, (0, cyaw, 0), turned=True, loose=True, thin=True, lm=0, smooth_angle=70, swing=dict(sounds=["cloth_0", "cloth_1"], volume=.35, stiffness=26, damping=2.2, push=2.2, limit=2.4, size=[1.0, 2.6, .8], at_local=[0, -6.6, 0]),
            burn=dict(takes=16, burnt=curtain_ash, flame=1.6, damp=60))
CW, CH = CS1 - CS0, RY - .06


def fold(u, v):
    """v from the rod down. Seven folds, gathered hard at the top, and pooled a little on the floor."""
    a = u * 7 * tau
    deep = .115 + .035 * v + .02 * sin(u * 9 + v * 3)
    x_ = (u - .5) * CW * (1 + .16 * v) + .022 * sin(a * 2 + v * 5)
    y_ = -.075 - (CH - .075) * v
    z_ = cos(a) * deep + .05 * sin(v * 4 + u * 3) * v
    if v > .985:
        z_ += .05
    return x_, y_, z_


cu.sheet(lambda u, v: fold(1 - u, v), 56, 14, "drape", uv_scale=(2.6, CH / 1.3))
for k in range(8):
    x_ = (k / 7 - .5) * CW
    cu.lathe([(.083 + .013 * cos(t), .013 * sin(t)) for t in (tau * j / 6 for j in range(7))], (x_, -.018, 0), "brass_dull", 20, (0, 0, 90), caps=False)
pulls = []                          # threads that claws have had out
for k in range(26):
    u, v = rng.uniform(.03, .97), rng.uniform(.62, .90)
    q = V(fold(u, v))
    pulls.append((q + V((0, 0, .004)), V((rng.uniform(-.5, .5), -1, rng.uniform(.4, 1))), rng.uniform(.05, .16), .0035))
fluff(cu, pulls, "drape")

# -- the tower ---------------------------------------------------------------------------------------------------------
TX, TZ, TYAW = .62, 9.62, -5.0
tm = place((TX, 0, TZ), (0, TYAW, 0))


def tc(size, at, rot=(0, 0, 0)):
    """Something solid, where the tower would say it is."""
    r.collider(size, tuple(tm @ V(at)), (rot[0], rot[1] + TYAW, rot[2]))


def tpart(name, **kw):
    return r.part(name, (TX, 0, TZ), (0, TYAW, 0), **kw)


tw = tpart("tower", lm=1.4, smooth_angle=60)
BASE, T1, T2, T3, T4, T5 = .17, 1.20, 2.37, 3.52, 4.55, 5.44     # the height of each floor
THICK = .14


def deck(x0, x1, z0, z1, top, colour=CREAM, thick=THICK, solid=True):
    slab(tw, rect(x0, x1, z0, z1), top, thick, "pile", colour=colour)
    if solid:
        tc((x1 - x0, thick, z1 - z0), ((x0 + x1) / 2, top - thick / 2, (z0 + z1) / 2))


deck(-2.38, 2.42, -1.78, 1.80, BASE, TEAL, .165)
deck(.86, 2.28, .50, 1.66, T1)
deck(-1.66, .82, -1.60, .62, T2)
deck(-2.44, -1.675, -1.60, -.36, T2)          # a corner that sticks out as far as the sofa
deck(-2.10, -.74, .635, 1.72, T2)
deck(.86, 2.24, -1.66, -.48, T3)
deck(.82, 2.26, 1.02, 2.04, T4)


def ramp(a, b, wide=.80, colour=CREAM):
    """A carpeted board from a to b, which are on top of it, with a strip of sisal up the middle and rungs to hold on by."""
    m = basis(a, b)
    n = (V(b) - V(a)).length
    into(tw, m, lambda: slab(tw, rect(-wide / 2, wide / 2, -.03, n + .03), 0, .105, "pile", rad=.10, colour=colour, soft=.035))
    into(tw, m, lambda: tw.box((wide - .22, .018, n - .16), (0, .002, n / 2), "sisal", bevel=.006))
    k = max(3, round(n / .34))
    for i in range(k):
        z = n * (i + .5) / k
        into(tw, m, lambda z=z: tw.tube([(-wide / 2 + .125, .018, z), (wide / 2 - .125, .018, z)], .020, "sisal", 8, ends="round"))
    pitch, yaw = tilt(a, b)
    mid = m @ V((0, -.052, n / 2))
    tc((wide, .105, n + .10), tuple(mid), (pitch, yaw, 0))


ramp((1.44, BASE + .015, -1.70), (1.44, T1, .52), .78)
ramp((.88, T1, 1.17), (-.76, T2, 1.17), .82)
ramp((-.80, T2 + .01, -1.17), (.88, T3, -1.17), .76)
ramp((1.55, T3, -.50), (1.55, T4, 1.04), .78)
ramp((.84, T4, 1.52), (-.72, T5 - .005, 1.52), .80)

# Posts, wound from the bottom up. Where a claw can reach they have suffered.
posts = tpart("tower_posts", lm=.8, touch=dict(sounds=["CatTower/scratch_0", "CatTower/scratch_1"], volume=.5, cooldown=.5, burst="dust", burstcolour="#e6c78d", count=3, size=[4.3, 2.0, .9], at_local=[0, 1.3, -1.1]))
PR = .195
worn = []


def post(x, z, y0, y1, hurt=(), rad=PR):
    """hurt: (height, which way in degrees, how far up and down)."""
    def shade(co):
        c = V((1, 1, 1))
        for y, a, reach in hurt:
            d = V((sin(math.radians(a)), cos(math.radians(a))))
            side = V((co.x - x, co.z - z)).normalized().dot(d)
            k = max(0, 1 - abs(co.y - y) / reach) * max(0, side - .1)
            c = c.lerp(V((1.0, .93, .80)) * 1.12, min(1, k * 1.6))
        return tuple(min(1, v * (.90 + .06 * noise.noise(co * 1.3))) for v in c)
    n = max(2, round((y1 - y0) / .30))
    posts.lathe([(rad * (1 + .010 * noise.noise(V((x * 3, i * .7, z)))), (y1 - y0) * i / n) for i in range(n + 1)], (x, y0, z), "sisal", 22, caps=False, colour=shade)
    tc((rad * 1.8, y1 - y0, rad * 1.8), (x, (y0 + y1) / 2, z), (0, 20, 0))
    # The last turn at each end, and the tail of it, tucked in with a staple.
    for y, s in ((y0 + .016, 1), (y1 - .016, -1)):
        coil = [(x + sin(t) * (rad + .013), y + s * .030 * t / tau, z + cos(t) * (rad + .013)) for t in (tau * k / 22 for k in range(25))]
        posts.tube(coil, .0185, "sisal", 6, _smooth=True)
    for y, a, reach in hurt:
        for _ in range(int(150 * reach)):
            t = math.radians(a) + rng.gauss(0, .42)
            yy = y + rng.uniform(-1, 1) * reach * rng.uniform(.3, 1)
            if not y0 + .05 < yy < y1 - .05:
                continue
            d = V((sin(t), 0, cos(t)))
            worn.append((V((x, yy, z)) + d * (rad - .004), (d + V((rng.uniform(-.8, .8), rng.uniform(-1.5, .7), rng.uniform(-.8, .8)))).normalized(), rng.uniform(.035, .12), rng.uniform(.0018, .0036)))
        for _ in range(int(7 * reach)):      # and whole turns pulled out of line
            t, yy = math.radians(a) + rng.uniform(-.35, .35), y + rng.uniform(-.8, .8) * reach
            if not y0 + .15 < yy < y1 - .15:
                continue
            out = rng.uniform(.03, .075)
            line = [(x + sin(t + e) * (rad + g), yy + dy, z + cos(t + e) * (rad + g)) for e, g, dy in ((-.45, -.012, 0), (-.25, out * .5, -.012), (0, out, -.05 - out * .4), (.25, out * .5, -.012), (.45, -.012, .004))]
            posts.curve(line, .0145, "sisal", 6, steps=3)


UNDER = lambda top: top - THICK + .02
post(2.02, 1.40, BASE - .02, UNDER(T4), [(1.9, 180, .5)])
post(1.06, 1.46, BASE - .02, UNDER(T1))
post(2.04, -1.40, BASE - .02, UNDER(T3), [(1.15, 200, .75), (2.5, 180, .3)])
post(-1.78, 1.40, BASE - .02, T5 - .13, [(3.3, 160, .5)])
post(-2.16, -.62, BASE - .02, 3.86, [(1.25, 185, .85), (3.05, 160, .45)])
fluff(posts, worn, "fibre")
tw.lathe([(.05, 0), (.215, .004), (.236, .04), (.226, .085), (.17, .115), (.08, .128), (0, .130)], (-2.16, 3.85, -.62), "pile", 24, colour=TEAL)

# The box with a round door in it. High enough to stand up in, because the hole has to be.
BX0, BX1, BZ0, BZ1, BY = -1.52, .66, -1.44, .48, 2.245
BW, BD, BH_ = BX1 - BX0, BZ1 - BZ0, BY - BASE + .02
HX, HY, HR = BW / 2 - .04, .985, .80
con = tpart("condo", lm=1.0, smooth_angle=60)
con_ = lambda fn: into(con, place((BX0, BASE - .012, BZ0)), fn)
LIN = "#d9c7a4"
con_(lambda: holed(con, BW, BH_, (HX, HY), HR, .09, "pile", "fleece", 48, colour=TEAL, colour2=LIN))
into(con, place((BX1, BASE - .012, BZ0 + .004), (0, -90, 0)), lambda: holed(con, BD - .008, BH_, (1.02, 1.28), .34, .09, "pile", "fleece", 28, colour=TEAL, colour2=LIN))
for x, s in ((BX0, 1),):
    con.box((.05, BH_, BD - .008), (x + .025, BASE - .012 + BH_ / 2, (BZ0 + BZ1) / 2), "pile", bevel=0, colour=TEAL)
    con.box((.05, BH_ - .004, BD - .012), (x + .073, BASE - .012 + BH_ / 2, (BZ0 + BZ1) / 2), "fleece", bevel=0, colour=LIN)
con.box((BW, BH_, .05), ((BX0 + BX1) / 2, BASE - .012 + BH_ / 2, BZ1 - .025), "pile", bevel=0, colour=TEAL)
con.box((BW - .02, BH_ - .004, .05), ((BX0 + BX1) / 2, BASE - .012 + BH_ / 2, BZ1 - .073), "fleece", bevel=0, colour=LIN)
for x in (BX0, BX1):                  # the seams, piped
    for z in (BZ0, BZ1):
        con.tube([(x, BASE - .01, z), (x, BY, z)], .036, "pile", 10, colour=mix(TEAL, "#ffffff", .10))
# A fat roll of plush round the holes, for the sake of whoever is leaning on it.
for c, rad, fat, ax_ in (((BX0 + HX, BASE - .012 + HY, BZ0 - .012), HR + .02, .088, 0), ((BX1 + .012, BASE - .012 + 1.28, BZ0 + 1.024), .355, .055, 1)):
    ring = []
    for i in range(45):
        t = tau * i / 44
        g = rad + .008 * noise.noise(V((sin(t) * 2, cos(t) * 2, rad)))
        ring.append((c[0] + cos(t) * g, c[1] + sin(t) * g, c[2]) if not ax_ else (c[0], c[1] + sin(t) * g, c[2] + cos(t) * g))
    ring[-1] = ring[0]
    con.tube(ring, fat, "fleece", 14, _smooth=True, colour=CREAM)
wt = .09
for x0, x1, z0, z1 in ((BX0, BX0 + wt, BZ0, BZ1), (BX1 - wt, BX1, BZ0, BZ1), (BX0, BX1, BZ1 - wt, BZ1), (BX0, BX0 + HX - .62, BZ0, BZ0 + wt), (BX0 + HX + .62, BX1, BZ0, BZ0 + wt)):
    tc((x1 - x0, BH_, z1 - z0), ((x0 + x1) / 2, BASE + BH_ / 2, (z0 + z1) / 2))
r.light(tuple(tm @ V((-.45, 1.75, -.30))), "#ffd6a0", .30, 2.8, bulb=.25)


def pad(p, m, wx, wz, thick, mat, colour, dent=.4, n=12, tufts=()):
    """A cushion that knows who sleeps on it. m puts its middle, underneath, where it goes."""
    def top(u, v):
        a, b = u * 2 - 1, v * 2 - 1
        q = lambda s: math.copysign(1 - (1 - abs(s)) ** 1.7, s)
        a, b = q(a), q(b)
        far = (abs(a) ** 5 + abs(b) ** 5) ** .2
        rim = max(0, 1 - far ** 6) ** .5
        k = 1 - (1 - 1 / max(1, math.hypot(a, b) / max(1e-6, max(abs(a), abs(b))))) * .52
        y = thick * (.45 + .55 * rim) - thick * dent * math.exp(-(a * a + b * b) * 2.6) + .010 * noise.noise(V((a * 2.4, b * 2.4, wx)))
        return m @ V((a * wx / 2 * k, y, b * wz / 2 * k))
    def side(u, v):
        i = u * 4
        s = int(min(3, i))
        f_ = i - s
        a, b = ((f_ * 2 - 1, -1), (1, f_ * 2 - 1), (1 - f_ * 2, 1), (-1, 1 - f_ * 2))[s]
        k = 1 - (1 - 1 / math.hypot(a, b)) * .52
        q = top((1 + math.copysign(1 - (1 - abs(a)) ** (1 / 1.7), a)) / 2, (1 + math.copysign(1 - (1 - abs(b)) ** (1 / 1.7), b)) / 2)
        loc = m.inverted() @ q
        y = loc.y * (1 - v)
        out = 1 + .030 * sin(math.pi * v)
        return m @ V((loc.x * out, y, loc.z * out))
    p.sheet(lambda u, v: top(u, v), n, n, mat, colour=colour, uv_scale=(wx / .42, wz / .42))
    p.sheet(lambda u, v: side(1 - u, v), 4 * n, 3, mat, colour=colour, uv_scale=(round(2 * (wx + wz) / .42), thick / .42))


cc = tpart("condo_cushion", lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3))
pad(cc, place((-.43, BASE - .002, -.44), (0, 4, 0)), 1.86, 1.58, .24, "fleece", "#e9dcc0")
r.spot("seat", tuple(tm @ V((-.45, BASE + .17, -.40))), (0, TYAW + 180, 0), name="condo_seat", text="Curl up in the box with the round door")

# The roof has a cushion on it too, and a ball on a spring.
rc = tpart("roof_cushion", lm=0, touch=dict(sounds=["cloth_0"], volume=.3))
pad(rc, place((-.52, T2 - .004, -.10), (0, -7, 0)), 1.62, .98, .15, "fleece", OCHRE, .30)
r.spot("seat", tuple(tm @ V((-.45, T2 + .11, -.15))), (0, TYAW + 180, 0), name="roof_seat", text="Sit on the roof")
sp = tm @ V((.52, T2, .34))
bo = r.part("spring_ball", tuple(sp), swing=dict(stands=True, sounds=["twang"], volume=.4, stiffness=46, damping=.8, push=60, limit=34), loose=True, smooth_angle=60)
bo.lathe([(.10, -.004), (.104, .012), (.06, .03), (.035, .05), (0, .052)], (0, 0, 0), "brass_dull", 18, caps=False)
bo.tube([(cos(t) * .034, .03 + .43 * t / (tau * 11), sin(t) * .034) for t in (tau * k / 9 for k in range(100))], .0065, "steel", 5, _smooth=True)
ball_of_hair(bo, (0, .55, 0), .135, BRICK)

# The hammock hangs between two posts, over the edge.
A, B = V((-2.10, 3.30, -.42)), V((-1.82, 3.34, 1.20))
ham = tpart("hammock", lm=0, smooth_angle=70, touch=dict(sounds=["cloth_1", "creak_1"], volume=.3))
HL = (B - A).length
hz = (B - A).normalized()
hx = V((0, 1, 0)).cross(hz).normalized()


def sling(u, v, lift=0.0):
    """u across, v along."""
    a, b = u * 2 - 1, v * 2 - 1
    wide = .60 * (1 - abs(b) ** 3.2) ** .5 + .055
    sag = .60 * (1 - b * b) ** .9
    y = -sag + (.34 * (1 - b * b) ** .5 + .02) * abs(a) ** 2.4
    pleat = .020 * sin(a * 15) * abs(b) ** 5
    return A.lerp(B, .5 + b * .5 * .80) + hx * (a * wide) + V((0, y + pleat + lift, 0))


ham.sheet(lambda u, v: sling(u, v), 14, 20, "blind", thick=.030, colour="#c98f3a")
ham.sheet(lambda u, v: sling(.04 + u * .92, .12 + v * .76, .060) - hx * ((u * 2 - 1) * .050), 14, 20, "fleece", colour="#f1e6cd", thick=.022)
for u in (0, 1):
    ham.tube([sling(u, v / 20, .004) for v in range(21)], .024, "blind", 8, colour="#b57f31", _smooth=True)
for end, at_, b in ((A, V((-2.16, 0, -.62)), 0), (B, V((-1.78, 0, 1.40)), 1)):
    tip = [sling(u / 4, b, .0) for u in range(5)]
    d = (V((at_.x, 0, at_.z)) - V((end.x, 0, end.z))).normalized()
    knot = V((at_.x, end.y + .10, at_.z)) - d * (PR + .075)
    for q in tip:
        ham.tube([q, q.lerp(knot, .5) - V((0, .012, 0)), knot], .010, "yarn", 5, colour="#e9dfc8")
    posts.tube([knot + V((sin(t) * .045 * d.z, cos(t) * .045, -sin(t) * .045 * d.x)) for t in (tau * k / 16 for k in range(17))], .009, "brass_dull", 7, _smooth=True)
    for dy in (-.018, .018):
        posts.tube([V((at_.x, end.y + .145 + dy, at_.z)) + V((sin(t), 0, cos(t))) * (PR + .012) for t in (tau * k / 24 for k in range(25))], .013, "yarn", 6, _smooth=True, colour="#e9dfc8")
mid = sling(.5, .5)
hp, hy = tilt(A, B)
tc((.80, .05, .70), tuple(mid + V((0, -.01, 0))), (0, hy, 0))
for v in (.20, .80):
    a_, b_ = sling(.5, v - .13), sling(.5, v + .13)
    pp, yy = tilt(a_, b_)
    tc((.60, .05, (b_ - a_).length + .04), tuple((a_ + b_) / 2 - V((0, .02, 0))), (pp, yy, 0))
r.spot("seat", tuple(tm @ (mid + V((0, .06, 0)))), (0, TYAW + hy + 180, 0), name="hammock_seat", lie=True, text="Lie in the hammock")

# And at the top, where everybody can be looked down on, a dish with a rolled rim.
DX, DZ, DR_ = -1.66, 1.46, 1.02
top_ = tpart("top_perch", lm=0, smooth_angle=65, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.25, size=[2.2, .5, 2.2], at_local=[DX, T5 + .2, DZ]))
top_.lathe([(DR_ - .10, -.15), (DR_ - .02, -.145), (DR_ + .02, -.09), (DR_ + .005, -.03), (DR_ - .06, 0), (.40, .0), (0, .0)], (DX, T5 - .01, DZ), "pile", 48, caps=True, colour=CREAM)
IN = 92                              # which way the ramp comes in, from +z
HALF = 31
rim = []
for i in range(41):
    t = math.radians(IN + HALF + (360 - 2 * HALF) * i / 40)
    g = DR_ - .13 + .014 * noise.noise(V((sin(t) * 2.2, cos(t) * 2.2, 4)))
    rim.append((DX + sin(t) * g, T5 + .13 + .015 * noise.noise(V((sin(t) * 1.6, 7, cos(t) * 1.6))), DZ + cos(t) * g))
top_.tube(rim, [.175 * min(1, .62 + .38 * min(i, 40 - i) / 3) * (1 + .05 * noise.noise(V((i * .7, 3, 0)))) for i in range(41)], "pile", 16, ends="round", _smooth=True, colour=TEAL)
pad(top_, place((DX, T5 - .012, DZ), (0, 20, 0)), 1.36, 1.36, .20, "fleece", "#efe3c9", .45)
for a in (0, 45):
    tc((2 * DR_ * .92, .14, 2 * DR_ * .40), (DX, T5 - .08, DZ), (0, a, 0))
    tc((2 * DR_ * .40, .14, 2 * DR_ * .92), (DX, T5 - .08, DZ), (0, a, 0))
for i in range(8):
    a = IN + HALF + 12 + (360 - 2 * HALF - 24) * i / 7
    tc((.72, .30, .22), (DX + sin(math.radians(a)) * .90, T5 + .13, DZ + cos(math.radians(a)) * .90), (0, a, 0))
r.spot("seat", tuple(tm @ V((DX, T5 + .12, DZ))), (0, TYAW + 168, 0), name="perch_seat", lie=True, text="Lie at the very top")

# What hangs from it.
q = tm @ V((1.12, T3 - THICK + .01, -1.50))
pom = r.part("pompom", tuple(q), swing=dict(sounds=["cloth_0", "CatTower/jingle"], volume=.45, stiffness=11, damping=.55, push=26, limit=48, radius=.32, at_local=[0, -1.42, 0]), loose=True, thin=True)
pom.tube([(0, .02, 0), (0, -1.24, 0)], .012, "yarn", 6, colour="#e9dfc8")
ball_of_hair(pom, (0, -1.42, 0), .225, OCHRE)
q = tm @ V((-.40, T5 - .02, 1.98)).lerp(V((.90, T4 - THICK + .01, 1.10)), 1)
bird_ = r.part("feather_toy", tuple(q), swing=dict(sounds=["rustle_0", "CatTower/jingle"], volume=.4, stiffness=12, damping=.6, push=26, limit=46, radius=.30, at_local=[0, -1.30, 0]), loose=True, thin=True)


def feather(p, at, way, long, colour, tip, bend=.25, wide=.16, face=V((0, 0, 1))):
    """A quill, and a vane on either side of it with a few of its barbs come apart."""
    way = V(way).normalized()
    side = way.cross(face).normalized()
    out = side.cross(way)
    line = [V(at) + way * long * t + out * (bend * long * t * t) for t in (k / 10 for k in range(11))]
    p.tube(line, [.0085 * (1 - .8 * k / 10) + .001 for k in range(11)], "feathers", 5, colour="#efe5cf", _smooth=True)
    own = random.Random(round(long * 1e4) + round(at[0] * 1e3))
    for s in (-1, 1):
        rows = 15
        pts, faces, cols = [], [], []
        split = own.sample(range(3, 13), 2)
        for k in range(rows + 1):
            t = .16 + .84 * k / rows
            i = min(9, int(t * 10))
            c = line[i].lerp(line[i + 1], t * 10 - i)
            w = long * wide * (sin(math.pi * min(1, (t - .10) * 1.02)) ** .55) * (.82 if s < 0 else 1)
            pts += [c, c + side * s * w * .55 + way * long * .05 + out * .010, c + side * s * w + way * long * .11 - out * .004]
            if k:
                g = 3 * (k - 1)
                faces.append((g, g + 3, g + 4, g + 1))
                if k not in split:
                    faces.append((g + 1, g + 4, g + 5, g + 2))
        p.mesh(pts, faces, "feathers", closed=False, _round=True, colour=lambda co, a=V(at), way=way, long=long: mix(colour, tip, max(0, min(1, (co - a).dot(way) / long * 1.5 - .55))))


bird_.tube([(0, .02, 0), (0, -1.02, 0)], .010, "yarn", 6, colour="#e9dfc8")
bird_.lathe([(0, .004), (.020, 0), (.046, -.03), (.050, -.09), (.030, -.13), (0, -.14)][::-1], (0, -1.0, 0), "brass", 14, caps=False)
for k, (c, c2) in enumerate(((TEAL, "#1d3d44"), (OCHRE, "#7b5423"), ("#efe6d2", "#b98d62"), (BRICK, "#5d2d1f"))):
    t = tau * k / 4 + .4
    feather(bird_, (sin(t) * .02, -1.09, cos(t) * .02), (sin(t) * .42, -1, cos(t) * .42), .46 + .05 * (k % 2), c, c2, .28, .15, V((sin(t), .2, cos(t))))

# -- the rug ------------------------------------------------------------------------------------------------------------
RX, RZ, RYAW, RW, RD, RT = 1.55, 5.18, -5.0, 6.3, 5.0, .030
rm = place((RX, 0, RZ), (0, RYAW, 0))
rug = r.part("rug", (RX, 0, RZ), (0, RYAW, 0), lm=1.5)


def flat(shape, colour):
    """A piece of the rug: they all lie in one plane and share their edges. shape goes round anticlockwise as (x, z)."""
    rug.mesh([(a, RT, b) for a, b in shape], [tuple(range(len(shape)))[::-1]], "wool_rug", closed=False, colour=colour)


# From the left: borders, a row of teeth, and wide stripes with diamonds in the middle one.
bands = [(.00, .16, NAVY), (.16, .30, CREAM), (.30, .74, "teeth"), (.74, .88, OCHRE), (.88, 1.62, "#8fa89c"), (1.62, 1.74, NAVY), (1.74, 1.86, CREAM),
         (1.86, 2.50, "teeth2"), (2.50, 2.62, BRICK)]
half, D2 = RW / 2, RD / 2
rows = [(a - half, b - half, c) for a, b, c in bands] + [(2.62 - half, half - 2.62, "diamonds")] + [(half - b, half - a, c) for a, b, c in bands][::-1]
WOOL = "#e9dfc9"
for x0, x1, c in rows:
    if c == "diamonds":
        n = 5
        for k in range(n):
            z0, z1 = -D2 + RD * k / n, -D2 + RD * (k + 1) / n
            zc, xc, w, hh = (z0 + z1) / 2, (x0 + x1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
            corner = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
            dia = lambda g: [(xc - w * g, zc), (xc, zc - hh * g), (xc + w * g, zc), (xc, zc + hh * g)]
            outer, mid_, inner = dia(1), dia(.66), dia(.30)
            for i in range(4):
                a, b, j = outer[i], outer[(i + 1) % 4], (i + 1) % 4
                flat([corner[i], b, a], WOOL)
                flat([a, b, mid_[j], mid_[i]], TEAL)
                flat([mid_[i], mid_[j], inner[j], inner[i]], WOOL if k % 2 else BRICK)
            flat(inner, OCHRE)
    elif c.startswith("teeth"):
        n, one, two = 10, TEAL if c == "teeth" else WOOL, WOOL if c == "teeth" else NAVY
        s = 1 if x0 < 0 else -1
        a, b = (x0, x1) if s > 0 else (x1, x0)
        for k in range(n):
            z0, z1 = -D2 + RD * k / n, -D2 + RD * (k + 1) / n
            m_ = (z0 + z1) / 2
            for shape, tint in (([(a, z0), (b, m_), (a, z1)], one), ([(a, z0), (b, z0), (b, m_)], two), ([(a, z1), (b, m_), (b, z1)], two)):
                flat(shape if s > 0 else shape[::-1], tint)
    else:
        flat(rect(x0, x1, -D2, D2), c)
for z in (-D2, D2):                     # bound edges
    rug.tube([(-half, .015, z), (half, .015, z)], .0165, "wool_rug", 8, colour=NAVY)
for s in (-1, 1):
    rug.tube([(s * half, .015, -D2), (s * half, .015, D2)], .0165, "wool_rug", 8, colour=NAVY)
    for k in range(46):                 # and a fringe that has been combed by nobody
        z = -D2 + RD * (k + .5) / 46
        long, off = rng.uniform(.20, .29), rng.uniform(-.05, .05)
        a = V((s * (half + .006), .016, z))
        c = a + V((s * .035, -.001, 0))
        rug.tube([a, c, c + V((s * long * .5, -.006, off * .4)), c + V((s * long, -.008, off))], [.010, .016, .013, .017], "yarn", 5, colour="#e6dac0")
r.collider((RW, .028, RD), (RX, .014, RZ), (0, RYAW, 0))

# -- the sofa, which goes on for ever -------------------------------------------------------------------------------------
SS = long_(LEFT) - 5.12
(sx, _, sz), syaw = on(LEFT, SS, 0, 1.88)
so = r.part("sofa", (sx, 0, sz), (0, syaw, 0), lm=.8, smooth_angle=50, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3, size=[6.6, 2.6, .8], at_local=[0, 1.4, 1.3]))
SOFA = 1.49
big(so, (0, 0, 0), 0, lambda: smoother(so, lambda: f.sofa(so, (0, 0, 0), 0, SOFA, "sofa_cloth", "walnut", None)))
sm = place((sx, 0, sz), (0, syaw, 0))
sc = lambda size, at, rot=(0, 0, 0): r.collider(size, tuple(sm @ V(at)), (rot[0], rot[1] + syaw, rot[2]))
SEAT, ARM = 2.03, 2.60
sc((SOFA * K, SEAT, 3.0), (0, SEAT / 2, .02))
for s in (-1, 1):
    sc((.86, ARM, 2.9), (s * SOFA / 2 * K, ARM / 2, .06))
sc((SOFA * K, 3.45, .95), (0, 1.72, -1.24))
# Cushions. The one by the far arm is how you get back up on to the tower.
cu1 = r.part("sofa_cushions", (sx, 0, sz), (0, syaw, 0), lm=0, smooth_angle=60, touch=dict(sounds=["cloth_1"], volume=.3))
pad(cu1, place((-2.12, SEAT - .05, .42), (0, 12, 0)), 1.55, 1.50, .46, "fleece", "#9fb8ac", .18)
sc((1.2, .32, 1.2), (-2.14, SEAT + .14, .42), (0, 12, 0))
pillow(cu1, place((1.42, SEAT - .06, -.40), (-17, 10, 3)), 1.62, 1.62, .62, "drape", "#d9e6e4", seed=3)
pillow(cu1, place((-.20, SEAT - .06, -.34), (-20, -8, -4)), 1.40, 1.40, .56, "blind", "#e2b65c", seed=8)
for x, y in ((-.75, 4), (.75, -5)):
    r.spot("seat", tuple(sm @ V((x, SEAT + .03, .75))), (0, syaw + y, 0), name="sofa_seat", text="Sit on the furniture anyway")

# A blanket somebody knitted, over the arm that faces the door.
th = r.part("throw", (sx, 0, sz), (0, syaw, 0), lm=0, smooth_angle=70)
over = through([(2.30, SEAT + .075, 0), (2.62, SEAT + .10, 0), (2.80, SEAT + .36, 0), (3.02, ARM + .00, 0), (3.35, ARM + .058, 0), (3.68, ARM + .00, 0), (3.850, ARM - .26, 0), (3.90, 1.75, 0), (3.93, 1.05, 0), (3.97, .82, 0)], 0, 4)[0]
run = [0]
for a, b in zip(over, over[1:]):
    run.append(run[-1] + (b - a).length)


def drape(u, v):
    """v along it, from the seat over the arm to the hem; u across."""
    s = v * run[-1]
    i = max(1, next((k for k, q in enumerate(run) if q >= s), len(run) - 1))
    q = over[i - 1].lerp(over[i], (s - run[i - 1]) / max(1e-6, run[i] - run[i - 1]))
    fall = max(0, min(1, (s - 2.4) / 1.6))
    z = -.36 + 1.42 * u + (.10 - .16 * u) * fall + .035 * sin(v * 9)
    w = .050 * fall * sin(u * 15 + 1.1) + .012 * sin(u * 31 + v * 7)
    return V((q.x + max(0, w) + .02 * fall, q.y + (1 - fall) * .012 * sin(u * 8 + v * 11) - .07 * fall * sin(u * 5), z))


STRIPE = [CREAM] * 5 + [TEAL] * 2 + [CREAM] + [OCHRE] + [CREAM] * 3 + [BRICK] + [CREAM] * 2 + [NAVY] * 2 + [CREAM] * 3 + [OCHRE] + [CREAM] + [TEAL] * 2 + [CREAM] * 3
N = len(STRIPE)


def striped(co):
    """Each row of stitches has one colour; what is in between is the next row's."""
    i = min(range(N), key=lambda k: abs(mids[k].x - co.x) + abs(mids[k].y - co.y))
    return STRIPE[i]


mids = [drape(.5, (k + .5) / N) for k in range(N)]
th.sheet(lambda u, v: drape(u, v), 17, round(N * 1.6), "knit", thick=.034, uv_scale=(1.46 / .34, run[-1] / .34), colour=striped, soft_to=80)
rim_ = [drape(0, v / 26) for v in range(26)] + [drape(u / 12, 1) for u in range(12)] + [drape(1, 1 - v / 26) for v in range(26)] + [drape(1 - u / 12, 0) for u in range(13)]
th.tube([q + V((0, .006, 0)) for q in rim_], .019, "yarn", 6, _smooth=True, colour=CREAM)
for k in range(17):
    a = drape((k + .5) / 17, 1) + V((.017, 0, 0))
    long = rng.uniform(.20, .26)
    th.lathe([(.010, 0), (.040, -.02), (.030, -.055), (.042, -.10), (.050, -long)][::-1], a + V((0, .016, 0)), "yarn", 8, (rng.uniform(-6, 6), 0, rng.uniform(0, 7)), colour=CREAM)

# The other end of each arm is where the cat sharpens itself. It was a good sofa.
arm = r.part("scratches", (sx, 0, sz), (0, syaw, 0), lm=0, loose=True, thin=True)
spots = []
for s, n in ((-1, 60), (1, 210)):
    for i in range(n):
        x, y = s * SOFA / 2 * K + rng.gauss(0, .16), rng.gauss(1.62, .34)
        if abs(x - s * SOFA / 2 * K) < .34 and .95 < y < 2.3:
            spots.append(((x, y, 1.60), V((rng.uniform(-.7, .7), rng.uniform(-1.3, .5), rng.uniform(.4, 1))), rng.uniform(.03, .15), rng.uniform(.002, .0045)))
fluff(arm, spots, "fibre", lambda co: mix("#d98a66", "#f3e4cf", .5 + .5 * noise.noise(co * 9)))
for k in range(4):                      # four claws, twice
    for dx, y0, long in ((-.10, 2.02, .62), (.13, 1.72, .50)):
        x = SOFA / 2 * K + dx + (k - 1.5) * .062
        arm.curve([(x, y0 - .02 * (k % 2), 1.612), (x + .012, y0 - long * .5, 1.624), (x - .010, y0 - long * (.92 + .05 * (k % 3)), 1.604)], [.003, .0085, .002], "fibre", 5, steps=4, colour="#f1dfc6")
under = r.part("under_sofa", (sx, 0, sz), (0, syaw, 0), lm=.3)
for x, z, s in ((-1.3, 1.15, .13), (.6, .95, .17), (1.9, 1.25, .11)):   # what lives there
    dust(under, (x, 0, z), s * 1.5, round(s * 100))
under.lathe([(.125 + .017 * cos(t), .017 + .017 * sin(t)) for t in (tau * j / 8 for j in range(9))], (.05, 0, 1.45), "yarn", 28, caps=False, colour="#26303a", scale=(1.15, 1, .85))

# -- the box. It is a very good box ----------------------------------------------------------------------------------------
XB, ZB, YB = 3.35, 3.45, 24.0
xm = place((XB, RT + .004, ZB), (0, YB, 0))
box_ash = f.ash(r, tuple(xm @ V((0, .001, 0))), 1.0, 9)
bx = r.part("cardboard_box", (XB, RT + .004, ZB), (0, YB, 0), solid=True, lm=0, loose=True, smooth_angle=30, touch=dict(sounds=["wood_0", "CatTower/scratch_1"], volume=.25),
            burn=dict(takes=18, burnt=box_ash, also=["box_blanket"], flame=1.8, damp=60))
XW, XD, XH, TK = 2.10, 1.70, .92, .030


def card(p, m, outline, colour="#ffffff"):
    """Corrugated card, cut to an outline of (x, y) that goes round anticlockwise: paper on both faces and flutes at the edge."""
    n = len(outline)
    into(p, m, lambda: p.mesh([(x, y, 0) for x, y in outline], [tuple(range(n))[::-1]], "kraft", closed=False, colour=colour))
    into(p, m, lambda: p.mesh([(x, y, TK) for x, y in outline], [tuple(range(n))], "kraft", closed=False, colour=mix(colour, "#c9b290", .35)))
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    s = 0
    for i in range(n):
        q, w = outline[i], outline[(i + 1) % n]
        d = math.dist(q, w)
        g = b.faces.new([b.verts.new(c) for c in ((q[0], q[1], 0), (w[0], w[1], 0), (w[0], w[1], TK), (q[0], q[1], TK))])
        for l, c in zip(g.loops, ((s, 0), (s + d, 0), (s + d, TK), (s, TK))):
            l[uv].uv = (c[0] / .034, c[1] / TK)
        s += d
    p._take(b, "flutes", m, uv="keep", smooth=False)


def bitten(x0, x1, y0, y1, n, seed):
    """An edge that somebody has had their teeth in."""
    own, out = random.Random(seed), []
    for i in range(n):
        for k in range(4):
            t = (i + k / 4) / n
            out.append((x0 + (x1 - x0) * t + own.uniform(-.006, .006), y0 + (y1 - y0) * t - sin(math.pi * k / 4) * abs(x1 - x0) / n * own.uniform(.28, .52)))
    return out


hw, hd = XW / 2, XD / 2
LOW = .30                               # where you step in
front = [(-hw, 0), (hw, 0), (hw, XH)] + bitten(hw, hw - .42, XH, .62, 3, 3) + bitten(hw - .42, hw - .60, .62, LOW, 2, 9) + bitten(hw - .60, -hw + .50, LOW, LOW + .04, 7, 5) + bitten(-hw + .50, -hw + .22, LOW + .04, XH, 4, 8) + [(-hw + .22, XH), (-hw, XH)]
to_ = lambda at, yaw: place(at, (0, yaw, 0))
card(bx, to_((0, 0, -hd), 0), front)
card(bx, to_((0, 0, hd), 180), rect(-hw, hw, 0, XH))
card(bx, to_((-hw, 0, 0), 90), rect(-hd + TK, hd - TK, 0, XH))
card(bx, to_((hw, 0, 0), -90), rect(-hd + TK, hd - TK, 0, XH))
bx.box((XW - .062, .03, XD - .062), (0, .020, 0), "kraft", bevel=0, colour="#e6cfac")


def flap(at, yaw, lift, wide, long, trim=.02):
    """One hinged along the top of a side. lift: degrees up from hanging straight down outside."""
    m = place(at, (0, yaw, 0)) @ place((0, 0, 0), (lift, 0, 0))
    card(bx, m, [(-wide / 2, -.004), (-wide / 2 + trim, -long + .02), (-wide / 2 + trim + .03, -long), (wide / 2 - trim - .03, -long), (wide / 2 - trim, -long + .02), (wide / 2, -.004)])
    return m


FL = XD / 2 - .02
back = flap((0, XH + .004, hd + .004), 180, 118, XW - .01, FL)
flap((-hw - .004, XH + .004, 0), 90, 42, XD - .02, FL)
flap((hw + .004, XH + .004, 0), -90, 74, XD - .02, FL)
# Brown tape, slit down the middle and still on the flap.
into(bx, back, lambda: bx.box((XW * .97, .13, .003), (0, -FL + .066, -.0045), "plastic", bevel=0, colour="#b98a4c"))
# This way up, it says, in the only two languages that everybody reads.
for z in (.08, .36):
    into(bx, to_((hw + .0035, 0, z), -90), lambda: bx.plate([(-.030, .24), (.030, .24), (.030, .50), (.085, .50), (0, .66), (-.085, .50), (-.030, .50)], .002, (0, 0, -.002), "ink"))
into(bx, to_((hw + .0035, 0, .22), -90), lambda: bx.box((.46, .028, .002), (0, .19, -.001), "ink", bevel=0))
stem = [(.10, .22), (.10, .245), (.018, .262), (.018, .40), (.085, .47), (.105, .66)]
into(bx, to_((-hw - .0035, 0, .30), 90), lambda: bx.plate(stem + [(-a, b) for a, b in stem[::-1]], .002, (0, 0, -.002), "ink"))
bb = r.part("box_blanket", (XB, RT + .004, ZB), (0, YB, 0), lm=0, loose=True, touch=dict(sounds=["cloth_0"], volume=.3))
pad(bb, place((.02, .036, .06), (0, -5, 0)), 1.84, 1.34, .16, "fleece", "#8fb0ab", .42)
r.spot("seat", tuple(xm @ V((0, .13, .10))), (0, YB + 180, 0), name="box_seat", text="If I fits")
# The piece that came out of it.
bit = r.part("bitten_off", tuple(xm @ V((-.45, 0, -1.25))), (0, 60, 0), lm=.4)
card(bit, place((0, .034, 0), (90, 0, 0)), [(-.36, -.02), (-.33, -.16), (-.22, -.13), (-.05, -.21), (.12, -.15), (.34, -.19), (.37, .02), (.31, .17), (.10, .13), (-.08, .19), (-.27, .14)])

# -- a bed, with a brass tag that has no name on it --------------------------------------------------------------------------
BEDX, BEDZ, BEDY = 3.35, 6.35, 205.0       # the low side is where BEDY points
bed = r.part("cat_bed", (BEDX, RT, BEDZ), (0, BEDY, 0), lm=0, smooth_angle=80, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3))
prof = [(.98, .0), (1.12, .05), (1.19, .19), (1.18, .36), (1.09, .50), (.96, .555), (.83, .52), (.745, .41), (.72, .26), (.735, .14)]
prof = [tuple(q) for q in (V((a, b, 0)).to_2d() for a, b in prof)]
bed.lathe(prof, (0, 0, 0), "fleece", 60, caps=False, colour="#5f8791")


def dip(co):
    a, q = math.atan2(co.x, co.z), math.hypot(co.x, co.z)
    low = 1 - .52 * math.exp(-(a / .52) ** 2) * min(1, max(0, (q - .70) / .15))
    tuck = 1 + .022 * abs(sin(a * 7)) ** .6 * min(1, co.y * 5) + .010 * noise.noise(V((sin(a) * 2, cos(a) * 2, co.y * 3)))
    return co.x * tuck, co.y * low * (1 + .035 * sin(a * 3 + 1)), co.z * tuck


bed.bend(dip)
bed.lathe([(.80, .06), (.78, .150), (.68, .185), (.45, .160), (.20, .135), (0, .130)], (0, 0, 0), "fleece", 40, caps=False, wobble=.03, colour="#efe4cc")
for k in range(5):
    t = tau * k / 5
    bed.lathe([(.030, 0), (.024, .008), (0, .011)], (sin(t) * .33, .142, cos(t) * .33), "buckram", 10, caps=False, colour="#5f8791")
tg = r.part("bed_tag", tuple(place((BEDX, RT, BEDZ), (0, BEDY, 0)) @ V((.0, .262, 1.235))), (0, BEDY, 0), swing=dict(sounds=["tink_1"], volume=.35, stiffness=40, damping=1.0, push=40, limit=30), loose=True, turned=True)
tg.tube([(sin(t) * .030, -.018 + cos(t) * .030, 0) for t in (tau * k / 14 for k in range(15))], .0055, "brass_dull", 6, _smooth=True)
tg.lathe([(.088, -.007), (.094, -.003), (.094, .003), (.088, .007), (.080, .0045), (0, .0045)], (0, -.128, 0), "brass", 28, (90, 0, 0))
for i in range(9):
    a = math.radians(-160 + 40 * i)
    if abs(a) > .5:
        r.collider((.68, .42, .30), tuple(place((BEDX, 0, BEDZ), (0, BEDY, 0)) @ V((sin(a) * .97, .23, cos(a) * .97))), (0, BEDY + math.degrees(a), 0))
r.collider((1.5, .14, 1.5), (BEDX, RT + .07, BEDZ), (0, BEDY, 0))
r.collider((.8, .22, .30), tuple(place((BEDX, 0, BEDZ), (0, BEDY, 0)) @ V((0, .13, .97))), (0, BEDY, 0))
r.spot("seat", (BEDX, RT + .17, BEDZ), (0, BEDY, 0), name="cat_bed_seat", lie=True, text="Have a nap. Nobody called dibs")

# -- books, which are a staircase --------------------------------------------------------------------------------------------
def tome(p, at, yaw, long, deep, thick, colour, gilt="brass_dull"):
    """A book as big as a doormat, lying down, its back towards -z."""
    m, own = place(at, (0, yaw, 0)), random.Random(round(long * 977 + thick * 7919))
    B = .026
    for y in (B / 2, thick - B / 2):
        into(p, m, lambda y=y: p.box((long, B, deep), (0, y, 0), "buckram", bevel=.006, colour=colour))
    into(p, m, lambda: p.box((long - .07, thick - 2 * B + .004, deep - .05), (0, thick / 2, -.018), "page_edge", bevel=0, colour=own.choice(("#f0e6cc", "#e8dab8", "#f4eddb"))))
    n, hump = 8, min(.075, thick * .32)
    arc = [(-deep / 2 + .006 - hump * sin(math.pi * k / n) ** .8, thick / 2 - (thick / 2 - .006) * cos(math.pi * k / n)) for k in range(n + 1)]
    into(p, m, lambda: p.sweep([(a + .030, b) for a, b in (arc[-1], arc[0])] + arc, [(-long / 2 + .002, 0, 0), (long / 2 - .002, 0, 0)], "buckram", colour=colour))
    swell = lambda g: [(a - g, thick / 2 + (b - thick / 2) * (1 + g * .4)) for a, b in arc]
    for x in (-.36, -.18, .18, .36):      # bands on its back
        into(p, m, lambda x=x: p.sweep([(a + .02, b) for a, b in (arc[-1], arc[0])] + swell(.010), [(x * long - .016, 0, 0), (x * long + .016, 0, 0)], "buckram", colour=mix(colour, "#000000", .25)))
    into(p, m, lambda: p.sweep([(a + .02, b) for a, b in (arc[-1], arc[0])] + swell(.005), [(-.10 * long, 0, 0), (.10 * long, 0, 0)], gilt))


def pile_(p, at, yaw, thicks, seed, size=(1.12, .84)):
    """Some of them, one on another. Gives back how high it is."""
    own, y = random.Random(seed), at[1]
    for i, t in enumerate(thicks):
        k = 1 - .035 * i
        tome(p, (at[0] + own.uniform(-.03, .03), y, at[2] + own.uniform(-.03, .03)), yaw + own.uniform(-5, 5) + (180 if own.random() < .35 else 0), size[0] * k * own.uniform(.95, 1.04), size[1] * k * own.uniform(.96, 1.04), t, own.choice(SPINES))
        y += t + .0036
    r.collider((size[0], y - at[1], size[1]), (at[0], (y + at[1]) / 2, at[2]), (0, yaw, 0))
    return y


SPINES = ("#8e3b36", "#2f5d73", "#4f6f4a", "#c4703f", "#1f2f46", "#7a5a3a", "#5a4660", "#b38b3e")
BS, CASE = 4.92, .345
(bxx, _, bzz), byaw = on(RIGHT, BS, 0, .735)
case = r.part("bookcase", (bxx, 0, bzz), (0, byaw, 0), lm=.8)
big(case, (0, 0, 0), 0, lambda: f.bookcase(case, (0, 0, 0), (1.02, CASE, .27), "walnut", "buckram", random.Random(12), 0, shelves=1, full=1), uv=1.5)
CT = (CASE + .0175) * K
r.collider((1.08 * K, CT, .31 * K), (bxx, CT / 2, bzz), (0, byaw, 0))
st = r.part("steps", lm=.6)
for s, out, turn, thicks, seed in ((2.02, .74, 2, (.30, .24, .33, .27, .21), 4), (1.24, .76, -4, (.27, .33, .22, .19), 7), (.62, .98, 24, (.31, .22, .15), 2), (.92, 1.92, 74, (.21, .15), 11)):
    q, yy = on(RIGHT, s, 0, out)
    pile_(st, q, yy + turn, thicks, seed, (.94, .92) if s > 1 else (1.12, .86))
# And at the other end, two and an atlas to get from there to the sill.
q, yy = on(RIGHT, 6.42, CT + .001, .74)
top1 = pile_(st, q, yy + 3, (.155,), 3, (1.30, .92))
q, yy = on(RIGHT, 6.72, top1, .76)
top2 = pile_(st, q, yy - 5, (SILL - top1 - .002,), 5, (.86, .86))
a_, b_ = V(on(RIGHT, 6.72, 0, .90)[0]), V(on(WINDOW, 1.02, 0, .70)[0])
d_ = b_ - a_
q = (a_ + b_) / 2
tome(st, (q.x, SILL + .011, q.z), math.degrees(math.atan2(-d_.z, d_.x)), d_.length + .72, .98, .085, "#2c5a44")
r.collider((d_.length + .72, .085, .98), (q.x, SILL + .052, q.z), (0, math.degrees(math.atan2(-d_.z, d_.x)), 0))

# -- things that ask to be pushed off ------------------------------------------------------------------------------------------
def broken(name, under_, mat, colour, seed, size, skin_=None, count=13, extra=None):
    """What is on the floor after. It lies flat about its origin. skin_: a profile to break curved pieces out of."""
    own = random.Random(seed)
    p = r.part(name, (under_[0], .002, under_[2]), loose=True, lm=0, smooth_angle=30)
    for i in range(count):
        a, q = i * 2.4 + own.uniform(-.4, .4), size * (.25 + 1.0 * math.sqrt((i + .5) / count))
        s = size * own.uniform(.10, .26)
        n = own.choice((3, 4, 4, 5))
        shape = [(cos(t) * s * own.uniform(.6, 1.1), sin(t) * s * own.uniform(.6, 1.1)) for t in (tau * k / n + own.uniform(-.2, .2) for k in range(n))]
        p.prism(shape, .014, (cos(a) * q, .004, sin(a) * q), mat, (own.uniform(-7, 7), 0, own.uniform(-7, 7)), colour=colour)
    if skin_:
        for i, (y0, y1, wide) in enumerate(((.0, .40, 2.3), (.30, .85, 1.5), (.55, 1.0, 1.2))):
            a, q = own.uniform(0, tau), size * (.16 + .30 * i)
            low = max(1, len(skin_) - 1)

            def at(u, v):
                g = (y0 + (y1 - y0) * v + .05 * sin(u * 11 + i)) * low
                k = max(0, min(low - 1, int(g)))
                rad, y = V(skin_[k]).lerp(V(skin_[k + 1]), g - k)
                t = (u - .5) * wide
                return sin(t) * rad, y, cos(t) * rad
            pts = [V(at(u / 4, v / 4)) for u in range(5) for v in range(5)]
            mid = sum(pts, V()) / 25
            lie = place((cos(a) * q, 0, sin(a) * q), (90, own.uniform(0, 360), 0))
            lift = -min((lie @ (c - mid)).y for c in pts) + .012
            into(p, Matrix.Translation((0, lift, 0)) @ lie, lambda: p.sheet(lambda u, v: V(at(u, v)) - mid, 6, 5, mat, thick=.016, colour=colour))
    if extra:
        extra(p)
    return p.name


def push(name, at, called, of, bits, mass=.5, yaw=0, count=26, sounds=("tink_1",), **kw):
    return r.part(name, tuple(at), (0, yaw, 0), grab=dict(name=called, free=True, mass=mass, sounds=list(sounds), volume=.35, home_after=600),
                  shatter=dict(of=of, broken=bits, open=True, count=count, mends=600), loose=True, smooth_angle=50, **kw)


edge_ = lambda x, back=.23: wm @ V((x, SILL + .008, DEEP + OUT - back))
# A glass of water, a third of it left.
g = [(.150, .0), (.158, .012), (.170, .30), (.176, .47)]
bits = broken("tumbler_bits", wm @ V((1.12, 0, 1.9)), "tumbler", "#ffffff", 21, .50, g, 15)
t = push("glass_of_water", edge_(1.12), "Somebody's water", "glass", bits, .3, sounds=("tink_0", "tink_2"))
t.lathe([(0, .0), (.150, .0), (.158, .012), (.170, .30), (.176, .468), (.171, .474), (.166, .468), (.158, .28), (.146, .050), (0, .042)], (0, 0, 0), "tumbler", 30)
t.lathe([(0, .052), (.143, .054), (.1525, .175), (0, .175)], (0, 0, 0), "still_water", 30)
# A vase, with tulips.
v_ = [(.13, 0), (.20, .05), (.255, .20), (.262, .33), (.205, .50), (.115, .63), (.098, .72), (.135, .80)]


def tulips(p, flat_=False):
    own = random.Random(6)
    for k, (c, c2) in enumerate((("#d9893b", "#f0c15a"), ("#b8443a", "#e08a5c"), ("#e8d9b4", "#f6eed8"))):
        a = tau * k / 3 + .5
        if flat_:
            stem_ = [V((cos(a) * .1, .03 + .02 * k, sin(a) * .1)), V((cos(a) * .45, .035 + .02 * k, sin(a) * .5)), V((cos(a + .2) * .85, .05, sin(a + .2) * .85))]
        else:
            stem_ = [V((0, .10, 0)) + V((cos(a), 0, sin(a))) * -.05, V((cos(a) * .05, .74, sin(a) * .05)), V((cos(a) * .16, 1.02, sin(a) * .16)), V((cos(a) * (.30 + .05 * k), 1.22 + .09 * (k % 2), sin(a) * (.30 + .05 * k)))]
        p.curve(stem_, .014, "leafy", 7, steps=4, colour="#6d8f4a")
        way_ = (stem_[-1] - stem_[-2]).normalized()
        turn = basis((0, 0, 0), way_)
        head = Matrix.Translation(stem_[-1]) @ turn.to_3x3().to_4x4()
        for i in range(6):                # six petals, three inside three
            b = tau * i / 6
            rad = 1.0 if i % 2 else .86
            pet = lambda u, v, b=b, rad=rad: head @ V((cos(b + (u - .5) * 1.25 * sin(math.pi * min(1, v * .86 + .14)) ** .7) * .098 * rad * sin(math.pi * (.16 + .62 * v)) ** .8, sin(b + (u - .5) * 1.25 * sin(math.pi * min(1, v * .86 + .14)) ** .7) * .098 * rad * sin(math.pi * (.16 + .62 * v)) ** .8, -.012 + .235 * v))
            p.sheet(lambda u, v, pet=pet: pet(u, v), 4, 6, "leafy", colour=lambda co, c=c, c2=c2, e=stem_[-1]: mix(c, c2, min(1, (co - e).length / .24)))
        lf = V((cos(a + 1.1), 0, sin(a + 1.1)))
        side = V((-lf.z, 0, lf.x))
        root = V((0, .66, 0)) if not flat_ else V((lf.x * .2, .03, lf.z * .2))
        up_ = V((0, .52, 0)) if not flat_ else V((0, .02, 0))
        p.sheet(lambda u, v: root + lf * (.08 + (.34 if not flat_ else .6) * v ** 1.4) + up_ * v * (1.25 - .55 * v) + side * (u - .5) * .15 * sin(math.pi * min(1, .12 + .88 * v)) ** .8 - V((0, .03 * (1 - (2 * u - 1) ** 2), 0)), 4, 8, "leafy", colour="#54804a")


bits = broken("vase_bits", wm @ V((2.62, 0, 2.1)), "china", "#dfe9e4", 22, .62, v_, 14, lambda p: tulips(p, True))
va = push("vase", edge_(2.62, .33), "The good vase", "china", bits, .7, sounds=("plate_0",))
va.lathe([(0, 0), (.12, 0)] + v_ + [(.128, .806), (.090, .72), (.104, .63), (.19, .50), (0, .46)], (0, 0, 0), "china", 34, colour="#dfe9e4")
for y0, y1, c in ((.235, .262, "#2f5d73"), (.275, .285, "#2f5d73"), (.395, .405, "#2f5d73")):
    rr = lambda y: next(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for a, b in zip(v_, v_[1:]) if a[1] <= y <= b[1])
    va.lathe([(rr(y0) - .003, y0), (rr(y0) + .0060, y0 + .003), (rr(y1) + .0060, y1 - .003), (rr(y1) - .003, y1)], (0, 0, 0), "china", 34, caps=False, colour=c)
for k in range(12):
    a = tau * k / 12
    va.ball(.026, (sin(a) * (rr(.34) + .001), .340, cos(a) * (rr(.34) + .001)), "china", (1, 1.25, .16), 8, (0, math.degrees(a), 0), colour="#c4943f" if k % 2 else "#2f5d73")
tulips(va)
# Cat grass, in clay. It is supposed to be eaten; it is not supposed to be on the floor.
pot_ = [(.20, 0), (.215, .02), (.275, .34), (.305, .345), (.312, .47)]


def turf(p, flat_=False):
    own, pts, faces, cols = random.Random(8), [], [], []
    for k in range(95):
        a, q = own.uniform(0, tau), .235 * math.sqrt(own.random())
        root = V((cos(a) * q, .43 if not flat_ else .08, sin(a) * q))
        d = V((cos(a), 0, sin(a))) * own.uniform(.1, .55) * (1 if not flat_ else 2) + V((own.uniform(-.2, .2), 1 if not flat_ else .25, own.uniform(-.2, .2)))
        long, w = own.uniform(.26, .50), own.uniform(.008, .012)
        side = d.cross(V((sin(a), 0, -cos(a)))).normalized().cross(d).normalized()
        n = len(pts)
        for t, k_ in ((0, 1), (.5, .85), (1, .05)):
            c = root + d.normalized() * long * t + V((d.x, -.5, d.z)) * long * .34 * t * t
            c.y = max(c.y, .02)
            pts += [c - side * w * k_, c + side * w * k_]
        faces += [(n, n + 1, n + 3, n + 2), (n + 2, n + 3, n + 5, n + 4)]
    p.mesh(pts, faces, "leafy", closed=False, colour=lambda co: mix("#3f6b32", "#a8c765", max(0, min(1, (co.y - (.42 if not flat_ else 0)) * 2.4))))


bits = broken("pot_bits", wm @ V((4.0, 0, 1.75)), "terracotta", "#ffffff", 23, .60, [(.215, .02), (.275, .34), (.305, .345), (.312, .47)], 12,
              lambda p: (p.lathe([(.40, 0), (.31, .05), (.15, .085), (0, .09)], (0, .001, 0), "soil", 16, caps=False, wobble=.25), turf(p, True)))
po = push("cat_grass", edge_(4.18, .36), "Cat grass", "china", bits, .9, sounds=("plate_1",))
po.lathe([(0, 0)] + pot_ + [(.300, .478), (.282, .470), (.272, .40), (0, .40)], (0, 0, 0), "terracotta", 32)
po.lathe([(.268, .418), (.20, .43), (0, .436)], (0, 0, 0), "soil", 20, caps=False, wobble=.05)
turf(po)

on_case = lambda x, z: place((bxx, 0, bzz), (0, byaw, 0)) @ V((x, CT + .001, z))
# A mug, with a cat's opinion of tea in it: a hair.
bits = broken("mug_bits", on_case(-.62, 1.25), "china", "#d9b45c", 24, .44, [(.15, .01), (.172, .05), (.18, .40)], 11,
              lambda p: p.lathe([(.42, 0), (.30, .006), (0, .008)], (.1, .001, .05), "soil", 18, caps=False, wobble=.35))
mu = push("mug", on_case(-.62, .47), "Cold tea", "china", bits, .4, 25, sounds=("plate_0", "tink_1"))
MR, MH_ = .181, .414
mu.lathe([(MR * a, MH_ * b) for a, b in ((.72, .008), (.74, 0), (.80, 0), (.90, .010), (.955, .05), (.985, .12), (1, .97), (.992, .992), (.965, 1), (.935, .995), (.915, .975), (.88, .16), (.76, .085), (0, .074))], (0, 0, 0), "china", 44, caps=False)
mu.lathe([(MR * .905, MH_ * .806), (MR * .86, MH_ * .792), (0, MH_ * .790)], (0, 0, 0), "soil", 36, caps=False)
hd_ = lambda k, y: (sin(math.radians(40)) * MR * k, MH_ * y, cos(math.radians(40)) * MR * k)
mu.curve([hd_(.95, .80), hd_(1.36, .835), hd_(1.72, .70), hd_(1.70, .42), hd_(1.32, .225), hd_(.94, .20)], [.030, .024, .023, .023, .024, .031], "china", 10, steps=4)
for g_ in mu.bm.faces:
    if mu.slots[g_.material_index] == "china":
        if mu.col is None:
            mu.col = mu.bm.loops.layers.float_color.new("Col")
for g_ in mu.bm.faces:
    for l in g_.loops:
        l[mu.col] = (*mix("#d9b45c", "#d9b45c", 0), 0) if mu.slots[g_.material_index] == "china" else (1, 1, 1, 0)

# The cat that waves. It is the only one in the house that is not allowed on the shelf by itself.
WHITE = "#f6f1e6"


def lucky(p):
    p.lathe([(.0, 0), (.205, 0), (.228, .02), (.232, .10), (.215, .24), (.184, .37), (.162, .43), (.156, .50)], (0, 0, 0), "china", 28, caps=False, colour=WHITE, scale=(1, 1, .92))
    p.ball(.205, (0, .605, .012), "china", (1.08, .92, .92), 26, colour=WHITE)
    for s in (-1, 1):
        p.lathe([(.082, 0), (.066, .05), (.036, .105), (.010, .138), (0, .140)], (s * .128, .705, 0), "china", 16, (0, 0, -s * 24), caps=False, colour=WHITE, scale=(1, 1, .62))
        p.lathe([(.050, 0), (.030, .055), (0, .088)], (s * .124, .722, .024), "china", 12, (8, 0, -s * 24), caps=False, colour="#c8473c", scale=(1, 1, .5))
        p.ball(.062, (s * .115, .055, .155), "china", (1, .72, 1.25), 14, colour=WHITE)            # feet
        eye = [V((s * .078 + math.cos(t) * .036, .618 + math.sin(t) * .022, 0)) for t in (math.pi * k / 7 for k in range(8))]
        p.tube([V((e.x, e.y, .012 + .1886 * math.sqrt(max(0, 1 - (e.x / .2214) ** 2 - ((e.y - .605) / .1886) ** 2)) + .001)) for e in eye], .0052, "ink", 5, _smooth=True)
        for k in range(3):
            a = V((s * .128, .572 - .018 * k, .154 - .006 * k))
            p.tube([a, a + V((s * .085, .014 - .020 * k, .010))], .0028, "ink", 4)
    p.ball(.013, (0, .590, .2015), "china", (1.3, .9, .8), 10, colour="#c8473c")
    for s in (-1, 1):
        p.curve([(0, .578, .2005), (s * .010, .563, .1995), (s * .028, .562, .1960), (s * .038, .572, .1935)], .0040, "ink", 5, steps=3)
    p.lathe([(.140, -.019), (.166, -.017), (.173, -.010), (.173, .010), (.166, .017), (.140, .019)], (0, .452, 0), "china", 28, caps=False, colour="#b8392f", scale=(1, 1, .92))
    p.ball(.036, (0, .425, .160), "brass", seg=14)
    p.tube([(-.026, .417, .1905), (.026, .417, .1905)], .003, "ink", 4)
    # One paw up, for luck; the other holds a coin.
    p.curve([(.175, .34, .02), (.246, .42, .05), (.262, .56, .075), (.244, .70, .095)], [.060, .058, .052, .050], "china", 14, steps=5, ends="round", colour=WHITE)
    p.ball(.060, (.241, .728, .100), "china", (1, 1.05, .92), 14, colour=WHITE)
    p.curve([(-.170, .34, .05), (-.190, .27, .13), (-.110, .235, .200)], [.056, .052, .044], "china", 12, steps=5, ends="round", colour=WHITE)
    p.lathe([(.085, 0), (.092, .006), (.092, .016), (.084, .021), (.076, .017), (0, .017)], (-.02, .205, .208), "brass", 26, (86, 0, 0), scale=(1, 1, 1.35))
    p.curve([(.12, .06, -.17), (.24, .075, -.17), (.27, .12, -.06)], [.034, .034, .028], "china", 10, steps=4, ends="round", colour="#c98a48")
    p.ball(.080, (-.105, .66, -.085), "china", (1, .72, 1), 14, colour="#c98a48")
    p.ball(.075, (.10, .18, -.135), "china", (1.1, 1.3, .8), 14, colour="#3a3230")


def lucky_bits(p):
    p.ball(.150, (.36, .118, -.18), "china", (1.08, .78, .92), 18, (0, 30, 70), colour=WHITE)
    p.lathe([(.060, 0), (.044, .06), (0, .12)], (.45, .08, -.02), "china", 12, (70, 30, 0), colour=WHITE, scale=(1, 1, .6))
    p.lathe([(.092, .003), (.092, .017), (0, .018)], (-.42, .001, .30), "brass", 24, caps=False)
    p.ball(.036, (.05, .036, .52), "brass", seg=12)
    p.curve([(-.30, .055, -.36), (-.18, .055, -.42), (-.05, .052, -.40)], [.052, .055, .048], "china", 12, steps=4, ends="round", colour=WHITE)


bits = broken("lucky_bits", on_case(.40, 1.25), "china", WHITE, 25, .55, [(.228, .02), (.232, .10), (.215, .24), (.180, .37), (.150, .44)], 14, lucky_bits)
lucky(push("lucky_cat", on_case(.36, .44), "The other cat", "china", bits, .6, byaw - 16, sounds=("plate_1",)))

# A candle in a jar, and the match it was lit with, which is still going.
cj = on_case(-1.22, -.34)
jar = r.part("candle_jar", tuple(cj), lm=0, loose=True, touch=dict(sounds=["tink_0"], volume=.3))
jar.lathe([(0, 0), (.165, 0), (.180, .014), (.186, .10), (.186, .40), (.180, .408), (.172, .40), (.172, .03), (0, .024)], (0, 0, 0), "tumbler", 30)
jar.lathe([(.168, .030), (.168, .235), (.150, .232), (.07, .218), (0, .214)], (0, 0, 0), "china", 26, caps=False, colour="#efe2c4")
jar.curve([(0, .212, 0), (.004, .245, .002), (.012, .272, .003)], .0075, "ink", 7, steps=3)
r.spot("flame", (cj.x + .012, cj.y + .262, cj.z), name="candle", size=[.07, .17, .07], relights=60, light=dict(colour="#ffb55e", power=1.0, reach=3.4, bulb=.06))
mq = on_case(-.22, -.26)
r.part("saucer", tuple(on_case(-.22, -.26)), lm=0, loose=True).lathe([(0, 0), (.11, 0), (.12, .006), (.215, .040), (.222, .047), (.212, .047), (.12, .018), (0, .016)], (0, 0, 0), "china", 30, colour="#5f8791")
ma = r.part("match", (mq.x, mq.y + .046, mq.z), (0, byaw + 62, 4), turned=True, loose=True, grab=dict(name="A match, still going", mass=.05, tags_out=["Fire", "Hot"], tip=[.20, .002, 0], radius=.05, sounds=["wood_0"], volume=.2, home_after=60))
ma.box((.42, .021, .021), (0, 0, 0), "plank", bevel=.0025, colour="#f0d9ac")
ma.box((.09, .029, .029), (.172, 0, 0), "char", bevel=.003, taper=.97)
ma.ball(.023, (.212, 0, 0), "ember", (1.35, 1, 1), 12, rough=.15)

# -- supper ---------------------------------------------------------------------------------------------------------------------
MX, MZ, MY = -2.84, .80, 4.0
mm_ = place((MX, 0, MZ), (0, MY, 0))
fish = through([(-.98, .02, 0), (-.60, .44, 0), (.02, .53, 0), (.55, .30, 0), (.74, .15, 0), (1.02, .42, 0), (.95, .02, 0), (1.03, -.40, 0), (.74, -.13, 0), (.55, -.29, 0), (.02, -.52, 0), (-.60, -.42, 0), (-.98, .02, 0)], 0, 4)[0][:-1]
ms = r.part("place_mat", (MX, 0, MZ), (0, MY, 0), lm=.7)
ms.prism([(q.x, q.y) for q in fish], .018, (0, .002, 0), "buckram", bevel=.006, colour="#5f8791")
ms.tube([(q.x * .93 - .01, .0205, q.y * .90) for q in [*fish, fish[0]]], .008, "yarn", 5, colour="#eadfc8", _smooth=True)
BOWL = [(0, .012), (.20, .012), (.21, 0), (.330, 0), (.345, .012), (.318, .10), (.292, .20), (.296, .228), (.284, .238), (.270, .228), (.262, .19), (.235, .085), (.16, .052), (0, .048)]
fb, wb = mm_ @ V((-.36, .021, .0)), mm_ @ V((.36, .021, .02))
b1 = r.part("food_bowl", tuple(fb), lm=0, touch=dict(sounds=["plate_0", "plate_1"], volume=.35))
b1.lathe(BOWL, (0, 0, 0), "china", 40, colour="#c98a48")
b1.lathe([(.262, .150), (.18, .185), (.08, .200), (0, .203)], (0, 0, 0), "biscuit", 24, caps=False, colour="#8a5a34")
own = random.Random(4)


def kibble(p, at, kind, rot, k=1.0):
    c = mix("#a8683a", "#7c4826", own.random())
    if kind == 0:                           # a ring
        p.lathe([(.034 * k + .014 * k * cos(t), .014 * k * sin(t)) for t in (tau * j / 4 for j in range(5))], at, "biscuit", 8, rot, caps=False, colour=c)
    elif kind == 1:                         # a fish
        o = [(-.045, .0), (-.018, .022), (.016, .014), (.027, .009), (.046, .022), (.046, -.022), (.027, -.009), (.016, -.014), (-.018, -.022)]
        p.prism([(a * k, b * k) for a, b in o], .020 * k, at, "biscuit", rot, bevel=.004 * k, colour=mix(c, "#b85a3a", .4))
    else:                                   # and a cross, which nobody likes
        o = [(-.012, -.036), (.012, -.036), (.012, -.012), (.036, -.012), (.036, .012), (.012, .012), (.012, .036), (-.012, .036), (-.012, .012), (-.036, .012), (-.036, -.012), (-.012, -.012)]
        p.prism([(a * k, b * k) for a, b in o], .020 * k, at, "biscuit", rot, bevel=.004 * k, colour=mix(c, "#6f7c3a", .4))


for i in range(46):
    a, q = i * 2.4, .232 * math.sqrt((i + .5) / 46)
    kibble(b1, (cos(a) * q, .203 - .85 * q * q + own.uniform(-.004, .014), sin(a) * q), i % 3, (own.uniform(-38, 38), own.uniform(0, 360), own.uniform(-38, 38)))
for i, (a, q) in enumerate(((2.1, .46), (2.9, .52), (4.3, .47))):   # a few that got away
    kibble(ms, mm_.inverted() @ (fb + V((cos(a) * q, .003 if i else .004, sin(a) * q))), i, (0, own.uniform(0, 360), 0))
for i in range(3):
    a = 1.3 + i * 2.1
    e = r.part("biscuit", (fb.x + cos(a) * .10, fb.y + .235, fb.z + sin(a) * .10), edible=dict(name="A biscuit", returns=40, crumbcolour="#a8683a"), loose=True)
    kibble(e, (0, -.008, 0), i, (0, 40 * i, 0), 1.35)
b2 = r.part("water_bowl", tuple(wb), lm=0, touch=dict(sounds=["plate_1"], volume=.35))
b2.lathe(BOWL, (0, 0, 0), "china", 40, colour="#c98a48")
for bb_ in (b1, b2):                       # a fishbone, for whoever cannot smell
    o = [(-.10, 0), (.07, 0)]
    for line in ([(-.075, .105, .3155), (.07, .105, .3155)], *([(-.03 + .032 * k, .105 + s * .030, .3135 - s * .006), (-.015 + .032 * k, .105, .3165)] for k in range(3) for s in (-1, 1)), [(.07, .105, .3155), (.10, .130, .302)], [(.07, .105, .3155), (.10, .080, .311)]):
        a0 = math.pi + math.radians(MY)
        into(bb_, Matrix.Rotation(a0, 4, "Y"), lambda line=line: bb_.tube(line, .0055, "china", 5, colour="#f4ead2", ends="round"))
    into(bb_, Matrix.Rotation(math.pi + math.radians(MY), 4, "Y"), lambda: bb_.ball(.024, (-.092, .105, .3125), "china", (1.2, 1, .35), 12, colour="#f4ead2"))
r.part("bowl_water", (wb.x, wb.y + .170, wb.z), loose=True, water=dict(deep=.1, sounds=["drip_0", "drip_1", "splash_0"], volume=.35), freeze=dict(ice="bowl_ice", thaws=120)).lathe([(.2585, 0), (.15, .0004), (0, .0006)], (0, 0, 0), "water_clear", 36, caps=False)
ic = r.part("bowl_ice", (wb.x, wb.y + .172, wb.z), loose=True, solid=True, lm=0)
ic.lathe([(.258, 0), (.24, .010), (.12, .018), (0, .020)], (0, 0, 0), "ice", 36, caps=False, colour="#e4f3f8")
for k in range(5):
    a = k * 1.3
    ic.tube([(cos(a) * .02, .021, sin(a) * .02), (cos(a + .2) * .12, .0195, sin(a + .2) * .12), (cos(a - .1) * .21, .0145, sin(a - .1) * .21)], .0022, "china", 4, colour="#ffffff")
sc_ = lambda q: r.collider((.60, .22, .60), (q.x, .13, q.z), (0, 20, 0))
sc_(fb), sc_(wb)

# -- toys, where they were left --------------------------------------------------------------------------------------------------
def at_rug(x, z, y=0.0):
    return tuple(rm @ V((x, RT + y, z)))


YB_ = at_rug(-1.55, -1.45, .205)
ya = r.part("yarn_ball", YB_, grab=dict(name="Yarn", free=True, mass=.3, sounds=["cloth_0", "cloth_1"], volume=.4, home_after=300), loose=True, smooth_angle=80)
ya.ball(.183, (0, 0, 0), "yarn", seg=16, colour="#a8483a")
own = random.Random(31)
for k in range(20):                     # wound every way there is, a few turns at a time
    if k % 4 == 0:
        ax1 = V((own.gauss(0, 1), own.gauss(0, 1), own.gauss(0, 1))).normalized()
        ax2 = ax1.cross(V((own.gauss(0, 1), own.gauss(0, 1), own.gauss(0, 1)))).normalized()
        ax3 = ax1.cross(ax2)
    off = (k % 4 - 1.5) * .046
    g = math.sqrt(.193 ** 2 - off ** 2)
    ya.tube([ax3 * off + ax1 * (cos(t) * g) + ax2 * (sin(t) * g) for t in (tau * i / 20 for i in range(21))], .0165, "yarn", 5, _smooth=True, colour=mix("#c25a44", "#9c3f33", own.random()))
tl = r.part("yarn_tail", loose=True, lm=0)      # and how it got there
line = [V(YB_) + V(q) for q in ((.10, -.186, -.12), (.42, -.190, -.10), (.70, -.190, .16), (.46, -.190, .42), (.20, -.190, .22), (.52, -.150, -.02), (.95, -.190, -.22), (1.45, -.190, -.02), (1.72, -.190, .34), (1.60, -.190, .62))]
tl.curve(line, .0135, "yarn", 6, steps=7, colour="#b8503e")

ji = r.part("jingle_ball", at_rug(-.55, -2.10, .125), grab=dict(name="Jingle ball", free=True, mass=.12, sounds=["CatTower/jingle"], volume=.5, home_after=240), loose=True, smooth_angle=60)
for k in range(10):                     # a cage of slats, with the bell loose inside
    a = tau * k / 10
    ji.tube([(cos(a) * sin(b) * .118, cos(b) * .118, sin(a) * sin(b) * .118) for b in (math.radians(16 + 148 * i / 8) for i in range(9))], .0125, "plastic", 6, colour="#e0a63a" if k % 2 else "#d8604a", _smooth=True)
for s in (-1, 1):
    ji.lathe([(0, .122), (.030, .119), (.044, .110), (.040, .100), (0, .104)][::-s], (0, 0, 0), "plastic", 18, (90 - 90 * s, 0, 0), caps=False, colour="#e0a63a")
ji.lathe([(.119, -.013), (.127, -.006), (.127, .006), (.119, .013), (.110, 0), (.119, -.013)], (0, 0, 0), "plastic", 26, caps=False, colour="#e0a63a")
ji.ball(.052, (.028, -.050, .010), "brass", seg=14)

MO = at_rug(1.02, -.30, .105)
mo = r.part("felt_mouse", MO, (0, 128, 0), turned=True, grab=dict(name="Mouse", free=True, mass=.15, sounds=["squeak"], volume=.35, home_after=240), loose=True, smooth_angle=80)
GREY = "#8c9299"
prof_ = through([(-.205, .010, .012), (-.180, .070, .066), (-.10, .108, .100), (.0, .112, .100), (.10, .082, .076), (.17, .046, .044), (.214, .012, .012)], 0, 3)[0]
skin(mo, [[(cos(t) * q.y, (sin(t) if sin(t) > 0 else sin(t) * .92) * q.z + .0, q.x) for t in (tau * i / 18 for i in range(18))] for q in prof_], "felt", colour=lambda co: mix(GREY, "#d9cfc0", max(0, min(1, (-co.y - .03) * 14))))
mo.tube([(0, sin(t) * .1, cos(t) * .2) for t in (math.radians(12 + 152 * i / 12) for i in range(13))], .0045, "yarn", 4, colour="#e8e0cf")
for s in (-1, 1):
    mo.lathe([(.0, .008), (.040, .010), (.056, .004), (.058, -.004), (.050, -.010), (0, -.008)][::-1], (s * .070, .098, .068), "felt", 16, (58, s * 24, 0), caps=False, colour="#d89a94", scale=(1, 1, 1))
    mo.ball(.012, (s * .042, .038, .152), "ink", seg=8)
    for k in range(2):
        a = V((s * .018, .004 + .012 * k, .200))
        mo.tube([a, a + V((s * .10, .014 + .020 * k, -.012))], .0022, "yarn", 4, colour="#e8e0cf")
mo.ball(.016, (0, .002, .214), "felt", seg=8, colour="#c2605a")
mo.curve([(0, .010, -.196), (.006, -.022, -.235), (.02, -.075, -.29), (-.05, -.088, -.36), (.04, -.088, -.47), (.10, -.088, -.52)], [.015, .013, .010, .009, .008, .006], "yarn", 6, steps=4, colour="#c98a84")

wa = r.part("feather_wand", at_rug(-.55, .75, .030), (0, 62, 0), turned=True, grab=dict(name="Feathers on a stick", mass=.1, sounds=["rustle_0", "CatTower/jingle"], volume=.35, home_after=240, tags_out=["Wind"], tip=[0, .02, 1.15], radius=.16), loose=True)
wa.lathe([(.014, 0), (.024, .008), (.026, .05), (.024, .28), (.019, .30), (.0175, .32), (.0125, 1.12), (0, 1.125)], (0, 0, -.14), "plank", 12, (90, 0, 0), colour="#e2bd84")
for k in range(5):
    wa.tube([(cos(t) * .0265, sin(t) * .0265, .02 + k * .028) for t in (tau * i / 12 for i in range(13))], .004, "yarn", 4, colour=TEAL, _smooth=True)
wa.lathe([(.020, 0), (.030, .012), (.030, .05), (.020, .062)], (0, 0, .93), "brass", 12, (90, 0, 0))
for k, (c, c2) in enumerate(((OCHRE, "#8b5e24"), (TEAL, "#17343b"), ("#f0e7d4", "#c08d5c"), (BRICK, "#4e241a"), ("#86a99f", "#33616a"))):
    a = (k - 2) * .34
    feather(wa, (sin(a) * .015, .004 + .006 * k, .98), (sin(a), .06 + .05 * (k % 3), cos(a)), .44 + .06 * (k % 2), c, c2, .06, .14, V((0, 1, 0)))

# The red dot. It cannot be caught.
pn = on_case(-1.62, .30)
lp = r.part("laser_pen", (pn.x, pn.y + .036, pn.z), (0, byaw - 108, 0), turned=True, loose=True, toggle=dict(shows=["laser_dot"], on=True, everyone=True, text="The red dot"))
lp.lathe([(.016, 0), (.028, .010), (.034, .03), (.034, .42), (.031, .43), (.031, .445), (.035, .455), (.035, .60), (.028, .615), (0, .615)], (0, 0, -.30), "plastic", 18, (90, 0, 0), colour="#2b3036")
lp.lathe([(.020, 0), (.020, .010), (.014, .013), (0, .013)], (0, .033, -.12), "plastic", 14, colour="#c8473c")
lp.lathe([(.0352, 0), (.0365, .005), (.0365, .035), (.0352, .04)], (0, 0, .165), "brass_dull", 18, (90, 0, 0), caps=False)
lp.ball(.012, (0, 0, -.300), "laser", seg=10)
r.part("laser_dot", at_rug(-.80, .10, .008), idle=dict(bob=[1.25, 0, 1.05], period=9), loose=True, thin=True, lm=0).lathe([(.034, 0), (.026, .0015), (0, .002)], (0, 0, 0), "laser", 18, caps=False)

# -- light to switch ---------------------------------------------------------------------------------------------------------------
LX, LZ = -5.02, .98
ls = r.part("lamp_shade", (LX, 0, LZ), lm=.3, loose=True, thin=True)
ls.ball(.02, (0, 6.52, 0), "bulb_warm", seg=6)        # first, so that the two parts agree which of their materials glows
big(ls, (0, 0, 0), 20, lambda: f.standing_lamp(ls, (0, 0, 0), 1.52, .205, "blind", "brass_dull", "bulb_warm"), uv=1.5)
r.collider((.34, 6, .34), (LX, 3, LZ), (0, 20, 0))
r.collider((1.1, .16, 1.1), (LX, .08, LZ), (0, 20, 0))
px, pz = LX + .46, LZ + .42
pu = r.part("lamp_pull", (px, 6.02, pz), loose=True, thin=True, turned=True, swing=dict(sounds=["tink_0"], volume=.3, stiffness=10, damping=.7, push=9, limit=16, size=[.5, .7, .5], at_local=[0, -4.55, 0]),
            lamp=dict(bulb="bulb_warm", also=["lamp_shade"], size=[.34, .5, .34], at_local=[0, -4.55, 0], light=dict(colour="#ffcf94", power=3.2, reach=9, at=[-.46, .25, -.42], bulb=.4)))
pu.ball(.018, (0, -4.80, 0), "bulb_warm", seg=8)
for k in range(76):
    pu.ball(.0135, (0, .10 - .0605 * k, 0), "brass_dull", seg=5)
pu.lathe([(.012, 0), (.030, -.02), (.052, -.075), (.060, -.13), (.052, -.18), (.030, -.215), (0, -.225)][::-1], (0, -4.49, 0), "walnut", 16, caps=False)
r.light((LX, 6.1, LZ), "#ffcf94", 1.1, 9, bulb=.4)


def socket(p, i, s, y, yaw_extra=0):
    """A double one, with three holes to each, as they are here."""
    q, yy = on(i, s, y, 0)
    m = place(q, (0, yy, 0))
    W_, H_ = 14.6 * cm, 8.6 * cm
    into(p, m, lambda: p.box((W_, H_, .040), (0, 0, .018), "plastic", bevel=.012, segments=2, colour="#f1ece0"))
    for sx in (-1, 1):
        x = sx * W_ * .23
        into(p, m, lambda: p.box((.036, .070, .004), (x, .040, .0395), "ink", bevel=0))
        for g in (-1, 1):
            into(p, m, lambda: p.box((.060, .030, .004), (x + g * .052, -.055, .0395), "ink", bevel=0))
        into(p, m, lambda: p.box((.058, .10, .016), (sx * .035, .105, .042), "plastic", (4 * sx, 0, 0), bevel=.004, colour="#e4ddcc"))
        into(p, m, lambda: p.lathe([(.017, 0), (.014, .004), (0, .005)], (sx * W_ * .41, 0, .038), "steel", 10, (90, 0, 0), caps=False))
    return m, W_


sk = r.part("sockets", lm=.4)
m1, w_ = socket(sk, LEFTOF, 1.95, 1.28)          # one has the lamp in it
into(sk, m1, lambda: sk.box((.215, .235, .10), (-w_ * .23, -.02, .085), "plastic", bevel=.028, segments=2, colour="#2b3036"))
q = m1 @ V((-w_ * .23, -.13, .09))
sk.curve([tuple(q), (q.x - .01, .86, q.z + .02), (q.x - .06, .30, q.z + .10), (q.x - .22, .022, q.z + .28), (q.x - .62, .020, q.z + .52), (LX + .80, .020, LZ - .30), (LX + .50, .034, LZ - .06)], .018, "plastic", 7, steps=6, colour="#2b3036")
m2, _ = socket(sk, RIGHTOF, 2.05, 1.30)          # and the other has the moon
q = m2 @ V((w_ * .23, -.01, .045))
nl = r.part("night_light", tuple(q), (0, along(*wall(RIGHTOF), 0)[2], 0), turned=True, loose=True, lamp=dict(bulb="night_shade", light=dict(colour="#ffc387", power=.7, reach=3.4, at=[0, .10, .30], bulb=.08)))
moon = [(cos(t) * .20, sin(t) * .20) for t in (math.radians(70.1 + 237.1 * i / 22) for i in range(23))]
bite = [(.105 + cos(t) * .176, .016 + sin(t) * .176) for t in (math.radians(275.2 - 173.1 * i / 18) for i in range(1, 18))]
nl.prism([(a, b) for a, b in moon + bite], .060, (.015, .10, .135), "night_shade", (90, 0, 0), bevel=.016)
nl.box((.20, .21, .075), (0, -.01, .035), "plastic", bevel=.022, segments=2, colour="#f1ece0")
r.light(tuple(m2 @ V((w_ * .23, .1, .5))), "#ffc387", .30, 3.0, bulb=.10)
sw, yy = on(RIGHTOF, 1.02, 5.75, 0)              # too high for anybody here
sk.box((8.6 * cm, 8.6 * cm, .040), tuple(place(sw, (0, yy, 0)) @ V((0, 0, .018))), "plastic", (0, yy, 0), bevel=.012, segments=2, colour="#f1ece0")
sk.box((.10, .165, .022), tuple(place(sw, (0, yy, 0)) @ V((0, 0, .042))), "plastic", (5, yy, 0), bevel=.006, colour="#e4ddcc")

# -- the walls, for looking at from below ------------------------------------------------------------------------------------------
pc = r.part("pictures", lm=.9)


def hang(i, s, y, size, left, tilt_):
    q, yaw = on(i, s, y, .012)
    n = len(pc.bm.faces)
    big(pc, q, yaw, lambda: f.picture(pc, (0, 0, 0), (size[0] / K, size[1] / K), "wall_art", "brass_dull" if left else "walnut", 0, .035, .10, tilt_, "trim_cream"), uv=1)
    pc.bm.faces.ensure_lookup_table()
    for g in pc.bm.faces[n:]:
        if pc.slots[g.material_index] == "wall_art":
            us = [l[pc.uv].uv.copy() for l in g.loops]
            lo, hi = min(a.x for a in us), max(a.x for a in us)
            for l, a in zip(g.loops, us):
                l[pc.uv].uv = ((0 if left else .5) + .5 * (a.x - lo) / (hi - lo), a.y)
    m = place(q, (0, yaw, 0)) @ place((0, 0, 0), (0, 0, tilt_))
    hook = V(on(i, s, 0, .10)[0])
    hook.y = rail_y(hook.x, hook.z) + .20
    for sx in (-1, 1):
        a = m @ V((sx * size[0] * .36, size[1] / 2 + .30, .06))
        pc.tube([tuple(a), tuple(hook)], .008, "brass_dull", 5)
    pc.lathe([(.035, 0), (.045, .012), (.02, .03), (0, .034)], tuple(hook - V((0, 0, 0))), "brass_dull", 12, (90, yaw, 0), caps=False)


hang(LEFT, SS + .55, 5.55, (2.16, 2.70), True, 1.6)
hang(RIGHTOF, 2.55, 4.75, (1.92, 2.40), False, -1.2)

# A clock. It says when supper is.
ck, cy = on(RIGHT, 5.0, 5.35, .004)
CR = .80
cl = r.part("clock", ck, (0, cy, 0), turned=True, lm=.4, clock=dict(hour="clock_hour", minute="clock_minute", second="clock_second"))
cl.lathe([(CR, 0), (CR + .035, .03), (CR + .04, .10), (CR + .01, .155), (CR - .04, .165), (CR - .075, .13), (CR - .08, .06), (0, .058)], (0, 0, 0), "walnut", 56, (90, 0, 0), caps=False)
cl.lathe([(CR - .078, .0), (0, .0)], (0, 0, .064), "trim_cream", 48, (90, 0, 0), caps=False)
for k in range(60):
    a, five = tau * k / 60, k % 5 == 0
    if five:                             # a fish at every hour
        m = place((sin(a) * .60, cos(a) * .60, .0665), (0, 0, 0)) @ Matrix.Rotation(-a, 4, "Z")
        w = 1.25 if k % 15 == 0 else 1
        into(cl, m, lambda: cl.plate([(0, .068 * w), (-.030 * w, .030 * w), (-.022 * w, -.018 * w), (-.008 * w, -.040 * w), (-.030 * w, -.072 * w), (.030 * w, -.072 * w), (.008 * w, -.040 * w), (.022 * w, -.018 * w), (.030 * w, .030 * w)], .004, (0, 0, 0), "plastic", colour="#33616a" if k % 15 else "#a8483a"))
    else:
        cl.lathe([(.0085, 0), (.007, .003), (0, .0032)], (sin(a) * .655, cos(a) * .655, .0665), "plastic", 6, (90, 0, 0), caps=False, colour="#4a4038")
cl.lathe([(CR - .076, 0), (0, .02)], (0, 0, .135), "pane", 40, (90, 0, 0), caps=False)
for name, long, wide, z, c in (("clock_hour", .37, .036, .076, "ink"), ("clock_minute", .56, .026, .086, "ink"), ("clock_second", .60, .009, .096, "brass")):
    hn = r.part(name, tuple(place(ck, (0, cy, 0)) @ V((0, 0, z))), (0, cy, 0), turned=True, loose=True, parent=cl)
    hn.plate([(-wide * .5, -.10), (wide * .5, -.10), (wide, long * .55), (0, long), (-wide, long * .55)], .005, (0, 0, 0), c)
    hn.lathe([(.040 - z * .1, 0), (.036 - z * .1, .011), (0, .012)], (0, 0, -.0035), c, 16, (90, 0, 0), caps=False)

# A shelf with a plant that has come most of the way down to be chewed.
sq, sy = on(BACK, 6.70, 5.10, 0)
hm = place(sq, (0, sy, 0))
sh_ = r.part("shelf", lm=.4)
into(sh_, hm, lambda: sh_.prism([(-.98, .002), (.98, .002), (.98, .78), (.90, .86), (-.90, .86), (-.98, .78)], .095, (0, 0, 0), "walnut", bevel=.016))
for x in (-.62, .62):
    into(sh_, hm, lambda: sh_.sweep([(-.030, -.020), (.030, -.020), (.030, .020), (-.030, .020)], [(x, -.55, .025), (x, -.30, .07), (x, -.13, .26), (x, -.055, .60)], "walnut"))
into(sh_, hm, lambda: sh_.lathe([(.17, 0), (.20, .012), (.265, .30), (.285, .31), (.290, .42), (.268, .42), (.262, .36), (0, .355)], (-.10, .096, .44), "china", 30, caps=False, colour="#d8b45a"))
into(sh_, hm, lambda: sh_.lathe([(.264, .37), (0, .385)], (-.10, .096, .44), "soil", 18, caps=False, wobble=.05))
for x, z, tall, wide, c, t in ((.52, .44, .60, .13, "#8e3b36", -3), (.70, .45, .54, .11, "#2f5d73", 9)):     # two books that lean on nothing much
    into(sh_, hm @ place((x, .097, z), (0, 0, t)), lambda: sh_.box((wide, tall, .42), (0, tall / 2, 0), "buckram", bevel=.010, colour=c))
    into(sh_, hm @ place((x, .097, z), (0, 0, t)), lambda: sh_.box((wide - .034, .004, .38), (0, tall + .001, .010), "page_edge", bevel=0))
iv = r.part("trailing_plant", tuple(hm @ V((-.10, .50, .44))), (0, sy, 0), lm=0, loose=True, thin=True, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35, burst="leaves", count=3, size=[1.6, 1.6, .9], at_local=[0, -2.2, .4], cooldown=.6))
own = random.Random(77)
heart = lambda v: (sin(math.pi * min(1, v * .86 + .14)) ** .62) * (1.12 - .35 * v)
for k, (dx, dz, low) in enumerate(((-.34, .20, 2.9), (-.18, .36, 1.9), (.02, .42, 3.4), (.20, .34, 2.3), (.36, .16, 1.3), (-.44, .02, 1.6))):
    line = through([(dx * .2, -.03, dz * .2), (dx * .7, .13, dz * .8), (dx * 1.05, -.05, dz * 1.12), (dx * 1.1 + own.uniform(-.06, .06), -low * .4, dz * 1.15), (dx * 1.15 + own.uniform(-.15, .15), -low * .75, dz * 1.1 + .02), (dx * 1.2 + own.uniform(-.2, .2), -low, dz * 1.2)], 0, 7)[0]
    iv.tube(line, .0095, "leafy", 5, _smooth=True, colour="#7f9a55")
    for j in range(3, len(line), 2):
        size = own.uniform(.17, .27) * (1.1 - .45 * j / len(line))
        flora.leaf(iv, tuple(line[j]), (own.uniform(18, 62), math.degrees(math.atan2(dx, dz)) + (70 if j % 4 == 1 else -70) + own.uniform(-25, 25), 0), size, size * .86, "leafy", mix("#3f7044", "#5d8d4c", own.random()), .28, .10, "#9fc06b", shape=heart, nu=2, nv=5)

# -- the garden, and who is in it ------------------------------------------------------------------------------------------------------
GR = -3.2
g_ = lambda x, y, z: tuple(wm @ V((x, GR + y, z)))
eye = tuple(wm @ V((2.5, 2.2, 4)))
fa = horizon.Far(r, "garden", horizon.linear("#dfe0cd"), 1.1, 5)
rows_ = [-.6, -3, -7, -12, -18, -24, -30]
for i in range(26):                      # mown in stripes, last weekend
    x0, x1 = -32 + i * 2.6, -32 + (i + 1) * 2.6
    c = "#86a95a" if i % 2 else "#769b4e"
    fa.strip([[g_(x0 + 2.5, 0, z), g_(x1 + 2.5, 0, z)] for z in rows_], [[horizon.blend(c, "#c9cf9a", .10 + .012 * -z)] * 2 for z in rows_])
own = random.Random(14)
x = -28.3
while x < 35:                           # a fence, eight of us high
    wide, top = own.uniform(.55, .66), 7.35 + .25 * sin(x * .4) + own.uniform(-.06, .06)
    c = horizon.blend("#a98a66", "#8b7458", own.random())
    lo_ = horizon.blend(c, "#4f4a35", .45)
    fa.add([g_(x, -.1, -29.5), g_(x + wide - .05, -.1, -29.5), g_(x + wide - .05, top - .12, -29.5), g_(x + wide / 2, top + .10, -29.5), g_(x, top - .12, -29.5)], [lo_, lo_, c, c, c], [(0, 1, 2, 3, 4)])
    x += wide
fa.add([g_(-28.4, 0, -29.7), g_(35.4, 0, -29.7), g_(35.4, 7, -29.7), g_(-28.4, 7, -29.7)], ["#4a4133"] * 4, [(0, 1, 2, 3)])
for x, s in ((-28.2, -.2), (35.2, .2)):  # and down both sides, or it would stop at the corner of your eye
    z = -29.5
    while z < -1.2:
        wide, top = own.uniform(.80, .92), 7.35 + .2 * sin(z * .5) + own.uniform(-.06, .06)
        c = horizon.blend("#a08360", "#80694c", own.random())
        lo_ = horizon.blend(c, "#4f4a35", .45)
        fa.add([g_(x, -.1, z), g_(x, -.1, z + wide - .05), g_(x, top - .12, z + wide - .05), g_(x, top + .10, z + wide / 2), g_(x, top - .12, z)], [lo_, lo_, c, c, c], [(0, 1, 2, 3, 4)])
        z += wide
    fa.add([g_(x + s, 0, -29.7), g_(x + s, 0, -1), g_(x + s, 7, -1), g_(x + s, 7, -29.7)], ["#4a4133"] * 4, [(0, 1, 2, 3)])
for i in range(17):                      # a border in front of it
    x = -26 + i * 3.4 + own.uniform(-.8, .8)
    big_ = own.uniform(1.4, 2.5)
    fa.crown(g_(x, big_ * .62, -27.6 + own.uniform(-.7, .7)), eye, big_, "#3e5c33", own.choice(("#8fae58", "#a5b765", "#7da064", "#c0a9b8", "#c9b25c")), .85, 6, 7, .10)
# Next door's roof, their chimney, and trees after that.
for x, w_, top, d in ((-11, 8.2, 15.6, -39.5), (15.5, 7, 14.2, -39)):
    fa.add([g_(x - w_, 6, d), g_(x + w_, 6, d), g_(x + w_, 11, d), g_(x - w_, 11, d)], ["#c4a58a"] * 4, [(0, 1, 2, 3)])
    fa.add([g_(x - w_ - .7, 10.8, d + .2), g_(x + w_ + .7, 10.8, d + .2), g_(x + w_ * .62, top, d + .2), g_(x - w_ * .62, top, d + .2)], ["#96665a", "#96665a", "#b98c79", "#b98c79"], [(0, 1, 2, 3)])
    cx = x + w_ * .40
    fa.add([g_(cx - .9, top - 1.2, d + .4), g_(cx + .9, top - 1.2, d + .4), g_(cx + .9, top + 2.2, d + .4), g_(cx - .9, top + 2.2, d + .4)], ["#a87a68"] * 4, [(0, 1, 2, 3)])
    for k in (-.45, .45):
        fa.add([g_(cx + k - .24, top + 2.2, d + .5), g_(cx + k + .24, top + 2.2, d + .5), g_(cx + k + .19, top + 3.1, d + .5), g_(cx + k - .19, top + 3.1, d + .5)], ["#c78f6d"] * 4, [(0, 1, 2, 3)])
    for sx in (-.5, .1):
        fa.add([g_(x + w_ * sx - 1, 7.2, d + .1), g_(x + w_ * sx + 1, 7.2, d + .1), g_(x + w_ * sx + 1, 9.9, d + .1), g_(x + w_ * sx - 1, 9.9, d + .1)], ["#7f98a4"] * 4, [(0, 1, 2, 3)])
for x, y, rad, d in ((2.5, 11.6, 4.8, -36), (-24, 10, 4.8, -34), (27, 10.5, 5.0, -33), (6.6, 9.0, 3.6, -35)):
    fa.crown(g_(x, y, d), eye, rad, "#4f6d44", "#a9bd74", .95, 9, 8, .28)
fa.done()

# Nearer: a branch with this year's leaves, and on it a cage of peanuts.
FX, FY, FZ = 3.95, 3.85, -1.75
br = r.part("branch", loose=True, thin=True, lm=0)
limb = through([(7.4, 6.9, -2.9), (6.0, 6.55, -2.3), (4.9, 6.30, -1.95), (FX, 6.05, FZ), (2.9, 6.20, -1.6), (1.9, 6.02, -1.8)], 0, 4)[0]
br.tube([tuple(wm @ q) for q in limb], [.115 - .095 * i / (len(limb) - 1) for i in range(len(limb))], "bark", 9, _smooth=True)
twigs = [limb]
own = random.Random(9)
for i in range(4, len(limb) - 1, 3):
    a = limb[i]
    d = V((own.uniform(-.7, .1), own.uniform(-.5, .6), own.uniform(-.4, .5)))
    tw_ = through([tuple(a), tuple(a + d * .5 + V((0, .05, 0))), tuple(a + d * 1.0)], 0, 4)[0]
    br.tube([tuple(wm @ q) for q in tw_], [.026 - .018 * j / (len(tw_) - 1) for j in range(len(tw_))], "bark", 5, _smooth=True)
    twigs.append(tw_)
for tw_ in twigs:
    for j in range(2, len(tw_)):
        for s in (-1, 1):
            if own.random() < .16:
                continue
            q = wm @ tw_[j]
            size = own.uniform(.26, .42)
            flora.leaf(br, tuple(q), (own.uniform(-5, 48), wyaw + 180 + s * own.uniform(35, 100), own.uniform(-20, 20)), size, size * .52, "leafy", mix("#567f3a", "#7ea24a", own.random()), .20, .08, "#c3d67c", nu=2, nv=3)
fd = r.part("feeder", tuple(wm @ V((FX, FY, FZ))), (0, wyaw, 0), loose=True, lm=0, smooth_angle=50)
fd.tube([(0, 2.14, 0), (0, 1.12, 0)], .008, "steel", 5)
fd.lathe([(.05, .60), (.205, .56), (.215, .545), (.205, .53), (.17, .53)][::-1], (0, .36, 0), "copper", 24, caps=False)
fd.lathe([(.030, .59), (.018, .68), (.04, .74), (0, .78)], (0, .36, 0), "copper", 14, caps=False)
fd.lathe([(0, -.05), (.17, -.05), (.21, -.03), (.215, 0), (.17, .012), (0, .013)], (0, 0, 0), "copper", 24, caps=False)
fd.lathe([(.122, 0), (.122, .78), (0, .82)], (0, .01, 0), "biscuit", 14, caps=False, wobble=.05, colour="#8f6238")
for k in range(40):
    a, y = k * 2.4, .05 + .74 * (k + .5) / 40
    fd.ball(.028, (cos(a) * .124, y, sin(a) * .124), "biscuit", (1.2, 1.8, .8), 5, (own.uniform(-60, 60), math.degrees(-a), own.uniform(-70, 70)), colour=mix("#c08a52", "#e0b27c", own.random()))
for k in range(12):
    a = tau * k / 12
    fd.tube([(cos(a) * .160, .0, sin(a) * .160), (cos(a) * .160, .90, sin(a) * .160)], .0045, "steel", 4)
for k in range(9):
    fd.tube([(cos(t) * .1605, .05 + .1 * k, sin(t) * .1605) for t in (tau * i / 16 for i in range(17))], .0045, "steel", 4, _smooth=True)


def bird(p, seed):
    """A blue tit, looking along +z, its feet at the origin."""
    BLUE, YEL, OLIVE, INK_ = "#4a86bd", "#edcf52", "#7f9a5c", "#1d2738"
    line = through([(-.205, .150, .012), (-.17, .148, .045), (-.10, .140, .088), (-.02, .140, .112), (.06, .158, .112), (.125, .196, .096), (.175, .232, .084), (.218, .242, .066), (.246, .240, .034), (.256, .238, .006)], 0, 3)[0]

    def paint(co):
        if co.z > .118:
            if co.y > .272 - (co.z - .15) * .1:
                return BLUE if co.z < .238 else "#e9eef0"
            if co.y < .188:
                return INK_ if co.z > .15 else YEL
            return "#f2f3ee"
        if co.z > .098:
            return mix(INK_, BLUE, max(0, min(1, (co.y - .2) * 12)))
        return mix(YEL, OLIVE, max(0, min(1, (co.y - .155) * 30)))
    skin(p, [[(cos(t) * q.z * .96, q.y + sin(t) * q.z, q.x) for t in (tau * i / 16 for i in range(16))] for q in line], "feathers", colour=paint)
    for s in (-1, 1):
        # Eye, the dark stripe through it, a folded wing in three layers.
        p.tube([(s * (.0795 - .05 * ((z - .12) / .13) ** 2), .246, z) for z in (.125 + .115 * i / 6 for i in range(7))], .0085, "feathers", 5, colour=INK_)
        p.ball(.0125, (s * .073, .247, .194), "ink", seg=8)
        for k, (l, w, c, c2) in enumerate(((.30, .098, "#3f74a6", "#24405e"), (.19, .086, "#5b93c4", "#e8ecec"), (.12, .070, "#7f9a86", "#5b86a0"))):
            a = V((s * (.094 + .008 * k), .196 + .004 * k, .070))
            p.sheet(lambda u, v: a + V((s * (.012 * sin(math.pi * u) - .060 * v * v), (u - .5) * w * sin(math.pi * min(1, .20 + .80 * v)) ** .6 - .040 * v, -l * v)), 4, 5, "feathers", colour=lambda co, c=c, c2=c2, l=l: mix(c, c2, max(0, min(1, ((.070 - co.z) / l - .72) * 4))))
        p.tube([(s * .035, .062, .02), (s * .038, .016, .035), (s * .038, .006, .060)], .0052, "ink", 5)
        for g in (-.022, 0, .022):
            p.tube([(s * .038, .010, .034), (s * .038 + g, .002, .072)], .0038, "ink", 4)
    p.lathe([(.016, 0), (.010, .020), (0, .040)], (0, .238, .248), "ink", 8, (96, 0, 0), caps=False, scale=(1, 1, .8))
    for k in (-1, 0, 1):
        p.sheet(lambda u, v: V(((u - .5) * (.030 + .018 * v) + k * (.012 + .016 * v), .152 + .005 * abs(k) - .012 * v, -.180 - .19 * v)), 1, 2, "feathers", colour="#3a6a9a" if k else "#4a86bd")


for i, (at_, rot, idle) in enumerate((
        ((FX - .215, FY + .36, FZ + .03), (-68, wyaw + 90, 0), dict(rock=[7, 5, 0], period=1.3)),
        ((FX + .10, FY + .02, FZ + .215), (-8, wyaw + 212, 0), dict(rock=[9, 14, 0], period=1.9, offset=.4)),
        ((2.62, 6.225, -1.64), (-14, wyaw + 14, 0), dict(rock=[4, 22, 0], period=3.1, offset=.2)))):
    bird(r.part("blue_tit", tuple(wm @ V(at_)), rot, turned=True, loose=True, lm=0, idle=idle), i)
r.light(tuple(wm @ V((1.0, 6.4, .02))), "#ffe9c4", .8, 6, bulb=.3)

# The sun, where it can be seen to come in.
bm_ = r.part("sunbeam", loose=True, thin=True, lm=0)
for x in (WIDE * .27, WIDE * .73):
    a = wm @ V((x, 4.45, .10))
    into(bm_, basis(a, a + sun_way()) @ place((0, 0, 0), (90, 0, 0)), lambda: bm_.lathe([(1.02 + .10 * t, 6.4 * t) for t in (0, .1, .3, .6, 1)], (0, 0, 0), "shaft", 40, caps=False, scale=(1, 1, 1.45)))
r.spot("seat", tuple(wm @ V((3.42, SILL + .03, DEEP + OUT - .52))), (0, wyaw, 0), name="sill_seat", lie=True, text="Lie in the sun")

# Somebody came in by the flap with wet feet, and went to see about supper.
pw = r.part("paw_prints", lm=0, loose=True)
trail = through([(.10, 0, 1.75), (-.55, 0, 2.05), (-1.45, 0, 1.95), (-2.35, 0, 1.75)], 0, 9)[0]
for i in range(1, len(trail) - 1, 3):
    d = (trail[i + 1] - trail[i - 1]).normalized()
    m = basis(trail[i] + V((-d.z, 0, d.x)) * (.10 if (i // 3) % 2 else -.10) + V((0, .0035, 0)), trail[i] + V((-d.z, 0, d.x)) * (.10 if (i // 3) % 2 else -.10) + V((0, .0035, 0)) + d)
    c = mix("#5b4330", "#7d5b3d", i / len(trail))
    k = .85
    into(pw, m, lambda: pw.mesh([(cos(t) * .046 * k * (1 + .16 * cos(3 * t + 1.57)), 0, sin(t) * .040 * k) for t in (tau * j / 14 for j in range(14))], [tuple(range(14))[::-1]], "clay_print", closed=False, colour=c))
    for a in (-52, -18, 18, 52):
        tx, tz = sin(math.radians(a)) * .075 * k, cos(math.radians(a)) * .080 * k
        into(pw, m, lambda: pw.mesh([(tx + cos(t) * .017 * k, 0, tz + sin(t) * .023 * k) for t in (tau * j / 9 for j in range(9))], [tuple(range(9))[::-1]], "clay_print", closed=False, colour=c))

# On the landing, a small one: the size they really are.
pp = r.part("porch_post", (-1.38, 0, -.50), (0, 14, 0), porch=True, solid=True, touch=dict(sounds=["CatTower/scratch_0", "CatTower/scratch_1"], volume=.4, cooldown=.5, burst="dust", burstcolour="#e6c78d", count=2))
small = lambda y: place((0, y, 0), (0, 0, 0), 1 / K)
into(pp, small(.003), lambda: slab(pp, rect(-1.0, 1.0, -.92, .92), .19, .18, "pile", .20, colour=TEAL), uv=K)
into(pp, Matrix(), lambda: pp.lathe([(.047 * (1 + .012 * noise.noise(V((i, 2, 3)))), .545 * i / 10) for i in range(11)], (0, .035, 0), "sisal", 20, caps=False), uv=4)
into(pp, small(.565), lambda: slab(pp, [(cos(tau * i / 8) * .74, sin(tau * i / 8) * .74) for i in range(8)], .17, .17, "pile", .44, colour=CREAM), uv=K)
po_ = r.part("porch_pompom", tuple(place((-1.38, 0, -.50), (0, 14, 0)) @ V((.105, .572, -.085))), porch=True, loose=True, thin=True, swing=dict(sounds=["cloth_0", "CatTower/jingle"], volume=.35, stiffness=14, damping=.7, push=30, limit=50))
po_.tube([(0, 0, 0), (0, -.20, 0)], .0025, "yarn", 5, colour="#e9dfc8")
ball_of_hair(po_, (0, -.235, 0), .045, OCHRE, 700)

# -- light, air, and where people arrive ------------------------------------------------------------------------
way = sun_way()
centre = wm @ V((WIDE / 2, (SILL + HEAD) / 2, 0))
far = centre - way * 46
r.light(tuple(far), "#ffdca8", 9.5, 190, "spot", rot=(-math.degrees(math.asin(way.y)), math.degrees(math.atan2(way.x, way.z)), 0), angle=16, bulb=.45, look=330)
r.light(tuple(wm @ V((WIDE / 2, (SILL + HEAD) / 2 - .5, .12))), "#d3e4ee", 1.6, 17, "area", rot=(4, wyaw, 0), size=(WIDE - .6, HEAD - SILL - 1.8), look=12)
r.light((-.4, 7.4, 4.4), "#ffeacc", 2.5, 15, bulb=.8)
r.light((3.3, 5.4, 2.4), "#ffeed6", 1.5, 11, bulb=.7)
r.light((-3.0, 5.2, 10.4), "#ffe8c8", 1.3, 9, bulb=.6)
r.light((-2.4, 2.9, 1.5), "#ffe8c8", .55, 6, bulb=.5)

f.home_mat(r, (0, .004, 1.22), 0, "velvet_green", "brass_dull")
r.spawn((0, 0, 1.95))
r.spot("sound", tuple(wm @ V((WIDE / 2, 4.6, -.6))), name="garden", clip="CatTower/loop_birds", volume=.30, reach=17, near=3)
r.spot("sound", tuple(tm @ V((-.43, .75, -.4))), name="somebody asleep", clip="CatTower/loop_purr", volume=.42, reach=5, near=.8)
r.spot("sound", (BEDX, .5, BEDZ), name="somebody else asleep", clip="CatTower/loop_purr", volume=.30, reach=3.4, near=.6, pitch=.92)
r.spot("bits", (2.1, 2.6, 6.9), name="sunbeam", of="motes", size=[4.2, 4.2, 4.2], rate=16)
r.spot("probe", (.6, 2.3, 5.2), size=[13.4, 10.2, 13.6], centre=[0, 2.7, 1.5], resolution=256)
r.air(ambient="#c3bcab", bounds=((.6, 4.9, 6.6), (13.8, 10.4, 14.2)))
r.sky(58, "sky_morning", .75, (0, -6, 6), segments=32).rig["lm"] = .015
r.save()
