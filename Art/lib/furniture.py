"""Things to put in a room. Legs splay, shelves sag a little, and no two of anything match."""
import math

from kit import mix


def _leg(p, a, b, r0, r1, mat, seg=8):
    p.tube([a, b], [r0, r1], mat, seg=seg)


def round_table(p, at, r, h, top, leg="walnut", splay=0.72, legs=3, thick=0.035, yaw=0, trim=None):
    x, y, z = at
    p.lathe([(r * 0.93, 0), (r, thick * 0.4), (r, thick * 0.75), (r * 0.985, thick)], (x, y + h - thick, z), top, 32)
    if trim:
        p.lathe([(r * 1.004, 0), (r * 1.012, 0.006), (r * 1.004, 0.012)], (x, y + h - thick * 0.7, z), trim, 32, caps=False)
    for i in range(legs):
        a = math.radians(yaw + 360 * i / legs)
        _leg(p, (x + math.sin(a) * r * splay, y, z + math.cos(a) * r * splay), (x + math.sin(a) * r * 0.3, y + h - thick, z + math.cos(a) * r * 0.3), 0.016, 0.024, leg)


def table(p, at, size, top, leg="walnut", yaw=0, thick=0.04, splay=0.08):
    """size is (wide, tall, deep)."""
    from mathutils import Vector
    from kit import place
    w, h, d = size
    m = place(at, (0, yaw, 0))
    p.box((w, thick, d), tuple(m @ Vector((0, h - thick / 2, 0))), top, (0, yaw, 0), bevel=0.012, segments=2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            a = m @ Vector((sx * (w / 2 - 0.05 + splay * 0.5), 0, sz * (d / 2 - 0.05 + splay * 0.4)))
            b = m @ Vector((sx * (w / 2 - 0.12), h - thick, sz * (d / 2 - 0.1)))
            _leg(p, a, b, 0.016, 0.026, leg)


def stool(p, at, r=0.17, h=0.46, seat="velvet_blue", leg="walnut", yaw=0, legs=4):
    x, y, z = at
    p.lathe([(r * 0.85, 0), (r, 0.02), (r * 1.02, 0.045), (r * 0.8, 0.07), (0, 0.078)], (x, y + h - 0.06, z), seat, 20)
    for i in range(legs):
        a = math.radians(yaw + 360 * (i + .5) / legs)
        _leg(p, (x + math.sin(a) * r * 1.15, y, z + math.cos(a) * r * 1.15), (x + math.sin(a) * r * 0.55, y + h - 0.05, z + math.cos(a) * r * 0.55), 0.011, 0.016, leg, 6)


def chair(p, at, yaw=0, seat="velvet_blue", frame="walnut", h=0.45, w=0.44):
    """You sit facing the way yaw points."""
    from mathutils import Vector
    from kit import place
    m = place(at, (0, yaw, 0))
    P = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    p.box((w, 0.055, w), P(0, h - 0.02, 0), seat, (0, yaw, 0), bevel=0.022, segments=2, taper=0.96)
    for sx in (-1, 1):
        _leg(p, P(sx * w * 0.52, 0, w * 0.5), P(sx * w * 0.4, h - 0.04, w * 0.38), 0.012, 0.017, frame, 6)
        p.curve([P(sx * w * 0.5, 0, -w * 0.56), P(sx * w * 0.42, h, -w * 0.42), P(sx * w * 0.44, h + 0.44, -w * 0.62)], [0.012, 0.018, 0.012], frame, seg=6, steps=4)
    back = [P(w * 0.46 * (i / 4 - .5) * 2, h + 0.36 + 0.03 * math.sin(math.pi * i / 4), -w * 0.58 - 0.05 * math.sin(math.pi * i / 4)) for i in range(5)]
    p.curve(back, 0.028, seat, seg=6, steps=2)
    low = [P(w * 0.44 * (i / 4 - .5) * 2, h + 0.18, -w * 0.5 - 0.04 * math.sin(math.pi * i / 4)) for i in range(5)]
    p.curve(low, 0.014, frame, seg=6, steps=2)


def sofa(p, at, yaw=0, width=2.0, cloth="velvet_blue", feet="brass", cushions=None, depth=0.86):
    """An armful of a thing, with a back that curves round."""
    from mathutils import Vector
    from kit import place
    m = place(at, (0, yaw, 0))
    P = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    n = 14
    p.box((width * 0.93, 0.2, depth * 0.86), P(0, 0.23, 0.02), cloth, (0, yaw, 0), bevel=0.06, segments=2)
    seats = max(1, round(width / 0.75))
    for i in range(seats):
        x = (i - (seats - 1) / 2) * width * 0.86 / seats
        p.box((width * 0.85 / seats, 0.15, depth * 0.72), P(x, 0.385, 0.07), cloth, (0, yaw + (i - 1) * 0.6, 0), bevel=0.055, segments=3)
    path = []
    for i in range(n + 1):
        a = math.pi * (i / n)
        path.append((math.copysign(abs(math.cos(a)) ** 0.45, math.cos(a)) * width / 2, -abs(math.sin(a)) ** 0.6 * depth * 0.46 + depth * 0.36))
    for k, (hh, rr) in enumerate(((0.36, 0.10), (0.52, 0.11), (0.68, 0.105))):
        pts = [P(x * (1 + 0.012 * k), hh + (0.05 * math.sin(math.pi * i / n) if k == 2 else 0), z - 0.02 * k) for i, (x, z) in enumerate(path)]
        p.tube(pts, rr, cloth, seg=8)
    for x, z in ((-.42, .32), (.42, .32), (-.42, -.34), (.42, -.34)):
        p.cyl(0.018, 0.14, P(x * width, 0, z * depth), feet, r2=0.03, seg=8)
    for i, c in enumerate(cushions or []):
        s = 1 if i % 2 == 0 else -1
        cushion(p, P(s * (width * 0.36 - 0.14 * (i // 2)), 0.62, -0.14), 0.4, c, (-18, yaw + s * -16, s * 9))


def cushion(p, at, size, mat, rot=(0, 0, 0), thick=0.46):
    from mathutils import Matrix, Vector
    from kit import place
    m = place(at, rot)

    def side(k):
        def f(u, v):
            a, b = (u - .5) * 2, (v - .5) * 2
            fat = (1 - a ** 4) * (1 - b ** 4)
            pinch = 1 - 0.16 * (1 - (1 - a * a) * (1 - b * b)) * (1 - abs(a * b))
            return m @ Vector((a * size / 2 * pinch, b * size / 2 * pinch, k * size * thick / 2 * fat ** 0.55))
        return f
    p.sheet(lambda u, v: side(1)(1 - u, v), 6, 6, mat)
    p.sheet(side(-1), 6, 6, mat)


BOOKS = ("#8e3b36", "#c9a24b", "#2f5d73", "#e6dcc3", "#4f6f4a", "#6b4a6e", "#c4703f", "#1f2f46", "#b9b09a")


def books(p, at, length, mat, rng, yaw=0, h=0.23, d=0.16):
    """A row standing on a shelf, some leaning, one lying down. mat needs a white tint."""
    from mathutils import Vector
    from kit import place
    m = place(at, (0, yaw, 0))
    x = -length / 2
    while x < length / 2 - 0.05:
        w = rng.uniform(0.016, 0.048)
        hh = h * rng.uniform(0.7, 1.05)
        tilt = rng.uniform(6, 14) if rng.random() < 0.1 else 0
        c = rng.choice(BOOKS)
        p.box((w, hh, d * rng.uniform(0.8, 1)), tuple(m @ Vector((x + w / 2 + (hh * math.sin(math.radians(tilt)) / 2), hh / 2, 0))), mat, (0, yaw, -tilt),
              bevel=0.003, colour=mix(c, "#ffffff", rng.uniform(0, .12)))
        x += w + 0.002 + (hh * math.sin(math.radians(tilt)) if tilt else 0)
        if rng.random() < 0.07:
            x += rng.uniform(0.04, 0.12)


def bookcase(p, at, size, frame, book, rng, yaw=0, shelves=5, full=0.9):
    from mathutils import Vector
    from kit import place
    w, h, d = size
    m = place(at, (0, yaw, 0))
    P = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    r = (0, yaw, 0)
    for s in (-1, 1):
        p.box((0.03, h, d), P(s * (w / 2 - 0.015), h / 2, 0), frame, r, bevel=0.006)
    p.box((w, h, 0.015), P(0, h / 2, -d / 2 + 0.008), frame, r, bevel=0)
    p.box((w + 0.06, 0.035, d + 0.04), P(0, h, 0), frame, r, bevel=0.01)
    for i in range(shelves):
        y = 0.08 + i * (h - 0.1) / shelves
        p.box((w - 0.05, 0.022, d - 0.02), P(0, y, 0), frame, (0, yaw, rng.uniform(-.5, .5)), bevel=0.004)
        if rng.random() < full:
            books(p, P(rng.uniform(-.03, .03), y + 0.012, -0.01), w * rng.uniform(0.6, 0.9), book, rng, yaw, h=min(0.24, (h - 0.1) / shelves - 0.05), d=d * 0.7)


def pendant(p, r=0.16, drop=0.9, shade="brass", bulb="bulb_warm", cord="ink"):
    """Hangs from the part's own pivot, which is the hook, so that it can swing."""
    p.cyl(0.05, 0.025, (0, -0.025, 0), shade, seg=14)
    p.tube([(0, 0, 0), (0, -drop, 0)], 0.005, cord, seg=5)
    p.lathe([(r, 0), (r * 0.99, 0.012), (r * 0.82, r * 0.5), (r * 0.35, r * 0.95), (0.03, r * 1.15), (0.022, r * 1.4)], (0, -drop - r * 1.2, 0), shade, 24, caps=False)
    p.lathe([(r * 0.96, 0.002), (r * 0.78, r * 0.48), (r * 0.33, r * 0.92)][::-1], (0, -drop - r * 1.2, 0), "white", 24, caps=False)
    p.ball(r * 0.3, (0, -drop - r * 0.78, 0), bulb, seg=12)


def standing_lamp(p, at=(0, 0, 0), h=1.5, r=0.2, shade="linen", stand="brass", bulb="bulb_warm"):
    x, y, z = at
    p.lathe([(0.14, 0), (0.145, 0.012), (0.05, 0.03), (0.012, 0.05)], at, stand, 20)
    p.curve([(x, y + 0.03, z), (x + 0.02, y + h * 0.5, z), (x, y + h - 0.12, z)], 0.011, stand, seg=6)
    p.lathe([(r, 0), (r * 0.62, r * 1.3)], (x, y + h - 0.16, z), shade, 24, caps=False)
    p.lathe([(r * 0.61, r * 1.3), (r * 0.99, 0)], (x, y + h - 0.16, z), bulb, 24, caps=False)


def rug(p, at, size, mat, border=None, yaw=0, round_=False):
    x, y, z = at
    if round_:
        r = size
        p.lathe([(r, 0), (r, 0.008), (r * 0.985, 0.014)], at, border or mat, 36)
        p.lathe([(r * 0.86, 0), (r * 0.86, 0.017)], at, mat, 36)
        return
    p.box((size[0], 0.014, size[1]), (x, y + 0.007, z), border or mat, (0, yaw, 0), bevel=0.005)
    if border:
        p.box((size[0] - 0.24, 0.017, size[1] - 0.24), (x, y + 0.0085, z), mat, (0, yaw, 0), bevel=0.004)


def candle(p, at, r=0.03, h=0.12, wax="white", dish=None):
    x, y, z = at
    if dish:
        p.lathe([(r * 2, 0), (r * 2.4, 0.012), (r * 2.2, 0.012), (r * 1.6, 0.005)], at, dish, 16)
    p.lathe([(r * 1.05, 0), (r, h * 0.3), (r * 0.98, h * 0.94), (r * 0.8, h), (r * 0.5, h * 0.97), (0, h * 0.965)], (x, y + 0.004, z), wax, 12)
    p.cyl(0.002, 0.012, (x, y + h * 0.965, z), "ink", seg=4)
    return (x, y + h + 0.004, z)


def picture(p, at, size, art, frame="brass", yaw=0, deep=0.03, border=0.05, tilt=0, mount=None):
    """Hangs facing the way yaw points. art is a material whose texture is the picture."""
    from mathutils import Vector
    from kit import place
    w, h = size
    m = place(at, (0, yaw, tilt))
    b = border
    for x, y, sx, sy in ((0, h / 2 + b / 2, w + 2 * b, b), (0, -h / 2 - b / 2, w + 2 * b, b), (-w / 2 - b / 2, 0, b, h), (w / 2 + b / 2, 0, b, h)):
        p.box((sx, sy, deep), tuple(m @ Vector((x, y, deep / 2))), frame, (0, yaw, tilt), bevel=min(0.012, b * 0.3))
    p.box((w + b, h + b, 0.01), tuple(m @ Vector((0, 0, 0.005))), "ink", (0, yaw, tilt), bevel=0)
    p.card(w, h, tuple(m @ Vector((0, 0, 0.014))), art, (0, yaw, tilt))


def mug(p, at, mat, h=0.09, r=0.04, yaw=0, drink=None):
    x, y, z = at
    p.lathe([(r * 0.8, 0), (r * 0.95, 0.008), (r, h), (r * 0.9, h), (r * 0.86, h * 0.86)], at, mat, 16)
    a = math.radians(yaw)
    d = lambda k, yy: (x + math.sin(a) * k, y + yy, z + math.cos(a) * k)
    p.curve([d(r * 0.95, h * 0.8), d(r * 1.75, h * 0.72), d(r * 1.7, h * 0.35), d(r * 0.92, h * 0.25)], 0.006, mat, seg=5, steps=3)
    p.cyl(r * 0.87, 0.002, (x, y + h * 0.84, z), drink or "ink", seg=16)


def plate(p, at, r, mat, rim=None):
    p.lathe([(r * 0.55, 0), (r * 0.6, 0.006), (r * 0.97, 0.016), (r, 0.02), (r * 0.95, 0.021), (r * 0.62, 0.010), (0, 0.009)], at, mat, 28)
    if rim:
        p.lathe([(r * 0.975, 0.0205), (r * 1.004, 0.0215), (r * 0.99, 0.0225)], at, rim, 28, caps=False)


def bottle(p, at, h, mat, label=None, cap="brass", r=0.035):
    p.lathe([(r * 0.9, 0), (r, 0.01), (r, h * 0.58), (r * 0.9, h * 0.66), (r * 0.36, h * 0.8), (r * 0.36, h * 0.96)], at, mat, 14)
    p.cyl(r * 0.42, h * 0.06, (at[0], at[1] + h * 0.95, at[2]), cap, seg=10)
    if label:
        p.lathe([(r * 1.01, h * 0.2), (r * 1.01, h * 0.45)], at, label, 14, caps=False)


def paper_fan(room, at, rot=(0, 0, 0), paper="paint", stick="cedar_wood", colour="#f3ead6", mark="#c23343", **grab):
    """An uchiwa. Waved at things, it is wind: lanterns swing and candles go out."""
    p = room.part("paper_fan", at, rot, grab=dict(name="Fan", mass=.08, tags_out=["Wind"], tip=[0, .24, .06], radius=.16, sounds=["cloth_1"], volume=.3, **grab), loose=True, turned=True)
    p.prism([(math.cos(a) * .125, .245 + math.sin(a) * .115) for a in (math.radians(k * 20) for k in range(18))], .003, (0, 0, .0015), paper, (-90, 0, 0), colour=colour)
    p.prism([(.03 + math.cos(a) * .045, .26 + math.sin(a) * .045) for a in (math.radians(k * 30) for k in range(12))], .005, (0, 0, .0025), paper, (-90, 0, 0), colour=mark)
    p.box((.02, .20, .008), (0, .09, 0), stick, bevel=.003)
    return p


def home_mat(room, at, yaw=0, cloth="velvet_green", border="brass_dull", ring="brass_line"):
    """The doormat that makes this somebody's home. Every room has one just inside."""
    p = room.part("home_mat", at, (0, yaw, 0), home={"lit": "home_mat_lit", "yaw": yaw}, loose=True)
    rug(p, (0, 0, 0), (0.95, 0.6), cloth, border)
    lit = room.part("home_mat_lit", (at[0], at[1] + 0.02, at[2]), (0, yaw, 0), loose=True)
    lit.lathe([(0.12, 0), (0.135, 0.004), (0.15, 0)], (0, 0, 0), ring, 28, caps=False)
    # A burrow, seen from the front, with two ears coming out of it.
    for s in (-1, 1):
        lit.lathe([(0.0, -0.085), (0.018, -0.05), (0.022, 0.0), (0.014, 0.05), (0, 0.07)], (s * 0.032, 0.004, 0.035), ring, 8, (-90 + 0, s * 9, 0), scale=(1, 1, 0.12))
    lit.lathe([(0.0, 0), (0.05, 0.002), (0.052, 0.004), (0, 0.006)], (0, 0, -0.045), ring, 16)
    return p
