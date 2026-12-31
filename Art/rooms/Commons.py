"""What the friends put in Pixel's building. The building itself is Assets/Scenes/Carre_Commons.unity;
here the middle of the dome is x = z = 0 and the ground floor is at y = 0.4475.

Pixel laid out the four corners in plain blocks. The furniture here stands where those blocks stood, in the same colours,
and dist/commons-replace.json says which of them it takes the place of."""
import itertools
import math
import pathlib
import random
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import crockery
import flora
import furniture as f
from kit import Room, mix, place, through
from usagi import bunny, star
from mathutils import Matrix, Vector, noise
from mathutils.kdtree import KDTree

r = Room("Commons", seed=9, finest=.014, tidy=True)
r.rig["dressing"] = True
rng = r.random
G, L1, L2 = .4475, 4.9475, 9.4475
RUG = .474                          # the top of the inlaid floors in the four corners
ROOF = 4.655                        # and the ceiling over them
WALL = 19.908                       # the end walls of the four corners
PANEL = 9.818                       # the painted panels along their inner walls
HUNG = PANEL - .030                 # and what is before them: they are upholstered
foliage = flora.foliage(r, sway=.02)
r.mat("group_art", "#ffffff", shader="Painting", tex="group_art", gloss=.35, relief=False)
r.mat("plush", "#ffffff", tex="teddy", tile=.11, gloss=.04, wrap=.7, relief=.7)
felt = lambda c: mix("#000000", c, .68)     # what is of the same stuff and yet no toy: as dark as it is meant to be
r.mat("ceri_pink", "#ff9fc0", tex="cloth", tile=.4, gloss=.1, wrap=.6)
r.mat("lounge", "#ffffff", tex="lounge", tile=.80, gloss=.06, wrap=.35)
r.mat("lounge_band", "#ffffff", tex="carpet", tile=.70, gloss=.05, wrap=.35)
r.mat("lounge_velvet", "#ffffff", tex="cloth", tile=.46, gloss=.16, wrap=.75)
r.mat("enamel", "#ffffff", gloss=.75)
r.mat("lacquer", "#ffffff", gloss=.5)
r.mat("tile_wall", "#d9efe6", tex="tiles", tile=.8, gloss=.75)
r.mat("towel", "#ffffff", tex="cloth", tile=.4, gloss=.1, wrap=.6, twosided=True)
r.mat("bread", "#ffffff", tex="bakery", gloss=.24, wrap=.5)      # four pictures in one: flaky crust, loaf crust, crumb, and a plain white corner
PLAIN = (.91, .34)                  # that corner, for what is only the colour of bread
r.mat("choc", "#4a2a1c", gloss=.5)
r.mat("cream", "#fff4e2", gloss=.4)
r.mat("lamp_glass", "#fff3dc", glow="#ffcf93", power=.85, gloss=.5)
r.mat("moon", "#a89a7c", glow="#ffe0a8", power=.36, gloss=.2)
r.mat("deco_glass", "#dff3ff", glow="#9fd0f0", power=.55, gloss=.6)
r.mat("neon_pink", "#ffd3e6", glow="#ff4f9a", power=1.0)
r.mat("neon_teal", "#d6fffb", glow="#2fe0cf", power=.9)
r.mat("ember", "#3a1a10", glow="#ff5a18", power=.8, gloss=.1)
r.mat("brick", "#ffffff", tex="skim", tile=.9, gloss=.1)
r.mat("board", "#ffffff", gloss=.2)
r.mat("backstage", "#160f0c", gloss=.05)
r.mat("backstage_glow", "#ffcf8a", glow="#ffb35c", power=.95)
r.mat("crt", "#0b1020", gloss=.9)
r.mat("rope", "#d6bd8e", tex="cloth", tile=.16, gloss=.06, wrap=.5)
r.mat("ribbon_", "#c23343", gloss=.4, twosided=True)
r.mat("loam", "#8a6a54", tex="forest", tile=.55, gloss=.04)

NW, NE, SW, SE = (-1, 1), (1, 1), (-1, -1), (1, -1)
CREAM, CORAL, SEA, CLAY, GREEN, BLUE, MINT, PINK, GOLD = "#fff0d0", "#ec6650", "#309488", "#c96a44", "#226958", "#477cea", "#66e8cd", "#fd66a2", "#eabc68"
GRAIN = dict(uv="box", spin_uv=1)   # for wood that stands up


# -- ways of making things ----------------------------------------------------------------------------
def into(p, m, make):
    """Runs make(p), then moves whatever it added by m, so that a thing can be made at the origin and put down anywhere."""
    n = len(p.bm.verts)
    make(p)
    for v in itertools.islice(p.bm.verts, n, None):
        v.co = m @ v.co


def corner(q, at, yaw=0):
    """In the corner q, at x and z (both given as if it were the north-east one)."""
    return place((at[0] * q[0], at[1], at[2] * q[1]), (0, yaw, 0))


def facing(q, wall):
    """The yaw that looks out from the inner wall along x, from the one along z, or from between them."""
    return {"x": 180 if q[1] > 0 else 0, "z": -90 if q[0] > 0 else 90, "both": math.degrees(math.atan2(-q[0], -q[1]))}[wall]


def puff(p, size, at=(0, 0, 0), mat="soft", rot=(0, 0, 0), r=.05, crown=(0, .015, 0), mid=1, but=(), round_=False, **kw):
    """A box that has been stuffed: round edges, and faces that swell. but: sides nobody can see, as (axis, sign).
    round_: twice the steps round an edge, for one that is seen against the light."""
    H = [s / 2 for s in size]
    b = bmesh.new()

    def stops(h):
        k = min(r, h * .98)
        more = [-h + .586 * k] if round_ else []        # halfway round, by the angle
        return [-h, *more, *(-h + k + (2 * h - 2 * k) * i / (mid + 1) for i in range(mid + 2)), *(-v for v in more), h]
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            if (a, s) in but:
                continue
            grid = []
            for x in stops(H[u]):
                row = []
                for y in stops(H[v]):
                    q = Vector((0, 0, 0))
                    q[a], q[u], q[v] = s * H[a], x, y
                    core = Vector([max(-(H[i] - min(r, H[i] * .98)), min(H[i] - min(r, H[i] * .98), q[i])) for i in range(3)])
                    d = q - core
                    q = core + Vector([d[i] / max(d.length, 1e-9) * min(r, H[i] * .98) for i in range(3)])
                    q[a] += s * crown[a] * (1 - (x / H[u]) ** 2) * (1 - (y / H[v]) ** 2)
                    row.append(b.verts.new(q))
                grid.append(row)
            for i in range(len(grid) - 1):
                for j in range(len(grid[0]) - 1):
                    loop = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
                    b.faces.new(loop if s > 0 else loop[::-1])
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    return p._take(b, mat, place(at, rot), **kw)


def piping(p, size, at, mat, rot=(0, 0, 0), r=.05, y=1, thick=.006, **kw):
    """The cord sewn round the edge of a cushion made by puff."""
    w, d, e = size[0] / 2 - r * .29, size[2] / 2 - r * .29, r * .8
    m = place(at, rot)
    pts = [(sx * (w - e) + e * math.cos(a), y * (size[1] / 2 - r * .29), sz * (d - e) + e * math.sin(a))
           for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in (math.radians(a0 + k) for k in (0, 45, 90))]
    p.tube([tuple(m @ Vector(q)) for q in pts + pts[:1]], thick, mat, seg=3, caps=False, **kw)


def pillow(p, at, size, mat, rot=(0, 0, 0), fat=.36, n=6, cord=None, cord_seg=5, full=.42, **kw):
    """A square cushion: four pinched corners and a full middle. cord: the colour of what is sewn round its edge. full: under .5 it is
    as tight as a mattress, over it a thing to put behind a back, creased where its corners are drawn in."""
    m = place(at, rot)
    ease = lambda t: math.sin((t - .5) * math.pi)
    for s in (-1, 1):
        def point(u, v, s=s):
            a, b = ease(u), ease(v)
            pinch = 1 - .10 * (1 - (1 - a * a) * (1 - b * b)) * (1 - abs(a * b))
            swell = max(0, (1 - a * a) * (1 - b * b)) ** full
            if full > .5:
                swell += .07 * abs(a * b) ** .5 * (1 - max(abs(a), abs(b))) * math.cos(9 * (abs(a) - abs(b))) - .10 * math.exp(-(a / .5) ** 2 - ((b - .55) / .35) ** 2) * (1 - b ** 8)
                swell += .010 / fat         # and as thick at its edge as the cord there can hide
            return m @ Vector((-s * a * size / 2 * pinch, b * size / 2 * pinch, s * size * fat / 2 * swell))
        p.sheet(point, n, n, mat, **kw)
    if cord:
        edge = [(k / n, 0) for k in range(n)] + [(1, k / n) for k in range(n)] + [(1 - k / n, 1) for k in range(n)] + [(0, 1 - k / n) for k in range(n + 1)]
        p.tube([tuple(m @ Vector((ease(u) * size / 2 * q, ease(v) * size / 2 * q, 0))) for u, v in edge for q in (.902 + .10 * abs(ease(u) * ease(v)),)], .0065, "plush", seg=cord_seg, caps=False, _smooth=True, colour=felt(cord))


def skinned(p, rings, mat, paint, lay=None, closed=True, ends=(True, True), up=None, **kw):
    """A skin over rings of points, each point with its own colour, paint(ring, point), and its own place in the picture, lay(ring, point).
    closed: a ring comes back to where it began. up: which way it faces, for what is open."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in ring] for ring in rings]
    seen = lambda c: (round(c[0], 5), round(c[1], 5), round(c[2], 5))
    dyed = {seen(v.co): paint(i, j) for i, ring in enumerate(made) for j, v in enumerate(ring)}
    n = len(made[0])

    def face(vs, at):
        g = b.faces.new(vs)
        for l, (i, j) in zip(g.loops, at):
            l[uv].uv = lay(i, j) if lay else PLAIN
    for i in range(len(made) - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            face([made[i][j], made[i][k], made[i + 1][k], made[i + 1][j]], [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)])
    if closed:
        if ends[0]:
            face(made[0][::-1], [(0, j) for j in range(n)][::-1])
        if ends[1]:
            face(made[-1], [(len(made) - 1, j) for j in range(n)])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if up and sum((g.normal.dot(Vector(up)) * g.calc_area() for g in (g for g in b.faces if g.normal_update() is None)), 0) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    return p._take(b, mat, Matrix(), uv="keep", colour=lambda c: dyed[seen(c)], **kw)


def loft(p, rings, mat, seg=12, **kw):
    """A skin over ovals: (middle, one way, the other way, half width, half depth) each."""
    b = bmesh.new()
    loops = [[b.verts.new(Vector(c) + Vector(s) * (ra * math.cos(a)) + Vector(u) * (rb * math.sin(a))) for a in (2 * math.pi * k / seg for k in range(seg))]
             for c, s, u, ra, rb in rings]
    for one, two in zip(loops, loops[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            b.faces.new([one[k], one[j], two[j], two[k]])
    b.faces.new(loops[0][::-1])
    b.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    return p._take(b, mat, Matrix(), **kw)


def slab(p, outline, push, mat, bevel=0, **kw):
    """A flat outline anywhere in space, given thickness by pushing it along."""
    b = bmesh.new()
    lo = [b.verts.new(Vector(q)) for q in outline]
    hi = [b.verts.new(Vector(q) + Vector(push)) for q in outline]
    b.faces.new(lo)
    b.faces.new(hi[::-1])
    for i in range(len(lo)):
        j = (i + 1) % len(lo)
        b.faces.new([lo[i], hi[i], hi[j], lo[j]])
    b.normal_update()
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if bevel:
        bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    b.normal_update()
    bmesh.ops.triangulate(b, faces=[f_ for f_ in b.faces if len(f_.verts) > 4])
    return p._take(b, mat, Matrix(), **kw)


def framed(p, w, h, at, mat, rail=.07, deep=.022, sunk=.012, panel=None, rot=(0, 0, 0), stile=None, **kw):
    """Joinery: two stiles, two rails and a panel let in between them. at is the middle of its back; it faces +z."""
    m = place(at, rot)
    if mat in ("lacquer", "enamel"):            # painted, so no grain to turn at the corners
        b = bmesh.new()
        ring = lambda dx, dy, z: [b.verts.new((sx * (w / 2 - dx), sy * (h / 2 - dy), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        e = rail + .004
        loops = [ring(0, 0, 0), ring(0, 0, deep - .003), ring(.003, .003, deep), ring(rail, rail, deep), ring(e, e, deep - sunk)]
        for one, two in zip(loops, loops[1:]):
            for k in range(4):
                j = (k + 1) % 4
                b.faces.new([one[k], one[j], two[j], two[k]])
        if not panel:
            b.faces.new(loops[-1])
        p._take(b, mat, m, smooth=False, **kw)
        if panel:
            p.card(w - 2 * rail, h - 2 * rail, tuple(m @ Vector((0, 0, deep - sunk + .0005))), panel, rot)
        return
    q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    stile = stile or rail
    for s in (-1, 1):
        p.box((stile, h, deep), q(s * (w - stile) / 2, 0, deep / 2), mat, rot, bevel=0, spin_uv=1, **kw)
        p.box((w - 2 * stile, rail, deep), q(0, s * (h - rail) / 2, deep / 2), mat, rot, bevel=0, **kw)
    p.box((w - 2 * stile, h - 2 * rail, deep - sunk), q(0, 0, (deep - sunk) / 2), panel or mat, rot, bevel=0, spin_uv=1, **kw)


def fielded(p, w, h, at, mat, **kw):
    """A raised panel with a bead round it, facing -z, on a surface at at."""
    x, y, z = at
    ring = lambda k, d: [(x + sx * (w / 2 - k), y + sy * (h / 2 - k), z - d) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    b = bmesh.new()
    loops = [[b.verts.new(q) for q in ring(k, d)] for k, d in ((0, -.002), (.008, .010), (.022, .001), (.075, .012))]
    for one, two in zip(loops, loops[1:]):
        for k in range(4):
            j = (k + 1) % 4
            b.faces.new([one[k], two[k], two[j], one[j]])
    b.faces.new(loops[-1][::-1])
    b.normal_update()
    if b.faces[:][-1].normal.z > 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, mat, Matrix(), smooth=False, **kw)


def rim(p, w, h, at, wide, deep, mat, **kw):
    """Four pieces of wood mitred round an opening w by h, its inner edge taken off, the same from both sides."""
    c, d = min(.010, deep * .3), deep / 2
    p.sweep([(0, c - d), (c, -d), (wide, -d), (wide, d), (c, d), (0, d - c)], [(-w / 2, h / 2, 0), (-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0)], mat, up=(0, 0, 1), closed=True, at=at, **kw)


def earth(p, at, rad, y, mat="soil", heap=.03, seg=24):
    """Earth in something round: up to y at its sides, heaped in the middle, and crumbly."""
    rows = 2
    seg = min(seg, 22)

    def point(u, v):
        a = 2 * math.pi * u
        x, z = math.cos(a) * rad * (1 - v), math.sin(a) * rad * (1 - v)
        lump = noise.noise(Vector((x * 11 + at[0], z * 11 + at[2], rad * 40)))
        return at[0] + x, at[1] + y + heap * (1 - (1 - v) ** 2) + min(.012, rad * .05) * lump * (0 < v < 1), at[2] + z
    # Round this way and inwards it faces up. The other way it is there and nobody sees it.
    p.sheet(lambda u, v: point(u, v), seg, rows, mat, colour=lambda c: mix("#c9a98c", "#ffffff", .5 + .9 * noise.noise(c * 23)))


def tub(p, at, rad, h, mat, soil="loam", seg=32, **kw):
    """A pot with some thickness to it, and earth that reaches its sides, a finger below the rim."""
    p.lathe([(rad * .62, 0), (rad * .70, .012), (rad * .955, h * .84), (rad * 1.03, h * .86), (rad * 1.04, h), (rad * .95, h), (rad * .93, h * .84)], at, mat, seg, caps=False, **kw)
    earth(p, at, rad * .950, h - .024, soil, min(.045, rad * .09), seg)
    return lambda y: rad * (.70 + .255 * (y - .012) / (h * .84 - .012))    # how wide it is at a height


# -- the picture ------------------------------------------------------------------------------------
# The first wall you pass, opposite the lift.
gx, gy, gw = -22.455, G + 2.12, 4.7
gh = gw * 9 / 16
p = r.part("group_art", (gx, gy, 0), (0, 90, 0), lm=1.5)
p.box((gw + .52, gh + .52, .03), (0, 0, .013), "deco_blue_gloss", bevel=.008)
# The picture itself is a part of its own, because you can jump into it: Art/rooms/BigWalk.py is the other side.
r.part("group_picture", (gx + .036, gy, 0), (0, 90, 0), turned=True, lm=1.5, hole=dict(way="painting", size=[gw, gh], out=2.0, down=gy - G)).card(gw, gh, (0, 0, 0), "group_art")
# A frame is one moulding, cut at forty-five degrees and joined at the corners.
MOULD = ((0, .02), (0, .052), (.018, .060), (.030, .050), (.060, .072), (.092, .078), (.110, .062), (.112, .02))
for k in range(4):
    turn_ = Matrix.Rotation(k * math.pi / 2, 4, "Z")
    a, b_ = (gw / 2, gh / 2) if k % 2 == 0 else (gh / 2, gw / 2)
    n_ = len(MOULD) - 1
    p.sheet(lambda u, v: turn_ @ Vector(((a + MOULD[round(v * n_)][0]) * (1 - 2 * u), b_ + MOULD[round(v * n_)][0], MOULD[round(v * n_)][1])), 1, n_, "brass")
for x in (-1.5, 0, 1.5):
    p.lathe([(.035, 0), (.035, .008), (.012, .014)], (x, gh / 2 + .19, .027), "brass", 12, (90, 0, 0))
    p.curve([(x, gh / 2 + .19, .03), (x, gh / 2 + .30, .10), (x, gh / 2 + .33, .24), (x, gh / 2 + .30, .36)], .008, "brass", seg=6, steps=2)
    p.lathe([(0, -.26), (.034, -.245), (.034, .245), (0, .26)], (x, gh / 2 + .285, .37), "brass", 14, (0, 0, 90))
    p.box((.44, .012, .034), (x, gh / 2 + .252, .366), "lamp_glass", bevel=.004)
    r.light((gx + .88, gy + gh / 2 + .22, -x), "#ffe9cc", 2.6, 5, "spot", rot=(58, -90, 0), angle=95, bulb=.2)

# The arms to either side of the tree have wall for everybody's pictures, hung as a salon would: how far along from the middle
# of the wall, how high, how wide and how tall. What is opposite is never hung the same, and where a plant stands before the
# wall nothing hangs behind it. The server says what is in each.
SALON = (((-1.25, 1.975, 1.15, .85), (-1.05, 1.10, .75, .50), (0, 1.65, .95, 1.30), (.975, 2.20, .60, .80), (1.175, 1.225, 1.00, .75)),
         ((-.15, 2.05, 1.10, .80), (0, 1.15, .80, .60), (1.00, 1.65, .80, 1.10), (1.90, 2.05, .60, .60), (1.90, 1.15, .60, .80)))
for k, (end, s, flip) in enumerate(((1, 1, 1), (1, -1, 1), (-1, 1, 1), (-1, -1, -1))):
    for letter, (x, y, w, h_) in zip("abcde", SALON[k in (1, 2)]):
        r.spot("art", (s * 4.893, G + y, end * (20.05 + flip * x)), (0, 180 + s * 90, 0), name=f"wall {k + 1} {letter}", size=[w, h_])

# -- light ------------------------------------------------------------------------------------------
# Late sun through the dome, painted by the glass, and the day's own light from the vaults.
r.light((-15, 40, 12), "#fff1da", 13, 90, "spot", rot=(math.degrees(math.atan2(39.5, math.hypot(17.5, 13.5))), math.degrees(math.atan2(17.5, -13.5)), 0), angle=27, bulb=.05, cookie="stained_x.jpg", bounce=4.0)
r.light((0, 15.4, 0), "#bcd8f2", 1.5, 40, "area", size=(11, 11), bounce=1.5)
for x, z in ((13.3, 0), (-13.3, 0), (0, 13.3), (0, -13.3)):
    r.light((x, 13.9, z), "#cfe0f5", 1.7, 30, "area", size=(12, 2.4) if x else (2.4, 12), bounce=1.4)


def chandelier(at, drop):
    """Stepped glass and brass, the shape of a cake hung upside down."""
    c = r.part("chandelier", at)
    c.lathe([(.016, -.13), (.06, -.11), (.11, -.05), (.125, 0)], (0, 0, 0), "brass", 10)
    c.tube([(0, -.10, 0), (0, -drop + .04, 0)], .014, "brass", seg=6, caps=False)
    for y in (-drop + .62, -drop * .5):
        c.lathe([(.014, y - .05), (.045, y - .02), (.045, y + .02), (.014, y + .05)], (0, 0, 0), "brass", 8, caps=False)
    for i in range(6):
        a = i * math.pi / 3
        c.tube([(math.sin(a) * .03, -drop + .62, math.cos(a) * .03), (math.sin(a) * .57, -drop + .005, math.cos(a) * .57)], .007, "brass", seg=3, caps=False)
    y = -drop
    c.lathe([(.64, y), (.05, y + .012), (0, y + .05)], (0, 0, 0), "brass", 20, caps=False)
    tiers = ((.62, .17), (.46, .17), (.30, .17), (.15, .2))
    for k, (rad, h) in enumerate(tiers):
        under = tiers[k + 1][0] * .98 if k < 3 else 0
        c.lathe([(under, y - h), (rad * .92, y - h), (rad * .985, y - h * .25), (rad, y - .006)], (0, 0, 0), "deco_glass" if k % 2 else "lamp_glass", (20, 17, 14, 10)[k], caps=False)
        c.lathe([(rad * .995, y - .02), (rad + .024, y - .008), (rad * .97, y + .012)], (0, 0, 0), "brass", (20, 17, 14, 10)[k], caps=False)
        ribs = (10, 8, 6, 4)[k]
        for i in range(ribs):
            a = math.degrees(2 * math.pi * i / ribs)
            c.box((.012, h - .01, .010), tuple(place((0, 0, 0), (0, a, 0)) @ Vector((0, y - h / 2 - .002, rad * .962 + .004))), "brass", (math.degrees(math.atan2(rad * .08, h)), a, 0), bevel=0)
        y -= h
    c.lathe([(0, y - .10), (.018, y - .085), (.012, y - .06), (.04, y - .035), (.045, y - .015), (.13, y + .004)], (0, 0, 0), "brass", 10, caps=False)
    r.light((at[0], at[1] + y - .3, at[2]), "#ffd6a0", 5.5, 13, bulb=.35)


# Each hangs from a rib of the vault: there is nothing between the ribs but glass.
for x, z in ((15, 0), (-15, 0), (0, 15), (0, -15)):
    chandelier((x, 14.906, z), 6.146)
for y, lid in ((G, 4.70), (L1, 9.155), (L2, 13.655)):
    # A shallow bowl on three chains, under each crossing.
    bw = r.part("bowl", (0, lid, 0))
    for x, z in ((21.2, 0), (-21.2, 0), (0, 21.2), (0, -21.2)):
        def bowl(b):
            b.lathe([(.06, -.045), (.10, 0)], (0, 0, 0), "brass", 9)
            for i in range(3):
                a = i * 2.0944
                b.tube([(math.sin(a) * .05, -.03, math.cos(a) * .05), (math.sin(a) * .325, -.30, math.cos(a) * .325)], .007, "brass", seg=3, caps=False)
            b.lathe([(0, -.468), (.02, -.45), (.03, -.43)], (0, 0, 0), "brass", 8, caps=False)
            b.lathe([(0, -.435), (.15, -.42), (.27, -.375), (.335, -.30)], (0, 0, 0), "lamp_glass", 12, caps=False)
            b.lathe([(.326, -.315), (.348, -.300), (.05, -.294)], (0, 0, 0), "brass", 12, caps=False)
        into(bw, place((x, 0, z)), bowl)
        r.light((x, lid - .85, z), "#ffdfb8", 3.0, 9, bulb=.3)
# The ends of the ground floor's arms, which nothing else reaches.
for at in ((-20.7, 0), (.3, 22.4), (-.3, -22.4), (20.3, 3.3), (20.3, -3.3)):
    r.light((at[0], G + 2.7, at[1]), "#ffe4c4", 2.6, 7.5, bulb=.35)


def pendant(p):
    """Hangs from the ceiling at its own origin: a cap of brass in two steps, and under it a drum of opal glass in two more."""
    fine, p.finest = p.finest, 0        # there are two dozen: eighteen sides, and no more
    p.lathe([(.012, -.080), (.052, -.055), (.080, -.016), (.080, 0)], (0, 0, 0), "brass", 10, caps=False)
    p.tube([(0, -.07, 0), (0, -1.00, 0)], .011, "ink", seg=5, caps=False)
    p.lathe([(.290, -1.194), (.358, -1.200), (.352, -1.128), (.216, -1.106), (.206, -1.052), (.030, -1.020), (.010, -.960)], (0, 0, 0), "brass", 18, caps=False)
    p.lathe([(0, -1.372), (.165, -1.360), (.176, -1.322), (.270, -1.304), (.300, -1.192)], (0, 0, 0), "lamp_glass", 18, caps=False)
    p.lathe([(0, -1.396), (.017, -1.384), (.011, -1.366)], (0, 0, 0), "brass", 7, caps=False)
    p.finest = fine


# One pendant over the middle of each bay, and the light each gives.
for q, tint in ((SW, "#ffc98a"), (SE, "#e9a8ff"), (NE, "#ffd2a0"), (NW, "#ffe2b8")):
    p = r.part("pendants", (0, ROOF, 0))
    for x, z in ((13.5, 7.45), (17.5, 7.45), (10.442, 9.028), (9.028, 10.442), (7.45, 13.5), (7.45, 17.5)):
        into(p, place((x * q[0], 0, z * q[1])), pendant)
    for x, z in ((15.3, 7.6), (7.6, 15.3), (9.4, 9.4)):
        r.light((x * q[0], G + 2.0, z * q[1]), tint, 3.6, 8.5, bulb=.3)
for sz in (-1, 1):      # the stairs: one in front of each landing's moon, and one at the top
    for y, z in ((G + 4.2, 27.6), (L1 + 4.2, 27.6), (L2 + 3.2, 24.6)):
        r.light((0, y, sz * z), "#ffe0bb", 2.0, 8, bulb=.35)

# -- front doors ------------------------------------------------------------------------------------
LOWER = ((-5.20, -15.10), (-7.91, -7.91), (-15.10, -5.20), (15.10, -5.20), (7.91, -7.91), (5.20, -15.10), (5.20, 15.10), (7.91, 7.91), (15.10, 5.20), (-15.10, 5.20), (-7.91, 7.91), (-5.20, 15.10))
UPPER = ((-4.40, -14.70), (-7.11, -7.11), (-14.70, -4.40), (14.70, -4.40), (7.11, -7.11), (4.40, -14.70), (4.40, 14.70), (7.11, 7.11), (14.70, 4.40), (-14.70, 4.40), (-7.11, 7.11), (-4.40, 14.70))
YAW = (-90, 225, 180, 180, 135, 90, 90, 45, 0, 0, -45, -90)
DOORS = {f"L{k + 1}-{i + 1:02}": ((x, (L1, L2)[k], z), YAW[i]) for k, row in enumerate((LOWER, UPPER)) for i, (x, z) in enumerate(row)}
PHANTOM = "L2-09"


def leaf(p, x0, colour):
    """A front door, its hinges at x0, facing out over the gallery (-z)."""
    w, h = 1.50, 3.08
    c = x0 + w / 2 if x0 < 0 else x0 - w / 2
    if x0 == 0:
        c = w / 2
    s_ = 1 if x0 <= 0 else -1          # which way the handle is from the hinges
    k = dict(colour=colour)
    p.box((w, h, .05), (c, h / 2 + .005, 0), "lacquer", bevel=0, **k)
    for y, hh in ((.66, .72), (1.70, 1.06)):
        for s in (-1, 1):
            fielded(p, .58, hh, (c + s * .345, y, -.025), "lacquer", **k)
    fielded(p, 1.27, .56, (c, 2.67, -.025), "lacquer", **k)
    for i in range(5):                 # sun coming up behind it
        a = math.radians((i - 2) * 27)
        p.box((.018, .30 - .035 * abs(i - 2), .012), (c + math.sin(a) * .27, 2.44 + math.cos(a) * .27, -.043), "brass", (0, 0, -math.degrees(a)), bevel=0)
    p.lathe([(.085, 0), (0, .014)], (c, 2.455, -.036), "brass", 10, (-90, 0, 0), caps=False)
    p.card(1.38, .20, (c, .115, -.0305), "brass", (0, 180, 0))
    # the lock: a plate, a knob, and a keyhole under it
    kx_ = c + s_ * (w / 2 - .075)
    p.box((.062, .24, .008), (kx_, 1.03, -.029), "brass", bevel=0)
    p.lathe([(.013, 0), (.013, .022), (.034, .042), (0, .061)], (kx_, 1.06, -.031), "brass", 10, (-90, 0, 0), caps=False)
    p.lathe([(.008, 0), (0, .0015)], (kx_, .965, -.0325), "ink", 8, (-90, 0, 0), caps=False)
    # a knocker on the middle rail
    p.lathe([(.034, 0), (.026, .018), (0, .028)], (c, 1.60, -.025), "brass", 7, (-90, 0, 0), caps=False)
    ring = [(c + math.sin(a) * .058, 1.542 + math.cos(a) * .058, -.047 + .006 * math.cos(a)) for a in (2 * math.pi * i / 7 for i in range(8))]
    p.tube(ring, .0085, "brass", seg=3, caps=False)
    p.lathe([(.014, 0), (0, .013)], (c, 1.484, -.025), "brass", 6, (-90, 0, 0), caps=False)
    p.box((.24, .055, .010), (c, 1.095, -.030), "brass", bevel=0)
    p.card(.17, .012, (c, 1.095, -.0385), "ink", (0, 180, 0))
    for y in (.35, 1.55, 2.75):
        p.box((.016, .11, .014), (c - s_ * (w / 2 - .006), y, -.028), "brass", bevel=0)


GREEN_, BLUE_ = "#1f5b4c", "#143a5c"
lamps = {n: r.part("sconce", (0, y, 0)) for n, y in (("1", L1), ("2", L2))}


def sconce(p, n=12):
    """Its back is on the wall, which is 10 cm out from the middle of the doorway."""
    slab(p, [(-.035, -.20, 0), (.035, -.20, 0), (.035, .16, 0), (0, .25, 0), (-.035, .16, 0)], (0, 0, -.016), "brass")
    p.tube([(0, -.10, -.012), (0, -.10, -.075)], .009, "brass", seg=4, caps=False)
    fine, p.finest = p.finest, 0
    p.lathe([(0, -.158), (.027, -.120), (.041, -.086)], (0, 0, -.085), "brass", n, caps=False)
    p.lathe([(.035, -.092), (.054, .030), (.071, .138), (.067, .148), (0, .120)], (0, 0, -.085), "lamp_glass", n, caps=False)
    p.finest = fine


for name, (at, yaw) in DOORS.items():
    m = place(at, (0, yaw, 0))
    q = lambda x, y, z, m=m: tuple(m @ Vector((x, y, z)))
    upper = name[1] == "2"
    out = -.104 if abs(abs(at[0]) - abs(at[2])) < .1 else -.100
    for s in (-1, 1):
        x, y, z = q(s * 1.32, 2.05, out)
        into(lamps[name[1]], place((x, 2.05, z), (0, yaw, 0)), sconce)
    r.light(q(0, 2.7, -1.2), "#ffe0b8", 1.9, 6, bulb=.3)
    if name == PHANTOM:
        continue
    d = r.part("vacant " + name, q(0, 0, .02), (0, yaw, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.6, cooldown=.18))
    leaf(d, -.75, BLUE_ if upper else GREEN_)
    # What a door shuts against. Without it there is daylight down both sides.
    d.box((1.66, 3.14, .010), (0, 1.57, .036), "ink", bevel=0)

# -- where the halls end ---------------------------------------------------------------------------------
# The building's skirting, cornice and brass stop two and a half metres short of the end walls, and the first gallery's
# ceiling has a square missing in each corner. u is how far out along a hall, v how far to one side.
he = r.part("hall_end")
for hall, (along, way) in {"east": (0, 1), "west": (0, -1), "north": (1, 1), "south": (1, -1)}.items():

    def block(u, v, y, mat, side=1):
        size, mid = (u[1] - u[0], v[1] - v[0]), (way * (u[0] + u[1]) / 2, side * (v[0] + v[1]) / 2)
        he.box((size[along], y[1] - y[0], size[1 - along]), (mid[along], (y[0] + y[1]) / 2, mid[1 - along]), mat, bevel=0)

    for side in (-1, 1):
        x, z = (way, side) if along == 0 else (side, way)
        block((20, 22.47), (4.900, 4.925), (G, 4.656), "limestone", side)
        block((20, 22.47), (4.880, 4.910), (G, G + .270), "ink", side)
        block((20, 22.47), (4.880, 4.910), (4.3175, 4.576), "verdigris" if x < 0 else "walnut" if z > 0 else "deco_blue", side)
        block((20, 22.47), (4.870, 4.910), (4.576, 4.638), "brass", side)
        block((20, 21.855), (4.295, 4.385), (G, .4525), "brass", side)
        # An edge to the piece of ceiling that comes down there.
        for out, low in ((0, 4.641), (.034, 4.668)):
            block((19.545 - out, 22.47), (4.165 - out, 4.206 - out), (low, 4.699), "ivory", side)
            block((19.545 - out, 19.586 - out), (4.206 - out, 4.870), (low, 4.699), "ivory", side)
        block((19.58, 19.90), (4.2, 5.1), (9.155, 9.175), "ivory", side)
        for y0, wall in ((L1, 4.12), (L2, 3.32)):
            block((19.88, 20.003), (wall, wall + .06), (y0, y0 + 4.2075), "limestone", side)
            block((19.86, 19.89), (wall + .01, wall + .98), (y0, y0 + .270), "ink", side)
            block((19.86, 22.47), (wall - .02, wall + .01), (y0, y0 + .270), "ink", side)
        if along == 0:
            for y0, wall in ((G, 4.88), (L1, 4.10), (L2, 3.30)):
                block((22.44, 22.47), (1.05 if way > 0 else 0, wall), (y0, y0 + .270), "ink", side)
    block((21.855, 21.945), (-4.385, 4.385), (G, .4525), "brass")

# -- the lift ------------------------------------------------------------------------------------------
# Pixel's, with doors in it: two leaves of beaten brass with a kitchen garden coming up them, after the ones in the
# hotels of 1930. The frame and the canopy are the building's. PixelsBuilding.Lift answers the buttons on the plate.
lf = r.part("lift", (22.206, 0, 0), (0, -90, 0), smooth_angle=50)


def spiral(x, y, rad, turns, side, start, n=10):
    """A stem's end, curling in on itself."""
    return [(x + side * rad * (1 - .82 * k / n) * math.cos(start - turns * 2 * math.pi * k / n), y + rad * (1 - .82 * k / n) * math.sin(start - turns * 2 * math.pi * k / n)) for k in range(n + 1)]


def raised(m, high, wide, thick):
    """A leaf beaten up out of the sheet: a ridge, and two sides falling away from it."""
    lf.mesh([m @ Vector(v) for v in ((0, -high, 0), (wide, high * .1, 0), (0, high, 0), (-wide, high * .1, 0), (0, high * .1, thick))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "brass")


for stop, y0 in enumerate((G, L1, L2)):
    lf.box((1.82, 2.678, .012), (0, y0 + 1.339, .004), "ink", bevel=0)
    # The rail over the doors, with a dial on it: three floors, and a hand that has come to this one.
    lf.box((1.82, .345, .050), (0, y0 + 2.5055, .030), "brass_dull", bevel=.006)
    lf.box((1.82, .020, .070), (0, y0 + 2.335, .036), "brass", bevel=.005)
    cy = y0 + 2.455
    lf.lathe([(.160, 0), (.160, .012), (.148, .018), (.141, .010), (0, .010)], (0, cy + .055, .055), "brass", 24, (90, 0, 0), caps=False)
    lf.lathe([(.139, 0), (0, .0005)], (0, cy + .055, .0672), "ivory", 24, (90, 0, 0), caps=False)
    for k in range(3):
        a = math.radians(-52 + 52 * k)
        for j in range(k + 1):
            b = a + (j - k / 2) * .16
            lf.lathe([(.0085, 0), (.0085, .002), (0, .002)], (-math.sin(b) * .112, cy + .043 + math.cos(b) * .112, .0675), "ink", 6, (90, 0, 0), caps=False)
    a = math.radians(-52 + 52 * stop)
    lf.box((.010, .100, .003), (-math.sin(a) * .036, cy + .035 + math.cos(a) * .036, .0715), "ink", (0, 0, math.degrees(a)), bevel=0, taper=.25)
    lf.lathe([(.016, 0), (.014, .006), (0, .008)], (0, cy + .035, .069), "brass", 12, (90, 0, 0), caps=False)
    for s in (-1, 1):
        # Rays from either side of the dial.
        for k in range(5):
            lf.box((.012, .235 - .030 * k, .008), (s * (.285 + .13 * k), y0 + 2.50, .056), "brass", bevel=0)
        c = s * .4535
        lf.box((.893, 2.318, .030), (c, y0 + 1.166, .021), "brass_dull", bevel=.004)
        q = lambda x, y, z=.0365: (c + s * (x - .4465), y0 + y, z)      # x from the meeting stile outwards
        for (x, y), size in (((.028, 1.166), (.030, 2.26)), ((.865, 1.166), (.030, 2.26)), ((.4465, 2.262), (.866, .030)), ((.4465, .070), (.866, .030)), ((.4465, .300), (.800, .016))):
            lf.box((*size, .014), q(x, y, .038), "brass", bevel=0)
        for k in range(6):
            lf.box((.085, .150, .010), q(.135 + .125 * k, .185, .038), "brass", bevel=0)
        # Half a sun coming up, and then everything it is good for.
        lf.lathe([(.105, 0), (.098, .012), (.080, .016), (.074, .008), (0, .012)], q(.4465, .335), "brass", 20, (90, 0, 0), caps=False)
        for k in range(9):
            a = math.radians(-80 + 20 * k)
            lf.box((.017, .15 if k % 2 else .20, .012), q(.4465 + math.sin(a) * (.20 if k % 2 else .225), .335 + max(0, math.cos(a)) * (.20 if k % 2 else .225), .038), "brass", (0, 0, -s * math.degrees(a)), bevel=0, taper=1.7)
        n_ = 7 if stop else 10             # upstairs nobody waits for it
        rows = [[(.4465, .56), (.44, .95), (.4465, 1.40), (.4465, 1.72)]]
        for side in (-1, 1):
            rows += [[(.4465 + side * .02, .55), (.4465 + side * .06, .95), (.4465 + side * .09, 1.35)] + spiral(.4465 + side * .215, 1.70, .125, .95, side, math.pi, n_),
                     [(.4465 + side * .05, .53), (.4465 + side * .15, .74), (.4465 + side * .195, .98)] + spiral(.4465 + side * .295, 1.16, .100, .95, side, math.pi, n_),
                     [(.4465 + side * .09, .50), (.4465 + side * .20, .58)] + spiral(.4465 + side * .30, .72, .080, .9, side, math.pi * 1.15, n_)]
        for row in rows:
            n = len(row)
            lf.tube([q(x, y, .0365) for x, y in row], [.0135 - .0075 * k / n for k in range(n)], "brass", seg=4, caps=False)
        # Leaves up the middle stem, and a carrot standing on its head at the top.
        for k in range(6):
            side, y = (1 if k % 2 else -1), .72 + .155 * k
            raised(place(q(.4465 + side * .052, y + .055), (0, 0, -s * side * 34)), .066, .022, .012)
        lf.lathe([(0, -.17), (.018, -.12), (.034, -.03), (.036, .02), (.022, .048), (0, .052)], q(.4465, 1.90), "brass", 12, caps=False, scale=(1, 1, .5))
        for a in (-34, -12, 12, 34):
            raised(place(q(.4465 + math.sin(math.radians(a)) * .085, 1.94 + math.cos(math.radians(a)) * .085), (0, 0, -s * a)), .080, .017, .011)
    # The plate of buttons, on the wall to the right, which is a quarter of a metre further back.
    px, py, pz = -1.34, y0 + 1.19, -.2535
    lf.box((.150, .500, .012), (px, py, pz + .006), "brass", bevel=.005)
    lf.box((.118, .468, .006), (px, py, pz + .0125), "brass_dull", bevel=.002)
    for k in range(3):
        y = py - .135 + .135 * k
        lf.lathe([(.044, 0), (.044, .008), (.037, .013), (.034, .008)], (px, y, pz + .015), "brass", 14, (90, 0, 0), caps=False)
        lf.lathe([(.0335, 0), (.0335, .012), (.028, .016), (0, .017)], (px, y, pz + .015), "lamp_glass" if k == stop else "ivory", 14, (90, 0, 0), caps=False)
        for j in range(k + 1):
            lf.lathe([(.0052, 0), (0, .0012)], (px + (j - k / 2) * .017, y, pz + .0318), "ink", 6, (90, 0, 0), caps=False)
    # And one that was put in later, for whoever works here. DevRoom.cs answers it.
    lf.box((.070, .070, .006), (px, py - .305, pz + .003), "brass_dull", bevel=0)
    lf.lathe([(.020, 0), (.020, .009), (0, .011)], (px, py - .305, pz + .006), "ink", 12, (90, 0, 0), caps=False)
# Upstairs one steps out facing a wall, and there was no light. Now there are two, with the number of the floor between.
for stop, y0, end in ((1, L1, 2.0), (2, L2, 1.35)):
    for s in (-1, 1):
        into(lamps[str(stop)], place((20.079, 2.05, s * end * .62), (0, -90, 0)), sconce)
        r.light((20.65, y0 + 2.35, s * end * .75), "#ffe0b8", 1.5, 5, bulb=.2)
    fl = r.part("floor_mark", (20.079, y0 + 1.72, 0), (0, 90, 0), touch=dict(sounds=["ding"], volume=.3, burst="stars", count=3))
    fl.lathe([(.46, 0), (.46, .020), (.435, .030), (.42, .012), (0, .012)], (0, 0, 0), "brass", 32, (90, 0, 0), caps=False)
    fl.lathe([(.426, .0165), (0, .0168)], (0, 0, 0), "verdigris_gloss" if stop == 1 else "velvet_blue", 32, (90, 0, 0), caps=False)
    for k in range(stop + 1):
        # As many hares as there are floors, going round after one another.
        a = math.radians(360 * k / (stop + 1))
        fl.lathe([(.105, 0), (.098, .014), (0, .022)], (math.sin(a) * .20, math.cos(a) * .20, .0165), "brass", 20, (90, 0, 0), caps=False)
        for e in (-.34, .34):
            fl.ball(1, (math.sin(a) * .20 + math.sin(a + e) * .135, math.cos(a) * .20 + math.cos(a + e) * .135, .021), "brass", (.022, .066, .011), 10, (0, 0, -math.degrees(a + e * .7)))

# -- don't look at that -------------------------------------------------------------------------------
at, yaw = DOORS[PHANTOM]
m = place(at, (0, yaw, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
back = r.part("backstage", at, (0, yaw, 0))
for size, c in (((2.0, 3.5, .05), (0, 1.7, 1.5)), ((.05, 3.5, 1.4), (-1.0, 1.7, .85)), ((.05, 3.5, 1.4), (1.0, 1.7, .85)), ((2.0, .05, 1.4), (0, 3.4, .85)), ((2.0, .05, 1.5), (0, -.02, .85))):
    back.box(size, c, "backstage", bevel=0)
glow = r.part("backstage_glow", q(0, 0, 1.44), (0, yaw, 0), loose=True)
glow.card(1.9, 3.2, (0, 1.6, .026), "backstage_glow", (0, 180, 0))
# Somebody is conducting. It is only ever a shape.
sh = lambda x, y, rad, sc=(1, 1, .1): glow.ball(rad, (x, y, .02), "black", sc, 12)
sh(.18, 1.62, .11); sh(.18, 1.25, .2, (.9, 1.5, .1)); sh(.18, .75, .2, (.8, 2.2, .1))
glow.tube([(.05, 1.4, .02), (-.2, 1.55, .02), (-.38, 1.85, .02), (-.52, 2.15, .02)], [.05, .04, .03, .006], "black", seg=6)
glow.tube([(.3, 1.4, .02), (.52, 1.3, .02), (.62, 1.5, .02)], [.05, .04, .03], "black", seg=6)
hinge = q(-.75, 0, .02)
d = r.part("phantom_door", hinge, (0, yaw, 0), turned=True, shy=dict(ajar=22, clip="loop_orchestra", volume=.6, reach=11, mark=[.75, 1.5, -.25], nerve=7, sliver="backstage_glow",
           light=dict(colour="#ffb760", power=3, reach=5, at=[0, .2, 1.1], bulb=.3)))
leaf(d, 0, BLUE_)
r.collider((1.5, 3.1, .1), q(0, 1.55, .05), (0, yaw, 0))

def chipped(p, x, y, z, w, h, seed, coat="#8f8a80", under="#1c1512", mat="board", m=None):
    """Where paint or enamel has let go: a patch of what is under it, on a face that looks to +z at z, with its edge showing pale."""
    own = random.Random(seed)
    m = m or Matrix()
    for k_, lift, c in ((1, .0020, coat), (.76, .0040, under)):
        p.mesh([tuple(m @ Vector((x + math.cos(a) * w / 2 * k_ * own.uniform(.6, 1.15), y + math.sin(a) * h / 2 * k_ * own.uniform(.6, 1.15), z + lift))) for a in (2 * math.pi * i / 9 for i in range(9))], [tuple(range(9))], mat, closed=False, colour=c)


# -- what grows here ----------------------------------------------------------------------------------------
# Art/rooms/Commons/make_textures.py draws each leaf flat from margin to margin; its outline is cut here, so that no edge near an eye
# is tested against a picture. A cell is where one is on that sheet: x, y, how wide and how tall.
r.mat("hall_leaf", "#ffffff", tex="hallleaf", gloss=.36, wrap=.7, sway=.02, twosided=True, relief=.8)
r.mat("fig_bark", "#ffffff", tex="figbark", tile=.46, gloss=.16)
LYRATA, ELASTICA, SWORD, LEAFLET, HEDERA, PETAL = (0, .5, .5, .5), (.5, .5, .5, .5), (0, 0, .25, .5), (.25, 0, .25, .5), (.5, .25, .25, .25), (.75, .25, .25, .25)
STALK = (.75, .12)
UP = Vector((0, 1, 0))


def towards(at, way, up=UP):
    """Puts a thing at at so that it grows along way with its face to up."""
    z = Vector(way).normalized()
    x = Vector(up).cross(z)
    x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0))
    return Matrix.Translation(Vector(at)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


def grown(p, m, points, faces, uvs, tint, sway):
    """Leaf stuff: points as they lie, faces by number, a place on the sheet and an amount of sway for each point."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    vs = [b.verts.new(m @ Vector(q)) for q in points]
    loose = {tuple(v.co): s for v, s in zip(vs, sway)}
    for f_ in faces:
        g = b.faces.new([vs[i] for i in f_])
        for l, i in zip(g.loops, f_):
            l[uv].uv = uvs[i]
    p._take(b, "hall_leaf", Matrix(), uv="keep", colour=tint, sway=lambda co: loose[tuple(co)], soft_to=80)


def blade(p, m, long, rows, cell, across=(-1, 0, 1), bend=.2, cup=.1, wave=0, twist=0, tint="#ffffff", sway=.3, phase=0):
    """A leaf along +z. rows: (how far along, half its width there in metres). It closes at the last. cup: how far its margins stand
    up, of its width; wave: how much they flap; twist: degrees from end to end."""
    cx, cy, cw, ch = cell
    points, uvs, faces, move = [], [], [], []
    n = len(across)
    for v, w in rows:
        a = math.radians(twist * v)
        for s in across if w else (0,):
            x, y = s * w, cup * w * s * s + wave * w * abs(s) * math.sin(v * 15 + phase + (1.9 if s > 0 else 0))
            points.append((x * math.cos(a) - y * math.sin(a), y * math.cos(a) + x * math.sin(a) - bend * long * v * v, long * v * (1 - .3 * bend * bend * v)))
            uvs.append((cx + cw * (.5 + .485 * s), cy + ch * (.012 + .976 * v)))
            move.append(sway * (.25 + .75 * v))
    for j in range(len(rows) - 1):
        for i in range(n - 1):
            a = j * n + i
            faces.append((a, a + n, a + 1) if not rows[j + 1][1] else (a, a + n, a + n + 1, a + 1))
        if not rows[j + 1][1]:
            faces[-(n - 1):] = [(j * n + i, (j + 1) * n, j * n + i + 1) for i in range(n - 1)]
    grown(p, m, points, faces, uvs, tint, move)


def stalk(p, points, rad, tint, seg=3, sway=.1):
    p.tube(points, rad, "hall_leaf", seg=seg, caps=False, colour=tint, sway=sway, _smooth=True, uv_all=STALK)


def strand(p, points, wide, tint, sway=.3):
    """A stem that is only seen from across the hall: a ribbon."""
    n = len(points)
    lie = [Vector(q) + Vector((s * wide * (1 if i < n - 1 else .3), 0, 0)) for i, q in enumerate(points) for s in (-1, 1)]
    grown(p, Matrix(), lie, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], [STALK] * len(lie), tint, [sway] * len(lie))


def fiddle(p, at, way, long, near, tint, own, sway=.35):
    """One leaf of Ficus lyrata: a stout stalk, a waist, and widest close to its end."""
    way = Vector(way).normalized()
    foot = Vector(at)
    neck = foot + way * long * .13
    if near:
        stalk(p, [foot, neck], long * .017, "#8f9a58", sway=sway * .2)
    else:
        strand(p, [foot, neck], long * .016, "#8f9a58", sway * .2)
    k = long * own.uniform(.29, .34)
    rows = [(0, .32), (.12, .58), (.38, .60), (.62, .94), (.80, .98), (.93, .64), (1, 0)] if near else [(0, .40), (.38, .62), (.72, 1), (.92, .66), (1, 0)]
    blade(p, towards(neck, way), long, [(v, w * k) for v, w in rows], LYRATA, bend=own.uniform(.12, .42), cup=own.uniform(.10, .30), wave=own.uniform(.05, .13),
          twist=own.uniform(-16, 16), tint=tint, sway=sway, phase=own.uniform(0, 6))


def along(line, f):
    f = min(.9999, max(0, f)) * (len(line) - 1)
    return line[int(f)].lerp(line[int(f) + 1], f % 1)


def lyre_fig(p, seed):
    """Ficus lyrata, trained to one trunk, as they are sold for halls. It stands 3.4 high; its leaves are in rounds near the ends of what
    branches it has, the old ones hanging and the new ones upright."""
    own = random.Random(seed)
    lean = own.uniform(-.13, .13)
    knots = [(0, -.06, 0), (lean * .15, .10, .01), (lean * .7, .62, .05), (lean * 1.1, 1.15, .02), (lean * .5, 1.62, -.05), (lean * .1, 2.05, -.02), (.02, 2.62, .02)]
    line, rad = through(knots, [.098, .066, .054, .050, .047, .036, .021], 4)
    # A ring now and then where a round of leaves was, and one side a little fuller than the other.
    rad = [q * (1 + (.09 if i % 5 == 3 else 0)) for i, q in enumerate(rad)]
    p.tube(line, rad, "fig_bark", seg=10, caps=False, _smooth=True)
    for i in range(5):                      # roots, going over the edge of what they were potted in
        a = i * 1.2566 + own.uniform(-.3, .3)
        q = lambda k, up: (math.sin(a) * k, up, math.cos(a) * k)
        p.tube([q(.02, .15), q(.075, .055), q(.15, .022), q(.25, -.03)], [.030, .032, .021, .008], "fig_bark", seg=6, caps=False, _smooth=True)
    limbs = [(line, .70, 17)]
    for i in range(6):
        a = i * 2.399 + seed
        f = .60 + .055 * i
        root = along(line, f)
        out = own.uniform(.44, .66) * (1.12 - .07 * i)
        up = own.uniform(.34, .52)
        end = root + Vector((math.sin(a) * out, up, math.cos(a) * out))
        knee = root.lerp(end, .45) + Vector((math.sin(a) * .07, -.05, math.cos(a) * .07))
        limb, q = through([root, root.lerp(knee, .22), knee, end], [.034, .025, .019, .011], 3)
        p.tube(limb, q, "fig_bark", seg=7, caps=False, _smooth=True)
        limbs.append((limb, .30, 13))
        if i % 2 == 0:
            b = a + own.choice((-1, 1)) * .9
            root = along(limb, .5)
            end = root + Vector((math.sin(b) * .30, .20, math.cos(b) * .30))
            twig, q = through([root, root.lerp(end, .5) - Vector((0, .02, 0)), end], [.013, .011, .008], 3)
            p.tube(twig, q, "fig_bark", seg=6, caps=False, _smooth=True)
            limbs.append((twig, .25, 9))
    for limb, first, many in limbs:
        off = own.uniform(0, 360)
        for j in range(many):
            f = first + (1 - first) * ((j + .5) / many) ** .75
            at = along(limb, f)
            t = (along(limb, min(1, f + .06)) - along(limb, f - .06)).normalized()
            side = t.cross(Vector((.3, .2, .9))).normalized()
            a = math.radians(off + 137.508 * j)
            out = side * math.cos(a) + t.cross(side) * math.sin(a)
            old = 1 - j / (many - 1)
            e = math.radians(62 - 58 * old)
            way = out * math.cos(e) + t * math.sin(e) + UP * (.10 - .42 * old)
            long = (.25 + .17 * math.sin(math.pi * min(1, .25 + old * .75))) * own.uniform(.86, 1.12)
            if at.y + way.normalized().y * long > 3.36:
                way.y -= .5
            new = max(0, .28 - old) / .28
            tint = mix(mix("#cfd4c0", "#ffffff", own.random()), "#eaffb4", .75 * new)
            fiddle(p, at, way, long * (1 - .35 * new), at.y < 1.95, tint, own, sway=.25 + .2 * f)
        tip = along(limb, 1)                # the next one, in its brown wrapper
        t = (tip - along(limb, .9)).normalized()
        stalk(p, [tip - t * .01, tip + t * .02, tip + t * .075], [.008, .009, .001], "#8a6a3e", 4, .2)


def kentia(p, tall, fronds, seed):
    """Howea forsteriana, the palm of every hotel: a ringed stem, long bare stalks, and leaflets that hang from a bowed rib."""
    own = random.Random(seed)
    stem = tall * .36
    lx = own.uniform(-.04, .04)
    path, radii = [], []
    n = 9
    for i in range(n):
        y = -.03 + stem * i / n
        w = .046 - .014 * i / n + (.012 if i == 0 else 0)
        path += [(lx * i / n, y, 0), (lx * (i + .8) / n, y + stem / n * .80, 0)]
        radii += [w * 1.10, w * .93]
    p.tube([*path, (lx, stem, 0), (lx, stem + .16, 0)], [*radii, .037, .016], "fig_bark", seg=10, caps=False, colour="#b9b58c", _smooth=True)
    for i in range(fronds):
        a = math.radians(i * 137.508)
        old = 1 - i / (fronds - 1)
        d = Vector((math.sin(a), 0, math.cos(a)))
        long = tall * own.uniform(.60, .70) * (1 - .22 * (1 - old))
        rise, reach = long * (.46 + .42 * (1 - old)), long * (.72 - .42 * (1 - old))
        foot = Vector((lx, stem + .02 + .10 * (1 - old), 0)) + d * .012
        knots = [foot, foot + d * reach * .18 + UP * rise * .52, foot + d * reach * .50 + UP * rise * .92, foot + d * reach * .82 + UP * rise * .90, foot + d * reach * 1.06 + UP * rise * (.60 + .2 * (1 - old))]
        rib, q = through(knots, [.013, .0085, .0065, .0045, .0016], 2)
        stalk(p, rib, q, "#93a05a", 3, .25)
        pairs = 10
        for j in range(pairs):
            f = .36 + .62 * (j + .3) / pairs
            at = along(rib, f)
            t = (along(rib, min(1, f + .03)) - along(rib, f - .03)).normalized()
            across = UP.cross(t).normalized()
            size = long * .37 * math.sin(math.pi * (.20 + .72 * j / pairs)) ** .7
            for s in (-1, 1):
                way = across * s * .92 + t * (.42 + .9 * (j / pairs) ** 2) + UP * own.uniform(-.12, .10)
                w = .0165 * (1.05 - .35 * abs(j / pairs - .4))
                blade(p, towards(at, way, UP + d * .1), size * own.uniform(.92, 1.08), [(0, w * .55), (.48, w), (1, 0)], LEAFLET, bend=own.uniform(.35, .62) + .12 * old, cup=-.35, tint=mix("#c9d6b8", "#ffffff", own.random()), sway=.5)


def rubber(p, tall, leaves, seed):
    """Ficus elastica: three stems out of one pot, thick dark leaves on short stalks, and the next one of each in a red sheath."""
    own = random.Random(seed)
    for stem in range(3):
        a = stem * 2.094 + own.uniform(-.4, .4)
        h = tall * (1, .80, .62)[stem] * own.uniform(.94, 1.04)
        out = Vector((math.sin(a), 0, math.cos(a)))
        line, q = through([out * .05 - UP * .03, out * .085 + UP * h * .34, out * .11 + UP * h * .68, out * .17 + UP * h], [.017, .0135, .011, .007], 4)
        p.tube(line, [k * (1.10 if i % 2 else 1) for i, k in enumerate(q)], "fig_bark", seg=7, caps=False, colour="#b8b795", _smooth=True)
        many = leaves // 3
        for i in range(many):
            f = .20 + .79 * (i + .3) / many
            b = math.radians(i * 137.508 + stem * 70)
            old = 1 - i / (many - 1)
            d = Vector((math.sin(b), 0, math.cos(b))) + UP * (1.05 - 1.15 * old + own.uniform(-.1, .1))
            at = along(line, f)
            long = tall * .182 * own.uniform(.85, 1.15) * (1 - .30 * (1 - old) ** 2)
            neck = at + d.normalized() * long * .20
            stalk(p, [at, neck], .0032, "#8c7a4a", sway=.08)
            w = long * .27
            blade(p, towards(neck, d), long, [(0, w * .34), (.18, w * .86), (.46, w), (.76, w * .74), (1, 0)], ELASTICA, bend=own.uniform(.08, .30), cup=own.uniform(.12, .30), wave=.03, twist=own.uniform(-10, 10),
                  tint=mix("#d4dccb", "#ffffff", own.random()), sway=.3, phase=i)
        e = line[-1]
        stalk(p, [e - UP * .01, e + UP * .05 + out * .008, e + UP * .125 + out * .02], [.0060, .0078, .0008], "#a0402c", 5, .3)


def swords(p, tall, many, seed):
    """Dracaena trifasciata: stiff, hollowed at the foot, each with a turn in it, and yellow at the edge."""
    own = random.Random(seed)
    for i in range(many):
        a = i * 2.399
        d = .030 + .105 * math.sqrt(i / many)
        long = tall * (own.uniform(.80, 1) if i < many * .6 else own.uniform(.42, .72))
        out = Vector((math.sin(a), 0, math.cos(a)))
        w = own.uniform(.026, .034)
        way = UP + out * own.uniform(.05, .20) + Vector((own.uniform(-.05, .05), 0, own.uniform(-.05, .05)))
        blade(p, towards(out * d - UP * .02, way, -out), long, [(0, w * .52), (.14, w * .66), (.40, w), (.68, w * .96), (.90, w * .48), (1, 0)], SWORD, bend=own.uniform(-.05, .03), cup=own.uniform(.45, .75), wave=.10, twist=own.uniform(-65, 65),
              tint=mix("#d5dccd", "#ffffff", own.random()), sway=.05, phase=i * 1.7)


IVY_EDGE = ((.24, .01), (.74, .07), (.47, .29), (.84, .64), (.33, .54), (0, .985))
IVY_FEW = ((.74, .07), (.47, .29), (.84, .64), (0, .985), (-.84, .64), (-.47, .29), (-.74, .07))
IVY_EDGE = IVY_EDGE + tuple((-x, y) for x, y in IVY_EDGE[-2::-1])


def flat_leaf(p, m, size, edge, tint, dish=.10, droop=.25, sway=.4):
    """A leaf with its stalk in the middle of its foot, cut round edge as the ivy on the sheet lies: s across and v up."""
    cx, cy, cw, ch = HEDERA
    lie = [(0, .22), (0, .40), *edge]
    points = [(s * size / 2, dish * size * (s * s + .5 * (v - .4) ** 2) - droop * size * max(0, v - .2) ** 2, (v - .20) * size) for s, v in lie]
    n = len(lie)
    faces = [(1, i, i + 1) for i in range(2, n - 1)] + [(1, n - 1, 0), (1, 0, 2)]
    grown(p, m, points, [f_[::-1] for f_ in faces], [(cx + cw * (.5 + .485 * s), cy + ch * v) for s, v in lie], tint, [sway] * n)


# -- green things -----------------------------------------------------------------------------------------
# They stand along one side of each arm, turning with the building, and never opposite one another.
turn = lambda x, z, n: ((x, z), (-z, x), (-x, -z), (z, -x))[n]
for i in range(4):
    for j, spot in enumerate(((8.15, -4.15), (17.15 if i == 2 else 18.75, 4.2 if i != 0 else -4.2))):
        k = i * 2 + j
        x, z = turn(*spot, i)
        t = r.part("planter", (x, G, z), solid=True, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35))
        wide = tub(t, (0, .03, 0), .33, .54, ("deco_blue_gloss", "verdigris_gloss", "enamel")[k % 3], seg=26)
        t.lathe([(.285, .004), (.290, .010), (.285, .026), (.20, .032)], (0, 0, 0), "brass_dull", 26)
        for y in (.37,):
            t.lathe([(wide(y - .007) - .002, y - .007), (wide(y) + .005, y), (wide(y + .007) - .002, y + .007)], (0, .03, 0), "brass", 26, caps=False)
        g = r.part("plant", (x, G + .50, z), swing=dict(stands=True, sounds=["rustle_0", "rustle_1"], volume=.35, stiffness=16, damping=2, push=9, limit=7), loose=True)
        if (kind := ("palm", "rubber", "snake", "rubber", "palm", "snake", "rubber", "snake")[k]) == "rubber":
            rubber(g, 1.75, 33, k)
        elif kind == "palm":
            kentia(g, 2.15, 8, k)
        else:
            swords(g, 1.05, 15, k)


# Tall ones where the arms meet the middle, so that you never quite see all of it at once.
for i in range(4):
    x, z = turn(8.25, 3.95, i)
    t = r.part("big_tub", (x, G, z), solid=True)

    def tub4(t):
        for sx in (-1, 1):
            for sz in (-1, 1):
                t.lathe([(.035, 0), (.05, .025), (.03, .07)], (sx * .40, 0, sz * .40), "brass", 7, caps=False)
                t.box((.07, .555, .07), (sx * .46, .335, sz * .46), "deco_blue_gloss", bevel=0)
        t.box((.94, .53, .94), (0, .33, 0), "deco_blue_gloss", bevel=0)
        for a in range(4):
            m_ = place((0, 0, 0), (0, 90 * a, 0))
            for y, hh, d_ in ((.085, .035, .50), (.595, .05, .505)):
                t.box((2 * d_, hh, .06), tuple(m_ @ Vector((0, y, d_ - .03))), "brass" if y < .3 else "deco_blue_gloss", (0, 90 * a, 0), bevel=0 if y < .3 else .008)
            t.box((.70, .018, .012), tuple(m_ @ Vector((0, .50, .475))), "brass", (0, 90 * a, 0), bevel=0)
            t.box((.70, .018, .012), tuple(m_ @ Vector((0, .17, .475))), "brass", (0, 90 * a, 0), bevel=0)
            for s in (-1, 1):
                t.box((.018, .348, .012), tuple(m_ @ Vector((s * .341, .335, .475))), "brass", (0, 90 * a, 0), bevel=0)
        t.sheet(lambda u, v: ((u - .5) * .92, .598 + (.045 + .02 * noise.noise(Vector((u * 9, v * 9, x)))) * math.sin(u * math.pi) * math.sin(v * math.pi), (v - .5) * .92), 5, 5, "loam", colour=lambda c: mix("#c9a98c", "#ffffff", .5 + .9 * noise.noise(c * 17)))
        own = random.Random(i + 70)     # and what the floor polisher has done to its corners
        for a in range(4):
            for s in own.sample((-1, 1), own.choice((1, 2))):
                low = own.random() < .7
                chipped(t, s * own.uniform(.453, .468), own.uniform(.13, .24) if low else own.uniform(.38, .48), .4950, own.uniform(.018, .040), own.uniform(.040, .090), own.random(), "#93a3ad", "#5b3d27", "enamel", place((0, 0, 0), (0, 90 * a, 0)))
    into(t, place((0, 0, 0), (0, 45, 0)), tub4)
    g = r.part("ficus", (x, G + .6, z), loose=True, floats=True, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35))
    lyre_fig(g, i + 3)
    for a in range(3):
        b = a * 2.094 + i
        flora.fern(g, (math.cos(b) * .33, .02, math.sin(b) * .33), .40, foliage, fronds=6)


# -- tables and stools, where Pixel put them -----------------------------------------------------------------
def stool(p, seat="soft", colour="#dd8651", seg=28):
    """0.555 high, on one leg."""
    # There are thirty-five of them, so a leg as thick as a wrist has fewer sides than a seat. Each piece runs on inside the next.
    fine, p.finest = p.finest, 0
    p.lathe([(.190, 0), (.180, .020), (.030, .057)], (0, 0, 0), "ink", 18, caps=False)
    p.lathe([(.045, .050), (.036, .374)], (0, 0, 0), "ink", 9, caps=False)
    p.lathe([(.028, .366), (.273, .431)], (0, 0, 0), "ink", 14, caps=False)
    p.lathe([(.274, .430), (.274, .474)], (0, 0, 0), "brass", 22, caps=False)
    if seat == "oak":
        p.lathe([(.255, .470), (.302, .481), (.310, .492), (.309, .543), (.300, .5545), (0, .5545)], (0, 0, 0), "oak", seg, caps=False, uv="box")
    else:
        # Sprung and stuffed: it swells over a cord sewn round its widest, and is drawn down in the middle by a button.
        cord = mix(colour, "#14100e", .50)
        p.lathe([(.262, .462), (.312, .490), (.3045, .506), (.288, .539), (.235, .5525), (.060, .5545), (0, .5475)], (0, 0, 0), seat, seg, caps=False,
                colour=lambda c: cord if .485 < c.y < .495 else colour)
        p.lathe([(.026, .5515), (.022, .5590), (0, .5625)], (0, 0, 0), "brass", 9, caps=False)
    p.finest = fine


def pedestal(p, rad, h, top="oak", foot=.32, seg=44):
    """A round table: a weighted foot, a brass column, a spider to screw the top to, and the top."""
    p.lathe([(foot, 0), (foot * .97, .022), (.070, .070)], (0, 0, 0), "ink", 28, caps=False)
    p.lathe([(.078, .06), (.050, .13), (.050, h - .16), (.09, h - .085)], (0, 0, 0), "brass", 14, caps=False)
    p.lathe([(.085, h - .088), (rad * .5, h - .046), (rad * .5, h - .031)], (0, 0, 0), "ink", 14)
    p.lathe([(0, h - .032), (rad * .985, h - .032), (rad, h - .016), (rad * .985, h), (0, h)], (0, 0, 0), top, seg, caps=False, uv="box")


def posy(p, y, k):
    """Three stalks in a jug, for a cafe table."""
    p.lathe([(0, 0), (.036, 0), (.054, .018), (.054, .054), (.037, .092), (.032, .112), (.041, .136), (.030, .118), (0, .10)], (0, y, 0), "enamel", 13, caps=False, colour=CREAM)
    for i in range(3):
        a = k * 1.7 + i * 2.2
        x, z, h = math.sin(a) * .045, math.cos(a) * .045, .235 + .03 * ((i + k) % 3)
        p.tube([(x * .2, y + .10, z * .2), (x * .5, y + .18, z * .5), (x, y + h, z)], .0022, "leaf_dark", seg=3, caps=False)
        c = (CORAL, GOLD, "#f3e6d6", PINK)[(i + k) % 4]
        def flower(p):
            n = 5 + (i + k) % 2
            for j in range(2 * n):
                # Two rounds of petals, the inner one shorter and standing up more.
                b, inner = math.pi * (j + .3 * math.sin(j * 5)) / n, j % 2
                long, up = (.023, .014) if inner else (.032, .006)
                def petal(u, v):
                    s, q = (2 * u - 1) * .0090 * math.sin(math.pi * (.10 + .84 * v)) ** .7, .005 + long * v
                    y = up * math.sin(1.9 * v) + .003 * (2 * u - 1) ** 2 * v
                    return math.cos(b) * q - math.sin(b) * s, y, math.sin(b) * q + math.cos(b) * s
                p.sheet(petal, 1, 2, "lacquer", both=not inner, colour=mix(c, "#ffffff", .12) if inner else c)
            p.lathe([(.0095, .001), (.008, .008), (0, .011)], (0, 0, 0), "lacquer", 6, caps=False, colour="#8a5a1c")
        into(p, place((x, y + h, z), (30 * math.cos(a), 0, -30 * math.sin(a))), flower)


def seats(name, q, spots, to, seat="soft", colour="#dd8651", seg=28):
    """to: what they are drawn up to, in the same corner. Whoever sits down faces the nearest of it."""
    p = r.part(name, (0, RUG, 0), smooth_angle=50)
    for x, z in spots:
        into(p, corner(q, (x, 0, z)), lambda p: stool(p, seat, colour, seg))
        a, b = min(to, key=lambda t: (t[0] - x) ** 2 + (t[1] - z) ** 2)
        r.spot("seat", (x * q[0], RUG + .56, z * q[1]), (0, math.degrees(math.atan2((a - x) * q[0], (b - z) * q[1])), 0), name="stool")
    return p


def places(m, xs, y, z, name):
    """Somewhere to sit at each of xs in a piece of furniture that faces its +z and was put down by m."""
    out = m.to_3x3() @ Vector((0, 0, 1))
    for x in xs:
        at = m @ Vector((x, 0, z))
        r.spot("seat", (at.x, RUG + y, at.z), (0, math.degrees(math.atan2(out.x, out.z)), 0), name=name)


both = lambda pts: [w for x, z in pts for w in ((x, z), (z, x))]
seats("cafe_stools", NE, both([(x, z) for x in (13.3, 15.5, 17.7) for z in (6.89, 8.87)]), both([(x, 7.88) for x in (13.3, 15.5, 17.7)]))
p = r.part("cafe_tables", (0, RUG, 0))
for k, (x, z) in enumerate(both([(13.3, 7.88), (15.5, 7.88), (17.7, 7.88)])):
    into(p, corner(NE, (x, 0, z), 37 * k), lambda p: (pedestal(p, .56, .7385), posy(p, .7385, k)))
for x, z in ((15.5, 7.88), (7.88, 15.5)):
    r.spot("touch", (x, RUG + .85, z), name="posies", size=[.2, .3, .2], sounds=["rustle_0", "rustle_1"], burst="petals", count=3, volume=.25)

# -- the kitchen --------------------------------------------------------------------------------------------
# North-east. The hands behind it are the kitchen from Hallowing Wood, tidied.
kx = WALL                          # the end wall, facing -x
m = place((kx, G, 7.45), (0, -90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
k = r.part("kitchen", (kx, G, 7.45), (0, -90, 0), solid=True)
W = 4.5
x0 = -W / 2 + W / 7 * 3             # the middle of the range
sx_ = 1.286                         # and of the sink
RA, RB = x0 - .61, x0 + .61
GREENS_ = dict(colour=GREEN_)


r.mat("cupboard", "#ffffff", tex="cupboard", gloss=.42, relief=.7)


def front(p, w, h, at, cell, rail=(0, 0), flip=False, deep=.022, sunk=.011):
    """The front of a cupboard or a drawer, facing +z, with its own piece of the painted sheet: Art/rooms/Commons/make_textures.py.
    rail: how wide its stiles and rails are; none for a drawer, which has a bead round it instead."""
    x0, y0, z0 = at
    cx, cy, cw, ch = cell
    a, c = rail
    loops = [(0, 0, 0), (0, 0, deep - .005), (.0016, .0016, deep - .0014), (.005, .005, deep)]
    if a:
        loops += [(a - .013, c - .013, deep), (a - .010, c - .010, deep + .0030), (a - .004, c - .004, deep + .0022), (a + .003, c + .003, deep - sunk), (a + .034, c + .034, deep - sunk), (a + .046, c + .046, deep - sunk + .004)]
    else:
        loops += [(.013, .013, deep), (.016, .016, deep - .003), (.019, .019, deep)]
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    lie = lambda q: (cx + cw * min(.996, max(.004, .5 + (q.x if flip else -q.x) / w)), cy + ch * min(.996, max(.004, .5 + q.y / h)))
    rings = [[b.verts.new((sx * (w / 2 - i), sy * (h / 2 - j), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, j, z in loops]
    for one, two in zip(rings, rings[1:]):
        for k in range(4):
            j = (k + 1) % 4
            b.faces.new([one[k], one[j], two[j], two[k]])
    b.faces.new(rings[-1])
    for f_ in b.faces:
        for l in f_.loops:
            l[uv].uv = lie(l.vert.co)
    p._take(b, "cupboard", Matrix.Translation((x0, y0, z0)), uv="keep", smooth=False)


units_ = itertools.count()


def unit(xa, xb, kind):
    """One cupboard, from xa to xb."""
    w, c = xb - xa, (xa + xb) / 2
    top = .66 if kind == "sink" else .88
    k.box((w, top - .10, .588), (c, (top + .10) / 2, .294), "lacquer", bevel=0, colour="#184a3e")
    if kind == "sink":
        for s in (-1, 1):
            front(k, w / 2 - .012, .50, (c + s * w / 4, .375, .588), (0, 0, .5, .5), (.06, .06), s < 0)
            k.lathe([(.007, 0), (.006, .016), (.015, .022), (.013, .032), (0, .036)], (c + s * .035, .56, .610), "brass", 10, (90, 0, 0), caps=False)
        return
    front(k, w - .014, .15, (c, .797, .588), (.5, .125 * (next(units_) % 4), .5, .125))
    front(k, w - .014, .59, (c, .418, .588), (0 if kind == "right" else .5, .5, .5, .5), (.07, .07))
    for y in (.20, .64):                # the hinges, on the side away from the knob
        k.lathe([(.0048, -.026), (.0048, .026)], ((xb - .010 if kind == "left" else xa + .010), y, .6105), "brass_dull", 6)
    # a cup pull on the drawer, a knob on the door
    k.sheet(lambda u, v: (c + (u - .5) * -.10, .80 + .028 * math.sin(v * math.pi / 2) - .010, .607 + .026 * math.cos(v * math.pi / 2) * math.sin(math.pi * min(1, max(0, u))) ** .4), 9, 4, "brass")
    for s in (-1, 1):
        k.box((.018, .016, .003), (c + s * .056, .800, .6105), "brass", bevel=0)
    k.lathe([(.007, 0), (.006, .016), (.015, .022), (.013, .032), (0, .036)], (xa + .05 if kind == "left" else xb - .05, .64, .610), "brass", 10, (90, 0, 0), caps=False)


unit(-2.25, (-2.25 + RA) / 2, "left"); unit((-2.25 + RA) / 2, RA, "right")
unit(RB, .936, "left"); unit(.936, 1.636, "sink"); unit(1.636, 2.25, "right")
for xa, xb in ((-2.25, RA), (RB, 2.25)):
    k.box((xb - xa, .10, .53), ((xa + xb) / 2, .05, .265), "ink", bevel=0)
# worktops, with the sink let into one of them
k.box((RA + 2.27, .042, .640), ((RA - 2.27) / 2, .902, .320), "walnut", bevel=.006)
for xa, xb, za, zb in ((RB, .955, 0, .640), (1.617, 2.27, 0, .640), (.955, 1.617, 0, .165)):
    k.box((xb - xa, .042, zb - za), ((xa + xb) / 2, .902, (za + zb) / 2), "walnut", bevel=.006 if zb > .5 else 0)
# a deep white sink, its front showing
def basin(p):
    """Fireclay, thick, with every edge gone round, and its floor falling to the waste."""
    n = 32
    b = bmesh.new()
    square = lambda c, e: math.copysign(abs(c) ** e, c)
    rings = []
    for y, a, d, e in ((.676, .327, .254, .12), (.681, .331, .2575, .12), (.890, .331, .2575, .12), (.903, .327, .2535, .13), (.910, .317, .2435, .15), (.908, .306, .2325, .17), (.896, .299, .2255, .19),
                       (.735, .288, .2145, .24), (.710, .276, .2025, .30), (.702, .240, .170, .45), (.697, .040, .040, 1)):
        rings.append([b.verts.new((sx_ + a * square(math.cos(t), e), y, .4225 + d * square(math.sin(t), e))) for t in (2 * math.pi * (i + .5) / n for i in range(n))])
    for one, two in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([one[i], two[i], two[j], one[j]])
    b.normal_update()
    if b.faces[:][n + n // 4].normal.z < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "enamel", Matrix(), soft_to=75, colour=lambda co: mix("#c9b996", "#ffffff", min(1, max(0, (co.y - .694) / .035))) if co.y < .74 and abs(co.z - .42) < .24 else "#fffdf6")


basin(k)
k.lathe([(.042, 0), (.040, .003), (.031, .001), (.029, -.004), (0, -.004)], (sx_, .698, .4225), "brass_dull", 18, caps=False)
for a in (0, 90):
    k.box((.060, .003, .006), (sx_, .697, .4225), "brass_dull", (0, a, 0), bevel=0)
k.box((.060, .014, .004), (sx_, .873, .2005), "brass_dull", bevel=.0015)     # where it runs away before it runs over
# the plug is on its chain, on the ledge
k.lathe([(.022, 0), (.026, .006), (.024, .014), (.006, .016), (.005, .022), (0, .023)], (sx_ + .235, .9235, .128), "ink", 14, caps=False)
k.curve([(sx_ + .235, .945, .128), (sx_ + .215, .950, .110), (sx_ + .19, .927, .105), (sx_ + .17, .926, .085)], .0022, "brass_dull", seg=3, steps=3, caps=False)
# and beside it the wood is ridged, so that what is washed can drain
for i in range(7):
    k.box((.400, .004, .009), (1.905, .9240, .195 + .058 * i), "walnut", bevel=.0018)
r.part("sink_water", q(sx_, .845, .418), (0, -90, 0), water=dict(deep=.15, sounds=["splash_0", "drip_0"]), loose=True).sheet(lambda u, v: ((u - .5) * .606, 0, (v - .5) * .468), 6, 5, "water_clear")
k.lathe([(.030, 0), (.026, .012), (.016, .03), (.014, .05)], (sx_, .923, .085), "brass", 14, caps=False)
k.curve([(sx_, .95, .085), (sx_, 1.20, .085), (sx_, 1.285, .15), (sx_, 1.27, .25), (sx_, 1.17, .285)], .0125, "brass", seg=9, steps=5)
k.lathe([(.013, 0), (.016, .01), (.016, .03)], (sx_, 1.145, .287), "brass", 12)
for s in (-1, 1):
    k.lathe([(.024, 0), (.020, .010), (.012, .022), (.012, .045), (.018, .052), (.012, .062), (0, .064)], (sx_ + s * .13, .923, .085), "brass", 12, caps=False)
    k.tube([(sx_ + s * .13 - .04, .972, .085), (sx_ + s * .13 + .04, .972, .085)], .006, "brass", seg=6)
    k.tube([(sx_ + s * .13, .972, .045), (sx_ + s * .13, .972, .125)], .006, "brass", seg=6)
r.spot("bits", q(sx_, 1.10, .287), of="drip", size=[.01, .05, .01], rate=1.2)
# tiles up to the shelves, and higher behind the fire
k.box((W, .735, .012), (0, 1.29, .006), "tile_wall", bevel=0)
k.box((1.42, .40, .012), (x0, 1.857, .006), "tile_wall", bevel=0)
for xa, xb in ((-2.25, x0 - .71), (x0 + .71, 2.25)):
    k.box((xb - xa, .020, .022), ((xa + xb) / 2, 1.667, .011), "brass", bevel=.004)
# the range
NAVY = "#22344d"
for s in (-1, 1):
    for z in (.08, .56):
        k.lathe([(.022, 0), (.028, .012), (.020, .03), (.024, .07)], (x0 + s * .55, 0, z), "brass", 10, caps=False)
k.box((1.21, .815, .600), (x0, .4725, .302), "enamel", bevel=.008, colour=NAVY)
k.box((1.22, .048, .655), (x0, .902, .328), "iron", bevel=.008)
k.box((1.21, .115, .020), (x0, .818, .610), "enamel", bevel=.005, colour=NAVY)
k.box((1.21, .012, .012), (x0, .753, .612), "brass", bevel=.003)
k.box((1.13, .062, .010), (x0, .040, .540), "ink", bevel=0)
for s in (-1, 1):
    c = x0 + s * .298
    framed(k, .575, .47, (c, .505, .602), "enamel", .10, .026, .018, panel="crt", colour=NAVY)
    for y in (.44, .50, .56):
        k.box((.375, .006, .006), (c, y, .616), "steel", bevel=0)
    for t in (-1, 1):
        k.box((.014, .272, .006), (c + t * .1865, .505, .628), "brass", bevel=0)
        k.box((.387, .014, .006), (c, .505 + t * .134, .628), "brass", bevel=0)
        k.tube([(c + t * .215, .705, .626), (c + t * .215, .705, .672)], .007, "brass", seg=6, caps=False)
    k.tube([(c - .245, .705, .672), (c + .245, .705, .672)], .010, "brass", seg=8)
    k.box((.575, .145, .020), (c, .165, .610), "enamel", bevel=.004, colour=NAVY)
    k.lathe([(.007, 0), (.006, .016), (.016, .022), (.013, .032), (0, .036)], (c, .175, .620), "brass", 10, (90, 0, 0), caps=False)
    # how hot it is in there
    k.lathe([(.030, 0), (.030, .006), (.025, .008), (.024, .005)], (c, .672, .627), "brass", 16, (90, 0, 0), caps=False)
    k.lathe([(.0245, .0052), (0, .0054)], (c, .672, .627), "cream", 16, (90, 0, 0), caps=False)
    k.box((.003, .019, .002), (c + s * .005, .678, .6345), "ink", (0, 0, 34 * s), bevel=0)
    for t in (-1, 1):
        k.lathe([(.007, -.030), (.007, .030)], (c + s * .291, .505 + t * .17, .622), "brass_dull", 7)
# Enamel lets go in chips, where pans have been knocked against it, and iron shows.
for x, y, w, h in ((-.574, .47, .020, .034), (-.570, .20, .014, .030), (.020, .112, .040, .018), (.560, .118, .030, .022), (.10, .7205, .026, .012), (-.31, .2285, .034, .010)):
    chipped(k, x0 + x, y, .6190, w, h, x * 9 + y)
for i in range(6):
    x = x0 - .475 + .19 * i
    k.lathe([(.026, 0), (.020, .008), (.017, .030), (0, .030)], (x, .820, .620), "brass", 18, (90, 0, 0), caps=False)
    k.box((.004, .016, .004), (x, .828, .650), "ink", bevel=0)
HOB = .926
for i, (bx, bz) in enumerate(((-.38, .19), (0, .19), (.38, .19), (-.38, .47), (0, .47), (.38, .47))):
    k.lathe([(.055, 0), (.044, .012), (.036, .018), (0, .020)], (x0 + bx, HOB, bz), "ink", 12, caps=False)
    for a in range(4):
        d_ = place((0, 0, 0), (0, 90 * a + 45, 0)) @ Vector((0, 0, 1))
        k.box((.010, .010, .105), (x0 + bx + d_.x * .078, HOB + .028, bz + d_.z * .078), "iron", (0, 90 * a + 45, 0), bevel=0)
        k.box((.010, .024, .010), (x0 + bx + d_.x * .126, HOB + .012, bz + d_.z * .126), "iron", (0, 90 * a + 45, 0), bevel=0)
    r.spot("flame", q(x0 + bx, HOB + .012, bz), name="burner", size=[.13, .035, .13], material="flame_blue", out=None if i in (1, 3) else True)
POT = HOB + .033
# a tea towel over the oven's rail
fold = lambda s: [(.655, .43), (.659, .58), (.660, .700), (.664, .7165), (.672, .7205), (.680, .7165), (.684, .700), (.686, .55), (.688, .39)][s]
k.sheet(lambda u, v: (x0 + .40 - u * .19 + .003 * math.sin(v * 9), fold(round(v * 8))[1], fold(round(v * 8))[0] + .004 * math.sin(u * 12) * abs(v - .5)), 6, 8, "towel", colour=lambda co: "#efe6d2" if not .425 < co.y < .47 else CORAL)

hood = r.part("hood", (kx, G, 7.45), (0, -90, 0), touch=dict(sounds=["metal_0", "metal_1"], volume=.4))
hood.box((1.44, .16, .62), (x0, 2.13, .31), "copper", bevel=.010)
for y in (2.056, 2.204):
    hood.box((1.456, .016, .628), (x0, y, .314), "brass", bevel=.004)
hood.box((1.24, .010, .44), (x0, 2.046, .31), "iron", bevel=0)
for s in (-1, 1):             # rivets along both hoops
    for i in range(12):
        hood.lathe([(.007, 0), (0, .004)], (x0 - .682 + .124 * i, 2.13 + .058 * s, .620), "brass", 6, (90, 0, 0), caps=False)
for i in range(13):
    hood.box((.020, .006, .42), (x0 - .54 + .09 * i, 2.040, .31), "steel", bevel=0)
hood.sheet(lambda u, v: (x0 - (u - .5) * (1.40 - 1.0 * v ** .8), 2.21 + 1.36 * v, .60 - .32 * v ** .8), 1, 8, "copper")
for s in (-1, 1):
    hood.sheet(lambda u, v, s=s: (x0 + s * (.70 - .50 * v ** .8), 2.21 + 1.36 * v, (.60 - .32 * v ** .8) * (1 - u if s < 0 else u)), 1, 8, "copper")
hood.box((.41, .65, .285), (x0, 3.870, .1425), "copper", bevel=0)
hood.box((.44, .026, .30), (x0, 3.572, .150), "brass", bevel=.005)
hood.box((.46, .030, .31), (x0, 4.192, .155), "brass", bevel=.005)
for s in (-1, 1):
    hood.tube([(x0 + s * .66, 2.10, .615), (x0 + s * .66, 2.10, .680)], .008, "brass", seg=6, caps=False)
hood.tube([(x0 - .72, 2.10, .680), (x0 + .72, 2.10, .680)], .010, "brass", seg=8)
for i in range(5):
    pan = r.part("copper_pan", q(x0 - .56 + .28 * i, 2.10, .680), (0, -90, 0), swing=dict(sounds=["plate_0", "plate_1"], volume=.5, stiffness=30, damping=.8, push=50, limit=45, margin=.02), loose=True)
    rad = .135 - .013 * i
    pan.curve([(0, .003, -.013), (0, .013, 0), (0, .003, .013), (0, -.020, .010), (0, -.040, .002), (0, -.052, .012), (0, -.044, .022)], .0032, "iron", seg=4, steps=1)
    pan.lathe([(.013, -.004), (.017, 0), (.013, .004), (.007, 0), (.013, -.004)], (0, -.060, .012), "brass", 8, (90, 0, 0), caps=False)
    pan.box((.024, .150, .006), (0, -.145, .012), "brass", bevel=.002, taper=.75)
    y = -.215 - rad
    pan.lathe([(0, 0), (rad * .88, 0), (rad * .97, .010), (rad * 1.03, .060)], (0, y, .040), "copper", 20, (-90, 0, 0), caps=False)
    pan.lathe([(rad * 1.03, .060), (rad * .99, .060), (rad * .93, .012), (0, .006)], (0, y, .040), "steel", 20, (-90, 0, 0), caps=False)
# a pot of something, and the kettle
pt = r.part("stock_pot", q(x0, POT, .19), (0, -90, 0), finest=.02, solid=True, touch=dict(sounds=["plate_1"], volume=.4))
pt.lathe([(0, 0), (.128, 0), (.138, .010), (.140, .165), (.147, .170), (.144, .174), (.136, .170), (.133, .014), (0, .010)], (0, 0, 0), "copper", 40, caps=False)
for s in (-1, 1):
    pt.curve([(s * .136, .135, -.045), (s * .172, .140, -.035), (s * .180, .140, 0), (s * .172, .140, .035), (s * .136, .135, .045)], .007, "brass", seg=6, steps=3)
r.part("stew", q(x0, POT + .125, .19), water=dict(deep=.1, sounds=["drip_1", "drip_2"], send=["Hot", "Consumable", "ConsumableFood"]), finest=.02, loose=True).lathe([(.1355, 0), (.07, .001), (0, .001)], (0, 0, 0), "choc", 40, caps=False)
sp = r.part("ladle", q(x0 + .05, POT + .13, .20), (0, -90, 0), loose=True)
sp.curve([(0, -.06, 0), (.03, .03, 0), (.10, .17, .02), (.115, .20, .02), (.13, .19, .02)], [.007, .006, .006, .005, .004], "steel", seg=6, steps=3)
r.spot("bits", q(x0, 1.32, .19), of="steam", size=[.2, .3, .2], rate=5)
ke = r.part("kettle", q(x0 - .38, POT, .47), (0, -60, 0), grab=dict(name="Kettle", mass=.7, pour=dict(lip=[0, .16, .17]), sounds=["plate_0"], volume=.4), loose=True, turned=True, smooth_angle=48)
RED = "#c23343"
SOOT = "#1c1416"
ke.lathe([(0, .002), (.092, 0), (.107, .006), (.1155, .019), (.1180, .036), (.1155, .062), (.1070, .090), (.0900, .116), (.0670, .1370)], (0, 0, 0), "enamel", 32, caps=False, colour=lambda c: mix(SOOT, RED, max(0, min(1, (c.y - .001) / .013))))
ke.lathe([(.0690, .1350), (.0700, .1395), (.0660, .1440), (.0360, .1580), (.0100, .1625)], (0, 0, 0), "enamel", 28, caps=False, colour="#a02a38")
ke.lathe([(.0112, .1590), (.0082, .1690), (.0150, .1755), (.0158, .1815), (.0105, .1872), (0, .1890)], (0, 0, 0), "enamel", 14, caps=False, colour="#241a1b")
ke.lathe([(.1130, .0150), (.1192, .0205), (.1165, .0270)], (0, 0, 0), "steel", 32, caps=False)
# The spout: wide where it is set into the belly, drawn in, and rolled over at a mouth that one can look into.
way = [((0, .050, .086), .031), ((0, .062, .112), .0225), ((0, .082, .133), .0175), ((0, .106, .146), .0146), ((0, .132, .1555), .0128), ((0, .153, .1660), .0124)]
line = [Vector(a) for a, _ in way]
ways = [((line[min(i + 1, 5)] - line[max(i - 1, 0)]).normalized()) for i in range(6)]
mouth = Vector((0, .88, .475)).normalized()
rings_ = [(c, w, rad, RED) for (_, rad), c, w in zip(way, line, ways)] + [(line[5] + mouth * .0035, mouth, .0142, RED), (line[5] + mouth * .0060, mouth, .0140, RED), (line[5] + mouth * .0066, mouth, .0122, "#7c1d28"), (line[5] + mouth * .0030, mouth, .0104, SOOT), (line[5] - mouth * .014, mouth, .0098, "#0c090a")]
X_ = Vector((1, 0, 0))
skinned(ke, [[c + X_ * (rad * math.cos(a)) + w.cross(X_) * (rad * (1.12 if i == 0 else 1) * math.sin(a)) for a in (math.tau * j / 12 for j in range(12))] for i, (c, w, rad, _) in enumerate(rings_)], "enamel", lambda i, j: rings_[i][3], ends=(False, True))
for s in (-1, 1):                       # the ears the handle is hung in, and what it is hung by
    ke.lathe([(.0170, -.006), (.0150, .0035), (.0080, .0055), (0, .0060)], (0, .1200, s * .0835), "steel", 12, (s * 52, 0, 0), caps=False)
    ke.tube([(-.0085, .1300, s * .0895), (.0085, .1300, s * .0895)], .0030, "steel", seg=6)
ke.curve([(0, .1240, .0890), (0, .1700, .0935), (0, .2130, .0810), (0, .2410, .0480), (0, .2495, 0), (0, .2410, -.0480), (0, .2130, -.0810), (0, .1700, -.0935), (0, .1240, -.0890)], .0050, "steel", seg=7, steps=2)
ke.curve([(0, .2415, .0465), (0, .2460, .0330), (0, .2495, 0), (0, .2460, -.0330), (0, .2415, -.0465)], [.0072, .0105, .0122, .0105, .0072], "walnut", seg=11, steps=1)

# what stands about in a kitchen
kw_ = r.part("crockery", (kx, G, 7.45), (0, -90, 0), smooth_angle=45, touch=dict(sounds=["china_0", "china_1"], volume=.35))
SHADES = ("#efe6d2", "#c23343", "#1f5f86", "#2f7d63", "#d9a64e", "#e58fb0")


def cup(p, x, y, z, c, yaw=0, seg=10):
    fine, p.finest = p.finest, 0
    p.lathe([(.029, 0), (.031, .005), (.041, .018), (.044, .084), (.042, .0865), (.039, .083), (.034, .020), (0, .016)], (x, y, z), "enamel", seg, caps=False, colour=c)
    p.finest = fine
    a = math.radians(yaw)
    d_ = lambda o, up: (x + math.cos(a) * o, y + up, z + math.sin(a) * o)
    p.curve([d_(.042, .070), d_(.072, .066), d_(.070, .032), d_(.041, .024)], .0055, "enamel", seg=5, steps=2, caps=False, colour=c)


def bowls(p, x, y, z, c, n=3):
    for i in range(n):
        p.lathe([(.035, 0), (.066, .015), (.084, .046), (0, .016)][i > 0:4 if i == n - 1 else 3], (x, y + .020 * i, z), "enamel", 18, caps=False, colour=c)


def plates(p, x, y, z, c, n=4, rad=.12):
    for i in range(n):
        p.lathe([(rad * .55, 0), (rad, .015), (0, .006)][:3 if i == n - 1 else 2], (x, y + .0095 * i, z), "enamel", 16, caps=False, colour=c)


def jar(p, x, y, z, rad, h, c):
    p.lathe([(rad * .95, 0), (rad, h * .82), (rad * .84, h * .90)], (x, y, z), "enamel", 15, caps=False, colour=c)
    p.lathe([(rad * .90, h * .885), (rad * .88, h * .98), (rad * .24, h), (rad * .30, h * 1.10), (0, h * 1.12)], (x, y, z), "oak", 10, caps=False)


for y in (1.92, 2.28):
    for x1, x2 in ((-W / 2, x0 - .86), (x0 + .86, W / 2)):
        kw_.box((x2 - x1, .030, .235), ((x1 + x2) / 2, y, .1175), "walnut", bevel=.005)
        for x in (x1 + .16, x2 - .16):
            kw_.box((.024, .17, .008), (x, y - .10, .004), "brass", bevel=.002)
            kw_.box((.024, .007, .20), (x, y - .0185, .104), "brass", bevel=0)
            kw_.curve([(x, y - .165, .008), (x, y - .115, .055), (x, y - .055, .10), (x, y - .022, .185)], .006, "brass", seg=5, steps=2)
        top, x, left = y + .015, x1 + .10, x1 < 0
        if y < 2:
            while x < x2 - .10:
                cup(kw_, x, top, .115, SHADES[rng.randrange(6)], rng.uniform(20, 160))
                x += rng.uniform(.125, .165)
        else:
            plates(r.part("china_plates", (kx, G, 7.45), (0, -90, 0), loose=True, smooth_angle=45, shatter=dict(of="china", count=34, mends=600)), x1 + .15, top, .12, "#efe6d2", 5)
            bowls(kw_, x1 + .37, top, .12, "#1f5f86" if left else "#c9efe2")
            jar(kw_, x1 + .56, top, .11, .052, .16, "#d9a64e")
            jar(kw_, x1 + .69, top, .12, .044, .13, "#2f7d63")
            if x2 - x1 > .95:
                bowls(kw_, x1 + .87, top, .12, "#c23343", 2)
                jar(kw_, x1 + 1.05, top, .12, .050, .15, "#efe6d2")
r.spot("touch", q(-W / 2 + .5, 2.05, .14), (0, -90, 0), name="cups", size=[1.0, .5, .24], sounds=["tink_0", "tink_1", "tink_2"], volume=.35)
r.spot("touch", q(1.45, 2.05, .14), (0, -90, 0), name="cups", size=[1.4, .5, .24], sounds=["tink_0", "tink_1", "tink_2"], volume=.35)
TOP = .923
# boards leaning on the tiles, a crock of spoons, oil, a mill, lemons
for x, h_, w_, mat_ in ((-2.08, .40, .25, "oak"), (-1.94, .32, .21, "walnut")):
    z = .118 if mat_ == "oak" else .160
    kw_.plate([(-w_ / 2, .012), (-w_ / 2 + .012, 0), (w_ / 2 - .012, 0), (w_ / 2, .012), (w_ / 2, h_ * .80), (w_ * .22, h_ * .88), (w_ * .16, h_), (-w_ * .16, h_), (-w_ * .22, h_ * .88), (-w_ / 2, h_ * .80)], .018, (x, TOP, z), mat_, (-14, 0, 0), bevel=.003, spin_uv=1)
kw_.lathe([(.05, 0), (.058, .008), (.060, .125), (.064, .135), (.056, .135), (.052, .012), (0, .010)], (.50, TOP, .12), "enamel", 18, caps=False, colour="#efe6d2")
for i, (dx, dz, mat_) in enumerate(((.03, .01, "oak"), (-.03, .015, "walnut"), (.0, -.03, "oak"), (.015, .035, "steel"))):
    a = Vector((.50 + dx * .4, TOP + .008, .12 + dz * .4))
    b_ = Vector((.50 + dx * 1.9, TOP + .27, .12 + dz * 1.4))
    kw_.tube([tuple(a), tuple(b_)], .0055, mat_, seg=6)
    kw_.ball(.024, tuple(b_ + Vector((0, .025, 0))), mat_, (.9, 1.5, .35), 8)
kw_.lathe([(.034, 0), (.036, .01), (.036, .15), (.014, .20), (.012, .245)], (.70, TOP, .11), "glass_amber", 14)
kw_.lathe([(.013, .24), (.015, .255), (.012, .27), (0, .272)], (.70, TOP, .11), "oak", 10, caps=False)
kw_.lathe([(.030, 0), (.032, .02), (.022, .06), (.028, .11), (.020, .15), (.026, .17), (.018, .195), (0, .20)], (.82, TOP, .13), "walnut", 14, caps=False)
# the good bowl, which is china
ch_ = r.part("china_bowl", (kx, G, 7.45), (0, -90, 0), loose=True, smooth_angle=45, shatter=dict(of="china", count=30, mends=600))
crockery.crock(ch_, "04", (-1.16, TOP, .19))
for at, turn in (((.0287, .0436, .0089), (0, 60, 90)), ((-.0308, .0489, .0285), (0, 315, 80)), ((-.0093, .0489, -.0410), (0, 195, 80)), ((0, .0955, 0), (0, 60, 96))):     # as they come to rest in it
    ch_.lathe([(0, -.0400), (.0052, -.0391), (.0086, -.0344), (.0202, -.0258), (.0292, -.0103), (.0301, .0060), (.0228, .0228), (.0103, .0335), (.0047, .0370), (0, .0357)], (-1.16 + at[0], TOP + at[1], .19 + at[2]), "lacquer", 14, turn, caps=False, wobble=.05,
              colour=lambda c: mix("#e2ae22", "#f4d04a", .5 + 1.2 * noise.noise(c * 45)))
# knives on a rail of iron
kw_.box((.42, .040, .012), (-1.55, 1.43, .018), "iron", bevel=.004)
for i, h_ in enumerate((.20, .17, .15, .11)):
    x = -1.70 + .10 * i
    slab(kw_, [(x - .016, 1.45, .026), (x + .016, 1.45, .026), (x + .016, 1.45 - h_ * .8, .026), (x + .010, 1.45 - h_, .026), (x - .016, 1.45 - h_ * .62, .026)], (0, 0, .0022), "steel")
    kw_.box((.022, .105, .015), (x, 1.503, .0285), "walnut", bevel=.004)
hb = r.part("herbs", q(2.0, TOP, .20), swing=dict(stands=True, sounds=["rustle_1"], volume=.3, stiffness=20, damping=2, push=10, limit=9), loose=True, floats=True)
tub(hb, (0, 0, 0), .075, .115, "copper", seg=18)
flora.puff(hb, (0, .185, 0), .11, foliage, count=36, size=.38, colour="#3f7d3a", tip="#9cc95c")
for i in range(5):
    hb.tube([(math.sin(i * 2.4) * .015, .10, math.cos(i * 2.4) * .015), (math.sin(i * 2.4) * .05, .16, math.cos(i * 2.4) * .05)], .002, "leaf_dark", seg=4, caps=False)
# bread, on a board
CRUST, CRUMB = "#c07a30", "#efd9a6"
bd = r.part("bread_board", q(-W / 2 + .62, TOP, .40), (0, -78, 0), touch=dict(sounds=["wood_2", "wood_3"], volume=.35))
bd.box((.50, .020, .26), (0, .010, 0), "oak", bevel=.005)
bd.tube([(.262, .010, -.05), (.285, .010, -.04), (.285, .010, .04), (.262, .010, .05)], .006, "brass", seg=6)


def crumb(z, y):
    """Where in the picture the inside of a loaf lies."""
    return .912 + max(-.075, min(.075, z * 1.15)), .102 + max(-.080, min(.080, y * 1.15))


def loaf_(p, xa, xb):
    """Baked in a tin along x, and risen over its edge, cut wherever it does not end."""
    n, m = 14, 22
    full = lambda x: max(0, 1 - (abs(x) / .162) ** 5) ** .5

    def shape(x, a):
        e, c, s = full(x), math.cos(a), math.sin(a)
        wide, y = .058 * e + .002, .052 * (.78 + .22 * e)
        if s < -.05:                    # what the tin held: its sides are straight and its bottom is flat
            c, s = math.copysign(abs(c) ** .55, c) * .955, -abs(s) ** .55
        q = Vector((x, y + (.051 * e + .001) * s, c * wide))
        lump = noise.noise(q * 26) * .0016 + noise.noise(q * 60) * .0006
        return q + Vector((0, max(0, s) * lump, c * lump))

    def baked(i, j):
        a = math.tau * (j % m) / m - math.pi / 2
        s, x = math.sin(a), xs[i]
        c = mix("#d29a58", "#9c5a22", max(0, min(1, (s + .1) / .9 + .5 * noise.noise(Vector((x * 22, math.cos(a) * 1.4, 3)))))) if s > -.05 else mix("#e2b478", "#b27a3c", max(0, min(1, -s * 1.3 - .3)))
        return mix(c, "#7a4218", max(0, min(1, (abs(x) - .12) / .04)) * .55 * (s > -.3))
    # closest together where the crust turns under
    xs = [(xa + xb) / 2 - (xb - xa) / 2 * math.cos(math.pi * i / n) if xb > 0 else xa + (xb - xa) * (1 - math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
    skinned(p, [[shape(x, math.tau * j / m - math.pi / 2) for j in range(m)] for x in xs], "bread", baked, lambda i, j: (.03 + (xs[i] + .162) * 2.25, .03 + .39 * (1 - abs(2 * j / m - 1))), ends=(True, xb > 0))
    # Slashed four times, and each slash has torn open as it rose: pale and stringy inside, with one lip that stands up and has caught.
    LIP = ((-1, -.0016, "#a8662a"), (-.80, .0030, "#8a4a1c"), (-.55, .0008, "#ecc98c"), (-.05, .0022, "#f2dcaa"), (.45, .0030, "#e2b06a"), (.78, .0074, "#7c3f16"), (1.0, -.0010, "#96551f"))
    for k, x in enumerate((-.098, -.034, .032, .098)):
        if xa + .03 < x < xb - .02:
            def cut(s, a, up):
                z, open_ = s * .046, .0180 * math.sqrt(max(0, 1 - abs(s) ** 2.4)) * (1 + .10 * math.sin(s * 9 + k))
                cx = x + .030 * s + a * (open_ + .0012)
                e = full(cx)
                return Vector((cx, .052 * (.78 + .22 * e) + (.051 * e + .001) * math.sqrt(max(0, 1 - (z / (.058 * e + .002)) ** 2)) + up * (1 - abs(s) ** 4) - .0014 * abs(s) ** 4, z))
            along = [math.sin((v / 8 - .5) * math.pi) for v in range(9)]
            skinned(p, [[cut(s, a, up) for a, up, _ in LIP] for s in along], "bread", lambda i, j: LIP[j][2], lambda i, j: (.10 + .16 * k + .012 * j, .12 + .22 * i / 8), closed=False, up=(0, 1, 0), soft_to=62)
    if xb < 0:                          # sawn through: a rim of crust and what is inside it, not quite flat
        rim = [shape(xb, math.tau * j / m - math.pi / 2) for j in range(m)]
        mid_ = Vector((xb, .052, 0))
        inset = lambda k_, dx: [mid_ + (q - mid_) * k_ + Vector((dx + .0012 * noise.noise(q * 60) * (k_ < .9), 0, 0)) for q in rim]
        faces_ = [rim, inset(.955, .0004), inset(.955, .0003), inset(.45, -.0010)]
        skinned(p, faces_, "bread", lambda i, j: ("#8e5020", "#a8682c", CRUMB, "#f4e4b8")[i], lambda i, j: crumb(faces_[i][j % m].z, faces_[i][j % m].y - .052) if i > 1 else (.40 + .01 * j, .05 + .01 * i), ends=(False, True), up=(1, 0, 0))


lf = r.part("loaf", q(-W / 2 + .62, TOP + .020, .40), (0, -78, 0), smooth_angle=60, edible=dict(stages=["loaf_heel"], returns=40, name="Bread", bite="bite", crumbcolour="#d99a4e"))
loaf_(lf, -.16, .16)
lh = r.part("loaf_heel", q(-W / 2 + .62, TOP + .020, .40), (0, -78, 0), loose=True, smooth_angle=60)
loaf_(lh, -.16, -.03)
r.light(q(x0, 2.0, .55), "#ffd9a5", 1.6, 3.5, bulb=.15)
r.light(q(0, 2.9, 1.4), "#ffe0b4", 3.4, 7, bulb=.25)

# -- the counter: coffee for whoever is awake, and things from the oven ------------------------------------------------
BAR = 1.104
m = place((9.9094, RUG + BAR, 9.9094), (0, 225, 0))      # +z is towards the middle of the building
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
c = r.part("cafe_counter", (9.9094, RUG, 9.9094), (0, 225, 0))
c.box((3.34, .11, .58), (0, .055, -.01), "ink", bevel=0)
c.box((3.46, .024, .66), (0, .120, -.005), "walnut", bevel=0)
c.box((3.46, .902, .026), (0, .583, .322), "walnut", bevel=0)
c.box((3.50, .055, .040), (0, .160, .345), "walnut", bevel=.008)
c.box((3.50, .055, .040), (0, 1.005, .345), "walnut", bevel=.008)
for i in range(25):
    slab(c, [(-1.686 + .138 * i, .1875, .333), (-1.680 + .138 * i, .1875, .356), (-1.632 + .138 * i, .1875, .356), (-1.626 + .138 * i, .1875, .333)], (0, .79, 0), "oak", spin_uv=1)
for s in (-1, 1):
    framed(c, .66, .902, (s * 1.722, .583, -.005), "walnut", .10, .030, .014, rot=(0, 90 * s, 0))
    c.box((.024, .902, .64), (s * 1.712, .583, -.010), "walnut", bevel=0, spin_uv=1)
for x in (-.60, .56):
    c.box((.022, .90, .60), (x, .583, -.02), "walnut", bevel=0, spin_uv=1)
for xa, xb, y in ((-1.70, -.61, .58), (.571, 1.70, .58)):
    c.box((xb - xa, .022, .58), ((xa + xb) / 2, y, -.02), "walnut", bevel=.003)
c.box((3.50, .022, .74), (0, 1.043, .0), "brass", bevel=.004)
c.box((3.64, .050, .86), (0, 1.079, 0), "marble_white", bevel=.016, segments=2)
c.box((3.32, .084, .006), (0, .058, .284), "brass_dull", bevel=.002)      # where shoes go
# a rail for your feet
for x in (-1.5, -.5, .5, 1.5):
    c.curve([(x, .235, .36), (x, .235, .41), (x, .205, .425)], .010, "brass", seg=6, steps=3)
    c.lathe([(.022, 0), (.020, .008), (.010, .012)], (x, .235, .362), "brass", 10, (90, 0, 0), caps=False)
c.tube([(-1.68, .195, .425), (1.68, .195, .425)], .016, "brass", seg=10)
for s in (-1, 1):
    c.ball(.022, (s * 1.685, .195, .425), "brass", seg=10)
# behind it: a cold cupboard, shelves of cups, coffee in tins
c.box((1.13, .88, .496), (-.02, .580, -.040), "ink", bevel=0)
for s in (-1, 1):
    c.box((.55, .80, .030), (-.02 + s * .280, .600, -.305), "steel", bevel=.006)
    c.tube([(-.02 + s * .05, .42, -.320), (-.02 + s * .05, .42, -.350), (-.02 + s * .05, .80, -.350), (-.02 + s * .05, .80, -.320)], .007, "brass", seg=6)
for i in range(4):
    c.box((1.02, .008, .008), (-.02, .145 + .014 * i, -.293), "iron", bevel=0)
for i in range(6):
    cup(c, .72 + .17 * i, .591, -.18 + .02 * (i % 2), CREAM, -90 + 20 * i)
for i in range(3):
    bowls(c, .82 + .30 * i, .132, -.16, ("#1f5f86", "#efe6d2")[i % 2], 2)
for i in range(5):
    jar(c, -1.60 + .20 * i, .591, -.17, .062, .19, (CORAL, "#efe6d2", GOLD, "#2f7d63", CORAL)[i])
for i in range(3):
    c.box((.26, .20, .30), (-1.50 + .34 * i, .234, -.16), "soft", (0, 4 * (i - 1), 0), bevel=.03, colour=("#b98a55", "#a67a48", "#b98a55")[i])
    c.box((.12, .006, .08), (-1.50 + .34 * i, .335, -.16), "paint", (0, 4 * (i - 1), 0), bevel=0, colour=CREAM)


def espresso(p):
    """Two groups and two steam pipes. Whoever makes the coffee stands at -z."""
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.lathe([(.022, 0), (.018, .006), (.018, .045)], (sx * .38, 0, sz * .17), "steel", 10, caps=False)
    p.box((.90, .070, .48), (0, .075, 0), "ink", bevel=.010)
    p.box((.80, .006, .235), (0, .112, -.115), "iron", bevel=0)
    for i in range(7):
        p.box((.78, .005, .009), (0, .117, -.215 + .033 * i), "steel", bevel=0)
    p.box((.90, .26, .22), (0, .24, .125), "ink", bevel=.006)
    p.box((.90, .155, .47), (0, .435, 0), "ink", bevel=.022, segments=2)
    side_ = [(-.245, .040), (.245, .040), (.255, .30), (.245, .49), (.18, .54), (-.18, .54), (-.25, .49), (-.258, .37), (-.10, .335), (-.045, .25), (-.07, .15), (-.25, .115)]
    for s in (-1, 1):
        slab(p, [(s * .449, y, z) for z, y in side_], (s * .020, 0, 0), "brass", bevel=.004)
    p.box((.84, .010, .40), (0, .518, 0), "steel", bevel=0)
    for z in (-.18, .18):
        p.tube([(-.43, .580, z), (.43, .580, z)], .006, "brass", seg=6)
    for sx in (-1, 0, 1):
        for z in (-.18, .18):
            p.tube([(sx * .43, .510, z), (sx * .43, .585, z)], .005, "brass", seg=5)
    for i in range(10):
        x, z = -.34 + .17 * (i % 5), -.08 + .16 * (i // 5)
        p.lathe([(.043, 0), (.040, .030), (.026, .062), (0, .064)], (x, .523, z), "enamel", 10, caps=False, colour=CREAM)
    # the side everybody else sees: a brass sun
    p.box((.78, .21, .012), (0, .275, .240), "brass", bevel=.004)
    for i in range(9):
        a = math.radians(-76 + 19 * i)
        p.box((.012, .115, .006), (math.sin(a) * .115, .195 + math.cos(a) * .115, .248), "ink", (0, 0, -math.degrees(a)), bevel=0)
    p.lathe([(.042, 0), (.036, .010), (0, .016)], (0, .195, .245), "ink", 16, (90, 0, 0), caps=False)
    # the side that works
    p.box((.80, .085, .012), (0, .445, -.236), "steel", bevel=.004)
    p.lathe([(.034, 0), (.034, .014), (.029, .016), (0, .015)], (0, .447, -.240), "brass", 18, (-90, 0, 0), caps=False)
    p.lathe([(.028, 0), (0, .0005)], (0, .447, -.2552), "cream", 18, (-90, 0, 0), caps=False)
    p.box((.003, .020, .002), (.005, .454, -.257), "ink", (0, 0, 30), bevel=0)
    for s in (-1, 1):
        x = s * .20
        for d_ in (-.05, .05):
            p.lathe([(.012, 0), (.010, .008), (0, .009)], (x + d_ + s * .07, .447, -.241), "neon", 10, (-90, 0, 0), caps=False, colour="#ffb060" if d_ < 0 else "#66e8cd")
        p.lathe([(.032, .235), (.040, .245), (.040, .300), (.034, .310), (.034, .365)], (x, 0, -.135), "steel", 18)
        p.lathe([(.022, .196), (.034, .205), (.037, .236), (.034, .240)], (x, 0, -.135), "steel", 16)
        p.tube([(x, .222, -.165), (x, .214, -.215)], [.010, .008], "steel", seg=8, caps=False)
        p.tube([(x, .214, -.210), (x, .204, -.27), (x, .198, -.345)], [.011, .014, .012], "walnut", seg=8)
        for d_ in (-.012, .012):
            p.tube([(x + d_ * .4, .200, -.135), (x + d_, .185, -.135), (x + d_, .172, -.135)], .005, "steel", seg=6, caps=False)
        p.lathe([(.018, 0), (.028, .012), (.031, .048), (.026, .046), (0, .030)], (x, .1195, -.135), "enamel", 12, caps=False, colour=CREAM)
        p.lathe([(.016, 0), (.016, .020), (.022, .024), (.022, .040), (0, .044)], (s * .37, .447, -.240), "walnut", 12, (-90, 0, 0), caps=False)
        p.curve([(s * .37, .360, -.215), (s * .372, .300, -.240), (s * .378, .210, -.250), (s * .388, .155, -.268)], [.006, .005, .005, .0035], "steel", seg=6, steps=3)


def grinder(p):
    p.box((.17, .030, .26), (0, .018, 0), "ink", bevel=.008)
    p.box((.13, .25, .15), (0, .155, .03), "ink", bevel=.018, segments=2)
    p.lathe([(.055, .275), (.060, .285), (.060, .315), (.048, .325)], (0, 0, .02), "brass", 18, caps=False)
    p.lathe([(.045, .32), (.085, .44), (.088, .52)], (0, 0, .02), "glass_amber", 18, caps=False)
    p.lathe([(.042, .325), (.078, .435), (.03, .452), (0, .455)], (0, 0, .02), "choc", 16, caps=False)
    p.lathe([(.090, .518), (.092, .530), (.03, .540), (.012, .555), (0, .560)], (0, 0, .02), "ink", 18, caps=False)
    p.tube([(-.05, .17, -.045), (-.05, .165, -.12)], .005, "steel", seg=6)
    p.tube([(.05, .17, -.045), (.05, .165, -.12)], .005, "steel", seg=6)
    slab(p, [(-.022, .25, -.04), (.022, .25, -.04), (.014, .215, -.10), (-.014, .215, -.10)], (0, -.012, 0), "steel")


mc = r.part("espresso_machine", q(.72, 0, -.05), (0, 225, 0), touch=dict(sounds=["hiss"], burst="smoke", count=5, volume=.35, cooldown=1.2, at_local=[0, .3, 0], size=[.9, .5, .5]))
espresso(mc)
into(mc, place((-.72, 0, .02), (0, 6, 0)) @ place((-1.40, 0, 0)), grinder)
for i in range(3):
    x = -.55 - .27 * i
    for n_, dry in (("coffee", False), ("coffee_dry", True)):
        name = n_ + ("" if i == 0 else f"_{i + 1}")
        kw = dict(loose=True) if dry else dict(edible=dict(drink=True, hot=True, stages=["coffee_dry" + ("" if i == 0 else f"_{i + 1}")], returns=25, name="Coffee"))
        cc = r.part(n_, q(x, 0, .22), (0, 40 * i, 0), **kw)
        f.mug(cc, (0, 0, 0), ("deco_blue_gloss", "verdigris_gloss", "cream")[i], .085, .042, yaw=40 * i, drink=None if dry else "choc")
st_ = r.part("cake_stand", q(-.10, 0, .02), finest=.012, touch=dict(sounds=["china_0", "china_1"], volume=.35))
st_.lathe([(0, 0), (.090, 0), (.095, .010), (.040, .022), (.018, .040), (.014, .085), (.022, .125), (.060, .150)], (0, 0, 0), "brass", 36, caps=False)
st_.lathe([(.05, .149), (.195, .150), (.212, .158), (.210, .170), (.200, .166), (0, .164)], (0, 0, 0), "white", 64, caps=False)


def croissant(p, half=False):
    """Rolled from a triangle, so it is thickest in the middle: every turn of the dough comes out from under the next, pale where it was
    covered and almost burnt at its edge. half: what a bite leaves, with the hollow layers showing."""
    m = 12
    fat = lambda t: .0050 + .0232 * (1 - min(1, abs(t)) ** 1.9)
    TURNS = (.155, .400, .625, .830)
    stops = [(0, 1.0, .30)]             # how far along, how thick for its place, and how brown
    for a, b in zip(TURNS, TURNS[1:] + (1.0,)):
        stops += [(a - .012, 1.045, .95), (a + .012, .86, .05)] + ([((a + b) / 2, .985, .48)] if b < .9 else [((a + b) / 2, .97, .55)])
    stops += [(.985, .90, .95), (1.03, .30, .85)]
    line = sorted([(-t, k, c) for t, k, c in stops[1:]] + stops)
    if half:
        line = [q for q in line if q[0] < -.10] + [(-.075, 1.0, .35)]

    def at(i, j):
        t, k, _ = line[i]
        a = math.tau * (j % m) / m - math.pi / 2
        # The edge of a turn does not run straight round, for the dough was a triangle: it leans, and is furthest out on top.
        lean = t if abs(t) > .97 or i == len(line) - 1 and half else t + (.050 * math.cos(a + .6) - .020 * math.sin(a)) * (1 if t > 0 else -1 if t < 0 else 0)
        mid_ = Vector((lean * .056, .009 + .016 * (1 - min(1, lean * lean)), .024 * lean * lean - .010 - .012 * min(1, lean) ** 8))
        way = Vector((1, -.55 * lean, .80 * lean)).normalized()
        out = Vector((0, 1, 0)).cross(way).normalized()
        rad = fat(t) * k * (1 + .035 * noise.noise(Vector((t * 9, math.cos(a) * 1.5, math.sin(a) * 1.5))))
        q = mid_ + out * (rad * math.cos(a)) + way.cross(out) * (rad * -math.sin(a))
        q.y = max(q.y, .0004 + .0010 * abs(math.cos(a)))
        return q

    pts = [[at(i, j) for j in range(m)] for i in range(len(line))]

    def baked(i, j):
        brown = line[i][2] + .30 * math.sin(math.tau * (j % m) / m - math.pi / 2) - .12 + .35 * noise.noise(pts[i][j % m] * 70)
        return mix(mix("#d6a05a", "#b06a28", max(0, min(1, brown * 1.7))), "#62300e", max(0, min(1, brown * 1.5 - .72)))
    skinned(p, pts, "bread", baked, lambda i, j: (.02 + .46 * (line[i][0] + 1.04), .53 + .44 * (1 - abs(2 * j / m - 1))), ends=(True, not half))
    if half:                            # bitten: a thin shell, and in it the walls of the layers with nothing between them
        rim = pts[-1]
        mid_ = sum(rim, Vector()) / m
        inner = [[mid_ + (q - mid_) * k + Vector((dx + .0016 * noise.noise(q * 190 + Vector((k * 9, 0, 0))), 0, 0)) for q in rim] for k, dx in ((.92, .0010), (.74, -.0020), (.52, .0008), (.26, -.0016))]
        dye = ("#a8622a", "#f3dba0", "#d9ae66", "#f6e4b4", "#d2a45c")
        skinned(p, [rim] + inner, "bread", lambda i, j: dye[i], lambda i, j: crumb(([rim] + inner)[i][j % m].z * 2.3 + .025, ([rim] + inner)[i][j % m].y * 2.3 - .060), ends=(False, True), up=(1, 0, 0))


for i in range(6):
    a = i / 6 * 6.283
    p_ = q(-.10 + .122 * math.cos(a), .1655, .02 + .122 * math.sin(a))
    cr = r.part("croissant", p_, (0, 60 * i, 0), smooth_angle=52, edible=dict(stages=["croissant_bit" + ("" if i == 0 else f"_{i + 1}")], returns=30, name="Croissant", bite="bite", crumbcolour="#d99a4e"))
    croissant(cr)
    h = r.part("croissant_bit", p_, (0, 60 * i, 0), loose=True, smooth_angle=52)
    croissant(h, True)
bell = r.part("counter_bell", q(1.42, 0, .2), finest=.007, touch=dict(sounds=["ding"], volume=.6, cooldown=.15, margin=.03))
bell.lathe([(.052, 0), (.054, .008), (.046, .014), (.012, .015), (.010, .022)], (0, 0, 0), "ink", 24)
bell.lathe([(.046, .019), (.047, .021), (.0465, .029), (.0435, .0385), (.0385, .0465), (.0310, .0530), (.0210, .0578), (.0100, .0603), (.0060, .0612), (.0055, .070), (.0095, .0715), (.0100, .0745), (.0080, .0775), (0, .0785)], (0, 0, 0), "brass", 32, caps=False)
r.spot("bits", q(-1.0, .2, .1), of="steam", size=[.3, .3, .2], rate=3)


# -- the hearth --------------------------------------------------------------------------------------------------
# South-west, at the far end of the velvet lounge.
m = place((-WALL, G, -7.5), (0, 90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
h = r.part("hearth", (-WALL, G, -7.5), (0, 90, 0), solid=True)
h.box((2.34, .062, 1.06), (0, .027, .53), "marble_black", bevel=.010)
for s in (-1, 1):
    h.box((.46, .16, .57), (s * .79, .136, .285), "limestone", bevel=.010)
    h.box((.42, 1.07, .54), (s * .79, .750, .27), "limestone", bevel=.010)
    fluted = [(-.13 + .052 * i, 0) for i in range(6)]
    for x, _ in fluted:
        h.box((.030, .86, .022), (s * .79 + x, .72, .548), "verdigris_gloss", bevel=0)
    h.box((.32, .030, .034), (s * .79, .272, .550), "brass", bevel=.004)
    h.box((.32, .030, .034), (s * .79, 1.168, .550), "brass", bevel=.004)
    h.box((.022, .885, .40), (s * .569, .50, .22), "brick", bevel=0, colour="#6b4a40")
h.box((1.17, .345, .54), (0, 1.1125, .27), "limestone", bevel=.008)
h.box((1.17, .024, .03), (0, .950, .545), "brass", bevel=.004)
h.box((1.16, .90, .03), (0, .505, .02), "brick", bevel=0, colour="#4d3a36")
h.box((2.16, .040, .62), (0, 1.300, .31), "limestone", bevel=.008)
h.box((2.28, .062, .69), (0, 1.350, .345), "walnut", bevel=.012)
h.box((1.80, 2.84, .40), (0, 2.795, .20), "limestone", bevel=0)
for y, d_ in ((4.17, .03), (4.09, .015)):
    h.box((1.80 + 2 * d_, .085, .40 + d_), (0, y, (.40 + d_) / 2 - d_ / 6), "limestone", bevel=.008)
for i in range(9):                  # the sun, over the fire
    a = math.radians(-60 + 15 * i)
    ln = .50 - .03 * abs(i - 4)
    h.box((.022, ln, .020), (math.sin(a) * (.20 + ln / 2), 2.05 + math.cos(a) * (.20 + ln / 2), .406), "brass", (0, 0, -math.degrees(a)), bevel=.004)
h.lathe([(.165, 0), (.160, .018), (.10, .040), (0, .048)], (0, 2.05, .398), "brass", 20, (90, 0, 0), caps=False)
# firedogs, and logs with their ends sawn
for s in (-1, 1):
    h.curve([(s * .27, .06, .47), (s * .27, .11, .44), (s * .27, .115, .30), (s * .27, .115, .12), (s * .27, .06, .08)], .011, "iron", seg=6, steps=2)
    h.tube([(s * .27, .11, .44), (s * .27, .27, .45)], .011, "iron", seg=6)
    h.ball(.024, (s * .27, .285, .45), "brass", seg=10)


def log(p, c, yw, tl, ln, rad):
    a, b = math.radians(yw), math.radians(tl)
    d_ = Vector((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))
    c = Vector(c)
    p.tube([tuple(c - d_ * ln), tuple(c + d_ * ln * .1), tuple(c + d_ * ln)], [rad, rad * 1.06, rad * .94], "bark", seg=9, caps=False)
    for s in (-1, 1):
        up = Vector((0, 1, 0)).cross(d_).normalized()
        loft(p, [(c + d_ * s * (ln + e), up, d_.cross(up), rad * k, rad * k) for e, k in ((-.004, .98 if s < 0 else .93), (.003, .90))], "bread", 9, uv_all=PLAIN, colour="#c79a62")


for c_, yw, tl, ln in (((-.10, .185, .22), 4, 2, .33), ((.08, .185, .345), -5, -1, .32), ((.02, .285, .28), 12, 6, .29), ((-.06, .335, .20), -24, -12, .24)):
    log(h, c_, yw, tl, ln, .054)
h.sheet(lambda u, v: ((u - .5) * .96, .063 + .050 * (math.sin(math.pi * u) * math.sin(math.pi * v)) ** .6 * (1 + .3 * math.sin(u * 23) * math.sin(v * 17)), .06 + v * .42), 9, 5, "brick", colour="#2c2422")
for i in range(13):
    x, z = -.30 + .05 * i, .16 + .07 * ((i * 5) % 4)
    h.ball(.030 + .006 * (i % 3), (x, .100, z), "ember", (1.3, .75, 1), 3, (0, 47 * i, 0), rough=.5)
for i, (x, z, s) in enumerate(((0, .27, .50), (-.2, .3, .34), (.21, .26, .38))):
    r.spot("flame", q(x, .17, z), (0, 90, 0), name="log_fire", size=[s * .55, s, s * .55], relights=40, nouse=None if i == 0 else True,
           **(dict(light=dict(colour="#ff9a45", power=5, reach=6, bulb=.3)) if i == 0 else {}))
r.spot("sound", q(0, .4, .5), clip="loop_fire", volume=.45, reach=8, near=1)
r.spot("bits", q(0, .8, .3), of="embers", size=[.6, .8, .2], rate=5)
r.light(q(0, .55, .9), "#ff9a4a", 2.6, 5.5, bulb=.3)
# what a fire needs: a basket of logs, and irons on a stand
fs = r.part("log_basket", (-WALL, G, -7.5), (0, 90, 0), loose=True, burn=dict(takes=22, burnt=f.ash(r, q(-1.60, .002, .40), .26, seed=5), flame=1.3, damp=60))
fs.lathe([(0, 0), (.20, 0), (.235, .05), (.26, .24), (.275, .26), (.255, .26), (.22, .06), (0, .03)], (-1.60, 0, .40), "soft", 18, caps=False, colour="#a5794a")
for y in (.07, .20):
    fs.lathe([(.236 + (y - .05) * .13, y - .014), (.250 + (y - .05) * .13, y), (.236 + (y - .05) * .13, y + .014)], (-1.60, 0, .40), "soft", 18, caps=False, colour="#7d5730")
for s in (-1, 1):
    fs.curve([(-1.60 + s * .262, .25, .34), (-1.60 + s * .285, .33, .37), (-1.60 + s * .285, .33, .43), (-1.60 + s * .262, .25, .46)], .009, "soft", seg=5, steps=2, colour="#7d5730")
for dx, dz, y, yw, tl in ((-.03, -.07, .135, 6, 7), (.02, .065, .135, -8, -6), (0, 0, .190, 62, 14)):
    log(fs, (-1.60 + dx, y, .40 + dz), yw, tl, .150 if y < .19 else .20, .050)
fs = r.part("fireside", (-WALL, G, -7.5), (0, 90, 0))
fs.lathe([(.12, 0), (.115, .015), (.02, .03), (.010, .05), (.009, .62), (.02, .64), (0, .67)], (1.42, 0, .34), "brass", 16, caps=False)
for i in range(3):
    a = math.radians(30 + 120 * i)
    ox, oz = 1.42 + math.sin(a) * .07, .34 + math.cos(a) * .07
    fs.tube([(1.42, .565, .34), (1.42 + math.sin(a) * .085, .565, .34 + math.cos(a) * .085)], .005, "brass", seg=5)
    fs.tube([(ox, .08, oz), (ox, .60, oz)], .005, "iron", seg=6, caps=False)
    fs.ball(.014, (ox, .61, oz), "brass", seg=8)
    if i == 0:
        fs.box((.09, .11, .012), (ox, .10, oz), "iron", (0, 30, 0), bevel=.004)
    elif i == 1:
        fs.lathe([(0, .045), (.030, .045), (.034, .055), (.012, .17)], (ox, 0, oz), "walnut", 10)
    else:
        fs.tube([(ox, .10, oz), (ox, .075, oz + .0), (ox + .03, .10, oz + .02)], .005, "iron", seg=6)
for i, x in enumerate((-.72, -.5, .62)):
    cn = r.part("mantel_candle", q(x, 1.3815, .54), finest=.009)
    hh = (.16, .10, .13)[i]
    cn.lathe([(.048, 0), (.050, .006), (.030, .012), (.020, .020)], (0, 0, 0), "brass", 26, caps=False)
    cn.lathe([(.033, .014), (.036, .030), (.026, .030)], (0, 0, 0), "brass", 20, caps=False)
    cn.lathe([(.028, .022), (.0275, hh * .92), (.026, hh * .97), (.022, hh), (.016, hh * .985), (0, hh * .97)], (0, 0, 0), "cream", 20, caps=False)
    cn.tube([(0, hh * .975, 0), (.001, hh + .010, 0)], .0015, "ink", seg=4)
    r.spot("flame", q(x, 1.3815 + hh + .003, .54), name="mantel_flame", size=[.022, .05, .022], light=dict(colour="#ffb868", power=.35, reach=1.6, bulb=.03) if i == 0 else None)
# stockings, on hooks under the shelf
for i, (x, c) in enumerate(((-.43, "#c23343"), (.10, "#2f7d63"), (.60, "#1f5f86"))):
    h.curve([(x, 1.325, .685), (x, 1.325, .712), (x, 1.336, .718)], .004, "brass", seg=5, steps=2)
    sk = r.part("stocking", q(x, 1.318, .712), (0, 90, 0), swing=dict(sounds=["cloth_0", "cloth_1"], volume=.4, stiffness=22, damping=1.6, push=36, limit=40), loose=True, smooth_angle=60)
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    path = [((0, -.075), 0, .062, .026), ((0, -.15), 0, .060, .030), ((.004, -.25), 8, .061, .034), ((.012, -.293), 20, .066, .036), ((.026, -.332), 42, .070, .037), ((.055, -.366), 66, .061, .037), ((.092, -.382), 82, .053, .036), ((.128, -.387), 90, .048, .033), ((.156, -.388), 94, .037, .027), ((.173, -.388), 95, .021, .017), ((.180, -.388), 95, .006, .005)]
    rings = []
    for (px, py), an, ra, rb in path:
        a = math.radians(an)
        rings.append(((px, py, 0), (math.cos(a), math.sin(a), 0), Z, ra, rb))
    loft(sk, rings, "plush", 12, colour=lambda co, c=c: felt("#fff3e2" if co.x > .125 else c))
    loft(sk, [((0, y, 0), X, Z, ra, rb) for y, ra, rb in ((-.088, .066, .032), (-.080, .074, .040), (-.030, .076, .041), (-.020, .068, .034))], "plush", 12, colour=felt("#fff8ee"))
    sk.tube([(-.050, -.026, 0), (-.046, -.008, .003), (-.030, .004, .004), (-.008, .008, .002), (.006, .003, 0), (.004, -.006, -.002), (-.014, -.012, -.004), (-.038, -.026, -.003)], .0032, "plush", seg=5, _smooth=True, colour=felt(c))


def sofa(p, w, depth, n, colour, mat="soft", back=.54, pillows=()):
    """Faces +z. A seat of n cushions between two rolled arms."""
    dark = mix(colour, "#101418", .28)
    arm = .235 if n > 1 else .19
    inner = w - 2 * arm
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.lathe([(.016, 0), (.020, .012), (.034, .095)], (sx * (w / 2 - .11), 0, sz * (depth / 2 - .11)), "brass", 10, caps=False)
    p.box((w - .05, .26, depth - .10), (0, .216, 0), mat, bevel=.02, colour=dark)
    p.box((w - .08, .018, .02), (0, .115, depth / 2 - .050), "brass", bevel=0)
    for s in (-1, 1):
        puff(p, (arm, .52, depth - .02), (s * (w - arm) / 2, .355, .005), mat, r=.085, crown=(.010, .02, .015), round_=True, colour=colour)
        p.lathe([(arm * .36, 0), (arm * .35, .050), (0, .060)], (s * (w - arm) / 2, .525 - arm * .36, depth / 2 - .044), mat, 14, (90, 0, 0), caps=False, colour=dark)
        p.lathe([(.016, .010), (0, .024)], (s * (w - arm) / 2, .525 - arm * .36, depth / 2 + .002), "brass", 8, (90, 0, 0), caps=False)
    puff(p, (w - .04, .92, .20), (0, .575, -depth / 2 + .125), mat, (-4, 0, 0), r=.08, crown=(0, .02, .02), round_=True, colour=dark)
    cw_ = inner / n
    for i in range(n):
        x = -inner / 2 + cw_ * (i + .5)
        sz_ = (cw_ - .012, .20, depth - .30)
        at = (x, .435, .135)
        puff(p, sz_, at, mat, r=.045, crown=(.004, .018, .012), but=((1, -1), (2, -1)), colour=colour)
        piping(p, sz_, at, mat, r=.045, colour=dark)
        puff(p, (cw_ - .02, back, .19), (x, .535 + back / 2, -depth / 2 + .30), mat, (-9, 0, 0), r=.07, crown=(.006, .02, .035), but=((1, -1), (2, -1)), round_=True, colour=colour)
    for x, yw in pillows:
        pillow(p, (x, .735, -depth / 2 + .53), .44, "lounge", (-20, yw, 4 * (1 if yw > 0 else -1)), n=8, fat=.42, uv_scale=(1, 1), cord="#5c3a1e", colour="#e8b65a" if yw > 0 else "#e9dfc8")


TEAL, RUST = SEA, CLAY
SW_ = lambda x, z, yaw=0: corner(SW, (x, 0, z), yaw)
into(r.part("sofa", (0, RUG, 0), smooth_angle=62, lm=0), SW_(15.5, 8.955, facing(SW, "x")), lambda p: sofa(p, 3.55, 1.09, 3, TEAL, pillows=((-1.24, 14), (1.20, -18))))
into(r.part("sofa", (0, RUG, 0), smooth_angle=62, lm=0), SW_(8.955, 15.5, facing(SW, "z")), lambda p: sofa(p, 3.55, 1.09, 3, RUST, pillows=((-1.26, 20), (1.22, -10))))
into(r.part("sofa", (0, RUG, 0), smooth_angle=62, lm=0), SW_(10.80, 10.80, facing(SW, "both")), lambda p: sofa(p, 3.55, 1.08, 3, TEAL, pillows=((-1.18, 12), (1.27, -16))))
for (x, z), yw in (((-17.98, -8.72), -46), ((-17.98, -6.63), -118)):
    p = r.part("armchair", (x, RUG, z), (0, yw, 0), solid=True, lm=0, smooth_angle=62, burn=dict(takes=18, burnt=f.ash(r, (x, RUG + .0065, z), .42, seed=round(-yw)), flame=1.7, damp=60))
    sofa(p, .95, .88, 1, "#a83a44", back=.46)
    places(place((x, 0, z), (0, yw, 0)), (0,), .52, .10, "armchair")
for at_, wall in (((15.5, 8.955), "x"), ((8.955, 15.5), "z"), ((10.80, 10.80), "both")):
    places(SW_(*at_, facing(SW, wall)), (-1.02, 0, 1.02), .53, .12, "sofa")
rg = r.part("hearth_rug", (-17.72, RUG + .0015, -7.66), (0, 6, 0), smooth_angle=60)
oval = lambda u, v, k, y: (math.cos(2 * math.pi * u) * .88 * k * (1 + .02 * math.sin(14 * math.pi * u)), y, math.sin(2 * math.pi * u) * .50 * k * (1 + .02 * math.cos(10 * math.pi * u)))
rg.sheet(lambda u, v: oval(u, v, 1 - .10 * v, .004 + .016 * min(1, v * 2)), 56, 2, "velvet_green")
rg.sheet(lambda u, v: oval(u, v, .91 * (1, 2 / 3, 0)[round(v * 2)], (.018, .028, .028)[round(v * 2)]), 56, 2, "carpet_cream")
seats("lounge_stools", SW, both([(17.0, 6.96), (14.0, 6.96)]), both([(15.5, 7.36)]), "oak")


def saucer(p, k):
    """What is on a coffee table: a brass dish, and whatever was put down there."""
    p.lathe([(.09, .4385), (.176, .470), (.182, .478), (.09, .452), (0, .450)], (0, 0, 0), "brass", 22, caps=False)
    if k == 0:
        for i in range(5):
            a = i * 1.2566
            p.ball(.028, (math.sin(a) * .06, .480, math.cos(a) * .06), "bread", (1, .9, 1.25), 14, (0, 70 * i, 0), uv_all=PLAIN, colour="#9a6234")
        p.ball(.028, (0, .499, 0), "bread", (1.2, .9, 1), 14, uv_all=PLAIN, colour="#a86e3c")
    elif k == 1:
        for i, (rad, hh) in enumerate(((.034, .15), (.028, .09))):
            p.lathe([(rad, .452), (rad * .98, .45 + hh), (0, .447 + hh)], (.05 - .09 * i, 0, .02 - .05 * i), "cream", 14, caps=False)
            p.tube([(.05 - .09 * i, .445 + hh, .02 - .05 * i), (.051 - .09 * i, .465 + hh, .02 - .05 * i)], .0015, "ink", seg=4)
    else:
        for i in range(5):
            p.ball(.034, (math.sin(i * 1.2566) * .072, .487, math.cos(i * 1.2566) * .072), "lacquer", (1, .95, 1), 16, colour=("#e08a3c", "#d9762e")[i % 2])
    for i, (w, d_, hh, c) in enumerate(((.27, .20, .030, "#1f5f86"), (.24, .17, .024, "#d9a64e"), (.21, .15, .026, "#8e3b36"))[:3 - k % 2]):
        book(p, place((-.36, .438 + (0, .030, .054)[i], .10), (0, 18 + 23 * i, 0)) @ place((0, 0, 0), (0, 0, -90)) @ place((-hh / 2, 0, 0)), hh, d_, w, c, True)


BOOKS = ("#8e3b36", "#c9a24b", "#2f5d73", "#e6dcc3", "#4f6f4a", "#6b4a6e", "#c4703f", "#1f2f46", "#b9b09a")


def book(p, m_, t, hh, d, c, foot=False, shelved=False):
    """Stands on its end with its spine towards +z: t thick, hh high, d deep. Two boards round a block of paper."""
    s = t / 2
    b = bmesh.new()
    out = [(-s, -d), (-s, -.003), (-s * .55, 0), (s * .55, 0), (s, -.003), (s, -d)]
    lo, hi = [b.verts.new((x, 0, z)) for x, z in out], [b.verts.new((x, hh, z)) for x, z in out]
    for i in range(5):
        b.faces.new([lo[i], hi[i], hi[i + 1], lo[i + 1]])
    b.normal_update()
    if b.faces[:][2].normal.z < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "lacquer", m_, smooth=False, colour=c)
    # the paper, seen from above and behind, a little below the boards
    b = bmesh.new()
    v = [b.verts.new(q) for q in ((-s, hh, -d), (-s, hh, -.004), (s, hh, -.004), (s, hh, -d), (-s, 0, -d), (s, 0, -d))]
    b.faces.new([v[0], v[1], v[2], v[3]])
    if not shelved:                         # in a bookcase, that end is against the back of it
        b.faces.new([v[0], v[3], v[5], v[4]])
    b.normal_update()
    for f_, want in zip(b.faces[:], ((0, 1, 0), (0, 0, -1))):
        if f_.normal.dot(Vector(want)) < 0:
            f_.normal_flip()
    if foot:
        b.faces.new([b.verts.new(q) for q in ((-s, 0, -d), (s, 0, -d), (s, 0, -.004), (-s, 0, -.004))])
        b.normal_update()
        if b.faces[:][-1].normal.y > 0:
            b.faces[:][-1].normal_flip()
    p._take(b, "lacquer", m_, smooth=False, colour="#e4d7ba")
    bound(p, m_, s, hh, c)


gilder = random.Random(1927)


def bound(p, m_, s, hh, c):
    """What a binder does to a spine: gilt lines, a label, or raised cords. Some have had nothing done."""
    def strip(y0, y1, mat, **kw):
        p.mesh([tuple(m_ @ Vector(v)) for v in ((-s * .55, y0, .0011), (s * .55, y0, .0011), (s * .55, y1, .0011), (-s * .55, y1, .0011))], [(0, 1, 2, 3)], mat, closed=False, smooth=False, **kw)
    kind, pale = gilder.random(), sum(int(c[i:i + 2], 16) if isinstance(c, str) else c[i // 2] * 255 for i in (1, 3, 5)) > 400
    if kind < .16:
        return
    if kind < .62:
        for y in ((.018, .028) if kind < .40 else (.022,)) + (hh - .024,):
            strip(y, y + .0032, *(("lacquer",) if pale else ("brass",)), **(dict(colour="#5a2f28") if pale else {}))
    if .30 < kind < .80:
        at, tall = hh * gilder.uniform(.62, .74), min(.034, hh * .14)
        strip(at - tall / 2, at + tall / 2, "lacquer", colour=gilder.choice(("#2b3a55", "#7a2a28") if pale else ("#efe4c8", "#1c1f27", "#7a2a28")))
    if kind >= .80:
        for i in range(4):
            y = hh * (.17 + .21 * i)
            strip(y - .0028, y + .0028, "lacquer", colour=mix(c, "#0c0a0a", .42) if i % 2 else mix(c, "#ffffff", .30))


p = r.part("coffee_tables", (0, RUG, 0), smooth_angle=45)
for k, (x, z, yw) in enumerate(((15.5, 7.35, 20), (7.35, 15.5, 130), (9.66, 9.66, 250))):
    into(p, SW_(x, z, yw), lambda p: (pedestal(p, .65, .4385, foot=.36), saucer(p, k)))


def bookcase(p, w, rows, kinds):
    """Faces +z, its back at z = 0. Cupboards below, books above. It stands 2.48 high."""
    D, U = .42, .30
    H_ = 2.4825
    p.box((w - .06, .09, D - .06), (0, .045, D / 2 - .03), "ink", bevel=0)
    p.box((w, .60, D), (0, .39, D / 2), "walnut", bevel=0, spin_uv=1)
    p.box((w + .04, .035, D + .03), (0, .7075, D / 2 + .01), "walnut", bevel=.008)
    n = 3 if w > 1.5 else 2
    for i in range(n):
        x = -w / 2 + w / n * (i + .5)
        framed(p, w / n - .016, .565, (x, .39, D - .001), "walnut", .065, .022, .012)
        p.lathe([(.007, 0), (.006, .014), (.014, .020), (.011, .030), (0, .033)], (x + (w / n / 2 - .045) * (1 if i % 2 else -1), .52, D + .020), "brass", 9, (90, 0, 0), caps=False)
    for s in (-1, 1):
        p.box((.035, H_ - .80, U), (s * (w / 2 - .0175), (.725 + H_ - .075) / 2, U / 2), "walnut", bevel=0, spin_uv=1)
    p.box((w - .07, H_ - .80, .015), (0, (.725 + H_ - .075) / 2, .0075), "walnut", bevel=0, spin_uv=1)
    p.box((w + .02, .05, U + .015), (0, H_ - .055, U / 2 + .006), "walnut", bevel=.008)
    p.box((w + .07, .030, U + .040), (0, H_ - .015, U / 2 + .020), "walnut", bevel=.010)
    p.box((w - .02, .012, .012), (0, H_ - .088, U + .001), "brass", bevel=0)
    floors = [.725, 1.115, 1.485, 1.855, H_ - .08]
    for y in floors[1:4]:
        p.box((w - .072, .026, U - .015), (0, y - .013, U / 2 + .003), "oak", bevel=.004)
    for row in range(rows):
        y, room_ = floors[row], floors[row + 1] - floors[row] - .05
        x, end = -w / 2 + .045, w / 2 - .045
        kind = kinds[row]
        while x < end - .02:
            if kind and x > -w / 2 + .1 + kind[0] * (w - .2):
                ornament(p, kind[1], x + .14, y, U * .52)
                x += .29
                kind = None
                continue
            stop = end if not kind else min(end, -w / 2 + .1 + kind[0] * (w - .2) + .03)
            t = rng.uniform(.034, .076)
            if x + t > stop:
                if kind:
                    x = stop
                    continue
                break
            hh = min(room_, rng.uniform(.19, .29))
            lean = 0
            last = x + t > stop - .06
            book(p, place((x + t / 2, y, U - rng.uniform(.025, .05)), (0, 0, 0)), t - .0015, hh, rng.uniform(.15, .20), mix(rng.choice(BOOKS), "#14161c", rng.uniform(.02, .24)), shelved=True)
            x += t


def ornament(p, kind, x, y, z):
    if kind == "vase":
        crockery.crock(p, "60", (x, y, z), scale=1.2)
    elif kind == "globe":
        p.lathe([(.06, 0), (.055, .012), (.010, .022), (.010, .055)], (x, y, z), "brass", 14, caps=False)
        p.ball(.082, (x, y + .14, z), "deco_blue_gloss", seg=16)
        p.tube([(x + math.sin(a) * .092, y + .14 + math.cos(a) * .092, z) for a in (math.radians(20 + 22.5 * i) for i in range(9))], .004, "brass", seg=4)
    elif kind == "rabbit":
        usa(p, (x, y, z), 8, .19, "#efe6d2", mat="enamel")
    elif kind == "box":
        p.box((.20, .10, .13), (x, y + .05, z), "verdigris_gloss", (0, 9, 0), bevel=.006)
        p.box((.21, .022, .14), (x, y + .108, z), "brass", (0, 9, 0), bevel=.005)
    elif kind == "bowl":
        crockery.crock(p, "19", (x, y, z), scale=1.2)


def usa(p, at, yaw, s, body, inner="ceri_pink", mat="plush", seg=9, arms=False, tilt=0):
    """A rabbit to sit on a shelf: s is how high it is to the top of its head."""
    m_ = place(at, (tilt, yaw, 0), s)
    e = lambda c, rad, sc, rot=(0, 0, 0), mt=mat, sg=seg, **k: p.ball(rad * s, tuple(m_ @ Vector(c)), mt, sc, sg, (rot[0] + tilt, rot[1] + yaw, rot[2]), **k)
    k, small = dict(colour=body, soft_to=75), max(8, round(seg * .7))
    e((0, .29, 0), .30, (1, .98, .92), **k)
    e((0, .74, .04), .255, (1.05, .92, .95), sg=seg + 1, **k)
    for x in (-1, 1):
        e((x * .11, 1.14, -.02), .078, (1, 3.2, .62), (-6, 0, x * -9), sg=small, **k)
        e((x * .17, .075, .19), .10, (1, .7, 1.6), sg=small, **k)
        p.ball(.030 * s, tuple(m_ @ Vector((x * .10, .79, .272))), "ink", (1, 1.2, .5), 3, (tilt, yaw, 0))
        if arms:
            e((x * .23, .40, .17), .08, (.9, 1.5, .9), (30, 0, x * 20), sg=small, **k)
    p.ball(.024 * s, tuple(m_ @ Vector((0, .725, .285))), inner, (1.2, .8, .7), 3, (tilt, yaw, 0))


for q_, at, w, kinds, sd in ((NW, (15.5, 9.772), 1.86, ((.30, "globe"), (.72, "vase"), None, (.52, "bowl")), 1), (SW, (13.09, 9.772), 1.20, ((.5, "box"), None, (.35, "rabbit"), (.62, "vase")), 2), (SW, (9.772, 18.47), 1.86, (None, (.44, "bowl"), (.78, "globe"), (.25, "rabbit")), 3)):
    wall = "x" if at[1] < at[0] else "z"
    x, z = at[0] * q_[0], at[1] * q_[1]
    p = r.part("bookcase", (x, G, z), (0, facing(q_, wall), 0), smooth_angle=30)
    bookcase(p, w, 4, kinds)
    p.box((w - .01, 1.95, .055), (0, .985, -.024), "walnut", bevel=0, spin_uv=1)
    r.spot("touch", tuple(place((x, G, z), (0, facing(q_, wall), 0)) @ Vector((0, 1.55, .2))), (0, facing(q_, wall), 0), name="books", size=[w - .1, 1.5, .28], sounds=["book_0", "book_1"], volume=.35, cooldown=.25)

# -- the mirror ------------------------------------------------------------------------------------------------------
mr = r.part("mirror_frame", (-7.5, G, -WALL))
mr.box((2.80, 2.66, .024), (0, 1.45, .012), "ink", bevel=0)
for s in (-1, 1):
    mr.box((.115, 2.86, .068), (s * 1.42, 1.43, .031), "brass", bevel=.012)
    mr.box((.030, 2.80, .085), (s * 1.42, 1.43, .0425), "deco_blue_gloss", bevel=.006)
    mr.lathe([(.085, 0), (.080, .015), (.040, .030), (0, .036)], (s * 1.42, 2.80, .060), "brass", 18, (90, 0, 0), caps=False)
mr.box((2.96, .13, .080), (0, .065, .040), "brass", bevel=.012)
for i, w in enumerate((2.94, 2.34, 1.66, .96)):
    mr.box((w, .098, .082 - .012 * i), (0, 2.80 + .094 * i, (.082 - .012 * i) / 2 - .003 * i), "brass" if i % 2 == 0 else "deco_blue_gloss", bevel=.010)
for i in range(5):
    a = math.radians(-44 + 22 * i)
    mr.box((.016, .27, .012), (math.sin(a) * .16, 2.80 + math.cos(a) * .16, .088), "brass", (0, 0, -math.degrees(a)), bevel=0)
r.spot("mirror", (-7.5, G + 1.44, -WALL + .030), (0, 0, 0), name="lounge_mirror", size=[2.725, 2.60])
for s in (-1, 1):
    gl = r.part("mirror_lamp", (-7.5 + s * 1.62, G + 1.9, -WALL), lamp=dict(bulb="lamp_glass", light=dict(colour="#ffdcb0", power=1.1, reach=3.2, at=[0, 0, .2], bulb=.1)))
    gl.box((.075, .30, .016), (0, 0, .008), "brass", bevel=.005)
    for y in (-.21, .21):
        gl.lathe([(.034, 0), (.050, .008), (.050, .030), (.040, .036)], (0, y - .018, .092), "brass", 16)
        gl.tube([(0, y * .5, .012), (0, y * .85, .040), (0, y, .070)], .009, "brass", seg=6, caps=False)
    gl.lathe([(.043, -.195), (.045, 0), (.043, .195)], (0, 0, .092), "lamp_glass", 16, caps=False)
r.light((-7.5, G + 2.6, -18.4), "#ffe3c0", 1.8, 4, bulb=.2)

# -- the arcade ---------------------------------------------------------------------------------------------------------
# A rabbit in lights, on the chamfered wall behind the machines.
WD = 16.132                           # how far the chamfered wall is from the middle


def onwall(a, y, sx=1, sz=-1):
    return ((WD - a) / 2 ** .5 * sx, y, (WD + a) / 2 ** .5 * sz)


GO = .105                             # the glass stands this far off the wall, clear of the brass on it
P = lambda pts: [(x, y, GO) for x, y in pts]


def clips(p, spots):
    """Little glass feet, and the rail they are fixed to."""
    for x, y in spots:
        p.tube([(x, y, .050), (x, y, GO - .006)], .0045, "steel", seg=5, caps=False)


nz = r.part("neon_usagi", onwall(0, G + 2.62), (0, -45, 0), lamp=dict(bulb="neon_pink", text="Neon", light=dict(colour="#ff5aa6", power=3.2, reach=5, at=[0, 0, .5], bulb=.4)))
head = [(math.cos(a) * .34, math.sin(a) * .28 - .1) for a in [math.radians(128 + 284 * i / 24) for i in range(25)]]
nz.tube(P(head), .013, "neon_pink", seg=7)
for s in (-1, 1):
    nz.curve(P([(s * .20, .12), (s * .30, .45), (s * .22, .72), (s * .10, .66), (s * .06, .30), (s * .045, .17)]), .013, "neon_pink", seg=6)
    nz.ball(.022, (s * .13, -.06, GO), "neon_pink", seg=8)
    nz.tube([(s * .13, -.06, .05), (s * .13, -.06, GO - .015)], .006, "steel", seg=5, caps=False)
    nz.tube(P([(s * .22, -.17), (s * .42, -.14)]), .007, "neon_pink", seg=5)
nz.curve(P([(-.05, -.16), (-.025, -.19), (0, -.16), (.025, -.19), (.05, -.16)]), .009, "neon_pink", seg=6)
for y, w in ((-.06, .80), (.42, .64)):
    nz.box((w, .026, .012), (0, y, .049), "ink", bevel=.003)
    for x in (-.215, .215):
        nz.tube([(x, y, 0), (x, y, .046)], .012, "ink", seg=8, caps=False)
clips(nz, [(-.335, -.06), (.335, -.06), (-.285, .42), (.285, .42), (-.075, .42), (.075, .42)])
for s in (-1, 1):
    nz.tube([(s * .30, -.157, GO), (s * .30, -.06, .055)], .004, "steel", seg=5, caps=False)
nz.tube([(0, -.162, GO), (0, -.06, .055)], .004, "steel", seg=5, caps=False)
nz.box((.26, .10, .06), (0, .42, .029), "ink", bevel=.008)
lk = r.part("neon_leek", onwall(1.386, G + 2.55), (0, -45, 0), lamp=dict(bulb="neon_teal", text="Neon", light=dict(colour="#35e0cc", power=1.6, reach=4, at=[0, 0, .4], bulb=.3)))
lk.tube(P([(-.02, -.45), (-.02, .12)]), .013, "neon_teal", seg=6)
lk.tube(P([(.05, -.45), (.05, .12)]), .013, "neon_teal", seg=7)
lk.curve(P([(-.02, .12), (-.10, .34), (-.24, .46)]), .013, "neon_teal", seg=7)
lk.curve(P([(.015, .14), (.02, .36), (-.02, .56)]), .013, "neon_teal", seg=7)
lk.curve(P([(.05, .12), (.14, .32), (.27, .40)]), .013, "neon_teal", seg=7)
lk.box((.095, .80, .012), (.015, .02, .049), "ink", bevel=.003)
for y in (-.32, .10):
    lk.tube([(.015, y, 0), (.015, y, .046)], .012, "ink", seg=8, caps=False)
    lk.tube([(-.02, y, GO), (-.02, y, .052)], .0045, "steel", seg=5, caps=False)
    lk.tube([(.05, y, GO), (.05, y, .052)], .0045, "steel", seg=5, caps=False)
lk.tube([(.0195, .33, GO), (.0195, .33, .052)], .0045, "steel", seg=5, caps=False)
lk.box((.09, .20, .05), (.015, -.45, .022), "ink", bevel=.006)
for x, z, c in ((8.0, -15.3, "#ff6fb0"), (15.3, -8.0, "#53d8d0"), (9.6, -9.6, "#b08cff")):
    r.light((x, G + 1.3, z), c, 2.2, 5, bulb=.3)

# After the uprights of 1980: two feet and a bit wide, a head taller than a person's shoulder, a tube that lies back.
SIDE = [(-.40, .02), (.24, .02), (.24, .10), (.27, .13), (.27, .73), (.425, .80), (.452, .845), (.445, .885), (.205, .957), (.115, 1.530), (.335, 1.585), (.38, 1.63), (.38, 1.815), (.352, 1.84), (-.40, 1.84)]
SHEET = dict(screen=lambda k: (k * 409, 0, 408, 306), sign=lambda k: (k % 3 * 682, 308 + k // 3 * 188, 680, 186), deck=lambda k: (k * 409, 684, 408, 172), card=lambda k: (1364, 496, 680, 142))
r.mat("arcade_lit", "#5a5a5a", tex="arcade_big_x", glow="#ffffff", power=.95, relief=False, gloss=.8)
r.mat("arcade_print", "#ffffff", tex="arcade_big_x", relief=False, gloss=.45)


def cabinet(p, accent, what, k):
    """An arcade machine, 1.84 high. It faces +z."""
    W2 = .31
    dim = mix(accent, "#101418", .45)
    game = SHOWS.index(what)

    def pasted(kind, m, w, h, mat, bow=0, n=1):
        """One of the pictures on the sheet, w by h, facing the +z of m."""
        x, y, a, b = SHEET[kind](game)
        p.sheet(lambda u, v: m @ Vector(((.5 - u) * w, (v - .5) * h, bow * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2))), n, n, mat, uv_at=((x + 1) / 2048, 1 - (y + b - 1) / 1024), uv_scale=((a - 2) / 2048, (b - 2) / 1024))
    for s in (-1, 1):
        slab(p, [(s * W2, y, z) for z, y in SIDE], (s * .020, 0, 0), "lacquer", colour="#1d2027")
        # two stripes of the machine's own colour sweep up its sides
        for wide, up, col in ((.15, 0, accent), (.045, .18, dim)):
            slab(p, [(s * (W2 + .0195), y + up, z) for z, y in ((-.394, .50), (.262, .22), (.262, .22 + wide), (-.394, .50 + wide))], (s * .0025, 0, 0), "lacquer", colour=col)
        # the bright edge, which laps a little over both faces of the board
        b = bmesh.new()
        n_ = len(SIDE)
        strip = []
        for i in range(n_):
            a, c_, e = Vector(SIDE[i - 1]), Vector(SIDE[i]), Vector(SIDE[(i + 1) % n_])
            n1, n2 = Vector(((c_ - a).y, -(c_ - a).x)).normalized(), Vector(((e - c_).y, -(e - c_).x)).normalized()
            o = (n1 + n2) / (1 + n1.dot(n2)) * .003
            out_, in_ = c_ + o, c_ - o * 1.5
            strip.append([b.verts.new(q) for q in ((s * (W2 - .003), in_.y, in_.x), (s * (W2 - .003), out_.y, out_.x), (s * (W2 + .024), out_.y, out_.x), (s * (W2 + .024), in_.y, in_.x))])
        for i in range(n_ - 1):
            for k_ in ((0, 1, 2) if 7 <= i <= 12 else (1, 2)):  # inside, it shows beside the glass
                b.faces.new([strip[i][k_], strip[i][k_ + 1], strip[i + 1][k_ + 1], strip[i + 1][k_]])
        b.normal_update()
        if next(f for f in b.faces if abs(f.normal.x) < .1).normal.y > 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "lacquer", Matrix(), colour=accent)
    p.box((.62, 1.81, .02), (0, .93, -.388), "ink", bevel=0)
    p.box((.62, .02, .74), (0, 1.828, -.020), "ink", bevel=0)
    p.box((.62, .05, .60), (0, .045, -.08), "ink", bevel=0)
    # front: a kick plate, and a door for the money with its two slots
    p.box((.62, .70, .02), (0, .375, .246), "lacquer", bevel=0, colour="#1d2027")
    p.box((.58, .10, .004), (0, .10, .257), "steel", bevel=0)
    p.box((.30, .37, .012), (0, .425, .260), "steel", bevel=0)
    p.box((.27, .34, .010), (0, .425, .264), "lacquer", bevel=0, colour="#22252f")
    for x in (-.062, .062):
        p.box((.070, .105, .008), (x, .515, .271), "steel", bevel=0)
        p.box((.044, .050, .006), (x, .522, .2745), "neon", bevel=0, colour="#ff7a4a")
        p.box((.0035, .028, .002), (x, .522, .2782), "ink", bevel=0)
        p.box((.060, .060, .008), (x, .325, .2705), "steel", bevel=0)
        p.box((.044, .040, .004), (x, .322, .2755), "ink", bevel=0)
    p.lathe([(.011, 0), (.010, .006), (0, .007)], (0, .425, .2685), "brass", 8, (90, 0, 0), caps=False)
    # the deck, with a printed film on it: a stick for the left hand, buttons for the right, and who is playing
    tip = math.degrees(math.atan2(.072, .240))
    m_ = place((0, .921, .325), (tip, 0, 0))
    q_ = lambda x, y, z: tuple(m_ @ Vector((x, y, z)))
    p.box((.62, .022, .262), q_(0, -.013, 0), "lacquer", (tip, 0, 0), bevel=0, colour="#1d2027")     # 3 mm under its film
    pasted("deck", m_ @ place((0, .0012, 0), (-90, 0, 0)), .62, .262, "arcade_print")
    slab(p, [(-W2, .725, .262), (-W2, .80, .421), (-W2, .845, .448), (-W2, .876, .443), (-W2, .876, .262)], (2 * W2, 0, 0), "lacquer", colour="#1d2027")
    u_ = lambda x: (.5 - x / 408) * .62
    v_ = lambda y: (y / 172 - .5) * .262
    x, z = u_(100), v_(84)
    p.lathe([(.024, .001), (.022, .006), (0, .007)], q_(x, 0, z), "ink", 12, (tip, 0, 0), caps=False)
    p.tube([q_(x, .006, z), q_(x + .004, .062, z - .003)], .0048, "steel", seg=6, caps=False)
    p.ball(.0175, q_(x + .005, .072, z - .003), "lacquer", seg=10, colour=CORAL)
    for i in range(6):
        x, z = u_(268 + 35 * (i % 3)), v_(66 + 36 * (i // 3) + (8, 0, 2)[i % 3])
        c = (CORAL, CREAM, CREAM, accent, CREAM, CORAL)[i]
        p.lathe([(.0165, .001), (.0148, .0090), (0, .0128)], q_(x, 0, z), "lacquer", 8, (tip, 0, 0), caps=False, colour=c)
    for x in (178, 230):
        p.lathe([(.0125, .001), (.0112, .0060), (0, .009)], q_(u_(x), 0, v_(42)), "lacquer", 8, (tip, 0, 0), caps=False, colour=CREAM)
    # the tube lies back behind a dark surround; two cards on the slope under it
    back = -math.degrees(math.atan2(.090, .573))
    m_ = place((0, 1.2435, .160), (back, 0, 0))
    q_ = lambda x, y, z: tuple(m_ @ Vector((x, y, z)))
    o_, i_ = [(-.31, -.291), (.31, -.291), (.31, .291), (-.31, .291)], [(-.255, -.170), (.255, -.170), (.255, .2125), (-.255, .2125)]
    b = bmesh.new()
    A_, B_ = [b.verts.new((x, y, -.004)) for x, y in o_], [b.verts.new((x, y, -.085)) for x, y in i_]
    for i in range(4):
        j = (i + 1) % 4
        b.faces.new([A_[i], A_[j], B_[j], B_[i]])
    p._take(b, "ink", m_, smooth=False)
    pasted("screen", m_ @ place((0, .02125, -.0865), (0, 0, 0)), .512, .384, "arcade_lit", .016, 4)
    slope = math.degrees(math.atan2(.121, .081))
    pasted("card", m_ @ place((0, -.2315, -.0425), (-(90 - (90 - slope)), 0, 0)), .42, .088, "arcade_print")
    # over it, the speaker and the sign
    slab(p, [(-W2, 1.532, .112), (-W2, 1.587, .333), (-W2, 1.634, .362), (-W2, 1.634, .112)], (2 * W2, 0, 0), "ink")
    for i in range(4):
        p.box((.20, .004, .010), (0, 1.5445 + .0112 * i, .170 + .045 * i), "steel", (-14, 0, 0), bevel=0)
    p.box((.62, .20, .02), (0, 1.727, .356), "ink", bevel=0)
    pasted("sign", place((0, 1.7265, .3690)), .616, .168, "arcade_lit")
    for y in (1.638, 1.815):
        p.box((.618, .014, .010), (0, y, .3705), "steel", bevel=0)


SHOWS = ("carrot", "moon", "rabbit", "star", "heart")
TINTS = (CORAL, BLUE, GOLD, MINT, PINK)
NIGHTS = ("#0c0716", "#060a22", "#1c0d06", "#041820", "#1b0618")
# Where the glass is from the middle of the deck, a little in front of the picture that is printed there.
BACK = -math.degrees(math.atan2(.090, .573))
TUBE = dict(at=[round(v, 5) for v in place((0, 1.2435 - .921, .160 - .325), (BACK, 0, 0)) @ Vector((0, .02125, -.0835))], tilt=round(BACK, 4), size=[.512, .384], bow=.016)
XS = tuple(12.92 + 1.032 * k for k in range(6))
bays = (("x", [(x, 9.0) for x in XS], ("carrot", "moon", "rabbit", "star", "heart", "carrot")),
        ("z", [(9.0, z) for z in XS], ("star", "heart", "carrot", "moon", "rabbit", "star")),
        ("both", [((15.314 - a) / 2 ** .5, (15.314 + a) / 2 ** .5) for a in (1.05, 0, -1.05)], ("heart", "rabbit", "moon")))
for wall, spots, shows in bays:
    yw = facing(SE, wall)
    p = r.part("cabinets", (0, RUG, 0))
    for k, (x, z) in enumerate(spots):
        into(p, corner(SE, (x, 0, z), yw), lambda p: cabinet(p, TINTS[SHOWS.index(shows[k])], shows[k], k))
        game = SHOWS.index(shows[k])
        r.spot("arcade", tuple(corner(SE, (x, RUG, z), yw) @ Vector((0, .921, .325))), (0, yw, 0), game=game, night=NIGHTS[game], stick=[.163, .072, -.003], glass=TUBE,
               size=[.6, .12, .28], at_local=[0, .03, 0], sounds=["click"], burst="stars", count=2, burstcolour=TINTS[game], volume=.4, cooldown=.08)
seats("arcade_stools", SE, both([(x, 7.86) for x in XS]) + [(8.98, 10.81), (9.90, 9.90), (10.81, 8.98)], [at_ for _, spots, _ in bays for at_ in spots], "soft", "#343945")

def starry(p, at, rot, rad, mat, thick):
    """A five-pointed star with a ridge along each arm, facing +z."""
    b = bmesh.new()
    ring = [b.verts.new((math.sin(k * math.pi / 5) * rad * (1 if k % 2 == 0 else .48), math.cos(k * math.pi / 5) * rad * (1 if k % 2 == 0 else .48), 0)) for k in range(10)]
    for z in (thick / 2, -thick / 2):
        c = b.verts.new((0, 0, z))
        for k in range(10):
            b.faces.new([ring[k], ring[(k + 1) % 10], c])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    p._take(b, mat, place(at, rot), smooth=False)


# A claw machine with nothing in it but rabbits. The front is real glass. ClawRules.cs knows its measurements.
PASTEL = ("#ffffff", "#ffd0df", "#c9efe2", "#dccbff", "#ffe6b0", "#bfe3ff")
m = place((19.42, G, -7.4), (0, -90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
cl = r.part("claw_machine", (19.42, G, -7.4), (0, -90, 0), solid=True, smooth_angle=50)
ROSE = dict(colour="#e58fb0")
cl.box((1.10, .07, .90), (0, .035, 0), "ink", bevel=0)
cl.box((1.16, .715, .96), (0, .4275, 0), "enamel", bevel=.025, segments=2, **ROSE)
cl.box((1.18, .022, .98), (0, .79, 0), "brass", bevel=.005)
cl.box((1.16, .24, .96), (0, 2.09, 0), "enamel", bevel=.025, segments=2, **ROSE)
cl.box((1.18, .022, .98), (0, 1.965, 0), "brass", bevel=.005)
for i, w in enumerate((.98, .70, .40)):
    cl.box((w, .035, .80 - .16 * i), (0, 2.224 + .030 * i, 0), "brass" if i % 2 == 0 else "enamel", bevel=.006, **({} if i % 2 == 0 else ROSE))
cl.box((1.04, .012, .86), (0, .807, 0), "cream", bevel=0)
cl.box((1.04, 1.15, .02), (0, 1.38, -.45), "deco_blue_gloss", bevel=0)
for i in range(7):
    a = math.radians(-66 + 22 * i)
    cl.box((.018, .40, .008), (math.sin(a) * .42, 1.02 + math.cos(a) * .42, -.436), "brass", (0, 0, -math.degrees(a)), bevel=0)
for sx in (-1, 1):
    for sz in (-1, 1):
        cl.box((.05, 1.155, .05), (sx * .545, 1.378, sz * .445), "brass", bevel=.008)
# the rails the claw runs on
for z in (-.36, .36):
    cl.box((1.04, .020, .020), (0, 1.925, z), "steel", bevel=0)
    for x in (-.46, .46):
        cl.box((.022, .034, .034), (x, 1.946, z), "ink", bevel=0)
# the hole they are let go over
cl.box((.24, .004, .24), (-.38, .8145, .27), "black", bevel=0)
for s in (-1, 1):
    cl.box((.25, .012, .010), (-.38, .818, .27 + s * .120), "brass", bevel=0)
    cl.box((.010, .012, .23), (-.38 + s * .120, .818, .27), "brass", bevel=0)
cl.box((.94, .016, .03), (0, 1.952, .40), "neon", bevel=0, colour="#ffe3ef")
# where you stand to play
slab(cl, [(-.36, .775, .47), (-.36, .775, .53), (-.36, .715, .685), (-.36, .675, .685), (-.36, .58, .47)], (.72, 0, 0), "ink", bevel=.006)
m_ = place((0, .7475, .610), (21, 0, 0))
k_ = lambda x, y, z: tuple(m_ @ Vector((x, y, z)))
cl.lathe([(.040, 0), (.034, .012), (.014, .020)], k_(.18, .0, 0), "ink", 14, (21, 0, 0))
cl.tube([k_(.18, .012, 0), k_(.18, .100, -.010)], .008, "steel", seg=8, caps=False)
cl.ball(.030, k_(.18, .120, -.012), "neon_pink", seg=18)
cl.lathe([(.046, 0), (.044, .012), (.036, .014), (.035, .026), (0, .032)], k_(-.14, .0, 0), "neon_teal", 24, (21, 0, 0), caps=False)
# the flap the prize falls behind, the slot the coin goes in
cl.box((.40, .33, .022), (-.28, .30, .482), "brass", bevel=.006)
cl.box((.34, .27, .020), (-.28, .30, .488), "ink", bevel=.004)
cl.box((.30, .20, .010), (-.28, .315, .500), "enamel", (-6, 0, 0), bevel=.003, colour="#33394a")
cl.box((.15, .22, .012), (.30, .33, .485), "steel", bevel=.005)
cl.box((.007, .045, .006), (.30, .385, .491), "ink", bevel=0)
cl.lathe([(.016, 0), (.013, .010), (0, .012)], (.30, .29, .490), "brass", 10, (90, 0, 0), caps=False)
cl.text("USAGI", .185, (0, 2.082, .487), "neon_pink", depth=.018)
r.part("claw_pane", q(0, 1.378, .447), (0, -90, 0), shatter=dict(count=60, blow=2.4, mends=40)).box((1.035, 1.145, .010), (0, 0, 0), "glass_clear", bevel=0)
cs = r.part("claw_side", q(0, 1.378, 0), (0, -90, 0), loose=True)
for sx in (-1, 1):
    cs.box((.010, 1.145, .835), (sx * .547, 0, 0), "glass_clear", bevel=0)
    r.collider((.012, 1.145, .84), q(sx * .547, 1.378, 0), (0, -90, 0))
from mathutils.bvhtree import BVHTree
from usagi import _skin


def prize_(p, s, body, k):
    """A small stuffed rabbit as such machines have them: two halves of plush sewn together down the middle, and a ribbon of a label."""
    m, skin_ = place((0, 0, 0), (0, 0, 0), s), _skin(620)
    tree = BVHTree.FromPolygons(*skin_)
    near = lambda q, to, wide: max(0, min(1, (wide - (Vector(q) - Vector(to)).length) / wide * 2.2))
    face_ = lambda x, y, out=0: (lambda hit: Vector(hit[0]) + Vector(hit[1]) * out if hit[0] else Vector((x, y, .2)))(tree.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1))))
    deep = mix(body, "#7d5f86", .30)

    def fur(q):
        c = mix(body, "#ffffff", .22 * noise.noise(q / s * 7) + .10)
        q = q / s
        c = mix(c, deep, .75 * near(q, (0, .52, .10), .20) * (q.z < .30))                     # the crease of its neck
        c = mix(c, "#fffaf2", max(near(q, (0, .30, .30), .30), near(q, (0, .72, .32), .17), near(q, (0, .17, -.33), .16)))
        return mix(c, "#ff9dbb", .8 * max(near(q, (x_ * .185, .735, .24), .085) for x_ in (-1, 1)))
    p.mesh([m @ v for v in skin_[0]], skin_[1], "plush", colour=fur, _round=True)

    def bit(c, size, mat, rot=(0, 0, 0), n=8, **kw):
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=n, v_segments=max(4, n // 2 + 1), radius=1)
        b.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        p._take(b, mat, m @ place(c, rot, size), **kw)
    for x_ in (-1, 1):
        e = face_(x_ * .125, .835)
        bit(e, (.036, .042, .022), "ink", (0, x_ * 30, 0), 10)
        bit(e + Vector((-.010, .017, .019)), (.0100, .0100, .006), "enamel", n=4, colour="#ffffff")
        bit((x_ * .110, 1.115, .046), (.045, .225, .016), "ceri_pink", (-7, 0, -x_ * 9), 6)
        for t in (-.028, .028):         # its toes
            a = tree.ray_cast(Vector((x_ * .165 + t, .10, 2)), Vector((0, 0, -1)))[0]
            b_ = tree.ray_cast(Vector((x_ * .165 + t, .155, 2)), Vector((0, 0, -1)))[0]
            if a and b_:
                p.tube([m @ (a + Vector((0, 0, -.004))), m @ (b_ + Vector((0, .003, .001)))], .0050 * s, "ink", seg=3, caps=False)
    n_ = face_(0, .775)
    bit(n_ + Vector((0, .003, .002)), (.026, .017, .016), "ceri_pink")
    for x_ in (-1, 1):
        p.tube([m @ (face_(x_ * a, y, .001)) for a, y in ((0, .764), (.012, .738), (.038, .732))], .0044 * s, "ink", seg=3, caps=False)
    # The seam, down its forehead and down its front, with a stitch across it every so often.
    for ys in ((.985, .93, .87, .815), (.545, .47, .39, .30, .21, .13)):
        p.tube([m @ face_(0, y, -.0005) for y in ys], .0062 * s, "plush", seg=3, caps=False, colour=deep)
    for y in (.90, .845, .505, .43, .345, .255, .17):
        a, b_ = face_(-.017, y + .006, .002), face_(.017, y - .006, .002)
        p.tube([m @ a, m @ b_], .0040 * s, "enamel", seg=3, caps=False, colour=mix(deep, "#3a2b40", .5))
    side_ = tree.ray_cast(Vector((2, .20, -.05)), Vector((-1, 0, 0)))[0] or Vector((.3, .2, -.05))
    p.box((.115 * s, .004 * s, .070 * s), m @ (side_ + Vector((.045, 0, 0))), "ceri_pink", (0, 0, -24), bevel=0)


PRIZES = ((.37, .22), (.11, .25), (-.12, .17), (.24, -.03), (-.03, -.07), (-.31, -.05), (.37, -.26), (.09, -.28))
for i, (x, z) in enumerate(PRIZES):
    b = r.part("prize", q(x, .813, z), (0, -90 + rng.uniform(-35, 35), 0), grab=dict(name="Usagi", mass=.3, sounds=["toy_0", "toy_1"], volume=.4), loose=True, smooth_angle=60)
    prize_(b, rng.uniform(.195, .22), PASTEL[i % 6], i)
# What moves, as it hangs in the middle: Claw.cs takes it to pieces.
CLAW = 1.894
hinges = [(math.sin(i * 2.094) * .035, CLAW - .405, math.cos(i * 2.094) * .035) for i in range(3)]
cw = r.part("claw", (19.42, G, -7.4), (0, -90, 0), loose=True, turned=True, claw=dict(
    bridge=[0, 1.948, 0], trolley=[0, 1.905, 0], rod=[0, CLAW - .16, 0], head=[0, CLAW - .365, 0], prongs=hinges, fingers=[(x * 2.6, CLAW - .50, z * 2.6) for x, _, z in hinges],
    prizes=["prize" if i == 0 else f"prize_{i + 1}" for i in range(len(PRIZES))], stick=[round(v, 4) for v in k_(.18, .12, -.012)], button=[round(v, 4) for v in k_(-.14, .02, 0)],
    deck=dict(at=[0, .80, .58], size=[.74, .22, .24]), flap=[-.28, .28, .64], drop=.42))
cw.box((.035, .022, .74), (0, 1.948, 0), "steel", bevel=0)
cw.box((.13, .046, .13), (0, 1.905, 0), "ink", bevel=.008)
cw.tube([(0, CLAW, 0), (0, CLAW - .32, 0)], .005, "ink", seg=6, caps=False)
cw.lathe([(0, -.42), (.040, -.415), (.055, -.39), (.055, -.34), (.030, -.315), (.012, -.305)], (0, CLAW, 0), "steel", 16)
cw.lathe([(.056, -.375), (.060, -.365), (.056, -.355)], (0, CLAW, 0), "brass", 16, caps=False)
for i in range(3):
    s_, c_ = math.sin(i * 2.094), math.cos(i * 2.094)
    cw.curve([(s_ * d_, CLAW - y, c_ * d_) for d_, y in ((.035, .405), (.13, .465), (.115, .55), (.045, .59))], [.011, .010, .009, .006], "steel", seg=6, steps=3)
r.light(q(0, 1.9, .2), "#fff0f6", 1.1, 2.2, bulb=.12)
# A prize shelf at the other end, where the machine that takes your money would like you to look.
PURPLE = dict(colour="#30205c")
ps = r.part("prize_wall", (7.5, G, -WALL), solid=True, smooth_angle=50)
ps.box((2.94, .10, .46), (0, .05, .23), "ink", bevel=0)
ps.box((3.0, .86, .50), (0, .53, .25), "lacquer", bevel=0, **PURPLE)
for i in range(4):
    framed(ps, .735, .82, (-1.125 + .75 * i, .53, .499), "lacquer", .08, .022, .012, **PURPLE)
    ps.box((.50, .010, .006), (-1.125 + .75 * i, .86, .512), "brass", bevel=0)
    ps.box((.50, .010, .006), (-1.125 + .75 * i, .20, .512), "brass", bevel=0)
    starry(ps, (-1.125 + .75 * i, .53, .512), (0, 0, 12 * (i % 2)), .13, "brass", .040)
ps.box((3.08, .045, .60), (0, .983, .30), "marble_black", bevel=.010)
ps.box((3.0, 1.88, .030), (0, 1.930, .015), "lacquer", bevel=0, **PURPLE)
for s in (-1, 1):
    ps.box((.07, 1.92, .073), (s * 1.50, 1.948, .0335), "brass", bevel=.008)
for i, w in enumerate((3.10, 2.30, 1.40)):
    ps.box((w, .075, .10 - .02 * i), (0, 2.90 + .072 * i, (.10 - .02 * i) / 2), "brass" if i % 2 == 0 else "lacquer", bevel=.008, **({} if i % 2 == 0 else PURPLE))
for i, y in enumerate((1.42, 1.92, 2.42)):
    ps.box((2.90, .030, .285), (0, y, .170), "brass_dull", bevel=.006)
    for x in (-1.15, 0, 1.15):
        slab(ps, [(x - .011, y - .014, .030), (x - .011, y - .014, .27), (x - .011, y - .050, .20), (x - .011, y - .15, .030)], (.022, 0, 0), "brass_dull")
    for j in range(6 - i % 2):
        x = -1.15 + .46 * j + .23 * (i % 2)
        if (i + j) % 3:
            usa(ps, (x, y + .015, .16), rng.uniform(-18, 18), rng.uniform(.20, .25), PASTEL[(i * 3 + j) % 6], seg=10)
        else:
            ps.lathe([(.045, 0), (.040, .012), (.012, .020), (.008, .115)], (x, y + .015, .16), "brass", 10, caps=False)
            starry(ps, (x, y + .165, .16), (0, rng.uniform(-14, 14), 0), .115, "ceri_pink" if j % 2 else "brass", .07)
r.light((7.5, G + 3.0, -18.7), "#ffd0ee", 2.4, 4, bulb=.2)

# -- games ------------------------------------------------------------------------------------------------------------------
seats("games_stools", NW, [(16.71, 7.48), (14.29, 7.48), (10.61, 8.90), (8.90, 10.61)], [(15.5, 7.48), (9.755, 9.755)], colour="#2c7c6a")
CELL = .088


def checkers(p, y):
    """A board of sixty-four squares, with a dark one at each player's left hand."""
    p.box((CELL * 8 + .12, .026, CELL * 8 + .12), (0, y + .013, 0), "walnut", bevel=.006)
    p.box((CELL * 8 + .016, .004, CELL * 8 + .016), (0, y + .0265, 0), "brass", bevel=0)
    for dark in (0, 1):
        b = bmesh.new()
        for i in range(8):
            for j in range(8):
                if (i + j) % 2 == dark:
                    x, z = (i - 4) * CELL, (j - 4) * CELL
                    b.faces.new([b.verts.new(v) for v in ((x, y + .0305, z), (x, y + .0305, z + CELL), (x + CELL, y + .0305, z + CELL), (x + CELL, y + .0305, z))])
        p._take(b, "lacquer", Matrix(), smooth=False, colour="#5a3a2a" if dark else CREAM)
    return y + .0305, lambda i, j: ((i - 3.5) * CELL, (j - 3.5) * CELL)


def chessman(p, x, y, z, kind, c, face):
    """There are thirty-two of them, so they are turned no finer than they are looked at."""
    k = dict(caps=False, colour=c)
    h_ = dict(P=.066, R=.078, N=.05, B=.098, Q=.118, K=.122)[kind]
    base = [(.029, 0), (.029, .008), (.021, .016)]
    if kind == "P":
        p.lathe(base + [(.009, .042), (.018, .051), (.014, .064), (0, .070)], (x, y, z), "lacquer", 12, **k)
    elif kind == "R":
        p.lathe(base + [(.015, .055), (.022, .062), (.022, .080), (.013, .080), (.013, .073), (0, .073)], (x, y, z), "lacquer", 14, **k)
    elif kind == "N":
        p.lathe(base + [(.018, .030), (0, .031)], (x, y, z), "lacquer", 14, **k)
        o = [(-.017, .026), (.016, .026), (.013, .036), (.008, .046), (.013, .053), (.026, .056), (.031, .062), (.029, .070), (.018, .079),
             (.010, .087), (.005, .099), (-.001, .091), (-.009, .087), (-.016, .077), (-.020, .062), (-.020, .044)]
        slab(p, [(x + face * a, y + b_, z - .009) for a, b_ in o], (0, 0, .018), "lacquer", colour=c)
    elif kind == "B":
        p.lathe(base + [(.010, .052), (.019, .058), (.018, .080), (.005, .097), (.006, .104), (0, .107)], (x, y, z), "lacquer", 14, **k)
    else:
        p.lathe(base + [(.011, .070), (.021, .078), (.013, .084), (.021, .108), (.008, .113), (.0, .118)], (x, y, z), "lacquer", 14, **k)
        if kind == "Q":
            p.ball(.007, (x, y + .121, z), "brass", seg=8)
        else:
            p.box((.006, .026, .006), (x, y + .128, z), "brass", bevel=0)
            p.box((.018, .006, .006), (x, y + .131, z), "brass", bevel=0)


TOP = .7385                           # of the table; the board stands .0305 higher
BELL = (0, -.0305, .665)


def gamer(name, at, yaw, game, men, beside):
    """All the pieces where they start, as one part that GameBoard.cs takes to pieces. +x is the way the first side plays."""
    p = r.part(name, (at[0], RUG + TOP + .0305, at[1]), (0, yaw, 0), loose=True, turned=True, smooth_angle=48, board_game=dict(
        game=game, cell=CELL, beside=[[round(v, 4) for v in b] for b in beside], dot=[0, -.012, 0], turn=[-.50, -.0265, .30], bell=[0, .01, .665]))
    men(p)
    p.lathe([(.012, -.0145), (.011, -.0105), (0, -.0095)], (0, 0, 0), "lacquer", 10, caps=False, colour=GOLD)  # until it is wanted it is in the board
    p.lathe([(.022, -.0305), (.020, -.0240), (0, -.0225)], (-.50, 0, .30), "brass", 16, caps=False)


def chess(p):
    for side in (0, 1):
        for rank, line in enumerate(("RNBKQBNR", "PPPPPPPP")):
            for j, kind in enumerate(line):
                chessman(p, ((rank if side == 0 else 7 - rank) - 3.5) * CELL, 0, (j - 3.5) * CELL, kind, "#f3e4c4" if side == 0 else "#33241d", 1 if side == 0 else -1)


def draughts(p):
    coarse, p.finest = p.finest, .010
    for i in (0, 1, 2, 5, 6, 7):
        for j in range(8):
            if (i + j) % 2:
                p.lathe([(.034, 0), (.034, .012), (0, .009)], ((i - 3.5) * CELL, 0, (j - 3.5) * CELL), "lacquer", 16, caps=False, colour=CREAM if i < 3 else CORAL)
    p.finest = coarse


def table(p):
    pedestal(p, .80, TOP, foot=.42)
    checkers(p, TOP)
    # a bell, to begin again
    p.lathe([(.034, .0305), (.034, .036), (.030, .040), (.028, .052), (.016, .066), (.004, .070), (.004, .076), (0, .077)], (BELL[0], TOP - .0305, BELL[2]), "brass", 16, caps=False)


p = r.part("game_tables", (0, RUG, 0), smooth_angle=48)
into(p, corner(NW, (15.5, 0, 7.48)), table)
into(p, corner(NW, (9.754, 0, 9.754), -45), table)
# Taken men stand on the table in two rows, each side's own along one edge.
gamer("chessmen", (-15.5, 7.48), 0, "chess", chess, [(-.245 + .070 * (k % 8), -.0305, (.475 + .070 * (k // 8)) * (1 if s == 0 else -1)) for s in (0, 1) for k in range(16)])
gamer("draughtsmen", (-9.754, 9.754), -45, "draughts", draughts, [(-.24 + .080 * (k % 6), -.0305 + .012 * (k // 6), .475 * (1 if s == 0 else -1)) for s in (0, 1) for k in range(12)])

# The pool table. The bed is .885 above the inlay.
BED = .885
pl = r.part("pool_table", (-7.82, RUG, 15.5), smooth_angle=42, touch=dict(sounds=["wood_0", "wood_1"], volume=.4))
for sx in (-1, 1):
    for sz in (-1, 0, 1):
        x, z = sx * .70, sz * 1.42
        pl.lathe([(.058, 0), (.056, .03), (.040, .07), (.072, .22), (.052, .36), (.085, .40), (.085, .43)], (x, 0, z), "walnut", 14, caps=False, uv="box", spin_uv=1)
        pl.lathe([(.053, .345), (.062, .355), (.053, .365)], (x, 0, z), "brass", 14, caps=False)
        pl.box((.185, .12, .185), (x, .485, z), "walnut", bevel=.010)
pl.box((1.60, .16, 3.12), (0, .565, 0), "walnut", bevel=.012)
pl.box((1.79, .235, 3.35), (0, .745, 0), "walnut", bevel=.020, segments=2)
for s in (-1, 1):
    pl.box((1.60, .012, .010), (0, .745, s * 1.676), "brass", bevel=0)
    pl.box((.010, .012, 3.15), (s * .896, .745, 0), "brass", bevel=0)
pl.box((1.60, .030, 3.14), (0, BED - .015, 0), "soft", bevel=0, colour=GREEN)
# six rails, a cushion inside each, and brass sights along them
RAILS = [((s * .0, .905, t * 1.6275), 1.40, 0 if t > 0 else 180, True) for s in (1,) for t in (-1, 1)] + [((s * .8525, .905, t * .787), 1.32, 90 * s, False) for s in (-1, 1) for t in (-1, 1)]
for at, ln, yw, short in RAILS:
    m_ = place(at, (0, yw, 0))
    pl.box((ln + .10, .062, .155), tuple(m_ @ Vector((0, -.010, 0))), "walnut", (0, yw, 0), bevel=.012)
    q_ = lambda x, y, z, m_=m_: tuple(m_ @ Vector((x, y, z)))
    b = bmesh.new()
    hw = ln / 2
    A_ = [b.verts.new(v) for v in ((-hw - .02, .014, -.070), (hw + .02, .014, -.070), (hw - .045, .006, -.118), (-hw + .045, .006, -.118), (-hw + .050, -.022, -.100), (hw - .050, -.022, -.100), (hw + .02, -.022, -.066), (-hw - .02, -.022, -.066))]
    for f_ in ((0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 6, 7), (0, 3, 4, 7), (1, 6, 5, 2), (0, 7, 6, 1)):
        b.faces.new([A_[i] for i in f_])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    pl._take(b, "soft", m_, smooth=False, colour="#2d7a68")
    for i in (-1, 0, 1):
        pl.lathe([(.008, 0), (0, .0025)], q_(i * ln / 4, .021, .012), "brass", 8, caps=False)
for sx in (-1, 1):
    for sz in (-1, 0, 1):
        x, z = sx * (.755 if sz else .825), sz * 1.53
        pl.lathe([(.066, BED + .003), (0, BED + .003)], (x, 0, z), "black", 14, caps=False)
        # a brass iron round the back of it, open to the table, with leather inside
        a0 = math.atan2(-sx, -sz * 1.0) + math.radians(52)
        ring = [(a0 + math.radians(256) * i / 10) for i in range(11)]
        pl.tube([(x + math.sin(a) * .080, BED + .040, z + math.cos(a) * .080) for a in ring], .0125, "brass", seg=5)
        pl.sheet(lambda u, v: (x + math.sin(ring[round(u * 10)]) * .072, BED - .02 + v * .062, z + math.cos(ring[round(u * 10)]) * .072), 10, 1, "towel", colour="#5a3826")
BALL = .031                           # PoolRules.cs knows this, and where the cushions and pockets are
HUES = ("#e8b93c", "#2f5fb0", "#c23343", "#5a3a86", "#e0762e", "#2f7d4a", "#7c2b30", "#15171c")


def balls(p):
    """The white one and the fifteen, from the middle of the cloth. Pool.cs takes them to pieces."""
    p.ball(BALL, (0, BALL, -.84), "enamel", seg=16, colour="#fbf4e4")
    n = 0
    p.finest = .010
    order = (0, 9, 1, 10, 7, 2, 3, 11, 12, 4, 13, 5, 8, 14, 6)
    for row in range(5):
        for i in range(row + 1):
            b_ = order[n]
            n += 1
            hue = HUES[b_] if b_ < 8 else HUES[b_ - 8]
            at = ((i - row / 2) * (2 * BALL + .0006), BALL, .62 + row * BALL * 1.7325)
            into(p, place(at, (40 * n, 77 * n, 0)), lambda p: p.ball(BALL, (0, 0, 0), "enamel", seg=14, colour=hue if b_ < 8 else (lambda co: hue if abs(co.y) < BALL * .6 else "#f6efe0")))


def cue(p):
    """Its tip is up, its butt at the origin."""
    p.lathe([(.013, 0), (.015, .01), (.0145, .30)], (0, 0, 0), "ink", 9, caps=False)
    p.lathe([(.0150, .30), (.0148, .34)], (0, 0, 0), "brass", 9, caps=False)
    p.lathe([(.0145, .34), (.010, .90), (.0066, 1.425)], (0, 0, 0), "bread", 9, caps=False, uv_all=PLAIN, colour="#d9b27a")
    p.lathe([(.0066, 1.425), (.0066, 1.442), (.0050, 1.448), (0, 1.450)], (0, 0, 0), "cream", 8, caps=False)


# cues on the wall, clear of the brass above
m = place((-HUNG, RUG, 15.5), (0, facing(NW, "z"), 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
cr_ = r.part("cue_rack", q(0, 0, 0), (0, facing(NW, "z"), 0), touch=dict(sounds=["wood_2", "wood_3"], volume=.4))
for y, d_ in ((.40, .11), (1.36, .09)):
    cr_.box((.82, .075, .026), (0, y, .013), "walnut", bevel=.006)
    cr_.box((.82, .026, d_), (0, y - .020, d_ / 2 - .002), "walnut", bevel=.006)
    for x in (-.34, .34):
        cr_.lathe([(.010, 0), (.008, .005), (0, .006)], (x, y + .016, .025), "brass", 8, (90, 0, 0), caps=False)
for i, x in enumerate((-.30, .18)):
    into(cr_, place((x, .392, .078), (-1.2, 0, 0)), cue)
for x in (-.30, -.18, -.06, .18):
    cr_.tube([(x - .020, 1.356, .065), (x - .020, 1.356, .100)], .004, "brass", seg=5)
    cr_.tube([(x + .020, 1.356, .065), (x + .020, 1.356, .100)], .004, "brass", seg=5)
tri = [(-.165, 0), (.165, 0), (0, .286)]
for a, b_ in ((0, 1), (1, 2), (2, 0)):
    cr_.tube([(.0 + tri[a][0], .02 + tri[a][1] + .95, .028), (.0 + tri[b_][0], .02 + tri[b_][1] + .95, .028)], .012, "walnut", seg=6)
cr_.lathe([(.012, 0), (.007, .02), (.012, .044), (0, .049)], (0, 1.215, 0), "brass", 8, (90, 0, 0), caps=False)
for x, c in ((.29, "#3f77b5"), (.33, "#3f77b5")):
    cr_.box((.022, .022, .022), (x, .404, .06), "paint", (0, 12, 0), bevel=.003, colour=c)
for x in (-.06, -.18):
    cue(r.part("cue", q(x, .3925, .078), (-1.2, facing(NW, "z"), 0), grab=dict(name="Cue", use="Hold for power", mass=.4, tags_out=["Hand"], tip=[0, 1.45, 0], radius=.012, sounds=["wood_0"], volume=.3, home_after=60), loose=True, turned=True))
cloth = (-7.82, RUG + BED, 15.5)
hung = [round(a - b, 4) for a, b in zip(q(0, 1.11, .03), cloth)]
balls(r.part("pool_balls", cloth, (0, 0, 0), loose=True, turned=True, smooth_angle=60, pool=dict(cues=["cue", "cue_2"], length=1.45, triangle=dict(at=hung, size=[.08, .32, .38]))))

BULL = G + 1.73
m = place((-7.5, BULL, WALL), (0, 180, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
db = r.part("dartboard", (-7.5, BULL, WALL), (0, 180, 0), touch=dict(tags=["Projectile", "Weapon", "Hand", "Finger"], sounds=["wood_1"], volume=.6, cooldown=.05, radius=.26, at_local=[0, 0, -.06]))
db.lathe([(.42, 0), (.425, .012), (.415, .040), (.395, .046), (.385, .036)], (0, 0, 0), "walnut", 40, (90, 0, 0), caps=False, uv="box")
db.lathe([(.39, .034), (.222, .034)], (0, 0, 0), "velvet_green", 40, (90, 0, 0), caps=False)
db.lathe([(.2275, .030), (.2275, .056), (.222, .060), (.1705, .060)], (0, 0, 0), "ink", 40, (90, 0, 0), caps=False)
FACE = .0606


def arc(ra, rb, a0, a1, z, n=2):
    """Flat, and seen from +z, where +x is on the left."""
    pts = [(math.sin(a0 + (a1 - a0) * i / n), math.cos(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    b = bmesh.new()
    lo, hi = [b.verts.new((-x * ra, y * ra, z)) for x, y in pts], [b.verts.new((-x * rb, y * rb, z)) for x, y in pts]
    for i in range(n):
        b.faces.new([lo[i], lo[i + 1], hi[i + 1], hi[i]])
    b.normal_update()
    if b.faces[:][0].normal.z < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    return b


for i in range(20):
    a0, a1 = math.radians(18 * i - 9), math.radians(18 * i + 9)
    for ra, rb, two in ((.016, .099, ("#1a1d22", "#efe6d2")), (.099, .107, ("#b03a40", "#2f7d63")), (.107, .162, ("#1a1d22", "#efe6d2")), (.162, .170, ("#b03a40", "#2f7d63"))):
        db._take(arc(ra, rb, a0, a1, FACE), "board", Matrix(), smooth=False, colour=two[i % 2])
    db._take(arc(.016, .172, a1 - .0045, a1 + .0045, FACE + .0016, 1), "steel", Matrix(), smooth=False)
for rad in (.0165, .099, .107, .162, .170):
    db._take(arc(rad - .0007, rad + .0007, 0, 2 * math.pi, FACE + .0032, 32), "steel", Matrix(), smooth=False)
db.lathe([(.0159, .0650), (.0064, .0650)], (0, 0, 0), "board", 18, (90, 0, 0), caps=False, colour="#2f7d63")
db.lathe([(.0064, .0650), (0, .066)], (0, 0, 0), "board", 12, (90, 0, 0), caps=False, colour="#b03a40")
# the numbers, bent out of wire
STROKES = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
SEGS = dict(a=((0, 2), (1, 2)), b=((1, 2), (1, 1)), c=((1, 1), (1, 0)), d=((0, 0), (1, 0)), e=((0, 1), (0, 0)), f=((0, 2), (0, 1)), g=((0, 1), (1, 1)))
for i, no in enumerate((20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5)):
    a = math.radians(18 * i)
    up = -1 if 90 < 18 * i < 270 else 1  # the lower ones stand on their heads, to be read
    s_ = str(no)
    for k, ch in enumerate(s_):
        for e in STROKES[ch]:
            (x1, y1), (x2, y2) = SEGS[e]
            ox = (k - (len(s_) - 1) / 2) * .0185
            u1, v1, u2, v2 = ox + (x1 - .5) * .0125, (y1 - 1) * .0125, ox + (x2 - .5) * .0125, (y2 - 1) * .0125
            dx, dy = u2 - u1, v2 - v1
            ln = math.hypot(dx, dy)
            nx, ny = -dy / ln * .0017, dx / ln * .0017
            ex, ey = dx / ln * .0017, dy / ln * .0017
            quad = [(u1 - ex + nx, v1 - ey + ny), (u2 + ex + nx, v2 + ey + ny), (u2 + ex - nx, v2 + ey - ny), (u1 - ex - nx, v1 - ey - ny)]
            b = bmesh.new()
            vs = []
            for u, v in quad:
                u, v = u * up, v * up + .197
                x, y = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
                vs.append(b.verts.new((-x, y, .0622)))
            b.faces.new(vs)
            b.normal_update()
            if b.faces[:][0].normal.z < 0:
                bmesh.ops.reverse_faces(b, faces=b.faces[:])
            db._take(b, "board", Matrix(), smooth=False, colour="#e8e2d0")
rk = r.part("dart_rack", q(.75, -.1, 0), (0, 180, 0))
rk.box((.36, .022, .090), (0, -.016, .045), "walnut", bevel=.006)
rk.box((.36, .10, .016), (0, .004, .008), "walnut", bevel=.005)
rk.box((.30, .010, .006), (0, .040, .016), "brass", bevel=0)
for i in range(3):
    d = r.part("dart", q(.65 + .1 * i, -.055, .050), (0, 180, 0), grab=dict(name="Dart", mass=.05, tags_out=["Projectile", "DamageSharp"], tip=[0, -.07, 0], radius=.03, point=[0, -1, 0], sounds=["tink_1"], volume=.2), loose=True)
    d.lathe([(0, -.085), (.0009, -.081), (.0012, -.060), (.0014, -.044)], (0, 0, 0), "steel", 7, caps=False)
    # A barrel with rings cut in it for the fingers, a stem that is split at its end, and four flights held in the split.
    grip = [(rad, -.0390 + .0066 * n_ + dy) for n_ in range(6) for rad, dy in ((.0044, 0), (.0043, .0040), (.0034, .0050))]
    d.lathe([(.0014, -.0465), (.0028, -.0450), (.0040, -.0400)] + grip + [(.0042, .0000), (.0036, .0060), (.0027, .0120)], (0, 0, 0), "brass", 9, caps=False)
    d.lathe([(.0024, .0115), (.0026, .0160), (.0019, .0190), (.0017, .0400), (.0021, .0500), (.0027, .0540), (.0027, .0640), (0, .0668)], (0, 0, 0), "ink", 7, caps=False)
    rk.lathe([(.012, -.0048), (.006, -.0040)], (.10 - .10 * i, 0, .050), "brass", 10, caps=False)
    for s in range(4):
        wing = ((0, .0570), (.0070, .0605), (.0150, .0700), (.0172, .0790), (.0170, .0890), (.0135, .0972), (.0060, .1000), (0, .0985))
        c_, s_ = math.cos(math.radians(45 + 90 * s)), math.sin(math.radians(45 + 90 * s))
        inside = [(x_ * .60, .0800 + (y - .0800) * .60) for x_, y in wing]
        flat_ = lambda pts: [(x_ * c_, y, x_ * s_) for x_, y in pts]
        n_ = len(wing)
        d.mesh(flat_(wing + tuple(inside)), [(k, (k + 1) % n_, n_ + (k + 1) % n_, n_ + k) for k in range(n_)], "ribbon_", closed=False, colour="#ffffff")
        d.mesh(flat_(inside), [tuple(range(n_))], "ribbon_", closed=False, colour="#7a6a72")
r.light(q(0, 1.0, 1.2), "#ffe6c0", 2.0, 4, bulb=.15)

# What is left, on drums that turn. Six of them, a marker for whose turn it is, and the ring to aim with.
SIDE_X, DRUM, ROWS = -.72, .058, .125  # a face of a drum is this far from its middle
rk.box((.31, .30, .026), (SIDE_X - .75, .1, .013), "walnut", bevel=.006)
# a front with two windows in it, so that only the numbers that count can be seen
for y, h in ((.1, ROWS - .042), (.1 + .1125, .058), (.1 - .1125, .058)):
    rk.box((.29, h, .014), (SIDE_X - .75, y, .067), "walnut", bevel=.003)
for s in (-1, 1):
    rk.box((.040, .28, .050), (SIDE_X - .75 + s * .125, .1, .046), "walnut", bevel=.003)
    rk.box((.215, .004, .004), (SIDE_X - .75, .1 + s * (ROWS / 2 + .0225), .0755), "brass", bevel=0)
    rk.box((.215, .004, .004), (SIDE_X - .75, .1 + s * (ROWS / 2 - .0225), .0755), "brass", bevel=0)
spins = [(.066 - .066 * i, ROWS * (.5 - row), .012) for row in (0, 1) for i in range(3)]


def drum(p, at):
    """Ten faces with a number on each. It shows its 0, and the next one if it is turned a tenth about x."""
    for d_ in range(10):
        m_ = place(at, (-36 * d_, 0, 0))
        half = DRUM * math.tan(math.pi / 10)
        for w, h, z, col, off in ((.058, half * 2, DRUM, "#efe6d2", (0, 0)),):
            b = bmesh.new()
            b.faces.new([b.verts.new(v) for v in ((-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z))])
            turned(b, m_)
            p._take(b, "board", m_, smooth=False, colour=col)
        for e in STROKES[str(d_)]:
            (x1, y1), (x2, y2) = SEGS[e]
            x1, x2, y1, y2 = (.5 - x1) * .014, (.5 - x2) * .014, (y1 - 1) * .0125, (y2 - 1) * .0125
            x1, x2, y1, y2 = min(x1, x2) - .0019, max(x1, x2) + .0019, min(y1, y2) - .0019, max(y1, y2) + .0019
            b = bmesh.new()
            b.faces.new([b.verts.new(v) for v in ((x1, y1, DRUM + .0012), (x2, y1, DRUM + .0012), (x2, y2, DRUM + .0012), (x1, y2, DRUM + .0012))])
            turned(b, m_)
            p._take(b, "board", m_, smooth=False, colour="#1a1d22")
    for s in (-1, 1):
        b = bmesh.new()
        b.faces.new([b.verts.new((s * .029, math.sin(math.radians(36 * k + 18)) * DRUM / math.cos(math.pi / 10), math.cos(math.radians(36 * k + 18)) * DRUM / math.cos(math.pi / 10))) for k in range(10)])
        b.normal_update()
        if b.faces[:][0].normal.x * s < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "brass", place(at), smooth=False)


def turned(b, m_):
    """Round the right way, to be seen from +z."""
    b.normal_update()
    if b.faces[:][0].normal.z < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])


dr = r.part("drums", q(SIDE_X, 0, 0), (0, 180, 0), loose=True, turned=True, darts=dict(
    board="dartboard", darts=["dart", "dart_2", "dart_3"], drums=[[round(v, 4) for v in s_] for s_ in spins], turn=[.125, ROWS / 2, .13], ring=[0, -.4, -.03], face=FACE, rows=ROWS,
    rack=dict(at=[.75, -.09, .05], size=[.38, .13, .10])))
for at in spins:
    drum(dr, at)
dr.box((.020, .020, .012), (.125, ROWS / 2, .077), "brass", (0, 0, 45), bevel=.003)
# far enough from the drums that none of their numbers are taken for part of it
dr.lathe([(.017, 0), (.022, 0)], (0, -.4, -.03), "neon", 20, (90, 0, 0), caps=False, colour="#ffd34d")
# The far end of the games: a window seat with no window and a great many cushions.
m = place((-WALL, G, 7.5), (0, 90, 0))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
ws = r.part("nook", (-WALL, G, 7.5), (0, 90, 0), solid=True, smooth_angle=48)
ws.box((3.50, .06, .78), (0, .03, .39), "ink", bevel=0)
ws.box((3.6, .29, .83), (0, .205, .415), "walnut", bevel=0)
ws.box((3.64, .035, .88), (0, .3675, .44), "walnut", bevel=.010)
for i in range(4):
    framed(ws, .885, .28, (-1.35 + .90 * i, .205, .829), "walnut", .055, .022, .012)
    ws.lathe([(.040, 0), (.036, .006), (.026, .008), (0, .010)], (-1.35 + .90 * i, .205, .840), "brass", 14, (90, 0, 0), caps=False)
for i in range(3):
    sz_ = (1.185, .160, .83)
    puff(ws, sz_, (-1.2 + 1.2 * i, .4495, .425), "velvet_blue", r=.045, crown=(0, .024, .010), but=((1, -1), (2, -1)))
    piping(ws, sz_, (-1.2 + 1.2 * i, .4495, .425), "brass_dull", r=.045)
for i in range(6):
    pillow(ws, (-1.44 + .575 * i + rng.uniform(-.03, .03), .704, .165 + .03 * (i % 2)), .44, ("velvet_red", "velvet_green", "carpet_cream", "ceri_pink")[i % 4], (-17, rng.uniform(-8, 8), rng.uniform(-9, 9)), n=7, fat=.50, full=.62, cord=("#e8c77a", "#e8c77a", "#b8574a", "#fff3e2")[i % 4], cord_seg=3)
for i in range(11):
    a = (i - 5) / 5
    ws.box((.030, .9 - .5 * abs(a), .022), (a * 1.35, 1.95 - .10 * abs(a), .010), "brass", bevel=0)
ws.box((3.0, .034, .026), (0, 1.38, .012), "brass", bevel=.005)
for x in (-1.1, 0, 1.1):
    r.spot("seat", q(x, .53, .5), (0, 90, 0), name="nook")
r.light(q(0, 2.5, 1.3), "#ffdca8", 2.2, 5, bulb=.2)

# -- the board -----------------------------------------------------------------------------------------------------------------
# Fingers and chalk draw, palms and the sponge rub out. Whatever is on it is gone in a quarter of an hour.
m = place((HUNG, G + 1.17, 16.9), (0, -90, 1.1))
q = lambda x, y, z: tuple(m @ Vector((x, y, z)))
cb = r.part("chalkboard", (HUNG, G + 1.17, 16.9), (0, -90, 1.1), solid=True, touch=dict(sounds=["chalk_0", "chalk_1"], volume=.35))
cb.box((2.5, 1.02, .030), (0, 0, .015), "lacquer", bevel=0, colour="#1f3a35")
for s in (-1, 1):
    cb.box((2.62, .062, .050), (0, s * .53, .025), "walnut", bevel=.012)
    cb.box((.062, 1.00, .046), (s * 1.28, 0, .023), "walnut", bevel=.010, spin_uv=1)
    for t in (-1, 1):
        cb.box((.075, .075, .006), (s * 1.28, t * .53, .051), "brass", bevel=.002)
cb.box((1.3, .016, .085), (.2, -.572, .083), "walnut", bevel=.004)
cb.box((1.3, .030, .012), (.2, -.566, .124), "walnut", bevel=.004)
for x in (-.35, .75):
    slab(cb, [(x - .010, -.580, .048), (x - .010, -.580, .115), (x - .010, -.630, .048)], (.020, 0, 0), "brass")
r.part("chalk_marks", q(0, 0, .034), (0, -90, 1.1), trace=dict(chalk=True, regrow=900, pixels=1024), loose=True, turned=True).card(2.44, .96, (0, 0, 0), "chalk")
for i, (x, c) in enumerate(((-.2, "#fff8ec"), (-.08, "#ffd0df"), (.02, "#bfe3ff"))):
    r.part("chalk_stick", q(x, -.558, .085 + .006 * i), (0, -90, 89.6 + 2 * i), grab=dict(name="Chalk", mass=.02, tags_out=["Brush"], tip=[0, .04, 0], radius=.012, home_after=60), loose=True, turned=True).lathe([(0, -.0400), (.0044, -.0398), (.0057, -.0386), (.0060, -.0365), (.0056, .0350), (.0053, .0375), (.0036, .0392), (0, .0400)], (0, 0, 0), "lacquer", 16, caps=False, wobble=.04, colour=c)
sg = r.part("sponge", q(.55, -.5415, .085), (0, -84, 0), grab=dict(name="Wet sponge", mass=.05, tags_out=["Wet"], radius=.06, sounds=["cloth_0"], volume=.3, home_after=60), loose=True)
puff(sg, (.13, .032, .075), (0, .004, 0), "soft", r=.010, crown=(0, .003, 0), colour="#e8c15a")
sg.box((.126, .010, .071), (0, -.0165, 0), "soft", bevel=0, colour="#3f7d5a")
r.light(q(0, 1.6, 1.3), "#ffe6c0", 1.6, 3.2, bulb=.15)

# Leant back a little, as the cloth it lies on is domed.
f.paper_fan(r, (-19.10, G + .5355, 6.35), (86.4, -110, 0), home_after=60)

# -- the board that takes requests, and the way out --------------------------------------------------------------
# On the bare end wall by the cafe: what people asked of this world, a slip to write on under it, and an arch where a portal stands.
# WorldTools puts the words on it. Everything here is seen from the south, so x goes to the left.
bx = 8.35, G + 1.72, WALL
nb = r.part("notice_board", bx, (0, 180, 0), smooth_angle=40)
nb.box((1.89, 1.246, .030), (0, 0, .015), "deco_blue", bevel=0)
for s in (-1, 1):
    nb.box((.085, 1.50, .062), (s * .985, 0, .031), "brass", bevel=.010)
    nb.box((.024, 1.38, .066), (s * .985, 0, .045), "deco_blue_gloss", bevel=0)
    nb.box((2.06, .066, .052), (0, s * .655, .026), "brass", bevel=.008)
# Over it, what it is for. Between brass ends, and plain in the middle, where the words go.
nb.box((2.04, .196, .030), (0, .786, .015), "deco_blue_gloss", bevel=0)
nb.box((2.08, .034, .056), (0, .900, .028), "brass", bevel=.008)
for s in (-1, 1):
    for k in range(3):
        nb.box((.014, .196 - .040 * k, .042 - .003 * k), (s * (1.017 - .030 * k), .786, .021), "brass", bevel=0)
for i, w in enumerate((1.52, .94)):
    nb.box((w, .072, .050 - .010 * i), (0, .952 + .071 * i, .025 - .005 * i), "deco_blue_gloss" if i else "brass", bevel=.008)
for i in range(5):
    a = math.radians(-46 + 23 * i)
    nb.box((.022, .19, .014), (math.sin(a) * .15, 1.036 + math.cos(a) * .15, .008), "brass", (0, 0, -math.degrees(a)), bevel=0)
nb.box((1.98, .230, .018), (0, -.804, .009), "ink", bevel=0)
nb.box((2.02, .030, .060), (0, -.934, .030), "brass", bevel=.006)
nb.box((1.60, .150, .012), (.10, -.815, .024), "white", bevel=0)
nb.lathe([(.094, 0), (.094, .020), (.086, .032), (.074, .032), (.070, .026)], (-.83, -.815, .017), "brass", 24, (90, 0, 0), caps=False)
nb.lathe([(.072, .010), (.064, .036), (0, .040)], (-.83, -.815, .017), "deco_blue_gloss", 24, (90, 0, 0), caps=False)
nr = r.part("board_ready", (bx[0], bx[1], bx[2] - .050), (0, 180, 0), loose=True)
nr.plate([(-.83 + x, -.815 + y) for x, y in ((0, .046), (-.042, -.002), (-.016, -.002), (-.016, -.042), (.016, -.042), (.016, -.002), (.042, -.002))], .012, (0, 0, 0), "lamp_glass")
r.spot("board", (bx[0], bx[1], bx[2] - .036), (0, 180, 0), name="board", areas=dict(title=[0, .786, 1.80, .150], list=[0, 0, 1.70, 1.12]))

WX = 6.15
arch_ = [(math.cos(math.pi * k / 14) * .74, 1.58 + math.sin(math.pi * k / 14) * .74) for k in range(15)]
wf = r.part("way_frame", (WX, G, WALL), (0, 180, 0), smooth_angle=40)
wf.plate([(-.74, 0), (.74, 0), *arch_], .014, (0, 0, 0), "deco_blue")
wf.tube([(.74, 0, .030), *((x, y, .030) for x, y in arch_), (-.74, 0, .030)], .038, "brass", seg=8, caps=False, _smooth=True)
for s in (-1, 1):
    wf.box((.15, .17, .105), (s * .74, .085, .0525), "deco_blue_gloss", bevel=.010)
for i in range(7):
    a = math.radians(-60 + 20 * i)
    ln = (.12, .17, .23, .30, .23, .17, .12)[i]
    wf.box((.030, ln, .020), (math.sin(a) * (.80 + ln / 2), 1.58 + math.cos(a) * (.80 + ln / 2), .010), "brass", (0, 0, -math.degrees(a)), bevel=0)
r.spot("way", (WX, G, WALL - .78), (0, 180, 0), name="way")

# Turn the globe, and the arch leads to another of the worlds that people asked for.
gb = r.part("way_globe", (7.10, G + 1.16, WALL), (0, 180, 0), press=dict(message="_Another", text="Somewhere else", sound="tink_0"), loose=True)
gb.box((.070, .24, .018), (0, -.02, .009), "brass", bevel=.006)
gb.tube([(0, -.09, .012), (0, -.135, .070), (0, -.065, .122)], .010, "brass", seg=6)
gb.ball(.078, (0, 0, .122), "deco_blue_gloss", seg=14)
gb.tube([(math.sin(.41) * math.sin(a) * .100, math.cos(.41) * math.sin(a) * .100, .122 + math.cos(a) * .100) for a in (2 * math.pi * k / 18 for k in range(19))], .008, "brass", seg=6, caps=False)
r.light((7.5, G + 2.9, WALL - 1.3), "#ffe2b8", 1.6, 4.2, bulb=.2)

# Where to next: the names of worlds, on flaps, as stations had them. Hung over the arch from two rods, leaning down a little for
# whoever stands under it. SignBoards.cs sets the names; every row is a button. As above, x goes to the reader's left.
DW, ROW, ROWS = 2.10, .137, 8
da = (6.36, G + 3.436, 19.50)
db = r.part("departures_board", da, (8, 180, 0), turned=True, smooth_angle=40)
HIGH = ROW * ROWS / 2 - .46          # how much taller half of it is than when its rows were 115 mm
db.box((2.30, 1.22 + 2 * HIGH, .110), (0, 0, -.060), "deco_blue", bevel=.012)
for s in (-1, 1):
    db.box((.060, 1.26 + 2 * HIGH, .060), (s * 1.130, 0, .012), "brass", bevel=.010)
    db.box((.018, 1.20 + 2 * HIGH, .066), (s * 1.086, 0, .012), "deco_blue_gloss", bevel=0)
    db.box((2.312, .036, .054), (0, s * (.608 + HIGH), .012), "brass", bevel=.008)
db.box((2.156, .022, .040), (0, .486 + HIGH, .010), "brass", bevel=.004)
db.box((2.156, .022, .040), (0, -.456 - HIGH, .010), "brass", bevel=.004)
for s in (-1, 1):           # wings, for speed, either side of a wheel
    for i in range(4):
        w = .62 - .13 * i
        db.box((w, .008, .010), (s * (.075 + w / 2), HIGH + .567 - .018 * i, .000), "brass", bevel=0)
db.lathe([(.046, 0), (.046, .010), (.038, .014), (.034, .006), (.012, .006), (.010, .012), (0, .013)], (0, HIGH + .540, -.004), "brass", 20, (90, 0, 0), caps=False)
for i in range(3):
    db.box((.068, .006, .006), (0, HIGH + .540, .005), "brass", (0, 0, 60 * i), bevel=0)
top_ = .015 + ROW * ROWS / 2
for i in range(ROWS):
    y = top_ - ROW * (i + .5)
    for x, w in ((DW / 2 - .105, .202), (-.105, DW - .218)):
        for s in (-1, 1):   # two flaps to a leaf, the upper one a little proud of the one it falls on
            db.box((w, ROW / 2 - .010, .010), (x, y + s * (ROW / 4 - .003), .003 + .0015 * s), "ink", bevel=0)
        for s in (-1, 1):
            db.box((.005, .022, .014), (x + s * (w / 2 - .001), y, .004), "steel", bevel=0)
for s in (-1, 1):
    db.box((.080, .012, .050), (s * .86, .634 + HIGH, -.060), "brass_dull", bevel=0)
m = place(da, (8, 180, 0))
for s in (-1, 1):       # its rods are with the arch under it, which is upright too
    x, y, z = place((WX, G, WALL), (0, 180, 0)).inverted() @ m @ Vector((s * .86, .634 + HIGH, -.060))
    wf.tube([(x, y - .004, z), (x, ROOF - G - .010, z)], .009, "brass", seg=8, caps=False)
    wf.lathe([(.045, 0), (.040, -.012), (.014, -.026)], (x, ROOF - G, z), "brass", 14, caps=False)
r.spot("departures", tuple(m @ Vector((0, 0, .013))), (8, 180, 0), size=[DW, 1.10], rows=ROWS, numbers=.1, areas=dict(rows=[0, .015, DW, ROW * ROWS], more=[0, -.528 - HIGH, 1.70, .090]))

# The enquiry desk of that station, beside the arch: here people write down a world they would like to go to together. The other
# board is for this world. Its face leans back like a lectern's, and everything on it is measured on that face: x to the
# reader's left, y up it, z out of it.
HX, HZ, HYAW, LEAN = 5.47, 18.14, 105, -34
hd = r.part("hop_desk", (HX, G, HZ), (0, HYAW, 0), solid=True, smooth_angle=40)
hd.box((.74, .075, .36), (0, .0375, 0), "ink", bevel=0)
hd.box((.78, .022, .40), (0, .086, 0), "brass", bevel=.006)
# three steps to a side, as on a tower of 1930, with the tallest in the middle
for w, top, deep in ((.70, .62, .24), (.56, .80, .29), (.42, 1.02, .34)):
    hd.box((w, top - .095, deep), (0, (top + .095) / 2, 0), "deco_blue_gloss", bevel=.007)
    hd.box((w + .012, .014, deep + .012), (0, top - .034, 0), "brass", bevel=0)
for i in range(5):
    x = -.128 + .064 * i
    hd.tube([(x, .150, .170), (x, .90 - .055 * abs(i - 2), .170)], .013, "brass", seg=6, ends="round")
for x, y, z, w, h in ((-.318, .135, .12, .030, .050), (.327, .205, .12, .018, .034), (-.334, .455, .12, .014, .026), (.255, .690, .145, .024, .030), (.302, .118, .12, .052, .018), (-.262, .655, .145, .013, .030)):
    chipped(hd, x, y, z, w, h, x * 7 + y, "#93a3ad", "#5b3d27", "lacquer")
FACE = place((0, 1.235, .075), (LEAN, 0, 0))
on = lambda x, y, z=0: tuple(FACE @ Vector((x, y, z)))
flat = (LEAN, 0, 0)
FW, FH = .90, .50
# The case under the face, deeper at its foot, so that from the side it is a wedge.
slab(hd, [(-FW / 2 + .02, *on(0, -FH / 2 + .01, -.012)[1:]), (-FW / 2 + .02, *on(0, FH / 2 - .01, -.012)[1:]), (-FW / 2 + .02, on(0, FH / 2, 0)[1] - .070, on(0, FH / 2, -.05)[2]), (-FW / 2 + .02, 1.000, -.110), (-FW / 2 + .02, .965, .185)], (FW - .04, 0, 0), "deco_blue")
hd.box((FW, FH, .024), on(0, 0, -.012), "deco_blue_gloss", flat, bevel=0)
for s in (-1, 1):
    hd.box((.030, FH + .030, .046), on(s * (FW / 2), 0, -.006), "brass", flat, bevel=.008)
    hd.box((.010, FH - .050, .012), on(s * (FW / 2 - .034), 0, .000), "brass", flat, bevel=0)
hd.box((FW, .026, .042), on(0, FH / 2 + .002, -.006), "brass", flat, bevel=.008)
hd.box((.80, .006, .008), on(0, .118, .000), "brass", flat, bevel=0)
# the slip, under two brass corners, and what sends it
SLIP, SEND = (.070, -.058), (-.345, -.058)
hd.box((.672, .124, .010), on(SLIP[0], SLIP[1], .001), "ink", flat, bevel=0)
hd.box((.652, .104, .008), on(SLIP[0], SLIP[1], .005), "white", flat, bevel=0)
hd.lathe([(.066, 0), (.066, .008), (.060, .016), (.052, .016), (.049, .010)], on(SEND[0], SEND[1], -.001), "brass", 24, (90 + LEAN, 0, 0), caps=False)
hd.lathe([(.050, .004), (.044, .013), (0, .0145)], on(SEND[0], SEND[1], -.001), "deco_blue_gloss", 24, (90 + LEAN, 0, 0), caps=False)
# A ledge along the foot of it, and a pencil on a cord, which somebody has tied back on.
hd.box((FW + .030, .016, .070), on(0, -FH / 2 - .004, .022), "brass", flat, bevel=.005)
hd.box((FW + .030, .018, .010), on(0, -FH / 2 + .001, .056), "brass", flat, bevel=.004)
A, B = Vector((.135, -FH / 2 + .034, .0085)), Vector((-.052, -FH / 2 + .0225, .0085))
way = (B - A).normalized()
for a, b, rad, mat, c in ((0, .150, .0062, "lacquer", "#d8a02c"), (-.010, 0, .0066, "brass", None), (-.022, -.010, .0058, "lacquer", "#c96a5a")):
    hd.tube([on(*(A + way * a)), on(*(A + way * b))], rad, mat, seg=6, colour=c or "#ffffff")
hd.tube([on(*(A + way * .150)), on(*(A + way * .170)), on(*(A + way * .177))], [.0062, .0018, .0006], "bread", seg=6, uv_all=PLAIN, colour="#e8c690")
hd.curve([on(*(A - way * .006)), on(A.x + .06, -FH / 2 + .018, .020), on(.270, -FH / 2 + .010, .030), on(.345, -FH / 2 + .016, .058), (FW / 2 + .012, on(0, -FH / 2, .02)[1] - .060, on(0, -FH / 2, .05)[2] + .010), (FW / 2 + .016, on(0, -FH / 2, .02)[1] - .075, .200), (FW / 2 - .010, 1.030, .150)], .0024, "rope", seg=4, steps=5)
hd.lathe([(.011, 0), (.011, .004), (.006, .008), (0, .009)], (FW / 2 - .020, 1.030, .150), "brass", 10, (0, 0, -90), caps=False)
# What it belongs to: the wheel with wings of the board over the arch, in a stepped crest of its own.
TOP_ = FH / 2 + .012
hd.box((.44, .056, .026), on(0, TOP_ + .028, -.012), "deco_blue_gloss", flat, bevel=.006)
hd.box((.26, .034, .024), on(0, TOP_ + .072, -.013), "brass", flat, bevel=.006)
for s in (-1, 1):
    for i in range(3):
        w = .165 - .040 * i
        hd.box((w, .007, .010), on(s * (.034 + w / 2), TOP_ + .044 - .014 * i, .002), "brass", flat, bevel=0)
hd.lathe([(.026, 0), (.026, .008), (.021, .011), (.018, .004), (0, .004)], on(0, TOP_ + .030, .000), "brass", 16, (90 + LEAN, 0, 0), caps=False)
for i in range(3):
    hd.box((.038, .004, .004), on(0, TOP_ + .030, .006), "brass", (LEAN, 0, 60 * i), bevel=0)
# A reading lamp: one arm up from behind and a trough of a shade, so that the light falls on the slip and in nobody's eyes.
arm = [on(0, TOP_ - .04, -.040), on(0, TOP_ + .10, -.046), on(0, TOP_ + .215, -.010), on(0, TOP_ + .235, .075), on(0, TOP_ + .205, .130)]
hd.curve(arm, .0085, "brass", seg=7, steps=3, caps=False)
half_pipe = [(math.cos(math.radians(a)) * .046, math.sin(math.radians(a)) * .046) for a in range(0, 181, 30)]
lamp_ = place(on(0, TOP_ + .180, .135), (LEAN + 42, 0, 0))
slab(hd, [lamp_ @ Vector((-.17, y, z)) for z, y in half_pipe], lamp_.to_3x3() @ Vector((.34, 0, 0)), "brass")
hd.box((.316, .010, .064), tuple(lamp_ @ Vector((0, -.001, 0))), "lamp_glass", (LEAN + 42, 0, 0), bevel=0)
# Timetables for places nobody has been to, in a brass rack on its left cheek.
rack = place((FW / 2 - .020, .900, -.010), (0, 90, 0))
for k, (c, y) in enumerate((("#c96a44", .060), ("#efe0bd", .038), ("#1f6f73", .016))):
    hd.box((.098, .200, .006), tuple(rack @ Vector((0, y, .014 + .011 * k))), "lacquer", (-5, 90, 0), bevel=0, colour=c)
    hd.box((.060, .008, .0076), tuple(rack @ Vector((0, y + .070, .008 + .011 * k))), "lacquer", (-5, 90, 0), bevel=0, colour="#f6ecd4" if k != 1 else "#1f4d6f")
hd.box((.124, .085, .008), tuple(rack @ Vector((0, -.045, .058))), "brass", (0, 90, 0), bevel=.003)
hd.box((.124, .008, .060), tuple(rack @ Vector((0, -.088, .030))), "brass", (0, 90, 0), bevel=0)
for s in (-1, 1):
    hd.box((.006, .085, .056), tuple(rack @ Vector((s * .059, -.045, .030))), "brass", (0, 90, 0), bevel=0)
desk = place((HX, G, HZ), (0, HYAW, 0)) @ FACE
hr = r.part("hop_ready", tuple(desk @ Vector((SEND[0], SEND[1], .0140))), (LEAN, HYAW, 0), loose=True)
hr.plate([(x * .66, y * .66) for x, y in ((0, .046), (-.042, -.002), (-.016, -.002), (-.016, -.042), (.016, -.042), (.016, -.002), (.042, -.002))], .0042, (0, 0, 0), "lamp_glass")
r.spot("hop_board", tuple(desk @ Vector((0, 0, .010))), (LEAN, HYAW, 0), name="hop_board", areas=dict(
    slip=[-SLIP[0], SLIP[1], .640, .100], send=[-SEND[0], SEND[1], .130, .130], title=[0, .178, .80, .090], note=[0, .062, .80, .090]))
r.light(tuple(desk @ Vector((0, .10, .60))), "#ffe2b8", .3, 1.8, bulb=.1)

# -- odds and ends ------------------------------------------------------------------------------------------------------------------
f.home_mat(r, (-14.6, G + .002, -3.6), 90, "velvet_blue", "brass_dull")
f.mouse_hole(r, "kitchen", (18.95, G, 9.9), 180)
f.mouse_hole(r, "hall", (-19.0, G, -4.88), 0)

# Under the stairs at the quiet end of the hall there is a cupboard two metres wide and six long, and Pixel left no door to it. A
# mouse has: the hole is at the foot of the wall that the hares run over, with a leaf or two outside. Somebody's old front door
# leans on the far wall in there, with an evening behind its glass, and the way to where it came from stands before it.
f.mouse_hole(r, "september", (1.42, G, -22.598), 0, out=1.1)
f.mouse_hole(r, "september", (1.20, G, -28.858), 0)
se = r.part("september", (0, G, 0), smooth_angle=40)
own = random.Random(9)
X0, X1, Z0, DX = .108, 2.300, -23.70, 1.20            # the cupboard, the wall that the door is in, and the middle of the door
CREAMY = dict(colour="#e9dcc0")
se.box((X1 - X0, 3.74, .05), ((X0 + X1) / 2, 1.87, Z0), "ecru", bevel=0)
se.box((.05, 2.20, 2.40), (X0 - .025, 1.10, -27.69), "ecru", bevel=0)           # and what is under the landing beyond it
for a, b in ((X0, DX - .60), (DX + .60, X1)):
    se.box((b - a, .150, .022), ((a + b) / 2, .075, Z0 - .034), "walnut", bevel=0)
for x, s in ((X0, 1), (X1, -1)):
    se.box((.022, .154, 28.858 + Z0 - .03), (x + s * .011, .077, (Z0 - .03 - 28.858) / 2), "walnut", bevel=0)
for s in (-1, 1):
    se.box((.095, 2.30, .050), (DX + s * .545, 1.15, Z0 - .048), "paint_gloss", **CREAMY)
    se.box((.110, .20, .058), (DX + s * .545, .10, Z0 - .050), "paint_gloss", bevel=.006, **CREAMY)
se.box((1.24, .110, .054), (DX, 2.345, Z0 - .050), "paint_gloss", **CREAMY)
se.box((1.30, .028, .078), (DX, 2.412, Z0 - .060), "paint_gloss", bevel=.006, **CREAMY)
se.box((.995, .020, .110), (DX, .010, Z0 - .070), "brass_dull", bevel=.004)
# The door: green once, two panels at the bottom, six panes of ribbed glass above, and a letterbox.
LEAF_ = dict(colour="#3d6a58")
zd = Z0 - .036
for s in (-1, 1):
    se.box((.115, 2.255, .040), (DX + s * .4375, 1.150, zd), "paint_gloss", bevel=.004, **LEAF_)
for y, h_ in ((.140, .230), (.960, .150), (2.215, .125)):
    se.box((.765, h_, .036), (DX, y, zd), "paint_gloss", bevel=.004, **LEAF_)
se.box((.080, .64, .036), (DX, .570, zd), "paint_gloss", bevel=.004, **LEAF_)
for s in (-1, 1):
    se.box((.345, .64, .016), (DX + s * .212, .570, zd + .004), "paint_gloss", bevel=0, colour="#335a4a")
    se.box((.260, .54, .012), (DX + s * .212, .570, zd - .008), "paint_gloss", bevel=.005, **LEAF_)
se.card(.77, 1.13, (DX, 1.594, zd + .004), "backstage_glow", (0, 180, 0), colour="#dc9058")
se.box((.026, 1.13, .032), (DX, 1.594, zd), "paint_gloss", bevel=0, **LEAF_)
for y in (1.40, 1.78):
    se.box((.765, .026, .026), (DX, y, zd), "paint_gloss", bevel=0, **LEAF_)
# a branch with its last leaves, on the other side of the glass
twig = lambda pts, rad: se.tube([(DX + x, y, zd + .001) for x, y in pts], rad, "backstage", seg=3, caps=False)
twig([(-.40, 2.02), (-.18, 1.90), (.08, 1.83), (.36, 1.68)], [.014, .011, .008, .004])
twig([(-.18, 1.90), (-.06, 1.70), (.02, 1.52)], [.008, .006, .003])
twig([(.08, 1.83), (.18, 1.95), (.30, 2.02)], [.007, .005, .003])
twig([(-.06, 1.70), (-.20, 1.58), (-.27, 1.44)], [.005, .004, .002])


def fallen(p, at, size, yaw, colour, tilt=(0, 0), curl=.10):
    """A maple leaf, right side up."""
    half = [(0, 1.0), (.16, .62), (.46, .74), (.40, .46), (.86, .42), (.62, .16), (.74, -.10), (.22, -.12), (.05, -.20)]
    line = half + [(-x, y) for x, y in half[:0:-1]]
    m = place(at, (tilt[0], yaw, tilt[1]), size)
    pts = [m @ Vector((x, curl * (x * x + .6 * y * y), y - .3)) for x, y in line]
    mid = m @ Vector((0, .015, -.18))
    m = Matrix.Translation((0, at[1] - min(q.y for q in (mid, *pts)), 0)) @ m       # its lowest point on the floor
    pts, mid = [m @ Vector((x, curl * (x * x + .6 * y * y), y - .3)) for x, y in line], m @ Vector((0, .015, -.18))
    p.mesh([mid, *pts], [(0, 1 + i, 1 + (i + 1) % len(line)) for i in range(len(line))], "soft", closed=False, colour=lambda c: mix(colour, "#5a2a12", .45 * max(0, 1 - (c - mid).length / (.45 * size))))
    p.tube([mid, m @ Vector((.06, .03, -.78))], size * .018, "soft", seg=3, caps=False, colour="#6b3a1c")


FALL = ("#e0701e", "#c93a20", "#efae34", "#a8561f", "#e09a28", "#c4501c")
for x, z, size, yaw, c in ((1.16, -22.36, .100, 200, 0), (1.72, -22.22, .080, 20, 2)):
    fallen(se, (x, .004, z), size, yaw, FALL[c])
for i in range(24):
    # most of them have blown up against the door
    k = own.random() ** 1.6
    x, z = own.uniform(X0 + .15, X1 - .15), Z0 - .14 - k * 4.2
    fallen(se, (x, .003 + .002 * (i % 3), z), own.uniform(.075, .115), own.uniform(0, 360), own.choice(FALL), (own.uniform(-7, 7), own.uniform(-7, 7)), own.uniform(.05, .22))
# A calendar that nobody has turned since. The nineteenth is the last day crossed off.
cal = place((X1, 1.50, -26.05), (0, -90, 0))
put = lambda x, y, z=0: tuple(cal @ Vector((x, y, z)))
wall_ = (0, -90, 0)
se.box((.300, .440, .008), put(0, 0, .005), "lacquer", wall_, bevel=0, colour="#f3ead2")
se.box((.306, .020, .014), put(0, .216, .008), "brass_dull", wall_, bevel=0)
se.tube([put(-.06, .222, .008), put(0, .262, .006), put(.06, .222, .008)], .0014, "iron", seg=3, caps=False)
se.card(.270, .165, put(0, .112, .0112), "lacquer", wall_, colour="#e9a54a")
sun = [(math.cos(math.radians(a)) * .050 - .035, .100 + math.sin(math.radians(a)) * .050) for a in range(0, 360, 24)]
se.mesh([put(x, y, .0134) for x, y in sun], [range(len(sun))[::-1]], "lacquer", closed=False, colour="#f7e3b0")
for hill_, c, z in (([(-.135, .090), (-.06, .118), (.03, .088), (.09, .108), (.135, .098)], "#a8562c", .0156), ([(-.135, .058), (-.03, .082), (.06, .066), (.135, .086)], "#5c3a2a", .0178)):
    se.mesh([put(x, y, z) for x, y in [(-.135, .0295), *hill_, (.135, .0295)]], [range(len(hill_) + 2)], "lacquer", closed=False, colour=c)
se.text("SEPTEMBER", .034, put(0, .004, .0112), "ink", wall_, depth=0)
for day in range(1, 31):
    k = day + 1                                          # that year it began on a Tuesday
    x, y = .114 - .038 * (k % 7), -.034 - .034 * (k // 7)
    se.card(.030, .026, put(x, y, .0112), "lacquer", wall_, colour="#e3d6b6" if k % 7 else "#e2b9a0")
    if day < 20:
        for s in (-1, 1):
            se.card(.026, .0026, put(x, y, .0138 + .0005 * s), "lacquer", (0, -90, s * 40), colour="#9c2f28")
# What did not go in the van: two boxes, and a lamp that was left on.
for x, y, z, size, yaw in ((1.985, 0, -25.02, (.44, .33, .38), 6), (2.020, .331, -25.03, (.34, .24, .30), -11)):
    m = place((x, y, z), (0, yaw, 0))
    se.box(size, tuple(m @ Vector((0, size[1] / 2, 0))), "soft", (0, yaw, 0), bevel=.004, colour="#b58a5a")
    se.box((.052, size[1] * .5, size[2] + .004), tuple(m @ Vector((0, size[1] * .75 + .0025, 0))), "lacquer", (0, yaw, 0), bevel=0, colour="#d8b98a")
    for s in (-1, 1):
        se.box((.075, .026, .003), tuple(m @ Vector((s * size[0] * .27, size[1] * .62, -size[2] / 2 - .001))), "ink", (0, yaw, 0), bevel=0)
f.standing_lamp(se, (.46, 0, -24.98), 1.52, .19)
r.light((.52, G + 1.30, -25.02), "#ffbe74", 1.0, 5.0, bulb=.16)
r.light((DX, G + 1.6, Z0 - .45), "#ff9a3e", .8, 3.0, bulb=.3)
r.light((DX, G + 1.75, -27.3), "#ffd2a0", .55, 3.2, bulb=.2)
r.spot("touch", (DX, G + .06, -24.7), name="leaves", size=[1.9, .16, 1.9], tags=["Foot", "Hand", "Finger"], sounds=["rustle_0", "rustle_1"], burst="leaves", count=4, volume=.3, cooldown=.5)
r.spot("touch", (DX, G + 1.2, Z0 - .05), name="september_door", size=[.9, 2.1, .10], sounds=["wood_0", "wood_1"], volume=.5, cooldown=.2)
r.collider((X1 - X0, .10, 6.2), ((X0 + X1) / 2, G - .051, -25.8))
r.collider((X1 - X0, 3.6, .06), ((X0 + X1) / 2, G + 1.8, Z0))
# No higher than what is over it: the landing is 2.25 up, and this once stood a metre and a half out of it, where nobody saw it.
r.collider((.05, 3.6, 2.7), (X0 - .025, G + 1.8, -25.05))
r.collider((.05, 2.16, 2.5), (X0 - .025, G + 1.08, -27.63))
r.spot("portal", (DX, G, -24.24), (0, 180, 0), name="september", world="wrld_6d4d49e1-07ca-4cd1-9f99-a53dc61ab384")

rn = r.part("runner", (-13.2, G, 0))
rn.box((8.6, .016, 2.3), (0, 0, 0), "brass_dull", bevel=.003)
rn.box((8.5, .016, 2.2), (0, .0032, 0), "velvet_blue", bevel=.002)
for i in range(9):
    for s in (-1, 1):
        rn.box((.54, .010, .024), (-3.80 + .95 * i + .0, .0088, s * .189), "brass_dull", (0, s * 45, 0), bevel=0)
for s in (-1, 1):
    rn.box((8.3, .010, .030), (0, .0088, s * .98), "brass_dull", bevel=0)
r.spawn((-17.2, G + .05, 0), 90)
f.carried_mat(r, (-17.2, G, 0), 90)
r.spot("bunny", (8.8, L2, 4.6), (0, 210, 0))
r.spot("cabbage", (-6.4, 15.2, -5.6), to=[6.2, 17.6, 5.8], degree=5, size=1.5, period=780, crossing=260, offset=0, reach=12)
r.spot("cabbage", (5.8, 16.4, -6.2), to=[-6.0, 14.9, 6.0], degree=3, size=1.2, period=1100, crossing=300, offset=430, reach=12)
r.spot("sound", (0, 8, 0), clip="loop_hall", volume=.30, reach=45, near=25)
r.spot("probe", (0, 8.2, 0), size=[45, 16, 45], centre=[0, 0, 0], open=True, resolution=256)
for sz in (-1, 1):      # and the stairs, or brass goes black there, and so does anybody who wears it
    r.spot("probe", (0, G + 4.0, 27.7 * sz), size=[4.6, 13.2, 6.4], centre=[0, 2.4, -2.0 * sz], open=True)
for sx, sz in (NE, SE, SW, NW):
    r.spot("probe", (15.3 * sx, G + 1.7, 7.4 * sz), size=[9.4, 4.4, 5.4])
    r.spot("probe", (7.4 * sx, G + 1.7, 15.3 * sz), size=[5.4, 4.4, 9.4])
    r.spot("probe", (9.2 * sx, G + 1.7, 9.2 * sz), size=[7.4, 4.4, 7.4])
r.air(ambient="#3a4048", bounds=((0, 11, 0), (46, 24, 60)))


# -- brass on the blank walls --------------------------------------------------------------------------------
# A peacock either side of the lift, and one over the art. They are the same drawing and never the same bird.
def peacock(p, R_, seed, feathers=11):
    """Facing whoever is before it, its fan up, on a bar in two steps. It looks towards the lift."""
    w = lambda k: math.sin(seed * 3.7 + k * 2.3)
    look = -1 if seed % 2 else 1
    foot = Vector((0, -.05 * R_, 0))

    def plume(a, long, wide, eye, z, rows, layers):
        d_, side = Vector((math.sin(a), math.cos(a), 0)), Vector((math.cos(a), -math.sin(a), 0))
        at = lambda along, across, out: foot + d_ * along + side * across + Vector((0, 0, out))
        # The vane: a leaf with a ridge down it, widest near its end.
        def vane(u, v):
            t, k = rows[round(v * (len(rows) - 1))]
            return at(long * t, (1 - 2 * u) * wide * k, z + (.016 if u == .5 else -.002))
        p.sheet(vane, 2, len(rows) - 1, "brass")
        # The eye in it, a drop with its point to the bird, one colour let into another.
        def drop(k, out):
            return [at(long * .885 + eye * k * math.cos(t), eye * k * .74 * math.sin(t) * ((1.25 + math.cos(t)) / 2.25) ** .7, z + out) for t in (math.tau * i / 12 for i in range(12))]
        for mat, one, two in layers:
            b = bmesh.new()
            lo = [b.verts.new(v) for v in drop(*one)]
            if two[0]:
                hi = [b.verts.new(v) for v in drop(*two)]
                for i in range(12):
                    b.faces.new([lo[i], hi[i], hi[(i + 1) % 12], lo[(i + 1) % 12]])
            else:
                b.faces.new(lo)
            b.normal_update()
            if sum(f_.normal.z * f_.calc_area() for f_ in b.faces) < 0:
                bmesh.ops.reverse_faces(b, faces=b.faces[:])
            p._take(b, mat, Matrix(), soft_to=60)

    LONG = ((.12, .10), (.36, .24), (.58, .46), (.76, .84), (.88, 1), (.96, .80), (1.02, .02))
    SHORT = ((.04, .20), (.52, .50), (.84, 1), (.96, .76), (1.02, .02))
    for k in range(feathers):
        a = math.radians(-80 + 160 * k / (feathers - 1) + 1.6 * w(k))
        long = R_ * (.93 + .09 * math.cos(a) + .022 * w(k + 9))
        blue = "deco_blue_gloss" if k % 2 else "verdigris_gloss"
        plume(a, long, .098 * R_, .118 * R_, .002, LONG, (("brass", (1, .008), (.90, .026)), (blue, (.90, .026), (.52, .034)), ("brass", (.52, .034), (.32, .040)), ("ink", (.33, .0395), (0, 0))))
        if k:
            b_ = math.radians(-80 + 160 * (k - .5) / (feathers - 1) + 1.2 * w(k + 4))
            plume(b_, R_ * (.63 + .05 * math.cos(b_) + .012 * w(k)), .062 * R_, .070 * R_, .016, SHORT, (("verdigris_gloss" if k % 2 else "deco_blue_gloss", (1, .014), (.50, .024)), ("brass", (.52, .0235), (0, 0))))
    # The bird: a full breast, a neck with a bend in it, a head from the side and the five pins of its crest.
    q = lambda x, y, z=0: Vector((-look * x * R_, y * R_, z * R_))
    line = ((0, -.30, .026, .020), (0, -.255, .084, .044), (0, -.165, .122, .062), (0, -.065, .117, .062), (.008, .025, .086, .052), (.024, .105, .058, .043),
            (.038, .185, .044, .037), (.037, .265, .037, .033), (.020, .335, .035, .031), (-.002, .385, .037, .032))
    loft(p, [(q(x, y, .066), (1, 0, 0), (0, 0, 1), a * R_, b * R_) for x, y, a, b in line], "deco_blue_gloss", 12)
    p.ball(.050 * R_, q(-.012, .408, .066), "deco_blue_gloss", (1.18, .92, .76), 12)
    p.tube([q(-.050, .408, .066), q(-.095, .402, .066), q(-.126, .384, .066)], [.021 * R_, .014 * R_, .002], "brass", seg=6)
    p.lathe([(.017 * R_, 0), (.013 * R_, .005 * R_), (0, .006 * R_)], q(-.026, .413, .1005), "enamel", 9, (90, 0, 0), caps=False, colour=CREAM)
    p.lathe([(.009 * R_, 0), (0, .004 * R_)], q(-.028, .413, .1062), "ink", 8, (90, 0, 0), caps=False)
    for i in range(5):
        a = math.radians(-34 + 20 * i)
        root, tip = q(.004 + .006 * i, .446, .066), q(.004 + .006 * i + math.sin(a) * .088, .446 + math.cos(a) * .088, .066)
        p.tube([root, tip], .0034 * R_, "brass", seg=3, caps=False)
        p.lathe([(0, -.012 * R_), (.012 * R_, 0), (0, .014 * R_)], tip, "deco_blue_gloss" if i % 2 else "brass", 6, caps=False)
    for s in (-1, 1):
        p.ball(.100 * R_, q(s * .104, -.135, .062), "brass", (.46, 1.42, .46), 12, (0, 0, look * s * 13))      # a folded wing
        p.tube([q(s * .042, -.275, .066), q(s * .048, -.412, .066)], .0095 * R_, "brass", seg=5, caps=False)
        for t in (-1, 0, 1):
            p.tube([q(s * .048, -.404, .066), q(s * .048 + t * .024, -.407, .098)], .0065 * R_, "brass", seg=4)
    p.box((.60 * R_, .030, .115 * R_), q(0, -.427, .0575), "brass", bevel=.004)
    p.box((.38 * R_, .024, .080 * R_), q(0, -.427, .0400) - Vector((0, .026, 0)), "brass_dull", bevel=.004)


pk = r.part("peacock", (22.458, G + 1.55, 0), (0, -90, 0))
for z, R_, sd in ((3.62, .98, 1), (-3.58, 1.04, 2)):
    into(pk, Matrix.Translation(place((0, 0, 0), (0, 90, 0)) @ Vector((0, 0, z))), lambda p: peacock(p, R_, sd))


# -- the two halls with the stairs -------------------------------------------------------------------------------
def rounded(points, n=4):
    """A closed line drawn smoothly through a few points."""
    out, m = [], len(points)
    for i in range(m):
        a, b, c, d = (Vector(points[(i + k) % m]) for k in (-1, 0, 1, 2))
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


# Noses to the right, one long from nose to heel. Stretched out, and gathered up.
HARES = ([(1.0, .44), (.965, .50), (.90, .545), (.84, .555), (.72, .565), (.60, .52), (.46, .545), (.30, .575), (.14, .53), (.045, .43), (-.02, .33), (-.14, .215), (-.30, .125), (-.36, .075), (-.33, .045), (-.20, .085),
          (-.05, .15), (.10, .205), (.24, .25), (.42, .265), (.58, .245), (.70, .165), (.86, .075), (1.0, .035), (1.05, .055), (1.0, .095), (.87, .165), (.77, .26), (.75, .335), (.83, .375), (.94, .385)],
         [(.93, .52), (.895, .58), (.83, .625), (.77, .635), (.67, .63), (.57, .625), (.45, .665), (.30, .655), (.16, .56), (.09, .42), (.10, .30), (.20, .20), (.33, .105), (.46, .035), (.56, .02), (.565, .055), (.47, .11), (.40, .20),
          (.42, .275), (.50, .30), (.56, .235), (.55, .135), (.60, .075), (.66, .085), (.655, .16), (.68, .27), (.70, .37), (.77, .425), (.87, .455)])
EARS = (((.80, .545), (.70, .60), (.53, .66), (.40, .675), (.44, .635), (.58, .585), (.72, .535)), ((.845, .55), (.79, .625), (.66, .72), (.535, .765), (.55, .72), (.66, .645), (.755, .55)))


def hare(p, at, size, lean, pose, mat):
    m = place(at, (0, 0, lean), size)
    lift = m.to_3x3() @ Vector((0, 0, 1)) / size
    up = Vector((0, .075 if pose else 0, 0))
    for k, line in enumerate((HARES[pose], [Vector((x, y)) + up.xy for x, y in EARS[0]], [Vector((x, y)) + up.xy for x, y in EARS[1]])):
        # A face and the edge it was cut with. The wall has the back of it.
        rim = [m @ Vector((q.x, q.y, -.002)) for q in rounded(line, 3 if k == 0 else 1)]
        n_, mid = len(rim), .036 if k == 0 else .022 + .008 * (2 - k)
        ins = [((rim[(i + 1) % n_] - rim[i - 1]).normalized().cross(lift)) * .006 for i in range(n_)]
        face = [a + b - lift * mid for a, b in zip(rim, ins)]
        if sum((a.x * b.y - b.x * a.y) for a, b in zip(face, face[1:] + face[:1])) ** 2 > sum((a.x * b.y - b.x * a.y) for a, b in zip(rim, rim[1:] + rim[:1])) ** 2:
            face = [a - b - lift * mid for a, b in zip(rim, ins)]
        b_ = bmesh.new()
        out, in_ = [b_.verts.new(q) for q in rim], [b_.verts.new(q) for q in face]
        for i in range(n_):
            b_.faces.new([out[i], out[(i + 1) % n_], in_[(i + 1) % n_], in_[i]])
        b_.faces.new(in_)
        b_.normal_update()
        if b_.faces[:][-1].normal.dot(lift) > 0:
            bmesh.ops.reverse_faces(b_, faces=b_.faces[:])
        bmesh.ops.triangulate(b_, faces=[f_ for f_ in b_.faces if len(f_.verts) > 4])
        p._take(b_, mat if k != 1 else "brass_dull", Matrix())
    x, y = (.885, .485) if pose == 0 else (.83, .56)
    p.lathe([(.013 * size, 0), (.010 * size, .006), (0, .008)], tuple(m @ Vector((x, y, -.002)) - lift * .036), "ink", 10, (-90, 0, 0), caps=False)     # as far out as the face, whatever its size
    c = m @ Vector((.03, .475, -.02) if pose == 0 else (.10, .535, -.02))
    p.ball(.052 * size, tuple(c), "enamel", (1, 1, .45), 12, colour=CREAM)      # the tail


for name, yaw, lay in (("up", 0, ((-4.36, .42, 1.42, 8, 0, "brass"), (-3.02, 1.06, 1.18, 16, 1, "brass"), (-1.66, 1.42, 1.44, 13, 0, "brass"), (2.86, 1.56, 1.26, 6, 1, "brass"))),
                       ("down", 180, ((-4.82, .30, .88, 12, 1, "brass"), (-3.44, 1.06, 1.34, 11, 0, "brass"), (-1.62, 1.58, 1.24, 18, 1, "brass"), (2.80, 1.70, 1.26, -4, 0, "brass")))):
    p = r.part("hares_" + name, (0, G, 0), (0, yaw, 0), smooth_angle=30, lm=0)
    for x, y, s, lean, pose, mat in lay:
        hare(p, (x, y, 22.478 if x < -2.3 or x > 2.4 else 22.598), s, lean, pose, mat)
    # A moon for the last one to be in front of, and what stars there was brass for.
    mx, my, mr_ = 3.42, 2.02 if yaw else 1.98, .98
    p.lathe([(mr_, 0), (mr_ - .006, .010), (mr_ - .035, .012), (mr_ - .045, .004)], (mx, my, 22.478), "brass", 60, (-90, 0, 0), caps=False)
    p.lathe([(mr_ - .044, .004), (0, .005)], (mx, my, 22.478), "enamel", 60, (-90, 0, 0), caps=False, colour="#f6e3b4")
    for i in range(9):
        a, d = i * 2.4 + yaw, .16 + .07 * i
        q = .05 + .045 * ((i * 5) % 3)
        p.lathe([(q, 0), (0, .0010)], (mx + math.cos(a) * d, my + math.sin(a) * d, 22.4700), "enamel", 14, (-90, 0, 0), caps=False, colour=("#e6cd94", "#ecd6a2", "#dfc386")[i % 3])
    for i, (x, y) in enumerate(((-4.45, 2.75), (-3.55, 2.36), (-2.62, 2.92), (-1.95, 2.55), (-1.12, 2.98), (-.50, 2.62), (-3.1, 3.12), (2.75, 3.12), (4.62, 1.02), (4.52, 3.02))):
        q, z_ = .062 + .026 * (i * 7 % 3), 22.598 if -2.3 < x < 2.4 else 22.478
        tips = [(x + .1 * (yaw > 0) + math.sin(a) * q * (1, .44)[k % 2], y + math.cos(a) * q * (1, .44)[k % 2], z_) for k in range(10) for a in (math.radians(36 * k + 11 * i),)]
        p.mesh([(x + .1 * (yaw > 0), y, z_ - .020), *tips], [(0, 1 + k, 1 + (k + 1) % 10) for k in range(10)], "brass", closed=False, smooth=False)


md = r.part("medallion", (0, G, 0))


def medallion(p, rad, points, one, two):
    """Let into the floor, brass between the colours."""
    ring = lambda a, b, mat, y, seg=72: p.lathe([(a, 0), (a, y), (b, y), (b, 0), (a, 0)], (0, 0, 0), mat, seg, caps=False)
    ring(rad, rad - .04, "brass_dull", .0100)           # the colours 6 mm over the terrazzo, or from across the hall the two flicker
    ring(rad - .04, rad - .26, one, .0060)
    ring(rad - .26, rad - .285, "brass_dull", .0100)
    for i in range(points):
        for long, wide, mat, turn_, y in ((rad - .30, .50, two, .5, .0060), (rad - .30, .62, one, 0, .0110)):
            a, half = 2 * math.pi * (i + turn_) / points, math.pi / points * wide
            tip = [(math.sin(a + d) * q, y, math.cos(a + d) * q) for d, q in ((0, long), (half, long * .56), (0, long * .34), (-half, long * .56))]
            for s in (0, 2):                    # each point is two halves, one of them brass
                trio = [tip[0], tip[1 + s], tip[2]]
                p.mesh(trio, [(0, 1, 2) if s == 0 else (0, 2, 1)], mat if s == 0 else "brass_dull")


into(md, place((.3, 0, 16.75), (0, 9, 0)), lambda p: medallion(p, 2.35, 9, "velvet_blue", "verdigris_gloss"))
into(md, place((-.35, 0, -16.6)), lambda p: medallion(p, 2.30, 11, "verdigris_gloss", "velvet_blue"))

# North: a settee that goes all the way round, with a palm in the middle of it.
bx, bz = .3, 16.75
s_ = r.part("round_settee", (bx, G, bz), (0, 14, 0), solid=True, lm=0, smooth_angle=62)
s_.lathe([(1.03, .075), (1.05, .10), (1.05, .235), (1.02, .27)], (0, 0, 0), "oak", 60, caps=False, uv="box")
s_.lathe([(1.050, .128), (1.062, .135), (1.050, .142)], (0, 0, 0), "brass", 60, caps=False)
for i in range(9):
    a = 2 * math.pi * i / 9
    s_.lathe([(.022, 0), (.040, .030), (.024, .085)], (math.sin(a) * .95, 0, math.cos(a) * .95), "brass", 14, caps=False)


def stuffed(line, n, deep, mat, colour, per=7, sink=1.0):
    """A ring of n cushions sewn together. line: the section, as (radius, height, how much it swells)."""
    total = n * per
    def point(u, v):
        a = -2 * math.pi * u
        full = abs(math.sin(a * n / 2)) ** .45
        k = v * (len(line) - 1)
        i = min(len(line) - 2, int(k))
        q, w = line[i], line[i + 1]
        t = k - i
        rad_, y, fat = (q[j] + (w[j] - q[j]) * t for j in range(3))
        d = Vector((w[0] - q[0], w[1] - q[1])).normalized()
        out = Vector((d.y, -d.x)) if sink > 0 else Vector((-d.y, d.x))
        rad_, y = rad_ - out.x * fat * deep * (1 - full), y - out.y * fat * deep * (1 - full)
        return math.sin(a) * rad_, y, math.cos(a) * rad_
    s_.sheet(point, total, len(line) - 1, mat, colour=colour)


SEAT = [(1.06, .262, .1), (1.135, .295, .6), (1.150, .365, 1), (1.095, .438, 1), (1.0, .462, 1), (.80, .462, 1), (.62, .440, .5), (.56, .425, .1)]
BACK = [(.60, .40, .1), (.600, .52, 1), (.560, .68, 1), (.505, .83, 1), (.455, .895, .9), (.385, .885, .1)]
stuffed(SEAT, 9, .052, "soft", CORAL, per=7)
stuffed(BACK, 18, .034, "soft", CORAL, per=4)
def piped(a):
    """On the cushions a little under their top edge, and down between them as they go down."""
    full = abs(math.sin(a * 9 / 2)) ** .45
    return 1.110 - .042 * (1 - full), .425 - .032 * (1 - full)


s_.tube([(math.sin(a) * q, y, math.cos(a) * q) for a in (2 * math.pi * i / 54 for i in range(55)) for q, y in (piped(a),)], .0075, "soft", seg=4, caps=False, colour=CREAM)
for i in range(18):
    a = 2 * math.pi * i / 18
    s_.lathe([(.015, 0), (0, .010)], (math.sin(a) * .537, .66, math.cos(a) * .537), "brass", 8, (78, math.degrees(a), 0), caps=False)
s_.lathe([(.392, .87), (.396, .915), (.365, .930), (.348, .890)], (0, 0, 0), "brass", 40, caps=False)
earth(s_, (0, 0, 0), .366, .905, "loam", .035)
g = r.part("plant", (bx, G + .91, bz), swing=dict(stands=True, sounds=["rustle_0", "rustle_1"], volume=.35, stiffness=16, damping=2, push=9, limit=7), loose=True)
kentia(g, 1.95, 8, 11)
for a in range(5):
    flora.fern(g, (math.cos(a * 1.257) * .20, .01, math.sin(a * 1.257) * .20), .30, foliage, fronds=6)
for i in range(6):
    a = 14 + 60 * i
    r.spot("seat", (bx + math.sin(math.radians(a)) * .84, G + .50, bz + math.cos(math.radians(a)) * .84), (0, a, 0), name="round_settee")

# South: somebody clips this one, and dressed it for the season.
tx, tz, TALL = -.35, -16.6, 1.62
t = r.part("topiary_tub", (tx, G, tz), solid=True, smooth_angle=50)
wide = tub(t, (0, .035, 0), .62, .60, "deco_blue_gloss", seg=40)
t.lathe([(.50, 0), (.52, .02), (.44, .045)], (0, 0, 0), "brass", 40, caps=False)
for y in (.16, .47):
    t.lathe([(wide(y - .010) - .002, y - .010), (wide(y) + .008, y), (wide(y + .010) - .002, y + .010)], (0, .035, 0), "brass", 40, caps=False)
from usagi import _skin
pts, faces = _skin(700)
pts = [Vector((v.x * (1 + .25 * max(0, v.y - .98)), v.y + max(0, v.y - .98) * .30, v.z)) for v in pts]
hill = Matrix.Translation((0, .610, 0)) @ Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Scale(TALL, 4)
b_ = r.part("topiary", (tx, G, tz), loose=True, floats=True)
b_.mesh([hill @ (v * .985) for v in pts], faces, "plush", colour=felt("#3a7c42"), _round=True)
areas, total = [], 0
for q in faces:
    a, b, c = (hill @ pts[i] for i in q[:3])
    total += (b - a).cross(c - a).length
    areas.append(total)
import bisect
LEAVES = 980
for i in range(LEAVES):
    q = faces[min(len(faces) - 1, bisect.bisect(areas, total * (i + rng.random()) / LEAVES))]
    a, b, c = (hill @ pts[k] for k in q[:3])
    u, v = rng.random(), rng.random()
    if u + v > 1:
        u, v = 1 - u, 1 - v
    n = (b - a).cross(c - a).normalized()
    at = a + (b - a) * u + (c - a) * v - n * .012
    if at.y < .645 and n.y < -.2:
        continue
    # Clipped close: they lie along it, and hardly stand out.
    flat = Vector((rng.uniform(-1, 1), rng.uniform(-.6, 1), rng.uniform(-1, 1)))
    d = ((flat - n * flat.dot(n)).normalized() + n * .30).normalized()
    here = hill.inverted() @ at
    long = rng.uniform(.063, .092) * (.72 if here.y > .98 else 1)
    pale = here.z > .14 and (here.y < .45 or .62 < here.y < .82) or here.y > 1.0 and n.dot(hill.to_3x3() @ Vector((0, 0, 1))) > .8
    lit = max(0, min(1, (.70 if pale else .22) + .20 * n.y + rng.uniform(-.14, .16)))
    flora.leaf(b_, tuple(at), (-math.degrees(math.asin(d.y)), math.degrees(math.atan2(d.x, d.z)), rng.uniform(-40, 40)), long, long * .66, foliage, mix("#2a6636", "#a2cf66", lit), bend=.25, fold=.12, sway=.08, nu=1, nv=1, cell=flora.BROAD)
# The bow.
neck = lambda q: tuple(hill @ Vector(q))
for wide_, y0 in ((.252, .575),):
    band = [(math.sin(a) * wide_, y0 - .030 * math.cos(a), .055 + math.cos(a) * wide_ * .93) for a in (2 * math.pi * i / 36 for i in range(37))]
    b_.sheet(lambda u, v: neck((lambda c, k: (c[0] * k, c[1] + (v - .5) * .075, .055 + (c[2] - .055) * k))(band[round(u * 36)], 1 + .03 * math.sin(math.pi * v))), 36, 2, "ribbon_")
knot = Vector((0, .545, .315))
for s in (-1, 1):
    def loop(u, v, s=s):
        a = 2 * math.pi * u
        out, fat = .5 - .5 * math.cos(a), math.sin(a)
        w = (v - .5) * (.055 + .075 * out)
        return neck(knot + Vector((s * (.012 + .185 * out), .035 * fat * (1 + out) + w * .9 + .03 * out, .020 + .028 * abs(fat) - .10 * out)))
    b_.sheet(loop, 18, 3, "ribbon_")
    b_.sheet(lambda u, v, s=s: neck(knot + Vector((s * (.010 + .11 * u + (v - .5) * .060), -.27 * u - .018 * u * math.cos(2 * math.pi * v), .012 + .03 * math.sin(5 * u) - .02 * u))), 8, 4, "ribbon_")
b_.ball(.036 * TALL, neck(knot + Vector((0, 0, .030))), "ribbon_", (1, 1.1, .8), 14)
for s in (-1, 1):
    b_.ball(.038 * TALL, neck((s * .130, .845, .268)), "ink", (1, 1.2, .8), 12)
b_.ball(.032 * TALL, neck((0, .778, .318)), "ceri_pink", (1.25, .85, .7), 14)
b_.ball(.105 * TALL, neck((0, .19, -.33)), "plush", (1, 1, .9), 12, colour=felt("#f3f6ea"))
r.spot("touch", (tx, G + 1.6, tz), name="topiary", size=[.8, 1.5, .8], sounds=["rustle_0", "rustle_1"], burst="petals", count=4, volume=.35)

# -- who lives where, and how you like it ----------------------------------------------------------------------------------
# In the hall people arrive in: a directory on their left, and on their right the intercom and the switches that set how the
# world treats them. The names come from every room.json; Residents.cs hangs them.
r.mat("plates", "#ffffff", tex="plates_x", relief=False, gloss=.45)
r.mat("intercom_red", "#ff7a66", glow="#ff3a22", power=1.0)
dy = G + 1.60
d = r.part("directory", (-12.2, dy, 4.897), (0, 180, 0), smooth_angle=50, touch=dict(sounds=["wood_0", "wood_2"], volume=.4))
d.box((1.60, 1.06, .030), (0, 0, .015), "lacquer", bevel=0, colour="#12283a")
for s in (-1, 1):
    d.box((.052, 1.14, .062), (s * .814, 0, .031), "brass", bevel=.008)
    d.box((.014, 1.02, .070), (s * .772, 0, .035), "deco_blue_gloss", bevel=0)
    d.box((.090, .090, .074), (s * .814, -.570, .037), "brass", bevel=.010)
d.box((1.60, .052, .062), (0, -.556, .031), "brass", bevel=.008)
for i, w in enumerate((1.76, 1.34, .88, .42)):
    d.box((w, .066, .078 - .010 * i), (0, .572 + .062 * i, (.078 - .010 * i) / 2), "brass" if i % 2 == 0 else "deco_blue_gloss", bevel=.008)
for i in range(7):
    a = math.radians(-60 + 20 * i)
    d.box((.012, .15 if i % 2 else .20, .044), (math.sin(a) * .135, .585 + math.cos(a) * .135, .066), "brass", (0, 0, -math.degrees(a)), bevel=0)
d.box((.010, .94, .008), (0, 0, .034), "brass", bevel=0)
r.spot("directory", (-12.2, dy, 4.897 - .036), (0, 180, 0))
r.light((-12.2, G + 2.75, 4.25), "#ffe0b8", 1.5, 3.2, bulb=.15)
for n, y0 in (("1", L1), ("2", L2)):
    p = r.part("plates", (0, y0, 0), lm=0)
    for name, (at, yaw) in DOORS.items():
        if name[1] != n:
            continue
        i = int(name[3:]) - 1 + 12 * (n == "2")
        out = -.104 if abs(abs(at[0]) - abs(at[2])) < .1 else -.100
        def plate(p):
            p.box((.220, .168, .012), (0, 0, -.006), "brass", bevel=.004)
            u, v = i % 6 * 170 / 1024, 1 - (i // 6 + 1) * .25
            p.card(.204, .1536, (0, 0, -.0150), "plates", (0, 180, 0), uv_box=(u, v, u + 170 / 1024, v + .25))
        into(p, place((at[0], 0, at[2]), (0, yaw, 0)) @ place((1.32, 1.52, out)), plate)


def station(p):
    """A loudspeaker in the wall with a button under it, facing +z."""
    p.box((.250, .400, .026), (0, 0, .013), "brass_dull", bevel=.007)
    p.box((.216, .366, .010), (0, 0, .030), "enamel", bevel=.004, colour="#efe4cc")
    p.lathe([(.088, 0), (.088, .008), (.079, .013), (.076, .003), (0, .003)], (0, .070, .034), "brass", 24, (90, 0, 0), caps=False)
    p.lathe([(.0755, .0035), (0, .0037)], (0, .070, .034), "ink", 24, (90, 0, 0), caps=False)
    for i in range(5):
        x = -.052 + .026 * i
        p.box((.010, 2 * math.sqrt(.074 ** 2 - x * x), .008), (x, .070, .042), "brass", bevel=0)
    p.lathe([(.040, 0), (.040, .008), (.034, .011), (.032, .005)], (0, -.095, .034), "brass", 18, (90, 0, 0), caps=False)
    p.lathe([(.013, 0), (.012, .005), (0, .008)], (.075, -.095, .034), "ink", 10, (90, 0, 0), caps=False)


for at, yaw in (((-11.90, G + 1.36, -4.897), 0), ((20.080, L1 + 1.36, -1.24), 90), ((20.080, L2 + 1.36, -.84), 90)):
    station(r.part("intercom", at, (0, yaw, 0), smooth_angle=40, lm=.5))
    m = place(at, (0, yaw, 0))
    b = r.part("intercom_button", tuple(m @ Vector((0, -.095, .036))), (0, yaw, 0), loose=True, press=dict(message="_Talk", text="Speak to the whole house", sound="click", handle=.16))
    b.lathe([(.031, 0), (.031, .010), (.025, .016), (0, .017)], (0, 0, 0), "enamel", 18, (90, 0, 0), caps=False, colour="#c23a34")
    b = r.part("intercom_lit", tuple(m @ Vector((.075, -.095, .036))), (0, yaw, 0), loose=True)
    b.lathe([(.017, 0), (.015, .009), (0, .014)], (0, 0, 0), "intercom_red", 12, (90, 0, 0), caps=False)



def round_again(p, at, r_, rad, material, **kw):
    """An arrow that has gone nearly all the way round, facing +z."""
    arc = [math.radians(60 - 300 * k / 22) for k in range(23)]
    p.tube([(at[0] + math.cos(a) * r_, at[1] + math.sin(a) * r_, at[2]) for a in arc], rad, material, seg=5, **kw)
    a = arc[0]
    c, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    m = Vector(at) + c * r_
    tip = [m + s * rad * 4.6, m - s * rad * .6 + c * rad * 3.4, m - s * rad * .6 - c * rad * 3.4]
    p.mesh([q + Vector((0, 0, h)) for h in (-rad * .8, rad * .8) for q in tip], [(3, 5, 4), (0, 1, 2), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], material, **kw)


# Whatever has been broken or carried off, put back: a vase in pieces, the same vase, and a large button.
RESET = (-11.61, G + 1.36, -4.897)
rs = r.part("reset", RESET, smooth_angle=40, lm=.5)
rs.box((.250, .400, .026), (0, 0, .013), "brass_dull", bevel=.007)
rs.box((.216, .366, .010), (0, 0, .030), "enamel", bevel=.004, colour="#efe4cc")
rs.lathe([(.069, 0), (.069, .010), (.060, .014), (.057, .004)], (0, -.070, .034), "brass", 28, (90, 0, 0), caps=False)
vase = lambda x: [(x + a, .105 + b) for a, b in ((-.014, .040), (-.009, .022), (-.026, .000), (-.020, -.030), (-.011, -.042), (.011, -.042), (.020, -.030), (.026, .000), (.009, .022), (.014, .040))]
ink_line = lambda pts, rad=.0034: rs.tube([(a, b, .037) for a, b in pts], rad, "ink", seg=4, caps=False)
v_ = vase(-.058)          # seen from the front, +x is on the left
ink_line(v_ + v_[:1])
v_ = vase(.058)
ink_line([(a - .004, b - .002) for a, b in v_[2:6]] + [(.046, .078), (.056, .092), (.042, .102), v_[2]])
ink_line([(a + .006, b - .004) for a, b in v_[5:9]] + [(.064, .112), (.072, .098), (.062, .086), (v_[5][0] + .006, v_[5][1] - .004)])
ink_line([(.082, .150), (.074, .132), (.060, .138), (.066, .154), (.082, .150)])
ink_line([(-.013, .105), (.013, .105)])
ink_line([(-.004, .114), (-.014, .105), (-.004, .096)])
rb = r.part("reset_button", (RESET[0], RESET[1] - .070, RESET[2] + .036), loose=True, press=dict(message="_Restore", text="Put everything back", sound="ding", handle=.16), smooth_angle=40)
rb.lathe([(.055, 0), (.055, .014), (.048, .021), (0, .022)], (0, 0, 0), "enamel", 28, (90, 0, 0), caps=False, colour="#2f7d63")
round_again(rb, (0, 0, .0225), .026, .0040, "enamel", colour="#fff6e2")

# Five switches, each under a picture of what it is for.
at = Vector((-12.59, G + 1.36, -4.897))
cs = r.part("comforts", tuple(at), smooth_angle=40, lm=.5)
cs.box((1.050, .400, .026), (0, 0, .013), "brass_dull", bevel=.007)
cs.box((1.016, .366, .010), (0, 0, .030), "enamel", bevel=.004, colour="#efe4cc")
INK_ = "ink"
line = lambda pts, x, y=.075, rad=.0065: cs.tube([(x + a, y + b, .038) for a, b in pts], rad, INK_, seg=4, caps=False)
for k, (x, turns, words) in enumerate((
        (.40, (40, -80), ("Furniture lets you through", "Furniture is solid")),
        (.20, (40, -80), ("Seats are off", "Seats are on")),
        (0, (50, -50), ("Rooms at full volume", "Rooms at half volume", "Rooms hushed")),
        (-.20, (40, -80), ("Doors stand open", "Doors show a picture, which is lighter to run")),
        (-.40, (40, -80), ("Arrive straight in", "Arrive on the doorstep first")))):
    for i in range(len(words)):
        a = math.radians(turns[0] + turns[1] * i)
        cs.lathe([(.0075, 0), (.006, .004), (0, .005)], (x - math.sin(a) * .066, -.070 + math.cos(a) * .066, .034), INK_, 8, (90, 0, 0), caps=False)
    cs.lathe([(.046, 0), (.046, .008), (.040, .012)], (x, -.070, .034), "brass", 20, (90, 0, 0), caps=False)
    if k == 0:       # an armchair
        line([(-.036, -.006), (-.036, .048), (-.024, .060), (.024, .060), (.036, .048), (.036, -.006)], x)
        line([(-.036, -.040), (-.058, -.040), (-.062, -.002), (-.050, .008), (-.036, -.006), (-.036, -.040), (.036, -.040), (.036, -.006), (.050, .008), (.062, -.002), (.058, -.040), (.036, -.040)], x)
        line([(-.036, -.014), (.036, -.014)], x)
        for e in (-.048, .048):
            line([(e, -.042), (e, -.056)], x)
    elif k == 1:     # somebody in a chair
        cs.lathe([(.015, 0), (.012, .006), (0, .008)], (x + .012, .075 + .046, .034), INK_, 12, (90, 0, 0), caps=False)
        line([(.012, .022), (.016, -.016), (-.026, -.016), (-.028, -.055)], x, rad=.009)
        line([(.036, .030), (.036, -.055)], x)
        line([(.036, -.030), (-.012, -.030), (-.012, -.055)], x)
    elif k == 2:     # a loudspeaker, and what comes out
        line([(.052, -.016), (.052, .016), (.028, .016), (.002, .042), (.002, -.042), (.028, -.016), (.052, -.016)], x)
        for rad in (.026, .048):
            line([(-.006 - rad * math.cos(math.radians(b)), rad * math.sin(math.radians(b))) for b in (-48, -24, 0, 24, 48)], x)
    elif k == 4:     # somebody on a doorstep
        line([(-.004, -.048), (-.004, .046), (-.050, .046), (-.050, -.048)], x)
        line([(-.014, -.004), (-.014, .004)], x)
        line([(.062, -.062), (.030, -.062), (.030, -.049), (-.060, -.049)], x)
        cs.lathe([(.013, 0), (.010, .006), (0, .008)], (x + .038, .075 + .036, .034), INK_, 12, (90, 0, 0), caps=False)
        line([(.038, .014), (.038, -.042)], x, rad=.009)
    else:            # a door, ajar
        line([(.040, -.050), (.040, .050), (-.030, .050), (-.030, -.050)], x)
        line([(.040, .050), (.000, .036), (.000, -.064), (.040, -.050)], x)
    kn = r.part("comfort_knob", tuple(at + Vector((x, -.070, .040))), (0, 0, turns[0]), turned=True, loose=True, smooth_angle=40, comfort={"which": k, "from": turns[0], "step": turns[1], "words": list(words)})
    kn.lathe([(.036, 0), (.036, .012), (.031, .018), (0, .019)], (0, 0, 0), "deco_blue_gloss", 20, (90, 0, 0), caps=False)
    kn.box((.013, .066, .016), (0, .004, .022), "brass", bevel=.004)

# How to make this the place one arrives in. SignBoards.cs has the words; the pictures are Art/lib/make_homeworld.py.
r.mat("homeworld", "#ffffff", tex="homeworld_x", relief=False, gloss=.35)
hy = G + 1.56
hw = r.part("homeworld_board", (12.165, hy, 4.897), (0, 180, 0), smooth_angle=50)
hw.box((1.70, 1.40, .030), (0, 0, .015), "lacquer", bevel=0, colour="#12283a")
for s in (-1, 1):
    hw.box((.052, 1.48, .062), (s * .876, 0, .031), "brass", bevel=.008)
    hw.box((.014, 1.38, .070), (s * .836, 0, .035), "deco_blue_gloss", bevel=0)
    hw.box((.090, .090, .074), (s * .876, -.738, .037), "brass", bevel=.010)
hw.box((1.70, .052, .062), (0, -.726, .031), "brass", bevel=.008)
for i, w in enumerate((1.80, 1.42, .98, .52)):
    hw.box((w, .060, .078 - .010 * i), (0, .730 + .056 * i, (.078 - .010 * i) / 2), "brass" if i % 2 == 0 else "deco_blue_gloss", bevel=.008)
for i in range(9):
    a = math.radians(-64 + 16 * i)
    hw.box((.012, .13 if i % 2 else .18, .040), (math.sin(a) * .135, .745 + math.cos(a) * .135, .064), "brass", (0, 0, -math.degrees(a)), bevel=0)
hw.box((1.60, .006, .006), (0, .562, .033), "brass", bevel=0)
hw.box((1.60, .006, .006), (0, -.462, .033), "brass", bevel=0)
for i in range(3):          # a picture for each step, in its own frame, with a stepped foot. From the reader's left
    x = .56 - .56 * i
    rim(hw, .484, .366, (x, .230, .033), .012, .014, "brass")
    hw.card(.488, .370, (x, .230, .034), "homeworld", uv_box=((i % 2) * .5, .5 - .5 * (i // 2), (i % 2) * .5 + .5, .5 - .5 * (i // 2) + .379))
    for k, w in enumerate((.20, .12, .05)):
        hw.box((w, .007, .007), (x, .024 - .010 * k, .033), "brass", bevel=0)
# the slip that the long line is on, held at its corners
hw.box((1.60, .210, .006), (0, -.337, .033), "white", bevel=0)
for s in (-1, 1):
    for t in (-1, 1):
        hw.mesh([(s * .806, -.337 + t * .111, .0395), (s * .756, -.337 + t * .111, .0395), (s * .806, -.337 + t * .061, .0395)], [(0, 1, 2) if s * t > 0 else (0, 2, 1)], "brass", closed=False)
# and a button, for the page of the group
hw.box((.476, .116, .012), (-.585, .492, .036), "brass", bevel=.004)
hw.box((.452, .092, .008), (-.585, .492, .045), "enamel", bevel=.002, colour="#efe4cc")
r.spot("homeworld", (12.165, hy, 4.897 - .036), (0, 180, 0), size=[1.70, 1.40], areas=dict(
    title=[0, .632, 1.50, .115], intro=[-.245, .492, 1.10, .110], group=[.585, .492, .44, .090],
    step1=[-.56, -.109, .52, .210], step2=[0, -.109, .52, .210], step3=[.56, -.109, .52, .210],
    line=[0, -.337, 1.54, .190], note=[0, -.578, 1.56, .200]))
r.light((12.165, G + 2.85, 4.10), "#ffe0b8", 1.5, 3.2, bulb=.15)

# Whose all this is, small, by the lift.
lc = r.part("licence_plaque", (22.462, G + 1.50, 1.80), (0, -90, 0), smooth_angle=40, lm=.5)
lc.box((.500, .300, .010), (0, 0, .005), "brass_dull", bevel=.003)
rim(lc, .452, .252, (0, 0, .011), .006, .006, "brass")
for s in (-1, 1):
    for t in (-1, 1):
        lc.lathe([(.0075, 0), (.0065, .004), (0, .005)], (s * .238, t * .138, .010), "brass", 8, (90, 0, 0), caps=False)
r.spot("licence", (22.462 - .0125, G + 1.50, 1.80), (0, -90, 0), size=[.44, .24], areas=dict(words=[0, .045, .42, .10], link=[0, -.060, .42, .080]))

# A dustpan and brush on a hook under the button that does the same.
dp = r.part("dustpan", (RESET[0], G + 1.03, -4.897), (0, 0, 0), press=dict(message="_Restore", text="Put everything back", sound="ding"), loose=True, smooth_angle=45)
dp.lathe([(.020, 0), (.018, .006), (.006, .009), (.005, .030)], (0, .004, 0), "brass", 12, (90, 0, 0), caps=False)
dp.curve([(0, .004, .028), (0, -.004, .050), (0, .016, .062), (0, .030, .058)], .0045, "brass", seg=6, steps=3)
TIN = dict(colour="#2f7d63")
dp.tube([(math.sin(a) * .014, -.013 + math.cos(a) * .020, .034) for a in (2 * math.pi * k / 10 for k in range(11))], .0055, "enamel", seg=6, caps=False, **TIN)
loft(dp, [((0, y, .034), (1, 0, 0), (0, 0, 1), w, .009) for y, w in ((-.030, .010), (-.045, .014), (-.100, .016), (-.145, .014), (-.168, .022))], "enamel", 10, **TIN)
tray = [(-.098, -.160), (.098, -.160), (.122, -.400), (-.122, -.400)]
dp.plate(tray, .003, (0, 0, .012), "enamel", **TIN)
dp.box((.196, .003, .058), (0, -.1575, .0415), "enamel", bevel=0, **TIN)
for s in (-1, 1):
    slab(dp, [(s * .098, -.160, .013), (s * .098, -.160, .070), (s * .104, -.220, .064), (s * .122, -.398, .020), (s * .122, -.398, .013)], (s * .003, 0, 0), "enamel", **TIN)
dp.tube([(.099, -.161, .070), (-.099, -.161, .070)], .004, "enamel", seg=6, **TIN)
# the brush lies in it, handle up, on the same hook by a loop of string
dp.curve([(-.004, .006, .052), (-.016, -.040, .064), (-.004, -.088, .078), (.012, -.040, .068), (.004, .006, .056)], .0018, "rope", seg=4, steps=3, caps=False)
loft(dp, [((0, y, .080), (1, 0, 0), (0, 0, 1), w, d_) for y, w, d_ in ((-.078, .008, .006), (-.090, .013, .009), (-.150, .012, .010), (-.195, .017, .011), (-.215, .034, .012), (-.232, .040, .012), (-.352, .037, .012), (-.362, .030, .010))], "enamel", 10, colour="#c8573f")
hair_ = [(-.036, -.226), (.036, -.226), (.034, -.356), (-.034, -.356)]       # they spread, and stand out all round it
wide_ = [(-.066, -.206), (.066, -.206), (.062, -.384), (-.062, -.384)]
dp.loft([[(x, y, .070) for x, y in hair_], [(x * .85, y, .055) for x, y in wide_], [(x, y, .030) for x, y in wide_]], "bread", soft=False, uv_all=PLAIN, colour="#e2c48a")
for i in range(9):
    y = -.216 - .0195 * i
    dp.box((.1245 - .0009 * i, .0035, .024), (0, y, .0425), "bread", bevel=0, uv_all=PLAIN, colour="#a9823f")

# -- what people leave in a hall ----------------------------------------------------------------------------------------------
# Four still things against the bare walls of the hall people arrive in and the one with the lift. Each is a part of its own,
# made as if the wall were at z = 0 behind it and the floor at y = 0.
PAPER, STRING = "#b08c60", "#6b4d33"


def tied(p, size, at, yaw=0, colour=PAPER):
    """A parcel in brown paper, standing at at."""
    w, h, d = size
    m = place(at, (0, yaw, 0))
    p.box(size, tuple(m @ Vector((0, h / 2, 0))), "board", (0, yaw, 0), bevel=0, colour=colour)
    for x, s in ((w * .06, (.011, h + .006, d + .006)), (0, (w + .006, h + .006, .011))):
        p.box(s, tuple(m @ Vector((x, h / 2, 0 if x else d * .05))), "board", (0, yaw, 0), bevel=0, colour=STRING)


# Letterboxes: the first gallery's below and the second's above, each with the number of its front door.
lb = r.part("letterboxes", (-19.55, G, 4.897), (0, 180, 0), solid=True, smooth_angle=40, touch=dict(sounds=["cabinet_0", "cabinet_1"], volume=.4))
CW, CH, FRONT = .168, .250, .100
Y0 = 1.120
box_at = lambda i: (CW * (5.5 - i % 12), Y0 + CH * (i // 12 + .5))
AJAR = 7                                # Ceri's is never shut: somebody lives in it
ax, ay = box_at(AJAR)
NAVY = "#12283a"
lb.box((12 * CW, CH, FRONT), (0, Y0 + CH * 1.5, FRONT / 2), "lacquer", bevel=0, colour=NAVY)
for x0, x1 in ((-6 * CW, ax - CW / 2), (ax + CW / 2, 6 * CW)):
    lb.box((x1 - x0, CH, FRONT), ((x0 + x1) / 2, Y0 + CH / 2, FRONT / 2), "lacquer", bevel=0, colour=NAVY)
lb.box((CW, CH, .012), (ax, ay, .006), "lacquer", bevel=0, colour="#0c1a26")
lb.box((CW, .012, FRONT - .004), (ax, Y0 + .006, FRONT / 2 - .002), "brass_dull", bevel=0)


def letterbox(p, i):
    """A door with a slot, a number and a catch, its middle at the origin."""
    w, h = CW / 2 - .007, CH / 2 - .008
    b = bmesh.new()
    loops = [[b.verts.new((sx * (w - k), sy * (h - k), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, z in ((0, 0), (.004, .012), (.018, .006))]
    loops[0][0].co.z -= .012            # not level, or the kit closes the back, which nobody can see
    for one, two in zip(loops, loops[1:]):
        for k in range(4):
            j = (k + 1) % 4
            b.faces.new([one[k], one[j], two[j], two[k]])
    b.faces.new(loops[-1])
    if i == AJAR:
        b.faces.new(loops[0][::-1])
    # Brass that nobody polishes: each has gone its own shade, darker into the corners, and bright where a thumb goes.
    own = random.Random(i * 7 + 1)
    base = mix("#a58f70", "#f4e6cb", own.random() ** .8)
    p._take(b, "brass_dull", Matrix(), smooth=False, colour=lambda co: base if co.z > .0055 and max(abs(co.x) - w, abs(co.y) - h) < -.012 else mix(base, "#4a3b2a", .62) if co.z < .008 else mix(base, "#ffffff", .5))
    p.lathe([(.0170, 0), (.0155, .0012), (0, .0015)], (0, -.070, .0066), "brass", 16, (90, 0, 0), caps=False)
    p.card(.104, .017, (0, .064, .0095), "ink")
    a, b, c = ((.058, .083, .007), (.058, .076, .018), (.058, .072, .007))   # the lid of the slot, a little proud
    n_ = lambda q: (-q[0], q[1], q[2])
    p.mesh([a, b, c, n_(a), n_(b), n_(c)], [(0, 3, 4, 1), (1, 4, 5, 2)], "brass", closed=False)
    u, v = i % 6 * 170 / 1024, 1 - (i // 6 + 1) * .25
    p.card(.096, .0723, (0, .001, .0095), "plates", uv_box=(u, v, u + 170 / 1024, v + .25))
    p.card(.010, .020, (0, -.070, .0095), "ink")


for i in range(24):
    x, y = box_at(i)
    into(lb, place((x, y, FRONT)) if i != AJAR else place((x + CW / 2 - .001, y, FRONT - .004), (0, 62, 0)) @ place((-CW / 2 + .007, 0, 0)), lambda p: letterbox(p, i))
for s in (-1, 1):
    lb.box((.046, 2 * CH + .06, FRONT + .034), (s * (6 * CW + .023), Y0 + CH, FRONT / 2 + .017), "brass", bevel=.006)
TOP_ = Y0 + 2 * CH
for i, w in enumerate((12 * CW + .13, 1.60, 1.02, .50)):
    lb.box((w, .050, FRONT + .050 - .014 * i), (0, TOP_ + .025 + .050 * i, (FRONT + .050 - .014 * i) / 2), "brass" if i % 2 == 0 else "deco_blue_gloss", bevel=0)
for i in range(7):
    a = math.radians(-60 + 20 * i)
    n_ = .145 if i % 2 else .20
    lb.box((.014, n_, .030), (math.sin(a) * (.05 + n_ / 2), TOP_ + .185 + math.cos(a) * (.05 + n_ / 2), .070), "brass", (0, 0, -math.degrees(a)), bevel=0)
lb.lathe([(.058, 0), (.050, .016), (0, .020)], (0, TOP_ + .195, .085), "brass", 9, (90, 0, 0), caps=False)
# A shelf under them for whatever does not go in.
lb.box((12 * CW + .13, .034, .245), (0, Y0 - .017, .1225), "walnut", bevel=0)
lb.box((12 * CW + .10, .012, .012), (0, Y0 - .040, .215), "brass", bevel=0)
for x in (-.82, .82):
    slab(lb, [(x - .012, Y0 - .034, 0), (x - .012, Y0 - .034, .200), (x - .012, Y0 - .070, .195), (x - .012, Y0 - .20, .030), (x - .012, Y0 - .24, 0)], (.024, 0, 0), "walnut")
for i, x, rot, c in ((2, .006, (-24, 3, 2), "#efe4cc"), (5, -.004, (-15, 0, -3), "#9db6c4"), (5, .010, (-25, -5, 2), "#efe4cc"), (10, 0, (-20, 4, 1), "#cf9a86"), (13, .008, (-26, 0, -2), "#efe4cc"), (18, -.006, (-18, -4, 2), "#b9c4a4"), (21, .003, (-22, 0, 3), "#efe4cc")):
    bx_, by_ = box_at(i)
    into(lb, place((bx_ + x, by_ + .072 + .0035 * (i == 5 and x > 0), FRONT + .035), rot), lambda p: p.sheet(lambda u, v: ((u - .5) * .086, 0, (v - .5) * .090), 1, 1, "board", both=True, colour=c))
bx_, by_ = box_at(16)                    # the morning paper
lb.tube([(bx_ + .012, by_ + .066, FRONT - .01), (bx_ - .004, by_ + .110, FRONT + .115)], .0145, "board", 7, colour="#ddd5c0")
lb.tube([(bx_ + .0045, by_ + .087, FRONT + .049), (bx_ + .0025, by_ + .092, FRONT + .063)], .0158, "board", 7, colour="#9c4a3c")
for k, (c, a) in enumerate((("#efe4cc", 3), ("#9db6c4", 6))):       # its letters are in the way, so they have been stood to one side
    lb.box((.0025, .105 + .02 * k, .060), (ax - .070 + .010 * k, ay - CH / 2 + .066 + .010 * k, .040), "board", (0, 0, -a), bevel=0, colour=c)
# There is a light on in it, and a stamp for a doormat.
r.mat("wee_lamp", "#ffe2a8", glow="#ffb75e", power=1.0)
r.mat("wee_wall", "#000000", glow="#ffffff", glowtex="wee_room_x", power=.8, gloss=0)      # a photograph of the room Letterbox.py makes
wm_ = place((-19.55, G, 4.897), (0, 180, 0)) @ place((ax, ay - CH / 2, 0))
wee = r.part("letterbox_108", tuple(wm_ @ Vector((0, CH / 2, .06))), (0, 180, 0), lm=.6, hole=dict(way="letterbox", yaw=180, out=1.0, down=ay, handle=.16, text="Post yourself"), smooth_angle=40)
B_ = -CH / 2
wee.card(CW - .010, CH - .016, (0, .002, -.0470), "wee_wall")
wee.curve([(-.078, .096, -.020), (-.030, .078, .002), (.020, .082, .008), (.078, .100, -.012)], .0009, "ink", seg=4, steps=4)
for x, y, z in ((-.030, .072, .002), (.020, .076, .008)):
    wee.lathe([(.0022, .006), (.0026, .001), (.0052, -.003), (.0060, -.008), (.0040, -.013), (0, -.0145)][::-1], (x, y, z), "wee_lamp", 10)
wee.box((.024, .0012, .030), (.026, B_ + .0130, .026), "board", (0, 12, 0), bevel=0, colour="#a8433a")
wee.box((.019, .0014, .025), (.026, B_ + .0132, .026), "board", (0, 12, 0), bevel=0, colour="#e9dcc0")
wee.box((.027, .006, .030), (.0505, B_ + .0270, -.010), "board", (0, -8, 0), bevel=.002, colour="#e7d6b4")
r.light(tuple(wm_ @ Vector((0, CH / 2 + .03, .075))), "#ffb75e", .10, .9, bulb=.02)
tied(lb, (.36, .085, .20), (.63, Y0, .125), 4)
tied(lb, (.17, .12, .13), (.68, Y0 + .088, .125), -14, "#c9b28c")
for k, (w, c, a) in enumerate(((.21, "#8d5a48", 3), (.20, "#e4d9bf", -6), (.19, "#4d6d7e", 5))):   # magazines
    lb.box((w, .011, .150), (-.60, Y0 + .0058 + .0114 * k, .125), "board", (0, a, 0), bevel=0, colour=c)
tied(lb, (.46, .30, .34), (-.46, 0, .24), 7)
tied(lb, (.27, .17, .22), (-.50, .304, .23), -12, "#c9b28c")
# A long one, in a tube, that was too tall for anything.
lb.tube([(-.92, 0, .20), (-.90, .92, .055)], .042, "board", 9, colour="#a9835a")
lb.tube([(-.9009, .878, .0616), (-.8999, .925, .0542)], .0460, "board", 9, colour="#e4d9bf")


# Coats, and what goes on feet.
ct = r.part("coat_pegs", (-19.55, G, -4.897), solid=True, smooth_angle=55, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.5, size=[3, 1.6, .4], at_local=[.1, .95, .25]))
PEG = 1.70
ct.box((2.96, .125, .024), (0, PEG, .012), "walnut", bevel=0)
ct.box((2.96, .014, .034), (0, PEG + .068, .017), "brass", bevel=0)
ct.box((.30, .090, .024), (-.62, 1.10, .012), "walnut", bevel=0)      # and one that small people can reach
peg = lambda x, y: ct.tube([(x, y - .010, .020), (x, y - .006, .078), (x, y + .028, .102)], [.009, .008, .013], "brass", seg=4)
for x in (1.26, .85, .45, .04, -.37, -.78, -1.19):
    peg(x, PEG)
peg(-.62, 1.10)


def coat(p, at, H, k, colour, trim, sway=0, hood=False):
    """Hung by its loop from at. H: how long, k: how large; it is a little wider and more creased the further down it gets."""
    x0, y0, z0 = at
    levels = [(.0, .060, .036), (.065, .095, .052), (.13, .170, .068), (.45, .198, .080), (1, .235, .088)]


    def skin(a, t):
        """a round it, from the left (0) by the front; t down it."""
        for (t0, w0, d0), (t1, w1, d1) in zip(levels, levels[1:]):
            if t <= t1:
                break
        f_ = (t - t0) / (t1 - t0)
        w, d = (w0 + (w1 - w0) * f_) * k, (d0 + (d1 - d0) * f_) * k
        fold = 1 + .13 * t * math.sin(5 * a + sway + 1.2 * t)
        return Vector((x0 + math.cos(a) * w * (1 + .3 * (fold - 1)) + sway * .02 * t, y0 - .012 - t * H, max(.012, z0 + math.sin(a) * d * fold)))
    rings = [[skin(math.radians(200 - 220 * j / 14), t) for j in range(15)] for t in (0, .065, .13, .28, .45, .72, 1)]
    for ring in rings:                  # flat at the back, where the wall is
        ring[0].z = ring[-1].z = .003
    p.loft(rings, "soft", colour=colour)
    for s in (-1, 1):                   # sleeves, as they fall
        S = lambda x, y, z: Vector((x0 + s * x * k + sway * .02, y0 - y * k, z0 + z * k))
        loft(p, [(S(x, y, z), (1, .35 * s, 0), (0, 0, 1), rx * k, rz * k) for x, y, z, rx, rz in ((.130, .115, .000, .030, .045), (.200, .210, .004, .046, .058), (.232, .420, .026, .046, .052), (.222, .690, .040, .050, .050))], "soft", 9, colour=colour, soft_to=70)
        loft(p, [(S(x, y, z), (1, .35 * s, 0), (0, 0, 1), .054 * k, .054 * k) for x, y, z in ((.224, .630, .037), (.2215, .700, .0405))], "soft", 9, colour=trim, soft_to=70)
    front = lambda a, t, out: skin(math.radians(90 + a), t) + Vector((0, 0, out))
    if not hood:                        # its collar, turned down, and the lapels
        for s in (-1, 1):
            q = [front(s * a, t, o) for a, t, o in ((2, .30, .006), (22, .22, .008), (50, .115, .010), (44, .035, .014), (16, .030, .016))]
            slab(p, q if s > 0 else q[::-1], (0, 0, .008), "soft", colour=trim)
    p.sheet(lambda u, v: front(-3 + 6 * u if not hood else -5 + 10 * u, .30 + .69 * v if not hood else .13 + .86 * v, .004 + .006 * (0 < v < 1)), 1, 3, "soft", colour=mix(colour, "#000000", .35) if not hood else trim)
    for i in range(3):
        q = front(9, (.36, .52, .68)[i] if not hood else (.26, .50, .74)[i], .001)
        p.lathe([(.0155, 0), (0, .008)], tuple(q), "enamel", 10, (90, 0, 0), caps=False, colour="#33261c" if not hood else "#f3e6cc")
    for s in (() if hood else (-1, 1)):
        q = front(s * 42, .60, .001)
        p.box((.105 * k, .034 * k, .012), tuple(q), "soft", (0, s * 26, s * -4), bevel=0, colour=trim)


coat(ct, (1.26, PEG, .108), 1.13, 1.06, "#2f5548", "#24443a", .9)
coat(ct, (.04, PEG, .105), .86, .98, "#8f6b48", "#6e4f35", -.8)
RAIN, INNER = "#cf9a3a", "#f0dcae"
coat(ct, (-.62, 1.10, .098), .50, .56, RAIN, INNER, .5, hood=True)
# Its hood hangs behind, with the ears up. One of them will not stay up.
loft(ct, [((-.62, y, z), (1, 0, 0), (0, 0, 1), a, b) for y, z, a, b in ((1.040, .112, .058, .040), (1.078, .128, .090, .058), (1.122, .122, .088, .058), (1.164, .092, .040, .030))], "soft", 9, colour=RAIN, soft_to=80)
def hooded(x, y):
    (y0, z0, a0, b0), (y1, z1, a1, b1) = (1.078, .128, .090, .058), (1.122, .122, .088, .058)
    t = max(0, min(1, (y - y0) / (y1 - y0)))
    return -.62 + x, y, z0 + (z1 - z0) * t + (b0 + (b1 - b0) * t) * math.sqrt(1 - (x / (a0 + (a1 - a0) * t)) ** 2) + .005 - .25 * max(0, y - 1.122)


ct.mesh([hooded(0, 1.100)] + [hooded(.056 * math.cos(math.tau * j / 9), 1.100 + .036 * math.sin(math.tau * j / 9)) for j in range(9)], [(0, j + 1, (j + 1) % 9 + 1) for j in range(9)], "soft", closed=False, colour=mix(INNER, "#3a2a18", .45))
for pts in ([(-.660, 1.135, .095), (-.672, 1.200, .092), (-.684, 1.275, .085), (-.690, 1.330, .076)], [(-.580, 1.135, .095), (-.566, 1.200, .096), (-.545, 1.236, .118), (-.522, 1.198, .146)]):
    along_ = [(Vector(b) - Vector(a)).normalized() for a, b in zip(pts[:1] + pts[:-1], pts[1:] + pts[-1:])]
    for wide_, out_, c in ((1, 0, RAIN), (.55, .0075, INNER)):
        loft(ct, [(Vector(q) + d.cross(Vector((1, 0, 0))).normalized() * -out_, (1, 0, 0), d.cross(Vector((1, 0, 0))), w * wide_, .013 if not out_ else .009) for q, d, w in zip(pts, along_, (.022, .031, .028, .009))], "soft", 6 if wide_ == 1 else 4, colour=c, soft_to=80)

# A scarf, one end longer than the other.
STRIPES = sorted([0, 1, *(k / 5 + e for k in range(1, 5) for e in (-.004, .004))])
for x, long, z in ((.878, .92, .122), (.822, .66, .106)):
    strips = []
    for t in STRIPES:
        mid_ = Vector((x + .012 * math.sin(t * 5 + x * 9), PEG + .020 - long * t, z + .012 * math.sin(t * 7 + x * 30)))
        half = .055 + .010 * t
        strips.append([mid_ + Vector(q) for q in ((-half, 0, 0), (half, 0, 0), (0, 0, -.022))])
    ct.loft(strips, "soft", soft=False, colour=lambda q, long=long: "#d8c69c" if int(min(.99, (PEG + .020 - q.y) / long) * 5) % 2 else "#8f4236")
# A straw hat.
hat = place((.45, PEG - .055, .098), (68, 0, 8))
loft(ct, [(hat @ Vector((0, y, 0)), hat.to_3x3() @ Vector((1, 0, 0)), hat.to_3x3() @ Vector((0, 0, 1)), a, a) for a, y in ((.178, .004), (.100, .016), (.093, .088), (.040, .108))], "board", 24, colour="#cbab6d")
ct.lathe([(.1015, .017), (.0990, .046)], (.45, PEG - .055, .098), "velvet_blue", 24, (68, 0, 8), caps=False)
# A satchel.
ct.box((.30, .22, .085), (-1.19, PEG - .56, .062), "lacquer", (0, 0, 3), bevel=0, colour="#6b3f2a")
ct.box((.306, .135, .095), (-1.1875, PEG - .512, .064), "lacquer", (0, 0, 3), bevel=0, colour="#7d4b31")
for s in (-1, 1):
    ct.tube([(-1.19 + s * .147, PEG - .50, .062), (-1.19 + s * .075, PEG - .18, .080), (-1.19, PEG + .013, .092)], .0085, "lacquer", seg=4, caps=False, colour="#54301f")
    ct.box((.020, .055, .010), (-1.19 + s * .080 + .004, PEG - .585 + s * .004, .112), "brass_dull", (0, 0, 3), bevel=0)

# The rack for boots. The hole in the skirting further along is somebody's front door, so nothing stands in front of it.
RX, RW = -.98, 1.34
for s in (-1, 1):
    ct.box((.030, .150, .34), (RX + s * (RW / 2 - .015), .075, .195), "walnut", bevel=0, spin_uv=1)
for k in range(4):
    ct.box((RW - .06, .020, .058), (RX, .110, .072 + .082 * k), "oak", bevel=0)


def boot(p, at, yaw, s, colour, tip=0):
    """A wellington, s times a grown-up's, its toe to +z."""
    m = place(at, (tip, yaw, 0), s)
    n, o = (11, .5) if s > .8 else (9, .5)      # a side to the front, and not a corner
    L_ = lambda y, z, a, b: [m @ Vector((math.cos(math.tau * (j + o) / n) * a, y, z + math.sin(math.tau * (j + o) / n) * b)) for j in range(n)]
    # A foot is blunt: as wide at the toes as it can be with so few corners.
    F_ = lambda y, z, a, b: [m @ Vector((math.copysign(abs(math.cos(t)) ** .5, math.cos(t)) * a, y, z + math.copysign(abs(math.sin(t)) ** .7, math.sin(t)) * b)) for t in (math.tau * (j + o) / n for j in range(n))]
    p.loft([F_(0, .040, .046, .134), F_(.026, .040, .048, .138)], "ink", soft=False)
    p.loft([F_(.024, .038, .045, .132), F_(.066, .040, .043, .120), L_(.125, -.012, .044, .068), L_(.330, -.024, .062, .068)], "enamel", colour=colour)
    p.loft([L_(.322, -.024, .066, .072), L_(.347, -.024, .066, .072)], "enamel", soft=False, colour=mix(colour, "#ffffff", .45))
    p.mesh([tuple(q) for q in L_(.3502 if s > .8 else .3522, -.024, .054, .060)][::-1], [range(n)], "ink", closed=False)


for x, yw, s, c in ((-.45, 5, .98, "#2c4a3c"), (-.58, -4, .98, "#2c4a3c"), (-.86, 8, .66, "#a8483a"), (-.955, -6, .66, "#a8483a"), (-1.20, 14, .46, "#d0a03e"), (-1.285, -9, .46, "#d0a03e")):
    boot(ct, (x, .120, .185), yw, s, c)

# An umbrella that has seen some weather.
UX, UZ = 1.63, .20
ct.lathe([(0, 0), (.104, 0), (.114, .515), (.104, .515), (.100, .33), (0, .33)], (UX, 0, UZ), "deco_blue_gloss", 15, caps=False)
for r0, y0, r1, y1 in ((.1120, 0, .1045, .036), (.1185, .480, .1140, .5170)):
    ct.lathe([(r0, y0), (r1, y1)], (UX, 0, UZ), "brass", 15, caps=False)
um = place((UX - .035, .335 - .27, UZ - .010), (4, 0, -5))
rings_ = []
for y, rad, pinch in ((.245, .030, .25), (.52, .056, .42), (.66, .068, .50)):
    rings_.append([um @ Vector((math.cos(math.tau * j / 10) * rad * (1 if j % 2 else 1 - pinch), y + (.022 if j % 2 == 0 and y > .6 else 0), math.sin(math.tau * j / 10) * rad * (1 if j % 2 else 1 - pinch))) for j in range(10)])
ct.loft(rings_, "soft", soft=False, colour="#26343f")
ct.sheet(lambda u, v: um @ Vector((.045 + .100 * v * (1 - .35 * abs(2 * u - 1)), .655 - .045 * v - .17 * u * (1 - .4 * v), .020 + .055 * (u - .5) + .03 * v)), 2, 2, "soft", both=True, colour="#2f414e")   # the corner that turned
ct.tube([um @ Vector(q) for q in ((.040, .56, .018), (.100, .645, .035), (.172, .628, .052))], .0042, "iron", seg=3)
ct.tube([um @ Vector((0, y, 0)) for y in (.60, .80)], .0085, "walnut", seg=5, caps=False)
ct.tube([um @ Vector(q) for q in ((0, .790, 0), (0, .865, 0), (-.022, .905, 0), (-.066, .905, 0), (-.088, .855, 0))], .0135, "oak", seg=5)


# A roadster, on its handlebar against the wall by the lift.
by = r.part("bicycle", (19.35, G, 4.897), (0, 180, 0), solid=True, smooth_angle=50, touch=dict(sounds=["chain_0", "chain_1"], volume=.35))
FRAME = "deco_blue_gloss"


def bicycle(p):
    """x forward to -x, from between the wheels; it stands on y = 0 with the plane of its wheels at z = 0."""
    X = lambda x, y, z=0: Vector((.56 - x, y, z))
    R_, REAR, FORE, BB = .350, X(0, .350), X(1.12, .350), X(.47, .285)
    for n_, hub in enumerate((REAR, FORE)):
        turned_ = lambda u, r, z: hub + Vector((math.cos(math.tau * u) * r, math.sin(math.tau * u) * r, z))
        p.sheet(lambda u, v: turned_(u, .331 if v != .5 else .352, .015 - .030 * v), 32, 2, "ink")
        p.sheet(lambda u, v: turned_(u, .331 if v != .5 else .314, .030 * v - .015), 32, 2, "steel")
        p.lathe([(.011, -.050), (.023, -.032), (.013, -.024), (.013, .024), (.023, .032), (.011, .050)], hub, "steel", 8, (90, 0, 0))
        for k in range(24):             # two thirds of what there would be. They leave the hub sideways, and cross
            a, way = math.tau * (k + .3 * n_) / 24, 1 if k // 2 % 2 else -1
            b = a + 1.2 * way
            p.tube([hub + Vector((math.cos(b) * .020, math.sin(b) * .020, .028 if k % 2 else -.028)), hub + Vector((math.cos(a) * .320, math.sin(a) * .320, 0))], .0023, "iron", seg=3, caps=False)
        # mudguards, and a white tail on the last of them
        a0, a1 = ((62, 206), (38, 196))[n_]
        guard = lambda u, v, lo, hi: hub + Vector((-math.cos(math.radians(lo + (hi - lo) * v)) * .374, math.sin(math.radians(lo + (hi - lo) * v)) * .374, (u - .5) * .062))
        p.sheet(lambda u, v: guard(u, v, a0, a1 - 14 * (1 - n_)), 1, 8, FRAME, both=True)
        if not n_:
            p.sheet(lambda u, v: guard(u, v, a1 - 14, a1), 1, 1, "enamel", both=True, colour="#efe4cc")
    top, crown_, head = X(.262, .770), X(.955, .735), X(.893, .885)
    p.tube([crown_ + (crown_ - head) * .12, head + (head - crown_) * .10], .0215, FRAME, 8)
    p.tube([BB, X(.232, .845)], .0155, FRAME, 7)
    p.tube([X(.236, .835), X(.196, .940)], .0125, "steel", 7)
    p.curve([X(.945, .765), X(.835, .580), X(.680, .405), BB], .0165, FRAME, seg=6, steps=2, caps=False)
    p.curve([X(.905, .860), X(.780, .665), X(.600, .510), X(.392, .455)], .0130, FRAME, seg=6, steps=2, caps=False)
    for s in (-1, 1):
        p.tube([BB + Vector((0, 0, s * .026)), REAR + Vector((0, 0, s * .054))], .0095, FRAME, 5)
        p.tube([top + Vector((0, 0, s * .012)), REAR + Vector((0, 0, s * .054))], .0085, FRAME, 5)
        p.tube([crown_ + Vector((-.004, -.012, s * .010)), X(.985, .690, s * .052), FORE + Vector((0, 0, s * .054))], [.012, .0135, .0085], FRAME, 6)
    p.box((.050, .026, .112), tuple(X(.985, .695)), FRAME, (0, 0, -24), bevel=0)
    # the chain is in a case, as it ought to be
    pts = [BB + Vector((math.cos(a) * .108, math.sin(a) * .108, .034)) for a in (math.radians(-100 + 200 * i / 6 + 180) for i in range(7))]
    pts += [REAR + Vector((math.cos(a) * .060, math.sin(a) * .060, .034)) for a in (math.radians(-80 + 160 * i / 4) for i in range(5))]
    slab(p, pts, (0, 0, .026), "ink")
    p.lathe([(.040, 0), (0, .009)], BB + Vector((0, 0, .060)), "brass", 10, (90, 0, 0), caps=False)
    for s in (-1, 1):
        d_ = Vector((math.cos(.6), -math.sin(.6), 0)) * s
        end = BB + d_ * .165 + Vector((0, 0, s * .082))
        p.tube([BB + Vector((0, 0, .072 if s > 0 else -.012)), end], .0095, "steel", 5)
        p.box((.088, .022, .092), tuple(end + Vector((0, 0, s * .052))), "ink", bevel=0)
    # saddle, on two springs
    loft(p, [(X(x, y), (0, 0, 1), (0, 1, 0), w, h) for x, y, w, h in ((.055, .985, .062, .024), (.095, .990, .102, .034), (.215, .979, .046, .027), (.315, .980, .020, .017))], "lacquer", 8, colour="#6b3f2a", soft_to=70)
    for s in (-1, 1):
        p.lathe([(.020, 0), (.020, .055)], X(.105, .915, s * .052), "steel", 5, caps=False)
    p.box((.12, .012, .125), tuple(X(.140, .918)), "steel", bevel=0)
    # handlebar, swept back
    p.tube([head, X(.868, .985)], .0125, "steel", 7)
    half_ = [X(.872, 1.000), X(.908, 1.018, .090), X(.885, 1.036, .200), X(.760, 1.037, .272), X(.640, 1.020, .283)]
    p.tube([Vector((q.x, q.y, -q.z)) for q in half_[:0:-1]] + half_, .0112, "steel", 5, _smooth=True)
    for s in (-1, 1):
        p.tube([Vector((q.x, q.y, s * q.z)) for q in (X(.755, 1.0365, .273), X(.625, 1.018, .2845))], .0165, "lacquer", 7, colour="#3a241a")
    p.lathe([(.028, 0), (.024, .018), (0, .029)], X(.868, 1.047, .205), "brass", 8)
    # a lamp, and a bell for the other hand
    p.lathe([(0, -.052), (.034, -.032), (.046, .024)], X(1.000, .772), "brass", 10, (90, -90, 0), caps=False)
    p.lathe([(.046, .024), (0, .032)], X(1.000, .772), "cream", 10, (90, -90, 0), caps=False)
    # behind the saddle, a carrier
    for s in (-1, 1):
        p.tube([X(.225, .760, s * .030), X(.150, .765, s * .062), X(-.225, .765, s * .062), X(-.245, .765, s * .030)], .0065, "iron", 4)
        p.tube([X(-.150, .765, s * .062), REAR + Vector((0, 0, s * .058))], .0060, "iron", 4, caps=False)
    p.tube([X(-.10, .765), X(-.10, .700)], .0060, "iron", 3, caps=False)      # which holds the mudguard up
    for x in (.03, -.10, -.245):
        p.tube([X(x, .765, -.062 if x > -.2 else -.030), X(x, .765, .062 if x > -.2 else .030)], .0060, "iron", 4, caps=False)
    # a basket on the front, with supper in it
    C_, by_ = 1.050, .836
    for s in (-1, 1):
        p.tube([X(.900, .860, s * .010), X(.990, .842, s * .075)], .0060, "iron", 3, caps=False)
    def ring(y, k, o=0, n=16):
        bow = lambda v: math.copysign(abs(v) ** .55, v)
        return [X(C_ + bow(math.cos(t)) * (.115 * k + o), y, bow(math.sin(t)) * (.175 * k + o)) for t in (math.tau * i / n for i in range(n))]

    def hoop(rows, mat, **kw):
        """A skin from ring to ring, facing away from the middle, or up."""
        b = bmesh.new()
        lo, hi = [[b.verts.new(q) for q in row] for row in rows]
        for j in range(16):
            b.faces.new([lo[j], hi[j], hi[(j + 1) % 16], lo[(j + 1) % 16]])
        b.normal_update()
        if sum(f_.normal.dot(f_.calc_center_median() - X(C_, by_ + .08)) for f_ in b.faces) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, mat, Matrix(), **kw)
    for i in range(6):                  # woven: over one, under one
        y, k = by_ + .035 * i, .82 + .03 * i
        rows = [ring(y, k), ring(y + .035, k + .03)]
        for odd in (0, 1):
            b = bmesh.new()
            for j in range(odd, 16, 2):
                e = (j + 1) % 16
                f_ = b.faces.new([b.verts.new(q) for q in (rows[0][j], rows[1][j], rows[1][e], rows[0][e])])
                f_.normal_update()
                if f_.normal.dot(f_.calc_center_median() - X(C_, y + .017)) < 0:
                    f_.normal_flip()
            p._take(b, "board", Matrix(), smooth=False, colour=("#b3935c", "#94723f")[(i + odd) % 2])
    # A cloth in it, with its hem hung over the rim and its middle pushed down by what is on it.
    hem = [q + Vector((0, .010 * math.sin(i * 2.3), 0)) for i, q in enumerate(ring(by_ + .172, 1.0, .015))]
    over_ = [ring(by_ + y, 1.0, o) for y, o in ((.214, .016), (.227, .002), (.214, -.013))]
    in_ = [q + Vector((0, .008 * math.sin(i * 1.9), 0)) for i, q in enumerate(ring(by_ + .200, .74))]
    for rows in ((hem, over_[0]), (over_[0], over_[1]), (over_[1], over_[2]), (over_[2], in_), (in_, [X(C_, by_ + .176)] * 16)):
        if rows[1][0] == rows[1][1]:
            b = bmesh.new()
            mid, edge = b.verts.new(rows[1][0]), [b.verts.new(q) for q in rows[0]]
            for j in range(16):
                f_ = b.faces.new([edge[j], mid, edge[(j + 1) % 16]])
                f_.normal_update()
                if f_.normal.y < 0:
                    f_.normal_flip()
            p._take(b, "soft", Matrix(), colour="#b9c7c2", soft_to=70)
        else:
            hoop(rows, "soft", colour="#b9c7c2", soft_to=70)
    for z, lean, ln in ((-.080, -.09, .40), (-.030, .02, .44)):       # leeks
        a, b = X(C_ - .02, by_ + .10, z), X(C_ + .05 - lean, by_ + .10 + ln * .72, z - .015 + lean * .4)
        p.tube([a, a.lerp(b, .55), b], [.020, .019, .021], "enamel", 6, colour=lambda q: mix("#eef0d8", "#5e8f4a", max(0, min(1, (q.y - by_ - .24) * 9))))
        d_ = (b - a).normalized()
        for t in (-1, 0, 1):
            side_ = Vector((t * .8, 0, .6 - abs(t))).normalized()
            p.sheet(lambda u, v: b - d_ * .03 + d_ * (.17 * v - .07 * v * v * abs(t)) + side_ * (.012 + .075 * v * v) + d_.cross(side_) * (u - .5) * .042 * (1 - .8 * v ** 3), 1, 2, "enamel", both=True, colour="#3f7040")
    a, b = X(C_ + .035, by_ + .10, .070), X(C_ - .045, by_ + .43, .125)
    p.tube([a, a.lerp(b, .75), a.lerp(b, .93), b], [.036, .036, .027, .010], "bread", 7, _smooth=True, uv_all=PLAIN, colour="#b98a55")
    for t in (.50, .66, .82):
        q = a.lerp(b, t)
        p.card(.010, .036, tuple(q + Vector((0, 0, .0385 if t < .8 else .0360))), "bread", (-10, 0, 42), uv_all=PLAIN, colour="#dcbf90")


into(by, place((0, 0, .440), (-8, 0, 0)), bicycle)
r.spot("touch", tuple(place((19.35, G, 4.897), (0, 180, 0)) @ place((0, 0, .440), (-8, 0, 0)) @ Vector((-.308, 1.06, .205))), name="bicycle_bell", radius=.05, sounds=["bike_bell_0", "bike_bell_1"], volume=.55, reach=14, cooldown=.35)


# A porter's trolley, and whoever these belong to has not come down yet.
tr = r.part("luggage_trolley", (20.55, G, -4.897), solid=True, smooth_angle=50, touch=dict(sounds=["metal_1", "metal_3"], volume=.5))


def suitcase(p, size, colour, trim, straps=(), stamps=()):
    """Lies on its back at y = 0, its handle to +z."""
    w, h, d = size
    p.box(size, (0, h / 2, 0), "lacquer", bevel=.016, colour=colour)
    p.box((w + .005, .012, d + .005), (0, h * .60, 0), "brass_dull", bevel=0)
    for sx, sy in ((-1, 0), (1, 0), (-1, 1), (1, 1)):
        p.box((.062, .052, .062), (sx * (w / 2 - .0275), .0225 if not sy else h - .0225, d / 2 - .0275), "lacquer", bevel=0, colour=trim)
    for x in straps:
        p.box((.036, h + .010, d + .010), (x, h / 2 + .0002, 0), "lacquer", bevel=0, colour=trim)
        p.box((.050, .034, .008), (x, h * .60, d / 2 + .007), "brass", bevel=0)
    p.tube([(-.075, h * .46, d / 2 - .004), (-.068, h * .47, d / 2 + .034), (.068, h * .47, d / 2 + .034), (.075, h * .46, d / 2 - .004)], .0110, "lacquer", 5, caps=False, colour=trim)
    for x, z, rad, c, a in stamps:      # where it has been
        if rad > 0:
            p.lathe([(rad, .0022), (0, .0024)], (x, h, z), "board", 14, caps=False, colour=c)
            p.lathe([(rad * .62, .0046), (0, .0048)], (x, h, z), "board", 10, caps=False, colour="#efe4cc")
        else:
            p.box((.12, .0034, .080), (x, h + .0008, z), "board", (0, a, 0), bevel=0, colour=c)
            p.box((.09, .0034, .026), (x, h + .0032, z), "board", (0, a, 0), bevel=0, colour="#efe4cc")


def trolley(p):
    DX, DZ = .52, .275
    p.box((1.10, .055, .60), (0, .262, 0), "brass", bevel=.014, segments=1)
    p.box((1.045, .012, .545), (0, .2925, 0), "velvet_red", bevel=0)
    p.box((1.122, .024, .622), (0, .258, 0), "ink", bevel=0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (DX - .035), sz * (DZ - .030)
            q = lambda k, y: (x * k, y, z * k)
            p.tube([q(1, .285), q(1, 1.36), q(.965, 1.50), q(.86, 1.625), q(.68, 1.725), q(.42, 1.795), q(.12, 1.825)], .0185, "brass", 7, caps=False, _smooth=True)
            p.lathe([(.031, 0), (.018, .026)], q(1, .290), "brass", 7, caps=False)
            cx, cz, yw = sx * .43, sz * .215, (18, -34, 52, -10)[(sx > 0) * 2 + (sz > 0)]
            m = place((cx, 0, cz), (0, yw, 0))
            p.lathe([(0, -.018), (.091, -.011), (.091, .011), (0, .018)], tuple(m @ Vector((0, .092, -.018))), "ink", 11, (90, yw, 0), caps=False)
            for s in (-1, 1):
                p.lathe([(.044, 0), (0, .005)], tuple(m @ Vector((0, .092, -.018 + s * .0162))), "brass_dull", 7, (s * 90, yw, 0), caps=False)
                p.box((.030, .135, .005), tuple(m @ Vector((0, .155, -.018 + s * .027))), "brass_dull", (0, yw, 0), bevel=0)
            p.box((.040, .016, .062), tuple(m @ Vector((0, .226, -.018))), "brass_dull", (0, yw, 0), bevel=0)
    p.lathe([(.0, 1.790), (.074, 1.810), (.066, 1.846), (.017, 1.872), (.031, 1.908), (0, 1.938)], (0, 0, 0), "brass", 9, caps=False)
    for y in (.62,):                    # rails at the ends to push it by
        for sx in (-1, 1):
            p.tube([(sx * (DX - .035), y, -DZ + .030), (sx * (DX - .035), y, DZ - .030)], .0125, "brass", 5, caps=False)
    p.tube([(-DX + .035, .62, -DZ + .030), (DX - .035, .62, -DZ + .030)], .0125, "brass", 5, caps=False)
    TAN, DARK = "#8a5a36", "#4a2c1c"
    into(p, place((-.115, .2990, .005), (0, 2, 0)), lambda p: suitcase(p, (.70, .225, .44), TAN, DARK, (-.21, .21)))
    into(p, place((-.125, .5295, -.010), (0, -5, 0)), lambda p: suitcase(p, (.58, .180, .38), "#2f5548", "#a98352", (), ((-.17, .08, .055, "#b0523e", 0), (.11, -.06, 0, "#4d6d7e", 14))))
    # a hat box
    m = place((-.150, .7120, -.005), (0, 20, 0))
    for lo, hi, a, c in ((0, .125, .152, "#dfd0ae"), (.118, .170, .158, "#24425c")):
        loft(p, [(m @ Vector((0, y, 0)), (1, 0, 0), (0, 0, 1), a, a) for y in (lo, hi)], "board", 17, colour=c)
    p.box((.030, .010, .320), tuple(m @ Vector((0, .170, 0))), "board", (0, 20, 0), bevel=0, colour="#b0523e")
    # and a small one on its end
    into(p, place((.375, .2990 + .245, .015), (0, 90, 0)) @ place((0, 0, 0), (0, 0, 90)) @ place((0, -.075, 0)), lambda p: suitcase(p, (.49, .150, .36), "#24425c", "#a98352", (), ((.10, -.05, .060, "#c9923e", 0),)))


into(tr, place((0, 0, .365), (0, 0, 0)), trolley)

# -- what comes if you reach through the glass --------------------------------------------------------------------------------
# One of the machine's own, grown, that has been out in the weather, with what the machine has for hands. See Collector.cs.
FADED = "#a98f98"
co = r.part("collector", (17.6, G, -7.4), (0, 90, 0), loose=True, smooth_angle=60, floats=True, collector=dict(bench=dict(at=[17.9, G + .03, -7.4], yaw=90)))
pts, faces = _skin(1300)
S_ = 1.46
def droop(v):
    """Thin, sagging, and its head on one side; one ear has given up."""
    y, given_up = v.y, v.x < 0
    v = Vector((v.x * (.80 if y < .55 else 1), y, v.z * .88))
    if y > .58:
        t = Matrix.Rotation(math.radians(13 * min(1, (y - .58) / .2)), 3, "Z")
        v = t @ (v - Vector((0, .6, 0))) + Vector((0, .6 + .10, .03))
    if y > 1.10 and given_up:
        # Folded over at the middle and hanging.
        most, run = math.radians(155), .15
        a, far = most * min(1, (y - 1.10) / run), max(0, y - 1.10 - run)
        up, out, off = run / most * math.sin(a) + far * math.cos(a), run / most * (1 - math.cos(a)) + far * math.sin(a), v.z - .02
        v = Vector((v.x - .05 * min(1, (y - 1.10) / .3), v.y - (y - 1.10) + up - off * math.sin(a), .02 + out + off * math.cos(a)))
    return Vector((v.x * S_, v.y * S_, v.z * S_))
co.mesh([droop(v) for v in pts], faces, "plush", colour=lambda c: felt(mix(FADED, "#5d4a50", max(0, min(1, .9 - c.y * .9)) * .7)), _round=True)
head = lambda x, y, z: tuple(droop(Vector((x, y, z))))
from mathutils.bvhtree import BVHTree
hide = BVHTree.FromPolygons([droop(v) for v in pts], faces)
def on(x, y, out=0):
    """A point of its front, given how far across and how high."""
    hit = hide.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))[0]
    return (x, y, (hit.z if hit else .2) + out)
eye_ = lambda x: head(x, .845, .2)[:2]
co.ball(.050, on(*eye_(-.118), -.008), "ink", (1, 1.15, .55), 14)
# The other is gone, and what is behind it is lit: a socket, square to the skin where it sits.
x, y = eye_(.118)
hit, way = hide.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))[:2]
def socket(p):
    p.lathe([(.058, -.034), (.062, .006), (.054, .016), (.046, .008)], (0, 0, 0), "ink", 18, (90, 0, 0), caps=False)
    p.lathe([(.047, .0075), (.030, .003), (0, .001)], (0, 0, 0), "neon_pink", 18, (90, 0, 0), caps=False)
into(co, Matrix.Translation(hit) @ Vector((0, 0, 1)).rotation_difference(way).to_matrix().to_4x4(), socket)
co.ball(.030, on(*head(0, .775, .2)[:2], -.004), "ink", (1.3, .8, .7), 12)
# Its mouth and its middle have been sewn up again, not by anybody who sews.
for k in range(7):
    x = -.105 + .035 * k
    a = head(x, .705 - .012 * math.sin(k * 1.7), .2)
    co.tube([on(a[0], a[1] - .024, -.003), on(a[0] + .006, a[1], .005), on(a[0], a[1] + .024, -.003)], .0045, "ink", seg=4, caps=False)
for k in range(6):
    y = .56 + .068 * k
    co.tube([on(-.042, y, -.003), on(0, y + .010, .006), on(.042, y - .004, -.003)], .005, "ink", seg=4, caps=False)
for s in (-1, 1):
    # Arms of cable, too long, and three prongs each.
    hand = Vector((s * .50, .72, .34 if s > 0 else .20))
    co.tube([(s * .20, .98, .04), (s * .40, .97, .06), (s * .50, .86, .14), tuple(hand + Vector((0, .05, 0)))], .017, "ink", seg=8, caps=False)
    for k in range(5):
        c = Vector((s * .20, .98, .04)).lerp(Vector((s * .47, .90, .12)), .15 + .19 * k)
        co.ball(.026, tuple(c), "steel", (1, 1, 1), 8)
    co.lathe([(0, -.06), (.040, -.052), (.054, -.02), (.052, .03), (.022, .055)], tuple(hand), "steel", 14)
    co.lathe([(.055, -.012), (.060, 0), (.055, .012)], tuple(hand), "brass", 14, caps=False)
    for k in range(3):
        a = k * 2.094 + .5
        co.curve([(hand.x + math.sin(a) * d_, hand.y - y_, hand.z + math.cos(a) * d_) for d_, y_ in ((.035, .04), (.115, .10), (.105, .20), (.030, .265))], [.013, .012, .010, .006], "steel", seg=6, steps=3)
# And it still hangs from something.
top = head(0, 1.02, .02)
co.lathe([(.050, 0), (.044, .030), (.016, .050)], (top[0], top[1] - .02, top[2]), "steel", 12, caps=False)
co.tube([(top[0], top[1], top[2]), (top[0] + .02, top[1] + .35, top[2] - .02), (top[0] - .03, top[1] + .62, top[2] - .08), (top[0] + .06, top[1] + .74, top[2] - .16)], [.008, .008, .008, .004], "ink", seg=6, caps=False)

# -- the end walls, over everybody's heads -------------------------------------------------------------------------------------
# The narrow wall over each end of the hall had nothing on it. Brass, like organ pipes, on all four,
# and over the lift a clock that is right for whoever looks.
pipes = r.part("end_pipes", (0, L1, 0), lm=0)
for x, z, yaw in ((-19.92, 0, 90), (19.92, 0, -90), (0, 19.92, 180), (0, -19.92, 0)):
    def organ(p, clock=x > 0):
        for k in range(-4, 5):
            a = abs(k)
            low, high = (.62, .74, .98, 1.34, 1.82)[a], (4.10, 3.98, 3.68, 3.25, 2.75)[a]
            if clock:       # stand off from its rim
                gap = 1.36 + .10 * (a % 2)
                half = math.sqrt(max(0, gap ** 2 - (k * .40) ** 2))
                if half > .3:
                    p.box((.075, high - 2.3 - half, .036), (k * .40, (2.3 + half + high) / 2, .018), "brass", bevel=0) if high > 2.4 + half else None
                    p.box((.075, 2.3 - half - low, .036), (k * .40, (low + 2.3 - half) / 2, .018), "brass", bevel=0) if low < 2.2 - half else None
                    continue
            p.box((.075, high - low, .036), (k * .40, (low + high) / 2, .018), "brass", bevel=0)
    into(pipes, place((x, 0, z), (0, yaw, 0)), organ)
cq = Vector((19.92, L1 + 2.3, 0))
hc = r.part("hall_clock", tuple(cq), (0, -90, 0), smooth_angle=40, clock=dict(hour="hall_hour", minute="hall_minute", second="hall_second"))
hc.lathe([(1.20, 0), (1.20, .050), (1.13, .062), (1.12, .100), (1.04, .112), (1.01, .070)], (0, 0, 0), "brass", 36, (90, 0, 0), caps=False)
hc.lathe([(1.02, .070), (0, .071)], (0, 0, 0), "enamel", 36, (90, 0, 0), caps=False, colour="#efe4cc")
hc.lathe([(.60, .066), (.60, .081), (.565, .081), (.565, .066)], (0, 0, 0), "brass_dull", 28, (90, 0, 0), caps=False)
for i in range(12):
    a = math.tau * i / 12
    hc.box((.070 if i % 3 == 0 else .036, .25 if i % 3 == 0 else .17, .014), (math.sin(a) * .845, math.cos(a) * .845, .076), "deco_blue_gloss" if i % 3 == 0 else "ink", (0, 0, -math.degrees(a)), bevel=0)
for name, out, ln, wd, mat in (("hall_hour", .092, .56, .074, "ink"), ("hall_minute", .108, .84, .048, "ink"), ("hall_second", .122, .80, .016, "brass")):
    hand = r.part(name, tuple(cq + Vector((-out, 0, 0))), (0, -90, 0), turned=True, loose=True, parent=hc)
    slab(hand, [(-wd / 2, -.16, -.004), (wd / 2, -.16, -.004), (wd * .62, ln * .62, -.004), (0, ln, -.004), (-wd * .62, ln * .62, -.004)], (0, 0, .010), mat)
    hand.lathe([(wd * 1.1, .006), (wd * .9, .014), (0, .016)], (0, 0, 0), "brass", 12, (90, 0, 0), caps=False)

# -- the gallery windows ------------------------------------------------------------------------------------------------------
# Each bay gets a light over it with two bars, a good many get a box of flowers outside, on the edge of the floor, and some open:
# somebody waters those, and hangs out washing. glass:
# from the middle of a hall to the outside of the glass; turn_: where that line turns the corner; away: how far the cut
# corner is from the middle; posts: how far along a hall.
r.mat("washing", "#ffffff", tex="cloth", tile=.4, gloss=.08, wrap=1, twosided=True, sway=.05, glow="#ffffff", power=1.4)
FLOORS = ((L1, 1.97, 7.95, (10.385, 12.525, 14.655, 16.795, 18.935), "verdigris", (9.31, 20)), (L2, 1.17, 6.82, (9.665, 11.965, 14.255, 16.555, 18.855), "deco_blue", (8.51, 20)))
CUT = (-4.105, -2.045, .005, 2.055, 4.115)
BLOOMS = ((CORAL, "#ffb09a"), (PINK, "#ffd0e4"), (GOLD, "#fff0c0"), ("#f4efe4", "#ffffff"), ("#8f6ad0", "#cdb6f2"))


def bays_of(q, floor):
    """Every whole bay of one corner: where the middle of its glass meets the floor, with +z to the open middle, and its width."""
    y, glass, away, posts, _, _ = FLOORS[floor]
    k = 1 / math.sqrt(2)
    found = []
    for a, b in zip(posts, posts[1:]):
        c = (a + b) / 2
        found.append(("x", (c * q[0], glass * q[1]), (0, -q[1]), b - a))
        found.append(("z", (glass * q[0], c * q[1]), (-q[0], 0), b - a))
    for a, b in zip(CUT, CUT[1:]):
        c = (a + b) / 2
        found.append(("cut", ((away + c) * k * q[0], (away - c) * k * q[1]), (-k * q[0], -k * q[1]), b - a))
    return [(side, place((x, y, z), (0, math.degrees(math.atan2(dx, dz)), 0)), w) for side, (x, z), (dx, dz), w in found]


def window_garden(g, long, trail, lip, front, back, petals, k, full):
    """Pelargonium peltatum, whose leaves are an ivy's and whose flowers stand in a ball on a long stalk, and real ivy under it."""
    own = random.Random(k + 40)
    deep, light = "#bccfa8", "#fbffdc"
    edge, large = (IVY_EDGE, 1.15) if full else (IVY_FEW, 1.75)
    for i in range(round(long * (17 if full else 6))):
        x, z = own.uniform(-.48, .48) * long, own.uniform(back + .05, front - .03)
        high, size = own.uniform(.05, .17) * (1.15 - (z - back)), own.uniform(.075, .115)
        lean = Vector((own.uniform(-.8, .8), 0, own.uniform(-.25, 1.1)))
        top = Vector((x, lip + high, z)) + lean * .05
        if full:
            strand(g, [(x, lip + .01, z), top], .0022, "#7d9150", .12)
        flat_leaf(g, towards(top, lean.normalized() + UP * own.uniform(-.25, .5)), size * (1.3 if full else large), IVY_FEW, mix(deep, light, own.random()), dish=.22, droop=.35, sway=.3)
    many = round(long * (2.4 if full else 1.7))
    for i in range(many):
        x, z = ((i + own.uniform(.2, .8)) / many - .5) * long * .94, own.uniform(back + .08, front - .02)
        head = Vector((x + own.uniform(-.05, .05), lip + own.uniform(.17, .29), z + own.uniform(.0, .10)))
        stalk(g, [(x, lip, z), (x, lip + .10, z), head - UP * .035], .0028, "#8b9c57", sway=.3) if full else strand(g, [(x, lip, z), head], .003, "#8b9c57")
        few = 7 if full else 5
        for j in range(few):            # each floret: five petals, the upper two smaller
            y = 1 - j / (few - 1) * 1.05
            a, w = j * 2.399 + i, math.sqrt(max(0, 1 - y * y))
            way = Vector((math.sin(a) * w, y, math.cos(a) * w))
            m = towards(head + way * .032, UP.cross(way) if w > .1 else (1, 0, 0), way)
            turn, c = own.uniform(0, 1), mix(petals[0], petals[1], own.uniform(0, .5))
            points, faces, uvs = [(0, 0, 0)], [], [(.875, .27)]
            for q in range(5):
                b = 1.2566 * (q + turn)
                r_ = .0215 if q < 2 else .0255
                s = len(points)
                for off, far, v in ((-.46, .82, .75), (0, 1, .97), (.46, .82, .75)) if full else ((-.42, 1.05, .8), (.42, 1.05, .8)):
                    points.append((math.sin(b + off) * r_ * far * (1 if full else 1.2), .006 + .003 * (off == 0), math.cos(b + off) * r_ * far * (1 if full else 1.2)))
                    uvs.append((.875 + off * .2, .25 + .25 * v))
                faces += [(0, s, s + 1), (0, s + 1, s + 2)] if full else [(0, s, s + 1)]
            grown(g, m, points, faces, uvs, c, [.35] * len(points))
    many = round(long * (1.6 if full else 1.25))
    for i in range(many):
        x, far, side = ((i + own.uniform(.1, .9)) / many - .5) * long * .92, trail * own.uniform(.40, 1), own.uniform(-.12, .12)
        path = [Vector((x, lip + .005, front - .05)), Vector((x, lip + .030, front + .005)), Vector((x + side * .1, lip - .03, front + .030))]
        while path[-1].y > lip - far:
            drop = lip - path[-1].y
            path.append(Vector((x + side * drop + .012 * math.sin(drop * 19 + i), lip - drop - (.085 if full else .125), front + .024 + .012 * math.sin(drop * 11 + i))))
        stalk(g, path, .0022, "#7a7048", sway=.4) if full else strand(g, path, .003, "#7a7048", .4)
        for j, at in enumerate(path[2:]):
            t = (lip - at.y) / max(.01, far)
            for s in ((-1, 1) if j % 3 else (1 if j % 2 else -1,)):
                neck = at + Vector((s * .020, .008, .022))
                if full:
                    stalk(g, [at, neck], .0014, "#8f9a58", sway=.4)
                size = large * (.088 - .040 * t) * own.uniform(.85, 1.15)
                flat_leaf(g, towards(neck, (s * own.uniform(.35, .9), -1, .25), (0, .35, 1)), size, edge, mix(mix(deep, "#ffffff", own.random()), light, t ** 2), dish=.16, droop=.2, sway=.2 + .6 * min(1, lip - at.y))


def flower_box(p, g, long, trail, k, near=0):
    """On the ledge outside a window, with +z out. trail: how far down the longest of it hangs. near: 1 where people pass, 2 where
    they step out of the window next to it."""
    y0, deep, front, back = .030, .235, .300, .075
    body = ("verdigris_gloss", "deco_blue_gloss")[k % 2]
    slab(p, [(-long / 2, y0, back), (-long / 2, y0, front - .03), (-long / 2, y0 + .20, front), (-long / 2, y0 + .20, back)], (long, 0, 0), body)
    p.box((long + .024, .022, .020), (0, y0 + .165, front + .002), "brass", bevel=0)
    for s in (-1, 1):
        slab(p, [(s * long * .36 - .014, y0, .131), (s * long * .36 - .014, y0, front - .05), (s * long * .36 - .014, y0 - .16, .131)], (.028, 0, 0), "brass_dull")
    # The box is a block with a lid. The earth comes up through it, all but a finger's breadth round the edge.
    p.sheet(lambda u, v: (((0, .03, .97, 1)[round(u * 3)] - .5) * (long - .012), y0 + (.221 if 0 < u < 1 and 0 < v < 1 else .1975), (front + back) / 2 + (v - .5) * (front - back - .012)), 3, 2, "loam", colour=lambda c: mix("#c9a98c", "#ffffff", .5 + .9 * noise.noise(c * 17)))
    lip = y0 + .19
    petals = BLOOMS[k % 5]
    if near:
        return window_garden(g, long, trail, lip, front, back, petals, k, near > 1)
    n = round(long * 4.2)
    for i in range(n):
        x = (i + .5) / n * long - long / 2
        size = rng.uniform(.22, .33)
        flora.leaf(g, (x, lip, back + .07 + .10 * rng.random()), (rng.uniform(-78, -32), rng.uniform(-75, 75) + (180 if i % 3 == 0 else 0), rng.uniform(-30, 30)), size, size * .72, foliage, "#2d6a38", bend=.35, fold=.15, tip="#83b455", sway=.35, nu=1, nv=1, cell=flora.BROAD)
    for i in range(round(long * 2.8)):
        x, y, z = rng.uniform(-.47, .47) * long, lip + rng.uniform(.06, .22), rng.uniform(back + .10, front + .09)
        a = rng.uniform(0, 120)
        for j in range(3):
            flora.leaf(g, (x, y, z), (-28, a + 120 * j, 0), .092, .100, foliage, petals[0], bend=.2, fold=.1, tip=petals[1], sway=.35, nu=1, nv=1, cell=flora.BROAD)
    for i in range(round(long * 2.4)):
        x, far = rng.uniform(-.47, .47) * long, trail * rng.uniform(.35, 1)
        drop, j, side = 0, 0, rng.uniform(-.06, .06)
        while drop < far:
            t = drop / max(.01, trail)
            size = .175 - .055 * t
            z = front + .012 + .035 * math.sin(drop * 5 + i) + .02
            flora.leaf(g, (x + side * drop + .025 * (1 if j % 2 else -1), lip + .02 - drop, z), (rng.uniform(38, 72), (34 if j % 2 else -34) + rng.uniform(-18, 18), 0), size, size * .9, foliage, mix("#35733c", "#7fae49", rng.random()), bend=.3, fold=.12, tip="#9cc45c", sway=.2 + .8 * min(1, drop), nu=1, nv=1, cell=flora.IVY)
            drop += size * .66
            j += 1


# The posts are .111 wide, and between them there is a plinth to .473 with a brass cap, and Pixel's green band from 3.083 up. What
# is left is glass. MID: how far the middle of a pane is behind the outside of Pixel's.
MID, POST, SILL, HEAD, TOPS = .080, .111, .473, 2.470, 4.250
LINTEL = 2.780                       # and the bar over a pair of doors, which people walk through
PANES = r.rig["panes"] = []          # every sheet of glass up here, for PixelsBuilding.cs to hang one that breaks
LINES = (("x", -12.525, 0), ("x", 12.525, 1), ("z", 12.525, 2), ("z", 16.795, 3), ("z", -16.795, 4), ("z", -12.525, 5))  # the washing: where along a hall, and which lot
# Where one can walk out of a window: to the rope bridge over the hall with the lift, which starts beside Ceri's door (L1-08) and
# comes out beside Kulvar's (L1-05), and to the catwalk over the south one, from the Keelhouse's (L2-05) to the west side.
WAYS_OUT = {(0, NE, "cut", 2), (0, SE, "cut", 2), (1, SE, "cut", 1), (1, SW, "cut", 1)}
# Other windows that open, and which half of each. Whoever has washing to hang can open the one beside it (see below).
AIRED = {(0, NW, "cut", 2): 1, (0, SW, "cut", 1): -1, (1, NE, "cut", 2): 1, (1, NW, "cut", 1): -1, (1, NE, "x", 0): 1, (1, NW, "x", 0): -1, (1, SE, "x", 0): -1, (1, SW, "x", 0): 1}


def pane(m, x, y, w, h, on=None):
    """A sheet of glass whose middle is at x and y of the bay that m puts in its place. on: the sash it is in."""
    # 6 mm in front of the middle: there the last post of each run ends exactly, and the glass that reaches into it flickered on its end.
    at, out = m @ Vector((x, y, -MID + .006)), m.to_3x3() @ Vector((0, 0, 1))
    PANES.append(dict(at=[round(v, 4) for v in at], yaw=round(math.degrees(math.atan2(out.x, out.z)), 2), size=[round(w, 4), round(h, 4)], on=on))


def lever(p, x, y, z, s, way):
    """A brass handle on a face that looks along way (1 or -1 in z), lying towards s."""
    p.box((.024, .120, .006), (x, y, z + way * .003), "brass", bevel=0)
    p.box((.011, .011, .030), (x, y + .010, z + way * .019), "brass", bevel=0)
    p.box((.100, .013, .010), (x + s * .042, y + .010, z + way * .037), "brass", bevel=.003)


JAMB, MULLION = .034, .050


def casement(p, m, w, half, mat):
    """Half of a bay that opens inwards on hinges beside the post, over a sill, and half that does not. p: what keeps still."""
    W_ = w - POST
    wide = W_ / 2 - JAMB - MULLION / 2
    y0, y1 = SILL + .032, HEAD - .058
    h, s = y1 - y0, -half               # s: from the hinge to the handle

    def still(p):
        for x, thick in ((-(W_ - JAMB) / 2, JAMB), ((W_ - JAMB) / 2, JAMB), (0, MULLION)):
            p.box((thick + (.004 if x else 0), HEAD - .030 - SILL, .086), (x, (HEAD - .030 + SILL) / 2, -MID), mat, bevel=0)
        p.box((W_, .030, .086), (0, HEAD - .043, -MID), mat, bevel=0)
        slab(p, [(-W_ / 2, SILL - .003, -.170), (-W_ / 2, SILL - .003, .012), (-W_ / 2, SILL + .016, .012), (-W_ / 2, SILL + .029, -.050), (-W_ / 2, SILL + .029, -.170)], (W_, 0, 0), "brass_dull")
        rim(p, wide - .064, h - .056, (-half * (MULLION + wide) / 2, (y0 + y1) / 2, -MID), .033, .034, mat + "_gloss" if mat == "verdigris" else "deco_blue_gloss")
        # the bead that it shuts against, or one could see daylight all round it
        rim(p, wide - .014, h - .014, (half * (MULLION + wide) / 2, (y0 + y1) / 2, -MID + .029), .010, .012, mat)
        p.box((.007, .018, .007), (half * (W_ / 2 - JAMB) + s * .30, SILL + .036, -.150), "brass", bevel=0)     # the peg for the stay
    into(p, Matrix.Translation((0, -p.at[1], 0)) @ m, still)
    pane(m, -half * (MULLION + wide) / 2, (y0 + y1) / 2, wide - .044, h - .036)
    yaw = math.degrees(math.atan2(*(m.to_3x3() @ Vector((0, 0, 1))).xz))
    a = r.part("sash", tuple(m @ Vector((half * (W_ / 2 - JAMB), y0, -MID - .024))), (0, yaw, 0), turned=True, loose=True, smooth_angle=40,
               hinge=dict(open=78 * s, axis="y", seconds=1.1, text="Open the window", sound="creak_0"))
    a_mat = "verdigris_gloss" if mat == "verdigris" else "deco_blue_gloss"
    rim(a, wide - .096, h - .096, (s * wide / 2, h / 2, .024), .046, .040, a_mat)
    pane(m, half * (MULLION + wide) / 2, (y0 + y1) / 2, wide - .078, h - .078, a.name)
    lever(a, s * (wide - .026), .98, .004, -s, -1)
    a.box((.30, .014, .006), (s * .25, .030, -.003), "brass", bevel=0)      # the stay, along the bottom until it is wanted
    a.box((.034, .034, .008), (s * .40, .030, -.003), "brass", (0, 0, 45), bevel=0)
    for y in (.20, h - .28):
        a.cyl(.009, .080, (0, y, -.002), "brass", seg=6)
    return a


def glass_doors(p, m, w, mat):
    """A bay with a pair of glass doors in it, that open inwards, over the plinth."""
    W_ = w - POST
    wide = W_ / 2 - JAMB
    y0, y1 = SILL + .012, LINTEL - .058
    h = y1 - y0
    gloss = "verdigris_gloss" if mat == "verdigris" else "deco_blue_gloss"

    def still(p):
        for s in (-1, 1):
            p.box((JAMB + .004, LINTEL - .030 - SILL, .086), (s * (W_ - JAMB) / 2, (LINTEL - .030 + SILL) / 2, -MID), mat, bevel=0)
        p.box((W_, .030, .086), (0, LINTEL - .043, -MID), mat, bevel=0)
        p.box((W_, .012, .200), (0, SILL + .003, -MID), "brass", bevel=.003)
        rim(p, 2 * wide - .014, h - .014, (0, (y0 + y1) / 2, -MID + .029), .010, .012, mat)      # what they shut against
    into(p, Matrix.Translation((0, -p.at[1], 0)) @ m, still)
    yaw = math.degrees(math.atan2(*(m.to_3x3() @ Vector((0, 0, 1))).xz))
    for half in (-1, 1):
        s = -half
        a = r.part("sash_door", tuple(m @ Vector((half * (W_ / 2 - JAMB), y0, -MID - .024))), (0, yaw, 0), turned=True, loose=True, smooth_angle=40,
                   hinge=dict(open=96 * s, axis="y", seconds=1.2, text="Open the glass doors", sound="creak_0"))
        rim(a, wide - .144, h - .164, (s * wide / 2, h / 2, .024), .070, .042, gloss)
        if half > 0:            # one of the two has the strip that covers where they meet
            a.box((.030, h - .010, .010), (s * wide, h / 2, .024 - .0265), gloss, bevel=.003)
        # a solid foot with half a sun on it, both sides
        a.box((wide - .140, .330, .026), (s * wide / 2, .245, .024), gloss, bevel=0)
        a.box((wide - .140, .050, .040), (s * wide / 2, .435, .024), gloss, bevel=0)
        for z, way in ((.0085, -1), (.0395, 1)):
            for k in range(5):
                b = math.radians(-64 + 32 * k)
                a.box((.012, .19 - .018 * abs(k - 2), .010), (s * wide / 2 + math.sin(b) * .165, .105 + math.cos(b) * .165, z), "brass", (0, 0, -math.degrees(b)), bevel=0)
            lever(a, s * (wide - .034), .98, .024 + way * .021, -s, way)
        pane(m, half * wide / 2, y0 + (.450 + h - .072) / 2, wide - .124, h - .072 - .450 + .020, a.name)
        for y in (.20, h / 2, h - .28):
            a.cyl(.010, .080, (0, y, -.002), "brass", seg=6)


def reached(q, side, i, m):
    """Which half of a bay on the first gallery is beside a washing line, if either is: the bay before the post that it is tied to."""
    for along, far, _ in LINES:
        a = 0 if along == "x" else 1
        if along == side and far * q[a] > 0 and abs(abs(far) - FLOORS[0][3][i + 1]) < .01:
            tied_ = (far, L1, 1.97 * q[1]) if a == 0 else (1.97 * q[0], L1, far)
            return 1 if (m.inverted() @ Vector(tied_)).x > 0 else -1


count = 0
for floor, (y, glass, away, posts, mat, ends) in enumerate(FLOORS):
    bars = r.part("window_bars", (0, y, 0), lm=0)
    p = r.part("flower_boxes", (0, y, 0), smooth_angle=30, lm=0, floats=True)
    g = r.part("flowers", (0, y, 0), loose=True, floats=True)
    for half in ((NW, SE), (NE, SW)):
        for q in half:
            # The short bays at either end of a run, and of a cut corner, get the rail and no bars.
            stub = []
            for a, b in ((ends[0], posts[0]), (posts[-1], ends[1])):
                stub += [((a + b) / 2 * q[0], glass * q[1], 0, -q[1], b - a), (glass * q[0], (a + b) / 2 * q[1], -q[0], 0, b - a)]
            k_ = 1 / math.sqrt(2)
            for a, b in ((-5.133, CUT[0]), (CUT[-1], 5.133)):
                c = (a + b) / 2
                stub.append(((away + c) * k_ * q[0], (away - c) * k_ * q[1], -k_ * q[0], -k_ * q[1], b - a))
            for x, z, dx, dz, w in stub:
                m = place((x, y, z), (0, math.degrees(math.atan2(dx, dz)), 0))
                into(bars, Matrix.Translation((0, -y, 0)) @ m, lambda p: p.box((w - .05, .060, .050), (0, HEAD, -MID), mat, bevel=0))
                pane(m, 0, (.440 + HEAD) / 2, w, HEAD - .440)
                pane(m, 0, (HEAD + TOPS) / 2, w, TOPS - HEAD)
            seen = {"x": 0, "z": 0, "cut": 0}
            for side, m, w in bays_of(q, floor):
                here = Matrix.Translation((0, -y, 0)) @ m
                i = seen[side]
                seen[side] += 1
                which = (floor, q, side, i)
                over = LINTEL if which in WAYS_OUT else HEAD
                def bay(p):
                    p.box((w - .10, .060, .050), (0, over, -MID), mat, bevel=0)
                    for s in (-1, 1):
                        p.box((.040, 3.072 - over - .030, .040), (s * (w - .10) / 6, (3.072 + over + .030) / 2, -MID), mat, bevel=0)
                into(bars, here, bay)
                pane(m, 0, (over + TOPS) / 2, w, TOPS - over)
                opens = AIRED.get(which) or floor == 0 and side != "cut" and reached(q, side, i, m)
                if which in WAYS_OUT:
                    glass_doors(bars, m, w, mat)
                    continue
                if opens:
                    casement(bars, m, w, opens, mat)
                else:
                    pane(m, 0, (.440 + HEAD) / 2, w, HEAD - .440)
                if (floor == 0 and (side == "cut" or i in (0, 2))) or (floor == 1 and ((side == "cut" and i in (1, 2)) or side != "cut" and i in (0, 3))):
                    count += 1
                    n_p, n_g = len(p.bm.verts), len(g.bm.verts)
                    flower_box(p, g, w - .42, (.55 if side == "cut" else .75) if floor == 0 else (1.9 if side == "cut" else 1.25), count, (2 if side == "cut" and (floor, q, "cut", 2) in WAYS_OUT else 1) if floor == 0 else 0)
                    for part, n in ((p, n_p), (g, n_g)):
                        for v in itertools.islice(part.bm.verts, n, None):
                            v.co = here @ v.co

# -- a cove where the walls upstairs stand ------------------------------------------------------------------------------------------
# Their base hangs 45 mm out of the ceiling below, and showed as a black line with no reason. w: how far the line of it is
# from the middle of an arm, c: from the middle of the hall, where the line turns. It leaves the base and meets the ceiling at an
# angle: where it came in level with the ceiling the two flickered, all the way round both galleries.
co = r.part("cove", (0, 0, 0))
for w, c, low in ((2.260, 9.396, 4.660), (1.460, 8.596, 9.160)):
    for qx, qz in (NW, NE, SE, SW):
        def edge(i, d):
            return ((20, w + d), (c + .4142 * d, w + d), (w + d, c + .4142 * d), (w + d, 20))[i]
        for i in range(3):
            def strip(u, v, i=i):
                t = math.radians(25 + 25 * v)
                d, y = .10 * (math.cos(math.radians(25)) - math.cos(t)) - .002, low + .1223 * (math.sin(t) - math.sin(math.radians(25)))
                u = u if qx * qz > 0 else 1 - u
                (ax, az), (bx, bz) = edge(i, d), edge(i + 1, d)
                return qx * (ax + (bx - ax) * u), y, qz * (az + (bz - az) * u)
            co.sheet(strip, 1, 2, "ivory")
# Pixel's first gallery has two ceilings in one place where its corners stand, over the ground floor. This covers both.
for qx, qz in (NW, NE, SE, SW):
    for swap in (False, True):
        patch = [(4.160, 10.160), (4.160, 10.650), (5.046, 11.016), (5.690, 10.372), (4.490, 9.852)]
        co.prism([(z * qx, x * qz) if swap else (x * qx, z * qz) for x, z in patch], .024, (0, 4.682, 0), "ivory", bevel=0)

# -- pictures between the front doors ----------------------------------------------------------------------------------------------
r.mat("prints", "#ffffff", tex="prints_x", relief=False, gloss=.35)


def print_(p, x, y, w, k, mat, tilt=0):
    """Print k of the sixteen on the sheet, w wide, on the wall at z = 0 and facing +z."""
    b = .030 + .022 * w
    a = w / 2
    p.sweep([(0, .005), (0, .024), (b, .017), (b, 0)], [(-a, a, 0), (-a, -a, 0), (a, -a, 0), (a, a, 0)], mat, up=(0, 0, 1), closed=True, at=(x, y, 0), rot=(0, 0, tilt))
    p.card(w + .004, w + .004, (x, y, .007), "prints", (0, 0, tilt), uv_box=(k % 4 / 4 + .002, 1 - (k // 4 + 1) / 4 + .002, k % 4 / 4 + .248, 1 - k // 4 / 4 - .002))


# How each place is hung: sizes and where, from its middle. Some have nothing. Somebody has brushed past one or two.
HANGS = (((0, 0, .74),), ((-.31, .02, .46), (.31, .02, .46)), (), ((0, .25, .42), (0, -.29, .42)), ((-.20, 0, .62), (.40, .15, .32), (.40, -.23, .32)), ((0, 0, .58),), ())
order = [3, 10, 0, 8, 5, 12, 2, 15, 9, 7, 4, 13, 1, 11, 14, 6]
PRINTS = ("Sun over blue hills", "Mountains in lines", "Half a fan", "Hare by moonlight", "Fern", "Sun over the waves", "Blue triangles", "Cubes",
          "Umbrella in the rain", "Cup of tea", "Violet hills by night", "Gold triangles", "Nine hares", "Green rings", "Crossed lines", "Sunset over red hills")
hung = place_ = 0
for n, y0 in (("1", L1), ("2", L2)):
    p = r.part("prints", (0, y0, 0), lm=.5)
    for name, (at, yaw) in DOORS.items():
        if name[1] != n:
            continue
        out = -.104 if abs(abs(at[0]) - abs(at[2])) < .1 else -.100
        letters = iter("abcdefgh")
        for s in (-1, 1):
            def wall(p):
                global hung
                for x, y, w in HANGS[place_ * 3 % 7]:
                    tilt = (0, 0, 0, 1.6, 0, 0, -2.2, 0, 0)[hung % 9]
                    print_(p, x, y, w, order[hung % 16], ("brass", "walnut", "ink", "brass_dull")[place_ % 4], tilt)
                    q = place((at[0], y0, at[2]), (0, yaw, 0)) @ place((s * 2.75, 1.66, out), (0, 180, 0)) @ Vector((x, y, .007))
                    r.spot("art", tuple(q), (0, yaw + 180, tilt), name=f"print {name.lower().replace('-', ' ')} {next(letters)}", size=[w, w], framed=False, title=PRINTS[order[hung % 16]])
                    hung += 1
            into(p, place((at[0], 0, at[2]), (0, yaw, 0)) @ place((s * 2.75, 1.66, out), (0, 180, 0)), wall)
            place_ += 1

# -- the stairs ----------------------------------------------------------------------------------------------------------------------
# They climb at x > 0, turn on a landing in front of a wall that had nothing on it, and come back at x < 0, round a wall that
# was nearly black. At the other end of the hall the same, turned about. Half a moon shows from below, and all of it halfway.
for floor in (G, L1):
    st = r.part("stairs", (0, floor, 0), smooth_angle=40)
    br_ = r.part("stair_rail", (0, floor, 0), smooth_angle=40, lm=0)     # brass is only what it mirrors
    for yaw in (0, 180):
        half, climb = floor + 2.25, .1875 / .33
        before = [(p, len(p.bm.verts)) for p in (st, br_)]
        for s in (-1, 1):
            st.box((.012, 4.30 if floor < L1 else 4.42, 3.80), (s * .102, 2.16 if floor < L1 else 2.22, 24.62), "board", bevel=0, colour="#e2d6c2")
        up = lambda z: .1875 + climb * (z - 22.6) + .90                     # over the noses of the steps, going up to the landing
        back = lambda z: 2.25 + .1875 + climb * (26.56 - z) + .90
        rail = [(.185, up(22.72), 22.72), (.185, up(26.44), 26.44), (.185, up(26.50), 26.62), (.12, up(26.52), 26.72), (-.12, up(26.52), 26.72), (-.185, up(26.54), 26.62), (-.185, back(26.40), 26.40), (-.185, back(22.72), 22.72)]
        br_.tube(rail, .021, "brass", 7, _smooth=True)
        for z in (23.1, 24.6, 26.1):
            br_.tube([(.185, up(z) - .012, z), (.185, up(z) - .065, z), (.10, up(z) - .085, z)], .008, "brass", 4, caps=False)
            y, top = back(z), 4.50 if floor == L1 else 99
            # The wall stops at the top floor, and from there on the rail stands on it.
            br_.tube([(-.185, y - .012, z), (-.185, y - .065, z), (-.10, y - .085, z)] if y < top else [(-.185, y - .012, z), (-.185, y - .10, z), (-.08, y - .20, z), (-.08, 4.40, z)], .008 if y < top else .012, "brass", 4, caps=False)
        moon = place((0, 2.25 + 1.95, 28.855))
        br_.lathe([(1.25, 0), (1.245, .036), (1.19, .036), (1.19, .010)], tuple(moon.translation), "brass", 36, (-90, 0, 0), caps=False)
        st.lathe([(1.20, .012), (0, .013)], tuple(moon.translation), "moon", 36, (-90, 0, 0), caps=False, colour="#ffffff")
        for x, y, q, c in ((-.42, .38, .26, "#eee3c4"), (.30, .62, .15, "#f2e8ce"), (.55, -.10, .30, "#ebdfbd"), (-.62, -.35, .17, "#f2e8ce"), (.02, -.62, .22, "#eee3c4")):
            st.lathe([(q, 0), (0, .0010)], (x, 4.20 + y, 28.839), "moon", 12, (-90, 0, 0), caps=False, colour=c)
        for i, (x, y) in enumerate(((-1.92, 3.55), (1.75, 5.62), (-1.62, 5.55), (2.02, 3.20), (-2.02, 4.72), (1.98, 4.62))):
            q = .055 + .030 * (i * 7 % 3)
            tips = [(x + math.sin(a) * q * (1, .44)[k % 2], y + math.cos(a) * q * (1, .44)[k % 2], 28.858) for k in range(10) for a in (math.radians(36 * k + 11 * i),)]
            br_.mesh([(x, y, 28.838), *tips], [(0, 1 + k, 1 + (k + 1) % 10) for k in range(10)], "brass", closed=False, smooth=False)
        for p, n in before:
            for v in itertools.islice(p.bm.verts, n, None):
                v.co = place((0, 0, 0), (0, yaw, 0)) @ v.co

# -- somebody's washing --------------------------------------------------------------------------------------------------------
# On a line that goes round a pulley at either end, from post to post across the halls, over everybody's heads and within reach
# of the windows beside them. All the cloth is one mesh with one material, and the wind is in the shader (vertex alpha is how far
# down the cloth one is), so a line full costs what a rug does.
sway_ = lambda c: max(0, min(1, -c.y / .9))


def rag(p, x, point, nu, nv, colour):
    """A piece of cloth, both sides of it, hung from a line along x whose y here is 0."""
    p.sheet(point, nu, nv, "washing", colour=colour, sway=sway_)


def limb(p, x, rings, colour, seg=6):
    """A sleeve, a leg or a sock: rings of (x, y, z, half width, half depth, degrees that it leans), top to bottom."""
    n = len(rings) - 1
    def point(u, v):
        cx, cy, cz, a, b, lean = rings[round(v * n)]
        t, e = -2 * math.pi * u, math.radians(lean)
        return x + cx + a * math.cos(t) * math.cos(e), cy + a * math.cos(t) * math.sin(e), cz + b * math.sin(t)
    p.sheet(point, seg, n, "washing", colour=colour, sway=sway_)


def peg(p, x, y=0, turn=0):
    """The split sort: a head, and two legs astride the line."""
    p.box((.013, .078, .044), (x, y - .016, 0), "oak", (0, turn, 0), bevel=0, taper=.72)


ACROSS = (-1, -.68, -.34, -.17, 0, .17, .34, .68, 1)


def garment(p, x, bands, long, wide, hung, sleeves=None, collar=None, k=0, neck=.055, deep=.045, trim=None):
    """A shirt, a jumper or the top of a frock, made as one is made: a front and a back, sewn at the sides and the shoulders, with a
    hole for the neck and sleeves let in. bands: (from, to, colour) down it, 0 to 1. hung: by the "hem", which leaves no marks and
    is upside down, by the "shoulders", or on a "hanger". sleeves: how long. collar: its colour, and then it has buttons too."""
    top = {"hem": -long, "shoulders": .012, "hanger": -.110}[hung]
    flip = hung == "hem"

    def put(gx, down, gz):
        """From the garment, measured from the top of its shoulders, to the line."""
        if flip:
            y = -(long - down)
            y -= .030 * max(0, 1 - (gx / (wide * .36)) ** 2) * max(0, (down - long * .55) / (long * .45)) ** 2       # it sags between the pegs
        else:
            y = top - down
            if hung == "shoulders":
                y -= .035 * max(0, 1 - (gx / (wide * .34)) ** 2) * max(0, 1 - down / long)
        return Vector((x + gx, y, gz))

    def body(s, v, front):
        shoulder, hem = wide * .42, wide * .5
        g = s * (shoulder + (hem * .94 - shoulder) * min(1, v / .22) + hem * .06 * v)
        fall = 0 if abs(s) <= .34 else .062 * (abs(s) - .34) / .66
        dip = (.082 if front else .014) * (1 - (s / .34) ** 2) if abs(s) < .34 else 0
        t = fall + dip
        fold = .011 * math.sin(s * 8 + k) * (.3 + v) + .007 * math.sin(s * 17 + 2 * k) * v
        z = (deep * (.55 + .45 * min(1, v * 4)) * math.sqrt(max(0, 1 - s * s))) * (1 if front else -1) + fold
        return g, t + (long - t) * v, z
    for front in (True, False):
        for a, b, c in bands:
            n = max(1, round((b - a) * 3.4))
            rag(p, x, lambda u, v, a=a, b=b, front=front: put(*body(ACROSS[round(u * 8)], a + (b - a) * v, front)), 8, n, c)
    if sleeves:
        c = bands[0][2] if trim is None or sleeves > .3 else trim
        for s in (-1, 1):
            e = wide * .42
            if flip:            # they fall past the shoulders, which are at the bottom
                y = -long
                rings = [(s * (e + .012), y + .200, 0, .020, deep * .5, 0), (s * (e - .010), y + .085, .004, .078, deep, s * 24), (s * (e - .004), y - .030, .010, .080, deep * .9, s * 8)]
                rings += [(s * (e + .004 - .10 * t * sleeves), y - .03 - (sleeves - .13) * t, .012 + .02 * math.sin(3 * t + k), .078 - .026 * t, .040 - .010 * t, 0) for t in ((.5, 1) if sleeves > .3 else (1,))]
            else:
                y = top
                rings = [(s * (e - .030), y - .046, 0, .018, .020, -s * 20), (s * (e + .018), y - .105, 0, .070, deep * .95, s * 12), (s * (e + .046), y - .205, .004, .074, deep, s * 14)]
                rings += [(s * (e + .052 + .10 * t * sleeves), y - .205 - (sleeves - .14) * t, .008 + .02 * math.sin(3 * t + k + s), .072 - .022 * t, .042 - .010 * t, s * 6) for t in ((.5, 1) if sleeves > .3 else (1,))]
            limb(p, x, rings, c)
            if sleeves > .3:    # a cuff
                cx, cy, cz, a, b, lean = rings[-1]
                limb(p, x, [(cx, cy + .012, cz, a + .008, b + .008, lean), (cx, cy - .052, cz, a + .005, b + .006, lean)], collar or trim or c)
    n_ = wide * .42 * .34
    if collar:
        # A stand, and the fall over it, open at the front with a point each side.
        def fold(u, v):
            a = math.radians(-164 + 328 * u)            # 0 is the back of the neck
            j = round(v * 2)
            out, up = (.000, .010, .026)[j], (0, .034, -.022 - .030 * abs(2 * u - 1) ** 3)[j]
            g, z = math.sin(a) * (n_ + .004 + out), -math.cos(a) * (deep * .55 + .010 + out)
            low = .014 + .068 * max(0, -math.cos(a)) ** 1.6
            return put(g, low - up, z)
        rag(p, x, fold, 8, 2, collar)
        # The strip the buttons are on, the buttons, and a pocket.
        def front(g, v):
            _, down, z = body(0, v, True)
            return put(g, down, z + .008)
        rag(p, x, lambda u, v: front((u - .5) * .034, .02 + .97 * v), 1, 5, collar)
        for i in range(6):
            q = front(0, .05 + .165 * i)
            p.lathe([(.0075, 0), (0, .003)], (q.x, q.y, q.z + .001), "washing", 6, (90, 0, 0), caps=False, colour="#3a3f4c", sway=sway_(q))
        def pocket(u, v):
            g, down, z = body(-.60 + .38 * u, .20 + .16 * v, True)
            return put(g, down, z + .007)
        rag(p, x, pocket, 2, 1, collar)
    elif trim:
        def band(u, v):         # the ribbing round a neck without a collar
            a = 2 * math.pi * u
            g = math.sin(a) * (n_ - .012 * v)
            z = -math.cos(a) * deep * .5
            low = (.082 if z > 0 else .014) * abs(math.cos(a)) ** 1.3
            return put(g, low - .018 * v, z - .006 * math.cos(a))
        rag(p, x, band, 10, 1, trim)
    if hung == "hanger":
        e = wide * .40
        p.tube([(x + a, top - b, 0) for a, b in ((-e, .070), (0, -.030), (e, .070), (-e, .070))], .0035, "steel", seg=3, caps=False)
        p.tube([(x + a, b, 0) for a, b in ((0, top + .030), (0, -.062), (.024, -.046), (.030, -.012), (.014, .008), (-.008, .006))], .0030, "steel", seg=4, caps=False)
    else:
        for s in (-1, 1):
            peg(p, x + s * wide * (.40 if flip else .35), 0 if flip else -.004)


def trousers(p, x, c, k, dark):
    """By the waist: a yoke, and two legs."""
    limb(p, x, [(0, -.004, 0, .214, .036, 0), (0, -.044, 0, .217, .042, 0)], dark, 8)
    limb(p, x, [(0, -.040, 0, .209, .034, 0), (0, -.150, 0, .226, .056, 0), (0, -.292, 0, .243, .062, 0)], c, 8)
    for s in (-1, 1):
        w = lambda t: .012 * math.sin(3 * t + k + s)
        limb(p, x, [(s * .116, -.255, 0, .108, .044, 0), (s * .124, -.52, w(.5), .106, .046, 0), (s * .130, -.80, w(1), .097, .042, 0), (s * .134, -1.02, w(1.5), .094, .044, 0)], c)
        limb(p, x, [(s * .134, -.985, w(1.4), .103, .054, 0), (s * .1345, -1.028, w(1.5), .102, .053, 0)], dark)       # turned up
        rag(p, x, lambda u, v, s=s: (x + s * (.095 + .095 * u), -.070 - .100 * v - .05 * u, .069 - .034 * u * u), 1, 1, dark)       # a pocket
        peg(p, x + s * .165)
    rag(p, x, lambda u, v: (x + .012 * u, -.050 - .16 * v, .0655 - .004 * (1 - v)), 1, 1, dark)


def frock(p, x, c, k, trim):
    """By its straps, with a good deal of skirt."""
    line = ((0, .118, .030), (.18, .128, .040), (.34, .118, .036), (.55, .200, .075), (.80, .285, .105), (1, .345, .125))
    for front in (1, -1):
        def point(u, v, front=front):
            j = round(v * 5)
            t, w, d = line[j]
            s = math.sin((u - .5) * math.pi)
            pleat = math.cos(u * math.pi * 7 + k) * .034 * max(0, t - .34) * 1.5
            dip = (.05 if front > 0 else .02) * (1 - s * s) if j == 0 else 0
            return x + s * w + pleat * .3, -.115 - .82 * t - dip, front * (d * math.sqrt(max(0, 1 - s * s)) + pleat * (1 - s * s))
        def border(u, v, front=front):
            a, b, z = point(u, 1)
            return a, b - .035 * v, z
        rag(p, x, point, 10, 5, c)
        rag(p, x, border, 10, 1, trim)
    for s in (-1, 1):
        for z in (-1, 1):
            rag(p, x, lambda u, v, s=s, z=z: (x + s * (.082 + .026 * u + .002 * v), -.125 * v + .004, z * (.004 + .024 * v)), 1, 1, c)
        peg(p, x + s * .095)
    limb(p, x, [(0, -.378, 0, .130, .049, 0), (0, -.412, 0, .132, .051, 0)], trim, 8)
    # Piping along the neck, buttons down to the belt, a pocket on the skirt, and a second row above the hem.
    for front in (1, -1):
        def neck(u, v, front=front):
            s = math.sin((u - .5) * math.pi)
            return x + s * .119, -.112 - (.05 if front > 0 else .02) * (1 - s * s) - .014 * v, front * (.030 * math.sqrt(max(0, 1 - s * s)) + .006)
        rag(p, x, neck, 10, 1, trim)

        def row(u, v, front=front):
            s, t = math.sin((u - .5) * math.pi), .885 + .025 * v
            j = (t - .80) / .20
            w, d, pleat = .285 + .06 * j, .105 + .02 * j, math.cos(u * math.pi * 7 + k) * .034 * (t - .34) * 1.5
            return x + s * w + pleat * .3, -.115 - .82 * t, front * (d * math.sqrt(max(0, 1 - s * s)) + pleat * (1 - s * s) + .007)
        rag(p, x, row, 10, 1, trim)
    for i in range(4):
        y = -.200 - .050 * i
        p.lathe([(.0085, 0), (.006, .0035), (0, .004)], (x, y, .041), "washing", 7, (90, 0, 0), caps=False, colour=trim, sway=sway_(Vector((0, y, 0))))


def towel(p, x, wide, long, bands, k):
    """Over the line, with a short end behind. bands: (from, to, colour), from the line down the front."""
    def hang(s, d):
        z = (.024 * math.sin(s * 4.2 + k) + .012 * math.sin(s * 9 + k * 2)) * min(1, d / .3) + .012 * math.sin(d * 6 + k) * min(1, d * 3)
        return x + s * wide / 2 * (1 - .03 * math.sin(d * 3)), .008 - .014 * (1 - s * s) - d, .009 + z

    def behind(u, v):
        a, b, z = hang(2 * u - 1, .17 * v)
        return x + (a - x) * .955, b, .009 - .018 * min(1, v * 9) + (z - .009) - .004 * v      # a little in from the edges of the front, and it moves with it
    for a, b, c in bands:
        rag(p, x, lambda u, v, a=a, b=b: hang(2 * u - 1, long * (a + (b - a) * v)), 6, max(1, round((b - a) * 4)), c)
    rag(p, x, behind, 6, 2, bands[0][2])
    for s in (-1, 1):
        peg(p, x + s * wide * .40, .004)


def sock(p, x, c, tip, s, k):
    """By the cuff. s: which way the foot goes."""
    path = [(0, .002, 0), (0, -.095, 0), (0, -.185, 0), (.008, -.245, 24), (.040, -.288, 62), (.098, -.302, 84), (.142, -.304, 88), (.156, -.304, 90)]
    size = (.043, .040, .041, .047, .045, .040, .034, .012)
    rings = [(s * a, y, .006 * math.sin(k + 3 * i), w, w * .42, s * min(e, 88)) for i, ((a, y, e), w) in enumerate(zip(path, size))]
    for part_, col in ((rings[:2], tip), (rings[1:6], c), (rings[5:], tip)):
        limb(p, x, part_, col, 6)
    peg(p, x)


WHITE_, OAT, BRICKY, SEAGREEN, OCHRE, ROSE_, MOSSY, DENIM = "#f4efe4", "#e6d8ba", "#c8573f", "#5f93a8", "#e9c46c", "#e58fb0", "#2c7a5e", "#3e6f96"
plain = lambda c: ((0, 1, c),)
barred = lambda a, b, *at: tuple((lo, hi, b if i % 2 else a) for i, (lo, hi) in enumerate(zip((0, *at), (*at, 1))))
# What is on each line, from its left: how much room it wants, and the thing.
WASH = (
    ((.66, lambda p, x, k: garment(p, x, plain(WHITE_), .72, .56, "hanger", .60, "#cfdfe8", k)), (.17, lambda p, x, k: sock(p, x, BRICKY, WHITE_, 1, k)), (.20, lambda p, x, k: sock(p, x + .02, BRICKY, WHITE_, 1, k)),
     (.56, lambda p, x, k: garment(p, x, plain(ROSE_), .66, .52, "hem", .24, trim="#c56d8f", k=k)), (.60, lambda p, x, k: towel(p, x, .56, .82, barred(OAT, MOSSY, .74, .80, .84, .90), k))),
    ((.46, lambda p, x, k: trousers(p, x, DENIM, k, "#2c5274")), (.60, lambda p, x, k: garment(p, x, barred(WHITE_, MOSSY, .20, .30, .40, .50, .60, .70), .64, .52, "shoulders", .22, trim=MOSSY, k=k)),
     (.72, lambda p, x, k: towel(p, x, .70, .90, barred(OCHRE, WHITE_, .80, .86), k)), (.58, lambda p, x, k: garment(p, x, plain(SEAGREEN), .70, .54, "hanger", .60, "#4b7a8d", k))),
    ((.44, lambda p, x, k: towel(p, x, .42, .50, barred(WHITE_, BRICKY, .12, .18, .24, .30, .76, .82, .88, .94), k)), (.58, lambda p, x, k: garment(p, x, plain(OAT), .70, .54, "shoulders", .58, WHITE_, k)),
     (.72, lambda p, x, k: frock(p, x, BRICKY, k, "#efc9a0")), (.16, lambda p, x, k: sock(p, x, MOSSY, OCHRE, -1, k)), (.24, lambda p, x, k: sock(p, x + .04, MOSSY, OCHRE, -1, k))),
    ((.62, lambda p, x, k: garment(p, x, barred(OCHRE, BRICKY, .22, .30, .34, .42), .62, .56, "shoulders", .54, trim=BRICKY, k=k, deep=.062)), (.46, lambda p, x, k: trousers(p, x, "#b9a37c", k, "#94805c")),
     (.60, lambda p, x, k: towel(p, x, .56, .80, plain("#cfe6da"), k)), (.64, lambda p, x, k: garment(p, x, plain("#a9c6b4"), .72, .54, "hanger", .60, WHITE_, k))),
    ((.72, lambda p, x, k: towel(p, x, .70, .88, barred(WHITE_, DENIM, .10, .20, .30, .40, .50, .60, .70, .80, .90), k)), (.54, lambda p, x, k: garment(p, x, plain(BRICKY), .62, .50, "shoulders", .22, trim=OAT, k=k)),
     (.16, lambda p, x, k: sock(p, x, OCHRE, DENIM, 1, k)), (.20, lambda p, x, k: sock(p, x + .02, OCHRE, DENIM, 1, k)), (.58, lambda p, x, k: garment(p, x, plain(WHITE_), .70, .54, "hanger", .60, ROSE_, k))),
    ((.66, lambda p, x, k: garment(p, x, barred(WHITE_, DENIM, .16, .22, .32, .38, .48, .54, .64, .70, .80, .86), .72, .56, "hanger", .60, DENIM, k)), (.70, lambda p, x, k: frock(p, x, MOSSY, k, OCHRE)),
     (.44, lambda p, x, k: towel(p, x, .42, .48, plain(OCHRE), k)), (.62, lambda p, x, k: garment(p, x, barred(ROSE_, WHITE_, .30, .36, .40, .46), .62, .54, "shoulders", .54, trim=WHITE_, k=k, deep=.062))),
)
wa = r.part("washing", (0, L1, 0), loose=True, floats=True, smooth_angle=70)
for along, far, lot in LINES:
    def rope(p):
        half, high, wheel = 1.800, 2.080, .045
        sag = lambda x: high - .13 * (1 - (x / half) ** 2)
        for up in (-1, 1):      # it goes round, so that all of it can be reached from either end
            p.tube([(half * t / 6, sag(half * t / 6) if up < 0 else high + 2 * wheel - .07 * (1 - (t / 6) ** 2), 0) for t in range(-6, 7, 2)], .0055, "rope", seg=4, caps=False)
        for s in (-1, 1):
            c = (s * half, high + wheel, 0)
            p.lathe([(wheel + .008, -.012), (wheel - .002, -.004), (wheel - .002, .004), (wheel + .008, .012)], c, "steel", 14, (90, 0, 0))
            for z in (-.017, .017):
                p.box((.110, .022, .004), (c[0] + s * .045, c[1], z), "brass_dull", bevel=0)
            p.box((.012, .090, .070), (s * 1.902, c[1], 0), "brass_dull", bevel=0)
        gap = (2 * 1.52 - sum(w for w, _ in WASH[lot])) / (len(WASH[lot]) - 1)
        x = -1.52
        for k, (wide, hang) in enumerate(WASH[lot]):
            m_ = len(p.bm.verts)
            mid = x + wide / 2
            hang(p, mid, lot * 3 + k)
            for v in itertools.islice(p.bm.verts, m_, None):
                # Each end is on the line where the line is; lower down it hangs straight.
                v.co.y += sag(mid) - .002 + .26 * mid / half ** 2 * (v.co.x - mid) * max(0, min(1, 1 + v.co.y / .5))
            x += wide + gap
    into(wa, place((far, 0, 0) if along == "x" else (0, 0, far), (0, 90 if along == "x" else 0, 0)), rope)


# -- two ways across -------------------------------------------------------------------------------------------------------------
# A rope bridge from the first gallery over the hall with the lift, and a catwalk from the second over the south one. Each begins and ends
# at a pair of glass doors in the cut corners, so it is made as half of one: x across the hall, z along it from the middle of the
# building, y from the gallery's floor. Neither moves, whoever walks on it: only what hangs from it does.
DECK_ = .462                         # level with the doors' sill, which stands on Pixel's plinth


def clipped(poly, a, b, c):
    """What is left of a polygon where a x + b z >= c."""
    out = []
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        s0, s1 = a * x0 + b * z0 - c, a * x1 + b * z1 - c
        if s0 >= 0:
            out.append((x0, z0))
        if s0 * s1 < 0:
            t = s0 / (s0 - s1)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def fence(yaw, y, points, high):
    """A wall nobody sees, along points, so that nobody falls off."""
    m = place((0, y, 0), (0, yaw, 0))
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        way = b - a
        turn = math.degrees(math.atan2(-way.z, way.x))
        tilt = math.degrees(math.asin(way.y / way.length))
        r.collider((way.length + .02, high, .04), tuple(m @ ((a + b) / 2 + Vector((0, high / 2, 0)))), (0, yaw + turn, tilt))


def steps_up(p, floor, q, i, tread, riser):
    """Two steps inside, up to the sill, and struts outside, under the landing."""
    y = FLOORS[floor][0]
    m = [m for side, m, _ in bays_of(q, floor) if side == "cut"][i]

    def make(p):
        for k, (top, back) in enumerate(((.315, -.242), (.158, -.532))):
            p.box((1.50, top - .024, .290 if k else .286), (0, (top - .024) / 2 + .001, back - .145), riser, bevel=0)
            p.box((1.54, .024, .306), (0, top - .012, back - .149 if k else back - .150), tread, bevel=.006)
            p.box((1.542, .010, .016), (0, top - .013, back - .304), "brass", bevel=0)
    into(p, Matrix.Translation((0, -y, 0)) @ m, make)
    return Matrix.Translation((0, -y, 0)) @ m


# The rope bridge. S: how much it sags. U0, U1: its sides. E: where it begins, from the middle.
S, U0, U1, E = .36, 5.45, 6.55, 3.85
EAST = place((0, 0, 0), (0, 90, 0))
dip = lambda x: DECK_ - S * (1 - min(1, abs(x) / E) ** 2)
hand = lambda x: DECK_ + 1.0 - (S + .07) * (1 - min(1, abs(x) / (E + .05)) ** 2)
LAND = [(5.47, 5.586), (5.20, 5.36), (E, 5.36), (E, 6.64), (4.13, 6.93)]
rb = r.part("rope_bridge", (0, L1, 0), floats=True, smooth_angle=40)
rl = r.part("bridge_landings", (0, L1, 0), solid=True, floats=True, smooth_angle=40)
knots = r.part("bridge_ends", (0, L1, 0), loose=True, floats=True, smooth_angle=70)


def rope(p, points, rad, seg=6, **kw):
    p.tube(points, rad, "rope", seg=seg, caps=False, _smooth=True, **kw)


def bound(p, x, y, z, rad):
    """Rope taken three times round a post."""
    p.lathe([(rad, -.036), (rad + .019, -.024), (rad + .006, -.012), (rad + .019, 0), (rad + .006, .012), (rad + .019, .024), (rad, .036)], (x, y, z), "rope", 8, caps=False)


def bridge(p):
    n = 33
    pitch = 2 * E / n
    for i in range(n):          # no two of them alike
        x = -E + pitch * (i + .5)
        slope = math.degrees(math.atan(2 * S * x / E ** 2))
        w, long = rng.uniform(.165, .198), rng.uniform(1.00, 1.13)
        at, rot = (x, dip(x) - .017, (U0 + U1) / 2 + rng.uniform(-.02, .02)), (rng.uniform(-.8, .8), rng.uniform(-1.8, 1.8), slope)
        # Planed only where feet go: nobody sees from the floor below whether the other side was.
        b, wood, lay = bmesh.new(), "planks_dark" if rng.random() < .35 else "planks", {}
        bmesh.ops.create_cube(b, size=1)
        b.transform(Matrix.Diagonal((w, .032, long, 1)))
        flat = b.faces.layers.int.verify()
        for g in b.faces:
            g[flat] = 1
        for g in bmesh.ops.bevel(b, geom=[e for e in b.edges if all(v.co.y > 0 for v in e.verts)], offset=.005, segments=1, profile=.6, affect="EDGES")["faces"]:
            g[flat] = 2
        p._planar(b, wood, at, lay, sticks=True)
        p._take(b, wood, place(at, rot), **lay)
        if i == 12:             # one that split, with a new piece over it and the nails still bright
            k = place(at, rot)
            p.box((.120, .018, .52), tuple(k @ Vector((.006, .0262, .10))), "oak", rot, bevel=.004)
            for dx, dz in ((-.035, -.12), (.040, -.09), (-.030, .31), (.036, .33)):
                p.lathe([(.007, 0), (.005, .003), (0, .004)], tuple(k @ Vector((dx, .0350, dz))), "steel", 6, rot, caps=False)
        for z in (U0 + .17, U1 - .17):      # each is lashed to both of the ropes under it
            p.box((.024, .078, .058), (x, dip(x) - .023, z), "rope", (0, 0, slope), bevel=0)
    xs = [-E + 2 * E * i / 16 for i in range(17)]
    for z in (U0 + .17, U1 - .17):
        rope(p, [(x, dip(x) - .056, z) for x in xs], .022)
    for z in (U0 - .02, U1 + .02):
        rope(p, [(x, hand(x), z) for x in xs], .020)
        rope(p, [(x, (hand(x) + dip(x)) / 2 + .03, z) for x in xs], .012, 5)
        rope(p, [(x, dip(x) + .020, z) for x in xs], .012, 5)
        for i in range(36):     # and laced, so that nothing small goes through
            a, b = (-E + 2 * E * k / 36 for k in (i, i + 1))
            one, two = ((a, hand(a), z), (b, dip(b) + .02, z)) if i % 2 == 0 else ((a, dip(a) + .02, z), (b, hand(b), z))
            p.tube([one, two], .0055, "rope", seg=3, caps=False)
    for s in (-1, 1):
        A, B, C_, D = (s * 5.32, 5.555), (s * (E + .06), U0 - .03), (s * (E + .06), U1 + .05), (s * 4.235, 6.84)
        for x, z in (A, B, C_, D):
            big = (x, z) in (B, C_)
            foot = DECK_ - (.30 if big else .02)
            top = DECK_ + (1.16 if big else 1.06)
            p.lathe([(.046, foot), (.046, foot + .02), (.038, foot + .05), (.036, top - .08), (.044, top - .07), (.044, top - .05), (.030, top - .035), (.040, top), (.030, top + .028), (0, top + .038)], (x, 0, z), "walnut", 8, caps=False)
            p.lathe([(.062, DECK_ + .001), (.060, DECK_ + .012), (.046, DECK_ + .020)], (x, 0, z), "brass", 12, caps=False)
            for h in (1.0, .5):
                bound(p, x, DECK_ + h, z, .036)
        for one, two in ((A, B), (C_, D)):
            for h, rad in ((1.0, .020), (.5, .012), (.06, .012)):
                mid = tuple((a + b) / 2 for a, b in zip(one, two))
                rope(p, [(one[0], DECK_ + h, one[1]), (mid[0], DECK_ + h - (.05 if h > .1 else 0), mid[1]), (two[0], DECK_ + h, two[1])], rad)


def landing(p, boards, rim_):
    for s in (-1, 1):
        poly = [(s * x, z) for x, z in LAND]
        # boards that lie as the window does, sawn off where they meet the edge
        tx, tz = s * (LAND[0][0] - LAND[-1][0]), LAND[0][1] - LAND[-1][1]
        k = math.hypot(tx, tz)
        nx, nz = -tz / k * s, tx / k * s
        d0 = nx * poly[0][0] + nz * poly[0][1]
        away = [nx * x + nz * z - d0 for x, z in poly]
        if min(away) < -.01:
            nx, nz, d0, away = -nx, -nz, -d0, [-a for a in away]
        wide = max(away) / round(max(away) / .145)
        for j in range(round(max(away) / wide)):
            strip = clipped(clipped(poly, nx, nz, d0 + wide * j + .003), -nx, -nz, -(d0 + wide * (j + 1) - .003))
            if len(strip) > 2:
                p.prism(strip, .036, (0, DECK_ - .036, 0), boards[(j * 7 + (s > 0)) % 3 == 0], bevel=0)
        for a, b in zip(poly, poly[1:]):        # a beam under the edge
            way = Vector((b[0] - a[0], 0, b[1] - a[1]))
            into_ = Vector((nx, 0, nz)) * .001
            p.box((way.length, .120, .060), ((a[0] + b[0]) / 2 + into_.x, DECK_ - .095, (a[1] + b[1]) / 2 + into_.z), rim_, (0, math.degrees(math.atan2(-way.z, way.x)), 0), bevel=0)


def props_(p, m, mat, far):
    """Struts from the edge of the gallery's floor out to under a landing."""
    def make(p):
        for s in (-1, 1):
            p.tube([(s * .62, -.200, .125), (s * .50, DECK_ - .150, far)], .032, mat, seg=6)
            p.box((.110, .170, .020), (s * .62, -.185, .140), "brass_dull", bevel=.004)
            p.box((.060, .080, far - .10), (s * .50, DECK_ - .080, far / 2 + .06), mat, bevel=0)
    into(p, m, make)


into(rb, EAST, bridge)
into(rl, EAST, lambda p: landing(p, ("planks", "planks_dark"), "walnut"))
for q in (NE, SE):
    props_(rl, steps_up(rl, 0, q, 2, "walnut", "verdigris"), "walnut", .70)
xs = [-E + 2 * E * i / 12 for i in range(13)]
for a, b in zip(xs, xs[1:]):
    y0, y1 = dip(a), dip(b)
    way = math.hypot(b - a, y1 - y0)
    r.collider((way + .01, .06, U1 - U0 + .06), tuple(place((0, L1, 0), (0, 90, 0)) @ Vector(((a + b) / 2, (y0 + y1) / 2 - .030, (U0 + U1) / 2))), (0, 90, math.degrees(math.atan2(y1 - y0, b - a))))
for z in (U0 - .03, U1 + .03):
    fence(90, L1, [(x, dip(x), z) for x in xs], 1.0)
for s in (-1, 1):
    fence(90, L1, [(s * 5.50, DECK_, 5.60), (s * (E + .04), DECK_, U0 - .03)], 1.0)
    fence(90, L1, [(s * (E + .04), DECK_, U1 + .05), (s * 4.12, DECK_, 6.92)], 1.0)


def blowing(at, yaw, make):
    """Something that hangs down from at, in the wash's cloth and in the same wind."""
    into(knots, EAST @ place(at, (0, yaw, 0)), make)


wind = lambda c: max(0, min(1, -c.y * 2.2))
for s, z, c in ((-1, U0 - .03, BRICKY), (1, U0 - .03, OCHRE), (-1, U1 + .05, MOSSY), (1, U1 + .05, DENIM)):
    x = s * (E + .06)
    # the end of the rope, and a pennant that somebody tied on
    blowing((x + s * .040, DECK_ + .99, z), 0, lambda p: p.tube([(0, 0, .030), (s * .022, -.06, .040), (s * .012, -.20, .034), (s * .020, -.34, .042)], [.012, .012, .011, .014], "washing", seg=5, colour="#9c8458", sway=wind))
    blowing((x - s * .30, hand(x - s * .30) - .015, z + (.03 if z > 6 else -.03)), 0, lambda p, c=c: p.sheet(lambda u, v: ((u - .5) * .20 * (1 - v * .92), -.34 * v, .012 * math.sin(v * 5 + u * 3)), 2, 3, "washing", colour=c, sway=wind))
for n, (x, z) in enumerate(((-(E + .06), U0 - .03), (E + .06, U1 + .05))):
    # a ship's lantern at two of the corners, on an iron arm
    out = -1 if z < 6 else 1
    into(rb, EAST, lambda p: p.curve([(x, DECK_ + 1.10, z + out * .03), (x, DECK_ + 1.24, z + out * .10), (x, DECK_ + 1.25, z + out * .20), (x, DECK_ + 1.20, z + out * .245)], .008, "iron", seg=6, steps=3))
    la = r.part("bridge_lantern", tuple(place((0, L1, 0)) @ EAST @ Vector((x, DECK_ + 1.195, z + out * .24))), swing=dict(sounds=["metal_0"], volume=.25, stiffness=14, damping=.6, push=25, limit=35, margin=.02), loose=True, smooth_angle=45)
    la.tube([(math.sin(a) * .030, -.026 + math.cos(a) * .030, 0) for a in (2 * math.pi * k / 10 for k in range(11))], .0035, "brass", seg=5, caps=False)
    la.lathe([(.012, -.056), (.016, -.062), (.030, -.078), (.036, -.090), (.066, -.112), (.066, -.120), (.050, -.120)][::-1], (0, 0, 0), "brass", 14, caps=False)
    la.lathe([(.046, -.262), (.052, -.232), (.050, -.150), (.040, -.120)], (0, 0, 0), "lamp_glass", 14, caps=False)
    for k in range(4):
        a = math.pi / 2 * k + .785
        la.tube([(math.sin(a) * .058, -.118, math.cos(a) * .058), (math.sin(a) * .061, -.268, math.cos(a) * .061)], .003, "brass", seg=4, caps=False)
    la.lathe([(0, -.300), (.058, -.300), (.068, -.290), (.068, -.270), (.050, -.260)], (0, 0, 0), "brass", 14, caps=False)

# The catwalk: steel, brass and a strip of carpet, with an arch under it.
K0, K1, F_ = 4.70, 5.60, 3.10
CAT = [(4.69, 4.77), (4.50, 4.61), (F_, 4.61), (F_, 5.69), (3.33, 6.13)]
cw = r.part("catwalk", (0, L2, 0), solid=True, floats=True, smooth_angle=40)
arc = lambda x: .245 - .46 * (x / F_) ** 2
cw.box((2 * F_ - .002, .030, K1 - K0 + .02), (0, DECK_ - .017, (K0 + K1) / 2), "iron", bevel=0)
cw.box((2 * F_ + .30, .010, .600), (0, DECK_ + .003, (K0 + K1) / 2), "velvet_blue", bevel=0)
for z in (-1, 1):
    zc = (K0 + K1) / 2 + z * .306
    cw.box((2 * F_ + .30, .014, .016), (0, DECK_ + .0085, zc), "brass", bevel=0)
    zc = (K0 + K1) / 2 + z * (K1 - K0) / 2
    cw.box((2 * F_ + .008, .150, .050), (0, DECK_ - .104, zc - z * .025), "iron", bevel=0)
    for y in (-.036, -.180):
        cw.box((2 * F_, .012, .012), (0, DECK_ + y, zc + z * .010), "brass", bevel=0)
    xs = [-F_ + 2 * F_ * i / 16 for i in range(17)]
    cw.tube([(x, arc(x), zc - z * .03) for x in xs], .020, "iron", seg=6, _smooth=True)
    for x in (-F_, F_):         # where the arch ends it is hung from the landing, and has a foot
        cw.box((.036, DECK_ - .10 - arc(F_) + .03, .036), (x, (DECK_ - .10 + arc(F_) - .03) / 2, zc - z * .03), "iron", bevel=0)
        cw.ball(.032, (x, arc(F_) - .035, zc - z * .03), "brass", seg=8)
    for i in range(1, 16):
        cw.box((.016, DECK_ - .18 - arc(xs[i]) + .012, .016), (xs[i], (DECK_ - .18 + arc(xs[i])) / 2, zc - z * .03), "brass" if i % 2 else "iron", bevel=0)
for i in range(9):              # what holds the two sides together
    cw.box((.040, .076, K1 - K0 - .06), (-F_ + .2 + (2 * F_ - .4) * i / 8, DECK_ - .066, (K0 + K1) / 2), "iron", bevel=0)
for s in (-1, 1):
    poly = [(s * x, z) for x, z in CAT]
    cw.prism(poly, .030, (0, DECK_ - .034, 0), "iron", bevel=0)
    for a, b in zip(poly, poly[1:]):
        way = Vector((b[0] - a[0], 0, b[1] - a[1]))
        if abs(a[0]) != F_ or abs(b[0]) != F_:          # the deck itself is there already
            cw.box((way.length, .056, .030), ((a[0] + b[0]) / 2, DECK_ - .044, (a[1] + b[1]) / 2), "iron", (0, math.degrees(math.atan2(-way.z, way.x)), 0), bevel=0)
        cw.box((way.length, .012, .036), ((a[0] + b[0]) / 2, DECK_ - .006, (a[1] + b[1]) / 2), "brass", (0, math.degrees(math.atan2(-way.z, way.x)), 0), bevel=0)


def railing(p, a, b, n, down=0):
    """n panels of it from a to b, each with half a sun in it. down: a hair lower, where it starts at another's last post."""
    a, b = Vector((a[0], DECK_, a[1])), Vector((b[0], DECK_, b[1]))
    way = b - a
    w = way.length / n

    def make(p):
        p.box((way.length + .03, .026, .052), (way.length / 2, 1.020, 0), "brass", bevel=.008)
        for y in (.900, .090):
            p.box((way.length, .014, .014), (way.length / 2, y, 0), "iron", bevel=0)
        for i in range(1 if down else 0, n + 1):
            p.box((.028, 1.010, .028), (w * i, .505, 0), "iron", bevel=0)
            p.box((.046, .050, .046), (w * i, .900, 0), "brass", bevel=.004)
        for i in range(n):
            c = w * (i + .5)
            p.lathe([(0, -.010), (.052, -.009), (.052, .009), (0, .010)], (c, .098, 0), "brass", 10, (90, 0, 0), caps=False)
            for k in range(7):
                t = math.radians(-78 + 26 * k)
                long = min((w / 2 - .016) / max(1e-6, abs(math.sin(t))), .795 / max(1e-6, math.cos(t)))
                p.box((.011, long - .050, .011), (c + math.sin(t) * (long + .050) / 2, .098 + math.cos(t) * (long + .050) / 2, 0), "brass" if k % 2 else "iron", (0, 0, -math.degrees(t)), bevel=0)
    into(p, Matrix.Translation(a - Vector((0, down, 0))) @ place((0, 0, 0), (0, math.degrees(math.atan2(-way.z, way.x)), 0)), make)


for z in (K0 - .045, K1 + .045):
    railing(cw, (-F_, z), (F_, z), 8)
    fence(180, L2, [(-F_, DECK_, z), (F_, DECK_, z)], 1.0)
for s in (-1, 1):
    railing(cw, (s * F_, K0 - .045), (s * 4.54, 4.655), 2, .004)
    railing(cw, (s * F_, K1 + .045), (s * 3.30, 6.02), 1, .004)
for v in cw.bm.verts:
    v.co = place((0, 0, 0), (0, 180, 0)) @ v.co
for q in (SE, SW):
    props_(cw, steps_up(cw, 1, q, 1, "walnut", "deco_blue"), "iron", .52)
r.light((0, L2 + 3.6, -5.2), "#ffe2b8", 1.6, 5.0, bulb=.2)

# And the way a cat would go on from there: up the posts beside the doors, one carpeted shelf after another, to a bed.
cs_ = r.part("cat_shelves", (0, L2, 0), solid=True, floats=True, smooth_angle=45)


def post_(q, c):
    """In front of a post of the second gallery's cut corner, with +z out of it."""
    y, glass, away = FLOORS[1][:3]
    k = 1 / math.sqrt(2)
    return place(((away + c) * k * q[0], 0, (away - c) * k * q[1]), (0, math.degrees(math.atan2(-q[0], -q[1])), 0))


def shelf(p, x, y, rad, colour):
    """Half a round of oak on a bracket, with carpet on it that turns down over the edge."""
    half = lambda k: [(x + math.cos(math.pi * i / 10) * k, .068 + math.sin(math.pi * i / 10) * k * 1.12) for i in range(11)]
    p.prism(half(rad), .022, (0, y - .034, 0), "oak", bevel=0)
    ring = lambda k, h: [(u, h, w - .003) for u, w in half(k)]
    p.loft([ring(rad + .006, y - .020), ring(rad + .008, y - .004), ring(rad - .006, y + .006)], "plush", colour=felt(colour))
    slab(p, [(-.012, y - .036, .067), (-.012, y - .036, .067 + rad * .85), (-.012, y - .056, .067 + rad * .85), (-.012, y - .210, .078), (-.012, y - .210, .067)], (.024, 0, 0), "brass")
    if abs(x) > .05:            # it stands to one side of the post, so an arm goes across
        p.box((abs(x) + .10, .034, .018), (x / 2, y - .057, .078), "brass", bevel=.003)


for q, whole in ((SE, True), (SW, False)):
    def make(p):
        for k, (x, y) in enumerate(((.17, 1.30), (-.17, 1.68), (.17, 2.06), (-.17, 2.44))[:4 if whole else 2]):
            shelf(p, x, y, .175, ("#c98b9c", "#7fa7a0", "#d9b26a", "#8f86b8")[k])
        if whole:
            y = 3.30            # the bed, and somebody's blanket in it
            shelf(p, 0, y, .270, "#7fa7a0")
            p.lathe([(.205, .010), (.240, .020), (.255, .060), (.235, .100), (.205, .090), (.185, .040), (0, .034)], (0, y, .315), "plush", 20, caps=False, colour=felt("#d8c7a6"))
            p.lathe([(.180, .036), (.150, .062), (.080, .066), (0, .058)], (0, y, .315), "plush", 14, caps=False, colour=felt("#b8574a"), wobble=.05)
        else:                   # something to sharpen one's claws on, under the lowest
            p.lathe([(.046, .30), (.046, 1.262)], (.17, 0, .160), "rope", 12, caps=False)
            for i in range(12):
                p.lathe([(.047, -.018), (.054, 0), (.047, .018)], (.17, .34 + .078 * i, .160), "rope", 12, caps=False)
            p.lathe([(0, .270), (.062, .270), (.066, .284), (.062, .302), (.040, .306)], (.17, 0, .160), "oak", 14, caps=False)
            p.box((.22, .034, .018), (.085, .286, .078), "brass", bevel=.003)
            p.box((.018, .026, .090), (.17, .286, .110), "brass", bevel=0)
    into(cs_, post_(q, .005), make)
mt = tuple(Matrix.Translation((0, L2, 0)) @ post_(SE, .005) @ Vector((-.17, 2.40, .235)))
mo = r.part("cat_toy", mt, swing=dict(sounds=["toy_0", "toy_2"], volume=.35, stiffness=9, damping=.35, push=40, limit=65, margin=.04), loose=True, floats=True, smooth_angle=60)
mo.tube([(0, .006, 0), (0, -.30, 0)], .0018, "ink", seg=3, caps=False)
loft(mo, [((0, -.300 - t, 0), (1, 0, 0), (0, 0, 1), w, w * .9) for t, w in ((-.004, .006), (.012, .019), (.040, .025), (.066, .018), (.086, .005))], "plush", 8, colour=felt("#8d8f96"))
for s in (-1, 1):
    mo.lathe([(.013, 0), (.011, .003), (0, .002)], (s * .017, -.352, .010), "plush", 8, (70, s * 30, 0), caps=False, colour=felt("#e2a9b2"))
mo.curve([(0, -.300, .004), (.02, -.285, .02), (.05, -.300, .02), (.07, -.280, .01)], .002, "plush", seg=3, steps=3, colour=felt("#e2a9b2"))

# -- things the hall lends -------------------------------------------------------------------------------------------------------
# Under the floor, where nobody goes, for C# to copy: a bolt for every room's door, and what becomes of a pane of glass.
UNDER = (0, -3, 0)
r.mat("crack", "#e8f4f2", gloss=.9, twosided=True, glow="#cfe4e2", power=.12)
lp = r.part("lock_plate", UNDER, loose=True, smooth_angle=40)
hole = [(math.cos(a) * .0165, math.sin(a) * .0165) for a in (math.pi * k / 10 for k in range(11))]     # only the upper half of the disc shows
W2, H2 = .080, .050
outer = [(W2, 0), (W2, .022), (W2, H2), (.040, H2), (.016, H2), (0, H2), (-.016, H2), (-.040, H2), (-W2, H2), (-W2, .022), (-W2, 0)]
face = [(x, y, .0080) for x, y in hole + outer] + [(-W2, -H2, .0080), (W2, -H2, .0080)]
lp.mesh(face, [(11 + i, 12 + i, i + 1, i) for i in range(10)] + [(22, 23, 11, 0, 10, 21)], "brass_dull", closed=False)
lp.sweep([(0, -.0080), (.0035, -.0045), (.0035, 0), (0, 0)], [(W2, -H2, .0080), (W2, H2, .0080), (-W2, H2, .0080), (-W2, -H2, .0080)], "brass", up=(0, 0, 1), closed=True)
lp.tube([(x * 1.06, y * 1.06, .0085) for x, y in hole + hole[:1]], .0018, "brass", seg=5, caps=False)
for s in (-1, 1):
    for t in (-1, 1):
        lp.lathe([(.0052, 0), (.0042, .0024), (0, .003)], (s * .068, t * .039, .0080), "brass", 8, (90, 0, 0), caps=False)
BY = -.024                          # the bolt, below it
for x, w in ((-.050, .012), (.002, .012), (.064, .018)):
    band_ = [(math.cos(a), math.sin(a)) for a in (math.pi * k / 8 for k in range(9))]
    out = [(BY + c * .0135, .0082 + .004 + s_ * .0125) for c, s_ in band_]
    inn = [(BY + c * .0098, .0082 + .004 + s_ * .0088) for c, s_ in band_]
    ring_ = [(BY + .0135, .0082)] + out + [(BY - .0135, .0082), (BY - .0098, .0082)] + inn[::-1] + [(BY + .0098, .0082)]
    slab(lp, [(x - w / 2, y, z) for y, z in ring_], (w, 0, 0), "brass")
bo = r.part("lock_bolt", UNDER, loose=True, smooth_angle=40)
bo.tube([(-.066, BY, .0168), (.026, BY, .0168), (.030, BY, .0168)], [.0072, .0072, .0052], "steel", seg=10)
bo.lathe([(.0045, 0), (.0040, .010), (.0085, .015), (.0100, .021), (.0070, .027), (0, .029)], (-.024, BY, .0225), "brass", 12, (90, 0, 0), caps=False)
fl = r.part("lock_flag", UNDER, loose=True, smooth_angle=40)
for s, c in ((1, "#3f9a86"), (-1, "#c23343")):
    fl.mesh([(math.cos(a) * .0195, math.sin(a) * .0195 * s, .0042) for a in (math.pi * k / 10 for k in range(11))], [tuple(range(11)) if s > 0 else tuple(range(10, -1, -1))], "enamel", closed=False, colour=c)

rs = r.part("lock_reset", UNDER, loose=True, smooth_angle=40)
rs.lathe([(.032, 0), (.032, .008), (.028, .011), (.026, .006), (0, .006)], (0, 0, 0), "brass", 22, (90, 0, 0), caps=False)
rs.lathe([(.0245, .006), (.0245, .013), (.021, .016), (0, .0165)], (0, 0, 0), "enamel", 22, (90, 0, 0), caps=False, colour="#2f7d63")
round_again(rs, (0, 0, .0168), .0115, .0018, "enamel", colour="#fff6e2")

# A pane with a hole in it, and one that has gone, each a metre square about the origin: stretched to whatever it stands in for.
luck = __import__("random").Random(4)
ck = r.part("pane_crack", UNDER, loose=True)
HX, HY = .06, -.04
rays = []
for i in range(13):
    a = 2 * math.pi * (i + luck.uniform(-.28, .28)) / 13
    dx, dy = math.cos(a), math.sin(a)
    far = min((.5 - HX * (1 if dx > 0 else -1)) / max(1e-6, abs(dx)), (.5 - HY * (1 if dy > 0 else -1)) / max(1e-6, abs(dy)))
    stops = [luck.uniform(.040, .068), .15 + luck.uniform(-.02, .02), .29 + luck.uniform(-.03, .03)]
    stops += [far] if i % 3 or far < .55 else [min(far, .46)]
    line_pts = []
    for k, d in enumerate(stops):
        t = a + (luck.uniform(-.07, .07) if 0 < k < len(stops) - 1 else 0)
        line_pts.append(Vector((HX + math.cos(t) * d, HY + math.sin(t) * d, 0)))
    rays.append(line_pts)


def hair(p, a, b, w0, w1):
    """A crack: two slips of light, tilted from one another, on either side of the line it runs along."""
    n = Vector((-(b - a).y, (b - a).x, 0)).normalized()
    p.mesh([tuple(a + n * w0), tuple(a), tuple(a - n * w0), tuple(b + n * w1), tuple(b), tuple(b - n * w1)], [(0, 1, 4, 3), (1, 2, 5, 4)], "crack", closed=False)


for line_pts in rays:
    for k, (a, b) in enumerate(zip(line_pts, line_pts[1:])):
        hair(ck, a, b, .0030 - .0007 * k, .0023 - .0007 * k)
for k, some in ((1, 1.0), (2, .62)):
    for i in range(13):
        if luck.random() < some:
            hair(ck, rays[i][k], rays[(i + 1) % 13][k] if luck.random() < .8 else (rays[i][k] + rays[(i + 1) % 13][k]) / 2, .0016, .0012)
for i in range(13):                 # the hole has a bright lip
    a, b = rays[i][0], rays[(i + 1) % 13][0]
    hair(ck, a, b, .0045, .0045)
jg = r.part("pane_jag", UNDER, loose=True)
for side in range(4):
    turn = Matrix.Rotation(math.pi / 2 * side, 4, "Z")
    at = -.5
    while at < .5 - .02:
        w = min(luck.uniform(.07, .19), .5 - at)
        deep = luck.uniform(.025, .10) if luck.random() < .6 else luck.uniform(.12, .24)
        room_ = .5 - abs(at + w / 2)            # not into the next side's, at the corners
        deep = min(deep, room_ + .03)
        tip = at + w * luck.uniform(.2, .8)
        low = .008
        shape = [turn @ Vector((x, -.5 + y, 0)) for x, y in ((at, 0), (at + w, 0), (at + w, low), (tip, deep), (at, low))]
        jg.mesh([tuple(v + Vector((0, 0, z))) for z in (-.002, .002) for v in shape], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), *((i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5))], "glass_clear")
        for a, b in ((shape[2], shape[3]), (shape[3], shape[4])):
            hair(jg, a, b, .0022, .0022)
        at += w


# -- things with some weight to them ---------------------------------------------------------------------------------------------
# A fist does not go through glass any more. These do, and each is somewhere that such a thing would be.
BLUNT = ["Weapon", "Damage", "DamageBlunt"]
ASH, SHAFT = "#d9b98c", dict(uv="keep")
# A croquet mallet, in with the umbrella: 97 cm of ash, and a head of lignum vitae with a brass ring at either end.
ml = r.part("mallet", (-19.55 + UX + .044, G + .640, -4.897 + UZ + .040), (3, 0, -7), grab=dict(name="Croquet mallet", mass=1.3, lands="wood", tags_out=BLUNT, tip=[0, .620, 0], radius=.10, sounds=["wood_1", "thud_0"], volume=.5), loose=True, turned=True, smooth_angle=50)
ml.lathe([(0, -.300), (.0125, -.298), (.0145, -.285), (.0135, -.06), (.0115, .10), (.0120, .585)], (0, 0, 0), "oak", 10, caps=False)
ml.lathe([(.0150, -.292), (.0162, -.286), (.0162, -.075), (.0145, -.068)], (0, 0, 0), "leather", 10, caps=False)
ml.lathe([(0, 0), (.031, 0), (.0345, .004), (.0345, .236), (.031, .240), (0, .240)], (.120, .620, 0), "walnut", 16, (0, 0, 90), caps=False)
for x in (-.098, .098):
    ml.lathe([(.0340, -.009), (.0362, -.008), (.0362, .008), (.0340, .009)], (x, .620, 0), "brass", 16, (0, 0, 90), caps=False)
for x in (-.0405, .0405):
    ml.lathe([(.0340, -.004), (.0353, 0), (.0340, .004)], (x, .620, 0), "enamel", 16, (0, 0, 90), caps=False, colour="#2f7fa3")
ml.lathe([(.0165, 0), (.0125, .010), (0, .012)], (0, .6515, 0), "oak", 10, caps=False)

# A skittle that got away, in the corner past the darts. The mended crack is from the last time.
sk_ = r.part("skittle", (-5.62, G + .235, 19.52), (0, 25, 0), grab=dict(name="Skittle", mass=1.4, lands="wood", tags_out=BLUNT, tip=[0, -.10, 0], radius=.09, sounds=["wood_0", "wood_1"], volume=.55), loose=True, turned=True, smooth_angle=60)
PIN = [(0, -.235), (.0262, -.235), (.0290, -.228), (.0455, -.168), (.0565, -.110), (.0590, -.075), (.0530, -.020), (.0370, .040), (.0255, .078), (.0232, .096), (.0268, .118), (.0318, .142), (.0300, .163), (.0190, .182), (0, .189)]
sk_.lathe(PIN, (0, 0, 0), "enamel", 14, caps=False, colour="#f1e4c8")
for y0, y1, a, b in ((.066, .080, .0298, .0258), (.088, .102, .0243, .0245)):
    sk_.lathe([(a - .002, y0), (a + .0010, y0 + .001), (b + .0010, y1 - .001), (b - .002, y1)], (0, 0, 0), "enamel", 14, caps=False, colour="#a83a2e")
sk_.lathe([(.0400, -.233), (.0305, -.2352), (.0290, -.2295)], (0, 0, 0), "ink", 16, caps=False)

# First gallery: a cast iron hare that keeps the glass door by the rope bridge from slamming.
m = [m for side, m, _ in bays_of(SE, 0) if side == "cut"][2] @ place((1.06, 0, -.50), (0, 200, 0))
hs = r.part("doorstop", tuple(m @ Vector((0, .150, 0))), (0, math.degrees(math.atan2((m.to_3x3() @ Vector((0, 0, 1))).x, (m.to_3x3() @ Vector((0, 0, 1))).z)), 0), grab=dict(name="Iron hare", mass=3.4, tags_out=BLUNT, tip=[0, -.02, 0], radius=.12, sounds=["metal_1", "thud_0"], volume=.6), loose=True, turned=True, smooth_angle=60)
pts, faces = _skin(350)
pts = [Vector((v.x * (1 + .25 * max(0, v.y - .98)), v.y + max(0, v.y - .98) * .22, v.z)) * .196 + Vector((0, -.130, 0)) for v in pts]
hs.mesh(pts, faces, "steel", _round=True, colour=lambda c: mix("#6d727c", "#a39d92", max(0, min(1, 7 * (c.y - .02)))))      # worn bright where it is held
hs.lathe([(0, 0), (.072, 0), (.076, .004), (.076, .016), (.070, .024), (0, .024)], (0, -.150, 0), "iron", 20, caps=False, scale=(1, 1, 1.12))
for s in (-1, 1):
    eye = BVHTree.FromPolygons(pts, faces).ray_cast(Vector((s * .0215, .034, .3)), Vector((0, 0, -1)))[0]
    hs.ball(.0062, (eye.x, eye.y, eye.z - .0030), "brass", seg=6)

# Second gallery, at the end of the hall people arrive in: Rita's emergency. A hammer for breaking windows, behind glass, and a very
# small one on a chain, for breaking the glass.
r.mat("hammer_sign", "#ffffff", tex="hammer_sign_x", relief=False, gloss=.6)
fh_ = place((-22.462, L2, -2.45), (0, 90, 0))
BOX_W, BOX_LOW, BOX_TOP, BOX_D = .180, 1.020, 1.680, .120       # half as wide, from the floor, how deep
BOX_RED, MID = "#a32a20", (BOX_LOW + BOX_TOP) / 2
hb = r.part("hammer_box", tuple(fh_ @ Vector((0, 0, 0))), (0, 90, 0), touch=dict(sounds=["metal_0"], volume=.25))
hb.box((2 * BOX_W, BOX_TOP - BOX_LOW, .006), (0, MID, .003), "lacquer", bevel=0, colour="#7c1f18")
for s in (-1, 1):
    hb.box((.006, BOX_TOP - BOX_LOW, BOX_D), (s * (BOX_W - .003), MID, BOX_D / 2), "lacquer", bevel=.0015, colour=BOX_RED)
    hb.box((2 * BOX_W - .012, .006, BOX_D), (0, MID + s * ((BOX_TOP - BOX_LOW) / 2 - .003), BOX_D / 2), "lacquer", bevel=.0015, colour=BOX_RED)
    # The door: stiles, rails, and the bead that holds the glass.
    hb.box((.042, BOX_TOP - BOX_LOW + .008, .016), (s * (BOX_W - .017), MID, BOX_D + .008), "lacquer", bevel=.004, colour=BOX_RED)
    hb.box((2 * BOX_W - .076, .042, .016), (0, MID + s * ((BOX_TOP - BOX_LOW) / 2 - .017), BOX_D + .008), "lacquer", bevel=.004, colour=BOX_RED)
    hb.box((.006, BOX_TOP - BOX_LOW - .076, .008), (s * (BOX_W - .041), MID, BOX_D + .012), "brass", bevel=.002, spin_uv=1)
    hb.box((2 * BOX_W - .076, .006, .008), (0, MID + s * ((BOX_TOP - BOX_LOW) / 2 - .041), BOX_D + .012), "brass", bevel=.002)
    hb.lathe([(.0060, -.030), (.0070, -.028), (.0070, .028), (.0060, .030)], (-BOX_W - .003, MID + s * .22, BOX_D + .004), "brass", 10)      # hinges
hb.lathe([(.013, 0), (.013, .003), (.010, .006), (0, .006)], (BOX_W - .017, MID, BOX_D + .016), "brass", 18, (90, 0, 0), caps=False)       # and a lock, whose key nobody has
hb.box((.0024, .010, .0012), (BOX_W - .017, MID, BOX_D + .0224), "ink", bevel=0)
hb.box((.300, .590, .004), (0, MID, .008), "lacquer", bevel=0, colour="#e9dfc8")         # so that it is seen
for y in (1.260, 1.490):
    for s in (-1, 1):
        hb.tube([(s * .030, y, .010), (s * .030, y, .076), (s * .024, y + .014, .084)], .0055, "brass", seg=6)
        hb.lathe([(.014, 0), (.012, .005), (0, .007)], (s * .030, y, .010), "brass", 10, (90, 0, 0), caps=False)
# The sign, enamel on iron, with a screw at either side.
hb.box((.448, .175, .007), (0, 1.790, .0045), "enamel", bevel=.003, colour="#f3ead6")
b_ = bmesh.new()
uv_ = b_.loops.layers.uv.new("UVMap")
f_ = b_.faces.new([b_.verts.new((x, y, .0084)) for x, y in ((-.218, 1.7048), (.218, 1.7048), (.218, 1.8752), (-.218, 1.8752))])
for l_, c_ in zip(f_.loops, ((1, 0), (0, 0), (0, 1), (1, 1))):
    l_[uv_].uv = c_
f_.normal_update()
if f_.normal.z < 0:
    f_.normal_flip()
hb._take(b_, "hammer_sign", Matrix(), uv="keep", smooth=False)
for s in (-1, 1):
    hb.lathe([(.0050, 0), (.0040, .0020), (0, .0026)], (s * .2095, 1.790, .0082), "brass", 10, (90, 0, 0), caps=False)
# What the small one rests in, on the side of the box, and the ring that its chain is on.
TINY = Vector((BOX_W + .036, 1.360, .090))
for y in (-.030, .022):
    hb.box((.004, .010, .022), (BOX_W + .002, TINY.y + y, TINY.z), "brass", bevel=.001)
    for s in (-1, 1):
        hb.tube([(BOX_W + .003, TINY.y + y, TINY.z + s * .009), (TINY.x - .002, TINY.y + y, TINY.z + s * .0105), (TINY.x + .007, TINY.y + y, TINY.z + s * .0085), (TINY.x + .012, TINY.y + y, TINY.z + s * .012)], .0018, "brass", seg=5)
RING = Vector((.130, BOX_LOW - .012, .090))
hb.lathe([(.007, 0), (.006, .003), (0, .003)], (RING.x, BOX_LOW, RING.z), "brass", 10, (180, 0, 0), caps=False)
hb.tube([(RING.x + .009 * math.sin(math.radians(a)), RING.y + .001 + .009 * math.cos(math.radians(a)), RING.z) for a in range(0, 361, 36)], .0018, "brass", seg=5, caps=False)

fh = r.part("fire_hammer", tuple(fh_ @ Vector((0, 1.350, .060))), (0, 90, 0), grab=dict(name="Window breaking hammer", mass=1.8, lands="metal", tags_out=BLUNT, tip=[0, .175, 0], radius=.09, sounds=["metal_1", "metal_0"], volume=.55), loose=True, turned=True, smooth_angle=45)
fh.lathe([(0, -.250), (.0150, -.248), (.0185, -.236), (.0160, -.200), (.0140, -.120), (.0160, -.040), (.0135, .080), (.0130, .145)], (0, 0, 0), "oak", 10, caps=False, scale=(1, 1, 1.25))
fh.lathe([(.0148, -.030), (.0172, -.026), (.0150, .060), (.0138, .064)], (0, 0, 0), "lacquer", 10, caps=False, scale=(1, 1, 1.25), colour="#a8382e")
fh.lathe([(0, 0), (.0235, 0), (.0270, .005), (.0270, .030), (.0205, .040), (.0205, .092), (.0270, .102), (.0270, .127), (.0235, .132), (0, .132)], (.066, .175, 0), "steel", 14, (0, 0, 90), caps=False)
fh.box((.042, .046, .046), (0, .175, 0), "steel", bevel=.005)
fh.lathe([(.0150, 0), (.0135, .006), (0, .008)], (0, .1975, 0), "oak", 10, caps=False)

# One link, upright. The chain is made of these (Tether.cs).
lk = r.part("chain_link", tuple(fh_ @ RING), (0, 90, 0), loose=True, turned=True, smooth_angle=80)
lk.tube([(.0062 * x, y, 0) for x, y in ((0, .0130), (.72, .0110), (1, .0068), (1, -.0068), (.72, -.0110), (0, -.0130), (-.72, -.0110), (-1, -.0068), (-1, .0068), (-.72, .0110), (0, .0130))], .0021, "brass", seg=5, caps=False)

th = r.part("tiny_hammer", tuple(fh_ @ TINY), (0, 90, 0), grab=dict(name="Very small hammer", use="Break the glass", mass=.12, lands="metal", home_after=4, tags_out=BLUNT, tip=[0, .062, 0], radius=.035, sounds=["tink_3", "tink_4"], volume=.35),
            tether=dict(at=list(RING - TINY), eye=[0, -.0800, 0], length=.68, pitch=.0216, link="chain_link"), loose=True, turned=True, smooth_angle=45, finest=.003)
th.lathe([(0, -.074), (.0058, -.073), (.0074, -.066), (.0066, -.040), (.0056, -.005), (.0050, .052)], (0, 0, 0), "lacquer", 12, caps=False, colour="#b9382b")
th.lathe([(.0062, .038), (.0068, .040), (.0068, .050), (.0060, .053)], (0, 0, 0), "brass", 12, caps=False)
th.lathe([(0, 0), (.0088, 0), (.0100, .002), (.0100, .010), (.0074, .014), (.0074, .034), (.0100, .038), (.0100, .046), (.0088, .048), (0, .048)], (0, .062, -.024), "brass", 14, (90, 0, 0), caps=False)
th.lathe([(.0056, 0), (.0046, .003), (0, .004)], (0, .0715, 0), "brass", 10, caps=False)
th.tube([(.0062 * math.sin(math.radians(a)), -.0790 + .0062 * math.cos(math.radians(a)), 0) for a in range(0, 361, 36)], .0015, "brass", seg=5, caps=False)

# Thin, and clean: what is behind it is the point. The clear glass of the galleries has the whole corridor in it.
CASE = r.mat("case_glass", "#eef6f4", shader="Glass", alpha=.025, props={"_Shine": .4})
# The glass comes last: it has to do with both hammers. What is left of it are teeth in the frame.
GW, GH, GAT = BOX_W - .036, (BOX_TOP - BOX_LOW) / 2 - .036, tuple(fh_ @ Vector((0, MID, BOX_D + .004)))
teeth = r.part("hammer_glass_broken", GAT, (0, 90, 0), loose=True)
bite = random.Random(108)
for side_ in range(4):
    a_, b_ = (GW, GH) if side_ % 2 == 0 else (GH, GW)          # half as long as this side, and how far away it is
    x = -a_
    while x < a_ - .004:
        w_ = min(bite.uniform(.024, .075), a_ - x)
        tip_ = (x + w_ * bite.uniform(.15, .85), -b_ + (bite.uniform(.030, .110) if bite.random() < .55 else bite.uniform(.008, .026)))
        tri = [Vector((px, py, 0)) for px, py in ((x, -b_), (x + w_, -b_), tip_)]
        tri = [Matrix.Rotation(math.pi / 2 * side_, 3, "Z") @ q for q in tri]
        teeth.mesh([tuple(q + Vector((0, 0, z))) for z in (-.0018, .0018) for q in tri], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "glass_clear", closed=False, smooth=False)
        x += w_
r.part("hammer_glass", GAT, (0, 90, 0), loose=True, shatter=dict(broken="hammer_glass_broken", guards="fire_hammer", key="tiny_hammer", count=70, mends=600)).mesh(
    [(x, y, z) for z in (.0018, -.0018) for x, y in ((-GW, -GH), (GW, -GH), (GW, GH), (-GW, GH))],
    [(0, 1, 2, 3)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)], CASE, closed=False, smooth=False)  # no back: one sheet of haze is enough

# -- what the walls wear, up to where a hand reaches, and the undersides of the galleries -------------------------------------------
# An arcade of 1927 had pressed linoleum on its walls as high as a chair's back, a rail over that, mouldings on the plaster above,
# and tin plates two feet square overhead. Pixel's walls stay as they are: all of this stands on them. Limits, in the north-east
# corner and the same in the others: a hall's wall is 4.9 out and its skirting stands 2 cm off it, the doorways are cased from
# 13.21 to 17.79, and across the cut corner x and z come to 15.859.
r.mat("dado", "#ffffff", tex="dado", tile=1, gloss=.42)
r.mat("tin", "#ffffff", tex="tin", tile=1.21, gloss=.30, relief=.9)
FOOT, RAIL_ = .262, .950            # from the floor: just inside the skirting, and the top of the rail
CUTS = 15.859 / math.sqrt(2)


def dado(p, m, wide, tint, trim, but=None):
    """Fills wide metres of wall, m being the middle of its foot with +z out of it. but: from where to where something hangs over its rail."""
    a, z, tall = wide / 2, .010, RAIL_ - .012 - FOOT
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    n = round(wide / tall * 3) / 3      # whole arches
    f_ = b.faces.new([b.verts.new((x, y, z)) for x, y in ((-a, FOOT), (a, FOOT), (a, FOOT + tall), (-a, FOOT + tall))])
    for l, c in zip(f_.loops, ((n, .004), (0, .004), (0, .996), (n, .996))):
        l[uv].uv = c
    f_.normal_update()
    if f_.normal.z < 0:
        f_.normal_flip()
    p._take(b, "dado", m, uv="keep", colour=tint)
    q = lambda x, y, z: m @ Vector((x, y, z))
    side = ((.930 - .046, .008), (.930 - .036, .020), (.930 - .012, .024), (.930 - .006, .034), (.930 + .014, .034), (.930 + .022, .026), (.930 + .024, .000))
    for x0, x1 in (((-a, but[0]), (but[1], a)) if but else ((-a, a),)):
        slab(p, [q(x0, y, z) for y, z in side], m.to_3x3() @ Vector((x1 - x0, 0, 0)), trim)


def moulding(p, m, w, y0, y1, notch=.13):
    """A frame of plaster on the wall, stepped at its corners."""
    a, b, y, k = w / 2, (y1 - y0) / 2, (y0 + y1) / 2, notch
    path = [(-a, b - k), (-a, k - b), (k - a, k - b), (k - a, -b), (a - k, -b), (a - k, k - b), (a, k - b), (a, b - k), (a - k, b - k), (a - k, b), (k - a, b), (k - a, b - k)]
    n = len(p.bm.verts)
    p.sweep([(0, -.004), (.004, .011), (.020, .020), (.043, .023), (.053, -.004)], [(x, yy, 0) for x, yy in path], "ivory", up=(0, 0, 1), closed=True)
    for v in itertools.islice(p.bm.verts, n, None):
        v.co = m @ (v.co + Vector((0, y, 0)))


def reeded(p, at, q):
    """The black posts where a hall meets the middle: a foot with a worn brass edge, and three reeds up each side that shows."""
    x, z = at
    p.box((.505, .318, .505), (x, G + .159, z), "ink", bevel=.010)
    p.box((.487, .016, .487), (x, G + .322, z), "brass_dull", bevel=.004)
    for k in (-1, 0, 1):
        for out in (Vector((0, 0, -q[1] * .230)), Vector((-q[0] * .230, 0, 0))):
            shift = Vector((k * .125, 0, 0)) if abs(out.z) > 0 else Vector((0, 0, k * .125))
            c, n = Vector((x, G + .329, z)) + out + shift, out.normalized()
            p.sweep([(-.030, -.004), (-.022, .010), (0, .015), (.022, .010), (.030, -.004)], [tuple(c), tuple(c + UP * 3.46)], "ink", up=tuple(n))


# For each corner: how its pressed linoleum is painted, and the wood or paint of its rail, which is that of Pixel's cornice there.
WEAR = {NW: ("#4b8a72", "verdigris_gloss"), SW: ("#4b8a72", "verdigris_gloss"), NE: ("#9c6f4c", "walnut"), SE: ("#3f6b93", "deco_blue_gloss")}
for q_ in (NW, NE, SE, SW):
    p = r.part("wall_dress", (0, 0, 0), smooth_angle=40)
    tint, trim = WEAR[q_]
    cut = place((CUTS / math.sqrt(2) * q_[0], G, CUTS / math.sqrt(2) * q_[1]), (0, facing(q_, "both"), 0))
    for s in (-1, 1):
        m = cut @ Matrix.Translation((s * 3.150, 0, 0))
        dado(p, m, 1.74, tint, trim)
        moulding(p, m @ Matrix.Translation((s * -.010, 0, 0)), 1.26, 1.12, 3.66)
    for wall_, hall in (("x", lambda c: (c * q_[0], G, 4.9 * q_[1])), ("z", lambda c: (4.9 * q_[0], G, c * q_[1]))):
        yaw = facing(q_, wall_)
        dado(p, place(hall(12.22), (0, yaw, 0)), 2.02, tint, trim, (-.824, .934) if q_ == NE and wall_ == "x" else None)
        # The directory, the switches and the board about the homeworld have the wall to themselves.
        if wall_ == "z" or q_ == SE:
            moulding(p, place(hall(12.22), (0, yaw, 0)), 1.52, 1.12, 3.66)
        if wall_ == "x":                # past the doorway: in the other two halls people's own pictures hang there, down to the skirting
            dado(p, place(hall(20.11), (0, yaw, 0)), 4.68, tint, trim)
    for at in ((11.0 * q_[0], 5.0 * q_[1]), (5.0 * q_[0], 11.0 * q_[1])):
        reeded(p, at, q_)

    # Overhead. IN and OUT: from the middle of an arm to the edges of the tin; and where these lines turn the corner.
    IN, OUT, C_IN, C_OUT, END, TIN = 2.36, 4.78, 9.44, 10.94, 19.48, 4.670
    c = r.part("soffit", (0, 0, 0), smooth_angle=40)

    def tins(points, lay):
        b = bmesh.new()
        f_ = b.faces.new([b.verts.new((x * q_[0], TIN, z * q_[1])) for x, z in points])
        f_.normal_update()
        if f_.normal.y > 0:
            f_.normal_flip()
        c._take(b, "tin", Matrix(), uv_all=lambda co: lay(abs(co.x), abs(co.z)))
    tins([(END, IN), (C_IN, IN), (C_OUT, OUT), (END, OUT)], lambda x, z: (x - .30, z - IN))
    tins([(IN, END), (IN, C_IN), (OUT, C_OUT), (OUT, END)], lambda x, z: (z - .30, x - IN))
    mid = (IN + C_IN + OUT + C_OUT) / 2 / math.sqrt(2)
    tins([(C_IN, IN), (IN, C_IN), (OUT, C_OUT), (C_OUT, OUT)], lambda x, z: ((x - z) / math.sqrt(2), (x + z) / math.sqrt(2) - mid + .605))
    batten = lambda pts, w, d: c.sweep([(-w, .012), (-w, -.004), (-w * .74, -d * .55), (-w * .60, -d), (w * .60, -d), (w * .74, -d * .55), (w, -.004), (w, .012)],
                                       [(x * q_[0], TIN, z * q_[1]) for x, z in pts], "ivory", up=(0, 1, 0))
    batten([(END, IN + .02), (C_IN, IN + .02), (IN + .02, C_IN), (IN + .02, END)], .060, .022)
    batten([(END, OUT), (C_OUT, OUT), (OUT, C_OUT), (OUT, END)], .070, .024)
    for turned_ in (False, True):
        for a, b_ in (((C_IN, IN), (C_OUT, OUT)), ((13.21, IN), (13.21, OUT)), ((15.63, IN), (15.63, OUT)), ((18.05, IN), (18.05, OUT)), ((END - .05, IN), (END - .05, OUT))):
            batten([a[::-1], b_[::-1]] if turned_ else [a, b_], .085 if a[0] < 19 else .055, .034 if a[0] < 19 else .024)


# The four corners: Pixel's flat panels are upholstered, a channel between every two of his bars, and his carpets are woven.
WOOL = {NW: ("#3f86a8", "#173a52", "#d9b36a"), SW: ("#3f9a72", "#174a38", "#d9b36a"), NE: ("#d8583c", "#6e2118", "#efc68a"), SE: ("#7a4fc0", "#2c1a57", "#f09ac8")}     # the ground, the band, the line


def turned_by(m):
    return (0, math.degrees(math.atan2(m.col[2].x, m.col[2].z)), 0)


def channels(p, m, wide, tint, trim):
    """A padded panel, m being the middle of its foot with +z out of it: ten channels, whose seams are where the bars are."""
    y0, y1, deep, each, nu = .962, 4.212, .026, wide / 10, 6
    rows = ((0, 0), (.012, .62), (.060, 1))
    ys = [(y0 + d, k) for d, k in rows] + [(y1 - d, k) for d, k in rows[::-1]]
    b = bmesh.new()
    for c in range(10):
        x0 = -wide / 2 + each * c
        grid = [[b.verts.new((x0 + each * i / nu, y, .003 + (deep * k * math.sin(math.pi * i / nu) ** .62 if 0 < i < nu else 0))) for i in range(nu + 1)] for y, k in ys]
        for low, up_ in zip(grid, grid[1:]):
            for i in range(nu):
                b.faces.new([low[i], low[i + 1], up_[i + 1], up_[i]])
    b.normal_update()
    p._take(b, "lounge_velvet", m, colour=tint)
    for y in (y0, y1):
        p.box((wide + .044, .030, .114), tuple(m @ Vector((0, y, -.027))), trim, turned_by(m), bevel=.006)
    for s in (-1, 1):           # as deep as the board, whose sawn ends stood white beside it
        p.box((.030, y1 - y0 - .030, .114), tuple(m @ Vector((s * (wide / 2 + .007), (y0 + y1) / 2, -.027))), trim, turned_by(m), bevel=.006, spin_uv=1)


def woven(p, m, long, deep, tints):
    """A carpet on the floor of m, its long side along x: a dark band, a line, a dark band, a line, and the field."""
    ground, dark, line = tints

    def ring(k, y):
        a, c, rad = long / 2 - k, deep / 2 - k, max(.012, .125 - k)
        return [Vector((sx * (a - rad) + math.cos(math.radians(t)) * rad, y, sz * (c - rad) + math.sin(math.radians(t)) * rad))
                for sx, sz, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in (t0, t0 + 30, t0 + 60, t0 + 90)]
    steps = ((.003, .0005, dark), (.008, .0050, dark), (.110, .0055, line), (.128, .0055, dark), (.300, .0055, line), (.312, .0055, None))
    loops = [ring(k, y) for k, y, _ in steps]
    n = len(loops[0])
    for i in range(len(steps) - 1):
        b = bmesh.new()
        lo, hi = [b.verts.new(v) for v in loops[i]], [b.verts.new(v) for v in loops[i + 1]]
        for j in range(n):
            b.faces.new([lo[j], hi[j], hi[(j + 1) % n], lo[(j + 1) % n]])
        b.normal_update()
        if sum(f_.normal.y for f_ in b.faces) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "lounge_band", m, smooth=False, colour=steps[i][2])
    b = bmesh.new()
    f_ = b.faces.new([b.verts.new(v) for v in loops[-1]])
    f_.normal_update()
    if f_.normal.y < 0:
        f_.normal_flip()
    # Whole hares: the lattice starts from the middle, and they stand the right way up for whoever comes in.
    back = m.inverted()
    p._take(b, "lounge", m, smooth=False, colour=ground, uv_all=lambda c: ((back @ c).x / .80 + .5, -(back @ c).z / .80 + .5))


for q_ in (NW, NE, SE, SW):
    p = r.part("lounge_wall", (0, 0, 0), smooth_angle=62)
    rug_ = r.part("lounge_rug", (0, 0, 0))
    dress, trim = mix(WOOL[q_][0], "#101418", .22), WEAR[q_][1]
    for wall_, at, rug_at, wide in (("x", (15.5, PANEL), (15.5, 7.72), 6.30), ("z", (PANEL, 15.5), (7.72, 15.5), 6.30), ("both", (16.132 / math.sqrt(2),) * 2, (14.034 / math.sqrt(2),) * 2, 4.30)):
        yaw = facing(q_, wall_)
        channels(p, place((at[0] * q_[0], 0, at[1] * q_[1]), (0, yaw, 0)), wide, dress, trim)
        woven(rug_, place((rug_at[0] * q_[0], RUG, rug_at[1] * q_[1]), (0, yaw, 0)), wide - .11, 3.24, WOOL[q_])


def radiator(p, n):
    """Cast iron, two columns to a section and a good many coats of paint, its back to the wall at z = 0."""
    pitch, c = .062, "#b7ad95"
    for i in range(n):
        x = (i - (n - 1) / 2) * pitch
        bow = lambda mid, a0: [(x, mid + .045 * math.sin(math.radians(a0 + a)), .107 + .045 * math.cos(math.radians(a0 + a))) for a in (0, 45, 90, 135, 180)]
        ring = bow(.670, 0) + bow(.150, 180)
        p.tube(ring + ring[:1], .0245, "lacquer", seg=6, caps=False, _smooth=True, colour=lambda co: mix("#8d8169", c, min(1, .25 + (co.y - .08) * 3)))
        if i in (0, n - 1):
            for z in (.062, .152):
                p.lathe([(.027, 0), (.027, .010), (.017, .024), (.021, .135)], (x, 0, z), "lacquer", 9, caps=False, colour="#8d8169")
    half = (n - 1) / 2 * pitch
    for y in (.150, .665):
        p.tube([(-half, y, .107), (half, y, .107)], .021, "lacquer", seg=6, caps=False, colour=c)
    # A pipe up out of the floor at each end, and a wheel on one of them.
    for s in (-1, 1):
        x = s * (half + .105)
        p.curve([(x, 0, .107), (x, .10, .107), (x, .150, .107), (s * (half + .02), .150, .107)], .012, "lacquer", seg=7, steps=2, caps=False, colour="#a89d84")
        p.lathe([(.034, 0), (.030, .008), (.013, .011)], (x, 0, .107), "brass_dull", 14, caps=False)
        p.lathe([(.018, -.024), (.021, -.014), (.021, .014), (.018, .024)], (x - s * .034, .150, .107), "brass_dull", 8, (0, 0, 90), caps=False)
    x = half + .105
    p.lathe([(.010, 0), (.010, .035), (.030, .040), (.033, .050), (.028, .060), (0, .062)], (x, .160, .107), "walnut", 12, caps=False)


# One to a hall, on a wall that has nothing else.
for at, yaw in (((-4.9, G, 12.22), facing(NW, "z")), ((12.22, G, -4.9), facing(SE, "x"))):
    radiator(r.part("radiator", at, (0, yaw, 0), solid=True, smooth_angle=50, touch=dict(sounds=["metal_0"], volume=.25)), 12)

# Ashes that only somebody who burns down an armchair will ever see: they were heaped as finely as what people hold.
for p in r.parts:
    if p.name in ("ash_5", "ash_46", "ash_118"):
        me, ob = bpy.data.meshes.new("ash"), None
        p.bm.to_mesh(me)
        ob = bpy.data.objects.new("ash", me)
        bpy.context.scene.collection.objects.link(ob)
        thin = ob.modifiers.new("a", "DECIMATE")
        thin.ratio = .33
        done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        p.bm.clear()
        p.bm.from_mesh(done)
        p.uv, p.soft, p.flat = p.bm.loops.layers.uv.active, p.bm.edges.layers.int["soft"], p.bm.faces.layers.int["flat"]
        p.given, p.col = p.bm.verts.layers.float_vector["given"], p.bm.loops.layers.float_color["Col"]
        bpy.data.objects.remove(ob)
        for old in (me, done):
            bpy.data.meshes.remove(old)

# -- what nobody can get behind ------------------------------------------------------------------------------------------------
# The kit gives an inside to whatever is open and could be looked into. It has never seen Pixel's walls and floors, so it lined the
# backs of brass hares and the bottoms of stools as well: a tenth of the hall was spent on them. These are shut by a wall, by
# the floor, or by something else that stands in them.
SHUT = {"wall_dress", "soffit", "radiator", "round_settee", "hares_up", "hares_down", "sofa", "armchair", "nook", "pool_table", "bookcase", "bowl", "cabinets", "peacock", "hall_clock", "floor_mark", "topiary_tub", "cove", "pendants",
        "cafe_tables", "coffee_tables", "game_tables", "kitchen", "cafe_counter", "crockery", "big_tub", "planter", "prints", "stairs", "medallion", "chandelier", "coat_pegs", "sconce",
        "cafe_stools", "arcade_stools", "games_stools", "lounge_stools", "lounge_wall", "lounge_rug", "rope_bridge", "catwalk", "cat_shelves", "washing", "window_bars", "departures_rods"}
lined = r._line
# These stand against something, or are stood close together, and a sixth of them faces where nobody can put an eye.
BACKED = {"hammer_box", "wall_dress", "soffit", "radiator", "lift", "prize_wall", "crockery", "peacock", "kitchen", "hood", "hearth", "fireside", "cafe_counter", "cabinets", "bookcase", "lounge_wall", "pool_table", "coat_pegs", "dartboard", "nook", "claw_machine",
          "espresso_machine", "sofa", "armchair", "letterboxes", "hop_desk", "september", "hall_end", "medallion", "way_frame", "luggage_trolley", "mirror_frame", "homeworld_board", "hares_up",
          "hares_down", "flower_boxes", "stair_rail", "window_bars", "bowl", "sconce", "directory", "intercom", "licence_plaque", "plates", "collector", "mantel_candle", "backstage", "chandelier", "pendants", "planter", "big_tub", "topiary_tub", "neon_usagi",
          "neon_leek", "group_art", "dart_rack", "mirror_lamp", "mouse_hole", "cafe_stools", "arcade_stools", "games_stools", "lounge_stools", "game_tables", "cue_rack", "bread_board", "stock_pot", "notice_board", "departures_board", "prints", "comforts", "floor_mark", "bicycle", "coffee_tables", "cafe_tables", "chalkboard", "round_settee", "cat_shelves", "catwalk", "rope_bridge", "bridge_landings", "cake_stand", "letterbox"}
# And these move, or break, or burn, but never leave where they stand.
STAYS = {p.name for p in r.parts if re.fullmatch(r"(china_bowl|china_plates|ficus|ash|log_basket|home_mat_lit)(_\d+)?", p.name)}


def overlooked():
    """Leaves out of those what cannot be seen from any of a great many places that a head can be in."""
    own = random.Random(3)
    eyes = []
    for floor, low, high in ((G, .15, 2.5), (L1, .15, 2.9), (L2, .15, 2.9)):
        for i, k, _ in itertools.product(range(-56, 56), range(-56, 56), range(4)):
            x, z = (i + own.random()) * .4, (k + own.random()) * .4
            if max(abs(x), abs(z)) < 19.86 or min(abs(x), abs(z)) < 4.85 and max(abs(x), abs(z)) < 22.42:
                eyes.append(Vector((x, floor + own.uniform(low, high), z)))
    hall = len(eyes)
    eyes += [Vector((own.uniform(-2.25, 2.25), own.uniform(G + .2, L2 + 2.7), s * own.uniform(22.45, 28.8))) for s in (-1, 1) for _ in range(5000)]       # the stairs
    eyes += [Vector((own.uniform(X0 + .04, X1 - .04), G + own.uniform(.1, 2.6), own.uniform(-28.8, Z0 - .12))) for _ in range(900)]
    points, asked, trees = [], [], {}
    for p in r.parts:
        # What can be taken away hides nothing but itself.
        if any(p.rig.get(k) for k in ("loose", "grab", "swing", "edible")) and p.name not in STAYS:
            continue
        mine = []
        to = Matrix.Translation(p.at) @ place((0, 0, 0), p.rot)
        p.bm.normal_update()
        backed, last = re.sub(r"_\d+$", "", p.name) in BACKED or p.name in STAYS, None
        for three in p.bm.calc_loop_triangles():        # a bent face hides behind itself, unless it is asked about as it is cut
            f_ = three[0].face
            spec = r._spec(p.slots[f_.material_index])
            if spec.get("shader") not in (None, "Surface") or any(spec.get(k) for k in ("alpha", "cutout", "sway")):
                continue
            at = [to @ q.vert.co for q in three]
            mine.extend(at)
            if backed and not spec.get("twosided"):
                if f_ is not last:
                    asked.append((p, f_, []))
                asked[-1][2].append(at)
                last = f_
        if p.name in STAYS:
            trees[p] = mine
        else:
            points.extend(mine)
    trees = {p: BVHTree.FromPolygons(q, [(i, i + 1, i + 2) for i in range(0, len(q), 3)]) for p, q in ((None, points), *((p, points + mine) for p, mine in trees.items()))}
    # Nobody has a head in a cupboard, or in a sofa: whoever looks can look at least four feet some way or other, and still be in the hall.
    ways = [Vector((math.cos(k * 2.4), h, math.sin(k * 2.4))).normalized() * 1.2 for k, h in enumerate((0, .1, .2, .3, .5, .8, 0, .1, .2, .3, .5, .8, 1.5, 3, 0, .1, .2, .3, .5, .8, 0, .1, .2, .3))]
    free = lambda e: any((max(abs(q.x), abs(q.z)) < 19.86 or min(abs(q.x), abs(q.z)) < 4.85) and trees[None].ray_cast(e, way, 1.2)[0] is None for way in ways for q in (e + way,))
    shut_in = {i for i, e in enumerate(eyes[:hall]) if not free(e)}
    near = KDTree(len(eyes))
    for i, e in enumerate(eyes):
        near.insert(e, i)
    near.balance()
    around, gone, tris = {}, {}, 0

    def seen(at, tree, slits):
        mid = sum(at, Vector()) / 3
        n = (at[1] - at[0]).cross(at[2] - at[0])
        if n.length < 1e-9:
            return False
        n.normalize()
        # All over it, no more than a hand apart, and all along its edges: of the board under a row of cushions only a strip shows.
        spots = [mid]
        for a, b in zip(at, at[1:] + at[:1]):
            many = max(1, min(40, math.ceil((b - a).length / .06)))
            for v in [a.lerp(b, (i + .5) / many) for i in range(many)] + [a]:
                long = (mid - v).length
                spots += [v.lerp(mid, min(.2, .004 / max(1e-6, long)))] + [v.lerp(mid, (i + .5) / math.ceil(long / .09)) for i in range(1, min(12, math.ceil(long / .09)))]
        own.shuffle(spots)
        cell = tuple(round(v / 1.5) for v in mid)
        if cell not in around:
            around[cell] = [i for _, i, _ in near.find_n(Vector(cell) * 1.5, 1400)]
        tried = 0
        for i in itertools.chain((own.choice(around[cell]) for _ in range(max(1200, 32 * len(spots)))), (own.randrange(len(eyes)) for _ in range(400))):
            q = spots[tried % len(spots)] + n * .0008
            way = eyes[i] - q
            if way.dot(n) <= 0 or i in shut_in and not slits:
                continue
            tried += 1
            if tree.ray_cast(q, way.normalized(), way.length)[0] is None:
                return True
        return False
    for p, f_, cut in asked:
        # An arcade cabinet has slits, and what shuts them is inside.
        if not any(seen(at, trees.get(p, trees[None]), p.name.startswith("cabinets")) for at in cut):
            gone.setdefault(p, []).append(f_)
            tris += len(cut)
    for p, faces in gone.items():
        bmesh.ops.delete(p.bm, geom=faces, context="FACES")
    print(f"[kit] Commons: {tris} triangles that nobody could see left out")


def whole(p):
    """Makes one face of flat ones that lie side by side, where the picture and the colour go on over the edge as if it were not there."""
    bm = p.bm
    bm.normal_update()
    uvs, cols = bm.loops.layers.uv.values(), bm.loops.layers.float_color.values()
    worn = lambda l: [v for q in uvs for v in l[q].uv] + [v for q in cols for v in l[q]]
    gone = []
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        a, b = e.link_faces
        if a.material_index != b.material_index or a.normal.length < .5 or a.normal.dot(b.normal) < .999999:
            continue
        o = a.loops[0]
        lx = max(a.loops, key=lambda l: (l.vert.co - o.vert.co).length)
        x = lx.vert.co - o.vert.co
        ly = max(a.loops, key=lambda l: x.cross(l.vert.co - o.vert.co).length)
        y = ly.vert.co - o.vert.co
        n = x.cross(y)
        k = n.length_squared
        if k < 1e-14:
            continue

        def runs_on(l, w0=worn(o), wx=worn(lx), wy=worn(ly)):
            d = l.vert.co - o.vert.co
            s, t = d.cross(y).dot(n) / k, x.cross(d).dot(n) / k
            return abs(d.dot(n)) < 2e-5 * math.sqrt(k) and all(abs(q0 + s * (qx - q0) + t * (qy - q0) - q) < .004 for q0, qx, qy, q in zip(w0, wx, wy, worn(l)))
        if all(runs_on(l) for l in (*a.loops, *b.loops)):
            gone.append(e)
    bmesh.ops.dissolve_edges(bm, edges=gone, use_verts=False)
    ends = lambda v: [(e.other_vert(v).co - v.co).normalized() for e in v.link_edges]
    bmesh.ops.dissolve_verts(bm, verts=[v for v in bm.verts if len(v.link_edges) == 2 and ends(v)[0].dot(ends(v)[1]) < -.9999999])


def line_():
    shut = [(p, set(p.bm.faces)) for p in r.parts if re.sub(r"_\d+$", "", p.name) in SHUT]
    lined()
    for p, own in shut:
        gone = [v for v in p.bm.verts if not any(f_ in own for f_ in v.link_faces)]
        bmesh.ops.delete(p.bm, geom=gone, context="VERTS")
    # And what lies flat on a floor or against a wall, faces and all.
    count = 0
    for p in r.parts:
        if p.rig.get("loose") or p.rig.get("turned") or p.rig.get("grab") or p.rig.get("edible") or p.rig.get("swing"):
            continue
        to = Matrix.Translation(p.at) @ place((0, 0, 0), p.rot)
        gone = []
        for f_ in p.bm.faces:
            n, c = to.to_3x3() @ f_.normal, to @ f_.calc_center_median()
            if n.y < -.995 and min(abs(c.y - y) for y in (G, RUG, L1, L2)) < .005:
                gone.append(f_)
            elif abs(n.y) < .1:
                for a in (0, 2):
                    out, along = n[a] * (1 if c[a] > 0 else -1), abs(c[2 - a])
                    if out > .995 and (abs(abs(c[a]) - WALL) < .004 and along > 5 or abs(abs(c[a]) - 4.9) < .004 and 11 < along < 22.4 or abs(abs(c[a]) - 22.47) < .012 and along < 4.9):
                        gone.append(f_)
        count += len(gone)
        bmesh.ops.delete(p.bm, geom=gone, context="FACES")
    print(f"[kit] Commons: {count} faces against floors and walls left out")
    for p in r.parts:
        if re.fullmatch(r"(nook|topiary|radiator|sponge|pane_jag|rope_bridge|cafe_tables)(_\d+)?", p.name):
            whole(p)
    overlooked()


r._line = line_

r.save()
