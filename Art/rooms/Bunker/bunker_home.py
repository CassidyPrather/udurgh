"""Where she lives: a bunk in the wall, a sofa out of two cars, a wall of screens, a bench, noodles, and things that are alive.

W(k, s) is a place on wall k of HOME, s metres along it: z comes into the room, and x is to the left of whoever faces the wall."""
from bunker_base import *
from bunker_shell import HOME
from shell import along
import furniture as f


def W(k, s, y=0.0, z=0.0):
    x, zz, yaw = along(HOME[k], HOME[(k + 1) % 6], s)
    return place((x, y, zz), (0, yaw, 0)) @ Matrix.Translation((0, 0, z))


IRON_ = worn(grey(.42), 4, .8, 1.15, 3)
wood = worn("#a07a4c", 3, .75, 1.12, 3)
woodd = worn("#6e4f30", 3, .75, 1.12, 7)
drab = worn("#66726a", 2.5, .8, 1.1, 2)
darkp = worn("#3a4340", 2.5, .8, 1.15, 5)
VINYL, TAN = "#7d5a3a", "#a5713f"


def pad(p, m, w, h, thick, ribs, tone, mat="hide", back=True, across=3, piping=None):
    """Upholstery: w by h in the xy of m, fat towards z, sewn into ribs that run up it. Its back is flat."""
    n = ribs * across
    rows = []
    for j, (e, fat, in_) in enumerate(((0, .22, .020), (.012, .62, .004), (.045, .95, 0), (.5, 1, 0), (.955, .95, 0), (.988, .62, .004), (1, .22, .020))):
        half = w / 2 - in_
        ring = [m @ V(-half + .012, (e - .5) * h, 0)]
        for i in range(n + 1):
            u = i / n
            s = (u * ribs) % 1 if 0 < i < n else 0
            sew = 1 - (.30 if fat > .9 else .16) * (1 - math.sqrt(clamp(1 - (2 * s - 1) ** 2))) if 0 < i < n else .50
            z = thick * fat * sew + .004 * n3((u * 5, e * 4, m.translation.x), 1, ribs) * fat
            ring.append(m @ V((2 * u - 1) * half, (e - .5) * h, max(.004, z)))
        ring.append(m @ V(half - .012, (e - .5) * h, 0))
        rows.append([tuple(q) for q in ring])
    p.loft(rows, mat, colour=tone)


def up_pad(at, rot):
    return place(at, rot) @ Matrix.Rotation(math.radians(-90), 4, "X")


def folds(p, m, w, h, tone, deep=.03, count=5, seed=1, mat="wool", nu=30, nv=6, lift=0):
    """Cloth that hangs: x across, y down from the top, in folds that open downwards."""
    def at(u, v):
        a = u * count * TAU + n3((u * 3, v, 0), 1, seed) * 1.6
        return m @ V((u - .5) * w * (1 + .04 * v * sin(a * .5)), -v * h + lift * sin(a) * v, deep * (.45 + .55 * v) * sin(a) + .012 * n3((u * 6, v * 2, seed), 1))
    p.sheet(at, nu, nv, mat, both=False, thick=.006, uv_scale=(w * 1.5 / .8, h / .8), colour=tone)


# -- the bunk -------------------------------------------------------------------------------------------------------------------
BM = W(4, 1.79)
bunk = r.part("bunk", *on(BM, (0, 0, 0)), smooth_angle=40, lm=1.6)
X, Y0, Y1, D = 1.07, .42, 1.62, .98
mid = V(0, 1, -.4)
cream = worn("#b9b29a", 2, .82, 1.08, 1)
BX, B0, B1 = X - .006, Y0 + .006, Y1 - .006      # its lining, clear of the concrete behind
BC = [(-BX, B0), (BX, B0), (BX, B1), (-BX, B1)]
inward(bunk, [[(x, y, -D + .006) for x, y in BC]] + [[(*a, -D + .006), (*b, -D + .006), (*b, 0), (*a, 0)] for a, b in zip(BC, BC[1:] + BC[:1])], "enamel", mid, colour=cream)
# A steel mouth round the hole, with a lip that keeps the mattress in.
mouth = BM.inverted() @ BM @ Matrix.Translation((0, (Y0 + Y1) / 2, .026))
ring_plate(bunk, corners(2 * X + .16, Y1 - Y0 + .16, .05, 3), corners(2 * X - .02, Y1 - Y0 - .02, .10, 5), mouth, .030, "enamel", .006, colour=drab)
for i in range(9):
    for y in (Y0 - .045, Y1 + .045):
        bolt(bunk, (-X + .06 + i * (2 * X - .12) / 8, y, .026), (0, 0, 1), .011, washer=False)
for x in (-.36, .36):
    bunk.box((.04, Y1 - Y0, .025), (x, (Y0 + Y1) / 2, -D + .012), "enamel", bevel=.005, colour=cream)
bunk.box((2 * X - .02, .15, .035), (0, Y0 + .075, -.018), "enamel", bevel=.010, colour=drab)
bunk.box((2 * X - .04, .17, D - .06), (0, Y0 + .100, -.51), "hide", bevel=.045, segments=3, colour="#c9c3b4")
MT = Y0 + .185


def lie(u, v):
    """A blanket somebody got out from under and pulled straight again, nearly."""
    x, z = lerp(-.30, X - .025, u), lerp(-D + .02, .0, v)
    rise = .012 + .016 * n3((x * 3.2, z * 3.2, 0), 1, 4) + .012 * n3((x * 8, z * 6, 0), 1, 2) + .055 * smooth(1 - (x + .30) / .16) * (.6 + .5 * sin(z * 9))
    if v > .82:
        k = (v - .82) / .18
        return V(x, MT + rise * (1 - k) + .012 - .010 * k, lerp(-D + .02, .0, .82) + (.0 + lerp(0, .165, k)))
    return V(x, MT + rise + .006, z)


bunk.sheet(lie, 19, 10, "wool", thick=.012, uv_scale=(1.4 / .8, 1.0 / .8), colour=grey(1.05), spin_uv=0)
f.cushion(bunk, (-.78, MT + .070, -.52), .52, "soft", (0, 90, 0), .40)
f.cushion(bunk, (-.93, MT + .20, -.50), .46, "soft", (58, 90, 0), .36)
r.spot("seat", on(BM, (.10, MT + .05, -.48))[0], (0, turn_of(BM)[1] - 90, 0), name="bunk_seat", lie=True, text="Lie down", size=[.8, .3, 1.9])
bunk.box((.86, .022, .17), (.58, 1.27, -D + .10), "enamel", bevel=.005, colour=wood)                                      # a shelf, with what is read here
for x in (.24, .92):
    bunk.box((.02, .10, .14), (x, 1.21, -D + .085), "enamel", bevel=.004, colour=drab)
f.books(bunk, (.38, 1.281, -D + .095), .32, "paint", rng, 0, h=.19, d=.13)
bunk.lathe([(.040, 0), (.045, .005), (.050, .085), (.046, .088), (.043, .07), (0, .07)], (.80, 1.281, -D + .10), "enamel", 20, caps=False, colour=RUST)
for i in range(7):                               # a small thing with fat leaves
    a, o = i * 2.4, .010 + .0022 * i
    bunk.ball(.013, (.80 + o * cos(a) * 1.6, 1.36 + .028 - i * .003, -D + .10 + o * sin(a) * 1.6), "leaf", (1, 1.9, 1), 8, (sin(a) * 38, 0, -cos(a) * 38), colour=grey(1.2))
glow_ = r.part("bunk_light", *on(BM, (-.985, 1.36, -.52)), smooth_angle=45, lamp=dict(bulb="sodium", light=dict(at=[.20, -.12, .14], colour="#ffb066", power=.9, reach=2.8), tough=True))
glow_.lathe([(.055, 0), (.055, .015), (.02, .02)], (-.082, 0, 0), "enamel", 20, stand((1, 0, 0)), caps=False, colour=drab)
glow_.tube([(-.07, 0, 0), (-.02, .02, 0), (.0, .055, 0)], .009, "bare_metal", seg=8, _smooth=True)
glow_.lathe([(.062, -.075), (.060, -.070), (.030, .0), (.018, .012), (0, .014)], (.02, .052, 0), "enamel", 24, stand((-.5, .85, 0)), caps=False, colour=ORANGE)
glow_.lathe([(0, .0), (.026, .008), (.024, .03), (.012, .045)][::1], (.055, -.012, 0), "sodium", 16, stand((-.5, .85, 0)), caps=False)
ptr = Matrix.Translation((0, 1.10, -D + .0105))
bunk.card(.36, .54, tuple(ptr.translation), "prints", (0, 0, 1.5), uv_box=POSTER[0])
for x, y in ((-.15, .24), (.15, .24), (-.16, -.24), (.15, -.25)):
    bunk.box((.05, .018, .0015), tuple(ptr @ V(x, y, .0015)), "moulded", (0, 0, 40 if x * y < 0 else -40), bevel=0, colour="#8b8f86")
