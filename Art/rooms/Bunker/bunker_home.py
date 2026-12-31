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


def pillow(p, m, w, h, thick, seed, tone, nu=10, nv=8):
    """A bag of feathers in a case, w along x and h along z of m, fat along y: round corners, a dent where a head was, creases that run to the seams."""
    out = lambda a, b: (a * w / 2 * (1 - .10 * b * b * abs(a) ** 3 - .035 * (1 - b * b)), b * h / 2 * (1 - .10 * a * a * abs(b) ** 3 - .035 * (1 - a * a)))
    ease = lambda u: sin((u - .5) * math.pi) * .55 + (u - .5) * .9

    def skin(k):
        def at(u, v):
            a, b = ease(u if k > 0 else 1 - u), ease(v)
            e = (1 - a ** 4) * (1 - b ** 4)
            fat = max(0, e) ** .42 * (.92 + .16 * n3((a * 1.6, b * 1.6, seed), 1, 3)) - (.30 * math.exp(-((a - .05) ** 2 + (b + .1) ** 2) * 5) if k > 0 else 0)
            rim = max(abs(a), abs(b))
            fold = sin(7 * math.atan2(b, a) + seed * 2 + 2 * n3((a * 2, b * 2, 0), 1, seed)) * smooth((rim - .35) / .4) * (1 - rim ** 7)
            x, z = out(a, b)
            return m @ V(x, k * (thick / 2 * fat + .0085 * fold), z)
        return at
    for k in (1, -1):
        p.sheet(skin(k), nu, nv, "soft", uv_scale=(w / .6, h / .6), colour=tone, soft_to=85)
    ring = [out(ease(t), -1) for t in [i / nu for i in range(nu)]] + [out(1, ease(t)) for t in [i / nv for i in range(nv)]] + [out(ease(1 - t), 1) for t in [i / nu for i in range(nu)]] + [out(-1, ease(1 - t)) for t in [i / nv for i in range(nv)]]
    ring = [tuple(m @ V(x, 0, z)) for x, z in ring]
    p.tube([*ring, ring[0]], .0052, "soft", seg=3, _smooth=True, colour=tone)


pillow(bunk, place((-.775, MT + .062, -.50), (0, 3, 2)), .44, .68, .150, 1, worn("#cfc8b6", 3, .92, 1.05, 2))
pillow(bunk, place((-.915, MT + .245, -.505), (0, -2, -61)), .40, .64, .150, 4, worn("#cfc8b6", 3, .92, 1.05, 6))
r.spot("seat", on(BM, (.10, MT + .05, -.48))[0], (0, turn_of(BM)[1] - 90, 0), name="bunk_seat", lie=True, text="Lie down", size=[.8, .3, 1.9])
bunk.box((.86, .022, .17), (.58, 1.27, -D + .10), "enamel", bevel=.005, colour=wood)                                      # a shelf, with what is read here
for x in (.24, .92):
    bunk.box((.02, .10, .14), (x, 1.21, -D + .085), "enamel", bevel=.004, colour=drab)
f.books(bunk, (.38, 1.281, -D + .095), .32, "paint", rng, 0, h=.19, d=.13)
with finely(bunk, .013):
    bunk.lathe([(.040, 0), (.045, .005), (.049, .070), (.053, .072), (.053, .086), (.0505, .088), (.047, .086), (.046, .076), (0, .078)], (.80, 1.281, -D + .10), "paint_gloss", 26, caps=False, colour=lambda q: glaze(RUST) if q[1] < 1.3565 or q[1] > 1.361 else rgb("#3a2a20"))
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
r.spot("art", *on(BM @ ptr, (0, 0, 0), (0, 0, 1.5)), name="in the bunk", size=[.36, .54], framed=False, title="Sun over a ridge")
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
kn, stripe = rgb("#b5ab9d"), rgb("#e08a42")


def stuffed(at, rot, prof, tone=kn, seg=18, scale=1, steps=1):
    """A piece knitted in the round and filled: the rows go round it, and are drawn together at its ends."""
    turned(bun, prof, at, "knit", seg, rot, steps, colour=tone, scale=scale)


