"""The rest of where she lives: the bench, the noodle corner with the one violet sign, the hole that lets the city in, the pipes, and the
tunnel."""
from bunker_base import *
from bunker_shell import HOME, TUNNEL, SHAFT, SHAFT_R, RING, home_h, tunnel_h, WIN, win_m, LOWY, BASE
from bunker_home import W, IRON_, wood, woodd, drab, darkp, bowl, can, sticks, pad, up_pad, leaf_, CAN
from shell import along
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
    bench.tube([(-.12 + (.17 + .008 * sin(j * 2)) * cos(TAU * i / 18 + a0), .234 + j * .026, .34 + (.17 + .008 * cos(j * 3)) * sin(TAU * i / 18 + a0)) for i in range(19)], .0135, "moulded", seg=7, colour="#c4632a", _smooth=True)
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
bench.lathe([(.048, 0), (.050, .004), (.050, .058), (.052, .060), (.052, .064), (.046, .064), (.045, .048), (0, .050)], (-.36, BT, .17), "enamel", 24, caps=False, colour=worn("#c9742c", 9, .7, 1.1, 5))
# Glasses with bolts in them, in a row at the back. They break.
for k, (x, c) in enumerate(((.34, .5), (.45, .9), (.56, .65))):
    A, B = on(BM, (x, BT, .15), (0, 0, 0))
    j = bench if k else r.part("bolt_jar", A, B, smooth_angle=50, loose=True, turned=True, grab=dict(name="Jar of bolts", mass=.4, sounds=["jar_1", "jar_3"], volume=.35), shatter=dict(of="glass", count=22, mends=300, open=True))
    O = V(x, BT, .15) if k else V(0, 0, 0)
    j.lathe([(.034, .003), (.038, 0), (.041, .006), (.041, .085), (.034, .098), (.034, .108)], tuple(O), "glass_clear", 20, caps=False)
    j.lathe([(.037, .100), (.037, .118), (.034, .121), (0, .121)], tuple(O), "enamel", 20, caps=False, colour=(ORANGE, INK, "#4f8f80")[k])
    for i in range(9 if k == 0 else 5):
        rr = own.uniform(.006, .010)
        a, d = own.uniform(0, TAU), own.uniform(0, .026)
        j.lathe([(rr, 0), (rr, rr * .9), (rr * .5, rr * .9), (rr * .5, rr * 3), (0, rr * 3)], tuple(O + V(d * cos(a), .008 + own.uniform(0, .045), d * sin(a))), "bare_metal", 6, (own.uniform(0, 180), 0, own.uniform(0, 180)), caps=False, facets=True, colour=grey(own.uniform(.5, 1)))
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
bt.lathe([(.030, 0), (.043, .004), (.045, .012), (.045, .150), (.036, .175), (.020, .186), (.016, .196)], (0, 0, 0), "enamel", 24, colour=worn("#3f7f74", 7, .8, 1.1, 2))
bt.lathe([(.0448, .048), (.0482, .050), (.0482, .110), (.0448, .112)], (0, 0, 0), "enamel", 24, caps=False, colour=CREAM)
bt.lathe([(.018, .19), (.018, .222), (.012, .228), (0, .228)], (0, 0, 0), "bare_metal", 16, caps=False)
bt.lathe([(.016, 0), (.016, .010), (0, .012)], (0, .208, -.018), "moulded", 14, stand((0, 0, -1)), caps=False, colour=ORANGE)
bt.tube([(0, .222, 0), (0, .252, .018), (0, .264, .055)], .0065, "brass", seg=8, _smooth=True)
bt.lathe([(.012, .0), (.0135, .004), (.0135, .050), (.0115, .052), (.0105, .02)], (0, .262, .050), "bare_metal", 16, stand((0, .22, 1)), caps=False, colour=grey(.6))
bt.lathe([(.0085, 0), (.010, .010), (.006, .035), (0, .062)], (0, .273, .102), "flame_blue", 10, stand((0, .22, 1)), caps=False)
sp = r.part("spray_bottle", *on(BM, (-.86, BT, .20), (0, -30, 0)), smooth_angle=45, turned=True, loose=True, grab=dict(name="Spray bottle", mass=.5, tags_out=["Water", "Wet"], pour=dict(lip=[0, .245, .075], tags=["Water", "Wet"]), tip=[0, .245, .10], radius=.07, sounds=["drip_1", "rubber_0"], volume=.35))
sp.lathe([(.030, .002), (.036, 0), (.039, .008), (.039, .110), (.030, .150), (.014, .178), (.014, .190)], (0, 0, 0), "glass_green", 22, caps=False)
sp.lathe([(.0365, .004), (.0365, .080), (0, .081)], (0, 0, 0), "water_clear", 20, caps=False)
sp.lathe([(.017, .186), (.017, .208), (0, .210)], (0, 0, 0), "moulded", 16, caps=False, colour=INK)
sp.box((.024, .036, .085), (0, .232, .018), "moulded", bevel=.008, colour=ORANGE)
sp.lathe([(.009, 0), (.009, .016), (.004, .018), (0, .018)], (0, .240, .060), "moulded", 12, stand((0, 0, 1)), caps=False, colour=CREAM)
sp.tube([(0, .222, .044), (0, .195, .050), (0, .170, .040)], [.007, .006, .005], "moulded", seg=8, colour=INK)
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
pot.lathe([(.108, .004), (.114, 0), (.120, .008), (.122, .170), (.127, .174), (.127, .180), (.118, .180), (.116, .012), (0, .012)], (0, 0, 0), "bare_metal", 32, caps=False, colour=grey(1.05))
pot.lathe([(.117, .135), (0, .136)], (0, 0, 0), "moulded", 28, caps=False, colour="#9a5a26")
for s in (-1, 1):
    pot.tube([(s * .120, .135, -.045), (s * .160, .145, -.040), (s * .160, .145, .040), (s * .120, .135, .045)], .008, "bare_metal", seg=8)
