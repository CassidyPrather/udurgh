"""For somebody who just likes rain: a warm room, a big wet window, a porch with a tin roof, and nothing to do."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
sys.path.append(str(pathlib.Path(__file__).resolve().parent / "Rain"))
import crockery
import flora
import furniture as f
import horizon
import bmesh
from firs import fir
from kit import Room, mix, place, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from shell import along, shell

r = Room("Rain", seed=5)
rng = r.random
leafy = flora.foliage(r, sway=.06)
r.mat("sky_wet", shader="Sky", props={
    "_Top": "#27343f*1.0", "_Middle": "#4a5d68*1.0", "_Low": "#74898f*0.95", "_Curve": 1.1, "_BakeBoost": 2.2,
    "_Clouds": "#9fb0b6*0.75@0.95", "_CloudScale": 2.3, "_CloudSpeed": .03})
r.mat("wall_teal", "#4f6f6c", tex="plaster", tile=2.4, gloss=.15, relief=.8)
r.mat("wall_boards", "#b9c2ae", tex="boards", tile=1.5, gloss=.25)
r.mat("roof_boards", "#d2bd97", tex="boards", tile=1.7, gloss=.3)
r.mat("floor_boards", "#c0a680", tex="boards", tile=1.9, gloss=.42)
r.mat("timber", "#8c745c", tex="boards", tile=1.4, gloss=.45)
r.mat("turned", "#c99a74", tex="cedar", tile=.8, gloss=.5)
r.mat("wet_deck", "#8b8478", tex="planks", tile=2.1, gloss=.78)
r.mat("tin", "#6d7a7c", tex="rust", tile=2.6, metal=.5, gloss=.6)
r.mat("zinc", "#9aa6a8", tex="skim", tile=.9, metal=.75, gloss=.55, relief=False)
r.mat("wet_glass", shader="RainGlass", props={"_Low": "#141f20", "_High": "#566b73", "_LightA": "#ffb768*1.1", "_LightB": "#7fc7d8*0.6", "_Horizon": -.15, "_Rain": .8, "_Scale": 5})
r.mat("puddle", shader="Water", colour="#5d7d80", alpha=.55, props={"_Deep": "#0d1b1e@0.92", "_WaveSize": 1.1, "_WaveHeight": .07})
r.mat("rainwater", "#35606e", shader="Glass", alpha=.50, gloss=.97)  # enough of it together to have a colour
# Water on wood and in the mud: darker than what it lies on, it shines, and it thins to nothing at its edge (sway= says how much is there).
r.mat("soaked", shader="Water", colour="#241c17", alpha=.40, props={"_Deep": "#0e0b0a@0.58", "_WaveSize": .5, "_WaveHeight": .022, "_WaveSpeed": .35, "_Thin": 1})
r.mat("glaze", "#cfc2a6", gloss=.68)
r.mat("clay", "#a9674a", tex="skim", tile=.4, gloss=.16)
r.mat("hide", "#7a5236", tex="cloth", tile=.9, gloss=.42)
r.mat("linen_drape", "#d3c6a8", tex="cloth", tile=.45, gloss=.07, wrap=.8, twosided=True)
r.mat("slate", "#59646a", tex="skim", tile=.8, gloss=.35)
r.mat("stove", "#24282b", metal=.5, gloss=.45)
r.mat("ember_glass", "#3a2015", tex="hearth_x", relief=False, gloss=.6, glow="#ffe2c4", power=1.2)  # the fire is in the picture
r.mat("lampshade", "#fff0d2", tex="cloth", tile=.5, gloss=.08, glow="#ffbf78", power=.85)
r.mat("quilt", "#ffffff", tex="cloth", tile=.5, gloss=.08, wrap=.7)
r.mat("book", (2.4, 2.4, 2.4), tex="cloth", tile=.4, gloss=.2)  # The cloth is a mid grey, and the books have colours of their own.
r.mat("paper", "#efe3c6", gloss=.1)
r.mat("tea", "#7a3a16", gloss=.9)
r.mat("rubber", "#e3b23a", gloss=.75)
r.mat("gum", "#5b3d25", gloss=.35)
r.mat("oilskin", "#dda92f", tex="cloth", tile=.9, gloss=.55, twosided=True)
r.mat("umbrella", "#a63a3a", gloss=.4, twosided=True)
r.mat("vinyl", "#101114", gloss=.8)
r.mat("swing_paint", "#8fb0a6", tex="planks", tile=1.7, gloss=.4)
r.mat("rope", "#b7a27c", tex="rope", tile=.08, gloss=.08, relief=1.2)
r.mat("knit", "#ffffff", tex="knit", tile=.055, gloss=.05, wrap=.7, relief=1.1)  # pale, to be dyed: ten stitches to a repeat
r.mat("coir", "#ffffff", tex="coir", tile=.24, gloss=.04, relief=1.2, covers=True)
r.mat("cut_wood", "#e0b98a", tex="cedar", tile=.5, gloss=.12)
r.mat("log_end", "#e2d8ca", tex="logend", tile=1, gloss=.12)  # 26 cm of a sawn trunk, its heart in the middle
r.mat("wet_leaf_ground", "#ffffff", tex="duff_big", tile=3.2, gloss=.42, relief=1.1)
r.mat("wet_stone", "#ffffff", tex="wetrock", tile=.9, gloss=.6, relief=1.2)
r.mat("wet_timber", "#6b5342", tex="boards", tile=1.4, gloss=.82)
TEX = dict(wet_timber="boards", timber="boards", turned="cedar", wall_boards="boards", roof_boards="boards", floor_boards="boards", wet_deck="planks", swing_paint="planks", cut_wood="cedar")


# The wood beyond the porch. Art/rooms/Rain/make_textures.py and make_firs.py draw what it wears, firs.py builds the near ones.
r.mat("boughs", (1.02, 1.12, 1.62), tex="boughs_cut", cutout=.45, gloss=.24, wrap=.8, sway=.05, twosided=True, relief=False)
r.mat("fir_bark", "#ffffff", tex="firbark", tile=1.5, gloss=.42, relief=1.2, twosided=True)
r.mat("afloat", "#ffffff", tex="pads_cut", cutout=.45, gloss=.62, twosided=True, relief=False)
r.mat("under", "#ffffff", tex="under_cut", cutout=.45, gloss=.22, wrap=.7, sway=.03, twosided=True, relief=False)
r.mat("wood_near", "#000000", tex="wood_cut", cutout=.45, gloss=0, glow="#ffffff", power=.44, twosided=True, relief=False)  # nothing lights these two: the light is in the picture
r.mat("wood_mist", "#000000", tex="mist_cut", cutout=.45, gloss=0, glow="#ffffff", power=.35, twosided=True, relief=False)

# -- how things are put together here ---------------------------------------------------------------------------

wood = random.Random(77)
GRAIN = {"boards": "u", "planks_dark": "u"}
ROWS = {"boards": [(k + .5) / 8 for k in range(8)], "planks": [.09, .237, .38, .53, .67, .81, .95], "planks_dark": [.05, .17, .32, .44, .56, .67, .78, .89]}


def euler(m):
    if abs(m[1][2]) > .99999:  # straight up or down, where two of the three turns are one
        return -90 * math.copysign(1, m[1][2]), math.degrees(math.atan2(-m[2][0], m[0][0])), 0
    return (math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


class aside:
    """What is made in here takes nothing from the luck that the rest of the room was made with."""

    def __enter__(self):
        self.was = [(q, q.getstate()) for q in (wood, laid, rng)]

    def __exit__(self, *_):
        for q, state in self.was:
            q.setstate(state)


def puddle(p, at, rad, seed, mat="soaked", n=28, ragged=.30, depth=1.0, high=.0028):
    """Water that lies about: rad is how far it goes, x and z, and it goes further in some places than in others."""
    x, y, z = at

    def lie(u, v):
        a, v = math.tau * u, (0, .55, .82, 1)[round(v * 3)]
        k = v * (1 + ragged * noise.noise(Vector((math.cos(a) * 1.3 + seed * 3, math.sin(a) * 1.3, seed))) + ragged * .35 * noise.noise(Vector((math.cos(a) * 3.1, math.sin(a) * 3.1, seed * 1.7))))
        return x + math.cos(a) * rad[0] * k, y + high, z - math.sin(a) * rad[1] * k
    edge = [lie(i / n, 1) for i in range(n)]

    def full(co):
        a = math.atan2(-(co.z - z), co.x - x) / math.tau % 1
        e = edge[round(a * n) % n]
        far = math.hypot(co.x - x, co.z - z) / max(1e-6, math.hypot(e[0] - x, e[2] - z))
        return depth * max(0, min(1, (1 - far) * 2.6))
    p.sheet(lie, n, 3, mat, sway=full)


def beads(p, at, inner, outer, count, own, size=.0045, squash=1.0):
    """Drops that jumped, lying where they came down."""
    for _ in range(count):
        a, q, k = own.uniform(0, 6.28), own.uniform(inner, outer), size * own.uniform(.5, 1.5)
        p.lathe([(k, 0), (k * .74, k * .36), (0, k * .52)], (at[0] + math.cos(a) * q, at[1] + .0004, at[2] + math.sin(a) * q * squash), "glass_clear", 6, caps=False, scale=(1, 1, own.uniform(.75, 1.25)))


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
        if shape == "mesh":
            return lambda points, *a, **k: make([self.q(*p) for p in points], *a, **k)
        if shape == "sheet":
            return lambda point, *a, **k: make(lambda u, v: self.q(*point(u, v)), *a, **k)
        n = 2 if shape in ("cyl", "prism", "plate", "card") else 1

        def go(*a, rot=(0, 0, 0), **k):
            m = self.m @ place(a[n], rot)
            return make(*a[:n], tuple(m.translation), *a[n + 1:], rot=euler(m), **k)
        return go


def timber(p, a, b, w, t, mat, up=(0, 1, 0), bevel=.005, ends=True, cuts=1, shut=(True, True), **k):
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
    x, y, c, n = w / 2, t / 2, min(bevel, w * .3, t * .3), (b - a).length / 2
    if ends and not isinstance(cuts, list):
        p.part.box((w, t, 2 * n), tuple(m.translation), mat, euler(m), bevel=bevel, uv_all=uv, **k)
        return
    if isinstance(cuts, list):  # a board of the porch
        edge, stops = [(-x, -y), (-x, y - c), (c - x, y), (x - c, y), (x, y - c), (x, -y), (-x, -y)], [v - n for v in cuts]
    else:
        edge, stops = [(x, c - y), (x - c, -y), (c - x, -y), (-x, c - y), (-x, y - c), (c - x, y), (x - c, y), (x, y - c)], [(2 * i / cuts - 1) * n for i in range(cuts + 1)]
        if c < 1e-4:
            edge = [(x, -y), (-x, -y), (-x, y), (x, y)]
        edge.append(edge[0])
    # Its sides are flat to the light right up to the arris, or a beam looks like a pole.
    b_ = bmesh.new()
    flat = b_.faces.layers.int.new("flat")
    rows = [[b_.verts.new(m @ Vector((*q, s))) for q in edge[:-1]] for s in stops]
    for lo_, hi_x in zip(rows, rows[1:]):
        for i in range(len(edge) - 1):
            j = (i + 1) % len(lo_)
            f_ = b_.faces.new([lo_[i], hi_x[i], hi_x[j], lo_[j]])
            f_[flat] = 2 if c >= 1e-4 and math.dist(edge[i], edge[i + 1]) < c * 1.5 else 1
    if isinstance(cuts, list):  # shut, so that it needs no lining
        for ring_ in [rows[0]] * shut[0] + [rows[-1][::-1]] * shut[1]:
            b_.faces.new(ring_)[flat] = 1
    p.part._take(b_, mat, Matrix(), uv_all=uv, **k)


laid = random.Random(31)  # luck of their own for the boards, so that nothing else moves when one is added


def lengths(a0, a1, shortest, longest):
    """A row of boards from a0 to a1, cut where they happen to end."""
    out, a = [], a0 - laid.uniform(0, longest * .8)
    while a < a1:
        b = a + laid.uniform(shortest, longest)
        if b > a1 - shortest * .4:
            b = a1
        if b > a0 + .3:
            out.append((max(a, a0), b))
            a = b
        else:
            a = a0 if b > a0 else b
    return out


def widths(b0, b1, least, most):
    """Boards side by side from b0 to b1."""
    n = max(1, round((b1 - b0) / ((least + most) / 2)))
    w_ = [laid.uniform(least, most) for _ in range(n)]
    k, out, b = (b1 - b0) / sum(w_), [], b0
    for v in w_:
        out.append((b, b + v * k))
        b += v * k
    return out


def planking(p, point, rows, mat, outline=None, groove=.004, edge=.006, tones=(.72, 1), bends=()):
    """Boards laid side by side, in one skin so that light runs over them unbroken: a vee between each and the next, a grain
    and a shade of its own to every one. point(a, b, out) is where a place along the grain and across it is; rows are
    (from, to, [(from, to), ...]), across and then along. outline: what they are cut to. bends: where a long one gives a little."""
    b_, corner = bmesh.new(), {}
    uv, flat, no = b_.loops.layers.uv.new("UVMap"), b_.faces.layers.int.new("flat"), b_.faces.layers.int.new("no")
    tu, tv = r.tiles(mat)
    tex, shades = TEX.get(mat, "boards"), []
    along_u = tex in GRAIN
    high = tv if along_u else tu

    def vert(a, b, d):
        key = (round(a, 4), round(b, 4), round(d, 4))
        if key not in corner:
            corner[key] = b_.verts.new((a, b, d))
        return corner[key]
    ends = [sorted({round(v, 4) for run in runs for v in run} | {round(v, 4) for v in bends}) for *_, runs in rows]
    for k, (b0, b1, runs) in enumerate(rows):
        below = sorted(set(ends[k]) | set(ends[k - 1] if k and abs(rows[k - 1][1] - b0) < 1e-4 else ()))
        above = sorted(set(ends[k]) | set(ends[k + 1] if k + 1 < len(rows) and abs(rows[k + 1][0] - b1) < 1e-4 else ()))
        for a0, a1 in runs:
            shade = laid.uniform(*tones)
            shades.append((shade, shade * laid.uniform(.95, 1), shade * laid.uniform(.88, 1)))
            off, across = laid.uniform(0, 7), (laid.choice(ROWS[tex]) if tex in ROWS else laid.random()) * high - (b0 + b1) / 2
            cuts = [a0, *(v for v in bends if a0 + 1e-3 < v < a1 - 1e-3), a1]
            for c0, c1 in zip(cuts, cuts[1:]):
                lo_, hi_x = ([v for v in side if c0 - 1e-4 <= v <= c1 + 1e-4] for side in (below, above))
                e = min(edge, (b1 - b0) * .3)
                strips = [([(v, b0, -groove) for v in lo_], [(v, b0 + e, 0) for v in lo_], 2), ([(v, b0 + e, 0) for v in lo_], [(v, b1 - e, 0) for v in hi_x], 1), ([(v, b1 - e, 0) for v in hi_x], [(v, b1, -groove) for v in hi_x], 2)]
                for under_, over_, kind in strips:
                    i = j = 0
                    while i < len(under_) - 1 or j < len(over_) - 1:  # from one end to the other, always by the nearer of the two corners
                        low_ = j == len(over_) - 1 or i < len(under_) - 1 and under_[i + 1][0] <= over_[j + 1][0]
                        three = (under_[i], under_[i + 1], over_[j]) if low_ else (under_[i], over_[j + 1], over_[j])
                        i, j = (i + 1, j) if low_ else (i, j + 1)
                        face = b_.faces.new([vert(*q) for q in three])
                        face[flat], face[no] = kind, len(shades) - 1
                        for l in face.loops:
                            a, b, _ = l.vert.co
                            l[uv].uv = ((a + off) / tu, (b + across) / tv) if along_u else ((b + across) / tu, (a + off) / tv)
    if outline:
        size = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
        for a, b in zip(outline, outline[1:] + outline[:1]):
            out = Vector((b[1] - a[1], a[0] - b[0], 0)) * (1 if size > 0 else -1)
            bmesh.ops.bisect_plane(b_, geom=b_.verts[:] + b_.edges[:] + b_.faces[:], plane_co=(*a, 0), plane_no=out, clear_outer=True, dist=1e-5)
    low_down = {v: v.co.z < -groove * .5 for v in b_.verts}
    for v in b_.verts:
        v.co = Vector([round(c, 5) for c in point(*v.co)])
    b_.normal_update()
    probe = max(b_.faces, key=lambda f_: f_.calc_area())
    c = probe.calc_center_median()
    a, b, _ = rows[len(rows) // 2][2][0][0], rows[len(rows) // 2][0], 0
    if probe.normal.dot(Vector(point(a, b, .1)) - Vector(point(a, b, 0))) < 0:
        bmesh.ops.reverse_faces(b_, faces=b_.faces[:])
    of, n = [(f_[no], [low_down[l.vert] for l in f_.loops]) for f_ in b_.faces], len(p.bm.faces)
    p._take(b_, mat, Matrix(), uv="keep", colour="#ffffff")
    p.bm.faces.ensure_lookup_table()
    for i, (k, deep_) in enumerate(of):
        for l, dirt in zip(p.bm.faces[n + i].loops, deep_):
            l[p.col] = (*(c * (.16 if dirt else 1) for c in shades[k]), 0)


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
    p.sheet(lambda u, v: tuple(rings[round(v * (len(rings) - 1))][round(u * n) * way % n]), n, len(rings) - 1, mat, uv_scale=(max(1, round(girth / tile)), max(.2, long / tile)), **k)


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


def pillow(p, at, rot, w, h, t, mat, colour, edge=None, floor=None, back=None, n=7):
    """A cushion, sunk a little into the floor it stands on and leaning on whatever is at back: (height, z)."""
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
    p.sheet(lambda u, v: at + side(1)(1 - u, v), n, n, mat, colour=colour)
    p.sheet(lambda u, v: at + side(-1)(u, v), n, n, mat, colour=colour)
    rim = [(i / n, 0) for i in range(n)] + [(1, i / n) for i in range(n)] + [(1 - i / n, 1) for i in range(n)] + [(0, 1 - i / n) for i in range(n + 1)]
    p.tube([at + side(1)(*q) for q in rim], .006, mat, seg=4, colour=edge or colour)


def rope(p, a, b, size, mat, lay=.12):
    """Three strands from a to b."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    s = way.orthogonal().normalized()
    t = way.cross(s)
    ring_ = [s * math.cos(q) + t * math.sin(q) for q in (math.tau * i / 9 for i in range(9))]
    p.sheet(lambda u, v: a + (b - a) * v + ring_[round(-u * 9) % 9] * size * 1.03, 9, 1, mat, uv_scale=(1, max(1, round((b - a).length / (size * 6.6)))))  # the strands are in the picture


def ring(p, c, a, b, thick, mat, n=16, seg=6, **k):
    """A closed ring of wire."""
    n, seg = max(10, round(n * .75)), max(4, seg - 1)
    pts = oval(c, a, b, n)
    p.tube([tuple(q) for q in pts + pts[:1]], thick, mat, seg=seg, **k)


def book(p, at, rot, t, h, d, colour, gilt=True):
    """Boards, a block of pages and a round spine, which faces +z."""
    b, lip = In(p, at, rot), min(.007, t * .24)
    for s in (-1, 1):
        b.box((.003, h, d), (s * (t / 2 - .0015), h / 2, 0), "book", bevel=0, colour=colour)
    b.box((t - .006, h - .009, d - .006), (0, h / 2, -.0035), "paper", bevel=0)
    back = lambda out: lambda u, v: ((.5 - u) * (t + out), 0, d / 2 - .001 + lip * math.cos(math.pi * (u - .5)) + out)
    b.sheet(lambda u, v: (lambda q: (q[0], h * v, q[2]))(back(0)(u, v)), 3, 1, "book", colour=colour)
    for y, s in ((h, -1), (0, 1)) if abs(rot[2]) > 45 else ((h, -1),):  # the ends of the spine that show
        b.sheet(lambda u, v: (lambda q: (q[0], y, d / 2 - .007 + (q[2] - d / 2 + .007) * v))(back(0)(.5 + (u - .5) * s, 0)), 3, 1, "book", colour=colour)
    if gilt:
        for y in (.16, .8):
            b.sheet(lambda u, v: (lambda q: (q[0], h * (y + .025 * v), q[2]))(back(.0025)(u, v)), 3, 1, "brass_dull")


COVERS = ("#8e3b36", "#c9a24b", "#2f5d73", "#e6dcc3", "#4f6f4a", "#6b4a6e", "#c4703f", "#1f2f46", "#b9b09a", "#3f2f2a", "#7f8f6a")


def books(p, x0, x1, y, front, tall, deep=.15, seed=0):
    """A row on a shelf from x0 to x1, spines out. The last few lean if there is room to."""
    x, last, slant = x0, tall, None
    while x < x1 - .02:
        t, h_ = wood.uniform(.022, .054), tall * wood.uniform(.68, .97)
        d, c = deep * wood.uniform(.8, 1), mix(wood.choice(COVERS), "#ffffff", wood.uniform(0, .1))
        q = math.radians(wood.uniform(9, 17)) if x > x0 + .1 and wood.random() < .09 else 0
        if q:
            low = x + min(h_ * math.cos(q), last) * math.tan(q)
            if low + t > x1:
                break
            at_, q_ = low, q
            if slant:  # the one before it leans as well: against that, then, and not on the air beside it
                at_, q_ = slant
            book(p, (at_ + t / 2 * math.cos(q_), y + t / 2 * math.sin(q_), front - d / 2), (0, 0, math.degrees(q_)), t, h_, d, c, wood.random() < .3)
            slant = at_ + t / math.cos(q_) + .002, q_
            x = low + t / math.cos(q) + .002
            if x < x1 - .1:
                x += wood.uniform(.02, .1)
        else:
            if x + t > x1:
                break
            book(p, (x + t / 2, y, front - d / 2 - wood.uniform(0, .012)), (0, 0, 0), t, h_, d, c, wood.random() < .3)
            x += t + .0015
            slant = None
        last = h_
    return x


def blob(p, c, rad, mat, n=12, **k):
    """A drop of something on something: a domed stud, facing the way k says."""
    p.lathe([(rad, 0), (rad * .82, rad * .45), (0, rad * .72)], c, mat, max(8, n - 4), caps=False, **k)


# -- what gives way: glass with a web in it, what the frame keeps of it, and ash -----------------------------------

r.mat("crack_line", "#eef5f6", gloss=.35, twosided=True)
r.mat("burnt_ground", "#ffffff", tex="burnt", tile=.9, gloss=.05)
r.mat("charred", "#ffffff", tex="cobble", tile=.14, gloss=.3, relief=1.1)


def clipped(poly, outline):
    """What of a flat shape lies within an outline that has no dents. Both go anticlockwise."""
    for a, b in zip(outline, outline[1:] + outline[:1]):
        side = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        kept = []
        for q, w_ in zip(poly, poly[1:] + poly[:1]):
            u, v = side(q), side(w_)
            if u >= 0:
                kept.append(q)
            if u * v < 0:
                kept.append((q[0] + (w_[0] - q[0]) * u / (u - v), q[1] + (w_[1] - q[1]) * u / (u - v)))
        poly = kept
    return poly if len(poly) > 2 else []


def flat_shapes(p, shapes, mat, z=0, both=True, **kw):
    """Flat shapes of (x, y), seen from +z, and from behind too unless nobody can get there."""
    points, faces = [], []
    for s in shapes:
        for way in (1, -1) if both else (1,):
            n = len(points)
            points += [(x, y, z - (way < 0) * .0006) for x, y in s]
            faces.append([n + i for i in range(len(s))][::way])
    if faces:
        p.mesh(points, faces, mat, closed=False, **kw)


def streak(a, b, wa, wb):
    d = math.dist(a, b) or 1
    x, y = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    return [(a[0] - x * wa, a[1] - y * wa), (b[0] - x * wb, b[1] - y * wb), (b[0] + x * wb, b[1] + y * wb), (a[0] + x * wa, a[1] + y * wa)]


def edges_(p, lines, lift):
    """Broken edges catch the light: thin and white, a little in front of the glass."""
    flat_shapes(p, [s for s in lines if s], "crack_line", lift, False)


def web(p, outline, mat, hit, own, hole=.03, spokes=8, wide=.0017, lift=.003, both=True, **kw):
    """A pane that has been hit once: a hole, cracks running out from it, and others from each of those to the next."""
    rows = [hole, hole * 2.9, hole * 7, 3 * max(math.dist(hit, q) for q in outline)]
    at = []
    for i in range(spokes):
        a = math.tau * (i + own.uniform(-.32, .32)) / spokes
        at.append([(hit[0] + math.cos(a) * q * k, hit[1] + math.sin(a) * q * k) for q, k in zip(rows, (own.uniform(.7, 1.3), own.uniform(.75, 1.25), own.uniform(.75, 1.25), 1))])
    cells, lines = [], []
    for A, B in zip(at, at[1:] + at[:1]):
        cells += [clipped([A[j], A[j + 1], B[j + 1], B[j]], outline) for j in range(3)]
        lines += [clipped(streak(A[j], A[j + 1], wide * (1, .8, .55)[j], wide * (.8, .55, .3)[j]), outline) for j in range(3)]
        lines += [clipped(streak(A[j], B[j], wide * (1.2, .7, .5)[j], wide * (1.2, .7, .5)[j]), outline) for j in range(2) if own.random() < (1, .8)[j]]
    flat_shapes(p, [c for c in cells if c], mat, 0, both, **kw)
    edges_(p, lines, lift)


def jagged(p, outline, mat, own, hit=None, spokes=8, lift=.003, both=True, **kw):
    """What the putty still has hold of when the rest is on the floor: daggers, all pointing to where it was hit."""
    if hit is None:
        k = own.uniform(.35, .65), own.uniform(.35, .65)
        hit = tuple(min(q[c] for q in outline) + k[c] * (max(q[c] for q in outline) - min(q[c] for q in outline)) for c in (0, 1))
    far = 3 * max(math.dist(hit, q) for q in outline)
    ways = [math.tau * (i + own.uniform(-.34, .34)) / spokes for i in range(spokes)]

    def to_edge(a):
        x, y = hit[0] + math.cos(a) * far, hit[1] + math.sin(a) * far
        return max(math.dist(hit, q) for q in clipped(streak(hit, (x, y), .0005, .0005), outline))
    teeth, lines = [], []
    for i, a in enumerate(ways):
        b = ways[(i + 1) % spokes] + (math.tau if i == spokes - 1 else 0)
        if own.random() < .14:
            continue
        c = a + (b - a) * own.uniform(.25, .75)
        q = [(hit[0] + math.cos(w_) * d, hit[1] + math.sin(w_) * d) for w_, d in (
            (a, to_edge(a) * own.uniform(.66, 1)), (a, far), (b, far), (b, to_edge(b) * own.uniform(.66, 1)), (c, to_edge(c) * own.choice((own.uniform(.28, .5), own.uniform(.5, .8), own.uniform(.7, .95)))))]
        teeth.append(clipped(q, outline))
        lines += [clipped(streak(q[u], q[v], .0014, .0008), outline) for u, v in ((3, 4), (4, 0))]
    flat_shapes(p, [s for s in teeth if s], mat, 0, both, **kw)
    edges_(p, lines, lift)


def slivers(p, at, spread, count, mat, own, size=.05, thick=.004):
    """Bits of it, lying where they fell. spread is how far, x and z."""
    for _ in range(count):
        s, a = size * own.uniform(.45, 1.2), own.uniform(0, 6)
        o = [(math.cos(a + t) * s * own.uniform(.5, 1), math.sin(a + t) * s * own.uniform(.35, .8)) for t in (0, 1.9, 3.9)]
        p.prism(o, thick, (at[0] + own.uniform(-1, 1) * spread[0], at[1] + .0005, at[2] + own.uniform(-1, 1) * spread[1]), mat, (own.uniform(0, 1.5), 0, own.uniform(0, 1.5)))


def glazing(name, m, lights, mat, hit, seed, both=True, spokes=8, hole=.03, keep=(), **more):
    """A window as it is, as it is once something sharp has been through it, and as it is after that. m is where, +z the way
    it is looked at from; lights are its panes, as outlines; hit is where. It hands back the broken one, for bits on the sill."""
    own, at, rot = random.Random(seed), tuple(m.translation), euler(m)
    whole = r.part(name, at, rot, shatter=dict(of="glass", cracked=name + "_cracked", broken=name + "_broken", **more), turned=True, loose=True)
    cracked, broken = (r.part(name + tail, at, rot, turned=True, loose=True) for tail in ("_cracked", "_broken"))
    flat_shapes(whole, lights, mat, 0, both)
    for k, light in enumerate(lights):
        here = len(clipped([(hit[0] - .001, hit[1] - .001), (hit[0] + .001, hit[1] - .001), (hit[0], hit[1] + .001)], light)) > 2
        if here:
            web(cracked, light, mat, hit, own, hole, both=both)
        else:
            flat_shapes(cracked, [light], mat, 0, both)
        if k in keep:
            flat_shapes(broken, [light], mat, 0, both)
        else:
            jagged(broken, light, mat, own, hit if here else None, spokes, both=both)
    return whole, broken


def ashes(p, at, rad, seed, high=.2, ends=5, sx=1, sz=1, nu=18, nv=4, end="charred", ragged=.24, mat="burnt_ground"):
    """A heap of ash, rad across from the middle, with the ends of whatever it was sticking out of it."""
    own, at = random.Random(seed), Vector(at)

    def lie(u, v):
        a = -math.tau * u
        q = v * rad * (1 + ragged * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, seed * 1.3))))
        x, z = math.cos(a) * q * sx, math.sin(a) * q * sz
        lump = 1 + .8 * noise.noise(Vector((x / rad * 2.6, seed, z / rad * 2.6)))
        return at + Vector((x, .004 + high * rad * max(0, 1 - v * v) ** 1.3 * lump, z))

    def tint(co):
        d = co - at
        far = math.hypot(d.x / sx, d.z / sz) / rad
        k = .42 + 1.5 * noise.noise(co * (3.4 / rad ** .6) + Vector((seed, 0, 0)))
        return mix("#2a2725", "#ffffff", max(.1, min(1, k)) * max(.1, min(1, 2.2 - 2 * far)))
    p.sheet(lie, nu, nv, mat, colour=tint)
    for i in range(ends):
        a, d, w_ = own.uniform(0, 6.28), rad * own.uniform(.15, .7), own.uniform(0, 6.28)
        long, thick = rad * own.uniform(.28, .55), max(.006, rad * own.uniform(.035, .06))
        c = at + Vector((math.cos(a) * d * sx, .004 + high * rad * (1 - (d / rad) ** 2) + thick * .5, math.sin(a) * d * sz))
        way = Vector((math.cos(w_), own.uniform(-.1, .35), math.sin(w_))).normalized() * long / 2
        p.tube([c - way, c + way * .2, c + way], [thick * .8, thick, thick * .4], end, seg=6, colour=own.choice(("#2a2522", "#3a332e", "#211e1c")))


# -- the cabin -------------------------------------------------------------------------------------------------

plan = [(2.7, 0), (3.5, 4.4), (2.3, 7.3), (-1.9, 7.7), (-3.8, 4.4), (-2.9, 0)]
h = lambda x, z: 4.35 - .30 * abs(x - .15) - .055 * z + .05 * math.sin(z * .9)
porch_hole, big, side = (1.35, 3.25, 0, 2.45), (.45, 3.75, .72, 2.72), (.75, 3.0, .95, 2.35)
shell(r, plan, h, "wall_teal", "floor_boards", "roof_boards", {0: [porch_hole], 2: [big], 3: [side]}, skirting="timber", ceiling=False, floor=False, mats={0: "wall_boards", 2: "wall_boards"})
r.doorframe("walnut", "brass_dull")
L = lambda i: math.dist(plan[i], plan[(i + 1) % 6])
fl = r.part("floor", solid=True)
fl.prism(plan, .19, (0, -.2, 0), "floor_boards")
planking(fl, lambda a, b, d: (b, d, a), [(b0, b1, lengths(0, 7.7, 1.5, 3.3)) for b0, b1 in widths(-3.8, 3.5, .112, .15)], "floor_boards", [(z, x) for x, z in plan], tones=(.66, 1), bends=[1.1 * i for i in range(1, 7)])


def W(p, i, s=0, y=0, z=0, rot=(0, 0, 0)):
    """Measured along wall i: s from its first corner, y up, z into the room. The wall fills z from -.18 to 0."""
    x0, z0, yaw = along(plan[i], plan[(i + 1) % 6], 0)
    return In(In(p, (x0, 0, z0), (0, yaw, 0)), (s, y, z), rot)


def wall_x(z, right):
    """Where the inside of a long wall is, at z."""
    pts = [(-9, 2.7 - 9 * .1818), (0, 2.7), (4.4, 3.5), (7.3, 2.3), (12, .36)] if right else [(-9, -1.06), (0, -2.9), (4.4, -3.8), (7.7, -1.9), (12, .57)]
    for (z0, x0), (z1, x1) in zip(pts, pts[1:]):
        if z <= z1:
            return x0 + (x1 - x0) * (z - z0) / (z1 - z0)


