"""Rooms with walls. A plan is a list of (x, z) corners going round anticlockwise as seen from above
(x to the right, z away), and the wall on the front door's side is cut for the door by itself."""
import math

from kit import DOOR_HEIGHT, DOOR_WIDTH


def edges(plan):
    for i, a in enumerate(plan):
        yield i, a, plan[(i + 1) % len(plan)]


def along(a, b, s, out=0.0):
    """A point s metres from a towards b, moved out metres into the room, and the yaw that faces the room there."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dz)
    dx, dz = dx / n, dz / n
    return a[0] + dx * s - dz * out, a[1] + dz * s + dx * out, math.degrees(math.atan2(-dz, dx))


def wall(p, a, b, h, mat, holes=(), thick=0.18, below=0.0):
    """One wall from a to b. h(x, z) is the ceiling. holes are (from, to, bottom, top) along it."""
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    x0, z0, yaw = along(a, b, 0)
    top = lambda s: h(*along(a, b, s)[:2])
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


def shell(room, plan, h, wall_mat, floor_mat, ceiling_mat, holes=None, thick=0.18, skirting=None, ceiling=True, floor=True, mats=None):
    """Walls, floor and ceiling. holes = {wall number: [(from, to, bottom, top)]}; mats = {wall number: material}."""
    holes = dict(holes or {})
    walls = room.part("walls", solid=True)
    for i, a, b in edges(plan):
        cut = list(holes.get(i, []))
        if abs(a[1]) < 1e-6 and abs(b[1]) < 1e-6:
            cut.append((-a[0] - DOOR_WIDTH / 2 - 0.05, -a[0] + DOOR_WIDTH / 2 + 0.05, 0, DOOR_HEIGHT + 0.05))
        wall(walls, a, b, h, (mats or {}).get(i, wall_mat), cut, thick)
        if skirting:
            n = math.dist(a, b)
            gaps = sorted((q[0], q[1]) for q in cut if q[2] < 0.1)
            s = 0
            for g0, g1 in gaps + [(n, n)]:
                if g0 - s > 0.05:
                    x, z, yaw = along(a, b, (s + g0) / 2, 0.012)
                    walls.box((g0 - s, 0.14, 0.024), (x, 0.07, z), skirting, (0, yaw, 0), bevel=0.006)
                s = g1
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
        c = room.part("ceiling")
        xs, zs = [q[0] for q in plan], [q[1] for q in plan]
        x0, x1, z0, z1 = min(xs) - .3, max(xs) + .3, min(zs) - .3, max(zs) + .3
        c.sheet(lambda u, v: (x1 + (x0 - x1) * u, h(x1 + (x0 - x1) * u, z0 + (z1 - z0) * v), z0 + (z1 - z0) * v), 14, 14, ceiling_mat)
        # The outside of the roof, so that daylight does not come through it in the bake.
        c.sheet(lambda u, v: (x0 + (x1 - x0) * u, h(x0 + (x1 - x0) * u, z0 + (z1 - z0) * v) + .12, z0 + (z1 - z0) * v), 14, 14, ceiling_mat)
    return walls


def window(p, a, b, hole, frame, bars=(2, 2), glass=None, thick=0.18, sill=0.12, r=0.028):
    """A frame, bars and a pane for a hole in the wall from a to b."""
    s0, s1, y0, y1 = hole
    w, h = s1 - s0, y1 - y0
    x, z, yaw = along(a, b, (s0 + s1) / 2, -thick * 0.45)
    rot = (0, yaw, 0)
    P = lambda s, y, out=0: (*(lambda q: (q[0], y, q[1]))(along(a, b, (s0 + s1) / 2 + s, -thick * 0.45 + out)),)
    for s in (-1, 1):
        p.box((0.07, h + .07, thick * 1.25), P(s * w / 2, (y0 + y1) / 2), frame, rot, bevel=0.012)
        p.box((w + .07, 0.07, thick * 1.25), P(0, (y0 + y1) / 2 + s * h / 2), frame, rot, bevel=0.012)
    if sill:
        p.box((w + .22, 0.045, thick + sill), P(0, y0 - .01, sill / 2 + .02), frame, rot, bevel=0.012)
    for i in range(1, bars[0]):
        p.box((r, h, 0.035), P(-w / 2 + w * i / bars[0], (y0 + y1) / 2), frame, rot, bevel=0.006)
    for i in range(1, bars[1]):
        p.box((w, r, 0.035), P(0, y0 + h * i / bars[1]), frame, rot, bevel=0.006)
    if glass:
        p.card(w, h, P(0, (y0 + y1) / 2, -.012), glass, rot)
    return P
