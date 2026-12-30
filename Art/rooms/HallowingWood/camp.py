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


def lumber(p, a, b, up, wide, thick, rng, tint=OLD, seg=1, bow=0, edge=.005, level=False, ends=True, mat="hw_lumber", paint=None, spot=None, sawn_off=False):
    """A sawn board from a to b along its middle, its wide side towards up, its edges rounded, its grain along it.
    bow: how far its middle has risen. level: its ends are cut level, as a leg's are. spot: where in the picture a corner is.
    sawn_off: its ends show the rings of the tree, as the ends of a tabletop do."""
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
        u1, v1 = .5 + .22 * (v0 - .5), .50 + .10 * (s0 % .1) * 10         # where in the tree it was cut from
        for row, out in ((rows[0], -1), (rows[-1], 1)):
            f = b_.faces.new([b_.verts.new(q) for q in row])
            f.normal_update()
            if f.normal.dot(way) * out < 0:
                f.normal_flip()
            for l in f.loops:
                q = l.vert.co - a
                l[uv].uv = spot(l.vert.co) if spot else (u1 + q.dot(side) / .30, v1 + .17 + q.dot(up) / .30) if sawn_off else (across(q.dot(side)), v0 + q.dot(up) * METRE)
        p._take(b_, "hw_wood_end" if sawn_off else mat, place(), uv="keep", colour=dim(paint, .80 if sawn_off else .62))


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
        lumber(p, (-long / 2 + j, top - t / 2, z), (long / 2 + k, top - t / 2, z + rng.uniform(-.002, .002)), (0, 1, 0), board, t, rng, OLD, 3, edge=.009, sawn_off=True)
        for x in (-1.06, 1.06):
            for s in (-1, 1):
                p.lathe([(.0066, 0), (0, .0032)], (x + rng.uniform(-.006, .006), top + .0002, z + s * .042), "iron", 8, caps=False)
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
            lumber(p, (-long / 2 + j, .4215, s * z), (long / 2 + j, .4215, s * z), (0, 1, 0), board, t, rng, OLD, 3, bow=-.004, edge=.010, sawn_off=True)
            for x in (-1.06, 1.06):
                for d in (-.04, .04):
                    p.lathe([(.0066, 0), (0, .0032)], (x, .4407, s * z + d), "iron", 8, caps=False)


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
        p.lathe([(.031, .090), (.031, .100), (.040, .103), (.041, .107), (.037, .1085), (.040, .111), (.036, .1165), (.012, .1185), (0, .1165)], (bx, y, z), "brass_dull", 16, caps=False)
        for k in range(18):                  # the slots that the flames come out of
            a = 20 * k + 10
            p.card(.0036, .0046, (bx + sin(a) * .0398, y + .1135, z + cos(a) * .0398), "ink", (-18, a, 0))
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
        # Its edge is rolled over a wire, so that it does not cut.
        p.tube([q + thick * .5 for q in front[1:]], .0036, "enamel", seg=6, colour=blue)
    p.box((.052, .020, .004), tuple(mid + up * (D / 2 - .006) + fore * .034), "steel", (tilt - 90, 0, 0), bevel=.0012)
    # What it snaps into, on the front of the case, and the small lever that turns the second burner off.
    p.box((.060, .026, .003), (x + .19, y + .066, z + D / 2 + .0018), "steel", bevel=0)
    p.tube([(x + .164, y + .072, z + D / 2 + .006), (x + .216, y + .072, z + D / 2 + .006)], .0042, "steel", seg=7)
    p.lathe([(.009, 0), (.009, .008), (.006, .011), (0, .0115)], (x + W / 2, y + .052, z + .06), "brass_dull", 12, (0, 0, -90), caps=False)
    p.tube([(x + W / 2 + .009, y + .052, z + .06), (x + W / 2 + .013, y + .046, z + .084), (x + W / 2 + .013, y + .040, z + .100)], [.0042, .0040, .0058], "brass_dull", seg=7)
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
        p.box((.0265, .020, .016), (m + (k - 2.5) * .0285, .040, Z + .001), "steel", (-14, 0, 0), bevel=.0025, segments=1, colour="#ffffff" if k != 1 else "#c96a52")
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
    # The aerial turns on a peg in a cup of its own.
    p.lathe([(.0125, 0), (.0125, .004), (.0080, .0065), (0, .0065)], (a.x, h - .001, a.z), "ink", 9, caps=False)
    p.ball(.0062, tuple(a), "steel", seg=8)
    # Behind: the lid over the batteries with its two catches, slots to let the heat out, where the cable goes in, and screws.
    zb = z0 - .0005
    p.box((.250 * S, .088 * S, .005), (m - .06, .066 * S, zb), "white", bevel=.0014, segments=1, colour="#77756f")
    for s in (-1, 1):
        p.box((.026, .010, .004), (m - .06 + s * .070, .066 * S + .048 * S, zb - .0010), "ink", bevel=0)
    for k in range(8):
        p.card(.150 * S, .0040, (m - .06, (.140 + .0118 * k) * S, zb - .0015), "ink", (0, 180, 0))
    for d in (0, .030):
        p.lathe([(.0080, 0), (.0070, .0034), (.0046, .0014), (0, .0014)], (m + .175 + d, .052, zb), "steel", 9, (-90, 0, 0), caps=False)
    for x, y in ((-.315, .030), (-.315, .222), (.315, .030), (.315, .222), (.14, .222), (.10, .030)):
        p.lathe([(.0070, 0), (.0052, .0018), (0, .0022)], (m + x * S, y * S, zb), "steel", 7, (-90, 0, 0), caps=False)
    # And it stands on four feet of rubber.
    for v in p.bm.verts:
        v.co.y += .006
    for s in (-1, 1):
        for z in (z0 + .026, z1 - .024):
            p.lathe([(.0125, 0), (.0140, .0012), (.0125, .0080)], (m + s * .305, 0, z), "ink", 8, caps=False)


def dashes(p, tree, path, way, off, every, size, mat, colour, lift=.0017):
    """Small things in a row on a cloth, such as stitches or the teeth of a zip: one face to each. path is what they follow, off how
    far to the side of it they are, way roughly where the cloth looks, size along the row and across. tree: the cloth."""
    path = [Vector(q) for q in path]
    points, faces, left = [], [], every / 2
    for a, b in zip(path, path[1:]):
        long, d = (b - a).length, (b - a).normalized()
        while left < long:
            out = Vector(way(a.lerp(b, left / long)) if callable(way) else way).normalized()
            q = a + d * left + d.cross(out).normalized() * off
            left += every
            hit, n, _, _ = tree.ray_cast(q + out * .05, -out, .09)
            if hit is None:
                continue
            n = n if n.dot(out) > 0 else -n
            t = (d - n * d.dot(n)).normalized() * size[0] / 2
            s = n.cross(t).normalized() * size[1] / 2
            k = len(points)
            points += [hit + n * lift + c for c in (-t - s, -t + s, t + s, t - s)]
            one = [k, k + 1, k + 2, k + 3]
            faces.append(one if (points[k + 1] - points[k]).cross(points[k + 2] - points[k]).dot(n) > 0 else one[::-1])
        left -= long
    p.mesh(points, faces, mat, closed=False, colour=colour)


def sawn_end(p, at, r, way=(0, 1, 0), n=12, colour="#9c8a72"):
    """The end of a pole as a saw leaves it, with the rings of the tree. way: where it looks."""
    way = Vector(way).normalized()
    side = way.orthogonal().normalized()
    up = way.cross(side)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    f = b.faces.new([b.verts.new(Vector(at) + (side * cos(360 * i / n) + up * sin(360 * i / n)) * r) for i in range(n)])
    for i, l in enumerate(f.loops):
        l[uv].uv = .5 + .385 * cos(360 * i / n), .5 + .385 * sin(360 * i / n)
    f.normal_update()
    if f.normal.dot(way) < 0:
        f.normal_flip()
    p._take(b, "hw_wood_end", place(), uv="keep", colour=colour)


def post(p, rng):
    """A young fir with its bark on, two metres and a bit, and another tied across it for an arm. Its branches were sawn off short."""
    line = [(0, -.06, 0), (.004, .10, .002), (.015, .75, .010), (.004, 1.40, .004), (.007, 2.10, -.006), (.010, 2.350, .010), (.010, 2.364, .010)]
    p.tube(line, [.056, .0535, .047, .043, .038, .036, .0315], "hw_bark", seg=12, _smooth=True, caps=False)
    sawn_end(p, (.010, 2.364, .010), .0318)
    arm = [Vector(q) for q in ((-.10, 2.13, -.02), (.02, 2.172, .002), (.12, 2.20, .02), (.36, 2.26, .05))]
    p.tube(arm, [.0225, .0215, .021, .017], "hw_bark", seg=8, _smooth=True, caps=False)
    sawn_end(p, arm[0], .0225, arm[0] - arm[1], 8)
    sawn_end(p, arm[-1], .0170, arm[-1] - arm[-2], 8)
    for y in (rng.uniform(1.05, 1.7),):
        a = rng.uniform(0, 360)
        out = Vector((sin(a), .35, cos(a)))
        foot = Vector((.008, y, .006))
        p.tube([foot + out * .030, foot + out * .047, foot + out * .066], [.023, .0145, .0130], "hw_bark", seg=6, _smooth=True, caps=False)
        sawn_end(p, foot + out * .066, .0130, out, 6)
    # Tied crosswise, as a tent pole is: twice one way over the crossing, and twice the other.
    at = Vector((.006, 2.166, -.003))
    for s in (-1, 1):
        e, n = Vector((1, s, 0)).normalized(), Vector((-s, 1, 0)).normalized()
        turn = [at + e * (.0515 * cos(d)) + Vector((0, 0, .0455 * sin(d) + .0065 * sin(3 * d))) + n * ((d / 360 - 1) * .0095) for d in range(180, 901, 40)]
        p.tube(turn, .0050, "soft", seg=3, _smooth=True, caps=False, colour="#b3a27c")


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
    p.tube([(sin(a) * .0538, .128, cos(a) * .0538) for a in range(0, 361, 18)], .0013, "steel", seg=4)
    for s in (-1, 1):
        p.tube([(s * .054, .128, 0), (s * .080, .128, 0)], .0013, "steel", seg=5)
    p.curve([(.076, .150, .006), (.084, .148, .010), (.092, .128, .010), (.090, .110, .010)], .0016, "steel", seg=5, steps=3)
    p.tube([(.026, .072, .010), (.060, .070, .024)], .0014, "steel", seg=5)
    p.lathe([(.0075, 0), (.0075, .003), (0, .0032)], (.058, .0705, .0235), "brass_dull", 10, (0, 0, -84), caps=False)
    p.lathe([(.0125, 0), (.0125, .008), (.0100, .0105), (0, .011)], (-.030, .0525, .034), "brass_dull", 12, (12, 0, 8), caps=False)
    p.curve([(-.0885, .186, 0), (-.0900, .235, .002), (-.062, .312, .003), (0, h - .003, 0), (.062, .312, -.003), (.0900, .235, -.002), (.0885, .186, 0)], .0018, "steel", seg=5, steps=5)