cur = r.part("bunk_curtain", *on(BM, (.96, Y1 + .15, .075)), swing=dict(sounds=["cloth_0", "cloth_2"], volume=.35, limit=9, stiffness=14, damping=1.4, push=20, size=[.5, 1.3, .16], at_local=[0, -.65, 0]), smooth_angle=70)
folds(cur, place((0, 0, 0)), .50, 1.36, worn("#b05f2c", 2, .85, 1.08, 3), .030, 6, 2, nu=36, nv=4)
for i in range(7):
    cur.tube([V(-.23 + i * .077, .022 + .016 * cos(a), .0 + .016 * sin(a)) for a in [TAU * j / 10 for j in range(11)]], .0028, "bare_metal", seg=5, _smooth=True)
bunk.tube([(-1.16, Y1 + .175, .075), (1.24, Y1 + .175, .075)], .0095, "bare_metal", seg=10)
for x in (-1.14, 0.1, 1.22):
    bunk.tube([(x, Y1 + .175, .075), (x, Y1 + .175, 0)], .008, "bare_metal", seg=8)
    bunk.lathe([(.022, 0), (.022, .006), (0, .008)], (x, Y1 + .175, 0), "bare_metal", 14, stand((0, 0, 1)), caps=False)
# Somebody knitted this: two ears, one of them tired.
bun = r.part("knitted_rabbit", *on(BM, (-.62, MT + .035, -.20), (0, 40, 0)), smooth_angle=80, turned=True, loose=True, grab=dict(name="Knitted rabbit", mass=.12, sounds=["cloth_1"], volume=.3, lands="soft"))
kn = grey(1.5)
bun.ball(.060, (0, .055, 0), "wool", (1, 1.1, .92), 16, colour=kn)
bun.ball(.046, (0, .150, .008), "wool", (1, .95, .95), 16, colour=kn)
bun.loft([[tuple(place((-.020, .185, 0), (0, 0, 8)) @ V(.016 * w * cos(a), y, .008 * w * sin(a))) for a in [TAU * j / 10 for j in range(10)]] for y, w in ((-.01, .7), (.02, 1), (.06, 1.1), (.09, .8), (.102, .2))], "wool", colour=kn)
bun.loft([[tuple(place((.022, .182, 0), (0, 0, -20)) @ V(.016 * w * cos(a) + x, y, .008 * w * sin(a))) for a in [TAU * j / 10 for j in range(10)]] for y, x, w in ((-.01, 0, .7), (.03, 0, 1), (.055, .010, 1.1), (.058, .040, 1.05), (.035, .062, .8), (.025, .066, .2))], "wool", colour=kn)
for s in (-1, 1):
    bun.ball(.0055, (s * .018, .158, .049), "moulded", seg=8, colour=BLACKISH)
    bun.ball(.022, (s * .036, .016, .040), "wool", (.8, .8, 1.5), 12, colour=kn)
    bun.ball(.017, (s * .056, .082, .020), "wool", (.8, 1.6, .8), 10, (0, 0, s * 22), colour=kn)
bun.ball(.006, (0, .146, .053), "wool", (1.3, .8, .7), 8, colour=times(ORANGE, 1.2))
rub_edges(bunk, "enamel")

# -- the sofa ----------------------------------------------------------------------------------------------------------------------
SM = place((-.42, 0, 7.42), (0, 5, 0))
sofa = r.part("sofa", *on(SM, (0, 0, 0)), solid=True, smooth_angle=42, lm=1.4, seat=dict(at_local=[-.42, .44, .06], text="Sit"), touch=dict(sounds=["creak_1", "cloth_3"], volume=.3))
SW_, SEAT = 1.86, .40
for z in (-.30, .30):                            # the frame: square tube, welded by somebody who can
    sofa.box((SW_, .045, .045), (0, .16, z), "enamel", bevel=.006, colour=darkp)
for x in (-SW_ / 2 + .02, 0, SW_ / 2 - .02):
    sofa.box((.045, .045, .56), (x, .16, 0), "enamel", bevel=.006, colour=darkp)
for x in (-SW_ / 2 + .02, SW_ / 2 - .02):
    for z in (-.30, .30):
        sofa.box((.045, .16, .045), (x, .08, z), "enamel", bevel=.006, colour=darkp)
        sofa.lathe([(.035, 0), (.035, .008), (.02, .012)], (x, 0, z), "tyre", 14, colour=grey(.4))
        weld(sofa, [(x - .024, .137, z + .023), (x + .024, .137, z + .023)], .004, "bare_metal", grey(.6), step=.01)
    sofa.box((.045, .46, .045), (x, .40, .30), "enamel", bevel=.006, colour=darkp)
    sofa.box((.045, .46, .045), (x, .40, -.30), "enamel", bevel=.006, colour=darkp)
    sofa.box((.11, .035, .74), (x, .645, .0), "enamel", bevel=.012, segments=2, colour=wood)
van = worn(TAN, 2.2, .82, 1.1, 2)
for i, x in enumerate((-.585, 0, .585)):
    pad(sofa, up_pad((x, SEAT - .11, .045), (-5, 0, 0)), .58, .62, .155, 5, van, piping="#4a2f1c")
    sofa.box((.572, .12, .60), (x, SEAT - .165, .04), "hide", (-5, 0, 0), bevel=.03, segments=2, colour=van)
    pad(sofa, place((x, .725, -.300), (-14, 0, 0)), .58, .60, .135, 5, van, piping="#4a2f1c")
    sofa.box((.572, .59, .10), (x, .715, -.345), "hide", (-14, 0, 0), bevel=.03, segments=2, colour=van)
    if i != 1:                                   # head rests on two rods each
        for dx in (-.07, .07):
            sofa.tube([(x + dx, .97, -.385), (x + dx, 1.07, -.405)], .006, "bare_metal", seg=7)
        sofa.box((.27, .155, .10), (x, 1.125, -.405), "hide", (-10, 0, 0), bevel=.045, segments=3, colour=van)
for x in (-.294, .294):                          # the buckles of belts that nobody wears
    sofa.box((.036, .062, .020), (x, SEAT + .035, -.155), "moulded", (-20, 0, 0), bevel=.006, colour=BLACKISH)
    sofa.box((.024, .018, .021), (x, SEAT + .058, -.147), "moulded", (-20, 0, 0), bevel=.003, colour=ORANGE)


_b, _p, _s = place((0, .715, -.345), (-14, 0, 0)), place((0, .725, -.300), (-14, 0, 0)), up_pad((0, SEAT - .11, .045), (-5, 0, 0))
RUN = through([_b @ V(0, -.20, -.066), _b @ V(0, .05, -.064), _b @ V(0, .25, -.064), _b @ V(0, .318, -.030), _p @ V(0, .325, .045), _p @ V(0, .285, .135), _p @ V(0, .10, .152), _p @ V(0, -.13, .154), _s @ V(0, .08, .176), _s @ V(0, -.08, .170), _s @ V(0, -.20, .168)], 0, 2)[0]


def throw(u, v):
    """A blanket over the back in the middle: up behind, over, down the front and on to the seat."""
    k = v * (len(RUN) - 1)
    i = min(int(k), len(RUN) - 2)
    q = RUN[i].lerp(RUN[i + 1], k - i)
    return V(lerp(-.25, .23, u) + .03 * n3((u, v * 3, 0), 1.3, 7), q.y + .005 * (1 + n3((u * 4, v * 5, 0), 1, 3)), q.z + .006 * n3((u * 5, v * 3, 1), 1, 6))


