"""The apartment from github.com/CassidyPrather/apartment, squeezed in. Its walls and most of its furniture come from
Rooms/Apartment/Editor/ApartmentImport.cs; this adds the parts that do something, and the pieces people get close to.

It is built a fifth larger than life: doors are 2.44 m and tables .90, so what is added here is too."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import flora
import furniture as f
from kit import Room, mix, place, through
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

r = Room("Apartment", seed=12)
rng = r.random

r.mat("frame", "#e9e4d8", gloss=.4)
r.mat("site_night", "#050505", gloss=.9, glow="#ffffff", power=.9, glowtex="wirenook_night_big_x")
r.mat("site_day", "#050505", gloss=.9, glow="#ffffff", power=.8, glowtex="wirenook_day_big_x")
r.mat("shade", "#e9d9b4", tex="linen", tile=.5, gloss=.05, glow="#ffcf8a", power=.55)
r.mat("glaze_blue", "#2f5f86", gloss=.75)
r.mat("biscuit", "#c98d4b", gloss=.25)
r.mat("chip", "#4a2c1b", gloss=.4)
r.mat("tea", "#7a3d17", gloss=.9)
r.mat("plastic", "#24272d", gloss=.35)
r.mat("plastic_soft", "#33373f", gloss=.15)
r.mat("keycap", "#e4ddcf", gloss=.3)
r.mat("keycap_blue", "#3f6a8c", gloss=.3)
r.mat("alloy", "#9aa0a8", metal=.8, gloss=.55)
r.mat("off_glass", "#0b0d12", gloss=.92)
r.mat("smoke_glass", "#5b6b7c", shader="Glass", alpha=.22, gloss=.95)
r.mat("fan_glow", "#0b1c2a", glow="#54b8ff", power=.9)
r.mat("led", "#1a1a1a", glow="#a8ffd0", power=1.2)
r.mat("desk_wood", "#98604b", tex="apt_wood", tile=.9, gloss=.4, relief=False)
r.mat("board_wood", "#e8c193", tex="apt_wood", tile=.5, gloss=.3, relief=False)
r.mat("chair_cloth", "#2f3a5c", tex="cloth", tile=.35, gloss=.1)
r.mat("throw_cream", "#e8ddc6", tex="carpet", tile=.42, gloss=.05)
r.mat("quilt", "#ffffff", tex="apt_quilt", tile=.6, gloss=.08, wrap=.6, relief=False)
r.mat("sheet_white", "#e6e3da", tex="apt_sheet", tile=.4, gloss=.1, wrap=.4, relief=False)
r.mat("pillow_grey", "#a9a6b2", tex="cloth", tile=.4, gloss=.1)
r.mat("ticking", "#4a4d57", tex="cloth", tile=.4, gloss=.1)
r.mat("sofa_sage", "#8ca897", tex="cloth", tile=.45, gloss=.12)
r.mat("throw_brown", "#775246", tex="cloth", tile=.7, gloss=.05)
r.mat("bunnies", "#ffffff", tex="apt_bunnies", tile=.95, gloss=.08, relief=False)
r.mat("galaxy", "#ffffff", tex="apt_galaxy", tile=1.0, gloss=.1, relief=False)
r.mat("mosaic", "#ffffff", tex="apt_mosaic", tile=.44, gloss=.35, relief=False)
r.mat("bean_cloth", "#87694a", tex="cloth", tile=.5, gloss=.1)
r.mat("porcelain", "#f1efe8", gloss=.8)
r.mat("coffee", "#1c0f08", gloss=.9)
r.mat("paper", "#f4f1ea", tex="apt_sheet", tile=.3, gloss=.05, relief=False)
r.mat("lemon_peel", "#ecc53a", tex="plaster", tile=.12, gloss=.35)
r.mat("crust", "#a8622c", gloss=.2)
r.mat("crumb", "#efd9ae", gloss=.05)
r.doorframe("frame", "brass_dull")


# -- helpers -------------------------------------------------------------------------------------------

def rr(w, d, k=.25, n=32, x=0.0, z=0.0):
    """A rounded oblong, as points (x, z) going round. k: 1 is an ellipse, .1 nearly square."""
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        c, s = math.cos(a), math.sin(a)
        out.append((x + math.copysign(abs(c) ** k, c) * w / 2, z + math.copysign(abs(s) ** k, s) * d / 2))
    return out


def bar_ring(w, d, c, n=4, x=0.0, z=0.0):
    """An oblong with true quarter-round corners of radius c, n steps to a corner."""
    out = []
    for q, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = math.radians(90 * q + 90 * i / n)
            out.append((x + sx * (w / 2 - c) + math.cos(a) * c, z + sz * (d / 2 - c) + math.sin(a) * c))
    return out


def at_height(ring, y):
    return [(x, y, z) for x, z in ring]


def pad(p, size, at, mat, rot=(0, 0, 0), crown=.35, cord=None, corner=.24, n=40, plump=0.0):
    """Upholstery, the same on both faces unless crown says how much of the height the top swells by."""
    w, h, d = size
    e = min(h * .3, .045)
    top = h / 2
    fall = h * crown * .5
    ring = lambda y, inset, q=1.0: [(x * q, y, z * q) for x, z in rr(w - 2 * inset, d - 2 * inset, corner + .5 * (1 - q), n)]
    rings = [[(0, top, 0)], ring(top - fall * .05, 0, .4), ring(top - fall * .22, 0, .72), ring(top - fall * .55, 0, .91), ring(top - fall - e * .35, e * .3),
             ring(top - fall - e * 1.1, 0), ring(-h * .05, -h * .03 - plump), ring(-top + e, e * .05), ring(-top + .001, e * .8), [(0, -top, 0)]]
    p.loft(rings, mat, at, rot)
    if cord:
        m = place(at, rot)
        path = [m @ Vector(q) for q in ring(top - fall - e * .5, e * .03)]
        p.tube([*path, path[0]], .0065, cord, seg=5, _smooth=True)


def pillow(p, size, at, mat, rot=(0, 0, 0), seed=0):
    """Two faces sewn together round the edge, fat in the middle, with creases running in from the corners."""
    w, thick, d = size
    m = place(at, rot)
    tu, tv = r.tiles(mat)

    def edge(a, b):
        pinch = 1 - .10 * (1 - (1 - a * a) * (1 - b * b)) * (1 - abs(a * b))
        return a * w / 2 * pinch, b * d / 2 * pinch

    def side(k):
        def go(u, v):
            a, b = math.sin((u - .5) * math.pi), math.sin((v - .5) * math.pi)
            x, z = edge(a, b)
            fat = max(0, (1 - a ** 4) * (1 - b ** 4)) ** .5
            far = max(abs(a), abs(b))
            crease = .012 * math.sin(10 * math.atan2(b, a) + seed + k) * far ** 2 * (1 - far ** 6)
            soft = .012 * noise.noise(Vector((a * 1.4 + seed, b * 1.4, k * 3))) * (1 - far ** 4)
            return m @ Vector((x, k * thick / 2 * fat + crease + soft, z))
        return go
    p.sheet(lambda u, v: side(1)(1 - u, 1 - v), 16, 14, mat, uv_scale=(w / tu, d / tv))
    p.sheet(lambda u, v: side(-1)(1 - u, v), 16, 14, mat, uv_scale=(w / tu, d / tv))
    seam = []
    for a0, b0, da, db in ((-1, -1, 1, 0), (1, -1, 0, 1), (1, 1, -1, 0), (-1, 1, 0, -1)):
        for i in range(10):
            x, z = edge(a0 + da * 2 * i / 10, b0 + db * 2 * i / 10)
            seam.append(m @ Vector((x, 0, z)))
    p.tube([*seam, seam[0]], .006, mat, seg=5, _smooth=True)


def drape(p, path, wide, mat, m, thick=.009, ripple=.014, waves=2.3, seed=0.0, nu=22, nv=40, skew=0.0, fray=None, flare=0.0, on=False, flip=False, **more):
    """A cloth laid along path, points of (out, up) seen from its side, and wide across it. It stands off by its own
    folds, which deepen towards the ends that hang. on: it settles onto what p already is, wherever that lies near path."""
    line, _ = through([(0, y, z) for z, y in path], 0, 8)
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)
    total = run[-1]

    def spot(s):
        i = max(1, next((k for k, v in enumerate(run) if v >= s), len(line) - 1))
        k = (s - run[i - 1]) / max(1e-9, run[i] - run[i - 1])
        here = line[i - 1].lerp(line[i], k)
        way = (line[min(len(line) - 1, i + 1)] - line[max(0, i - 2)]).normalized()
        return here, Vector((0, way.z, -way.y))

    def base(u, v):
        q, out = spot(total * v)
        out = -out if out.y < 0 and abs(out.y) > abs(out.z) else out
        hang = abs(v - .5) * 2
        x = (u - .5) * wide * (1 + flare * hang) + skew * (v - .5) + .012 * noise.noise(Vector((seed, v * 4, u * 2)))
        return Vector((x, q.y, q.z)), out, hang

    high = [[0.0] * (nv + 1) for _ in range(nu + 1)]
    if on:
        tree, m3, lift = BVHTree.FromBMesh(p.bm), m.to_3x3(), .11
        for i in range(nu + 1):
            for j in range(nv + 1):
                q, out, _ = base(i / nu, j / nv)
                hit = tree.ray_cast(m @ (q + out * lift), -(m3 @ out), lift + .07)
                high[i][j] = lift - hit[3] if hit[0] else None
        for i in range(nu + 1):  # where there is nothing under it, as its neighbours lie
            for j in range(nv + 1):
                if high[i][j] is None:
                    near = [high[a][b] for a in range(max(0, i - 3), min(nu, i + 3) + 1) for b in range(max(0, j - 2), min(nv, j + 2) + 1) if high[a][b] is not None]
                    high[i][j] = min(near) if near else 0.0
        raw = [row[:] for row in high]
        for _ in range(7):
            high = [[max(raw[i][j], sum(high[max(0, min(nu, i + a))][max(0, min(nv, j + b))] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) / 4) for j in range(nv + 1)] for i in range(nu + 1)]

    def point(u, v):
        q, out, hang = base(u, v)
        fold = ripple * (.35 + .65 * hang) * (1 + math.sin(waves * 2 * math.pi * u + seed + 1.4 * math.sin(v * 3 + seed)) * .8 + .5 * noise.noise(Vector((u * 5, v * 5, seed))))
        return m @ (q + out * (thick + max(0, fold) + high[round(u * nu)][min(nv, round(v * nv))]))
    tu, tv = r.tiles(mat)
    p.sheet(point, nu, nv, mat, thick=thick, uv_scale=(wide / tu, total / tv * (-1 if flip else 1)), uv_at=(seed * .13, seed * .07), **more)
    if fray:
        for v in (0, 1):
            for i in range(round(wide / .028)):
                q = Vector(point((i + .5) / round(wide / .028), v))
                a = rng.uniform(-.008, .008)
                p.tube([q, q + Vector((a, -.022, a)), q + Vector((a * 2, -.045, -a))], [.0038, .0032, .0016], fray, seg=3)


def coil(p, at, points, rad, mat, seg=6):
    p.curve([tuple(Vector(at) + Vector(q)) for q in points], rad, mat, seg=seg, steps=5)


# -- the desk, and the computer on it ------------------------------------------------------------------
# It faces the room, which is -x; in these parts +z is towards whoever sits there and +x is to their left.

DESK = .899
d = r.part("desk", (4.488, 0, 5.286), (0, -90, 0), solid=True)
W, D = 2.164, .868
G = dict(spin_uv=1)  # the grain runs up the picture, and along a desk
d.box((W, .040, D), (0, DESK - .020, 0), "desk_wood", bevel=.010, segments=2, **G)
d.box((W - .05, .016, D - .05), (0, DESK - .047, 0), "desk_wood", bevel=.004, **G)
under = DESK - .055
for x in (-1.056, -.506):  # the sides of the drawers
    d.box((.026, under, D - .07), (x, under / 2, -.005), "desk_wood", bevel=.004)
d.box((.034, under, D - .07), (1.045, under / 2, -.005), "desk_wood", bevel=.005)
d.box((.042, .05, D - .02), (1.045, .025, 0), "desk_wood", bevel=.006, **G)
d.box((1.52, .56, .020), (.27, under - .28, -.215), "desk_wood", bevel=.003, **G)
d.box((1.53, .070, .022), (.27, under - .035, .352), "desk_wood", bevel=.004, **G)
d.box((.53, under - .08, .018), (-.781, .08 + (under - .08) / 2, -.38), "desk_wood", bevel=.003)
d.box((.53, .018, D - .10), (-.781, .085, -.01), "desk_wood", bevel=.003)
d.box((.53, .080, .018), (-.781, .040, .345), "ink", bevel=.003)
y = .098
for h in (.300, .205, .205):  # deep one at the bottom, for files
    d.box((.516, h, .022), (-.781, y + h / 2, .388), "desk_wood", bevel=.004, **G)
    # Each front is a panel in a frame.
    for sy in (0, 1):
        d.box((.516, .034, .009), (-.781, y + .017 + sy * (h - .034), .401), "desk_wood", bevel=.003, **G)
    for sx in (-1, 1):
        d.box((.034, h - .068, .009), (-.781 + sx * .241, y + h / 2, .401), "desk_wood", bevel=.003)
    hy = y + h / 2 + .006
    # A cup pull: half a bowl, screwed on by its back plate.
    d.box((.118, .034, .003), (-.781, hy, .4000), "brass_dull", bevel=.001)
    d.sheet(lambda u, v, hy=hy: (-.781 + .055 * math.cos(math.pi * u) * math.cos(v * 1.45) ** .5, hy + .017 - .030 * (1 - math.cos(v * 1.45)) * .6 - .001,
                                 .401 + .026 * math.sin(math.pi * u) ** .6 * math.sin(.12 + v * 1.45)), 14, 6, "brass_dull", thick=.002)
    y += h + .006
d.lathe([(.030, -.014), (.036, -.001), (.036, .003), (.031, .0045), (.027, .002), (.026, -.012)], (.10, DESK, -.335), "plastic", 28, caps=False)
d.cyl(.0275, .002, (.10, DESK - .0005, -.335), "ink", seg=28)

SCREENS = (("right", 5.041, -83.1), ("left", 5.663, -96.9))
for name, z, yaw in SCREENS:
    m = place((4.6275, 1.307, z), (0, yaw, 0))
    at = tuple(m @ Vector((0, 0, .006)))
    r.part(f"night_{name}", at, (0, yaw, 0), loose=True, lm=0).card(.622, .350, (0, 0, 0), "site_night")
    r.part(f"day_{name}", tuple(m @ Vector((0, 0, .0066))), (0, yaw, 0), loose=True, lm=0).card(.622, .350, (0, 0, 0), "site_day")
    b = r.part(f"page_{name}", tuple(m @ Vector((0, -.187, .011))), (0, yaw, 0), loose=True, lm=0, toggle=dict(shows=[f"night_{name}"], hides=[f"day_{name}"], on=name == "left", everyone=True, text="wirenook.net"))
    b.box((.10, .009, .008), (0, 0, 0), "brass_dull", bevel=.003, segments=2)
    s = r.part(f"monitor_{name}", (4.6275, 1.307, z), (0, yaw, 0), lm=.4)
    s.box((.648, .386, .012), (0, -.0055, -.0035), "plastic", bevel=.003)
    for sx in (-1, 1):
        s.box((.0135, .386, .012), (sx * .3175, -.0055, .0025), "plastic", bevel=.003)
    s.box((.648, .012, .012), (0, .1815, .0025), "plastic", bevel=.003)
    s.box((.648, .0235, .012), (0, -.1868, .0025), "plastic", bevel=.003)
    s.ball(.0025, (-.295, -.187, .0085), "led", seg=8)
    # The back: a shell that swells over the works, slots for the heat, and the arm of its stand.
    s.loft([[(x, y - .005, -.009) for x, y in bar_ring(.640, .378, .014)], [(x, y - .005, -.016) for x, y in bar_ring(.630, .368, .018)],
            [(x, y - .012, -.034) for x, y in bar_ring(.47, .27, .05)], [(x, y - .012, -.040) for x, y in bar_ring(.44, .24, .05)]], "plastic_soft", soft=False)
    for i in range(9):
        s.box((.018, .003, .004), (-.10 + i * .025, .088, -.0395), "ink", bevel=0)
    s.box((.11, .11, .012), (0, -.01, -.045), "plastic", bevel=.004)
    s.cyl(.017, .070, (-.035, -.01, -.066), "plastic", rot=(0, 0, -90), bevel=.003, seg=20)
    foot = DESK - 1.307
    s.loft([at_height(bar_ring(.062, .030, .012, 3, 0, -.085), foot + .010), at_height(bar_ring(.056, .026, .011, 3, 0, -.083), .010), at_height(bar_ring(.046, .020, .009, 3, 0, -.083), .018)],
           "alloy", soft=False)
    s.box((.050, .040, .034), (0, -.012, -.068), "plastic", bevel=.006)
    s.loft([at_height(bar_ring(.300, .220, .030, 4, 0, -.020), foot + .0005), at_height(bar_ring(.304, .224, .032, 4, 0, -.020), foot + .003),
            at_height(bar_ring(.304, .224, .032, 4, 0, -.020), foot + .009), at_height(bar_ring(.296, .216, .028, 4, 0, -.020), foot + .013)], "alloy", soft=False)
    # Power and picture go down behind, along the desk and into the hole for them.
    hole = m.inverted() @ Vector((4.488 + .335, DESK, 5.286 + .10))
    for k in (-1, 1):
        s.box((.026, .016, .016), (.09 + k * .022, -.105, -.040), "ink", bevel=.003)
        s.curve([(.09 + k * .022, -.105, -.046), (.088 + k * .02, -.19, -.075), (.07 + k * .012, foot + .06, -.135), (hole.x * .45 + k * .006 + .03, foot + .0045, -.155 + k * .004),
                 (hole.x + k * .009, foot + .005, hole.z + .012), (hole.x + k * .007, foot - .004, hole.z)], .0036, "ink", seg=6, steps=6)
    if name == "right":
        s.loft([at_height(bar_ring(.112, .034, .016, 4, -.02, -.006), y) for y in (.196, )] + [at_height(bar_ring(.116, .038, .018, 4, -.02, -.006), y) for y in (.199, .225)]
               + [at_height(bar_ring(.108, .030, .014, 4, -.02, -.006), .230)], "plastic", soft=False)
        s.cyl(.0105, .004, (-.02, .2125, .0115), "off_glass", rot=(90, 0, 0), seg=22, bevel=.001)
        s.ball(.0018, (.018, .2125, .0135), "led", seg=8)
        s.box((.050, .012, .036), (-.02, .191, -.006), "plastic", bevel=.004)
        s.box((.046, .050, .006), (-.02, .170, -.0235), "plastic", bevel=.002, rot=(12, 0, 0))
        s.curve([(-.05, .205, -.024), (-.07, .15, -.05), (-.05, .02, -.075), (-.02, -.2, -.103), (.02, foot + .02, -.12), (hole.x + .012, foot + .004, hole.z + .02), (hole.x, foot - .004, hole.z)], .0024, "ink", seg=6, steps=5)

# The keyboard: every key where it is on a real one, blue for the ones that are not letters.
U, TILT = .02285, 5
k = r.part("keyboard", (4.322, DESK, 5.731), (0, -90, 0), lm=.4, touch=dict(sounds=["click", "tink_0"], volume=.22, margin=.01))
top = place((0, .0195, 0), (TILT, 0, 0))
P = lambda x, y, z: tuple(top @ Vector((x, y, z)))
case = [[P(x, y, z) for x, z in bar_ring(.537 - i, .170 - i, .010, 3)] for y, i in ((-.0125, .008), (-.0105, .002), (-.001, 0), (.0015, .003))]
k.loft(case, "plastic", soft=False)
for s in (-1, 1):
    k.box((.035, .019, .012), (s * .22, .0095, -.068), "plastic", bevel=.003)
key = lambda x, z, w=1, h=1, blue=False: k.box((w * U - .0022, .0105, h * U - .0022), P(x, .0065, z), "keycap_blue" if blue else "keycap", (TILT, 0, 0), taper=.80 if w < 2 and h < 2 else .93, bevel=.0014)
x0, z0 = 22.5 * U / 2, -2.68 * U
rows = [
    [(1, 1), (-1, 0), *[(1, 0)] * 4, (-.5, 0), *[(1, 1)] * 4, (-.5, 0), *[(1, 0)] * 4, (-.25, 0), *[(1, 1)] * 3],
    [*[(1, 0)] * 13, (2, 1), (-.25, 0), *[(1, 1)] * 3, (-.25, 0), *[(1, 1)] * 4],
    [(1.5, 1), *[(1, 0)] * 12, (1.5, 0), (-.25, 0), *[(1, 1)] * 3, (-.25, 0), *[(1, 0)] * 3],
    [(1.75, 1), *[(1, 0)] * 11, (2.25, 1), (-3.5, 0), *[(1, 0)] * 3],
    [(2.25, 1), *[(1, 0)] * 10, (2.75, 1), (-1.25, 0), (1, 1), (-1.25, 0), *[(1, 0)] * 3],
    [*[(1.25, 1)] * 3, (6.25, 0), *[(1.25, 1)] * 4, (-.25, 0), *[(1, 1)] * 3, (-.25, 0), (2, 0), (1, 0)],
]
for j, row in enumerate(rows):
    x, z = x0, z0 + (j + (.25 if j else 0)) * U
    for w, blue in row:
        if w > 0:
            key(x - w * U / 2, z, w, 1, blue)
        x -= abs(w) * U
for j in (2, 4):  # the two tall ones at the right-hand end
    key(x0 - 22 * U, z0 + (j + .75) * U, 1, 2, True)
for i in range(3):
    k.ball(.0016, P(x0 - (19 + i * .9) * U, .0016, z0), "led", seg=8)

mo = r.part("mouse", (4.363, DESK, 5.196), (0, -90, 0), lm=.3, touch=dict(sounds=["click"], volume=.3, margin=.015))
mo.prism(bar_ring(.270, .232, .016), .0035, (.0, 0, -.004), "chair_cloth", bevel=.001)
body = []
for y, w, l, zz in ((.0036, .062, .112, 0), (.0055, .070, .122, 0), (.016, .073, .126, 0), (.027, .068, .118, .001), (.036, .056, .098, .005), (.0415, .036, .064, .010), (.043, .014, .026, .013)):
    body.append(at_height(rr(w, l, .72, 28, 0, -zz), y))
mo.loft(body, "plastic")
mo.tube([(0, .0335, .056), (0, .040, .032), (0, .0425, .008), (0, .0432, -.006)], .0008, "ink", seg=5)
mo.tube([(-.036, .0275, -.006), (-.022, .0388, -.007), (0, .0432, -.008), (.022, .0388, -.007), (.036, .0275, -.006)], .0008, "ink", seg=5)
mo.cyl(.0085, .007, (.0035, .0365, .030), "plastic_soft", rot=(0, 0, 90), seg=20, bevel=.001)

n = r.part("notepad", (4.292, DESK, 4.955), (0, -97, 0), lm=.3, touch=dict(sounds=["book_0", "book_1"], volume=.3))
n.box((.112, .010, .150), (0, .005, 0), "paper", bevel=.001)
n.box((.114, .0014, .152), (0, .0107, 0), "keycap_blue", bevel=.0005)
for i in range(13):
    n.tube([(-.048 + i * .008 + math.cos(a) * .0009, .006 + math.sin(a) * .0068, -.0745 + math.cos(a) * .0042) for a in (2 * math.pi * q / 10 for q in range(11))], .0008, "steel", seg=4)
n.lathe([(0, 0), (.0008, .001), (.0042, .014), (.0042, .150), (.0044, .151), (.0044, .160), (.0038, .172), (0, .173)], (.028, .0156, -.072), "brass_dull", 6, (90, 14, 0), facets=True)

t = r.part("tower", (4.424, DESK, 4.541), (0, -90, 0), solid=True, lm=.5, touch=dict(sounds=["metal_0", "metal_1", "click"], volume=.15))
w, h, l = .272, .579, .524
for sx in (-1, 1):
    for sz in (-1, 1):
        t.cyl(.016, .016, (sx * .105, 0, sz * .215), "plastic_soft", bevel=.003, seg=16)
lo = .015
t.box((w, .018, l), (0, lo + .009, 0), "plastic", bevel=.004)
t.box((w, .018, l), (0, h - .009, 0), "plastic", bevel=.004)
t.box((.006, h - lo - .034, l - .010), (-w / 2 + .003, (h + lo) / 2, 0), "plastic", bevel=.001)
t.box((w - .004, h - lo - .034, .006), (0, (h + lo) / 2, -l / 2 + .003), "plastic", bevel=.001)
for y in (lo + .022, h - .022):
    t.box((.008, .010, l - .012), (w / 2 - .005, y, 0), "plastic", bevel=.002)
t.box((.012, h - lo - .034, .016), (w / 2 - .007, (h + lo) / 2, l / 2 - .012), "plastic", bevel=.003)
t.box((.012, h - lo - .034, .016), (w / 2 - .007, (h + lo) / 2, -l / 2 + .010), "plastic", bevel=.003)
t.box((.004, h - lo - .044, l - .030), (w / 2 - .003, (h + lo) / 2, 0), "smoke_glass", bevel=0)
for y in (lo + .05, h - .05):
    for z in (-l / 2 + .010, l / 2 - .012):
        t.cyl(.006, .005, (w / 2 - .002, y, z), "steel", rot=(0, 0, -90), bevel=.001, seg=14)
# Its face: slats to breathe through, a button, and a light that says it is on.
t.box((w - .006, h - lo - .034, .006), (0, (h + lo) / 2, l / 2 - .016), "ink", bevel=0)
for sx in (-1, 1):
    t.box((.018, h - lo - .034, .016), (sx * (w / 2 - .010), (h + lo) / 2, l / 2 - .008), "plastic", bevel=.003)
for i in range(19):
    t.box((w - .034, .015, .009), (0, lo + .040 + i * .0268, l / 2 - .0075), "plastic_soft", bevel=.003, rot=(-14, 0, 0))
t.cyl(.011, .004, (.085, h - .001, l / 2 - .045), "alloy", bevel=.001, seg=22)
t.lathe([(.0125, 0), (.0145, .0012), (.0125, .0022)], (.085, h - .0006, l / 2 - .045), "led", 24, caps=False)
for i in range(3):
    t.box((.014, .002, .006), (.045 - i * .024, h - .0002, l / 2 - .045), "ink", bevel=0)
# Inside: the board, the big card held level, a cooler and three fans.
t.box((.004, .42, .34), (-w / 2 + .012, .335, -.06), "ink", bevel=0)
t.box((.132, .046, .30), (-.0605, .235, -.09), "plastic_soft", bevel=.008)
t.box((.116, .006, .302), (-.052, .262, -.09), "alloy", bevel=.002)
t.box((.004, .010, .20), (.0065, .238, -.09), "fan_glow", bevel=0)
for z in (-.165, -.02):
    t.cyl(.050, .004, (-.052, .2095, z), "ink", seg=24)
t.box((.09, .11, .11), (-.082, .395, -.09), "alloy", bevel=.004)
for i in range(4):
    t.box((.030, .118, .006), (-.107, .395, .005 + i * .013), "plastic_soft", bevel=.002)
    t.box((.004, .110, .006), (-.0905, .395, .005 + i * .013), "fan_glow", bevel=0)
t.box((w - .05, .098, l - .06), (-.012, lo + .066, -.005), "plastic", bevel=.004)


def fan(x, y, z, rot, rad=.055):
    q = place((x, y, z), rot)
    ring = [q @ Vector((math.cos(a) * rad, 0, math.sin(a) * rad)) for a in (2 * math.pi * i / 24 for i in range(25))]
    t.tube(ring, .0045, "fan_glow", seg=5, _smooth=True)
    t.lathe([(.018, -.006), (.018, .006), (.014, .009), (0, .0095)], (x, y, z), "plastic", 20, rot)
    for i in range(7):
        a = 2 * math.pi * i / 7
        c = lambda s, g, up: q @ Vector((math.cos(a + g) * s, up, math.sin(a + g) * s))
        blade = [c(.016, -.15, -.005), c(.016, .25, .005), c(rad - .004, .55, .005), c(rad - .004, .08, -.005)]
        t.mesh(blade + [v + q.to_3x3() @ Vector((0, .0012, 0)) for v in blade], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "plastic_soft")


fan(-.035, .395, -.09, (0, 0, -90), .046)
fan(-.045, .46, -l / 2 + .013, (90, 0, 0))
for y in (.18, .32, .46):
    fan(-.012, y, l / 2 - .0285, (90, 0, 0), .058)
r.light((4.25, 1.3, 5.35), "#8fa8ff", .7, 3, bulb=.25)
r.spot("sound", (4.6, .9, 4.6), clip="loop_hum", volume=.07, reach=4, near=.6, pitch=1.4)

lap = r.part("laptop", (4.462, DESK, 6.178), (0, -90, 0), lm=.4, touch=dict(sounds=["click", "tink_1"], volume=.2))
base = [at_height(bar_ring(.368 - i, .254 - i, .012, 4), y) for y, i in ((.003, .012), (.007, .002), (.0165, 0), (.0185, .002))]
lap.loft(base, "alloy", soft=False)
for sx in (-1, 1):
    for sz in (-1, 1):
        lap.box((.03, .004, .008), (sx * .14, .002, sz * .09), "ink", bevel=.001)
lap.box((.312, .0020, .108), (0, .0189, -.036), "ink", bevel=0)
for j in range(5):
    xs, cells = .1515, ([1.6, *[1] * 11, 1.6], [1.3, *[1] * 12, .9], [1.8, *[1] * 11, 1.4], [2.3, *[1] * 10, 1.9], [1, 1, 1, 1.3, 5, 1.3, 1, 1, 1, .8, .8])[j]
    unit = .303 / sum(cells)
    for c in cells:
        lap.box((c * unit - .003, .0022, .0172), (xs - c * unit / 2, .0208, -.079 + j * .0205), "plastic_soft", bevel=0)
        xs -= c * unit
lap.box((.112, .0018, .070), (0, .0188, .071), "plastic_soft", bevel=0)
lap.cyl(.0065, .30, (.15, .0185, -.123), "plastic", rot=(0, 0, 90), seg=14)
lid = place((0, .0185, -.123), (-17, 0, 0))
Q = lambda x, y, z: tuple(lid @ Vector((x, y, z)))
lap.loft([[Q(x, y + .121, z) for x, y in bar_ring(.368 - i, .240 - i, .012, 4)] for z, i in ((.004, .003), (.0025, 0), (-.0035, 0), (-.0055, .004))], "alloy", soft=False)
lap.loft([[Q(x, y + .121, z) for x, y in bar_ring(.362, .234, .010, 4)] for z in (.0036, .0046)], "off_glass", soft=False)
lap.ball(.0014, Q(0, .2335, .0048), "led", seg=6)

pot = r.part("pen_pot", (4.76, DESK, 5.955), lm=.3, touch=dict(sounds=["tink_1", "tink_2"], volume=.25))
pot.lathe([(.032, 0), (.038, .003), (.041, .06), (.040, .112), (.0375, .1125), (.036, .108), (.036, .008), (0, .006)], (0, 0, 0), "glaze_blue", 28)
for a, lean, c, tall in ((20, 11, "brass_dull", .19), (110, 13, "keycap_blue", .175), (200, 10, "ink", .17), (275, 14, "velvet_red", .185), (330, 9, "keycap", .165)):
    q = place((0, .008, 0), (0, a, 0)) @ place((0, 0, -.012), (lean, 0, 0))
    pot.tube([q @ Vector((0, v * tall, 0)) for v in (0, .9, .93, 1)], [.0042, .0042, .003, .0008], c, seg=8)

# -- the chair -----------------------------------------------------------------------------------------
c = r.part("chair", (3.46, .004, 5.594), (0, 86, 0), solid=True, touch=dict(sounds=["creak_0", "creak_1", "squeak"], volume=.25))
for i in range(5):
    a = math.radians(72 * i + 14)
    q = place((0, 0, 0), (0, math.degrees(a), 0))
    arm = []
    for dist, wide, lo_, hi_ in ((.020, .050, .088, .150), (.10, .046, .088, .142), (.22, .036, .080, .118), (.315, .028, .074, .100), (.330, .016, .076, .096)):
        arm.append([q @ Vector((x * wide / 2, y_, dist)) for x, y_ in ((-1, lo_ + .008), (-.7, lo_), (.7, lo_), (1, lo_ + .008), (1, hi_ - .014), (.6, hi_), (-.6, hi_), (-1, hi_ - .014))])
    c.loft(arm, "plastic", soft=False)
    turn = math.degrees(a) + (38, 100, -20, 64, 150)[i]
    g = place(tuple(q @ Vector((0, 0, .310))), (0, turn, 0))
    c.cyl(.0065, .030, tuple(g @ Vector((0, .058, 0))), "steel", seg=12)
    axle = lambda x, y_, z: tuple(g @ Vector((x, y_, z - .018)))
    for s in (-1, 1):
        wheel = g @ place((s * .008, .034, -.018), (0, 0, -90 * s))
        loc, turned = wheel.to_translation(), wheel
        prof = [(.012, .0), (.031, 0), (.034, .003), (.034, .014), (.031, .018), (.016, .0195), (0, .0195)]
        c.loft([[turned @ Vector((rad * math.cos(t_), up, rad * math.sin(t_))) for t_ in (2 * math.pi * v / 22 for v in range(16))] if rad else [turned @ Vector((0, up, 0))] for rad, up in prof], "plastic_soft", soft=False)
    hood = [(axle(x, .034 + math.sin(t_) * .038, math.cos(t_) * .038)) for t_ in (math.radians(v) for v in range(5, 176, 17)) for x in (-.0285, .0285)]
    c.mesh(hood + [tuple(Vector(v) - Vector((0, .004, 0))) for v in hood], [(2 * v, 2 * v + 1, 2 * v + 3, 2 * v + 2) for v in range(10)] + [(22 + 2 * v + 2, 22 + 2 * v + 3, 22 + 2 * v + 1, 22 + 2 * v) for v in range(10)]
           + [(2 * v, 2 * v + 2, 24 + 2 * v, 22 + 2 * v) for v in range(10)] + [(2 * v + 1, 23 + 2 * v, 25 + 2 * v, 2 * v + 3) for v in range(10)] + [(0, 22, 23, 1), (20, 21, 43, 42)], "plastic")
c.lathe([(.040, .082), (.050, .088), (.050, .146), (.042, .156), (.032, .158), (.031, .330), (.028, .336)], (0, 0, 0), "plastic", 28)
c.cyl(.0175, .150, (0, .330, 0), "steel", seg=22)
c.box((.17, .045, .25), (0, .492, -.01), "plastic", bevel=.012, segments=2, taper=1.1)
c.loft([at_height(bar_ring(.50, .50, .10, 5), .512), at_height(bar_ring(.57, .56, .11, 5), .520), at_height(bar_ring(.58, .57, .11, 5), .532)], "plastic", soft=False)
for s, z, n_ in ((-1, .06, "plastic"), (1, .02, "plastic")):
    c.tube([(s * .07, .488, z), (s * .22, .486, z + .01), (s * .275, .482, z + .015)], .0048, "steel", seg=8)
    c.box((.055, .009, .024), (s * .295, .481, z + .017), n_, bevel=.004, segments=2, rot=(0, s * -5, 0))
pad(c, (.60, .098, .585), (0, .578, .005), "chair_cloth", crown=.42, cord="chair_cloth", corner=.36, n=36)
# The back: a shell and the padding on it, hollow for a spine, on one bent bar.
lean = lambda y_: -.245 - .055 * ((y_ - .84) / .4) - .040 * math.sin((y_ - .66) / .62 * math.pi) * -1 * (1 if y_ < .95 else .4) - .10 * max(0, y_ - .95) ** 1.3


def back(off, grow, thick_, mat):
    rings = []
    for i in range(13):
        v = i / 12
        y_ = .705 + .575 * v
        wide = (.43 + .10 * math.sin(math.pi * min(1, v * 1.15)) ** .8 - .04 * v) * (1 if 0 < i < 12 else .80) + grow
        tk = thick_ * (1 if 0 < i < 12 else .35)
        ring = []
        for x, z in rr(wide, tk, .5, 24):
            ring.append((x, y_ + (grow if i == 12 else -grow if i == 0 else 0), lean(y_) + off + z - .16 * (1 - (2 * x / wide) ** 2) * wide * .5 + .02))
        rings.append(ring)
    c.loft(rings, mat)


back(0, 0, .062, "chair_cloth")
back(-.034, .012, .026, "plastic")
c.sweep([(-.030, -.006), (.030, -.006), (.030, .006), (-.030, .006)], [(0, .478, -.09), (0, .474, -.24), (0, .492, -.335), (0, .56, -.372), (0, .70, -.366), (0, .92, -.352)], "steel", up=(0, .3, 1), smooth_path=True)
c.box((.10, .16, .022), (0, .93, -.350), "plastic", bevel=.006, segments=2)
for s in (-1, 1):
    c.sweep([(-.022, -.008), (.022, -.008), (.022, .008), (-.022, .008)], [(s * .18, .508, -.01), (s * .305, .508, -.01), (s * .345, .535, -.01), (s * .352, .60, -.01), (s * .352, .795, -.01)], "plastic", up=(0, .01, 1), smooth_path=True)
    c.box((.030, .10, .052), (s * .352, .70, -.01), "plastic", bevel=.008, segments=2)
    pad(c, (.082, .034, .275), (s * .352, .808, .02), "plastic_soft", crown=.3, corner=.45, n=28)
shawl = place((.02, 0, 0), (0, 0, 0))
drape(c, [(-.410, .70), (-.402, .90), (-.398, 1.12), (-.392, 1.27), (-.325, 1.325), (-.245, 1.312), (-.195, 1.24), (-.165, 1.10), (-.155, .96)], .47, "throw_cream", shawl, ripple=.010, waves=2.6, seed=2.2, nu=18, nv=32, flare=.10, fray="throw_cream", on=True)

# -- the bed ---------------------------------------------------------------------------------------------
# Everything but the headboard, which came with the building.
bed = r.part("bed", (1.655, 0, 6.80), solid=True, smooth_angle=62, touch=dict(sounds=["cloth_0", "cloth_1", "squeak"], volume=.3))
BW, BL = 1.11, 2.17
for x in (-.50, .50):
    for z in (-1.03, 0, 1.03):
        bed.lathe([(.017, 0), (.021, .003), (.030, .125), (.032, .15)], (x, 0, z), "walnut", 18)
bed.loft([at_height(bar_ring(BW - i, BL - i, .05, 5), y) for y, i in ((.142, .02), (.152, 0), (.40, 0), (.412, .02))], "ticking", soft=False)
for z in (-.95, .95):  # what a hand finds underneath
    bed.box((.9, .012, .06), (0, .139, z), "walnut", bevel=.002)
bed.loft([at_height(bar_ring(BW - i, BL - i, .07, 6), y) for y, i in ((.412, .03), (.424, .006), (.44, 0), (.70, 0), (.722, .010), (.732, .04))], "sheet_white", soft=False)
for y in (.432, .708):
    ring = at_height(bar_ring(BW + .004, BL + .004, .07, 6), y)
    bed.tube([*ring, ring[0]], .006, "sheet_white", seg=6, _smooth=True)
TOP, R = .775, .075


def hang(dd, along, seed, deep):
    """How far out and how far down a cloth is that goes dd over an edge."""
    a = min(dd / R, math.pi / 2)
    out, down = R * math.sin(a), R * (1 - math.cos(a))
    rest = max(0, dd - R * math.pi / 2)
    f_ = min(1, rest / deep)
    wave = math.sin(along * 8.3 + seed) + .6 * math.sin(along * 17.9 + seed * 2.1) + .5 * noise.noise(Vector((along * 5, seed, 0)))
    return out + f_ * (.030 + .024 * wave) + .008 * f_, down + rest * (1 - .05 * f_)


def cover(s, t_, half, foot, lift=0.0, seed=0.0, deep=.34):
    """The cloth's own (across, along) to where it lies. Past the corner it hangs in a cone."""
    dx, dz = max(0, abs(s) - half), max(0, foot - t_)
    x, z = max(-half, min(half, s)), max(foot, t_)
    far = math.hypot(dx, dz)
    soft_ = .016 * noise.noise(Vector((s * 2.1 + seed, t_ * 2.1, 3))) + .010 * noise.noise(Vector((s * 5 + seed, t_ * 4, 9)))
    puff_ = .026 * (abs(math.sin(math.pi * s / .30)) * abs(math.sin(math.pi * (t_ + .11) / .30))) ** .45  # sewn in squares
    lift += puff_
    y_ = TOP + lift + soft_ * (1 if far == 0 else max(0, 1 - far * 8)) + .018 * (1 - (s / (half + .1)) ** 2 if abs(s) < half else 0)
    if far == 0:
        return Vector((x, y_, z))
    ang = math.atan2(dz, dx)
    along = z + ang * .35 if dz < dx or dx > 0 else 1.7 + x
    if dx == 0:
        along = foot + math.pi / 2 * .35 + (half - abs(x)) * math.copysign(1, s if s else 1)
    out, down = hang(far, along, seed + (1.3 if s > 0 else 0), deep)
    out += .13 * math.sin(2 * ang) ** 2 * min(1, far / .35) + puff_ * min(1, far / .1)
    return Vector((x + math.copysign(math.cos(ang) * out, s) if dx else x, y_ - down, z - math.sin(ang) * out))


