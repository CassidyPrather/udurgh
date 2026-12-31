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
from kit import DOOR_WIDTH, Room, mix, place, rgb, rotation, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from shell import along, shell

r = Room("CatTower", seed=1804, finest=.02, tidy=True)
rng = r.random
K = 4.5
cm = K / 100                        # a centimetre of the house
V = Vector
sin, cos, tau = math.sin, math.cos, math.tau

# -- what it is made of ---------------------------------------------------------------------------------
r.mat("fans", tex="fans", tile=2.7, gloss=.12, relief=False)
r.mat("trim_cream", "#f4eddb", tex="gloss", tile=2.6, gloss=.55, relief=.5)
r.mat("door_cream", "#eee6d1", tex="gloss", tile=2.2, gloss=.55, relief=.6)
r.mat("plank", "#ffffff", tex="plank", tile=3.3, gloss=.42, relief=.45)
r.mat("pile", (1.10, 1.10, 1.10), tex="plush", tile=1.15, gloss=.03, wrap=.8, relief=.8)
r.mat("wool_rug", "#ffffff", tex="kilim", tile=.72, gloss=.03, wrap=.4, relief=.9)
r.mat("sisal", "#dcb87c", tex="sisal", tile=.60, gloss=.10, wrap=.2, relief=1)
r.mat("rope", "#dcb87c", tex="ply", tile=.11, gloss=.08, wrap=.3, relief=1)
r.mat("fibre", "#e6c78d", gloss=.1, wrap=.8, twosided=True)
r.mat("thread", "#ffffff", gloss=.06, wrap=.8, twosided=True)
r.mat("fleece", (1.08, 1.08, 1.08), tex="plush", tile=.70, gloss=.02, wrap=.9, relief=.4)
r.mat("backing", "#ffffff", tex="tweed", tile=.42, gloss=.04, wrap=.3, relief=1)
r.mat("kraft", "#cda06d", tex="kraft", tile=1.5, gloss=.14, relief=.35)
r.mat("flutes", "#d3a878", tex="flutes", tile=.034, gloss=.08, relief=False)
r.mat("sofa_cloth", (.40, .128, .062), tex="tweed", tile=.60, gloss=.08, wrap=.6, relief=.9)
r.mat("woven", "#ffffff", tex="tweed", tile=.46, gloss=.06, wrap=.6, relief=.9)
r.mat("knit", "#ffffff", tex="knit", tile=.34, gloss=.04, wrap=.8, relief=.9)
r.mat("page_edge", "#ffffff", tex="pages", tile=.5, gloss=.08, relief=False)
r.mat("buckram", (2.4, 2.4, 2.4), tex="cloth", tile=.7, gloss=.25, relief=.6)  # The cloth is a mid grey, and the books have colours of their own.
r.mat("china", "#ffffff", gloss=.82)
r.mat("terracotta", "#c07650", tex="plaster", tile=.9, gloss=.12, relief=.6)
r.mat("felt", "#ffffff", tex="pile", tile=.16, gloss=.02, wrap=.8, relief=.5)
r.mat("tuft", "#ffffff", gloss=.04, wrap=.9, twosided=True)
r.mat("yarn", "#ffffff", tex="ply", tile=.10, gloss=.05, wrap=.8, relief=.9)
r.mat("drape", "#4b8592", tex="cloth", tile=1.3, gloss=.1, wrap=.6, relief=.9, twosided=True)
r.mat("blind", "#eadfc6", tex="cloth", tile=1.6, gloss=.08, wrap=.8, relief=.5)
r.mat("blind_lit", "#eadfc6", tex="cloth", tile=1.6, gloss=.08, wrap=.8, relief=.5, glow="#e8d3a8", power=.30)
r.mat("feathers", "#ffffff", gloss=.25, wrap=.8, twosided=True)
r.mat("leafy", "#ffffff", gloss=.3, wrap=.8, twosided=True)
r.mat("clay_print", "#ffffff", gloss=.2)
r.mat("tile_gap", "#15120f", gloss=.05)
r.mat("wall_art", tex="wall_art_x", gloss=.35, relief=False)
r.mat("biscuit", (1.75, 1.7, 1.6), tex="sand", tile=.16, gloss=.15, wrap=.3, relief=.8)
r.mat("plastic", "#ffffff", gloss=.72)
r.mat("ember", "#2a1a14", glow="#ff5a1c", power=1.6)
r.mat("laser", "#ff2a2a", glow="#ff2418", power=2.4)
r.mat("night_shade", "#fff0d6", glow="#ffc987", power=.85)
r.mat("pane", shader="Glass", colour="#d9e8ea", alpha=.07, gloss=.95)
r.mat("tumbler", shader="Glass", colour="#a3c6cc", alpha=.30, gloss=.96)     # Darker than glass is: it stands on a white sill, against the light.
r.mat("still_water", shader="Glass", colour="#7fb2be", alpha=.44, gloss=.9)
r.mat("ice", "#d9edf4", gloss=.86, wrap=.5)
r.mat("ash", "#5b5650", tex="sand", tile=.5, gloss=.03, relief=.9)
r.mat("char", "#1b1715", gloss=.12)
r.mat("shaft", shader="Beam", props={"_Color": "#ffac62*0.10", "_Length": 9.5})
# The sun has just got down to the roofs across the road. Where it is, the room is told: see sun_way().
r.mat("sky_evening", shader="Sky", props={"_Top": "#34427e*0.80", "_Middle": "#b9759a*0.95", "_Low": "#ffa25c*1.15", "_Curve": 1.25, "_BakeBoost": 1.5,
                                          "_Stars": "#fff2dd*0.5", "_StarSize": 90, "_Clouds": "#ff9a7a*0.85@0.45", "_CloudScale": 1.5, "_CloudSpeed": .006})

CREAM, TEAL, OCHRE, BRICK, NAVY = "#eadfc8", "#33616a", "#c4943f", "#a8583a", "#1f3f5c"
DEEP_TEAL = "#427a80"                 # the tower's own: long pile swallows half of the light that falls on it
WADDING, HESSIAN = "#f3ead6", "#c9ab7e"
mess = random.Random(2809)            # for wear and tear, so that it moves nothing else when there is more of it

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


def rounded(pts, rad, n=4):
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


def slab(p, pts, top, thick, mat, rad=.17, bulge=.014, soft=.05, colour=None, lumps=.006, under=None, middle=(.16, .45, .8)):
    """A board with carpet pulled round it and stapled underneath: no hard edge anywhere. pts go round anticlockwise as
    (x, z); top is the height of the top of it. under: a list, for one whose underside shows: the board is bare there, and the
    list gets where the staples are, and which way each lies."""
    line = rounded(pts, rad)
    ring = lambda inset, y: [(q.x + d.x * (rad - inset), y + lumps * noise.noise(V((q.x + d.x, y, q.y + d.y)) * 5), q.y + d.y * (rad - inset)) for q, d in line]
    t, mid = top - thick, sum((V(q) for q in pts), V((0, 0))) / len(pts)

    def inner(k):
        """Rings on the way to the middle, where it has been sat on."""
        return [(x + (mid.x - x) * k, y - .007 * sin(math.pi * k) + lumps * noise.noise(V((x * (1 - k), k * 3, z * (1 - k))) * 3), z + (mid.y - z) * k) for x, y, z in ring(soft, top)]
    base = rgb(colour or "#ffffff")

    def stroked(co):
        """Pile is dark where it leans away and light where it leans towards you, and grey where feet go."""
        k = 1 + .20 * noise.noise(V((co.x * 1.3, co.y * 2, co.z * 1.3 + 7))) + .10 * noise.noise(V((co.x * 3.7, 3, co.z * 3.7)))
        if co.y < top - thick * .6:
            k *= .86
        return tuple(c * k for c in base)
    fold = min(.16, rad - .008)
    low = [ring(fold, t + .016), ring(fold - .02, t - .003), ring(min(.085, fold - .045), t - .004)] if under is not None else [ring(.085, t)]
    p.loft([*low, *([ring(.02, t + .008)] if under is None else []), ring(-bulge * .6, t + .035), ring(-bulge, t + thick * .5), ring(-bulge * .4, top - soft * .7), ring(soft * .35, top - soft * .14), ring(soft, top), *(inner(k) for k in middle)], mat, colour=stroked)
    if under is None:
        return
    p.mesh([(x, t + .009, z) for x, _, z in ring(fold - .022, 0)], [tuple(range(len(line)))], "plank", closed=False, colour="#d2ae7e")
    edge_ = [V(q) for q in ring(fold * .62, t - .006)]
    run = 0
    for a, b in zip(edge_, edge_[1:] + edge_[:1]):
        far = (b - a).length
        while run < far:
            under.append((a.lerp(b, run / far), (b - a).normalized()))
            run += mess.uniform(.16, .26)
        run -= far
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


def nap(p, spots, mat, colour=None, both=True):
    """The ends of a pile, along the edges of what it covers: spots are (root, way, length, width, which way the thing faces).
    They take the light as the thing itself does, whichever side they are seen from. both: they have a back as well."""
    b, facing = bmesh.new(), {}
    for root, way, long, wide, out in spots:
        way, out = V(way).normalized(), V(out).normalized()
        side = way.cross(out)
        side = (side if side.length > .15 else way.orthogonal()).normalized() * wide / 2
        for s in (1, -1) if both else (1,):
            q = [b.verts.new(c) for c in (V(root) - side * s, V(root) + side * s, V(root) + way * long)]
            for v in q:
                facing[tuple(v.co)] = out
            b.faces.new(q)
    p._take(b, mat, Matrix(), colour=colour, normal=lambda co: facing[tuple(co)])


def wisps(p, threads, mat="thread", n=3, fine=.55, lie=1.0):
    """Threads that have come out, each a ribbon that curls: (root, way, length, width, how far it curls in radians, which way
    is out, colour). fine: how much thinner the end of one is. lie: less, and they curl along what they are on, not off it."""
    pts, faces, tint = [], [], {}
    for root, way, long, wide, curl, out, c in threads:
        q, d, out = V(root), V(way).normalized(), V(out).normalized()
        axis = (out * mess.uniform(-1, 1) + d.cross(out) * mess.uniform(-1, 1) * lie + V([mess.uniform(-.4, .4) * lie for _ in range(3)])).normalized()
        k = len(pts)
        for i in range(n + 1):
            side = d.cross(out)
            side = (side if side.length > .15 else d.orthogonal()).normalized() * wide / 2 * (1 - fine * (i / n) ** 3)
            pts += [q - side, q + side]
            q = q + d * long / n
            d = (Matrix.Rotation(curl / n * mess.uniform(.5, 1.5), 3, axis) @ d).normalized()
            if i:
                g = k + 2 * i
                faces.append((g - 2, g - 1, g + 1, g))
        for a in pts[k:]:
            tint[tuple(round(v, 4) for v in a)] = rgb(c)
    if pts:
        p.mesh(pts, faces, mat, closed=False, _round=True, colour=lambda co: tint.get(tuple(round(v, 4) for v in co), rgb(threads[0][-1])))


def moult(p, at, out, wide, n=11, colours=("#ddd0ba", "#cfae84", "#c2bab0")):
    """Where a cat has been: a little of it."""
    at, out = V(at), V(out).normalized()
    a = out.orthogonal().normalized()
    b, turn, c, some = out.cross(a), mess.uniform(0, tau), mess.choice(colours), []
    for i in range(n):
        t = turn + mess.gauss(0, .22)
        way, across = a * cos(t) + b * sin(t), a * -sin(turn) + b * cos(turn)
        root = at + across * wide * .5 * ((i + .5) / n - .5 + mess.gauss(0, .06)) + out * mess.uniform(.004, .010) - way * wide * mess.uniform(.3, .7)
        some.append((root, way + out * mess.uniform(.0, .07), wide * mess.uniform(.7, 1.3), mess.uniform(.0024, .0036), 1.5 + mess.gauss(0, .6), out, mix(c, "#8d8070", mess.uniform(0, .35))))
    wisps(p, some, n=4, fine=.8, lie=.12)


def bald(p, lie, wide, tall, seed, colour, edge, mat="backing", rows=15, across=10):
    """A place worn through. lie(x, y) is a point of it on the thing, a hair above, and which way is out there. Its outline comes
    back, for what hangs over it."""
    own = random.Random(seed)
    turn = [own.uniform(0, 9) for _ in range(3)]
    sides_ = []
    for j in range(rows + 1):
        y = -1 + 2 * j / rows
        full = max(.05, 1 - abs(y) ** 2.6) ** .5
        sides_.append((y * tall / 2, *(s * wide / 2 * full * (1 + .20 * sin(y * 4 + turn[k]) + own.uniform(-.17, .17)) for k, s in ((0, -1), (1, 1)))))
    pts, shades = [], {}
    for j, (y, a, b) in enumerate(sides_):
        for i in range(across + 1):
            q = lie(a + (b - a) * i / across, y)[0]
            pts.append(q)
            near_ = min(i, across - i, j * .8, (rows - j) * .8)
            shades[tuple(round(v, 4) for v in q)] = rgb(edge) if near_ < .5 else mix(colour, edge, .35) if near_ < 1.5 else rgb(colour)
    n = across + 1
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(rows) for i in range(across)]
    mid = (rows // 2) * n + across // 2
    if (pts[mid + 1] - pts[mid]).cross(pts[mid + n] - pts[mid]).dot(lie(0, 0)[1]) < 0:
        faces = [f[::-1] for f in faces]
    p.mesh(pts, faces, mat, closed=False, _round=True, colour=lambda co: shades.get(tuple(round(v, 4) for v in co), rgb(colour)))
    return [(b, y) for y, a, b in sides_] + [(a, y) for y, a, b in sides_[::-1]]


def ball_of_hair(p, at, rad, colour, n=1150, mat="tuft"):
    """A pompom: wool cut short, all of it pointing outwards. A dark heart with lumps in it, and strands that stand out of
    that in tufts, pale at the ends, close enough together that the heart is only seen between them."""
    own, at = random.Random(n), V(at)
    pale, dark, turn = mix(colour, "#fff4dc", .30), mix(colour, "#1a120c", .30), own.uniform(0, 9)
    lump = lambda d: rad * (.915 + .045 * noise.noise(d * 3.1 + V((turn, 0, 0))) + .030 * noise.noise(d * 8 + V((0, turn, 0))))
    seg = 24 if rad > .1 else 14
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg // 2, radius=1)
    for v in b.verts:
        v.co = at + v.co.normalized() * lump(v.co.normalized())
    p._take(b, mat, Matrix(), colour=mix(dark, colour, .30), soft_to=180)
    b, tone = bmesh.new(), {}
    key = lambda co: tuple(round(c, 4) for c in co)
    wide = rad * 1.25 / math.sqrt(n)
    for i in range(n):
        y = 1 - 2 * (i + .5) / n
        q = math.sqrt(1 - y * y)
        d = (V((q * cos(i * 2.39996), y, q * sin(i * 2.39996))) + V([own.gauss(0, .8 / math.sqrt(n)) for _ in range(3)])).normalized()
        tuft = V([noise.noise(d * 5 + V((k * 7 + turn, 0, k))) for k in range(3)]) * .30
        way = (d + tuft + V([own.gauss(0, .07) for _ in range(3)])).normalized()
        a = d.orthogonal().normalized()
        c, spin = d.cross(a), own.uniform(0, tau)
        foot = at + d * (lump(d) - rad * .02)
        ends = [foot + (a * cos(spin + tau * k / 3) + c * sin(spin + tau * k / 3)) * wide for k in range(3)]
        tip = foot + way * (rad * own.uniform(.97, 1.04) - (foot - at).length)
        ring = [b.verts.new(e) for e in ends]
        top = b.verts.new(tip)
        shade = own.random()
        tone[key(tip)] = mix(pale, colour, shade)
        for k in range(3):
            tone[key(ends[k])] = mix(colour, dark, .25 + .6 * shade)
            b.faces.new((ring[k], ring[(k + 1) % 3], top))
    p._take(b, mat, Matrix(), colour=lambda co: tone.get(key(co), dark), soft_to=180, normal=lambda co: (co - at).normalized())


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
        pinch = 1 - .095 * (1 - abs(a * b)) * max(abs(a), abs(b)) ** 2 - .030 * abs(a * b) ** 7
        return a * wide / 2 * pinch, tall / 2 + b * tall / 2 * pinch
    line = [math.copysign(1 - (1 - abs(s)) ** 1.5, s) for s in (2 * i / n - 1 for i in range(n + 1))]
    for s in (1, -1):
        def at(u, v):
            a, b = line[round(u * n)] * s, line[round(v * n)]
            x, y = edge(a, b)
            full = max(0, (1 - abs(a) ** 2.6) * (1 - abs(b) ** 2.6)) ** .62 * (1.08 - .16 * b)      # What is in it has gone down.
            pucker = .045 * fat * sin(9 * math.atan2(b, a) + turn[0]) * max(abs(a), abs(b)) ** 2 * full
            return m @ V((x, y, s * (fat / 2 * full * (1 - .12 * cos(a * 2 + turn[1])) + pucker)))
        p.sheet(lambda u, v: at(1 - u, v), n, n, mat, colour=colour)
    seam = [edge(line[i], -1) for i in range(n)] + [edge(1, line[i]) for i in range(n)] + [edge(-line[i], 1) for i in range(n)] + [edge(-1, -line[i]) for i in range(n)]
    p.tube([m @ V((x, y, 0)) for x, y in [*seam, seam[0]]], .020, mat, 6, colour=mix(colour, "#ffffff", .18), _smooth=True)


def dust(p, at, rad, seed):
    """A dust bunny: hair and lint that went round and round together under something until they were one."""
    own = random.Random(seed)
    grey = mix("#8b857c", "#a59a8c", own.random())
    lumps = []
    for k in range(3):
        a, s = tau * k / 3 + own.uniform(0, 1), rad * own.uniform(.40, .58)
        lumps.append((V((at[0] + cos(a) * rad * .42, at[1] + s * .72, at[2] + sin(a) * rad * .36)), s))
        p.ball(s * .78, lumps[-1][0], "fleece", (1.1, .82, 1.05), 10, rough=.55, colour=mix(grey, "#6b665f", .15), soft_to=120)
    hairs, short = [], []
    for k in range(int(640 * rad)):
        c, s = lumps[k % 3]
        d = V((own.gauss(0, 1), own.gauss(.35, .8), own.gauss(0, 1))).normalized()
        q = c + V((d.x * 1.08, d.y * .80, d.z * 1.03)) * s * .78
        tint = mix(grey, own.choice(("#c9beb0", "#77716a", "#b5a68e")), own.uniform(0, .6))
        if k % 8:                           # most of it is short, and stands up like down
            short.append((q, d + V((own.uniform(-.9, .9), own.uniform(-.6, .9), own.uniform(-.9, .9))), s * own.uniform(.25, .60), .014, d))
        elif q.y > at[1] + .015:            # and some of it goes right round
            way = d.cross(V((own.uniform(-1, 1), own.uniform(-1, 1), own.uniform(-1, 1)))).normalized() + d * own.uniform(.05, .4)
            hairs.append((q + d * s * .06, way, s * own.uniform(.8, 1.7), own.uniform(.0045, .0075), own.uniform(1.2, 2.6) * own.choice((-1, 1)), d, tint))
    nap(p, short, "tuft", mix(grey, "#cdc3b5", .25))
    wisps(p, hairs, "tuft")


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


def toned(p, pts, faces, mat, tones, soft=70, up=None, **kw):
    """Points with a colour each, and the faces between them. Which side is out it finds by itself, unless it is open: then
    up says so."""
    b = bmesh.new()
    vs = [b.verts.new(q) for q in pts]
    for g in faces:
        b.faces.new([vs[i] for i in g])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if up and sum((g.normal * g.calc_area() for g in b.faces), V((0, 0, 0))).dot(V(up)) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    look = {tuple(v.co): c for v, c in zip(vs, tones)}
    p._take(b, mat, Matrix(), colour=lambda co: look[tuple(co)], soft_to=soft, **kw)


def hoops(rows, n, ends=(True, True), closed=False):
    """The faces between rows of n points that lie one after another. ends: a point for the first and the last to close on
    comes after all of them. closed: the last row goes on into the first."""
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) % rows * n + (i + 1) % n, (k + 1) % rows * n + i) for k in range(rows if closed else rows - 1) for i in range(n)]
    if not closed:
        for on, row, tip in ((ends[0], 0, rows * n), (ends[1], rows - 1, rows * n + ends[0])):
            f += [(row * n + i, row * n + (i + 1) % n, tip) for i in range(n)] if on else []
    return f


def strap(p, line, size, side, mat, n=10, groove=0, **kw):
    """A flat bar along a line that stays in one upright plane; side is across that. size(t): half its width and half its
    thickness there. groove: how deep a thumb went along the back of it."""
    side, rings = V(side).normalized(), []
    for i, c in enumerate(line):
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        up = d.cross(side)
        w, h = size(i / (len(line) - 1))
        ring = []
        for t in (tau * k / n for k in range(n)):
            a, b = math.copysign(abs(cos(t)) ** .8, cos(t)), math.copysign(abs(sin(t)) ** .8, sin(t))
            ring.append(c + side * a * w + up * b * (h - groove * (1 - a * a)))
        rings.append(ring)
    shut(p, rings, mat, **kw)


def shut(p, rings, mat, **kw):
    """A skin that is closed at both ends, so that nobody has to draw its inside."""
    b = bmesh.new()
    rows = [[b.verts.new(q) for q in ring] for ring in rings]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(len(lo)):
            b.faces.new([lo[i], hi[i], hi[(i + 1) % len(lo)], lo[(i + 1) % len(lo)]])
    b.faces.new(rows[0]), b.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    kw.setdefault("soft_to", 60)
    p._take(b, mat, Matrix(), **kw)


def puffed(co, w, h, seed=0):
    """How far plush stands off a board that is w by h, there: it is stapled round the edge, and only there."""
    near = max(0, min(co[0], w - co[0], co[1], h - co[1]))
    return .020 * min(1, near / .16) ** .5 + .007 * noise.noise(V((co[0] * 1.6 + seed, co[1] * 1.6, seed))) * min(1, near / .3)


def stroked(colour, seed=0, low=.22):
    """The nap of a wall of carpet: paler where it has been rubbed the wrong way, darker towards the floor."""
    base = rgb(colour)

    def at(co):
        k = 1 + .26 * noise.noise(V((co.x * 1.1 + seed, co.y * .8, co.z * 1.1))) + .12 * noise.noise(V((co.x * 3.1, co.y * 2.2, co.z * 3.1 + seed)))
        return tuple(c * k * (1 - low * math.exp(-max(0, co.y) / .35)) for c in base)
    return at


def panel(p, w, h, mat, colour, seed):
    """A board covered in plush, from its lower left corner, facing -z."""
    line = lambda n: [0, .035, .11] + [.11 + .78 * i / n for i in range(1, n)] + [.89, .965, 1]
    a, b = line(6), line(6)
    at = lambda u, v: (a[round(u * (len(a) - 1))] * w, b[round(v * (len(b) - 1))] * h)
    p.sheet(lambda u, v: (*at(u, v), -puffed(at(u, v), w, h, seed)), len(a) - 1, len(b) - 1, mat, colour=stroked(colour, seed))


