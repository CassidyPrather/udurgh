"""What people built and brought to the camp, piece by piece: sawn boards, rope, sheet iron, tin and glass.

Every function puts its thing into a part, in that part's own axes. rng= is a random.Random of the caller's, so that no
two boards are alike and every build is the same."""
import math
import pathlib
import sys

import boards
import bmesh
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "lib"))
from kit import mix, place, rgb, through  # noqa: E402

sin, cos = lambda a: math.sin(math.radians(a)), lambda a: math.cos(math.radians(a))
# The boards in the picture of planks, each without the gap beside it.
STRIPS = [(.028, .145), (.170, .295), (.320, .437), (.462, .578), (.604, .720), (.746, .860), (.885, .995)]
METRE = .117 / .14  # a board of them is 14 cm wide
OLD, STAIN = "#94765c", "#7c5b43"
IRON, TIN = "#4a4a48", "#8f918e"


def tone(colour, rng, spread=.14, patch=.40, scale=2.1):
    """A colour that is a little other for each piece, and not quite even over it."""
    k, off, c = 1 + rng.uniform(-spread, spread), Vector([rng.uniform(0, 60) for _ in range(3)]), rgb(colour)
    return lambda q: tuple(v * k * (1 + patch * noise.noise(q * scale + off)) for v in c)


def dim(paint, k):
    return lambda q: tuple(v * k for v in rgb(paint(q)))


def lumber(p, a, b, up, wide, thick, rng, tint=OLD, seg=1, bow=0, edge=.005, level=False, ends=True, mat="hw_lumber", paint=None, spot=None):
    """A sawn board from a to b along its middle, its wide side towards up, its edges rounded, its grain along it.
    bow: how far its middle has risen. level: its ends are cut level, as a leg's are. spot: where in the picture a corner is."""
    a, b = Vector(a), Vector(b)
    way = b - a
    long = way.length
    way.normalize()
    up = Vector(up)
    up = (up - way * way.dot(up)).normalized()
    side = up.cross(way)
    s0, s1 = rng.choice(STRIPS)
    if rng.random() < .5:
        s0, s1 = s1, s0
    v0, paint = rng.random(), paint or tone(tint, rng)
    w, t, e = wide / 2, thick / 2, min(edge, thick * .4, wide * .4)
    shape = [(-w + e, t), (w - e, t), (w, t - e), (w, -t + e), (w - e, -t), (-w + e, -t), (-w, -t + e), (-w, t - e)]
    fill_w, fill_t = min(1, wide / .14), min(1, thick / .14)
    across = lambda x: s0 + (s1 - s0) * (.5 + x / wide * fill_w)
    upright = lambda y: s0 + (s1 - s0) * (.5 + y / thick * fill_t)
    rows = []
    for i in range(seg + 1):
        k = i / seg
        mid = a + way * (long * k) + up * (bow * (1 - (2 * k - 1) ** 2))
        row = [mid + side * x + up * y for x, y in shape]
        if level and i in (0, seg):
            row = [q + way * ((mid.y - q.y) / way.y) for q in row]
        rows.append(row)
    b_ = bmesh.new()
    uv, flat = b_.loops.layers.uv.new("UVMap"), b_.faces.layers.int.new("flat")
    made = [[b_.verts.new(q) for q in row] for row in rows]
    for i in range(seg):
        for k in range(8):
            j = (k + 1) % 8
            f = b_.faces.new([made[i][k], made[i][j], made[i + 1][j], made[i + 1][k]])
            f[flat] = 2 if k % 2 else 1
            on = upright if k in (2, 6) else across
            axis = 1 if k in (2, 6) else 0
            for l, (m, n) in zip(f.loops, ((k, i), (j, i), (j, i + 1), (k, i + 1))):
                l[uv].uv = spot(rows[n][m]) if spot else (on(shape[m][axis]), v0 + (rows[n][m] - a).dot(way) * METRE)
    b_.normal_update()
    b_.faces.ensure_lookup_table()
    f = b_.faces[0]
    if f.normal.dot(up) < 0:
        bmesh.ops.reverse_faces(b_, faces=b_.faces[:])
    p._take(b_, mat, place(), uv="keep", colour=paint)
    if ends:
        b_ = bmesh.new()
        uv = b_.loops.layers.uv.new("UVMap")
        for row, out in ((rows[0], -1), (rows[-1], 1)):
            f = b_.faces.new([b_.verts.new(q) for q in row])
            f.normal_update()
            if f.normal.dot(way) * out < 0:
                f.normal_flip()
            for l in f.loops:
                q = l.vert.co - a
                l[uv].uv = spot(l.vert.co) if spot else (across(q.dot(side)), v0 + q.dot(up) * METRE)
        p._take(b_, mat, place(), uv="keep", colour=dim(paint, .62))


def rrect(w, h, r, n=3):
    """The corners of a rectangle about the middle, with rounded corners."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = 90 * (k + i / n)
            out.append((sx * (w / 2 - r) + cos(a) * r, sy * (h / 2 - r) + sin(a) * r))
    return out


def pan(p, w, d, steps, mat, at=(0, 0, 0), rot=(0, 0, 0), r=.018, n=3, **k):
    """Pressed sheet: rings of (how much smaller all round, height), from the middle of its outside to that of its inside."""
    p.loft([[(x, y, z) for x, z in rrect(w - 2 * s, d - 2 * s, r - min(s, r * .7), n)] for s, y in steps], mat, at, rot, soft=False, **k)


def bolt(p, at, out, r=.010, mat="iron", seg=8):
    """The round head of a carriage bolt; out is the way it looks."""
    x, y, z = out
    rot = (0, 0, -90 * x) if x else (90 * z, 0, 0) if z else (0 if y > 0 else 180, 0, 0)
    p.lathe([(r, -.002), (r * .86, r * .42), (r * .4, r * .66), (0, r * .7)], at, mat, seg, rot, caps=False)


def patch(p, point, nu, nv, mat, paint, out, at_uv=lambda u, v: (u, v), **k):
    """A sheet with its face to out, whichever way its points run. at_uv(u, v): where in the picture that is."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(Vector(point(i / nu, j / nv))) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            f = b.faces.new([made[i][j], made[i][j + 1], made[i + 1][j + 1], made[i + 1][j]])
            for l, (x, y) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uv].uv = at_uv(x / nu, y / nv)
    b.normal_update()
    if sum((f.normal for f in b.faces), Vector()).dot(Vector(out)) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, mat, place(), uv="keep", colour=paint, soft_to=70, **k)


# -- the table -----------------------------------------------------------------------------------------------------

def table(p, rng, top=.748, long=3.0):
    """A park's picnic table, of two-by-sixes: five frames' worth of timber, bolted. It runs along x."""
    t, board = .038, .142
    for i in range(6):
        z = (i - 2.5) * (board + .007)
        j, k = rng.uniform(-.008, .008), rng.uniform(-.008, .008)
        lumber(p, (-long / 2 + j, top - t / 2, z), (long / 2 + k, top - t / 2, z + rng.uniform(-.002, .002)), (0, 1, 0), board, t, rng, OLD, 3, edge=.006)
        for x in (-1.06, 1.06):
            for s in (-1, 1):
                p.lathe([(.0065, -.002), (.0052, .0030), (0, .0034)], (x + rng.uniform(-.006, .006), top, z + s * .042), "iron", 6, caps=False)
    under = top - t
    for x in (-1.06, 0, 1.06):
        lumber(p, (x, under - .046, -.41), (x, under - .046, .41), (1, 0, 0), .09, t, rng, STAIN)
    for e in (-1, 1):
        x = e * (1.06 + t)
        for s in (-1, 1):
            # A leg goes past the outside of both, and is bolted through each.
            head, foot = Vector((x, under - .004, s * .27)), Vector((x, -.03, s * .70))
            lumber(p, head, foot, (1, 0, 0), board, t, rng, STAIN, level=True)
            for y, along in ((under - .046, .0), (.335, .0)):
                k = (head.y - y) / (head.y - foot.y)
                q = head.lerp(foot, k)
                for d in (-.028, .028):
                    bolt(p, (x + e * t / 2, q.y + d * .8, q.z + d * s * .9), (e, 0, 0), .0105)
        lumber(p, (e * 1.06, .331, -1.09), (e * 1.06, .331, 1.09), (1, 0, 0), board, t, rng, STAIN)
        lumber(p, (e * 1.035, .345, 0), (e * .07, under - .06, 0), (0, 1, 0), .088, t, rng, STAIN)
    for s in (-1, 1):
        for z in (.868, 1.018):
            j = rng.uniform(-.01, .01)
            lumber(p, (-long / 2 + j, .4215, s * z), (long / 2 + j, .4215, s * z), (0, 1, 0), board, t, rng, OLD, 3, bow=-.004, edge=.006)
            for x in (-1.06, 1.06):
                for d in (-.04, .04):
                    p.lathe([(.0065, -.002), (.0052, .0030), (0, .0034)], (x, .4405, s * z + d), "iron", 6, caps=False)


# -- the stove -----------------------------------------------------------------------------------------------------