# -- water -----------------------------------------------------------------------------------------------------------

def pail(p, rng):
    """Sixteen staves set round a bottom that is let into them, two hoops lapped and riveted, and a bail with a turned grip. 34 cm across at the top."""
    n, foot, brim, high = 16, .146, .170, .305
    for i in range(n):
        a0, a1, up = 360 * i / n, 360 * (i + 1) / n, high + rng.uniform(-.004, .004)
        s0, s1 = rng.choice(STRIPS)
        v0 = rng.random()
        paint = tone("#a5754f", rng, .16)
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        rows = [(foot - .0120, .0150, 0), (foot - .0100, 0, 0), (foot - .0015, 0, 1), (foot, .0020, 1), (brim, up - .0035, 1), (brim - .0035, up, 1), (brim - .0135, up, 0), (brim - .0165, up - .0035, 0), (foot - .0120, .0150, 0)]
        # Planed round, with the arris taken off where one meets the next.
        cols = [(a0, -.0022), (a0 + 1.6, 0), (a1 - 1.6, 0), (a1, -.0022)]
        made = [[b.verts.new((sin(a) * (r + (d if o else -d)), y, cos(a) * (r + (d if o else -d)))) for a, d in cols] for r, y, o in rows]
        run = [0]
        for (r, y, _), (r2, y2, _) in zip(rows, rows[1:]):
            run.append(run[-1] + math.hypot(r2 - r, y2 - y))
        for j in range(len(rows) - 1):
            for k in range(3):
                f = b.faces.new([made[j][k], made[j][k + 1], made[j + 1][k + 1], made[j + 1][k]])
                for l, (x, y) in zip(f.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))):
                    l[uv].uv = (s0 + (s1 - s0) * (.08, .13, .87, .92)[x], v0 + run[y] * METRE)
        b.faces.ensure_lookup_table()
        b.normal_update()
        if b.faces[3 * 3 + 1].normal.dot(Vector((sin(a0 + 11), 0, cos(a0 + 11)))) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        # No two are quite as tall, so something of each edge shows.
        for k, s in ((0, -1), (3, 1)):
            f = b.faces.new([made[j][k] for j in range(3, len(rows))])
            f.normal_update()
            if f.normal.dot(Vector((cos(a0 + 11), 0, -sin(a0 + 11)))) * s < 0:
                f.normal_flip()
            for l in f.loops:
                l[uv].uv = (s0 + (s1 - s0) * .5 + (l.vert.co.xz.length - brim) * .8, v0 + l.vert.co.y * METRE)
        p._take(b, "hw_lumber", place(), uv="keep", colour=lambda q, paint=paint: tuple(v * (.62 + .38 * min(1, .25 + q.y / .06)) for v in paint(q)), soft_to=50)
    p.lathe([(0, .0125), (foot - .010, .0125)], (0, 0, 0), "hw_lumber", 16, caps=False, colour="#5b4230")
    p.lathe([(foot - .008, .018), (0, .018)], (0, 0, 0), "hw_lumber", 16, caps=False, colour="#6b4c36")
    r = lambda t: foot + (brim - foot) * t / high
    for y, w, turn in ((.045, .024, 68), (.232, .026, 112)):
        p.lathe([(r(y - w / 2) - .001, y - w / 2), (r(y - w / 2) + .0026, y - w / 2 + .001), (r(y + w / 2) + .0026, y + w / 2 - .001), (r(y + w / 2) - .001, y + w / 2), (r(y - w / 2) - .001, y - w / 2)], (0, 0, 0), "iron", 32, caps=False)
        # Where it laps over itself: one more thickness of it, cut to a point, and two rivets.
        lean = math.degrees(math.atan2(brim - foot, high))
        turn_ = place((0, 0, 0), (0, turn, 0))
        skin = lambda x, u, o: tuple(turn_ @ Vector((math.sin(x / r(y)) * (r(y + u) + o), y + u, math.cos(x / r(y)) * (r(y + u) + o))))
        ring = [(-.034, -w / 2 + .0015), (.026, -w / 2 + .0015), (.036, 0), (.026, w / 2 - .0015), (-.034, w / 2 - .0015)]
        p.loft([[skin(x, u, .0024) for x, u in ring], [skin(x, u, .0046) for x, u in ring]], "iron", soft=False)
        for x in (-.018, .010):
            p.lathe([(.0042, 0), (.0034, .0016), (0, .0024)], skin(x, 0, .0044), "iron", 7, (90 - lean, turn + math.degrees(x / r(y)), 0), caps=False)
    for s in (-1, 1):
        # An ear: a strap bent over the brim, two rivets, and the eye that the bail hooks through.
        p.box((.0034, .087, .030), (s * (brim + .0030), .2685, 0), "iron", (0, 0, -s * 4.5), bevel=.001)
        p.box((.021, .0030, .030), (s * (brim - .0065), .3115, 0), "iron", bevel=.001)
        p.box((.0030, .028, .030), (s * (brim - .0183), .2990, 0), "iron", (0, 0, -s * 4.5), bevel=.001)
        for y in (.238, .262):
            bolt(p, (s * (r(y) + .0048), y, 0), (s, 0, 0), .0046, seg=7)
        p.tube([(s * (brim + .0060), .290 + .0085 * cos(a), .0085 * sin(a)) for a in range(0, 361, 45)], .0026, "iron", seg=5)
        # Hooked through and bent back on itself.
        p.curve([(s * (brim + .0110), .345, 0), (s * (brim + .0125), .300, 0), (s * (brim + .0115), .2905, 0), (s * (brim + .0060), .2875, 0), (s * (brim + .0015), .2935, 0)], .0033, "iron", seg=6, steps=3)
    p.curve([(-brim - .011, .345, 0), (-.128, .462, 0), (-.05, .528, 0), (.05, .528, 0), (.128, .462, 0), (brim + .011, .345, 0)], .0033, "iron", seg=5, steps=5, caps=False)
    grip = [(-.0600, .0070), (-.0585, .0092), (-.0520, .0098), (-.0500, .0084), (-.0475, .0086), (-.0440, .0112), (-.0220, .0142), (0, .0150), (.0220, .0142), (.0440, .0112), (.0475, .0086), (.0500, .0084), (.0520, .0098), (.0585, .0092), (.0600, .0070)]
    turned(p, [(x, .5338 - 2.1 * x * x, 0) for x, _ in grip], [q for _, q in grip], rng, lambda c: mix("#c29468", "#7d583b", max(0, min(1, .35 + .9 * noise.noise(c * 22) + 6 * (abs(c.x) - .046)))), 14)


def sailboat(p):
    """A toy sloop, 30 cm from stem to stern, that somebody carved: a red hull, a cream strake, two sails with wind in them, and every
    line that a grandfather would insist on: shrouds over a spreader, stays, a sheet through a block, the mainsail on hoops."""
    red, cream, brown, rope = "#8c2c20", "#e3d8bc", "#8a6647", "#cbb98f"
    line = lambda *pts, r=.0010: p.tube([Vector(q) for q in pts], r, "white", seg=3, colour=rope)
    rows, n = [], 16
    half = [(0, 0), (.30, .045), (.58, .17), (.80, .38), (.94, .68), (1, 1)]
    e = 2 * len(half) - 2  # the last point of a row
    for i in range(n + 1):
        t = i / n
        z = -.148 + .300 * t
        beam = .066 * (1 - max(0, (t - .42) / .58) ** 2.3) * (.80 + .20 * min(1, t / .35))
        beam = max(beam, .0012)
        keel, rail = .004 + .040 * max(0, (t - .72) / .28) ** 2 + .008 * (1 - min(1, t / .25)), .058 + .020 * (2 * t - .75) ** 2
        side = [(beam * x, keel + (rail - keel) * y) for x, y in half]
        rows.append([(-x, y, z) for x, y in side[::-1]] + [(x, y, z) for x, y in side[1:]])
    hull = lambda c: cream if c.y > .058 + .020 * (2 * (c.z + .148) / .3 - .75) ** 2 - .0025 else red
    patch(p, lambda u, v: rows[round(v * n)][round(u * e)], e, n, "white", hull, (0, -1, 0))
    p.mesh(rows[0], [list(range(e + 1))[::-1]], "white", closed=False, colour=red)
    p.box((.108, .010, .014), (0, .0690, -.1455), "white", bevel=.002, colour=cream)
    deck = lambda u, v: Vector((rows[round(v * n)][e][0] * .985 * (2 * u - 1), rows[round(v * n)][e][1] - .006, rows[round(v * n)][e][2]))
    patch(p, deck, 2, n, "white", lambda c: brown, (0, 1, 0))
    for s in (-1, 1):  # the seams of the deck, and the rail
        for k in (.30, .62):
            p.tube([deck(.5 + s * k / 2, j / n) for j in range(0, n, 3)], .0006, "white", seg=3, colour="#4a3323")
        p.tube([rows[j][0 if s < 0 else e] for j in range(n + 1)], .0034, "white", seg=6, colour=cream, _smooth=True)
    # The cabin, with two brass lights to a side, and a hatch that slides.
    p.box((.052, .020, .070), (0, .066, -.045), "white", bevel=.004, taper=.86, colour=cream)
    p.box((.060, .005, .080), (0, .0775, -.045), "white", bevel=.002, colour=red)
    p.box((.026, .0035, .030), (0, .0812, -.060), "white", bevel=.001, colour=brown)
    for s in (-1, 1):
        for z in (-.062, -.030):
            p.lathe([(.0056, -.001), (.0054, .0012), (.0038, .0014), (.0036, .0004), (0, .0004)], (s * .0250, .0665, z), "brass_dull", 10, (0, 0, -s * 80), caps=False, colour=lambda c, s=s: "#ffffff" if abs(c.x) > .0251 else "#33342c")
    m = Vector((0, .055, .034))
    p.tube([m, (0, .240, .032), (0, .362, .0302), (0, .368, .0301)], [.0052, .0044, .0028, .0022], "white", seg=10, colour=brown)
    p.ball(.0040, (0, .3715, .030), "white", (1, .75, 1), seg=8, colour=cream)
    p.lathe([(.0085, 0), (.0085, .0030), (.0060, .0042)], (0, .0560, .034), "white", 10, caps=False, colour=brown)
    boom = [Vector((0, .108, .030)), Vector((.0032, .107, -.045)), Vector((.0062, .106, -.114))]
    p.tube(boom, [.0032, .0036, .0028], "white", seg=8, colour=brown)
    p.tube([(0, .1085, .040), (0, .1085, .029)], .0064, "brass_dull", seg=8)
    p.tube([boom[2] + Vector((0, 0, .004)), boom[2] - Vector((0, 0, .001))], .0036, "brass_dull", seg=8)
    line((0, .078, .149), (0, .345, .0312))
    line((0, .072, -.146), (0, .364, .0302))
    # The shrouds, from chain plates at the rail out over the ends of the spreader to the mast.
    p.tube([(-.0230, .262, .0318), (.0230, .262, .0318)], .0014, "white", seg=5, colour=brown)
    for s in (-1, 1):
        j = 9
        foot = Vector(rows[j][0 if s < 0 else e])
        line(foot + Vector((0, .008, 0)), (s * .0228, .262, .0316), (0, .338, .0305))
        p.box((.0016, .014, .0045), tuple(foot + Vector((s * .0032, .0025, 0))), "brass_dull", bevel=0)
        p.ball(.0024, tuple(foot + Vector((0, .0095, 0))), "white", seg=6, colour=brown)
    # The sheet: from the boom down to a block on the counter, back up, and to a cleat.
    top, low = boom[1].lerp(boom[2], .80) - Vector((0, .003, 0)), Vector((0, .0755, -.130))
    line(low + Vector((.0018, 0, 0)), top, low - Vector((.0018, 0, 0)), (-.020, .068, -.100))
    p.ball(.0034, tuple(low), "white", (.7, 1.2, 1), seg=7, colour=brown)
    p.tube([(-.020, .0685, -.106), (-.020, .0685, -.094)], .0013, "white", seg=4, colour=brown)
    line((.0052, .330, .0310), (.0062, .110, .0340), (.0060, .078, .0345))   # the halyard, and its tail
    p.tube([(.0062, .0980, .0335), (.0062, .0840, .0340)], .0014, "white", seg=4, colour=brown)

    def main(u, v):
        fall = (1 - v) ** .86
        return Vector((.006 * u * (1 - v) + .020 * math.sin(math.pi * u) * (1 - v) ** .5 * min(1, v * 4 + .25), .114 + .246 * v, .0255 - .1355 * u * fall))

    def jib(u, v):
        a, b_ = Vector((0, .086, .140)).lerp(Vector((0, .318, .042)), v), Vector((.004, .092, .040)).lerp(Vector((0, .318, .041)), v)
        q = a.lerp(b_, u)
        return q + Vector((.016 * math.sin(math.pi * u) * (1 - v) ** .6, 0, 0))
    # Sewn from cloths, so there is a seam at every row, and a rope along the edges that pull.
    sewn = lambda c: mix(cream, "#c9b78f", max(0, noise.noise(c * 14)))
    for sail in (main, jib):
        patch(p, sail, 5, 6, "white", sewn, (1, 0, 0))  # the kit gives it its other side
        line(*[sail(1, k / 6) for k in range(7)], r=.0011)
        line(*[sail(k / 5, 0) for k in range(6)], r=.0011)
    line(jib(1, 0), (.016, .066, -.004))
    for k in range(6):  # the hoops that it goes up on
        y = .128 + .037 * k
        q = main(0, (y - .114) / .246)
        c = Vector((0, y, .0315 - (y - .24) * .008))
        w = .0078 - .0006 * k
        p.tube([c + Vector((sin(a) * w * .92, .0012 * cos(a), cos(a) * w - .0012)) for a in range(0, 361, 60)], .0009, "white", seg=3, colour="#6f4f35")
    for k in range(4):  # and what it would be reefed with
        u = .16 + .2 * k
        q = main(u, .20)
        for s in (-1, 1):
            line(q, q + Vector((s * .0022, -.006, .001)), q + Vector((s * .0024, -.015, 0)), r=.0007)
    # The rudder on its two pintles, and the tiller.
    p.plate([(-.0000, .010), (.0165, .016), (.0185, .036), (.0100, .060), (.0000, .062)], .0032, (.0016, 0, -.1492), "white", (0, 90, 0), bevel=.0008, colour=brown)
    for y in (.026, .048):
        p.box((.0046, .0030, .012), (0, y, -.1530), "brass_dull", bevel=0)
    p.tube([(0, .0600, -.157), (0, .0735, -.146), (0, .0765, -.108)], [.0026, .0024, .0018], "white", seg=6, colour=brown)