half = BW / 2 + .012 - R + .02
foot = -BL / 2 - .012 + R - .02
span, start, end = half + .47, foot - .47, .50
tu, tv = r.tiles("quilt")
bed.sheet(lambda u, v: tuple(cover((u - .5) * 2 * span, start + (end - start) * v, half, foot)), 42, 40, "quilt", thick=.014, uv_scale=(2 * span / tu, (end - start) / tv),
          uv_at=(-span / tu, (start + .11) / tv))


def turned(u, v):
    """The top of it folded back, so that its other side shows, and the roll where it folds."""
    s = (u - .5) * 2 * (span - .015)
    a = v * 3.2
    if v < .12:
        t_, up = .525 - .025 * (v / .12), -.012 + .030 * (v / .12)
    else:
        t_, up = .50 - .33 * (v - .12) / .88 + .015 * math.sin(s * 5), .026 + .006 * math.sin(s * 9 + v * 4)
    q = cover(s, t_, half, foot)
    side = max(0, abs(s) - half)
    if side:
        q.x += math.copysign(min(1, side / R) * (up + .012), s)
        q.y += up * max(0, 1 - side / R)
    else:
        q.y += up
    return tuple(q)


bed.sheet(lambda u, v: turned(1 - u, v), 40, 8, "sheet_white", thick=.012, uv_scale=(2 * span / .4, .36 / .4))
pillow(bed, (.86, .20, .50), (.01, .812, .755), "sheet_white", (-5, 2, 0), 1)
pillow(bed, (.82, .17, .48), (-.02, 1.030, .945), "pillow_grey", (-50, -3, 1), 4)
f.cushion(bed, (.27, 1.02, .66), .34, "velvet_blue", (-56, 14, 0), .42)

