"""The doorstep: a small lobby outside the front door, where whoever asked for it arrives alone, sees to their avatar in
the glass, and goes in when they are ready.

Everybody has one of their own, which is put somewhere else for each of them as they arrive. So nothing here can be
baked, nor stand still for the batching: every part is loose, and the light is worked out here, by light_up(), and kept
in the colours. The materials glow by that much, and the rest comes from the air.

People stand here for minutes with their nose against it, so everything is made for that. The pictures it is made of
come from Art/rooms/Doorstep/make_textures.py."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import kit
from kit import Room, mix, place, rgb, rotation, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

r = Room("Doorstep", seed=11)
r.rig["doorless"] = True
rng = r.random
TAU = math.tau
UP = Vector((0, 1, 0))
sin, cos = math.sin, math.cos

kit.GRAIN["walnut"] = "u"
GLOW = dict(glow="#ffffff", power=.62, twosided=True)         # twosided: or the kit gives an inside to every pot
SHINE = dict(glow="#ffffff", power=.92, twosided=True)        # glass with a light behind it
r.mat("step_plaster", "#ffffff", tex="render", tile=1.15, gloss=.12, relief=.6, **GLOW)
r.mat("step_paint", "#ffffff", tex="coat", tile=.62, gloss=.55, relief=.6, **{**GLOW, "power": .68})
r.mat("step_stone", "#ffffff", tex="terrazzo", tile=.56, gloss=.62, **GLOW)
r.mat("step_navy", "#ffffff", tex="terrazzo_navy", tile=.50, gloss=.62, **{**GLOW, "power": .80})
r.mat("step_wood", "#ffffff", tex="walnut", tile=.50, gloss=.45, relief=.7, **GLOW)
r.mat("step_cloth", (2.4, 2.4, 2.4), tex="cloth", tile=.24, gloss=.12, wrap=.4, **{**GLOW, "power": 1.45})
r.mat("step_felt", (1.2, 1.2, 1.2), tex="felt", tile=.16, gloss=.05, wrap=.7, **{**GLOW, "power": .80})
r.mat("step_knit", (1.3, 1.3, 1.3), tex="knit", tile=.036, gloss=.04, wrap=.7, **{**GLOW, "power": .92})
r.mat("step_velvet", (1.2, 1.2, 1.2), tex="nap", tile=.30, gloss=.06, wrap=1, relief=.7, **{**GLOW, "power": .80})
r.mat("step_mat", (1.7, 1.7, 1.7), tex="coir", tile=.40, gloss=.03, wrap=.3, **{**GLOW, "power": 1.25})
r.mat("step_cord", (1.2, 1.2, 1.2), tex="cord", tile=.05, gloss=.25, wrap=.4, **{**GLOW, "power": .85})
r.mat("step_gilt", "#ffffff", tex="brass", tile=.42, metal=.45, gloss=.70, relief=.5, **GLOW)
r.mat("step_leaf", (1.2, 1.2, 1.2), tex="leaf", gloss=.35, wrap=.6, relief=.6, **{**GLOW, "power": .85})
r.mat("step_paper", "#ffffff", tex="letters_x", gloss=.08, **GLOW)
r.mat("step_silver", "#ffffff", gloss=.92, **GLOW)
r.mat("step_lit", "#6a6a6a", gloss=.30, **SHINE)
r.mat("step_reeded", "#6a6a6a", tex="reeded", tile=.10, gloss=.70, relief=.7, **SHINE)
r.mat("step_hammered", "#6a6a6a", tex="hammered", tile=.21, gloss=.70, relief=.6, **SHINE)
r.mat("step_view", "#4a4a4a", tex="views_x", gloss=.80, **SHINE)
LIT = "step_lit"
LITS = {LIT, "step_reeded", "step_hammered", "step_view"}

IVORY, ECRU, GREEN, GREEN_DEEP, NAVY, INK = "#f1e8d5", "#e2d6bc", "#25614f", "#1a4a3d", "#1d4163", "#1d2025"
GILT, WALNUT, CREAM = "#e8bd68", "#8f7467", "#f3ead6"
BRONZE = "#8a6a38"                                             # brass that nobody wipes


def ease(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def part(name, at=(0, 0, 0), rot=(0, 0, 0), **more):
    return r.part(name, tuple(at), tuple(rot), loose=True, **more)


def facing(faces, pts, way):
    """The same faces, all turned to look the way that way(middle) says."""
    out = []
    for f in faces:
        q = [Vector(pts[i]) for i in f]
        n = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        out.append(tuple(f) if n.dot(way(sum(q, Vector()) / len(q))) >= 0 else tuple(f)[::-1])
    return out


def bar(p, m, long, wide, lift, tone, mat="step_gilt", n=1, flat=False):
    """A half-round strip on whatever m lies on, along its x, in n lengths: no back, since nobody will see it."""
    line = ((-.5, -.12), (-.30, 1), (.30, 1), (.5, -.12)) if flat else ((-.5, -.12), (-.40, .55), (-.20, .90), (.20, .90), (.40, .55), (.5, -.12))
    k = len(line)
    pts = [m @ Vector((long * (i / n - .5), wide * y, lift * z)) for i in range(n + 1) for y, z in line]
    faces = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(n) for j in range(k - 1)]
    under = m.to_3x3() @ Vector((0, 0, 1))
    mi = m.inverted()
    p.mesh([tuple(q) for q in pts], facing(faces, pts, lambda c: c - m @ Vector(((mi @ c).x, 0, -lift))), mat, closed=False, _round=True, colour=tone,
           uv_all=lambda co: ((mi @ co).x, (mi @ co).y))


def ray(p, m, long, w0, w1, lift, tones, mat="step_gilt", tip=.0, both=False):
    """A ray of a sun, along the x of m from its middle: wider as it goes, with a ridge down it, and a point if tip says so."""
    pts = [(0, -w0 / 2, 0), (0, 0, lift * .7), (0, w0 / 2, 0), (long, -w1 / 2, 0), (long, 0, lift), (long, w1 / 2, 0), (long + tip, 0, 0)]
    mi = m.inverted()
    for f, tone in (((0, 3, 4, 1), 0), ((1, 4, 5, 2), 1), ((3, 6, 4), 0), ((4, 6, 5), 1), ((0, 1, 2), 1)):
        if tip == 0 and 6 in f:
            f = (3, 5, 4) if tone == 0 else None
        if f:
            q = [m @ Vector(pts[i]) for i in f]
            at = m @ Vector((long * .5, 0, -.02))
            p.mesh([tuple(c) for c in q], facing([tuple(range(len(f)))], q, lambda c: c - at), mat, closed=False, colour=tones[tone], uv_all=lambda co: ((mi @ co).x, (mi @ co).y))


def nest(p, m, x, y, w_, h_, rings, field=None, k=3, fine=3):
    """Mitred frames, one inside another, on whatever m lies on: rings are (how far in, how high, material, colour), each
    with the material of what is between it and the one before. field: (material, colour) of what they are round."""
    mi, pts, by = m.inverted(), [], {}
    lay = lambda co: ((mi @ co).x, (mi @ co).y)

    def ring(inset, z):
        a, b = w_ / 2 - inset, h_ / 2 - inset
        c = [(-a, -b), (a, -b), (a, b), (-a, b)]
        return [m @ Vector((x + lerp(q[0], s[0], j / k), y + lerp(q[1], s[1], j / k), z)) for q, s in zip(c, c[1:] + c[:1]) for j in range(k)]
    lines = [ring(i, z) for i, z, *_ in rings]
    n = 4 * k
    for a, b, (_, _, mat, tone) in zip(lines, lines[1:], rings[1:]):
        q, f = by.setdefault((mat, tone), ([], []))
        s = len(q)
        q += a + b
        f += [(s + i, s + (i + 1) % n, s + n + (i + 1) % n, s + n + i) for i in range(n)]
    for (mat, tone), (q, f) in by.items():
        p.mesh([tuple(c) for c in q], f, mat, closed=False, colour=tone, uv_all=lay)
    if field:
        a, b, z = w_ / 2 - rings[-1][0], h_ / 2 - rings[-1][0], rings[-1][1]
        q = [m @ Vector((x + a * (2 * i / fine - 1), y + b * (2 * j / fine - 1), z)) for j in range(fine + 1) for i in range(fine + 1)]
        g = fine + 1
        p.mesh([tuple(c) for c in q], [(j * g + i, j * g + i + 1, (j + 1) * g + i + 1, (j + 1) * g + i) for j in range(fine) for i in range(fine)], field[0], closed=False, colour=field[1], uv_all=lay)


def plank(p, size, at, tone=WALNUT, bevel=.004, rot=(0, 0, 0), mat="step_wood"):
    """A piece of wood, with the grain along it, and not the same piece as the last."""
    before = len(p.bm.faces)
    p.box(size, at, mat, rot, bevel=bevel, colour=tone, spin_uv=1 if size[1] > max(size[0], size[2]) else 0)
    if size[2] > max(size[0], size[1]):
        raise ValueError("the grain would go across it")
    du, dv = rng.random(), rng.random()
    for f in list(p.bm.faces)[before:]:
        for l in f.loops:
            l[p.uv].uv = (l[p.uv].uv[0] + du, l[p.uv].uv[1] + dv)


def screw(p, at, rot=(0, 0, 0), rad=.005, tone=GILT, turn=None):
    """A dome with a slot, out of the way that rot turns up."""
    p.lathe([(rad, 0), (rad * .86, rad * .34), (0, rad * .54)], at, "step_gilt", 8, rot, caps=False, colour=tone)
    m = place(at, rot) @ Matrix.Rotation(rng.uniform(0, 3) if turn is None else turn, 4, "Y")
    pts = [m @ Vector(q) for q in ((-rad * .74, rad * .50, -rad * .12), (rad * .74, rad * .50, -rad * .12), (rad * .74, rad * .50, rad * .12), (-rad * .74, rad * .50, rad * .12), (0, rad * .64, -rad * .12), (0, rad * .64, rad * .12))]
    p.mesh([tuple(q) for q in pts], facing([(0, 4, 5, 3), (4, 1, 2, 5)], pts, lambda c: m.to_3x3() @ UP), "step_paint", closed=False, colour="#2a2015")


def by_face(p, start, tone):
    """Colours that stop at an edge: tone(middle of a face), for every face of p after the first so many."""
    for f in list(p.bm.faces)[start:]:
        c = rgb(tone(f.calc_center_median()))
        for l in f.loops:
            l[p.col] = (*c, l[p.col][3])


# Six walls, no two of them parallel. The front door is in the far one; the evening is behind whoever arrives.
PLAN = [(-1.15, .05), (1.25, -.10), (1.88, 1.25), (1.30, 3.05), (-1.10, 3.25), (-1.84, 1.72)]
WINDOW, NOOK, GLASS, DOOR, HOOKS, BENCH = range(6)
C = Vector((.06, 0, 1.6))
high = lambda x, z: 2.98 + .035 * x - .04 * (z - 1.6)


def wall_at(i):
    """Of a wall: the middle of its foot, x along it (leftwards, to whoever faces it), y up and z into the room; and its length."""
    a, b = PLAN[i], PLAN[(i + 1) % 6]
    return place(((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2), (0, math.degrees(math.atan2(a[1] - b[1], b[0] - a[0])), 0)), math.dist(a, b)


def yaw_of(i):
    a, b = PLAN[i], PLAN[(i + 1) % 6]
    return math.degrees(math.atan2(a[1] - b[1], b[0] - a[0]))


# -- walls, floor and ceiling ----------------------------------------------------------------------------------------------------------
RAIL = 1.02
room = part("lobby", solid=True, smooth_angle=40)


def grubby(tone, low, high_):
    """Darker towards the floor, where mops go, and a little uneven."""
    def of(q):
        k = 1 - .16 * ease((low - q.y) / high_) + .05 * noise.noise(q * 1.7)
        return tuple(c * k for c in rgb(tone))
    return of


for i in range(6):
    m, long = wall_at(i)
    n = max(7, round(long / .17))
    across = [0, .085 / long, *(lerp(.085, long - .085, j / (n - 2)) / long for j in range(1, n - 2)), 1 - .085 / long, 1]
    mi = m.inverted()
    # Closer together where something keeps the light off: a corner of the net that is behind the rail is dark, and what is next to it is not.
    for ups, mat, tone in (((0, .145, .24, .42, .62, .82, .945, .985, RAIL), "step_paint", grubby(GREEN, .4, .4)),
                           ((RAIL, RAIL + .025, RAIL + .06, *(1.19 + .16 * j for j in range(9)), 2.62, 2.72, 2.79, None), "step_plaster", grubby(ECRU, 1.2, .3))):
        def at(u, v, m=m, long=long, ups=ups, across=across):
            q = m @ Vector((long * (.5 - across[round(u * n)]), 0, 0))
            top_, y = high(q.x, q.z), ups[round(v * (len(ups) - 1))]
            return q.x, top_ + .02 if y is None else y + (top_ - 2.98) * ease((y - 2.3) / .3), q.z
        room.sheet(at, n, len(ups) - 1, mat, colour=tone, uv_all=lambda co, mi=mi, i=i: ((mi @ co).x + i * .37, co.y + i * .21))
wall_check = next(f for f in room.bm.faces)
room.bm.normal_update()
if wall_check.normal.dot(C + UP * .5 - wall_check.calc_center_median()) < 0:
    bmesh.ops.reverse_faces(room.bm, faces=room.bm.faces[:])

RING = []
for i in range(6):
    a, b = Vector((PLAN[i][0], 0, PLAN[i][1])), Vector((PLAN[(i + 1) % 6][0], 0, PLAN[(i + 1) % 6][1]))
    RING += [a.lerp(b, k / 6) for k in range(6)]


def clip(poly, o, n):
    """What is left of a polygon on the side of a line that n points to."""
    out = []
    for p_, q in zip(poly, poly[1:] + poly[:1]):
        a, b = (p_ - o).dot(n), (q - o).dot(n)
        if a >= 0:
            out.append(p_)
        if (a < 0) != (b < 0):
            out.append(p_.lerp(q, a / (a - b)))
    return out


def inset(by):
    """The six lines of the plan, moved in."""
    out = []
    for i in range(6):
        a, b = Vector((PLAN[i][0], 0, PLAN[i][1])), Vector((PLAN[(i + 1) % 6][0], 0, PLAN[(i + 1) % 6][1]))
        n = Vector((-(b - a).z, 0, (b - a).x)).normalized()
        out.append((a + n * by, n))
    return out


def within(poly, lines):
    for o, n in lines:
        poly = clip(poly, o, n) if len(poly) > 2 else []
    return poly


# A sun of terrazzo, coming in under the door.
dm, dlong = wall_at(DOOR)
SUN = dm @ Vector((.06, 0, 0))
floor = part("floor", solid=True, smooth_angle=30)
tiles = []
inner = inset(.17)
SECTORS = 13                                                   # of the sun; every other one is a ray
radii = [0, .34, .62, 1.22, 1.29, 1.45, 1.60, 1.78, 1.95, 2.12, 2.30, 2.48, 2.65, 2.82, 3.0, 3.6]
start = math.atan2((dm @ Vector((1, 0, 0)) - dm @ Vector((0, 0, 0))).x, (dm @ Vector((1, 0, 0)) - dm @ Vector((0, 0, 0))).z)
spoke = lambda k, q: SUN + Vector((math.sin(start - math.pi * k / SECTORS / 4), 0, math.cos(start - math.pi * k / SECTORS / 4))) * q
for k in range(SECTORS * 4):
    a0, a1 = (start - math.pi * j / SECTORS / 4 for j in (k, k + 1))
    for i, (q0, q1) in enumerate(zip(radii, radii[1:])):
        sunny = (k // 4) % 2 == 0
        tone = NAVY if q1 <= .34 else CREAM if q1 <= .62 and sunny else GREEN if q1 <= .62 else CREAM
        if q0 == .62 and sunny:                                   # it comes to a point
            if k % 4 == 0:
                tiles += [(within(poly, inner), tone, "step_stone") for poly, tone in (([spoke(k + j, .62) for j in range(5)] + [spoke(k + 2, 1.22)], NAVY),
                          ([spoke(k, .62), spoke(k + 2, 1.22), spoke(k + 1, 1.22), spoke(k, 1.22)], CREAM), ([spoke(k + 4, .62), spoke(k + 4, 1.22), spoke(k + 3, 1.22), spoke(k + 2, 1.22)], CREAM))]
            continue
        if 1.21 <= q0 < 1.28:
            tone = GILT
        poly = [SUN + Vector((math.sin(a), 0, math.cos(a))) * q for a, q in ((a0, q0), (a1, q0), (a1, q1), (a0, q1))]
        if q0 == 0:
            poly = poly[1:]
        poly = within(poly, inner)
        if len(poly) > 2:
            tiles.append((poly, tone, "step_gilt" if tone == GILT else "step_stone"))
for (o0, n0), (o1, n1), tone in ((*pair, tone) for lines0, lines1, tone in ((inset(0), inset(.145), NAVY), (inset(.145), inset(.17), GILT)) for pair in zip(lines0, lines1)):
    # The border: between one outline and the next, a wall at a time.
    along = Vector((n0.z, 0, -n0.x))
    outer = inset(0 if tone == NAVY else .145)
    for k in range(-9, 9):
        poly = [o0 + along * k * .3, o0 + along * (k + 1) * .3, o0 + along * (k + 1) * .3 + n0 * .5, o0 + along * k * .3 + n0 * .5]
        poly = within(poly, outer)
        poly = clip(poly, o1, -n1) if len(poly) > 2 else []
        # Mitred: a place belongs to the wall that it is nearest to.
        for (o2, n2) in outer:
            if (n2 - n0).length > 1e-4 and len(poly) > 2:
                d = n2 - n0
                poly = clip(poly, o0 + d.normalized() * ((o2.dot(n2) - o0.dot(n0)) / d.length - o0.dot(d.normalized())), d.normalized())
        if len(poly) > 2:
            tiles.append((poly, tone, "step_gilt" if tone == GILT else "step_stone"))
for poly, tone, mat in tiles:
    if tone == NAVY:
        mat, tone = "step_navy", "#ffffff"
    if len(poly) < 3:
        continue
    n = sum((a.cross(b) for a, b in zip(poly, poly[1:] + poly[:1])), Vector())
    if n.length < 2e-5:
        continue
    floor.mesh([tuple(q) for q in (poly if n.y > 0 else poly[::-1])], [tuple(range(len(poly)))], mat, closed=False, colour=BRONZE if tone == GILT else tone)
if next(f for f in floor.bm.faces if (floor.bm.normal_update() or True)).normal.y < 0:
    bmesh.ops.reverse_faces(floor.bm, faces=floor.bm.faces[:])

# Brass was let in between the colours, and ground down with them. Dull, or it would be a bright line from the door.
for k in range(0, SECTORS * 4 + 1, 4):
    a, b = spoke(k, .335), spoke(k, .62)
    d = (b - a).normalized()
    q0, q1 = .3450, .6150
    pts = [spoke(k, q) for q in (q0, (q0 + q1) / 2, q1)]
    if all((q - o).dot(n) > 0 for q in pts for o, n in inner):
        bar(floor, Matrix.Translation(pts[1]) @ Matrix((d, UP.cross(d), UP)).transposed().to_4x4(), q1 - q0, .008, .0026, BRONZE, flat=True)
for k in range(0, SECTORS * 4, 8):
    for a, b in ((spoke(k, .62), spoke(k + 2, 1.22)), (spoke(k + 4, .62), spoke(k + 2, 1.22))):
        if all((q - o).dot(n) > .004 for q in (a, b) for o, n in inner):
            d = (b - a).normalized()
            bar(floor, Matrix.Translation((a + b) / 2) @ Matrix((d, UP.cross(d), UP)).transposed().to_4x4(), (b - a).length - .018, .008, .0026, BRONZE, n=2, flat=True)
for q in (.34, .62):
    runs = [[]]
    for k in range(SECTORS * 4 + 1):                           # all of a ring that is not under a wall, in one piece
        c = spoke(k, q)
        if all((c - o).dot(n) > .004 for o, n in inner):
            runs[-1].append(c)
        elif runs[-1]:
            runs.append([])
    for run_ in runs:
        if len(run_) > 1:
            out = [(c - C).normalized() for c in (Vector((c.x, 0, c.z)) for c in run_)]
            pts = [Vector((c.x, 0, c.z)) + d * .008 * x + UP * .0026 * y for c, d in zip(run_, out) for x, y in ((-.5, -.12), (-.30, 1), (.30, 1), (.5, -.12))]
            floor.mesh([tuple(c) for c in pts], facing([(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4) for i in range(len(run_) - 1) for j in range(3)], pts, lambda c: UP), "step_gilt", closed=False, colour=BRONZE)


def lid(u, v):
    k = round(u * len(RING)) % len(RING)
    q = C.lerp(RING[k], v)
    return q.x, high(q.x, q.z), q.z


ceiling = part("ceiling", smooth_angle=40)
ceiling.sheet(lid, len(RING), 8, "step_plaster", colour=IVORY)
ceiling.bm.normal_update()
if next(iter(ceiling.bm.faces)).normal.y > 0:
    bmesh.ops.reverse_faces(ceiling.bm, faces=ceiling.bm.faces[:])
# A rose round the lamp, in plaster.
cm = place((C.x, high(C.x, C.z), C.z), (math.degrees(math.atan(.04)), 0, math.degrees(math.atan(.035))))
rose = [(.140, -.020), (.178, -.030), (.196, -.016), (.262, -.012), (.282, -.024), (.302, -.013), (.332, .004)]
pts = [cm @ Vector((sin(TAU * i / 44) * q, y, cos(TAU * i / 44) * q)) for q, y in rose for i in range(44)]
faces = [(k * 44 + i, k * 44 + (i + 1) % 44, (k + 1) * 44 + (i + 1) % 44, (k + 1) * 44 + i) for k in range(len(rose) - 1) for i in range(44)]
ceiling.mesh([tuple(q) for q in pts], facing(faces, pts, lambda c: -UP + (c - cm.to_translation()) * 1e-3), "step_plaster", closed=False, colour=IVORY)

trim = part("mouldings", smooth_angle=40)
foot = [(x, 0, z) for x, z in PLAN]
head = [(x, high(x, z), z) for x, z in PLAN]
SKIRT = ((.022, -.004), (.022, .096), (.0185, .102), (.0185, .110), (.013, .121), (.010, .134), (.006, .141), (-.004, .142))
# Not past the door: it goes down to the floor.


def along_walls(points, k=5):
    """The same line with more corners in it: light_up() only looks where there are some."""
    out = []
    for a, b in zip(points, points[1:]):
        out += [tuple(Vector(a).lerp(Vector(b), j / k)) for j in range(k)]
    return out + [tuple(points[-1])]


door_l, door_r = dm @ Vector((.06 + .70, 0, 0)), dm @ Vector((.06 - .70, 0, 0))
trim.sweep(SKIRT, along_walls([tuple(door_l), *(foot[k] for k in (4, 5, 0, 1, 2, 3)), tuple(door_r)], 4), "step_paint", colour=INK)
rail_ = ((-.004, -.040), (.010, -.040), (.013, -.024), (.024, -.012), (.033, -.006), (.036, .002), (.032, .010), (.015, .013), (.010, .022), (-.004, .023))
side_l = dm @ Vector((1.085, 0, 0))
gl_, _ = wall_at(GLASS)                                      # nor across the looking glass
for line in ([side_l, *(Vector(foot[k]) for k in (4, 5, 0, 1, 2)), gl_ @ Vector((-.60, 0, 0))], [gl_ @ Vector((.60, 0, 0)), Vector(foot[3]), door_r]):
    trim.sweep(rail_, along_walls([tuple(q + UP * RAIL) for q in line], 4), "step_gilt", colour=GILT)
for profile, tone, mat in ((((-.01, -.200), (.012, -.200), (.016, -.196), (.016, -.150)), GREEN_DEEP, "step_paint"),
                           (((.01, -.152), (.030, -.152), (.036, -.147), (.034, -.138), (.03, -.136)), GILT, "step_gilt"),
                           (((.03, -.138), (.050, -.138), (.051, -.122), (.057, -.107), (.068, -.096), (.085, -.092), (.085, -.080), (.093, -.077), (.099, -.060), (.118, -.047), (.135, -.046), (.135, .03)), IVORY, "step_paint")):
    trim.sweep(profile, along_walls(head + head[:1], 4)[:-1], mat, closed=True, colour=tone)
# Reeds up every corner, three to a bundle, out of a turned foot.
TURNED = [(.088, 0), (.088, .062), (.076, .070), (.082, .087), (.066, .118)]
for k, (x, z) in enumerate(PLAN):
    into = (C - Vector((x, 0, z)))
    into.y = 0
    into.normalize()
    side = into.cross(UP)
    for s, rad, back in ((-1, .026, .038), (1, .026, .038), (0, .030, .056)):
        q = Vector((x, 0, z)) + into * back + side * s * .044
        tall = high(x, z) - .20 - .10
        trim.lathe([(rad, tall * j / 3) for j in range(4)], (q.x, .10, q.z), "step_paint" if s else "step_gilt", 8 if s else 12, caps=False, colour=INK if s else GILT)
    q = Vector((x, 0, z)) + into * .045
    trim.lathe(TURNED, (q.x, 0, q.z), "step_paint", 14, caps=False, colour=INK)
    top = high(x, z)
    trim.lathe([(.066, -.262), (.083, -.242), (.077, -.226), (.088, -.214), (.088, -.180)], (q.x, top, q.z), "step_paint", 14, caps=False, colour=INK)
    for y, s in ((.074, 1), (top - .226, 1)):
        trim.lathe([(.077, -.006), (.0845, 0), (.077, .006)], (q.x, y, q.z), "step_gilt", 14, caps=False, colour=GILT)

# Panels that were planed out of one board: a brass bead round them, a gutter, a slope, and the flat in the middle.
PANEL = lambda w_: [(-.0116, -.006, None, None), (-.011, .011, "step_gilt", GILT), (-.004, .0162, "step_gilt", GILT), (.004, .012, "step_gilt", GILT), (.007, .0035, "step_gilt", BRONZE),
                    (.022, .0030, "step_paint", GREEN_DEEP), (.060, .0125, "step_paint", "#2a6b57"), (.0615, .0150, "step_paint", "#3b7d69")]
for i, spans in ((WINDOW, ((-.80, .44), (0, .92), (.80, .44))), (NOOK, ((-.33, .50), (.33, .50))), (HOOKS, ((-.40, .60), (.40, .60))), (BENCH, ((-.56, .42), (0, .52), (.56, .42)))):
    m, _ = wall_at(i)
    for x, w_ in spans:
        nest(trim, m, x, .58, w_, .60, PANEL(w_), ("step_paint", GREEN), k=3 if w_ > .7 else 2, fine=3)


# -- the front door --------------------------------------------------------------------------------------------------------------------------
yaw = yaw_of(DOOR)
DX = .06
LEAF, TALL = .60, 2.16


def fan(p, frame, x0, x1, y0, y1, centre, rays, tones, z, steps=3):
    """Panes of a sunburst, cut to a rectangle: reeded and hammered by turns, and the reeds run out with the rays."""
    lines = [(Vector((x0, 0, 0)), Vector((1, 0, 0))), (Vector((x1, 0, 0)), Vector((-1, 0, 0))), (Vector((0, y0, 0)), UP), (Vector((0, y1, 0)), -UP)]
    far_ = 1.5 * math.hypot(max(abs(x0 - centre[0]), abs(x1 - centre[0])), max(abs(y0 - centre[1]), abs(y1 - centre[1])))
    back = frame.inverted()
    for k in range(rays):
        a0, a1 = math.pi * k / rays, math.pi * (k + 1) / rays
        out = Vector((cos((a0 + a1) / 2), sin((a0 + a1) / 2), 0))
        over = Vector((-out.y, out.x, 0))
        lay = lambda co, out=out, over=over: ((back @ co - Vector((*centre, 0))).dot(over) + k * .013, (back @ co - Vector((*centre, 0))).dot(out))
        for i in range(steps):
            q0, q1 = far_ * i / steps, far_ * (i + 1) / steps
            poly = [Vector((centre[0] + cos(a) * q, centre[1] + sin(a) * q, 0)) for a, q in ((a0, q0), (a1, q0), (a1, q1), (a0, q1))]
            poly = within(poly[1:] if q0 == 0 else poly, lines)
            if len(poly) < 3 or sum((a.cross(b) for a, b in zip(poly, poly[1:] + poly[:1])), Vector()).length < 1e-5:
                continue
            if sum((a.cross(b) for a, b in zip(poly, poly[1:] + poly[:1])), Vector()).z < 0:
                poly = poly[::-1]
            tone = tones(k, centre)
            p.mesh([tuple(frame @ Vector((q.x, q.y, z))) for q in poly], [tuple(range(len(poly)))], "step_reeded" if min(k, rays - 1 - k) % 2 == 0 else "step_hammered", closed=False,
                   colour=lambda c, t=tone: tint_glass(c, t), uv_all=lay)


def tint_glass(q, tone):
    """The hall is lit from high up, and there is somebody's plant on the other side."""
    f = .86 + .20 * ease((q.y - .6) / 1.6) + .12 * noise.noise(Vector((q.x * 2.2, q.y * 1.6, 4)))
    return mix("#5a3512", tone, max(0, min(1.12, f)))


