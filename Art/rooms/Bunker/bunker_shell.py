"""The tunnel, the blast door, the walls of where she lives, the long window, and the garage below."""
from bunker_base import *
from shell import along, wall

# -- the plan ---------------------------------------------------------------------------------------------------------------
# Where she lives, going round anticlockwise as seen from above. No two sides are parallel.
HOME = [(-2.40, 4.00), (2.10, 4.30), (3.75, 7.10), (3.35, 10.70), (-3.45, 9.98), (-4.25, 6.70)]
# The garage. Its first side is the other face of the wall that the window is in.
HALL = [(-8.90, 9.95), (8.10, 11.75), (9.00, 20.00), (7.70, 27.90), (-7.20, 26.70), (-9.70, 18.60)]
TUNNEL = [(-1.32, 0), (1.86, 0), (1.72, 3.40), (-1.20, 3.20)]
home_h = lambda x, z: 2.84 + .018 * x - .014 * (z - 7)
hall_h = lambda x, z: 3.13 + .012 * (z - 18) - .010 * x
tunnel_h = lambda x, z: lerp(3.36, 2.74, smooth(z / 1.5)) + .015 * x
THICK = .85                                     # the wall that the blast door shuts
GATE = (1.70, 3.20, 0, 2.28)                    # the hole in it, along HOME[0] to HOME[1]
WIN = (.50, 4.95, .54, 2.42)                    # the window, along HOME[3] to HOME[4]
OUT = (5.42, 6.52, 0, 2.20)                     # and the way out to the stair


def stained(q):
    """Concrete: darker where it meets the floor, and where water comes down."""
    k = 1 + .13 * n3(q, .45, 3) + .07 * n3(q, 1.6, 8)
    return (k, k * 1.005, k * .985)


def damp(low):
    def tone(q):
        k = stained(q)[0] * (1 - .30 * smooth(1 - (q[1] - low) / .55) * (.7 + .8 * n3(q, .9, 5)))
        return (k, k * 1.01, k * .97)
    return tone


def paint_part(p, tone, mat=None, since=0):
    """Colours what is already there, one corner at a time."""
    if p.col is None:
        p.col = p.bm.loops.layers.float_color.new("Col")
    p.bm.faces.ensure_lookup_table()
    slot = p.slots.index(mat) if mat else None
    for f in p.bm.faces[since:]:
        for l in f.loops:
            if slot is None or f.material_index == slot:
                l[p.col] = (*tone(l.vert.co), 0)


walls = r.part("walls", solid=True, smooth_angle=30)
sides = list(zip(HOME, HOME[1:] + HOME[:1]))
NICHE = (.72, 2.86, .42, 1.62)                  # where the bunk is, along HOME[4] to HOME[5]
for k, (a, b) in enumerate(sides):
    holes = {0: [GATE], 3: [WIN, OUT], 4: [NICHE]}.get(k, [])
    wall(walls, a, b, home_h, "cast", holes, THICK if k == 0 else .20, above=.05)
for x, z in HOME:                               # behind each corner, where two of them leave a gap
    mx, mz = -.1, 7.2
    d = math.hypot(x - mx, z - mz)
    if not (z < 4.5):
        walls.box((.30, 2.95, .30), (x + (x - mx) / d * .20, 1.45, z + (z - mz) / d * .20), "cast", (0, math.degrees(math.atan2(x - mx, z - mz)), 0), bevel=0)
paint_part(walls, lambda q, tone=damp(0): tuple(v * .82 for v in tone(q)))
first = len(walls.bm.faces)
for a, b, cut in ((TUNNEL[0], TUNNEL[1], [(.56 - .0, .56 + 1.62 - .1 + .1, 0, 3.15)]), (TUNNEL[1], TUNNEL[2], []), (TUNNEL[3], TUNNEL[0], [])):
    if a == TUNNEL[0]:
        cut = [(1.32 - .81, 1.32 + .81, 0, 3.15)]
    wall(walls, a, b, lambda x, z: max(tunnel_h(x, z), 3.30 if z < .01 else 0), "cast", cut, .24, above=.06)
paint_part(walls, lambda q, tone=damp(0): tuple(v * .82 for v in tone(q)), since=first)
hall = r.part("wall", solid=True, smooth_angle=30)
u_ = lambda x: (x - .058 + 8.90) / .9944       # how far along the garage's side of the window wall something at x is
at_ = lambda s: along(HOME[3], HOME[4], s)[0]
RAMP = (6.60, 12.60, G - .1, 2.90)              # the way out to the street, along HALL[3] to HALL[4]
for k, (a, b) in enumerate(zip(HALL, HALL[1:] + HALL[:1])):
    holes = {0: [(u_(at_(WIN[1])), u_(at_(WIN[0])), WIN[2], WIN[3]), (u_(at_(OUT[1])), u_(at_(OUT[0])), 0, OUT[3])], 3: [RAMP]}.get(k, [])
    wall(hall, a, b, hall_h, "cast", holes, .30, below=-G + .05, above=.05)