def holed(p, w, h, at, rad, thick, out, inside, n=40, colour=None, colour2=None, seed=1):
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
    steps = (0, .10, .28, .52, .78, 1)
    pts = [(x, y, -puffed((x, y), w, h, seed)) for k in steps for x, y in ((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for a, b in zip(edge, hole))]
    p.mesh(pts, [(i + j * m, i + j * m + m, (i + 1) % m + j * m + m, (i + 1) % m + j * m) for j in range(len(steps) - 1) for i in range(m)], out, closed=False, _round=True, colour=stroked(colour, seed))
    pts = [(x, y, thick) for x, y in edge + hole]
    p.mesh(pts, [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)], inside, closed=False, colour=colour2)
    pts = [(x, y, z) for z in (-.02, thick) for x, y in hole]
    p.mesh(pts, [(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)], inside, closed=False, colour=colour2)


def sun_way():
    """Which way the sunlight goes: in at the window from the end of the side street, where the church is, and low."""
    a = wm.to_3x3() @ V((WIDE / 2 + 4.9, 0, 40)).normalized()
    e = math.radians(13)
    return V((a.x * cos(e), -sin(e), a.z * cos(e)))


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
nailed = []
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
            nailed += [fm @ V((a, 0, b)) for b in (z + .07, z1 - .07) for a in (x + .085, x + BOARD - .085)]
        z = z1
    x += BOARD
fl.prism([(a * 1.03, b * 1.02 - .1) for a, b in P], .06, (0, -.162, 0), "tile_gap")
r.collider((15, .4, 14.6), (.6, -.2, 6.95))
r.doorframe("walnut", "brass")

# Skirting, up to the belt, and a rail to hang pictures from. Then the moulding at the top.
DL, DR, DT = -2.10, 1.90, 8.72        # the great door: its edges and its top
trim = r.part("trim", lm=.6)
SKIRT = [(-.02, -.02), (.085, -.02), (.085, .055), (.085, .19), (.085, .47), (.066, .485), (.066, .505), (.080, .525), (.074, .565), (.040, .620), (.026, .660), (-.02, .660)]
ring_ = [(DR + .385, 0), P[3], P[4], P[5], P[6], P[0], (DL - .385, 0)]
def grubby(co):
    """What a mop leaves along the bottom of a skirting board, and what settles in its groove."""
    return "#c4b498" if co.y < .02 else "#ddd0b8" if co.y < .10 else "#e6dcc6" if .49 < co.y < .53 else "#ffffff"


trim.sweep(SKIRT, [(a, 0, b) for a, b in ring_], "trim_cream", colour=grubby)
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
gd = r.part("great_door", lm=.7, touch=dict(sounds=["wood_0", "wood_1"], volume=.45, size=[4.83, 3, .41], at_local=[-.10, 1.5, .20]))
face = .02                          # where the wall is; the panels lie there, and the bolt needs them to
arch = [(-.02, 0), (.42, 0), (.42, .075), (.39, .115), (.345, .115), (.315, .085), (.13, .070), (.10, .095), (.055, .095), (.03, .06), (-.02, .05)]
gd.sweep([(a - .02, b) for a, b in arch], [(DR, -.02, face - .005), (DR, DT, face - .005), (DL, DT, face - .005), (DL, -.02, face - .005)], "trim_cream", up=(0, 0, 1))


def bar(x0, x1, y0, y1, deep=.062):
    gd.box((x1 - x0, y1 - y0, deep), ((x0 + x1) / 2, (y0 + y1) / 2, face + deep / 2 - .004), "door_cream", bevel=.012, segments=2, spin_uv=y1 - y0 > x1 - x0)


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
    gd.box((x1 - x0 - .50, y1 - y0 - .50, .034), ((x0 + x1) / 2, (y0 + y1) / 2, face + .012), "door_cream", bevel=.016, spin_uv=1)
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

# Forty years of knocks. Under the cream there is a green that somebody else chose, and under that there is wood.
wear = r.part("paint_wear", lm=0, loose=True)
WOOD, UNDERCOAT = "#b5854f", "#b4bfa6"


def chip(m, wide, tall, seed):
    """Where paint has come off something that faces +z in m."""
    own = random.Random(seed)
    shape = [(cos(tau * i / 11) * wide / 2 * own.uniform(.45, 1.15), sin(tau * i / 11) * tall / 2 * own.uniform(.45, 1.15)) for i in range(11)]
    for k, z, c in ((1, .0035, UNDERCOAT), (.80, .0070, WOOD)):
        into(wear, m, lambda: wear.mesh([(x * k + (1 - k) * wide * .12, y * k + (1 - k) * tall * .1, z) for x, y in shape], [tuple(range(11))], "thread", closed=False, colour=mix(c, "#ffffff", own.uniform(0, .14))))


def clawed(m, tall, seed, gap=.052):
    """Four at once, downwards."""
    own = random.Random(seed)
    for i in range(4):
        x, top_y, long, lean = (i - 1.5) * gap, .05 * (1 - abs(i - 1.5)) + own.uniform(-.03, .03), tall * own.uniform(.7, 1), own.uniform(-.02, .03)
        for w, z, c in ((.017, .0035, UNDERCOAT), (.0085, .0070, WOOD)):
            line = [(x + lean * t + .006 * sin(t * 5 + i), top_y - long * t, w * sin(math.pi * min(1, t * .9 + .06)) ** .5 / 2) for t in (0, .15, .4, .7, 1)]
            pts = [(a - b, y, z) for a, y, b in line] + [(a + b, y, z) for a, y, b in line]
            into(wear, m, lambda: wear.mesh(pts, [(k + 1, k + 6, k + 5, k) for k in range(4)], "thread", closed=False, colour=mix(c, "#ffffff", .10)))


def crack(points, wide=.0075, colour="#4d4438"):
    """A thin dark line that comes and goes."""
    wear.tube(points, [wide / 2 * (.35 + .65 * abs(sin(i * 1.7))) for i in range(len(points))], "thread", 3, colour=colour)


own = random.Random(41)
for i, lo, hi, n in ((RIGHTOF, .45, 4.0, 5), (RIGHT, 5.9, 7.2, 3), (WINDOW, .2, 6.2, 9), (BACK, .3, 8.4, 7), (LEFT, .3, 3.0, 4), (LEFT, 9.8, 12.2, 4), (LEFTOF, .3, 3.3, 5)):
    for k in range(n):
        s = lo + (hi - lo) * (k + own.uniform(.1, .9)) / n
        low = own.random() < .6
        q, yy = on(i, s, own.uniform(.08, .20) if low else own.uniform(.24, .43), .085)
        chip(place(q, (0, yy, own.uniform(-15, 15))), own.uniform(.07, .24), own.uniform(.03, .085), own.random())
    s = lo                                # where the board has shrunk away from the wall
    while s < hi - .5:
        e = min(hi, s + own.uniform(.4, 1.6))
        m = max(3, round((e - s) / .22))
        crack([V(on(i, s + (e - s) * k / m, .6640 + own.uniform(-.0022, .0022), .010)[0]) for k in range(m + 1)])
        s = e + own.uniform(.05, .5)
flat_on = lambda x, y, z: place((x, y, face + z))
for x, y, tall, seed in ((1.28, 2.25, .70, 1), (-1.25, 1.75, .46, 3)):
    clawed(flat_on(x, y, .001), tall, seed)
clawed(flat_on(1.62, 1.75, .058), .55, 4)
for x, y, z, w, t in ((1.52, .62, .058, .16, .07), (1.78, 1.12, .058, .07, .16), (1.05, .93, .054, .13, .05), (1.33, .22, .054, .11, .09), (-1.02, .90, .054, .15, .06), (-1.93, .55, .058, .08, .17), (-1.40, .16, .054, .20, .08), (-1.76, 1.62, .058, .06, .12),
                      (1.44, 3.60, .058, .16, .05), (1.80, 3.98, .058, .06, .13), (.35, 3.58, .054, .10, .05), (1.50, 4.35, .058, .10, .06), (-.72, 4.33, .054, .13, .05), (1.83, 5.05, .058, .06, .10)):
    chip(flat_on(x, y, z), w, t, x * 7 + y)
for x, y0, long in ((-1.555, 4.62, .16), (.115, 4.70, .22), (1.355, 4.61, .12), (-.345, 5.9, .18), (1.36, 6.7, .2)):       # paint that ran, and was let
    wear.tube([(x, y0, face + .050), (x + .003, y0 - long * .6, face + .047), (x, y0 - long, face + .047)], [.004, .006, .011], "thread", 6, ends="round", _smooth=True, colour="#ded5c0")
for x, y, z, w, t in ((.55, .176, DEEP + OUT, .16, .05), (1.9, .176, DEEP + OUT, .10, .04), (3.35, .176, DEEP + OUT, .22, .06), (4.55, .176, DEEP + OUT, .09, .05)):
    chip(wm @ place((x, SILL - .17 + .09, z)), w, t, x)
for k in range(3):
    clawed(wm @ place((2.0 + .62 * k, SILL + .0075 + .001 * k, DEEP + OUT - .10), (-90, 180 + 12 * k - 9, 0)), .30, 11 + k)
# Cut nails, two to the end of every board, and what has settled in between.
tiny = r.part("floor_bits", lm=0, loose=True)
for q in nailed:
    if clipped([(q.x - .02, q.z - .02), (q.x + .02, q.z - .02), (q.x, q.z + .03)]):
        turn = mess.uniform(-.3, .3)
        tiny.mesh([(q.x + a * cos(turn) + b * sin(turn), .0032, q.z - a * sin(turn) + b * cos(turn)) for a, b in ((-.013, -.009), (.012, -.010), (.014, .008), (-.011, .010))], [(3, 2, 1, 0)], "thread", closed=False, colour=mess.choice(("#463527", "#54483c", "#3c2f25")))
for k in range(46):
    s = V((mess.uniform(-4.6, 5.6), .006, mess.uniform(.8, 11.6)))
    s = fm @ V((round(((s.x + 7.4) / BOARD)) * BOARD - 7.4 + mess.uniform(-.012, .012), .006, s.z))
    wisps(tiny, [(s, (mess.uniform(-.25, .25), .02, mess.choice((-1, 1))), mess.uniform(.10, .30), .006, mess.uniform(-1.2, 1.2), (0, 1, 0), mix("#b7aa97", "#8d8377", mess.random()))], n=4)

# A blind, three parts up, with an acorn on its cord. The acorn is what matters.
bl = r.part("blind", loose=True, lm=0)
into(bl, wm, lambda: bl.lathe([(.10, 0), (.125, .01), (.125, WIDE - .33), (.10, WIDE - .32)], (WIDE - .16, HEAD - .20, .34), "blind_lit", 18, (0, 0, 90)))
BH = 1.28
into(bl, wm, lambda: bl.box((WIDE - .36, BH, .016), (WIDE / 2, HEAD - .20 - BH / 2, .462), "blind_lit", (0, 0, .35), bevel=0))
into(bl, wm, lambda: bl.box((WIDE - .34, .12, .045), (WIDE / 2, HEAD - .20 - BH - .02, .462), "trim_cream", (0, 0, .35), bevel=.016))
AC = wm @ V((WIDE / 2, HEAD - .20 - BH - .078, .462))
ac = r.part("acorn", tuple(AC), swing=dict(sounds=["wood_0", "wood_1"], volume=.35, stiffness=9, damping=.6, push=14, limit=26, radius=.28, at_local=[0, -2.62, 0]), loose=True)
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
CS0, CS1 = 6.20, 6.99
cq, cyaw = on(WINDOW, (CS0 + CS1) / 2, RY, .52)
curtain_ash = f.ash(r, (cq[0], .001, cq[2]), .62, 5, wood=False)
cu = r.part("curtain", cq, (0, cyaw, 0), turned=True, loose=True, lm=0, smooth_angle=70, swing=dict(sounds=["cloth_0", "cloth_1"], volume=.35, stiffness=26, damping=2.2, push=2.2, limit=2.4, size=[1.0, 2.6, .8], at_local=[0, -6.6, 0]),
            burn=dict(takes=16, burnt=curtain_ash, flame=1.6, damp=60))
CW, CH = CS1 - CS0, RY - .06


def fold(u, v):
    """v from the rod down. Eight folds, gathered hard at the top, and pooled a little on the floor."""
    a = u * 8 * tau
    deep = .115 + .035 * v + .02 * sin(u * 9 + v * 3)
    x_ = (u - .5) * CW * (1 + .16 * v) + .022 * sin(a * 2 + v * 5)
    y_ = -.075 - (CH - .075) * v
    z_ = cos(a) * deep + .05 * sin(v * 4 + u * 3) * v
    if v > .985:
        z_ += .05
    return x_, y_, z_


cu.sheet(lambda u, v: fold(1 - u, v), 72, 14, "drape", uv_scale=(2.6, CH / 1.3))
for k in range(8):
    x_ = (k / 7 - .5) * CW
    cu.lathe([(.083 + .013 * cos(t), .013 * sin(t)) for t in (tau * j / 6 for j in range(7))], (x_, -.018, 0), "brass_dull", 20, (0, 0, 90), caps=False)
pulls = []                          # threads that claws have had out
for k in range(26):
    u, v = rng.uniform(.03, .97), rng.uniform(.62, .90)
    q = V(fold(u, v))
    pulls.append((q + V((0, 0, .004)), V((rng.uniform(-.5, .5), -1, rng.uniform(.4, 1))), rng.uniform(.05, .16), .0035))
fluff(cu, pulls, "drape")


def cloth(x, y):
    """The place on the front of the curtain at x and y from the middle of the rod, and which way it faces there."""
    v = max(0, min(1, (-.075 - y) / (CH - .075)))
    u = max(.01, min(.99, x / (CW * (1 + .16 * v)) + .5))
    a, b, c = V(fold(u, v)), V(fold(u + .004, v)), V(fold(u, v + .002))
    n = (b - a).cross(c - a).normalized()
    return a, n if n.z > 0 else -n


def clawed(at, seed):
    """Four claws, once, downwards: a slit for each, its edges fraying, and the threads that came along. Nobody sees it until
    somebody has done it."""
    own = random.Random(seed)
    p = r.part("clawed", tuple(place(cq, (0, cyaw, 0)) @ V(at)), (0, cyaw, 0), turned=True, loose=True, lm=0, parent=cu)
    long, lean = own.uniform(.40, .56), own.uniform(-.10, .10)
    ends = []
    for i in range(4):
        x, y, far = at[0] + (i - 1.5) * .062, at[1] + long * .5 - abs(i - 1.6) * .035, long * own.uniform(.74, 1)
        rows, wide = [], own.uniform(.012, .017)
        for k in range(11):
            t = k / 10
            q, n = cloth(x + lean * t * far + .006 * sin(t * 7 + i * 2 + seed), y - far * t)
            side = V((0, -1, 0)).cross(n).normalized()
            half = wide * sin(math.pi * min(1, .04 + .94 * t)) ** .7 * (1.15 - .5 * t) + .0008
            q = q + n * .006 - V(at)
            rows.append((q - side * half, q, q + side * half, n))
        p.mesh([c for a, m, b, n in rows for c in (a, b)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(10)], "thread", closed=False, colour="#16282d")
        for s in (0, 2):                    # an edge that has rolled back
            p.tube([row[s] + row[3] * .002 for row in rows], [.0012] + [.0042] * 9 + [.0012], "thread", 3, colour="#8fbcc4", _smooth=True)
        for _ in range(3):                  # a few of the warp still hold
            a, m, b, n = rows[own.randrange(2, 9)]
            p.tube([a + n * .003, m + n * .006 + V((0, own.uniform(-.012, .012), 0)), b + n * .003], .0018, "thread", 3, colour="#a9cdd2")
        for _ in range(5):
            a, m, b, n = rows[own.randrange(3, 11)]
            ends.append((own.choice((a, b)) + n * .003, n * own.uniform(.4, 1) + V((own.uniform(-.5, .5), -1, 0)), own.uniform(.05, .15), .0034))
    fluff(p, ends, "thread", "#9cc4ca")
    return p


CLAWED = [clawed((x + mess.uniform(-.03, .03), y + mess.uniform(-.05, .05) - RY, 0), 60 + i) for i, (x, y) in enumerate((x, y) for y in (.50, .96, 1.42, 1.88, 2.34, 2.80) for x in (-.27, .0, .27))]
cu.rig["claws"] = dict(marks=[p.name for p in CLAWED], mends=900, sounds=["CatTower/scratch_0", "CatTower/scratch_1"], text="Scratch it", size=[1.3, 3.0, .55], at_local=[0, 1.65 - RY, .05])

# -- the tower ---------------------------------------------------------------------------------------------------------
TX, TZ, TYAW = .62, 9.62, -5.0
tm = place((TX, 0, TZ), (0, TYAW, 0))


def tc(size, at, rot=(0, 0, 0)):
    """Something solid, where the tower would say it is."""
    r.collider(size, tuple(tm @ V(at)), (rot[0], rot[1] + TYAW, rot[2]))


def tpart(name, **kw):
    return r.part(name, (TX, 0, TZ), (0, TYAW, 0), **kw)


tw = tpart("tower", lm=1.4, smooth_angle=60, finest=.012)
stapled, edges = [], {}               # what the finer parts of it hang on: staples, and the ends of the pile
BASE, T1, T2, T3, T4, T5 = .17, 1.20, 2.37, 3.52, 4.55, 5.44     # the height of each floor
THICK = .14


def hairy(pts, top, thick, colour, rad=.17, m=Matrix(), close=.0095, soft=.05, where=lambda d: True):
    """The pile where it stands up against whatever is behind it: along the upper edge of a board, in locks that lean one way
    and then the other. close: how far from one end to the next. where: on which sides, by which way they face."""
    line = [(V((q.x + d.x * rad, 0, q.y + d.y * rad)), V((d.x, 0, d.y))) for q, d in rounded(pts, rad)]
    turn, some, run = m.to_3x3(), edges.setdefault(colour, []), 0
    for (a, da), (b, db) in zip(line, line[1:] + line[:1]):
        far = (b - a).length
        while run < far:
            t = run / far
            run += close * mess.uniform(.6, 1.4)
            d = da.lerp(db, t).normalized()
            if not where(d):
                continue
            q, f = a.lerp(b, t), math.radians(mess.choice((mess.uniform(5, 40), mess.uniform(40, 85))))
            out = d * cos(f) + V((0, sin(f), 0))
            lean = 2.2 * noise.noise(q * 6 + V((0, top + f, 0))) + mess.uniform(-.35, .35)
            root = q + d * (.006 - soft * (1 - cos(f))) + V((0, top - soft * .8 * (1 - sin(f)), 0)) - out * .005
            some.append((m @ root, turn @ (V((-d.z, 0, d.x)) * lean + out * mess.uniform(.30, .60) - V((0, .35 * cos(f), 0))), mess.uniform(.022, .042), .0085, turn @ out))
        run -= far


def deck(x0, x1, z0, z1, top, colour=CREAM, thick=THICK, solid=True, under=True, where=None):
    some = [] if under else None
    slab(tw, rect(x0, x1, z0, z1), top, thick, "pile", colour=colour, under=some)
    stapled.extend(some or [])
    if where:
        hairy(rect(x0, x1, z0, z1), top, thick, colour, where=where)
    if solid:
        tc((x1 - x0, thick, z1 - z0), ((x0 + x1) / 2, top - thick / 2, (z0 + z1) / 2))


deck(-2.38, 2.42, -1.78, 1.80, BASE, DEEP_TEAL, .165, under=False)
deck(.86, 2.28, .50, 1.66, T1, where=lambda d: d.z < .5)
deck(-1.66, .82, -1.60, .62, T2, where=lambda d: d.z < .2 and d.x > -.8)
deck(-2.44, -1.675, -1.60, -.36, T2, where=lambda d: d.z < .2)          # a corner that sticks out as far as the sofa
deck(-2.10, -.74, .635, 1.72, T2)
deck(.86, 2.24, -1.66, -.48, T3)
deck(.82, 2.26, 1.02, 2.04, T4)
worn = []                             # and rope that has come apart


def ramp(a, b, wide=.80, colour=CREAM):
    """A carpeted board from a to b, which are on top of it, with a strip of sisal up the middle and rungs to hold on by."""
    m = basis(a, b)
    n = (V(b) - V(a)).length
    some = []
    into(tw, m, lambda: slab(tw, rect(-wide / 2, wide / 2, -.03, n + .03), 0, .105, "pile", rad=.10, colour=colour, soft=.035, under=some, middle=(.12,)))
    stapled.extend((m @ q, m.to_3x3() @ d) for q, d in some)
    into(tw, m, lambda: tw.box((wide - .22, .018, n - .16), (0, .002, n / 2), "sisal", bevel=.006))
    for s_ in (-1, 1):                   # bound down both sides
        into(tw, m, lambda: tw.tube([(s_ * (wide / 2 - .112), .010, z) for z in (.075, n - .075)], .0155, "rope", 6, ends="round"))
    k = max(3, round(n / .34))
    for i in range(k):
        z = n * (i + .5) / k
        into(tw, m, lambda z=z: tw.tube([(-wide / 2 + .125, .018, z), (wide / 2 - .125, .018, z)], .020, "rope", 6, ends="round"))
        for _ in range(9):                # hind feet push off here
            x_, s_ = mess.gauss(0, .13), mess.choice((-1, 1))
            worn.append((m @ V((x_, .034, z)), m.to_3x3() @ V((mess.uniform(-.8, .8), mess.uniform(.15, .8), s_)), mess.uniform(.02, .06), .0030, mess.uniform(-1.6, 1.6), m.to_3x3() @ V((0, 1, .3 * s_)), mix("#c79a5c", "#f0dcb0", mess.random())))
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


TURN = .60 / 16                        # from one turn of the rope to the next, as make_textures.py draws them
STRAY = lambda x: .09 * sin(tau * (x + .1)) + .05 * sin(tau * 2 * x + 2)    # and how far each wanders, in turns: the same as there