def squared(n, k):
    """The corners of something between an oval (k = 1) and a box (k = 0), one across, about the middle."""
    round_ = [(cos(360 * (i + .5) / n), sin(360 * (i + .5) / n)) for i in range(n)]
    return [(math.copysign(abs(x) ** k, x) / 2, math.copysign(abs(y) ** k, y) / 2) for x, y in round_]


def eased(rows, steps):
    """Rows of numbers, with more of them in between on a smooth line: kit's through, for any number of numbers."""
    out = []
    for i in range(len(rows) - 1):
        four = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, len(rows) - 1)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*four)))
    return [*out, tuple(rows[-1])]


def axe(p, rng):
    """A felling axe left standing in the block: its edge, at the origin, is two fingers deep in the wood, and the handle
    comes up towards whoever put it there. The head is forged in one, 19 cm from poll to edge, with lugs that run a little up and down
    the handle; its cheeks are black from the fire and its edge is ground. The handle is 66, wedged in the eye, and swells at the end."""
    up, down = Vector((0, sin(37), -cos(37))), Vector((0, -cos(37), -sin(37)))
    eye = -down * .150
    side = Vector((1, 0, 0))

    def across(d, thick, low, high, bow=0, k=.5):
        """A cut through the head, d from the eye towards the edge, from low to high along the handle."""
        return [eye + down * (d - bow * (2 * y) ** 2) + side * (x * thick) + up * ((low + high) / 2 + y * (high - low)) for x, y in squared(16, k)]
    scale = lambda c: tuple(v * (1.25 + 1.1 * noise.noise(c * 42) + .5 * noise.noise(c * 130)) for v in ((c - eye).dot(down) > .118 and (1.7, 1.65, 1.6) or (1.05, 1, .96)))
    p.loft([across(*q) for q in ((-.0405, .0240, -.026, .028, 0, .40), (-.0385, .0300, -.031, .033, 0, .40), (-.0290, .0335, -.0335, .0365, 0, .42), (-.0150, .0372, -.0350, .0430), (-.0040, .0392, -.0385, .0520), (.0060, .0388, -.0385, .0520),
                                 (.0180, .0368, -.0350, .0430), (.0320, .0322, -.0315, .0345), (.0520, .0258, -.0315, .0315), (.0780, .0192, -.0365, .0360, .001), (.1020, .0132, -.0440, .0440, .004), (.1240, .0082, -.0515, .0535, .009))], "iron", colour=scale)
    ground = lambda c: tuple(v * (.86 + .5 * noise.noise(Vector((c.dot(up) * 260, c.dot(down) * 14, 0)))) for v in (1, 1, .98))
    p.loft([across(*q) for q in ((.1240, .0082, -.0515, .0535, .009), (.1255, .0074, -.0522, .0545, .0095), (.1440, .0024, -.0575, .0620, .0140), (.1500, .0004, -.0590, .0645, .0160))], "steel", soft=False, colour=ground)
    # How far along, how thick, how wide, how far off the middle.
    shape = [(-.0560, .0190, .0460, 0), (-.0535, .0245, .0535, 0), (-.0300, .0262, .0560, 0), *eased([(.052, .0256, .0530, .0003), (.10, .0238, .0390, .003), (.22, .0225, .0330, .012), (.36, .0222, .0325, .010), (.48, .0230, .0350, -.004), (.57, .0246, .0400, -.012), (.605, .0268, .0520, -.020)], 2),
             (.6190, .0272, .0530, -.0235), (.6290, .0240, .0470, -.0255), (.6330, .0150, .0340, -.0262)]
    grain, v0, n = STRIPS[2], rng.random(), 14
    rows = []
    for t, thick, wide, off in shape:
        c = eye + up * t - down * off
        rows.append([c + side * (x * thick) + down * (y * wide) for x, y in squared(n, .88)])
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    made = [[b.verts.new(q) for q in row] for row in rows]
    for i in range(len(rows) - 1):
        for k in range(n):
            f = b.faces.new([made[i][k], made[i][(k + 1) % n], made[i + 1][(k + 1) % n], made[i + 1][k]])
            for l, (x, y) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                l[uv].uv = (grain[0] + .055 * (1 - abs(x * 2 / n - 1)), v0 + shape[y][0] * METRE)
    b.faces.new(made[0])
    b.faces.new(made[-1][::-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])

    def held(c):
        """Darker where hands have been for years, pale where the wood ends."""
        t = (c - eye).dot(up)
        hand = math.exp(-((t - .50) / .11) ** 2) + .7 * math.exp(-((t - .17) / .07) ** 2)
        return mix("#c79a68", "#7c5839", max(0, min(1, .25 + .55 * hand + .8 * noise.noise(c * 9) + (.5 if t < -.055 or t > .631 else 0))))
    p._take(b, "hw_lumber", place(), uv="keep", colour=held, soft_to=60)
    # The eye: the shadow between iron and wood where the handle comes through, a wedge of pale wood across its end, and a steel ring
    # driven in after that.
    edge = ((-.0290, -.0335), (-.0150, -.0350), (-.0040, -.0385), (.0060, -.0385), (.0180, -.0350), (.0320, -.0315))

    def face(d):
        (a, y0), (b_, y1) = next(q for q in zip(edge, edge[1:]) if d <= q[1][0] or q[1] is edge[-1])
        return y0 + (y1 - y0) * (d - a) / (b_ - a)
    out = [[eye + side * (x * (.0258 + g)) + down * (y * (.0552 + g)) + up * (face(y * (.0552 + g)) - .0013) for x, y in squared(20, .88)] for g in (.0032, 0)]
    p.mesh(out[0] + out[1], [[k, (k + 1) % 20, 20 + (k + 1) % 20, 20 + k] for k in range(20)], "ink", closed=False, colour="#9a8f86") if (out[0][1] - out[0][0]).cross(out[1][0] - out[0][0]).dot(up) < 0 else p.mesh(out[0] + out[1], [[20 + k, 20 + (k + 1) % 20, (k + 1) % 20, k] for k in range(20)], "ink", closed=False, colour="#9a8f86")
    tilt = (-53, 0, 0)
    p.box((.0030, .0030, .0400), tuple(eye - up * .0555), "hw_lumber", tilt, bevel=0, colour="#ecc994")
    c = eye - up * .0567 + down * .008
    p.tube([c + side * cos(a) * .0062 + down * sin(a) * .0062 for a in range(0, 361, 36)], .0011, "steel", seg=4)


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
    n, seed = 34, rng.uniform(0, 90)
    roots = [(360 * i / 6 + rng.uniform(-16, 16), rng.uniform(.6, 1.2)) for i in range(6)]

    def ring(y, k=1):
        out = []
        for i in range(n):
            a = 360 * i / n
            e = sum(s * math.exp(-(((a - b + 180) % 360 - 180) / 13) ** 2) for b, s in roots)
            w = r * (1 + .12 * noise.noise(Vector((sin(a) * 2 + seed, y * .8, cos(a) * 2))) + .07 * noise.noise(Vector((sin(a) * 7, y * 1.6 + seed, cos(a) * 7))) + .18 * math.exp(-max(0, y) / .30)) + .54 * e * math.exp(-max(0, y) / .13) ** 1.5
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