paint_part(hall, lambda q, tone=damp(G): tuple(v * .80 for v in tone(q)))

# -- floors and ceilings ---------------------------------------------------------------------------------------------------------
def trodden(q):
    """Paler where people walk, darker in the corners."""
    path = min(abs(q[0] - .1) if q[2] < 7 else 9, (V(q[0], 0, q[2]) - V(.3, 0, 8.6)).length * .6)
    k = .80 + .17 * smooth(1.2 - path) + .10 * n3(q, .8, 2) + .05 * n3(q, 2.6, 7)
    k *= .66
    return (k * 1.0, k * 1.02, k * 1.0)


def cells(outline, step):
    """An outline cut into squares, so that a colour can change across it."""
    xs, zs = [q[0] for q in outline], [q[1] for q in outline]
    out = []
    lines = []
    for lo, hi in ((min(xs), max(xs)), (min(zs), max(zs))):
        n = max(1, round((hi - lo) / step))
        lines.append([lo + (hi - lo) * i / n for i in range(n + 1)])
    for x0, x1 in zip(lines[0], lines[0][1:]):
        for z0, z1 in zip(lines[1], lines[1][1:]):
            shape = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
            for a, b in zip(outline, outline[1:] + outline[:1]):
                side = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
                kept = []
                for q, w in zip(shape, shape[1:] + shape[:1]):
                    s, t = side(q), side(w)
                    if s >= -1e-9:
                        kept.append(q)
                    if (s < -1e-9) != (t < -1e-9):
                        f = s / (s - t)
                        kept.append((q[0] + (w[0] - q[0]) * f, q[1] + (w[1] - q[1]) * f))
                shape = kept
                if not shape:
                    break
            shape = [q for i, q in enumerate(shape) if math.dist(q, shape[i - 1]) > 1e-5]
            if len(shape) > 2:
                out.append(shape)
    return out


def level(p, outline, h, mat, step, tone, up=True, thick=.2):
    """A floor (up) or a ceiling, in squares, with a plain slab behind it to stop light and feet."""
    points, number, faces = [], {}, []
    for shape in cells(outline, step):
        face = []
        for q in shape:
            key = (round(q[0], 3), round(q[1], 3))
            if key not in number:
                number[key] = len(points)
                points.append((q[0], h(*q), q[1]))
            if number[key] not in face:
                face.append(number[key])
        if len(face) > 2:
            faces.append(face[::-1] if up else face)
    p.mesh(points, faces, mat, closed=False, colour=tone, uv_all=lambda q: (q.x, q.z))
    n = len(p.bm.faces)
    p.bm.faces.ensure_lookup_table()
    mark = p.bm.faces[n - len(faces):]
    p.bm.normal_update()
    if sum(f.normal.y for f in mark) * (1 if up else -1) < 0:
        bmesh.ops.reverse_faces(p.bm, faces=mark)


grow = lambda outline, k: [(x + (x - sum(q[0] for q in outline) / len(outline)) * k, z + (z - sum(q[1] for q in outline) / len(outline)) * k) for x, z in outline]
floor = r.part("floor", solid=True, lm=1.3)
level(floor, grow(HOME, .025), lambda x, z: 0, "slab", .75, trodden)
gm, ga = along(HOME[0], HOME[1], GATE[0]), along(HOME[0], HOME[1], GATE[1])
g_in = lambda s, out: along(HOME[0], HOME[1], s, out)[:2]
level(floor, grow(TUNNEL, .02), lambda x, z: -.0005, "slab", .75, trodden)
level(floor, [g_in(GATE[0] - .01, -THICK - .1), g_in(GATE[1] + .01, -THICK - .1), g_in(GATE[1] + .01, .1), g_in(GATE[0] - .01, .1)], lambda x, z: .004, "slab", 1, lambda q: grey(.82))
for shape in (grow(HOME, .05), grow(TUNNEL, .04)):          # what they lie on, which keeps out light
    plate(floor, [(x, -.004, z) for x, z in shape], .2, "slab", 0, colour=grey(.4), out=UP)
w_in = lambda s, out: along(HOME[3], HOME[4], s, out)[:2]
level(floor, [w_in(OUT[0] - .01, .02), w_in(OUT[1] + .01, .02), w_in(OUT[1] + .01, -.60), w_in(OUT[0] - .01, -.60)][::-1], lambda x, z: .004, "slab", 1, lambda q: grey(.8))