def wound(p, x, z, y0, y1, rad, shade, deep, n=20):
    """Rope round a post. deep: from where to where every turn of it stands out; elsewhere only the picture of it does."""
    rows, top, m = [(0, 0, 0)], (y1 - y0) / TURN, 0       # in turns: how high, whether it strays, how far it stands out
    here = lambda t: max([0] + [min(1, (t * TURN + y0 - a) / .10, (b - t * TURN - y0) / .10) for a, b in deep])
    while (m := m + 1) < top - 1.2:
        k = here(m)
        if k > 0:
            rows += [(m, 1, -.0110 * k), (m + .27, 1, .0020 * k), (m + .73, 1, .0020 * k)]
        elif m % 9 == 0 or here(m + 1) > 0:
            rows.append((m, 1, 0))
    rows.append((top, 0, 0))
    b = bmesh.new()
    uv, soft = b.loops.layers.uv.new("UVMap"), b.edges.layers.int.new("soft")
    grid = []
    for t, s, g in rows:
        q = rad * (1 + .010 * noise.noise(V((x * 3, t * TURN * 2.3, z)))) + g
        grid.append([b.verts.new((x + cos(tau * i / n) * q, y0 + (t + s * STRAY(2 * i / n)) * TURN, z + sin(tau * i / n) * q)) for i in range(n)])
    for (lo, a), (hi, c) in zip(zip(grid, rows), zip(grid[1:], rows[1:])):
        for i in range(n):
            j = (i + 1) % n
            f = b.faces.new((lo[i], hi[i], hi[j], lo[j]))
            for l, (u, (t, s, _)) in zip(f.loops, ((i, a), (i, c), (i + 1, c), (i + 1, a))):
                l[uv].uv = (2 * u / n, (t + s * STRAY(2 * u / n)) / 16)
    creased = {v for ring, (_, _, g) in zip(grid, rows) if g < 0 for v in ring}
    for e in b.edges:
        e[soft] = int(not (e.verts[0] in creased and e.verts[1] in creased))
    p._take(b, "sisal", Matrix(), uv="keep", colour=shade)


def post(x, z, y0, y1, hurt=(), rad=PR, deep=()):
    """hurt: (height, which way in degrees, how far up and down). deep: where somebody's nose gets to it."""
    def shade(co):
        c = V((1, 1, 1))
        for y, a, reach in hurt:
            d = V((sin(math.radians(a)), cos(math.radians(a))))
            side = V((co.x - x, co.z - z)).normalized().dot(d)
            k = max(0, 1 - abs(co.y - y) / reach) * max(0, side - .1)
            c = c.lerp(V((1.0, .93, .80)) * 1.12, min(1, k * 1.6))
        return tuple(min(1, v * (.90 + .06 * noise.noise(co * 1.3))) for v in c)
    wound(posts, x, z, y0, y1, rad, shade, deep)
    tc((rad * 1.8, y1 - y0, rad * 1.8), (x, (y0 + y1) / 2, z), (0, 20, 0))
    # The last turn at each end, and the tail of it, tucked in with a staple.
    for y, s in ((y0 + .016, 1), (y1 - .016, -1)):
        coil = [(x + sin(t) * (rad + .013), y + s * .030 * t / tau, z + cos(t) * (rad + .013)) for t in (tau * k / 18 for k in range(20))]
        posts.tube(coil, .0185, "rope", 5, _smooth=True)
    own = random.Random(round(x * 100) + round(y1 * 1000))
    straw = lambda: mix("#c08f50", "#f3e0b8", own.random())
    for y, a, reach in hurt:
        # Each place that a claw has caught is a tuft: one strand of the rope, broken, and all of its hairs let go.
        for _ in range(round(26 * reach)):
            t, yy = math.radians(a) + own.gauss(0, .36), y + own.gauss(0, .42) * reach
            if not y0 + .08 < yy < y1 - .08:
                continue
            yy = y0 + (math.floor((yy - y0) / TURN) + .5) * TURN
            d = V((sin(t), 0, cos(t)))
            side = V((d.z, 0, -d.x)) * own.choice((-1, 1))
            long, up = own.uniform(.035, .11), own.uniform(-.5, .2)
            for _ in range(own.randrange(5, 9)):
                worn.append((V((x, yy + own.gauss(0, .006), z)) + d * (rad - .002) + side * own.gauss(0, .010), side + d * own.uniform(.10, .65) + V((0, up + own.gauss(0, .30), 0)), long * own.uniform(.5, 1.1), own.uniform(.0024, .0040), own.uniform(-1.9, 1.9), d, straw()))
        for k in range(round(4 * reach)):    # and whole turns gone slack
            t, yy = math.radians(a) + own.uniform(-.35, .35), y + (k + own.uniform(.2, .8)) / max(1, round(4 * reach)) * 1.7 * reach - .85 * reach
            if not y0 + .15 < yy < y1 - .15:
                continue
            yy = y0 + (math.floor((yy - y0) / TURN) + .5) * TURN
            out, low, half = own.uniform(.030, .060), own.uniform(.012, .040), own.uniform(.42, .60)
            line = [(x + sin(t + e * half) * (rad + g), yy - low * dy, z + cos(t + e * half) * (rad + g)) for e, g, dy in ((-1.8, -.026, 0), (-1.2, -.010, .01), (-.5, out * .72, .5), (0, out, 1), (.45, out * .75, .62), (1.15, -.008, .03), (1.75, -.026, 0))]
            posts.curve(line, .0180, "rope", 6, steps=2)
        if reach > .7:                       # one is through, and its end has come apart like a brush
            t, yy = math.radians(a) - .25, y + .12
            line = [(x + sin(t + e) * (rad + g), yy + h, z + cos(t + e) * (rad + g)) for e, g, h in ((-.80, -.026, 0), (-.42, -.008, -.002), (-.08, .035, -.022), (.14, .072, -.062))]
            posts.curve(line, .0175, "rope", 7, steps=4)
            tip = V(line[-1])
            on_ = (tip - V(line[-2])).normalized()
            for _ in range(26):
                worn.append((tip - on_ * .012 + V([own.gauss(0, .006) for _ in range(3)]), on_ + V([own.gauss(0, .26) for _ in range(3)]), own.uniform(.05, .11), own.uniform(.003, .005), own.uniform(-1.3, 1.3), V((sin(t), .3, cos(t))), straw()))


UNDER = lambda top: top - THICK + .02
post(2.02, 1.40, BASE - .02, UNDER(T4), [(1.9, 180, .5)])
post(1.06, 1.46, BASE - .02, UNDER(T1))
post(2.04, -1.40, BASE - .02, UNDER(T3), [(1.15, 200, .75), (2.5, 180, .3)], deep=[(.45, 2.0)])
post(-1.78, 1.40, BASE - .02, T5 - .13, [(3.3, 160, .5)])
post(-2.16, -.62, BASE - .02, 3.86, [(1.25, 185, .85), (3.05, 160, .45)], deep=[(.85, 1.9), (3.3, 3.95)])
# One tail has come right out, and hangs.
posts.curve([(-2.16 + PR * sin(3.0), 1.02, -.62 + PR * cos(3.0)), (-2.17, 1.00, -.86), (-2.25, .93, -.93), (-2.36, .72, -.95), (-2.35, .48, -.98), (-2.28, .30, -1.03), (-2.12, .195, -1.08), (-1.94, .19, -1.02)], [.017, .018, .018, .018, .018, .018, .018, .019], "rope", 7, steps=5)
for k in range(16):
    worn.append(((-1.95, .19, -1.02), (1, mess.uniform(-.25, .5), mess.uniform(-.5, .6)), mess.uniform(.05, .13), .0042, mess.uniform(-.8, .8), (0, 1, 0), mix("#c79a5c", "#f0dcb0", mess.random())))
for x, z in ((2.04, -1.40), (-2.16, -.62)):         # and all of that ends up here
    for k in range(34):
        a, q = mess.uniform(2.2, 5.2), PR + .05 + abs(mess.gauss(0, .16))
        q = V((x + sin(a) * q, BASE + .012, z + cos(a) * q))
        if -2.3 < q.x < 2.34 and q.z > -1.7:
            worn.append((q, (mess.uniform(-1, 1), .03, mess.uniform(-1, 1)), mess.uniform(.03, .09), .0034, mess.uniform(-2, 2), (0, 1, 0), mix("#b98a4e", "#e9d2a2", mess.random())))
tw.lathe([(.05, 0), (.205, .002), (.228, .022), (.236, .050), (.228, .082), (.202, .108), (.155, .126), (.09, .134), (.03, .128), (0, .120)], (-2.16, 3.85, -.62), "pile", 30, colour=DEEP_TEAL, soft_to=180)
tw.lathe([(.030, 0), (.027, .010), (.012, .016), (0, .017)], (-2.16, 3.965, -.62), "pile", 10, colour=CREAM)

# The box with a round door in it. High enough to stand up in, because the hole has to be.
BX0, BX1, BZ0, BZ1, BY = -1.52, .66, -1.44, .48, 2.245
BW, BD, BH_ = BX1 - BX0, BZ1 - BZ0, BY - BASE + .02
HX, HY, HR = BW / 2 - .04, .985, .80
con = tpart("condo", lm=1.0, smooth_angle=60)
con_ = lambda fn: into(con, place((BX0, BASE - .012, BZ0)), fn)
LIN = "#d9c7a4"
con_(lambda: holed(con, BW, BH_, (HX, HY), HR, .09, "pile", "fleece", 48, colour=DEEP_TEAL, colour2=LIN))
into(con, place((BX1, BASE - .012, BZ0 + .004), (0, -90, 0)), lambda: holed(con, BD - .008, BH_, (1.02, 1.28), .34, .09, "pile", "fleece", 40, colour=DEEP_TEAL, colour2=LIN, seed=2))
into(con, place((BX0, BASE - .012, BZ1), (0, 90, 0)), lambda: panel(con, BD, BH_, "pile", DEEP_TEAL, 3))
into(con, place((BX1, BASE - .012, BZ1), (0, 180, 0)), lambda: panel(con, BW, BH_, "pile", DEEP_TEAL, 4))
con.box((.05, BH_ - .004, BD - .012), (BX0 + .073, BASE - .012 + BH_ / 2, (BZ0 + BZ1) / 2), "fleece", bevel=0, colour=LIN)
con.box((BW - .02, BH_ - .004, .05), ((BX0 + BX1) / 2, BASE - .012 + BH_ / 2, BZ1 - .073), "fleece", bevel=0, colour=LIN)
for x in (BX0 + .10, BX1 - .09):       # the lining is sewn where its walls meet, and the seam has a cord in it
    con.tube([(x, BASE, BZ1 - .10), (x, BY - .08, BZ1 - .10)], .022, "fleece", 8, colour="#c9b48d")
con.box((BW - .16, .02, BD - .16), ((BX0 + BX1) / 2, BY - .055, (BZ0 + BZ1) / 2), "fleece", bevel=0, colour=LIN)
for c, rad in (((BX0 + HX, BASE - .012 + HY, BZ0 + .094), HR + .012), ((BX1 - .094, BASE - .012 + 1.28, BZ0 + 1.024), .35)):    # and round the holes
    con.tube([(c[0] + cos(t) * rad, c[1] + sin(t) * rad, c[2]) if c[2] < BZ0 + .1 else (c[0], c[1] + sin(t) * rad, c[2] + cos(t) * rad) for t in (tau * i / 44 for i in range(45))], .024, "fleece", 7, _smooth=True, colour="#c9b48d")
for x in (BX0, BX1):                  # the seams, piped
    for z in (BZ0, BZ1):
        con.tube([(x, BASE - .01 + (BY - BASE) * k / 6, z) for k in range(7)], [.036 + .004 * sin(k * 2.1 + x + z) for k in range(7)], "pile", 10, colour=mix(DEEP_TEAL, "#ffffff", .07))
for x, z, way_ in ((BX0 + .075, BZ1 + .009, 0), (BX1 - .075, BZ1 + .009, 0), (BX0 - .009, BZ1 - .075, 1), (BX1 + .009, BZ1 - .075, 1)):
    y = BASE + .10
    while y < BY - .1:                 # up the back, where it was all pulled tight
        stapled.append((V((x, y, z)), V((mess.uniform(-.2, .2) * (1 - way_), 1, mess.uniform(-.2, .2) * way_)).normalized()))
        y += mess.uniform(.12, .20)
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


def tree_of(p):
    """What of a part a ray would meet, with its faces cut as they will be in the end."""
    b = p.bm.copy()
    bmesh.ops.triangulate(b, faces=[g for g in b.faces if len(g.verts) > 4])
    bmesh.ops.triangulate(b, faces=[g for g in b.faces if len(g.verts) == 4], quad_method="SHORT_EDGE")
    return BVHTree.FromBMesh(b)


def round_(tree, cx, cz, deg, y0, per, off=.006):
    """How to lay something round a corner: metres along it and up from y0, to where that is, and which way out."""
    def at(x, y):
        a = math.radians(deg) + x / per
        d = V((sin(a), 0, cos(a)))
        hit, n, *_ = tree.ray_cast(V((cx, y0 + y, cz)) + d * 3, -d)
        if hit is None:
            return V((cx, y0 + y, cz)) + d * per, d
        n = n if n.dot(d) > 0 else -n
        return hit + n * off, n
    return at


# The two corners that are at the right height for it have been through, down to the cloth that the pile grows on.
ruin = tpart("tower_wear", lm=0, loose=True)
walls_ = tree_of(con)
loose_ = []
for x, deg, y0, wide, tall, n, seed in ((BX0 + .30, 244, 1.02, .38, .98, 62, 5), (BX1 - .30, 120, .80, .28, .62, 30, 8)):
    lie = round_(walls_, x, BZ0 + .30, deg, y0, .36, .017)
    rim = bald(ruin, lie, wide, tall, seed, HESSIAN, "#7d7a62", rows=22, across=18)
    for i in range(round(620 * tall)):    # pile hangs over the edge of it
        j, t = mess.randrange(len(rim)), mess.random()
        a, b = rim[j], rim[(j + 1) % len(rim)]
        px_, py_ = (a[0] + (b[0] - a[0]) * t) * 1.05, (a[1] + (b[1] - a[1]) * t) * 1.03
        q, out = lie(px_, py_)
        to = lie(px_ * .72, py_ * .82 - .03)[0]
        edges.setdefault(DEEP_TEAL, []).append((q + out * mess.uniform(-.005, .004), (to - q).normalized() + out * mess.uniform(.05, .5) + V((0, mess.uniform(-.5, .1), 0)) + V((0, 1, 0)) * mess.gauss(0, .35), mess.uniform(.030, .058), .0085, out))
    for i in range(n):
        px_, py_ = mess.gauss(0, .22) * wide, mess.gauss(0, .27) * tall
        q, out = lie(px_, py_)
        loose_.append((q, out * mess.uniform(.1, .7) + V((mess.uniform(-.7, .7), mess.uniform(-1, .3), mess.uniform(-.7, .7))), mess.uniform(.04, .15), mess.uniform(.0028, .0044), mess.uniform(-3.8, 3.8), out, mess.choice((HESSIAN, "#e6d3ad", DEEP_TEAL, "#6fa3a8"))))
wisps(ruin, loose_, n=5, fine=.8)

def pad(p, m, wx, wz, thick, mat, colour, dent=.4, seg=28, square=3.4, bead=.016):
    """A cushion that knows who sleeps on it: two skins that meet in a corded seam. m puts its middle, underneath, where it goes."""
    way = [(cos(tau * i / seg), sin(tau * i / seg)) for i in range(seg)]
    rim = [((abs(c) ** square + abs(s) ** square) ** (-1 / square) * c * wx / 2, (abs(c) ** square + abs(s) ** square) ** (-1 / square) * s * wz / 2) for c, s in way]
    seam = .40 * thick
    folds = [2 * math.pi * noise.noise(V((wx, wz, k))) for k in range(2)]

    def high(k, i):
        x, z = rim[i][0] * k, rim[i][1] * k
        full = max(0, 1 - k ** 3.2) ** .55
        pulled = .055 * thick * (sin(11 * tau * i / seg + folds[0]) + .7 * sin(7 * tau * i / seg + folds[1])) * k ** 3 * full
        return V((x, seam + (thick - seam) * full * (1 - dent * math.exp(-k * k * 3.2)) + pulled + .014 * full * noise.noise(V((x * 2.6, z * 2.6, wx))), z))
    rings = (.20, .40, .58, .74, .86, .94, .985, 1)
    pts = [m @ (high(0, 0))] + [m @ high(k, i) for k in rings for i in range(seg)]
    pts += [m @ V((rim[i][0] * k, y, rim[i][1] * k)) for k, y in ((.985, seam * .45), (.93, 0)) for i in range(seg)]
    row = lambda j, i: 1 + j * seg + i % seg
    faces = [(0, row(0, i + 1), row(0, i)) for i in range(seg)]
    faces += [(row(j, i), row(j, i + 1), row(j + 1, i + 1), row(j + 1, i)) for j in range(len(rings) + 1) for i in range(seg)]
    p.mesh(pts, faces, mat, closed=False, _round=True, colour=colour)
    line = [m @ V((x * 1.004, seam, z * 1.004)) for x, z in rim]
    p.tube([*line, line[0]], bead, mat, 5, _smooth=True, colour=mix(colour, "#5a4a36", .18))


cc = tpart("condo_cushion", lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3))
pad(cc, place((-.43, BASE - .002, -.44), (0, 4, 0)), 1.92, 1.62, .25, "fleece", "#e9dcc0", seg=44)
r.spot("seat", tuple(tm @ V((-.45, BASE + .17, -.40))), (0, TYAW + 180, 0), name="condo_seat", text="Curl up in the box with the round door")

# The roof has a cushion on it too, and a ball on a spring.
rc = tpart("roof_cushion", lm=0, touch=dict(sounds=["cloth_0"], volume=.3))
pad(rc, place((-.52, T2 - .004, -.10), (0, -7, 0)), 1.62, .98, .17, "fleece", OCHRE, .34, seg=44)
r.spot("seat", tuple(tm @ V((-.45, T2 + .11, -.15))), (0, TYAW + 180, 0), name="roof_seat", text="Sit on the roof")
sp = tm @ V((.52, T2, .34))
bo = r.part("spring_ball", tuple(sp), swing=dict(stands=True, sounds=["twang"], volume=.4, stiffness=46, damping=.8, push=60, limit=34), loose=True, smooth_angle=60, finest=.01)
bo.lathe([(.108, -.004), (.112, .004), (.110, .013), (.102, .018), (.062, .021), (.054, .026), (.050, .040), (.043, .046), (0, .046)], (0, 0, 0), "brass_dull", 30, caps=False)
for a in (.5, .5 + tau / 3, .5 + 2 * tau / 3):           # screwed down
    bo.lathe([(.0125, 0), (.0115, .004), (.006, .006), (0, .0062)], (cos(a) * .082, .0185, sin(a) * .082), "steel", 9, caps=False)
bo.tube([(cos(t) * .034, .03 + .43 * t / (tau * 11), sin(t) * .034) for t in (tau * k / 9 for k in range(100))], .0065, "steel", 5, _smooth=True)
ball_of_hair(bo, (0, .55, 0), .135, BRICK, 800)

# The hammock hangs between two posts, over the edge.
A, B = V((-2.10, 3.30, -.42)), V((-1.82, 3.34, 1.20))
ham = tpart("hammock", lm=0, smooth_angle=70, touch=dict(sounds=["cloth_1", "creak_1"], volume=.3))
HL = (B - A).length
hz = (B - A).normalized()
hx = V((0, 1, 0)).cross(hz).normalized()


def sling(u, v, lift=0.0):
    """u across, v along. The cloth is gathered at both ends, so it lies in more and more folds on the way there."""
    a, b = u * 2 - 1, v * 2 - 1
    wide = .60 * max(0, 1 - abs(b) ** 2.3) ** 1.05 + .058
    sag = .60 * (1 - b * b) ** .9
    y = -sag + (.34 * (1 - b * b) ** .5 + .02) * abs(a) ** 2.4
    fold = .034 * cos(a * 12.6) * abs(b) ** 5 + .012 * sin(a * 9 + 2 * b) * abs(b) ** 2 * (1 - abs(b) ** 5)
    return A.lerp(B, .5 + b * .5 * .80) + hx * (a * wide) + V((0, y + fold + lift, 0))


CLOTH = tuple(v * 1.15 for v in rgb("#c98f3a"))
fine = lambda v: .45 * v + .55 * (.5 - .5 * cos(math.pi * v))          # closer together towards the ends, where it turns
ham.sheet(lambda u, v: sling(1 - u, fine(v)), 20, 22, "woven", colour=CLOTH)
ham.sheet(lambda u, v: sling(u, fine(v), .026), 20, 22, "woven", colour=CLOTH)


def lining(u, v, lift=0.0):
    """Fleece, with its corners rounded, and sewn down all round, so it stands up everywhere but there."""
    a, b = u * 2 - 1, v * 2 - 1
    in_ = min(1, 2.2 * max(0, (1 - a * a) * (1 - b * b)) ** .5)
    q = (.5 + a * math.sqrt(1 - .46 * b * b) * .455, .5 + b * math.sqrt(1 - .46 * a * a) * .43)
    return sling(*q, .029 + lift + .030 * in_ + .006 * noise.noise(V((u * 5, v * 7, 2))) * in_)


ham.sheet(lining, 18, 18, "fleece", colour="#f1e6cd")
hem = [lining(i / 14, 0) for i in range(14)] + [lining(1, i / 18) for i in range(18)] + [lining(1 - i / 14, 1) for i in range(14)] + [lining(0, 1 - i / 18) for i in range(18)]
ham.tube([*hem, hem[0]], .013, "woven", 5, colour="#a8742c", _smooth=True)
for u in (0, 1):
    ham.tube([sling(u, fine(v / 30), .013) for v in range(31)], .024, "woven", 8, colour="#b57f31", _smooth=True)
for at_, b in ((V((-2.16, 0, -.62)), 0), (V((-1.78, 0, 1.40)), 1)):
    # Whipped with cord where it is gathered; a loop of that holds a ring, and another round the post holds the ring.
    end = sling(.5, b, .013)
    d = V((end.x - at_.x, 0, end.z - at_.z)).normalized()
    hold = V((at_.x, end.y + .10, at_.z)) + d * (PR + .012)
    e = (hold - end).normalized()
    ex = e.cross(V((0, 1, 0))).normalized()
    ey = ex.cross(e)
    ham.ball(.052, end + e * .004, "woven", (1, 1, 1), 10, colour="#b57f31")
    ham.tube([end - e * (.030 - .017 * t / tau) + (ex * cos(t) * 1.12 + ey * sin(t) * .92) * (.058 - .0026 * t / tau) for t in (tau * k / 11 for k in range(45))], .0095, "yarn", 5, colour="#e9dfc8", _smooth=True)
    far = (hold - end).length
    link = lambda c, a, b_, long, wide: [c + a * cos(t) * long + b_ * sin(t) * wide for t in (tau * k / 14 for k in range(15))]
    ham.tube(link(end + e * (far * .28), e, ey, far * .17 + .012, .020), .0085, "yarn", 5, colour="#e9dfc8", _smooth=True)
    posts.tube(link(end + e * (far * .60), e, ex, .043, .043), .0085, "brass_dull", 7, _smooth=True)
    posts.tube(link(end + e * (far * .90), e, ey, far * .17 + .012, .020), .0085, "yarn", 5, colour="#e9dfc8", _smooth=True)
    for dy in (-.011, .011):
        posts.tube([V((at_.x, hold.y + dy, at_.z)) + V((sin(t), 0, cos(t))) * (PR + .012) for t in (tau * k / 22 for k in range(23))], .0125, "yarn", 5, _smooth=True, colour="#e9dfc8")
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
under_ = [(DX + cos(tau * k / 32) * (DR_ - .20), T5 - .1665, DZ + sin(tau * k / 32) * (DR_ - .20)) for k in range(32)]
top_.mesh(under_, [tuple(range(32))], "plank", closed=False, colour="#d2ae7e")
for k in range(34):
    a = tau * k / 34 + mess.uniform(-.04, .04)
    stapled.append((V((DX + cos(a) * (DR_ - .155), T5 - .1645, DZ + sin(a) * (DR_ - .155))), V((-sin(a), 0, cos(a)))))