def stove(p, x, y, z, blue):
    """A suitcase stove with two burners: 56 cm wide, its lid propped up by the wings that keep the wind off, its tank
    of white gas hung on the front. The grate is .1295 over the table, where the kettle stands."""
    W, D = .565, .335
    pan(p, W, D, ((.024, .012), (.008, .014), (0, .024), (0, .088), (-.006, .091), (-.006, .099), (.003, .099), (.006, .090), (.012, .084)), "enamel", (x, y, z), colour=blue)
    p.box((W - .05, .002, D - .05), (x, y + .0885, z), "steel", bevel=0, colour="#77766f")
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.lathe([(.015, 0), (.016, .004), (.013, .016)], (x + sx * .245, y, z + sz * .13), "ink", 10)
        bx = x + sx * .145
        p.lathe([(.078, .0895), (.081, .0955), (.076, .0965), (.058, .0925), (.030, .0915)], (bx, y, z), "steel", 20, caps=False, colour="#8b8983")
        p.lathe([(.031, .090), (.031, .100), (.040, .103), (.041, .107), (.037, .1085), (.040, .111), (.036, .1165), (.012, .1185), (0, .1165)], (bx, y, z), "brass_dull", 14, caps=False)
        # The grate: a frame of bent wire, and eight fingers towards the fire.
        G, w = y + .1262, .0032
        ring = [(bx + q[0], G, z + q[1]) for q in rrect(.252, .286, .030, 2)]
        p.tube(ring + ring[:1], w, "iron", seg=5)
        for a in range(0, 360, 45):
            ax, az = sin(a), cos(a)
            far = min(.126 / max(1e-6, abs(ax)), .143 / max(1e-6, abs(az)))
            far = min(far, .170)
            p.tube([(bx + ax * far, G, z + az * far), (bx + ax * .048, G, z + az * .048), (bx + ax * .042, G - .010, z + az * .042)], w, "iron", seg=5)
        for sz in (-1, 1):
            p.tube([(bx, G, z + sz * .143), (bx, y + .097, z + sz * .158)], w, "iron", seg=5, caps=False)
    # The lid stands behind on two hinges, a panel pressed into it.
    hinge, tilt = Vector((x, y + .098, z - D / 2 - .004)), 79
    up, fore = Vector((0, sin(tilt), -cos(tilt))), Vector((0, cos(tilt), sin(tilt)))
    mid = hinge + up * (D / 2 + .004) - fore * .004
    pan(p, W, D, ((.052, -.0045), (.044, -.0045), (.038, 0), (.006, 0), (0, .006), (0, .030), (.003, .0315), (.006, .030), (.0065, .006), (.040, .0045), (.046, -.001), (.052, -.001)), "enamel", mid, (tilt, 0, 0), colour=blue)
    for sx in (-1, 1):
        p.cyl(.0055, .075, tuple(hinge + Vector((sx * .17 - .0375 * 1, 0, 0))), "steel", seg=8, rot=(0, 0, -90))
        # A wing of the lid, turned forward along the side.
        a = hinge + up * .015 + fore * .012 + Vector((sx * (W / 2 - .010), 0, 0))
        out = Vector((sx * .03, 0, 1)).normalized()
        shape = [(0, .012), (.250, .010), (.262, .022), (.262, .130), (.235, .158), (0, .215)]
        front = [a + out * u + Vector((0, 1, 0)) * v + Vector((0, 0, -.19)) * v for u, v in shape]
        thick = Vector((sx * .0032, 0, 0))
        n = len(front)
        p.mesh([*front, *(q + thick for q in front)], [list(range(n)), list(range(2 * n - 1, n - 1, -1)), *[[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]], "enamel", colour=blue)
        p.tube([front[0], front[-1]], .0042, "steel", seg=6)
    p.box((.052, .020, .004), tuple(mid + up * (D / 2 - .006) + fore * .034), "steel", (tilt - 90, 0, 0), bevel=.0012)
    # The tank, its brackets, its pump, its cap, and the pipe that goes in to the burners.
    T, r = Vector((x - .02, y + .058, z + D / 2 + .050)), .039
    L = .27
    p.lathe([(0, 0), (r * .55, .003), (r * .88, .012), (r, .026), (r, L - .026), (r * .88, L - .012), (r * .55, L - .003), (0, L)], tuple(T + Vector((L / 2, 0, 0))), "enamel", 22, (0, 0, 90), colour="#7c2318")
    for d in (-.085, .085):
        p.lathe([(r + .0008, -.006), (r + .0024, -.004), (r + .0024, .004), (r + .0008, .006)], tuple(T + Vector((d, 0, 0))), "steel", 22, (0, 0, 90), caps=False)
        p.box((.012, .052, .003), (T.x + d, y + .078, z + D / 2 + .005), "steel", bevel=0)
        p.box((.012, .003, .030), (T.x + d, y + .1025, z + D / 2 + .018), "steel", bevel=0)
    p.lathe([(.013, 0), (.013, .010), (.009, .012), (.009, .015), (0, .016)], tuple(T + Vector((.045, r - .002, 0))), "brass_dull", 12)
    p.lathe([(.012, 0), (.012, .008), (.004, .009), (.004, .022), (.010, .023), (.010, .030), (0, .031)], tuple(T + Vector((-L / 2 + .003, 0, 0))), "steel", 12, (0, 0, 90))
    p.curve([tuple(T + Vector((.005, r - .003, 0))), tuple(T + Vector((.005, r + .020, 0))), (T.x + .005, y + .104, z + D / 2 + .022), (T.x + .005, y + .106, z + .10), (x, y + .106, z + .02)], .0048, "brass_dull", seg=7, steps=3)
    p.lathe([(.0045, 0), (.0045, .020), (.015, .021), (.0165, .024), (.0165, .029), (.013, .032), (0, .032)], tuple(T + Vector((.005, r + .012, .002))), "ink", 14, (68, 0, 0))


# -- the radio and the box under it --------------------------------------------------------------------------------

def boombox(p, S=.95):
    """A cassette radio of about 1981, 69 cm across, with two hands' breadth of woofer at either end. Its back, top and
    sides wear the picture of the one that stood here, and the stickers somebody put on it."""
    x0, x1, h, z0, z1 = -.341 * S, .381 * S, .264 * S, -.097 * S, .057 * S
    m, w = (x0 + x1) / 2, x1 - x0
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    rings = [[b.verts.new((m + x, h / 2 + y, z)) for x, y in rrect(w - 2 * i, h - 2 * i, .020 - i)] for z, i in ((z0, .009), (z0 + .009, 0), (z1 - .009, 0), (z1, .009))]
    n = len(rings[0])
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            b.faces.new([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]])
    b.faces.new(rings[0])
    b.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    b.normal_update()
    for f in b.faces:
        q = f.normal
        for l in f.loops:
            x, y, z = l.vert.co.x / S, l.vert.co.y / S, l.vert.co.z / S
            if abs(q.x) > .7:
                side = .5010 if q.x > 0 else .5650
                l[uv].uv = (.9222 + (.055 - z) / .133 * .030, side + y / .264 * .059)
            elif abs(q.z) > .6:
                l[uv].uv = (.7520 + (x + .341) / .722 * .168, .5650 + y / .264 * .057)
            else:
                l[uv].uv = (.7515 + (.381 - x) / .722 * .1700, .6255 + (.057 - z) / .154 * .0350)
    p._take(b, "hw_kit", place(), uv="keep", colour="#e8e4da")
    silver, dark, cream = "#9b9890", "#17181a", "#d9cda8"
    Z = z1 + .001
    pan(p, w - .034, h - .034, ((.006, -.002), (.0, .002), (.002, .005), (.006, .006)), "white", (m, h / 2, Z), (90, 0, 0), r=.014, n=2, colour="#85837c")
    Z += .006
    for s in (-1, 1):
        x = m + s * .236
        # The rim, the roll of the surround, the cone and its dust cap.
        p.lathe([(.089, -.002), (.090, .006), (.086, .010), (.079, .009), (.0775, .003)], (x, .100, Z), "steel", 24, (90, 0, 0), caps=False)
        p.lathe([(.0782, .003), (.072, .0075), (.066, .003), (.026, -.0035), (.023, .001), (.015, .006), (0, .0078)], (x, .100, Z + .001), "white", 20, (90, 0, 0), caps=False,
                colour=lambda c, x=x: "#3b3c3e" if math.hypot(c.x - x, c.y - .100) < .0245 else "#202123" if math.hypot(c.x - x, c.y - .100) < .067 else dark)
        for k in range(4):
            a = 45 + 90 * k
            p.lathe([(.0045, 0), (.0035, .002), (0, .0024)], (x + sin(a) * .0845, .100 + cos(a) * .0845, Z + .0088), "iron", 6, (90, 0, 0), caps=False)
        p.lathe([(.027, -.002), (.0275, .004), (.024, .006), (.017, .001), (.009, .0005), (.007, .004), (0, .0055)], (m + s * .287, .2145, Z), "white", 14, (90, 0, 0), caps=False, colour=dark)
        # A needle for each side of the sound.
        x = m + s * .101
        p.box((.040, .046, .006), (x, .118, Z + .001), "ink", bevel=.0015)
        p.card(.033, .024, (x, .124, Z + .0070), "white", colour=cream)
        p.card(.0016, .020, (x + s * .003, .123, Z + .0100), "white", (0, 0, 24 * s), colour="#9a3420")
        for k in range(2):
            p.lathe([(.0095, -.001), (.0092, .009), (.0075, .011), (0, .0112)], (x + (k - .5) * .024, .078, Z), "steel", 9, (90, 0, 0), caps=False)
    # The dial, a window as long as a hand, with its scale.
    p.box((.400, .040, .008), (m, .2145, Z + .001), "ink", bevel=.002)
    for k in range(17):
        p.card(.0014, .009 if k % 4 else .015, (m + (k - 8) * .0225, .2205, Z + .0082), "white", colour=cream)
    p.card(.366, .0014, (m, .2085, Z + .0082), "white", colour=cream)
    p.card(.0026, .030, (m + .062, .2145, Z + .0110), "white", colour="#d2582c")
    for k, r in ((-1, .0135), (0, .0135), (1, .0135)):
        p.lathe([(r, -.001), (r * .97, .012), (r * .82, .0145), (0, .0147)], (m + k * .042, .1775, Z), "steel", 14, (90, 0, 0), caps=False)
    # The cassette behind its door, and the keys under it.
    p.box((.140, .092, .008), (m, .110, Z + .001), "ink", bevel=.002)
    p.box((.104, .064, .004), (m, .112, Z + .0065), "white", bevel=.0015, colour="#2b2a2b")
    p.box((.092, .036, .002), (m, .117, Z + .0098), "white", bevel=0, colour=cream)
    p.box((.052, .014, .002), (m, .114, Z + .0118), "white", bevel=0, colour=dark)
    for s in (-1, 1):
        p.lathe([(.0062, 0), (.0062, .0020), (.0030, .0022), (.0028, .0008), (0, .0008)], (m + s * .0185, .114, Z + .0125), "white", 9, (90, 0, 0), caps=False, colour="#e8e2d2")
    for k in range(6):
        p.box((.0265, .020, .016), (m + (k - 2.5) * .0285, .040, Z + .001), "steel", (-14, 0, 0), bevel=.0025, colour="#ffffff" if k != 1 else "#c96a52")
    # The handle on its two pivots, folded up, and the aerial.
    y, z, a = h + .058, -.022, .158
    p.curve([(m - a, h - .020, z), (m - a, h + .030, z), (m - a + .014, y, z), (m - a + .05, y + .002, z)], .0062, "steel", seg=8, steps=3)
    p.curve([(m + a, h - .020, z), (m + a, h + .030, z), (m + a - .014, y, z), (m + a - .05, y + .002, z)], .0062, "steel", seg=8, steps=3)
    p.tube([(m - a + .035, y + .002, z), (m - a + .042, y + .002, z), (m + a - .042, y + .002, z), (m + a - .035, y + .002, z)], [.0085, .0115, .0115, .0085], "ink", seg=10)
    for s in (-1, 1):
        p.lathe([(.013, 0), (.013, .006), (.009, .009), (0, .0095)], (m + s * a, h - .002, z), "ink", 12, caps=False)
    a, b_ = Vector((x1 - .040, h - .006, z0 + .014)), Vector((m - .11, h + .185, z0 + .006))
    for k, (s, t) in enumerate(((0, .34), (.33, .68), (.67, 1))):
        p.tube([a.lerp(b_, s), a.lerp(b_, t)], .0034 - .0008 * k, "steel", seg=6)
    p.ball(.0045, tuple(b_), "steel", seg=8)


