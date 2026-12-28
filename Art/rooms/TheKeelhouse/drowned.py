"""The trees that the sea came up round, for the room and for the pictures of the ones further off (make_far.py). After the fluted
trunks of Cor's Keelhouse, which open at the top into a rippled lip, as they would be after some years of standing in salt water: hollow,
the lip torn, half the bark gone, the foot spread in buttresses like a bald cypress, and things living on them."""
import math
import random

import bmesh
from kit import mix
from mathutils import Matrix, Vector, noise

TAU, UP = 2 * math.pi, Vector((0, 1, 0))
SEA, FOOT = -1.05, -1.9
V = lambda *a: Vector(a)
lerp = lambda a, b, k: a + (b - a) * k
smooth = lambda k: (lambda t: t * t * (3 - 2 * t))(max(0, min(1, k)))
key = lambda q: (round(q[0], 4), round(q[1], 4), round(q[2], 4))


def pearl(q, shade):
    """Pale rose at the top and the blue of the evening lower down; at the foot what the tide does: a wet line, one of salt, a band of
    barnacles, weed, and the dark."""
    y = q.y + .16 * noise.noise(Vector((q.x * 2.3, q.y * .7, q.z * 2.3)))
    c = mix("#d9d4e4", "#ffffff", smooth((y - .4) / 2.4))
    c = mix(c, "#ffe2dc", smooth((y - 2.5) / 4) * .7)
    for top, low, tint in ((.35, -.10, "#a79fb0"), (-.22, -.32, "#f2ecdf"), (-.42, -.55, "#8f8b78"), (-.62, -.80, "#55694c"), (-.90, -1.08, "#1f3a38")):
        c = mix(c, tint, smooth((top - y) / (top - low)))
    return mix("#3a3450", c, max(0, min(1, shade)))


def skin(p, rings, mat, uv, shades, tint=pearl, close=False):
    """A skin over rings of as many points each, that may fold back into itself: the first two say which way is out. uv(row, i) is asked
    with i up to the number of points, so that the picture goes round without a jump."""
    b = bmesh.new()
    layer = b.loops.layers.uv.new("UVMap")
    n, seen = len(rings[0]), {}
    vs = [[b.verts.new(q) for q in ring] for ring in rings]
    for ring, light in zip(vs, shades):
        for v, s in zip(ring, light):
            seen[key(v.co)] = s
    mid = sum((v.co for v in vs[0]), Vector()) / n
    a, c, d = vs[0][0].co, vs[0][1].co, vs[1][0].co
    flip = (c - a).cross(d - a).dot((a + c) / 2 - mid) < 0
    for j, (lo, hi) in enumerate(zip(vs, vs[1:])):
        for i in range(n):
            k = (i + 1) % n
            quad = [(lo[i], j, i), (lo[k], j, i + 1), (hi[k], j + 1, i + 1), (hi[i], j + 1, i)]
            f = b.faces.new([v for v, *_ in (quad[::-1] if flip else quad)])
            for l, (_, row, m) in zip(f.loops, quad[::-1] if flip else quad):
                l[layer].uv = uv(row, m)
    if close:
        f = b.faces.new(vs[-1][::-1] if flip else vs[-1])
        for l in f.loops:
            l[layer].uv = (l.vert.co.x * .6, l.vert.co.z * .6)
    p._take(b, mat, Matrix(), uv="keep", soft_to=62, colour=lambda q: tint(q, seen.get(key(q), .9)))