ovoid = lambda a, lo, hi, n=8: [(a * max(0, 1 - (2 * i / n - 1) ** 2) ** .5, lerp(lo, hi, i / n)) for i in range(n + 1)]
with finely(bun, .0095):
    stuffed((0, 0, 0), (0, 0, 0), [(0, -.010), (.026, -.0075), (.047, .003), (.0585, .022), (.0610, .043), (.0570, .066), (.0465, .088), (.0330, .105), (.0255, .115), (.0240, .122)], seg=30, scale=(1, 1, .94))
    stuffed((0, .150, .008), (6, 0, 0), [(.0235, -.034), (.0345, -.029), (.0430, -.014), (.0465, .003), (.0440, .020), (.0350, .034), (.0200, .0425), (0, .0455)], seg=28, scale=(1, 1, .97))
    stuffed((0, .136, .041), (90, 0, 0), ovoid(.0210, -.012, .013, 5), seg=16, scale=(1.15, 1, .82))             # the muzzle
    for s in (-1, 1):
        # Legs that stick out in front, with soles in what was left of another colour.
        stuffed((s * .030, .010, .018), (86, s * 17, 0), [(0, -.010), (.0150, -.006), (.0195, .008), (.0185, .028), (.0190, .040), (.0205, .050)], seg=12)
        stuffed((s * .0465, .0150, .0665), (84, s * 17, 0), [(.0200, -.014), (.0215, -.006), (.0195, .003), (.0120, .0072), (0, .0080)], lambda q: stripe if q[2] > .0705 else kn, 14, (1, 1, 1.18))
        stuffed((s * .0430, .1005, .008), (24, 0, s * 152), [(0, -.010), (.0095, -.0075), (.0130, .004), (.0125, .022), (.0140, .040), (.0150, .050), (.0115, .060), (0, .064)], seg=11)
        bun.lathe([(.0066, .0), (.0066, .0016), (.0052, .0030), (.0040, .0024), (0, .0024)], (s * .0190, .1590, .0490), "paint_gloss", 14, stand((s * .30, .12, 1)), caps=False, colour="#141617")
        for d in (-1, 1):                        # two holes to a button
            bun.tube([(s * .0190 + d * .0013 + s * .0008, .1590 - .0010, .0514), (s * .0190 + d * .0013 + s * .0008, .1590 + .0016, .0512)], .0007, "moulded", seg=4, colour=CREAM)
        strap(bun, [(0, .1330, .0535), (s * .0045, .1285, .0528), (s * .0105, .1290, .0500)], .0016, .0016, (0, .4, 1), "moulded", "#3a2a22", 1, 4)
    strap(bun, [(0, .1410, .0545), (0, .1330, .0540)], .0016, .0016, (1, 0, 0), "moulded", "#3a2a22", 1, 4)
    bun.loft([[(x * k, .1440 + y * k, z) for x, y in ((-.0062, .0030), (0, .0042), (.0062, .0030), (.0040, -.0010), (0, -.0042), (-.0040, -.0010))] for k, z in ((1, .0510), (1, .0545), (.62, .0562))], "moulded", colour=times(ORANGE, .9))
    # Two ears: one stands, one has given up. Each is two pieces sewn together, so it has a hollow in front.
    up_ear = [(-.0185, .184, .004), (-.0215, .206, .003), (-.0265, .234, .0), (-.0305, .262, -.004), (-.0325, .281, -.006)]
    tired = [(.0200, .182, .004), (.0290, .206, .004), (.0420, .2300, .005), (.0600, .2385, .008), (.0745, .2230, .011), (.0790, .1990, .013)]
    for path, tip in ((up_ear, lambda q: stripe if q[1] > .262 else kn), (tired, kn)):
        wide = [.0200, .0290, .0345, .0320, .0290, .0170] if len(path) > 5 else [.0200, .0300, .0345, .0280, .0110]
        strap(bun, path, wide, [.0125] + [.0100] * (len(path) - 2) + [.0060], (.12, 0, 1) if len(path) > 5 else (1, 0, .1), "knit", tip, 2, 6, .85)
    bun.ball(.0165, (0, .030, -.0600), "wool", (1, 1, .9), 9, rough=.30, colour=grey(1.9))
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
        p.lathe([(.036 * k, .0), (.036 * k, .010 * k), (.058 * k, .028 * k), (.075 * k, .070 * k), (.069 * k, .066 * k), (.050 * k, .028 * k), (0, .014 * k)], at, "paint_gloss", 40, caps=False, colour=tone)
        return
    p.lathe([(0, .005), (.031 * k, .0), (.0355 * k, .0006), (.0350 * k, .0105 * k), (.052 * k, .0205 * k), (.067 * k, .041 * k), (.0735 * k, .0597 * k), (.075 * k, .0690 * k), (.0735 * k, .0710 * k), (.071 * k, .0660 * k), (.062 * k, .039 * k), (.046 * k, .022 * k), (0, .012 * k)], at, "paint_gloss", 30, caps=False,
            colour=lambda q: rgb(ORANGE) if q[1] > y + .0600 * k and math.hypot(q[0] - x, q[2] - z) > .0715 * k else rgb(tone))
    if full:
        h = (.036, .052)[full - 1] * k
        rr = (.060, .067)[full - 1] * k
        p.lathe([(rr, h), (0, h + .001)], at, "paint_gloss", 34, caps=False, colour="#8a4a1e")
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
    p = r.part("noodles", A, B, smooth_angle=50, finest=.0085, edible=dict(stages=["noodles_half", "noodles_gone"], returns=40, hot=True, name="Noodles", crumbs="drops"))
    bowl(p, (0, 0, 0), .082, "#33413e", 2)
    p2 = spare("noodles_half", A, B, smooth_angle=50, finest=.0085)
    bowl(p2, (0, 0, 0), .082, "#33413e", 1)
    p3 = spare("noodles_gone", A, B, smooth_angle=50, finest=.0085)
    bowl(p3, (0, 0, 0), .082, "#33413e", 0)
