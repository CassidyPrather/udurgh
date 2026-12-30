"""What stands in the middle of the commons for New Year: a pedestal with three clocks, the year turning on top of it,
and round a pole that hangs from the ring round the eye of the dome three rails, each for a ball to come down: one for every
midnight that the people here keep. A ball hangs over the clock that counts for it.

Here is what keeps still. The clocks' figures, the drop and the fireworks are put on top of it in Unity, by
CommonsNewYear.cs, which also gives these materials their reflections. Heights are from the piece's own foot."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
from kit import Room

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

lerp = lambda a, b, f: a + (b - a) * f
r = Room("NewYear2027", seed=27)
r.rig["dressing"] = True
BRASS = r.mat("ny_brass", "#e6bd72", gloss=.66, metal=.95)
ENAMEL = r.mat("ny_enamel", "#1b303d", gloss=.35, metal=.05, glow="#0a1820", power=.82)
STONE = r.mat("ny_stone", "#c4ad8b", tex="terrazzo", tile=1.1, gloss=.28, relief=False)
INLAY = r.mat("ny_inlay", "#e5bf80", gloss=.25, glow="#b8884e", power=.82)
JADE = r.mat("ny_jade", "#66c9ae", gloss=.67, glow="#48a496", power=.82)
GLASS = r.mat("ny_glass", "#1d5870", gloss=.96, metal=.42, glow="#04141c")
GOLD = r.mat("ny_gold", "#c9ab50", gloss=.7, metal=.68, glow="#3b290a")
WIRE = r.mat("ny_wire", "#2a2119", gloss=.45, metal=.6)
WARM = r.mat("ny_fairy_warm", "#ffe2ae", gloss=.2, glow="#ffdca0")
COOL = r.mat("ny_fairy_jade", "#9be8d0", gloss=.2, glow="#8fe6cb")
BALL = r.mat("ny_ball", "#e9d3a6", gloss=.8, metal=.85, glow="#5e4c30")
ROSE = r.mat("ny_rose", "#e0705f", gloss=.67, glow="#b04a3c", power=.82)


def out(angle, away, up=0.0):
    """A place this far from the pole, this many degrees round it."""
    a = math.radians(angle)
    return math.sin(a) * away, up, math.cos(a) * away


def pairs(*xy):
    return list(zip(xy[::2], xy[1::2]))


def facing(faces, pts, way):
    """The same faces, all turned to look the way that way(middle) says."""
    turned = []
    for f in faces:
        q = [Vector(pts[i]) for i in f]
        n = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        turned.append(tuple(f) if n.dot(way(sum(q, Vector()) / len(q))) >= 0 else tuple(f)[::-1])
    return turned


def frame(angle, up=0.0):
    """Where a reader who looks at the pole from this many degrees round it has right, up and towards them."""
    a = math.radians(angle)
    return Matrix.Translation((0, up, 0)) @ Matrix(((-math.cos(a), 0, math.sin(a)), (0, 1, 0), (math.sin(a), 0, math.cos(a)))).to_4x4()


def lay(part, points, faces, mat, m, **more):
    """A shape drawn as its reader sees it (right, up, towards them), whose faces look at them when they go anticlockwise."""
    if m.to_3x3().determinant() < 0:
        faces = [tuple(f)[::-1] for f in faces]
    part.mesh([tuple(m @ Vector(p)) for p in points], faces, mat, closed=False, **more)


def ribbon(part, path, closed, section, mat, m, short=0, cap=False, **more):
    """An open section of (across, up) drawn along a flat line of (x, y), and mitred where that bends. short: how far before
    the ends of the line it stops."""
    if short and not closed:
        a, b, c, d = (Vector(path[i]) for i in (0, 1, -2, -1))
        path = [a + (b - a).normalized() * short, *path[1:-1], d + (c - d).normalized() * short]
    n, k = len(path), len(section)
    points, faces = [], []
    for i, here in enumerate(Vector(p) for p in path):
        before = Vector(path[i - 1]) if i or closed else 2 * here - Vector(path[1])
        after = Vector(path[(i + 1) % n]) if i + 1 < n or closed else 2 * here - Vector(path[i - 1])
        came, goes = (here - before).normalized(), (after - here).normalized()
        left = Vector((-goes.y, goes.x))
        miter = (Vector((-came.y, came.x)) + left).normalized()
        miter /= max(.54, miter.dot(left))
        points += [(here.x + miter.x * x, here.y + miter.y * x, y) for x, y in section]
    for i in range(n if closed else n - 1):
        a, b = i * k, (i + 1) % n * k
        faces += [(a + j, b + j, b + j + 1, a + j + 1) for j in range(k - 1)]
    if cap and not closed:
        faces += [tuple(range(k)), tuple(range((n - 1) * k, n * k))[::-1]]
    lay(part, points, faces, mat, m, **more)


def ring(part, profile, mat, seg=72, **more):
    """Something turned, and open where it goes on under the next."""
    part.lathe(profile, mat=mat, seg=seg, caps=False, **more)


def star(part, r0, r1, up, n, ray, ground, seg=4):
    """A sun, laid flat: n rays that start side by side and come to a point, let into what is between them."""
    for i in range(n):
        at = lambda k, r: out(360 * (i + k / seg) / n, r, up)
        tip = at(seg / 2, r1)
        for shape, mat in (([at(k, r0) for k in range(seg + 1)] + [tip], ray), ([at(0, r0), tip, *(at(k, r1) for k in range(seg // 2 - 1, -1, -1))], ground),
                           ([at(seg, r0), *(at(k, r1) for k in range(seg, seg // 2 - 1, -1))], ground)):
            part.mesh(shape, facing([tuple(range(len(shape)))], shape, lambda c: Vector((0, 1, 0))), mat, closed=False)


def cut(poly, o, n):
    """What is left of a flat outline on the side of a line that n points to."""
    kept = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = (p - o).dot(n), (q - o).dot(n)
        if a >= 0:
            kept.append(p)
        if (a < 0) != (b < 0):
            kept.append(p.lerp(q, a / (a - b)))
    return kept


SKIES = set()  # the faces of those, which shade() leaves as they are: so few corners would show in the light
place_of = lambda f: tuple(round(x, 3) for x in f.calc_center_median())


def dawn(part, outline, middle, rays, z, m, dim=.62):
    """An enamel field with a sun in it that is only a little darker than the rest: the figures in front are to be read."""
    c = Vector(middle)
    for k in range(rays):
        poly = [Vector(p) for p in outline]
        for a, way in ((math.pi * k / rays, 1), (math.pi * (k + 1) / rays, -1)):
            poly = cut(poly, c, Vector((-math.sin(a), math.cos(a))) * way) if len(poly) > 2 else poly
        if len(poly) > 2:
            before = len(part.bm.faces)
            lay(part, [(p.x, p.y, z) for p in poly], [tuple(range(len(poly)))], ENAMEL, m, colour=(1, 1, 1) if k % 2 else (dim, dim, dim))
            SKIES.update(place_of(f) for f in list(part.bm.faces)[before:])


def bulb(part, at, rot, tint, big=1.0, seg=12):
    """A lamp in its socket."""
    part.lathe([(r * big, y * big) for r, y in ((.032, -.004), (.024, .018))], at, BRASS, seg, rot, caps=False)
    part.lathe([(r * big, y * big) for r, y in ((.021, .016), (.035, .042), (.030, .066), (0, .080))], at, tint, seg, rot, caps=False)


# -- the pedestal ------------------------------------------------------------------------------------------
stand = r.part("pedestal", loose=True)
# The floor it stands on: a sun of enamel in the stone, and round it a track for the lamps.
stand.mesh([out(-5 * i, 2.262, .002) for i in range(72)], facing([tuple(range(72))], [out(-5 * i, 2.262, .002) for i in range(72)], lambda c: Vector((0, -1, 0))), STONE, closed=False)
ring(stand, pairs(2.27, 0, 2.27, .020, 2.225, .030), BRASS)
ring(stand, pairs(2.225, .030, 2.118, .030), STONE)
ring(stand, pairs(2.118, .030, 2.100, .035, 2.082, .030), BRASS)
ring(stand, pairs(2.082, .030, 1.988, .030), ENAMEL)
ring(stand, pairs(1.988, .030, 1.970, .035, 1.955, .030), BRASS)
star(stand, 1.32, 1.955, .030, 18, ENAMEL, STONE)
for i in range(18):  # one at the point of every ray
    tint, at = JADE if i % 3 == 0 else INLAY, out(20 * i + 10, 2.035)
    stand.lathe(pairs(.041, .028, .029, .038), at, BRASS, 8, caps=False)
    stand.lathe(pairs(.029, .036, 0, .044), at, tint, 8, caps=False)
# Two steps of stone, a cushion of glass between two brass mouldings, and the drum.
ring(stand, pairs(1.33, .020, 1.33, .088, 1.316, .101, 1.292, .104, 1.292, .168, 1.278, .182, 1.22, .186), STONE, 60)
ring(stand, pairs(1.243, .182, 1.250, .196, 1.246, .214, 1.19, .226, 1.165, .240, 1.13, .244), BRASS, 60)
ring(stand, pairs(1.132, .240, 1.155, .268, 1.164, .318, 1.153, .368, 1.12, .392, 1.05, .396), GLASS, 54)
ring(stand, pairs(1.075, .390, 1.075, .408, 1.050, .422, 1.018, .424, 1.018, .454, .995, .468, .76, .500), BRASS, 54)
ring(stand, pairs(.785, .488, .775, .58, .765, .66, .765, 2.10), GLASS, 48)
for i in range(12):  # ribs up the drum, on feet; those between the clocks go on to the crown
    m, tall = frame(30 * i), i % 4 == 2
    top = 2.09 if tall else 1.190
    rows = [(.500, .052, .125), (.560, .052, .105), (.578, .034, .070), (top - .10, .026, .046), (top - .08, .044, .062), (top, .050, .070)]
    if tall:
        rows[3:3] = [(1.02, .029, .050), (1.05, .046, .064), (1.10, .046, .064), (1.12, .029, .050)]
    points = [(x * half, y, .758 + z * deep) for y, half, deep in rows for x, z in ((1, 0), (.55, 1), (-.55, 1), (-1, 0))]
    lay(stand, points, [(4 * j + k, 4 * j + 4 + k, 4 * j + 5 + k, 4 * j + 1 + k) for j in range(len(rows) - 1) for k in range(3)], BRASS, m)

# Three clocks. What is written on them is put 0.982 m from the pole, and the enamel stays where it was behind it.
FACE = .9655
for i in range(3):
    m = frame(120 * i, 1.61)
    # From the drum outwards it steps, like a tower lying down; then a moulding, that rises to a lip and falls to the enamel.
    steps = [(.620, .385, .42), (.715, .398, .50), (.715, .398, .59), (.765, .414, .63), (.765, .414, .73), (.812, .434, .765),
             (.830, .442, .765), (.845, .455, .782), (.845, .455, .885), (.834, .444, .902), (.820, .430, .902), (.808, .418, .958), (.796, .406, .984), (.782, .392, .984), (.770, .380, FACE)]
    points = [(x * a, y * b, z) for a, b, z in steps for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    sides = lambda j0, j1: [(4 * j + k, 4 * j + (k + 1) % 4, 4 * j + 4 + (k + 1) % 4, 4 * j + 4 + k) for j in range(j0, j1) for k in range(4)]
    lay(stand, points, sides(0, 6), ENAMEL, m)
    lay(stand, points, sides(6, len(steps) - 1), BRASS, m)
    dawn(stand, pairs(-.770, -.380, .770, -.380, .770, .380, -.770, .380), (0, -.381), 13, FACE, m)
    # A line round it that steps back at the corners, and one over the last words.
    a, b, s = .738, .356, .046
    corner = pairs(a, b - 2 * s, a - s, b - 2 * s, a - s, b - s, a - 2 * s, b - s, a - 2 * s, b)
    line = corner + [(-x, y) for x, y in corner[::-1]] + [(-x, -y) for x, y in corner] + [(x, -y) for x, y in corner[::-1]]
    thin = pairs(-.0085, -.002, -.0045, .006, .0045, .006, .0085, -.002)
    ribbon(stand, line, True, thin, INLAY, m @ Matrix.Translation((0, 0, FACE)))
    ribbon(stand, pairs(-.60, -.225, .60, -.225), False, thin, INLAY, m @ Matrix.Translation((0, 0, FACE)), cap=True)
    shelf = [(.43, .888, -.446), (.43, .900, -.456), (.43, .900, -.490), (.415, .888, -.500), (.285, .866, -.500), (.285, .866, -.550), (.270, .854, -.560), (.140, .832, -.560), (.140, .832, -.618), (.110, .805, -.632), (.06, .74, -.640)]
    points = [(x, y, z) for half, deep, y in shelf for x, z in ((half, .60), (half, deep), (-half, deep), (-half, .60))]  # what it stands on
    lay(stand, points, [(4 * j + k, 4 * j + k + 1, 4 * j + k + 5, 4 * j + k + 4)[::-1] for j in range(len(shelf) - 1) for k in range(3)], BRASS, m)

# The crown: a cornice, a band of glass with the lamps on it, and on top a sun for those who look down from the galleries.
ring(stand, pairs(.76, 2.072, .97, 2.074, 1.00, 2.088, 1.05, 2.092, 1.090, 2.111, 1.120, 2.114, 1.120, 2.140, .97, 2.148), BRASS, 60)
ring(stand, pairs(.980, 2.144, .988, 2.200, .980, 2.262, .94, 2.280), GLASS, 60)
ring(stand, pairs(.945, 2.276, .945, 2.294, .920, 2.303, .888, 2.293), BRASS, 60)
star(stand, .53, .888, 2.294, 18, INLAY, ENAMEL)
ring(stand, pairs(.548, 2.288, .548, 2.326, .496, 2.338, .496, 2.394, .480, 2.408, .02, 2.410), BRASS, 40)
for i in range(24):
    bulb(stand, out(15 * i, .984, 2.206), (68, 15 * i, 0), JADE if i % 4 in (0, 3) else INLAY)

# -- the year, which turns ---------------------------------------------------------------------------------
# Four enamels in brass frames, with the figures on both sides, so that it can be read from wherever one stands.
year = r.part("year", (0, 3.03, 0), loose=True)
ring(year, pairs(.02, -.614, .455, -.614, .466, -.606, .462, -.594, .40, -.588), BRASS, 36)
corner = lambda w, d: pairs(-w, -d + .05, -w + .05, -d, w - .05, -d, w, -d + .05, w, d - .05, w - .05, d, -w + .05, d, -w, d - .05)
for mat, rows in ((ENAMEL, ((1.440, .105, -.592), (1.440, .105, -.566))), (BRASS, ((1.440, .105, -.567), (1.505, .150, -.558), (1.525, .160, -.548), (1.525, .160, -.530), (1.512, .150, -.520), (1.470, .118, -.518)))):
    year.loft([[(x, y, z) for x, z in corner(w, d)] for w, d, y in rows], mat, soft=False)
TILE_W, TILE_LO, TILE_HI, TILE_Z, APART = .343, -.522, .590, .082, .78


def tile(inset, chop=.085):
    a, lo, hi, c = TILE_W - inset, TILE_LO + inset, TILE_HI - inset, chop - inset * .41
    return pairs(-a + c, lo, a - c, lo, a, lo + c, a, hi - c, a - c, hi, -a + c, hi, -a, hi - c, -a, lo + c)


small = .885
fit = lambda *xy: [(x * small, (y - .03) * small + .034) for x, y in pairs(*xy)]
TWO = fit(-.26, .31, -.235, .425, -.13, .515, .065, .515, .205, .46, .26, .335, .23, .215, .13, .085, -.185, -.27, -.255, -.45, .26, -.45)
ZERO = fit(-.165, .515, .165, .515, .265, .385, .265, -.32, .165, -.45, -.165, -.45, -.265, -.32, -.265, .385)
SEVEN = fit(-.27, .515, .26, .515, .11, .22, -.125, -.50)
# A letter as sign makers make it: a brass trough with a tube of light along the bottom.
W, H, LIP, DEEP = .074, .058, .024, .018
OUTER = pairs(-W, 0, -W, H - .010, -W + .010, H, -W + LIP, H, -W + LIP + .004, H - DEEP)
INNER = [(-x, y) for x, y in OUTER[::-1]]
TUBE = pairs(-.017, -.003, -.013, .011, 0, .017, .013, .011, .017, -.003)  # let into the trough, so that no two faces share a plane
for i in range(4):
    x = (i - 1.5) * APART
    lips = [(0, -.092), (.010, -.102), (.026, -.102), (.036, -TILE_Z)]
    rows = [(inset, z) for inset, z in lips[::-1]] + [(inset, -z) for inset, z in lips]
    points = [(x + a, b, z) for inset, z in rows for a, b in tile(inset)]
    year.mesh(points, [(8 * j + k, 8 * j + (k + 1) % 8, 8 * j + 8 + (k + 1) % 8, 8 * j + 8 + k) for j in range(len(rows) - 1) for k in range(8)], BRASS, closed=False)
for side in (0, 180):
    front = frame(side)
    for i, figure in enumerate((TWO, ZERO, TWO, SEVEN)):
        m = front @ Matrix.Translation(((i - 1.5) * APART, 0, TILE_Z))
        dawn(year, tile(.036), (0, TILE_LO + .035), 9, 0, m)
        for section in (OUTER, INNER):
            ribbon(year, figure, i == 1, section, BRASS, m)
        ribbon(year, figure, i == 1, pairs(-W + LIP + .004, H - DEEP, W - LIP - .004, H - DEEP), ENAMEL, m)
        ribbon(year, figure, i == 1, TUBE, INLAY, m @ Matrix.Translation((0, 0, H - DEEP)), short=.026, cap=True)
        if i != 1:  # the ends of the trough
            for flip in (1, -1):
                path = figure[::flip]
                a, b = Vector(path[0]), Vector(path[1])
                along = (b - a).normalized()
                left = Vector((-along.y, along.x))
                spot = lambda d, u, v: (*(a + along * d + left * u), v)
                w = W - LIP
                for shape, way in (([spot(0, u, v) for u, v in (*OUTER[:3], *INNER[2:])], (*-along, 0)), ([spot(.010, u, v) for u, v in ((-w, H - DEEP), (-w, H), (w, H), (w, H - DEEP))], (*along, 0)),
                                   ([spot(d, u, H) for d, u in ((0, -w), (0, w), (.010, w), (.010, -w))], (0, 0, 1))):
                    lay(year, shape, facing([tuple(range(len(shape)))], shape, lambda c: Vector(way)), BRASS, m)
    # The rabbit from the arcade's sign in Commons.py looks out of the nought.
    m = front @ Matrix.Translation((-.5 * APART, -.075, TILE_Z))

    def swell(at, wide, tall, rise, mat, seg, tilt=0.0, base=0.0):
        """Something beaten up out of the flat."""
        rows, c, s = ((1, 0), (.90, .52), (.62, .84)), math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        points = []
        for q, up in rows:
            for k in range(seg):
                u, v = math.cos(math.tau * k / seg) * wide * q, math.sin(math.tau * k / seg) * tall * q
                points.append((at[0] + u * c - v * s, at[1] + u * s + v * c, base + up * rise))
        points.append((*at, base + rise))
        faces = [(j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k) for j in range(2) for k in range(seg)]
        lay(year, points, faces + [(2 * seg + k, 2 * seg + (k + 1) % seg, 3 * seg) for k in range(seg)], mat, m, _round=True)
    for s in (-1, 1):
        swell((s * .054, .170), .036, .120, .020, INLAY, 12, -s * 9)
        swell((s * .055, .172), .015, .082, .006, BRASS, 8, -s * 9, .0185)
        swell((s * .052, -.012), .0115, .015, .007, ENAMEL, 8, 0, .0335)
    swell((0, -.030), .134, .108, .040, INLAY, 18)
    for s in (-1, 1):
        ribbon(year, pairs(-.017, -.058 + s * .013, .017, -.058 - s * .013), False, pairs(-.0045, 0, 0, .004, .0045, 0), ENAMEL, m @ Matrix.Translation((0, 0, .0375 + .0006 * s)))

# -- the pole, and the crown that carries it ---------------------------------------------------------------
POLE = .026
EYE, EYE_UP = 1.045, 21.735  # the brass ring round the eye of the dome. Its ribs are 15 degrees apart, so eight arms meet ribs.
pole = r.part("drop_pole", loose=True)
pole.cyl(POLE, 18.18, (0, 2.42, 0), GOLD, seg=12)
# A cup over the year, for it to turn under and the drop to end on.
pole.lathe(pairs(POLE, 3.64, .040, 3.655, .052, 3.685, .115, 3.712, .140, 3.728, .140, 3.742, .118, 3.752, .075, 3.756, .058, 3.785, .040, 3.792, POLE, 3.808),
           mat=GOLD, seg=20, caps=False)
pole.lathe(pairs(POLE, 19.86, .062, 19.95, .034, 20.06, .034, 20.14, .095, 20.20, .08, 20.26), mat=GOLD, seg=16)
# The shade and its bulbs are of the pedestal's stuff and go with it, so the pole is one thing to draw.
stand.lathe(pairs(.075, 20.25, .19, 20.32, .285, 20.44, .335, 20.595), mat=GLASS, seg=20, caps=False)
# A spear that stops short of the pane.
pole.lathe(pairs(.335, 20.585, .362, 20.60, .362, 20.625, .335, 20.64), mat=GOLD, seg=28)
pole.lathe(pairs(.33, 20.638, .13, 20.70, .10, 20.80, .06, 20.88, .075, 20.93, .045, 20.98, .03, 21.12, .042, 21.16, .002, 21.44), mat=GOLD, seg=14, caps=False)

# Three rails for the balls, each over the middle of a clock. They stand in cups on arms from the pole, and lean on it above.
RAIL, RAIL_LO, RAIL_HI = .66, 3.86, 13.12
for i in range(3):
    at = lambda away, up, a=120 * i: out(a, away, up)
    pole.cyl(.017, RAIL_HI - RAIL_LO, at(RAIL, RAIL_LO), GOLD, seg=8)
    for up, way in ((RAIL_LO, 1), (RAIL_HI, -1)):
        bend = [(.03, up - .10 * way), (.16, up - .115 * way), (.34, up - .095 * way), (.52, up - .055 * way), (RAIL - .01, up + .004 * way)]
        pole.tube([at(*p) for p in bend], [.026, .021, .018, .017, .016], GOLD, seg=8, _smooth=True)
        cup = pairs(.002, -.052, .020, -.040, .030, -.018, .058, -.004, .066, .010, .058, .020, .030, .026, .017, .046)
        pole.lathe([(q, y * way) for q, y in cup][::way], at(RAIL, up), GOLD, seg=16, caps=False)
pole.lathe(pairs(POLE, RAIL_HI + .02, .046, RAIL_HI + .045, .062, RAIL_HI + .09, .046, RAIL_HI + .14, POLE, RAIL_HI + .16), mat=GOLD, seg=16, caps=False)


def smooth(points, each=4):
    line = []
    for i in range(len(points) - 1):
        a, b, c, d = (Vector(points[k]) for k in (max(i - 1, 0), i, i + 1, min(i + 2, len(points) - 1)))
        for t in (step / each for step in range(each)):
            line.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return line + [Vector(points[-1])]


# Nobody comes nearer to it than ten metres.
ARM = smooth(pairs(.09, 20.78, .30, 20.86, .58, 20.92, .84, 21.12, 1.0, 21.42, EYE, EYE_UP), 2)
SCROLL = [(.60 + lerp(.155, .03, t) * math.cos(a), 20.79 + lerp(.155, .03, t) * math.sin(a))
          for t, a in ((i / 9, math.radians(lerp(65, -340, i / 9))) for i in range(10))]
for i in range(8):
    for line, thick, thin, seg in ((ARM, .030, .036, 4), (SCROLL, .021, .012, 4)):
        pole.tube([out(45 * i, *p) for p in line], [lerp(thick, thin, k / (len(line) - 1)) for k in range(len(line))], GOLD, seg=seg, _smooth=True)
    pole.lathe(pairs(.002, -.05, .058, -.01, .045, .055), out(45 * i, EYE, EYE_UP), GOLD, seg=7)
    stand.lathe(pairs(0, -.062, .040, -.015, .012, .045), out(45 * i, .36, 20.565), INLAY, seg=7)
pole.tube([out(15 * i, EYE, EYE_UP) for i in range(24)] + [out(0, EYE, EYE_UP)], .024, GOLD, seg=5)

# -- fairy lights down from the galleries ------------------------------------------------------------------
fairy = r.part("fairy_lights", loose=True, smooth_angle=120)
strings = 0
for corner_ in range(4):
    turn = 45 + 90 * corner_
    # How far the gallery's posts are from the middle, where the strings leave them, how much they hang, and where along it.
    for away, height, sag, places in ((7.88, 5.5, .6, (-2.05, 2.05)), (6.75, 10, 1.5, (-4.115, 0, 4.115))):
        for along in places:
            top = Vector(out(turn, away, height)) + along * Vector(out(turn + 90, 1))
            way = Vector((top.x, 0, top.z)).normalized()
            foot = way * 1.13 + Vector((0, 2.17, 0))
            line = [top.lerp(foot, t) - Vector((0, 4 * sag * t * (1 - t), 0)) for t in (i / 10 for i in range(11))]
            fairy.tube(line, .007, WIRE, seg=3, caps=False, _smooth=True)
            stand.box((.06, .09, .06), tuple(top), BRASS, (0, turn, 0), bevel=0)
            stand.tube([way * 1.100 + Vector((0, 2.140, 0)), way * 1.133 + Vector((0, 2.180, 0))], .010, BRASS, seg=4)  # a cleat for the other end
            light, following, gone, long = strings, .3, 0, sum((b - a).length for a, b in zip(line, line[1:]))
            strings += 1
            for a, b in zip(line, line[1:]):
                step = (b - a).length
                while following <= gone + step:
                    at = a.lerp(b, (following - gone) / step)
                    if min(following, long - following) < .70:  # near enough to somebody's nose to see that it has a socket
                        fairy.lathe(pairs(.0135, -.020, .0115, .009), tuple(at), WIRE, 5, caps=False)
                        shape, sides_ = pairs(0, -.069, .021, -.060, .0255, -.043, .0115, -.008), 9
                    else:
                        shape, sides_ = pairs(0, -.066, .0265, -.043, 0, .002), 4
                    fairy.lathe(shape, tuple(at), COOL if light % 5 == 4 else WARM, sides_, caps=False)
                    light += 1
                    following += .45
                gone += step

# -- the balls ---------------------------------------------------------------------------------------------
# CommonsNewYear.cs moves these. Each is made as the one in New York is: a geodesic frame, and in every triangle of it a crystal
# that is cut to a star. What colour it has the clock under it has too.
R = .47


def drop(name, turn, stars_in, round_them, rest):
    """A ball at the top of its rail. The crystals round the twelve corners of the frame are of other stuff than the rest."""
    ball = r.part(name, out(turn, RAIL, 12.3), loose=True, smooth_angle=4)
    geo = bmesh.new()
    bmesh.ops.create_icosphere(geo, subdivisions=3, radius=1)
    geo.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    stars = [v.co.copy() for v in geo.verts if len(v.link_edges) == 5]
    gems = {m: ([], []) for m in (stars_in, round_them, rest)}
    net = [], []
    for f in geo.faces:
        c = [v.co.normalized() for v in f.verts]
        middle = sum(c, Vector()).normalized()
        near = min((middle - s).length for s in stars)
        kind = stars_in if near < .22 else round_them if near < .40 else rest
        if (middle.cross(Vector((0, 1, 0)))).length * R < .107:
            kind = None                                   # behind the collars
        k = len(net[0])
        net[0].extend(q * (R - .021) for q in c)
        net[1].append((k, k + 1, k + 2))
        if kind is None:
            continue
        points, faces = gems[kind]
        k = len(points)
        points += [middle * (R - .021) + (q - middle) * R * .90 for q in c] + [middle * (R - .009) + (q - middle) * R * .66 for q in c] + [middle * (R + .004)]
        faces += [(k + a, k + b, k + 3 + b, k + 3 + a) for a, b in ((0, 1), (1, 2), (2, 0))] + [(k + 3 + a, k + 3 + b, k + 6) for a, b in ((0, 1), (1, 2), (2, 0))]
    geo.free()
    for mat, (points, faces) in ((GOLD, net), *gems.items()):
        if faces:
            ball.mesh(points, facing(faces, points, lambda c: c), mat, closed=False)
    for end in (0, 180):                                  # what it slides on the rail with
        ball.lathe([(q * .855, y * .855) for q, y in pairs(.150, .498, .150, .522, .130, .536, .085, .542, .070, .560, .050, .578, .0199, .580)], (0, 0, 0), GOLD, 12, (end, 0, 0), caps=False)


drop("ball_eastern", 0, INLAY, GLASS, BALL)
drop("ball_central", 120, INLAY, BALL, JADE)
drop("ball_pacific", 240, INLAY, BALL, ROSE)

# -- four curved benches, as they stand round Winter's tree --------------------------------------------------
IN, OUT = 3.07, 3.56
bent = lambda q: (math.atan2(q.x, q.z) * 3.3, math.hypot(q.x, q.z) + q.y)  # so that wood and cloth run along it


def panel(part, where, wide, tall, across, mats):
    """A fielded panel on whatever where(x, y, lift) says it lies on: a moulding round it, a groove, and a slope up to the flat."""
    n = across * 2 + 2
    edge = [(2 * k / across - 1, -1) for k in range(across)] + [(1, -1)] + [(1 - 2 * k / across, 1) for k in range(across)] + [(-1, 1)]
    rows = ((0, -.003), (.009, .016), (.021, .0075), (.052, .0135))
    points = [Vector(where(x * (wide / 2 - d), y * (tall / 2 - d), up)) for d, up in rows for x, y in edge]
    away = lambda c: c - behind
    behind = Vector(where(0, 0, -.6))
    part.mesh(points, facing([(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(2) for k in range(n)], points, away), mats[0], closed=False)
    s = 3 * n
    part.mesh(points, facing([(2 * n + k, 2 * n + (k + 1) % n, s + (k + 1) % n, s + k) for k in range(n)] +
                             [(s + k, s + k + 1, s + 2 * across - k, s + 2 * across + 1 - k) for k in range(across)], points, away), mats[1], closed=False)


for i in range(4):
    c = math.radians(45 + 90 * i)
    b = r.part("bench", solid=True)

    def around(half, nu, shape, mat, bench=b, ends=True):
        """A section, (out, up) going round it, swept along the bench."""
        m = len(shape)
        ang = lambda u: c + half * (2 * u - 1)
        bench.sheet(lambda u, v: (math.sin(ang(u)) * shape[round(v * m) % m][0], shape[round(v * m) % m][1], math.cos(ang(u)) * shape[round(v * m) % m][0]), nu, m, mat, uv_all=bent)
        if ends:
            for e in (0, 1):
                o = bmesh.new()
                vs = [o.verts.new((math.sin(ang(e)) * x, y, math.cos(ang(e)) * x)) for x, y in (shape if e else shape[::-1])]
                o.faces.new(vs)
                bench._take(o, mat, Matrix())
    around(.505, 10, [(IN + .08, 0), (IN + .08, .06), (OUT - .08, .06), (OUT - .08, 0)][::1], "ink")
    around(.525, 10, [(IN + .045, .055), (IN + .045, .355), (OUT - .045, .355), (OUT - .045, .055)], "verdigris")
    for y in (.085, .315):
        around(.529, 10, [(OUT - .050, y - .012), (OUT - .050, y + .012), (OUT - .037, y + .009), (OUT - .037, y - .009)], "brass")
    # Fielded panels, as on a proper settle, bent with it; and one on each end.
    for j in range(5):
        a = c + .505 * (2 * (j + .5) / 5 - 1)
        for rad, s, wide in ((OUT - .045, 1, .58), (IN + .045, -1, .50)):
            panel(b, lambda x, y, up: (math.sin(a + x / rad) * (rad + s * up), .200 + y, math.cos(a + x / rad) * (rad + s * up)), wide, .172, 2, ("verdigris", "verdigris_gloss"))
    for s in (-1, 1):
        a = c + s * .525
        panel(b, lambda x, y, up: ((IN + OUT) / 2 * math.sin(a) + x * math.sin(a) + s * up * math.cos(a), .205 + y, (IN + OUT) / 2 * math.cos(a) + x * math.cos(a) - s * up * math.sin(a)),
              .30, .20, 1, ("verdigris", "verdigris_gloss"))
    around(.552, 10, [(IN, .358), (IN - .006, .372), (IN - .006, .398), (IN + .004, .412), (OUT - .004, .412), (OUT + .006, .398), (OUT + .006, .372), (OUT, .358)], "walnut")
    # Three cushions, each stuffed fuller in the middle and drawn in at two buttons, with a cord round them.
    for j in (-1, 0, 1):
        a0, half = c + j * .357, .1755

        def pad(u, v, a0=a0, half=half):
            s, q = 2 * u - 1, 2 * v - 1
            puff = ((1 - s ** 6) * (1 - q ** 6)) ** .5
            a = a0 + half * s
            rad = lerp(IN + .035, OUT - .035, v)
            tuft = sum(math.exp(-(((s - k) * half * 3.3 / .050) ** 2 + (q * .21 / .045) ** 2)) for k in (-.5, .5))
            return math.sin(a) * rad, .446 + .040 * puff + .016 * (1 - s * s) * (1 - q * q) - .015 * tuft, math.cos(a) * rad
        b.sheet(pad, 8, 4, "velvet_blue", uv_all=bent)
        edge = [(k / 4, 0) for k in range(4)] + [(1, k / 2) for k in range(2)] + [(1 - k / 4, 1) for k in range(4)] + [(0, 1 - k / 2) for k in range(2)]
        loop = [Vector(pad(u, v)) for u, v in edge]
        around_ = loop + loop[:1]
        b.tube(around_, .0070, "brass_dull", seg=3, caps=False)
        low = [Vector((q.x, .410, q.z)) for q in around_]
        b.sheet(lambda u, v: low[round(u * 12)].lerp(around_[round(u * 12)], v), 12, 1, "velvet_blue", uv_all=bent)
        for u in (.25, .75):
            b.lathe([(.015, -.004), (.012, .005), (0, .008)], tuple(pad(u, .5)), "velvet_blue", 7, caps=False)
    for k in (-.357, 0, .357):
        a = c + k
        r.spot("seat", (math.sin(a) * 3.32, .505, math.cos(a) * 3.32), (0, math.degrees(a), 0), name="bench")


# -- where the light does not get --------------------------------------------------------------------------
def shade(parts, painted, far=.50, least=.30):
    """Nothing here is baked, since some of it turns and all of it goes again. So what lies in a corner is made darker here, in
    the colours of the corners; the metals and the glass do not look at those, and what glows does not need them."""
    points, faces = [Vector(q) for q in ((-9, 0, -9), (-9, 0, 9), (9, 0, 9), (9, 0, -9))] if parts[0] is not year else [], []
    if points:
        faces.append((0, 1, 2, 3))
    for p in parts:
        p.bm.normal_update()
        for f in p.bm.faces:
            faces.append(tuple(range(len(points), len(points) + len(f.verts))))
            points += [v.co.copy() for v in f.verts]
    tree = BVHTree.FromPolygons(points, faces)
    rays = [(math.sqrt(1 - h * h), h, k * 2.39996) for k in range(28) for h in ((k + .5) / 28,)]
    for p in parts:
        if p.col is None:
            p.col = p.bm.loops.layers.float_color.new("Col")
            for f in p.bm.faces:
                for l in f.loops:
                    l[p.col] = (1, 1, 1, 0)
        done = {}
        for f in p.bm.faces:
            if p.slots[f.material_index] not in painted or place_of(f) in SKIES:
                continue
            middle = f.calc_center_median()
            for l in f.loops:
                key = tuple(round(x, 3) for x in (*l.vert.co, *f.normal))
                if key not in done:
                    n = f.normal
                    side = n.orthogonal().normalized()
                    up = n.cross(side)
                    q, clear = l.vert.co.lerp(middle, .06) + n * .003, 0
                    for wide, h, a in rays:
                        hit = tree.ray_cast(q, side * (wide * math.cos(a)) + up * (wide * math.sin(a)) + n * h, far)
                        clear += 1 if hit[0] is None else hit[3] / far
                    done[key] = lerp(least, 1, min(1, clear / len(rays) * 1.12))
                k, was = done[key], l[p.col]
                l[p.col] = (was[0] * k, was[1] * k, was[2] * k, was[3])


paint = {STONE, ENAMEL, "ink", "verdigris", "verdigris_gloss", "brass", "brass_dull", "walnut", "velvet_blue"}
shade([stand, *(p for p in r.parts if p.name.startswith("bench"))], paint)
shade([year], paint)
r.air(bounds=((0, 5, 0), (8, 11, 8)))
r.tidy = True  # only now: until here it would have closed the back of every ring
r.save()