IN = 92                              # which way the ramp comes in, from +z
HALF = 31
rim = []
for i in range(41):
    t = math.radians(IN + HALF + (360 - 2 * HALF) * i / 40)
    g = DR_ - .13 + .014 * noise.noise(V((sin(t) * 2.2, cos(t) * 2.2, 4)))
    rim.append((DX + sin(t) * g, T5 + .13 + .015 * noise.noise(V((sin(t) * 1.6, 7, cos(t) * 1.6))), DZ + cos(t) * g))
top_.tube(rim, [.175 * (.60, .90, .98, 1)[min(i, 40 - i, 3)] * (1 + .05 * noise.noise(V((i * .7, 3, 0)))) for i in range(41)], "pile", 16, ends="round", _smooth=True, colour=DEEP_TEAL)
pad(top_, place((DX, T5 - .012, DZ), (0, 20, 0)), 1.40, 1.40, .23, "fleece", "#efe3c9", .42, 40, 2.0)
for a in (0, 45):
    tc((2 * DR_ * .92, .14, 2 * DR_ * .40), (DX, T5 - .08, DZ), (0, a, 0))
    tc((2 * DR_ * .40, .14, 2 * DR_ * .92), (DX, T5 - .08, DZ), (0, a, 0))
for i in range(8):
    a = IN + HALF + 12 + (360 - 2 * HALF - 24) * i / 7
    tc((.72, .30, .22), (DX + sin(math.radians(a)) * .90, T5 + .13, DZ + cos(math.radians(a)) * .90), (0, a, 0))
r.spot("seat", tuple(tm @ V((DX, T5 + .12, DZ))), (0, TYAW + 168, 0), name="perch_seat", lie=True, text="Lie at the very top")

# The finer parts of the tower: staples, the ends of the pile, and what its cats have left behind.
fine = tpart("tower_trim", lm=0, loose=True)
for q, d in stapled:
    fine.tube([q - d * .027, q + d * .027], .0042, "plastic", 3, caps=False, colour="#8d9092")
fuzz = tpart("tower_fuzz", lm=0, loose=True)
for c, spots in edges.items():
    nap(fuzz, spots, "pile", stroked(c, 5, 0), both=False)
wisps(tpart("tower_frays", lm=0, loose=True), worn, "thread", 3, .88)
hairs = tpart("cat_hair", lm=0, loose=True)
beds = [tree_of(q) for q in (cc, rc, top_, tw)]
for at_, out_, wide in (((-.95, T2 + .10, -.42), (0, 1, 0), .20), ((-.15, T2 + .09, .22), (.1, 1, .1), .17), ((.60, T2 + .004, -1.28), (0, 1, 0), .16), ((-1.35, T5 + .11, 1.72), (.1, 1, 0), .22), ((-1.90, T5 + .09, 1.15), (0, 1, 0), .18),
                        ((1.80, T3 + .004, -1.32), (0, 1, 0), .15), ((1.95, T4 + .004, 1.75), (0, 1, 0), .18), ((-.95, BASE + .16, -.55), (0, 1, 0), .20), ((-.10, BASE + .15, -.15), (0, 1, 0), .15), ((1.9, T1 + .004, 1.35), (0, 1, 0), .15),
                        ((-1.2, BASE + .006, -1.62), (0, 1, 0), .18), ((1.15, BASE + .006, .2), (0, 1, 0), .16)):
    some = [h for h in (t.ray_cast(V(at_) + V((0, .3, 0)), V((0, -1, 0)), .7) for t in beds) if h[0] is not None]
    if some:
        hit = max(some, key=lambda h: h[0].y)
        moult(hairs, hit[0], hit[1] if hit[1].y > 0 else -hit[1], wide)

# What hangs from it.
q = tm @ V((1.12, T3 - THICK + .01, -1.50))
pom = r.part("pompom", tuple(q), swing=dict(sounds=["cloth_0", "CatTower/jingle"], volume=.45, stiffness=11, damping=.55, push=26, limit=48, radius=.32, at_local=[0, -1.42, 0]), loose=True)
pom.tube([(0, .02, 0), (0, -1.24, 0)], .012, "yarn", 6, colour="#e9dfc8")
ball_of_hair(pom, (0, -1.42, 0), .225, OCHRE, 1500)
pom.ball(.026, (0, -.006, 0), "yarn", (1, .8, 1), 8, colour="#e9dfc8")       # the knot it hangs by
q = tm @ V((-.40, T5 - .02, 1.98)).lerp(V((.90, T4 - THICK + .01, 1.10)), 1)
bird_ = r.part("feather_toy", tuple(q), swing=dict(sounds=["rustle_0", "CatTower/jingle"], volume=.4, stiffness=12, damping=.6, push=26, limit=46, radius=.30, at_local=[0, -1.30, 0]), loose=True, finest=.008)


def feather(p, at, way, long, colour, tip, bend=.25, wide=.16, face=V((0, 0, 1))):
    """A quill, and a vane on either side of it that comes to a point, with a few of its barbs come apart, and down at the foot."""
    way = V(way).normalized()
    side = way.cross(face).normalized()
    out = side.cross(way)
    at_ = lambda t: V(at) + way * long * t + out * (bend * long * t * t)
    rib = mix(tip, "#efe5cf", .62)
    p.tube([at_(k / 10) for k in range(11)], [.0058 * (1 - .92 * k / 10) + .0004 for k in range(11)], "feathers", 6, colour=lambda co: mix("#efe5cf", rib, max(0, min(1, (co - V(at)).dot(way) / long * 2.2 - .3))), _smooth=True)
    own = random.Random(round(long * 1e4) + round(at[0] * 1e3))
    base_ = V(at)

    def tone(co):
        """Darker to the tip and along the edge, and barb by barb not quite the same."""
        d, k = co - base_, .0
        t_ = d.dot(way) / long
        across = abs(d.dot(side)) / (long * wide)
        k = max(0, min(1, t_ * 1.5 - .55 + .20 * across))
        barb = 1 + .16 * noise.noise(V(((t_ - .16 * across) * 34, long * 9, 2)))
        return tuple(c * barb for c in mix(mix(colour, "#ffffff", .30 * max(0, 1 - t_ * 3.2)), tip, k))
    for s in (-1, 1):
        rows, pts, faces = 20, [], []
        split = {own.randrange(6, 16)}
        for k in range(rows + 1):
            t = .17 + .83 * k / rows
            c, q = at_(t), k / rows
            w = long * wide * (.34 + .66 * min(1, q * 2.2) ** .8) * max(0, 1 - q ** 4) ** .62 * (.72 if s < 0 else 1) * own.uniform(.985, 1.015)
            rake = way * long * (.13 - .07 * q)          # barbs point up the feather
            for open_ in ((1, .74) if k in split else (1,)):    # where they have parted there is a nick down to near the quill
                pts += [c, c + side * s * w * .5 * open_ + rake * .45 * open_ + out * .010, c + side * s * w * open_ + rake * open_ - out * .006]
            if k:
                g = len(pts) // 3 - 1 - (1 if k in split else 0)
                faces += [(3 * g - 3, 3 * g, 3 * g + 1, 3 * g - 2), (3 * g - 2, 3 * g + 1, 3 * g + 2, 3 * g - 1)]
        faces = [f for f in faces if (pts[f[1]] - pts[f[0]]).length + (pts[f[2]] - pts[f[3]]).length > 1e-4]
        p.mesh(pts, faces, "feathers", closed=False, _round=True, colour=tone)
        for k in range(7):                   # down
            c = at_(.08 + .012 * k)
            d = side * s + way * own.uniform(.1, .9) + out * own.uniform(-.7, .7)
            p.mesh([c, c + way * .012, c + d.normalized() * long * own.uniform(.05, .09) + way * .006], [(0, 1, 2)], "feathers", closed=False, colour=mix(colour, "#ffffff", .45))


bird_.tube([(0, .02, 0), (0, -1.02, 0)], .010, "yarn", 6, colour="#e9dfc8")
bird_.ball(.024, (0, .0, 0), "yarn", (1, .8, 1), 8, colour="#e9dfc8")
bird_.lathe([(.0605 * cos(math.radians(a)) + g, -.080 + .070 * sin(math.radians(a))) for a, g in ((-84, 0), (-70, 0), (-55, 0), (-40, 0), (-25, 0), (-9, 0), (-5, .0035), (5, .0035), (9, 0), (25, 0), (40, 0), (55, 0), (70, 0), (88, 0))], (0, -.99, 0), "brass", 28, caps=False, soft_to=180)
bird_.tube([(cos(t) * .016, -.99 + sin(t) * .016, 0) for t in (tau * k / 12 for k in range(13))], .005, "brass", 6, _smooth=True)
for a in (0, 90):                        # a jingle bell: a cross of slits underneath, and a round hole at the end of each
    slit = lambda e, w: into(bird_, place((0, -.99 - .080, 0), (0, a, 0)), lambda: bird_.mesh([(w * k, -.0712 * cos(math.radians(e * i / 6)), .0618 * sin(math.radians(e * i / 6))) for i in range(-6, 7) for k in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(12)], "feathers", closed=False, colour="#17120c"))
    slit(58, .0042)
for k, (c, c2) in enumerate(((TEAL, "#1d3d44"), (OCHRE, "#7b5423"), ("#efe6d2", "#b98d62"), (BRICK, "#5d2d1f"))):
    t = tau * k / 4 + .4
    feather(bird_, (sin(t) * .02, -1.09, cos(t) * .02), (sin(t) * .42, -1, cos(t) * .42), .46 + .05 * (k % 2), c, c2, .28, .15, V((sin(t), .2, cos(t))))

mess.seed(1812)                       # whatever is done to the tower, the rest of the room stays as it is
rng.seed(1812)

# -- the rug ------------------------------------------------------------------------------------------------------------
RX, RZ, RYAW, RW, RD, RT = 1.55, 5.18, -5.0, 6.3, 5.0, .030
rm = place((RX, 0, RZ), (0, RYAW, 0))
rug = r.part("rug", (RX, 0, RZ), (0, RYAW, 0), lm=1.5, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))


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
pulled = r.part("rug_threads", (RX, 0, RZ), (0, RYAW, 0), lm=0, loose=True)
some = []
for k in range(38):                     # a claw catches, and a loop of it comes along
    x_, z_ = mess.uniform(-half + .1, half - .1), mess.uniform(-D2 + .1, D2 - .1)
    c = next(c for a, b, c in rows if a <= x_ <= b)
    c = {"diamonds": WOOL, "teeth": TEAL, "teeth2": NAVY}.get(c, c)
    some.append(((x_, RT + .002, z_), (mess.uniform(-1, 1), mess.uniform(.2, .9), mess.uniform(-1, 1)), mess.uniform(.05, .13), .0065, mess.uniform(1.5, 3.4) * mess.choice((-1, 1)), (0, 1, 0), mix(c, "#ffffff", .15)))
wisps(pulled, some)
for x_, z_, wide in ((-1.9, .9, .26), (.4, 1.7, .22), (-.5, -1.2, .2), (2.2, -1.9, .22)):
    moult(pulled, (x_, RT + .002, z_), (0, 1, 0), wide)
r.collider((RW, .028, RD), (RX, .014, RZ), (0, RYAW, 0))

# -- the sofa, which goes on for ever -------------------------------------------------------------------------------------
SS = long_(LEFT) - 5.12
(sx, _, sz), syaw = on(LEFT, SS, 0, 1.88)
so = r.part("sofa", (sx, 0, sz), (0, syaw, 0), lm=.8, smooth_angle=50, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3, size=[6, 2.6, .8], at_local=[0, 1.4, 1.3]))
SOFA = 1.49
big(so, (0, 0, 0), 0, lambda: smoother(so, lambda: f.sofa(so, (0, 0, 0), 0, SOFA, "sofa_cloth", "walnut", None)))
skin_ = tree_of(so)
so.col = so.bm.loops.layers.float_color.new("Col")
so.bm.normal_update()
for g in so.bm.faces:                   # faded along the top, where the sun gets to it, and dull where people sit and lean
    for l in g.loops:
        c = l.vert.co
        k = .96 + .16 * noise.noise(c * .8) + .10 * noise.noise(c * 2.3 + V((9, 0, 0))) + .10 * max(0, g.normal.y) - .16 * math.exp(-max(0, c.y - .55) / .25)
        sun = max(0, min(1, (c.y - 2.3) / 1.0))
        l[so.col] = (k * (1 + .10 * sun), k * (1 + .22 * sun), k * (1 + .28 * sun), 0)
sm = place((sx, 0, sz), (0, syaw, 0))
sc = lambda size, at, rot=(0, 0, 0): r.collider(size, tuple(sm @ V(at)), (rot[0], rot[1] + syaw, rot[2]))
SEAT, ARM = 2.03, 2.60
sc((SOFA * K, SEAT, 3.0), (0, SEAT / 2, .02))
for s in (-1, 1):
    sc((.86, ARM, 2.9), (s * SOFA / 2 * K, ARM / 2, .06))
sc((SOFA * K, 3.45, .95), (0, 1.72, -1.24))
# Cushions. The one by the far arm is how you get back up on to the tower.
cu1 = r.part("sofa_cushions", (sx, 0, sz), (0, syaw, 0), lm=0, smooth_angle=60, touch=dict(sounds=["cloth_1"], volume=.3))
pad(cu1, place((-2.12, SEAT - .05, .42), (0, 12, 0)), 1.55, 1.50, .46, "fleece", "#9fb8ac", .18, seg=42)
sc((1.2, .32, 1.2), (-2.14, SEAT + .14, .42), (0, 12, 0))
pillow(cu1, place((1.42, SEAT - .06, -.40), (-17, 10, 3)), 1.62, 1.62, .62, "woven", tuple(v * 1.15 for v in rgb("#3f6f78")), seed=3)
pillow(cu1, place((-.20, SEAT - .06, -.34), (-20, -8, -4)), 1.40, 1.40, .56, "woven", tuple(v * 1.3 for v in rgb("#c4943f")), seed=8)
for x, y in ((-.75, 4), (.75, -5)):
    r.spot("seat", tuple(sm @ V((x, SEAT + .03, .75))), (0, syaw + y, 0), name="sofa_seat", text="Sit on the furniture anyway")