pot.lathe([(.022, 0), (.021, .012), (.014, .024), (0, .026)], (.03, .134, .04), "moulded", 12, (10, 0, 8), caps=False, colour="#e9d9b4")
pot.lathe([(.020, 0), (.020, .010), (0, .011)], (-.05, .134, .0), "moulded", 12, (6, 0, -8), caps=False, colour="#6fae4a")
pot.tube([(.05, .10, -.03), (.10, .30, -.09), (.115, .36, -.11), (.120, .345, -.125)], .006, "bare_metal", seg=8)
r.spot("bits", on(NM, (HBX, CT + .42, .33))[0], of="steam", size=[.14, .20, .14], rate=5)
pan = r.part("wok", *on(NM, (HBX + .34, CT + .072, .33), (0, -52, 0)), smooth_angle=60, turned=True, loose=True, grab=dict(name="Wok", mass=1.6, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .06, .05], radius=.14, sounds=["plate_0", "metal_1"], volume=.5))
pan.lathe([(0, .0), (.06, .006), (.11, .030), (.150, .068), (.156, .078), (.150, .078), (.105, .034), (.06, .011), (0, .006)], (0, 0, 0), "bare_metal", 32, caps=False, colour=worn(grey(.34), 6, .7, 1.4, 1))
pan.tube([(0, .066, -.145), (0, .100, -.22), (0, .120, -.30)], [.009, .010, .010], "bare_metal", seg=8, colour=grey(.4))
pan.tube([(0, .108, -.255), (0, .150, -.42)], [.014, .016], "enamel", seg=10, colour=wood, ends="round")
# Food to hold over the flame.
PLT = (-.02 - .16, CT, .47)
cnt.lathe([(.05, .003), (.055, 0), (.095, .014), (.097, .017), (.092, .017), (.055, .006), (0, .005)], PLT, "moulded", 26, caps=False, colour="#33413e")
for name, words, tone in (("skewer", dict(grab=dict(name="Skewer", mass=.08, sounds=["wood_3"], volume=.2, home_after=60), cook=dict(done="skewer_done", burnt="skewer_burnt", takes=10, burns=22, edible=True)), "#e8b9a0"), ("skewer_done", {}, "#b56a32"), ("skewer_burnt", {}, "#241a14")):
    A, B = on(NM, (PLT[0], CT + .034, PLT[2]), (0, 64, 0))
    s_ = r.part(name, A, B, loose=True, turned=True, smooth_angle=60, **words) if words else spare(name, A, B, smooth_angle=60)
    s_.tube([(0, 0, -.16), (0, 0, .10)], .0022, "enamel", seg=6, colour="#c9a56a")
    for i in range(4):
        s_.ball(.0165, (0, 0, .074 - i * .034), "moulded", (1, .95, .95), 9, rough=.10, colour=tone if i % 2 == 0 or name != "skewer" else "#7fae52")