low.box((.10, .006, .030), (-.02, LT_ + .003, .08), "enamel", (0, 70, 0), bevel=.002, colour=woodd)
sticks(low, (-.045, LT_ + .010, .0), (-.030, LT_ + .0035, .20))
sticks(low, (-.030, LT_ + .010, .0), (-.008, LT_ + .0035, .20))
CAN = [("#d8742a", "#e4ddca"), ("#2f5a50", "#62d6bd"), ("#c9c3ae", "#23282a")]


def can(p, at, k=0, rot=(0, 0, 0), open_=True, crushed=False, seg=24):
    """A can of something sweet: drawn out of one piece, necked in, with a lid that is rolled on."""
    a, b = (glaze(c) for c in CAN[k % 3])
    m = place(at, rot)
    q = tuple(m.translation)
    tinny = "bare_metal"
    if crushed:                                  # under a heel: it folds in a few big dents, and keeps its ends
        ring = []
        for j, (y, s, dent) in enumerate(((.0, .72, 0), (.001, .80, 0), (.007, 1.0, .03), (.014, .96, .22), (.021, .84, .34), (.029, .98, .20), (.036, .80, .34), (.043, .95, .16), (.050, .84, .03), (.053, .80, 0))):
            ring.append([tuple(m @ V(.033 * s * (1 - dent * max(0, sin(t * 3 + j * 1.9)) ** 2) * cos(t), y + .13 * dent * .033 * sin(t * 2 + j), .033 * s * (1 - dent * max(0, sin(t * 3 + j * 1.9)) ** 2) * sin(t))) for t in [TAU * i / 20 for i in range(20)]])
        p.loft(ring, "paint_gloss", soft=False, colour=lambda v: b if .017 < (m.inverted() @ v).y < .034 else a)
        lid_ = m @ V(0, .0535, 0)
    else:
        back = m.inverted()
        p.lathe([(0, .0050), (.0225, .0004), (.0262, .0010), (.0326, .0105), (.0331, .0125), (.0331, .0380), (.0331, .0383), (.0331, .0800), (.0331, .0803), (.0331, .0985), (.0268, .1100)], q, "paint_gloss", seg, rot, caps=False,
                colour=lambda v: (lambda h: rgb("#9a9d9b") if h < .0115 else b if .0381 < h < .0802 else a)((back @ V(v)).y))
        lid_ = m @ V(0, .1165, 0)
        if not open_:                            # one of many on a shelf, and shut
            p.lathe([(.0268, .1100), (.0275, .1160), (.0250, .1165), (0, .1130)], q, tinny, seg, rot, caps=False)
            return
    q = tuple(lid_)
    p.lathe([(.0270, -.0066), (.0275, -.0006), (.0258, .0), (.0245, -.0044), (0, -.0044)], q, tinny, seg, rot, caps=False)
    if open_:
        w = lambda x, y, z: tuple(lid_ + place((0, 0, 0), rot) @ V(x, y, z))
        p.lathe([(.0085, -.0038), (0, -.0037)], w(0, 0, .0125), "moulded", 14, rot, caps=False, colour="#0b0b0b", scale=(1.15, 1, .85))
        p.lathe([(.0076, -.0036), (.0082, -.0028), (.0074, -.0022), (.0048, -.0024), (.0042, -.0032)], w(0, 0, -.0085), tinny, 14, rot, caps=False, scale=(1, 1, 1.35))       # the ring that one pulls
        p.lathe([(.0026, -.0040), (.0024, -.0018), (0, -.0016)], w(0, 0, .0012), tinny, 8, rot, caps=False)


