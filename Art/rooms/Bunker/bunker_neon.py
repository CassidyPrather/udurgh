"""What makes the garage belong to its street: the sign on the right wall, the cold line on the left one, light on the edges of the columns and
the stair, the cables that the tank hangs on, a plan of it made of light, and the machine that sells hot cans.

Warm comes from the ramp and three old lamps, cold from the left, and red from the right, so the tank has a side of each."""
from bunker_base import *
from bunker_shell import HALL, HOME, POSTS, hall_h, u_
from bunker_tank import TM, HW, WIDE, TOPS, RINGZ, TURN
from bunker_home import W
from bunker_garage import H, OM, X0, xe, Z1, SODL, sv as fixed

HOT, ICE = "#ff2a86", "#1fc4ff"
loop_ = lambda pts: [*pts, pts[0]]
circle = lambda x, y, k, n=14, z=0.0: [(x + k * cos(TAU * i / n), y + k * sin(TAU * i / n), z) for i in range(n + 1)]


def soft(pts, times_=1, k=.24, closed=True):
    """Corners as a glass bender makes them."""
    pts = [V(q) for q in pts]
    for _ in range(times_):
        pairs = list(zip(pts, pts[1:] + pts[:1])) if closed else list(zip(pts, pts[1:]))
        cut = [q for a, b in pairs for q in (a.lerp(b, k), a.lerp(b, 1 - k))]
        pts = cut if closed else [pts[0], *cut[1:-1], pts[-1]]
    return pts


# -- the sign: a hare that comes over the tank -----------------------------------------------------------------------------------------------
SM = H(2, 3.25, -1.02)
sg = r.part("neon_hare", *on(SM, (0, 0, 0)), smooth_angle=60, lamp=dict(bulb="hot_tube", light=dict(at=[0, .9, .8], colour=HOT, power=1.2, reach=9), tough=True, dry=True), touch=dict(sounds=["glass_1", "tink_2"], volume=.25, size=[4.2, 2.6, .3], at_local=[.2, 1.1, .1]))
Z = .115
for y in (.12, .98):                             # rails on the wall that it is fixed to
    sg.box((3.7, .05, .03), (.12, y, .035), "enamel", bevel=.004, colour=INK)
    for x in (-1.6, 0, 1.6):
        sg.box((.07, .11, .02), (x + .12, y, .012), "bare_metal", bevel=0, colour=grey(.5))
at = lambda pts, z=Z: [V(q[0], q[1], z) for q in pts]
tracks = soft(at([(-1.62, .34), (-1.20, .0), (1.16, .0), (1.60, .40), (1.46, .56), (-1.50, .56)]), 2)
deck = soft(at([(-1.60, .68), (-1.58, .90), (1.02, .90), (1.70, .66)]), 1, .2, False)
turret = soft(at([(-1.02, .98), (-.90, 1.30), (.36, 1.34), (.74, 1.16), (.62, .98)]), 1, .2, False)
gun_ = soft(at([(.76, 1.12), (1.98, 1.30), (2.00, 1.42), (.62, 1.24)]), 1, .10, False)
red = [loop_(tracks), deck, turret, gun_] + [[V(*q[:2], Z) for q in circle(-1.04 + i * .52, .27, .165, 12)] for i in range(5)]
for pts in red:
    sg.tube(pts, .0165, "hot_tube", seg=5, ends="round", _smooth=True)
# He leaps the other way from the gun, and is the one thing up there that is cold. Whoever knocks at the sign puts out the tank and not him.
HARE = ((1.02, .44), (.90, .60), (.74, .68), (.54, 1.14), (.40, 1.27), (.36, 1.12), (.52, .72), (.18, 1.03), (.02, 1.09), (.04, .95), (.34, .62), (.02, .64), (-.50, .60), (-.70, .50), (-.86, .62), (-.92, .46), (-.80, .34), (-.82, .14), (-1.20, -.16), (-1.24, -.28), (-1.06, -.26), (-.62, .02), (-.20, .10),
        (.34, .10), (.80, -.12), (1.06, -.16), (1.04, -.04), (.70, .16), (.72, .30), (.92, .30))
LEAP = place((-.25, 1.78, Z + .02), (0, 180, 12))
hare = soft([LEAP @ V(x * .74, y * .74, 0) for x, y in HARE], 1, .24)
sg.tube(loop_(hare), .0165, "cold_tube", seg=5, _smooth=True)
sg.tube([LEAP @ V(*q) for q in circle(.62, .36, .026, 6)], .009, "cold_tube", seg=4)
for k in range(3):                               # and how fast
    sg.tube([LEAP @ V(-1.30 - .10 * k, .52 - k * .17, 0), LEAP @ V(-1.62 - .22 * (k % 2), .52 - k * .17, 0)], .0125, "cold_tube", seg=5, ends="round")