def billet(p, a, b, r, start, stop, rng, n=9, ridges=0):
    """Split firewood from a to b: the bark from start to stop, in degrees round from the top, and the clean faces between.
    ridges: how high the wood tore along its grain, for what is looked at closely."""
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
        line = lambda t: (lo[edge].lerp(hi[edge], t), heart[0].lerp(heart[1], t) + up * .010 * noise.noise(Vector((t * 2.3, seed, .5))) * math.sin(math.pi * t))
        across = 5 if ridges else 1

        def torn(i, j):
            """i across from the bark to the heart, j along."""
            edge_, mid_ = line(j / m)
            k = i / across
            high = ridges * (noise.noise(Vector((k * 5.1 + edge * 9, j * .33, seed))) + .6 * (((i * 7 + 3 * edge) % 3) - 1) * (.6 + .4 * math.sin(j * 1.3 + i))) if 0 < i < across and 0 < j < m else 0
            return edge_.lerp(mid_, k) + up * high
        for j in range(m):
            v1, v2, half = v0 * 5 + j / m * long * METRE, v0 * 5 + (j + 1) / m * long * METRE, (s0 + s1) / 2
            rim = s0 if edge == 0 else s1
            for i in range(across):
                u_, w_ = (rim + (half - rim) * (i + d) / across for d in (0, 1))
                flat.append(((torn(i, j), torn(i + 1, j), torn(i + 1, j + 1), torn(i, j + 1)), ((u_, v1), (w_, v1), (w_, v2), (u_, v2))))
    middle = sum(lo + hi, Vector()) / (2 * n + 2)
    skin("hw_lumber", flat, lambda c: c - middle, colour="#e2bd8c")
    for row, h, out in ((lo, heart[0], -way), (hi, heart[1], way)):
        skin("hw_wood_end", [((row[i], row[i + 1], h), ((.5 + .41 * cos(arc[i]), .5 + .41 * sin(arc[i])), (.5 + .41 * cos(arc[i + 1]), .5 + .41 * sin(arc[i + 1])), (.5, .5))) for i in range(n)], lambda c, o=out: o)


def round_log(p, r, high, rng, n=26, cracks=()):
    """A round of firewood on its end, sawn at both. cracks: as sawn has them, in the end that is up."""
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
    sawn(p, [(x, z) for x, _, z in rows[-1]], high, .385 / r, cracks)
    for row, way in ((rows[0], -1),):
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


# -- small things people take in their hands ----------------------------------------------------------------------------

def cell(x0, y0, x1, y1):
    """A piece of a picture of 1024 points a side: its left, top, right and bottom, as left, bottom, right and top of 0 to 1."""
    return x0 / 1024, 1 - y1 / 1024, x1 / 1024, 1 - y0 / 1024


# As in make_things.py, and after them those that make_board.py draws.
MUGS = [cell(4, 4, 508, 166), cell(4, 174, 508, 336), cell(4, 344, 508, 506)]
KETTLE, LID, COCOA = cell(4, 712, 1020, 1020), cell(516, 4, 700, 188), cell(708, 4, 892, 188)
CAPS, VINYL = [cell(516, 196, 828, 508), cell(836, 196, 1020, 380)], cell(4, 516, 508, 704)
LABEL, STEM, GILLS = cell(712, 132, 860, 692), cell(872, 132, 1016, 420), cell(712, 712, 1016, 1016)


