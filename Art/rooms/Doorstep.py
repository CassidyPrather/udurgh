"""The doorstep: a small lobby outside the front door, where whoever asked for it arrives alone, sees to their avatar in
the glass, and goes in when they are ready.

Everybody has one of their own, which is put somewhere else for each of them as they arrive. So nothing here can be
baked, nor stand still for the batching: every part is loose, and the light is worked out here, by light_up(), and kept
in the colours. The materials glow by that much, and the rest comes from the air."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
from kit import Room, mix, place, rotation, through
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

r = Room("Doorstep", seed=11)
r.rig["doorless"] = True
rng = r.random
TAU = math.tau
UP = Vector((0, 1, 0))

GLOW = dict(glow="#ffffff", power=.62, twosided=True)         # twosided: or the kit gives an inside to every pot
r.mat("step_plaster", "#ffffff", tex="plaster", tile=2.5, gloss=.15, relief=.5, **GLOW)
r.mat("step_paint", "#ffffff", gloss=.55, **GLOW)
r.mat("step_stone", "#ffffff", tex="terrazzo", tile=.9, gloss=.62, **GLOW)
r.mat("step_wood", "#ffffff", tex="boards", tile=1.4, gloss=.45, **GLOW)
r.mat("step_cloth", "#ffffff", tex="cloth", tile=.45, gloss=.08, wrap=.6, **GLOW)
r.mat("step_velvet", "#ffffff", tex="cloth", tile=.45, gloss=.08, wrap=.6, **GLOW)
r.mat("step_mat", "#ffffff", tex="carpet", tile=.8, gloss=.04, **GLOW)
r.mat("step_gilt", "#ffffff", metal=.35, gloss=.62, **GLOW)
r.mat("step_leaf", "#ffffff", gloss=.35, wrap=.6, **GLOW)
r.mat("step_lit", "#6a6a6a", gloss=.30, glow="#ffffff", power=.92, twosided=True)                 # glass with a light behind it
r.mat("step_silver", "#ffffff", gloss=.92, **GLOW)
LIT = "step_lit"

IVORY, ECRU, GREEN, GREEN_DEEP, NAVY, INK = "#efe6d2", "#dccfb4", "#25614f", "#1a4a3d", "#1d4163", "#1d2025"
GILT, WALNUT, CREAM = "#d9a552", "#9a7355", "#f3ead6"


def ease(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def part(name, at=(0, 0, 0), rot=(0, 0, 0), **more):
    return r.part(name, tuple(at), tuple(rot), loose=True, **more)


def bar(p, m, long, wide, lift, tone, mat="step_gilt"):
    """A strip of beading on whatever m lies on, along its x: three faces, since nobody will see its back."""
    pts = [m @ Vector((x, y, z)) for x in (-long / 2, long / 2) for y, z in ((-wide / 2, -.002), (-wide / 2, lift), (wide / 2, lift), (wide / 2, -.002))]
    under = m @ Vector((0, 0, -lift))
    for f in ((0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)):
        c = sum((pts[i] for i in f), Vector()) / 4
        if (pts[f[1]] - pts[f[0]]).cross(pts[f[2]] - pts[f[0]]).dot(c - under) < 0:
            f = f[::-1]
        p.mesh([tuple(pts[i]) for i in f], [(0, 1, 2, 3)], mat, closed=False, colour=tone)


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
for i in range(6):
    m, long = wall_at(i)
    n = max(6, round(long / .19))
    for lo, hi, k, mat, tone in ((0, RAIL, 5, "step_paint", GREEN), (RAIL, None, 8, "step_plaster", ECRU)):
        def at(u, v, m=m, long=long, lo=lo, hi=hi):
            q = m @ Vector((long * (.5 - u), 0, 0))
            return q.x, lo + ((hi if hi is not None else high(q.x, q.z) + .02) - lo) * v, q.z
        room.sheet(at, n, k, mat, uv_scale=(long / (2.5 if hi is None else 1), (2 if hi is None else 1) / 2.5), colour=tone)
wall_check = next(f for f in room.bm.faces)
room.bm.normal_update()
if wall_check.normal.dot(C + UP * .5 - wall_check.calc_center_median()) < 0:
    import bmesh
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
radii = [0, .34, .62, 1.22, 1.29, 1.60, 1.95, 2.30, 2.65, 3.0, 3.6]
start = math.atan2((dm @ Vector((1, 0, 0)) - dm @ Vector((0, 0, 0))).x, (dm @ Vector((1, 0, 0)) - dm @ Vector((0, 0, 0))).z)
spoke = lambda k, q: SUN + Vector((math.sin(start - math.pi * k / SECTORS / 4), 0, math.cos(start - math.pi * k / SECTORS / 4))) * q
for k in range(SECTORS * 4):
    a0, a1 = (start - math.pi * j / SECTORS / 4 for j in (k, k + 1))
    for i, (q0, q1) in enumerate(zip(radii, radii[1:])):
        ray = (k // 4) % 2 == 0
        tone = NAVY if q1 <= .34 else CREAM if q1 <= .62 and ray else GREEN if q1 <= .62 else CREAM
        if q0 == .62 and ray:                                   # it comes to a point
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
    if len(poly) < 3:
        continue
    n = sum((a.cross(b) for a, b in zip(poly, poly[1:] + poly[:1])), Vector())
    if n.length < 2e-5:
        continue
    floor.mesh([tuple(q) for q in (poly if n.y > 0 else poly[::-1])], [tuple(range(len(poly)))], mat, closed=False, colour=tone)
if next(f for f in floor.bm.faces if (floor.bm.normal_update() or True)).normal.y < 0:
    bmesh = __import__("bmesh")
    bmesh.ops.reverse_faces(floor.bm, faces=floor.bm.faces[:])


def lid(u, v):
    k = round(u * len(RING)) % len(RING)
    q = C.lerp(RING[k], v)
    return q.x, high(q.x, q.z), q.z


ceiling = part("ceiling", smooth_angle=40)
ceiling.sheet(lid, len(RING), 6, "step_plaster", uv_scale=(4, 1), colour=IVORY)
ceiling.bm.normal_update()
if next(iter(ceiling.bm.faces)).normal.y > 0:
    __import__("bmesh").ops.reverse_faces(ceiling.bm, faces=ceiling.bm.faces[:])

trim = part("mouldings", smooth_angle=40)
foot = [(x, 0, z) for x, z in PLAN]
head = [(x, high(x, z), z) for x, z in PLAN]
SKIRT = ((.020, -.004), (.020, .118), (.010, .134), (-.004, .140))
# Not past the door: it goes down to the floor.


def along_walls(points, k=5):
    """The same line with more corners in it: light_up() only looks where there are some."""
    out = []
    for a, b in zip(points, points[1:]):
        out += [tuple(Vector(a).lerp(Vector(b), j / k)) for j in range(k)]
    return out + [tuple(points[-1])]


door_l, door_r = dm @ Vector((.06 + .70, 0, 0)), dm @ Vector((.06 - .70, 0, 0))
trim.sweep(SKIRT, along_walls([tuple(door_l), *(foot[k] for k in (4, 5, 0, 1, 2, 3)), tuple(door_r)]), "step_paint", colour=INK)
rail_ = ((-.004, -.035), (.014, -.033), (.030, -.004), (.024, .012), (-.004, .022))
side_l = dm @ Vector((1.085, 0, 0))
gl_, _ = wall_at(GLASS)                                      # nor across the looking glass
for line in ([side_l, *(Vector(foot[k]) for k in (4, 5, 0, 1, 2)), gl_ @ Vector((-.60, 0, 0))], [gl_ @ Vector((.60, 0, 0)), Vector(foot[3]), door_r]):
    trim.sweep(rail_, along_walls([tuple(q + UP * RAIL) for q in line]), "step_gilt", colour=GILT)
for profile, tone, mat in ((((-.01, -.200), (.016, -.200), (.016, -.150)), GREEN_DEEP, "step_paint"),
                           (((.01, -.150), (.034, -.150), (.034, -.138)), GILT, "step_gilt"),
                           (((.03, -.138), (.050, -.138), (.050, -.092), (.085, -.092), (.085, -.046), (.130, -.046), (.130, .03)), IVORY, "step_paint")):
    trim.sweep(profile, along_walls(head + head[:1], 3)[:-1], mat, closed=True, colour=tone)
# Reeds up every corner, three to a bundle.
for k, (x, z) in enumerate(PLAN):
    into = (C - Vector((x, 0, z)))
    into.y = 0
    into.normalize()
    side = into.cross(UP)
    for s, rad, back in ((-1, .026, .038), (1, .026, .038), (0, .030, .056)):
        q = Vector((x, 0, z)) + into * back + side * s * .044
        trim.cyl(rad, high(x, z) - .20 - .10, (q.x, .10, q.z), "step_paint" if s else "step_gilt", seg=9, caps=False, colour=INK if s else GILT)
    q = Vector((x, 0, z)) + into * .045
    trim.cyl(.088, .115, (q.x, 0, q.z), "step_paint", seg=10, colour=INK)
    trim.cyl(.088, .07, (q.x, high(x, z) - .225, q.z), "step_paint", seg=10, colour=INK)


def panel(p, m, x, y, w_, h_, tone=GILT, bar_=.013, z=.004, mat="step_gilt"):
    """A frame of beading, laid on a wall."""
    for s in (-1, 1):
        bar(p, m @ Matrix.Translation((x, y + s * h_ / 2, 0)), w_ + bar_, bar_, z + .006, tone, mat)
        bar(p, m @ Matrix.Translation((x + s * w_ / 2, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), h_ - bar_, bar_, z + .006, tone, mat)


for i, spans in ((WINDOW, ((-.80, .44), (0, .92), (.80, .44))), (NOOK, ((-.33, .50), (.33, .50))), (HOOKS, ((-.40, .60), (.40, .60))), (BENCH, ((-.56, .42), (0, .52), (.56, .42)))):
    m, _ = wall_at(i)
    for x, w_ in spans:
        panel(trim, m, x, .58, w_, .60)
        panel(trim, m, x, .58, w_ - .09, .51, "#3b7d69", .008, mat="step_paint")

# -- the front door --------------------------------------------------------------------------------------------------------------------------
yaw = yaw_of(DOOR)
DX = .06
LEAF, TALL = .60, 2.16


def fan(p, frame, x0, x1, y0, y1, centre, rays, tones, z, steps=3, mat=LIT):
    """Panes of a sunburst, cut to a rectangle."""
    lines = [(Vector((x0, 0, 0)), Vector((1, 0, 0))), (Vector((x1, 0, 0)), Vector((-1, 0, 0))), (Vector((0, y0, 0)), UP), (Vector((0, y1, 0)), -UP)]
    far_ = 1.5 * math.hypot(max(abs(x0 - centre[0]), abs(x1 - centre[0])), max(abs(y0 - centre[1]), abs(y1 - centre[1])))
    for k in range(rays):
        a0, a1 = math.pi * k / rays, math.pi * (k + 1) / rays
        for i in range(steps):
            q0, q1 = far_ * i / steps, far_ * (i + 1) / steps
            poly = [Vector((centre[0] + math.cos(a) * q, centre[1] + math.sin(a) * q, 0)) for a, q in ((a0, q0), (a1, q0), (a1, q1), (a0, q1))]
            poly = within(poly[1:] if q0 == 0 else poly, lines)
            if len(poly) < 3 or sum((a.cross(b) for a, b in zip(poly, poly[1:] + poly[:1])), Vector()).length < 1e-5:
                continue
            if sum((a.cross(b) for a, b in zip(poly, poly[1:] + poly[:1])), Vector()).z < 0:
                poly = poly[::-1]
            tone = tones(k, Vector(centre).to_3d() if False else centre)
            p.mesh([tuple(frame @ Vector((q.x, q.y, z))) for q in poly], [tuple(range(len(poly)))], mat, closed=False, colour=lambda c, t=tone: tint_glass(c, t))


def tint_glass(q, tone):
    """The hall is lit from high up, and there is somebody's plant on the other side."""
    f = .80 + .20 * ease((q.y - .6) / 1.6) + .10 * noise.noise(Vector((q.x * 2.2, q.y * 1.6, 4)))
    return mix("#5a3512", tone, max(0, min(1, f)))


