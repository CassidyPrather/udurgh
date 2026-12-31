"""The rest of where she lives: the bench, the noodle corner with the one violet sign, the hole that lets the city in, the pipes, and the
tunnel."""
from bunker_base import *
from bunker_shell import HOME, TUNNEL, SHAFT, SHAFT_R, RING, home_h, tunnel_h, WIN, win_m, LOWY, BASE
from bunker_home import W, IRON_, wood, woodd, drab, darkp, bowl, can, sticks, pad, up_pad, leaf_, CAN
from shell import along
import crockery
import furniture as f
from random import Random

# -- the bench -----------------------------------------------------------------------------------------------------------------------
BM = W(1, 1.82)
bench = r.part("workbench", *on(BM, (0, 0, 0)), solid=True, smooth_angle=36, lm=1.5)
BT = .90
for z in (.10, .245, .39, .535):                 # four thick planks, burnt and drilled
    bench.box((1.92, .055, .139), (0, BT - .0275, z + .03), "enamel", bevel=.007, colour=worn("#8a6640", 3, .62, 1.12, z * 30))
bench.box((1.92, .06, .022), (0, BT - .045, .652), "bare_metal", bevel=.004, colour=grey(.55))
for i in range(5):
    bolt(bench, (-.84 + i * .42, BT - .045, .664), (0, 0, 1), .009, washer=False)
for x in (-.88, .88):
    for z in (.10, .58):
        bench.box((.06, BT - .055, .06), (x, (BT - .055) / 2, z), "enamel", bevel=.006, colour=drab)
        bench.box((.11, .010, .11), (x, .005, z), "enamel", bevel=.002, colour=drab)
    bench.box((.045, .045, .44), (x, .80, .34), "enamel", bevel=.005, colour=drab)
bench.box((1.80, .03, .50), (0, .20, .34), "enamel", bevel=.005, colour=worn("#7a5a38", 3, .7, 1.1, 4))
bench.box((1.70, .05, .04), (0, .80, .10), "enamel", bevel=.005, colour=drab)
# Under it: a crate of rags, a battery, a box of bolts, a coil of cable.
bench.box((.36, .24, .30), (-.62, .335, .34), "enamel", (0, 6, 0), bevel=.012, colour=worn(ORANGE, 4, .7, 1.05, 2))
for s in (-1, 1):
    bench.lathe([(.022, 0), (.020, .028), (0, .030)], (-.62 + s * .11, .455, .26), "bare_metal", 14, caps=False)
    bench.box((.05, .02, .30), (-.62 + s * .15, .463, .34), "moulded", (0, 6, 0), bevel=.005, colour=INK)
for j in range(4):
    a0 = j * .9
    bench.tube([(-.12 + (.17 + .008 * sin(j * 2)) * cos(TAU * i / 15 + a0), .234 + j * .026, .34 + (.17 + .008 * cos(j * 3)) * sin(TAU * i / 15 + a0)) for i in range(16)], .0135, "moulded", seg=5, colour="#c4632a", _smooth=True)
bench.box((.42, .20, .32), (.36, .317, .34), "enamel", (0, -4, 0), bevel=.008, colour=worn("#4a5550", 4, .8, 1.1, 1))
for i in range(3):
    bench.box((.12, .075, .012), (.36 - .13 + .13 * i, .35, .507), "moulded", (0, -4, 0), bevel=.003, colour=(CREAM, ORANGE, "#5f8f82")[i])
# Drawers under the right end of the top; one opens.
bench.box((.46, .012, .46), (.58, .642, .37), "enamel", bevel=.002, colour=drab)
for x in (.345, .815):
    bench.box((.012, .21, .46), (x, .74, .37), "enamel", bevel=.002, colour=drab)
bd = r.part("bench_drawer", *on(BM, (.58, .742, .60)), smooth_angle=36, turned=True, loose=True, hinge=dict(slide=[0, 0, .30], seconds=.5, text="Drawer", sound="drawer_0", shuts="wood_1"))
bd.box((.445, .180, .016), (0, 0, 0), "enamel", bevel=.005, colour=worn("#5a675f", 3, .8, 1.12, 2))
bd.tube([(-.08, .02, .006), (-.08, .02, .032), (.08, .02, .032), (.08, .02, .006)], .006, "bare_metal", seg=7)
bd.box((.42, .006, .40), (0, -.078, -.21), "enamel", bevel=0, colour=darkp)
for x in (-.208, .208):
    bd.box((.006, .10, .40), (x, -.030, -.21), "enamel", bevel=0, colour=darkp)
bd.box((.42, .10, .006), (0, -.030, -.41), "enamel", bevel=0, colour=darkp)
own = Random(4)
for i in range(11):                              # nuts of all sizes
    k = own.uniform(.006, .014)
    bd.lathe([(k * .5, 0), (k, 0), (k, k * .8), (k * .5, k * .8), (k * .5, 0)], (own.uniform(-.17, .0), -.074, own.uniform(-.36, -.05)), "bare_metal", 6, (0, own.uniform(0, 60), 0), caps=False, facets=True, colour=grey(own.uniform(.5, 1)))
bd.box((.16, .045, .30), (.11, -.052, -.20), "enamel", bevel=.006, colour=ORANGE)


def spanner(p, m, long, mat="bare_metal", tone=1.0):
    """A ring at one end and a jaw at the other, long between their middles; flat in the xy of m, y along it."""
    w = long * .055 + .004
    t = long * .030 + .002
    rj, rr = w * 1.55, w * 1.30
    c = grey(tone)
    jaw = []
    for a in (250, 215, 180, 145, 118):
        jaw.append((rj * cos(math.radians(a - 90 + 0)) * 1, long / 2 + rj * sin(math.radians(a - 90 + 0))))
    left = [(-w * .42, long / 2 - rj * .95), (-rj * .92, long / 2 - rj * .38), (-rj, long / 2 + rj * .25), (-rj * .72, long / 2 + rj * .92), (-rj * .42, long / 2 + rj * .92), (-rj * .42, long / 2 - .02 * rj), (-rj * .22, long / 2 - rj * .24)]
    out = [(x, y) for x, y in left] + [(-x, y) for x, y in left[::-1]] + [(w * .30, 0), (w * .42, -long / 2 + rr * .9)] + [(-w * .42, -long / 2 + rr * .9), (-w * .30, 0)]
    plate(p, [m @ V(x, y, t / 2) for x, y in out], t, mat, t * .22, colour=c, out=m.to_3x3() @ V(0, 0, 1))
    p.lathe([(rr * .62, -t * .62), (rr * .9, -t * .62), (rr, -t * .4), (rr, t * .4), (rr * .9, t * .62), (rr * .62, t * .62), (rr * .62, -t * .62)], tuple(m @ V(0, -long / 2, 0)), mat, 14, stand(m.to_3x3() @ V(0, 0, 1)), caps=False, colour=c)


# A board for the tools, each in its place, and one place empty.
peg = r.part("tool_board", *on(BM, (0, 1.60, .0)), smooth_angle=36, lm=1.5, touch=dict(sounds=["metal_0", "tink_3"], volume=.3))
peg.box((1.86, .86, .020), (0, 0, .030), "enamel", bevel=.004, colour=worn("#7e8a80", 3, .85, 1.1, 1))
for y in (-.415, .415):
    peg.box((1.90, .035, .035), (0, y, .032), "enamel", bevel=.004, colour=drab)
for x in (-.93, .93):
    peg.box((.035, .86, .035), (x, 0, .032), "enamel", bevel=.004, colour=drab)
hook = lambda x, y, d=.03: peg.tube([(x, y, .038), (x, y, .045 + d), (x, y + .012, .050 + d)], .0028, "bare_metal", seg=6)
for i in range(8):
    L = .30 - .024 * i
    x = -.82 + .072 * i - .0024 * i * i
    if i == 5:                                   # that one is out, and one sees where it goes
        plate(peg, [(x - .012, .30 - L, .0415), (x + .012, .30 - L, .0415), (x + .015, .30, .0415), (x - .015, .30, .0415)], .002, "moulded", 0, colour="#5a645d", out=(0, 0, 1))
        hook(x, .30)
        continue
    spanner(peg, place((x, .315 - L / 2, .058), (0, 0, 180 + (2, -3, 1, 0, 2, 0, -2, 1)[i])), L)
    hook(x, .312)
for i in range(6):                               # screwdrivers through a rail
    x = -.21 + i * .055
    c = (ORANGE, ORANGE, INK, "#4f8f80", INK, CREAM)[i]
    peg.lathe([(.006, 0), (.012, .006), (.0125, .030), (.010, .045), (.013, .075), (.011, .092), (0, .096)], (x, .245, .072), "moulded", 12, caps=False, colour=c)
    peg.tube([(x, .245, .072), (x, .245 - .10 - .012 * (i % 4), .072)], .0034, "bare_metal", seg=7)
peg.box((.34, .010, .055), (-.072, .243, .062), "bare_metal", bevel=.002, colour=grey(.6))


def pliers(m, long, tone):
    for s in (-1, 1):
        h = [m @ V(s * .006, 0, 0), m @ V(s * .020, -long * .22, 0), m @ V(s * .024, -long * .45, 0), m @ V(s * .015, -long * .72, 0)]
        peg.curve(h, [.0052, .0078, .0078, .0060], "moulded", seg=8, steps=3, colour=tone)
        plate(peg, [m @ V(s * x, y, .006) for x, y in ((.0005, .0), (.016, .004), (.015, .025), (.007, long * .26), (.0005, long * .26))], .012, "bare_metal", .002, colour=grey(.6), out=m.to_3x3() @ V(0, 0, 1))
    peg.lathe([(.014, -.007), (.014, .008), (.009, .010), (0, .010)], tuple(m @ V(0, .002, 0)), "bare_metal", 14, stand(m.to_3x3() @ V(0, 0, 1)), caps=False)


pliers(place((.17, .20, .058), (0, 0, 3)), .20, ORANGE)
pliers(place((.255, .19, .058), (0, 0, -4)), .18, "#4f8f80")
# A saw for metal, a hammer, two rolls of tape, a square, a pair of snips and ear defenders.
peg.tube([(.36, .30, .058), (.36, .34, .058), (.72, .34, .058), (.72, .28, .058)], .008, "enamel", seg=8, colour=ORANGE)
peg.box((.36, .012, .002), (.54, .282, .058), "bare_metal", bevel=0, colour=grey(.7))
peg.tube([(.72, .30, .058), (.765, .27, .058), (.775, .20, .058), (.755, .185, .058)], [.012, .014, .014, .011], "moulded", seg=8, colour=INK)
peg.tube([(.50, .16, .062), (.52, -.13, .062)], [.011, .014], "enamel", seg=10, colour=wood, ends="round")
peg.lathe([(.015, -.055), (.019, -.050), (.019, -.030), (.013, -.022), (.013, .022), (.010, .060), (.003, .068)], (.498, .165, .062), "bare_metal", 14, (0, 0, 86), colour=grey(.5))
for x, c in ((.66, "#23282a"), (.76, ORANGE)):
    peg.lathe([(.022, -.012), (.045, -.012), (.045, .012), (.022, .012), (.022, -.012)], (x, .07, .058), "moulded", 24, stand((0, 0, 1)), caps=False, colour=c)
    hook(x, .085)
peg.box((.018, .22, .004), (.62, -.16, .046), "bare_metal", bevel=.001)
peg.box((.13, .018, .010), (.675, -.262, .048), "enamel", bevel=.002, colour=wood)
for i, c in enumerate(("#c4632a", "#16181a", "#2f6f62", "#b9b39c")):  # reels of wire on a rod
    peg.lathe([(.034, -.022), (.034, -.018), (.026, -.018), (.027, .018), (.034, .018), (.034, .022)], (-.76 + i * .054, -.16, .080), "moulded", 18, (0, 0, 90), colour=c)