with finely(low, .009):
    can(low, (.33, LT_, .09), 2, (0, 70, 0))
for k, (x, z) in enumerate(((.20, -.12),)):
    A, B = on(LM, (x, LT_, z), (0, 40 * k, 0))
    p = r.part("can", A, B, smooth_angle=40, finest=.007, edible=dict(drink=True, cold=True, stages=["can_empty" + ("_2" if k else "")], returns=45, name=("Orange soda", "Melon soda")[k]))
    can(p, (0, 0, 0), k)
    can(spare("can_empty", A, B, smooth_angle=50, finest=.007), (0, 0, 0), k, crushed=True)
# A game that one holds: two sticks, a screen.
hh = r.part("handheld", *on(LM, (.02, LT_ + .001, -.17), (0, 24, 0)), smooth_angle=40, turned=True, loose=True, grab=dict(name="Handheld", mass=.3, sounds=["key_0", "key_3"], volume=.3, home_after=60), flash=dict(slot="screen_light", colour="#7dffd8", power=1.4, fade=1.2, sounds=["dial_tone"], volume=.15, size=[.2, .05, .1]))
hh.loft([[(x * k, y, z * k) for x, z in corners(.215, .092, .032, 5)] for y, k in ((0, .92), (.0050, .992), (.0088, 1), (.0140, .988), (.0180, .925))], "moulded", soft=False, colour="#2b3230")
hh.box((.130, .0016, .080), (0, .0187, 0), "paint_gloss", bevel=.0006, colour="#0c0f0f")                # glass, with a picture under it
hh.card(.118, .070, (0, .0212, 0), "screen_light", (-90, 0, 0), uv_box=(SCREEN[6][0], .60, SCREEN[6][2], .75))
for s in (-1, 1):
    hh.lathe([(.0135, 0), (.0125, .0013), (.0050, .0012), (.0046, .0056), (.0094, .0082), (.0088, .0104), (0, .0092)], (s * .083, .0178, .0215 if s < 0 else -.0170), "moulded", 14, caps=False, colour=BLACKISH)
    hh.box((.044, .0070, .0070), (s * .062, .0125, -.0440), "moulded", (0, s * -7, 0), bevel=.0025, colour=INK)              # what the first finger rests on
    for i in range(3):                           # and where the sound comes out
        hh.box((.0110, .0008, .0013), (s * .083, .0180, .0305 + i * .0034), "moulded", bevel=0, colour="#090b0b")
for i in range(4):
    a = TAU * i / 4
    hh.lathe([(.0043, 0), (.0040, .0029), (0, .0031)], (.083 + .0098 * cos(a), .0178, -.020 + .0098 * sin(a) + .038 - .0), "moulded", 14, caps=False, colour=(ORANGE, CREAM)[i % 2])
for w_, d_ in ((.0210, .0068), (.0068, .0210)):  # a cross for the other thumb
    hh.box((w_, .0040, d_), (-.083, .0190, -.0135), "moulded", bevel=.0008, colour=BLACKISH)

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
dry_ = spare("desk_mug_dry", *on(DM, (.31, DT, .36), (0, 0, 0)), smooth_angle=50)
for m_, drink in ((mug_, "#26140b"), (dry_, None)):
    with finely(m_):
        cup(m_, (0, 0, 0), .095, .042, 60, drink, rim=glaze("#8a5a34"))