WARM = ("#ffdfa6", "#ffc983", "#ffe9c2", "#f3c98c")
at_door = dm @ Vector((DX, 1.08, .05))
fd = part("front_door", tuple(at_door), (0, yaw, 0), solid=True, press=dict(message="_Enter", text="Go in", sound="door_open", handle=.5), smooth_angle=40)
F = Matrix.Translation((0, -1.08, 0))
for s in (-1, 1):
    x0 = lambda x: s * x                                   # out from where the two leaves meet
    box = lambda size, x, y, z, tone, mat="step_wood", bevel=.006, **kw: fd.box(size, (x0(x), y - 1.08, z), mat, bevel=bevel, colour=tone, **kw)
    box((.085, TALL, .044), .0445, TALL / 2 + .006, .010, WALNUT, spin_uv=0)
    box((.085, TALL, .044), LEAF - .0445, TALL / 2 + .006, .010, WALNUT, spin_uv=0)
    for y, hh in ((.13, .25), (.86, .16), (TALL - .06, .13)):
        box((LEAF - .172, hh, .040), LEAF / 2, y, .009, WALNUT, bevel=0)
    box((LEAF - .17, .54, .018), LEAF / 2, .52, .000, GREEN, "step_paint", 0)
    for k in range(4):                                       # a fan of beading on the panel
        a = math.radians(18 + 24 * k)
        long = min(.40 / math.cos(a), .50 / math.sin(a))
        fd.box((long, .012, .012), (x0(.09 + math.cos(a) * long / 2), .275 - 1.08 + math.sin(a) * long / 2, .012), "step_gilt", (0, 0, s * math.degrees(a)), bevel=0, colour=GILT)
    box((LEAF - .03, .17, .004), LEAF / 2, .105, .034, GILT, "step_gilt", 0)          # what gets kicked
    lo, hi = .94, TALL - .125
    fan(fd, F, *sorted((s * .0865, s * (LEAF - .0865))), lo, hi, (0, lo - .02), 14, lambda k, c: WARM[k % 4 if s > 0 else (13 - k) % 4], .004, 4)
    for k in range(1, 7):
        a = math.pi * k / 14
        if k == 0:
            continue
        o = Vector((.0, lo - .02))
        d = Vector((math.cos(a), math.sin(a)))
        t0, t1 = .0865 / d.x, min((LEAF - .0865) / d.x, (hi - o.y) / d.y)
        if t0 * d.y + o.y > hi or t1 <= t0:
            continue
        t0 = max(t0, .03 / d.y)
        c = o + d * (t0 + t1) / 2
        bar(fd, place((x0(c.x), c.y - 1.08, .002), (0, 0, s * math.degrees(a))), t1 - t0, .011, .016, GILT)
    for y in (lo, hi):
        box((LEAF - .165, .012, .036), LEAF / 2, y, .018, GILT, "step_gilt", 0)
    for x in (.0885, LEAF - .0885):
        box((.012, hi - lo, .036), x, (hi + lo) / 2, .018, GILT, "step_gilt", 0)
    # A pull as long as a forearm, held off by two collars.
    fd.tube([(x0(.043), .84 - 1.08, .085), (x0(.043), 1.40 - 1.08, .085)], .0115, "step_gilt", 10, colour=GILT, ends="round")
    for y in (.92, 1.32):
        fd.cyl(.009, .056, (x0(.043), y - 1.08, .030), "step_gilt", seg=8, rot=(90, 0, 0), colour=GILT)
        fd.lathe([(.022, 0), (.022, .004), (.012, .010)], (x0(.043), y - 1.08, .031), "step_gilt", 10, (90, 0, 0), colour=GILT)
fd.box((.020, TALL - .02, .010), (0, TALL / 2 - 1.08, .0345), "step_gilt", bevel=0, colour=GILT)

frame_ = part("door_frame", tuple(dm @ Vector((DX, 0, 0))), (0, yaw, 0), solid=True, smooth_angle=40)
for s in (-1, 1):
    frame_.box((.062, 2.72, .120), (s * .636, 1.36, .056), "step_paint", bevel=.010, colour=INK)
    frame_.box((.016, 2.68, .128), (s * .636, 1.34, .062), "step_gilt", bevel=0, colour=GILT)