def spun(p, profile, mat, box, n=28, at=(0, 0, 0), rot=(0, 0, 0), disc=0, shape=None, turned=False, soft=75, **k):
    """A turned thing, as lathe makes them, that wears a piece of a picture: once round it and from its foot to its top; or with
    disc=, how wide that is, laid on from above. turned: the picture lies on its side. shape(point) moves a corner."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    u0, v0, u1, v1 = box
    run = [0]
    for q, s in zip(profile, profile[1:]):
        run.append(run[-1] + math.dist(q, s))
    move = shape or (lambda q: q)
    made = [[b.verts.new(move(Vector((r * cos(360 * i / n), y, r * sin(360 * i / n))))) for i in range(n if r > 1e-5 else 1)] for r, y in profile]
    for j in range(len(profile) - 1):
        for i in range(n):
            at_ = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
            if profile[j][0] <= 1e-5:
                at_ = [at_[0], at_[1], at_[2]]
            elif profile[j + 1][0] <= 1e-5:
                at_ = [at_[0], at_[1], at_[3]]
            f = b.faces.new([made[a][c % len(made[a])] for a, c in at_])
            for l, (a, c) in zip(f.loops, at_):
                if disc:
                    # Along the skin, not straight down on it: the side of a dome would be smeared else.
                    r = (run[-1] - run[a] if disc < 0 else profile[a][0]) / abs(disc)
                    x, y = r * cos(360 * c / n), r * sin(360 * c / n)
                    l[uv].uv = (u0 + (u1 - u0) * (.5 - x / 2), v0 + (v1 - v0) * (.5 + y / 2))
                else:
                    x, y = c / n, run[a] / run[-1]
                    l[uv].uv = (u0 + (u1 - u0) * (1 - y), v0 + (v1 - v0) * x) if turned else (u0 + (u1 - u0) * x, v0 + (v1 - v0) * y)
    p._take(b, mat, place(at, rot), uv="keep", soft_to=soft, **k)


def strap(p, points, wide, thick, mat, steps=4, n=8, **k):
    """A flat bar with round edges, bent along points that lie in the plane of x and y: the handle of a cup."""
    pts, _ = through([Vector(q) for q in points], 0, steps)
    p.sweep([(cos(360 * i / n) * thick / 2, sin(360 * i / n) * wide / 2) for i in range(n)], pts, mat, up=(0, 0, 1), smooth_path=True, **k)


TINTS = ("#2f5f73", "#9c2f20", "#e6dcc4")  # of the mugs


def grip(p, points, wide, thick, mat, steps=2, n=8, **k):
    """strap, but as it is welded on: broad and flat where it lies against the cup, narrower and rounder where a finger goes through."""
    pts, _ = through([Vector(q) for q in points], 0, steps)
    m, rings = len(pts) - 1, []
    for i, q in enumerate(pts):
        d = (pts[min(m, i + 1)] - pts[max(0, i - 1)]).normalized()
        out, t = Vector((d.y, -d.x, 0)), abs(2 * i / m - 1) ** 3
        rings.append([q + out * (cos(a) * thick * (.5 - .18 * t)) + Vector((0, 0, sin(a) * wide * (.5 + .22 * t))) for a in (360 * (j + .5) / n for j in range(n))])
    p.loft(rings, mat, **k)


def mug(p, i, full, rng):
    """An enamelled mug, 8 cm across: pressed sheet that was dipped, its lip rolled over a wire and worn to the steel."""
    n, (u0, v0, u1, v1) = 30, MUGS[i]  # one skin from the foot over the lip to the inside, so that it needs no lining
    spun(p, [(0, .0032), (.0315, .0024)], "hw_ware", (u0, v0, u0 + v1 - v0, v1), n, disc=.0330)
    spun(p, [(.0315, .0024), (.0338, 0), (.0364, .0002), (.0388, .0042), (.0400, .0120), (.0418, .0835)], "hw_ware", MUGS[i], n)
    p.lathe([(.0418, .0835), (.0433, .0852), (.0432, .0876), (.0412, .0888), (.0398, .0868)], (0, 0, 0), "steel", n, caps=False)
    # What was in it left a line, and something at the bottom that nobody drinks.
    dregs = lambda c: mix("#efeadd", "#5a3420", max(0, min(1, 1.2 - (c.y - .0075) / .006 - max(0, math.hypot(c.x, c.z) - .034) * 90)) if c.y < .016 else .55 * (abs(c.y - .074) < .001))
    inside = [(.0398, .0868), (.0392, .0767)] if full else [(.0398, .0868), (.0393, .0752), (.0392, .0740), (.0391, .0728), (.0380, .0150), (.0355, .0090), (0, .0075)]
    p.lathe(inside, (0, 0, 0), "enamel", n, colour="#efeadd" if full else dregs, caps=False)
    grip(p, [(.0404, .0690, 0), (.0420, .0735, 0), (.0490, .0762, 0), (.0605, .0735, 0), (.0672, .0610, 0), (.0655, .0440, 0), (.0560, .0300, 0), (.0450, .0225, 0), (.0402, .0250, 0)], .0130, .0046, "enamel", colour=TINTS[i])
    if not full:
        return
    top = .0755
    spun(p, [(.0392, .0012), (.0378, .0001), (.0335, 0), (0, .0002)], "hw_ware", COCOA, n, (0, top, 0), disc=.0400)
    for k in range(3 if i == 1 else 2):  # marshmallows, going soft at the edges
        a, d = rng.uniform(0, 90) + k * 128, rng.uniform(.012, .021)
        r, h = rng.uniform(.0078, .0092), rng.uniform(.0100, .0118)
        p.lathe([(r * .98, 0), (r * 1.05, .0022), (r * 1.01, h * .55), (r * .97, h * .80), (r * .86, h * .95), (r * .62, h * 1.01), (0, h * .99)], (sin(a) * d, top - .0032, cos(a) * d), "white", 14,
                (rng.uniform(-13, 13), rng.uniform(0, 90), rng.uniform(-13, 13)), caps=False, wobble=.06, colour=lambda c: mix("#c9a684", "#fbf4e6", max(0, min(1, (c.y - top) * 420))))


def kettle(p):
    """A camp kettle of enamelled sheet, two litres: a seam at its foot, a dome with a lid let into it, a spout and two ears welded
    on, and a grip turned out of wood round a bail of wire. It pours along +x."""
    body = [(0, .0030), (.0985, 0), (.1036, .0016), (.1044, .0070), (.1018, .0104), (.1064, .0190), (.1092, .0380), (.1082, .0560), (.1030, .0755), (.0926, .0965), (.0786, .1132), (.0660, .1232), (.0608, .1300)]
    spun(p, body[1:], "hw_ware", KETTLE, 34)
    p.lathe(body[:2], (0, 0, 0), "ink", 34, caps=False)
    # The lid: a bead round its edge, a step, and a knob on a screw.
    spun(p, [(.0590, .1290), (.0632, .1294), (.0652, .1312), (.0646, .1336), (.0565, .1350), (.0530, .1378), (.0400, .1440), (.0220, .1486), (0, .1500)], "hw_ware", LID, 28, disc=.0668)
    p.lathe([(.0125, .1486), (.0062, .1510), (.0060, .1555), (.0148, .1622), (.0168, .1675), (.0156, .1726), (.0110, .1750), (.0048, .1758)], (0, 0, 0), "white", 20, caps=False, colour="#e6dcc4")
    p.lathe([(.0048, .1752), (.0042, .1775), (0, .1781)], (0, 0, 0), "steel", 8, caps=False)
    line = [Vector(q) for q in ((.086, .034, 0), (.112, .046, 0), (.136, .070, 0), (.151, .102, 0), (.170, .131, 0), (.183, .1405, 0))]
    pts, rr = through(line, [.0270, .0232, .0185, .0148, .0120, .0118], 2)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    n, rows, (u0, v0, u1, v1) = 14, [], KETTLE
    way = Vector((0, 0, 1))
    for j, (q, r) in enumerate(zip(pts, rr)):
        d = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
        up = way.cross(d).normalized()
        last = j == len(pts) - 1
        # Cut off slanting, as a spout is, so that it stops when it is told to; and rounder where it joins, for the weld.
        rows.append([b.verts.new(q + way * cos(360 * i / n) * r + up * sin(360 * i / n) * r * (1.12 if j < 2 else 1) - d * (.55 * r * (sin(360 * i / n) + .2) if last else 0)) for i in range(n)])
    for j in range(len(rows) - 1):
        for i in range(n):
            f = b.faces.new([rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i]])
            k = (i - 10) % n  # its seam is underneath
            for l, (x, y) in zip(f.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))):
                l[uv].uv = (u0 + (u1 - u0) * (.40 + .16 * x / n), v0 + (v1 - v0) * (.24 + .70 * y / (len(rows) - 1)))
    lip = [v.co.copy() for v in rows[-1]]
    b.normal_update()
    if sum((f.normal.dot(f.calc_center_median() - Vector((f.calc_center_median().x, sum(line, Vector()).y / 6, 0))) for f in b.faces)) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_ware", place(), uv="keep", soft_to=75)
    mid = sum(lip, Vector()) / n
    out = (lip[4] - lip[0]).cross(lip[8] - lip[0]).normalized()
    out = out if out.x > 0 else -out
    inner = [q.lerp(mid, .20) - out * .0004 for q in lip]
    p.loft([lip, [q.lerp(mid, .05) + out * .0016 for q in lip], inner, [q.lerp(mid, .15) - out * .007 for q in inner]][::-1], "enamel", colour=lambda c: "#0e1518" if (c - mid).dot(out) < -.003 else "#22424f", soft=True)
    for s in (-1, 1):
        # An ear: a plate against the dome with two rivets, and the loop that the wire goes through.
        e = Vector((0, .1110, s * .0815))
        tilt = place(e, (s * 48, 0, 0))
        p.box((.026, .0024, .016), tuple(e), "enamel", (s * 48, 0, 0), bevel=.0012, colour="#28505f")
        for x in (-.0088, .0088):
            p.lathe([(.0032, 0), (.0026, .0012), (0, .0016)], tuple(tilt @ Vector((x, .0011, s * .002))), "steel", 7, (s * 48, 0, 0), caps=False)
        p.tube([(-.0050, .1130, s * .0830), (-.0050, .1215, s * .0862), (-.0032, .1245, s * .0872), (.0032, .1245, s * .0872), (.0050, .1215, s * .0862), (.0050, .1130, s * .0830)], .0020, "steel", seg=6)
    H = .2620
    bail = [(0, .1205, -.0835), (0, .1200, -.0905), (0, .1300, -.0945), (0, .1760, -.0985), (0, .2200, -.0880), (0, .2520, -.0640), (0, H, -.0480)]
    p.curve(bail + [(0, H, .0480)] + [(x, y, -z) for x, y, z in bail[-2::-1]], .0021, "steel", seg=6, steps=3)
    p.lathe([(0, -.0520), (.0076, -.0508), (.0084, -.0460), (.0072, -.0425), (.0094, -.0385), (.0122, -.0130), (.0122, .0130), (.0094, .0385), (.0072, .0425), (.0084, .0460), (.0076, .0508), (0, .0520)],
            (0, H, 0), "hw_lumber", 12, (90, 0, 0), caps=False, colour="#9a6b45")



def turned(p, line, radii, rng, colour, seg=12, **k):
    """A round of wood off the lathe, along points, with the grain of one board on it and none of the gaps between."""
    since = len(p.bm.faces)
    p.tube(line, radii, "hw_lumber", seg=seg, _smooth=True, colour=colour, **k)
    p.bm.faces.ensure_lookup_table()
    u0, v0 = rng.choice(STRIPS)[0] + .008, rng.random()
    for f in p.bm.faces[since:]:
        for l in f.loops:
            u, v = l[p.uv].uv
            l[p.uv].uv = (u0 + abs(u) % .10, v0 + v)


def spade(p, rng):
    """A digging spade, 1.08 m: a dished blade with its shoulders turned over to take a boot, a socket drawn out of the same steel,
    closed round an ash shaft and riveted twice, and a crossbar through the top of it. Its edge is at y = 0; the front looks to +z."""
    back = lambda y: -.21 * y + .004 * math.sin(min(1, y / .5) * math.pi)       # how the whole of it leans
    seed = rng.uniform(0, 90)

    def blade(u, v):
        t = 2 * u - 1
        low, high = .007 + .017 * abs(t) ** 5 + .004 * t * t, .296 + .012 * (1 - min(1, abs(t) * 2.4)) ** 2
        y = low + (high - low) * v
        x = t * (.0800 + .0045 * v) * (1 - .035 * (1 - v) ** 3 * abs(t))
        roll = max(0, (y - .287) / .011) * min(1, abs(t) * 4) if v == 1 else 0        # the tread
        return Vector((x, y - .004 * roll, back(y) + .0125 * t * t + .005 * (1 - v) + .0085 * roll))

    def used(c):
        """Bright where it goes through the ground, brown above that, and earth still on it."""
        rust = noise.noise(c * 21 + Vector((seed, 0, 0))) + .5 * noise.noise(c * 60)
        worn = mix("#e4e3de", "#8f8b84", max(0, min(1, (c.y - .03) / .10 + .4 * rust)))
        return mix(worn, "#5a3a28", max(0, min(1, (c.y - .13) / .12 + 1.1 * rust)) * .8)
    p.sheet(blade, 8, 9, "steel", thick=.0026, colour=used)
    # The socket: a rib up the blade that opens into a tube.
    line = [(0, y, back(y) + z) for y, z in ((.150, .002), (.200, .004), (.250, .005), (.300, .004), (.340, .001), (.400, 0), (.470, 0), (.498, 0))]
    p.tube(line, [.0030, .0085, .0130, .0165, .0188, .0186, .0180, .0176], "steel", seg=14, _smooth=True, colour=lambda c: mix("#77736c", "#50392b", max(0, min(1, .4 + 1.4 * noise.noise(c * 30)))))
    for y in (.405, .462):
        for s in (-1, 1):
            p.lathe([(.0050, 0), (.0042, .0018), (0, .0028)], (0, y, back(y) + s * .0180), "steel", 8, (s * 90, 0, 0), caps=False, colour="#8d857a")
    held = lambda c: mix("#a98a66", "#6b4e37", max(0, min(1, .30 + .9 * noise.noise(c * 8) + .5 * math.exp(-((c.y - .74) / .12) ** 2))))
    ys = (.470, .520, .600, .700, .800, .900, .980, 1.036, 1.062)
    turned(p, [(0, y, back(y) + .010 * math.sin((y - .5) * 2.7) ** 2) for y in ys], [.0166, .0166, .0170, .0168, .0162, .0158, .0162, .0185, .0170], rng, held)
    y = 1.066
    bar = [(-.0690, .0060), (-.0670, .0100), (-.0580, .0136), (-.0400, .0140), (-.0180, .0162), (0, .0170), (.0180, .0162), (.0400, .0140), (.0580, .0136), (.0670, .0100), (.0690, .0060)]
    turned(p, [(x, y + .0035 * (1 - (x / .069) ** 2), back(y) + .010) for x, _ in bar], [q for _, q in bar], rng, held)
    p.tube([(0, 1.044, back(1.044) - .010), (0, 1.044, back(1.044) + .031)], .0030, "steel", seg=7, colour="#8d857a")


def skillet(p, at, yaw):
    """A copper pan of a hand's breadth, tinned inside and black where the fat burnt on, on a tang of brass with a turned handle. It lies along -z."""
    m = place(at, (0, yaw, 0))
    hot = lambda c: mix("#d8925f", "#4a2c1e", max(0, min(1, .20 + 1.0 * noise.noise(c * 26) + 14 * (.016 - (c.y - at[1])))))
    tin = lambda c: mix("#c9bda6", "#3b2c22", max(0, min(1, .55 + .9 * noise.noise(c * 21) - 9 * max(0, math.hypot(c.x - m.translation.x, c.z - m.translation.z) - .050))))
    p.lathe([(0, .0006), (.066, 0), (.0725, .0022), (.0790, .0100), (.0895, .0400), (.0955, .0440)], m.translation, "copper", 32, caps=False, colour=hot)
    p.lathe([(.0955, .0440), (.0962, .0456), (.0950, .0470), (.0895, .0445)], m.translation, "brass_dull", 32, caps=False, colour="#e0c08c")
    p.lathe([(.0895, .0445), (.0765, .0112), (.0700, .0036), (0, .0024)], m.translation, "steel", 32, caps=False, colour=tin)
    q = lambda *c: m @ Vector(c)
    p.loft([[q(x * w, y + h, z) for x, h in ((-1, -.0016), (1, -.0016), (1, .0016), (-1, .0016))] for z, y, w in ((-.0860, .0290, .0170), (-.0905, .0325, .0160), (-.0985, .0400, .0085), (-.1200, .0475, .0062), (-.1420, .0530, .0062))], "brass_dull", soft=False)
    for x in (-.010, .010):
        p.lathe([(.0034, 0), (.0028, .0014), (0, .0020)], q(x, .0312, -.0900), "copper", 8, (-62, yaw, 0), caps=False)
    line = [q(0, .0530 + .23 * z, -.140 - z) for z in (0, .003, .010, .014, .018, .045, .075, .098, .107, .112)]
    p.tube(line, [.0070, .0086, .0088, .0066, .0076, .0098, .0090, .0104, .0088, .0040], "enamel", seg=12, _smooth=True, colour=lambda c: mix("#6b2a22", "#34150f", max(0, min(1, .4 + noise.noise(c * 40)))))
    p.tube([line[-1] + (line[-1] - line[-2]).normalized() * .0055 + (m.to_3x3() @ Vector((0, sin(a), -cos(a)))) * .0065 for a in range(0, 361, 36)], .0014, "brass_dull", seg=5)


def spool(p, turn=0):
    """The two hubs of a cassette, white, with six teeth each for the spindles, and the rims of the holes that they show through."""
    m, n = place(rot=(0, 0, turn)), 12
    for x in (-.0217, .0217):
        c = Vector((x, .0029, 0))
        round_ = lambda r, z, dent=0: [m @ (c + Vector((cos(360 * k / n) * (r - dent * (k % 2)), sin(360 * k / n) * (r - dent * (k % 2)), z))) for k in range(n)]
        star = [round_(.0052, .0018), round_(.0043, .0018, .0015), round_(.0043, -.0018, .0015), round_(.0052, -.0018)]
        rims = [[round_(.0066, s * .0034), round_(.0049, s * .0034)] for s in (1, -1)]
        for rings, spot, tint in ((star, (.7441, .162), "#f2ecdc"), (rims[0], (.002, .428), "#ffffff"), (rims[1][::-1], (.002, .428), "#ffffff")):
            b = bmesh.new()
            made = [[b.verts.new(q) for q in ring] for ring in rings]
            for lo, hi in zip(made, made[1:]):
                for i in range(n):
                    b.faces.new([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]])
            p._take(b, "hw_kit", place(), smooth=False, uv_all=spot, colour=tint)