peg.tube([(-.80, -.16, .080), (-.56, -.16, .080)], .005, "bare_metal", seg=6)
for x in (-.80, -.56):
    peg.tube([(x, -.16, .080), (x, -.16, .036)], .005, "bare_metal", seg=6)
for i in range(5):                               # bins of small things
    x = -.40 + i * .125
    peg.loft([[(x + a, -.355 + yy, .042 + z) for a, z in ((-.054, 0), (.054, 0), (.054, d), (-.054, d))] for yy, d in ((0, .075), (.050, .105), (.052, .100), (.010, .07))], "moulded", soft=False, colour=("#4f8f80", ORANGE, CREAM, "#4f8f80", INK)[i])
    peg.box((.108, .090, .005), (x, -.310, .043), "moulded", bevel=0, colour=("#4f8f80", ORANGE, CREAM, "#4f8f80", INK)[i])
    for j in range(4):
        k = own.uniform(.008, .012)
        peg.lathe([(k, 0), (k, k), (0, k)], (x + own.uniform(-.04, .04), -.318, .055 + own.uniform(0, .06)), "bare_metal", 6, (own.uniform(-50, 50), 0, own.uniform(-50, 50)), caps=False, facets=True, colour=grey(own.uniform(.5, 1)))
peg.card(.20, .27, (.79, -.20, .0415), "prints", uv_box=POSTER[2])
r.spot("art", *on(BM, (.79, 1.40, .0415)), name="on the tool board", size=[.20, .27], framed=False, title="A plan of something with six wheels")
# The vice, on its corner.
vm = place((-.62, BT, .52), (0, 0, 0))
vt = worn("#4a6f66", 6, .7, 1.15, 3)
bench.lathe([(.075, 0), (.075, .014), (.050, .022), (.045, .045)], (-.62, BT, .50), "enamel", 20, caps=False, colour=vt)
bench.box((.095, .075, .16), (-.62, BT + .078, .47), "enamel", bevel=.012, segments=2, colour=vt)
bench.box((.15, .050, .045), (-.62, BT + .138, .535), "enamel", bevel=.008, colour=vt)
bench.box((.15, .050, .045), (-.62, BT + .138, .615), "enamel", bevel=.008, colour=vt)
bench.box((.085, .065, .060), (-.62, BT + .085, .635), "enamel", bevel=.010, colour=vt)
bench.box((.050, .040, .14), (-.62, BT + .075, .58), "bare_metal", bevel=.004, colour=grey(.6))
for z in (.5595, .5905):
    bench.box((.148, .030, .008), (-.62, BT + .147, z), "bare_metal", bevel=.001, colour=grey(.8))
bench.tube([(-.62, BT + .075, .66), (-.62, BT + .075, .715)], .013, "bare_metal", seg=12)
bench.tube([(-.71, BT + .045, .700), (-.53, BT + .105, .700)], .0065, "bare_metal", seg=8)
for q in ((-.71, BT + .045, .700), (-.53, BT + .105, .700)):
    bench.ball(.011, q, "bare_metal", seg=10)
bench.lathe([(.022, -.013), (.022, .013)], (-.62, BT + .155, .575), "bare_metal", 6, stand((1, 0, 0)), facets=True, colour=grey(.7))
# One link of the track is on the bench, with a brush and the pin that would not come out.
lm_ = place((.10, BT + .004, .42), (0, 24, 0))
q = lambda x, y, z: tuple(lm_ @ V(x, y, z))
e = turn_of(lm_)
bench.box((.52, .044, .126), q(0, .022, 0), "bare_metal", e, bevel=.006, colour=grey(.45))
for x in (-.135, .135):
    bench.box((.235, .024, .108), q(x, .055, 0), "tyre", e, bevel=.006, colour=worn(grey(.5), 7, .75, 1.15, 5))
for x in (-.275, .275):
    bench.box((.036, .055, .15), q(x, .026, 0), "bare_metal", e, bevel=.006, colour=grey(.45))
bench.tube([q(-.24, .012, .13), q(.22, .012, .15)], .011, "bare_metal", seg=10)
bench.box((.17, .016, .030), (.52, BT + .012, .50), "enamel", (0, 50, 0), bevel=.005, colour=wood)
bench.box((.09, .020, .024), tuple(place((.52, BT + .008, .50), (0, 50, 0)) @ V(.045, -.0, 0)), "wool", (0, 50, 0), bevel=0, colour=INK)
# A rag, a tin of grease.
bench.sheet(lambda u, v: V(-.30 + (u - .5) * .26 + .02 * n3((v * 3, 0, 0), 1), BT + .006 + .020 * abs(n3((u * 4, v * 4, 0), 1.2, 3)), .34 + (v - .5) * .24 + .02 * n3((u * 3, 1, 0), 1)), 10, 9, "wool", thick=.004, colour=worn("#c08a5a", 6, .5, 1.1, 1))
with finely(bench, .014):
    bench.lathe([(0, 0), (.0485, 0), (.050, .003), (.050, .056), (.0522, .0575), (.0520, .0640), (.0470, .0645), (.0462, .050), (.030, .046), (0, .051)], (-.36, BT, .17), "paint_gloss", 30, caps=False, colour=lambda q: rgb("#7c5a24") if q[1] < BT + .0555 and math.hypot(q[0] + .36, q[2] - .17) < .0463 else glaze("#c9742c"))
# Glasses with bolts in them, in a row at the back. They break.


def bolts_in(p, O, rad, many, n=5):
    """A heap of bolts and nuts, each lying on those below it."""
    for i in range(many):
        k, row = own.uniform(.0052, .0080), i // n
        a, d = i * 2.51 + row, rad * (.62 if i % n else .08)
        c = V(d * cos(a), .0145 + row * .0115 + own.uniform(-.001, .002), d * sin(a))
        b, tone = own.uniform(0, TAU), grey(own.uniform(.55, 1.05))
        way = V(cos(b), own.uniform(-.30, .30), sin(b))
        if i % 4 == 3:
            p.lathe([(k * .55, 0), (k * 1.1, 0), (k * 1.1, k * .9), (k * .55, k * .9), (k * .55, 0)], tuple(O + c), "bare_metal", 6, stand(way + V(0, 1.2, 0)), caps=False, facets=True, colour=tone)
            continue
        long = min(k * 3.4, rad * .95)
        at = tuple(O + c - way.normalized() * (long + k) * .45)
        p.lathe([(0, 0), (k, 0), (k, k * .72), (0, k * .72)], at, "bare_metal", 6, stand(way), caps=False, facets=True, colour=tone)
        p.lathe([(k * .52, k * .6), (k * .50, long + k * .6), (0, long + k * .72)], at, "bare_metal", 5, stand(way), caps=False, colour=tone)


for k, x in enumerate((.34, .45, .56)):
    A, B = on(BM, (x, BT, .15), (0, 0, 0))
    j = bench if k else r.part("bolt_jar", A, B, smooth_angle=50, loose=True, turned=True, grab=dict(name="Jar of bolts", mass=.4, sounds=["jar_1", "jar_3"], volume=.35), shatter=dict(of="glass", count=22, mends=300, open=True))
    O = V(x, BT, .15) if k else V(0, 0, 0)
    with finely(j, .013 if k else .0098):
        glass_jar(j, tuple(O), .108, .041, 18 if k else 24, walls=not k)
        screw_lid(j, tuple(O + V(0, .0985, 0)), .0365, .0225, glaze((ORANGE, "#3a4144", "#4f8f80")[k]), 16 if k else 26)
        bolts_in(j, O, .034, 5 if k else 11)
# A lamp on an arm that reaches over.
al = r.part("bench_lamp", *on(BM, (.86, BT + .30, .06)), smooth_angle=45, lamp=dict(bulb="phosphor", light=dict(at=[-.45, .30, .34], colour="#a8ffe0", power=1.7, reach=2.8)))
al.box((.06, .10, .03), (0, 0, .0), "enamel", bevel=.005, colour=INK)
for a, b in (((0, 0, .02), (.02, .42, .10)), ((.02, .42, .10), (-.36, .50, .34))):
    for dz in (-.012, .012):
        al.tube([V(a) + V(0, 0, dz), V(b) + V(0, 0, dz)], .006, "bare_metal", seg=7)
for q_ in ((0, 0, .02), (.02, .42, .10), (-.36, .50, .34)):
    al.lathe([(.017, -.022), (.017, .022)], q_, "enamel", 14, stand((0, 0, 1)), colour=INK)
hm = place((-.50, .455, .42), (0, 32, 8))
al.tube([(-.36, .50, .34), hm @ V(0, .02, 0)], .008, "bare_metal", seg=8)
al.loft([[tuple(hm @ V(x * k, y, z * k)) for x, z in corners(.44, .10, .03, 3)] for y, k in ((-.018, 1), (.008, 1), (.028, .80))], "enamel", soft=False, colour=ORANGE)
al.box((.40, .012, .055), tuple(hm @ V(0, -.017, 0)), "phosphor", turn_of(hm), bevel=.004)

# What one can take away and use.
wr = r.part("big_wrench", *on(BM, (.62, BT + .016, .36), (90, 118, 0)), smooth_angle=36, turned=True, loose=True, grab=dict(name="Big wrench", mass=2.4, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .30, 0], radius=.10, sounds=["metal_0", "metal_3"], volume=.5))
out = [(-.016, -.27), (.016, -.27), (.020, -.10), (.016, .15), (.030, .19), (.052, .215), (.058, .27), (.040, .335), (.016, .345), (.010, .285), (-.012, .262), (-.040, .262), (-.050, .23), (-.030, .20), (-.018, .15), (-.022, -.10)]
plate(wr, [(x, y, .013) for x, y in out], .026, "bare_metal", .005, colour=grey(.85), out=(0, 0, 1))
plate(wr, [(x, y, .011) for x, y in ((-.052, .268), (-.018, .268), (-.010, .295), (-.018, .338), (-.034, .335), (-.056, .300))], .022, "bare_metal", .004, colour=grey(.7), out=(0, 0, 1))
wr.lathe([(.013, -.016), (.013, .016)], (-.034, .245, 0), "bare_metal", 14, (0, 0, 90), colour=grey(.5))
wr.lathe([(.010, -.0145), (.010, .0145)], (0, -.245, 0), "moulded", 12, stand((0, 0, 1)), colour="#0b0b0b")
wr.box((.026, .16, .028), (0, -.15, 0), "moulded", bevel=.008, colour=ORANGE)
bt = r.part("blow_torch", *on(BM, (-.08, BT, .17), (0, 40, 0)), smooth_angle=45, turned=True, loose=True, grab=dict(name="Blowtorch, lit", mass=.7, tags_out=["Fire", "Hot"], tip=[0, .275, .150], radius=.045, sounds=["ignite"], volume=.4, home_after=90))
with finely(bt, .0118):
    green = glaze("#3f7f74", .85)
    bt.lathe([(0, .0040), (.0370, .0), (.0425, .0012), (.0440, .0060), (.0440, .0094), (.0450, .0110), (.0450, .1440), (.0438, .1460), (.0446, .1485), (.0415, .1620), (.0320, .1765), (.0215, .1835), (.0205, .1900), (0, .1900)],
             (0, 0, 0), "paint_gloss", 36, colour=lambda q: rgb("#8f9490") if q[1] < .0095 else green)                                      # drawn steel, with a foot crimped on
    for y0, y1, c in ((.0460, .0530, glaze(ORANGE)), (.0530, .1060, glaze(CREAM, .85)), (.1060, .1100, "#1d2324")):                          # a paper round it
        bt.lathe([(.0466, y0), (.0466, y1)], (0, 0, 0), "paint_gloss", 36, caps=False, colour=c)
    bt.lathe([(.0185, .1890), (.0185, .1960), (.0165, .1975), (.0165, .2140), (.0110, .2210), (.0105, .2260), (0, .2265)], (0, 0, 0), "brass_dull", 18, caps=False)
    bt.lathe([(.0070, .0), (.0070, .0100)], (0, .2060, -.0150), "brass_dull", 12, stand((0, 0, -1)), caps=False)
    for i in range(8):                           # the valve, with ribs for a thumb
        a = TAU * i / 8
        bt.box((.0058, .0030, .0125), (.0165 * cos(a), .2060 + .0165 * sin(a), -.0312), "moulded", (0, 0, math.degrees(a) + 90), bevel=0, colour=ORANGE)
    bt.lathe([(0, .0), (.0160, .0), (.0168, .0110), (.0145, .0135), (0, .0135)], (0, .2060, -.0245), "moulded", 16, stand((0, 0, -1)), caps=False, colour=ORANGE)
    bt.curve([(0, .2230, 0), (0, .2370, .0020), (0, .2520, .0150), (0, .2600, .0360), (0, .2640, .0560)], .0056, "brass", seg=8, steps=2)
    bt.lathe([(.0056, -.0020), (.0085, .0), (.0085, .0080), (.0056, .0095)], (0, .2600, .0360), "brass", 6, stand((0, .20, 1)), caps=False, facets=True)
    nose = stand((0, .22, 1))
    bt.lathe([(0, -.0060), (.0100, -.0040), (.0112, .0120), (.0136, .0165), (.0136, .0460), (.0142, .0500), (.0128, .0503), (.0118, .0200), (0, .0180)], (0, .2620, .0500), "bare_metal", 18, nose, caps=False,
             colour=lambda q: mix(grey(.62), "#5a4a78", smooth((q[2] - .080) / .022)))                                                      # steel goes blue where it has been hot
    nm = place((0, .2620, .0500), nose)
    for i in range(5):                           # where it draws air
        a = TAU * i / 5
        d = nm.to_3x3() @ V(cos(a), 0, sin(a))
        bt.lathe([(.0021, 0), (0, .0001)], tuple(nm @ V(.01125 * cos(a), .0060, .01125 * sin(a))), "moulded", 5, stand(d), caps=False, colour="#060707")
    # The flame is a shape of its own. The one called flame_blue turns to face whoever looks and stands about the part's origin, a metre wide: held in a hand it lay across the bench.
    fl = tuple(nm @ V(0, .0470, 0))
    bt.lathe([(0, 0), (.0100, .0060), (.0092, .0200), (.0060, .0380), (0, .0600)], fl, "torch_flame", 14, nose, caps=False)
    bt.lathe([(0, 0), (.0056, .0050), (.0040, .0150), (0, .0260)], fl, "torch_flame", 10, nose, caps=False, colour=(1.4, 2.2, 3))