frame_.box((1.21, .060, .108), (0, 2.202, .050), "step_paint", bevel=.008, colour=INK)
frame_.box((1.21, .012, .116), (0, 2.202, .054), "step_gilt", bevel=0, colour=GILT)
fan(frame_, Matrix.Identity(4), -.604, .604, 2.232, 2.560, (0, 2.10), 18, lambda k, c: WARM[(k if k < 9 else 17 - k) % 4], .012)
for k in range(1, 18):
    a = math.pi * k / 18
    d = Vector((math.cos(a), math.sin(a)))
    t0, t1 = .132 / d.y, min(.604 / max(1e-6, abs(d.x)), .46 / d.y)
    if t1 - t0 > .05:
        c = Vector((0, 2.10)) + d * (t0 + t1) / 2
        bar(frame_, place((c.x, c.y, .010), (0, 0, math.degrees(a))), t1 - t0, .011, .016, GILT)
for i, (w_, y, tall) in enumerate(((1.42, 2.590, .062), (1.10, 2.648, .056), (.76, 2.700, .050), (.40, 2.746, .044))):
    frame_.box((w_, tall, .138 - .012 * i), (0, y, .064 - .006 * i), "step_paint", bevel=.008, colour=INK if i % 2 == 0 else GREEN)
    frame_.box((w_ + .006, .010, .144 - .012 * i), (0, y + tall / 2 - .006, .067 - .006 * i), "step_gilt", bevel=0, colour=GILT)
frame_.box((1.21, .018, .16), (0, .004, .066), "step_gilt", bevel=.006, colour="#b98a43")                       # the sill
# Frosted glass beside it, that somebody's plant is standing against.
sx, sw = .848, .300
for x in (sx - sw / 2, sx + sw / 2):
    frame_.box((.030, 2.13, .070), (x, 1.17, .032), "step_paint", bevel=.007, colour=INK)
for y in (.115, 2.225):
    frame_.box((sw + .036, .040, .076), (sx, y, .034), "step_paint", bevel=.007, colour=INK)


def beside(q):
    u, y = (dm.inverted() @ (Matrix.Translation(dm @ Vector((DX, 0, 0))) @ rotation((0, yaw, 0)) @ q)).x - DX - sx, q.y
    shade = 0
    for a, long, x0_ in ((-.30, .95, -.02), (.16, 1.18, .01), (.42, .80, .03), (-.10, 1.32, 0), (-.55, .62, -.03)):       # long leaves, out of focus
        t = max(0, min(1, (y - .30) / long))
        middle = x0_ + a * .32 * t * t + .02 * math.sin(t * 5)
        shade = max(shade, ease(1 - abs(u - middle) / (.052 * math.sin(math.pi * min(1, .12 + .88 * t)) + .012)) * ease((1 - t) * 6))
    shade = max(shade, ease((.42 - y) / .08) * ease((.115 - abs(u)) / .03) * .9)                                       # and its pot
    return mix(mix("#5a3512", "#ffdba0", .82 + .18 * ease(y / 2)), "#4d6a45", shade * .72)


frame_.sheet(lambda u, v: (sx + (u - .5) * (sw - .02), .13 + 2.08 * v, .014), 8, 20, LIT, colour=beside)
for y in (.62, 1.14, 1.66):
    frame_.box((sw - .02, .012, .030), (sx, y, .026), "step_gilt", bevel=0, colour=GILT)
if any(f.normal.z < 0 for f in frame_.bm.faces if (frame_.bm.normal_update() or True) and len(f.verts) == 4 and frame_.slots[f.material_index] == LIT):
    __import__("bmesh").ops.reverse_faces(frame_.bm, faces=[f for f in frame_.bm.faces if frame_.slots[f.material_index] == LIT and f.normal.z < 0])

# To the right of it: a place for letters, and the lever.
lm_ = dm @ Vector((-.905, 0, 0))
post = part("letterbox", (lm_.x, .74, lm_.z), (0, yaw, 0), solid=True, smooth_angle=40, touch=dict(sounds=["tink_0"], volume=.3, size=[.3, .4, .2]))
post.box((.250, .360, .080), (0, 0, .042), "step_gilt", bevel=.012, segments=2, colour=GILT)
post.box((.222, .332, .008), (0, 0, .084), "step_paint", bevel=0, colour=GREEN)
post.box((.262, .030, .100), (0, .188, .050), "step_gilt", bevel=.008, colour=GILT)
post.box((.180, .034, .012), (0, .105, .089), "step_paint", bevel=0, colour="#0c0d0f")
for i in range(5):                                       # a small sun on that too
    a = math.radians(30 + 30 * i)
    post.box((.075, .006, .008), (math.cos(a) * .062, -.115 + math.sin(a) * .062, .091), "step_gilt", (0, 0, math.degrees(a)), bevel=0, colour=GILT)
post.lathe([(.020, 0), (.018, .008), (0, .012)], (0, -.115, .087), "step_gilt", 14, (90, 0, 0), caps=False, colour=GILT)
post.box((.150, .003, .090), (.004, .100, .112), "step_plaster", (-24, 0, 3), bevel=0, colour="#f6f0e2")        # there is something in it
flap = part("letter_flap", (lm_ + (dm.to_3x3() @ Vector((0, 0, .098))) + UP * (.74 + .127)), (0, yaw, 0), turned=True, swing=dict(axis="x", sounds=["tink_0", "tink_1"], volume=.3, stiffness=90, damping=5, push=30, limit=40, radius=.08, at_local=[0, -.02, .01]), smooth_angle=40)
flap.box((.196, .046, .006), (0, -.022, .004), "step_gilt", bevel=0, colour=GILT)
flap.tube([(-.100, 0, .003), (.100, 0, .003)], .0055, "step_gilt", 10, colour=GILT)

lv = Vector((lm_.x, 1.27, lm_.z))
plate = part("doorstep_plate", tuple(lv), (0, yaw, 0), smooth_angle=40)
plate.box((.200, .300, .018), (0, 0, .009), "step_gilt", bevel=.006, colour=GILT)
plate.box((.178, .278, .006), (0, 0, .020), "step_paint", bevel=0, colour=CREAM)
draw = lambda pts, x, y=.080, rad=.0042: plate.tube([(x + a, y + b, .0245) for a, b in pts], rad, "step_paint", seg=5, caps=False, colour=INK)
# On the left, somebody who walks straight in; on the right, somebody on a step, before a door that is shut.
for x, shut in ((.045, False), (-.045, True)):
    if shut:
        draw([(-.002, -.030), (-.002, .030), (-.032, .030), (-.032, -.030)], x)
        draw([(-.009, -.004), (-.009, .003)], x, rad=.003)
        draw([(.040, -.042), (.019, -.042), (.019, -.032), (-.038, -.032)], x)
        mx, my = .024, .021
    else:
        draw([(.028, -.034), (.028, .032), (-.028, .032), (-.028, -.034)], x)
        mx, my = 0, .012
    plate.lathe([(.0085, 0), (.007, .004), (0, .005)], (x + mx, .080 + my, .022), "step_paint", 12, (90, 0, 0), caps=False, colour=INK)
    draw([(mx, my - .012), (mx, -.028)], x, rad=.0058)
KY = -.062
for i in range(2):
    a = math.radians(40 - 80 * i)
    plate.lathe([(.0065, 0), (.005, .004), (0, .005)], (-math.sin(a) * .066, KY + math.cos(a) * .066, .022), "step_paint", 10, (90, 0, 0), caps=False, colour=INK)
plate.lathe([(.040, 0), (.040, .008), (.034, .012)], (0, KY, .022), "step_gilt", 22, (90, 0, 0), colour=GILT)
lever = part("doorstep_lever", tuple(lv + UP * KY + dm.to_3x3() @ Vector((0, 0, .034))), (0, yaw, 40), turned=True, smooth_angle=40,
             comfort={"which": 4, "from": 40, "step": -80, "words": ["Next time, arrive straight in", "Next time, arrive here first"]})
lever.lathe([(.028, 0), (.028, .010), (.022, .016), (0, .017)], (0, 0, 0), "step_gilt", 16, (90, 0, 0), colour=GILT)
lever.tube([(0, 0, .014), (0, .030, .020), (0, .052, .026)], [.0065, .0058, .0052], "step_gilt", 10, colour=GILT)
lever.ball(.0125, (0, .060, .028), "step_paint", (1, 1, 1), 10, colour=NAVY)