for pts in (deck, turret, gun_):                 # where a tube goes back to the rail, painted black
    for q in (pts[0], pts[-1]):
        sg.tube([q + V(0, 0, .002), q - V(0, 0, .09)], .019, "moulded", seg=6, colour="#0b0b0d")
for q in (hare[6], hare[30], tracks[5], tracks[-6]):
    sg.tube([q - V(0, 0, .018), V(q.x, q.y, .004)], .008, "moulded", seg=5, colour="#0b0b0d")
sg.box((.34, .16, .09), (-1.35, -.20, .045), "enamel", bevel=.010, colour=INK)
cable(sg, [(-1.20, -.15, .07), (-1.05, -.08, .09), (-1.02, .06, .08), (-1.02, .12, .05)], .010, steps=3)

# -- the cold line along the left wall, like a track on a circuit board --------------------------------------------------------------------------
def on_wall(k, pts, mat, rad=.013, z=.045):
    q = soft([H(k, s, y, z) @ V(0, 0, 0) for s, y in pts], 1, .10, False)
    fixed.tube(q, rad, mat, seg=6, ends="round", _smooth=True)
    for s, y in (pts[0], pts[-1]):
        m = H(k, s, y, z)
        fixed.box((.05, .05, z + .012), tuple(m @ V(0, 0, -z / 2 + .004)), "moulded", turn_of(m), bevel=0, colour="#0c0e10")


on_wall(5, [(.45, 1.56), (2.55, 1.56), (3.05, 1.06), (5.10, 1.06), (5.60, 1.56), (8.25, 1.56)], "cold_tube", .016)
on_wall(5, [(.95, 1.38), (2.47, 1.38), (2.97, .88), (4.70, .88)], "cold_tube")
on_wall(5, [(8.25, 1.38), (6.05, 1.38), (5.55, .88), (5.55, -.66)], "cold_tube")
on_wall(4, [(.30, 1.56), (1.35, 1.56), (1.75, 1.16), (1.75, .10)], "cold_tube", .016)

# -- light on the edges: the columns, and the stair -------------------------------------------------------------------------------------------------
for k, ((x, z), yw) in enumerate(zip(POSTS, (4.5, -3, 2, 6))):
    pm = place((x, 0, z), (0, yw, 0))
    for sx, sz in ((1, -1), (1, 1)) if x < 0 else ((-1, -1), (-1, 1)):
        q = pm @ V(sx * .302, 0, sz * .302)
        fixed.tube([V(q.x, G + .96, q.z), V(q.x, hall_h(x, z) - .92, q.z)], .013, "cold_tube" if x < 0 else "hot_tube", seg=6, ends="round")
fixed.tube([OM @ V(X0 - .06, -.13, Z1 + .008), OM @ V(xe - .02, G + .12, Z1 + .008)], .011, "cold_tube", seg=6, ends="round")