# A blanket somebody knitted, over the arm that faces the door.
th = r.part("throw", (sx, 0, sz), (0, syaw, 0), lm=0, smooth_angle=70, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
lies_on = tree_of(so)
over = through([(2.30, SEAT + .075, 0), (2.62, SEAT + .10, 0), (2.80, SEAT + .36, 0), (3.02, ARM + .00, 0), (3.35, ARM + .058, 0), (3.68, ARM + .00, 0), (3.850, ARM - .26, 0), (3.90, 1.75, 0), (3.93, 1.05, 0), (3.97, .82, 0)], 0, 4)[0]
run = [0]
for a, b in zip(over, over[1:]):
    run.append(run[-1] + (b - a).length)


def crest(z):
    """The top of the arm, which climbs into the back."""
    return max(lies_on.ray_cast(V((x, ARM + 1.6, z)), V((0, -1, 0)))[0].y for x in (3.15, 3.35, 3.55))


CREST = [crest(k * .1) - crest(1.0) for k in range(14)]


def drape(u, v):
    """v along it, from the seat over the arm to the hem; u across."""
    s = v * run[-1]
    i = max(1, next((k for k, q in enumerate(run) if q >= s), len(run) - 1))
    q = over[i - 1].lerp(over[i], (s - run[i - 1]) / max(1e-6, run[i] - run[i - 1]))
    fall = max(0, min(1, (s - 2.4) / 1.6))
    z = .17 + 1.06 * u - .05 * fall + .030 * sin(v * 9)       # clear of where the arm begins to climb into the back
    w = .050 * fall * sin(u * 15 + 1.1) + .012 * sin(u * 31 + v * 7)
    y = q.y + (1 - fall) * .012 * sin(u * 8 + v * 11) - .07 * fall * sin(u * 5)
    k = max(0, min(12.99, z * 10))
    on_arm = max(0, min(1, (q.x - 2.62) / .34))
    y += (CREST[int(k)] + (CREST[int(k) + 1] - CREST[int(k)]) * (k % 1)) * on_arm ** 2 * (3 - 2 * on_arm) * (1 - .4 * fall)
    if q.x < 2.70:                       # On the seat it lies as the seat does, down to the piping.
        hit = lies_on.ray_cast(V((q.x, SEAT + .5, z)), V((0, -1, 0)))[0]
        if hit:
            y += (hit.y + .030 + .010 * sin(u * 8 + v * 11) - y) * min(1, (2.70 - q.x) / .14)
    return V((q.x + max(0, w) + .02 * fall, y, z))


STRIPE = [CREAM] * 5 + [TEAL] * 2 + [CREAM] + [OCHRE] + [CREAM] * 3 + [BRICK] + [CREAM] * 2 + [NAVY] * 2 + [CREAM] * 3 + [OCHRE] + [CREAM] + [TEAL] * 2 + [CREAM] * 3
N = len(STRIPE)


def striped(co):
    """Each row of stitches has one colour; what is in between is the next row's."""
    return STRIPE[min(N - 1, int(rows_.find(co)[1] // 15 / ROWS * N))]


ROWS = round(N * 1.6)
rows_ = KDTree(15 * (ROWS + 1))
for j in range(ROWS + 1):
    for i in range(15):
        rows_.insert(drape(i / 14, j / ROWS), j * 15 + i)
rows_.balance()
th.sheet(lambda u, v: drape(u, v), 14, ROWS, "knit", thick=.034, uv_scale=(1.06 / .34, run[-1] / .34), colour=striped, soft_to=80)
rim_ = [drape(0, v / 34) for v in range(34)] + [drape(u / 14, 1) for u in range(14)] + [drape(1, 1 - v / 34) for v in range(34)] + [drape(1 - u / 14, 0) for u in range(15)]
th.tube([q + V((0, .006, 0)) for q in rim_], .019, "yarn", 6, _smooth=True, colour=CREAM)
for k in range(17):
    a = drape((k + .5) / 17, 1) + V((.017, 0, 0))
    long = rng.uniform(.20, .26)
    th.lathe([(.010, 0), (.040, -.02), (.030, -.055), (.042, -.10), (.050, -long)][::-1], a + V((0, .016, 0)), "yarn", 8, (rng.uniform(-6, 6), 0, rng.uniform(0, 7)), colour=CREAM)

# The other end of each arm is where the cat sharpens itself. It was a good sofa.
arm = r.part("scratches", (sx, 0, sz), (0, syaw, 0), lm=0, loose=True)
RUST = (.40, .128, .062)                 # as the cloth is, for what lies against it
AX, AZ = SOFA / 2 * K, 1.02
spots = []


def track(lie, x, y, long, seed, wide=.0048):
    """Four claws at once, and the thread that each has lifted."""
    own = random.Random(seed)
    for i in range(4):
        u, lean, far = x + (i - 1.5) * .055, own.uniform(-.04, .05), long * own.uniform(.72, 1)
        line = [lie(u + lean * t + .007 * sin(t * 6 + i), y - far * t)[0] for t in (0, .12, .3, .5, .7, .88, 1)]
        arm.tube(line, [wide * k for k in (.3, .8, 1, .9, 1, .8, .3)], "backing", 4, colour=mix("#d9a07c", "#f0dcc0", own.random()), _smooth=True)
        q, out = lie(u + lean, y - far)
        spots.append((q, out + V((0, -.8, 0)), own.uniform(.05, .13), .0062, own.uniform(-3, 3), out, "#e9d0b0"))


def near(s, deg=0, y0=0):
    """The end of an arm, from its middle outwards: s says which arm."""
    at = round_(skin_, s * AX, AZ, s * deg, y0, .60, .004)
    return lambda x, y: at(s * x, y)



# The one beside the tower has had the worst of it: through the cloth, through the lining, and into what it is stuffed with.
lie = near(-1, 9, 1.52)
rim_ = bald(arm, lie, .38, 1.12, 12, "#dccaa4", tuple(v * 1.5 for v in RUST), rows=16, across=8)
rip = near(-1, 9, 1.62)
tear = bald(arm, lambda x, y: (lambda q, out: (q + out * .005, out))(*rip(x + .02 * sin(y * 9), y)), .15, .62, 4, "#6d5a42", "#c9b48c", "thread", rows=8, across=4)
down = []
for x, y, s in ((0, .29, .034), (.012, .22, .050), (-.030, .14, .062), (.028, .075, .066), (-.018, -.01, .074), (.032, -.085, .060), (-.026, -.15, .056), (.012, -.235, .044)):      # it is coming out
    q, out = rip(x, y)
    arm.ball(s, q - out * s * .42, "fleece", (1.45, 1.75, 1.05), 10, (0, 0, mess.uniform(-25, 25)), rough=.42, colour=WADDING, soft_to=120)
    for i in range(20):
        d = (out + V([mess.uniform(-1, 1) for _ in range(3)])).normalized()
        a = q + V((d.x * 1.35, d.y * 1.6, d.z)) * s * .90 - out * s * .42
        if i % 9:
            down.append((a, d + V([mess.uniform(-.7, .7) for _ in range(3)]), mess.uniform(.025, .055), .012, d))
        else:
            spots.append((a, d + V((0, -.5, 0)), mess.uniform(.06, .15), .0070, mess.uniform(-3, 3), out, WADDING))
nap(arm, down, "fleece", WADDING)
for i, (x, y) in enumerate(tear):         # tongues of cloth along the edge of the hole
    if i % 2:
        q, out = rip(x * 1.15, y * 1.05)
        spots.append((q, out * .8 + (q - rip(0, y)[0]).normalized() * .9, mess.uniform(.06, .12), .034, mess.uniform(.8, 2.2), out, tuple(v * mess.uniform(.55, .9) for v in RUST)))
for i in range(125):
    x, y = mess.gauss(0, .125), mess.gauss(0, .33)
    if abs(y) < .74:
        q, out = lie(x, y)
        spots.append((q, out * mess.uniform(.1, .6) + V((mess.uniform(-1, 1), mess.uniform(-.9, .35), mess.uniform(-1, 1))), mess.uniform(.07, .26), mess.uniform(.0040, .0072), mess.uniform(1.5, 4.6) * mess.choice((-1, 1)), out, mix((.42, .17, .09), "#f7ead2", mess.random() ** .6)))
track(near(-1, 0, 1.55), -.33, .55, .70, 1)
track(near(-1, 60, 1.55), .05, .42, .62, 2)
track(near(-1, 60, 1.40), .34, .30, .48, 3)
# On the other it has only been thought about.
lie = near(1, 0, 1.55)
track(lie, .02, .52, .74, 5)
track(lie, .20, .22, .46, 6)
for i in range(38):
    q, out = lie(mess.gauss(.04, .15), mess.gauss(-.05, .26))
    spots.append((q, out * .5 + V((mess.uniform(-1, 1), mess.uniform(-.9, .3), mess.uniform(-1, 1))), mess.uniform(.05, .14), .0050, mess.uniform(-3.5, 3.5), out, mix("#c98059", "#f3e4cf", mess.random())))
wisps(arm, spots, n=6)


def stitched(points, long=.036, gap=.030, colour=(.62, .27, .15)):
    """A seam, with every stitch of it."""
    run, step = 0, long + gap
    for a, b in zip(points, points[1:]):
        far = (b - a).length
        if far > .4:
            continue
        while run + long < far:
            arm.tube([a.lerp(b, run / far), a.lerp(b, (run + long) / far)], .0052, "thread", 3, caps=False, colour=colour)
            run += step
        run = max(0, run - far)


def from_front(xs, y, off=.004):
    out = []
    for x in xs:
        hit, *_ = skin_.ray_cast(V((x, y(x) if callable(y) else y, 4)), V((0, 0, -1)))
        if hit is not None:
            out.append(hit + V((0, 0, off)))
    return out


for y in (.700, .765):                    # along the bottom rail, twice
    stitched(from_front([-3.0 + .12 * k for k in range(51)], y))
for x, z, wide in ((-.55, .35, .26), (1.05, .95, .24), (2.2, .4, .2)):
    hit, n_, *_ = skin_.ray_cast(V((x, 3.2, z)), V((0, -1, 0)))
    moult(arm, hit + V((0, .004, 0)), (0, 1, 0), wide, 8, ("#c79d80", "#b98b70"))

# Under it, where everything goes. There was black cloth across the bottom, and somebody has been up inside.
under = r.part("under_sofa", (sx, 0, sz), (0, syaw, 0), lm=.3)
rail = skin_.ray_cast(V((.3, .1, 1.32)), V((0, 1, 0)))[0].y
sag = lambda u, v: V(((u - .5) * 6.3, rail - .007 - .060 * abs(sin(math.pi * u * 2)) ** 1.5 * sin(math.pi * v) + .010 * (sin(u * 40) - 1) * sin(math.pi * v), -1.25 + 2.55 * v))
under.sheet(lambda u, v: sag(1 - u, v), 20, 5, "backing", colour="#3a3633")
lost = r.part("lost_things", (sx, 0, sz), (0, syaw, 0), lm=0, loose=True, touch=dict(sounds=["tink_1", "rustle_0"], volume=.35))
for x, z, s in ((-1.3, 1.15, .13), (.6, .95, .17), (1.9, 1.25, .11), (-2.5, .75, .15), (-.35, .15, .20)):   # what lives there
    dust(lost, (x, 0, z), s * 1.5, round(s * 100))
wisps(lost, [((-.9 + mess.gauss(0, .35), .530, 1.18), (mess.uniform(-.3, .3), -1, mess.uniform(-.2, .3)), mess.uniform(.08, .30), .034, mess.uniform(-1.6, 1.6), (0, 0, 1), "#2f2c2a") for _ in range(9)])
lost.lathe([(.125 + .017 * cos(t), .017 + .017 * sin(t)) for t in (tau * j / 8 for j in range(9))], (.05, 0, 1.45), "yarn", 28, caps=False, colour="#26303a", scale=(1.15, 1, .85))
# A ping-pong ball, a pen, the ring off a milk bottle, a coin, and the piece that the jigsaw was short of.
lost.ball(.090, (1.25, .090, 1.05), "plastic", seg=20, colour="#f3ead8")
pen = place((-.62, .034, 1.28), (0, 63, 0))
into(lost, pen, lambda: lost.lathe([(.004, -.33), (.012, -.31), (.030, -.24), (.034, -.22), (.034, .26), (.030, .275), (0, .277)], (0, 0, 0), "plastic", 12, (90, 0, 0), colour="#c4943f"))
into(lost, pen, lambda: lost.lathe([(.0365, .02), (.0385, .03), (.0385, .30), (.030, .318), (0, .32)], (0, 0, 0), "plastic", 12, (90, 0, 0), caps=False, colour="#1f3f5c"))
into(lost, pen, lambda: lost.box((.018, .010, .22), (0, .044, .185), "plastic", bevel=.003, colour="#1f3f5c"))
lost.lathe([(.082, 0), (.092, .004), (.092, .040), (.084, .046), (.078, .040), (.078, .004)], (2.62, .001, 1.18), "plastic", 26, caps=False, colour="#2f5d73")
lost.lathe([(0, 0), (.098, 0), (.104, .004), (.104, .012), (.098, .016), (.086, .0125), (0, .0125)], (-1.95, .001, 1.32), "brass_dull", 28)
knob = lambda x, y, turn, out: [(x + cos(turn) * a - sin(turn) * b, y + sin(turn) * a + cos(turn) * b) for a, b in ((0, -.018), (.018 * out, -.022), (.036 * out, -.034), (.062 * out, -.022), (.070 * out, 0), (.062 * out, .022), (.036 * out, .034), (.018 * out, .022), (0, .018))]
piece = [(-.12, -.10), *knob(0, -.10, -math.pi / 2, 1), (.12, -.10), *knob(.12, 0, 0, -1), (.12, .10), *knob(0, .10, math.pi / 2, 1), (-.12, .10), *knob(-.12, 0, math.pi, -1)]
lost.prism(piece, .020, (.95, .001, 1.50), "kraft", (0, 31, 0), bevel=.002)
lost.mesh([tuple(place((.95, .0245, 1.50), (0, 31, 0)) @ V((a * .97, 0, b * .97))) for a, b in piece], [tuple(range(len(piece)))[::-1]], "plastic", closed=False, colour="#5f9aa3")
for k in range(5):
    lost.ball(.026, (-2.2 + .9 * k + mess.uniform(-.3, .3), .018, 1.2 + mess.uniform(-.3, .25)), "biscuit", (1.2, .7, 1), 8, (0, 40 * k, 0), rough=.3, colour="#a8683a")

# -- the box. It is a very good box ----------------------------------------------------------------------------------------
XB, ZB, YB = 3.35, 3.45, 24.0
xm = place((XB, RT + .004, ZB), (0, YB, 0))
box_ash = f.ash(r, tuple(xm @ V((0, .001, 0))), 1.0, 9, wood=False)
bx = r.part("cardboard_box", (XB, RT + .004, ZB), (0, YB, 0), solid=True, lm=0, loose=True, smooth_angle=30, touch=dict(sounds=["thud_0", "CatTower/scratch_1"], volume=.25),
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
pad(bb, place((.02, .036, .06), (0, -5, 0)), 1.84, 1.34, .19, "fleece", "#8fb0ab", .20, seg=40)
r.spot("seat", tuple(xm @ V((0, .13, .10))), (0, YB + 180, 0), name="box_seat", text="If I fits")
# The piece that came out of it.
bit = r.part("bitten_off", tuple(xm @ V((-.45, 0, -1.25))), (0, 60, 0), lm=.4)
card(bit, place((0, .034, 0), (90, 0, 0)), [(-.36, -.02), (-.33, -.16), (-.22, -.13), (-.05, -.21), (.12, -.15), (.34, -.19), (.37, .02), (.31, .17), (.10, .13), (-.08, .19), (-.27, .14)])

# -- a bed, with a brass tag that has no name on it --------------------------------------------------------------------------
BEDX, BEDZ, BEDY = 3.35, 6.35, 205.0       # the low side is where BEDY points
bed = r.part("cat_bed", (BEDX, RT, BEDZ), (0, BEDY, 0), lm=0, smooth_angle=80, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3))
prof = [(.98, .0), (1.105, .040), (1.170, .115), (1.195, .225), (1.185, .340), (1.140, .445), (1.060, .525), (.955, .556), (.840, .525), (.750, .415), (.72, .24), (.750, .09)]
GORES, tight = 8, (0, .020, .050, .100, .170, .270)    # eight lengths of plush, sewn to each other, and closer points by the seams


def bolster(a, k, out=0):
    """The round of it: at the angle a, and k of the way along the profile. Each seam pulls it in, and it folds towards that."""
    half = math.pi / GORES
    off = abs((a % (2 * half)) - half)         # how far from the nearest seam
    x, y = prof[k]
    dx, dy = x - .955, y - .27
    pull = 1 - .125 * math.exp(-(off / .034) ** 2) - .035 * math.exp(-(off / .13) ** 2)
    fold = .016 * math.exp(-(off / .15) ** 2) * sin(k * 2.2 + 5 * noise.noise(V((round(a / half), 0, k * .4)))) * min(1, off * 25)
    pull += fold / .25 + out / .27
    return V((sin(a) * (.955 + dx * pull), max(0, .27 + dy * pull), cos(a) * (.955 + dx * pull)))


turns = [math.pi / GORES * (2 * g + 1) + s * q for g in range(GORES) for s, q in [(1, q) for q in tight] + [(1, math.pi / GORES)] + [(-1, q - 2 * math.pi / GORES) for q in tight[:0:-1]]]
bed.sheet(lambda u, v: bolster(turns[round(u * len(turns)) % len(turns)], 11 - round(v * 11)), len(turns), 11, "fleece", colour="#5f8791")
for g in range(GORES):                          # the cord in each seam
    bed.tube([bolster(math.pi / GORES * (2 * g + 1), k, .010) for k in range(1, len(prof) - 2)], .0085, "yarn", 3, caps=False, _smooth=True, colour="#d9c9a4")


def dip(co):
    a, q = math.atan2(co.x, co.z), math.hypot(co.x, co.z)
    low = 1 - .52 * math.exp(-(a / .52) ** 2) * min(1, max(0, (q - .70) / .15))
    tuck = 1 + .014 * noise.noise(V((sin(a) * 2, cos(a) * 2, co.y * 3)))
    return co.x * tuck, co.y * low * (1 + .035 * sin(a * 3 + 1)), co.z * tuck


bed.bend(dip)
tufts = [V((sin(tau * k / 5) * .36, 0, cos(tau * k / 5) * .36)) for k in range(5)]


def down(x, z):
    """The cushion in it: stuffed full, and pulled in where it is buttoned through, with a crease from each button to the next."""
    c, q = V((x, 0, z)), math.hypot(x, z)
    y = .205 * max(0, 1 - (q / .82) ** 5) ** .5 + .012 * noise.noise(V((x * 2.4, z * 2.4, 3)))
    near = min((c - t).length for t in tufts)
    crease = 9.0
    for i, t in enumerate(tufts):
        e = tufts[(i + 1) % 5] - t
        crease = min(crease, (c - t - e * max(0, min(1, (c - t).dot(e) / e.dot(e)))).length, (c - t - t * max(0, min(.9, (c - t).dot(t) / t.dot(t)))).length)
    return y - .066 * math.exp(-(near / .085) ** 1.6) - .024 * math.exp(-(crease / .045) ** 2)


reach_ = (.10, .20, .28, .325, .36, .395, .44, .52, .63, .78)
pts = [V((sin(tau * i / 40) * q, down(sin(tau * i / 40) * q, cos(tau * i / 40) * q), cos(tau * i / 40) * q)) for q in reach_ for i in range(40)] + [V((0, down(0, 0), 0))]
toned(bed, pts, hoops(len(reach_), 40, (True, False)), "fleece", [mix("#cdbd9c", "#efe4cc", max(0, min(1, (q.y - .09) / .10))) for q in pts], 90, up=(0, 1, 0))
for t in tufts:
    bed.lathe([(.034, -.006), (.031, .006), (.018, .011), (0, .0115)], (t.x, down(t.x, t.z) + .002, t.z), "buckram", 12, caps=False, colour="#5f8791")
tape = through([(0, .250, 1.00), (0, .283, 1.10), (0, .288, 1.205), (0, .279, 1.246), (0, .262, 1.250), (0, .249, 1.222), (0, .232, 1.16), (0, .195, 1.09)], 0, 2)[0]
bed.sheet(lambda u, v: tape[round(v * (len(tape) - 1))] + V(((u - .5) * .030, 0, 0)), 1, len(tape) - 1, "woven", thick=.0035, colour="#c4943f")
tg = r.part("bed_tag", tuple(place((BEDX, RT, BEDZ), (0, BEDY, 0)) @ V((.0, .262, 1.235))), (0, BEDY, 0), swing=dict(sounds=["metal_2"], volume=.25, stiffness=40, damping=1.0, push=40, limit=30), loose=True, turned=True, finest=.008)
# A split ring, twice round and pried apart by whoever put the tag on; a small one through that; and the tag.
tg.tube([(sin(t) * .022, -.016 + cos(t) * .022, .0052 * (t / tau - 1) + (.0035 * max(0, 1 - t / .5) if t < .5 else 0)) for t in (tau * k / 14 for k in range(23))], .0030, "brass_dull", 5, _smooth=True, ends="round")
tg.tube([(0, -.048 + cos(t) * .0160, sin(t) * .0160) for t in (tau * k / 12 for k in range(13))], .0026, "brass_dull", 5, _smooth=True)
tg.tube([(sin(t) * .0115, -.0680 + cos(t) * .0115, 0) for t in (tau * k / 14 for k in range(15))], .0045, "brass", 6, _smooth=True)
tg.lathe([(.071, -.0030), (.0735, -.0062), (.079, -.0072), (.084, -.0045), (.084, .0045), (.079, .0072), (.0735, .0062), (.071, .0030)], (0, -.160, 0), "brass", 36, (90, 0, 0), caps=False)
worn_ = lambda co: mix("#a89468", "#ffffff", max(0, min(1, .55 + 1.5 * noise.noise(V((co.x * 22 + co.y * 14, co.y * 9, co.z * 90))) - 5 * max(0, math.hypot(co.x, co.y + .160) - .055))))
for s in (1, -1):                                # both of its faces, rubbed bright where a name would be
    tg.lathe([(.0728, .0031), (.050, .0033), (.025, .0034), (0, .0034)], (0, -.160, 0), "brass", 20, (90 * s, 0, 0), caps=False, colour=worn_)
for x, y, w, t in ((0, -.016, .021, 1), (-.027, .012, .0095, 1.3), (-.010, .025, .0100, 1.35), (.010, .025, .0100, 1.35), (.027, .012, .0095, 1.3)):
    tg.ball(w, (x, -.160 + y, .0032), "brass", (1, .85 * t, .0030 / w), 12 if w > .02 else 8)       # a paw, struck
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
    # The leaves: hollow along the front, as the back is round, and the two boards stand out over them.
    leaf, d2, h2 = own.choice(("#f0e6cc", "#e8dab8", "#f4eddb")), (deep - .05) / 2, (thick - 2 * B + .004) / 2
    sunk = min(.040, thick * .16)
    hollow = [(d2 - .018 - sunk * (1 - (k / 3) ** 2), thick / 2 + h2 * k / 3) for k in range(-3, 4)]
    into(p, m, lambda: p.sweep([(-d2 - .018, thick / 2 + h2), (-d2 - .018, thick / 2 - h2)] + hollow, [(-long / 2 + .035, 0, 0), (long / 2 - .035, 0, 0)], "page_edge", colour=leaf))
    n, hump = 8, min(.075, thick * .32)
    for s in (-1, 1):                     # a headband, sewn on at each end of the back
        into(p, m, lambda s=s: p.tube([(s * (long / 2 - .030), thick / 2 + h2 * .92 * k / 3, -deep / 2 + .040 - hump * .8 * (1 - (k / 3) ** 2)) for k in range(-3, 4)], .010, "yarn", 5, colour=mix(colour, "#f0dca8", .72)))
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
case = r.part("bookcase", (bxx, 0, bzz), (0, byaw, 0), lm=.8, touch=dict(sounds=["book_0", "book_1", "wood_2"], volume=.4))
big(case, (0, 0, 0), 0, lambda: f.bookcase(case, (0, 0, 0), (1.02, CASE, .27), "walnut", "buckram", random.Random(12), 0, shelves=1, full=1), uv=1.5)
CT = (CASE + .0175) * K
r.collider((1.08 * K, CT, .31 * K), (bxx, CT / 2, bzz), (0, byaw, 0))
st = r.part("steps", lm=.6, touch=dict(sounds=["wood_0", "wood_1"], volume=.4, size=[3.1, 2.08, 6], at_local=[5.26, 1.02, 4.16]))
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
                  shatter=dict(of=of, broken=bits, open=True, count=count, mends=600, blow=3.2), loose=True, smooth_angle=50, **kw)


edge_ = lambda x, back=.23: wm @ V((x, SILL + .008, DEEP + OUT - back))
# A glass of water, a third of it left.
g = [(.150, .0), (.158, .012), (.170, .30), (.176, .47)]
BANDS = ((.374, .404, "#2f6f7c"), (.350, .360, "#c98f3a"))          # enamelled on, so that it can be seen that there is a glass


def slivers(p):
    """The bands have gone with the rest."""
    own = random.Random(5)
    for k in range(7):
        a, q, c = k * 2.4 + .7, .12 + .062 * k, own.uniform(0, 360)
        lo, hi, tint = BANDS[k % 3 == 2]
        w, h = own.uniform(.030, .060), (hi - lo) / 2
        p.prism([(-w, -h), (w * .8, -h), (w, h), (-w * .7, h)], .005, (cos(a) * q, .019, sin(a) * q), "china", (0, c, 0), bevel=0, colour=tint)


bits = broken("tumbler_bits", wm @ V((1.12, 0, 1.9)), "tumbler", "#ffffff", 21, .50, g, 15, slivers)
t = push("glass_of_water", edge_(1.12), "Somebody's water", "glass", bits, .3, sounds=("glass_0", "glass_1"))
t.lathe([(0, .006), (.120, .005), (.132, .0), (.146, .0), (.155, .006), (.158, .016), (.170, .30), (.1755, .462), (.1755, .470), (.1715, .4745), (.1670, .470), (.1655, .462), (.157, .28), (.146, .066), (.134, .052), (0, .046)], (0, 0, 0), "tumbler", 36)
t.lathe([(0, .058), (.130, .062), (.142, .074), (.1500, .172), (.1530, .178), (.1480, .1745), (0, .1740)], (0, 0, 0), "still_water", 36)       # and it climbs the glass a little
wall_ = lambda y: .170 + (.0055 * (y - .30) / .162 if y > .30 else .012 * (y - .30) / .284)
for lo, hi, tint in (*BANDS, (.020, .030, "#6d9da3")):       # and the thick of the foot, which is where glass is green
    ring_ = [(wall_(lo) - .0008, lo), (wall_(lo) + .0014, lo + .002), (wall_(hi) + .0014, hi - .002), (wall_(hi) - .0008, hi)]
    t.lathe(ring_, (0, 0, 0), "china", 36, caps=False, colour=tint)
    t.lathe([(q - .0018, y) for q, y in (ring_[-1], ring_[0])], (0, 0, 0), "china", 36, caps=False, colour=tint)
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
va = push("vase", edge_(2.62, .33), "The good vase", "china", bits, .7, sounds=("china_0", "china_1"))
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
po = push("cat_grass", edge_(4.18, .36), "Cat grass", "china", bits, .9, sounds=("china_1",))
po.lathe([(0, 0)] + pot_ + [(.300, .478), (.282, .470), (.272, .40), (0, .40)], (0, 0, 0), "terracotta", 32)
po.lathe([(.268, .418), (.20, .43), (0, .436)], (0, 0, 0), "soil", 20, caps=False, wobble=.05)
turf(po)

on_case = lambda x, z: place((bxx, 0, bzz), (0, byaw, 0)) @ V((x, CT + .001, z))
# A mug, with a cat's opinion of tea in it: a hair.
bits = broken("mug_bits", on_case(-.62, 1.25), "china", "#d9b45c", 24, .44, [(.15, .01), (.172, .05), (.18, .40)], 11,
              lambda p: p.lathe([(.42, 0), (.30, .006), (0, .008)], (.1, .001, .05), "soil", 18, caps=False, wobble=.35))
mu = push("mug", on_case(-.62, .47), "Cold tea", "china", bits, .4, 25, sounds=("mug_0", "china_1"))
MR, MH_ = .181, .414
GLAZE, IRON = "#d9b45c", "#7d5029"


def dipped(co):
    """The glaze: thin on whatever stands out, so that the clay comes through at the lip and on the rings of the throwing;
    and what the tea left on the inside, down to where it is now."""
    y, q = co.y / MH_, math.hypot(co.x, co.z) / MR
    run = noise.noise(V((co.x * 14, co.y * 5, co.z * 14)))
    if q < .925 and y < .97:
        return mix("#e3c98a", "#6b4020", max(0, min(1, 1.15 - (y - .805) / .075 + .5 * run)))
    c = mix(GLAZE, "#f0dca0", max(0, min(1, (.17 - y) * 9)))                      # it ran down and stopped there, thick
    c = mix(c, "#b98440", max(0, min(.6, (q - (.955 + .045 * min(1, y))) * 95 + .25 * run)))
    return mix(c, IRON, max(0, min(.9, (y - .965) / .03 + .4 * run)) if y > .95 else 0)


mu.lathe([(0, .011), (MR * .66, .011), (MR * .70, .001), (MR * .72, 0), (MR * .80, 0), (MR * .86, .012), (MR * .915, .030)], (0, 0, 0), "terracotta", 34, caps=False, colour="#e8d3b8")
n_ = len(mu.bm.verts)
mu.lathe([(MR * a, MH_ * b) for a, b in ((.885, .050), (.918, .056), (.945, .100), (.974, .18), (.966, .27), (.985, .36), (.976, .455), (.995, .55), (.985, .65), (1.001, .75), (.992, .86), (1.004, .955), (.994, .990), (.967, 1), (.932, .990), (.912, .95), (.904, .83), (.900, .77))],
         (0, 0, 0), "china", 34, caps=False, colour=dipped)
mu.bm.verts.ensure_lookup_table()
for v in mu.bm.verts[n_:]:                     # held by the foot and put in the glaze upside down: the edge of that is not level
    if v.co.y < MH_ * .06:
        v.co.y += .007 * noise.noise(V((v.co.x * 11, 0, v.co.z * 11))) + .002
scum = lambda co: mix("#4b230f", "#8a5a34", max(0, min(1, (math.hypot(co.x, co.z) / MR - .80) * 9 + .9 * noise.noise(V((co.x * 13, 2, co.z * 13))))))
mu.lathe([(MR * .906, MH_ * .812), (MR * .885, MH_ * .797), (MR * .82, MH_ * .792), (MR * .45, MH_ * .791), (0, MH_ * .791)], (0, 0, 0), "china", 26, caps=False, colour=scum)
mu.curve([(-.09, MH_ * .793, .02), (-.03, MH_ * .795, .06), (.04, MH_ * .793, .045), (.075, MH_ * .796, -.02), (.05, MH_ * .793, -.07)], .0011, "thread", 3, steps=3, colour="#c98a48")
hd_ = lambda k, y: V((sin(math.radians(40)) * MR * k, MH_ * y, cos(math.radians(40)) * MR * k))
line = through([hd_(.945, .812), hd_(1.22, .855), hd_(1.52, .815), hd_(1.70, .67), hd_(1.70, .48), hd_(1.53, .32), hd_(1.27, .215), hd_(.935, .165)], 0, 3)[0]
strap(mu, line, lambda t: (.0275 + .010 * abs(2 * t - 1) ** 4 - .004 * sin(math.pi * t), .0125 + .013 * abs(2 * t - 1) ** 6), (cos(math.radians(40)), 0, -sin(math.radians(40))), "china", 10, groove=.0035,
      colour=lambda co: mix("#b98440", GLAZE, max(0, min(1, .62 + 1.2 * noise.noise(co * 17)))))
drop = [V((sin(math.radians(a)) * MR * q, MH_ * y, cos(math.radians(a)) * MR * q)) for a, q, y in ((196, .985, 1.0), (196, 1.003, .95), (197, 1.000, .80), (195.5, .990, .64), (196, .987, .52))]
mu.tube(drop, [.0042, .0036, .0028, .0030, .0056], "china", 6, ends="round", _smooth=True, colour="#6b4020")   # somebody drank from this side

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
lucky(push("lucky_cat", on_case(.36, .44), "The other cat", "china", bits, .6, byaw - 16, sounds=("china_0", "china_1")))

# A candle in a jar, and the match it was lit with, which is still going.
cj = on_case(-1.22, -.34)
jar = r.part("candle_jar", tuple(cj), lm=0, loose=True, touch=dict(sounds=["glass_1"], volume=.3))
jar.lathe([(0, 0), (.165, 0), (.180, .014), (.186, .10), (.186, .392), (.1885, .400), (.1865, .409), (.180, .412), (.1735, .408), (.172, .398), (.172, .03), (0, .024)], (0, 0, 0), "tumbler", 36)
jar.lathe([(.1705, .028), (.1705, .244), (.1685, .247), (.162, .236), (.135, .227), (.07, .217), (0, .214)], (0, 0, 0), "china", 36, caps=False, soft_to=60,
          colour=lambda co: mix("#efe2c4", "#c9a56a", max(0, 1 - (co.x ** 2 + co.z ** 2) / .0030) * .7))        # clearer where it was melted last
jar.curve([(0, .212, 0), (.004, .245, .002), (.012, .272, .003)], .0075, "ink", 7, steps=3)
r.spot("flame", (cj.x + .012, cj.y + .262, cj.z), name="candle", size=[.07, .17, .07], relights=60, light=dict(colour="#ffb55e", power=1.0, reach=3.4, bulb=.06))
mq = on_case(-.22, -.26)
turn_ = place(tuple(on_case(-.22, -.26)), (0, byaw + 62, 0))      # the way the match lies across its saucer


def stoneware(co):
    """Thrown, dipped, and worn to the clay along the edge; grey in the middle, where matches were put out for years."""
    q, l = math.hypot(co.x, co.z), turn_.to_3x3().inverted() @ co
    run = noise.noise(V((co.x * 15, 1, co.z * 15)))
    c = mix("#5f8791", "#86a6a6", max(0, min(1, (q - .118) * 9 + .5 * run)))
    c = mix(c, "#a07a52", max(0, min(1, (q - .2125) * 160 + .5 * run)))
    soot = math.exp(-((l.x - .085) ** 2 + (l.z - .010) ** 2) / .0022) + .7 * math.exp(-((l.x + .02) ** 2 * .35 + (l.z + .060) ** 2) / .0007)
    return mix(c, "#1d1a18", max(0, min(.9, soot * (1 + .9 * run))))


def spent(p, m, long, burnt, bend, seed, n=13):
    """A match of aspen, split and not sawn, burnt from its head to x=burnt: the stick shrinks there, cracks across and curls."""
    own, rows = random.Random(seed), []
    xs = [-long / 2, -long / 2 + .003] + [-long / 2 + .003 + (burnt + long / 2 - .003) * k / 4 for k in range(1, 5)]
    xs += [burnt + (long / 2 - .012 - burnt) * k / (n - 6) for k in range(1, n - 5)]
    for i, x in enumerate(xs):
        gone = max(0, min(1, (x - burnt) / .05))
        a = .0105 * (.80 if not i else 1 - gone * (.16 + .20 * (i % 2)))
        lean = V((0, own.uniform(-1, 1) * .0022 * gone + bend * max(0, x - burnt + .03) ** 2, own.uniform(-1, 1) * .0025 * gone))
        rows.append([V((x + own.uniform(-.004, .004) * gone, a * u * (1 + own.uniform(-.16, .10) * gone), a * w * (1 + own.uniform(-.16, .10) * gone))) + lean
                     for u, w in ((1, .74), (.74, 1), (-.74, 1), (-1, .74), (-1, -.74), (-.74, -1), (.74, -1), (1, -.74))])

    def tone(co):
        x = (m.inverted() @ co).x - burnt + .010 * noise.noise(co * 60)
        if x < 0:
            return mix("#f0d9ac", mix("#b9793c", "#4a2714", max(0, min(1, (x + .022) / .018))), max(0, min(1, (x + .060) / .038)) ** 1.5)
        return mix("#15110f", "#7d756c", max(0, min(.8, (x - .035) * 8)) * max(0, min(1, .35 + 1.8 * noise.noise(co * 75))))
    shut(p, [[m @ q for q in row] for row in rows], "plank", soft_to=0, colour=tone, uv_all=lambda co: ((m.inverted() @ co).x * 3, (co.z + co.y) * 8))


sc = r.part("saucer", tuple(on_case(-.22, -.26)), lm=0, loose=True)
sc.lathe([(.095, .004), (.099, 0), (.111, 0), (.117, .006), (.170, .019), (.213, .038), (.2225, .0455), (.2175, .0497), (.207, .0465), (.165, .0290), (.138, .0195), (.122, .0158), (.108, .0166), (.055, .0162), (0, .0166)], (0, 0, 0), "china", 34, caps=False, colour=stoneware)
spent(sc, place((0, 0, 0), (0, byaw + 62, 0)) @ place((-.030, .0255, -.062), (0, 24, 0)), .21, -.045, -1.1, 5, 11)      # the one before
mq = turn_ @ V((-.10, .0478, 0))                          # its cold end over the edge, the other on the bottom of the saucer
ma = r.part("match", tuple(mq), (0, byaw + 62, -6.5), turned=True, loose=True, grab=dict(name="A match, still going", mass=.05, tags_out=["Fire", "Hot"], tip=[.20, .002, 0], radius=.05, sounds=["wood_3"], volume=.12, home_after=60))
spent(ma, Matrix(), .42, .085, .55, 77)
hot = (.199, .0065, 0)                                       # a crust, with what still glows showing where that has cracked
ma.ball(.0158, hot, "ember", (1.3, 1, 1), 12)
ma.ball(.0172, hot, "char", (1.32, 1, 1), 16, (0, 40, 0), rough=.42)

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
b1.lathe([(.262, .150), (.18, .185), (.08, .200), (0, .203)], (0, 0, 0), "biscuit", 24, caps=False, colour="#a8703f")
own = random.Random(4)


def pressed(corners, n):
    """An outline through those corners with nothing sharp about it, as n points at equal distances."""
    line = through([(a, b, 0) for a, b in [*corners, corners[0]]], 0, 6)[0]
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)
    out, k = [], 0
    for i in range(n):
        far = run[-1] * i / n
        while run[k + 1] < far:
            k += 1
        out.append(line[k].lerp(line[k + 1], (far - run[k]) / (run[k + 1] - run[k])))
    return [(q.x, q.y) for q in out]


FISH = [(-.047, .0), (-.032, .017), (-.006, .022), (.013, .016), (.024, .0120), (.036, .0150), (.047, .0185), (.0440, .0), (.047, -.0185), (.036, -.0150), (.024, -.0120), (.013, -.016), (-.006, -.022), (-.032, -.017)]
CROSS = [(c * a - s * b, s * a + c * b) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)) for a, b in ((.0365, -.0095), (.0365, .0095), (.0125, .0125))]