# -- the sofa --------------------------------------------------------------------------------------------
so = r.part("sofa", (2.827, 0, .625), solid=True, lm=0)
SW, SD = 2.65, 1.17
inner = SW / 2 - .27
for x in (-1.2, 1.2):
    for z in (-.46, .46):
        so.lathe([(.020, 0), (.024, .004), (.034, .06), (.036, .085)], (x, 0, z), "walnut", 20)
so.loft([at_height(bar_ring(SW - .10 - i, SD - .06 - i, .05, 4), y) for y, i in ((.070, .03), (.082, 0), (.28, 0), (.295, .03))], "sofa_sage", soft=False)
so.box((inner * 2 + .02, .175, .05), (0, .222, SD / 2 - .047), "sofa_sage", bevel=.018, segments=3)


def arm(side):
    """A roll arm: straight inside, rolled over to the outside, with a facing sewn on in front."""
    mid = side * (SW / 2 - .135)
    prof = [(-.120, .075), (-.128, .20), (-.128, .52), (-.122, .60), (-.095, .665), (-.045, .705), (.015, .717), (.075, .705), (.122, .668), (.146, .610), (.143, .552), (.128, .505), (.122, .44), (.122, .20), (.114, .075)]
    ring = lambda z, k=1.0: [(mid + side * x * k, .40 + (y - .40) * k, z) for x, y in prof]
    zs = ((-.585, .92), (-.575, .985), (-.55, 1), (0, 1), (.545, 1), (.572, .985), (.585, .93), (.588, .80))
    so.loft([ring(z, k) for z, k in zs], "sofa_sage")
    cord = ring(.576, .985)
    so.tube([*cord, cord[0]], .0068, "sofa_sage", seg=5, _smooth=True)


