"""The trees beyond the porch, for the room and for the pictures of them (make_firs.py). They are after the wet side of the
Cascades: Douglas firs that hold their boughs level and let the ends hang, red cedars that let the whole bough go and turn the end up
again, and old ones that are bare as high as a house but for what the shade has killed."""
import math
import random

from kit import mix
from mathutils import Vector

FIRS, CEDARS, DEAD = (0, 1, 2), (3, 4), 5          # in boughs_cut.png, three by two
cell = lambda i: ((i % 3) / 3 + .002, .5 - .5 * (i // 3) + .002)
CELL = (1 / 3 - .004, .5 - .004)
KINDS = {  # how wide for its height, where the boughs begin, how the lowest and the highest stand (degrees), how far the ends hang, how far the sides do
    "fir": (.200, .07, -14, 40, .26, .62), "cedar": (.185, .05, -26, 30, .34, .80), "old": (.150, .52, -20, 30, .30, .66), "thin": (.140, .24, -20, 42, .26, .60)}


def fir(p, at, high, kind, seed, eye=None, many=1.0, mat="boughs", bark="fir_bark", tone=1.0):
    """eye: where it is looked at from; what is on the far side of it is then made of less. many: how many boughs, for a picture 2."""
    own, (x, y, z) = random.Random(seed), at
    wide, bare, low, top, hang, drop = KINDS[kind]
    wide *= high * own.uniform(.92, 1.08)
    thick = high * (.0135 if kind != "old" else .021) + .045
    lean, bow = [own.uniform(-.022, .022) * high for _ in "xz"], [own.uniform(-.010, .010) * high for _ in "xz"]
    pole = lambda h: Vector((x + lean[0] * h / high + bow[0] * math.sin(h / high * 5), y + h, z + lean[1] * h / high + bow[1] * math.sin(h / high * 5)))
    hue = own.uniform(0, 1)

    def skin(co):
        """Black with rain up one side, moss at the foot."""
        h = (co.y - y) / high
        side = math.sin(math.atan2(co.z - z, co.x - x) + hue * 6)
        c = mix("#8d857c", "#5f5a56", .5 + .5 * side)
        return mix("#6f7a45", c, min(1, max(0, h * 9 + .35 + .3 * side)))
    knots = ((-.4, 2.0), (0, 1.55), (.035, 1.12), (.11, 1), (.34, .80), (.62, .46), (.985, .06))
    p.tube([pole(h if h < 0 else h * high) for h, _ in knots], [thick * k for _, k in knots], bark, seg=9 if kind == "old" else 7, caps=False, _smooth=True, colour=skin)

    def bough(h, a, long, pitch, which, f):
        root = pole(h)
        way, side = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
        behind = eye is not None and way.dot((Vector(eye) - root).normalized()) < -.10
        w, k = long * own.uniform(.60, .72), math.tan(math.radians(pitch))
        sag, fold, twist = hang * own.uniform(.7, 1.25) * (1 - .6 * f), drop * own.uniform(.75, 1.2) * (1 - .55 * f), own.uniform(-.16, .16)
        up = .16 if kind == "cedar" else .05

        def at_(u, v):
            s = 2 * u - 1
            d = v * long * (1 - .10 * sag)
            return root + way * d + side * (s * w * .5 * (1 - .16 * fold)) + Vector((0, (k * v - sag * v * v + up * v ** 4 - .5 * fold * abs(s) ** 1.3 * (w / long) + twist * s * w / long * .5) * long, 0))
        dark = own.uniform(.74, 1.0) * tone * (.80 + .20 * f)
        warm = own.random()

        def tint(co):
            q = min(1, max(0, (Vector((co.x, 0, co.z)) - Vector((root.x, 0, root.z))).length / long))
            g = dark * (.34 + .66 * q)
            return (g * (.92 + .08 * warm), g, g * (1 - .14 * warm))
        turn = lambda co: (Vector((co.x - root.x, 0, co.z - root.z)) * (.55 / long) + side * ((co - root).dot(side) / w * .5) + Vector((0, .85, 0)))
        nu, nv = (1, 1) if behind else (2, 3) if long > 1.55 and many <= 1 else (2, 2) if many <= 1 else (4, 5)
        p.sheet(at_, nu, nv, mat, uv_scale=CELL, uv_at=cell(which), colour=tint, normal=turn, sway=lambda co: .15 + .85 * min(1, (co - root).length / long) if (co - root).length > .1 else 0)
        if long > 1.25 and not behind and f < .5:  # the limb itself, under its needles
            p.tube([root, at_(.5, .34) - Vector((0, .02, 0)), at_(.5, .72) - Vector((0, .015, 0))], [.012 + .016 * long, .010 + .008 * long, .006], bark, seg=3, caps=False, _smooth=True, colour="#6b625a")
    picks = CEDARS if kind == "cedar" else FIRS
    h, turn = high * bare + .15, own.uniform(0, 6.28)
    while h < high * .965:
        f = (h / high - bare) / (1 - bare)
        reach = wide * (1 - f) ** .82 * min(1, .72 + f * 2.2) + .16
        n = max(3, round((5 if f < .75 else 4) * (1 if many <= 1 else 1.35)))
        for i in range(n):
            a = turn + math.tau * i / n + own.uniform(-.30, .30)
            if kind in ("old", "thin") and own.random() < .20 * (1 - f):
                continue
            bough(h + own.uniform(-.5, .5) * .062 * high * (1.05 - f), a, reach * (own.uniform(.55, 1.0) if own.random() < .4 else own.uniform(.9, 1.22)), low + (top - low) * f ** 1.25 + own.uniform(-11, 11), own.choice(picks) if f > .12 or kind != "fir" else 2, f)
        turn += 2.4
        h += high * (.066 if kind != "cedar" else .058) * (1 - .60 * f) / min(1.6, many)
    for i in range(2):  # the end of it
        q, a, k = pole(high * .915), turn + 1.57 * i, high * .10
        s = Vector((math.cos(a), 0, -math.sin(a)))
        p.sheet(lambda u, v: q + s * (u - .5) * k * .34 + Vector((0, v * k, 0)), 1, 1, mat, uv_scale=CELL, uv_at=cell(picks[0]), colour=(.8 * tone,) * 3, sway=.6)
    # What the shade has killed: grey, bent down, with lichen hanging from it.
    for i in range({"old": 12, "thin": 7, "fir": 3, "cedar": 2}[kind]):
        h, a = high * (bare * own.uniform(.28, 1.05) if bare > .2 else own.uniform(.04, .16)), own.uniform(0, 6.28)
        long = own.uniform(.6, 1.0) * (high * .085 + .35)
        root, way = pole(h), Vector((math.sin(a), own.uniform(-.55, .05), math.cos(a))).normalized()
        line = lambda v: root + way * long * v + Vector((0, -.16 * long * v * v, 0))
        p.tube([line(0), line(.5), line(.95)], [.012 + .010 * long, .010 + .004 * long, .004], bark, seg=3, caps=False, _smooth=True, colour="#a39b90")
        deep = long * .60
        p.sheet(lambda u, v: line(v) + Vector((0, (.5 - u) * deep, 0)), 1, 1, mat, uv_scale=CELL, uv_at=cell(DEAD), colour=(.62 * tone,) * 3, sway=.25)
    return p
