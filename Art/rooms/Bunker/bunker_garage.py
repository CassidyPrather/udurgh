"""All of the garage that is not the tank: the stair down, the ramp and the street behind it, what is painted on the floor, the motorbike,
and what somebody who looks after a tank has lying about."""
from bunker_base import *
from bunker_shell import HOME, HALL, RAMP, OUT, POSTS, hall_h, home_h
from bunker_tank import TM, MUD, jerry, steel, HW
from bunker_home import W, drab, darkp, wood, woodd, IRON_, screen, can
from shell import along
from random import Random

SODL = "#ffa040"


def H(k, s, y=G, z=0.0):
    x, zz, yaw = along(HALL[k], HALL[(k + 1) % 6], s)
    return place((x, y, zz), (0, yaw, 0)) @ Matrix.Translation((0, 0, z))


L_ = [math.dist(HALL[i], HALL[(i + 1) % 6]) for i in range(6)]
low = lambda base, seed=0.0, k=1.0: worn(base, 3, .75, 1.1, seed, "#5b5346", G, .4)

# -- the way down ----------------------------------------------------------------------------------------------------------------
OM = W(3, (OUT[0] + OUT[1]) / 2) @ Matrix.Rotation(math.pi, 4, "Y")       # z out over the garage, x to the right of whoever goes
FACE, OW, OH = .542, (OUT[1] - OUT[0]) / 2, OUT[3]
st = r.part("catwalk", *on(OM, (0, 0, 0)), solid=True, smooth_angle=34, lm=1.2)
RISE, RUN_, N, WIDE = -G / 12, .27, 11, 1.02
Z0, Z1 = FACE + .03, FACE + .03 + WIDE
X0 = -OW - .04
rail = worn("#6f7d70", 3, .75, 1.1, 2)
for x in (-1, 1):                                # a lining for the hole, as the gate has
    plate(st, [(x * (OW - .012), 0, -.03), (x * (OW - .012), OH, -.03), (x * (OW - .012), OH, FACE + .03), (x * (OW - .012), 0, FACE + .03)], .016, "enamel", .002, colour=drab, out=(-x, 0, 0))
plate(st, [(-OW, OH - .012, -.03), (OW, OH - .012, -.03), (OW, OH - .012, FACE + .03), (-OW, OH - .012, FACE + .03)], .016, "enamel", .002, colour=drab, out=(0, -1, 0))
for z, s in ((-.026, -1), (FACE + .026, 1)):
    for x in (-1, 1):
        st.box((.11, OH + .10, .022), (x * (OW + .040), (OH + .10) / 2, z), "enamel", bevel=.005, colour=drab)
        for y in (.3, 1.1, 1.9):
            bolt(st, (x * (OW + .052), y, z + s * .011), (0, 0, s), .012)
    st.box((2 * OW - .03, .11, .022), (0, OH + .045, z), "enamel", bevel=.005, colour=drab)
deck = worn(grey(.62), 3, .8, 1.12, 1)


def tread(x0, x1, y, ridges=True):
    st.box((x1 - x0 + .02, .034, WIDE - .05), ((x0 + x1) / 2, y - .017, (Z0 + Z1) / 2), "bare_metal", bevel=.004, colour=deck)
    st.box((.036, .033, WIDE - .05), (x0 + .012, y - .0125, (Z0 + Z1) / 2), "enamel", bevel=.004, colour=worn(ORANGE, 5, .6, 1.05, x0)) if ridges else None
    n = round((x1 - x0 - .06) / .062)
    for i in range(n):
        x = x0 + .065 + i * .062
        st.box((.020, .006, WIDE - .20), (x, y + .002, (Z0 + Z1) / 2), "bare_metal", bevel=0, taper=.9, colour=grey(.75))


tread(X0, OW + .04, -.010, False)
for k in range(N):
    tread(X0 - RUN_ * (k + 1), X0 - RUN_ * k, -RISE * (k + 1))
xe = X0 - RUN_ * N
for z in (Z0 + .012, Z1 - .012):                 # what the treads are welded to
    s = 1 if z > 1 else -1
    plate(st, [(X0 + .02, .006, z), (X0 + .02, -.24, z), (xe - .02, G + .004, z), (xe - .20, G + .004, z), (xe - .20, G + .06, z), (X0 - .24, .006, z)], .026, "enamel", .005, colour=rail, out=(0, 0, s))
    st.box((OW - X0 + .06, .20, .026), ((OW + X0) / 2 + .02, -.095, z), "enamel", bevel=.005, colour=rail)
st.box((.026, .20, WIDE), (OW + .045, -.095, (Z0 + Z1) / 2), "enamel", bevel=.005, colour=rail)
for x in (OW - .02, X0 + .06):
    st.box((.09, -G - .16, .09), (x, (G - .16) / 2 - .02, Z1 - .07), "enamel", bevel=.008, colour=rail)
    st.box((.20, .016, .20), (x, G + .008, Z1 - .07), "enamel", bevel=.004, colour=rail)
hr = .95                                         # hand rails
zr = Z1 - .02
top_ = [V(OW + .05, hr, Z0 + .05), V(OW + .05, hr, zr), V(X0, hr, zr), V(xe - .10, G + hr, zr), V(xe - .10, G + .45, zr)]
st.tube([V(OW + .05, -.02, Z0 + .05), *top_[:4], V(xe - .10, G + .01, zr)], .021, "enamel", seg=10, colour=rail)
st.tube([V(OW + .05, hr * .52, Z0 + .05), V(OW + .05, hr * .52, zr), V(X0, hr * .52, zr), V(xe - .10, G + hr * .52, zr)], .014, "enamel", seg=8, colour=rail)
for x, y in ((OW + .05, 0), (.0, 0), (X0, 0), (X0 - RUN_ * 3.7, -RISE * 3.7 - .1), (X0 - RUN_ * 7.4, -RISE * 7.4 - .1)):
    st.tube([(x, y - .05, zr), (x, (hr if x > X0 - .01 else y + .1 + hr) - .005, zr)], .016, "enamel", seg=8, colour=rail)
st.tube([(X0 - .05, .84, Z0 - .0), (xe + .1, G + .90 + .22, Z0 - .0)], .019, "enamel", seg=8, colour=rail)
for t in (.05, .5, .95):
    q = V(X0 - .05, .84, Z0).lerp(V(xe + .1, G + 1.12, Z0), t)
    st.tube([q, q - V(0, .05, 0), q - V(0, .05, .03)], .008, "bare_metal", seg=6)
rub_edges(st, "enamel")

# -- the ramp -----------------------------------------------------------------------------------------------------------------------------
RM = H(3, (RAMP[0] + RAMP[1]) / 2)               # z into the garage; the street is at less than nothing
RW, RL, UPW = (RAMP[1] - RAMP[0]) / 2, 5.0, 1.05
rp = lambda z: UPW * smooth(clamp(-z / RL)) * .35 + UPW * clamp(-z / RL) * .65
TOP = RAMP[3] - G
ramp = r.part("ramp", *on(RM, (0, 0, 0)), solid=True, smooth_angle=30, lm=1.0)
wet_ = lambda q: tuple(v * lerp(1, .62, smooth((-q[2] - 2) / 3)) for v in ((lambda k: (k, k * 1.01, k * .97))(.84 + .10 * n3(q, .7, 2) + .08 * smooth(1 - abs(abs(q[0]) - 1.45) / .5))))
ramp.sheet(lambda u, v: V((u - .5) * 2 * RW, rp(-RL * (1 - v) * 1.04 + .02), -RL * (1 - v) * 1.04 + .02), 8, 9, "slab", uv_scale=(2 * RW / 3, RL / 3), colour=wet_)
for i in range(22):                              # grooves across it, so that things do not slide back
    z = -.35 - i * .20
    for s in (-1, 1):
        a = rp(z)
        ramp.box((2.0, .010, .045), (s * 1.45, a + .001, z), "slab", (math.degrees(math.atan((rp(z - .02) - rp(z + .02)) / .04)), 0, 0), bevel=0, taper=.92, colour=grey(.60))
for s in (-1, 1):
    inward(ramp, [[(s * (RW - .006), rp(z0), z0), (s * (RW - .006), rp(z1), z1), (s * (RW - .006), TOP, z1), (s * (RW - .006), TOP, z0)] for z0, z1 in zip([-RL * i / 5 - (.4 if i == 5 else 0) for i in range(5)], [-RL * (i + 1) / 5 - (.4 if i == 4 else 0) for i in range(5)])], "cast", V(0, 2.4, -2), colour=lambda q: grey(.9 + .12 * n3(q, .8, 3)))
    for i in range(6):                           # bands of paint where wide things have been
        z0 = -.10 - i * .62
        ramp.box((.012, .30, .30), (s * (RW - .012), rp(z0 - .15) + .55, z0 - .15), "enamel", bevel=0, colour=worn(ORANGE if i % 2 == 0 else INK, 5, .6, 1.05, i))
inward(ramp, [[(-RW, TOP - .006, .02), (RW, TOP - .006, .02), (RW, TOP - .006, -RL - .4), (-RW, TOP - .006, -RL - .4)]], "cast", V(0, 2, -2), colour=grey(.8))
# The mouth of it: steel posts with a groove, and a sill.
SILL = UPW + .012
DH = 4.4
for s in (-1, 1):
    ramp.box((.30, TOP - SILL, .10), (s * (RW - .15), (TOP + SILL) / 2, -RL - .02), "enamel", bevel=.010, colour=worn("#4c5751", 2, .75, 1.12, s))
    ramp.box((.30, TOP - SILL, .06), (s * (RW - .15), (TOP + SILL) / 2, -RL - .24), "enamel", bevel=.010, colour=worn("#4c5751", 2, .75, 1.12, s + 3))
    ramp.box((.20, TOP - SILL, .14), (s * (RW - .10), (TOP + SILL) / 2, -RL - .13), "enamel", bevel=0, colour=INK)
    for y in range(6):
        bolt(ramp, (s * (RW - .15), SILL + .3 + y * .72, -RL + .032), (0, 0, 1), .018)