sp = r.part("spray_bottle", *on(BM, (-.86, BT, .20), (0, -30, 0)), smooth_angle=45, turned=True, loose=True, grab=dict(name="Spray bottle", mass=.5, tags_out=["Water", "Wet"], pour=dict(lip=[0, .245, .075], tags=["Water", "Wet"]), tip=[0, .245, .10], radius=.07, sounds=["drip_1", "rubber_0"], volume=.35))


def section(w, y0, y1, z, k=.45, n=2):
    """Across something that is wide and tall and runs along z, with soft shoulders."""
    return [(x, (y0 + y1) / 2 + y, z) for x, y in corners(w, y1 - y0, min(w, y1 - y0) * k, n)]


with finely(sp, .0098):
    sp.lathe([(0, .0030), (.0365, .0), (.0395, .0050), (.0385, .0110), (.0385, .1040), (.0345, .1340), (.0285, .1520), (.0158, .1760), (.0145, .1880), (0, .1880)], (0, 0, 0), "glass_green", 24, caps=False)
    sp.lathe([(0, .0050), (.0362, .0070), (.0362, .0830), (0, .0815)], (0, 0, 0), "water_clear", 24, caps=False)
    sp.tube([(0, .1900, 0), (.002, .1000, .003), (.010, .0120, .012)], .0022, "moulded", seg=5, colour="#d9dccb")                        # it drinks through this
    ring = lambda y, k: [((.0185 - (.0009 if i % 2 else 0)) * k * cos(TAU * i / 20), y, (.0185 - (.0009 if i % 2 else 0)) * k * sin(TAU * i / 20)) for i in range(20)]
    sp.loft([ring(.1815, .97), ring(.2010, 1), ring(.2030, .90)], "moulded", soft=False, colour=INK)                        # a collar with ribs
    sp.lathe([(.0125, .2010), (.0125, .2190)], (0, 0, 0), "moulded", 12, caps=False, colour=ORANGE)
    sp.loft([section(*q) for q in ((.0130, .2290, .2420, -.0350), (.0235, .2150, .2530, -.0260), (.0250, .2110, .2570, -.0100), (.0250, .2130, .2590, .0080), (.0240, .2240, .2585, .0240), (.0210, .2330, .2540, .0500), (.0170, .2350, .2520, .0520))], "moulded", soft=False, colour=ORANGE)
    for s in (-1, 1):                            # the two halves it is moulded in, and the pin of the trigger
        sp.lathe([(.0030, 0), (.0030, .0008), (0, .0011)], (s * .0118, .2300, .0310), "moulded", 8, stand((s, 0, 0)), caps=False, colour=INK)
        sp.box((.0008, .0050, .0230), (s * .01255, .2440, -.0050), "moulded", bevel=0, colour=times(ORANGE, .55))
    strap(sp, [(0, .2330, .0310), (0, .2200, .0370), (0, .2040, .0400), (0, .1870, .0370), (0, .1710, .0370), (0, .1610, .0430)], [.0130, .0150, .0160, .0165, .0160, .0140], [.0060, .0058, .0050, .0046, .0042, .0034], (1, 0, 0), "moulded", INK, 2, 6, .6)
    sp.tube([(0, .2180, .0100), (0, .2150, .0370)], .0036, "moulded", seg=6, colour="#d9dccb")
    for i in range(6):                          # the nozzle turns
        a = TAU * i / 6
        sp.box((.0026, .0022, .0120), (.0100 * cos(a), .2430 + .0100 * sin(a), .0590), "moulded", (0, 0, math.degrees(a) + 90), bevel=0, colour=CREAM)
    sp.lathe([(.0100, -.0010), (.0100, .0120), (.0086, .0140), (.0040, .0140), (0, .0125)], (0, .2430, .0525), "moulded", 14, stand((0, 0, 1)), caps=False, colour=CREAM)
# A box that something came in. It burns.
cb = r.part("cardboard_box", *on(BM, (-1.26, .0, .34), (0, 16, 0)), smooth_angle=30, burn=dict(takes=11, burnt=ash(on(BM, (-1.26, .0, .34))[0], .26, 7, "cardboard_box_ash"), flame=1.0), touch=dict(sounds=["wood_2", "rustle_2"], volume=.3))
CW, CDp, CHg = .42, .34, .30
for x, z, w, d in ((0, CDp / 2, CW, .008), (0, -CDp / 2, CW, .008), (CW / 2, 0, .008, CDp), (-CW / 2, 0, .008, CDp)):
    cb.box((w, CHg, d), (x, CHg / 2, z), "carton", bevel=.001)
cb.box((CW - .01, .008, CDp - .01), (0, .010, 0), "carton", bevel=0)
for s in (-1, 1):
    hm = place((0, CHg, s * CDp / 2), (s * 38, 0, 0))
    cb.box((CW, .006, .155), tuple(hm @ V(0, .003, s * .078)), "carton", turn_of(hm), bevel=.001)
    hm = place((s * CW / 2, CHg, 0), (0, 0, s * -62))
    cb.box((.155, .006, CDp - .01), tuple(hm @ V(s * .078, .003, 0)), "carton", turn_of(hm), bevel=.001)
for i in range(3):                               # rolls of paper sticking out
    cb.tube([(-.10 + i * .07, .02, -.05 + .04 * i), (-.14 + i * .09, .46 + .05 * i, -.10 + .05 * i)], .020, "enamel", seg=12, colour=(CREAM, "#9db5a8", CREAM)[i])
sticker(cb, 7, place((.02, .15, CDp / 2 + .004)), .13, -8)
rub_edges(bench, "enamel")

# -- noodles -----------------------------------------------------------------------------------------------------------------------------------
NM = W(5, 1.52)
cnt = r.part("noodle_counter", *on(NM, (0, 0, 0)), solid=True, smooth_angle=36, lm=1.5)
CT, CW2 = .90, 1.90
SKX, HBX, FRX = -.58, .20, .62                   # the sink, the burner, the fridge
top = worn(grey(.95), 3, .85, 1.08, 2)
sink = [(SKX + a, .335 + b) for a, b in corners(.44, .36, .05, 4)]
tm_ = about((0, CT, 0), UP)
flat = lambda x, z: tuple((tm_.inverted() @ V(x, CT, z)).xy)
ring_plate(cnt, [flat(*q) for q in ((-CW2 / 2, .015), (CW2 / 2, .015), (CW2 / 2, .64), (-CW2 / 2, .64))], [flat(*q) for q in sink], tm_, .035, "bare_metal", .005, colour=top)
cnt.box((CW2, .09, .014), (0, CT + .045, .020), "bare_metal", bevel=.004, colour=top)
n = len(sink)
rows = [[(SKX + a * k, CT - d, .335 + b * k) for a, b in corners(.44, .36, .05, 4)] for d, k in ((.004, 1), (.030, .985), (.17, .95), (.19, .86))]
for lo, hi in zip(rows, rows[1:]):
    inward(cnt, [[lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]] for i in range(n)], "bare_metal", V(SKX, CT, .335), colour=grey(.7))
inward(cnt, [rows[-1]], "bare_metal", V(SKX, CT, .335), colour=grey(.6))
cnt.lathe([(.030, 0), (.030, .003), (.022, .004), (0, .002)], (SKX, CT - .1895, .335), "bare_metal", 16, caps=False, colour=grey(1.1))
# Doors under the sink, a shelf in the middle, the fridge on the right.
cb_ = worn("#56635b", 2.4, .78, 1.12, 5)
cnt.box((.86, CT - .135, .03), (-.50, .10 + (CT - .135) / 2, .05), "enamel", bevel=0, colour=darkp)
for x in (-.935, -.075, .345, .935):
    cnt.box((.025, CT - .035, .58), (x, (CT - .035) / 2, .32), "enamel", bevel=.004, colour=cb_)
cnt.box((.86, .10, .50), (-.505, .05, .30), "enamel", bevel=.004, colour=INK)
for s, x in ((-1, -.715), (1, -.293)):
    cnt.box((.408, .735, .018), (x, .485, .606), "enamel", bevel=.005, colour=cb_)
    cnt.tube([(x - s * .16, .74, .614), (x - s * .16, .74, .640), (x - s * .16, .62, .640), (x - s * .16, .62, .614)], .0055, "bare_metal", seg=7)
    for i in range(4):
        cnt.box((.20, .010, .004), (x, .20 + i * .026, .616), "moulded", bevel=.001, colour="#0e1110")
cnt.box((.40, .02, .54), (.135, .42, .32), "enamel", bevel=.003, colour=cb_)
cnt.box((.40, .02, .54), (.135, .07, .32), "enamel", bevel=.003, colour=cb_)
cnt.box((.40, .80, .012), (.135, .46, .05), "enamel", bevel=0, colour=darkp)
cnt.lathe([(.10, 0), (.105, .01), (.105, .30), (.09, .33), (.05, .345), (.05, .37), (0, .372)], (.135, .08, .34), "enamel", 24, caps=False, colour=worn(ORANGE, 5, .7, 1.08, 3))                # gas
cable(cnt, [(.135, .45, .34), (.16, .55, .22), (.22, .70, .16), (HBX, .87, .18)], .008, "#c4632a")
for i in range(3):
    cnt.lathe([(.085 - .008 * i, .0), (.092 - .008 * i, .006), (.092 - .008 * i, .10), (.088 - .008 * i, .10), (.086 - .008 * i, .008), (0, .008)], (.13, .432 + i * .040, .34), "bare_metal", 24, caps=False, colour=grey(.9))