def kibble(p, at, kind, rot, k=1.0, fine=False):
    """Pushed through a hole in a steel plate, cut off by a knife, and puffed: it swells round the middle, where it has a
    brown skin, and is pale and full of pores where it was cut. fine: one that people hold in front of their nose."""
    c, turn = mix("#e6a866", "#bd7c44", own.random()), place(at, rot, k)
    if kind:                                # a fish; or a cross, which nobody likes
        c = mix(c, "#e07a4c" if kind == 1 else "#a3a85a", .35)
        row = pressed(FISH if kind == 1 else CROSS, 30 if fine else 11 + kind)
        ways = [(.32, -1), (.60, -1), (.80, -.96), (.93, -.74), (1, -.28), (1, .28), (.93, .74), (.80, .96), (.60, 1), (.32, 1)] if fine else [(.74, -.95), (.98, -.45), (.98, .45), (.74, .95)]
    else:                                   # a ring
        row = [(.046 * cos(tau * i / 28), .046 * sin(tau * i / 28)) for i in range(28)] if fine else [(.046 * cos(tau * i / 10), .046 * sin(tau * i / 10)) for i in range(10)]
        ways = [(.36, -.30), (.42, -.78), (.56, -1), (.74, -1), (.91, -.76), (1, -.26), (1, .30), (.91, .78), (.74, 1), (.56, 1), (.42, .78), (.36, .30)] if fine else [(.38, 0), (.62, -1), (.92, -.6), (.96, .5), (.62, 1)]
    n, pts, tones, lump = len(row), [], [], own.uniform(0, 90)
    for w, y in ways:
        for i, (a, b) in enumerate(row):
            q = V((a * w, y * .0125, b * w))
            d = noise.noise(V((a * w * 42 + lump, y * 1.4, b * w * 42)))
            pore = fine and abs(y) > .7 and w < .95 and own.random() < .16
            q *= 1 + (.07 if fine else .10) * d
            q.y *= .82 if pore else 1 + .10 * noise.noise(V((a * w * 95, lump, b * w * 95)))
            skin_ = max(0, min(1, (1 - abs(y)) * 1.25)) if fine else 1 - abs(y)
            pts.append(turn @ q)
            tones.append(mix(mix(mix(c, "#ffe0ac", .45), mix(c, "#7c4722", .40), max(0, min(1, skin_ + .45 * d))), "#8a5228", .75 if pore else 0))
    if kind:
        for y in (-1, 1):
            pts.append(turn @ V((0, y * .0128, 0)))
            tones.append(mix(c, "#ffe0ac", .45))
    toned(p, pts, hoops(len(ways), n, closed=not kind), "biscuit", tones, 180)


for i in range(36):
    a, q = i * 2.4, .230 * math.sqrt((i + .5) / 36)
    kibble(b1, (cos(a) * q, .212 - .85 * q * q + own.uniform(-.004, .014), sin(a) * q), i % 3, (own.uniform(-38, 38), own.uniform(0, 360), own.uniform(-38, 38)), 1.13)
EATS = dict(name="A biscuit", returns=40, bite="Burrow/crunch", crumbcolour="#c08a52")
for i, (a, q) in enumerate(((2.1, .46), (2.9, .52), (4.3, .47))):   # a few that got away
    e = r.part("stray_biscuit", (fb.x + cos(a) * q, fb.y + .010, fb.z + sin(a) * q), edible=dict(EATS), loose=True)
    kibble(e, (0, 0, 0), i, (0, own.uniform(0, 360), 0), 1.2, fine=True)
for i in range(7):                                   # and what came off them
    a, q = (2.1, 2.9, 4.3)[i % 3] + mess.uniform(-.16, .16), .47 + mess.uniform(-.06, .10)
    ms.ball(mess.uniform(.004, .008), tuple(mm_.inverted() @ (fb + V((cos(a) * q, .001, sin(a) * q)))), "biscuit", (1.2, .8, 1), 3, rough=.5, colour="#f0c083")
for i in range(3):
    a = 1.3 + i * 2.1
    e = r.part("biscuit", (fb.x + cos(a) * .10, fb.y + .235, fb.z + sin(a) * .10), edible=dict(EATS), loose=True)
    kibble(e, (0, .006, 0), i, (0, 40 * i, 0), 1.35, fine=True)
# Or as a cat does it: face first.
r.spot("touch", (fb.x, fb.y + .22, fb.z), name="supper", tags=["Head"], size=[.52, .26, .52], sounds=["Burrow/crunch"], volume=.6, pitch=.12, cooldown=.45, burst="crumbs", burstcolour="#c08a52", count=10)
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
for s, c in ((1, "#d8604a"), (-1, "#e0a63a")):       # moulded in two halves, one of each colour, that snap together; the bell is loose in it
    m = place((0, 0, 0), (0, 0, 0) if s > 0 else (180, 0, 0))
    dull = lambda co, c=c: mix(c, "#6f4a35", max(0, min(.35, .05 + .8 * noise.noise(co * 21))))   # it has been under the sofa
    for k in range(8):
        a = tau * (k + (.25 if s > 0 else .75)) / 8
        way = [m @ V((cos(a) * sin(b) * .117, cos(b) * .117, sin(a) * sin(b) * .117)) for b in (math.radians(17 + 66 * i / 6) for i in range(7))]
        strap(ji, way, lambda t: (.0135 + .010 * abs(2 * t - 1) ** 4, .0052), m @ V((-sin(a), 0, cos(a))), "plastic", 6, colour=dull)
    into(ji, m, lambda: ji.lathe([(.0420, .1015), (.0475, .1080), (.0430, .1155), (.026, .1210), (.007, .1228), (0, .1250)], (0, 0, 0), "plastic", 18, caps=False, colour=dull))
    into(ji, m, lambda: ji.lathe([(.1125, .0008), (.1238, .0008), (.1258, .0032), (.1244, .0138), (.1120, .0158)], (0, 0, 0), "plastic", 28, caps=False, colour=dull))


def bell():
    """Two cups of thin brass with their edges rolled together, and a slot that lets the sound out."""
    ji.lathe([(0, -.050), (.022, -.0455), (.039, -.0315), (.0500, -.0035), (.0530, -.0020), (.0530, .0020), (.0500, .0035), (.039, .0315), (.022, .0455), (0, .050)], (0, 0, 0), "brass", 16, caps=False)
    ji.sheet(lambda u, v: V((sin((u - .5) * 2.1) * .0505, -cos((u - .5) * 2.1) * .0505, (v - .5) * .0075)), 8, 1, "ink", both=True)
    for x in (-1, 1):
        ji.lathe([(.0075, 0), (0, .0008)], (sin(x * 1.05) * .0497, -cos(1.05) * .0497, 0), "ink", 8, (0, 0, 180 + x * math.degrees(1.05)), caps=False)
    ji.tube([(sin(t) * .0095, .054 + cos(t) * .0095, 0) for t in (tau * i / 8 for i in range(9))], .0022, "brass", 4, _smooth=True)


into(ji, place((.028, -.050, .010), (24, 30, 62)), bell)

MO = at_rug(1.02, -.30, .105)
mo = r.part("felt_mouse", MO, (0, 128, 0), turned=True, grab=dict(name="Mouse", free=True, mass=.15, sounds=["toy_0", "toy_2"], volume=.35, home_after=240), loose=True, smooth_angle=80)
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

wa = r.part("feather_wand", at_rug(-.55, .75, .030), (0, 62, 0), turned=True, grab=dict(name="Feathers on a stick", mass=.1, sounds=["rustle_0", "CatTower/jingle"], volume=.35, home_after=240, tags_out=["Wind"], tip=[0, .02, 1.15], radius=.16), loose=True, finest=.007)
wa.lathe([(.014, 0), (.024, .008), (.026, .05), (.024, .28), (.019, .30), (.0175, .32), (.0125, 1.12), (0, 1.125)], (0, 0, -.14), "plank", 14, (90, 0, 0), colour="#e2bd84")
for k in range(5):
    wa.tube([(cos(t) * .0265, sin(t) * .0265, .02 + k * .028) for t in (tau * i / 12 for i in range(13))], .004, "yarn", 4, colour=TEAL, _smooth=True)
wa.lathe([(.0135, 0), (.0190, .003), (.0215, .010), (.0215, .022), (.0190, .026), (.0215, .030), (.0225, .050), (.0250, .060), (.0235, .064), (.0190, .062), (0, .050)], (0, 0, .93), "brass", 22, (90, 0, 0), caps=False)
for k, (c, c2) in enumerate(((OCHRE, "#8b5e24"), (TEAL, "#17343b"), ("#f0e7d4", "#c08d5c"), (BRICK, "#4e241a"), ("#86a99f", "#33616a"))):
    a = (k - 2) * .34
    feather(wa, (sin(a) * .015, .004 + .006 * k, .98), (sin(a), .06 + .05 * (k % 3), cos(a)), .44 + .06 * (k % 2), c, c2, .06, .14, V((0, 1, 0)))

# The red dot. It cannot be caught.
pn = on_case(-1.62, .30)
lp = r.part("laser_pen", (pn.x, pn.y + .036, pn.z), (0, byaw - 108, 0), turned=True, loose=True, finest=.008, toggle=dict(shows=["laser_dot"], on=True, everyone=True, text="The red dot"))


def rubbed(co):
    """Black paint on brass, gone wherever it is held and on every edge that lies on the table."""
    z, q = co.z + .30, math.hypot(co.x, co.y)
    bare = max(0, (q - .0341) * 1500) if z < .062 or .425 < z < .45 or z > .585 else 0
    held = math.exp(-((z - .18) / .07) ** 2) * max(0, co.y / .034) * .9
    return mix("#2b3036", "#a88a52", max(0, min(.85, bare * .7 + (held + .25) * (.35 + 1.6 * noise.noise(V((co.x * 30, co.y * 30, z * 22)))) - .18)))


along_ = lambda prof, mat, seg=16, **kw: lp.lathe(prof, (0, 0, -.30), mat, seg, (90, 0, 0), caps=False, **kw)
along_([(.0035, .0125), (.0095, .0115), (.0105, .0095), (.0115, .0), (.0215, 0), (.0250, .0040), (.0262, .021), (.0295, .0245), (.0325, .044)], "brass_dull")   # what it shines out of
along_([(0, .0100), (.0040, .0105)], "laser", 10)
along_([(.0325, .044), (.0345, .051), (.0345, .235)], "plastic", colour=rubbed)
ribs = [(.0345 if i % 2 else .0322, .243 + .014 * i) for i in range(7)]                                        # where fingers turn it to change the battery
along_([(.0345, .235), *ribs, (.0345, .3500), (.0345, .425), (.0318, .429), (.0350, .437), (.0350, .475)], "plastic", colour=rubbed)
along_([(.0350, .475), (.0366, .478), (.0366, .506), (.0350, .509)], "brass_dull")
along_([(.0350, .509), (.0350, .596), (.0335, .604), (.0270, .611), (.0120, .614), (0, .6142)], "plastic", colour=rubbed)
# The button stands in a collar, hollow on top from a thumb.
lp.lathe([(.0220, .0255), (.0220, .0365), (.0205, .0385), (.0172, .0382), (.0168, .0330)], (0, 0, -.12), "brass_dull", 18, caps=False)
lp.lathe([(.0162, .0330), (.0162, .0425), (.0140, .0448), (.0085, .0440), (0, .0428)], (0, 0, -.12), "plastic", 16, caps=False, colour=lambda co: mix("#e06a58", "#b0382c", min(1, math.hypot(co.x, co.z + .12) / .012)))
clip = through([(.0355, 0, .203), (.0450, 0, .196), (.0478, 0, .170), (.0462, 0, .100), (.0420, 0, .010), (.0368, 0, -.022), (.0385, 0, -.036), (.0425, 0, -.046)], 0, 2)[0]
into(lp, place((0, 0, 0), (0, 0, 38)), lambda: strap(lp, clip, lambda t: (.0095 - .0025 * t, .0015), (0, 1, 0), "steel", 6))
lp.tube([(sin(t) * .010, 0, .3200 + cos(t) * .010) for t in (tau * i / 10 for i in range(11))], .0026, "steel", 5, _smooth=True)
r.part("laser_dot", at_rug(-.80, .10, .008), idle=dict(bob=[1.25, 0, 1.05], period=9), loose=True, lm=0).lathe([(.034, 0), (.026, .0015), (0, .002)], (0, 0, 0), "laser", 18, caps=False)

# -- light to switch ---------------------------------------------------------------------------------------------------------------
LX, LZ = -5.02, .98
ls = r.part("lamp_shade", (LX, 0, LZ), lm=.3, loose=True)
ls.ball(.02, (0, 6.52, 0), "bulb_warm", seg=6)        # first, so that the two parts agree which of their materials glows
big(ls, (0, 0, 0), 20, lambda: f.standing_lamp(ls, (0, 0, 0), 1.52, .205, "blind", "brass_dull", "bulb_warm"), uv=1.5)
r.collider((.34, 6, .34), (LX, 3, LZ), (0, 20, 0))
r.collider((1.1, .16, 1.1), (LX, .08, LZ), (0, 20, 0))
px, pz = LX + .46, LZ + .42
pu = r.part("lamp_pull", (px, 6.02, pz), loose=True, turned=True, swing=dict(sounds=["tink_0"], volume=.3, stiffness=10, damping=.7, push=9, limit=16, size=[.5, .7, .5], at_local=[0, -4.55, 0]),
            lamp=dict(blow=4.5, bulb="bulb_warm", also=["lamp_shade"], size=[.34, .5, .34], at_local=[0, -4.55, 0], light=dict(colour="#ffcf94", power=3.2, reach=9, at=[-.46, .25, -.42], bulb=.4)))
pu.ball(.018, (0, -4.80, 0), "bulb_warm", seg=8)
for k in range(76):
    pu.ball(.0135, (0, .10 - .0605 * k, 0), "brass_dull", seg=5)
pu.lathe([(.012, 0), (.030, -.02), (.052, -.075), (.060, -.13), (.052, -.18), (.030, -.215), (0, -.225)][::-1], (0, -4.49, 0), "walnut", 16, caps=False)
r.light((LX, 6.1, LZ), "#ffbf7c", 2.0, 11, bulb=.4)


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
sk.curve([tuple(q), (q.x - .01, .86, q.z + .02), (q.x - .06, .30, q.z + .10), (q.x - .16, .060, q.z + .21), (q.x - .32, .020, q.z + .35), (q.x - .62, .020, q.z + .52), (LX + .92, .020, LZ - .38), (LX + .72, .020, LZ - .28), (LX + .60, .026, LZ - .14), (LX + .50, .034, LZ - .06)], .018, "plastic", 8, steps=7, colour="#2b3036")
m2, _ = socket(sk, RIGHTOF, 2.05, 1.30)          # and the other has the moon
q = m2 @ V((w_ * .23, -.01, .045))
nl = r.part("night_light", tuple(q), (0, along(*wall(RIGHTOF), 0)[2], 0), turned=True, loose=True, lamp=dict(blow=4.5, bulb="night_shade", light=dict(colour="#ffc387", power=.7, reach=3.4, at=[0, .10, .30], bulb=.08)))
# A crescent of milky plastic, blown to a dome, in the rim of a shell that is clipped to the plug.
horn = lambda t, more=0: (V((cos(math.radians(70.1 + 237.1 * t)) * (.20 + more), .10 + sin(math.radians(70.1 + 237.1 * t)) * (.20 + more), 0)),
                          V((.105 + cos(math.radians(102.1 + 173.1 * t)) * (.176 - more), .116 + sin(math.radians(102.1 + 173.1 * t)) * (.176 - more), 0)))