arm(-1)
arm(1)
prof = [(-.575, .075), (-.582, .20), (-.585, .80), (-.560, .885), (-.51, .922), (-.44, .918), (-.395, .87), (-.375, .74), (-.355, .40), (-.355, .075)]
so.loft([[(x, .45 + (y - .45) * k, -.47 + (z + .47) * k) for z, y in prof] for x, k in ((-inner - .02, .97), (-inner, 1), (0, 1), (inner, 1), (inner + .02, .97))], "sofa_sage")
for s in (-1, 1):
    x = s * inner / 2
    pad(so, (inner - .008, .215, .80), (x, .402, .165), "sofa_sage", (0, s * .4, 0), crown=.34, cord="sofa_sage", corner=.17, n=32)
    pad(so, (inner - .012, .235, .50), (x, .725, -.265), "sofa_sage", (78, s * .6, 0), crown=.50, cord="sofa_sage", corner=.20, n=32)
front = [(-.02, .522), (.12, .532), (.30, .528), (.46, .512), (.560, .478), (.590, .40), (.592, .28), (.594, .20)]
drape(so, front, .98, "throw_brown", place((-.53, 0, 0)), ripple=.012, waves=2.1, seed=.7, nu=18, nv=22, skew=.05, flare=.03, thick=.010, on=True)
drape(so, [(-.592, .62), (-.594, .84), (-.555, .945), (-.45, .982), (-.30, .985), (-.190, .945), (-.125, .86), (-.085, .74), (-.055, .625), (.01, .575), (.14, .562)], .80, "galaxy", place((-.60, 0, 0)), ripple=.011, waves=1.7, seed=3.1, nu=18, nv=36, thick=.008, skew=-.06, on=True)
drape(so, [(-.592, .70), (-.594, .84), (-.555, .945), (-.45, .982), (-.30, .985), (-.190, .945), (-.125, .84), (-.085, .72), (-.045, .60), (.04, .545), (.20, .542), (.40, .528), (.545, .492), (.588, .41), (.594, .29), (.602, .19)], .78,
      "bunnies", place((.60, 0, 0), (0, 2, 0)), ripple=.012, waves=1.8, seed=5.3, nu=14, nv=34, thick=.008, skew=.08, flare=.04, on=True, flip=True)

