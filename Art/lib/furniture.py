"""Things to put in a room. Legs splay, shelves sag a little, and no two of anything match."""
import math
import random

import bmesh
from kit import mix, place, through
from mathutils import Matrix, Vector, noise


def _leg(p, a, b, r0, r1, mat, seg=None):
    """A turned leg from its foot at a to its top at b, a little fuller below the top, cut level to stand flat."""
    h = b[1] - a[1]
    p.lathe([(r0 * .8, 0), (r0, .004), (r0 * 1.02, h * .04), (r0 + (r1 - r0) * .5, h * .45), (r1 * 1.04, h * .84), (r1, h)],
            a, mat, seg or max(10, 2 * round(r1 * 320)), lean=(b[0] - a[0], b[2] - a[2]))


def _more(rng):
    """Chance of its own, for things that were added later: it takes nothing from rng, so a room's other luck stays the same."""
    return random.Random(hash(rng.getstate()))


def _frame(at, yaw, roll=0):
    m = place(at, (0, yaw, roll))
    return m, lambda x, y, z: tuple(m @ Vector((x, y, z)))


def _pad(p, size, at, mat, yaw=0, crown=.3, cord=None, n=10):
    """Upholstery: a slab of (wide, tall, deep) about its middle, corners rounded, fuller in the middle than at its edges,
    with a cord sewn round where the top meets the sides."""
    w, h, d = size
    edge = min(h * .32, .035)
    count = 4 * n

    def rim(t, inset=0.0, k=.24):
        a = 2 * math.pi * t
        c, s = math.cos(a), math.sin(a)
        return math.copysign(abs(c) ** k, c) * (w / 2 - inset), math.copysign(abs(s) ** k, s) * (d / 2 - inset)

    def ring(y, inset, q=1.0):
        return [(x * q, y, z * q) for x, z in (rim(i / count, inset, .24 + .5 * (1 - q)) for i in range(count))]
    top, fall = h / 2, h * crown * .5
    rings = [[(0, top, 0)], ring(top - fall * .05, 0, .4), ring(top - fall * .22, 0, .72), ring(top - fall * .55, 0, .91), ring(top - fall - edge * .35, edge * .25),
             ring(top - fall - edge * 1.1, 0), ring(-h * .05, -h * .03)] + [ring(-h / 2 + edge, edge * .05), ring(-h / 2, edge * .9)]
    p.loft(rings, mat, at, (0, yaw, 0))
    if cord:
        m = place(at, (0, yaw, 0))
        path = [m @ Vector(q) for q in ring(top - fall - edge * .5, edge * .02)]
        p.tube([*path, path[0]], .006, cord, seg=5, _smooth=True)


def round_table(p, at, r, h, top, leg="walnut", splay=0.72, legs=3, thick=0.035, yaw=0, trim=None):
    x, y, z = at
    p.lathe([(r * 0.9, 0), (r * .965, thick * .12), (r * .992, thick * 0.35), (r, thick * 0.55), (r * .997, thick * 0.8), (r * 0.985, thick * .95), (r * 0.965, thick)],
            (x, y + h - thick, z), top, 48)
    if trim:
        c, e = y + h - thick * .45, thick * .22
        p.lathe([(r * .985, -e), (r + .003, -e), (r + .0055, -e * .5), (r + .0055, e * .5), (r + .003, e), (r * .985, e)], (x, c, z), trim, 48, caps=False)
    # What the legs are let into, and a hoop lower down that keeps them from spreading.
    hub = r * .3 + .03
    p.lathe([(hub * .86, 0), (hub, .012), (hub, .026)], (x, y + h - thick - .024, z), leg, 32)
    ways = [math.radians(yaw + 360 * i / legs) for i in range(legs)]
    top_at = y + h - thick - .012
    for a in ways:
        _leg(p, (x + math.sin(a) * r * splay, y, z + math.cos(a) * r * splay), (x + math.sin(a) * r * 0.3, top_at, z + math.cos(a) * r * 0.3),
             max(.011, min(.019, r * .04)), max(.017, min(.03, r * .065)), leg)
    k = .36
    rr = r * (splay + (.3 - splay) * k)
    p.tube([(x + math.sin(a) * rr, y + (top_at - y) * k, z + math.cos(a) * rr) for a in (2 * math.pi * i / 36 for i in range(37))], .0065, trim or leg, seg=6, _smooth=True)


def table(p, at, size, top, leg="walnut", yaw=0, thick=0.04, splay=0.08):
    """size is (wide, tall, deep)."""
    w, h, d = size
    m, P = _frame(at, yaw)
    p.box((w, thick, d), P(0, h - thick / 2, 0), top, (0, yaw, 0), bevel=min(.012, thick * .4), segments=2)
    deep = min(.075, h * .1)
    under = h - thick + .002
    ends = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            a = P(sx * (w / 2 - 0.05 + splay * 0.5), 0, sz * (d / 2 - 0.05 + splay * 0.4))
            b = (sx * (w / 2 - 0.12), under, sz * (d / 2 - 0.1))
            ends.append(b)
            _leg(p, a, P(*b), 0.015, 0.027, leg)
    # Rails between the legs, which is what stops a table from folding up.
    for sz in (-1, 1):
        p.box((w - .24, deep, .022), P(0, under - deep / 2 - .004, sz * (d / 2 - .1)), leg, (0, yaw, 0), bevel=.004)
    for sx in (-1, 1):
        p.box((.022, deep, d - .2), P(sx * (w / 2 - .12), under - deep / 2 - .006, 0), leg, (0, yaw, 0), bevel=.004)


def stool(p, at, r=0.17, h=0.46, seat="velvet_blue", leg="walnut", yaw=0, legs=4):
    x, y, z = at
    # A wooden pan, a cushion that has been sat on, and the cord that hides where one is tacked to the other.
    p.lathe([(r * .82, 0), (r * .93, .006), (r * .95, .018)], (x, y + h - .064, z), leg, 32)
    p.lathe([(r * 0.95, 0), (r * 1.01, 0.012), (r * 1.025, 0.026), (r * .985, .042), (r * 0.86, 0.054), (r * .6, .0605), (r * .3, .061), (0, 0.060)], (x, y + h - 0.047, z), seat, 32)
    p.tube([(x + math.sin(a) * r * .965, y + h - .046, z + math.cos(a) * r * .965) for a in (2 * math.pi * i / 32 for i in range(33))], .0055, seat, seg=5, _smooth=True)
    ways = [math.radians(yaw + 360 * (i + .5) / legs) for i in range(legs)]
    under = y + h - .055
    for a in ways:
        _leg(p, (x + math.sin(a) * r * 1.15, y, z + math.cos(a) * r * 1.15), (x + math.sin(a) * r * 0.6, under, z + math.cos(a) * r * 0.6), 0.011, 0.016, leg)
    k = .34
    rr, hoop = r * (1.15 - .55 * k), y + (under - y) * k
    if legs > 3:
        p.tube([(x + math.sin(a) * rr, hoop, z + math.cos(a) * rr) for a in (2 * math.pi * i / 32 for i in range(33))], .0065, leg, seg=6, _smooth=True)
    else:
        for a in ways:
            p.tube([(x, hoop, z), (x + math.sin(a) * rr, hoop, z + math.cos(a) * rr)], .0075, leg, seg=8)
        p.ball(.014, (x, hoop, z), leg, seg=12)


