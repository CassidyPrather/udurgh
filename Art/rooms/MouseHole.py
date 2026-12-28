"""Between two walls, for Fratal. Nobody is made small: everything in here is made ten times larger than it is.

A centimetre of floor is a millimetre of house, so a lath is 25 cm wide, a stud 38, a matchbox half a metre, and the
bulbs of the fairy lights are as big as your head. What a mouse has furnished it with is whatever people lose.
There is no door. The holes at the foot of the walls lead to others in other rooms; furniture.mouse_hole makes those.

What can be seen out of each hole, Textures/out_*.jpg, is a picture of the room it goes to from just there:
scripts/room.sh <Id> --as-is --look --view, with the eye 16 cm off the floor."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import furniture as f
import numpy as np
from kit import REPO, Room, mix, place, through
from mathutils import Matrix, Vector, noise
from shell import along

r = Room("MouseHole", seed=406, tidy=True)
# Nobody walks in: RoomTools makes it no way out, and WorldTools pairs its holes with the ones elsewhere.
r.rig["doorless"] = True
rng = r.random
K = 10
mm = K / 1000                       # a millimetre of the house

# -- what it is made of -------------------------------------------------------------------------------
r.mat("sawn", "#dcb78c", tex="sawn", tile=3.4, gloss=.12, relief=.9)            # studs, rough from the saw
r.mat("sawn_board", "#bb9672", tex="sawn", tile=4.2, gloss=.14, relief=.7)       # what lies along
r.mat("lath", "#dcbb93", tex="sawn", tile=2.6, gloss=.1, relief=1)
r.mat("key_plaster", "#ddd3bf", tex="plaster", tile=2.2, gloss=.06, relief=1.2)
r.mat("gap_dark", "#191410", gloss=.05)
r.mat("copper_pipe", "#c08058", metal=.85, gloss=.5)
r.mat("flex", "#23262a", gloss=.3)
r.mat("cord_green", "#2f5a3c", gloss=.35)
r.mat("wool", "#ffffff", tex="knit", tile=.20, gloss=.04, wrap=.8, relief=.9)      # stitches as wide as a thumb
r.mat("thread", "#ffffff", tex="wound", tile=.13, gloss=.3, wrap=.4, relief=.8)
r.mat("card_", "#ffffff", tex="skim", tile=1.6, gloss=.16, relief=.25)
r.mat("striker", "#4a2c24", tex="sand", tile=.5, gloss=.1)
r.mat("matchwood", "#efd3a4", tex="sawn", tile=1.6, gloss=.2, relief=.25)
r.mat("tin", "#ffffff", gloss=.72)
r.mat("bakelite", "#ffffff", gloss=.8)
r.mat("nickel", "#c9ccd0", metal=1, gloss=.68)
r.mat("satin", "#ffffff", tex="cloth", tile=.5, gloss=.35, wrap=.5, relief=.3)
r.mat("hide", "#ffffff", tex="skim", tile=.8, gloss=.35, relief=.9)
r.mat("oat", "#cf9a55", tex="sand", tile=.35, gloss=.1, wrap=.3, relief=.8)
r.mat("popped", "#fff3d6", gloss=.12, wrap=.8)
r.mat("fluff", "#ffffff", tex="fuzz", tile=.55, gloss=.02, wrap=1, relief=.7)
r.mat("checks", "#ffffff", tex="checks", tile=.36, gloss=.1, wrap=.6, relief=False)
r.mat("bean", "#4a2c1b", gloss=.45)
r.mat("wick_wax", "#ffffff", gloss=.4, wrap=.7)
r.mat("ruled", "#e8c68e", tex="sawn", tile=2.2, gloss=.35, relief=.15)
r.mat("lens", shader="Glass", colour="#dfeaf0", alpha=.10, gloss=.95)

GLOWS = {"fairy_warm": "#ffbe72", "fairy_amber": "#ff8f34", "fairy_rose": "#ff6d7c", "fairy_sea": "#4fd6ae", "fairy_blue": "#5f9dff"}
folder = REPO / "Assets/Udurgh/Rooms/MouseHole/Textures"


def painted(name, w, h, paint):
    """A picture of the room's own, painted the first time it is wanted. paint(u, v) gives grey, 0 to 1."""
    if (folder / (name + ".png")).exists():
        return
    folder.mkdir(parents=True, exist_ok=True)
    v, u = np.mgrid[0:h, 0:w]
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = np.clip(paint((u + .5) / w, (v + .5) / h), 0, 1)[..., None]
    image = bpy.data.images.new(name, w, h)
    image.pixels.foreach_set(a.ravel())
    image.filepath_raw, image.file_format = str(folder / (name + ".png")), "PNG"
    image.save()