# -- what the tank hangs on: from the machines, along the tray, through the wall, and over the floor to its side ----------------------------------
pin_ = W(3, .20, 2.52)
s0 = u_(pin_.translation.x)
fixed.box((.24, .20, .05), tuple(pin_ @ V(0, 0, .015)), "enamel", turn_of(pin_), bevel=.006, colour=INK)
WM = H(0, s0, 2.50)
fixed.box((.30, .26, .10), tuple(WM @ V(0, 0, .04)), "enamel", turn_of(WM), bevel=.012, colour=worn("#4c5751", 3, .8, 1.15, 1))
SK = lambda y, z, x=0.0: TM @ V(-(HW + x), y, z)
PLUG = place(tuple(SK(.98, 2.05, .075)), (0, turn_of(TM)[1] - 90, 0))
tray_ = V(W(2, 3.3, 2.54, .20).translation)
for k, (rad, c) in enumerate(((.030, "#17191b"), (.024, "#c4632a"), (.027, "#17191b"), (.018, "#1f7f86"))):
    o = (k - 1.5) * .062
    wob = lambda i: .035 * sin(i * 1.9 + k * 1.3)
    inside = [tray_ + V(o * .5, .01 + .01 * k, 0), pin_ @ V(o * .8, .0, .16), pin_ @ V(o * .8, .0, .03)]
    cable(fixed, inside, rad * .6, c, steps=3)
    f = lambda x, z, i: V(x + o * 1.15 + wob(i), G + rad + .001, z)
    run = [WM @ V(o, 0, .08), WM @ V(o, -.10, .15), WM @ V(o, -.45, .10), WM @ V(o + wob(1) * .4, -2.6, .10), WM @ V(o + wob(2) * .4, G - 2.50 + .35, .11), WM @ V(o, G - 2.50 + rad + .02, .30)]
    run += [f(3.16, 12.05, 3), f(3.42, 13.05, 3.5), f(3.62, 13.9, 4), f(3.80, 15.0, 5), f(3.92, 16.1, 5.6), f(3.98, 17.2, 6)]      # it leaves the wall in a wide bend, as a stiff cable does
    end = PLUG @ V((k - 1.5) * .085, 0, .10)
    run += [end + (PLUG.to_3x3() @ V(0, 0, .60)) - UP * (end.y - G - rad - .004), end + (PLUG.to_3x3() @ V(0, 0, .40)) - UP * .62, end + (PLUG.to_3x3() @ V(0, 0, .12)) - UP * .03, end]
    fixed.tube(eased(run, 11, 1.6), rad, "moulded", seg=5, _smooth=True, colour=c)
    fixed.tube([end + PLUG.to_3x3() @ V(0, 0, .005), end + PLUG.to_3x3() @ V(0, 0, -.075)], rad + .014, "bare_metal", seg=10, colour=grey(.6))
for y in (-.55, -1.7, -2.9, -4.1):               # clamps down the wall
    fixed.box((.34, .05, .03), tuple(WM @ V(0, y, .145)), "bare_metal", turn_of(WM), bevel=0, colour=grey(.55))
    for s in (-1, 1):
        fixed.box((.03, .05, .14), tuple(WM @ V(s * .165, y, .07)), "bare_metal", turn_of(WM), bevel=0, colour=grey(.55))
for x, z, yw in ((3.55, 13.4, 14), (3.88, 16.1, 5)):   # a bridge for them where feet go
    m = place((x, G, z), (0, yw, 0))
    fixed.loft([[tuple(m @ V(a, y, b)) for a, y in ((-.34, .002), (-.17, .078), (.17, .078), (.34, .002))] for b in (-.24, .24)], "tyre", soft=False, colour=grey(.42))
    for s in (-1, 1):
        fixed.loft([[tuple(m @ V(a, y + .003, b)) for a, y in ((-.34, .002), (-.17, .078), (.17, .078), (.34, .002))] for b in (s * .19 - .022, s * .19 + .022)], "enamel", soft=False, colour=worn(ORANGE, 6, .7, 1.05, s))
box = lambda size, x, y, z, *a, **kw: fixed.box(size, tuple(PLUG @ V(x, y, z)), *a, rot=turn_of(PLUG), **kw)
box((.44, .24, .09), 0, 0, -.02, "enamel", bevel=.012, colour=worn("#b5602a", 4, .72, 1.1, 1))
box((.36, .016, .012), 0, .092, .027, "cold_tube", bevel=0)

# Paint over paint: a hare on its flank, a patch that somebody welded on, and whatever else would stick.
for k, x, y, z, wide, tilt in ((0, -1, 1.00, .95, .44, 5), (4, -1, .98, -1.20, .26, 0), (2, 1, 1.02, 2.62, .30, -8), (1, 1, .92, 2.24, .20, 12)):
    sticker(fixed, k, TM @ place((x * (HW + .078), y, z), (0, x * 90, 0)), wide, tilt)
PA = TM @ place((HW + .080, 1.0, 1.72), (0, 90, 0))
fixed.box((.42, .34, .014), tuple(PA.translation), "bare_metal", turn_of(PA @ place((0, 0, 0), (0, 0, 3))), bevel=0, colour=worn("#8d5f48", 5, .7, 1.15, 2))
for a, b in ((-.17, -.13), (.17, -.13), (.17, .13), (-.17, .13)):
    bolt(fixed, PA @ V(a, b, .007), PA.to_3x3() @ V(0, 0, 1), .012)