# -- the looking glass ----------------------------------------------------------------------------------------------------------------------------
gm, glong = wall_at(GLASS)
gy = yaw_of(GLASS)
GW, GH, GUP = 1.10, 2.16, .115
glass = part("looking_glass", tuple(gm @ Vector((0, 0, 0))), (0, gy, 0), solid=True, smooth_angle=40)
glass.box((GW + .06, GH + .06, .012), (0, GUP + GH / 2, .006), "step_paint", bevel=0, colour=INK)


def asleep(q):
    """What it shows until somebody asks it: the light of the room, a good way off."""
    u, v = q.x / GW, (q.y - GUP) / GH
    c = mix("#40504f", "#8d9a92", ease(v * 1.1))
    c = mix(c, "#e6c48c", .70 * math.exp(-((u + .12) / .20) ** 2 - ((v - .90) / .10) ** 2))
    c = mix(c, "#d9a873", .34 * math.exp(-((u - .30) / .15) ** 2 - ((v - .56) / .24) ** 2))
    return mix(c, "#1f3a34", .5 * ease((.42 - v) / .10))


glass.sheet(lambda u, v: ((u - .5) * GW, GUP + GH * v, .0225), 10, 16, "step_silver", colour=asleep)
glass.bm.normal_update()
wrong = [f for f in glass.bm.faces if glass.slots[f.material_index] == "step_silver" and f.normal.z < 0]
if wrong:
    __import__("bmesh").ops.reverse_faces(glass.bm, faces=wrong)
for s in (-1, 1):
    glass.box((.050, GH + .10, .060), (s * (GW / 2 + .024), GUP + GH / 2, .030), "step_paint", bevel=.008, colour=INK)
    glass.box((.014, GH + .04, .068), (s * (GW / 2 + .012), GUP + GH / 2, .034), "step_gilt", bevel=0, colour=GILT)
glass.box((GW + .16, .110, .075), (0, .060, .037), "step_paint", bevel=.010, colour=INK)
glass.box((GW + .106, .014, .083), (0, .113, .041), "step_gilt", bevel=0, colour=GILT)
for i, (w_, tall) in enumerate(((GW + .13, .058), (.86, .054), (.56, .050), (.28, .046))):
    y = GUP + GH + .028 + .054 * i
    glass.box((w_, tall, .074 - .008 * i), (0, y, .037 - .004 * i), "step_paint", bevel=.007, colour=INK if i % 2 == 0 else GREEN)
    glass.box((w_ + .006, .010, .080 - .008 * i), (0, y + tall / 2 - .006, .040 - .004 * i), "step_gilt", bevel=0, colour=GILT)
r.spot("mirror", tuple(gm @ Vector((0, GUP + GH / 2, .030))), (0, gy, 0), name="doorstep_mirror", size=[GW - .012, GH - .012])
SCONCE = [gm @ Vector((s * .725, 1.66, .085)) for s in (-1, 1)]
for k, q in enumerate(SCONCE):
    p = part("sconce" + ("_2" if k else ""), (q.x, 0, q.z), (0, gy, 0), smooth_angle=40, touch=dict(sounds=["tink_0"], volume=.2, size=[.12, .7, .14], at_local=[0, 1.66, 0]))
    p.box((.105, .74, .020), (0, 1.66, -.074), "step_gilt", bevel=.006, colour=GILT)
    p.box((.070, .80, .026), (0, 1.66, -.070), "step_paint", bevel=.006, colour=GREEN)
    p.lathe([(.030, 0), (.036, .012), (.036, .508), (.030, .520)], (0, 1.40, 0), LIT, 12, caps=False, colour=lambda c: mix("#ffe0ae", "#fff3dc", ease(1 - abs(c.y - 1.66) / .30)))
    for y, turn in ((1.402, 180), (1.918, 0)):
        p.lathe([(.043, -.012), (.043, .012), (.032, .024), (.022, .050), (0, .056)], (0, y, 0), "step_gilt", 12, (turn, 0, 0), colour=GILT)
        p.box((.022, .022, .074), (0, y + (.004 if turn == 0 else -.004), -.038), "step_gilt", bevel=0, colour=GILT)

# -- the lamp ------------------------------------------------------------------------------------------------------------------------------------
top = high(C.x, C.z)
LAMP = Vector((C.x, top - .30, C.z))
lamp = part("ceiling_lamp", (C.x, top, C.z), swing=dict(sounds=["chime_4", "tink_0"], volume=.25, stiffness=40, damping=1.2, push=8, limit=4, radius=.3, at_local=[0, -.28, 0]), smooth_angle=40)
lamp.lathe([(0, -.045), (.105, -.045), (.115, -.030), (.115, -.012), (.150, -.010), (.150, .02)], (0, 0, 0), "step_gilt", 20, colour=GILT)
for k in range(3):
    a = TAU * k / 3 + .4
    lamp.tube([(math.sin(a) * .075, -.04, math.cos(a) * .075), (math.sin(a) * .19, -.200, math.cos(a) * .19)], .0050, "step_gilt", 8, colour=GILT)
for i, (w_, y, tall) in enumerate(((.235, -.215, .062), (.170, -.278, .056), (.105, -.335, .050))):
    lamp.lathe([(w_ * .90, -tall), (w_ * .985, -tall * .55), (w_, 0)], (0, y, 0), LIT, 18, caps=False, colour=lambda c, t=i: mix("#ffe2b0", "#fff4df", .3 + .3 * t))
    lamp.lathe([(w_ * .90, -.006), (w_ + .012, -.004), (w_ * .90, .009)], (0, y, 0), "step_gilt", 18, colour=GILT)
lamp.tube([(0, -.20, 0), (0, -.41, 0)], .010, "step_gilt", 5, caps=False, colour=GILT)
lamp.lathe([(0, -.420), (.012, -.412), (.018, -.398), (.030, -.392), (.092, -.386), (.097, -.383)], (0, 0, 0), "step_gilt", 24, colour=GILT, caps=False)
lamp.lathe([(.226, -.218), (0, -.212)], (0, 0, 0), LIT, 18, caps=False, colour="#ffecc8")

# -- the evening --------------------------------------------------------------------------------------------------------------------------------------
wm, wlong = wall_at(WINDOW)
wy = yaw_of(WINDOW)
WW, W0, W1 = 1.16, 1.02, 2.46


def evening(q):
    v = (q.y - W0) / (W1 - W0)
    c = mix("#ffb163", "#f28a5e", ease((v - .12) / .26))
    c = mix(c, "#b96f86", ease((v - .36) / .26))
    c = mix(c, "#3f4d86", ease((v - .58) / .46))
    c = mix(c, "#ffd48a", math.exp(-((q.x + .20) / .13) ** 2 - ((v - .20) / .095) ** 2))
    hill = .10 + .055 * math.sin(q.x * 4.2 + 1) + .03 * math.sin(q.x * 9)
    c = mix(c, "#5b4358", .88 * ease((hill + .035 - v) / .06))
    return mix(c, "#2b2c44", .92 * ease((.060 + .035 * math.sin(q.x * 6 + 4) - v) / .05))


win = part("evening_window", tuple(wm @ Vector((0, 0, 0))), (0, wy, 0), solid=True, smooth_angle=40)
win.sheet(lambda u, v: ((u - .5) * WW, W0 + (W1 - W0) * v, .012), 13, 22, LIT, colour=evening)
win.bm.normal_update()
if next(iter(win.bm.faces)).normal.z < 0:
    __import__("bmesh").ops.reverse_faces(win.bm, faces=win.bm.faces[:])
for s in (-1, 1):
    win.box((.055, W1 - W0 + .04, .075), (s * (WW / 2 + .020), (W0 + W1) / 2 + .01, .034), "step_paint", bevel=.008, colour=INK)
    win.box((.016, W1 - W0, .055), (s * WW / 6, (W0 + W1) / 2, .028), "step_gilt", bevel=0, colour=GILT)
