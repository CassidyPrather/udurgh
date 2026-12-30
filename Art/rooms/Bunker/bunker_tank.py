"""The tank. Nobody's: it has the measures of a real one (hull 7.6 m, 3.7 over the skirts, 2.45 to the roof), and the rest was thought up.

Everything of the hull is in its own space: x to its right, y up from the floor, z to its nose. The turret has the same, turned."""
from bunker_base import *

AT, YAW, TURN = (-.30, 19.90), 150, 35           # where it stands, which way it looks, how far the turret is turned
TM = place((AT[0], G, AT[1]), (0, YAW, 0))
RINGZ = -.05                                     # the middle of the turret's ring
UM = TM @ Matrix.Translation((0, 0, RINGZ)) @ Matrix.Rotation(math.radians(TURN), 4, "Y")
HULL = ((AT[0], G, AT[1]), (0, YAW, 0))
TURRET = (tuple(UM.translation), (0, YAW + TURN, 0))
HW, TW, SP, DK, ED = 1.80, 1.14, 1.12, 1.48, 1.56     # half its width, half between the tracks, under the sponsons, the deck, the engine's
MUD = "#8d7d62"



steel = lambda k=1.0, seed=0.0: worn(grey(1.22 * k), 1.1, .84, 1.12, seed, MUD, 0, 1.05)
high = lambda k=1.0, seed=0.0: worn(grey(1.22 * k), 1.1, .84, 1.12, seed)
mirror = lambda q: (-q[0], q[1], q[2])
MID = V(0, 1, 0)


def armour(p, pts, thick, tone, bevel=.008, out=None):
    c = sum((V(q) for q in pts), Vector()) / len(pts)
    plate(p, pts, thick, "armour", bevel, colour=tone, out=out if out is not None else V(c.x, c.y - 1.0, c.z * .4))


def block(p, pts, thick, tone, gap=.012, bevel=.012, out=None, heads=0, rad=.015):
    """A block of armour that is bolted on: it stands thick out of the face it is on."""
    c = sum((V(q) for q in pts), Vector()) / len(pts)
    n = normal_of(pts)
    o = V(out) if out is not None else V(c.x, c.y - 1.9, c.z)
    n = n if n.dot(o) > 0 else -n
    small = inset(pts, gap)
    plate(p, [q + n * thick for q in small], thick + .004, "armour", bevel, colour=tone, out=n)
    if heads:
        for q in inset(small, .055)[:heads]:
            bolt(p, q + n * thick, n, rad)


# -- the hull ------------------------------------------------------------------------------------------------------------------
hull = r.part("tank_hull", *HULL, smooth_angle=32, lm=1.4)
paint_ = steel()
GL = lambda x, z, up=0: V(x, DK - (z - 2.48) * (.52 / 1.34) + up * .932, z + up * .361)      # on the slope in front
glacis = [GL(-TW, 3.82), GL(TW, 3.82), GL(TW, 3.41), GL(HW, 3.41), GL(HW, 2.48), GL(-HW, 2.48), GL(-HW, 3.41), GL(-TW, 3.41)]
armour(hull, glacis, .05, paint_, out=(0, 1, .4))
armour(hull, [(-TW, .955, 3.82), (TW, .955, 3.82), (TW, .50, 3.28), (-TW, .50, 3.28)], .05, paint_, out=(0, -1, 1))
for s in (-1, 1):
    armour(hull, [(s * TW, .50, 3.28), (s * TW, .955, 3.82), (s * TW, 1.115, 3.41), (s * TW, SP, -3.60), (s * TW, .62, -3.50), (s * TW, .50, -3.25)], .05, paint_, .004, out=(s, 0, 0))
    armour(hull, [(s * HW, SP, 3.41), (s * HW, DK, 2.48), (s * HW, DK, -1.56), (s * HW, ED, -1.68), (s * HW, ED, -3.72), (s * HW, SP, -3.62)], .04, paint_, out=(s, 0, 0))
    armour(hull, [(s * (TW - .02), SP, 3.41), (s * HW, SP, 3.41), (s * HW, SP, -3.62), (s * (TW - .02), SP, -3.62)], .03, paint_, .003, out=(0, -1, 0))
    # Mudguards: a flat piece over the track, and a flap of rubber with a fold in it.
    armour(hull, [(s * (TW + .01), 1.135, 3.36), (s * (HW + .03), 1.135, 3.36), (s * (HW + .03), 1.135, 3.72), (s * (HW - .10), 1.135, 3.86), (s * (TW + .01), 1.135, 3.86)], .022, paint_, .004, out=UP)
    plate(hull, [(s * (TW + .03), 1.12, 3.85), (s * (HW - .10), 1.12, 3.85), (s * (HW - .10), .86, 3.93), (s * (TW + .03), .84, 3.93)], .014, "tyre", .003, colour=worn(grey(.6), 3, .7, 1.1, s, MUD, .7, .4), out=(0, 0, 1))
    armour(hull, [(s * (TW + .01), 1.135, -3.60), (s * (HW + .02), 1.135, -3.60), (s * (HW + .02), 1.10, -3.86), (s * (TW + .01), 1.10, -3.86)], .02, paint_, .004, out=UP)
    plate(hull, [(s * (TW + .03), 1.095, -3.85), (s * (HW - .02), 1.095, -3.85), (s * (HW - .02), .70, -3.90), (s * (TW + .03), .72, -3.90)], .014, "tyre", .003, colour=worn(grey(.6), 3, .7, 1.1, s + 4, MUD, .6, .4), out=(0, 0, -1))
armour(hull, [(-TW, .50, 3.28), (TW, .50, 3.28), (TW, .50, -3.25), (-TW, .50, -3.25)], .04, steel(.8), .003, out=(0, -1, 0))
armour(hull, [(-HW, ED, -3.72), (HW, ED, -3.72), (HW, SP, -3.62), (-HW, SP, -3.62)], .04, paint_, out=(0, 0, -1))
armour(hull, [(-TW, SP, -3.62), (TW, SP, -3.62), (TW, .62, -3.50), (-TW, .62, -3.50)], .04, paint_, out=(0, 0, -1))
armour(hull, [(-TW, .62, -3.50), (TW, .62, -3.50), (TW, .50, -3.25), (-TW, .50, -3.25)], .04, paint_, out=(0, -1, -.5))
# The roof, with the hole that the driver goes in by.
DX, DZ = -.60, 2.00
roof_m = about((0, DK, 0), UP)
flat = lambda x, z: tuple((roof_m.inverted() @ V(x, DK, z)).xy)
hole = [flat(DX + a, DZ + b) for a, b in corners(.66, .54, .16, 5)]
ring_plate(hull, [flat(*q) for q in ((-HW, 2.48), (HW, 2.48), (HW, -1.56), (-HW, -1.56))], hole, roof_m, .045, "armour", .006, colour=high())
armour(hull, [(-HW, DK, -1.56), (HW, DK, -1.56), (HW, ED, -1.68), (-HW, ED, -1.68)], .04, high(), .003, out=UP)
armour(hull, [(-HW, ED, -1.68), (HW, ED, -1.68), (HW, ED, -3.72), (-HW, ED, -3.72)], .04, high(.95), out=UP)
# Beads where the plates meet.
for s in (-1, 1):
    weld(hull, [(s * (TW + .004), .52, 3.31), (s * (TW + .004), .945, 3.80), (s * (TW + .004), 1.11, 3.42)], .011, colour=high(1.08))
    weld(hull, [(s * (HW - .006), SP + .02, 3.38), (s * (HW - .006), DK - .002, 2.49), (s * (HW - .006), DK - .002, 1.2)], .011, colour=high(1.08), step=.07)
weld(hull, [(-TW, .952, 3.825), (TW, .952, 3.825)], .013, colour=high(1.08), step=.06)
weld(hull, [(-HW, DK, 2.482), (HW, DK, 2.482)], .011, colour=high(1.08), step=.07)
hull.lathe([(1.06, DK - .01), (1.06, DK + .10), (1.02, DK + .11), (1.02, DK + .19)], (0, 0, RINGZ), "armour", 48, caps=False, colour=high(.8))
# A collar round the driver's hatch, three blocks that he looks through, and something to splash the mud aside.
rows = [[V(DX + a, DK + y, DZ + b) for a, b in corners(.66 + w, .54 + w, .16 + w / 2, 5)] for w, y in ((.004, -.03), (.004, .040), (.020, .050), (.090, .050), (.108, .036), (.118, -.006))]
n = len(rows[0])
hull.mesh([tuple(q) for row in rows for q in row], [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(5) for j in range(n)], "armour", closed=False, colour=high(1.05))
hull.bm.normal_update()
hull.bm.faces.ensure_lookup_table()
bad = [f for f in hull.bm.faces[-5 * n:] if f.normal.dot((f.calc_center_median() - V(DX, DK - .25, DZ)) * (1 if (f.calc_center_median().y > DK + .044 or V(f.calc_center_median().x - DX, 0, f.calc_center_median().z - DZ).length > .42) else -1)) < 0]


def look_through(p, m, w=.20, tone=high(.9), deep=.09, tall=.085):
    """A block of glass in a hood: z out of the glass."""
    e = turn_of(m)
    q = lambda x, y, z: tuple(m @ V(x, y, z))
    p.box((w, tall, deep), q(0, tall / 2, -deep / 2), "armour", e, bevel=.010, taper=.94, colour=tone)
    p.box((w - .040, tall - .040, .012), q(0, tall / 2 - .003, .0015), "moulded", e, bevel=.002, colour="#0c1f1c")
    p.box((w + .022, .012, .040), q(0, tall + .001, .006), "armour", e, bevel=.004, colour=tone)


for k, (x, z, y) in enumerate(((DX - .27, DZ + .395, 24 * -1), (DX, DZ + .425, 0), (DX + .27, DZ + .395, 24))):
    look_through(hull, place((x, DK, z), (0, y, 0)), .19)