WARM = ("#ffe2ac", "#ffc983", "#fff0d0", "#f3c587")
at_door = dm @ Vector((DX, 1.08, .05))
fd = part("front_door", tuple(at_door), (0, yaw, 0), solid=True, press=dict(message="_Enter", text="Go in", sound="door_open", handle=.5), smooth_angle=40)
F = Matrix.Translation((0, -1.08, 0))
# What holds a pane or a panel in: a wooden bead, and a brass one within.
BEAD = [(-.004, .031, None, None), (-.002, .0385, "step_wood", WALNUT), (.006, .0385, "step_wood", WALNUT), (.008, .034, "step_gilt", BRONZE), (.0100, .0392, "step_gilt", GILT),
        (.0155, .0392, "step_gilt", GILT), (.019, .030, "step_gilt", GILT)]
for s in (-1, 1):
    x0 = lambda x: s * x                                   # out from where the two leaves meet
    dark = lambda q: mix(WALNUT, "#4c3a31", .55 * ease((.30 - (q.y + 1.08)) / .3) + .25 * max(0, noise.noise(q * 2.3)))
    for x in (.0445, LEAF - .0445):
        plank(fd, (.085, TALL, .044), (x0(x), TALL / 2 + .006 - 1.08, .010), dark)
    for y, hh in ((.13, .25), (.86, .16), (TALL - .06, .13)):
        plank(fd, (LEAF - .1735, hh, .042), (x0(LEAF / 2), y - 1.08, .010), dark, bevel=.0025)
    # Below: a painted panel, with a sun coming up in the corner of it.
    nest(fd, F, x0(LEAF / 2), .5175, LEAF - .174, .525, [*BEAD, (.020, .0115, "step_gilt", BRONZE)], ("step_paint", GREEN), k=3, fine=5)
    corner = Vector((x0(.108), .276, .0115))
    for k in range(5):
        a = math.radians((90 * (k + .5) / 5))
        long = min(.370 / cos(a), .470 / sin(a)) - .008
        way = a if s > 0 else math.pi - a
        ray(fd, F @ Matrix.Translation(corner) @ Matrix.Rotation(way, 4, "Z") @ Matrix.Translation((.088, 0, 0)), long - .088 - (.0 if k % 2 == 0 else .07), .008, .020, .008, (GILT, "#f0c878"), tip=0)
    pts = [corner + Vector((s * cos(a) * q, sin(a) * q, z)) for q, z in ((.080, 0), (.078, .006), (.070, .008), (.063, .006), (.061, .003), (0, .0065)) for a in (math.pi / 2 * i / 10 for i in range(11))]
    pts = [F @ q for q in pts]
    fd.mesh([tuple(q) for q in pts], facing([(k * 11 + i, k * 11 + i + 1, (k + 1) * 11 + i + 1, (k + 1) * 11 + i) for k in range(4) for i in range(10)] + [(44 + i, 45 + i, 55) for i in range(10)], pts, lambda c: Vector((0, 0, 1))), "step_gilt", closed=False, colour=GILT)
    fd.box((LEAF - .030, .170, .0035), (x0(LEAF / 2), .110 - 1.08, .0335), "step_gilt", bevel=.0014, colour=lambda q: mix(GILT, BRONZE, .5 * ease((.06 - q.y - 1.08) / .06) + .4 * max(0, noise.noise(q * 7))))          # what gets kicked
    for x in (.032, LEAF / 2, LEAF - .032):
        for y in (.038, .182):
            screw(fd, (x0(x), y - 1.08, .0350), (90, 0, 0), .0045)
    # Above: the panes, the leads between them, and the frame of it.
    lo, hi = .94, TALL - .125
    fan(fd, F, *sorted((s * .0865, s * (LEAF - .0865))), lo, hi, (0, lo - .02), 14, lambda k, c: WARM[k % 4 if s > 0 else (13 - k) % 4], .010, 4)
    for k in range(1, 7):
        a = math.pi * k / 14
        o = Vector((.0, lo - .02))
        d = Vector((cos(a), sin(a)))
        t0, t1 = .0865 / d.x, min((LEAF - .0865) / d.x, (hi - o.y) / d.y)
        if t0 * d.y + o.y > hi or t1 <= t0:
            continue
        t0 = max(t0, .03 / d.y)
        c = o + d * (t0 + t1) / 2
        bar(fd, place((x0(c.x), c.y - 1.08, .0095), (0, 0, s * math.degrees(a))), t1 - t0, .0125, .0115, GILT, n=3)
    nest(fd, F, x0(LEAF / 2), (lo + hi) / 2, LEAF - .173, hi - lo + .0005, [*BEAD, (.0195, .009, "step_gilt", BRONZE)], k=4)
    # A pull as long as a forearm, held off by two collars, and turned where the hand goes.
    fd.lathe([(0, 0), (.008, .002), (.0125, .010), (.0092, .020), (.0125, .027), (.0098, .034), (.0108, .070), (.0120, .080), (.0102, .092),
              (.0122, .20), (.0128, .28), (.0122, .36), (.0102, .468), (.0120, .480), (.0108, .490), (.0098, .526), (.0125, .533), (.0092, .540), (.0112, .5445), (.0125, .550), (.0110, .5555), (.0065, .5590), (0, .56)],
             (x0(.043), .84 - 1.08, .086), "step_gilt", 14, colour=GILT)
    for y in (.92, 1.32):
        fd.lathe([(.0235, 0), (.0235, .003), (.0195, .0070), (.0130, .0108), (.0082, .017), (.0090, .056)], (x0(.043), y - 1.08, .0318), "step_gilt", 16, (90, 0, 0), caps=False, colour=GILT)
    for y in (.30, 1.10, 1.92):                              # what it hangs on
        fd.lathe([(0, -.052), (.0062, -.046), (.0062, .046), (0, .052)], (x0(LEAF - .003), y - 1.08, .0375), "step_gilt", 10, colour=GILT)
