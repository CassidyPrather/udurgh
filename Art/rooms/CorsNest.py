"""Cor's room: a nest high in an old tree. Whoever lives here comes and goes by the balcony, and not on foot."""
import math
import pathlib
import random
import sys

import bmesh

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import crockery
import flora
import furniture as f
import horizon
from kit import Room, mix, place, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from shell import along, shell

r = Room("CorsNest", seed=21)
rng = r.random
leafy = r.mat("foliage", "#ffffff", tex="frond_cut", cutout=.42, gloss=.22, wrap=.8, sway=.07, twosided=True, relief=False)
SUN = Vector((-13, 8.6, 22.5)).normalized()  # which way it stands: it looks in under the eaves
r.mat("sky_canopy", shader="Sky", props={
    "_Top": "#5b98b4*1.0", "_Middle": "#aecdc0*1.1", "_Low": "#e0d9b0*0.95", "_Curve": 1.2, "_BakeBoost": 1.1,
    "_Clouds": "#fff8dc*1.0@0.6", "_CloudScale": 1.6, "_CloudSpeed": .012,
    "_Moon": "#fff0c8*0.45", "_MoonAt": [*SUN, .055]})  # the sun, that is: low, and somewhere behind the haze
r.mat("trunk", "#fff0d8", tex="bark", tile=1.7, gloss=.15, relief=1.4)
r.mat("twig", "#c79f74", tex="cedar", tile=.8, gloss=.15)
r.mat("twig_pale", "#f0cda0", tex="cedar", tile=.8, gloss=.2)
r.mat("boards_old", "#f2e4cc", tex="planks", tile=2.1, gloss=.22, relief=1.2)  # each board has its own colour
r.mat("plank", "#c39a6c", tex="planks", tile=1.4, gloss=.3)
r.mat("shingle", "#e2cda6", tex="planks_dark", tile=1.8, gloss=.12)
# Its own pictures: Art/rooms/CorsNest/make_textures.py
r.mat("old_oak", "#ffffff", tex="oak_big", tile=3.9, gloss=.12, relief=1.35)
r.mat("withy", "#ffffff", tex="withy", tile=.24, gloss=.16)
r.mat("laid", "#ffffff", tex="laid", tile=1, gloss=.08)
r.mat("textile", "#ffffff", tex="textiles_big", tile=1, gloss=.06, wrap=.6, relief=.8)
r.mat("plume", "#ffffff", tex="plumes_x", gloss=.32, wrap=.7, twosided=True, relief=False)
r.mat("spray", "#ffffff", tex="leafage_cut", cutout=.45, gloss=0, wrap=.8, sway=.05, twosided=True, relief=False)
r.mat("litter", "#ffffff", tex="litter_cut", cutout=.45, gloss=.2, wrap=.5, twosided=True, relief=False)
r.mat("ivy", "#ffffff", tex="litter_cut", cutout=.45, gloss=.3, wrap=.8, sway=.02, twosided=True, relief=False)
r.mat("far_spray", "#000000", tex="leafage_cut", cutout=.45, gloss=0, glow="#ffffff", power=1.7, twosided=True, relief=False)
r.mat("feather", "#ffffff", gloss=.35, wrap=.7, twosided=True)
r.mat("shell_egg", "#ffffff", tex="skim", tile=.3, gloss=.4, relief=.3)
r.mat("cloth_", "#ffffff", tex="cloth", tile=.5, gloss=.08, wrap=.7)
r.mat("green_paint", "#3c6b4c", tex="planks", tile=1.6, gloss=.35)
r.mat("map", tex="treemap_x", gloss=.12, twosided=True)
r.mat("book", (2.4, 2.4, 2.4), tex="cloth", tile=.13, gloss=.2)  # The cloth is a mid grey, and the books have colours of their own.
r.mat("paper", "#efe3c6", gloss=.1)
r.mat("rope", "#b7a27c", tex="cloth", tile=.2, gloss=.08)
r.mat("grip", "#7a4a30", tex="cloth", tile=.25, gloss=.35)
r.mat("blade", "#c8d0d6", metal=1, gloss=.82)
r.mat("amber_gem", "#d98a24", gloss=.9)
r.mat("green_gem", "#2f8a5a", gloss=.9)
r.mat("cherry", "#a3202a", gloss=.9)
r.mat("gourd", "#d98a35", tex="skim", tile=.8, gloss=.45, relief=.4)
r.mat("gourd_skin", "#ffffff", tex="skim", tile=.8, gloss=.5, relief=.4)
r.mat("gourd_in", "#f2c777", gloss=.2)
r.mat("heart", "#ffffff", gloss=.05, wrap=.8)
r.mat("moss_pad", "#ffffff", tex="moss", tile=.5, gloss=.04, wrap=.7, covers=True)  # it lies on the boards, and they are baked
r.mat("valley", "#76a052", tex="grass", tile=5, gloss=.05)
r.mat("amber_lamp", "#a87a3a", glow="#ffb35a", power=1.05)
TEX = dict(trunk="bark", twig="cedar", twig_pale="cedar", boards_old="planks", plank="planks", shingle="planks_dark", green_paint="planks")
# -- how things are put together here ---------------------------------------------------------------------------

wood = random.Random(77)
GRAIN = {"boards": "u", "planks_dark": "u"}
ROWS = {"boards": [(k + .5) / 8 for k in range(8)], "planks": [.09, .237, .38, .53, .67, .81, .95], "planks_dark": [.05, .17, .32, .44, .56, .67, .78, .89]}