SHAFT, SHAFT_R = (1.34, 6.42), .62              # where the rain comes in


def with_hole(outline, centre, rad, h, p, mat, tone):
    """The ceiling round the shaft: squares, and then the hole cut out of those that it goes through."""
    b = bmesh.new()
    lay = b.loops.layers.uv.new("UVMap")
    seen = {}
    for shape in cells(outline, .62):
        vs = []
        for q in shape:
            key = (round(q[0], 3), round(q[1], 3))
            if key not in seen:
                seen[key] = b.verts.new((q[0], h(*q), q[1]))
            if seen[key] not in vs:
                vs.append(seen[key])
        if len(vs) > 2:
            b.faces.new(vs)
    n = 8
    ring = [(centre[0] + rad / cos(math.pi / n) * cos(TAU * (i + .5) / n), centre[1] + rad / cos(math.pi / n) * sin(TAU * (i + .5) / n)) for i in range(n)]
    for i in range(n):
        q, w = ring[i], ring[(i + 1) % n]
        d = V(w[0] - q[0], 0, w[1] - q[1]).normalized()
        near = [f for f in b.faces if (f.calc_center_median() - V(centre[0], h(*centre), centre[1])).length < 2.2]
        geom = list({e for f in near for e in f.edges} | {v for f in near for v in f.verts}) + near
        bmesh.ops.bisect_plane(b, geom=geom, plane_co=(q[0], 0, q[1]), plane_no=(d.z, 0, -d.x))
    inside = [f for f in b.faces if all((f.calc_center_median() - V(q[0], h(*q), q[1])).dot(V(-(w[1] - q[1]), 0, w[0] - q[0])) > 0 for q, w in zip(ring, ring[1:] + ring[:1]))]
    bmesh.ops.delete(b, geom=inside, context="FACES")
    b.normal_update()
    if sum(f.normal.y for f in b.faces) > 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    tu, tv = r.tiles(mat)
    for f in b.faces:
        for l in f.loops:
            l[lay].uv = (l.vert.co.z / tu, l.vert.co.x / tv)
    p._take(b, mat, Matrix(), uv="keep", colour=tone)
    return ring


lid = r.part("ceiling", smooth_angle=30)
sooty = lambda q: tuple(v * .74 * (1 - .25 * smooth(1 - math.hypot(q[0] + 2.9, q[2] - 5.6) / 1.4)) for v in stained(q))      # over the burner
RING = with_hole(grow(HOME, .03), SHAFT, SHAFT_R, home_h, lid, "cast", sooty)
n_ = 8
tops = 9.6                                      # the shaft goes up to the street, and there is a lamp up there
for i in range(n_):
    q, w = RING[i], RING[(i + 1) % n_]
    hq, hw = home_h(*q), home_h(*w)
    grid_ = [[V(lerp(q[0], w[0], k), lerp(lerp(hq, hw, k), tops, j / 6), lerp(q[1], w[1], k)) for k in (1, 0)] for j in range(7)]
    lid.mesh([tuple(v) for row in grid_ for v in row], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(6)], "cast", closed=False,
             colour=lambda s: tuple(v * .8 * (1 - .25 * n3(s, .8, 4)) for v in stained(s)), uv_all=lambda s, q=q, w=w: ((V(s.x, 0, s.z) - V(q[0], 0, q[1])).length + i * .52, s.y))
f0 = len(lid.bm.faces) - 6 * n_
lid.bm.faces.ensure_lookup_table()
lid.bm.normal_update()
turn_ = [g for g in lid.bm.faces[f0:] if g.normal.dot(V(SHAFT[0], 0, SHAFT[1]) - V(g.calc_center_median().x, 0, g.calc_center_median().z)) < 0]
if turn_:
    bmesh.ops.reverse_faces(lid.bm, faces=turn_)
level(lid, [(-1.6, -.1), (2.1, -.1), (2.1, 3.7), (-1.6, 3.5)], lambda x, z: tunnel_h(x, z), "cast", .5, sooty, up=False)
# What is over the head in the gate and in the way out is the underside of the walls there, so nothing is wanted.
# Two beams across the living room, and the splay where each comes down on the wall.
for (ax, az), (bx, bz) in (((-4.4, 7.9), (3.9, 8.36)), ((-2.55, 4.72), (2.5, 4.93))):
    a, b = V(ax, 0, az), V(bx, 0, bz)
    d = (b - a).normalized()
    side = V(-d.z, 0, d.x)
    n = 10
    prof = [(-.16, .06), (-.16, -.20), (-.125, -.235), (.125, -.235), (.16, -.20), (.16, .06)]
    rings = [[a.lerp(b, i / n) + side * o + UP * (home_h(*[a.lerp(b, i / n)[k] for k in (0, 2)]) + y) for o, y in prof] for i in range(n + 1)]
    lid.loft([[tuple(q) for q in ring] for ring in rings], "cast", soft=False, colour=stained, uv_all=lambda q: (q.x, q.y + q.z))