fd.box((.020, TALL - .02, .010), (0, TALL / 2 - 1.08, .0345), "step_gilt", bevel=.0035, segments=2, colour=GILT)
# A lock, for the look of it: nobody here has ever had the key.
fd.lathe([(.0150, 0), (.0150, .0018), (.0125, .0034), (.0075, .0036), (.0068, .0026), (0, .0026)], (.0445, .795 - 1.08, .0320), "step_gilt", 20, (90, 0, 0), caps=False, colour=GILT, scale=(1, 1, 1.5))
fd.lathe([(.0030, 0), (.0030, .0016), (0, .0017)], (.0445, .7985 - 1.08, .0346), "step_paint", 10, (90, 0, 0), caps=False, colour="#0c0a08")
fd.box((.0030, .0105, .0022), (.0445, .7925 - 1.08, .0350), "step_paint", bevel=0, colour="#0c0a08")

frame_ = part("door_frame", tuple(dm @ Vector((DX, 0, 0))), (0, yaw, 0), solid=True, smooth_angle=40)
for s in (-1, 1):
    frame_.box((.062, 2.72, .120), (s * .636, 1.36, .056), "step_paint", bevel=.010, segments=2, colour=INK)
    frame_.box((.016, 2.44, .012), (s * .636, 1.44, .118), "step_gilt", bevel=.004, colour=GILT)
    frame_.box((.070, .205, .136), (s * .636, .0975, .060), "step_paint", bevel=.006, colour=INK)
    frame_.box((.074, .008, .140), (s * .636, .204, .060), "step_gilt", bevel=.0025, colour=GILT)
    frame_.box((.056, .056, .010), (s * .636, 2.690, .119), "step_gilt", bevel=.003, colour=GILT)
    frame_.lathe([(.022, 0), (.0205, .004), (.013, .005), (.007, .008), (0, .009)], (s * .636, 2.690, .1235), "step_paint", 14, (90, 0, 0), caps=False, colour=GREEN)
frame_.box((1.21, .060, .108), (0, 2.202, .050), "step_paint", bevel=.008, segments=2, colour=INK)
frame_.box((1.21, .013, .012), (0, 2.202, .106), "step_gilt", bevel=.004, colour=GILT)
fan(frame_, Matrix.Identity(4), -.604, .604, 2.232, 2.560, (0, 2.10), 18, lambda k, c: WARM[(k if k < 9 else 17 - k) % 4], .012)
for k in range(1, 18):
    a = math.pi * k / 18
    d = Vector((cos(a), sin(a)))
    t0, t1 = .132 / d.y, min(.604 / max(1e-6, abs(d.x)), .46 / d.y)
    if t1 - t0 > .05:
        c = Vector((0, 2.10)) + d * (t0 + t1) / 2
        bar(frame_, place((c.x, c.y, .0115), (0, 0, math.degrees(a))), t1 - t0, .0125, .0115, GILT, n=2)
for i, (w_, y, tall) in enumerate(((1.42, 2.590, .062), (1.10, 2.648, .056), (.76, 2.700, .050), (.40, 2.746, .044))):
    frame_.box((w_, tall, .138 - .012 * i), (0, y, .064 - .006 * i), "step_paint", bevel=.008, colour=INK if i % 2 == 0 else GREEN)
    frame_.box((w_ + .006, .010, .144 - .012 * i), (0, y + tall / 2 - .002, .067 - .006 * i), "step_gilt", bevel=.003, colour=GILT)