ramp.box((2 * RW, .05, .46), (0, SILL - .024, -RL - .15), "bare_metal", bevel=.006, colour=grey(.45))
CLOSED = 1.85                                    # how high the shutter hangs above the sill
sh = r.part("shutter_door", *on(RM, (0, SILL + CLOSED, -RL - .13)), smooth_angle=24, solid=True, turned=True, loose=True, hinge=dict(slide=[0, 2.25, 0], seconds=5, text="Shutter", sound="Bunker/shutter_runs", shuts="thud_1"))
SLW, TALL = 2 * RW - .44, TOP - SILL - CLOSED + .1
prof = []
for i in range(int(TALL / .13)):
    y = .16 + i * .13
    prof += [(y, .0), (y + .012, .022), (y + .108, .022), (y + .12, .0)]
nx = 2
for side in (1,):                                # nobody gets to see its back
    pts = [(lerp(-SLW / 2, SLW / 2, k / nx), y, (z if side > 0 else z - .012)) for y, z in prof for k in range(nx + 1)]
    fs = []
    for j in range(len(prof) - 1):
        for k in range(nx):
            a = j * (nx + 1) + k
            q = [a, a + 1, a + nx + 2, a + nx + 1]
            fs.append(q if normal_of([pts[i] for i in q]).z * side > 0 else q[::-1])
    sh.mesh(pts, fs, "enamel", closed=False, colour=worn("#717d75", 1.3, .72, 1.12, side))
sh.box((SLW, .15, .055), (0, .085, .0), "enamel", bevel=.010, colour=worn("#4c5751", 2, .75, 1.12, 1))
sh.box((SLW, .035, .05), (0, .004, .0), "tyre", bevel=.008, colour=grey(.35))
for i in range(18):
    x = -SLW / 2 + .15 + i * SLW / 18
    plate(sh, [(x, .025, .0290), (x + .14, .025, .0290), (x + .20, .145, .0290), (x + .06, .145, .0290)], .001, "enamel", 0, colour=worn(ORANGE, 6, .6, 1.05, i), out=(0, 0, 1))
for x in (-.9, .9):
    sh.tube([(x - .09, .09, .025), (x - .09, .09, .075), (x + .09, .09, .075), (x + .09, .09, .025)], .010, "bare_metal", seg=8)
# A bar across, at the height of a bumper.
bar = r.part("barrier", *on(RM, (0, SILL, -RL + .34)), solid=True, smooth_angle=36)
for s in (-1, 1):
    bar.box((.12, 1.02, .12), (s * (RW - .22), .50, 0), "enamel", bevel=.010, colour=worn("#4c5751", 2, .75, 1.12, s))
for i in range(10):
    x0 = -RW + .30 + i * (2 * RW - .60) / 10
    bar.box(((2 * RW - .60) / 10 - .002, .13, .05), (x0 + (2 * RW - .60) / 20, .92, 0), "enamel", bevel=.004, colour=worn(ORANGE if i % 2 else CREAM, 5, .7, 1.05, i))
for s in (-1, 1):
    bar.lathe([(.055, 0), (.055, .03), (.04, .045), (0, .048)], (s * .9, .92, .025), "moulded", 18, stand((0, 0, 1)), caps=False, colour="#8d2f1c")
q = RM @ Matrix.Translation((0, SILL + 1.9, -RL + .30))
r.collider((2 * RW, 4.4, .12), tuple(q.translation), turn_of(q))

# -- the street ------------------------------------------------------------------------------------------------------------------------------
city = r.part("street", *on(RM, (0, SILL, -RL - .36)), smooth_angle=30, lm=.7)
city.sheet(lambda u, v: V((u - .5) * 22, -.03 - .02 * abs(2 * v - 1), -8.2 * (1 - v)), 8, 6, "tarmac", uv_scale=(10, 3.7), colour=lambda q: grey(.62 + .2 * n3(q, .5, 3)))
city.box((22, .14, 1.9), (0, .03, -7.65), "slab", bevel=.02, colour=grey(.55))
city.box((22, .12, .16), (0, .035, -6.66), "slab", bevel=.02, colour=grey(.8))
city.card(21, 10.5, (0, .10, -8.45), "street_light", (0, 0, 0), base=True, uv_box=(0, 0, 1, 1), colour=(.95, .72, .52))
for s in (-1, 1):                                # the street goes on, round a bend
    city.card(9, 10.5, (s * 9.2, .0, -4.4), "street_light", (0, s * -68, 0), base=True, uv_box=(.1, 0, .53, 1) if s > 0 else (.5, 0, .93, 1), colour=(.8, .58, .42))
soff = [(-11, 1.72 + 1.43, .1), (11, 1.72 + 1.43, .1), (11, 1.72 + 1.43, -2.6), (-11, 1.72 + 1.43, -2.6)]
plate(city, [(x, TOP - SILL + .02, z) for x, _, z in soff], .4, "cast", .02, colour=grey(.5), out=(0, -1, 0))
for s in (-1, 1):
    inward(city, [[(s * 3.0, -.05, .0), (s * 11, -.05, .0), (s * 11, 4.4, .0), (s * 3.0, 4.4, .0)]], "cast", V(0, 2, -4), colour=grey(.45))
# A lamp, a machine that sells hot cans, bags for the bin men, a wire or two.
city.tube([(2.55, .0, -6.95), (2.55, 3.3, -6.95), (2.55, 3.75, -6.75), (2.55, 3.85, -6.2)], [.06, .045, .04, .04], "enamel", seg=10, colour=INK)
city.box((.22, .08, .46), (2.55, 3.84, -6.02), "enamel", bevel=.02, colour=INK)
city.box((.16, .02, .36), (2.55, 3.795, -6.02), "sodium", bevel=.004)
city.box((.92, 1.85, .62), (-2.1, 1.02, -8.0), "enamel", bevel=.02, colour=worn("#39544d", 2, .8, 1.1, 1))
city.box((.70, .78, .02), (-2.1, 1.46, -7.69), "phosphor", bevel=.004)
for j in range(3):
    for i in range(6):
        city.box((.055, .13, .05), (-2.39 + i * .116, 1.185 + j * .24, -7.65), "enamel", bevel=0, colour=(ORANGE, INK, CREAM)[(i + j) % 3])
    city.box((.70, .012, .06), (-2.1, 1.115 + j * .24, -7.66), "enamel", bevel=0, colour=INK)
city.box((.50, .16, .02), (-2.1, .62, -7.685), "moulded", bevel=.004, colour="#0b0d0d")
# Over the road somebody sells soup: a counter, three stools, a cloth that is cut in strips, and boxes for tomorrow.
city.box((2.3, .95, .45), (-4.35, .575, -7.75), "enamel", bevel=.015, colour=worn("#6b4a2c", 2, .75, 1.1, 4))
city.box((2.5, .05, .62), (-4.35, 1.075, -7.70), "enamel", bevel=.012, colour=worn("#94744c", 2, .75, 1.1, 5))
for i in range(3):
    x = -5.05 + i * .70
    city.lathe([(.17, .74), (.17, .80), (.15, .82), (0, .82)], (x, 0, -7.12), "hide", 14, caps=False, colour=RUST)
    city.tube([(x, .10, -7.12), (x, .76, -7.12)], .025, "bare_metal", seg=6)
    city.lathe([(.16, .10), (.15, .125), (.03, .14)], (x, 0, -7.12), "bare_metal", 12, caps=False)
for i in range(5):
    city.box((.46, .62, .015), (-5.35 + i * .50, 2.02 - .02 * (i % 2), -7.42), "wool", (4 + i % 3, (i % 2) * 6 - 3, 0), bevel=0, colour=times(ORANGE, .8))
city.tube([(-5.65, 2.34, -7.42), (-3.05, 2.34, -7.42)], .02, "enamel", seg=5, colour=INK)
for x, y, z, a in ((3.55, .27, -7.6, 8), (4.15, .27, -7.5, -14), (3.75, .61, -7.55, 22)):
    city.box((.52, .34, .42), (x, y, z), "carton", (0, a, 0), bevel=0)
own = Random(12)
for x, z, s in ((.6, -7.3, .32), (1.0, -7.5, .28), (.85, -7.1, .24)):
    city.ball(s, (x, .10 + s * .7, z), "moulded", (1, .85, .9), 10, rough=.14, colour="#15191a")
    city.tube([(x, .10 + s * 1.38, z), (x + .02, .10 + s * 1.75, z)], [.05, .08], "moulded", seg=8, colour="#15191a")
# The houses over the road are a lit picture. What stands out of a front stands out here too, in front of the same thing in the picture: blinds, frames, sills, shutters, and the boxes that cool. It is dark over there, so they wear the picture too.
PX = lambda v: 10.5 - v * 1.3125
PY = lambda v: .10 + v * 1.3125
FZ = -8.45


def relief(q, tone=1.0, of=None):
    """Four corners, each (along, up, out) in the picture's metres, seen from the garage; it wears the picture, as lit as that is. of: where in the picture, if not where it stands."""
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    face = b.faces.new([b.verts.new((PX(x), PY(y), FZ + z)) for x, y, z in q])
    for l, (x, y, _) in zip(face.loops, of or q):
        l[uv].uv = (x / 16, y / 8)
    city._take(b, "street_light", Matrix(), uv="keep", colour=(.95 * tone, .72 * tone, .52 * tone))


def block_(x0, x1, y0, y1, z, tone=1.0, of=None, z0=.004, lies=0):
    """A block standing out of the front: its face, its two sides, and what one sees above or below. lies: how far its top leans back."""
    u0, u1, v0, v1 = of or (x0, x1, y0, y1)
    relief([(x0, y0, z), (x0, y1, z - lies), (x1, y1, z - lies), (x1, y0, z)][::-1], tone, [(u0, v0, 0), (u0, v1, 0), (u1, v1, 0), (u1, v0, 0)][::-1])
    for x, u in ((x0, u0), (x1, u1)):
        q = [(x, y0, z0), (x, y1, z0), (x, y1, z - lies), (x, y0, z)]
        o = [(u, v0, 0), (u, v1, 0), (u, v1, 0), (u, v0, 0)]
        relief(q if x == x0 else q[::-1], tone * .6, o if x == x0 else o[::-1])
    low_ = y1 < 1.3
    y, v = (y1, v1) if low_ else (y0, v0)
    q, o = [(x0, y, z0), (x1, y, z0), (x1, y, z), (x0, y, z)], [(u0, v, 0), (u1, v, 0), (u1, v, 0), (u0, v, 0)]
    relief(q[::-1] if low_ else q, tone * (1.25 if low_ else .4), o[::-1] if low_ else o)