# The tap: a valve from some ship.
cnt.tube([(SKX + .02, CT, .09), (SKX + .02, CT + .24, .09), (SKX + .02, CT + .31, .15), (SKX + .02, CT + .30, .25), (SKX + .02, CT + .24, .28)], .013, "brass_dull", seg=12, _smooth=True)
cnt.lathe([(.026, 0), (.026, .008), (.018, .018), (.016, .05)], (SKX + .02, CT, .09), "brass_dull", 18, caps=False)
tap = r.part("sink_tap", *on(NM, (SKX + .12, CT + .06, .09)), smooth_angle=50, touch=dict(sounds=["tap_turns", "drip_0"], volume=.4))
tap.tube([(-.10, .0, 0), (0, 0, 0), (0, .04, 0)], .009, "brass_dull", seg=10)
tap.tube([(.032 * cos(TAU * i / 16), .046, .032 * sin(TAU * i / 16)) for i in range(17)], .006, "enamel", seg=7, _smooth=True, colour=ORANGE)
for a in (0, 90):
    tap.tube([(.03 * cos(math.radians(a)), .046, .03 * sin(math.radians(a))), (-.03 * cos(math.radians(a)), .046, -.03 * sin(math.radians(a)))], .004, "enamel", seg=6, colour=ORANGE)
sw = r.part("sink_water", *on(NM, (SKX, CT - .10, .335)), water=dict(deep=.1, sounds=["splash_0", "drip_1"], volume=.35), freeze=dict(ice="sink_ice", thaws=90), loose=True)
sw.sheet(lambda u, v: ((u - .5) * .405, 0, (v - .5) * .325), 5, 4, "water_clear")
si = spare("sink_ice", *on(NM, (SKX, CT - .10, .335)))
si.sheet(lambda u, v: ((u - .5) * .405, .004 + .006 * abs(n3((u * 5, v * 5, 0), 1.4)), (v - .5) * .325), 7, 6, "puddle_frozen")
with finely(cnt, .015):
    bowl(cnt, (SKX - .05, CT - .186, .30), .075, "#e4ddca")
# Two rings of gas on a plate, one lit, and the pot.
cnt.box((.62, .030, .40), (HBX + .17, CT + .016, .33), "enamel", bevel=.008, colour=INK)
for x in (HBX, HBX + .34):
    cnt.lathe([(.05, .030), (.052, .044), (.040, .048), (0, .048)], (x, CT, .33), "bare_metal", 20, caps=False, colour=grey(.35))
    for i in range(4):
        a = math.radians(45 + 90 * i)
        cnt.tube([(x + .13 * cos(a), CT + .030, .33 + .13 * sin(a)), (x + .13 * cos(a), CT + .068, .33 + .13 * sin(a)), (x + .035 * cos(a), CT + .068, .33 + .035 * sin(a))], .0065, "bare_metal", seg=6, colour=grey(.3))
    cnt.lathe([(.016, 0), (.015, .016), (.006, .020), (0, .020)], (x, CT + .016, .530), "moulded", 16, stand((0, 0, 1)), caps=False, colour=ORANGE)
r.spot("flame", on(NM, (HBX, CT + .058, .33))[0], (0, 0, 0), name="gas_ring", size=[.10, .035, .10], relights=20, light=dict(colour="#ffb066", power=.5, reach=1.2, bulb=.05))
pot = r.part("soup_pot", *on(NM, (HBX, CT + .076, .33), (0, 20, 0)), smooth_angle=45, touch=dict(sounds=["metal_2", "plate_1"], volume=.35))
with finely(pot, .021):
    pot.lathe([(0, .004), (.114, 0), (.121, .010), (.122, .170), (.128, .1745), (.127, .180), (.1200, .180), (.116, .012), (0, .012)], (0, 0, 0), "bare_metal", 44, caps=False, colour=grey(1.05))
    pot.lathe([(.1175, .1360), (0, .1355)], (0, 0, 0), "paint_gloss", 40, caps=False, colour="#8a4a1e")
for s in (-1, 1):
    pot.tube([(s * .120, .135, -.045), (s * .160, .145, -.040), (s * .160, .145, .040), (s * .120, .135, .045)], .008, "bare_metal", seg=8)
pot.lathe([(.022, 0), (.021, .012), (.014, .024), (0, .026)], (.03, .134, .04), "moulded", 12, (10, 0, 8), caps=False, colour="#e9d9b4")
pot.lathe([(.020, 0), (.020, .010), (0, .011)], (-.05, .134, .0), "moulded", 12, (6, 0, -8), caps=False, colour="#6fae4a")
pot.tube([(.05, .10, -.03), (.10, .30, -.09), (.115, .36, -.11), (.120, .345, -.125)], .006, "bare_metal", seg=8)
r.spot("bits", on(NM, (HBX, CT + .42, .33))[0], of="steam", size=[.14, .20, .14], rate=5)
pan = r.part("wok", *on(NM, (HBX + .34, CT + .072, .33), (0, -52, 0)), smooth_angle=60, turned=True, loose=True, grab=dict(name="Wok", mass=1.6, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .06, .05], radius=.14, sounds=["plate_0", "metal_1"], volume=.5))
with finely(pan, .028):
    turned(pan, [(0, .0), (.034, .0014), (.066, .0085), (.100, .0245), (.130, .0480), (.1520, .0745), (.1555, .0785)], (0, 0, 0), "bare_metal", 34, steps=1, colour=worn(grey(.34), 6, .7, 1.4, 1))
    pan.lathe([(.1555, .0785), (.1572, .0805), (.1538, .0815)], (0, 0, 0), "bare_metal", 34, caps=False, colour=grey(.62))
    turned(pan, [(.1538, .0815), (.1490, .0752), (.127, .0500), (.098, .0275), (.066, .0118), (.034, .0045), (0, .0032)], (0, 0, 0), "bare_metal", 34, steps=1, colour=worn(grey(.42), 9, .6, 1.5, 4))
    pan.loft([[(x, y + (.0225 if abs(x) > .02 else .0) * 0, z) for x, y, z in ((-w, y0, z0), (w, y0, z0), (w * .9, y0 + .0032, z0), (-w * .9, y0 + .0032, z0))] for z0, y0, w in ((-.131, .0545, .026), (-.150, .0780, .023), (-.172, .0885, .012), (-.196, .0955, .0085))], "bare_metal", colour=grey(.5))          # a strap that is riveted on, and rolled into a socket
    pan.finest = .0072
    for s in (-1, 1):
        pan.lathe([(.0048, 0), (.0040, .0022), (0, .0030)], (s * .0145, .0680, -.1405), "bare_metal", 10, stand((0, .60, .80)), caps=False, colour=grey(.8))
    hw = (V(0, .1500, -.4200) - V(0, .0940, -.1900)).normalized()
    pan.lathe([(.0095, 0), (.0110, .004), (.0120, .055), (.0142, .060), (.0142, .068), (.0125, .070)], (0, .0940, -.1900), "bare_metal", 10, stand(hw), caps=False, colour=grey(.6))
    pan.lathe([(.0125, .064), (.0140, .072), (.0154, .120), (.0168, .205), (.0150, .225), (0, .2310)], (0, .0940, -.1900), "oak", 10, stand(hw), caps=False)
# Food to hold over the flame.
PLT = (-.02 - .16, CT, .47)
with finely(cnt, .019):
    cnt.lathe([(.050, .0), (.055, .0), (.056, .0042), (.090, .0135), (.0976, .0185), (.0962, .0200), (.088, .0165), (.060, .0082), (0, .0072)], PLT, "paint_gloss", 30,
              colour=lambda q: rgb("#8d7a63") if q[1] < CT + .0030 else glaze("#8a5a34") if q[1] > CT + .0172 else rgb("#c3cbb6"))
for name, words, tone in (("skewer", dict(grab=dict(name="Skewer", mass=.08, sounds=["wood_3"], volume=.2, home_after=60), cook=dict(done="skewer_done", burnt="skewer_burnt", takes=10, burns=22, edible=True)), "#ecc7b4"), ("skewer_done", {}, "#b56a32"), ("skewer_burnt", {}, "#241a14")):
    A, B = on(NM, (PLT[0], CT + .0247, PLT[2]), (0, 64, 0))
    s_ = r.part(name, A, B, loose=True, turned=True, smooth_angle=60, **words) if words else spare(name, A, B, smooth_angle=60)
    with finely(s_, .0078):
        s_.tube([(0, 0, -.16), (0, 0, .090), (0, 0, .1005)], [.0021, .0021, .0006], "oak", seg=5, _smooth=True)
        for i in range(4):                       # rice dumplings, pressed a little flat against each other; the fire gives them a crust
            c = V(.0005 * (-1) ** i, .0004 * (i % 3 - 1), .074 - i * .0325)
            raw = rgb(tone if i % 2 == 0 or name != "skewer" else "#8fae62")
            if name == "skewer":
                skin = raw
            else:
                skin = lambda q, raw=raw, c=c: times(raw, clamp(1.0 + 1.5 * n3(q, 95, 3 + i), .45, 1.7)) if (V(q) - c).normalized().y < .75 else times(raw, .55)
            turned(s_, [(0, -.0152), (.0080, -.0144), (.0138, -.0086), (.0166, .0), (.0138, .0086), (.0080, .0144), (0, .0152)], tuple(c), "paint_gloss" if name == "skewer" else "moulded", 12, stand((.05 * sin(i * 2), .04, 1)), 1, colour=skin)
# A shelf with bowls, jars and tins; bottles that break; chopsticks; a cloth on a hook.
sh = r.part("noodle_shelf", *on(NM, (-.42, 1.42, 0)), smooth_angle=40, lm=1.5, touch=dict(sounds=["china_0", "tink_1"], volume=.3))
for y in (0, .36):
    sh.box((1.00, .028, .20), (0, y, .115), "enamel", bevel=.005, colour=wood)
    sh.box((1.00, .012, .008), (0, y + .05, .208), "bare_metal", bevel=.002)
    for x in (-.40, .40):
        plate(sh, [(x, y - .014, .02), (x, y - .014, .20), (x, y - .034, .19), (x, y - .13, .02)], .012, "enamel", .002, colour=INK, out=(1, 0, 0))
        sh.box((.012, .06, .008), (x, y + .03, .208), "bare_metal", bevel=.002)
with finely(sh, .0115):
    for i in range(3):
        bowl(sh, (-.36, .015 + i * .024, .115), .075, ("#33413e", CREAM, "#c4632a")[i], 0, True)
        bowl(sh, (-.18, .015 + i * .022, .11), .062, ("#e4ddca", "#5f8f82", "#e4ddca")[i], 0, True)
crockery.crock(sh, "01", (-.36, .0835, .115), (0, 200, 0))     # one that somebody threw, and it does not quite nest
with finely(sh, .017):
    for x, h, c in ((-.02, .15, "#e2b862"), (.09, .13, "#7a3a22"), (.20, .16, "#e9e2cc")):   # rice, chilli, salt
        glass_jar(sh, (x, .014, .11), h, .043, 16, walls=False)
        sh.lathe([(0, .010), (.0378, .013), (.0378, h * .60), (0, h * .66)], (x, .014, .11), "moulded", 16, caps=False, colour=c)
        sh.lathe([(0, h - .004), (.0425, h - .001), (.0430, h + .012), (.0410, h + .016), (0, h + .017)], (x, .014, .11), "oak", 16, caps=False)
    sh.lathe([(0, .0), (.0350, .0), (.0365, .004), (.0365, .098), (.0335, .100), (.031, .01), (0, .01)], (.32, .014, .11), "paint_gloss", 24, caps=False, colour="#4d776c")
for i in range(9):
    a = i * 2.4
    sh.tube([(.32 + .012 * cos(a), .03, .11 + .012 * sin(a)), (.32 + .032 * cos(a), .23 + .006 * (i % 3), .11 + .032 * sin(a))], [.0024, .0033], "enamel", seg=5, colour=("#2a1a12", "#8a2f1c", "#c9a56a")[i % 3])