win.box((WW + .11, .055, .080), (0, W1 + .020, .036), "step_paint", bevel=.008, colour=INK)
win.box((WW + .24, .040, .175), (0, W0 - .012, .080), "step_plaster", bevel=.010, colour=IVORY)
for k in range(1, 8):                                          # its own half a sun, let into the top of it
    a = math.pi + math.pi * k / 8
    d = Vector((math.cos(a), math.sin(a)))
    t1 = min((WW / 2) / max(1e-6, abs(d.x)), .52)
    c = Vector((0, W1)) + d * (.13 + t1) / 2
    bar(win, place((c.x, c.y, .010), (0, 0, math.degrees(a))), t1 - .13, .010, .022, GILT)
win.tube([(math.cos(math.pi + math.pi * k / 12) * .13, W1 + math.sin(math.pi + math.pi * k / 12) * .13, .0185) for k in range(13)], .0075, "step_gilt", 5, colour=GILT)
win.tube([(math.cos(math.pi + math.pi * k / 20) * .52, W1 + math.sin(math.pi + math.pi * k / 20) * .52, .0185) for k in range(21)], .0075, "step_gilt", 5, colour=GILT)
win.tube([(-.92, 2.625, .115), (.92, 2.625, .115)], .014, "step_gilt", 12, colour=GILT, ends="round")
for s in (-1, 1):
    win.ball(.027, (s * .935, 2.625, .115), "step_gilt", seg=9, colour=GILT)
    win.box((.020, .020, .115), (s * .84, 2.625, .058), "step_gilt", bevel=0, colour=GILT)
for s in (-1, 1):                                              # velvet, tied back
    def hang(u, v, s=s):
        u = u if s < 0 else 1 - u                              # so that it faces the room, whichever side it hangs
        gather = 1 - .50 * math.exp(-((v - .60) / .20) ** 2)
        across = (.93 - .36 * u * gather - .02 * (1 - gather))
        fold = .026 * math.sin(u * TAU * 5.5 + .5 * math.sin(v * 3)) * (1 - .35 * (1 - gather))
        return s * across, 2.61 - 2.50 * v, .115 + fold
    velvet = lambda q: mix("#1b5344", "#2f7a64", ease(.5 + .5 * math.sin(q.z * 90)))
    cur = part("curtain" + ("" if s < 0 else "_2"), tuple(wm @ Vector((0, 0, 0))), (0, wy, 0), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3, size=[.45, 2.2, .25], at_local=[s * .75, 1.4, .12]), smooth_angle=70)
    cur.sheet(hang, 22, 10, "step_velvet", uv_scale=(1.2, 4), colour=velvet)
    y = 2.61 - 2.50 * .60
    cur.tube([(s * .955, y + .055, .06), (s * .945, y + .02, .150), (s * .85, y - .012, .172), (s * .752, y + .012, .150), (s * .735, y + .04, .085)], .011, "step_gilt", 6, colour="#c89446")
# An aspidistra. There is always one.
pot = part("window_plant", tuple(wm @ Vector((.30, W0 + .008, .098))), (0, wy, 0), swing=dict(stands=True, sounds=["rustle_0"], volume=.25, stiffness=40, damping=1.6, push=20, limit=9, radius=.18, at_local=[0, .22, .02]), smooth_angle=60)
pot.lathe([(.040, 0), (.046, .004), (.062, .085), (.066, .092), (.066, .102), (.056, .102), (.054, .088), (0, .086)], (0, 0, 0), "step_paint", 14, colour=NAVY)
pot.lathe([(.0640, .070), (.0655, .076), (.0665, .084)], (0, 0, 0), "step_gilt", 14, caps=False, colour=GILT)
for k in range(11):
    a = k * 2.39996
    out = Vector((math.sin(a), 0, math.cos(a) * .55 + .28)).normalized()
    long, wide = rng.uniform(.20, .32), rng.uniform(.030, .042)
    side = out.cross(UP).normalized()

    def blade(u, v, out=out, long=long, wide=wide, side=side):
        body = max(.10, math.sin(math.pi * max(0, (v - .18) / .82) ** .8)) if v < 1 else 0
        q = Vector((0, .085, 0)) + out * (.02 + long * (.18 * v + .50 * v * v)) + UP * long * (1.05 * v - .42 * v * v)
        return q + side * (u - .5) * 2 * wide * body + UP * abs(u - .5) * .016 * body
    pot.sheet(blade, 2, 5, "step_leaf", colour=lambda q: mix("#2f5f35", "#79a659", ease(.35 + (q.y - .1) * 1.8)))

# -- by the hooks -------------------------------------------------------------------------------------------------------------------------------------
hm, hlong = wall_at(HOOKS)
hy = yaw_of(HOOKS)
hooks = part("coat_hooks", tuple(hm @ Vector((0, 0, 0))), (0, hy, 0), solid=True, smooth_angle=40)
hooks.box((1.02, .120, .024), (0, 1.76, .012), "step_wood", bevel=.006, colour=WALNUT)
hooks.box((1.04, .012, .032), (0, 1.823, .016), "step_gilt", bevel=0, colour=GILT)
for x in (-.39, -.13, .13, .39):
    hooks.box((.030, .076, .008), (x, 1.765, .027), "step_gilt", bevel=0, colour=GILT)
    hooks.tube([(x, 1.785, .030), (x, 1.782, .070), (x, 1.800, .098), (x, 1.832, .104)], [.0075, .0070, .0068, .0062], "step_gilt", 7, colour=GILT)
    hooks.ball(.0125, (x, 1.838, .104), "step_gilt", seg=6, colour=GILT)
    hooks.tube([(x, 1.748, .030), (x, 1.728, .055), (x, 1.738, .078)], [.0068, .0062, .0056], "step_gilt", 6, colour=GILT)

scarf = part("scarf", tuple(hm @ Vector((.13, 1.795, .072))), (0, hy, 0), turned=True, swing=dict(sounds=["cloth_0", "cloth_1"], volume=.3, stiffness=16, damping=1.4, push=24, limit=16, radius=.22, at_local=[0, -.40, .02]), smooth_angle=70)
BANDS = ("#a63d2f", "#efe0c2", "#1f4f73", "#efe0c2", "#c9862f", "#efe0c2")
knit = lambda q: BANDS[int((-q.y + 2) / .072) % 6]
for s, long, z_ in ((-1, .86, .030), (1, .70, .006)):
    def tail(u, v, s=s, long=long, z_=z_):
        wide = lerp(.045, .165, ease(v * 2.4))
        drop = long * v
        return s * lerp(.012, .052, ease(v * 2)) + (u - .5) * wide, -drop + .012, z_ * ease(v * 5) + .010 * math.sin(u * 9 + s) * ease(v * 3) * (1.2 - .4 * v) + .012
    scarf.sheet(tail, 4, 17, "step_cloth", thick=.007, uv_scale=(.4, 2), colour=knit)
    for i in range(9):
        q = Vector(tail((i + .5) / 9, 1))
        scarf.tube([q, q + Vector((rng.uniform(-.008, .008), -.058, rng.uniform(-.004, .004)))], [.0040, .0016], "step_cloth", 4, caps=False, colour=BANDS[int((long + 1.99) / .072) % 6])
scarf.tube([(-.030, .006, .012), (-.012, .020, .024), (.012, .020, .024), (.034, .006, .016)], [.020, .024, .024, .020], "step_cloth", 10, colour="#a63d2f", ends="round")

hat = part("hat", tuple(hm @ Vector((-.39, 1.822, .094))), (0, hy, 0), turned=True, swing=dict(sounds=["cloth_1"], volume=.25, stiffness=26, damping=1.6, push=24, limit=14, radius=.14, at_local=[0, -.05, .06]), smooth_angle=70)
hm_ = place((0, -.052, -.016), (74, 0, 6))


def felt(k, i, n=24):
    """Brim, band and crown of a trilby: egg-shaped, pinched in front and creased along the top."""
    out, up = ((.150, .012), (.156, .004), (.118, -.004), (.090, .000), (.088, .030), (.084, .066), (.074, .096), (.052, .100), (.024, .084), (0, .078))[k]
    a = TAU * i / n
    x_, z_ = math.sin(a) * out * .88, math.cos(a) * out * 1.08
    if k < 2:
        up += .020 * abs(math.sin(a)) ** 2 - .016 * ease(math.cos(a) * 1.3)
    if k in (5, 6, 7):
        pinch = math.exp(-((abs(math.atan2(math.sin(a), math.cos(a))) - .62) / .35) ** 2)
        x_ *= 1 - .22 * pinch
        z_ *= 1 - .10 * pinch
        up -= .012 * ease(math.cos(a))
    return hm_ @ Vector((x_, up, z_))