ground = r.part("ground", solid=True, lm=1.0)


def driven(q):
    """The garage floor: tracks have ground a pale lane from the ramp to the bay, and nothing dries in the corners."""
    k = .80 + .10 * n3(q, .35, 6) + .07 * n3(q, 1.4, 1)
    lane = min(abs(q[0] - (.95 - 1.45)), abs(q[0] - (.95 + 1.45))) if q[2] > 17 else 9
    k += .10 * smooth(1 - lane / .55)
    wall_ = min(q[0] + 9.3, 8.6 - q[0], q[2] - 10.6)
    k *= 1 - .22 * smooth(1 - wall_ / 1.3)
    k *= .60                                     # it has not been dry since it was poured
    return (k, k * 1.01, k)


level(ground, grow(HALL, .02), lambda x, z: G, "slab", .85, driven)
roof = r.part("roof", smooth_angle=30, lm=.6)
level(roof, grow(HALL, .02), hall_h, "cast", 1.4, lambda q: tuple(v * .82 for v in stained(q)), up=False)

# -- columns and beams -----------------------------------------------------------------------------------------------------------------
POSTS = [(-6.82, 16.70), (6.32, 15.62), (-4.85, 24.60), (4.50, 24.25)]     # the front two stand wide, so that the tank is seen whole from the stair
frame_ = hall


def beam(a, b, wide, deep, h, tone=stained, over=.05):
    a, b = V(a[0], 0, a[1]), V(b[0], 0, b[1])
    d = (b - a).normalized()
    side = V(-d.z, 0, d.x)
    c = min(.05, wide * .2)
    prof = [(-wide / 2, over), (-wide / 2, -deep + c), (-wide / 2 + c, -deep), (wide / 2 - c, -deep), (wide / 2, -deep + c), (wide / 2, over)]
    n = max(1, round((b - a).length / 1.6))
    rows = [[a.lerp(b, i / n) + side * o + UP * (h(a.lerp(b, i / n).x, a.lerp(b, i / n).z) + y) for o, y in prof] for i in range(n + 1)]
    frame_.loft([[tuple(q) for q in row] for row in rows], "cast", soft=False, colour=lambda q: tuple(v * .92 for v in tone(q)), uv_all=(lambda q: (q.x, q.y + q.z)) if abs(d.x) > .7 else (lambda q: (q.z, q.y + q.x)))


beam((-9.7, 16.94), (9.0, 15.40), .62, .52, hall_h)
beam((-9.0, 24.76), (8.6, 24.09), .62, .52, hall_h)
for x0, x1 in ((-6.9, -6.7), (-2.2, -1.9), (2.2, 2.45), (6.55, 6.4)):
    beam((x0, 10.0), (x1, 27.6), .30, .27, hall_h)
for k, (x, z) in enumerate(POSTS):
    yw = (4.5, -3, 2, 6)[k]
    s = .66
    c = .07
    out = [(-s / 2, -s / 2 + c), (-s / 2 + c, -s / 2), (s / 2 - c, -s / 2), (s / 2, -s / 2 + c), (s / 2, s / 2 - c), (s / 2 - c, s / 2), (-s / 2 + c, s / 2), (-s / 2, s / 2 - c)]
    pm = place((x, 0, z), (0, yw, 0))
    lv = [G - .02, G + .9, G + 2, G + 3.2, G + 4.4, hall_h(x, z) - .40]
    frame_.loft([[tuple(pm @ V(a, y, b)) for a, b in out] for y in lv], "cast", soft=False, colour=damp(G), uv_all=lambda q: ((q.x + q.z) * .72, q.y))
    top = hall_h(x, z) - .53                      # and a head that spreads the load
    frame_.loft([[tuple(pm @ V(a * e, y, b * e)) for a, b in out] for y, e in ((top - .34, 1.0), (top - .04, 1.62), (top + .06, 1.62))], "cast", soft=False, colour=stained)
    # Painted bands and steel on the corners, up to where a bumper reaches.
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        w_ = .11
        L = [(sx * (s / 2 + .012), sz * (s / 2 - w_)), (sx * (s / 2 + .012), sz * (s / 2 - c + .006)), (sx * (s / 2 - c + .006), sz * (s / 2 + .012)), (sx * (s / 2 - w_), sz * (s / 2 + .012)),
             (sx * (s / 2 - w_), sz * (s / 2 - .01)), (sx * (s / 2 - .01), sz * (s / 2 - w_))]
        for j in range(4):
            frame_.loft([[tuple(pm @ V(a, y, b)) for a, b in L] for y in (G + .02 + j * .22, G + .019 + (j + 1) * .22)], "enamel", soft=False, colour=worn(ORANGE if (j + k) % 2 else INK, 3, .7, 1.1, k + j, floor=G, reach=.7))
        for y in (G + .80,):
            bolt(frame_, pm @ V(sx * (s / 2 + .012), y, sz * (s / 2 - .085)), pm.to_3x3() @ V(sx, 0, 0), .013)