# A shelf with bowls, jars and tins; bottles that break; chopsticks; a cloth on a hook.
sh = r.part("noodle_shelf", *on(NM, (-.42, 1.42, 0)), smooth_angle=40, lm=1.5, touch=dict(sounds=["china_0", "tink_1"], volume=.3))
for y in (0, .36):
    sh.box((1.00, .028, .20), (0, y, .115), "enamel", bevel=.005, colour=wood)
    sh.box((1.00, .012, .008), (0, y + .05, .208), "bare_metal", bevel=.002)
    for x in (-.40, .40):
        plate(sh, [(x, y - .014, .02), (x, y - .014, .20), (x, y - .034, .19), (x, y - .13, .02)], .012, "enamel", .002, colour=INK, out=(1, 0, 0))
        sh.box((.012, .06, .008), (x, y + .03, .208), "bare_metal", bevel=.002)
for i in range(4):
    bowl(sh, (-.36, .015 + i * .024, .115), .075, ("#33413e", CREAM, "#c4632a", "#33413e")[i], 0, True)
for i in range(3):
    bowl(sh, (-.18, .015 + i * .022, .11), .062, ("#e4ddca", "#5f8f82", "#e4ddca")[i], 0, True)
for x, h, c, m_ in ((-.02, .15, "#e2b862", "glass_clear"), (.09, .13, "#7a3a22", "glass_clear"), (.20, .16, "#e9e2cc", "glass_clear")):   # rice, chilli, salt
    sh.lathe([(.040, 0), (.043, .004), (.043, h - .02), (.036, h)], (x, .014, .11), m_, 20, caps=False)
    sh.lathe([(.040, .004), (.040, h * .62), (0, h * .66)], (x, .014, .11), "moulded", 18, caps=False, colour=c)
    sh.lathe([(.040, h - .004), (.040, h + .016), (0, h + .018)], (x, .014, .11), "enamel", 18, caps=False, colour=wood)
sh.lathe([(.034, 0), (.036, .10), (.033, .10), (.031, .01), (0, .01)], (.32, .014, .11), "moulded", 18, caps=False, colour="#5f8f82")
for i in range(9):
    a = i * 2.4
    sh.tube([(.32 + .012 * cos(a), .03, .11 + .012 * sin(a)), (.32 + .032 * cos(a), .23 + .006 * (i % 3), .11 + .032 * sin(a))], [.0024, .0033], "enamel", seg=5, colour=("#2a1a12", "#8a2f1c", "#c9a56a")[i % 3])
for i in range(8):                               # a pile of tins, as one keeps in a bunker
    can(sh, (-.42 + (i % 5) * .072 + (.036 if i > 4 else 0), .374 + (.118 if i > 4 else 0), .11), i, (0, i * 70, 0), open_=False, seg=11)
for i in range(4):                               # noodles in bags
    sh.box((.105, .045, .13), (.06 + .0 * i, .398 + i * .047, .115), "enamel", (0, (4, -6, 2, 8)[i], 0), bevel=.016, segments=2, colour=(ORANGE, CREAM, ORANGE, "#5f8f82")[i])
sh.box((.20, .17, .15), (.33, .460, .115), "carton", (0, 6, 0), bevel=.004)
sticker(sh, 6, place((.33, .465, .115), (0, 6, 0)) @ Matrix.Translation((0, 0, .076)), .12, 3)
for i in range(4):                               # what hangs under it
    x = -.30 + i * .16
    sh.tube([(x, -.014, .17), (x, -.036, .17), (x, -.036, .182), (x, -.024, .186)], .0028, "bare_metal", seg=5)
    if i == 0:
        sh.tube([(x, -.04, .18), (x, -.25, .18)], .005, "bare_metal", seg=7); sh.lathe([(.0, -.022), (.030, -.012), (.040, .010), (.036, .010), (.028, -.008), (0, -.017)], (x, -.262, .18), "bare_metal", 18, caps=False)
    elif i == 1:
        sh.tube([(x, -.04, .18), (x, -.20, .18)], .006, "enamel", seg=7, colour=wood); sh.lathe([(.05, -.035), (.052, .0), (.048, .0), (.046, -.033), (0, -.05)], (x, -.225, .18), "bare_metal", 18, stand((0, .5, .9)), caps=False)
    elif i == 2:
        sh.box((.022, .17, .006), (x, -.12, .18), "enamel", bevel=.002, colour=wood); sh.box((.055, .09, .005), (x, -.25, .18), "bare_metal", bevel=.002)
    else:
        sh.sheet(lambda u, v, x=x: V(x + (u - .5) * (.06 + .07 * v), -.04 - .24 * v, .18 + .012 * sin(u * 11) * v), 8, 5, "wool", thick=.004, colour="#c08a5a")