def crate(p, rng):
    """A tool chest of six boards and a lid, 82 by 41 cm and 35 high, with a rope through a cleat at either end."""
    x0, x1, z0, z1, t = -.400, .400, -.212, .184, .019
    mid, brown = (z0 + z1) / 2, "#a06a48"
    for z in (z0 + t / 2, z1 - t / 2):
        out = 1 if z > mid else -1
        for y, w in ((.078, .150), (.231, .150)):
            lumber(p, (x0, y, z), (x1, y, z), (0, 0, out), w, t, rng, brown, 2, edge=.003)
    for s, x in ((-1, x0), (1, x1)):
        for y, w in ((.078, .150), (.231, .150)):
            lumber(p, (x + s * t / 2 * .98, y, z0), (x + s * t / 2 * .98, y, z1), (s, 0, 0), w, t, rng, brown, edge=.003)
        # The cleat, and the rope.
        cx = x + s * (t + .011)
        lumber(p, (cx, .205, z0 + .075), (cx, .205, z1 - .075), (s, 0, 0), .062, .024, rng, STAIN, edge=.004)
        pts = [(cx, .205, mid - .062), (cx + s * .020, .206, mid - .066), (cx + s * .030, .165, mid - .052), (cx + s * .027, .112, mid - .018), (cx + s * .027, .110, mid + .022), (cx + s * .030, .162, mid + .054), (cx + s * .020, .206, mid + .066), (cx, .205, mid + .062)]
        p.curve(pts, .0085, "soft", seg=6, steps=3, colour="#a08a62")
        for d in (-.066, .066):
            p.ball(.0145, (cx + s * .017, .206, mid + d), "soft", (1, 1, 1), seg=8, colour="#a08a62")
    p.box((x1 - x0 - .01, .01, z1 - z0 - .03), (0, .008, mid), "ink", bevel=0)
    # The lid: three boards on two battens, a finger wider than the box.
    for z, w in ((z0 + .058, .134), (mid - .001, .134), (z1 - .060, .134)):
        lumber(p, (x0 - .018, .325, z), (x1 + .018, .325, z), (0, 1, 0), w, t, rng, brown, 2, edge=.004)
    p.box((.79, .008, .38), (0, .311, mid), "ink", bevel=0)
    for x in (-.27, .27):
        lumber(p, (x, .3395, z0 - .004), (x, .3395, z1 + .004), (0, 1, 0), .055, .012, rng, brown, edge=.003)
        for z in (z0 + .058, mid, z1 - .060):
            bolt(p, (x, .3455, z), (0, 1, 0), .0052, seg=6)
    for s in (-1, 1):  # iron on the corners
        for z, o in ((z0, -1), (z1, 1)):
            p.box((.052, .300, .003), (s * (x1 + t - .024), .154, z + o * .0025), "iron", bevel=.001)
            p.box((.003, .300, .052), (s * (x1 + t + .0025), .154, z - o * .023), "iron", bevel=.001)
            for y in (.05, .154, .26):
                bolt(p, (s * (x1 - .012), y, z + o * .004), (0, 0, o), .0050, seg=6)
    # The hasp, over its staple, a peg through it.
    p.box((.034, .080, .0035), (0, .2985, z1 + .0095), "iron", bevel=.001)
    p.box((.046, .052, .003), (0, .252, z1 + .0025), "iron", bevel=.001)
    p.box((.034, .0035, .040), (0, .3368, z1 - .0087), "iron", bevel=.001)
    p.curve([(0, .276, z1 + .004), (0, .276, z1 + .023), (0, .262, z1 + .023), (0, .262, z1 + .004)], .0030, "iron", seg=6, steps=3)
    p.tube([(-.004, .292, z1 + .017), (.003, .246, z1 + .017)], [.0055, .0035], "hw_lumber", seg=7, colour="#c79f74")


# -- lights ----------------------------------------------------------------------------------------------------------

def lit(flame, reach):
    """The glow of glass with a flame behind it: yellow where the flame is, amber and then brown away from it. The material
    is brighter than white, so that every colour here is well under it."""
    f = Vector(flame)

    def paint(c):
        k = math.exp(-((c - f).length / reach) ** 2)
        return mix((.10, .050, .03), (.30, .26, .26), k * 2) if k < .5 else mix((.30, .26, .26), (.52, .80, .95), k * 2 - 1)
    return paint


def lantern(p, s=1.0, wood="#8a6247", at=(0, 0, 0)):
    """A candle lantern of wood with an iron roof, 27 cm high at s=1. It hangs from where its ring is, at the top."""
    q = lambda *v: tuple(c * s + o for c, o in zip(v, at))
    size = lambda *v: tuple(c * s for c in v)
    ring = [q(sin(a) * .0145, -.0125 + cos(a) * .0145, 0) for a in range(0, 361, 30)]
    p.tube(ring, .0022 * s, "iron", seg=6)
    p.lathe([(.007, -.034), (.007, -.030), (.0035, -.027), (.0035, -.024), (0, -.023)], at, "iron", 8, scale=s, caps=False)
    # The roof has a small one over it, for the smoke.
    p.lathe([(.0480, -.0475), (.0485, -.0460), (.0060, -.0325), (0, -.0325)], at, "iron", 4, (0, 45, 0), scale=s, facets=True)
    for x in (-1, 1):
        for z in (-1, 1):
            p.box(size(.005, .012, .005), q(x * .020, -.053, z * .020), "iron", bevel=0)
    p.lathe([(.0915, -.0835), (.0925, -.0800), (.0890, -.0775), (.0400, -.0570), (0, -.0570)], at, "iron", 4, (0, 45, 0), scale=s, facets=True)
    for x in (-1, 1):
        for z in (-1, 1):
            p.box(size(.0125, .176, .0125), q(x * .0435, -.168, z * .0435), "cedar_wood", bevel=.0014 * s, colour=wood)
    for a in range(4):
        r = (0, 90 * a, 0)
        turn = place(at, r)
        for y, h in ((-.0885, .011), (-.2475, .014)):
            p.box(size(.076, h, .0085), tuple(turn @ Vector((0, y * s, .0440 * s))), "cedar_wood", r, bevel=0, colour=wood)
        patch(p, lambda u, v: turn @ Vector(size((u - .5) * .0760, -.2415 + v * .1485, .0425)), 4, 6, "hw_lantern_glass", lit(q(0, -.196, 0), .066 * s), place(rot=r) @ Vector((0, 0, 1)))
        # A bar across the glass: it is thin, and has been mended.
        p.box(size(.0045, .150, .0050), tuple(turn @ Vector(size(0, -.167, .0440))), "cedar_wood", r, bevel=0, colour=wood)
    p.box(size(.114, .0095, .114), q(0, -.2590, 0), "cedar_wood", bevel=.002 * s, colour=wood)
    p.box(size(.092, .0060, .092), q(0, -.2665, 0), "iron", bevel=.001 * s)
    p.box(size(.012, .0050, .0040), q(.0400, -.166, .0520), "iron", bevel=0)
    p.ball(.0032 * s, q(.034, -.166, .0555), "iron", seg=6)


def hurricane(p, h=.352, green="#22392c"):
    """A storm lantern after the old German ones: the air comes down the two side pipes to the flame. It stands on its foot,
    and hangs by its bail, h over that."""
    p.lathe([(.058, 0), (.0725, .001), (.0750, .005), (.0750, .010), (.0725, .013), (.0725, .036), (.0700, .043), (.0560, .051), (.0330, .057), (.0270, .060), (.0265, .066)], (0, 0, 0), "enamel", 22, colour=green)
    p.lathe([(.0272, .064), (.0300, .067), (.0300, .076), (.0270, .079), (.0360, .083), (.0400, .088), (.0400, .094), (.0370, .095)], (0, 0, 0), "brass_dull", 16, caps=False)
    p.lathe([(.0365, .094), (.0450, .106), (.0510, .122), (.0520, .134), (.0490, .150), (.0420, .167), (.0355, .181), (.0340, .190)], (0, 0, 0), "hw_lantern_glass", 18, caps=False, colour=lit((0, .124, 0), .080))
    p.lathe([(.0345, .188), (.0400, .191), (.0430, .197), (.0400, .203), (.0330, .206), (.0330, .222), (.0420, .226), (.0440, .231), (.0420, .236), (.0300, .240), (.0290, .254), (.0230, .263), (.0100, .268), (0, .269)], (0, 0, 0), "enamel", 18, caps=False, colour=green)
    for a in range(0, 360, 45):
        p.box((.011, .006, .002), (sin(a) * .0333, .214, cos(a) * .0333), "ink", (0, a, 0), bevel=0)
    for s in (-1, 1):
        p.curve([(s * .056, .040, 0), (s * .076, .062, 0), (s * .0815, .100, 0), (s * .0800, .165, 0), (s * .0720, .212, 0), (s * .0500, .231, 0), (s * .036, .231, 0)], [.0095, .0095, .0090, .0085, .0085, .0085, .0085], "enamel", seg=8, steps=2, colour=green)
        p.lathe([(.0055, 0), (.0055, .003), (0, .004)], (s * .0845, .186, 0), "steel", 8, (0, 0, -90 * s), caps=False)
    # The wire that keeps the glass, the lever that lifts it, the wheel of the wick, the cap of the tank.
    p.tube([(sin(a) * .0545, .128, cos(a) * .0545) for a in range(0, 361, 30)], .0013, "steel", seg=4)
    for s in (-1, 1):
        p.tube([(s * .054, .128, 0), (s * .080, .128, 0)], .0013, "steel", seg=5)
    p.curve([(.076, .150, .006), (.084, .148, .010), (.092, .128, .010), (.090, .110, .010)], .0016, "steel", seg=5, steps=3)
    p.tube([(.026, .072, .010), (.060, .070, .024)], .0014, "steel", seg=5)
    p.lathe([(.0075, 0), (.0075, .003), (0, .0032)], (.058, .0705, .0235), "brass_dull", 10, (0, 0, -84), caps=False)
    p.lathe([(.0125, 0), (.0125, .008), (.0100, .0105), (0, .011)], (-.030, .0525, .034), "brass_dull", 12, (12, 0, 8), caps=False)
    p.curve([(-.0885, .186, 0), (-.0900, .235, .002), (-.062, .312, .003), (0, h - .003, 0), (.062, .312, -.003), (.0900, .235, -.002), (.0885, .186, 0)], .0018, "steel", seg=5, steps=3)