def burning_stick(p, wood, rng):
    """A branch that somebody broke off: bark with knots in it, two twigs snapped short, one end torn, the other burnt to a stump of coal,
    cracked across as burnt wood is, grey with ash where it has gone out. wood: a line through the middle of it, the hand's end first."""
    pts, _ = through(wood, 0, 6)
    m, seed = len(pts) - 1, rng.uniform(0, 90)
    knots = ((.24, .0032), (.445, .0050), (.60, .0026))
    size = lambda t: .0132 + .0030 * math.sin(math.pi * min(1, t * 1.15)) ** .8 - .0028 * t + sum(h * math.exp(-((t - at) / .018) ** 2) for at, h in knots) + .0012 * noise.noise(Vector((t * 17, seed, 0)))
    split = round(.66 * m)
    n = 10

    def skin(rows, mat, along, colour):
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        made = []
        for q, d, r_, wild in rows:
            side = d.cross(Vector((0, 1, 0))).normalized()
            up = side.cross(d)
            made.append([b.verts.new(q + (side * cos(360 * k / n) + up * sin(360 * k / n)) * r_ * (1 + wild * noise.noise(Vector((cos(360 * k / n) * 2, sin(360 * k / n) * 2, q.z * 30 + seed))))) for k in range(n)])
        for i in range(len(rows) - 1):
            for k in range(n):
                f = b.faces.new([made[i][k], made[i][(k + 1) % n], made[i + 1][(k + 1) % n], made[i + 1][k]])
                for l, (x, y) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                    l[uv].uv = (x / n * along[0], (rows[y][0] - rows[0][0]).length * along[1])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        b.normal_update()
        mid = made[0][0].co - rows[0][0]
        if b.faces[:][0].normal.dot(b.faces[:][0].calc_center_median() - rows[0][0]) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, mat, place(), uv="keep", colour=colour, soft_to=75)
    way = lambda i: (pts[min(m, i + 1)] - pts[max(0, i - 1)]).normalized()
    # The bark, which curls away from what has burnt.
    lip = [(pts[i], way(i), size(i / m), .16) for i in range(split + 1)]
    lip += [(pts[split] + way(split) * .009, way(split), size(.66) * 1.10, .5), (pts[split] + way(split) * .010, way(split), size(.66) * .84, .4)]
    skin(lip, "hw_bark", (.25, 3.0), lambda c: mix("#ffffff", "#1d1613", max(0, min(1, (c.z - .40) * 7 + .5 * noise.noise(c * 30)))))
    char = [(pts[i], way(i), size(i / m) * (.92 - .22 * ((i - split) / (m - split)) ** 2), .30) for i in range(split, m + 1)]
    ash = lambda c: mix("#ffffff", (2.6, 2.4, 2.2), max(0, min(1, 1.5 * noise.noise(c * 38 + Vector((seed, 0, 0))) + .12)))
    skin(char, "hw_char", (.5, 3.1), ash)
    # The torn end: a rim of bark and long splinters of white wood.
    d = -way(0)
    side = d.cross(Vector((0, 1, 0))).normalized()
    up = side.cross(d)
    rim = [pts[0] + (side * cos(36 * k) + up * sin(36 * k)) * size(0) * .97 + d * .0015 for k in range(10)]
    tips = [pts[0] + (side * cos(36 * k) + up * sin(36 * k)) * size(0) * .62 + d * (.009 + .016 * max(0, noise.noise(Vector((k * 1.7, seed, 4))) + .3)) for k in range(10)]
    heart = pts[0] + d * .007
    p.mesh(rim + tips + [heart], [[k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k] for k in range(10)] + [[10 + k, 10 + (k + 1) % 10, 20] for k in range(10)], "hw_wood_split", closed=False, smooth=False, colour="#cdb08a")
    # Twigs, each on a collar of its own, and snapped.
    for t, turn, long, thin in ((.445, 62, .070, .0058), (.24, 205, .024, .0052), (.60, -40, .032, .0044)):
        i = round(t * m)
        d = way(i)
        side = d.cross(Vector((0, 1, 0))).normalized()
        out = (side * cos(turn) + side.cross(d) * sin(turn)).normalized()
        root = pts[i] + out * size(t) * .5
        bend = [root, root + (out + d * .25) * size(t) * .9, root + (out + d * .55) * (size(t) + long * .45), root + (out * 1.05 + d * .75) * (size(t) + long * .8)]
        p.curve(bend, [thin * 1.8, thin * 1.15, thin, thin * .72], "hw_bark", seg=7, steps=2, colour="#ffffff" if t < .5 else "#4a3b32")
        end = bend[-1]
        e = (bend[-1] - bend[-2]).normalized()
        p.tube([end - e * .001, end + e * .004], [thin * .66, thin * .1], "hw_wood_split", seg=5, colour="#cdb08a", caps=False)


def soda(p, full):
    """A brown bottle, 22 cm high, with a paper label and a crown cork: 21 teeth."""
    p.lathe([(0, .0050), (.0255, .0002), (.0296, .0022), (.0304, .0090), (.0302, .1120), (.0286, .1290), (.0232, .1485), (.0172, .1680), (.0140, .1860), (.0132, .1985),
             (.0151, .2008), (.0148, .2042), (.0134, .2058), (.0143, .2080), (.0140, .2138), (.0104, .2140), (.0098, .2090)], (0, 0, 0), "glass_amber", 26, caps=False)
    spun(p, [(.0302, .0396), (.0316, .0402), (.0315, .0976), (.0300, .0982)], "hw_board_x", LABEL, 26, turned=True)
    if not full:
        return
    # As full as they are filled. It is so dark that nobody sees through it.
    p.lathe([(0, .0080), (.0262, .0086), (.0283, .0150), (.0282, .1130), (.0262, .1290), (.0208, .1480), (.0150, .1680), (0, .1682)], (0, 0, 0), "enamel", 16, caps=False,
            colour=lambda c: mix("#2c0e05", "#9a5a2a", max(0, (c.y - .160) * 100)))
    n, y0 = 42, .2052
    crown = lambda r, y, tooth=0, drop=0: [((r + tooth * (i % 2)) * cos(360 * i / n), y0 + y - drop * (i % 2), (r + tooth * (i % 2)) * sin(360 * i / n)) for i in range(n)]
    b = bmesh.new()
    rows = [[b.verts.new(q) for q in row] for row in (crown(.0148, .0004, .0016, .0006), crown(.0145, .0050, .0005), crown(.0138, .0088), crown(.0116, .0098))]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(n):
            b.faces.new([lo[i], hi[i], hi[(i + 1) % n], lo[(i + 1) % n]])
    b.faces.new(rows[-1][::-1])
    p._take(b, "steel", place(), colour="#c8b27a", soft_to=60)


def beach_ball(p, R=.15, at=(0, .15, 0), rot=(0, 0, 0)):
    """Six gores of vinyl welded together, a round patch where their points meet, and the valve pushed in beside one. The welds
    draw the skin in, and it puckers towards the patches."""
    to = place(at, rot)
    u0, v0, u1, v1 = VINYL
    ways = (0, .09, .28, .50, .72, .91, 1)
    n = 16

    def skin(a, t, lift=0):
        """a: degrees round; t: from pole to pole."""
        weld = abs((a / 60 + .5) % 1 - .5) * 60 * math.sin(math.pi * t) + .8
        pole = min(t, 1 - t)
        r = R * (1 - .017 * math.exp(-(weld / 4.2) ** 2)) + .0016 * math.exp(-pole * 14) * cos(a * 18) + lift
        e = 180 * t
        return Vector((sin(e) * sin(a) * r, cos(e) * r, sin(e) * cos(a) * r))
    for g, colour in enumerate(("#f3efe6", "#4f9ad2", "#f3efe6", "#d8324a", "#f3efe6", "#f2b230")):
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        made = [[b.verts.new(to @ skin(60 * (g + w), .06 + .88 * j / n)) for w in ways] for j in range(n + 1)]
        for j in range(n):
            for i in range(len(ways) - 1):
                f = b.faces.new([made[j][i], made[j][i + 1], made[j + 1][i + 1], made[j + 1][i]])
                for l, (x, y) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    l[uv].uv = (u0 + (u1 - u0) * ((y / n) * (1 if g % 2 else -1) % 1.0001), v0 + (v1 - v0) * ways[x])
        b.normal_update()
        if sum(f.normal.dot(f.calc_center_median() - to.translation) for f in b.faces) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "hw_ware", place(), uv="keep", colour=colour, soft_to=75)
    for s in (1, -1):
        cap = lambda e, lift: (sin(e) * (R + lift), s * cos(e) * (R + lift))
        rows = [cap(13.4, -.0030), cap(13.0, .0012), cap(11.2, .0006), cap(6, .0016), (0, s * (R + .0016))]
        spun(p, rows[::s], "hw_ware", (u0 + .02, v0 + .02, u0 + .15, v1 - .02), 24, at, rot, disc=.036, colour="#d8324a" if s > 0 else "#f3efe6")
    # The valve: a skirt welded to the skin, a stem that was not pushed all the way in, its stopper on a tongue.
    q = skin(30, .15)
    stand = to @ (Matrix.Translation(q) @ Vector((0, 1, 0)).rotation_difference(q.normalized()).to_matrix().to_4x4())
    b = bmesh.new()
    rows, m = [(.0125, -.0010), (.0118, .0012), (.0062, .0016), (.0054, .0030), (.0052, .0062), (.0072, .0066), (.0072, .0088), (.0060, .0096)], 12
    made = [[b.verts.new(stand @ Vector((r * cos(360 * i / m), y, r * sin(360 * i / m)))) for i in range(m)] for r, y in rows]
    for lo, hi in zip(made, made[1:]):
        for i in range(m):
            b.faces.new([lo[i], hi[i], hi[(i + 1) % m], lo[(i + 1) % m]])
    b.faces.new(made[-1][::-1])
    p._take(b, "enamel", place(), colour="#e9e4d6", soft_to=40)
    p.curve([tuple(stand @ Vector(v)) for v in ((.0066, .0078, 0), (.0110, .0074, 0), (.0118, .0040, 0), (.0100, .0010, 0))], .0011, "enamel", seg=5, steps=3, colour="#e9e4d6")