for k, (x, mat_, h) in enumerate(((.30, "glass_green", .29), (.39, "glass_amber", .24), (.465, "glass_green", .26))):
    A, B = on(NM, (-.36 + k * .085, CT, .10))
    if k:                                        # these stay where they are
        if k == 1:
            f.bottle(cnt, (-.36 + k * .085, CT, .10), h, mat_, "enamel", "enamel", .034)
        continue
    b_ = r.part("bottle", A, B, smooth_angle=55, turned=True, loose=True, grab=dict(name=("Rice wine", "Soy sauce", "Melon syrup")[k], mass=.5, tags_out=["Projectile"], sounds=["glass_0", "glass_2"], volume=.35), shatter=dict(of="glass", broken="bottle_broken" + ("_2" if k else ""), count=26, mends=300, open=True))
    f.bottle(b_, (0, 0, 0), h, mat_, "enamel", "enamel", .034)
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
fr.lathe([(.05, 0), (.055, .05), (.056, .054), (0, .056)], (.13, .557, .28), "moulded", 18, caps=False, colour=CREAM)
fd_ = r.part("fridge_door", *on(FM, (-fw / 2 + .004, 0, fd + .004)), smooth_angle=36, turned=True, loose=True, hinge=dict(open=-105, axis="y", seconds=.7, text="Fridge", sound="cabinet_0", shuts="cabinet_1"))
fd_.box((fw - .008, fh - .004, .040), (fw / 2 - .004, fh / 2, .022), "enamel", bevel=.012, segments=2, colour=worn("#c3bda6", 3, .85, 1.06, 5))
fd_.box((fw - .09, fh - .09, .010), (fw / 2 - .004, fh / 2, -.002), "moulded", bevel=.003, colour=CREAM)
fd_.tube([(fw - .06, .52, .040), (fw - .06, .53, .072), (fw - .06, .70, .072), (fw - .06, .71, .040)], .009, "bare_metal", seg=8)
for k, (x, y, s_, a) in enumerate(((.16, .62, .13, -8), (.32, .56, .10, 12), (.20, .42, .11, 5), (.36, .34, .14, -14))):
    sticker(fd_, (1, 4, 7, 5)[k], place((x, y, .0425)), s_, a, .002)
