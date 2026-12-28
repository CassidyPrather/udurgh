"""What stands in the middle of the commons for Christmas. When the season turns, make another of
these and name it in Assets/Udurgh/World/world.json; nothing else has to change.

The tree is built the way a noble fir grows: a trunk, tiers of boughs, twigs along each bough, and sprays of needles
along each twig. The textures come from Art/rooms/Winter/make_textures.py."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
from kit import Room, mix, place

import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from usagi import bunny, star

r = Room("Winter", seed=25)
r.rig["dressing"] = True
rng = r.random
r.mat("fir", "#ffffff", tex="needles_cut", cutout=.45, gloss=.2, wrap=.8, sway=.012, twosided=True, relief=False)
r.mat("bauble", "#ffffff", gloss=.9, metal=.75)
r.mat("fairy_warm", "#fff0cf", glow="#ffc56e", power=1.0, gloss=.4)
r.mat("star_gold", "#ffe2a0", glow="#ffb84a", power=.62, gloss=.5)
r.mat("plush", "#ffffff", tex="teddy", tile=.3, gloss=.05, wrap=.6)
r.mat("ceri_pink", "#ff9fc0", tex="cloth", tile=.4, gloss=.1, wrap=.6)
r.mat("paper", "#ffffff", gloss=.35)
r.mat("wrap", "#ffffff", tex="wrap_big", gloss=.4, relief=False)
r.mat("ribbon", "#ffffff", gloss=.7, twosided=True)
r.mat("skirt", "#7d1f2b", tex="cloth", tile=.8, gloss=.1, wrap=.6)
r.mat("bauble_glass", "#ffd9e4", shader="Glass", alpha=.42)
r.mat("burnt_ground", "#ffffff", tex="burnt", tile=.9, gloss=.05)
r.mat("charred", "#1d1917", tex="bark", tile=.35, gloss=.3)

UP = Vector((0, 1, 0))
smooth = lambda f: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, f)))
lerp = lambda a, b, f: a + (b - a) * f


def frame(d, up=UP, roll=0):
    """Right, up and along, for something that runs along d."""
    z = d.normalized()
    x = up.cross(z)
    x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0))
    y = z.cross(x)
    if roll:
        a = math.radians(roll)
        x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
    return x, y, z


def aim(d):
    """The turn that takes straight up to d."""
    d = d.normalized()
    return math.degrees(math.acos(max(-1, min(1, d.y)))), math.degrees(math.atan2(d.x, d.z)), 0


# -- the tree -----------------------------------------------------------------------------------------
BASE, LOW, TOP, WIDE = .44, 1.50, 9.02, 2.56
trunk_at = lambda y: Vector((.030 * math.sin(y * .9 + 1), y, .026 * math.sin(y * 1.1))) if y < 8.4 else Vector((.030 * math.sin(y * .9 + 1) * max(0, (9.4 - y)), y, .026 * math.sin(y * 1.1) * max(0, (9.4 - y))))
trunk_r = lambda y: .026 + .150 * max(0, 1 - y / 9.6) ** .9
reach = lambda h: .16 + WIDE * max(0, 1 - (h - LOW) / (TOP + .32 - LOW)) ** .90

wood = r.part("trunk", thin=True, lm=0, loose=True)
wood.tube([trunk_at(y) for y in (BASE, .7, 1, 1.4, 2, 2.8, 3.7, 4.7, 5.7, 6.7, 7.6, 8.4, 9.0, 9.52)],
          [trunk_r(BASE) * 1.12] + [trunk_r(y) for y in (.7, 1, 1.4, 2, 2.8, 3.7, 4.7, 5.7, 6.7, 7.6, 8.4, 9.0, 9.52)], "bark", seg=14)
t = r.part("tree", thin=True, lm=0, loose=True, burn=dict(takes=34, burnt="tree_burnt", also=(goes := ["trunk", "tree_lights", "garlands", "baubles"]), flame=2.4, damp=90, size=[4.2, 4.4, 4.2], at_local=[0, 2.8, 0]))
BRANCH, HAND, ROD, BENT = (0, 0, .5, 1), (.5, .5, .5, .5), (.5, 0, .25, .5), (.75, 0, .25, .5)


def spray(at, d, length, cell, light, roll=0, wide=None, droop=.12, roof=.10, nv=2, up=UP):
    """A card of needles growing from at towards d. It arches along its length and falls away to either side."""
    x, y, z = frame(d, up, roll)
    w = wide or length * (.5 if cell == BRANCH else 1.0 if cell == HAND else .34)
    warm, k = rng.uniform(-.05, .05), rng.uniform(.90, 1.0)
    a, b = light

    def tint(co):
        f = lerp(a, b, max(0, min(1, (co - at).dot(z) / length))) * k
        return min(1, f * (1 + warm)), min(1, f), min(1, f * (1 - warm))

    t.sheet(lambda u, v: at + x * ((u - .5) * w) + z * (length * v) - y * (droop * length * v * v + abs(u - .5) * 2 * roof * w),
            2, nv if length > .30 and at.y < 5.4 else 1, "fir", colour=tint, sway=lambda co: .25 + .75 * max(0, min(1, (co - at).length / length)), uv_scale=cell[2:], uv_at=cell[:2])


class Bough:
    """One bough, and the places on it that will hold something."""

    def __init__(self, h, a, length, pitch, droop, lift):
        self.h, self.a, self.length = h, a, length
        self.pitch, self.droop, self.lift = pitch, droop, lift
        self.bend = rng.uniform(-.10, .10)
        self.root = trunk_at(h)
        self.twigs = []
        n = 5 if length > 1.8 else 4 if length > 1.4 else 3 if length > .8 else 2
        self.knots = [self.curve(i / n) for i in range(n + 1)]

    def at(self, s):
        """On the wood itself, which is made of straight lengths, so that nothing hangs beside it."""
        n = len(self.knots) - 1
        i = max(0, min(n - 1, int(s * n)))
        return self.knots[i].lerp(self.knots[i + 1], s * n - i)

    def curve(self, s):
        a = self.a + self.bend * s * s
        q = self.length * s
        return self.root + Vector((math.sin(a) * q, self.length * (self.pitch * s - self.droop * s * s + self.lift * s ** 4), math.cos(a) * q))

    def way(self, s):
        return (self.curve(s + .02) - self.curve(s - .02)).normalized()

    def thick(self, s):
        return lerp(.007 + .0085 * self.length, .0042, min(1, s) ** .7)

    def shade(self, p):
        """Darker towards the trunk and under the skirts of the tree, where less light gets in."""
        out = math.hypot(p.x, p.z) / max(.3, reach(self.h))
        return .30 + .68 * smooth((out - .18) / .72)

    def grow(self):
        L = self.length
        n = len(self.knots) - 1
        wood.tube(self.knots, [self.thick(s / n) for s in range(n + 1)], "bark", seg=4 if L > 1.6 and self.h < 4 else 3, caps=False)
        # Twigs, one side and then the other, shorter towards the tip.
        first = min(.34, .24 / L + .05)
        count = max(4, round(L * (1 - first) / .165))
        for i in range(count):
            s = first + (.95 - first) * (i + rng.uniform(-.2, .2)) / (count - 1)
            s = max(first, min(.96, s))
            side = 1 if i % 2 else -1
            ln = (L * .35 * (1 - s) ** .62 * smooth(.35 + s / .3) + .155 + .02 * L) * rng.uniform(.86, 1.12)
            p, d = self.at(s), self.way(s)
            turn = math.radians(lerp(66, 36, s) * side + rng.uniform(-6, 6))
            out = Matrix.Rotation(turn, 3, "Y") @ d
            out = (out + UP * rng.uniform(-.26, -.06)).normalized()
            sag = rng.uniform(.10, .20)
            tip = lambda f, p=p, out=out, ln=ln, sag=sag: p + out * (ln * f) - UP * (sag * ln * f * f)
            self.twigs.append((s, side, ln, tip))
            k = max(1, math.ceil(ln / .47 - .15)) if self.h < 4.2 else 1
            if k > 1:
                stem = [j / k for j in range(k)] + ([.88] if self.h < 2.2 else [])
                wood.tube([tip(f) for f in stem], [.0056 - .0034 * f for f in stem], "bark", seg=3, caps=False)
            for j in range(k):
                f = j / k
                c = tip(f)
                size = ln / k * (1.42 if j < k - 1 else 1.02)
                e = c + out * size
                spray(c, tip(min(1.2, f + .3)) - c, size, BRANCH if size > .26 else HAND, (self.shade(c), self.shade(e)), roll=side * rng.uniform(-20, 8), droop=sag * .8,
                      wide=size * (.56 if size > .26 else .85), roof=rng.uniform(.06, .22))
        # Along the bough itself.
        step = .25
        for i in range(max(1, int(L / step))):
            s = min(.80, (.16 + i * step) / L)
            p, d = self.at(s) + UP * .012, self.way(s)
            size = min(.50, L * .5) * rng.uniform(.85, 1.1)
            if s * L + size > L * 1.05:
                size = max(.2, L * 1.05 - s * L)
            spray(p, d + UP * rng.uniform(.02, .16), size, BRANCH, (self.shade(p), self.shade(p + d * size)), roll=rng.uniform(-28, 28), droop=.16 + self.droop * .3)
        # Its tip, which turns up.
        p, d = self.at(.95), self.way(.97)
        size = .20 + .07 * L
        spray(p, d + UP * .10, size, HAND, (.86, 1), roll=rng.uniform(-12, 12), wide=size * .8)
        spray(self.at(.90), d + UP * .22, size * 1.05, ROD, (.8, 1), roll=90, wide=size * .36)
        # What hangs underneath and hides the next tier's roots.
        for i in range(round(L / .34)):
            s = rng.uniform(.14, .78)
            p, d = self.at(s), self.way(s)
            d = Matrix.Rotation(rng.uniform(-.9, .9), 3, "Y") @ d
            size = rng.uniform(.24, .40) * (.7 + .15 * L)
            v = self.shade(p) * .72
            spray(p, d * .75 - UP * rng.uniform(.35, .9), size, rng.choice((BRANCH, BRANCH, BENT)), (v * .85, v * 1.1), roll=rng.uniform(-40, 40), droop=.25)


tiers = []
h, k, off = LOW, 0, .2
while h < TOP:
    f = (h - LOW) / (TOP - LOW)
    R = reach(h)
    n = max(5, round(5.4 + 5.2 * (R / WIDE)))
    tier = []
    for i in range(n):
        L = R * rng.uniform(.93, 1.07) * (1.05 if k % 2 else .97)
        tier.append(Bough(h + rng.uniform(-.07, .07) * (1 - .6 * f), off + 2 * math.pi * (i + rng.uniform(-.13, .13)) / n, L,
                          lerp(.13, 1.05, f ** 1.6) + rng.uniform(-.04, .04), lerp(.44, .62, f) + rng.uniform(-.05, .05), lerp(.13, .10, f)))
    for b in tier:
        b.grow()
    tiers.append(tier)
    off += math.pi / n + .35
    # A few short ones between, as there are on any fir.
    if f < .66:
        few = n // 2 if h < 4 else n // 3
        for i in range(few):
            Bough(h + lerp(.27, .13, f), off + 2 * math.pi * (i + rng.uniform(-.2, .2)) / few, R * rng.uniform(.52, .70), lerp(.22, 1, f), .5, .1).grow()
    h += lerp(.56, .27, f ** .8)
    k += 1
# The leader, which stands straight up into the crown's collar.
for i in range(11):
    y = 8.92 + i * .026
    a = i * 2.39996
    d = Vector((math.sin(a), 1.0 + i * .05, math.cos(a)))
    spray(trunk_at(y), d, .27 - i * .008, HAND if i % 2 else BRANCH, (.75, 1), droop=.2, wide=.17)

# -- what holds it up ---------------------------------------------------------------------------------
pot = r.part("tub", (0, 0, 0), solid=True)
pot.lathe([(.70, 0), (.70, .05), (.66, .075), (.62, .09), (.625, .12), (.69, .46), (.735, .485), (.745, .52), (.735, .555), (.70, .57), (.665, .555), (.655, .50), (.64, .43)], (0, 0, 0), "deco_blue_gloss", 40, caps=False)
for y, rad in ((.10, .624), (.465, .694)):
    pot.lathe([(rad - .004, y - .016), (rad + .013, y - .010), (rad + .013, y + .010), (rad - .004, y + .016)], (0, 0, 0), "brass", 36, caps=False)
for i in range(20):
    a = 2 * math.pi * i / 20
    pot.tube([(math.sin(a) * .628, .115, math.cos(a) * .628), (math.sin(a) * .688, .452, math.cos(a) * .688)], .022, "deco_blue_gloss" if i % 2 else "brass", seg=6)
pot.lathe([(.645, .43), (.45, .45), (.20, .475), (0, .48)], (0, 0, 0), "soil", 32, caps=False, wobble=.03)
for i in range(11):
    a, d = i * 2.39996, .25 + .32 * math.sqrt((i + .5) / 11)
    pot.rock(rng.uniform(.09, .14), (math.sin(a) * d, .455, math.cos(a) * d), "moss", (1, .38, 1), .35, 1)
# Four screws from the rim hold the trunk, as in any stand worth having.
c = trunk_at(.60)
pot.lathe([(trunk_r(.6) + .004, -.05), (trunk_r(.6) + .022, -.045), (trunk_r(.6) + .022, .045), (trunk_r(.6) + .004, .05)], (c.x, .60, c.z), "iron", 28, caps=False)
for i in range(4):
    a = math.pi / 4 + i * math.pi / 2
    o = Vector((math.sin(a), 0, math.cos(a)))
    q = Vector((c.x, .60, c.z))
    pot.tube([q + o * (trunk_r(.6) + .012), q + o * .74], .014, "steel", seg=10)
    pot.lathe([(.030, 0), (.034, .006), (.034, .022), (.030, .028)], tuple(q + o * (trunk_r(.6) + .02)), "steel", 6, aim(o))
    pot.box((.055, .14, .030), tuple(o * .700 + UP * .555 + Vector((0, .02, 0))), "iron", (0, math.degrees(a), 0), bevel=.007)
    s = o.cross(UP)
    pot.tube([q + o * .735 - s * .05, q + o * .735 + s * .05], .009, "steel", seg=8)
    for e in (-1, 1):
        pot.ball(.015, tuple(q + o * .735 + s * .05 * e), "steel", seg=6)

SKIRT = 1.98
# Many small gathers: a few wide ones make a polygon of it.
gather = lambda a: math.sin(a * 23 + .8 * math.sin(a * 2)) * (.75 + .25 * math.sin(a * 3 + 1))
folds = lambda a, rad: gather(a) * .012 * smooth((rad - .72) / .9)
skirt_y = lambda a, rad: .017 + .075 * max(0, 1 - (rad - .72) / .20) ** 2 + folds(a, rad)
rim = lambda a: SKIRT * (1 + .0045 * gather(a))
sk = r.part("skirt")


def cloth(r0, r1, nv, mat, up, nu=138, **kw):
    def point(u, v):
        a = 2 * math.pi * u
        rad = lerp(r0, r1, v) * rim(a) / SKIRT
        return math.cos(a) * rad, skirt_y(a, rad) + up, -math.sin(a) * rad
    sk.sheet(point, nu, nv, mat, **kw)


cloth(.70, SKIRT, 5, "skirt", 0)
cloth(1.80, 1.845, 1, "ribbon", .0025, colour="#d9a64e")
cloth(1.76, 1.772, 1, "ribbon", .0025, colour="#d9a64e")
sk.tube([(math.cos(a) * rim(a), .026, -math.sin(a) * rim(a)) for a in (2 * math.pi * j / 138 for j in range(139))], .034, "plush", seg=8, caps=False, _smooth=True)

# -- the lights: one long string, laid along the boughs -------------------------------------------------
ff = r.part("tree_lights", (0, 0, 0), lamp=dict(bulb="fairy_warm", handle=.1, notap=True, size=[1.2, .6, 1.2], at_local=[0, 1.32, 0],
            light=dict(colour="#ffcf94", power=9, reach=11, at=[0, 3.92, 0], bulb=1.2)))


def on_top(b, s, up=.012):
    return b.at(s) + UP * (b.thick(s) + up)


def bulb(at, d, big=1.0):
    k = big
    m = aim(d)
    # The ones within reach are rounder, and have their sockets.
    if at.y < 3.2:
        ff.cyl(.0085 * k, .022 * k, tuple(at), "leaf_dark", seg=5 if at.y < 2.2 else 3, rot=m, caps=False)
    shape, seg = ([(.007, .018), (.0155, .031), (.0130, .053), (0, .068)], 5) if at.y < 2.2 else ([(.005, -.001), (.0170, .036), (0, .068)], 4 if at.y < 4 else 3)
    ff.lathe([(a * k, b * k) for a, b in shape], tuple(at), "fairy_warm", seg, m, caps=False)


wire, seats = [], []
for n, tier in enumerate(tiers):
    order = sorted(tier, key=lambda b: b.a)
    if n % 2:
        order = order[-1:] + order[:-1]
    for i, b in enumerate(order):
        s0 = .66 if (i + n) % 2 else .50
        arms = {}
        for side in (-1, 1):
            arms[side] = min((w for w in b.twigs if w[1] == side), key=lambda w: abs(w[0] - s0))
        for side in (-1, 1):
            s, _, ln, tip = arms[side]
            seq = [(tip(.82), 1)]
            if side == 1:
                seq = [(on_top(b, (arms[-1][0] + arms[1][0]) / 2, 0), 1)] + seq[::-1]
            for q, _ in seq:
                wire.append((q + UP * .010, True))
        after = order[(i + 1) % len(order)]
        if i < len(order) - 1:
            q = (wire[-1][0] + min((w for w in after.twigs if w[1] == -1), key=lambda w: abs(w[0] - .58))[3](.86)) / 2
            wire.append((q - UP * .035, False))
# From the lowest bough the flex goes in to the trunk, down it, and out over the tub.
b = tiers[0][0]
start = min(tiers[0], key=lambda b: (wire[0][0] - b.at(.6)).length)
flex = [Vector((math.sin(start.a) * .735, .585, math.cos(start.a) * .735)), Vector((math.sin(start.a) * .45, .52, math.cos(start.a) * .45))]
flex += [trunk_at(y) + Vector((math.sin(start.a), 0, math.cos(start.a))) * (trunk_r(y) + .008) for y in (.66, 1.0, 1.36)]
flex += [on_top(start, s, .004) for s in (.14, .3, .45)]
line = flex + [p for p, _ in wire]
ff.tube(line, .0034, "leaf_dark", seg=3, caps=False)
gone, gap = 0, 0
for p, q in zip([w[0] for w in wire], [w[0] for w in wire][1:]):
    ln = (q - p).length
    while gone < ln:
        c = p + (q - p) * (gone / ln)
        out = Vector((c.x, 0, c.z)).normalized()
        bulb(c, UP * rng.uniform(.5, 1.1) + out * rng.uniform(.5, 1.1) + Vector((rng.uniform(-.5, .5), 0, rng.uniform(-.5, .5))), 1.25)
        gone += .48
    gone -= ln

# -- a ribbon on every third tier, and beads between -----------------------------------------------------
dress = r.part("garlands", loose=True)
RED, CREAM, GOLD, BLUE, GREEN, PINK = "#b3303f", "#efe6d2", "#d9a64e", "#1f5f86", "#2f7d63", "#e58fb0"


def swags(tier, s, fall, up):
    """Round one tier: over every bough, and down between."""
    order = sorted(tier, key=lambda b: b.a)
    pts = []
    for i, b in enumerate(order):
        p, q = on_top(b, s, up), on_top(order[(i + 1) % len(order)], s, up)
        turn = (order[(i + 1) % len(order)].a - b.a) % (2 * math.pi)
        for j in range(6):
            f = j / 6
            flat = p.lerp(q, f)
            # A chord of a circle cuts inside the needles, so it is let out to the round.
            rad = lerp(math.hypot(p.x, p.z), math.hypot(q.x, q.z), f)
            now = math.hypot(flat.x, flat.z)
            c = flat * 1
            grow = lerp(1, rad / max(now, .01), .75)
            c.x, c.z = flat.x * grow, flat.z * grow
            c.y -= fall * (p - q).length * (1 - (2 * f - 1) ** 2)
            pts.append((c, 1 - abs(2 * f - 1)))
    return pts + pts[:1]


for n in range(1, len(tiers) - 1, 3):
    pts = swags(tiers[n], .84, .13, .016)
    w = .105 - .0035 * n
    m = len(pts) - 1

    def band(u, v, pts=pts, w=w, m=m):
        c, hang = pts[min(m, round(u * m))]
        out = Vector((c.x, 0, c.z)).normalized()
        # Flat over a bough, on edge between two.
        way = (UP * (.25 + .75 * hang) - out * (1.0 - .8 * hang)).normalized()
        return c + way * ((v - .5) * w) + out * (.012 * math.cos((v - .5) * 3))
    for v0, v1, parts, colour in ((0, .09, 1, GOLD), (.09, .91, 2, RED), (.91, 1, 1, GOLD)):
        dress.sheet(lambda u, v: band(u, lerp(v0, v1, v)), m, parts, "ribbon", colour=colour)

for n in (2, 6):
    pts = [p for p, _ in swags(tiers[n], .74, .17, .018)]
    size, pitch = .0215, .102
    path, left = [], 0
    for p, q in zip(pts, pts[1:]):
        ln = (q - p).length
        while left < ln:
            path.append((p + (q - p) * (left / ln), (q - p).normalized()))
            left += pitch
        left -= ln
    line, rad = [], []
    for c, d in path:
        for e, w in ((-1.05, .0032), (0, 1)):
            line.append(c + d * (size * e))
            rad.append(size if w == 1 else w)
    dress.tube(line, rad, "bauble", seg=4, caps=False, colour=mix(GOLD, CREAM, .25 if n == 2 else .7))


# -- things that hang ------------------------------------------------------------------------------------
def hook(p, along, at=Vector((0, 0, 0)), thick=.0045, long=.045, fine=True):
    """A wire over the twig at at, and an eye at the end of it."""
    x = UP.cross(along)
    x = x.normalized() if x.length > .01 else Vector((1, 0, 0))
    e = thick + .0022
    bends = ((-e * 1.3, -e * 1.2), (-e, e * .2), (0, e), (e, e * .2), (e * .8, -long * .4), (0, -long)) if fine else ((-e, -e), (0, e), (e, 0), (0, -long))
    p.tube([at + x * a + UP * b for a, b in bends], .0017, "brass", seg=4 if fine else 3, caps=False)
    return at - UP * long


def cap(p, at, rad, fine=True):
    """The metal crown of an ornament, and its ring. at is where the hook ends."""
    x, y, z = at
    k = max(.008, rad * .16)
    if fine:
        p.tube([(x + math.cos(a) * k * .8, y - k * .55 + math.sin(a) * k * .8, z) for a in (math.radians(v * 60) for v in range(7))], .0015, "brass", seg=4, caps=False)
    p.lathe([(k * 1.5, -k * 2.6), (k * 1.55, -k * 1.35), (k * .9, -k * 1.15), (0, -k * 1.1 if fine else 0)], at, "brass", 10 if fine else 6, caps=False)
    return y - k * 2.0


def turned(p, at, shape, colour, seg, mat="bauble", **kw):
    p.lathe(shape, at, mat, seg, caps=False, colour=colour, **kw)


ARC = lambda rad, y, n, a0=-90, a1=90: [(max(0, rad * math.cos(math.radians(lerp(a0, a1, i / n)))) if 0 < i < n or abs(abs(lerp(a0, a1, i / n)) - 90) > 1 else 0, y + rad * math.sin(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def ends(band, rad, on):
    """Tucks the two edges of a painted band into the ball, so that no light gets behind it."""
    tuck = lambda q: (q[0] * rad / math.hypot(*q), q[1] * rad / math.hypot(*q))
    return [tuck(band[0])] + band + [tuck(band[-1])] if on else band


def ornament(p, at, kind, rad, colour, along, seg, thick=.0045, far=False):
    """Hangs one ornament from at, which is the middle of the twig."""
    at = Vector(at)
    second = CREAM if colour != CREAM else RED
    if kind == "cane":
        x = frame(along)[2]
        k, w = rad * .55, rad * .17
        path = [Vector((0, -rad * 2.9 * (1 - i / 6), 0)) for i in range(7)] + [Vector((k - k * math.cos(a), k * math.sin(a), 0)) for a in (math.radians(v) for v in (30, 60, 90, 120, 150, 180, 205))]
        side = frame(along)[0]
        put = lambda q: at + side * (q.x - k) + UP * (q.y - k + w + thick)
        path = [put(q) for q in path]
        for i in range(len(path) - 1):
            p.tube([path[i], path[i + 1]], w, "paint_gloss", seg=8 if seg > 13 else 5 if seg > 8 else 4, caps=seg > 13 or i in (0, len(path) - 2), colour=RED if i % 2 else "#fbf6ec")
        return
    fine = seg > 13
    end = hook(p, along, at, thick, fine=fine)
    if far:
        p.lathe([(rad * .28, -rad * .30), (0, 0)], tuple(end), "brass", 5, caps=False)
        top = end.y - rad * .24
    else:
        top = cap(p, tuple(end), rad, fine)
    x, z = end.x, end.z
    if kind == "ball":
        turned(p, (x, top - rad, z), ARC(rad, 0, max(5, seg // 2)), colour, seg)
    elif kind == "band":
        turned(p, (x, top - rad, z), ARC(rad, 0, max(5, seg // 2)), colour, seg)
        turned(p, (x, top - rad, z), ends(ARC(rad * 1.012, 0, 2, -13, 13), rad * .99, fine), second, seg)
        for s in (-1, 1) if fine else ():
            turned(p, (x, top - rad, z), ends(ARC(rad * 1.012, 0, 1, s * 24 - 3, s * 24 + 3), rad * .98, True), GOLD, seg)
    elif kind == "drop":
        s = [(0, -2.9), (.05, -2.6), (.16, -2.2), (.42, -1.7), (.72, -1.25), (.86, -.85), (.78, -.45), (.45, -.12), (.16, 0)]
        s = s if fine else s[::2]
        turned(p, (x, top, z), [(a * rad, b * rad) for a, b in s], colour, seg)
        if fine:
            turned(p, (x, top, z), [(a * rad, b * rad) for a, b in ((.79, -.99), (.885, -.86), (.80, -.70))], GOLD, seg)
    elif kind == "onion":
        def lobe(u, v):
            a, b = 2 * math.pi * u, math.pi * (v - .5)
            q = rad * math.cos(b) ** .8 * (.90 + .13 * abs(math.cos(a * 4)) ** .7) if 0 < v < 1 else 0
            return x + math.cos(a) * q, top - rad * .82 + rad * .84 * math.sin(b), z + math.sin(a) * q
        p.sheet(lobe, seg * 2, max(6, seg // 2), "bauble", colour=colour)
        turned(p, (x, top - rad * 2.25, z), [(0, 0), (rad * .10, rad * .2), (rad * .06, rad * .45), (rad * .22, rad * .62)], GOLD, 10)
    elif kind == "bell":
        turned(p, (x, top, z), [(b * rad, a * rad) for a, b in (((-1.75, 1.0), (-1.68, 1.02), (-1.5, .84), (-1.0, .66), (-.5, .56), (-.18, .36), (0, .10)) if fine else ((-1.75, 1.0), (-1.4, .78), (-.5, .56), (0, .10)))], GOLD, seg)
        turned(p, (x, top, z), [(b * rad, a * rad) for a, b in (((-.25, 0), (-.55, .50), (-1.0, .60), (-1.5, .78), (-1.75, 1.0)) if fine else ((-.4, 0), (-1.75, 1.0)))], "#8a6428", seg)
        p.tube([(x, top - rad * .3, z), (x, top - rad * 1.7, z)], rad * .05, "brass", seg=5)
        p.ball(rad * .20, (x, top - rad * 1.75, z), "brass", seg=8 if fine else 4)
    elif kind == "star":
        a0 = math.atan2(x, z)
        f = Vector((math.sin(a0), 0, math.cos(a0)))
        s = UP.cross(f)
        c = Vector((x, top - rad * 1.05, z))
        ring = [c + (s * math.sin(math.pi * i / 5) + UP * math.cos(math.pi * i / 5)) * rad * (1.2 if i % 2 == 0 else .50) for i in range(10)]
        for e in (1, -1):
            mid = c + f * (rad * .30 * e)
            p.sheet(lambda u, v: mid.lerp(ring[round(u * 10) % 10], v) if v else mid, 10, 1, "star_gold", smooth=False) if e < 0 else \
                p.sheet(lambda u, v: mid.lerp(ring[-round(u * 10) % 10], v) if v else mid, 10, 1, "star_gold", smooth=False)
    elif kind == "carrot":
        turned(p, (x, top, z), [(a * rad, b * rad) for a, b in (((0, -3.1), (.12, -2.9), (.30, -2.2), (.335, -2.15), (.48, -1.45), (.52, -1.40), (.64, -.75), (.66, -.68), (.62, -.32), (.40, -.10), (0, -.02)) if fine else ((0, -3.1), (.32, -2.15), (.66, -.70), (.40, -.10), (0, -.02)))], "#e0812f", seg)
        for i in range(3):
            a = i * 2.094 + .4
            p.curve([(x, top - rad * .1, z), (x + math.sin(a) * rad * .45, top + rad * .35, z + math.cos(a) * rad * .45), (x + math.sin(a) * rad * .95, top + rad * .30, z + math.cos(a) * rad * .95)],
                    [rad * .10, rad * .17, rad * .03], "paint_gloss", seg=5 if fine else 3, steps=2 if fine else 1, colour="#4f9a4a")


KINDS = ("ball", "band", "drop", "ball", "star", "onion", "ball", "carrot", "band", "cane", "bell", "ball", "drop", "star")
COL = (RED, GOLD, BLUE, CREAM, GREEN, PINK)
hi = r.part("baubles", loose=True)
# Each hangs where it was meant to, unless something is there already: then it moves along its bough or to another twig, to
# wherever the fewest needles go through it. None comes within CLEAR of wood, ribbon, beads, lights or another ornament, nor
# lower than HEADS, which is over the bows on the presents.
CLEAR, APART, HEADS = .007, .045, .76
mesh_of = lambda bm: BVHTree.FromBMesh(bm)
solid_, needles, hung, moved, left_out = [mesh_of(b_) for b_ in (wood.bm, dress.bm, ff.bm)], mesh_of(t.bm), [], 0, 0


def body(at, make):
    """The points and faces of an ornament without its hook, which has to touch the twig."""
    trial = type(hi)(r, "trial", (0, 0, 0), (0, 0, 0), {})
    make(trial)
    trial.bm.verts.index_update()
    keep = [f_ for f_ in trial.bm.faces if max(v.co.y for v in f_.verts) < at.y - .034]
    at_ = [v.co.copy() for v in trial.bm.verts]
    shape = BVHTree.FromPolygons(at_, [[v.index for v in f_.verts] for f_ in keep])
    pts = [at_[i] for i in {v.index for f_ in keep for v in f_.verts}]
    trial.bm.free()
    return pts, shape


def clear(pts, shape):
    if min(p.y for p in pts) < HEADS or any(shape.overlap(q) for q in solid_):
        return False
    if any(q.find_nearest(p, CLEAR)[0] is not None for q in solid_ for p in pts):
        return False
    lo, hi_ = (Vector(f_(p[k] for p in pts) for k in range(3)) for f_ in (min, max))
    for a, b, q in hung:
        if all(lo[k] - APART < b[k] and hi_[k] + APART > a[k] for k in range(3)) and (shape.overlap(q) or any(q.find_nearest(p, APART)[0] is not None for p in pts)):
            return False
    return True


def find(b, s, j, make, first):
    """Where on its bough it can hang, as the place, the way the twig runs there and how thick it is."""
    global moved, left_out
    ways = [first] + [(b.at(q), b.way(q), b.thick(q)) for q in ((.95, .89, .86, .82, .78, .74) if not j else ())]
    for _, _, _, tip in sorted(b.twigs, key=lambda w: abs(w[0] - s + .06)):
        ways += [(tip(q), (tip(q + .04) - tip(q - .06)).normalized(), .0032) for q in (.86, .95, .74)]
    best = None
    for n_, (p, along, thick) in enumerate(ways):
        pts, shape = body(p, lambda q: make(q, p, along, thick))
        if clear(pts, shape):
            score = len({i for _, i in shape.overlap(needles)}) + (.6 * n_ if n_ else -2)
            if best is None or score < best[0]:
                best = score, n_, (p, along, thick), pts, shape
    if best is None:
        left_out += 1
        return None
    moved += best[1] > 0
    pts = best[3]
    hung.append((*(Vector(f_(p[k] for p in pts) for k in range(3)) for f_ in (min, max)), best[4]))
    return best[2]


n = near = 0
for k, tier in enumerate(tiers[:-1]):
    f = k / len(tiers)
    for i, b in enumerate(sorted(tier, key=lambda b: b.a)):
        if (b.length < .8 and (i + k) % 2) or (2 < k < 12 and (i + k) % 3 == 0):
            continue
        spots = [(.92, 1), (.68, .95)] if k < 3 else [(.92, 1)]
        for j, (s, big) in enumerate(spots):
            n += 1
            p, along = b.at(s), b.way(s)
            if j:
                # Further in, it hangs off the end of a twig instead, clear of the one at the tip.
                w = min((w for w in b.twigs if w[1] == (1 if (i + j) % 2 else -1)), key=lambda w: abs(w[0] - s + .12))
                p, along = w[3](.86), (w[3](.9) - w[3](.8)).normalized()
            kind, colour = KINDS[(n * 5 + k) % len(KINDS)], COL[(n * 7 + k + j) % 6]
            thick = b.thick(s) if not j else .0032
            if p.y < 2.05 and near < 19 and j < 2:
                near += 1
                if near % 4 == 3:
                    # These hang on the tree's own part, so that whatever becomes of it becomes of them.
                    where = find(b, s, j, lambda q, p, along, thick: q.ball(.095, tuple(p - UP * .172), "bauble_glass", seg=15), (p, along, thick))
                    if where is None:
                        continue
                    p, along, thick = where
                    left = r.part("glass_bauble_broken", tuple(p), parent=t, loose=True)
                    g = r.part("glass_bauble", tuple(p), parent=t, shatter=dict(open=True, count=22, blow=.6, mends=30, broken=left.name))
                    end = hook(left, along, thick=thick, fine=False)
                    y = cap(left, tuple(end), .095, False)
                    for way in (1, -1):
                        def neck(u, v):
                            m = round(u * 12) % 12
                            q = math.radians(16 + v * (30, 74, 40, 92, 52, 66, 24, 80, 58, 100, 44, 70)[m])
                            return math.cos(math.tau * u * way) * math.sin(q) * .095, y - .095 + math.cos(q) * .095, -math.sin(math.tau * u * way) * math.sin(q) * .095
                        left.sheet(neck, 12, 1, "bauble_glass")
                    end = hook(g, along, thick=thick)
                    y = cap(g, tuple(end), .095)
                    g.ball(.095, (0, y - .095, 0), "bauble_glass", seg=15)
                    continue
                rad = {"ball": .080, "band": .080, "drop": .070, "onion": .078, "carrot": .060, "cane": .062, "bell": .058, "star": .080}[kind]
                where = find(b, s, j, lambda q, p, along, thick: ornament(q, p, kind, rad, colour, along, 12, thick), (p, along, thick))
                if where is None:
                    continue
                p, along, thick = where
                g = r.part("bauble", tuple(p), swing=dict(sounds=[f"chime_{near % 6}", "tink_1"], volume=.3, stiffness=26, damping=1.1, push=40, limit=40, margin=.05), loose=True)
                goes.append(g.name)
                ornament(g, (0, 0, 0), kind, rad, colour, along, 16, thick)
            else:
                rad = {"ball": .078, "band": .078, "drop": .066, "onion": .074, "carrot": .060, "cane": .062, "bell": .056, "star": .082}[kind] * lerp(1, .68, f) * big * rng.uniform(.88, 1.1)
                kind = "band" if kind == "onion" and k > 4 else kind
                seg = 11 if k < 2 else 9 if k < 5 else 7
                where = find(b, s, j, lambda q, p, along, thick: ornament(q, p, kind, rad, colour, along, seg, thick, k > 4), (p, along, thick))
                if where is None:
                    continue
                p, along, thick = where
                ornament(hi, tuple(p), kind, rad, colour, along, seg, thick, k > 4)
print(f"[kit] Winter: {len(hung)} ornaments hang clear of everything, {moved} of them not where they first would have, {left_out} had no room")

# -- the tree again, after somebody has been careless with a match --------------------------------------------------------
own = random.Random(7)
bt = r.part("tree_burnt", thin=True, lm=0, loose=True)
heights = (BASE, 1.2, 2.2, 3.4, 4.7, 6.2, 7.6, 8.6, 9.52)
bt.tube([trunk_at(y) for y in heights], [trunk_r(y) * .93 for y in heights[:-1]] + [trunk_r(9.52)], "charred", seg=9)
for k, tier in enumerate(tiers[:-1]):
    for b in tier:
        # The thick end of a bough is what a fire leaves, and the odd twig on it.
        s = own.uniform(.34, .66) * (1.1 if k < 3 else 1)
        kink = b.at(s) + UP * b.length * .03 + Vector((own.uniform(-.03, .03), 0, own.uniform(-.03, .03)))
        if k < 9:
            bt.tube([b.root, b.at(s * .55), kink], [b.thick(0) * .95, b.thick(.3) * .85, .003], "charred", seg=3, caps=False)
        else:
            bt.tube([b.root, kink], [b.thick(0), .003], "charred", seg=3, caps=False)
        if k < 6:
            for w in own.sample(b.twigs, min(2 if k < 3 else 1, len(b.twigs))):
                if w[0] < s:
                    # From where the bough is now, not where it was.
                    q = w[0] / s
                    root = b.root.lerp(b.at(s * .55), q / .55) if q < .55 else b.at(s * .55).lerp(kink, (q - .55) / .45)
                    bt.tube([root, root + w[3](own.uniform(.3, .6)) - w[3](0)], [.006, .002], "charred", seg=3, caps=False)


def drift(u, v):
    """Everything that was on it, round the tub."""
    a = -math.tau * u
    far = 1.30 + .34 * noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 2.2))) + .05 * math.sin(a * 9)
    q = lerp(.705, far, v)
    heap = (1 - v) ** 1.4 * .17 * (1 + .9 * noise.noise(Vector((math.cos(a) * 2.4, math.sin(a) * 2.4, 7 + v))))
    return math.cos(a) * q, .017 + .075 * max(0, 1 - (q - .72) / .20) ** 2 + (.016 + heap if v < 1 else -.006), math.sin(a) * q


bt.sheet(drift, 38, 3, "burnt_ground", colour=lambda co: mix("#2a2624", "#ffffff", max(0, min(1, .72 + 1.4 * noise.noise(co * 2.3)))))
for i in range(13):  # ends of boughs, as they fell
    a, d, w_ = own.uniform(0, 6.28), own.uniform(.84, 1.2), own.uniform(0, 6.28)
    c, way = Vector((math.cos(a) * d, .090 - .055 * (d - .84) / .36, math.sin(a) * d)), Vector((math.cos(w_), own.uniform(-.1, .2), math.sin(w_))) * own.uniform(.10, .22)
    bt.tube([c - way, c + way * .3, c + way], [.014, .017, .005], "charred", seg=4)
for i in range(6):  # and what will not burn: some of the brass-necked ones, blackened on the side that was down
    a, d = i * 1.13 + .5, 1.0 + .13 * (i % 3)
    turned(bt, (math.cos(a) * d, .085, math.sin(a) * d), ARC(.068 - .006 * (i % 2), 0, 5), mix(COL[i], "#1a1614", .35), 9, rot=(70 + 30 * i, 50 * i, 0))
for n_, i in ((0, 1), (0, 4), (1, 2), (2, 5)):
    b = tiers[n_][i]
    ornament(bt, tuple(b.at(.30)), "ball", .070, mix(COL[(n_ + i) % 6], "#1a1614", .45), b.way(.3), 9, b.thick(.3), True)

# -- Ceri asked to be on top of the tree. Pixel was supposed to. Here we are. -----------------------------
PERCH = 9.52
top = r.part("ceri", (0, PERCH, 0), (0, -90, 0), idle=dict(rock=[0, 7, 0], period=9),
             touch=dict(sounds=["chime_5", "chime_2"], volume=.6, burst="stars", count=30, reach=30, radius=.8, at_local=[0, .5, 0]))
# A brass collar goes down over the leader; ribs come up from it to carry the seat.
top.lathe([(.050, -.40), (.058, -.395), (.058, -.36), (.045, -.35), (.045, -.10), (.075, -.055), (.16, -.030), (.245, -.012), (.258, .004), (.250, .018), (.225, .022), (0, .022)], (0, 0, 0), "brass", 24, caps=False)
top.lathe([(.036, -.40), (.050, -.40)][::-1], (0, 0, 0), "brass", 20, caps=False)
for i in range(6):
    a = i * math.pi / 3 + .3
    top.curve([(math.sin(a) * .052, -.33, math.cos(a) * .052), (math.sin(a) * .13, -.235, math.cos(a) * .13), (math.sin(a) * .15, -.13, math.cos(a) * .15), (math.sin(a) * .215, -.022, math.cos(a) * .215)], [.010, .012, .011, .008], "brass", seg=6, steps=2)
    top.ball(.016, (math.sin(a) * .262, .004, math.cos(a) * .262), "star_gold", seg=8)
top.lathe([(.215, .018), (.236, .034), (.238, .052), (.215, .070), (.12, .078), (0, .076)], (0, 0, 0), "skirt", 24, caps=False)
bunny(top, (0, .062, 0), 0, .74, "#ffffff", seg=16)
# The star stands behind on its own stem.
top.tube([(0, .012, -.215), (0, .10, -.285), (0, .62, -.292)], [.014, .012, .010], "brass", seg=10)
star(top, (0, .60, -.29), (0, 0, 8), .50, "star_gold", .10, .46)
star(top, (.185, .425, .205), (-10, 12, -12), .13, "star_gold", .05)
for s in (-1, 1):
    # Each loop is stuffed: a front and a back that meet at the hem.
    for face in (1, -1):
        def loop(u, v):
            u = 1 - u if s * face > 0 else u
            fat = (math.sin(math.pi * u) ** .7 * math.sin(math.pi * v)) if 0 < u < 1 and 0 < v < 1 else 0
            return s * (.012 + .163 * u), .470 + (v - .5) * (.03 + .13 * u), .160 - .030 * u + face * .024 * fat
        top.sheet(loop, 7, 4, "ceri_pink")
top.ball(.032, (0, .470, .155), "ceri_pink", (1, 1, .9), seg=12)
top.lathe([(.112, .455), (.124, .470), (.112, .485)], (0, 0, .018), "ceri_pink", 20, caps=False)
r.light((0, 11.52, 0), "#ffd9a0", 1.6, 5, bulb=.5)


# -- presents ---------------------------------------------------------------------------------------------
def bow(p, at, size, yaw, colour, loops=6, tails=2):
    """Loops of ribbon round a knot, and two ends."""
    c, wide = Vector(at), size * .30
    for i in range(loops):
        a = math.radians(yaw + 360 * i / loops + 14 * (i % 2))
        d, s = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
        ln = size * (.62 if i % 2 else .54)

        def loop(u, v):
            q = ln * math.sin(math.pi * u) ** .8 if 0 < u < 1 else 0
            th = math.radians(6 + (52 if i % 2 else 74) * u)
            return c + d * (q * math.cos(th)) + UP * (q * math.sin(th) + .004) + s * ((v - .5) * wide * (.35 + .65 * math.sin(math.pi * u)))
        p.sheet(loop, 7, 1, "ribbon", colour=colour)
    p.ball(size * .12, tuple(c + UP * size * .07), "ribbon", (1, .75, 1), 10, colour=colour)


def wrapped(p, at, size, yaw, design, ribbon, pull=True):
    """A box in one of the eight papers, tied both ways."""
    w, h, d = size
    m = place(at, (0, yaw, 0))
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1)
    for v in b.verts:
        v.co = Vector((v.co.x * w, (v.co.y + .5) * h + (.005 if pull else 0), v.co.z * d))
    bmesh.ops.bevel(b, geom=b.edges[:], offset=.007, segments=1, profile=.6, affect="EDGES", clamp_overlap=True)
    b.normal_update()
    uv = b.loops.layers.uv.verify()
    span = .62
    for f in b.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            q = (c.x, c.z) if abs(n.y) > .7 else (c.z, c.y - h / 2) if abs(n.x) > abs(n.z) else (c.x, c.y - h / 2)
            q = [max(.012, min(.988, .5 + v / span)) for v in q]
            l[uv].uv = ((design % 4 + q[0]) / 4, (design // 4 + q[1]) / 2)
    p._take(b, "wrap", m, uv="keep")
    if pull:
        wide = min(.045, min(w, d) * .13)
        turn = (0, yaw, 0)
        mid = tuple(m @ Vector((0, h / 2 + .005, 0)))
        p.box((w + .007, h + .007, wide), mid, "ribbon", turn, bevel=.002, colour=ribbon)
        p.box((wide, h + .010, d + .010), mid, "ribbon", turn, bevel=.002, colour=ribbon)
        bow(p, tuple(m @ Vector((0, h + .008, 0))), min(.24, min(w, d) * .62), yaw + 20, ribbon)


def hatbox(p, at, rad, h, side, lid, ribbon):
    x, y, z = at
    p.lathe([(rad * .97, 0), (rad, .006), (rad, h * .84)], at, "paper", 32, colour=side)
    for i in range(16):
        a = 2 * math.pi * (i + .5) / 16
        p.box((rad * .10, h * .80, .004), (x + math.sin(a) * rad * 1.0, y + h * .42, z + math.cos(a) * rad * 1.0), "paper", (0, math.degrees(a), 0), bevel=0, colour=lid)
    p.lathe([(rad * 1.012, h * .74), (rad * 1.05, h * .745), (rad * 1.05, h * .975), (rad * 1.03, h), (0, h)], at, "paper", 32, caps=False, colour=lid)
    for a in (0, 90):
        p.box((.036, h + .008, rad * 2.1 + .008), (x, y + h / 2 + .002, z), "ribbon", (0, a + 20, 0), bevel=.002, colour=ribbon) if a == 0 else \
            p.box((.036, h + .012, rad * 2.1 + .012), (x, y + h / 2 + .002, z), "ribbon", (0, a + 20, 0), bevel=.002, colour=ribbon)
    bow(p, (x, y + h + .006, z), rad * 1.05, 40, ribbon)


def carrot(p, at, ln, yaw):
    """Somebody has wrapped a very large carrot, and there is no hiding what it is."""
    m = Vector(at)
    rad = ln * .165
    # It lies on its side: the thin end is propped by its own fatness, so it slopes.
    tilt = math.degrees(math.asin(rad * .80 / ln))
    turn = (90 + tilt, yaw, 0)
    c = m + UP * rad * 1.02
    p.lathe([(0, 0), (rad * .55, ln * .012), (rad * .97, ln * .07), (rad, ln * .14), (rad * .90, ln * .34), (rad * .70, ln * .58), (rad * .42, ln * .82), (rad * .20, ln * .96), (rad * .07, ln * 1.0), (0, ln * 1.003)],
            tuple(c), "paper", 24, turn, caps=False, wobble=.05, colour="#dd7a2c")
    way = Vector((math.sin(math.radians(yaw)) * math.cos(math.radians(tilt)), -math.sin(math.radians(tilt)), math.cos(math.radians(yaw)) * math.cos(math.radians(tilt))))
    for f, w in ((.30, .92), (.62, .665)):
        p.lathe([(rad * w, -.014), (rad * w + .006, 0), (rad * w - .002, .014)], tuple(c + way * ln * f), "ribbon", 24, turn, caps=False, colour=CREAM)
    x, y, z = frame(way)
    bow(p, tuple(c + way * ln * .30 + y * (rad * .92 + .004)), .17, yaw, CREAM)
    for i in range(7):
        a = i * 2 * math.pi / 7
        o = x * math.sin(a) + y * math.cos(a)
        p.curve([c - way * -.004 + o * rad * .10, c - way * ln * .13 + o * rad * .55, c - way * ln * .27 + o * rad * (.95 if y.dot(o) > -.5 else .55)], [.012, .026, .006], "paper", seg=6, steps=4, colour=mix("#3f8a4c", "#7fb25a", i % 3 / 3))


FLOOR = .016
ANSWERS = dict(sounds=["cloth_1", "rustle_1", "wood_1"], volume=.35, burst="stars", count=5)
spot = lambda a, d, y=FLOOR: (math.sin(math.radians(a)) * d, y, math.cos(math.radians(a)) * d)
# angle round the tree, how far out, size, turn, paper, ribbon, what sits on top of it
PILE = (
    (8, 1.24, (.52, .34, .44), 14, 1, GOLD, ((.26, .15, .22), 40, 4, CREAM)),
    (43, 1.17, (.34, .46, .34), 60, 0, GREEN, None),
    (76, 1.27, (.46, .20, .50), 70, 2, RED, ((.30, .20, .24), 95, 3, GOLD)),
    (150, 1.22, (.42, .42, .40), 160, 5, RED, None),
    (184, 1.28, (.56, .24, .42), 176, 3, GOLD, ((.22, .22, .22), 210, 6, CREAM)),
    (221, 1.18, (.36, .30, .36), 232, 7, RED, None),
    (286, 1.24, (.44, .52, .40), 280, 6, CREAM, None),
    (322, 1.26, (.50, .18, .42), 330, 4, "#f7efe2", ((.32, .13, .26), 350, 0, GREEN)),
)
heap = []
for a, d, size, yaw, design, ribbon, over in PILE:
    p = r.part("presents", spot(a, d), solid=True, touch=ANSWERS, **({} if heap else dict(burn=dict(takes=20, burnt="presents_ash", also=heap, flame=1.5))))
    heap.append(p.name)
    # What carries another has its bow left off, so that the top one can sit flat.
    wrapped(p, (0, 0, 0), size, yaw, design, ribbon, over is None)
    if over:
        wide = min(size[0], size[2]) * .11
        for k, (w, q) in enumerate((((size[0] + .007, wide), .0035), ((wide, size[2] + .010), .005))):
            p.box((w[0], size[1] + q * 2, w[1]), (0, size[1] / 2, 0), "ribbon", (0, yaw, 0), bevel=.002, colour=ribbon)
        wrapped(p, (.02, size[1] + .005, -.01), *over)
p = r.part("presents", spot(112, 1.24), solid=True, touch=ANSWERS)
heap.append(p.name)
hatbox(p, (0, 0, 0), .20, .27, CREAM, BLUE, GOLD)
p = r.part("presents", spot(254, 1.30), solid=True, touch=dict(ANSWERS, sounds=["bite", "rustle_0"]))
heap.append(p.name)
heap.pop(0)  # that one is the one that has the rest with it
carrot(p, (-.02, 0, -.33), .74, 10)
for i, a in enumerate((52, 128, 214, 309)):
    size = ((.26, .2, .26), (.34, .12, .24), (.2, .3, .2), (.3, .16, .3))[i]
    g = r.part("present", spot(a, 1.72, FLOOR - .002), (0, a * 1.7, 0), grab=dict(name="A present", free=True, mass=.5, sounds=["cloth_1", "wood_1"], volume=.4), loose=True)
    wrapped(g, (0, 0, 0), size, 0, (3, 1, 0, 2)[i], (GOLD, CREAM, GREEN, RED)[i])

# What is left of them: a drift of ash for each, and the corners, which are always last.
pa = r.part("presents_ash", loose=True)
for i, (a, d, size, yaw, design, ribbon, over) in enumerate(PILE + ((112, 1.24, (.36, .27, .36), 0, 0, BLUE, None), (254, 1.30, (.24, .2, .62), 10, 0, "#dd7a2c", None))):
    c = Vector(spot(a, d))

    def lump(u, v):
        w_ = -math.tau * u
        q = v * (1 + .3 * noise.noise(Vector((math.cos(w_) * 1.5, math.sin(w_) * 1.5, i * 3.1))))
        x, z = math.cos(w_) * q * size[0] * .66, math.sin(w_) * q * size[2] * .66
        y = .034 + .22 * size[1] * (1 - v * v) * (1 + noise.noise(Vector((x * 7, i, z * 7)))) if v < 1 else -.006
        return c + Matrix.Rotation(math.radians(yaw), 3, "Y") @ Vector((x, y, z))
    pa.sheet(lump, 11, 2, "burnt_ground", colour=lambda co: mix("#3a3532", "#ffffff", max(0, min(1, .7 + 1.4 * noise.noise(co * 4)))))
    if i < 8:
        m = place(tuple(c), (0, yaw, 0))
        for sx, sz in own.sample([(-1, -1), (1, -1), (1, 1), (-1, 1)], 2):  # a corner still standing, two sides of it
            x, z, up, run = sx * size[0] / 2, sz * size[2] / 2, size[1] * own.uniform(.3, .62), own.uniform(.35, .6)
            for e, other in ((Vector((-sx * size[0] * run, 0, 0)), 1), (Vector((0, 0, -sz * size[2] * run)), -1)):
                q = [Vector((x, 0, z)), Vector((x, 0, z)) + e, Vector((x, up * .45, z)) + e * .62, Vector((x, up, z))]
                q = [m @ k_ for k_ in q]
                thin = (q[1] - q[0]).cross(q[3] - q[0]).normalized() * .0012
                pa.mesh([tuple(k_ + thin) for k_ in q] + [tuple(k_ - thin) for k_ in q], [(0, 1, 2, 3), (7, 6, 5, 4)], "charred", closed=False)
    if i % 3 == 1:
        bow(pa, tuple(c + Vector((.02, size[1] * .20 + .02, .03))), .13, 30 * i, mix(ribbon, "#1a1614", .5), loops=4)

# -- a train. It has been going round since the first of December -----------------------------------------
R = 2.35
tr = r.part("track", (0, 0, 0))
for i in range(72):
    a = i / 72 * 2 * math.pi
    tr.box((.17, .012, .040), (math.sin(a) * R, .006, math.cos(a) * R), "walnut", (0, math.degrees(a) + 90, 0), bevel=0, spin_uv=True)
for k in (-.05, .05):
    tr.lathe([(R + k + .009, .011), (R + k + .003, .016), (R + k + .005, .034), (R + k - .005, .034), (R + k - .003, .016), (R + k - .009, .011)], (0, 0, 0), "steel", 64, caps=False)
tn = r.part("train", (0, .034, 0), idle=dict(spin=[0, 13, 0]), loose=True)


class Car:
    """A vehicle on the track, k metres behind the front, heading clockwise from above."""

    def __init__(self, k):
        a = -k / R
        self.yaw = math.degrees(a) + 90
        self.m = place((math.sin(a) * R, 0, math.cos(a) * R), (0, self.yaw, 0))

    def q(self, x, y, z):
        return tuple(self.m @ Vector((x, y, z)))

    def box(self, size, at, mat, bevel=.004, **kw):
        tn.box(size, self.q(*at), mat, (0, self.yaw, 0), bevel=bevel, **kw)

    def lie(self, shape, at, mat, seg=16, way="z", **kw):
        """Something turned, lying along the car or across it."""
        tn.lathe(shape, self.q(*at), mat, seg, (90, self.yaw + {"z": 0, "x": 90, "-x": -90, "-z": 180}[way], 0), **kw)

    def stand(self, shape, at, mat, seg=14, **kw):
        tn.lathe(shape, self.q(*at), mat, seg, (0, self.yaw, 0), **kw)

    def wheels(self, zs, rad, hub="velvet_red"):
        for z in zs:
            self.lie([(.006, -.058), (.006, .058)], (0, rad, z), "steel", 8, "x")
            for x, way in ((-1, "-x"), (1, "x")):
                self.lie([(0, 0), (rad + .0055, 0), (rad + .0055, .0045), (rad, .0055), (rad, .017), (rad * .80, .017)], (x * .0415, rad, z), "ink", 12, way, caps=False)
                self.lie([(rad * .80, .017), (rad * .24, .012), (0, .021)], (x * .0415, rad, z), hub, 12, way, caps=False)

    def buffers(self, z, way):
        self.box((.128, .026, .010), (0, .066, z), "velvet_red", .003)
        for x in (-1, 1):
            self.lie([(.005, 0), (.005, .012), (.012, .013), (0, .018)], (x * .044, .066, z + (.004 if way == "z" else -.004)), "steel", 10, way, caps=False)


def loco(c):
    c.box((.104, .016, .30), (0, .060, 0), "ink")
    c.box((.136, .010, .32), (0, .078, 0), "deco_blue_gloss", .003)
    c.wheels((-.075, .005), .034)
    c.wheels((.085,), .024)
    c.buffers(.155, "z")
    c.lie([(.048, 0), (.050, .004), (.050, .185), (.052, .186), (.052, .245), (.046, .252), (0, .253)], (0, .134, -.10), "deco_blue_gloss", 28, caps=False)
    for z in (-.045, .015, .080):
        c.lie([(.0502, 0), (.0522, .003), (.0502, .006)], (0, .134, z), "brass", 24, caps=False)
    c.lie([(.047, 0), (.047, .004), (.040, .007), (.012, .010), (.008, .016), (0, .017)], (0, .134, .150), "ink", 28, caps=False)
    c.box((.070, .030, .235), (0, .094, .02), "ink", .004)
    c.stand([(.021, 0), (.015, .010), (.013, .040), (.016, .058), (.024, .066), (.024, .072), (.017, .073), (.012, .060), (0, .058)], (0, .178, .115), "ink", 20, caps=False)
    c.stand([(.0243, .064), (.0255, .068), (.0243, .073)], (0, .178, .115), "brass", 20, caps=False)
    c.stand([(.022, 0), (.019, .008), (.019, .022), (.013, .032), (0, .036)], (0, .178, .045), "brass", 20, caps=False)
    c.stand([(.010, 0), (.007, .010), (.009, .020), (0, .026)], (0, .180, -.015), "brass", 14, caps=False)
    # The lamp on the front, in a holder.
    c.box((.022, .012, .016), (0, .186, .143), "ink", .002)
    c.lie([(.013, -.012), (.015, 0), (.015, .010), (.0125, .012)], (0, .204, .143), "brass", 16)
    c.lie([(.0122, 0), (.008, .005), (0, .006)], (0, .204, .1552), "fairy_warm", 16, caps=False)
    # The cab: a front with two windows, low sides, posts and a roof you could stand a cup on.
    c.box((.118, .071, .008), (0, .119, -.075), "velvet_red", .002)
    for x in (-1, 1):
        c.box((.008, .072, .092), (x * .058, .119, -.112), "velvet_red", .002)
        for z in (-.075, -.154):
            c.box((.008, .080, .008), (x * .058, .192, z), "velvet_red", .002)
        c.box((.004, .006, .094), (x * .0635, .156, -.112), "brass", 0)
        c.lie([(.0015, 0), (.0015, .16)], (x * .055, .150, -.07), "brass", 6)
    c.box((.010, .080, .008), (0, .192, -.075), "velvet_red", .002)
    top_ = lambda u, v: Vector((lerp(-.076, .076, u), .232 + .022 * (1 - (2 * u - 1) ** 2), lerp(-.172, -.058, v)))
    tn.sheet(lambda u, v: c.q(*top_(u, v)), 10, 1, "ink")
    tn.sheet(lambda u, v: c.q(*(top_(1 - u, v) - UP * .006)), 10, 1, "ink")
    for v in (0, 1):
        tn.sheet(lambda u, w: c.q(*(top_(u if v else 1 - u, v) - UP * .006 * (1 - w))), 10, 1, "ink")
    for u in (0, 1):
        tn.sheet(lambda w, v: c.q(*(top_(u, v if u else 1 - v) - UP * .006 * (w))), 1, 1, "ink")
    c.box((.11, .034, .010), (0, .100, -.152), "ink", .002)


def truck(paint, load, tall=.050):
    def build(c):
        c.box((.092, .016, .235), (0, .056, 0), "ink")
        c.wheels((-.072, .072), .026)
        for z, way in ((.116, "z"), (-.116, "-z")):
            c.buffers(z, way)
        c.box((.132, .010, .236), (0, .080, 0), "walnut", .002)
        y = .085 + tall / 2
        for x in (-1, 1):
            c.box((.009, tall, .236), (x * .0615, y, 0), paint, .002)
            for z in (-.075, 0, .075):
                c.box((.005, tall + .004, .010), (x * .067, y, z), "brass", 0)
        for z in (-1, 1):
            c.box((.116, tall, .009), (0, y, z * .1135), paint, .002)
        load(c, .085)
    return build


def coal(c, y):
    c.box((.112, .026, .216), (0, y + .013, 0), "ink", .002)
    for i in range(9):
        tn.rock(rng.uniform(.015, .023), c.q(rng.uniform(-.042, .042), y + .030 + rng.uniform(0, .010), rng.uniform(-.092, .092)), "ink", (1, .8, 1), .6, 1, smooth=False)


def rider(c, y):
    c.box((.108, .012, .10), (0, y + .006, -.02), "ceri_pink", .005)
    bunny(tn, c.q(0, y + .010, -.02), c.yaw, .17, "#ffffff", seg=10)


def parcels(c, y):
    for x, z, s, turn, design in ((-.026, -.066, (.048, .062, .066), 8, 0), (.030, -.060, (.050, .044, .070), -6, 1), (0, .022, (.094, .054, .070), 4, 3), (.004, .080, (.074, .040, .036), -5, 5)):
        wrapped_small(c.q(x, y, z), s, c.yaw + turn, design)


def wrapped_small(at, size, yaw, design):
    wrapped(tn, at, size, yaw, design, GOLD, False)
    w, h, d = size
    q = place(at, (0, yaw, 0)) @ Vector((0, h / 2, 0))
    tn.box((w + .006, h + .006, .008), tuple(q), "ribbon", (0, yaw, 0), bevel=0, colour=GOLD)
    tn.box((.008, h + .009, d + .006), tuple(q), "ribbon", (0, yaw, 0), bevel=0, colour=GOLD)


gaps = [0, .335, .625, .915]
for k, build in zip(gaps, (loco, truck("deco_blue_gloss", coal, .062), truck("verdigris_gloss", rider), truck("velvet_red", parcels))):
    build(Car(k))
for a, b in zip(gaps, gaps[1:]):
    # A link from one to the next, along the curve.
    lo, hi_ = a + (.150 if a == 0 else .112), b - .112
    tn.tube([(math.sin(-v / R) * R, .058, math.cos(-v / R) * R) for v in (lo, (lo + hi_) / 2, hi_)], .0055, "steel", seg=8)
r.spot("sound", (0, .2, 0), clip="loop_hum", volume=.05, reach=5, near=1)

# -- four curved benches with the ways through left open between them ---------------------------------------
IN, OUT = 3.07, 3.56
for i in range(4):
    c = math.radians(45 + 90 * i)
    b = r.part("bench", solid=True)

    def around(half, nu, shape, mat, bench=b, ends=True):
        """A section, (out, up) going round it, swept along the bench."""
        m = len(shape)
        ang = lambda u: c + half * (2 * u - 1)
        bench.sheet(lambda u, v: (math.sin(ang(u)) * shape[round(v * m) % m][0], shape[round(v * m) % m][1], math.cos(ang(u)) * shape[round(v * m) % m][0]), nu, m, mat)
        if ends:
            for e in (0, 1):
                o = bmesh.new()
                vs = [o.verts.new((math.sin(ang(e)) * x, y, math.cos(ang(e)) * x)) for x, y in (shape if e else shape[::-1])]
                o.faces.new(vs)
                bench._take(o, mat, Matrix())
    around(.505, 10, [(IN + .08, 0), (IN + .08, .06), (OUT - .08, .06), (OUT - .08, 0)][::1], "ink")
    around(.525, 10, [(IN + .045, .055), (IN + .045, .355), (OUT - .045, .355), (OUT - .045, .055)], "verdigris")
    for y in (.085, .315):
        around(.529, 10, [(OUT - .050, y - .012), (OUT - .050, y + .012), (OUT - .037, y + .009), (OUT - .037, y - .009)], "brass")
    # Fielded panels, as on a proper settle.
    for j in range(5):
        a = c + .505 * (2 * (j + .5) / 5 - 1)
        for rad, face, wide, deep in ((OUT - .045, 0, .56, .016), (IN + .038, 180, .49, .024)):  # the inner ones stand further out, being flat across a hollow
            b.box((wide, .165, deep), (math.sin(a) * rad, .20, math.cos(a) * rad), "verdigris_gloss", (0, math.degrees(a) + face, 0), bevel=.007)
    around(.552, 10, [(IN, .358), (IN - .006, .372), (IN - .006, .398), (IN + .004, .412), (OUT - .004, .412), (OUT + .006, .398), (OUT + .006, .372), (OUT, .358)], "walnut")
    # Three cushions, each stuffed fuller in the middle, with a cord round them.
    for j in (-1, 0, 1):
        a0, half = c + j * .357, .172

        def pad(u, v, a0=a0, half=half):
            s, q = 2 * u - 1, 2 * v - 1
            puff = ((1 - s ** 6) * (1 - q ** 6)) ** .5
            a = a0 + half * s
            rad = lerp(IN + .035, OUT - .035, v)
            return math.sin(a) * rad, .450 + .038 * puff + .010 * (1 - s * s) * (1 - q * q), math.cos(a) * rad
        b.sheet(pad, 7, 5, "velvet_blue")
        edge = [(s, 0) for s in (k / 8 for k in range(8))] + [(1, k / 3) for k in range(3)] + [(1 - k / 8, 1) for k in range(8)] + [(0, 1 - k / 3) for k in range(3)]
        loop = [Vector(pad(u, v)) for u, v in edge]
        around_ = loop + loop[:1]
        b.tube(around_, .0075, "brass_dull", seg=3, caps=False)
        low = [Vector((q.x, .410, q.z)) for q in around_]
        b.sheet(lambda u, v: low[round(u * 22)].lerp(around_[round(u * 22)], v), 22, 1, "velvet_blue")
        for s in (-.5, .5):
            u = .5 + s / 2 * 1.02
            q = pad(u, .5)
            b.lathe([(.015, -.004), (.013, .004), (0, .007)], (q[0], q[1], q[2]), "brass_dull", 8, caps=False)
    for k in (-.357, 0, .357):
        a = c + k
        r.spot("seat", (math.sin(a) * 3.32, .505, math.cos(a) * 3.32), (0, math.degrees(a), 0), name="bench")
r.spot("bits", (0, 6.5, 0), of="snow", size=[11, 12, 11], rate=22)
r.air(bounds=((0, 5, 0), (8, 11, 8)))
r.save()