sofa.sheet(throw, 6, len(RUN) - 1, "wool", thick=.010, uv_scale=(.48 / .8, 1.75 / .8), uv_at=(0, .1), colour=grey(1.15))
f.cushion(sofa, (-.70, SEAT + .22, -.09), .42, "soft", (74, 6, 14), .42)
f.cushion(sofa, (-.36, SEAT + .20, -.05), .38, "velvet_green", (70, -10, -8), .42)
r.spot("seat", on(SM, (.30, .44, .06))[0], (0, 5, 0), name="sofa_seat_2", text="Sit", size=[.55, .25, .55])

# The seat of a fast car, on the foot of something from an office. It turns if nobody watches; not while one sits in it.
AM = place((-2.55, 0, 8.55), (0, 52, 0))
buc = r.part("bucket_seat", *on(AM, (0, 0, 0)), smooth_angle=45, seat=dict(at_local=[0, .46, .02], text="Sit"), touch=dict(sounds=["creak_0", "cloth_1"], volume=.3))
for i in range(5):
    a = TAU * i / 5
    buc.tube([(.03 * sin(a), .115, .03 * cos(a)), (.20 * sin(a), .085, .20 * cos(a)), (.29 * sin(a), .07, .29 * cos(a))], [.026, .020, .016], "bare_metal", seg=8, colour=grey(.6))
    buc.lathe([(.012, -.012), (.030, -.012), (.034, -.006), (.034, .006), (.030, .012), (.012, .012)], (.29 * sin(a), .034, .29 * cos(a)), "tyre", 14, stand((cos(a + 1), 0, -sin(a + 1))), colour=grey(.35))
    buc.tube([(.29 * sin(a), .034, .29 * cos(a)), (.29 * sin(a), .075, .29 * cos(a))], .009, "bare_metal", seg=6)
buc.tube([(0, .10, 0), (0, .31, 0)], .026, "bare_metal", seg=14, colour=grey(.7))
buc.box((.30, .03, .30), (0, .315, 0), "enamel", bevel=.008, colour=darkp)
blk, og = worn("#3a3d3e", 3, .85, 1.15, 1), worn(ORANGE, 3, .85, 1.08, 1)
pad(buc, up_pad((0, .355, .03), (-7, 0, 0)), .36, .50, .085, 4, og)
buc.box((.42, .07, .52), (0, .345, .02), "hide", (-7, 0, 0), bevel=.03, segments=3, colour=blk)
pad(buc, place((0, .72, -.205), (-17, 0, 0)), .33, .58, .070, 4, og)
buc.loft([[tuple(place((0, .40, -.20), (-17, 0, 0)) @ V(x * w, y, z)) for x, z in ((-1, .02), (-.85, -.06), (.85, -.06), (1, .02), (.85, .0), (-.85, .0))] for y, w in ((-.03, .20), (.10, .245), (.42, .255), (.58, .19), (.74, .14), (.80, .11))], "hide", colour=blk)
for s in (-1, 1):                                # wings that hold one in corners
    buc.loft([[tuple(place((s * .205, .345, .02), (-7, 0, 0)) @ V(.040 * w * cos(a), .03 + .055 * w * sin(a) * 1.1, z)) for a in [TAU * j / 10 for j in range(10)]] for z, w in ((-.24, .5), (-.18, .95), (.10, 1), (.21, .8), (.26, .3))], "hide", colour=blk)
    buc.loft([[tuple(place((s * .20, .40, -.19), (-17, 0, 0)) @ V(.036 * w * cos(a), y, .03 + .055 * w * sin(a))) for a in [TAU * j / 10 for j in range(10)]] for y, w in ((.03, .4), (.10, .95), (.36, 1.05), (.50, .8), (.56, .3))], "hide", colour=blk)
    buc.box((.055, .030, .012), tuple(place((s * .065, 1.01, -.345), (-17, 0, 0)) @ V(0, 0, .03)), "moulded", (-17, 0, 0), bevel=.005, colour=BLACKISH)

# -- the low table ----------------------------------------------------------------------------------------------------------------------
LM = place((-.52, 0, 8.72), (0, -4, 0))
low = r.part("low_table", *on(LM, (0, 0, 0)), solid=True, smooth_angle=36, lm=1.3)
for z in (-.24, 0, .24):                         # half a pallet, sanded, with a plate of steel let in
    low.box((1.12, .024, .20), (0, .345, z), "enamel", bevel=.005, colour=worn("#a07a4c", 3, .7, 1.12, z * 9))
for x in (-.46, 0, .46):
    low.box((.09, .085, .68), (x, .290, 0), "enamel", bevel=.006, colour=woodd)
    for z in (-.24, .24):
        low.box((.075, .245, .075), (x, .1235, z), "enamel", bevel=.006, colour=woodd) if x else None
        for dx in (-.02, .02):
            low.lathe([(.005, 0), (.004, .0015), (0, .002)], (x + dx, .357, z), "bare_metal", 8, caps=False, colour=grey(.6))
low.box((.74, .004, .40), (.02, .3595, .0), "bare_metal", bevel=.001, colour=grey(.75))
LT_ = .362


def bowl(p, at, rad=.075, tone=CREAM, full=0, plain=False):
    """A bowl for noodles, with a foot. full: 0 to 2, how much is left. plain: one of a pile on a shelf."""
    x, y, z = at
    k = rad / .075
    if plain:
        p.lathe([(.036 * k, .0), (.036 * k, .010 * k), (.058 * k, .028 * k), (.075 * k, .070 * k), (.069 * k, .066 * k), (.050 * k, .028 * k), (0, .014 * k)], at, "moulded", 20, caps=False, colour=tone)
        return
    p.lathe([(.030 * k, .004), (.034 * k, .0), (.036 * k, .0), (.036 * k, .010 * k), (.058 * k, .028 * k), (.073 * k, .058 * k), (.075 * k, .070 * k), (.0725 * k, .0705 * k), (.069 * k, .058 * k), (.054 * k, .030 * k), (.030 * k, .014 * k), (0, .012 * k)], at, "moulded", 26, caps=False, colour=tone)
    p.lathe([(.0762 * k, .061 * k), (.0768 * k, .066 * k), (.0760 * k, .0700 * k)], at, "moulded", 26, caps=False, colour=ORANGE)
    if full:
        h = (.036, .052)[full - 1] * k
        rr = (.060, .067)[full - 1] * k
        p.lathe([(rr, h), (0, h + .001)], at, "moulded", 24, caps=False, colour="#8a4a1e")
        own = __import__("random").Random(int(x * 1000) + full)
        for i in range(12 if full == 2 else 7):  # noodles, each in its own loop
            a, q = own.uniform(0, TAU), own.uniform(.1, .62) * rr
            cx, cz, b, rx, rz = x + q * cos(a), z + q * sin(a), own.uniform(0, TAU), own.uniform(.010, .024) * k, own.uniform(.006, .016) * k
            hh = y + h + .001 + .006 * own.random()
            pts = [(cx + rx * cos(t) * cos(b) - rz * sin(t) * sin(b), hh + .003 * sin(t * 2 + i), cz + rx * cos(t) * sin(b) + rz * sin(t) * cos(b)) for t in [TAU * j / 7 * .86 for j in range(8)]]
            p.tube(pts, .0024 * k, "moulded", seg=4, _smooth=True, colour=mix("#e8c37a", "#d9a850", own.random()))
        if full == 2:
            p.lathe([(.017, 0), (.0165, .003), (0, .0045)], (x + .026, y + h + .006, z - .020), "moulded", 14, (6, 0, 8), colour="#f2ede0")
            p.ball(.0095, (x + .026, y + h + .010, z - .020), "moulded", (1, .5, 1), 10, colour="#e8902c")
            for j in range(7):
                p.lathe([(.0045, 0), (.0045, .004), (.003, .004), (.003, 0)], (x - .030 + own.uniform(-.018, .018), y + h + .006, z + .018 + own.uniform(-.018, .018)), "moulded", 7, (own.uniform(-40, 40), 0, own.uniform(-40, 40)), caps=False, colour="#6fae4a")


def sticks(p, a, b):
    p.tube([a, b], [.0035, .0022], "enamel", seg=6, colour="#2a1a12")