# -- the blast door --------------------------------------------------------------------------------------------------------------------------
# d: into the wall from the side of the tunnel, along the way in; the frame of it stands on that face.
gx, gz, gyaw = along(HOME[0], HOME[1], (GATE[0] + GATE[1]) / 2, -THICK)
gate_m = place((gx, 0, gz), (0, gyaw + 180, 0))                    # z towards the front door, x to the left of whoever comes in
GW, GH = (GATE[1] - GATE[0]) / 2, GATE[3]
gate = r.part("door_frame", solid=True, smooth_angle=40)
tone_frame = worn("#5d6a62", 2.2, .75, 1.1, 4, floor=0, reach=.5)
# A steel frame let into the concrete: a flat face, a step for the leaf to land on, and the lining that goes through.
prof = [(-.004, -THICK - .03), (-.030, -THICK - .03), (-.030, .070), (-.012, .078), (.115, .078), (.128, .066), (.128, .030), (.235, .030), (.245, .020), (.245, -.012), (-.004, -.012)]
path = [V(s * GW, y, 0) for s, y in ((1, -.03), (1, GH), (-1, GH), (-1, -.03))]


def jamb(p, prof, path, m, mat, tone):
    """A profile of (out of the hole, towards the tunnel) carried up one side of a hole, over it and down the other."""
    rows = []
    for i, q in enumerate(path):
        out = [V(1, 0, 0), V(1, 1, 0), V(-1, 1, 0), V(-1, 0, 0)][i]
        rows.append([tuple(m @ (q + out * a + V(0, 0, c))) for a, c in prof])
    p.loft(rows, mat, soft=False, colour=tone)


jamb(gate, prof, path, gate_m, "enamel", tone_frame)
seal = [(.030, .072), (.036, .092), (.062, .098), (.088, .092), (.094, .072)]
jamb(gate, seal, path, gate_m, "tyre", grey(.35))
for y in (.35, .85, 1.35, 1.85, 2.18):
    for s in (-1, 1):
        bolt(gate, gate_m @ V(s * (GW + .185), y, .030), gate_m.to_3x3() @ V(0, 0, 1), .018)
for x in (-.55, -.18, .18, .55):
    bolt(gate, gate_m @ V(x, GH + .185, .030), gate_m.to_3x3() @ V(0, 0, 1), .018)
plate(gate, [gate_m @ V(-GW, .010, .10), gate_m @ V(GW, .010, .10), gate_m @ V(GW, .010, -THICK - .06), gate_m @ V(-GW, .010, -THICK - .06)][::1], .012, "bare_metal", .003, colour=worn("#8b8d88", 3))

# The leaf stands open, turned 93 degrees about the pin on the right of whoever comes in.
LW, LH, LT = 1.86, 2.52, .44
pin = gate_m @ V(-(GW + .30), 0, .085 + .12)
swing = 93
leaf_m = Matrix.Translation(pin) @ Matrix.Rotation(math.radians(-swing), 4, "Y") @ place((0, 0, 0), turn_of(gate_m)) @ Matrix.Translation((.17, 0, -.10))
# In leaf_m: x across the leaf from the hinge, y up, z away from the people that it shuts in; its inner face is at z = 0.
leaf = r.part("blast_door", solid=True, smooth_angle=38, touch=dict(sounds=["thud_0", "wall_light"], volume=.5, reach=10))
L_ = lambda x, y, z: leaf_m @ V(x, y, z)
tone_leaf = worn("#4e5b54", 1.3, .75, 1.15, 9, floor=0, reach=.6)
LOW = .055


def leaf_ring(x0, y0, x1, y1, z, c=.05):
    return [L_(x0 + c, y0, z), L_(x1 - c, y0, z), L_(x1, y0 + c, z), L_(x1, y1 - c, z), L_(x1 - c, y1, z), L_(x0 + c, y1, z), L_(x0, y1 - c, z), L_(x0, y0 + c, z)]


