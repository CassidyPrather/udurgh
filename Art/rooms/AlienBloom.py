"""Alien Bloom: a low tide on somewhere else. Everything here opens if you are gentle, and sulks at fire."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import flora
import furniture as f
import horizon
from kit import Room, mix, place, rgb
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

r = Room("AlienBloom", seed=2132)
rng = r.random
MOON = (-.60, .60, .53)  # everything is lit from over there, from in front and to the left as people come in
r.mat("sky_alien", shader="Sky", props={
    "_Top": "#05060f*1.0", "_Middle": "#13204a*1.0", "_Low": "#1e727f*0.82", "_Curve": 1.4, "_BakeBoost": 2.6,
    "_Stars": "#d8f4ff*1.6", "_StarSize": 170, "_Clouds": "#7d3fa8*0.6@0.8", "_CloudScale": 1.2, "_CloudSpeed": .006,
    "_Curtain": "#38f0c8*0.55", "_Moon": "#e4ecff*0.92", "_MoonAt": [*MOON, .062]})
r.mat("basalt", "#c6cade", tex="basalt", tile=1.3, gloss=.5, relief=1.0)
r.mat("column", "#c6cade", tex="column", gloss=.5, relief=1.0)
r.mat("silt", "#ffffff", tex="strand", gloss=.5, relief=1.0, trace=["#35ffd6", "#2b38d8"])
# Petals glow along their veins, each kind in its own light.
GLOW = {"violet": "#7a3cff", "coral": "#ff5a48", "blue": "#2f9cff", "green": "#3ce08a"}
for kind, light in GLOW.items():
    r.mat("petal_" + kind, "#ffffff", tex="petal", glowtex="petal_glow", gloss=.5, wrap=.9, relief=.8, glow=light, power=.6)
r.mat("petal_edge", "#ffd3a6", gloss=.55, wrap=.9, glow="#ffb48a", power=.30)
r.mat("nacre", "#ffffff", tex="nacre", gloss=.8, wrap=.4, relief=.7)
r.mat("whorl", "#ffffff", tex="whorl", gloss=.6, wrap=.3, relief=.8)
r.mat("bell", "#ffffff", tex="petal", glowtex="petal_glow", gloss=.45, wrap=.8, relief=.8, glow="#5f86c8", power=.55)
r.mat("stalk", "#ffffff", tex="skin", gloss=.45, wrap=.7, relief=.8, glow="#0b4a44", power=.4)
r.mat("reed", "#ffffff", gloss=.45, wrap=.7, glow="#0b4a44", power=.4)  # a stem too thin for a picture on it, which would crawl
r.mat("flesh", "#ffffff", twosided=True, gloss=.55, wrap=.9, glow="#5a4a78", power=.30)
r.mat("pebble", "#ffffff", twosided=True, gloss=.6)
r.mat("mould", "#ffffff", twosided=True, gloss=.6, wrap=.5, glow="#e0d050", power=.22)
r.mat("leaf_alien", "#ffffff", tex="leaf", glowtex="leaf_glow", gloss=.5, wrap=.7, relief=.8, glow="#1f9c8a", power=.35)
r.mat("heart", "#8a5a1a", glow="#ffc65c", power=.95)
r.mat("bead", "#0f3a44", glow="#58ffe0", power=.85)
r.mat("bead_pink", "#3a1030", glow="#ff6fc0", power=.85)
r.mat("tide", shader="Water", colour="#1d6f86", alpha=.78, props={"_Deep": "#07122c@0.95", "_WaveSize": 2.2, "_WaveHeight": .08, "_Glow": "#35ffd6*1.0", "_WaveSpeed": .2})
r.mat("tidepool", shader="Water", colour="#3f9fa8", alpha=.30, props={"_Deep": "#0a2f48@0.80", "_WaveSize": 1.3, "_WaveHeight": .045, "_Glow": "#35ffd6*1.0", "_WaveSpeed": .15})
r.mat("frond", "#ffffff", tex="petal", glowtex="petal_glow", gloss=.4, wrap=.9, relief=.6, twosided=True, sway=.05, glow="#1b6a78", power=.40)
r.mat("jelly_pink", shader="Glass", colour="#ff9ad8", alpha=.30, tex="jelly", gloss=.9, glow="#ff5fb8", power=.35)
r.mat("jelly_blue", shader="Glass", colour="#9ac8ff", alpha=.30, tex="jelly", gloss=.9, glow="#4f8cff", power=.35)
r.mat("crack", "#dcecee", shader="Glass", alpha=.62, gloss=.8)
r.mat("bubble", "#c4ecff", shader="Glass", alpha=.20, gloss=.95)
r.mat("rime", "#ffffff", gloss=.75, wrap=.4, glow="#3f86a8", power=.35)
r.mat("sheet_ice", "#ffffff", gloss=.75, wrap=.4)
r.mat("husk", "#ffffff", gloss=.12, wrap=.8, twosided=True, sway=.05)
r.mat("ember", "#5a1606", glow="#ff5a1c", power=1.0)
r.mat("wick", "#ff9a40", glow="#ff9434", power=1.25)
r.mat("jelly_lace", "#ffffff", gloss=.5, wrap=1, twosided=True, sway=.05, glow="#8a6cff", power=.26)


COIL = 2 * math.pi * 1.55  # as in AlienBloom/make_textures.py, which draws all that is worn here
SHELL_END = 1 - math.exp(-.40 * COIL)


ease = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, t)))

def mesh(p, pts, faces, mat, uvs=None, cols=None, sways=None, slots=None, smooth=True, around=0, corners=None, slot_cols=None, **kw):
    """Points and faces straight into a part. Going round a face by the right hand, its front is towards you.
    uvs, cols (linear light) and sways are one to a point; slots names another material for some faces. around: how far the
    picture has gone, across, by the time it is back at the first point of a ring. corners: instead of uvs, a list for each face,
    one to a corner. slot_cols: instead of cols, on the faces that slots names."""
    b = bmesh.new()
    lay = b.loops.layers.uv.new("UVMap")
    vs = [b.verts.new(q) for q in pts]
    kept = []
    for k, face in enumerate(faces):
        ring = [i for j, i in enumerate(face) if i != face[j - 1]]
        if len(set(ring)) < 3:
            continue
        g = b.faces.new([vs[i] for i in ring])
        if corners:
            for l, q in zip(g.loops, corners[k]):
                l[lay].uv = q
        elif uvs:
            last = max(uvs[i][0] for i in ring)
            for l, i in zip(g.loops, ring):
                u, v = uvs[i]
                l[lay].uv = (u + around if around and last - u > around / 2 else u, v)
        kept.append((k, ring))
    if cols is not None or sways is not None:
        kw.setdefault("colour", (1, 1, 1))
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
    start = len(p.bm.faces)
    p._take(b, mat, Matrix(), uv="keep" if uvs or corners else "box", smooth=smooth, **kw)
    p.bm.faces.ensure_lookup_table()
    for f, (k, ring) in zip(p.bm.faces[start:], kept):
        if slots and slots.get(k):
            f.material_index = p._slot(slots[k])
        if cols is not None or sways is not None:
            tone = slot_cols if slot_cols and slots.get(k) else cols
            for l, i in zip(f.loops, ring):
                l[p.col] = (*(tone[i] if cols is not None else (1, 1, 1)), sways[i] if sways is not None else 0)
    return p


def spline(points, radii, steps=5):
    """A smooth line through the points, with a radius at each place."""
    q = [Vector(v) for v in points]
    rr = [radii] * len(q) if isinstance(radii, (int, float)) else list(radii)
    out, rad = [], []
    for i in range(len(q) - 1):
        a, b, c, d = q[max(i - 1, 0)], q[i], q[i + 1], q[min(i + 2, len(q) - 1)]
        for s in range(steps):
            f = s / steps
            out.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
            rad.append(rr[i] + (rr[i + 1] - rr[i]) * f)
    return out + [q[-1]], rad + [rr[-1]]


def limb(p, points, radii, mat, seg=10, steps=5, ribs=0, deep=.12, twist=0, colour=None, tip=True, sway=None, joints=1.0):
    """A stem or a root: ribbed if you like, the ribs winding round it, and rounded off at the far end. joints: how much further
    apart than on a stem the rings in its skin are."""
    line, rad = spline(points, radii, steps)
    if tip:
        d = (line[-1] - line[-2]).normalized()
        last = rad[-1]
        for f, k in ((.55, .84), (.9, .45), (1.0, 0)):
            line.append(line[len(line) - 1] * 0 + Vector(points[-1]) + d * last * f)
            rad.append(last * k)
    pts, cols, sways, faces, uvs, up = [], [], [], [], [], Vector((.123, 1, .077)).normalized()
    n = len(line)
    times = max(1, round(max(rad) * 6.283 / 1.4))  # the skin goes round this often, and is stretched up it by as much as across
    run, tall = 0, max(.35, max(rad) * 6.283 / times * 1.6) * joints
    for i, c in enumerate(line):
        d = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized()
        side = up.cross(d)
        side = (side if side.length > 1e-3 else Vector((1, 0, 0))).normalized()
        up = d.cross(side).normalized()
        for k in range(seg):
            a = 2 * math.pi * k / seg
            r_ = rad[i] * (1 + (deep * math.cos(ribs * a + twist * i / n * 6.283) if ribs else 0))
            v = c + (side * math.cos(a) + up * math.sin(a)) * r_
            pts.append(v)
            uvs.append((k / seg * times, run / tall))
            if colour:
                cols.append(rgb(colour(i / (n - 1), a)))
            if sway:
                sways.append(sway(i / (n - 1)))
        run += (line[min(i + 1, n - 1)] - c).length
    for i in range(n - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    faces.append(tuple(range(seg))[::-1])
    if not tip:
        faces.append(tuple((n - 1) * seg + k for k in range(seg)))
    return mesh(p, pts, faces, mat, uvs, cols or None, sways or None, around=times)


def blade(p, L, W, bend, inner, outer, mat, edge=None, m=None, nu=8, nv=11, cup=0.0, rr=0.0, tuck=0.0, ruffle=0.0, thick=.014, claw=.07, full=.85, sway=None, rim=.972, slack=0.0):
    """A petal, a leaf or a sepal, with flesh to it: a face, a back, and nothing between them at the edge.
    It grows up +y from the origin and leans to +z, by degrees from the upright given in bend as (how far along,
    degrees). It is cupped round the axis rr behind it, less so towards the tip if it has slack. inner and outer give a colour for (across -1..1, along 0..1)."""
    m = m or Matrix()
    y = z = 0.0
    way = lambda v: math.radians(next(a0 + (a1 - a0) * ease((v - v0) / (v1 - v0)) for (v0, a0), (v1, a1) in zip(bend, bend[1:]) if v <= v1 + 1e-9))
    # Closer together towards the tip, where there is a point to make.
    stops = [1 - (1 - j / nv) ** 1.25 for j in range(nv + 1)]
    spine, v = [(0.0, 0.0, way(0))], 0.0
    for stop in stops[1:]:
        for _ in range(8):
            v += (stop - stops[len(spine) - 1]) / 8
            a = way(min(1, v))
            y, z = y + math.cos(a) * L * (stop - stops[len(spine) - 1]) / 8, z + math.sin(a) * L * (stop - stops[len(spine) - 1]) / 8
        spine.append((y, z, way(stop)))
        v = stop
    half = nu // 2
    ss = [rim * math.copysign(abs(k / (half - 1)) ** .85, k) for k in range(-half + 1, half)]
    ss = [-1.0, *ss, 1.0]
    face, back, uv, ci, co, sw = [], [], [], [], [], []
    wide = [W * max(0, math.sin(math.pi * min(1, claw + (1 - claw) * v ** full))) ** .8 * (1 - .40 * ease((v - .42) / .58)) for v in stops]
    round_ = [max(.05 * L, cup * abs(rr + z), slack * L * ease((v - .50) / .30)) if cup else 1e6 for v, (_, z, _) in zip(stops, spine)]
    if slack:
        # Where it is rolled tight it shows narrow, and wider again past that, which made a neck of it. So from its
        # widest on it only narrows, nearly in a straight line, down to the tightest of it and then to the tip.
        shows = [o * math.sin(min(math.pi / 2, w / o)) for w, o in zip(wide, round_)]
        most = max(range(nv + 1), key=lambda j: shows[j])
        for j in range(most + 1, nv):
            line = min(shows[a] + (shows[b] - shows[a]) * (stops[j] - stops[a]) / (stops[b] - stops[a]) for a in range(most, j) for b in range(j + 1, nv + 1))
            wide[j] = min(wide[j], round_[j] * math.asin(min(1, line * 1.10 / round_[j])))
        # And how far it is rolled changes slowly from one row to the next, or its edge has a tooth in it.
        turned = [min(1.9, w / o) for w, o in zip(wide, round_)]
        for _ in range(max(2, nv // 5)):
            # Never further round than it was, or it lies in the petal next to it.
            turned = [turned[0], *(min(b_, (a + 2 * b_ + c) / 4) for a, b_, c in zip(turned, turned[1:], turned[2:])), turned[-1]]
        wide = [min(w, q * o) if j <= most - 2 else q * o for j, (w, q, o) in enumerate(zip(wide, turned, round_))]
    for j, (y, z, a) in enumerate(spine):
        v, w, rho = stops[j], wide[j], round_[j]
        n = Vector((0, -math.sin(a), math.cos(a)))
        for s in ss:
            q = max(-1.9, min(1.9, s * w / rho))
            side = Vector((1, 0, 0))
            c = Vector((0, y, z)) + side * (rho * math.sin(q)) - n * (rho * (1 - math.cos(q)))
            out = n * math.cos(q) + side * math.sin(q)
            c += out * (tuck * s * w + ruffle * L * (math.sin(v * (21 if nv > 17 else 10) + (2 if s > 0 else 0)) + .55 * math.sin(v * (33 if nv > 17 else 17) + (.7 if s > 0 else 4))) * abs(s) ** 3 * min(1, v * 3) * (1 - .6 * v))
            # A furrow down the middle of the face, a keel down the middle of the back.
            groove = math.exp(-(s / .16) ** 2) * (1 - v) * thick * L
            flesh = thick * L * math.sqrt(max(0, 1 - s * s)) * min(1, .25 + v * 7) * min(1, (1 - v) * 7)
            face.append(m @ (c + out * groove * .5))
            back.append(m @ (c + out * (groove * 1.5 + flesh)) if abs(s) < 1 and 0 < v < 1 else face[-1])
            uv.append((.5 + .5 * s, .02 + .96 * v))
            ci.append(rgb(inner(s, v)))
            co.append(rgb(outer(s, v)))
            sw.append(sway(v) if sway else 0)
    k = len(ss)
    for pts, cols, flip in ((face, ci, 0), (back, co, 1)):
        faces, slots = [], {}
        for j in range(nv):
            for i in range(k - 1):
                at = j * k + i
                # Cut the same way on both sides, or one side comes through the other.
                if j == nv - 1:
                    halves = [(at, at + 1, (nv * k) + k // 2)]
                elif i < k // 2:
                    halves = [(at, at + 1, at + k + 1), (at, at + k + 1, at + k)]
                else:
                    halves = [(at, at + 1, at + k), (at + 1, at + k + 1, at + k)]
                for three in halves:
                    if edge and (i in (0, k - 2)):
                        slots[len(faces)] = edge
                    faces.append(three if flip else three[::-1])
        # The rim is bright where it is thin, at the tip, and goes out on the way down.
        lit = [tuple(q * (.16 + .84 * ease(stops[i // k] * 1.5 - .15)) for q in c) for i, c in enumerate(cols)] if edge else None
        mesh(p, pts, faces, mat, uv, cols, sw if sway else None, slots, slot_cols=lit)
    return p


def euler(m):
    """A turn as the kit writes it: degrees about x, y and z."""
    return (math.degrees(-math.asin(max(-1, min(1, m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


# -- the ground ---------------------------------------------------------------------------------------------------

BIG = (0.2, 8.6)
POOLS = ((-3.6, 5.2, 1.55, .55), (3.5, 6.6, 1.25, .5), (-2.4, 11.0, 1.3, .5))
def shore(x, z):
    """How far past the edge of the island, in metres. Less than nothing is on it."""
    a = math.atan2(z - 6.8, x)
    return math.hypot(x, z - 6.8) - (8.0 + 1.1 * math.sin(a * 3 + 1) + .7 * math.sin(a * 5))
STONES = ((-1.7, 6.3, 40), (1.9, 6.0, -35), (.3, 5.7, 5))
HEAPS = {}  # what the tide has piled up against whatever stands in its way, by the half metre that it is in
def heap(x, z, reach, up, fine=True):
    """Silt round the foot of something, highest in the middle."""
    for i in range(math.floor((x - reach) * 2), math.floor((x + reach) * 2) + 1):
        for k in range(math.floor((z - reach) * 2), math.floor((z + reach) * 2) + 1):
            HEAPS.setdefault((i, k), []).append((x, z, reach, up, fine))
def level(x, z):
    y = .10 * flora.bumps(x, z, .5, 2) + .035 * flora.bumps(x, z, 1.7, 5) - 1.6 * max(0, shore(x, z) / 2) ** 1.2
    for px, pz, pr, dp in POOLS:
        q = math.hypot(x - px, z - pz) / pr
        y -= dp * max(0, 1 - q ** 3) if q < 1 else 0
        y += math.exp(-((q - 1.03) / .09) ** 2) * max(0, -.05 - y)  # the water has a brim to stand against
    for sx, sz, _ in STONES:
        # Round a stone the tide digs a moat, deepest towards the sea, and leaves a tail of what it dug behind it.
        dx, dz = x - sx, z - sz
        d = math.hypot(dx, dz)
        if d < 1.5:
            sea = .5 + .5 * (dx * sx + dz * (sz - 6.8)) / (d * math.hypot(sx, sz - 6.8) + 1e-6)
            y += -.052 * (.35 + .65 * sea) * math.exp(-((d - .60) / .13) ** 2) + .024 * math.exp(-((d - .90) / .14) ** 2) + .050 * (1 - sea) ** 3 * math.exp(-((d - .75) / .30) ** 2)
    # Those that overlap do not add up: it slides off.
    y += max((up * (1 - ((x - a) ** 2 + (z - b) ** 2) / reach ** 2) ** 2 for a, b, reach, up, _ in HEAPS.get((math.floor(x * 2), math.floor(z * 2)), ()) if (x - a) ** 2 + (z - b) ** 2 < reach ** 2), default=0)
    # Level where people come in.
    return y * ease((math.hypot(max(0, abs(x) - 1.15), max(0, -1.0 - z, z - 2.3)) - .1) / 1.1)


# The ground lights up where it is trodden on, and forgets.
g = r.part("island", solid=True, smooth_angle=60, trace=dict(feet=True, size=[17, 17], at_local=[0, 0, 6.8], regrow=22, pixels=768))
def soil(x, y, z):
    """Lilac silt, a green film where water stands, rust that seeps out here and there, and salt where it has dried."""
    b = lambda size, seed: flora.bumps(x, z, size, seed)
    c = mix("#8f86b4", "#a88fae", ease(.5 + 1.3 * b(.42, 13)))
    c = mix(c, "#3f9c92", .85 * ease(.42 + 1.5 * b(.27, 31) + .5 * b(1.1, 9)))
    c = mix(c, "#b0704e", .75 * ease(2.6 * b(.36, 57) + .7 * b(1.3, 5) - .45))
    c = mix(c, "#d9d2e6", .60 * ease(2.2 * b(.62, 71) + .9 * b(1.9, 4) - .25))
    wet = max(ease((shore(x, z) + 1.3) / 1.6), max(ease((1.35 - math.hypot(x - px, z - pz) / pr) / .4) for px, pz, pr, _ in POOLS))
    deep = max(ease((1.02 - math.hypot(x - px, z - pz) / pr) / .3) for px, pz, pr, _ in POOLS)
    c = mix(c, "#3a5f78", .55 * wet)
    c = mix(c, mix("#58c2ae", "#b06a9c", ease(.5 + 2.2 * b(1.6, 3))), .8 * deep)
    under = ease((2.0 - math.hypot(x - BIG[0], z - BIG[1])) / 1.4)
    return tuple(v * .92 * (1 - .30 * wet * (1 - deep)) * (1 - .55 * under) * (1 + .20 * b(1.1, 9)) for v in c)
def drawn(x, z):
    """Where the picture of the ripples lies. It is pulled about as it goes, so that no two pieces of it are alike."""
    a = .5 * flora.bumps(x, z, .13, 40)
    u, v = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)
    return (u + 1.1 * flora.bumps(x, z, .21, 6)) / 2.5, (v + 1.1 * flora.bumps(x, z, .21, 17)) / 2.5
def lay(p, step=.30):
    """The ground itself, last, when everything that stands in it is there: in squares, and finer ones round what it has to meet."""
    b, spots = bmesh.new(), {}
    def spot_at(i, k):
        if (i, k) not in spots:
            spots[i, k] = b.verts.new((i * step, 0, 6.8 + k * step))
        return spots[i, k]
    for i in range(-40, 40):
        for k in range(-40, 40):
            if min(shore(i * step, 6.8 + k * step), shore((i + 1) * step, 6.8 + (k + 1) * step)) < 1.15:
                b.faces.new((spot_at(i, k), spot_at(i, k + 1), spot_at(i + 1, k + 1), spot_at(i + 1, k)))
    def busy(c, close):
        """Whether there is something here to go round. close: something that people sit on or stand before."""
        if any(math.hypot(c.x - a[0], c.z - a[1]) < a[2] * (.62 if close else .85) and a[4] and a[3] > (.06 if close else .036) for a in HEAPS.get((math.floor(c.x * 2), math.floor(c.z * 2)), ()) if shore(c.x, c.z) < -.3):
            return True
        if any((.52 if close else .40) < math.hypot(c.x - a, c.z - b_) < (.70 if close else .92) for a, b_, _ in STONES):
            return True
        return not close and any(.86 < math.hypot(c.x - a, c.z - b_) / c_ < 1.06 for a, b_, c_, _ in POOLS)
    for close in (False, True):  # near, and nearer
        edges = {e for f_ in b.faces if len(f_.verts) == 4 and busy(f_.calc_center_median(), close) for e in f_.edges}
        bmesh.ops.subdivide_edges(b, edges=sorted(edges, key=lambda e: tuple(e.verts[0].co) + tuple(e.verts[1].co)), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(b, faces=[f_ for f_ in b.faces if len(f_.verts) > 4])
    b.verts.index_update()
    points = [(v.co.x, level(v.co.x, v.co.z), v.co.z) for v in b.verts]
    mesh(p, points, [[v.index for v in f_.verts] for f_ in b.faces], "silt", [drawn(q[0], q[2]) for q in points], [soil(*q) for q in points])
    b.free()
ground = g
SEA = [0, 7, 13, 20, 28, 38, 49, 61]
r.part("sea", (0, -.62, 7), water=dict(deep=1, volume=.5), loose=True).sheet(lambda u, v: (math.cos(6.28319 * u) * SEA[round(v * 7)], 0, -math.sin(6.28319 * u) * SEA[round(v * 7)]), 40, 7, "tide", uv_scale=(1, 1))
for i, (px, pz, pr) in enumerate(((-3.6, 5.2, 1.50), (3.5, 6.6, 1.20), (-2.4, 11.0, 1.25))):
    r.part("pool", (px, -.13, pz), water=dict(deep=.4, sounds=["splash_0", f"glow_{i * 2}", "splash_2"]), **(dict(freeze=dict(ice="pool_ice", thaws=180)) if i == 0 else {}), loose=True).lathe([(pr, 0), (0, .001)], (0, 0, 0), "tidepool", 40, caps=False)
    r.light((px - .03 * pr, -.22, pz + .02 * pr), ("#58f0d8", "#ff9ad0", "#7ab0ff")[i], .32, 2.6, bulb=.25)  # something down there shines

# Basalt, which cools into columns here as it does on Earth.
rk = r.part("rocks", solid=True, smooth_angle=52)
HIDDEN = rk.bm.faces.layers.int.new("hidden")
CROOKS = []  # where a column stands against a taller one, for things to grow in
def corner(a, b, size):
    """The corners of a honeycomb, each moved a little and always the same way, so that neighbours still fit."""
    j = noise.noise_vector(Vector((a * 9.7, b * 9.7, 3.3)))
    return a + j.x * size * .34, b + j.y * size * .34
def stone_at(q, tone, warm, foot, top):
    """What colour a column is: black and slimy where the sea reaches, a green line where it stops, and old crusts above."""
    x, y, z = q
    n = noise.noise(Vector((x * 1.3, y * 1.7, z * 1.3)))
    c = mix(mix("#8f8aac", "#a398a8", warm), "#6d7fa2", ease(.5 + 1.6 * n))
    c = mix(c, "#2f8f7c", .75 * ease((.34 + .25 * n - y) / .22))
    c = mix(c, "#20263c", .85 * ease((-.02 + .12 * n - y) / .16))
    old = noise.noise(Vector((x * 2.3 + 7, y * 2.3, z * 2.3)))
    c = mix(c, mix("#c9a25e", "#c47a9a", ease(.5 + 2 * noise.noise(Vector((x * .7, 3, z * .7))))), .55 * ease(old * 3.4 - .55) * ease((y - .15) / .2))
    dark = .50 + .50 * ease((y - foot) / .45)  # little light gets down between them
    return tuple(v * tone * dark for v in c)
def columns(size, wanted, x0, x1, z0, z1, drift=.0):
    """Columns side by side wherever wanted gives a height for them. Each is a pile of drums, with flat sides that have the marks of
    their cooling on them, corners that have been knocked, and a dish for a top. drift: how high silt lies against them."""
    made = {}
    for j in range(int((z1 - z0) / (size * .866)) + 1):
        for i in range(int((x1 - x0) / size) + 1):
            cx, cz = x0 + (i + .5 * (j % 2)) * size, z0 + j * size * .866
            top = wanted(cx, cz)
            if top is None:
                continue
            made[2 * i + j % 2, j] = (cx, cz, top, rng.uniform(-.09, .09), rng.uniform(-.09, .09), rng.uniform(.62, 1.12), rng.random(), rng.uniform(-.6, 1.1))
    for (i, j), (cx, cz, top, tx, tz, tone, warm, lit) in made.items():
        if shore(cx, cz) > .60 and top < .4:
            continue  # out in the water, behind the others
        ring = [corner(cx + math.cos(math.radians(30 + 60 * k)) * size / 1.732, cz + math.sin(math.radians(30 + 60 * k)) * size / 1.732, size) for k in range(6)]
        mx, mz = sum(q[0] for q in ring) / 6, sum(q[1] for q in ring) / 6
        foot = min(level(*q) for q in ring) - .12
        beside = [made.get((i + (1, -1, -2, -1, 1, 2)[k], j + (1, 1, 0, -1, -1, 0)[k])) for k in range(6)]
        chance = random.Random(round(cx * 977) * 7919 + round(cz * 977))  # so that nothing after them moves
        up = lambda x, z: top + (x - mx) * tx + (z - mz) * tz
        # The side towards k lies between the corners k and k + 1. Those with nothing on either side have been knocked.
        open_ = [not (by_ and by_[2] > top - .05) for by_ in beside]
        # A corner with air on both sides of it may have come off.
        off = [(open_[k] and open_[k - 1] and chance.random() < .42) * chance.uniform(.5, 1) for k in range(6)]
        wide = size / 1.732
        drum, rows, y = wide * 2.05, [], top - min(.07, size * .16)
        rows.append((y, 0))
        while size > .4 and y - foot > drum * .55:  # the small ones are too short to have come apart
            y -= min(drum, y - foot) * chance.uniform(.62, .98)
            if y - foot < drum * .25:
                break
            rows.append((y, len(rows)))
        rows.append((foot, len(rows)))
        pts = []
        lip = size * .045
        for h in range(-2, len(rows)):
            for k, (x, z) in enumerate(ring):
                worn = off[k]
                inset = {-2: .925 - .20 * worn, -1: .975 - .07 * worn, 0: 1.0}.get(h, 1.0)
                if h > 0 and h < len(rows) - 1 and not any(q and q[2] > rows[h][0] - .10 for q in (beside[k], beside[k - 1])):
                    inset = chance.uniform(.955, 1.0)
                x, z = mx + (x - mx) * inset, mz + (z - mz) * inset
                y = up(x, z) + (0 if h == -2 else -lip * (1 + 1.6 * worn) if h == -1 else rows[h][0] - top)
                pts.append((x, y if h < 1 else rows[h][0], z))
        pts.append((mx, top - size * chance.uniform(.03, .085), mz))
        n = len(pts) - 1
        turn, tile_ = chance.uniform(0, 6.283), chance.randrange(2)
        flat = lambda q: (tile_ * .5 + .25 + ((q[0] - mx) * math.cos(turn) - (q[2] - mz) * math.sin(turn)) / size * .40, .75 + ((q[0] - mx) * math.sin(turn) + (q[2] - mz) * math.cos(turn)) / size * .40)
        faces, corners, hidden = [], [], set()
        for k in range(6):
            m = (k + 1) % 6
            faces += [(n, k, m)[::-1], (k, 6 + k, 6 + m, m)[::-1]]
            corners += [[flat(pts[a]) for a in q] for q in faces[-2:]]
            by_ = beside[k]
            piece, over = chance.randrange(4), chance.random() < .5
            u0, u1 = piece * .25 + .003, piece * .25 + .247
            if over:
                u0, u1 = u1, u0
            for h in range(-1, len(rows) - 1):
                a = (h + 2) * 6
                faces.append((a + k, a + 6 + k, a + 6 + m, a + m)[::-1])
                # Down to the joint that this drum stands on. The top one goes on up over the edge.
                low, high = rows[max(1, h + 1)][0], rows[max(0, h)][0]
                v = lambda q: .004 + .488 * max(0, min(1, (q[1] - low) / drum))
                corners.append([(u0, v(pts[a + k])), (u0, v(pts[a + 6 + k])), (u1, v(pts[a + 6 + m])), (u1, v(pts[a + m]))][::-1])
                if by_ and by_[2] - .11 > max(pts[a + k][1], pts[a + m][1]) and not (shore(by_[0], by_[1]) > .60 and by_[2] < .4):
                    hidden.add(len(faces) - 1)
            if by_ and size > .4 and by_[2] > top + .22 and top > foot + .1:
                CROOKS.append((mx * .42 + by_[0] * .58, top, mz * .42 + by_[1] * .58, k))
        # It has a bottom, though nobody sees it: whatever is open the kit goes over ray by ray.
        faces.append(tuple(range(n - 6, n)))
        corners.append([flat(pts[a]) for a in faces[-1]])
        hidden.add(len(faces) - 1)
        start = len(rk.bm.faces)
        bright = .80 + .45 * ease(lit)
        # Pale where it is worn, along the edge, and dark in the dish, where what blows about collects.
        cols = [tuple(v * (bright * (1.30 if at < 6 else 1.22 if at < 12 else .92 if at == n else 1)) for v in stone_at(q, tone, warm, foot, top)) for at, q in enumerate(pts)]
        mesh(rk, pts, faces, "column", cols=cols, corners=corners)
        rk.bm.faces.ensure_lookup_table()
        for a in hidden:
            rk.bm.faces[start + a][HIDDEN] = 1
        if drift and not all(beside) and top - level(mx, mz) > .04:
            HEAPED.append((mx, mz, size * 1.25, min(drift * chance.uniform(.5, 1.2), top - level(mx, mz) - .02), False))
    for q in HEAPED:
        heap(*q)
    HEAPED.clear()
HEAPED = []
def causeway(x, z):
    d = shore(x, z)
    if not -1.25 < d < .75 or (abs(x) < 3.0 and z < 1.6):
        return None
    clump = flora.bumps(x, z, .36, 21) + .25 * flora.bumps(x, z, 1.3, 4)
    if clump < .05 + max(0, -d) * .16:
        return None
    return level(x, z) * .5 + min(1.7, .10 + 2.6 * (clump - .02)) * (.55 + .45 * ease((d + 1.2) / 1.6)) + rng.uniform(-.10, .10) - .15 * max(0, d)
columns(.47, causeway, -11, 11, -4, 17.6, drift=.075)
for px, pz, pr, _ in POOLS:
    def kerb(x, z):
        q = math.hypot(x - px, z - pz) / pr
        ragged = .05 * flora.bumps(x, z, 2.1, 3)
        if not .93 + ragged < q < 1.13 + ragged * 2.4 or flora.bumps(x, z, .9, 8) < -.32:
            return None
        return max(-.02, level(x, z) + .045) + .10 * ease(.5 + 1.4 * flora.bumps(x, z, 1.9, 12)) + rng.uniform(0, .035)
    columns(.26, kerb, px - pr * 1.4, px + pr * 1.4, pz - pr * 1.4, pz + pr * 1.4, drift=.040)

# -- the way back: a shell somebody left -------------------------------------------------------------------------

hut = r.part("shell", solid=True, smooth_angle=60)
def whorl(t, b, out=0.0):
    """t goes back up the coil from the mouth, b goes round it from underneath. The mouth is an arch round the door."""
    k = math.exp(-.40 * t)
    a = b * 2 * math.pi - math.pi / 2
    c, s = math.cos(a), math.sin(a)
    fat = lambda q: math.copysign(abs(q) ** (2 / 2.9), q)
    round_ = ease(t / 1.6)
    wide = (1.52 + out) * k * (fat(c) * (1 - round_) + c * round_) * (1 + .05 * math.sin(t * 9) * 0)
    tall = (2.02 + out) * k * (fat(s) * (1 - round_) + s * round_)
    reach = 2.40 * k - tall * .98          # from the axis the shell winds about, which is behind the head of the door
    return Vector((wide, 4.08 - math.cos(t) * reach, .07 - math.sin(t) * reach * .92))
long_, about = 53, 32
pts, cols, uvs = [], [], []
for i in range(long_ + 1):
    t = COIL * (i / long_) ** 1.35
    for k in range(about + 1):
        b = k / about
        # Every so often it stopped growing, and there is a ridge.
        pts.append(whorl(t, b % 1, (.022 * math.sin(t * 17) + .05 * math.exp(-t * 9)) * math.exp(-.4 * t)))
        cols.append(mix("#ffffff", "#a88ae0", ease(t / 5)))
        uvs.append((b, (1 - math.exp(-.40 * t)) / SHELL_END * .998))
w = about + 1
faces = [(i * w + k, (i + 1) * w + k, (i + 1) * w + k + 1, i * w + k + 1) for i in range(long_) for k in range(about)]
def in_the_way(face):
    """The doorway is a way through, so the shell is open behind it."""
    x, y, z = zip(*(pts[i] for i in face))
    return min(x) < .92 and max(x) > -.92 and min(y) < 3.22 and max(y) > 0 and min(z) < .92 and max(z) > -.72
mesh(hut, pts, [q for q in faces if not in_the_way(q)], "whorl", uvs, cols)
# The lip, rolled outwards, and the mother-of-pearl inside it as far back as the wall the door is in.
WALL = .06
pearl = lambda b, d: mix(mix("#ffe3f2", "#bfe6ff", .5 + .5 * math.sin(b * 19 + d * 5)), "#d8c4ff", .5 + .5 * math.sin(b * 31 + 2 + d * 3))
roll = [(-.02, .045, 0), (.03, .10, 0), (.075, .115, 0), (.10, .07, 0), (.075, .01, 0), (.01, -.035, 0), (0, -.045, .02), (0, -.045, .045), (0, -.045, .075)]
pts, cols = [], []
ring = about * 2
for n, (dz, out, t) in enumerate(roll):
    for k in range(ring):
        b = k / ring
        v = whorl(t, b, out + .012 * math.sin(b * 113) * (n < 5))
        pts.append((v.x, v.y, v.z + dz + .03 * math.sin(b * 40) * (1 < n < 5)))
        cols.append(tuple(a * b_ for a, b_ in zip(pearl(b, n), mix("#4f9a86", "#ffffff", ease((v.y - .02 + .25 * noise.noise(v * 2.2)) / .55)))))  # the sea has been up to its knees
faces = [(i * ring + (k + 1) % ring, (i + 1) * ring + (k + 1) % ring, (i + 1) * ring + k, i * ring + k) for i in range(len(roll) - 1) for k in range(ring)]
mesh(hut, pts, [q for q in faces if not in_the_way(q)], "nacre", [(k / ring * 8, n * .06) for n in range(len(roll)) for k in range(ring)], cols, around=8)
# A shell of this kind closes off the rooms it has grown out of. This wall is one of those, and the door is let into it.
arch = [whorl(WALL, .25 + .5 * k / 40, -.03) for k in range(41)]
low = [whorl(WALL, .25 - .25 * k / 24, -.03) for k in range(1, 25)]
low = [v for v in low if v.y > -.05 and v.x > .93]
low.append(Vector((max(.935, low[-1].x - .03), -.05, low[-1].z)))
arch = [*low[::-1], *arch, *[Vector((-v.x, v.y, v.z)) for v in low]]
pts, cols, faces, layers = [], [], [], 5
for n, v in enumerate(arch):
    k = max(abs(v.x) / .925, (v.y - 1.6) / (3.235 - 1.6), 1e-6)
    hx, hy = (v.x / k, 1.6 + (v.y - 1.6) / k) if v.y > 1.6 else (math.copysign(.925, v.x), v.y)
    for j in range(layers + 1):
        q = j / layers
        pts.append((v.x + (hx - v.x) * q, v.y + (hy - v.y) * q, v.z + (.03 - v.z) * q - .05 * math.sin(q * math.pi)))
        cols.append(mix(rgb("#e8d2f4"), pearl(n / 40, j * .7), .6))
for n in range(len(arch) - 1):
    for j in range(layers):
        a = n * (layers + 1) + j
        faces.append((a, a + layers + 1, a + layers + 2, a + 1))
    ends = [pts[m * (layers + 1) + layers] for m in (n, n + 1)]
    if (abs(ends[0][0]) > .924) != (abs(ends[1][0]) > .924):
        # Across the corner of the door.
        pts.append((math.copysign(.925, ends[0][0]), 3.235, .03))
        cols.append(rgb("#e8d2f4"))
        faces.append((n * (layers + 1) + layers, (n + 1) * (layers + 1) + layers, len(pts) - 1))
mesh(hut, pts, faces, "nacre", [(q[0] / 1.1, q[1] / 1.1) for q in pts], cols)
r.doorframe("basalt", "petal_edge")
# It lies among the rocks. Behind, they fill what is left under it; in front, they hold the lip. None stand in the way
# through, nor in the frame, where they would be in front of the picture of the hall.
def bedded(x, z):
    if abs(x) < .98 and z > -.78:
        return None
    if abs(x) < 1.75 and -2.3 < z < -.42:
        return .36 + .18 * ease((-.62 - z) / 1.0) + rng.uniform(-.06, .10) - .10 * max(0, abs(x) - 1.0)
    if .98 < abs(x) < 1.62 and -.62 <= z < .34:
        return .05 + .16 * ease((abs(x) - 1.0) / .4) + .34 * ease(-z / .5) + rng.uniform(-.05, .05)
    return None
columns(.21, bedded, -1.9, 1.9, -2.4, .5)

# -- the flowers -------------------------------------------------------------------------------------------------

UPRIGHT = Matrix.Identity(4)
SHUT = 8
KINDS = {  # throat, body, tip, the back of the petal
    "violet": ("#ffe3a0", "#c05cf0", "#f7b8ff", "#6a44b4"), "coral": ("#ffe9a0", "#ff6a6a", "#ffc08a", "#a0446c"),
    "blue": ("#f4ffd0", "#3f9cf0", "#a8f0ff", "#3a5cc0"), "green": ("#ffd0f0", "#5fe0a0", "#eaffb8", "#2f8a78")}


def tints(kind, seed):
    c0, c1, c2, c3 = (rgb(c) for c in KINDS[kind])
    lerp = lambda a, b, t: tuple(x + (y - x) * min(1, max(0, t)) for x, y in zip(a, b))
    thin = lambda s: ease((abs(s) - .72) / .28)  # at the edge there is less of it, and it is paler
    def inner(s, v):
        c = lerp(lerp(c0, c1, (v - .06) * 3.6), c2, (v - .55) * 1.7 + .35 * s * s * v)
        return lerp(c, lerp(c2, (1, 1, 1), .35), .55 * thin(s) * min(1, v * 3))
    def outer(s, v):
        c = lerp(lerp(rgb("#3f9a78"), c3, v * 4.2), c1, (v - .22) * 1.25 + .30 * abs(s))
        c = lerp(c, c2, (v - .74) * 2.4)
        return lerp(c, lerp(c2, (1, 1, 1), .25), .60 * thin(s) * min(1, v * 3))
    return inner, outer


def flower(name, at, size, n, kind, lean=(0, 0), big=False, note="glow_2", open_=80):
    """Petals round a heart, each hinged at its own base. Shut, they wind round one another like a hibiscus bud."""
    tilt = place(at, (0, lean[1], 0)) @ place((0, 0, 0), (lean[0], 0, 0)) @ place((0, 0, 0), (0, -lean[1], 0))
    names, within = [], []
    mat = "petal_" + kind
    for ring in range(2 if big else 1):
        many = n if ring == 0 else n - 2
        for i in range(many):
            m = tilt @ place((0, 0, 0), (0, 360 * (i + .5 * ring) / many + 11 * ring, 0))
            back = size * (.13 if ring == 0 else .078) + size * .003 * (i % 3)
            nm = f"{name}_petal_{ring}_{i}"
            p = r.part(nm, tuple(m @ Vector((0, 0, back))), euler(m), turned=True, loose=True, smooth_angle=88)
            L = size * (1 if ring == 0 else .74) * (1 - .035 * (i % 3))
            bend = [(0, 28), (.76, -48), (1, -20 + 8 * (i % 2))] if ring == 0 else [(0, 25), (.76, -37), (1, -14)]
            inner, outer = tints(kind if ring == 0 else "coral", i * 3.7 + ring)
            blade(p, L, L * (.31 if ring == 0 else .27) * (1.12 if n < 7 else 1), bend, inner, outer, mat if ring == 0 else "petal_coral", "petal_edge",
                  nu=12 if big else 6, nv=(24, 18)[ring] if big else 15, cup=1.25, rr=back, tuck=.16 if big else .19, ruffle=.011 if big else .005, thick=.012 if big else .02, slack=.08)
            (names, within)[ring].append(p.name)
    h = r.part(name + "_heart", at, euler(tilt), turned=True, loose=True)
    many = 22 if big else 6
    h.lathe([(size * .085, 0), (size * .08, size * .03), (size * .045, size * .055), (size * .018, size * .08), (size * .013, size * .30), (size * .016, size * .37)], (0, 0, 0), "stalk", 16 if big else 9, colour="#5fd0a0", caps=False)
    for k in range(5 if big else 3):
        a = k / (5 if big else 3) * 6.283
        h.ball(size * .017 + .001, (math.cos(a) * size * .022, size * .385, math.sin(a) * size * .022), "bead_pink", (1, 1.1, 1), 8)
    for i in range(many):
        t = (i + .5) / many
        a = i * 2.39996
        q = size * (.035 + .065 * math.sqrt(t))
        reach, tall = 1.35 + .70 * t, size * (.36 - .13 * t + .03 * (i % 3))
        end = Vector((math.cos(a) * q * reach, tall, math.sin(a) * q * reach))
        h.curve([(math.cos(a) * q * .8, size * .02, math.sin(a) * q * .8), (math.cos(a) * q * 1.05, tall * .55, math.sin(a) * q * 1.05), end], [size * .008 + .001, size * .005 + .001, size * .004 + .0008], "reed", seg=5 if big else 4, steps=3 if big else 2, colour=lambda c: mix("#e06a9a", "#ffe0b0", ease(c.y / size / .32)), caps=False)
        h.ball(size * .015 + .003, end, "heart", (1, .62, 1.7), 10 if big else 8, (0, 90 - math.degrees(a) + 25, 14), colour=lambda c, y=end.y, w=size * .009 + .002: mix("#d8602a", "#fff0c0", ease(.5 + (c.y - y) / w * .5)))
    b = r.part(name, at, smooth_angle=75, bloom=dict(petals=names, heart=h.name, shut=SHUT, open=open_, opens=2.6 if big else 1.3, stays=16 if big else 8, sounds=[note, "rustle_0"], volume=.6, burst="petals", count=10 if big else 4,
               size=[size * 1.1, size * 1.1, size * 1.1], at_local=list(tilt.to_3x3() @ Vector((0, size * .45, 0)))))
    spin = euler(tilt)
    b.lathe([(size * .052, -size * .10), (size * .07, -size * .07), (size * .135, -size * .035), (size * .168, size * .005), (size * .160, size * .035), (size * .10, size * .045), (0, size * .05)], (0, 0, 0), "stalk", 20 if big else 14, spin, colour="#3f9a80", caps=False)
    green = lambda s, v: mix("#3f9a80", "#b07ad0", ease(v * 1.3 - .2))
    for k in range(7 if big else 5):
        a = 360 * k / (7 if big else 5) + 20
        m = (tilt.to_3x3().to_4x4()) @ place((0, 0, 0), (0, a, 0)) @ place((0, -size * .03, size * .115))
        blade(b, size * (.30 + .03 * (k % 2)), size * .085, [(0, 60), (.5, 105), (1, 60)], green, green, "leaf_alien", m=m, nu=6 if big else 4, nv=9 if big else 5, ruffle=.010, thick=.03, claw=.2, cup=1.6, rr=size * .14)
    if within:
        # The inner ring opens less far, so it wants a word of its own. The cup it stands in carries it.
        c = r.part(name + "_cup", at, bloom=dict(petals=within, shut=SHUT, open=54, opens=3.2, stays=16, volume=0,
                   size=[size * 1.1, size * 1.1, size * 1.1], at_local=list(tilt.to_3x3() @ Vector((0, size * .45, 0)))))
        c.lathe([(size * .095, size * .03), (size * .098, size * .062), (size * .086, size * .066), (size * .070, size * .045)], (0, 0, 0), "stalk", 24, spin, colour="#b07ad0", caps=False)
    return b


# The one it is named for.
bx, bz = BIG
by = level(bx, bz)
root = r.part("great_stem", (bx, by, bz), solid=True, smooth_angle=75)
skin = lambda u, a: mix(mix("#5a3f86", "#2f8f80", ease(u * 1.5)), "#8fe0b8", ease(math.cos(5 * a) * .5 - .1) * .5)
feel = random.Random(61)
for i in range(6):
    a = i / 6 * 6.283
    at = lambda q, d, y: (math.cos(a + q) * d, y, math.sin(a + q) * d)
    wave = feel.uniform(0, 6.283)
    end = feel.uniform(2.05, 2.40)
    fat = lambda d: .165 - .125 * ease((d - .33) / (end - .33)) ** .9
    def along(d, side=0.0, lift=0.0):
        """A place in a root, d from the middle of the flower: it feels its way, and goes over and under the silt as it does."""
        q = .80 * math.exp(-(d - .33) * 1.15) + (.085 * math.sin(d * 3.9 + wave) * ease((d - .45) / .5) + side) / d
        x, z = math.cos(a + q) * d, math.sin(a + q) * d
        up = .20 * max(0, (.80 - d) / .47) ** 1.7 + .030 * math.sin(d * 5.3 + wave) * ease((d - .7) / .4) - .13 * ease((d - end + .42) / .42)
        return x, level(bx + x, bz + z) - by + fat(d) * .58 + up + lift, z
    ways = [.33, .45, .60, .78, .98, 1.18, 1.38, 1.58, 1.80, end - .15, end]
    path = [along(d) for d in ways]
    # Two or three lesser ones leave it, from its flank, where it has room.
    lesser = []
    for k, (d0, long, r0) in enumerate(((.98 + .1 * (i % 3), .78, .060), (1.42 - .08 * (i % 2), .52, .042))[:2 - (i % 3 == 1)]):
        s = (1, -1)[(i + k) % 2]
        lesser.append(([along(d0 + long * t, s * long * .62 * ease(t * .8 + .12) ** 1.1 * (1 if t else .2), -.030 - .05 * t ** 2) for t in (0, .2, .4, .6, .8, 1)], [r0, r0 * .95, r0 * .8, r0 * .62, r0 * .42, r0 * .16]))
    limb(root, [at(1.55, .11, .93), at(1.30, .145, .80), at(1.03, .215, .58), *path], [.10, .115, .140, *(fat(d) for d in ways)], "stalk", seg=15, steps=2, ribs=5, deep=.10, twist=.6, colour=skin, joints=1.7)
    for line_, thick_ in lesser:
        limb(root, line_, thick_, "stalk", seg=6, steps=2, colour=lambda u, b_: mix("#39807a", "#6f6a92", ease(u * 1.2)))
    lights = [(along(d), fat(d)) for d in (1.02, 1.29, 1.53)]
    for q in range(5):
        u = .95 + .30 * q
        x, _, z = along(u)
        heap(bx + x, bz + z, .34 - .03 * q, .085 - .008 * q)
    for k, ((x, y, z), wide_) in enumerate(lights):
        # Buttons of light up the roots, each in a collar of its own.
        size = .034 - .005 * k
        y += wide_ * 1.07
        root.lathe([(size * 1.75, -.018), (size * 1.50, .005), (size * .98, .004)], (x, y, z), "stalk", 10, caps=False, colour=lambda c, o=y: mix("#3a8a7c", "#a8f0cc", ease((c.y - o + .004) / .012)))
        root.lathe([(size, 0), (size * .80, size * .48), (0, size * .74)], (x, y, z), "bead", 10, caps=False, colour=lambda c, o=y, size=size: mix("#5a86b8", "#ffffff", ease((c.y - o) / size * 1.8)))
for i in range(6):
    a = 30 + 60 * i + rng.uniform(-10, 10)
    m = place((0, 0, 0), (0, a, 0))
    foot = m @ Vector((0, 0, .34))
    foot.y = .02
    m.translation = foot
    dark, pale = mix("#1f6a62", "#3a4f9a", (i % 3) / 2), mix("#6fd8b8", "#b08ae0", (i % 2))
    blade(root, rng.uniform(1.35, 1.8), .33, [(0, 16), (.30, 42), (.70, 82), (1, 108)], lambda s, v: mix(dark, pale, ease(v * .8) * .7 + .2 * abs(s)), lambda s, v: mix("#54407e", pale, v * .5), "leaf_alien", m=m, nu=8, nv=13, cup=2.4, rr=.35, ruffle=.012, thick=.012, claw=.10)
flower("great_bloom", (bx, by + .95, bz), 2.35, 9, "violet", (13, 184), big=True, note="gong_0")
r.light((bx, by + 2.6, bz), "#ff8fc0", 3.4, 10, bulb=.4)
r.spot("glow", (bx, by + 1.7, bz), colour="#ffb36a", power=3, reach=6, bulb=.3)
SMALL = [((-1.9, 3.6), .50, "blue"), ((2.0, 3.9), .62, "violet"), ((-5.35, 7.9), .75, "coral"), ((5.1, 4.2), .55, "blue"),
         ((2.7, 9.9), .7, "green"), ((-.7, 12.9), .6, "violet"), ((5.6, 8.9), .5, "coral"), ((-3.0, 2.2), .42, "green")]
stems = r.part("stems", smooth_angle=75)
for i, ((x, z), s, kind) in enumerate(SMALL):
    y = level(x, z)
    hh = s * rng.uniform(1.15, 1.75)
    # They lean a little towards whoever comes up the middle.
    yaw = math.degrees(math.atan2(-x, 4.5 - z)) + rng.uniform(-30, 30)
    lean = rng.uniform(14, 24)
    up = (place((0, 0, 0), (0, yaw, 0)) @ place((0, 0, 0), (lean, 0, 0))) @ Vector((0, 1, 0))
    top = Vector((x, y + hh, z))
    sx, sz = x - up.x * s * 1.5, z - up.z * s * 1.5
    foot = level(sx, sz)
    limb(stems, [(sx, foot - .12, sz), (sx, foot + .05, sz), (sx - up.x * s * .10, foot + (hh - .05) * .5, sz - up.z * s * .10), top - up * s * .32, top - up * s * .08],
         [s * .19, s * .105, s * .060, s * .05, s * .056], "stalk", seg=10, steps=3, ribs=5, deep=.09, twist=.8, colour=lambda u, a: mix("#54407e", "#46a88c", ease(u * 2)))
    heap(sx, sz, s * .42 + .10, .05 + .03 * s)
    for k in range(4):
        a = k * 97 + i * 40
        m = place((0, 0, 0), (0, a, 0))
        q = Vector((sx, foot + .012, sz)) + m.to_3x3() @ Vector((0, 0, s * .055))
        blade(stems, s * rng.uniform(.95, 1.35), s * .21, [(0, 18), (.5, 58), (1, 124)], lambda q_, v: mix("#1f7a6a", "#8fe8c0", ease(v) * .6 + .2 * abs(q_)), lambda q_, v: mix("#54407e", "#3f9a80", v), "leaf_alien",
              m=Matrix.Translation(q) @ m, nu=6, nv=8, cup=2.2, rr=s * .2, ruffle=.014, thick=.02, claw=.10)
    flower("bloom", tuple(top), s, 6 + i % 3, kind, (lean, yaw), note=f"glow_{i % 6}")
    if i < 5:
        r.light(tuple(top + Vector((0, s, 0))), KINDS[kind][1], .5, 4, bulb=.12)

# -- what grows between them --------------------------------------------------------------------------------------

def free(x, z, room=0.0):
    """Nothing else is standing there."""
    if abs(x) < 1.5 + room and z < 3.0 + room or abs(x) < 1.1 and z < 6.6:
        return False
    if math.hypot(x - bx, z - bz) < 2.3 + room or any(math.hypot(x - a, z - b) < c * 1.22 + room for a, b, c, _ in POOLS):
        return False
    if any(math.hypot(x - a, z - b) < .7 + room for a, b, _ in STONES) or any(math.hypot(x - a, z - b) < .35 + s * .35 + room for (a, b), s, _ in SMALL):
        return False
    return shore(x, z) < -.5 and causeway_free(x, z)
def causeway_free(x, z):
    return all(not (-1.25 < shore(a, b) < 1.5 and flora.bumps(a, b, .36, 21) + .25 * flora.bumps(a, b, 1.3, 4) > -.03) for a, b in ((x, z), (x + .3, z), (x - .3, z), (x, z + .3), (x, z - .3)))


# Reeds that light when a hand goes by.
reeds = 0
for i in range(60):
    a = i * 2.4
    d = 2.5 + (i % 9) * .62
    x, z = math.cos(a) * d * .95, 7.0 + math.sin(a) * d
    if reeds >= 15 or not free(x, z, .1):
        continue
    pink = reeds % 3 == 0
    n = r.part("reed", (x, level(x, z), z), flash=dict(slot="bead_pink" if pink else "bead", colour="#ff9ad6" if pink else "#a8fff0", power=1.6, fade=2.2, sounds=[f"glow_{i % 6}"], volume=.32, size=[.42, 1.3, .42], at_local=[0, .6, 0], cooldown=.25), lm=.3)
    reeds += 1
    first = rng.uniform(0, 6.28)
    heap(x, z, .27, .045)
    for k in range(3):
        t, hh = first + k * 2.094 + rng.uniform(-.4, .4), rng.uniform(.62, 1.35)
        q = (math.cos(t) * .16, math.sin(t) * .16)
        line = [(q[0] * .22, -.03, q[1] * .22), (q[0] * .8, hh * .6, q[1] * .8), (q[0] * 1.7, hh, q[1] * 1.7), (q[0] * 2.5, hh * .97, q[1] * 2.5), (q[0] * 2.72, hh - .13, q[1] * 2.72)]
        # Straight below and bent above, so most of the rings go where it bends.
        path, thick = spline(line, [.013, .010, .007, .005, .004], 8)
        rows = (0, 1, 2, 3, 7, 12, 15, 17, 19, 20, 21, 22, 23, 24, 25, 27, 29, 32)
        thick[:4] = [.030, .027, .0185, .0135]  # it is a bulb, down where the silt is
        n.tube([path[j] for j in rows], [thick[j] for j in rows], "reed", seg=5, _smooth=True, colour=lambda c, hh=hh: mix(mix("#2c1f48", "#7a56a8", ease(c.y / .12)), "#58b89a", ease((c.y - .08) / hh * 1.6)), caps=False)
        e = line[-1]
        n.lathe([(.004, .014), (.015, .008), (.0270, -.012), (.0285, -.021), (.022, -.018)][::-1], e, "reed", 9, colour=lambda c, y=e[1]: mix("#b894e8", "#6f4aa8", ease((c.y - y + .020) / .022)), caps=False)
        n.lathe([(0, -.097), (.0085, -.093), (.0195, -.076), (.0275, -.052), (.0265, -.030), (.021, -.014)], e, "bead_pink" if pink else "bead", 9, caps=False,
                colour=lambda c, y=e[1]: mix("#ffffff", "#7a6ad0", ease((c.y - y + .075) / .07) * .75))
fr = r.part("fronds", lm=0, smooth_angle=80)


def strap(p, foot, turn, L, hang, wide, low, high, rows=10, arch=2.15, fold=.45, curl=.35, power=1.7, blunt=.13):
    """A long leaf that goes up, over and down again, folded along its middle. low and high: its colours at the foot and the tip."""
    pts, cols, sw, uvs = [], [], [], []
    c, s = math.cos(turn), math.sin(turn)
    for j in range(rows):
        v = j / (rows - 1)
        v = max(0, min(1, v + .085 * (math.sin(2 * math.pi * (v - .20)) + .951)))  # closer together where it bends
        w = wide * math.sin(math.pi * (blunt + (1 - blunt) * v ** .9)) ** .7
        x, y, z = foot[0] + c * L * hang * v ** power, foot[1] + L * math.sin(v * arch) * .92, foot[2] + s * L * hang * v ** power
        roll = curl * math.sin(v * 5 + turn)
        for k in (-1, 0, 1):
            pts.append((x + s * k * w + c * roll * w * k * .6, y + abs(k) * w * fold, z - c * k * w + s * roll * w * k * .6))
            cols.append(mix(mix(low, high, ease(v * 1.15)), "#ffffff", .10 * abs(k) + .25 * v ** 4))
            uvs.append((.5 + .5 * k, .04 + .93 * v))
            sw.append(v)
    mesh(p, pts, [(j * 3 + k, j * 3 + k + 1, j * 3 + k + 4, j * 3 + k + 3) for j in range(rows - 1) for k in (0, 1)], "frond", uvs, cols, sw)


def pitcher(p, foot, turn, tall, body, lip):
    """A leaf that has made itself into a jug, with a ribbed lip to slip on and a lid to keep the rain out."""
    c, s = math.cos(turn), math.sin(turn)
    fat = tall * .19
    # how far along, how far out, how high, how wide
    side = [(0, 0, 0, .10), (.12, .09, .03, .20), (.26, .20, .12, .66), (.42, .27, .28, .96), (.58, .28, .47, 1.0), (.74, .25, .67, .80), (.87, .22, .84, .70), (.95, .21, .94, .88),
            (.97, .21, .985, 1.16), (.98, .21, 1.0, 1.10), (.96, .21, .975, .82), (.80, .22, .80, .58), (.6, .23, .62, .30)]
    seg, pts, cols, uvs = 14, [], [], []
    for n, (v, d, h, w) in enumerate(side):
        for k in range(seg):
            a = k / seg * 6.283
            rib = 1 + (.06 * (k % 2) if 7 < n < 11 else 0)
            q = fat * w * rib
            front = math.cos(a)  # the mouth is higher at the back, where the lid hangs
            dy = -front * fat * w * (.34 if n > 6 else .10)
            pts.append((foot[0] + c * (d * tall + front * q) - s * math.sin(a) * q, foot[1] + h * tall + dy, foot[2] + s * (d * tall + front * q) + c * math.sin(a) * q))
            uvs.append((k / seg * 3, .97 - .93 * v))
            cols.append(rgb(lip) if 7 < n < 11 else mix(mix("#2f8a78", body, ease(v * 1.7)), "#ffe6c8", .4 * ease((v - .6) * 3)) if n < 8 else mix(body, "#1a0c24", .75))
    mesh(p, pts, [(j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k)[::-1] for j in range(len(side) - 1) for k in range(seg)], "bell", uvs, cols, around=3)
    m = Matrix.Translation((foot[0] + c * tall * (.21 - .185), foot[1] + tall * 1.055, foot[2] + s * tall * (.21 - .185))) @ place((0, 0, 0), (0, 90 - math.degrees(turn), 0))
    blade(p, tall * .40, tall * .15, [(0, 38), (.5, 68), (1, 82)], lambda q, v: mix(body, "#ffd8b0", .3 + .5 * abs(q)), lambda q, v: mix("#2f8a78", body, v), "petal_" + ("coral" if rgb(body)[0] > rgb(body)[2] else "violet"), m=m, nu=6, nv=5, cup=2.2, rr=tall * .1, thick=.02, claw=.12)


def sea_pen(p, foot, turn, tall, dark, pale):
    """Half a feather and half an animal: a stem full of water, and a comb of arms down each side of it."""
    c, s = math.cos(turn), math.sin(turn)
    line = [(foot[0] + c * tall * q, foot[1] + tall * h, foot[2] + s * tall * q) for q, h in ((0, -.05), (.01, .16), (.06, .48), (.17, .80), (.33, .98))]
    path, thick = spline(line, [tall * k for k in (.030, .042, .034, .020, .006)], 3)
    p.tube(path, thick, "flesh", seg=6, _smooth=True, caps=False, colour=lambda q: mix(dark, pale, ease((q.y - foot[1]) / tall)))
    pts, cols, sw, uvs, faces = [], [], [], [], []
    for n in range(12):
        t = .24 + .72 * n / 11
        k = t * (len(path) - 1)
        i = min(len(path) - 2, int(k))
        at, way = path[i].lerp(path[i + 1], k - i), (path[i + 1] - path[i]).normalized()
        long = tall * .30 * math.sin(math.pi * (.14 + .80 * (n / 11))) ** .8
        for side in (-1, 1):
            out = Vector((-s, 0, c)) * side
            o = len(pts)
            for v in (0, .5, 1):
                mid = at + out * long * v * .92 + way * long * (.55 * v - .10) + Vector((c, .25, s)) * long * .28 * v * v
                w = way * tall * .036 * (.85, 1.25, .16)[int(v * 2)]
                slip = Vector((c, .3, s)) * tall * .011  # like tiles, each arm lies over the next
                pts += [mid - w + slip, mid + w - slip]
                cols += [mix(dark, pale, .35 + .5 * v), mix(pale, "#ffffff", .5 * v)]
                uvs += [(.2 + .6 * v, .5), (.2 + .6 * v, .95)]
                sw += [t * .6 + .3 * v] * 2
            faces += [(o + a, o + a + 1, o + a + 3, o + a + 2) for a in (0, 2)]
    mesh(p, pts, faces, "frond", uvs, cols, sw)


grown = 0
for i in range(400):
    a, d = rng.uniform(0, 6.283), rng.uniform(1.5, 8.4)
    x, z = math.cos(a) * d, 6.8 + math.sin(a) * d
    if grown >= 24 or not free(x, z, .12):
        continue
    grown += 1
    tall = rng.uniform(.45, 1.15)
    c = ("#2f9f96", "#6a4ab8", "#3f6fc8", "#a84a90")[grown % 4]
    ways = [(k * .898 + rng.uniform(-.3, .3), tall * rng.uniform(.55, 1.1), rng.uniform(.45, .85)) for k in range(7)]
    foot = lambda q, d: (x + math.cos(q) * d, min(level(x + math.cos(q) * d, z + math.sin(q) * d), level(x, z)) - .045, z + math.sin(q) * d)
    heap(x, z, .30, .055)
    kind = (0, 1, 0, 2, 0, 3)[grown % 6]
    if kind == 0:
        for q, L, hang in ways:
            strap(fr, foot(q, .035), q, L, hang, .046 * L ** .5, mix(c, "#0f2a3a", .45), mix(c, "#d8ffe8", .55))
        for q, L, _ in ways[:3]:
            strap(fr, foot(q + 1.2, .012), q + 1.2, L * .62, .22, .034 * L ** .5, mix(c, "#5fd8a8", .35), "#d8ffe0", rows=7, arch=1.7)
    elif kind == 1:
        # Leaves in a whorl that holds water, the young ones in the middle the colour of what it hopes for.
        for k in range(15):
            q, f_ = k * 2.4 + ways[0][0], k / 14
            L = min(.62, tall * .62) * (1 - .55 * f_)
            strap(fr, foot(q, .050 - .030 * f_), q, L * 1.15, 1.02 - .72 * f_, .050 - .016 * f_, mix("#1f6a6a", "#ff5a86", ease(f_ * 1.6 - .5)), mix(mix(c, "#7ad8b0", .5), "#ffc49a", ease(f_ * 1.6 - .5)), rows=8, arch=2.0 - .5 * f_, fold=.75, curl=.08, power=1.35, blunt=.34)
    elif kind == 2:
        body, lip = (("#c84a7a", "#ffc070"), ("#7a4ad0", "#8ff0d8"))[grown % 4 == 1]
        for k, (q, L, _) in enumerate(ways[:3]):
            q = ways[0][0] + k * 2.094
            pitcher(fr, foot(q, .03), q, (.30, .40, .24)[k] + .10 * tall, body, lip)
        for q, L, _ in ways[3:]:
            strap(fr, foot(q, .02), q, L * .55, .9, .040, "#1f6a62", "#6fd8a8", rows=7, arch=2.3)
    else:
        for k, (q, L, _) in enumerate(ways[:3]):
            q = ways[0][0] + k * 2.094
            sea_pen(fr, foot(q, .07), q, (.62, .46, .36)[k] + .22 * tall, *(("#5a2f8a", "#ff9ac8"), ("#8a3a4a", "#ffb87a"))[grown % 4 == 2])
# Anemones on the floor of the pools, and what has crept up the stones.
an = r.part("anemones", lm=0)
for (px, pz, pr, dp), (ax, az) in ((POOLS[a], b) for a in range(3) for b in ((.32, .1), (-.38, .22), (.02, -.42))):
    x, z = px + ax * pr, pz + az * pr
    y = level(x, z)
    s = rng.uniform(.10, .16)
    tone = rng.choice(("#c84a9a", "#5a8ad8", "#e0a860"))
    an.lathe([(s * .66, -.03), (s * .52, s * .08), (s * .47, s * .30), (s * .56, s * .50), (s * .50, s * .56), (s * .22, s * .52), (s * .07, s * .55), (0, s * .47)], (x, y, z), "flesh", 15, caps=False,
             colour=lambda c_, y=y, s=s, tone=tone: mix(mix(tone, "#30204a", .55), mix(tone, "#ffe6b8", .5), ease((c_.y - y) / s * 1.7)))
    heap(x, z, s * 1.7, s * .22)
    for k in range(15):
        a, f_ = k * 2.4, k / 14
        q, long = s * (.24 + .26 * f_), s * (1.05 - .25 * f_)
        lie = .35 + 1.05 * f_ + .25 * math.sin(k * 5.1)
        top_ = min(-.165, y + s * .5 + long * math.cos(lie) ** 2)
        way = lambda u: (x + math.cos(a + u * .35) * (q + long * math.sin(lie) * u), y + s * .5 + (top_ - y - s * .5) * u ** .75, z + math.sin(a + u * .35) * (q + long * math.sin(lie) * u))
        an.tube([way(u) for u in (0, .35, .68, .90, 1.0)], [s * .068, s * .056, s * .046, s * .062, s * .018], "flesh", seg=4, caps=False, _smooth=True,
                colour=lambda c_, o=Vector((x, y + s * .5, z)), s=s, tone=tone: mix(mix(tone, "#30204a", .25), "#f4ffe8", ease(((c_ - o).length / s - .55) * 1.6)))

# -- a long way off, and overhead ---------------------------------------------------------------------------------

ar = r.part("far_growth", lm=.06, smooth_angle=75)
for i in range(13):
    a = i / 13 * 6.283 + .2
    if abs(math.sin(a) + 1) < .1:
        continue
    d = rng.uniform(17, 27)
    x, z, hh = math.cos(a) * d, 7 + math.sin(a) * d, rng.uniform(5, 12)
    t = rng.uniform(0, 6.283)
    out = lambda k, y: (x + math.cos(t) * hh * k, y, z + math.sin(t) * hh * k)
    limb(ar, [out(-.05, -3), out(.02, hh * .3), out(.12, hh * .75), out(.40, hh), out(.64, hh * .90), out(.70, hh * .74)], [1.05, .46, .33, .23, .15, .085], "stalk", seg=10, steps=3, ribs=5, deep=.13, twist=2.2, colour=lambda u, a: mix(mix(mix("#0d2436", "#4a3f8c", ease(u * 6 - .5)), "#4fae92", ease(u * 1.5 - .15)), "#a8e8c8", .35 * ease(math.cos(5 * a + 2.2 * u * 6.283) * 1.4 - .3)))
    e = Vector(out(.70, hh * .74))
    c = rng.choice(("#c84a9a", "#5a6ad8", "#48c8b8"))
    pts, cols = [], []
    # A bell with a scalloped hem, its inside as well as its outside.
    turn = [(.05, .05), (.26, .03), (.44, -.08), (.64, -.33), (.79, -.80), (.92, -1.24), (1.08, -1.50), (1.26, -1.60), (1.23, -1.64), (.88, -1.32), (.60, -.55), (0, -.16)]
    many, last = 24, 7
    uvs = []
    for j, (q, y) in enumerate(turn):
        v = j / last if j <= last else 1 - .85 * (j - last - 1) / (len(turn) - last - 2)
        for k in range(many):
            b = k / many * 6.283
            hem = max(0, (v - .55) / .45) ** 1.5
            # Six petals grown together, with a groove down each seam, and each hem turned up in the middle.
            q_ = q * (1 + .045 * v * math.cos(b * 6)) + .07 * hem * math.cos(b * 6)
            pts.append((e.x + math.cos(b) * q_, e.y + y + .15 * hem * math.cos(b * 6) , e.z + math.sin(b) * q_))
            uvs.append((k / many * 6 + .5, .06 + .90 * v))
            body = mix(mix("#3f8a8c", c, ease(v * 1.9)), "#ffe0f4", .55 * hem + .10 * math.cos(b * 6) * v)
            cols.append(body if j <= last else mix(body, "#ffd0a0", .35 * (1 - v)))
    mesh(ar, pts, [(j * many + k, j * many + (k + 1) % many, (j + 1) * many + (k + 1) % many, (j + 1) * many + k) for j in range(len(turn) - 1) for k in range(many)] + [range(many)[::-1]], "bell", uvs, cols, around=6)
    # The cap it hangs by, and the pistil. No stamens: two of them beside it make a face.
    ar.lathe([(0, .12), (.10, .11), (.20, .02), (.30, -.06), (.27, -.09)][::-1], tuple(e), "stalk", 10, caps=False, colour="#5a4a94")
    ar.tube([(e.x, e.y - .1, e.z), (e.x + .02, e.y - .8, e.z), (e.x, e.y - 1.5, e.z)], [.05, .045, .08], "stalk", seg=6, caps=False, _smooth=True, colour="#8fe0b8")
    ar.ball(.27, (e.x, e.y - 1.66, e.z), "bead", (1, 1.25, 1), seg=10, colour=lambda c_, y=e.y - 1.66: mix("#ffffff", "#6a7ae0", ease((c_.y - y) / .34 * .6 + .35) * .8))
# Jellyfish, who take this for the sea.
for i in range(6):
    a = i / 6 * 6.283
    x, y, z = math.cos(a) * rng.uniform(2.9, 5.2), rng.uniform(2.35, 3.3), 7 + math.sin(a) * rng.uniform(2.9, 5.2)
    if math.hypot(x - bx, z - bz) < 2.9:
        y += .9
    s = r.part("drifter", (x, y, z), idle=dict(bob=[.3, .22, .3], spin=[0, 14, 0], rock=[8, 0, 8], period=rng.uniform(7, 13), offset=rng.random()), flash=dict(slot="bead", colour="#c8fff4", power=1.8, fade=2.5, sounds=[f"glow_{(i * 2) % 6}"], volume=.5, burst="stars", count=8), floats=True, loose=True, smooth_angle=80)
    R = (.26, .20, .23, .29, .19, .24)[i]
    # The bell: over the crown, round the frilled hem, and back up inside.
    turn = [(0, .70, 0), (.20, .685, .1), (.42, .61, .22), (.64, .47, .37), (.82, .27, .53), (.94, .04, .69), (.995, -.17, .83), (1.0, -.29, .93), (.955, -.36, 1), (.90, -.29, .97), (.82, .00, .7), (.52, .28, .4), (0, .40, 0)]
    pts, uvs, ribs = [], [], 28
    for q, h_, v in turn:
        for k in range(ribs + 1):
            b = k / ribs * 6.283
            hem = max(0, (v - .55) / .45)
            # Seven lobes, and where two of them meet a notch, with an eye of sorts in it. It is thicker over each canal.
            lobe = abs(math.cos(b * 3.5)) ** .6 * 2 - 1
            q_ = q * R * (1 + .030 * hem * lobe + .006 * math.cos(b * 16) * min(1, v * 3))
            pts.append((math.cos(b) * q_, R * (h_ - .085 * hem * lobe), math.sin(b) * q_))
            uvs.append((k / ribs, .03 + .94 * v))
    w = ribs + 1
    mesh(s, pts, [(j * w + k, j * w + k + 1, (j + 1) * w + k + 1, (j + 1) * w + k) for j in range(len(turn) - 1) for k in range(ribs)], ("jelly_pink", "jelly_blue")[i % 2], uvs)
    # Four horseshoes under the crown, open outwards, which is how you know it is a moon jelly.
    for k in range(4):
        b = k * math.pi / 2 + .4
        mx, mz = math.cos(b) * R * .315, math.sin(b) * R * .315
        s.curve([(mx + math.cos(b + math.pi + q) * R * (.165 + .012 * math.cos(q * 5)), R * (.455 + .045 * math.cos(q)), mz + math.sin(b + math.pi + q) * R * (.165 + .012 * math.cos(q * 5))) for q in (-2.35, -1.75, -1.15, -.4, .4, 1.15, 1.75, 2.35)],
                [R * .012, R * .026, R * .031, R * .028, R * .028, R * .031, R * .026, R * .012], "bead", seg=5, steps=1, colour=lambda c_, b=b, R=R: mix("#ffffff", "#7a6ad0", ease((math.hypot(c_.x, c_.z) / R - .15) / .32) * .75))
    pale = ("#ffb8e4", "#b8d4ff")[i % 2]
    dusk = ("#7a2a78", "#2f3a94")[i % 2]
    # The throat they hang from, four arms with lips to them, and a fringe.
    s.lathe([(R * .11, -.10 * R), (R * .13, .10 * R), (R * .17, .30 * R), (R * .25, .39 * R)], (0, 0, 0), "jelly_lace", 16, caps=False, colour=lambda c_, R=R: mix(pale, dusk, .25 + .25 * math.cos(math.atan2(c_.z, c_.x) * 4) * ease(c_.y / R / .3)))
    for k in range(4):
        b = k * math.pi / 2 + .4
        long = R * rng.uniform(2.6, 3.3)
        pts, cols, sw = [], [], []
        rows = 22
        for j in range(rows):
            v = j / (rows - 1)
            turn_ = b + v * 1.3
            d_ = R * (.10 + .20 * math.sin(v * 2.6))
            cx, cz = math.cos(turn_) * d_, math.sin(turn_) * d_
            w_ = R * .175 * math.sin(math.pi * min(1, .20 + .80 * v)) ** .75 * (1 - .35 * v)
            for q in (-1, -.55, 0, .55, 1):
                # The lips are longer than what they are on, so they fold: one way and then the other, and more towards the edge.
                fold = math.sin(v * 19 + (0 if q > 0 else 1.9) + abs(q) * .7) * abs(q) ** 1.6 * R * .105 * min(1, v * 5)
                pull = math.cos(v * 19 + (0 if q > 0 else 1.9)) * abs(q) ** 2 * R * .030 * min(1, v * 5)
                pts.append((cx - math.sin(turn_) * (q * w_ + (pull if q > 0 else -pull)) + math.cos(turn_) * fold, R * .05 - long * v, cz + math.cos(turn_) * (q * w_ + (pull if q > 0 else -pull)) + math.sin(turn_) * fold))
                cols.append(mix(mix(mix(pale, dusk, .30 + .50 * v), "#ffffff", ease(abs(q) * 1.7 - .75) * .71), pale, .5 * ease(1 - v * 5)))
                sw.append(v)
        mesh(s, pts, [(j * 5 + q, j * 5 + q + 1, j * 5 + q + 6, j * 5 + q + 5) for j in range(rows - 1) for q in range(4)], "jelly_lace", cols=cols, sways=sw)
    for k in range(11):
        b = (k + .5 + .25 * math.sin(k * 5.1)) / 11 * 6.283
        long = R * (.65 + 1.5 * abs(math.sin(k * 2.3)) ** 1.5)
        drift_ = .10 + .16 * math.sin(k * 1.7)
        s.curve([(math.cos(b + drift_ * u) * R * f_, -R * .31 - long * u, math.sin(b + drift_ * u) * R * f_) for u, f_ in ((0, .955), (.22, .99), (.48, .90), (.76, .93), (1, .84))],
                [R * .015, R * .012, R * .010, R * .007, R * .003], "jelly_lace", seg=3, steps=2, caps=False, colour=lambda c_, R=R: mix(pale, dusk, .55 * ease((-c_.y / R - .3) / 1.8)), sway=lambda c_, R=R: min(1, max(0, -c_.y / R / 2.4)))
r.sky(63, "sky_alien", 1, (0, -3, 7), segments=30).rig["lm"] = .02

# Further off than anybody has been: islands that cooled in steps, and what grows on them, up to its knees in mist.
AIR = horizon.linear("#1e727f", .82)
off = horizon.Far(r, "far_isles", AIR, .60, seed=11)
wild = off.rng


def flat(a, d, u, h, near=0):
    """A place on an upright sheet that faces the island: u along it, h above the sea, near metres nearer."""
    s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
    return s * (d - near) + c * u, h - .62, 7 + c * (d - near) - s * u


def isle(a, d, half, tall, colour, haze):
    steps, line_ = 15, []
    marks = sorted(wild.uniform(-1, 1) for _ in range(steps - 1))
    peak = wild.uniform(-.45, .45)
    hump = lambda k: tall * (.04 + .96 * (1 - abs((k - peak) / (1 + (peak if k < peak else -peak)))) ** 1.25)
    for m0, m1 in zip([-1, *marks], [*marks, 1]):
        k = wild.uniform(.80, 1.08)
        line_ += [(m0 * half, hump(m0) * k), (m1 * half - .02, hump(m1) * k)]
    c = [horizon.blend(colour, AIR, haze + (1 - haze) * m) for m in (1, .55, 0)]
    off.strip([[flat(a, d, u, h * k) for u, h in line_] for k in (0, .4, 1)], [[q] * len(line_) for q in c])


def growth(a, d, tall, kind, haze):
    """A stem that comes up out of the water, and a bud, a bell or a parasol on it."""
    tone = lambda c, h: horizon.blend(c, AIR, haze + (1 - haze) * max(0, 1 - h / (tall * .55)) ** 1.3)
    way, bow = wild.choice((-1, 1)), wild.uniform(.10, .24)
    line_ = [(way * bow * tall * math.sin(k * 1.7) * k, tall * k) for k in (i / 9 for i in range(10))]
    if kind == 1:  # the end of it hangs over
        u, h = line_[-1]
        line_ += [(u + way * tall * .075 * (1 - math.cos(q)) + way * tall * .012, h + tall * .085 * math.sin(q)) for q in (.45, .95, 1.5, 2.1, 2.7, 3.14)]
    edges = []
    for i, (u, h) in enumerate(line_):
        way_ = Vector(line_[min(i + 1, len(line_) - 1)]) - Vector(line_[max(i - 1, 0)])
        q = Vector((way_.y, -way_.x)).normalized() * tall * (.040 - .029 * min(1, i / 9))
        edges.append([flat(a, d, u - q.x, h - q.y), flat(a, d, u + q.x, h + q.y)])
    off.strip(edges,
              [[tone("#142b4c", q[1]), tone("#1c4660", q[1])] for q in line_])
    u, h = line_[-1]
    body, rim = (("#33285f", "#70459a"), ("#1f3a6e", "#3f7fae"), ("#4a2560", "#a04f8e"))[wild.randrange(3)]
    if kind == 0:  # a bud, half open
        size = tall * wild.uniform(.20, .27)
        for k, turn in enumerate((-44, 44, -23, 23, 0)):
            q = math.radians(turn + wild.uniform(-4, 4))
            p_ = lambda s, t: flat(a, d, u + size * (s * math.cos(q) + t * math.sin(q)), h + size * (t * math.cos(q) - s * math.sin(q)) - size * .08, .3 + .2 * k)
            off.add([p_(0, 0), p_(-.17, .28), p_(-.15, .62), p_(0, 1), p_(.15, .62), p_(.17, .28), p_(0, .45)],
                    [tone(body, h)] * 3 + [tone(rim, h)] + [tone(body, h)] * 2 + [tone(horizon.blend(body, rim, .45), h)], [(6, i, (i + 1) % 6) for i in range(6)])
        off.add([flat(a, d, u + size * .10 * math.cos(q), h + size * (.25 + .16 * math.sin(q)), 1.6) for q in (i * .7854 for i in range(8))] + [flat(a, d, u, h + size * .25, 1.6)],
                [tone(horizon.blend(body, rim, .45), h)] * 8 + [tone("#7fe6d2", h)], [(8, i, (i + 1) % 8) for i in range(8)])
    elif kind == 1:  # a bell, and its light
        size = tall * .13
        side_ = [(-.16, 0), (-.50, -.32), (-.66, -.82), (-.95, -1.12), (-.5, -1.02), (0, -1.16), (.5, -1.02), (.95, -1.12), (.66, -.82), (.50, -.32), (.16, 0)]
        off.add([flat(a, d, u + size * x, h + size * y, .3) for x, y in side_] + [flat(a, d, u, h - size * .5, .3)], [tone(horizon.blend(body, rim, min(1, -y)), h) for _, y in side_] + [tone(body, h)], [(11, i, (i + 1) % 11) for i in range(11)])
        off.add([flat(a, d, u + size * .24 * math.cos(q), h - size * 1.16 + size * .24 * math.sin(q), .1) for q in (i * .7854 for i in range(8))] + [flat(a, d, u, h - size * 1.16, .1)],
                [tone("#2c8f8a", h)] * 8 + [tone("#8ff0dc", h)], [(8, i, (i + 1) % 8) for i in range(8)])
    else:  # a parasol
        size = tall * wild.uniform(.24, .32)
        top_ = [(math.cos(q), .42 * math.sin(q) ** .8) for q in (math.pi * i / 10 for i in range(11))]
        hem = [(x * .98, -.05 - .05 * (i % 2)) for i, (x, _) in enumerate(top_)][::-1]
        off.add([flat(a, d, u + size * x, h + size * y, .3) for x, y in top_ + hem] + [flat(a, d, u, h + size * .1, .3)], [tone(horizon.blend(body, rim, y * 1.6), h) for _, y in top_] + [tone(body, h)] * 11 + [tone(body, h)], [(22, i, (i + 1) % 22) for i in range(22)])


for count, d0, d1, small, large, haze in ((9, 50, 54, 14, 20, .30), (12, 36, 45, 8, 15, .04)):
    for i in range(count):
        a, d = 360 * (i + wild.uniform(-.3, .3)) / count + d0, wild.uniform(d0, d1)
        half = wild.uniform(4, 8) * d / 40
        isle(a, d + .8, half, wild.uniform(1.1, 2.6) * d / 40, "#17304f", haze)
        for k in range(1 + (i % 3 > 0)):
            growth(a + (k * 2 - .6) * wild.uniform(.2, .8) * half * 57 / d * .6, d - k, wild.uniform(small, large) * (1 - .35 * k), (i + k) % 3, haze)
off.done()

# -- where people are ---------------------------------------------------------------------------------------------

for x, z, y in STONES:
    s = r.part("low_stone", (x, level(x, z), z), solid=True, smooth_angle=70)
    turn = rng.uniform(0, 6)
    pts, cols, uvs = [], [], []
    # Worn by the tide, and by sitting: broad, and dished a little on top.
    side = [(.40, -.16), (.47, .02), (.50, .14), (.485, .235), (.44, .295), (.37, .325), (.24, .322), (.11, .315)]
    run = [sum(math.dist(side[i], side[i + 1]) for i in range(j, len(side) - 1)) + .11 for j in range(len(side))]
    for (q, h_), far in zip(side, run):
        for k in range(36):
            a = k / 36 * 6.283
            wob = 1 + .13 * math.sin(a * 2 + turn) + .05 * math.sin(a * 3 + turn * 2) + .035 * noise.noise(Vector((math.cos(a) * 2 + turn, h_ * 7, math.sin(a) * 2)))
            pts.append((math.cos(a) * q * wob * 1.05, h_ + .012 * noise.noise(Vector((math.cos(a) * q * 7, turn, math.sin(a) * q * 7))), math.sin(a) * q * wob * .92))
            uvs.append((math.cos(a) * far / 2.1 + turn, math.sin(a) * far / 2.1))
            at_ = Vector((math.cos(a) * q * 3 + turn, h_ * 4, math.sin(a) * q * 3))
            c = mix(mix("#6a6a90", "#c8bfd4", ease(h_ * 3.6)), "#8fa0c0", ease(.5 + 1.6 * noise.noise(at_ * .8)))
            c = mix(c, "#3f9c86", .8 * ease((.13 + .10 * noise.noise(at_) - h_) / .12))  # as far up as the tide comes
            c = mix(c, mix("#d0a860", "#cc86a8", ease(.5 + 2 * noise.noise(at_ * .5))), .6 * ease(noise.noise(at_ * 1.7 + Vector((0, 9, 0))) * 3.6 - .7))
            cols.append(tuple(v * (.45 + .55 * ease((h_ + .05) / .16)) for v in c))
    pts.append((0, .312, 0))
    uvs.append((turn, 0))
    cols.append(rgb("#c8bfd4"))
    faces = [(j * 36 + k, (j + 1) * 36 + k, (j + 1) * 36 + (k + 1) % 36, j * 36 + (k + 1) % 36) for j in range(len(side) - 1) for k in range(36)]
    faces += [((len(side) - 1) * 36 + k, len(pts) - 1, (len(side) - 1) * 36 + (k + 1) % 36) for k in range(36)]
    mesh(s, pts, faces, "basalt", uvs, cols)
    r.spot("seat", (x, level(x, z) + .34, z), (0, y, 0), name="low_stone")
for i in range(16):
    a = 2 * math.pi * i / 16
    r.collider((3.9, 8, .3), (math.sin(a) * 9.1, 2, 6.9 + math.cos(a) * 9.1), (0, math.degrees(a), 0))
f.home_mat(r, (0, .001, 1.5), 0, "velvet_blue", "petal_edge")
r.spawn((0, .06, 1.5), 0)
# The moon, from as far off as there is room for one, and what the curtains of light send down on the other side.
r.light((MOON[0] * 45, MOON[1] * 45, 7 + MOON[2] * 45), "#c4d4ff", 1.9, 190, "spot", rot=(36.9, 131.5, 0), angle=58, bulb=.5, look=330)
r.light((4, 8, 5), "#6fd0cc", 3.4, 24, bulb=2)
r.spot("bits", (0, 2.2, 7), of="fireflies", size=[14, 4, 14], colour="#7dffe0", rate=12)
r.spot("sound", (0, 0, 14), clip="loop_sea", volume=.28, reach=30, near=10, pitch=.8)
r.spot("sound", (bx, 2, bz), name="pools", clip="AlienBloom/loop_pools", volume=.25, reach=18, near=4)
r.spot("probe", (0, 1.9, 6), size=[40, 20, 40], open=True)
r.air(ambient="#4a4a78", fog=AIR, density=.024, bounds=((0, 3, 7), (20, 10, 20)), edge=3)

# -- what can be done to it ---------------------------------------------------------------------------------------

fate = random.Random(7)  # a luck of its own, so that the rest of the island stays as it was


def splinter(p, corners, at, glass="glass_clear", thick=.002, dull=()):
    """One flat piece of glass, its edges white where it broke. dull: which edges are in the frame, and are not drawn."""
    n = len(corners)
    for z in (thick, -thick):
        p.mesh([at(*q, z) for q in (corners if z > 0 else corners[::-1])], [range(n)], glass, closed=False)
    for i in range(n):
        if i not in dull:
            a, b = corners[i], corners[(i + 1) % n]
            p.mesh([at(*a, thick), at(*a, -thick), at(*b, -thick), at(*b, thick)], [range(4)], "crack", closed=False)


def strewn(p, places, size, glass="glass_clear", thick=.002):
    """And what is out, lying where it fell: places are (x, y, z) in the part."""
    for x, y, z in places:
        n, turn = fate.choice((3, 3, 4, 5)), fate.uniform(0, 6.28)
        ways = [(turn + (i + fate.uniform(-.25, .25)) / n * 6.283, size * fate.uniform(.45, 1.15)) for i in range(n)]
        q = [(math.cos(a) * far, math.sin(a) * far * .8) for a, far in ways]
        tilt = fate.uniform(-.05, .05)
        splinter(p, q, lambda a, b, h: (x + a, y + thick + .001 + abs(tilt) * size * 1.3 + h + a * tilt, z - b), glass, thick)


def clearing(x, z, room=.12):
    """The nearest place to there where nothing else is standing."""
    for i in range(400):
        a, d = i * 2.4, .06 * i ** .5
        if free(x + math.cos(a) * d, z + math.sin(a) * d, room):
            return x + math.cos(a) * d, level(x + math.cos(a) * d, z + math.sin(a) * d), z + math.sin(a) * d
    raise SystemExit(f"AlienBloom: nowhere to put anything near {x}, {z}")


# The first pool sets, if something cold enough gets into it.
def frosted(c):
    q = Vector((c.x * 1.4, 0, c.z * 1.4))
    return mix("#35708a", "#b4d6e4", max(0, min(1, .36 + .65 * noise.noise(q) + .35 * noise.noise(q * 3.3) + .5 * max(0, 1 - abs(noise.noise(q * .7 + Vector((5, 0, 2)))) * 12))))


r.part("pool_ice", (POOLS[0][0], -.13, POOLS[0][1]), solid=True, loose=True).sheet(
    lambda u, v: (lambda x, z: (x * math.sqrt(1 - z * z / 2) * 1.50, .012, z * math.sqrt(1 - x * x / 2) * 1.50))(u * 2 - 1, v * 2 - 1), 10, 10, "sheet_ice", uv_scale=(1, 1), colour=frosted)
beds = r.part("fruit_beds")


def bed(at, dark, pale, n=5, size=.17, cup=None, crown="#54407e"):
    """What a fruit grew on: a stub of a stem out of the sand with a dish on top of it, big leaves that spring out of its side, each with a
    keel that runs down into it, and small ones over where they join. cup is the inside of that dish, from the rim to the middle."""
    dish = cup or [(.0375, .0195), (.031, .0165), (.024, .0140), (.013, .0125), (.008, .0050), (0, .0040)]
    wide, high_ = dish[0]
    beds.lathe([(wide * 1.25, -.045), (wide * 1.02, -.012), (wide * .94, high_ * .3), (wide * 1.09, high_ + .0005), (wide * 1.05, high_ + .0022), *dish], tuple(at), "stalk", 22, caps=False, wobble=.03,
               colour=lambda c: mix(mix(crown, "#1c1a30", .55 * ease((.004 - c.y + at[1]) / .02)), pale, .40 * ease((c.y - at[1] - high_ * .6) / .012) * ease((math.hypot(c.x - at[0], c.z - at[2]) - wide * .5) / (wide * .4))))
    start = wide * .80
    for k in range(n):
        turn = 360 * k / n + 15
        m = Matrix.Translation(at) @ place((0, 0, 0), (0, turn, 0)) @ place((0, high_ * .12, start))
        blade(beds, size * (1 + .15 * (k % 2)) + .035 - start, size * .24, [(0, 62), (.22, 50), (.50, 74), (1, 50)], lambda s, v: mix(mix(crown, dark, ease(v * 5)), pale, ease(v)), lambda s, v: mix(mix(crown, dark, ease(v * 5)), pale, .4 * v), "leaf_alien", m=m, nu=4, nv=11, cup=2, rr=.06, ruffle=.016, thick=.030, claw=.13)
        # The keel, thick where it leaves the stem and gone by the middle of the leaf.
        if not cup:
            beds.tube([m @ Vector((0, y_, z_)) for y_, z_ in ((-.010, -.012), (-.0035, .010), (.012, .034), (.030, .058))], [.0100, .0088, .0056, .0012], "stalk", seg=6, caps=False, _smooth=True, colour=lambda c, o=m @ Vector((0, 0, 0)): mix(crown, pale, .35 * ease((c - o).length / .06)))
        m = Matrix.Translation(at) @ place((0, 0, 0), (0, turn + 180 / n, 0)) @ place((0, high_ * .10, start + .004))
        blade(beds, size * .30, size * .115, [(0, 66), (.45, 28), (1, 78)], lambda s, v: mix(dark, pale, .75 * v), lambda s, v: mix(crown, dark, v), "leaf_alien", m=m, nu=4, nv=4, cup=1.6, rr=.03, thick=.05, claw=.22)


# This is cold enough: a fruit that keeps the winter in.
q = clearing(-1.62, 4.85)
bed(q, "#1f4a7a", "#bfe6f4")
ff = r.part("frost_fruit", (q[0], q[1] + .012, q[2]), grab=dict(name="Frost fruit", mass=.2, tags_out=["Cold", "Freezer"], tip=[0, .055, 0], radius=.075, sounds=["tink_1", "glow_3"], volume=.4, home_after=90))
# It has grown in seven, like a mandarin, and the cold has drawn feathers of rime out of the ridges.
FROST = [(.004, .004), (.022, .001), (.038, .010), (.049, .027), (.054, .049), (.051, .071), (.040, .089), (.024, .099), (.010, .098), (.002, .093)]
frosty = [q for q, _ in zip(*spline([(d, y, 0) for d, y in FROST], 0, 2))]
pts, cols = [], []
for q in frosty:
    for k in range(28):
        a = k / 28 * 6.283
        ridge = abs(math.cos(a * 3.5)) ** .55
        d = q.x * (.86 + .16 * ridge)
        v = Vector((math.cos(a) * d, q.y, math.sin(a) * d))
        pts.append(v)
        cols.append(mix(mix("#2f78b4", "#a8dcf4", ridge ** 1.6), "#ffffff", max(0, min(1, .10 + ridge * (.35 + 1.1 * noise.noise(v * 95)) * ease(q.y / .07)))))
mesh(ff, pts, [((j + 1) * 28 + k, (j + 1) * 28 + (k + 1) % 28, j * 28 + (k + 1) % 28, j * 28 + k) for j in range(len(frosty) - 1) for k in range(28)] + [tuple(range(28))], "rime", cols=cols)
for k in range(5):  # what is left of its flower, gone stiff
    blade(ff, .030, .0095, [(0, 40), (.5, 88), (1, 62)], lambda s, v: mix("#4f8fae", "#f4feff", v), lambda s, v: mix("#3a6f92", "#cfeefa", v), "rime", m=place((0, .0945, 0), (0, 72 * k + 11, 0)) @ place((0, 0, .003)), nu=4, nv=4, cup=1.4, rr=.012, thick=.05, claw=.25)
ff.tube([(0, .090, 0), (.001, .104, .001), (.004, .115, .002)], [.0048, .0034, .0042], "rime", seg=7, _smooth=True, colour="#5f8fa4")
cold = random.Random(5)
for k in range(11):
    a, t = k % 7 / 3.5 * math.pi + cold.uniform(-.09, .09), (.34, .66)[k // 7] + cold.uniform(-.10, .10)
    out = Vector((math.cos(a), t * 1.5, math.sin(a))).normalized()
    d, y = min(((q.x, q.y) for q in frosty), key=lambda e: abs(e[1] - .049 - t * .055))
    foot = Vector((math.cos(a) * d * 1.0, y, math.sin(a) * d * 1.0))
    across = out.cross(Vector((0, 1, 0))).normalized()
    for lean, long in ((0, cold.uniform(.020, .031)), (-.55, cold.uniform(.010, .017)), (.6, cold.uniform(.009, .016))):
        way = (out + across * lean + Vector((0, cold.uniform(-.1, .25), 0))).normalized()
        ff.tube([foot - way * .003, foot + way * long * .42, foot + way * long], [.0015, .0024, .0002], "rime", seg=4, caps=False, _smooth=True, colour=lambda c, o=foot, long=long: mix("#8fcdea", "#ffffff", ease((c - o).length / long * 1.2)))

# And this is the other sort.
q = clearing(1.62, 4.75)
bed(q, "#4a1c3a", "#e0743a")
ef = r.part("ember_fruit", (q[0], q[1] + .012, q[2]), grab=dict(name="Ember fruit", mass=.2, tags_out=["Fire", "Hot"], tip=[0, .135, 0], radius=.05, sounds=["rustle_0"], volume=.4, home_after=90))
EMBER = [(.004, .008), (.020, .007), (.036, .018), (.0445, .036), (.0455, .056), (.038, .076), (.025, .091), (.012, .097), (.001, .094)]
line_ = spline([(d, y, 0) for d, y in EMBER], 0, 2)[0]
# Hot where its skin is thin, and nearly black where that has gone to crust.
def crust(c):
    n = noise.noise(c * 52) + .55 * noise.noise(c * 118)
    return mix(mix("#2a0a06", "#ffffff", ease(.50 + 1.5 * n)), "#fff0d8", .25 * ease((c.y - .06) / .04))
ef.lathe([(q.x * .90, q.y) for q in line_], (0, 0, 0), "ember", 18, caps=False, colour=crust)
# The lantern it grew in: a husk that split into six when it was ripe, all of one foot, their ends singed and curled away from it.
ef.lathe([(.0045, -.010), (.0050, -.004), (.013, .000), (.024, .0045), (.022, .009), (.010, .011)], (0, 0, 0), "husk", 12, caps=False, colour=lambda c: mix("#3a2018", "#7a4a34", ease((c.y + .008) / .014)))
for k in range(6):
    long = .162 + .006 * math.sin(k * 2.2)
    inside = lambda s, v: mix(mix("#8a3414", "#c8682a", ease(1 - abs(s) * 1.1)), "#1a0c10", ease((v - .62) / .3))
    outside = lambda s, v: mix(mix("#2c1622", "#74404a", .85 * ease(1 - abs(s) * 2.6) + .25 * ease(abs(s) * 2 - 1.1)), "#120a0e", ease((v - .70) / .25))
    blade(ef, long, .0150, [(0, 84), (.30, 12), (.62, -36), (.82, -14), (1, 74)], inside, outside, "husk", m=place((0, .0035, 0), (0, 60 * k + 7 * math.sin(k * 1.7), 0)) @ place((0, 0, .012)), nu=4, nv=10, cup=1.0, rr=.018, ruffle=.006, thick=.022, claw=.30)
# And the tongue that it puts out: three, wound round one another.
for k, (tall, wide_) in enumerate(((1.0, 1.0), (.74, .72), (.58, .62))):
    a = k * 2.2
    p_ = [(math.cos(a + h_ * 34) * r_ * (k > 0) + .0035 * math.sin(h_ * 70) * tall, .088 + h_ * tall, math.sin(a + h_ * 34) * r_ * (k > 0)) for h_, r_ in ((0, .006), (.014, .008), (.030, .007), (.048, .005), (.068, .003), (.086, .001))]
    ef.tube(p_, [q * wide_ for q in (.0065, .0105, .0098, .0068, .0033, .0004)], "wick", seg=8, caps=False, _smooth=True, colour=lambda c, tall=tall: mix("#c8481c", "#fff4d0", ease((c.y - .088) / (.070 * tall))))

# Last year's fronds, and as dry as that sounds. Something had been waiting underneath.
q = clearing(2.8, 4.8, .2)
heap(q[0], q[2], .36, .060)
q = Vector((q[0], level(q[0], q[2]), q[2]))
for _ in range(11):  # as many as the frost once took, or these would fall another way and lie in one another
    fate.random()
tinder = r.part("dry_fronds", q, burn=dict(takes=9, burnt="dry_fronds_ash", flame=1.5), touch=dict(sounds=["rustle_0"], volume=.4), loose=True)
for k in range(17):
    a, L, hang = k * 2.4 + fate.uniform(-.2, .2), fate.uniform(.55, .95), fate.uniform(.35, .85)
    down = k > 10  # the oldest have lain down round the foot of it
    if down:
        L, hang = L * .62, 1.0
    pts, cols, sw = [], [], []
    for j in range(12):
        v = j / 11
        w = .050 * L ** .5 * (.80 + .34 * noise.noise(Vector((v * 9, k * 3.1, 0)))) * math.sin(math.pi * (.13 + .87 * v ** .9)) ** .7
        curl = .9 * math.sin(v * 5 + a)
        c = Vector((math.cos(a) * (.03 + L * hang * v ** 1.7), L * math.sin(v * 2.35) * .92 - .02 if not down else .035 + .075 * math.sin(v * 2.7) + .02 * math.sin(v * 9 + k) - .060 * v, math.sin(a) * (.03 + L * hang * v ** 1.7)))
        for s in (-1, 0, 1):
            pts.append(c + Vector((math.sin(a) * s * w + math.cos(a) * curl * w * s * .6, abs(s) * w * (.7 - 1.1 * v) - .03 * (1 - v), -math.cos(a) * s * w + math.sin(a) * curl * w * s * .6)))
            cols.append(mix(mix(mix("#4a3428", "#c9a46a", v ** .7), "#efdcae", .38 * (s == 0) + .25 * (k % 3 == 0)), "#5a3f34", .75 * ease(noise.noise(Vector((v * 5, k * 2.3 + s * .4, 7))) * 2.4 - .1)))
            sw.append(v)
    mesh(tinder, pts, [(j * 3 + s, j * 3 + s + 1, j * 3 + s + 4, j * 3 + s + 3) for j in range(11) for s in (0, 1)], "husk", cols=cols, sways=sw)
f.ash(r, tuple(q), .24, 9, name="dry_fronds_ash", ground=lambda x, z: level(x, z) + .004, wood=False)
sprout = r.parts[-1]
for k in range(2):
    m = place((.02, .04, .01), (0, 180 * k + 30, 0)) @ place((0, 0, .008))
    blade(sprout, .13 - .02 * k, .026, [(0, 8), (.6, 40), (1, 95)], lambda s, v: mix("#2f9a70", "#c8ffd0", v), lambda s, v: mix("#2f7a64", "#8fe8c0", v), "leaf_alien", m=m, nu=4, nv=3, cup=2, rr=.02, thick=.02)

# A leaf that fills when it rains. It is as much use as a bucket, for somebody small.
q = clearing(2.2, 7.9)
lc = r.part("leaf_cup", (q[0], q[1] - .004, q[2]), (0, 200, 0), grab=dict(name="Leaf cup", mass=.3, pour=dict(lip=[0, .150, .068], tags=["Water", "Wet"]), sounds=["rustle_0", "drip_1"], volume=.4, home_after=60))
# One leaf, wound once round and a bit over itself, so that it has an edge that runs up its side; and its lip is rolled out to pour from.
CUP = [(.003, .0015), (.020, .000), (.038, .008), (.052, .028), (.0580, .054), (.0560, .082), (.0495, .108), (.0478, .126), (.0535, .142), (.0630, .1515), (.0685, .1550), (.0700, .1525)]
cup_ = [CUP[0], *[(q.x, q.y) for q in spline([(d, y, 0) for d, y in CUP], 0, 2)[0][3:-1:2]][:4], *CUP[6:9], (.0585, .1475), *CUP[9:]]
# It stands in what it grew on, in the sand.
bed(q, "#246e62", "#8fd8c0", 5, .115, cup=[(.0592, .0230), (.0540, .0150), (.0455, .0060), (.0300, -.0030), (0, -.0070)], crown="#4a4a80")
pts, cols, uvs, faces, around_ = [], [], [], [], 30
wound = 2 * math.pi + .85
rosy = lambda s, y: mix(mix("#246e62", "#4fae90", .5 + .5 * math.sin(s * 40)), "#e6a0d8", ease((y - .070 + .020 * math.sin(s * 19)) / .070))
n = 2 * (around_ + 1)
for j, (d, y) in enumerate(cup_):
    for k in range(n):
        inner_ = k > around_
        s = (n - 1 - k if inner_ else k) / around_  # out along one side of it and back along the other
        a = 2.3 + s * wound - (y - .06) * 3.4
        lies = .0068 * s * min(1, d / .012)  # it lies on what it began with
        rib = .0009 * math.cos(s * wound * 5.5) * min(1, d / .04) * (1 - ease((y - .125) / .02))
        flesh = (.0046 + .0016 * math.exp(-((s - .5) / .035) ** 2)) * min(1, .2 + (d - .003) / .016) if inner_ else 0
        turned_ = ease((y - .140) / .012)  # at the lip its thickness is up and down
        q = d + lies + rib - flesh * (1 - turned_)
        pts.append(Vector((math.cos(a) * q, y - .0064 * s * turned_ + flesh * (.9 * turned_ + .6 * ease((.03 - y) / .03)), math.sin(a) * q)))
        uvs.append((.012 + .976 * s, .052 + .92 * j / (len(cup_) - 1)) if inner_ else (s, .04 + .92 * j / (len(cup_) - 1)))   # not the same, or its edges have no skin of their own
        cols.append(mix(rosy(s, y), "#0f3a3a", .45 * ease((.13 - y) / .05)) if inner_ else mix(rosy(s, y), "#ffe0f4", .5 * ease((abs(s - .5) - .47) / .03)))
for j in range(len(cup_) - 1):
    faces += [((j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k) for k in range(n)]
last = (len(cup_) - 1) * n
faces += [(last + n - 1 - k, last + n - 2 - k, last + k + 1, last + k) for k in range(around_)]
faces += [(k, k + 1, n - 2 - k, n - 1 - k) for k in range(around_)]        # and shut below, so that nobody looks between its two sides
mesh(lc, pts, faces, "leaf_alien", uvs, cols)
lc.lathe([(0, .0048), (.0052, .004), (.0040, -.004), (0, -.005)][::-1], (0, 0, 0), "stalk", 14, caps=False, colour="#54407e")
lc.lathe([(.0462, 0), (.030, -.0004), (0, 0)], (0, .112, 0), "water_clear", 20, caps=False)
# Its lid, on a stalk that comes up the back.
lc.tube([(0, .060, -.0635), (0, .100, -.0600), (0, .132, -.0620), (0, .156, -.0715)], [.0012, .0034, .0040, .0032], "stalk", seg=7, caps=False, _smooth=True, colour="#3f8a78")
blade(lc, .140, .046, [(0, -34), (.22, 14), (.6, 58), (1, 86)], lambda s, v: mix("#2f8a78", "#e6a0d8", v), lambda s, v: mix("#1f6a62", "#8fe8c0", v), "leaf_alien", m=place((0, .154, -.0705)), nu=6, nv=10, cup=1.8, rr=.06, ruffle=.012, thick=.022, claw=.09)

# A seed in its own glass, on a stalk. Whoever wants the seed has to break something.
q = clearing(1.48, 3.25, .05)
high = .92
heap(q[0], q[2], .24, .05)
stalk_ = r.part("glass_stalk", q)
limb(stalk_, [(.05, -.08, .03), (.02, .25, -.03), (-.03, .60, .01), (0, high, 0)], [.046, .023, .017, .024], "stalk", seg=9, steps=5, ribs=3, deep=.12, twist=.6, colour=lambda u, a: mix("#54407e", "#46a88c", ease(u * 1.6)))
for k in range(5):
    m = place((0, high - .016, 0), (0, 72 * k, 0)) @ place((0, 0, .014))
    blade(stalk_, .10, .030, [(0, 72), (.5, 60), (1, 92)], lambda s, v: mix("#3f9a80", "#b07ad0", v), lambda s, v: mix("#2f7a64", "#b07ad0", v), "stalk", m=m, nu=4, nv=3, cup=1.6, rr=.02, thick=.03)
stalk_.tube([(0, high, 0), (.003, high + .05, .002), (.004, high + .096, 0)], [.0065, .0038, .0046], "reed", seg=7, caps=False, _smooth=True, colour="#ffc9a0")
# A nut, ribbed, that has begun to come out of its shell, and the down that it means to fly with.
nut = spline([(d, y, 0) for d, y in ((.004, .086), (.017, .092), (.027, .110), (.0285, .130), (.021, .152), (.009, .167), (.0005, .171))], 0, 2)[0]
mesh(stalk_, [Vector((.004 + math.cos(k / 16 * 6.283) * q.x * (1 + .05 * (k % 2)), high + q.y, math.sin(k / 16 * 6.283) * q.x * (1 + .05 * (k % 2)))) for q in nut for k in range(16)],
     [((j + 1) * 16 + k, (j + 1) * 16 + (k + 1) % 16, j * 16 + (k + 1) % 16, j * 16 + k) for j in range(len(nut) - 1) for k in range(16)], "heart", cols=[mix(mix("#6a2a18", "#d8702c", k % 2), "#fff2c8", ease((q.y - .100) / .05)) for q in nut for k in range(16)])
for k in range(3):
    blade(stalk_, .068, .021, [(0, 74), (.30, 14), (.72, -18), (1, 30)], lambda s, v: mix("#c86a34", "#5a2c4a", v), lambda s, v: mix("#54407e", "#c08ad8", v), "stalk", m=place((.004, high + .087, 0), (0, 120 * k + 20, 0)) @ place((0, 0, .008)), nu=4, nv=7, cup=1.0, rr=.027, thick=.03, claw=.25)
for k in range(9):
    a, w = k * 2.4, .012 + .026 * (k / 9) ** .5
    stalk_.tube([(.004 + math.cos(a) * .003, high + .168, math.sin(a) * .003), (.004 + math.cos(a) * w * .6, high + .196, math.sin(a) * w * .6), (.004 + math.cos(a) * w * 1.25, high + .216 - .18 * w, math.sin(a) * w * 1.25)], [.0010, .0008, .0005], "reed", seg=3, caps=False, _smooth=True, colour="#ffe8d0")
EGG = [(max(0, q.x), q.y) for q in spline([(d, y, 0) for d, y in ((.030, .004), (.078, .030), (.112, .080), (.122, .140), (.108, .205), (.066, .262), (0, .288))], 0, 2)[0]]
egg = (q[0], q[1] + high, q[2])


def glassy(p, line=EGG, seg=20):
    p.lathe(line, (0, 0, 0), "bubble", seg, caps=False)
    p.lathe([(max(0, d - .003), y) for d, y in line][::-1], (0, 0, 0), "bubble", seg, caps=False)


glassy(r.part("glass_seed", egg, loose=True, shatter=dict(of="glass", cracked="glass_seed_cracked", broken="glass_seed_broken", mends=600, count=34, open=True)))
ec, eb = r.part("glass_seed_cracked", egg, loose=True), r.part("glass_seed_broken", egg, loose=True)
ec.lathe(EGG, (0, 0, 0), "bubble", 20, caps=False)
hit = Vector((-.35, .25, -.90)).normalized()
side_ = hit.cross(Vector((0, 1, 0))).normalized()
over_ = side_.cross(hit)


def on_egg(a, t):
    """A place on the glass: t round from where it was hit, in the direction a."""
    d = hit * math.cos(t) + (side_ * math.cos(a) + over_ * math.sin(a)) * math.sin(t)
    y = .144 + d.y * .143
    lo, hi = next((u, v) for u, v in zip(EGG, EGG[1:]) if v[1] >= y - 1e-6)
    wide = lo[0] + (hi[0] - lo[0]) * max(0, min(1, (y - lo[1]) / (hi[1] - lo[1])))
    flat_ = Vector((d.x, 0, d.z)).normalized() * (wide + .0008)
    return Vector((flat_.x, y, flat_.z))


rays = [(k * .785 + fate.uniform(-.25, .25), fate.uniform(1.1, 1.9)) for k in range(8)]
for k, (a, far) in enumerate(rays):
    ec.tube([on_egg(a + w, far * t) for t, w in ((.06, 0), (.3, fate.uniform(-.1, .1)), (.62, fate.uniform(-.14, .14)), (1, fate.uniform(-.1, .1)))], [.0026, .0022, .0017, .0008], "crack", seg=3, caps=False)
    b = rays[(k + 1) % 8][0] + (6.283 if k == 7 else 0)
    ec.tube([on_egg(a, .09), on_egg(b, .09)], .0022, "crack", seg=3, caps=False)
    if k % 4 != 3:
        ec.tube([on_egg(a, .42), on_egg((a + b) / 2, .40), on_egg(b, .43)], .0015, "crack", seg=3, caps=False)
# Broken, the bottom of it stays on the stalk with the seed standing in it.
teeth = 14
rim = [(2 * math.pi * k / teeth, (.075 if k % 2 else .125) + fate.uniform(-.02, .045)) for k in range(teeth)]


def low_egg(a, y, less=0.0):
    lo, hi = next((u, v) for u, v in zip(EGG, EGG[1:]) if v[1] >= y)
    d = lo[0] + (hi[0] - lo[0]) * (y - lo[1]) / (hi[1] - lo[1]) - less
    return Vector((math.cos(a) * d, y, math.sin(a) * d))


for (a, ya), (b, yb) in zip(rim, rim[1:] + [(2 * math.pi, rim[0][1])]):
    for less in (0, .003):
        quads = [[low_egg(a, .005, less), low_egg(a, .030, less), low_egg(b, .030, less), low_egg(b, .005, less)], [low_egg(a, .030, less), low_egg(a, ya, less), low_egg(b, yb, less), low_egg(b, .030, less)]]
        for c in quads:
            eb.mesh([tuple(v) for v in (c if not less else c[::-1])], [range(4)], "bubble", closed=False)
    eb.tube([low_egg(a, ya, .0015), low_egg(b, yb, .0015)], .0018, "crack", seg=3, caps=False)
strewn(eb, [(x, level(q[0] + x, q[2] + z) - egg[1] + .006, z) for x, z in ((fate.gauss(0, .20), fate.gauss(0, .20)) for _ in range(9))], .035, "bubble")

# On the landing: a cutting. It took.
p = r.part("porch_pot", (-1.40, 0, -.50), porch=True, solid=True, touch=dict(sounds=["stone_0", "stone_1"], volume=.4))
flora.pot(p, (0, 0, 0), .20, .30, "basalt")
for k in range(9):
    a = k * 2.4
    p.ball(.018 + .006 * (k % 3), (math.cos(a) * (.05 + .013 * k), .272, math.sin(a) * (.05 + .013 * k)), "bead", (1, .7, 1), 8)
g = r.part("porch_bud", (-1.40, .27, -.50), porch=True, swing=dict(stands=True, stiffness=10, damping=1.0, push=11, limit=14, sounds=["glow_2", "glow_4"], volume=.4))
for k, (lean, tall, z, kind) in enumerate(((.16, .60, .02, "coral"), (-.14, .45, -.05, "blue"), (.03, .32, .10, "violet"))):
    top = Vector((lean, tall, z))
    limb(g, [(lean * .15, -.02, z * .5), (lean * .3, tall * .55, z), top], [.015, .011, .010], "stalk", seg=10, steps=6, ribs=5, deep=.08, twist=1, colour=lambda u, a: mix("#54407e", "#46a88c", ease(u * 2)))
    m0 = Matrix.Translation(top) @ place((0, 0, 0), (8, 90 if lean > 0 else -90, 0))
    g.lathe([(.010, -.02), (.024, -.004), (.026, .008), (0, .012)], tuple(top), "stalk", 14, euler(m0), colour="#3f9a80", caps=False)
    inner, outer = tints(kind, k)
    for j in range(6):
        m = m0 @ place((0, 0, 0), (0, 60 * j, 0)) @ place((0, .002, .020), (22 + 9 * k, 0, 0))
        blade(g, .17, .050, [(0, 28), (.82, -46), (1, 10)], inner, outer, "petal_" + kind, "petal_edge", m=m, nu=6, nv=5, cup=1.3, rr=.022, tuck=.16, thick=.02)
    for j in range(5):
        green = lambda s, v: mix("#3f9a80", "#b07ad0", v)
        blade(g, .055, .014, [(0, 60), (.5, 105), (1, 60)], green, green, "stalk", m=m0 @ place((0, 0, 0), (0, 72 * j + 20, 0)) @ place((0, -.002, .019)), nu=4, nv=4, thick=.04, claw=.2, cup=1.6, rr=.02)
        q = m0 @ Vector((math.cos(j * 1.257) * .017, .085 + .012 * (j % 2), math.sin(j * 1.257) * .017))
        g.tube([m0 @ Vector((math.cos(j * 1.257) * .006, .005, math.sin(j * 1.257) * .006)), q], .0015, "reed", seg=5, caps=False, colour="#ffc9a0")
        g.ball(.0065, tuple(q), "heart", (1, 1.4, 1), 8)
    leafy = lambda s, v: mix("#1f7a6a", "#8fe8c0", v * .7)
    blade(g, .15, .026, [(0, 15), (.5, 55), (1, 125)], leafy, leafy, "leaf_alien", m=Matrix.Translation((lean * .17, .0, z * .55)) @ place((0, 0, 0), (0, 120 * k + 40, 0)), nu=6, nv=8, cup=2, rr=.03, thick=.02)
r.light((-1.4, .95, -.9), "#8fd8ff", .6, 2.4, bulb=.12, porch=True)
# -- what is small ------------------------------------------------------------------------------------------------

lay(ground)
under = BVHTree.FromBMesh(ground.bm)
def floor(x, z):
    """Where the ground is, as it was cut: between its corners that is not quite what level says."""
    hit = under.ray_cast((x, 4, z), (0, -1, 0))[0]
    return hit.y if hit else level(x, z)
near = random.Random(41)  # its own luck, so that what was there before stays where it was
BARE = lambda x, z: shore(x, z) < -.2 and not (abs(x) < 1.0 and -1 < z < 2.6)
# What the tide rolled about: more of it against things that stopped it.
pb = r.part("pebbles", lm=0, smooth_angle=80)
STOPS = [(x, z, .62) for x, z, _ in STONES] + [(px, pz, pr * 1.22) for px, pz, pr, _ in POOLS] + [(bx, bz, 1.9), (0, -.4, 1.9)]
laid = []
while len(laid) < 125:
    if near.random() < .86:
        x, z, q = near.choice(STOPS)
        a, d = near.choice((.4, 1.3, 2.9, 4.4, 5.3)) + near.gauss(0, .30), q + abs(near.gauss(0, .16))
        x, z = x + math.cos(a) * d, z + math.sin(a) * d
    else:
        a, d = near.uniform(0, 6.283), 8 * near.random() ** .5
        x, z = math.cos(a) * d, 6.8 + math.sin(a) * d
    big = .011 + .060 * near.random() ** 3.2
    if not BARE(x, z) or any(math.hypot(x - a, z - b) < big + c for a, b, c in laid) or any(math.hypot(x - a, z - b) < c * 1.0 for a, b, c, _ in POOLS) or any(math.hypot(x - a, z - b) < .5 for a, b, _ in STONES):
        continue
    laid.append((x, z, big))
    tone = mix(near.choice(("#8a86a6", "#5f8a8c", "#8a6480", "#4a4668", "#a89a88", "#38384e", "#b8b4c8")), "#3c3a56", near.uniform(.1, .7))
    seg = 6 if big < .03 else 9
    pb.lathe([(big * .96, -big * .30), (big, big * .12), (big * .72, big * .46), (0, big * .60)], (x, floor(x, z), z), "pebble", seg, (near.uniform(-9, 9), near.uniform(0, 360), near.uniform(-9, 9)),
             scale=(1, 1, near.uniform(.6, .95)), caps=False, colour=lambda c, y=floor(x, z), b=big, tone=tone: mix(mix(tone, "#1c1a30", .7), tone, ease((c.y - y) / b * 2.6)))
# Some of it ends up at the bottom of the pools, and the sea has had longer at that.
sunk = random.Random(43)
for px, pz, pr, _ in POOLS:
    lie = sunk.uniform(0, 6.283)
    for k in range(10):
        a, d, big = lie + sunk.gauss(0, .75), pr * sunk.uniform(.22, .80), .012 + .050 * sunk.random() ** 2.6
        x, z = px + math.cos(a) * d, pz + math.sin(a) * d
        tone = mix(sunk.choice(("#8a86a6", "#4f8a80", "#9a5a7a", "#4a4668", "#c8bcae")), "#2f4a58", sunk.uniform(0, .5))
        pb.lathe([(big * .9, -big * .30), (big, big * .10), (big * .74, big * .42), (0, big * .55)], (x, floor(x, z), z), "pebble", 6 if big < .03 else 9, (sunk.uniform(-9, 9), sunk.uniform(0, 360), sunk.uniform(-9, 9)),
                 scale=(1, 1, sunk.uniform(.6, .95)), caps=False, colour=lambda c, y=floor(x, z), b=big, tone=tone: mix(mix(tone, "#1c1a30", .7), tone, ease((c.y - y) / b * 2.6)))
# Small ones of the big shell that people come in by.
for x, z, size, turn in ((-1.28, 5.62, .085, 40), (1.22, 2.95, .070, 200), (2.62, 5.35, .10, 110), (-2.2, 7.35, .075, 300), (.95, 6.55, .06, 20), (-3.2, 3.42, .09, 160)):
    x, z = next((u, v) for u, v in ((x + math.cos(i * 2.4) * .03 * i ** .5, z + math.sin(i * 2.4) * .03 * i ** .5) for i in range(200)) if all(math.hypot(u - a, v - b) > c + size * .95 for a, b, c in laid))
    y, pts, cols, uvs, seg, rows = floor(x, z) - size * .05, [], [], [], 10, 25
    spin = place((x, y + size * .33, z), (0, turn, 0)) @ place((0, 0, 0), (74, 0, 12))
    for i in range(rows + 1):
        t = i / rows * 3.3 * 6.283
        k = math.exp(-.125 * t)
        for n in range(seg):
            a = n / seg * 6.283
            q = size * k * .46 * (1 + .10 * math.cos(t * 5) * (i > 0))
            d = size * k * .50 + math.cos(a) * q
            pts.append(spin @ Vector((math.cos(t) * d, size * (1.22 * (1 - k)) + math.sin(a) * q * 1.12, math.sin(t) * d)))
            uvs.append((n / seg, .03 + .9 * i / rows))
            cols.append(mix("#ffffff", "#c8a8e8", i / rows))
    mesh(pb, pts, [(i * seg + n, i * seg + (n + 1) % seg, (i + 1) * seg + (n + 1) % seg, (i + 1) * seg + n) for i in range(rows) for n in range(seg)], "whorl", uvs, cols, around=1)
    # The lip, rolled out, and in past it as far as anybody looks.
    mouth = sum(pts[:seg], Vector()) / seg
    into = (pts[seg * 2] - pts[0] + pts[seg * 2 + seg // 2] - pts[seg // 2]) * .5
    lips = [[mouth + (q - mouth) * k + into * way for q in pts[:seg]] for k, way in ((1, 0), (1.13, -.10), (1.12, -.24), (.90, .04), (.62, .35))]
    lips = [q for ring in lips for q in ring] + [mouth + into * .5]
    mesh(pb, lips, [(m * seg + n, m * seg + (n + 1) % seg, (m + 1) * seg + (n + 1) % seg, (m + 1) * seg + n)[::-1] for m in range(4) for n in range(seg)] + [(4 * seg + n, 4 * seg + (n + 1) % seg, 5 * seg)[::-1] for n in range(seg)], "nacre",
         [(0, 0)] * len(lips), [rgb(c) for c in ("#f0dcea", "#fff0f4", "#ffe6f0", "#d890b8", "#6a3060") for _ in range(seg)] + [rgb("#43204a")])


def mould(p, x, z, arms, long, turn=0.0):
    """Slime mould out looking for something: one creature, all of it veins, that forks and joins and runs out thin where it is going."""
    pts, cols, faces = [], [], []

    def run(x, z, way, wide, steps, deep):
        rows, bend_ = [], 0
        for i in range(steps + 1):
            w = wide * (1 - .55 * i / steps) * min(1, .12 + (steps - i) * .45) * (1 + .20 * math.sin(i * 1.7 + x * 40))  # it pulses, and has stopped like that
            sx, sz = -math.sin(way) * w, math.cos(way) * w
            o = len(pts)
            pts.extend([(x - sx * 1.6, floor(x - sx * 1.6, z - sz * 1.6) - .003, z - sz * 1.6), (x, floor(x, z) + w * .75 + .0015, z), (x + sx * 1.6, floor(x + sx * 1.6, z + sz * 1.6) - .003, z + sz * 1.6)])
            f_ = (deep + i / steps) / 3
            low = mix("#5a4a20", "#a89440", f_)
            cols.extend([low, mix("#a07c2c", "#ecdc90", f_ + .12 * math.sin(i * 1.7)), low])
            rows.append(o)
            if i == steps:
                break
            bend_ = bend_ * .45 + slime.uniform(-.34, .34)
            way += bend_
            x, z = x + math.cos(way) * .031, z + math.sin(way) * .031
            if deep < 2 and i > 1 and slime.random() < .36:
                run(x, z, way + slime.choice((-1, 1)) * slime.uniform(.45, .95), w * .66, max(4, int((steps - i) * .75)), deep + 1)
        faces.extend((a + k, b + k, b + k + 1, a + k + 1)[::-1] for a, b in zip(rows, rows[1:]) for k in (0, 1))
    ways = [turn + (k / (arms - 1) - .5) * 2.7 + slime.uniform(-.2, .2) for k in range(arms)]
    for way in ways:
        run(x, z, way, .0078, long, 0)
    # What they all come from: a mat that runs out along each of them.
    n, o = 26, len(pts)
    pts.append((x, floor(x, z) + .008, z))
    cols.append(rgb("#8a6a28"))
    for ring_, up_, tone in ((.40, .009, "#b8963a"), (.80, .005, "#a07c2c"), (1.0, -.004, "#5a4a20")):
        for k in range(n):
            a = 2 * math.pi * k / n
            q = .026 * (1 + 1.1 * max(max(0, math.cos(a - way)) ** 14 for way in ways) + .22 * math.sin(a * 5 + x * 9)) * ring_
            u, v = x + math.cos(a) * q, z + math.sin(a) * q
            pts.append((u, floor(u, v) + up_ * (1 + .3 * math.sin(k * 2.3)), v))
            cols.append(rgb(tone))
    faces.extend((o, o + 1 + k, o + 1 + (k + 1) % n)[::-1] for k in range(n))
    faces.extend((o + 1 + m * n + k, o + 1 + (m + 1) * n + k, o + 1 + (m + 1) * n + (k + 1) % n, o + 1 + m * n + (k + 1) % n)[::-1] for m in (0, 1) for k in range(n))
    mesh(p, pts, faces, "mould", cols=cols)


slime = random.Random(44)
sl = r.part("mould", lm=0, smooth_angle=89)
for x, z, arms, long, turn in ((-1.22, 5.98, 5, 14, -.6), (1.42, 6.42, 4, 14, 2.2), (-1.52, 8.30, 4, 14, 2.8)):  # out from under the stones, and a root
    mould(sl, x, z, arms, long, turn)

# Where one column stands against a taller one it is damp, and these come up: fingers, all from one foot.
fg = r.part("fingers", lm=0, smooth_angle=80)
CROOKS.sort(key=lambda c: math.hypot(c[0], c[2] - 5))
stood = []
for x, y, z, _ in CROOKS:
    if len(stood) >= 12 or any(math.hypot(x - a, z - b) < 1.15 for a, b in stood) or shore(x, z) > .15 or z < .8:
        continue
    stood.append((x, z))
    low, high = near.choice((("#7a2a6a", "#ffb0c8"), ("#a03a2a", "#ffd890"), ("#2a5a8a", "#a8fff0")))
    size = near.uniform(.13, .24)
    for k in range(8):
        a, f_ = k * 2.4, (k / 8) ** .5
        lean, L = .10 + .55 * f_, size * (1.05 - .45 * f_) * near.uniform(.8, 1.15)
        at = lambda u, w=0.0: (x + math.cos(a + w) * (.045 * f_ + L * lean * u ** 1.6), y - .03 + (L + .03) * u, z + math.sin(a + w) * (.045 * f_ + L * lean * u ** 1.6))
        line_ = [at(0), at(.4, .2), at(.75, -.1), at(.95, .15), at(1.02, .15)], [size * .055, size * .062, size * .058, size * .048, size * .001]
        if len(stood) <= 1:                 # those that one can stand beside: round, and bent in a curve
            line_ = spline([Vector(q) for q in (at(0), at(.4, .2), at(.75, -.1), at(.94, .08), at(1.0, .10))], [size * q for q in (.055, .062, .058, .054, .034)], 2)
            line_ = [*line_[0], Vector(at(1.025, .10))], [*line_[1], size * .001]
        fg.tube(*line_, "flesh", seg=8 if len(stood) <= 1 else 5, caps=False, _smooth=True, colour=lambda c, y=y, L=L: mix(low, high, ease((c.y - y) / L * 1.25 - .15)))


def slug(p, at, turn, size, body, frill):
    """A sea slug that the tide left on a stone, wearing its gills on the outside. It is in no hurry."""
    m = Matrix.Translation(at) @ place((0, 0, 0), (0, turn, 0))
    spine = [(m @ Vector((size * .10 * math.sin(u * 5), size * h, size * (u - .5)))) for u, h in ((0, .03), (.16, .07), (.4, .11), (.66, .11), (.86, .09), (1, .07))]
    path, thick = spline(spine, [size * k for k in (.012, .055, .092, .095, .080, .035)], 2)
    p.tube(path, thick, "flesh", seg=8, _smooth=True, ends="round", colour=lambda c: mix(body, "#fff4ff", .35 * ease((c.y - at[1]) / size * 9 - .6)))
    for n in range(9):
        f_ = .14 + .62 * n / 8
        k = f_ * (len(path) - 1)
        i = int(k)
        q, w = path[i].lerp(path[i + 1], k - i), thick[i]
        for side in (-1, 1):
            for lift in (.35, 1.0):
                out = (m.to_3x3() @ Vector((side * math.cos(lift), math.sin(lift), -.45))).normalized()
                long = size * (.17 + .05 * math.sin(n * 2.1 + lift * 3))
                p.tube([q + out * w * .7, q + out * (w + long * .55), q + out * (w + long) + Vector((0, long * .18, 0))], [size * .017, size * .021, size * .004], "flesh", seg=5, caps=False, _smooth=True,
                       colour=lambda c, q=q, w=w, long=long: mix(body, frill, ease(((c - q).length - w) / long * 1.5)))
    # Two rings of feelers on the brow, to smell with, and two low down in front, to feel the way.
    turn_ = m.to_3x3()
    for side in (-1, 1):
        foot_ = m @ Vector((size * (side * .030 - .094), size * .13, size * .37))
        up_ = turn_ @ Vector((side * .28, 1, .30)).normalized()
        p.tube([foot_ + up_ * size * h for h in (-.02, .05, .09, .115, .14, .165, .19, .215)], [size * k for k in (.020, .015, .024, .017, .024, .016, .021, .008)], "flesh", seg=6, _smooth=True, ends="round",
               colour=lambda c, o=foot_: mix(body, frill, ease((c - o).length / size * 9 - .3)))
        low_ = m @ Vector((size * (side * .022 - .098), size * .055, size * .47))
        p.tube([low_, low_ + turn_ @ Vector((side * size * .06, size * .030, size * .055)), low_ + turn_ @ Vector((side * size * .14, size * .035, size * .070)), low_ + turn_ @ Vector((side * size * .20, size * .015, size * .055))],
               [size * .020, size * .017, size * .013, size * .006], "flesh", seg=6, ends="round", _smooth=True, colour=lambda c, o=low_: mix(body, frill, ease((c - o).length / size * 6)))


sg = r.part("slugs", lm=0, smooth_angle=85)
slug(sg, (-1.98, level(-1.7, 6.3) + .305, 6.02), 150, .15, "#7a4ad8", "#ffb48a")
slug(sg, (2.12, level(1.9, 6.0) + .305, 5.72), 40, .11, "#e8f0ff", "#4fd0ff")

# What the columns hide from everybody of one another. Not before the kit has been over them: it would line the holes.
lined = r._line
r._line = lambda: (lined(), bmesh.ops.delete(rk.bm, geom=[q for q in rk.bm.faces if q[HIDDEN]], context="FACES"))
r.spot("bunny", (3.2, level(3.2, 4.4) + .02, 4.4), (0, -140, 0))
r.save()