# -- water -----------------------------------------------------------------------------------------------------------

def pail(p, rng):
    """Twelve staves, two hoops, and a bail with a grip. 34 cm across at the top."""
    n, foot, brim, high = 12, .146, .170, .305
    for i in range(n):
        a0, a1, up = 360 * i / n, 360 * (i + 1) / n, high + rng.uniform(-.006, .006)
        s0, s1 = rng.choice(STRIPS)
        v0 = rng.random()
        paint = tone("#a5754f", rng, .16)
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        rows = [(foot, 0, 1), ((foot + brim) / 2, high / 2, 1), (brim, up - .003, 1), (brim - .003, up, 1), (brim - .014, up, 0), (brim - .017, up - .003, 0), (foot - .010, .018, 0)]
        cols = [(a0, -.0022), (a0 + 3, 0), (a1 - 3, 0), (a1, -.0022)]
        made = [[b.verts.new((sin(a) * (r + (d if o else -d)), y, cos(a) * (r + (d if o else -d)))) for a, d in cols] for r, y, o in rows]
        run = [0]
        for (r, y, _), (r2, y2, _) in zip(rows, rows[1:]):
            run.append(run[-1] + math.hypot(r2 - r, y2 - y))
        for j in range(len(rows) - 1):
            for k in range(3):
                f = b.faces.new([made[j][k], made[j][k + 1], made[j + 1][k + 1], made[j + 1][k]])
                for l, (x, y) in zip(f.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))):
                    l[uv].uv = (s0 + (s1 - s0) * (.1 + .27 * x), v0 + run[y] * METRE)
        b.normal_update()
        b.faces.ensure_lookup_table()
        if b.faces[1].normal.dot(Vector((sin(a0 + 15), 0, cos(a0 + 15)))) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "hw_lumber", place(), uv="keep", colour=paint, soft_to=50)
    p.lathe([(foot - .002, .004), (0, .004)], (0, 0, 0), "ink", 12, caps=False)
    p.lathe([(0, .018), (foot - .008, .018)], (0, 0, 0), "hw_lumber", 12, caps=False, colour="#6b4c36")
    for y, w in ((.045, .024), (.232, .026)):
        r = lambda t: foot + (brim - foot) * t / high
        p.lathe([(r(y - w / 2) - .001, y - w / 2), (r(y - w / 2) + .0028, y - w / 2 + .001), (r(y + w / 2) + .0028, y + w / 2 - .001), (r(y + w / 2) - .001, y + w / 2)], (0, 0, 0), "iron", 24, caps=False)
    for s in (-1, 1):
        p.box((.004, .070, .030), (s * (brim + .0045), .272, 0), "iron", (0, 0, -s * 4), bevel=.001)
        bolt(p, (s * (brim + .0070), .250, 0), (s, 0, 0), .0045, seg=6)
        p.tube([(s * (brim - .004), .290, 0), (s * (brim + .016), .290, 0)], .0040, "iron", seg=6)
    p.curve([(-brim - .013, .290, 0), (-brim - .011, .345, 0), (-.128, .462, 0), (-.05, .528, 0), (.05, .528, 0), (.128, .462, 0), (brim + .011, .345, 0), (brim + .013, .290, 0)], .0036, "iron", seg=6, steps=4)
    p.tube([(-.056, .5265, 0), (-.050, .5285, 0), (0, .5345, 0), (.050, .5285, 0), (.056, .5265, 0)], [.009, .0125, .0138, .0125, .009], "hw_lumber", seg=10, colour="#b98a62", _smooth=True)


def sailboat(p):
    """A toy sloop, 30 cm from stem to stern, that somebody carved: a red hull, a cream strake, two sails with wind in them."""
    red, cream, brown = "#8c2c20", "#e3d8bc", "#8a6647"
    rows, n = [], 12
    for i in range(n + 1):
        t = i / n
        z = -.148 + .300 * t
        beam = .066 * (1 - max(0, (t - .42) / .58) ** 2.3) * (.80 + .20 * min(1, t / .35))
        beam = max(beam, .0012)
        keel, rail = .004 + .040 * max(0, (t - .72) / .28) ** 2 + .008 * (1 - min(1, t / .25)), .058 + .020 * (2 * t - .75) ** 2
        half = [(0, 0), (.42, .10), (.78, .34), (.95, .66), (1, 1)]
        side = [(beam * x, keel + (rail - keel) * y) for x, y in half]
        rows.append([(-x, y, z) for x, y in side[::-1]] + [(x, y, z) for x, y in side[1:]])
    hull = lambda c: cream if c.y > .058 + .020 * (2 * (c.z + .148) / .3 - .75) ** 2 - .0025 else red
    patch(p, lambda u, v: rows[round(v * n)][round(u * 8)], 8, n, "white", hull, (0, -1, 0))
    b = [rows[0][i] for i in range(9)]
    p.mesh(b, [list(range(9))[::-1]], "white", closed=False, colour=red)
    p.box((.108, .010, .014), (0, .0690, -.1455), "white", bevel=.002, colour=cream)
    deck = lambda u, v: Vector((rows[round(v * n)][8][0] * .97 * (2 * u - 1), rows[round(v * n)][8][1] - .006, rows[round(v * n)][8][2]))
    patch(p, deck, 2, n, "white", lambda c: brown, (0, 1, 0))
    for s in (0, 8):  # the rail
        p.tube([rows[j][s] for j in range(n + 1)], .0032, "white", seg=5, colour=cream, _smooth=True)
    p.box((.052, .020, .070), (0, .066, -.045), "white", bevel=.004, taper=.86, colour=cream)
    p.box((.060, .005, .080), (0, .0775, -.045), "white", bevel=.002, colour=red)
    m = Vector((0, .055, .034))
    p.tube([m, (0, .240, .032), (0, .374, .030)], [.0050, .0042, .0026], "white", seg=8, colour=brown)
    p.tube([(0, .108, .034), (.006, .106, -.112)], [.0034, .0028], "white", seg=6, colour=brown)
    p.tube([(0, .074, .148), (0, .345, .031)], .0008, "white", seg=4, colour=cream)
    p.tube([(0, .070, -.144), (0, .370, .030)], .0008, "white", seg=4, colour=cream)

    def main(u, v):
        fall = (1 - v) ** .86
        return Vector((.006 * u * (1 - v) + .020 * math.sin(math.pi * u) * (1 - v) ** .5 * min(1, v * 4 + .25), .114 + .246 * v, .028 - .138 * u * fall))

    def jib(u, v):
        a, b_ = Vector((0, .086, .140)).lerp(Vector((0, .318, .042)), v), Vector((.004, .092, .040)).lerp(Vector((0, .318, .041)), v)
        q = a.lerp(b_, u)
        return q + Vector((.016 * math.sin(math.pi * u) * (1 - v) ** .6, 0, 0))
    for sail in (main, jib):
        patch(p, sail, 5, 6, "white", lambda c: mix(cream, "#c9b78f", max(0, noise.noise(c * 14))), (1, 0, 0))  # the kit gives it its other side
    p.box((.003, .030, .022), (0, .040, -.154), "white", bevel=0, colour=brown)
    p.tube([(0, .058, -.156), (0, .072, -.108)], .0022, "white", seg=5, colour=brown)