# Two steps, as a safe has: the plug that goes into the frame, and the flange that lands on it.
leaf.loft([[tuple(q) for q in leaf_ring(*row)] for row in ((.13, LOW + .10, LW - .13, LH - .10, 0, .05), (.115, LOW + .085, LW - .115, LH - .085, .015, .05), (.115, LOW + .085, LW - .115, LH - .085, .10, .05),
            (0, LOW, LW, LH, .105, .07), (-.008, LOW - .008, LW + .008, LH + .008, .118, .07), (-.008, LOW - .008, LW + .008, LH + .008, LT - .02, .07), (.012, LOW + .012, LW - .012, LH - .012, LT, .07))], "enamel", soft=False, colour=tone_leaf)
nin = leaf_m.to_3x3() @ V(0, 0, -1)
# Ribs on the inner face, round a panel that is let in.
for x0, y0, x1, y1 in ((.17, .17, LW - .17, .27), (.17, LH - .28, LW - .17, LH - .18), (.17, .17, .27, LH - .18), (LW - .27, .17, LW - .17, LH - .18), (.17, 1.60, LW - .17, 1.68), (.17, .82, LW - .17, .90)):
    wide_ = -.045 if x1 - x0 > .5 else -.041     # where they cross, one stands a little proud
    plate(leaf, [L_(x0, y0, wide_), L_(x0, y1, wide_), L_(x1, y1, wide_), L_(x1, y0, wide_)], .05, "enamel", .008, colour=worn("#5a6860", 2, .8, 1.1, x0))
for x in [.22 + i * (LW - .44) / 6 for i in range(7)]:
    for y in (.22, LH - .23):
        bolt(leaf, L_(x, y, -.045), nin, .017)
for y in (.52, 1.25, 1.96):
    for x in (.22, LW - .22):
        bolt(leaf, L_(x, y, -.045), nin, .017)