hull.tube([GL(-1.45, 2.78, .035), GL(DX, 3.05, .035), GL(.25, 2.78, .035)], .028, "armour", seg=8, colour=high(1.05), ends="round")
# What is on the slope: hooks with shackles, lamps in their guards, spare links, a bar to hold on to.
for s in (-1, 1):
    c = V(s * .80, .80, 3.655)
    f = about(c, V(0, -.76, .65))
    hull.box((.20, .24, .03), tuple(c), "armour", turn_of(f), bevel=.006, colour=steel(.95, 3))
    for x in (-.045, .045):
        plate(hull, [f @ V(x - .016, y, z) for y, z in ((-.08, 0), (.08, 0), (.055, .10), (0, .125), (-.055, .10))], .032, "armour", .006, colour=steel(1, 2), out=f.to_3x3() @ V(-1, 0, 0))
    hull.tube([f @ V(-.085, 0, .075), f @ V(.085, 0, .075)], .020, "bare_metal", seg=10, colour=grey(.7))
    bow = [f @ V(-.068, 0, .075), f @ V(-.075, -.07, .12), f @ V(-.05, -.145, .16), f @ V(0, -.175, .175), f @ V(.05, -.145, .16), f @ V(.075, -.07, .12), f @ V(.068, 0, .075)]
    hull.curve(bow, .017, "enamel", seg=8, steps=3, colour=worn(ORANGE, 8, .7, 1.1, s))
    # The lamp's guard. The lamp itself is a part of its own.
    b = GL(s * 1.30, 3.18, 0)
    for dx in (-.15, .15):
        hull.tube([b + V(dx, -.02, .10), b + V(dx, .27, .10), b + V(dx, .27, -.10), b + V(dx, .02, -.12)], .012, "armour", seg=7, colour=high(1.05))
    hull.tube([b + V(-.15, .27, .02), b + V(.15, .27, .02)], .012, "armour", seg=7, colour=high(1.05))
for k in range(3):                               # three spare links in a rack, on the nose
    f = about(GL(.42 + k * .0, 3.52 - k * .185, .034), V(0, .932, .361), V(0, -.361, .932))
    for w, d, t, y, m, c in ((.56, .135, .045, 0, "bare_metal", grey(.55)), (.24, .11, .030, .030, "tyre", grey(.5)), (.045, .155, .055, 0, "bare_metal", grey(.45))):
        for x in ((0,) if w > .5 else (-.14, .14) if w > .2 else (-.30, .30)):
            hull.box((w, d, t), tuple(f @ V(x, 0, .010 + y)), m, turn_of(f), bevel=.005, colour=c)
f = about(GL(.42, 3.335, .034), V(0, .932, .361), V(0, -.361, .932))
for x in (-.12, .12):
    hull.box((.045, .60, .012), tuple(f @ V(x, 0, .062)), "armour", turn_of(f), bevel=.003, colour=high(1.05))
    for y in (-.28, .28):
        bolt(hull, f @ V(x, y, .068), V(0, .932, .361), .014)
# Along the sides of the deck: a cable as thick as a thumb in its clips, and the tools that one digs oneself out with.
for s, line in ((1, [(1.60, 2.2), (1.64, 1.4), (1.62, .3), (1.66, -.8), (1.62, -1.45)]),):
    path = through([V(x * s, DK + .032, z) for x, z in line], 0, 5)[0]
    hull.tube(path, .021, "bare_metal", seg=8, _smooth=True, colour=grey(.5))
    for i in (0, -1):
        e, o = path[i], (path[i] - path[i + (1 if i == 0 else -1)]).normalized()
        hull.tube([e + V(0, .0, 0) + o * .06 + V(.05 * cos(a) * 0 + .0, 0, 0) + V(-o.z, 0, o.x) * .055 * sin(a) + o * (.07 - .07 * cos(a)) for a in [TAU * j / 14 for j in range(15)]], .020, "bare_metal", seg=8, _smooth=True, colour=grey(.55))
    for z in (1.75, .8, -.3, -1.15):
        x = min(path, key=lambda q: abs(q.z - z)).x
        hull.box((.09, .012, .035), (x, DK + .058, z), "armour", bevel=.003, colour=high(1.05))
        for dx in (-.040, .040):
            hull.box((.012, .06, .035), (x + dx, DK + .028, z), "armour", bevel=.002, colour=high(1.05))
wood = worn("#8a6238", 6, .7, 1.15, 3)
hull.tube([(-1.62, DK + .035, 1.25), (-1.62, DK + .035, -.10)], .019, "enamel", seg=8, colour=wood, ends="round")          # a shovel
hull.loft([[(-1.62 + x * w, DK + .035 + y, z) for x, y in ((-1, .012), (-.5, .0), (.5, .0), (1, .012), (.5, .008), (-.5, .008))] for z, w in ((-.06, .03), (-.12, .085), (-.34, .095), (-.40, .07), (-.45, .012))], "bare_metal", colour=grey(.6))
hull.tube([(-1.47, DK + .03, 1.15), (-1.47, DK + .03, -.35), (-1.47, DK + .055, -.45)], [.014, .014, .010], "bare_metal", seg=6, colour=grey(.5))   # a bar
for x, z in ((-1.62, 1.0), (-1.62, .15), (-1.47, .95), (-1.47, .05)):
    hull.box((.075, .010, .03), (x, DK + .058, z), "armour", bevel=.002, colour=high(1.05))
    for dx in (-.034, .034):
        hull.box((.010, .058, .03), (x + dx, DK + .028, z), "armour", bevel=.002, colour=high(1.05))
# Over the engine: two round grilles with a fan under each, slats between, and lids with handles.
for s in (-1, 1):
    c = V(s * .74, ED, -2.98)
    hull.lathe([(.50, -.004), (.50, .022), (.485, .030), (.435, .030), (.425, .022), (.425, .004)], tuple(c), "armour", 36, caps=False, colour=high(1.05))
    hull.lathe([(.44, .004), (0, .004)], tuple(c), "moulded", 36, caps=False, colour="#0b0d0d")
    for i in range(7):
        a = TAU * i / 7
        q = lambda rad, da, y: tuple(c + V(rad * cos(a + da), y, rad * sin(a + da)))
        hull.mesh([q(.09, 0, .006), q(.40, -.10, .006), q(.40, .34, .013), q(.09, .55, .013)], [(0, 1, 2, 3)], "moulded", closed=False, colour="#4b5450")
    hull.lathe([(.10, .004), (.10, .016), (0, .020)], tuple(c), "moulded", 18, caps=False, colour="#39423e")
    for i in range(7):
        x = -.36 + i * .12
        z = math.sqrt(.445 ** 2 - x * x)
        hull.box((.026, .016, 2 * z), (c.x + x, ED + .020, c.z), "armour", bevel=.003, colour=high(.95))
    for i in range(8):
        a = TAU * (i + .5) / 8
        bolt(hull, c + V(.468 * cos(a), .030, .468 * sin(a)), UP, .010, washer=False)
hull.box((1.30, .020, .56), (.62, ED + .008, -2.06), "armour", bevel=.006, colour=high(1.0, 5))
hull.box((1.02, .020, .56), (-.62, ED + .008, -2.06), "armour", bevel=.006, colour=high(1.0, 6))
for x0, x1, z in ((.05, 1.19, -2.06), (-1.05, -.19, -2.06)):
    for i in range(6):                           # slats that lean
        hull.box((x1 - x0, .012, .070), ((x0 + x1) / 2, ED + .034, z - .20 + i * .08), "armour", (-32, 0, 0), bevel=.002, colour=high(.9, i))
    for x in (x0, x1):
        hull.box((.03, .05, .50), (x, ED + .034, z), "armour", bevel=.004, colour=high(1.05))
for x in (-1.50, 1.52):
    hull.lathe([(.10, 0), (.10, .018), (.085, .028), (.03, .030), (.03, .042), (0, .044)], (x, ED, -2.0), "armour", 20, caps=False, colour=high(1.05))
    hull.box((.15, .016, .022), (x, ED + .044, -2.0), "armour", (0, 30, 0), bevel=.004, colour=high(1.1))
# Behind: slats for the hot air, a pipe on each side with a lid that rain opens and soot blackens, lamps, a hitch.
for y in range(5):
    hull.box((1.70, .012, .075), (0, 1.02 - y * .075, -3.625 + y * .016), "armour", (42, 0, 0), bevel=.002, colour=steel(.8, y))
for x in (-.87, 0, .87):
    hull.box((.035, .42, .06), (x, .87, -3.62), "armour", (-11.3, 0, 0), bevel=.004, colour=steel())
hull.box((1.72, .035, .07), (0, 1.075, -3.645), "armour", bevel=.004, colour=steel())
hull.box((1.72, .035, .07), (0, .665, -3.555), "armour", bevel=.004, colour=steel())
soot = lambda q: times(steel()(q), .45)
for s in (-1, 1):
    hull.tube([(s * 1.45, 1.34, -3.62), (s * 1.45, 1.34, -3.78), (s * 1.45, 1.40, -3.88)], [.095, .095, .090], "armour", seg=20, colour=soot, caps=False)
    hull.tube([(s * 1.45, 1.40, -3.88), (s * 1.45, 1.34, -3.78), (s * 1.45, 1.34, -3.66)], [.080, .080, .080], "moulded", seg=20, colour="#0c0b0a", caps=False)
    hull.lathe([(.125, 0), (.125, .016), (.097, .024)], (s * 1.45, 1.34, -3.70), "armour", 20, stand((0, 0, -1)), caps=False, colour=steel())
    hull.box((.17, .085, .045), (s * .98, 1.42, -3.72), "armour", bevel=.008, colour=steel(1.05))
    for dx, c in ((-.04, "#8d2f1c"), (.04, ORANGE)):
        hull.lathe([(.028, 0), (.028, .010), (.018, .018), (0, .020)], (s * .98 + dx, 1.42, -3.742), "moulded", 14, stand((0, 0, -1)), caps=False, colour=c)