def axe(p, rng):
    """A felling axe left standing in the block: its edge, at the origin, is two fingers deep in the wood, and the handle
    comes up towards whoever put it there. Head 18 cm from poll to edge, handle 66."""
    up, down = Vector((0, sin(37), -cos(37))), Vector((0, -cos(37), -sin(37)))
    eye = -down * .150
    side = Vector((1, 0, 0))

    def across(d, thick, wide, shift=0, bow=0):
        """A cut through the head, d from the eye towards the edge."""
        c = eye + down * d
        out = []
        for x, y in ((-.5, .36), (-.36, .5), (.36, .5), (.5, .36), (.5, -.36), (.36, -.5), (-.36, -.5), (-.5, -.36)):
            out.append(c + side * (x * thick) + up * (y * wide + shift) - down * (bow * (2 * y) ** 2))
        return out
    p.loft([across(*q) for q in ((-.036, .029, .066), (-.034, .033, .070), (.000, .036, .070), (.030, .033, .066), (.060, .025, .072, -.002), (.100, .015, .086, -.004, .003), (.130, .0080, .100, -.006, .009))], "iron", soft=False)
    p.loft([across(*q) for q in ((.1300, .0080, .100, -.006, .009), (.150, .0009, .108, -.007, .016))], "steel", soft=False)
    shape = [(-.052, .026, .056, 0), (.04, .025, .052, 0), (.10, .0235, .038, .003), (.22, .0225, .033, .012), (.36, .0225, .033, .010), (.48, .0230, .035, -.004), (.57, .0245, .039, -.012), (.605, .0265, .050, -.020), (.622, .0240, .046, -.024)]
    grain, v0 = STRIPS[2], rng.random()
    rows = []
    for t, thick, wide, off in shape:
        c = eye + up * t - down * off
        rows.append([c + side * (cos(a) * thick / 2) + down * (sin(a) * wide / 2) for a in range(0, 360, 30)])
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in row] for row in rows]
    for i in range(len(rows) - 1):
        for k in range(12):
            f = b.faces.new([made[i][k], made[i][(k + 1) % 12], made[i + 1][(k + 1) % 12], made[i + 1][k]])
            for l, (x, y) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (grain[0] + .055 * (1 - abs(x / 6 - 1)), v0 + shape[y][0] * METRE)
    b.faces.new(made[0])
    b.faces.new(made[-1][::-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_lumber", place(), uv="keep", colour=lambda c: mix("#d3a673", "#8d6848", max(0, min(1, .35 + .9 * noise.noise(c * 9)))))


# -- the tarp --------------------------------------------------------------------------------------------------------

def tarp(p, q, W, D, corner, foot, rng):
    """A blue tarp tied out by its corners between four poles, heavy with rain: the edges are drawn in, folds run from every
    knot, and the middle hangs. Cloth and poles go into p, ropes and rings into q. corner(u, v) is the height of a corner,
    foot(x, z) the ground's."""
    start = [rng.uniform(0, 6) for _ in range(4)]

    def cloth(u, v):
        a, b = (u - .5) * 2, (v - .5) * 2
        x, z = a * W / 2 * (1 - .085 * (1 - b * b)), b * D / 2 * (1 - .115 * (1 - a * a))
        y = corner(u, v) - .17 * (1 - a * a) * (1 - b * b) - .055 * (1 - (a * b) ** 2)
        for k, (ca, cb) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            dx, dz = abs(a - ca) * W / 2, abs(b - cb) * D / 2
            d, turn = math.hypot(dx, dz), math.atan2(dz, dx)
            y += .042 * math.sin(turn * 8 + start[k]) * math.sin(2 * turn) * math.exp(-((d - .85) / .50) ** 2) * min(1, d * 1.6) ** 2
        return Vector((x, y, z))

    wet = lambda c: mix("#ffffff", "#8b979c", max(0, min(1, .45 + 1.1 * noise.noise(c * 1.3) - (c.y - 2.16) * 1.6)))
    # The rows lie closer near the edges, where the folds are.
    near = lambda t: t - .105 * math.sin(2 * math.pi * t)
    patch(p, lambda u, v: cloth(near(u), near(v)), 30, 22, "hw_tarp", wet, (0, 1, 0), lambda u, v: (near(u) * W / .6, near(v) * D / .6))
    # A hem with a cord in it.
    n = 16
    rim = [(i / n, 0) for i in range(n)] + [(1, i / n) for i in range(n)] + [(1 - i / n, 1) for i in range(n)] + [(0, 1 - i / n) for i in range(n)]
    rim = [cloth(near(u), near(v)) for u, v in rim]
    p.tube(rim + rim[:1], .0095, "hw_tarp", seg=5, colour="#7f8f97", _smooth=True)
    cord, line = "#b3a27c", "#6d6350"
    for u in (0, 1):
        for v in (0, 1):
            su, sv = 1 - 2 * u, 1 - 2 * v
            # Another two layers where it is pulled, sewn on; the ring goes through all of them.
            for lift in (-.007, .007):
                patch(p, lambda s, t: cloth(u + su * .105 * s, v + sv * .150 * t * (1 - .85 * s)) + Vector((0, lift, 0)), 4, 4, "hw_tarp", lambda c: "#71828b", (0, lift, 0))
            eye = cloth(u + su * .017, v + sv * .024)
            q.lathe([(.010, -.009), (.018, -.0085), (.019, 0), (.018, .0085), (.010, .009), (.009, 0), (.010, -.009)], tuple(eye), "brass_dull", 12, caps=False)
            x, y, z = cloth(u, v)
            px, pz = x * 1.03 - su * .02, z * 1.045 - sv * .02
            base = Vector((px * 1.012, foot(px * 1.012, pz * 1.02) - .25, pz * 1.02))
            head = Vector((px, y + .13, pz))
            p.tube([base, base.lerp(head, .5) + Vector((su * .012, 0, sv * .010)), head], [.038, .034, .028], "hw_bark", seg=10, _smooth=True)
            p.lathe([(.0285, 0), (.0270, .004), (0, .0045)], tuple(head), "hw_wood_end", 10, caps=False, colour="#8d7c66")
            # Four turns about the pole, and out to the ring and back.
            knot = Vector((px, y + .035, pz))
            q.lathe([(.029, -.016), (.0385, -.0105), (.0335, -.0052), (.0390, 0), (.0335, .0052), (.0385, .0105), (.029, .016)], tuple(knot), "soft", 12, caps=False, colour=cord)
            way = Vector((knot.x - eye.x, 0, knot.z - eye.z)).normalized()
            turned = Vector((way.z, 0, -way.x))
            for s in (-1, 1):
                q.curve([knot + turned * (.034 * s) - way * .006, knot.lerp(eye, .55) + turned * (.011 * s) - Vector((0, .004, 0)), eye - way * .012 + Vector((0, .006 * s, 0))], .0042, "soft", seg=4, steps=2, colour=cord)
            q.curve([knot - way * .036, knot - way * .052 - Vector((0, .05, 0)) + turned * .008, knot - way * .046 - Vector((0, .13, 0)) + turned * .012], [.0042, .0042, .0035], "soft", seg=4, steps=2, colour=cord)
            # And away to a peg, with a wooden slide to draw it tight.
            gx, gz = px - su * .55, pz - sv * .65
            peg = Vector((gx, foot(gx, gz) + .055, gz))
            top = knot - way * -.034
            q.tube([top, top.lerp(peg, .5) - Vector((0, .012, 0)), peg], .0040, "soft", seg=5, colour=line)
            slide = top.lerp(peg, .62) - Vector((0, .010, 0))
            along = (peg - top).normalized()
            lumber(q, slide - along * .032, slide + along * .032, turned, .022, .011, rng, "#a77f59", edge=.002)
            q.tube([slide - along * .024 + turned * .009, slide + along * .10 + turned * .012, peg + turned * .006], .0034, "soft", seg=5, colour=line)
            q.lathe([(.004, -.012), (.0105, -.006), (.0105, .004), (.004, .010)], tuple(peg), "soft", 8, (24, 0, 18), colour=line)
            yield gx, foot(gx, gz), gz, u, v


# -- what has come down ------------------------------------------------------------------------------------------------

def felled(p, line, radii, rng, sawn=(True, True), stubs=(), worn=(), mossy=.5, n=18, steps=14):
    """The trunk of a small fir on its side, along points of its middle. stubs: (how far along, degrees round from the
    top, how long). worn: how far along people sit, where the bark has gone."""
    pts, rr = through(line, radii, max(1, steps // (len(line) - 1)))
    seed, m = rng.uniform(0, 90), len(pts)
    runs = [0]
    for a, b in zip(pts, pts[1:]):
        runs.append(runs[-1] + (b - a).length)
    long = runs[-1]
    rings = []
    for i, (q, r) in enumerate(zip(pts, rr)):
        way = (pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized()
        side = Vector((way.z, 0, -way.x)).normalized()
        up = way.cross(side)
        up = up if up.y > 0 else -up
        ring = []
        for k in range(n + 1):
            a = 360 * (k % n) / n
            e = 1 + .10 * noise.noise(Vector((cos(a) * 1.4 + seed, sin(a) * 1.4, runs[i] * 1.1))) + .035 * noise.noise(Vector((cos(a) * 4, sin(a) * 4 + seed, runs[i] * 2.6)))
            for at in worn:  # sat flat
                e -= .085 * math.exp(-((runs[i] / long - at) * long / .26) ** 2) * max(0, cos(a)) ** 4
            ring.append(q + (up * cos(a) + side * sin(a)) * r * e)
        rings.append((ring, q, way, side, up, r))

    def paint(c):
        i = min(range(m), key=lambda j: (pts[j] - c).length_squared)
        high = (c - pts[i]).normalized().y
        green = max(0, min(1, (mossy - .5) * 2 + .8 * high - .25 + 1.4 * noise.noise(c * 2.6 + Vector((seed, 0, 0)))))
        rub = max([math.exp(-((runs[i] / long - at) * long / .30) ** 2) * max(0, high) ** 2 for at in worn] or [0])
        return mix(mix("#c4b29c", "#94a05c", green * (1 - rub)), "#ead0aa", rub * .85)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in ring[0][:n]] for ring in rings]
    for i in range(m - 1):
        for k in range(n):
            f = b.faces.new([made[i][k], made[i][(k + 1) % n], made[i + 1][(k + 1) % n], made[i + 1][k]])
            for l, (x, y) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (x / n, runs[y] / 1.15)
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    b.normal_update()
    if sum(f.normal.dot(f.calc_center_median() - pts[min(range(m), key=lambda j: (pts[j] - f.calc_center_median()).length_squared)]) for f in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_old_fir", place(), uv="keep", colour=paint, soft_to=80)
    for i, out, cut in ((0, -1, sawn[0]), (m - 1, 1, sawn[1])):
        ring, q, way, side, up, r = rings[i]
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        # The saw left a lip of bark; a broken end goes in to the rot.
        rows = [(1, 0), (.93, .004 if cut else -.03), (.5, .006 if cut else -.10), (0, .004 if cut else -.16)]
        made = [[b.verts.new(q + (c - q) * k + way * out * d) for c in ring[:n]] if k else [b.verts.new(q + way * out * d)] for k, d in rows]
        for lo, hi, k0, k1 in zip(made, made[1:], rows, rows[1:]):
            for k in range(n):
                j = (k + 1) % n
                corners = [(lo[k], k, k0[0]), (lo[j], j, k0[0]), (hi[j], j, k1[0]), (hi[k], k, k1[0])] if len(hi) > 1 else [(lo[k], k, k0[0]), (lo[j], j, k0[0]), (hi[0], k, 0)]
                f = b.faces.new([c[0] for c in corners])
                for l, (_, h, s) in zip(f.loops, corners):
                    l[uv].uv = (.5 + .425 * s * cos(360 * h / n), .5 + .425 * s * sin(360 * h / n))
        b.normal_update()
        if sum((f.normal for f in b.faces), Vector()).dot(way) * out < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "hw_wood_end", place(), uv="keep", colour="#c9b494" if cut else "#5d4634", soft_to=60)
    for t, a, high in stubs:
        i = round(t * (m - 1))
        ring, q, way, side, up, r = rings[i]
        out = (up * cos(a) + side * sin(a) + way * .35).normalized()
        root = q + out * r * .70
        w = .030 + .016 * rng.random()
        tip = root + out * (r * .30 + high)
        p.tube([root, q + out * r * 1.04, root.lerp(tip, .7), tip], [w * 1.55, w * 1.12, w * .92, w * .78], "hw_old_fir", seg=8, _smooth=True, colour="#a8937c", caps=False)
        turn = Matrix.Translation(tip) @ Vector((0, 1, 0)).rotation_difference(out).to_matrix().to_4x4()
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        lay = [(w * .79, -.001), (w * .5, .006), (w * .2, .020)]
        made = [[b.verts.new((cos(k * 45) * x, y + .016 * noise.noise(Vector((k * 1.3, seed + y * 90, t * 9))), sin(k * 45) * x)) for k in range(8)] for x, y in lay]
        for lo, hi in zip(made, made[1:]):
            for k in range(8):
                b.faces.new([lo[k], hi[k], hi[(k + 1) % 8], lo[(k + 1) % 8]])
        b.faces.new(made[-1][::-1])
        for f in b.faces:
            for l in f.loops:
                l[uv].uv = (.3 + l.vert.co.x * 4, .4 + l.vert.co.z * 4)
        b.normal_update()
        if sum((f.normal for f in b.faces), Vector()).y < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "hw_wood_split", turn, uv="keep", colour="#b89a78", smooth=False)


def stump(p, ground, rng, high=.52, r=.50):
    """What is left of one that was cut by hand long ago: roots that run out into the ground, and a top the rain has eaten."""
    n, seed = 28, rng.uniform(0, 90)
    roots = [(360 * i / 6 + rng.uniform(-16, 16), rng.uniform(.6, 1.2)) for i in range(6)]

    def ring(y, k=1):
        out = []
        for i in range(n):
            a = 360 * i / n
            e = sum(s * math.exp(-(((a - b + 180) % 360 - 180) / 16) ** 2) for b, s in roots)
            w = r * (1 + .12 * noise.noise(Vector((sin(a) * 2 + seed, y * .8, cos(a) * 2))) + .18 * math.exp(-max(0, y) / .30)) + .46 * e * math.exp(-max(0, y) / .13) ** 1.5
            out.append((sin(a) * w * k, y, cos(a) * w * k))
        return out
    cut = lambda i: high + .045 * noise.noise(Vector((sin(360 * i / n) * 1.3, seed, cos(360 * i / n) * 1.3))) + (.035 if i % n < n * .4 else 0)
    rows = [ring(y) for y in (-.16, 0, .05, .12, .24, .40)]
    rows.append([(x, cut(i), z) for i, (x, _, z) in enumerate(ring(high))])
    mossy = lambda c: mix("#a8967f", "#8f9c58", max(0, min(1, (c.y - .16) * 2.0 + 1.3 * noise.noise(c * 2.2 + Vector((seed, 0, 0))))))
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(n):
            k = (i + 1) % n
            f = b.faces.new([made[j][i], made[j + 1][i], made[j + 1][k], made[j][k]])
            for l, (x, y) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uv].uv = (x / n * 2, rows[y][0][1] / 1.1)
    b.normal_update()
    if sum(f.normal.dot(Vector((f.calc_center_median().x, 0, f.calc_center_median().z))) for f in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_old_fir", place(), uv="keep", colour=mossy, soft_to=60)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    lay = [(1, 0), (.90, -.012), (.66, -.022), (.40, -.045), (.20, -.062)]
    made = [[b.verts.new((x * k, y * (.7 + .3 * k) + high * .3 * (1 - k) + d + .014 * noise.noise(Vector((x * k * 5, seed, z * k * 5))) * (k < 1), z * k)) for x, y, z in rows[-1]] for k, d in lay]
    for j in range(len(lay) - 1):
        for i in range(n):
            k = (i + 1) % n
            f = b.faces.new([made[j][i], made[j][k], made[j + 1][k], made[j + 1][i]])
            for l, (x, y) in zip(f.loops, ((i, j), (k, j), (k, j + 1), (i, j + 1))):
                l[uv].uv = (.5 + .42 * lay[y][0] * cos(360 * x / n), .5 + .42 * lay[y][0] * sin(360 * x / n))
    f = b.faces.new(made[-1])
    for l in f.loops:
        l[uv].uv = (.5 + l.vert.co.x * .8, .5 + l.vert.co.z * .8)
    b.normal_update()
    if sum((f.normal for f in b.faces), Vector()).y < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_wood_end", place(), uv="keep", soft_to=50,
            colour=lambda c: mix(mix("#9d8c75", "#4b3a2c", max(0, min(1, 1 - math.hypot(c.x, c.z) / r * 1.6))), "#8f9c58", max(0, min(.9, -.1 + 1.5 * noise.noise(c * 3.1 + Vector((0, 0, seed)))))))


def stone(p, at, size, yaw, rng, mat="hw_pebble", colour="#ffffff", detail=3, cuts=13):
    """A stone out of a stream: broken flat on a few sides once, and rounded since. size: half of it, along its axes."""
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=detail, radius=1)
    planes = []
    for _ in range(cuts):
        d = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        planes.append((d, rng.uniform(.60, .84)))
    off = Vector([rng.uniform(0, 90) for _ in range(3)])
    for v in b.verts:
        q = v.co.copy()
        q *= 1 + .16 * noise.noise(q * .9 + off)
        for d, c in planes:
            far = q.dot(d) - c
            if far > 0:
                q -= d * far
        q *= 1 + .05 * noise.noise(q * 3.2 + off) + .022 * noise.noise(q * 8 + off)
        v.co = Vector((q.x * size[0], q.y * size[1], q.z * size[2]))
    p._take(b, mat, place(at, (rng.uniform(-6, 6), yaw, rng.uniform(-6, 6))), colour=colour, soft_to=24)