f.cushion(so, (-.86, .755, .08), .42, "velvet_blue", (64, 22, 4), .40)
f.cushion(so, (.74, .692, .030), .36, "throw_cream", (62, -16, -6), .42)

# -- the bean bag ----------------------------------------------------------------------------------------
bb = r.part("bean_bag", (4.43, 0, 2.71), solid=True, lm=0)
GORES, N = 6, 42


def bean(a, v):
    """a round it, v from the floor under it to the crown. Sat in, so hollow on top and higher behind."""
    t_ = math.pi * v
    rad = .405 * max(0, math.sin(t_)) ** .62
    top_ = max(0, min(1, (v - .42) / .4))
    top_ = top_ * top_ * (3 - 2 * top_)
    y_ = .245 * (1 - math.cos(t_)) - .10 * top_ * math.exp(-(rad / .21) ** 2) + .16 * top_ * math.sin(a + .2) * rad / .4
    seam = 1 - .040 * (1 - abs(math.sin(a * GORES / 2)) ** .5) * math.sin(t_)
    lump = 1 + .05 * noise.noise(Vector((math.cos(a) * 1.6, y_ * 5, math.sin(a) * 1.6 + 4)))
    rad *= seam * lump * (1 + .07 * max(0, .6 - v))
    return (math.sin(a) * rad, max(0, y_ - .006), math.cos(a) * rad)


levels = [.03, .08, .15, .22, .30, .38, .46, .54, .62, .70, .77, .83, .88, .92, .95, .975, .99]
bb.loft([[(0, 0, 0)], *[[bean(2 * math.pi * i / N, v) for i in range(N)] for v in levels], [bean(0, 1)]], "bean_cloth")
for g in range(GORES):
    a = 2 * math.pi * g / GORES
    bb.tube([bean(a, v) for v in levels[1:-1]], .0055, "bean_cloth", seg=6, _smooth=True)
bb.lathe([(.050, -.004), (.050, .004), (.044, .008), (.02, .010), (0, .010)], bean(0, 1), "bean_cloth", 24)

# -- by the television: a box of keepsakes ---------------------------------------------------------------
kb = r.part("keepsakes", (2.300, 0, 3.835), (0, 2, 0), solid=True, touch=dict(sounds=["wood_0", "rustle_0"], volume=.25))
kb.box((.520, .245, .330), (0, .1225, 0), "paper", bevel=.005)
kb.box((.523, .070, .333), (0, .165, 0), "mosaic", bevel=.004)
kb.loft([at_height(bar_ring(.540 - i, .350 - i, .010, 3), y) for y, i in ((.225, .002), (.228, 0), (.300, 0), (.306, .008))], "mosaic", soft=False)
for s in (-1, 1):
    for z in (-.05, .05):
        kb.lathe([(.011, 0), (.010, .003), (.006, .003)], (s * .2605, .150, z), "brass_dull", 16, (0, 0, -90 * s))
    kb.curve([(s * .262, .150, -.05), (s * .272, .135, -.046), (s * .276, .108, -.02), (s * .276, .108, .02), (s * .272, .135, .046), (s * .262, .150, .05)], .0055, "board_wood", seg=8)
bk = place((.02, .306, -.01), (0, 14, 0))
for y, w, l, h, col in ((0, .24, .17, .030, "keycap_blue"), (.030, .215, .150, .024, "velvet_red")):
    at = tuple(bk @ Vector((0, y + h / 2, 0)))
    kb.box((w - .008, h - .006, l - .008), at, "paper", (0, 14 + y * 300, 0), bevel=.001)
    for s in (-1, 1):
        kb.box((w, .0032, l), (at[0], at[1] + s * (h / 2 - .0016), at[2]), col, (0, 14 + y * 300, 0), bevel=.001)
    spine = bk @ place((0, y + h / 2, 0), (0, y * 300, 0)) @ Vector((-w / 2 + .001, 0, 0))
    kb.box((.004, h, l), tuple(spine), col, (0, 14 + y * 300, 0), bevel=.0015)

# -- odds and ends ---------------------------------------------------------------------------------------
fl = r.part("shelf_flowers", (4.12, 1.753, 3.66), touch=dict(sounds=["rustle_0", "glass_0"], volume=.2, burst="petals"))
fl.lathe([(.024, .001), (.026, 0), (.036, .006), (.043, .030), (.038, .060), (.020, .085), (.018, .100), (.023, .110), (.020, .1105), (.015, .100), (.012, .085), (0, .060)], (0, 0, 0), "glaze_blue", 28)
for a, lean_, tall, col in ((25, 17, .27, "#7f9fe0"), (150, 24, .235, "#a9c2f0"), (265, 20, .255, "#5f7fcf")):
    q = place((0, .06, 0), (0, a, 0))
    tip = q @ Vector((0, tall - .06, math.sin(math.radians(lean_)) * tall))
    fl.curve([(0, .062, 0), tuple(q @ Vector((0, .06, .010))), tuple(q @ Vector((0, (tall - .06) * .6, math.sin(math.radians(lean_)) * tall * .45))), tuple(tip)], .0022, "leaf_dark", seg=6, steps=4)
    face = place(tuple(tip), (0, a, 0)) @ place((0, 0, 0), (42, 0, 0))
    for ring_, (count, long_, up) in enumerate(((14, .044, .0), (10, .032, .005))):
        for i in range(count):
            t_ = 2 * math.pi * (i + .5 * ring_) / count
            c_, s_ = math.cos(t_), math.sin(t_)
            pts = [(0, 0), (.0048, long_ * .5), (.0044, long_ * .85), (0, long_), (-.0044, long_ * .85), (-.0048, long_ * .5)]
            vs = [face @ Vector((x * c_ + z * s_, up + .006 * (z / long_) ** 2 + (.0012 if j in (0, 3) else 0), -x * s_ + z * c_)) for j, (x, z) in enumerate(pts)]
            under_ = [v - face.to_3x3() @ Vector((0, .0009, 0)) for v in vs]
            fl.mesh(vs + under_, [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)], "paint", closed=False, colour=col)
    fl.ball(.0085, tuple(face @ Vector((0, .004, 0))), "brass_dull", (1, .6, 1), seg=12)

bin_ = r.part("waste_paper", (2.68, .273, 7.97), loose=True, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.3))
for x, y, z, s in ((-.045, .040, -.05, .050), (.050, .036, .01, .046), (-.03, .034, .07, .042), (.01, .090, .0, .044)):
    bin_.rock(s, (x, y, z), "paper", (1, .85, 1), rough=.55, detail=2, smooth=False)

na = r.part("napkin", (-2.09, DESK, 2.88), (0, 24, 0), lm=.3)
for i, s in enumerate((.150, .149, .147)):
    na.box((s, .0022, s * .55), (0, .0012 + i * .0023, i * .001), "sheet_white", bevel=.0008)

# -- the kitchen -----------------------------------------------------------------------------------------
TOPS = 1.097
sk = r.part("sink", (0, .0022, 0), touch=dict(sounds=["metal_0", "metal_1"], volume=.2))
for x0_, x1_ in ((-2.575, -2.0955), (-2.0945, -1.588)):
    cx, w_, cz, d_ = (x0_ + x1_) / 2, x1_ - x0_, .315, .575
    B = lambda i, y, c=.012: at_height(bar_ring(w_ - i, d_ - i, c, 6, cx, cz), y)
    sk.loft([[(cx, .8355, cz)], B(.20, .8345, .06), B(.10, .846, .07), B(.074, .90, .06), B(.056, TOPS - .020, .050), B(.050, TOPS - .002, .046), B(.004, TOPS - .001), B(0, TOPS + .0015), B(.004, TOPS + .0045), B(.050, TOPS + .005, .040), B(.064, TOPS + .001, .046),
             B(.080, TOPS - .014, .052), B(.086, .90, .056), B(.108, .860, .066), B(.19, .849, .06), B(.36, .847, .06), [(cx, .8455, cz)]], "steel")
    sk.lathe([(.044, 0), (.046, .0025), (.040, .003), (.030, -.0005), (0, -.001)], (cx, .8489, cz), "steel", 28)
    for i in range(6):
        a = 2 * math.pi * i / 6
        sk.cyl(.0045, .0012, (cx + math.cos(a) * .018, .8483, cz + math.sin(a) * .018), "ink", seg=10)
    sk.cyl(.0045, .0012, (cx, .8480, cz), "ink", seg=10)
sk.box((.034, .0055, .573), (-2.095, TOPS + .0032, .315), "steel", bevel=.0025, segments=2)
tap = r.part("tap", (-2.095, TOPS + .0056, .052), (0, 0, 0), touch=dict(sounds=["splash_0", "drip_0"], volume=.25, burst="drops", at_local=[-.10, .22, .20], size=[.12, .4, .2]))
tap.lathe([(.036, 0), (.037, .004), (.031, .009), (.0225, .014), (.021, .070), (.0185, .080), (.0145, .084)], (0, 0, 0), "steel", 30)
S_, C_ = math.sin(math.radians(-33)), math.cos(math.radians(-33))
bow = [(0, .078), (0, .22), (0, .325), (.030, .405), (.100, .440), (.170, .405), (.198, .33), (.200, .27)]
tap.curve([(z * S_, y, z * C_) for z, y in bow], .0125, "steel", seg=14, steps=6)
tap.cyl(.0150, .040, (.200 * S_, .232, .200 * C_), "steel", seg=22, bevel=.002)
tap.cyl(.0105, .001, (.200 * S_, .2315, .200 * C_), "ink", seg=18)
tap.cyl(.0135, .030, (.016, .045, 0), "steel", rot=(0, 0, -90), seg=18, bevel=.002)
tap.tube([(.040, .045, 0), (.052, .058, .004), (.082, .100, .014)], [.0062, .0062, .0045], "steel", seg=12, ends="round")