frame_.box((1.21, .018, .16), (0, .004, .066), "step_gilt", bevel=.006, segments=2, colour="#b98a43")                       # the sill, and what keeps feet from slipping on it
for z in (.100, .112, .124):
    bar(frame_, Matrix.Translation((0, .0128, z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"), 1.19, .006, .0024, "#a87c3c", n=6)
# Frosted glass beside it, that somebody's plant is standing against.
sx, sw = .848, .300
for x in (sx - sw / 2, sx + sw / 2):
    frame_.box((.030, 2.13, .070), (x, 1.17, .032), "step_paint", bevel=.007, colour=INK)
for y in (.115, 2.225):
    frame_.box((sw + .036, .040, .076), (sx, y, .034), "step_paint", bevel=.007, colour=INK)
frame_.sheet(lambda u, v: (sx + (u - .5) * (sw - .02), .13 + 2.08 * v, .014), 1, 4, "step_view", colour="#ffffff", uv_scale=(-172 / 1024, 1), uv_at=(1010 / 1024, 0))
for y in (.62, 1.14, 1.66):
    bar(frame_, Matrix.Translation((sx, y, .013)), sw - .028, .014, .016, GILT, n=3)
for x in (sx - .1315, sx + .1315):
    bar(frame_, Matrix.Translation((x, 1.17, .013)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), 2.07, .009, .012, GILT, n=8)
frame_.bm.normal_update()
wrong = [f for f in frame_.bm.faces if frame_.slots[f.material_index] in LITS and f.normal.z < 0]
if wrong:
    bmesh.ops.reverse_faces(frame_.bm, faces=wrong)

# To the right of it: a place for letters, and the lever.
lm_ = dm @ Vector((-.905, 0, 0))
post = part("letterbox", (lm_.x, .74, lm_.z), (0, yaw, 0), solid=True, smooth_angle=40, touch=dict(sounds=["tink_0"], volume=.3, size=[.3, .4, .2]))
post.box((.250, .360, .080), (0, 0, .042), "step_gilt", bevel=.012, segments=3, colour=GILT)
post.box((.262, .024, .100), (0, .186, .050), "step_gilt", bevel=.008, segments=3, colour=GILT)
post.box((.236, .008, .088), (0, .201, .045), "step_gilt", bevel=.003, colour=GILT)
FACE = Matrix.Identity(4)
nest(post, FACE, 0, -.004, .226, .326, [(-.004, .0810, None, None), (-.0030, .0855, "step_gilt", GILT), (.001, .0870, "step_gilt", GILT), (.004, .0855, "step_gilt", GILT), (.0055, .0835, "step_gilt", BRONZE), (.014, .0833, "step_paint", GREEN_DEEP), (.016, .0855, "step_paint", "#2f7360")],
     ("step_paint", GREEN), k=3, fine=5)
nest(post, FACE, 0, .105, .196, .046, [(-.004, .0852, None, None), (-.003, .0895, "step_gilt", GILT), (.003, .0905, "step_gilt", GILT), (.006, .0890, "step_gilt", GILT), (.007, .0880, "step_gilt", BRONZE)], ("step_paint", "#0c0d0f"), k=3, fine=1)
sun_ = Vector((0, -.122, .0855))
for i in range(7):                                       # a small sun on that too
    a = math.radians(12 + 26 * i)
    ray(post, Matrix.Translation(sun_) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.029, 0, 0)), (.058, .040)[i % 2], .004, .010, .0045, (GILT, "#f0c878"), tip=.008)
pts = [sun_ + Vector((cos(math.pi * i / 16) * q, sin(math.pi * i / 16) * q, z)) for q, z in ((.024, 0), (.023, .004), (.017, .0062), (0, .0075)) for i in range(17)]
post.mesh([tuple(q) for q in pts], facing([(k * 17 + i, k * 17 + i + 1, (k + 1) * 17 + i + 1, (k + 1) * 17 + i) for k in range(2) for i in range(16)] + [(34 + i, 35 + i, 51) for i in range(16)], pts, lambda c: Vector((0, 0, 1))), "step_gilt", closed=False, colour=GILT)
post.lathe([(.0085, 0), (.0085, .0025), (.0070, .0036), (0, .0036)], (.088, -.010, .0855), "step_gilt", 14, (90, 0, 0), caps=False, colour=GILT)
post.box((.0016, .0075, .0008), (.088, -.010, .0893), "step_paint", bevel=0, colour="#0c0a08")
for x in (-.114, .114):
    screw(post, (x, .186, .1000), (90, 0, 0), .0035)
# There is something in it: two, and nobody has come for them.
for k, (x, turn, v0, long) in enumerate(((.004, 3, .5, .150), (-.012, -4, 0, .138))):
    m = Matrix.Translation((x, .1035 - .0035 * k, .080 - .003 * k)) @ rotation((20, turn, 0))
    post.sheet(lambda u, v: tuple(m @ Vector(((.5 - u) * long, -.004 * v * v, -.012 + (.112 - .010 * k) * v))), 2, 4, "step_paper", uv_scale=(1, -.42), uv_at=(0, v0 + .5), colour=(1.7, 1.62, 1.45))
flap = part("letter_flap", (lm_ + (dm.to_3x3() @ Vector((0, 0, .098))) + UP * (.74 + .127)), (0, yaw, 0), turned=True, swing=dict(axis="x", sounds=["tink_0", "tink_1"], volume=.3, stiffness=90, damping=5, push=30, limit=40, radius=.08, at_local=[0, -.02, .01]), smooth_angle=40)
tip_ = rotation((-30, 0, 0))                                 # it rests on them
nest(flap, tip_, 0, -.0235, .186, .040, [(-.002, .001, None, None), (-.0015, .0055, "step_gilt", GILT), (.002, .0070, "step_gilt", GILT), (.005, .0055, "step_gilt", GILT), (.0065, .0048, "step_gilt", BRONZE)], ("step_gilt", GILT), k=2, fine=2)
flap.box((.189, .043, .003), tuple(tip_ @ Vector((0, -.0235, .0015))), "step_gilt", (-30, 0, 0), bevel=.001, colour=GILT)
flap.tube([(-.100, 0, .003), (.100, 0, .003)], .0050, "step_gilt", 10, colour=GILT, ends="round")
for x in (-.062, 0, .062):
    flap.lathe([(.0051, -.013), (.0062, -.012), (.0062, .012), (.0051, .013)], (x, 0, .003), "step_gilt", 10, (0, 0, 90), caps=False, colour=GILT)

lv = Vector((lm_.x, 1.27, lm_.z))
plate = part("doorstep_plate", tuple(lv), (0, yaw, 0), smooth_angle=40)
plate.box((.200, .300, .014), (0, 0, .007), "step_gilt", bevel=.005, segments=2, colour=GILT)
nest(plate, Matrix.Identity(4), 0, 0, .188, .288, [(-.0015, .0135, None, None), (-.0010, .0195, "step_gilt", GILT), (.0015, .0195, "step_gilt", GILT), (.0025, .0165, "step_gilt", BRONZE), (.0045, .0195, "step_paint", "#e6d9bd"), (.0060, .0215, "step_paint", CREAM)], ("step_paint", CREAM), k=3, fine=6)


def cutout(points, z0, z1, tone, mat="step_paint"):
    """A piece sawn to an outline of (x, y), and laid on the plate."""
    plate.plate(points, z1 - z0, (0, 0, z0), mat, bevel=.0009, colour=tone)


def visitor(x, y, z):
    """Whoever arrives, from behind: a coat, a head and two ears. y: where they stand."""
    coat = [(-.0085, 0), (.0085, 0), (.0078, .018), (.0058, .0235), (.0030, .0255), (-.0030, .0255), (-.0058, .0235), (-.0078, .018)]
    cutout([(x + a, y + b) for a, b in coat], z - .001, z + .0022, INK)
    plate.lathe([(.0068, 0), (.0062, .0026), (.0040, .0042), (0, .0050)], (x, y + .0315, z - .001), "step_paint", 16, (90, 0, 0), caps=False, colour=INK)
    for s in (-1, 1):
        plate.lathe([(1, 0), (.85, .0024), (0, .0036)], (x + s * .0036, y + .0420, z - .001), "step_paint", 10, (90, 0, 0), caps=False, colour=INK, scale=(.0021, 1, .0080))


# On the left, somebody who walks straight in, where it is light; on the right, somebody on the step, before a door that is shut.
for x, shut in ((.045, False), (-.045, True)):
    cx, lo_, hi_ = x + (.012 if shut else .006), .041, .117
    for s in (-1, 1):
        plate.box((.0052, hi_ - lo_, .0046), (cx + s * .0236, (lo_ + hi_) / 2, .0240), "step_paint", bevel=.0011, colour=INK)
    plate.box((.0580, .0060, .0052), (cx, hi_ + .0016, .0244), "step_paint", bevel=.0011, colour=INK)
    plate.box((.0420, hi_ - lo_ - .001, .0040), (cx, (lo_ + hi_) / 2, .0220), "step_paint", bevel=0, colour=GREEN if shut else "#f2bd5c")
    if shut:
        for y, tall in ((.0605, .026), (.0965, .030)):         # two panels, and a knob
            plate.box((.0290, tall, .0016), (cx, y, .0248), "step_paint", bevel=.0007, colour="#3a8069")
        plate.lathe([(.0024, 0), (.0022, .0016), (0, .0026)], (cx - .0168, .0785, .0238), "step_gilt", 12, (90, 0, 0), caps=False, colour=GILT)
        plate.box((.0800, .0050, .0060), (x, lo_ - .0030, .0232), "step_paint", bevel=.0012, colour=INK)
        visitor(cx - .0405, lo_ - .0008, .0226)
    else:
        a, b = cx - .0262, cx - .0400                          # the leaf, that stands open
        cutout([(a, lo_), (a, hi_), (b, hi_ + .0045), (b, lo_ - .0075)], .0210, .0252, GREEN)
        plate.lathe([(.0022, 0), (.0020, .0014), (0, .0022)], (b + .0032, .0780, .0250), "step_gilt", 12, (90, 0, 0), caps=False, colour=GILT)
        visitor(cx, lo_ + .0010, .0248)
KY = -.062
for i in range(2):
    a = math.radians(40 - 80 * i)
    plate.lathe([(.0070, 0), (.0062, .003), (.0035, .0045), (0, .005)], (-sin(a) * .066, KY + cos(a) * .066, .0212), "step_paint", 14, (90, 0, 0), caps=False, colour=INK)
plate.lathe([(.043, 0), (.043, .004), (.040, .007), (.040, .010), (.036, .0125), (.030, .0125)], (0, KY, .0212), "step_gilt", 36, (90, 0, 0), colour=GILT)
lever = part("doorstep_lever", tuple(lv + UP * KY + dm.to_3x3() @ Vector((0, 0, .034))), (0, yaw, 40), turned=True, smooth_angle=40,
             comfort={"which": 4, "from": 40, "step": -80, "words": ["Next time, arrive straight in", "Next time, arrive here first"]})
lever.lathe([(.028, 0), (.0275, .008), (.0225, .012), (.0210, .0160), (.0140, .0185), (0, .0185)], (0, 0, 0), "step_gilt", 24, (90, 0, 0), colour=GILT)
lever.curve([(0, .002, .012), (0, .020, .0175), (0, .038, .0215), (0, .053, .026)], [.0072, .0060, .0050, .0052], "step_gilt", 12, 3, colour=GILT)
lever.lathe([(.0050, -.004), (.0074, -.002), (.0074, .001), (.0055, .003)], (0, .0515, .0256), "step_gilt", 14, (18, 0, 0), caps=False, colour=GILT)
lever.ball(.0125, (0, .0625, .0285), "step_paint", (1, 1, 1), 16, colour=NAVY)


# -- the looking glass ----------------------------------------------------------------------------------------------------------------------------
gm, glong = wall_at(GLASS)
gy = yaw_of(GLASS)
GW, GH, GUP = 1.10, 2.16, .115
glass = part("looking_glass", tuple(gm @ Vector((0, 0, 0))), (0, gy, 0), solid=True, smooth_angle=40, touch=dict(sounds=["tink_0", "tink_1"], volume=.3))
glass.box((GW + .06, GH + .06, .009), (0, GUP + GH / 2, .0085), "step_paint", bevel=0, colour=INK)


def asleep(q):
    """What it shows until somebody asks it: the light of the room, a good way off. Under what remembered() puts there."""
    u, v = q.x / GW, (q.y - GUP) / GH
    c = mix("#40504f", "#8d9a92", ease(v * 1.1))
    c = mix(c, "#e6c48c", .70 * math.exp(-((u + .12) / .20) ** 2 - ((v - .90) / .10) ** 2))
    c = mix(c, "#d9a873", .34 * math.exp(-((u - .30) / .15) ** 2 - ((v - .56) / .24) ** 2))
    return mix(c, "#1f3a34", .5 * ease((.42 - v) / .10))


glass.sheet(lambda u, v: ((u - .5) * (GW - .036), GUP + .018 + (GH - .036) * v, .0225), 22, 40, "step_silver", colour=asleep)
# The edge of it was ground to a slope, and catches what is to one side.
for s, a, b in ((1, (-.5, 0), (.5, 0)), (1, (.5, 0), (.5, 1)), (1, (.5, 1), (-.5, 1)), (1, (-.5, 1), (-.5, 0))):
    pts = []
    for j in range(13):
        u, v = lerp(a[0], b[0], j / 12), lerp(a[1], b[1], j / 12)
        inn = Vector((max(-GW / 2 + .018, min(GW / 2 - .018, u * GW)), max(GUP + .018, min(GUP + GH - .018, GUP + v * GH)), .0225))
        pts += [Vector((u * GW, GUP + v * GH, .0165)), inn]
    glass.mesh([tuple(q) for q in pts], facing([(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(12)], pts, lambda c: Vector((0, 0, 1))), "step_silver", closed=False, colour=lambda q: mix(asleep(Vector((-q.x * .8, q.y + .22, 0))), "#e9e2cf", .16))
glass.bm.normal_update()
wrong = [f for f in glass.bm.faces if glass.slots[f.material_index] == "step_silver" and f.normal.z < 0]
if wrong:
    bmesh.ops.reverse_faces(glass.bm, faces=wrong)
for s in (-1, 1):
    glass.box((.050, GH + .10, .060), (s * (GW / 2 + .024), GUP + GH / 2, .030), "step_paint", bevel=.008, segments=2, colour=INK)
    for x, w_, z in ((.0125, .014, .0600), (.0385, .008, .0590)):
        bar(glass, Matrix.Translation((s * (GW / 2 + x), GUP + GH / 2, z)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), GH + .03, w_, .0075 if w_ > .01 else .004, GILT, n=6)
    bar(glass, Matrix.Translation((s * (GW / 2 + .001), GUP + GH / 2, .030)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), GH, .010, .020, BRONZE, n=4)
glass.box((GW + .16, .110, .075), (0, .060, .037), "step_paint", bevel=.010, segments=2, colour=INK)
glass.box((GW + .106, .014, .083), (0, .113, .041), "step_gilt", bevel=.004, segments=2, colour=GILT)
for i, (w_, tall) in enumerate(((GW + .13, .058), (.86, .054), (.56, .050), (.28, .046))):
    y = GUP + GH + .028 + .054 * i
    glass.box((w_, tall, .074 - .008 * i), (0, y, .037 - .004 * i), "step_paint", bevel=.007, colour=INK if i % 2 == 0 else GREEN)
    glass.box((w_ + .006, .010, .076 - .008 * i), (0, y + tall / 2 - .002, .042 - .004 * i), "step_gilt", bevel=.003, colour=GILT)
for k in range(9):                                       # it has a sun over it too, on the first two steps
    a = math.radians(14 + 19 * k)
    long = (.082, .056)[k % 2]
    ray(glass, Matrix.Translation((0, GUP + GH + .008, .0745)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.030, 0, 0)), long, .005, .012, .0095, (GILT, "#f0c878"), tip=.008)
r.spot("mirror", tuple(gm @ Vector((0, GUP + GH / 2, .030))), (0, gy, 0), name="doorstep_mirror", size=[GW - .012, GH - .012])
SCONCE = [gm @ Vector((s * .725, 1.66, .085)) for s in (-1, 1)]
for k, q in enumerate(SCONCE):
    p = part("sconce" + ("_2" if k else ""), (q.x, 0, q.z), (0, gy, 0), smooth_angle=40, touch=dict(sounds=["tink_0"], volume=.2, size=[.12, .7, .14], at_local=[0, 1.66, 0]))
    p.box((.105, .74, .020), (0, 1.66, -.074), "step_gilt", bevel=.006, colour=GILT)
    p.box((.070, .80, .022), (0, 1.66, -.068), "step_paint", bevel=.006, colour=GREEN)
    for y in (1.66 - .385, 1.66 + .385):
        screw(p, (0, y, -.0570), (90, 0, 0), .0045)
    # Opal glass, pressed in flutes: bright where it is thin, over the wire.
    def tube_(j, i, n=32):
        y = (0, .008, .10, .26, .42, .512, .520)[j]
        w_ = (.031, .0355, .0365, .0365, .0365, .0355, .031)[j] * (1 if i % 2 else .945)
        return cos(TAU * i / n) * w_, 1.40 + y, sin(TAU * i / n) * w_
    p.loft([[tube_(j, i) for i in range(32)] for j in range(7)], LIT, colour=lambda c: mix(mix("#d99a52", "#fbcd8e", ease((math.hypot(c.x, c.z) - .0340) / .0022)), "#fbeed6", .80 * ease(1.15 - abs(c.y - 1.66) / .27)))
    for y, turn in ((1.402, 180), (1.918, 0)):
        p.lathe([(.0385, -.014), (.0445, -.010), (.0410, -.002), (.0430, .008), (.0330, .018), (.0330, .024), (.0250, .028), (.0235, .044), (.0090, .051), (.0095, .058), (0, .066)], (0, y, 0), "step_gilt", 18, (turn, 0, 0), colour=GILT)
        s = 1 if turn == 0 else -1
        p.curve([(0, y + s * .010, -.030), (0, y + s * .016, -.044), (0, y + s * .010, -.060)], [.0085, .0075, .0095], "step_gilt", 10, 2, colour=GILT)
        p.lathe([(.0165, 0), (.0160, .004), (.0095, .008)], (0, y + s * .010, -.0575), "step_gilt", 14, (90, 0, 0), caps=False, colour=GILT)

# -- the lamp ------------------------------------------------------------------------------------------------------------------------------------
top = high(C.x, C.z)
LAMP = Vector((C.x, top - .30, C.z))
lamp = part("ceiling_lamp", (C.x, top, C.z), swing=dict(sounds=["jar_4", "tink_0"], volume=.25, stiffness=40, damping=1.2, push=8, limit=4, radius=.3, at_local=[0, -.28, 0]), smooth_angle=40)
lamp.lathe([(0, -.062), (.018, -.060), (.032, -.049), (.098, -.045), (.107, -.038), (.116, -.026), (.118, -.014), (.145, -.011), (.150, .02)], (0, 0, 0), "step_gilt", 24, colour=GILT)
for k in range(3):
    a = TAU * k / 3 + .4
    lamp.lathe([(.011, -.004), (.010, .003), (.0055, .007)], (sin(a) * .075, -.047, cos(a) * .075), "step_gilt", 12, (180, 0, 0), caps=False, colour=GILT)
    lamp.tube([(sin(a) * q, y, cos(a) * q) for q, y in ((.075, -.04), (.13, -.1165), (.19, -.200))], .0050, "step_gilt", 10, colour=GILT)
    lamp.ball(.0095, (sin(a) * .1325, -.120, cos(a) * .1325), "step_gilt", seg=8, colour=GILT)
    lamp.ball(.0100, (sin(a) * .1935, -.205, cos(a) * .1935), "step_gilt", seg=8, colour=GILT)
for i, (w_, y, tall) in enumerate(((.235, -.215, .062), (.170, -.278, .056), (.105, -.335, .050))):
    n = (56, 44, 32)[i]
    bowl_ = [[(cos(TAU * j / n) * w_ * q * (1 if j % 2 else .972), y - tall * v, sin(TAU * j / n) * w_ * q * (1 if j % 2 else .972)) for j in range(n)] for q, v in ((.905, 1), (.972, .62), (1, .22), (1, .02))]
    for a, b in zip(bowl_, bowl_[1:]):
        pts = [Vector(q) for q in a + b]
        lamp.mesh([tuple(q) for q in pts], facing([(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], pts, lambda c: Vector((c.x, -.02, c.z))), LIT, closed=False, _round=True,
                  colour=lambda c, t=i, w_=w_, y=y, tall=tall: mix(mix("#dd9c54", "#fcd9a2", ease((math.hypot(c.x, c.z) / w_ - .90 + .05 * (y - c.y) / tall) / .07)), "#fbf0da", .12 + .24 * t + .25 * ease(1 - abs((y - c.y) / tall - .45) * 2)))
    lamp.lathe([(w_ * .90, -.007), (w_ + .006, -.0065), (w_ + .013, -.001), (w_ + .006, .0065), (w_ * .90, .010)], (0, y, 0), "step_gilt", (42, 34, 26)[i], colour=GILT)
lamp.tube([(0, -.20, 0), (0, -.41, 0)], .010, "step_gilt", 8, caps=False, colour=GILT)
lamp.lathe([(0, -.446), (.0080, -.440), (.0050, -.427), (.0180, -.414), (.0200, -.404), (.0330, -.395), (.060, -.3895), (.0880, -.3890), (.0985, -.383), (.0985, -.379)], (0, 0, 0), "step_gilt", 24, colour=GILT, caps=False)
lamp.lathe([(.226, -.218), (0, -.212)], (0, 0, 0), LIT, 24, caps=False, colour="#ffecc8")


# -- the evening --------------------------------------------------------------------------------------------------------------------------------------
wm, wlong = wall_at(WINDOW)
wy = yaw_of(WINDOW)
WW, W0, W1 = 1.16, 1.02, 2.46
win = part("evening_window", tuple(wm @ Vector((0, 0, 0))), (0, wy, 0), solid=True, smooth_angle=40)
win.sheet(lambda u, v: ((u - .5) * WW, W0 + (W1 - W0) * v, .012), 2, 2, "step_view", colour="#ffffff", uv_scale=(-822 / 1024, 1), uv_at=(823 / 1024, 0))
win.bm.normal_update()
if next(iter(win.bm.faces)).normal.z < 0:
    bmesh.ops.reverse_faces(win.bm, faces=win.bm.faces[:])
for s in (-1, 1):
    win.box((.055, W1 - W0 + .04, .075), (s * (WW / 2 + .020), (W0 + W1) / 2 + .01, .034), "step_paint", bevel=.008, colour=INK)
    bar(win, Matrix.Translation((s * (WW / 2 - .0095), (W0 + W1) / 2, .012)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), W1 - W0, .012, .030, GILT, n=5)
    win.box((.016, W1 - W0, .040), (s * WW / 6, (W0 + W1) / 2, .030), "step_gilt", bevel=.004, segments=2, colour=GILT)
win.box((WW + .11, .055, .080), (0, W1 + .020, .036), "step_paint", bevel=.008, colour=INK)
# The sill, with a nose on it, and a board under that.
win.loft([[(s * (WW / 2 + .120 - e), y, z) for s, z in ((-1, -.006), (1, -.006), (1, front), (-1, front))] for y, front, e in ((-.032 + W0, .146, .016), (-.0305 + W0, .152, .012), (-.024 + W0, .1595, .006), (-.012 + W0, .1675, 0), (0 + W0, .1660, .001), (.0055 + W0, .1610, .005), (.0080 + W0, .1540, .012))], "step_paint", colour=IVORY, soft=False)
win.box((WW + .16, .034, .024), (0, W0 - .047, .010), "step_paint", bevel=.006, colour=IVORY)
for k in range(1, 8):                                          # its own half a sun, let into the top of it
    a = math.pi + math.pi * k / 8
    d = Vector((cos(a), sin(a)))
    t1 = min((WW / 2) / max(1e-6, abs(d.x)), .52)
    c = Vector((0, W1)) + d * (.13 + t1) / 2
    bar(win, place((c.x, c.y, .010), (0, 0, math.degrees(a))), t1 - .13, .0115, .021, GILT, n=2)
win.tube([(cos(math.pi + math.pi * k / 16) * .13, W1 + sin(math.pi + math.pi * k / 16) * .13, .0185) for k in range(17)], .0080, "step_gilt", 6, caps=False, _smooth=True, colour=GILT)
win.tube([(cos(math.pi + math.pi * k / 32) * .52, W1 + sin(math.pi + math.pi * k / 32) * .52, .0185) for k in range(33)], .0080, "step_gilt", 6, caps=False, _smooth=True, colour=GILT)
win.tube([(.92 - 1.84 * k / 8, 2.625, .115) for k in range(9)], .014, "step_gilt", 12, colour=GILT)
for s in (-1, 1):
    win.lathe([(.014, 0), (.0185, .003), (.0105, .013), (.0180, .022), (.0250, .038), (.0210, .053), (.0080, .063), (.0070, .069), (0, .074)], (s * .918, 2.625, .115), "step_gilt", 14, (0, 0, -90 * s), caps=False, colour=GILT)
    win.lathe([(.026, 0), (.026, .004), (.020, .009), (.0095, .014), (.0085, .098)], (s * .84, 2.625, .001), "step_gilt", 16, (90, 0, 0), caps=False, colour=GILT)
    win.lathe([(.0145, -.007), (.0180, -.005), (.0180, .005), (.0145, .007)], (s * .84, 2.625, .115), "step_gilt", 16, (0, 0, 90), caps=False, colour=GILT)
FOLDS = 6
for s in (-1, 1):                                              # velvet, tied back
    def hang(u, v, s=s):
        u = u if s < 0 else 1 - u                              # so that it faces the room, whichever side it hangs
        bent = lambda t: t - .65 * sin(TAU * (t - .60)) / TAU     # the net is closest where the cord is
        v = (bent(v) - bent(0)) / (bent(1) - bent(0))
        tied = math.exp(-((v - .60) / .20) ** 2)
        gather = 1 - .56 * tied
        w = u * FOLDS
        body = ease((v - .02) / .10)                           # pinched at the top, and let go below that
        own = .75 + .45 * noise.noise(Vector((math.floor(w + .5) * 3.1, s * 5, v * .9)))
        wander = .30 * noise.noise(Vector((w * .6, s * 3, v * 2.2))) * body
        across = .93 - .36 * (u + wander / FOLDS * .7) * gather - .02 * (1 - gather)
        pinch = math.exp(-(((w + .5) % 1 - .5) / .16) ** 2)
        fold = lerp(.020 * pinch - .008, .030 * own * cos(TAU * (w + wander)) - .004 * cos(2 * TAU * (w + wander)), body) * (1 - .42 * tied)
        return s * across, 2.592 - 2.482 * v + .006 * cos(TAU * w) * (1 - body), .115 + fold + .012 * tied

    def velvet(q):
        """It is lightest on the turn of a fold, where the nap opens, and dark down in between."""
        k = ease(.5 + (q.z - .115) * 22)
        c = mix("#0d3129", "#2a6b58", k)
        return tuple(v * (1 + .22 * noise.noise(q * 6)) for v in (mix(c, "#0f332b", .45) if q.y < .175 and q.y > .163 else c))
    cur = part("curtain" + ("" if s < 0 else "_2"), tuple(wm @ Vector((0, 0, 0))), (0, wy, 0), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3, size=[.45, 2.2, .25], at_local=[s * .75, 1.4, .12]), smooth_angle=70)
    cur.sheet(hang, FOLDS * 6, 15, "step_velvet", uv_scale=(2.6, 8), colour=velvet)
    for k in range(FOLDS + 1):                                 # what it hangs by
        x = s * (.93 - .36 * k / FOLDS)
        x -= s * .006 * (1 if k == 0 else -1 if k == FOLDS else 0)
        cur.tube([(x, 2.6195 + cos(t) * .0225, .115 + sin(t) * .0225) for t in (TAU * j / 9 for j in range(10))], .0027, "step_gilt", 4, _smooth=True, colour=GILT)
    y = 2.592 - 2.482 * .60
    for dy, dz in ((.0120, 0), (-.0115, .005)):                  # a cord, twice round, and the tassel of it
        cur.curve([(s * .952, y + .050 + dy, .030), (s * .962, y + .034 + dy, .085), (s * .945, y + .012 + dy, .152 + dz), (s * .880, y - .004 + dy, .186 + dz), (s * .805, y - .004 + dy, .186 + dz), (s * .742, y + .012 + dy, .152 + dz), (s * .728, y + .034 + dy, .095), (s * .790, y + .050 + dy, .058), (s * .922, y + .044 + dy, .022)], .0085, "step_cord", 7, 3, colour="#d9a45a")
    cur.lathe([(.014, 0), (.014, .004), (.006, .008), (.006, .030)], (s * .952, y + .050, .001), "step_gilt", 14, (90, 0, 0), caps=False, colour=GILT)
    tx, tz = s * .842, .203
    cur.curve([(s * .845, y - .0155, .191), (tx, y - .034, tz + .003), (tx, y - .062, tz)], .0055, "step_cord", 8, 3, colour="#d9a45a")
    cur.lathe([(.0070, .012), (.0155, .003), (.0175, -.009), (.0110, -.021), (.0142, -.027), (.0110, -.034)][::-1], (tx, y - .070, tz), "step_cord", 14, caps=False, colour="#cf9a50")
    skirt = lambda j, i: (tx + sin(TAU * i / 22) * (.0105, .0150, .0185, .0200)[j] * (1 + (.08 if i % 2 else -.08)), y - .070 - (.032, .050, .085, .128)[j] - (.004 * (i % 3) if j == 3 else 0), tz + cos(TAU * i / 22) * (.0105, .0150, .0185, .0200)[j] * (1 + (.08 if i % 2 else -.08)))
    cur.loft([[skirt(j, i) for i in range(22)] for j in range(4)][::-1], "step_felt", colour=lambda q, m=y - .070: mix("#8a5f2c", "#e3b66c", ease(1.1 - (m - q.y) / .14) * .7 + .3 * (noise.noise(q * 260) + .5)))
# An aspidistra. There is always one.
pot = part("window_plant", tuple(wm @ Vector((.30, W0 + .008, .098))), (0, wy, 0), swing=dict(stands=True, sounds=["rustle_0"], volume=.25, stiffness=40, damping=1.6, push=20, limit=9, radius=.18, at_local=[0, .22, .02]), smooth_angle=60)
pot.lathe([(.040, 0), (.0445, .0015), (.0465, .006), (.0615, .080), (.0665, .084), (.0690, .094), (.0670, .1030), (.0630, .1040), (.0590, .1020), (.0575, .094), (.0560, .086)], (0, 0, 0), "step_paint", 26, colour=lambda q: mix(NAVY, "#3b6c92", .7 * ease((q.y - .076) / .03)))
pot.lathe([(.0600, .070), (.0622, .0715), (.0640, .0765), (.0640, .0785)], (0, 0, 0), "step_gilt", 30, caps=False, colour=GILT)
pot.lathe([(.0575, .087), (.040, .0885), (.018, .0915), (0, .090)], (0, 0, 0), "step_mat", 16, caps=False, colour=lambda q: mix("#2c1c12", "#5a3c26", ease(.5 + noise.noise(q * 70))))
for k in range(13):
    a = k * 2.39996
    old = k / 12                                               # the first are the youngest: short, upright, and light
    out = Vector((sin(a), 0, cos(a) * .55 + .28)).normalized()
    long, wide = lerp(.20, .30, old) * rng.uniform(.9, 1.1), rng.uniform(.026, .036)
    side = out.cross(UP).normalized()
    lean, flop, twist = lerp(.10, .52, old), lerp(.10, .50, old), rng.uniform(-.35, .35)
    base = Vector((sin(a) * .014, .086, cos(a) * .014))

    def spine(t, out=out, long=long, lean=lean, flop=flop, base=base):
        return base + out * long * (lean * .45 * t + lean * .85 * t * t) + UP * long * (1.06 * t - flop * t * t)

    def blade(u, v, spine=spine, wide=wide, side=side, long=long, twist=twist, out=out, k=k):
        t = .26 + .74 * v
        body = max(.045, sin(math.pi * min(1, .04 + .96 * v ** .82)) ** .80) if v < 1 else 0
        w = (u - .5) * 2
        turn = Matrix.Rotation(twist * v, 3, out)
        ripple = .0035 * sin(v * 15 + k) * abs(w) ** 2
        return spine(t) + (turn @ side) * w * wide * body + UP * (abs(w) ** 1.3 * .013 * body + ripple * body)
    fresh = mix("#3a6b3a", "#86b062", .8 - .75 * old)
    pot.sheet(blade, 4, 8, "step_leaf", uv_scale=(1, 1), colour=lambda q, f=fresh: tuple(c * (1 + .30 * noise.noise(q * 9)) for c in mix(f, "#24482c", .55 * ease((.15 - q.y) / .1))))
    pot.tube([tuple(spine(t)) for t in (0, .13, .28)], [.0030, .0026, .0010], "step_paint", 6, caps=False, _smooth=True, colour=mix("#5f7f45", "#3d5a30", old))


# -- by the hooks -------------------------------------------------------------------------------------------------------------------------------------
hm, hlong = wall_at(HOOKS)
hy = yaw_of(HOOKS)
hooks = part("coat_hooks", tuple(hm @ Vector((0, 0, 0))), (0, hy, 0), solid=True, smooth_angle=40, touch=dict(sounds=["metal_0", "metal_2"], volume=.35))
plank(hooks, (1.02, .120, .020), (0, 1.76, .010), bevel=.005)
plank(hooks, (.985, .086, .008), (0, 1.758, .0215), mix(WALNUT, "#c9b3a6", .10), bevel=.003)
hooks.box((1.04, .012, .032), (0, 1.823, .016), "step_gilt", bevel=.0035, segments=2, colour=GILT)
for x in (-.39, -.13, .13, .39):
    outline_ = [(sin(TAU * i / 20) * .0155 * (1 + .10 * cos(TAU * i / 20 * 2)), cos(TAU * i / 20) * .0400) for i in range(20)]
    hooks.loft([[(x + a * k_, 1.765 + b * k_, z) for a, b in outline_] for k_, z in ((1, .0245), (1, .0278), (.80, .0305))], "step_gilt", colour=GILT)
    hooks.curve([(x, 1.781, .029), (x, 1.776, .052), (x, 1.779, .078), (x, 1.797, .099), (x, 1.828, .104)], [.0090, .0070, .0064, .0062, .0056], "step_gilt", 9, 3, colour=GILT)
    hooks.lathe([(.0056, -.004), (.0085, 0), (.0070, .003), (.0118, .009), (.0118, .019), (.0060, .026), (0, .0275)], (x, 1.828, .104), "step_gilt", 16, caps=False, colour=GILT)
    hooks.curve([(x, 1.750, .029), (x, 1.733, .046), (x, 1.731, .064), (x, 1.744, .078)], [.0080, .0064, .0060, .0056], "step_gilt", 8, 2, colour=GILT)
    hooks.ball(.0078, (x, 1.7475, .0795), "step_gilt", seg=10, colour=GILT)
    for y in (1.7925, 1.7365):
        screw(hooks, (x, y, .0300), (90, 0, 0), .0036)

scarf = part("scarf", tuple(hm @ Vector((.13, 1.795, .072))), (0, hy, 0), turned=True, swing=dict(sounds=["cloth_0", "cloth_1"], volume=.3, stiffness=16, damping=1.4, push=24, limit=16, radius=.22, at_local=[0, -.40, .02]), smooth_angle=70)
BANDS = ("#a63d2f", "#efe0c2", "#1f4f73", "#efe0c2", "#c9862f", "#efe0c2")
BAND, ROWS = .072, 2                                            # a band is eight stitches tall
for s, n, z_ in ((-1, 12, .046), (1, 10, .004)):
    long = n * BAND
    def tail(u, v, s=s, long=long, z_=z_):
        wide = lerp(.050, .160, ease(v * 2.6)) * (1 + .03 * noise.noise(Vector((v * 6, s, 0))))
        loose_ = ease(v * 2.2)
        deep = lerp(.016, .0075, loose_) * sin(u * (7.5 + s) + s * 1.3 + 1.1 * noise.noise(Vector((v * 2.6, s * 4, 1)))) + .006 * noise.noise(Vector((u * 2.2, v * 7, s * 3))) * loose_
        curl = -.010 * (abs(u - .5) * 2) ** 4 * loose_           # stocking stitch rolls in at its edges
        return s * lerp(.012, .052, ease(v * 2)) + (u - .5) * wide + .006 * sin(v * 5 + s), -long * v + .012, z_ * ease(v * 5) + deep + curl + .016
    before = len(scarf.bm.faces)
    scarf.sheet(tail, 8, n * ROWS, "step_knit", uv_scale=(5, long / .036), colour="#ffffff")
    by_face(scarf, before, lambda q: BANDS[int((.012 - q.y) / BAND + (0 if s < 0 else 2)) % 6])
    last = BANDS[(n - 1 + (0 if s < 0 else 2)) % 6]
    for i in range(11):                                        # the fringe: four threads to a knot
        q = Vector(tail((i + .5) / 11, 1)) + Vector((0, 0, -.003))
        scarf.ball(.0062, tuple(q + Vector((0, -.003, 0))), "step_felt", (1, 1.1, 1), 5, colour=last)
        for j in range(2):
            d = Vector((rng.uniform(.002, .011) * (2 * j - 1), -.060 - rng.uniform(0, .010), rng.uniform(.002, .007) * (1 - 2 * j)))
            q = Vector(tail((i + .5) / 11, 1)) + Vector(((2 * j - 1) * .0030, -.002, -.003 + (1 - 2 * j) * .0030))   # side by side, not one in the other
            scarf.tube([q, q + d * .5 + Vector((rng.uniform(-.003, .003), 0, rng.uniform(-.003, .003))), q + d], [.0026, .0024, .0015], "step_felt", 3, caps=False, _smooth=True, colour=mix(last, "#ffffff", .12 * j))
scarf.curve([(-.046, -.016, .010), (-.032, .010, .020), (-.010, .022, .027), (.012, .021, .027), (.034, .008, .020), (.044, -.018, .010)], [.014, .021, .024, .024, .021, .014], "step_knit", 12, 3, colour="#a63d2f", ends="round")

hat = part("hat", tuple(hm @ Vector((-.39, 1.822, .094))), (0, hy, 0), turned=True, swing=dict(sounds=["cloth_1"], volume=.25, stiffness=26, damping=1.6, push=24, limit=14, radius=.14, at_local=[0, -.05, .06]), smooth_angle=70)
hm_ = place((0, -.0640, -.0080), (74, 0, 6))
HN = 44
CUT = [(.1535, .0065), (.1560, .0095), (.1545, .0125), (.140, .0085), (.124, .0040), (.108, .0025), (.0945, .0040), (.0895, .0110), (.0880, .030), (.0865, .050), (.0835, .070), (.0790, .086), (.0720, .0965), (.0620, .1010), (.0500, .0985), (.036, .0925), (.018, .0875)]


def felt(out, up):
    """A ring of a trilby: egg-shaped, the brim up behind and down in front, the crown pinched and creased along the top."""
    ring = []
    for i in range(HN):
        a = TAU * i / HN
        x_, z_, y = sin(a) * out * .88, cos(a) * out * 1.08, up
        brim = ease((out - .092) / .05)
        if up < .03:
            y += brim * (.020 * abs(sin(a)) ** 2 - .016 * ease(cos(a) * 1.3) + .012 * ease(-cos(a) * 1.4))
        high_ = ease((up - .035) / .055)
        around = abs(math.atan2(sin(a), cos(a)))
        pinch = math.exp(-((around - .62) / .34) ** 2) * high_
        x_ *= 1 - .26 * pinch
        z_ *= 1 - .12 * pinch
        y -= .014 * ease(cos(a)) * high_
        if out < .075 and up > .08:                             # the crease, from front to back
            y -= .010 * math.exp(-(x_ / .017) ** 2) * ease(1.15 - abs(z_) / .070)
        y += .0012 * noise.noise(Vector((x_ * 30, y * 30, z_ * 30)))
        ring.append(tuple(hm_ @ Vector((x_, y, z_))))
    return ring


skin = lambda rows, tone, end=None: hat.mesh([q for row in rows for q in row] + ([end] if end else []),
    [(k * HN + i, k * HN + (i + 1) % HN, (k + 1) * HN + (i + 1) % HN, (k + 1) * HN + i) for k in range(len(rows) - 1) for i in range(HN)] + ([((len(rows) - 1) * HN + i, (len(rows) - 1) * HN + (i + 1) % HN, len(rows) * HN) for i in range(HN)] if end else []),
    "step_felt", closed=False, _round=True, colour=tone)
worn_ = lambda q: mix("#66594b", "#94836d", .55 * ease((hm_.inverted() @ q).y / .10) + .30 * noise.noise(q * 16))
skin([felt(*c) for c in CUT], worn_, tuple(hm_ @ Vector((0, .0775, 0))))
skin([felt(out, up) for out, up in ((.088, -.0020), (.106, -.0025), (.124, .0000), (.140, .0045), (.1535, .0065))], "#4a4037")
hat.mesh([q for out, up in ((.0890, .002), (.080, .030)) for q in felt(out, up)], [((i + 1) % HN, i, HN + i, HN + (i + 1) % HN) for i in range(HN)], "step_felt", closed=False, _round=True, colour="#3a312a")
ribbon = [[tuple(hm_ @ Vector((sin(TAU * i / HN) * w_ * .88, y, cos(TAU * i / HN) * w_ * 1.08))) for i in range(HN)] for w_, y in ((.0895, .0045), (.0925, .0052), (.0925, .016), (.0920, .0285), (.0885, .0292))]
hat.mesh([q for row in ribbon for q in row], [(k * HN + i, k * HN + (i + 1) % HN, (k + 1) * HN + (i + 1) % HN, (k + 1) * HN + i) for k in range(4) for i in range(HN)], "step_cloth", closed=False, _round=True, colour=NAVY)
for s in (-1, 1):                                              # tied on the left, with a jay's feather in it
    pts = [hm_ @ Vector((.0815 + lift, .0165 + dy, .006 + s * dz)) for dz, tall in ((0, .0050), (.012, .0095), (.024, .0105)) for dy, lift in ((-tall, .002), (0, .0065 if dz else .0085), (tall, .002))]
    hat.mesh([tuple(q) for q in pts], facing([(a, a + 1, a + 4, a + 3) for a in (0, 1, 3, 4)], pts, lambda c: hm_.to_3x3() @ Vector((1, 0, 0))), "step_cloth", closed=False, _round=True, colour="#255079")
hat.box((.0060, .0235, .0095), tuple(hm_ @ Vector((.0885, .0165, .006))), "step_cloth", (74, 0, 6), bevel=.0025, colour="#1a3f61")
quill = [hm_ @ Vector((.0880 + .010 * t, .012 + .062 * t, -.004 - .030 * t * t)) for t in (j / 7 for j in range(8))]
pts = [q + (hm_.to_3x3() @ Vector((0, .35 * s, s))) * (.0010 if j < 2 else .0085 * sin(math.pi * min(1, (j - 1) / 6.4)) ** .6) for j, q in enumerate(quill) for s in (-1, 1)]
hat.mesh([tuple(q) for q in pts], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(7)], "step_felt", closed=False, _round=True, colour=lambda q: ("#3f7ea6", "#e8e2d2", "#22303c")[int(((hm_.inverted() @ q).y - .01) / .0125) % 3])
hat.bm.normal_update()