hull.box((.26, .20, .10), (0, .62, -3.56), "armour", bevel=.012, colour=steel())
hull.tube([(0, .62, -3.60), (0, .62, -3.72), (0, .70, -3.80), (0, .74, -3.74)], .028, "bare_metal", seg=10, colour=grey(.6))
# Skirts. Two on the side towards the window are off: she was looking at the track.
skirt = hull
OFF = (2, 3)
zs = [3.16 - i * 1.03 for i in range(7)]
for s in (-1, 1):
    for i in range(6):
        if s > 0 and i in OFF:
            continue
        z0, z1 = zs[i] - .008, zs[i + 1] + .008
        low = .66 if i < 3 else .74
        t = .055 if i < 3 else .026
        x = s * (HW + .02 + t)
        q = [(x, low + .10, z0), (x, low, z0 - .10), (x, low, z1), (x, 1.31, z1), (x, 1.31, z0)] if i == 0 else [(x, low, z0), (x, low, z1 + .12), (x, low + .12, z1), (x, 1.31, z1), (x, 1.31, z0)] if i == 5 else [(x, low, z0), (x, low, z1), (x, 1.31, z1), (x, 1.31, z0)]
        plate(skirt, q, t, "armour", .009, colour=steel(1, i + s), out=(s, 0, 0))
        if i >= 3:                               # rubber along the bottom
            plate(skirt, [(x - s * .004, low + .06, z0 - .01), (x - s * .004, low - .10, z0 - .01), (x - s * .004, low - .10, z1 + (.24 if i == 5 else .01)), (x - s * .004, low + .06, z1 + (.10 if i == 5 else .01))], .016, "tyre", .003, colour=worn(grey(.55), 3, .7, 1.1, i, MUD, .5, .5), out=(s, 0, 0))
        for z in (z0 - .16, z1 + .16):
            skirt.box((.022, .075, .15), (x + s * .009, 1.25, z), "armour", bevel=.004, colour=steel(1.06))
            for dz in (-.045, .045):
                bolt(skirt, (x + s * .020, 1.25, z + dz), (s, 0, 0), .012, washer=False)
        if i in (1, 4):                          # a step cut in it
            skirt.box((.010, .09, .24), (x + s * .001, .93, (z0 + z1) / 2), "moulded", bevel=.004, colour="#141716")
    for i in OFF if s > 0 else ():               # and the arms that they hung on
        for z in (zs[i] - .16, zs[i + 1] + .16):
            skirt.box((.045, .06, .11), (s * (HW + .012), 1.25, z), "armour", bevel=.006, colour=steel(1.0))
            skirt.lathe([(.016, 0), (.016, .05), (0, .052)], (s * (HW + .03), 1.25, z), "bare_metal", 10, stand((s, 0, 0)), caps=False)
rub_edges(hull, "armour")

# -- what it runs on ------------------------------------------------------------------------------------------------------------------
RUNX = 1.485
WZ = [2.28 - .75 * i for i in range(7)]
WY, WR = .425, .335
IDLE, DRIVE = (3.02, .70, .30), (-3.02, .735, .285)
run = r.part("tank_wheels", *HULL, smooth_angle=36)
rubberish = worn(grey(.50), 4, .75, 1.15, 0, MUD, 0, .6)
dish = steel(1, 9)
for s in (-1, 1):
    out = stand((s, 0, 0))
    back = stand((-s, 0, 0))
    for k, z in enumerate(WZ):
        for turn, x, full in ((out, RUNX + .055, True), (back, RUNX - .055, False)):
            a = (s * x, WY, z)
            run.lathe([(.300, .002), (.335, .012), (.335, .138), (.274, .146)] if full else [(.335, .0), (.335, .140), (.10, .10)], a, "tyre", 16 if full else 10, turn, caps=False, colour=rubberish)
            if full:
                run.lathe([(.274, .136), (.250, .100), (.140, .058), (.116, .130), (.095, .148), (0, .156)], a, "armour", 16, turn, caps=False, colour=dish)
            if full:
                for j in range(5 if s > 0 else 0):   # on the other side the skirts are in front of them
                    b = TAU * (j + k * .3) / 5
                    bolt(run, V(s * (x + .080), WY + .198 * cos(b), z + .198 * sin(b)), (s, 0, 0), .017, washer=False)
        # The arm that lets it ride over things.
        run.tube([(s * (TW + .05), .66, z + .30), (s * (TW + .05), WY, z)], [.062, .050], "armour", seg=5, colour=steel(.8, k), _smooth=True)
    z, y, rr = IDLE
    for turn, x in ((out, RUNX + .055), (back, RUNX - .055)):
        run.lathe([(rr - .04, .004), (rr, .008), (rr, .115), (rr - .045, .120), (rr - .06, .075), (.10, .055), (.09, .115), (.07, .125), (0, .125)], (s * x, y, z), "armour", 22, turn, caps=False, colour=dish)
        if x > RUNX:
            for j in range(6):                   # holes that let the mud out
                b = TAU * j / 6
                run.lathe([(.036, .0), (0, .0)], (s * (x + .0685), y + .165 * cos(b), z + .165 * sin(b)), "moulded", 12, turn, caps=False, colour="#0f1110")
    run.lathe([(.11, 0), (.11, .30), (0, .30)], (s * TW, y, z), "armour", 14, out, caps=False, colour=steel(.8))
    z, y, rr = DRIVE
    for x, turn in ((RUNX + .235, out), (RUNX - .235, back)):
        teeth, pts = 11, []
        for i in range(teeth):
            for da, q in ((-.30, rr - .045), (-.16, rr + .045), (.16, rr + .045), (.30, rr - .045)):
                b = TAU * (i + da) / teeth
                pts.append((s * x, y + q * cos(b), z + q * sin(b)))
        plate(run, pts, .035, "bare_metal", 0, colour=worn(grey(.72), 5, .7, 1.1, x), out=(s if turn == out else -s, 0, 0))
    run.lathe([(.235, -.21), (.235, .24), (.215, .252), (.20, .20), (.125, .17), (.115, .265), (.095, .285), (0, .290)], (s * RUNX, y, z), "armour", 22, out, caps=False, colour=dish)
    for j in range(10):
        b = TAU * j / 10
        bolt(run, V(s * (RUNX + .185), y + .162 * cos(b), z + .162 * sin(b)), (s, 0, 0), .014, washer=False)
    run.lathe([(.17, 0), (.17, .20), (.13, .22), (0, .22)], (s * TW, y, z), "armour", 18, out, caps=False, colour=steel(.8))
    for z in (.65, -.65) if s > 0 else ():       # behind the skirts there would be more: what the top of the track lies on
        for x in (RUNX + .07,):
            run.lathe([(.05, 0), (.085, 0), (.085, .08), (.05, .08)], (s * x, .905, z), "tyre", 14, stand((1, 0, 0)), caps=False, colour=grey(.5))
            run.lathe([(.05, .001), (0, .001)], (s * x + (.08 if s > 0 else 0), .905, z), "armour", 12, out, caps=False, colour=dish)
        run.tube([(s * TW, .905, z), (s * (RUNX + .10), .905, z)], .026, "armour", seg=8, colour=dish)


def touching(a, b):
    """Where a belt that goes from circle a to circle b (z, y, radius), keeping them on its right, leaves the one and meets the other."""
    d = V(b[0] - a[0], b[1] - a[1], 0)
    far = d.length
    d /= far
    left = V(-d.y, d.x, 0)
    c = (a[2] - b[2]) / far
    n = d * c + left * math.sqrt(1 - c * c)
    return V(a[0], a[1], 0) + n * a[2], V(b[0], b[1], 0) + n * b[2]


def track_line():
    pin = .040
    rings = [(WZ[0], WY, WR + pin), (WZ[-1], WY, WR + pin), (DRIVE[0], DRIVE[1], DRIVE[2] + pin - .01), (IDLE[0], IDLE[1], IDLE[2] + pin)]
    legs = [touching(a, b) for a, b in zip(rings, rings[1:] + rings[:1])]
    pts = []
    for i, c in enumerate(rings):
        (p0, p1), (q0, _) = legs[i - 1], legs[i]
        a0, a1 = math.atan2(p1.y - c[1], p1.x - c[0]), math.atan2(q0.y - c[1], q0.x - c[0])
        while a1 > a0 + 1e-6:
            a1 -= TAU
        m = max(2, int((a0 - a1) / .12))
        pts += [V(c[0] + c[2] * cos(lerp(a0, a1, j / m)), c[1] + c[2] * sin(lerp(a0, a1, j / m)), 0) for j in range(m + 1)]
        if i == 2:                               # over the top: from the sprocket to the idler, hanging between the rollers
            a, b = legs[2]
            stops = [a] + [V(z, .905 + .085 + pin, 0) for z in (-1.95, -.65, .65, 1.95)] + [b]
            for u, w in zip(stops, stops[1:]):
                sag = .052 * ((w - u).length / 1.3) ** 2
                pts += [u.lerp(w, j / 8) - V(0, sag * 4 * (j / 8) * (1 - j / 8), 0) for j in range(1, 8)] + ([w] if w is not b else [])
        elif i == 0:
            a, b = legs[0]
            pts += [a.lerp(b, j / 20) for j in range(1, 20)]
    out = [pts[0]]
    for q in pts[1:]:
        if (q - out[-1]).length > 1e-4:
            out.append(q)
    return out + [out[0]]


line = track_line()
long = sum((b - a).length for a, b in zip(line, line[1:]))
LINKS = round(long / .180)
pins, i, gone = [], 0, 0.0
for k in range(LINKS):
    want = long * k / LINKS
    while gone + (line[i + 1] - line[i]).length < want:
        gone += (line[i + 1] - line[i]).length
        i += 1
    pins.append(line[i].lerp(line[i + 1], (want - gone) / (line[i + 1] - line[i]).length))
track = r.part("tank_tracks", *HULL, smooth_angle=30)


def bit(m, w, d, low, up, mat, tone, taper=1.0, x=0.0, bottom=True):
    """A small block with its edges left as they are: half of these are never seen from nearer than a metre."""
    a, b = w / 2, d / 2
    pts = [(x + sx * a, sz * b, low) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x + sx * a * (taper if w > .1 else 1), sz * b * taper, up) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    c = V(x, 0, (low + up) / 2)
    pts = [V(q) for q in pts]
    fixed = []
    for f in faces + ([(0, 1, 2, 3)] if bottom else []):
        nn = normal_of([pts[j] for j in f])
        fixed.append(f if nn.dot(sum((pts[j] for j in f), Vector()) / 4 - c) < 0 else f[::-1])      # m mirrors: they were inside out, and had been given a second skin to show for it
    track.mesh([tuple(m @ q) for q in pts], fixed, mat, closed=False, colour=tone)


iron = worn(grey(.50), 5, .7, 1.2, 2, MUD, 0, .5)
pad = worn(grey(.46), 7, .75, 1.15, 5, MUD, 0, .4)
for s in (-1, 1):
    for k in range(LINKS):
        a, b = pins[k], pins[(k + 1) % LINKS]
        t = (b - a).normalized()
        nout = V(-t.y, t.x, 0)                   # away from the wheels
        mid = (a + b) / 2
        m = Matrix((V(1, 0, 0), V(0, t.y, t.x), V(0, nout.y, nout.x))).transposed().to_4x4()
        m.translation = V(s * RUNX, mid.y, mid.x)
        bit(m, .56, .138, -.022, .022, "bare_metal", iron)
        lies, roofed = mid.y < .06, mid.y > .93 and (s < 0 or not -1.1 < mid.x < 1.3)
        if not lies and not roofed:              # nobody sees what lies on the floor or is behind the skirts
            for x in (-.142, .142):
                bit(m, .25, .118, .018, .043, "tyre", pad, .90, x)
        for x in () if roofed and s < 0 else (s * .300,) if lies or roofed else (-.300, .300):
            bit(m, .038, .164, -.027, .029, "bare_metal", iron, 1, x)
        if not lies and not roofed:
            bit(m, .075, .066, -.105, -.022, "bare_metal", iron, 1, 0, True)