def duck(p, s=1.0):
    """A bath duck, 19 cm from breast to tail. It looks along +z and floats with its foot at 0."""
    # Height, middle, how far back, how far forward, half as wide, how much its back end is pinched, how far that is lifted.
    rows = [(0, 0, .046, .044, .036, 0, 0), (.005, 0, .062, .055, .049, 0, 0), (.022, 0, .079, .070, .0615, .04, .004), (.042, 0, .088, .0745, .0655, .12, .012), (.058, 0, .096, .0710, .0625, .34, .022),
            (.070, .001, .103, .0650, .0555, .62, .031), (.0785, .002, .1075, .0575, .0465, .80, .0375), (.0840, .003, .1060, .0520, .0400, .84, .0375), (.0880, .006, .0820, .0455, .0375, .60, .0130), (.0925, .013, .0560, .0380, .0345, .20, .0010),
            (.0980, .0200, .0400, .0310, .0315, 0, 0), (.1035, .0235, .0320, .0290, .0296, 0, 0)]
    H, C = .0385, Vector((0, .1330, .0265))
    for e in (-38, -20, -3, 14, 31, 48, 63, 77):
        rows.append((C.y + H * sin(e), C.z, H * cos(e), H * cos(e), H * cos(e) * .985, 0, 0))
    n = 22

    def ring(y, z, back, fore, w, pinch, lift):
        out = []
        for i in range(n):
            a = 360 * i / n
            b = max(0, -cos(a))
            out.append(Vector((w * sin(a) * (1 - pinch * b ** 1.3), y + lift * b ** 2.2, z + (fore if cos(a) > 0 else back) * cos(a))) * s)
        return out
    skin = lambda c: mix("#b9741a", "#f3a71c", max(0, min(1, .45 + c.y / s * 26)))
    full = [rows[0], *eased(rows[1:9], 2), *rows[9:]]
    p.loft([ring(*q) for q in full] + [[Vector((0, C.y + H, C.z)) * s]], "enamel", colour=skin)

    def side(y, z):
        """How far out its flank is there."""
        y = max(.001, min(.0885, y))
        i = next(i for i in range(len(rows) - 1) if y <= rows[i + 1][0])
        k = (y - rows[i][0]) / (rows[i + 1][0] - rows[i][0])
        _, m, back, fore, w, pinch, _ = (a + (b - a) * k for a, b in zip(rows[i], rows[i + 1]))
        c = max(-.999, min(.999, (z - m) / (fore if z > m else back)))
        return w * math.sqrt(1 - c * c) * (1 - pinch * max(0, -c) ** 1.3)
    for e in (-1, 1):
        # A wing, moulded on: round in front, three feathers behind, its tip a little up.
        lay = ((1.0, -.0020), (.96, .0034), (.80, .0060), (.45, .0078))
        made = []
        for k, lift in lay:
            row = []
            for i in range(30):
                a = 360 * i / 30
                l, h = .043 * cos(a), .0215 * sin(a) * (1 - .35 * max(0, -cos(a)))
                if cos(a) < 0:  # the ends of the feathers
                    l *= 1.04 + .22 * abs(cos(a * 3.0)) ** .7
                l, h = l * k, h * k
                z, y = -.016 + l + .10 * h, .0520 + h - .30 * min(0, l) - .06 * max(0, l)
                row.append(Vector((e * (side(y, z) + lift), y, z)) * s)
            made.append(row)
        z, y = -.016, .0525
        made.append([Vector((e * (side(y, z) + .0080), y, z)) * s])
        b = bmesh.new()
        vs = [[b.verts.new(q) for q in row] for row in made]
        for lo, hi in zip(vs, vs[1:]):
            for i in range(30):
                j = (i + 1) % 30
                b.faces.new([lo[i], hi[0], lo[j]] if len(hi) == 1 else [lo[i], hi[i], hi[j], lo[j]])
        b.normal_update()
        if sum(f.normal.x * e for f in b.faces) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, "enamel", place(), colour="#f6ae24", soft_to=80)
        # An eye, painted: white, a black round, a light in it.
        d = Vector((e * sin(34) * cos(15), sin(15), cos(34) * cos(15)))
        q = Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4()
        for r, high, up, colour in ((.0082, .0014, .0, "#f4efe2"), (.0058, .0012, .0012, "#15130f"), (.0017, .0008, .0021, "#ffffff")):
            m = Matrix.Translation((C + d * (H - .0002 + up) + (Vector((0, .0022, 0)) + Vector((-.0012, 0, 0)) if r < .002 else Vector())) * s) @ q
            b = bmesh.new()
            k_ = 16 if r > .002 else 8
            rim, mid_ = [b.verts.new(m @ Vector((r * cos(360 * i / k_) * s, -.0012 * s, r * 1.16 * sin(360 * i / k_) * s))) for i in range(k_)], [b.verts.new(m @ Vector((r * .7 * cos(360 * i / k_) * s, high * .75 * s, r * .8 * sin(360 * i / k_) * s))) for i in range(k_)]
            for i in range(k_):
                b.faces.new([rim[i], mid_[i], mid_[(i + 1) % k_], rim[(i + 1) % k_]])
            b.faces.new(mid_[::-1])
            b.normal_update()
            if sum((f.normal for f in b.faces), Vector()).dot(d) < 0:
                bmesh.ops.reverse_faces(b, faces=b.faces[:])
            p._take(b, "enamel", place(), colour=colour, soft_to=80)
    # The bill: the upper half broad and turned up at the end, the lower half under it, and the line of a smile between.
    red = "#d5451b"
    oval = lambda z, w, up, down, y: [Vector((w * cos(360 * i / 18), y + (up if sin(360 * i / 18) > 0 else down) * sin(360 * i / 18) + .0034 * abs(cos(360 * i / 18)) ** 2.5, z)) * s for i in range(18)]
    p.loft([oval(.052, .0175, .0100, .0040, .1262), oval(.0640, .0190, .0088, .0030, .1250), oval(.0720, .0200, .0062, .0026, .1238), oval(.0800, .0186, .0046, .0024, .1244), oval(.0862, .0140, .0036, .0022, .1262), oval(.0890, .0070, .0022, .0014, .1274)], "enamel", colour=red)
    p.loft([oval(.052, .0150, .0020, .0070, .1212), oval(.0660, .0160, .0014, .0056, .1206), oval(.0745, .0150, .0012, .0040, .1206), oval(.0805, .0090, .0008, .0022, .1212)], "enamel", colour="#bb3614")
    for e in (-1, 1):
        p.ball(.0014 * s, tuple(Vector((e * .0052, .1320, .0700)) * s), "ink", (1, .7, 1.6), seg=6)
    p.lathe([(0, -.0004), (.0075, -.0006), (.0085, .0004), (.0085, .0020)], (0, 0, 0), "enamel", 12, caps=False, scale=s, colour="#c98418")  # where it whistles


def agaric(p, s, at, age, rng):
    """A fly agaric; s is its height, about. age: 0 has just burst its veil, 1 is a dome, 2 has opened flat, its rim turning up."""
    at = Vector(at)
    turn, lean = rng.uniform(0, 360), (rng.uniform(-.05, .05), rng.uniform(-.05, .05))
    tops = ([(.215, .455), (.272, .490), (.305, .560), (.312, .635), (.292, .715), (.240, .790), (.150, .845), (.060, .866), (0, .868)],
            [(.436, .520), (.462, .535), (.460, .580), (.428, .655), (.366, .735), (.270, .806), (.150, .852), (.055, .868), (0, .870)],
            [(.500, .640), (.535, .665), (.530, .690), (.480, .722), (.390, .748), (.270, .772), (.140, .792), (.050, .798), (0, .798)])[age]
    under = ([(.090, .500), (.150, .478), (.215, .455)], [(.084, .610), (.250, .566), (.436, .520)], [(.080, .690), (.280, .680), (.500, .640)])[age]
    rows = ([(0, -.04), (.150, -.04), (.205, .02), (.215, .075), (.195, .110), (.202, .125), (.170, .165), (.176, .180), (.140, .235), (.118, .350), (.108, .520)],
            [(0, -.04), (.115, -.04), (.168, .01), (.176, .050), (.158, .078), (.166, .092), (.140, .120), (.146, .135), (.112, .185), (.096, .330), (.090, .625)],
            [(0, -.04), (.105, -.04), (.146, .00), (.152, .036), (.136, .060), (.142, .074), (.120, .100), (.124, .115), (.096, .170), (.082, .380), (.082, .700)])[age]
    tilt = lambda q: Vector((q.x + lean[0] * q.y, q.y, q.z + lean[1] * q.y))
    wave = lambda q: tilt(q + Vector((0, (.010 + .014 * (age == 2)) * noise.noise(Vector((q.x * 4 + turn, 0, q.z * 4))) * min(1, math.hypot(q.x, q.z) * 2.4), 0)))
    lift = lambda f: (lambda q: at + f(q) * s)
    tiny = s < .11  # one that nobody bends down to
    n = 16 if tiny else (18, 22, 24)[age]
    spun(p, rows[1::2] + rows[-1:] if tiny else rows[1:], "hw_board_x", STEM, 10 if tiny else 12, rot=(0, 0, 0), shape=lift(tilt))
    spun(p, under, "hw_board_x", GILLS, n, disc=under[-1][0] * 1.03, shape=lift(wave), colour="#efe4cc" if age else "#d9cba8")
    long = sum(math.dist(a, b) for a, b in zip(tops, tops[1:]))
    spun(p, tops, "hw_ware", CAPS[int(s * 997) % 2], n, disc=-long, shape=lift(wave), soft=89)
    # The skirt that the cap left behind when it opened: thin, torn along its edge.
    y = (.0, .455, .560)[age]
    if age:
        torn = lambda q: tilt(q + Vector((0, .030 * noise.noise(Vector((q.x * 22, turn, q.z * 22))) * (math.hypot(q.x, q.z) > .13), 0)))
        spun(p, [(.092, y), (.128, y - .022), (.166, y - .066), (.172, y - .084)], "hw_board_x", (STEM[0], STEM[1] + .16, STEM[2], STEM[3]), 16, shape=lift(torn))
    # The large pieces of the veil, that stand up off the cap.
    many = 7 if tiny else (15, 13, 11)[age]
    for k in range(many):
        a, t = turn + k * 137.5, math.sqrt((k + .4) / many) * .90
        far = t * long
        for q, w in zip(tops[::-1], tops[-2::-1]):
            d = math.dist(q, w)
            if far <= d:
                r, y = q[0] + (w[0] - q[0]) * far / d, q[1] + (w[1] - q[1]) * far / d
                out = Vector((q[1] - w[1], w[0] - q[0], 0)).normalized()
                break
            far -= d
        w, h = (.046 - .020 * t) * rng.uniform(.7, 1.25), rng.uniform(.012, .022)
        stand = Matrix.Rotation(math.radians(-a), 4, "Y") @ Matrix.Translation((r, y, 0)) @ Vector((0, 1, 0)).rotation_difference(out).to_matrix().to_4x4()
        b = bmesh.new()
        m = 6
        k0 = [rng.uniform(.75, 1.2) for _ in range(m)]
        lo, hi = ([b.verts.new(at + wave(stand @ Vector((cos(60 * i) * w * f * k0[i], up, sin(60 * i) * w * f * k0[i] * 1.15))) * s) for i in range(m)] for f, up in ((1, -.006), (.62, h)))
        for i in range(m):
            b.faces.new([lo[i], hi[i], hi[(i + 1) % m], lo[(i + 1) % m]])
        b.faces.new(hi[::-1])
        p._take(b, "white", place(), colour=lambda c: "#efe5cc", soft_to=50)


