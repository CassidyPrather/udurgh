"""What stands in the middle of the commons for New Year: a pedestal with three clocks, the year turning on top of it,
and a pole for a ball to come down, hung from the ring round the eye of the dome.

Here is what keeps still. The clocks' figures, the drop and the fireworks are put on top of it in Unity, by
CommonsNewYear.cs, which also gives these materials their reflections. Heights are from the piece's own foot."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
from kit import Room

import bmesh
from mathutils import Matrix, Vector

lerp = lambda a, b, f: a + (b - a) * f
r = Room("NewYear2027", seed=27)
r.rig["dressing"] = True
BRASS = r.mat("ny_brass", "#b98c52", gloss=.38, metal=.28)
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


def out(angle, away, up=0.0):
    """A place this far from the pole, this many degrees round it."""
    a = math.radians(angle)
    return math.sin(a) * away, up, math.cos(a) * away


def pairs(*xy):
    return list(zip(xy[::2], xy[1::2]))


def tier(part, middle, radius, height, mat):
    part.cyl(radius, height, (0, middle - height / 2, 0), mat, seg=36)


def stroke(part, path, closed, width, depth, bevel, mat, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), short=0):
    """A bar with its edges taken off, drawn along a flat line of (x, y) and mitred where it bends. short: how far
    before the ends of the line it stops, for one that lies on another: their ends may not be in one plane."""
    if short and not closed:
        a, b, c, d = (Vector(path[i]) for i in (0, 1, -2, -1))
        path = [a + (b - a).normalized() * short, *path[1:-1], d + (c - d).normalized() * short]
    half, z = width / 2, depth / 2
    section = pairs(-half + bevel, z, half - bevel, z, half, z - bevel, half, -z + bevel,
                    half - bevel, -z, -half + bevel, -z, -half, -z + bevel, -half, z - bevel)
    n, m = len(path), len(section)
    points, faces = [], []
    for i, here in enumerate(Vector(p) for p in path):
        before = Vector(path[i - 1]) if i or closed else 2 * here - Vector(path[1])
        after = Vector(path[(i + 1) % n]) if i + 1 < n or closed else 2 * here - Vector(path[i - 1])
        came, goes = (here - before).normalized(), (after - here).normalized()
        right = Vector((-goes.y, goes.x))
        miter = (Vector((-came.y, came.x)) + right).normalized()
        miter /= max(.54, miter.dot(right))
        points += [((here.x + miter.x * x) * scale[0], (here.y + miter.y * x) * scale[1], y * scale[2]) for x, y in section]
    for i in range(n if closed else n - 1):
        a, b = i * m, (i + 1) % n * m
        faces += [(a + k, b + k, b + (k + 1) % m, a + (k + 1) % m) for k in range(m)]
    if not closed:
        faces += [tuple(range(m)), tuple(range((n - 1) * m, n * m))]
    part.mesh(points, faces, mat, at, rot)


# -- the pedestal ------------------------------------------------------------------------------------------
stand = r.part("pedestal", loose=True)
tier(stand, .016, 2.24, .032, STONE)
tier(stand, .014, 2.27, .026, BRASS)
tier(stand, .10, 1.33, .20, STONE)
tier(stand, .22, 1.24, .055, BRASS)
tier(stand, .43, 1.02, .10, BRASS)
# Its glass is one piece, with its edges rounded for the light to run along.
stand.lathe(pairs(1.135, .240, 1.145, .255, 1.16, .275, 1.16, .365, 1.145, .385, 1.10, .395, .80, .395, .80, .47, .775, .50, .765, .56,
                  .765, 2.14, .93, 2.165, .975, 2.17, .99, 2.185, .99, 2.255, .975, 2.275, .93, 2.28), mat=GLASS, seg=48)
tier(stand, 2.14, 1.12, .055, BRASS)
tier(stand, 2.29, .91, .035, INLAY)
tier(stand, 2.40, .50, .19, BRASS)
for i in range(12):
    stand.box((.04, .65, .045), out(30 * i, .775, .81), BRASS, (0, 30 * i, 0), bevel=0)
for i in range(3):  # the boards behind the clocks, which keep their enamel
    turn = (0, 120 * i, 0)
    stand.box((1.69, .91, .18), out(120 * i, .85, 1.61), BRASS, turn, bevel=0)
    stand.box((1.59, .81, .037), out(120 * i, .947, 1.61), ENAMEL, turn, bevel=0)
    stand.box((1.46, .013, .012), out(120 * i, .972, 1.385), INLAY, turn, bevel=0)
for i in range(24):  # bulbs round the rim, and let into the floor
    tint, short = JADE if i % 4 in (0, 3) else INLAY, pairs(-.018, 0, .018, 0)
    stand.box((.075, .092, .06), out(15 * i, 1.004, 2.205), BRASS, (0, 15 * i, 0), bevel=0)
    stroke(stand, short, False, .055, .049, .011, tint, out(15 * i, 1.052, 2.205), (0, 15 * i, 0), (1.4, 1.4, 1.4))
    stroke(stand, short, False, .055, .049, .011, tint, out(15 * i, 2.13, .041), (90, 15 * i, 45), (1.04, 1.04, .25))

# -- the year, which turns ---------------------------------------------------------------------------------
year = r.part("year", (0, 3.03, 0), loose=True)
TWO = pairs(-.26, .31, -.235, .425, -.13, .515, .065, .53, .205, .46, .26, .335, .23, .215, .13, .085, -.185, -.27, -.255, -.45, .26, -.45)
ZERO = pairs(-.165, .47, .165, .47, .265, .34, .265, -.32, .165, -.45, -.165, -.45, -.265, -.32, -.265, .34)
SEVEN = pairs(-.27, .47, .26, .47, .11, .22, -.125, -.45)
for i, figure in enumerate((TWO, ZERO, TWO, SEVEN)):
    for mat, width, depth, bevel, z, short in ((BRASS, .203, .232, .036, 0, 0), (ENAMEL, .127, .036, .012, -.116, .006), (ENAMEL, .127, .036, .012, .116, .006),
                                               (INLAY, .025, .018, .005, -.134, .012), (INLAY, .025, .018, .005, .134, .012)):
        stroke(year, figure, i == 1, width, depth, bevel, mat, ((i - 1.5) * .76, 0, z), short=short)
year.box((3.05, .055, .27), (0, -.552, 0), BRASS, bevel=0)
year.box((2.85, .027, .24), (0, -.588, 0), ENAMEL, bevel=0)
# The rabbit from the arcade's sign in Commons.py looks out of the nought on both sides.
HEAD = [(.34 * math.cos(a), .28 * math.sin(a) - .1) for a in (math.radians(128 + 284 * i / 24) for i in range(25))]
EAR = pairs(.20, .12, .30, .45, .22, .72, .10, .66, .06, .30, .045, .17)
for side in (-1, 1):
    at = (-.38, -.09, side * .138)
    for line, width in ((HEAD, .016), (EAR, .016), ([(-x, y) for x, y in EAR], .016),
                        (pairs(-.05, -.16, -.025, -.19, 0, -.16, .025, -.19, .05, -.16), .011)):
        stroke(year, [(x * .43, y * .43) for x, y in line], False, width, .034, .005, INLAY, at)
    for x in (-.056, .056):
        year.box((.016, .022, .027), (at[0] + x, at[1] - .025, at[2]), INLAY, (0, 0, 45), bevel=0)
stroke(year, pairs(-.155, -.13, .155, -.13, .155, .31, .105, .35, -.105, .35, -.155, .31), True, .02, .19, .007, BRASS, (-.38, -.08, 0))
year.box((.48, .029, .086), (-.38, -.2105, 0), BRASS, bevel=0)
year.box((.29, .345, .07), (-.38, -.074, 0), ENAMEL, bevel=0)

# -- the pole, and the crown that carries it ---------------------------------------------------------------
POLE = .026
EYE, EYE_UP = 1.045, 21.735  # the brass ring round the eye of the dome. Its ribs are 15 degrees apart, so eight arms meet ribs.
pole = r.part("drop_pole", loose=True)
pole.cyl(POLE, 18.18, (0, 2.42, 0), GOLD, seg=16)
# A cup over the year, for it to turn under and the drop to end on.
pole.lathe(pairs(POLE, 3.55, .05, 3.62, .062, 3.67, .13, 3.70, .14, 3.715, .13, 3.73, .075, 3.745, .06, 3.775, .042, 3.785, POLE, 3.81),
           mat=GOLD, seg=24, caps=False)
pole.lathe(pairs(POLE, 19.86, .05, 19.90, .062, 19.95, .045, 20.0, .034, 20.06, .034, 20.14, .085, 20.19, .095, 20.225, .08, 20.26),
           mat=GOLD, seg=24)
# The shade and its bulbs are of the pedestal's stuff and go with it, so the pole is one thing to draw.
stand.lathe(pairs(.075, 20.25, .19, 20.32, .285, 20.44, .335, 20.60), mat=GLASS, seg=32)
# A spear that stops short of the pane.
pole.lathe(pairs(.335, 20.585, .362, 20.60, .362, 20.625, .335, 20.64, .13, 20.70, .10, 20.80, .06, 20.88, .075, 20.93, .045, 20.98,
                 .03, 21.12, .042, 21.16, .002, 21.44), mat=GOLD, seg=32)


def smooth(points, each=4):
    line = []
    for i in range(len(points) - 1):
        a, b, c, d = (Vector(points[k]) for k in (max(i - 1, 0), i, i + 1, min(i + 2, len(points) - 1)))
        for t in (step / each for step in range(each)):
            line.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return line + [Vector(points[-1])]


ARM = smooth(pairs(.09, 20.78, .30, 20.86, .58, 20.92, .84, 21.12, 1.0, 21.42, EYE, EYE_UP))
SCROLL = [(.60 + lerp(.155, .03, t) * math.cos(a), 20.79 + lerp(.155, .03, t) * math.sin(a))
          for t, a in ((i / 18, math.radians(lerp(65, -430, i / 18))) for i in range(19))]
for i in range(8):
    for line, thick, thin, seg in ((ARM, .030, .036, 6), (SCROLL, .021, .012, 5)):
        pole.tube([out(45 * i, *p) for p in line], [lerp(thick, thin, k / (len(line) - 1)) for k in range(len(line))], GOLD, seg=seg)
    pole.lathe(pairs(.002, -.05, .055, -.02, .06, .03, .045, .055), out(45 * i, EYE, EYE_UP), GOLD, seg=10)
    stand.lathe(pairs(.002, -.062, .034, -.035, .042, 0, .03, .03, .012, .045), out(45 * i, .36, 20.565), INLAY, seg=8)
pole.tube([out(7.5 * i, EYE, EYE_UP) for i in range(48)] + [out(0, EYE, EYE_UP)], .024, GOLD, seg=6)

# -- fairy lights down from the galleries ------------------------------------------------------------------
fairy = r.part("fairy_lights", loose=True)
GEM = [(0, 1, 0), (0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, -1, 0)]
SIDES = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
strings = 0
for corner in range(4):
    turn = 45 + 90 * corner
    # How far the gallery's posts are from the middle, where the strings leave them, how much they hang, and where along it.
    for away, height, sag, places in ((7.88, 5.5, .6, (-2.05, 2.05)), (6.75, 10, 1.5, (-4.115, 0, 4.115))):
        for along in places:
            top = Vector(out(turn, away, height)) + along * Vector(out(turn + 90, 1))
            foot = Vector((top.x, 0, top.z)).normalized() * 1.13 + Vector((0, 2.17, 0))
            line = [top.lerp(foot, t) - Vector((0, 4 * sag * t * (1 - t), 0)) for t in (i / 24 for i in range(25))]
            fairy.tube(line[::2], .007, WIRE, seg=3, caps=False)
            stand.box((.06, .09, .06), tuple(top), BRASS, (0, turn, 0), bevel=0)
            light, following, gone = strings, .3, 0
            strings += 1
            for a, b in zip(line, line[1:]):
                step = (b - a).length
                while following <= gone + step:
                    at = a.lerp(b, (following - gone) / step) - Vector((0, .034, 0))
                    fairy.mesh([(x * .028, y * .036, z * .028) for x, y, z in GEM], SIDES, COOL if light % 5 == 4 else WARM, tuple(at), _round=True)
                    light += 1
                    following += .32
                gone += step

# -- the ball ----------------------------------------------------------------------------------------------
# A stand-in. CommonsNewYear.cs moves this part, and hides it where there is something better to put on the drop.
r.part("ball", (0, 12.3, 0), loose=True).ball(.55, mat=BALL, seg=20)

# -- four curved benches, as they stand round Winter's tree --------------------------------------------------
IN, OUT = 3.07, 3.56
for i in range(4):
    c = math.radians(45 + 90 * i)
    b = r.part("bench", solid=True)

    def around(half, nu, shape, mat, bench=b, ends=True):
        """A section, (out, up) going round it, swept along the bench."""
        m = len(shape)
        ang = lambda u: c + half * (2 * u - 1)
        bench.sheet(lambda u, v: (math.sin(ang(u)) * shape[round(v * m) % m][0], shape[round(v * m) % m][1], math.cos(ang(u)) * shape[round(v * m) % m][0]), nu, m, mat)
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
    # Fielded panels, as on a proper settle.
    for j in range(5):
        a = c + .505 * (2 * (j + .5) / 5 - 1)
        for rad, face, wide, deep in ((OUT - .045, 0, .56, .016), (IN + .038, 180, .49, .024)):  # the inner ones stand further out, being flat across a hollow
            b.box((wide, .165, deep), (math.sin(a) * rad, .20, math.cos(a) * rad), "verdigris_gloss", (0, math.degrees(a) + face, 0), bevel=.007)
    around(.552, 10, [(IN, .358), (IN - .006, .372), (IN - .006, .398), (IN + .004, .412), (OUT - .004, .412), (OUT + .006, .398), (OUT + .006, .372), (OUT, .358)], "walnut")
    # Three cushions, each stuffed fuller in the middle, with a cord round them.
    for j in (-1, 0, 1):
        a0, half = c + j * .357, .172

        def pad(u, v, a0=a0, half=half):
            s, q = 2 * u - 1, 2 * v - 1
            puff = ((1 - s ** 6) * (1 - q ** 6)) ** .5
            a = a0 + half * s
            rad = lerp(IN + .035, OUT - .035, v)
            return math.sin(a) * rad, .450 + .038 * puff + .010 * (1 - s * s) * (1 - q * q), math.cos(a) * rad
        b.sheet(pad, 7, 5, "velvet_blue")
        edge = [(s, 0) for s in (k / 8 for k in range(8))] + [(1, k / 3) for k in range(3)] + [(1 - k / 8, 1) for k in range(8)] + [(0, 1 - k / 3) for k in range(3)]
        loop = [Vector(pad(u, v)) for u, v in edge]
        around_ = loop + loop[:1]
        b.tube(around_, .0075, "brass_dull", seg=3, caps=False)
        low = [Vector((q.x, .410, q.z)) for q in around_]
        b.sheet(lambda u, v: low[round(u * 22)].lerp(around_[round(u * 22)], v), 22, 1, "velvet_blue")
        for s in (-.5, .5):
            u = .5 + s / 2 * 1.02
            q = pad(u, .5)
            b.lathe([(.015, -.004), (.013, .004), (0, .007)], (q[0], q[1], q[2]), "brass_dull", 8, caps=False)
    for k in (-.357, 0, .357):
        a = c + k
        r.spot("seat", (math.sin(a) * 3.32, .505, math.cos(a) * 3.32), (0, math.degrees(a), 0), name="bench")
r.air(bounds=((0, 5, 0), (8, 11, 8)))
r.save()