# -- a plan of it, made of light -------------------------------------------------------------------------------------------------------------------------
PX, PZ = -5.0, 18.35
K = .125
ho = r.part("tank_plan", (PX, G + 1.20, PZ), (0, 20, 0), loose=True, turned=True, smooth_angle=20, idle=dict(spin=7), finest=.004)
T = lambda x, y, z: V(x, y - 1.2, z) * K
SIDE = [(3.82, .955), (2.48, 1.48), (-1.56, 1.48), (-1.68, 1.56), (-3.72, 1.56), (-3.50, .62), (-3.25, .50), (3.28, .50)]
ln = lambda a, b, rad=.0022: ho.tube([a, b], rad, "cold_tube", seg=3)
wire = lambda pts, rad=.0022: ho.tube(pts, rad, "cold_tube", seg=3)
ho.loft([[tuple(T(x, y, z)) for z, y in SIDE] for x in (-1.80, 1.80)], "hologram", soft=False)
for s in (-1, 1):
    wire(loop_([T(s * 1.80, y, z) for z, y in SIDE]))
    for i in range(7):
        wire([T(s * 1.84, .42 + .34 * sin(TAU * j / 8), 2.45 - i * .83 + .34 * cos(TAU * j / 8)) for j in range(9)], .0017)
    wire(loop_([T(s * 1.84, y, z) for z, y in ((3.55, .78), (3.1, 1.02), (-3.3, 1.02), (-3.62, .72), (-2.75, .03), (2.70, .03))]), .003)
for z, y in SIDE:
    ln(T(-1.80, y, z), T(1.80, y, z), .0017)
tm = Matrix.Translation((0, 0, RINGZ)) @ Matrix.Rotation(math.radians(TURN), 4, "Y")
both_ = lambda half: [(x, z) for x, z in half] + [(-x, z) for x, z in half[::-1]]
rings = [[T(*(tm @ V(x * k, y, z * k))) for x, z in both_(half)] for half, y, k in ((WIDE, 1.60, .92), (WIDE, 1.93, 1), (TOPS, 2.42, 1))]
ho.loft([[tuple(q) for q in ring] for ring in rings], "hologram", soft=False)
for ring in rings:
    wire(loop_(ring), .002)
for a, b in zip(rings[1], rings[2]):
    ln(a, b, .0015)
for rad, z0, z1 in ((.115, 1.7, 3.9), (.16, 3.9, 4.6), (.105, 4.6, 5.75)):
    m = lambda a, z: T(*(tm @ V(rad * cos(a), 1.98 + rad * sin(a), z)))
    ho.loft([[tuple(m(TAU * i / 6, z)) for i in range(6)] for z in (z0, z1)], "hologram", soft=False)
    for i in range(0, 6, 2):
        ln(m(TAU * i / 6, z0), m(TAU * i / 6, z1), .0015)
    wire([m(TAU * i / 6, z1) for i in range(7)], .0017)
wire([(.66 * cos(TAU * i / 24), -.17, .66 * sin(TAU * i / 24)) for i in range(25)], .0022)
wire([(.60 * cos(TAU * i / 24), -.17, .60 * sin(TAU * i / 24)) for i in range(25)], .0013)
for i in range(12):
    a = TAU * i / 12
    ln(V(.60 * cos(a), -.17, .60 * sin(a)), V(.66 * cos(a), -.17, .66 * sin(a)), .0017)
ho.lathe([(.11, -.93), (.58, -.19)], (0, 0, 0), "hologram", 20, caps=False, colour=grey(.35))
pj = r.part("projector", (PX, G, PZ), (0, 34, 0), solid=True, smooth_angle=36, toggle=dict(shows=["tank_plan"], on=True, everyone=True, text="The plan", sound="glow_1"))
pj.loft([[(k * .30 * cos(TAU * (i + .5) / 6), y, k * .30 * sin(TAU * (i + .5) / 6)) for i in range(6)] for y, k in ((.0, 1.0), (.10, 1.0), (.19, .74), (.20, .70))], "enamel", soft=False, colour=worn("#4c5751", 4, .75, 1.15, 5))
pj.lathe([(.150, .198), (.150, .232), (.128, .240), (.118, .226)], (0, 0, 0), "bare_metal", 20, caps=False, colour=grey(.7))
pj.lathe([(.122, .222), (.060, .232), (0, .236)], (0, 0, 0), "cold_tube", 20, caps=False)
for i in range(6):
    a = TAU * i / 6
    pj.box((.05, .045, .05), (.268 * cos(a + TAU / 12), .024, .268 * sin(a + TAU / 12)), "tyre", (0, -math.degrees(a + TAU / 12), 0), bevel=.006, colour=grey(.35))
