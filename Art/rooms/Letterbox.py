"""The inside of letterbox 108 in the hall, for Wist, who lives in it. Nobody is made small: everything in here is made twenty-four
times larger than it is, so that somebody stands in it as if they were seven centimetres tall.

A stamp is as tall as a chair, a matchbox is a table, and the picture side of a postcard is a rug. The whole front of the box is its door,
as it is out there: it hangs on the left as you come in, stands ajar, and has the slot in it. The way in and out is round its edge.

K is that scale. Rooms/Letterbox/Textures are made by Letterbox/make_textures.py."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import furniture as f
from kit import Room, mix, place, rgb, through
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt
from shell import along

r = Room("Letterbox", seed=1080, tidy=True)
r.rig["doorless"] = True
rng = r.random
K = 24
mm = K / 1000                       # a millimetre of the hall

# -- what it is made of ---------------------------------------------------------------------------------------------------------------------
r.mat("box_paint", "#ffffff", tex="sheetmetal", tile=2.6, gloss=.42, relief=.8)
r.mat("box_brass", "#d8b67e", tex="oldbrass", tile=2.4, metal=.75, gloss=.58, relief=.6, glossfromtex=1)
r.mat("bright_brass", "#dcb064", tex="oldbrass", tile=1.1, metal=.85, gloss=.70, relief=.4, glossfromtex=1)
r.mat("wire", "#c9ccd0", tex="lead", tile=.5, metal=.95, gloss=.72, relief=.3)
r.mat("paper", "#ffffff", tex="paper", tile=1.1, gloss=.10, relief=.7, wrap=.25)
r.mat("brown_paper", "#ffffff", tex="kraft", tile=1.2, gloss=.12, relief=.9)
r.mat("string", "#c9a878", tex="twine", gloss=.08, wrap=.4, relief=1)
r.mat("thread_", "#ffffff", tex="twine", gloss=.12, wrap=.4, relief=1)
r.mat("cotton", "#ffffff", tex="cotton", tile=.62, gloss=.06, wrap=.5, relief=.8)
r.mat("kerchief", "#ffffff", tex="kerchief", gloss=.06, wrap=.5, relief=.7)
r.mat("wax", "#ffffff", tex="wax", tile=.6, gloss=.46, wrap=.4, relief=.7)
r.mat("lacquer_", "#ffffff", tex="lead", tile=.7, gloss=.66, relief=.6)
r.mat("wood_", "#ffffff", tex="splint", tile=.5, gloss=.16, relief=.6)
r.mat("rubber", "#ffffff", tex="wax", tile=.4, gloss=.26, relief=.5)
r.mat("airmail", "#ffffff", tex="airmail", tile=.46, gloss=.12, wrap=.6)
r.mat("bubbles", "#e9f0ee", shader="Glass", alpha=.24, gloss=.96)
r.mat("cellophane", "#e4eef0", shader="Glass", alpha=.09, gloss=.97)
for art in ("stamps", "postcard", "letters", "letter_wist", "letter_ceri", "linings", "cards", "matchlabel"):
    r.mat("art_" + art, "#ffffff", tex=art + "_x", gloss=.14 if art not in ("postcard", "matchlabel") else .34)
r.mat("felt_ink", "#26344f", tex="cotton", tile=.3, gloss=.30, relief=1)
r.mat("wet_ink", shader="Fogged", props={"_Color": "#1b2747@0.9", "_Chalk": 1})
r.mat("tea", "#7a3a12", gloss=.92)
r.mat("crumbly", "#ffffff", tex="biscuit", tile=.15, gloss=.08, relief=1.2, wrap=.3)
r.mat("postmark", "#ffffff", tex="postmark_cut", cutout=.5, gloss=.2, relief=False)
r.mat("petal_", "#ffffff", tex="paper", tile=.5, gloss=.16, wrap=.7, relief=.8)
r.mat("glassine", "#fff4dc", tex="paper", tile=.9, glow="#ffd8a4", power=.82, gloss=.3, relief=.5)
r.mat("led", "#fff6e2", glow="#ffd08a", power=1.0, gloss=.8)
r.mat("hall_out", "#000000", glow="#ffffff", glowtex="hall_x", power=.95, gloss=0)
r.mat("next_box", "#12283a", gloss=.5)
r.mat("beam_", shader="Beam", props={"_Color": "#ffe2b0*0.10", "_Length": 6.4, "_Soft": 2.2})

# -- where things are -----------------------------------------------------------------------------------------------------------------------------
H = 6.0
LOW = [(2.06, .00), (1.90, 4.98), (-2.02, 4.80), (-2.12, .02)]         # its corners at the floor, anticlockwise from above
HIGH = [(1.98, .02), (2.04, 4.90), (-2.12, 4.94), (-2.02, .00)]         # and at the top: it has been leaned on
RIGHT, FAR, LEFT, FRONT = range(4)
lid_at = lambda x, z: 5.74 + .035 * x - .02 * z + .05 * noise.noise(Vector((x * .5, z * .5, 7)))


def W(i, s, y, out=0.0):
    """A place on wall i, s metres along it at the floor, and out from it. The metal is not flat, and whatever lies on it follows."""
    t = y / H
    a, b = (Vector(LOW[k % 4]).lerp(Vector(HIGH[k % 4]), t) for k in (i, i + 1))
    k = s / math.dist(LOW[i], LOW[(i + 1) % 4])
    q, d = a.lerp(b, k), (b - a).normalized()
    keep = max(0, min(1, 4 * k * (1 - k) * 2.2))                        # a corner is stiff
    out += .055 * keep * noise.noise(Vector((k * 2.1 + i * 7, y * .42, 3.3))) + .018 * keep * noise.noise(Vector((k * 6 + i * 3, y * 1.3, 8)))
    return Vector((q.x - d.y * out, y, q.y + d.x * out))


def frame(x, y, z, at):
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = at
    return m


def M(i, s, y, out=0.0, roll=0.0):
    """The same place, with +z out of the wall and +y up it."""
    e = .12
    x = (W(i, s + e, y, out) - W(i, s - e, y, out)).normalized()
    y_ = W(i, s, y + e, out) - W(i, s, y - e, out)
    z = x.cross(y_).normalized()
    return frame(x, z.cross(x), z, W(i, s, y, out)) @ Matrix.Rotation(math.radians(roll), 4, "Z")


def facing(n, at):
    """There, with +y along n: what a lathe wants."""
    n = n.normalized()
    x = n.orthogonal().normalized()
    return frame(x, n, x.cross(n), at)


def euler(m):
    """The kit's three angles for a turn."""
    m = m.to_3x3().normalized()
    if abs(m[1][2]) > .99999:
        return -90 * math.copysign(1, m[1][2]), math.degrees(math.atan2(-m[2][0], m[0][0])), 0
    return (math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


LONG = [math.dist(LOW[i], LOW[(i + 1) % 4]) for i in range(4)]

# -- how it is made -------------------------------------------------------------------------------------------------------------------------------------
def leaf(p, fn, nu, nv, front, back="paper", thick=.007, box=(0, 0, 1, 1), size=None, colour=None, under=None, m=None, soft=60, lies=None):
    """A piece of paper, with a thickness. fn(u, v) is where its face is; it faces as Part.sheet does. front takes box out of its picture
    if that has one of its own, or is laid by the metre, starting anywhere, if size says how large the sheet is. thick may be fn(u, v).
    lies(u, v): whether it lies on something there, so that nobody sees its back."""
    deep = thick if callable(thick) else lambda u, v: thick
    thick = deep(.5, .5)
    m = m or Matrix()
    g = [[m @ Vector(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    n = {}
    for i in range(nu + 1):
        for j in range(nv + 1):
            du, dv = g[min(nu, i + 1)][j] - g[max(0, i - 1)][j], g[i][min(nv, j + 1)] - g[i][max(0, j - 1)]
            c = dv.cross(du)
            n[i, j] = c.normalized() if c.length > 1e-12 else Vector((0, 1, 0))
    ou, ov = rng.random(), rng.random()
    w = sum((g[i + 1][0] - g[i][0]).length for i in range(nu))
    h = sum((g[0][j + 1] - g[0][j]).length for j in range(nv))

    def one(mat, faces, at, uv_of, colour):
        b = bmesh.new()
        uv, made = b.loops.layers.uv.new("UVMap"), {}
        for q in faces:
            f_ = b.faces.new([made.get(k) or made.setdefault(k, b.verts.new(at(k))) for k in q])
            for l, k in zip(f_.loops, q):
                l[uv].uv = uv_of(k)
        p._take(b, mat, Matrix(), uv="keep", colour=colour, soft_to=soft)
    tile = r.tiles(front)
    lay = (lambda k: (ou + k[0] / nu * size[0] / tile[0], ov + k[1] / nv * size[1] / tile[1])) if size else (lambda k: (box[0] + k[0] / nu * (box[2] - box[0]), box[1] + k[1] / nv * (box[3] - box[1])))
    quads = [((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)) for i in range(nu) for j in range(nv)]
    one(front, quads, lambda k: g[k[0]][k[1]], lay, colour)
    bt = r.tiles(back)
    seen = {(a, b) for q in quads for a, b in zip(q, q[1:] + q[:1])}
    rim = [((*b, 1), (*a, 1), (*a, 0), (*b, 0)) for a, b in seen if (b, a) not in seen]
    rim.sort()
    one(back, [tuple((*k, 0) for k in q[::-1]) for q in quads if not (lies and all(lies(a / nu, b / nv) for a, b in q))] + rim, lambda k: g[k[0]][k[1]] - n[k[0], k[1]] * deep(k[0] / nu, k[1] / nv) * (1 - k[2]),
        lambda k: (ou + k[0] / nu * w / bt[0] + k[2] * thick / bt[0], ov + k[1] / nv * h / bt[1]), under if under is not None else colour)


def pinched(thick, edge=.22):
    """How thick an envelope is that has something in it: all of that in the middle, and at its edges only its own two sheets."""
    return lambda u, v: thick * (1 - (1 - edge) * max(abs(2 * u - 1), abs(2 * v - 1)) ** 7)


def tin(p, w, d, steps, mat, middle=(0, 0, 0), corner=.06, turn=5, **kw):
    """Something pressed out of sheet metal, with round corners: steps are (how far in from its edge, how high), all the way
    from the middle of one side of it round to the middle of the other."""
    rings = []
    for inset, y in steps:
        k = max(.004, corner - inset)
        x, z = w / 2 - inset - k, d / 2 - inset - k
        rings.append([Vector(middle) + Vector((sx * x + k * math.cos(a), y, sz * z + k * math.sin(a)))
                      for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in (math.radians(a0 + 90 * i / turn) for i in range(turn + 1))])
    p.loft(rings, mat, soft=False, **kw)


def cell(cols, rows, k, inset=.004):
    """One square of a sheet of pictures, counted along the top row first."""
    i, j = k % cols, k // cols
    return (i / cols + inset, 1 - (j + 1) / rows + inset, (i + 1) / cols - inset, 1 - j / rows - inset)


def standing(w, h, bump=lambda u, v: 0):
    """A sheet upright, its foot at the origin, facing +z, with its picture the right way round."""
    return lambda u, v: ((.5 - u) * w, v * h, bump(u, v))


def lying(w, h, bump=lambda u, v: 0):
    """A sheet on its back, its middle at the origin."""
    return lambda u, v: ((u - .5) * w, bump(u, v), (v - .5) * h)


def curl(k, seed=0, corner=1.6):
    """What the corners of a sheet do when they have been handled: each comes up by some part of k."""
    own = random.Random(seed)
    c = [own.uniform(.15, 1) * k for _ in range(4)]
    wave = own.uniform(0, 9)
    return lambda u, v: sum(a * max(0, 1 - (abs(u - x) + abs(v - y)) * corner) ** 2 for a, (x, y) in zip(c, ((0, 0), (1, 0), (0, 1), (1, 1)))) + .10 * k * (noise.noise(Vector((u * 2 + wave, v * 2, seed))) + .5)


def cord(p, points, rad, colour="#ffffff", mat="string", seg=6, lay=1.0, eased=True, **kw):
    """String, with the twist in it to scale. eased: it goes round a corner and is not mitred there, which would pull its twist
    askew all the way to the next one."""
    n = len(p.bm.faces)
    if eased and isinstance(rad, (int, float)):
        q = [Vector(v) for v in points]
        ring = (q[0] - q[-1]).length < 1e-5
        q, out = q[:-1] if ring else q, []
        for i, v in enumerate(q):
            if not ring and i in (0, len(q) - 1):
                out.append(v)
                continue
            a, b = v - q[i - 1], q[(i + 1) % len(q)] - v
            if min(a.length, b.length) > 6 * rad and a.angle(b) > .5:
                c0, c1 = v - a.normalized() * 1.7 * rad, v + b.normalized() * 1.7 * rad
                out += [c0, (c0 + v * 2 + c1) / 4, c1]
            else:
                out.append(v)
        points = [*out, out[0]] if ring else out
    p.tube(points, rad, mat, seg, _smooth=True, colour=colour, **kw)
    big = max(rad) if isinstance(rad, (list, tuple)) else rad
    p.bm.faces.ensure_lookup_table()
    for f_ in p.bm.faces[n:]:
        for l in f_.loops:
            l[p.uv].uv.y /= math.tau * big * lay


def bow(p, m, k=1.0, rad=.014, colour="#ffffff", seed=1):
    """The knot on a parcel, in the plane of m with +z towards you, and what is left of the string."""
    own = random.Random(seed)
    P = lambda *q: m @ (Vector(q) * k)
    for s in (-1, 1):
        cord(p, through([P(0, 0, .020), P(s * .07, .045, .040), P(s * .17, .055, .030), P(s * .195, .005, .022), P(s * .12, -.030, .020), P(s * .02, -.004, .032)], steps=4)[0], rad * k, colour)
        x, y = s * own.uniform(.10, .15), -own.uniform(.19, .27)
        end = P(x, y, .012)
        cord(p, through([P(0, 0, .030), P(s * .045, -.05, .034), P(x * .7, y * .6, .016), end], steps=4)[0], rad * k, colour)
        for a in (-.5, 0, .5):                                                       # it frays
            p.tube([end, end + (P(x * 1.1 + a * .035, y - .035, .012) - m.translation - (end - m.translation))], [rad * k * .5, rad * k * .15], "string", 4, colour=colour)
    p.ball(.026 * k, P(0, 0, .024), "string", (1.1, .85, .8), 10, euler(m), colour=colour)


def clip(p, m, long=.80, wide=.19, rad=.017, mat="wire", open_=0.0, fine=False):
    """A paper clip, flat in m's x and y, its middle there. open_: how far the inner loop stands off."""
    w, l = wide / 2, long / 2
    arc = lambda cx, cy, rr, a0, a1, n=16 if fine else 7: [(cx + rr * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + rr * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    pts = [(w, l * .30, 0)]
    pts += [(x, y, 0) for x, y in arc(0, -l + w, w, 0, -180)]
    pts += [(x, y, 0) for x, y in arc(-w * .10, l - w * .90, w * .90, 180, 0)]
    q = [(x, y, 1) for x, y in arc(w * .08, -l * .62 + w * .72, w * .72, 0, -180)]
    q += [(-w * .64, l * .42, 1)]
    out = [m @ Vector((x, y, z * open_ * (.4 + .6 * (y + l) / (2 * l)) + z * rad * .2)) for x, y, z in pts + q]
    p.tube(out, rad, mat, 14 if fine else 7, _smooth=True, ends="round")


def tack(p, m, rad=.055, mat="bright_brass", deep=.05):
    """A drawing pin, its head at m, facing +z."""
    p.lathe([(rad * .16, -deep), (rad * .16, -.001), (rad, -.001), (rad * 1.02, .006), (rad * .92, .015), (rad * .5, .024), (0, .026)], tuple(m.translation), mat, 16, euler(m @ Matrix.Rotation(math.pi / 2, 4, "X")), caps=False)


def perforated(w, h, across=11, deep=.017):
    """The outline of a stamp, anticlockwise from its lower left as (x, y) about its middle; a plain one inside it, with a point for each
    tooth; and which point of the one each of the other goes with."""
    out, plain, at = [], [], []
    within = lambda q: Vector((max(-w / 2 + 2.5 * deep, min(w / 2 - 2.5 * deep, q.x)), max(-h / 2 + 2.5 * deep, min(h / 2 - 2.5 * deep, q.y))))
    down = max(3, round(across * h / w))
    for n, a, b in ((across, (-w / 2, -h / 2), (w / 2, -h / 2)), (down, (w / 2, -h / 2), (w / 2, h / 2)), (across, (w / 2, h / 2), (-w / 2, h / 2)), (down, (-w / 2, h / 2), (-w / 2, -h / 2))):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        inward = Vector((-d.y, d.x))
        step = (b - a).length / n
        for i in range(n):
            c = a + d * step * (i + .5)
            if i == 0:
                at.append(len(out))
                out.append(a)
                plain.append(within(a))
            if i in (0, n - 1):
                continue                                                       # a corner keeps its width
            for q in (-1, -.74, 0, .74, 1):                                          # half a hole
                on = c + d * step * .34 * q
                if q == -1:
                    at.append(len(out))
                    plain.append(within(on))
                out.append(on + inward * deep * math.sqrt(max(0, 1 - q * q)))
    return out, plain, at


def stuck(p, m, k, w=.60, h=.72, bend=.03, seed=0, thick=.008, across=11):
    """Stamp k of the sheet, its middle at m, facing +z. It is cut out of a fan, so that it can bend."""
    own = random.Random(seed + k)
    ring, plain, teeth = perforated(w, h, across, .017 if w > .35 else .010)
    lean = own.uniform(-.6, .6)
    z = lambda x, y: bend * ((x * math.cos(lean) + y * math.sin(lean)) / (w / 2)) ** 2
    u0, v0, u1, v1 = cell(3, 3, k, .0)
    b, c = bmesh.new(), bmesh.new()
    uv, uv2 = b.loops.layers.uv.new("UVMap"), c.loops.layers.uv.new("UVMap")
    n, few = len(ring), len(teeth)
    rows = [[tuple(q) for q in ring], [tuple(q) for q in plain], [(q.x * .45, q.y * .45) for q in plain]]
    for bm, way, off in ((b, 1, 0), (c, -1, -thick)):
        L, last = bm.loops.layers.uv.active, 2 if way > 0 else 1
        vs = [[bm.verts.new((x, y, z(x, y) + off)) for x, y in row] for row in rows[:last + 1]] + [[bm.verts.new((0, 0, off if way > 0 else off - bend))]]                    # its back must not come through its face
        for j in range(last + 1):
            for i in range(few):
                e = (i + 1) % few
                if j == 0:
                    q = [vs[0][t % n] for t in range(teeth[i], (teeth[e] or n) + 1)] + [vs[1][e], vs[1][i]]
                else:
                    q = [vs[j][i], vs[j][e], vs[j + 1][e], vs[j + 1][i]] if j < last else [vs[j][i], vs[j][e], vs[j + 1][0]]
                f_ = bm.faces.new(q[::way])
                for l in f_.loops:
                    x, y = l.vert.co.x, l.vert.co.y
                    l[L].uv = (u0 + (.5 - x / w) * (u1 - u0), v0 + (.5 + y / h) * (v1 - v0)) if way > 0 else (x, y)
        if way < 0:
            top = [bm.verts.new((x, y, z(x, y))) for x, y in rows[0]]
            for i in range(n):
                e = (i + 1) % n
                f_ = bm.faces.new([vs[0][i], vs[0][e], top[e], top[i]])
                for l in f_.loops:
                    l[L].uv = (l.vert.co.x, l.vert.co.y)
    b.normal_update()
    if sum((f_.normal.z for f_ in b.faces)) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
        bmesh.ops.reverse_faces(c, faces=c.faces[:])
    p._take(b, "art_stamps", m, uv="keep", soft_to=60)
    p._take(c, "paper", m, uv="keep", colour="#efe6d2", soft_to=30)
    return z


def inked(p, m, z, w, h, at, rad, turn=0.0):
    """What a post office does to a stamp: its ring, rad wide each way, with the middle of that at the point at of stamp m, and the waves on
    the right of it. It lies on the stamp however that bends, and stops short of its teeth."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    edge = .034 * w / .46
    X, Y = w / 2 - edge, h / 2 - edge
    c, s = math.cos(turn), math.sin(turn)
    made = {}

    def on(x, y):
        """Where in the picture that is: from -1.15 to 3.75 along, and 1.15 up and down, from the middle of the ring."""
        dx, dy = (at[0] - x) / rad, (y - at[1]) / rad
        return (dx * c + dy * s + 1.15) / 4.9, (dy * c - dx * s + 1.15) / 2.3
    n = 7
    for i in range(n):
        for j in range(n):
            q = [(X * (2 * a / n - 1), Y * (2 * b_ / n - 1)) for a, b_ in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            t = [on(*v) for v in q]
            if min(a for a, _ in t) < 0 or max(a for a, _ in t) > 1 or min(a for _, a in t) < 0 or max(a for _, a in t) > 1:
                if max(a for a, _ in t) < 0 or min(a for a, _ in t) > 1 or max(a for _, a in t) < 0 or min(a for _, a in t) > 1:
                    continue
            f_ = b.faces.new([made.get(v) or made.setdefault(v, b.verts.new((*v, z(*v) + .0034))) for v in q])
            for l, a in zip(f_.loops, t):
                l[uv].uv = a
    if b.faces:
        p._take(b, "postmark", m, uv="keep", soft_to=30)


def level(p, outline, holes, at_, mat, more=(), **kw):
    """A flat face with holes in it, looking up. outline and holes: rings of (x, z); more: places that are in it too; at_(x, z): where each
    of them is. Gives nothing for what is inside a hole."""
    pts, edges = [], []
    for ring in (outline, *holes):
        n = len(pts)
        pts += [Vector(q) for q in ring]
        edges += [(n + i, n + (i + 1) % len(ring)) for i in range(len(ring))]
    pts += [Vector(q) for q in more]
    co, _, tris, *_ = delaunay_2d_cdt(pts, edges, [], 1, 1e-6)

    def within(q, ring):
        return sum((a[1] > q.y) != (b[1] > q.y) and q.x < a[0] + (q.y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]) for a, b in zip(ring, [*ring[1:], ring[0]])) % 2
    keep = []
    for t in tris:
        mid = (co[t[0]] + co[t[1]] + co[t[2]]) / 3
        if within(mid, outline) and not any(within(mid, ring) for ring in holes):
            a, b, c = (co[i] for i in t)
            keep.append(t if (b - a).cross(c - a) < 0 else t[::-1])                        # as Part.sheet has it: x, then z, looks down
    p.mesh([at_(q.x, q.y) for q in co], keep, mat, closed=False, **kw)


def bundle(p, at, size, n, yaw=0, seed=0, tie=True, tints=("#efe4cc", "#e6d6b4", "#d9c3a6", "#c3cfd0", "#f1ead9", "#cfd3b8", "#d8b49c"), string="#ffffff", loose_=.012, turn=1.6, books=False):
    """Letters in a pile, tied with string: at is the middle of its foot, size wide, high, deep. It gives the top of it.
    books: booklets of stamps instead, two covers and what is between them."""
    own = random.Random(seed)
    w, h, d = size
    n = n if books else round(n * 1.7)
    share = [own.uniform(.7, 1.3) for _ in range(n)]                          # some have more to say than others
    share = [h * s / sum(share) for s in share]
    m0 = place(at, (0, yaw, 0))
    y = 0
    for k, each in enumerate(share):
        a = own.uniform(-turn, turn)
        kk = own.uniform(.955, 1)
        x, z = own.uniform(-loose_, loose_), own.uniform(-loose_, loose_)
        tint = own.choice(tints)
        kraft = own.random() < .16
        m = m0 @ place((x, y, z), (0, a, 0))
        t = each * .985
        y += each
        e = euler(m)
        if books:
            c = .010
            for y_ in (c / 2, t - c / 2):
                p.box((w * kk, c, d * kk), tuple(m @ Vector((0, y_, 0))), "paper", e, bevel=.003, colour=tint)
            p.box((c, t - .004, d * kk), tuple(m @ Vector((-w * kk / 2 + c / 2 - .005, t / 2, 0))), "paper", e, bevel=.003, colour=tint)
            p.box((w * kk - .022, t - 2 * c + .002, d * kk - .024), tuple(m @ Vector((0, t / 2, 0))), "paper", e, bevel=0, colour="#e9dec4")
            continue
        # A front and a back pasted together round the edge, so that each is thin there and fat with its letter in the middle.
        rows = []
        for y_, k_ in ((0, .945), (t * .20, .975), (t * .45, 1), (t * .55, 1), (t * .80, .975), (t, .945)):
            inset = (1 - k_) * .8
            rows.append([m @ Vector((sx * (w / 2 * kk - inset * w / 2), y_, sz * (d / 2 * kk - inset * w / 2))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        mat, tint = ("brown_paper", "#efdcc0") if kraft else ("paper", tint)
        p.loft(rows, mat, soft=False, colour=tint)
        if k == n - 1:                                                        # the last lies on its face: its flap, and the two that this is pasted to
            fw, fd = w * .93 * kk, d * .93 * kk
            long = fw >= fd
            P = (lambda a_, b_, y_: m @ Vector((a_ * fw / 2, t + y_, b_ * fd / 2))) if long else (lambda a_, b_, y_: m @ Vector((b_ * fw / 2, t + y_, a_ * fd / 2)))
            for outline, lift in (([(-.985, .97), (-.985, -.97), (-.02, .05)], .0036), ([(.985, -.97), (.985, .97), (.02, .05)], .0036), ([(-.985, -.985), (.985, -.985), (.09, .10), (0, .17), (-.09, .10)], .0080)):
                q = [P(a_, b_, lift) for a_, b_ in outline]
                p.mesh(q + [P(a_, b_, -.002) for a_, b_ in outline], [tuple(range(len(q))), tuple(range(2 * len(q) - 1, len(q) - 1, -1)), *((i, i + len(q), (i + 1) % len(q) + len(q), (i + 1) % len(q)) for i in range(len(q)))], mat, colour=mix(tint, "#8a6f52", .10 if lift > .004 else .16))
    if tie:
        o = .012
        for long, x in ((True, own.uniform(-.06, .06) * w), (False, own.uniform(-.06, .06) * d)):
            loop = [(x, 0, -d / 2), (x, 0, d / 2), (x, h, d / 2), (x, h, -d / 2)] if long else [(-w / 2, 0, x), (w / 2, 0, x), (w / 2, h, x), (-w / 2, h, x)]
            pts = []
            for q in loop:
                v = Vector(q)
                e = Vector((math.copysign(o, v.x) if not long else 0, math.copysign(o, v.y - h / 2), math.copysign(o, v.z) if long else 0))
                pts.append(m0 @ (v + e))
            cord(p, [*pts, pts[0]], .011, string, seg=6)
    return m0 @ Vector((0, h, 0))


def pad(p, at, size, mat, rot=(0, 0, 0), thick=.42, colour=None, n=12):
    """A cushion: two squares of cloth sewn together with a cord between, and not quite enough in it to fill the corners."""
    m = place(at, rot)
    own = random.Random(round(sum(abs(c) for c in (*at, *rot)) * 1000))
    wave = own.uniform(0, 9)
    tu, tv = p.room.tiles(mat)

    def side(up):
        def f(u, v):
            a, b = -math.cos(math.pi * u) * .4 + (2 * u - 1) * .6, -math.cos(math.pi * v) * .4 + (2 * v - 1) * .6
            fat = max(0, (1 - a * a) * (1 - b * b)) ** .44
            x, z = size / 2 * a * (1 - .10 * (1 - b * b)), size / 2 * b * (1 - .10 * (1 - a * a))
            y = size * thick / 2 * fat * (1 + .14 * noise.noise(Vector((a * 1.6, b * 1.6, wave + up))))
            for ca, cb in ((-1, -1), (-1, 1), (1, -1), (1, 1)):                    # it puckers at the corners
                far = math.hypot(a - ca, b - cb)
                y += .030 * size * fat * math.sin(math.atan2((b - cb) * cb, (a - ca) * ca) * 9 + wave) * math.exp(-((far - .45) / .28) ** 2)
            return m @ Vector((x, up * y, z))
        return f
    more = dict(uv_scale=(size / tu, size / tv), soft_to=180, colour=colour)
    p.sheet(lambda u, v: side(1)(1 - u, 1 - v), n, n, mat, **more)
    p.sheet(lambda u, v: side(-1)(1 - u, v), n, n, mat, **more)
    f = side(1)
    seam = [f(i / n, 0) for i in range(n)] + [f(1, i / n) for i in range(n)] + [f(1 - i / n, 1) for i in range(n)] + [f(0, 1 - i / n) for i in range(n)]
    p.tube([*seam, seam[0]], size * .013, mat, seg=5, _smooth=True, colour=colour)


def seal(p, at, rad, colour, seed=1, rot=(0, 0, 0), emblem="sun", k=1.0):
    """Wax that was poured, and pressed with something round before it had set. It lies on y = 0, k is how thick it is for that."""
    own = random.Random(seed)
    m = place(at, rot)
    n = 40
    wob = [1 + .055 * math.sin(3 * a + own.uniform(0, 6)) + .035 * math.sin(5 * a + seed) + .02 * math.sin(9 * a + seed * 2) for a in (math.tau * i / n for i in range(n))]
    t = rad * .17 * k
    ring = lambda q, y, w=1.0: [m @ Vector((math.cos(math.tau * i / n) * rad * q * (1 + (wob[i] - 1) * w), y * (1 + (wob[i] - 1) * .4 * w), math.sin(math.tau * i / n) * rad * q * (1 + (wob[i] - 1) * w))) for i in range(n)]
    p.loft([ring(.955, 0), ring(1, t * .28), ring(1.0, t * .62), ring(.955, t * .92), ring(.88, t), ring(.80, t * .86, .3), ring(.765, t * .50, 0), ring(.74, t * .45, 0), ring(.70, t * .46, 0), ring(.68, t * .60, 0), ring(.655, t * .60, 0), ring(.635, t * .46, 0), ring(.3, t * .43, 0), [m @ Vector((0, t * .42, 0))]], "wax", colour=colour)
    y0 = t * .40

    def raised(outline, high):
        q = [Vector((x * rad, 0, z * rad)) for x, z in outline]
        mid = sum(q, Vector()) / len(q)
        p.loft([[m @ (a + Vector((0, y0, 0))) for a in q], [m @ (a.lerp(mid, .05) + Vector((0, y0 + high * .7, 0))) for a in q], [m @ (a.lerp(mid, .16) + Vector((0, y0 + high, 0))) for a in q]], "wax", colour=colour)
    if emblem == "sun":
        raised([(math.cos(math.tau * i / 20) * .21, math.sin(math.tau * i / 20) * .21) for i in range(20)], t * .34)
        for i in range(12):
            a, far = math.tau * i / 12, .50 if i % 2 else .42
            raised([(math.cos(a + w) * q, math.sin(a + w) * q) for w, q in ((-.17, .26), (0, far), (.17, .26))], t * .28)
    else:
        for i in range(6):
            a = math.tau * i / 6
            c = (math.cos(a) * .27, math.sin(a) * .27)
            raised([(c[0] + math.cos(a) * math.cos(e) * .155 - math.sin(a) * math.sin(e) * .085, c[1] + math.sin(a) * math.cos(e) * .155 + math.cos(a) * math.sin(e) * .085) for e in (math.tau * j / 12 for j in range(12))], t * .30)
        raised([(math.cos(math.tau * j / 12) * .10, math.sin(math.tau * j / 12) * .10) for j in range(12)], t * .36)
    return t


# -- the box -------------------------------------------------------------------------------------------------------------------------------------------------------
p = r.part("walls", solid=True, smooth_angle=50)
for i in (RIGHT, FAR, LEFT):
    n = LONG[i]
    shade = lambda q: mix("#ffffff", "#9d8f7c", max(0, min(1, .55 * (1 - q.y / .9) + .28 * noise.noise(q * .8))) if q.y < 1.4 else max(0, .22 * noise.noise(q * .6)))
    p.sheet(lambda u, v: W(i, (1 - u) * n, -.02 + v * (H - .1)), 14, 16, "box_paint", uv_scale=(n / 2.6, (H - .1) / 2.6), uv_at=(i * .37, 0), colour=shade)
    # Behind it, where nobody goes, something to keep the light out.
    a, b = Vector(LOW[i]), Vector(LOW[(i + 1) % 4])
    x, z, yaw = along(a, b, n / 2, -.26)
    p.box((n + .7, H + .3, .12), (x, H / 2 - .1, z), "next_box", (0, yaw, 0), bevel=0)
    r.collider((n + .5, H + .4, .3), along(a, b, n / 2, -.13)[0:1] + (H / 2,) + along(a, b, n / 2, -.13)[1:2], (0, yaw, 0))

# Pressed into each side, so that it does not boom: a long shallow bead, round in the corners.
def bead(i, s0, s1, y0, y1, rad=.026):
    c, pts = .34, []
    for (sx, sy), a0 in zip(((s1 - c, y1 - c), (s0 + c, y1 - c), (s0 + c, y0 + c), (s1 - c, y0 + c)), (0, 90, 180, 270)):
        pts += [(sx + c * math.cos(math.radians(a0 + 15 * k)), sy + c * math.sin(math.radians(a0 + 15 * k))) for k in range(7)]
    full = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = max(1, round(math.dist(a, b) / .45))
        full += [W(i, a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, -rad * .35) for k in range(n)]
    p.tube([*full, full[0]], rad, "box_paint", 8, _smooth=True)


for i in (RIGHT, FAR, LEFT):
    bead(i, .42, LONG[i] - .42, 3.05, 5.25)
    bead(i, .64, LONG[i] - .64, 3.27, 5.03, .018)

# Where one sheet turns the corner on to the next it is lapped, and spot-welded every so often.
for i, end in ((RIGHT, 1), (FAR, 1), (LEFT, 0)):
    s0, s1 = (LONG[i] - .30, LONG[i] - .005) if end else (.005, .30)
    p.sheet(lambda u, v: W(i, s1 + (s0 - s1) * u, .02 + v * 5.6, .014 + .010 * math.sin(math.pi * u) ** .3), 4, 14, "box_paint", thick=.022, colour="#e9e4d6")
    for k in range(9):
        m = M(i, (s0 + s1) / 2 + rng.uniform(-.02, .02), .42 + k * .62 + rng.uniform(-.03, .03), .022)
        p.lathe([(.052, -.004), (.050, .004), (.036, .004), (.026, -.001), (0, -.002)], tuple(m.translation), "box_paint", 14, euler(m @ Matrix.Rotation(math.pi / 2, 4, "X")), caps=False, colour="#b59b74")
# What holds it to the wall of the hall: two bolts through the back.
for s in (1.05, 2.95):
    m = M(FAR, s, 4.18, .004)
    e = euler(m @ Matrix.Rotation(math.pi / 2, 4, "X"))
    p.lathe([(.21, 0), (.21, .020), (.19, .034), (.08, .036)], tuple(m.translation), "wire", 26, e, caps=False)
    p.lathe([(.125, .030), (.125, .10), (.108, .118), (0, .118)], tuple(m.translation), "wire", 6, e, caps=False, facets=True)
    p.lathe([(.062, .11), (.062, .20), (.050, .215), (0, .215)], tuple(m.translation), "wire", 14, e, caps=False)

top = r.part("ceiling", smooth_angle=50)
top.sheet(lambda u, v: (-2.3 + 4.6 * u, lid_at(-2.3 + 4.6 * u, 5.15 - 5.3 * v), 5.15 - 5.3 * v), 12, 12, "box_paint", uv_scale=(4.6 / 2.6, 5.3 / 2.6), colour="#d9d2c0")
top.box((5.2, .12, 6.2), (0, 6.02, 2.0), "next_box", bevel=0)
top.box((5.0, .10, 1.30), (0, 5.86, -.66), "next_box", bevel=0)                         # the foot of the box above, and its door
top.sheet(lambda u, v: (-2.02 + 4.04 * u, lid_at(-2.02 + 4.04 * u, 2.62 - .30 * v) - .016 - .012 * math.sin(math.pi * v) ** .4, 2.62 - .30 * v), 12, 4, "box_paint", thick=.02, colour="#cfc7b2")   # a lap
for k in range(8):
    x = -1.75 + .5 * k
    top.lathe([(.050, .003), (.048, -.006), (.030, -.006), (.022, .000), (0, .000)][::-1], (x, lid_at(x, 2.47) - .030, 2.47), "box_paint", 14, caps=False, colour="#b59b74")

p = r.part("floor", smooth_angle=50)
def trodden(q):
    """Whoever lives here walks in the middle; the edges have what blew in."""
    d = min(q.x + 2.08, 2.0 - q.x, 4.9 - q.z, q.z + .5)
    t = max(0, min(1, 1 - (d + .16 * noise.noise(q * 1.9)) / .62))
    return mix("#ffffff", "#5f4f3e", .78 * t * t)
p.sheet(lambda u, v: (-2.2 + 4.36 * u, 0, -.04 + 5.1 * v), 16, 18, "box_brass", uv_scale=(4.36 / 2.4, 5.1 / 2.4), colour=trodden)
p.box((4.5, .24, 5.24), (0, -.150, 2.50), "box_brass", bevel=0, colour="#8f7a5a")
r.collider((4.8, .3, 5.8), (0, -.15, 2.4))
# The lip that its door shuts against, all the way round the front: the edge of the sheet, turned in and turned again.
LIP = [(.02, .020), (-.115, .020), (-.128, .012), (-.128, -.004), (-.115, -.012), (.02, -.012)]           # + is outwards
xl0, xr0, xl1, xr1 = LOW[3][0], LOW[0][0], HIGH[3][0], HIGH[0][0]
ytop = 5.70
front = r.part("lip", smooth_angle=40)
front.sweep(LIP, [(xr0, .0, -.005), (xr1 - .003, ytop, -.005), (xl1 + .003, ytop, -.005), (xl0, .0, -.005)], "box_paint", up=(0, 0, 1), colour="#e6dcc4")
front.box((xr0 - xl0, .034, .034), (0, .004, .004), "box_paint", bevel=.006, colour="#d8cdb2")
front.box((xr1 - xl1 + .3, .62, .035), (0, ytop + .24, -.010), "box_paint", bevel=0, colour="#d9d2c0")
for x in (xl0, xr0):
    front.box((.14, H, .05), (x + math.copysign(.065, x), H / 2 - .1, -.012), "box_brass", bevel=0)
r.collider((4.6, H + .4, .3), (0, H / 2, -.175))

# -- its door, and the slot -----------------------------------------------------------------------------------------------------------------------------------
OPEN = 12.5
Dm = place((-1.93, .055, -.10), (0, OPEN, 0))                      # u from its hinges, v up it, and n into the room
De = (0, OPEN, 0)
DW, DH, DT = 3.80, 5.58, .05
S0, S1, SB, ST = .62, 3.12, 3.98, 4.48                                  # the slot
D = lambda u, v, n=0.0: Dm @ Vector((u, v, n))
door = r.part("letterbox_door", smooth_angle=45)
back_shade = lambda q: mix("#ffffff", "#a48a68", max(0, min(.8, .22 + .5 * noise.noise(Vector((q.x * .9, q.y * .7, 4))) - .1 * (q.y - 2))))
for u0, u1, v0, v1 in ((0, DW, 0, SB), (0, S0, SB, ST), (S1, DW, SB, ST), (0, DW, ST, DH)):
    door.box((u1 - u0, v1 - v0, DT), tuple(D((u0 + u1) / 2, (v0 + v1) / 2, -DT / 2)), "box_brass", De, bevel=0, colour=back_shade)
# Its edge is folded back on itself, twice, or a finger would find it.
hem = [(.003, .118), (-.008, .128), (-.020, .118), (-.020, .052), (-.030, .042), (-.155, .042), (-.168, .030), (-.168, -.044), (-.155, -.054), (.003, -.054)]
door.sweep(hem, [D(0, DH), D(0, 0), D(DW, 0), D(DW, DH)], "box_brass", up=tuple(Dm.to_3x3() @ Vector((0, 0, 1))), closed=True, colour="#f3e2c2")
# The slot, seen from behind: its edge turned in, a rail each side, and rivets through both.
door.sweep([(.034, -.060), (.05, -.004), (.158, -.004), (.158, .006), (.150, .016), (.034, .016), (.030, .062), (.016, .074), (.004, .062), (.004, -.060)],
           [D(S0, ST), D(S0, SB), D(S1, SB), D(S1, ST)], "bright_brass", up=tuple(Dm.to_3x3() @ Vector((0, 0, 1))), closed=True)
rivet = lambda p, m, rad=.030, mat="bright_brass": p.lathe([(rad, -.006), (rad, .004), (rad * .86, .015), (rad * .5, .023), (0, .026)], tuple(m.translation), mat, 12, euler(m @ Matrix.Rotation(math.pi / 2, 4, "X")), caps=False)
for u in (S0 - .10, S1 + .10):
    for v in (SB + .04, ST - .04):
        rivet(door, Dm @ Matrix.Translation((u, v, .016)))
for k in range(5):
    rivet(door, Dm @ Matrix.Translation((S0 + .22 + k * (S1 - S0 - .44) / 4, SB - .092, .016)))
# The hinge, which is the whole height of it: knuckles on a pin.
for k in range(14):
    door.cyl(.052, .385, tuple(D(-.056, .03 + k * .40, .062)), "bright_brass" if k % 2 else "box_brass", seg=14, bevel=.008)
# Behind the number: two studs with nuts, and what the enameller spilt.
for u in (1.02, 2.78):
    m = Dm @ Matrix.Translation((u, 2.62, 0))
    e = euler(m @ Matrix.Rotation(math.pi / 2, 4, "X"))
    door.lathe([(.115, 0), (.115, .012), (.105, .018), (.045, .018)], tuple(m.translation), "wire", 20, e, caps=False)
    door.lathe([(.075, .012), (.075, .058), (.064, .068), (0, .068)], tuple(m.translation), "wire", 6, e, caps=False, facets=True)
    door.lathe([(.034, .06), (.034, .125), (.026, .132), (0, .132)], tuple(m.translation), "wire", 12, e, caps=False)
# Pressed out from the front, a frame round the plate; from here it is a groove with a bead beside it.
def frame_on_door(u0, u1, v0, v1, rad, c=.12):
    pts = []
    for (x, y), a0 in zip(((u1 - c, v1 - c), (u0 + c, v1 - c), (u0 + c, v0 + c), (u1 - c, v0 + c)), (0, 90, 180, 270)):
        pts += [D(x + c * math.cos(math.radians(a0 + 18 * k)), y + c * math.sin(math.radians(a0 + 18 * k)), rad * -.3) for k in range(6)]
    door.tube([*pts, pts[0]], rad, "box_brass", 8, _smooth=True, colour="#f3e2c2")
frame_on_door(.72, 3.08, 1.72, 3.52, .024)
frame_on_door(.40, 3.40, .42, 5.18, .020, .3)
# What the catch out there turns: a tongue on a square, a spring washer, and the scratch it has worn.
cu, cv = 1.90, 1.16
m = Dm @ Matrix.Translation((cu, cv, 0))
e = euler(m @ Matrix.Rotation(math.pi / 2, 4, "X"))
door.lathe([(.20, 0), (.20, .025), (.185, .04), (.11, .042), (.10, .055), (.10, .10), (.09, .11), (0, .11)], tuple(m.translation), "bright_brass", 28, e, caps=False)
door.box((.13, .13, .10), tuple(D(cu, cv, .14)), "wire", (0, OPEN, 9), bevel=.012)
tongue = [(math.cos(math.radians(a)) * .16, math.sin(math.radians(a)) * .16) for a in range(60, 301, 24)] + [(.62, -.09), (.68, -.05), (.68, .05), (.62, .09)]
door.plate(tongue, .035, tuple(D(cu, cv, .125)), "box_brass", (0, OPEN, 74), bevel=.008, colour="#f3e2c2")
door.lathe([(.055, 0), (.055, .03), (.045, .042), (.012, .042), (.010, .030), (0, .030)], tuple(D(cu, cv, .185)), "wire", 14, e, caps=False)

# The flap inside the slot. Its spring has gone soft and a letter is under it, so it has not been shut for years.
FL = 48
fm = Dm @ Matrix.Translation(((S0 + S1) / 2, ST + .075, .080))
flap = r.part("slot_flap", tuple(fm.translation), De, turned=True, loose=True, smooth_angle=45,
              swing=dict(sounds=["metal_0", "metal_2"], volume=.35, stiffness=40, damping=2.2, push=22, limit=10, radius=.6, at_local=[0, -.25, .2]))
fw = S1 - S0 - .05
tilt = place((0, 0, 0), (-FL, 0, 0))
flap.sheet(lambda u, v: tilt @ Vector(((.5 - u) * fw, -.03 - .47 * v, .012 + .035 * math.sin(math.pi * v))), 10, 5, "bright_brass", thick=.022, colour=back_shade)
flap.tube([tilt @ Vector((x * fw / 2, -.505, .008)) for x in (-1, -.5, 0, .5, 1)], .021, "bright_brass", 9, ends="round")
for k in range(7):
    flap.tube([((k - 3) * fw / 7 - fw / 7 * .42, 0, 0), ((k - 3) * fw / 7 + fw / 7 * .42, 0, 0)], .036, "bright_brass" if k % 2 else "box_brass", 12)
rod = r.part("slot_rod", tuple(fm.translation), De, loose=True)
rod.tube([(-fw / 2 - .12, 0, 0), (fw / 2 + .12, 0, 0)], .017, "wire", 9, ends="round")
for s in (-1, 1):
    rod.box((.05, .13, .12), (s * (fw / 2 + .07), -.015, -.030), "bright_brass", bevel=.010)
    rod.tube([(s * (fw * .30) + (k / 40 - .5) * .24, math.cos(k * .95) * .046, math.sin(k * .95) * .046) for k in range(41)], .0075, "wire", 5, _smooth=True)

# -- what is out there -----------------------------------------------------------------------------------------------------------------------------------------------------
o = r.part("outside", loose=True, lm=0, floats=True)
def globe(u, v):
    a, e = math.radians((u - .5) * 180 * 1.03), math.radians((v - .5) * 178)
    return Vector((-math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e))) * 42 + Vector((0, 3.6, 4))
o.sheet(globe, 28, 18, "hall_out", uv_scale=(1, 1))
shelf = r.part("shelf_outside", lm=.3)
shelf.box((11, .8, 3.7), (0, -.68, -1.72), "walnut", bevel=.06, segments=2)
shelf.box((4.9, .27, .24), (0, -.142, -.05), "box_brass", bevel=.012, colour="#c9b48c")

# The way out is round the edge of the door: a sill, and a loop of string to pull it to.
GAP = (1.80, .0, -.02)
hole = r.part("way_letterbox", GAP, hole=dict(way="letterbox", yaw=-24, out=1.12, handle=.4), smooth_angle=45)
hole.box((.52, .026, .30), (-.02, .016, .02), "bright_brass", bevel=.010)
for x in (-.20, .16):
    hole.lathe([(.026, 0), (.026, .008), (.016, .013), (0, .013)], (x, .029, .04), "wire", 10, caps=False)
q = Vector(GAP)
hole.lathe([(.050, -.012), (.056, 0), (.050, .012), (.030, .012), (.026, 0), (.030, -.012)], tuple(D(DW - .10, 1.62, .053) - q), "bright_brass", 14, euler(Dm @ Matrix.Rotation(math.pi / 2, 4, "X")), caps=False)
loop = [D(DW - .10, 1.62, .06), D(DW - .08, 1.54, .13), D(DW - .05, 1.34, .16), D(DW - .07, 1.20, .15), D(DW - .13, 1.33, .14), D(DW - .12, 1.52, .12), D(DW - .10, 1.62, .06)]
cord(hole, [v - q for v in through(loop, steps=4)[0]], .016, "#c46a52")
hole.lathe([(.020, 0), (.050, .012), (.062, .045), (.050, .080), (.018, .092)], tuple(D(DW - .07, 1.12, .15) - q), "lacquer_", 16, colour="#2f5b6b")

# -- the parcel, which is upstairs ---------------------------------------------------------------------------------------------------------------------------------------------
PX, PZ, PW, PH, PD = -1.18, .81, 1.66, 3.0, 1.30
deck = r.part("deck", (PX, 0, PZ), solid=True, smooth_angle=40)
def dent(q):
    """Brown paper round a box: its faces give a little, and its edges are not quite sharp."""
    x, y, z = q
    return (x + .020 * noise.noise(Vector((y * 1.3, z * 1.5, 2))) * (abs(x) > PW / 2 - .1), y, z + .022 * noise.noise(Vector((x * 1.2, y * 1.1, 5))) * (abs(z) > PD / 2 - .1))
b = bmesh.new()
bmesh.ops.create_cube(b, size=1)
b.transform(Matrix.Diagonal((PW, PH, PD, 1)))
bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=7, use_grid_fill=True)
for v in b.verts:
    x, y, z = dent(v.co)
    v.co = Vector((x, y + PH / 2, z))
corner = [e for e in b.edges if e.calc_face_angle(0) > .8]
flat = b.faces.layers.int.verify()
made = bmesh.ops.bevel(b, geom=corner, offset=.030, segments=2, profile=.6, affect="EDGES", clamp_overlap=True)
deck._take(b, "brown_paper", Matrix(), soft_to=50)
# How it was wrapped: a long flap down the side that faces the room, taped, and the ends folded in as envelopes are.
deck.sheet(lambda u, v: (dent((PW / 2, .03 + v * 2.94 - PH / 2, .02 + (.50 - u) * .92))[0] + .015 + .004 * math.sin(v * 9), .03 + v * 2.94, .02 + (.50 - u) * .92), 3, 10, "brown_paper", thick=.007, colour="#e9d3b0")
string_ = "#ffffff"
def round_parcel(points):
    pts = [Vector(q) for q in points]
    cord(deck, [*pts, pts[0]], .017, string_, seg=10)
o_ = .013
X, Z = PW / 2 + .024, PD / 2 + o_
round_parcel([(-X, .60, -Z), (X + .012, .58, -Z), (X + .012, .62, Z), (-X, .63, Z)])
round_parcel([(.06, .006, -Z), (.05, PH + o_, -Z), (.05, PH + o_, Z), (.06, .006, Z)])
round_parcel([(-X, .006, -.535), (X + .012, .006, -.535), (X + .012, PH + o_, -.50), (-X, PH + o_, -.50)])
bow(deck, place((.05, PH + .020, -.50), (-90, 14, 0)), .95, .017, string_, 4)
# Its label and its postage, on the side that one sees from the stairs.
leaf(deck, standing(.66, .46, curl(.02, 4)), 6, 4, "art_letters", box=cell(2, 3, 2), m=place((.40, 1.62, PD / 2 + .026), (0, 0, -2)), thick=.007)
stuck(deck, place((.42, 2.42, PD / 2 + .026), (0, 0, 3)), 6, .44, .53, .012)

# -- the stairs: letters in bundles, then two pencils and what lies across them -------------------------------------------------------------------------------------------------------------
RISE = .225
SX, SW_ = -.655, .87                                                      # the lower flight: up it with your face to the back wall
LZ0, LZ1 = 3.96, 4.735                                                     # the landing
steps = r.part("steps", solid=True, smooth_angle=35, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
for k in range(4):
    y = RISE * k
    z0 = 3.15 + .27 * k
    if k < 3:
        bundle(steps, (SX, y, (z0 + LZ0 + .012) / 2), (SW_, RISE, LZ0 - z0 - .012), 5, rng.uniform(-.5, .5), 40 + k)
    bundle(steps, (SX, y, (LZ0 + LZ1) / 2), (SW_ + .01, RISE, LZ1 - LZ0), 5, rng.uniform(-.4, .4), 50 + k, tie=k in (1, 3))
    bundle(steps, (-1.565, y, (LZ0 + LZ1) / 2), (.90, RISE, LZ1 - LZ0), (5, 4, 6, 5)[k], rng.uniform(-.4, .4), 60 + k, tie=k in (0, 2, 3), tints=("#d9c3a6", "#e6d6b4", "#efe4cc", "#c3cfd0", "#dcc7b0"))
leaf(steps, lying(.84, .66, curl(.05, 11)), 6, 5, "art_letters", box=cell(2, 3, 0), m=place((-1.56, RISE * 4 + .030, 4.35), (0, 172, 0)))
LAND = RISE * 4
# Upstairs: eight treads, each of cards glued together, tied on to the pencils at both ends.
N = 8
UX, UW = -1.565, .84
rise, run = (PH - LAND) / (N + 1), (LZ0 - (PZ + PD / 2)) / N
ang = math.degrees(math.atan2(rise, run))
ladder = r.part("ladder", solid=True, smooth_angle=35, touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
RAD = .088                                                                    # a pencil is seven millimetres
tread_at = lambda k: Vector((UX, LAND + rise * k, LZ0 - run * (k - .5)))
drop = .060 + .035 + RAD / math.cos(math.radians(ang)) * .9
sl = Vector((0, math.sin(math.radians(ang)), -math.cos(math.radians(ang))))


def pencil(p, a, b, colour, band, end="rubber", seed=1):
    """Six-sided, painted, sharpened at b, with what is left of a rubber at a. Both are its very ends."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    rx = Vector((1, 0, 0)) if abs(d.x) < .9 else Vector((0, 1, 0))
    side = d.cross(rx).normalized()
    up = side.cross(d).normalized()
    L = (b - a).length
    ring = lambda s, k, n=6, t=0.0: [a + d * s + (side * math.cos(math.tau * (i + t) / n) + up * math.sin(math.tau * (i + t) / n)) * RAD * k for i in range(n)]
    six = lambda s, k: [q for i in range(6) for q in (ring(s, k)[i], (ring(s, k)[i] + ring(s, k)[(i + 1) % 6]) / 2)]
    turned = lambda s, k: ring(s, k, 12)
    body0, cone0, lead0 = .52, L - .50, L - .13
    def scallop(s, k):
        # Where the knife came through the paint: further back at each corner, which stands out more.
        return [q - d * (0 if i % 2 else .050) for i, q in enumerate(six(s, k))]
    p.loft([six(body0, 1.0), six(L * .4, 1.0), six(L * .7, 1.0), scallop(cone0 + .03, 1.0)], "lacquer_", soft=False, colour=colour)
    p.loft([[q - d * .012 for q in scallop(cone0 + .03, .985)], turned(cone0 + .12, .80), turned(cone0 + .25, .52), turned(lead0, .285)], "wood_", soft=False)
    p.loft([turned(lead0 - .01, .285), turned(lead0 + .07, .15), turned(L - .008, .035), [b]], "lacquer_", colour="#2b2b30")
    p.loft([turned(.20, .93), turned(.215, .99), turned(.27, .99), turned(.28, .93), turned(.31, .93), turned(.32, .99), turned(.44, .99), turned(.45, .93), turned(.48, .93), turned(.49, 1.0), turned(.545, 1.0), turned(.55, .95)], "bright_brass", soft=False)
    p.loft([turned(0, .60), turned(.012, .80), turned(.05, .89), turned(.23, .90)], "rubber", colour="#c98a7c")
    p.loft([six(.62, 1.03), six(.70, 1.03)], "bright_brass", soft=False)
    p.loft([six(.73, 1.03), six(.76, 1.03)], "bright_brass", soft=False)


for s, c in ((-1, "#2b4f63"), (1, "#a5523c")):
    x = UX + s * (UW / 2 - .10)
    mid = tread_at(4.5) - Vector((0, drop, 0))
    foot = mid - sl * ((mid.y - LAND - RAD * .80) / sl.y)
    tip = mid + sl * ((PZ + PD / 2 + .035 - mid.z) / sl.z)                    # against the side of the parcel
    pencil(ladder, foot + Vector((x - UX, 0, 0)), tip + Vector((x - UX, 0, 0)), c, None)
for k in range(1, N + 1):
    c = tread_at(k)
    own = random.Random(k * 7)
    y = c.y
    for j in range(3):                                                      # three cards thick
        t = .020
        leaf(ladder, lying(UW * own.uniform(.985, 1.0), .335, lambda u, v: -.010 * math.sin(math.pi * u)), 5, 1, "paper", "paper", t * .88, size=(UW, .33), colour=(("#efe4cc", "#c9d2cf", "#e6d0ae", "#d8b9a0")[(k + j) % 4]), m=place((c.x + own.uniform(-.008, .008), y - t * j, c.z + own.uniform(-.006, .006)), (0, own.uniform(-1.2, 1.2), 0)))
    for s in (-1, 1):
        x = c.x + s * (UW / 2 - .10)
        # A wedge of folded card, so that it lies level, and the lashing.
        q = Vector((x, y - .060, c.z))
        z0, z1 = .13, -.13
        slope = math.tan(math.radians(ang))
        base = lambda z: -drop + .060 + RAD * .86 / math.cos(math.radians(ang)) - z * slope
        lo0, lo1 = min(-.004, base(z0)), min(-.004, base(z1))
        if base(z1) > -.004:
            z1 = -(-drop + .060 + RAD * .86 / math.cos(math.radians(ang)) + .004) / -slope if slope else z1
            lo1 = -.004
        ladder.mesh([q + Vector((dx, yy, zz)) for dx in (-.055, .055) for yy, zz in ((.009, z0), (lo0 - .02, z0), (lo1 - .02, z1), (.009, z1))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "brown_paper", colour="#dcc39c")
        low_c = Vector((x, y - drop, c.z))
        for e in (-.030, 0, .030):
            zz = c.z + e * 1.5
            yc = y - drop - e * 1.5 * slope
            pts = [(x - .088, y + .010, zz), (x + .088, y + .010, zz), (x + .104, y - .035, zz), (x + .100, yc + .01, zz), (x + .055, yc - .092, zz), (x - .055, yc - .092, zz), (x - .100, yc + .01, zz), (x - .104, y - .035, zz)]
            cord(ladder, [*pts, pts[0]], .0105, "#ffffff", seg=5, eased=False)
    r.collider((UW, .06, .32), (c.x, y - .03, c.z))

# A rail up there: three paper clips, pulled straight, and the string that is over.
rail = r.part("rail", (PX, PH, PZ), solid=True, smooth_angle=50, touch=dict(sounds=["twang"], volume=.2))
posts = [(-.12, PD / 2 - .055), (PW / 2 - .055, PD / 2 - .055), (PW / 2 - .055, -PD / 2 + .30)]
for k, (x, z) in enumerate(posts):
    rail.tube(through([(x + .05, .012, z), (x + .10, .014, z - .05), (x + .02, .014, z - .11), (x - .06, .014, z - .03), (x - .012, .05, z + .004), (x, .16, z), (x + .008 * (-1) ** k, .55, z), (x, .82, z), (x + .015, .905, z), (x + .040, .885, z), (x + .036, .845, z), (x + .008, .842, z)], steps=4)[0], .015, "wire", 7, _smooth=True)
for y, sag in ((.83, .05), (.44, .035)):
    line = []
    for (x0, z0), (x1, z1) in zip(posts, posts[1:]):
        line += [Vector((x0 + (x1 - x0) * t / 6, y + .02 - sag * 4 * (t / 6) * (1 - t / 6), z0 + (z1 - z0) * t / 6)) for t in range(6)]
    line.append(Vector((posts[-1][0], y + .02, posts[-1][1])))
    cord(rail, line, .0115, seg=10)
    for x, z in posts:
        for dy in (-.016, 0, .016):
            rail.tube([(x + math.cos(a) * .022, y + .02 + dy, z + math.sin(a) * .022) for a in (math.tau * i / 10 for i in range(11))], .008, "string", 5, _smooth=True)


def cushion_pile(p, at, yaw, w, h, d, n, cloth, seed, kind="cotton"):
    """Stamp booklets, tied, and something soft on them."""
    top_ = bundle(p, at, (w, h, d), n, yaw, seed, True, ("#8f5a45", "#3b5a63", "#c9a765", "#566b4a"), loose_=.02, turn=3, books=True)
    pad(p, (top_.x, top_.y + .055, top_.z), max(w, d) * 1.02, kind, (0, yaw + 4, 0), .30)
    return top_.y + .10


perch = r.part("perches", solid=True, smooth_angle=45, touch=dict(sounds=["cloth_0", "book_1"], volume=.25))
for k, (x, z, yaw) in enumerate(((-.80, .74, 172), (-1.44, .66, 186))):
    y = cushion_pile(perch, (x, PH + .002, z), yaw, .46, .36, .42, 6, None, 80 + k, "cotton" if k else "velvet_green")
    r.spot("seat", (x, y - .02, z), (0, yaw, 0), name="perch", text="Look out")

# -- the bed: an envelope with padding in it, opened, and a handkerchief ------------------------------------------------------------------------------------------------------------------------------------
BX, BZ, BW, BL, BH = .755, 3.62, 1.64, 2.14, .40                      # its foot is towards the front
bed = r.part("bed", (BX, 0, BZ), (0, 1.5, 0), solid=True, smooth_angle=60, touch=dict(sounds=["cloth_1", "rustle_0"], volume=.3))
def puffed(a, t, k=1.0):
    """Round the envelope at t from the floor (0) to the top (1)."""
    c, s = math.cos(a), math.sin(a)
    e = .30
    fat = math.sin(math.pi * min(1, max(0, t))) ** .42
    x, z = math.copysign(abs(c) ** e, c), math.copysign(abs(s) ** e, s)
    k = .955 + .045 * fat
    return Vector((x * BW / 2 * k, BH * t, z * BL / 2 * k))
def bedtop(x, z):
    u, v = min(1, abs(x) / (BW / 2)), min(1, abs(z) / (BL / 2))
    return BH + .055 * (1 - u ** 3) * (1 - v ** 4) - .05 * math.exp(-((x / .38) ** 2 + ((z - .1) / .8) ** 2)) + .012 * noise.noise(Vector((x * 4, z * 4, 1)))
n = 44
rows = [[puffed(math.tau * i / n, t) for i in range(n)] for t in (0, .10, .28, .5, .72, .9, 1.0)]
for k in (.93, .80, .60, .35):
    rows.append([Vector((q.x * k, bedtop(q.x * k, q.z * k), q.z * k)) for q in rows[6]])
rows.append([Vector((0, bedtop(0, 0), 0))])
bed.loft(rows, "brown_paper", colour="#f3dcb4")
# The seam that is pressed flat along its sides and its foot, pinked.
for s in (-1, 1):
    leaf(bed, lambda u, v: (s * (BW / 2 - .02 + (u if s > 0 else 1 - u) * .070 - (.012 if s > 0 else 0)), .19 + .010 * math.sin(v * 17) - .02 * (u if s > 0 else 1 - u), -BL / 2 + .05 + v * (BL - .12)), 1, 14, "brown_paper", "brown_paper", .012, size=(.12, 2), colour="#e6cba0")
leaf(bed, lambda u, v: (-BW / 2 + .06 + u * (BW - .12), .19 + .008 * math.sin(u * 13) - .02 * (1 - v), -BL / 2 - .040 + v * .070), 12, 1, "brown_paper", "brown_paper", .012, size=(2, .12), colour="#e6cba0")
# Its mouth is at the head, and the flap goes on up the wall: brown outside, bubbles inside, and the strip that sticks.
FH = 1.12
def flap_at(u, v):
    x = (u - .5) * BW * (1 - .10 * v ** 3)
    back = BL / 2 - .06 + .19 * (1 - math.exp(-v * 5))
    return Vector((x, .30 + FH * v - .06 * v * (2 * u - 1) ** 2 + .012 * math.sin(u * 7 + v * 3), back - .03 * math.sin(math.pi * u) * (1 - v) + .05 * v * v * (abs(2 * u - 1) ** 3) * -1))
leaf(bed, flap_at, 12, 10, "paper", "brown_paper", .030, size=(BW, FH), colour="#d3dedd", under="#e9d0a6")
leaf(bed, lambda u, v: flap_at(u, .82 + .12 * v) + Vector((0, 0, -.009)), 12, 2, "lacquer_", "lacquer_", .006, size=(BW, .1), colour="#b9c3c4")
pops = r.part("bubble_wrap", (BX, 0, BZ), (0, 1.5, 0), loose=True, touch=dict(sounds=["pop"], volume=.45, pitch=.16, burst="bubbles", count=3, size=[1.5, .75, .16], at_local=[0, .80, BL / 2 + .04]), smooth_angle=70)
for j in range(6):
    for i in range(8 - j % 2):
        u, v = (i + .5 + .5 * (j % 2)) / 8, .115 + j * .118
        q = flap_at(u, v)
        n_ = (flap_at(u, v + .01) - flap_at(u, v - .01)).cross(flap_at(u + .01, v) - flap_at(u - .01, v)).normalized()
        n_ = n_ if n_.z < 0 else -n_
        gone_ = rng.random() < .16
        m = facing(n_, q + n_ * .003)
        hh = .014 if gone_ else .066
        pops.lathe([(.085, 0), (.083, hh * .30), (.077, hh * .60), (.060, hh * .86), (.030, hh * (1.0 if not gone_ else .5)), (0, hh * (1.02 if not gone_ else .4))], tuple(m.translation), "bubbles", 12, euler(m), caps=False, wobble=.05 if not gone_ else .3)

# The handkerchief, folded down at the top.
quilt = r.part("quilt", (BX, 0, BZ), (0, 1.5, 0), loose=False, smooth_angle=70, lm=1.2, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
QT = math.radians(3)
def lay_over(x, z, lift=.0):
    """Where a cloth lies that is spread over the bed: on it, and then down its sides in folds."""
    ex, ez = BW / 2 - .045, BL / 2 - .045
    dx, dz = max(0, abs(x) - ex), max(0, -z - ez)
    far = math.hypot(dx, dz)
    X_, Z_ = max(-ex, min(ex, x)), max(-ez, z)
    y = bedtop(X_ * .97, Z_ * .97) + .020 + lift + .013 * noise.noise(Vector((x * 2.6, z * 2.2, 4)))
    if far > 1e-6:
        way = Vector((math.copysign(dx, x), 0, -dz)).normalized()
        along_ = z if dx > dz else x
        fold = .5 + .5 * math.sin(along_ * 15 + 1.8 * math.sin(along_ * 3.1))
        bend = min(1, far / .16)
        out = .045 + .035 * bend + bend * (.030 + .085 * min(1, far / .4)) * fold
        return Vector((X_ + way.x * out, max(.018 + .012 * fold, y - .02 * bend - max(0, far - .05) * .97), Z_ + way.z * out))
    return Vector((x, y, z))
QW, QL = 2.30, 1.92
def quilt_at(u, v):
    x, z = (u - .5) * QW, -BL / 2 - .34 + v * QL
    return lay_over(x * math.cos(QT) + z * math.sin(QT) * .3, z + x * math.sin(QT))
def on_bed(u, v):
    x, z = (u - .5) * QW, -BL / 2 - .34 + v * QL
    x, z = x * math.cos(QT) + z * math.sin(QT) * .3, z + x * math.sin(QT)
    return abs(x) < BW / 2 - .10 and z > -BL / 2 + .10 and v < .90
leaf(quilt, quilt_at, 46, 38, "kerchief", "cotton", .016, box=(0, 0, 1, .86), under="#ece4d2", soft=80, lies=on_bed)
fold0 = QL - BL / 2 - .34
def turned_down(u, v):
    a = v * math.pi
    x = (u - .5) * QW
    zz = fold0 + x * math.sin(QT) + (.035 * math.sin(a) if v < 1 else 0)
    k = min(1, v * 2.2)
    z = fold0 + .030 * math.sin(k * math.pi) - max(0, v - .4545) / .5455 * .30
    return lay_over(x * math.cos(QT) + z * math.sin(QT) * .3, z + x * math.sin(QT), .020 * (1 - math.cos(k * math.pi)))
leaf(quilt, turned_down, 46, 9, "kerchief", "cotton", .014, box=(0, .86, 1, 1), under="#ece4d2", soft=80)

# Pillows: a tea bag that was sent as a sample, with its tag, and one that somebody sewed.
pil = r.part("tea_bag", (BX - .36, 0, BZ + .72), (0, 7, 0), touch=dict(sounds=["cloth_0", "rustle_1"], volume=.3, burst="dust", count=4), smooth_angle=60, lm=0)
def bag(u, v, side):
    x, z = (u - .5) * 2, (v - .5) * 2
    fat = max(0, (1 - x ** 6) * (1 - z ** 6)) ** .6
    dust = .016 * noise.noise(Vector((x * 4, z * 4, side))) + .006 * noise.noise(Vector((x * 11, z * 9, side)))
    return Vector((x * .345, bedtop(-.36, .72) + .115 + side * (.092 * fat + dust * fat) + .05 * (z > 0) * z * z, z * .235))
def leaves_in(q):
    """The tea shows through the paper where it lies against it, and not along the seams."""
    k = max(0, 1 - (q.x / .32) ** 6) * max(0, 1 - (q.z / .20) ** 6)
    return mix("#ead9b4", "#94663a", k * max(0, min(1, .50 + .55 * noise.noise(Vector((q.x * 15, q.z * 15, 2))) + .45 * noise.noise(Vector((q.x * 31, q.z * 31, 5))))))
pil.sheet(lambda u, v: bag(u, v, 1), 22, 16, "paper", colour=leaves_in, soft_to=120)
pil.sheet(lambda u, v: bag(1 - u, v, -1), 14, 10, "paper", colour=leaves_in, soft_to=120)
for z in (-1, 1):
    pil.box((.71, .010, .055), (0, bedtop(-.36, .72) + .115 + (.05 if z > 0 else 0), z * .250), "paper", (0, 0, 0), bevel=.003, colour="#e6d4ae")
y0 = bedtop(-.36, .72) + .165
line = through([(.02, y0, .27), (-.08, y0 + .05, .22), (-.25, y0 + .02, .06), (-.40, y0 - .02, -.04), (-.50, .40, -.14), (-.545, .30, -.20)], steps=5)[0]
pil.tube(line, .006, "cotton", 5, _smooth=True, colour="#f4ecd8")
leaf(pil, standing(.17, .20), 1, 1, "paper", "paper", .012, size=(.2, .2), colour="#7a8f62", m=place((-.560, .105, -.205), (0, -84, 4)))
pad(pil, (.76, bedtop(.4, .72) + .135, .0), .50, "velvet_blue", (4, -14, 3), .42)
r.spot("seat", (BX, .47, BZ - .30), (0, 181.5, 0), name="bed", text="Lie down", lie=True)
r.spot("seat", (BX - .62, .46, BZ - .55), (0, -88, 0), name="edge of the bed")

# -- a button, which there are two of -------------------------------------------------------------------------------------------------------------
def sewn_on(p, at, k, tones, seg=36, thread="#ecdcbc"):
    """Dished, with a fat rim, and four holes that go through; and in them what is left of what it hung by."""
    plain, deep, pale = tones
    m = place(at, (0, 0, 0), k)
    H4, RR = [(sx * .0385, sz * .0385) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .0175
    dish = lambda q: .0215 + .0050 * (q / .112) ** 2.4

    def horn(q):
        v = m.inverted() @ q
        far = math.hypot(v.x, v.z)
        c = mix(plain, deep, max(0, min(1, .45 + 1.5 * noise.noise(Vector((v.x * 9 + 2, v.y * 6, v.z * 22))))))
        rubbed = max(max(0, 1 - abs(math.hypot(v.x - x, v.z - z) - RR) / .0075) for x, z in H4) * .8 * (v.y > .017) + max(0, 1 - abs(far - .143) / .013) * .45 * (v.y > .03)
        dark = .55 * math.exp(-((far - .119) / .006) ** 2) * (v.y > .02) + .75 * (v.y < .0185 and far < .07)
        return mix(mix(c, pale, min(1, rubbed)), "#26323c", min(1, dark))
    p.lathe([(.112, .0040), (.120, .0010), (.138, .0012), (.1520, .0080), (.1575, .0180), (.1572, .0280), (.1520, .0365), (.1430, .0402), (.1330, .0385), (.1245, .0320), (.1180, .0278), (.112, dish(.112))], at, "paint_gloss", seg, caps=False, scale=k, colour=horn)
    ring = lambda c, q, n: [(c[0] + math.cos(math.tau * i / n) * q, c[1] + math.sin(math.tau * i / n) * q) for i in range(n)]
    around, holes = ring((0, 0), .112, seg), [ring(c, RR + .0035, 10) for c in H4]
    level(p, around, holes, lambda x, z: m @ Vector((x, dish(math.hypot(x, z)), z)), "paint_gloss", ring((0, 0), .085, 16) + [(0, 0)], colour=horn, soft_to=60)
    for x, z in H4:
        y = dish(math.hypot(x, z))
        p.lathe([(RR + .0035, y), (RR + .0008, y - .0012), (RR, y - .0040), (RR, .0060), (RR + .002, .0040)], tuple(m @ Vector((x, 0, z))), "paint_gloss", 10, caps=False, scale=k, colour=horn)
    under = [ring(c, RR + .002, 10) for c in H4]
    n = len(p.bm.faces)
    level(p, around, under, lambda x, z: m @ Vector((x, .0040, z)), "paint_gloss", colour=horn)
    p.bm.faces.ensure_lookup_table()
    for f_ in p.bm.faces[n:]:
        f_.normal_flip()
    if thread:
        for s in (-1, 1):
            for j in range(3):
                x, up = s * .0385 + (j - 1) * .0074, .0040 * (j == 1)
                cord(p, through([m @ Vector(q) for q in ((x * .96, .004, -.0385), (x, .0190, -.0380), (x, .0275 + up, -.0300), (x, .0318 + up, -.0170), (x + .0012 * (j - 1), .0328 + up, 0), (x, .0318 + up, .0170), (x, .0275 + up, .0300), (x, .0190, .0380), (x * .96, .004, .0385))], steps=1)[0], .0046 * k, thread, "thread_", seg=5, eased=False)
        for pts in ([(-.0385, .010, .0385), (-.044, .030, .047), (-.066, .0385, .066), (-.098, .0400, .078), (-.128, .0480, .100), (-.158, .0440, .104)], [(.0385, .010, -.0385), (.047, .031, -.046), (.058, .0420, -.064), (.052, .0360, -.092), (.066, .0330, -.108)]):
            line = through([m @ Vector(q) for q in pts], steps=2)[0]
            cord(p, line, .0044 * k, thread, "thread_", seg=5, eased=False)
            for a in (-1, 0, 1):                                                 # where it broke
                p.tube([line[-1], line[-1] + (line[-1] - line[-3]).normalized() * .020 + Vector((.006 * a, .004 * a, -.008 * a))], [.0022, .0006], "thread_", 4, colour=thread)


# -- the table: two boxes of matches ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------
TX, TZ, TYAW = .50, 1.72, 8
TW, TH, TD = 1.26, .345, .84
RUGY = .016
tm = place((TX, RUGY, TZ), (0, TYAW, 0))
table = r.part("table", (TX, RUGY, TZ), (0, TYAW, 0), solid=True, smooth_angle=35, touch=dict(sounds=["wood_0", "wood_1"], volume=.2))
def sleeve(p, y, shut=True, yaw=0.0, label=True):
    """The outside of a matchbox lying down, open at both ends; and its tray, if that is shut."""
    m = place((0, y, 0), (0, yaw, 0))
    t = .016
    for yy, art in ((t / 2, 0), (TH - t / 2, 1)):
        p.box((TW, t, TD), tuple(m @ Vector((0, yy, 0))), "paper", (0, yaw, 0), bevel=.004, colour="#264a58" if art else "#b99c72")
    for s in (-1, 1):
        p.box((TW - .003, TH - 2 * t + .006, t), tuple(m @ Vector((0, TH / 2, s * (TD / 2 - t / 2 - .001)))), "paper", (0, yaw, 0), bevel=0, colour="#264a58")
        p.box((TW - .06, TH * .66, .005), tuple(m @ Vector((0, TH / 2, s * (TD / 2 + .0015)))), "rubber", (0, yaw, 0), bevel=0, colour="#5b2f25")
    if label:
        leaf(p, lying(TW - .01, TD - .01), 4, 3, "art_matchlabel", "paper", .003, m=m @ Matrix.Translation((0, TH + .0055, 0)))
    if shut:
        tray(p, m @ Matrix.Translation((0, t + .002, 0)))
def tray(p, m, full=False):
    w, h, d, t = TW - .015, TH - .042, TD - .042, .018
    e = euler(m)
    wood = "#ead2a6"
    p.box((w - .01, t, d - .01), tuple(m @ Vector((0, t / 2 + .004, 0))), "paper", e, bevel=0, colour=wood)
    for s in (-1, 1):
        p.box((w, h, t), tuple(m @ Vector((0, h / 2, s * (d / 2 - t / 2)))), "paper", e, bevel=.004, colour=wood)
        p.box((t, h - .016, d - .004), tuple(m @ Vector((s * (w / 2 - t / 2 - .008), h / 2, 0))), "paper", e, bevel=.004, colour=wood)
sleeve(table, 0, yaw=-1.5, label=False)                                  # there is a box on it
sleeve(table, TH + .006, shut=False, yaw=1.0)
for x in (.185,):                                                            # tied, so that nobody pushes one off the other
    z, y = TD / 2 + .016, 2 * TH + .022
    cord(table, [(x, .004, -z), (x + .01, y, -z), (x + .01, y, z), (x, .004, z), (x, .004, -z)], .010)
TOP = RUGY + 2 * TH + .012
drawer = r.part("drawer", tuple(tm @ Vector((0, TH + .006 + .018, 0))), (0, TYAW + 1, 0), turned=True, loose=True, smooth_angle=35, hinge=dict(slide=[.62, 0, 0], seconds=.6, text="Open", sound="drawer_0", shuts="drawer_0"))
tray(drawer, Matrix())
drawer.box((.008, .11, .22), (TW / 2 - .0115, .20, 0), "airmail", bevel=.003)                # a tab to pull
for k, (z, y, a, c) in enumerate(((-.26, .042, 1.5, "#a5483e"), (-.13, .042, -2, "#a5483e"), (.02, .042, .8, "#a5483e"), (-.19, .098, -4, "#a5483e"), (.20, .042, 3, "#33404a"))):
    m = place((-.02, y, z), (0, a, 0))
    drawer.box((1.02, .046, .046), tuple(m @ Vector((-.02, 0, 0))), "wood_", (0, a, 0), bevel=.004)
    drawer.ball(.040, tuple(m @ Vector((.50, .006, 0))), "wax", (1.5, 1.0, 1.0), 12, (0, a, 0), colour=c)
sewn_on(drawer, (.36, .0215, .27), .71, ("#c9a765", "#b08a48", "#efdcae"), seg=32, thread=None)

T = lambda x, z, y=0.0: tm @ Vector((x, 2 * TH + .012 + y, z))
# Tea, for as many as come: a thimble stands on a brass ring over what is left of a birthday candle.
pot = r.part("thimble", tuple(T(-.36, .10)), loose=False, smooth_angle=50, touch=dict(sounds=["metal_2", "tink_2"], volume=.35))
for k in range(3):
    a = math.tau * k / 3 + .4
    pot.tube(through([(math.cos(a) * .205, .010, math.sin(a) * .205), (math.cos(a) * .19, .09, math.sin(a) * .19), (math.cos(a) * .162, .172, math.sin(a) * .162)], steps=3)[0], .012, "wire", 7, ends="round")
pot.lathe([(.150, .166), (.172, .166), (.176, .176), (.172, .188), (.152, .188), (.146, .177), (.150, .166)], (0, 0, 0), "bright_brass", 26, caps=False)
prof = [(0, .115), (.06, .118), (.105, .132), (.138, .160), (.1505, .190), (.1525, .1975)]
pot.lathe(prof, (0, 0, 0), "bright_brass", 36, caps=False, colour="#f0e4d2")
pot.lathe([(.1665, .3590), (.1705, .3620), (.1705, .3680), (.1680, .3710), (.1692, .3770), (.1736, .4420), (.1775, .4450), (.1775, .4510), (.1750, .4540), (.1800, .4620), (.190, .468), (.1965, .474), (.198, .482), (.1950, .490), (.188, .494), (.176, .494), (.169, .489), (.166, .480), (.160, .43)], (0, 0, 0), "bright_brass", 36, caps=False, colour="#f0e4d2")
# What the needle is pushed with: dents, as close as they will go, each in a six-sided place of its own.
AROUND, DOWN = 34, 7
wide_ = math.tau / AROUND
tall_ = (.3590 - .1975) / ((DOWN - 1) * 1.5 + 1)                                # half of such a place, from its middle to its upper corner
pts, faces, made = [], [], {}
def on_thimble(a, y, deep=0.0):
    y = max(.1975, min(.3590, y))
    rr = .1525 + (.1665 - .1525) * (y - .1975) / (.3590 - .1975) - deep
    key_ = (round(a / wide_ * 24) % (AROUND * 24), round(y * 1e5), round(deep * 1e5))
    if key_ not in made:
        made[key_] = len(pts)
        pts.append((math.cos(a) * rr, y, math.sin(a) * rr))
    return made[key_]
for j in range(DOWN):
    for i in range(AROUND):
        a0, y0 = wide_ * (i + .5 * (j % 2)), .1975 + tall_ * (.5 + 1.5 * j)
        six = [on_thimble(a0 + wide_ * .5 * x, y0 + tall_ * y) for x, y in ((0, 1), (1, .5), (1, -.5), (0, -1), (-1, -.5), (-1, .5))]
        k_ = (.42, .74, 1, 1, 1, .74, .42)[j]                                  # they get smaller towards either end, and shallower
        lip = [on_thimble(a0 + wide_ * .40 * (.35 + .65 * k_) * math.sin(math.tau * k / 12), y0 + tall_ * .72 * (.35 + .65 * k_) * math.cos(math.tau * k / 12), .0012 * k_) for k in range(12)]
        deep_ = on_thimble(a0, y0, .0068 * k_)
        for k in range(6):
            faces.append((six[k], six[(k + 1) % 6], lip[2 * k + 1]))
            faces.append((six[k], lip[2 * k + 1], lip[2 * k]))
            faces.append((six[(k + 1) % 6], lip[(2 * k + 2) % 12], lip[2 * k + 1]))
        faces += [(lip[k], lip[(k + 1) % 12], deep_) for k in range(12)]
ends_ = [[k for _, k in sorted((round(math.atan2(pts[k][2], pts[k][0]) % math.tau, 4), k) for k in set(made.values()) if abs(pts[k][1] - y) < 1e-6 and k in {i for f_ in faces for i in f_})] for y in (.1975, .3590)]
faces += [ends_[0][::-1], ends_[1]]                                             # shut, so that nobody has to draw its inside
pot.mesh(pts, [f_[::-1] for f_ in faces if len(set(f_)) > 2], "bright_brass", soft_to=60,
         colour=lambda q: mix("#f0e4d2", "#8d6f4a", max(0, min(1, (.1525 + .014 * (q.y - .1975) / .1615 - math.hypot(q.x, q.z)) / .0068))))
pot.lathe([(.164, .445), (.158, .438), (0, .438)], (0, 0, 0), "tea", 30, caps=False)
pot.lathe([(.060, .0), (.064, .012), (.060, .050), (.050, .062), (.022, .056), (0, .055)], (0, 0, 0), "wax", 18, wobble=.05, colour="#e9c9b8")
r.spot("flame", tuple(T(-.36, .10, .056)), name="tea light", size=[.030, .058, .030], relights=90, light=dict(colour="#ffb45e", power=.35, reach=1.8, bulb=.04))
r.spot("bits", tuple(T(-.36, .10, .56)), name="steam", of="steam", size=[.16, .10, .16], rate=3)
# Cups are the brass eyes out of parcel labels. The drink word wants what is left when it has been drunk.
def eyelet(p, full):
    def worn(q):
        """Bright where it is rubbed, along its lip and its foot; brown down inside, and under the lip where no cloth gets."""
        far = math.hypot(q.x, q.z)
        k = .16 + .22 * noise.noise(q * 38) + (.75 if far < .0362 and q.y < .080 else 0) + .50 * math.exp(-((q.y - .092) / .007) ** 2) * (far > .0405) - .3 * (q.y > .102)
        return mix("#fff4e0", "#7a5630", max(0, min(1, k)))
    p.lathe([(0, .0045), (.0290, .0040), (.0315, .0008), (.0345, 0), (.0380, .0012), (.0400, .0045), (.0405, .030), (.0410, .078), (.0422, .088), (.0465, .0952), (.0530, .0985), (.0585, .0992), (.0610, .1014), (.0608, .1046),
             (.0580, .1070), (.0530, .1078), (.0460, .1066), (.0395, .1030), (.0362, .0970), (.0352, .088), (.0348, .012), (0, .0100)], (0, 0, 0), "brass", 40, caps=False, colour=worn)
    if full:                                                                      # it climbs the brass a little, all round
        p.lathe([(.0353, .0862), (.0343, .0842), (.0318, .0834), (0, .0833)], (0, 0, 0), "tea", 24, caps=False)
for k, (x, z) in enumerate(((.04, -.20), (.06, .13))):
    tail = "" if k == 0 else "_2"
    c = r.part("cup", tuple(T(x, z, .0015)), (0, 40 * k, 0), loose=True, edible=dict(stages=["cup_empty" + tail], returns=25, drink=True, hot=True, name="Tea"), smooth_angle=50)
    eyelet(c, True)
    c = r.part("cup_empty", tuple(T(x, z, .0015)), (0, 40 * k, 0), loose=True, smooth_angle=50)
    eyelet(c, False)
# A sequin for a plate, and the corner of a biscuit.
plate = r.part("sequin", tuple(T(.36, -.16, .002)), touch=dict(sounds=["tink_0", "tink_1"], volume=.3), loose=True)
def glazed(q):
    far = math.hypot(q.x, q.z)
    return mix("#4f8f88", "#2f6a68", max(0, min(1, .9 * math.exp(-((far - .098) / .010) ** 2) + .5 * (far < .033)))) if far < .146 else "#7fb5ac"
plate.lathe([(.0290, .0062), (.0284, .0032), (.0310, .0008), (.095, .0010), (.128, .0120), (.1500, .0262), (.1530, .0290), (.1510, .0316), (.1470, .0302), (.124, .0160), (.103, .0082), (.092, .0071), (.060, .0069), (.0330, .0072), (.0290, .0062)],
            (0, 0, 0), "paint_gloss", 44, caps=False, colour=glazed)
for k, (x, z, s) in enumerate(((.072, .030, .0052), (.083, .012, .0034), (.060, .060, .0040), (-.010, -.088, .0046), (.090, .048, .0026), (-.086, .040, .0032))):     # what has come off it
    plate.ball(s, (x, .0074 + s * .5, z), "crumbly", (1.2, .8, 1), 5, (0, 50 * k, 0), rough=.8, colour=("#e8c78c", "#c08a48", "#dcb274")[k % 3])
def crumb(p, k):
    """The corner of a round biscuit, after so many bites."""
    own = random.Random(3)
    bites, eye, pts = ((.150, .052, .070), (.078, .130, .066))[:k], Vector((.022, .014)), []
    for i in range(44):                                       # as far as there is biscuit, seen from near its point
        d = Vector((math.cos(math.tau * i / 44), math.sin(math.tau * i / 44)))
        far = 0
        while far < .2:
            q = eye + d * far
            if q.length > .150 or q.y < 0 or q.y > math.tan(math.radians(70)) * q.x or any(math.hypot(q.x - a, q.y - b) < c for a, b, c in bites):
                break
            far += .0015
        pts.append(tuple(eye + d * far))
    # As many places along its edge as there is edge.
    far_ = [0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        far_.append(far_[-1] + math.dist(a, b))
    n = round(far_[-1] / .0082)
    edge = []
    for i in range(n):
        t = far_[-1] * i / n
        j = max(j for j in range(len(pts)) if far_[j] <= t)
        edge.append(Vector(pts[j]).lerp(Vector(pts[(j + 1) % len(pts)]), (t - far_[j]) / max(1e-9, far_[j + 1] - far_[j])))
    out = []
    for i in range(n):
        d = (edge[(i + 1) % n] - edge[i - 1]).normalized()
        out.append(Vector((d.y, -d.x)))
    if sum(a.x * b.y - b.x * a.y for a, b in zip(edge, edge[1:] + edge[:1])) < 0:
        out = [-v for v in out]
    crust = [q.length > .1465 for q in edge]                                       # the edge it had in the oven, and not the ones since
    at = lambda q, y: Vector((q.x - .06, y, q.y - .05))
    inside = lambda q: sum((a.y > q.y) != (b.y > q.y) and q.x < a.x + (q.y - a.y) / (b.y - a.y) * (b.x - a.x) for a, b in zip(edge, edge[1:] + edge[:1])) % 2
    clear = lambda q, d: inside(q) and all((c - q).length > d for c in edge)
    pricks = [q for q in (Vector((.040 + .030 * i + .004 * (j % 2), .020 + .031 * j)) for i in range(4) for j in range(4)) if clear(q, .013)]
    fruit = [(q, s, a) for q, s, a in ((Vector((.121, .032)), .0092, 20), (Vector((.068, .067)), .0100, 70), (Vector((.071, .112)), .0082, 130)) if clear(q, .003)]
    pricks = [q for q in pricks if all((q - f_).length > s + .009 for f_, s, _ in fruit)]
    swell = lambda q: .0405 + .0016 * noise.noise(Vector((q.x * 45, q.y * 45, 3))) + .0008 * noise.noise(Vector((q.x * 130, q.y * 130, 1))) - sum(.0016 * math.exp(-((q - c).length / .009) ** 2) for c in pricks) + sum(.0018 * math.exp(-(((q - c).length - s) / .005) ** 2) for c, s, _ in fruit)
    # Its sides. What was broken shows crumb: it goes in and out, and there are holes in it where it rose.
    rows = []
    for y, in_ in ((0, .0050), (.0040, .0012), (.0110, 0), (.0190, .0008), (.0270, 0), (.0345, .0010), (.0385, .0022)):
        row = []
        for q, o, c in zip(edge, out, crust):
            v = at(q, y)
            wild = noise.noise(v * 75) * .0042 + noise.noise(v * 190) * .0030 - .0060 * max(0, noise.noise(v * 120 + Vector((9, 0, 0))) - .22) / .5
            k = in_ - wild * (.12 if c else 1) * (1 if y else .4) + (.0035 * abs(y / .0405 * 2 - 1) ** 3 if c else 0)
            row.append(at(q - o * k, y + (0 if c or y in (0, .0385) else .0016 * noise.noise(v * 160))))
        rows.append(row)
    top = [q - o * (.0062 if c else .0042) for q, o, c in zip(edge, out, crust)]
    body, m_ = [v for row in rows for v in row] + [at(q, swell(q) - .0006) for q in top], len(rows)

    def brown(q):
        x, z = q.x + .06, q.z + .05
        far = math.hypot(x, z)
        oven = max(0, min(1, (far - .128) / .022 + .5 * noise.noise(q * 40))) * .75
        if q.y > .0375:                                                            # the top of it: gold, and darker where it stands up
            c = mix("#dcae68", "#b67c3a", max(0, min(1, .42 + 1.1 * noise.noise(q * 34) + 120 * (q.y - .0408))))
            hole = min([1] + [(Vector((x, z)) - c_).length / .0062 for c_ in pricks])
            c = mix("#7a4a22", c, max(0, min(1, (hole - .55) / .55)))
        else:
            shell_ = max(0, 1 - q.y / .006, (q.y - .033) / .0055)
            c = mix(mix("#f3dfb0", "#dcb67a", max(0, min(1, .40 + 1.3 * noise.noise(q * 95)))), "#b67c3a", min(1, shell_) * .8)
        return mix(c, "#9a5f2a", oven)
    p.mesh(body, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m_) for i in range(n)] + [tuple(range(n))], "crumbly", colour=brown, soft_to=62)
    # Its top, pricked before it was baked: each hole goes down, and the dough has drawn in round it.
    ring = lambda c, k, m__: [c + Vector((math.cos(math.tau * i / m__), math.sin(math.tau * i / m__))) * k for i in range(m__)]
    holes = [ring(c, .0056, 10) for c in pricks]
    more = [q for q in (Vector((.0125 * i + .003 * math.sin(i * 7 + j * 3), .0125 * j + .003 * math.sin(i * 5 + j * 11))) for i in range(1, 13) for j in range(1, 13)) if clear(q, .009) and all((q - c).length > .011 for c in pricks)]
    level(p, top, holes, lambda x, z: at(Vector((x, z)), swell(Vector((x, z))) - (.0006 if any((Vector((x, z)) - c).length < 1e-5 for c in top) else 0)), "crumbly", more, colour=brown, soft_to=62)
    for c in pricks:
        y = swell(c + Vector((.0056, 0)))
        p.lathe([(.0056, y), (.0046, y - .0014), (.0037, y - .0060), (0, y - .0072)], tuple(at(c, 0)), "crumbly", 10, caps=False, colour=lambda q: "#8a5628" if q.y > .0375 else "#5c3416")
    for c, s, a in fruit:                                                          # a currant or three, wrinkled, and burnt a little
        p.ball(s, tuple(at(c, swell(c) + .0004)), "wax", (1.15, .58, .9), 10, (0, a, 8), rough=.9, colour=lambda q: mix("#1c0f0c", "#53302a", max(0, min(1, (q.y - .0405) / .0050))))
for k, name in enumerate(("biscuit", "biscuit_bit", "biscuit_bit_2")):
    b = r.part(name if k < 2 else "biscuit_bit", tuple(T(.36, -.16, .0115)), (0, 24, 0), loose=True, smooth_angle=50, **(dict(edible=dict(stages=["biscuit_bit", "biscuit_bit_2"], returns=40, name="Biscuit", crumbcolour="#d8a35c")) if k == 0 else {}))
    crumb(b, k)
# A birthday candle in the wax that ran down it, striped as they are.
CQ = T(.38, .22)
can = r.part("candle", tuple(CQ), smooth_angle=60, lm=0, touch=dict(sounds=["tink_0", "tink_1"], volume=.3))
can.lathe([(.125, .0005), (.118, .010), (.085, .020), (.062, .034), (.050, .070), (.048, .080)], (0, 0, 0), "wax", 22, wobble=.16, colour="#efe4cc")
CH_ = .46
for k in range(8):                                                            # four stripes and what is between them, each its own piece of wax
    def twisted(u, v):
        a = -math.tau * (k + u) / 8 + v * 4.2
        rr = .040 * (1 + .05 * math.sin(math.pi * u) * (1 if k % 2 else -.6)) * (1 - .10 * max(0, v - .9) / .1)
        return Vector((math.cos(a) * rr, .02 + CH_ * v, math.sin(a) * rr))
    can.sheet(twisted, 4, 20, "wax", colour="#cf7f76" if k % 2 else "#f3ead6", soft_to=80)
can.lathe([(.0355, .455), (.036, CH_ + .022), (.028, CH_ + .024), (.012, CH_ + .014), (0, CH_ + .013)], (0, 0, 0), "wax", 20, caps=False, colour="#f3ead6")
can.tube([(0, CH_ + .005, 0), (.001, CH_ + .035, 0), (.006, CH_ + .058, .002)], .0055, "ink", 6)
FQ = CQ + Vector((.004, CH_ + .045, .001))
r.spot("flame", tuple(FQ), name="birthday", size=[.055, .13, .055], relights=60, light=dict(colour="#ffbe74", power=.9, reach=3.4, bulb=.05))
r.light(tuple(FQ + Vector((0, .09, 0))), "#ffb45e", .75, 3.4, bulb=.05)

# -- to sit on: a roll of stamps each, with a seal on it ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def roll(name, at, yaw, design, colour, emblem, seed):
    RR, RH = .255, .40
    p = r.part(name, at, (0, yaw, 0), solid=True, smooth_angle=45, touch=dict(sounds=["thud_0", "page_0"], volume=.25))
    four = 4
    u0, v0, u1, v1 = cell(3, 3, design, 0)
    for k in range(four):                                                        # once round is four stamps
        a0 = math.tau * k / four
        leaf(p, lambda u, v: (math.cos(a0 + u * math.tau / four) * RR, .012 + v * RH, math.sin(a0 + u * math.tau / four) * RR), 10, 1, "art_stamps", "paper", .008, box=(u0, v0, u1, v1), under="#efe6d2")
        a = a0
        for j in range(9):
            p.lathe([(.0085, 0), (.007, .0012), (0, .0012)], (math.cos(a) * (RR + .0004), .034 + j * .044, math.sin(a) * (RR + .0004)), "black", 7, euler(facing(Vector((math.cos(a), 0, math.sin(a))), Vector())), caps=False, colour="#ffffff")
    for y, up in ((.012, -1), (.012 + RH - .004, 1)):                       # wound: every turn a hair higher or lower than the last
        turns = 11
        prof = []
        for k in range(turns + 1):
            q = .060 + (RR - .008 - .060) * k / turns
            prof += [(q, y + up * (.002 + .004 * (k % 3))), (q + .012, y + up * (.002 + .004 * (k % 3)))] if k < turns else [(q, y)]
        prof = [(.055, y - up * .05)] + prof
        p.lathe(prof if up < 0 else prof[::-1], (0, 0, 0), "paper", 30, caps=False, colour="#e9dfc8")
    p.lathe([(.055, .02), (.055, RH)][::-1], (0, 0, 0), "paper", 16, caps=False, colour="#a5764a")
    # The loose end of it.
    leaf(p, lambda u, v: (RR + .010 + u * .02 + .10 * u * u, .012 + v * RH, .02 + u * .40), 8, 1, "art_stamps", "paper", .008, box=(u0, v0, u1, v1), under="#efe6d2")
    t = seal(p, (0, .012 + RH + .006, 0), .305, colour, seed, (0, 30 * seed, 0), emblem, 1.25)
    r.spot("seat", (at[0], RH + .06 + at[1], at[2]), (0, math.degrees(math.atan2(TX - at[0], TZ - at[2])), 0), name=name + " seat")
roll("stool", (-.47, .016, 1.84), 140, 5, "#a03a34", "sun", 1)
roll("stool_2", (1.41, .004, 2.22), 60, 4, "#2f5a50", "flower", 2)

# -- the rug: the front of a postcard --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
rug = r.part("rug", (.20, .0015, 1.98), (0, -9, 0), smooth_angle=60, touch=dict(sounds=["page_0"], volume=.12, size=[2.3, .1, 1.6]))
RW, RL = 2.50, 1.76
def rug_at(u, v):
    x, z = (u - .5) * RW, (v - .5) * RL
    c = max(0, (u - .86) + (.16 - v)) * 1.0                               # one corner has been bent up for good
    d = max(0, (.10 - u) + (v - .90))
    return Vector((x - c * .15, .0125 + .30 * c ** 1.5 * (c > 0) + .20 * d ** 1.5, z + c * .12))
leaf(rug, rug_at, 34, 24, "art_postcard", "paper", .0105, under="#efe6d2")

# -- upon the walls: what envelopes have inside ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
paper_ = r.part("lined_walls", smooth_angle=60, touch=dict(sounds=["rustle_1"], volume=.1, radius=.4, at_local=list(W(FAR, 3.0, 2.0, .05))))
def over(i, s):
    """How much further out the paper is there, for going over where the metal is double."""
    return .046 * max(0, min(1, (.42 - (s if i == LEFT else LONG[i] - s)) / .10))


def patch(i, s0, s1, y0, y1, k, layer, torn, tint, seed):
    """One envelope, cut open and pasted up. The lower the layer, the sooner it was."""
    own = random.Random(seed)
    lift = [own.uniform(0, 1) ** 2 * .07 if layer > 1 and (torn or v < 1) else 0 for v in (0, 0, 1, 1)]        # only what nothing else lies on
    curls = lambda u, v: sum(a * max(0, 1 - 4.5 * math.hypot(u - x, v - z)) ** 1.6 for a, (x, z) in zip(lift, ((0, 0), (1, 0), (0, 1), (1, 1))))
    n_ = Vector((seed * 3.1, 0, 0))
    skew = own.uniform(-.02, .02)
    def at(u, v):
        s = s0 + (s1 - s0) * u + skew * v
        y = y0 + (y1 - y0) * v + skew * (u - .5) * -1
        if torn and v > .99:
            y += .075 * noise.noise(n_ + Vector((u * 5, 0, 0))) + .030 * noise.noise(n_ + Vector((u * 17, 3, 0)))
        out = .008 + .0075 * layer + curls(u, v)
        out += over(i, s)
        return W(i, max(.004, min(LONG[i] - .004, s)), max(.006, y), out)
    leaf(paper_, lambda u, v: at(1 - u, v), 12, 8, "art_linings", "paper", .005, box=cell(3, 2, k, .008), colour=tint, under="#efe7d6", lies=lambda u, v: curls(1 - u, v) < .004 and v < .95)
    if torn:                                                           # where it tore, the white shows
        leaf(paper_, lambda u, v: at(1 - u, 1) + Vector((0, -.034 * (1 - v) * (1 + .7 * noise.noise(n_ + Vector((u * 23, 0, 0)))), 0)) + (W(i, 1, 1, .0045) - W(i, 1, 1, 0)), 12, 1, "paper", "paper", .002, size=(s1 - s0, .03), colour="#f6f0e2")
order = [0, 3, 1, 5, 4, 2, 1, 0, 5, 3, 2, 4]
turn_ = 0
for i, cuts, tops in ((RIGHT, (.10, 1.18, 2.16, 3.20, 4.12, 4.99), (2.55, 2.90, 2.62, 3.05, 2.70)),
                      (FAR, (.0, 1.02, 2.06, 3.02, 3.92), (2.95, 3.38, 3.02, 2.74)),
                      (LEFT, (.0, 1.0, 1.96, 2.98, 3.98, 4.78), (2.80, 3.10, 2.76, 3.06, 2.60))):
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        half = 1.36 + .14 * math.sin(k * 2 + i)
        for j, (y0, y1) in enumerate(((.012, half), (half - .05, tops[k]))):
            patch(i, a - (.03 if k else 0), min(LONG[i] - .01, b + .03), y0, y1, order[turn_ % 12], (k % 2) * 2 + j, j == 1, mix("#ffffff", "#d9cbb0", rng.random() * .5), 100 + turn_)
            turn_ += 1
        turn_ += 1

# -- stamps for pictures -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
album = r.part("stamp_pictures", smooth_angle=50, touch=dict(sounds=["page_0", "tink_0"], volume=.15, radius=.5, at_local=list(W(LEFT, 2.6, 3.4, .1))))
def framed(name, i, s, y, k, w, h, roll_, seed):
    """A stamp in a frame of matches, on a string from a drawing pin. It can be knocked crooked."""
    m = M(i, s, y, .066 + max(over(i, s - .4), over(i, s + .4)))
    e = euler(m)
    up_ = h / 2 + .24
    pin = m @ Vector((0, up_, .0))
    p = r.part(name, tuple(pin), e, turned=True, loose=True, smooth_angle=50, swing=dict(sounds=["tink_0", "wood_1"], volume=.25, limit=14, stiffness=26, damping=1.5, push=30))
    T0 = Matrix.Translation((0, -up_, .008)) @ Matrix.Rotation(math.radians(roll_), 4, "Z")
    stuck(p, T0 @ Matrix.Translation((0, 0, .004)), k, w, h, .008, seed)
    leaf(p, standing(w + .10, h + .10), 1, 1, "paper", "paper", .010, size=(w, h), colour="#22333c", m=T0 @ Matrix.Translation((0, -h / 2 - .05, -.012)))
    own = random.Random(seed)
    for a, b in (((-w / 2 - .055, -h / 2 - .13), (-w / 2 - .055, h / 2 + .10)), ((w / 2 + .055, -h / 2 - .11), (w / 2 + .055, h / 2 + .13))):
        p.box((.045, b[1] - a[1], .045), tuple(T0 @ Vector((a[0], (a[1] + b[1]) / 2, .016))), "wood_", euler(T0), bevel=.005)
        p.ball(.036, tuple(T0 @ Vector((a[0], b[1] + .01 if a[0] < 0 else a[1] - .01, .016))), "wax", (1, 1.45, 1), 18, colour=("#a5483e", "#33404a", "#3c6a5c")[seed % 3])
    for y_, s_ in ((-h / 2 - .055, -1), (h / 2 + .055, 1)):
        p.box((w + .22, .045, .045), tuple(T0 @ Vector((s_ * .012, y_, .062))), "wood_", euler(T0), bevel=.005)
        for x in (-1, 1):                                             # tied where they cross
            c = T0 @ Vector((x * (w / 2 + .055), y_, .040))
            for q in (-1, 1):
                p.tube([c + Vector((.031 * q, .031, .046)), c + Vector((-.031 * q, -.031, .046))], .007, "string", 5)
    for x in (-1, 1):
        cord(p, [(T0 @ Vector((x * w * .30, h / 2 + .055, .088))), Vector((x * .012, .004, .030))], .007, seg=5)
    tack(p, Matrix.Translation((0, 0, .022)), .040, deep=.085)
framed("picture_hare", FAR, 3.05, 2.42, 5, .54, .65, -2, 1)
framed("picture_moth", LEFT, 1.30, 2.62, 1, .54, .65, 2, 2)
framed("picture_boat", LEFT, 2.42, 3.40, 6, .54, .65, -1.5, 3)
framed("picture_light", RIGHT, .60, 2.78, 0, .50, .60, 1.5, 4)
for i, s, y, k, a in ((LEFT, 1.92, 2.34, 7, -5), (LEFT, 2.98, 4.05, 2, 4), (LEFT, 3.62, 4.32, 3, -3), (FAR, 3.52, 1.60, 8, 5), (RIGHT, 4.40, 2.98, 7, -4), (FAR, .42, 3.32, 2, 6), (FAR, 2.55, 3.20, 3, -4)):
    m = M(i, s, y, .046 + max(over(i, s - .25), over(i, s + .25)), a)
    z_, a = stuck(album, m, k, .46, .55, .022, int(s * 10)), 1.9 * k + s
    inked(album, m, z_, .46, .55, (.165 + .035 * math.sin(a), -.175 + .045 * math.cos(a)), .150, .16 * math.sin(a * 2))
    tack(album, m @ Matrix.Translation((0, .235, .006)), .030, deep=.05)

# The window: an envelope that has one, and a card behind it. Whoever wants another view turns the card round.
wm = M(FAR, 1.24, 2.34, .050, 1.2)
we = euler(wm)
win = r.part("window_envelope", tuple(wm.translation), we, smooth_angle=50, touch=dict(sounds=["page_0", "page_1"], volume=.35))
EW, EH = 1.94, 1.08
ww, wh, wx, wy = 1.06, .62, .20, -.04
def sheet_with_window(p):
    """The face of the envelope, in eight pieces round the hole, and the cut edge of that."""
    xs, ys = [-EW / 2, wx - ww / 2, wx + ww / 2, EW / 2], [-EH / 2, wy - wh / 2, wy + wh / 2, EH / 2]
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    puff = lambda x, y: .035 + .020 * (1 - (2 * x / EW) ** 4) * (1 - (2 * y / EH) ** 4)
    for a in range(3):
        for c in range(3):
            if a == c == 1:
                continue
            f_ = b.faces.new([b.verts.new((x, y, puff(x, y))) for x, y in ((xs[a], ys[c]), (xs[a + 1], ys[c]), (xs[a + 1], ys[c + 1]), (xs[a], ys[c + 1]))])
            for l in f_.loops:
                l[uv].uv = (l.vert.co.x / 1.1, l.vert.co.y / 1.1)
    p._take(b, "paper", Matrix(), uv="keep", colour="#eee4cd")
    ring = [(xs[1], ys[2]), (xs[1], ys[1]), (xs[2], ys[1]), (xs[2], ys[2])]
    zz = puff(xs[1], ys[1])
    p.sweep([(-.030, -.008), (-.004, -.008), (-.004, -.046), (.004, -.046), (.004, .007), (-.030, .007)], [(x, y, zz) for x, y in ring], "paper", up=(0, 0, 1), closed=True, colour="#d9cba9")
    p.sweep([(0, 0), (0, puff(EW / 2, EH / 2) - .001), (-.012, puff(EW / 2, EH / 2) - .006), (-.012, 0)], [(-EW / 2, EH / 2, 0), (-EW / 2, -EH / 2, 0), (EW / 2, -EH / 2, 0), (EW / 2, EH / 2, 0)], "paper", up=(0, 0, 1), closed=True, colour="#e4d8bc")
    p.box((EW - .03, EH - .03, .006), (0, 0, .009), "paper", bevel=0, colour="#e4d8bc")
sheet_with_window(win)
for x, y, a in ((-EW / 2 + .10, EH / 2 - .09, 0), (EW / 2 - .12, EH / 2 - .08, 0)):
    win.lathe([(.075, -.015), (.078, .010), (.075, .040), (.066, .048), (0, .048)], (x, y, .040), "wire", 20, (90, 0, 0), caps=False)              # magnets: it is a steel box
stuck(win, place((EW / 2 * -1 + .24, .24, .052), (0, 0, -3)), 8, .26, .312, .004, thick=.004, across=9)
for k, (name, sq) in enumerate((("view_day", 0), ("view_night", 1))):
    v = r.part(name, tuple(wm.translation), we, loose=True)
    u0, v0, u1, v1 = cell(2, 2, sq, .006)
    hh = (v1 - v0) * wh / ww
    v.card(ww + .05, wh + .05, (wx, wy, .016 + .002 * k), "art_cards", uv_box=(u0, v0 + (v1 - v0 - hh) * .16, u1, v0 + (v1 - v0 - hh) * .16 + hh))
pane = r.part("view", tuple(wm.translation), we, loose=True, toggle=dict(shows=["view_night"], hides=["view_day"], everyone=True, text="Another view", sound="page_0"), touch=dict(sounds=["rustle_0"], volume=.15))
pane.card(ww + .02, wh + .02, (wx, wy, .036), "cellophane")

# -- letters that lean where they fell ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def leaning(name, art, w, h, foot, head_out, i, s, colour, box=(0, 0, 1, 1), stamp_=None, flat_=False, thick=.034, seed=1, turn=False, roll_=0, **rig):
    """An envelope with a letter in it, its foot so far out from the wall and its head against it."""
    a, c = W(i, s, .012, foot), W(i, s, h * .98, head_out)
    x = (W(i, s + .3, 1, 0) - W(i, s - .3, 1, 0)).normalized()
    y = (c - a).normalized()
    z = x.cross(y).normalized()
    m = frame(y.cross(z), y, z, a) @ Matrix.Rotation(math.radians(roll_), 4, "Z")
    p = r.part(name, tuple(a), smooth_angle=50, **rig)
    m = Matrix.Translation(-a) @ m
    own = curl(.05, seed)
    bulge = lambda u, v: thick * (1 - .35 * max(abs(2 * u - 1), abs(2 * v - 1)) ** 7) + .030 * math.sin(math.pi * u) * math.sin(math.pi * v) + own(u, v) * .6 - .045 * math.sin(math.pi * v)
    if turn:                                                                # it stands on its short side, so the picture lies on its own
        leaf(p, lambda u, v: ((v - .5) * w, u * h, bulge(v, u)) , 10, 12, "art_" + art, "paper", pinched(thick), box=box, m=m, under=colour)
    else:
        leaf(p, standing(w, h, bulge), 12, 10, "art_" + art, "paper", pinched(thick), box=box, m=m, under=colour)
    if stamp_:
        x_, y_, k, sw_ = stamp_
        u, v = x_, y_
        q = Vector(((.5 - u) * w, v * h, bulge(u, v) + .016)) if not turn else Vector(((v - .5) * w, u * h, bulge(v, u) + .016))
        on_ = m @ Matrix.Translation(q) @ Matrix.Rotation(math.radians(-2 + (-90 if turn else 0)), 4, "Z")
        inked(p, on_, stuck(p, on_, k, sw_, sw_ * 1.2, .006, seed), sw_, sw_ * 1.2, ((x_ - .66) * (h if turn else w), (.81 - y_) * (w if turn else h)), (w if turn else h) * .098)
    return m, bulge
leaning("letter_ceri", "letter_ceri", 1.86, 2.64, .20, .085, RIGHT, 3.86, "#b7c7cc", stamp_=(.88, .82, 3, .52), seed=5, turn=True, roll_=-1.5, touch=dict(sounds=["book_1", "rustle_0"], volume=.3))
leaning("letter_wist", "letter_wist", 2.62, 1.84, .29, .13, RIGHT, 2.40, "#efe3c8", stamp_=(.885, .80, 5, .46), seed=6, roll_=1.2, touch=dict(sounds=["book_1", "rustle_0"], volume=.3))

# One that came this morning, or that nobody has answered: its back to the room, sealed, and it opens.
a, c = W(RIGHT, 1.16, .012, .56), W(RIGHT, 1.16, .70, .43)
IW, IH = .92, .64
y_ = (c - a).normalized(); x_ = (W(RIGHT, 1.4, .5, 0) - W(RIGHT, .9, .5, 0)).normalized(); z_ = x_.cross(y_).normalized()
im_ = frame(y_.cross(z_), y_, z_, a) @ Matrix.Rotation(math.radians(-2), 4, "Z")
inv = r.part("invitation", tuple(a), euler(im_), smooth_angle=45, touch=dict(sounds=["rustle_0"], volume=.2))
inv.box((IW, IH, .010), (0, IH / 2, -.010), "paper", bevel=0, colour="#c9a08c")
cx, cy = 0, IH * .47                                                        # three flaps, pasted; the lining is seen in the mouth
flat3 = lambda pts, z, colour, lift=.004: inv.mesh([(x, y, z) for x, y in pts] + [(x, y, z - lift) for x, y in pts], [tuple(range(len(pts))), tuple(range(2 * len(pts) - 1, len(pts) - 1, -1)), *((i, i + len(pts), (i + 1) % len(pts) + len(pts), (i + 1) % len(pts)) for i in range(len(pts)))], "paper", colour=colour)
leaf(inv, lambda u, v: ((.5 - u) * (IW - .02), IH * .30 + v * IH * .69, -.0015), 2, 2, "art_linings", "paper", .003, box=cell(3, 2, 3, .01))
flat3([(IW / 2 - .06, .10), (IW / 2 - .06, IH - .055), (-IW / 2 + .06, IH - .055), (-IW / 2 + .06, .10)], .0075, "#f6efde")                      # what is in it
flat3([(IW / 2, 0), (IW / 2, IH), (.05, cy)], .013, "#d4ab96")
flat3([(-IW / 2, IH), (-IW / 2, 0), (-.05, cy)], .0132, "#d4ab96")
flat3([(-IW / 2, 0), (IW / 2, 0), (.07, cy + .035), (0, cy + .055), (-.07, cy + .035)], .019, "#d9b09a", .005)
lm = im_ @ Matrix.Translation((0, IH, .022))
lid = r.part("invitation_flap", tuple(lm.translation), euler(lm), turned=True, loose=True, smooth_angle=45, hinge=dict(axis="x", open=-158, seconds=.8, text="Open", sound="page_0", shuts="rustle_1"))
out_ = [(IW / 2, 0), (-IW / 2, 0), (-.10, -IH * .58), (-.04, -IH * .635), (.04, -IH * .635), (.10, -IH * .58)]
lid.mesh([(x, y, .003) for x, y in out_] + [(x, y, -.0015) for x, y in out_], [tuple(range(6)), tuple(range(11, 5, -1)), *((i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6))], "paper", colour="#dcb49e")
inn = [(x * .93, y * .95 - .008) for x, y in out_]
b = bmesh.new()
uv = b.loops.layers.uv.new("UVMap")
u0, v0, u1, v1 = cell(3, 2, 3, .01)
f_ = b.faces.new([b.verts.new((x, y, -.0030)) for x, y in inn])
for l in f_.loops:
    l[uv].uv = (u0 + (u1 - u0) * (.5 + l.vert.co.x / IW), v0 + (v1 - v0) * .6 * (1 + l.vert.co.y / IH))
f_.normal_update()
if f_.normal.z > 0:
    f_.normal_flip()
lid._take(b, "art_linings", Matrix(), uv="keep")
seal(lid, (0, -IH * .565, .003), .088, "#a03a34", 3, (90, 0, 0), "flower", 1.2)

# One half way in. It is what holds the flap.
LU = 2.60
base_ = D(LU, SB + .05, 0)
late = r.part("letter_half_in", tuple(base_), loose=False, smooth_angle=50, touch=dict(sounds=["rustle_0", "book_0"], volume=.25))
def halfway(u, v):
    t = (u - .58) * 1.15
    return D(LU + (.5 - v) * .80, SB + .070 - .10 * max(0, t) ** 1.7 - .10 * t + .014 * math.sin(math.pi * v), t) - base_
leaf(late, halfway, 18, 8, "art_letters", "paper", pinched(.026, .3), box=cell(2, 3, 5), under="#e9dcc2")
# Two that came before it, on the floor by the door; a third stands behind the parcel.
fallen = r.part("fallen_letters", smooth_angle=50, touch=dict(sounds=["page_0", "rustle_1"], volume=.2, size=[1.0, .1, .8], at_local=[.98, .06, .45]))
for k, (x, z, a, w, h, sq) in enumerate(((.98, .40, 12, .92, .61, 3), (1.04, .46, -24, .86, .57, 1), (.92, .50, 58, .80, .53, 4))):
    c = curl(.06, 30 + k)
    leaf(fallen, lying(w, h, lambda u, v, c=c, k=k: c(u, v) + .010 * math.sin(math.pi * u) * math.sin(math.pi * v) - .008 * max(abs(2 * u - 1), abs(2 * v - 1)) ** 7), 14, 10, "art_letters", "paper", pinched(.020, .25), box=cell(2, 3, sq), m=place((x, .022 + k * .028, z), (0, a, 0)), under="#dccdb0")
    if k != 1:                                                              # that one lies under the others
        u, v = .872, .775
        y = c(u, v) + .010 * math.sin(math.pi * u) * math.sin(math.pi * v) - .008 * max(abs(2 * u - 1), abs(2 * v - 1)) ** 7
        on_ = place((x, .022 + k * .028, z), (0, a, 0)) @ frame(Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), Vector(((u - .5) * w, y + .0085, (v - .5) * h)))
        inked(fallen, on_, stuck(fallen, on_, (6, 0, 2)[k], .130, .156, .002, 70 + k, .004, 7), .130, .156, ((u - .64) * w, (.80 - v) * h), h * .098)

# -- where one stamps things --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
sm = place((PX + PW / 2 + .056, 1.42, .80), (0, 90, 1.2))
se = euler(sm)
blot = r.part("writing_paper", tuple(sm.translation), se, smooth_angle=50, touch=dict(sounds=["page_0", "page_1"], volume=.35))
sheet_z = lambda u, v: .012 * abs(math.sin(u * 5 + v * 3)) * (1 - v) + .05 * max(0, .16 - v) ** 1.0 * (u - .5) ** 2
leaf(blot, standing(.92, 1.22, sheet_z), 14, 16, "paper", "paper", .008, size=(.9, 1.2), colour="#f4eddc", m=Matrix.Translation((0, -.61, 0)))
for s in (-1, 1):
    tack(blot, Matrix.Translation((s * .40, .555, .010)), .042, deep=.06)
# A few that somebody made earlier.
def print_star(p, x0, y0, turn_by, rad, colour, n=5):
    """Ink from a rubber stamp: flat on the paper, however that lies."""
    on = lambda x, y: Vector((x0 + x, y0 + y, sheet_z(.5 - (x0 + x) / .92, (y0 + y + .61) / 1.22) + .0032))
    c, s = math.cos(math.radians(turn_by)), math.sin(math.radians(turn_by))
    at = lambda x, y: on(x * c - y * s, x * s + y * c)
    for t in range(n):
        a = math.tau * t / n
        mid, long, wide = rad * .64, rad * .36, rad * .255
        ring = [(mid + long * math.cos(e), wide * math.sin(e) * (1 + .30 * math.cos(e))) for e in (math.tau * i / 16 for i in range(16))]
        turn = lambda x, y: at(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))
        p.mesh([turn(*q) for q in ring] + [turn(mid, 0)], [(i, (i + 1) % 16, 16) for i in range(16)], "paper", closed=False, colour=colour)
    p.mesh([at(rad * .17 * math.cos(math.tau * i / 14), rad * .17 * math.sin(math.tau * i / 14)) for i in range(14)], [tuple(range(14))], "paper", closed=False, colour=colour)
for x, y, a, c in ((-.26, .34, 10, "#3a4a72"), (.02, .40, 40, "#8a4a44"), (.27, .30, -8, "#3a4a72")):
    print_star(blot, x, y, a, .085, c)
mark = r.part("marks", tuple(sm @ Vector((0, -.16, .024))), se, trace=dict(chalk=True, regrow=600, pixels=512), loose=True, turned=True, floats=True)
mark.card(.84, .78, (0, 0, 0), "wet_ink")

# The pad: a tin with felt in it, on two packets, and its lid.
PM = place((.05, 0, .52), (0, 86, 0))
padm = r.part("ink_pad", tuple(PM.translation), (0, 86, 0), solid=True, smooth_angle=45, touch=dict(sounds=["metal_1", "tink_2"], volume=.25))
bundle(padm, (0, .001, 0), (.82, .46, .58), 8, 0, 91, True, ("#d9c3a6", "#c3cfd0", "#efe4cc", "#b98f70"))
TY = .463
rect = lambda w, d, y: [(-w / 2, y, -d / 2), (w / 2, y, -d / 2), (w / 2, y, d / 2), (-w / 2, y, d / 2)]
tin(padm, .76, .54, [(.20, 0), (.010, 0), (0, .010), (0, .096), (.004, .106), (.010, .110), (.016, .106), (.020, .096), (.020, .012), (.20, .012)], "lacquer_", (0, TY, 0), colour="#27424c")
padm.box((.70, .075, .48), (0, TY + .048, 0), "felt_ink", bevel=.022, segments=2)
# Its lid leans on the pile.
lidm = PM @ place((0, .020, .402), (0, 180, 0)) @ place((0, 0, 0), (-78, 0, 0))
plid = r.part("ink_lid", tuple(lidm.translation), euler(lidm), smooth_angle=45, touch=dict(sounds=["metal_1"], volume=.25))
tin(plid, .784, .566, [(.20, .032), (.024, .032), (.015, .024), (.014, .004), (.009, 0), (.003, .001), (0, .006), (0, .026), (.004, .036), (.013, .040), (.044, .040), (.054, .046), (.20, .046)], "lacquer_", (0, 0, .283), colour="#2f5563")
plid.lathe([(.12, .046), (.115, .052), (.10, .054), (.095, .049), (0, .049)], (0, 0, .283), "bright_brass", 26, caps=False)

# A stamp made of rubber, and the lead out of a pencil. Both leave a mark on the paper.
def rubber_stamp(p, k, colour, star=5):
    """It stands on its rubber at the origin."""
    p.box((.62 * k, .10 * k, .46 * k), (0, .115 * k, 0), "wood_", bevel=.014 * k, segments=2)
    p.box((.585 * k, .045 * k, .425 * k), (0, .045 * k, 0), "rubber", bevel=.006 * k, colour="#a4564a")
    p.box((.56 * k, .016 * k, .40 * k), (0, .019 * k, 0), "rubber", bevel=.004 * k, colour="#33405e")
    for t in range(star):                                                          # and what it prints, cut in it: five petals and a heart
        a = math.tau * t / star
        petal = [(.105 + .060 * math.cos(e), .042 * math.sin(e) * (1 + .3 * math.cos(e))) for e in (math.tau * i / 12 for i in range(12))]
        p.prism([((x * math.cos(a) - z * math.sin(a)) * k, (x * math.sin(a) + z * math.cos(a)) * k) for x, z in petal], .013 * k, (0, 0, 0), "rubber", colour="#46557c")
    p.cyl(.028 * k, .013 * k, (0, 0, 0), "rubber", seg=14, colour="#46557c")
    turned_ = [(.072, .158), (.094, .168), (.098, .180), (.086, .200), (.060, .226), (.0555, .245), (.0535, .330), (.060, .420), (.079, .520), (.103, .615), (.122, .705), (.127, .775), (.118, .840), (.095, .888), (.058, .915), (.022, .924), (0, .925)]
    p.lathe([(a * k, b * k) for a, b in turned_], (0, 0, 0), "paint_gloss", 32, caps=False, colour=lambda q: mix(colour, "#c98d74", max(0, min(1, .10 + .30 * noise.noise(q * 22) + .35 * math.exp(-((q.y / k - .19) / .02) ** 2)))))
    p.lathe([(.056 * k, .246 * k), (.064 * k, .249 * k), (.068 * k, .258 * k), (.066 * k, .270 * k), (.068 * k, .282 * k), (.064 * k, .291 * k), (.055 * k, .294 * k)], (0, 0, 0), "brass", 28, caps=False)
hand = r.part("hand_stamp", tuple(PM @ Vector((.14, TY + .0865, .04))), (0, 60, 0), loose=True, smooth_angle=45, grab=dict(name="Rubber stamp", mass=.3, tags_out=["Weapon"], tip=[0, .02, 0], radius=.05, home_after=90, lands="wood"), touch=dict(sounds=["thud_1", "click"], volume=.25, tags=["Hand", "Finger"]))
rubber_stamp(hand, .34, "#8a3a30")
stub = r.part("stub", tuple(PM @ Vector((-.27, TY + .087, .06))), (0, 70, 0), loose=True, smooth_angle=45, grab=dict(name="Lead", mass=.1, tags_out=["Brush"], tip=[0, 0, .17], radius=.035, home_after=90, lands="wood"))
# All there is left of a pencil: red paint on six sides, pale wood where the knife went, a grey point; and at the other end a brass
# collar, pinched on, with the last of a rubber in it. It lies on one of its sides.
RS, TIP = .0285, .172
CS = RS * .866 + .0006                                                          # how high its middle is
hexed_ = [(k + t) / 6 * math.tau for k in range(6) for t in (0, .10, .5, .90)]
flat_at = lambda a: RS * min(.972, .866 / math.cos(a % (math.pi / 3) - math.pi / 6))
round_ = lambda rr, z: [(math.cos(a) * rr, CS + math.sin(a) * rr, z) for a in hexed_]
along_it = lambda q: (abs(math.atan2(q.x, q.y - CS)) * RS, q.z)
SLOPE = .235
bare_at = [TIP - flat_at(a) / SLOPE + .0022 * math.sin(k * 2.3) for k, a in enumerate(hexed_)]
sides_ = lambda k, z: [(math.cos(a) * flat_at(a) * k, CS + math.sin(a) * flat_at(a) * k, z if isinstance(z, float) else z[i]) for i, a in enumerate(hexed_)]
stub.loft([sides_(1, -.098), sides_(1, -.030), sides_(1, bare_at)], "paint_gloss", soft=False, colour=lambda q: mix("#a8352b", "#d98a72", max(0, min(1, .9 * noise.noise(q * 60) - .1 + .5 * (math.hypot(q.x, q.y - CS) > RS * .95)))))
stub.loft([sides_(1.012, -.0935), sides_(1.012, -.0865)], "paint_gloss", soft=False, colour="#f0e2bf")
stub.loft([sides_(.975, bare_at), round_(.0165, TIP - .0165 / SLOPE), round_(.0088, TIP - .0088 / SLOPE)], "wood_", soft=True, uv_all=along_it, colour=lambda q: mix("#ffffff", "#c89a68", max(0, min(1, .35 + 1.2 * noise.noise(Vector((q.x * 160, q.y * 160, q.z * 14)))))))
stub.loft([round_(.0091, TIP - .0091 / SLOPE + .001), round_(.0058, TIP - .0058 / SLOPE - .001), round_(.0030, TIP - .008), round_(.0013, TIP - .0015), [(0, CS, TIP)]], "lacquer_", colour="#3a3b42")
stub.loft([round_(rr, z) for rr, z in ((.0262, -.148), (.0282, -.1465), (.0282, -.141), (.0262, -.139), (.0262, -.136), (.0282, -.134), (.0282, -.121), (.0264, -.119), (.0264, -.116), (.0282, -.114), (.0282, -.096), (.0270, -.0945))], "brass", soft=False, soft_to=80,
          colour=lambda q: "#fff4e0" if math.hypot(q.x, q.y - CS) > .0272 else "#8a6438")
stub.loft([round_(.0245, -.146), round_(.0248, -.158), [(x, y, z + .10 * (y - CS)) for x, y, z in round_(.0232, -.1665)], [(x, y, z + .10 * (y - CS)) for x, y, z in round_(.0165, -.1700)], [(0, CS, -.1712)]], "rubber", colour=lambda q: mix("#cf8478", "#6e5a58", max(0, min(1, (-.160 - q.z) / .010 + noise.noise(q * 90)))))

# -- under the stairs ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
nook = r.part("nook", solid=True, smooth_angle=45, touch=dict(sounds=["cloth_0", "book_0"], volume=.25))
bundle(nook, (-1.70, .001, 2.16), (.58, .20, 1.22), 4, 1, 95, True, ("#3b5a63", "#8f5a45", "#566b4a"), loose_=.02, books=True)
bundle(nook, (-1.71, .206, 2.15), (.56, .15, 1.16), 3, -1.5, 96, True, ("#c9a765", "#8f5a45", "#3b5a63"), loose_=.02, books=True)
f._pad(nook, (.58, .11, 1.16), (-1.70, .425, 2.15), "cotton", -.5, .4, "velvet_green")
pad(nook, (-1.86, .665, 1.80), .40, "velvet_red", (72, 84, 0), .40)
pad(nook, (-1.86, .635, 2.52), .36, "kerchief", (70, 97, 10), .40)
r.spot("seat", (-1.60, .47, 1.88), (0, 90, 0), name="nook seat")
r.spot("seat", (-1.60, .47, 2.44), (0, 92, 0), name="nook seat")
# A curtain cut from the edge of an envelope that has flown.
CX = -1.115
cur = r.part("curtain", (CX, 2.02, 2.72), (0, 90, 0), turned=True, loose=True, smooth_angle=70, swing=dict(sounds=["rustle_0", "rustle_1"], volume=.3, limit=16, stiffness=18, damping=1.6, size=[.5, 1.5, .2], at_local=[0, -.8, 0]), burn=dict(takes=10, burnt="curtain_ash", flame=.8))
cw, ch = .50, 1.86
def pleat(u, v):
    x = (.5 - u) * cw * (1 + .12 * v)
    return Vector((x, -.03 - ch * v, .040 * math.sin(u * math.tau * 3.5) * (.5 + .5 * v) + .018 * math.sin(u * 9 + v * 4)))
leaf(cur, lambda u, v: pleat(u, 1 - v), 34, 12, "airmail", "paper", .007, size=(cw * 1.6, ch), under="#e6dcc6", soft=80)
for k in range(4):
    x = (k / 3 - .5) * cw * .86
    cur.tube([(x + math.cos(a) * 0, .008 + math.cos(a) * .040, math.sin(a) * .040) for a in (math.tau * i / 14 for i in range(15))], .007, "wire", 6, _smooth=True)
ash_ = f.ash(r, (CX, .004, 2.72), .22, 7, "curtain_ash", wood=False)
crod = r.part("curtain_rod", loose=False)
crod.tube([(CX, 2.043, 3.22), (CX, 2.043, 1.86)], .013, "wire", 8, ends="round")
for z in (1.90, 3.16):
    k_ = (LZ0 - z) / run
    yy = LAND + rise * (k_ + .5) - drop
    if yy > 2.05:
        cord(crod, [(CX - .03, yy - .06, z), (CX, 2.05, z), (CX, 2.02, z), (CX + .008, 2.04, z + .01)], .008)

# -- light -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# A lantern: a stamp collector's glassine bag with one small lamp in it, on a chain of paper clips.
LX, LZ = .44, 1.92
hook = Vector((LX, lid_at(LX, LZ), LZ))
hq = r.part("lantern_hook", loose=False)
hq.lathe([(.075, 0), (.075, -.014), (.060, -.026), (0, -.026)][::-1], tuple(hook + Vector((0, .006, 0))), "wire", 18, caps=False)
hq.tube(through([hook + Vector(q) for q in ((0, -.01, 0), (0, -.08, 0), (.045, -.12, 0), (.05, -.17, 0), (0, -.20, 0), (-.045, -.16, 0))], steps=4)[0], .013, "wire", 7, _smooth=True, ends="round")
start = hook.y - .19
lan = r.part("lantern", (LX, start, LZ), (0, 20, 0), turned=True, loose=True, smooth_angle=60,
             swing=dict(sounds=["rustle_1", "tink_0"], volume=.3, stiffness=10, damping=.9, push=24, limit=14, radius=.42, at_local=[0, -2.55, 0]),
             lamp=dict(bulb="glassine", dry=True, tough=True, light=dict(colour="#ffdcae", power=2.8, reach=6.5, bulb=.16, at=[0, -2.62, 0])))
links, y = 4, .02
for k in range(links):
    clip(lan, Matrix.Translation((0, y - .27, 0)) @ Matrix.Rotation(math.radians(90 * (k % 2) + 6 * k), 4, "Y"), .58, .15, .0125)
    y -= .532
yt = y - .033
lw, lh, ld = .52, .70, .15
def bag_(side, u, v):
    """A flat bag with something in it: two faces that meet along the sides, and are nearly shut at the top."""
    x, b = 2 * u - 1, max(0, min(1, (1 - v) / .9))
    fat = math.sin(math.pi * .82 * b) ** .7 * (1 - abs(x) ** 2.6)
    crease = .006 * noise.noise(Vector((x * 2, v * 6, side))) + .010 * math.exp(-((x - side * .35) / .06) ** 2) * (v - .3)
    return Vector((x * lw / 2 * (1 - .035 * math.sin(math.pi * b)), yt - .10 - lh * (1 - v) + .02 * abs(x) ** 3 * (1 - v), side * ((ld + crease) * fat + .004)))
glow_ = lambda q: mix("#ffffff", "#e0a468", max(0, min(1, ((q - Vector((0, yt - .10 - lh * .62, 0))).length - .10) / .36)))
for side in (-1, 1):
    lan.sheet(lambda u, v: bag_(side, 1 - u if side > 0 else u, v), 18, 14, "glassine", colour=glow_, soft_to=80)
lan.sheet(lambda u, v: bag_(-1, u, 0).lerp(bag_(1, u, 0), 1 - v) - Vector((0, .018 * math.sin(math.pi * v), 0)), 18, 4, "glassine", colour="#e0a468", soft_to=80)       # the fold at its foot
for x in (-1, 1):
    lan.tube([bag_(0, .5 + x * .5, v / 10) for v in range(11)], .0045, "paper", 5, colour="#e8d4ae")
lan.box((lw * .92, .055, .032), (0, yt - .095, 0), "paper", bevel=.006, colour="#efe2c4")
lan.tube([(-.05, yt - .085, 0), (-.04, yt + .012, 0), (0, yt + .040, 0), (.04, yt + .012, 0), (.05, yt - .085, 0)], .010, "wire", 7, _smooth=True)
r.light((LX, start + yt - .10 - lh * .6, LZ), "#ffdcae", 2.8, 6.5, bulb=.16)

# A string of little ones, along a wire with a rubber band here and there, from over the stairs round to the letters.
way = [W(LEFT, 3.20, 3.62, .09), W(LEFT, 2.05, 3.02, .09), W(LEFT, .95, 3.56, .08), W(LEFT, .16, 3.02, .16), W(FAR, 3.42, 2.92, .09), W(FAR, 2.42, 3.52, .08), W(FAR, 1.40, 3.18, .10), W(FAR, .30, 3.55, .14), W(RIGHT, 4.62, 3.04, .10), W(RIGHT, 3.55, 3.42, .09), W(RIGHT, 2.55, 2.92, .10), W(RIGHT, 1.60, 3.36, .09), W(RIGHT, 1.02, 3.44, .07)]
line, _ = through(way, steps=9)
low_, _ = through([W(LEFT, 3.26, 1.62, .06), W(LEFT, 2.75, 1.36, .08), W(LEFT, 2.25, 1.60, .07), W(LEFT, 1.86, 1.40, .08), W(LEFT, 1.50, 1.62, .06)], steps=6)      # and a short one under the stairs
wirep = r.part("fairy_wire", loose=False, lm=0)
for q in (line, low_):
    wirep.tube(q, .0065, "copper", 5, _smooth=True)
fairy = r.part("fairy_lights", tuple(line[len(line) // 2]), loose=True, lm=0, lamp=dict(bulb="led", tough=True, dry=True, light=dict(colour="#ffd6a4", power=1.0, reach=5, bulb=.3, at=[.1, .05, -.5])), touch=dict(sounds=["tink_0", "tink_1"], volume=.2, radius=.5))
base = line[len(line) // 2]
for on, k in [(line, k) for k in range(2, len(line) - 1, 3)] + [(low_, k) for k in range(2, len(low_) - 1, 3)]:
    q = on[k]
    d = (on[k + 1] - on[k - 1]).normalized()
    dn = Vector((.3 * math.sin(k * 2.1), -1, .3 * math.cos(k * 1.3))).normalized()
    dn = (dn - d * dn.dot(d)).normalized()
    fairy.ball(.030, tuple(q + dn * .034 - base), "led", (1, 1, 1), 12)
    wirep.lathe([(.013, -.004), (.017, .004), (.015, .014), (.008, .018)], tuple(q), "bright_brass", 8, euler(facing(dn, Vector())))
for i, s, y in ((LEFT, 2.4, 1.35), (LEFT, 2.05, 3.0), (LEFT, .7, 3.3), (FAR, 2.42, 3.4), (FAR, .5, 3.4), (RIGHT, 3.55, 3.3), (RIGHT, 1.6, 3.3)):
    r.light(tuple(W(i, s, y, .30)), "#ffd29c", .36, 3.2, bulb=.10)

# The hall's own light, which comes in with the post.
sc = D((S0 + S1) / 2 - .22, (SB + ST) / 2, -.05)
elev, yaw_ = 45, 13
way_ = Vector((math.sin(math.radians(yaw_)) * math.cos(math.radians(elev)), -math.sin(math.radians(elev)), math.cos(math.radians(yaw_)) * math.cos(math.radians(elev))))
r.light(tuple(sc - way_ * 6.0), "#ffecd0", 9.5, 30, "spot", rot=(elev, yaw_, 0), angle=30, bulb=.06, look=11)
r.light(tuple(D((S0 + S1) / 2, SB + .20, .16)), "#fff3e4", 1.9, 7, "area", rot=(28, OPEN, 0), size=(S1 - S0 - .3, .30), look=2.4)
r.light((1.86, 2.5, -.50), "#fff3e4", 2.3, 7, "area", rot=(4, -14, 0), size=(.40, 4.4), look=2.6)
shaft = r.part("shaft", loose=True, lm=0, floats=True)
shaft.lathe([(1 + .05 * t, 5.6 * t) for t in (0, .2, .5, .8, 1)], tuple(sc + way_ * .30), "beam_", 32, (90 + elev, yaw_, 0), caps=False, scale=(1.02, 1, .17))
r.spot("bits", tuple(sc + way_ * 2.8), (elev, yaw_, 0), name="dust in the light", of="motes", size=[2.0, .4, 5.0], rate=9)

# -- up among the ribs ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# Flags cut out of whatever was over, from the rail to the far corner.
bunt = r.part("bunting", loose=True, lm=0, smooth_angle=60, touch=dict(sounds=["rustle_0"], volume=.2, radius=.6, at_local=[.2, 3.6, 2.2]))
A, B_ = Vector((PX + PW / 2 - .04, 3.93, PZ + PD / 2 - .055)), W(RIGHT, 4.30, 4.45, .035)
hang = lambda t: A.lerp(B_, t) + Vector((0, -.42 * 4 * t * (1 - t), 0))
cord(bunt, [hang(t / 28) for t in range(29)], .0085)
for k in range(13):
    t = .055 + k * .0735
    a, b = hang(t - .024), hang(t + .024)
    tilt_ = .06 * math.sin(k * 2.3)
    sq = (0, 2, 5, 1, 3, 4)[k % 6]
    side = (b - a).normalized().cross(Vector((0, 1, 0))).normalized()
    u0, v0, u1, v1 = cell(3, 2, sq, .02)
    fn = lambda u, v, a=a, b=b: b.lerp(a, .5 + (u - .5) * max(.02, v)) + Vector((0, .004 - .235 * (1 - v), 0)) + side * (tilt_ * (1 - v) + .02 * math.sin(3 * v + k))
    leaf(bunt, fn, 2, 4, "art_linings", "paper", .005, box=(u0, v0, u0 + (u1 - u0) * .75, v0 + (v1 - v0) * .55), under="#efe7d6")
# Cards that came from somewhere, held up with magnets.
high = r.part("high_cards", smooth_angle=50, lm=.6)
for i, s, y, a, w, h, art, bx, seed in ((RIGHT, 1.45, 4.35, 5, 1.12, .75, "letters", cell(2, 3, 0), 71), (FAR, 2.0, 4.74, -4, .80, .80, "cards", cell(2, 2, 2), 72), (LEFT, 4.28, 4.42, 3, .92, .62, "letters", cell(2, 3, 5), 73), (RIGHT, 3.42, 4.55, -3, .74, .74, "cards", cell(2, 2, 0), 74)):
    m = M(i, s, y, .040, a)
    c = curl(.10, seed)
    leaf(high, standing(w, h, lambda u, v, c=c: c(u, v)), 8, 6, "art_" + art, "paper", .010, box=bx, m=m @ Matrix.Translation((0, -h / 2, 0)), under="#e9dfc8")
    high.lathe([(.058, -.05), (.060, .010), (.058, .036), (.050, .043), (0, .043)], tuple(m @ Vector((.02, h / 2 - .10, .012))), "wire", 18, euler(m @ Matrix.Rotation(math.pi / 2, 4, "X")), caps=False)

# On the landing: a card for some occasion. It opens, and something stands up in it.
km = place((-1.72, LAND + .038, 4.44), (0, 158, 0))
kw_, kh_ = .56, .56
card = r.part("card_inside", tuple(km.translation), (0, 158, 0), smooth_angle=45)
leaf(card, standing(kw_, kh_), 1, 1, "art_cards", "paper", .010, box=cell(2, 2, 3), m=Matrix.Translation((0, 0, 0)))
for z, yy, colour, k in ((.040, .20, "#31415c", 1), (.075, .135, "#24344a", 2)):                    # hills, and a house on the nearer one
    pts = [(-kw_ / 2 + .02, .004)] + [(kw_ * (-.5 + .036 + .928 * t / 12), yy + .035 * math.sin(t * .8 * k + k)) for t in range(13)] + [(kw_ / 2 - .02, .004)]
    card.plate(pts, .005, (0, 0, z), "paper", colour=colour)
    for s in (-1, 1):
        card.box((.03, .010, z), (s * .16, .014, z / 2), "paper", bevel=0, colour=colour)
card.plate([(.05, .12), (.15, .12), (.15, .205), (.10, .250), (.05, .205)], .005, (0, 0, .082), "paper", colour="#a5523c")
card.plate([(.085, .150), (.115, .150), (.115, .185), (.085, .185)], .002, (0, 0, .0875), "paper", colour="#ffd98a")
card.lathe([(.055, 0), (.055, .004), (0, .004)], (-.12, .40, .004), "paper", 22, (90, 0, 0), colour="#f6e6b8")
kd = r.part("card_front", tuple(km @ Vector((kw_ / 2, 0, .100))), (0, 158, 0), turned=True, loose=True, smooth_angle=45, hinge=dict(open=-112, seconds=.8, text="Open", sound="page_0", shuts="page_0"))
leaf(kd, standing(kw_, kh_, lambda u, v: .006 * math.sin(math.pi * u)), 6, 2, "art_cards", "paper", .010, box=cell(2, 2, 2), m=Matrix.Translation((-kw_ / 2, 0, 0)), under="#f1e8d4")
card.box((.010, kh_, .100), (kw_ / 2 + .001, kh_ / 2, .046), "paper", bevel=0, colour="#efe4cc")

# What somebody pressed and sent: it has lost its colour and kept its shape.
FM = M(LEFT, .64, 2.18, .024, 7)
flower = r.part("pressed_flower", tuple(FM.translation), euler(FM), loose=False, smooth_angle=60, touch=dict(sounds=["rustle_1"], volume=.2, burst="petals", count=3, burstcolour="#a98ab0"), lm=0)
for k, (a, long, wide_) in enumerate(((60, .27, .26), (120, .27, .26), (4, .25, .23), (176, .25, .23), (270, .27, .31))):
    e = math.radians(a)
    ax, ay = Vector((math.cos(e), math.sin(e), 0)), Vector((-math.sin(e), math.cos(e), 0))
    face = k > 1                                                             # the two at the back are plain; the others have the face
    def petal(u, v, k=k, long=long, wide_=wide_, ax=ax, ay=ay):
        t = math.sin(v * math.pi / 2)                                            # closer together where it turns
        w = (max(0, 1 - ((t - .60) / .40) ** 2) ** .5 if t > .60 else .16 + .84 * math.sin(t / .60 * math.pi / 2) ** 1.25)
        notch = .035 * math.exp(-((u - .5) / .16) ** 2) * t ** 6 if k == 4 else 0
        x = (.006 + long * t) * (1 - notch) * (1 + .018 * math.sin(u * 13 + k) * t ** 4)
        y = (.5 - u) * wide_ * w * (1 + .02 * math.sin(v * 11 + k * 2))
        return ax * x + ay * -y + Vector((0, 0, .006 + .0052 * k + .006 * noise.noise(Vector((u * 3, v * 3, k))) * v + .010 * abs(2 * u - 1) ** 3 * v))
    def shade_(q, ax=ax, ay=ay, face=face, long=long, k=k):
        x, y = q.dot(ax), q.dot(ay)
        far = math.hypot(x, y) / long
        dry = .5 + .9 * noise.noise(Vector((q.x * 11, q.y * 11, k)))
        out = mix("#7d5c93", "#b497bd", max(0, min(1, (far - .35) / .6 + .35 * (dry - .5)))) if face else mix("#513566", "#8b68a0", max(0, min(1, (far - .5) / .6 + .4 * (dry - .5))))
        out = mix(out, "#b99a76", max(0, min(1, (far - .90) / .16)) * .55)                 # brown along its edge
        if face:
            spread = math.atan2(y, x)
            reach = .52 + .10 * math.cos(spread * 11)
            out = mix(out, "#33203f", max(0, min(1, (reach - far) / .10)) * .92)
            out = mix(out, "#dfb548", max(0, min(1, ((.27 if k == 4 else .19) - far) / .05)))
        return out
    leaf(flower, petal, 14, 13, "petal_", "petal_", .0026, size=(.3, .3), colour=shade_, under="#a489ab", soft=180)
flower.ball(.017, (0, -.004, .036), "petal_", (1, 1.1, .5), 10, colour="#8f9a4c")
flower.tube(through([(0, -.02, .004), (.02, -.28, .006), (-.03, -.52, .008), (.02, -.78, .006)], steps=6)[0], [.012] * 18 + [.010], "petal_", 6, _smooth=True, colour="#76825a")
for t, s in ((-.36, 1), (-.58, -1)):
    def blade(u, v, t=t, s=s):
        k = math.sin(v * math.pi / 2)
        w = .105 * (.10 + .90 * math.sin(math.pi * min(1, k * 1.0) ** .80)) * (1 + .07 * math.sin(v * 34) * (0 < v < 1)) if v < 1 else 0
        d = Vector((s * .86, .51, 0))
        side = Vector((-d.y, d.x, 0))
        return Vector((0, t, 0)) + d * (.235 * k) + side * ((u - .5) * w) + Vector((0, 0, .008 + .010 * math.sin(v * 4) * (1 - .5 * v) + .010 * (2 * u - 1) ** 2 * v))
    vein = lambda q, t=t, s=s: mix("#a9ad78", "#75834f", max(0, min(1, abs((q - Vector((0, t, 0))).dot(Vector((-.51, s * .86, 0)))) / .012)))
    leaf(flower, blade, 6, 12, "petal_", "petal_", .0026, size=(.2, .2), colour=vein, under="#8c9468", soft=180)
for y, a in ((-.455, -9), (-.705, 11)):                                       # with a strip of gummed paper across the stalk
    leaf(flower, lambda u, v: ((.5 - u) * .19, (v - .5) * .048, .0050 + .0165 * math.exp(-(((u - .5) * .19 + .004) / .024) ** 4)), 14, 1, "paper", "paper", .0026, size=(.2, .05), colour="#efe4c6", m=place((0, y, 0), (0, 0, a)))

# A key, on a paper clip that has been bent into a hook. It is the key to this.
KM = M(RIGHT, .86, 1.80, .040)
pegs = r.part("paper_clip_hook", tuple(KM.translation), euler(KM), smooth_angle=60)
pegs.tube(through([(-.055, .20, .0), (-.055, .02, 0), (0, -.045, 0), (.055, .02, 0), (.055, .24, 0), (0, .30, .002), (-.03, .24, .012), (-.02, .05, .03), (0, -.08, .08), (0, -.10, .13), (0, -.05, .155)], steps=5)[0], .015, "wire", 7, _smooth=True, ends="round")
tack(pegs, Matrix.Translation((0, .19, .008)), .05, deep=.05)
key = r.part("key", tuple(KM @ Vector((0, -.085, .118))), euler(KM), turned=True, loose=True, smooth_angle=45, swing=dict(sounds=["metal_1", "metal_2", "tink_2"], volume=.35, limit=26, stiffness=22, damping=1.1, push=40, radius=.28, at_local=[0, -.35, 0]))
cord(key, [(math.sin(a) * .030, -.052 + math.cos(a) * .060, 0) for a in (math.tau * i / 14 for i in range(15))], .009, "#c46a52")
key.lathe([(.075, -.012), (.105, -.012), (.112, 0), (.105, .012), (.075, .012), (.068, 0), (.075, -.012)], (0, -.185, 0), "brass", 24, (90, 0, 0), caps=False)
key.lathe([(0, -.010), (.026, -.008), (.034, .012), (.024, .026), (.021, .05), (.021, .34), (.026, .35), (.018, .365), (0, .366)], (0, -.285, 0), "brass", 14, (180, 0, 0), caps=False)
key.plate([(.012, 0), (.115, 0), (.115, .045), (.080, .045), (.080, .070), (.115, .070), (.115, .115), (.012, .115)], .024, (0, -.625, -.012), "brass", bevel=.003)

# -- small things that go with whoever picks them up -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
plane = r.part("paper_plane", (-1.62, PH + .068, 1.12), (0, 150, 0), loose=True, smooth_angle=20, grab=dict(name="Paper plane", mass=.05, home_after=90, lands="paper"), touch=dict(sounds=["page_0"], volume=.2))
wing = [(0, 0, .22), (.13, .030, -.17), (.020, .006, -.17), (0, -.065, -.17)]
for s in (-1, 1):
    A1, B1, C1, D1 = [Vector((s * x, y, z)) for x, y, z in wing]
    E1 = Vector((0, -.05, .10))
    for tri, up_ in (((A1, B1, C1), Vector((0, 1, 0))), ((A1, C1, D1), Vector((s, 0, 0)))):
        n_ = (tri[1] - tri[0]).cross(tri[2] - tri[0]).normalized()
        n_ = n_ if n_.dot(up_) > 0 else -n_
        pts = [*tri, *(q - n_ * .004 for q in tri)]
        plane.mesh(pts, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "airmail" if up_.y else "paper", colour=lambda q, s=s, up_=up_: mix("#ffffff" if up_.y else "#efe8d8", "#8f8878", .8 * math.exp(-abs(q.x) / .012)))
    # The corner that was turned in first shows on top of the wing, as another thickness with the plain side out.
    turned = [A1.lerp(C1, .10), A1.lerp(B1, .82).lerp(A1.lerp(C1, .82), .42), A1.lerp(C1, .82)]
    n_ = (turned[1] - turned[0]).cross(turned[2] - turned[0]).normalized()
    n_ = n_ if n_.y > 0 else -n_
    plane.mesh([*(q + n_ * .0034 for q in turned), *(q - n_ * .002 for q in turned)], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "paper", colour="#f6f0e2")
loose_clip = r.part("paper_clip", tuple(T(-.06, .345, .011)), (0, 82, 0), loose=True, grab=dict(name="Paper clip", mass=.1, home_after=90, lands="metal"), touch=dict(sounds=["tink_1"], volume=.2))
clip(loose_clip, place((0, 0, 0), (90, 0, 0)), .40, .10, .009, "steel", fine=True)
pin_ = r.part("drawing_pin", tuple(T(.525, .035, .030)), (0, 0, 0), loose=True, smooth_angle=45, grab=dict(name="Drawing pin", mass=.15, tags_out=["Weapon", "Damage", "DamageSharp", "Projectile"], tip=[0, .10, 0], radius=.04, home_after=90, lands="metal"))
def handled(q):
    """New brass, and where thumbs have been it is not: a ring of brown down in the hollow, bright along the lip."""
    far = math.hypot(q.x, q.z)
    k = .10 + .35 * noise.noise(q * 26) + (.60 * math.exp(-((far - .030) / .022) ** 2) if q.y > -.020 and far < .088 else 0) - .4 * (far > .090)
    return mix("#fff2dc", "#7d5830", max(0, min(1, k)))
# A cap of brass, pressed, its edge rolled over; and a pin of steel, let through the middle and hammered flat.
pin_.lathe([(0, -.028), (.026, -.0274), (.052, -.0250), (.076, -.0186), (.0915, -.0090), (.0978, .0000), (.0978, .0040), (.0948, .0058), (.0915, .0044), (.0900, .0006), (.078, -.0070), (.056, -.0142), (.030, -.0180), (.0215, -.0184)], (0, 0, 0), "brass", 44, caps=False, colour=handled)
pin_.lathe([(.0215, -.0190), (.0212, -.0140), (.0190, -.0112), (.0130, -.0100), (.0112, -.0070), (.0104, 0), (.0100, .066), (.0082, .084), (.0050, .101), (.0016, .1105), (0, .112)], (0, 0, 0), "steel", 16, caps=False, colour=lambda q: mix("#ffffff", "#8a8784", max(0, min(1, (-.004 - q.y) / .008))))
note = r.part("rolled_letter", (-1.30, LAND + .072, 4.20), (0, 62, 0), loose=True, smooth_angle=60, grab=dict(name="Letter", mass=.08, home_after=90, lands="paper"), touch=dict(sounds=["page_0"], volume=.2))
# One sheet, three times round and a bit. It has slid along itself a little, so the inside of it stands out at one end, and its last edge lifts.
turns, each_ = 3.25, 18
wound = []
for i in range(round(turns * each_) + 1):
    a = math.tau * i / each_
    t = i / (turns * each_)
    q = .0205 + .0053 * a / math.tau + .0010 * math.sin(a * 2 + 1) + .0075 * max(0, (t - .93) / .07) ** 1.6
    slip = .017 * max(0, 1 - t) ** 1.3 + .0020 * math.sin(a * .7)
    wound.append((Vector((math.cos(a), math.sin(a), 0)), q, slip))
thin_ = .0024
paper_pts, paper_faces = [], []
for d, q, slip in wound:
    for k, z in ((0, -.210 + slip), (thin_, -.210 + slip), (thin_, .210 + slip), (0, .210 + slip)):
        paper_pts.append(d * (q - k) + Vector((0, 0, z)))
for i in range(len(wound) - 1):
    a, b = 4 * i, 4 * i + 4
    paper_faces += [(a + k, b + k, b + (k + 1) % 4, a + (k + 1) % 4) for k in range(4)]
paper_faces += [(0, 1, 2, 3), tuple(4 * (len(wound) - 1) + k for k in (3, 2, 1, 0))]
note.mesh(paper_pts, paper_faces, "paper", colour=lambda q: mix("#f3ead4", "#b99f78", max(0, min(1, (.034 - math.hypot(q.x, q.y)) / .016 + 1.2 * max(0, (abs(q.z) - .200) / .022) - .25 + .8 * noise.noise(q * 25)))), soft_to=60)
for k in range(2):                                                             # tied, with what was round a cake
    cord(note, [(math.cos(a) * .0415, math.sin(a) * .0415, .0076 * (k - .5) + .0030 * math.sin(a + k)) for a in (math.tau * i / 18 for i in range(19))], .0044, "#b8463a", "thread_", seg=5, eased=False)
bow(note, frame(Vector((0, 0, 1)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, .0395, 0))), .38, .0105, "#b8463a", 5)
bead_ = r.part("button", (-.60, PH + .012, 1.20), (0, 20, 0), loose=True, smooth_angle=45, grab=dict(name="Button", mass=.15, home_after=90, lands="wood"), touch=dict(sounds=["tink_2", "click"], volume=.25))
sewn_on(bead_, (0, 0, 0), 1, ("#7d90a0", "#64798c", "#c3ced4"))

# -- arriving, air and sound -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
f.home_mat(r, (1.34, .001, .98), -24, "velvet_blue", "brass_dull")
r.spawn((1.34, .03, .98), -24)
q = M(RIGHT, .34, 1.20, .055)
r.spot("lock", tuple(q.translation), euler(q))
r.spot("sound", tuple(D(3.6, 2.4, -.8)), name="the hall", clip="loop_hall", volume=.16, reach=11, near=1.2, pitch=1)
r.spot("sound", (LX, 3.4, LZ), name="the box", clip="loop_draught", volume=.04, reach=12, near=4, pitch=.7)
r.spot("bits", (0, 2.4, 2.4), name="dust", of="motes", size=[3.4, 3.4, 4.2], rate=5)
r.spot("bunny", (-.30, .02, 2.62), (0, 160, 0))
r.spot("probe", (.1, 1.9, 1.9), size=[4.3, 6.2, 5.4], centre=[-.1, 1.0, .5], resolution=256)
r.air(ambient="#625f58", bounds=((0, 2.85, 2.35), (4.1, 5.9, 5.0)))
r.save()