cold = r.part("frozen_bottle", *on(FM, (.12, .305, .30)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Far too cold", mass=.6, tags_out=["Cold", "Freezer"], tip=[0, .12, 0], radius=.08, sounds=["tink_0", "glass_1"], volume=.35, home_after=90))
cold.lathe([(.030, .002), (.036, 0), (.040, .006), (.040, .130), (.030, .165), (.016, .185), (.016, .205)], (0, 0, 0), "puddle_frozen", 20, caps=False)
cold.lathe([(.020, .200), (.020, .222), (0, .224)], (0, 0, 0), "enamel", 16, caps=False, colour="#5f8f82")
for i in range(9):                               # rime on its shoulders
    a = i * 2.4
    cold.ball(.010, (.034 * cos(a), .10 + .009 * i, .034 * sin(a)), "puddle_frozen", (1, .6, 1), 6, rough=.3)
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
sl.lathe([(.055, .003), (.060, 0), (.075, .10), (.078, .102), (.070, .102), (.058, .02)], (-1.86, 0, .15), "enamel", 22, caps=False, colour=worn("#33413e", 5, .8, 1.2, 1))
sl.lathe([(.068, .085), (0, .092)], (-1.86, 0, .15), "soil", 16, caps=False)
for i in range(10):
    leaf_(sl, (-1.86 + .01 * cos(i), .09, .15 + .01 * sin(i)), i * 137.5, .30 - .012 * i, .040, 82 - 3 * i, 30 + 6 * i, "#5f8f5a", 5, .5)
bn = r.part("field_glasses", *on(inside, (.62, .045, .14), (0, 168, 0)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Field glasses", mass=.7, sounds=["rubber_1", "glass_0"], volume=.3))
for s in (-1, 1):
    bn.lathe([(.017, -.085), (.020, -.082), (.020, -.060), (.016, -.055), (.022, -.02), (.034, .02), (.036, .07), (.033, .072), (.031, .062), (0, .060)], (s * .036, 0, 0), "tyre", 20, stand((s * .03, 0, 1)), caps=False, colour=worn("#7d8a78", 9, .8, 1.1, s))
    bn.lathe([(.030, .063), (0, .064)], (s * .036 + s * .002, 0, 0), "glass_green", 18, stand((s * .03, 0, 1)), caps=False)
bn.box((.030, .018, .05), (0, .004, -.01), "moulded", bevel=.005, colour=BLACKISH)
bn.lathe([(.010, -.02), (.010, .02)], (0, .016, -.01), "moulded", 12, stand((0, 0, 1)), colour=ORANGE)
sm2 = r.part("sill_mug", *on(inside, (.98, 0, .17), (0, 30, 0)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Mug", mass=.3, sounds=["mug_0", "china_1"], volume=.35))
f.mug(sm2, (0, 0, 0), "paint_gloss", .09, .040, 0)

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


def coat_(u, v):
    """Round it goes, from the hook to the hem: wider as it falls, in folds."""
    a = TAU * u
    w = lerp(.05, .24, smooth(v / .16)) * (1 + .22 * max(0, v - .16))
    d = lerp(.025, .070, smooth(v / .2)) * (1 + .4 * v)
    k = 1 + (.16 * sin(a * 7 + 1) + .08 * sin(a * 11)) * smooth((v - .15) / .5)
    return V(w * k * cos(a), .0 - 1.02 * v, d * k * sin(a) - .010)


coat.sheet(coat_, 30, 6, "hide", thick=.004, uv_scale=(2, 2), colour=yl)
for s in (-1, 1):
    coat.loft([[(s * (.215 + .035 * k + .04 * cos(a)), -.13 - .62 * k, .012 + .036 * sin(a) * (1 + .1 * sin(k * 9))) for a in [TAU * j / 12 for j in range(12)]] for k in (0, .2, .45, .7, 1)], "hide", colour=yl)
coat.loft([[(x * k * 1.0, y, z * k + dz) for x, z in corners(.20, .13, .05, 3)] for y, k, dz in ((.02, .3, 0), (.0, .8, .01), (-.07, 1.05, .035), (-.14, .95, .055), (-.20, .55, .05))], "hide", colour=yl)
for i in range(4):
    coat.lathe([(.010, 0), (.010, .004), (0, .005)], (.03, -.30 - i * .17, .082 + .012 * i), "moulded", 10, stand((0, 0, 1)), caps=False, colour=INK)
hel = r.part("bike_helmet", *on(m, (.26, 1.60, .150), (0, 0, 0)), smooth_angle=60, turned=True, loose=True, grab=dict(name="Helmet", mass=1.1, sounds=["rubber_0", "thud_1"], volume=.4))
hel.lathe([(.088, -.115), (.105, -.105), (.122, -.05), (.128, .0), (.118, .06), (.085, .108), (.040, .130), (0, .135)], (0, 0, 0), "enamel", 28, caps=False, scale=(1, 1, 1.12), colour=worn(INK, 6, .8, 1.3, 1))
hel.lathe([(.100, -.112), (.085, -.10), (0, -.06)][::-1], (0, -.004, 0), "hide", 24, caps=False, scale=(1, 1, 1.12), colour="#39423e")
hel.sheet(lambda u, v: V(.134 * sin((u - .5) * 2.5), lerp(-.035, .055, v), .150 * cos((u - .5) * 2.5) * (1 - .10 * v)), 14, 3, "moulded", both=True, thick=.004, colour="#15302b")
sticker(hel, 0, place((.128, .055, .02), (0, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Y"), .075, 0)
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
