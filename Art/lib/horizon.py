"""What is a long way off: hills, woods and islands that go pale with distance, so that a room does not stop at a wall of
one colour. All of it wears one material that nothing lights, so its colours are the ones given here, and then the room's
fog. For the last of it to vanish, r.air(fog=...) has to be the colour that the sky has at the horizon.

    air = horizon.linear("#8398a0", .95)                  # the sky's _Low
    far = horizon.Far(r, "far_wood", air, .35)            # a part, and its material of the same name
    far.ridge((7, 0, 2), 40, lambda a: 6, 0, "#34474a")
    far.done()
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector

from kit import rgb


def linear(colour, bright=1.0):
    """'#rrggbb*bright', as it is written for a sky, in linear light."""
    return tuple(v * bright for v in rgb(colour))


def blend(a, b, f):
    f = max(0, min(1, f))
    return tuple(x + (y - x) * f for x, y in zip(rgb(a), rgb(b)))


class Far:
    def __init__(self, room, name, air, power, seed=1):
        """air: what everything fades to. power: a little more than the brightest colour in it, in linear light. The
        colours are kept as parts of that, so that dark ones are not rounded off."""
        room.mat(name, "#000000", gloss=0, glow="#ffffff", power=power, twosided=True)
        self.part, self.name = room.part(name, loose=True, thin=True), name
        self.air, self.power = rgb(air), power
        self.rng = random.Random(seed)
        self.points, self.colours, self.faces = [], [], []

    def add(self, points, colours, faces):
        n = len(self.points)
        self.points += [Vector(p) for p in points]
        self.colours += [rgb(c) for c in colours]
        self.faces += [tuple(n + i for i in f) for f in faces]

    def strip(self, rows, colours, closed=False):
        """A skin over rows of points, the same number in each, with a colour for every point."""
        n = len(rows[0])
        self.add([p for row in rows for p in row], [c for row in colours for c in row],
                 [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(rows) - 1) for i in range(n if closed else n - 1)])

    def ridge(self, centre, away, top, foot, colour, n=72, start=0, sweep=360, rows=(0, .45, 1), mist=(1, .5, 0), lean=0):
        """Something long that stands round a centre: a far shore, a row of hills. top(degrees) is how high it is there,
        above foot; away may be such a function too. Degrees go round from +z to +x. mist: how much of the air each row has
        in it; lean: how far the top lies back."""
        x, y, z = centre
        reach = away if callable(away) else (lambda a: away)
        low = foot if callable(foot) else (lambda a: foot)
        whole = sweep >= 360
        turn = [start + sweep * i / (n if whole else n - 1) for i in range(n)]
        at = lambda a, k: (x + math.sin(math.radians(a)) * (reach(a) + lean * k), y + low(a) + top(a) * k, z + math.cos(math.radians(a)) * (reach(a) + lean * k))
        tint = colour if callable(colour) else (lambda a: colour)
        self.strip([[at(a, k) for a in turn] for k in rows], [[blend(tint(a), self.air, m) for a in turn] for m in mist], whole)

    def fir(self, at, eye, tall, wide, dark, tip, tiers=8, tips=5, mist=0, up=3.0, bare=.07):
        """A fir with the side of it that eye can see: skirts of boughs, dark where the ones above shade them. mist: how much
        of the air lies about its foot, and up how many metres."""
        rng, (x, y, z) = self.rng, at
        face = math.atan2(eye[0] - x, eye[2] - z)
        lean = rng.uniform(-.02, .02) * tall
        air = lambda c, h: blend(c, self.air, mist * max(0, 1 - h / up) ** 1.5)
        pole = tall * .011 + .03
        side = (math.cos(face), -math.sin(face))
        self.add([(x - side[0] * pole, y - .6, z - side[1] * pole), (x + side[0] * pole, y - .6, z + side[1] * pole), (x + lean * .2 * side[0], y + tall * .3, z + lean * .2 * side[1])],
                 [air(dark, 0), air(dark, 0), air(dark, tall * .3)], [(0, 1, 2)])
        for t in range(tiers):
            f = t / tiers
            base, head = tall * (bare + (1 - bare) * f ** .92), tall * min(1, bare + (1 - bare) * ((t + 1.75) / tiers) ** .92)
            reach = wide * (1 - f) ** .85 * rng.uniform(.82, 1.12) + .05 * wide
            off = lean * f
            n = tips * 2 - 1
            pts, cols = [(x + side[0] * off, y + head, z + side[1] * off)], [air(blend(dark, tip, .10), head)]
            for i in range(n):
                a = face + math.radians(-96 + 192 * i / (n - 1) + rng.uniform(-9, 9))
                out = i % 2 == 0
                q = reach * (rng.uniform(.78, 1.16) if out else rng.uniform(.62, .76))
                h = base + (rng.uniform(-.30, .12) if out else rng.uniform(.10, .30)) * tall / tiers
                pts.append((x + side[0] * off + math.sin(a) * q, y + h, z + side[1] * off + math.cos(a) * q))
                cols.append(air(blend(dark, tip, rng.uniform(.55, 1) if out else .22), h))
            self.add(pts, cols, [(0, i, i + 1) for i in range(1, n)])

    def crown(self, at, eye, rad, dark, tip, squash=.8, lobes=6, leaves=7, mist=0):
        """The head of a leafy tree, on the side that eye can see: a dark mass with a ragged edge, and sprays of hanging leaves
        over it, the light on the upper ones. lobes: how many sprays; leaves: how many in each."""
        rng, at = self.rng, Vector(at)
        near = (Vector(eye) - at).normalized()
        side = Vector((0, 1, 0)).cross(near).normalized()
        up = near.cross(side)
        put = lambda u, v, w: at + side * u + up * v + near * w
        tone = lambda f: blend(blend(dark, tip, max(0, min(1, f))), self.air, mist)
        turn, n = rng.uniform(0, 6.28), 6 if lobes > 2 else 5
        pts, cols = [put(0, .1 * rad, 0)], [tone(.12)]
        for i in range(2 * n):
            a, k = turn + 3.1416 * (i + rng.uniform(-.3, .3)) / n, rad * (rng.uniform(.62, .84) if i % 2 else rng.uniform(.46, .58))
            pts.append(put(math.cos(a) * k, math.sin(a) * k * squash, 0))
            cols.append(tone(.05 + .12 * math.sin(a)))
        self.add(pts, cols, [(0, 1 + i, 1 + (i + 1) % (2 * n)) for i in range(2 * n)])
        first = rng.uniform(0, 6.28)
        for k in range(lobes):  # from the top at the back to the bottom in front
            f = (k + .5) / lobes
            a, q = first + k * 2.4, rad * rng.uniform(.52, .72)
            u, v, w = math.cos(a) * rad * rng.uniform(.35, .58), (.58 - .95 * f) * rad * squash, rad * (.14 + .34 * f)
            light, spin = rng.uniform(.62, 1) - .42 * f, rng.uniform(0, 6.28)
            for i in range(leaves):
                b = spin + 6.2832 * (i + rng.uniform(-.34, .34)) / leaves
                down = .5 - .5 * math.sin(b)
                size = q * (.62 + .42 * down) * rng.uniform(.75, 1.25)
                wide = size * rng.uniform(.23, .30)
                c, s = math.cos(b), math.sin(b)
                rise = lambda t: v + (s * t * (.55 + .45 * down) - .16 * t * t) * size  # they hang
                back = w - .10 * rad * (i % 2)
                root, mid, end = (u + c * size * .06, rise(.06)), (u + c * size * .5, rise(.5)), (u + c * size, rise(1))
                dx, dy = end[0] - root[0], end[1] - root[1]
                m = max(.01, math.hypot(dx, dy))
                dx, dy = -dy / m * wide, dx / m * wide
                lit = light + rng.uniform(-.14, .14) - .20 * down
                self.add([put(*root, back + .10 * rad), put(mid[0] + dx, mid[1] + dy, back), put(*end, back - .06 * rad), put(mid[0] - dx, mid[1] - dy, back)],
                         [tone(lit - .38), tone(lit + .08), tone(lit + .02), tone(lit - .12)], [(0, 1, 2), (0, 2, 3)])

    def bush(self, at, rad, dark, tip, tall=.5, n=8):
        """Something low with its leaves spread out, to look down on."""
        rng, (x, y, z) = self.rng, at
        pts, cols, turn = [(x, y + rad * tall * .55, z)], [blend(dark, tip, .35)], rng.uniform(0, 6.28)
        for i in range(2 * n):
            a, out = turn + 3.1416 * (i + rng.uniform(-.25, .25)) / n, i % 2 == 0
            q = rad * (rng.uniform(.75, 1.2) if out else rng.uniform(.34, .48))
            pts.append((x + math.cos(a) * q, y + rad * tall * (.35 if out else .1), z + math.sin(a) * q))
            cols.append(blend(dark, tip, rng.uniform(.6, 1) if out else 0))
        self.add(pts, cols, [(0, 1 + i, 1 + (i + 1) % (2 * n)) for i in range(2 * n)])

    def done(self):
        """Puts it all into the part."""
        b = bmesh.new()
        table = {}
        verts = []
        for p, c in zip(self.points, self.colours):
            v = b.verts.new(p)
            key = tuple(v.co)
            while key in table and table[key] != c:  # another colour in the very same place
                v.co.y += .0004
                key = tuple(v.co)
            table[key] = c
            verts.append(v)
        for f in self.faces:
            b.faces.new([verts[i] for i in f])
        k = 1 / self.power
        self.part._take(b, self.name, Matrix(), uv="keep", smooth=True, colour=lambda co: tuple(min(1, v * k) for v in table[tuple(co)]))
        return self.part