for i in range(8):                               # a pile of tins, as one keeps in a bunker
    can(sh, (-.42 + (i % 5) * .072 + (.036 if i > 4 else 0), .374 + (.118 if i > 4 else 0), .11), i, (0, i * 70, 0), open_=False, seg=11)
for i in range(4):                               # noodles in bags
    sh.box((.105, .045, .13), (.06 + .0 * i, .398 + i * .047, .115), "paint_gloss", (0, (4, -6, 2, 8)[i], 0), bevel=.016, segments=2, colour=glaze((ORANGE, CREAM, ORANGE, "#5f8f82")[i]))
sh.box((.20, .17, .15), (.33, .460, .115), "carton", (0, 6, 0), bevel=.004)
sticker(sh, 6, place((.33, .465, .115), (0, 6, 0)) @ Matrix.Translation((0, 0, .076)), .12, 3)
for i in range(4):                               # what hangs under it
    x = -.30 + i * .16
    sh.tube([(x, -.014, .17), (x, -.036, .17), (x, -.036, .182), (x, -.024, .186)], .0028, "bare_metal", seg=5)
    if i == 0:
        sh.tube([(x, -.04, .18), (x, -.25, .18)], .005, "bare_metal", seg=7)
        with finely(sh, .0150):
            sh.lathe([(.0, -.022), (.030, -.012), (.040, .010), (.036, .010), (.028, -.008), (0, -.017)], (x, -.262, .18), "bare_metal", 18, caps=False)
    elif i == 1:
        sh.tube([(x, -.04, .18), (x, -.20, .18)], .006, "enamel", seg=7, colour=wood)
        with finely(sh, .0150):
            sh.lathe([(.05, -.035), (.052, .0), (.048, .0), (.046, -.033), (0, -.05)], (x, -.225, .18), "bare_metal", 18, stand((0, .5, .9)), caps=False)
    elif i == 2:
        sh.box((.022, .17, .006), (x, -.12, .18), "enamel", bevel=.002, colour=wood); sh.box((.055, .09, .005), (x, -.25, .18), "bare_metal", bevel=.002)
    else:
        sh.sheet(lambda u, v, x=x: V(x + (u - .5) * (.06 + .07 * v), -.04 - .24 * v, .18 + .012 * sin(u * 11) * v), 8, 5, "wool", thick=.004, colour="#c08a5a")
for k, (x, mat_, h) in enumerate(((.30, "glass_green", .29), (.39, "glass_amber", .24), (.465, "glass_green", .26))):
    A, B = on(NM, (-.36 + k * .085, CT, .10))
    if k:                                        # these stay where they are
        if k == 1:
            with finely(cnt, .010):
                flagon(cnt, (-.36 + k * .085, CT, .10), h, mat_, .034, glaze(CREAM), "#5a2418", glaze(RUST), "#1e0d08", 18)
        continue
    b_ = r.part("bottle", A, B, smooth_angle=55, turned=True, loose=True, grab=dict(name=("Rice wine", "Soy sauce", "Melon syrup")[k], mass=.5, tags_out=["Projectile"], sounds=["glass_0", "glass_2"], volume=.35), shatter=dict(of="glass", broken="bottle_broken" + ("_2" if k else ""), count=26, mends=300, open=True))
    with finely(b_):
        flagon(b_, (0, 0, 0), h, mat_, .034, glaze(CREAM), glaze(ORANGE), glaze("#5f8f82"), "#1f3a24")
    bb = spare("bottle_broken", A, B, smooth_angle=30)
    bb.lathe([(.019, .005), (.027, 0), (.032, .0015), (.034, .008), (.034, h * .16)], (0, 0, 0), mat_, 16, caps=False)
    for i in range(6):
        a, d = TAU * i / 6 + k, own.uniform(.05, .10)
        c = V(d * cos(a), .003, d * sin(a))
        bb.mesh([tuple(c + V(.016 * cos(a + g), z, .013 * sin(a + g))) for z in (-.0015, .0015) for g in (0, 2.0, 4.4)], [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], mat_)
# The fridge. In it is something far too cold.
FM = NM @ place((FRX + .02, .02, .06))
fr = r.part("fridge", *on(FM, (0, 0, 0)), solid=True, smooth_angle=36, lm=1.2)
fw, fh, fd = .55, .82, .50
for size, at_ in (((fw, .035, fd), (0, .0175, fd / 2)), ((fw, .035, fd), (0, fh - .0175, fd / 2)), ((.035, fh, fd), (-fw / 2 + .0175, fh / 2, fd / 2)), ((.035, fh, fd), (fw / 2 - .0175, fh / 2, fd / 2)), ((fw, fh, .03), (0, fh / 2, .015))):
    fr.box(size, at_, "enamel", bevel=.004, colour=worn("#c3bda6", 3, .85, 1.06, 2))
for y in (.30, .55):
    for i in range(9):
        fr.tube([(-fw / 2 + .06 + i * .054, y, .04), (-fw / 2 + .06 + i * .054, y, fd - .03)], .003, "bare_metal", seg=5)
    fr.tube([(-fw / 2 + .036, y, fd - .03), (fw / 2 - .036, y, fd - .03)], .004, "bare_metal", seg=6)
fr.box((.18, .010, .010), (0, fh - .042, fd - .06), "phosphor", bevel=0)
for k, (x, y) in enumerate(((-.18, .036), (-.09, .036), (.0, .036), (-.17, .304), (-.09, .304))):
    can(fr, (x, y, .30 + .06 * (k % 2)), k, open_=False, seg=14)
fr.box((.17, .07, .15), (.13, .072, .28), "moulded", bevel=.010, colour="#5f8f82")
with finely(fr, .017):
    fr.lathe([(0, 0), (.050, .0), (.055, .046), (.0575, .047), (.0570, .0540), (0, .0545)], (.13, .557, .28), "moulded", 20, caps=False, colour=lambda q: rgb(CREAM) if q[1] < .6035 else rgb("#4f8f80"))
fd_ = r.part("fridge_door", *on(FM, (-fw / 2 + .004, 0, fd + .004)), smooth_angle=36, turned=True, loose=True, hinge=dict(open=-105, axis="y", seconds=.7, text="Fridge", sound="cabinet_0", shuts="cabinet_1"))
fd_.box((fw - .008, fh - .004, .040), (fw / 2 - .004, fh / 2, .022), "enamel", bevel=.012, segments=2, colour=worn("#c3bda6", 3, .85, 1.06, 5))
fd_.box((fw - .09, fh - .09, .010), (fw / 2 - .004, fh / 2, -.002), "moulded", bevel=.003, colour=CREAM)
fd_.tube([(fw - .06, .52, .040), (fw - .06, .53, .072), (fw - .06, .70, .072), (fw - .06, .71, .040)], .009, "bare_metal", seg=8)
for k, (x, y, s_, a) in enumerate(((.16, .62, .13, -8), (.32, .56, .10, 12), (.20, .42, .11, 5), (.36, .34, .14, -14))):
    sticker(fd_, (1, 4, 7, 5)[k], place((x, y, .0425)), s_, a, .002)