stand_at = hm @ Vector((-.56, 0, .185))
stand = part("umbrella_stand", tuple(stand_at), (0, hy, 0), solid=True, touch=dict(sounds=["tink_0", "tink_1"], volume=.3, size=[.3, .6, .3], at_local=[0, .3, 0]), smooth_angle=40)
stand.lathe([(.098, 0), (.113, .008), (.113, .026), (.098, .040), (.094, .052), (.0965, .110), (.1015, .20), (.108, .300), (.116, .385), (.128, .470), (.134, .506), (.126, .510), (.120, .470), (.108, .380), (.090, .150), (.086, .050), (0, .046)], (0, 0, 0), "step_paint", 28,
            colour=lambda q: mix(GREEN if math.hypot(q.x, q.z) > .5 * (.094 + .128) * .8 else GREEN_DEEP, "#3c8a72", .35 * ease((q.y - .1) / .4)))
for y, w_ in ((.178, .1002), (.446, .1244)):
    stand.lathe([(w_ - .002, -.002), (w_ + .0036, .001), (w_ + .0036, .007), (w_ - .001, .011)], (0, y, 0), "step_gilt", 28, caps=False, colour=GILT)
stand.lathe([(.126, .505), (.137, .505), (.1425, .511), (.1405, .518), (.134, .5205), (.1255, .517)], (0, 0, 0), "step_gilt", 32, colour=GILT, caps=False)
for k in range(9):                                       # leaves, standing up round it between the two bands
    a = TAU * k / 9
    d = Vector((sin(a), 0, cos(a)))
    pts = [Vector((sin(a + da) * (q + .0018), y, cos(a + da) * (q + .0018))) for y, q, da in ((.200, .1020, 0), (.27, .1062, -.13), (.27, .1100, 0), (.27, .1062, .13), (.345, .1120, -.15), (.345, .1163, 0), (.345, .1120, .15), (.425, .1235, 0))]
    stand.mesh([tuple(q) for q in pts], facing([(0, 1, 2), (0, 2, 3), (1, 4, 5, 2), (2, 5, 6, 3), (4, 7, 5), (5, 7, 6)], pts, lambda c, d=d: d), "step_paint", closed=False, colour="#3f8d75")