for k, q in enumerate(((-.14, LT_, .06),)):
    A, B = on(LM, q)
    p = r.part("noodles", A, B, smooth_angle=50, edible=dict(stages=["noodles_half", "noodles_gone"], returns=40, hot=True, name="Noodles", crumbs="drops"))
    bowl(p, (0, 0, 0), .082, "#33413e", 2)
    p2 = spare("noodles_half", A, B, smooth_angle=50)
    bowl(p2, (0, 0, 0), .082, "#33413e", 1)
    p3 = spare("noodles_gone", A, B, smooth_angle=50)
    bowl(p3, (0, 0, 0), .082, "#33413e", 0)
low.box((.10, .006, .030), (-.02, LT_ + .003, .08), "enamel", (0, 70, 0), bevel=.002, colour=woodd)
sticks(low, (-.045, LT_ + .010, .0), (-.030, LT_ + .0035, .20))
sticks(low, (-.030, LT_ + .010, .0), (-.008, LT_ + .0035, .20))
CAN = [("#d8742a", "#e4ddca"), ("#2f5a50", "#62d6bd"), ("#c9c3ae", "#23282a")]


def can(p, at, k=0, rot=(0, 0, 0), open_=True, crushed=False, seg=12):
    a, b = CAN[k % 3]
    m = place(at, rot)
    q = tuple(m.translation)
    if crushed:
        p.loft([[tuple(m @ V(.033 * s * cos(t) * (1 - .25 * sin(j * 2.2)), y, .033 * s * sin(t) * (1 + .15 * sin(j * 3)))) for t in [TAU * i / 14 for i in range(14)]] for j, (y, s) in enumerate(((0, .75), (.006, 1), (.022, .95), (.034, .72), (.048, 1.02), (.056, .78)))], "enamel", soft=False, colour=a)
        return
    p.lathe([(.022, .004), (.024, 0), (.026, .001), (.033, .010), (.033, .040)], q, "enamel", seg, rot, caps=False, colour=a)
    p.lathe([(.0331, .040), (.0333, .0405), (.0333, .078), (.0331, .0785)], q, "enamel", seg, rot, caps=False, colour=b)
    p.lathe([(.033, .078), (.033, .100), (.027, .112), (.027, .116), (.0255, .1165), (.0245, .112), (0, .112)], q, "enamel", seg, rot, caps=False, colour=a)
    if open_:
        o = m @ V(0, .1127, .010)
        p.lathe([(.009, 0), (0, .0001)], tuple(o), "moulded", 12, rot, caps=False, colour="#0b0b0b", scale=(1, 1, .8))
    o = m @ V(0, .1135, -.006)
    p.box((.012, .0015, .020), tuple(o), "bare_metal", rot, bevel=.0005)


can(low, (.33, LT_, .09), 2, (0, 70, 0))
for k, (x, z) in enumerate(((.20, -.12),)):
    A, B = on(LM, (x, LT_, z), (0, 40 * k, 0))
    p = r.part("can", A, B, smooth_angle=40, edible=dict(drink=True, cold=True, stages=["can_empty" + ("_2" if k else "")], returns=45, name=("Orange soda", "Melon soda")[k]))
    can(p, (0, 0, 0), k)
    can(spare("can_empty", A, B, smooth_angle=40), (0, 0, 0), k, crushed=True)
# A game that one holds: two sticks, a screen.
hh = r.part("handheld", *on(LM, (.02, LT_ + .001, -.17), (0, 24, 0)), smooth_angle=40, turned=True, loose=True, grab=dict(name="Handheld", mass=.3, sounds=["key_0", "key_3"], volume=.3, home_after=60), flash=dict(slot="screen_light", colour="#7dffd8", power=1.4, fade=1.2, sounds=["dial_tone"], volume=.15, size=[.2, .05, .1]))
hh.loft([[(x * k, y, z * k) for x, z in corners(.215, .092, .030, 4)] for y, k in ((0, .95), (.004, 1), (.014, 1), (.018, .97))], "moulded", soft=False, colour="#2b3230")
hh.card(.118, .070, (0, .0212, 0), "screen_light", (-90, 0, 0), uv_box=(SCREEN[6][0], .60, SCREEN[6][2], .75))
for s in (-1, 1):
    hh.lathe([(.011, 0), (.011, .003), (.006, .004), (.006, .008), (.010, .009), (.009, .012), (0, .0115)], (s * .083, .018, s * -.012 + .010), "moulded", 14, caps=False, colour=BLACKISH)
for i in range(4):
    a = TAU * i / 4
    hh.lathe([(.0042, 0), (.0042, .003), (0, .0034)], (.083 + .0095 * cos(a), .018, -.020 + .0095 * sin(a) + .038), "moulded", 9, caps=False, colour=(ORANGE, CREAM)[i % 2])

# A rug that has been under a car. It burns.
rugm = place((-.45, 0, 8.25), (0, 6, 0))
rug = r.part("rug", *on(rugm, (0, .002, 0)), loose=True, smooth_angle=70, burn=dict(takes=16, burnt=ash((-.45, 0, 8.3), .55, 3, "rug_ash"), flame=.6, size=[2.4, .1, 1.7]), touch=dict(sounds=["cloth_2"], volume=.2))


def lies(u, v):
    x, z = (u - .5) * 2.6, (v - .5) * 1.75
    e = min(u, 1 - u, v, 1 - v)
    return V(x + .015 * n3((z * 2, 0, 0), 1, 2), .013 + .004 * n3((x * 2, z * 2, 0), 1) + (.020 * smooth(1 - (u) / .06) * smooth(1 - v / .12)), z + .015 * n3((x * 2, 0, 5), 1))


rug.sheet(lies, 16, 10, "wool", thick=.010, uv_scale=(1.75 / .8, 2.6 / .8), spin_uv=0, uv_at=(.1, .3), colour=worn(grey(.95), 1.6, .72, 1.1, 5))
for s in (-1, 1):
    for i in range(30):
        z = -.86 + i * .0593
        rug.box((.055, .003, .014), (s * 1.325, .0065, z), "wool", (0, s * 14 * n3((i, 0, 0), 1.7), 0), bevel=0, colour="#b9a98a")

# -- the desk ----------------------------------------------------------------------------------------------------------------------------------
DM = W(2, 1.86)
desk = r.part("desk", *on(DM, (0, 0, 0)), solid=True, smooth_angle=36, lm=1.5)
DT = .755                                        # a steel door laid on two cabinets
desk.box((2.24, .045, .74), (0, DT - .0225, .40), "enamel", bevel=.006, colour=worn("#5c6b62", 2.4, .75, 1.12, 4))
for x0, x1 in ((-1.0, -.12), (.12, 1.0)):        # the panels pressed in it
    ring = corners(x1 - x0, .52, .04, 3)
    desk.tube([((x0 + x1) / 2 + a, DT + .001, .40 + b) for a, b in ring + ring[:1]], .0045, "enamel", seg=6, colour=worn("#5c6b62", 2.4, .85, 1.2, 4), _smooth=True)
for y in (-.6, .6):
    desk.lathe([(.014, -.05), (.014, .05)], (y, DT - .022, .775), "bare_metal", 12, (0, 0, 90))
desk.box((.10, .010, .10), (1.04, DT + .002, .42), "bare_metal", bevel=.003)
desk.lathe([(.022, 0), (.024, .03), (.030, .040), (.026, .052), (0, .055)], (1.04, DT + .006, .42), "bare_metal", 18, caps=False)
for s in (-1, 1):
    x = s * .86
    desk.box((.42, .70, .60), (x, .362, .38), "enamel", bevel=.008, colour=worn("#4c5751", 2.4, .78, 1.12, s))
    desk.box((.40, .012, .56), (x, .006, .38), "enamel", bevel=.002, colour=INK)
    for j in range(3):
        if s < 0 and j == 2:
            continue
        y = .125 + j * .222
        desk.box((.385, .205, .016), (x, y, .686), "enamel", bevel=.005, colour=worn("#5a675f", 2.4, .8, 1.12, j + s))
        desk.tube([(x - .06, y + .05, .693), (x - .06, y + .05, .716), (x + .06, y + .05, .716), (x + .06, y + .05, .693)], .0055, "bare_metal", seg=7)
        desk.box((.055, .028, .004), (x, y - .005, .695), "bare_metal", bevel=.001, colour="#c9c3ae")