# -- the turret -------------------------------------------------------------------------------------------------------------------------
tur = r.part("tank_turret", *TURRET, smooth_angle=30, lm=1.4)
RF = 2.42                                        # its roof
LOWR = [(.40, 1.50), (1.10, .80), (1.25, .20), (1.22, -1.00), (1.05, -1.95)]
WIDE = [(.44, 1.80), (1.30, .95), (1.47, .20), (1.42, -1.10), (1.20, -2.15)]
TOPS = [(.42, 1.08), (.98, .50), (1.12, .10), (1.10, -1.10), (1.00, -2.08)]
YS = (1.64, 1.93, RF)
both = lambda half: [(x, z) for x, z in half] + [(-x, z) for x, z in half[::-1]]
loops = [[V(x, y, z) for x, z in both(half)] for half, y in zip((LOWR, WIDE, TOPS), YS)]
n = len(loops[0])
tone_t = high(1, 2)
for lo, hi in zip(loops, loops[1:]):
    for i in range(n):
        q = [lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]]
        c = sum(q, Vector()) / 4
        nn = normal_of(q)
        q = q if nn.dot(V(c.x, c.y - 1.95, c.z)) > 0 else q[::-1]
        b = bmesh.new()
        b.faces.new([b.verts.new(w) for w in q])
        tur._take(b, "armour", Matrix(), colour=tone_t)
b = bmesh.new()                                  # its underside
f = b.faces.new([b.verts.new(w) for w in loops[0]])
f.normal_update()
if f.normal.y > 0:
    f.normal_flip()
tur._take(b, "armour", Matrix(), colour=high(.7))
HX, HZ, HR = .46, -.42, .315                     # the commander's hatch
um = about((0, RF, 0), UP)
flat = lambda x, z: tuple((um.inverted() @ V(x, RF, z)).xy)
ring_plate(tur, [flat(x, z) for x, z in both(TOPS)], [flat(HX + HR * cos(TAU * i / 32), HZ + HR * sin(TAU * i / 32)) for i in range(32)], um, .05, "armour", .008, colour=tone_t)
# Blocks bolted to the faces: these are what one sees of it.
for s in (1, -1):
    S = lambda q: V(q[0] * s, q[1], q[2])
    lo, mi, hi = ([V(x, y, z) for x, z in half] for half, y in zip((LOWR, WIDE, TOPS), YS))
    for i, (nu, thick, heads) in enumerate(((2, .075, 2), (1, .06, 4), (2, .045, 2), (2, .030, 0))):
        for k, q in enumerate(spread(mi[i], mi[i + 1], hi[i + 1], hi[i], nu, 1)):
            block(tur, [S(w) for w in q], thick, high(1, i + k + s), heads=heads, bevel=.014)
        if i < 3:
            for k, q in enumerate(spread(lo[i], lo[i + 1], mi[i + 1], mi[i], 1, 1)):
                block(tur, [S(w) for w in q], thick * .7, high(.92, i + k), bevel=.010)
    weld(tur, [S((x, RF + .001, z)) for x, z in TOPS], .009, colour=high(1.1), step=.08)
# Roof: a lid over the breech, a vent, a mast for the wind, and the sight that turns by itself.
tur.box((.50, .035, .52), (-.02, RF + .014, .62), "armour", bevel=.010, colour=high(1.02, 7))
for x in (-.21, .17):
    for z in (.41, .83):
        bolt(tur, (x, RF + .032, z), UP, .015)
tur.lathe([(.15, 0), (.15, .04), (.135, .06), (.09, .085), (0, .095)], (-.02, RF, -1.38), "armour", 24, caps=False, colour=high(1.05))
tur.tube([(-.72, RF, -1.75), (-.72, RF + .34, -1.75)], [.022, .014], "armour", seg=8, colour=high(1.05))
tur.lathe([(.034, 0), (.034, .05), (.020, .06), (0, .06)], (-.72, RF + .34, -1.75), "moulded", 14, caps=False, colour=INK)
SX, SZ = -.62, .18
tur.lathe([(.17, 0), (.17, .05), (.15, .065), (.15, .12)], (SX, RF, SZ), "armour", 24, caps=False, colour=high(1.05))
tur.lathe([(.135, .12), (.145, .13), (.145, .40), (.125, .425), (0, .430)], (SX, RF, SZ), "armour", 24, caps=False, colour=high(1.0, 4))
tur.box((.17, .19, .06), (SX, RF + .27, SZ + .125), "armour", bevel=.012, colour=high(.95))
tur.box((.125, .135, .012), (SX, RF + .275, SZ + .153), "moulded", bevel=.003, colour="#123029")
tur.box((.20, .014, .10), (SX, RF + .372, SZ + .150), "armour", bevel=.004, colour=high(1.05))
# The gunner's sight sits in a box in the left cheek, with two little doors.
tur.box((.36, .22, .46), (-.80, RF + .02, .72), "armour", (9, 0, 0), bevel=.018, colour=high(1, 8))
gm = place((-.80, RF + .02, .72), (9, 0, 0))
tur.box((.24, .125, .01), tuple(gm @ V(0, .015, .2295)), "moulded", turn_of(gm), bevel=.002, colour="#123029")
for s in (-1, 1):
    tur.box((.012, .15, .115), tuple(gm @ V(s * .150, .015, .285)), "armour", (9, s * 18, 0), bevel=.004, colour=high(1.05))
tur.box((.34, .014, .10), tuple(gm @ V(0, .112, .265)), "armour", turn_of(gm), bevel=.004, colour=high(1.05))
# Pots for smoke, four a side, on a bracket; empty ones, with lids of rubber.
for s in (-1, 1):
    base = V(s * 1.33, 2.17, .28)
    tur.box((.10, .30, .56), tuple(base + V(s * -.0, -.02, 0)), "armour", (0, 0, s * -26), bevel=.012, colour=high(1, 3))
    for i in range(4):
        d = V(s * (.48 + .14 * i), .42, .88 - .20 * i).normalized()
        o = base + V(s * .075, .075 - .10 * (i % 2), .19 - i * .125)
        tur.lathe([(.040, -.05), (.040, .14), (.044, .145), (.044, .17), (.037, .172), (.034, .160), (0, .156)], tuple(o), "armour", 14, stand(d), caps=False, colour=high(.95, i))
        tur.lathe([(.049, .02), (.049, .045)], tuple(o), "armour", 14, stand(d), colour=high(1.1))
# Bars to hold on to.
for s in (-1, 1):
    for z0, z1 in ((-.15, -.60), (-.75, -1.2)):
        a = V(s * 1.28, 2.31, z0)
        c = V(s * 1.28, 2.31, z1)
        o = V(s * .085, .035, 0)
        k = V(s * -.06, -.03, 0)
        tur.tube([a + k, a + o * .8, a + o + V(0, 0, -.03), c + o + V(0, 0, .03), c + o * .8, c + k], .013, "armour", seg=8, colour=high(1.1))
# A basket round the back, with what does not fit inside.
BY0, BY1, BZ = 1.86, 2.32, -2.72
for y in (BY0, (BY0 + BY1) / 2, BY1):
    tur.tube([(1.16, y, -1.72), (1.34, y, -1.92), (1.24, y, BZ + .10), (1.12, y, BZ), (-1.12, y, BZ), (-1.24, y, BZ + .10), (-1.34, y, -1.92), (-1.16, y, -1.72)], .016, "armour", seg=8, colour=high(1.08))
for x, z in ((1.31, -2.1), (1.27, -2.42), (1.10, BZ), (.55, BZ), (0, BZ), (-.55, BZ), (-1.10, BZ), (-1.27, -2.42), (-1.31, -2.1)):
    tur.tube([(x, BY0, z), (x, BY1, z)], .012, "armour", seg=6, colour=high(1.08))
for z in (-2.28, -2.46, -2.62):
    tur.box((2.40, .012, .09), (0, BY0 + .004, z), "armour", bevel=.002, colour=high(.95))
for x in (-.9, 0, .9):
    tur.box((.035, .012, .66), (x, BY0 - .010, -2.42), "armour", bevel=.002, colour=high(.95))
rub_edges(tur, "armour")
# Stowage: three rolls of cloth in straps, a crate, a bag, a bundle of net.
stow = r.part("tank_stowage", *TURRET, smooth_angle=45)


def roll_(a, b, rad, tone, straps=2, seed=0.0):
    a, b = V(a), V(b)
    d = (b - a).normalized()
    m = about(a, d)
    m2 = 8
    rows = []
    for i in range(m2 + 1):
        k = i / m2
        near = min(abs(k - (j + .5) / straps) for j in range(straps)) if straps else 1
        sq = 1 - .13 * math.exp(-(near / .035) ** 2)
        rows.append([tuple(m @ V(rad * sq * (1 + .07 * n3((cos(t) * 2, sin(t) * 2, k * 5), 1, seed)) * cos(t), rad * sq * .94 * (1 + .07 * n3((sin(t) * 2, k * 6, cos(t)), 1, seed)) * sin(t), (b - a).length * k)) for t in [TAU * j / 12 for j in range(12)]])
    stow.loft([[tuple(a - d * .004 + (V(q) - a) * .55) for q in rows[0]]] + rows + [[tuple(b + d * .004 + (V(q) - b) * .55) for q in rows[-1]]], "wool", colour=tone)
    for end, o in ((a, -1), (b, 1)):             # the end of a roll shows its turns
        em = about(end + d * o * .010, d * o)
        stow.tube([em @ V(rad * (.12 + .060 * t) * cos(t * 1.0), rad * .94 * (.12 + .060 * t) * sin(t), 0) for t in [j * .75 for j in range(18)]], .006, "wool", seg=4, colour=times(tone, .72), _smooth=True)
    for j in range(straps):
        c = a.lerp(b, (j + .5) / straps)
        sm = about(c, d)
        stow.sweep([(-.0, -.016), (.006, -.016), (.006, .016), (0, .016)], [sm @ V(rad * .90 * cos(t), rad * .85 * sin(t), 0) for t in [TAU * i / 20 for i in range(20)]], "hide", closed=True, colour="#3a3226")
        stow.box((.045, .018, .040), tuple(sm @ V(0, rad * .87, 0)), "bare_metal", turn_of(sm), bevel=.004)