for k, (tone, tilt, turn, long, crook) in enumerate((("#1f4060", 7, 20, .92, True), ("#8c2f2c", 9, 150, .86, False), ("#22252a", 8, 262, .95, True))):
    u_ = part("umbrella" + ("" if k == 0 else f"_{k + 1}"), tuple(stand_at + UP * .052), (0, turn, 0), swing=dict(stands=True, sounds=["wood_1", "tink_0"], volume=.3, stiffness=50, damping=2, push=14, limit=3, radius=.12, at_local=[0, .75, 0]), smooth_angle=50)
    m = place((0, 0, -.036), (tilt, 0, 0))
    n = 24
    WRAP = ((.0070, .02), (.0150, .06), (.0265, .17), (.0335, .30), (.0345, .37), (.0305, .405), (.0345, .45), (.0330, .56), (.0240, .645), (.0110, .69))

    def furled(j, i):
        """Eight folds, wound round the stick one over another: each goes out slowly and comes back in at once."""
        rad, y = WRAP[j]
        f = (i % 3) / 3
        rad *= (.90, 1.03, 1.12)[i % 3] if 0 < j < len(WRAP) - 1 else 1
        a = TAU * (i + (.45 if i % 3 == 2 else 0)) / n + y * 2.6
        return m @ Vector((sin(a) * rad, y * long / .95, cos(a) * rad))
    deep = lambda q, t=tone, mi=m.inverted(): mix(mix(t, "#07080a", .60), mix(t, "#ffffff", .05), ease((math.hypot((mi @ q).x, (mi @ q).z) / max(.008, next((lerp(a[0], b[0], ((mi @ q).y * .95 / long - a[1]) / (b[1] - a[1])) for a, b in zip(WRAP, WRAP[1:]) if a[1] <= (mi @ q).y * .95 / long <= b[1]), .02)) - .88) / .24))
    u_.loft([[tuple(furled(j, i)) for i in range(n)] for j in range(len(WRAP))], "step_cloth", colour=deep)
    # The strap that keeps it shut, and its button.
    y = .405 * long / .95
    u_.lathe([(.0325, -.008), (.0338, -.007), (.0338, .007), (.0325, .008)], tuple(m @ Vector((0, y, 0))), "step_cloth", 18, (tilt, 0, 0), caps=False, colour=mix(tone, "#ffffff", .06))
    u_.lathe([(.0058, 0), (.0052, .0018), (0, .0026)], tuple(m @ Vector((0, y, .0338))), "step_gilt", 12, (90 + tilt, 0, 0), caps=False, colour=GILT)
    u_.lathe([(.0032, 0), (.0042, .002), (.0048, .030), (.0080, .032), (.0085, .042), (.0070, .046)], tuple(m @ Vector((0, 0, 0))), "step_gilt", 12, (tilt, 0, 0), colour=GILT)
    s0 = .69 * long / .95
    if crook:
        pts = [m @ Vector((0, s0 - .01, 0)), m @ Vector((0, (s0 + long) / 2 - .03, 0)), m @ Vector((0, long - .06, 0))] + [m @ Vector((0, long - .06 + sin(a) * .036, .036 - cos(a) * .036)) for a in (math.radians(b_) for b_ in range(18, 211, 24))]
        u_.tube(pts, [.0078, .0088, .0096] + [.0096] * 6 + [.0102, .0106, .0100], "step_wood", 10, _smooth=True, colour="#c99a6e", ends="round")
    else:
        u_.tube([m @ Vector((0, s0 - .01, 0)), m @ Vector((0, long - .05, 0))], .0078, "step_wood", 12, colour="#c99a6e")
        u_.lathe([(.0095, 0), (.0125, .004), (.0110, .009), (.0130, .014), (.0165, .024), (.0185, .036), (.0175, .049), (.0130, .061), (.0070, .067), (0, .069)], tuple(m @ Vector((0, long - .06, 0))), "step_wood", 20, (tilt, 0, 0), colour="#a9754c")
    u_.lathe([(.0095, -.012), (.0112, -.010), (.0112, .008), (.0128, .0115), (.0095, .015)], tuple(m @ Vector((0, s0 + .012, 0))), "step_gilt", 16, (tilt, 0, 0), caps=False, colour=GILT)


# -- the bench, and who jumps over it -------------------------------------------------------------------------------------------------------------------------
bm_, blong = wall_at(BENCH)
by = yaw_of(BENCH)
bench = part("bench", tuple(bm_ @ Vector((0, 0, 0))), (0, by, 0), solid=True, touch=dict(sounds=["cloth_0", "wood_0"], volume=.3, size=[1.3, .3, .45], at_local=[0, .42, .26]), smooth_angle=50)


def outline(w_, d_, n=9, k=5):
    """Square to the wall, and round at the front corners. k: how many lengths the front is in."""
    rad = d_ * .62
    out = [(lerp(-w_ / 2, w_ / 2, j / 6), 0) for j in range(7)] + [(w_ / 2, (d_ - rad) / 2)]
    out += [(w_ / 2 - rad + cos(a) * rad, d_ - rad + sin(a) * rad) for a in (math.pi / 2 * i / n for i in range(n + 1))]
    out += [(lerp(w_ / 2 - rad, -w_ / 2 + rad, j / k), d_) for j in range(1, k)]
    out += [(-w_ / 2 + rad - sin(a) * rad, d_ - rad + cos(a) * rad) for a in (math.pi / 2 * i / n for i in range(n + 1))] + [(-w_ / 2, (d_ - rad) / 2)]
    return out


def ring_of(w_, d_, y, by=0):
    return [(x, y, .024 + z) for x, z in outline(w_ - 2 * by, d_ - by)]


# Below the seat it is reeded, all the way round to the wall.
line_ = [Vector((x, 0, .024 + z)) for x, z in outline(1.212, .407, 24, 60)[7:]] + [Vector((-.606, 0, .024))]
runs = [0]
for a, b in zip(line_, line_[1:]):
    runs.append(runs[-1] + (b - a).length)
REEDS = round(runs[-1] / .031)
path = []
for i in range(REEDS * 4 + 1):
    s_ = runs[-1] * i / (REEDS * 4)
    j = min(len(runs) - 2, next((j for j in range(len(runs) - 1) if runs[j + 1] >= s_), len(runs) - 2))
    q = line_[j].lerp(line_[j + 1], (s_ - runs[j]) / max(1e-9, runs[j + 1] - runs[j]))
    n_ = (line_[j + 1] - line_[j]).cross(UP) * -1
    n_ = n_.normalized() if n_.length > 1e-9 else Vector((0, 0, 1))
    if n_.dot(q - Vector((0, 0, .16))) < 0:
        n_ = -n_
    path.append(q + n_ * (0, .0055, .0078, .0055)[i % 4])
pts = [q + UP * y for y in (.088, .318) for q in path]
n = len(path)
bench.mesh([tuple(q) for q in pts], facing([(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(1) for i in range(n - 1)], pts, lambda c: c - Vector((0, c.y, .16))), "step_paint", closed=False, colour=lambda q: mix(INK, "#3a3f47", .3 * ease((q.y - .1) / .2)))
bench.loft([ring_of(1.262, .432, .0), ring_of(1.262, .432, .070), ring_of(1.254, .428, .078), ring_of(1.236, .419, .082), ring_of(1.230, .416, .092)], "step_paint", colour=INK, soft=False)
for y0, w_, d_, t in ((.092, 1.236, .419, .0085), (.318, 1.244, .424, .010)):
    bench.loft([ring_of(w_, d_, y0, .006), ring_of(w_, d_, y0 + t * .3), ring_of(w_, d_, y0 + t * .7), ring_of(w_, d_, y0 + t, .006)], "step_gilt", colour=GILT, soft=False)
before = len(bench.bm.faces)
bench.loft([ring_of(1.28, .45, .330, .012), ring_of(1.28, .45, .333, .003), ring_of(1.28, .45, .338), ring_of(1.28, .45, .356), ring_of(1.28, .45, .366, .004), ring_of(1.28, .45, .372, .012)], "step_wood", colour=WALNUT, soft=False)
SEAT = [(.012, .3745), (.003, .379), (0, .392), (-.003, .412), (0, .430), (.004, .438), (.014, .4465), (.032, .4530), (.062, .4590), (.105, .4640), (.150, .4668)]


def sat_on(q):
    """Two people's worth of hollow, and the nap laid flat in them."""
    k = sum(math.exp(-((q.x - x) / .20) ** 2 - ((q.z - .24) / .13) ** 2) for x in (-.30, .28))
    c = mix("#22594a", "#2f7461", ease(.5 + .9 * noise.noise(Vector((q.x * 5, q.y * 12, q.z * 5)))))
    return tuple(v * (1 + .16 * k) * (1 - .25 * ease((.40 - q.y) / .03)) for v in c)


rings = [ring_of(1.238, .430, y, e) for e, y in SEAT]
hollow = lambda q: (q[0], q[1] - .010 * sum(math.exp(-((q[0] - x) / .20) ** 2 - ((q[2] - .24) / .13) ** 2) for x in (-.30, .28)) * ease((q[1] - .44) / .015) + .0016 * noise.noise(Vector(q) * 14), q[2])
bench.loft([[hollow(q) for q in ring] for ring in rings], "step_velvet", colour=sat_on)
for y, e in ((.4425, .0065), (.3770, .0025)):                 # piping
    line_ = [(x, y, .024 + z) for x, z in outline(1.238 - 2 * e, .430 - e)[6:]] + [(-.619 + e, y, .024)]
    line_ = [(.590, y - .004, .019)] + line_ + [(-.590, y - .004, .019)]
    bench.tube(line_, .0052, "step_cord", 6, _smooth=True, colour="#c0904a")
r.spot("seat", tuple(bm_ @ Vector((0, .475, .22))), (0, by, 0), name="bench seat")

hare = part("moon_hare", tuple(bm_ @ Vector((0, 1.70, .004))), (0, by, 0), solid=True, touch=dict(sounds=["comb_4"], volume=.25, size=[.7, .7, .1]), smooth_angle=50)
HR = .335
hare.lathe([(HR + .042, 0), (HR + .044, .015), (HR + .037, .025), (HR + .034, .033), (HR + .023, .0385), (HR + .012, .033), (HR + .006, .023), (HR - .001, .011)], (0, 0, 0), "step_gilt", 56, (90, 0, 0), caps=False, colour=GILT)


def night(q):
    """Enamel: it lies thin on the high places of the copper, and pools at the rim."""
    k = math.hypot(q.x, q.y) / HR
    c = mix("#2f6390", "#122a44", ease(k * 1.05))
    c = mix(c, "#3f7f8a", .35 * ease((-.10 - q.y) / .2))
    return tuple(v * (1 + .30 * noise.noise(Vector((q.x * 11, q.y * 11, 5)))) for v in c)


hare.lathe([(HR + .004, .0100), (HR * .92, .0106), (HR * .80, .0112), (HR * .66, .0120), (HR * .50, .0129), (0, .0142)], (0, 0, 0), "step_paint", 44, (90, 0, 0), caps=False, colour=night)
MOON = Vector((-.045, .055))
SEAS = ((-.06, .07, .050), (.02, .09, .036), (.055, .035, .042), (-.085, -.01, .030), (.01, -.075, .034), (.095, .09, .022), (-.02, .13, .020))


def moonlight(q):
    d = sum(ease((rad * (1.25 + .5 * noise.noise(Vector((q.x * 22, q.y * 22, rad * 90)))) - math.hypot(q.x - MOON.x - x, q.y - MOON.y - y)) / .022) for x, y, rad in SEAS)
    return mix(mix("#fff0cc", "#c9b184", min(.75, .60 * d)), "#e2c78f", .6 * ease((math.hypot(q.x - MOON.x, q.y - MOON.y) - .150) / .04))


hare.lathe([(.1915, .0100), (.1905, .0180), (.1870, .0205), (.170, .0222), (.146, .0233), (.118, .0243), (.086, .0250), (.048, .0256), (0, .0258)], (MOON.x, MOON.y, 0), "step_paint", 44, (90, 0, 0), caps=False, colour=moonlight)
for k in range(15):                                            # stars, or snow
    a, q_ = k * 2.39996 + .5, .222 + .085 * ((k * .618) % 1)
    x, y = sin(a) * q_, cos(a) * q_
    if math.hypot(x - MOON.x, y - MOON.y) > .212 and y > -.150 and math.hypot(x, y) < .312 and not (.13 < x and -.16 < y < -.02):
        big_ = (.0125, .0085, .0100)[k % 3]
        pts = [Vector((x + sin(TAU * i / 8) * big_ * (1 if i % 2 == 0 else .36), y + cos(TAU * i / 8) * big_ * (1 if i % 2 == 0 else .36), .0128)) for i in range(8)] + [Vector((x, y, .0190))]
        hare.mesh([tuple(q) for q in pts], facing([(i, (i + 1) % 8, 8) for i in range(8)], pts, lambda c: Vector((0, 0, 1))), "step_gilt", closed=False, colour="#f3d48e")


def relief(p, bones, base, colour, step=.0072, cut=lambda x, y: 1):
    """Something beaten out from behind: bones are (from, to, how thick at each, how high for that), run together as flesh
    does. Its outline is followed, and it faces as what it was worked out from does, not as the mesh of it does."""
    def flesh(x, y):
        s, h = 0, 0
        for (ax, ay), (bx, by_), ra, rb, deep in bones:
            dx, dy = bx - ax, by_ - ay
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / max(1e-9, dx * dx + dy * dy)))
            rad, d = ra + (rb - ra) * t, math.hypot(x - ax - dx * t, y - ay - dy * t)
            s += math.exp(max(-60, min(60, (rad - d) / .0030)))
            if d < rad:
                h += (deep * math.sqrt(1 - (d / rad) ** 2)) ** 4
        return .0030 * math.log(max(s, 1e-26)), h ** .25
    known = {}

    def height(x, y):
        key = (round(x, 5), round(y, 5))
        if key not in known:
            s, h = flesh(x, y)
            known[key] = 0 if s <= 0 else min(.0085, .0085 * math.sqrt(s / .003)) + h * cut(x, y) * ease(s / .006 + .25)      # out of what it lies on at once, and steeply
        return known[key]
    xs, ys = [q[0] for b in bones for q in b[:2]], [q[1] for b in bones for q in b[:2]]
    wide = max(max(b[2:4]) for b in bones) + 2 * step
    x0_, y0_ = min(xs) - wide, min(ys) - wide
    nx, ny = int((max(xs) + wide - x0_) / step) + 1, int((max(ys) + wide - y0_) / step) + 1
    skin_ = {}
    inside = {(i, j): flesh(x0_ + i * step, y0_ + j * step)[0] for i in range(nx + 1) for j in range(ny + 1)}
    pts, faces = [], []

    def corner_(i, j):
        if (i, j) not in skin_:
            x, y = x0_ + i * step, y0_ + j * step
            if inside[i, j] <= 0:                               # out of it: back to the outline, the shortest way
                for _ in range(5):
                    s = flesh(x, y)[0]
                    gx, gy = (flesh(x + 4e-4, y)[0] - s) / 4e-4, (flesh(x, y + 4e-4)[0] - s) / 4e-4
                    g2 = gx * gx + gy * gy
                    if g2 < 1e-3:
                        break
                    x, y = x - s * gx / g2, y - s * gy / g2
                z = base
            else:
                z = base + height(x, y)
            skin_[i, j] = len(pts)
            pts.append((x, y, z))
        return skin_[i, j]
    for i in range(nx):
        for j in range(ny):
            c = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            if any(inside[q] > 0 for q in c):
                faces.append(tuple(corner_(*q) for q in c))

    def way(co):
        e = .0016
        gx, gy = (height(co.x + e, co.y) - height(co.x - e, co.y)) / (2 * e), (height(co.x, co.y + e) - height(co.x, co.y - e)) / (2 * e)
        n = Vector((-gx, -gy, 1))
        return n.normalized()
    p.mesh(pts, faces, "step_gilt", closed=False, _round=True, colour=colour, normal=way)


def fur(dark, light):
    def of(q):
        k = ease(.42 + (q.y - .01) * 3.2 + .55 * noise.noise(Vector((q.x * 34 + q.y * 20, q.y * 80, 2))))
        return mix(dark, light, k)
    return of


# A hare, going over: what is further off first, and lower.
relief(hare, [((-.074, -.002), (-.118, -.004), .020, .0110, .008), ((-.118, -.004), (-.170, -.004), .0105, .0078, .007), ((-.170, -.004), (-.203, -.014), .0080, .0052, .006),
              ((.098, -.044), (.150, -.060), .028, .0165, .009), ((.150, -.060), (.200, -.068), .0145, .0095, .008), ((.200, -.068), (.252, -.084), .0095, .0052, .007),
              ((-.120, .074), (-.098, .108), .0070, .0112, .006), ((-.098, .108), (-.066, .146), .0112, .0045, .006)], .0205, fur("#a06f30", "#dba95c"), step=.0060)
