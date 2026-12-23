"""Rooms with walls. A plan is a list of (x, z) corners going round anticlockwise as seen from above
(x to the right, z away), and the wall on the front door's side is cut for the door by itself."""
import math

from kit import DOOR_HEIGHT, DOOR_WIDTH, place
from mathutils import Vector


def edges(plan):
    for i, a in enumerate(plan):
        yield i, a, plan[(i + 1) % len(plan)]


def along(a, b, s, out=0.0):
    """A point s metres from a towards b, moved out metres into the room, and the yaw that faces the room there."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dz)
    dx, dz = dx / n, dz / n
    return a[0] + dx * s - dz * out, a[1] + dz * s + dx * out, math.degrees(math.atan2(-dz, dx))


def wall(p, a, b, h, mat, holes=(), thick=0.18, below=0.0, above=0.0):
    """One wall from a to b. h(x, z) is the ceiling. holes are (from, to, bottom, top) along it. above: how far it goes
    on up into whatever lies on it, so that no light gets in between."""
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    x0, z0, yaw = along(a, b, 0)
    top = lambda s: h(*along(a, b, s)[:2]) + above
    cuts = sorted({0, n, *(max(0, min(n, v)) for q in holes for v in q[:2])})

    def panel(s0, s1, lo, hi):
        """lo is a height; hi is a height, or None for the ceiling. One piece, so that light runs along it unbroken."""
        if s1 - s0 < 1e-3:
            return
        k = max(1, round((s1 - s0) / .5))
        over = [(s1, hi), (s0, hi)] if hi is not None else [(s1 + (s0 - s1) * i / k, top(s1 + (s0 - s1) * i / k)) for i in range(k + 1)]
        if max(y for _, y in over) - lo > 1e-3:
            p.plate([(s0, lo), (s1, lo), *over], thick, (x0, 0, z0), mat, (0, yaw, 0), offset=-thick)

    for s0, s1 in zip(cuts, cuts[1:]):
        over = [q for q in holes if q[0] < (s0 + s1) / 2 < q[1]]
        if over:
            panel(s0, s1, -below, over[0][2])
            panel(s0, s1, over[0][3], None)
        else:
            panel(s0, s1, -below, None)


def _round_plan(plan, cuts):
    """What is left of the outline once the gaps {wall: [(from, to)]} are taken out of it: lines, and whether they join up."""
    lines, line = [], []
    for i, a, b in edges(plan):
        line = line or [a]
        for g0, g1 in sorted(cuts.get(i, [])):
            if g0 > 0:
                line.append(along(a, b, g0)[:2])
                lines.append(line)
            line = [along(a, b, min(g1, math.dist(a, b)))[:2]]
        line.append(b)
    if not lines:
        return [plan], True
    lines[0] = line + lines[0][1:]  # the last one runs on into the first
    return [l for l in lines if sum(math.dist(p, q) for p, q in zip(l, l[1:])) > .04], False


def _lid(p, plan, h, mat, eaves=.3, thick=.12):
    """A ceiling with a top and an edge as well, cut to the plan with a little over."""
    sides = []
    for _, a, b in edges(plan):
        n = math.dist(a, b)
        ox, oz = (b[1] - a[1]) / n, -(b[0] - a[0]) / n
        sides.append((ox, oz, ox * a[0] + oz * a[1] + eaves))
    if any(ox * q[0] + oz * q[1] > c for ox, oz, c in sides for q in plan):  # it turns inwards somewhere: use a rectangle
        xs, zs = [q[0] for q in plan], [q[1] for q in plan]
        sides = [(1, 0, max(xs) + eaves), (-1, 0, eaves - min(xs)), (0, 1, max(zs) + eaves), (0, -1, eaves - min(zs))]
    reach = eaves * 4 + 1
    lines = []
    for k in (0, 1):
        lo, hi = min(q[k] for q in plan) - reach, max(q[k] for q in plan) + reach
        cuts = [lo + (hi - lo) * i / 14 for i in range(15)]
        near = min(range(15), key=lambda i: abs(cuts[i]))
        if lo < 0 < hi:
            cuts[near] = 0  # ridges are usually over the middle of the door
        lines.append(cuts)
    points, number, faces = [], {}, []

    def corner(q):
        key = (round(q[0], 3), round(q[1], 3))
        if key not in number:
            number[key] = len(points)
            points.append(q)
        return number[key]
    for x0, x1 in zip(lines[0], lines[0][1:]):
        for z0, z1 in zip(lines[1], lines[1][1:]):
            shape = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
            for ox, oz, c in sides:
                kept = []
                for q, w in zip(shape, [*shape[1:], *shape[:1]]):
                    a, b = c - ox * q[0] - oz * q[1], c - ox * w[0] - oz * w[1]
                    if a >= 0:
                        kept.append(q)
                    if (a < 0) != (b < 0):
                        f = a / (a - b)
                        kept.append((q[0] + (w[0] - q[0]) * f, q[1] + (w[1] - q[1]) * f))
                shape = kept
            face = []
            for q in shape:
                k = corner(q)
                if k not in face:
                    face.append(k)
            if len(face) > 2:
                faces.append(face)
    n, seen = len(points), {}
    for f in faces:
        for a, b in zip(f, [*f[1:], f[0]]):
            seen[(a, b)] = 1
    rim = [(a, b, b + n, a + n) for a, b in seen if (b, a) not in seen]
    p.mesh([(x, h(x, z) + up, z) for up in (0, thick) for x, z in points], faces + [[k + n for k in f] for f in faces] + rim, mat)


SKIRTING = ((-.004, -.004), (.018, -.004), (.018, .094), (.0125, .101), (.0125, .107), (.015, .112), (.0135, .122), (.007, .134), (.005, .14), (-.004, .14))
CORNICE = ((-.01, -.10), (.008, -.10), (.012, -.092), (.012, -.082), (.02, -.074), (.034, -.052), (.054, -.034), (.062, -.026), (.074, -.024), (.078, -.012), (.078, .02), (-.01, .02))


def shell(room, plan, h, wall_mat, floor_mat, ceiling_mat, holes=None, thick=0.18, skirting=None, ceiling=True, floor=True, mats=None, cornice=None, eaves=.3):
    """Walls, floor and ceiling. holes = {wall number: [(from, to, bottom, top)]}; mats = {wall number: material}. skirting
    and cornice are materials for the mouldings at the foot and the head of the walls. eaves: how far the roof goes past them."""
    holes = dict(holes or {})
    walls = room.part("walls", solid=True)
    gaps = {}
    for i, a, b in edges(plan):
        cut = list(holes.get(i, []))
        if abs(a[1]) < 1e-6 and abs(b[1]) < 1e-6:
            cut.append((-a[0] - DOOR_WIDTH / 2 - 0.05, -a[0] + DOOR_WIDTH / 2 + 0.05, 0, DOOR_HEIGHT + 0.05))
        wall(walls, a, b, h, (mats or {}).get(i, wall_mat), cut, thick, above=.035 if ceiling else 0)
        gaps[i] = [q[:2] for q in cut if q[2] < .1]
    if skirting:
        lines, ring = _round_plan(plan, gaps)
        for line in lines:
            walls.sweep(SKIRTING, [(x, 0, z) for x, z in line], skirting, closed=ring)
    if cornice:
        points = []
        for _, a, b in edges(plan):
            k = max(1, round(math.dist(a, b) / .8))
            points += [along(a, b, math.dist(a, b) * i / k)[:2] for i in range(k)]
        walls.sweep(CORNICE, [(x, h(x, z), z) for x, z in points], cornice, closed=True)
    # A post outside each corner, where two walls leave a wedge for daylight to get in by.
    mx, mz = sum(q[0] for q in plan) / len(plan), sum(q[1] for q in plan) / len(plan)
    for x, z in plan:
        d = math.hypot(x - mx, z - mz)
        ox, oz = x + (x - mx) / d * thick * .95, z + (z - mz) / d * thick * .95
        walls.box((thick * 1.5, h(x, z) + .1, thick * 1.5), (ox, h(x, z) / 2, oz), wall_mat, (0, math.degrees(math.atan2(x - mx, z - mz)), 0), bevel=0)
    if floor:
        f = room.part("floor", solid=True)
        f.prism(plan, 0.2, (0, -0.2, 0), floor_mat)
    if ceiling:
        _lid(room.part("ceiling"), plan, h, ceiling_mat, eaves)
    return walls


def window(p, a, b, hole, frame, bars=(2, 2), glass=None, thick=0.18, sill=0.12, r=0.028, metal="brass_dull"):
    """A frame, a sash with its bars and a pane, and a sill, for a hole in the wall from a to b. metal: what its handle and
    stay are made of, or None for a window that does not open."""
    s0, s1, y0, y1 = hole
    w, h = s1 - s0, y1 - y0
    x, z, yaw = along(a, b, (s0 + s1) / 2, -thick * 0.45)
    rot, at, mid = (0, yaw, 0), (x, (y0 + y1) / 2, z), (y0 + y1) / 2
    P = lambda s, y, out=0: (*(lambda q: (q[0], y, q[1]))(along(a, b, (s0 + s1) / 2 + s, -thick * 0.45 + out)),)
    loop = lambda wide, tall: [(-wide / 2, tall / 2, 0), (-wide / 2, -tall / 2, 0), (wide / 2, -tall / 2, 0), (wide / 2, tall / 2, 0)]
    # The lining goes right through the wall and turns out over both faces of it.
    inside, outside, proud = thick * .45, -thick * .55, thick * .625
    lining = [(-.035, outside - .012), (.045, outside - .012), (.045, outside + .004), (.02, outside + .004), (.02, inside - .004), (.052, inside - .004), (.056, inside + .012),
              (.046, proud - .003), (.034, proud), (-.012, proud), (-.022, proud - .004), (-.026, proud - .012), (-.035, proud - .016)]
    p.sweep(lining, loop(w, h), frame, up=(0, 0, 1), closed=True, at=at, rot=rot)
    # The sash, with a deeper rail at the bottom, and a slope from its edge down to the glass.
    iw, ih = w - .07, h - .07
    sash = [(-.040, -.012), (-.034, -.021), (.004, -.021), (.004, .021), (-.034, .021), (-.040, .010)]
    p.sweep(sash, loop(iw, ih), frame, up=(0, 0, 1), closed=True, at=at, rot=rot)
    p.box((iw - .07, .034, .038), P(0, mid - ih / 2 + .050), frame, rot, bevel=.005)
    for i in range(1, bars[0]):
        p.box((r, ih - .07, 0.032), P(-w / 2 + w * i / bars[0], mid), frame, rot, bevel=0.007)
    for i in range(1, bars[1]):
        p.box((iw - .07, r, 0.027), P(0, y0 + h * i / bars[1]), frame, rot, bevel=0.007)
    if glass:
        p.card(iw - .06, ih - .06, P(0, mid, -.001), glass, rot, both=True)
    if sill:
        p.box((w + .22, 0.036, thick + sill), P(0, y0 - .006, sill / 2 + .02), frame, rot, bevel=0.012, segments=2)
        p.box((w + .13, .05, .03), P(0, y0 - .046, inside + .006), frame, rot, bevel=.007)
    # Outside, a ledge that the rain runs off.
    p.mesh([(s * (w / 2 + .05), y, d) for s in (-1, 1) for y, d in ((-.018, outside - .05), (-.034, outside - .05), (-.05, outside + .02), (.012, outside + .02), (.012, outside - .002))],
           [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9), *((i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5))], frame, (x, y0, z), rot)
    if metal and h > .5 and w > .5:
        # A lever that turns a bolt, half way up one stile, and a stay with holes in it lying on the bottom rail.
        m = place(at, rot)
        q = lambda u, v, d: tuple(m @ Vector((u, v, d)))
        e = -iw / 2 + .018
        p.box((.022, .10, .006), q(e, 0, .023), metal, rot, bevel=.0025)
        p.tube([q(e, .018, .024), q(e, .018, .046)], .006, metal, seg=8)
        p.tube([q(e, .024, .046), q(e, -.03, .049), q(e, -.072, .044), q(e, -.082, .046)], [.0055, .0062, .005, .0066], metal, seg=6, ends="round")
        low = -ih / 2 + .058
        p.box((.03, .022, .006), q(e + .10, low, .021), metal, rot, bevel=.002)
        p.tube([q(e + .10, low, .022), q(e + .10, low, .034)], .0045, metal, seg=8)
        p.tube([q(e + .10, low, .033), q(e + .30, low, .033), q(e + .325, low + .012, .033)], [.0048, .0048, .0042], metal, seg=6, ends="round")
        for u in (.21, .27):
            p.tube([q(e + u, low - .013, .024), q(e + u, low + .010, .024)], .004, metal, seg=6, ends="round")
            p.box((.018, .008, .012), q(e + u, low - .012, .022), metal, rot, bevel=.002)
    return P