def chair(p, at, yaw=0, seat="velvet_blue", frame="walnut", h=0.45, w=0.44):
    """You sit facing the way yaw points."""
    m, P = _frame(at, yaw)
    # The front legs, and the back ones that go on up to carry the back.
    front = [((sx * w * 0.52, 0, w * 0.5), (sx * w * 0.42, h - .035, w * 0.4)) for sx in (-1, 1)]
    for a, b in front:
        _leg(p, P(*a), P(*b), 0.0115, 0.0175, frame)
    line, radii = through([(w * 0.5, 0, -w * 0.56), (w * 0.43, h * .94, -w * 0.42), (w * .435, h + .2, -w * .485), (w * 0.44, h + 0.43, -w * 0.62)], [0.0115, 0.018, .016, 0.0115], 3)

    def post(y):
        """Where the middle of the right-hand back post is at a height."""
        for a, b in zip(line, line[1:]):
            if a.y <= y <= b.y:
                return a.lerp(b, (y - a.y) / (b.y - a.y))
        return line[-1]
    for sx in (-1, 1):
        p.tube([P(sx * q.x, q.y, q.z) for q in line], radii, frame, seg=9, _smooth=True)
        p.ball(.0118, P(sx * line[-1].x, line[-1].y, line[-1].z), frame, seg=8)
    # Seat rails, and stretchers under them.
    rail, y = .042, h - .058
    p.box((w * .84, rail, .02), P(0, y, w * .4), frame, (0, yaw, 0), bevel=.004)
    p.box((w * .84, rail, .02), P(0, y, -w * .42), frame, (0, yaw, 0), bevel=.004)
    for sx in (-1, 1):
        p.box((.02, rail - .003, w * .82), P(sx * w * .425, y, -w * .01), frame, (0, yaw, 0), bevel=.004)
        a = Vector(front[1][0]).lerp(Vector(front[1][1]), .34)
        b = post(a.y + .012)
        p.tube([P(sx * a.x, a.y, a.z), P(sx * b.x, b.y, b.z)], .008, frame, seg=8)
    across = a.lerp(b, .5)
    p.box((w * .84, .008, w * .80), P(0, h - .046, 0), frame, (0, yaw, 0), bevel=0)  # the board the seat is tacked to
    p.tube([P(-across.x, across.y, across.z), P(*across)], .0075, frame, seg=8)
    _pad(p, (w * .98, .062, w * .96), P(0, h - .009, w * .01), seat, yaw, crown=.45, cord=seat, n=6)

    # The back: a padded rail bent to the shape of a back, and a bare one below it.
    def bow(t, y_, out=0.0):
        q = post(y_)
        return Vector((q.x * t, y_, q.z - .038 * (1 - t * t) + out))
    lo, hi = h + .255, h + .422
    prof = [(-.5, .88), (-.55, .5), (-.5, .12), (-.3, 0), (.3, 0), (.5, .12), (.58, .5), (.5, .88), (.3, 1), (-.3, 1)]
    rings = []
    for t, k in ((-1.045, .35), (-1.035, .8), (-.99, 1), *((i / 4, 1) for i in range(-3, 4)), (.99, 1), (1.035, .8), (1.045, .35)):
        c = (lo + hi) / 2
        rings.append([bow(t, c + (up - .5) * (hi - lo) * (k * .16 + .84), o * .036 * k) for o, up in prof])
    p.loft(rings, seat, at, (0, yaw, 0))
    p.tube([P(*bow(i / 4 - 1, h + .15)) for i in range(9)], .0095, frame, seg=8, _smooth=True)