def limb(p, own, path, radii, mat, seg, end, tile, dark=.55):
    """A branch along points. end: 'spike', 'stub' (snapped off, and hollow a little way) or 'lip' (it opens, and is torn). seg: an even
    number, or the picture has nowhere to turn back."""
    pts, rings, shades, run = [Vector(q) for q in path], [], [], [0]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1] + (b - a).length)
    x = None
    turn, last = own.uniform(0, 6), len(pts) - 1
    for i, (c, rad) in enumerate(zip(pts, radii)):
        d = (pts[min(i + 1, last)] - pts[max(i - 1, 0)]).normalized()
        x = (d.cross(V(.31, .22, 1)) if x is None else x - d * x.dot(d)).normalized()
        y = d.cross(x)
        lip = end == "lip" and i >= last - 1
        ring, light = [], []
        for m in range(seg):
            a = TAU * m / seg
            bump = noise.noise(Vector((math.cos(a) * 1.3 + turn, run[i] * 2.6, math.sin(a) * 1.3)))
            q = rad * (1 + .30 * bump)
            off = 0
            if i == last and end != "spike":
                off = rad * (own.uniform(-.9, 1.3) if end == "stub" else .8 * math.sin(2 * a + turn) + own.uniform(-.35, .5))
            ring.append(c + (x * math.cos(a) + y * math.sin(a)) * q + d * off)
            light.append((.86 + .5 * bump) * lerp(dark, 1, smooth(run[i] / (radii[0] * 5))) * (1 if lip else 1))
        rings.append(ring)
        shades.append(light)
    if end != "spike":  # what there is to see down it
        d = (pts[-1] - pts[-2]).normalized()
        for back, k, s in ((.12, .74, .45), (1.7, .05, .02)):
            c = pts[-1] - d * radii[-1] * back
            rings.append([lerp(c, q - d * radii[-1] * back, k) for q in rings[last]])
            shades.append([s] * seg)
        run += [run[-1] + radii[-1] * .3, run[-1] + radii[-1] * 1.6]
    wide = max(.12, min(.5, TAU * max(radii[1:]) / tile * .5))  # there and back again, so that it meets itself
    u0, v0 = own.random(), own.random()
    skin(p, rings, mat, lambda row, i: (u0 + wide * (1 - abs(1 - 2 * i / seg)), v0 + run[row] / tile), shades)
    return pts