def sleeping_bag(p, at, yaw, shell, rng):
    """A square-cut sleeping bag, 80 by 190 cm, its head at +z: sewn across every hand and a half, a brushed lining, and its top turned
    down so that one can get in. shell: the colour of the outside."""
    W, L, hem = .80, 1.90, .022
    to = place(at, (0, yaw, 0))
    foot, head = -L / 2, L / 2
    seed = Vector((rng.uniform(0, 50), rng.uniform(0, 50), 0))
    crease = lambda x, z, k=1.0: noise.noise(Vector((x * 3.1 * k, z * 5.2 * k, 0)) + seed)
    # The under half: a thin mattress. Its lining shows at the head.
    p.loft([[to @ Vector((x, y, z)) for x, z in rrect(W - 2 * i, L - 2 * i, .11 - i, 3)] for y, i in ((0, .020), (.012, .002), (.024, 0), (.034, .012))], "hw_bag_shell", colour=shell)
    lining = lambda x, z: .053 + .009 * crease(x, z) * min(1, (W / 2 - abs(x)) * 8)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    cols, deep = [-.5, -.44, -.28, -.1, .1, .28, .44, .5], [.10, .24, .42, .58, .72, .84, .915, .938]
    made = []
    for z in deep:
        inset = max(0, .10 - math.sqrt(max(0, .10 ** 2 - max(0, z - (head - .11)) ** 2)))
        made.append([(u * 2 * (W / 2 - .014 - inset), z) for u in cols])
    grid_ = [[b.verts.new(to @ Vector((x, lining(x, z) if 0 < i < 7 and 0 < j < len(deep) - 1 else .030, z))) for i, (x, z) in enumerate(row)] for j, row in enumerate(made)]
    for j in range(len(deep) - 1):
        for i in range(7):
            f = b.faces.new([grid_[j][i], grid_[j + 1][i], grid_[j + 1][i + 1], grid_[j][i + 1]])
            for l, (a, c) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = (made[a][c][0] / .36, made[a][c][1] / .36)
    p._take(b, "hw_flannel", place(), uv="keep", soft_to=80)
    # The upper half, in baffles that bulge between their seams. It ends where it is turned back, which is not quite straight across.
    fold = lambda u: .30 + .10 * (u - .5) + .012 * math.sin(u * 9 + seed.x)
    step_, nu = .158, 10
    zs = []
    z = foot
    while z < .30:
        zs += [z + step_ * k for k in (0, .10, .5, .90)]
        z += step_

    def quilt(u, z):
        """Where its skin is: u from 0 to 1 across."""
        near_ = max(0, .11 - (z - foot))
        half = W / 2 - .004 - (.11 - math.sqrt(max(0, .11 ** 2 - near_ ** 2)))
        x = (2 * u - 1) * half
        e = min(1, (1 - abs(2 * u - 1)) * half / .15)
        body = math.sqrt(max(0, 1 - (1 - e) ** 2)) * min(1, .25 + (z - foot) / .16)
        k = ((z - foot) / step_) % 1
        puff = abs(math.sin(math.pi * k)) ** .55
        return Vector((x, .030 + body * (.036 + .034 * puff + .016 * crease(x, z) + .010 * crease(x, z, 3.1) * puff), z))
    rows = [[quilt(i / nu, min(z, fold(i / nu))) for i in range(nu + 1)] for z in zs]
    # Smaller at the edges, where it goes round.
    ways = [0, .035, .11, .24, .40, .55, .70, .82, .91, .968, 1]
    rows = [[quilt(u, min(z, fold(u))) for u in ways] for z in zs]
    while len(rows) > 2 and all((a - c).length < 1e-6 for a, c in zip(rows[-1], rows[-2])):
        rows.pop()
    b = bmesh.new()
    made = [[b.verts.new(to @ q) for q in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(nu):
            b.faces.new([made[j][i], made[j + 1][i], made[j + 1][i + 1], made[j][i + 1]])
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
    b.normal_update()
    if sum((f.normal for f in b.faces), Vector()).y < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_bag_shell", place(), colour=lambda c: shell, soft_to=80)
    # What is turned back: out of the bag, round, and down over it, with the lining up.
    long = .40

    def flap(u, t):
        z0 = fold(u)
        if t < 0:  # in the bag
            q = quilt(u, z0 - .05)
            return Vector((q.x, .046, z0 - .05))
        if t <= 1:  # round the fold
            top = quilt(u, z0 - .02).y + .024
            r = (top - .046) / 2
            q = quilt(u, z0)
            return Vector((q.x, .046 + r - cos(180 * t) * r, z0 + sin(180 * t) * .032))
        d = (t - 1) * long
        q = quilt(u, z0 - d)
        slack = .020 + .010 * crease(q.x, z0 - d, 1.7) + .008 * math.sin(u * 7 + d * 8)
        end = max(0, (t - 1.90) / .10)
        return Vector((q.x * (1.004 + .010 * crease(1, d)), q.y + slack * (1 - .7 * end) + .010 * (abs(2 * u - 1) > .95), z0 - d - .03 * (u - .5)))
    ts = [-1, 0, .25, .5, .75, 1, 1.12, 1.28, 1.44, 1.60, 1.76, 1.90, 2.0]
    rows = [[flap(u, t) for u in ways] for t in ts]
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    run = [0]
    for lo, hi in zip(rows, rows[1:]):
        run.append(run[-1] + (hi[nu // 2] - lo[nu // 2]).length)
    made = [[b.verts.new(to @ q) for q in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(nu):
            f = b.faces.new([made[j][i], made[j + 1][i], made[j + 1][i + 1], made[j][i + 1]])
            for l, (a, c) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = ((ways[c] - .5) * W / .36 + .31, run[a] / .36)
    b.normal_update()
    if sum((f.normal for f in list(b.faces)[-nu * 5:]), Vector()).y < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    p._take(b, "hw_flannel", place(), uv="keep", soft_to=85)
    # Its edge is bound with the stuff of the outside, and there is half a zip down either side.
    edge = [rows[j][0] for j in range(2, len(rows))] + [q for q in rows[-1][1:-1]] + [rows[j][-1] for j in range(len(rows) - 1, 1, -1)]
    p.tube([to @ q for q in edge], .0085, "hw_bag_shell", seg=6, _smooth=True, colour=mix(shell, "#000000", .35))
    # The zip that is still shut, and its slider where the fold begins.
    line = [quilt(1, z) + Vector((.004, .003, 0)) for z in (foot + .14, foot + .35, foot + .6, foot + .9, fold(1) - .02)]
    p.tube([to @ q for q in line], .0052, "ink", seg=5, _smooth=True)
    q = line[-1]
    p.box((.011, .007, .020), tuple(to @ (q + Vector((.002, .003, 0)))), "steel", (0, yaw, 0), bevel=.002)
    p.box((.002, .010, .030), tuple(to @ (q + Vector((.008, -.002, -.018)))), "steel", (8, yaw, 0), bevel=.0008)


def sawn(p, outline, y, k, cuts, mat="hw_wood_end", colour="#ffffff"):
    """The sawn end of a log, up: outline is its edge, as (x, z), k how much of the picture a metre is. cuts: (x, z, degrees, how long, how
    wide, how deep) of what an axe left in it, or of the cracks as it dried."""
    from mathutils.geometry import delaunay_2d_cdt
    pts, faces = [Vector(q) for q in outline], [list(range(len(outline)))]
    for x, z, a, long, wide, deep in cuts:
        w, s = Vector((sin(a), cos(a))), Vector((cos(a), -sin(a)))
        n = len(pts)
        m = Vector((x, z))
        pts += [m - w * long / 2, m - w * long * .2 + s * wide / 2, m + w * long * .2 + s * wide / 2, m + w * long / 2, m + w * long * .2 - s * wide / 2, m - w * long * .2 - s * wide / 2]
        faces.append(list(range(n, n + 6)))
    co, _, tris, _, _, was = delaunay_2d_cdt(pts, [], faces, 1, 1e-6)
    at = lambda q: (.5 + q[0] * k, .5 + q[1] * k)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    vs = [b.verts.new((q.x, y, q.y)) for q in co]
    for t, w in zip(tris, was):
        if any(i for i in w):
            continue
        f = b.faces.new([vs[i] for i in t])
        f.normal_update()
        if f.normal.y < 0:
            f.normal_flip()
        for l in f.loops:
            l[uv].uv = at((l.vert.co.x, l.vert.co.z))
    p._take(b, mat, place(), uv="keep", colour=colour)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    for i, (x, z, a, long, wide, deep) in enumerate(cuts):
        ring = [pts[len(outline) + i * 6 + j] for j in range(6)]
        w = Vector((sin(a), cos(a))) * long * .22
        bed = [Vector((x - w.x, y - deep, z - w.y)), Vector((x + w.x, y - deep, z + w.y))]
        up = [Vector((q.x, y, q.y)) for q in ring]
        for q in ((up[0], up[1], bed[0]), (up[1], up[2], bed[1], bed[0]), (up[2], up[3], bed[1]), (up[3], up[4], bed[1]), (up[4], up[5], bed[0], bed[1]), (up[5], up[0], bed[0])):
            f = b.faces.new([b.verts.new(c) for c in q])
            f.normal_update()
            if f.normal.y < 0:
                f.normal_flip()
            for l in f.loops:
                l[uv].uv = at((l.vert.co.x, l.vert.co.z))
    if cuts:
        p._take(b, mat, place(), uv="keep", smooth=False, colour=lambda c: mix("#2e2015", "#c4a98a", max(0, min(1, 1 - (y - c.y) / .012))))


def ice(p, at, wide, deep, rng, many=30):
    """What is left of a bag of ice: a bed of it, half melted together, and the cubes on top. No higher than a hand is wide."""
    x0, y0, z0 = at
    bed = lambda x, z: y0 + .034 * noise.noise(Vector((x * 9, 2, z * 9))) + .016 * noise.noise(Vector((x * 31, 5, z * 31)))
    patch(p, lambda u, v: (x0 + (u - .5) * wide, bed((u - .5) * wide, (v - .5) * deep), z0 + (v - .5) * deep), 12, 7, "lake_ice", lambda c: mix("#5f8791", "#e2eff1", max(0, min(1, .5 + (c.y - y0) * 24 + .5 * noise.noise(c * 60)))), (0, 1, 0))
    for _ in range(many):
        x, z = rng.uniform(-.46, .46) * wide, rng.uniform(-.44, .44) * deep
        w = rng.uniform(.032, .042)
        p.box((w, w * .82, w * 1.08), (x0 + x, bed(x, z) + w * .30, z0 + z), "lake_ice", (rng.uniform(-40, 40), rng.uniform(0, 90), rng.uniform(-40, 40)), bevel=0, taper=.84, colour=mix("#b9d3da", "#f2f9fa", rng.random()))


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