cold = r.part("frozen_bottle", *on(FM, (.12, .305, .30)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Far too cold", mass=.6, tags_out=["Cold", "Freezer"], tip=[0, .12, 0], radius=.08, sounds=["tink_0", "glass_1"], volume=.35, home_after=90))
with finely(cold, .0098):
    cold.lathe([(0, .002), (.036, 0), (.040, .008), (.040, .128), (.0375, .144), (.030, .163), (.0165, .186), (.016, .205), (0, .205)], (0, 0, 0), "puddle_frozen", 26, caps=False)
    screw_lid(cold, (0, .1995, 0), .0195, .0240, glaze("#5f8f82"), 18)
    for i in range(9):                           # rime on its shoulders, and where it stands
        a, low = i * 2.4, i > 6
        cold.rock(.0085 - .0003 * i, (.0375 * cos(a), .012 if low else .108 + .0050 * i, .0375 * sin(a)), "puddle_frozen", (1, .55, 1), .6, 1)
rub_edges(cnt, "enamel")
rub_edges(fr, "enamel")
# Two stools: one is a drum with a cushion.
for k, (x, z, yw) in enumerate(((-.12, 1.02, 180), )):
    sm_ = NM @ place((x, 0, z), (0, yw, 0))
    s_ = r.part("counter_stool", *on(sm_, (0, 0, 0)), smooth_angle=45, seat=dict(at_local=[0, .66, 0], text="Sit"), touch=dict(sounds=["creak_1"], volume=.25))
    s_.lathe([(.19, 0), (.19, .010), (.05, .030), (.026, .040), (.024, .56), (.05, .58), (.12, .59)], (0, 0, 0), "bare_metal", 28, caps=False, colour=grey(.6))
    s_.tube([(.155 * cos(TAU * i / 24), .24, .155 * sin(TAU * i / 24)) for i in range(25)], .011, "bare_metal", seg=8, _smooth=True)
    for i in range(3):
        a = TAU * i / 3
        s_.tube([(.022 * cos(a), .24, .022 * sin(a)), (.155 * cos(a), .24, .155 * sin(a))], .008, "bare_metal", seg=6)
    s_.lathe([(.160, .585), (.172, .590), (.178, .612), (.172, .640), (.150, .655), (.08, .660), (0, .655)], (0, 0, 0), "hide", 32, caps=False, colour=worn("#7d3f22", 4, .8, 1.1, 1))
    s_.lathe([(.1785, .590), (.1815, .594), (.1815, .604), (.1785, .608)], (0, 0, 0), "bare_metal", 32, caps=False)

# The sign: a bowl, two sticks and the steam, in the only colour that is neither of the others.
sg = r.part("neon_bowl", *on(NM, (.52, 1.86, .0)), smooth_angle=60, lamp=dict(bulb="violet_tube", light=dict(at=[0, 0, .30], colour="#a878ff", power=1.9, reach=3.4), tough=True, dry=True), touch=dict(sounds=["glass_1"], volume=.2))
sg.box((.86, .78, .018), (0, 0, .025), "enamel", bevel=.006, colour=worn(INK, 3, .8, 1.2, 1))
for x in (-.40, .40):
    for y in (-.36, .36):
        bolt(sg, (x, y, .034), (0, 0, 1), .010)
ZT = .072
tubes = [[(.30 * cos(a) * 1.0, -.03 + .27 * sin(a), ZT) for a in [math.pi + math.pi * i / 16 for i in range(17)]], [(-.345, -.022, ZT), (.345, -.022, ZT)], [(-.11, -.325, ZT), (.11, -.325, ZT)],
         [(.02, .03, ZT + .014), (.35, .235, ZT + .014)], [(.08, .015, ZT + .014), (.38, .185, ZT + .014)]]
for k in (-1, 0, 1):
    tubes.append([(-.14 + k * .10 + .026 * sin(i * .93 + k), .05 + i * .0248 + (.02 if k == 0 else 0), ZT) for i in range(11)])
for pts in tubes:
    sg.tube(pts, .0095, "violet_tube", seg=6, ends="round", _smooth=True)
    for q_ in (pts[0], pts[-1]):                 # where a tube goes back through the board, painted black
        sg.tube([V(q_), V(q_) - V(0, 0, .035)], .0105, "moulded", seg=6, colour="#0b0b0d", ends="round")
    for i in (len(pts) // 3, 2 * len(pts) // 3) if len(pts) > 2 else ():
        sg.tube([V(pts[i]) - V(0, 0, .010), V(pts[i]) - V(0, 0, .040)], .004, "glass_clear", seg=6)
sg.box((.20, .09, .06), (-.27, -.46, .035), "enamel", bevel=.008, colour=INK)
cable(sg, [(-.20, -.46, .05), (-.05, -.44, .05), (.0, -.40, .04)], .005)
cable(sg, [(-.36, -.46, .04), (-.42, -.42, .03), (-.46, .1, .02), (-.46, .80, .02)], .006)

# -- the hole in the ceiling ----------------------------------------------------------------------------------------------------------------------------
sx, sz = SHAFT
hs = home_h(sx, sz)
vent = r.part("shaft_frame", (sx, 0, sz), smooth_angle=38, lm=1.0)
R8 = SHAFT_R / cos(math.pi / 8)
oct_ = lambda rad, y: [(rad / cos(math.pi / 8) * cos(TAU * (i + .5) / 8), y, rad / cos(math.pi / 8) * sin(TAU * (i + .5) / 8)) for i in range(8)]
slope = lambda q: (q[0], q[1] + home_h(sx + q[0], sz + q[2]) - hs, q[2])
ring = [oct_(SHAFT_R - .012, hs + .16), oct_(SHAFT_R - .012, hs - .045), oct_(SHAFT_R + .11, hs - .045), oct_(SHAFT_R + .11, hs + .004)]
for lo, hi in zip(ring, ring[1:]):
    b = bmesh.new()
    vs = [[b.verts.new(slope(q)) for q in row] for row in (lo, hi)]
    for i in range(8):
        b.faces.new([vs[0][i], vs[0][(i + 1) % 8], vs[1][(i + 1) % 8], vs[1][i]])
    b.normal_update()
    ref = {0: lambda c: V(-c.x, 0, -c.z), 1: lambda c: V(0, -1, 0), 2: lambda c: V(c.x, 0, c.z)}[ring.index(lo)]
    for face in b.faces:
        if face.normal.dot(ref(face.calc_center_median())) < 0:
            face.normal_flip()
    vent._take(b, "enamel", Matrix(), colour=worn("#47524c", 3, .8, 1.15, 3))
for i in range(8):
    for d in (-.17, .17):
        a = TAU * (i + 0) / 8 + math.pi / 8 * 0
        n_ = V(cos(a + 0), 0, sin(a + 0))
        q_ = n_ * (SHAFT_R + .055) + V(-n_.z, 0, n_.x) * d
        bolt(vent, slope((q_.x, hs - .045, q_.z)), (0, -1, 0), .012)
for x in (-.36, -.12, .12, .36):                 # four bars, so that nobody falls in from up there
    w = min(SHAFT_R * 1.0, math.sqrt(max(.01, (SHAFT_R * 1.04) ** 2 - x * x)))
    vent.box((.030, .030, 2 * w), (x, hs + .10, 0), "enamel", bevel=.005, colour=worn("#47524c", 3, .8, 1.15, 4))
for y in (hs + 1.12,):
    vent.box((2 * SHAFT_R - .02, .05, .06), (0, y + .10, 0), "enamel", bevel=.006, colour=INK)
    vent.lathe([(.075, -.02), (.085, .0), (.085, .16), (.06, .20), (0, .20)], (0, y - .02, 0), "enamel", 20, colour=INK)
vent.tube([(-.50, hs + .2, -.28), (-.50, 9.4, -.28)], .035, "enamel", seg=8, colour=worn(RUST, 3, .7, 1.1, 1))
for k in range(9):                               # rungs that nobody uses
    y = hs + .55 + k * .42
    vent.tube([(-.16, y, .60), (-.16, y, .52), (.16, y, .52), (.16, y, .60)], .012, "bare_metal", seg=6, colour=grey(.5))
fan = r.part("slow_fan", (sx, hs + 1.02, sz), idle=dict(spin=22), loose=True, smooth_angle=50)
fan.lathe([(.0, -.05), (.06, -.045), (.075, -.02), (.075, .05), (0, .055)], (0, 0, 0), "enamel", 20, caps=False, colour=worn("#39423e", 5, .8, 1.2, 1))
for i in range(5):
    a = TAU * i / 5
    d, s_ = V(cos(a), 0, sin(a)), V(-sin(a), 0, cos(a))
    rows = []
    for t_, w, tw in ((.06, .06, 38), (.18, .12, 32), (.38, .155, 24), (.545, .13, 18)):
        c, u = d * t_, s_ * cos(math.radians(tw)) + UP * sin(math.radians(tw))
        nn = UP * cos(math.radians(tw)) - s_ * sin(math.radians(tw))
        rows.append([tuple(c + u * w * x + nn * y) for x, y in ((-.5, 0), (0, .010), (.5, 0), (0, -.004))])
    fan.loft(rows, "enamel", soft=True, colour=worn("#5a655f", 5, .75, 1.2, i))
# Under it, a drain and the water that has not found it.
dr_ = r.part("floor_drain", (sx + .06, 0, sz + .02), (0, 12, 0), smooth_angle=36, loose=True, touch=dict(sounds=["drip_2"], volume=.3))
dr_.box((.34, .010, .34), (0, .004, 0), "bare_metal", bevel=.003, colour=grey(.5))
for i in range(6):
    dr_.box((.27, .004, .022), (0, .0088, -.115 + i * .046), "moulded", bevel=0, colour="#050707")
PUD = (sx - .02, .0125, sz - .04)


def shore(k, seed=0.0):
    out = []
    for i in range(34):
        a = TAU * i / 34
        rad = k * (.66 + .16 * n3((cos(a) * 1.3, sin(a) * 1.3, seed), 1, 2) + .07 * n3((cos(a) * 4, sin(a) * 4, seed), 1, 6))
        out.append((rad * 1.12 * cos(a), rad * .86 * sin(a)))
    return out


pu = r.part("puddle", PUD, water=dict(deep=.05, rain=4, sounds=["splash_1", "drip_0"], volume=.35, size=[1.3, .08, 1.0]), freeze=dict(ice="puddle_ice", thaws=120, solid=False), loose=True, smooth_angle=80)
rows = [shore(k) for k in (1, .97, .6, .25)]
for lo, hi, y0, y1 in ((rows[0], rows[1], -.009, 0), (rows[1], rows[2], 0, 0), (rows[2], rows[3], 0, 0)):
    n = len(lo)
    pu.mesh([(x, y0, z) for x, z in lo] + [(x, y1, z) for x, z in hi], [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], "puddle_water", closed=False)
pu.mesh([(x, 0, z) for x, z in rows[3]], [tuple(range(len(rows[3])))[::-1]], "puddle_water", closed=False)
pi_ = spare("puddle_ice", PUD, smooth_angle=30)
pi_.loft([[(x * k, y, z * k) for x, z in shore(1)] for k, y in ((1.0, -.010), (1.01, .004), (.94, .012), (.5, .014), (.1, .016))], "puddle_frozen", soft=False)
r.spot("bits", (sx, 3.0, sz), of="rain", size=[.86, 5.4, .86], rate=34)
r.spot("sender", (sx, 1.4, sz), name="shaft_rain", tags=["Water", "Wet"], size=[.8, 2.6, .8])
# A plant that has found out where the water is.
hg = r.part("hanging_plant", (sx + .78, home_h(sx + .78, sz - .55) - .01, sz - .55), swing=dict(sounds=["rustle_1", "rustle_3"], volume=.4, stiffness=12, damping=.9, push=14, limit=16, size=[.5, .8, .5], at_local=[0, -.72, 0]), smooth_angle=80, loose=True)
hg.lathe([(.030, -.012), (.030, 0)], (0, 0, 0), "bare_metal", 14)
for i in range(3):
    a = TAU * i / 3
    hg.tube([(0, -.01, 0), (.115 * cos(a), -.50, .115 * sin(a))], .0025, "bare_metal", seg=5)
hg.lathe([(.07, -.62), (.095, -.60), (.118, -.50), (.122, -.49), (.112, -.49), (.09, -.58), (0, -.585)], (0, 0, 0), "enamel", 24, caps=False, colour=worn(ORANGE, 6, .7, 1.1, 1))
hg.lathe([(.112, -.505), (0, -.495)], (0, 0, 0), "soil", 20, caps=False)
lf = Random(3)
for i in range(9):
    a = i * 137.5
    d = V(sin(math.radians(a)), 0, cos(math.radians(a)))
    long_, foot = lf.uniform(.35, .95), d * .07 + V(0, -.495, 0)
    pts = [foot, foot + d * .06 + V(0, .02, 0), foot + d * .11 + V(0, -.10, 0), foot + d * .12 + V(.02 * sin(i), -long_ * .6, 0), foot + d * .11 + V(.03 * sin(i * 2), -long_, .02)]
    line = through(pts, 0, 3)[0]
    hg.tube(line, .0022, "leaf", seg=4, colour="#4b7a44", _smooth=True)
    for j in range(2, len(line), 1):
        leaf_(hg, line[j], a + j * 95, lf.uniform(.045, .070), .040, -10, 50, ("#5f9a4e", "#4d8648", "#86b35c")[(i + j) % 3], 2, .2, "leaf")

# -- pipes, trays, lamps ---------------------------------------------------------------------------------------------------------------------------------
sv = r.part("pipes", (0, 0, 0), smooth_angle=40, lm=.9)
wall_at = lambda k, s, y, z: tuple(W(k, s) @ V(0, y, z))
L_ = [math.dist(HOME[i], HOME[(i + 1) % 6]) for i in range(6)]
# A round duct from over the counter to the hole, lagged in one place.
dy = 2.40
duct = [wall_at(5, 1.0, dy, .24), wall_at(5, .22, dy, .24), wall_at(4, L_[4] - .24, dy, .22), wall_at(4, .9, dy, .22), wall_at(4, .28, dy + .10, .22), wall_at(4, .22, 2.9, .22)]
sv.tube(duct, .115, "enamel", seg=18, colour=worn("#68746c", 1.6, .8, 1.12, 1))
sv.lathe([(.116, 0), (.135, -.02), (.18, -.10), (.185, -.11), (.17, -.11), (.10, -.01)], tuple(V(duct[0]) + (V(duct[0]) - V(duct[1])).normalized() * .0), "enamel", 24, stand((V(duct[1]) - V(duct[0])).normalized()), caps=False, colour=worn("#68746c", 1.6, .8, 1.12, 2))
for a, b, ts in ((duct[0], duct[1], (.2, .7)), (duct[2], duct[3], (.08, .5, .92))):
    a, b = V(a), V(b)
    for t_ in ts:
        c = a.lerp(b, t_)
        sv.lathe([(.117, -.022), (.128, -.022), (.128, .022), (.117, .022)], tuple(c), "bare_metal", 20, stand(b - a), caps=False, colour=grey(.6))
        sv.tube([c + V(0, .115, 0), V(c.x, home_h(c.x, c.z) + .01, c.z)], .007, "bare_metal", seg=6)
# A tray of cables from the machines, over the bench, to the desk.
ty = 2.52


def tray(pts, wide=.17):
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b)
        d = (b - a).normalized()
        side = V(-d.z, 0, d.x)
        for s in (-1, 1):
            sv.box((.012, .045, (b - a).length + .02), tuple((a + b) / 2 + side * s * wide / 2), "enamel", (0, yaw_of(d), 0), bevel=.002, colour=drab)
        m = round((b - a).length / .26)
        for i in range(m):
            sv.box((wide, .010, .030), tuple(a.lerp(b, (i + .5) / m) - UP * .016), "enamel", (0, yaw_of(d), 0), bevel=.001, colour=drab)
        for t_ in (.15, .85):
            c = a.lerp(b, t_)
            for s in (-1, 1):
                q_ = c + side * s * (wide / 2 + .006)
                sv.tube([q_ - UP * .02, V(q_.x, home_h(q_.x, q_.z) + .01, q_.z)], .004, "bare_metal", seg=5)


run_ = [wall_at(0, 3.55, ty, .20), wall_at(0, L_[0] - .16, ty, .20), wall_at(1, L_[1] - .12, ty, .20), wall_at(2, 3.3, ty, .20)]
tray(run_)
for k, (o, rad, c) in enumerate(((-.05, .011, "#16181a"), (-.022, .009, "#c4632a"), (.005, .010, "#16181a"), (.032, .008, "#2f6f62"), (.055, .010, "#b9b39c"))):
    pts = []
    for i, q_ in enumerate(run_):
        d = (V(run_[min(i + 1, 3)]) - V(run_[max(i - 1, 0)])).normalized()
        pts.append(V(q_) + V(-d.z, 0, d.x) * o + V(0, .004 + rad + .002 * k, 0))
    fine = []
    for a, b in zip(pts, pts[1:]):
        fine += [a.lerp(b, i / 8) + V(.006 * sin(i * 2 + k), .003 * sin(i * 3 + k), .006 * cos(i * 2 + k)) for i in range(8)]
    sv.tube(fine + [pts[-1]], rad, "moulded", seg=6, colour=c, _smooth=True)
cable(sv, [V(run_[3]) + V(0, .01, 0), V(run_[3]) + V(-.02, -.10, .10), tuple(W(2, 3.0) @ V(0, 2.3, .16)), tuple(W(2, 2.86) @ V(0, 2.2, .19))], .009)
cable(sv, [V(run_[0]) + V(0, .01, 0), V(run_[0]) + V(.06, -.12, .02), tuple(W(0, 3.80) @ V(0, 2.25, .18)), tuple(W(0, 3.86) @ V(0, 2.02, .20))], .009)
# Conduit down the walls to boxes with a switch in them.
for k, s, y0 in ((0, 3.38, 1.32), (4, 3.10, 1.30), (2, .30, 1.15), (3, .24, 1.30), (5, 2.72, 1.25)):
    m = W(k, s)
    sv.tube([m @ V(0, y0, .016), m @ V(0, 2.84, .016)], .011, "enamel", seg=8, colour=drab)
    for y in (y0 + .35, y0 + .95):
        sv.box((.045, .018, .030), tuple(m @ V(0, y, .013)), "enamel", turn_of(m), bevel=.002, colour=INK)
    sv.box((.085, .12, .045), tuple(m @ V(0, y0 - .03, .022)), "enamel", turn_of(m), bevel=.008, colour=worn("#5a655f", 5, .8, 1.1, k))
    sv.box((.030, .050, .010), tuple(m @ V(0, y0 - .03, .048)), "moulded", turn_of(m), bevel=.003, colour=CREAM if k != 3 else ORANGE)
# Lamps in cages on the beams, a lamp over the table, a string of small ones over the window.
switch_ = W(0, 3.38, 1.29, .045)                  # one switch for the three of them, by the gate
cs = r.part("light_switch", *on(switch_, (0, 0, 0)), smooth_angle=40, lamp=dict(bulb="sodium", also=["cage_lamps"], light=dict(at=[0, .4, 1.6], colour="#ffa552", power=.9, reach=5), tough=True, dry=True))
cs.box((.030, .050, .014), (0, 0, .004), "enamel", (12, 0, 0), bevel=.003, colour=CREAM)
cs.lathe([(.006, 0), (.006, .004), (0, .006)], (0, .044, .0), "sodium", 10, stand((0, 0, 1)), caps=False)
cg = r.part("cage_lamps", (0, 0, 0), smooth_angle=50)
for x, z in ((-1.75, 8.10), (2.35, 8.27), (-.05, 4.83)):
    O = V(x, home_h(x, z) - .235, z)
    p = cg
    p.lathe([(0, -.150), (.045, -.140), (.062, -.110), (.062, -.040), (.056, -.030)], tuple(O), "sodium", 20, caps=False)
    p.lathe([(.060, -.036), (.076, -.034), (.080, -.010), (.076, .002)], tuple(O), "enamel", 22, caps=False, colour=drab)
    p.tube([O + V(.074 * cos(TAU * i / 20), -.090, .074 * sin(TAU * i / 20)) for i in range(21)], .004, "bare_metal", seg=5, _smooth=True)
    for i in range(6):
        a = TAU * i / 6
        p.tube([O + V(.074 * cos(a), -.02, .074 * sin(a)), O + V(.074 * cos(a), -.110, .074 * sin(a)), O + V(.05 * cos(a), -.155, .05 * sin(a)), O + V(0, -.165, 0)], .004, "bare_metal", seg=5)
px, pz = -.52, 8.66
pn = r.part("table_lamp", (px, home_h(px, pz), pz), swing=dict(limit=16, stiffness=16, damping=.8, push=20, sounds=["metal_2"], volume=.2, at_local=[0, -.95, 0], radius=.25), lamp=dict(bulb="sodium", light=dict(at=[0, -1.12, 0], colour="#ffb066", power=2.6, reach=4.2)), smooth_angle=50, loose=True)
pn.lathe([(.05, -.035), (.055, -.03), (.055, 0)], (0, 0, 0), "enamel", 18, colour=INK)
pn.tube([(0, -.03, 0), (0, -.80, 0)], .005, "moulded", seg=6, colour=BLACKISH)
pn.lathe([(.20, -1.02), (.205, -1.015), (.19, -.965), (.11, -.90), (.04, -.87), (.036, -.80), (.012, -.79)], (0, 0, 0), "enamel", 32, caps=False, colour=worn("#3f4a45", 5, .8, 1.2, 1))
pn.lathe([(.198, -1.018), (.185, -.968), (.105, -.905), (.03, -.88)][::-1], (0, 0, 0), "enamel", 32, caps=False, colour=CREAM)
pn.lathe([(0, -1.005), (.030, -.99), (.040, -.96), (.030, -.93), (.018, -.90)], (0, 0, 0), "sodium", 18, caps=False)
# On the sill of the window: field glasses, a pot plant, a tin rabbit.
inside = win_m @ Matrix.Translation((0, LOWY + .001, 0))
sl = r.part("sill_things", *on(inside, (0, 0, 0)), smooth_angle=50, lm=1.3)
with finely(sl, .021):
    sl.lathe([(0, 0), (.058, 0), (.060, .003), (.0735, .082), (.0790, .084), (.0800, .100), (.0730, .103), (.066, .078), (0, .078)], (-1.86, 0, .15), "paint_gloss", 24, caps=False, colour=lambda q: rgb("#6b5a44") if q[1] < .0035 else rgb("#2f3d3a"))
sl.lathe([(.068, .085), (0, .092)], (-1.86, 0, .15), "soil", 16, caps=False)
for i in range(10):
    leaf_(sl, (-1.86 + .01 * cos(i), .09, .15 + .01 * sin(i)), i * 137.5, .30 - .012 * i, .040, 82 - 3 * i, 30 + 6 * i, "#5f8f5a", 5, .5)
bn = r.part("field_glasses", *on(inside, (.62, .045, .14), (0, 168, 0)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Field glasses", mass=.7, sounds=["rubber_1", "glass_0"], volume=.3))
with finely(bn, .0118):
    for s in (-1, 1):
        ax, o = stand((s * .03, 0, 1)), (s * .036, 0, 0)
        bn.lathe([(0, -.0855), (.0146, -.0860), (.0152, -.0912), (.0200, -.0920), (.0212, -.0900), (.0212, -.0835), (.0201, -.0822), (.0212, -.0809), (.0212, -.0690), (.0185, -.0670)], o, "moulded", 22, ax, caps=False, colour="#1b1f20")                                    # an eyecup that turns
        bn.lathe([(.0144, -.0862), (0, -.0845)], o, "glass_green", 16, ax, caps=False)
        bn.lathe([(.0185, -.0690), (.0205, -.0560), (.0240, -.0230), (.0345, .0240), (.0360, .0400), (.0360, .0620)], o, "tyre", 24, ax, caps=False, colour=worn("#7d8a78", 9, .8, 1.1, s))
        bn.lathe([(.0345, .0610), (.0384, .0630), (.0384, .0735), (.0365, .0752), (.0340, .0745), (.0322, .0640), (0, .0600)], o, "moulded", 26, ax, caps=False, colour="#1b1f20")
        bn.lathe([(.0325, .0655), (.0200, .0675), (0, .0682)], o, "glass_green", 20, ax, caps=False)
        for z_, y_ in ((-.034, .0), (.012, .0)):                                                                              # an arm to the hinge, before and behind
            bn.loft([[(s * x_, y_ + yy, z_ + zz) for yy, zz in ((-t, -.0065), (t, -.0065), (t, .0065), (-t, .0065))] for x_, t in ((.0010, .0062), (.0110, .0062), (.0240, .0085))], "moulded", soft=False, colour="#262c2b")
        bn.lathe([(0, -.0030), (.0042, -.0020), (.0042, .0020), (0, .0030)], (s * .0580, .0040, -.0330), "bare_metal", 8, (0, 90, 0), caps=False)                                    # where a strap would go
    along_ = stand((0, 0, 1))
    bn.lathe([(0, -.0460), (.0078, -.0450), (.0078, .0240), (0, .0250)], (0, 0, 0), "moulded", 12, along_, caps=False, colour="#1b1f20")
    ring = lambda z, k: [((.0128 - (.0008 if i % 2 else 0)) * k * cos(TAU * i / 24), .0065 + (.0128 - (.0008 if i % 2 else 0)) * k * sin(TAU * i / 24), z) for i in range(24)]
    bn.loft([ring(-.0240, .95), ring(-.0225, 1), ring(-.0045, 1), ring(-.0030, .95)], "moulded", soft=False, colour=ORANGE)       # the wheel that makes it sharp
sm2 = r.part("sill_mug", *on(inside, (.98, 0, .17), (0, 30, 0)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Mug", mass=.3, sounds=["mug_0", "china_1"], volume=.35))
crockery.crock(sm2, "34", (0, 0, 0), (0, 28, 0))
with finely(sm2):
    sm2.lathe([(crockery.across("34", .0130) + .0006, .0130), (0, .0132)], (0, 0, 0), "paint_gloss", 28, caps=False, colour="#6a4a30")      # cold, and nearly all drunk

# -- the tunnel ----------------------------------------------------------------------------------------------------------------------------------------------
def TL(s, side=0):
    """A place on the tunnel's wall: 0 the left as one comes in, 1 the right; z into the tunnel."""
    a, b = (TUNNEL[3], TUNNEL[0]) if side == 0 else (TUNNEL[1], TUNNEL[2])
    x, z, yaw = along(a, b, s)
    return place((x, 0, z), (0, yaw, 0))


tn = sv
for y, rad, c in ((2.36, .050, worn(RUST, 3, .7, 1.15, 2)), (2.49, .034, worn("#5d6a62", 3, .8, 1.1, 1)), (2.57, .020, worn("#2f3633", 3, .8, 1.1, 4))):
    a, b = TL(.0) @ V(0, y, .10), TL(3.0) @ V(0, y, .10)
    tn.tube([a, b, TL(3.0) @ V(0, y, -.05)], rad, "enamel", seg=12, colour=c)
    for s in (.5, 1.5, 2.5):
        m = TL(s)
        tn.box((.03, rad * 2 + .02, .10 + rad), tuple(m @ V(0, y, .05 + rad / 2)), "bare_metal", turn_of(m), bevel=.003, colour=grey(.5))
m = TL(1.06)
MW, MH, MY = .96, 1.86, 1.20
ring_plate(tn, corners(MW + .10, MH + .10, .03, 3), corners(MW - .01, MH - .01, .02, 3), m @ Matrix.Translation((0, MY, .030)), .030, "enamel", .005, colour=drab)
tn.box((MW, MH, .008), tuple(m @ V(0, MY, .008)), "bare_metal", turn_of(m), bevel=0, colour=grey(1.0))
for x in (-.50, .50):
    for y in (.32, .90, 1.50, 2.08):
        bolt(tn, m @ V(x, y, .030), m.to_3x3() @ V(0, 0, 1), .009, washer=False)
r.spot("mirror", *on(m, (0, MY, .0155)), name="tunnel_mirror", size=[MW - .02, MH - .02], hides=[])
# Hooks on the right: a raincoat, a helmet.
m = TL(.62, 1)
tn.box((.62, .09, .022), tuple(m @ V(0, 1.72, .012)), "enamel", turn_of(m), bevel=.004, colour=wood)
for x in (-.22, 0, .22):
    tn.tube([m @ V(x, 1.72, .022), m @ V(x, 1.71, .075), m @ V(x, 1.75, .088)], .007, "bare_metal", seg=8, ends="round")
coat = r.part("raincoat", *on(m, (-.20, 1.735, .082)), swing=dict(sounds=["cloth_3", "cloth_4"], volume=.35, stiffness=16, damping=1.4, push=16, limit=10, size=[.5, 1.1, .22], at_local=[0, -.55, 0]), smooth_angle=70, loose=True)
yl = worn("#d8882c", 4, .85, 1.08, 1)


def coat_(u, v, lift=0.0):
    """Round it goes, from the collar to the hem. It hangs by its neck, so the folds start at the shoulders and grow; one side is lower than the other. u .25 is the front."""
    a = TAU * u
    w = lerp(.052, .185, smooth(v / .115) ** .8) + .062 * smooth((v - .10) / .9) + .020 * smooth((v - .8) / .2)
    d = lerp(.030, .062, smooth(v / .14)) + .030 * smooth((v - .15) / .85)
    grow = smooth((v - .10) / .55)
    f_ = a * 4 + 1.1 * sin(a * 2 + .6) + 1.3 * v                                   # they wander as they fall, and no two are as wide
    sharp = 1 - 2 * abs(sin(f_)) ** .75
    k = 1 + grow * (.105 * sharp + .050 * sin(a * 7 + 2.0 + v)) + .02 * n3((cos(a) * 2, v * 6, sin(a) * 2), 1, 3)
    front = max(0, sin(a))
    x = w * k * cos(a) + .010 * v * v
    z = d * (k if front < .97 else lerp(k, 1.05, .6)) * sin(a) - .012 - .016 * v
    y = -.050 - .045 * smooth(abs(cos(a)) * v / .115) - .955 * v - .018 * sin(a * 2 + 1) * v + .010 * sharp * grow * v
    return V(x, y, z + (lift if sin(a) > 0 else -lift))


rubber_ = lambda q: times("#c87a22", clamp(.93 + .22 * n3(q, 5, 1) + .20 * n3((q[0] * 3, q[1], q[2] * 3), 9, 4), .7, 1.15))
coat.sheet(lambda u, v: coat_(u, v ** 1.15), 38, 7, "oilskin", colour=rubber_, soft_to=88)
for s in (-1, 1):                                # sleeves: flat, since nobody is in them; out of the shoulder, creased at the elbow, with a cuff turned back
    rows = []
    for k, (y, x, z, w, t) in enumerate(((-.070, .085, -.012, .030, .018), (-.092, .150, -.010, .046, .026), (-.150, .196, -.004, .058, .036), (-.350, .226, .016, .060, .036), (-.385, .226, .024, .053, .025), (-.560, .240, .018, .058, .030), (-.668, .248, .024, .059, .030), (-.670, .248, .024, .066, .037), (-.735, .252, .028, .067, .036), (-.736, .252, .028, .059, .028), (-.700, .250, .027, .055, .024))):
        rows.append([(s * (x + w * cos(a) * (1 + .05 * sin(k * 1.7))), y + .012 * cos(a) * (1 if k < 3 else .3), z + t * sin(a) * (1 + .22 * sin(a * 2 + k * 1.9))) for a in [TAU * j / 10 for j in range(10)]])
    coat.loft(rows, "oilskin", colour=rubber_)
# The hood hangs down behind, so from in front one sees its edge: a collar that stands open, with a fold laid over it.
def hood_(u, v):
    a = lerp(-.62, math.pi + .62, u)              # open in front
    fall = sin(math.pi * v)
    front = max(0, -sin(a)) + max(0, abs(cos(a)) - .75)
    k = 1 + .10 * sin(a * 3 + v * 2.2) * fall
    w, d_ = lerp(.054, .088, smooth(v)) * k + .020 * fall, lerp(.030, .046, smooth(v)) * k + .016 * fall
    return V(w * cos(a), lerp(-.075, -.135, v) + .078 * fall - .030 * front * v + .012 * sin(a * 2 + .5) * v, -.008 - d_ * sin(a) + .012 * v)


coat.sheet(hood_, 16, 4, "oilskin", colour=rubber_, soft_to=88)
strap(coat, [(-.018, -.040, -.030), (-.010, .004, -.016), (0, .018, -.004), (.010, .004, -.016), (.018, -.040, -.030)], .008, .0025, (0, .3, 1), "moulded", INK, 1, 4)      # the loop that it hangs by
# A flap down the front, with studs; a pocket on each side under a flap of its own.
edge_ = [coat_(.25, v ** 1.15) for v in [.10 + .90 * i / 10 for i in range(11)]]
strap(coat, [q + V(0, 0, .0055) for q in edge_], .044, .0055, (1, 0, .06), "oilskin", rubber_, 1, 4, .35)
for i in range(5):
    q = through(edge_, 0, 4)[0][3 + i * 8]
    coat.lathe([(.0085, 0), (.0080, .0030), (0, .0026)], (q.x, q.y, q.z + .0078), "bare_metal", 10, stand((0, .05, 1)), caps=False, colour=grey(.8))
for u0 in (.140, .305):
    coat.sheet(lambda u, v: coat_(u0 + .055 * u, (.595 + .062 * v) ** 1.0, 0) + V(0, 0, .0075 + .004 * v), 6, 2, "oilskin", thick=.004, colour=rubber_)
hel = r.part("bike_helmet", *on(m, (.26, 1.60, .150), (0, 0, 0)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Helmet", mass=1.1, sounds=["rubber_0", "thud_1"], volume=.4))
HP = through([(.0960, -.1240, 0), (.1060, -.1120, 0), (.1150, -.0800, 0), (.1225, -.0400, 0), (.1270, .0050, 0), (.1230, .0480, 0), (.1060, .0880, 0), (.0740, .1180, 0), (.0360, .1320, 0), (0, .1355, 0)], 0, 2)[0]


def dome(a, y, out=0.0):
    """On the shell: a goes round from the face, y up it. The chin stands out, and the back tucks in."""
    i = next((i for i in range(len(HP) - 1) if HP[i + 1].y >= y), len(HP) - 2)
    w = lerp(HP[i].x, HP[i + 1].x, clamp((y - HP[i].y) / max(1e-6, HP[i + 1].y - HP[i].y))) + out
    chin = .020 * smooth((-.030 - y) / .055) * max(0, cos(a)) ** 3
    return V(w * sin(a), y + (out * 1.0 if y > .10 else 0), (w * 1.13 + chin) * cos(a))


shell_tone = lambda q: times("#2d3937", clamp(1 + .25 * n3(q, 9, 2), .8, 1.2))
rows = [[tuple(dome(TAU * j / 30, y)) for j in range(30)] for y in [q.y for q in HP[::2]][:-1]] + [[(0, .1355, 0)]]
with finely(hel, .0100):
    hel.loft(rows, "paint_gloss", colour=shell_tone)
    ED = [(a, y) for a, y in ((-1.30, -.030), (-1.05, -.042), (-.55, -.048), (0, -.050), (.55, -.048), (1.05, -.042), (1.30, -.030), (1.36, .006), (1.28, .040), (.95, .054), (.50, .061), (0, .063), (-.50, .061), (-.95, .054), (-1.28, .040), (-1.36, .006))]
    rim_ = through([dome(a, y, .0030) for a, y in [*ED, ED[0]]], 0, 2)[0]
    hel.tube(rim_, .0042, "moulded", seg=4, _smooth=True, colour="#101414")                                          # rubber round the opening
    lo_ = lambda a: -.045 + .013 * (abs(a) / 1.25) ** 3
    hi_ = lambda a: .058 - .017 * (abs(a) / 1.25) ** 2.4
    hel.sheet(lambda u, v: dome(lerp(1.27, -1.27, u), lerp(lo_(lerp(1.27, -1.27, u)), hi_(lerp(1.27, -1.27, u)), v), .0034), 14, 4, "paint_gloss", colour=lambda q: mix("#081512", "#1d5146", smooth((q[1] + .02) / .08)))      # a visor that has been silvered
    for s in (-1, 1):                            # what it turns on
        q = dome(s * 1.42, .010, .0)
        hel.lathe([(.0200, -.004), (.0200, .0060), (.0180, .0082), (0, .0085)], tuple(q), "moulded", 18, stand((s, 0, .12)), caps=False, colour="#171c1c")
        hel.box((.0016, .0025, .0120), tuple(q + V(s * .0088, 0, 0)), "moulded", bevel=0, colour=CREAM)
    for x0, x1, c in ((-.020, -.008, ORANGE), (.008, .020, ORANGE)):      # two stripes from the brow to the neck
        path = [V(0, y, z) for y, z in [(q.y, q.x * 1.13) for q in HP if q.y > .072] + [(q.y, -q.x * 1.13) for q in HP[::-1] if q.y < .1355]]
        hel.sheet(lambda u, v, x0=x0, x1=x1: (lambda q, k: V(lerp(x1, x0, u), q.y * (1 + .010 * k) + .0016 * k - 6.5 * lerp(x1, x0, u) ** 2 * k, q.z + (.0022 if q.z > 0 else -.0022) * (1 - k) + 0 * k))(path[round(v * (len(path) - 1))], smooth((path[round(v * (len(path) - 1))].y - .02) / .10)), 1, len(path) - 1, "paint_gloss", colour=glaze(c))
    for i in (-1, 0, 1):                         # breath gets out at the chin
        a = i * .16
        q = dome(a, -.079, .0004)
        hel.box((.0150, .0052, .0030), tuple(q), "moulded", (12, math.degrees(a), 0), bevel=0, colour="#070909")
    hel.tube([tuple(dome(TAU * j / 32, -.1235, -.0010)) for j in range(33)], .0050, "moulded", seg=4, _smooth=True, colour="#101414")
    hel.lathe([(.0980, -.1235), (.0820, -.0950), (0, -.0600)], (0, 0, 0), "wool", 16, caps=False, scale=(1, 1, 1.13), colour=grey(.55))
    strap(hel, [(-.0880, -.1120, .010), (-.0800, -.1500, .016), (-.0300, -.1730, .022), (.0280, -.1720, .022)], .0190, .0022, (0, .1, 1), "wool", grey(.35), 2, 4, .4)      # a strap that hangs open
    hel.box((.0220, .0040, .0250), (.0300, -.1717, .022), "bare_metal", (0, 0, 4), bevel=.0012)
sticker(hel, 0, place(tuple(dome(math.pi / 2 + .62, .046, .0008)), (0, 90 + 35.5, 0)) @ Matrix.Rotation(math.radians(-15), 4, "X"), .058, 0)
# A lamp on the ceiling, long and cold, and an arrow of paint towards the inside.
tl = r.part("tunnel_lamp", (.12, tunnel_h(.12, 2.05) - .005, 2.05), (0, 0, 0), smooth_angle=45, lamp=dict(bulb="phosphor", light=dict(at=[0, -.25, 0], colour="#a8ffe0", power=1.9, reach=3.8), tough=True))
tl.box((.15, .045, 1.24), (0, -.022, 0), "enamel", bevel=.008, colour=drab)
tl.box((.085, .030, 1.12), (0, -.056, 0), "phosphor", bevel=.012, segments=2)
for z in (-.42, -.14, .14, .42):
    tl.tube([(-.068, -.04, z), (-.062, -.088, z), (.062, -.088, z), (.068, -.04, z)], .005, "bare_metal", seg=6)
for z in (-.60, .60):
    tl.box((.11, .055, .035), (0, -.058, z), "enamel", bevel=.008, colour=INK)
f.home_mat(r, (.10, .012, .88), 0, "velvet_green", "brass_dull", "brass_line")
rub_edges(sv, "enamel")