rows = [[felt(k, i) for i in range(24)] for k in range(9)] + [[felt(9, 0)]]
hat.mesh([tuple(q) for row in rows for q in row], [(k * 24 + i, k * 24 + (i + 1) % 24, (k + 1) * 24 + (i + 1) % 24, (k + 1) * 24 + i) for k in range(8) for i in range(24)] + [(192 + i, 192 + (i + 1) % 24, 216) for i in range(24)],
         "step_cloth", closed=False, _round=True, colour="#5d5348")
hat.mesh([tuple(hm_ @ (hm_.inverted() @ q * 1.0 + Vector((0, -.004, 0)))) for row in rows[:4] for q in row], [((k + 1) * 24 + i, (k + 1) * 24 + (i + 1) % 24, k * 24 + (i + 1) % 24, k * 24 + i) for k in range(3) for i in range(24)], "step_cloth", closed=False, _round=True, colour="#493f36")
hat.mesh([tuple(hm_ @ Vector((math.sin(TAU * i / 24) * .0920 * .88, y, math.cos(TAU * i / 24) * .0920 * 1.08))) for y in (.003, .027) for i in range(24)], [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)], "step_paint", closed=False, _round=True, colour=NAVY)
hat.bm.normal_update()
middle = hm_ @ Vector((0, .045, 0))

stand_at = hm @ Vector((-.56, 0, .185))
stand = part("umbrella_stand", tuple(stand_at), (0, hy, 0), solid=True, touch=dict(sounds=["tink_0", "tink_1"], volume=.3, size=[.3, .6, .3], at_local=[0, .3, 0]), smooth_angle=40)
stand.lathe([(.098, 0), (.112, .010), (.112, .030), (.098, .040), (.094, .060), (.108, .300), (.128, .470), (.134, .500), (.134, .512), (.126, .512), (.119, .470), (.099, .300), (.086, .050), (0, .046)], (0, 0, 0), "step_paint", 18, colour=GREEN)
for y, w_ in ((.178, .1015), (.446, .1250)):
    stand.lathe([(w_ - .002, 0), (w_ + .003, .003), (w_ + .003, .007), (w_ - .001, .010)], (0, y, 0), "step_gilt", 18, caps=False, colour=GILT)
stand.lathe([(.126, .506), (.140, .506), (.140, .518), (.126, .518)], (0, 0, 0), "step_gilt", 18, colour=GILT, caps=False)
for k, (tone, tilt, turn, long, crook) in enumerate((("#1f4060", 7, 20, .92, True), ("#8c2f2c", 9, 150, .86, False), ("#22252a", 8, 262, .95, True))):
    u_ = part("umbrella" + ("" if k == 0 else f"_{k + 1}"), tuple(stand_at + UP * .052), (0, turn, 0), swing=dict(stands=True, sounds=["wood_1", "tink_0"], volume=.3, stiffness=50, damping=2, push=14, limit=3, radius=.12, at_local=[0, .75, 0]), smooth_angle=50)
    m = place((0, 0, -.036), (tilt, 0, 0))
    n = 10

    def furled(j, i, tone=tone):
        rad, y = ((.007, .02), (.016, .06), (.030, .22), (.036, .42), (.032, .56), (.020, .66), (.010, .69))[j]
        a = TAU * i / n
        rad *= 1 + (.16 if i % 2 else -.10) * (1 if 0 < j < 6 else 0)
        a += y * 1.5
        return m @ Vector((math.sin(a) * rad, y * long / .95, math.cos(a) * rad))
    u_.loft([[tuple(furled(j, i)) for i in range(n)] for j in range(7)], "step_cloth", colour=lambda q, t=tone: mix(t, "#ffffff", .05 + .07 * noise.noise(q * 40)))
    u_.tube([m @ Vector((0, 0, 0)), m @ Vector((0, .03, 0))], [.004, .005], "step_gilt", 8, colour=GILT)
    s0 = .69 * long / .95
    if crook:
        pts = [m @ Vector((0, s0 - .01, 0)), m @ Vector((0, long - .06, 0))] + [m @ Vector((0, long - .06 + math.sin(a) * .036, .036 - math.cos(a) * .036)) for a in (math.radians(b_) for b_ in range(25, 206, 20))]
        u_.tube(pts, .0092, "step_wood", 8, colour="#a8743f", ends="round")
    else:
        u_.tube([m @ Vector((0, s0 - .01, 0)), m @ Vector((0, long - .05, 0))], .0075, "step_wood", 10, colour="#a8743f")
        u_.lathe([(.009, 0), (.015, .012), (.018, .035), (.015, .058), (0, .068)], tuple(m @ Vector((0, long - .06, 0))), "step_wood", 14, (tilt, 0, 0), colour="#8a5a32")

# -- the bench, and who jumps over it -------------------------------------------------------------------------------------------------------------------------
bm_, blong = wall_at(BENCH)
by = yaw_of(BENCH)
bench = part("bench", tuple(bm_ @ Vector((0, 0, 0))), (0, by, 0), solid=True, touch=dict(sounds=["cloth_0", "wood_0"], volume=.3, size=[1.3, .3, .45], at_local=[0, .42, .26]), smooth_angle=50)


def outline(w_, d_, n=7):
    """Square to the wall, and round at the front corners."""
    out = [(-w_ / 2, 0), (w_ / 2, 0)]
    rad = d_ * .62
    out += [(w_ / 2 - rad + math.cos(a) * rad, d_ - rad + math.sin(a) * rad) for a in (math.pi / 2 * i / n for i in range(n + 1))]
    out += [(-w_ / 2 + rad - math.sin(a) * rad, d_ - rad + math.cos(a) * rad) for a in (math.pi / 2 * i / n for i in range(n + 1))]
    return out


def slab(p, w_, d_, y0, y1, mat, tone, crown=0, edge=.010):
    rings = [[(x, y0, .024 + z) for x, z in outline(w_ - 2 * edge, d_ - edge)], [(x, y0 + edge, .024 + z) for x, z in outline(w_, d_)], [(x, y1 - edge, .024 + z) for x, z in outline(w_, d_)]]
    rings += [[(x * k, y1 - edge + edge * math.sin(math.acos(max(0, min(1, k_)))) + crown * (1 - k_ ** 2), .024 + d_ / 2 + (z - d_ / 2) * k) for x, z in outline(w_, d_)] for k, k_ in ((.95, .6), (.62, .2))]
    rings.append([(0, y1 + crown, .024 + d_ / 2)])
    p.loft(rings, mat, colour=tone, uv_scale=None) if False else p.loft(rings, mat, colour=tone)


slab(bench, 1.24, .42, .05, .335, "step_paint", INK)
slab(bench, 1.28, .45, .335, .372, "step_wood", WALNUT)
slab(bench, 1.22, .425, .372, .455, "step_cloth", "#2b6a57", .022, .022)
for y in (.10, .130):
    line_ = [(x * 1.004, y, .024 + z * 1.006) for x, z in outline(1.24, .42)[1:]] + [(-.622, y, .024)]
    bench.tube(line_, .0060, "step_gilt", 5, colour=GILT)
r.spot("seat", tuple(bm_ @ Vector((0, .475, .22))), (0, by, 0), name="bench seat")