def billet(p, a, b, r, start, stop, rng, n=9):
    """Split firewood from a to b: the bark from start to stop, in degrees round from the top, and the clean faces between."""
    a, b = Vector(a), Vector(b)
    way = (b - a).normalized()
    side = Vector((way.z, 0, -way.x)).normalized()
    up = way.cross(side)
    up = up if up.y > 0 else -up
    long, seed, v0 = (b - a).length, rng.uniform(0, 90), rng.uniform(0, .2)
    arc = [start + (stop - start) * i / n for i in range(n + 1)]
    ring = lambda q, k=1: [q + (up * cos(d) + side * sin(d)) * r * k * (1 + .13 * noise.noise(Vector((cos(d) * 1.5, sin(d) * 1.5, seed)))) for d in arc]
    lo, hi = ring(a), ring(b)
    heart = [a + up * rng.uniform(-.004, .004), b + up * rng.uniform(-.006, .006)]

    def skin(mat, quads, out, **k):
        s = bmesh.new()
        uv = s.loops.layers.uv.new("UVMap")
        for corners, uvs in quads:
            f = s.faces.new([s.verts.new(c) for c in corners])
            for l, t in zip(f.loops, uvs):
                l[uv].uv = t
        s.normal_update()
        for f in s.faces:
            if f.normal.dot(out(f.calc_center_median())) < 0:
                f.normal_flip()
        bmesh.ops.remove_doubles(s, verts=s.verts[:], dist=1e-6)
        p._take(s, mat, place(), uv="keep", soft_to=50, **k)
    mid = (a + b) / 2
    round_ = lambda c: (c - mid) - way * (c - mid).dot(way)
    skin("hw_bark", [((lo[i], lo[i + 1], hi[i + 1], hi[i]), [(x, y) for x, y in ((i * .035, 0), (i * .035 + .035, 0), (i * .035 + .035, long * 2), (i * .035, long * 2))]) for i in range(n)], round_)
    flat = []
    s0, s1 = rng.choice(STRIPS)
    m = 4  # split wood is not planed: the face twists and dips along the grain
    for edge in ((0, -1) if stop - start < 178 else (0, -1)):
        line = lambda t: (lo[edge].lerp(hi[edge], t), heart[0].lerp(heart[1], t) + up * .010 * noise.noise(Vector((t * 2.3, seed, edge))) * math.sin(math.pi * t))
        for j in range(m):
            (p0, c0), (p1, c1) = line(j / m), line((j + 1) / m)
            v1, v2, half = v0 * 5 + j / m * long * METRE, v0 * 5 + (j + 1) / m * long * METRE, (s0 + s1) / 2
            rim = s0 if edge == 0 else s1
            flat.append(((p0, c0, c1, p1), ((rim, v1), (half, v1), (half, v2), (rim, v2))))
    middle = sum(lo + hi, Vector()) / (2 * n + 2)
    skin("hw_lumber", flat, lambda c: c - middle, colour="#e2bd8c")
    for row, h, out in ((lo, heart[0], -way), (hi, heart[1], way)):
        skin("hw_wood_end", [((row[i], row[i + 1], h), ((.5 + .41 * cos(arc[i]), .5 + .41 * sin(arc[i])), (.5 + .41 * cos(arc[i + 1]), .5 + .41 * sin(arc[i + 1])), (.5, .5))) for i in range(n)], lambda c, o=out: o)


def round_log(p, r, high, rng, n=26):
    """A round of firewood on its end, sawn at both."""
    seed = rng.uniform(0, 90)
    out = [1 + .075 * noise.noise(Vector((cos(360 * i / n) * 1.6, sin(360 * i / n) * 1.6, seed))) + .02 * noise.noise(Vector((cos(360 * i / n) * 6, sin(360 * i / n) * 6, seed))) for i in range(n)]
    ring = lambda y, k: [(cos(360 * i / n) * r * k * out[i], y, sin(360 * i / n) * r * k * out[i]) for i in range(n)]
    rows = [ring(y, k) for y, k in ((0, 1.03), (high * .5, .985), (high, 1))]
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in row] for row in rows]
    for j in range(2):
        for i in range(n):
            f = b.faces.new([made[j][i], made[j + 1][i], made[j + 1][(i + 1) % n], made[j][(i + 1) % n]])
            for l, (x, y) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uv].uv = (x / n * round(2 * math.pi * r / .24) * .5, rows[y][0][1] / .5)
    p._take(b, "hw_bark", place(), uv="keep", soft_to=60)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    for row, way in ((rows[0][::1], -1), (rows[-1], 1)):
        f = b.faces.new([b.verts.new(q) for q in row])
        f.normal_update()
        if f.normal.y * way < 0:
            f.normal_flip()
        for l in f.loops:
            l[uv].uv = (.5 + l.vert.co.x / r * .385, .5 + l.vert.co.z / r * .385)
    p._take(b, "hw_wood_end", place(), uv="keep")