ra = r.part("dish_rack", (-1.275, TOPS, .265), touch=dict(sounds=["plate_0", "plate_1", "tink_0"], volume=.25))
RW, RD = .50, .40
ra.loft([at_height(bar_ring(RW + .03 - i, RD + .03 - i, .03, 5), y) for y, i in ((0, .012), (.003, 0), (.016, 0), (.017, .008), (.008, .016))], "plastic_soft", soft=False)
WIRE = dict(mat="steel", seg=5)
for y, g_ in ((.036, .012), (.125, 0)):
    ring = at_height(bar_ring(RW - g_, RD - g_, .035, 5), y)
    ra.tube([*ring, ring[0]], .0034, _smooth=True, **WIRE)
for sx in (-1, 1):
    for sz in (-1, 1):
        ra.tube([(sx * (RW / 2 - .045), .010, sz * (RD / 2 - .006)), (sx * (RW / 2 - .045), .125, sz * RD / 2)], .0034, **WIRE)
for i in range(13):
    x = -RW / 2 + .025 + i * (RW - .05) / 12
    ra.tube([(x, .124, -RD / 2), (x, .036, -RD / 2 + .008), (x, .036, RD / 2 - .008), (x, .124, RD / 2)], .0021, "steel", seg=5)
for z in (-.125, -.055):
    ra.tube([(-RW / 2 + .02, .0385, z), (RW / 2 - .02, .0385, z)], .0023, "steel", seg=5)
for i in range(9):  # the hoops that plates lean on
    x = -.215 + i * .034
    ra.curve([(x, .037, -.125), (x, .125, -.115), (x, .142, -.09), (x, .125, -.065), (x, .037, -.055)], .0021, "steel", seg=5, steps=4)
plate_ = [(.056, .0025), (.058, 0), (.062, 0), (.066, .003), (.104, .0145), (.112, .0185), (.1115, .0205), (.108, .0210), (.070, .0105), (.060, .0075), (0, .007)]
for i, col in ((0, "white"), (1, "glaze_blue"), (2, "white"), (4, "glaze_blue")):
    ra.lathe(plate_, (-.200 + i * .034, .1455, -.09), col, 28, (0, 0, 80))
for x, z, col, a in ((.165, -.10, "glaze_blue", 30), (.170, .02, "white", 200)):  # cups upside down
    q = place((x, .134, z), (180, a, 0))
    ra.lathe([(.030, .003), (.031, 0), (.036, .001), (.041, .012), (.0445, .090), (.0438, .094), (.041, .093), (.038, .015), (.03, .009), (0, .008)], (x, .134, z), col, 26, (180, a, 0))
    ra.curve([tuple(q @ Vector((0, y, .040 + out))) for y, out in ((.074, 0), (.078, .018), (.064, .032), (.040, .030), (.024, .016), (.020, -.001))], .0055, col, seg=8, steps=3)
ra.lathe([(.034, .040), (.036, .0385), (.038, .042), (.040, .128), (.0375, .128), (.035, .044)], (.185, 0, .130), "steel", 26)
ra.cyl(.0355, .002, (.185, .041, .130), "steel", seg=26)
for i, (a, lean_) in enumerate(((10, 9), (80, 12), (150, 8), (220, 13), (300, 10))):
    q = place((.185, .043, .130), (0, a, 0)) @ place((0, 0, -.018), (lean_, 0, 0))
    V = lambda x, y, z: q @ Vector((x, y, z))
    ra.tube([V(0, 0, 0), V(0, .10, 0), V(0, .135, 0)], [.0035, .0025, .0022], "steel", seg=6)
    if i % 2:  # spoons
        ra.loft([[V(x * w_, .135 + y_, z_) for x, z_ in ((-1, .0014), (0, -.0028 * deep_), (1, .0014), (0, .0004 - .0018 * deep_))] for y_, w_, deep_ in ((0, .003, .1), (.012, .011, 1.6), (.028, .0145, 2.2), (.044, .010, 1.4), (.052, .003, .2))], "steel")
    else:  # forks
        ra.loft([[V(x * w_, .130 + y_, z_) for x, z_ in ((-1, -.001), (1, -.001), (1, .001), (-1, .001))] for y_, w_ in ((0, .003), (.012, .010), (.028, .0115))], "steel", soft=False)
        for n_ in range(4):
            ra.tube([V(-.0095 + n_ * .0063, .155, 0), V(-.0095 + n_ * .0063, .192, .003)], [.0017, .0009], "steel", seg=5)

# A board with the end of a loaf on it, and a bowl of fruit.
br = r.part("washing_up", (-2.735, TOPS, .085), lm=.4, smooth_angle=50, touch=dict(sounds=["rustle_0", "tink_0"], volume=.2))
br.loft([at_height(bar_ring(.150 - i, .100 - i, .022, 5), y) for y, i in ((.0, .02), (.002, .014), (.012, 0), (.0145, .002), (.013, .008), (.006, .020))], "white", soft=False)
br.box((.088, .020, .056), (-.012, .018, 0), "lemon_peel", bevel=.004, segments=2, rot=(0, 8, 0))
br.box((.088, .007, .056), (-.012, .0315, 0), "leaf_dark", bevel=.002, rot=(0, 8, 0))
bt = place((.052, .012, .015), (0, 0, 0)) @ place((0, 0, 0), (-14, 0, 8))
br.tube([bt @ Vector((0, y, 0)) for y in (.050, .075, .15, .212, .218)], [.0065, .0075, .0062, .0075, .004], "board_wood", seg=12, ends="round", _smooth=True)
br.tube([bt @ Vector((0, y, 0)) for y in (.022, .030, .046, .054)], [.019, .021, .021, .012], "board_wood", seg=20)
br.tube([bt @ Vector((0, y, 0)) for y in (.002, .024)], [.0225, .0175], "paper", seg=20)
bo = r.part("bread", (-3.155, TOPS, .225), (0, -14, 0), touch=dict(sounds=["wood_0", "wood_1"], volume=.25))
bo.prism(bar_ring(.250, .360, .035, 6), .020, (0, 0, 0), "board_wood", bevel=.004)
bo.lathe([(.0165, 0), (.014, .0012), (.012, .0006)], (0, .0198, .148), "desk_wood", 20, caps=False)
loafs = [(0, .020), (.040, .021), (.058, .034), (.056, .058), (.066, .078), (.060, .105), (.036, .122), (0, .127)]
section = [*loafs, *[(-x, y) for x, y in loafs[-2:0:-1]]]
bo.loft([[(x * k_, .020 + (y - .020) * k_, z) for x, y in section] for z, k_ in ((-.155, .35), (-.150, .72), (-.135, .92), (-.11, 1), (-.02, 1.0), (.012, .985))], "crust")
bo.plate([(x * .95, .020 + (y - .020) * .955) for x, y in section], .0022, (0, 0, .0115), "crumb")
for i, z in enumerate((.050, .078)):
    q = place((0, .020, z), (72 + 7 * i, 0, 0))
    bo.loft([[tuple(q @ Vector((x * k_, (y - .020) * k_ - .055, zz))) for x, y in section] for zz, k_ in ((-.007, .96), (-.006, 1), (.006, 1), (.007, .96))], "crust", soft=False)
    bo.plate([(x * .93, (y - .020) * .94 - .052) for x, y in section], .0162, (0, .020, z), "crumb", (72 + 7 * i, 0, 0), offset=-.0081)
kn = place((.098, .0205, -.02), (0, 6, 0))
bo.prism([tuple((kn @ Vector((x, 0, z)))[k_] for k_ in (0, 2)) for x, z in ((-.012, -.13), (.004, -.14), (.013, -.10), (.013, .055), (-.012, .055))], .0018, (0, .0205, 0), "steel", bevel=.0006)
bo.loft([[tuple(kn @ Vector((x * w_, .006 + y * h_, z))) for x, y in ((-1, -.6), (0, -1), (1, -.6), (1, .6), (0, 1), (-1, .6))] for z, w_, h_ in ((.052, .011, .006), (.060, .0125, .0072), (.110, .0115, .007), (.150, .013, .0074), (.158, .009, .005))], "walnut")

fb = r.part("fruit_bowl", (-3.505, TOPS, .545), lm=.5, touch=dict(sounds=["wood_0", "wood_1"], volume=.3))
fb.lathe([(.055, .002), (.058, 0), (.068, 0), (.070, .010), (.110, .030), (.150, .068), (.160, .094), (.157, .098), (.151, .096), (.140, .070), (.104, .040), (.060, .024), (0, .021)], (0, 0, 0), "board_wood", 40)
r.mat("orange_peel", "#e08a2a", tex="plaster", tile=.12, gloss=.35)
r.mat("apple_skin", "#a83a2c", gloss=.6)


def citrus(p, at, s, mat, rot=(0, 0, 0), long_=1.0, nub=.0):
    prof = [(0, -.97), (.30, -.93), (.62, -.77), (.88, -.45), (1, 0), (.90, .43), (.64, .76), (.30, .93), (.07 + nub, .95 + nub), (0, .925 + nub * 1.5)]
    p.lathe([(a * s, b * s * long_) for a, b in prof], at, mat, 24, rot)
    p.lathe([(s * .07, 0), (s * .05, s * .04), (0, s * .045)], tuple(place(at, rot) @ Vector((0, s * long_ * (.915 + nub * 1.5), 0))), "leaf_dark", 8, rot)


for x, y, z, s, col, rot, l_, nub in ((-.065, .083, -.040, .047, "orange_peel", (20, 0, 15), .97, 0), (.040, .086, -.075, .046, "orange_peel", (-30, 40, 20), .97, 0), (-.030, .081, .062, .046, "orange_peel", (12, 0, -28), .97, 0),
                                      (.090, .078, .020, .036, "lemon_peel", (80, 60, 0), 1.25, .06), (.052, .082, .086, .036, "lemon_peel", (75, 150, 0), 1.25, .06), (.004, .133, -.010, .046, "orange_peel", (8, 0, 20), .97, 0)):
    citrus(fb, (x, y, z), s, col, rot, l_, nub)
ap = r.part("apple", (-3.505 + .072, TOPS + .148, .545 + .030), (0, 0, 0), smooth_angle=70, edible=dict(returns=30, name="Apple"))
ap.lathe([(0, -.030), (.010, -.036), (.022, -.037), (.034, -.026), (.042, -.006), (.043, .012), (.036, .028), (.022, .034), (.008, .029), (0, .022)], (0, 0, 0), "apple_skin", 26, (0, 0, -16), wobble=.05)
ap.curve([(.005, .020, 0), (.010, .036, .001), (.017, .046, .003)], .0017, "walnut", seg=6, steps=3)