def sofa(p, at, yaw=0, width=2.0, cloth="velvet_blue", feet="brass", cushions=None, depth=0.86):
    """An armful of a thing: one long back that comes round to be the arms, padded in channels, with loose seats in it."""
    m, P = _frame(at, yaw)
    seats = max(1, round(width / 0.75))
    half = width / 2

    # The middle of the back's thickness, from the front of one arm round to the front of the other, in even steps.
    fine = []
    for i in range(401):
        a = math.pi * i / 400
        fine.append(Vector((math.copysign(abs(math.cos(a)) ** 0.40, math.cos(a)) * half, 0, depth * 0.37 - abs(math.sin(a)) ** 0.55 * (depth * .81 - .1))))
    run = [0]
    for a, b in zip(fine, fine[1:]):
        run.append(run[-1] + (b - a).length)

    def path(s):
        i = max(1, next((k for k, v in enumerate(run) if v >= s), 400))
        q = fine[i - 1].lerp(fine[i], (s - run[i - 1]) / max(1e-9, run[i] - run[i - 1]))
        e = (fine[min(400, i + 7)] - fine[max(0, i - 8)]).normalized()
        return q, Vector((e.z, 0, -e.x))
    channels = max(9, round(run[-1] / .16) | 1)
    each = 3
    steps = channels * each
    arm, high, base = .585, .785, .135
    # Round the section, from the bottom inside, over the top, to the bottom outside: how far in, how far up, and how deep
    # the channels go there.
    section = [(.085, .0, .0), (.092, .30, .4), (.098, .52, 1), (.104, .70, 1), (.104, .83, 1), (.088, .925, .9), (.05, .98, .7), (0, 1, .5), (-.05, .978, .35), (-.086, .92, .2),
               (-.1, .82, .0), (-.097, .3, 0), (-.088, 0, 0)]
    rings = []
    for i in range(steps + 1):
        q, inward = path(run[-1] * i / steps)
        f = max(0, min(1, (depth * .24 - q.z) / (depth * .50)))
        top = arm + (high - arm) * f * f * (3 - 2 * f)
        dent = .02 * (1 - abs(math.sin(math.pi * i / each)) ** .6) if 0 < i < steps else 0
        ring = []
        for o, up, groove in section:
            c = dent * groove
            ring.append(q + inward * (o - math.copysign(c, o) * (abs(o) > .01) * min(1, abs(o) / .08)) + Vector((0, base + (top - base) * up - (c if up > .9 else 0), 0)))
        rings.append(ring)
    # The front of each arm is a padded facing, with a cord round it.
    ahead = Vector((0, 0, 1))

    def facing(ring):
        mid = sum(ring, Vector()) / len(ring)
        return [[q.lerp(mid, k) + ahead * out for q in ring] for k, out in ((.03, .010), (.16, .021), (.5, .030))]
    first, last = rings[0], rings[-1]
    rings = [*facing(first)[::-1], *rings, *facing(last)]
    p.loft(rings, cloth, at, (0, yaw, 0))
    for ring in (first, last):
        cord = [m @ (q + ahead * .004) for q in ring]
        p.tube([*cord, cord[0]], .0065, cloth, seg=5, _smooth=True)
    # The frame below, set back, and its feet.
    inner = half - .06
    under = [path(run[-1] * i / 20) for i in range(21)]
    p.prism([(q.x + n.x * .03, q.z + n.z * .03) for q, n in under][::-1], .17, P(0, .13, 0), cloth, (0, yaw, 0), bevel=.014)
    for x, z in ((-.42, .28), (.42, .28), (-.34, -.33), (.34, -.33)):
        p.lathe([(.013, 0), (.0155, .003), (.026, .13), (.034, .138), (.034, .145)], P(x * width, 0, z * depth), feet, 10)
    # Loose seats, crowned and corded, a hair apart.
    one = (inner - .045) * 2 / seats
    front, back = depth * .37 + .012, -depth * .44 + .19
    for i in range(seats):
        x = i - (seats - 1) / 2
        _pad(p, (one - .006, .165, front - back), P(x * one, 0.375, (front + back) / 2), cloth, yaw + x * .4, crown=.36, cord=cloth, n=7)
    for i, c in enumerate(cushions or []):
        s = 1 if i % 2 == 0 else -1
        cushion(p, P(s * (width * 0.33 - 0.17 * (i // 2)), 0.635, -.44 * depth + .30 + .07 * (i // 2)), 0.4, c, (68, yaw - s * 14, 0), .36)


def cushion(p, at, size, mat, rot=(0, 0, 0), thick=0.46):
    """It lies flat, middle at at, until rot stands it up. Plump in the middle, four ears, a cord round the seam."""
    m = place(at, rot)
    tu, tv = p.room.tiles(mat)
    own = random.Random(round(sum(abs(c) for c in (*at, *rot)) * 1000))
    puckers = [own.uniform(0, 6.28) for _ in range(4)]

    def edge(a, b):
        """The outline: sides that bow in between the corners."""
        pinch = 1 - 0.15 * (1 - (1 - a * a) * (1 - b * b)) * (1 - abs(a * b))
        return a * size / 2 * pinch, b * size / 2 * pinch

    def side(k):
        def f(u, v):
            a, b = math.sin((u - .5) * math.pi) * .35 + (u - .5) * 1.3, math.sin((v - .5) * math.pi) * .35 + (v - .5) * 1.3
            fat = (1 - a ** 4) * (1 - b ** 4)
            x, z = edge(a, b)
            far = max(abs(a), abs(b))
            crease = .016 * size * math.sin(9 * math.atan2(b, a) + puckers[k + 1]) * far ** 3 * (1 - far ** 8)
            return m @ Vector((x, k * (size * thick / 2 * fat ** 0.55) + k * crease, z))
        return f
    n = 8
    scale = dict(uv_scale=(size / tu, size / tv))
    p.sheet(lambda u, v: side(1)(1 - u, 1 - v), n, n, mat, **scale)
    p.sheet(lambda u, v: side(-1)(1 - u, v), n, n, mat, **scale)
    seam = []
    for a0, b0, da, db in ((-1, -1, 1, 0), (1, -1, 0, 1), (1, 1, -1, 0), (-1, 1, 0, -1)):
        for i in range(7):
            x, z = edge(a0 + da * 2 * i / 7, b0 + db * 2 * i / 7)
            seam.append(m @ Vector((x, 0, z)))
    p.tube([*seam, seam[0]], size * .012, mat, seg=5, _smooth=True)


BOOKS = ("#8e3b36", "#c9a24b", "#2f5d73", "#e6dcc3", "#4f6f4a", "#6b4a6e", "#c4703f", "#1f2f46", "#b9b09a")


def _book(p, m, w, h, d, mat, colour, chance):
    """Standing on y = 0 in m, spine towards +z: two boards and a round spine, and the pages a little inside them."""
    t = min(.0035, w * .16)
    x, z = w / 2, d / 2 - .004
    hump = min(.006, w * .22)
    cover = [(-x, z), (-x * .55, z + hump * .7), (0, z + hump), (x * .55, z + hump * .7), (x, z), (x, -d / 2), (x - t, -d / 2), (x - t, z - .004), (-x + t, z - .004), (-x + t, -d / 2), (-x, -d / 2)]
    n = len(cover)
    at = lambda q, y: m @ Vector((q[0], y, q[1]))
    ends = [(10, 9, 8, 0), (4, 7, 6, 5), (0, 8, 7, 4, 3, 2, 1)]
    p.mesh([at(q, y) for y in (0, h) for q in cover], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + ends + [tuple(k + n for k in f) for f in ends], mat, colour=colour)
    a, b, lo, hi = x - t + .0003, d / 2 - .0055, min(.004, h * .02), h - min(.004, h * .02)
    pages = [at(q, y) for y in (lo, hi) for q in ((-a, -b), (a, -b), (a, z - .003), (-a, z - .003))]
    p.mesh(pages, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, colour=chance.choice(("#efe6d0", "#e6d9bb", "#f3eddf")))
    if chance.random() < .45 and w > .018:
        dark = sum(colour) < .9
        for f in chance.choice(((.82, .76), (.8, .2), (.86,), (.7, .5, .3))):
            strip = [m @ Vector((q[0] * (1 + .0013 / x), y, q[1] + .0014)) for y in (h * f, h * f + .0035) for q in cover[:5]]
            p.mesh(strip, [(i, i + 1, i + 6, i + 5) for i in range(4)], mat, closed=False, colour=mix(colour, "#e8c877" if dark else "#4a3524", .75))


def books(p, at, length, mat, rng, yaw=0, h=0.23, d=0.16, roll=0):
    """A row standing on a shelf, backs out along +z, some leaning on their neighbours, one lying down. mat needs a white
    tint. roll: how far the shelf is out of level, in degrees."""
    m, _ = _frame(at, yaw, roll)
    chance = _more(rng)
    x, row = -length / 2, []
    while x < length / 2 - 0.05:
        w = rng.uniform(0.016, 0.048)
        hh = h * rng.uniform(0.7, 1.05)
        tilt = rng.uniform(6, 14) if rng.random() < 0.1 else 0
        c = rng.choice(BOOKS)
        deep = d * rng.uniform(0.8, 1)
        c = mix(c, "#ffffff", rng.uniform(0, .12))
        x += w + 0.002 + (hh * math.sin(math.radians(tilt)) if tilt else 0)
        gap = rng.uniform(0.04, 0.12) if rng.random() < 0.07 else 0
        x += gap
        row.append((w, hh, tilt, c, deep, gap))
    # Set out from the left: each stands against the last, or leans back on it.
    x, last = -length / 2, 0
    for i, (w, hh, tilt, c, deep, gap) in enumerate(row):
        if x + w > length / 2 + .02:
            break
        z = (d - deep) / 2 - chance.uniform(0, .012)
        if i == 0 or last == 0:
            tilt = 0
        t = math.radians(tilt)
        if tilt:
            # Its foot stands out from the last one by as much as its top, or the last one's top, needs.
            x += min(hh * math.sin(t), last * math.tan(t))
        turn = place((x, 0, z), (0, 0, tilt)) @ place((w / 2, 0, 0))
        _book(p, m @ turn, w, hh, deep, mat, c, chance)
        x += w * math.cos(t) + (hh * 0 if tilt else .0012)
        last = 0 if tilt else hh
        if gap and x + .2 < length / 2 and i % 2:
            # Two or three laid flat where there is room.
            y = 0
            for _ in range(chance.choice((2, 3))):
                w2, h2 = chance.uniform(.018, .034), chance.uniform(.15, min(.19, h * .95))
                lay = place((x + .004 + chance.uniform(0, .006) + h2, y, (d - .12) / 2 - .01), (0, chance.uniform(-3, 3), 90)) @ place((w2 / 2, 0, 0))
                _book(p, m @ lay, w2, h2, .12, mat, mix(chance.choice(BOOKS), "#ffffff", .06), chance)
                y += w2
            x += .21
            last = 0


def bookcase(p, at, size, frame, book, rng, yaw=0, shelves=5, full=0.9):
    w, h, d = size
    m, P = _frame(at, yaw)
    r = (0, yaw, 0)
    side, foot = .028, .07
    for s in (-1, 1):
        p.box((side, h - .012, d), P(s * (w / 2 - side / 2), (h - .012) / 2, 0), frame, r, bevel=0.004)
        # A pilaster down the front of each side.
        p.box((side + .014, h - .11, .014), P(s * (w / 2 - side / 2 - .003), foot + .012 + (h - .11) / 2, d / 2 + .004), frame, r, bevel=0.004)
    p.box((w - .02, h - .03, 0.012), P(0, h / 2, -d / 2 + 0.008), frame, r, bevel=0)
    p.box((w - side, foot, .018), P(0, foot / 2, d / 2 - .022), frame, r, bevel=.003)
    # The top: a frieze, a hollow moulding round three sides, and a board over it.
    p.box((w - .01, .055, .02), P(0, h - .044, d / 2 - .008), frame, r, bevel=.003)
    prof = [(0, 0), (.006, 0), (.009, .006), (.013, .017), (.022, .025), (.024, .031), (0, .031)]
    p.sweep(prof, [P(w / 2, h - .045, -d / 2 + .002), P(w / 2, h - .045, d / 2 + .002), P(-w / 2, h - .045, d / 2 + .002), P(-w / 2, h - .045, -d / 2 + .002)][::-1], frame)
    p.box((w + 0.06, 0.024, d + 0.04), P(0, h + .0055, 0.006), frame, r, bevel=0.007)
    clear = (h - .1) / shelves
    for i in range(shelves):
        y = 0.08 + i * (h - 0.1) / shelves
        roll = rng.uniform(-.5, .5) * .5
        thick = .022
        p.box((w - side * 2 + .008, thick, d - .026), P(0, y, -.004), frame, (0, yaw, roll), bevel=0.003)
        if rng.random() < full:
            q = place(at, r) @ place((0, y, 0), (0, 0, roll))
            books(p, tuple(q @ Vector((rng.uniform(-.03, .03), thick / 2, -0.004))), w * rng.uniform(0.6, 0.9), book, rng, yaw,
                  h=min(0.24, clear - 0.05), d=min(d * 0.7, .17), roll=roll)


def pendant(p, r=0.16, drop=0.9, shade="brass", bulb="bulb_warm", cord="ink"):
    """Hangs from the part's own pivot, which is the hook, so that it can swing."""
    p.lathe([(.012, -.034), (.03, -.031), (.046, -.02), (.052, -.008), (.052, 0)], (0, 0, 0), shade, 28)
    low = -drop - r * 1.2
    p.tube([(0, -.02, 0), (0, low + r * 1.36, 0)], 0.0045, cord, seg=8)
    # One skin: out over the crown, down to a rolled lip, and just inside it, where the white begins.
    p.lathe([(r * .93, .012), (r * .945, .001), (r * .975, -.004), (r, .001), (r * 1.004, .009), (r * .985, .016), (r * 0.97, r * .16), (r * 0.9, r * .36), (r * 0.78, r * 0.56), (r * .6, r * .755),
             (r * 0.4, r * 0.915), (r * .2, r * 1.03), (r * .15, r * 1.08), (r * .145, r * 1.2), (r * .1, r * 1.27), (r * .09, r * 1.38), (.006, r * 1.42)], (0, low, 0), shade, 40, caps=False)
    p.lathe([(0, r * 1.0), (r * .2, r * .985), (r * 0.38, r * 0.885), (r * .575, r * .73), (r * 0.75, r * 0.54), (r * .87, r * .35), (r * .935, r * .16), (r * 0.944, 0.004)], (0, low, 0), "white", 40, caps=False)
    # The holder and its bulb.
    p.lathe([(r * .11, r * .62), (r * .125, r * .64), (r * .125, r * .9), (r * .1, r * 1.0)], (0, low, 0), cord, 16)
    b = r * .27
    p.lathe([(0, -b), (b * .5, -b * .87), (b * .86, -b * .5), (b, 0), (b * .9, b * .45), (b * .66, b * .9), (b * .42, b * 1.3), (b * .38, b * 1.6)], (0, low + r * .3, 0), bulb, 20, caps=False)


def standing_lamp(p, at=(0, 0, 0), h=1.5, r=0.2, shade="linen", stand="brass", bulb="bulb_warm"):
    x, y, z = at
    p.lathe([(0.14, 0), (0.146, 0.004), (0.146, .012), (.138, .018), (0.09, 0.024), (.04, .032), (.02, .046), (0.013, 0.07)], at, stand, 32)
    low, tall = y + h - 0.16, r * 1.3
    line, _ = through([(x, y + 0.05, z), (x + 0.02, y + h * 0.5, z), (x, low + tall * .34, z)], 0, 8)
    p.tube(line, 0.0095, stand, seg=12, _smooth=True)
    p.ball(.017, tuple(line[len(line) // 2]), stand, (1, .8, 1), seg=14)
    # The shade: cloth outside, a lining that glows, and a rolled hem over each edge.
    p.lathe([(r, 0), (r * 0.62, tall)], (x, low, z), shade, 40, caps=False)
    p.lathe([(r * 0.612, tall), (r * 0.985, 0)], (x, low, z), bulb, 40, caps=False)
    for rr, yy in ((r * .993, 0), (r * .616, tall)):
        p.tube([(x + math.sin(a) * rr, low + yy, z + math.cos(a) * rr) for a in (2 * math.pi * i / 40 for i in range(41))], .0042, shade, seg=5, _smooth=True)
    # What holds it up: a holder, a bulb, a harp over it, and three spokes to the top hem.
    top = low + tall * .34
    p.lathe([(.012, -.012), (.019, -.006), (.019, .03), (.014, .036)], (x, top, z), stand, 18)
    p.lathe([(.013, .03), (.022, .05), (.032, .075), (.034, .092), (.027, .114), (.012, .125), (0, .127)], (x, top, z), bulb, 18, caps=False)
    hub = low + tall - .012
    p.curve([(x + .015, top + .012, z), (x + .046, top + .05, z), (x + .043, top + .11, z), (x, hub, z), (x - .043, top + .11, z), (x - .046, top + .05, z), (x - .015, top + .012, z)], .0022, stand, seg=6, steps=4)
    p.lathe([(.009, -.004), (.009, .006), (.004, .01), (.007, .018), (.004, .025), (0, .026)], (x, hub, z), stand, 14)
    for i in range(3):
        a = 2 * math.pi * i / 3 + .5
        p.tube([(x, hub, z), (x + math.sin(a) * r * .618, low + tall - .002, z + math.cos(a) * r * .618)], .002, stand, seg=6)


def rug(p, at, size, mat, border=None, yaw=0, round_=False):
    """Woven in one piece: a border, a field a hair lower inside it, and a bound edge all round."""
    x, y, z = at
    if round_:
        r = size
        if border:
            p.lathe([(r * .858, .0118), (r * .88, .0148), (r * .97, .0148), (r * .992, .011), (r, .005), (r * .996, 0)][::-1], at, border, 56, caps=False)
            p.lathe([(r * .87, 0), (r * .87, .0125)], at, mat, 56)
        else:
            p.lathe([(r * .99, 0), (r, .005), (r * .992, .011), (r * .97, .0148)], at, mat, 56)
        return
    w, d = size
    m, P = _frame(at, yaw)
    band = min(.12, w * .16, d * .16) if border else 0
    around = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    prof = [(0, 0), (.004, .0008), (.0062, .005), (.006, .010), (.012, .0132), (.02, .014), (max(.03, band - .008), .014), (max(.036, band), .0105), (max(.036, band), 0)]
    p.sweep([(o - .003, up) for o, up in prof], [P(a, 0, b) for a, b in around], border or mat, closed=True)
    inset = max(.036, band) - .006
    p.box((w - 2 * inset, .0092, d - 2 * inset), P(0, .0076, 0), mat, (0, yaw, 0), bevel=0)
    if border and min(w, d) > .8:  # and a narrow stripe of the border's wool, a hand in from it
        k = band + .07
        p.sweep([(0, .008), (.018, .008), (.0155, .0150), (.0025, .0150)], [P(a, 0, b) for a, b in ((k - w / 2, k - d / 2), (w / 2 - k, k - d / 2), (w / 2 - k, d / 2 - k), (k - w / 2, d / 2 - k))], border, closed=True)


def candle(p, at, r=0.03, h=0.12, wax="white", dish=None):
    x, y, z = at
    if dish:
        p.lathe([(r * 1.7, 0), (r * 1.9, 0.002), (r * 2.4, 0.012), (r * 2.41, .0148), (r * 2.25, 0.0135), (r * 1.75, 0.0055), (r * 1.2, .005), (r * 1.18, .014), (r * 1.0, .014)], at, dish, 24, caps=False)
        a = .6
        ring = [(x + math.sin(a) * r * (3.0 + .75 * math.cos(t)), y + .013 + r * .5 * math.sin(t), z + math.cos(a) * r * (3.0 + .75 * math.cos(t))) for t in (2 * math.pi * i / 12 for i in range(13))]
        p.tube(ring, .0022, dish, seg=5, _smooth=True)
    # It has burned a hollow in itself, and run down one side.
    p.lathe([(r * 1.04, 0), (r, h * 0.1), (r * 0.985, h * 0.93), (r * .95, h * .985), (r * 0.86, h), (r * .74, h * .99), (r * 0.5, h * 0.968), (0, h * 0.962)], (x, y + 0.004, z), wax, 18, wobble=.03)
    for a, f, k in ((.4, .6, .14), (3.4, .35, .11)):
        s, c = math.sin(a) * r * .97, math.cos(a) * r * .97
        p.tube([(x + s * .93, y + h * .99, z + c * .93), (x + s, y + h * (.985 - f * .4), z + c), (x + s * 1.02, y + h * (.985 - f), z + c * 1.02)], [r * k * .7, r * k, r * k * 1.5], wax, seg=5, ends="round")
    p.curve([(x, y + h * .955, z), (x + .0004, y + h * .965 + .008, z), (x + .002, y + h * .965 + .013, z + .001)], .0013, "ink", seg=6, steps=2)
    return (x, y + h + 0.004, z)


def picture(p, at, size, art, frame="brass", yaw=0, deep=0.03, border=0.05, tilt=0, mount=None):
    """Hangs facing the way yaw points. art is a material whose texture is the picture. mount: what the card round it is
    made of, taken out of the width of the frame."""
    w, h = size
    m = place(at, (0, yaw, tilt))
    b = border
    card = b * .55 if mount else 0
    W_, H_ = w / 2 + card, h / 2 + card
    side = b - card
    # Mitred at the corners: a step, a hollow, and a bead outside.
    prof = [(0, .003), (0, deep * .55), (side * .12, deep * .62), (side * .2, deep * .62), (side * .42, deep * .72), (side * .62, deep * .97), (side * .8, deep), (side * .95, deep * .88), (side, deep * .7), (side, 0), (side * .3, 0)]
    corners = lambda a, b: [(-a, b, 0), (-a, -b, 0), (a, -b, 0), (a, b, 0)]
    p.sweep(prof, corners(W_, H_), frame, up=(0, 0, 1), closed=True, at=at, rot=(0, yaw, tilt))
    p.box((2 * W_ + side * .7, 2 * H_ + side * .7, 0.008), tuple(m @ Vector((0, 0, 0.0055))), "ink", (0, yaw, tilt), bevel=0)
    if mount:
        p.sweep([(0, .0095), (0, .0112), (.003, .0142), (card + .004, .0142), (card + .004, .0095)], corners(w / 2, h / 2), mount, up=(0, 0, 1), closed=True, at=at, rot=(0, yaw, tilt))
    p.card(w, h, tuple(m @ Vector((0, 0, 0.0125 if not mount else .0115))), art, (0, yaw, tilt))


def mug(p, at, mat, h=0.09, r=0.04, yaw=0, drink=None):
    """With no drink it is empty, all the way down."""
    x, y, z = at
    p.lathe([(r * .72, .003), (r * .74, 0), (r * 0.8, 0), (r * 0.9, 0.004), (r * .97, h * .12), (r, h * .97), (r * .985, h), (r * .93, h), (r * 0.905, h * .975), (r * .87, h * .16),
             (r * .76, h * .085), (0, h * .074)], at, mat, 32)
    a = math.radians(yaw)
    d = lambda k, yy: (x + math.sin(a) * k, y + yy, z + math.cos(a) * k)
    p.curve([d(r * 0.95, h * 0.80), d(r * 1.36, h * .835), d(r * 1.72, h * 0.70), d(r * 1.70, h * 0.42), d(r * 1.32, h * .225), d(r * 0.94, h * 0.20)], [.0062, .0052, .005, .005, .0052, .0065], mat, seg=9, steps=4)
    if drink and drink != mat:
        # Level, but climbing a little where it meets the side.
        p.lathe([(r * .9, h * .802), (r * .84, h * .79), (0, h * .79)], at, drink, 32, caps=False)


def plate(p, at, r, mat, rim=None):
    p.lathe([(r * .54, .0025), (r * 0.55, 0), (r * 0.59, 0), (r * .605, .003), (r * 0.97, 0.016), (r, 0.0185), (r * 0.985, 0.0215), (r * 0.95, 0.021), (r * .75, .0135), (r * 0.63, 0.0088), (r * .56, .0072), (0, 0.0068)], at, mat, 36)
    if rim:
        p.lathe([(r * 0.965, 0.0203), (r * .968, .0222), (r * 1.0, .0220), (r * 1.007, .0195), (r * 1.004, .0175)][::-1], at, rim, 36, caps=False)


def bottle(p, at, h, mat, label=None, cap="brass", r=0.035):
    p.lathe([(r * .55, h * .02), (r * .8, 0), (r * 0.92, 0.0015), (r, h * .025), (r, h * 0.55), (r * .97, h * .605), (r * 0.86, h * 0.66), (r * .62, h * .73), (r * .42, h * .79), (r * 0.36, h * 0.84), (r * .35, h * .925),
             (r * .43, h * .93), (r * .44, h * .95), (r * .36, h * .96)], at, mat, 22)
    x, y, z = at
    p.lathe([(r * .39, h * .958), (r * .47, h * .962), (r * .47, h * 1.0), (r * .43, h * 1.01), (0, h * 1.012)], at, cap, 20)
    if label:
        p.lathe([(r * .99, h * .2), (r + .0014, h * 0.2015), (r + .0014, h * 0.4485), (r * .99, h * .45)], at, label, 22, caps=False)


def ash(room, at, r=.35, seed=1, name=None, ground=None, wood=True):
    """What a fire leaves of a piece of furniture: the part to name as burnt in burn=dict(..). at: on the floor, under the middle
    of what was there. r: about as far across as that was. ground: where that is not flat, its height at (x, z) of the room.
    wood: whether there was any in it, for a rug leaves rags and no sticks."""
    rng = random.Random(seed)
    room.mat("ash_heap", "#ffffff", tex="ash", tile=.24, gloss=.06, relief=.9)
    room.mat("ash_char", "#ffffff", tex="ash", tile=.10, gloss=.28, relief=.9)
    room.mat("ash_scorch", "#000000", shader="Glass", tex="scorch", alpha=0, gloss=0, props={"_Shine": 0})
    p = room.part(name or f"ash_{seed}", at, loose=True, smooth_angle=70)
    h, off = min(.15, r * .28), Vector((seed * 3.7, seed * 1.3, 0))
    nu, reach = max(28, min(56, round(r * 110))), (0, .14, .28, .42, .55, .67, .77, .86)

    def edge(a):
        """How far it goes that way: a fire runs out in tongues."""
        q = Vector((math.cos(a), math.sin(a), 0))
        return r * (1 + .20 * noise.noise(q * 1.1 + off) + .13 * noise.noise(q * 3.1 + off) + .11 * noise.noise(q * 8 + off))

    def low(x, z):
        return ground(at[0] + x, at[2] + z) - at[1] if ground else 0

    def lies(x, z):
        """How high it lies there on the floor: a few heaps that ran into each other, and flat where that is only scorched."""
        d = math.hypot(x, z) / edge(math.atan2(z, x))
        body = max(0, 1 - (d / .80) ** 1.7) ** 1.15
        q = Vector((x / r, z / r, 0))
        return (.0045 if d < .82 else .0012) + h * body * (.78 + .75 * noise.noise(q * 1.9 + off) + .26 * noise.noise(q * 5.2 + off))

    def heap(u, v):
        a, d = 2 * math.pi * round(u * nu) / nu, reach[round(v * (len(reach) - 1))]
        a += .10 * noise.noise(Vector((u * nu, d * 9, seed))) if d < 1 and 0 < round(u * nu) < nu else 0
        x, z = math.cos(-a) * d * edge(-a), math.sin(-a) * d * edge(-a)
        return x, low(x, z) + lies(x, z), z

    def grey(q):
        d = math.hypot(q.x, q.z) / edge(math.atan2(q.z, q.x))
        crest = max(0, min(1, (q.y - low(q.x, q.z)) / h * 1.1 + .55 * noise.noise(Vector((q.x / r * 3.3, q.z / r * 3.3, seed)))))
        c = mix("#4a4440", "#d8d2c8", crest)
        return mix(c, "#15110f", max(0, min(1, (d + .16 * noise.noise(Vector((q.x / r * 6, q.z / r * 6, seed + 5))) - .42) / .22)))
    p.sheet(heap, nu, len(reach) - 1, "ash_heap", colour=grey, uv_all=lambda q: (q.x / .24, q.z / .24))
    wide, cuts = r * 3.3, 16 if ground else 1
    p.sheet(lambda u, v: ((u - .5) * wide, low((u - .5) * wide, (v - .5) * wide) + .003, (v - .5) * wide), cuts, cuts, "ash_scorch", uv_scale=(1, 1))
    up = [f for f in p.bm.faces if f.normal.y < 0]
    if up:
        bmesh.ops.reverse_faces(p.bm, faces=up)
    # Ends of legs and rails, lying as they fell: square, split along the grain and across it, white where they glowed last.
    for k in range(7 if wood else 0):
        a, d, long = k * .9 + rng.uniform(-.3, .3), r * rng.uniform(.10, .70), r * rng.uniform(.34, .72)
        w, way = max(.005, min(.026, r * .052)) * rng.uniform(.7, 1.2), a + math.pi / 2 + rng.uniform(-.8, .8)
        c, along = Vector((math.cos(a) * d, 0, math.sin(a) * d)), Vector((math.cos(way), 0, math.sin(way)))
        n, line = 9, []
        for t in range(n + 1):
            q = c + along * long * (t / n - .5)
            line.append(Vector((q.x, low(q.x, q.z) + max(.004, lies(q.x, q.z)), q.z)))
        # It is stiff: it lies on the highest places under it and does not follow the rest.
        tilt = (line[-1].y - line[0].y) / long * .8
        lift = max(q.y - tilt * (q - line[0]).dot(along) for q in line)
        jog = lambda t: Vector((rng.uniform(-1, 1), rng.uniform(-.4, .4), rng.uniform(-1, 1))) * w * .10
        line = [Vector((q.x, lift + tilt * (q - line[0]).dot(along) + w * .35, q.z)) + jog(t) for t, q in enumerate(line)]
        thick = [w * (1 - .55 * max(0, t / n - .6) / .4) * rng.uniform(.80, 1.10) for t in range(n)] + [w * .30]
        far = line[-1]

        def burnt(q, far=far, long=long, k=k):
            q = Vector(q)
            white = max(0, 1 - (q - far).length / (long * .16)) + .7 * noise.noise(q * (9 / r) + off)
            return mix("#120e0c" if noise.noise(q * (16 / r) + off) < .1 else "#2b2320", "#8f877e", max(0, min(1, white)))
        p.tube(line, thick, "ash_char", seg=4, colour=burnt)
    # Or what is left of cloth: rags, stiff and rucked, that lie over the heap and lift at their edges.
    for k in range(0 if wood else 6):
        a, d, s, way = k * 1.05 + rng.uniform(-.3, .3), r * rng.uniform(.18, .66), r * rng.uniform(.13, .24), rng.uniform(0, 2 * math.pi)
        cx, cz, slim = math.cos(a) * d, math.sin(a) * d, rng.uniform(.55, .9)

        def rag(u, v, k=k, s=s, cx=cx, cz=cz, way=way, slim=slim):
            b = 2 * math.pi * round(u * 14) / 14
            q = Vector((math.cos(b), math.sin(b), k * 2.3))
            far = v * s * (1 + .45 * noise.noise(q * 1.3 + off) + .35 * noise.noise(q * 4.1 + off))
            e, g = math.cos(b) * far, math.sin(b) * far * slim
            x, z = cx + math.cos(way) * e - math.sin(way) * g, cz + math.sin(way) * e + math.cos(way) * g
            ruck = .10 * s * math.sin(e / s * 5.5 + k) * (1 - .4 * v) + .16 * s * noise.noise(Vector((x / s * 1.6, z / s * 1.6, k)))
            return x, low(x, z) + max(.004, lies(x, z)) + .012 * r + abs(ruck) + .22 * s * max(0, v - .6) ** 1.5 * (1 + noise.noise(q * 2 + off)), z
        p.sheet(rag, 14, 4, "ash_char", both=True, uv_all=lambda q: (q.x / .10, q.z / .10),
                colour=lambda q, cx=cx, cz=cz, s=s: mix("#211b18", "#a39a90", max(0, min(1, (math.hypot(q[0] - cx, q[2] - cz) / s - .75) * 2.2 + .6 * noise.noise(Vector((q[0] / s * 4, q[2] / s * 4, seed)))))))
    # Flakes that curled up.
    for k in range(10):
        a, d, s = rng.uniform(0, 2 * math.pi), r * rng.uniform(.2, .98), max(.006, r * rng.uniform(.03, .065))
        x, z, turn, bend = math.cos(a) * d, math.sin(a) * d, rng.uniform(0, 2 * math.pi), rng.uniform(.3, .9)
        y, slim, skew = low(x, z) + max(.004, lies(x, z)), rng.uniform(.5, 1.0), rng.uniform(-.5, .5)

        def flake(u, v):
            wide = (v - .5) * 2 * slim * (.18 + math.sin(math.pi * min(1, u * .9 + .08)) ** .7)
            e, g = (u - .5) * 2 * s, (wide + skew * (u - .5) ** 2 * 2) * s
            return x + math.cos(turn) * e - math.sin(turn) * g, y + .0012 + bend * s * ((u - .5) ** 2 * 2 + .5 * (v - .5) ** 2), z + math.sin(turn) * e + math.cos(turn) * g
        p.sheet(flake, 4, 2, "ash_heap", both=True, colour=rng.choice(("#2a2421", "#6b645e", "#b9b2a8")))
    return p.name


def paper_fan(room, at, rot=(0, 0, 0), paper="paint", stick="cedar_wood", colour="#f3ead6", mark="#c23343", **grab):
    """An uchiwa. Waved at things, it is wind: lanterns swing and candles go out."""
    p = room.part("paper_fan", at, rot, grab=dict(name="Fan", mass=.08, tags_out=["Wind"], tip=[0, .24, .06], radius=.16, sounds=["cloth_1"], volume=.3, **grab), loose=True, turned=True)
    rim = [(math.cos(a) * .125 * (1 - .05 * math.cos(2 * a)), .245 + math.sin(a) * .115) for a in (math.radians(k * 10) for k in range(36))]
    # The mark is let into the paper, so that neither lies on the other.
    disc = [(.03 + .045 * math.cos(a), .26 + .045 * math.sin(a)) for a in (math.radians(k * 10) for k in range(36))]
    for s in (-1, 1):
        flat = [(x, y, s * .0008) for x, y in [*rim, *disc]]
        p.mesh(flat, [(k, (k + 1) % 36, 36 + (k + 1) % 36, 36 + k)[::s] for k in range(36)], paper, closed=False, colour=colour)
        p.mesh(flat[36:], [tuple(range(36))[::s]], paper, closed=False, colour=mark)
    # The bound edge, the ribs that the one cane is split into, the bow that spreads them, and the rest of the cane.
    p.tube([(x, y, 0) for x, y in [*rim, rim[0]]], .0026, stick, seg=4, _smooth=True)
    for k in range(-5, 6):
        a = k * .155
        end = max(((x, y) for x, y in rim), key=lambda q: (q[0] * math.sin(a) + (q[1] - .135) * math.cos(a)) / math.hypot(q[0], q[1] - .135))
        far = math.hypot(end[0], end[1] - .11)
        sx, sy = (end[1] - .11) / far, -end[0] / far
        # Narrow, and with a ridge that stands clear of the paper on both sides.
        split = [(x + sx * w * u, y + sy * w * u, h * v) for x, y, w, h in ((0, .11, .0009, .0018), (end[0] * .22, .142, .0007, .0030), (end[0] + sy * .0015, end[1] - sx * .0015, .0006, .0028)) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        p.mesh(split, [(i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + (j + 1) % 4, i * 4 + (j + 1) % 4) for i in range(2) for j in range(4)], stick, closed=False)
    p.curve([(-.062, .152, 0), (0, .128, .001), (.062, .152, 0)], .0032, stick, seg=6, steps=4)
    p.lathe([(.0075, -.012), (.0095, -.008), (.0095, .02), (.0085, .10), (.0095, .118), (.0072, .135), (.0068, .143)], (0, 0, 0), stick, 12, scale=(1, 1, .42))
    return p


# What a mouse leaves of the foot of a skirting board, from the floor up and over: x and y, in metres.
GNAWED = [(-.046, 0), (-.049, .022), (-.0465, .046), (-.048, .066), (-.041, .087), (-.029, .103), (-.013, .1115), (.004, .1135),
          (.019, .109), (.033, .098), (.043, .081), (.0455, .060), (.0435, .041), (.047, .020), (.0455, 0)]


def gnawed_board(p, at, yaw, size, skin, raw="oak", k=1, off=0, back=.04, through=False):
    """A length of skirting (wide, tall, deep) with a mouse hole in it. at is the foot of the wall behind the hole, and it
    goes back into that. k: how many times larger than life; the size is not made larger. off: how far the hole is from
    its middle. through: it can be looked at from behind. It gives the shape of the hole, and a way to place things in it: x, y, and z out of the wall."""
    w, h, d = size
    m, P = _frame(at, yaw)
    hole = [(x * k, y * k) for x, y in GNAWED]
    edge = [(x + math.copysign(.0035 * k, x) * (1 + .5 * math.sin(i * 2.6)), y and y + (.0035 + .0015 * math.sin(i * 1.9)) * k) for i, (x, y) in enumerate(hole)]
    x0, x1, c = -w / 2 - off, w / 2 - off, .006 * k

    def face(points, out, mat):
        q = [Vector(P(*v)) for v in points]
        n = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        p.mesh(q if n.dot(m.to_3x3() @ Vector(out)) > 0 else q[::-1], [range(len(q))], mat, closed=False)
    face([(x0, 0, d), *((x, y, d) for x, y in edge), (x1, 0, d), (x1, h - c, d), (x0, h - c, d)], (0, 0, 1), skin)
    face([(x0, h - c, d), (x1, h - c, d), (x1, h, d - c), (x0, h, d - c)], (0, 1, 1), skin)
    face([(x0, h, d - c), (x1, h, d - c), (x1, h, -back), (x0, h, -back)], (0, 1, 0), skin)
    for x, s in ((x0, -1), (x1, 1)):
        face([(x, 0, d), (x, h - c, d), (x, h, d - c), (x, h, -back), (x, 0, -back)], (s, 0, 0), skin)
    # Behind and underneath, so that it is all of a piece.
    if through:
        face([(x0, 0, -back), *((x, y, -back) for x, y in hole), (x1, 0, -back), (x1, h, -back), (x0, h, -back)], (0, 0, -1), skin)
        for x, e, i in ((x0, edge[0], hole[0]), (x1, edge[-1], hole[-1])):
            face([(x, 0, d), (e[0], 0, d), (i[0], 0, d - .009 * k), (i[0], 0, -back), (x, 0, -back)], (0, -1, 0), skin)
    n = len(hole)
    rows = [[P(x, y, d) for x, y in edge], [P(x, y, d - .009 * k) for x, y in hole], [P(x, y, -back) for x, y in hole]]
    p.mesh([q for row in rows for q in row], [(j * n + i + n, j * n + i + n + 1, j * n + i + 1, j * n + i) for j in (0, 1) for i in range(n - 1)], raw, closed=False)
    return hole, P


def mouse_hole(room, way, at, yaw, out=1, **more):
    """One end of a way into the walls, gnawed through the foot of whatever is there. at is on the face of the skirting, at
    the floor; it faces the way yaw points. The room that it goes to has a hole with the same way. out: how far from it
    people land. What can be seen in it is a picture, so nothing has to be cut."""
    p = room.part("mouse_hole", at, (0, yaw, 0), hole=dict(way=way, yaw=yaw, out=out, handle=.2, **more))
    if "mouse_inside" not in room.rig["materials"]:
        room.mat("mouse_inside", "#000000", glow="#ffffff", glowtex="mouse_inside_x", power=.55, gloss=0)
    m, P = _frame((0, 0, 0), 0)
    n, rows = len(GNAWED), [[], [], []]
    for i, (x, y) in enumerate(GNAWED):
        a, b = Vector(GNAWED[max(0, i - 1)]), Vector(GNAWED[min(n - 1, i + 1)])
        o = Vector((a.y - b.y, b.x - a.x)).normalized()
        w = .0075 + .002 * math.sin(i * 2.6)
        for row, far, z in zip(rows, (w, w * .45, 0), (-.001, .005, .0005)):
            row.append(P(x + o.x * far, max(0, y + o.y * far) if 0 < i < n - 1 else 0, z))
    p.mesh([q for row in rows for q in row], [(j * n + i + n, j * n + i + n + 1, j * n + i + 1, j * n + i) for j in (0, 1) for i in range(n - 1)], "oak", closed=False, colour="#ffe2b8")
    b = bmesh.new()
    face = b.faces.new([b.verts.new(P(x, y, .002)) for x, y in GNAWED])
    uv = b.loops.layers.uv.new("UVMap")
    for loop, (x, y) in zip(face.loops, GNAWED):
        loop[uv].uv = (.5 - x / .12, y / .12)
    face.normal_update()
    if face.normal.dot(m.to_3x3() @ Vector((0, 0, 1))) < 0:
        face.normal_flip()
    p._take(b, "mouse_inside", Matrix(), uv="keep")
    return p


def carried_mat(room, at, yaw=0, cloth="velvet_green", border="brass_dull", ring="brass_line"):
    """The small round mat that says where you arrive, and goes with you to wherever that should be. One to the
    world, where people first arrive. Its middle is 13 mm up, so that it lies on a carpet as well as on a floor."""
    p = room.part("carried_mat", (at[0], at[1] + .013, at[2]), (0, yaw, 0), carry_home=True, loose=True)
    p.lathe([(.188, .0025), (.192, .0050), (.208, .0050), (.213, .0020), (.214, -.0125)][::-1], (0, 0, 0), border, 32, caps=False)
    disc = lambda cx, cz, rx, rz, n: [(cx + math.cos(2 * math.pi * i / n) * rx, cz + math.sin(2 * math.pi * i / n) * rz) for i in range(n)]
    p.prism(disc(0, 0, .189, .189, 32), .0035, (0, -.0025, 0), cloth)
    # Two feet, pointing the way you will face.
    for s in (-1, 1):
        for cz, rx, rz, n in ((.030, .034, .053, 14), (-.062, .024, .028, 12)):
            p.prism(disc(s * .050, cz, rx, rz, n), .0060, (0, .0005, 0), ring, bevel=.0015)
    return p


def home_mat(room, at, yaw=0, cloth="velvet_green", border="brass_dull", ring="brass_line"):
    """The doormat that makes this somebody's home. Every room has one just inside."""
    p = room.part("home_mat", at, (0, yaw, 0), home={"lit": "home_mat_lit", "yaw": yaw}, loose=True)
    rug(p, (0, 0, 0), (0.95, 0.6), cloth, border)
    lit = room.part("home_mat_lit", (at[0], at[1] + 0.02, at[2]), (0, yaw, 0), loose=True)
    # Sewn on to the mat: a ring, and in it a rabbit's head and ears looking out of a burrow.
    y, up = -.0083, .0052
    lit.lathe([(0.144, 0), (0.1425, up * .85), (.136, up), (0.1295, up * .85), (0.128, 0)], (0, y, 0), ring, 36, caps=False)
    oval = lambda cx, cz, rx, rz, turn=0, n=16, point=0: [
        (cx + math.cos(turn) * a + math.sin(turn) * b, cz - math.sin(turn) * a + math.cos(turn) * b)
        for a, b in ((math.sin(t) * rx * (1 - point * math.cos(t)), math.cos(t) * rz) for t in (2 * math.pi * i / n for i in range(n)))]
    lit.prism(oval(0, -.036, .046, .040, n=24), up, (0, y, 0), ring, bevel=.0015)
    for s in (-1, 1):
        lit.prism(oval(s * .031, .040, .0165, .056, s * .16, point=.18), up * .35, (0, y + .0015, 0), ring, bevel=.0012)
    return p