dr = r.part("desk_drawer", *on(DM, (-.86, .569, .686)), smooth_angle=36, turned=True, loose=True, hinge=dict(slide=[0, 0, .36], seconds=.5, text="Drawer", sound="drawer_0", shuts="wood_1"))
dr.box((.385, .205, .016), (0, 0, 0), "enamel", bevel=.005, colour=worn("#5a675f", 2.4, .8, 1.12, 7))
dr.tube([(-.06, .05, .007), (-.06, .05, .030), (.06, .05, .030), (.06, .05, .007)], .0055, "bare_metal", seg=7)
dr.box((.36, .006, .46), (0, -.085, -.24), "enamel", bevel=0, colour=darkp)
for x in (-.178, .178):
    dr.box((.006, .13, .46), (x, -.025, -.24), "enamel", bevel=0, colour=darkp)
dr.box((.36, .13, .006), (0, -.025, -.468), "enamel", bevel=0, colour=darkp)
f.books(dr, (-.08, -.081, -.14), .16, "paint", rng, 0, h=.10, d=.11)
dr.box((.10, .03, .07), (.09, -.066, -.12), "carton", (0, 14, 0), bevel=.003)
for i in range(5):
    dr.tube([(.03 + i * .02, -.074, -.22), (.05 + i * .02, -.074, -.36)], .004, "enamel", seg=6, colour=(ORANGE, CREAM, INK, "#3c6f63", RUST)[i])
# What the screens hang on: pipe and clamps.
RIG = .16
for x in (-1.0, 0, 1.0):
    desk.tube([(x, DT, RIG), (x, 2.36, RIG)], .021, "bare_metal", seg=12, colour=grey(.55))
    desk.lathe([(.055, 0), (.055, .010), (.030, .016), (.030, .045), (.021, .048)], (x, DT, RIG), "bare_metal", 18, caps=False, colour=grey(.5))
    desk.tube([(x, 2.20, RIG), (x, 2.20, 0)], .016, "bare_metal", seg=10, colour=grey(.5))
for y in (1.40, 1.92):
    desk.tube([(-1.10, y, RIG + .036), (1.10, y, RIG + .036)], .017, "bare_metal", seg=12, colour=grey(.55))
    for x in (-1.0, 0, 1.0):
        desk.box((.062, .055, .085), (x, y, RIG + .016), "enamel", bevel=.010, colour=INK)
        bolt(desk, (x + .02, y + .028, RIG + .02), UP, .008, washer=False)


def screen(p, m, w, h, cell, v, tone="#23292a", rim=.016, deep=.035, foot=True, bulk=0):
    """A flat screen: z out of its face. cell: which of the pictures, v: how far up that picture it starts, 0 to 1."""
    e = turn_of(m)
    q = lambda x, y, z: tuple(m @ V(x, y, z))
    ring_plate(p, corners(w + 2 * rim, h + 2 * rim, .010, 2), corners(w, h, .003, 1), m @ Matrix.Translation((0, 0, .006)), .012, "moulded", .003, colour=tone)
    p.box((w + 2 * rim - .002, h + 2 * rim - .002, deep), q(0, 0, -deep / 2 - .0045), "moulded", e, bevel=.006, colour=tone)
    p.box((w * .55, h * .55, .03 + bulk), q(0, 0, -deep - .016 - bulk / 2), "moulded", e, bevel=.012, colour=tone)
    c = SCREEN[cell]
    tall = min(1, h / w / 2)
    v0 = lerp(c[1], c[3], v * (1 - tall))
    p.card(w, h, q(0, 0, .001), "screen_light", e, uv_box=(c[0], v0, c[2], v0 + (c[3] - c[1]) * tall))
    p.box((.007, .003, .002), q(-w / 2 + .02, -h / 2 - rim / 2, .0065), "phosphor", e, bevel=0)


SETS = [("screens", [((-.02, 1.235, .33), (-4, 0, 0), .70, .39, 1, 0.0), ((.0, 1.72, .30), (8, 2, -.6), .52, .30, 6, .3)]),
        ("screens_left", [((.62, 1.27, .37), (-2, -24, 0), .30, .50, 0, 0), ((.60, 1.80, .32), (10, -16, 1.2), .44, .27, 4, .5), ((.93, 1.30, .47), (0, -44, 0), .25, .36, 5, .4)]),
        ("screens_right", [((-.60, 1.79, .33), (10, 16, -1), .42, .32, 3, 1.0), ((-.95, 1.72, .42), (8, 34, 0), .24, .40, 7, .5)])]
for name, items in SETS:
    c = sum((V(a[0]) for a in items), Vector()) / len(items)
    p = r.part(name, *on(DM, tuple(c)), smooth_angle=36, flash=dict(slot="screen_light", colour="#7dffd8", power=1.5, fade=1.4, sounds=["key_1", "key_4", "dial_tone"], volume=.22, size=[.95, .95, .3] if name == "screens" else [.75, .95, .4]))
    for at, rot, w, h, cell, v in items:
        m = Matrix.Translation(-c) @ place(at, rot)
        screen(p, m, w, h, cell, v)
        back = m @ V(0, 0, -.06)                 # the arm behind it, to the nearest pipe
        y = min((1.40, 1.92), key=lambda y: abs(y - at[1]))
        pipe = V(clamp(at[0], -1.05, 1.05), y, RIG + .036) - c
        p.tube([back, (back + pipe) / 2 + V(.02, 0, 0), pipe], .012, "bare_metal", seg=8, colour=grey(.5))
        p.box((.05, .05, .045), tuple(pipe), "enamel", bevel=.008, colour=INK)
# The old one, with a tube in it. One can put a wrench through that.
CM = DM @ place((-.66, DT, .36), (0, 28, 0))
desk_crt = r.part("old_screen", *on(CM, (0, 0, 0)), smooth_angle=40, solid=True)
shape = lambda w, h, z, y=.20, c=.02: [(a, y + b, z) for a, b in corners(w, h, c, 3)]
desk_crt.loft([shape(.27, .22, -.21, .20, .03), shape(.29, .25, -.20, .20, .03), shape(.36, .31, -.06, .20, .025), shape(.40, .345, .0, .20, .02), shape(.41, .355, .05, .20, .02), shape(.41, .355, .135, .20, .02), shape(.395, .34, .142, .20, .02)], "moulded", soft=False, colour=worn("#8c8875", 4, .85, 1.08, 1))
ring_plate(desk_crt, [(a, .20 + b) for a, b in corners(.394, .338, .02, 3)], [(a, .225 + b) for a, b in corners(.300, .228, .035, 5)], place((0, 0, .158)), .018, "moulded", .005, colour=worn("#9a9683", 4, .85, 1.08, 1))
desk_crt.box((.31, .24, .004), (0, .225, .1275 - .012), "moulded", bevel=0, colour="#060807")
for j in range(3):
    desk_crt.lathe([(.011, 0), (.010, .012), (.005, .015), (0, .015)], (.075 + j * .035, .068, .157), "moulded", 14, stand((0, 0, 1)), caps=False, colour=INK)
desk_crt.box((.07, .010, .004), (-.10, .068, .158), "moulded", bevel=.001, colour=INK)
for s in (-1, 1):
    desk_crt.box((.03, .02, .26), (s * .13, .012, .0), "tyre", bevel=.004, colour=grey(.35))
bulge = lambda u, v: V((u - .5) * .306, .225 + (v - .5) * .234, .1435 + .014 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2) + .004)
c2 = SCREEN[2]
tube = r.part("old_screen_glass", *on(CM, (0, 0, 0)), loose=True, turned=True, smooth_angle=80, shatter=dict(of="glass", broken="old_screen_broken", mends=300, count=40, open=True), touch=dict(sounds=["tink_2"], volume=.25))
tube.sheet(lambda u, v: bulge(1 - u, v), 10, 8, "screen_light", uv_scale=(c2[2] - c2[0], (c2[3] - c2[1]) * .42), uv_at=(c2[0], lerp(c2[1], c2[3], .54)))
brk = spare("old_screen_broken", *on(CM, (0, 0, 0)), smooth_angle=20)
for j in range(18):
    a, b = TAU * j / 18, TAU * (j + 1) / 18
    e = lambda t, k: bulge(clamp(.5 + .62 * cos(t) * k), clamp(.5 + .62 * sin(t) * k)) 
    q = [e(a, 1), e(b, 1), e((a + b) / 2, rng.uniform(.55, .82))]
    brk.mesh([tuple(w + V(0, 0, z)) for z in (0, -.004) for w in q], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "glass_green") if (q[0] - q[1]).length > .004 else None