for k, (x0, wide_, kind) in enumerate(((0.0, 2.763, "warm"), (2.763, 2.826, "cold"), (5.588, 3.317, "shut"), (8.905, 2.676, "cold"), (11.581, 2.908, "warm"), (14.49, 1.5, "shut"))):
    a, b = x0 + .18, x0 + wide_ - .18
    if k:
        block_(x0 - .11, x0 + .09, -.03, 2.79, .13, 1.2)                                              # between two shops
    block_(x0 + .02, x0 + wide_ - .02, 2.80, 2.95, .24, 1.25)                                      # a ledge over them
    if kind == "shut":
        block_(a - .02, b + .02, 2.36, 2.62, .22, 1.45, (a, b, 2.08, 2.33))                         # the case it rolls into, and its rails
        for q in (a - .05, b):
            block_(q, q + .05, .05, 2.355, .09, 1.2)
        for j in range(18):                                                                        # its slats, each leaning out over the one below
            y0, y1 = .10 + j * .125, .10 + (j + 1) * .125
            relief([(a + .001, y0, .050), (a + .001, y1, .012), (b - .001, y1, .012), (b - .001, y0, .050)][::-1], (1.0, 1.12)[j % 2])
            relief([(a + .001, y0, .050), (b - .001, y0, .050), (b - .001, y0, .012), (a + .001, y0, .012)][::-1], .5)
        continue
    for q in (a - .03, lerp(a, b, .36), lerp(a, b, .68), b - .02):                                 # frames round the glass, and what it stands on
        block_(q, q + .05, .552, 2.10, .075, 1.0, (x0 - .06, x0 - .04, .6, 2.1) if k else (x0 + 2.69, x0 + 2.71, .6, 2.1))
    block_(a - .05, b + .05, .47, .55, .17, 1.3, (a, b, .30, .38))
    n_ = max(3, int((b - a) / .3))
    for j in range(n_):                                                                            # a blind of cloth, in the stripes that the picture has, with an edge that hangs down
        u0, u1 = lerp(a, b, j / n_), lerp(a, b, (j + 1) / n_)
        relief([(u0, 2.56, .02), (u1, 2.56, .02), (u1, 2.20, .56), (u0, 2.20, .56)], 1.12, [(u0, 2.52, 0), (u1, 2.52, 0), (u1, 2.2, 0), (u0, 2.2, 0)])
        relief([(u0, 2.20, .56), (u1, 2.20, .56), (u1, 2.07, .56), (u0, 2.07, .56)], .9, [(u0, 2.3, 0), (u1, 2.3, 0), (u1, 2.2, 0), (u0, 2.2, 0)])
    relief([(a, 2.55, .02), (b, 2.55, .02), (b, 2.19, .55), (a, 2.19, .55)][::-1], .45, [(a, 2.5, 0), (b, 2.5, 0), (b, 2.2, 0), (a, 2.2, 0)][::-1])      # and from below
for x, y in ((1.141, 3.16), (4.025, 3.16), (7.537, 3.16), (10.159, 3.16), (12.83, 3.16), (14.93, 3.16)):
    block_(x - .20, x + .20, y - .12, y + .12, .26, 1.25)                                           # the boxes that cool somebody's room
r.spot("bits", on(RM, (0, SILL + 2.6, -RL - 3.6))[0], of="rain", size=[13, 5.4, 5], rate=130)
r.spot("bits", on(RM, (0, SILL + 1.9, -RL - .75))[0], name="eaves", of="rain", size=[6.2, 3.6, .12], rate=36)

# -- what is painted on the floor -----------------------------------------------------------------------------------------------------------------
mk = r.part("floor_marks", (0, 0, 0), loose=True, lm=1.0)


def stripe(m, a, b, w=.11, tone=(.70, .68, .60), lift=None):
    lift = lift or (.0035 if abs(b[0] - a[0]) > abs(b[1] - a[1]) else .0070)      # where two cross, one lies over the other
    a, b = m @ V(a[0], 0, a[1]), m @ V(b[0], 0, b[1])
    d = b - a
    long = d.length
    s = V(d.z, 0, -d.x).normalized() * w / 2
    n = max(1, round(long / 1.2))
    u0 = (a.x * .37 + a.z * .21) % 1
    mk.sheet(lambda u, v: V((a + d * v + s * (2 * u - 1)).x, G + lift, (a + d * v + s * (2 * u - 1)).z), 1, n, "road_paint", uv_scale=(w, long), uv_at=(u0, u0 * .7), colour=tone)


BW, BF, BB_ = 2.55, 4.7, -4.6
for a, b in (((-BW, BF), (-BW, BB_)), ((BW, BF), (BW, BB_)), ((-BW + .055, BF - .055), (BW - .055, BF - .055))):
    stripe(TM, a, b)
for i in range(6):                               # a hatched place in front, where one is not to stand
    stripe(TM, (-BW + .3 + i * .85, BF + .12), (-BW + .9 + i * .85, BF + .92), .13, tuple(rgb(ORANGE)))
BKM = place((6.55, G, 17.35), (0, -104, 0))
for a, b in (((-.85, 1.45), (-.85, -1.55)), ((.85, 1.45), (.85, -1.55)), ((-.80, -1.5), (.80, -1.5))):
    stripe(BKM, a, b)
for s in (-1, 1):                                # which way in
    m = RM @ Matrix.Translation((s * 1.5, 0, 1.6))
    stripe(m, (0, 1.1), (0, -.45), .13)
    for k in (-1, 1):
        stripe(m, (k * .10, -.45) if s > 0 else (k * .10, 1.10), (k * .38, -.06) if s > 0 else (k * .38, .71), .13, lift=.0035)
for k, s0 in ((5, 2.2), (5, 5.0), (5, 7.8)):     # bays along the left wall, for what never came
    m = H(k, s0)
    stripe(m, (0, .1), (0, 3.6))