hare = part("moon_hare", tuple(bm_ @ Vector((0, 1.70, .004))), (0, by, 0), solid=True, touch=dict(sounds=["chime_4"], volume=.25, size=[.7, .7, .1]), smooth_angle=50)
HR = .335
hare.lathe([(HR + .040, 0), (HR + .040, .026), (HR + .030, .036), (HR + .010, .036), (HR + .004, .020), (HR, .012)], (0, 0, 0), "step_gilt", 30, (90, 0, 0), caps=False, colour=GILT)
hare.lathe([(HR + .012, .010), (HR * .66, .0125), (HR * .33, .0140), (0, .0145)], (0, 0, 0), "step_paint", 30, (90, 0, 0), caps=False, colour=lambda q: mix("#28557f", "#132b45", ease(math.hypot(q.x, q.y) / HR)))
hare.lathe([(.190, .012), (.188, .021), (.150, .025), (0, .027)], (-.045, .055, 0), "step_paint", 30, (90, 0, 0), caps=False, colour=lambda q: mix("#fff1cf", "#e8cf9a", ease(.5 + 1.2 * noise.noise(Vector((q.x * 9, q.y * 9, 2))))))
for k in range(9):                                             # stars, or snow
    a, q_ = k * 2.39996 + .5, .235 + .065 * ((k * .618) % 1)
    if math.hypot(math.sin(a) * q_ + .045, math.cos(a) * q_ - .055) > .205 and math.cos(a) * q_ > -.13:
        hare.lathe([(.006, .010), (.0045, .018), (0, .019)], (math.sin(a) * q_, math.cos(a) * q_, 0), "step_gilt", 6, (90, 0, 0), caps=False, colour="#ffe3a4")
fur = lambda q: mix("#b67f38", "#ffd891", ease(.45 + q.y * 1.6 + q.z * 6))
lump = lambda x, y, a, b, turn, z_=.030, deep=.020: hare.ball(1, (x, y, z_), "step_gilt", (a, b, deep), 11 if a * b > .001 else 7, (0, 0, turn), colour=fur)
lump(.010, -.030, .115, .056, 14)                               # a hare, going over
lump(.085, -.052, .068, .060, -20, .034, .024)
lump(-.075, .005, .062, .048, 26, .033)
lump(-.142, .058, .042, .031, 22, .036)
lump(-.172, .050, .020, .016, 10, .037, .016)
lump(-.085, .108, .064, .0145, -28, .034, .010)
lump(-.075, .090, .062, .0130, -14, .038, .010)
lump(.158, -.018, .022, .018, 40, .034, .016)
limb = lambda pts, r0, r1: hare.tube([(x, y, .032) for x, y in pts], [lerp(r0, r1, i / (len(pts) - 1)) for i in range(len(pts))], "step_gilt", 7, colour=fur)
limb([(.105, -.080), (.150, -.108), (.196, -.100), (.236, -.118)], .021, .010)
limb([(.080, -.090), (.118, -.128), (.170, -.138)], .018, .009)
limb([(-.095, -.022), (-.142, -.040), (-.192, -.028)], .017, .008)
limb([(-.080, -.030), (-.112, -.066), (-.158, -.076)], .016, .008)
hare.ball(.0052, (-.150, .066, .0585), "step_paint", seg=6, colour=INK)
for k in range(13):                                            # grass, along the foot
    x = (k - 6) * .040
    y0 = -math.sqrt(max(0, HR ** 2 - x * x)) + .006
    hare.tube([(x, y0, .016), (x + .008 * math.sin(k * 2), y0 + .05 + .03 * ((k * .618) % 1), .024), (x + .030 * math.sin(k * 2.4), y0 + .085 + .05 * ((k * .618) % 1), .022)], [.0062, .0050, .0012], "step_paint", 4, colour="#2f7a64", caps=False)

# -- the narrow wall -------------------------------------------------------------------------------------------------------------------------------------------
nm, nlong = wall_at(NOOK)
ny = yaw_of(NOOK)
console = part("console", tuple(nm @ Vector((0, 0, 0))), (0, ny, 0), solid=True, smooth_angle=50, touch=dict(sounds=["wood_0"], volume=.3, size=[.9, .2, .35], at_local=[0, .8, .17]))
half = lambda w_, d_, n=12: [(math.cos(math.pi * i / n) * w_ / 2, math.sin(math.pi * i / n) * d_) for i in range(n + 1)]
for w_, d_, y0, y1, mat, tone in ((.92, .315, .785, .815, "step_wood", WALNUT), (.86, .290, .735, .787, "step_paint", INK), (.88, .300, .752, .764, "step_gilt", GILT), (.62, .215, .170, .190, "step_wood", WALNUT)):
    console.loft([[(x, y, .024 + z) for x, z in half(w_ - e, d_ - e / 2)] for y, e in ((y0, .010), (y0 + .005, 0), (y1 - .005, 0), (y1, .010))], mat, colour=tone, soft=False)
for a in (28, 90, 152):
    x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
    console.tube([(x * .36, .735, .024 + z * .225), (x * .33, .40, .024 + z * .200), (x * .275, .0, .024 + z * .165)], [.019, .016, .012], "step_paint", 12, colour=INK)
    console.cyl(.0155, .035, (x * .2775, 0, .024 + z * .1665), "step_gilt", seg=12, colour=GILT)
# A lamp like a mushroom, a bowl for keys, and what somebody brought back from a walk.
TABLE = nm @ Vector((-.24, 1.13, .165))
tl = part("table_lamp", tuple(nm @ Vector((-.24, .8155, .165))), (0, ny, 0), smooth_angle=60, swing=dict(stands=True, sounds=["tink_0"], volume=.25, stiffness=60, damping=2.4, push=8, limit=4, radius=.14, at_local=[0, .26, 0]))
tl.lathe([(.062, 0), (.066, .006), (.064, .016), (.030, .026), (.014, .050), (.012, .120), (.012, .245), (.020, .253), (0, .256)], (0, 0, 0), "step_gilt", 16, colour=GILT)
tl.lathe([(.122, .228), (.126, .234), (.118, .272), (.092, .312), (.050, .338), (.016, .345)], (0, 0, 0), LIT, 18, caps=False, colour=lambda q: mix("#ffcb84", "#ffeac8", ease((q.y - .22) / .10)))
tl.lathe([(.120, .229), (.060, .250), (.010, .254)], (0, 0, 0), LIT, 18, caps=False, colour="#fff0d2")
tl.lathe([(.018, .343), (.018, .350), (.008, .356), (.009, .366), (0, .372)], (0, 0, 0), "step_gilt", 14, colour=GILT)
bowl = part("key_bowl", tuple(nm @ Vector((.085, .8155, .205))), (0, ny, 0), touch=dict(sounds=["tink_0", "tink_1"], volume=.4, size=[.2, .12, .2]), smooth_angle=60)
bowl.lathe([(.034, 0), (.036, .006), (.060, .020), (.080, .042), (.084, .048), (.080, .049), (.056, .026), (0, .016)], (0, 0, 0), "step_paint", 18, colour=lambda q: "#e9e2d0" if q.y > .046 else "#2d6f8a")
for k, (x, z, a) in enumerate(((.012, .006, 20), (-.016, -.006, 135))):
    m = place((x, .030 + .006 * k, z), (6, a, 8))
    bowl.tube([m @ Vector((math.sin(TAU * i / 10) * .010, 0, math.cos(TAU * i / 10) * .010 - .016)) for i in range(11)], .0022, "step_gilt", 4, colour=GILT)
    bowl.tube([m @ Vector((0, 0, -.006)), m @ Vector((0, 0, .030))], .0020, "step_gilt", 6, colour=GILT)
    bowl.box((.0095, .0024, .009), tuple(m @ Vector((.0055, 0, .025))), "step_gilt", (6, a, 8), bevel=0, colour=GILT)
vase = part("vase", tuple(nm @ Vector((.285, .8155, .135))), (0, ny, 0), swing=dict(stands=True, sounds=["rustle_0", "tink_0"], volume=.25, stiffness=46, damping=1.8, push=16, limit=6, radius=.18, at_local=[0, .36, 0]), smooth_angle=60)
vase.lathe([(.034, 0), (.040, .006), (.058, .060), (.060, .090), (.046, .140), (.026, .172), (.024, .190), (.034, .206), (.028, .206), (.018, .190), (0, .180)], (0, 0, 0), "step_paint", 18, colour=lambda q: mix(GREEN_DEEP, "#3f8f78", ease(q.y / .2)))
for k in range(9):
    a = k * 2.39996
    out = Vector((math.sin(a) * .8, 0, math.cos(a) * .45 + .22))
    long, bend_ = rng.uniform(.26, .42), rng.uniform(.10, .30)
    pts = [Vector((0, .18, 0)) + out * bend_ * long * t * t * 1.6 + UP * long * t for t in (0, .35, .7, 1)]
    vase.tube(pts, [.0022, .0020, .0017, .0014], "step_wood", 3, caps=False, colour="#b08a58")
    d = (pts[3] - pts[2]).normalized()
    if k % 3:                                                  # hare's-tail grass
        c = pts[3]
        vase.tube([c - d * .004, c + d * .012, c + d * .034, c + d * .052], [.004, .0125, .0105, .0015], "step_mat", 5, caps=False, colour=lambda q, c=c: mix("#d9b98a", "#fff3da", ease((q - c).length / .04)))
    else:
        for j in range(4):
            q = pts[1].lerp(pts[3], .25 + .25 * j)
            e = Vector((math.sin(a + j * 2.4), .5, math.cos(a + j * 2.4))).normalized()
            vase.ball(.0078, tuple(q + e * .012), "step_paint", (1, 1.1, 1), 5, colour="#b8402f")