cm = r.part("coffee_maker", (-3.565, TOPS, 2.565), (0, 90, 0), solid=True, touch=dict(sounds=["click", "hiss"], volume=.3))
B = lambda w_, d_, y, z=0.0, c_=.03: at_height(bar_ring(w_, d_, c_, 5, 0, z), y)
cm.loft([B(.222, .292, 0), B(.230, .300, .004), B(.230, .300, .036), B(.222, .292, .042)], "plastic", soft=False)
cm.lathe([(.082, 0), (.084, .003), (.080, .0045), (0, .0045)], (0, .0415, .045), "off_glass", 36)
cm.loft([B(.222, .110, .040, -.092, .025), B(.222, .112, .30, -.091, .025)], "plastic", soft=False)
cm.loft([B(.226, .270, .298, -.012), B(.232, .278, .306, -.011), B(.232, .278, .385, -.011), B(.222, .268, .396, -.011), B(.12, .16, .400, -.011)], "plastic", soft=False)
cm.lathe([(.036, 0), (.054, .008), (.082, .058), (.086, .078)], (0, .226, .045), "plastic_soft", 36)
cm.box((.150, .003, .020), (0, .4005, .085), "plastic_soft", bevel=.001)
cm.lathe([(.055, .002), (.062, 0), (.074, .008), (.081, .045), (.078, .085), (.060, .118), (.052, .128), (.053, .138), (.050, .138), (.0495, .128), (.0575, .117), (.0755, .084), (.0785, .045), (.071, .010), (0, .006)], (0, .046, .045), "smoke_glass", 30)
cm.lathe([(.060, .0075), (.0705, .0115), (.0778, .045), (.0765, .070), (0, .070)], (0, .046, .045), "coffee", 30)
cm.lathe([(.055, .130), (.056, .134), (.055, .146), (.035, .152), (0, .153)], (0, .046, .045), "plastic", 32)
cm.lathe([(.054, .121), (.0575, .1215), (.0565, .131), (.053, .1315)], (0, .046, .045), "plastic", 32, caps=False)
cm.sweep([(-.010, -.005), (.010, -.005), (.010, .005), (-.010, .005)], [(0, .176, .100), (0, .180, .140), (0, .160, .153), (0, .110, .150), (0, .084, .136)], "plastic", up=(1, 0, 0), smooth_path=True)
cm.box((.030, .016, .004), (-.070, .021, .1505), "ink", bevel=.001)
cm.box((.012, .012, .005), (-.076, .021, .1520), "led", bevel=.001, rot=(8, 0, 0))
for i in range(4):  # how full it is
    cm.box((.006 + .004 * (i % 2), .0014, .0005), (.082, .155 + i * .03, -.0351), "white", bevel=0)
cm.box((.018, .150, .001), (.094, .20, -.0349), "smoke_glass", bevel=0)

pt = r.part("paper_towels", (-3.330, TOPS, 2.885), (0, 0, 0), lm=.5, smooth_angle=55, touch=dict(sounds=["rustle_0", "rustle_1"], volume=.3))
pt.lathe([(.088, 0), (.090, .003), (.089, .012), (.080, .016), (.014, .018), (.0085, .030), (.0085, .350), (.013, .353), (.0165, .366), (.013, .379), (0, .384)], (0, 0, 0), "board_wood", 36)
pt.lathe([(.024, .018), (.071, .018), (.0725, .020), (.0725, .328), (.071, .330), (.024, .330)], (0, 0, 0), "paper", 44, caps=False)
pt.lathe([(.024, .330), (.0205, .330), (.0205, .018), (.024, .018)], (0, 0, 0), "board_wood", 24, caps=False)
a0 = math.radians(70)
loose_end = [(math.cos(a0 - t_ * .55) * (.0733 + .0015 * t_), math.sin(a0 - t_ * .55) * (.0733 + .0015 * t_)) for t_ in (0, .25, .5, .75, 1)]
dx_, dz_ = math.sin(a0 - .55), -math.cos(a0 - .55)
loose_end += [(loose_end[-1][0] + dx_ * s, loose_end[-1][1] + dz_ * s + .10 * s * s * 8) for s in (.008, .016, .024, .032)]
pt.sheet(lambda u, v: (lambda i, k_: (loose_end[i][0] * (1 - k_) + loose_end[min(i + 1, 8)][0] * k_, .021 + .305 * v, loose_end[i][1] * (1 - k_) + loose_end[min(i + 1, 8)][1] * k_))(int(u * 8), u * 8 - int(u * 8)), 8, 6, "paper", thick=.0012)
jars = r.part("canisters", (0, TOPS, 0), lm=.5, smooth_angle=50, touch=dict(sounds=["glass_0", "glass_1"], volume=.25))
for x, z, h_, r_, col in ((-3.655, 2.835, .175, .058, "glaze_blue"), (-3.520, 2.905, .130, .050, "white")):
    jars.lathe([(r_ * .86, .002), (r_ * .88, 0), (r_ * .96, .003), (r_, .012), (r_, h_ - .010), (r_ * .97, h_ - .003), (r_ * .90, h_)], (x, 0, z), col, 28)
    jars.lathe([(r_ * .90, 0), (r_ * 1.03, .001), (r_ * 1.04, .006), (r_ * 1.03, .020), (r_ * .98, .024), (r_ * .25, .026), (r_ * .16, .032), (r_ * .22, .040), (r_ * .20, .050), (0, .054)], (x, h_, z), "board_wood", 28)

st = r.part("burners", (0, .0016, 0), touch=dict(sounds=["metal_2", "tink_0"], volume=.2))
for x, z, rad in ((-3.543, 1.692, .150), (-3.543, 2.119, .120), (-3.193, 2.119, .150), (-3.193, 1.693, .120)):
    st.lathe([(rad - .002, .0), (rad, .0035), (rad - .006, .0065), (rad - .014, .005), (rad - .024, .0012), (.040, .0012), (.030, .0004), (0, .0004)], (x, TOPS, z), "steel", 32, caps=False)
    turns = 4 if rad > .13 else 3.25
    pts = []
    a, end_ = 0.0, 2 * math.pi * turns
    while True:  # shorter steps where it bends tighter, none longer than shows
        q_ = .022 + (rad - .048) * a / end_
        pts.append((x + math.cos(a) * q_, TOPS + .0145, z + math.sin(a) * q_))
        if a >= end_:
            break
        a = min(end_, a + min(.42, .0235 / q_ + .06))
    out = [(x + math.cos(a + g_) * (rad - .026 + e_), TOPS + y_, z + math.sin(a + g_) * (rad - .026 + e_)) for g_, e_, y_ in ((.10, .004, .0135), (.20, .012, .0095))]
    st.tube([*pts, *out], .0072, "ink", seg=6, _smooth=True)
    for i in range(3):
        b = 2 * math.pi * i / 3 + .5
        st.box((rad - .020, .006, .004), (x + math.cos(b) * (rad - .02) / 2, TOPS + .0048, z + math.sin(b) * (rad - .02) / 2), "steel", (0, -math.degrees(b), 0), bevel=.001)

ot = r.part("oven_towel", (-2.881, 0, 1.76), (0, 90, 0), touch=dict(sounds=["cloth_0", "cloth_1"], volume=.25))
stripes = lambda co: "#f3efe4" if abs(co.y - .70) < .012 or abs(co.y - .665) < .006 or abs(co.y - .735) < .006 else "#4a78ac"
hook = [(-.021, .73), (-.022, .86), (-.0185, .945), (-.012, .9585), (0, .9635), (.012, .9585), (.0185, .945), (.024, .86), (.030, .60)]
drape(ot, hook, .42, "white", place((.02, 0, 0)), thick=.003, ripple=.003, waves=1.7, seed=1.4, nu=16, nv=30, colour=stripes)

# -- the bathroom ----------------------------------------------------------------------------------------
tp = r.part("paper_roll", (-2.833, .731, 5.693), touch=dict(sounds=["rustle_0", "rustle_1"], volume=.25))
tp.lathe([(.021, -.056), (.062, -.056), (.0635, -.0545), (.0635, .0545), (.062, .056), (.021, .056)], (0, 0, 0), "paper", 40, (90, 0, 0), caps=False)
tp.lathe([(.021, .056), (.0195, .056), (.0195, -.056), (.021, -.056)], (0, 0, 0), "board_wood", 24, (90, 0, 0), caps=False)
tail = [(-.0640, .012), (-.0652, -.02), (-.0655, -.06), (-.0640, -.105), (-.0620, -.150)]
tp.sheet(lambda u, v: (lambda i, k_: (tail[i][0] * (1 - k_) + tail[min(i + 1, 4)][0] * k_, tail[i][1] * (1 - k_) + tail[min(i + 1, 4)][1] * k_, .0535 - .107 * u))(int(v * 4), v * 4 - int(v * 4)), 4, 4, "paper", thick=.001)

tb = r.part("bath", (-2.9045, 0, 7.8785), solid=True, touch=dict(sounds=["splash_0", "drip_1"], volume=.15))
TW, TD = 1.763, .913
E = lambda w_, d_, y, c_, x=0.0: at_height(bar_ring(w_, d_, c_, 7, x), y)
tb.loft([E(TW - .02, TD - .02, .0, .02), E(TW, TD, .008, .02), E(TW, TD, .500, .02), E(TW - .004, TD - .004, .518, .022), E(TW - .020, TD - .020, .5295, .03), E(TW - .120, TD - .130, .531, .10), E(TW - .150, TD - .160, .522, .13),
         E(TW - .172, TD - .182, .495, .15), E(TW - .230, TD - .230, .30, .16, -.012), E(TW - .330, TD - .300, .155, .15, -.030), E(TW - .45, TD - .40, .105, .12, -.045), E(TW - .8, TD - .6, .096, .10, -.06), [(-.25, .092, 0)]], "porcelain")
for zz, i in ((0, 0), (.012, .05)):  # the long side is pressed in two steps
    ring = [(x, y + .27, -TD / 2 - .001) for x, y in bar_ring(TW - .18 - i * 2, .34 - i * 2, .03, 5)]
    tb.tube([*ring, ring[0]], .0055, "porcelain", seg=8, _smooth=True)
tb.lathe([(.040, .0), (.042, .002), (.036, .0035), (.026, .0015), (0, .001)], (-.555, .0985, .0065), "steel", 28)
for i in range(6):
    tb.cyl(.004, .001, (-.555 + math.cos(i * 1.047) * .015, .0995, .0065 + math.sin(i * 1.047) * .015), "ink", seg=8)
tb.lathe([(.040, 0), (.041, .004), (.036, .010), (.020, .012), (0, .012)], (-.7875, .425, .0065), "steel", 28, (0, 0, -82))
tb.cyl(.0035, .002, (-.776, .426, .0065), "ink", seg=8, rot=(0, 0, -82))

# -- the garden door ---------------------------------------------------------------------------------------
# Shut: the garden is for looking at. It fills the hole that was left in the wall.
gd = r.part("garden_door", (4.985, 0, 6.9735), (0, -90, 0), solid=True, touch=dict(sounds=["door_close", "wood_1"], volume=.35, text="Door"))
DW, DH = 1.100, 2.425
for s in (-1, 1):
    gd.box((.150, DH - .010, .048), (s * (DW / 2 - .075), .012 + (DH - .012) / 2, 0), "frame", bevel=.005)
for y, h_ in ((.012 + .125, .25), (.960, .150), (DH - .080, .160)):
    gd.box((DW - .298, h_, .046), (0, y, 0), "frame", bevel=.004)
gd.box((DW - .29, .66, .018), (0, .57, 0), "frame", bevel=0)
for z in (-1, 1):  # the panel is raised in the middle
    gd.loft([[(x, y + .573, z * zz) for x, y in bar_ring(DW - .33 - i, .59 - i, .004, 2)] for zz, i in ((.004, 0), (.013, .004), (.017, .06), (.018, .07))], "frame", soft=False)
gy0, gy1 = 1.035, DH - .160
gd.box((DW - .29, gy1 - gy0 + .02, .006), (0, (gy0 + gy1) / 2, 0), "glass_clear", bevel=0)
gw = DW - .300
gd.box((.026, gy1 - gy0, .034), (0, (gy0 + gy1) / 2, 0), "frame", bevel=.005)
for i in (1, 2):
    gd.box((gw, .026, .033), (0, gy0 + (gy1 - gy0) * i / 3, 0), "frame", bevel=.005)
for z in (-1, 1):  # beads round the glass
    for s in (-1, 1):
        gd.box((.014, gy1 - gy0, .012), (s * (gw / 2 - .006), (gy0 + gy1) / 2, z * .013), "frame", bevel=.004)
        gd.box((gw, .014, .012), (0, (gy0 + gy1) / 2 + s * ((gy1 - gy0) / 2 - .006), z * .013), "frame", bevel=.004)