def reeds(p, at, floor, rng, blades=17, heads=4):
    """Reeds with their feet in the water: long leaves that bend over at the top, and a few brown heads among them."""
    x0, z0 = at
    bend = lambda foot: lambda c: min(1, max(0, c.y - foot.y) / .9) * .5
    for i in range(blades + heads):
        a, d, high = rng.uniform(0, 360), .20 * math.sqrt(rng.random()), rng.uniform(.55, 1.0)
        x, z = x0 + sin(a) * d * 1.5, z0 + cos(a) * d
        foot, lean = Vector((x, floor(x, z) - .04, z)), a + rng.uniform(-50, 50)
        way, side, fall = Vector((sin(lean), 0, cos(lean))), Vector((cos(lean), 0, -sin(lean))), rng.uniform(.10, .42)
        if i < blades:
            w, old = rng.uniform(.009, .014), rng.random()
            tint = mix("#c8bd72", "#f0d29a", old) if old > .45 else mix("#8f9f60", "#b5b06c", old * 2)
            spine = lambda v: foot + Vector((0, high * (v - .22 * fall * v ** 4), 0)) + way * (high * fall * v ** 2.4)
            patch(p, lambda u, v: spine(v) + side * ((u - .5) * 2 * w * (1 - v ** 2.5) * (.7 + .6 * v)), 1, 5, "leaf", lambda c, f=foot, t=tint: mix("#4a4030", t, max(0, min(1, (c.y - f.y) * 4))), way, sway=bend(foot))
        else:
            top = foot + Vector((0, high * 1.12, 0)) + way * (high * .10)
            p.tube([foot, foot.lerp(top, .5) - way * .01, top], [.0042, .0036, .0016], "leaf", seg=4, colour="#b9ab6c", caps=False, sway=bend(foot))
            t = (top - foot).normalized()
            p.tube([top - t * q for q in (.235, .225, .16, .100, .090)], [.003, .0095, .0108, .0095, .003], "leaf", seg=7, colour="#6b4022", caps=False, _smooth=True, sway=bend(foot))


def cushion(p, at, out, wide, high, rng, colour="#ffffff", n=9):
    """A cushion of moss on whatever is there: a low dome whose edge goes under the bark."""
    out = Vector(out).normalized()
    side = out.orthogonal().normalized()
    fore, at, seed = out.cross(side), Vector(at), rng.uniform(0, 90)
    rows = []
    for k, y in ((1, -.30), (.88, .42), (.50, .92)):
        row = []
        for i in range(n):
            a = 360 * i / n
            w = wide * k * (1 + .38 * noise.noise(Vector((cos(a) * 1.3 + seed, sin(a) * 1.3, 0))))
            row.append(at + (side * cos(a) + fore * sin(a)) * w + out * high * (y + .34 * noise.noise(Vector((cos(a) * 2.4 * k, sin(a) * 2.4 * k, seed)))))
        rows.append(row)
    b = bmesh.new()
    made = [[b.verts.new(q) for q in row] for row in rows]
    for lo, hi in zip(made, made[1:]):
        for i in range(n):
            b.faces.new([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]])
    b.faces.new(made[-1])
    b.normal_update()
    if sum((f.normal for f in b.faces), Vector()).dot(out) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_cushion", place(), colour=lambda c: tuple(v * (.62 + .60 * max(0, min(1, (c - at).dot(out) / high))) for v in rgb(colour)), soft_to=89)


# -- buildings ---------------------------------------------------------------------------------------------------------

def siding(p, corner, along, out, name, hole=None, turned=False):
    """Clapboards, each hanging a finger over the one below, as boards.py has them: name is the wall's name there. hole: from,
    to, lowest, highest. turned: the wall is the other's image in a mirror, and begins at its far end."""
    corner, along, out = Vector(corner), Vector(along).normalized(), Vector(out).normalized()
    long = boards.LONG[name]
    sheets = {1: bmesh.new(), .30: bmesh.new()}  # the under side of a lap is always in the dark
    place_ = lambda s, y, d: corner + along * (long - s if turned else s) + Vector((0, y, 0)) + out * d
    for j, a, c, sag0, sag1 in boards.boards(name):
        y0, y1 = boards.LOW + j * boards.ROW, boards.LOW + (j + 1) * boards.ROW
        drop = lambda s: y0 - boards.LAP + sag0 + (sag1 - sag0) * (s - a) / (c - a)
        spans = [(a, c - (.003 if c < long else 0))]
        if hole and y0 < hole[3] - .01 and y1 > hole[2] + .01:
            spans = [(a, min(spans[0][1], hole[0])), (max(a, hole[1]), spans[0][1])]
        for s0, s1 in spans:
            if s1 - s0 < .02:
                continue
            face = [(s0, drop(s0), .032), (s1, drop(s1), .032), (s1, y1, .008), (s0, y1, .008)]
            lip = [(s0, drop(s0), .003), (s1, drop(s1), .003), face[1], face[0]]
            for corners, k, look in ((face, 1, out), (lip, .30, Vector((0, -1, 0)))):
                b = sheets[k]
                uv = b.loops.layers.uv.verify()
                f = b.faces.new([b.verts.new(place_(*t)) for t in corners])
                for l, (s, y, _) in zip(f.loops, corners):
                    l[uv].uv = boards.on(name, s, y)
                f.normal_update()
                if f.normal.dot(look) < 0:
                    f.normal_flip()
    for k, b in sheets.items():
        p._take(b, "hw_cabin", place(), uv="keep", colour=(k, k, k), smooth=False)


def shack(p, rng):
    """The shack's walls, door and window anew, under the roof and the gables it came with. The front is +z."""
    X, Z0, Z1, low, high = 1.75, -3.14, 2.85, .13, 2.76
    trim = "#625d54"
    door = boards.DOOR
    corner = iter(range(99))
    # Seen from the front, the door is on the right, which is -x.
    siding(p, (-X, 0, Z1), (1, 0, 0), (0, 0, 1), "front", door)
    siding(p, (-X, 0, Z0), (1, 0, 0), (0, 0, -1), "front")
    long = Z1 - Z0
    w0, w1, *w = boards.WINDOW
    siding(p, (X, 0, Z0), (0, 0, 1), (1, 0, 0), "side", boards.WINDOW)
    siding(p, (-X, 0, Z0), (0, 0, 1), (-1, 0, 0), "side", boards.WINDOW, True)
    holes = {1: (w0, w1, *w), -1: (long - w1, long - w0, *w)}

    def post(x0, z0, y1, wide, thick, out):
        """One that stands on the ground, and is as damp as the wall. No two that are near each other are the same."""
        n, across, foot = next(corner), Vector((out[2], 0, out[0])), Vector((x0, 0, z0))
        lumber(p, (x0, .01, z0), (x0, y1, z0), out, wide, thick, rng, mat="hw_cabin", paint=lambda q: (1, 1, 1),
               spot=lambda q: boards.on_post(n, max(-.5, min(.5, (q - foot).dot(across) / wide)), q.y))
    # Corner posts, the sill, the plate under the eaves.
    for x in (-1, 1):
        for z, o in ((Z0, -1), (Z1, 1)):
            post(x * (X - .030), z + o * .038, high + .02, .150, .032, (0, 0, o))
            post(x * (X + .038), z - o * .046, high + .02, .150, .032, (x, 0, 0))
        lumber(p, (x * (X + .02), .065, Z0), (x * (X + .02), .065, Z1), (x, 0, 0), .13, .05, rng, "#3f3a2c")
        lumber(p, (x * (X + .03), high + .07, Z0 - .06), (x * (X + .03), high + .07, Z1 + .06), (x, 0, 0), .15, .06, rng, trim)
    for z, o in ((Z0, -1), (Z1, 1)):
        lumber(p, (-X, .065, z + o * .02), (X, .065, z + o * .02), (0, 0, o), .13, .05, rng, "#3f3a2c")
        lumber(p, (-X - .06, high + .07, z + o * .03), (X + .06, high + .07, z + o * .03), (0, 0, o), .15, .06, rng, trim)
    # The door: seven boards that were red, between two jambs and a head, on two long straps.
    d0, d1, top = -X + door[0] + .07, -X + door[1] - .07, 2.20
    n = 7
    w = (d1 - d0) / n
    p.box((d1 - d0 + .14, top, .02), ((d0 + d1) / 2, top / 2 + .08, Z1 - .075), "ink", bevel=0)
    for i in range(n):
        x = d0 + w * (i + .5)
        lumber(p, (x, .165 + rng.uniform(0, .008), Z1 - .040), (x, top, Z1 - .040), (0, 0, 1), w - .004, .032, rng, edge=.004, mat="hw_cabin", paint=lambda q: (1, 1, 1),
               spot=lambda q: boards.on("door", q.x + X, q.y))
    for x in (d0 - .045, d1 + .045):
        post(x, Z1 + .012, top + .01, .092, .060, (0, 0, 1))
    lumber(p, (d0 - .125, top + .082, Z1 + .016), (d1 + .125, top + .082, Z1 + .012), (0, 0, 1), .152, .061, rng, trim)
    lumber(p, (d0 - .09, .145, Z1 + .030), (d1 + .09, .145, Z1 + .030), (0, 1, 0), .13, .034, rng, "#5b5143")
    F = Z1 - .022
    for y in (.52, 1.86):
        shape = [(d0 - .01, y - .026), (d0 + .50, y - .013), (d0 + .53, y - .024), (d0 + .575, y), (d0 + .53, y + .024), (d0 + .50, y + .013), (d0 - .01, y + .026)]
        p.plate(shape, .005, (0, 0, F), "iron")
        p.cyl(.011, .085, (d0 - .006, y - .042, F + .008), "iron", seg=8)
        for x in (.05, .19, .33, .47):
            bolt(p, (d0 + x, y, F + .004), (0, 0, 1), .0085, seg=6)
    h = d1 - .085
    p.plate([(h - .026, 1.02), (h + .026, 1.02), (h + .032, 1.05), (h + .026, 1.22), (h, 1.245), (h - .026, 1.22), (h - .032, 1.05)], .005, (0, 0, F), "iron")
    p.lathe([(.016, 0), (.014, .012), (0, .016)], (h, 1.185, F + .004), "iron", 10, (90, 0, 0), caps=False)
    p.tube([(h + sin(a) * .040, 1.146 + cos(a) * .040, F + .016 + .010 * (1 - cos(a)) * .5) for a in range(0, 361, 24)], .0058, "iron", seg=6)
    p.lathe([(.0065, 0), (.0065, .001), (0, .001)], (h, 1.06, F + .0055), "ink", 8, (90, 0, 0), caps=False)
    for x in (-1.35, .16):  # what holds the porch roof
        lumber(p, (x, 1.76, Z1 + .060), (x, 2.70, Z1 + .060), (0, 0, 1), .078, .070, rng, trim)
        lumber(p, (x, 2.727, Z1 + .056), (x, 2.387, Z1 + .533), (0, .815, .58), .066, .066, rng, trim)
        lumber(p, (x, 2.17, Z1 + .070), (x, 2.50, Z1 + .395), (0, .70, -.71), .054, .054, rng, trim)
    # A window on either side: two panes over two, a sill, and nobody in.
    for s in (-1, 1):
        z0, z1 = Z0 + holes[s][0], Z0 + holes[s][1]
        x, y0, y1 = s * X, holes[s][2], holes[s][3]
        m = (z0 + z1) / 2
        p.box((.012, y1 - y0, z1 - z0), (x - s * .050, (y0 + y1) / 2, m), "ink", bevel=0)
        for z in (z0 - .015, z1 + .015):
            lumber(p, (x + s * .016, y0 - .02, z), (x + s * .016, y1 + .03, z), (s, 0, 0), .090, .050, rng, trim)
        lumber(p, (x + s * .020, y1 + .060, z0 - .085), (x + s * .020, y1 + .060, z1 + .085), (s, 0, 0), .116, .060, rng, trim)
        lumber(p, (x + s * .012, y0 - .085, z0 - .060), (x + s * .012, y0 - .085, z1 + .060), (s, 0, 0), .110, .040, rng, trim)
        lumber(p, (x + s * .035, y0 - .020, z0 - .090), (x + s * .035, y0 - .020, z1 + .090), (s * .12, 1, 0), .130, .034, rng, trim)
        for z in (z0 + .048, z1 - .048):
            lumber(p, (x - s * .024, y0, z), (x - s * .024, y1, z), (s, 0, 0), .040, .036, rng, "#c9bfa8", edge=.003)
        for y, w in ((y0 + .025, .05), ((y0 + y1) / 2, .045), (y1 - .022, .044)):
            lumber(p, (x - s * .022, y, z0 + .03), (x - s * .022, y, z1 - .03), (s, 0, 0), w, .036, rng, "#c9bfa8", edge=.003)
        lumber(p, (x - s * .028, y0, m), (x - s * .028, y1, m), (s, 0, 0), .024, .026, rng, "#c9bfa8", edge=.003)