def keyboard(p, m, cols=14, rows=5, pitch=.019, tone="#2a302f", caps_=CREAM):
    e = turn_of(m)
    q = lambda x, y, z: tuple(m @ V(x, y, z))
    p.box((cols * pitch + .018, .016, rows * pitch + .018), q(0, .010, 0), "moulded", e, bevel=.004, colour=tone)
    for j in range(rows):
        i = 0
        while i < cols:
            w = 6 if j == rows - 1 and i == 4 else 2 if (j, i) in ((1, cols - 2), (2, 0), (3, 0), (3, cols - 2)) else 1
            c = ORANGE if (j, i) in ((0, 0), (1, cols - 2)) else caps_ if (i + j) % 7 else "#9db5a8"
            x, z = ((i + w / 2) - cols / 2) * pitch, (rows / 2 - j - .5) * pitch
            p.box((w * pitch - .0025, .009, pitch - .0025), q(x, .0215 + .001 * abs(j - 2), z), "moulded", e, bevel=0, taper=.80, colour=c)
            i += w


kb = r.part("keyboard", *on(DM, (-.02, DT + .001, .60), (6, 2, 0)), smooth_angle=30, turned=True, loose=True, flash=dict(slot="phosphor", colour="#7dffd8", power=.6, fade=.5, sounds=["key_0", "key_1", "key_2", "key_3", "key_5"], volume=.35, size=[.34, .06, .14]))
keyboard(kb, place((0, .004, 0)))
kb.box((.24, .002, .004), (0, .004, -.062), "phosphor", bevel=0)
tbm = place((-.30, DT + .001, .60), (0, -12, 0))
desk.loft([[tuple(tbm @ V(x * k, y, z * k)) for x, z in corners(.085, .13, .030, 4)] for y, k in ((0, .96), (.005, 1), (.022, .95), (.034, .72))], "moulded", soft=False, colour="#2a302f")
desk.ball(.024, tuple(tbm @ V(0, .034, -.018)), "moulded", seg=16, colour=ORANGE)
for z in range(3):
    desk.box((.09, .012, .006), (.30, DT + .006 + 0 * z, .52 + z * .03), "moulded", bevel=.002, colour=INK)
desk.box((.16, .012, .22), (.47, DT + .006, .60), "moulded", (0, -14, 0), bevel=.003, colour="#39423f")                    # a tablet and its pen
desk.card(.135, .185, tuple(place((.47, DT + .0152, .60), (0, -14, 0)).translation), "screen_light", turn_of(place((0, 0, 0), (0, -14, 0)) @ place((0, 0, 0), (-90, 0, 0))), uv_box=(SCREEN[7][0], .505, SCREEN[7][2], .505 + .34))
desk.tube([(.345, DT + .006, .68), (.375, DT + .006, .53)], [.0045, .0035], "moulded", seg=8, colour=CREAM, ends="round")
# Cables, in the way that cables are.
for a, b, sag, c, rad in (((-.95, 1.55, .12), (-.60, 1.62, .14), .16, "#16181a", .006), ((-.60, 1.62, .14), (.0, 1.55, .13), .20, "#c4632a", .005), ((.0, 1.60, .13), (.62, 1.60, .14), .22, "#16181a", .006), ((.62, 1.66, .14), (1.0, 1.1, .12), .10, "#2f5f55", .005),
                          ((0, 1.10, .16), (.55, .95, .10), .12, "#16181a", .006), ((-.5, 1.2, .14), (0, 1.0, .10), .10, "#16181a", .005)):
    cable(desk, hang(a, b, sag, 5), rad, c)
cable(desk, [(.05, DT + .02, .53), (.10, DT + .008, .42), (.02, DT + .008, .30), (.06, DT + .01, .14), (.06, .60, .035)], .0045)
cable(desk, [(-.95, 1.0, .12), (-1.0, .90, .10), (-1.10, .5, .06), (-1.12, .02, .10), (-1.30, .02, .16)], .007)
mug_ = r.part("desk_mug", *on(DM, (.31, DT, .36), (0, 0, 0)), smooth_angle=50, edible=dict(drink=True, hot=True, stages=["desk_mug_dry"], returns=30, name="Coffee"))
f.mug(mug_, (0, 0, 0), "paint_gloss", .095, .042, 60, "soil")
f.mug(spare("desk_mug_dry", *on(DM, (.31, DT, .36), (0, 0, 0)), smooth_angle=50), (0, 0, 0), "paint_gloss", .095, .042, 60)
dl = r.part("desk_lamp", *on(DM, (1.0, DT, .30), (0, -140, 0)), smooth_angle=45, lamp=dict(bulb="sodium", light=dict(at=[0, .34, .30], colour="#ffb066", power=1.4, reach=2.4)))
dl.lathe([(.075, 0), (.075, .012), (.06, .024), (.016, .030), (0, .030)], (0, 0, 0), "enamel", 24, caps=False, colour=INK)
dl.tube([(0, .028, 0), (0, .24, -.10)], .008, "bare_metal", seg=8)
dl.tube([(0, .24, -.10), (0, .46, .14)], .008, "bare_metal", seg=8)
for q in ((0, .24, -.10), (0, .46, .14)):
    dl.lathe([(.016, -.013), (.016, .013)], q, "enamel", 14, (0, 0, 90), colour=INK)
hd = stand((0, .75, -.45))
dl.lathe([(.078, -.10), (.074, -.09), (.040, -.01), (.030, .02), (.016, .03), (0, .032)], (0, .43, .175), "enamel", 24, hd, caps=False, colour=ORANGE)
dl.lathe([(0, -.075), (.022, -.066), (.025, -.05), (.014, -.02)], (0, .43, .175), "sodium", 14, hd, caps=False)
hp = r.part("headphones", *on(DM, (.94, 1.94, .235), (0, 0, 0)), smooth_angle=60, turned=True, loose=True, grab=dict(name="Headphones", mass=.3, sounds=["rubber_1"], volume=.3))
hp.tube([(.075 * sin(math.radians(a)), .010 + .085 * cos(math.radians(a)) - .085, 0) for a in range(-100, 101, 20)], .008, "hide", seg=8, colour=BLACKISH, _smooth=True)
for s in (-1, 1):
    hp.lathe([(.034, -.012), (.040, -.008), (.040, .010), (.034, .022), (0, .024)], (s * .074, -.105, 0), "moulded", 20, stand((s, 0, 0)), colour="#2c3331")
    hp.lathe([(.022, .022), (.022, .026), (0, .027)], (s * .074, -.105, 0), "moulded", 16, stand((s, 0, 0)), caps=False, colour=ORANGE)
# The chair: a steel stool's foot, and a back that was a pilot's.
CH = DM @ place((-.02, 0, 1.22), (0, 180 + 14, 0))
ch = r.part("desk_chair", *on(CH, (0, 0, 0)), smooth_angle=45, seat=dict(at_local=[0, .50, .02], text="Sit"), touch=dict(sounds=["creak_1"], volume=.25))
for i in range(5):
    a = TAU * i / 5 + .3
    ch.tube([(.03 * sin(a), .13, .03 * cos(a)), (.29 * sin(a), .075, .29 * cos(a))], [.024, .015], "bare_metal", seg=8, colour=grey(.55))
    ch.lathe([(.010, -.012), (.028, -.012), (.032, -.006), (.032, .006), (.028, .012), (.010, .012)], (.29 * sin(a), .032, .29 * cos(a)), "tyre", 14, stand((cos(a + .6), 0, -sin(a + .6))), colour=grey(.35))
    ch.tube([(.29 * sin(a), .034, .29 * cos(a)), (.29 * sin(a), .080, .29 * cos(a))], .008, "bare_metal", seg=6)
ch.tube([(0, .12, 0), (0, .40, 0)], .022, "bare_metal", seg=12)
ch.lathe([(.036, .13), (.036, .26), (.028, .27)], (0, 0, 0), "moulded", 16, caps=False, colour=INK)
ch.box((.46, .055, .46), (0, .425, .01), "hide", bevel=.025, segments=3, colour=worn("#454a44", 3, .85, 1.1, 1))
pad(ch, up_pad((0, .445, .01), (0, 0, 0)), .44, .44, .06, 4, worn("#5a6056", 3, .85, 1.1, 1))
for s in (-1, 1):
    ch.tube([(s * .16, .41, -.18), (s * .17, .46, -.27), (s * .16, .95, -.33)], .011, "bare_metal", seg=8)