# Water that has stood there since the last rain came in on something's tracks, and oil.
stains = mk
# The wet that has crept into the floor lies under the water, and the water is a mirror for whatever burns on the walls.
for k, (x, z, w, d, yw) in enumerate(((-4.3, 14.0, 3.6, 2.7, 20), (4.5, 20.0, 3.3, 2.7, 80), (-6.3, 21.3, 3.6, 2.9, 130), (1.0, 13.0, 3.0, 2.2, 200), (6.1, 23.4, 3.3, 2.6, 4), (-1.8, 25.15, 4.2, 1.9, -5), (-3.1, 17.0, 1.9, 1.5, 45), (5.0, 13.4, 2.7, 2.2, 90))):
    c = ((k % 2) * .5, (k // 2 % 2) * .5, (k % 2) * .5 + .5, (k // 2 % 2) * .5 + .5)
    lie_flat(stains, (x, G, z), w, d, "standing_wet", yw, c, .0105)
    lie_flat(stains, (x, G, z), w, d, "standing_water", yw, c, .0140)
for x, z, w, yw in ((.4, -2.6, 1.7, 0), (-.5, .6, 1.5, 100)):
    q = TM @ V(x, 0, z)
    lie_flat(stains, tuple(q), w, w, "oil_stain", yw, lift=.0175)
q = BKM @ V(.02, 0, .1)
lie_flat(stains, tuple(q), .8, .8, "oil_stain", 40, lift=.0175)
# A drain right across the foot of the ramp, stops for wheels, and a kerb where the post stands.
gt = r.part("floor_things", (0, 0, 0), smooth_angle=36, lm=1.0)
m = RM @ Matrix.Translation((0, 0, .42))
e = turn_of(m)
gt.box((2 * RW, .012, .30), tuple(m @ V(0, .003, 0)), "bare_metal", e, bevel=.003, colour=grey(.45))
for i in range(46):
    gt.box((.055, .003, .21), tuple(m @ V(-RW + .12 + i * (2 * RW - .24) / 45, .0100, 0)), "moulded", e, bevel=0, colour="#040606")
def stop(m, w=1.7):
    q = lambda x, y, z: tuple(m @ V(x, y, z))
    gt.loft([[q(x * w / 2, y, z) for y, z in ((0, -.09), (.085, -.065), (.105, -.03), (.105, .03), (.085, .065), (0, .09))] for x in (-1, 1)], "tyre", soft=False, colour=worn(grey(.42), 5, .8, 1.15, w))
    for i in range(4):
        x = (-.36 + i * .24) * w
        gt.loft([[q(x + dx, y + .0025, z * 1.02) for y, z in ((.002, -.09), (.085, -.065), (.105, -.03), (.105, .03), (.085, .065), (.002, .09))] for dx in (-.09, .09)], "enamel", soft=False, colour=worn(ORANGE, 6, .6, 1.05, i))


for s in (-1, 1):
    stop(TM @ Matrix.Translation((s * 1.485, 0, 4.15)), .95)
for s0 in (3.6, 6.4):
    stop(H(5, s0, G, 1.45), 1.7)

# -- lamps down there -------------------------------------------------------------------------------------------------------------------------------
LAMPS = [(-6.6, 12.9, 86), (.2, 20.9, 88), (3.9, 26.1, 86)]       # three that still burn, and dark between them
DEAD = [(-6.9, 21.2, 93)]
for k, (x, z, yw) in enumerate(LAMPS + DEAD):
    y = hall_h(x, z)
    p = r.part("garage_lamps", (0, 0, 0), smooth_angle=45, lm=.6) if k == 0 else p
    fm = place((x, y, z), (0, yw - 90, 0))
    at__ = lambda a, b, c: tuple(fm @ V(a, b, c))
    for dx in (-.55, .55):
        p.tube([at__(dx, .02, 0), at__(dx, -.30, 0)], .010, "bare_metal", seg=6)
    p.loft([[at__(x_, yy, zz) for yy, zz in ((-.30, -.05), (-.36, -.13), (-.375, -.13), (-.375, .13), (-.36, .13), (-.30, .05))] for x_ in (-.72, .72)], "enamel", soft=False, colour=worn("#4c5751", 3, .8, 1.15, k))
    for zz in (-.055, .055):
        p.tube([at__(-.66, -.392, zz), at__(.66, -.392, zz)], .020, *(("sodium", 8) if k < len(LAMPS) else ("bare_metal", 6)))
    for x_ in (-.69, .69):
        p.box((.05, .05, .22), at__(x_, -.390, 0), "enamel", turn_of(fm), bevel=.006, colour=INK)
    for x_ in (-.35, 0, .35):
        p.box((.010, .012, .20), at__(x_, -.420, 0), "bare_metal", turn_of(fm), bevel=0)
sm = OM @ place((-OW - .30, 1.28, FACE + .03))   # the switch for all of them is beside the way in
sb = r.part("garage_switch", *on(sm, (0, 0, 0)), smooth_angle=40, lamp=dict(bulb="sodium", also=["garage_lamps"], light=dict(at=[2.2, 1.0, 6.0], colour=SODL, power=1.3, reach=10), tough=True, dry=True))
sb.box((.15, .22, .07), (0, 0, .02), "enamel", bevel=.010, colour=worn("#5a655f", 5, .8, 1.1, 3))
sb.box((.035, .10, .030), (0, -.01, .070), "enamel", (28, 0, 0), bevel=.006, colour=ORANGE)
sb.lathe([(.012, 0), (.012, .006), (0, .012)], (0, .080, .055), "sodium", 12, stand((0, 0, 1)), caps=False)

# -- on the walls and under the roof ------------------------------------------------------------------------------------------------------------------
sv = r.part("hall_pipes", (0, 0, 0), smooth_angle=40, lm=.7)
gal = worn("#7c8981", 1.6, .8, 1.12, 1)
line = [(7.15, 2.28, 11.95), (7.45, 2.28, 19.9), (6.55, 2.28, 25.9), (6.2, 2.28, 26.9)]
sv.tube(line, .24, "enamel", seg=20, colour=gal)
for a, b, ts in ((line[0], line[1], (.12, .37, .62, .87)), (line[1], line[2], (.2, .55, .88))):
    a, b = V(a), V(b)
    for t in ts:
        c = a.lerp(b, t)
        sv.lathe([(.242, -.03), (.262, -.03), (.262, .03), (.242, .03)], tuple(c), "bare_metal", 20, stand(b - a), caps=False, colour=grey(.6))
        for s in (-1, 1):
            sv.tube([c + V(s * .255, 0, 0), V(c.x + s * .255, hall_h(c.x, c.z) + .02, c.z)], .008, "bare_metal", seg=4)
        sv.tube([c + V(-.255, 0, 0), c + V(-.18, -.19, 0), c + V(0, -.262, 0), c + V(.18, -.19, 0), c + V(.255, 0, 0)], .010, "bare_metal", seg=4)
for z_, t_ in ((14.2, 0), (17.4, 0), (22.6, 1)):   # where the air comes out
    x_ = lerp(7.15, 7.45, (z_ - 11.95) / 7.95) if not t_ else lerp(7.45, 6.55, (z_ - 19.9) / 6)
    sv.box((.09, .20, .44), (x_ - .235, 2.22, z_), "enamel", (0, 0, 12), bevel=.008, colour=gal)
    for i in range(4):
        sv.box((.012, .012, .40), (x_ - .288 + .009 * i, 2.15 + i * .045, z_), "moulded", (0, 0, 40), bevel=0, colour="#0b0d0d")
for y, rad, c in ((2.35, .06, RUST), (2.18, .035, "#5d6a62"), (2.06, .025, INK)):
    a, b, d = H(5, 0.3) @ V(0, y - G, .16), H(5, L_[5] - .15) @ V(0, y - G, .16), H(4, L_[4] - .2) @ V(0, y - G, .16)
    sv.tube([d + (H(4, 3.0) @ V(0, y - G, .16) - d), H(4, L_[4] - .16) @ V(0, y - G, .16), b], rad, "enamel", seg=10, colour=worn(c, 2, .75, 1.12, y))
    for s in (1.0, 3.4, 5.8, 8.0):
        m = H(5, s)
        sv.box((.04, rad * 2 + .02, .16 + rad), tuple(m @ V(0, y - G, .08 + rad / 2)), "bare_metal", turn_of(m), bevel=.003, colour=grey(.5))
sv.tube([H(5, 7.3) @ V(0, 2.18 - G, .16), H(5, 7.3) @ V(0, 1.02, .16), H(5, 7.3) @ V(0, .94, .26)], .022, "enamel", seg=8, colour=worn("#5d6a62", 2, .75, 1.12, 2))
# A hose on its reel by the tap.
m = H(5, 6.55, G, 0)
q = lambda x, y, z: tuple(m @ V(x, y, z))
e = turn_of(m)
zout = m.to_3x3() @ V(0, 0, 1)
hose = r.part("hose_reel", *on(m, (0, 1.25, 0)), smooth_angle=50, lm=1.3, touch=dict(sounds=["rubber_0", "drip_1"], volume=.35))
hose.box((.12, .34, .05), (0, 0, .025), "enamel", bevel=.008, colour=drab)
hose.tube([(0, 0, .04), (0, 0, .34)], .028, "bare_metal", seg=12)
for z in (.10, .32):
    hose.tube([(.30 * cos(TAU * i / 28), .30 * sin(TAU * i / 28), z) for i in range(29)], .014, "enamel", seg=8, _smooth=True, colour=worn(ORANGE, 6, .7, 1.1, z))
    for i in range(4):
        a = TAU * i / 4 + .4
        hose.tube([(.03 * cos(a), .03 * sin(a), z), (.30 * cos(a), .30 * sin(a), z)], .009, "enamel", seg=6, colour=worn(ORANGE, 6, .7, 1.1, z))
for rr in (.222,):
    hose.tube([(rr * cos(t), rr * sin(t), .13 + .16 * i / 48) for i, t in enumerate(TAU * i / 12 for i in range(49))], .0165, "tyre", seg=5, _smooth=True, colour="#3f6f63")
hose.lathe([(.205, .115), (.205, .30)], (0, 0, 0), "tyre", 24, stand((0, 0, 1)), caps=False, colour="#2f554c")
hose.curve([(.222, .02, .295), (.225, -.40, .26), (.20, -.95, .22), (.05, -1.18, .30), (-.25, -1.222, .50), (-.05, -1.222, .85), (.35, -1.222, .72), (.62, -1.222, .98)], .0165, "tyre", seg=7, steps=5, colour="#3f6f63")
noz = r.part("hose_nozzle", *on(m, (.70, .034, 1.06), (90, 48, 0)), smooth_angle=45, turned=True, loose=True, grab=dict(name="Hose", mass=.5, tags_out=["Water", "Wet"], pour=dict(lip=[0, .16, 0], tags=["Water", "Wet"]), tip=[0, .20, 0], radius=.08, sounds=["rubber_1", "tap_turns"], volume=.4))
noz.lathe([(.017, -.08), (.020, -.075), (.020, -.02), (.026, -.015), (.026, .035), (.018, .045), (.013, .13), (.019, .15), (.019, .160), (.011, .160), (.009, .12)], (0, 0, 0), "brass_dull", 18, caps=False)
noz.lathe([(.027, -.010), (.029, -.005), (.029, .025), (.027, .030)], (0, 0, 0), "moulded", 14, caps=False, colour=ORANGE)
# Racks along the left wall: tyres, jerrycans, a box of filters, coils.
KM = H(5, 3.55, G, .05)
rk = r.part("garage_rack", *on(KM, (0, 0, 0)), solid=True, smooth_angle=36, lm=1.2)
KW, KD = 2.5, .60
for x in (-KW / 2, 0, KW / 2):
    for z in (.03, KD):
        rk.box((.045, 2.15, .045), (x, 1.075, z), "enamel", bevel=.005, colour=worn("#4c5751", 2, .75, 1.12, x))
        rk.box((.10, .008, .10), (x, .004, z), "enamel", bevel=0, colour=INK)
        for i in range(13):                      # the row of slots that its shelves hook into
            if min(abs(.16 + i * .15 - y) for y in (.28, 1.02, 1.72)) > .10:
                rk.card(.012, .038, (x, .16 + i * .15, z + (.0255 if z > .1 else -.0255)), "moulded", (0, 0 if z > .1 else 180, 0), colour="#0b0d0c") if z > .1 else None
for s in (-1, 1):                                # each half braced behind, and both ends
    for a, b_ in (((.05, .34), (.95, .96)), ((.95, .34), (.05, .96)), ((.05, 1.10), (.95, 1.66)), ((.95, 1.10), (.05, 1.66))):
        rk.tube([(s * a[0] * KW / 2, a[1], .012 + .008 * (a[0] > .5)), (s * b_[0] * KW / 2, b_[1], .012 + .008 * (a[0] > .5))], .007, "enamel", seg=4, colour="#39423e")
    for y0, y1, z0, z1 in ((.40, .92, .05, KD - .02), (1.12, 1.62, KD - .02, .05)):
        rk.tube([(s * KW / 2, y0, z0), (s * KW / 2, y1, z1)], .009, "enamel", seg=4, colour="#39423e")
for y in (.28, 1.02, 1.72):
    for z in (.03, KD):
        rk.box((KW, .07, .030), (0, y - .035, z), "enamel", bevel=.004, colour=worn(ORANGE, 2, .6, 1.02, y))
        if z > .1:                               # the plates that hook in, a bolt in each, and what a shelf may carry
            for x in (-KW / 2 + .034, -.045, .045, KW / 2 - .034):
                rk.box((.040, .110, .006), (x, y - .040, z + .0225), "enamel", bevel=.0015, colour=worn(ORANGE, 5, .55, .95, x))
                rk.lathe([(.0085, 0), (.0085, .0055), (0, .0065)], (x, y - .018, z + .0255), "bare_metal", 6, stand((0, 0, 1)), caps=False, facets=True, colour=grey(.75))
            rk.card(.17, .042, (-KW / 4, y - .036, z + .0165), "moulded", colour="#cfc9b4")
            for j, w_ in enumerate((.12, .09)):
                rk.card(w_, .007, (-KW / 4 - .015 + .015 * j * -1, y - .028 - j * .015, z + .0185), "moulded", colour="#1d2221")
    for i in range(4):
        rk.box((KW - .02, .022, .130), (0, y + .011, .10 + i * .143), "enamel", bevel=.003, colour=worn("#86704f", 2, .65, 1.1, y * 9 + i))


def tyre_(p, m, rad, wide, tone=1.0, seg=26, blocks=0):
    """m: its middle, y along its axle."""
    c, e = tuple(m.translation), turn_of(m)
    w = wide / 2
    p.lathe([(rad * .62, -w * .8), (rad * .68, -w), (rad * .88, -w * 1.04), (rad, -w * .72), (rad, w * .72), (rad * .88, w * 1.04), (rad * .68, w), (rad * .62, w * .8), (rad * .62, -w * .8)], c, "tyre", seg, e, caps=False, colour=worn(grey(.42 * tone), 4, .75, 1.2, rad))
    for i in range(blocks):
        a = TAU * i / blocks
        for s in (-1, 1):
            q_ = m @ V(cos(a + s * .06) * rad * 1.004, s * w * .40, sin(a + s * .06) * rad * 1.004)
            p.box((.024, w * .62, TAU * rad / blocks * .62), tuple(q_), "tyre", turn_of(m @ Matrix.Rotation(-a, 4, "Y") @ Matrix.Rotation(s * .35, 4, "X")), bevel=0, colour=grey(.36 * tone))


for i in range(5):                               # upright in the rack, side by side
    tyre_(rk, place((-1.10 + i * .225, .302 + .325, .32), (0, 0, 90)), .325, .20, 1, 15)
for i, c in enumerate(("#5b6352", ORANGE, "#5b6352", "#39423e")):
    jerry(rk, place((.22 + i * .235, .302, .30), (0, 86 + 3 * i, 0)), worn(c, 4, .7, 1.1, i))
own = Random(3)
for k, (x, y, w, h, d, yw, c, mt) in enumerate(((-.98, 1.042, .42, .30, .40, 4, None, "carton"), (-.50, 1.042, .36, .22, .34, -5, None, "carton"), (-.52, 1.262, .30, .18, .30, 9, None, "carton"), (.36, 1.042, .52, .26, .42, 2, "#4a5550", "enamel"), (.92, 1.042, .34, .34, .40, -4, "#8a6a42", "enamel"), (-.80, 1.742, .70, .20, .42, 3, "#5a655c", "enamel"), (.85, 1.742, .50, .30, .42, 5, None, "carton"))):
    mm = place((x, y + h / 2, .33), (0, yw, 0))
    if k == 6:                                   # that one is open, with rags and a hose in it
        for sx, sz, w_, d_ in ((0, 1, w, .006), (0, -1, w, .006), (1, 0, .006, d - .013), (-1, 0, .006, d - .013)):
            rk.box((w_, h, d_), tuple(mm @ V(sx * (w / 2 - .003), 0, sz * (d / 2 - .003))), "carton", turn_of(mm), bevel=0)
            fl_ = mm @ place((sx * (w / 2 - .002), h / 2, sz * (d / 2 - .002)), (sz * 52, 0, -sx * 40))
            rk.box((.13 if sx else w - .01, .005, d - .01 if sx else .13), tuple(fl_ @ V(sx * .064, .002, sz * .064)), "carton", turn_of(fl_), bevel=0)
        rk.box((w - .02, .01, d - .02), tuple(mm @ V(0, -h / 2 + .012, 0)), "carton", turn_of(mm), bevel=0)
        for j, (px_, pz_, c_) in enumerate(((-.10, .04, "#b9895a"), (.08, -.05, "#5f7f78"), (.12, .09, "#8a3f22"))):
            rk.ball(.115, tuple(mm @ V(px_, .065 + .015 * j, pz_)), "wool", (1.1, .62, .9), 10, rough=.45, colour=c_)
        continue
    rk.box((w, h, d), (x, y + h / 2, .33), mt, (0, yw, 0), bevel=.006, colour=worn(c, 4, .75, 1.1, k) if c else grey(1))
    if mt == "carton":
        rk.box((.05, .002, d + .004), tuple(mm @ V(0, h / 2 + .0005, 0)), "moulded", turn_of(mm), bevel=0, colour="#c9a878")
        rk.box((.05, .10, .003), tuple(mm @ V(0, h / 2 - .05, d / 2 + .001)), "moulded", turn_of(mm), bevel=0, colour="#c9a878")
    else:
        for s in (-1, 1):
            rk.box((.05, .06, .012), tuple(mm @ V(s * w * .3, h * .28, d / 2 + .005)), "bare_metal", turn_of(mm), bevel=.002)
sticker(rk, 5, place((.36, 1.17, .33), (0, 2, 0)) @ Matrix.Translation((0, 0, .211)), .16, 4)
sticker(rk, 4, place((-.80, 1.842, .33), (0, 3, 0)) @ Matrix.Translation((.2, 0, .211)), .13, -4)
for j in range(4):                               # a coil of tow rope
    rk.tube([(.02 + (.19 - .004 * j) * cos(TAU * i / 16), 1.768 + j * .046, .33 + (.19 - .004 * j) * sin(TAU * i / 16)) for i in range(17)], .024, "wool", seg=5, _smooth=True, colour=times("#a88a5a", 1.5))
rub_edges(rk, "enamel")
# Tyres on the floor in a heap, a drum, cones, a box that burns.
hp = r.part("tyre_heap", *on(H(5, 1.25, G, .80), (0, 0, 0)), solid=True, smooth_angle=40, seat=dict(at_local=[0, .70, 0], text="Sit"), touch=dict(sounds=["rubber_0"], volume=.4))
for i in range(3):
    tyre_(hp, place((.02 * sin(i * 2), .115 + i * .225, .02 * cos(i * 3)), (0, i * 40, 0)), .41, .22, 1, 18, 9)
tyre_(hp, place((.52, .37, .16), (0, -30, 78)), .38, .20, .9, 18, 0)
dm = r.part("oil_drum", *on(H(4, 1.15, G, .60), (0, 0, 0), (0, 20, 0)), solid=True, smooth_angle=36, touch=dict(sounds=["pail_0", "pail_3"], volume=.5))
dc = low("#3f6a60", 3)
dm.lathe([(.27, .010), (.290, .0), (.296, .012), (.285, .025), (.285, .28), (.297, .295), (.285, .31), (.285, .57), (.297, .585), (.285, .60), (.285, .855), (.296, .868), (.290, .880), (.272, .872), (.270, .860), (0, .860)], (0, 0, 0), "enamel", 22, caps=False, colour=worn("#3f6a60", 4, .65, 1.12, 3))
for x, z, k in ((.17, 0, .032), (-.18, .04, .020)):
    dm.lathe([(k, .858), (k, .872), (k * .7, .876), (0, .876)], (x, 0, z), "bare_metal", 14, caps=False)
for k, (x, z, a) in enumerate(((-3.6, 14.3, 0),)):
    c = r.part("cone", (x, G + .001, z), (0, a, 0), smooth_angle=50, turned=True, loose=True, grab=dict(name="Cone", mass=.6, sounds=["rubber_0", "rubber_1"], volume=.4, home_after=120))
    c.loft([[(x_ * k_, y, z_ * k_) for x_, z_ in corners(.30, .30, .05, 3)] for y, k_ in ((0, 1), (.018, 1), (.026, .93))], "tyre", soft=False, colour=grey(.4))
    for r0, r1, y0, y1, cc in ((.115, .092, .024, .15, ORANGE), (.0925, .072, .15, .26, CREAM), (.0715, .050, .26, .38, ORANGE), (.0505, .034, .38, .47, CREAM), (.0335, .024, .47, .52, ORANGE)):
        c.lathe([(r0, y0), (r1, y1)], (0, 0, 0), "moulded", 16, caps=False, colour=worn(cc, 6, .75, 1.08, k))
    c.lathe([(.024, .52), (.018, .523), (.016, .47)], (0, 0, 0), "moulded", 16, caps=False, colour=times(ORANGE, .6))
BXM = H(4, 2.35, G, .62)
bx = r.part("packing_crate", *on(BXM, (0, 0, 0), (0, 14, 0)), solid=True, smooth_angle=30, touch=dict(sounds=["wood_0", "wood_3"], volume=.4))
for y in range(4):
    for s in (-1, 1):
        bx.box((.848, .148, .020), (0, .09 + y * .155, s * .33), "enamel", bevel=.004, colour=worn("#94744c", 3, .7, 1.12, y * 3 + s))
        bx.box((.020, .148, .64), (s * .42, .09 + y * .155, 0), "enamel", bevel=.004, colour=worn("#94744c", 3, .7, 1.12, y * 5 + s))
for s in (-1, 1):
    for s2 in (-1, 1):
        bx.box((.075, .64, .022), (s * .38, .325, s2 * .351), "enamel", bevel=.004, colour=worn("#7d6140", 3, .7, 1.12, s))
    bx.box((.826, .06, .018), (0, .06, s * .351), "enamel", bevel=.004, colour=worn("#7d6140", 3, .7, 1.12, s))
for i in range(4):
    bx.box((.90, .020, .165), (0, .655, -.262 + i * .175), "enamel", (0, (0, 0, 1.5, 0)[i], 0), bevel=.004, colour=worn("#94744c", 3, .7, 1.12, i * 7))
sticker(bx, 6, place((0, .32, .3425)), .26, -4)

# -- the motorbike ------------------------------------------------------------------------------------------------------------------------------------------------
LEAN = place((0, 0, 0), (0, 0, 7))               # on its stand
BK = BKM @ LEAN
bk = r.part("motorbike", *on(BK, (0, 0, 0)), smooth_angle=42, lm=1.6, seat=dict(at_local=[0, .80, -.26], text="Sit"), touch=dict(sounds=["metal_2", "rubber_1"], volume=.35))
WF, WB, WRD = V(0, .315, .76), V(0, .315, -.70), .315
sidew = stand((1, 0, 0))
shell_ = worn("#3a4643", 5, .85, 1.2, 2)
hot = worn(ORANGE, 5, .8, 1.08, 2)
iron = grey(.5)
for c, w in ((WF, .062), (WB, .088)):
    p_ = [(WRD - .070, -w * .80), (WRD - .035, -w), (WRD - .010, -w * .72), (WRD, -w * .28), (WRD, w * .28), (WRD - .010, w * .72), (WRD - .035, w), (WRD - .070, w * .80)]
    bk.lathe(p_, tuple(c), "tyre", 24, sidew, caps=False, colour=worn(grey(.40), 5, .8, 1.2, w))
    bk.lathe([(WRD - .072, -w * .80), (WRD - .092, -w * .55), (WRD - .092, w * .55), (WRD - .072, w * .80)], tuple(c), "bare_metal", 26, sidew, caps=False, colour=iron)
    for i in range(5):                           # spokes in pairs
        a = TAU * i / 5 + (.2 if w > .07 else 0)
        for s in (-1, 1):
            o = V(0, cos(a + s * .10), sin(a + s * .10))
            bk.tube([c + V(s * .012, 0, 0) + V(0, cos(a), sin(a)) * .045, c + V(s * .008, 0, 0) + o * (WRD - .088)], [.015, .012], "enamel", seg=6, colour=INK)
    bk.lathe([(.05, -.055), (.055, -.045), (.055, .045), (.05, .055), (0, .055)], tuple(c), "bare_metal", 20, sidew, caps=True, colour=iron)
    bk.tube([c - V(.115, 0, 0), c + V(.115, 0, 0)], .013, "bare_metal", seg=10, colour=grey(.8))
    for x in ((-.070, .070) if w < .07 else (.085,)):
        bk.lathe([(.088, -.003), (.135, -.003), (.135, .003), (.088, .003), (.088, -.003)], tuple(c + V(x, 0, 0)), "bare_metal", 22, sidew, caps=False, colour=grey(.95))
        bk.lathe([(.05, -.0014), (.088, -.0014), (.088, .0014), (.05, .0014), (.05, -.0014)], tuple(c + V(x, 0, 0)), "enamel", 20, sidew, caps=False, colour=INK)      # its carrier, which has a thickness: two bare rings back to back flickered
        bk.box((.045, .055, .085), tuple(c + V(x, .098, -.075 if w < .07 else .085)), "enamel", (-38 if w < .07 else 38, 0, 0), bevel=.010, colour=hot)
HEAD = V(0, .90, .43)
up_ = (HEAD - V(0, .315, .72)).normalized()
for s in (-1, 1):                                # fork, bars, grips, levers, mirrors
    foot = V(s * .098, .30, .745)
    top = V(s * .098, .985, .405)
    bk.tube([foot, foot.lerp(top, .46)], [.029, .027], "enamel", seg=14, colour=shell_)
    bk.tube([foot.lerp(top, .44), top], .020, "bare_metal", seg=14, colour=grey(1.1))
    bk.box((.05, .06, .05), tuple(foot), "enamel", bevel=.012, colour=shell_)
    bk.tube([V(s * .05, 1.015, .395), V(s * .16, 1.035, .37), V(s * .34, 1.03, .28)], .0125, "bare_metal", seg=10, _smooth=True, colour=grey(.5))
    bk.tube([V(s * .245, 1.034, .330), V(s * .375, 1.028, .262)], .0185, "tyre", seg=12, ends="round", colour=grey(.35))
    bk.box((.045, .036, .036), (s * .215, 1.034, .345), "moulded", (0, s * 27, 0), bevel=.006, colour=INK)
    bk.tube([V(s * .215, 1.030, .370), V(s * .27, 1.022, .372), V(s * .37, 1.012, .322)], [.0065, .006, .0045], "bare_metal", seg=6)
    bk.tube([V(s * .20, 1.045, .345), V(s * .27, 1.16, .33)], .0055, "bare_metal", seg=6)
    bk.lathe([(.0, -.012), (.045, -.010), (.052, .0), (.050, .006)], (s * .29, 1.185, .325), "enamel", 20, stand((0, .08, -1)), caps=False, scale=(1.25, 1, .8), colour=shell_)
    bk.lathe([(.049, .004), (0, .0045)], (s * .29, 1.185, .325), "bare_metal", 20, stand((0, .08, -1)), caps=False, scale=(1.25, 1, .8), colour=grey(1.3))
for q_, t_ in ((.62, .034), (.98, .026)):        # what holds the fork together
    c = V(0, .30, .745).lerp(V(0, .985, .405), q_)
    bk.box((.26, t_, .075), tuple(c), "enamel", (-26, 0, 0), bevel=.012, colour=shell_)
bk.tube([V(0, .30, .745).lerp(V(0, .985, .405), .58) - V(0, 0, .045), V(0, .985, .405) - V(0, 0, .035)], .030, "bare_metal", seg=12, colour=iron)
# The lamp: a ring of light round a dark glass, with a small plate over it.
LMP = V(0, .845, .565)
bk.lathe([(.0, -.095), (.05, -.085), (.088, -.045), (.098, .0), (.098, .018), (.090, .022)], tuple(LMP), "enamel", 28, stand((0, -.06, 1)), caps=False, colour=shell_)
bk.lathe([(.052, .022), (0, .030)], tuple(LMP), "moulded", 24, stand((0, -.06, 1)), caps=False, colour="#10201d")
bk.loft([[(x, y, z) for x, y, z in ((-.10 * w, y, z - .015), (0, y, z), (.10 * w, y, z - .015), (.10 * w, y - .004, z - .022), (0, y - .006, z - .008), (-.10 * w, y - .004, z - .022))] for y, z, w in ((.935, .585, .95), (1.02, .545, 1.0), (1.09, .495, .75))], "glass_green")
bl = r.part("motorbike_lamp", *on(BK, tuple(LMP)), smooth_angle=60, lamp=dict(bulb="phosphor", light=dict(at=[0, 0, .30], colour="#a8ffe0", power=1.5, reach=4.5), tough=True, handle=.24))
bl.lathe([(.090, .021), (.072, .031), (.054, .024)], (0, 0, 0), "phosphor", 28, stand((0, -.06, 1)), caps=False)
bk.box((.17, .018, .016), (0, .835, -.765), "sodium", bevel=.004)


def sect(w, y0, y1, z, k=.35, n=3):
    """A cross section with soft shoulders: w wide, from y0 to y1, at z."""
    h = y1 - y0
    return [(x, (y0 + y1) / 2 + y, z) for x, y in corners(w, h, min(w, h) * k, n)]


# The cell pack with its fins, the motor behind it, and the cowl where a tank of petrol was.
bk.loft([sect(.20, .28, .62, .37, .15, 2), sect(.25, .235, .645, .345, .12, 2), sect(.25, .235, .645, -.10, .12, 2), sect(.21, .26, .62, -.125, .15, 2)], "enamel", soft=False, colour=shell_)
for i in range(7):
    y = .275 + i * .055
    for s in (-1, 1):
        bk.box((.016, .020, .42), (s * .129, y, .122), "bare_metal", bevel=.003, colour=grey(.6))
bk.box((.262, .056, .20), (0, .624, .12), "enamel", bevel=.008, colour=hot)
bk.lathe([(.10, -.145), (.118, -.135), (.118, .135), (.10, .145), (.05, .150), (0, .150)], (0, .345, -.20), "bare_metal", 28, sidew, caps=True, colour=grey(.62))
for i in range(6):
    a = TAU * i / 6
    bolt(bk, (.146, .345 + .085 * cos(a), -.20 + .085 * sin(a)), (1, 0, 0), .009, washer=False)
bk.lathe([(.052, .150), (.056, .152), (.056, .164), (.052, .166), (0, .166)], (0, .345, -.20), "bare_metal", 20, stand((-1, 0, 0)), caps=False, colour=grey(.9))
bk.loft([sect(.10, .76, .87, .47, .45), sect(.20, .725, .915, .42, .42), sect(.275, .70, .945, .26, .40), sect(.27, .70, .94, .08, .40), sect(.215, .71, .885, -.08, .42), sect(.165, .72, .835, -.20, .42), sect(.13, .73, .81, -.23, .42)], "enamel", colour=hot)
bk.loft([[(x * 1.004, y + .002, z) for x, y, z in sect(.06, .905, .950, .30, .4)], [(x, y + .003, z) for x, y, z in sect(.06, .905, .948, .10, .4)], [(x, y + .004, z) for x, y, z in sect(.05, .84, .895, -.06, .4)]], "enamel", colour=INK)
bk.lathe([(.030, 0), (.030, .008), (.024, .012), (0, .012)], (0, .945, .20), "bare_metal", 20, caps=False)
# Frame, seat, tail.
for s in (-1, 1):
    bk.tube([V(0, .86, .43), V(s * .10, .70, .30), V(s * .125, .665, -.10), V(s * .105, .74, -.42), V(s * .07, .805, -.70)], .0165, "enamel", seg=10, colour=INK)
    bk.tube([V(0, .72, .50), V(s * .10, .40, .40), V(s * .105, .225, .30), V(s * .105, .215, -.18), V(s * .11, .42, -.30), V(s * .115, .70, -.22)], .0165, "enamel", seg=10, colour=INK)
    bk.tube([V(s * .125, .38, -.28), V(s * .13, .37, -.45), V(s * .118, .315, -.70)], [.032, .030, .026], "enamel", seg=10, colour=shell_)
    bk.box((.022, .05, .075), (s * .125, .315, -.715), "bare_metal", bevel=.006, colour=grey(.7))
    bk.tube([V(s * .12, .30, -.12), V(s * .235, .295, -.14)], .012, "tyre", seg=10, colour=grey(.4), ends="round")
    bk.box((.05, .10, .014), (s * .130, .31, -.055), "bare_metal", (18, 0, 0), bevel=.004, colour=grey(.6))
bk.loft([sect(.13, .765, .835, -.12, .45), sect(.21, .755, .850, -.20, .45), sect(.255, .755, .845, -.34, .45), sect(.24, .775, .865, -.52, .45), sect(.19, .81, .905, -.68, .45), sect(.12, .84, .900, -.755, .45)], "hide", colour=worn("#7d3f22", 5, .8, 1.12, 1))
for z in (-.30, -.37, -.44, -.51, -.58):         # what it is sewn with
    k = (z + .2) / -.48
    w, y = lerp(.212, .205, k) * 1.0, lerp(.847, .888, k)
    bk.tube([(-w * .44, y - .028, z), (-w * .30, y - .004 + .004, z), (0, y + .006, z), (w * .30, y, z), (w * .44, y - .028, z)], .0045, "hide", seg=5, colour="#4a2414")
bk.loft([sect(.12, .745, .785, -.30, .4), sect(.19, .76, .805, -.50, .4), sect(.15, .81, .845, -.73, .4), sect(.10, .83, .85, -.765, .4)], "enamel", colour=shell_)
bk.tube([V(0, .44, -.24), V(0, .66, -.36)], .034, "bare_metal", seg=12, colour=grey(.9))        # the spring
for i in range(6):
    c = V(0, .455, -.248).lerp(V(0, .645, -.352), i / 5)
    bk.lathe([(.036, -.008), (.047, -.004), (.047, .004), (.036, .008)], tuple(c), "enamel", 16, stand((0, .22, -.12)), caps=False, colour=hot)
bk.sheet(lambda u, v: V((u - .5) * .15, .315 + (WRD + .028) * sin(lerp(.35, 1.75, v)), -.70 + (WRD + .028) * cos(lerp(.35, 1.75, v) + 0) * 1.0), 4, 9, "enamel", thick=.005, colour=shell_, both=False)
bk.sheet(lambda u, v: V((u - .5) * .13, .315 + (WRD + .024) * sin(lerp(.9, 2.5, v)), .76 + (WRD + .024) * cos(lerp(.9, 2.5, v))), 4, 9, "enamel", thick=.005, colour=shell_)
for s in (-1, 1):
    bk.tube([V(s * .070, .315 + (WRD + .02) * sin(1.75), .76 + (WRD + .02) * cos(1.75)), V(s * .092, .52, .66)], .007, "bare_metal", seg=6)
    bk.tube([V(s * .066, .315 + (WRD + .02) * sin(1.2), -.70 + (WRD + .02) * cos(1.2)), V(s * .10, .78, -.60)], .007, "bare_metal", seg=6)
cha = [(-.137, .345 + .058 * cos(a), -.20 + .058 * sin(a)) for a in [math.pi * i / 8 for i in range(9)]] + [(-.137, .315 + .085 * cos(a), -.70 + .085 * sin(a)) for a in [math.pi + math.pi * i / 10 for i in range(11)]]
bk.tube([*cha, cha[0]], .0085, "bare_metal", seg=5, colour=grey(.45))
bk.lathe([(.05, -.004), (.088, -.004), (.088, .004), (.05, .004)], (-.137, .315, -.70), "bare_metal", 24, sidew, caps=True, colour=grey(.7))
bk.tube([V(-.10, .24, -.10), V(-.24, -.012 + .030, -.06)], .012, "bare_metal", seg=8, colour=iron)  # the stand
bk.box((.06, .010, .05), (-.245, .018 - .010, -.06), "bare_metal", (0, 0, 7), bevel=.003, colour=iron)
sticker(bk, 1, place((.137, .826, .17), (0, 90, 0)) @ Matrix.Translation((0, 0, .001)), .10, 0)
rub_edges(bk, "enamel")

# -- round the tank -------------------------------------------------------------------------------------------------------------------------------------------------
TR = place(tuple(TM @ V(3.15, 0, 1.25)), (0, turn_of(TM)[1] - 74, 0))
tr = r.part("tool_trolley", *on(TR, (0, 0, 0)), finest=.017, solid=True, smooth_angle=36, lm=1.3)
red = worn("#b5602a", 4, .72, 1.1, 1)
tr.box((.70, .62, .42), (0, .47, 0), "enamel", bevel=.010, colour=red)
tr.box((.74, .035, .46), (0, .80, 0), "enamel", bevel=.008, colour=worn(INK, 4, .8, 1.3, 1))
tr.box((.70, .05, .42), (0, .135, 0), "enamel", bevel=.006, colour=worn(INK, 4, .8, 1.3, 2))
for x in (-.30, .30):
    for z in (-.17, .17):
        tr.lathe([(.012, -.014), (.050, -.014), (.056, -.008), (.056, .008), (.050, .014), (.012, .014)], (x, .056, z), "tyre", 18, (0, 0, 90), colour=grey(.4))
        tr.box((.045, .055, .045), (x, .092, z), "bare_metal", bevel=.005, colour=grey(.6))
tr.tube([(-.37, .70, -.17), (-.44, .76, -.17), (-.44, .76, .17), (-.37, .70, .17)], .013, "bare_metal", seg=10)
for i, (y, h) in enumerate(((.695, .10), (.585, .10), (.445, .155), (.265, .185))):
    if i == 1:
        continue
    tr.box((.66, h - .010, .014), (0, y, .214), "enamel", bevel=.004, colour=red)
    tr.box((.60, .016, .018), (0, y + h / 2 - .022, .224), "bare_metal", bevel=.004, colour=grey(.8))
td = r.part("trolley_drawer", *on(TR, (0, .585, .214)), smooth_angle=36, turned=True, loose=True, hinge=dict(slide=[0, 0, .28], seconds=.6, text="Drawer", sound="cabinet_1", shuts="cabinet_0"))
td.box((.66, .090, .014), (0, 0, 0), "enamel", bevel=.004, colour=red)
td.box((.60, .016, .018), (0, .028, .010), "bare_metal", bevel=.004, colour=grey(.8))
td.box((.62, .005, .36), (0, -.036, -.185), "enamel", bevel=0, colour=INK)
for x in (-.308, .308):
    td.box((.005, .06, .36), (x, -.010, -.185), "enamel", bevel=0, colour=INK)
for i in range(9):                               # sockets, by size
    k = .010 + .0016 * i
    td.lathe([(k * .7, 0), (k, 0), (k, .032), (k * .6, .032), (k * .6, .018), (0, .018)], (-.26 + i * .058 + .0006 * i * i, -.033, -.09), "bare_metal", 8, caps=False, colour=grey(.9))
td.tube([(-.24, -.022, -.20), (.10, -.022, -.22)], [.009, .011], "bare_metal", seg=8, colour=grey(.8))
td.lathe([(.018, -.010), (.018, .010)], (-.24, -.022, -.20), "bare_metal", 14)
td.tube([(.06, -.022, -.28), (.26, -.022, -.26)], .009, "moulded", seg=8, colour=ORANGE)
for i, (x, z, c) in enumerate(((-.22, .05, CREAM), (.24, -.10, "#4f8f80"))):       # cans and rags on it
    with finely(tr, .0165):
        tr.lathe([(.0350, .818), (.0365, .8195), (.0365, .9400), (.0345, .9440), (.0260, .9620), (.0225, .9640), (.0225, .9850), (.0205, .9880), (0, .9880)], (x, 0, z), "paint_gloss", 18, caps=False, colour=lambda q, c=c: rgb("#8f9490") if .9395 < q[1] < .9625 else rgb(glaze(c)) if q[1] < .94 else rgb(INK))
tr.sheet(lambda u, v: V(.06 + (u - .5) * .26 + .02 * n3((v * 3, 0, 0), 1), .823 + .018 * abs(n3((u * 4, v * 4, 7), 1.2, 3)), .02 + (v - .5) * .24), 8, 7, "wool", thick=.004, colour="#b9895a")
with finely(tr, .0135):
    cup(tr, (.28, .8175, .13), .09, .04, 40, "#26140b", glaze("#c9742c"), rim="#e4ddca")
sl = r.part("sledge", *on(TR, (.42, .44, .12), (0, 0, 12)), smooth_angle=40, turned=True, loose=True, grab=dict(name="Sledgehammer", mass=4, tags_out=["Weapon", "Damage", "DamageBlunt"], tip=[0, .40, 0], radius=.14, sounds=["wood_1", "metal_3"], volume=.55))
sl.tube([(0, -.42, 0), (0, -.10, 0), (0, .44, 0)], [.018, .015, .016], "enamel", seg=10, ends="round", colour=wood)
sl.loft([[(x * k, .395 + y * k, z) for x, y in corners(.075, .075, .022, 2)] for z, k in ((-.095, .88), (-.085, 1), (-.045, .92), (.045, .92), (.085, 1), (.095, .88))], "bare_metal", soft=False, colour=grey(.55))
# The two skirts that are off, against a post; the board she lies on; a lamp on three legs; a jack; blocks.
px, pz = POSTS[0]
d = (TM @ V(2.6, 0, .1) - V(px, G, pz))
yw = yaw_of(d) - 14
for k, (off, ln, yy) in enumerate(((.0, 17, 0), (.075, 19, 5))):
    m = place((px, G, pz), (0, yw + yy, 0)) @ Matrix.Translation((.10 - .12 * k, .010, .62 + off)) @ Matrix.Rotation(math.radians(-ln), 4, "X")
    t = r.part("loose_skirts", *on(m, (0, 0, 0)), solid=True, smooth_angle=32, touch=dict(sounds=["metal_3", "metal_0"], volume=.5)) if k == 0 else t
    first = m if k == 0 else first
    m = first.inverted() @ m
    e = turn_of(m)
    q3 = lambda x, y, z: tuple(m @ V(x, y, z))
    zo = m.to_3x3() @ V(0, 0, 1)
    tone = worn(grey(1.15), 1.1, .84, 1.12, k, MUD, 0, .8)
    plate(t, [q3(-.505, .0, .0), q3(.505, .0, .0), q3(.505, .65, .0), q3(-.505, .65, .0)], .055 if k == 0 else .026, "armour", .009, colour=tone, out=zo)
    for x in (-.35, .35):
        t.box((.15, .075, .022), q3(x, .59, .009), "armour", e, bevel=.004, colour=tone)
        for dx in (-.045, .045):
            t.lathe([(.012, .0), (0, .0)], q3(x + dx, .59, .0205), "moulded", 10, stand(zo), caps=False, colour="#0a0b0b")
    rub_edges(t, "armour")
CM = place(tuple(TM @ V(2.45, 0, -.35)), (0, turn_of(TM)[1] + 8, 0))
cr = tr
CI = TR.inverted() @ CM
ce = turn_of(CI)
cq = lambda x, y, z: tuple(CI @ V(x, y, z))
cr.box((.44, .030, .98), cq(0, .085, 0), "enamel", ce, bevel=.012, colour=worn("#94744c", 4, .7, 1.12, 1))
cr.box((.40, .035, .60), cq(0, .115, .12), "hide", ce, bevel=.014, segments=2, colour=worn("#3a3d3e", 4, .8, 1.3, 1))
cr.box((.30, .055, .17), cq(0, .125, -.34), "hide", ce, bevel=.024, segments=2, colour=worn("#7d3f22", 4, .8, 1.1, 1))
for x in (-.17, .17):
    for z in (-.40, 0, .40):
        cr.lathe([(.008, -.010), (.030, -.010), (.034, 0), (.030, .010), (.008, .010)], cq(x, .035, z), "tyre", 14, stand(CI.to_3x3() @ V(cos(z), 0, sin(z))), caps=False, colour=grey(.4))
        cr.box((.03, .03, .03), cq(x, .062, z), "bare_metal", ce, bevel=0)
LM = place(tuple(TM @ V(3.25, 0, -1.05)), (0, turn_of(TM)[1] - 90 - 24, 0))
wl = r.part("work_lamp", *on(LM, (0, 0, 0)), smooth_angle=45, lamp=dict(bulb="phosphor", light=dict(at=[0, 1.1, .5], colour="#c4ffe8", power=2.0, reach=4.5), tough=True))
for i in range(3):
    a = TAU * i / 3 + .5
    wl.tube([(0, .62, 0), (.36 * sin(a), .012, .36 * cos(a))], .011, "enamel", seg=8, colour=hot)
    wl.lathe([(.016, 0), (.016, .02), (.012, .026)], (.36 * sin(a), 0, .36 * cos(a)), "tyre", 10, colour=grey(.35))
    wl.tube([(0, .34, 0), (.18 * sin(a), .315, .18 * cos(a))], .007, "bare_metal", seg=6)
wl.tube([(0, .32, 0), (0, 1.12, 0)], .013, "bare_metal", seg=10)
wl.lathe([(.026, .58), (.026, .66)], (0, 0, 0), "moulded", 14, colour=INK)
hm = place((0, 1.20, .02), (16, 0, 0))
q_ = lambda x, y, z: tuple(hm @ V(x, y, z))
wl.box((.34, .22, .06), q_(0, 0, 0), "enamel", turn_of(hm), bevel=.012, colour=INK)
wl.box((.29, .17, .008), q_(0, 0, .031), "phosphor", turn_of(hm), bevel=.002)
for x in (-.09, 0, .09):
    wl.box((.007, .19, .007), q_(x, 0, .042), "bare_metal", turn_of(hm), bevel=0)
wl.tube([q_(-.185, 0, 0), q_(-.185, -.15, 0), q_(.185, -.15, 0), q_(.185, 0, 0)], .008, "bare_metal", seg=7)
_l = LM.inverted()                               # its cable goes over the floor to a socket on the nearest column
_c, _d = V(POSTS[0][0], G, POSTS[0][1]), V(LM.translation.x - POSTS[0][0], 0, LM.translation.z - POSTS[0][1])
_w = lambda x, y, z: tuple(_l @ V(_c.x + x, G + y, _c.z + z))
cable(wl, [(0, 1.12, -.03), (.02, .6, -.05), (.03, .05, -.12), _w(.30, .010, _d.z * .72), _w(-.25, .010, _d.z * .50), _w(.12, .010, _d.z * .34), _w(.10, .06, .50), _w(.10, .30, .455)], .007, "#c4632a")
wl.box((.10, .13, .06), _w(.10, .36, .455), "enamel", turn_of(_l), bevel=.008, colour=INK)
JM = place(tuple(TM @ V(2.55, 0, 2.55)), (0, turn_of(TM)[1] - 60, 0))
jk = r.part("trolley_jack", *on(JM, (0, 0, 0)), smooth_angle=40, solid=True, touch=dict(sounds=["creak_1", "metal_1"], volume=.35))
for s in (-1, 1):
    plate(jk, [(s * .105, .04, -.30), (s * .105, .04, .32), (s * .105, .10, .32), (s * .105, .17, .05), (s * .105, .17, -.26), (s * .105, .12, -.32)], .012, "enamel", .003, colour=red, out=(s, 0, 0))
    jk.lathe([(.012, -.018), (.040, -.018), (.045, -.010), (.045, .010), (.040, .018), (.012, .018)], (s * .125, .045, .27), "bare_metal", 18, (0, 0, 90), colour=grey(.5))
    jk.lathe([(.008, -.012), (.032, -.012), (.032, .012), (.008, .012)], (s * .08, .032, -.29), "bare_metal", 14, (0, 0, 90), colour=grey(.5))
jk.box((.19, .10, .20), (0, .10, -.18), "enamel", bevel=.012, colour=red)
jk.tube([(0, .12, -.10), (0, .20, .24)], [.040, .030], "enamel", seg=10, colour=red)
jk.lathe([(.058, 0), (.062, .008), (.062, .026), (.050, .030), (0, .024)], (0, .215, .25), "tyre", 18, caps=False, colour=grey(.45))
jk.tube([(0, .14, -.28), (0, .30, -.42), (0, 1.02, -.86)], .017, "bare_metal", seg=10, colour=grey(.6))
jk.tube([(0, .86, -.762), (0, 1.02, -.86)], .023, "tyre", seg=10, colour=grey(.35), ends="round")
# A chain with a hook, from the beam over the engine.
hx, hz = -1.35, 24.42
ho = r.part("chain_hoist", (hx, hall_h(hx, hz) - .54, hz), swing=dict(limit=8, stiffness=9, damping=.7, push=10, sounds=["chain_0", "chain_1"], volume=.45, size=[.4, 1.7, .4], at_local=[0, -.95, 0]), smooth_angle=45)
ho.box((.30, .05, .16), (0, .0, 0), "enamel", bevel=.008, colour=red)
ho.lathe([(.10, -.10), (.13, -.09), (.13, .09), (.10, .10)], (0, -.18, 0), "enamel", 22, stand((0, 0, 1)), colour=red)
ho.box((.10, .10, .13), (0, -.06, 0), "bare_metal", bevel=.010, colour=grey(.5))
for x, n_ in ((-.02, 13), (.112, 19)):
    for i in range(n_):
        y = -.30 - i * .078
        a = (i % 2) * math.pi / 2
        ho.tube([(x + .022 * cos(t) * cos(a), y + .050 * sin(t), .022 * cos(t) * sin(a)) for t in [TAU * j / 4 + math.pi / 4 for j in range(5)]], .0070, "bare_metal", seg=4, _smooth=True, colour=grey(.55))
y = -.30 - 13 * .078
ho.lathe([(.022, -.05), (.026, -.04), (.026, .02), (.014, .035)], (-.02, y - .02, 0), "bare_metal", 14, colour=grey(.6))
ho.curve([(-.02, y - .06, 0), (-.02, y - .11, 0), (.028, y - .155, 0), (.018, y - .225, 0), (-.045, y - .235, 0), (-.085, y - .175, 0), (-.080, y - .145, 0)], [.013, .015, .018, .020, .018, .012, .006], "bare_metal", seg=10, steps=4, colour=grey(.6))

# Posters down here.
for k, s, y, w, t in ((0, 13.4, 1.62, .62, 1), (0, 14.25, 1.55, .62, 0)):
    m = H(k, s, G, .005)
    gt.card(w, w * 1.5, tuple(m @ V(0, y, 0)), "prints", turn_of(m @ Matrix.Rotation(math.radians(1.5 - 3 * t), 4, "Z")), uv_box=POSTER[t])
    r.spot("art", *on(m, (0, y, 0), (0, 0, 1.5 - 3 * t)), name=("garage ridge", "garage hare")[t], size=[w, w * 1.5], framed=False, title=("Sun over a ridge", "Hare in a helmet")[t])
# And bare concrete, for a painting: under the window, and in the far corner.
r.spot("art", *on(H(0, 8.6), (0, 1.55, 0)), name="under the window", size=[.9, 1.2])
r.spot("art", *on(H(4, 4.7), (0, 1.55, 0)), name="far corner", size=[.9, 1.2])


def lights():
    """What is baked down here: lamps, the street, and a little cold light where somebody works."""
    for (x, z, yw), k in zip(LAMPS, (2.4, 3.0, 2.2)):      # warm pools: at the foot of the stair, on the turret, by the ramp
        r.light((x, hall_h(x, z) - .62, z), "#ff9d42", k, 7.5, bulb=.3)
    q = RM @ V(0, SILL + 2.2, -RL - 5.4)
    r.light(tuple(q), "#ff8a30", 34, 26, kind="spot", rot=(14, turn_of(RM)[1], 0), angle=72, bulb=.6)
    q = RM @ V(0, SILL + 1.4, -RL + 1.1)
    r.light(tuple(q), "#ff9540", 2.6, 8, bulb=.5)
    q = LM @ V(0, 1.12, .35)
    r.light(tuple(q), "#c4ffe8", 2.6, 6, bulb=.2)
    q = BKM @ V(-1.2, 1.9, .8)
    r.light(tuple(q), "#ff5aa8", .9, 4.0, bulb=.5)
    q = OM @ V(-.5, 1.9, 1.3)
    r.light(tuple(q), "#c4ffe8", 1.6, 6, bulb=.2)
    q = TM @ V(-.60, 1.36, 2.3)                  # inside: the driver's, the commander's
    r.light(tuple(q), "#c4ffe8", .5, 1.6, bulb=.05)
    q = TM @ Matrix.Translation((0, 0, -.05)) @ Matrix.Rotation(math.radians(35), 4, "Y") @ V(.30, 2.26, -.45)
    r.light(tuple(q), "#c4ffe8", .6, 1.6, bulb=.05)