def kiosk(p, K, rng):
    """The notice board: four posts, a panel of boards between them, and a roof of split shakes. It faces +z."""
    brown, pole = "#8d6a4e", "#96714f"
    for x in (-.64, .64):
        for z in (-.062, .068):
            x_, z_ = x * K, z * K
            p.tube([(x_, -.12, z_), (x_ + .004, .9, z_ + .003), (x_, 1.93 * K, z_)], [.060, .057, .054], "cedar_wood", seg=14, colour="#c9a88a", _smooth=True)
        for y in (.57, 1.155):
            bolt(p, (x * K, y * K, .068 * K + .056), (0, 0, 1), .012)
    # The panel, and what frames it.
    for i in range(6):
        y = (.415 + i * .167) * K
        lumber(p, (-.585 * K, y, .005 * K), (.585 * K, y, .005 * K), (0, 0, 1), .196, .030, rng, brown, 2, edge=.004)
    for y in (.345, 1.385):
        lumber(p, (-.60 * K, y * K, .010 * K), (.60 * K, y * K, .010 * K), (0, 0, 1), .085, .062, rng, STAIN)
    for y in (.62, 1.16):
        lumber(p, (-.58 * K, y * K, -.022 * K), (.58 * K, y * K, -.022 * K), (0, 0, -1), .10, .034, rng, STAIN)
    # The name, over the rest; the map; two boxes for papers.
    lumber(p, (-.52 * K, 1.300 * K, .032 * K), (.52 * K, 1.300 * K, .032 * K), (0, 0, 1), .150, .026, rng, STAIN, edge=.006)
    p.card(1.205, .134, (0, 1.300 * K, .032 * K + .0165), "hw_board_x", uv_box=(0, .8890, 1, 1))
    m = (-.375 * K, .925 * K)
    p.box((.430, .535, .012), (*m, .017 * K + .010), "hw_lumber", bevel=.002, colour=STAIN)
    p.card(.385, .486, (*m, .017 * K + .0195), "hw_board_x", uv_box=(.002, .0125, .6855, .8770))
    for s in (-1, 1):
        for t in (-1, 1):
            p.lathe([(.0075, -.002), (.0065, .003), (0, .005)], (m[0] + s * .176, m[1] + t * .226, .017 * K + .0190), "brass_dull", 8, (90, 0, 0), caps=False)
    for x in (-.475, -.270):
        x, y, z = x * K, .505 * K, .017 * K + .009
        for s in (-1, 1):
            p.box((.012, .190, .078), (x + s * .074, y, z + .039), "hw_lumber", bevel=.0015, colour=brown)
        p.box((.138, .150, .012), (x, y - .020, z + .072), "hw_lumber", bevel=.0015, colour=brown)
        p.box((.138, .012, .075), (x, y - .089, z + .037), "hw_lumber", bevel=0, colour=brown)
        lumber(p, (x - .092, y + .098, z + .050), (x + .092, y + .098, z + .050), (0, .88, .47), .116, .014, rng, "#a37b58", edge=.003)
        p.box((.112, .150, .024), (x, y - .009, z + .036), "white", (-4, 0, 0), bevel=0, colour="#d8ccb0")  # leaflets
    # The roof: plates on the posts, rafters, a ridge, boards, and shakes over them.
    ridge, eave, reach, L = 1.985 * K, 1.565 * K, .640 * K, .760 * K
    slope = Vector((0, ridge - eave, reach))
    fall = -Vector((0, ridge - eave, -reach)).normalized()
    for s in (-1, 1):
        lumber(p, (-.70 * K, 1.735 * K - .02, s * .185 * K), (.70 * K, 1.735 * K - .02, s * .185 * K), (0, 0, s), .10, .040, rng, brown)
    for x in (-.64, .64):
        lumber(p, (x * K, 1.700 * K - .03, -.36 * K), (x * K, 1.700 * K - .03, .36 * K), (1, 0, 0), .10, .050, rng, brown)
    lumber(p, (-L + .02, ridge - .075, 0), (L - .02, ridge - .075, 0), (0, 0, 1), .11, .036, rng, brown)
    for s in (-1, 1):
        down, out = Vector((0, eave - ridge, s * reach)), Vector((0, reach, s * (ridge - eave))).normalized()
        long = down.length
        down.normalize()
        for i in range(5):
            x = (-.70 + .35 * i) * K
            a = Vector((x, ridge - .042, 0)) - out * .004
            lumber(p, a, a + down * (long - .02), out, .036, .062, rng, brown, edge=.003)
        # The boards the shakes are nailed to, as one sees them from beneath.
        for i in range(4):
            a = Vector((0, ridge + .004, 0)) + down * (long * (i + .5) / 4)
            lumber(p, a - Vector((L - .015, 0, 0)), a + Vector((L - .015, 0, 0)), out, long / 4 - .003, .014, rng, "#7d6049", edge=.002)
        rows, n = 7, 13
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        table = {}
        for j in range(rows):
            x = -L
            cuts = [-L]
            while cuts[-1] < L - .10:
                cuts.append(cuts[-1] + rng.uniform(.085, .175))
            cuts[-1] = L
            for x0, x1 in zip(cuts, cuts[1:]):
                t0, t1 = long * j / rows - .02 * (j == 0), long * (j + 1) / rows + .018 + rng.uniform(-.010, .012)
                q = lambda x, t, d: Vector((x, ridge + .012, 0)) + down * t + out * d
                top, end = .004, .021 + rng.uniform(-.003, .004)
                g = .0025
                pts = [q(x0 + g, t0, top), q(x1 - g, t0, top), q(x1 - g, t1, end), q(x0 + g, t1 + rng.uniform(-.004, .004), end), q(x1 - g, t1, end - .012), q(x0 + g, t1, end - .012)]
                s0, s1 = rng.choice(STRIPS)
                v0 = rng.random()
                k = min(1, (x1 - x0) / .14)
                shade = mix("#9a8f82", "#6f6a55", rng.random())
                shade = mix(shade, "#76824a", max(0, min(.85, -.05 + 1.3 * noise.noise(Vector((x0 * 1.6, j * .5, s * 4 + 2))) + .05 * j)))
                shade = tuple(v * rng.uniform(.82, 1.12) for v in shade)
                for f_, dark in (((0, 1, 2, 3), 1), ((3, 2, 4, 5), .5), ((0, 3, 5), .5), ((1, 4, 2), .5)):
                    vs = [b.verts.new(pts[i]) for i in f_]
                    f = b.faces.new(vs)
                    f.normal_update()
                    want = out if f_ == (0, 1, 2, 3) else down if f_ == (3, 2, 4, 5) else Vector((-1 if f_ == (0, 3, 5) else 1, 0, 0))
                    if f.normal.dot(want) < 0:
                        f.normal_flip()
                    for l in f.loops:
                        w = l.vert.co
                        l[uv].uv = (s0 + (s1 - s0) * (w.x - x0) / (x1 - x0) * k, v0 + (w - Vector((0, ridge, 0))).dot(down) * METRE)
                        table[tuple(w)] = tuple(v * dark for v in shade) if dark == 1 or tuple(w) not in table else table[tuple(w)]
        p._take(b, "hw_lumber", place(), uv="keep", colour=lambda c: table[tuple(c)], smooth=False)
        # The board up the gable's edge, at both ends.
        for x in (-1, 1):
            a = Vector((x * (L + .004), ridge - .030, 0))
            lumber(p, a, a + down * (long + .01), (x, 0, 0), .095, .024, rng, brown, edge=.003)
    lumber(p, (-L - .02, ridge + .021, .042), (L + .02, ridge + .021, .042), (0, reach, ridge - eave), .112, .018, rng, "#857a6b", edge=.003)
    lumber(p, (-L - .02, ridge + .025, -.040), (L + .02, ridge + .025, -.040), (0, reach, eave - ridge), .112, .018, rng, "#857a6b", edge=.003)