for x_ in (-1, 1):  # what it shuts against
    gd.box((.024, DH + .006, .022), (x_ * .5445, (DH + .006) / 2 + .004, -.0355), "frame", bevel=.003)
gd.box((1.112, .026, .022), (0, DH - .003, -.0355), "frame", bevel=.003)
for y in (.28, 1.22, 2.18):
    gd.cyl(.0085, .115, (DW / 2 + .0015, y - .057, .0275), "brass_dull", seg=14, bevel=.002)
for z in (1, -1):
    hx, hy = -DW / 2 + .070, 1.10
    gd.lathe([(.036, 0), (.037, .004), (.033, .009), (.014, .011), (.0125, .040), (.014, .044)], (hx, hy, z * .0238), "brass_dull", 28, (90 * z, 0, 0))
    gd.tube([(hx, hy, z * .062), (hx + .030, hy, z * .066), (hx + .080, hy, z * .068), (hx + .125, hy - .004, z * .066)], [.0105, .0100, .0090, .0080], "brass_dull", seg=14, ends="round", _smooth=True)
    gd.lathe([(.028, 0), (.029, .003), (.025, .010), (.010, .012), (0, .012)], (hx, hy + .16, z * .0238), "brass_dull", 26, (90 * z, 0, 0))
gd.box((.006, .030, .016), (-DW / 2 + .070, 1.26, .042), "brass_dull", bevel=.002)
gd.box((1.112, .014, .176), (0, .005, -.026), "alloy", bevel=.004)
for z in (-.075, -.05, .045):
    gd.box((1.110, .004, .006), (0, .0135, z), "alloy", bevel=.0015)

# What stands outside: a bush under the bedroom window, and a pot by the door.
flora.foliage(r, "garden_leaf", sway=.05)
gn = r.part("garden", (5.86, -.125, 5.55), loose=True)
for x, z, s_, n_ in ((0, 0, .52, 60), (-.02, -.50, .42, 38), (.10, .48, .40, 34)):
    flora.puff(gn, (x, s_ * .95, z), s_, "garden_leaf", count=n_, colour="#3f7a3a", tip="#9cc45e", size=.30, stem=(x * .6, 0, z * .6))
gp = r.part("garden_pot", (6.35, -.030, 7.98), loose=True)
flora.pot(gp, (0, 0, 0), .22, .40, "glaze_blue", saucer="glaze_blue")
flora.palm(gp, (0, .36, 0), .80, "garden_leaf")

# Doors that are shut say so.
for name, at, size in (("closet", (-2.065, 1.2, 4.03), [1.4, 2.3, .12]), ("cupboard", (-.526, 1.2, 4.10), [.88, 2.3, .12]), ("wardrobe", (-.15, 1.2, 7.50), [1.75, 2.3, .14])):
    r.spot("touch", at, name=name, sounds=["wood_0", "wood_1", "creak_0"], volume=.25, size=size)

# The television is a screen like any other: whatever is on is on here too.
r.part("television", (2.72, 1.627, 3.9275), (0, 180, 0), loose=True, lm=0, screen=dict(light=dict(colour="#b9a0c8", power=2.2, reach=6, bulb=.4, at=[0, 0, .5]))).card(1.468, .806, (0, 0, 0), "screen")
r.spot("controls", (2.72, 1.02, 3.90), (0, 0, 0), width=.95)

lamp = r.part("floor_lamp", (3.65, 0, 8.01), solid=True, lamp=dict(bulb="shade", light=dict(colour="#ffc987", power=4.5, reach=4.5, at=[0, 1.6, 0], bulb=.18)))
f.standing_lamp(lamp, (0, 0, 0), 1.7, .2, "shade", "ink")
lamp.curve([(-.02, .010, .135), (-.03, .0045, .165), (.03, .0045, .20), (.02, .0045, .245), (-.10, .0045, .265), (-.19, .05, .284), (-.215, .28, .279), (-.2195, .445, .270), (-.2195, .470, .272)], .0036, "ink", seg=7, steps=7)
lamp.box((.030, .038, .026), (-.2195, .472, .279), "ink", bevel=.005)

# Something on the table that is not washing up.
f.plate(r.part("plate", (-1.62, DESK, 2.42)), (0, 0, 0), .115, "white", "brass_dull")
for i, (x, z) in enumerate(((-1.659, 2.399), (-1.598, 2.462), (-1.586, 2.379), (-1.618, 2.417))):
    c = r.part("biscuit", (x, DESK + .0072 + (.0150 if i == 3 else 0), z), (3 if i == 3 else 0, i * 70, 0), edible=dict(returns=25, name="Biscuit"))
    c.lathe([(.024, 0), (.031, .002), (.0335, .006), (.0325, .010), (.026, .0135), (.013, .0150), (0, .0152)], (0, 0, 0), "biscuit", 26, wobble=.07)
    for k in range(8):
        a = k * 2.4 + i
        far = .026 * ((k + .6) / 8) ** .5
        c.rock(.0046, (math.cos(a) * far, .0145 - .0022 * (far / .024) ** 3, math.sin(a) * far), "chip", (1, .7, 1), rough=.35, detail=1)
mg = r.part("tea", (-1.14, DESK, 2.66), edible=dict(drink=True, stages=["tea_gone"], returns=30, name="Tea"))
f.mug(mg, (0, 0, 0), "glaze_blue", .102, .046, drink="tea", yaw=40)
f.mug(r.part("tea_gone", (-1.14, DESK, 2.66), loose=True), (0, 0, 0), "glaze_blue", .102, .046, yaw=40)
r.spot("bits", (-1.14, 1.02, 2.66), of="steam", size=[.04, .02, .04], rate=1.6)

# Things that answer.
r.spot("sender", (-3.33, .98, 1.75), tags=["Hot"], radius=.16)
r.spot("sender", (-3.33, .98, 2.12), tags=["Hot"], radius=.16)
r.spot("touch", (-3.24, 1.0, 3.02), sounds=["door_open", "door_close"], volume=.3, size=[.12, 1.8, .7], text="Fridge")
r.spot("sender", (-3.5, 1.5, 3.48), tags=["Cold", "Freezer"], radius=.35)
r.spot("sound", (-3.4, .5, 3.48), clip="loop_hum", volume=.10, reach=4, near=.7, pitch=.8)
r.spot("touch", (2.83, .52, .70), sounds=["cloth_0", "cloth_1"], volume=.25, size=[2.2, .25, .8])
r.spot("touch", (4.34, 2.11, 7.97), sounds=["squeak", "cloth_0"], volume=.35, size=[.79, .67, .46])
r.spot("touch", (-3.25, .62, 5.64), sounds=["splash_1", "splash_2"], volume=.3, size=[.5, .5, .6], burst="drops")
r.spot("touch", (4.39, 1.5, 3.72), sounds=["book_0", "book_1", "wood_0"], volume=.3, size=[1.0, 1.6, .6])
r.spot("mirror", (-1.99, 1.76, 5.19), (0, 0, 0), name="bath_mirror", size=[.70, 1.12])

for x in (2.25, 3.35):
    r.spot("seat", (x, .49, .80), (0, 0, 0), name="couch")
r.spot("seat", (1.65, .80, 6.6), (0, 90, 0), name="bed", lie=True)
r.spot("seat", (3.46, .58, 5.594), (0, 86, 0), name="office_chair")
r.spot("seat", (4.43, .40, 2.71), (0, -90, 0), name="bean_bag", lie=True)
for x, z, y in ((-1.14, 2.95, 180), (-2.33, 2.53, 90), (-.40, 2.53, -90), (-1.52, 1.83, 0)):
    r.spot("seat", (x, .49, z), (0, y, 0), name="dining_chair")

# Late morning, from the garden side.
for x, z, w in ((5.02, 5.68, 1.04), (5.02, 2.18, 2.13)):
    r.light((x - .06, 1.70, z), "#dfeaff", 5.5, 9, "area", rot=(0, -90, 0), size=(w, 1.78))
    r.light((x + 6.6, 8.1, z + 3.8), "#ffe9c8", 34, 22, "spot", rot=(39.8, -120, 0), angle=20, bulb=.05)
for x in (1.30, 3.11):
    r.light((x, 1.70, -.09), "#dfeaff", 5, 9, "area", rot=(0, 0, 0), size=(1.06, 1.78))
r.light((3.0, 2.5, 5.0), "#ffe9cf", 1.5, 6, bulb=.3)
r.light((4.85, 1.65, 6.97), "#dfeaff", 3.5, 7, "area", rot=(0, -90, 0), size=(.80, 1.2))
r.light((.30, 3.02, 1.98), "#ffe6c0", 2.4, 7, bulb=.2)
r.light((-.66, 3.02, 6.92), "#ffe6c0", 2.2, 6, bulb=.2)
r.light((-2.23, 2.95, 2.01), "#fff1d8", 2.4, 7, bulb=.25)
r.light((-2.3, 2.5, 6.6), "#fff1d8", 2.2, 5, bulb=.25)

r.spot("bunny", (4.43, .56, 2.71), (0, -100, 0))
r.spot("bunny", (1.45, .812, 6.25), (0, 60, 0))
r.spot("bunny", (4.20, .90, 6.18), (0, -70, 0))
f.home_mat(r, (0, .004, 1.24), 0, "velvet_blue", "brass_dull")
r.spawn((0, .03, 1.24), 0)
r.spot("bits", (1.5, 1.6, 3), of="motes", size=[6, 2.4, 6], rate=5)
r.spot("probe", (1.6, 1.7, 1.9), size=[7.2, 3.3, 4.1], centre=[0, 0, 0])
r.spot("probe", (2.8, 1.7, 6.2), size=[4.6, 3.3, 4.6], centre=[0, 0, 0])
r.spot("probe", (-2.4, 1.7, 2.2), size=[3.2, 3.3, 4.6], centre=[0, 0, 0])
r.air(ambient="#8d8a80", bounds=((.55, 1.65, 4.1), (9.2, 3.5, 8.8)))

# On the landing: what was delivered.
b = r.part("parcels", (-1.32, 0, -.50), porch=True, solid=True, touch=dict(sounds=["rustle_0", "wood_0"], volume=.25))
r.mat("card_box", "#b98d5a", tex="plaster", tile=.7, gloss=.08)
r.mat("tape", "#d9c08c", gloss=.6)
for w, h, l, y, a, dx, label in ((.42, .28, .34, 0, 8, 0, 1), (.30, .20, .26, .28, -17, .02, 0), (.20, .12, .2, .48, 25, -.03, 1)):
    q = place((dx, y, 0), (0, a, 0))
    X = lambda x, y_, z: tuple(q @ Vector((x, y_, z)))
    b.box((w, h, l), X(0, h / 2, 0), "card_box", (0, a, 0), bevel=.004, segments=2)
    b.box((w - .012, .0012, .0022), X(0, h + .0002, 0), "ink", (0, a, 0), bevel=0)  # where the flaps meet
    b.box((w + .0016, .0012, .048), X(0, h + .0006, 0), "tape", (0, a, 0), bevel=0)
    for s in (-1, 1):
        b.box((.0012, .062, .048), X(s * (w / 2 + .0003), h - .0302, 0), "tape", (0, a, 0), bevel=0)
    if label:
        b.box((.090 if h > .2 else .06, .0012, .055 if h > .2 else .04), X(-w * .24, h + .0004, l * .29), "white", (0, a + 3, 0), bevel=0)
        for i in range(7):
            b.box((.0022 + .0014 * (i * 3 % 4), .0012, .014), X(-w * .24 - .018 + i * .0062, h + .0009, l * .29 + .010), "ink", (0, a + 3, 0), bevel=0)
r.save()