pad(ch, place((0, .76, -.30), (-7, 0, 0)), .42, .42, .06, 4, worn("#5a6056", 3, .85, 1.1, 2))
rub_edges(desk, "enamel")

# -- machines in a rack ----------------------------------------------------------------------------------------------------------------------
RM = W(0, 4.02, 0, .0)
rack = r.part("server_rack", *on(RM, (0, 0, 0)), solid=True, smooth_angle=32, lm=1.2, touch=dict(sounds=["metal_1"], volume=.3))
RD, RW, RH = .74, .62, 1.98
for sx in (-1, 1):
    for z in (.05, RD):
        rack.box((.045, RH, .045), (sx * (RW / 2 - .022), RH / 2 + .02, z), "enamel", bevel=.005, colour=INK)
    rack.box((.012, RH - .06, RD - .06), (sx * (RW / 2 - .006), RH / 2 + .02, RD / 2 + .02), "enamel", bevel=.003, colour=worn("#39433f", 2, .8, 1.15, sx))
    rack.lathe([(.03, 0), (.03, .016), (.012, .02)], (sx * .26, 0, .1), "tyre", 12, colour=grey(.35))
    rack.lathe([(.03, 0), (.03, .016), (.012, .02)], (sx * .26, 0, RD - .05), "tyre", 12, colour=grey(.35))
rack.box((RW, .03, RD + .02), (0, RH + .03, RD / 2 + .02), "enamel", bevel=.006, colour=INK)
rack.box((RW - .05, .02, RD - .05), (0, .05, RD / 2 + .02), "enamel", bevel=0, colour=INK)
rack.box((RW - .09, RH - .1, .02), (0, RH / 2, .10), "moulded", bevel=0, colour="#070909")
y, own = .09, __import__("random").Random(5)
lamps_ = []
for k, (u, kind) in enumerate(((4, "disk"), (1, "blank"), (2, "fan"), (2, "fan"), (3, "disk"), (1, "patch"), (1, "patch"), (2, "fan"), (4, "disk"), (1, "blank"), (3, "knob"), (2, "fan"), (3, "disk"))):
    h = u * .062
    z = RD + (.006 if k % 3 else .014)
    tone = worn(("#4b5650", "#333b39", "#59645c")[k % 3], 3, .8, 1.15, k)
    rack.box((RW - .10, h - .006, .30), (0, y + h / 2, z - .15), "enamel", bevel=.003, colour=tone)
    if kind == "disk":
        n = 6
        for i in range(n):
            x = -.215 + i * .070
            rack.box((.062, h - .030, .012), (x, y + h / 2, z + .004), "moulded", bevel=0, taper=.94, colour=INK)
            rack.box((.040, .010, .010), (x, y + h * .30, z + .011), "bare_metal", bevel=0, colour=grey(.6))
            lamps_.append((x - .02, y + h - .030, z + .0105))
    elif kind == "fan":
        for i in range(2):
            c = (-.14 + i * .16, y + h / 2, z + .001)
            rr = h / 2 - .014
            rack.lathe([(rr, 0), (0, 0)], c, "moulded", 20, stand((0, 0, 1)), caps=False, colour="#060808")
            for q in (.62,):
                rack.lathe([(rr * q - .003, .007), (rr * q + .003, .007)][::-1], c, "bare_metal", 16, stand((0, 0, 1)), caps=False, colour=grey(.5))
            for j in range(5):                   # its blades, and the hub
                a0, a1 = TAU * j / 5 + k, TAU * (j + .62) / 5 + k
                rack.mesh([(c[0] + q * cos(a), c[1] + q * sin(a), c[2] + d) for q, a, d in ((rr * .26, a0, .001), (rr * .90, a0 + .25, .001), (rr * .90, a1 + .25, .0045), (rr * .26, a1, .0045))], [(0, 1, 2, 3)], "moulded", closed=False, colour="#4a524e")
            rack.lathe([(rr * .30, .001), (rr * .28, .006), (0, .007)], c, "moulded", 12, stand((0, 0, 1)), caps=False, colour="#59625d")
        lamps_ += [(.13 + i * .022, y + h / 2 + .01, z + .0015) for i in range(4)]
    elif kind == "patch":
        for i in range(12):
            rack.box((.020, .018, .006), (-.215 + i * .037, y + h / 2, z + .001), "moulded", bevel=0, colour="#0a0c0c")
        for i in (0, 2, 3, 5, 8, 9):
            a = V(-.215 + i * .037, y + h / 2, z + .004)
            b = V(-.215 + ((i * 5 + 2) % 12) * .037, y + h / 2 + (.062 if k == 5 else -.062), z + .004)
            cable(rack, [a, a + V(0, -.02, .035), (a + b) / 2 + V(0, -.05, .05), b + V(0, -.02, .035), b], .0036, ("#c4632a", "#16181a", "#2f6f62", "#b9b39c")[i % 4], seg=3, steps=4)
    elif kind == "knob":
        rack.box((.17, h - .05, .010), (-.14, y + h / 2, z + .002), "moulded", bevel=.003, colour=INK)
        rack.card(.155, h - .064, (-.14, y + h / 2, z + .0085), "screen_light", uv_box=(SCREEN[5][0], .70, SCREEN[5][2], .82))
        for i in range(4):
            rack.lathe([(.016, 0), (.015, .014), (.006, .018), (0, .018)], (.02 + i * .058, y + h / 2, z), "moulded", 14, stand((0, 0, 1)), caps=False, colour=CREAM if i % 2 else INK)
    y += h
for q in lamps_:                                 # each lamp is a slot, and what shines in it slides past behind
    rack.box((.012, .008, .0015), q, "moulded", bevel=0, colour="#0d3329")
for k in range(2):
    p = r.part("rack_lights", *on(RM, (0, 0, 0)), loose=True, idle=dict(bob=[0, 0, .0042], period=(5.3, 7.9)[k], offset=k * .31))
    for i, q in enumerate(lamps_):
        if i * i % 3 == k:
            p.box((.011, .007, .002), (q[0], q[1], q[2] - .0016), "phosphor" if i % 7 else "sodium", bevel=0)
cable(rack, [(-.2, RH + .04, .2), (-.22, RH + .20, .16), (-.16, RH + .45, .10), (-.18, 2.72, .06)], .013)
cable(rack, [(-.1, RH + .04, .2), (-.10, RH + .24, .16), (-.10, RH + .45, .10), (-.12, 2.72, .06)], .010, "#c4632a")
rack.box((.26, .16, .20), (.10, RH + .126, .50), "carton", (0, 18, 0), bevel=.004)

# -- things that are alive ----------------------------------------------------------------------------------------------------------------------
PM = W(0, .82, 0, .02)
gr = r.part("grow_rack", *on(PM, (0, 0, 0)), solid=True, smooth_angle=34, lm=1.3)
GW_, GD = 1.30, .42
SHELF = (.32, .96, 1.60)
for sx in (-1, 1):
    for z in (.02, GD):
        gr.box((.030, 2.22, .030), (sx * GW_ / 2, 1.11, z), "enamel", bevel=.004, colour=IRON_)
        gr.lathe([(.026, 0), (.026, .008), (.012, .014)], (sx * GW_ / 2, 0, z), "tyre", 12, colour=grey(.35))
for y in (*SHELF, 2.20):
    for z in (.02, GD):
        gr.box((GW_, .030, .022), (0, y - .03, z), "enamel", bevel=.004, colour=IRON_)
    for sx in (-1, 1):
        gr.box((.022, .030, GD), (sx * GW_ / 2, y - .03, GD / 2 + .01), "enamel", bevel=.004, colour=IRON_)
gr.tube([(-GW_ / 2 + .02, 1.9, .03), (GW_ / 2 - .02, .4, .03)], .006, "enamel", seg=6, colour=IRON_)
leafy = __import__("random").Random(8)