# The wheel turns a cam, the cam pulls six bars, and each bar draws a bolt as thick as a wrist.
HUBX, HUBY = LW / 2 + .02, 1.25
leaf.lathe([(.20, -.004), (.20, .030), (.185, .042), (.10, .050), (.10, .085), (.085, .095), (0, .095)], tuple(L_(HUBX, HUBY, -.002)), "bare_metal", 26, turn_of(about((0, 0, 0), nin) @ Matrix.Rotation(math.pi / 2, 4, "X")), caps=False, colour=grey(.62))
for sx, y in ((-1, .52), (-1, 1.25), (-1, 2.02), (1, .52), (1, 1.25), (1, 2.02)):
    edge_ = .115 if sx < 0 else LW - .115
    x_in = HUBX + sx * .16
    bar = [L_(x_in, HUBY + (y - HUBY) * .16, -.030), L_(edge_ - sx * .30, y, -.030), L_(edge_ - sx * .02, y, -.030)]
    leaf.tube(bar, .019, "bare_metal", seg=8, colour=grey(.8))
    for bx in (.10, .24):                       # what holds the bar to the door
        q = L_(edge_ - sx * bx, y, -.024)
        leaf.box((.055, .085, .055), tuple(q), "enamel", turn_of(leaf_m), bevel=.008, colour=worn("#39443f", 3))
    out = edge_ + sx * .085
    leaf.tube([L_(edge_ - sx * .01, y, .055), L_(out - sx * .012, y, .055), L_(out, y, .055)], [.040, .040, .030], "bare_metal", seg=18, colour=grey(1.05))
    leaf.lathe([(.040, .0), (.062, .0), (.062, .012), (.058, .016), (.042, .016)], tuple(L_(edge_ - sx * .004, y, .055)), "bare_metal", 18, turn_of(about((0, 0, 0), leaf_m.to_3x3() @ V(sx, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X")), caps=False, colour=grey(.55))
# The seal that the plug carries, and a stripe that says mind your fingers.
ring = leaf_ring(.055, LOW + .05, LW - .055, LH - .05, .100, .07)
leaf.tube([*ring, ring[0]], .016, "tyre", seg=6, colour=grey(.35), _smooth=True)
for i in range(11):
    y0 = .16 + i * .205
    plate(leaf, [L_(LW + .0095, y0, .16), L_(LW + .0095, y0 + .10, .16), L_(LW + .0095, y0 + .17, LT - .06), L_(LW + .0095, y0 + .07, LT - .06)][::-1], .003, "enamel", 0, colour=worn(ORANGE, 4, .7, 1.1, i))
# Two hinges: knuckles on the wall and on the leaf, and a pin through each.
for y in (.46, 2.06):
    c = V(pin.x, y, pin.z)
    turn_g = turn_of(gate_m)
    for k, (h0, own) in enumerate(((-.21, 0), (-.07, 1), (.07, 0))):
        leaf.lathe([(.088, .003), (.095, .010), (.095, .130), (.088, .137)], (c.x, y + h0, c.z), "enamel", 22, colour=worn("#39443f" if own else "#5d6a62", 3, .8, 1.1, k), caps=True)
        if own:                                 # a strap that runs out over the leaf
            plate(leaf, [L_(-.16, y - .066, .04), L_(.62, y - .046, .092), L_(.62, y + .046, .092), L_(-.16, y + .066, .04)][::-1], .06, "enamel", .01, colour=worn("#39443f", 3))
        else:
            q0, q1 = gate_m.inverted() @ V(pin.x, y, pin.z), None
            leaf.box((.17, .125, .13), tuple(gate_m @ V(q0.x + .02, y + h0 + .070, .092)), "enamel", turn_g, bevel=.012, colour=worn("#5d6a62", 3))
    leaf.lathe([(0, -.250), (.040, -.250), (.050, -.242), (.050, -.215)], (c.x, y, c.z), "bare_metal", 18, caps=False)
    leaf.lathe([(.050, .205), (.050, .238), (.040, .250), (.022, .262), (0, .264)], (c.x, y, c.z), "bare_metal", 18, caps=False)
wm = about(L_(HUBX, HUBY, -.17), nin)
wheel = r.part("door_wheel", tuple(wm.translation), turn_of(wm), turned=True, loose=True, smooth_angle=50, hinge=dict(open=135, axis="z", seconds=1.6, text="Turn", sound="creak_1", shuts="Bunker/steel_shut"))
wheel.tube([(.255 * cos(TAU * i / 32), .255 * sin(TAU * i / 32), .02) for i in range(33)], .019, "enamel", seg=10, _smooth=True, colour=worn(ORANGE, 9, .75, 1.1, 1))
for i in range(5):
    a = TAU * i / 5 + .3
    wheel.tube([(.045 * cos(a), .045 * sin(a), .012), (.15 * cos(a), .15 * sin(a), .026), (.250 * cos(a), .250 * sin(a), .02)], [.017, .013, .014], "enamel", seg=8, colour=worn(ORANGE, 9, .75, 1.1, 2))
wheel.lathe([(.034, -.085), (.034, -.012), (.058, -.008), (.060, .020), (.050, .032), (.026, .034), (.024, .050), (.018, .054), (0, .054)], (0, 0, 0), "bare_metal", 24, (90, 0, 0), caps=False)

# -- the long window ----------------------------------------------------------------------------------------------------------------------------
wx, wz, wyaw = along(HOME[3], HOME[4], (WIN[0] + WIN[1]) / 2)
win_m = place((wx, 0, wz), (0, wyaw + 180, 0))             # z out over the garage, x to the right of whoever looks out
Wn = lambda x, y, z: win_m @ V(x, y, z)
HWIN, LOWY, TOPY = (WIN[1] - WIN[0]) / 2, WIN[2], WIN[3]
BASE, HEAD = .30, .98                                    # how far out the glass stands, below and above
frames = r.part("window_frames", solid=True, smooth_angle=40)
tone_win = worn("#47524c", 2.0, .8, 1.12, 6)
# A steel box that goes through the wall and hangs out over the garage: sill, head and two cheeks.
sill_ = [(-.05, LOWY + .012), (-.05, LOWY - .05), (0, LOWY - .05), (BASE + .10, LOWY - .05), (BASE + .10, LOWY + .012)]
for (z0, y0, z1, y1, out) in ((-.03, LOWY + .006, BASE + .09, LOWY + .006, -1), (-.03, TOPY - .006, HEAD + .09, TOPY - .006, 1)):
    q = [Wn(-HWIN - .05, y0, z0), Wn(HWIN + .05, y0, z0), Wn(HWIN + .05, y1, z1), Wn(-HWIN - .05, y1, z1)]
    plate(frames, q, .055, "enamel", .008, colour=tone_win, out=(0, -out, 0))
for s in (-1, 1):
    HI = HWIN - .006                             # clear of the concrete behind it
    q = [Wn(s * HI, LOWY - .04, -.03), Wn(s * HI, LOWY - .04, BASE + .09), Wn(s * HI, TOPY + .04, HEAD + .09), Wn(s * HI, TOPY + .04, -.03)]
    plate(frames, q, .055, "enamel", .008, colour=tone_win, out=win_m.to_3x3() @ V(-s, 0, 0))
# A flat frame over the edge of the concrete on both sides of the wall.
for z, turn, thick in ((-.034, 1, .03), (.585, -1, .03)):
    fm = win_m @ Matrix.Translation((0, (LOWY + TOPY) / 2, z)) @ (Matrix.Rotation(math.pi, 4, "Y") if turn > 0 else Matrix())
    ring_plate(frames, corners(2 * HWIN + .30, TOPY - LOWY + .30, .03, 1), corners(2 * HWIN + (.0 if turn > 0 else .09), TOPY - LOWY + (.0 if turn > 0 else .09), .004, 1), fm, thick, "enamel", .006, colour=tone_win)
    nn = fm.to_3x3() @ V(0, 0, 1)
    for i in range(8):
        x = -HWIN + (i + .5) * 2 * HWIN / 8
        for y in (LOWY - .105, TOPY + .105):
            bolt(frames, fm @ V(x, y - (LOWY + TOPY) / 2, 0), nn, .015, washer=False)
lean = (V(0, TOPY, HEAD) - V(0, LOWY, BASE)).normalized()
gn = win_m.to_3x3() @ V(0, -lean.z, lean.y)                    # out of the glass, over the garage and a little down
tall = (V(0, TOPY, HEAD) - V(0, LOWY, BASE)).length
glass_m = Matrix.Translation(Wn(0, LOWY, BASE)) @ about((0, 0, 0), gn, win_m.to_3x3() @ lean)      # y up the glass
Gl = lambda x, y, z=0.0: glass_m @ V(x, y, z)
PANES = 4
wide = 2 * HWIN / PANES
bar = [(-.055, -.050), (.055, -.050), (.055, .030), (.040, .050), (-.040, .050), (-.055, .030)]
for i in range(PANES + 1):
    x = -HWIN + wide * i + (.045 if i == 0 else -.045 if i == PANES else 0)
    frames.loft([[tuple(Gl(x + a, y, c)) for a, c in bar] for y in (-.03, tall + .03)], "enamel", soft=False, colour=tone_win)
    for y in (.09, .60, 1.12, 1.66):
        if y < tall - .05:
            bolt(frames, Gl(x, y, -.050), -gn, .014, washer=False)
for y in (.045, tall - .045):
    frames.loft([[tuple(Gl(x, y + a, c * .9)) for a, c in bar] for x in (-HWIN - .02, HWIN + .02)], "enamel", soft=False, colour=tone_win)
for i in range(PANES):                                       # rubber round each pane
    x0, x1 = -HWIN + wide * i + .055, -HWIN + wide * (i + 1) - .055
    x0, x1 = (x0 + .045 if i == 0 else x0), (x1 - .045 if i == PANES - 1 else x1)
    ring = [Gl(x0 + .006, .106), Gl(x1 - .006, .106), Gl(x1 - .006, tall - .106), Gl(x0 + .006, tall - .106)]
    frames.tube([*ring, ring[0]], .015, "tyre", seg=6, colour=grey(.3))
    breaks = i in (1, 2)
    name = "window_glass"
    m = glass_m @ Matrix.Translation(((x0 + x1) / 2, tall / 2, 0))
    w, h = x1 - x0 - .006, tall - .206
    e = turn_of(m)
    words = dict(shatter=dict(of="glass", cracked=f"glass_cracked_{i}", broken=f"glass_broken_{i}", count=70, mends=600)) if breaks else {}
    if not breaks:
        frames.box((w, h, .024), tuple(m.translation), "thick_glass", e, bevel=0)
        continue
    g = r.part(f"window_glass_{i}", tuple(m.translation), e, turned=True, loose=True, **words)
    g.box((w, h, .024), (0, 0, 0), "thick_glass", bevel=0)
    if breaks:
        c = spare(f"glass_cracked_{i}", tuple(m.translation), e)
        c.box((w, h, .020), (0, 0, 0), "thick_glass", bevel=0)
        for s in (-1, 1):
            c.card(w, h, (0, 0, s * .0135), "thick_glass_cracked", (0, 0 if s > 0 else 180, 0), uv_box=(0, 0, 1, 1) if i == 1 else (1, 1, 0, 0))
        k = spare(f"glass_broken_{i}", tuple(m.translation), e, smooth_angle=20)
        n = 26                                              # teeth that stayed in the rubber
        rim = []
        for j in range(n):
            t = (j + rng.uniform(-.25, .25)) / n * 2 * (w + h)
            a = (-w / 2 + t, -h / 2) if t < w else (w / 2, -h / 2 + t - w) if t < w + h else (w / 2 - (t - w - h), h / 2) if t < 2 * w + h else (-w / 2, h / 2 - (t - 2 * w - h))
            rim.append(V(clamp(a[0], -w / 2, w / 2), clamp(a[1], -h / 2, h / 2), 0))
        for j in range(n):
            a, b = rim[j], rim[(j + 1) % n]
            tip = (a + b) / 2 * (1 - rng.uniform(.10, .42)) + V(rng.uniform(-.03, .03), rng.uniform(-.03, .03), 0)
            if abs(a.x - b.x) > .01 and abs(a.y - b.y) > .01:
                continue
            k.mesh([tuple(q + V(0, 0, z)) for z in (-.011, .011) for q in (a, b, tip)], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "thick_glass")