steps_ = [.5 - .5 * cos(math.pi * (.06 + .88 * i / 24)) for i in range(25)]
lens, shell_ = [], []
for t in steps_:
    (a, b), dome = horn(t), .016 + .044 * sin(math.pi * t) ** .75
    lens.append([a.lerp(b, u) + V((.015, 0, .088 + dome * y)) for u, y in ((.02, 0), (.03, .42), (.14, .74), (.34, .97), (.60, 1), (.84, .78), (.97, .42), (.98, 0))])
    (a, b), rim_ = horn(t, .010), .010 / max(.03, (horn(t, .010)[0] - horn(t, .010)[1]).length)
    shell_.append([a.lerp(b, u) + V((.015, 0, z)) for u, z in ((.05, .068), (0, .076), (0, .096), (rim_ * .5, .1000), (rim_ * 1.0, .0960), (1 - rim_ * 1.0, .0960), (1 - rim_ * .5, .1000), (1, .096), (1, .076), (.95, .068))])
shut(nl, lens, "night_shade", colour=lambda co: mix("#a85c28", "#ffe6c0", max(0, min(1, (co.z - .092) / .048))))
shut(nl, shell_, "plastic", colour="#f1ece0")
nl.box((.200, .210, .034), (0, -.01, .0155), "plastic", bevel=.012, segments=2, colour="#dcd4c2")          # two halves of a case, and the join
nl.box((.194, .204, .040), (0, -.01, .0520), "plastic", bevel=.016, segments=2, colour="#f1ece0")
for k in range(4):                                                       # so that it does not cook
    nl.box((.060, .0055, .0020), (.052, .044 - .014 * k, .0722), "ink", bevel=0)
nl.lathe([(.0150, 0), (.0150, .0030), (.0125, .0040), (.0115, .0025)], (.052, -.075, .0715), "plastic", 16, (90, 0, 0), caps=False, colour="#cfc6b2")
nl.lathe([(.0115, .0025), (.0070, .0050), (0, .0058)], (.052, -.075, .0715), "plastic", 14, (90, 0, 0), caps=False, colour="#6b2c22")     # it sees when it is dark
r.light(tuple(m2 @ V((w_ * .23, .1, .5))), "#ffb878", .50, 3.6, bulb=.10)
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


    r.spot("art", tuple(m @ V((0, 0, .0115 * K))), (0, yaw, tilt_), name="goldfish" if left else "bird", size=list(size), framed=False, title="A goldfish at home" if left else "Somebody on a branch")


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
sh_ = r.part("shelf", lm=.4, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
into(sh_, hm, lambda: sh_.prism([(-.98, .002), (.98, .002), (.98, .78), (.90, .86), (-.90, .86), (-.98, .78)], .095, (0, 0, 0), "walnut", bevel=.016))
r.collider((1.96, .095, .858), tuple(hm @ V((0, .0475, .431))), (0, sy, 0))      # somebody will want to be up there
for x in (-.62, .62):
    into(sh_, hm, lambda: sh_.sweep([(-.030, -.020), (.030, -.020), (.030, .020), (-.030, .020)], [(x, -.55, .025), (x, -.30, .07), (x, -.13, .26), (x, -.055, .60)], "walnut"))
into(sh_, hm, lambda: sh_.lathe([(.17, 0), (.20, .012), (.265, .30), (.285, .31), (.290, .42), (.268, .42), (.262, .36), (0, .355)], (-.10, .096, .44), "china", 30, caps=False, colour="#d8b45a"))
into(sh_, hm, lambda: sh_.lathe([(.264, .37), (0, .385)], (-.10, .096, .44), "soil", 18, caps=False, wobble=.05))
for x, z, tall, wide, c, t in ((.52, .44, .60, .13, "#8e3b36", -3), (.70, .45, .54, .11, "#2f5d73", 9)):     # two books that lean on nothing much
    into(sh_, hm @ place((x, .097, z), (0, 0, t)), lambda: sh_.box((wide, tall, .42), (0, tall / 2, 0), "buckram", bevel=.010, colour=c))
    into(sh_, hm @ place((x, .097, z), (0, 0, t)), lambda: sh_.box((wide - .034, .004, .38), (0, tall + .001, .010), "page_edge", bevel=0))
iv = r.part("trailing_plant", tuple(hm @ V((-.10, .50, .44))), (0, sy, 0), lm=0, loose=True, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35, burst="leaves", count=3, size=[1.6, 1.6, .9], at_local=[0, -2.2, .4], cooldown=.6))
own = random.Random(77)
heart = lambda v: (sin(math.pi * min(1, v * .86 + .14)) ** .62) * (1.12 - .35 * v)
for k, (dx, dz, low) in enumerate(((-.34, .20, 2.9), (-.18, .36, 1.9), (.02, .42, 3.4), (.20, .34, 2.3), (.36, .16, 1.3), (-.44, .02, 1.6))):
    line = through([(dx * .2, -.03, dz * .2), (dx * .7, .13, dz * .8), (dx * 1.05, -.05, dz * 1.12), (dx * 1.1 + own.uniform(-.06, .06), -low * .4, dz * 1.15), (dx * 1.15 + own.uniform(-.15, .15), -low * .75, dz * 1.1 + .02), (dx * 1.2 + own.uniform(-.2, .2), -low, dz * 1.2)], 0, 7)[0]
    iv.tube(line, .0095, "leafy", 5, _smooth=True, colour="#7f9a55")
    for j in range(3, len(line), 2):
        size = own.uniform(.17, .27) * (1.1 - .45 * j / len(line))
        flora.leaf(iv, tuple(line[j]), (own.uniform(18, 62), math.degrees(math.atan2(dx, dz)) + (70 if j % 4 == 1 else -70) + own.uniform(-25, 25), 0), size, size * .86, "leafy", mix("#3f7044", "#5d8d4c", own.random()), .28, .10, "#9fc06b", shape=heart, nu=2, nv=5)

# -- the street, and who is in it ------------------------------------------------------------------------------------------------------
# Painted the way a backcloth is: flats, one behind another, each smaller than it should be and with more of the air in it. The
# colours are those of the day. evening() turns them all at the end, but for what is lit().
GR = -3.2
g_ = lambda x, y, z: tuple(wm @ V((x, GR + y, z)))
eye = tuple(wm @ V((2.5, 2.2, 4)))
AIR = "#dfe0cd"
fa = horizon.Far(r, "garden", horizon.linear(AIR), 1.35, 5)
lit = set()                                # points of it that shine by themselves, and how they do
own = random.Random(14)
bow = lambda x: .0045 * (x - 4) ** 2       # it comes round towards you at both ends
s_ = lambda x, y, z: g_(x, y, z + bow(x))
haze = lambda c, k: horizon.blend(c, AIR, k)


def shine(points, colours, faces):
    """As fa.add, for what is lit from within."""
    lit.update(range(len(fa.points), len(fa.points) + len(points)))
    fa.add(points, colours, faces)


def evening(p, c):
    """What is left of a colour once the sun is behind the roofs: the blue of what is overhead, some red on whatever looks up,
    and with every metre more of the air that the sun shines through."""
    q, c = wm.inverted() @ p, V(c)
    up, deep = max(0, min(1, (q.y - GR) / 17)) ** 1.6, max(0, min(1, (-q.z - 9) / 34))
    c = V((c.x * .20, c.y * .17, c.z * .32)).lerp(V((c.x * .80, c.y * .36, c.z * .36)), .7 * up)
    return tuple(c.lerp(V(rgb("#e8855c")), .015 + .15 * deep ** 1.8))


def flat4(at, x0, x1, y0, y1, low, high, z=0.0, z1=None):
    """An upright piece of it, or a sloping one if its top is at another depth. Two colours, from the bottom up."""
    z1 = z if z1 is None else z1
    fa.add([at(x0, y0, z), at(x1, y0, z), at(x1, y1, z1), at(x0, y1, z1)], [low, low, high, high], [(0, 1, 2, 3)])


def lying(z0, z1, near_, far_, y=0.0, x0=-46, x1=52, n=28, every=None, y1=None):
    """Something along the street, on the ground. every: another colour for each second piece of it."""
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        c0, c1 = (every, every) if every and i % 2 else (near_, far_)
        fa.add([s_(a, y, z0), s_(b, y, z0), s_(b, y if y1 is None else y1, z1), s_(a, y if y1 is None else y1, z1)], [c0, c0, c1, c1], [(0, 1, 2, 3)])


# Our own front garden: grass, a path to the gate, a brick wall as high as a dog.
rows_ = [-.6, -2.2, -4.2, -6.6, -9.3]
for i in range(24):                      # mown in stripes, last weekend
    x0, x1 = -20 + i * 2.0, -20 + (i + 1) * 2.0
    c = "#86a95a" if i % 2 else "#769b4e"
    fa.strip([[g_(x0 + 1.5, 0, z), g_(x1 + 1.5, 0, z)] for z in rows_], [[haze(c, .06 + .008 * -z)] * 2 for z in rows_])
GATE0, GATE1 = -4.4, -1.2
for i in range(5):
    z = -.7 - i * 1.72
    fa.add([g_(GATE0 + .1 + own.uniform(0, .1), .07, z), g_(GATE1 - .1, .07, z), g_(GATE1 - .15, .07, z - 1.58), g_(GATE0 + .15, .07, z - 1.58)], [mix("#b9ab92", "#cfc3a8", own.random())] * 4, [(0, 1, 2, 3)])
WALL_H, WZ = 2.35, -9.5
for x0, x1 in ((-24, GATE0 - .45), (GATE1 + .45, 30)):
    flat4(g_, x0, x1, -.1, WALL_H, "#7d4a3c", "#96604d", WZ)
    y, k = .28, 0
    while y < WALL_H - .15:                # courses, and a brick here and there that was baked longer
        flat4(g_, x0, x1, y, y + .05, "#a98672", "#a98672", WZ + .10)
        laid = []
        for _ in range(int((x1 - x0) * .36)):
            x = x0 + .3 + own.random() * (x1 - x0 - 1.4)
            if any(abs(x - other) < 1.0 for other in laid):
                continue                     # two bricks in one place would flicker
            laid.append(x)
            flat4(g_, x, x + .92, y + .07, y + .30, *[mix(own.choice(("#6d3e35", "#b0765c", "#a8694f", "#874f40")), "#96604d", .25)] * 2, WZ + .10)
        y += .345
    flat4(g_, x0 - .1, x1 + .1, WALL_H - .02, WALL_H + .26, "#b7a78d", "#c9bca2", WZ + .22)
    fa.add([g_(x0 - .1, WALL_H + .26, WZ + .22), g_(x1 + .1, WALL_H + .26, WZ + .22), g_(x1 + .1, WALL_H + .30, WZ - .5), g_(x0 - .1, WALL_H + .30, WZ - .5)], ["#ded3b8"] * 2 + ["#f2e8cd"] * 2, [(0, 1, 2, 3)])
    fa.add([g_(x0, .03, WZ + .05), g_(x1, .03, WZ + .05), g_(x1, .03, WZ + 2.3), g_(x0, .03, WZ + 2.3)], ["#5d7f45"] * 4, [(0, 1, 2, 3)])   # its shadow, on this side
for x in (GATE0 - .5, GATE1 + .5):
    flat4(g_, x - .55, x + .55, -.1, 3.25, "#80493b", "#9b6450", WZ + .38)
    for y in (.6, 1.3, 2.0, 2.7):
        flat4(g_, x - .55, x + .55, y, y + .06, "#ad8b76", "#ad8b76", WZ + .48)
    flat4(g_, x - .68, x + .68, 3.25, 3.50, "#b7a78d", "#c9bca2", WZ + .48)
    fa.add([g_(x - .68, 3.50, WZ + .48), g_(x + .68, 3.50, WZ + .48), g_(x, 4.05, WZ)], ["#cdbfa3", "#cdbfa3", "#efe5ca"], [(0, 1, 2)])
for k in range(6):                       # the gate, which never shuts
    x = GATE0 + .22 + k * .48
    flat4(lambda a, b, c: g_(a, b, c + (a - GATE0) * .35), x, x + .30, .25, 2.05 + .32 * sin(math.pi * (k + .5) / 6), "#cfc6ae", "#e6dec6", WZ + .15)
for y in (.55, 1.55):
    flat4(lambda a, b, c: g_(a, b, c + (a - GATE0) * .35), GATE0 + .1, GATE1 - .1, y, y + .24, "#bdb49b", "#d0c8ae", WZ + .02)
for i in range(19):                      # a border along it
    x = -15 + i * 2.05 + own.uniform(-.5, .5)
    if not GATE0 - 1.3 < x < GATE1 + 1.3:
        big_ = own.uniform(.8, 1.45)
        fa.crown(g_(x, big_ * .62, WZ + 1.15 + own.uniform(-.3, .5)), eye, big_, "#3e5c33", own.choice(("#8fae58", "#a5b765", "#7da064", "#c0a9b8", "#d1b95e", "#cf8d6c")), .9, 5, 6, .04)
for x, dx in ((-13.5, 1), (19.5, -1)):    # and hedges down both sides, or it would stop at the corner of your eye
    for z in (-1.4, -3.7, -6.0, -8.3):
        fa.crown(g_(x + own.uniform(-.3, .3), 2.6, z), eye, 3.0, "#34512f", "#7b9a51", .95, 5, 6, .04)

# The pavement, the road, and the pavement over there.
lying(-9.8, -13.2, haze("#b9b09c", .06), haze("#c4bba6", .10), .02, every=haze("#b1a893", .08))
lying(-13.2, -13.6, haze("#d9d0b8", .08), haze("#e6dec7", .08), .06)
lying(-13.6, -13.9, "#77767a", "#77767a", .06, y1=-.30)
lying(-13.9, -24.6, haze("#8d8c8c", .08), haze("#9c9b98", .16), -.30)
for k in range(9):                       # dashes down the middle, and a patch where they dug it up
    x = -26 + k * 6.6
    fa.add([s_(x, -.22, -18.9), s_(x + 3.1, -.22, -18.9), s_(x + 3.1, -.22, -19.4), s_(x, -.22, -19.4)], [haze("#dcd6c4", .1)] * 4, [(0, 1, 2, 3)])
fa.add([s_(6.0, -.23, -15.2), s_(10.6, -.23, -15.0), s_(10.9, -.23, -17.4), s_(6.3, -.23, -17.6)], [haze("#77777a", .08)] * 4, [(0, 1, 2, 3)])
# The road lies in the shade of the houses, but for what comes down the side street.
for k in range(6):
    z0, z1, t0, t1 = -24.5 + 1.75 * k, -24.5 + 1.75 * (k + 1), k / 6, (k + 1) / 6
    tone = lambda t: mix("#ffb878", "#a08288", t)
    shine([s_(-7.4 + 2.0 * t0, -.16, z0), s_(-2.6 + 2.6 * t0, -.16, z0), s_(-2.6 + 2.6 * t1, -.16, z1), s_(-7.4 + 2.0 * t1, -.16, z1)], [mix(tone(t0), "#6d5a72", .45)] * 2 + [mix(tone(t1), "#6d5a72", .45)] * 2, [(0, 1, 2, 3)])
lying(-24.6, -24.7, haze("#7f7f8a", .16), haze("#8d8c94", .16), -.30, y1=.02)
lying(-24.7, -27.2, haze("#8f8d92", .18), haze("#96949a", .20), .02, every=haze("#8a888e", .18))

# Two houses to a building. All of it is as it would be in metres, and then smaller.
KH, ZH, HW = 2.30, -32.0, 6.0


def house(x0, turned, door, render, seed):
    own = random.Random(seed)
    at = lambda u, v, o=0.0: s_(x0 + ((HW - u) if turned else u) * KH, v * KH, ZH + o * KH)
    f_ = .17
    c = lambda q, k=0.0: haze(q, f_ + k)
    piece = lambda u0, u1, v0, v1, lo_, hi_, o=0.0, o1=None: flat4(at, u0, u1, v0, v1, c(lo_), c(hi_), o, o1)
    piece(0, HW, -.05, 2.62, "#83504a", "#8f5c50")                                   # brick below, render above
    laid = []
    for _ in range(32):
        u, v = own.uniform(.05, HW - .4), round(own.uniform(.1, 2.4) / .16) * .16
        if any(abs(u - a) < .38 and abs(v - b) < .12 for a, b in laid):
            continue
        laid.append((u, v))
        piece(u, u + .34, v, v + .11, *[own.choice(("#75453f", "#a06a58", "#96604f", "#7c4d49"))] * 2, .05)
    piece(0, HW, 2.62, 5.25, mix(render, "#8f8f9c", .30), mix(render, "#8f8f9c", .12))
    piece(0, HW, 2.56, 2.72, "#cfc5ab", "#ddd3b9", .06)

    home = random.Random(seed * 7 + 1)

    def window(u0, u1, v0, v1, o0, o1, panes, top=.36, on=None):
        """One light of glass or more, from depth o0 on its left to o1 on its right. on: somebody is in there."""
        on = home.random() < .5 if on is None else on
        lamp_ = mix("#ff9a46", "#ffc67c", home.random())
        deep = lambda u: o0 + (o1 - o0) * (u - u0) / (u1 - u0)
        put = lambda a, b, d, e, lo_, hi_, k: fa.add([at(a, d, deep(a) + k), at(b, d, deep(b) + k), at(b, e, deep(b) + k), at(a, e, deep(a) + k)], [c(lo_)] * 2 + [c(hi_)] * 2, [(0, 1, 2, 3)])
        put(u0, u1, v0, v1, "#d8cfb8", "#e9e1cb", .05)
        w, t = (u1 - u0) / panes, .055
        for k in range(panes):
            a, b = u0 + w * k + t, u0 + w * (k + 1) - t
            sky_ = own.uniform(0, .35)
            if on:
                for d, e, k0, k1 in ((v0 + t, v1 - top - t * .5, .62, 1.0), (v1 - top + t * .5, v1 - t, 1.0, .9)):
                    shine([at(a, d, deep(a) + .10), at(b, d, deep(b) + .10), at(b, e, deep(b) + .10), at(a, e, deep(a) + .10)], [tuple(v * k0 for v in lamp_)] * 2 + [tuple(v * k1 for v in lamp_)] * 2, [(0, 1, 2, 3)])
            else:
                put(a, b, v0 + t, v1 - top - t * .5, "#4f6673", mix("#7f9aa6", "#b9ced2", sky_), .10)
                put(a, b, v1 - top + t * .5, v1 - t, "#7f9aa6", mix("#93adb6", "#cfdcd9", sky_), .10)
            if own.random() < .75:             # a curtain, drawn back
                s = .24 * (b - a)
                stuff, a0, b0 = own.choice(("#d9ceb4", "#c9b48e", "#b98a72", "#8fa6a0")), a if k % 2 == 0 else b - s, a + s if k % 2 == 0 else b
                if on:                          # with the lamp behind it
                    shine([at(a0, v0 + t, deep(a0) + .14), at(b0, v0 + t, deep(b0) + .14), at(b0, v1 - top - t, deep(b0) + .14), at(a0, v1 - top - t, deep(a0) + .14)], [tuple(x * y * .75 for x, y in zip(rgb(stuff), lamp_))] * 4, [(0, 1, 2, 3)])
                else:
                    put(a0, b0, v0 + t, v1 - top - t, stuff, stuff, .14)

    # The bay: three sides, up both floors, with hung tiles between them and a small roof of its own.
    B0, B1, B2, B3, O = .62, 1.10, 2.62, 3.10, .62
    for u0, u1, o0, o1, dark in ((B0, B1, 0, O, .22), (B1, B2, O, O, .0), (B2, B3, O, 0, .10)):
        side = lambda v0, v1, lo_, hi_, k=0.0: fa.add([at(u0, v0, o0 + k), at(u1, v0, o1 + k), at(u1, v1, o1 + k), at(u0, v1, o0 + k)], [c(mix(lo_, "#3c4256", dark))] * 2 + [c(mix(hi_, "#3c4256", dark))] * 2, [(0, 1, 2, 3)])
        side(-.05, .85, "#8c584d", "#9a6656")
        side(.85, 2.45, "#cfc5ab", "#ddd3b9")
        side(2.45, 3.30, "#8f5448", "#a86a56")
        side(3.30, 4.95, "#cfc5ab", "#e2d8be")
        for k in range(4):
            side(2.52 + k * .20, 2.60 + k * .20, "#7c463d", "#7c463d", .05)
        g = .10 if u1 - u0 < .6 else .07
        for v0, v1 in ((.92, 2.38), (3.38, 4.85)):
            window(u0 + g, u1 - g, v0, v1, o0 + (o1 - o0) * g / (u1 - u0) + .03, o1 - (o1 - o0) * g / (u1 - u0) + .03, 1 if u1 - u0 < .6 else 3, on=seed * 2 + (v0 > 2) in (2, 5, 7, 8, 10))
    lip = [at(B0 - .1, 4.95, 0), at(B1 - .04, 4.95, O + .12), at(B2 + .04, 4.95, O + .12), at(B3 + .1, 4.95, 0)]
    fa.add([*lip, at(B1 + .1, 5.32, 0), at(B2 - .1, 5.32, 0)], [c("#7a5150")] * 4 + [c("#a87d6e")] * 2, [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5)])
    # The door, a step and a little roof over it.
    piece(4.08, 5.40, 0, 2.44, "#cfc5ab", "#ddd3b9", .06)
    piece(4.20, 5.28, .16, 2.34, "#3e3a42", "#4b4650", .10)
    piece(4.30, 5.18, .16, 1.98, mix(door, "#2b3040", .22), door, .14)
    piece(4.44, 5.04, 1.30, 1.84, "#8fa9b0", "#b9ced2", .18)
    for u in (4.42, 4.80):
        piece(u, u + .26, .34, 1.12, *[mix(door, "#1c2030", .42)] * 2, .18)
    if seed % 2:
        piece(4.30, 5.18, 2.05, 2.28, "#8fa9b0", "#c3d4d4", .14)
    else:                                            # the light is on in the hall
        shine([at(u, v, .14) for u, v in ((4.30, 2.05), (5.18, 2.05), (5.18, 2.28), (4.30, 2.28))], ["#ffb866"] * 4, [(0, 1, 2, 3)])
    piece(4.72, 4.77, 1.16, 1.21, "#e0b25c", "#e0b25c", .20)
    piece(3.95, 5.55, -.05, .14, "#b7ae9c", "#c8bfaa", .45)
    fa.add([at(3.95, .14, .45), at(5.55, .14, .45), at(5.5, .15, 0), at(4.0, .15, 0)], [c("#d3cab5")] * 4, [(0, 1, 2, 3)])
    piece(3.85, 5.62, 2.60, 3.02, "#7d4c48", "#b08071", .75, .08)
    piece(3.85, 5.62, 2.50, 2.61, "#d8cfb8", "#e4dcc5", .77)
    window(4.02, 5.42, 3.42, 4.80, .03, .03, 2)
    piece(3.92, 5.52, 3.30, 3.40, "#cfc5ab", "#ded4ba", .12)
    piece(HW - .16, HW - .05, .1, 5.1, "#4b4f58", "#5a5e66", .08)                     # a drainpipe
    # The roof, in courses, with the sun just over the top of it.
    n = 8
    for k in range(n):
        a, b = k / n, (k + 1) / n
        for j in range(3):
            u0, u1 = -.02 + (HW + .04) * j / 3, -.02 + (HW + .04) * (j + 1) / 3
            t = mix(mix("#7d5450", "#a87a6c", a), "#94665c", own.random() * .5)
            piece(u0, u1, 5.12 + 2.35 * a, 5.12 + 2.35 * b + .02, mix(t, "#5b3f45", .28), t, .42 - 2.3 * a, .42 - 2.3 * b)
    piece(-.02, HW + .02, 5.02, 5.16, "#5a5e66", "#777a80", .46)
    piece(-.02, HW + .02, 7.44, 7.58, "#b98d7a", "#f1d9b4", -1.84)
    # Half of a chimney: the other half is next door's.
    piece(HW - .62, HW + .02, 6.6, 8.55, "#86534b", "#9d6a59", -1.3)
    for v in (7.0, 7.4, 7.8, 8.2):
        piece(HW - .62, HW + .02, v, v + .05, "#a5806f", "#a5806f", -1.24)
    piece(HW - .72, HW + .02, 8.50, 8.72, "#a67a66", "#e2c5a0", -1.2)
    for u in (HW - .50, HW - .20):
        fa.add([at(u - .11, 8.72, -1.22), at(u + .11, 8.72, -1.22), at(u + .085, 9.16, -1.22), at(u - .085, 9.16, -1.22)], [c("#a9694f")] * 2 + [c("#dba67e")] * 2, [(0, 1, 2, 3)])