# Boards on the walls: level ones where there is a window or a way out, and upright painted ones up to the rail elsewhere.
r.mat("wainscot", "#96a38e", tex="skim", tile=1.1, gloss=.36, relief=.8)
RAIL = .905
lined = r.part("wall_lining")
for i, hole in ((0, porch_hole), (2, big)):
    w, n, ridge = W(lined, i), L(i), (.15 - plan[i][0]) / (plan[(i + 1) % 6][0] - plan[i][0]) * L(i)
    tops = [(s, (lambda q: h(q[0], q[2]))(w.q(s, 0, 0))) for s in ((0, ridge, n) if i == 2 else (0, n / 3, n * 2 / 3, n))]
    rows = []
    for y0, y1 in ((.02, hole[2]), (hole[2], hole[3]), (hole[3], max(y for _, y in tops) + .02)):
        for b0, b1 in widths(y0, y1, .118, .131) if y1 - y0 > .05 else ():
            rows.append((b0, b1, lengths(0, n, 1.1, 2.7) if y0 != hole[2] and y1 > .05 else lengths(0, hole[0] - .02, .5, 2) + lengths(hole[1] + .02, n, .5, 2)))
    planking(lined, lambda a, b, d: w.q(a, b, .010 + d), rows, "wall_boards", [(0, .02), (n, .02), *tops[::-1]], tones=(.7, 1))
DEEP = .36  # the shelves at either end of the window seat
wedge = lambda i, z: abs(z) * 1.14 + .01  # how far along the wall next to it that is
for i, runs, rail in ((1, [(0, L(1) - wedge(1, DEEP))], [(.05, L(1) - wedge(1, DEEP))]), (3, [(wedge(3, DEEP), L(3))], [(wedge(3, DEEP), side[0] - .145), (side[1] + .145, L(3) - .05)]),
                      (4, [(0, L(4))], [(.05, 1.53), (2.70, 2.86), (4.24, L(4) - .05)]), (5, [(0, 1.95), (3.85, L(5))], [(.05, 1.955), (3.845, L(5) - .05)])):
    w = W(lined, i)
    for s0, s1 in runs:
        planking(lined, lambda a, b, d: w.q(b, a, .012 + d), [(b0, b1, [(.10, RAIL)]) for b0, b1 in widths(s0, s1, .085, .098)], "wainscot", groove=.0045, edge=.007, tones=(.86, 1))
    for s0, s1 in rail:
        timber(w, (s0, RAIL - .020, .015), (s1, RAIL - .020, .015), .056, .022, "timber", up=(0, 0, 1), bevel=.006)
        timber(w, (s0, RAIL + .020, .018), (s1, RAIL + .020, .018), .048, .022, "timber", bevel=.008)

# The roof: boards you see from underneath, tin on top of them, and a board along the edge between the two.
eave = lambda z, right: wall_x(z, right) + (.27 if right else -.27)
top = r.part("ceiling")
for right in (True, False):
    P = lambda u, v, lift=0: (lambda z: (lambda x: (x, h(x, z) + lift, z))(.15 + (eave(z, right) - .15) * u))(-.3 + 8.4 * v)
    flip = (lambda u: 1 - u) if right else (lambda u: u)
    s_ = 1 if right else -1
    reach_ = [(z, abs(eave(z, right) - .15)) for z in (-.3, 0, 4.4, 7.3 if right else 7.7, 8.1)]
    planking(top, lambda a, b, d: (.15 + s_ * b, h(.15 + s_ * b, a) - d, a), [(b0, b1, lengths(-.3, 8.1, 2, 3.6)) for b0, b1 in widths(0, 4.3, .13, .145)], "roof_boards",
             [(-.3, 0), (8.1, 0), *reach_[::-1]], tones=(.7, 1), bends=[-.3 + 2.1 * i for i in range(1, 4)])
    top.sheet(lambda u, v: P(1 - flip(u), v, .1), 1, 24, "tin")
    n = 12
    for i in range(n):
        a, b = P(1, i / n, .045), P(1, (i + 1) / n, .045)
        timber(top, a, b, .024, .15, "timber", ends=False)
    for v in (0, 1):
        for i in range(3):
            timber(top, P(i / 3, v, .045), P((i + 1) / 3, v, .045), .024, .15, "timber", ends=False)

frame = r.part("beams")
for z in (.55, 1.75, 2.95, 4.25, 5.5, 6.75):
    for right in (True, False):
        x = wall_x(z, right)
        timber(frame, (.15, h(.15, z) - .075, z), (x + (.05 if right else -.05), h(x, z) - .075, z), .1, .15, "timber", bevel=.012, ends=False)
for i in range(8):
    a, b = -.05 + i * 7.62 / 8, -.05 + (i + 1) * 7.62 / 8
    timber(frame, (.15, h(.15, a) - .11, a), (.15, h(.15, b) - .11, b), .13, .23, "timber", bevel=.014, ends=False)
for z in (2.95, 5.5):
    # A tie from slope to slope with a post up to the ridge, pegged.
    y = 3.42 - .055 * (z - 2.95)
    out = (h(.15, z) - .1 - y) / .3
    timber(frame, (.15 - out, y, z), (.15 + out, y - .012, z), .075, .14, "timber", bevel=.012, ends=False)
    timber(frame, (.15, y + .06, z), (.15, h(.15, z) - .2, z), .11, .075, "timber", up=(0, 0, 1), bevel=.012, ends=False)
    for x in (.15, .15 - out + .16, .15 + out - .16):
        for s in (-1, 1):
            blob(frame, (x, y, z + s * .037), .014, "turned", 10, rot=(s * 90, 0, 0))
for i in (0, 1, 3, 4):
    n = 4
    for k in range(n):
        a, b = L(i) * k / n, L(i) * (k + 1) / n
        w = W(frame, i)
        (xa, _, za), (xb, _, zb) = w.q(a, 0, 0), w.q(b, 0, 0)
        timber(w, (a, h(xa, za) - .06, .035), (b, h(xb, zb) - .06, .035), .07, .13, "timber", bevel=.01)
for i in (2, 5):
    # The gable ends get a board that follows the roof.
    w = W(frame, i)
    at = [0, *(s for s in [(.15 - plan[i][0]) / (plan[(i + 1) % 6][0] - plan[i][0]) * L(i)]), L(i)]
    for a, b in zip(at, at[1:]):
        (xa, _, za), (xb, _, zb) = w.q(a, 0, 0), w.q(b, 0, 0)
        timber(w, (a, h(xa, za) - .05, .014), (b, h(xb, zb) - .05, .014), .028, .11, "timber")
for i, (x, z) in enumerate(plan):
    a, b = along(plan[i - 1], plan[i], 0)[2], along(plan[i], plan[(i + 1) % 6], 0)[2]
    post = In(frame, (x, 0, z), (0, math.degrees(math.atan2(math.sin(math.radians(a)) + math.sin(math.radians(b)), math.cos(math.radians(a)) + math.cos(math.radians(b)))), 0))
    timber(post, (0, 0, .015), (0, h(x, z) - .02, .015), .13, .11, "timber", up=(0, 0, 1), bevel=.014)


def casement(p, i, hole, widths, panes, opens):
    """Lining, casing, a sill inside with a board under it, and a row of sashes, some of which open."""
    w = W(p, i)
    s0, s1, y0, y1 = hole
    Z = (0, 0, 1)
    for s, k in ((s0, 1), (s1, -1)):
        timber(w, (s + k * .0125, y0, -.09), (s + k * .0125, y1, -.09), .025, .2, "timber", up=Z)
        timber(w, (s - k * .045, y0 + .012, .012), (s - k * .045, y1 + .01, .012), .11, .024, "timber", up=Z, bevel=.006)
        timber(w, (s - k * .045, y1 + .008, .016), (s - k * .045, y1 + .13, .016), .125, .032, "timber", up=Z, bevel=.006)
        blob(w, (s - k * .045, y1 + .069, .031), .028, "turned", 20, rot=(90, 0, 0))
    timber(w, (s0, y1 - .0125, -.09), (s1, y1 - .0125, -.09), .2, .025, "timber")
    timber(w, (s0, y0 + .0, -.12), (s1, y0 + .0, -.12), .16, .03, "timber")
    timber(w, (s0 + .016, y1 + .066, .012), (s1 - .016, y1 + .066, .012), .112, .024, "timber", up=Z, bevel=.006)
    timber(w, (s0 - .14, y1 + .142, .022), (s1 + .14, y1 + .142, .022), .065, .024, "timber", bevel=.008)
    timber(w, (s0 - .14, y0, .038), (s1 + .14, y0, .038), .17, .032, "timber", bevel=.012)
    timber(w, (s0 - .09, y0 - .058, .011), (s1 + .09, y0 - .058, .011), .085, .022, "timber", up=Z, bevel=.006)
    a, b, low, high = s0 + .025, s1 - .025, y0 + .015, y1 - .025
    span, x = (b - a) / sum(widths), a
    for k, (part_, (nx, ny)) in enumerate(zip(widths, panes)):
        x0, x1 = x + .001, x + part_ * span - .001
        x += part_ * span
        for s in (x0 + .026, x1 - .026):
            timber(w, (s, low, -.09), (s, high, -.09), .052, .046, "timber", up=Z, bevel=.007, ends=False)
        for y, t in ((low + .036, .072), (high - .027, .054)):
            timber(w, (x0 + .05, y, -.09), (x1 - .05, y, -.09), t, .042, "timber", up=Z, bevel=.007, ends=False)
        for q in range(1, nx):
            s = x0 + .052 + (x1 - x0 - .104) * q / nx
            timber(w, (s, low + .07, -.09), (s, high - .05, -.09), .022, .032, "timber", up=Z, bevel=.006, ends=False)
        for q in range(1, ny):
            y = low + .072 + (high - low - .126) * q / ny
            timber(w, (x0 + .05, y, -.09), (x1 - .05, y, -.09), .022, .030, "timber", up=Z, bevel=.006, ends=False)
        if opens[k]:
            # Hinged on the side away from the middle; a fastener on the other, and a stay along the bottom.
            hinge, lock = (x0, x1 - .026) if opens[k] < 0 else (x1, x0 + .026)
            for y in (low + .16, high - .16):
                w.cyl(.007, .075, (hinge, y - .0375, -.0665), "brass_dull", None, 10)
            y = low + (high - low) * .42
            w.box((.024, .085, .006), (lock, y, -.065), "brass_dull", bevel=.003)
            w.lathe([(.011, 0), (.011, .012), (.008, .016)], (lock, y + .012, -.062), "brass_dull", 14, rot=(90, 0, 0))
            w.curve([(lock, y + .012, -.050), (lock + opens[k] * .03, y + .008, -.044), (lock + opens[k] * .085, y - .012, -.044)], [.008, .006, .008], "brass_dull", 8, 4)
            blob(w, (lock + opens[k] * .085, y - .012, -.044), .010, "brass_dull", 10, rot=(90, 0, 0))
            a0 = (x0 + x1) / 2
            w.tube([(a0 - .12, y0 + .024, -.052), (a0 + .13, y0 + .024, -.052)], .005, "brass_dull", 8)
            for s in (a0 - .09, a0 + .1):
                w.lathe([(.011, 0), (.011, .003), (.005, .004), (.004, .012)], (s, y0 + .0145, -.052), "brass_dull", 12)
    return w