def drowned(p, at, high, seed, kind="lip", near=True, wood="trunk", beard="beard", gills="gills", eye=None, clear=lambda q: True, tile=1.5, growth=None, roots=None):
    """kind: 'lip', whole but for a tear; 'snag', snapped off, all splinters; 'fork', with a second stem nearly as thick. eye: where
    people stand, for what is only worth having on that side. growth: another part, for what moves in the wind. clear(point): whether a root may come up there. roots: whether it has any; those that are near do."""
    own, (x, z), hairy = random.Random(seed * 7919 + 5), at, growth or p
    R, tall = high * .066, high - FOOT
    lean = V(math.sin(seed * 2.3) * .60, 0, math.cos(seed * 1.9) * .60)
    wind = own.uniform(1.4, 2.6) * own.choice((-1, 1))
    lobes = own.choice((5, 6, 7))
    phase = [own.uniform(0, TAU) for _ in range(6)]
    n = 28 if near else 13
    centre = lambda k: V(x, FOOT + tall * k, z) + lean * k * k + V(.13 * math.sin(6 * k + phase[0]) * k, 0, .13 * math.sin(5 * k + phase[1]) * k)
    facing = math.atan2(z - eye[1], eye[0] - x) if eye else own.uniform(0, TAU)
    # Where it is torn, and how far down. It opens to the side that people see it from, more or less.
    split, deep, broad = facing + own.uniform(-1.1, 1.1), {"lip": 2.6, "fork": 1.8, "snag": 5.2}[kind] * R * own.uniform(.8, 1.2), own.uniform(.42, .62)
    burls = [(own.uniform(0, TAU), own.uniform(.22, .74), own.uniform(.14, .30), own.uniform(.28, .5)) for _ in range(5 if near else 2)]
    flare = {"lip": 1.62, "fork": 1.34, "snag": .78}[kind]
    apart = lambda a, b: (a - b + math.pi) % TAU - math.pi
    jag = [own.uniform(-1, 1) for _ in range(n)]

    def rim(a, m):
        """How far above its own height the wall ends."""
        if kind == "snag":
            up = R * (.9 * math.sin(2 * a + phase[2]) + .6 * math.sin(5 * a + phase[3]) + 1.15 * jag[m % n])
        else:
            up = R * (.66 * math.sin(4 * a + phase[2]) + .42 * math.sin(7 * a + phase[3]) + .20 * jag[m % n])
        return up - deep * math.exp(-(apart(a, split) / broad) ** 2)

    def body(k, a):
        """How thick it is there, and how much light its grooves let in."""
        y = FOOT + tall * k - SEA
        spread = math.exp(-max(0, y) / .85)
        w = a + wind * k + .25 * math.sin(2 * a + phase[4])
        ridge = 1 - 2 * abs(math.sin(lobes * w / 2 + phase[5])) ** 1.6 if near else math.cos(lobes * w + phase[5])
        fine = math.sin(11 * a - 5 * k + phase[2]) if near else 0
        t = smooth((k - .72) / .28)
        size = lerp(.58 + .12 * (1 - k) ** 2, flare, t ** 1.4) + .62 * spread
        out = 1 + (.085 + .30 * spread) * ridge + .030 * fine
        for b, h, much, wide in burls:
            out += much * math.exp(-(apart(a, b) / wide) ** 2 - ((k - h) * tall / (R * 1.1)) ** 2)
        return R * size * out, .74 + .30 * ridge + .07 * fine
    BREAK = .62
    rows = (0, .055, .09, .125, .165, .21, .27, .34, .42, .50, .57, .62, .68, .74, .80, .86, .92, .965, 1) if near else (0, .10, .16, .24, .36, .50, .62, .74, .85, .94, 1)
    rings, shades, run = [], [], []
    for k in rows:
        ring, light = [], []
        for m in range(n):
            a = TAU * m / n
            h = k if k <= BREAK else BREAK + (1 + rim(a, m) / tall - BREAK) * (k - BREAK) / (1 - BREAK)
            q, s = body(min(1, h) if kind != "snag" else h, a)
            curl = 1 + (.10 * smooth((k - .9) / .1) if kind != "snag" else 0)
            ring.append(centre(h) + V(math.cos(a) * q * curl, 0, -math.sin(a) * q * curl))
            light.append(s)
        rings.append(ring)
        shades.append(light)
        run.append(FOOT + tall * k)
    # Inside: the thickness of the wall, and then down into the dark.
    for k, thin, s in ((1, .84, .62), (.93, .74, .34), (.80, .62, .12)) + ((((.68, .5, .02),)) if near else ()):
        ring = []
        for m in range(n):
            a = TAU * m / n
            h = BREAK + (1 + rim(a, m) / tall - BREAK) * (k - BREAK) / (1 - BREAK) - (.02 if k == 1 else 0) / tall
            q = body(min(1, h), a)[0] * thin
            ring.append(centre(h) + V(math.cos(a) * q, 0, -math.sin(a) * q))
        rings.append(ring)
        shades.append([s] * n)
        run.append(run[-1] + (.08 if k == 1 else tall * .1))
    c = centre(.60)
    rings.append([c + V(math.cos(TAU * m / n), 0, -math.sin(TAU * m / n)) * .01 for m in range(n)])
    shades.append([0] * n)
    run.append(run[-1] + .6)
    v0, round_ = own.random(), 1 if near or R < .55 else 1
    skin(p, rings, wood, lambda row, i: (round_ * i / n + .05 * wind * run[row] / tile, v0 + run[row] / (tile * 1.35)), shades)

    # -- what it holds out --
    hangs = []

    def arm(t0, a, long, rad, end, rise, depth=0):
        """Out of the trunk, down a little with its own weight, and up again wherever there was light."""
        o = V(math.cos(a), 0, -math.sin(a))
        c = centre(t0)
        skin_ = body(t0, a)[0]
        steps = 7 if near else 5
        path, d = [c + o * skin_ * .35], (o + UP * own.uniform(.05, .45)).normalized()
        q = c + o * (skin_ * .98)
        path.append(q)
        for i in range(steps - 1):
            f = (i + 1) / (steps - 1)
            want = (o * (1 - .75 * f * rise) + UP * (rise * 1.5 * f - .28 * (1 - rise) + own.uniform(-.38, .38)) + V(own.uniform(-1, 1), 0, own.uniform(-1, 1)) * .42).normalized()
            d = (d * .45 + want * .75).normalized()
            q = q + d * long / (steps - 1)
            path.append(q)
        taper = {"spike": .12, "stub": .55, "lip": .60}[end]
        radii = [rad * 1.75, rad * 1.30] + [rad * lerp(1, taper, ((i + 1) / (steps - 1)) ** .9) for i in range(steps - 1)]
        if end == "lip":
            radii[-1] = rad * own.uniform(1.25, 1.6)
        limb(p, own, path, radii, wood, 8 if near else 4, end, tile)
        for i in range((3 if near else 1) if end != "stub" else 1):        # it forks, and what it forks into is broken too
            j = own.randrange(3, len(path) - 1) if len(path) > 4 else 2
            s = (path[j] - path[j - 1]).normalized()
            side = s.cross(V(own.uniform(-1, 1), own.uniform(-.4, 1), own.uniform(-1, 1))).normalized()
            w, L = (s * .5 + side + UP * own.uniform(-.25, .5)).normalized(), long * own.uniform(.22, .46)
            twig = [path[j], path[j] + w * L * .4, path[j] + (w + side * .3 + UP * own.uniform(-.2, .3)) * L * .75, path[j] + (w * 1.1 + UP * own.uniform(-.1, .45)) * L]
            limb(p, own, twig, [radii[j] * .62, radii[j] * .42, radii[j] * .30, radii[j] * .10], wood, 4, "spike", tile, .8)
            hangs.append((twig[1], twig[2]))
        hangs.extend(zip(path[2:], path[3:]))
    if kind == "fork":
        a = split + math.pi + own.uniform(-.5, .5)
        arm(.40, a, high * .46, R * .40, "lip", 1.0)
    count = (4 if kind != "snag" else 3) if near else 3
    for i in range(count):
        t0, a = .36 + .40 * ((i * .618 + seed * .37) % 1), i * 2.39996 + seed * 1.7
        if kind == "snag":
            t0 *= .86
        arm(t0, a, high * own.uniform(.15, .27), R * own.uniform(.20, .30), ("lip", "spike", "stub", "spike")[i % 4], own.uniform(.15, .95))
    for i in range(4 if near else 1):                                       # and where there were others
        t0, a = own.uniform(.20, .66), own.uniform(0, TAU)
        o, q, c = V(math.cos(a), own.uniform(-.1, .5), -math.sin(a)), body(t0, a)[0], centre(t0)
        w, L = R * own.uniform(.13, .24), own.uniform(.12, .34)
        limb(p, own, [c + o * q * .5, c + o * q * .98, c + o * (q + L)], [w * 1.6, w * 1.15, w * .8], wood, 6, "stub", tile, .7)

    # -- what lives on it --
    if beard and hangs:
        for i in range(11 if near else 5):
            a, b = hangs[own.randrange(len(hangs))]
            c, w, L = a.lerp(b, own.random()), own.uniform(.26, .50), own.uniform(.55, 1.25)
            if c.y < 1.3:
                continue
            L = min(L, c.y - .3)
            d = (b - a)
            d.y *= .5
            d = d.normalized()
            for spin in ((0, 1.25) if near and i % 3 else (0,)):
                spin += .45 * math.sin(i * 2.4)  # or two that hang from one branch lie in one plane
                s = d * math.cos(spin) + UP.cross(d).normalized() * math.sin(spin)
                cell, bend = own.randrange(4), own.uniform(-.10, .10)
                hairy.sheet(lambda u, v: c + s * ((u - .5) * w) - UP * (v * L - .03) + UP.cross(s) * bend * v * v, 1, 3 if near else 1, beard, uv_scale=(.25, -1), uv_at=(cell * .25, 1),
                        colour=mix("#c9cfc2", "#8f93a4", own.random()), sway=lambda q: .1 + .9 * max(0, min(1, (c.y - q.y) / L)))
    if near:
        # Weed round its foot, up to where the sea comes.
        low, up = (SEA - .12 - FOOT) / tall, (-.52 - FOOT) / tall

        def skirt(u, v):
            a = -TAU * u
            k = lerp(up, low, v)
            q = body(k, a)[0] + .018 + .05 * v
            return centre(k) + V(math.cos(a) * q, .06 * math.sin(5 * a + seed), -math.sin(a) * q)
        hairy.sheet(skirt, 24, 1, beard, uv_scale=(2, -.62), uv_at=(own.randrange(4) * .25, 1), colour=lambda q: mix("#7f9468", "#2f5148", smooth((-.6 - q.y) / .5)), sway=0)
    if near or roots:
        # Roots that come up out of the sea and go down again, and knees.
        for i in range(lobes):
            a = TAU * (i + .5) / lobes + own.uniform(-.25, .25) - wind * .1
            o, c, q = V(math.cos(a), 0, -math.sin(a)), centre(.05), body(.12, a)[0]
            far = own.uniform(1.0, 1.9)
            line = [c + o * q * .4 + UP * (SEA + .55 - c.y), c + o * (q + far * .22) + UP * (SEA + .30 - c.y), c + o * (q + far * .55) + UP * (SEA + own.uniform(-.02, .13) - c.y), c + o * (q + far) + UP * (SEA - .5 - c.y)]
            if clear(line[2]) and clear(line[3]):
                limb(p, own, line, [R * .34, R * .26, R * .17, R * .05], wood, 8 if near else 6, "spike", tile, .9)
        for i in range(5 if near else 1):
            a, q = own.uniform(0, TAU), own.uniform(1.0, 2.1)
            c = V(x + math.cos(a) * q, 0, z - math.sin(a) * q)
            if not clear(c):
                continue
            up, w, t = SEA + own.uniform(.10, .46), own.uniform(.055, .10), V(own.uniform(-.06, .06), 0, own.uniform(-.06, .06))
            limb(p, own, [c + UP * (SEA - .35), c + UP * SEA + t * .4, c + UP * lerp(SEA, up, .6) + t, c + UP * up + t * 1.4], [w * 1.6, w * 1.15, w * .8, w * .30], wood, 6, "spike", tile, 1)
        # Shelves of fungus, one above the other, where people can see them.
        if gills and seed % 2 == 0:
            a0, h = facing + own.uniform(-.5, .5), own.uniform(.25, .9)
            for i in range(5):
                a, y, w = a0 + own.uniform(-.38, .38), h + i * own.uniform(.13, .22), own.uniform(.07, .15) * (1 - .08 * i)
                k = (y - FOOT) / tall
                o, q, c = V(math.cos(a), 0, -math.sin(a)), body(k, a)[0], centre(k)
                s, wav = V(math.sin(a), 0, math.cos(a)), own.uniform(0, 6)

                def shelf(u, v, under=0):
                    b = math.pi * (u - .5)
                    out = w * (1 + .10 * math.sin(b * 5 + wav)) * v
                    return c + o * (q - .02 + math.cos(b) * out) + s * (math.sin(b) * out * 1.25) + UP * ((.030 * (1 - v ** 3) if not under else -.045 * (1 - v)) + .012 * math.sin(b * 3 + wav) * v)
                p.sheet(lambda u, v: shelf(1 - u, v), 8, 2, wood, uv_scale=(.3, .12), colour=lambda g: mix("#c98f6a", "#fff3e2", smooth(((g - c - o * q).length - w * .35) / (w * .6))))
                p.sheet(lambda u, v: shelf(u, v, 1), 8, 1, gills, uv_scale=(1, 1))
    return p