haunch = lambda x, y: 1 - .24 * math.exp(-((math.hypot(x - .082, y + .044) - .0535) / .0055) ** 2) * ease((math.degrees(math.atan2(y + .044, x - .082)) % 360 - 78) / 30) * ease((262 - math.degrees(math.atan2(y + .044, x - .082)) % 360) / 40)
relief(hare, [((.082, -.040), (.106, -.052), .051, .040, .030), ((.106, -.052), (.140, -.080), .036, .0190, .022), ((.140, -.080), (.180, -.096), .0165, .0105, .013), ((.180, -.096), (.232, -.114), .0105, .0088, .010), ((.232, -.114), (.254, -.126), .0085, .0050, .007),
              ((.070, -.018), (.0, .006), .043, .036, .024), ((.0, .006), (-.052, .010), .036, .041, .025), ((-.060, .010), (-.074, .000), .039, .032, .028),
              ((-.078, .022), (-.116, .050), .028, .0200, .020), ((-.124, .058), (-.140, .056), .0235, .0205, .024), ((-.140, .056), (-.166, .048), .0185, .0115, .019), ((-.166, .048), (-.174, .046), .0105, .0085, .014),
              ((-.076, -.006), (-.104, -.026), .025, .0140, .020), ((-.104, -.026), (-.156, -.032), .0125, .0088, .013), ((-.156, -.032), (-.190, -.044), .0090, .0056, .010),
              ((-.116, .074), (-.084, .100), .0080, .0122, .013), ((-.084, .100), (-.040, .122), .0122, .0045, .012)], .0211, fur("#b27c36", "#ffdc98"), step=.0060, cut=haunch)
relief(hare, [((.118, -.014), (.136, .001), .0170, .0145, .016), ((.136, .001), (.147, .013), .0130, .0050, .012)], .0290, lambda q: mix("#e3c288", "#fff2d2", ease((q.y + .02) / .03)), step=.0055)
hare.lathe([(.0066, 0), (.0062, .0015), (.0042, .0030), (0, .0036)], (-.1440, .0635, .0505), "step_paint", 14, (90, 0, 0), caps=False, colour="#17130f")
hare.ball(.0013, (-.1458, .0660, .0538), "step_paint", seg=8, colour="#fff6e0")
for k in range(21):                                            # grass, along the foot, some of it in front
    x = (k - 10) * .0255 + .006 * sin(k * 5.1)
    y0 = -math.sqrt(max(0, HR ** 2 - x * x)) + .004
    tall, lean, z = .085 + .070 * ((k * .618) % 1), .040 * sin(k * 2.4), .0125 + .0035 * (k % 3)
    pts = []
    for t, w_ in ((0, .0062), (.38, .0066), (.72, .0044)):
        c = Vector((x + lean * t * t, y0 + tall * t, z + .012 * sin(math.pi * t * .8)))
        pts += [c - Vector((w_, 0, .0018)), c + Vector((0, 0, .0022)), c + Vector((w_, 0, -.0018))]
    pts.append(Vector((x + lean, y0 + tall, z + .007)))
    hare.mesh([tuple(q) for q in pts], [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7), (6, 7, 9), (7, 8, 9)], "step_paint", closed=False,
              colour=lambda q, y0=y0, tall=tall, k=k: mix("#17473a", ("#3d8f74", "#5aa585", "#2f7a64")[k % 3], ease((q.y - y0) / tall * 1.1)))


# -- the narrow wall -------------------------------------------------------------------------------------------------------------------------------------------
nm, nlong = wall_at(NOOK)
ny = yaw_of(NOOK)
console = part("console", tuple(nm @ Vector((0, 0, 0))), (0, ny, 0), solid=True, smooth_angle=50, touch=dict(sounds=["wood_0"], volume=.3, size=[.9, .2, .35], at_local=[0, .8, .17]))
half = lambda w_, d_, n=20: [(cos(math.pi * i / n) * w_ / 2, sin(math.pi * i / n) * d_) for i in range(n + 1)]
for w_, d_, mat, tone, edge in ((.92, .315, "step_wood", WALNUT, ((.785, .010), (.788, .002), (.794, 0), (.804, 0), (.8115, .003), (.815, .012), (.815, .05))),
                                (.86, .290, "step_paint", INK, ((.735, .004), (.738, 0), (.787, 0))),
                                (.872, .296, "step_gilt", GILT, ((.752, .008), (.7530, .003), (.758, 0), (.763, .003), (.764, .008))),
                                (.62, .215, "step_wood", WALNUT, ((.170, .010), (.172, .003), (.176, 0), (.184, 0), (.188, .003), (.190, .010), (.190, .04)))):
    console.loft([[(x, y, .024 + max(z, {"step_wood": 0, "step_paint": .003, "step_gilt": .006}[mat])) for x, z in half(w_ - 2 * e, d_ - e)] for y, e in edge], mat, colour=tone, soft=False)
for k in range(1, 22):                                   # the front of it is reeded, between the brass and the top
    a = math.pi * k / 22
    d = Vector((cos(a) / .43, 0, sin(a) / .29)).normalized()
    q = Vector((cos(a) * .430, .7755, .024 + sin(a) * .290))
    bar(console, Matrix.Translation(q) @ Matrix((UP, d.cross(UP), d)).transposed().to_4x4(), .020, .024, .0045, "#2c3038", "step_paint")
for a in (28, 90, 152):
    x, z = cos(math.radians(a)), sin(math.radians(a))
    leg = [Vector((x * .36, .735, .024 + z * .225)), Vector((x * .33, .40, .024 + z * .200)), Vector((x * .275, .0, .024 + z * .165))]
    console.curve([tuple(q) for q in leg], [.0195, .0160, .0118], "step_paint", 12, 3, colour=INK)
    for t, rad in ((.03, .0205), (.93, .0135)):
        q = leg[0].lerp(leg[1], t / .5) if t < .5 else leg[1].lerp(leg[2], (t - .5) / .5)
        way = (leg[0] - leg[1]) if t < .5 else (leg[1] - leg[2])
        way.normalize()
        tilt_ = (math.degrees(math.atan2(math.hypot(way.x, way.z), way.y)), math.degrees(math.atan2(way.x, way.z)), 0)
        console.lathe([(rad - .003, -.006), (rad + .001, -.003), (rad + .001, .003), (rad - .003, .006)], tuple(q), "step_gilt", 12, tilt_, caps=False, colour=GILT)
    console.lathe([(.0150, 0), (.0165, .003), (.0160, .010), (.0135, .030), (.0152, .035), (.0125, .040)], (x * .2775, 0, .024 + z * .1665), "step_gilt", 16, caps=False, colour=GILT)
# A lamp like a mushroom, a bowl for keys, and what somebody brought back from a walk.
TABLE = nm @ Vector((-.24, 1.13, .165))
tl = part("table_lamp", tuple(nm @ Vector((-.24, .8155, .165))), (0, ny, 0), smooth_angle=60, swing=dict(stands=True, sounds=["tink_0"], volume=.25, stiffness=60, damping=2.4, push=8, limit=4, radius=.14, at_local=[0, .26, 0]))
tl.lathe([(.062, 0), (.0675, .005), (.0660, .0105), (.0620, .0145), (.0540, .0195), (.0380, .0240), (.0250, .0300), (.0165, .0420), (.0137, .069), (.0188, .0745), (.0180, .0805), (.0125, .085), (.0110, .120), (.0125, .232), (.0168, .238), (.0135, .244), (.0200, .2510), (0, .256)], (0, 0, 0), "step_gilt", 24, colour=GILT)
warmth = lambda q: mix(mix("#d08a44", "#f8c886", ease((q.y - .222) / .035)), "#fbe9cd", .9 * ease((q.y - .245) / .06) * (1 - .55 * ease((q.y - .318) / .03)))
tl.lathe([(.1215, .2270), (.1262, .2300), (.1265, .2400), (.1238, .2540), (.1180, .2710), (.1080, .2885), (.0940, .3070), (.0760, .3235), (.0540, .3365), (.0320, .3435), (.0160, .3455)], (0, 0, 0), LIT, 34, caps=False, colour=warmth)
tl.lathe([(.1215, .2270), (.108, .2360), (.060, .2500), (.010, .2540)], (0, 0, 0), LIT, 22, caps=False, colour=lambda q: mix("#f8c886", "#fdf0dc", ease(1.1 - math.hypot(q.x, q.z) / .11)))
tl.lathe([(.0200, .3425), (.0200, .3475), (.0075, .3535), (.0070, .3570), (.0105, .3635), (.0085, .3710), (0, .3755)], (0, 0, 0), "step_gilt", 18, colour=GILT)
tl.tube([(.036, .2475, .012), (.036, .205, .012)], .0009, "step_gilt", 6, colour=GILT)           # the chain that it is lit by
tl.lathe([(0, -.0075), (.0028, -.006), (.0040, -.002), (.0026, .003), (.0012, .006)], (.036, .200, .012), "step_gilt", 12, colour=GILT)
bowl = part("key_bowl", tuple(nm @ Vector((.085, .8155, .205))), (0, ny, 0), touch=dict(sounds=["tink_0", "tink_1"], volume=.4, size=[.2, .12, .2]), smooth_angle=60)


def glaze(q):
    """It ran, in the kiln: thin and brown at the lip, thick and blue where it stopped."""
    k = q.y + .004 * noise.noise(Vector((q.x * 20, 0, q.z * 20)))
    c = mix("#1d536c", "#4a95a8", ease((k - .004) / .034))
    c = mix(c, "#d8c7a0", ease((k - .0415) / .0045))
    return tuple(v * (1 + .22 * noise.noise(q * 34)) for v in c)


bowl.lathe([(.033, 0), (.0360, .0020), (.0375, .0080), (.0500, .0125), (.0640, .0215), (.0750, .0330), (.0830, .0465), (.0825, .0495), (.0800, .0490), (.0765, .0430), (.0660, .0305), (.0450, .0185), (.0200, .0155), (0, .0150)], (0, 0, 0), "step_paint", 30, wobble=.012, colour=glaze)


def key(m, old):
    """An old one with a bow like a clover, or a new one with a head like a coin."""
    g = m @ Vector((0, 0, -.017))
    if old:
        for t in (0, 120, 240):
            c = Vector((sin(math.radians(t)) * .0062, 0, -.017 - cos(math.radians(t)) * .0062))
            bowl.tube([m @ (c + Vector((sin(TAU * i / 12) * .0050, 0, cos(TAU * i / 12) * .0050))) for i in range(13)], .0016, "step_gilt", 5, _smooth=True, colour=BRONZE)
        bowl.tube([m @ Vector((0, 0, z)) for z in (-.006, .033)], .0019, "step_gilt", 8, colour=BRONZE, ends="round")
        for z in (-.004, .001):
            bowl.ball(.0031, tuple(m @ Vector((0, 0, z))), "step_gilt", (1, 1, 1), 8, colour=BRONZE)
        for z, w_ in ((.0225, .0085), (.0275, .0065), (.0305, .0090)):
            bowl.mesh([tuple(m @ Vector((x, y, z + dz))) for x in (.001, w_ + .001) for y in (-.0009, .0009) for dz in (-.0013, .0013)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], "step_gilt", colour=BRONZE)
        return
    disc = [(sin(TAU * i / 20) * .0105, cos(TAU * i / 20) * .0095 - .016) for i in range(20)]
    blade = [(-.0030, -.0075), (-.0030, .0230), (-.0010, .0275), (.0012, .0255), (.0022, .0235), (.0014, .0215), (.0028, .0190), (.0018, .0165), (.0030, .0140), (.0016, .0115), (.0030, .0090), (.0030, -.0075)]
    for line, thick in ((disc, .0010), (blade, .0006)):
        n = len(line)
        q = [tuple(m @ Vector((x, y, z))) for y in (-thick, thick) for x, z in line]
        bowl.mesh(q, [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], "step_gilt", colour="#d9c79a")
    bowl.lathe([(.0024, .0009), (.0022, .0018), (0, .0018)], tuple(m @ Vector((0, 0, -.0205))), "step_paint", 8, (0, 0, 0), caps=False, colour="#17120c")


key(place((.012, .0275, .006), (7, 20, 9)), True)
key(place((-.016, .0290, -.008), (6, 135, 6)), False)
key(place((-.006, .0325, .014), (11, 250, -7)), False)
ringm = place((.004, .0335, -.013), (12, 0, 14))
bowl.tube([ringm @ Vector((sin(TAU * i / 18) * .0130, 0, cos(TAU * i / 18) * .0130)) for i in range(19)], .0011, "step_gilt", 5, _smooth=True, colour=GILT)
vase = part("vase", tuple(nm @ Vector((.285, .8155, .135))), (0, ny, 0), swing=dict(stands=True, sounds=["rustle_0", "tink_0"], volume=.25, stiffness=46, damping=1.8, push=16, limit=6, radius=.18, at_local=[0, .36, 0]), smooth_angle=60)
vase.lathe([(.034, 0), (.0400, .004), (.0470, .024), (.0560, .050), (.0602, .072), (.0600, .092), (.0555, .115), (.0450, .141), (.0320, .162), (.0245, .179), (.0245, .193), (.0290, .202), (.0345, .2070), (.0335, .2090), (.0230, .198), (0, .182)], (0, 0, 0), "step_paint", 26,
           colour=lambda q: tuple(v * (1 + .20 * noise.noise(Vector((q.x * 30, q.y * 14, q.z * 30)))) for v in mix(mix("#0f332b", "#2f7a66", ease(q.y / .17)), "#a5b489", ease((q.y - .196) / .012))))
for k in range(11):
    a = k * 2.39996
    out = Vector((sin(a) * .8, 0, cos(a) * .45 + .22))
    long, bend_ = rng.uniform(.26, .42), rng.uniform(.10, .30)
    pts = [Vector((sin(a) * .008, .18, cos(a) * .008)) + out * bend_ * long * t * t * 1.6 + UP * long * t for t in (j / 4 for j in range(5))]
    hairy = k % 3 != 0
    vase.tube(pts, [lerp(.0016, .0009, j / 4) if hairy else lerp(.0023, .0013, j / 4) for j in range(5)], "step_wood", 4, caps=False, _smooth=True, colour="#d8c49c" if hairy else "#64493c")
    d = (pts[4] - pts[3]).normalized()
    if hairy:                                                  # hare's-tail grass
        c = pts[4]
        body = [(-.004, .003), (.004, .0088), (.014, .0112), (.028, .0100), (.040, .0065), (.048, .0015)]
        vase.tube([c + d * t for t, _ in body], [w_ for _, w_ in body], "step_felt", 8, caps=False, _smooth=True, colour=lambda q, c=c: mix("#c9a878", "#f6e7c8", ease((q - c).length / .034)))
        side = d.orthogonal().normalized()
        b_, given_, shade_ = bmesh.new(), {}, {}
        for j in range(58):
            t = .002 + .045 * ((j * .618) % 1)
            w_ = next(lerp(p0[1], p1[1], (t - p0[0]) / (p1[0] - p0[0])) for p0, p1 in zip(body, body[1:]) if p0[0] <= t <= p1[0])
            o = Matrix.Rotation(j * 2.39996, 3, d) @ side
            root = c + d * t + o * w_ * .75
            tip_ = root + (o * rng.uniform(.5, .9) + d * rng.uniform(.9, 1.3)).normalized() * rng.uniform(.015, .026)
            w = o.cross(d).normalized() * .0012
            f = [b_.verts.new(q) for q in (root - w, root + w, tip_)]
            for v in f:
                given_[tuple(v.co)] = o
            shade_[tuple(f[2].co)] = 1
            b_.faces.new(f)
        vase._take(b_, "step_felt", Matrix(), colour=lambda q, s_=shade_: "#fff6df" if tuple(q) in s_ else "#d9bd8c", normal=lambda q, g_=given_: g_[tuple(q)])
    else:                                                      # and a twig of haws
        for j in range(5):
            t = 1.4 + .50 * j
            q = pts[int(t)].lerp(pts[int(t) + 1], t % 1)
            e = Vector((sin(a + j * 2.4), .5, cos(a + j * 2.4))).normalized()
            vase.tube([q, q + e * .0135], [.0010, .0009], "step_wood", 3, caps=False, colour="#64493c")
            vase.ball(.0072, tuple(q + e * .0175), "step_paint", (1, 1.12, 1), 8, colour=lambda c, q=q + e * .0175: mix("#7a1f1a", "#c4482f", ease(.5 + (c.y - q.y) * 70)))
            vase.tube([q + e * .0238, q + e * .0262], [.0020, .0010], "step_paint", 4, colour="#2a1712")