dry_.lathe([(.0275, .0068), (.0265, .0074), (0, .0072)], (0, 0, 0), "paint_gloss", 20, caps=False, colour="#5a3a22")          # what is always left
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
YC, RA = -.075, .0865                            # where the middle of the arc is, and how wide
arc = lambda a, k: V(k * sin(math.radians(a)), YC + k * cos(math.radians(a)), 0)
with finely(hp, .0108):
    strap(hp, [arc(a, RA) for a in range(-84, 85, 28)], .0135, .0020, (0, 0, 1), "bare_metal", grey(1.0), 2, 4, .4)                         # a spring of steel
    strap(hp, [arc(a, RA - .0045) for a in range(-54, 55, 18)], [.018, .028, .030, .030, .030, .028, .018], [.004, .0090, .0100, .0100, .0100, .0090, .004], (0, 0, 1), "hide", "#5a3a26", 1, 6, .5)     # a pad on it
    for a in range(-40, 41, 16):                 # sewn through
        hp.tube([arc(a, RA + .0012) + V(0, 0, z) for z in (-.0125, .0125)], .0008, "hide", seg=3, colour="#2a1a12")
    for s in (-1, 1):
        e_ = arc(s * 84, RA)
        hp.box((.0060, .0220, .0175), tuple(e_ + V(s * .0006, .002, 0)), "moulded", (0, 0, -s * 6), bevel=.002, colour=INK)                 # the slider, and a rod out of it
        hp.tube([e_ - V(0, .004, 0), V(s * .0872, -.0605, 0)], .0021, "bare_metal", seg=8)
        x_ = s * .0872
        hp.tube([(x_, -.105 + .0455 * sin(t), .0455 * cos(t)) for t in [math.radians(q) for q in range(-6, 187, 24)]], .0027, "bare_metal", seg=5, _smooth=True, ends="round", colour=grey(.9))      # a fork that lets the cup turn
        for z in (-1, 1):
            hp.lathe([(.0052, -.0040), (.0052, .0025), (.0036, .0036), (0, .0036)], (x_, -.107, z * .0430), "moulded", 12, stand((0, 0, z)), caps=False, colour=INK)
        way = stand((s, 0, 0))
        c_ = (s * .070, -.105, 0)
        hp.lathe([(.0365, -.0045), (.0400, .0), (.0395, .0100), (.0265, .0180)], c_, "moulded", 34, way, caps=False, colour="#2c3331")
        hp.lathe([(.0270, .0170), (.0262, .0204), (.0226, .0190), (0, .0190)], c_, "paint_gloss", 24, way, caps=False, colour=glaze(ORANGE))
        for k in range(3):                       # slots that let the bass out
            hp.box((.0012, .0024, .024 - .006 * abs(k - 1)), (s * .0893, -.105 + (k - 1) * .0075, 0), "moulded", bevel=0, colour="#0b0d0d")
        hp.lathe([(0, -.0072), (.0205, -.0072), (.0225, -.0130), (.0290, -.0172), (.0360, -.0138), (.0380, -.0075), (.0365, -.0045)], c_, "hide", 34, way, caps=False, colour=lambda q, c_=c_: rgb("#1f1712") if math.hypot(q[1] - c_[1], q[2]) < .0215 else rgb("#5a3a26"))          # the cushion, and cloth inside it
    # Its cable, wound like the one of an old telephone.
    curl = [(.0725 + .0068 * cos(t), -.178 - .0050 * t / TAU * 1.0, .0068 * sin(t)) for t in [TAU * i / 5 for i in range(24)]]
    hp.tube([(.0745, -.1420, 0), (.0745, -.1540, 0)], .0036, "moulded", seg=8, colour=INK, ends="round")
    hp.tube([*through([(.0745, -.1500, 0), (.0750, -.1640, .001), curl[0]], 0, 4)[0], *curl[1:], *through([curl[-1], (.0745, -.2240, .003), (.0700, -.2400, .002)], 0, 4)[0][1:]], .0019, "moulded", seg=3, _smooth=True, colour="#16181a")
    hp.tube([(.0702, -.2385, .002), (.0660, -.2560, .001)], [.0036, .0030], "moulded", seg=8, colour=INK, ends="round")
    hp.tube([(.0660, -.2560, .001), (.0630, -.2690, .0)], .0017, "brass", seg=8, ends="round")
# What they hang from: a peg on the clamp's pipe, turned up at its end.
desk.tube([(.94, 1.9205, RIG + .036), (.94, 1.9385, RIG + .062), (.94, 1.9385, RIG + .100), (.94, 1.955, RIG + .110)], .0055, "bare_metal", seg=8, _smooth=True, ends="round", colour=grey(.6))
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


ROOTS = [[(-.50, .06), (-.32, -.07), (-.14, .05), (.14, -.06), (.32, .07), (.50, -.05)], [(-.48, 0), (-.30, .05), (-.13, -.04), (.18, 0), (.44, 0)], [(-.46, .04), (-.24, -.04), (.02, .05), (.26, -.03), (.48, .04)]]