def leaf_(p, base, yaw, long, wide, rise, droop, tone, seg=3, cup=.25, mat="leaf"):
    """One leaf: from base, leaving at rise degrees and bending over by droop."""
    pts, a, q = [], math.radians(rise), V(base)
    d = V(sin(math.radians(yaw)), 0, cos(math.radians(yaw)))
    side = V(d.z, 0, -d.x)
    for i in range(seg + 1):
        pts.append((q.copy(), a))
        q += (d * cos(a) + UP * sin(a)) * long / seg
        a -= math.radians(droop) / seg
    shape = lambda k: math.sin(math.pi * min(1, .12 + k * .92) ** .8) ** .8
    vs, fs = [], []
    for i, (q, a) in enumerate(pts):
        w = wide * max(.04, shape(i / seg)) / 2
        n_ = UP * cos(a) - d * sin(a)
        vs += [tuple(q - side * w + n_ * w * cup), tuple(q), tuple(q + side * w + n_ * w * cup)]
    for i in range(seg):
        for j in (0, 1):
            fs.append((3 * i + j, 3 * i + 3 + j, 3 * i + 4 + j, 3 * i + 1 + j))
    lo, hi = Vector(rgb(tone)) * .62, Vector(rgb(tone)) * 1.25
    z0, full = V(base), long
    p.mesh(vs, fs, mat, closed=False, colour=lambda s: tuple(lo.lerp(hi, clamp((s - z0).length / full))), sway=lambda s: clamp((s - z0).length / full) * .5)


def lettuce(p, at, k, tone):
    for i in range(10):
        a = i * 137.5 + k * 40
        t = i / 9
        leaf_(p, V(at) + V(.01 * sin(a), .005, .01 * cos(a)), a, lerp(.13, .07, t) * leafy.uniform(.9, 1.1), lerp(.085, .055, t), lerp(18, 74, t), lerp(-10, -34, t), tone, 3, .35)


def herb(p, at, k, tone, tall=.22, stems=6):
    for i in range(stems):
        a = TAU * i / stems + k
        foot = V(at) + V(.022 * cos(a), 0, .022 * sin(a))
        tip = foot + V(.05 * cos(a) * leafy.uniform(.6, 1.6), tall * leafy.uniform(.7, 1.08), .05 * sin(a) * leafy.uniform(.6, 1.6))
        p.tube([foot, foot.lerp(tip, .5) + V(0, .015, 0), tip], [.0032, .0025, .0012], "leaf", seg=3, colour=times(tone, .8))
        for j in range(5):
            q = foot.lerp(tip, .28 + .72 * j / 4)
            for s in (0, 180):
                leaf_(p, q, math.degrees(a) + j * 90 + s, .052 - .004 * j, .034, 28, 50, tone, 2, .2)


def chilli(p, at, k):
    foot, top = V(at), V(at) + V(0, .15, 0)
    p.tube([foot, foot + V(.004, .08, 0), top], [.006, .005, .004], "leaf", seg=6, colour="#4b6a38")
    for i in range(5):
        a = i * 137.5 + k * 33
        d = V(cos(math.radians(a)), 0, sin(math.radians(a)))
        tip = top + d * .10 + UP * leafy.uniform(.04, .15)
        p.tube([top, top.lerp(tip, .5) + UP * .02, tip], [.004, .003, .002], "leaf", seg=5, colour="#4b6a38")
        for j in range(7):
            q = top.lerp(tip, .3 + .7 * j / 6) + UP * .012
            leaf_(p, q, a + j * 100, .075, .034, 20, 60, "#5a9440", 2, .2)
        for j in range(2):
            q = top.lerp(tip, .55 + .4 * j)
            p.tube([q, q - UP * .018, q - UP * .040 + d * .004, q - UP * .062 + d * .012], [.002, .0075, .0065, .0010], "moulded", seg=8, _smooth=True, colour=(ORANGE, "#c23a1c", "#e2a23a")[(i + j) % 3])


for lv, y in enumerate(SHELF):
    tray = lambda w, x: None
    gr.box((GW_ - .04, .012, GD - .02), (0, y - .010, GD / 2 + .01), "bare_metal", bevel=.002, colour=grey(.5))
    for x in (-.31, .31):                        # a tray of earth
        gr.loft([[(x + a * k, y + yy, GD / 2 + .01 + b * k) for a, b in corners(.58, .32, .03, 3)] for yy, k in ((-.002, .93), (.075, 1), (.080, 1.02), (.080, .985), (.052, .96))][:5], "moulded", soft=False, colour="#2a302f")
        gr.sheet(lambda u, v, x=x, y=y: V(x + (u - .5) * .55, y + .066 + .006 * n3((u * 9, v * 6, x), 1, lv), GD / 2 + .01 + (v - .5) * .29), 6, 4, "soil")
    # The light over it.
    ly = (SHELF + (2.20,))[lv + 1] - .055
    gr.box((GW_ - .10, .026, .075), (0, ly, GD / 2 + .01), "enamel", bevel=.004, colour=drab)
gl = r.part("grow_lights", *on(PM, (0, 1.5, GD / 2)), lamp=dict(bulb="phosphor", light=dict(at=[0, -.30, .35], colour="#8dffd8", power=1.8, reach=3.2), tough=True, handle=.5))
for lv in range(3):
    ly = (SHELF + (2.20,))[lv + 1] - .055 - 1.5
    gl.tube([(-GW_ / 2 + .09, ly - .021, .01), (GW_ / 2 - .09, ly - .021, .01)], .013, "phosphor", seg=10)
    for s in (-1, 1):
        gl.lathe([(.016, -.012), (.016, .012)], (s * (GW_ / 2 - .085), ly - .021, .01), "moulded", 12, (0, 0, 90), colour=CREAM)
for lv, y in enumerate(SHELF):
    p = r.part("plants", *on(PM, (0, y + .066, GD / 2 + .01)), swing=dict(stands=True, sounds=["rustle_0", "rustle_1", "rustle_2"], volume=.4, stiffness=26, damping=1.6, push=8, limit=5, size=[1.2, .34, .36], at_local=[0, .14, 0]), smooth_angle=80, loose=True)
    if lv == 0:
        for k, (x, z) in enumerate(((-.50, .06), (-.32, -.07), (-.14, .05), (.14, -.06), (.32, .07), (.50, -.05))):
            lettuce(p, (x, 0, z), k, ("#7cb45a", "#5f9a55", "#8a5a4a")[k % 3])
    elif lv == 1:
        for k, (x, z) in enumerate(((-.48, 0), (-.30, .05), (-.13, -.04))):
            herb(p, (x, 0, z), k, "#5f9f52", .22)
        for k, x in enumerate((.18, .44)):
            chilli(p, (x, 0, 0), k)
    else:
        for k, (x, z) in enumerate(((-.46, .04), (-.24, -.04), (.02, .05), (.26, -.03), (.48, .04))):
            herb(p, (x, 0, z), k * 1.3, ("#4f8f5a", "#79a94e")[k % 2], .26 if k % 2 else .18, 5) if k != 2 else lettuce(p, (x, 0, z), 9, "#7cb45a")
wc = r.part("watering_can", *on(PM, (.40, .0, .62), (0, 200, 0)), smooth_angle=45, turned=True, loose=True, grab=dict(name="Watering can", mass=.9, pour=dict(lip=[0, .232, .285], tags=["Water", "Wet"]), sounds=["metal_1", "pail_1"], volume=.4))
wc.lathe([(.085, .004), (.090, 0), (.095, .005), (.095, .165), (.090, .172), (.060, .180), (.058, .176), (.088, .165), (.088, .010), (0, .010)], (0, 0, 0), "enamel", 26, caps=False, colour=worn("#c9742c", 6, .75, 1.1, 2))
wc.tube([(0, .045, .088), (0, .12, .18), (0, .225, .265)], [.019, .014, .011], "enamel", seg=10, colour=worn("#c9742c", 6, .75, 1.1, 2))
wc.lathe([(.011, -.012), (.030, .012), (.030, .018), (0, .022)], (0, .232, .273), "enamel", 16, stand((0, .7, .7)), caps=False, colour=worn("#c9742c", 6, .75, 1.1, 2))
wc.curve([(0, .165, -.080), (0, .26, -.090), (0, .275, .0), (0, .205, .062)], .0085, "enamel", seg=8, steps=5, colour=INK)
rub_edges(gr, "enamel")