# And over that a fan of reeds round a disc, to throw the lamp's light about.
plaque = part("sun_plaque", tuple(nm @ Vector((0, 1.62, .006))), (0, ny, 0), solid=True, smooth_angle=40, touch=dict(sounds=["chime_4", "tink_1"], volume=.25, size=[.9, .6, .1], at_local=[0, .2, .03]))
for k in range(15):
    a = math.radians(6 + 168 * k / 14)
    long, even = (.42, .33)[k % 2], k % 2 == 0
    m = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.100, 0, 0))
    mi = m.inverted()
    # A flat lip, then the slope up to its ridge: four stations along it, and the point.
    pts = []
    for j in range(4):
        t = j / 3
        w_, z = lerp(.0130, .0365 if even else .0300, t), lerp(.013, .025 if even else .019, t)
        pts += [Vector((long * t, y, h)) for y, h in ((-w_, -.004), (-w_, .0045), (-w_ + .0035, .0055), (0, z), (w_ - .0035, .0055), (w_, .0045), (w_, -.004))]
    pts += [Vector((long + .034, 0, h)) for h in (-.004, .0045, .0055)]
    n = len(pts) - 3
    faces = [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for j in range(3) for i in range(6)] + [(21, 22, n + 1, n), (22, 23, n + 2, n + 1), (23, 24, n + 2), (24, 25, n + 2), (25, 26, n + 1, n + 2), (26, 27, n, n + 1)]
    q = [m @ p_ for p_ in pts]
    inside_ = m @ Vector((long * .5, 0, -.03))
    tone = (GILT, "#f0c878") if even else ("#1f5748", "#3a806c")
    before = len(plaque.bm.faces)
    plaque.mesh([tuple(c) for c in q], facing(faces, q, lambda c: c - inside_ if abs((mi @ c).y) > 1e-4 else m.to_3x3() @ Vector((0, 0, 1))), "step_gilt" if even else "step_paint", closed=False, colour=tone[0], uv_all=lambda co, mi=mi: ((mi @ co).x, (mi @ co).y))
    by_face(plaque, before, lambda c, mi=mi, tone=tone: tone[1] if (mi @ c).y > 0 else tone[0])
plaque.lathe([(.109, -.004), (.112, .008), (.106, .019), (.098, .021), (.092, .031), (.082, .0365), (.073, .035), (.070, .030)], (0, 0, 0), "step_gilt", 44, (90, 0, 0), caps=False, colour=GILT)
plaque.lathe([(.0715, .0310), (.050, .0370), (0, .0405)], (0, 0, 0), "step_paint", 32, (90, 0, 0), caps=False, colour=lambda q: mix("#2a2e35", "#15171b", ease(math.hypot(q.x, q.y) / .07)))
for k in range(12):
    a = TAU * k / 12
    ray(plaque, Matrix.Translation((0, 0, .0385)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.012, 0, 0)) @ Matrix.Rotation(.12, 4, "Y"), (.034, .022)[k % 2], .0030, .0056, .0030, (GILT, "#f0c878"), tip=.008)
plaque.lathe([(.0100, .038), (.0095, .0425), (.0060, .0445), (0, .0450)], (0, 0, 0), "step_gilt", 18, (90, 0, 0), caps=False, colour=GILT)

# What feet are wiped on.
mm = Matrix.Translation(SUN) @ rotation((0, yaw, 0)) @ Matrix.Translation((0, 0, .46))
rug = part("doormat", tuple(mm.to_translation()), (0, yaw, 0), touch=dict(sounds=["cloth_0"], volume=.25, tags=["Foot"], size=[1.0, .1, .5]), smooth_angle=40)
MN = 60
oval = lambda w_, d_, y: [(cos(TAU * i / MN) * w_ * (1 + .08 * cos(TAU * i / MN * 4) ** 2), y, sin(TAU * i / MN) * d_ * (1 + .08 * cos(TAU * i / MN * 4) ** 2)) for i in range(MN)]
trodden = lambda tone: (lambda q: tuple(v * (1 + .18 * noise.noise(Vector((q.x * 5, 0, q.z * 5))) + .10 * noise.noise(q * 60)) for v in rgb(tone)))


def pile(w0, d0, rings, tone):
    """Rings of it from the outside in: the last closes it."""
    rug.loft([oval(w0 - e, d0 - e, y) for e, y in rings], "step_mat", colour=trodden(tone))


pile(.472, .247, ((0, .0015), (-.002, .0100), (.005, .0158), (.020, .0165), (.040, .0150)), "#b08a52")
pile(.436, .211, ((0, .0130), (.003, .0195), (.03, .0208), (.10, .0206), (.17, .0200)), "#2b6b57")
for q_, wide in ((.112, .009),):
    rug.lathe([(q_ + wide / 2, .0190), (q_ + wide * .42, .0235), (q_ - wide * .42, .0235), (q_ - wide / 2, .0190)], (0, 0, 0), "step_mat", 44, caps=False, colour=trodden("#dcb06a"))
dot = lambda x, z, a, b, turn, tone="#dcb06a", up=.0240: rug.lathe([(1, .78), (.95, 1), (0, 1.03)], (-x, 0, -z), "step_mat", 20, (0, turn, 0), caps=False, scale=(a, up, b), colour=trodden(tone))
dot(0, -.022, .040, .032, 0)                                 # who it is that says to, the right way up for somebody who walks up to the door
dot(-.024, .040, .0125, .042, -18)
dot(.030, .040, .0125, .042, 24)
dot(-.024, .042, .0050, .028, -18, "#a87a40", .0252)
dot(.030, .042, .0050, .028, 24, "#a87a40", .0252)
for s in (-1, 1):
    dot(s * .015, -.022, .0040, .0050, 0, "#2c2016", .0258)
b_, given_ = bmesh.new(), {}
shape = lambda i, e: Vector((cos(i) * (.472 + e) * (1 + .08 * cos(i * 4) ** 2), 0, sin(i) * (.247 + e) * (1 + .08 * cos(i * 4) ** 2)))
for k in range(430):                                       # the ends of it, all round
    t = TAU * k / 430 + rng.uniform(-.004, .004)
    q = shape(t, 0)
    along_ = (shape(t + .01, 0) - q).normalized()
    out = along_.cross(UP) * (1 if along_.cross(UP).dot(q) > 0 else -1)
    root = q + out * -.003 + UP * rng.uniform(.003, .014)
    tip_ = root + (out + UP * rng.uniform(-.25, .55) + along_ * rng.uniform(-.8, .8)).normalized() * rng.uniform(.006, .0125)
    tip_.y = max(.0012, tip_.y)
    f = [b_.verts.new(c) for c in (root - along_ * .0010, root + along_ * .0010, tip_)]
    for v in f:
        given_[tuple(v.co)] = (out + UP).normalized()
    b_.faces.new(f)
rug._take(b_, "step_mat", Matrix(), colour=lambda q: mix("#8f6c3c", "#d2ac70", ease((q.y - .002) / .014)), normal=lambda q: given_[tuple(q)])


# -- the light ------------------------------------------------------------------------------------------------------------------------------------------------------
door_z = dm.to_3x3() @ Vector((0, 0, 1))
LIGHTS = [(LAMP + Vector((x, -.14, z)), "#ffedd2", .66) for x, z in ((.16, 0), (-.16, 0), (0, .16), (0, -.16))]
LIGHTS += [(q + gm.to_3x3() @ Vector((0, y - 1.66, .13)), "#ffeacc", .27) for q in SCONCE for y in (1.50, 1.82)]
LIGHTS += [(dm @ Vector((DX + x, y, .22)), "#ffcf8e", .13) for x in (-.3, .3) for y in (1.2, 1.75)] + [(dm @ Vector((DX + sx, 1.3, .2)), "#ffcf8e", .06)]
LIGHTS += [(wm @ Vector((x, y, .22)), "#ff9a68", .12) for x in (-.3, .3) for y in (1.35, 1.9)]
LIGHTS += [(TABLE + UP * y, "#ffd296", .10) for y in (.10, -.09)]
AIR, AIR_LOW = "#f4e6d2", "#c9a98a"


LOOK = Vector((.02, 1.55, 1.35))                             # where people stand
SEEN = [(LAMP + UP * .02, "#fff0d2", 2.4, .30), *((q, "#ffeccb", 1.7, .22) for q in SCONCE), (dm @ Vector((DX, 1.6, .02)), "#ffd79a", .55, .75),
        (wm @ Vector((0, 1.75, .02)), "#e58f70", .55, .75), (TABLE, "#ffd79a", .7, .14)]


def mirrored(q, n):
    """What a thing that shone would show at q, to somebody at LOOK."""
    d = (q - LOOK).normalized()
    if d.dot(n) > 0:
        d -= 1.4 * d.dot(n) * n                               # seen from behind, or nearly: as good as edge on
    out = (d - 2 * d.dot(n) * n).normalized()
    dark, wall, white = Vector(rgb("#1c1610")), Vector(rgb("#857862")), Vector(rgb("#fff8ea"))
    c = dark.lerp(wall, ease(.5 + out.y * 1.6)).lerp(white, ease((out.y - .35) / .5)) * 1.2
    c = c * (1 - .60 * math.exp(-((out.y + .06) / .10) ** 2))   # where the green ends and the plaster begins
    for at, tone, k, wide in SEEN:
        to = at - q
        off = out.cross(to.normalized()).length if out.dot(to) > 0 else 1
        c = c + Vector(rgb(tone)) * k * math.exp(-(off / (.10 + wide / max(.25, to.length) * .7)) ** 2)
    return c


def light_up(parts):
    """The light in the room, worked out once at every corner of everything, and multiplied into its colour. Brass shows what
    is opposite, and so it is given that: as somebody in the middle of the room would see it."""
    points, faces, homes = [], [], []
    for p in parts:
        to = Matrix.Translation(p.at) @ rotation(p.rot)
        p.bm.normal_update()
        homes.append((p, to, to.to_3x3()))
        for f in p.bm.faces:
            if p.slots[f.material_index] in LITS:
                continue
            faces.append(tuple(range(len(points), len(points) + len(f.verts))))
            points += [to @ v.co for v in f.verts]
    tree = BVHTree.FromPolygons(points, faces)
    lamps = [(q, Vector(rgb(c)) * k) for q, c, k in LIGHTS]
    sky, ground = Vector(rgb(AIR)), Vector(rgb(AIR_LOW))
    dirs = [(math.sqrt(1 - h * h), h, k * 2.39996) for k in range(18) for h in ((k + .5) / 18,)]
    for p, to, turn in homes:
        hidden, seen_, wanted = {}, {}, []
        if p.col is None:
            continue
        smooth = math.cos(math.radians(max(45, p.smooth_angle)))
        done = {}
        for f in p.bm.faces:
            if p.slots[f.material_index] in LITS:
                continue
            mat = p.slots[f.material_index]
            metal = mat if mat in ("step_gilt", "step_paper") else ""
            worn = 1.22 if f[p.flat] == 2 and mat in ("step_paint", "step_wood") else 1      # an edge is where paint goes thin
            centre = f.calc_center_median()
            for l in f.loops:
                n = sum((g.normal * g.calc_area() for g in l.vert.link_faces if g.normal.dot(f.normal) > smooth), Vector())
                if l.vert[p.given].length > .5:
                    n = l.vert[p.given].copy()
                n = (turn @ (n if n.length > 1e-9 else f.normal)).normalized()
                if n.length < .5:
                    continue
                q = to @ l.vert.co.lerp(centre, .04)
                key = (l.vert.index, round(n.x, 2), round(n.y, 2), round(n.z, 2), metal)
                if key not in done:
                    q = q + n * .004
                    got = Vector((0, 0, 0))
                    for at, power in lamps:
                        d = at - q
                        far_ = d.length
                        d /= far_
                        face = (n.dot(d) + .18) / 1.18
                        if face <= 0:
                            continue
                        hit = tree.ray_cast(q, d, far_ - .05)[0]
                        got += power * (face / (far_ * far_ + .30)) * (1 if hit is None else .10)
                    side = n.orthogonal().normalized()
                    up = n.cross(side)
                    open_ = 0
                    for wide, h, a in dirs:
                        hit = tree.ray_cast(q, side * (wide * math.cos(a)) + up * (wide * math.sin(a)) + n * h, .7)
                        open_ += 1 if hit[0] is None else hit[3] / .7
                    open_ = (open_ / len(dirs)) ** 1.2
                    lit = got + ground.lerp(sky, .5 + .5 * n.y) * .36 * open_
                    if mat == "step_gilt":
                        lit = lit * .30 + mirrored(q, n) * (.35 + .65 * open_)
                    if mat == "step_paper":                    # light gets through it, so that its shadows are soft
                        lit = lit.lerp(Vector((.44, .39, .32)), .7)
                    done[key] = lit
                    (hidden if open_ < .16 and p.name in ("lobby", "ceiling", "floor", "moon_hare", "front_door") else seen_)[l.vert.index] = key
                wanted.append((l, key, worn))
        # What lies under something is black, and would spread that to the next corner of the net, a hand away: it gets
        # the light of its neighbours instead.
        p.bm.verts.ensure_lookup_table()
        near = {i: [seen_[v.index] for e in p.bm.verts[i].link_edges for v in [e.other_vert(p.bm.verts[i])] if v.index in seen_] for i in hidden}
        for i, key in hidden.items():
            if near[i]:
                done[key] = sum((done[k] for k in near[i]), Vector((0, 0, 0))) / len(near[i]) * .62
        for l, key, worn in wanted:
            lit = done[key] * worn
            c = l[p.col]
            got = [c[i] * lit[i] for i in range(3)]
            most = max(got)
            if most > .62:                                     # no brighter than a colour can be, and still the same colour
                k = (.62 + .36 * (1 - math.exp(-(most - .62) / .36))) / most
                got = [v * k for v in got]
            l[p.col] = (*got, c[3])


for p in r.parts:
    p.bm.verts.index_update()
light_up(r.parts)


def remembered(p, clear=.74):
    """The room, in the glass: dim and soft, as old silver has it, and as somebody at LOOK would see it. Asked, the glass shows
    the room as it is, and them."""
    import bpy
    import numpy

    def average(mat):
        spec = r.rig["materials"][mat]
        tint = Vector(rgb(spec["colour"]))
        for name in (f"{spec.get('tex')}_c.jpg", f"{spec.get('tex')}.jpg"):
            path = kit.REPO / "Assets/Udurgh/Rooms/Doorstep/Textures" / name
            if path.exists():
                image = bpy.data.images.load(str(path))
                v = numpy.array(image.pixels[:]).reshape(-1, 4)[:, :3]
                bpy.data.images.remove(image)
                v = numpy.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).mean(axis=0)
                return Vector(a * float(b) for a, b in zip(tint, v))
        return tint
    known, points, faces, shown = {}, [], [], []
    for o in r.parts:
        if o is p:
            continue
        to = Matrix.Translation(o.at) @ rotation(o.rot)
        for f in o.bm.faces:
            mat = o.slots[f.material_index]
            if mat not in known:
                known[mat] = average(mat) if mat not in LITS or mat == "step_view" else Vector((1, 1, 1))
            faces.append(tuple(range(len(points), len(points) + len(f.verts))))
            points += [to @ v.co for v in f.verts]
            own = sum((Vector(l[o.col][:3]) for l in f.loops), Vector()) / len(f.loops) if o.col is not None else Vector((1, 1, 1))
            shown.append(Vector(a * b for a, b in zip(own, known[mat])))
    tree = BVHTree.FromPolygons(points, faces)
    to = Matrix.Translation(p.at) @ rotation(p.rot)
    out_ = (to.to_3x3() @ Vector((0, 0, 1))).normalized()
    done = {}
    for f in p.bm.faces:
        if p.slots[f.material_index] != "step_silver":
            continue
        ground = abs(f.normal.z) < .999                        # the slope along the edge shows what is further round
        n = (to.to_3x3() @ f.normal).normalized()
        for l in f.loops:
            key = (l.vert.index, ground)
            if key not in done:
                q = to @ l.vert.co
                d = (q - LOOK).normalized()
                d = d - 2 * d.dot(n) * n
                side = d.cross(UP).normalized()
                up = side.cross(d)
                got = Vector((0, 0, 0))
                for k in range(16):                            # a little out of focus
                    way = (d + (side * cos(k * 2.39996) + up * sin(k * 2.39996)) * .052 * math.sqrt((k + .5) / 16)).normalized()
                    hit = tree.ray_cast(q + out_ * .045 + way * .02, way)
                    got += shown[hit[2]] if hit[0] is not None else Vector((.2, .17, .13))
                own = Vector(l[p.col][:3])
                done[key] = own.lerp(Vector(a * b for a, b in zip(got / 16, (.86, .95, .90))), clear) * (1.25 if ground else 1)
            l[p.col] = (*(min(.95, v) for v in done[key]), l[p.col][3])


remembered(glass)

r.spawn((.02, .03, 1.15), 0)
r.spot("art", (-1.53, 2.27, 2.36), (0, 115.8, 0), name="over the hooks", size=[.7, .5])
# Bright enough by itself for somebody to see what they are wearing: avatars have only this to be lit by.
r.spot("sound", tuple(wm @ Vector((0, 1.7, 0))), name="the evening", clip="loop_evening", volume=.16, reach=9, near=1.2)
r.air(ambient="#aa9e92", bounds=((.02, 1.5, 1.6), (4.2, 3.6, 4.0)))
if "--count" in sys.argv:
    print("[kit]", sorted(((sum(len(f_.verts) - 2 for f_ in p.bm.faces), p.name) for p in r.parts), reverse=True))
r.save()