pj.box((.11, .05, .012), (0, .05, .264), "moulded", bevel=.004, colour="#0b0d0d")
for k in range(3):
    pj.box((.018, .018, .008), (-.030 + k * .030, .05, .273), ("cold_tube", "sodium", "phosphor")[k], bevel=0)

# -- hot cans, at any hour --------------------------------------------------------------------------------------------------------------------------------------
VM = H(5, 5.55, G, .43)
vm = r.part("can_machine", *on(VM, (0, 0, 0)), solid=True, smooth_angle=34, lm=1.2, flash=dict(slot="hot_tube", colour=HOT, power=1.4, fade=2.2, sounds=["Bunker/can_drop"], volume=.5, size=[.9, 1.7, .5], at_local=[0, 1.0, .25]))
skin = worn("#2b4a52", 3, .7, 1.15, 2)
vm.box((.98, 1.84, .70), (0, .97, 0), "enamel", bevel=.022, colour=skin)
for x in (-.42, .42):
    vm.box((.12, .06, .60), (x, .025, 0), "enamel", bevel=0, colour=INK)
vm.box((.62, .98, .010), (-.12, 1.28, .352), "cold_tube", bevel=0, colour=grey(.26))
for sx, x, y, sy in ((.622, -.12, 1.795, .05), (.622, -.12, .765, .05), (.05, -.455, 1.28, 1.08), (.05, .215, 1.28, 1.08)):
    vm.box((sx, sy, .075), (x, y, .385), "enamel", bevel=.008, colour=worn(INK, 4, .8, 1.3, 1))
CANS = ("#c8367c", ORANGE, CREAM, INK, "#8a2f3c")
for j in range(4):
    y = .80 + j * .245
    vm.box((.62, .014, .060), (-.12, y, .382), "bare_metal", bevel=0, colour=grey(.6))
    for i in range(6):
        vm.lathe([(.034, .010), (.034, .125), (.026, .138), (0, .139)], (-.12 - .25 + i * .100, y, .378), "enamel", 7, caps=False, colour=CANS[(i // 2 + j * 2) % 5])
vm.box((.17, .66, .018), (.355, 1.36, .355), "moulded", bevel=.004, colour="#14181a")
for j in range(4):
    vm.box((.10, .035, .012), (.355, 1.58 - j * .085, .368), "phosphor" if j != 2 else "sodium", bevel=0, colour=grey(.75))
vm.box((.09, .012, .012), (.355, 1.16, .368), "bare_metal", bevel=0)
vm.box((.60, .20, .020), (-.12, .42, .354), "moulded", bevel=.004, colour="#0a0c0d")
vm.box((.54, .13, .014), (-.12, .445, .366), "bare_metal", (-9, 0, 0), bevel=.003, colour=grey(.35))
for x in (-.475, .475):                          # a red line up each edge
    vm.tube([(x, .20, .358), (x, 1.76, .358)], .010, "hot_tube", seg=6, ends="round")
sticker(vm, 6, place((.355, .92, .351)), .15, 5)
sticker(vm, 0, place((-.22, .20, .351)), .16, -8)


def lights():
    """Baked. What burns on the walls gives no light by itself worth having, so there is a lamp in front of each."""
    for m, k, far in ((H(5, 1.8, 1.2, .95), 2.8, 13), (H(5, 5.4, .9, .95), 3.2, 14), (H(4, 1.2, 1.2, .9), 2.0, 9)):
        r.light(tuple(m.translation), ICE, k, far, bulb=.6)
    c = H(5, 3.0, 1.0, .5).translation                                   # and a beam for the side of the tank
    r.light(tuple(c), ICE, 19, 20, kind="spot", rot=(12, yaw_of(V(TM.translation) - c), 0), angle=78, bulb=.5)
    r.light(tuple(SM @ V(-.9, .9, 1.2)), HOT, 2.3, 14, bulb=.7)          # the wall must stay darker than the tubes on it
    r.light(tuple(SM @ V(1.0, .9, 1.2)), HOT, 2.3, 14, bulb=.7)
    c = SM @ V(0, 1.1, .6)
    r.light(tuple(c), HOT, 15, 20, kind="spot", rot=(14, yaw_of(V(TM.translation) - c), 0), angle=82, bulb=.6)
    x, z = POSTS[1]
    r.light((x - .8, .2, z - .2), HOT, 1.1, 8, bulb=.6)
    r.light((PX, G + 1.15, PZ), ICE, 1.3, 4, bulb=.4)
    r.light(tuple(VM @ V(-.1, 1.3, .95)), "#58dcff", 1.8, 5, bulb=.4)