# And over that a fan of reeds round a disc, to throw the lamp's light about.
plaque = part("sun_plaque", tuple(nm @ Vector((0, 1.62, .006))), (0, ny, 0), solid=True, smooth_angle=40, touch=dict(sounds=["chime_4", "tink_1"], volume=.25, size=[.9, .6, .1], at_local=[0, .2, .03]))
for k in range(15):
    a = math.radians(6 + 168 * k / 14)
    long = (.42, .33)[k % 2]
    d = Vector((math.cos(a), math.sin(a), 0))
    n_ = Vector((-d.y, d.x, 0))
    w0, w1 = .013, .036 if k % 2 == 0 else .030
    pts = []
    for q_, w_ in ((.105, w0), (.105 + long, w1)):
        pts += [tuple(d * q_ - n_ * w_), tuple(d * q_ + Vector((0, 0, .024 if k % 2 == 0 else .018))), tuple(d * q_ + n_ * w_)]
    tip = d * (.105 + long + .030)
    pts.append(tuple(tip))
    for facet, tone in (((0, 3, 4, 1), 0), ((1, 4, 5, 2), 1), ((3, 6, 4), 0), ((4, 6, 5), 1)):
        q4 = [Vector(pts[i]) for i in facet]
        if (q4[1] - q4[0]).cross(q4[2] - q4[0]).z < 0:
            facet = facet[::-1]
        plaque.mesh([pts[i] for i in facet], [tuple(range(len(facet)))], "step_gilt" if k % 2 == 0 else "step_paint", closed=False, colour=(GILT, "#f0c878")[tone] if k % 2 == 0 else (GREEN_DEEP, "#357a65")[tone])
plaque.lathe([(.108, 0), (.108, .020), (.094, .034), (.060, .040), (0, .044)], (0, 0, 0), "step_gilt", 32, (90, 0, 0), caps=False, colour=GILT)
plaque.lathe([(.070, .0390), (.066, .046), (0, .050)], (0, 0, 0), "step_paint", 28, (90, 0, 0), caps=False, colour=INK)

# What feet are wiped on.
mm = Matrix.Translation(SUN) @ rotation((0, yaw, 0)) @ Matrix.Translation((0, 0, .46))
rug = part("doormat", tuple(mm.to_translation()), (0, yaw, 0), touch=dict(sounds=["cloth_0"], volume=.25, tags=["Foot"], size=[1.0, .1, .5]), smooth_angle=40)
oval = lambda w_, d_, y: [(math.cos(TAU * i / 28) * w_ * (1 + .08 * math.cos(TAU * i / 28 * 4) ** 2), y, math.sin(TAU * i / 28) * d_ * (1 + .08 * math.cos(TAU * i / 28 * 4) ** 2)) for i in range(28)]
rug.loft([oval(.47, .245, .001), oval(.475, .250, .006), oval(.468, .243, .014)], "step_mat", colour="#9a7a4c")
rug.loft([oval(.440, .216, .012), oval(.438, .214, .0185)], "step_mat", colour=GREEN_DEEP)
for q_, lift in ((.105, .0225),):
    rug.lathe([(q_ + .004, .017), (q_ + .004, lift), (q_ - .008, lift), (q_ - .008, .017)], (0, 0, 0), "step_mat", 24, caps=False, colour="#d6a656")
dot = lambda x, z, a, b, turn: rug.lathe([(1, .60), (.96, 1), (0, 1)], (x, 0, z), "step_mat", 14, (0, turn, 0), caps=False, scale=(a, .0225, b), colour="#d6a656")
dot(0, -.022, .040, .032, 0)
dot(-.024, .040, .0125, .042, -18)
dot(.030, .040, .0125, .042, 24)

# -- the light ------------------------------------------------------------------------------------------------------------------------------------------------------
door_z = dm.to_3x3() @ Vector((0, 0, 1))
LIGHTS = [(LAMP + Vector((x, -.14, z)), "#ffedd2", .66) for x, z in ((.16, 0), (-.16, 0), (0, .16), (0, -.16))]
LIGHTS += [(q + gm.to_3x3() @ Vector((0, y - 1.66, .13)), "#ffeacc", .27) for q in SCONCE for y in (1.50, 1.82)]
LIGHTS += [(dm @ Vector((DX + x, y, .22)), "#ffcf8e", .13) for x in (-.3, .3) for y in (1.2, 1.75)] + [(dm @ Vector((DX + sx, 1.3, .2)), "#ffcf8e", .06)]
LIGHTS += [(wm @ Vector((x, y, .22)), "#ff9a68", .12) for x in (-.3, .3) for y in (1.35, 1.9)]
LIGHTS += [(TABLE + UP * y, "#ffd296", .10) for y in (.10, -.09)]
AIR, AIR_LOW = "#f4e6d2", "#c9a98a"


def light_up(parts):
    """The light in the room, worked out once at every corner of everything, and multiplied into its colour."""
    points, faces, homes = [], [], []
    for p in parts:
        to = Matrix.Translation(p.at) @ rotation(p.rot)
        p.bm.normal_update()
        homes.append((p, to, to.to_3x3()))
        for f in p.bm.faces:
            if p.slots[f.material_index] == LIT:
                continue
            faces.append(tuple(range(len(points), len(points) + len(f.verts))))
            points += [to @ v.co for v in f.verts]
    tree = BVHTree.FromPolygons(points, faces)
    from kit import rgb
    lamps = [(q, Vector(rgb(c)) * k) for q, c, k in LIGHTS]
    sky, ground = Vector(rgb(AIR)), Vector(rgb(AIR_LOW))
    dirs = [(math.sqrt(1 - h * h), h, k * 2.39996) for k in range(14) for h in ((k + .5) / 14,)]
    for p, to, turn in homes:
        if p.col is None:
            continue
        smooth = math.cos(math.radians(p.rig.get("smooth_angle", 45) if hasattr(p, "rig") else 45))
        done = {}
        for f in p.bm.faces:
            if p.slots[f.material_index] == LIT:
                continue
            centre = f.calc_center_median()
            for l in f.loops:
                n = sum((g.normal * g.calc_area() for g in l.vert.link_faces if g.normal.dot(f.normal) > smooth), Vector())
                n = (turn @ (n if n.length > 1e-9 else f.normal)).normalized()
                if n.length < .5:
                    continue
                q = to @ l.vert.co.lerp(centre, .04)
                key = (l.vert.index, round(n.x, 2), round(n.y, 2), round(n.z, 2))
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
                    done[key] = got + ground.lerp(sky, .5 + .5 * n.y) * .36 * open_
                lit = done[key]
                c = l[p.col]
                got = [c[i] * lit[i] for i in range(3)]
                most = max(got)
                if most > .62:                                 # no brighter than a colour can be, and still the same colour
                    k = (.62 + .36 * (1 - math.exp(-(most - .62) / .36))) / most
                    got = [v * k for v in got]
                l[p.col] = (*got, c[3])


for p in r.parts:
    p.bm.verts.index_update()
light_up(r.parts)

r.spawn((.02, .03, 1.15), 0)
# Bright enough by itself for somebody to see what they are wearing: avatars have only this to be lit by.
r.air(ambient="#aa9e92", bounds=((.02, 1.5, 1.6), (4.2, 3.6, 4.0)))
if "--count" in sys.argv:
    print("[kit]", sorted(((sum(len(f_.verts) - 2 for f_ in p.bm.faces), p.name) for p in r.parts), reverse=True))
r.save()