def lights_of(hole, widths, panes):
    """The outlines of the panes in a casement, from the middle of its hole. Their edges are behind the bars."""
    s0, s1, y0, y1 = hole
    a, b, low, high = s0 + .025, s1 - .025, y0 + .015, y1 - .025
    out, x, mid = [], a, ((s0 + s1) / 2, (y0 + y1) / 2)
    for part_, (nx, ny) in zip(widths, panes):
        x0, x1 = x + .044, x + part_ * (b - a) / sum(widths) - .044
        x += part_ * (b - a) / sum(widths)
        for q in range(nx):
            for k in range(ny):
                u0, u1, v0, v1 = (c + (d - c) * t for c, d, t in ((x0, x1, q / nx), (x0, x1, (q + 1) / nx), (low + .064, high - .048, k / ny), (low + .064, high - .048, (k + 1) / ny)))
                out.append([(u - mid[0], v - mid[1]) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
    return out


joinery = r.part("window_frames", solid=True)
# It is warm in here and wet out there, so the panes fog, and a finger clears them.
for i, hole, widths, panes, opens in ((2, big, (1, 2, 1), ((1, 2), (2, 2), (1, 2)), (-1, 0, 1)), (3, side, (1, 1), ((1, 2), (2, 2)), (0, 1))):
    w = casement(joinery, i, hole, widths, panes, opens)
    s0, s1, y0, y1 = hole
    pane, gone = glazing(("window_glass", "side_glass")[i - 2], In(w, ((s0 + s1) / 2, (y0 + y1) / 2, -.1)).m, lights_of(hole, widths, panes), "wet_glass", ((-.34, .36), (.42, .22))[i - 2], 40 + i,
                         spokes=7, hole=.035, keep=((5,), (0,))[i - 2], count=60)
    slivers(gone, (.3, -(y1 - y0) / 2 + .0165, .13), ((s1 - s0) * .34, .045), 7, "crack_line", random.Random(i), .045)
    r.part("fog", w.q((s0 + s1) / 2, (y0 + y1) / 2, -.092), (0, along(plan[i], plan[i + 1], 0)[2], 0), parent=pane, trace=dict(regrow=70, pixels=1024), loose=True, turned=True).card(s1 - s0 - .05, y1 - y0 - .04, (0, 0, 0), "fogged")

# The way out to the porch: lined, cased on both sides, with a sill to step over, and two glazed doors hooked back.
w = W(joinery, 0)
s0, s1, _, y1 = porch_hole
UP = (0, 0, 1)
for s, k in ((s0, 1), (s1, -1)):
    timber(w, (s + k * .015, -.02, -.09), (s + k * .015, y1, -.09), .03, .2, "timber", up=UP)
    for z in (.013, -.225):
        timber(w, (s - k * .05, -.0 if z > 0 else -.06, z), (s - k * .05, y1 + .01, z), .12, .026 if z > 0 else .05, "timber", up=UP, bevel=.007)
timber(w, (s0, y1 - .015, -.09), (s1, y1 - .015, -.09), .2, .03, "timber")
timber(w, (s0 - .14, y1 + .085, .015), (s1 + .14, y1 + .085, .015), .155, .03, "timber", up=UP, bevel=.007)
timber(w, (s0 - .17, y1 + .175, .024), (s1 + .17, y1 + .175, .024), .07, .026, "timber", bevel=.008)
timber(w, (s0 - .14, y1 + .085, -.225), (s1 + .14, y1 + .085, -.225), .155, .052, "timber", up=UP, bevel=.007)
timber(w, (s0 - .17, y1 + .18, -.235), (s1 + .17, y1 + .18, -.235), .12, .026, "timber", up=(0, 1, -.25), bevel=.008)
timber(w, (s0 + .001, .0, -.115), (s1 - .001, .0, -.115), .29, .05, "timber", up=(0, 1, -.06), bevel=.014)

doors = r.part("porch_doors", solid=True, touch=dict(sounds=["creak_0", "creak_1"], volume=.3, cooldown=.6))
for hinge, yaw, k in ((s0 + .002, 166, 1), (s1 - .002, 14, -1)):
    # k: which face looks at the porch when the leaf is folded back.
    d = In(W(doors, 0), (hinge, .035, -.2765), (0, yaw, 0))
    for y in (.2, 1.15, 2.14):
        W(doors, 0).box((.05, .1, .004), (hinge - k * .032, .085 + y, -.2505), "brass_dull", bevel=.001)
    wide, tall = .9, 2.36
    for x in (.055, wide - .055):
        timber(d, (x, 0, 0), (x, tall, 0), .11, .042, "timber", up=UP, bevel=.007)
    for y, t in ((.12, .24), (.93, .13), (tall - .06, .12)):
        timber(d, (.105, y, 0), (wide - .105, y, 0), t, .04, "timber", up=UP, bevel=.007, ends=False)
    timber(d, (.10, .553, 0), (wide - .10, .553, 0), .64, .016, "timber", up=UP, bevel=0, ends=False)
    for s in (-1, 1):
        d.box((wide - .30, .53, .012), (wide / 2, .553, s * .009), "timber", bevel=.011, taper=.94)
    timber(d, (wide / 2, .99, 0), (wide / 2, tall - .115, 0), .024, .032, "timber", up=UP, bevel=.007, ends=False)
    for y in (1.43, 1.86):
        timber(d, (.105, y, 0), (wide - .105, y, 0), .024, .030, "timber", up=UP, bevel=.007, ends=False)
    glazing("door_glass" if k > 0 else "door_glass_2", In(d, (wide / 2, 1.6, 0)).m, [[(x + u * .35, y - 1.6) for x, y, u in ((-.35 + .35 * q, y0_, 0), (.35 * q, y0_, 0), (.35 * q, y1_, 0), (-.35 + .35 * q, y1_, 0))]
            for q in (0, 1) for y0_, y1_ in ((.985, 1.43), (1.43, 1.86), (1.86, 2.255))], "glass_clear", (.17, .03) if k > 0 else (-.16, -.4), 50 + k, spokes=5, hole=.022, keep=(2,) if k > 0 else (3, 5), count=34)
    for y in (.2, 1.15, 2.14):
        d.cyl(.008, .1, (-.008, y, -k * .022), "brass_dull", None, 12)
        for q in (-.004, .1):
            blob(d, (-.008, y + (q if q > 0 else 0), -k * .022), .008, "brass_dull", 10, rot=(0 if q > 0 else 180, 0, 0))
        d.box((.05, .1, .004), (.02, y + .05, -k * .0215), "brass_dull", bevel=.001)
    for s in (-1, 1):
        d.box((.045, .19, .006), (wide - .055, .99, s * .023), "brass_dull", bevel=.003)
        d.lathe([(.02, 0), (.02, .004), (.011, .008), (.010, .035)], (wide - .055, 1.03, s * .025), "brass_dull", 16, rot=(s * 90, 0, 0))
        d.curve([(wide - .055, 1.03, s * .055), (wide - .09, 1.032, s * .062), (wide - .165, 1.022, s * .060)], [.010, .0085, .0095], "brass_dull", 7, 2)
        d.lathe([(.007, 0), (.007, .002), (0, .0022)], (wide - .055, .935, s * .0255), "ink", 10, rot=(s * 90, 0, 0))

# Outside, weatherboards; under the sill of the house, stones.
clad = r.part("weatherboards")
for i, last in ((0, 2.97), (1, 3.3)):
    w, n, k = W(clad, i), L(i), 0
    y = -.12
    while y < last:
        gaps = [(-.05, n + .05)] if i or y > y1 + .16 else [(-.05, s0 - .105), (s1 + .105, n + .05)]
        for a, b in gaps:
            cut = [a, *([a + (b - a) * wood.uniform(.3, .7)] if b - a > 2.4 else []), b]
            for c, d in zip(cut, cut[1:]):
                timber(w, (c + .001, y + .075, -.198), (d - .001, y + .075, -.198), .166, .018, "wall_boards", up=(0, -.10, -1), bevel=.003, ends=False)
        y += .146
for i, (x, z) in enumerate(plan[:3]):
    a = math.degrees(math.atan2(x + .1, z - 3.9))
    d = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
    timber(clad, (x + d.x * .17, -.2, z + d.z * .17), (x + d.x * .17, h(x, z) + .02, z + d.z * .17), .34, .3, "timber", up=(d.x, 0, d.z), bevel=.012)
for i in (0, 1, 5):
    W(clad, i).box((L(i) + .1, .8, .2), (L(i) / 2, -.6, -.09), "cobble", bevel=.02)

# -- the seat in the window. It is the room; everything else is where you keep your cup. -----------------------

seat = r.part("window_seat", solid=True, lm=0, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
w = W(seat, 2)
back = w.m.inverted()
k0, k1 = (lambda q: q.x / q.z)(back @ Vector((3.5, 0, 4.4))), (lambda q: (q.x - L(2)) / q.z)(back @ Vector((-3.8, 0, 4.4)))
lo, hi_ = lambda z: k0 * z + .005, lambda z: L(2) + k1 * z - .005  # it is built in, from wall to wall
grain = lambda co: (lambda q: (q.x, q.z))(back @ co)
TOP, PAD = .372, .118  # the boards, and the cushions on them: chair height together
CT = TOP + PAD
w.prism([(lo(0), 0), (hi_(0), 0), (hi_(.985), .985), (lo(.985), .985)], .034, (0, TOP - .034, 0), "timber", bevel=.010, uv_all=grain)
timber(w, (lo(.9), .035, .885), (hi_(.9), .035, .885), .072, .03, "timber", up=UP, ends=False)  # the kick, set back
FR = .945
for y, t in ((.092, .044), (.314, .048)):
    timber(w, (lo(FR), y, FR - .012), (hi_(FR), y, FR - .012), t, .028, "timber", up=UP, bevel=.003, ends=False)
timber(w, (lo(.965), TOP - .044, .958), (hi_(.965), TOP - .044, .958), .022, .018, "timber", up=UP, bevel=.007, ends=False)  # a bead under the nosing
# Three drawers, the far one not quite shut, and two places to put things.
BAYS = [lo(FR) + .05 + (hi_(FR) - lo(FR) - .1) * q for q in (0, .235, .395, .625, .775, 1)]
for i, s in enumerate(BAYS):
    timber(w, (s, .112, FR - .012), (s, .292, FR - .012), .058, .026, "timber", up=UP, bevel=.003, ends=False)
for i, (s, e) in enumerate(zip(BAYS, BAYS[1:])):
    s, e, mid = s + .029, e - .029, (s + e) / 2
    if i % 2 == 0:
        out = .075 if i == 4 else .003
        d = In(w, (mid, .202, FR - .010 + out))
        half = (e - s) / 2 - .004
        timber(d, (-half, 0, 0), (half, 0, 0), .170, .020, "timber", up=UP, bevel=.007)
        if out > .01:  # what holds it, as far as that shows
            for q in (-1, 1):
                timber(d, (q * (half - .012), -.008, -.010), (q * (half - .012), -.008, -.13), .125, .012, "wall_boards", up=(1, 0, 0), bevel=0, ends=False)
            plump(d, (.02, .012, -.075), (half * 1.86, .150, .125), "quilt", e=(.5, .3), seg=(20, 6), colour="#b9a98a")
            plump(d, (-half * .35, .078, -.055), (half * .9, .045, .085), "quilt", e=(.6, .4), seg=(16, 6), colour="#8a3f3a")
        for q in (-.42, .42):  # a cup to put your fingers under
            c = q * half
            d.lathe([(.016, 0), (.030, .004), (.034, .012), (.030, .020), (0, .025)], (c, .020, .009), "brass_dull", 12, rot=(90, 0, 0), scale=(1.25, 1, .62))
            d.box((.092, .007, .004), (c, .040, .0115), "brass_dull", bevel=0)
    else:
        for y in (.108, .299):
            w.box((e - s + .03, .008, .37), (mid, y, FR - .205), "wall_boards", bevel=0)
        w.box((e - s + .03, .20, .010), (mid, .202, FR - .385), "wall_boards", bevel=0)
        for q in (s - .007, e + .007):
            w.box((.012, .19, .37), (q, .202, FR - .205), "wall_boards", bevel=0)
# The cushions have been sat on: buttoned down, fuller between the buttons, and lower where somebody always is.
def mattress(c, half, deep, sat):
    nub = [(x * half * .5, z * deep * .5) for x in (-1.35, -.45, .45, 1.35) for z in (-.62, .62)]
    flat_ = lambda a, q: max(0, 1 - abs(a) ** q) ** (1 / q)

    def top_(u, v):
        a, b = (math.sin((k - .5) * math.pi) * .45 + (k - .5) * 1.1 for k in (u, v))
        x, z = a * half, b * deep
        y = PAD * (flat_(a, 14) * flat_(b, 7)) ** .9
        y += .010 * (1 - a * a) * (1 - b * b) - .022 * math.exp(-((x - sat) / .26) ** 2 - ((z + .02) / .2) ** 2)
        for i, j in nub:
            y -= .030 * math.exp(-((x - i) ** 2 + (z - j) ** 2) / .0022)
        side_ = 1 + .010 * math.sin(math.pi * min(1, y / PAD)) * (abs(a) > .98 or abs(b) > .97)
        return c + x * side_, TOP + .001 + y, .505 + z * side_
    w.sheet(top_, 34, 15, "quilt", colour="#48647a")
    for i, j in nub:
        blob(w, (c + i, TOP + PAD - .024, .505 + j), .017, "quilt", 14, colour="#2c3d4b")

    def edge_at(y1, q):
        """Where the skin is y1 high, q round from the middle: there the piping is sewn in."""
        dx, dz = math.cos(q), math.sin(q)
        k, near_, far_ = 1 / max(abs(dx), abs(dz)), .5, 1
        for _ in range(16):
            s_ = (near_ + far_) / 2
            if PAD * (flat_(dx * k * s_, 14) * flat_(dz * k * s_, 7)) ** .9 > y1:
                near_ = s_
            else:
                far_ = s_
        return c + dx * k * near_ * half * 1.004, TOP + y1, .505 + dz * k * near_ * deep * 1.006
    turns = [math.atan2(*q) for k in range(4) for t_ in (-1, -.93, -.8, -.5, 0, .5, .8, .93) for q in (((1, t_), (-t_, 1), (-1, -t_), (t_, -1))[k],)]
    for y in (.012, PAD - .016):
        w.tube([edge_at(y, q) for q in turns + turns[:1]], .006, "quilt", seg=4, colour="#2c3d4b")


for c, sat in ((1.225, -.25), (2.995, .22)):
    mattress(c, .872, .425, sat)
soft = r.part("window_cushions", lm=.6, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
w2 = W(soft, 2)
for i, (x, c, e, s, t) in enumerate([(-1.52, "#c78a3b", "#8a5a20", .50, 20), (-1.08, "#e7dcc3", "#b59f78", .43, 6), (1.52, "#7d3f42", "#54272b", .52, -18), (1.07, "#3f6d68", "#274844", .45, -5), (.66, "#d9b48a", "#9a7446", .38, 4)]):
    pillow(w2, (2.1 + x, 0, 0), (-16 - i % 2 * 3, t, 5 * (-1) ** i), s, s, .17, "quilt", c, e, floor=CT - .006, back=(.72, .123))


def drape(s, q, out=0):
    """The quilt: s across it, q metres down it from the window side. Over the cushion, round its edge, and hang."""
    x = 1.38 + s + .05 * math.sin(q * 5 + .6)
    fold = .02 * math.sin(s * 13 + 1.2 * q) + .012 * math.sin(s * 27 + 2)
    if q < .66:
        return x, CT + .013 + out + .004 * math.sin(s * 11 + q * 9), .27 + q
    a = min(1, (q - .66) / .14)
    y, z = CT + .013 - .07 * (1 - math.cos(a * math.pi / 2)), .93 + .075 * math.sin(a * math.pi / 2)
    down = max(0, q - .80)
    return x, y - down + out * (1 - a), z + out * a + (fold + .018) * min(1, down * 5) + .012 * a


slab(w2, lambda u, v: drape(1.27 * u, 1.13 * v, -.002), 10, 14, "quilt", .008, colour="#e9d9b7")
PATCH = ("#b5533f", "#2f5a5c", "#d79b45", "#7c8f6a", "#5b3f55", "#c9b48c", "#8a3a34")
for i in range(8):
    for j in range(7):
        a, b = .035 + i * .15, .04 + j * .15
        c = PATCH[(i * 3 + j * 5 + (i * j) % 3) % 7]
        half_ = (i + j) % 2 == 1 and j != 4  # every other one is two three-cornered pieces, sewn along the long side
        across_, down_ = 4, 8 if j == 4 else 4
        puff = lambda u, v: .007 + .016 * max(0, math.sin(math.pi * u) * math.sin(math.pi * v)) ** .6 * (1 - .75 * half_ * math.exp(-((u + v - 1) / .13) ** 2))
        at_ = [drape(a + .15 * u / across_, b + .15 * v / down_, puff(u / across_, v / down_)) for u in range(across_ + 1) for v in range(down_ + 1)]
        no_ = lambda u, v: u * (down_ + 1) + v
        near_, far_ = [], []
        for u in range(across_):
            for v in range(down_):
                q = no_(u, v), no_(u, v + 1), no_(u + 1, v + 1), no_(u + 1, v)
                for three in ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                    f_u, f_v = (sum(o // (down_ + 1) for o in three) / 3 / across_, sum(o % (down_ + 1) for o in three) / 3 / down_)
                    (far_ if half_ and f_u + f_v > 1 else near_).append(three)
        for faces_, tint in ((near_, c if (i + j) % 2 else mix(c, "#efe2c4", .62)), (far_, mix(PATCH[(i * 5 + j * 2 + 1) % 7], "#efe2c4", .30 if i % 2 else .80))):
            if faces_:
                w2.mesh(at_, faces_, "quilt", closed=False, colour=tint, soft_to=70)
for x, t in ((-1.05, 40), (.95, -44)):
    r.spot("seat", w.q(2.1 + x, CT + .01, .4), (0, along(plan[2], plan[3], 0)[2] + t, 0), name="window_seat", lie=x < 0, text="Curl up")
odds = r.part("ledge_things", lm=0)
o = W(odds, 2)
y = TOP
for k, (t, a, b, c, q) in enumerate(((.032, .235, .165, "#2f5d73", 8), (.024, .21, .15, "#c9a24b", -14), (.04, .19, .135, "#8e3b36", 21))):
    m = In(o, (4.28, y, .52), (0, q, 0))
    # Lying flat: its spine still looks into the room.
    book(m, (a / 2, t / 2, 0), (0, 0, 90), t, a, b, c)
    y += t
g = In(o, (4.28, y, .52))
for s in (-1, 1):
    ring(g, (s * .034, .010, .03), (.026, 0, 0), (0, .006, .021), .0018, "brass_dull", 20, 5)
    g.curve([(s * .06, .010, .03), (s * .064, .008, -.02), (s * .058, .004, -.075)], .0017, "brass_dull", 5, 4)
g.curve([(-.009, .012, .032), (0, .017, .034), (.009, .012, .032)], .0018, "brass_dull", 5, 4)

# Shelves at either end, let into the corners, and one long one over the top of it all. That makes a room of the window.
nook = r.part("window_shelves", solid=True)
w = W(nook, 2)
HIGH = 2.885
w.prism([(lo(0), 0), (hi_(0), 0), (hi_(DEEP + .03), DEEP + .03), (lo(DEEP + .03), DEEP + .03)], .034, (0, HIGH, 0), "timber", bevel=.010, uv_all=grain)
IN = .305
SHELVES = (.80, 1.17, 1.55, 1.98, 2.42)
for k, wall_s, in_ in ((1, lo, IN), (-1, hi_, L(2) - IN)):
    timber(w, (in_ - k * .014, TOP, DEEP / 2), (in_ - k * .014, HIGH, DEEP / 2), DEEP, .028, "timber", up=(1, 0, 0), bevel=.003, ends=False)
    timber(w, (in_ - k * .024, TOP, DEEP + .008), (in_ - k * .024, HIGH, DEEP + .008), .052, .022, "timber", up=UP, bevel=.006, ends=False)
    timber(w, (wall_s(DEEP) + k * .024, TOP, DEEP + .008), (wall_s(DEEP) + k * .024, HIGH, DEEP + .008), .060, .022, "timber", up=UP, bevel=.006, ends=False)
    for i, y in enumerate(SHELVES):
        w.prism([(wall_s(.0) + k * .004, .012), (in_ - k * .026, .012), (in_ - k * .026, DEEP - .004), (wall_s(DEEP) + k * .010, DEEP - .004)], .022, (0, y - .022, 0), "timber", bevel=.003, uv_all=grain)
arch_ = [(IN - .026 + (L(2) - 2 * IN + .052) * i / 16, HIGH - .035 - .075 * abs(2 * i / 16 - 1) ** 2.6) for i in range(17)]
w.plate(arch_ + [(L(2) - IN + .026, HIGH), (IN - .026, HIGH)], .020, (0, 0, DEEP + .001), "timber", uv_all=lambda co: (lambda q: (q.x, q.y))(back @ co))
timber(w, (lo(DEEP + .02), HIGH - .014, DEEP + .028), (hi_(DEEP + .02), HIGH - .014, DEEP + .028), .026, .020, "timber", up=UP, bevel=.007, ends=False)


def woven(p, at, rx, rz, tall, rows, mat="rope", stakes=11, colour=None):
    """A basket: rows of cane going in and out of its stakes, each the other way from the last, and a rolled rim."""
    p, n = In(p, at), stakes * 2
    grow = lambda k: .84 + .16 * math.sin(min(1, k * 1.25) * math.pi / 2)
    tone = dict(colour=colour) if colour else {}
    for i in range(rows):
        k = (i + .5) / rows
        p.tube([(math.cos(a) * (rx * grow(k) + s), tall * k, math.sin(a) * (rz * grow(k) + s)) for a, s in ((math.tau * j / n, .0045 * (1 if (j // 1 + i) % 2 else -1)) for j in range(n + 1))], tall / rows * .60, mat, seg=3, **tone)
    for y, t in ((tall, .0095), (tall + .010, .008)):
        p.tube([(math.cos(a) * rx * 1.0, y, math.sin(a) * rz * 1.0) for a in (math.tau * j / 18 for j in range(19))], t, mat, seg=4, **tone)
    p.lathe([(0, .006), (.86, .006)][::-1], (0, 0, 0), mat, 20, caps=False, scale=(rx, 1, rz))


def ball_of_wool(p, at, rad, colour, seed=0):
    """Wound one way and then another."""
    p.ball(rad * .93, at, "quilt", seg=10, colour=mix(colour, "#000000", .25))
    for j in range(3):
        way = Matrix.Rotation(seed + j * 1.1, 3, "X") @ Matrix.Rotation(seed * 2 + j * .8, 3, "Z")
        for q in (-.3, .08, .42):
            out, y = math.sqrt(1 - q * q) * rad * .985, q * rad
            p.tube([tuple(Vector(at) + way @ Vector((math.cos(a) * out, y, math.sin(a) * out))) for a in (math.tau * i / 8 for i in range(9))], rad * .15, "quilt", seg=3, colour=colour)


def jam_jar(p, at, k=1, fill=0, inside="glass_clear"):
    """Glass, with a thread for a lid that is long gone."""
    p.lathe([(0, .0045), (.027 * k, .004), (.0325 * k, 0), (.0372 * k, .003), (.0385 * k, .008), (.0385 * k, .076 * k), (.0372 * k, .083 * k), (.0335 * k, .0895 * k), (.0318 * k, .0930 * k), (.0334 * k, .0960 * k),
             (.0320 * k, .1000 * k), (.0333 * k, .1050 * k), (.0318 * k, .1085 * k), (.0296 * k, .1070 * k), (.0292 * k, .0940 * k)], at, "glass_clear", 16, caps=False)
    if fill:  # wax: it climbs the glass that it cooled against, and round the wick it is still wet
        p.lathe([(.0358 * k, .007), (.0365 * k, .012), (.0365 * k, fill * k + .0035), (.0352 * k, fill * k + .0030), (.0325 * k, fill * k + .0002), (.0260 * k, fill * k - .0012), (.0215 * k, fill * k - .0030)], at, inside, 20, caps=False, wobble=.012)
        p.lathe([(.0222 * k, fill * k - .0024), (.0040 * k, fill * k - .0024), (0, fill * k - .0014)], at, "paint_gloss", 20, caps=False, wobble=.012, colour="#e9c98a")


kept = r.part("shelf_things", lm=.5)
b = W(kept, 2)
S0, S1 = lambda z: lo(z) + .035, lambda z: hi_(z) - .035
F_ = DEEP - .03
books(b, S0(F_ - .15) + .05, IN - .05, SHELVES[0], F_, .27, .2)
books(b, S0(F_ - .15) + .16, IN - .04, SHELVES[2], F_, .29, .2)
books(b, L(2) - IN + .035, S1(F_ - .15) - .07, SHELVES[1], F_, .28, .2)
books(b, L(2) - IN + .035, S1(F_ - .15) - .19, SHELVES[3], F_, .30, .2)
for y0, s_, stack in ((SHELVES[1], .02, ((.036, .24, .18, "#6b4a6e", 6), (.028, .22, .165, "#c9a24b", -9), (.040, .20, .15, "#2f5d73", 14))), (SHELVES[0], L(2) + .02, ((.044, .25, .19, "#8e3b36", -5), (.030, .23, .17, "#7f8f6a", 7)))):
    y = y0
    for t, a, d_, c, q in stack:
        book(In(b, (s_, y, F_ - .12), (0, q, 0)), (a / 2, t / 2, 0), (0, 0, 90), t, a, d_, c)
        y += t
# Pots that somebody made, a shell, a jar of feathers, and a fern that likes it up here.
crockery.crock(b, "07", (.10, SHELVES[3], .20))
crockery.crock(b, "45", (-.03, SHELVES[3], .27), (0, 200, 0))
crockery.crock(b, "15", (L(2) + .012, SHELVES[2], .262))
jam_jar(b, (L(2) - .13, SHELVES[2], .24), 1.15)
for i in range(4):
    q = i * 1.7
    b.tube([(L(2) - .13 + math.cos(q) * .012, SHELVES[2] + .02, .24 + math.sin(q) * .012), (L(2) - .13 + math.cos(q) * .05, SHELVES[2] + .26 + .02 * i, .24 + math.sin(q) * .035)], .0011, "paper", seg=4)
    flora.leaf(kept, b.q(L(2) - .13 + math.cos(q) * .026, SHELVES[2] + .13 + .008 * i, .24 + math.sin(q) * .018), (-80 + 9 * math.cos(q), 60 * i, 0), .15, .026, "leaf_dark", ("#cfc6b4", "#8d8172", "#b9a78d", "#7d8791")[i], bend=.1, fold=.2, nu=2, nv=5, cell=None)
for at_, rad, tall, n_, size, seed_ in (((L(2) + .02, SHELVES[4], .23), .070, .115, 9, .30, 0), ((.06, SHELVES[4], .22), .064, .105, 0, 0, 0), ((4.42, TOP, .60), .085, .13, 11, .34, 1)):
    pot = b.q(*at_)
    flora.pot(kept, pot, rad, tall, "copper" if seed_ else "clay", seg=15)
    if n_:
        flora.fern(kept, (pot[0], pot[1] + tall * .85, pot[2]), size, leafy, fronds=n_, colour="#2c5a3a", tip="#88b061")
# From the other, something that has been let go wherever it wanted.
for line in ([(.06, SHELVES[4] + .10, .22), (.12, SHELVES[4] + .14, .34), (.17, SHELVES[4] - .05, .415), (.15, 2.05, .425), (.21, 1.72, .418)],
             [(.05, SHELVES[4] + .10, .22), (-.03, SHELVES[4] + .13, .35), (-.08, SHELVES[4] - .12, .42), (-.05, 2.12, .425)]):
    flora.vine(kept, [b.q(*q) for q in line], leafy, "leaf_dark", spacing=.052, size=.075, colour="#35633d", tip="#8fb163", r=.003, sway=.1)
# Up on top: a suitcase, a hamper, blankets, and what else there was no room for.
y = HIGH + .034
sc_ = In(b, (.98, y, .19), (0, 4, 0))
sc_.box((.56, .17, .34), (0, .085, 0), "hide", bevel=.016, segments=2)
for s in (-.17, .17):
    sc_.box((.032, .176, .347), (s, .086, 0), "gum", bevel=.004)
    sc_.box((.040, .030, .006), (s, .118, .176), "brass_dull", bevel=.002)
sc_.curve([(-.06, .10, .171), (-.05, .105, .200), (0, .108, .206), (.05, .105, .200), (.06, .10, .171)], .007, "gum", seg=6, steps=3)
for i, (c, t) in enumerate((("#8a3f3a", .070), ("#d8cbb0", .062), ("#48647a", .066))):
    plump(b, (1.86 + .012 * i, y + sum((.066, .060, .062)[:i]) + t / 2, .20), (.50 - .02 * i, t, .30), "quilt", e=(.42, .2), seg=(24, 6), colour=c)
woven(b, (2.92, y, .20), .24, .15, .20, 5, stakes=9)


# What is in the two places under the seat: a basket of wool, and boxes with games in.
s, e = BAYS[1] + .03, BAYS[2] - .03
woven(b, ((s + e) / 2, .112, FR - .19), .165, .135, .105, 5)
for i, (x, z, rad, c) in enumerate(((-.07, .02, .050, "#c78a3b"), (.035, .05, .046, "#3f6d68"), (.06, -.04, .050, "#d8cbb0"), (-.03, -.055, .044, "#8a3f3a"))):
    ball_of_wool(b, ((s + e) / 2 + x, .215, FR - .19 + z), rad, c, i)
s, e = BAYS[3] + .03, BAYS[4] - .03
y = .112
for t, a, d_, c, q in ((.052, .33, .24, "#2f5d73", 3), (.040, .29, .22, "#8e3b36", -4), (.034, .27, .19, "#d0a850", 6)):
    m = In(b, ((s + e) / 2 + .02, y, FR - .16), (0, q, 0))
    m.box((a - .006, t * .5, d_ - .006), (0, t * .25, 0), "book", bevel=0, colour=mix(c, "#efe3c6", .6))
    m.box((a, t * .62, d_), (0, t * .69, 0), "book", bevel=.002, colour=c)
    y += t

# Curtains, held back, so that the rain can be watched.
hung = r.part("window_curtains", lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.35, cooldown=.8), smooth_angle=70)
w = W(hung, 2)
ROD, TIE = 2.775, 1.42
w.tube([(IN + .002, ROD, .20), (L(2) - IN - .002, ROD, .20)], .0105, "brass_dull", seg=10)
for k, out_ in ((1, IN + .022), (-1, L(2) - IN - .022)):
    def fall(u, v, k=k, out_=out_):
        """v runs from the bottom up."""
        y = CT + .006 + (ROD - .030 - CT) * v
        t = (ROD - .030 - y) / (ROD - .030 - TIE) if y > TIE else (TIE - y) / (TIE - CT)
        wide = .105 + (.46 - .105) * (1 - t) ** 1.9 if y > TIE else .105 + .175 * t ** .7
        pinch = 1 - .55 * math.exp(-((y - TIE) / .16) ** 2)
        fold = math.sin(u * math.tau * 6.5 + .5 * math.sin(y * 2.1)) * .027 * pinch + .007 * math.sin(u * 41 + y * 3) * pinch
        sag = .05 * math.sin(math.pi * min(1, t)) * u if y > TIE else 0
        return out_ + k * wide * u, y - sag, .196 + fold + .012 * math.sin(u * 5 + y)
    w.sheet((lambda u, v: fall(u, v)) if k < 0 else (lambda u, v: fall(1 - u, v)), 46, 14, "linen_drape")
    w.tube([fall(i / 46, 0) for i in range(47)], .0045, "linen_drape", seg=3)
    ring(w, (out_ + k * .053, TIE, .198), (.064, 0, 0), (0, .016, .046), .009, "velvet_blue", 24, 6)
    w.curve([(out_ - k * .012, TIE + .02, .215), (out_ + k * .004, TIE + .022, .228), (out_ + k * .018, TIE + .006, .236)], .005, "brass_dull", 6, 3)
    for i in range(7):
        x = fall((i + .5) / 7, 1)[0]
        w.lathe([(.0145, -.0035), (.0185, 0), (.0145, .0035)], (x, ROD - .004, .20), "brass_dull", 10, rot=(0, 0, 90), caps=False)

# A lamp on an arm, for whoever reads there.
SL = W(nook, 2).q(IN + .001, 1.50, .27)
yaw2 = along(plan[2], plan[3], 0)[2]
sl = r.part("seat_lamp", SL, (0, yaw2, 0), lamp=dict(bulb="bulb_warm", light=dict(colour="#ffc27e", power=2.6, reach=3.6, at=list(place((0, 0, 0), (0, yaw2, 0)) @ Vector((.24, -.13, .16))), bulb=.07)))
sl.lathe([(.042, 0), (.042, .006), (.034, .011), (.014, .014), (.012, .034), (0, .036)], (0, 0, 0), "brass_dull", 20, rot=(0, 0, -90))
sl.ball(.013, (.042, 0, 0), "brass_dull", seg=10)
sl.curve([(.042, 0, 0), (.075, .012, .04), (.115, .030, .10), (.17, .046, .135), (.225, .040, .155), (.24, .004, .16)], [.0062, .0056, .0056, .0056, .0056, .0062], "brass_dull", seg=8, steps=3)
sl.lathe([(.090, -.128), (.0925, -.126), (.088, -.112), (.064, -.066), (.040, -.034), (.024, -.020), (.020, .002), (.012, .008), (0, .009)], (.24, 0, .16), "verdigris_gloss", 24, caps=False)
sl.lathe([(0, -.116), (.016, -.111), (.024, -.096), (.022, -.078), (.013, -.056), (.011, -.036)], (.24, 0, .16), "bulb_warm", 14, caps=False)
r.light(tuple(place(SL, (0, yaw2, 0)) @ Vector((.24, -.15, .16))), "#ffc27e", 2.6, 4, bulb=.08)
w = W(seat, 2)

# -- the stove, and the kettle that is always just off the boil ------------------------------------------------

sx, sz = -2.75, 2.35
st = r.part("stove", (sx, 0, sz), (0, 82, 0), solid=True, touch=dict(sounds=["metal_0", "metal_1"], volume=.35))
st.box((1.28, .04, 1.12), (0, .012, -.02), "ink", bevel=.008)
for i in range(4):
    for j in range(3):
        a, b = .312, .365
        st.box((a - .012, .05 + wood.uniform(0, .006), b - .012), (-.468 + i * a + (j % 2) * .0 , .03, -.385 + j * b), "slate", (0, wood.uniform(-1.2, 1.2), 0), bevel=.010)
BODY = [(0, .195), (.17, .197), (.262, .212), (.296, .232), (.296, .252), (.280, .266), (.280, .690), (.296, .704), (.296, .722), (.318, .736), (.332, .748), (.332, .796), (.322, .806)]
BODY = [(0, .195), (.17, .197), (.262, .212), (.292, .230), (.296, .234), (.296, .250), (.292, .254), (.280, .262), (.280, .692), (.292, .702), (.296, .706), (.296, .720), (.318, .736), (.329, .746), (.332, .750), (.332, .794), (.329, .800), (.322, .806)]
st.lathe(BODY, (0, 0, 0), "stove", 36, caps=False, _rims={3, 6, 9, 13, 15, 16})  # cast in rings, each with its edges broken
st.lathe([(.322, .806), (.300, .806), (.297, .802), (.294, .806), (.132, .806)], (0, 0, 0), "stove", 36, caps=False, _rims=())
st.lathe([(.324, .800), (.327, .804), (.327, .824), (.323, .831), (.314, .836), (.166, .836), (.163, .8335), (.158, .8335), (.155, .836), (0, .836)], (0, 0, 0), "stove", 36, caps=False, _rims={0, 2, 3})
st.lathe([(.098, .8362), (.095, .8395), (0, .8395)], (.07, 0, .07), "iron", 32, caps=False)
st.box((.020, .006, .045), (.07, .8405, .127), "ink", bevel=.002)  # where the lifter goes in
for a in (40, 140, 220, 320):
    q = math.radians(a)
    x, z = math.sin(q), math.cos(q)
    # Cast in one with its foot: a knee that stands out from the body, an ankle drawn in under it, and a round toe on a pad.
    st.curve([(x * k_, y, z * k_) for k_, y in ((.232, .248), (.296, .222), (.324, .178), (.313, .124), (.318, .090), (.336, .060))], [.030, .038, .031, .0185, .0158, .0250], "stove", seg=10, steps=2)
    st.lathe([(.037, 0), (.039, .004), (.036, .0095), (.030, .012), (.030, .017), (.022, .022)], (x * .340, .054, z * .340), "stove", 14, caps=False)


def shell_piece(a0, a1, y0, y1, rad, thick, mat, n=12, m=1):
    """A plate bent round the stove, from angle to angle; 0 is the front."""
    slab(st, lambda u, v: (math.sin(math.radians(a1 + (a0 - a1) * u)) * rad, y0 + (y1 - y0) * v, math.cos(math.radians(a1 + (a0 - a1) * u)) * rad), n, m, mat, thick)


# The door: a frame round two panes of mica, hinged on the left, with a sprung handle on the right.
shell_piece(-36, 36, .375, .665, .2835, .006, "stove", 18)
for a0, a1, y0, y1 in ((-33, 33, .605, .652), (-33, 33, .388, .435), (-33, -23, .435, .605), (23, 33, .435, .605), (-1.6, 1.6, .435, .605)):
    shell_piece(a0, a1, y0, y1, .306, .022, "stove", max(1, round((a1 - a0) / 4)))
st.sheet(lambda u, v: (math.sin(math.radians(24 - 48 * u)) * .297, .432 + .176 * v, math.cos(math.radians(24 - 48 * u)) * .297), 12, 1, "ember_glass", uv_scale=(-.94, 1), uv_at=(.98, 0))
for y in (.425, .575):
    q = math.radians(-35.5)
    st.cyl(.010, .045, (math.sin(q) * .305, y, math.cos(q) * .305), "iron", seg=12, bevel=.002)
q = math.radians(28)
st.tube([(math.sin(q) * .300, .52, math.cos(q) * .300), (math.sin(q) * .345, .52, math.cos(q) * .345)], .008, "iron", seg=10)
st.tube([(math.sin(q) * .345, .535, math.cos(q) * .345), (math.sin(q) * .345, .425, math.cos(q) * .345)], .006, "iron", seg=8)
coil = [(math.sin(q) * .345 + .012 * math.cos(t), .515 - .085 * t / (2 * math.pi * 7), math.cos(q) * .345 + .012 * math.sin(t)) for t in (i * math.pi / 2.5 for i in range(36))]
st.tube(coil, .0028, "brass_dull", seg=3)
# The ash door under it, with a spinner to let the air in, and a lip for what falls out.
shell_piece(-22, 22, .285, .358, .298, .014, "stove", 10)
st.lathe([(.026, 0), (.026, .004), (.022, .007), (.006, .008), (.006, .016), (.0, .018)], (0, .322, .299), "iron", 24, (90, 0, 0))
for k in range(4):
    a = k * math.pi / 2 + .5
    st.lathe([(.0045, 0), (.0045, .0012), (0, .0014)], (math.sin(a) * .0145, .322 + math.cos(a) * .0145, .3065), "ink", 8, (90, 0, 0))
lip = [(math.sin(math.radians(a)) * .275, math.cos(math.radians(a)) * .275) for a in range(28, -29, -8)] + [(math.sin(math.radians(a)) * .40, math.cos(math.radians(a)) * .385) for a in range(-24, 25, 6)]
st.prism(lip, .014, (0, .262, 0), "stove", bevel=.004)
# The flue: a collar, three lengths of pipe that slip into each other, a damper, and a plate where it goes through the roof.
fx, fz = 0, -.185
top_ = (lambda q: h(q.x, q.z))(place((sx, 0, sz), (0, 82, 0)) @ Vector((fx, 0, fz)))
st.lathe([(.108, .834), (.108, .848), (.094, .856), (.088, .905), (.083, .910)], (fx, 0, fz), "stove", 20, caps=False)
st.lathe([(.075, .84), (.075, top_ + .12)], (fx, 0, fz), "stove", 20, caps=False)
for y in (1.46, 2.12, 2.78):
    st.lathe([(.075, y - .035), (.0785, y - .032), (.0785, y + .012), (.0805, y + .016), (.0785, y + .020), (.0755, y + .024)], (fx, 0, fz), "stove", 20, caps=False)
    st.lathe([(.004, 0), (.003, .002), (0, .0025)], (fx, y - .015, fz + .0785), "iron", 8, (90, 0, 0))
st.tube([(fx, 1.28, fz + .07), (fx, 1.28, fz + .115)], .005, "iron", seg=8)
ring(st, (fx, 1.28, fz + .131), (0, 0, .019), (0, .019, 0), .0045, "brass_dull", 18, 6)
slope = place((sx, 0, sz), (0, 82, 0)).inverted().to_3x3() @ Vector((.30 * -1, 1, .055))
tilt = euler(Matrix((Vector((slope.y, -slope.x, 0)).normalized(), slope.normalized(), Vector((slope.y, -slope.x, 0)).normalized().cross(slope.normalized()))).transposed().to_4x4())
st.lathe([(.19, 0), (.19, -.007), (.115, -.012), (.082, -.045)][::-1], (fx, top_ - .001, fz), "zinc", 36, tilt, caps=False)
m2 = place((sx, 0, sz), (0, 82, 0))
hot = tuple(m2 @ Vector((0, .55, .42)))
r.spot("glow", hot, colour="#ff8a3c", power=2.6, reach=5.5, bulb=.12)
r.light(tuple(m2 @ Vector((0, .6, .62))), "#ff8a3c", 3.4, 7, bulb=.2)
r.spot("sender", tuple(m2 @ Vector((0, .84, 0))), tags=["Hot"], radius=.3)
r.spot("sound", hot, clip="loop_fire", volume=.35, reach=6, near=1)
# A sheet of tin on spools behind it, so that the wall stays a wall.
sh = r.part("heat_shield")
w = W(sh, 4)
sc = (w.m.inverted() @ Vector((sx, 0, sz))).x
slab(w, lambda u, v: (sc + .56 - 1.12 * u, .16 + 1.42 * v, .052 + .009 * math.cos(u * 11 * 2 * math.pi)), 66, 1, "zinc", .003)
for s in (-.48, .48):
    for y in (.32, 1.42):
        w.lathe([(.016, 0), (.016, .008), (.010, .012), (.010, .030), (.016, .034), (.016, .044)], (sc + s, y, 0), "ivory", 16, rot=(90, 0, 0))
        blob(w, (sc + s, y, .0625), .010, "iron", 10, rot=(90, 0, 0))
for y in (.172, 1.568):              # 3 mm past the edges of the sheet
    timber(w, (sc - .57, y, .056), (sc + .57, y, .056), .03, .026, "iron", up=UP, bevel=.004)

k = r.part("kettle", tuple(m2 @ Vector((.07, .84, .07))), (0, 30, 0), grab=dict(name="Kettle", mass=1, pour=dict(lip=[.17, .16, 0]), sounds=["metal_1"], home_after=40), touch=dict(sounds=["metal_0", "metal_1"], volume=.3), turned=True)
k.lathe([(0, .002), (.092, 0), (.100, .003), (.107, .010), (.1115, .020), (.1135, .035), (.1125, .055), (.1085, .075), (.1015, .095), (.091, .113), (.077, .128), (.064, .138), (.056, .143), (.056, .147)], (0, 0, 0), "copper", 24, caps=False)
k.lathe([(0, .1452), (.059, .1452), (.0612, .147), (.061, .149), (.056, .152), (.040, .160), (.018, .166), (.010, .167), (.008, .173), (.008, .177)], (0, 0, 0), "copper", 20, caps=False)
k.ball(.0155, (0, .188, 0), "ink", (1, .8, 1), 12)
k.curve([(.088, .050, 0), (.118, .070, 0), (.138, .105, 0), (.152, .140, 0), (.170, .160, 0)], [.026, .021, .015, .0115, .0105], "copper", seg=12, steps=3, caps=False)
ring(k, (.170, .160, 0), (.0072, -.0078, 0), (0, 0, .0106), .0018, "copper", 18, 6)
k.lathe([(.0095, 0), (0, .0002)], (.1685, .1586, 0), "ink", 14, (0, 0, -48), caps=False)
for s in (-1, 1):
    k.lathe([(.013, 0), (.013, .003), (.006, .007), (0, .008)], (s * .074, .127, 0), "copper", 14, (0, 0, -s * 40), caps=False)
    k.curve([(s * .074, .128, 0), (s * .093, .160, 0), (s * .086, .215, 0), (s * .052, .246, 0)], .0042, "copper", seg=6, steps=2)
k.curve([(-.058, .243, 0), (-.030, .254, 0), (0, .258, 0), (.030, .254, 0), (.058, .243, 0)], [.0085, .0115, .012, .0115, .0085], "turned", seg=9, steps=2)
steam = place(tuple(m2 @ Vector((.07, .84, .07))), (0, 30, 0)) @ Vector((.185, .19, 0))
r.spot("bits", tuple(steam), of="steam", size=[.05, .05, .05], rate=5)

logs = r.part("logs", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4))
w = W(logs, 4, 0)
c = (w.m.inverted() @ Vector((-3.4, 0, 3.5))).x
g = In(w, (c, 0, .235))
for q in (-1, 1):  # Each end one bar, bent twice.
    bent = lambda s, a: (q * .27, .375 + math.sin(math.radians(a)) * .025, s * (.095 + math.cos(math.radians(a)) * .025))
    g.tube([(q * .27, .30, -.12)] + [bent(-1, a) for a in (0, 30, 60, 90)] + [bent(1, a) for a in (90, 60, 30, 0)] + [(q * .27, .30, .12)], .009, "iron", seg=8)
for s in (-1, 1):
    g.curve([(-.27, .30, s * .12), (-.265, .10, s * .12), (-.20, .035, s * .12), (0, .025, s * .12), (.20, .035, s * .12), (.265, .10, s * .12), (.27, .30, s * .12)], .009, "iron", seg=8, steps=3)
    for x in (-.19, .19):
        g.tube([(x, .037, s * .12), (x * 1.12, 0, s * .15)], .009, "iron", seg=8)
gi = g.m.inverted()
for x, y, rad in ((-.175, .096, .058), (-.055, .096, .061), (.065, .094, .058), (.178, .093, .054), (-.115, .198, .057), (.005, .202, .060), (.122, .196, .056), (-.06, .302, .055), (.062, .300, .057)):
    n, a0, e = 12, wood.uniform(0, 6), wood.uniform(-.02, .02)
    rough = [1 + .10 * noise.noise(Vector((math.cos(a) * 1.4 + a0, math.sin(a) * 1.4, a0))) for a in (2 * math.pi * i / n for i in range(n))]
    at = lambda z, q=1: [(x + math.cos(2 * math.pi * i / n) * rad * rough[i] * q, y + math.sin(2 * math.pi * i / n) * rad * rough[i] * q, z) for i in range(n)]
    loft(g, [at(-.19 + e), at(-.05 + e, 1.02), at(.08 + e, .99), at(.19 + e)], "bark", (False, False))
    for s in (-1, 1):
        z = s * .19 + e
        loft(g, [at(z, 1.0), at(z + s * .0015, .92)], "bark", (False, False), colour="#6d5a49")
        loft(g, [at(z + s * .0015, .92), at(z + s * .0016, .5)], "log_end", (False, True), uv_all=lambda co: (lambda q: (.5 + ((q.x - x) * math.cos(a0) + (q.y - y) * math.sin(a0)) / .19, .5 + ((q.y - y) * math.cos(a0) - (q.x - x) * math.sin(a0)) / .19))(gi @ co))

# -- a chair by it, a small table, the lamp, books, and a radio that only gets the one station ------------------


def armchair(p, cloth, edge):
    """A club chair: a frame on turned feet, a loose cushion, rolled arms, a buttoned back."""
    plump(p, (0, .235, -.01), (.86, .25, .80), cloth, e=(.16, .16), seg=(20, 6))
    hoop(In(p, (0, 0, -.01)), .415, .385, .135, .007, cloth, e=.16, n=24)
    plump(p, (0, .425, .075), (.565, .165, .66), cloth, e=(.26, .2), seg=(28, 8))
    for y in (.372, .478):
        hoop(In(p, (0, 0, .075)), .272, .318, y, .0065, cloth, e=.2, n=24)
    for s in (-1, 1):
        a = In(p, (s * .372, 0, 0))
        plump(a, (0, .40, .0), (.155, .42, .77), cloth, e=(.2, .18), seg=(20, 6))
        # The roll on top, fatter in front, with a pleated end and a button in the middle of it.
        z = [-.36, -.2, 0, .2, .36, .392]
        rr = [.078, .080, .084, .088, .090, .086]
        loft(a, [oval((s * .018, .600 + .004 * i, zz), (q, 0, 0), (0, q, 0), 18) for i, (zz, q) in enumerate(zip(z, rr))], cloth, (True, False))
        loft(a, [[(s * .018 + math.cos(t) * q * (1 + d * math.cos(t * 12)), .620 + math.sin(t) * q * (1 + d * math.cos(t * 12)), zz) for t in (2 * math.pi * i / 24 for i in range(24))] for q, zz, d in ((.086, .392, 0), (.070, .400, .03), (.040, .399, .06), (.014, .392, .05))], cloth, (False, True))
        hoop(In(a, (s * .018, .620, .392), (90, 0, 0)), .087, .087, 0, .006, cloth, e=1, n=26)
        a.lathe([(.015, 0), (.013, .005), (0, .008)], (s * .018, .620, .391), cloth, 14, rot=(90, 0, 0))
        plump(p, (s * .325, .82, -.245), (.13, .46, .27), cloth, rot=(-10, s * -14, s * -3), e=(.45, .4), seg=(16, 8))
    b = In(p, (0, .47, -.285), (-11, 0, 0))
    dents = [(x, y) for j, y in enumerate((.20, .345, .49)) for x in ((-.15, 0, .15) if j % 2 == 0 else (-.225, -.075, .075, .225))]

    def front(u, v):
        x, y = (.5 - u) * .60, .60 * v
        z = .085 * ((1 - abs(2 * u - 1) ** 5) * (1 - abs(2 * v - 1) ** 6)) ** .5 + .02 * math.sin(math.pi * v)
        for a, c in dents:
            z -= .032 * math.exp(-((x - a) ** 2 + (y - c) ** 2) / .0011)
        return x, y + .02 * math.cos(math.pi * (u - .5)) * v, .06 + z
    b.sheet(front, 22, 17, cloth)
    for a, c in dents:
        u, v = .5 - a / .60, c / .60
        x, y, z = front(u, v)
        b.lathe([(.013, -.004), (.013, .002), (.009, .007), (0, .009)], (x, y, z), cloth, 8, rot=(90, 0, 0), caps=False)
    plump(b, (0, .315, 0), (.66, .72, .19), cloth, e=(.22, .3), seg=(24, 8))
    for s in (-1, 1):
        p.lathe([(.012, 0), (.015, .004), (.017, .02), (.013, .03), (.024, .075), (.030, .10), (.024, .112), (.030, .120), (.030, .135)], (s * .34, 0, .315), "turned", 16)
        p.lathe([(.013, 0), (.026, .135)], (s * .33, 0, -.335), "turned", 14, caps=True)


chair_ = r.part("armchair", (-1.95, 0, 4.75), (0, 118, 0), solid=True, lm=0, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
armchair(chair_, "velvet_green", "velvet_green")
pillow(In(chair_, (.10, 0, 0)), (0, 0, 0), (-20, -8, 6), .38, .34, .14, "quilt", "#c9a24b", "#8f6f2c", floor=.50, back=(.72, -.165))
# A knitted throw over one arm.
over = lambda s, q: (lambda a: (.39 + (math.sin(a) * .103 if q < .325 else .103 + .012 * math.sin(s * 31) * min(1, (q - .325) * 6)), (.616 + math.cos(a) * .103) if q < .325 else .616 - (q - .325), s))((q / .325 - .5) * math.pi) if q >= 0 else None
for i in range(9):
    c = ("#e9dcc0", "#a9543f", "#e9dcc0", "#3d6260", "#e9dcc0")[i % 5]
    a, b = i * .068, (i + 1) * .068
    slab(chair_, lambda u, v: (lambda s_, q: (q[0] + (.004 + .010 * min(1, s_ * 1.4)) * math.sin(v * 13 + s_ * 3), q[1] - .012 * math.sin(v * 5 + 1) * max(0, s_ - .3), q[2]))(b + (a - b) * u, over(-.22 + .38 * v + .008 * math.sin(3 * (b + (a - b) * u) * 5), b + (a - b) * u)), 2, 10, "quilt", .009, rim="v" if 0 < i < 8 else "uv", colour=c)
for i in range(20):
    x, y, z = over(-.215 + .37 * i / 19, 9 * .068)
    chair_.tube([(x + .004, y + .004, z), (x + .005 + .003 * math.sin(i * 7), y - .03, z + .002 * math.sin(i * 3)), (x + .004, y - .058, z + .005 * math.sin(i * 5))], [.004, .003, .0035], "quilt", seg=3, colour="#e9dcc0")
r.spot("seat", (-1.95, .5, 4.75), (0, 118, 0), name="armchair", text="Sit by the stove")

tb = r.part("side_table", (-1.42, 0, 5.36), (0, 20, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
tb.lathe([(.0, .468), (.262, .468), (.278, .473), (.296, .481), (.300, .488), (.298, .494), (.288, .497), (.282, .4945), (0, .4945)], (0, 0, 0), "timber", 40, caps=False, uv_all=lambda co: (co.x, co.z))
tb.lathe([(.022, .115), (.034, .125), (.040, .150), (.034, .175), (.020, .195), (.017, .215), (.026, .300), (.030, .345), (.022, .385), (.018, .40), (.030, .412), (.034, .425), (.060, .440), (.095, .468)], (0, 0, 0), "turned", 18)
tb.lathe([(0, .098), (.012, .10), (.018, .108), (.022, .116)], (0, 0, 0), "turned", 20, caps=False)
for i in range(3):
    leg = In(tb, (0, 0, 0), (0, 120 * i + 15, 0))
    path = [(0, .165, .022), (0, .150, .085), (0, .085, .150), (0, .030, .205), (0, .018, .245)]
    leg.curve(path, [.020, .020, .015, .012, .015], "turned", seg=10, steps=3)
    leg.lathe([(.020, 0), (.022, .006), (.018, .018), (.010, .026)], (0, 0, .245), "turned", 16)

lamp = r.part("reading_lamp", (-2.75, 0, 5.55), (0, 40, 0), solid=True, lamp=dict(bulb="lampshade", light=dict(colour="#ffc27e", power=6, reach=6, at=[0, 1.42, 0], bulb=.16)))
lamp.lathe([(0, .0), (.140, 0), (.146, .004), (.146, .014), (.138, .021), (.100, .027), (.045, .034), (.022, .048), (.016, .07), (.022, .085), (.016, .10), (.0105, .115)], (0, 0, 0), "brass_dull", 24, caps=False)
lamp.lathe([(.0105, .11), (.0105, .72), (.016, .728), (.018, .74), (.016, .752), (.0095, .76), (.0095, 1.29), (.017, 1.297), (.017, 1.335), (.013, 1.343)], (0, 0, 0), "brass_dull", 12)
lamp.lathe([(.013, 1.34), (.026, 1.375), (.032, 1.405), (.026, 1.436), (.010, 1.452), (0, 1.454)], (0, 0, 0), "lampshade", 20, caps=False)
# A harp from the socket over the bulb, and a ring with three arms that the shade sits on.
lamp.curve([(-.016, 1.315, 0), (-.045, 1.345, 0), (-.050, 1.42, 0), (-.030, 1.475, 0), (0, 1.492, 0), (.030, 1.475, 0), (.050, 1.42, 0), (.045, 1.345, 0), (.016, 1.315, 0)], .0024, "brass_dull", seg=4, steps=2)
lamp.lathe([(.007, 1.488), (.007, 1.502), (.011, 1.506), (.011, 1.512), (.004, 1.517), (.007, 1.526), (0, 1.534)], (0, 0, 0), "brass_dull", 16)
sho = lambda v: .205 - .085 * v + .008 * math.sin(math.pi * v) * -1
for i in range(3):
    a = i * 2.094 + .4
    lamp.tube([(0, 1.503, 0), (math.cos(a) * sho(.97), 1.503, math.sin(a) * sho(.97))], .0024, "brass_dull", seg=6)
slab(lamp, lambda u, v: (math.cos(2 * math.pi * u) * sho(v), 1.245 + .265 * v, math.sin(2 * math.pi * u) * sho(v)), 32, 3, "lampshade", .003, rim="", wrap=True)
for v in (0, 1):
    hoop(In(lamp, (0, 1.245 + .265 * v, 0)), sho(v), sho(v), 0, .0042, "timber", e=1, n=32)
lamp.tube([(.020, 1.312, .0), (.030, 1.306, .008)], .003, "brass_dull", seg=6)
lamp.tube([(.030, 1.306, .008), (.030, 1.19, .008)], .0012, "brass_dull", seg=5)
lamp.ball(.007, (.030, 1.186, .008), "brass_dull", seg=10)
# Its flex, across the floor to a socket.
sock = W(r.part("socket"), 3)
s = (sock.m.inverted() @ Vector((-2.75, 0, 5.55))).x + .30
sock.box((.082, .124, .008), (s, .285, .004), "ivory", bevel=.004)
for y in (.258, .312):
    sock.lathe([(.017, 0), (.017, .002), (.015, .003), (0, .003)], (s, y, .0075), "ivory", 20, rot=(90, 0, 0))
sock.lathe([(.015, 0), (.016, .012), (.012, .024), (.006, .030)], (s, .258, .010), "ink", 16, rot=(90, 0, 0))
a = sock.m.inverted() @ Vector((-2.75, 0, 5.55))
sock.curve([(s, .258, .036), (s, .240, .062), (s - .01, .12, .055), (s - .03, .010, .075), (s - .12, .0045, .16), (s - .10, .0045, .28), (a.x + .05, .0045, a.z - .17), (a.x + .01, .008, a.z - .142)], .0035, "ink", seg=5, steps=4)
r.light((-2.75, 1.5, 5.55), "#ffc27e", 4.5, 7, bulb=.2)

case = r.part("bookcase", solid=True, touch=dict(sounds=["book_0", "book_1"], volume=.4))
bx, bz, by = along(plan[4], plan[5], 3.55, .18)
b = In(case, (bx, 0, bz), (0, by, 0))
wide, tall, deep = 1.28, 1.74, .30
for s in (-1, 1):
    timber(b, (s * (wide / 2 - .015), .0, 0), (s * (wide / 2 - .015), tall, 0), .03, deep, "timber", up=UP)
    timber(b, (s * (wide / 2 - .024), .10, deep / 2 + .008), (s * (wide / 2 - .024), tall - .05, deep / 2 + .008), .05, .018, "timber", up=UP)
for i in range(5):
    x = (i - 2) * .244
    timber(b, (x, .06, -deep / 2 + .009), (x, tall - .01, -deep / 2 + .009), .2435, .013, "timber", up=UP, bevel=.003)
timber(b, (-wide / 2 + .002, .055, deep / 2 + .008), (wide / 2 - .002, .055, deep / 2 + .008), .11, .028, "timber", up=UP)
timber(b, (-wide / 2, tall - .035, deep / 2 + .008), (wide / 2, tall - .035, deep / 2 + .008), .075, .028, "timber", up=UP)
timber(b, (-wide / 2 - .025, tall + .012, .012), (wide / 2 + .025, tall + .012, .012), deep + .06, .028, "timber", bevel=.010)
shelf = [.10, .455, .785, 1.10, 1.40]
for i, y in enumerate(shelf):
    timber(b, (-wide / 2 + .028, y - .013, .004), (wide / 2 - .028, y - .013, .004), deep - .025, .022, "timber", bevel=.003)
clear = [(b_ - a_) - .045 for a_, b_ in zip(shelf, shelf[1:] + [tall - .06])]
for i, (x0, x1) in enumerate(((-.60, .60), (-.60, .22), (-.10, .60), (-.60, .60), (-.60, .10))):
    books(b, x0, x1, shelf[i] - .002, .118, min(.27, clear[i]), .18)
y = shelf[1] - .002
for t, a, d, c in ((.040, .25, .19, "#2f5d73"), (.028, .24, .175, "#e6dcc3"), (.034, .22, .165, "#8e3b36"), (.022, .20, .15, "#4f6f4a")):
    book(b, (.42 + a / 2 + wood.uniform(-.02, .02), y + t / 2, .118 - d / 2), (0, 0, 90), t, a, d, c)
    y += t
# A jar of pebbles from the pond, and a small bird somebody carved.
b.lathe([(.036, 0), (.042, .004), (.043, .085), (.038, .098), (.032, .104), (.033, .112), (.036, .114)], (-.42, shelf[2] - .003, .02), "glass_clear", 24)
for i in range(11):
    a, q = i * 2.4, .023 * (i % 4) / 3
    b.rock(.0155, (-.42 + math.cos(a) * q, shelf[2] + .011 + .014 * (i // 4), .02 + math.sin(a) * q), "wet_stone", (1, .7, .9), .4, 1, colour=("#cfd4cf", "#8c9a9a", "#b7a58d")[i % 3])
bird = In(b, (-.25, shelf[2] - .003, .03), (0, 35, 0))
plump(bird, (0, .052, 0), (.055, .055, .10), "turned", rot=(-14, 0, 0), e=(.9, 1), seg=(12, 8))
plump(bird, (0, .088, .042), (.040, .040, .044), "turned", e=(1, 1), seg=(10, 7))
bird.lathe([(.006, 0), (0, .018)], (0, .087, .062), "ink", 8, rot=(90, 0, 0))
bird.prism([(-.010, 0), (.010, 0), (.014, -.055), (-.014, -.055)], .005, (0, .052, -.040), "turned", rot=(18, 0, 0), bevel=.0015)
for s in (-1, 1):
    bird.ball(.0035, (s * .016, .094, .054), "ink", seg=8)
    bird.tube([(s * .010, .032, .005), (s * .011, .0, .008)], .0018, "ink", seg=5)
bird.lathe([(.024, 0), (.024, .005), (.021, .007)], (0, -.001, .006), "timber", 20)

ra = r.part("radio", (bx, tall + .0255, bz), (0, by + 7, 0), touch=dict(sounds=["click"], volume=.5, burst="notes", count=3, cooldown=.6))
arch = lambda w_, h_, n=16: [(-w_, 0), (w_, 0)] + [(w_ * math.cos(math.pi * i / n) if 0 < i < n else (w_ if i == 0 else -w_), h_ - w_ * .62 + w_ * .62 * math.sin(math.pi * i / n)) for i in range(n + 1)]
ra.plate(arch(.150, .25), .15, (0, .012, -.075), "timber", bevel=.010)
ra.box((.318, .018, .168), (0, .009, 0), "timber", bevel=.005)
ra.plate(arch(.118, .118), .004, (0, .112, .0765), "linen", bevel=0)
for x in (-.075, -.0375, 0, .0375, .075):
    ra.box((.007, .115 - abs(x) * .55, .007), (x, .1695 - abs(x) * .27, .079), "timber", bevel=.002)
ra.lathe([(.036, 0), (.036, .004), (.032, .007), (.031, .002), (0, .002)], (0, .066, .0745), "brass_dull", 32, (90, 0, 0), caps=False)
ra.lathe([(.031, 0), (0, .0005)], (0, .066, .0795), "paper", 28, (90, 0, 0), caps=False)
for i in range(13):
    a = math.radians(-120 + 20 * i)
    ra.box((.0012, .006 if i % 3 else .009, .0012), (math.sin(a) * .0245, .066 + math.cos(a) * .0245, .0803), "ink", (0, 0, -math.degrees(a)), bevel=0)
ra.box((.0016, .024, .0014), (.006, .076, .0815), "umbrella", (0, 0, -32), bevel=0)
ra.lathe([(.0035, 0), (.003, .003), (0, .004)], (0, .066, .0795), "brass_dull", 10, (90, 0, 0), caps=False)
for s in (-1, 1):
    ra.lathe([(.017, 0), (.017, .004), (.013, .006), (.012, .018), (.009, .021), (0, .0215)], (s * .088, .058, .0745), "ink", 22, (90, 0, 0), caps=False)
    ra.box((.0016, .010, .001), (s * .088, .0645, .0962), "ivory", bevel=0)

def mug(p, at, mat, yaw=0, drink=None):
    """Thrown on a wheel: a foot that the glaze was wiped off, a side that is not quite straight, and a strap pulled for a handle.
    With no drink there is only the ring of the last one, and a mouthful that nobody wanted."""
    b = In(p, at, (0, yaw, 0))
    rim = (1, .80, .60) if mat == "glaze" else (1.5, 1.25, 1.1)

    def dip(co):
        q = b.m.inverted() @ co
        far = math.hypot(q.x, q.z)
        if q.y > .0855 and far < .044:
            return rim
        if drink or far > .037 or q.y > .073:
            return 1, 1, 1
        return (.52, .32, .17) if q.y < .013 else (.62, .42, .26) if q.y > .066 else (.93, .86, .76)
    b.lathe([(.0240, .0035), (.0262, 0), (.0296, .0014), (.0322, .0076), (.0364, .0138), (.0391, .0216)], (0, 0, 0), "clay", 28, caps=False)
    # The glaze stops in a roll a hair thicker than what is over it, as it does where it has run.
    b.lathe([(.0386, .0196), (.0404, .0208), (.0411, .0350), (.0405, .0600), (.0388, .0884), (.0375, .0898), (.0362, .0880), *([] if drink else [(.0358, .0700)]), (.0358, .0280), (.0290, .0110), (0, .0085)], (0, 0, 0), mat, 28, caps=False, colour=dip)
    line = through([Vector((0, y, z)) for y, z in ((.0735, .0365), (.0775, .0440), (.0785, .0530), (.0700, .0625), (.0540, .0640), (.0400, .0575), (.0320, .0465), (.0290, .0370))], 0, 2)
    line = [Vector(q) for q in (line[0] if isinstance(line, tuple) else line)]
    rings = []
    for k, c in enumerate(line):
        t = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        end_ = abs(2 * k / (len(line) - 1) - 1) ** 5  # pressed on at both ends with a thumb
        rings.append(oval(c, (.0068 + .0022 * end_, 0, 0), Vector((1, 0, 0)).cross(t) * (.0036 + .0040 * end_), 8))
    loft(b, rings, mat, (False, False))
    if drink:  # level, but climbing a little where it meets the side
        b.lathe([(.0360, .0722), (.0338, .0710), (0, .0710)], (0, 0, 0), drink, 28, caps=False)
    else:
        b.lathe([(.0165, .0098), (.0140, .0106), (0, .0106)], (.004, 0, .003), "tea", 10, caps=False, wobble=.2)


for i, at in enumerate(((-1.50, .494, 5.30), W(tb, 2).q(.02, TOP + .001, .62))):
    yaw = (60, -100)[i]
    n = r.part("tea", at, edible=dict(drink=True, hot=True, stages=[f"tea_dry{'' if i == 0 else '_2'}"], returns=25, name="Tea"))
    mug(n, (0, 0, 0), ("glaze", "deco_blue_gloss")[i], yaw=yaw, drink="tea")
    mug(r.part("tea_dry", at, loose=True), (0, 0, 0), ("glaze", "deco_blue_gloss")[i], yaw=yaw)

# A braided rug: one long plait of rags, going round and round.
rug_ = r.part("rug", smooth_angle=62, burn=dict(takes=20, burnt="rug_ash", flame=1.2))
RAGS = (("#a9543f", "#8f4636", "#b96a4d"), ("#e6d4b0", "#cfba92", "#efe2c6"), ("#3d6260", "#2f4d4b", "#4f7572"), ("#d29a4a", "#b57f35", "#dcae68"), ("#e6d4b0", "#cfba92", "#efe2c6"), ("#5b3f4a", "#48313a", "#6d4d59"))
n_rug = 14


def plait(k, m, j, u, v):
    """One strand of it, the jth of m in the kth ring."""
    q = (k + 1) / n_rug - (1 - v) / n_rug
    a = -2 * math.pi * (j + u + .55 * (1 - abs(2 * v - 1)) * (1 if k % 2 else -1)) / m
    wave = 1 + .012 * math.sin(a * 3 + 1) + .008 * math.sin(a * 5)
    y = .003 + .014 * (1 - abs(2 * v - 1)) if q > .001 else .012
    return -.2 + 1.45 * q * wave * math.cos(a), y, 3.6 + 1.25 * q * wave * math.sin(a)


for k in range(n_rug):
    m = round(12 + 58 * (k + 1) / n_rug)
    for j in range(m):
        rug_.sheet(lambda u, v: plait(k, m, j, u, v), 1, 2, "quilt", colour=RAGS[(n_rug - 1 - k) % 6][(j * 7 + j // 3) % 3])

# -- where the afternoon goes: a chest to put things on, a jigsaw with the sun in it, a pot of tea ----------------------

CHEST = place((-.32, .012, 3.70), (0, 8, 0))
on = lambda x, y, z: tuple(CHEST @ Vector((x, y, z)))
ch = r.part("chest", on(0, 0, 0), (0, 8, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35, cooldown=.5))
LID = .402
ch.box((.900, .285, .420), (0, .235, 0), "ink", bevel=0)  # dark behind the gaps between the boards
for s in (-1, 1):
    timber(ch, (-.483, .050, s * .235), (.483, .050, s * .235), .085, .026, "timber", up=(0, 0, 1), bevel=.006)
    timber(ch, (s * .470, .050, -.222), (s * .470, .050, .222), .085, .026, "timber", up=(1, 0, 0), bevel=.006, ends=False)
    for y in (.155, .283):
        timber(ch, (-.462, y + .006, s * .222), (.462, y + .006, s * .222), .125, .020, "swing_paint", up=(0, 0, 1), bevel=.003)
        timber(ch, (s * .452, y + .006, -.212), (s * .452, y + .006, .212), .125, .020, "swing_paint", up=(1, 0, 0), bevel=.003, ends=False)
    ch.box((.005, .075, .13), (s * .4635, .262, 0), "iron", bevel=.001)
    ch.curve([(s * .466, .282, -.050), (s * .486, .278, -.048), (s * .492, .235, -.030), (s * .492, .228, 0), (s * .492, .235, .030), (s * .486, .278, .048), (s * .466, .282, .050)], .0062, "iron", seg=6, steps=2)
    timber(ch, (-.505, LID - .034, s * .262), (.505, LID - .034, s * .262), .034, .016, "timber", up=(0, 0, 1), bevel=.005)
    for x in (-.30, .30):
        ch.box((.034, .10, .004), (x, .300, s * .2335), "iron", bevel=.001)
for i in range(3):
    timber(ch, (-.510, LID - .013, (i - 1) * .1785), (.510, LID - .013, (i - 1) * .1785), .1765, .026, "timber", bevel=.005)

# Somebody has done the edge and most of the hills. The sky is always last.
NX, NZ, PW = 12, 9, .0405
own_ = random.Random(8)
tab = {}
for i in range(NX + 1):
    for j in range(NZ + 1):
        tab["x", i, j], tab["z", i, j] = own_.choice((-1, 1)) if 0 < j < NZ else 0, own_.choice((-1, 1)) if 0 < i < NX else 0
KNOB = ((.408, .012), (.352, .145), (.412, .236), (.500, .254), (.588, .236), (.648, .145), (.592, .012))
FINE = ((.370, .004), (.415, .022), (.420, .060), (.382, .096), (.352, .140), (.368, .196), (.430, .240), (.500, .252), (.570, .240), (.632, .196), (.648, .140), (.618, .096), (.580, .060), (.585, .022), (.630, .004))


def piece(i, j, KNOB=KNOB):
    """The outline of one, from its own corner; its sides are its neighbours'."""
    a = [(0, 0)] + [(t, q * tab["x", i, j]) for t, q in KNOB] * (tab["x", i, j] != 0)
    b_ = [(1, 0)] + [(1 + q * tab["z", i + 1, j], t) for t, q in KNOB] * (tab["z", i + 1, j] != 0)
    c = [(1, 1)] + [(t, 1 + q * tab["x", i, j + 1]) for t, q in KNOB[::-1]] * (tab["x", i, j + 1] != 0)
    d = [(0, 1)] + [(q * tab["z", i, j], t) for t, q in KNOB[::-1]] * (tab["z", i, j] != 0)
    return a + b_ + c + d


def lay_piece(p, m, i, j, thick=0, fine=False):
    """thick: board under the picture. fine: one that is picked up and turned over, and shows how it was cut."""
    o, k = piece(i, j, FINE if fine else KNOB), own_.uniform(.80, 1)
    back_ = m.inverted()
    def sun_(co):
        q = back_ @ co
        return .004 + .242 * (i + q.x / PW + .5) / NX, .77 + .225 * (j + q.z / PW + .5) / NZ
    pts = [tuple(m @ Vector(((x - .5) * PW, 0, (y - .5) * PW))) for x, y in o]
    n = len(o)
    if fine:  # the knife pressed the paper down at the edge; under it there is grey board, and a paper back
        size = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1]))
        inward = [(lambda d: d.normalized() * math.copysign(.024, size))(Vector((o[q - 1][1] - o[(q + 1) % n][1], o[(q + 1) % n][0] - o[q - 1][0]))) for q in range(n)]
        level = lambda y, off: [tuple(m @ Vector(((x - .5) * PW + d.x * PW * off, y, (z - .5) * PW + d.y * PW * off))) for (x, z), d in zip(o, inward)]
        p.mesh(level(0, 1), [tuple(range(n))[::-1]], "prints", closed=False, uv_all=sun_, colour=(k, k, k))
        p.mesh(level(0, 1) + level(-.00045, 0), [(a, (a + 1) % n, (a + 1) % n + n, a + n) for a in range(n)], "prints", closed=False, uv_all=sun_, colour=(k * .93, k * .92, k * .90))
        p.mesh(level(-.00045, 0) + level(-thick + .0003, 0), [(a, (a + 1) % n, (a + 1) % n + n, a + n) for a in range(n)], "prints", closed=False, uv_all=(.13, .985), colour=(.46, .42, .36))
        p.mesh(level(-thick + .0003, 0) + level(-thick, 1), [(a, (a + 1) % n, (a + 1) % n + n, a + n) for a in range(n)], "prints", closed=False, uv_all=(.13, .985), colour=(.60, .66, .66))
        p.mesh(level(-thick, 1), [tuple(range(n))], "prints", closed=False, uv_all=(.13, .985), colour=(.60, .66, .66))
        return
    p.mesh(pts, [tuple(range(len(pts)))[::-1]], "prints", closed=False, uv_all=sun_, colour=(k, k, k))
    if thick:
        low_ = [tuple(m @ Vector(((x - .5) * PW, -thick, (y - .5) * PW))) for x, y in o]
        p.mesh(pts + low_, [(a, (a + 1) % n, (a + 1) % n + n, a + n) for a in range(n)], "prints", closed=False, uv_all=(.13, .985), colour=(.55, .5, .42))
        p.mesh(low_, [tuple(range(n))], "prints", closed=False, uv_all=(.13, .985), colour=(.4, .4, .4))


jg = r.part("jigsaw", on(-.215, LID, .005), (0, 11, 0), touch=dict(sounds=["click", "wood_0"], volume=.16, cooldown=.4), smooth_angle=30, lm=0)
jg.box((.545, .004, .425), (0, .002, 0), "velvet_green", bevel=0)
left_ = []
for i in range(NX):
    for j in range(NZ):
        edge_ = i in (0, NX - 1) or j in (0, NZ - 1)
        if edge_ and (i, j) not in ((7, 8), (11, 6)) or not edge_ and (j < 4.2 + 1.3 * math.sin(i * .9) or (i, j) in ((8, 6), (9, 6), (9, 5), (8, 7))):
            lay_piece(jg, place(((i + .5 - NX / 2) * PW, .0072, (j + .5 - NZ / 2) * PW)), i, j)
        else:
            left_.append((i, j))
own_.shuffle(left_)
for k, (i, j) in enumerate(left_[1:17]):
    x, z = ((-.13 + .064 * k + own_.uniform(-.01, .01), .105 - .055 * (k % 2) + own_.uniform(-.012, .012)) if k < 5 else (.335 + .060 * (k % 3) + own_.uniform(-.003, .003), -.17 + .058 * (k // 3) + own_.uniform(-.003, .003)))
    lay_piece(jg, place((x, .0092 if k < 5 else .0024, z), (0, own_.uniform(0, 360), 0)), i, j, .0019)
jp = r.part("jigsaw_piece", on(.112, LID + .0026, .195), (0, 40, 0), grab=dict(name="The last piece", mass=.05, sounds=["click"], home_after=45), loose=True, turned=True)
lay_piece(jp, Matrix(), *left_[0], .0022, True)

# The lid of its box, with what it is to look like when it is done.
lb = r.part("jigsaw_lid", on(.36, LID, -.015 + .16), (0, -9, 0), lm=.4)
def round_box(hx, hz, y, c=.0016, near=.009):
    """Once round a box of card: at each corner three points, and one more a little way off, as far as the wear goes."""
    out = []
    for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        q = [(sx * hx, sz * (hz - near)), (sx * hx, sz * (hz - c)), (sx * (hx - c * .3), sz * (hz - c * .3)), (sx * (hx - c), sz * hz), (sx * (hx - near), sz * hz)]
        out += [(x, y, z) for x, z in (q[::-1] if sx * sz > 0 else q)]
    return out


def rubbed(co):
    """The paper of the lid: worn through to the board at its corners, and a little along its edges."""
    far = math.hypot(max(0, .1025 - abs(co.x)), max(0, .0775 - abs(co.z)))
    edge_ = min(abs(co.y - .0290), abs(co.y - .0045)) < .0030
    return mix("#2f5d73", "#cdbf9f", max(0, 1 - far / .0055) * (.85 if edge_ else .25) + (.10 if edge_ else 0))


# The tray, and over it the lid, whose paper is folded in round its lower edge.
tray = [round_box(.0990, .0740, y) for y in (0, .0100)]
band = [(q, (q + 1) % 20, (q + 1) % 20 + 20, q + 20) for q in range(20)][::1]
lb.mesh(tray[0] + tray[1], [*band, tuple(range(20))[::-1]], "book", closed=False, colour="#8d8676")
rows_ = [round_box(.0995, .0745, .0042), round_box(.1025, .0775, .0042), round_box(.1025, .0775, .0284), round_box(.1012, .0762, .0300), round_box(.0960, .0710, .0300)]
for a, b in zip(rows_, rows_[1:]):
    lb.mesh(a + b, band, "book", closed=False, colour=rubbed)
lb.mesh(rows_[-1], [tuple(range(20))], "prints", closed=False, uv_all=lambda co: (.004 + .242 * (co.x / .192 + .5), .77 + .225 * (co.z / .142 + .5)))
# How many there are, on its side, where it shows on a shelf.
lb.card(.030, .0135, (-.070, .0165, .0787), "paper")
lb.text("108", .0095, (-.070, .0135, .0792), "ink", depth=0)

pot_ = r.part("teapot", on(.375, LID, -.055 - .06), (0, 150, 0), turned=True, loose=True, grab=dict(name="Teapot", mass=.6, pour=dict(lip=[.150, .118, 0], colour="#7a3a16"), sounds=["china_1", "mug_0"], home_after=60), touch=dict(sounds=["cloth_0"], volume=.25))
pot_.lathe([(0, .003), (.044, .003), (.047, 0), (.052, .003), (.074, .030), (.082, .060), (.076, .092), (.05, .112)], (0, 0, 0), "glaze", 22, caps=False)
pot_.curve([(.070, .048, 0), (.102, .060, 0), (.122, .094, 0), (.150, .118, 0)], [.020, .015, .0105, .0095], "glaze", seg=10, steps=3, caps=False)
pot_.lathe([(.0075, 0), (0, .0002)], (.1488, .1172, 0), "ink", 8, (0, 0, -52), caps=False)
pot_.curve([(-.072, .098, 0), (-.112, .104, 0), (-.128, .070, 0), (-.108, .036, 0), (-.074, .032, 0)], [.0100, .0078, .0072, .0078, .0100], "glaze", seg=8, steps=4)


LEANS = (0, 4, 13, 25, 37, 44, 48.5, 51, 62, 75)   # closer together where the openings begin and end
DOME = [(.0905 * math.cos(math.radians(k)) ** .60 + .012 * (k / 90) ** 3, .034 + .104 * math.sin(math.radians(k))) for k in LEANS]
SLIT = .030, .1146
HEM, NECK = [(.0880, .0150), (.0950, .0125), (.0965, .0230), (.0925, .0335)], [DOME[-1], (.0185, .1400), (.0290, .1475), (.0250, .1520), (.0060, .1500)]


def opening(y):
    """Half the angle that is left open at a height: a buttonhole, round at both ends."""
    return .215 * math.sqrt(max(0, 1 - (2 * (y - SLIT[0]) / (SLIT[1] - SLIT[0]) - 1) ** 2))


def stitches(co):
    """The knitting keeps its size, however far apart the rows of faces are."""
    a, up = math.atan2(co.z, co.x) / math.pi, math.asin(max(-1, min(1, (co.y - .034) / .104))) / math.radians(75)
    tu, tv = r.tiles("knit")
    return (a if a > -.0001 else a + 1) * 5 * tu, up * 2.6 * tv


def cosy(rows, s, u, v):
    """Knitted in two halves, that are sewn together at the top and buttoned at the bottom; between those the spout and the handle come out."""
    q, y = rows[round(v * (len(rows) - 1))]
    rib = 1 + .032 * (1 if round(u * 18) % 2 else -1) * min(1, max(0, (.150 - y) * 14))
    slit = opening(y)
    a = slit + (math.pi - 2 * slit) * u + (0 if s > 0 else math.pi)
    return math.cos(a) * q * rib, y, math.sin(a) * q * rib


for s in (-1, 1):
    pot_.sheet(lambda u, v: cosy(HEM, s, u, v), 18, 3, "knit", uv_scale=(5, .5), colour="#a5504a")
    pot_.sheet(lambda u, v: cosy([HEM[-1], *DOME[1:]], s, u, v), 18, len(DOME) - 1, "knit", uv_all=stitches, colour=lambda co: mix("#c98a3a", "#ecc88a", max(0, min(1, (co.y - .05) * 9))))
    pot_.sheet(lambda u, v: cosy(NECK, s, u, v), 18, 4, "knit", uv_scale=(3, .7), colour="#a5504a")
    pot_.lathe([(.0074, 0), (.0074, .0018), (.0060, .0030), (.0042, .0022), (0, .0022)], (s * .0962, .0225, 0), "turned", 10, (0, 0, -90 * s), caps=False)
# Each opening is bound with a round of the red wool.
for s in (0, 1):
    way_ = [math.pi * i / 6 for i in range(13)]
    loop_ = []
    for a in way_:
        y = (SLIT[0] + SLIT[1]) / 2 - math.cos(a) * (SLIT[1] - SLIT[0]) / 2 * .97
        q = next((r0 + (r1 - r0) * max(0, y - y0) / (y1 - y0) for (r0, y0), (r1, y1) in zip([HEM[-1], *DOME[1:]], DOME[1:]) if y <= y1), DOME[-1][0])
        b_ = math.pi * s + .215 * math.sin(a)
        loop_.append((math.cos(b_) * (q + .0012), y, math.sin(b_) * (q + .0012)))
    loop_[-1] = loop_[0]
    pot_.tube(loop_, .0034, "knit", seg=4, _smooth=True, colour="#a5504a")
pot_.tube([(math.cos(a) * .0200, .1398, math.sin(a) * .0200) for a in (math.tau * i / 12 for i in range(13))], .0022, "knit", seg=4, colour="#ecc88a")
pot_.ball(.0125, (0, .1640, 0), "knit", seg=8, colour="#6e322e")
for i in range(30):  # a pompom: ends of wool, all much of a length
    a, b_ = i * 2.4, math.asin(max(-1, min(1, 1 - 2 * (i + .5) / 30)))
    way = Vector((math.cos(a) * math.cos(b_), math.sin(b_), math.sin(a) * math.cos(b_)))
    c = Vector((0, .1640, 0))
    pot_.tube([tuple(c + way * .009), tuple(c + way * .0175 + Vector((0, -.0008, 0))), tuple(c + way * (.0205 + .0022 * math.sin(i * 5)) + Vector((0, -.0016, 0)))], [.0042, .0050, .0012], "knit", seg=3, colour=("#a5504a", "#8a3f3a", "#bb6458")[i % 3])

cn = r.part("candle_jar", on(.205, LID, -.185), lm=0, touch=dict(sounds=["tink_0", "tink_1"], volume=.3))
jam_jar(cn, (0, 0, 0), .92, .036, "ivory")
cn.tube([(0, .028, 0), (.0004, .037, .0002), (.0012, .0425, .0004), (.0030, .0455, .0006)], [.0011, .0011, .0014, .0019], "ink", seg=5, ends="round")
ring(cn, (0, .0838, 0), (.0345, 0, 0), (0, .0006, .0345), .0017, "rope", 16, 4)  # string, so that it can be carried
for s in (-1, 1):
    cn.curve([(.0345, .0840, 0), (.0385, .0880 - .003 * s, s * .006), (.0420, .0800, s * .011), (.0380, .0790, s * .004), (.0400, .0660 + s * .004, s * .007)], .0011, "rope", seg=4, steps=2)
r.spot("flame", on(.205, LID + .044, -.185), name="chest_candle", size=[.022, .044, .022], relights=90, light=dict(colour="#ffb060", power=.7, reach=2.6, bulb=.04))
r.light(on(.205, LID + .24, -.185), "#ffb060", .45, 2.6, bulb=.05)

# Something to put your feet on, and two things to sit on that are nearly the floor.
fs = r.part("footstool", (-1.10, 0, 4.36), (0, 112, 0), solid=True, lm=0, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
# A frame of moulded rails on turned legs, and over it a cushion that is stuffed, tacked down and buttoned.


def stuffing(u, v):
    """From the tacks up over the side to the middle of the top."""
    a = math.tau * u
    pw = lambda q, e: math.copysign(abs(q) ** e, q)
    k, y = ((.968, .232), (1.0, .243), (1.012, .272), (1.0, .303), (.965, .326), (.90, .340), (.70, .351), (.30, .349), (.045, .338))[round(v * 8)]
    c, s = pw(math.cos(a), .30), pw(math.sin(a), .30)
    corner_ = abs(math.sin(2 * a)) ** 5
    x, z = c * .245 * k, s * .185 * k
    pucker = .0030 * math.sin(a * 30) * corner_ * (.3 < k) * (y > .30) + .0022 * noise.noise(Vector((c * 3, y * 9, s * 3)))
    # Drawn down in the middle by a button, with a pleat from there towards each corner.
    pleat = .0045 * corner_ * math.exp(-((k - .30) / .22) ** 2)
    return x * (1 - .012 * corner_), y + pucker - pleat, z * (1 - .012 * corner_)


fs.lathe([(.0150, .3385), (.0135, .3440), (.0070, .3470), (0, .3475)], (0, 0, 0), "velvet_green", 14, caps=False)
fs.sheet(stuffing, 28, 8, "velvet_green", uv_scale=(1.9, .45), colour=lambda co: mix("#8fa79c", "#ffffff", min(1, .55 + 9 * abs(co.y - .335) + .5 * abs(noise.noise(co * 9)))))
hoop(In(fs, (0, 0, 0)), .2405, .1815, .2345, .0050, "velvet_green", e=.30, n=24)
fs.sweep([(-.030, .176), (-.008, .176), (-.004, .180), (-.003, .189), (.000, .193), (.001, .222), (-.004, .231), (-.030, .231)], [(-.236, 0, -.176), (-.236, 0, .176), (.236, 0, .176), (.236, 0, -.176)], "turned", closed=True)
for i, (x, z) in enumerate(((-.206, -.146), (.206, -.146), (-.206, .146), (.206, .146))):
    lean_ = (-.022 * math.copysign(1, x), -.018 * math.copysign(1, z))
    fs.lathe([(.0105, 0), (.0125, .002), (.0125, .018), (.0108, .020)], (x - lean_[0], 0, z - lean_[1]), "brass_dull", 10)
    fs.lathe([(.0105, .016), (.0150, .070), (.0205, .118), (.0190, .130), (.0135, .137), (.0195, .146), (.0150, .154), (.0235, .168), (.0235, .200)], (x - lean_[0], 0, z - lean_[1]), "turned", 10, caps=False, lean=lean_)
pf = r.part("pouf", (.88, .012, 4.18), (0, 20, 0), solid=True, lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), smooth_angle=70)


def knit(u, v):
    a, b_ = math.tau * u, (v - .5) * math.pi
    q = .285 * max(0, math.cos(b_)) ** .52
    a += 1.1 * (v - .5)
    q *= 1 + .042 * math.cos(24 * math.tau * u) * max(0, math.cos(b_)) ** .3
    return math.cos(a) * q, .165 + .165 * math.copysign(abs(math.sin(b_)) ** .8, b_) - (.022 * math.exp(-(q / .12) ** 2) if v > .5 else 0), math.sin(a) * q


def stitch(co):  # light on the ribs, dark between them
    v = .5 + math.asin(max(-1, min(1, math.copysign(abs((co.y - .165) / .165) ** 1.25, co.y - .165)))) / math.pi
    rib = .5 + .5 * math.cos(24 * (math.atan2(co.z, co.x) - 1.1 * (v - .5)))
    return mix("#5f3c17", "#d29a4c", rib * max(.35, min(1, .4 + co.y * 3)))


pf.sheet(knit, 48, 10, "quilt", colour=stitch)
r.spot("seat", (.88, .33, 4.18), (0, -112, 0), name="pouf", text="Sit")
fc = r.part("floor_cushion", (-.98, 0, 2.62), (0, 24, 0), lm=0, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
# Two squares of cloth with a strip between them, piped where they meet, and pulled down by five buttons.
CU, TUFTS = .333, [(0, 0), (.5, .5), (.5, -.5), (-.5, .5), (-.5, -.5)]


def on_square(a, b):
    """From a square to one with round corners: x, z, and how far out that is, 0 to 1."""
    s = max(abs(a), abs(b))
    if s < 1e-6:
        return 0, 0, 0
    c_, s_ = a / math.hypot(a, b), b / math.hypot(a, b)
    k = CU * s * (abs(c_) ** 9 + abs(s_) ** 9) ** (-1 / 9) * (1 - .022 * s * math.cos(2 * math.atan2(b, a)) ** 2)
    return c_ * k, s_ * k, s


def stuffed(a, b):
    x, z, s = on_square(a, b)
    y = .124 + .058 * max(0, 1 - s ** 3.4) ** .5
    y -= sum(.036 * math.exp(-(math.hypot(a - p_, b - q_) / .19) ** 1.25) for p_, q_ in TUFTS)
    y -= .009 * math.exp(-((abs(a) - abs(b)) / .07) ** 2) * min(1, 3 * (1 - s)) + .006 * math.exp(-((s - .5) / .07) ** 2)
    return x, y + .0035 * math.sin(11 * math.atan2(b, a)) * s ** 5 * (1 - s ** 9), z


def sat_on(co):  # paler where it is rubbed, deep in the folds
    return (.62 + 7.5 * max(0, min(.09, co.y - .105)),) * 3


SIDE = [(i + t) / 4 for i in range(4) for t in (0, .03, .075, .16, .5, .84, .925, .97)]
round_ = lambda t: (lambda i, q: ((1, 2 * q - 1), (1 - 2 * q, 1), (-1, 1 - 2 * q), (2 * q - 1, -1))[i])(int(t * 4) % 4, t * 4 % 1)
fc.sheet(lambda u, v: stuffed(2 * u - 1, 2 * v - 1), 12, 12, "velvet_blue", colour=sat_on, soft_to=100)
fc.sheet(lambda u, v: (lambda q: (q[0], max(.0015, .034 - .06 * max(0, 1 - q[2] ** 3.4) ** .5), q[1]))(on_square(1 - 2 * u, 2 * v - 1)), 6, 6, "velvet_blue", colour=(.6, .6, .6))
fc.sheet(lambda u, v: (lambda q: (q[0] * (1 + .045 * math.sin(math.pi * v)), .034 + .090 * v, q[1] * (1 + .045 * math.sin(math.pi * v))))(on_square(*round_(SIDE[round(u * 32) % 32]))), 32, 2, "velvet_blue", colour=(.80, .80, .80))
for y in (.034, .124):
    fc.tube([(lambda q: (q[0] * 1.006, y, q[1] * 1.006))(on_square(*round_(t))) for t in SIDE + SIDE[:1]], .0062, "velvet_blue", seg=4, colour=(1.55, 1.50, 1.40), _smooth=True)
for a, b in TUFTS:
    x, y, z = stuffed(a, b)
    fc.lathe([(.0165, -.002), (.0155, .004), (.009, .0075), (0, .0085)], (x, y, z), "velvet_blue", 10, caps=False, colour=(1.5, 1.45, 1.35))
# A strap to pull it over to the fire by.
slab(fc, lambda u, v: ((.5 - u) * .19, .066 + .026 * v, CU + .005 + .030 * math.sin(math.pi * u) ** .6), 8, 1, "velvet_blue", .0035, colour=(1.3, 1.25, 1.2))
for s in (-1, 1):
    fc.box((.022, .032, .004), (s * .096, .079, CU + .0135), "velvet_blue", bevel=.001, colour=(1.3, 1.25, 1.2))
r.spot("seat", (-.98, .18, 2.62), (0, -98, 0), name="floor_cushion", text="Sit by the fire")

# -- somebody writes the rain down. A table under the weather glass, and what fell, a jar to a day -------------------------

dk = r.part("rain_desk", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
w = W(dk, 1)
D0, D1, DH = .80, 1.84, .735
for i in range(3):
    timber(w, (D0, DH - .013, .055 + .085 + i * .172), (D1, DH - .013, .055 + .085 + i * .172), .170, .026, "timber", bevel=.005)
for z in (.085, .528):
    timber(w, (D0 + .07, DH - .075, z), (D1 - .07, DH - .075, z), .095, .020, "timber", up=UP, bevel=.003, ends=False)
for s in (D0 + .065, D1 - .065):
    timber(w, (s, DH - .075, .09), (s, DH - .075, .52), .095, .020, "timber", up=(1, 0, 0), bevel=.003, ends=False)
    for z in (.088, .522):
        w.box((.044, .13, .044), (s, DH - .091, z), "timber", bevel=.003)
        w.lathe([(.011, 0), (.017, .006), (.019, .03), (.013, .05), (.020, .28), (.023, .46), (.018, .50), (.024, .515), (.022, .545), (.0205, .582)], (s, 0, z), "turned", 12)
w.box((.40, .070, .012), ((D0 + D1) / 2 - .05, DH - .077, .540), "timber", bevel=.004)
w.lathe([(.007, 0), (.006, .010), (.013, .018), (.012, .025), (0, .029)], ((D0 + D1) / 2 - .05, DH - .077, .545), "brass_dull", 12, rot=(90, 0, 0))
q = W(dk, 1).q(1.22, 0, .80)
dc = r.part("desk_chair", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
f.chair(dc, q, along(plan[1], plan[2], 0)[2] + 158, "velvet_green", "walnut")
r.spot("seat", (q[0], .47, q[2]), (0, along(plan[1], plan[2], 0)[2] + 158, 0), name="desk_chair", text="Sit")
wr = r.part("rain_book", lm=.6, touch=dict(sounds=["page_0"], volume=.4, cooldown=.5))
m = In(W(wr, 1), (1.24, DH, .34), (0, 172, 0))
m.box((.305, .004, .212), (0, .002, 0), "book", bevel=0, colour="#7d3f42")
for s in (-1, 1):
    leaf_ = lambda u, v, s=s: (s * .148 * (u if s > 0 else 1 - u), .0055 + .010 * math.sin(math.pi * min(1, (u if s > 0 else 1 - u) * 1.05 + .06)) ** .8, (v - .5) * .200)
    m.sheet(leaf_, 6, 1, "paper")
    m.box((.142, .0055, .198), (s * .074, .0045, 0), "paper", bevel=0)
own_ = random.Random(4)
over_ = lambda x: .0068 + .010 * math.sin(math.pi * min(1, abs(x) / .148 * 1.05 + .06)) ** .8
for i in range(13):  # a stroke a day, as long as it was wet
    x, t = .018 + i * .0095, own_.uniform(.02, .125) * (1.2 if i % 5 else .4)
    m.mesh([(x, over_(x), -.078), (x + .0058, over_(x + .0058), -.078), (x + .0058, over_(x + .0058), -.078 + t), (x, over_(x), -.078 + t)], [(3, 2, 1, 0)], "paint_gloss", closed=False, colour=mix("#2f5d73", "#6f9db0", own_.random()))
for i in range(8):
    x0, z = -.130, .075 - i * .019
    m.mesh([(x, over_(x) + .0002, z + k_) for k_ in (0, .0016) for x in (x0, x0 + .05, x0 + own_.uniform(.085, .112))], [(3, 4, 1, 0), (4, 5, 2, 1)], "paint_gloss", closed=False, colour="#4a4f57")
m.tube([(.020, .0235, -.02), (.105, .0245, .060)], .0036, "rubber", seg=6)
m.lathe([(.0036, 0), (.0009, .012), (0, .013)], (.105, .0245, .060), "cut_wood", 6, rot=euler(Vector((.085, .001, .080)).to_track_quat("Y", "Z").to_matrix().to_4x4()), caps=False)
things = In(W(wr, 1), (0, DH, 0))
f_mug = things.q(1.60, 0, .20)
f.mug(wr, f_mug, "deco_blue_gloss", yaw=70)
for i in range(6):
    a = i * 1.05
    things.tube([(1.60 + math.cos(a) * .012, .012, .20 + math.sin(a) * .012), (1.60 + math.cos(a) * .040, .155 + .012 * (i % 3), .20 + math.sin(a) * .034)], .0034, ("rubber", "cut_wood", "umbrella", "ink", "swing_paint", "turned")[i], seg=6)
for i, (x, z, t) in enumerate(((.965, .20, 6), (.972, .205, -8), (.968, .198, 14))):
    things.box((.165, .0022, .112), (x, .0014 + i * .0024, z), "paper", rot=(0, t, 0), bevel=0, colour=("#e8dcc0", "#cfd8d4", "#efe6d2")[i])
things.box((.022, .0012, .026), (1.022, .0078, .172), "umbrella", rot=(0, 14, 0), bevel=0)
# The glass that stands out in it, brought in to be read.
things.lathe([(0, .004), (.036, .004), (.038, 0), (.040, .004), (.040, .010), (.030, .016), (.030, .235), (.036, .262), (.037, .264)], (1.44, 0, .16), "glass_clear", 18, caps=False)
things.lathe([(.028, .018), (.028, .118), (0, .118)], (1.44, 0, .16), "rainwater", 16, caps=False)
for i in range(9):
    things.box((.012 if i % 2 == 0 else .007, .0014, .0012), (1.44, .035 + i * .022, .1915), "ink", bevel=0)

jr = r.part("jar_shelf", solid=True, touch=dict(sounds=["jar_0", "jar_2", "tink_1"], volume=.3))
w = W(jr, 1)
timber(w, (.30, 1.385, .088), (1.34, 1.395, .088), .150, .024, "timber", bevel=.006)
for s in (.46, 1.18):
    timber(w, (s, 1.25, .014), (s, 1.378, .014), .026, .024, "timber", up=UP, bevel=.004)
    w.curve([(s, 1.262, .026), (s, 1.300, .034), (s, 1.352, .078), (s, 1.374, .128)], [.009, .011, .011, .009], "turned", seg=6, steps=2)
for i, (s, full) in enumerate(((.40, .052), (.60, .024), (.79, .078), (.99, .064), (1.20, .036))):
    j_ = r.part("rain_jar", W(jr, 1).q(s, 1.398 + .0096 * (s - .3), .088 + .008 * (-1) ** i), touch=dict(sounds=[f"jar_{4 - (0, 2, 4, 3, 1)[i]}"], volume=.45, cooldown=.25), loose=True)
    k = (1.12, 1, 1.18, .95, 1.06)[i]
    # Glass with a foot and shoulders, and a mouth that had a lid once; the water climbs its side a little.
    j_.lathe([(0, .0045), (.028 * k, .0035), (.0325 * k, 0), (.0385 * k, .007), (.0385 * k, .073 * k), (.0370 * k, .081 * k), (.0325 * k, .0885 * k), (.0315 * k, .092 * k), (.0335 * k, .0955 * k), (.0318 * k, .0990 * k),
              (.0335 * k, .1025 * k), (.0325 * k, .1065 * k), (.0300 * k, .1065 * k), (.0290 * k, .0920 * k), (.0362 * k, .076 * k)], (0, 0, 0), "glass_clear", 16, caps=False)
    j_.lathe([(.024 * k, .0062), (.0345 * k, .0075), (.0360 * k, .012), (.0360 * k, full * k + .0022), (.0335 * k, full * k + .0002), (0, full * k)], (0, 0, 0), "rainwater", 16, caps=False)
    # String round its neck, and a paper tag with a stroke to each day.
    b = In(j_, (0, 0, 0), (0, along(plan[1], plan[2], 0)[2] + (-14, 9, -4, 16, -10)[i], 0))
    ring(b, (0, .0905 * k, 0), (.0330 * k, 0, 0), (0, 0, .0330 * k), .0013, "rope", 14, 4)
    ring(b, (0, .0890 * k, 0), (.0334 * k, 0, 0), (0, .0008, .0334 * k), .0013, "rope", 14, 4)
    b.tube([(0, .0890 * k, .0338 * k), (.002, .083 * k, .0385 * k), (.001, .0755 * k, .0402 * k)], .0009, "rope", seg=4)
    tag = In(b, (.001, .0650 * k, .0405 * k), (0, 0, (5, -7, 3, -4, 8)[i]))
    tag.plate([(-.0100, -.0150), (.0100, -.0150), (.0100, .0085), (.0055, .0135), (-.0055, .0135), (-.0100, .0085)], .0008, (0, 0, 0), "paper")
    for s_ in range(i + 1):
        tag.box((.0012, .0100, .0010), (-.0060 + .0030 * s_, -.0040, .00135), "ink", rot=(0, 0, -8), bevel=0)

# Socks, over the hot tin.
so = r.part("socks", lm=0, touch=dict(sounds=["cloth_1"], volume=.25))
w = W(so, 4)
for x, long, tint, tip in ((-.26, .30, "#8a3f3a", "#e0d4ba"), (-.13, .27, "#8a3f3a", "#e0d4ba"), (.30, .24, "#48647a", "#c78a3b")):
    foot_ = 1.59 - long
    path = [(0, 1.570, .032, .041, .009), (0, 1.590, .045, .043, .009), (0, 1.597, .058, .0435, .009), (0, 1.588, .074, .043, .009), (0, 1.566, .087, .042, .0095), (0, 1.538, .090, .0425, .0105), (0, 1.535, .090, .0375, .0085),
            (0, 1.59 - long * .48, .093, .0385, .011), (0, 1.59 - long * .78, .095, .0355, .0125), (0, foot_, .096, .040, .014), (.012, foot_ - .034, .098, .046, .0155), (.042, foot_ - .050, .099, .040, .014), (.076, foot_ - .055, .100, .0335, .012),
            (.108, foot_ - .055, .100, .0315, .012), (.128, foot_ - .054, .100, .026, .010), (.139, foot_ - .053, .100, .014, .006)]
    rings_ = []
    for i, (dx, y, z, half, fat_) in enumerate(path):
        t = Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(i - 1, 0)][:3])
        t.normalize()
        across_ = Vector((1, 0, 0)) if i < 10 else Vector((.70, .71, 0)) if i == 10 else Vector((0, 1, 0))
        out = across_.cross(t).normalized()
        g_ = oval((sc + x + dx, y, z), across_ * half, out * fat_, 10)
        if 6 < i < 14:  # dried as it hung, with a crease or two in it
            g_ = [q + out * .0035 * noise.noise(Vector((q.x * 34, q.y * 26, x * 9 + (1 if (q - Vector((sc + x + dx, y, z))).dot(out) > 0 else 0)))) for q in g_]
        rings_.append(g_)
    for a, b, dye in ((0, 6, tip), (5, 9, tint), (9, 11, tip), (11, 13, tint), (13, 15, tip)):  # its cuff, leg, heel, foot and toe
        loft(w, rings_[a:b + 1], "knit", (a == 0, b == 15), colour=dye)

# Where the roof does not quite work, three things catch it, and each has its note.
for i, (x, z, rad, hh) in enumerate(((.95, 2.05, .15, .24), (1.55, 5.35, .12, .13), (.24, 5.1, .1, .12))):
    p = r.part("pail", (x, 0, z), (0, (25, 160, 70)[i], 0), solid=True, touch=dict(sounds=[f"pail_{i * 2}"], volume=.45, cooldown=.3))
    if i == 0:  # a bucket, with ribs, a rolled rim, ears and a handle that has fallen to one side
        p.lathe([(0, .010), (rad * .77, .010), (rad * .78, 0), (rad * .80, 0), (rad * .805, .02), (rad * .872, .085), (rad * .895, .089), (rad * .885, .095), (rad * .93, .155), (rad * .955, .159), (rad * .945, .165), (rad * .99, hh - .008),
                 (rad * 1.03, hh - .009), (rad * 1.045, hh - .002), (rad * 1.03, hh + .004), (rad * .995, hh + .003), (rad * .975, hh - .006), (rad * .78, .016), (0, .016)], (0, 0, 0), "zinc", 28, caps=False)
        for s in (-1, 1):
            p.box((.006, .042, .036), (s * rad * 1.012, hh - .028, 0), "zinc", (0, 0, s * -7), bevel=.0025)
            ring(p, (s * (rad * 1.012 + .009), hh - .022, 0), (0, .009, 0), (0, 0, .009), .0026, "iron", 14, 6)
        bow = [(math.cos(a) * (rad + .012), hh - .022 + .035 * math.sin(a), math.sin(a) * (rad + .028)) for a in (math.pi * i / 16 for i in range(17))]
        p.tube(bow, .003, "iron", seg=7)
        p.tube([(q[0] * 1.0, q[1], q[2]) for q in bow[6:11]], .0095, "turned", seg=12)
    elif i == 1:  # a saucepan
        p.lathe([(0, 0), (rad * .90, 0), (rad * .97, .006), (rad * .985, .016), (rad, hh - .004), (rad * 1.045, hh + .001), (rad * 1.04, hh + .005), (rad * .985, hh + .002), (rad * .962, hh - .008), (rad * .955, .018), (rad * .90, .008), (0, .007)], (0, 0, 0), "copper", 32, caps=False)
        p.box((.05, .040, .006), (0, hh - .034, rad * 1.005), "iron", bevel=.002)
        for s in (-1, 1):
            blob(p, (s * .017, hh - .034, rad * 1.005 + .003), .005, "copper", 10, rot=(90, 0, 0))
        p.curve([(0, hh - .034, rad), (0, hh - .012, rad + .06), (0, hh + .012, rad + .14), (0, hh + .022, rad + .21)], [.008, .0065, .007, .0085], "iron", seg=10, steps=5)
        ring(p, (0, hh + .0235, rad + .224), (.011, 0, 0), (0, .002, .013), .0038, "iron", 16, 6)
    else:  # a mixing bowl with a stripe
        p.lathe([(0, .004), (rad * .50, .004), (rad * .54, 0), (rad * .60, 0), (rad * .60, .010), (rad * .74, .022), (rad * .93, .060), (rad, hh - .012), (rad * 1.06, hh - .010), (rad * 1.07, hh - .002), (rad * 1.03, hh + .003), (rad * .985, hh - .001), (rad * .955, hh - .014), (rad * .88, .060), (rad * .68, .026), (0, .012)], (0, 0, 0), "ivory", 32, caps=False)
        for y in (.070, .080):
            q = .93 + (1 - .93) * (y - .060) / (hh - .072)
            p.lathe([(rad * q + .0002, y), (rad * (q + .012), y + .0008), (rad * (q + .013), y + .0055), (rad * (q + .008), y + .0065)], (0, 0, 0), "deco_blue_gloss", 32, caps=False)
    wet = r.part("caught", (x, hh * .62, z), water=dict(rain=.9, sounds=["drip_0", "drip_1", "drip_2"], volume=.7, deep=.1), loose=True)
    wet.lathe([(rad * (.90, .957, .94)[i], 0), (0, .001)], (0, 0, 0), "puddle", 36, caps=False)
    r.spot("bits", (x, h(x, z) / 2, z), of="rain", size=[.015, h(x, z) - .3, .015], rate=1.3)
    r.spot("sound", (x, hh, z), clip="drip_" + str(i), volume=.0001, reach=2)

# What missed them, and what came in on the boots and the umbrella.
wf = r.part("wet_floor", loose=True)
jumped = random.Random(9)
for k, (x, z, a_, b_) in enumerate(((.95, 2.05, .31, .29), (1.55, 5.35, .26, .28), (.24, 5.1, .24, .21), (1.52, .55, .46, .30), (-1.86, .30, .38, .24), (.45, 1.79, .07, .06), (1.17, 5.66, .06, .07), (1.05, .92, .10, .07), (-1.35, .62, .09, .07))):
    puddle(wf, (x, 0, z), (a_, b_), k, n=26 if a_ > .1 else 12)
    if k < 3:  # what leaps out again when a drop comes down hard
        beads(wf, (x, 0, z), (.18, .15, .135)[k], a_ * 1.5, (10, 7, 6)[k], jumped)

# -- by the door: a coat, a scarf, a hat, boots, and an umbrella left open to dry --------------------------------


def boot(p, at, yaw, mat="rubber", side=1):
    """A wellington, toe towards +z. side: which foot it is for."""
    b = In(p, at, (0, yaw, 0))
    turn_in = lambda z: side * .009 * max(0, (z - .04) / .17) ** 2
    # Each row goes from the back of the leg, or the sole, to the front of it, or the instep: (height, depth) of both, and half its width.
    rows = [((.165, -.046), (.165, .042), .040), ((.294, -.0565), (.294, .0565), .0535), ((.302, -.0595), (.302, .0595), .0565), ((.300, -.064), (.300, .064), .061), ((.284, -.064), (.284, .064), .061),
            ((.281, -.0600), (.281, .0600), .0570), ((.205, -.0585), (.205, .0550), .0520), ((.135, -.0580), (.139, .0525), .0470), ((.092, -.0620), (.118, .0610), .0445), ((.050, -.0680), (.114, .0640), .0425),
            ((.020, -.0640), (.107, .0830), .0405), ((.014, .0000), (.104, .0930), .0410), ((.014, .0600), (.098, .1130), .0440), ((.014, .1150), (.084, .1450), .0480), ((.014, .1600), (.066, .1770), .0455), ((.016, .1880), (.044, .2010), .0350), ((.022, .2040), (.032, .2070), .0170)]
    rings = []
    for (y0, z0), (y1, z1), wide in rows:
        ring_ = []
        for j in range(14):
            a = math.tau * j / 14
            c, s = math.cos(a), math.sin(a)
            k = .5 + .5 * s
            y, z = y0 + (y1 - y0) * k, z0 + (z1 - z0) * k
            # Under the foot it is flat and as wide as the sole.
            low_ = max(0, min(1, (.050 - y) / .030)) if y1 < .13 and s < 0 else 0
            ring_.append((c * wide * (1 + .20 * low_ * (1 - abs(c))) + turn_in(z), y, z))
        rings.append(ring_)
    loft(b, rings, mat)
    # A sole: a welt that runs all round, a tread under the ball of the foot, and a heel, with daylight between them.
    half = [(0, .2150), (.026, .2070), (.0430, .1840), (.0505, .1500), (.0475, .1080), (.0405, .0640), (.0400, .0100), (.0420, -.0300), (.0330, -.0620), (0, -.0745)]
    out = half + [(-x, z) for x, z in half[-2:0:-1]]

    def layer(shape, stops):
        mid_x, mid_z = sum(x for x, _ in shape) / len(shape), sum(z for _, z in shape) / len(shape)
        loft(b, [[(mid_x + (x - mid_x) * (1 - in_ / .05) + turn_in(z), y, mid_z + (z - mid_z) * (1 - in_ / .13)) for x, z in shape] for y, in_ in stops], "gum")
    layer(out, ((.0095, .003), (.0110, 0), (.0195, 0), (.0225, .0035)))
    ball_ = [(x * .97, max(.066, z)) for x, z in out if z > .06]
    layer(ball_, ((0, .002), (.0100, 0)))
    layer([(x * .97, min(.022, z * .98)) for x, z in out if z < .02] + [(-.0385, .022), (.0385, .022)], ((0, .002), (.0100, 0)))
    tab = ((.262, -.0605), (.286, -.0655), (.306, -.0668), (.320, -.0664), (.324, -.0632), (.316, -.0606), (.300, -.0578))     # a strap to pull it on by
    along_ = lambda v: Vector((0, *tab[min(5, int(v * 6))])).lerp(Vector((0, *tab[min(5, int(v * 6)) + 1])), v * 6 - min(5, int(v * 6)))
    slab(b, lambda u, v: ((u - .5) * .019, along_(v).y, along_(v).z), 1, 6, mat, .0022)


coats = r.part("coats", solid=True, touch=dict(sounds=["cloth_1", "cloth_2", "zip_0"], volume=.45))
cx = -1.98
w = W(coats, 5, cx + 2.9)
timber(w, (-.5, 1.745, .014), (.5, 1.725, .014), .115, .028, "timber", up=UP, bevel=.009)
PEGS = [(-.37 + i * .2467, 1.735 - .02 * (-.37 + i * .2467)) for i in range(4)]
for x, y in PEGS:
    w.box((.026, .072, .005), (x, y, .030), "brass_dull", bevel=.0022)
    for q in (-.027, .027):
        blob(w, (x, y + q, .032), .0035, "brass_dull", 8, rot=(90, 0, 0))
    w.curve([(x, y + .004, .030), (x, y + .004, .058), (x, y + .020, .082), (x, y + .044, .088)], [.0065, .005, .0045, .005], "brass_dull", 6, 1)
    w.ball(.0085, (x, y + .047, .088), "brass_dull", seg=8)
    w.curve([(x, y - .016, .030), (x, y - .026, .046), (x, y - .018, .060), (x, y - .006, .062)], [.005, .0045, .004, .0045], "brass_dull", 5, 1)
    w.ball(.006, (x, y - .005, .062), "brass_dull", seg=8)
px, py = PEGS[0]
CO = [(1.655, .060, .038, .098), (1.62, .115, .052, .108), (1.575, .182, .066, .114), (1.50, .212, .078, .120), (1.38, .216, .084, .124), (1.2, .222, .090, .128), (1.0, .238, .098, .134), (.85, .256, .106, .140), (.72, .276, .114, .146)]


def coat(a, v):
    """The body of the raincoat: a is the angle round it, 90 degrees in front; v runs from the collar to the hem."""
    k = min(len(CO) - 1.001, v * (len(CO) - 1))
    i, q = int(k), k - int(k)
    y, wide, thick, z = (m + (n - m) * q for m, n in zip(CO[i], CO[i + 1]))
    fold = 1 + .17 * v ** 1.2 * math.sin(a * 7 + 1.5 * v) * abs(math.cos(a)) ** .6 + .03 * v * math.sin(a * 15)
    return px + math.cos(a) * wide * fold, y - .012 * v * math.sin(a * 4), max(.046, z + math.sin(a) * thick * fold)


coat_in = w.m.inverted()


def creased(co):
    """Dark down in the folds, rubbed pale along the tops of them, and dirtier towards the hem."""
    q = coat_in @ co
    v = max(0, min(1, (1.655 - q.y) / .935))
    a = math.atan2(q.z - .125, (q.x - px) * .45)
    k = 1 + (.10 + .42 * v) * math.sin(a * 7 + 1.5 * v) * abs(math.cos(a)) ** .6 - .16 * max(0, v - .75) * 4
    return k, k * (.97 + .03 * k), k * .94


w.sheet(lambda u, v: coat(-2 * math.pi * u, 1 - (1 - v) ** .85), 36, 10, "oilskin", colour=creased)
# A second layer over the shoulders, that the rain runs off, and its two rows of stitching.
yoke = lambda a, v, lift=.007: (lambda q: (q[0] + math.cos(a) * lift, q[1], q[2] + max(0, math.sin(a)) * lift))(coat(a, .04 + v * (.335 + .030 * math.sin(a) ** 6)))
slab(w, lambda u, v: yoke(-.10 + (math.pi + .20) * (1 - u), 1 - v, .007 + .004 * v), 16, 3, "oilskin", .0035, rim="v", colour=(1.10, 1.08, 1.0))
w.tube([yoke(-.05 + (math.pi + .10) * i / 16, .955, .0115) for i in range(17)], .0011, "gum", seg=3, caps=False)
hem = [coat(-2 * math.pi * i / 36, 1) for i in range(37)]
w.tube(hem, .004, "oilskin", seg=4)
for s in (-1, 1):
    arm = [(px + s * .115, 1.560, .112), (px + s * .215, 1.505, .120), (px + s * .262, 1.36, .126), (px + s * .284, 1.18, .134), (px + s * .286, 1.02, .152), (px + s * .276, .925, .166)]
    w.curve(arm, [.030, .062, .060, .055, .052, .054], "oilskin", 10, 1, caps=False)
    hoop(In(w, arm[-1], (-7, 0, s * 4)), .055, .055, .004, .005, "oilskin", e=1, n=14)
    hoop(In(w, arm[-1], (-7, 0, s * 4)), .055, .055, .040, .003, "oilskin", e=1, n=14)
    # A pocket flap, stitched on just above where a hand would be.
    fl = lambda u, v, lift: (lambda q: (q[0], q[1], q[2] + lift))(coat(math.pi / 2 - s * (.42 + .62 * (u if s < 0 else 1 - u)) , .66 + .085 * v))
    slab(w, lambda u, v: fl(1 - u, 1 - v, .007), 6, 1, "oilskin", .008)
# It hangs by the hood.
HOOD = ((1.625, .085, .046, .100), (1.660, .097, .057, .105), (1.695, .103, .061, .107), (1.730, .103, .062, .107), (1.765, .093, .057, .103), (1.795, .070, .045, .097), (1.813, .042, .028, .092), (1.822, .012, .010, .090))


def hood(u, v, off=0):
    """Round the back of it, from one side of the face to the other."""
    k = min(len(HOOD) - 1.001, v * (len(HOOD) - 1))
    y, a_, b_, z = (m + (n - m) * (k - int(k)) for m, n in zip(HOOD[int(k)], HOOD[int(k) + 1]))
    open_ = 1.02 * max(0, 1 - ((y - 1.716) / .074) ** 2) ** .5
    q = math.pi / 2 + open_ + (math.tau - 2 * open_) * u
    slump = 1 + .035 * math.sin(q * 5 + y * 60)
    return px + math.cos(q) * (a_ - off) * slump, y, max(.034 + off, z + math.sin(q) * (b_ - off) * slump)


w.sheet(hood, 16, 8, "oilskin", colour=lambda co: (lambda k: (k, k, k * .95))(.92 + .16 * math.sin((coat_in @ co).y * 70)))
w.sheet(lambda u, v: hood(1 - u, v, .004), 12, 6, "oilskin", colour=(.30, .25, .30))  # its lining
rim_ = [hood(0, i / 14) for i in range(1, 13)]
w.tube(rim_ + [hood(1, i / 14) for i in range(12, 0, -1)] + rim_[:1], .0052, "oilskin", seg=5, colour=(1.12, 1.1, 1), _smooth=True)
for s in (-1, 1):  # what it is drawn tight with
    w.tube([(px + s * .030, 1.648, .163), (px + s * .036, 1.615, .172), (px + s * .034, 1.560, .186), (px + s * .038, 1.520, .194)], .0021, "linen_drape", seg=4)
    w.lathe([(.0030, -.012), (.0048, -.008), (.0040, .008), (.0020, .012)], (px + s * .038, 1.512, .195), "turned", 7)
strip = lambda u, v, lift: (lambda q: (px + (.5 - u) * .05, q[1], q[2] + lift))(coat(math.pi / 2, .10 + .88 * v))
slab(w, lambda u, v: strip(u, 1 - v, .006), 2, 12, "oilskin", .008)
for i in range(5):
    x, y, z = strip(.5, .07 + .2 * i, .006)
    w.lathe([(.010, 0), (.010, .003), (.0065, .0042), (0, .003)], (x, y, z), "gum", 10, rot=(90, 0, 0), caps=False)
# The scarf, over the third.
qx, qy = PEGS[2]
for s, drop in ((-1, .74), (1, .55)):
    bands = 6
    for i in range(bands):
        a, b = drop * i / bands, drop * (i + 1) / bands
        tail = lambda u, v: (lambda d: (qx + s * (.012 + .045 * min(1, d * 4)) + (.5 - u) * (.05 + .055 * min(1, d * 5)), qy + .030 - .028 * abs(2 * u - 1) ** 2 * max(0, 1 - d * 9) - d, .070 + .018 * s + .010 * math.sin(u * 9 + d * 7) - .02 * min(1, d * 3) * (1 if s < 0 else .2)))(b + (a - b) * v)
        slab(w, tail, 4, 2, "quilt", .008, rim="u" if i < bands - 1 else "uv", colour=("#7d3f42", "#7d3f42", "#e7dcc3")[i % 3])
    for i in range(9):
        x, y, z = (lambda u, d: (qx + s * .057 + (.5 - u) * .105, qy + .030 - d, .070 + .018 * s + .010 * math.sin(u * 9 + d * 7) - .02 * (1 if s < 0 else .2)))(.04 + .92 * i / 8, drop)
        w.tube([(x, y + .006, z), (x + .002 * math.sin(i * 5), y - .025, z + .001), (x + .003 * math.sin(i * 3), y - .052, z)], [.0042, .003, .0036], "quilt", seg=3, colour="#7d3f42")
slab(w, lambda u, v: (qx + (v - .5) * .07, qy + .012 + .024 * math.sin(math.pi * v) ** .5 + .004 * math.cos(u * 9), .052 + .052 * u), 5, 8, "quilt", .009, colour="#7d3f42")
# A rain hat, over the fourth.
hx, hy = PEGS[3]
hat = In(w, (hx, hy - .035, .036), (72, 0, 5))
hat.lathe([(.150, -.008), (.152, -.002), (.112, .016), (.098, .024), (.094, .050), (.086, .088), (.066, .110), (.03, .118), (0, .119)], (0, 0, 0), "oilskin", 24, caps=False, wobble=.03)
hoop(hat, .0985, .0985, .030, .0045, "gum", e=1, n=18)
for x, z, y in ((.02, .175, -14), (.17, .165, 7)):
    boot(coats, (cx + x, 0, z), y, side=1 if x > .1 else -1)

# It lies on two of its ribs and the crook of its handle.
crook = [(0, .185, 0), (0, .10, 0), (.0, .040, 0), (.014, .010, 0), (.045, .0, 0), (.074, .014, 0), (.082, .045, 0)]
rim = (.565 * math.cos(math.pi / 8), .735)
low = lambda a: min(x * math.sin(a) + y * math.cos(a) for x, y, _ in crook) - .012
lean = min((abs(rim[0] * math.sin(a) + rim[1] * math.cos(a) - .009 - low(a)), a) for a in (-math.radians(40 + i / 10) for i in range(400)))[1]
u_ = r.part("umbrella", (1.56, -low(lean), .74), (0, 0, math.degrees(lean)), grab=dict(name="Umbrella", mass=.5, upright=True, tags_out=["Shield"]), touch=dict(sounds=["cloth_0"], volume=.4), turned=True)
u_.tube([(0, .10, 0), (0, 1.045, 0)], .0055, "iron", seg=10)
u_.curve(crook, [.0095, .0115, .012, .012, .012, .012, .0115], "turned", seg=12, steps=3)
u_.lathe([(.0115, .178), (.013, .182), (.013, .196), (.008, .202)], (0, 0, 0), "brass_dull", 16)


def canopy(a, v):
    """a round it, v from the top to the edge: straight from rib to rib, and cut in a little along the edge."""
    off = (a - math.pi / 8) % (math.pi / 4) - math.pi / 8
    q = .565 * v * math.cos(math.pi / 8) / math.cos(off) * (1 - .05 * v ** 4 * (1 - (off * 8 / math.pi) ** 2))
    return q * math.cos(a), 1.02 - .285 * v ** 2.1, q * math.sin(a)


for i in range(8):
    u_.sheet(lambda u, v: canopy(math.pi / 8 - (i + u) * math.pi / 4, max(.02, v)), 4, 7, "umbrella")
u_.lathe([(.022, 1.016), (.018, 1.024), (.007, 1.030), (.006, 1.062), (0, 1.066)], (0, 0, 0), "ink", 16, caps=False)
u_.lathe([(.013, .985), (.015, .988), (.015, 1.0), (.010, 1.006)], (0, 0, 0), "ink", 14)
u_.lathe([(.007, .735), (.015, .738), (.015, .750), (.009, .755), (.009, .785), (.007, .787)], (0, 0, 0), "ink", 14)
for i in range(8):
    a = math.pi / 8 + i * math.pi / 4
    rib = [canopy(a, v) for v in (.03, .2, .4, .6, .8, 1)]
    u_.tube([(x, y - .005, z) for x, y, z in rib], .0021, "iron", seg=5)
    x, y, z = canopy(a, .5)
    u_.tube([(math.cos(a) * .013, .745, math.sin(a) * .013), (x, y - .007, z)], .0021, "iron", seg=5)
    x, y, z = rib[-1]
    u_.ball(.005, (x * 1.004, y - .003, z * 1.004), "ink", seg=8)

# -- the porch ---------------------------------------------------------------------------------------------------

out_x = lambda z: 2.7 + .1818 * min(z, 4.4) + .183  # the outside of the house
floor_y = lambda x: -.022 - .011 * (x - 2.9)  # so that water runs off
roof = lambda x, z: 2.97 - .10 * (x - 3) + .012 * z
under = lambda x, z: roof(x, z) - .187  # where a hook goes into a rafter
deck = r.part("porch", solid=True)
film = r.part("porch_wet", loose=True)  # the outer half of it is under water, a hair deep; how far in depends on the board
z = .115
while z < 5.13:
    wd = .146
    x0, x1 = out_x(z) - .06, 7.86 + wood.uniform(-.012, .012)
    cut = [x0, x1] if wood.random() < .35 else [x0, wood.choice((4.55, 5.55, 6.55)), x1]
    soaked = 6.0 + .9 * noise.noise(Vector((z * .8, 4.1, 0))) + laid.uniform(-.28, .28) - 1.3 * max(0, abs(z - 2.65) - 1.75)
    dull = laid.uniform(.82, 1)
    damp = lambda co: (lambda k: (dull * (1 - .55 * k), dull * (1 - .52 * k), dull * (1 - .47 * k)))(max(0, min(1, (co.x - soaked) / .35 + .5)))
    for a, b in zip(cut, cut[1:]):
        dy = wood.uniform(-.002, .002)
        timber(deck, (a + .002, floor_y(a) - .016 + dy, z), (b - .002, floor_y(b) - .016 + dy, z + wood.uniform(-.003, .003)), wd, .034, "wet_deck", bevel=.006, ends=False, colour=damp, cuts=[0, *(q for q in (soaked - .22 - a, soaked + .22 - a) if .08 < q < b - a - .08), b - a - .004], shut=(True, b < 7.7))
        if b > 7.7:  # sawn off; from the pond one sees the ends
            ye = floor_y(b) - .016 + dy
            deck.mesh([(b - .002, ye - .017, z - wd / 2), (b - .002, ye - .017, z + wd / 2), (b - .002, ye + .0165, z + wd / 2), (b - .002, ye + .0165, z - wd / 2)], [(3, 2, 1, 0)], "wet_deck", closed=False, colour=(.55, .52, .48))
        if b > soaked + .2:
            c = max(a, soaked)
            c, tip = (c + .12, .05) if c > a else (c, 0)
            ys = lambda x: floor_y(x) + dy + .0032
            tip *= laid.uniform(.4, 1.4)
            wetter = lambda co: max(0, min(1, (co.x - soaked + .10) / .55)) * max(.12, min(1, .62 + 1.5 * noise.noise(Vector((co.x * 1.1, 2.2, co.z * 2.4))))) * (1 if abs(co.z - z) < .05 else .55)
            nx = max(2, round((b - c) / .28))
            film.sheet(lambda u, v: (lambda x_: (x_, ys(x_), z + .067 * (2 * v - 1)))(b - .004 + (c + tip - b + .004) * (1 - u)), nx, 2, "soaked", sway=wetter)
        for x in (3.55, 4.55, 5.55, 6.55, 7.55):
            if a - .06 < x < b + .06:
                xx = min(max(x, a + .03), b - .03)
                for s in (-.045, .045):
                    deck.lathe([(.0055, 0), (0, .0014)], (xx, floor_y(xx) + dy + .0004, z + s), "iron", 4, caps=False)
    z += .154
for x in (3.55, 4.55, 5.55, 6.55, 7.55):
    timber(deck, (x, floor_y(x) - .108, .07), (x, floor_y(x) - .108, 5.13 if x > 3.6 else 4.0), .06, .15, "timber", bevel=.008, ends=False)
timber(deck, (7.84, floor_y(7.84) - .112, .03), (7.84, floor_y(7.84) - .112, 5.17), .035, .16, "timber", bevel=.008, ends=False)
for z in (.045, 5.155):
    timber(deck, (out_x(z) - .02, floor_y(2.9) - .112, z), (7.84, floor_y(7.84) - .112, z), .035, .16, "timber", bevel=.008, ends=False)


def tin_sheet(z0, z1, k):
    """One sheet of corrugated tin, lapping over the one before."""
    n = round((z1 - z0) / .1125) * 5
    down = .012 * math.sin(k * 5)

    def skin(u, v):
        z = z0 + (z1 - z0) * v
        x = (lambda a, b: a + (b - a) * u)(8.0 + down, out_x(z) - .06)
        return x, roof(x, z) + .013 * math.sin((z - z0) / .1125 * 2 * math.pi) + .0045 * (k % 2) + .003, z
    slab(tin, skin, 1, n, "tin", .0025)


tin = r.part("tin_roof")
for k in range(6):
    tin_sheet(-.12 + k * .9, -.12 + k * .9 + 1.0125, k)
posts = r.part("porch_posts", solid=True)
RAFTERS = (.2, 1.4, 2.25, 3.2, 4.2, 5.05)
for z in RAFTERS:
    timber(posts, (out_x(z) - .03, under(out_x(z), z) + .065, z), (7.93, under(7.93, z) + .065, z), .07, .13, "timber", bevel=.010)
for x in (3.78, 5.0, 6.25, 7.5):
    timber(posts, (x, roof(x, -.1) - .034, -.1), (x, roof(x, 5.33) - .034, 5.33), .06, .046, "timber", bevel=.005)
    for z in (.105, .915, 1.815, 2.715, 3.615, 4.515, 5.055):
        z = round((z + .12) / .1125 - .25) * .1125 - .12 + .0281
        blob(tin, (x, roof(x, z) + .0165, z), .010, "zinc", 5)
for z0, z1 in ((.05, 4.42),):
    timber(posts, (out_x(z0) + .012, under(out_x(z0), z0) + .05, z0), (out_x(z1) + .012, under(out_x(z1), z1) + .05, z1), .05, .17, "timber", bevel=.008, ends=False)
PX = 7.5
WY = -.62
def low(x, z):
    """The garden, with a hollow in it for the pond."""
    e = math.hypot((x - 10.3) / 2.55, (z - 2.6) / 2.1)
    lie = -.53 + .10 * flora.bumps(x, z, .35, 3) * min(1, max(0, e - 1) * 1.5) + .09 * max(0, math.hypot(x - 8, z - 3) - 7) * min(1, max(0, (x - 4) / 3 if -2 < z < 9.5 else 1))
    lie += .0042 * max(0, math.hypot(x - 8, z - 3) - 17) ** 2  # and up into the wood
    t = min(1, max(0, (e - .72) / .36))
    return lie * t * t * (3 - 2 * t) + (WY - .32) * (1 - t * t * (3 - 2 * t))


for z in (.2, 2.65, 5.05):
    timber(posts, (PX, low(PX, z) - .02, z), (PX, under(PX, z) - .125, z), .115, .115, "timber", up=(1, 0, 0), bevel=.012)
    posts.box((.34, .3, .34), (PX, low(PX, z) - .08, z), "wet_stone", (0, 8 + z * 9, 0), bevel=.03, taper=.85)
    posts.box((.15, .07, .15), (PX, floor_y(PX) + .034, z), "timber", bevel=.012)
timber(posts, (PX, under(PX, .02) - .064, .02), (PX, under(PX, 5.25) - .064, 5.25), .10, .13, "timber", bevel=.012)
for z, s in ((.2, 1), (2.65, -1), (2.65, 1), (5.05, -1)):
    y = under(PX, z) - .125
    posts.curve([(PX, y - .40, z + s * .05), (PX, y - .19, z + s * .115), (PX, y + .0, z + s * .33)], [.030, .034, .030], "turned", seg=8, steps=3)
rail = r.part("porch_rail")
GATE = .94, 1.92  # a way out to the pond, for when it will bear
for z in GATE:
    timber(posts, (PX, floor_y(PX) - .02, z), (PX, .985, z), .115, .115, "timber", up=(1, 0, 0), bevel=.012)
    posts.box((.15, .026, .15), (PX, .995, z), "timber", bevel=.008)
for z0, z1 in ((.2, GATE[0]), (GATE[1], 2.65), (2.65, 5.05)):
    timber(posts, (PX, .905, z0 + .04), (PX, .905, z1 - .04), .12, .035, "wet_timber", bevel=.010)
    timber(posts, (PX, .862, z0 + .05), (PX, .862, z1 - .05), .045, .055, "timber", ends=False)
    timber(posts, (PX, .045, z0 + .05), (PX, .045, z1 - .05), .055, .05, "timber", ends=False)
    n = round((z1 - z0 - .115) / .15)
    for i in range(1, n):
        z = z0 + .0575 + (z1 - z0 - .115) * i / n
        timber(rail, (PX, .06, z), (PX, .845, z), .034, .034, "wet_timber", up=(1, 0, 0), bevel=.005, ends=False)
for z in (.2, 5.05):
    x0 = 3.0 if z < 1 else 3.92
    timber(posts, (x0, .905, z), (PX - .04, .905, z), .12, .035, "timber", bevel=.010)
    timber(posts, (x0, .862, z), (PX - .05, .862, z), .045, .055, "timber", ends=False)
    timber(posts, (x0, .045, z), (PX - .05, .045, z), .055, .05, "timber", ends=False)
    timber(posts, (x0 + .03, floor_y(3) - .02, z), (x0 + .03, .89, z), .08, .08, "timber", up=(1, 0, 0), bevel=.010)
    n = round((PX - x0 - .13) / .15)
    for i in range(1, n):
        x = x0 + .07 + (PX - .0575 - x0 - .07) * i / n
        timber(rail, (x, .06, z), (x, .845, z), .034, .034, "timber", up=(0, 0, 1), bevel=.005, ends=False)
r.collider((.15, 3, 1.1), (7.6, 1.2, .45))
r.collider((.15, 3, 3.44), (7.6, 1.2, 3.58))
r.collider((4.8, 3, .15), (5.3, 1.2, .1))
r.collider((4.8, 3, .15), (5.3, 1.2, 5.2))

# The gutter runs to one end, and what is in it goes down a chain of copper cups into a hollowed stone.
gut = r.part("gutter")
GX, GR = 8.045, .062
gy = lambda z: roof(8, 0) - .045 - .012 * z
slab(gut, lambda u, v: (GX + GR * math.cos(math.pi + math.pi * u), gy(-.15 + 5.55 * v) + GR * math.sin(math.pi + math.pi * u), -.15 + 5.55 * v), 14, 1, "zinc", .003)
for z in (-.15, 5.4):
    half = [(GR * math.cos(math.pi + math.pi * i / 14), GR * math.sin(math.pi + math.pi * i / 14)) for i in range(15)]
    gut.plate(half, .004, (GX, gy(z) + .001, z - .002), "zinc")
for s in (-1, 1):
    gut.tube([(GX + s * (GR + .001), gy(-.15) + .001, -.15), (GX + s * (GR + .001), gy(5.4) + .001, 5.4)], .005, "zinc", seg=8)
under_ = lambda z, a, out: (GX + (GR + out) * math.cos(math.radians(a)), gy(z) + (GR + out) * math.sin(math.radians(a)))
for z in RAFTERS:  # a strap from the end of each rafter, under it and hooked over the bead
    line = [(7.933, gy(z) - .014), (7.933, gy(z) - .050), (7.946, gy(z) - .062), *(under_(z, a, .0055) for a in range(228, 361, 22)), (GX + GR + .008, gy(z) + .005), (GX + GR + .002, gy(z) + .009)]
    on_ = lambda q: (lambda i: tuple(a + (b - a) * (q - i) for a, b in zip(line[i], line[i + 1])))(min(int(q), len(line) - 2))
    slab(gut, lambda u, v: (*on_((1 - u) * (len(line) - 1)), z + .012 * (2 * v - 1)), len(line) - 1, 1, "iron", .0028)
for z in (1.62, 3.71):  # three lengths of it, and a collar where each meets the next. Those are the places that leak
    slab(gut, lambda u, v: (*under_(z, 180 + 180 * u, .0085 if 0 < round(v * 5) < 5 and round(v * 5) not in (2, 3) else .0062), z + .046 * (2 * v - 1)), 10, 5, "zinc", .003, rim="v")
    for s in (-1, 1):
        gut.box((.016, .012, .088), (GX + s * (GR + .005), gy(z) + .004, z), "zinc", bevel=.003)
for z, s in ((-.15, -1), (5.4, 1)):
    gut.tube([(*under_(z, a, .002), z - s * .002) for a in range(180, 361, 20)], .0042, "zinc", seg=5)
cz = 5.0
gut.lathe([(.018, -.082), (.0205, -.080), (.0205, -.030), (.026, -.018), (.046, -.004), (.052, .012)], (GX, gy(cz) - GR + .002, cz), "zinc", 18, caps=False)
chain = r.part("rain_chain", (GX, gy(cz) - GR, cz), swing=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.3, stiffness=14, limit=10))
y, n, base = -.02, 13, low(GX, cz) + .22 - (gy(cz) - GR)
step = (base - y) / n
chain.tube([(-.022, y - .01, 0), (.022, y - .01, 0)], .0025, "iron", seg=6)
def lily(y0, turn, seg=16):
    """One cup, 9 cm wide: a flower of eight petals that runs out at the bottom."""
    prof = [(.0115, -.066), (.0150, -.057), (.0330, -.021), (.0465, 0)]

    def side(out):
        def skin(u, v):
            q, yy = prof[round(v * (len(prof) - 1))]
            a, petal = math.tau * u + turn, abs(math.sin(math.tau * 4 * u))
            return math.cos(a) * (q * (1 + .07 * petal * v ** 2) - out), y0 + yy + .007 * petal * v ** 3, math.sin(a) * (q * (1 + .07 * petal * v ** 2) - out)
        return skin
    chain.sheet(lambda u, v: side(0)(u, v), seg, 3, "copper")
    chain.sheet(lambda u, v: side(.0016 if .1 < v < .9 else 0)(1 - u, v), seg, 3, "copper")  # its lining, which meets it at the lip


for i in range(n):  # thirteen of them. Each hangs by a bow over its mouth from a long link through the one above
    y0, a = y + step * i - .062, i * 1.2
    c, s = math.cos(a), math.sin(a)
    chain.tube([(c * .0455 * q, y0 + h_, s * .0455 * q) for q, h_ in ((1, .002), (.86, .026), (.36, .043), (-.36, .043), (-.86, .026), (-1, .002))], .0018, "copper", seg=4)
    top_l, low_l = (y0 + .040, y0 - .006 - step - .062 + .012) if i else (y0 + .040, y0 + .060)
    ring(chain, (0, (top_l + low_l) / 2, 0), (.0065 * -s, 0, .0065 * c), (0, (low_l - top_l) / 2, 0), .0017, "copper", 10, 4)
    lily(y0, a)
    # The water keeps hold of the metal all the way down: brimful, and a rope of it from each to the next.
    chain.lathe([(.0405, y0 - .008), (0, y0 - .0065)], (0, 0, 0), "rainwater", 10, caps=False)
    foot_ = y0 + step - .006 if i < n - 1 else base - .045
    chain.tube([(.0035 * math.sin(3 * k + a), y0 - .060 + (foot_ - y0 + .060) * k / 4, .0035 * math.cos(2.3 * k + a)) for k in range(5)], [.0095, .0046, .0040, .0044, .0060], "rainwater", seg=5, caps=False, _smooth=True)
stone = r.part("rain_bowl")
gyy = low(GX, cz)
SPILL = math.atan2(-.774, .633)  # it is lower on the side towards the pond, and runs over there
BOWL = [(.19, -.14), (.255, -.06), (.290, .03), (.285, .11), (.262, .165), (.232, .188), (.198, .194), (.180, .186), (.160, .160), (.120, .125), (.060, .108), (0, .104)]


def hollowed(u, v):
    """A field stone with its top taken off and a basin cut in it."""
    a, (q, y_) = math.tau * u, BOWL[round(v * (len(BOWL) - 1))]
    outside = max(0, min(1, (q - .19) / .07)) if v < .5 else 0
    lump = 1 + outside * (.30 * noise.noise(Vector((math.cos(a) * 1.1, y_ * 2.2 + 4, math.sin(a) * 1.1))) + .10 * noise.noise(Vector((math.cos(a) * 3, y_ * 9, math.sin(a) * 3))))
    turn = (a - SPILL + math.pi) % math.tau - math.pi
    if y_ > .14:
        y_ -= (y_ - .14) * .62 * math.exp(-(turn / .20) ** 2)
        y_ += .010 * noise.noise(Vector((math.cos(a) * 2.2, 9, math.sin(a) * 2.2)))
    return GX + math.cos(a) * q * lump, gyy + y_, cz + math.sin(a) * q * lump


def mossed(co):
    """Black inside, where it is always under water; green on the shoulders that the drops keep wet."""
    q, y_ = math.hypot(co.x - GX, co.z - cz), co.y - gyy
    if q < .175:
        return "#4c5552"
    green = max(0, min(1, .15 + 1.9 * noise.noise(co * 6.1) + (y_ - .02) * 3.2))
    return mix(mix("#7f8885", "#b9beb6", .5 + noise.noise(co * 3)), "#66803a", green * (0 if y_ < -.03 else 1))


stone.sheet(hollowed, 40, len(BOWL) - 1, "wet_stone", colour=mossed)
over_side = [(.150, .1735), (.200, .1720), (.236, .1640), (.268, .1350), (.292, .0850), (.300, .0250), (.312, -.012)]
stone.sheet(lambda u, v: (lambda q, y_, w_: (GX + math.cos(SPILL) * q - math.sin(SPILL) * w_, gyy + y_, cz + math.sin(SPILL) * q + math.cos(SPILL) * w_))(*over_side[round(v * 6)], (.5 - u) * (.075 - .030 * v + .012 * math.sin(v * 9))), 3, 6, "rainwater")
r.part("bowl_water", (GX, gyy + .172, cz), water=dict(rain=5, sounds=["drip_0", "drip_1", "drip_2"], volume=.5, deep=.08), loose=True).lathe([(.162, 0), (0, .001)], (0, 0, 0), "puddle", 28, caps=False)
r.spot("bits", (GX, (gyy + gy(cz)) / 2 + .1, cz), of="rain", size=[.05, gy(cz) - gyy - .3, .05], rate=14)

SW = (5.35, under(5.35, 4.2), 4.2)
bench = r.part("porch_swing", SW, swing=dict(sounds=["creak_0", "creak_1"], volume=.35, stiffness=9, damping=.5, push=9, limit=10, size=[1.5, .5, .6], at_local=[0, -2.1, 0]))
SE = -(SW[1] - .435)  # the top of the seat, seen from the hooks
AX = .69
for s in (-1, 1):
    x = s * AX
    top_y = under(SW[0] + x, 4.2) - SW[1]
    bench.lathe([(.006, .03), (.006, -.004), (.013, -.005), (.013, -.008), (.004, -.012)][::-1], (x, top_y, 0), "iron", 12, caps=False)
    ring(bench, (x, top_y - .026, 0), (0, 0, .015), (0, .016, 0), .0045, "iron", 18, 7)
    j = SE + .98
    ring(bench, (x, top_y - .054, 0), (.012, 0, 0), (0, .018, 0), .0042, "iron", 16, 7)
    rope(bench, (x, top_y - .066, 0), (x, j + .03, 0), .011, "rope", .26)
    for y in (top_y - .082, j + .046):
        bench.lathe([(.013, -.018), (.0155, -.014), (.0155, .014), (.013, .018)], (x, y, 0), "rope", 12)
    ring(bench, (x, j, 0), (0, 0, .022), (0, .022, 0), .005, "iron", 20, 7)
    for z0 in (-.235, .285):
        foot = (x, SE - .055, z0)
        rope(bench, (x, j - .022, .012 * (1 if z0 > 0 else -1)), foot, .0095, "rope", .26)
        bench.lathe([(.006, -.034), (.0165, -.030), (.0175, -.012), (.0135, 0)], (x, SE - .055, z0), "rope", 12)
    # The end frame: a bearer under the seat, a leaning post behind, a short one in front, and the arm.
    timber(bench, (x, SE - .045, -.275), (x, SE - .045, .325), .05, .05, "timber", bevel=.008)
    ix = s * (AX - .046)
    timber(bench, (ix, SE - .075, .205), (ix, SE + .545, .335), .042, .050, "timber", up=(0, 0, 1), bevel=.007)
    timber(bench, (ix, SE - .075, -.185), (ix, SE + .225, -.195), .042, .045, "timber", up=(0, 0, 1), bevel=.007)
    timber(bench, (ix, SE + .236, -.275), (ix, SE + .244, .285), .066, .026, "timber", bevel=.010)
timber(bench, (0, SE - .045, -.22), (0, SE - .045, .22), .045, .045, "timber", bevel=.007)
timber(bench, (0, SE - .06, .208), (0, SE + .50, .327), .045, .050, "timber", up=(0, 0, 1), bevel=.007)
for z in (-.18, .19):
    timber(bench, (-AX + .02, SE - .044, z), (AX - .02, SE - .044, z), .036, .046, "timber", bevel=.007)
for i in range(6):
    z = -.245 + .083 * i
    y = SE - .0125 - .009 * math.sin(math.pi * i / 5)
    w_ = AX - .068 if i in (1, 5) else AX + .012
    timber(bench, (-w_, y, z), (w_, y, z), .076, .023, "swing_paint", up=(0, 1, .10 * (2.5 - i) / 2.5 * -1), bevel=.006)
for i in range(4):
    y = .13 + .115 * i
    z = .205 + (.335 - .205) * (y + .075) / .62 - .035
    timber(bench, (-AX + .062, SE + y, z), (AX - .062, SE + y, z), .083 if i < 3 else .10, .020, "swing_paint", up=(0, .21, -1), bevel=.006)
pillow(In(bench, (.42, 0, 0), (0, 180, 0)), (0, 0, 0), (-14, 12, 7), .38, .36, .14, "quilt", "#c78a3b", "#8a5a20", floor=SE - .010, back=(SE + .24, -.215))
# A blanket over the back of it, because it gets cold out here before anybody wants to go in.
def wrap_(u, v):
    """Thrown over it, not hung there: one end lower than the other, and folds that start at the rail and open downwards."""
    q, x = v * (.885 + .035 * math.sin(u * 4.2 + .6)), -.565 + .53 * u
    y0, z0 = SE + .555, .322
    down = abs(q - .40)
    fold = min(1, down * 3.2) * (.013 * math.sin(u * 19 + 1.3 * math.sin(q * 3)) + .007 * math.sin(u * 37 + q * 5 + 2)) + .004 * noise.noise(Vector((u * 9, q * 9, 3)))
    x += .020 * math.sin(q * 4.4) - .030 * (u - .5) * min(1, down * 2.2)
    if q < .36:  # behind
        return x, y0 - .36 + q, z0 + .038 + fold - .10 * (.36 - q) * .5
    a = min(1, (q - .36) / .085)
    y, z = y0 + .019 * math.sin(a * math.pi), z0 + .038 * math.cos(a * math.pi)
    d = max(0, q - .445)
    return x, y - d, z - d * .21 - .021 - fold * min(1, d * 9) * .75


WOOL = {"b": "#48647a", "c": "#d8cbb0", "r": "#8a3f3a", "d": "#2e4354"}
WEFT = "bbbbbbbbbbbdbbbbcrrcbbbdbbbcrrrrcbbd"
k_ = 0
while k_ < len(WEFT):  # a stripe at a time, each as many rows as it is wide
    n = next((i for i in range(k_, len(WEFT)) if WEFT[i] != WEFT[k_]), len(WEFT)) - k_
    slab(bench, lambda u, v: wrap_(u, (k_ + n * v) / len(WEFT)), 16, max(1, round(n / 1.6)), "quilt", .008, rim="uv" if k_ == 0 or k_ + n == len(WEFT) else "u", colour=WOOL[WEFT[k_]])
    k_ += n
for v, s in ((0, -1), (1, 1)):
    for i in range(18):
        x, y, z = wrap_((i + .5) / 18, v)
        z += .004 * (1 if s < 0 else -1)
        bench.tube([(x, y + .006, z), (x + .003 * math.sin(i * 5), y - .022, z + .002 * math.sin(i * 3)), (x + .006 * math.sin(i * 7), y - .052, z + .004 * math.sin(i * 2))], [.0046, .0028, .0040], "quilt", seg=3, colour=WOOL["bcd"[i % 3]])
for x in (-.32, .32):
    r.spot("seat", (SW[0] + x, SW[1] + SE + .03, SW[2] - .02), (0, 180, 0), name="porch_swing", on="porch_swing", text="Sit and swing")

LX = (4.2, under(4.2, 2.25), 2.25)
lan = r.part("porch_lantern", LX, swing=dict(sounds=["metal_0"], volume=.3, stiffness=22), lamp=dict(bulb="bulb_warm", light=dict(colour="#ffb163", power=5, reach=6, at=[0, -.4, 0])))
lan.lathe([(.006, .02), (.006, -.003), (.014, -.004), (.014, -.007), (.004, -.010)][::-1], (0, 0, 0), "iron", 12, caps=False)
lan.curve([(0, -.004, 0), (0, -.028, 0), (.013, -.045, 0), (0, -.060, 0), (-.014, -.047, 0), (-.013, -.034, 0)], .0032, "iron", seg=6, steps=3)
# A storm lantern: the oil below, the burner on it, a globe held in wire, and two pipes that carry air down the sides.
lan.curve([(-.082, -.245, 0), (-.088, -.16, 0), (-.05, -.085, 0), (0, -.0585, 0), (.05, -.085, 0), (.088, -.16, 0), (.082, -.245, 0)], .0024, "iron", seg=5, steps=2)
lan.lathe([(.050, -.565), (.074, -.560), (.079, -.548), (.079, -.512), (.072, -.498), (.040, -.486), (.036, -.470)], (0, 0, 0), "tin", 22)
lan.lathe([(.036, -.476), (.054, -.470), (.056, -.458), (.050, -.452), (.030, -.448), (.022, -.436), (.010, -.432)], (0, 0, 0), "brass_dull", 22)
lan.lathe([(.046, -.455), (.060, -.425), (.0655, -.385), (.060, -.340), (.044, -.305)], (0, 0, 0), "glass_clear", 24, caps=False)
lan.lathe([(.004, -.436), (.016, -.420), (.019, -.402), (.014, -.378), (.006, -.352), (0, -.336)], (0, 0, 0), "bulb_warm", 18, caps=False)
lan.lathe([(.040, -.312), (.052, -.306), (.052, -.292), (.036, -.286), (.034, -.262), (.050, -.254), (.053, -.244), (.050, -.236), (.030, -.224), (.028, -.206), (.040, -.200), (.041, -.192), (.024, -.182), (0, -.178)], (0, 0, 0), "tin", 18)
for s in (-1, 1):
    lan.curve([(s * .030, -.244, 0), (s * .068, -.246, 0), (s * .088, -.262, 0), (s * .091, -.32, 0), (s * .091, -.44, 0), (s * .088, -.49, 0), (s * .070, -.505, 0)], .0085, "tin", seg=7, steps=2)
    ring(lan, (s * .083, -.243, 0), (.006, 0, 0), (0, .006, 0), .0016, "iron", 8, 3)
for q in range(2):
    a = q * math.pi / 2 + math.pi / 4
    lan.curve([(math.cos(a) * k_, y, math.sin(a) * k_) for k_, y in ((-.052, -.455), (-.068, -.425), (-.0725, -.385), (-.066, -.340), (-.050, -.302))], .0017, "iron", seg=3, steps=2)
    lan.curve([(math.cos(a) * k_, y, math.sin(a) * k_) for k_, y in ((.052, -.455), (.068, -.425), (.0725, -.385), (.066, -.340), (.050, -.302))], .0017, "iron", seg=3, steps=2)
ring(lan, (0, -.385, 0), (.0735, 0, 0), (0, 0, .0735), .0017, "iron", 24, 3)
lan.lathe([(.012, 0), (.012, .008), (.009, .010), (0, .0105)], (.052, -.500, .030), "brass_dull", 14, (0, 0, 0))
r.light((4.2, 2.0, 2.2), "#ffb163", 4, 8, bulb=.15)

WC = (7.0, under(7.0, 1.4), 1.4)
chime = r.part("wind_chime", WC, swing=dict(sounds=["chime_0", "chime_1", "chime_2", "chime_3", "chime_4"], volume=.6, stiffness=16, damping=.7, push=26, limit=25, margin=.06))
chime.lathe([(.005, .02), (.005, -.003), (.011, -.004), (.011, -.006), (.003, -.009)][::-1], (0, 0, 0), "iron", 12, caps=False)
ring(chime, (0, -.020, 0), (.011, 0, 0), (0, .012, 0), .003, "iron", 12, 4)
ring(chime, (0, -.040, 0), (0, 0, .010), (0, .011, 0), .0025, "brass_dull", 12, 4)
chime.lathe([(0, -.212), (.070, -.212), (.076, -.207), (.076, -.200), (.071, -.194), (.030, -.190), (0, -.190)], (0, 0, 0), "turned", 24, caps=False)
for i in range(3):
    a = i * 2.094 + .3
    chime.tube([(0, -.050, 0), (math.cos(a) * .062, -.194, math.sin(a) * .062)], .0014, "rope", seg=5)
    chime.ball(.0035, (math.cos(a) * .062, -.192, math.sin(a) * .062), "rope", seg=8)
for i in range(6):
    a = i / 6 * 6.283
    n, x, z = .27 + .042 * i, math.sin(a) * .055, math.cos(a) * .055
    for s in (-1, 1):
        chime.tube([(x * .93, -.210, z * .93), (x + s * math.cos(a) * .0085, -.262, z - s * math.sin(a) * .0085)], .0011, "rope", seg=3)
    chime.lathe([(.0070, -.246 - n), (.0100, -.246 - n), (.0104, -.243 - n), (.0104, -.249), (.0100, -.246), (.0078, -.246), (.0074, -.262)], (x, 0, z), "copper", 10, caps=False)
    chime.lathe([(.0072, -.262), (0, -.2615)], (x, 0, z), "ink", 10, caps=False)
    chime.lathe([(0, -.2445 - n), (.0074, -.2450 - n)], (x, 0, z), "ink", 10, caps=False)
    chime.tube([(x - math.cos(a) * .0108, -.262, z + math.sin(a) * .0108), (x + math.cos(a) * .0108, -.262, z - math.sin(a) * .0108)], .0014, "brass_dull", seg=5)
chime.tube([(0, -.21, 0), (0, -.665, 0)], .0013, "rope", seg=5)
chime.lathe([(0, -.452), (.028, -.451), (.033, -.445), (.033, -.438), (.028, -.432), (0, -.431)], (0, 0, 0), "turned", 26, caps=False)
chime.prism([(0, .045), (.030, .012), (.034, -.018), (.022, -.045), (0, -.055), (-.022, -.045), (-.034, -.018), (-.030, .012)], .006, (0, -.70, -.003), "turned", (-90, 0, 0), bevel=.002)

# -- what is kept out here -------------------------------------------------------------------------------------------

# Next week's wood, against the rail where it stays dry.
wp = r.part("woodpile", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.4, cooldown=.4), lm=.5)
own_ = random.Random(21)
WX0, WX1, WZ = 3.82, 5.02, .455
fy = floor_y(4.4)
for z in (WZ - .11, WZ + .11):
    timber(wp, (WX0 - .06, fy + .024, z), (WX1 + .06, fy + .020, z), .045, .045, "timber", bevel=.004)
for x in (WX0 - .045, WX1 + .045):
    timber(wp, (x, fy + .03, WZ), (x, fy + .80, WZ), .05, .05, "timber", up=(1, 0, 0), bevel=.005)
# Each piece is let down where it lies lowest, turned the way it fits, as somebody would who has done it before.
BINS, high_at = 150, [fy + .0475] * 150
bin_x = lambda i: WX0 + (i + .5) * (WX1 - WX0) / BINS


def billet(kind):
    """The outline of a piece round the heart of the tree, and which of its sides are bark."""
    if kind == "round":
        rad = own_.uniform(.043, .058)
        return [(math.cos(a) * rad * own_.uniform(.96, 1.04), math.sin(a) * rad * own_.uniform(.96, 1.04)) for a in (math.tau * i / 11 for i in range(11))], [True] * 11
    wide, rad, n = {"half": (3.05, .072, 7), "quarter": (1.65, .100, 5), "sliver": (1.05, .112, 4)}[kind]
    rad *= own_.uniform(.88, 1.10)
    arc = [(math.cos(wide * (i / (n - 1) - .5)) * rad * own_.uniform(.97, 1.03), math.sin(wide * (i / (n - 1) - .5)) * rad) for i in range(n)]
    return [(own_.uniform(-.004, .006), own_.uniform(-.004, .004)), *arc], [False] + [True] * (n - 1) + [False]


def spans(o, x, turn_):
    """Its corners there and that way up, and the lowest and highest of it over every bin it covers."""
    c, s = math.cos(turn_), math.sin(turn_)
    pts = [(x + a * c - b_ * s, a * s + b_ * c) for a, b_ in o]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
    out = []
    for i in range(max(0, int((x0 - WX0) / (WX1 - WX0) * BINS) - 1), min(BINS, int((x1 - WX0) / (WX1 - WX0) * BINS) + 2)):
        if x0 - .003 <= bin_x(i) <= x1 + .003:
            ys = [p_[1] + (q[1] - p_[1]) * (bin_x(i) - p_[0]) / (q[0] - p_[0]) for p_, q in zip(pts, pts[1:] + pts[:1]) if (p_[0] - bin_x(i)) * (q[0] - bin_x(i)) <= 0 and abs(q[0] - p_[0]) > 1e-9]
            if ys:
                out.append((i, min(ys), max(ys)))
    return pts, x0, x1, out


def let_down(o):
    best = None
    for turn_ in (math.tau * k / 14 + own_.uniform(-.1, .1) for k in range(14)):
        for x in (WX0 + (k + own_.random()) * (WX1 - WX0) / 30 for k in range(30)):
            pts, x0, x1, over = spans(o, x, turn_)
            if x0 < WX0 or x1 > WX1 or not over:
                continue
            y_ = max(high_at[i] - lo_ for i, lo_, _ in over)
            waste = sum(y_ + lo_ - high_at[i] for i, lo_, _ in over) / len(over)
            cost = y_ + max(q[1] for q in pts) + 1.3 * waste + .09 * abs(x - (WX0 + WX1) / 2) ** 2
            if best is None or cost < best[0]:
                best = cost, y_, pts, over, x, turn_
    return best


kinds = ["round"] * 9 + ["half"] * 11 + ["quarter"] * 15 + ["sliver"] * 9
own_.shuffle(kinds)
kinds.sort(key=lambda k_: {"round": 1, "half": 0, "quarter": .6, "sliver": 1.1}[k_] + own_.uniform(0, 1.6))  # the big ones went down first, more or less
for kind in kinds:
    o, barked = billet(kind)
    _, y_, pts, over, hx_, turn_ = let_down(o)
    for i, _, up_ in over:
        high_at[i] = max(high_at[i], y_ + up_ + .0015)
    pts = [(a, b_ + y_) for a, b_ in pts]
    z0, z1 = WZ + own_.uniform(-.022, .022) - .165, WZ + own_.uniform(-.022, .022) + .165
    n, shade, drift = len(o), own_.uniform(.72, 1), own_.uniform(0, 3)
    face_ = [(pts[i][0], pts[i][1]) for i in range(n)]
    # The bark stands a little proud of the wood all round, so an end is a pale slice in a dark rim.
    mx, my = (hx_, y_) if kind == "round" else face_[0]
    inner = [(mx + (a - mx) * .93, my + (b_ - my) * .93) if barked[i] or barked[i - 1] else (a, b_) for i, (a, b_) in enumerate(face_)]
    for skin_, mat, tint in ((True, "bark", shade), (False, "log_end", shade * .90)):
        pick = [i for i in range(n) if barked[i] == skin_]
        if pick:
            # Split along the grain, so the years run the length of it: the picture of the end, pulled out sideways.
            reach_ = lambda co: ((math.atan2(co.x - hx_, co.y - y_) * .09 + drift, co.z + drift) if skin_ else (.5 + (.022 + math.hypot(co.x - hx_, co.y - y_)) / .26, .47 + .10 * (co.z - z0) + .02 * math.sin(drift * 9)))
            wp.mesh([(*q, z) for z in (z0, z1) for q in face_], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in pick], mat, closed=False, uv_all=reach_, colour=(tint, tint * .97, tint * .92))
            if skin_:
                for z, s in ((z0, -1), (z1, 1)):
                    wp.mesh([(*q, z) for q in face_ + inner], [(i, (i + 1) % n, n + (i + 1) % n, n + i)[::s] for i in pick], mat, closed=False, uv_all=reach_, colour=(tint * .62, tint * .55, tint * .47))
    for z, s in ((z0, -1), (z1, 1)):
        c_, s_ = math.cos(-turn_), math.sin(-turn_)
        heart = lambda co: (.5 + ((co.x - hx_) * c_ - (co.y - y_) * s_) / .26, .5 + ((co.x - hx_) * s_ + (co.y - y_) * c_) / .26)
        wp.mesh([(*q, z) for q in inner], [tuple(range(n))[::s]], "log_end", closed=False, uv_all=heart, colour=(shade, shade * .97, shade * .92))

dm = r.part("doormat")
m = W(dm, 0, 2.30, 0, -.66, (0, 2.5, 0))
# Coir, cut short, in a border of two plaited ropes of it. The middle has been trodden down and the ends have not.
MY = floor_y(3.6) + .0035


def trodden(x, z):
    e = math.hypot(x / .30, z / .17)
    return MY + .0235 - .0065 * math.exp(-e * e) + .0022 * noise.noise(Vector((x * 14, z * 14, 2.2)))


lines_ = (-.216, -.180, -.142, -.05, .05, .142, .180, .216)
for k, (z0, z1) in enumerate(zip(lines_, lines_[1:])):
    dye = (1.0, 1.9, 2.2) if k in (1, 5) else None
    m.sheet(lambda u, v: (lambda x, z: (x, trodden(x, z), z))((u - .5) * .812, z0 + (z1 - z0) * v), 10, 1, "coir", uv_scale=(.812 / .24, (z1 - z0) / .24), uv_at=(0, z0 / .24),
            colour=lambda co: tuple(c * (1.9 if dye is None else 1) * (.80 + 34 * max(0, min(.009, co.y - MY - .0155))) for c in dye or (1.25, 1.22, 1.15)))
for off, up_, thick_ in ((.0085, .0125, .0125), (.0290, .0110, .0115)):
    hx_, hz_, c_ = .406 + off, .216 + off, .012 + off
    loop_ = [(sx * (hx_ - c_) + c_ * math.cos(a), MY + up_, sz * (hz_ - c_) + c_ * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in (math.radians(a0 + t) for t in (0, 45, 90))]
    m.tube(loop_ + loop_[:1], thick_, "rope", seg=7, colour=(1.05, .78, .50), _smooth=True)

# Pots by the gate, which do not mind.
pp = r.part("porch_pots", solid=True, lm=0, touch=dict(sounds=["stone_0", "stone_2"], volume=.35))
for x, z, rad, tall, kind in ((7.20, 2.32, .135, .23, "fern"), (7.17, 2.99, .115, .20, "spikes"), (6.92, 2.70, .095, .15, "herbs"), (7.18, .50, .150, .25, "leaves")):
    y = floor_y(x) + .004
    flora.pot(pp, (x, y, z), rad, tall, "clay", seg=18, saucer="clay")
    y += tall * .86
    if kind == "fern":
        flora.fern(pp, (x, y, z), .44, leafy, fronds=11, colour="#2f6340", tip="#90b765")
    elif kind == "spikes":  # lavender, gone over
        for i in range(17):
            a, q = i * 2.4, .012 + .055 * math.sqrt(i / 17)
            t = .25 + .09 * ((i * 7) % 5) / 5
            top__ = (x + math.cos(a) * q * 3.0, y + t, z + math.sin(a) * q * 3.0)
            pp.tube([(x + math.cos(a) * q, y - .02, z + math.sin(a) * q), top__], .0022, "leaf_dark", seg=3)
            pp.lathe([(.002, -.055), (.009, -.040), (.0075, -.01), (.002, .012)], top__, "quilt", 5, (math.degrees(math.sin(a) * q * 3 / t), 0, -math.degrees(math.cos(a) * q * 3 / t)), caps=False, colour=mix("#5b5278", "#8f86a6", (i % 4) / 3))
        flora.tuft(pp, (x, y - .01, z), .17, leafy, blades=16, colour="#5d7060", tip="#9fb09a")
    elif kind == "herbs":
        flora.puff(pp, (x, y + .06, z), .125, leafy, count=20, colour="#3f7040", tip="#9dbf6a", size=.36)
    else:
        for i in range(9):
            flora.leaf(pp, (x, y - .01, z), (-78 + 6 * (i % 5) + i * 2.2, i * 137.5, 0), .30 + .03 * (i % 3), .16, leafy, "#31573f", bend=.35, fold=.14, tip="#7da36a", nu=2, nv=4)

# One that hangs, and has had more than enough water.
HF = (6.62, under(6.62, 3.2), 3.2)
hf = r.part("hanging_fern", HF, swing=dict(sounds=["rustle_0", "rustle_1"], volume=.3, stiffness=16, damping=.8, limit=16), lm=0)
hf.lathe([(.005, .02), (.005, -.003), (.011, -.004), (.011, -.006), (.003, -.009)][::-1], (0, 0, 0), "iron", 10, caps=False)
ring(hf, (0, -.022, 0), (.011, 0, 0), (0, .013, 0), .0028, "iron", 14, 5)
for i in range(3):
    a = i * 2.094 + .2
    hf.tube([(0, -.034, 0), (math.cos(a) * .135, -.36, math.sin(a) * .135)], .0024, "rope", seg=4)
hf.lathe([(0, -.495), (.06, -.487), (.108, -.450), (.132, -.390), (.138, -.360), (.132, -.356), (.124, -.375)], (0, 0, 0), "moss", 18, caps=False, wobble=.12)
hf.lathe([(.128, -.375), (0, -.36)], (0, 0, 0), "soil", 12, caps=False)
flora.fern(hf, (0, -.365, 0), .44, leafy, fronds=14, colour="#2f6340", tip="#90b765")
flora.fern(hf, (.01, -.36, .01), .30, leafy, fronds=6, colour="#3a7550", tip="#a2c274")
r.spot("bits", (HF[0], (HF[1] - .50 + floor_y(HF[0])) / 2, HF[2]), of="rain", size=[.05, HF[1] - .54, .05], rate=1.2, scale=2)

# A crate by the swing, for a cup.
cr = r.part("crate", (6.50, floor_y(6.5) + .002, 4.42), (0, 14, 0), solid=True, touch=dict(sounds=["wood_2", "wood_3"], volume=.4))
# Sawn thin and nailed in a hurry: no two boards quite as long, as level or as grey as each other, and an end to lift it by.
with aside():
    sawn = random.Random(8)
    grey_ = lambda: dict(colour=mix("#8c8478", "#fff4e4", sawn.uniform(0, 1)))
    for z in (-.19, .19):
        for i in range(3):
            y, off, t = .062 + i * .138, sawn.uniform(-.003, .003), sawn.uniform(-.003, .003)
            timber(cr, (-.211 + off, y - t, z), (.211 + off, y + t, z), .112 - .006 * sawn.random(), .012, "wall_boards", up=UP, bevel=.002, **grey_())
            for x in (-.188, .188):
                for up in (-.030, .031):
                    cr.lathe([(.0034, 0), (0, .0032)], (x + sawn.uniform(-.004, .004), y + up, z + math.copysign(.0055, z)), "iron", 5, (math.copysign(90, z), 0, 0), caps=False)
    for x in (-.204, .204):
        for z in (-.170, .170):
            timber(cr, (x * .92, .004, z), (x * .92, .398, z), .030, .024, "wall_boards", up=UP, bevel=0, **grey_())
        for i in range(2):
            timber(cr, (x, .062 + i * .138, -.182), (x, .062 + i * .138, .182), .112, .012, "wall_boards", up=(1, 0, 0), bevel=0, **grey_())
        cut = grey_()
        for y, tall_, z0, z1 in ((.303, .042, -.182, .182), (.383, .022, -.182, .182), (.348, .048, -.182, -.052), (.348, .048, .052, .182)):
            timber(cr, (x, y, z0), (x, y, z1), tall_, .012, "wall_boards", up=(1, 0, 0), bevel=0, **cut)
        for i in range(3):
            for z in (-.170, .170):
                cr.lathe([(.0034, 0), (0, .0032)], (x + math.copysign(.0055, x), .062 + i * .138 + sawn.uniform(-.02, .02), z), "iron", 5, (0, 0, math.copysign(90, -x)), caps=False)
    for z in (-.095, .095):
        timber(cr, (-.196, .016, z), (.196, .016, z), .170, .010, "wall_boards", bevel=0, ends=False, **grey_())
    for i in range(4):
        z, t = -.150 + i * .100, sawn.uniform(-.0025, .0025)
        timber(cr, (-.222 + t, .406, z - t), (.222 + t, .406, z + t), .092 - .005 * sawn.random(), .014, "wall_boards", bevel=.003, **grey_())
        for x in (-.188, .188):
            cr.lathe([(.0036, 0), (0, .0032)], (x + sawn.uniform(-.006, .006), .4125, z + sawn.uniform(-.02, .02)), "iron", 6, caps=False)
book(In(cr, (-.08, .413, .03), (0, 24, 0)), (.10, .014, 0), (0, 0, 90), .028, .20, .14, "#4f6f4a")
at = place((6.50, floor_y(6.5) + .002, 4.42), (0, 14, 0)) @ Vector((-.138, .4145, -.122))
full = r.part("tea", at, edible=dict(drink=True, hot=True, stages=["tea_dry_3"], returns=25, name="Tea"))
drunk = r.part("tea_dry", at, loose=True)
for mug_ in (full, drunk):
    crockery.crock(mug_, "54", (0, 0, 0), (0, 150, 0))
full.lathe([(crockery.across("54", .088) + .0006, .0885), (.034, .0880), (0, .0880)], (0, 0, 0), "tea", 32, caps=False)
dregs = crockery.lies("54", 0, 0)
drunk.lathe([(.0165, dregs + .0004), (.0140, dregs + .0012), (0, dregs + .0012)], (.002, 0, .001), "tea", 14, caps=False, wobble=.2)

# The gutter is full, and what it cannot hold goes over the edge.
high_, deep_ = gy(2.6) - GR - .01, WY
r.spot("bits", (GX + GR + .010, (high_ + deep_) / 2, 2.55), of="rain", size=[.012, high_ - deep_, 5.0], rate=26, scale=2.2)
for z, n_ in ((1.62, 5), (3.71, 7)):  # and where two lengths of it meet, all the time
    r.spot("bits", (GX, (high_ + deep_) / 2 - .02, z), of="rain", size=[.012, high_ - deep_, .012], rate=n_, scale=2.6)
for z in (-.15, 5.41):
    r.spot("bits", (5.6, (2.7 - .55) / 2, z), of="rain", size=[4.3, 3.2, .014], rate=13, scale=2)

# -- the garden, which is having a lovely time ---------------------------------------------------------------------

g = r.part("garden")
RINGS = [0, .6, 1.1, 1.5, 1.8, 2.05, 2.3, 2.6, 3.0, 3.5, 4.1, 4.8, 5.6, 6.5, 7.5, 8.7, 10, 11.6, 13.4, 15.5, 18, 21]


def land(u, v):
    a, q = -2 * math.pi * u, RINGS[round(v * (len(RINGS) - 1))]
    x, z = 10.3 + math.cos(a) * q * 1.12, 2.6 + math.sin(a) * q * .98
    return x, low(x, z), z


def floor_of(co):
    """Black by the water and where the porch drips, and no two yards of it as light as each other."""
    e = math.hypot((co.x - 10.3) / 2.55, (co.z - 2.6) / 2.1)
    c = mix("#a9a79b", "#e9e6da", .5 + .9 * noise.noise(Vector((co.x * .23, 7, co.z * .23))))
    c = mix("#4f4a42", c, min(1, max(0, (e - .98) * 2.4 + .25 * noise.noise(co * 1.1))))
    return mix(c, "#8f9a94", min(1, max(0, (math.hypot(co.x - 8, co.z - 3) - 11) / 16)))


g.sheet(land, 52, len(RINGS) - 1, "wet_leaf_ground", colour=floor_of)
RINGS = [21, 25, 30, 36, 43, 50]
r.part("garden_far", lm=.05).sheet(land, 52, len(RINGS) - 1, "wet_leaf_ground", colour=floor_of)
pd = r.part("pond", (10.3, WY, 2.6), water=dict(rain=8, deep=.4), freeze=dict(ice="pond_ice", thaws=300), loose=True)
pd.sheet(lambda u, v: (2.62 * v * math.cos(2 * math.pi * u), 0, -2.16 * v * math.sin(2 * math.pi * u)), 48, 5, "puddle")
for _ in range(144):
    rng.random()  # what comes after this was planted by the luck that was left over
rng_stone = random.Random(3)
st_ = r.part("stones", lm=.4, smooth_angle=75)
lie_of = BVHTree.FromBMesh(g.bm)


def ground(x, z):
    """How high the garden is there as it was made, which is not quite as it was meant."""
    hit = lie_of.ray_cast(Vector((x, 3, z)), Vector((0, -1, 0)))[0]
    return hit.y if hit else low(x, z)


def stone_at(x, z, k, sink=.35, flat=.62, detail=2, wet=WY, moss=1.0, base=None):
    """One that has been there for a while: sunk in, black to where the water comes, moss on what looks up."""
    t, y_ = rng_stone.random(), (ground(x, z) if base is None else base)
    long_ = rng_stone.uniform(.78, 1.22)

    def look(co):
        c = mix(mix("#7f8886", "#d3d6cb", t), "#a99f8e", .5 * max(0, noise.noise(co * 1.7)))
        c = mix(c, "#6c8a3c", moss * max(0, min(.92, (co.y - y_ - k * .10) * (1.4 / k) + 1.9 * noise.noise(co * 3.3) - .30)))
        return mix(c, "#3b4140", max(0, min(1, 1 - (co.y - wet - .015) / .045)))
    st_.rock(k, (x, y_ + k * flat * (1 - 2 * sink) * .8, z), "wet_stone", (long_, flat, 1 / long_), .42, detail, rot=(rng_stone.uniform(-9, 9), rng_stone.uniform(0, 360), rng_stone.uniform(-9, 9)), colour=look)


STEP = lambda x, z: x < 8.62 and .78 < z < 2.10 or math.hypot(x - 8.3, z - 3.9) < .36  # where the steps come down, and a fern stands
with aside():
    # Big ones first, where whoever dug it could be bothered; then what fits between them; then what the bank lets go of.
    a, big_ = .3, []
    while a < .3 + math.tau - .16:
        k = rng_stone.choice((.21, .26, .30, .35, .40))
        q = rng_stone.uniform(1.00, 1.08)
        x, z = 10.3 + math.cos(a) * 2.55 * q, 2.6 + math.sin(a) * 2.1 * q
        if not STEP(x - .1, z) and math.hypot(x - 8.72, z - 4.18) > k + .12:
            stone_at(x, z, k, .30, rng_stone.uniform(.55, .80), 3 if k > .32 else 2, base=WY + .02)
            big_.append((x, z, k))
        a += (k * 1.75 + rng_stone.choice((.03, .10, .26, .42))) / 2.35
    for i in range(170):
        a, q, k = rng_stone.uniform(0, math.tau), rng_stone.gauss(1.03, .055), rng_stone.choice((.05, .06, .075, .095, .12))
        x, z = 10.3 + math.cos(a) * 2.55 * q, 2.6 + math.sin(a) * 2.1 * q
        if len(big_) > 74 or STEP(x, z) or math.hypot(x - 8.72, z - 4.18) < .16 or any(math.hypot(x - u, z - w_) < (k + e) * .86 for u, w_, e in big_):
            continue
        stone_at(x, z, k, .36, .62, 2 if k > .09 else 1, base=max(WY - .03, min(WY + .06, ground(x, z))), moss=.7)
        big_.append((x, z, k))

    # What comes out of the stone bowl finds its own way down to the pond, between cobbles.
    foot = Vector((GX, 0, cz)) + Vector((math.cos(SPILL), 0, math.sin(SPILL))) * .30
    way_, _ = through([tuple(foot), (8.40, 0, 4.66), (8.47, 0, 4.47), (8.64, 0, 4.36), (8.74, 0, 4.17), (8.90, 0, 4.02)], 0, 4)
    way_ = [Vector(q) for q in way_]
    run_ = r.part("runnel", loose=True)
    wide_ = lambda k: .075 + .030 * math.sin(k * 7) + .04 * k

    def flow(u, v):
        i = round(v * (len(way_) - 1))
        d = (way_[min(i + 1, len(way_) - 1)] - way_[max(i - 1, 0)]).normalized()
        q = way_[i] + Vector((-d.z, 0, d.x)) * (.5 - u) * 2 * wide_(v) * 1.5
        # Level from side to side; it never runs uphill, and it goes in under the face of the pond.
        return q.x, min(bed[:i + 1]) + .014 - .020 * (v > .93), q.z
    bed = [max(ground(q.x + a, q.z + b_) for a in (-.07, .07) for b_ in (-.07, .07)) for q in way_]
    run_.sheet(flow, 4, len(way_) - 1, "soaked", sway=lambda co: max(0, 1 - (min((Vector((co.x, 0, co.z)) - q).length for q in way_) / .125) ** 2) * 1.0)
    laid_ = []
    for i, q in enumerate(way_[1:-3]):
        d = (way_[i + 2] - way_[i]).normalized()
        for s in (-1, 1):
            k = rng_stone.uniform(.045, .085)
            at_ = q + Vector((-d.z, 0, d.x)) * s * (wide_(i / len(way_)) + k * .9) + d * rng_stone.uniform(-.02, .02)
            if all((at_ - o_).length > (k + e) * .8 for o_, e in laid_):
                stone_at(at_.x, at_.z, k, .30, .66, 2 if k > .055 else 1, wet=ground(at_.x, at_.z) + .004, moss=.5)
                laid_.append((at_, k))
    for i in range(34):
        q = rng_stone.choice(way_[:-2])
        x, z = q.x + rng_stone.gauss(0, .05), q.z + rng_stone.gauss(0, .05)
        stone_at(x, z, rng_stone.uniform(.012, .026), .25, .6, 1, moss=0)

    # And where the gutter runs over, the drip has washed a trench under the edge of the roof down to its pebbles.
    for z0, z1, n_ in ((-.32, .72, 46), (3.92, 4.62, 30)):
        for i in range(n_):
            x, z, k = GX + .055 + rng_stone.gauss(0, .075), rng_stone.uniform(z0, z1), rng_stone.choice((.014, .018, .022, .028, .036, .046))
            stone_at(x, z, k, .30, .62, 1, moss=.25 * (abs(x - GX - .055) > .10))
        m_ = (z0 + z1) / 2
        puddle(run_, (GX + .06, max(ground(GX + .06, m_ + o_) for o_ in (-.3, 0, .3)), m_), (.15, (z1 - z0) / 2 + .04), z0, n=30, high=.006)
for i in range(6):  # a way round to it, one step at a time
    x, z = 7.85 + .14 * i, -.55 + .33 * i
    st_.lathe([(.20, -.12), (.235, -.01), (.22, .022), (.12, .028), (0, .029)], (x, low(x, z), z), "wet_stone", 14, (0, i * 50, 0), wobble=.3, caps=False)
pl = r.part("planting", lm=0)
for i in range(16):
    a, d = rng.uniform(-1.5, 1.5), rng.uniform(3, 9)
    x, z = 7.6 + math.cos(a) * d, 2.6 + math.sin(a) * d
    if math.hypot((x - 10.3) / 2.8, (z - 2.6) / 2.4) < 1.06:
        continue
    flora.fern(pl, (x, low(x, z) - .01, z), rng.uniform(.5, .95), leafy, fronds=6, colour="#2c5a3a", tip="#88b061")
for (x, z, s) in ((8.25, .5, .55), (8.3, 3.9, .6), (3.7, 5.75, .6), (4.8, 5.9, .75), (6.4, 5.75, .6), (4.4, -.6, .6), (5.9, -.75, .7), (3.3, -.75, .5)):
    flora.fern(pl, (x, low(x, z) - .01, z), s, leafy, fronds=7, colour="#2c5a3a", tip="#88b061")
leafc = flora.solid()
for i in range(9):  # lilies: a slit to the middle, an edge that turns up, and here and there a flower
    a, q = i * 2.4 + .5, .35 + .5 * ((i * 7) % 9) / 9
    x, z, k = 10.3 + math.cos(a) * 2.3 * q, 2.6 + math.sin(a) * 1.9 * q, (.24, .19, .27, .16)[i % 4]
    slit = i * 1.7
    pl.sheet(lambda u, v: (x + math.cos(slit - (.12 + 6.04 * u)) * k * v, WY + .010 + .012 * v ** 6 + .002 * math.sin(u * 40) * v, z + math.sin(slit - (.12 + 6.04 * u)) * k * v), 20, 2, "afloat",
             colour=("#ffffff", "#d5dccb", "#b9c6b4")[i % 3], uv_all=lambda co, x=x, z=z, k=k, old=i % 4 == 1: (.25 + .5 * old + (co.x - x) / k * .235, .75 + (co.z - z) / k * .235))
    if i % 3 == 0:
        c = (x + math.cos(slit + 3) * k * 1.25, WY + .015, z + math.sin(slit + 3) * k * 1.25)
        for ringn, (m, ln, pitch) in enumerate(((9, .085, -22), (8, .070, -48), (6, .05, -68))):
            for j in range(m):
                flora.leaf(pl, c, (pitch, j * 360 / m + ringn * 20, 0), ln, ln * .5, "quilt", "#f3dfe2", bend=-.25, fold=.12, tip="#fff6f2", nu=1, nv=2, cell=None)
        pl.ball(.013, (c[0], c[1] + .018, c[2]), "rubber", (1, 1.1, 1), 10)
# What the maples let go of: some of it on the water, some on the boards where they are wet.
blown, there = random.Random(21), []
for i in range(60):
    wide = blown.uniform(.11, .19)
    if i < 40:
        a, q = blown.uniform(0, 6.28), .92 * math.sqrt(blown.random())
        x, z, y = 10.3 + math.cos(a) * 2.35 * q, 2.6 + math.sin(a) * 1.92 * q, WY + .007
        near = [(10.3 + math.cos(j * 2.4 + .5) * 2.3 * (.35 + .5 * ((j * 7) % 9) / 9), 2.6 + math.sin(j * 2.4 + .5) * 1.9 * (.35 + .5 * ((j * 7) % 9) / 9), .50) for j in range(9)]
    else:
        x, z = blown.uniform(6.2, 7.3), blown.uniform(.4, 4.9)
        y, near = floor_y(x) + .0085, []
    if any(math.hypot(x - u, z - w) < d for u, w, d in there + near) or len(there) > (13 if i < 40 else 19):
        continue
    there.append((x, z, .26))
    turn_, k = blown.uniform(0, 6.28), blown.uniform(.6, 1)
    c_, s_, old = math.cos(turn_), math.sin(turn_), blown.random() < .5
    lie = lambda u, v: (lambda e, f: (x + (e * c_ - f * s_) * wide, y + (.006 if i < 40 else .012) * ((2 * u - 1) ** 2 + (2 * v - 1) ** 2), z + (e * s_ + f * c_) * wide))(u - .5, v - .5)
    pl.sheet(lie, 2, 2, "afloat", uv_scale=(.496, .496), uv_at=(.502 if old else .002, .002), colour=(k, k, k))
for cx_, cz_ in ((12.3, 3.9), (9.2, 4.35), (12.0, .95)):
    for i in range(9):  # bulrushes
        x, z, t = cx_ + rng.uniform(-.28, .28), cz_ + rng.uniform(-.22, .22), rng.uniform(.95, 1.5)
        y, bx_, bz_ = min(low(x, z), WY) - .05, rng.uniform(-.1, .1), rng.uniform(-.1, .1)
        if i < 5:
            pl.curve([(x, y, z), (x + bx_ * .4, y + t * .55, z + bz_ * .4), (x + bx_, y + t, z + bz_)], [.007, .005, .003], "leaf_dark", seg=3, steps=2)
            pl.lathe([(.004, -.10), (.015, -.092), (.017, -.05), (.015, .04), (.004, .048), (.002, .10)], (x + bx_ * .87, y + t * .9, z + bz_ * .87), "gum", 7, (math.degrees(bz_ / t), 0, -math.degrees(bx_ / t)))
        for k in range(2):
            flora.leaf(pl, (x, y, z), (-rng.uniform(72, 86), rng.uniform(0, 360), 0), t * .9, .035, "leaf_dark", "#ffffff", bend=rng.uniform(.05, .3), fold=.2, nu=1, nv=5, cell=None)
# The firs. Ten can be walked up to, or nearly, and are whole trees; behind them stand pictures of the same trees, and then of trees in mist.
firs = r.part("firs", lm=0)
trees = random.Random(12)
EYE = (7, 1.6, 2.6)
STANDS = (("fir", 9.4), ("old", 17), ("cedar", 8.6), ("fir", 7.4), ("thin", 11), ("cedar", 10.5), ("old", 15), ("fir", 10.2), ("cedar", 7.8), ("fir", 8.8))
for i, (kind, high) in enumerate(STANDS):
    a = -2.1 + 4.2 * i / 9 + trees.uniform(-.09, .09)
    d = trees.uniform(10.5, 13) if abs(a) < 1.7 else trees.uniform(10, 12)
    x, z = 7 + math.cos(a) * d, 2.6 + math.sin(a) * d
    fir(firs, (x, low(x, z), z), high, kind, (100, 123)[i == 5] + i, EYE)              # the sixth, drawn as 105, had two boughs in one plane
AIR = horizon.linear("#74898f", .95)
wood_ = r.part("far_wood", loose=True)


def stand(p, x, z, wide, tall, mat, cell, colour, sink=0.0, nu=2, bow=.10, **k):
    """A picture of something that grows, turned to whoever is on the porch, its edges a little further off than its middle."""
    out = Vector((x - EYE[0], 0, z - EYE[2])).normalized()
    side = Vector((-out.z, 0, out.x)) * trees.choice((-1, 1))
    y, lean = low(x, z) - sink, trees.uniform(-.02, .02)
    # Its front is towards the porch whichever way round the picture is: seen from behind, it would be lit from underneath.
    over_ = side.z * out.x - side.x * out.z > 0
    turn = (lambda u: 1 - u) if over_ else (lambda u: u)
    p.sheet(lambda u, v: (lambda u: Vector((x, y + v * tall, z)) + side * ((u - .5) * wide + lean * v * tall) + out * (2 * u - 1) ** 2 * wide * bow)(turn(u)), nu, 1, mat,
            uv_scale=(-cell[2], cell[3]) if over_ else cell[2:], uv_at=(cell[0] + cell[2], cell[1]) if over_ else cell[:2], colour=colour, **k)


WOOD, MIST = [(i / 3 + .001, .001, 1 / 3 - .002, .998) for i in range(3)], [((i % 4) / 4 + .001, .5 - .5 * (i // 4) + .001, .248, .498) for i in range(8)]
for count, near_, far_, small, large, cells, wide in ((26, 14.6, 19, 10, 15, WOOD, .333), (44, 20.5, 28, 11, 18, MIST, .5), (56, 30, 43, 13, 21, MIST, .5)):
    for i in range(count):
        a, d = -2.95 + 5.9 * (i + trees.uniform(-.34, .34)) / (count - 1), trees.uniform(near_, far_)
        x, z, t, c = 7 + math.cos(a) * d, 2.6 + math.sin(a) * d, trees.uniform(small, large), trees.randrange(len(cells))
        if cells is WOOD and c == 2:
            t *= 1.35
        k, warm = trees.uniform(.62, 1), trees.uniform(.88, 1)
        stand(wood_, x, z, t * wide * trees.uniform(.90, 1.12), t, "wood_near" if cells is WOOD else "wood_mist", cells[c], (k * warm, k, k * (1.88 - warm)), sink=.3)
# Under them: sword fern, salal, young hemlocks, and what fell down before anybody lived here.
UNDER = {"fern": ((.002, .752, .496, .246), 1.75, .5), "fern2": ((.502, .752, .496, .246), 1.85, .5), "salal": ((.002, .377, .496, .371), 2.3, .75), "young": ((.502, .377, .496, .371), 2.5, .74), "log": ((.002, .002, .996, .371), 6.6, .375)}
for i in range(58):
    a, d = -1.9 + 3.8 * i / 57 + trees.uniform(-.05, .05), 6.8 + 11 * trees.random() ** .8
    x, z = 7 + math.cos(a) * d, 2.6 + math.sin(a) * d
    what = "log" if i in (9, 25, 44) else trees.choice(("fern", "fern2", "fern", "fern2", "salal", "young"))
    if x < 14.2 and -1.2 < z < 6.4 or what in ("log", "young") and d < 9:
        continue
    cell, wide, high = UNDER[what]
    wide *= trees.uniform(.8, 1.2)
    k = trees.uniform(.70, 1) * (1 if what in ("young", "log") else .66)
    stand(pl, x, z, wide, wide * high, "under", cell, (k * .94, k, k), sink=.10 * wide * high, bow=.14, normal=lambda co: Vector((EYE[0] - co.x, 9, EYE[2] - co.z)), sway=lambda co, y=low(x, z): max(0, min(1, co.y - y)))
for i in range(26):
    a, d = rng.uniform(-1.6, 1.6), rng.uniform(2.2, 7)
    x, z = 7.9 + math.cos(a) * d, 2.6 + math.sin(a) * d
    if math.hypot((x - 10.3) / 2.8, (z - 2.6) / 2.4) > 1.05:
        flora.tuft(pl, (x, low(x, z) - .01, z), rng.uniform(.25, .45), leafy, blades=4, colour="#4b7040", tip="#93ac62")
r.sky(62, "sky_wet", .7, (8, -2, 3), segments=32).rig["lm"] = .013

# -- on the walls, and in the last corner -------------------------------------------------------------------------

# An umbrella, for whoever would like to be reminded of one.
r.mat("prints", "#ffffff", tex="prints_x", relief=False, gloss=.4)
pi_ = r.part("print", W(tb, 1).q(2.42, 1.60, 0), (0, along(plan[1], plan[2], 0)[2], 0))
f.picture(pi_, (0, 0, .002), (.52, .52), "ink", "timber", border=.045)
pi_.card(.52, .52, (0, 0, .0185), "prints", uv_box=(.002, .252, .248, .498))
r.spot("art", W(tb, 1).q(2.42, 1.60, .0185), (0, along(plan[1], plan[2], 0)[2], 0), name="umbrella", size=[.52, .52], framed=False, title="Umbrella in the rain")
ba = r.part("barometer", W(tb, 1).q(1.62, 1.55, 0), (0, along(plan[1], plan[2], 0)[2], 0), touch=dict(sounds=["tink_0", "tink_1"], volume=.35))
ba.lathe([(0, 0), (.150, 0), (.150, .010), (.143, .020), (.128, .026), (.118, .024), (.112, .018), (0, .018)], (0, 0, 0), "timber", 36, (90, 0, 0), caps=False)
ba.lathe([(.112, .017), (.112, .032), (.106, .037), (.099, .036), (.097, .022)], (0, 0, 0), "brass_dull", 40, (90, 0, 0), caps=False)
ba.lathe([(.098, .0215), (0, .0217)], (0, 0, 0), "paper", 36, (90, 0, 0), caps=False)
for i in range(31):
    a = math.radians(-135 + 270 * i / 30)
    n = .012 if i % 5 == 0 else .006
    ba.box((.0011, n, .0008), (-math.sin(a) * (.090 - n / 2), math.cos(a) * (.090 - n / 2), .0232), "ink", (0, 0, math.degrees(a)), bevel=0)
# Sun, cloud, rain, drawn instead of written; the hand is on the rain.
sun = (-.040, .034)
ba.lathe([(.0085, 0), (0, .0004)], (*sun, .0232), "rubber", 12, (90, 0, 0), caps=False)
for i in range(8):
    a = i * math.pi / 4
    ba.box((.0014, .005, .0006), (sun[0] + math.sin(a) * .0135, sun[1] + math.cos(a) * .0135, .0232), "rubber", (0, 0, -math.degrees(a)), bevel=0)
for x, y, q in ((.032, .034, .0075), (.042, .037, .0095), (.052, .033, .007)):
    ba.lathe([(q, 0), (0, .0004)], (x, y, .0232 + q * .05), "deco_blue", 12, (90, 0, 0), caps=False)
for x in (.032, .040, .048, .054):
    ba.box((.0011, .009, .0006), (x, .0185 - (x * 900 % 3) * .001, .0238), "deco_blue", (0, 0, -14), bevel=0)
nd = In(ba, (0, 0, .0255), (0, 0, -52))
nd.plate([(0, .080), (-.0040, .012), (-.0062, -.024), (.0062, -.024), (.0040, .012)], .0012, (0, 0, 0), "ink")
nd.lathe([(.007, 0), (.007, .003), (.004, .0052), (0, .0055)], (0, 0, -.001), "brass_dull", 18, rot=(90, 0, 0), caps=False)
ba.lathe([(.099, .031), (.06, .0345), (0, .036)], (0, 0, 0), "glass_clear", 40, (90, 0, 0), caps=False)
ring(ba, (0, .163, .010), (.013, 0, 0), (0, .015, 0), .003, "brass_dull", 20, 7)
blob(ba, (0, .172, 0), .005, "brass_dull", 10, rot=(90, 0, 0))
ba.tube([(0, .172, 0), (0, .172, .012)], .0028, "brass_dull", seg=8)

fp = r.part("fern_stand", (2.985, 0, 4.545), solid=True)
fp.lathe([(0, .575), (.150, .575), (.160, .580), (.163, .590), (.158, .600), (0, .603)], (0, 0, 0), "timber", 36, caps=False, uv_all=lambda co: (co.x, co.z))
for i in range(3):
    a = i * 2.094 + .5
    fp.tube([(math.sin(a) * .19, .0, math.cos(a) * .19), (math.sin(a) * .10, .580, math.cos(a) * .10)], [.012, .017], "turned", seg=12)
    b = a + 2.094
    fp.tube([(math.sin(a) * .160, .20, math.cos(a) * .160), (math.sin(b) * .160, .20, math.cos(b) * .160)], .0075, "turned", seg=10)
flora.pot(fp, (2.86 * 0, .603, 0), .125, .19, "copper", seg=36)
flora.fern(fp, (0, .765, 0), .52, leafy, fronds=13, colour="#2f6340", tip="#90b765")
flora.fern(fp, (.02, .765, .01), .38, leafy, fronds=9, colour="#35704a", tip="#a2c274")

# -- weather and light ---------------------------------------------------------------------------------------------

r.spot("bits", (12, 3.5, 2.7), of="rain", size=[8.0, 9, 13], rate=420)
r.spot("bits", (5.4, 2.5, 7.4), of="rain", size=[5, 6, 4], rate=60)
r.spot("bits", (5.4, 2.5, -1.8), of="rain", size=[5, 6, 3.4], rate=60)
for x_ in (10.1, 13.9):  # a contact is 6 m wide at most, and the garden is wider
    for z_ in (-.3, 5.7):
        r.spot("sender", (x_, 1, z_), tags=["Water", "Wet"], size=[3.8, 5, 6])
r.spot("sound", (7.5, 2.4, 2.6), clip="loop_rain", volume=.8, reach=16, near=4)
r.spot("sound", (0, 3.6, 4), clip="loop_rain", volume=.32, reach=12, near=5, pitch=.72)
# Grey light from the windows, which are painted and let nothing in themselves.
for (e0, e1, hole, pw) in ((2, 3, big, 17), (3, 4, side, 9)):
    x, z, yw = along(plan[e0], plan[e1], (hole[0] + hole[1]) / 2, .16)
    r.light((x, (hole[2] + hole[3]) / 2, z), "#9ec0d3", pw, 9, kind="area", rot=(0, yw, 0), size=(hole[1] - hole[0], hole[3] - hole[2]))
r.light((.1, 2.9, 3.4), "#ffd6ac", 2.4, 9, bulb=.5)
f.home_mat(r, (0, .005, 1.25), 0, "velvet_blue", "brass_dull")
r.spawn((0, .03, 1.25), 0)
r.spot("bits", (0, 1.8, 4), of="motes", size=[5, 2.5, 6], rate=4)
r.spot("probe", (0, 1.6, 3.8), size=[7.6, 4.4, 8.2], centre=[-.1, .5, 0])
r.spot("probe", (5.8, 1.2, 2.6), size=[24, 12, 26], open=True)
r.air(ambient="#76807c", fog=AIR, density=.027, bounds=((4.45, 2, 3.8), (17.9, 8, 11)))

# -- on the landing: umbrellas, and what they brought in with them -------------------------------------------------

p = r.part("porch_stand", (-1.40, 0, -.50), porch=True, solid=True)
p.lathe([(0, .012), (.118, .012), (.120, 0), (.126, 0), (.128, .010), (.128, .030), (.134, .036), (.128, .042), (.131, .20), (.137, .206), (.131, .212), (.134, .40), (.141, .406), (.134, .412), (.136, .452), (.144, .458), (.144, .466), (.136, .468), (.130, .462), (.122, .03), (0, .028)], (0, 0, 0), "zinc", 22, caps=False)
for s in (-1, 1):
    ring(p, (s * .152, .37, 0), (0, 0, .030), (s * .006, .030, 0), .0042, "iron", 16, 5)
    p.box((.020, .022, .030), (s * .142, .399, 0), "iron", (0, 0, 0), bevel=.003)


def furled(p, foot, way, turn, cloth, tall=.80):
    """An umbrella rolled up and buttoned, its point at foot, going up along way."""
    way = Vector(way).normalized()
    q = way.to_track_quat("Y", "Z").to_matrix().to_4x4()
    q.translation = Vector(foot)
    b = In(p, foot, euler(q @ Matrix.Rotation(turn, 4, "Y")))
    b.lathe([(.0025, 0), (.004, .004), (.005, .07)], (0, 0, 0), "iron", 12)
    prof = [(.004, .055), (.011, .075), (.019, .14), (.026, .26), (.030, .40), (.028, .50), (.0215, .545), (.0205, .556), (.0225, .568), (.027, .60), (.026, .64), (.018, .652), (.008, .655)]
    n = 12
    loft(b, [[(math.cos(t) * rr, y, math.sin(t) * rr) for t, rr in ((2 * math.pi * i / n, rad * (1 + .10 * (1 if i % 2 else -1))) for i in range(n))] for rad, y in prof], cloth)
    b.lathe([(.0225, .546), (.0232, .548), (.0232, .562), (.0225, .564)], (0, 0, 0), cloth, 12, caps=False)
    b.lathe([(.0045, 0), (.0035, .002), (0, .0025)], (0, .555, .0228), "brass_dull", 10, rot=(90, 0, 0))
    b.tube([(0, .64, 0), (0, tall - .06, 0)], .0052, "iron", seg=6)
    b.lathe([(.0095, 0), (.0110, .003), (.0110, .012), (.0098, .015)], (0, tall - .085, 0), "brass_dull", 10)
    b.curve([(0, tall - .075, 0), (0, tall - .02, 0), (0, tall + .035, 0), (.014, tall + .066, 0), (.045, tall + .078, 0), (.074, tall + .062, 0), (.080, tall + .030, 0)], [.0095, .0105, .0115, .0115, .0115, .0115, .011], "turned", seg=7, steps=2)


for a, c, t in ((.3, "umbrella", 0), (2.3, "rubber", 2), (4.4, "wall_teal", 4)):
    foot = Vector((-math.cos(a) * .055, .036, -math.sin(a) * .055))
    lip_ = Vector((math.cos(a) * .099, .455, math.sin(a) * .099))
    furled(p, tuple(foot), lip_ - foot, t, c)
w = r.part("porch_puddle", (-1.22, .004, -.72), porch=True, loose=True)
puddle(w, (0, 0, 0), (.38, .25), 4, n=36, high=0)
beads(w, (0, 0, 0), .24, .46, 12, random.Random(3), squash=.7)
r.spot("touch", (-1.22, .05, -.72), porch=True, sounds=["splash_0", "splash_1"], volume=.35, size=[.6, .12, .4], burst="drops", tags=["Foot", "Hand", "Finger"])
r.spot("sender", (-1.22, .05, -.72), porch=True, tags=["Water", "Wet"], radius=.2)
b = r.part("porch_boots", (1.38, 0, -.46), porch=True, touch=dict(sounds=["boot_0", "boot_1"], volume=.5))
boot(b, (-.075, 0, 0), 190, side=1)
boot(b, (.085, 0, -.03), 172, side=-1)
r.spot("bunny", (1.9, .01, 2.0), (0, -150, 0))

# -- the pond, for whoever has something cold to throw at it ---------------------------------------------------------

# A gate in the rail, shut by its own weight on a slack hinge, and two steps down to the stones.
g0, g1 = GATE[0] + .0655, GATE[1] - .0655
gate = r.part("porch_gate", (PX, .05, g0), hinge=dict(open=-96, axis="y", seconds=.9, text="Open the gate", sound="creak_0"), turned=True, loose=True, solid=True)
wide = g1 - g0
for z, w_ in ((.03, .06), (wide - .03, .06)):
    timber(gate, (0, .01, z), (0, .86, z), w_, .042, "timber", up=(1, 0, 0), bevel=.007 if z > .1 else 0)
for y in (.09, .77):
    timber(gate, (0, y, .058), (0, y, wide - .058), .036, .075, "timber", bevel=0, ends=False)
for i in range(4):
    z = .06 + (wide - .12) * (i + 1) / 5
    timber(gate, (0, .12, z), (0, .74, z), .032, .030, "timber", up=(1, 0, 0), bevel=0, ends=False)
timber(gate, (.026, .13, .075), (.026, .735, wide - .075), .020, .055, "timber", up=(1, 0, 0), bevel=0)
for y in (.09, .77):
    gate.box((.005, .034, .30), (-.0235, y, .145), "iron", bevel=0)
    gate.cyl(.009, .06, (-.012, y - .03, -.004), "iron", seg=8)
    for z in (.10, .25):
        gate.lathe([(.007, 0), (.004, .004)], (-.0258, y, z), "iron", 6, (0, 0, 90))
gate.box((.006, .05, .026), (-.024, .60, wide - .03), "iron", bevel=0)
gate.tube([(-.026, .60, wide - .03), (-.045, .60, wide - .03), (-.052, .615, wide - .075), (-.047, .61, wide - .115)], .0055, "iron", seg=6)

steps = r.part("steps", solid=True)
gz = sum(GATE) / 2
for z in (gz - .44, gz + .44):
    timber(steps, (7.80, -.20, z), (8.36, -.60, z), .045, .19, "timber", bevel=0)
for x, y in ((7.99, -.245), (8.24, -.425)):
    for k in (-.068, .068):
        timber(steps, (x + k, y - .016, gz - .52), (x + k, y - .016, gz + .52), .130, .034, "wet_deck", bevel=.006)
# What feet find out there: a ring of flat places round the water, its bed, and a hedge of nothing where the garden stops.
for i in range(16):
    a = math.tau * i / 16
    c, s = math.cos(a), math.sin(a)
    x, z = 10.3 + c * 2.62 * 1.42, 2.6 + s * 2.16 * 1.42
    lift = sum(low(10.3 + c * 2.62 * q, 2.6 + s * 2.16 * q) for q in (1.1, 1.35, 1.6)) / 3
    r.collider((1.5, .4, 2.3), (x, lift - .2, z), (0, 90 - math.degrees(math.atan2(s * 2.16, c * 2.62)) + 90, 0))
r.collider((5.3, .3, 4.4), (10.3, WY - .33, 2.6))
r.collider((.15, 4, 6.3), (13.35, 1, 2.6))
r.collider((5.9, 4, .15), (10.5, 1, -.45))
r.collider((5.9, 4, .15), (10.5, 1, 5.65))

r.mat("ice_sheet", "#ffffff", tex="ice", tile=1.9, gloss=.93, relief=.35)
r.mat("ice_clear", "#dcf1fa", shader="Glass", alpha=.13, gloss=.97, glow="#8fc4dc", power=.10, props={"_Shine": 1.7})  # clear, or what lamplight there is turns it to a sliver of wood
r.mat("frost", "#eef5fa", tex="snow", tile=.7, gloss=.35)
own = random.Random(12)
TOP = .034  # over the water, and the lily pads
ice = r.part("pond_ice", (10.3, WY, 2.6), solid=True, loose=True)
oval_ = lambda a, q, y: (2.62 * q * math.cos(a), y, 2.16 * q * math.sin(a))
ripple = lambda x, z, k: noise.noise(Vector((x * k + 3, z * k, 1.7)))


def thickness(co):
    """White where air got into it, dark and clear where it did not."""
    k = max(0, min(1, .5 + 1.5 * ripple(co.x, co.z, .85)))
    return mix("#6f8f9c", "#ffffff", k)


ice.sheet(lambda u, v: oval_(-math.tau * u, v * .985, TOP), 28, 4, "ice_sheet", colour=thickness)
# Frost has come in from the edge, further in some places than in others.
for lo_, hi_, lift in ((0, .5, .0035), (.5, 1, .0035)):
    def rime(u, v):
        a = -math.tau * u
        inner = .80 + .13 * ripple(math.cos(a) * 2, math.sin(a) * 2, 1.6) + .035 * math.sin(a * 17) + .02 * math.sin(a * 41)
        q = inner + (1.035 - inner) * (lo_ + (hi_ - lo_) * v)
        return oval_(a, q, TOP + .004 + .012 * math.sin(math.pi * .5 * (lo_ + (hi_ - lo_) * v)) - (.05 if lo_ + (hi_ - lo_) * v > .99 else 0))
    ice.sheet(rime, 40, 1, "frost", colour=lambda co: mix("#5d7886", "#ffffff", max(0, min(1, (math.hypot(co.x / 2.62, co.z / 2.16) - .74) * 5))))
for x, z, rad in ((.55, -.75, .46), (-1.1, .35, .34), (1.25, .55, .27)):  # where some has blown, thinner towards its edge
    ice.sheet(lambda u, v: (lambda a, q: (x + math.cos(a) * q * 1.5, TOP + .004 + .006 * (1 - v), z + math.sin(a) * q))(-math.tau * u, v * rad * (1 + .45 * ripple(math.cos(-math.tau * u) * 1.2 + x, math.sin(-math.tau * u) * 1.2 + z, 1.9))), 16, 2, "frost", colour=lambda co: mix("#e9f1f6", "#4a626e", max(0, min(1, 1.25 * math.hypot((co.x - x) / 1.5, co.z - z) / rad - .15))))


def long_crack(points, w0):
    pts = [(points[0][0], points[0][1])]
    for a, b in zip(points, points[1:]):
        for k in (.33, .66, 1):
            pts.append((a[0] + (b[0] - a[0]) * k + own.uniform(-.05, .05), a[1] + (b[1] - a[1]) * k + own.uniform(-.05, .05)))
    n = len(pts) - 1
    for i in range(n):
        s = streak(pts[i], pts[i + 1], w0 * (1 - i / n) + .0015, w0 * (1 - (i + 1) / n) + .0015)
        ice.mesh([(x, TOP + .0045, z) for x, z in s], [(3, 2, 1, 0)], "crack_line", closed=False)


long_crack([(-1.95, .75), (-.7, .25), (.45, .35), (1.7, 1.15)], .009)
long_crack([(-.7, .25), (-.45, -.7), (.05, -1.6)], .006)
long_crack([(.45, .35), (1.3, -.35), (2.1, -.55)], .005)
# A leaf that came down on the wrong day. The ice has closed over it.
lx, lz, turn_ = -1.55, -.45, .7
LOBES = [(0, -.10), (.028, -.052), (.075, -.058), (.062, -.022), (.112, .012), (.068, .022), (.080, .064), (.036, .048), (.030, .098), (0, .135)]
o = LOBES + [(-x, y) for x, y in LOBES[-2:0:-1]]
o = [(lx + x * math.cos(turn_) - y * math.sin(turn_), lz + x * math.sin(turn_) + y * math.cos(turn_)) for x, y in o]
ice.mesh([(x, TOP + .004, z) for x, z in o], [tuple(range(len(o)))[::-1]], "quilt", closed=False, colour="#8d4a24")
for tip in (0, 4, 8, 9, 10, 14):
    s = streak((lx - .02 * math.sin(turn_), lz + .02 * math.cos(turn_)), o[tip] if tip else (lx + .17 * math.sin(turn_), lz - .17 * math.cos(turn_)), .0016, .0007)
    ice.mesh([(x, TOP + .0075, z) for x, z in s], [(3, 2, 1, 0)], "quilt", closed=False, colour="#4f2713")

# Icicles: the drip off the beam over the rail has set. Some of them come away in the hand.
def icicle(p, at, long, thick, seed, seg=10, step=.027, core=True):
    """Thick where it hangs, rippled in rings as every real one is, a little bent, and with the last drop still on its tip."""
    x0, y0, z0 = at
    bend = lambda k: (x0 + thick * (.30 * math.sin(k * 2.6 + seed * 1.7) - .30 * math.sin(seed * 1.7)), z0 + thick * .26 * math.sin(k * 3.1 + seed))
    fat = lambda k: .0017 + (thick - .0017) * max(0, 1 - k) ** .80
    line = [(0, thick * 1.42), (.010 / long, thick * 1.20), (.024 / long, thick * 1.02)]
    rings_ = round((long - .034) / step)
    for i in range(rings_):              # each ring swells slowly and is drawn in quickly
        for f_, out in ((.62, 1.075), (1.0, .915)):
            k = (.030 + (long - .036) * (i + f_) / rings_) / long
            line.append((k, fat(k) * (out + .05 * math.sin(i * 2.3 + seed * 5))))
    line += [(1 - .0052 / long, .0015), (1 - .0036 / long, .0027), (1 - .0016 / long, .0029), (1 - .0003 / long, .0016)]
    loft(p, [[(x + c * (1 + .10 * noise.noise(Vector((c * 90, k * 9, s * 90 + seed)))), y0 - k * long, z + s) for c, s in ((rad * math.cos(math.tau * j / seg), rad * math.sin(math.tau * j / seg)) for j in range(seg))]
             for k, rad in line for x, z in (bend(k),)], "ice_clear", (True, True))
    # A second skin in the first makes it milky towards its middle.
    p.tube([(bend(k)[0], y0 - k * long, bend(k)[1]) for k in (.016 / long, .2, .45, .7)], [fat(k) * m_ for k, m_ in ((.016 / long, .74), (.2, .70), (.45, .62), (.7, .30))], "ice_clear", seg=6 if core else 4, _smooth=True)
    # Down the middle the white of the air that was shut in, thinning out, and a few bubbles after it. It is bluer here than it is to
    # look: the only light that gets to it is the porch's, which would have it the colour of a match.
    white = lambda co: mix("#6aa0dc", "#a4d2fc", max(0, min(1, .62 + .9 * noise.noise(co * 60))))
    stops = 6 if core else 4
    pts = [(.012 / long + (.40 - .012 / long) * j / stops) for j in range(stops + 1)]
    p.tube([(bend(k)[0], y0 - k * long, bend(k)[1]) for k in pts], [fat(k) * (.05 + .30 * math.sin(math.pi * (.04 + .92 * j / stops) ** .75)) * (1 + .16 * math.sin(j * 2.2 + seed)) for j, k in enumerate(pts)], "frost", seg=6 if core else 4, _smooth=True, colour=white)
    for j in range(5 if core else 0):
        k = .47 + .085 * j
        x, z = bend(k)
        p.lathe([(0, -.0026), (.0010 - .0001 * j, 0), (0, .0036)], (x + .0010 * math.sin(j * 2.4), y0 - k * long, z + .0010 * math.cos(j * 2.4)), "frost", 5, caps=False)


edge = lambda z: under(PX, z) - .064 - .0645
for i, (z, long) in enumerate(((.60, .31), (3.30, .35))):
    p = r.part("icicle", (PX, edge(z), z), grab=dict(name="Icicle", mass=.12, tags_out=["Cold", "Freezer"], tip=[0, -long * .75, 0], radius=.09, sounds=["tink_0", "tink_2"], home_after=60),
               touch=dict(sounds=["tink_0", "tink_1"], volume=.3), loose=True)
    icicle(p, (0, 0, 0), long, .021, i)
more = r.part("icicles", loose=True, lm=0)
for i, (z, long) in enumerate(((.52, .13), (.67, .18), (3.20, .19))):
    icicle(more, (PX + .012 * (-1) ** i, edge(z), z), long, .015, i + 3, 6, .034, False)

# -- a poker, one end of which has been in the fire ---------------------------------------------------------------------

h0, h1 = Vector((-.34, .069, .515)), Vector((.27, .066, .485))  # across the front of the hearth
way = (h1 - h0).normalized()
pk = r.part("poker", tuple(m2 @ h0), (0, 82 + math.degrees(math.atan2(way.x, way.z)), 0), turned=True, loose=True,
            grab=dict(name="Poker", mass=.8, tags_out=["Fire", "Hot", "Weapon", "Damage", "DamageBlunt"], tip=[0, 0, .60], radius=.06, sounds=["metal_1", "metal_2"], home_after=90))
pk.lathe([(0, .018), (.0070, .019), (.0105, .025), (.0098, .036), (.0118, .060), (.0128, .090), (.0112, .125), (.0090, .146), (.0102, .156), (.0088, .160)], (0, 0, 0), "turned", 10, (90, 0, 0), caps=False)
pk.lathe([(.0110, -.005), (.0122, -.002), (.0122, .005), (.0095, .010), (.0066, .015)], (0, 0, .162), "brass_dull", 10, (90, 0, 0), caps=False)
ring(pk, (0, 0, .0085), (.0075, 0, 0), (0, 0, .0105), .0018, "iron", 16, 5)  # to hang it up by
pk.tube([(0, 0, .17), (0, 0, .225)], .0062, "iron", seg=6, caps=False)
# Square there, and twisted while it was hot.
loft(pk, [[(math.cos(a) * .0088, math.sin(a) * .0088, .220 + .165 * k / 14) for a in (math.tau * (j / 4 + k / 14 * 1.75) for j in range(4))] for k in range(15)], "iron")
pk.tube([(0, 0, .380), (0, 0, .575), (0, 0, .604)], [.0062, .0062, .0070], "iron", seg=6, caps=False)
pk.tube([(0, 0, .604), (0, 0, .618), (0, 0, .632), (0, 0, .641)], [.0070, .0074, .0050, .0012], "ember_glass", seg=6, uv_all=(.012, .5))
pk.curve([(0, 0, .545), (0, .016, .562), (0, .030, .556), (0, .034, .542)], [.006, .006, .005, .003], "iron", seg=6, steps=2)

# A photograph, by the stove, where everybody who comes in goes first. The server says which.
r.spot("art", W(pk, 4).q(.86, 1.52, 0), (0, along(plan[4], plan[5], 0)[2], 0), name="photo", size=[.50, .89])

# -- what a rug leaves -----------------------------------------------------------------------------------------------------

AT = (-.02, 0, 3.12)
f.ash(r, AT, .70, 6, "rug_ash", wood=False)
ra = In(next(p for p in r.parts if p.name == "rug_ash"), (-AT[0], -AT[1], -AT[2]))
for k, keep in ((13, 0), (11, .10), (9, .13), (7, .16)):  # what is left of the plait: less of it, and blacker, further in
    out, m = (k + 1) / n_rug, round(12 + 58 * (k + 1) / n_rug)
    for j in range(m):
        burnt_ = .5 + noise.noise(Vector((math.cos(math.tau * j / m) * 1.8, math.sin(math.tau * j / m) * 1.8, 4.4 + (13 - k) * .7)))
        if burnt_ < .47 + keep:
            continue
        x, y, z = plait(k, m, j, .5, .5)
        if math.hypot(x - AT[0], z - AT[2]) < .62:  # under the ash
            continue
        ra.sheet(lambda u, v: plait(k, m, j, u, v), 1, 2, "quilt", colour=mix(RAGS[(n_rug - 1 - k) % 6][(j * 7 + j // 3) % 3], "#1d1917", max(.25 if k == 13 else .72, min(.93, 1.9 - 2.4 * (burnt_ - keep)))))
# Books stand close, and so do the stuffed things: what is between and inside them nobody sees.
for p in r.parts:
    if p.name in ("shelf_things", "bookcase", "armchair", "desk_chair", "window_seat"):
        for e in bmesh.ops.triangulate(p.bm, faces=p.bm.faces[:], quad_method="SHORT_EDGE")["edges"]:
            e[p.soft] = 1
        p.bm.normal_update()
        bmesh.ops.delete(p.bm, geom=p._unseen(p.bm), context="FACES")
r.save()