def cloths():
    """What the wood, the wool, the thread and the handkerchief are drawn with. Every one of them repeats."""
    dice = np.random.default_rng(406)

    def cloud(n, power, low=1, high=9999, stretch=(1, 1)):
        fx, fy = np.meshgrid(np.fft.fftfreq(n, 1 / n) * stretch[0], np.fft.fftfreq(n, 1 / n) * stretch[1])
        far = np.maximum(np.hypot(fx, fy), 1)
        out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((n, n))) * far ** -power * (far >= low) * (far <= high)))
        return (out - out.mean()) / out.std()

    def keep(name, *bands):
        h, w = bands[0].shape
        flat = np.ones((h, w, 4), np.float32)
        for i, band in enumerate(bands):
            flat[..., i] = np.clip(band, 0, 1)
        im = bpy.data.images.new(name, w, h)
        im.pixels.foreach_set(flat.ravel())
        im.filepath_raw, im.file_format = str(folder / name), "JPEG"
        im.save()

    def bumps(height, k):
        dx, dy = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k, (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * k
        n = np.dstack([dx, dy, np.ones_like(dx)])
        n = n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
        return n[..., 0], n[..., 1], n[..., 2]

    # Pine, off a saw that wanted sharpening: rings along, tooth marks across, a few knots.
    n = 1024
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    phase = y * 46 + 2.6 * cloud(n, 2.4, 1, 14, (5, 1)) + .16 * cloud(n, 1.2, 8, 200, (9, 1))
    dark = np.zeros((n, n))
    for cx, cy, big in ((.21, .17, .017), (.64, .38, .011), (.86, .71, .020), (.37, .80, .009), (.08, .55, .008)):
        ax, ay = np.abs(x - cx), np.abs(y - cy)
        d = np.hypot(np.minimum(ax, 1 - ax) / 1.5, np.minimum(ay, 1 - ay)) / big
        phase += 3.4 * np.exp(-(d / 2.3) ** 2)
        dark = np.maximum(dark, np.clip(1.25 - d, 0, 1) ** .6)
    rings = (.5 + .5 * np.sin(2 * np.pi * phase)) ** 2.2
    fine = cloud(n, .5, 24, 9999, (16, 1))
    teeth = np.sin(2 * np.pi * (x * 58 + y * 3 + .22 * cloud(n, 2, 1, 6))) * np.clip(.35 + .5 * cloud(n, 1.8, 1, 9), 0, 1)
    tone = .90 - .13 * rings + .030 * fine + .035 * cloud(n, 1.8, 1, 20) - .50 * dark + .012 * teeth
    keep("sawn_c.jpg", tone, tone * (.955 - .04 * rings), tone * (.88 - .08 * rings - .08 * dark))
    keep("sawn_n.jpg", *bumps(-rings * 1.0 + fine * .32 + teeth * 1.1 - dark * 1.5, .16))

    # Stocking stitch: every stitch is a V that stands on the one below.
    n = 256
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * 4
    high = np.zeros((n, n))
    for down in (-1, 0, 1):
        for s in (-1, 1):
            u, v = (x % 1) - .5, (y % 1) - down
            a, b = np.array((s * .06, -.10)), np.array((s * .33, 1.02))
            t = np.clip(((u - a[0]) * (b - a)[0] + (v - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
            d = np.hypot(u - a[0] - t * (b - a)[0], v - a[1] - t * (b - a)[1])
            high = np.maximum(high, np.sqrt(np.clip(1 - (d / .205) ** 2, 0, 1)) * (.72 + .28 * np.sin(np.pi * np.clip(t, 0, 1))))
    hairs = cloud(n, .4, 10)
    keep("knit_c.jpg", *(.46 + .50 * high + .025 * hairs,) * 3)
    keep("knit_n.jpg", *bumps(high * 6 + hairs * .12, .34))

    # Fluff: short strokes that all but agree which way they lie.
    n = 512
    high = np.zeros((n, n))
    for k in range(5):
        high = np.maximum(high, cloud(n, .1, 24, 150, (1, .28)) * .5 + .36 * cloud(n, 2.2, 1, 5))
    high = (high - high.mean()) / high.std()
    keep("fuzz_c.jpg", *(.88 + .06 * high,) * 3)
    keep("fuzz_n.jpg", *bumps(high, .40))

    n = 128
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    high = np.abs(np.sin(np.pi * y * 16))
    keep("wound_c.jpg", *(.70 + .28 * high,) * 3)
    keep("wound_n.jpg", *bumps(high * 1.2, .5))

    n = 256
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    a, b = np.floor(x * 8) % 2, np.floor(y * 8) % 2
    weave = 1 + .025 * cloud(n, .3, 20)
    keep("checks_c.jpg", *((1 - (a + b) * k) * weave for k in (.30, .22, .13)))


if not (folder / "checks_c.jpg").exists():
    folder.mkdir(parents=True, exist_ok=True)
    cloths()
# Painted glass with a filament behind it: brightest where that is, and least at the neck.
painted("bulb_glow_x", 16, 128, lambda u, v: .38 + .62 * np.exp(-((v - .42) / .27) ** 2))
for name, glow in GLOWS.items():
    r.mat(name, mix(glow, "#ffffff", .25), glow=glow, glowtex="bulb_glow_x", power=1.0, gloss=.82, dims=True)
OUT = {"kitchen": .7, "hall": .62, "pictures": .9, "dinner": .9}
for name, power in OUT.items():
    r.mat("out_" + name, "#000000", glow="#ffffff", glowtex="out_" + name, power=power, gloss=0)

# -- where things are -----------------------------------------------------------------------------------
L = 16.2
plan = [(1.32, .05), (1.52, L - .12), (-1.50, L + .10), (-1.30, -.06)]
RIGHT, FAR, LEFT, NEAR = range(4)
wall = lambda i: (plan[i], plan[(i + 1) % 4])
xl = lambda z: -1.30 - .20 * z / L
xr = lambda z: 1.32 + .20 * z / L
SKIRT = 1.45                         # the back of a skirting board
LATH, GAP = 25 * mm, 7 * mm
SEE = .10                            # how far the face of a lath is from the wall it hides
STUD_W, STUD_D = 38 * mm, 80 * mm
STUDS = {LEFT: (2.3, 6.35, 10.4, 14.45), RIGHT: (4.3, 8.35, 12.4)}
TOP = 5.6


def on(i, s, y=0, out=0.0):
    """A place on wall i, s metres along it and out from it, and the yaw that faces the room there."""
    x, z, yaw = along(*wall(i), s, out)
    return (x, y, z), yaw


def at_z(i, z):
    """How far along a long wall a z is."""
    a, b = wall(i)
    return (z - a[1]) / (b[1] - a[1]) * math.dist(a, b)


HOLES = {"kitchen": (NEAR, math.dist(*wall(NEAR)) / 2), "hall": (RIGHT, at_z(RIGHT, 6.9)), "pictures": (FAR, math.dist(*wall(FAR)) / 2), "dinner": (LEFT, at_z(LEFT, 13.2))}

# -- floor and ceiling ------------------------------------------------------------------------------------
p = r.part("floor")
edges_ = (-1.98, -.62, .50, 2.02)
for i, (x0, x1) in enumerate(zip(edges_, edges_[1:])):
    z = -.5
    for z1 in ((7.4, L + .5), (4.6, 11.9, L + .5), (9.3, L + .5))[i]:
        p.box((x1 - x0 - .035, .30, z1 - z - .03), ((x0 + x1) / 2, -.15 - .004 * rng.random(), (z + z1) / 2), "sawn_board", (rng.uniform(-.03, .03), 0, rng.uniform(-.12, .12)), bevel=.018, spin_uv=1, colour=mix("#ffffff", "#c9b49c", rng.random()))
        # The nails that hold it, a good thumb across.
        for x in (x0 + .16, x1 - .16):
            for zz in (z + .16, z1 - .16):
                if -.2 < zz < L + .2 and abs(x) < 1.35:
                    p.cyl(.030, .012, (x, -.007, zz), "iron", seg=12, bevel=.004)
        z = z1
p.box((3.7, .1, L + 1.2), (0, -.36, L / 2), "gap_dark", bevel=0)
r.collider((4.2, .3, L + 1.6), (0, -.152, L / 2))
lid = r.part("ceiling")             # fire blocking: short timbers nailed across, never two at one height
for z0, z1, y, a in ((-.6, 4.3, 5.02, .7), (4.3, 8.35, 4.78, -.9), (8.35, 12.4, 5.10, .6), (12.4, L + .7, 4.86, -.5)):
    lid.box((4.1, .62, z1 - z0 + .02), (0, y + .31, (z0 + z1) / 2), "sawn_board", (0, 0, a), bevel=.02, spin_uv=1, colour="#b9a48c")

# -- the walls, from behind ----------------------------------------------------------------------------------
p = r.part("walls")
for i in range(4):
    a, b = wall(i)
    n = math.dist(a, b)
    q, yaw = on(i, n / 2, (SKIRT - .05 + 6) / 2, -.16)
    p.box((n + .9, 6 - SKIRT + .05, .32), q, "key_plaster", (0, yaw, 0), bevel=0)
    r.collider((n + .6, 6, .3), on(i, n / 2, 2.5, -.02)[0], (0, yaw, 0))

skirting = grounds = laths = keys = studs = p
tint = lambda: mix("#e6d0b0", "#a98a66", rng.random())
for i in range(4):
    n = math.dist(*wall(i))
    mine = [s for w, s in HOLES.values() if w == i][0]
    # The board: a length with the hole in it, and whatever that leaves on either side.
    half = 1.05 if n > 5 else n / 2 + .12
    if n > 5:
        cuts = [(-.15, mine - half), (mine + half, n + .15)]
        for s0, s1 in cuts:
            q, yaw = on(i, (s0 + s1) / 2, (SKIRT - .02) / 2, .02)
            skirting.box((s1 - s0 - .012, SKIRT + .02, .32), (q[0], q[1] - .01, q[2]), "sawn_board", (0, yaw, 0), bevel=.012, colour="#d6c3ab")
    # What the plasterer worked down to.
    q, yaw = on(i, n / 2, SKIRT + .085, .06)
    grounds.box((n + .2, .19, .24), q, "sawn_board", (0, yaw, rng.uniform(-.15, .15)), bevel=.012, colour="#e2cfae")
    y, row = SKIRT + .21 + LATH / 2, 0
    marks = [0, *(at_z(i, z) for z in STUDS.get(i, ())), n]
    marks = sorted(marks)
    while y < TOP:
        joints = marks if row // 5 % 2 == 0 or len(marks) < 4 else [marks[0], *marks[1:-1:2], marks[-1]]
        dy = {}
        for s0, s1 in zip(joints, joints[1:]):
            tilt = rng.uniform(-.35, .35) if s1 - s0 < 5 else rng.uniform(-.12, .12)
            q, yaw = on(i, (s0 + s1) / 2, y + rng.uniform(-.008, .008), SEE - 3 * mm)
            laths.box((s1 - s0 - .02, LATH * rng.uniform(.93, 1.02), 6 * mm), q, "lath", (0, yaw, tilt), bevel=.007, colour=tint(), uv_all=None)
        # What came through between this one and the next, and hung there until it set.
        steps = max(4, round(n / .20))
        off = Vector((i * 31.7, row * 5.3, 0))

        def key(s, v, y=y + LATH / 2 + GAP / 2, off=off, i=i):
            a = noise.noise(Vector((s * 1.1, 0, 0)) + off) * .45 + noise.noise(Vector((s * 3.3, 9, 0)) + off) * .75
            a = max(.02, .075 + a * .11)
            d = max(0, .55 + noise.noise(Vector((s * 2.2, 4, 0)) + off) * 1.3) * a
            k = v
            out, up = ((SEE - .05, GAP * .62), (SEE + a * .55, GAP * .55 + a * .10), (SEE + a, -a * .18), (SEE + a * .92, -a * .55 - d * .8), (SEE + a * .42, -a * .85 - d * 1.15), (SEE - .035, -a * .6 - d))[k]
            (x, yy, z), _ = on(i, s, y + up, out)
            return x, yy, z
        keys.loft([[key(n * s / steps, k) for k in range(6)] for s in range(steps + 1)], "key_plaster", colour=mix("#ffffff", "#d8cab2", rng.random()))
        y += LATH + GAP
        row += 1

for i, zs in STUDS.items():
    for z in zs:
        q, yaw = on(i, at_z(i, z), 2.7, SEE + STUD_D / 2)
        lean = (rng.uniform(-.4, .4), yaw + rng.uniform(-1.5, 1.5), rng.uniform(-.5, .5))
        studs.box((STUD_W, 5.6, STUD_D), q, "sawn", lean, bevel=.022, segments=2, spin_uv=1, colour=mix("#ffffff", "#cdb698", rng.random()))
        r.collider((STUD_W, 5.6, STUD_D), q, lean)
# A post in each corner, where the walls meet.
for i, (x, z) in enumerate(plan):
    sx, sz = (1 if x > 0 else -1), (1 if z > 5 else -1)
    studs.box((.52, 5.7, .52), (x - sx * .02, 2.7, z - sz * .02), "sawn", (0, sx * sz * 4, 0), bevel=.022, spin_uv=1, colour="#d9c4a4")

# -- the ways out --------------------------------------------------------------------------------------------
for way, (i, s) in HOLES.items():
    q, yaw = on(i, s)
    n = math.dist(*wall(i))
    p = r.part("way_" + way, q, (0, yaw, 0), hole=dict(way=way, yaw=yaw, out=1.12, handle=.4))
    # Two boards with it in the middle: the end walls are no longer than that.
    wide = 2.1 if n > 5 else n + .2
    hole, P = f.gnawed_board(p, (0, 0, 0), 0, (wide, SKIRT, .18), "sawn_board", "matchwood", k=K, back=.34, through=True)
    # Past it, a bit of the floor out there, and the rest of the world, which is a picture.
    p.sheet(lambda u, v: P((u - .5) * 3.4, .006, -.30 - 1.35 * v), 1, 1, "card_", colour={"kitchen": "#a5673a", "hall": "#cdb78f", "pictures": "#7c4336", "dinner": "#20251f"}[way])
    R = 1.55
    p.sheet(lambda u, v: P(math.sin(math.radians(68 - 136 * u)) * R * 1.12, 1.70 * v - .09, -.34 - math.cos(math.radians(68 - 136 * u)) * R * .85), 10, 1, "out_" + way, uv_scale=(1, .72), uv_at=(0, .14))
    p.mesh([P(-1.7, 1.55, -.34), P(1.7, 1.55, -.34), P(1.7, 1.55, -1.9), P(-1.7, 1.55, -1.9)], [(0, 1, 2, 3)], "gap_dark", closed=False)
    x, y, z = place(q, (0, yaw, 0)) @ Vector((0, .75, -.7))
    r.light((x, y, z), {"kitchen": "#ffd9a6", "hall": "#ffe6c8", "pictures": "#ffb3a2", "dinner": "#ffcf94"}[way], .9, 3.0, bulb=.2)

# -- what gives way: glass with a web in it, what the frame keeps of it, and splinters -----------------------------------

r.mat("crack_line", "#eef5f6", gloss=.35, twosided=True)


def euler(m):
    if abs(m[1][2]) > .99999:
        return -90 * math.copysign(1, m[1][2]), math.degrees(math.atan2(-m[2][0], m[0][0])), 0
    return (math.degrees(math.asin(max(-1, min(1, -m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


def clipped(poly, outline):
    """What of a flat shape lies within an outline that has no dents. Both go anticlockwise."""
    for a, b in zip(outline, outline[1:] + outline[:1]):
        side = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        kept = []
        for q, w_ in zip(poly, poly[1:] + poly[:1]):
            u, v = side(q), side(w_)
            if u >= 0:
                kept.append(q)
            if u * v < 0:
                kept.append((q[0] + (w_[0] - q[0]) * u / (u - v), q[1] + (w_[1] - q[1]) * u / (u - v)))
        poly = kept
    return poly if len(poly) > 2 else []


def flat_shapes(p, shapes, mat, z=0, both=True, **kw):
    """Flat shapes of (x, y), seen from +z, and from behind too unless nobody can get there."""
    points, faces = [], []
    for s in shapes:
        for way in (1, -1) if both else (1,):
            n = len(points)
            points += [(x, y, z - (way < 0) * .0006) for x, y in s]
            faces.append([n + i for i in range(len(s))][::way])
    if faces:
        p.mesh(points, faces, mat, closed=False, **kw)


def streak(a, b, wa, wb):
    d = math.dist(a, b) or 1
    x, y = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    return [(a[0] - x * wa, a[1] - y * wa), (b[0] - x * wb, b[1] - y * wb), (b[0] + x * wb, b[1] + y * wb), (a[0] + x * wa, a[1] + y * wa)]


def edges_(p, lines, lift):
    """Broken edges catch the light: thin and white, a little in front of the glass."""
    flat_shapes(p, [s for s in lines if s], "crack_line", lift, False)


def web(p, outline, mat, hit, own, hole=.03, spokes=8, wide=.0017, lift=.003, both=True, **kw):
    """A pane that has been hit once: a hole, cracks running out from it, and others from each of those to the next."""
    rows = [hole, hole * 2.9, hole * 7, 3 * max(math.dist(hit, q) for q in outline)]
    at = []
    for i in range(spokes):
        a = math.tau * (i + own.uniform(-.32, .32)) / spokes
        at.append([(hit[0] + math.cos(a) * q * k, hit[1] + math.sin(a) * q * k) for q, k in zip(rows, (own.uniform(.7, 1.3), own.uniform(.75, 1.25), own.uniform(.75, 1.25), 1))])
    cells, lines = [], []
    for A, B in zip(at, at[1:] + at[:1]):
        cells += [clipped([A[j], A[j + 1], B[j + 1], B[j]], outline) for j in range(3)]
        lines += [clipped(streak(A[j], A[j + 1], wide * (1, .8, .55)[j], wide * (.8, .55, .3)[j]), outline) for j in range(3)]
        lines += [clipped(streak(A[j], B[j], wide * (1.2, .7, .5)[j], wide * (1.2, .7, .5)[j]), outline) for j in range(2) if own.random() < (1, .8)[j]]
    flat_shapes(p, [c for c in cells if c], mat, 0, both, **kw)
    edges_(p, lines, lift)


def jagged(p, outline, mat, own, hit=None, spokes=8, lift=.003, both=True, **kw):
    """What the putty still has hold of when the rest is on the floor: daggers, all pointing to where it was hit."""
    if hit is None:
        k = own.uniform(.35, .65), own.uniform(.35, .65)
        hit = tuple(min(q[c] for q in outline) + k[c] * (max(q[c] for q in outline) - min(q[c] for q in outline)) for c in (0, 1))
    far = 3 * max(math.dist(hit, q) for q in outline)
    ways = [math.tau * (i + own.uniform(-.34, .34)) / spokes for i in range(spokes)]

    def to_edge(a):
        x, y = hit[0] + math.cos(a) * far, hit[1] + math.sin(a) * far
        return max(math.dist(hit, q) for q in clipped(streak(hit, (x, y), .0005, .0005), outline))
    teeth, lines = [], []
    for i, a in enumerate(ways):
        b = ways[(i + 1) % spokes] + (math.tau if i == spokes - 1 else 0)
        if own.random() < .14:
            continue
        c = a + (b - a) * own.uniform(.25, .75)
        q = [(hit[0] + math.cos(w_) * d, hit[1] + math.sin(w_) * d) for w_, d in (
            (a, to_edge(a) * own.uniform(.66, 1)), (a, far), (b, far), (b, to_edge(b) * own.uniform(.66, 1)), (c, to_edge(c) * own.choice((own.uniform(.28, .5), own.uniform(.5, .8), own.uniform(.7, .95)))))]
        teeth.append(clipped(q, outline))
        lines += [clipped(streak(q[u], q[v], .0014, .0008), outline) for u, v in ((3, 4), (4, 0))]
    flat_shapes(p, [s for s in teeth if s], mat, 0, both, **kw)
    edges_(p, lines, lift)


def slivers(p, at, spread, count, mat, own, size=.05, thick=.004, **kw):
    """Bits of it, lying where they fell. spread is how far, x and z."""
    for _ in range(count):
        s, a = size * own.uniform(.45, 1.2), own.uniform(0, 6)
        o = [(math.cos(a + t) * s * own.uniform(.5, 1), math.sin(a + t) * s * own.uniform(.35, .8)) for t in (0, 1.9, 3.9)]
        p.prism(o, thick, (at[0] + own.uniform(-1, 1) * spread[0], at[1] + .0005, at[2] + own.uniform(-1, 1) * spread[1]), mat, (own.uniform(0, 1.5), 0, own.uniform(0, 1.5)), **kw)


def glazing(name, m, lights, mat, hit, seed, both=True, spokes=8, hole=.03, keep=(), wide=.0017, **more):
    """A window as it is, as it is once something sharp has been through it, and as it is after that. m is where, +z the way
    it is looked at from; lights are its panes, as outlines; hit is where. It hands back the broken one, for bits on the sill."""
    own, at, rot = random.Random(seed), tuple(m.translation), euler(m)
    whole = r.part(name, at, rot, shatter=dict(of="glass", cracked=name + "_cracked", broken=name + "_broken", **more), turned=True, loose=True)
    cracked, broken = (r.part(name + tail, at, rot, turned=True, loose=True) for tail in ("_cracked", "_broken"))
    flat_shapes(whole, lights, mat, 0, both)
    for k, light in enumerate(lights):
        here = len(clipped([(hit[0] - .001, hit[1] - .001), (hit[0] + .001, hit[1] - .001), (hit[0], hit[1] + .001)], light)) > 2
        if here:
            web(cracked, light, mat, hit, own, hole, wide=wide, both=both)
        else:
            flat_shapes(cracked, [light], mat, 0, both)
        if k in keep:
            flat_shapes(broken, [light], mat, 0, both)
        else:
            jagged(broken, light, mat, own, hit if here else None, spokes, both=both)
    return whole, broken


# -- a few things made more than once --------------------------------------------------------------------------
def strip(p, rings, mat, **kw):
    """A skin through rings of points, not closed at either end. Rings that rise, going round from x to z, face outwards."""
    n = len(rings[0])
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    rows = [[b.verts.new(q) for q in ring] for ring in rings]
    tu, tv = r.tiles(mat)
    around = max(1, round(max(sum(math.dist(a, c) for a, c in zip(ring, ring[1:] + ring[:1])) for ring in rings) / tu))
    run = 0
    for lo, hi, one, two in zip(rows, rows[1:], rings, rings[1:]):
        step = sum(math.dist(a, c) for a, c in zip(one, two)) / n / tv
        for i in range(n):
            j = (i + 1) % n
            for l, w in zip(b.faces.new([lo[i], hi[i], hi[j], lo[j]]).loops, ((i, 0), (i, 1), (i + 1, 1), (i + 1, 0))):
                l[uv].uv = (w[0] / n * around, run + w[1] * step)
        run += step
    soft = kw.pop("soft", 60)
    p._take(b, mat, Matrix(), uv="keep", soft_to=soft, **kw)


def match(p, a, b, burnt=False):
    """Two millimetres square, and as long as from a to b, with its head at b."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    yaw, pitch = math.degrees(math.atan2(d.x, d.z)), -math.degrees(math.asin(max(-1, min(1, d.y))))
    p.box((.0235, .0235, (b - a).length), (a + b) / 2, "matchwood", (pitch, yaw, rng.uniform(0, 90)), bevel=.002, colour="#4a3a30" if burnt else mix("#ffffff", "#e9cfa0", rng.random()))
    p.ball(.021, b - d * .012, "card_", (1, 1, 1.75), 10, (pitch, yaw, 0), colour="#231c1a" if burnt else "#a83226")


def reel(p, at, thread, h=.42, rad=.165, top=True):
    """A cotton reel, standing."""
    x, y, z = at
    e = h * .13
    p.lathe([(rad * .90, 0), (rad, .010), (rad, e * .55), (rad * .72, e)], at, "matchwood", 28, uv="keep")
    p.lathe([(rad * .72, h - e), (rad, h - e * .55), (rad, h - .010), (rad * .90, h)], at, "matchwood", 28)
    # Thread, wound in rows that do not quite lie flat.
    prof = [(rad * .60, e * .9)]
    for i in range(8):
        prof.append((rad * (.87 + .022 * math.sin(i * 2.3) - .06 * abs(2 * i / 7 - 1) ** 4), e + (h - 2 * e) * i / 7))
    prof.append((rad * .60, h - e * .9))
    p.lathe(prof, at, "thread", 28, caps=False, colour=thread)
    if top:
        p.cyl(rad * .24, .004, (x, y + h - .001, z), "gap_dark", seg=16)


def button(p, at, rad, colour, rot=(0, 0, 0), thick=.036, sewn=None):
    """Four holes, and a rim."""
    m = place(at, rot)
    p.lathe([(rad * .82, 0), (rad * .97, thick * .22), (rad, thick * .55), (rad * .96, thick * .92), (rad * .88, thick), (rad * .78, thick * .86), (rad * .70, thick * .62), (0, thick * .56)], at, "bakelite", 32, rot, colour=colour)
    for a in range(4):
        q = m @ Vector((math.cos(a * math.pi / 2 + .785) * rad * .24, thick * .56, math.sin(a * math.pi / 2 + .785) * rad * .24))
        p.lathe([(rad * .125, -.004), (rad * .118, .0035), (rad * .085, .0036), (0, .0036)], q, "bakelite", 12, rot, colour=mix(colour, "#000000", .72))
    if sewn:
        for s in (-1, 1):
            q = [m @ Vector((x * rad * .24 * .72, thick * .56 + y, s * x * rad * .24 * .72)) for x, y in ((-1, .002), (-.5, .013), (.5, .013), (1, .002))]
            p.tube(q, .0075, "thread", 6, colour=sewn)


def matchbox(p, m, size, colour, out=0.0, sleeve=True, pull=None, mark="#f0e2c0"):
    """Lies with its long side along x and its tray coming out towards +x. m: where the middle of its underside is."""
    w, h, d = size
    t = .007
    e = m.to_euler("YXZ")
    rot = (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))
    P = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    if sleeve:
        for y in (t / 2, h - t / 2):
            p.box((w, t, d), P(0, y, 0), "card_", rot, bevel=.002, colour=colour)
        for z in (-1, 1):
            p.box((w, h - 2 * t - .001, t), P(0, h / 2, z * (d - t) / 2), "card_", rot, bevel=0, colour=colour)
            p.box((w - .02, h * .70, .002), P(0, h / 2, z * (d / 2 + .0012)), "striker", rot, bevel=0)
        # A sun coming up, which is what there is on every box of matches ever sold.
        s = min(w, d)
        disc = [(math.cos(a) * s * .24, math.sin(a) * s * .24) for a in (math.pi * k / 14 for k in range(15))]
        p.prism(disc, .0028, P(0, h - .0002, -s * .10), "card_", rot, colour=mark)
        for k in range(5):
            a = math.pi * (k + .5) / 5
            p.box((s * .032, .0028, s * .10), P(math.cos(a) * s * .335, h + .0012, -s * .10 + math.sin(a) * s * .335), "card_", (rot[0], rot[1] + 90 - math.degrees(a), rot[2]), bevel=0, colour=mark)
        p.box((w * .80, .0028, .018), P(0, h + .0012, -s * .15), "card_", rot, bevel=0, colour=mark)
    iw, ih, id_ = w - .012, h - 2 * t - .006, d - 2 * t - .006
    y0 = t + .003 if sleeve else 0
    c = "#d9cdb4"
    p.box((iw, t, id_), P(out, y0 + t / 2, 0), "card_", rot, bevel=0, colour=c)
    for z in (-1, 1):
        p.box((iw, ih - t - .001, t), P(out, y0 + t + (ih - t) / 2, z * (id_ - t) / 2), "card_", rot, bevel=0, colour=c)
    for x in (-1, 1):
        p.box((t, ih - t - .001, id_ - 2 * t - .001), P(out + x * (iw - t) / 2, y0 + t + (ih - t) / 2, 0), "card_", rot, bevel=0, colour=c)
    if pull:
        q = P(out + iw / 2 + .020, y0 + ih / 2, 0)
        p.ball(.024, q, "bakelite", seg=14, colour=pull)
        p.lathe([(.010, .0), (.006, .010)], P(out + iw / 2, y0 + ih / 2, 0), "nickel", 10, (rot[0], rot[1], rot[2] - 90))


def nail(p, a, b, rad=.016, head=True):
    """From its head at a to where it goes in, at b."""
    p.tube([a, b], rad, "iron", 10)
    if head:
        d = (Vector(b) - Vector(a)).normalized()
        p.tube([Vector(a) - d * .012, Vector(a) + d * .010], rad * 2.4, "iron", 14)


# -- the fairy lights ----------------------------------------------------------------------------------------------
# One string, hooked over whatever nails there are, from the hole that somebody pulled it in by to the far corner.
side = lambda z, s, y, d=STUD_D + SEE + .05: (((xl(z) + d) if s < 0 else (xr(z) - d)), y, z)
HOOKS = [(-1.12, 3.55, .30), side(2.3, -1, 3.05), side(4.3, 1, 3.22), side(6.35, -1, 3.02), side(8.35, 1, 3.26), side(10.4, -1, 3.04), side(12.4, 1, 3.20), side(14.45, -1, 3.06), (1.17, 3.40, 15.72)]
string = r.part("string", loose=True, thin=True)
nails = r.part("nails")
bulbs = []
line = [Vector((-1.24, 3.75, .10)), Vector(HOOKS[0])]
order = ["fairy_warm", "fairy_sea", "fairy_amber", "fairy_warm", "fairy_rose", "fairy_warm", "fairy_blue", "fairy_amber"]
for k, (a, b) in enumerate(zip(HOOKS, HOOKS[1:])):
    a, b = Vector(a), Vector(b)
    sag = (.34, .46, .42, .50, .40, .47, .43, .40)[k]
    hang = lambda t: a.lerp(b, t) - Vector((0, 4 * sag * t * (1 - t), 0))
    line += [hang(t / 8) for t in range(1, 9)]
    for t in ((.27, .73) if k % 3 else (.18, .50, .82)):
        bulbs.append(hang(t))
line += [Vector((1.24, 2.7, 15.80)), Vector((1.22, 2.05, 15.74))]
bulbs.append(Vector((1.22, 2.05, 15.74)))
for dx in (-.013, .013):            # two flexes, twisted round each other
    path, n = [], 0
    for a, b in zip(line, line[1:]):
        for t in range(3):
            n += 1
            path.append(a.lerp(b, t / 3) + Vector((dx * math.cos(n * 1.1), dx * math.sin(n * 1.1), 0)))
    string.tube(path + [line[-1]], .0125, "cord_green", 6)
for k, q in enumerate(HOOKS):
    q = Vector(q)
    if 0 < k < len(HOOKS) - 1:
        s = 1 if q.x > 0 else -1
        nail(nails, q + Vector((-s * .03, .055, 0)), q + Vector((s * .22, -.055, 0)), .019)
    else:
        nail(nails, q + Vector((-.06 if q.x > 0 else .06, .05, .06 if k == 0 else -.06)), q + Vector((.32 if q.x > 0 else -.32, -.03, -.02 if k == 0 else .05)), .019)
for k, q in enumerate(bulbs):
    mat = order[k % len(order)]
    lean = (rng.uniform(-9, 9), rng.uniform(0, 360), rng.uniform(-9, 9))
    b = r.part("fairy", tuple(q), swing=dict(sounds=["tink_0", "tink_1", "tink_2"], volume=.3, stiffness=22, damping=1.3, push=26, limit=28, radius=.24, at_local=[0, -.40, 0]),
               flash=dict(slot=mat, colour=GLOWS[mat], power=1.5, fade=1.8, radius=.24, at_local=[0, -.40, 0]))
    b.lathe([(.030, .034), (.044, .018), (.046, -.012), (.098, -.028), (.104, -.050), *((.104 + .005 * (k % 2), -.072 - k * .021) for k in range(6)), (.104, -.205), (.094, -.222), (.084, -.222)][::-1], (0, 0, 0), "cord_green", 18, lean)
    prof = [(0, -.625), (.012, -.622), (.030, -.600), (.055, -.560), (.083, -.500), (.104, -.435), (.112, -.375), (.110, -.325), (.099, -.275), (.088, -.240), (.084, -.215)]
    m = place((0, 0, 0), lean).inverted()
    b.lathe(prof, (0, 0, 0), mat, 22, lean, uv_all=lambda c, m=m: (.5, ((m @ c).y + .625) / .41))
    r.light((q.x, q.y - .42, q.z), mix(GLOWS[mat], "#ffd9a8", .45), 1.35, 5.5, bulb=.13)

# The switch that was on the cord, hung where whoever comes in can reach it. A big lamp, a small one and hardly any.
SW = Vector((.88, 1.52, 4.115))
face = place(tuple(SW), (0, 180, 0))
sw = r.part("dimmer", tuple(SW), (0, 180, 0), loose=True, dimmer=dict(levels=[1, .3, .08], knob="dimmer_knob", turn=[0, 0, 50], text="Dim the lights", handle=.3))
half = [(math.cos(a) * .165, .20 + math.sin(a) * .165) for a in (math.pi * k / 12 for k in range(13))]
sw.plate([*half, *((-x, -y) for x, y in half)], .13, (0, 0, .02), "bakelite", bevel=.022, colour="#3a2016")
for y in (-.30, .30):               # what holds the two halves together
    sw.lathe([(.022, .150), (.022, .158), (.016, .162), (0, .162)], (0, y, 0), "brass_dull", 14, (90, 0, 0), caps=False)
for k, size in enumerate((.021, .014, .008)):
    a = math.radians(50 * k - 50)   # clockwise for somebody looking at it, whose right is the switch's left
    sw.lathe([(size, .148), (size * .8, .153), (0, .154)], (-math.sin(a) * .128, math.cos(a) * .128, 0), "bakelite", 14, (90, 0, 0), caps=False, colour="#ffe2ae")
for y in (-1, 1):                   # where the cord goes in
    sw.lathe([(.034, 0), (.030, .05), (.018, .07)], (0, y * .355, .085), "bakelite", 14, (0 if y > 0 else 180, 0, 0), caps=False, colour="#2a1710")
knob = r.part("dimmer_knob", tuple(face @ Vector((0, 0, .150))), (0, 180, 0), turned=True, loose=True, parent=sw)
knob.lathe([(.088, 0), (.088, .030), (.078, .044), (0, .046)], (0, 0, 0), "bakelite", 28, (90, 0, 0), caps=False, colour="#e9dcc0")
for k in range(14):
    a = math.tau * k / 14
    knob.box((.010, .010, .026), (math.cos(a) * .089, math.sin(a) * .089, .016), "bakelite", (0, 0, math.degrees(a)), bevel=.003, colour="#d9caa8")
a = math.radians(-50)
knob.box((.011, .050, .004), (-math.sin(a) * .050, math.cos(a) * .050, .0465), "ink", (0, 0, 50 - 100), bevel=0)
top, foot = face @ Vector((0, .42, .085)), face @ Vector((0, -.42, .085))
hook = Vector(HOOKS[2])
lead = [[hook + Vector((.02, -.03, -.16)), Vector((.60, 2.72, 3.98)), Vector((.86, 2.28, 4.0)), top],
        [foot, foot + Vector((.05, -.16, -.02)), Vector((1.12, 1.05, 4.0)), Vector((1.17, 1.5, 4.03)), Vector((1.15, 2.6, 4.04)), Vector((1.19, 3.9, 4.04)), Vector((1.16, 5.2, 4.06))]]
for line_ in lead:
    q, _ = through(line_, steps=6)
    for s in (-1, 1):
        string.tube([p_ + Vector((math.cos(n * .9) * .012 * s, 0, math.sin(n * .9) * .012 * s)) for n, p_ in enumerate(q)], .0125, "cord_green", 6)
nail(nails, hook + Vector((.02, .02, -.20)), hook + Vector((.10, -.02, .02)), .017)

# -- pipes, and the flex for the lights downstairs ----------------------------------------------------------------------
pipes = r.part("pipes", solid=True, touch=dict(sounds=["metal_0", "metal_1", "metal_2"], volume=.4, size=[.4, 2.6, .4], at_local=[1.13, 1.4, 15.05]))
PX, PZ = 1.13, 15.05
pipes.tube(through([(PX, 5.3, PZ), (PX, 3.0, PZ), (PX, 1.62, PZ), (PX, 1.36, PZ), (PX - .02, 1.20, PZ + .05), (PX, 1.14, PZ + .24), (PX, 1.14, PZ + 1.3)], steps=4)[0], .108, "copper_pipe", 20)
for y in (1.72, 3.9):               # where two lengths are sweated together
    pipes.lathe([(.108, -.13), (.124, -.12), (.124, .12), (.108, .13)], (PX, y, PZ), "copper_pipe", 20, caps=False)
    pipes.lathe([(.120, -.012), (.130, 0), (.120, .012)], (PX, y - .12, PZ), "nickel", 20, caps=False)
pipes.box((.30, .08, .34), (xr(PZ) - .12, 2.55, PZ), "nickel", bevel=.012)
pipes.lathe([(.110, -.045), (.140, -.045), (.140, .045), (.110, .045)], (PX, 2.55, PZ), "nickel", 20, caps=False)
flex = r.part("flex", lm=.4)
for i, y0, zs in ((LEFT, 2.62, (-.1, 2.3, 4.3, 6.35, 8.4, 10.4, 12.4, 14.45, L + .1)), (RIGHT, 3.72, (-.1, 1.6, 4.3, 6.3, 8.35, 10.3, 12.4, 14.5, L + .1))):
    # Through a hole in each stud, and down between them.
    path = [Vector(on(i, at_z(i, z), y0 - (0 if z in STUDS[i] else rng.uniform(.10, .26)), .50 if z in STUDS[i] else .32)[0]) for z in zs]
    flex.curve(path, .046, "flex", seg=10, steps=5)
    for z in STUDS[i]:              # the sleeve it goes through
        q, yaw = on(i, at_z(i, z), y0, .50)
        flex.lathe([(.05, -.235), (.092, -.235), (.092, -.195), (.074, -.185), (.074, .185), (.092, .195), (.092, .235), (.05, .235)], q, "white", 18, (90, 0, 0), caps=False)

# -- the drip ---------------------------------------------------------------------------------------------------------------------
CX, CZ = .98, 15.00
cork = r.part("bottle_top", (CX, 0, CZ), solid=True, touch=dict(sounds=["metal_1", "tink_1"], volume=.3))
FL = 21
crimp = lambda y, a0, wave: [((a0 + wave * math.cos(FL * t)) * math.cos(t), y, (a0 + wave * math.cos(FL * t)) * math.sin(t)) for t in (2 * math.pi * k / (FL * 4) for k in range(FL * 4))]
strip(cork, [crimp(.004, .20, 0), crimp(.004, .232, 0), crimp(.020, .252, .001), crimp(.060, .262, .005), crimp(.128, .288, .014), crimp(.132, .284, .014), crimp(.128, .276, .012), crimp(.060, .248, .004), crimp(.030, .238, 0), crimp(.024, .0005, 0)], "tin", colour="#b03a32")
r.part("puddle", (CX, .088, CZ), loose=True, water=dict(deep=.06, rain=.7)).lathe([(.252, 0), (0, .0005)], (0, 0, 0), "water_clear", 28, caps=False)
r.spot("bits", (CX, .62, CZ), name="drip", of="rain", size=[.02, 1.0, .02], rate=.7)

# -- just inside: a chest of drawers, and a light on it -----------------------------------------------------------------------
def at_right(z, out=0.0):
    return xr(z) - .19 - out


chest = r.part("matchboxes", solid=True, touch=dict(sounds=["wood_0", "rustle_0"], volume=.35))
BW, BH, BD = .58, .17, .36          # 58 mm by 36, and 17 deep
for k, (c, out, turn_) in enumerate((("#2f6b5c", .0, 1.5), ("#a8452f", .09, -2.5), ("#c8923a", .02, 2), ("#345a80", .14, -1))):
    m = place((at_right(3.15, .31), k * (BH + .0045), 3.15), (0, 180 + turn_, 0))
    matchbox(chest, m, (BW, BH, BD), c, out, pull=("#f0e2c0", "#1f4a63", "#7a2a2a", "#e0b25c")[k])
CT = 4 * (BH + .0045) - .006         # so that the thimble stands on the lid
top_ = r.part("thimble", (at_right(3.15, .42), CT + .003, 3.10), touch=dict(sounds=["metal_2", "tink_0"], volume=.35), solid=True)
thimble = [(.108, .000), (.114, .006), (.112, .018), (.103, .024), (.095, .130), (.082, .192), (.060, .212), (.030, .219), (.024, .219), (.0235, .205)]
top_.lathe(thimble, (0, 0, 0), "nickel", 26, caps=False)
for j in range(5):                  # the dimples that hold the needle
    for i in range(18):
        a, y = (i + j % 2 / 2) / 18 * math.tau, .060 + j * .029
        rad = .103 - (y - .024) * .0755 if y < .130 else .095 - (y - .130) * .21
        top_.ball(.0062, (math.sin(a) * rad, y, math.cos(a) * rad), "iron", (1, 1, .5), 5, (0, math.degrees(a), 0))
# A birthday candle, stuck in the hole at the top.
top_.lathe([(.0232, .195), (.0290, .222), (.0275, .60), (.022, .625), (.010, .618), (0, .617)], (0, 0, 0), "wick_wax", 16, caps=False, colour="#f4e4c8")
for s in (0, math.pi):
    top_.tube([(math.cos(s + t * .55) * .0275, .225 + t * .0175, math.sin(s + t * .55) * .0275) for t in range(22)], .0045, "wick_wax", 5, colour="#cf6a6a")
top_.tube([(0, .61, 0), (.002, .645, 0), (.008, .662, 0)], .0035, "ink", 5)
FX, FY, FZ = at_right(3.15, .42), CT + .003 + .650, 3.10
r.spot("flame", (FX, FY, FZ), name="birthday", size=[.055, .14, .055], relights=60, light=dict(colour="#ffb45e", power=1.0, reach=3.2, bulb=.05))
r.light((FX, FY + .08, FZ), "#ffb45e", .8, 3.2, bulb=.05)

# Hooks: a safety pin through the laths, and on it a hair tie.
pin = r.part("safety_pin")
z0 = 1.35
q = lambda y, z, out: (xr(z) - out, y, z)
pin.tube(through([q(1.98, z0 - .30, SEE + .03), q(1.985, z0 - .1, SEE + .05), q(1.98, z0 + .23, SEE + .055)], steps=4)[0], .0105, "nickel", 8)
pin.tube(through([q(1.98, z0 - .30, SEE + .03), q(2.01, z0 - .345, SEE + .03), q(2.05, z0 - .35, SEE + .035), q(2.075, z0 - .31, SEE + .04), q(2.05, z0 - .275, SEE + .045), q(2.02, z0 - .30, SEE + .05), q(2.05, z0 - .345, SEE + .06), q(2.10, z0 - .30, SEE + .06), q(2.115, z0, SEE + .055), q(2.105, z0 + .23, SEE + .055)], steps=4)[0], .0105, "nickel", 8)
pin.box((.034, .17, .10), q(2.045, z0 + .27, SEE + .055), "nickel", bevel=.016, segments=2)
tie = r.part("hair_tie", q(1.975, z0, SEE + .10), swing=dict(sounds=["cloth_0"], volume=.25, limit=25, stiffness=26))
tie.tube([(.02 * math.sin(a * 2) + .012, -.27 + .275 * math.cos(a) , .19 * math.sin(a) * (1 + .15 * math.cos(a))) for a in (2 * math.pi * k / 30 for k in range(31))], .027, "wool", 9, colour="#365f7c")

# -- the sitting room: a mitten, and there was only ever the one ------------------------------------------------------------
MZ, MX = 4.36, xl(4.3) + .19 + .55
mit = r.part("mitten", (MX, 0, MZ), solid=True, lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), smooth_angle=70)
RED, SNOW = "#a5392f", "#efe3cb"


def knit(p, spine, seg, colour, close=True):
    """spine: (x, z, how wide, how high) from the cuff on. Flat below, where it lies on the floor."""
    rings = []
    for x, z, w, h in spine:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            c, s = math.cos(a), math.sin(a)
            y = h * (.42 + .58 * s) if s > 0 else h * .42 * (1 - abs(s) ** .55 * .985)
            ring.append((x + w * math.copysign(abs(c) ** .82, c), max(.006, y), z))
        rings.append(ring)
    strip(p, rings[::-1], "wool", colour=colour)
    return rings


def pattern(q):
    """Bands, with the colour changed between one row of stitches and the next."""
    return (RED, SNOW, RED, "#27495c", SNOW, "#27495c", RED, SNOW, RED)[sum(q.z > z for z in BANDS)]


BANDS = (.02, .07, .12, .22, .32, .42, .47, .52)
body = []
for t in sorted([i / 22 for i in range(23)] + [(z + .62 + e) / 1.66 for z in BANDS for e in (-.0012, .0012)]):
    z = -.62 + 1.66 * t
    w = .435 + .05 * math.sin(min(1, t * 1.6) * math.pi * .5)
    end = max(0, (t - .72) / .28)
    w *= math.sqrt(max(.0004, 1 - end ** 2.2))
    dip = .055 * math.exp(-((t - .42) / .16) ** 2)      # where people sit
    h = (.45 - dip) * (1 - .18 * t) * math.sqrt(max(.0004, 1 - end ** 3))
    body.append((.02 * math.sin(t * 4), z, w, h))
rings = knit(mit, body, 32, pattern)
for ring in (rings[0][::-1], rings[-1]):
    mit.mesh(ring, [range(32)], "wool", closed=False, colour=RED)
thumb = [(.30 + .46 * math.sin(t * 1.25) * .72, .02 + .50 * t, .155 * math.sqrt(max(.0004, 1 - max(0, (t - .55) / .45) ** 2.2)), .30 * math.sqrt(max(.0004, 1 - max(0, (t - .55) / .45) ** 2.4)) * (1 - .12 * t)) for t in (i / 13 for i in range(14))]
rings = knit(mit, thumb, 20, lambda q: RED)
for ring in (rings[0][::-1], rings[-1]):
    mit.mesh(ring, [range(20)], "wool", closed=False, colour=RED)
# The cuff: ribs, turned back once, and dark inside.
cuff = []
for z, k, h in ((-.60, 1.0, .455), (-.62, 1.05, .475), (-.90, 1.075, .485), (-.955, 1.06, .478), (-.965, 1.02, .455), (-.95, .97, .425), (-.80, .92, .395), (-.63, .88, .36)):
    ring = []
    for i in range(84):
        a = 2 * math.pi * i / 84
        c, s = math.cos(a), math.sin(a)
        rib = 1 + .022 * math.cos(28 * a)
        y = h * (.42 + .58 * s) if s > 0 else h * .42 * (1 - abs(s) ** .55 * .985)
        ring.append((.437 * k * rib * math.copysign(abs(c) ** .82, c), max(.004 if k >= 1 else .04, y * rib), z))
    cuff.append(ring)
strip(mit, cuff, "wool", colour="#7d2a24")
mit.mesh(cuff[-1][::-1], [range(84)], "gap_dark", closed=False)
mit.mesh(cuff[0], [range(84)], "gap_dark", closed=False)
for s, z in ((0, -.28), (1, .42)):
    r.spot("seat", (MX + .05, .40, MZ + z), (0, 90, 0), name="mitten seat", text="Sit")
# Cotton wool, for cushions.
wool = r.part("cotton_wool", lm=0, touch=dict(sounds=["cloth_1"], volume=.2), smooth_angle=80)
for x, y, z, rad in ((MX - .27, .555, MZ - .36, .20), (MX - .29, .50, MZ + .42, .185), (MX - .10, .472, MZ + .78, .13)):
    wool.ball(rad, (x, y, z), "fluff", (1, .86, 1.05), 24, rough=.24, colour="#f3eee4")

# A jam jar's lid on a reel, for a table, and buttons on reels to sit on.
TX, TZ = -.32, 5.62
tab = r.part("table", (TX, 0, TZ), solid=True, touch=dict(sounds=["metal_0", "tink_2"], volume=.3))
reel(tab, (0, 0, 0), "#d9a441", .52, .20, top=False)
tab.lathe([(.345, .505), (.353, .500), (.361, .507), (.361, .525), (.352, .535), (.352, .600), (.340, .640), (.325, .651), (.300, .651), (.292, .642), (0, .642)], (0, 0, 0), "tin", 44, colour="#2f6f62")
for i in range(44):
    a = math.tau * i / 44
    tab.box((.012, .058, .010), (math.sin(a) * .3515, .566, math.cos(a) * .3515), "tin", (0, math.degrees(a), 0), bevel=0, colour="#2f6f62")
tab.lathe([(0, .515), (.340, .515), (.345, .505)][::-1], (0, 0, 0), "tin", 44, caps=False, colour="#d8c48a")
SEATS = ((-.90, 5.98, "#4f7d8c", "#e8dcc0"), (.38, 5.05, "#b5563c", "#23443f"), (.70, 8.98, "#77854a", "#c9923e"))
for k, (x, z, thread, c) in enumerate(SEATS):
    s = r.part("stool", (x, 0, z), (0, k * 40, 0), solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.3))
    reel(s, (0, 0, 0), thread, .42, .175)
    button(s, (0, .421, 0), .192, c, sewn=mix(thread, "#ffffff", .3))
    r.spot("seat", (x, .46, z), (0, (95, -80, -95)[k], 0), name="stool seat")
# Breakfast, on a button.
dish = r.part("button_plate", (TX, .643, TZ), touch=dict(sounds=["plate_0", "tink_0"], volume=.25))
button(dish, (.02, 0, .02), .165, "#e9e3d3", (0, 20, 0), .030)


def hoop(p, at, rot=(0, 0, 0), part=1.0):
    """One of those oat rings, or as much as is left of it."""
    n = max(4, round(18 * part))
    p.tube([tuple(place(at, rot) @ Vector((math.cos(a) * .043, .020 + .002 * math.sin(a * 3), math.sin(a) * .043))) for a in (math.tau * part * i / n for i in range(n + 1))],
           [.0205 + .0022 * math.sin(i * 2.3) for i in range(n)] + [.0205 + .0022 * math.sin(0 if part == 1 else n * 2.3)], "oat", 10)


for k, (x, y, z, rx) in enumerate(((-.045, .0195, .03, 0), (.075, .0195, -.035, 0), (.055, .0195, .095, 0), (.015, .0600, .025, 9))):
    tail = "" if k == 0 else f"_{k + 1}"
    c = r.part("oat_ring", (TX + x, .643 + y, TZ + z), (rx, k * 50, 0), edible=dict(stages=["oat_ring_bit" + tail], returns=30, name="Oat ring", bite="bite", crumbcolour="#cf9a55"), smooth_angle=60)
    hoop(c, (0, 0, 0))
    c = r.part("oat_ring_bit", (TX + x, .643 + y, TZ + z), (rx, k * 50, 0), loose=True, smooth_angle=60)
    hoop(c, (0, 0, 0), part=.55)
rug = r.part("rug", lm=.6)          # a square that somebody knitted and lost interest in
RX, RZ = -.22, 4.42
sq = lambda u, v: (RX + (u - .5) * .92 + .012 * math.sin(v * 21), .006 + .016 * max(0, 1 - abs(2 * u - 1) ** 24) * max(0, 1 - abs(2 * v - 1) ** 24) + .003 * noise.noise(Vector((u * 4, v * 4, 3))), RZ + (v - .5) * 1.35)
ROWS = sorted([0, 1, *(k / 12 + e for k in range(1, 12) for e in (-.0006, .0006)), *((k + .5) / 12 for k in range(12))])
rug.sheet(lambda u, v: sq(u, ROWS[round(v * (len(ROWS) - 1))]), 18, len(ROWS) - 1, "wool", colour=lambda q: ("#d8c79f", "#31586a", "#c98a3d", "#31586a")[int((q.z - RZ + .675) / .1125) % 4])

# -- a bed, in what somebody's glasses came in -----------------------------------------------------------------------------
BX, BZ = xl(9.1) + .19 + .59, 9.12
case = r.part("glasses_case", (BX, 0, BZ), solid=True, lm=.8, touch=dict(sounds=["cloth_1", "wood_1"], volume=.25), smooth_angle=60)
HALF_W, HALF_L = .44, 1.02


def oval(k, y, dx=0, n=44):
    """Going round from x to z. A rounded oblong, k times as big as the case."""
    out = []
    for i in range(n):
        a = math.tau * i / n
        c, s = math.cos(a), math.sin(a)
        out.append(((HALF_W * k + dx) * math.copysign(abs(c) ** .62, c), y, (HALF_L * k + dx) * math.copysign(abs(s) ** .5, s)))
    return out


# Leather outside, a brass lip, and satin in it.
strip(case, [oval(.70, .004), oval(.88, .010), oval(.965, .05), oval(1, .13), oval(1, .285)], "hide", colour="#27493f")
strip(case, [oval(1, .283), oval(1, .283, .010), oval(1, .300, .012), oval(1, .306, 0), oval(1, .300, -.014), oval(1, .278, -.016)], "brass_dull")
strip(case, [oval(1, .285, -.014), oval(.955, .19), oval(.90, .165)], "satin", colour="#c8a24c")
case.mesh(oval(.70, .004), [range(44)], "hide", closed=False, colour="#27493f")
lid_ = place((-HALF_W - .012, .30, 0), (0, 0, 74)) @ place((HALF_W + .012, 0, 0))
turned_ = lambda rings: [[tuple(lid_ @ Vector(q)) for q in ring] for ring in rings]
strip(case, turned_([oval(1, .012), oval(1, .065), oval(.965, .105), oval(.86, .130), oval(.45, .142), oval(.001, .144)]), "hide", colour="#27493f")
strip(case, turned_([oval(.001, .126), oval(.45, .124), oval(.84, .114), oval(.935, .092), oval(.965, .060), oval(1, .012, -.014)]), "satin", colour="#c8a24c")
strip(case, turned_([oval(1, .012, -.016), oval(1, -.004, -.014), oval(1, -.004, .008), oval(1, .012, .011), oval(1, .024, 0)]), "brass_dull")
# A mattress of the same stuff, and a corner of a handkerchief to sleep under.
bed = r.part("bedding", (BX, 0, BZ), lm=0, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.2), smooth_angle=70)
strip(bed, [oval(.90, .150), oval(.925, .200), oval(.90, .238), oval(.80, .252), oval(.45, .258), oval(.001, .260)], "satin", colour="#dbbd74")


def sheet_(u, v):
    x, z = (u - .5) * 2, v
    fold = .012 * math.sin(z * 14 + 3 * x) * (.4 + .6 * abs(x)) + .010 * math.sin(x * 7 - z * 5)
    fall = max(0, abs(x) - .80) / .20
    y = .305 + .055 * (1 - x * x) * (.6 + .4 * math.sin(z * 3.0)) + fold - .055 * fall ** 1.5
    return (x * (HALF_W * .865 - .02 * (1 if z > .9 else 0)) + .01 * math.sin(z * 8), y, .52 - 1.38 * z + .02 * math.sin(x * 6))


bed.sheet(sheet_, 18, 26, "checks", thick=.012)
bed.ball(.21, (.0, .345, .72), "fluff", (1.35, .55, .85), 24, rough=.16, colour="#f6f1e8")
r.spot("seat", (BX + .12, .37, BZ - .15), (0, 90, 0), name="bed seat")

# The clock: a wristwatch, by its strap, on a nail. It is right, wherever you are.
WZ = 7.05
wq, wyaw = on(LEFT, at_z(LEFT, WZ), 2.05, SEE + .20)
w = r.part("watch", wq, (0, wyaw, 0), touch=dict(sounds=["tink_1", "click"], volume=.3), clock=dict(hour="hour_hand", minute="minute_hand", second="second_hand"))
w.lathe([(.150, -.035), (.172, -.028), (.178, 0), (.172, .030), (.160, .040), (.150, .040), (.148, .022), (0, .022)], (0, 0, 0), "brass_dull", 40, (90, 0, 0), caps=False)
w.lathe([(.1475, .0225), (0, .0235)], (0, 0, 0), "bakelite", 36, (90, 0, 0), caps=False, colour="#efe6cf")
for i in range(12):
    a = math.tau * i / 12
    w.box((.007 if i % 3 else .013, .026 if i % 3 else .034, .003), (math.sin(a) * .126, math.cos(a) * .126, .0255), "ink", (0, 0, -math.degrees(a)), bevel=0)
w.lathe([(.022, 0), (.026, .008), (.026, .028), (.020, .034)], (-.178, 0, 0), "brass_dull", 14, (0, 0, 90))
for s, ln in ((1, .66), (-1, .92)):
    # Leather, curved as a wrist left it.
    w.sheet(lambda u, v, s=s, ln=ln: ((u - .5) * (.170 - .035 * v) * s, s * (.165 + ln * v), -.028 + .030 * math.sin(v * 2.6)), 2, 12, "hide", thick=.022, colour="#5a3524", soft_to=50)
    w.box((.155, .034, .030), (0, s * .178, -.006), "brass_dull", bevel=.006)
for k in range(5):
    w.lathe([(.011, -.0015), (.011, .0025), (0, .003)], (0, -.55 - k * .085, -.028 + .030 * math.sin((.385 + k * .085) / .92 * 2.6) + .0015), "ink", 10, (90, 0, 0), caps=False)
w.lathe([(.164, .038), (.166, .046), (.160, .053), (.1535, .052), (.152, .040)], (0, 0, 0), "brass_dull", 24, (90, 0, 0), caps=False)
# The glass, which a pin goes through and a marble goes through better.
glazing("watch_glass", place(wq, (0, wyaw, 0)) @ Matrix.Translation((0, 0, .0485)), [[(math.cos(math.tau * i / 24) * .1545, math.sin(math.tau * i / 24) * .1545) for i in range(24)]], "lens", (.045, .06), 4, both=False, spokes=11, hole=.011, wide=.0011, count=24, open=True)
nail(nails, on(LEFT, at_z(LEFT, WZ), 2.05 + .775, SEE + .27)[0], on(LEFT, at_z(LEFT, WZ), 2.05 + .745, -.1)[0], .017)
# All at twelve, for Clock.cs to turn.
for name, out, ln, wd in (("hour_hand", .0290, .078, .015), ("minute_hand", .0335, .112, .010)):
    hand = r.part(name, on(LEFT, at_z(LEFT, WZ), 2.05, SEE + .20 + out)[0], (0, wyaw, 0), turned=True, loose=True, parent=w)
    hand.box((wd, ln, .003), (0, ln * .42, 0), "ink", bevel=0)
    hand.cyl(wd * .8, .003, (0, 0, 0), "ink", seg=12, rot=(90, 0, 0))
tick = r.part("second_hand", on(LEFT, at_z(LEFT, WZ), 2.05, SEE + .20 + .0405)[0], (0, wyaw, 0), turned=True, loose=True, parent=w)
tick.box((.0045, .165, .002), (0, .045, 0), "tin", bevel=0, colour="#b03a32")
tick.cyl(.009, .004, (0, 0, -.001), "tin", seg=12, rot=(90, 0, 0), colour="#b03a32")

# -- a shelf, thirteen centimetres and a bit of it -----------------------------------------------------------------------------
SZ, SY = 10.35, 1.28
sx = lambda out: xr(SZ) - .19 - out
sh = r.part("ruler", solid=True)
sh.box((.30, .030, 1.72), (sx(.165), SY - .015, SZ), "ruled", (0, -.7, .6), bevel=.005, spin_uv=1)
for i in range(17):                 # centimetres
    ln = .11 if i % 5 == 0 else .065
    sh.box((ln, .002, .007), (sx(.308 - ln / 2) , SY + .0008, SZ - .80 + i * .10), "ink", (0, -.7, .6), bevel=0)
sh.box((.004, .034, 1.70), (sx(.3185), SY - .015, SZ), "brass_dull", (0, -.7, .6), bevel=0)
for z in (SZ - .62, SZ + .60):
    nail(sh, (sx(.36), SY - .020, z), (sx(-.25), SY - .054, z), .018)
shelf_y = SY + .003


def domino(p, at, rot, a, b):
    m = place(at, rot)
    p.box((.24, .48, .075), at, "bakelite", rot, bevel=.014, segments=2, colour="#1b1c20")
    dots = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)], 6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}
    p.box((.19, .008, .002), m @ Vector((0, 0, .0378)), "bakelite", rot, bevel=0, colour="#e8dcc0")
    for n, y0 in ((a, .12), (b, -.12)):
        for x, y in dots.get(n, []):
            p.lathe([(.021, 0), (.019, .003), (0, .0032)], m @ Vector((x * .062, y0 + y * .062, .0370)), "bakelite", 10, (rot[0] + 90, rot[1], rot[2]), caps=False, colour="#e8dcc0")


books = r.part("dominoes", solid=True, touch=dict(sounds=["plate_1", "tink_2"], volume=.35))
z = SZ - .76
for k in range(6):                  # on end, like books, and the last one leaning
    domino(books, (sx(.150 + rng.uniform(-.01, .01)), shelf_y + .2395, z), (0, 180, 0), *[(3, 5), (6, 1), (2, 2), (4, 6), (5, 0), (1, 3)][k])
    z += .0785
m_ = 13
domino(books, (sx(.15), shelf_y + .2385 * math.cos(math.radians(m_)) + .0375 * math.sin(math.radians(m_)) + .001, z + .068), (m_, 180, 0), 6, 4)
coins = r.part("coins", touch=dict(sounds=["metal_1", "metal_2", "tink_0"], volume=.35))
y = shelf_y
for k in range(9):
    c, rad, t = [("copper", .095, .0155), ("nickel", .106, .0195), ("brass_dull", .100, .018)][(k * 5) % 3]
    coins.lathe([(rad - .004, 0), (rad, .0015), (rad, t - .0015), (rad - .004, t), (rad - .010, t), (rad - .012, t - .003), (0, t - .003)], (sx(.16 + rng.uniform(-.012, .012)), y, SZ + .02 + rng.uniform(-.012, .012)), c, 28)
    y += t + .0004
for x, z, c in ((.17, SZ + .28, "#3f86a8"), (.13, SZ + .47, "#b8552f")):
    b = r.part("marble", (sx(x), shelf_y + .080, z), grab=dict(name="Marble", mass=.5, sounds=["glass_0", "tink_1"], home_after=60), touch=dict(sounds=["tink_1"], volume=.2))
    # China, with ribbons of colour wound into it from one end to the other.
    lie = place((0, 0, 0), (0, -14 if c == "#3f86a8" else 22, 0)) @ place((0, 0, 0), (74, 0, 0))
    for a, wide, n, hue in ((0, .10, 2, c), (.10, .07, 2, "#e6ebe2"), (.17, .035, 1, c), (.205, .315, 7, "#e6ebe2"), (.52, .12, 3, c), (.64, .36, 8, "#e6ebe2")):
        def ribbon(u, v, a=a, wide=wide):
            turn_, down = 2 * math.pi * (a + wide * u) + 4.4 * v, math.pi * v
            return lie @ Vector((math.cos(turn_) * math.sin(down), math.cos(down), -math.sin(turn_) * math.sin(down))) * .080
        b.sheet(ribbon, n, 18, "bakelite", colour=hue, normal=lambda q: q.normalized())
cup = r.part("cup", (sx(.15), shelf_y + .0005, SZ + .70), solid=True, touch=dict(sounds=["metal_2"], volume=.3))
cup.lathe([(.024, .0), (.060, .005), (.082, .024), (.095, .090), (.103, .195), (.112, .202), (.114, .214), (.108, .219), (.104, .214), (.098, .195), (.090, .090), (.076, .030), (0, .018)], (0, 0, 0), "brass_dull", 26, caps=False)
for k, (a, b) in enumerate(((20, .30), (140, .33), (260, .28))):
    match(cup, (0, .035, 0), (math.sin(math.radians(a)) * .115, .035 + b + .10, math.cos(math.radians(a)) * .115), k == 2)

# One earbud, the left. It still has the other person's music on.
EZ = 9.35
eb = r.part("earbud", (sx(.02), 1.62, EZ), (0, -90, 0), swing=dict(sounds=["pop"], volume=.3, limit=22, stiffness=24))
nail(nails, (sx(.09), 1.99, EZ), (sx(-.28), 1.96, EZ), .016)
eb.tube(through([(0, .37, .03), (.03, .24, .025), (-.02, .12, .02), (0, .0, .02)], steps=5)[0], .0135, "white", 8)
eb.lathe([(.020, .02), (.030, -.02), (.034, -.17), (.030, -.20), (0, -.205)], (0, .0, .02), "white", 16, caps=False)
eb.lathe([(.034, -.095), (.066, -.080), (.088, -.045), (.092, -.018), (.090, 0), (.084, .012)], (0, -.045, .10), "white", 26, (90, 0, 0), caps=False)
eb.lathe([(.084, .010), (.078, .016), (.074, .012), (0, .018)], (0, -.045, .10), "iron", 26, (90, 0, 0), caps=False)
eb.tube(through([(0, .37, .03), (-.05, .30, .02), (-.075, .05, .015), (-.045, -.25, .01), (-.08, -.52, .012)], steps=5)[0], .0135, "white", 8)
r.spot("sound", (sx(.16), 1.55, EZ), name="somebody's music", clip="loop_orchestra", volume=.13, reach=4.5, near=.4, pitch=1.3)

# Two pencils and some matches, to get up to the next floor by.
lad = r.part("ladder", solid=True, touch=dict(sounds=["wood_0", "wood_1"], volume=.35))
LZ, LEAN = 11.55, 13
hexa = [(math.cos(math.radians(60 * k)) * .037, math.sin(math.radians(60 * k)) * .037) for k in range(6)]
for s, c in ((-1, "#d0a13a"), (1, "#3c6a86")):
    m = place((sx(.62), .002, LZ + s * .20), (0, 0, -LEAN))
    rt = (0, 0, -LEAN)
    lad.prism(hexa, 1.86, m @ Vector((0, .10, 0)), "bakelite", rt, colour=c)
    lad.lathe([(.036, 1.955), (.0395, 1.96), (.0395, 1.985), (.0365, 1.99), (.0365, 2.01), (.0395, 2.015), (.0395, 2.04), (.036, 2.045)], m @ Vector((0, 0, 0)), "nickel", 14, rt)
    lad.lathe([(.034, 2.04), (.036, 2.11), (.030, 2.13), (0, 2.135)], m @ Vector((0, 0, 0)), "wool", 14, rt, caps=False, colour="#d08a86")
    lad.lathe([(0, 0), (.006, .012), (.0125, .035)], m @ Vector((0, 0, 0)), "iron", 10, rt, caps=False)
    lad.lathe([(.0122, .034), (.037, .102)], m @ Vector((0, 0, 0)), "matchwood", 14, rt, caps=False)
m = place((sx(.62), .002, LZ), (0, 0, -LEAN))
for k in range(6):
    y = .33 + k * .28
    dz = rng.uniform(-.02, .02)
    match(lad, m @ Vector((-.046, y, -.27 + dz)), m @ Vector((-.046, y + rng.uniform(-.015, .015), .25 + dz)), k == 3)
    for s in (-1, 1):               # tied on
        for j in (-1, 0, 1):
            q = m @ Vector((-.010, y + j * .012, s * .20))
            lad.lathe([(.043, -.0055), (.049, 0), (.043, .0055)], q, "thread", 14, (0, 0, -LEAN), caps=False, scale=(1.18, 1, .92), colour="#d8cdb4")

# -- what hangs and what is lying about ---------------------------------------------------------------------------------------------
KZ = 10.4
kq = (xl(KZ) + SEE + STUD_D + .045, 1.86, KZ)
key_ = r.part("key", kq, swing=dict(sounds=["metal_1", "metal_2", "tink_2"], volume=.4, limit=30, stiffness=24, damping=1.1))
nail(nails, (kq[0] + .05, kq[1] + .010, KZ), (kq[0] - .30, kq[1] - .02, KZ), .017)
R_ = (0, 90, 0)
ring_ = [(math.cos(a) * .115, -.095 + math.sin(a) * .105) for a in (math.tau * k / 24 for k in range(24))]
hole_ = [(math.cos(a) * .028, -.028 + math.sin(a) * .028) for a in (math.tau * k / 24 for k in range(24))]
pm = place((-.011, 0, 0), R_)
flat = [[tuple(pm @ Vector((x, y, z))) for x, y in o] for o, z in ((ring_, 0), (ring_, .022), (hole_, .022), (hole_, 0), (ring_, 0))]
b_ = [q for ring in flat[:4] for q in ring]
key_.mesh(b_, [(j * 24 + i, j * 24 + (i + 1) % 24, (j + 1) % 4 * 24 + (i + 1) % 24, (j + 1) % 4 * 24 + i) for j in range(4) for i in range(24)], "brass")
blade = [(-.040, -.190), (-.040, -.55), (-.022, -.575), (.002, -.56), (.014, -.525), (.030, -.505), (.018, -.480), (.036, -.450), (.022, -.425), (.036, -.390), (.014, -.360), (.034, -.325), (.026, -.295), (.040, -.270), (.040, -.190)]
key_.plate(blade, .020, (-.010, 0, 0), "brass", R_, bevel=.002)
key_.box((.13, .030, .030), (0, -.200, 0), "brass", R_, bevel=.005)

stray = r.part("strays", touch=None)
for x, z, a, ln, b in ((-.35, 7.30, 40, .47, True), (.72, 5.75, -62, .47, False), (.30, 11.6, 14, .44, True), (.88, 12.95, 71, .47, False)):
    d = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a)))) * ln / 2
    match(stray, Vector((x, .0125, z)) - d, Vector((x, .0125, z)) + d, b)
# Coffee, by the kitchen.
for k, (x, z, a) in enumerate(((.62, .52, 20), (.74, .66, 100), (-.70, .75, 160), (.50, .80, 60))):
    bean = stray.ball(.062, (x, .036, z), "bean", (.68, .60, 1), 14, (0, a, 0))
    e = Vector((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
    side_ = Vector((e.z, 0, -e.x))
    stray.tube([Vector((x, 0, z)) + e * t * .054 + side_ * math.sin(t * 2.6) * .007 + Vector((0, .036 + .0375 * math.sqrt(max(0, 1 - (t * .87) ** 2)) - .002, 0)) for t in (-.95, -.6, -.2, .2, .6, .95)], .0042, "ink", 5)
# A penny leaning on the wall, and one that is lying where it fell.
penny = r.part("penny", touch=dict(sounds=["metal_2", "tink_1"], volume=.35))
for at, rot in (((at_right(4.86, .035), .093, 4.86), (0, 0, 76)), ((.86, .001, 4.92), (0, 0, 0))):
    penny.lathe([(.0915, 0), (.095, .002), (.095, .0135), (.0915, .0155), (.084, .0155), (.0825, .0125), (0, .0125)], at, "copper", 32, rot)
    m = place(at, rot)
    penny.lathe([(.040, .0124), (.036, .0150), (0, .0162)], at, "copper", 18, rot, caps=False, scale=(1, 1, 1.25))
# Something of the car's, by its hole; something off the cart, by the other.
nut = r.part("lug_nut", (-.72, 0, 12.25), solid=True, touch=dict(sounds=["metal_0", "metal_1"], volume=.4))
hx = [(math.cos(math.radians(60 * k + 12)) * .118, math.sin(math.radians(60 * k + 12)) * .118) for k in range(6)]
inner = [(math.cos(math.radians(60 * k + 12)) * .064, math.sin(math.radians(60 * k + 12)) * .064) for k in range(6)]
rows = [(hx, .0), (hx, .215), ([(x * .94, z * .94) for x, z in hx], .228), ([(x * 1.08, z * 1.08) for x, z in inner], .228), (inner, .215), (inner, .02), ([(0, 0)] * 6, .02)]
strip(nut, [[(x, y, z) for x, z in o] for o, y in rows[:6]], "nickel", soft=0)
nut.lathe([(.066, .015), (.066, .021), (0, .021)], (0, 0, 0), "gap_dark", 12)
pop = r.part("popcorn_pouf", (.70, 0, 14.25), solid=True, lm=0, touch=dict(sounds=["cloth_1", "pop"], volume=.3, burst="crumbs", burstcolour="#fff0cc"), smooth_angle=80, burn=dict(takes=15, burnt="popcorn_burnt"))
toasted = lambda q: mix("#c98f45", "#fffaf0", min(1, max(0, (math.hypot(q.x, (q.y - .15) * 1.1, q.z) - .125) * 11)))      # brown in the folds
for k, (x, y, z, rad) in enumerate(((0, .17, 0, .17), (.13, .15, .08, .13), (-.12, .15, .09, .135), (.02, .14, -.14, .13), (-.09, .27, -.04, .11), (.09, .28, .03, .115), (.0, .24, .12, .10))):
    pop.rock(rad, (x, y, z), "popped", (1, .92, 1), .22, 3, colour=toasted)
for x, y, z, rad in ((.17, .23, -.06, .085), (-.17, .24, .02, .080), (.10, .10, .17, .085)):      # it burst every way at once
    pop.ball(rad, (x, y, z), "popped", (1, .94, 1), 16, rough=.3, colour=toasted)
pop.ball(.055, (.02, .035, .03), "bean", (1, .7, 1), 12, colour="#8a4a1c")
r.spot("seat", (.70, .37, 14.25), (0, -110, 0), name="popcorn seat")

# A leaf that came in under a door.
lf = r.part("leaf", touch=dict(sounds=["rustle_0", "rustle_1"], volume=.35, burst="dust", count=3), lm=.6, burn=dict(takes=7, burnt="leaf_ash", flame=1.6))
r.mat("dry_leaf", "#ffffff", gloss=.25, wrap=.5)
lm_ = place((.16, -.004, 7.95), (0, 38, 0))
leaf_wide = lambda t: .165 * math.sin(math.pi * min(1, t * 1.02) ** .8) ** .85 * (1 + .07 * math.sin(t * 40)) + .004
leafy = lambda u, v: tuple(lm_ @ Vector(((u - .5) * 2 * leaf_wide(v), .010 + .055 * abs(u - .5) ** 1.5 * 2 + .035 * (v - .4) ** 2 * 4 + .006 * math.sin(v * 25), (v - .5) * .66)))
lf.sheet(leafy, 8, 26, "dry_leaf", thick=.005, colour=lambda q: mix("#a8632c", "#c99a3e", .5 + .9 * noise.noise(q * 6)))
lf.tube([lm_ @ Vector((0, .016 + .035 * (v - .4) ** 2 * 4, (v - .5) * .66)) for v in (-.18, 0, .2, .4, .6, .8, .96)], [.008, .009, .008, .007, .006, .005, .003], "dry_leaf", 6, colour="#6e4322")

# Dust, which in a wall has had time to become somebody.
for k, (x, z, s, yaw) in enumerate(((-.98, 15.55, 1.0, 150), (1.02, 12.98, .72, -100), (-1.00, 1.45, .82, 75), (.98, 7.92, .60, -120))):
    b = r.part("dust_bunny", (x, 0, z), swing=dict(stands=True, sounds=["cloth_0", "rustle_0"], volume=.22, stiffness=60, damping=2.6, push=50, limit=16, burst="dust", count=6), lm=0, smooth_angle=80)
    m = place((0, 0, 0), (0, yaw, 0), s)
    c = lambda q: mix("#5f5a53", "#a39c91", min(1, .4 + q.y * 1.6 + .5 * noise.noise(q * 9)))
    b.rock(.20, m @ Vector((0, .165, 0)), "fluff", (1 * s, .86 * s, 1.12 * s), .26, 3, (0, yaw, 0), colour=c)
    b.rock(.115, m @ Vector((0, .285, .15)), "fluff", (1 * s, .95 * s, 1 * s), .22, 3, (0, yaw, 0), colour=c)
    for e in (-1, 1):
        b.rock(.05, m @ Vector((e * .055, .42, .11)), "fluff", (.62 * s, 2.0 * s, .5 * s), .25, 2, (-16, yaw, -e * 11), colour=c)
        b.ball(.0095 * s, m @ Vector((e * .052, .305, .250)), "ink", seg=8)
# What fell when the plaster went on, along the foot of the walls.
crumbs = r.part("crumbs", lm=.4)
clear = [(HOLES["hall"][1], RIGHT), (HOLES["dinner"][1], LEFT)]
for k in range(64):
    i = (RIGHT, LEFT)[k % 2]
    n = math.dist(*wall(i))
    s = rng.uniform(.4, n - .4)
    if any(w == i and abs(s - c) < .75 for c, w in clear):
        continue
    q, _ = on(i, s, 0, .19 + abs(rng.gauss(0, .10)))
    e = rng.uniform(.018, .052)
    crumbs.rock(e, (q[0], e * .30, q[2]), "key_plaster", (1.2, .62, 1), .55, 1)

# -- arriving, air and sound ------------------------------------------------------------------------------------------------------------------
f.home_mat(r, (.22, .001, 1.85), 0, "velvet_green", "brass_dull")
r.spawn((.22, .03, 1.85), 0)
r.spot("sound", (0, 3.0, 5), name="the house", clip="loop_wind", volume=.05, reach=16, near=5, pitch=.55)
r.spot("sound", (xr(12) - .3, 2.6, 12), name="wires", clip="loop_hum", volume=.05, reach=7, near=1, pitch=.8)
r.spot("bits", (0, 2.0, 4.2), name="dust 1", of="motes", size=[1.8, 3, 7], rate=5)
r.spot("bits", (0, 2.0, 11.8), name="dust 2", of="motes", size=[1.8, 3, 7], rate=5)
r.spot("bunny", (-.75, .02, 2.95), (0, 60, 0))
r.spot("probe", (.1, 1.7, 7.4), size=[3.4, 5.6, L + .6], centre=[-.1, .9, L / 2 - 7.4], resolution=256)
r.air(ambient="#3b3128", bounds=((0, 2.4, L / 2), (3.1, 5.2, L + .3)))

# -- something to shoot with, and something to shoot at ------------------------------------------------------------------------
def needle(p, point, way, colour, seg=10, long=.40):
    """A glass-headed pin. point: its sharp end, way: from there to the head. Thirty-four to forty millimetres, by six tenths."""
    point, way = Vector(point), Vector(way).normalized()
    p.tube([point, point + way * .030, point + way * (long - .024)], [.0005, .0030, .0030], "nickel", 5)
    yaw, pitch = math.degrees(math.atan2(way.x, way.z)), -math.degrees(math.asin(max(-1, min(1, way.y))))
    p.ball(.020, point + way * (long - .020), "bakelite", seg=seg, rot=(pitch + 90, yaw, 0), colour=colour)


GLASS = "#3d8fa6"                   # the ones that are shot
# It hangs by its bow from two spent matches, nose up. Everything below is in its own axes: +z the way it shoots,
# +y up, and nought where the hand closes.
LS = at_z(LEFT, 11.27)
lq, lyaw = on(LEFT, LS, 1.13, .275)
lrot = (-90, lyaw + 180, 0)
AXIS, ROOF, NOTCH = .100, .1585, .285    # the middle of the pencil, the top of the rails, where the bow goes through
LOAD = ROOF + .0183                      # a head of 20 lies this high in a groove of 16
BACK = .0595                             # where the back of the head is, against the band
TIP = BACK + .40
bow = r.part("launcher", lq, lrot, turned=True, loose=True, smooth_angle=50, launcher=dict(muzzle=[0, round(LOAD, 4), round(TIP, 4)], ready="launcher_ready", pin="launcher_pin", name=""))

# The stock: the last six centimetres of a pencil. Where the paint stops it goes in and out, as sharpening leaves it.
FLAT, SIDES_ = .035, 24
six = lambda a: min(FLAT / math.cos((a - math.pi / 2 + math.pi / 6) % (math.pi / 3) - math.pi / 6), .0398)
CONE = .27                               # how fast the point narrows
mouth = lambda a: .335 - (six(a) - FLAT) / CONE
ring_at = lambda f_: [f_(math.tau * k / SIDES_) for k in range(SIDES_)]
polar = lambda a, rad, z: (math.cos(a) * rad, AXIS + math.sin(a) * rad, z)
bow.loft([ring_at(lambda a: polar(a, six(a), -.1025)), ring_at(lambda a: polar(a, six(a), mouth(a)))], "bakelite", soft=False, colour="#3c7f6c")
strip(bow, [ring_at(lambda a: polar(a, rad(a), z(a))) for rad, z in (
    (lambda a: .0115, lambda a: .335 + (FLAT - .0115) / CONE), (lambda a: six(a) - .0002, lambda a: mouth(a) + .0002))], "matchwood")
bow.lathe([(.0117, .4215), (.0065, .4405), (.0035, .4435), (0, .4445)], (0, AXIS, 0), "ink", 12, (90, 0, 0), caps=False)
bow.lathe([(.0372, -.172), (.0392, -.168), (.0392, -.152), (.0372, -.148), (.0372, -.142), (.0392, -.137), (.0392, -.126), (.0378, -.121), (.0416, -.112), (.0418, -.105), (.0405, -.1018), (.034, -.1016)], (0, AXIS, 0), "brass_dull", 16, (90, 0, 0), caps=False)
bow.lathe([(0, -.231), (.022, -.230), (.031, -.224), (.0355, -.212), (.0362, -.168)], (0, AXIS, 0), "wick_wax", 16, (90, 0, 0), caps=False, colour="#cf8580")

# Two matches make the groove. Their heads are what one aims between.
for s in (-1, 1):
    bow.box((.0235, .0235, .412), (s * .01975, ROOF - .01175, .124), "matchwood", bevel=.002, colour="#fff2da")
    bow.ball(.0165, (s * .0205, ROOF - .0100, -.084), "card_", (1, 1, 1.45), 12, colour="#a83226")

# The bow: a hairpin, opened out. It is let into the pencil under the matches.
half_ = [(0, .127, NOTCH), (.055, .1275, NOTCH + .001), (.110, .136, .272), (.165, .149, .247), (.215, .163, .214), (.246, .172, .180), (.262, LOAD, .150), (.277, LOAD, .137), (.291, LOAD, .143), (.297, LOAD, .158)]
limb, _ = through(half_, steps=5)
wire = []
for k, q in enumerate(limb):
    t = (k - 11) / 13                    # the crimps that hold hair
    wire.append(q + Vector((.35, 0, 1)).normalized() * (.0065 * math.sin(t * math.tau * 2.5) * math.sin(math.pi * t) ** .5 if 0 < t < 1 else 0))
flip = lambda q: Vector((-q[0], q[1], q[2]))
wire = [q for k, q in enumerate(wire) if 10 < k < 26 or k % 2 == 0 or k > 34]
bow.tube([flip(q) for q in wire[:0:-1]] + wire, .0080, "brass_dull", 7, _smooth=True)
for s in (1, -1):
    bow.ball(.0135, (s * .297, LOAD, .163), "bakelite", seg=12, colour="#2a1a14")

# The band goes round both ends of it, and back behind the two fingers of the catch.
POST = (.0465, .065)                     # the fingers, x and z
hold = Vector((.262, LOAD, .150))
to = Vector((hold.x - POST[0], 0, hold.z - POST[1])).normalized()       # from a finger to the end of the bow
square = Vector((to.z, 0, -to.x))        # behind it, and level
path = []                                # middle, which way is outward, which way is broad
UP = Vector((0, 1, 0))
for a in (90, 45, 0, -45, -90):
    o = to * math.cos(math.radians(a)) + UP * math.sin(math.radians(a))
    path.append((hold + o * .0118, o, square))
def quarter(low):
    """From one end of the bow to the middle, over (1) or under (-1)."""
    end, turn_ = hold + UP * .0118 * low, Vector((POST[0], LOAD + .0062 * low, POST[1]))
    out = []
    for a in (0, 1):
        n_ = (square * (1 - a) + Vector((0, 0, -1)) * a).normalized()
        out.append((turn_ + n_ * .0092, n_, UP))
    first = out[0][0]
    for t in (.75, .4):
        n_ = (square * t + UP * low * (1 - t)).normalized()
        out.insert(0, (end.lerp(first, t), n_, n_.cross(to)))
    return out
under, over = quarter(-1), quarter(1)
mirror = lambda e: (flip(e[0]), flip(e[1]), flip(e[2]))
loop = path + under + [mirror(e) for e in under[::-1]] + [mirror(e) for e in path[::-1]] + [mirror(e) for e in over] + over[::-1]
points, last = [], None
for c, o, w_ in loop:
    o = o.normalized()
    w_ = (w_ - o * w_.dot(o)).normalized()
    if last is not None and w_.dot(last) < 0:
        w_ = -w_
    last = w_
    points.append((c, o, w_))
twist_ = points[0][2].dot(points[-1][2]) < 0
verts = [c + o * .0036 * math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) + w_ * .0058 * math.copysign(abs(math.cos(a)) ** .7, math.cos(a)) for c, o, w_ in points for a in (math.tau * (k + .5) / 6 for k in range(6))]
faces_ = []
for i in range(len(points)):
    for k in range(6):
        j, e = (i + 1) % len(points), (k + 1) % 6
        # Half a turn too many comes to the same, for a thing with two sides alike.
        far_ = [(q + 3) % 6 if twist_ and j == 0 else q for q in (k, e)]
        faces_.append((i * 6 + k, i * 6 + e, j * 6 + far_[1], j * 6 + far_[0]))
bow.mesh(verts, faces_, "wick_wax", _round=True, colour="#c98d55")

# The catch and the trigger: one paper clip, round a pin that goes through the pencil. Pull it and the fingers bow.
clip_ = [(POST[0], LOAD + .024, POST[1] - .003), (POST[0], LOAD + .016, POST[1]), (POST[0], AXIS + .012, POST[1])]
for k in range(9):                       # once round
    a = math.radians(140 - 40 * k)
    clip_.append((POST[0] + .0115 * (k + 1) / 9, AXIS + math.sin(a) * .0097, POST[1] + .0097 + math.cos(a) * .0097))
clip_ += through([(.0585, .080, .067), (.055, .062, .075), (.038, .046, .084), (.018, .036, .088), (.0115, .018, .085), (.0100, -.008, .078)], steps=2)[0] + [Vector((.0088, -.0185, .0772)), Vector((.0055, -.0245, .0774)), Vector((0, -.0268, .0775))]
bow.tube(clip_ + [tuple(flip(q)) for q in clip_[-2::-1]], .0055, "nickel", 7, _smooth=True, ends="round")
PIVOT = POST[1] + .0097
bow.tube([(-.069, AXIS, PIVOT), (.069, AXIS, PIVOT)], .0042, "iron", 7)
for s in (-1, 1):
    bow.ball(.0105, (s * .072, AXIS, PIVOT), "bakelite", seg=10, colour="#e8dcc0")

# Thread, wound round pencil and matches both. The nose of a pin lies on it.
THREAD, YARN = .0041, "#dccfae"
hull = [(.0315, ROOF), (-.0315, ROOF), (-.0398, AXIS), (-.0200, AXIS - FLAT), (.0200, AXIS - FLAT), (.0398, AXIS)]


def winding(z0, turns, layer=0):
    """Round and round, from z0 on. The ends go in under it."""
    n, off, one = len(hull), THREAD + layer * .0071, []
    for i, (x, y) in enumerate(hull):
        (x0, y0), (x1, y1) = hull[i - 1], hull[(i + 1) % n]
        ways_ = [(ay / math.hypot(ax, ay), -ax / math.hypot(ax, ay)) for ax, ay in ((x - x0, y - y0), (x1 - x, y1 - y))]
        if y == AXIS:                    # hardly a corner: one bend will do
            m_ = Vector(ways_[0]) + Vector(ways_[1])
            ways_ = [m_ / m_.length_squared * 2]
        one += [(x + w_[0] * off, y + w_[1] * off) for w_ in ways_]
    line_ = [Vector((*one[k % len(one)], z0 + k / len(one) * THREAD * 2)) for k in range(5, 5 + turns * len(one) + 1)]
    dip = lambda q: Vector((q.x * .5, AXIS + (q.y - AXIS) * .5, q.z))
    return [dip(line_[0]), *line_, dip(line_[-1])]


for z0, turns, layer in ((.2480, 3, 0), (.2521, 2, 1), (.2935, 3, 0), (.2976, 2, 1), (-.062, 3, 0)):
    bow.tube(winding(z0, turns, layer), THREAD, "thread", 5, caps=False, _smooth=True, colour=YARN)
for s in (1, -1):                        # and round the bow, close up on either side
    a_, b_ = limb[4], limb[7]
    d_ = (b_ - a_).normalized()
    e_ = d_.cross(UP).normalized()
    u_ = e_.cross(d_)
    coil = [a_ + d_ * THREAD * 2 * k / 8 + (e_ * math.cos(math.tau * k / 8) + u_ * math.sin(math.tau * k / 8)) * (.0084 + THREAD) for k in range(21)]
    coil = [Vector((.034, .134, NOTCH - .018)), *coil, Vector((.034, .120, NOTCH + .017))]
    bow.tube([q if s > 0 else flip(q) for q in coil], THREAD, "thread", 5, caps=False, _smooth=True, colour=YARN)

# The grip: four matches in a bundle, bound, and stuck on with a drop of candle.
RAKE = 14.8
gm = place((0, 0, 0), (RAKE, 0, 0))
for k, (x, z) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
    low = (-.086, -.090, -.083, -.088)[k]
    bow.box((.0214, .070 - low, .0214), gm @ Vector((x * .0108, (.070 + low) / 2, z * .0108)), "matchwood", (RAKE, 0, 0), bevel=.002, colour=("#ffffff", "#f3deb8", "#fff4e0", "#ecd2a2")[k])
bow.lathe([(.0150, -.0650), (.0270, -.0665), (.0325, -.0650), (.0340, -.0610), (.0325, -.0570), (.0322, -.0550), (.0338, -.030), (.0345, 0), (.0330, .028), (.0322, .0400), (.0340, .0440), (.0325, .0485), (.0150, .0490)], (0, 0, 0), "thread", 16, (RAKE, 0, 0), caps=False, colour="#c8963c")
bow.ball(1, gm @ Vector((0, .064, 0)), "wick_wax", (.036, .016, .042), 14, (RAKE * .4, 0, 0), colour="#efe3c8")

ready = r.part("launcher_ready", lq, lrot, turned=True, loose=True, smooth_angle=50, parent=bow)
needle(ready, (0, LOAD, TIP), (0, 0, -1), GLASS, 12)

# Two matches to hang it on, let into the board, and a slice of cork with the rest of the pins.
hang = place(lq, lrot)
rack = r.part("launcher_rack", smooth_angle=50, touch=dict(sounds=["wood_0", "tink_1"], volume=.25, radius=.17, at_local=list(on(LEFT, LS - .56, 1.20, .30)[0])))
for s in (-1, 1):
    i = min(range(len(limb)), key=lambda k: abs(limb[k].x - .088))
    q = limb[i]
    d_ = (limb[i + 1] - limb[i - 1]).normalized()
    down = Vector((d_.z, 0, -d_.x)) * (.008 + .0118)
    at_ = hang @ (q + down if s > 0 else flip(q + down))
    way = Vector((math.sin(math.radians(lyaw)), 0, math.cos(math.radians(lyaw))))
    match(rack, at_ - way * .31, at_ + way * .058, s < 0)
cq, cyaw = on(LEFT, LS - .56, 1.20, .178)
rack.lathe([(.118, 0), (.126, .006), (.128, .050), (.126, .094), (.119, .100), (0, .101)], cq, "popped", 20, (90, cyaw, 0), caps=False, colour="#c99e6e")
cm = place(cq, (0, cyaw, 0))
for x, y, wide_ in ((-.082, -.018, 0), (-.030, .088, 1), (.078, -.048, 1), (.030, -.092, 0), (.010, -.012, 0), (-.092, .040, 1)):   # what makes it look like cork
    rack.lathe([(.011, .1005), (.009, .1018), (0, .1018)], cm @ Vector((x, y, 0)), "bean", 6, (90, cyaw, 0), caps=False, colour="#ffffff", scale=(1, 1, .5) if wide_ else (.45, 1, 1))
SPARE = (((-.055, .045), (-9, 17), "#e6d9b8"), ((.060, .020), (13, 21), "#c8923a"), ((-.020, -.062), (-4, 9), "#b5563c"))
def stuck(at_, lean, deep=.035):
    """Where the point of a pin in the cork is, and which way its head is."""
    a, b = (math.radians(e) for e in lean)
    way = Vector((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)))
    return cm @ (Vector((*at_, .101)) - way * deep), cm.to_3x3() @ way
for at_, lean, c in SPARE:
    needle(rack, *stuck(at_, lean), c)
point, way = stuck((.018, .062), (3, 27))
shot = r.part("launcher_pin", point, (math.degrees(math.asin(way.y)), math.degrees(math.atan2(-way.x, -way.z)), 0), turned=True, loose=True, smooth_angle=50)
needle(shot, (0, 0, 0), (0, 0, -1), GLASS, 12)

# What there is to hit: the tomato that everybody's grandmother had, crown outwards, down at the far end.
TR, TD = .345, .40
FS = math.dist(*wall(FAR)) / 2
tq, tyaw = on(FAR, FS, 1.95, .17)
tm = place(tq, (0, tyaw, 0)) @ place((0, 0, 0), (84, 0, 0))    # its +y comes out into the room, and a little down
tom = r.part("pincushion", solid=True, touch=dict(sounds=["cloth_0", "cloth_1"], volume=.3), smooth_angle=60)


def plump(a, t):
    """A place on it: a round the crown, t from the back (0) to the crown (1)."""
    b = math.pi * (t - .5)
    out = abs(math.cos(b)) ** .72
    pinch = 1 - .115 * (1 - abs(math.sin(a * 4)) ** .62) * min(1, out * 1.6)
    up = TD / 2 * (1 + math.copysign(abs(math.sin(b)) ** .86, b))
    return Vector((math.cos(a) * TR * out * pinch, up - .055 * max(0, 1 - out / .55) ** 1.5 * (t > .5) - .030 * (1 - pinch) / .115 * (t > .5) * out, math.sin(a) * TR * out * pinch))


steps_ = (.16, .35, .48, .60, .71, .81, .895, .96, .9995)
strip(tom, [[tuple(tm @ plump(math.tau * k / 40, t)) for k in range(40)] for t in steps_], "satin", colour="#cc4030")
tom.mesh([tuple(tm @ plump(math.tau * k / 40, .16)) for k in range(40)], [range(40)], "satin", closed=False, colour="#cc4030")
for k in range(8):                       # pulled in with thread
    tom.tube([tm @ ((plump(math.tau * k / 8, t) - Vector((0, TD / 2, 0))) * 1.012 + Vector((0, TD / 2, 0))) for t in steps_[1:-1]], .0062, "thread", 4, caps=False, _smooth=True, colour="#3e6a42")
crown = tm @ plump(0, .9995)
for k in range(6):                       # a star of felt
    a = math.tau * (k + .5) / 6 + .12
    rows_ = []
    for t, wd in ((0, .030), (.35, .044), (.7, .030), (1, .002)):
        rad = .012 + .150 * t
        b_ = next((e / 200 for e in range(200, 100, -1) if math.hypot(*plump(a, e / 200).xz) >= rad), .8)
        for s in (-1, 0, 1):
            q = plump(a, b_)
            rows_.append(Vector((math.cos(a) * rad - math.sin(a) * wd * s, q.y + .011 + .010 * t + (.003 if s == 0 else 0), math.sin(a) * rad + math.cos(a) * wd * s)))
    tom.sheet(lambda u, v, g=rows_: tuple(tm @ g[round(v * 3) * 3 + round(u * 2)]), 2, 3, "fluff", thick=.007, colour="#4d7a45")
tom.ball(.026, crown + tm.to_3x3() @ Vector((0, .016, 0)), "fluff", (1, 1, .7), 10, colour="#3f6a3c")
# Its loop, its nail, and the strawberry, which is for sharpening.
top_q = Vector(on(FAR, FS + .02, 2.44, SEE + .20)[0])
nail(nails, top_q + Vector((0, .015, 0)), Vector(on(FAR, FS + .02, 2.42, -.10)[0]), .017)
high = max((math.pi / 2, -math.pi / 2), key=lambda a: (tm @ plump(a, .42)).y)
rim = [tm @ plump(high + d, .42) for d in (-.22, .22)]
tom.curve([rim[0] - Vector((0, .02, 0)), rim[0].lerp(top_q, .55), top_q + Vector((-.026 if rim[0].x < rim[1].x else .026, .012, 0)), top_q + Vector((0, .040, 0)), top_q + Vector((.026 if rim[0].x < rim[1].x else -.026, .012, 0)), rim[1].lerp(top_q, .55), rim[1] - Vector((0, .02, 0))], .0085, "thread", 5, 2, colour="#3e6a42")
berry = tm @ plump(high + math.pi + .40, .42)
tom.tube([berry + Vector((0, .03, 0)), berry - Vector((0, .085, 0))], .0062, "thread", 5, caps=False, colour="#3e6a42")
tom.lathe([(0, -.265), (.012, -.260), (.034, -.225), (.054, -.180), (.062, -.140), (.054, -.110), (.030, -.096), (0, -.092)], berry, "satin", 12, caps=False, colour="#cc4030")
cap = lambda rad, y: [tuple(berry + Vector((math.cos(math.tau * k / 12) * rad[k % 2], y[k % 2], math.sin(math.tau * k / 12) * rad[k % 2]))) for k in range(12)]
strip(tom, [cap((.071, .0625), (-.152, -.114)), cap((.0605, .0605), (-.107, -.107)), cap((.036, .036), (-.091, -.091)), cap((.0005, .0005), (-.084, -.084))], "fluff", colour="#4d7a45")
needles = ((1.15, .84, .10), (2.75, .72, -.12), (4.45, .80, .16), (5.60, .66, .05))
for (a, t, skew), c in zip(needles, ("#e6d9b8", "#c8923a", "#5b7f4a", "#e6d9b8")):
    q = plump(a, t)
    n_ = (plump(a + .05, t) - plump(a - .05, t)).cross(plump(a, t + .02) - plump(a, t - .02)).normalized()
    n_ = n_ if n_.dot(q - Vector((0, TD * .4, 0))) > 0 else -n_
    n_ = (n_ + Vector((skew, .55, -skew))).normalized()
    needle(tom, tm @ (q - n_ * .13), tm.to_3x3() @ n_, c)
# To one side of it a bit of a lolly stick on two nails, with whatever glass has rolled under the skirting. To the other a
# button on a thread. Neither is there for any reason but the pins.
GLASSY = dict(alpha=.55, gloss=.96)
r.mat("bead_glass", "#ffffff", shader="Glass", **GLASSY)
LY = 1.605
gm = place(on(FAR, FS + .80, LY)[0], (0, tyaw, 0))
stick_ = r.part("ledge", smooth_angle=50)
stick_.box((.86, .022, .19), gm @ Vector((0, 0, .205)), "matchwood", (0, tyaw, 0), bevel=.006, spin_uv=True)
stick_.cyl(.095, .019, gm @ Vector((-.43, -.0095, .205)), "matchwood", seg=16)
for x in (-.27, .26):
    nail(stick_, gm @ Vector((x, -.027, .335)), gm @ Vector((x, -.031, -.1)), .015)


def round_jag(p, mat, prof, seg, own, colour, low, high):
    """The bottom of a round glass thing, as far up as it still goes. prof: height to radius."""
    top = [own.uniform(low, high) for _ in range(seg)]
    for way in (1, -1):
        p.sheet(lambda u, v: (math.cos(math.tau * u * -way) * prof(v * top[round(u * seg * way) % seg]), .001 + v * top[round(u * seg * way) % seg], math.sin(math.tau * u * -way) * prof(v * top[round(u * seg * way) % seg])), seg, 2, mat, colour=colour)


for k, (x, rad, c) in enumerate(((-.32, .074, "#4fb0c8"), (-.12, .060, "#e0a23c"), (.09, .082, "#c8506a"))):
    own, at_ = random.Random(k), gm @ Vector((x, .0, .205))
    b = r.part("bead", at_, (0, 40 * k, 0), loose=True, shatter=dict(open=True, count=20, blow=1.4, broken="bead_broken" + ("", "_2", "_3")[k], shardcolour=c))
    b.lathe([(.020, .10 * rad), (.45 * rad, 0), (.86 * rad, .42 * rad), (rad, .88 * rad), (.86 * rad, 1.34 * rad), (.45 * rad, 1.76 * rad), (.020, 1.66 * rad), (.020, .10 * rad)], (0, 0, 0), "bead_glass", 20, caps=False, colour=c)
    b = r.part("bead_broken", at_, loose=True)
    round_jag(b, "bead_glass", lambda y, rad=rad: math.sqrt(max(0, rad * rad - (y - .88 * rad) ** 2)), 9, own, c, .45 * rad, 1.5 * rad)
    slivers(b, (0, 0, .03), (.085, .045), 6, "bead_glass", own, .026, .005, colour=c)
own, at_ = random.Random(9), gm @ Vector((.31, 0, .200))
b = r.part("vial", at_, loose=True, shatter=dict(open=True, count=26, blow=1.4, broken="vial_broken", shardcolour="#cfe6d8"))
b.lathe([(0, .012), (.044, .012), (.044, .20), (.020, .235), (.020, .262), (.027, .268), (.027, .276), (.024, .280), (.031, .280), (.034, .270), (.028, .258), (.028, .236), (.054, .205), (.054, .008), (.046, 0), (0, 0)][::-1], (0, 0, 0), "bead_glass", 20, caps=False, colour="#cfe6d8")
b.lathe([(0, .012), (.043, .013), (.043, .085), (0, .085)][::-1], (0, 0, 0), "bakelite", 20, caps=False, colour="#a8702a")
b.lathe([(.019, .225), (.0195, .28), (.029, .30), (.028, .325), (0, .327)], (0, 0, 0), "popped", 9, caps=False, colour="#c99e6e")
b = r.part("vial_broken", at_, loose=True)
round_jag(b, "bead_glass", lambda y: .054, 9, own, "#cfe6d8", .03, .13)
b.lathe([(0, .0025), (.075, .0025), (.10, .001)][::-1], (.02, 0, .0), "bakelite", 14, caps=False, colour="#a8702a", wobble=.12)  # and what was in it
b.lathe([(0, 0), (.019, .001), (.0195, .055), (.029, .075), (.028, .10), (0, .102)], (-.10, .0285, .05), "popped", 10, (90, 60, 0), caps=False, colour="#c99e6e")
slivers(b, (0, .003, .03), (.09, .05), 7, "bead_glass", own, .032, .006, colour="#cfe6d8")

bm_ = place(on(FAR, FS - .78, 2.62, .27)[0], (0, tyaw, 0))
nail(nails, bm_ @ Vector((0, .012, .06)), bm_ @ Vector((0, -.010, -.3)), .016)
b = r.part("target", bm_ @ Vector((0, 0, 0)), (0, tyaw, 0), swing=dict(sounds=["plate_0", "plate_1", "tink_1"], volume=.5, stiffness=9, damping=.6, push=60, limit=50))
button(b, (0, -.50, -.02), .19, "#e4d6b4", (90, 0, 0), .04)
for s in (-1, 1):
    b.tube([(s * .012, .012, 0), (s * .030, -.30, .012), (s * .19 * .17, -.50 + .19 * .17, .008), (s * .19 * .17, -.50 + .19 * .17, -.03)], .006, "thread", 5, colour="#b5563c")

# What a leaf leaves, and popcorn, which was never far from it.
b = r.part("leaf_ash", loose=True)
gone_ = lambda v: .74 * (1 + .30 * noise.noise(Vector((v * 9, 3, 1))))  # it keeps its shape until somebody breathes on it
b.sheet(lambda u, v: Vector(leafy(.5 + (u - .5) * gone_(v), .03 + .86 * v)) + Vector((0, .022 * abs(u - .5) * 2 * (1 + noise.noise(Vector((u * 4, v * 9, 2)))), 0)), 6, 16, "dry_leaf", thick=.003, colour=lambda q: mix("#1d1917", "#8f8a85", max(0, min(1, .45 + 1.5 * noise.noise(q * 13)))))
b.tube([lm_ @ Vector((0, .016 + .035 * (v - .4) ** 2 * 4, (v - .5) * .66)) for v in (-.18, 0, .3, .55)], [.008, .008, .006, .002], "dry_leaf", 5, colour="#17120f")
for v, s in ((.05, 1), (.14, -1), (.26, 1), (.36, -1)):
    b.tube([lm_ @ Vector((0, .018 + .14 * (v - .4) ** 2, (v - .5) * .66)), lm_ @ Vector((s * .10, .030, (v - .40) * .66))], [.004, .0012], "dry_leaf", 3, colour="#17120f")
b = r.part("popcorn_burnt", (.70, 0, 14.25), loose=True, smooth_angle=60)
for k, (x, y, z, rad) in enumerate(((0, .13, 0, .15), (.13, .10, .08, .11), (-.12, .10, .09, .115), (.02, .09, -.14, .11), (-.09, .21, -.04, .09), (.08, .22, .03, .09), (.27, .045, -.06, .055), (-.22, .040, -.14, .05))):
    b.rock(rad, (x, y, z), "popped", (1, .92, 1), .3, 2 if k < 6 else 1, colour=lambda q: mix("#0f0c0a", "#5a3a1c", max(0, min(1, .25 + 1.5 * noise.noise(q * 11)))))

# What the string of lights sends into the corners where these are.
r.light((-.42, 2.05, 11.15), "#ffd2a0", .55, 2.6, bulb=.12)
r.light((.10, 2.35, 14.75), "#ffd2a0", .6, 2.6, bulb=.12)
# There is no front door, so whoever wants to be alone in here does it by the kitchen hole.
lock_, lyaw_ = on(NEAR, HOLES["kitchen"][1] + .86, 1.18, .182)
r.spot("lock", lock_, (0, lyaw_, 0))
r.save()