W_H = HW * KH
house(-1.6, False, "#33616a", "#d3c8ac", 1)
house(-1.6 + W_H, True, "#c4943f", "#cfc9b6", 2)
house(-1.6 + 2 * W_H, False, "#a8583a", "#c9c3a6", 3)
house(-8.4 - W_H, True, "#1f3f5c", "#d6c6a4", 4)
house(-8.4 - 2 * W_H, False, "#6d8f4a", "#cdc4ae", 5)
# Their walls, with a gap at each gate, a hedge behind some, and what grows there.
for k, x0 in enumerate((-1.6, -1.6 + W_H, -1.6 + 2 * W_H, -8.4 - W_H, -8.4 - 2 * W_H)):
    gate = (4.3, 5.2) if k in (0, 2, 4) else (.8, 1.7)
    for u0, u1 in ((0, gate[0]), (gate[1], HW)):
        a, b = x0 + u0 * KH + .05, x0 + u1 * KH - .05
        flat4(s_, a, b, 0, 1.75, haze("#7b4c48", .17), haze("#8f5f54", .17), -27.3)
        flat4(s_, a - .08, b + .08, 1.72, 1.95, haze("#b3a68f", .15), haze("#e9dfc4", .12), -27.2)
        for j in range(max(1, int((b - a) / 2.8))):
            big_ = own.uniform(1.0, 1.6)
            fa.crown(s_(a + 1.2 + j * 2.8 + own.uniform(-.3, .3), 1.9 + big_ * .25, -28.3), eye, big_, "#3c5638", own.choice(("#7f9d59", "#93a865", "#6f8f5c", "#b99bab", "#c3ad60")), .8, 4, 6, .20)
# Up the side street, which climbs: the ends of the houses, one after another, and a church at the top of it.
hill = lambda k: 3.6 * k ** 1.15
up_ = lambda side, k: ((-1.7 - 2.0 * k) if side > 0 else (-8.3 + 1.5 * k), ZH + 4.4 - 13.0 * k)
rows_ = [k / 8 for k in range(9)]
fa.strip([[s_(up_(-1, k)[0] - .2, hill(k) + .04, up_(-1, k)[1]), s_(up_(-1, k)[0] + 1.1 * (1 - .5 * k), hill(k) + .05, up_(-1, k)[1]), s_(up_(1, k)[0] - 1.1 * (1 - .5 * k), hill(k) + .05, up_(1, k)[1]), s_(up_(1, k)[0] + .2, hill(k) + .04, up_(1, k)[1])] for k in rows_],
         [[haze("#cbbfa4", .14 + .3 * k), haze("#a6a29a", .16 + .3 * k), haze("#a6a29a", .16 + .3 * k), haze("#9d978f", .16 + .3 * k)] for k in rows_])
for side, tones in ((1, ("#8f5c50", "#cdbf9f", "#a98a72", "#b7ab93")), (-1, ("#b98a6c", "#e3d3ab", "#c99f7c", "#dccba6"))):        # one side of it has the sun
    for j in range(4):
        k0, k1 = .34 + .165 * j, .34 + .165 * (j + 1)
        (xa, za), (xb, zb) = up_(side, k0), up_(side, k1)
        tall = 5.1 * KH * (1 - .55 * k0)
        lo_, hz_ = hill(k0) - .2, .20 + .42 * k0
        put = lambda t0, t1, v0, v1, c0, c1, out=0.0: fa.add([s_(xa + (xb - xa) * t - side * out, lo_ + v, za + (zb - za) * t) for t, v in ((t0, v0), (t1, v0), (t1, v1), (t0, v1))], [haze(c0, hz_)] * 2 + [haze(c1, hz_)] * 2, [(0, 1, 2, 3)])
        put(0, 1, 0, tall, mix(tones[j], "#6f6470", .25), tones[j])
        ridge_x, ridge = xa + side * 1.7, tall * (1.36 if j else 1.18)       # the first is behind the corner house, and must not come through its roof
        fa.add([s_(xa - side * .2, lo_ + tall, za), s_(xb - side * .2, lo_ + tall, zb), s_(xb + side * 1.5, lo_ + ridge, zb), s_(ridge_x, lo_ + ridge, za)], [haze("#7d5450", hz_)] * 2 + [haze("#b98a76", hz_)] * 2, [(0, 1, 2, 3)])
        fa.add([s_(xa, lo_, za), s_(xa + side * 3.4, lo_, za), s_(xa + side * 3.4, lo_ + tall, za), s_(ridge_x, lo_ + ridge, za), s_(xa, lo_ + tall, za)], [haze(mix(tones[j], "#5b5564", .35), hz_)] * 5, [(0, 1, 2, 3, 4)])
        for t0, v0, v1 in ((.16, .16, .40), (.60, .16, .40), (.16, .60, .82), (.60, .60, .82)):
            put(t0 - .02, t0 + .26, v0 * tall - .1, v1 * tall + .1, "#d8cfb8", "#e9e1cb", .05)
            if (j * 3 + int(t0 * 10) + int(v0 * 10) + side) % 3 == 0:
                shine([s_(xa + (xb - xa) * t - side * .10, lo_ + v, za + (zb - za) * t) for t, v in ((t0 + .02, v0 * tall), (t0 + .22, v0 * tall), (t0 + .22, v1 * tall), (t0 + .02, v1 * tall))], [mix("#ffae5e", "#e8855c", hz_ * .6)] * 4, [(0, 1, 2, 3)])
            else:
                put(t0 + .02, t0 + .22, v0 * tall, v1 * tall, "#5f7885", "#9fb6bc", .10)
        put(.40, .54, .02 * tall, .34 * tall, *[("#33616a", "#a8583a", "#c4943f", "#1f3f5c")[j]] * 2, .08)
CHX, CHZ = -5.2, ZH - 8.6
for x0, x1, y0, y1, c0, c1 in ((-1.25, 1.25, 3.2, 14.6, "#a59c94", "#c6bba6"), (-1.45, 1.45, 14.5, 15.0, "#cabfaa", "#e9dcc0")):
    flat4(lambda a, b, d: s_(CHX + a, b, CHZ), x0, x1, y0, y1, haze(c0, .48), haze(c1, .48))
flat4(lambda a, b, d: s_(CHX + a, b, CHZ + .12), .55, 1.25, 3.2, 14.5, haze("#8f8a8c", .48), haze("#aaa196", .48))
fa.add([s_(CHX - 1.2, 15.0, CHZ), s_(CHX + 1.2, 15.0, CHZ), s_(CHX, 19.6, CHZ)], [haze("#83868e", .46), haze("#767a86", .46), haze("#a9a99f", .5)], [(0, 1, 2)])
fa.add([s_(CHX - .42, 11.3, CHZ + .2), s_(CHX + .42, 11.3, CHZ + .2), s_(CHX + .42, 12.9, CHZ + .2), s_(CHX, 13.6, CHZ + .2), s_(CHX - .42, 12.9, CHZ + .2)], [haze("#5c6270", .42)] * 5, [(0, 1, 2, 3, 4)])
for x, y, rad, z in ((-7.9, 7.4, 2.2, -39.6), (-2.6, 7.6, 2.3, -39.8), (.6, 13.0, 3.6, -39.6), (12.2, 14.6, 3.8, -39.6), (-13.8, 13.4, 3.6, -39.4), (26.4, 11.4, 4.2, -34.6), (-24.5, 11.6, 4.2, -33.6)):
    fa.crown(s_(x, y, z), eye, rad, "#4f6d44", "#a9bd74", .95, 6, 7, .40)
for x, y, rad, z in ((-32, 8.0, 6.0, -27), (-41, 7.5, 6.5, -23), (38, 8.0, 6.0, -27), (46, 7.0, 6.0, -23)):       # where it goes round the corner
    fa.crown(s_(x, y, z), eye, rad, "#46643e", "#a0b76c", .95, 9, 8, .24)
# What stands about in it. A car that has been there since Friday,
at = lambda x, y, z=0.0: s_(3.4 + x, -.28 + y, -22.6 + z)
c_ = lambda q: haze(q, .13)
fa.add([at(-.3, .02, .5), at(9.7, .02, .5), at(9.9, .02, -1.6), at(-.5, .02, -1.6)], [c_("#3f4152")] * 4, [(0, 1, 2, 3)])
body = [(.05, .55), (9.2, .55), (9.35, 1.2), (9.25, 1.85), (7.6, 2.08), (6.5, 3.20), (6.1, 3.38), (2.3, 3.40), (1.5, 3.20), (.55, 2.05), (.10, 1.90)]
fa.add([at(4.7, 1.6)] + [at(*q) for q in body], [c_("#bd8a35")] + [c_(mix("#7c5a2c", "#d9a848", min(1, (y - .4) / 1.7))) for _, y in body], [(0, 1 + i, 1 + (i + 1) % 11) for i in range(11)])
fa.add([at(2.35, 3.40, -.05), at(6.05, 3.38, -.05), at(5.7, 3.62, -1.1), at(2.7, 3.62, -1.1)], [c_("#f3dca0")] * 4, [(0, 1, 2, 3)])
for w in ([(1.05, 2.12), (3.75, 2.12), (3.75, 3.20), (1.95, 3.18)], [(3.98, 2.12), (7.0, 2.12), (6.15, 3.12), (3.98, 3.20)]):
    fa.add([at(x, y, .10) for x, y in w], [c_("#40525e")] * 2 + [c_("#a9c0c6")] * 2, [(0, 1, 2, 3)])
fa.add([at(3.82, .75, .10), at(3.88, .75, .10), at(3.88, 2.05, .10), at(3.82, 2.05, .10)], [c_("#7c5a2c")] * 4, [(0, 1, 2, 3)])
fa.add([at(0, 1.02, .10), at(9.36, 1.02, .10), at(9.36, 1.16, .10), at(0, 1.16, .10)], [c_("#8d6530")] * 4, [(0, 1, 2, 3)])
fa.add([at(9.0, 1.35, .10), at(9.36, 1.35, .10), at(9.30, 1.72, .10), at(8.85, 1.72, .10)], [c_("#f4ead0")] * 4, [(0, 1, 2, 3)])
fa.add([at(.05, 1.35, .10), at(.32, 1.35, .10), at(.30, 1.80, .10), at(.12, 1.80, .10)], [c_("#a8483a")] * 4, [(0, 1, 2, 3)])
for x in (1.9, 7.5):
    for q, col, z in ((1.02, "#5e4526", .06), (.86, "#2c2d35", .14), (.50, "#b9b6ab", .20), (.17, "#5b5d64", .26)):
        fa.add([at(x, .80, z)] + [at(x + cos(tau * i / 16) * q, max(.06, .80 + sin(tau * i / 16) * q), z) for i in range(16)], [c_(col)] * 17, [(0, 1 + i, 1 + (i + 1) % 16) for i in range(16)])
# a pillar box, a lamp,
px0, pz0 = -10.4, -25.4
for x0, x1, y0, y1, c0, c1, z in ((-.55, .55, 0, .3, "#2b2a30", "#3a3438", 0), (-.48, .48, .3, 3.3, "#8a2f29", "#bd4a3a", 0), (.12, .48, .3, 3.3, "#74272a", "#963a33", .06), (-.60, .60, 3.3, 3.55, "#a83e33", "#d9664e", .10), (-.30, .30, 2.70, 2.84, "#26222a", "#26222a", .12), (-.22, .22, 1.7, 2.4, "#efe6d0", "#efe6d0", .12)):
    flat4(lambda a, b, d: s_(px0 + a, b, pz0 + d), x0, x1, y0, y1, haze(c0, .14), haze(c1, .14), z)
fa.add([s_(px0 + cos(math.pi * i / 8) * .60, 3.55 + sin(math.pi * i / 8) * .42, pz0 + .10) for i in range(9)], [haze("#d9664e", .14)] * 9, [tuple(range(9))])
for x, z in ((-13.2, -24.9), (15.0, -24.9)):
    flat4(lambda a, b, d: s_(x + a, b, z + d), -.17, .17, 0, 12.2, haze("#414a4b", .16), haze("#5c6766", .16))
    flat4(lambda a, b, d: s_(x + a, b, z + d), -.32, .32, 0, 1.6, haze("#3b4344", .16), haze("#4d5756", .16), .06)
    fa.add([s_(x + a, b, z + .06) for a, b in ((-.17, 11.9), (.17, 12.2), (1.8, 12.75), (1.8, 12.95), (-.05, 12.5))], [haze("#5c6766", .16)] * 5, [(0, 1, 2, 3, 4)])
    fa.add([s_(x + a, b, z + .10) for a, b in ((1.2, 12.55), (2.7, 12.62), (2.5, 13.0), (1.35, 12.98))], [haze("#4d5756", .16)] * 4, [(0, 1, 2, 3)])
    shine([s_(x + a, b, z + .14) for a, b in ((1.28, 12.42), (2.62, 12.48), (2.55, 12.72), (1.36, 12.66))], [(1.3, .72, .34)] * 4, [(0, 1, 2, 3)])      # they have just come on
# two trees on this side, whose leaves are out,
for x, z, tall, rad in ((12.6, -11.6, 9.6, 4.3), (-9.4, -11.4, 9.0, 4.0)):
    fa.add([g_(x - .42, 0, z), g_(x + .42, 0, z), g_(x + .26, tall * .75, z), g_(x - .20, tall * .75, z)], ["#5f5044", "#4d4038", "#6d5c4c", "#7d6b58"], [(0, 1, 2, 3)])
    for dx, y in ((-1.9, .72), (1.7, .80)):
        fa.add([g_(x - .16, tall * .42, z + .08), g_(x + .16, tall * .40, z + .08), g_(x + dx, tall * y, z + .08)], ["#6d5c4c", "#574a3f", "#6d5c4c"], [(0, 1, 2)])
    for dx, dy, k in ((-1.9, -.3, .62), (1.9, .1, .62), (0, 1.0, .80)):
        fa.crown(g_(x + dx, tall + dy, z + .3 + k), eye, rad * k, "#48673a", "#b3c46e", .9, 8, 8, .06)
# and on a wall across the road, somebody who is looking straight at you.
ox, oy, oz = 1.55, 1.95, -27.05
for k, (shape, c) in enumerate((([(-.42, 0), (.40, 0), (.42, .35), (.30, .80), (.20, 1.05), (-.16, 1.05), (-.32, .60)], "#2b2a33"), ([(.02 + cos(tau * i / 12) * .29, 1.24 + sin(tau * i / 12) * .25) for i in range(12)], "#2f2e38"),
                 ([(-.25, 1.34), (-.05, 1.44), (-.21, 1.66)], "#2b2a33"), ([(.09, 1.44), (.29, 1.34), (.25, 1.66)], "#2b2a33"), ([(.36, .02), (.44, .02), (.66, -.62), (.60, -.95), (.50, -.93), (.54, -.62)], "#2b2a33"))):
    fa.add([s_(ox + a, oy + b, oz + .02 * k) for a, b in shape], [haze(c, .10)] * len(shape), [tuple(range(len(shape)))])
for x in (-.09, .13):
    shine([s_(ox + x + a, oy + 1.26 + b, oz + .1) for a, b in ((-.055, 0), (0, -.045), (.055, 0), (0, .045))], ["#e6cf6a"] * 4, [(0, 1, 2, 3)])
# Clouds, cut out with scissors.
for x, y, z, wide, seed in ((-7.5, 25.0, -30, 7.5, 1), (9.5, 21.5, -31, 9.5, 2), (1.5, 30.5, -25, 6.5, 3)):
    own = random.Random(seed)
    puffs = [(wide * (i / 4 - .5) * .72, wide * (.11 + .09 * sin(math.pi * (i + .5) / 5)) * own.uniform(.88, 1.12)) for i in range(5)]
    left, right = puffs[0][0] - puffs[0][1], puffs[-1][0] + puffs[-1][1]
    hull = [(a, max([.05] + [math.sqrt(max(0, q * q - (a - c) ** 2)) for c, q in puffs])) for a in (left + (right - left) * k / 44 for k in range(45))]
    base_ = [(a, -.12 * sin(a * 1.3) - .1) for a, _ in hull]
    # The sun is under them by now.
    shine([g_(x + a, y + b, z) for a, b in hull + base_], [mix("#8f6a9a", "#c98098", min(1, .2 + b / wide * 1.2)) for _, b in hull] + [rgb("#ffa87c")] * len(hull), [(i, i + 1, i + 1 + len(hull), i + len(hull)) for i in range(len(hull) - 1)])
fa.colours = [c if i in lit else evening(p, c) for i, (p, c) in enumerate(zip(fa.points, fa.colours))]
fa.done()
r.rig["materials"]["sky_evening"]["props"].update({"_Moon": "#ffcf8a*2.4", "_MoonAt": [*(round(-v, 4) for v in sun_way()), .052]})

# Nearer: a branch with this year's leaves, and on it a cage of peanuts.
FX, FY, FZ = 3.95, 3.85, -1.75
br = r.part("branch", loose=True, lm=0)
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
r.light(tuple(wm @ V((1.0, 6.4, .02))), "#ffb27a", .7, 6, bulb=.3)

# The sun, where it can be seen to come in.
bm_ = r.part("sunbeam", loose=True, lm=0)
for x in (WIDE * .27, WIDE * .73):
    a = wm @ V((x, 4.45, .10))
    into(bm_, basis(a, a + sun_way()) @ place((0, 0, 0), (90, 0, 0)), lambda: bm_.lathe([(1.02 + .10 * t, 6.4 * t) for t in (0, .1, .3, .6, 1)], (0, 0, 0), "shaft", 40, caps=False, scale=(1, 1, 1.45)))
r.spot("seat", tuple(wm @ V((3.42, SILL + .03, DEEP + OUT - .52))), (0, wyaw, 0), name="sill_seat", lie=True, text="Lie in the last of the sun")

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
po_ = r.part("porch_pompom", tuple(place((-1.38, 0, -.50), (0, 14, 0)) @ V((.105, .572, -.085))), porch=True, loose=True, swing=dict(sounds=["cloth_0", "CatTower/jingle"], volume=.35, stiffness=14, damping=.7, push=30, limit=50))
po_.tube([(0, 0, 0), (0, -.20, 0)], .0025, "yarn", 5, colour="#e9dfc8")
ball_of_hair(po_, (0, -.235, 0), .045, OCHRE, 280)

# -- light, air, and where people arrive ------------------------------------------------------------------------
way = sun_way()
centre = wm @ V((WIDE / 2, (SILL + HEAD) / 2, 0))
far = centre - way * 46
r.light(tuple(far), "#ff9a4c", 10.5, 190, "spot", rot=(-math.degrees(math.asin(way.y)), math.degrees(math.atan2(way.x, way.z)), 0), angle=16, bulb=.45, look=330)
r.light(tuple(wm @ V((WIDE / 2, (SILL + HEAD) / 2 - .5, .12))), "#c79ab8", 1.15, 17, "area", rot=(4, wyaw, 0), size=(WIDE - .6, HEAD - SILL - 1.8), look=12)
r.light((-.4, 7.4, 4.4), "#eab0a6", 1.15, 15, bulb=.8)
r.light((3.3, 5.4, 2.4), "#e6acae", .75, 11, bulb=.7)
r.light((-3.0, 5.2, 10.4), "#ffbc8e", .85, 9, bulb=.6)
r.light((-2.4, 2.9, 1.5), "#ffc490", .45, 6, bulb=.5)

f.home_mat(r, (0, .004, 1.22), 0, "velvet_green", "brass_dull")
r.spawn((0, 0, 1.95))
r.spot("sound", tuple(wm @ V((WIDE / 2, 4.6, -.6))), name="garden", clip="CatTower/loop_birds", volume=.17, reach=17, near=3)
r.spot("sound", tuple(wm @ V((WIDE / 2, 4.6, -.6))), name="evening", clip="loop_evening", volume=.24, reach=17, near=3)
r.spot("sound", tuple(wm @ V((WIDE / 2, 4.6, -.6))), name="street", clip="CatTower/loop_flat", volume=.18, reach=17, near=3)
r.spot("bits", (2.1, 2.6, 6.9), name="sunbeam", of="motes", size=[4.2, 4.2, 4.2], rate=16)
r.spot("probe", (.6, 2.3, 5.2), size=[13.4, 10.2, 13.6], centre=[0, 2.7, 1.5], resolution=256)
r.air(ambient="#8d7a80", bounds=((.6, 4.9, 6.6), (13.8, 10.4, 14.2)))
r.sky(58, "sky_evening", .75, (0, -6, 6), segments=32).rig["lm"] = .015
r.save()