roll_((-.98, BY0 + .15, -2.42), (.10, BY0 + .15, -2.40), .135, times("#7d7a5c", 1.5), 3, 1)
roll_((-.90, BY0 + .385, -2.45), (-.05, BY0 + .375, -2.42), .105, times("#5a5f63", 1.4), 2, 2)
roll_((.92, BY0 + .10, -2.60), (.24, BY0 + .10, -2.61), .085, times(ORANGE, 1.0), 2, 3)
# A box of wood with rope handles, and a jar of petrol in the corner.
stow.box((.50, .30, .30), (.52, BY0 + .165, -2.36), "enamel", (0, 4, 0), bevel=.008, colour=worn("#8a6a42", 4, .8, 1.1, 1))
for y in (.08, .24):
    for z in (-.156, .156):
        q = place((.52, BY0, -2.36), (0, 4, 0)) @ V(0, y, z)
        stow.box((.515, .045, .014), tuple(q), "enamel", (0, 4, 0), bevel=.003, colour=worn("#6f5232", 4, .8, 1.1, y))


def jerry(p, m, tone, cap=True):
    """Twenty litres, in the can that everybody has copied: pressed sides, three handles, a spout with a clip. m: the middle of its bottom."""
    q = lambda x, y, z: tuple(m @ V(x, y, z))
    side = [(-.165, .012), (-.150, 0), (.150, 0), (.165, .012), (.172, .10), (.172, .33), (.160, .385), (.085, .440), (-.150, .440), (-.172, .415), (-.172, .10)]
    p.loft([[q(x * k + (1 - k) * 0, lerp(.22, y, k), z) for x, y in side] for z, k in ((-.080, .93), (-.068, 1), (.068, 1), (.080, .93))], "enamel", soft=False, colour=tone)
    for s in (-1, 1):                            # the cross that keeps it from bulging
        for a, b in (((-.105, .075), (.105, .355)), ((.105, .075), (-.105, .355))):
            p.tube([q(a[0], a[1], s * .079), q((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, s * .083), q(b[0], b[1], s * .079)], .009, "enamel", seg=6, colour=tone)
    for z in (-.045, 0, .045):
        p.tube([q(-.135, .435, z), q(-.125, .478, z), q(-.020, .478, z), q(-.005, .435, z)], .0085, "enamel", seg=6, colour=tone)
    if cap:
        o = (m.to_3x3() @ V(.55, .83, 0)).normalized()
        p.lathe([(.030, -.02), (.030, .022), (.036, .024), (.036, .040), (.030, .046), (0, .046)], q(.118, .418, 0), "enamel", 14, stand(o), caps=False, colour=tone)
        p.tube([q(.075, .445, .024), q(.10, .475, .030), q(.150, .450, .030), q(.165, .415, .024)], .005, "bare_metal", seg=5)


jerry(stow, place((1.02, BY0 + .012, -2.30), (0, 82, 0)), worn("#5b6352", 4, .75, 1.1, 5))
# Two aerials that bend, with a ribbon and a small light on one.
for x, z, tall_, lean_ in ((-.86, -1.95, 2.05, -.16), (.86, -1.98, 1.7, .10)):
    stow.lathe([(.045, 0), (.045, .03), (.030, .05), (.022, .16), (.012, .19), (0, .19)], (x, RF, z), "moulded", 14, caps=False, colour=INK)
    stow.tube([(x + lean_ * (k / 9) ** 2, RF + .18 + tall_ * k / 9 * .8, z - .22 * (k / 9) ** 2) for k in range(10)], [.006 - .0004 * k for k in range(10)], "moulded", seg=5, colour=BLACKISH, _smooth=True)
stow.ball(.02, (-.86 - .16, RF + .18 + 2.05 * .8, -1.95 - .22), "moulded", colour=ORANGE)

# -- the gun ------------------------------------------------------------------------------------------------------------------------------------
gun = r.part("tank_gun", *TURRET, smooth_angle=34, lm=1.3)
GM = place((0, 1.985, 1.50), (-2.2, 0, 0))
gq = lambda x, y, z: tuple(GM @ V(x, y, z))
ge = turn_of(GM)
fwd = GM.to_3x3() @ V(0, 0, 1)
tube_ = lambda prof, seg=20, mat="armour", tone=high(1, 6): gun.lathe([(rr, d) for d, rr in prof], gq(0, 0, 0), mat, seg, stand(fwd), caps=False, colour=tone)
sec = lambda w, h, z, c: [gq(x, y, z) for x, y in ((-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c))]
gun.loft([sec(.42, .30, -.10, .05), sec(.42, .30, .16, .05), sec(.38, .27, .36, .06), sec(.25, .215, .52, .07), sec(.22, .20, .53, .07)], "armour", soft=False, colour=high(1, 6))
for x in (-.34, .34):
    for y in (-.21, .21):
        bolt(gun, gq(x * 1.03, y * 1.02, .245), GM.to_3x3() @ V(0, 0, 1), .018)
tube_([(.50, .195), (.60, .195), (.62, .185), (.64, .150)])
tube_([(.62, .142), (1.30, .138), (1.31, .128), (1.33, .128), (1.34, .138), (1.93, .134), (1.96, .110)])
for d in (.80, 1.12, 1.52, 1.78):                # straps round the sleeve
    tube_([(d - .022, .140), (d - .022, .148), (d + .022, .148), (d + .022, .140)], tone=high(1.12))
    gun.box((.05, .025, .040), gq(0, .152, d), "armour", ge, bevel=.004, colour=high(1.12))
tube_([(1.94, .110), (1.98, .160), (2.04, .180), (2.56, .180), (2.66, .150), (2.70, .108)])
tube_([(2.68, .116), (3.55, .108), (3.56, .098), (3.58, .098), (3.59, .108), (4.28, .102), (4.30, .092)])
for d in (2.90, 3.30, 3.82, 4.10):
    tube_([(d - .020, .108), (d - .020, .119), (d + .020, .119), (d + .020, .108)], tone=high(1.12))
tube_([(4.28, .088), (4.40, .088), (4.40, .108), (4.42, .114), (4.55, .114), (4.57, .108), (4.57, .068), (4.56, .062), (4.20, .060)], mat="armour", tone=lambda q: times(high(1.05)(q), .72))
gun.lathe([(.0605, 0), (0, 0)], gq(0, 0, 4.22), "moulded", 28, stand(fwd), caps=False, colour="#050505")
gun.box((.055, .045, .10), gq(0, .128, 4.46), "armour", ge, bevel=.006, colour=high(1.05))
rub_edges(gun, "armour")
MUZZLE = UM @ GM @ V(0, 0, 4.62)
FWD = (UM.to_3x3() @ fwd).normalized()

# Lights wound round it, for no reason that a manual would give.
sleeve = lambda d: next(lerp(a[1], b[1], (d - a[0]) / (b[0] - a[0])) for a, b in zip(SLV, SLV[1:]) if a[0] <= d <= b[0])
SLV = [(0, .152), (.62, .152), (1.90, .150), (2.02, .186), (2.56, .186), (2.72, .124), (4.6, .120)]
fairy = r.part("fairy_lights", *TURRET, smooth_angle=60, lamp=dict(bulb="sodium", light=dict(at=list(gq(0, .5, 2.4)), colour="#ffa552", power=1.1, reach=5), tough=True))
wind = []
TURNS = 10.0
for i in range(121):
    k = i / 120
    d = .72 + 3.42 * k + .03 * n3((k * 14, 0, 0), 1)
    a = TAU * TURNS * k + .4
    wind.append((GM @ V((sleeve(d) + .005) * cos(a), (sleeve(d) + .005) * sin(a) - .010 * max(0, -sin(a)), d), GM.to_3x3() @ V(cos(a), sin(a), 0)))
fairy.tube([q for i, (q, _) in enumerate(wind) if i % 3 != 1], .0042, "moulded", seg=3, colour="#1b2a22", _smooth=True)
for i in range(2, 119, 3):
    q, o = wind[i]
    fairy.lathe([(.0075, -.002), (.0075, .012)], tuple(q), "moulded", 5, stand(o), caps=False, colour="#1b2a22")
    fairy.lathe([(.0085, .011), (.0125, .022), (.010, .034), (0, .040)], tuple(q), "sodium", 6, stand(o), caps=False)
drop = through([wind[0][0], V(-.18, 2.30, 1.65), V(-.34, RF + .02, 1.0), V(-.36, RF + .012, .3), V(-.10, RF + .012, -.2), V(.06, RF + .03, -.42)], 0, 5)[0]
fairy.tube(drop, .0045, "moulded", seg=5, colour="#1b2a22")

# -- the commander's place --------------------------------------------------------------------------------------------------------------------------
cup = r.part("tank_cupola", *TURRET, smooth_angle=36)
cup.lathe([(HR - .005, -.055), (HR - .005, .058), (HR + .010, .068), (HR + .075, .068), (HR + .10, .050), (HR + .155, -.004)], (HX, RF, HZ), "armour", 40, caps=False, colour=high(1.02, 5))
for i in range(8):
    a = 360 / 8 * i + 22
    d = V(sin(math.radians(a)), 0, cos(math.radians(a)))
    if d.z < -.80:
        continue                                 # the lid is hinged there
    look_through(cup, place(tuple(V(HX, RF + .034, HZ) + d * (HR + .150)), (0, a, 0)), .165, deep=.10, tall=.088)
cup.lathe([(HR - .005, -.0545), (HR - .018, -.050), (HR - .021, -.030), (HR - .018, -.010), (HR - .005, -.004)], (HX, RF, HZ), "tyre", 40, caps=False, colour=grey(.4))
# Down inside. Cream, as they all are, because it is dark in there.
lit = worn("#c9c5b2", 3, .82, 1.06, 4)
IX0, IX1, IZ0, IZ1, IY0, IY1 = -.10, 1.00, -1.02, .34, YS[0] + .018, RF - .052      # its floor is just over the turret's own underside
mid_ = V((IX0 + IX1) / 2, 1.95, (IZ0 + IZ1) / 2)
C = [V(x, 0, z) for x, z in ((IX0, IZ0), (IX1, IZ0), (IX1 + .06, -.30), (IX1 - .04, IZ1), (IX0, IZ1))]
up_ = lambda q, y: V(q.x, y, q.z)
inward(cup, [[up_(a, IY0), up_(b, IY0), up_(b, IY1), up_(a, IY1)] for a, b in zip(C, C[1:] + C[:1])], "enamel", mid_, colour=lit)
inward(cup, [[up_(q, IY0) for q in C]], "bare_metal", mid_, colour=grey(.45))
for a, b in zip(C, C[1:] + C[:1]):                # ribs, and the bolts that the outside hangs on
    m = (a + b) / 2
    nn = (mid_ - up_(m, 1.95)).normalized()
    nn.y = 0
    for k in (.5,):
        q = a.lerp(b, k)
        cup.box((.05, IY1 - IY0, .03), tuple(up_(q, (IY0 + IY1) / 2) + nn * .013), "enamel", (0, yaw_of(nn), 0), bevel=.006, colour=lit)
nose = lambda x, y, z=IZ1: (x, y, z)
cup.box((.30, .42, .50), (.10, 1.86, .10), "enamel", bevel=.03, segments=2, colour=worn("#7f8a80", 3, .8, 1.1, 6))          # the guard beside the gun
cup.box((.012, .36, .42), (.256, 1.86, .10), "hide", bevel=.004, colour="#3a3f3c")
# Three small screens and a row of switches in front, a radio on the right, a wheel for turning it by hand.
for k, (x, y, w, h, c) in enumerate(((.44, 2.13, .26, .19, 2), (.74, 2.12, .24, .20, 6), (.60, 1.90, .28, .14, 5))):
    f = place((x, y, IZ1 - .050), (180 - 14, 0 + (x - .5) * 40, 180))
    f = about((x, y, IZ1 - .060), V((HX - x) * .7, .22, -1))
    cup.box((w + .05, h + .05, .07), tuple(f @ V(0, 0, -.035)), "moulded", turn_of(f), bevel=.010, colour="#2a302e")
    cup.card(w, h, tuple(f @ V(0, 0, .0035)), "screen_light", turn_of(f), uv_box=(SCREEN[c][0], SCREEN[c][1] + .20 * (c == 5), SCREEN[c][2], SCREEN[c][1] + (.42 if c != 6 else .30)))
    for j in range(4):
        cup.lathe([(.008, 0), (.008, .010), (.005, .012), (0, .012)], tuple(f @ V(-w / 2 + .03 + j * .05, -h / 2 - .014, 0)), "moulded", 10, stand(f.to_3x3() @ V(0, 0, 1)), caps=False, colour=(CREAM, ORANGE, CREAM, "#5f6b66")[j])
cup.box((.10, .24, .34), (IX1 - .03, 2.02, -.28), "enamel", bevel=.012, colour=worn("#5a655c", 3, .8, 1.1, 2))
for j in range(3):
    cup.lathe([(.026, 0), (.024, .022), (.010, .026), (0, .026)], (IX1 - .081, 2.09 - .0 * j, -.38 + j * .10), "moulded", 16, stand((-1, 0, 0)), caps=False, colour=BLACKISH)
    cup.box((.004, .016, .004), (IX1 - .108, 2.095, -.38 + j * .10), "phosphor", bevel=0)
cup.box((.012, .06, .26), (IX1 - .083, 1.975, -.28), "moulded", bevel=.003, colour="#161a19")
for j in range(6):
    cup.box((.006, .008, .24), (IX1 - .090, 1.955 + j * .008 * 1.0, -.28), "bare_metal", bevel=0, colour=grey(.35)) if j % 2 == 0 else None
cable(cup, [(IX1 - .08, 1.92, -.38), (IX1 - .14, 1.80, -.42), (IX1 - .10, 1.72, -.55), (IX1 - .06, 1.86, -.66)], .007)
cup.tube([V(IX1 - .10, 1.88, -.74) + V(0, .075 * cos(a), .075 * sin(a)) for a in [TAU * j / 20 for j in range(21)]], .009, "enamel", seg=7, _smooth=True, colour=INK)
cup.lathe([(.03, -.06), (.03, .01), (0, .014)], (IX1 - .10, 1.88, -.74), "bare_metal", 12, stand((-1, 0, 0)), caps=False)
for a in (0, 120, 240):
    cup.tube([(IX1 - .10, 1.88, -.74), (IX1 - .10, 1.88 + .072 * cos(math.radians(a)), -.74 + .072 * sin(math.radians(a)))], .007, "enamel", seg=6, colour=INK)
# A strip of light, a seat with a back that somebody has mended with tape, a flask in a clip.
cup.box((.020, .030, .46), (IX0 + .012, 2.29, -.50), "moulded", bevel=.004, colour=INK)
cup.box((.010, .016, .42), (IX0 + .026, 2.288, -.50), "phosphor", bevel=.003)
cup.box((.40, .08, .38), (HX, 1.78, HZ - .02), "hide", bevel=.030, segments=3, colour="#7d5a3a")
cup.box((.38, .34, .07), (HX, 2.02, HZ - .27), "hide", (-9, 0, 0), bevel=.030, segments=3, colour="#7d5a3a")
cup.box((.13, .055, .078), (HX - .09, 1.98, HZ - .263), "moulded", (-9, 0, 12), bevel=.012, colour="#4a5551")
cup.tube([(HX, IY0, HZ), (HX, 1.75, HZ)], .045, "bare_metal", seg=14, colour=grey(.6))
cup.lathe([(.12, 0), (.12, .015), (.05, .03)], (HX, IY0, HZ), "bare_metal", 18, caps=False, colour=grey(.6))
cup.lathe([(.036, 0), (.038, .01), (.038, .19), (.030, .205), (.030, .215)], (.85, IY0 + .002, .24), "enamel", 18, caps=True, colour=ORANGE)
cup.lathe([(.033, .215), (.033, .262), (.027, .270), (0, .270)], (.85, IY0 + .002, .24), "moulded", 18, caps=False, colour=CREAM)
sticker(cup, 0, about((IX0 + .001, 2.06, -.62), (1, 0, 0)), .20, 7)
sticker(cup, 6, about((IX0 + .001, 1.86, -.78), (1, 0, 0)), .15, -6)
rub_edges(cup, "armour")

lid_at = V(HX, RF + .075, HZ - HR - .10)
lid_ = r.part("tank_hatch", *on(UM, tuple(lid_at), (0, 0, 0)), smooth_angle=40, turned=True, loose=True,
              hinge=dict(open=104, axis="x", seconds=1.3, text="Hatch", sound="creak_0", shuts="Bunker/steel_shut"), touch=dict(sounds=["metal_1"], volume=.35))
HL = Matrix.Rotation(math.radians(-104), 4, "X")   # it rests open: opened further it would be shut
hq_ = lambda x, y, z: tuple(HL @ V(x, y, z))
he = turn_of(HL)
lid_.lathe([(0, -.004), (HR + .02, -.004), (HR + .055, .012), (HR + .055, .034), (HR + .03, .052), (HR * .55, .066), (0, .070)], hq_(0, 0, HR + .10), "armour", 36, he, caps=False, colour=high(1.02, 9))
lid_.lathe([(HR - .02, -.004), (HR - .035, -.034), (HR - .09, -.044), (0, -.044)][::-1], hq_(0, 0, HR + .10), "hide", 36, he, caps=False, colour="#4b524d")
lid_.box((.30, .040, .13), hq_(0, .020, .03), "armour", he, bevel=.010, colour=high(1.05))
lid_.tube([hq_(-.13, 0, 0), hq_(.13, 0, 0)], .026, "bare_metal", seg=12, colour=grey(.7))
lid_.tube([hq_(-.075, -.045, HR + .14), hq_(-.075, -.085, HR + .15), hq_(.075, -.085, HR + .15), hq_(.075, -.045, HR + .14)], .011, "bare_metal", seg=8)
lid_.tube([hq_(-.09, .062, HR + .20), hq_(-.09, .10, HR + .20), hq_(.09, .10, HR + .20), hq_(.09, .062, HR + .20)], .011, "armour", seg=8, colour=high(1.1))
for s in (-1, 1):                                # what it is hinged on
    cup.box((.05, .085, .09), (HX + s * .165, RF + .055, lid_at.z), "armour", bevel=.010, colour=high(1.05))
# The other hatch is shut, and somebody has put a pot plant on it.
OX, OZ = -.52, -.62
cup.lathe([(.40, -.004), (.40, .022), (.375, .030), (.335, .030), (.335, .040), (.31, .058), (.16, .070), (0, .072)], (OX, RF, OZ), "armour", 36, caps=False, colour=high(1.0, 3))
cup.box((.24, .045, .12), (OX, RF + .045, OZ - .35), "armour", bevel=.010, colour=high(1.05))
cup.tube([(OX - .10, RF + .062, OZ + .19), (OX - .10, RF + .10, OZ + .19), (OX + .10, RF + .10, OZ + .19), (OX + .10, RF + .062, OZ + .19)], .011, "armour", seg=8, colour=high(1.1))

# -- what the commander can do ------------------------------------------------------------------------------------------------------------------------
CTRL = V(HX + .02, RF, HZ + HR + .36)
ctl = r.part("tank_controls", *on(UM, tuple(CTRL)), smooth_angle=40)
ctl.box((.44, .030, .18), (0, .012, 0), "enamel", bevel=.008, colour=worn(INK, 4, .8, 1.2))
ctl.loft([[(x * w, y, z * w + dz) for x, z in ((-1, -.55), (1, -.55), (1, .55), (-1, .55))] for y, w, dz in ((.02, .05, .01), (.15, .032, 0), (.16, .034, 0))], "enamel", soft=False, colour=worn(INK, 4, .8, 1.2))
ctl.box((.15, .055, .085), (0, .18, -.005), "enamel", (-16, 0, 0), bevel=.012, colour=worn("#4b554f", 4, .8, 1.2))
for s in (-1, 1):
    ctl.tube([(s * .07, .18, 0), (s * .115, .185, -.004)], .013, "bare_metal", seg=8)
    ctl.tube([(s * .120, .130, .020), (s * .122, .185, -.004), (s * .118, .235, -.030)], [.019, .020, .017], "moulded", seg=12, colour=BLACKISH, ends="round")
    ctl.lathe([(.009, 0), (.009, .010), (.006, .013), (0, .013)], (s * .118, .250, -.036), "moulded", 10, stand((0, .8, -.6)), caps=False, colour=ORANGE)
fire = on(UM, tuple(CTRL + V(0, .19, -.02)))
r.spot("jam", *fire, name="tank_fire", text="Fire", size=[.34, .22, .16], voice_at=[round(v, 3) for v in (UM @ Matrix.Translation(CTRL + V(0, .19, -.02))).inverted() @ MUZZLE],
       voices=8, volume=.9, reach=26, sounds=["Bunker/gun_0", "firework_burst_1", "pop", "firework_crackle_0", "thud_1", "chime_5"],
       tempo=120, beats=4, rounds=1,
       tune=[[0, 0, 1.0], [0, 4, 1.0], [.02, 1, .95]] + [[round(.06 + .07 * i, 2), 2, .9 if i % 2 else .88] for i in range(12)] + [[.5, 3, .9], [1.0, 3, .87], [1.4, 5, .5]])
horn = r.part("tank_horn", *on(UM, (.30, RF, .55), (0, -4, 0)), smooth_angle=50, toggle=dict(everyone=True, text="Horn", sound="horn"), touch=dict(sounds=["metal_2"], volume=.4))
horn.box((.20, .022, .10), (0, .010, -.03), "armour", bevel=.005, colour=high(1.05))
for x, long_ in ((-.05, .34), (.05, .26)):
    horn.tube([(x, .012, -.05), (x, .058, -.05)], .010, "bare_metal", seg=8)
    horn.lathe([(.022, -.10), (.030, -.095), (.030, -.05), (.016, -.045), (.016, .06), (.022, long_ * .55), (.036, long_ * .82), (.062, long_), (.066, long_ + .004), (.060, long_ + .002), (.034, long_ * .82), (.012, long_ * .5)], (x, .072, 0), "enamel", 22, stand((0, .02, 1)), caps=False, colour=worn(ORANGE, 8, .8, 1.1, x))
cable(horn, [(-.05, .072, -.10), (-.03, .03, -.15), (.03, .02, -.20), (.10, .012, -.24)], .006)
cloud_ = r.part("muzzle_smoke", tuple(MUZZLE + FWD * .10), (0, 0, 0), bits=dict(of="smoke", size=[.3, .3, .3], rate=14))
cloud_.lathe([(.004, 0), (.004, .002), (0, .002)], (0, -.02, 0), "moulded", 5, colour=BLACKISH)
smoke = r.part("smoke_switch", *on(UM, tuple(CTRL + V(-.18, .026, -.01))), smooth_angle=40, toggle=dict(shows=["muzzle_smoke"], everyone=True, text="Smoke", sound="hiss"))
smoke.box((.055, .030, .080), (0, .012, 0), "enamel", bevel=.006, colour=ORANGE)
smoke.tube([(0, .022, 0), (0, .085, -.020)], .008, "bare_metal", seg=8)
smoke.ball(.016, (0, .092, -.022), "moulded", colour=BLACKISH)
r.spot("seat", *on(UM, (HX, 1.92, HZ)), name="commander_seat", text="Sit", size=[.42, .5, .40])

# -- the driver's ---------------------------------------------------------------------------------------------------------------------------------------
drv = r.part("tank_driver", *HULL, smooth_angle=40)
X0, X1, Z0, Z1 = -1.08, -.10, 1.12, 3.02
sl = lambda x, z: GL(x, z) - V(0, .056, .02)
mid_ = V(DX, 1.0, 2.0)
for x in (X0, X1):
    inward(drv, [[(x, .56, Z0), (x, .56, Z1), tuple(sl(x, Z1)), tuple(sl(x, 2.50)), (x, DK - .046, 2.46), (x, DK - .046, Z0)]], "enamel", mid_, colour=lit)
inward(drv, [[(X0, .56, Z0), (X1, .56, Z0), (X1, DK - .046, Z0), (X0, DK - .046, Z0)], [(X0, .56, Z1), (X1, .56, Z1), tuple(sl(X1, Z1)), tuple(sl(X0, Z1))], [tuple(sl(X0, Z1)), tuple(sl(X1, Z1)), tuple(sl(X1, 2.50)), tuple(sl(X0, 2.50))]], "enamel", mid_, colour=lit)
inward(drv, [[(X0, .56, Z0), (X1, .56, Z0), (X1, .56, Z1), (X0, .56, Z1)]], "bare_metal", mid_, colour=grey(.45))
drv.box((.46, .11, .48), (DX, .78, 1.82), "hide", (-7, 0, 0), bevel=.04, segments=3, colour="#7d5a3a")
drv.box((.44, .62, .11), (DX, 1.06, 1.50), "hide", (-20, 0, 0), bevel=.04, segments=3, colour="#7d5a3a")
for x in (-.12, .12):
    drv.tube([(DX + x, .56, 1.95), (DX + x, .73, 1.85)], .016, "bare_metal", seg=8)
    drv.tube([(DX + x, .56, 1.65), (DX + x, .73, 1.68)], .016, "bare_metal", seg=8)
drv.tube([(DX, .60, 2.92), (DX, .98, 2.50)], .024, "bare_metal", seg=10, colour=grey(.6))           # what he steers with
drv.tube([(DX - .20, 1.10, 2.40), (DX - .21, 1.02, 2.44), (DX - .13, .97, 2.48), (DX + .13, .97, 2.48), (DX + .21, 1.02, 2.44), (DX + .20, 1.10, 2.40)], .016, "moulded", seg=10, colour=BLACKISH, ends="round")
drv.box((.13, .07, .06), (DX, .985, 2.475), "enamel", (-35, 0, 0), bevel=.010, colour=ORANGE)
for x in (-.13, .13):
    drv.box((.10, .15, .018), (DX + x, .66, 2.80), "bare_metal", (-40, 0, 0), bevel=.006, colour=grey(.6))
    drv.tube([(DX + x, .58, 2.88), (DX + x, .66, 2.80)], .012, "bare_metal", seg=6)
f = about((DX + .335, 1.10, 2.62), V(-.45, .30, -1))
drv.box((.24, .30, .07), tuple(f @ V(0, 0, -.035)), "enamel", turn_of(f), bevel=.012, colour=worn("#3b4441", 4, .8, 1.1))
drv.card(.18, .13, tuple(f @ V(0, .065, .0035)), "screen_light", turn_of(f), uv_box=(SCREEN[3][0], .74, SCREEN[3][2], .985))
for j in range(6):
    q = f @ V(-.075 + .05 * (j % 4), -.045 - .055 * (j // 4), 0)
    drv.lathe([(.012, 0), (.011, .012), (.006, .015), (0, .015)], tuple(q), "moulded", 12, stand(f.to_3x3() @ V(0, 0, 1)), caps=False, colour=(CREAM, CREAM, ORANGE, "#62d6bd", CREAM, "#8d2f1c")[j])
f = about((X0 + .002, 1.10, 1.95), (1, 0, 0))
drv.box((.30, .22, .09), tuple(f @ V(0, 0, .045)), "enamel", turn_of(f), bevel=.012, colour=worn("#5a655c", 4, .8, 1.1))
for j in range(3):
    drv.lathe([(.035, 0), (.035, .008), (.030, .010), (0, .010)], tuple(f @ V(-.09 + j * .09, .04, .090)), "moulded", 18, stand((1, 0, 0)), caps=False, colour=CREAM)
    drv.box((.004, .024, .004), tuple(f @ V(-.09 + j * .09, .046, .1015)), "moulded", (30 * j - 30, 0, 0), bevel=0, colour="#8d2f1c")
for a, b in (((X0 + .03, 1.34, 1.2), (X0 + .03, 1.34, 2.45)), ((X0 + .03, 1.30, 1.2), (X0 + .03, 1.30, 2.45))):
    drv.tube([a, b], .012, "bare_metal", seg=7, colour=grey(.6))
drv.box((.40, .016, .022), (DX, DK - .066, 1.62), "phosphor", bevel=.003)
rub_edges(drv, "enamel")
r.spot("seat", *on(TM, (DX, .90, 1.82)), name="driver_seat", text="Drive", size=[.44, .6, .44])
# His hatch lifts and swings away to the side about a post.
px, pz = DX - .46, DZ - .20
dl = r.part("driver_hatch", *on(TM, (px, DK + .06, pz)), smooth_angle=40, turned=True, loose=True, hinge=dict(open=112, axis="y", seconds=1.2, text="Hatch", sound="creak_1", shuts="Bunker/steel_shut"), touch=dict(sounds=["metal_1"], volume=.35))
SW = Matrix.Rotation(math.radians(-112), 4, "Y")
dq = lambda x, y, z: SW @ V(x, y, z)
rows = [[tuple(dq(.46 + a, y, .20 + b)) for a, b in corners(.66 + w, .54 + w, .16 + w / 2, 5)] for w, y in ((-.12, -.006), (.050, -.006), (.075, .004), (.075, .030), (.050, .044), (-.20, .052))]
dl.loft(rows, "armour", soft=False, colour=high(1.02, 12))
dl.loft([[tuple(dq(.0 + a, y, b)) for a, b in ((-.055, -.055), (.30, -.045), (.30, .075), (-.055, .055))] for y in (.040, .078)], "armour", soft=False, colour=high(1.06))
dl.lathe([(.040, -.065), (.040, .085), (.030, .095), (0, .095)], (0, 0, 0), "bare_metal", 16, caps=False, colour=grey(.6))
dl.tube([dq(.36, .046, .30), dq(.36, .092, .30), dq(.56, .092, .30), dq(.56, .046, .30)], .011, "armour", seg=8, colour=high(1.1))
rub_edges(dl, "armour")

# -- lamps in front -------------------------------------------------------------------------------------------------------------------------------------------
names = []
for s in (1, -1):
    b = GL(s * 1.30, 3.18, 0) + V(0, .135, .0)
    words = dict(lamp=dict(bulb="sodium", also=["headlamp_2"], light=dict(at=[0, 0, .5], colour="#ffbe78", power=2.2, reach=7), tough=True)) if s > 0 else {}
    head = r.part("headlamp", *on(TM, tuple(b), (3, 0, 0)), smooth_angle=45, **words)
    head.lathe([(0, -.10), (.05, -.095), (.090, -.06), (.108, .0), (.112, .030), (.118, .034), (.118, .050), (.104, .056)], (0, 0, 0), "armour", 28, stand((0, 0, 1)), caps=False, colour=high(1, s))
    head.lathe([(.1045, .050), (.085, .060), (.045, .068), (0, .070)], (0, 0, 0), "sodium", 28, stand((0, 0, 1)), caps=False)
    for x in (-.055, 0, .055):                   # three bars over the glass
        w = math.sqrt(.108 ** 2 - x * x)
        head.box((.010, 2 * w, .010), (x, 0, .076), "armour", bevel=.002, colour=high(1.05))
    head.tube([(0, -.10, 0), (0, -.17, -.02)], .020, "armour", seg=8, colour=high(1.05))
# Stickers, where a proud person puts them: a rabbit, and one bowl for each evening that it did not start.
marks = next(p for p in r.parts if p.name == "tank_turret")
mi, hi = [V(x, YS[1], z) for x, z in WIDE], [V(x, YS[2], z) for x, z in TOPS]


def cheek(i, u, v, thick, s=1):
    """On the face of the block over side i of the turret: a frame that looks out of it."""
    q = [mi[i], mi[i + 1], hi[i + 1], hi[i]]
    q = [V(w.x * s, w.y, w.z) for w in q]
    n_ = normal_of(q)
    c = sum(q, Vector()) / 4
    n_ = n_ if n_.dot(V(c.x, 0, c.z)) > 0 else -n_
    return about(q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v) + n_ * thick, n_)


sticker(marks, 0, cheek(2, .26, .48, .045), .30, 4)
sticker(marks, 0, cheek(2, .26, .48, .045, -1), .30, -4)
for k in range(5):
    sticker(marks, 6, cheek(2, .61 + (k % 5) * .078, .62 - .02 * (k % 2), .045), .088, (k * 37) % 13 - 6)
    sticker(marks, 6, cheek(2, .61 + (k % 5) * .078, .62 - .02 * (k % 2), .045, -1), .088, (k * 29) % 13 - 6)
sticker(marks, 1, cheek(0, .30, .45, .075), .17, 9)

# -- on the engine -----------------------------------------------------------------------------------------------------------------------------------------------
CH = (1.22, ED, -2.72)
chair = r.part("folding_chair", *on(TM, CH, (0, 62, 0)), smooth_angle=45, seat=dict(at_local=[0, .47, .02], text="Sit"), touch=dict(sounds=["creak_0", "cloth_1"], volume=.3))
for s in (-1, 1):
    x = s * .25
    chair.tube([(x, .012, .22), (x, .42, -.17), (x * .98, .84, -.24)], .0125, "bare_metal", seg=8)
    chair.tube([(x * .90, .012, -.24), (x * .90, .44, .20)], .0125, "bare_metal", seg=8)
    chair.tube([(x * 1.0, .44, .20), (x * 1.02, .62, .20)], .011, "bare_metal", seg=8)
    chair.tube([(x * 1.02, .62, .24), (x * 1.02, .635, -.02), (x * .99, .63, -.20)], .015, "enamel", seg=8, colour=wood, ends="round")
    for z in (.22, -.24):
        chair.lathe([(.017, 0), (.017, .03), (.013, .034)], (x * (1 if z > 0 else .9), 0, z), "tyre", 10, colour=grey(.4))
    chair.lathe([(.018, 0), (.018, .012), (0, .014)], (x * .95 + s * .012, .222, .018), "bare_metal", 10, stand((s, 0, 0)), caps=False)
for z in (.22, -.24):
    chair.tube([(-.25 * (1 if z > 0 else .9), .03, z), (.25 * (1 if z > 0 else .9), .03, z)], .010, "bare_metal", seg=7)
cloth = worn(ORANGE, 3, .85, 1.1, 2)
chair.sheet(lambda u, v: V(lerp(-.235, .235, u), .445 - .045 * math.sin(math.pi * v) * (1 - .35 * (2 * u - 1) ** 2) - .004, lerp(-.175, .205, v)), 8, 8, "wool", thick=.008, uv_scale=(.5 / .8, .4 / .8), colour=cloth)
chair.sheet(lambda u, v: V(lerp(.243, -.243, u), lerp(.55, .83, v), lerp(-.200, -.232, v) - .035 * (1 - (2 * u - 1) ** 2) * math.sin(math.pi * (.2 + .6 * v))), 8, 5, "wool", thick=.008, uv_scale=(.5 / .8, .28 / .8), colour=cloth)

# Her mug, of tin, where she left it by the chair.
CM_ = V(1.60, ED + .2235, -1.80)                 # on the lowest of the boxes, in the turret's space
mug = r.part("deck_mug", *on(UM, CM_, (0, 25, 0)), smooth_angle=50, turned=True, loose=True, grab=dict(name="Mug", mass=.2, sounds=["mug_0"], volume=.35, lands="metal"))
tin = lambda q: tuple(v * (1 if q[1] > .0030 else .45) for v in glaze(CREAM, .80))        # worn through to the iron where it stands
with finely(mug):
    mug.lathe([(0, .0), (.0372, .0), (.0393, .0029), (.0394, .0034), (.0401, .0110), (.0404, .0800), (.0388, .0800), (.0386, .0110), (.0350, .0036), (0, .0032)], (0, 0, 0), "paint_gloss", 28, caps=False, colour=tin)
    mug.lathe([(.0418 + .0019 * cos(a), .0815 + .0019 * sin(a)) for a in [TAU * i / 5 for i in range(6)]], (0, 0, 0), "paint_gloss", 28, caps=False, colour="#14292a")        # the rim, rolled over a wire
    mug.lathe([(.0389, .0588), (0, .0582)], (0, 0, 0), "paint_gloss", 28, caps=False, colour="#2a170d")
    strap(mug, [(.0392, .0655, 0), (.0480, .0705, 0), (.0610, .0680, 0), (.0672, .0520, 0), (.0630, .0330, 0), (.0500, .0205, 0), (.0392, .0185, 0)], [.0165, .0125, .0110, .0105, .0105, .0115, .0150], [.0050, .0036, .0032, .0032, .0032, .0036, .0050], (0, 0, 1), "paint_gloss", glaze(CREAM, .80), 2, 6)

# Three steps from the engine up to the roof: boxes that something heavy came in.
TS = UM @ Matrix.Translation((1.76, 0, 0))
crate = r.part("deck_crates", TURRET[0], TURRET[1], solid=True, smooth_angle=32)
for k in range(3):
    z0, tall_, w = -1.98 + k * .30, .2225 * (k + 1), .50
    z1 = -1.08
    zc, d = z0 + .15, .29
    y = ED
    c = worn(("#8a6a42", "#6d7462", "#8a6a42")[k], 4, .75, 1.12, k)
    crate.box((w, tall_ - .004, d), (1.76, y + tall_ / 2, zc), "enamel", bevel=.008, colour=c)
    crate.box((w + .012, .022, d + .004), (1.76, y + tall_ - .010, zc), "enamel", bevel=.005, colour=worn("#5a4326", 5, .8, 1.2, k))
    for s in (-1, 1):
        crate.box((.06, tall_ - .03, .012), (1.76 + s * .19, y + tall_ / 2 - .012, zc - d / 2 - .004), "enamel", bevel=.003, colour=worn("#5a4326", 5, .8, 1.2, k + 5)) if k == 0 else None
    for q in ((1.76 + s * (w / 2 + .001), y + tall_ - .11, zc) for s in (-1, 1)):
        s = 1 if q[0] > 1.76 else -1
        crate.box((.018, .035, .14), (q[0] + s * .006, q[1], q[2]), "bare_metal", bevel=.004, colour=grey(.6))
sticker(crate, 3, about((1.76, ED + .11, -1.98 + .15 - .147 - .006), (0, 0, -1)), .15, 3)

# A stair of steel on wheels, up to the engine from behind.
STX = -1.02
st = r.part("steps", *HULL, solid=True, smooth_angle=34)
RISE, RUN_, N = ED / 7, .27, 6
s_z = lambda k: -5.52 + k * RUN_
yel = worn("#6f7d70", 3, .75, 1.1, 8, "#5b5346", 0, .5)
for k in range(N):
    y, z = RISE * (k + 1), s_z(k)
    st.box((.74, .030, .29), (STX, y - .015, z + .145), "bare_metal", bevel=.004, colour=grey(.62))
    st.box((.74, .029, .035), (STX, y - .0105, z + .016), "enamel", bevel=.004, colour=worn(ORANGE, 5, .6, 1.05, k))
    for x in (-.24, 0, .24):                     # ridges for wet boots
        for dz in (.10, .17, .24):
            st.box((.17, .006, .020), (STX + x, y + .002, z + dz), "bare_metal", bevel=0, taper=.9, colour=grey(.75))
for s in (-1, 1):
    x = STX + s * .385
    plate(st, [(x, .045, s_z(0) - .01), (x, .20, s_z(0) - .01), (x, ED - .02, s_z(6) - .06), (x, ED - .02, s_z(6) + .10), (x, ED - .24, s_z(6) + .10), (x, .045, s_z(0) + .27)], .030, "enamel", .006, colour=yel, out=(s, 0, 0))
    for z, top in ((s_z(6) + .04, ED - .1), (s_z(2) + .1, RISE * 2.4)):
        st.tube([(x - s * .015, .10, z), (x - s * .015, top, z)], .021, "enamel", seg=10, colour=yel)
        st.lathe([(.022, -.018), (.060, -.018), (.068, -.010), (.068, .010), (.060, .018), (.022, .018)], (x - s * .015, .070, z), "tyre", 20, stand((1, 0, 0)), colour=grey(.45))
        st.box((.062, .07, .03), (x - s * .015, .115, z), "bare_metal", bevel=.006, colour=grey(.6))
    a, b_ = V(x, RISE + .80, s_z(0) + .10), V(x, ED + .86, s_z(6) + .0)
    st.tube([V(x, .20, s_z(0) + .10), a, b_, V(x, ED + .86, s_z(6) + .22), V(x, ED - .05, s_z(6) + .08)], .0175, "enamel", seg=10, colour=yel)
    st.tube([V(x, .20 + .42, s_z(0) + .10), V(x, ED + .44, s_z(6) + .03), V(x, ED + .44, s_z(6) + .15)], .013, "enamel", seg=8, colour=yel)
for z, y in ((s_z(6) + .04, .35), (s_z(6) + .04, 1.1)):
    st.tube([(STX - .36, y, z), (STX + .36, y, z)], .014, "enamel", seg=8, colour=yel)
rub_edges(st, "enamel")

# What stops people and things. Players walk on the engine and on the roof.
for size, at_, m in (((3.72, 1.48, 6.7), (0, .74, -.35), TM), ((2.4, .5, .9), (0, .74, 3.35), TM), ((3.7, .5, .7), (0, 1.05, 3.1), TM), ((3.60, .08, 2.06), (0, ED - .04, -2.70), TM), ((2.5, .78, 3.2), (0, 2.03, -.42), UM), ((2.6, .5, .62), (0, 2.07, -2.40), UM), ((.30, .30, 4.4), (0, 2.08, 3.7), UM)):
    q = m @ Matrix.Translation(at_)
    r.collider(size, tuple(q.translation), turn_of(q))