def earth(x, y, lv):
    """Compost in a tray: heaped round each stem, sunk along the sides where the water runs, with lumps and bits of bark on it."""
    zc = GD / 2 + .01

    def high(px, pz):
        e = min(.275 - abs(px - x), .145 - abs(pz))
        near = max(math.exp(-((px - a) ** 2 + (pz - b) ** 2) / .0022) for a, b in ROOTS[lv])
        return y + .061 - .010 * smooth(1 - e / .035) + .0075 * near + .0095 * n3((px * 26, pz * 26, lv), 1, 3) + .0060 * n3((px * 60, pz * 60, lv), 1, 8)
    tone = lambda q: grey(clamp(.60 + 1.2 * n3(q, 34, lv) + .8 * n3(q, 90, 2) + 22 * (q[1] - y - .063), .45, 2.3))
    gr.sheet(lambda u, v: V(x + (u - .5) * .55, high(x + (u - .5) * .55, (v - .5) * .29), zc + (v - .5) * .29), 10, 6, "soil", colour=tone, soft_to=25)
    for i in range(9):
        px, pz = x + leafy.uniform(-.25, .25), leafy.uniform(-.125, .125)
        k = leafy.uniform(.0035, .0085)
        crumbs(gr, (px, high(px, pz) + k * .25, zc + pz), k, "soil", leafy.choice((grey(.8), grey(1.5), (2.6, 2.1, 1.7), (3.0, 2.7, 2.2) if i % 4 == 0 else grey(1.1))), leafy)


for lv, y in enumerate(SHELF):
    gr.box((GW_ - .04, .012, GD - .02), (0, y - .010, GD / 2 + .01), "bare_metal", bevel=.002, colour=grey(.5))
    for x in (-.31, .31):                        # a tray of earth
        gr.loft([[(x + a * k, y + yy, GD / 2 + .01 + b * k) for a, b in corners(.58, .32, .03, 3)] for yy, k in ((-.002, .93), (.075, 1), (.080, 1.02), (.080, .985), (.052, .96))][:5], "moulded", soft=False, colour="#2a302f")
        earth(x, y, lv)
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
paint_ = glaze("#c9742c", .80)
with finely(wc, .0235):
    wc.lathe([(0, .0040), (.0900, .0), (.0955, .0024), (.0935, .0085), (.0935, .0600), (.0950, .0638), (.0935, .0675), (.0935, .1560), (.0958, .1610),
              (.0860, .1710), (.0630, .1775), (.0600, .1800), (.0580, .1765), (.0900, .1600), (.0905, .0090), (0, .0080)], (0, 0, 0), "paint_gloss", 40, colour=paint_)
    wc.finest = .0085                            # the rest of it is slimmer
    wc.curve([(0, .0300, .0800), (0, .0400, .1080), (0, .0800, .1530), (0, .1420, .2030), (0, .2000, .2440), (0, .2230, .2620)], [.0230, .0205, .0165, .0135, .0118, .0112], "paint_gloss", seg=12, steps=2, colour=paint_)
    wc.lathe([(.0250, .0), (.0275, .0020), (.0255, .0050)], (0, .0355, .0915), "paint_gloss", 14, stand((0, .42, 1)), caps=False, colour=paint_)                  # soldered on
    strap(wc, [(0, .1560, .0920), (0, .1610, .1300), (0, .1530, .2070)], .0130, .0030, (1, 0, 0), "paint_gloss", paint_, 1, 4, .5)                                    # and held off by a stay
    ros = stand((0, .7, .7))
    wc.lathe([(0, -.0140), (.0125, -.0120), (.0300, .0115), (.0330, .0150), (.0310, .0190), (.0200, .0230), (0, .0250)], (0, .2300, .2700), "brass_dull", 22, ros, caps=False)
    wc.finest = .003
    rm = place((0, .2300, .2700), ros)
    for k_, n_ in ((0, 1), (.0085, 5), (.0175, 9)):
        for i in range(n_):
            a = TAU * i / n_
            wc.lathe([(.0013, .0252 - k_ * k_ * 6.6), (0, .0255 - k_ * k_ * 6.6)], tuple(rm @ V(k_ * cos(a), 0, k_ * sin(a))), "moulded", 4, ros, caps=False, colour="#0c0a06")
    strap(wc, [(0, .0560, -.0920), (0, .0700, -.1150), (0, .1250, -.1390), (0, .1950, -.1320), (0, .2500, -.0920), (0, .2700, -.0300), (0, .2420, .0330), (0, .1760, .0680)], [.0240, .0180, .0170, .0190, .0210, .0200, .0170, .0210], [.0050, .0042, .0042, .0060, .0070, .0060, .0042, .0040], (1, 0, 0), "paint_gloss", "#22282a", 2, 6, .7)
rub_edges(gr, "enamel")