def euler(m):
    if abs(m[1][2]) > .99999:  # straight up or down, where two of the three turns are one
        return -90 * math.copysign(1, m[1][2]), math.degrees(math.atan2(-m[2][0], m[0][0])), 0
    return (math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


class In:
    """A part's own shapes, measured from somewhere else on it. at is always given; rot is always named."""

    def __init__(self, part, at=(0, 0, 0), rot=(0, 0, 0)):
        self.part, m = (part.part, part.m) if isinstance(part, In) else (part, Matrix())
        self.m = m @ place(at, rot)

    def q(self, x, y, z):
        return tuple(self.m @ Vector((x, y, z)))

    def __getattr__(self, shape):
        make = getattr(self.part, shape)
        if shape in ("tube", "curve"):
            return lambda points, *a, **k: make([self.q(*p) for p in points], *a, **k)
        if shape == "sheet":
            return lambda point, *a, **k: make(lambda u, v: self.q(*point(u, v)), *a, **k)
        n = 2 if shape in ("cyl", "prism", "plate", "card") else 1

        def go(*a, rot=(0, 0, 0), **k):
            m = self.m @ place(a[n], rot)
            return make(*a[:n], tuple(m.translation), *a[n + 1:], rot=euler(m), **k)
        return go


def timber(p, a, b, w, t, mat, up=(0, 1, 0), bevel=.005, ends=True, **k):
    """A stick of wood from a to b, w wide and t thick towards up. The grain runs along it, and no two are cut from the same place.
    ends=False where both ends are let into something."""
    p = p if isinstance(p, In) else In(p)
    a, b, up = Vector(p.q(*a)), Vector(p.q(*b)), p.m.to_3x3() @ Vector(up)
    way = (b - a).normalized()
    up = up - way * up.dot(way)
    up = (up if up.length > 1e-3 else way.orthogonal()).normalized()
    m = Matrix((up.cross(way), up, way)).transposed().to_4x4()
    m.translation = (a + b) / 2
    back, tex = m.inverted(), TEX.get(mat, "boards")
    high = r.tiles(mat)[1 if tex in GRAIN else 0] if hasattr(r, "tiles") else r.tile(mat)
    along0, across0 = wood.uniform(0, 7), (wood.choice(ROWS[tex]) if tex in ROWS else wood.random()) * high

    def uv(co):
        q = back @ co
        return (q.z + along0, q.x + q.y + across0) if tex in GRAIN else (q.x + q.y + across0, q.z + along0)
    if ends:
        p.part.box((w, t, (b - a).length), tuple(m.translation), mat, euler(m), bevel=bevel, uv_all=uv, **k)
        return
    x, y, c, n = w / 2, t / 2, min(bevel, w * .3, t * .3), (b - a).length / 2
    edge = [(x, c - y), (x, y - c), (x - c, y), (c - x, y), (-x, y - c), (-x, c - y), (c - x, -y), (x - c, -y)]
    p.part.sheet(lambda u, v: tuple(m @ Vector((*edge[-round(u * 8) % 8], (2 * v - 1) * n))), 8, 1, mat, uv_all=uv, **k)


def boards(p, at, front, rows, mat, tint, own, edge=.006, deep=.008, ends=False):
    """Boards side by side, each cut from a place of its own in the picture and worn round its edges. at(s, t, d): a place s
    across them, t from 0 to 1 along one, d behind its face. front(point): which way they face. rows: (from, to, steps along)
    for each board. ends: these are worn too. tint(colour of the board, point) is what each place on it looks like."""
    tile, tex = r.tile(mat), TEX.get(mat)
    for s0, s1, n in rows:
        b = bmesh.new()
        flat, uv = b.faces.layers.int.new("flat"), b.loops.layers.uv.new("UVMap")
        row, off, colour, up = own.choice(ROWS[tex]) * tile, own.uniform(0, 7), own.random(), own.uniform(0, .003)
        across = ((s0, deep), (s0 + edge, up), (s1 - edge, up), (s1, deep))
        long = (Vector(at((s0 + s1) / 2, 0, 0)) - Vector(at((s0 + s1) / 2, 1, 0))).length
        if long < .03:
            continue
        ts = [(k / n, 0) for k in range(n + 1)]
        if ends:
            ts = [(0, deep), (edge / long, 0), *ts[1:-1], (1 - edge / long, 0), (1, deep)]
        grid = [[(b.verts.new(at(s, t, max(d, e))), s, t * long) for s, d in across] for t, e in ts]
        for i in range(len(ts) - 1):
            for j in range(3):
                q = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
                n_ = (q[1][0].co - q[3][0].co).cross(q[2][0].co - q[0][0].co)
                if n_.length < 1e-7:
                    continue
                if n_.dot(Vector(front(q[0][0].co))) < 0:
                    q = q[::-1]
                f = b.faces.new([v for v, _, _ in q])
                f[flat] = 1 if j == 1 and not (ends and i in (0, len(ts) - 2)) else 2
                for l, (_, s, t) in zip(f.loops, q):
                    a, c = t + off, s - (s0 + s1) / 2 + row
                    l[uv].uv = (a / tile, c / tile) if tex in GRAIN else (c / tile, a / tile)
        p._take(b, mat, Matrix(), uv="keep", colour=lambda co: tint(colour, co))


WOODS = ("#c9a678", "#a88158", "#bcaa88", "#9f8d73", "#8f6c4d", "#cbb898", "#b08b63")


def wood_of(f):
    """One of many boards, from one tree or another."""
    k = f * (len(WOODS) - 1)
    return mix(WOODS[int(k)], WOODS[min(len(WOODS) - 1, int(k) + 1)], k % 1)


hues = random.Random(5)


def weathered(base="#ffffff", grey=.5, green=.35, seed=0):
    """Wood with its bark on that has stood in the air: silver here, green there, and darker where it was wet."""
    o = Vector((seed * 7.3, seed * 3.1, seed))
    def of(co):
        a, b, c = noise.noise(co * 1.3 + o), noise.noise(co * 2.6 - o), noise.noise(co * .7 + o * 2)
        q = mix(base, "#b9bdb0", max(0, min(1, .30 + a * 1.6)) * grey)
        q = mix(q, "#8fa05c", max(0, min(1, b * 2.2 - .15)) * green)
        return mix(q, "#6d6052", max(0, min(1, c * 1.8 + .1)) * .6)
    return of


STICKS = ("#7b5a40", "#94755a", "#b8a488", "#665748", "#8a6446", "#a08c74", "#6c4634", "#57463a", "#c9b698")


def card(p, root, long, up, h, w, mat, cell, grid=4, colour="#ffffff", bend=.2, curl=0, nu=1, nv=2, **k):
    """A leaf, or a spray of them, cut out of a sheet of grid by grid: its stalk at root, going the way of long, its face
    towards up. bend: how far it droops, of its length; curl: how far its sides rise, of its width."""
    g = Vector(long).normalized()
    n = Vector(up) - g * g.dot(Vector(up))
    n = n.normalized() if n.length > 1e-4 else g.orthogonal().normalized()
    s, root = n.cross(g), Vector(root)
    p.sheet(lambda u, v: root + s * ((u - .5) * w) + g * (h * v) - n * (bend * h * v * v - curl * w * abs(2 * u - 1) ** 2), nu, nv, mat, colour=colour,
            uv_scale=(1 / grid, 1 / grid), uv_at=(cell % grid / grid, 1 - (cell // grid + 1) / grid), **k)


def loft(p, rings, mat, caps=(True, True), **k):
    """A skin over rings of points, the same number in each."""
    rings = [[Vector(q) for q in g] for g in rings]
    n, middle = len(rings[0]), lambda g: sum(g, Vector()) / len(g)
    if caps[0]:
        rings.insert(0, [middle(rings[0])] * n)
    if caps[1]:
        rings.append([middle(rings[-1])] * n)
    c = middle([middle(g) for g in rings])
    size = 0
    for g, h_ in zip(rings, rings[1:]):
        for i in range(n):
            a, b, d, e = g[i] - c, h_[i] - c, h_[(i + 1) % n] - c, g[(i + 1) % n] - c
            size += a.dot(b.cross(d)) + a.dot(d.cross(e))
    way = 1 if size > 0 else -1
    girth = max(sum((g[i] - g[i - 1]).length for i in range(n)) for g in rings)
    long = sum((middle(g) - middle(h_)).length for g, h_ in zip(rings, rings[1:]))
    tile = r.tile(mat)
    p.sheet(lambda u, v: tuple(rings[round(v * (len(rings) - 1))][round(u * n) * way % n]), n, len(rings) - 1, mat, uv_scale=(max(1, round(girth / tile)), max(.2, long / tile / max(.3, min(1, girth / tile)))), **k)


def oval(c, a, b, n=24, turn=0):
    """A ring of points about c, with a and b its two half axes."""
    c, a, b = Vector(c), Vector(a), Vector(b)
    return [c + a * math.cos(q) + b * math.sin(q) for q in (2 * math.pi * i / n + turn for i in range(n))]


def slab(p, face, nu, nv, mat, thick, rim="uv", wrap=False, **k):
    """Cloth or sheet metal: a sheet, its other side, and the edges between them. rim says along which edges."""
    def other(u, v, e=.004):
        a, b = (u + e, u - e) if wrap else (min(1, u + e), max(0, u - e))
        way = (Vector(face(u, min(1, v + e))) - Vector(face(u, max(0, v - e)))).cross(Vector(face(a, v)) - Vector(face(b, v)))
        return tuple(Vector(face(u, v)) - way.normalized() * thick)

    p.sheet(face, nu, nv, mat, **k)
    p.sheet(lambda u, v: other(1 - u, v), nu, nv, mat, **k)
    if "v" in rim:
        p.sheet(lambda u, v: (other if v > .5 else face)(1 - u, 0), nu, 1, mat, **k)
        p.sheet(lambda u, v: (other if v > .5 else face)(u, 1), nu, 1, mat, **k)
    if "u" in rim and not wrap:
        p.sheet(lambda u, v: (other if v > .5 else face)(0, u), nv, 1, mat, **k)
        p.sheet(lambda u, v: (other if v > .5 else face)(1, 1 - u), nv, 1, mat, **k)


def plump(p, at, size, mat, rot=(0, 0, 0), e=(.35, .35), seg=(28, 12), **k):
    """Something stuffed: between a box and a ball."""
    p, (sx, sy, sz) = In(p, at, rot), size
    pw = lambda v, q: math.copysign(abs(v) ** q, v)

    def skin(u, v):
        a, b = 2 * math.pi * u, (v - .5) * math.pi
        w = pw(math.cos(b), e[0])
        return pw(math.cos(a), e[1]) * w * sx / 2, pw(math.sin(b), e[0]) * sy / 2, pw(math.sin(a), e[1]) * w * sz / 2
    p.sheet(skin, *seg, mat, **k)


def hoop(p, rx, rz, y, thick, mat, e=.35, n=28, seg=4, **k):
    """Piping round a stuffed thing."""
    pw = lambda v: math.copysign(abs(v) ** e, v)
    p.tube([(pw(math.cos(a)) * rx, y, pw(math.sin(a)) * rz) for a in (2 * math.pi * i / n for i in range(n + 1))], thick, mat, seg=seg, **k)


def pillow(p, at, rot, w, h, t, row, edge, floor=None, back=None, n=9):
    """A cushion, sunk a little into the floor it stands on and leaning on whatever is at back: (height, z). row: which of
    the four in the sheet of cloths, from the top."""
    m = place((0, 0, 0), rot)
    off = Vector((wood.uniform(0, 50), wood.uniform(0, 50), 0))

    def side(k):
        def skin(u, v):
            a, b = math.sin((u - .5) * math.pi), math.sin((v - .5) * math.pi)
            x, y = a * w / 2 * (1 - .07 * (1 - b * b) * a * a), b * h / 2 * (1 - .07 * (1 - a * a) * b * b)
            fat = ((1 - a ** 4) * (1 - b ** 4)) ** .5
            crease = noise.noise(Vector((x * 9, y * 9, k * 3)) + off) * .035 * t * 4 * fat * (1 - .6 * fat)
            return m @ Vector((x, y, k * t / 2 * fat + crease))
        return skin
    skins = [side(1)(i / 16, j / 16) for i in range(17) for j in range(17)] + [side(-1)(i / 16, j / 16) for i in range(17) for j in range(17)]
    at = Vector(at)
    if floor is not None:
        at.y = floor - .014 - min(q.y for q in skins)
    if back is not None:
        at.z = back[1] - .006 - min(q.z for q in skins if abs(q.y + at.y - back[0]) < .05)
    p.sheet(lambda u, v: at + side(1)(1 - u, v), n, n, "textile", uv_scale=(.246, .246), uv_at=(.502, .752 - row / 4))
    p.sheet(lambda u, v: at + side(-1)(u, v), n, n, "textile", uv_scale=(.246, .246), uv_at=(.752, .752 - row / 4))
    rim = [(i / n, 0) for i in range(n)] + [(1, i / n) for i in range(n)] + [(1 - i / n, 1) for i in range(n)] + [(0, 1 - i / n) for i in range(n + 1)]
    p.tube([at + side(1)(*q) for q in rim], .0075, "cloth_", seg=5, colour=edge)


def cord(p, points, size, seg=6, **k):
    """Rope that goes wherever it is wanted, three strands laid together. The lay is in the picture: seven times as long as the
    rope is thick. If it ends where it began it is a loop."""
    own = p.part if isinstance(p, In) else p
    before = len(own.bm.faces)
    k.setdefault("caps", False)
    p.tube(points, size, "laid", seg=seg, _smooth=True, **k)
    own.bm.faces.ensure_lookup_table()
    for i in range(before, len(own.bm.faces)):
        for l in own.bm.faces[i].loops:
            u, v = l[own.uv].uv
            l[own.uv].uv = (u * .6 / (2 * math.pi * size), v * .6 / (13 * size))


def rope(p, a, b, size):
    """The same, hanging straight from a to b."""
    cord(p, [tuple(a), tuple(b)], size, 9)


def loop(p, c, a, b, size, n=16, seg=6):
    """Once round something: about c, a and b its two half axes."""
    pts = oval(c, a, b, n)
    cord(p, [tuple(q) for q in pts + pts[:1]], size, seg)


def ring(p, c, a, b, thick, mat, n=16, seg=6, **k):
    """A closed ring of wire."""
    n, seg = max(10, round(n * .75)), max(4, seg - 1)
    pts = oval(c, a, b, n)
    p.tube([tuple(q) for q in pts + pts[:1]], thick, mat, seg=seg, **k)


def book(p, at, rot, t, h, d, colour, gilt=True):
    """Boards and a round spine in one piece of cloth, with a hinge pressed in beside the spine, which faces +z; and a block of pages."""
    b, lies, w = In(p, at, rot), abs(rot[2]) > 3, .0028  # lies, or leans: one sees under it
    lip, z1, sort = min(.008, t * .24), d / 2 - .010, random.Random(round(t * 1e6)).random()

    def round_(half, out, z):
        """Across the back, from one hinge to the other."""
        return [(half * math.cos(math.pi * k / 4), z + out * math.sin(math.pi * k / 4)) for k in range(5)]
    whole = lambda half, out, z: [(half, -d / 2), (half, z1), (half - .0018, z1 + .004), *round_(half, out, z), (.0018 - half, z1 + .004), (-half, z1), (-half, -d / 2)]
    skin, inside = whole(t / 2, lip, z1 + .008), whole(t / 2 - w, lip - .001, z1 + .007)
    n = len(skin) - 1
    side_, marks = (n - 4) // 2, []
    for first in (0, n - side_):
        b.sheet(lambda u, v: (lambda q: (q[0], h * v, q[1]))(skin[first + round(u * side_)]), side_, 1, "book", colour=colour)
    if gilt:  # lines of gold at head and foot, with a panel of another leather between them
        marks = [(.115, .133, "brass_dull", "#ffffff")] + [(.66, .80, "book", mix(colour, "#1d120d", .65))] * (t > .03) + [(.845, .863, "brass_dull", "#ffffff")]
    elif sort > .75:  # a paper label
        marks = [(.62, .82, "paper", "#ffffff")]
    y0 = 0
    for m0, m1, mat, c in marks + [(1, 1, None, None)]:  # let into the back, and not laid over it
        for e0, e1, mat_, c_ in ((y0, m0, "book", colour), (m0, m1, mat, c)):
            if e1 > e0:
                b.sheet(lambda u, v: (lambda q: (q[0], h * (e0 + (e1 - e0) * v), q[1]))(skin[side_ + round(u * 4)]), 4, 1, mat_, colour=c_)
        y0 = m1
    worn = mix(colour, "#cdbb98", .22)
    for y, s in ((h, 1), (0, -1)) if lies else ((h, 1),):  # its edge, and as far down inside as the pages
        at_ = lambda u: round((u if s > 0 else 1 - u) * n)
        b.sheet(lambda u, v: (lambda a, c: (a[0] + (c[0] - a[0]) * v, y, a[1] + (c[1] - a[1]) * v))(skin[at_(u)], inside[at_(u)]), n, 1, "book", colour=worn)
        b.sheet(lambda u, v: (inside[at_(u)][0], y - s * .0055 * v, inside[at_(u)][1]), n, 1, "book", colour=worn)
        page = round_(t / 2 - w, lip - .001, z1 + .006)[::-1]
        b.sheet(lambda u, v: (lambda q: (q[0], y - s * .0048, -d / 2 + .004 + (q[1] + d / 2 - .004) * v))(page[round((u if s > 0 else 1 - u) * 4)]), 4, 1, "paper")
    if lies:  # hollow, as the back is round, and one sees that it is leaves
        few = 7
        dip = lambda x: -d / 2 + .004 + .0045 * math.cos(math.pi * x) * (t > .02)
        for i in range(few):
            x0, x1 = i / few - .5, (i + 1) / few - .5
            b.sheet(lambda u, v: ((x0 + (x1 - x0) * u) * (t - 2 * w), .0048 + (h - .0096) * v, dip(x0 + (x1 - x0) * u) + .0007 * ((i + round(u)) % 2)), 1, 1, "paper", colour=("#d8c9a4", "#b9a67c", "#cdbc93", "#e0d3b0")[(i * 3 + round(t * 1e4)) % 4])
    else:
        b.sheet(lambda u, v: ((u - .5) * (t - 2 * w), .0048 + (h - .0096) * v, -d / 2 + .004), 1, 1, "paper", colour="#d8c9a4")

    def band(y0, y1, out, mat, **k):
        back = round_(t / 2 + out * .5, lip + out, z1 + .008)
        b.sheet(lambda u, v: (back[round(u * 4)][0], h * (y0 + (y1 - y0) * v), back[round(u * 4)][1]), 4, 1, mat, **k)
    if not gilt and sort < .45 and t > .028:  # sewn on cords, that stand up under the cloth
        for y in (.17, .38, .59, .80):
            band(y, y + .022, .0022, "book", colour=mix(colour, "#2a1c14", .25))


def panel(p, faces, mat, way, soft=60, **k):
    """Faces, each a list of points, turned to look along way(their middle). The picture is laid on from the side that they look to."""
    own, m = (p.part, p.m) if isinstance(p, In) else (p, Matrix())
    b, known = bmesh.new(), {}
    for q in faces:
        vs = []
        for c in q:
            c = Vector(c)
            key = tuple(round(x, 6) for x in c)
            if key not in known:
                known[key] = b.verts.new(c)
            if known[key] not in vs:
                vs.append(known[key])
        if len(vs) > 2 and not b.faces.get(vs):
            face = b.faces.new(vs)
            face.normal_update()
            if face.normal.dot(Vector(way(face.calc_center_median()))) < 0:
                face.normal_flip()
    own._take(b, mat, m, soft_to=soft, smooth=soft > 0, **k)


def pierced(edge, holes):
    """A flat shape with holes in it, as triangles. All of them are lists of (x, z)."""
    from mathutils.geometry import delaunay_2d_cdt
    pts, rings = [], []
    for g in (edge, *holes):
        rings.append(list(range(len(pts), len(pts) + len(g))))
        pts += [Vector(q) for q in g]
    co, _, tris, _, _, was = delaunay_2d_cdt(pts, [], rings, 1, 1e-7)
    return [[co[i] for i in t] for t, w in zip(tris, was) if not any(w)]


def shard(p, prof, s0, size, thick, mats, at, yaw, own, up=True, n=12, tall=1.0, tint=None, inside="#ffffff", edge=None):
    """A piece broken out of something turned. prof: its outline, as (radius, height), from the bottom; s0: how far along that the
    middle of the piece was; up: it lies with its outside up, or on its back and rocking. mats: of the outside and of the inside."""
    run = [0]
    for q, w in zip(prof, prof[1:]):
        run.append(run[-1] + math.dist(q, w))

    def skin(a, s, deep):
        s = max(0, min(run[-1] - 1e-6, s))
        i = next(i for i in range(len(prof) - 1) if s <= run[i + 1])
        k = (s - run[i]) / max(1e-9, run[i + 1] - run[i])
        (r0, y0), (r1, y1) = prof[i], prof[i + 1]
        d = Vector((y1 - y0, r0 - r1)).normalized()  # out of the skin
        rad, y = r0 + (r1 - r0) * k - d.x * deep, y0 + (y1 - y0) * k - d.y * deep
        return Vector((math.cos(a) * rad, y, math.sin(a) * rad)), Vector((d.x, d.y, 0))
    middle, out = skin(0, s0, 0)
    turn = Matrix.Rotation(yaw, 3, "Y") @ out.rotation_difference(Vector((0, 1 if up else -1, 0))).to_matrix()
    r0 = max(.03, math.hypot(middle.x, middle.z))
    jag = [size * own.uniform(.68, 1.12) for _ in range(n)]
    ways = [math.tau * (i + own.uniform(-.3, .3)) / n for i in range(n)]
    rows = {}
    for deep in (0, thick):
        rows[deep] = [[turn @ (skin(math.cos(w) * j * k / r0, s0 + math.sin(w) * j * k * tall, deep)[0] - middle) for w, j in zip(ways, jag)] for k in (0, .5, 1)]
    low = min(q.y for g in rows.values() for row in g for q in row)
    put = lambda q: q + Vector(at) - Vector((0, low - .0012, 0))
    rows = {d: [[put(q) for q in row] for row in g] for d, g in rows.items()}
    top = Vector((0, 1 if up else -1, 0))
    for deep, mat, way, c in ((0, mats[0], top, tint), (thick, mats[1], -top, inside)):
        g = rows[deep]
        quads = [[g[j][i], g[j + 1][i], g[j + 1][(i + 1) % n], g[j][(i + 1) % n]] for j in range(2) for i in range(n)]
        panel(p, quads, mat, lambda _, way=way: way, **(dict(colour=c) if c else {}))
    heart_ = sum(rows[0][2], Vector()) / n
    a, b = rows[0][2], rows[thick][2]
    panel(p, [[a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]] for i in range(n)], mats[1], lambda c: (c - heart_) * Vector((1, 0, 1)), soft=40, colour=edge or inside)


COVERS = ("#8e3b36", "#c9a24b", "#2f5d73", "#e6dcc3", "#4f6f4a", "#6b4a6e", "#c4703f", "#1f2f46", "#b9b09a", "#3f2f2a", "#7f8f6a")


def books(p, x0, x1, y, front, tall, deep=.15, seed=0):
    """A row on a shelf from x0 to x1, spines out. The last few lean if there is room to."""
    x, last = x0, tall
    while x < x1 - .02:
        t, h_ = wood.uniform(.022, .054), tall * wood.uniform(.68, .97)
        d, c = deep * wood.uniform(.8, 1), mix(wood.choice(COVERS), "#ffffff", wood.uniform(0, .1))
        q = math.radians(wood.uniform(9, 17)) if x > x0 + .1 and wood.random() < .09 else 0
        if q:
            low = x + min(h_ * math.cos(q), last) * math.tan(q)
            if low + t > x1:
                break
            book(p, (low + t / 2 * math.cos(q), y + t / 2 * math.sin(q), front - d / 2), (0, 0, math.degrees(q)), t, h_, d, c, wood.random() < .3)
            x = low + t / math.cos(q) + .002
            if x < x1 - .1:
                x += wood.uniform(.02, .1)
        else:
            if x + t > x1:
                break
            book(p, (x + t / 2, y, front - d / 2 - wood.uniform(0, .012)), (0, 0, 0), t, h_, d, c, wood.random() < .3)
            x += t + .0015
        last = h_
    return x


def blob(p, c, rad, mat, n=12, **k):
    """A drop of something on something: a domed stud, facing the way k says."""
    p.lathe([(rad, 0), (rad * .82, rad * .45), (0, rad * .72)], c, mat, max(8, n - 4), caps=False, **k)




def flow(points, steps=4):
    """The points of the smooth line that curve draws."""
    pts, out = [Vector(p) for p in points], []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for s in range(steps):
            q = s / steps
            out.append(0.5 * ((2 * p1) + (p2 - p0) * q + (2 * p0 - 5 * p1 + 4 * p2 - p3) * q * q + (3 * p1 - p0 - 3 * p2 + p3) * q ** 3))
    return out + [pts[-1]]


ivy_ = random.Random(15)


def creeper(p, points, size=.12, gap=.085, colour="#3a7434", tip="#9cc25a", stem=.0045, steps=3, on=None):
    """Ivy: a stem, and leaves on alternate sides of it, smaller towards the end. on(place, how far out): the nearest place on
    what it climbs, and which way that faces; then it lies along it, holding on."""
    line = flow(points, steps)
    drawn = [on(q, .004)[0] for q in flow(points, steps * 2)] if on else line
    p.tube([tuple(q) for q in drawn], [stem * (1 - .6 * i / len(drawn)) for i in range(len(drawn))], "withy", seg=3, caps=False, colour="#8a6c50")
    n, run, side = sum((b - a).length for a, b in zip(line, line[1:])), 0, 1
    due = gap * .6
    for a, b in zip(line, line[1:]):
        d = b - a
        while run + d.length > due:
            q = a + d * ((due - run) / d.length)
            yaw = math.degrees(math.atan2(d.x, d.z)) + side * 90 + rng.uniform(-45, 45)
            s = size * rng.uniform(.65, 1.25) * (1 - .45 * due / n)
            s *= .66
            down, turn = math.radians(rng.uniform(10, 62)), math.radians(yaw)
            long = Vector((math.sin(turn) * math.cos(down), -math.sin(down), math.cos(turn) * math.cos(down)))
            out = Vector((math.sin(turn) * math.sin(down), math.cos(down), math.cos(turn) * math.sin(down))) + Vector((rng.uniform(-.3, .3), 0, rng.uniform(-.3, .3)))
            old = due / n + rng.uniform(-.3, .3)  # the young ones at the end are the pale ones
            cell, c = rng.choice((0, 1, 2, 3, 12, 0, 1, 2, 3, 12, 13)), mix(mix("#4c6a52", "#7d9a6a", rng.random()), "#e6f2b0", max(0, min(1, old)) ** 2)
            if on:
                q, face_ = on(q, .008)
                across_ = Vector((0, 1, 0)).cross(face_).normalized()
                for k in range(2 if ivy_.random() < .45 else 1):
                    tilt = math.radians(ivy_.uniform(-15, 62))
                    way_ = across_ * (side * (1 - 2 * k) * math.cos(tilt)) - Vector((0, 1, 0)) * math.sin(tilt) + face_ * ivy_.uniform(.18, .55)
                    card(p, q + across_ * side * (1 - 2 * k) * .006, way_, face_ + Vector((0, ivy_.uniform(.1, .6), 0)), s * (1 - .3 * k), s * (1 - .3 * k), "ivy", cell, 4, c, 0, .14, nu=2, nv=1, sway=.3)
            else:
                card(p, q, long, out, s, s, "ivy", cell, 4, c, 0, .16, nu=2, nv=1, sway=.5)
            due += gap * .62 * rng.uniform(.6, 1.4)
            side = -side
        run += d.length


bark_ = random.Random(6)


def butt(p, ring_, out, mat):
    """Where a branch was sawn off: the bark, the pale wood under it and the dark heart."""
    ring_, out = [Vector(q) for q in ring_], Vector(out).normalized()
    c, n = sum(ring_, Vector()) / len(ring_), len(ring_)
    size = sum((q - c).length for q in ring_) / n
    turn = 1 if (ring_[0] - c).cross(ring_[n // 4] - c).dot(out) > 0 else -1
    far = (0, .34, .62, .88, 1)
    tone = ("#8f6b47", "#c9a676", "#b08a5c", "#d6b888", "#6a5440")
    paint = lambda co: tone[min(range(5), key=lambda i: abs(far[i] - (co - c).length / size))]
    side, up = (ring_[0] - c).normalized(), out.cross(ring_[0] - c).normalized()
    fine, at_ = (.05, (0.2108, 1.6485)) if mat == "trunk" else (.3, (.37, .21))  # no bark on it: a smooth pale place in that picture
    p.sheet(lambda u, v: c + (ring_[round(u * n) * turn % n] - c) * far[round(v * 4)] + out * size * .05 * (1 - v), n, 4, mat, colour=paint,
            uv_all=lambda co: ((co - c).dot(side) * fine + at_[0], (co - c).dot(up) * fine + at_[1]))


def limb(p, points, radii, seg=12, steps=5, mat="trunk", knots=.09, sawn=(False, False), **k):
    """A branch: never quite round, never quite the same width twice. sawn: which of its ends show where it was cut."""
    line, off = flow(points, steps), wood.uniform(0, 60)
    rr = []
    for i in range(len(radii) - 1):
        rr += [radii[i] + (radii[i + 1] - radii[i]) * s / steps for s in range(steps)]
    rr.append(radii[-1])
    rings, up, run = [], Vector((.123, 1, .077)).normalized(), 0
    for i, q in enumerate(line):
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        side = up.cross(d)
        side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
        up = d.cross(side).normalized()
        run += (q - line[i - 1]).length if i else 0
        rings.append([q + (side * math.cos(a) + up * math.sin(a)) * rr[i] * (1 + knots * 2 * noise.noise(Vector((math.cos(a) * 1.1 + off, math.sin(a) * 1.1, run * 2.6)))) for a in (2 * math.pi * j / seg for j in range(seg))])
    if mat in ("trunk", "twig"):
        k.setdefault("colour", weathered(mix("#ffffff", "#b79c82", hues.random()), .55, .45 if mat == "trunk" else .15, off))
    elif mat == "withy":
        k.setdefault("colour", weathered(mix(bark_.choice(STICKS), bark_.choice(STICKS), .5), .35, .20, off))
    caps = list(k.pop("caps", (True, True)))
    for end, at in ((0, 0), (1, -1)):
        if sawn[end]:  # and its edge has worn round
            out = (line[at] - line[1 if end == 0 else -2]).normalized()
            c = sum(rings[at], Vector()) / seg
            last = [c + (q - c) * .90 + out * rr[at] * .10 for q in rings[at]]
            rings.insert(0 if end == 0 else len(rings), last)
            caps[end] = False
            butt(p, last, out, mat)
    loft(p, rings, mat, caps=tuple(caps), **k)


def knee(p, w, s, y0, y1, out, size=.020):
    """A fork of a branch, cut to hold something up: one leg pegged flat to the wall, the other growing out of it as far as the front."""
    h_, j = y1 - y0, bark_.uniform(-.012, .012)
    limb(p, [w.q(s, y0, size * .85), w.q(s + j, y0 + h_ * .5, size * .95), w.q(s, y1, size)], [size * .92, size, size * 1.08], 8, 2, mat="withy", sawn=(True, False), caps=(True, False))
    limb(p, [w.q(s + j * .6, y0 + h_ * .22, size), w.q(s + j, y0 + h_ * .52, size + (out - size) * .34), w.q(s, y0 + h_ * .82, size + (out - size) * .80), w.q(s, y1, out)], [size * .62, size * .84, size * .80, size * .84], 8, 2, mat="withy", caps=(False, False))
    for f_ in (.10, .74):
        w.lathe([(.0075, -.006), (.0070, .002), (.0045, .004), (0, .0046)], (s + j * f_, y0 + h_ * f_, size * 1.9), "twig_pale", 8, rot=(90, 0, 0), caps=False)


# -- the walls, and the roof over them -------------------------------------------------------------------------

N = 11
C0 = (0, 4.55)
R = 4.62
a0 = math.radians(-90 - 180 / N)
plan = [(C0[0] + math.cos(a0 + 2 * math.pi * i / N) * R * (1 + .05 * math.sin(i * 2.3)), C0[1] + math.sin(a0 + 2 * math.pi * i / N) * R * (1 + .04 * math.sin(i * 1.7))) for i in range(N)]
# The front edge has to be the wall the door is in.
plan[0], plan[1] = (-1.75, 0), (1.75, 0)
TR = (2.1, 5.3)
TOP = (.3, 4.8)


RAFTERS = [math.atan2(z - TOP[1], x - TOP[0]) for x, z in plan]
RAFTERS = [a + (2 * math.pi if i and a < RAFTERS[0] else 0) for i, a in enumerate(RAFTERS)] + [RAFTERS[0] + 2 * math.pi]


def side_of(a):
    """Which of the eleven sides of the roof lies that way from its top, its middle, half its angle, and how far across it that is."""
    a += 2 * math.pi if a < RAFTERS[0] - 1e-9 else 0
    i = max(k for k in range(N) if RAFTERS[k] <= a + 1e-9)
    m, half = (RAFTERS[i] + RAFTERS[i + 1]) / 2, (RAFTERS[i + 1] - RAFTERS[i]) / 2
    return i, m, half, max(0, min(1, .5 + .5 * math.tan(a - m) / math.tan(half)))


def roof_h(x, z):
    """Flat sides from rafter to rafter, no two rafters quite alike, and an eyebrow lifted over the front door."""
    a, d = math.atan2(z - TOP[1], x - TOP[0]), math.hypot(x - TOP[0], z - TOP[1])
    i, m, half, s = side_of(a)
    far = d * math.cos(a - m) / math.cos(half)
    own_ = (1 - s) * math.sin(RAFTERS[i] * 5) + s * math.sin(RAFTERS[i + 1] * 5)
    t = min(1, max(0, (2.4 - z) / 2.2))
    return 5.7 - .54 * far + .07 * own_ * far / 4.6 + .55 * t * t * (3 - 2 * t) * math.exp(-(x / 1.3) ** 4)


eave = lambda x, z: min(3.72, roof_h(x, z) + .03)
ln = lambda i: math.dist(plan[i], plan[(i + 1) % N])
holes = {i: [(.14, ln(i) - .14, 0, 2.95)] for i in (5, 6)}
holes[4] = [(.14, ln(4) - .14, .85, 2.7)]
holes[7] = [(.14, ln(7) - .14, .85, 2.6)]
holes[2] = [(.6, 1.9, 1.15, 2.35)]
holes[9] = [(.5, 1.7, 1.2, 2.3)]
walls = shell(r, plan, eave, "boards_old", "boards_old", "shingle", holes, ceiling=False, floor=False)
r.doorframe("trunk", "twig_pale")
inward = [Vector((-(plan[(i + 1) % N][1] - plan[i][1]), 0, plan[(i + 1) % N][0] - plan[i][0])).normalized() for i in range(N)]
walls.bm.normal_update()
bmesh.ops.delete(walls.bm, geom=[f for f in walls.bm.faces if any(f.normal.dot(w) > .99 and abs((f.calc_center_median() - Vector((x, 0, z))).dot(w)) < .002 for w, (x, z) in zip(inward, plan))], context="FACES")
own = random.Random(41)


def on_wall(f, co):
    """A board of the wall: damp at the foot, smoky at the head, silver where the weather gets in."""
    q = mix(wood_of(f), "#4a3b2c", .55 * max(0, 1 - co.y / .5) ** 2 + .35 * max(0, min(1, (co.y - 2.3) / 1.2)))
    q = mix(q, "#a9a698", max(0, min(.6, (co.z - 6.2) * .22)))
    return mix(q, "#5d4a38", max(0, noise.noise(co * Vector((1.7, .9, 1.7)).length + Vector((f * 40, 0, 0)))) * .7)


for i in range(N):
    # Boards up the inside of every wall, over and under whatever is cut out of it.
    (x0, z0), long = plan[i], ln(i)
    dx, dz = (plan[(i + 1) % N][0] - x0) / long, (plan[(i + 1) % N][1] - z0) / long
    gaps = sorted(holes.get(i, [])) or ([(1.75 - .81, 1.75 + .81, 0, 3.15)] if i == 0 else [])
    cuts = sorted({0, long, *(s for g in gaps for s in g[:2])})
    for c0, c1 in zip(cuts, cuts[1:]):
        gap = next((g for g in gaps if g[0] < (c0 + c1) / 2 < g[1]), None)
        n = max(1, round((c1 - c0) / .19))
        ends = [c0 + (c1 - c0) * (k + (own.uniform(-.17, .17) if 0 < k < n else 0)) / n for k in range(n + 1)]
        top_of = lambda s: eave(x0 + dx * s, z0 + dz * s)
        for lo, hi in ((0, gap[2]), (gap[3], None)) if gap else ((0, None),):
            if hi is not None and hi - lo < .1:
                continue
            boards(walls, lambda s, t, d: (x0 + dx * s - inward[i].x * d, lo + ((top_of(s) if hi is None else hi) - lo) * t, z0 + dz * s - inward[i].z * d), lambda co: inward[i],
                   [(a, b, max(1, round(((hi or 3.3) - lo) / .7))) for a, b in zip(ends, ends[1:])], "boards_old", on_wall, own)


def across(x):
    """Where the floor begins and ends at this x."""
    x = max(min(q[0] for q in plan) + .02, min(max(q[0] for q in plan) - .02, x))
    at = sorted(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in zip(plan, plan[1:] + plan[:1]) if min(a[0], b[0]) <= x < max(a[0], b[0]))
    return at[0] - .05, at[-1] + .05


def on_floor(f, co):
    """A board of the floor: pale down the middle of the way that people go, green and dark about the tree, dirty by the walls."""
    q = wood_of(f)
    near = min((co - Vector(a)).length if (Vector(b) - Vector(a)).length < 1e-6 else (co - Vector(a) - (Vector(b) - Vector(a)) * max(0, min(1, (co - Vector(a)).dot(Vector(b) - Vector(a)) / (Vector(b) - Vector(a)).length_squared))).length
               for a, b in (((0, 0, 0), (.1, 0, 4.2)), ((.1, 0, 4.2), (0, 0, 9.5)), ((.1, 0, 3.4), (-.9, 0, 4.4)), ((0, 0, 1.6), (-3, 0, 2.9))))
    q = mix(q, "#d9c6a2", .42 * math.exp(-(near / .55) ** 2))
    tree = math.hypot(co.x - TR[0], co.z - TR[1])
    q = mix(q, "#46442e", .75 * max(0, min(1, (1.75 - tree) / .8)))
    q = mix(q, "#54442f", .6 * max(0, min(1, (math.hypot(co.x - C0[0], co.z - C0[1]) - 3.55) / .9)) * (0 if co.z < 1 and abs(co.x) < 1.2 else 1))
    q = mix(q, "#b3ae9e", max(0, min(.6, (co.z - 6.6) * .24)))
    return mix(q, "#5b4937", max(0, noise.noise(co * 1.1 + Vector((3, 0, 9)))) * .55)


floor = r.part("floor", solid=True)
floor.prism([(C0[0] + (x - C0[0]) * .985, max(.004, C0[1] + (z - C0[1]) * .985)) for x, z in plan], .18, (0, -.20, 0), "twig")
x = min(q[0] for q in plan)
while x < max(q[0] for q in plan):
    wide = own.uniform(.17, .25)
    z, last = across(x + wide / 2)
    joint = own.uniform(1.2, 3.4)
    while z < last - .02:
        # Whole planks, end to end, and not in line with those beside them.
        end = last if last - joint < .7 else joint
        a, b, x_, w_ = z, end, x, wide
        lo_, hi_ = (lambda s: across(s)[0]) if a == across(x + wide / 2)[0] else (lambda s: a), (lambda s: across(s)[1]) if b == last else (lambda s: b)
        boards(floor, lambda s, t, d: (s, -d, lo_(s) + (hi_(s) - lo_(s)) * t), lambda co: (0, 1, 0), [(x, x + wide, max(1, round((b - a) / .55)))], "boards_old", on_floor, own, .0045, .007, ends=True)
        for s in (.035, wide - .035):  # nailed at both ends
            for e in (a + .05, b - .05):
                if e > .3 and e < last - .1:
                    floor.lathe([(.0048, -.001), (0, .0018)], (x + s, -.001, e), "iron", 5, caps=False)
        z, joint = end, end + own.uniform(2.2, 3.6)
    x += wide


def W(p, i, s=0, y=0, z=0, rot=(0, 0, 0)):
    """Measured along wall i: s from its first corner, y up, z into the room. The wall fills z from -.18 to 0."""
    x0, z0, yaw = along(plan[i], plan[(i + 1) % N], 0)
    return In(In(p, (x0, 0, z0), (0, yaw, 0)), (s, y, z), rot)


UP = (0, 0, 1)
clip = lambda a: (TOP[1] + .24) / -math.sin(a) if math.sin(a) < 0 else 99  # over the door it stops at the wall
rf = r.part("roof")


def on_roof(f, co):
    """A board of the roof, brown with the smoke of a good many lamps, most of all up at the top, and silver out under the eaves."""
    q = mix(wood_of(f), "#5d4430", .42 + .30 * ((f * 7.3) % 1))
    d = math.hypot(co.x - TOP[0], co.z - TOP[1])
    q = mix(q, "#2f241b", .55 * max(0, 1 - d / 2.6))
    q = mix(q, "#8b877a", max(0, min(.45, (d - 4.7) * .8)))
    return mix(q, "#4a3a2c", max(0, noise.noise(co * 1.3 + Vector((f * 30, 0, 0)))) * .7)


for i in range(N):
    # Boards from rafter to rafter underneath; on top, shakes.
    m, half, off = (RAFTERS[i] + RAFTERS[i + 1]) / 2, (RAFTERS[i + 1] - RAFTERS[i]) / 2, wood.uniform(0, 3)
    front = i in (0, 1, N - 1)
    nu, nv = (12, 16) if i == 0 else (4, 12) if front else (1, 1)
    lie = lambda co: (-math.sin(m) * (co.x - TOP[0]) + math.cos(m) * (co.z - TOP[1]) + off, math.cos(m) * (co.x - TOP[0]) + math.sin(m) * (co.z - TOP[1]))
    turn = lambda s: m + math.atan((2 * s - 1) * math.tan(half))  # even steps along a straight board

    def at(s, d, up, short=0):
        """A place s of the way from one rafter to the next, on a line that crosses them d from the top."""
        t = turn(s)
        e = min(d * math.cos(half) / math.cos(t - m), clip(t) - short)
        x, z = TOP[0] + math.cos(t) * e, TOP[1] + math.sin(t) * e
        return x, roof_h(x, z) + up, z
    row, d = [], .10
    while d < 5.5:
        e = min(5.5, d + own.uniform(.19, .235))
        if any(d * math.cos(half) / math.cos(turn(s) - m) < clip(turn(s)) for s in (0, .5, 1)):
            row.append((d, e, 9 if i == 0 else 4 if front else 1))  # the same all the way, or there would be slits of sky between them
        d = e
    boards(rf, lambda s, t, up: at(t, s, up, .004), lambda co: (0, -1, 0), row, "boards_old", on_roof, own, .008, .012)
    rf.sheet(lambda u, v: at(1 - u, .04 + 5.46 * v, .09), nu, nv, "shingle", uv_all=lie, colour="#a58c6c")
    rf.sheet(lambda u, v: at(u, 5.5, .09 * v), nu, 1, "shingle")
    n, wide = round(11 * math.sin(half) / .2), 5.5 * math.sin(half)
    for k in range(n):
        w_ = ((k + .5) / n * 2 - 1) * wide
        if clip(m + math.atan(w_ / (5.5 * math.cos(half)))) < 5.7:
            continue
        s = .5 + .5 * w_ / wide
        high = lambda d: 5.7 - .54 * d + .07 * ((1 - s) * math.sin(RAFTERS[i] * 5) + s * math.sin(RAFTERS[i + 1] * 5)) * d / 4.6
        spot_ = lambda d, up: (TOP[0] + math.cos(m) * d * math.cos(half) - math.sin(m) * w_, high(d) + up, TOP[1] + math.sin(m) * d * math.cos(half) + math.cos(m) * w_)
        lift, end = .105 + .012 * (k % 2), 5.5 + wood.uniform(.03, .13)
        timber(rf, spot_(4.95, lift), spot_(end, lift), .195, .016, "shingle", bevel=0)

frame = r.part("branches", solid=True)
wood = random.Random(77)  # from here on as it was before the roof was laid anew, so that every post is as thick as things hang by it
for _ in range(934):
    wood.getrandbits(32)
feet = []
for i, (x, z) in enumerate(plan):
    c = Vector((C0[0] - x, 0, C0[1] - z)).normalized()
    px, pz = x + c.x * .09, z + c.z * .09
    feet.append((px, pz))
    y = roof_h(px, pz)
    wig = lambda s=.035: wood.uniform(-s, s)
    if i > 1:
        limb(frame, [(px + c.x * .03, -.25, pz + c.z * .03), (px + c.x * .02, .04, pz + c.z * .02), (px + wig(), 1.1, pz + wig()), (px + wig(), 2.2, pz + wig()), (px, y - .02, pz)], [.19, .155, .125, .12, .11], 11, 3, caps=(False, True))
    else:
        limb(frame, [(px, -.02, pz), (px + wig(.015), 1.3, pz), (px, y - .02, pz)], [.10, .085, .08], 10, 4, caps=(False, True))
    d0 = math.hypot(px - TOP[0], pz - TOP[1])
    rib = []
    for k in range(6):
        d = d0 * (1 - k / 5) + .08 * k / 5
        a = math.atan2(pz - TOP[1], px - TOP[0])
        q, w_ = (TOP[0] + math.cos(a) * d, TOP[1] + math.sin(a) * d), .092 - .03 * k / 5
        rib.append((q[0], roof_h(*q) - .012 - w_, q[1]))
    limb(frame, rib, [.092 - .03 * k / 5 for k in range(6)], 9, 1, knots=.05)
    if i in (4, 5, 6, 7, 8):  # and its other half, outdoors
        limb(frame, [(x - c.x * k, y, z - c.z * k) for k, y in ((.24, -.5), (.255, 1.2), (.24, 2.4), (.24, roof_h(x - c.x * .24, z - c.z * .24) + .02))], [.19, .165, .15, .14], 8, 2)
boss = (TOP[0], roof_h(*TOP) - .17, TOP[1])
frame.lathe([(0, -.20), (.022, -.19), (.035, -.16), (.022, -.13), (.05, -.11), (.13, -.06), (.165, .0), (.15, .06), (.09, .10), (.06, .16)], boss, "twig_pale", 24, wobble=.03)
for i in range(N):
    j = (i + 1) % N
    # A withy from rafter to rafter half way up, and a pole along the top of each wall.
    mid = lambda k, d: (lambda a: (TOP[0] + math.cos(a) * d, TOP[1] + math.sin(a) * d))(RAFTERS[k])
    a, b = mid(i, 2.45), mid(i + 1, 2.45)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    limb(frame, [(q[0], roof_h(*q) - s, q[1]) for q, s in ((a, .055), (c, .035), (b, .055))], [.034, .038, .032], 8, 2, caps=(False, False))
    w = W(frame, i)
    if i:
        n = 5
        pts = []
        for k in range(n + 1):
            s = .03 + (ln(i) - .06) * k / n
            x, _, z = w.q(s, 0, .05)
            pts.append((s, roof_h(x, z) - .085 + wood.uniform(-.012, .012), .05))
        limb(frame, [w.q(*q) for q in pts], [.075 + wood.uniform(-.008, .01) for _ in pts], 10, 1, knots=.07)
        # Where wall and floor meet, a split pole.
        if i not in (5, 6):
            limb(frame, [w.q(.05 + (ln(i) - .1) * k / 4, .035 + wood.uniform(-.006, .008), .012) for k in range(5)], [.05, .058, .052, .058, .05], 8, 1, knots=.07)
for i, y0, y1 in ((4, .85, 2.7), (5, 0, 2.95), (6, 0, 2.95), (7, .85, 2.6)):
    # Openings: a log over each, a thick sill under the two that are windows, and lining boards up the sides.
    w, n = W(frame, i), ln(i)
    limb(frame, [w.q(.03 + (n - .06) * k / 4, y1 + .035 + .02 * math.sin(k * 2 + i), -.09) for k in range(5)], [.125, .115, .12, .112, .125], 11, 2, knots=.06)
    for s in (.158, n - .158):
        timber(w, (s, y0, -.09), (s, y1, -.09), .04, .205, "plank", up=UP, ends=False)
    if y0:
        timber(w, (.10, y0 + .018, -.075), (n - .10, y0 + .018, -.075), .33, .062, "plank", bevel=.02, segments=2)
        for k in range(3):
            knee(frame, w, n * (k + 1) / 4, .44, .852, .066, .024)
    else:
        timber(w, (.12, -.004, -.10), (n - .12, -.004, -.10), .24, .034, "plank", bevel=.012)

# -- the tree itself comes up through the floor and goes out through the roof, and was here first ------------------

tr = r.part("old_tree", (TR[0], 0, TR[1]), solid=True, smooth_angle=60)


def trunk(a, y, out=0, dent=0):
    flare = math.exp(-max(0, y + .1) * 1.9) if y > -.6 else .1
    rad = .53 + .40 * flare
    ridge = .085 * math.sin(a * 5 + y * .5) + .045 * math.sin(a * 11 - y * .8) + .022 * math.sin(a * 17 + y * 1.7) + .26 * flare * max(0, math.sin(a * 5 + y * .5 + .3)) ** 1.5
    lump = .06 * noise.noise(Vector((math.cos(a) * 1.4, y * 1.1, math.sin(a) * 1.4)))
    hole = -.30 * dent * math.exp(-((math.cos(a - HA) - 1) * 13) ** 2 - ((y - HY) / .15) ** 2) if math.cos(a - HA) > .6 else 0
    rad = rad * (1 + ridge + lump) + hole + out
    return math.cos(a) * rad + .12 * math.sin(y * .6), y, math.sin(a) * rad + .1 * math.cos(y * .5)


HA, HY = math.radians(213), 1.62  # a hollow, on the side that faces the nest
YS = [-5, -3, -1.2, -.45] + [-.24 + .14 * i for i in range(39)] + [6.2, 8]  # even where anybody sees it, since the bark is laid on row by row
girth = lambda u, v: (lambda y: trunk(2 * math.pi * u + .16 * y + .35 * math.sin(y * 1.1), y))(YS[round(v * (len(YS) - 1))])  # the grain winds up it
tr.sheet(girth, 66, len(YS) - 1, "old_oak", uv_scale=(1, (len(YS) - 1) * .14 / 3.9))
heart_of = lambda y: Vector((.12 * math.sin(y * .6), y, .1 * math.cos(y * .5)))


def hollow_at(co):
    """How far from the middle of the hollow, of the size of its mouth."""
    o = heart_of(co.y)
    a = (math.atan2(co.z - o.z, co.x - o.x) - HA + math.pi) % (2 * math.pi) - math.pi
    return math.hypot(a / .205, (co.y - HY) / .158)


# A hole right through the bark, and a healed lip over the edge of it that goes on in as the walls of the hollow.
bmesh.ops.delete(tr.bm, geom=[f_ for f_ in tr.bm.faces if hollow_at(f_.calc_center_median()) < 1.0 or min(hollow_at(v.co) for v in f_.verts) < .98], context="FACES")
tr.bm.normal_update()
rind_ = BVHTree.FromBMesh(tr.bm)


def bark(a, y, out=0):
    """A place on the bark as it is made, and not as it was worked out, and which way it faces."""
    o, d = heart_of(y), Vector((math.cos(a), 0, math.sin(a)))
    hit, face_, *_ = rind_.ray_cast(o + d * 2.5, -d, 2.4)
    if hit is None:
        hit, face_ = Vector(trunk(a, y, .03)), d
    face_ = face_ if face_.dot(d) > 0 else -face_
    return hit + d * out, (face_ + d).normalized()


def on_trunk(q, out=0):
    q = Vector(q) - Vector((TR[0], 0, TR[1]))
    o = heart_of(q.y)
    hit, face_ = bark(math.atan2(q.z - o.z, q.x - o.x), q.y, out)
    if hollow_at(hit) < 1.75:  # over the lip, not under it
        hit += face_ * .055 * min(1, (1.75 - hollow_at(hit)) * 3)
    return hit + Vector((TR[0], 0, TR[1])), face_


ROLL = ((2.45, -.060), (2.05, .006), (1.70, .022), (1.38, .040), (1.14, .046), (1.00, .030), (.92, -.010), (.90, -.065), (.90, -.12), (.93, -.18), (.80, -.235), (.45, -.27), (0, -.28))


def lip(u, v):
    """Bark that has closed over the edge of a wound in rolls, and gone on in, and behind it where the wood has rotted away."""
    (k, out), t = ROLL[round(v * (len(ROLL) - 1))], 2 * math.pi * u
    k *= 1 + (.07 * math.sin(2 * t + 1) + .05 * math.sin(5 * t)) * max(0, min(1, k - .5))
    k *= 1 + .09 * max(0, -math.sin(t)) * (.85 < k < 1.2 and out > -.05)  # one can see over the sill of it
    y = HY + .158 * math.sin(t) * k
    return trunk(HA + .205 * math.cos(t) * k, max(y, HY - .124) if out < -.06 and v < .99 and v > .4 else y, out * (1 + (.30 * math.sin(3 * t + .5) + .15 * math.sin(7 * t)) * (out > 0)))


def inward(co):
    """Its angle round the tree, and how deep it is under the bark."""
    o = heart_of(co.y)
    a = math.atan2(co.z - o.z, co.x - o.x) % (2 * math.pi)
    x, _, z = trunk(a, co.y)
    return a, math.hypot(x - o.x, z - o.z) - math.hypot(co.x - o.x, co.z - o.z)


def in_hollow(co):
    """Bark outside, bare wood where it turns in, and dark behind."""
    deep_, h = inward(co)[1], hollow_at(co)
    q = mix("#ffffff", "#d8bc94", max(0, min(1, (1.75 - h) * 1.6)))
    return mix(mix(q, "#8a6a49", max(0, min(1, deep_ * 14 + .35))), "#1b110a", max(0, min(1, (deep_ - .03) * 6)))


def grown(co):
    """The bark of the tree goes on over the lip, and then in."""
    a, deep_ = inward(co)
    h = max(1e-6, hollow_at(co))
    d = max(0, .046 + deep_) * max(0, min(1, (1.25 - h) * 6))
    return ((a - .16 * co.y - .35 * math.sin(co.y * 1.1)) / (2 * math.pi) * 3.9 - (a - HA) / .205 / h * d, co.y + .80 - (co.y - HY) / .158 / h * d)


tr.sheet(lambda u, v: lip(1 - v, u), len(ROLL) - 1, 36, "old_oak", uv_all=grown, colour=in_hollow)
floor_ = lambda dq, out, s: trunk(HA + dq, HY - .124 + s, out)
for dq, out, c, s in ((-.090, -.075, "brass", .021), (.012, -.105, "cherry", .025), (.098, -.060, "copper", .018)):  # what has been put away in it
    tr.ball(s, floor_(dq, out, s * .97), c, seg=14)
# Its limbs. Everything that hangs in here hangs from them.
limb(tr, [(q[0] - TR[0], q[1], q[2] - TR[1]) for q in ((2.12, 2.35, 5.45), (1.95, 2.85, 5.95), (1.72, 3.22, 6.75), (1.55, 3.42, 7.55), (1.50, 3.40, 8.2))], [.21, .155, .115, .085, .045], 12, 4)
limb(tr, [(q[0] - TR[0], q[1], q[2] - TR[1]) for q in ((1.64, 3.35, 7.1), (1.95, 3.26, 7.65), (2.35, 3.08, 8.35), (2.42, 3.05, 8.47))], [.07, .052, .036, .03], 9, 4)
limb(tr, [(q[0] - TR[0], q[1], q[2] - TR[1]) for q in ((1.95, 2.55, 5.3), (1.25, 3.05, 5.75), (.35, 3.42, 6.45), (-.65, 3.52, 7.25), (-1.6, 3.38, 8.0), (-2.30, 3.22, 8.42))], [.23, .17, .13, .11, .085, .06], 12, 4)
limb(tr, [(q[0] - TR[0], q[1], q[2] - TR[1]) for q in ((2.2, 2.75, 5.2), (2.75, 3.25, 4.75), (3.15, 3.55, 4.05), (3.2, 3.62, 3.4))], [.17, .12, .08, .04], 12, 4)
limb(tr, [(q[0] - TR[0], q[1], q[2] - TR[1]) for q in ((.55, 3.36, 6.3), (.40, 3.62, 5.75), (.05, 3.88, 5.35))], [.07, .045, .02], 9, 4)
for k in range(4):  # somebody has been sharpening something
    a, y0_, y1_ = math.radians(248 + 5.5 * k), 1.50 + .03 * k, 1.20 + .03 * k + (0, .05, .02, .09)[k]

    def gouge(u, v, a=a, y0_=y0_, y1_=y1_, k=k):
        """A groove down to the pale wood, its sides torn up a little."""
        s, t = (u - .5) * 2, v
        wide = .011 * max(.05, math.sin(math.pi * t)) ** .6
        o, _ = bark(a + .10 * t + s * wide / .60, y0_ + (y1_ - y0_) * t, (.0012, .0050, .0022)[min(2, round((1 - abs(s)) * 3))])
        return o
    mid_a = lambda y, a=a, y0_=y0_, y1_=y1_: a + .10 * (y - y0_) / (y1_ - y0_)
    pale = lambda co, mid_a=mid_a: (lambda o: mix("#4a3626", mix("#a08565", "#3a281b", max(0, 1 - o / .0035)), max(0, min(1, (.0092 - o) / .003))))(abs(math.atan2(co.z - heart_of(co.y).z, co.x - heart_of(co.y).x) + 2 * math.pi - mid_a(co.y)) * .60)
    tr.sheet(lambda u, v: gouge(1 - u, v), 6, 10, "heart", colour=pale)
# A collar of moss where it comes through the floor, and of bark where it goes out.
mossy = r.part("moss", lm=1)
MOSSES = ("#e9f0c4", "#a9bf86", "#c9c98a", "#8fa876")


def lumpy(co, own=0):
    q = noise.noise(co * 5) + .5 * noise.noise(co * 13)
    return mix(mix(MOSSES[1], MOSSES[0], max(0, min(1, .5 + q))), MOSSES[2], max(0, noise.noise(co * 2.3 + Vector((9, 0, 0)))) * .9)


def pad(u, v):
    """A collar of it, that has crept further over the floor in some places than in others and is thin at its edge."""
    a = 2 * math.pi * u
    x, _, z = trunk(a, .05)
    d = Vector((math.cos(a), math.sin(a), 0))
    wide = .13 + .30 * max(0, .35 + noise.noise(d * 1.7 + Vector((0, 0, 4)))) + .10 * noise.noise(d * 5) + .04 * noise.noise(d * 14)
    q = 1 + max(.05, wide) / math.hypot(x, z) * v * 1.25 - .10 * (v < .01)  # and in under the bark, that leans away from it
    q_ = Vector((x * q, 0, z * q))
    # Cushions of it, that have run into each other: round on top, with a crease wherever two meet.
    clump = lambda k, o: max(0, 1 - 2.6 * abs(noise.noise(q_ * k + Vector((o, 0, 0)))))
    high = (.060 * (1 + .6 * noise.noise(d * 4)) * (1 - v ** 1.6) + (.030 * clump(5.2, 3) + .012 * clump(13, 8)) * (1 - v ** 5)) * min(1, .55 + 3 * wide)
    return TR[0] + x * q * .985, max(-.004 if v > .99 else .004, high) - .006 * (v > .99), TR[1] + z * q * .985


def cushion(co):
    """Yellow-green on top, where it grows, and brown down in the creases."""
    return mix(mix("#6d6a3c", lumpy(co), max(0, min(1, co.y * 26))), "#f4f6c4", max(0, min(.7, (co.y - .055) * 14)))


mossy.sheet(lambda u, v: pad(-u, v), 92, 8, "moss_pad", colour=cushion)
own = random.Random(12)
for k in range(7):  # cushions of it, a little way out
    a = own.uniform(0, 6.283)
    x, _, z = trunk(a, .02, own.uniform(.05, .30))
    mossy.ball(own.uniform(.05, .10), (TR[0] + x, .0, TR[1] + z), "moss_pad", (1, own.uniform(.35, .6), 1), 12, rough=.45, colour=cushion)
yr = lambda a: (lambda q: (TR[0] + q[0], roof_h(TR[0] + q[0], TR[1] + q[2]) - .02, TR[1] + q[2]))(trunk(a, roof_h(TR[0] + math.cos(a) * .55, TR[1] + math.sin(a) * .55), .02))
for k in range(2):  # and an old rope round it where it goes out, to keep the rain from running down
    coil = [yr(2 * math.pi * i / 32) for i in range(32)]
    cord(mossy, [(x, y - .030 - .050 * k + .006 * math.sin(i * .9 + k * 2), z) for i, (x, y, z) in enumerate(coil + coil[:1])], .028, 5)

# -- the nest. It is a bed the way a harbour is a car park ---------------------------------------------------------

nx, nz = -1.95, 5.35
nest = r.part("nest", (nx, 0, nz), solid=True, lm=0)
OVAL = .92


def bed(rad):
    """How high the inside of the nest stands, so far from its middle."""
    return .40 + .30 * max(0, min(1, (rad - .72) / .42)) ** 1.6


def bowl(u, v):
    a = 2 * math.pi * u
    rad, y = [(1.02, 0), (1.18, .13), (1.24, .30), (1.21, .47), (1.15, .59), (1.10, .57), (1.085, .47)][round(v * 6)]
    rad *= 1 + .035 * math.sin(a * 5 + y * 3) + .03 * noise.noise(Vector((math.cos(a) * 2, y * 4, math.sin(a) * 2)))
    return math.cos(a) * rad, y, math.sin(a) * rad * OVAL


nest.sheet(bowl, 36, 6, "withy", uv_all=lambda co: (co.y * 1.2, math.atan2(co.z, co.x) * 1.2), colour="#3d2d21")
own = random.Random(9)
for i in range(330):
    # Every stick goes in and out between its neighbours, and rises a little as it goes round. The stout ones were laid first,
    # and what was thin enough to push in went in afterwards, so that is what sticks out.
    thin = i >= 150
    lay = (i % 150 + own.random()) / 150 if not thin else own.random()
    a, span_, way_ = own.uniform(0, 6.283), own.uniform(.45, .95) if thin else own.uniform(.6, 1.35), own.choice((-1, 1))
    y0 = .03 + .60 * lay
    out = 1.10 + .19 * math.sin(min(1, .12 + lay * .95) * math.pi) + (own.uniform(.02, .075) if thin else own.uniform(-.03, .05))
    rise, n, ph = own.uniform(-.16, .20) if thin else own.uniform(-.05, .09), 4, own.uniform(0, 6)
    free = own.uniform(.05, .20) if i % (2 if thin else 6) == 0 else 0  # an end that never was tucked in
    pts = []
    for k in range(n + 1):
        t = k / n
        q = a + way_ * span_ * t
        rad = out + .035 * math.sin(ph + t * 7) + free * t ** 3
        y = max(.018, min(.72, y0 + rise * t + .016 * math.sin(ph + t * 9) + free * .4 * t ** 3))
        if math.cos(q) > 0 and -.62 < math.sin(q) * rad * OVAL < .56:  # what the blanket hangs over, it presses down
            y = min(y, .63)
            rad = min(rad, 1.315 - max(0, y - .47) * .75)
        pts.append((math.cos(q) * rad, y, math.sin(q) * rad * OVAL))
    s = own.uniform(.55, 1.15)
    size = [.0045 * s, .0062 * s, .0066 * s, .0048 * s, .0018 * s] if thin else [.011 * s, .018 * s, .019 * s, .015 * s, .005 * s]
    c = mix(own.choice(STICKS), own.choice(STICKS), own.random() * .6)
    nest.tube(pts, size, "withy", seg=3 if thin or i % 3 == 0 else 5, caps=not thin, colour=lambda co, c=c: mix("#33261c", c, max(.25, min(1, .35 + co.y * 1.3 + (math.hypot(co.x, co.z / OVAL) - 1.18) * 4))))
    if i % 7 == 0:  # and here and there a side shoot
        p0, q = Vector(pts[-2]), a + way_ * span_ * .6
        end = p0 + Vector((math.cos(q + way_ * .8) * .10, own.uniform(.03, .10), math.sin(q + way_ * .8) * .10))
        nest.tube([tuple(p0), tuple((p0 + end) / 2 + Vector((0, .012, 0))), tuple(end)], [.006 * s, .0045 * s, .002], "withy", seg=3, colour=c)
for k in range(17):  # longer ones bent round the rim, over and under each other
    a, span_, ph, s = k * 2.4 + own.uniform(-.3, .3), own.uniform(1.5, 3.1), own.uniform(0, 6.283), own.uniform(.7, 1.25)
    n = round(span_ * 8)
    pts = []
    for i in range(n + 1):
        t = i / n
        q, w = a + span_ * t, ph + span_ * t * 5.5
        rad = 1.115 + .036 * math.cos(w) + (.05 * max(0, t - .85) / .15 if k % 3 == 0 else 0)
        pts.append((math.cos(q) * rad, .632 + .034 * math.sin(w) + .006 * math.sin(q * 3), math.sin(q) * rad * OVAL))
    c = mix(own.choice(STICKS), own.choice(STICKS), own.random() * .5)
    nest.tube(pts, [s * (.005 + .010 * math.sin(math.pi * min(1, .12 + i / n * .84)) + .0012 * math.sin(i * 1.9 + k)) for i in range(n + 1)], "withy", seg=5, colour=c)


def down(u, v):
    a, rad = -2 * math.pi * u, 1.095 * v
    x, z = math.cos(a) * rad, math.sin(a) * rad
    n = noise.noise(Vector((x * 5, z * 5, 3))) + .5 * noise.noise(Vector((x * 12, z * 12, 8)))
    tufts = .030 * max(0, noise.noise(Vector((x * 9, z * 9, 21)))) * min(1, max(0, rad - .45) * 3)  # least where one lies
    return x, bed(rad) - .02 + .028 * n * (1 - .4 * v) + tufts, z * OVAL


def lining(co):
    """Wool, pulled off fences by the look of it, and the breast feathers of something large: cream here, grey-brown there."""
    a, b = noise.noise(co * 3.1 + Vector((4, 0, 0))), noise.noise(co * 6 + Vector((0, 0, 9)))
    q = mix("#f3e9d6", "#cdb795", max(0, min(1, .35 + a * 1.5)))
    q = mix(q, "#a8937a", max(0, b - .12) * 1.6)
    return mix(q, "#6e5943", max(0, min(.75, (math.hypot(co.x, co.z / OVAL) - .93) * 4.5)))


r.mat("fleece", "#ffffff", tex="down", tile=.62, gloss=.05, wrap=.7)
nest.sheet(down, 44, 12, "fleece", colour=lining)
own = random.Random(61)
for i in range(38):  # small feathers in it, curled up at their edges
    a, rad = own.uniform(0, 6.283), 1.02 * math.sqrt(own.uniform(.10, 1))
    x, z = math.cos(a) * rad, math.sin(a) * rad * OVAL
    q, long = own.uniform(0, 6.283), own.uniform(.045, .085)
    n = noise.noise(Vector((x * 5, z / OVAL * 5, 3))) + .5 * noise.noise(Vector((x * 12, z / OVAL * 12, 8)))
    root = Vector((x, bed(rad) - .012 + .028 * n * (1 - .4 * rad / 1.095) + .030 * max(0, noise.noise(Vector((x * 9, z / OVAL * 9, 21)))) * min(1, max(0, rad - .45) * 3), z))
    go, side_ = Vector((math.cos(q), .22, math.sin(q))), Vector((-math.sin(q), own.uniform(-.25, .25), math.cos(q)))
    full = (.05, .40, .54, .50, .33, .04)
    nest.sheet(lambda v, u: root + go * (long * (v - .28 * v * v * .5)) + side_ * ((u - .5) * long * full[round(v * 5)] * 1.15) + Vector((0, long * (.10 * abs(2 * u - 1) * math.sin(math.pi * v) + .16 * v * v), 0)),
               5, 2, "plume", uv_scale=(.96, .235), uv_at=(.02, .0075 + own.choice((3, 3, 0)) / 4), colour=mix("#ffffff", "#d8c4a6", own.random()))


for (deg, d, c, s, t, roll, row_) in ((152, .80, "#a5643f", .52, .22, 5, 0), (193, .80, "#96643a", .45, .20, -7, 1), (118, .81, "#6c8f6c", .48, .21, -5, 2), (84, .80, "#6b93a3", .42, .19, 8, 3)):
    q = math.radians(deg)
    x, z = math.cos(q) * d, math.sin(q) * d * OVAL
    seat = In(nest, (x, 0, z), rot=(0, math.degrees(math.atan2(-x, -z)), 0))
    pillow(seat, (0, 0, 0), (-24, 0, roll), s, s * .94, t, row_, c, floor=bed(d) + .005)


own = random.Random(33)
HAY = ("#d8c089", "#b9a765", "#e6d6a8", "#9d9a5a", "#c4a670")
for i in range(210):  # dry grass between the sticks and the down, and wherever else it would go
    a, turn, long = own.uniform(0, 6.283), own.uniform(-1.3, 1.3) + (0 if i % 2 else math.pi), own.uniform(.12, .30)
    inner = i < 150
    rad, y = (own.uniform(.97, 1.10), .60 + own.uniform(-.02, .05)) if inner else (own.uniform(1.17, 1.30), own.uniform(.12, .55))
    root = Vector((math.cos(a) * rad, y, math.sin(a) * rad * OVAL))
    q = a + math.pi / 2 + turn * (.55 if inner else .25)
    go = Vector((math.cos(q), own.uniform(-.25, .22) if inner else own.uniform(-.5, .3), math.sin(q))).normalized()
    w, side_ = own.uniform(.0010, .0021), Vector((-go.z, own.uniform(-.4, .4), go.x)).normalized()
    fall, wave = own.uniform(.0, .07), own.uniform(-.03, .03)
    nest.sheet(lambda u, v: root + go * (long * v) + side_ * ((u - .5) * 2 * w * (1 - v ** 3) + wave * math.sin(v * 3)) - Vector((0, fall * v * v, 0)), 1, 3, "feather", colour=mix(own.choice(HAY), own.choice(HAY), own.random()))
for i in range(11):  # moss, pushed into the gaps
    a, y = own.uniform(0, 6.283), own.uniform(.10, .56)
    rad = 1.12 + .17 * math.sin(min(1, .12 + y / .62) * math.pi)
    nest.rock(own.uniform(.035, .065), (math.cos(a) * rad, y, math.sin(a) * rad * OVAL), "moss", (1, .7, 1), .6, 1, colour=lumpy)


def by_day(a, y, out=0):
    """A place on the outside of the nest, a degrees round it, and which way it faces."""
    a = math.radians(a)
    rad = 1.145 + .19 * math.sin(min(1, .12 + y / .62) * math.pi) + out
    return Vector((math.cos(a) * rad, y, math.sin(a) * rad * OVAL)), Vector((math.cos(a), 0, math.sin(a)))


# And what is blue, because somebody has a weakness for it: the tops of bottles, a button, a ribbon, a bit of string.
for a, y, tip_, c in ((-62, .47, 25, "#2f6fb0"), (-38, .30, -30, "#3f86c4"), (-8, .50, 15, "#2a5a96"), (-88, .24, 40, "#5aa0cf")):
    q, face_ = by_day(a, y)
    m = In(nest, tuple(q), rot=(90 + tip_ * .6, math.degrees(math.atan2(face_.x, face_.z)), tip_))
    m.lathe([(.0165, 0), (.0160, .003), (.0145, .0052), (.012, .0062), (0, .0064)], (0, 0, 0), "book", 21, facets=True, colour=c, caps=False)
    m.lathe([(0, .0012), (.0155, .0004), (.0165, 0)], (0, 0, 0), "steel", 21, caps=False)
q, face_ = by_day(-50, .41, .012)
m = In(nest, tuple(q), rot=(78, math.degrees(math.atan2(face_.x, face_.z)), 0))
m.lathe([(0, 0), (.017, 0), (.019, .002), (.0185, .005), (.015, .0045), (.013, .0032), (0, .0032)], (0, 0, 0), "book", 20, colour="#23528c")
RIB = [by_day(a, y, o)[0] for a, y, o in ((-96, .55, .03), (-84, .46, .05), (-75, .43, .012), (-66, .37, .055), (-57, .35, .012), (-47, .39, .05), (-38, .43, .015), (-31, .42, .06), (-27, .33, .075), (-26, .22, .085))]
rib_ = flow([tuple(q) for q in RIB], 4)
nest.sheet(lambda u, v: rib_[round(v * (len(rib_) - 1))] + Vector((0, (u - .5) * .022, 0)) + Vector((.004 * math.sin(v * 40), 0, .004 * math.cos(v * 33))) * (u - .5) * 2, 2, len(rib_) - 1, "plume", uv_all=(.60, .69), colour="#7fb4e6")
nest.tube([tuple(by_day(a, .56 + .02 * math.sin(a * .3), .035 + .02 * math.sin(a * .21))[0]) for a in range(-30, 24, 3)], .0025, "cloth_", seg=4, colour="#3d77b8")


def lies(x, z):
    """How high the down is there."""
    rad, n = math.hypot(x, z / OVAL), noise.noise(Vector((x * 5, z / OVAL * 5, 3))) + .5 * noise.noise(Vector((x * 12, z / OVAL * 12, 8)))
    return bed(rad) - .02 + .028 * n * (1 - .4 * min(1, rad / 1.095))


def throw(z, s):
    """The line a blanket takes from the middle of the nest over its rim, z along the nest, s from 0 to 1."""
    rim = lambda rad: math.sqrt(max(.01, rad * rad - (z / OVAL) ** 2))
    line = [(-.25, .37), (rim(.70), .37), (rim(.95), .52), (rim(1.05), .675), (rim(1.13), .70), (rim(1.25), .655), (rim(1.355), .52), (rim(1.375), .36), (rim(1.38), .22)]
    fine = flow([(x, y, 0) for x, y in line], 5)
    d = [0]
    for a, b in zip(fine, fine[1:]):
        d.append(d[-1] + (b - a).length)
    w = s * d[-1]
    i = max(j for j in range(len(d)) if d[j] <= w + 1e-9)
    if i >= len(fine) - 1:
        return fine[-1]
    return fine[i].lerp(fine[i + 1], (w - d[i]) / (d[i + 1] - d[i]))


def blanket(u, v):
    """v across it, u along it from the feet over the edge."""
    z = -.52 + .98 * v + .05 * math.sin(u * 5) + .02 * math.sin(v * 7 + u * 3)
    q = throw(z, u)
    hang = max(0, u - .66) / .34
    # It was not laid, it was dropped: soft ridges across the bed, and deep folds where it hangs.
    fold = .030 * max(0, math.sin(u * 13 + 2.2 * math.sin(v * 4) + 1.5 * noise.noise(Vector((u * 3, v * 3, 5))))) ** 3 * (1 - hang) * min(1, u * 9)
    fold += .013 * (1 + math.sin(v * 24 + u * 4 + 1.5 * math.sin(v * 5))) * (.10 + .9 * hang) + .008 * max(0, noise.noise(Vector((u * 7, v * 7, 1))))
    x, y = q.x + fold * hang * 1.6 + .004, q.y + fold * (1 - hang)
    if x * x + (z / OVAL) ** 2 < 1.08 ** 2:
        y = max(y, lies(x, z) + .010 + fold)
    return x, y, z + .03 * hang * math.sin(v * 12)


NU, NV_ = 40, 26
way_of = lambda u, v: (Vector(blanket(u + .01, v)) - Vector(blanket(u - .01, v))).cross(Vector(blanket(u, v + .01)) - Vector(blanket(u, v - .01))).normalized()
under = lambda u, v: tuple(Vector(blanket(u, v)) + way_of(max(.01, min(.99, u)), max(.01, min(.99, v))) * .007)
nest.sheet(lambda a, b: blanket(b, 1 - a), NV_, NU, "textile", uv_scale=(.496, .996), uv_at=(.002, .002))
nest.sheet(lambda a, b: under(.60 + .40 * b, a), NV_, 14, "textile", uv_scale=(.496, .398), uv_at=(.002, .600))  # as much of its other side as hangs
for run, n in ((lambda s, f: f(0, s), NV_), (lambda s, f: f(1, 1 - s), NV_), (lambda s, f: f(1 - s, 0), NU), (lambda s, f: f(s, 1), NU)):  # its hems
    nest.sheet(lambda a, b: run(a, blanket if b < .5 else under), n, 1, "cloth_", colour="#cbb88f")
for k in range(30):  # its fringe
    v = (k + .5) / 30
    p0 = Vector(blanket(1, v))
    nest.tube([tuple(p0 + Vector((-.002, .008, 0))), tuple(p0 + Vector((.004, -.03, .003))), tuple(p0 + Vector((-.003 if k % 2 else .008, -.062, -.002)))], [.0035, .0045, .002], "cloth_", seg=4, colour="#d8c594")
for x, z, y in ((-.35, -.1, 60), (.3, .3, -150)):
    r.spot("seat", (nx + x, .44, nz + z), (0, y, 0), name="nest", lie=True, text="Settle in")


def feather(p, at, rot, L, row, bend=.25, cup=.28):
    """A flight feather: one side broader than the other, and split where it has been leant on. row: which of the four in
    the sheet, from the bottom. cup: how far its edges hang, of its width."""
    m = place(at, rot)
    split = wood.uniform(.42, .72)
    ts = [0, .05, .13, .28, split - .10, split - .012, split, split + .025, (split + .83) / 2, .84, .92, .97, 1]

    def pt(u, v):
        s, t = (u - .5) * 2, ts[round(v * 12)]
        w = L * (.108 if s > 0 else .058) * min(1, .12 + (t / .20) ** .7) * (1 - max(0, (t - .72) / .28) ** 2.6) ** .6
        if s > 0 and round(v * 12) == 6:
            w *= .50
        return m @ Vector((s * w, -bend * L * t * t - s * s * w * cup + .0012, L * (t + .07 * abs(s) ** 1.5 * (1 - t) + (.02 * s * s if t < .05 else 0))))
    p.sheet(lambda a, b: pt(b, a), 12, 4, "plume", uv_scale=(.985, .235), uv_at=(.004, .0075 + row / 4))
    # Bent where the vane is, and thick enough to stand out of it on both sides for as long as it lasts.
    p.tube([tuple(m @ Vector((0, -bend * L * max(0, t) * t + .0012, L * t))) for t in (-.2, 0, .2, .4, .6, .8, .9, .94)], [.0026, .0038, .0037, .0035, .0033, .0031, .0029, .0003], "feather", seg=5, colour="#f3ead6")


def quill(p, L, row, own):
    """One that is held in a hand, so it is made as they grow: every row of its vane is a barb, that starts at the shaft and leans
    towards the tip, and where the vane has come apart it has done so between two of them. It lies along z, its tip that way, and
    bends a little to the side as they do. Somebody has cut it to write with."""
    n = 30
    back = lambda t: -.012 * L * t * t + .0016
    side_ = lambda t: .055 * L * max(0, t) ** 2
    wide = lambda t, s: L * (.106 if s > 0 else .052) * min(1, .16 + (t / .15) ** .75) * (1 - max(0, (t - .62) / .38) ** 2.3) ** .62
    for s in (1, -1):
        spots = [own.randint(5, 9), own.randint(14, 17), own.randint(21, 25)] if s > 0 else [own.randint(11, 19)]
        apart = {i: (own.uniform(.010, .026), own.uniform(.25, .62)) for i in spots}  # how far, and from where along the barb
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")

        def barb(i, gap=0, root=0, droop=0):
            t = (i / n) ** .93 * .972
            w, row_ = wide(min(1, t + .028), s) * (1 + .018 * math.sin(i * 1.7 + s) + .012 * math.sin(i * 4.1)), []
            for k in (0, .30, .62, .86, 1):
                open_ = max(0, (k - root) / (1 - root)) ** 1.3
                z = min(1.0, t + .090 * k ** 1.35 * (1 - t) ** .55 + gap * open_)
                row_.append((b.verts.new((side_(t) + s * (w * k + .0010), back(t) + .10 * w * math.sin(math.pi * k * .8) - .22 * k * k * w + droop * open_, L * z)), (.004 + .985 * z, .0075 + row / 4 + .235 * (.5 + s * k / 2))))
            return row_
        last = barb(0)
        for i in range(1, n + 1):
            torn, root = apart.get(i, (0, 0))
            now = barb(i, -torn * .45, root, -.003 * (torn > 0))
            for j in range(4):
                q = [last[j], now[j], now[j + 1], last[j + 1]]
                face = b.faces.new([v for v, _ in (q if s > 0 else q[::-1])])
                for l, (_, c) in zip(face.loops, q if s > 0 else q[::-1]):
                    l[uv].uv = c
            last = barb(i, torn * .55, root, .003) if torn else now
        p._take(b, "plume", place((0, 0, -.1)), uv="keep", soft_to=80)
    horn = lambda c: mix("#d2bb90", mix("#f7efdc", "#b89c7a", max(0, (c.z + .1) / L - .15)), max(0, min(1, ((c.z + .1) / L + .10) * 9)))
    # The shaft: square where the vane is, as they are, with a groove along the underside of it.
    line = [(-.015, .0041), (.08, .0040), (.20, .0036), (.36, .0031), (.52, .0026), (.68, .0020), (.83, .0014), (.93, .0008), (.985, .0003)]
    ring_ = ((1, .35), (.62, .95), (-.62, .95), (-1, .35), (-.8, -.8), (0, -.45), (.8, -.8))
    loft(p, [[(side_(t) + x * q, back(max(0, t)) + y_ * q, L * t - .1) for x, y_ in ring_] for t, q in line], "feather", caps=(False, True), colour=horn, soft_to=70)
    # The quill proper: hollow and like horn, scooped out underneath, and cut on both sides to a nib that is split.
    tube_ = [(-.002, .0042, 180), (-.03, .0044, 180), (-.075, .0044, 180), (-.118, .0041, 180), (-.124, .0041, 150), (-.132, .0041, 112), (-.142, .0040, 90), (-.152, .0040, 74), (-.160, .0039, 48), (-.168, .0038, 32), (-.182, .0036, 21), (-.196, .0034, 12), (-.200, .0034, 9)]

    def cut_(u, v, off=0, only=None):
        t, q, open_ = tube_[round(v * (len(tube_) - 1))]
        a = math.radians((u - .5) * 2 * open_)
        return math.sin(a) * (q + off), .0016 + math.cos(a) * (q + off), L * t - .1
    p.sheet(cut_, 12, len(tube_) - 1, "feather", soft_to=80, colour=lambda c: mix(horn(c), "#1d1a24", max(0, min(.92, (-(c.z + .1) / L - .176) * 70 + .3 * noise.noise(c * 300)))))
    p.sheet(lambda u, v: ((u - .5) * .0005, .0016 + .0041 - .0008 * v, L * (-.158 - .041 * v) - .1), 1, 3, "feather", colour="#15121a")
    for k in range(18):  # down, where the vane begins
        s, t, long = (1, -1)[k % 2], own.uniform(-.022, .045), own.uniform(.020, .038)
        lift, turn_ = own.uniform(-.003, .009), own.uniform(.35, 1.0)
        mid = lambda e: Vector((s * (.0025 + long * .75 * e), .0016 + lift * math.sin(e * 2.2), L * t - .1 + long * turn_ * e ** 1.7))
        w_ = lambda e: Vector((-.5 * s, 0, .8)) * long * .075 * math.sin(math.pi * min(1, e * .92 + .06))
        p.sheet(lambda u, v: mid(v) + w_(v) * (2 * u - 1), 1, 3, "feather", colour="#efe9dc")


FE = ((0,), (1,), (2,), (3,))
fl = r.part("shed_feathers")
for i in range(9):  # some are stuck in the rim
    a = math.radians((205, 228, 246, 262, 284, 300, 60, 40, 28)[i])
    out = math.degrees(math.atan2(math.cos(a), math.sin(a) * OVAL))
    feather(fl, (nx + math.cos(a) * 1.11, .665, nz + math.sin(a) * 1.11 * OVAL), (-46 + 9 * (i % 3), out + rng.uniform(-50, 50), rng.uniform(-20, 20)), rng.uniform(.24, .38), *FE[i % 4], bend=.22)
for x, z, y in ((-.35, 3.75, 30), (-1.5, 3.55, 110), (-3.1, 3.6, 200), (-.25, 6.4, 75), (.45, 2.6, -40), (-1.1, 7.35, 10)):  # and some never got that far
    feather(fl, (x, .0065, z), (0, y, 0), rng.uniform(.24, .36), *FE[int(x * 7) % 4], bend=-.03, cup=-.22)
for i in range(3):
    x, z = (.25, .45, .1)[i], (-.42, .12, .3)[i]
    g = r.part("quill", (nx + x, .453, nz + z), (0, 40 * i, 0), grab=dict(name="A very large feather", mass=.1, floats=True, tags_out=["Brush"]), touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35))
    wood.uniform(.42, .72)  # what feather() would have drawn
    quill(g, .5, FE[i][0], random.Random(60 + i))

# -- a wall for the things that were won -----------------------------------------------------------------------------


DOUBLE = ((1, 0, 0), (.90, .19, .19), (.46, .80, .74), (.37, .92, .82), (.30, .74, .87), (.17, .40, .94), (0, .30, 1), (-.17, .40, .94), (-.30, .74, .87), (-.37, .92, .82), (-.46, .80, .74), (-.90, .19, .19), (-1, 0, 0))
SINGLE = ((1, .72, .72), (.95, .96, .96), (.74, 1, 1), (.66, .74, .95), (.50, .44, .86), (.30, .44, .74), (.14, .66, .66), (.04, .72, .62), (-.86, .20, .17), (-1, 0, 0))


def blade(p, L, w, section, curve=0, fuller=.55, leaf=0, thick=.0035, tail=.10):
    """A blade up +y. section, from one side to the other: how far out, how thick where the groove is, and how thick past the end of
    it. Two edges, each ground a second time, with a fuller between two ridges; or a flat back, a fuller under it, and one edge."""
    ts = [0, *((.14, .30, .46) if curve or leaf else ()), *(fuller - tail * q for q in (1, .45, .10, 0)), *(((fuller + .87) / 2,) if curve else ()), .87, .915, .95, .98, 1]
    ts = sorted({round(t, 4) for t in ts if t <= fuller - tail or t >= fuller - tail - 1e-6})
    rings = []
    for t in ts:
        wide = max(.0007, w / 2 * (1 - .28 * t + leaf * math.sin(math.pi * min(1, t * 1.15)) ** 2) * min(1, ((1 - t) / .13) ** .62 if t > .87 else 1))
        deep = thick * (1 - .42 * t) * min(1, .16 + (1 - t) * 9)
        run = 0 if t >= fuller else min(1, ((fuller - t) / tail)) ** .5  # it ends round, and comes up as it ends
        x0, y = curve * t * t * L, -.004 + (L + .004) * t
        face_ = [(a, b1 * run + b2 * (1 - run)) for a, b1, b2 in section]
        rings.append([(x0 + wide * a, y, deep * b_) for a, b_ in face_] + [(x0 + wide * a, y, -deep * b_) for a, b_ in face_[::-1] if b_ > 1e-6])

    def steel(c):
        """Bright along the edges, where it was last on the stone, and a little darker down in the groove."""
        t = max(0, min(1, c.y / L))
        a = abs(c.x - curve * t * t * L) / max(.002, w / 2 * (1 - .28 * t))
        return mix(mix("#c3cacf", "#e6ebee", max(0, min(1, (a - .25) * 2.2))), "#aeb6bb", max(0, .5 * noise.noise(Vector((c.x * 60, c.y * 9, 3)))))
    loft(p, rings, "blade", colour=steel)


GRIP = [(.80, 0), (1, .12), (1.08, .38), (.98, .62), (.88, .85), (.82, 1)]


def fat(t):
    """How thick a grip is, so far down it."""
    return next(q0 + (q1 - q0) * (t - t0) / (t1 - t0) for (q0, t0), (q1, t1) in zip(GRIP, GRIP[1:]) if t <= t1)


def wound(p, L, thick, turns, mat, across, **k):
    """A grip below the guard with something wound round it from one end to the other: across it, from where one turn begins to
    where the next does, (how far, how high)."""
    def lay(u, v):
        s, (o, lift) = u * (turns + 1), across[round(v * (len(across) - 1))]
        t = max(0, min(1, (s - 1 + o) / turns))
        a = -math.tau * s
        return math.cos(a) * (thick * fat(t) + lift), -L * t, math.sin(a) * (thick * fat(t) * .78 + lift)
    p.sheet(lay, (turns + 1) * 12, len(across) - 1, mat, **k)


def collar(p, L, thick, t, mat, h_=.0028, out=.0024):
    """A ring round a grip, where one thing on it ends and the next begins."""
    q = thick * fat(t) + .0002
    prof = [(q, -h_), (q + out, -h_ * .55), (q + out, h_ * .55), (q, h_)]
    p.sheet(lambda u, v: (lambda a, e: (math.cos(a) * e[0], -L * t + e[1], math.sin(a) * (e[0] - thick * fat(t) * .22)))(math.tau * u, prof[round(v * 3)]), 18, 3, mat, soft_to=70)


def peen(p, y, q=1):
    """Where the tang comes out under the pommel, and has been hammered over a washer, so that nothing of it can come off."""
    p.lathe([(0, -.0060), (.0024, -.0056), (.0044, -.0040), (.0050, -.0020), (.0044, -.0012), (.0082, -.0012), (.0088, 0), (.0088, .0030)], (0, y, 0), "iron", 14, scale=q, caps=False)


STRAP = ((0, .0002), (.12, .0016), (.62, .0012), (1.02, .0002))  # leather, one turn lying on the edge of the last


def arming(p):
    blade(p, .84, .056, DOUBLE, fuller=.62)
    q = [(-.1215, .0145), (-.1205, .0140), (-.115, .012), (-.085, .001), (-.035, -.002), (.035, -.002), (.085, .001), (.115, .012), (.1205, .0140), (.1215, .0145)]
    loft(p, [oval((x, y, 0), (0, h_, 0), (0, 0, h_ * .9), 16) for (x, y), h_ in zip(q, (.0050, .0100, .013, .0085, .0095, .0095, .0085, .013, .0100, .0050))], "brass")
    p.box((.052, .024, .026), (0, 0, 0), "brass", bevel=.005, segments=2)
    wound(p, .110, .0155, 7, "grip", STRAP)
    for t in (.115, .96):
        collar(p, .110, .0155, t, "brass_line")
    loft(p, [oval((0, y_, 0), (.0135 * q, 0, 0), (0, 0, .0115 * q), 18) for q, y_ in ((.96, -.106), (1.14, -.110), (1.10, -.115), (.9, -.119), (.9, -.127))], "brass")
    p.lathe([(0, -.0112), (.0135, -.0112), (.0146, -.0126), (.0172, -.0130), (.0212, -.0106), (.0252, -.0050), (.0262, 0), (.0252, .0050), (.0212, .0106), (.0172, .0130), (.0146, .0126), (.0135, .0112), (0, .0112)], (0, -.148, 0), "brass", 32, rot=(90, 0, 0))
    for s in (-1, 1):
        p.lathe([(.0125, 0), (.011, .0026), (.0082, .0042), (.0045, .0052), (0, .0056)], (0, -.148, s * .011), "cherry", 24, rot=(90 * s, 0, 0), caps=False)
    peen(p, -.1748)


def longsword(p):
    blade(p, 1.04, .062, DOUBLE, fuller=.46)
    q = [(-.17, -.020), (-.14, -.013), (-.07, -.003), (0, 0), (.07, -.003), (.14, -.013), (.17, -.020)]
    loft(p, [oval((x, y, 0), (0, h_, 0), (0, 0, h_), 16) for (x, y), h_ in zip(q, (.008, .0075, .009, .013, .009, .0075, .008))], "iron")
    for s in (-1, 1):
        p.ball(.0135, (s * .172, -.021, 0), "iron", seg=16)
    p.lathe([(.013, -.018), (.021, -.012), (.022, .008), (.016, .016)], (0, 0, 0), "iron", 24, scale=(1, 1, .7))
    wound(p, .21, .0155, 10, "leather", STRAP)
    for t, h_ in ((.10, .0026), (.475, .0024), (.50, .0036), (.525, .0024), (.965, .0026)):  # three together, for between the hands
        collar(p, .21, .0155, t, "ink", h_, .0030 if t == .50 else .0024)
    p.lathe([(0, -.058), (.0085, -.0575), (.0145, -.0550), (.0205, -.0480), (.0238, -.0400), (.0240, -.0345), (.0222, -.0260), (.0180, -.0160), (.0148, -.0085), (.0130, -.004), (.0146, -.0010), (.0146, .0020), (.013, .004)], (0, -.208, 0), "iron", 28, scale=(1, 1, .8))
    p.lathe([(.0095, -.0030), (.0095, .0006), (.0080, .0012), (.0072, .0004)], (0, -.244, .0180), "brass_line", 20, rot=(90, 0, 0), caps=False)
    p.lathe([(.0076, -.002), (.0072, .0010), (.0050, .0030), (.0026, .0040), (0, .0043)], (0, -.244, .0180), "green_gem", 20, rot=(90, 0, 0), caps=False)
    peen(p, -.2655)


def cutlass(p):
    blade(p, .68, .037, SINGLE, curve=.095, fuller=.72, leaf=.16, thick=.0040)
    # A cup, and a bow from it round the knuckles, on the side of the edge, to the pommel.
    p.lathe([(.012, -.004), (.040, -.007), (.055, -.020), (.0575, -.019), (.043, -.0035), (.014, .003)], (-.008, 0, 0), "brass_dull", 32, scale=(1.25, 1, .85))
    p.curve([(-.070, -.018, 0), (-.079, -.055, 0), (-.062, -.105, 0), (-.014, -.134, 0)], [.0045, .007, .0065, .0045], "brass_dull", seg=10, steps=5)
    p.curve([(.055, -.015, 0), (.078, -.006, 0), (.088, .012, 0)], [.008, .006, .008], "brass_dull", seg=10, steps=4)
    wound(p, .118, .0145, 7, "ink", ((0, -.0004), (.30, .0013), (.70, .0013), (1, -.0004)))
    pts, n = [], 7 * 11
    for i in range(n + 1):  # wire, down in the groove
        t, a = i / n, -math.tau * 7 * i / n
        pts.append((math.cos(a) * (.0145 * fat(t) + .0005), -.118 * t, math.sin(a) * (.0145 * fat(t) * .78 + .0005)))
    p.tube(pts, .0012, "brass_line", seg=4, _smooth=True)
    p.lathe([(0, -.0225), (.0085, -.0220), (.0142, -.0190), (.0188, -.0125), (.0198, -.0065), (.0188, .0010), (.0150, .0062), (.012, .009), (.0138, .0115), (.0144, .0150), (.0132, .0182), (.009, .0190)], (0, -.134, 0), "brass_dull", 28, caps=False)
    ring(p, (-.008, -.0195, 0), Vector((.0565 * 1.25, 0, 0)), Vector((0, 0, .0565 * .85)), .0021, "brass_dull", 42, 6)  # its rim, rolled
    p.ball(.0098, (.0885, .015, 0), "brass_dull", seg=14)
    for s in (-1, 1):
        p.lathe([(.0088, -.004), (.0084, .0010), (.0060, .0034), (.0032, .0046), (0, .0050)], (0, -.1405, s * .0178), "amber_gem", 20, rot=(90 * s, 0, 0), caps=False)
    peen(p, -.1558)


wall3 = W(r.part("pegs"), 3)
for f_, y, t, L, make, low, reach_, wide in ((.27, 1.40, -22, .84, arming, -.0215, .052, .026), (.53, 1.42, 5, 1.04, longsword, -.0215, .060, .028), (.78, 1.48, 25, .68, cutlass, -.026, .044, .0185)):
    s = ln(3) * f_
    way3 = along(plan[3], plan[4], 0)[2]
    p = r.part("sword", W(frame, 3).q(s, y, .062), (0, way3, t), grab=dict(name="Sword", mass=1.2, tags_out=["Weapon", "DamageSharp"], sounds=["metal_0", "metal_1", "metal_2"], tip=[0, L * .7, 0], radius=.2, home_after=30), turned=True, smooth_angle=34)
    make(p)
    # It stands on two pegs under the guard, and leans on a third.
    here = In(wall3, (s, y, 0), rot=(0, 0, t))
    down_ = here.m.to_3x3().inverted() @ Vector((0, -1, 0))
    side = math.copysign(1, down_.x)
    up_, bend_ = L * .6, .095 * .36 * L if make is cutlass else 0
    for x, y_ in ((-reach_, low), (reach_, low), (side * (wide + .009) + bend_, up_)):
        here.lathe([(.0105, -.01), (.0095, .080), (.0125, .090), (.0115, .099), (0, .103)], (x, y_, 0), "twig_pale", 12, rot=(90, 0, 0))
        here.lathe([(.021, 0), (.021, .004), (.016, .009), (.0105, .010)], (x, y_, 0), "twig", 12, rot=(90, 0, 0), caps=False)

def slivers(p, at, spread, count, mat, own, size=.05, thick=.004, **kw):
    """Bits of it, lying where they fell. spread is how far, x and z."""
    for _ in range(count):
        s, a = size * own.uniform(.45, 1.2), own.uniform(0, 6)
        o = [(math.cos(a + t) * s * own.uniform(.5, 1), math.sin(a + t) * s * own.uniform(.35, .8)) for t in (0, 1.9, 3.9)]
        p.prism(o, thick, (at[0] + own.uniform(-1, 1) * spread[0], at[1] + .0005, at[2] + own.uniform(-1, 1) * spread[1]), mat, (own.uniform(0, 1.5), 0, own.uniform(0, 1.5)), **kw)


# Something to try them on. It hangs from the tree by a twine, in a net.
hung = r.part("hangings")
def noose(c, rad, end, thick=.009):
    """Twine twice round a branch at c, which runs level enough, and down to end."""
    c, end = Vector(c), Vector(end)
    for k in (-1, 1):
        loop(hung, c + Vector((k * thick, 0, k * thick)), Vector((-.707, 0, .707)) * (rad + thick * .6), Vector((0, rad + thick * .6, 0)), thick, 15, 5)
    low_ = c + Vector((0, -rad - thick, 0))
    for k in (0, 1):  # the knot
        loop(hung, low_ + Vector((0, -.002 - thick * 1.5 * k, 0)), Vector((thick * 1.25, thick * .5, 0)), Vector((0, -thick * .4, thick * 1.25)), thick * .85, 10)
    cord(hung, [tuple(low_), tuple(end + Vector((0, -.012, 0)))], thick * .8)


gp = r.part("gourd", (1.55, 3.35, 7.55), smooth_angle=60, swing=dict(sounds=["wood_0", "wood_1"], volume=.4, stiffness=10, damping=.6, push=22, limit=35, size=[.34, .5, .34], at_local=[0, -1.55, 0]),
            shatter=dict(of="wood", open=True, broken="gourd_broken", blow=2.4, count=26, shardcolour="#e8b45c"))
noose((1.55, 3.42, 7.55), .085, (1.55, 3.35, 7.55))
rope(gp, (0, .01, 0), (0, -1.186, 0), .010)
PROF = [(0, -1.865), (.035, -1.866), (.085, -1.855), (.14, -1.825), (.178, -1.775), (.190, -1.715), (.180, -1.65), (.148, -1.575), (.105, -1.505), (.076, -1.455), (.070, -1.42), (.078, -1.385), (.086, -1.35), (.080, -1.31), (.058, -1.275), (.030, -1.255), (.018, -1.235), (.014, -1.215), (0, -1.21)]
PROF = [(max(0, q.x), q.y) for q in flow([(a, b, 0) for a, b in PROF[:14]], 2)] + PROF[14:]  # rounder than that
def girl(y):
    for (r0, y0), (r1, y1) in zip(PROF, PROF[1:]):
        if y0 - 1e-9 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / max(1e-6, y1 - y0)
    return .01
gp.sheet(lambda u, v: (lambda a, q: (math.cos(a) * q[0] * (1 + .018 * math.sin(a * 9)), q[1], math.sin(a) * q[0] * (1 + .018 * math.sin(a * 9))))(2 * math.pi * u, PROF[round(v * (len(PROF) - 1))]), 32, len(PROF) - 1, "gourd_skin", colour=lambda c: mix("#ecb558", "#93a044", max(0, min(1, (c.y + 1.33) * 7 + .25 * math.sin(math.atan2(c.z, c.x) * 9)))))
def rind(a, y):
    """How far out the skin is there, on the flats that it is made of."""
    k = a / math.tau * 32
    (x0, z0), (x1, z1) = [(math.cos(b) * q, math.sin(b) * q) for b in (math.tau * math.floor(k) / 32, math.tau * (math.floor(k) + 1) / 32) for q in (girl(y) * (1 + .018 * math.sin(b * 9)),)]
    return (x0 * (z1 - z0) - z0 * (x1 - x0)) / max(1e-9, math.cos(a) * (z1 - z0) - math.sin(a) * (x1 - x0))


def on_rind(a, y, lift):
    """A place so far off the skin, straight out from it, also where it turns under."""
    q0, q1 = Vector((girl(y - .004) if y > -1.861 else .004, y - .004)), Vector((girl(y + .004), y + .004))
    n_ = Vector((q1.y - q0.y, q0.x - q1.x)).normalized() * lift
    k = rind(a, -1.7) / girl(-1.7)
    return Vector((math.cos(a) * (girl(y) * k + n_.x), y + n_.y, math.sin(a) * (girl(y) * k + n_.x)))


# A net of twine: sixteen of them, half going round one way and half the other, and a knot wherever two meet.
NET = (-1.8655, -1.832, -1.745, -1.650, -1.555, -1.450, -1.345, -1.262)
for k in range(8):
    for way in (1, -1):
        pts = []
        for j, (y0, y1) in enumerate(zip(NET, NET[1:])):
            for e in (0, .5):
                pts.append(on_rind((k + way * (j + e) / 2) * math.tau / 8, y0 + (y1 - y0) * e, .0040 + way * .0006))
        q = (k + way * 3.5) * math.tau / 8
        pts += [on_rind(q, NET[-1], .0046)] + [Vector((math.cos(q + way * d) * rad, y, math.sin(q + way * d) * rad)) for d, rad, y in ((.08, .0245, -1.238), (.2, .0195, -1.208), (.3, .0110, -1.182))]
        cord(gp, [tuple(p_) for p_ in pts], .0040, 4)
for j in range(1, 7):
    for k in range(8):
        gp.ball(.0074 if j < 5 else .0064, tuple(on_rind((k + j / 2) * math.tau / 8, NET[j], .0046)), "laid", (1, .85, 1), 5, uv_all=(.3, .02), colour="#d8cdb8")


def bound(p):
    """Where the net is gathered up, and the end of the rope is whipped on to it."""
    for k in range(3):
        q = .0152 + .0010 * math.sin(k * 2.2)
        loop(p, (0, -1.194 + k * .0088, 0), (q, .0012, 0), (0, -.0010, q), .0050, 12, 5)


bound(gp)
gp.ball(.0125, (0, -1.8715, 0), "laid", (1, .72, 1), 10, uv_all=(.3, .02), colour="#d8cdb8")
for k in range(5):  # its ends
    a = k * 1.257
    cord(gp, [(.004 * math.cos(a), -1.874, .004 * math.sin(a)), (.009 * math.cos(a), -1.898, .009 * math.sin(a)), (.012 * math.cos(a + .2), -1.916, .012 * math.sin(a + .2)), (.015 * math.cos(a + .4), -1.934 - .008 * (k % 3), .015 * math.sin(a + .4))], .0032, 5)
for a, y, long, lean in ((205, -1.69, .11, 30), (228, -1.74, .085, -22), (188, -1.60, .06, 12), (215, -1.36, .05, -35), (250, -1.66, .09, 48)):
    # Cuts, open to the pale inside.
    q, li = math.radians(a), math.radians(lean)
    for wide, mat, lift in ((.0088, "gourd_in", .0022), (.0036, "twig", .0036)):
        def cut(u, v):
            t = (v - .5) * 2
            e = (u - .5) * wide * 2 * math.sqrt(max(0, 1 - t * t))
            yy = y + (t * long / 2) * math.cos(li) - e * math.sin(li)
            h_ = q + ((t * long / 2) * math.sin(li) + e * math.cos(li)) / max(.05, girl(yy))
            rad = rind(h_, yy) + lift
            return math.cos(h_) * rad, yy, math.sin(h_) * rad
        gp.sheet(lambda u, v: cut(u, v), 2, 7, mat)

# And when somebody has. What there is of the neck is still in its net; the rest is on the boards.
own = random.Random(3)
gb = r.part("gourd_broken", (1.55, 3.35, 7.55), loose=True, smooth_angle=60)
rope(gb, (0, .01, 0), (0, -1.186, 0), .010)
bound(gb)
jag = [-1.47 + own.uniform(-.075, .055) for _ in range(16)]
skin_ = lambda c: mix("#ecb558", "#93a044", max(0, min(1, (c.y + 1.33) * 7 + .25 * math.sin(math.atan2(c.z, c.x) * 9))))
for way in (1, -1):
    def neck(u, v):
        y = jag[round(u * 16) % 16]
        y += (-1.212 - y) * v
        a, q = math.tau * u * way, girl(y) - (0 if way > 0 else .007)
        return math.cos(a) * q, y, math.sin(a) * q
    jag = jag if way > 0 else [jag[-i % 16] for i in range(16)]
    gb.sheet(neck, 16, 5, "gourd_skin" if way > 0 else "gourd_in", **(dict(colour=skin_) if way > 0 else {}))
a_ = lambda i: math.tau * (i % 16) / 16
panel(gb, [[(math.cos(a_(i)) * (girl(jag[-i % 16]) - d), jag[-i % 16], math.sin(a_(i)) * (girl(jag[-i % 16]) - d)) for i, d in ((k, 0), (k + 1, 0), (k + 1, .007), (k, .007))] for k in range(16)], "gourd_in", lambda c: (0, -1, 0), soft=40, colour="#f7dfa8")
# The net held on to nothing: it hangs long and slack, still tied at the bottom.
slack = random.Random(9)
sag = lambda a, y, d: (math.cos(a) * d + .010 * math.sin(y * 9), y, math.sin(a) * d + .008 * math.sin(y * 7 + 1))
for k in range(8):
    a, e = k * math.pi / 4, math.pi / 8
    knot = [sag(a + (e if j % 2 else 0), y + .012 * math.sin(k * 2.1 + j), d) for j, (y, d) in enumerate(((-1.40, .078), (-1.53, .094), (-1.67, .070), (-1.80, .040)))]
    left_ = sag(a - e, -1.53 + .012 * math.sin((k - 1) * 2.1 + 1), .094)
    low_ = sag(a - e, -1.80 + .012 * math.sin((k - 1) * 2.1 + 3), .040)
    for pts in ([(math.cos(a) * .0110, -1.182, math.sin(a) * .0110), (math.cos(a) * .0195, -1.208, math.sin(a) * .0195), (math.cos(a) * .0245, -1.238, math.sin(a) * .0245), sag(a, -1.265, girl(-1.265) + .005), sag(a, -1.33, girl(-1.33) + .004), knot[0], knot[1], knot[2], knot[3], (.012, -1.93, .006)], [knot[0], left_, knot[2], low_]):
        cord(gb, [tuple(q_) for q_ in pts], .0038, 4)
    for q_ in knot[:3]:
        gb.ball(.0070, tuple(q_), "laid", (1, .85, 1), 5, uv_all=(.3, .02), colour="#d8cdb8")
gb.ball(.011, (.012, -1.935, .006), "laid", (1, .8, 1), 8)
for k in range(4):
    a = k * 1.6
    gb.tube([(.012, -1.938, .006), (.012 + .012 * math.cos(a), -1.965, .006 + .012 * math.sin(a)), (.012 + .016 * math.cos(a + .5), -1.992 - .008 * (k % 3), .006 + .016 * math.sin(a + .5))], [.0028, .0026, .0012], "laid", seg=3)
gf = r.part("gourd_bits", (1.55, 0, 7.55), parent=gb, loose=True, smooth_angle=60)
# The thick of it, in pieces: some on their backs and pale, some with the outside up.
belly = [(rad, y + 1.866) for rad, y in PROF if y < -1.44]
for x, z, big, turn, s0, up in ((-.16, .10, .125, 20, .10, False), (.15, -.06, .105, 140, .26, True), (.03, .25, .092, 260, .33, False), (.28, .17, .070, 60, .22, False), (-.06, -.22, .078, 200, .40, True)):
    shard(gf, belly, s0, big, .0062, ("gourd_skin", "gourd_in"), (x, 0, z), turn, slack, up, 13, .9, lambda c: mix("#dfa24a", "#f0bd62", max(0, min(1, .5 + noise.noise(c * 14)))),
          lambda c: mix("#e2b468", "#fff0cf", max(0, min(1, .55 + 1.1 * noise.noise(c * 38)))), "#f9e6b8")
for i in range(12):
    a, d = own.uniform(0, 6.28), own.uniform(.03, .33)
    gf.lathe([(0, 0), (.0055, .004), (0, .019)], (math.cos(a) * d, .005, math.sin(a) * d), "ivory", 5, (90, math.degrees(a) * 3, 0), caps=False)

# -- windows -----------------------------------------------------------------------------------------------------------


def lattice(p, i, hole, nx_, ny_):
    """A plain window somebody made with an axe: lining, casing, a deep sill, and bars let into the frame."""
    w = W(p, i)
    s0, s1, y0, y1 = hole
    for s, k in ((s0, 1), (s1, -1)):
        timber(w, (s + k * .02, y0 - .01, -.09), (s + k * .02, y1 + .01, -.09), .04, .205, "plank", up=UP)
        timber(w, (s - k * .035, y0 + .01, .016), (s - k * .035, y1 + .015, .016), .115, .032, "plank", up=UP, bevel=.010, segments=2)
    timber(w, (s0 + .03, y1 - .02, -.09), (s1 - .03, y1 - .02, -.09), .205, .04, "plank")
    timber(w, (s0 - .15, y1 + .07, .022), (s1 + .15, y1 + .082, .022), .13, .045, "plank", up=UP, bevel=.014, segments=2)
    timber(w, (s0 - .13, y0 - .012, -.035), (s1 + .13, y0 - .012, -.035), .33, .05, "plank", bevel=.016, segments=2)
    for s in (s0 + .02, s1 - .02):
        knee(p, w, s, y0 - .27, y0 - .020, .088, .019)
    a, b, low_, high_ = s0 + .035, s1 - .035, y0 + .01, y1 - .035
    for k in range(1, nx_):
        s = a + (b - a) * k / nx_
        limb(p, [w.q(s, low_ - .01, -.09), w.q(s + .01, (low_ + high_) / 2, -.09), w.q(s, high_ + .01, -.09)], [.019, .016, .018], 8, 3, mat="withy", knots=.14, caps=(False, False))
    for k in range(1, ny_):
        y = low_ + (high_ - low_) * k / ny_
        limb(p, [w.q(a - .01, y, -.09), w.q((a + b) / 2, y - .012, -.09), w.q(b + .01, y, -.09)], [.017, .015, .018], 8, 3, mat="withy", knots=.14, caps=(False, False))
        for j in range(1, nx_):  # lashed where they cross
            s = a + (b - a) * j / nx_
            for q in (45, -45):
                c_, s_ = math.cos(math.radians(q)) * .026, math.sin(math.radians(q)) * .026
                cord(w, [(s + c_ * math.cos(t), y - .006 + s_ * math.cos(t), -.09 + .024 * math.sin(t)) for t in (2 * math.pi * e / 12 for e in range(13))], .0048, 5)


wf = r.part("window_frames")
lattice(wf, 2, holes[2][0], 3, 1)
lattice(wf, 9, holes[9][0], 2, 2)

# -- and shelves for the things that were merely found ----------------------------------------------------------------

sh = r.part("shelves", solid=True, lm=0, touch=dict(sounds=["wood_2", "tink_2"], volume=.35))
found = r.part("finds")
F = []
for k, (y, f0, f1, tilt) in enumerate(((1.05, .10, .92, -1.1), (1.52, .22, .87, .9), (1.98, .12, .70, -.7))):
    s0, s1 = ln(8) * f0, ln(8) * f1
    shelf = In(W(sh, 8), (s0, y, 0), rot=(0, 0, tilt))
    long = s1 - s0
    timber(shelf, (0, -.02, .135), (long, -.02, .135), .25, .040, "plank", bevel=.012, segments=2)
    for s in (long * .14, long * .86):
        knee(sh, shelf, s, -.31, -.028, .195, .0185)
    F.append((In(W(found, 8), (s0, y, 0), rot=(0, 0, tilt)), long, shelf))
flask = lambda p, at, s, mat, prof: p.lathe([(a * s, b * s) for a, b in prof], at, mat, 28)
a, long, _ = F[0]
x = books(a, .05, .62, 0, .25, .23, .165)


def egg(p, rad, tall, c, spot, seed, many=40):
    """An egg on its blunt end, freckled, and most freckled round the wide part of it."""
    own, seg, rows = random.Random(seed), 26 if rad > .04 else 18, 14 if rad > .04 else 10
    prof = [(rad * math.sin(t) * (1 + .12 * math.cos(t)), rad * tall * (1 - math.cos(t))) for t in (math.pi * i / rows for i in range(rows + 1))]
    on = lambda i, j: Vector((math.cos(2 * math.pi * i / seg) * prof[j][0], prof[j][1], math.sin(2 * math.pi * i / seg) * prof[j][0]))
    pale = mix(c, "#fff4e0", .35)
    p.sheet(lambda u, v: tuple(on(round(u * seg), round(v * rows))), seg, rows, "shell_egg", colour=lambda co: mix(c, pale, max(0, min(1, .5 + 1.4 * noise.noise(co * 22)))))
    for k in range(many):
        i, j = own.randrange(seg), min(rows - 2, max(1, round(own.gauss(rows * .52, 2.3))))
        a, b, e, g = on(i, j), on(i + 1, j), on(i + 1, j + 1), on(i, j + 1)
        u, v = own.random(), own.random()
        q = a.lerp(b, u).lerp(g.lerp(e, u), v)
        n = (b - a).cross(g - a).normalized()
        n = n if n.dot(q - Vector((0, rad, 0))) > 0 else -n
        s = n.orthogonal().normalized()
        t, size, off = n.cross(s), rad * own.uniform(.018, .045) * (2 if own.random() < .12 else 1), [own.uniform(.6, 1.2) for _ in range(5)]
        p.sheet(lambda u, v: tuple(q + n * .0008 + (s * math.cos(2 * math.pi * u) + t * math.sin(2 * math.pi * u)) * size * v * off[round(u * 5) % 5]), 5, 1, "shell_egg", colour=mix(spot, c, own.uniform(0, .45)))


def cup(p, x, z, rad, seed):
    """A little nest of its own for it to stand in."""
    own = random.Random(seed)
    for k in range(8):
        a, span, lay = own.uniform(0, 6.283), own.uniform(2.6, 4.2) * own.choice((-1, 1)), k / 7
        q0 = rad * (.60 + .26 * lay)
        p.tube([(x + math.cos(a + span * t) * (q0 + .004 * math.sin(t * 9 + k)), .005 + rad * .30 * lay + .0035 * math.sin(t * 11 + k), z + math.sin(a + span * t) * (q0 + .004 * math.sin(t * 9 + k))) for t in (i / 8 for i in range(9))],
               [.0016] + [.0036 + .0012 * math.sin(i + k) for i in range(7)] + [.0012], "withy", seg=3, caps=False, colour=mix(own.choice(STICKS), own.choice(STICKS), .4))


for s, rad, c, spot in ((.80, .066, "#8fb9c9", "#4a4038"), (.99, .049, "#e4d6b4", "#7a4a2c")):
    cup(a, s, .135, rad, round(s * 100))
    egg(In(a, (s, .004, .135), rot=(own.uniform(-5, 5), 0, own.uniform(-5, 5))), rad, 1.28, c, spot, round(s * 100))
a, long, _ = F[1]
flask(a, (.10, 0, .12), .20, "glass_amber", [(0, .004), (.15, 0), (.19, .02), (.20, .10), (.20, .55), (.17, .66), (.08, .76), (.07, .92), (.09, .93), (.09, .98), (.05, 1.0), (0, .99)])
a.lathe([(.0088, 0), (.0096, .010), (.0108, .024), (.0106, .0268), (.0090, .0280), (0, .0282)], (.10, .190, .12), "twig_pale", 18, caps=False)
a.lathe([(0, .012), (.013, .012), (.013, .108), (.0105, .108), (.0105, .100), (0, .100)], (.104, 0, .122), "paper", 16, rot=(4, 0, -5))
flask(a, (.225, 0, .15), .15, "glass_blue", [(0, .004), (.24, 0), (.33, .06), (.36, .20), (.31, .38), (.17, .52), (.08, .62), (.07, .88), (.10, .90), (.10, .96), (.05, .98), (0, .97)])
a.lathe([(.0064, 0), (.0070, .009), (.0080, .021), (.0078, .0232), (.0066, .0242), (0, .0244)], (.225, .1395, .15), "twig_pale", 18, caps=False)
books(a, .36, long - .10, 0, .25, .21, .15)
# An armillary sphere, which says where everything is, as of some time ago.
a, long, _ = F[2]
o = Vector((long * .52, .1665, .135))
a.lathe([(.047, 0), (.050, .003), (.050, .007), (.044, .010), (.022, .014), (.011, .021), (.0085, .031), (.013, .037), (.013, .040), (.0085, .046), (.0075, .056), (.011, .061), (.008, .066), (0, .067)], (o.x, 0, o.z), "brass_dull", 28)


def hoop_(A, B, thick, wide, n=32, mat="brass"):
    """A flat ring in the plane of A and B: thick outwards, of its size, and wide the other way."""
    A, B = Vector(A), Vector(B)
    side_ = A.cross(B).normalized() * wide
    a.sheet(lambda u, v: tuple(o + (A * math.cos(2 * math.pi * u) - B * math.sin(2 * math.pi * u)) * (1 + thick * (1, 1, -1, -1, 1)[round(v * 4)]) + side_ * (-1, 1, 1, -1, -1)[round(v * 4)]), n, 4, mat, soft_to=30)


tip_ = Matrix.Rotation(math.radians(23), 3, "Z")
X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
hoop_(X_ * .0985, Z_ * .0985, .075, .0014)  # the horizon, on four arms from the foot
for k in range(4):
    q = math.radians(45 + 90 * k)
    a.tube([tuple(o + (X_ * math.cos(q) + Z_ * math.sin(q)) * (.098 * math.cos(t)) - Y_ * (.098 * math.sin(t))) for t in (math.pi / 2 * i / 6 for i in range(7))], .0024, "brass_dull", seg=6, caps=False, _smooth=True)
hoop_(X_ * .0875, Y_ * .0875, .028, .0022)  # the meridian, that the rest turns in
for A, B, lift, k, wide in ((X_, Z_, 0, 1, .0032), (X_, Y_, 0, 1, .0016), (Z_, Y_, 0, 1, .0016), (X_, Z_, .39, .92, .0014), (X_, Z_, -.39, .92, .0014)):
    keep_, o = o, o + tip_ @ (Y_ * lift * .078)
    hoop_(tip_ @ A * .078 * k, tip_ @ B * .078 * k, .022, wide, 28)
    o = keep_
hoop_((tip_ @ Vector((1, .42, 0))).normalized() * .0745, Z_ * .0745, .012, .0075, 28, "brass_dull")  # the road that the sun takes
a.tube([tuple(o + tip_ @ Vector((0, s, 0))) for s in (-.094, .094)], .0016, "brass_line", seg=6)
a.ball(.017, tuple(o), "copper", seg=14)
cup(a, .10, .135, .060, 7)
egg(In(a, (.10, .004, .135), rot=(4, 0, -5)), .060, 1.28, "#cfe0c4", "#5d6440", 7)
# A snail's shell, and its owner's opinion is not recorded.
q0 = Vector((long * .78, .037, .14))
pts, rr = [], []
for i in range(33):
    t = i / 32
    a_, rad = t * 4.8 * math.pi, .034 * (1 - t) ** 1.25
    pts.append(tuple(q0 + Vector((math.cos(a_) * rad, math.sin(a_) * rad, .018 * t + .0)))), rr.append(max(.0016, .020 * (1 - t) ** 1.1 * (1.07 if i == 0 else 1)))
at_whorl = {i: a.q(*q) for i, q in enumerate(pts)}


def whorled(c):
    """Bands across it, one for every time that it grew, and a dark line round the outside."""
    i = min(at_whorl, key=lambda k: (Vector(at_whorl[k]) - c).length - rr[k])
    return mix("#e9cfa2", ("#a9794a", "#d8b27c", "#c4955e", "#ecd8b2")[i % 4], .75)


a.tube(pts, rr, "shell_egg", seg=11, caps=False, _smooth=True, colour=whorled)
lip_ = [Vector(pts[0]) + (Vector((1, 0, 0)) * math.cos(q) + Vector((0, 0, 1)) * math.sin(q)) * rr[0] for q in (math.tau * k / 16 for k in range(17))]
a.tube([tuple(q) for q in lip_[:-1]] + [tuple(lip_[0])], .0017, "shell_egg", seg=4, _smooth=True, colour="#f4e6cc")  # the lip of it
a.sheet(lambda u, v: tuple(Vector(pts[0]) + (Vector((math.cos(-math.tau * u), 0, math.sin(-math.tau * u))) * rr[0] * v) + Vector((0, .012 * (1 - v) ** 1.5, 0))), 16, 3, "shell_egg", colour="#8a5f3a")
w0 = F[0][0]
for i in range(4):
    s = (1.17, 1.27, 1.37, 1.47)[i]
    s = min(s, F[0][1] - .05 - .0 * i)
    k_ = r.part("trinket", F[0][2].q((F[0][1] - .42) + .105 * i, .0005, .15 + .03 * (i % 2)), grab=dict(name="Something shiny", mass=.1, sounds=["bell_1"] if i == 0 else ["glass_0", "glass_1"] if i % 2 else ["tink_0", "tink_1"]), touch=dict(sounds=[("bell_0", "glass_0", "tink_2", "glass_1")[i]], volume=.4))
    if i == 0:  # a bell
        tarnish = lambda c: mix("#8f7448", "#ffffff", max(0, min(1, .55 + 1.2 * noise.noise(c * 90) + 26 * (math.hypot(c.x, c.z) - .017))))
        k_.lathe([(.0222, 0), (.0238, -.0002), (.0258, .0005), (.0268, .0018), (.0264, .0040), (.0243, .0078), (.0232, .0092), (.0236, .0100), (.0210, .0126), (.0190, .0176), (.0176, .0245), (.0163, .0312), (.0166, .0320), (.0159, .0328),
                  (.0138, .0375), (.0096, .0418), (.0088, .0440), (0, .0450)], (0, .0002, 0), "brass", 32, caps=False, colour=tarnish)
        for q in ([(0, .0385), (.0085, .0375), (.0128, .0350)], [(.0128, .0350), (.0160, .0240), (.0196, .0115)], [(.0196, .0115), (.0222, .0)]):  # one at a time, or it would be closed round the outside
            k_.lathe(q, (0, .0002, 0), "brass_dull", 32, caps=False, colour="#9a8a6a")
        # Its loop, cast with it: thick where it stands on the crown, and worn thin inside at the top.
        k_.curve([(-.0066, .0425, 0), (-.0074, .0480, 0), (-.0062, .0555, 0), (0, .0592, 0), (.0062, .0555, 0), (.0074, .0480, 0), (.0066, .0425, 0)], [.0028, .0022, .0020, .0017, .0020, .0022, .0028], "brass", seg=9, steps=3, colour=tarnish)
        # A staple in the crown of it, and its tongue hooked over that and hanging straight.
        k_.curve([(-.0034, .0390, 0), (-.0032, .0345, 0), (0, .0322, 0), (.0032, .0345, 0), (.0034, .0390, 0)], .0008, "iron", seg=5, steps=2)
        ring(k_, (0, .0304, 0), Vector((0, .0026, 0)), Vector((0, 0, .0026)), .0008, "iron", 16, 6)
        k_.lathe([(0, .0018), (.0010, .0019), (.0014, .0028), (.0014, .0044), (.0030, .0052), (.0046, .0070), (.0051, .0092), (.0045, .0114), (.0028, .0132), (.0014, .0146), (.0010, .0170), (.0010, .0262), (.0013, .0280), (0, .0286)], (0, 0, 0), "iron", 14, caps=False)
    elif i == 1:  # a cut stone: 57 faces, as a jeweller cuts them, lying as they lie, on one side of its point
        R_ = .0232
        at_ = lambda rad, y, a: Vector((math.cos(math.radians(a)) * rad * R_, y * R_, math.sin(math.radians(a)) * rad * R_))
        T, S, G, H_, P = [at_(.56, .33, 45 * j) for j in range(8)], [at_(.77, .19, 45 * j + 22.5) for j in range(8)], [at_(1, .02, 22.5 * j) for j in range(16)], [at_(1, -.02, 22.5 * j) for j in range(16)], [at_(.24, -.66, 45 * j + 22.5) for j in range(8)]
        tip_low = at_(0, -.87, 0)
        facets = [T]
        for j in range(8):
            facets += [[T[j], T[(j + 1) % 8], S[j]], [T[j], S[j], G[2 * j], S[j - 1]], [S[j], G[2 * j], G[2 * j + 1]], [S[j], G[2 * j + 1], G[(2 * j + 2) % 16]],
                       [P[j], H_[2 * j], H_[2 * j + 1]], [P[j], H_[2 * j + 1], H_[(2 * j + 2) % 16]], [H_[2 * j], P[j - 1], tip_low, P[j]]]
        facets += [[G[j], G[(j + 1) % 16], H_[(j + 1) % 16], H_[j]] for j in range(16)]
        lie = Matrix.Rotation(math.radians(41.5), 3, "Z")
        down_ = min((lie @ q).y for g_ in facets for q in g_)
        facets = [[lie @ q - Vector((0, down_ - .0002, 0)) for q in g_] for g_ in facets]
        core = sum((q for g_ in facets for q in g_), Vector()) / sum(len(g_) for g_ in facets)
        # Light goes in at one face and comes out of another, so that no two beside each other are as bright.
        for c in range(4):
            panel(k_, [g_ for j, g_ in enumerate(facets) if (j * 5 + j // 7) % 4 == c and j], "cherry", lambda q: q - core, soft=0, colour=("#ffffff", "#a8666c", "#dcaeb2", "#84434a")[c])
        panel(k_, facets[:1], "cherry", lambda q: q - core, soft=0, colour="#e8c4c6")
    elif i == 2:  # a button, bigger than anybody's coat, and what it was sewn on with
        spot_ = lambda rad, n_, cx=0, cz=0, o=0: [(cx + math.cos(math.tau * j / n_ + o) * rad, cz + math.sin(math.tau * j / n_ + o) * rad) for j in range(n_)]
        eyes = [(.0066 * math.cos(q * math.pi / 2 + .785), .0066 * math.sin(q * math.pi / 2 + .785)) for q in range(4)]
        k_.lathe([(.0215, 0), (.0246, .0008), (.0256, .0032), (.0250, .0062), (.0234, .0076), (.0216, .0072), (.0206, .0058), (.0196, .0056), (.0186, .0064), (.0176, .0060), (.0165, .0046)], (0, 0, 0), "brass", 32, caps=False,
                 colour=lambda c: mix("#7d6236", "#ffffff", max(0, min(1, (c.y - .0040) * 420))))
        for y, rad, way in ((.0046, .0165, 1), (0, .0215, -1)):
            panel(k_, [[(q[0], y, q[1]) for q in t] for t in pierced(spot_(rad, 32), [spot_(.0026, 9, *e) for e in eyes])], "brass", lambda _, way=way: (0, way, 0), colour="#d8c094")
        for e in eyes:
            g_ = spot_(.0026, 9, *e)
            panel(k_, [[(g_[j][0], y, g_[j][1]) for j, y in ((j0, 0), (j0 + 1 - 9 * (j0 == 8), 0), (j0 + 1 - 9 * (j0 == 8), .0046), (j0, .0046))] for j0 in range(9)], "brass", lambda c, e=e: (e[0] - c.x, 0, e[1] - c.z), colour="#6a5430")
        for o in (-.0009, .0009):
            (ax, az), (bx, bz) = eyes[0], eyes[2]
            k_.curve([(ax + o, .0008, az - o), (ax * .86 + o, .0054, az * .86 - o), (0 + o, .0066, 0 - o), (bx * .86 + o, .0054, bz * .86 - o), (bx + o, .0008, bz - o)], .00085, "textile", seg=5, steps=2, colour="#b8443a", uv_all=(.5, .06))
        k_.curve([(eyes[1][0], .0008, eyes[1][1]), (eyes[1][0] * 1.1, .0064, eyes[1][1] * 1.1), (eyes[1][0] * 1.9, .0066, eyes[1][1] * 1.7), (eyes[1][0] * 2.6, .0086, eyes[1][1] * 2.9)], [.0009, .0009, .0008, .0004], "textile", seg=5, steps=3, colour="#b8443a", uv_all=(.5, .06))
    else:  # and the stopper of something: cut glass, and ground where it went into the neck
        k_.lathe([(0, 0), (.0085, 0), (.0092, .0008), (.0110, .0155)], (0, 0, 0), "shell_egg", 24, caps=False, colour="#d8a05a")
        k_.lathe([(.0110, .0155), (.0136, .0165), (.0143, .0182), (.0134, .0200), (.0112, .0212), (.0108, .0224), (.0120, .0236)], (0, 0, 0), "amber_gem", 24, caps=False)
        n_, C_ = 10, Vector((0, .0420, 0))
        rows_ = [[C_ + Vector((math.cos(math.tau * (j + .5 * (m % 2)) / n_) * math.cos(e), math.sin(e), math.sin(math.tau * (j + .5 * (m % 2)) / n_) * math.cos(e))) * .0218 for j in range(n_)] for m, e in enumerate(math.radians(e) for e in (-57, -34, -10, 14, 38, 62))]
        bright = {0: [], 1: [], 2: []}
        for m in range(5):
            for j in range(n_):
                o = m % 2
                lo, hi = rows_[m], rows_[m + 1]
                bright[(j + m) % 2].append([lo[j], lo[(j + 1) % n_], hi[(j + o) % n_]])
                bright[2 if (j + m) % 3 else 1].append([hi[j], hi[(j + 1) % n_], lo[(j + 1 - o) % n_]])
        for c, g_ in bright.items():
            panel(k_, g_, "amber_gem", lambda q: q - C_, soft=0, colour=("#ffffff", "#dcb68e", "#bf9468")[c])
        panel(k_, [rows_[5]], "amber_gem", lambda q: q - C_, soft=0, colour="#ffe6bc")

# -- the green dresser; one of its drawers never did shut ---------------------------------------------------------------

dx, dz, dy = along(plan[9], plan[10], ln(9) * .52, .285)
dr = r.part("dresser", (dx, 0, dz), (0, dy, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4))
HW, D0, D1, Y0, Y1 = .575, -.23, .23, .13, .87
for s in (-1, 1):
    for z in (D0 + .025, D1 - .025):
        timber(dr, (s * (HW - .025), Y0 - .01, z), (s * (HW - .025), Y1, z), .05, .05, "green_paint", up=UP, bevel=.006)
        dr.lathe([(.0, 0), (.015, 0), (.020, .010), (.017, .030), (.026, .075), (.031, .100), (.024, .110), (.029, .122), (.029, .135)], (s * (HW - .034), 0, z * .95), "twig_pale", 14)
    timber(dr, (s * (HW - .018), (Y0 + Y1) / 2, D0 + .04), (s * (HW - .018), (Y0 + Y1) / 2, D1 - .04), .66, .018, "green_paint", up=(1, 0, 0), bevel=0)
    for y in (Y0 + .035, Y1 - .035):
        timber(dr, (s * (HW - .012), y, D0 + .045), (s * (HW - .012), y, D1 - .045), .07, .018, "green_paint", up=(1, 0, 0), bevel=.004)
timber(dr, (-HW + .02, (Y0 + Y1) / 2, D0 + .012), (HW - .02, (Y0 + Y1) / 2, D0 + .012), .72, .016, "plank", up=UP, bevel=0)
ROW = [(Y0 + .045, .205), (Y0 + .285, .205), (Y0 + .525, .182)]
for y in (Y0 + .015, Y0 + .268, Y0 + .508, Y1 - .015):
    timber(dr, (-HW + .04, y, D1 - .014), (HW - .04, y, D1 - .014), .026, .028, "green_paint", up=UP, bevel=.003)
    timber(dr, (-HW + .03, y, (D0 + D1) / 2 - .01), (HW - .03, y, (D0 + D1) / 2 - .01), .41, .014, "plank", bevel=0)
timber(dr, (0, Y0 + .02, D1 - .014), (0, Y1 - .02, D1 - .014), .034, .026, "green_paint", up=UP, bevel=.003)


def drawer(at, yaw, h_, open_=False):
    d = In(dr, at, rot=(0, yaw, 0))
    wide = .498
    timber(d, (-wide / 2, h_ / 2, .001), (wide / 2, h_ / 2, .001), h_, .020, "green_paint", up=UP, bevel=.004)
    # The panel stands proud, and its edges slope back to the frame.
    x, y0, y1, e = wide / 2 - .030, .030, h_ - .030, .020
    flat, low_, off_ = d.m.inverted(), wood.choice(ROWS["planks"]) * 1.6, wood.uniform(0, 5)  # out of one board, with no joint across it
    laid_ = lambda co: (lambda q: (low_ + (q.y - h_ / 2) * .9, q.x + off_))(flat @ co)
    for q0, q1, q2, q3 in (((-x, y0), (x, y0), (x - e, y0 + e), (-x + e, y0 + e)), ((x, y0), (x, y1), (x - e, y1 - e), (x - e, y0 + e)), ((x, y1), (-x, y1), (-x + e, y1 - e), (x - e, y1 - e)), ((-x, y1), (-x, y0), (-x + e, y0 + e), (-x + e, y1 - e))):
        d.sheet(lambda u, v: (lambda a_, b_: (a_[0] + (b_[0] - a_[0]) * v, a_[1] + (b_[1] - a_[1]) * v, .0112 + .007 * v))((q1[0] + (q0[0] - q1[0]) * u, q1[1] + (q0[1] - q1[1]) * u), (q2[0] + (q3[0] - q2[0]) * u, q2[1] + (q3[1] - q2[1]) * u)), 1, 1, "green_paint", smooth=False, uv_all=laid_)
    d.sheet(lambda u, v: ((1 - 2 * u) * (x - e), y0 + e + (y1 - y0 - 2 * e) * v, .0182), 1, 1, "green_paint", uv_all=laid_)
    for s in (-1, 1):
        d.lathe([(.0095, 0), (.0090, .002), (.0055, .004), (.0055, .012), (.0140, .020), (.0115, .0295), (0, .032)], (s * .13, h_ / 2, .018), "brass", 12, rot=(90, 0, 0), caps=False)
    if open_:
        for s in (-1, 1):
            timber(d, (s * (wide / 2 - .008), h_ / 2 - .008, -.40), (s * (wide / 2 - .008), h_ / 2 - .008, -.008), h_ - .035, .012, "plank", up=(1, 0, 0), bevel=0)
        timber(d, (-wide / 2 + .01, h_ / 2 - .008, -.395), (wide / 2 - .01, h_ / 2 - .008, -.395), h_ - .035, .012, "plank", up=UP, bevel=0)
        timber(d, (0, .016, -.40), (0, .016, -.005), wide - .02, .008, "plank", bevel=0)
    return d


for row, (y, h_) in enumerate(ROW):
    for s in (-1, 1):
        if (row, s) != (1, 1):
            drawer((s * .267, y, D1 + .001), 0, h_)
d = drawer((.268, ROW[1][0], D1 + .145), 1.5, ROW[1][1], True)
timber(dr, (-.635, .892, .012), (.635, .892, .012), .55, .044, "plank", bevel=.014, segments=2)
# What it will not shut on: folded things, and a scarf that has had enough.
for x, y, z, sx, sz, c, t in ((-.12, .055, -.10, .20, .15, "#d8c594", 5), (-.11, .10, -.10, .19, .15, "#6d8f9c", -4), (.12, .06, -.17, .19, .16, "#7a4a33", 2)):
    plump(d, (x, y, z), (sx, .055, sz), "cloth_", rot=(0, t, 0), e=(.45, .3), seg=(16, 5), colour=c)
def scarf(u, v):
    x = -.10 + .15 * u + .02 * math.sin(v * 5) + .03 * v
    line = flow([(0, .10, -.20), (0, .165, -.12), (0, .205, -.035), (0, .222, .008), (0, .195, .034), (0, .10, .040), (0, -.02, .037), (0, -.12, .042)], 4)
    k = min(len(line) - 1.0001, max(0, v) * (len(line) - 1))
    q = line[int(k)].lerp(line[int(k) + 1], k - int(k))
    fold = .010 * math.sin(u * 13 + v * 3) * (.4 + .6 * abs(v - .45))
    return x, q.y + (abs(fold) if v < .55 else 0), q.z + (abs(fold) if v >= .5 else 0)
slab(d, scarf, 9, 20, "cloth_", .005, rim="uv", colour="#a8502f")
for k in range(9):
    p0 = Vector(scarf((k + .5) / 9, 1))
    d.tube([tuple(p0 + Vector((0, .006, -.002))), tuple(p0 + Vector((.002, -.025, 0))), tuple(p0 + Vector((.004 * (-1) ** k, -.05, -.001)))], [.003, .004, .0018], "cloth_", seg=4, colour="#a8502f")
top_ = .914
# A hand glass, a comb nobody has used, and a dish of pins.
dm = place((dx, 0, dz), (0, dy, 0))
on = In(dr, (.06, top_, .04), rot=(0, 24, 0))
on.lathe([(0, 0), (.066, 0), (.072, .004), (.072, .011), (.067, .014), (.063, .0105), (.063, .008), (0, .008)], (0, 0, 0), "twig_pale", 36)
on.sheet(lambda u, v: (.0625 * v * math.cos(-2 * math.pi * u), .0115, .0625 * v * math.sin(-2 * math.pi * u)), 32, 1, "mirror")
loft(on, [oval((0, .007, z), (w_, 0, 0), (0, .0065, 0), 14) for z, w_ in ((.066, .012), (.085, .009), (.12, .011), (.165, .014), (.185, .010), (.190, .004))], "twig_pale")
crockery.crock(dr, "18", (.38, top_, -.04))
for k in range(7):
    x, z = .0074 * math.sqrt(k + .3) * math.cos(k * 2.4), .0074 * math.sqrt(k + .3) * math.sin(k * 2.4)
    dr.ball(.006, (.38 + x, top_ + crockery.lies("18", x, z, .006), -.04 + z), ("cherry", "brass", "amber_gem")[k % 3], seg=10)

lm = r.part("dresser_lamp", tuple(dm @ Vector((-.36, top_, .0))), lamp=dict(bulb="amber_lamp", light=dict(colour="#ffb657", power=5, reach=5.5, at=[0, .2, 0])), smooth_angle=60)
lm.lathe([(0, 0), (.066, 0), (.073, .006)] + [(q.x, q.y) for q in flow([(.071, .015, 0), (.050, .024, 0), (.026, .034, 0), (.026, .052, 0), (.034, .070, 0), (.025, .090, 0), (.014, .110, 0), (.017, .130, 0)], 2)], (0, 0, 0), "twig_pale", 28)
lm.lathe([(.017, .128), (.021, .131), (.021, .139), (.012, .145), (.0045, .150), (.0045, .325), (0, .325)], (0, 0, 0), "brass", 24, caps=False)
def shade(v, out=0):
    """Oiled paper in pleats, over two hoops."""
    return lambda u, w_: (lambda q, t: (math.cos(q) * (.112 - .060 * t + out + .0025 * (1 if round(u * 72) % 2 else -1)), .150 + .165 * t, math.sin(q) * (.112 - .060 * t + out + .0025 * (1 if round(u * 72) % 2 else -1))))(2 * math.pi * u * v, w_)
lm.sheet(shade(1), 72, 1, "amber_lamp")
lm.sheet(shade(-1, -.0045), 72, 1, "amber_lamp")
for y, rad in ((.150, .112), (.315, .052)):
    ring(lm, (0, y, 0), Vector((rad, 0, 0)), Vector((0, 0, rad)), .003, "twig", 40, 6)
for k in range(3):
    q = k * 2.094
    lm.tube([(0, .312, 0), (math.cos(q) * .053, .315, math.sin(q) * .053)], .0018, "brass_line", seg=6)
lm.lathe([(.010, 0), (.008, .006), (.004, .010), (.007, .017), (.004, .024), (0, .025)], (0, .322, 0), "brass", 18)
r.light(tuple(dm @ Vector((-.36, 1.25, .2))), "#ffb657", 2.6, 6, bulb=.12)

# A map, on two battens, by a cord, from a nail.
mp = r.part("map_on_wall", loose=True, burn=dict(takes=9, burnt="map_burnt", flame=1.3))
w = W(mp, 10)
mid_ = ln(10) * .5
sheet_ = lambda out: lambda u, v: (mid_ + .70 * (1 - 2 * u), 1.19 + .99 * v, .030 + .010 * math.sin(v * 7 + u * 4) + .006 * math.sin(u * 11) * (1 - v) + out)
w.sheet(sheet_(0), 12, 8, "map", uv_scale=(1, 1))
for y in (1.18, 2.19):
    w.lathe([(.0, -.775), (.012, -.775), (.021, -.762), (.021, -.750), (.013, -.742), (.013, .742), (.021, .750), (.021, .762), (.012, .775), (0, .775)], (mid_, y, .028), "twig", 16, rot=(0, 0, 90))
nail = (mid_ + .015, 2.42, .022)


def cords(w):
    w.lathe([(.003, -.01), (.003, .030), (.0095, .031), (.0085, .036), (0, .038)], (nail[0], nail[1], 0), "iron", 14, rot=(90, 0, 0))
    for s in (-1, 1):
        ring(w, (mid_ + s * .60, 2.19, .028), Vector((0, .015, 0)), Vector((0, 0, .015)), .003, "rope", 16, 6)
        w.tube([(mid_ + s * .60, 2.203, .028), (mid_ + s * .30, 2.315, .024), (nail[0] + s * .004, nail[1] + .003, nail[2])], .003, "rope", seg=5)


cords(w)
# Without the woods, the stream or any way back: the top batten, a hand's breadth of paper, and the other batten on the floor.
own = random.Random(8)
mb = r.part("map_burnt", loose=True)
wb = W(mb, 10)
cords(wb)
wb.lathe([(.0, -.775), (.012, -.775), (.021, -.762), (.021, -.750), (.013, -.742), (.013, .742), (.021, .750), (.021, .762), (.012, .775), (0, .775)], (mid_, 2.19, .028), "twig", 12, rot=(0, 0, 90), colour="#7a6a5c")
eaten = [.80 + .13 * math.sin(i * .55 + .6) + own.uniform(-.055, .045) for i in range(25)]
bare = wb.m.inverted()


def of_map(co):
    q = bare @ Vector(co)
    return .5 - (q.x - mid_) / 1.4, (q.y - 1.19) / .99


def singed(co):
    u, v = of_map(co)
    return mix("#0c0907", "#ffffff", max(0, min(1, (v - eaten[max(0, min(24, round(u * 24)))]) * 9)))


wb.sheet(lambda u, v: sheet_(0)(u, eaten[round(u * 24)] + (1 - eaten[round(u * 24)]) * v ** 1.6), 24, 4, "map", uv_all=of_map, colour=singed)
wb.lathe([(0, -.775), (.012, -.775), (.021, -.762), (.021, -.750), (.013, -.742), (.013, .30), (.007, .36), (0, .37)], (mid_ - .1, .022, .15), "twig", 10, rot=(0, 7, 90), colour="#2a2420")
q = wb.q(mid_ + .1, .001, .20)
f.ash(r, tuple(q), .17, 8, "map_ash", wood=False)
r.parts[-1].parent = mb

# -- the balcony, which is the front door as far as the occupant is concerned ----------------------------------------------

bal = r.part("balcony", solid=True)
B = lambda i, k=1: (math.cos(math.radians(i)) * 3.05 * k, 9.0 + math.sin(math.radians(i)) * 2.75 * k)
x = -3.02
while x < 2.98:  # boards, and no two of them end in quite the same place
    wide = wood.uniform(.16, .225)
    m = x + wide / 2
    reach_ = lambda q: 9.0 + 2.75 * math.sqrt(max(0, 1 - (q / 3.05) ** 2))
    end = min(reach_(max(-3.04, x)), reach_(min(3.04, x + wide))) + wood.uniform(.03, .10)
    timber(bal, (m, -.030 + wood.uniform(-.003, .003), 8.45), (m + wood.uniform(-.004, .004), -.030 + wood.uniform(-.003, .003), end), wide - .009, .042, "boards_old", bevel=.006,
           colour=lambda co, f=hues.random(): mix(mix(wood_of(f), "#b4b3a6", .62), "#6f7a55", max(0, min(.55, .25 + noise.noise(co * 1.6) * 1.1 + .25 * (math.hypot(co.x / 3.05, (co.z - 9) / 2.75) - .75)))))
    x += wide
for z, half in ((8.75, 3.0), (9.7, 2.92), (10.7, 2.35), (11.35, 1.5)):
    limb(bal, [(-half, -.125, z), (-half * .3, -.115, z + .05), (half * .4, -.12, z - .03), (half, -.125, z)], [.075, .08, .08, .07], 7, 2, knots=.05)
line = [B(a, .975) for a in range(-6, 187, 12)]
limb(bal, [(x, 1.02 + .04 * math.sin(i * 1.9), z) for i, (x, z) in enumerate(line)], [.050 + .006 * math.sin(i * 2.3) for i in range(len(line))], 10, 3)
limb(bal, [(x, .13 + .025 * math.sin(i * 2.6), z) for i, (x, z) in enumerate(line)], [.030 + .004 * math.sin(i * 1.7) for i in range(len(line))], 8, 2)
for i, (x, z) in enumerate(line):
    if i % 2 == 0:
        limb(bal, [(x, -.36, z), (x + wood.uniform(-.02, .02), .4, z + wood.uniform(-.02, .02)), (x, 1.10, z)], [.070, .056, .049], 12, 2, knots=.10, sawn=(False, True))
        for q in range(2):  # lashed to the rail
            t = Vector((-(z - 9) / 2.75, 0, x / 3.05 * 1.1)).normalized()
            up_ = Vector((0, 1, 0))
            o_ = Vector((x, 1.02 + .04 * math.sin(i * 1.9), z))
            a_ = (t + up_ * (.9 if q % 2 else -.9)).normalized()
            n_ = t.cross(up_)
            low_ = (t - up_ * (.9 if q % 2 else -.9)).normalized()
            for k in range(3):  # three turns, side by side
                hold = [o_ + a_ * math.cos(e) * .086 + n_ * math.sin(e) * (.066 + .010 * q) + low_ * (.0165 * (k - 1)) for e in (2 * math.pi * j / 10 for j in range(11))]
                cord(bal, [tuple(h_) for h_ in hold], .0085, 4)
    if i < len(line) - 1:
        x2, z2 = line[i + 1]
        r.collider((math.dist((x, z), (x2, z2)) + .1, 2.4, .1), ((x + x2) / 2, 1.0, (z + z2) / 2), (0, math.degrees(math.atan2(-(z2 - z), x2 - x)), 0))
        for q in range(3):  # and between the rails, whatever stick was to hand
            f0, f1 = (q + .75) / 3.6 + wood.uniform(-.05, .05), (q + .75) / 3.6 + wood.uniform(-.13, .13)
            f1 = max(.08, min(.92, f1))
            lo_, hi_ = .13 + .025 * math.sin((i + f0) * 2.6), 1.02 + .04 * math.sin((i + f1) * 1.9)
            p0, p1 = (x + (x2 - x) * f0, lo_, z + (z2 - z) * f0), (x + (x2 - x) * f1, hi_, z + (z2 - z) * f1)
            m = tuple((a + b) / 2 + wood.uniform(-.03, .03) for a, b in zip(p0, p1))
            limb(bal, [p0, m, p1], [.017, .020, .014], 6, 2, mat="withy", knots=.16, caps=(False, False))
# What holds it up is more of the same tree.
for a, b in (((TR[0] - .1, -3.2, TR[1] + .2), (1.7, -.18, 10.6)), ((TR[0] - .5, -3.0, TR[1] + .1), (-1.9, -.18, 10.2)), ((TR[0] - .2, -2.2, TR[1] + .2), (.1, -.18, 9.75))):
    a, b = Vector(a), Vector(b)
    limb(bal, [tuple(a), tuple(a.lerp(b, .5) + Vector((0, -.45, 0))), tuple(b)], [.32, .22, .13], 9, 3)
# A perch, out past the rail, worn smooth.
PERCH = [(1.95, -.9, 11.0), (1.98, .2, 11.45), (1.85, 1.05, 11.95), (1.25, 1.52, 12.5), (.3, 1.60, 12.82), (-.7, 1.56, 12.95), (-1.05, 1.62, 12.98)]
limb(bal, PERCH, [.14, .115, .095, .080, .070, .058, .042], 13, 5, knots=.06, sawn=(False, True))
limb(bal, [(1.575, 1.36, 12.235), (1.47, 1.52, 12.17), (1.42, 1.72, 12.12), (1.47, 1.92, 12.05), (1.45, 2.12, 11.99)], [.050, .038, .030, .020, .003], 9, 3, knots=.14)
limb(bal, [(1.43, 1.70, 12.12), (1.33, 1.83, 12.13), (1.31, 1.97, 12.10)], [.020, .013, .002], 7, 3, knots=.12, caps=(False, True))

# A swing to sit on, from one of the limbs.
hc = r.part("hanging_perch", (-1.6, 3.3, 8.0), swing=dict(sounds=["creak_0", "creak_1"], volume=.3, stiffness=8, damping=.4, push=9, limit=14, size=[.9, .4, .9], at_local=[0, -2.3, 0]))
noose((-1.6, 3.38, 8.0), .085, (-1.6, 3.3, 8.0), .013)
for k in range(3):  # the knot
    loop(hc, (0, -.004 - .021 * k, 0), (.017 + .004 * (k == 1), .004, 0), (0, -.004, .017 + .004 * (k == 1)), .0125, 12)
seat_ = [(-.62, -2.285, .0), (-.42, -2.322, .008), (0, -2.355, .03), (.42, -2.322, .012), (.62, -2.29, -.006)]
limb(hc, seat_, [.040, .044, .048, .043, .036], 12, 4, knots=.06, sawn=(True, True))
for s in (-1, 1):
    rope(hc, (s * .012, -.03, 0), (s * .42, -2.27, .010), .0125)
    for k in range(4):
        loop(hc, (s * (.394 + .0205 * k), -2.320, .010), (.003, .053, 0), (0, 0, .053), .0105, 13, 5)
    for k in (0, 1):
        loop(hc, (s * .42, -2.262 + .017 * k, .010), (.016, 0, .004), (0, .005, .016), .0095, 9, 5)
    cord(hc, [(s * .425, -2.36, .035), (s * .432, -2.40, .050), (s * .423, -2.455, .047)], .0085, 6, caps=True)
    for k in range(5):  # and it has begun to come apart there
        a = 1.257 * k
        hc.tube([(s * .423 + .004 * math.cos(a), -2.452, .047 + .004 * math.sin(a)), (s * .423 + .012 * math.cos(a), -2.50 - .006 * (k % 3), .047 + .012 * math.sin(a))], [.0032, .0012], "laid", seg=3, caps=False)
r.spot("seat", (-1.6, .98, 8.0), (0, 0, 0), name="hanging_perch", on="hanging_perch", text="Perch")

# Bones, shells and one's own feathers, for the wind to play with.
wc = r.part("bone_chime", (2.35, 3.0, 8.35), swing=dict(sounds=["wood_0", "wood_1", "tink_0"], volume=.5, stiffness=15, damping=.7, push=26, limit=26, margin=.06))
noose((2.35, 3.08, 8.35), .036, (2.35, 3.0, 8.35), .006)
bar = [(-.19, -.235, .0), (-.08, -.222, .010), (.06, -.226, -.006), (.19, -.212, .004)]
limb(wc, bar, [.009, .012, .0125, .008], 9, 3, mat="withy", sawn=(True, True))
wc.tube([(0, .006, 0), (-.06, -.12, .004), (-.115, -.215, .006)], .0028, "rope", seg=5)
wc.tube([(0, .006, 0), (.06, -.12, .0), (.125, -.207, .002)], .0028, "rope", seg=5)
for s, y, z in ((-.115, -.228, .007), (.125, -.217, -.001)):
    ring(wc, (s, y, z), Vector((0, .0145, 0)), Vector((0, 0, .0145)), .003, "rope", 14, 5)
for i, x in enumerate((-.155, -.090, -.025, .040, .105, .165)):
    y0, long = -.238 + .02 * (x + .19), (.06, .115, .05, .13, .075, .10)[i]
    zz = (0, .009, .004, -.002, -.003, .003)[i]
    ring(wc, (x, y0 + .010, zz), Vector((0, .0135, 0)), Vector((0, 0, .0135)), .002, "rope", 14, 5)
    wc.tube([(x, y0, zz), (x, y0 - long, zz)], .0016, "rope", seg=5)
    e = In(wc, (x, y0 - long, zz), rot=(0, (0, 40, 12, 120, 160, 200)[i], (3, -4, 5, -3, 4, -5)[i]))
    if i in (0, 3, 5):  # hollow bones, knuckled at both ends
        L = (.15, .19, .13)[i // 2 if i else 0]
        e.lathe([(0, .004), (.006, .003), (.0105, -.004), (.0100, -.014), (.0062, -.028), (.0052, -L * .5), (.0062, -L + .026), (.0098, -L + .012), (.0100, -L + .003), (.006, -L - .003), (0, -L - .004)][::-1], (0, 0, 0), "ivory", 14, scale=(1.15, 1, .85))
        for s in (-1, 1):
            e.ball(.0068, (s * .0062, -L + .002, 0), "ivory", (1, 1.1, 1), 8)
    elif i == 2:  # a scallop
        def scallop(u, v, k=1):
            a = math.radians(-68 + 136 * u)
            rad = .052 * v * (1 + .035 * math.cos(u * 11 * 2 * math.pi) * v)
            return k * rad * math.sin(a), -.052 + .05 - rad * math.cos(a) + .004, .013 * math.sin(math.pi * min(1, v * .62 + .02)) + .0014 * math.cos(u * 11 * 2 * math.pi) * v
        slab(e, scallop, 33, 3, "shell_egg", .0025, rim="uv", colour=lambda co: "#eccaa9")
    if i in (1, 4):
        feather(wc, (x, y0 - long + .004, zz), (88, 40 * i, 0), .24, *FE[i % 4], bend=.03)
        wc.ball(.0062, (x, y0 - long + .010, zz), ("glass_blue", "copper")[i // 4], seg=12)

# A lantern, woven like a weaver-bird's nest, with the light asleep in it.
ln_ = r.part("lantern", (-.35, 4.6, 3.35), swing=dict(sounds=["wood_0"], volume=.3, stiffness=16), lamp=dict(bulb="amber_lamp", light=dict(colour="#ffbf6e", power=6, reach=7, at=[0, -1.55, 0])))
qx, qz = -.345, 3.345
under = roof_h(qx, qz) - .012 - .082
for k in (-1, 1):
    loop(hung, (qx + k * .0065, under, qz + k * .013), Vector((.090, 0, -.039)), Vector((0, .098, 0)), .0080, 20)
for k in (0, 1):
    loop(hung, (qx, under - .106 - .012 * k, qz), (.010, .004, 0), (0, -.003, .010), .0070, 10)
cord(hung, [(qx, under - .10, qz), (-.35, 4.59, 3.35)], .007)
rope(ln_, (0, .01, 0), (0, -1.30, 0), .0095)
cage = [(.018, -1.285), (.075, -1.315), (.135, -1.385), (.170, -1.475), (.172, -1.560), (.145, -1.645), (.095, -1.710), (.045, -1.742)]
ln_.lathe([(0, -1.268), (.016, -1.272), (.030, -1.288), (.052, -1.298), (.060, -1.308), (.052, -1.314), (0, -1.316)][::-1], (0, 0, 0), "twig", 28)
fine_ = flow([(rad, y, 0) for rad, y in cage], 2)
for i in range(16):  # half of them lean one way, and lie inside those that lean the other
    a, lean, lay = i / 16 * 2 * math.pi, .55 if i % 2 else -.55, .0074 if i % 2 else -.0074
    n = len(fine_) - 1
    ln_.tube([(math.cos(a + lean * k / n) * (q.x + lay * min(1, k / 3)), q.y, math.sin(a + lean * k / n) * (q.x + lay * min(1, k / 3))) for k, q in enumerate(fine_)], [.0058 + .0006 * math.sin(k * 1.3 + i) for k in range(n + 1)], "withy", seg=4, caps=False, _smooth=True, colour=mix(STICKS[i % 9], STICKS[i * 5 % 9], .4))
for y in (-1.385, -1.52, -1.645):  # and the hoops go between the two
    rad = next(p0.x + (p1.x - p0.x) * (y - p0.y) / (p1.y - p0.y) for p0, p1 in zip(fine_, fine_[1:]) if p1.y <= y <= p0.y)
    ln_.tube([(math.cos(q) * rad, y + .0025 * math.sin(q * 3 + y * 40), math.sin(q) * rad) for q in (2 * math.pi * j / 40 for j in range(41))], .0044, "withy", seg=5, _smooth=True, colour=mix(STICKS[round(-y * 100) % 9], "#b8a488", .4))
# All their ends are let into a turned foot.
ln_.lathe([(0, -1.764), (.012, -1.763), (.019, -1.758), (.022, -1.752), (.034, -1.7505), (.0545, -1.7465), (.0585, -1.7410), (.0560, -1.7350), (.044, -1.7315), (0, -1.7305)], (0, 0, 0), "twig", 28, caps=False)
glow_ = [(0, -1.655), (.030, -1.648), (.066, -1.618), (.092, -1.565), (.098, -1.505), (.085, -1.440), (.056, -1.385), (.030, -1.350), (.026, -1.325), (.026, -1.310)]
glow_ = [(max(0, q.x), q.y) for q in flow([(rad, y, 0) for rad, y in glow_], 2)]


def lit(c):
    """A gourd with a light in it: brightest where that is, and redder through the ribs of it and where it is thick."""
    a = math.atan2(c.z, c.x)
    q = max(0, 1 - ((c.y + 1.535) / .125) ** 2)
    rib = (.5 + .5 * math.cos(a * 9)) ** 3
    return mix(mix("#dda066", "#fff4de", q ** .6), "#e6a55c", .34 * rib + .18 * max(0, noise.noise(c * 24)))


ln_.sheet(lambda u, v: (lambda a, q: (lambda rad: (math.cos(a) * rad, q[1], math.sin(a) * rad))(q[0] * (1 - .035 * (.5 + .5 * math.cos(a * 9)) ** 2 * min(1, max(0, -1.36 - q[1]) * 14))))(math.tau * u, glow_[round(v * (len(glow_) - 1))]), 36, len(glow_) - 1, "amber_lamp", soft_to=80, colour=lit)

fern_ = random.Random(31)


def fern(p, at, size, luck):
    """A male fern: a shuttlecock of fronds, the old ones arched right over and the young ones still upright, and in the middle
    one or two that have not uncurled."""
    for _ in range(1 + 4 * luck):  # what the ferns before these took, so that the trees outside are where they were
        rng.random()
    at, first = Vector(at), fern_.uniform(0, 6.283)
    leaf_ = lambda co: mix(mix("#3f7440", "#8fae58", max(0, min(1, math.hypot(co.x - at.x, co.z - at.z) / size * .95))), "#5f8a4a", max(0, noise.noise(co * 6)))
    for i in range(14):
        young = i % 14 >= 9
        a = first + i * 2.39996 + fern_.uniform(-.15, .15)
        long = size * (fern_.uniform(.80, .98) if young else fern_.uniform(.98, 1.22))
        rise, fall, sway_ = math.radians(fern_.uniform(70, 80) if young else fern_.uniform(52, 68)), math.radians(fern_.uniform(45, 72) if young else fern_.uniform(82, 112)), fern_.uniform(-.35, .35)
        q, spine = at + Vector((math.cos(a), 0, math.sin(a))) * size * .03, []
        for k in range(7):
            e, b = rise - fall * (k / 6) ** 1.25, a + sway_ * (k / 6) ** 2
            go = Vector((math.cos(b) * math.cos(e), math.sin(e), math.sin(b) * math.cos(e)))
            over_ = Vector((-math.cos(b) * math.sin(e), math.cos(e), -math.sin(b) * math.sin(e)))
            spine.append((q.copy(), over_, Vector((-math.sin(b), 0, math.cos(b)))))
            q += go * long / 6
        roll = fern_.uniform(-.25, .25)
        def rib(t, spine=spine):
            """A place on its midrib, what is up there, and what is to the side."""
            k, e = min(5, int(t * 6)), t * 6 - min(5, int(t * 6))
            return [x.lerp(y, e) for x, y in zip(spine[k], spine[k + 1])]
        blow = lambda co: max(0, (co - at).length / size) * .8
        # The blade begins some way up the stalk, with its shortest leaflets.
        p.sheet(lambda u, v: (lambda s: s[0] + ((s[2] * math.cos(roll) + s[1] * math.sin(roll)) * ((u - .5) * long * .36) + s[1] * (abs(2 * u - 1) * long * .030)) * min(1, .42 + 2.6 * v))(rib(.13 + .87 * v)), 2, 7, leafy,
                colour=lambda co, k_=fern_.uniform(-.12, .12): mix(leaf_(co), "#c8d47a" if k_ > 0 else "#2c5836", abs(k_) * 2), sway=blow, uv_scale=(1, 1))
        p.tube([tuple(rib(t)[0]) for t in (0, .07, .16, .30, .50, .72)], [size * q for q in (.0150, .0120, .0088, .0072, .0052, .0022)], leafy, seg=3, caps=False, _smooth=True, uv_all=(.5, .012), sway=blow,
               colour=lambda co: mix("#7a5330", "#a4b262", max(0, min(1, (co - at).length / size * 3.2 - .25))))
    p.ball(size * .055, tuple(at + Vector((0, size * .012, 0))), leafy, (1, .9, 1), 8, rough=.35, uv_all=(.5, .012), colour="#5c4026")  # what they all come out of
    for i in range(2):
        a, tall, curl_ = first + 1 + i * 2.6, size * fern_.uniform(.30, .44), size * .055
        out = Vector((math.cos(a), 0, math.sin(a)))
        root, pts, rr = at + out * size * .05, [], []
        for k in range(4):
            pts.append(root + Vector((0, tall * k / 4, 0)) + out * size * .02 * k / 4)
            rr.append(size * .012)
        for k in range(12):  # the crook of it
            t = k / 11
            b = math.pi - t * 3.3 * math.pi
            pts.append(root + Vector((0, tall, 0)) + out * (size * .02 + curl_ + math.cos(b) * curl_ * (1 - .78 * t)) + Vector((0, math.sin(b) * curl_ * (1 - .78 * t), 0)))
            rr.append(size * (.0125 - .006 * t))
        p.tube([tuple(q) for q in pts], rr, leafy, seg=5, _smooth=True, uv_all=(.5, .012), colour="#a9b765", sway=.1)


# -- what has grown in since ---------------------------------------------------------------------------------------------

over = r.part("overgrowth", lm=0)
for i in range(2, N):
    n = ln(i)
    for k in range(3 if i in (4, 5, 6, 7) else 2):
        s = n * ((k + .5) / (3 if i in (4, 5, 6, 7) else 2) + rng.uniform(-.13, .13))
        w = W(over, i)
        x, _, z = w.q(s, 0, .05)
        e = roof_h(x, z) - .085
        long = rng.uniform(.4, .8) if i in (5, 6) else rng.uniform(.5, 1.0) if i in (4, 7) else rng.uniform(.8, 1.9)
        if i in (3, 8, 9, 10) and .25 < s / n < .75:  # not over what somebody put up on purpose
            long = min(long, .55)
        if i == 10:
            long = min(long, .7)
        sway_ = rng.uniform(-.12, .12)
        # Along the pole, over the front of it, and down.
        creeper(over, [w.q(s - .32, e + .05, .10), w.q(s - .10, e + .085, .10), w.q(s, e + .01, .155), w.q(s + sway_ * .4, e - long * .5, .10), w.q(s + sway_, e - long, .085)], .17, .078, "#386f33", "#9cc25a")
for k in range(5):  # up the trunk, holding on to it
    a = .5 + k * 1.25
    high = (3.6, 2.7, 3.9, 2.3, 3.2)[k]
    pts = []
    for i in range(12):
        h_ = high * i / 11
        q = a + h_ * (.55, -.4, .7, -.6, .45)[k] + .10 * math.sin(h_ * 3 + k)
        x, y, z = trunk(q, max(.0, h_), .012, 1)
        pts.append((TR[0] + x, y, TR[1] + z))
    creeper(over, pts, .175, .085, "#3c7a38", "#a6c862", .0062, 2, on=on_trunk)
for x, z, s in ((TR[0] - .98, TR[1] - .72, .52), (TR[0] + .25, TR[1] - 1.02, .60), (TR[0] + .62, TR[1] + .88, .45)):
    fern(over, (x, .02, z), s, 9)
r.mat("clay", "#b5714a", tex="skim", tile=.6, gloss=.15)
for k, (x, z, s, q) in enumerate(((3.42, 2.45, .62, 1), (-3.72, 6.25, .55, .88))):
    # A fern does not mind about its pot: it goes on standing on its own roots.
    own = random.Random(20 + k)
    left = r.part("fern_pot_broken", (x, 0, z), loose=True, smooth_angle=50)
    pots = r.part("fern_pot", (0, 0, 0), solid=True, shatter=dict(of="china", broken=left.name, blow=2.2, count=34, shardcolour="#b5714a"))
    left.lathe([(0, 0), (.150, 0), (.172, .008), (.176, .020), (.168, .022), (.150, .012), (0, .012)], (0, 0, 0), "clay", 20, scale=q)
    old = random.Random(40 + k)

    def ball_(u, v, k=k, q=q):
        """The earth, still in the shape of the pot, and coming apart where nothing holds it: a bite is gone out of one side."""
        i = round(v * 8)
        rad, y = [(.080, .010), (.096, .035), (.106, .075), (.116, .120), (.124, .165), (.121, .188), (.104, .203), (.060, .209), (0, .207)][i]
        a = math.tau * u
        w = Vector((math.cos(a), 0, math.sin(a)))
        gone = max(0, w.dot(Vector((math.cos(k * 2 + 1), 0, math.sin(k * 2 + 1)))) - .55) * max(0, (y - .07) / .14)
        rad *= 1 - .75 * gone + .16 * noise.noise(w * 2.2 + Vector((0, y * 15, k * 7))) + .07 * noise.noise(w * 7 + Vector((0, y * 40, k)))
        return w.x * rad * q, max(.008, y - .10 * gone * (y > .1)) * q, w.z * rad * q
    left.sheet(ball_, 26, 8, "soil", colour=lambda c: mix("#8a7a6c", "#ffffff", max(0, min(1, .5 + 1.2 * noise.noise(c * 34)))))
    for i in range(13):  # roots, going round and round as they do in a pot
        a, y, way_ = old.uniform(0, 6.28), old.uniform(.03, .15), old.choice((1, -1))
        up_ = lambda t: y + .022 * math.sin(t * 3.1 + i) + .012 * t
        left.tube([(math.cos(a + way_ * t) * q * (.088 + .20 * up_(t)), up_(t) * q, math.sin(a + way_ * t) * q * (.088 + .20 * up_(t))) for t in (0, .3, .6, .9, 1.2)], [.0016, .0027, .0024, .0018, .0006], "twig_pale", seg=3, caps=False)
    wall_ = [(.100, .012), (.110, .035), (.140, .188), (.152, .194), (.156, .202), (.156, .232), (.150, .241)]
    for a, d, s0, size, turn, up in ((.4, .215, .09, .062, 1, True), (1.5, .235, .20, .058, 4, False), (2.5, .20, .06, .050, 2, False), (3.5, .245, .215, .064, 5, True), (4.4, .205, .12, .046, 0, True), (5.5, .225, .16, .056, 3, False)):
        shard(left, [(rr_ * q, yy_ * q) for rr_, yy_ in wall_], s0 * q, size * q, .010, ("clay", "clay"), (math.cos(a) * d, 0, math.sin(a) * d), turn, old, up, 7, 1.0, "#ffffff", "#e9cdbd", "#f0b48e")
    for i in range(12):  # and the crumbs of both
        a, d = old.uniform(0, 6.28), old.uniform(.16, .30)
        w = old.uniform(.005, .013)
        left.ball(w, (math.cos(a) * d, w * .5, math.sin(a) * d), "soil" if i % 3 else "clay", (1, .7, old.uniform(.7, 1.2)), 5, rough=.3)
    pots.lathe([(0, 0), (.150, 0), (.172, .008), (.176, .020), (.168, .022), (.150, .012), (0, .012)], (x, 0, z), "clay", 30, scale=q)
    pots.lathe([(0, .008), (.098, .008), (.106, .016), (.140, .190), (.152, .194), (.156, .202), (.156, .234), (.150, .241), (.138, .241), (.133, .234), (.128, .205)], (x, 0, z), "clay", 28, scale=q, caps=False)
    pots.sheet(lambda u, v: (x + math.cos(-2 * math.pi * u) * .131 * q * v, (.212 + .012 * noise.noise(Vector((math.cos(2 * math.pi * u) * v * 5, math.sin(2 * math.pi * u) * v * 5, x)))) * q, z + math.sin(-2 * math.pi * u) * .131 * q * v), 28, 3, "soil")
    fern(over, (x, .20 * q, z), s * .92, 11)


def toadstool(p, at, s, lean, turn):
    m = In(p, at, rot=(lean, turn, 0))
    m.lathe([(.15 * s, -.10 * s), (.135 * s, .06 * s), (.095 * s, .28 * s), (.088 * s, .52 * s), (.105 * s, .68 * s)], (0, 0, 0), "ivory", 10, caps=False)
    m.lathe([(.10 * s, .665 * s), (.25 * s, .610 * s), (.485 * s, .600 * s)], (0, 0, 0), "paper", 18, caps=False)
    m.lathe([(.485 * s, .600 * s), (.490 * s, .635 * s), (.445 * s, .735 * s), (.320 * s, .870 * s), (.150 * s, .965 * s), (0, .990 * s)], (0, 0, 0), "gourd", 18, caps=False)


for x, z, s, le, t in ((-.62, -.98, .15, 8, 200), (-.76, -.90, .10, 12, 250), (-.50, -1.10, .085, 14, 160), (-.86, -1.02, .065, 10, 300), (.52, -.90, .12, 9, 140), (.66, -.83, .075, 14, 100), (-1.10, .05, .13, 9, 270), (-1.12, .20, .08, 15, 290), (-.98, -.16, .07, 12, 240)):
    a = math.atan2(z, x)  # all of them in the moss
    q = trunk(a, .05)
    far = math.hypot(q[0], q[2]) + .05 + .11 * abs(math.sin(x * 40))
    toadstool(over, (TR[0] + math.cos(a) * far, .048, TR[1] + math.sin(a) * far), s, le, t)
# Brackets of fungus, one above another, where the trunk is damp.
for k, (a, y, s) in enumerate(((286, .92, .15), (296, 1.08, .12), (281, 1.21, .095), (291, 1.35, .07), (160, 1.05, .13), (170, 1.20, .10))):
    q = math.radians(a)
    (x, _, z), _ = bark(q, y, -.035)
    g = In(over, (TR[0] + x, y, TR[1] + z), rot=(0, math.degrees(math.atan2(math.cos(q), math.sin(q))), 0))
    s *= 1.12

    lobe = lambda a, k=k: .92 + .055 * math.sin(a * 3 + k) + .040 * math.sin(a * 5.7 + k * 2) + .022 * math.sin(a * 11 + k * 3)

    def shelf_(u, v, low, s=s, k=k):
        """Half a plate, thick where it holds on: a roll for each year that it grew, a crease between them, and a round lip that
        goes up and down."""
        a = math.pi * (u - .5)
        far = s * lobe(a) * v
        lip = s * v * v * (.045 * math.sin(a * 4 + k * 1.7) + .020 * math.sin(a * 9 + k) - .03)
        if low:
            y = lip - s * (.075 * math.sin(math.pi / 2 * min(1, (1 - v) * 9)) + .17 * (1 - v) ** 1.4)
        else:
            y = lip + s * (.21 * (1 - v ** 1.15) + .036 * abs(math.sin(math.pi * 3 * v)) ** .55 * (.5 + .5 * v))
        return math.sin(a) * far * 1.06, y, math.cos(a) * far - .012 * (1 - v)

    def zones(co, back_=g.m.inverted(), s=s, k=k):
        """A ring for each year: dark by the tree, red-brown, amber, and a pale edge where it is still growing."""
        q = back_ @ co
        d = math.hypot(q.x / 1.06, q.z) / s / lobe(math.atan2(q.x / 1.06, max(1e-6, q.z))) + .012 * noise.noise(co * 40)
        c = mix("#43261a", "#8e4f2b", max(0, min(1, d * 1.7)))
        c = mix(c, "#c07c3e", max(0, min(1, (d - .60) * 6)))
        c = mix(c, "#3f2417", .62 * max(0, 1 - abs(d * 3 - round(d * 3)) * 6) * (.2 < d < .9))
        return mix(c, "#f3e6c6", max(0, min(1, (d - .90) * 16)))
    yearly = (0, .18, .333, .39, .53, .667, .73, .86, .95, .985, 1)
    g.sheet(lambda u, v: shelf_(u, yearly[round(v * 10)], False), 20, 10, "shell_egg", colour=zones)
    g.sheet(lambda u, v: shelf_(1 - u, (0, .75, .95, 1)[round(v * 3)], True), 20, 3, "shell_egg", colour=lambda co: mix("#e9dcc0", "#b89a72", max(0, min(1, .3 + noise.noise(co * 60)))))
for i in range(1, len(line) - 1):  # and along the rail
    if i in (6, 7, 8):  # except where one steps off
        continue
    (x, z), (x2, z2) = line[i], line[i + 1]
    y0, y1 = (1.02 + .04 * math.sin(j * 1.9) for j in (i, i + 1))
    if i % 3 != 2:
        creeper(over, [(x + (x2 - x) * t, y0 + (y1 - y0) * t + dy, z + (z2 - z) * t) for t, dy in ((0, .049), (.3, .053), (.65, .052), (1, .048))], .16, .07, "#3f7d3a", "#b2cf67")
    if i % 2:
        k = 1.022
        creeper(over, [(x, y0 + .055, z), (x * k, .93, 9 + (z - 9) * k + .02), (x * 1.03, .45, 9 + (z - 9) * 1.03 + .02), (x * 1.02, -.15, 9 + (z - 9) * 1.03 + .02), (x * 1.03, -.75, 9 + (z - 9) * 1.03 + .03)], .14, .08, "#34702f", "#94bd55")

fallen = r.part("fallen_leaves", lm=0)
own = random.Random(24)
for i in range(150):  # blown in from the balcony, and caught by whatever is in the way
    where = i % 5
    if where < 2:
        x, z = own.uniform(-2.4, 2.4), 9.1 - abs(own.gauss(0, 1.3))
    elif where == 2:
        a, d = own.uniform(.6, 3.6), own.uniform(1.0, 1.75)
        x, z = TR[0] + math.cos(a) * d, TR[1] + math.sin(a) * d
    elif where == 3:
        a = own.uniform(-.3, 2.6)
        x, z = nx + math.cos(a) * own.uniform(1.27, 1.55), nz + math.sin(a) * own.uniform(1.18, 1.45)
    else:
        a = math.radians(own.uniform(8, 172))
        d = 1 - abs(own.gauss(0, .16))
        x, z = 3.0 * math.cos(a) * d, 9 + 2.65 * math.sin(a) * d
    out_ = z > across(x)[1] if abs(x) < 3.2 else False
    if not out_ and (z > across(x)[1] - .25 or not 0 < z):
        continue
    y, s, a = (-.004 if out_ else .0045), own.uniform(.075, .125), own.uniform(0, 6.283)
    c = own.choice((4, 5, 6, 7, 4, 5, 6, 7, 8, 9, 10, 15, 11, 14))
    card(fallen, (x, y, z), (math.sin(a), own.uniform(0, .10), math.cos(a)), (own.uniform(-.10, .10), 1, own.uniform(-.10, .10)), s, s, "litter", c, 4,
         mix("#ffffff", "#a08c74", own.random()), -own.uniform(.02, .16), curl=own.uniform(.06, .22), nu=2)

# -- all the rest of the forest --------------------------------------------------------------------------------------------

can = r.part("canopy", lm=.1)


leaves = r.part("leafage", lm=0)


def crown(at, rad, count, dark, light, squash=.80, stem=None, twigs=True):
    """Boughs in heaps, each a tuft of leaves with sprays hanging out from under it, and the light on the side where the sun is.
    stem: where its limbs come from."""
    at = Vector(at)
    can.rock(rad * .50, tuple(at - Vector((0, rad * .05, 0))), "heart", (1, squash, 1), .3, 1, colour="#2c4524", sway=.2)
    turn_, eye = rng.uniform(0, 360), (Vector((0, 1.6, 8)) - at).normalized()
    for i in range(count):
        y = 1 - 1.62 * (i + .5) / count
        a = math.radians(turn_ + i * 137.508 + rng.uniform(-14, 14))
        q = math.sqrt(max(0, 1 - y * y))
        d = Vector((q * math.sin(a), y, q * math.cos(a)))
        if d.dot(eye) < -.45:  # the far side, which nobody is ever on
            continue
        o_ = at + Vector((d.x, d.y * squash, d.z)) * rad * rng.uniform(.56, .80)
        lit = .42 + .36 * max(-.6, d.dot(SUN)) + .26 * d.y
        shade_ = lambda more: mix(dark, light, max(0, min(1, lit + more + rng.uniform(-.10, .10))))
        look_ = lambda co: (co - at + Vector((0, rad * .35, 0))).normalized()  # lit as one round thing
        if stem and twigs:
            can.tube([tuple(Vector(stem).lerp(o_, f) + Vector((0, rad * .22 * f * (1 - f), 0))) for f in (0, .5, 1)], [rad * .040, rad * .026, rad * .008], "trunk", seg=4, caps=False, colour="#8d8070")
        size = rad * rng.uniform(.62, .84)
        out = (d + eye * .75 + Vector((0, .2, 0))).normalized()  # its face a little to where people are, or the top ones would be lines
        side_ = Vector((rng.uniform(-1, 1), rng.uniform(-.3, .3), rng.uniform(-1, 1)))
        side_ = (side_ - out * side_.dot(out)).normalized()
        card(leaves, o_ + out * rad * .16 - side_ * size * .5, side_, out, size, size, "spray", 2, 2, shade_(.10), .10, nu=2, nv=2, sway=.6, normal=look_)
        for k in range(4 if y > -.35 else 3):  # and out from under it, all round
            b = a + math.radians(-78 + 52 * k + rng.uniform(-16, 16))
            go = Vector((math.sin(b), rng.uniform(-.75, .10) + .30 * d.y, math.cos(b)))
            long_ = rad * rng.uniform(.62, .92)
            card(leaves, o_ + go * rad * .06, go, d + eye * .8 + Vector((0, .45, 0)), long_, long_ * .92, "spray", rng.choice((0, 1)), 2, shade_(-.10), .30, sway=.7, normal=look_)


HUES = (("#77917a", "#d6ca86"), ("#8a9460", "#dabb6c"), ("#67957f", "#b9cc92"), ("#809668", "#d2c676"))
for i in range(42):
    a = math.radians(-35 + 250 * ((i * .618) % 1))
    d = rng.uniform(11.9, 24)
    x, z = math.cos(a) * d, 5 + math.sin(a) * d
    y = rng.uniform(-5.5, 3.2) - 1.3 * (math.sin(a) > .75) + d * .06
    rad = rng.uniform(1.7, 3.1)
    if abs(x) < 5 and z > 13:  # over the rail you look across them and down the valley
        y = min(y, -2.6 - .5 * rad)
    # Nothing stands where the sun comes in from.
    to = Vector((x, y, z)) - Vector((-.5, 1.0, 6))
    while (to - SUN * max(0, to.dot(SUN))).length < rad * .9 + 1.5:
        y -= .5
        to.y -= .5
    foot = (x + rng.uniform(-.8, .8), min(-12.5, y - 7), z)
    crown((x, y, z), rad, 17 if d < 15 else 12, *HUES[i % 4], .84, (x, y - rad * .75, z), d < 16)
    limb(can, [foot, (x + .3, y - 4, z), (x - .1, y - rad * .75, z), (x, y, z)], [.42, .27, .17, .07], 6, 2, knots=.06, caps=(False, False))
for (x, y, z, rad, stem) in ((3.2, 6.6, 5.8, 1.5, (2.3, 6.2, 5.4)), (-.4, 7.4, 6.2, 1.5, (1.0, 6.9, 5.8)), (1.4, 7.0, 3.2, 1.3, (1.8, 6.6, 4.2)), (5.0, 4.4, 9.1, 1.4, (3.9, 5.1, 7.5)), (-4.9, 4.7, 8.7, 1.4, (-3.4, 5.4, 7.8))):
    crown((x, y, z), rad, 12, "#6f8a58", "#d4c882", .66, stem)
for a, b in (((2.3, 5.9, 5.4), (5.0, 4.4, 9.1)), ((1.8, 5.8, 5.6), (-4.9, 4.7, 8.7)), ((2.2, 6.6, 5.4), (3.2, 6.6, 5.8)), ((1.9, 6.4, 5.4), (-.4, 7.4, 6.2)), ((2, 6.2, 5.2), (1.4, 7.0, 3.2))):
    a, b = Vector(a), Vector(b)
    limb(can, [tuple(a), tuple(a.lerp(b, .5) + Vector((0, .55, 0))), tuple(b)], [.20, .13, .06], 8, 3)
ground_ = r.part("valley", lm=.1)
deep = lambda x, z: -13 + 2.5 * flora.bumps(x, z, .06, 4) + .10 * max(0, math.hypot(x, z - 12) - 14) - .45 * max(0, math.hypot(x, z - 8) - 25.5)
flora.ground(ground_, (62, 62), "valley", deep, 14, (0, 0, 10))  # as far as the roof of leaves, and under the edge of it
# Further off it is one roof of leaves, going up the far side of the valley and into the haze, with two ridges behind.
AIR, EYE = horizon.linear("#e0d9b0", .95), (0, 1.6, 9)
off = horizon.Far(r, "far_canopy", AIR, .82, seed=8)
wild, SHADE = off.rng, "#234a22"
GREEN = ("#7f9a45", "#98a24c", "#5f8a48", "#8a9a44")
polar_ = lambda a, d, y=0: (math.sin(math.radians(a)) * d, y, 8 + math.cos(math.radians(a)) * d)
under_ = lambda d: -12.2 + .30 * (d - 24)
for a0, d0, haze in ((62, 56, .30), (48, 49, .14)):
    top_ = lambda a: d0 * (.17 if d0 > 50 else .10) + 1.9 * math.sin(math.radians(a * 2 + a0)) + 1.0 * math.sin(math.radians(a * 5 + a0 * 3)) + .35 * math.sin(math.radians(a * 17)) + .22 * math.sin(math.radians(a * 31 + a0)) + .34 * abs(math.sin(math.radians(a * 53 + a0))) * (1 + math.sin(math.radians(a * 11)))
    off.ridge((0, -6, 8), d0, lambda a: 4 + top_(a), 0, horizon.blend(horizon.blend("#4f7f4a", "#5b8a72", d0 / 60), AIR, haze), n=128, mist=(.75, .4, 0))
roll_ = lambda a, d: math.sin(math.radians(a * 9) + d * .55) * math.sin(math.radians(a * 4) - d * .35)
off.strip([[polar_(a, d, under_(d) + (1.1 * roll_(a, d) + .5 if d > 23 else -3)) for a in range(0, 360, 12)] for d in (22, 25.5, 30, 35, 41, 50)],
          [[horizon.blend(horizon.blend(SHADE, GREEN[2], .16 + .16 * roll_(a, d)) if d > 26 else "#37391f", AIR, m) for a in range(0, 360, 12)] for d, m in ((22, 0), (25.5, 0), (30, 0), (35, 0), (41, .04), (50, .12))], closed=True)
# The trees on it: each two or three pictures of a heap of leaves, one before another, turned to whoever is looking out.
woods = r.part("far_trees", loose=True)
for count, d0, d1, small, large in ((40, 40, 48, 3.2, 5.0), (40, 31, 38, 2.9, 4.3), (36, 23.5, 29, 2.4, 3.6)):
    for i in range(count):
        a, d, rad = 360 * (i + wild.uniform(-.35, .35)) / count, wild.uniform(d0, d1), wild.uniform(small, large)
        c = Vector(polar_(a, d, under_(d) + rad * wild.uniform(.2, .9)))
        to = (Vector(EYE) - c).normalized()
        side_ = Vector((0, 1, 0)).cross(to).normalized()
        lit = max(0, min(1, .45 + .4 * side_.dot(SUN) + wild.uniform(-.2, .2)))
        for k in range(2 if 152 < a % 360 < 208 else 3):
            w = rad * (2.5, 1.9, 1.5)[k]
            q = c + side_ * rad * (0, -.55, .60)[k] * wild.uniform(.6, 1.2) + Vector((0, rad * (.12, -.25, -.40)[k], 0)) + to * rad * .35 * k
            tint_ = mix(("#6f8a68", "#8a8f5a", "#5f8a74", "#93905a")[(i + k) % 4], "#fff2b8", max(0, min(1, lit + wild.uniform(-.15, .15) - .12 * k)))
            card(woods, q - Vector((0, w * .5, 0)), (0, 1, 0), to, w, w * wild.uniform(1.0, 1.25), "far_spray", 3, 2, tint_, 0, nv=1)
# And below: what grows in the shade, and a stream through it.
course = [(-27, 36), (-13, 23.5), (-7.5, 18.5), (-2, 17), (3.2, 14.2), (6.5, 9.5), (12.5, 6.5), (21, 6), (33, 2)]
line_ = through([(x, 0, z) for x, z in course], 0, 5)[0]
rows_ = []
for i, q in enumerate(line_):
    way_ = (line_[min(i + 1, len(line_) - 1)] - line_[max(i - 1, 0)]).normalized()
    l_, r_ = ((.42 + .20 * math.sin(i * .83 + k) + .16 * math.sin(i * 2.4 + k * 2)) for k in (0, 2.2))
    rows_.append([(q.x + way_.z * w_, deep(q.x, q.z) + .40 - .55 * (k in (0, 3)), q.z - way_.x * w_) for k, w_ in enumerate((-l_ - .35, -l_, r_, r_ + .35))])
off.strip(rows_, [["#34421f", *(horizon.blend("#26331f", "#33432c", .5 + .5 * math.sin(i * 1.7 + k * 1.1)) for k in (0, 1)), "#34421f"] for i in range(len(rows_))])
FERNS = ("#8fa06a", "#7d9a78", "#a39c62")


def thicket(at, rad, colour):
    """Something low and leafy in the shade, for looking down on: two rounds of leaves, one over the other and askew."""
    at, eye = Vector(at), (Vector(EYE) - Vector(at)).normalized()
    for k, (w, h_) in enumerate(((2.5, .25), (1.7, .62))):
        up_ = (eye + Vector((wild.uniform(-.3, .3), .7, wild.uniform(-.3, .3)))).normalized()
        a = wild.uniform(0, 6.283)
        side_ = (Vector((math.cos(a), 0, math.sin(a))) - up_ * up_.dot(Vector((math.cos(a), 0, math.sin(a))))).normalized()
        q = at + Vector((wild.uniform(-.2, .2) * rad, h_ * rad, wild.uniform(-.2, .2) * rad))
        card(woods, q - side_ * w * rad * .5, side_, up_, w * rad, w * rad, "far_spray", 2, 2, mix(mix(colour, "#33452f", .62 - .34 * k), "#33452f", wild.uniform(0, .25)), 0, nv=1)


for i in range(5, len(line_) - 6):  # which you find by what grows along it, and a stone or a bit of sky here and there
    s = i % 2
    bank = Vector(rows_[i][2 if s else 1])
    away = (bank - Vector(rows_[i][1 if s else 2])).normalized()
    if i % 5 < 3:
        rad = wild.uniform(.9, 1.6)
        c = bank + away * rad * .25
        thicket((c.x, bank.y + .08, c.z), rad, FERNS[i % 3])
    else:
        c, rad = bank - away * wild.uniform(-.05, .15), wild.uniform(.20, .36)
        off.add([(c.x + math.cos(a) * rad * wild.uniform(.8, 1.2), bank.y - .05, c.z + math.sin(a) * rad * wild.uniform(.8, 1.2)) for a in (6.2832 * k / 6 for k in range(6))] + [(c.x, bank.y + rad * .6, c.z)],
                ["#3a4030"] * 6 + ["#7b8068"], [(6, k, (k + 1) % 6) for k in range(6)])
    if i % 4 == 1:
        way_, c = (line_[i + 1] - line_[i - 1]).normalized(), Vector(rows_[i][1]).lerp(Vector(rows_[i][2]), wild.uniform(.35, .65))
        long, wide_ = wild.uniform(.35, .6), wild.uniform(.09, .14)
        off.add([(c.x + way_.x * u + way_.z * w, c.y + .05, c.z + way_.z * u - way_.x * w) for u, w in ((-long, 0), (0, wide_), (long, 0), (0, -wide_))], ["#33432c", "#5c705a", "#33432c", "#5c705a"], [(0, 1, 2, 3)])
for i in range(48):  # some near the stream, and thickly where the roof of leaves comes down to the ground
    a, d, rad = (wild.uniform(-125, 125), wild.uniform(4.5, 20), wild.uniform(.8, 2.1)) if i % 2 else (-132 + 5.5 * i, wild.uniform(22, 25.5), wild.uniform(2, 3.2))
    x, _, z = polar_(a, d)
    if min(math.hypot(q.x - x, q.z - z) for q in line_) > rad + .5:
        thicket((x, deep(x, z), z), rad, FERNS[wild.randrange(3)])
off.done()
r.sky(64, "sky_canopy", .7, (0, -4, 8), segments=32).rig["lm"] = .02
r.light(tuple(Vector((0, 0, 6)) + SUN * 45), "#ffdc9c", 13.5, 96, bulb=1.4, look=880)  # low, and in under the eaves as far as the tree; well beyond the last leaf
r.light((-.3, 3.2, 3.4), "#ffd9ac", 9, 11, bulb=.7)
r.light((-1.2, 2.6, 7.2), "#d3e8e2", 5.5, 9, bulb=.9)  # what the sky sends in after it
r.light((2.6, 2.4, 2.4), "#ffd6a8", 5.5, 8, bulb=.5)
f.home_mat(r, (0, .005, 1.3), 0, "velvet_green", "twig_pale")
r.spawn((0, .03, 1.3), 0)
# The one wall with nothing won, found or grown on it yet.
r.spot("art", (2.3625, 1.55, .6075), (0, -44.8, 0), name="bare boards", size=[.9, 1.2])
r.spot("bits", (0, 3, 9.5), of="leaves", size=[9, 6, 7], rate=2)
r.spot("bits", (0, 2, 5), of="motes", size=[7, 3, 8], rate=9)
r.spot("sound", (0, 4, 9), clip="loop_leaves", volume=.35, reach=26, near=8)
r.spot("sound", (0, 3, 13), name="boughs", clip="CorsNest/loop_boughs", volume=.32, reach=30, near=8)
r.spot("probe", (0, 1.7, 4.3), size=[9.6, 6, 9.6])
r.spot("probe", (0, 1.8, 10), size=[40, 26, 34], open=True)
r.air(ambient="#8f9884", fog=AIR, density=.020, bounds=((0, 2, 6), (11, 9, 14)))

# On the landing: somebody was carrying these and got distracted.
p = r.part("porch_books", (-1.40, 0, -.50), porch=True, solid=True, touch=dict(sounds=["book_0", "book_1"], volume=.5))
y = 0
for k, (h_, wide, thick, turn, c) in enumerate(((.27, .20, .052, 8, "#7a3b2e"), (.25, .185, .036, -14, "#2f5a48"), (.255, .18, .047, 21, "#b98a3a"), (.23, .165, .032, -6, "#33507a"), (.215, .16, .044, 30, "#6b4a78"), (.20, .145, .034, -19, "#a9502f"))):
    book(In(p, (0, y + thick / 2, 0), rot=(0, turn + 180 * (k % 3 != 1), 0)), (h_ / 2, 0, 0), (0, 0, 90), thick, h_, wide, c, k % 2 == 0)
    y += thick + .0004
n = r.part("porch_nest", (-1.40, y, -.50), porch=True)
n.sheet(lambda u, v: (lambda q, g: (math.cos(q) * g[0], g[1], math.sin(q) * g[0]))(2 * math.pi * u, [(0, .001), (.075, .002), (.115, .022), (.128, .048), (.112, .060), (.090, .046), (.060, .026), (0, .020)][round(v * 7)]), 28, 7, "twig", colour="#ffffff")
for k in range(62):
    lay, a, span = (k + .5) / 62, wood.uniform(0, 6.283), wood.uniform(.7, 1.5) * wood.choice((-1, 1))
    rad = .088 + .045 * math.sin((.15 + .72 * lay) * math.pi)
    n.tube([(math.cos(a + span * t) * (rad + .006 * math.sin(t * 8 + k)), .006 + .062 * lay + .005 * math.sin(t * 6 + k), math.sin(a + span * t) * (rad + .006 * math.sin(t * 8 + k))) for t in (0, .3, .6, 1)], [.0026, .0040, .0036, .0014], "withy", seg=4, colour=mix(STICKS[k % 9], STICKS[k * 5 % 9], .4))
for q, s in ((.4, 1), (2.5, .96), (4.6, 1.03)):
    e = In(n, (math.cos(q) * .036, .046, math.sin(q) * .036), rot=(68, 90 - math.degrees(q), 0))
    egg(In(e, (0, -.034 * s, 0)), .026 * s, 1.31, "#a9d6d2", "#5a4a3e", round(q * 10), 30)
r.spot("bunny", (-2.4, .01, 3.0), (0, 110, 0))


def out_of_sight(parts, still):
    """Takes the faces away that nobody can see from anywhere indoors or on the balcony: sticks behind sticks, and the backs of books."""
    pts, faces = [], []
    turned_ = lambda p: Matrix.Translation(p.at) @ place((0, 0, 0), p.rot)
    for p in still:
        at, k = turned_(p), len(pts)
        p.bm.verts.index_update()
        pts += [at @ v.co for v in p.bm.verts]
        faces += [[k + v.index for v in f_.verts] for f_ in p.bm.faces]
    tree = BVHTree.FromPolygons(pts, faces)
    eyes = [Vector((-4.6 + 9.2 * (i + .5) / 9, y, .3 + 11.4 * (k + .5) / 11)) for i in range(9) for k in range(11) for y in (.10, .9, 1.7)]
    eyes += [Vector((nx + x, y, nz + z)) for x in (-.6, 0, .6) for y in (.65, 1.1) for z in (-.6, 0, .6)]
    eyes += [Vector((x, y, z)) for x in (-1.2, 0, 1.2) for y in (.6, 1.6) for z in (-2, -.6)]
    eyes += [Vector((3.6 * math.cos(q), y, 9 + 3.25 * math.sin(q))) for q in (math.pi * k / 10 for k in range(11)) for y in (.5, 1.3, 2.0)]  # leaning out over the rail
    for p in parts:
        at, gone = turned_(p), []
        turn = at.to_3x3()
        p.bm.normal_update()
        for f_ in p.bm.faces:
            c, n = at @ f_.calc_center_median(), turn @ f_.normal
            looks = sorted((e for e in eyes if (e - c).dot(n) > -.03), key=lambda e: (e - c).length)
            if p.name == "nest" and (f_.calc_area() > .010 or tree.ray_cast(c + n * .001, n, .08)[0] is None):
                continue  # only what has another stick right in front of it, and never what lies behind them all
            own_ = [at @ v.co for v in f_.verts]
            some = [c, *(c.lerp(q, .94) for q in own_), *(c.lerp((q + g) / 2, .94) for q, g in zip(own_, own_[1:] + own_[:1])), *(c.lerp(q, .5) for q in own_)]
            if not any(tree.ray_cast(q, (e - q).normalized(), (e - q).length)[0] is None for q in (q + n * .001 for q in some) for e in looks):
                gone.append(f_)
        print("[cor] out of sight:", p.name, len(gone), "of", len(p.bm.faces))
        bmesh.ops.delete(p.bm, geom=gone, context="FACES")


named, line_ = {p.name: p for p in r.parts}, r._line
hidden = [named[k] for k in ("nest", "finds", "shelves", "dresser", "balcony", "old_tree", "doorframe")]
r._line = lambda: (line_(), out_of_sight(hidden, hidden + [named[k] for k in ("walls", "floor", "roof")]))  # when what is open has been given its inside
r.save()
