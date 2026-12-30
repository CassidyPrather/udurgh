"""Ceri's room: cosy, cloudy, yumekawa, tenkawa. The skylight has the Earth in it, because heaven is the moon."""
import bisect
import math
import pathlib
import random
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1] / "lib"), str(pathlib.Path(__file__).resolve().with_suffix(""))]
import bmesh
import bpy
import furniture as f
from kit import Room, mix, place, rgb, rotation
from make_textures import FACING  # its pictures are drawn there
from mathutils import Matrix, Vector, kdtree, noise
from mathutils.bvhtree import BVHTree
from shell import along, shell

r = Room("CerisMoon", seed=91)
rng = r.random
r.mat("sky_dream", shader="Sky", props={
    "_Top": "#2a2456*1.0", "_Middle": "#7a5fa8*1.0", "_Low": "#ffb0cf*1.15", "_Curve": 1.35, "_BakeBoost": .85,
    "_Stars": "#fff4e0*2.4", "_StarSize": 120, "_Clouds": "#ffc4dd*0.95@0.75", "_CloudScale": 1.5, "_CloudSpeed": .008})
# Cotton wool. What shade there is in its folds comes with the shape.
r.mat("cloud", "#fff5fa", tex="wool", tile=.62, gloss=.04, wrap=.9, relief=.30, glow="#ffcfe2", power=.07, twosided=True)
# Out there no lamp reaches them: they are lit by themselves, in the colours that are on them.
r.mat("cloud_far", "#050505", gloss=0, glow="#ffffff", power=.7)
r.mat("moonstone", "#f4e9f4", tex="skim", tile=2.4, gloss=.48, relief=.12)
r.mat("pink_wall", "#ffc9da", tex="washi", tile=1.7, gloss=.12, relief=.55)
# The same paper cut into clouds, with a little light coming through it: a glow takes the fibres and the colour along.
r.mat("washi", "#ffffff", tex="washi", tile=1.3, gloss=.10, wrap=.9, relief=.7, glow="#ffd9d2", power=.13, twosided=True)
# Cloth of any colour: the colour comes with the shape.
GAUZE = .26
r.mat("cotton", "#ffffff", tex="cotton", tile=GAUZE, gloss=.1, wrap=.9, relief=.6)
r.mat("plush", "#ffffff", tex="fur", tile=.20, gloss=.04, wrap=1, relief=.7)
r.mat("rug", "#ffffff", tex="pile", tile=.8, gloss=.04, wrap=1, relief=1.0)
r.mat("icing", "#ffffff", gloss=.45, wrap=.8)
r.mat("sponge", "#ffffff", tex="wool", tile=.09, gloss=.05, wrap=.7, relief=1.3)
r.mat("berry", "#ffffff", gloss=.78, wrap=.5, twosided=True)
r.mat("ceri_pink", "#ff91af", tex="cotton", tile=GAUZE, gloss=.12, wrap=.9, relief=.4)
r.mat("cream", "#fff1d2", tex="cotton", tile=GAUZE, gloss=.08, wrap=.9, relief=.4)
r.mat("lilac", "#cdb8f2", gloss=.12, wrap=.9)
r.mat("gold", "#f3cf8a", metal=.9, gloss=.72)
# Leaf: beaten thin and rubbed down, so softer than the metal.
r.mat("gold_leaf", "#f7d694", metal=.75, gloss=.50, twosided=True)
r.mat("star_glow", "#8a7038", glow="#ffdc8c", power=.85)
# As bright at its edges as in the middle, the way that dust sends light back to where it came from.
r.mat("moon_glow", "#fff0cc", tex="craters", tile=1.1, gloss=.06, wrap=1, relief=1.0, glow="#ffdf9c", glowtex="craters_glow", power=.42)
r.mat("fairy", "#ffffff", glow="#ffc9e2", power=1.4)
r.mat("cloud_floor", "#ffe4f3", tex="carved", tile=2.3, gloss=.04, wrap=.6, relief=.7, trace=["#b04a86", "#4a3f8f"])
r.mat("earth", shader="Unlit/Texture", tex="globe_big_x")
r.mat("water_dream", shader="Water", colour="#ffc6e6", alpha=.55, props={"_Deep": "#8d74d8@0.9", "_WaveSize": 1.0, "_WaveHeight": .05, "_Glow": "#ffb3e0*0.4"})
r.mat("crystal", "#d9f4ff", gloss=.95, glow="#7ad3ff", power=.35)
r.mat("scent", shader="Glass", colour="#ff9ac0", alpha=.42, gloss=.95)
r.mat("pearl", "#f3e6ff", gloss=.85, wrap=.4)
r.mat("looking_glass", "#e8ecf6", metal=1, gloss=.97)
r.mat("ribbon", "#ff91af", gloss=.45, twosided=True, wrap=.7)
r.mat("dome_glass", shader="Glass", colour="#ffe6f6", alpha=.025, gloss=.96, props={"_Shine": .3})
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, t)))
mix_ = lambda a, b, t: a + (b - a) * t

def mesh(p, pts, faces, mat, uvs=None, cols=None, sways=None, slots=None, smooth=True, **kw):
    """Points and faces straight into a part. Going round a face by the right hand, its front is towards you.
    uvs, cols (linear light) and sways are one to a point; slots names another material for some faces."""
    b = bmesh.new()
    lay = b.loops.layers.uv.new("UVMap")
    vs = [b.verts.new(q) for q in pts]
    kept, had = [], set()
    for k, face in enumerate(faces):
        ring = [i for j, i in enumerate(face) if i != face[j - 1]]
        if len(set(ring)) < 3 or frozenset(ring) in had:  # taking points away leaves the odd face twice
            continue
        had.add(frozenset(ring))
        g = b.faces.new([vs[i] for i in ring])
        if uvs:
            for l, i in zip(g.loops, ring):
                l[lay].uv = uvs[i]
        kept.append((k, ring))
    if cols is not None or sways is not None:
        kw.setdefault("colour", (1, 1, 1))
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
    start = len(p.bm.faces)
    p._take(b, mat, Matrix(), uv="keep" if uvs else "box", smooth=smooth, **kw)
    p.bm.faces.ensure_lookup_table()
    for f, (k, ring) in zip(p.bm.faces[start:], kept):
        if slots and slots.get(k):
            f.material_index = p._slot(slots[k])
        if cols is not None or sways is not None:
            for l, i in zip(f.loops, ring):
                l[p.col] = (*(cols[i] if cols is not None else (1, 1, 1)), sways[i] if sways is not None else 0)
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


def limb(p, points, radii, mat, seg=10, steps=5, ribs=0, deep=.12, twist=0, colour=None, tip=True, sway=None):
    """A stem or a root: ribbed if you like, the ribs winding round it, and rounded off at the far end."""
    line, rad = spline(points, radii, steps)
    if tip:
        d = (line[-1] - line[-2]).normalized()
        last = rad[-1]
        for f, k in ((.55, .84), (.9, .45), (1.0, 0)):
            line.append(line[len(line) - 1] * 0 + Vector(points[-1]) + d * last * f)
            rad.append(last * k)
    pts, cols, sways, faces, up = [], [], [], [], Vector((.123, 1, .077)).normalized()
    n = len(line)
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
            if colour:
                cols.append(rgb(colour(i / (n - 1), a)))
            if sway:
                sways.append(sway(i / (n - 1)))
    for i in range(n - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    faces.append(tuple(range(seg))[::-1])
    if not tip:
        faces.append(tuple((n - 1) * seg + k for k in range(seg)))
    return mesh(p, pts, faces, mat, None, cols or None, sways or None)


# -- shapes this room is made of --------------------------------------------------------------------------------

def skin(balls, fine, tris, soften=4, floor=None, hide=None, press=None):
    """One soft surface over a lot of balls: (x, y, z, r) or (x, y, z, r, (sx, sy, sz), (turns)). Nothing is left inside.
    Also which way it faced at any place, and how far in a fold that is, before most of its points were taken away.
    hide(point): what is never seen, and gets no triangles. press(point): where that is once something has been leant on it."""
    b = bmesh.new()
    for x, y, z, q, *more in balls:
        one = bmesh.new()
        bmesh.ops.create_icosphere(one, subdivisions=3 if q > fine * 3.5 else 2, radius=q)
        one.transform(place((x, y, z), more[1] if len(more) > 1 else (0, 0, 0), more[0] if more else 1))
        me = bpy.data.meshes.new("one")
        one.to_mesh(me)
        one.free()
        b.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("skin")
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new("skin", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("a", "REMESH")
    m.mode, m.voxel_size = "VOXEL", fine
    m = ob.modifiers.new("b", "SMOOTH")
    m.factor, m.iterations = .5, soften
    whole = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    if press:
        for v in whole.vertices:
            v.co = press(v.co.copy())
        whole.update()
    facing = [v.normal.copy() for v in whole.vertices]
    near = kdtree.KDTree(len(facing))
    for v in whole.vertices:
        near.insert(v.co, v.index)
    near.balance()
    light = lambda q: sum((facing[i] / (d + fine * .2) for _, i, d in near.find_n(q, 6)), Vector()).normalized()
    tree = BVHTree.FromPolygons([v.co.copy() for v in whole.vertices], [tuple(q.vertices) for q in whole.polygons])
    rays = [(math.sqrt(1 - h * h), h, k * 2.39996) for k in range(22) for h in (.97 - .85 * k / 21,)]

    def fold(q, reach):
        """0 out in the open, 1 at the bottom of a crease."""
        n = light(q)
        side = n.orthogonal().normalized()
        up, shut = n.cross(side), 0
        for wide, h, a in rays:
            far = tree.ray_cast(q + n * fine * .35, side * (wide * math.cos(a)) + up * (wide * math.sin(a)) + n * h, reach)[3]
            shut += (1 - far / reach) ** .7 if far is not None else 0
        return shut / len(rays)

    b = bmesh.new()
    b.from_mesh(whole)
    gone = lambda v: floor is not None and v.y < floor - fine * .4 or hide is not None and hide(v)
    lost = {v for v in b.verts if gone(v.co)}
    bmesh.ops.delete(b, geom=[g for g in b.faces if all(v in lost for v in g.verts)], context="FACES")
    # And no crumbs, where only the tip of a ball was left.
    seen = set()
    for f_ in list(b.faces):
        if f_ in seen:
            continue
        bit, more = [f_], [f_]
        seen.add(f_)
        while more:
            for e in more.pop().edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        bit.append(g)
                        more.append(g)
        if len(bit) < 60:
            for g in bit:
                b.faces.remove(g)
    b.to_mesh(whole)
    b.free()
    ob = bpy.data.objects.new("skin", whole)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("c", "DECIMATE")
    m.ratio = min(1, tris / max(1, sum(len(q.vertices) - 2 for q in whole.polygons)))
    m.use_collapse_triangulate = True
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    pts = [v.co.copy() for v in done.vertices]
    faces = [tuple(q.vertices) for q in done.polygons]
    bpy.data.objects.remove(ob)
    for old in (whole, done):
        bpy.data.meshes.remove(old)
    if floor is not None:
        for v in pts:
            v.y = max(v.y, floor)
        faces = [q for q in faces if any(pts[i].y > floor + 1e-5 for i in q)]
    return pts, faces, light, fold


def billows(balls, seed, least=.05, into=None, hide=None):
    """Cumulus grows by boiling: on every swelling smaller ones, and on those smaller ones again, but none underneath.
    into(way, middle): whether there is any room for one on that side of what has its middle there."""
    own, out, now, big = random.Random(seed), list(balls), list(balls), list(balls)
    while now:
        born = []
        for x, y, z, q, *more in now:
            small = q * .48
            if small < least:
                continue
            sx, sy, sz = more[0] if more else (1, 1, 1)
            turn = own.uniform(0, 6.28)
            for k in range(12):
                h = .95 - 1.30 * k / 11
                a, w = turn + k * 2.39996, math.sqrt(1 - h * h)
                way = Vector((w * math.cos(a), h, w * math.sin(a)))
                if own.random() < .12 or into is not None and not into(way, Vector((x, y, z))):
                    continue
                s, d = small * own.uniform(.70, 1.15), q * own.uniform(.80, .94)
                at = (x + way.x * d * sx, y + way.y * d * sy, z + way.z * d * sz)
                # None that would be swallowed by what is there.
                tip = Vector((at[0] + way.x * s, at[1] + way.y * s, at[2] + way.z * s))
                if not any((tip - Vector(b[:3])).length < b[3] + s * .12 for b in big if len(b) == 4) and not (hide and hide(tip)):
                    born.append((*at, s))
        big += born
        out += born
        now = born
    return out


def cloud(p, balls, tris, fine=.05, low="#ffc4dc", high="#ffffff", floor=None, mat="cloud", soften=1, fade=None, hide=None, reach=.18, deep=.85, press=None):
    """Cumulus: white where it catches the light, the colour of the room underneath, and deeper in its folds. low is a colour,
    or what gives one for a place."""
    pts, faces, light, fold = skin(balls, fine, tris, soften, floor, hide, press)
    y0, y1 = fade or (min(v.y for v in pts), max(v.y for v in pts))
    cols = []
    for v in pts:
        low_ = low(v) if callable(low) else low
        shade = mix(low_, "#9d78e0", .34)
        c = mix(low_, high, ease((v.y - y0) / (y1 - y0) * 1.1 + .22 + .22 * noise.noise(v * 2.3)))
        cols.append(mix(c, shade, min(1, ease(fold(v, reach) * 2.0 - .12) * deep)))
    return mesh(p, pts, faces, mat, cols=cols, normal=light, soft_to=180)


def heap(x, z, w, h, turn=0, deep=.8, y=0):
    """Balls for a heap of cloud w wide and h high, standing at a place: a big one, its shoulders, and small ones on top."""
    out = []
    c, s = math.cos(turn), math.sin(turn)
    def add(a, up, b, q):
        out.append((x + a * c + b * s, y + up, z - a * s + b * c, q))
    add(0, h * .50, 0, h * .50)
    for side in (-1, 1):
        k = rng.uniform(.62, .82)
        add(side * w * .26, h * .36 * k, rng.uniform(-.1, .1) * h, h * .46 * k)
        add(side * w * .42, h * .22 * k, rng.uniform(-.1, .1) * h, h * .30 * k)
        add(side * w * rng.uniform(.10, .20), h * rng.uniform(.66, .80), rng.uniform(0, .25) * h * deep, h * rng.uniform(.20, .28))
    add(rng.uniform(-.1, .1) * w, h * .42, h * .34 * deep, h * rng.uniform(.26, .34))
    add(rng.uniform(-.25, .25) * w, h * .20, h * .42 * deep, h * rng.uniform(.18, .26))
    return out


def sweep(p, plan, profile, mat, start=0, stop=None, **kw):
    """A moulding round a plan: profile is (into the room, height), drawn upwards. The corners are mitred."""
    n = len(plan)
    pts = []
    for i in range(n):
        a, b, c = plan[i - 1], plan[i], plan[(i + 1) % n]
        n1, n2 = ((-(q[1] - o[1]) / math.dist(o, q), (q[0] - o[0]) / math.dist(o, q)) for o, q in ((a, b), (b, c)))
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        pts += [(b[0] + (n1[0] + n2[0]) / k * out, y, b[1] + (n1[1] + n2[1]) / k * out) for out, y in profile]
    m = len(profile)
    return mesh(p, pts, [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1) for i in range(start, n if stop is None else stop) for j in range(m - 1)], mat, **kw)


def rings(p, rows, mat, m=None, closed=True, cols=None, ends=True, **kw):
    """Skin over a row of loops, each with as many points as the next, going round to the left as seen from where they lead."""
    m = m or Matrix()
    n = len(rows[0])
    pts = [m @ Vector(q) for row in rows for q in row]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rows) - 1) for k in range(n if closed else n - 1)]
    if ends:
        faces += [tuple(range(n))[::-1], tuple((len(rows) - 1) * n + k for k in range(n))]
    return mesh(p, pts, faces, mat, cols=cols, **kw)


def pleated(p, at, wide, tall, colour, pleats=14, button="gold", dish=.35, piping="#ffffff", per=4):
    """A round cushion made as they are: a boxed side between two corded seams, and a top gathered in pleats to a button."""
    x, y, z = at
    #        out   up  pleat  gathered this much where it is held
    line = [(.88, 0, 0), (.975, .035, .2), (1.0, .11, .15), (1.035, .30, 1), (1.045, .50, 1.1), (1.035, .70, 1), (1.0, .89, .15),
            (.955, .965, .7), (.84, 1.02, 1), (.66, 1.02, 1.1), (.44, .97, 1.2), (.24, 1 - dish * .55, 1.1), (.075, 1 - dish, .5)]
    pts, cols, n = [], [], pleats * per
    for j, (q, up, held) in enumerate(line):
        for k in range(n):
            a = 2 * math.pi * k / n
            deep = abs(math.sin(a * pleats / 2)) ** .6 - .6
            side = j < 7
            out = q + (.022 if side else .008) * deep * held
            pts.append((x + math.cos(a) * wide * out, y + tall * up + (0 if side else deep * held * wide * .050), z + math.sin(a) * wide * out))
            cols.append(mix(mix(colour, "#5a3a6a", .34), colour, ease(.62 + deep * 1.15 * held - (.30 if j in (2, 6) else 0) - (.35 if j > 10 else 0) + (.25 if j in (8, 9) else 0))))
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(line) - 1) for k in range(n)]
    faces += [tuple((len(line) - 1) * n + k for k in range(n))[::-1], tuple(range(n))]
    mesh(p, pts, faces, "cotton", cols=cols)
    cord = max(.0055, wide * .022)
    for up in (.11, .89):
        hoop(p, (x, y + tall * up, z), wide * 1.004 + cord * .35, cord, "cotton", 42, seg=4, colour=piping)
    p.ball(wide * .085, (x, y + tall * (1 - dish) + wide * .02, z), button, (1, .6, 1), 12)


def star(p, at, rot, rad, mat, fat=.30, colour=None, fine=False, plain=False, seam=None):
    """A stuffed star, one point up, facing +z: fat is half its thickness for its size. One that shines is deeper in colour towards
    its seam, or it would be a hole cut in the picture; plain: not that one. seam: what colour the cord is that is sewn into that,
    and then it is drawn in between its arms, as one is that has been stuffed tight."""
    m = place(at, rot)
    line, big = [], fine or rad > .066
    edge_, heart = (mix(colour, "#6a4a80", .22), colour) if colour else ("#ffd5a0", "#ffffff")
    shaded = colour or mat == "star_glow" and not plain
    for k in range(5):
        a = math.pi / 2 + k * 2 * math.pi / 5
        if big:
            # An arm: its sides belly out a little, and its end is round.
            line.append((a - math.pi / 5, .535))
            for u, v in ((-.235, .640), (-.135, .815), (-.098, .905), (-.052, .962), (0, .982), (.052, .962), (.098, .905), (.135, .815), (.235, .640)):
                line.append((a + math.atan2(u, v), math.hypot(u, v)))
        else:
            line += [(a - .62, .535), (a - .085, .945), (a, .995), (a + .085, .945)]
    n = len(line)
    ts = (1, .86, .60, .30) if seam else (1, .94, .80, .58, .30) if fine else (1, .88, .55)
    pts, cols, faces = [], [], []
    for side in (1, -1):
        base = len(pts)
        for t in (*ts, 0):
            for i, (a, q) in enumerate(line if t else line[:1]):
                h = rad * fat * (1 - t ** 2.2) ** .55 * (1 - .10 * (q > .9))
                if seam and t:
                    h *= 1 - .20 * (.5 - .5 * math.cos((a - math.pi / 2) * 5)) * math.sin(math.pi * min(1, t * 1.05)) ** .7
                k = ease(t * 1.05) ** 2         # rounder towards the middle, as what is stuffed is
                a, q = mix_(line[0][0] + math.tau * i / n, a, k), mix_(.68, q, k)
                pts.append(m @ Vector((math.cos(a) * q * rad * t, math.sin(a) * q * rad * t, side * h)))
                cols.append(mix(edge_, heart, ease(1.5 - t * 1.4)))
        for j in range(len(ts)):
            for k in range(n):
                o, i = base + j * n, base + (j + 1) * n
                q = (o + k, o + (k + 1) % n, i) if j == len(ts) - 1 else (o + k, o + (k + 1) % n, i + (k + 1) % n, i + k)
                faces.append(q if side > 0 else q[::-1])
    if seam:
        p.tube([m @ Vector((math.cos(a) * (q * rad + rad * .012), math.sin(a) * (q * rad + rad * .012), 0)) for a, q in line + line[:1]], rad * .030, mat, seg=3, _smooth=True, colour=seam)
    return mesh(p, pts, faces, mat, cols=cols if shaded else None, soft_to=180)


def hoop(p, at, wide, thick, mat, around=40, rot=(0, 0, 0), seg=6, lobes=0, **kw):
    """A ring lying flat. lobes: swelling and narrowing that many times on the way round."""
    m = place(at, rot)
    fat = lambda a: thick * (1 + .30 * (abs(math.sin(a * lobes / 2)) - .6) if lobes else 1)
    turns = [[(math.cos(a) * (wide + math.cos(b) * fat(a)), math.sin(b) * fat(a), math.sin(a) * (wide + math.cos(b) * fat(a))) for b in (2 * math.pi * k / seg for k in range(seg))] for a in (2 * math.pi * i / around for i in range(around))]
    pts = [m @ Vector(q) for row in turns for q in row]
    faces = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) % around * seg + (k + 1) % seg, (i + 1) % around * seg + k) for i in range(around) for k in range(seg)]
    return mesh(p, pts, faces, mat, **kw)


def pillow(p, m, w, h, fat, colour, frill="#fff3f6", lap=None, nu=18, nv=13):
    """In a case with a gathered frill round it: fullest a little below the middle, where the down has gone, with creases that run
    out to the corners. lap: how high what it stands on is, and there the frill is turned forward."""
    def seam(a, b):
        """In at the middle of each side, and round at the corners."""
        k = 1 - .13 * (a * b) ** 2
        return Vector((a * w / 2 * (1 - .03 * (1 - b * b)) * k, b * h / 2 * (1 - .04 * (1 - a * a)) * k, 0))
    for side, nu_, nv_ in ((1, nu, nv), (-1, 10, 7)):
        pts, cols, uvs, faces = [], [], [], []
        for j in range(nv_ + 1):
            for i in range(nu_ + 1):
                a, b = (math.sin((q - .5) * math.pi * .94) / math.sin(.5 * math.pi * .94) for q in (i / nu_, j / nv_))
                low = b + .16 * (1 - b * b)
                full = ((1 - a * a) * (1 - low * low)) ** .40
                far = abs(a * b)
                crease = .10 * math.sin(math.atan2(b * h, a * w) * 11 + side) * far ** .7 * full
                slack = .085 * noise.noise(Vector((a * 2.6, b * 2.0, w * 9 + side))) * full + .035 * math.sin(a * 9 + 2.2 * math.sin(b * 3)) * ease((.35 - b) * 1.6) * full
                q = seam(a, b)
                pts.append(m @ (q + Vector((0, 0, side * fat / 2 * (full + crease + slack)))))
                uvs.append((q.x / GAUZE, q.y / GAUZE))
                up_ = full * 1.05 + crease * 5 + slack * 3
                cols.append(mix(mix(mix(colour, "#6a4a80", .34), colour, ease(up_ * 1.35)), "#ffffff", .32 * ease((full - .45) * 1.7)))
        w_ = nu_ + 1
        for j in range(nv_):
            for i in range(nu_):
                q = (j * w_ + i, j * w_ + i + 1, (j + 1) * w_ + i + 1, (j + 1) * w_ + i)
                faces.append(q if side > 0 else q[::-1])
        mesh(p, pts, faces, "cotton", uvs, cols, soft_to=180)
    line = [seam(-1 + 2 * k / 38, -1) for k in range(38)] + [seam(1, -1 + 2 * k / 26) for k in range(26)] + [seam(1 - 2 * k / 38, 1) for k in range(38)] + [seam(-1, 1 - 2 * k / 26) for k in range(26)]
    n = len(line)
    p.tube([m @ (line[k % n] + Vector((0, 0, .003))) for k in range(0, n + 2, 2)], .0052, "cotton", seg=4, caps=False, colour=mix(colour, "#ffffff", .35))
    pts, cols, uvs = [], [], []
    for t in (0, .5, 1):
        for k in range(n + 1):
            along_ = sum((line[(k + d) % n] - line[(k - d) % n] for d in (1, 2, 3, 4)), Vector()).normalized()
            out, deep = Vector((along_.y, -along_.x, 0)), (0, 1, 0, -1)[k % 4] * (1 + .35 * math.sin(k * 1.7))
            q = m @ (line[k % n] + out * (.054 * t + .004 * deep * t) + along_ * .005 * t * math.sin(k * .9) + Vector((0, 0, deep * (.004 + .0125 * t))))
            if lap is not None and q.y < lap:
                q = Vector((q.x, lap + .10 * (q.y - lap) + .004 * (deep + 1.4), q.z + (lap - q.y) * .85))
            pts.append(q)
            uvs.append((k * .016 / GAUZE, t * .054 / GAUZE))
            cols.append(mix(mix(frill, "#a05a90", .42), frill, ease(.25 + .55 * t + .30 * deep)))
    n += 1
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + k + 1, j * n + k + 1) for j in (0, 1) for k in range(n - 1)]
    mesh(p, pts, faces, "cotton", uvs, cols, soft_to=180)      # the kit gives it a back where one can be seen


def leant_on(m, w, h, fat):
    """What a pillow does to the cloud behind it."""
    back = m.inverted()
    def press(v):
        q = back @ v
        d = math.hypot(max(0, abs(q.x) - w / 2 - .05), max(0, abs(q.y) - h / 2 - .05))
        full = (max(0, 1 - (2 * q.x / w) ** 2) * max(0, 1 - (2 * q.y / h) ** 2)) ** .40
        stop = -fat / 2 * full * .92 - .016 + 1.5 * d
        return m @ Vector((q.x, q.y, stop)) if stop < q.z < .55 else v
    return press


# Rabbits: one skin each, made once in each pose and stamped out in whatever colour. A metre and a third to the tips of the ears, facing +z.
SITTING = [(0, .34, -.05, 1, (.30, .33, .28)), (0, .20, -.10, 1, (.33, .20, .31)), (0, .47, .05, 1, (.205, .25, .19)), (0, .80, .10, 1, (.245, .215, .225)), (0, .735, .255, 1, (.115, .085, .085)),
           *[q for s in (-1, 1) for q in ((s * .235, .17, .04, 1, (.13, .17, .21)), (s * .20, .055, .24, 1, (.08, .055, .16)), (s * .095, .24, .215, 1, (.062, .22, .068), (8, 0, 0)), (s * .10, .045, .28, 1, (.062, .045, .085)),
                                          (s * .105, .755, .19, 1, (.115, .10, .11)))]]
EARS = {"up": [(s * .105, 1.10, .035, 1, (.078, .27, .042), (-7, 0, -s * 9)) for s in (-1, 1)],
        "one": [(-.105, 1.10, .035, 1, (.078, .27, .042), (-7, 0, 9)), (.115, 1.02, .035, 1, (.075, .17, .042), (-6, 0, -14)), (.215, 1.07, .075, 1, (.072, .15, .040), (24, 0, -112))],
        "lop": [(s * .235, .80, .03, 1, (.045, .23, .085), (-4, 0, s * 13)) for s in (-1, 1)] + [(s * .16, .96, .04, 1, (.09, .06, .06), (0, 0, -s * 30)) for s in (-1, 1)]}
LYING = [(0, .22, -.12, 1, (.25, .22, .37)), (0, .17, .14, 1, (.18, .16, .19)), (0, .22, -.30, 1, (.27, .21, .22)), (0, .24, .12, 1, (.20, .20, .19)), (0, .42, .30, 1, (.225, .195, .21)), (0, .365, .445, 1, (.105, .078, .078)),
         *[q for s in (-1, 1) for q in ((s * .10, .385, .385, 1, (.105, .092, .10)), (s * .19, .13, -.24, 1, (.12, .13, .20)), (s * .105, .075, .30, 1, (.062, .062, .17)), (s * .10, .575, .05, 1, (.072, .042, .25), (24, s * 10, 0)))]]
stamped = {}


def rabbit(p, at, yaw, s, colour, pose="up", tris=1000, bow=None, sewn=None, coat="plush"):
    small = tris < 900      # stands on a shelf
    m = place(at, (0, yaw, 0), s)
    lying = pose == "lying"
    head = Vector((0, .42, .30)) if lying else Vector((0, .80, .10))
    if (pose, tris) not in stamped:
        balls = LYING if lying else SITTING + EARS[pose]
        pts, faces, light, fold = skin(balls, .021, tris, 5, 0)
        stamped[pose, tris] = pts, faces, light, [noise.noise(v * 5) for v in pts], [fold(v, .22) for v in pts]
    pts, faces, light, spots, folds = stamped[pose, tris]
    if coat == "cloud":  # fluff, and not combed
        pts = [v + light(v) * (.020 * noise.noise(v * 11) + .012 * noise.noise(v * 23)) * (1 if (v - head - Vector((0, -.02, .16))).length > .17 else .1) for v in pts]
    belly = mix(colour, "#ffffff", .65)
    cols = []
    dark = mix(colour, "#7a4f96", .42)
    for v, n, shut in zip(pts, spots, folds):
        c = mix(colour, "#8a6aa0", .07 + .06 * n)
        c = mix(c, belly, ease((v.z - .16) * 6) * ease((.62 - v.y) * 5) if not lying else 0)
        muzzle = (v - head - Vector((0, -.06, .165))).length
        c = mix(c, "#ffffff", ease((.15 - muzzle) * 9) * .8)
        cheek = min((v - head - Vector((q * .165, -.055, .135))).length for q in (-1, 1))
        c = mix(c, "#ff8fb0", ease((.075 - cheek) * 20) * .75)
        cols.append(mix(c, dark, ease(shut * 1.6 - .12) * .8))
    p.smooth_angle, back = 80, m.inverted()
    mesh(p, [m @ v for v in pts], faces, coat, cols=cols, normal=lambda q: m.to_3x3() @ light(back @ q), soft_to=180)
    turn = lambda rot: (m.to_3x3().normalized().to_4x4() @ rotation(rot))
    def bit(c, size, mat, rot=(0, 0, 0), seg=10, **kw):
        seg = 8 if small else seg
        q = Matrix.Translation(m @ Vector(c)) @ turn(rot) @ Matrix.Diagonal((*(v * s for v in size), 1))
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(4, seg // 2 + 1), radius=1)
        b.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        p._take(b, mat, q, **kw)
    x, y, z = head
    for q in (-1, 1):
        bit((q * .125, y + .035, z + .178), (.030, .036, .020), "ink", (0, q * 32, 0), 12)
        if small:
            c = [m @ Vector((q * .125 + .010 + a, y + .050 + b, z + .1945 + d)) for a, b, d in ((.010, 0, 0), (0, .010, 0), (-.010, 0, 0), (0, -.010, 0), (0, 0, .0062))]
            mesh(p, c, fronts(c, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], m.to_3x3() @ Vector((0, 0, 1))), "white")
        else:
            bit((q * .125 + .010, y + .050, z + .1965), (.0085, .0085, .005), "white", seg=8)
    bit((0, y - .020, z + .237), (.023, .015, .014), "ceri_pink")
    low = z + .238
    for q in (-1, 1):
        p.tube([m @ Vector(v) for v in ((0, y - .032, low), (q * .012, y - .060, low + .003), (q * .036, y - .066, low - .004))], .0038 * s, "ink", seg=3 if small else 5, caps=False)
    if pose in ("up", "one"):
        for q in ((-1, 1) if pose == "up" else (-1,)):
            bit((q * .108, 1.105, .068), (.046, .205, .016), "ceri_pink", (-7, 0, -q * 9))
        if pose == "one":
            bit((.225, 1.055, .108), (.042, .11, .014), "ceri_pink", (24, 0, -112))
    if lying:
        for q in (-1, 1):
            bit((q * .103, .605, .058), (.040, .014, .18), "ceri_pink", (24, q * 10, 0))
    bit((0, .20, -.50) if lying else (0, .17, -.41), (.095, .095, .085), coat, colour="#ffffff")
    if sewn:
        # A toy, and somebody made it: a seam down the front and another over the back, toes drawn in with thread, and a label in the side.
        tree = BVHTree.FromPolygons(pts, faces)

        def thread(eye, to, wide):
            hit, n, _, _ = tree.ray_cast(Vector(eye), (Vector(to) - Vector(eye)).normalized())
            if hit is None:
                return None
            across = n.cross(Vector(wide)).cross(n).normalized() * Vector(wide).length
            p.tube([m @ (hit - across - n * .006), m @ (hit - across * .5 + n * .0025), m @ (hit + across * .5 + n * .0025), m @ (hit + across - n * .006)], .0042 * s, "cotton", seg=3, caps=False, colour=sewn)
            return hit, n

        def seam(casts):
            """Two pieces of plush sewn together: a line drawn into it that goes wherever the skin goes, and over that, from one side to
            the other, a stitch at a time. casts: from where, and towards what, the skin is looked for."""
            found, run, last = [], 0, 0
            for eye, to in casts:
                hit, n, _, _ = tree.ray_cast(Vector(eye), (Vector(to) - Vector(eye)).normalized())
                if hit is not None:
                    found.append((hit, n))
            p.tube([m @ (hit + n * .0005) for hit, n in found], .0060 * s, "cotton", seg=3, caps=False, _smooth=True, colour=mix(colour, "#6d4a86", .15))
            for (a, n), (b, _) in zip(found, found[1:]):
                run += (b - a).length
                if run - last > .042:
                    last = run
                    way = (b - a).normalized()
                    over = (n.cross(way) + way * .45).normalized() * .015
                    c = (a + b) / 2
                    p.tube([m @ (c - over - n * .004), m @ (c + n * .0085), m @ (c + over - n * .004)], .0046 * s, "cotton", seg=3, caps=False, _smooth=True, colour=sewn)
        # Down the front, over the head and all the way down its back, and round either haunch.
        seam([((0, .15 + .016 * k, 1), (0, .16 + .016 * k, 0)) for k in range(25)])
        over_ = []
        for k in range(46):
            a, c = math.radians(50 + 147 * k / 45), head.lerp(Vector((0, .42, -.02)), ease((k / 45 - .42) / .26))
            over_.append((c + Vector((0, math.sin(a), math.cos(a))), c))
        seam(over_)
        for q in (-1, 1):
            seam([((q, .20 + math.sin(a) * .165, .015 + math.cos(a) * .165), (0, .20 + math.sin(a) * .165, .015 + math.cos(a) * .165)) for a in (math.radians(8 + 158 * k / 17) for k in range(18))])
        for q in (-1, 1):
            for w in (-.022, 0, .022):
                thread((q * .10 + w, .10, 1), (q * .10 + w * .8, .055, .30), (0, .015, -.004))
        hit, n = thread((1, .16, -.10), (0, .16, -.12), (0, .02, 0))
        side = Vector((0, 0, 1))
        label = [hit + n * o + side * w + Vector((0, d, 0)) for o, d in ((-.01, 0), (.030, -.004), (.066, -.022)) for w in (-.026, .026)]
        for lift in (1, -1):
            c = [m @ (v + Vector((0, .0015 * lift, 0))) for v in label]
            mesh(p, c, fronts(c, [(0, 1, 3, 2), (2, 3, 5, 4)], m.to_3x3() @ Vector((.3, lift, 0))), "ribbon", cols=[mix("#fff4f8", "#ff9dbb", k_) for k_ in (0, 0, 0, 0, 1, 1)])
    if bow:
        # Tied at the neck.
        for q in (-1, 1):
            knot(p, m @ Matrix.Translation((0, .585, .262)), q, .15, .055, bow)
        bit((0, .585, .275), (.028, .034, .024), "cotton", colour=bow)
    return p


def knot(p, m, side, long, high, colour, mat="cotton"):
    """One loop of a bow, out along x and back behind, gathered where it is tied."""
    nu, nv = 14, 6
    pts, cols, faces = [], [], []
    for i in range(nu + 1):
        u = i / nu
        out = math.sin(math.pi * u) ** .8
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            fold = math.sin(v * 7) * (1 - out) * .22 + .10 * math.sin(v * 5 + 1) * out
            pts.append(m @ Vector((side * (long * out * (1 - .20 * v * v) + .004), high * v * (.34 + .66 * out ** .7) + high * .16 * out, long * (.36 * math.cos(math.pi * u) * (.25 + .75 * out) + fold * .30))))
            cols.append(mix(mix(colour, "#6a2a5a", .30), colour, ease(.35 + out * .8 + fold)))
    for i in range(nu):
        for j in range(nv):
            q = (i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1)
            faces += [q if side > 0 else q[::-1]]
    if mat != "ribbon":
        # Cloth with a front and a back.
        faces += [q[::-1] for q in faces]
        pts, faces = pts + [v + Vector((0, 0, 0)) for v in pts], [tuple(i for i in q) if k < nu * nv else tuple(i + (nu + 1) * (nv + 1) for i in q) for k, q in enumerate(faces)]
        cols = cols * 2
    return mesh(p, pts, faces, mat, cols=cols)


def crescent(p, m, wide, fat, start, stop, mat="moon_glow", along_=44, round_=18, deep=.80):
    """A moon with two horns, going anticlockwise from one angle to the other. Returns where its middle line runs, and how thick it is."""
    line = []
    for i in range(along_ + 1):
        t = i / along_
        a = math.radians(start + (stop - start) * t)
        line.append((a, fat * max(0, math.sin(math.pi * t)) ** .85))
    pts, uvs = [], []
    for a, q in line:
        for k in range(round_ + 1):
            b = 2 * math.pi * k / round_
            out = wide + math.cos(b) * q
            pts.append(m @ Vector((math.cos(a) * out, math.sin(a) * out, math.sin(b) * q * deep)))
            uvs.append((a * wide / 1.1 * (1 if wide > .5 else 3), b * fat * .9 / 1.1 * (1 if wide > .5 else 3)))
    w = round_ + 1
    faces = [(i * w + k + 1, i * w + k, (i + 1) * w + k, (i + 1) * w + k + 1) for i in range(along_) for k in range(round_)]
    mesh(p, pts, faces, mat, uvs, soft_to=180)
    return line


def slivers(p, at, spread, count, mat, own, size=.05, thick=.004, **kw):
    """Bits of it, lying where they fell. spread is how far, x and z."""
    for _ in range(count):
        s, a = size * own.uniform(.45, 1.2), own.uniform(0, 6)
        o = [(math.cos(a + t) * s * own.uniform(.5, 1), math.sin(a + t) * s * own.uniform(.35, .8)) for t in (0, 1.9, 3.9)]
        p.prism(o, thick, (at[0] + own.uniform(-1, 1) * spread[0], at[1] + .0005, at[2] + own.uniform(-1, 1) * spread[1]), mat, (own.uniform(0, 1.5), 0, own.uniform(0, 1.5)), **kw)


def fronts(pts, faces, way):
    """The faces, each with its front that way."""
    out = []
    for q in faces:
        c = [Vector(pts[i]) for i in q]
        n = sum((a.cross(b) for a, b in zip(c, c[1:] + c[:1])), Vector())
        out.append(q if n.dot(way) > 0 else q[::-1])
    return out


# -- the room --------------------------------------------------------------------------------------------------------

C = (0, 4.7)
R = 4.75
N = 18
a0 = -90 - 360 / N / 2
pt = lambda i, rad=R: (C[0] + math.cos(math.radians(a0 + 360 * i / N)) * rad, C[1] + math.sin(math.radians(a0 + 360 * i / N)) * rad)
plan = [pt(i) for i in range(N)]
plan[0], plan[1] = (-1.35, 0), (1.35, 0)
plan[17], plan[2] = (-2.55, 1.05), (2.55, 1.05)
H = lambda x, z: 3.42
shell(r, plan, H, "pink_wall", "cloud_floor", "pink_wall", {}, ceiling=False)
next(p for p in r.parts if p.name == "floor").rig["trace"] = dict(feet=True, regrow=14)
r.doorframe("moonstone", "gold")


def to_wall(a):
    """How far the wall is from the middle, that way."""
    dx, dz = math.cos(a), math.sin(a)
    for i in range(N):
        (x0, z0), (x1, z1) = plan[i], plan[(i + 1) % N]
        ex, ez = x1 - x0, z1 - z0
        det = dx * ez - dz * ex
        if abs(det) > 1e-9:
            s, k = ((x0 - C[0]) * ez - (z0 - C[1]) * ex) / det, ((x0 - C[0]) * dz - (z0 - C[1]) * dx) / det
            if s > 0 and -1e-6 <= k <= 1 + 1e-6:
                return s
    return R


VANITY, BED, WALL = 15, (-2.05, 6.0), 6        # WALL has papers pinned to it, from 1.41 m up


def inward(i):
    a, b = plan[i], plan[(i + 1) % N]
    n = math.dist(a, b)
    return Vector((-(b[1] - a[1]) / n, 0, (b[0] - a[0]) / n))


def behind(i, by=.004):
    """Whether a place is in the wall, where nobody sees it."""
    n, a = inward(i), plan[i]
    return lambda v: (v.x - a[0]) * n.x + (v.z - a[1]) * n.z < -by


# Clouds up to about the knee, where a skirting board would have been, and paper ones on the wall behind them.
low = r.part("cloud_skirting", solid=True, lm=0)
def dusk_(v):
    """Pink and lilac by turns, all the way round."""
    a = math.atan2(v.z - C[1], v.x - C[0])
    return mix("#ffc0da", "#cfb9ff", ease(.5 + .75 * math.sin(a * 4 + 1.2 * math.sin(a * 3) + 1.5 * noise.noise(v * 1.1))))


for i in range(2, N - 1):
    a, b = plan[i], plan[i + 1]
    n = math.dist(a, b)
    balls = []
    for k in range(3):
        x, z, yaw = along(a, b, n * (k + .5) / 3 + rng.uniform(-.08, .08), .13)
        tall = rng.uniform(.26, .40) if i == VANITY else rng.uniform(.34, .70) * (1.12 if k == 1 else .9)
        if i == VANITY and k != 1:
            tall *= .8
        balls += heap(x, z, n / 3 * 1.65, tall, math.radians(yaw), .55)
    face = inward(i)
    # Less to those that stand behind something.
    cloud(low, billows(balls, i, .098, lambda way, at: way.dot(face) > -.1, behind(i)), 950 if i in (VANITY, 11, 12) else 1200, .026, dusk_, floor=0, hide=behind(i), soften=2)

# The paper ones go round in one piece, folded where the walls meet. How far each corner is from the door, along the wall:
RUN = [0]
for i in range(1, N):
    RUN.append(RUN[-1] + math.dist(plan[i], plan[(i + 1) % N]))


def round_wall(s, y, out):
    """s metres along the walls from the right of the door to the left of it, and out from them. The corners are mitred."""
    i = min(N - 2, max(0, bisect.bisect_right(RUN, s) - 1))
    ends = []
    for j in (i + 1, i + 2):
        n1, n2 = inward(j - 1 if j > 1 else 1), inward(j if j < N else N - 1)
        q = plan[j % N]
        ends.append(Vector((q[0], y, q[1])) + (n1 + n2) / (1 + n1.dot(n2)) * out)
    return ends[0].lerp(ends[1], (s - RUN[i]) / (RUN[i + 1] - RUN[i]))


def scallops(own, top, small, big, by_door):
    """The outline of a bank of cloud as it is cut: large humps and small ones in turn, meeting in a point. Each place is
    (along, up, how far it is from being in one of the points)."""
    near_ = lambda s: math.sin(math.pi / 2 * min(1, max(0, min(s, RUN[-1] - s)) / by_door)) ** 1.25
    wides = []
    while sum(wides) < RUN[-1]:
        wides.append(own.uniform(small, big) * (1.25, .72, 1, .60)[len(wides) % 4])
    k = RUN[-1] / sum(wides)
    at, line, foot = 0, [], lambda s: near_(s) * (top + .070 * math.sin(s * .9 + top * 9) + .045 * math.sin(s * 2.3 + top * 5))
    for w in (v * k for v in wides):
        lo, hi, crown = foot(at), foot(at + w), w * own.uniform(.42, .56) * (.70 + .30 * near_(at + w / 2))
        if at < RUN[WALL] + .1 and at + w > RUN[WALL - 1] - .1:
            crown = min(crown, 1.35 - max(lo, hi))
        m = 9 if w < .34 else 12 if w < .55 else 16
        # And at the corners of the wall; not twice in nearly the same place, which makes slivers.
        folds = {math.acos(1 - 2 * (c - at) / w) / math.pi for c in RUN[1:-1] if at + .004 < c < at + w - .004}
        turns = {0} | folds | {k / m for k in range(1, m) if all(abs(k / m - q) > .4 / m for q in folds)}
        for q in sorted(turns):
            u = .5 - .5 * math.cos(math.pi * q)
            line.append((at + w * u, lo + (hi - lo) * u + crown * math.sin(math.pi * q), math.sin(math.pi * q)))
        at += w
    line.append((RUN[-1], foot(RUN[-1]), 0))
    # By the door they come down to the floor, a hump at a time.
    return [(s, max(.02, y), c) for s, y, c in line]


own = random.Random(60)
cut = r.part("paper_clouds")
gilt = r.part("gold_leaf", lm=0, loose=True)
edges_ = []
for layer, (top, small, big, out, tones) in enumerate(((1.20, .34, .62, .014, ("#f093ba", "#ffc6da", "#ffe9ec")), (.90, .30, .54, .036, ("#b394ec", "#d8c4fb", "#f3ebff")))):
    line = scallops(own, top, small, big, 1.55 + .2 * layer)
    edges_.append(line)
    # The colour is brushed in along the cut edge, and fades; it comes off the wall a little towards the top.
    pts, cols, m = [], [], len(line)
    for f_, lift, tone in ((0, .007, tones[0]), (.13, .003, tones[1]), (1, 0, tones[2])):
        for s, y, _ in line:
            pts.append(round_wall(s, y - (y - .02) * f_, out + lift))
            cols.append(mix(tone, tones[1], .35 + .35 * noise.noise(Vector((s * 1.4, layer * 7 + f_ * 3, 0)))))
    faces = [q for j in (0, 1) for i in range(m - 1) for q in fronts(pts, [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i)], round_wall(line[i][0], 0, 1) - round_wall(line[i][0], 0, 0))]
    mesh(cut, pts, faces, "washi", cols=cols, smooth=False)
    # As thick as good card, and clear of what is behind it: a shadow does the rest.
    pts = [round_wall(s, y, o) for o in (out + .007, out + .0035) for s, y, _ in line]
    mesh(cut, pts, fronts(pts, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], Vector((0, 1, 0))), "washi", cols=[rgb(tones[1])] * len(pts), smooth=False)
    # Gold along the edge, laid on a raised line as on a screen, and drawn out thin in the points.
    pts = []
    for lip in (0, 1):
        for i, (s, y, c) in enumerate(line):
            (s0, y0, _), (s1, y1, _) = line[max(0, i - 1)], line[min(m - 1, i + 1)]
            n = Vector((y0 - y1, s1 - s0)).normalized() if c > 1e-6 else Vector((0, 1))
            w = .013 * (.45 + .55 * min(1, c * 1.5)) * lip
            pts.append(round_wall(min(RUN[-1], max(0, s - n.x * w)), max(.02, y - n.y * w), out + .0095 + .0025 * lip * (1 - lip) + .001 * lip))
    mesh(gilt, pts, [q for i in range(m - 1) for q in fronts(pts, [(i, i + 1, m + i + 1, m + i)], round_wall(line[i][0], 0, 1) - round_wall(line[i][0], 0, 0))], "gold_leaf")
# Where one sheet of the wall's paper ends and the next begins there is a binding, folded into the corner, with a bead down it, as
# on a screen.
bind = r.part("wall_binding", lm=0)
for c in range(1, len(RUN) - 1):
    for sign in (-1, 1):
        sides_ = [(0, .0062), (.034, .0062), (.037, 0)]
        pts = [round_wall(RUN[c] + sign * u, y, o) for y in (.95, 1.5, 2.2, 2.8, 3.385) for u, o in sides_]
        way = inward(c if sign < 0 else c + 1)
        mesh(bind, pts, fronts(pts, [(j * 3 + k, j * 3 + k + 1, j * 3 + k + 4, j * 3 + k + 3) for j in range(4) for k in (0, 1)], way), "washi", cols=[mix("#f7a0c0", "#ffc0d4", (y - .95) / 2.6) for y in (.95, 1.5, 2.2, 2.8, 3.385) for _ in sides_], smooth=False)
    bind.tube([round_wall(RUN[c], y, .0062) for y in (.95, 3.385)], .0085, "gold_leaf", seg=8, caps=False)
# And flakes of it on the wall above them, thick by the edge and then thinner, as they are shaken from a sieve.
back, lain = edges_[0], []
for _ in range(620):
    s, up = own.uniform(.5, RUN[-1] - .5), .035 + own.expovariate(1 / .19)
    if own.random() > .45 + .55 * math.sin(s * 2.1):
        continue        # in drifts
    i = min(len(back) - 2, max(0, bisect.bisect_right([q[0] for q in back], s) - 1))
    y = max(back[i][1], back[i + 1][1]) + up
    if y > 2.75 or RUN[WALL - 1] < s < RUN[WALL] and y > 1.38 or min(abs(s - c) for c in RUN) < .055:
        continue
    big, turn, many = own.uniform(.006, .0135) * max(.55, 1.15 - up * .6), own.uniform(0, 6.28), own.choice((4, 4, 5))
    if any(math.hypot(s - a, y - c) < 1.3 * (big + q) for a, c, q in lain):
        continue        # none on another
    lain.append((s, y, big))
    ring = [turn + (k + own.uniform(-.22, .22)) * 6.2832 / many for k in range(many)]
    pts = [round_wall(s + math.cos(a) * q, y + math.sin(a) * q, .003) for a, q in ((a, big * own.uniform(.75, 1.25)) for a in ring)]
    mesh(gilt, pts, fronts(pts, [tuple(range(many))], round_wall(s, 0, 1) - round_wall(s, 0, 0)), "gold_leaf", smooth=False)

# A cornice with a scalloped valance under it, and above it nothing but a little glass, and sky.
rim = r.part("rim")
sweep(rim, plan, [(-.02, 3.375), (.035, 3.375), (.05, 3.395), (.05, 3.415), (.085, 3.43), (.125, 3.455), (.145, 3.49), (.14, 3.52), (.115, 3.54), (.06, 3.545), (-.22, 3.545), (-.22, 3.36)], "moonstone")
sweep(rim, plan, [(.045, 3.392), (.066, 3.397), (.066, 3.415), (.045, 3.42)], "gold")
# Paper, like the clouds, and curling up a little at the bottom from having hung there. The edge is gilded.
flags = r.part("bunting", lm=0)
for i in range(1, N):
    a, b = plan[i], plan[(i + 1) % N]
    n = math.dist(a, b)
    x0, z0, yaw = along(a, b, 0)
    m, face = place((x0, 0, z0), (0, yaw, 0)), inward(i)
    many = max(2, round(n / .42))
    for k in range(many):
        s0, s1 = n * k / many + .006, n * (k + 1) / many - .006
        mid, half = (s0 + s1) / 2, (s1 - s0) / 2
        drop = .27 + .02 * ((i + k) % 2)
        curl = rng.uniform(.018, .034)
        turns = [math.pi * j / 10 for j in range(11)]
        def on(q, f_, off=0):
            down = .10 + (drop - .10) * math.sin(q)
            return m @ Vector((mid - half * math.cos(q), 3.385 - down * f_, .012 + .006 * math.sin(q) * f_ + curl * (down * f_ / drop) ** 2.2 + off))
        # Butter, not cream: in this light cream goes grey.
        tint, deep = (("#ffa9c6", "#df5f90"), ("#ffe3a6", "#fbbd80"), ("#c8b2f4", "#8a69d2"))[(i * 2 + k) % 3]
        pts = [on(q, f_) for f_ in (0, .55, 1) for q in turns]
        cols = [c for c in (mix(tint, deep, .45), mix(tint, "#ffffff", .22), rgb(tint)) for q in turns]
        mesh(flags, pts, fronts(pts, [(j * 11 + q, j * 11 + q + 1, (j + 1) * 11 + q + 1, (j + 1) * 11 + q) for j in (0, 1) for q in range(10)], face), "washi", cols=cols)
        pts = [on(q, f_, off) for f_, off in ((.955, .0024), (1, .0028)) for q in turns]
        mesh(flags, pts, fronts(pts, [(q, q + 1, 12 + q, 11 + q) for q in range(10)], face), "gold_leaf")
        flags.lathe([(0, -.021), (.0155, -.007), (.0140, .009), (0, .021)], tuple(on(math.pi / 2, 1) - Vector((0, .013, 0))), "gold", 6)



def dome(a, t):
    q = (mix_(to_wall(a) + .02, 4.68, ease(t * 2.4))) * math.cos(t)
    return Vector((C[0] + math.cos(a) * q, 3.50 + 2.95 * math.sin(t), C[1] + math.sin(a) * q))


HOOPS = (.42, .86, 1.23)
CROWN = 1.44
ribs = r.part("ribs")
for i in range(9):
    a = math.radians(a0 + 40 * i + 10)
    ribs.tube([dome(a, t / 11 * CROWN) for t in range(12)], .040, "moonstone", seg=7)
    foot = dome(a, 0)
    ribs.lathe([(.085, 0), (.09, .02), (.062, .05), (.066, .075), (.045, .10)], (foot.x, 3.535, foot.z), "gold", 10, caps=False)
for t in HOOPS:
    line = [dome(2 * math.pi * k / 45, t) for k in range(46)]
    ribs.tube(line, .017, "gold", seg=5, caps=False)
    for i in range(9):
        # A knuckle where they cross.
        ribs.ball(.058, tuple(dome(math.radians(a0 + 40 * i + 10), t)), "gold", (1, .9, 1), 8)
top = dome(0, CROWN).y
wide = max((dome(k * .7, CROWN) - Vector((C[0], top, C[1]))).length for k in range(9))
# What they meet in: a gilded rim, a pale plate, and a flower with a star hung out of it.
ribs.lathe([(wide - .15, -.012), (wide - .13, -.050), (wide - .09, -.068), (wide - .05, -.056), (wide - .03, -.066), (wide + .03, -.040), (wide + .05, 0), (wide + .02, .035), (.2, .10), (0, .12)], (C[0], top, C[1]), "gold", 44, uv="box")
ribs.lathe([(0, -.030), (wide - .13, -.018)], (C[0], top, C[1]), "moonstone", 32, caps=False, uv="box")
for ring, (many, r0, r1, half, hang) in enumerate(((16, .11, wide - .19, .062, .034), (8, .05, .235, .070, .062))):
    for k in range(many):
        a = (k + .5 * ring) / many * math.tau
        pts = []
        for j in range(6):
            t = j / 5
            across = half * math.sin(math.pi * min(1, .16 + .84 * t) ** .75) ** .7 if t < 1 else 0
            for u in (-1, 0, 1):
                d = r0 + (r1 - r0) * t
                y = -hang - .022 * math.sin(math.pi * t) + .016 * abs(u)
                pts.append((C[0] + math.cos(a) * d - math.sin(a) * across * u, top + y, C[1] + math.sin(a) * d + math.cos(a) * across * u))
        faces = [(j * 3 + u, j * 3 + u + 1, (j + 1) * 3 + u + 1, (j + 1) * 3 + u) for j in range(5) for u in (0, 1)]
        mesh(ribs, pts, fronts(pts, [q for q in faces], Vector((0, -1, 0))), "gold_leaf", soft_to=60)
ribs.lathe([(0, -.150), (.030, -.144), (.052, -.120), (.060, -.092), (.050, -.066), (.070, -.050), (.070, -.02)], (C[0], top, C[1]), "gold", 24, caps=False)
ribs.tube([(C[0], top - .145, C[1]), (C[0], top - .42, C[1])], .006, "gold", seg=6, caps=False)
star(ribs, (C[0], top - .55, C[1]), (0, 20, 0), .16, "star_glow", fine=True)
gd = r.part("dome_glass", loose=True, lm=0)
def pane(u, v):
    """Outside the hoops all the way, flat as its panes are, until it comes in to the crown."""
    a, t = -2 * math.pi * u, v * CROWN
    return dome(a, t) + Vector((math.cos(a) * math.cos(t), math.sin(t), math.sin(a) * math.cos(t))) * .062 * (1 - v ** 12)


gd.sheet(pane, 36, 8, "dome_glass")

# What the skylight is for.
E = (5.5, 24, 22.5)
ea = r.part("earth", E, loose=True, lm=0, floats=True)
def lonlat(c):
    d = Vector(c).normalized()
    look = Vector((E[0], E[1] - 1.6, E[2] - 4)).normalized()
    side = Vector((0, 1, 0)).cross(look).normalized()
    up = look.cross(side)
    # It leans over, as it does.
    lean = math.radians(-20)
    side, up = side * math.cos(lean) + up * math.sin(lean), up * math.cos(lean) - side * math.sin(lean)
    x, y, z = d.dot(side), d.dot(up), -d.dot(look)
    mid = math.radians(FACING[1])
    y, z = y * math.cos(mid) + z * math.sin(mid), z * math.cos(mid) - y * math.sin(mid)
    return (FACING[0] + math.degrees(math.atan2(x, z)) + 180) / 360, .5 + math.asin(max(-1, min(1, y))) / math.pi
ea.ball(7.2, (0, 0, 0), "earth", seg=42, uv_all=lonlat)
r.sky(46, "sky_dream", .8, (0, -5, 5))
# Weather, over the top of the wall.
banks = r.part("cloud_banks", lm=0, floats=True)
for i, (deg, d, y, w) in enumerate(((78, 17, 7.6, 7), (118, 19, 9.6, 6), (158, 16, 7.4, 7.5), (205, 18, 9.0, 6), (250, 17, 7.6, 7), (300, 19, 9.2, 6.5), (345, 16, 7.4, 7), (32, 20, 8.4, 6))):
    a = math.radians(deg)
    balls = heap(math.cos(a) * d, C[1] + math.sin(a) * d, w, w * .34, math.pi / 2 - a, .8, y)
    # Their backs are to nobody.
    away, mid = Vector((math.cos(a), 0, math.sin(a))), Vector((math.cos(a) * d, y, C[1] + math.sin(a) * d))
    cloud(banks, billows(balls, i, .42), 480, .15, ("#d89ac8", "#b49ae0", "#e8a6c4")[i % 3], "#ffdcec", mat="cloud_far", reach=1.5, deep=.7, hide=lambda v: (v - mid).dot(away) > .25)

# -- the bed is a cloud that agreed to it ---------------------------------------------------------------------------------

bx, bz = BED
bed = r.part("cloud_bed", (bx, 0, bz), (0, 128, 0), solid=True, lm=0, smooth_angle=70)
balls = [(0, .10, 0, .5, (1.7, .4, 2.1))]
# On the side towards the tea there is a hollow under it, and things have been pushed to the back of that.
DEEP, JAMBS = .12, ((-.96, .10, -.27, .155), (-.96, .10, .93, .155))
def hollow_(v):
    return v.x < DEEP + .01 and -.17 < v.z < .83 and v.y < (.262 if v.x > -.70 else .235) and all((v - Vector(j[:3])).length > j[3] * 1.12 for j in JAMBS)
balls += [*JAMBS, (-.70, .16, 1.08, .25), (-.88, .15, 1.02, .15), (-.80, .20, -.40, .20)]
balls += [(-.835 + .012 * math.sin(k * 2.3), .327 + .010 * math.sin(k * 1.7), -.16 + .092 * k, .092) for k in range(12)]       # the brow of it, under the quilt
for i in range(20):
    a = i / 20 * 6.283
    s = .27 + .06 * math.sin(i * 2.7)
    if math.cos(a) < -.4 and -.32 < math.sin(a) * 1.12 < .98:
        continue
    balls.append((math.cos(a) * .95, .17 + .03 * math.sin(i * 1.9), math.sin(a) * 1.12, s))
    if i % 2:
        balls.append((math.cos(a) * 1.07, .30 + .05 * math.sin(i * 4.1), math.sin(a) * 1.25, s * .52))
for x, y, z, s in ((-.78, .68, -1.16, .36), (-.36, .92, -1.22, .42), (.18, 1.02, -1.24, .46), (.68, .80, -1.18, .38), (-1.02, .44, -1.0, .30), (1.0, .46, -1.0, .31), (-.62, 1.18, -1.22, .22), (-.05, 1.38, -1.26, .25), (.50, 1.28, -1.24, .24), (.94, 1.02, -1.18, .20), (-1.0, .92, -1.14, .20), (.24, 1.50, -1.28, .15)):
    balls.append((x, y, z, s, (1, 1, .74)))
# Where the corner of the quilt comes down there has to be something for it to come down on.
balls += [(.84, .21, 1.10, .29), (1.03, .10, .88, .16), (.62, .09, 1.27, .15)]
TOP, HX, HEAD, FOOT = .565, .775, -.955, 1.005
under = lambda v: hollow_(v) or abs(v.x) < HX - .05 and HEAD + .05 < v.z < FOOT - .05 and v.y < TOP - .02
# Nothing new grows into the quilt either, where it hangs.
quilted = lambda v: hollow_(v) or abs(v.x) < HX + .17 and -.42 < v.z < FOOT + .17 and v.y > .20
PILLOWS = [(place((x, .812, -.735), (-33, yaw, roll)), .66, .44, .25, c) for x, c, yaw, roll in ((-.385, "#cdb8f2", 9, 3), (.385, "#b9efdd", -8, -3))]
presses = [leant_on(*q[:4]) for q in PILLOWS]
cloud(bed, billows(balls, 4, .105, hide=quilted), 7600, .028, "#ffb6d2", floor=0, fade=(-.05, 1.0), hide=under, soften=2, press=lambda v: presses[1](presses[0](v)))
bed.box((HX * 2, .26, FOOT - HEAD), (0, TOP - .13, (HEAD + FOOT) / 2), "cotton", bevel=.07, segments=2, colour="#fff3e2")


def over(a, b, off):
    """A place on cloth laid over the mattress, off the surface by so much: it goes over the edge and hangs."""
    core = .10
    cx, cz = max(-HX + core, min(HX - core, a)), min(FOOT - core, b)
    d = math.hypot(a - cx, b - cz)
    if d < 1e-6:
        return Vector((a, TOP + off, b))
    ux, uz, e = (a - cx) / d, (b - cz) / d, .10
    s = max(0, d - core + e * .4)
    if s <= 0:
        return Vector((a, TOP + off, b))
    turn = min(math.pi / 2, s / e)
    out = core - e * .4 + (e + off) * math.sin(turn) + .10 * max(0, s - e * 1.57)
    y = TOP - e + (e + off) * math.cos(turn) - max(0, s - e * 1.571)
    return Vector((cx + ux * out, y, cz + uz * out))


def quilt(a, b):
    """Puffed between the stitching, which runs in diamonds, and slept in."""
    c = .335
    b_ = (b - 1.275) * .9
    puff = abs(math.sin(math.pi * (a + b_) / c) * math.sin(math.pi * (a - b_) / c)) ** .5
    slept = noise.noise(Vector((a * 1.7, b * 2.6, 4))) * .030 + .014 * math.sin(a * 6 + 5 * b + 2 * noise.noise(Vector((a * 2, b * 2, 1)))) * ease(1.2 - abs(a))
    return .016 + .036 * puff + slept, puff


# The weave of the mesh is that of the stitching, so that the creases are true.
FINE = 12
unit = .335 / FINE
nu, nv = 76, 50
hang = nu / 2 * unit - HX + .10
pts, cols = [], []
for i in range(nu + 1):
    for j in range(nv + 1):
        a, b = (i - nu / 2) * unit, 1.275 - (nv - j) * unit / .9
        fat, puff = quilt(a, b)
        # Its corners are round, or they would hang to the floor.
        da, db = a - max(-HX + .10, min(HX - .10, a)), b - min(FOOT - .10, b)
        k = min(1, hang / max(1e-6, math.hypot(da, db)))
        if da < 0:      # caught up a little, over the hollow
            a -= da * .24 * math.exp(-((b - .34) / .34) ** 4)
        pts.append(over(a - da * (1 - k), b - db * (1 - k), max(.006, fat)))
        cols.append(mix("#e0608e", "#ff9dbb", ease(puff * 1.2 - .05)))
w = nv + 1
faces = []
# Not where it has gone down into the cloud.
sunk = [any((q - Vector(b[:3])).length < b[3] - .045 for b in balls if len(b) == 4) for q in pts]
for i in range(nu):
    for j in range(nv):
        q = (i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)
        if all(sunk[k] for k in q):
            continue
        # Cut across the way that a line of stitching goes, if one does.
        u, v = i - nu // 2, j - nv
        faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (u - v) % FINE == 0 or ((u + v + 1) % FINE != 0 and (i + j) % 2) else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
mesh(bed, pts, faces, "cotton", cols=cols)
# The sheet under it, tucked in down the sides and drawn into folds by the pillows.
pts, cols, uvs = [], [], []
for i in range(49):
    a = -1.015 + 2.03 * i / 48
    for j in range(13):
        b = HEAD + .03 + (-.262 - HEAD - .03) * j / 12
        u = b + .72
        spread = sum(math.exp(-((a - x) / .34) ** 2 - (u / .20) ** 2) for x in (-.385, .385))
        ray = math.sin(math.atan2(u + .30, abs(abs(a) - .385) + .10) * 15 + 4 * a)
        side = ease((abs(a) - .70) * 8)
        wave = .008 * ray * (.35 + spread) * (1 - side) + .010 * math.sin(b * 34 + 2.5 * noise.noise(Vector((a * 3, b * 5, 2)))) * side + .009 * noise.noise(Vector((a * 4, b * 7, 1)))
        wave = (wave + .012) * ease((-.262 - b) * 9)
        pts.append(over(a, b, .0045 + max(0, wave)))
        uvs.append((a / GAUZE, b / GAUZE))
        cols.append(mix("#e9b9cc", "#fff4ea", ease(.35 + wave * 42)))
mesh(bed, pts, [(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(48) for j in range(12)], "cotton", uvs, cols, soft_to=180)
# The top of the quilt turned down with the upper sheet, which has scallops cut along its hem and a cord run in above them.
turn_ = [(-.20, .004), (-.275, .010), (-.315, .026), (-.327, .050), (-.300, .072), (-.23, .082), (-.14, .080), (-.062, .068), (-.050, .072), (-.038, .064), (0, .055), (-.004, .043)]
pts, cols, uvs = [], [], []
many, per = 20, 6
for i in range(many * per + 1):
    a = -1.0 + 2.0 * (i // per + .5 - .5 * math.cos(math.pi * (i % per) / per)) / many
    soft = .010 * math.sin(a * 11) + .012 * noise.noise(Vector((a * 3, 7, 0)))
    cut_ = .034 * math.sin(math.pi * .5 * (1 - math.cos(math.pi * (i % per) / per))) ** .6
    for j, (b, off) in enumerate(turn_):
        b_ = b + soft * .8 + cut_ * {9: .12, 10: 1, 11: 1}.get(j, 0)
        # It lies on the quilt, up and down with it, by the time it gets to the hem.
        lie = quilt(a, b_)[0] if j > 4 else 0
        k = ease((b + .30) / .20) if j > 4 else 0
        up = off + soft * (j > 2)
        if j > 4:
            up += (lie + {8: .017, 9: .010, 10: .007, 11: -.004}.get(j, .012) - up) * k
        pts.append(over(a, b_, max(up, .004)))
        uvs.append((a / GAUZE, (b_ if j > 3 else -b_ - .65) / GAUZE))
        cols.append(rgb("#ff9dbb") if j == 8 else mix("#f0bccf", "#fff6ee", ease({0: 0, 1: .1, 2: .5, 7: .62, 9: .50, 10: 1, 11: .3}.get(j, .9) + soft * 14)))
w = len(turn_)
mesh(bed, pts, [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(many * per) for j in range(w - 1)], "cotton", uvs, cols, soft_to=100)
for q in PILLOWS:
    pillow(bed, *q, lap=TOP + .012)
star(bed, (-.02, .752, -.522), (-37, 0, 8), .24, "cotton", .40, "#ffe9b8", True)
bm_ = place((bx, 0, bz), (0, 128, 0))

# In the hollow: three paperbacks that nobody was meant to see, the torch that they are read by, and what lives under beds.
r.mat("books", "#ffffff", tex="books_x", relief=False, gloss=.30)
ub = r.part("under_bed", (bx, 0, bz), (0, 128, 0), lm=1.4, smooth_angle=40)
lining = [(-.76, .300), (-.70, .262), (-.45, .268), (-.10, .262), (DEEP - .05, .245), (DEEP, .19), (DEEP + .004, .0)]
pts, cols = [], []
for j in range(9):
    v = j / 8
    for x, y in lining:
        pinch = .10 * ease(1 - min(v, 1 - v) * 5)
        pts.append(Vector((x, y - (pinch if y > .1 else 0) + .008 * noise.noise(Vector((x * 9, v * 9, 1))), -.16 + .98 * v)))
        cols.append(mix("#8f5f9a", "#4a2f63", ease((x + .84) / .7)))
n_ = len(lining)
mesh(ub, pts, fronts(pts, [(j * n_ + k, j * n_ + k + 1, (j + 1) * n_ + k + 1, (j + 1) * n_ + k) for j in range(8) for k in range(n_ - 1)], Vector((-.6, -.8, 0))), "cotton", cols=cols)
for z, s in ((-.16, 1), (.82, -1)):
    pts = [Vector((x, y - .10 if y > .1 else y, z)) for x, y in lining] + [Vector((-.90, 0, z))]
    mesh(ub, pts, fronts(pts, [tuple(range(len(pts)))], Vector((0, 0, s))), "cotton", cols=[mix("#8f5f9a", "#4a2f63", ease((q.x + .84) / .7)) for q in pts], smooth=False)


def paperback(p, m, k, thick, spine):
    """Its back at z = 0 and the cover facing +z, standing on y = 0."""
    w, h = .113, .176
    def slab_(x0, x1, y0, y1, z0, z1, colour, but=()):
        """but: the sides that something else lies against. Two faces a hair apart flicker."""
        q = [m @ Vector((x, y, z)) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        sides = dict(front=(4, 5, 6, 7), back=(3, 2, 1, 0), foot=(0, 1, 5, 4), right=(1, 2, 6, 5), head=(2, 3, 7, 6), left=(3, 0, 4, 7))
        mesh(p, q, [f for k, f in sides.items() if k not in but], "icing", cols=[rgb(colour)] * 8, smooth=False)
    slab_(-w / 2 + .002, w / 2 - .001, .002, h - .002, .0008, thick - .0008, "#e8dcc4", ("front", "back", "right"))
    slab_(-w / 2, w / 2, 0, h, 0, .0008, spine, ("right",))
    slab_(-w / 2, w / 2, 0, h, thick - .0008, thick, spine, ("front", "right"))
    slab_(w / 2, w / 2 + .0014, 0, h, 0, thick, spine)
    u0, v0, v1 = (1 + 341 * k) / 1024, 1 - 538 / 544, 1 - 6 / 544
    mesh(p, [m @ Vector((x, y, thick)) for x, y in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], [(0, 1, 2, 3)], "books", uvs=[(u0 + 340 / 1024, v0), (u0, v0), (u0, v1), (u0 + 340 / 1024, v1)], smooth=False)


paperback(ub, place((DEEP - .062, .001, .24), (-19, -86, 0)), 1, .016, "#dfe6ec")
paperback(ub, place((DEEP - .075, .001, .385), (-24, -97, 0)), 0, .017, "#ff8fab")
paperback(ub, place((DEEP - .058, .004, .535), (-17, -80, -7)), 2, .015, "#3a2a8c")
tq = place((-.22, .021, .66), (90, 38, 0))
ub.lathe([(.013, -.075), (.015, -.070), (.015, .030), (.021, .046), (.021, .062), (.018, .063)], tuple(tq.translation), "icing", 16, (90, 38, 0), colour="#7fc7e8")
ub.lathe([(.0175, .0615), (0, .058)], tuple(tq.translation), "star_glow", 14, (90, 38, 0), caps=False)
r.light(tuple(bm_ @ Vector((-.20, .07, .56))), "#ffdca6", .035, .7, bulb=.03)
r.light(tuple(bm_ @ Vector((-.16, .16, .38))), "#ffdca6", .030, .6, bulb=.03)
db_ = bm_ @ Vector((-.36, 0, .06))
rabbit(r.part("dust_bunny", tuple(db_), touch=dict(sounds=["cloth_0"], volume=.2, burst="dust", count=3)), (0, 0, 0), 128 - 70, .085, "#b7a9bd", "one", 1300, coat="cloud")
# What it is made of: a hair or two still sticks out of it, and what it has shed lies about its feet.
own, fl = random.Random(31), r.parts[-1]
skin_ = BVHTree.FromBMesh(fl.bm)
for k in range(30):
    h, a = 1 - 1.7 * (k + .5) / 30, k * 2.39996
    n = Vector((math.sqrt(1 - h * h) * math.cos(a), h, math.sqrt(1 - h * h) * math.sin(a)))
    hit = skin_.ray_cast(Vector((0, .036, 0)) + n * .2, -n)[0]
    if hit is None or hit.y > .085:
        continue
    side = n.cross(Vector((own.uniform(-1, 1), own.uniform(-1, 1), own.uniform(-1, 1)))).normalized()
    long = own.uniform(.005, .010)
    fl.tube([hit - n * .001, hit + n * long * .40 + side * long * .10, hit + n * long * .62 + side * long * .50, hit + n * long * .50 + side * long], [.00045, .0004, .0003, .0001], "cloud", seg=3, caps=False, _smooth=True, colour="#efe6f2")
for k, (x, z, q) in enumerate(((.060, .020, .0085), (.052, .036, .0055), (-.056, .030, .0070), (.020, -.062, .0060))):
    lump = [(x + own.uniform(-.6, .6) * q, q * own.uniform(.55, .9), z + own.uniform(-.6, .6) * q, q * own.uniform(.45, .75)) for _ in range(4)]
    for bx, by, bz, bq in lump:
        fl.ball(bq, (bx, min(by, bq * .9), bz), "cloud", (1, .85, 1), 8, colour=mix("#b9acc0", "#efe6f2", own.uniform(.1, .8)))
for x in (-.38, .38):
    r.spot("seat", tuple(bm_ @ Vector((x, .62, -.1))), (0, 128, 0), name="cloud_bed", lie=True, text="Lie in the cloud")
for x, up, z, yaw, s, c, pose, bow in ((.50, .074, -.20, -30, .33, "#fffaf4", "one", "#ff91af"), (-.64, .062, -.18, 26, .27, "#ffd3e2", "lop", None)):
    p = bm_ @ Vector((x, TOP + up, z))
    b = r.part("plush", tuple(p), (0, 128 + yaw, 0), grab=dict(name="Usagi", free=True, mass=.3, sounds=["cloth_0"]), touch=dict(sounds=["toy_0", "toy_1"], volume=.35, burst="notes", count=2))
    rabbit(b, (0, 0, 0), 0, s, c, pose, 1500, bow, "#ffc2d2" if bow else "#c3a9ea")

# -- a moon to sit in -------------------------------------------------------------------------------------------------------

way = math.radians(30)          # one of the ribs goes this way, and it hangs from that
t = math.acos(2.46 / (to_wall(way) + .02))
hook = dome(way, t) - Vector((0, .045, 0))
MOON = 1.507 - hook.y
m0 = r.part("moon_swing", tuple(hook), (0, 205, 0), turned=True, swing=dict(sounds=["creak_1"], volume=.12, stiffness=5, damping=.3, push=8, limit=14, size=[1.7, 1.2, .6], at_local=[0, MOON - .35, 0]))
line = crescent(m0, place((0, MOON, 0)), .92, .25, -154, 86)
hoop(m0, (0, .022, 0), .045, .009, "gold", 20, (90, 65, 0))
spot = lambda i: Vector((math.cos(line[i][0]) * .92, MOON + math.sin(line[i][0]) * .92, 0))
for i in (2, -3):
    at = spot(i)
    q = line[i][1]
    # A cuff round each horn, with an eye for the cord.
    next_ = spot(i + 1) - spot(i - 1)
    tilt = math.degrees(math.atan2(-next_.x, next_.y))
    m0.lathe([(q * 1.02, -.030), (q * 1.12 + .004, -.026), (q * 1.12 + .004, .026), (q * 1.02, .030)], tuple(at), "gold", 20, (0, 0, tilt), caps=False, scale=(1, 1, .84))
    eye = at + (Vector((0, 0, 0)) - at).normalized() * (q + .030)
    hoop(m0, tuple(eye), .020, .006, "gold", 14, (90, 0, 0), 6)
    a, b = Vector((0, -.018, 0)), eye + (Vector((0, 0, 0)) - eye).normalized() * .016
    m0.tube([a + (b - a) * k / 3 for k in range(4)], .009, "cotton", seg=8, caps=False, colour="#fff3e0")
# Something soft to sit on, shaped to the inside of it: buttoned in diamonds, corded round its seam, and tied on at both ends.
def fat_(a):
    return .25 * math.sin(math.pi * (math.degrees(a) + 154) / 240) ** .85


def lie_(u, v, up):
    """A place on it: how far along, how far across from the middle, and how far off the moon."""
    a = math.radians(-129 + 73 * u)
    wide = min(.196, fat_(a) * .80 + .060) * (1 - .22 * abs(2 * u - 1) ** 12)
    out = .92 - fat_(a) - up + .034 * v * v
    return Vector((math.cos(a) * out, MOON + math.sin(a) * out, v * wide))


def tuft(u, v):
    return abs(math.sin(math.pi * (u * 4 + v)) * math.sin(math.pi * (u * 4 - v))) ** .42


for nu, nv, top_ in ((32, 16, True), (16, 4, False)):
    pts, cols, uvs = [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu, j / nv * 2 - 1
            full = (max(0, 1 - abs(2 * u - 1) ** 7) * (1 - v ** 6)) ** .5
            puff = tuft(u, v)
            pts.append(lie_(u, v, .034 + full * (.016 + .046 * puff) if top_ else .034 - .046 * full))
            uvs.append((u * .86 / GAUZE, v * .19 / GAUZE))
            cols.append(mix("#c4487a", "#ff9dbb", ease(puff * 1.15 * (.35 + .65 * full) + .22 * (1 - full))) if top_ else rgb("#d9638f"))
    inside = Vector((math.cos(math.radians(-92)), math.sin(math.radians(-92)), 0)) * (-1 if top_ else 1)
    faces, w = [], nv + 1
    for i in range(nu):
        for j in range(nv):
            q = (i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)
            # Cut the way that a crease goes, as on the quilt.
            faces += [(q[0], q[1], q[3]), (q[1], q[2], q[3])] if (i + j + 1) % 8 == 0 or (i - j) % 8 and (i + j) % 2 else [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    mesh(m0, pts, fronts(pts, faces, inside), "cotton", uvs, cols, soft_to=180)
rim_ = [(k / 32, -1) for k in range(32)] + [(1, -1 + k / 4) for k in range(8)] + [(1 - k / 32, 1) for k in range(32)] + [(0, 1 - k / 4) for k in range(9)]
m0.tube([lie_(u, v, .034) for u, v in rim_], .0085, "cotton", seg=5, caps=False, colour="#fff0e0")
for u, v in [(k / 4, 0) for k in (1, 2, 3)] + [((k + .5) / 4, v) for k in range(4) for v in (-.5, .5)]:
    a = math.radians(-129 + 73 * u)
    m0.ball(.013, tuple(lie_(u, v, .056)), "gold", (1, .6, 1), 10, (0, 0, math.degrees(a) + 90))
for u, side in ((-.018, -1), (1.018, 1)):
    a = math.radians(-129 + 73 * u)
    mid, out_, on_ = Vector((math.cos(a) * .92, MOON + math.sin(a) * .92, 0)), Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    pts, cols = [], []
    for k in range(25):
        b = math.tau * k / 24
        for j in (-1, 0, 1):
            q = fat_(a + j * .015) + (.0045 if j else .0060)
            pts.append(mid + on_ * j * .014 + out_ * math.cos(b) * q + Vector((0, 0, math.sin(b) * q * .80 + math.copysign(.001, math.sin(b)))))
            cols.append(mix("#f2a8c2", "#ffffff", .5 + .5 * (j == 0)))
    ring = [(k * 3 + j, k * 3 + j + 1, k * 3 + j + 4, k * 3 + j + 3) for k in range(24) for j in (0, 1)]
    mesh(m0, pts, [f_ for g in ring for f_ in fronts(pts, [g], pts[g[0]] - mid)], "ribbon", cols=cols)
    # The bow is on the inside, across the end of the cushion.
    at = mid - out_ * (fat_(a) + .010)
    turn = Matrix.Translation(at) @ Matrix((Vector((0, 0, 1)), -on_ * side, -out_)).transposed().to_4x4()
    if turn.to_3x3().determinant() < 0:
        turn = turn @ Matrix.Diagonal((-1, 1, 1, 1))
    for q in (-1, 1):
        knot(m0, turn, q, .085, .030, "#ffffff", "ribbon")
    m0.ball(.0125, tuple(at - out_ * .006), "ribbon", (1, 1, 1.3), 10)
# The cords are whipped where they are made fast.
for i in (2, -3):
    at, q = spot(i), line[i][1]
    d = (Vector((0, 0, 0)) - at).normalized()
    m0.tube([at + d * (q + .046 + .0065 * k) for k in range(15)], [.0125 if k % 2 else .0145 for k in range(15)], "cotton", seg=8, _smooth=True, colour="#ff9dbb")
tip = spot(-3)
for i, (x, drop) in enumerate(((0, .34), (.13, .20))):
    at = spot(-5 - 3 * i)
    at.y -= line[-5 - 3 * i][1] * .8
    m0.tube([at, at - Vector((0, drop, 0))], .0025, "gold", seg=5, caps=False)
    star(m0, tuple(at - Vector((0, drop + .055, 0))), (0, 25 * i, 8), .070, "star_glow")
sx, sz = hook.x, hook.z
r.spot("seat", (sx, .92, sz), (0, 205, 0), name="moon_swing", on="moon_swing", text="Sit in the moon")
r.light((sx - .05, 1.7, sz - .5), "#ffe2b0", 1.8, 5, bulb=.3)
r.spot("glow", (sx - .15, 1.8, sz - .5), colour="#ffe2b0", power=1.6, reach=3.6, bulb=.3)

# Stars on strings, tied to the hoops. Each has a note.
for i, (ring, deg, end) in enumerate(((2, 20, 2.62), (2, 110, 2.36), (2, 205, 2.52), (2, 290, 2.74), (1, -62, 2.50), (1, -8, 2.38), (1, 72, 2.44), (1, 100, 2.85), (1, 140, 2.60), (1, 188, 2.40), (1, 236, 2.70), (0, 128, 2.62), (0, 222, 2.72))):
    top = dome(math.radians(deg), HOOPS[ring])
    s = r.part("star", tuple(top), swing=dict(sounds=[f"comb_{i % 6}"], volume=.45, stiffness=14, damping=.9, push=18, limit=18, burst="stars", count=5, margin=.05), lm=0)
    size = rng.uniform(.09, .15)
    drop = top.y - end
    hoop(s, (0, 0, 0), .020, .0035, "gold", 10, (0, -deg, 90), 4)
    s.tube([(0, -.018, 0), (0, -drop + size * .9, 0)], .0025, "gold", seg=5, caps=False)
    lit = ("star_glow", None, "star_glow", None)[i % 4]
    star(s, (0, -drop, 0), (0, rng.uniform(0, 180), rng.uniform(-10, 10)), size, lit or "cotton", colour=None if lit else ("#ff91af", "#cdb8f2")[i // 2 % 2])

# Fairy lights round the rim, on one switch.
ff = r.part("fairy_lights", (0, 0, 0), lamp=dict(bulb="fairy", handle=.12, notap=True, light=dict(colour="#ffb8d8", power=5, reach=8, at=[0, 3.0, 4.7], bulb=.4)))
for i in range(1, N):
    a, b = plan[i], plan[(i + 1) % N]
    n = math.dist(a, b)
    P = lambda t: (lambda q: Vector((q[0], 2.985 - .15 * math.sin(math.pi * t) - .015 * math.sin(3 * math.pi * t), q[1])))(along(a, b, n * (.012 + .976 * t), .055))
    on_ = [] if i == N - 1 else [Vector((q[0], 2.985, q[1])) for q in (along(b, plan[(i + 2) % N], math.dist(b, plan[(i + 2) % N]) * .012, .055),)]   # to the next peg
    ff.tube([P(k / 10) for k in range(11)] + on_, .0038, "gold", seg=3, caps=False)
    for t in ((0, 1) if i in (1, N - 1) else (0,)):
        # A peg to hang it from.
        x, z, yaw = along(a, b, n * (.012 + .976 * t), 0)
        ff.lathe([(.020, 0), (.022, .010), (.009, .016), (.008, .060), (.013, .064), (.0115, .075)], (x, 2.985, z), "gold", 8, (90, yaw, 0), caps=False)
    for k in range(4):
        q = P((k + .5) / 4)
        ff.lathe([(.0098, -.004), (.0070, .015)], (q.x, q.y - .018, q.z), "gold", 6, caps=False)
        ff.lathe([(0, -.050), (.0115, -.045), (.0178, -.030), (.0155, -.015), (.0080, -.001)], (q.x, q.y - .018, q.z), "fairy", 6, caps=False)
r.light((0, 3.1, 4.7), "#ffdbe6", 3.4, 9, bulb=.6)
r.light((-2.4, 2.0, 3.0), "#e8c8ff", 2.0, 7, bulb=.5)

# -- a dressing table ----------------------------------------------------------------------------------------------------------

vx, vz, vy = along(plan[VANITY], plan[VANITY + 1], math.dist(plan[VANITY], plan[VANITY + 1]) / 2, .56)
va = r.part("vanity", (vx, 0, vz), (0, vy, 0), solid=True, touch=dict(sounds=["wood_2", "tink_1"], volume=.35))
def bowed(w, d, n=28):
    """The outline of the top from the front: straight at the back, and out and in again along the front."""
    front = [(w / 2 * (1 - 2 * k / n), d / 2 - .035 * math.cos(2 * math.pi * k / n) + .010) for k in range(n + 1)]
    return [(-w / 2, -d / 2), (w / 2, -d / 2), *front]
def slab(p, w, d, steps, mat):
    """An outline carried up through steps of (how much smaller, height)."""
    n = len(bowed(w, d))
    pts = [(x, y, z) for q, y in steps for x, z in bowed(w - 2 * q, d - 2 * q)]
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(steps) - 1) for k in range(n)]
    faces += [tuple(range(n)), tuple((len(steps) - 1) * n + k for k in range(n))[::-1]]
    mesh(p, pts, faces, mat, cols=[rgb("#f3e4f4")] * len(pts))
slab(va, 1.18, .50, [(.045, .715), (.030, .722), (.022, .736), (.004, .742), (0, .750), (0, .760), (.006, .768), (.014, .770)], "icing")
slab(va, 1.06, .40, [(0, .585), (0, .72)], "icing")
sweep_ = [(x, .592, z + .004) for x, z in bowed(1.06, .40)[2:] if abs(x) < .47]      # from leg to leg
va.tube(sweep_, .007, "gold", seg=6)
for k, (x, w) in enumerate(((-.303, .262), (0, .306), (.303, .262))):
    # Drawers, each with a panel and a knob.
    front = lambda q: .2 - .035 * math.cos(2 * math.pi * (.5 - q / 1.06)) + .010
    pts = []
    for inset, out in ((0, -.004), (0, .010), (.006, .014), (.022, .014), (.028, .009)):
        for u, v in [(-1 + 2 * j / 6, -1) for j in range(6)] + [(1, -1), (1, 1)] + [(1 - 2 * j / 6, 1) for j in range(1, 6)] + [(-1, 1)]:
            q = x + u * (w / 2 - inset)
            pts.append((q, .655 + v * (.047 - inset), front(q) + out))
    n = len(pts) // 5
    mesh(va, pts, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(4) for i in range(n)] + [tuple(4 * n + i for i in range(n))], "icing", cols=[rgb("#ffb9d0")] * len(pts))
    va.lathe([(.007, 0), (.006, .010), (.014, .016), (.016, .024), (.011, .031), (0, .033)], (x, .655, front(x) + .008), "gold", 14, (90, 0, 0), caps=False)
for x in (-1, 1):
    for z in (-1, 1):
        # Out at the knee, in at the ankle, and a small foot.
        out = lambda q: (x * (.485 + q), z * (.150 + q * .8))
        line = [(out(-.005), .66), (out(.028), .55), (out(.022), .40), (out(-.012), .20), (out(-.016), .09), (out(.012), .022)]
        limb(va, [(q[0], y, q[1]) for q, y in line], [.038, .040, .027, .017, .016, .026], "icing", seg=8, steps=3, tip=False, colour=lambda *_: "#f3e4f4")
        q = out(.014)
        va.lathe([(.024, 0), (.030, .008), (.028, .022), (.016, .032)], (q[0], 0, q[1]), "gold", 14, caps=False)
GLASS = 1.275
hoop(va, (0, GLASS, -.165), .420, .027, "gold", 96, (90, 0, 0), 6, lobes=24)
hoop(va, (0, GLASS, -.153), .400, .008, "pearl", 48, (90, 0, 0), 4)
va.lathe([(.41, 0), (0, .001)], (0, GLASS, -.158), "looking_glass", 48, (90, 0, 0), caps=False, uv="box")
va.lathe([(0, 0), (.412, .001)], (0, GLASS, -.169), "moonstone", 32, (90, 0, 0), caps=False, uv="box")
for x in (-1, 1):
    va.lathe([(.045, 0), (.047, .010), (.020, .022), (.014, .05), (.021, .085), (.012, .13), (.011, .40), (.018, .44), (.018, .56), (.010, .58), (.019, .60), (.014, .625), (0, .635)], (x * .478, .770, -.165), "gold", 14, caps=False)
    va.lathe([(.009, 0), (.009, .05), (.020, .055), (.022, .066), (.014, .076), (0, .078)], (x * .43, GLASS, -.165), "gold", 12, (0, 0, -x * 90), caps=False)
va.lathe([(.034, -.008), (.036, .004), (.017, .012), (.012, .026), (.020, .036), (.010, .044)], (0, GLASS + .440, -.165), "gold", 16, caps=False)
star(va, (0, GLASS + .536, -.165), (0, 0, 0), .095, "star_glow", fine=True)
# What is on it: scent, pearls in a dish, a brush, a box with a rabbit on the lid.
Y = .770


def cut_glass(p, m, rows, mat, n=10):
    """Rows of (radius, height), ground flat: turned half a side is another row of facets, so they meet in points as they do on a stopper."""
    pts, faces = [], []
    for q, y, turned in rows:
        pts += [m @ Vector((math.cos(math.tau * (k + turned / 2) / n) * q, y, math.sin(math.tau * (k + turned / 2) / n) * q)) for k in range(n)]
    for j in range(len(rows) - 1):
        a, b, by = j * n, (j + 1) * n, rows[j + 1][2] - rows[j][2]
        for k in range(n):
            i = (k + 1) % n
            if by == 0:
                faces.append((a + k, b + k, b + i, a + i))
            elif by > 0:
                faces += [(a + k, b + k, a + i), (b + k, b + i, a + i)]
            else:
                faces += [(a + k, b + k, b + i), (a + k, b + i, a + i)]
    faces += [tuple(range(n)), tuple(range(len(pts) - n, len(pts)))[::-1]]
    return mesh(p, pts, faces, mat, smooth=False)


def scent_top(p, at, rot, w, h_, mat):
    """The collar, beaded, and the stopper that is ground to fit it. Nought is where they sit on the neck."""
    p.lathe([(w * .36, 0), (w * .45, h_ * .012), (w * .45, h_ * .028), (w * .39, h_ * .038), (w * .39, h_ * .066), (w * .47, h_ * .080), (w * .47, h_ * .100), (w * .30, h_ * .118), (w * .18, h_ * .135)], at, "gold", 16, rot, caps=False)
    q = w * .50
    cut_glass(p, place(at, rot) @ Matrix.Translation((0, h_ * .13, 0)), [(q * .34, 0, 0), (q * .52, q * .16, 0), (q * 1.0, q * .74, 1), (q * 1.0, q * .92, 1), (q * .78, q * 1.42, 0), (q * .44, q * 1.72, 1)], mat, 8)


own = random.Random(108)
r.mat("spilt", shader="Glass", colour="#ff9ac0", alpha=.30, gloss=.98)
for x, z, h_, w, m_ in ((-.44, .03, .125, .030, "scent"), (-.35, -.06, .095, .036, "crystal"), (-.375, .095, .070, .026, "scent")):
    # Each comes to bits by itself, and all of them have been breathed in at length by whoever did it.
    at = tuple(place((vx, 0, vz), (0, vy, 0)) @ Vector((x, Y, z)))
    gone = f"scent_bottle_broken_{int(h_ * 1000)}"
    sb = r.part("scent_bottle", at, (0, vy, 0), shatter=dict(of="glass", broken=gone, open=True, shardcolour="#ff9ac0" if m_ == "scent" else "#d9f4ff"), loose=True)
    if m_ == "scent":  # what is left in it, seen through the glass
        cut_glass(sb, Matrix(), [(w * .76, .0075, 0), (w * .88, .0115, 0), (w * .90, h_ * (.30 + .10 * (h_ > .1)), 0)], m_)
    cut_glass(sb, Matrix(), [(w * .84, 0, 0), (w * 1.0, .0045, 0), (w * 1.05, h_ * .12, 0), (w * 1.05, h_ * .40, 0), (w * .98, h_ * .55, 1), (w * .70, h_ * .68, 0), (w * .36, h_ * .74, 1), (w * .36, h_ * .82, 1)], m_)
    scent_top(sb, (0, h_ * .80, 0), (0, 0, 0), w, h_, "crystal" if m_ == "scent" else "gold")
    bb = r.part(gone, at, (0, vy, 0), loose=True)
    n = 10
    rows = [[(0, .0028)] * n, [(w * .80, .003)] * n, [(w * 1.0, .0075)] * n, [(w * (1.0 + .04 * q), h_ * (.10 + .22 * q)) for q in (own.random() * (1 if k % 2 else .35) for k in range(n))]]
    pts = [(math.cos(-math.tau * k / n) * q, y + .0045, math.sin(-math.tau * k / n) * q) for row in rows for k, (q, y) in enumerate(row)]
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(3) for k in range(n)]
    mesh(bb, pts + [(a * 1.03, b - .0030, c * 1.03) for a, b, c in pts], faces + [tuple(i + len(pts) for i in q[::-1]) for q in faces], m_, smooth=False)
    bb.lathe([(w * 1.7, 0), (w * 1.55, .0012), (0, .0013)], (w * .25, .0004, w * .2), "spilt", 18, caps=False, wobble=.22)
    slivers(bb, (w * .3, .002, w * .4), (w * 1.6, w * 1.2), 6, m_, own, w * .55, .0016)
    scent_top(bb, (w * 1.75, w * .50, -w * .3), (0, 40, 84), w, h_, "crystal" if m_ == "scent" else "gold")
va.lathe([(.030, 0), (.034, .006), (.062, .020), (.068, .026), (.064, .027), (.040, .014), (0, .011)], (.20, Y, .10), "icing", 28, colour="#ffd6e6")
# A string of pearls, let down into it in a coil, with the end of it over the edge.
run = [(.014 + .0125 * t / math.tau, t) for t in (k * .25 for k in range(62))]
run = [(math.cos(t) * q, .0148 + .0034 * (q / .04) + .012 * ease((q - .038) / .024), math.sin(t) * q) for q, t in run if q < .044]
a = .25 * (len(run) - 1)
run += [(math.cos(a + g) * q, y, math.sin(a + g) * q) for q, y, g in ((.054, .0255, .14), (.063, .0325, .22), (.070, .0290, .27), (.0745, .0170, .31), (.080, .0060, .38), (.090, .0040, .52), (.099, .0040, .72), (.101, .0040, .95))]
line_, _ = spline(run, 0, 6)
gone_ = 0
for p0, p1 in zip([line_[0], *line_], line_):
    gone_ += (p1 - p0).length
    if gone_ > .0080 or p1 == line_[0]:
        gone_ = 0
        va.ball(.0039, (.20 + p1.x, Y + p1.y, .10 + p1.z), "pearl", seg=5)
va.lathe([(.058, 0), (.060, .006), (.060, .052), (.063, .056), (.063, .064), (.050, .078), (.020, .086), (0, .087)], (.43, Y, .0), "icing", 28, colour="#d8c6fa")
hoop(va, (.43, Y + .055, 0), .0615, .003, "gold", 28)
rabbit(va, (.43, Y + .084, 0), -20, .055, "#ffffff", "up", 360)
# The brush, on its back: an oval head with a cushion of rubber let into it, and pins in rows.
br = place((-.085, Y, .125), (0, 72, 0))
half = lambda z: max(.0085, .0400 * math.sqrt(max(0, 1 - (z / .0585) ** 2))) if z < .058 else .0080 + .0042 * math.sin(math.pi * min(1, (z - .058) / .112)) ** 1.5
rows = []
for z in (-.0580, -.0565, -.053, -.047, -.038, -.026, -.012, .004, .020, .034, .045, .052, .058, .068, .085, .105, .125, .145, .158, .166, .1695):
    end = math.sqrt(max(.03, 1 - max(0, (z - .158) / .0118) ** 2))
    wide_ = (half(z) if z > -.0575 else .010) * end
    thick_ = min(.0066 if z < .05 else .0062, wide_) * end
    rows.append([(math.cos(math.tau * k / 12) * wide_, .0068 + math.sin(math.tau * k / 12) * thick_, z) for k in range(12)])
rings(va, rows, "icing", br, cols=[rgb("#ff9dbb")] * (12 * len(rows)), soft_to=70)
va.ball(1, tuple(br @ Vector((0, .0118, -.003))), "icing", (.0315, .0062, .0455), 16, (0, 72, 0), colour="#fff0e4")
hoop(va, tuple(br @ Vector((0, .0068, .064))), .0086, .0016, "gold", 14, (90, 72, 0), 4)
for i in range(-3, 4):
    for j in range(-5, 5):
        x, z = i * .0084, -.003 + (j + .5 * (i % 2)) * .0084
        q = (x / .0285) ** 2 + ((z + .003) / .0425) ** 2
        if q < 1:
            foot = br @ Vector((x, .0112 + .0060 * math.sqrt(1 - .82 * q), z))
            va.tube([foot, foot + Vector((x * .10, .0125, 0))], [.0011, .0008], "icing", seg=3, caps=False, colour="#c98aa8")
vm = place((vx, 0, vz), (0, vy, 0))
r.spot("mirror", tuple(vm @ Vector((0, GLASS, -.145))), (0, vy, 0), name="vanity_mirror", size=[.8, .8], round=True, off=True)
st = r.part("pouf", tuple(vm @ Vector((0, 0, .66))), solid=True, lm=0, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
for k in range(4):
    a = k * math.pi / 2 + .7
    st.lathe([(.018, 0), (.026, .010), (.024, .034), (.016, .078)], (math.cos(a) * .165, 0, math.sin(a) * .165), "gold", 14, caps=False)
pleated(st, (0, .045, 0), .250, .385, "#ff9dbb", 16, dish=.10, piping="#fff3e0")
r.spot("seat", tuple(vm @ Vector((0, .45, .66))), (0, vy + 180, 0), name="vanity_pouf")

# -- a pool of something nice, a low table with cake on it --------------------------------------------------------------------------

px, pz = 2.95, 3.25
pool = r.part("dream_pool", (px, 0, pz), solid=True, lm=0)
balls = []
for i in range(40):
    a = i / 40 * 6.283
    balls.append((math.cos(a) * .90, .075, math.sin(a) * .86, .125))
for i in range(11):
    a = i / 11 * 6.283 + .12 * math.sin(i * 5)
    s = .200 + .050 * math.sin(i * 2.2)
    balls.append((math.cos(a) * .95, .11, math.sin(a) * .91, s))
    a += .3
    balls.append((math.cos(a) * 1.0, .20 + .04 * math.sin(i * 3.1), math.sin(a) * .96, s * .56))
cloud(pool, billows(balls, 12, .082, lambda way, at: way.y > .1 or way.dot(Vector((at.x, 0, at.z)).normalized()) > -.3), 4100, .025, "#c9b2f6", floor=0, reach=.18, soften=3, hide=lambda v: v.y < .035 and math.hypot(v.x, v.z) < .77)
pool.lathe([(.90, .105), (.76, .065), (.60, .040), (.40, .028), (0, .024)], (0, 0, 0), "pearl", 40, caps=False, uv="box")
for i in range(9):
    # Pebbles, some of which are stars.
    a, d = i * 2.4, .16 * i ** .6
    q = .034 + .009 * (i % 3)
    if i % 3 == 0:
        star(pool, (math.cos(a) * d, .040, math.sin(a) * d), (90, 50 * i, 0), q * 1.5, "crystal")
    else:
        pool.lathe([(q, -.012), (q * 1.02, .002), (q * .88, .013), (q * .55, .021), (0, .024)], (math.cos(a) * d, .030, math.sin(a) * d), "pearl", 14, (4, 40 * i, 5), scale=(1.2, 1, 1), caps=False)
r.part("dream_water", (px, .17, pz), water=dict(deep=.2, sounds=["comb_0", "splash_1", "comb_3"]), loose=True).lathe([(.80, 0), (0, .001)], (0, 0, 0), "water_dream", 40, caps=False)
for i in range(3):
    fl = r.part("float_star", (px + .34 * math.cos(i * 2.1), .19, pz + .34 * math.sin(i * 2.1)), idle=dict(bob=[.02, .02, .02], spin=[0, 9, 0], period=4 + i), touch=dict(sounds=[f"comb_{i + 2}"], volume=.3, burst="stars", count=4), floats=True)
    star(fl, (0, 0, 0), (90, 40 * i, 0), .085, "star_glow", fat=.36, fine=True, seam="#e8a45c")
r.spot("bits", (px, .5, pz), of="bubbles", size=[1, .5, 1], rate=2)

tx, tz, TABLE = .35, 7.0, .3925
tb = r.part("tea_table", (tx, 0, tz), solid=True, touch=dict(sounds=["wood_0", "wood_2"], volume=.35))
tb.lathe([(.200, 0), (.225, .008), (.225, .022), (.17, .042), (.085, .060), (.052, .085), (.045, .12), (.062, .165), (.070, .20), (.050, .245), (.045, .28), (.075, .315), (.16, .345), (.22, .355)], (0, 0, 0), "icing", 32, colour="#f3e4f4")
hoop(tb, (0, .024, 0), .222, .007, "gold", 36, seg=4)
hoop(tb, (0, .245, 0), .052, .008, "gold", 20, seg=5)
def flower_(a):
    return .515 + .032 * abs(math.cos(a * 4)) ** .8
# Turned and then carved: a lip round the top that stops a cup, a step with gold in it, a round nose, and a hollow under that.
steps, n = [(.90, .3520), (.962, .3565), (.974, .3640), (.992, .3670), (1.004, .3750), (.998, .3825), (.980, .3860), (.978, .3930), (.968, .3970), (.953, .3978), (.936, .3950), (.915, .3925)], 72
pts = [(math.cos(k / n * 6.2832) * flower_(k / n * 6.2832) * q, y, math.sin(k / n * 6.2832) * flower_(k / n * 6.2832) * q) for q, y in steps for k in range(n)] + [(0, .3925, 0), (0, .352, 0)]
faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(steps) - 1) for k in range(n)]
faces += [((len(steps) - 1) * n + k, len(pts) - 2, (len(steps) - 1) * n + (k + 1) % n) for k in range(n)] + [((k + 1) % n, len(pts) - 1, k) for k in range(n)]
mesh(tb, pts, faces, "icing", cols=[mix("#f3e4f4", "#c9aede", .45 * ease(1 - abs(y - .3625) / .005)) for _, y in steps for _ in range(n)] + [rgb("#f3e4f4")] * 2, soft_to=50)
# A gold line let into the top.
hoop(tb, (0, TABLE - .0008, 0), .30, .0022, "gold", 64, seg=4)
tb.tube([(math.cos(k / n * 6.2832) * flower_(k / n * 6.2832) * .983, .3872, math.sin(k / n * 6.2832) * flower_(k / n * 6.2832) * .983) for k in range(n + 1)], .0036, "gold", seg=4, caps=False, _smooth=True)
# A fan, of paper on split cane. What is on it: Art/rooms/CerisMoon/make_textures.py, fan.
r.mat("fan_paper", "#ffffff", tex="fan_x", relief=False, gloss=.14, wrap=.6)
fan = r.part("paper_fan", (tx + .30, TABLE + .0095, tz - .16), (90, 62, 0), grab=dict(name="Fan", mass=.08, tags_out=["Wind"], tip=[0, .24, .06], radius=.16, sounds=["cloth_1"], volume=.3, home_after=60), loose=True, turned=True)
on_paper = lambda q: (.5 + q[0] / .27, (q[1] - .11) / .27)
cane = lambda q: (.065 + q[0] * 3.6, .006 + (q[1] + .012) * .60)
edge_ = [(math.cos(a) * .125 * (1 - .05 * math.cos(2 * a)), .245 + math.sin(a) * .115) for a in (math.radians(-46 + 272 * k / 44) for k in range(45))]
foot_ = [(-edge_[0][0] + 2 * edge_[0][0] * k / 14, .1445 + (edge_[0][1] - .1445) * (2 * k / 14 - 1) ** 2) for k in range(1, 14)]
rim_ = edge_ + foot_
for s in (-1, 1):
    fan.mesh([(x, y, s * .0010) for x, y in rim_] + [(0, .245, s * .0010)], [(k, (k + 1) % len(rim_), len(rim_))[::s] for k in range(len(rim_))], "fan_paper", closed=False, uv_all=on_paper)
# Its edge is bound with a strip of the same paper.
fan.tube([(x, y, 0) for x, y in rim_ + rim_[:1]], .0021, "fan_paper", seg=4, _smooth=True, uv_all=lambda q: (.955, .62), colour="#ffb9d2")
# The cane is split as far down as the bow, which spreads what it was split into.
for k in range(-9, 10):
    a = k * .094
    far_ = min(((x, y) for x, y in foot_), key=lambda q: abs(math.atan2(q[0], q[1] - .096) - a))
    fan.tube([(math.sin(k / 10) * .0062, .110, 0), (far_[0] * .97, far_[1] + .002, 0)], [.0009, .0008], "fan_paper", seg=3, caps=False, uv_all=cane)
fan.curve([(-.0790, .1580, 0), (-.045, .1390, 0), (0, .1270, 0), (.045, .1390, 0), (.0790, .1580, 0)], .0021, "fan_paper", seg=7, steps=5, ends="round", uv_all=lambda q: (.02 + abs(q[1] - .12) * 2.4, .02 + abs(q[0]) * 1.1), colour="#e2b98c")
fan.lathe([(.0060, -.0120), (.0086, -.0112), (.0100, -.0085), (.0102, .0200), (.0098, .0520), (.0103, .0545), (.0103, .0565), (.0097, .0590), (.0092, .0900), (.0096, .1100), (.0088, .1190), (.0070, .1240)], (0, 0, 0), "fan_paper", 18, scale=(1, 1, .46), uv_all=cane, colour=lambda q: mix("#ffffff", "#a5764a", max(0, 1 - abs(q[1] - .0555) / .0014) * .8))
# Wound with thread where the splitting stops.
for k in range(5):
    fan.lathe([(.0089, -.0011), (.0099, 0), (.0089, .0011)], (0, .1115 + .0021 * k, 0), "fan_paper", 16, caps=False, scale=(1, 1, .50), uv_all=lambda q: (.955, .62), colour="#ff8fb2")


def saucer(p, wide, colour="#fff8f4"):
    p.lathe([(wide * .52, 0), (wide * .56, .004), (wide * .62, .005), (wide * .97, .015), (wide * .985, .0163), (wide * .66, .010), (wide * .55, .0075), (0, .0075)], (0, 0, 0), "icing", 32, colour=colour)
    # The gold is the edge itself: it does not lie on one.
    hoop(p, (0, .0168, 0), wide * .990, .0030, "gold", 48, seg=4)


def cake(p, left=1.0):
    """Sponge and cream in layers, icing that has run a little, and strawberries. left= how much of it there still is."""
    base, wide, n = .0085, .098, 64
    count = round(n * left)
    span = lambda k: k / n * 6.2832 - (.5 if left < 1 else 0)
    whole = left == 1
    m = count + (not whole)
    # Cream between the layers has been pressed out a little by what is on it.
    bands = [(0, .020, "#f3cb8b"), (.020, .027, "#fff6ee"), (.027, .047, "#f3cb8b"), (.047, .054, "#ff9db8"), (.054, .070, "#f3cb8b")]
    for y0, y1, c in bands:
        cream = c not in ("#f3cb8b",)
        rows = ((y0, 1), ((y0 + y1) / 2, 1.022), (y1, 1)) if cream else ((y0, .985 if y0 == 0 else 1), (y0 + .004, 1), (y1, 1))
        pts = [(math.cos(span(k)) * wide * q, base + y, math.sin(span(k)) * wide * q) for y, q in rows for k in range(m)]
        faces = [(j * m + k, (j + 1) * m + k, (j + 1) * m + (k + 1) % m, j * m + (k + 1) % m) for j in (0, 1) for k in range(count)]
        mesh(p, pts, faces, "icing" if cream else "sponge", cols=[mix(c, "#c98a4c", 0 if cream else .22 * (y == 0)) for y, _ in rows for k in range(m)], soft_to=180)
        if not whole:
            # Where the knife went it is all crumb: open, with holes in it that are darker inside. The cream has come out a little.
            along_, out_ = Vector((math.cos(span(0)), 0, math.sin(span(0)))), Vector((math.sin(span(0)), 0, -math.cos(span(0))))
            nu, nv, pts, cols = (24, 2) if cream else (38, 4), None, [], []
            nu, nv = nu
            for j in range(nv + 1):
                for i in range(nu + 1):
                    u, v = 2 * i / nu - 1, j / nv
                    inside = 0 < i < nu and 0 < j < nv
                    x, y = u * wide, y0 + (y1 - y0) * v
                    if cream:
                        d, tone = (.0022 + .0010 * noise.noise(Vector((x * 70, y0 * 90, 2)))) * (j == 1), 0
                    else:
                        x, y = x + inside * .0014 * noise.noise(Vector((x * 400, y * 400, 1))), y + inside * .0010 * noise.noise(Vector((x * 400, y * 400, 7)))
                        hole = ease((noise.noise(Vector((x * 210, y * 260, 4))) - .12) * 4)
                        d, tone = inside * (.0009 * noise.noise(Vector((x * 330, y * 330, 9))) - .0030 * hole), .75 * hole
                    pts.append(along_ * (x * (1 if inside or cream else .998)) + out_ * d + Vector((0, base + y, 0)))
                    cols.append(rgb(c) if cream else mix(mix("#ffe7b4", "#f6cf8e", .5 + noise.noise(Vector((x * 90, y * 90, 3)))), "#c5823f", tone))
            quads = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
            mesh(p, pts, fronts(pts, quads, out_), "icing" if cream else "sponge", cols=cols, soft_to=60)
            if c == "#ff9db8":  # and there are strawberries in it, cut through
                for k in range(5):
                    mid_, w_ = along_ * (wide * (-.74 + .37 * k + .05 * math.sin(k * 2.6))) + Vector((0, base + (y0 + y1) / 2, 0)), .0105 + .0020 * math.sin(k * 1.9)
                    pts, cols = [mid_ + out_ * .0040], [rgb("#ffe2dc")]
                    for q, d, tone in ((.45, .0040, "#ff9c98"), (.85, .0037, "#f0384c"), (1, .0012, "#d3122f")):
                        for i in range(12):
                            b = math.tau * i / 12
                            pts.append(mid_ + along_ * (math.cos(b) * w_ * q) + Vector((0, math.sin(b) * .0046 * q, 0)) + out_ * d)
                            cols.append(rgb(tone))
                    mesh(p, pts, fronts(pts, [(0, 1 + i, 1 + (i + 1) % 12) for i in range(12)] + [(1 + j * 12 + i, 13 + j * 12 + i, 13 + j * 12 + (i + 1) % 12, 1 + j * 12 + (i + 1) % 12) for j in (0, 1) for i in range(12)], out_), "berry", cols=cols, soft_to=180)
    # Icing: over the top, and down the side in runs a finger apart, no two as long, each round at its end and fattest there.
    runs = []
    for k in range(12):
        mid, half_ = (k + .09 * math.sin(k * 2.7)) / 12 * math.tau, .175 + .025 * math.sin(k * 1.9 + 1)
        runs += [(mid + half_ * u, (1 - u * u) ** .40 * (.55 + .45 * math.sin(k * 2.2 + .6)), 1 - u ** 4) for u in (-1, -.97, -.84, -.48, 0, .48, .84, .97, 1)]
    if not whole:
        cut = [q for q in runs if span(0) + .01 < q[0] < span(count) - .01 or span(0) + .01 < q[0] - math.tau < span(count) - .01]
        cut = sorted((q[0] - math.tau if q[0] > span(count) else q[0], *q[1:]) for q in cut)
        runs = [(span(0), .1, 0), *cut, (span(count), .1, 0)]
    rows = [(1.006, 0), (1.036, .0010), (1.050, .0065), (1.038, .0150), (1.034, None), (1.018, None), (.95, None), (.5, None)]
    high = {4: .0685, 5: .0765, 6: .0815, 7: .083}
    count, m, pts = len(runs) - (not whole), len(runs), []
    for j, (q, up) in enumerate(rows):
        for a, long, mid in runs:
            foot, d = .0580 - .0060 * mid - .0310 * max(0, long), q + {0: 0, 1: .010, 2: .020, 3: .012}.get(j, 0) * mid
            pts.append((math.cos(a) * wide * d, base + (min(foot + up, .0670) if j < 4 else high[j]), math.sin(a) * wide * d))
    pts.append((0, base + .083, 0))
    faces = [(j * m + k, (j + 1) * m + k, (j + 1) * m + (k + 1) % m, j * m + (k + 1) % m) for j in range(len(rows) - 1) for k in range(count)] + [((len(rows) - 1) * m + k, len(pts) - 1, (len(rows) - 1) * m + (k + 1) % m) for k in range(count)]
    mesh(p, pts, faces, "icing", cols=[rgb("#fff0f4")] * len(pts), soft_to=180)
    if not whole:
        for a, flip in ((runs[0][0], 0), (runs[-1][0], 1)):
            q = [(0, base + .070, 0), (math.cos(a) * wide * 1.03, base + .070, math.sin(a) * wide * 1.03), (math.cos(a) * wide * .95, base + .0815, math.sin(a) * wide * .95), (0, base + .083, 0)]
            mesh(p, q, [(0, 1, 2, 3)[::1 if flip else -1]], "icing", cols=[rgb("#fff0f4")] * 4)
    # Round the foot a row of shells, each piped on to the tail of the last.
    for k in range(24):
        a = (k + .5) / 24 * math.tau - (.5 if not whole else 0)
        if k >= 24 * left:
            continue
        way, out_ = Vector((-math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, math.sin(a)))
        c, pts = out_ * (wide + .0050) + Vector((0, base + .0062, 0)), []
        for t_, q, up in ((-.0098, .0040, -.001), (-.0050, .0086, .0010), (.0040, .0072, -.0004), (.0126, .0026, -.0034)):
            for i in range(8):
                b = math.tau * i / 8
                q_ = q * (1 if i % 2 else .74)
                pts.append(c + way * t_ + out_ * (math.cos(b) * q_) + Vector((0, max(-.0060, up + math.sin(b) * q_), 0)))
        mesh(p, pts, [(j * 8 + i, (j + 1) * 8 + i, (j + 1) * 8 + (i + 1) % 8, j * 8 + (i + 1) % 8)[::-1] for j in range(3) for i in range(8)] + [tuple(range(8)), tuple(24 + i for i in range(8))[::-1]], "icing", cols=[rgb("#fffaf6")] * 32, soft_to=80)
    for k in range(8):
        a = (k + .5) / 8 * 6.2832 - (.5 if not whole else 0)
        if k >= 8 * left:
            continue
        x, z = math.cos(a) * wide * .74, math.sin(a) * wide * .74
        # Cream from a star nozzle, turned as it was let go, and a strawberry sat in it.
        pts, rows = [], ((.0165, .0805, 0), (.0205, .0838, .25), (.0205, .0868, .55), (.0165, .0895, .9), (.0165, .0912, 1.2), (.0110, .0938, 1.6))
        for q, y, twist in rows:
            for j in range(14):
                b = j / 14 * math.tau + twist
                pts.append((x + math.cos(b) * q * (1 if j % 2 else .74), base + y, z + math.sin(b) * q * (1 if j % 2 else .74)))
        mesh(p, pts, [(j * 14 + i, (j + 1) * 14 + i, (j + 1) * 14 + (i + 1) % 14, j * 14 + (i + 1) % 14) for j in range(5) for i in range(14)], "icing", soft_to=70)
        berry = [(.0085, .0905), (.0128, .0945), (.0137, .0990), (.0122, .1050), (.0090, .1110), (.0050, .1155), (0, .1175)]
        lean = Matrix.Translation((x, base + .09, z)) @ rotation((6 * math.sin(k * 2.3), k * 77, 6 * math.cos(k * 1.7))) @ Matrix.Translation((0, -.09, 0))
        pts = [lean @ Vector((math.cos(j / 14 * math.tau) * q, y, math.sin(j / 14 * math.tau) * q)) for q, y in berry[:-1] for j in range(14)] + [lean @ Vector((0, berry[-1][1], 0))]
        faces = [(i * 14 + j, (i + 1) * 14 + j, (i + 1) * 14 + (j + 1) % 14, i * 14 + (j + 1) % 14) for i in range(5) for j in range(14)] + [(70 + j, 84, 70 + (j + 1) % 14) for j in range(14)]
        mesh(p, pts, faces, "berry", cols=[mix("#ff8a80", "#e8173f", ease((y - .092) / .010)) for q, y in berry[:-1] for j in range(14)] + [rgb("#e0123a")], soft_to=180)
        # Its seeds, each in a dimple that is only a darker red.
        for i, (q, y, slope) in enumerate(((.0133, .0968, .1), (.0131, .1020, -.35), (.0107, .1078, -.52), (.0072, .1128, -.75))):
            for j in range((7, 7, 6, 4)[i]):
                b = (j + .5 * (i % 2)) / (7, 7, 6, 4)[i] * math.tau
                out, side = Vector((math.cos(b), 0, math.sin(b))), Vector((-math.sin(b), 0, math.cos(b)))
                up = Vector((out.x * slope, 1, out.z * slope)).normalized()
                c = Vector((out.x * q, y, out.z * q)) + out * .00045
                pts = [lean @ (c + side * u * .00062 + up * v * .00115) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))]
                mesh(p, pts, fronts(pts, [(0, 1, 2, 3)], lean.to_3x3() @ out), "berry", cols=[rgb("#ffd98a")] * 4)


for name, left in (("cake", 1.0), ("cake_half", .5)):
    p = r.part(name, (tx - .16, TABLE, tz - .08), **(dict(edible=dict(stages=["cake_half", "cake_gone"], returns=30, name="Cake", bite="bite")) if name == "cake" else dict(loose=True)))
    saucer(p, .15)
    cake(p, left)
p = r.part("cake_gone", (tx - .16, TABLE, tz - .08), loose=True)
saucer(p, .15)
for k in range(9):
    p.ball(.0022 + .0012 * (k % 3), (math.cos(k * 2.4) * .021 * k ** .5, .0085, math.sin(k * 2.4) * .021 * k ** .5), "cotton", (1, .7, 1), 8, colour="#f7cf8c")


def teacup(p, colour, drink=None, yaw=0):
    """Rounder than a mug, with a handle that a rabbit could manage."""
    stain = colour if drink else lambda c: mix(colour, mix(colour, "#8a5230", .55), ease(1.2 - abs(c.y - .0545) / .0035) * ease((.0425 - c.xz.length) / .002))
    # A foot ring that it stands on, a wall as thick as a pencil lead is, and a rolled lip; the lip is what is gilded.
    p.lathe([(.0150, .0022), (.0178, .0004), (.0208, 0), (.0226, .0022), (.0214, .0072), (.0262, .0102), (.0345, .0190), (.0405, .0340), (.0434, .0510), (.0450, .0626)], (0, 0, 0), "icing", 36, colour=colour, caps=False)
    p.lathe([(.0450, .0626), (.0456, .0642), (.0450, .0664), (.0437, .0669), (.0423, .0659), (.0417, .0638)], (0, 0, 0), "gold", 36, caps=False)
    p.lathe([(.0417, .0638), (.0403, .0520), (.0380, .0385), (.0325, .0235), (.0215, .0148), (0, .0126)], (0, 0, 0), "icing", 36, colour=stain, caps=False)
    p.lathe([(.0150, .0022), (0, .0030)][::-1], (0, 0, 0), "icing", 20, colour=colour, caps=False)
    a = math.radians(yaw)
    p.curve([(math.sin(a) * q, y, math.cos(a) * q) for q, y in ((.0420, .0510), (.0500, .0555), (.0600, .0545), (.0665, .0460), (.0640, .0345), (.0540, .0265), (.0350, .0225))], [.0050, .0042, .0039, .0038, .0038, .0040, .0050], "icing", seg=8, steps=2, colour=colour, caps=False)
    if drink:
        # Milk that was poured in and stirred once, and marshmallows that have begun to go.
        rows, n = (.0406, .0330, .0245, .0140), 36
        pts = [Vector((0, .0546, 0))] + [Vector((math.cos(math.tau * k / n) * q, .0546, math.sin(math.tau * k / n) * q)) for q in rows for k in range(n)]
        milk = lambda q, b: mix(drink, "#fbe9cf", .75 * ease(math.sin(2 * b + q * 260) * 1.2 - .1) * ease((.040 - q) / .008))
        cols = [mix(drink, "#fbe9cf", .5)] + [mix(milk(q, math.tau * k / n), "#8a5230", .5 * (q > .0402)) for q in rows for k in range(n)]
        faces = [(1 + j * n + k, 1 + (j + 1) * n + k, 1 + (j + 1) * n + (k + 1) % n, 1 + j * n + (k + 1) % n) for j in range(len(rows) - 1) for k in range(n)]
        faces += [(1 + (len(rows) - 1) * n + k, 0, 1 + (len(rows) - 1) * n + (k + 1) % n) for k in range(n)]
        mesh(p, pts, fronts(pts, faces, Vector((0, 1, 0))), "icing", cols=cols)
        for k in range(6):
            q = .012 + .0035 * k
            p.lathe([(.0056, -.0020), (.0057, .0020), (.0046, .0034), (0, .0037)], (math.cos(k * 2.4) * q, .0550, math.sin(k * 2.4) * q), "icing", 10, (9 * math.sin(k * 2), 0, 11 * math.cos(k * 3)), caps=False, colour=("#fff6ea", "#ffd3e2", "#fff6ea")[k % 3])
    else:  # the last of it, in the bottom
        p.lathe([(.0165, .0149), (0, .0149)], (.0012, 0, .0008), "icing", 16, colour="#c08a5e", caps=False, wobble=.12)


for i, (dx, dz) in enumerate(((.10, -.24), (.18, .20))):
    colour, tail = ("#ff9dbb", "#cdb8f2")[i], "" if i == 0 else "_2"
    p = r.part("milk_tea", (tx + dx, TABLE, tz + dz), edible=dict(drink=True, hot=True, stages=["milk_tea_dry" + tail], returns=25, name="Milk tea"))
    teacup(p, colour, "#d9a878", 50 + 90 * i)
    teacup(r.part("milk_tea_dry", (tx + dx, TABLE, tz + dz), loose=True), colour, None, 50 + 90 * i)
for i, (x, z, c, y) in enumerate(((-.50, 7.60, "#cdb8f2", 140), (1.12, 7.72, "#b9efdd", 215), (.35, 5.95, "#ffe9b8", 0))):
    p = r.part("floor_cushion", (x, 0, z), solid=True, touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
    pleated(p, (0, 0, 0), .33, .15, c, 15, dish=.22, piping="#ffffff")
    r.spot("seat", (x, .16, z), (0, y, 0), name="floor_cushion")

# Rugs like clouds, that light up underfoot.
for i, (x, z, s, c) in enumerate(((-.62, 2.95, .60, "#ff91af"), (.72, 3.32, .66, "#c9b2f0"), (-.30, 4.32, .72, "#a9dcff"), (1.10, 4.72, .54, "#ffd9a0"), (-1.52, 3.95, .50, "#b4ecd9"))):
    p = r.part("cloud_step", (x, .002, z), flash=dict(colour=c, power=.7, fade=2.4, sounds=[f"comb_{i}"], volume=.3, tags=["Foot", "Hand", "Finger"], size=[s * 1.7, .3, s * 1.5]), loose=True)
    # The outline is the furthest edge of a ring of circles, and each of them is a billow, with a parting shorn between it and the next that runs out towards the middle.
    humps = [(math.cos(k / 7 * 6.283 + i) * s * .50, math.sin(k / 7 * 6.283 + i) * s * .40, s * (.36 + .06 * math.sin(k * 2.3 + i))) for k in range(7)]
    n = 84
    def edge(a):
        best = 0
        for hx, hz, q in humps:
            along_, off = hx * math.cos(a) + hz * math.sin(a), hx * math.sin(a) - hz * math.cos(a)
            if abs(off) < q:
                best = max(best, along_ + math.sqrt(q * q - off * off))
        return best
    def billow(x, z):
        """How deep in a parting a place is: 0 there, 1 on a billow."""
        near = sorted((math.hypot(x - hx, z - hz) / q for hx, hz, q in humps))
        return ease((near[1] - near[0]) / .30)
    out = [edge(k / n * 6.2832) for k in range(n)]
    pts, cols = [], []
    pile = [(1, 0), (1, .013), (.975, .024), (.91, .032), (.80, .034), (.68, .035), (.52, .036)]
    for j, (q, y) in enumerate([*pile, (0, .036)]):
        for k in range(n if q else 1):
            x, z = math.cos(k / n * 6.2832) * out[k] * q, math.sin(k / n * 6.2832) * out[k] * q
            up = 1 - (1 - billow(x, z)) * ease((q - .50) / .34) if j > 1 else 1
            pts.append((x, y - .012 * (1 - up) * min(1, y / .03), z))
            cols.append(mix(mix(c, "#ffffff", .08), mix("#ffffff", c, .20), ease(up * .72 + .28) * (.35 if j < 2 else .75 if j == 2 else 1)))
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(pile) - 1) for k in range(n)] + [((len(pile) - 1) * n + k, len(pts) - 1, (len(pile) - 1) * n + (k + 1) % n) for k in range(n)]
    mesh(p, pts, faces, "rug", cols=cols, soft_to=180)

# Shelves of small rabbits, not one of which is for sale.
COATS = ("#ffffff", "#ffc4d8", "#d3bffc", "#ffe9b4", "#bfeadb")
for i, (seg_i, y) in enumerate(((4, 1.52), (5, 1.95), (13, 1.66))):
    n = math.dist(plan[seg_i], plan[seg_i + 1])
    x, z, yaw = along(plan[seg_i], plan[seg_i + 1], n / 2, .135)
    p = r.part("cloud_shelf", lm=0, touch=dict(sounds=["cloth_1", "cloth_3"], volume=.25, burst="notes", count=2))
    # A cloud with a flat top, thickest somewhere off the middle, with a board let into it.
    balls, own, heavy = [], random.Random(seg_i), (.36, .62, .45)[i]
    for k in range(12):
        t = .13 + .74 * k / 11
        big = .070 + .058 * math.exp(-((t - heavy) / .20) ** 2) + own.uniform(-.012, .012)
        q = along(plan[seg_i], plan[seg_i + 1], n * t, .105 + own.uniform(-.015, .03))
        balls.append((q[0], y + .036 - big, q[1], big))
    face = inward(seg_i)
    cloud(p, billows(balls, seg_i, .040, lambda way, at: way.y < .45 and way.dot(face) > -.2, behind(seg_i)), 1120, .0135, "#ffb6d2", hide=lambda v, wall=behind(seg_i): wall(v) or v.y > y + .024, reach=.10)
    # Its front goes in and out, and its ends are round.
    far = lambda t: .10 + (.135 + .018 * abs(math.sin(t * 60 * math.pi / 15))) * math.sqrt(max(0, 1 - max(0, 1 - min(t, 1 - t) / .085) ** 2))
    ts = [.085 * (1 - math.cos(k / 8 * math.pi / 2)) for k in range(8)]
    ts = ts + [.085 + .83 * k / 36 for k in range(37)] + [1 - t for t in ts[::-1]]
    edge_of = lambda more: [along(plan[seg_i], plan[seg_i + 1], n * .09 + n * .82 * t, far(t) + more)[:2] for t in ts]
    p.prism([along(plan[seg_i], plan[seg_i + 1], n * .09, .003)[:2], *edge_of(0), along(plan[seg_i], plan[seg_i + 1], n * .91, .003)[:2]][::-1], .022, (0, y + .018, 0), "moonstone")
    p.tube([(a, y + .029, b) for a, b in edge_of(.0018)], .0062, "gold", seg=6)
    for k in range(4):
        q = along(plan[seg_i], plan[seg_i + 1], n * (.21 + .19 * k), .125)
        rabbit(p, (q[0], y + .040, q[1]), yaw + rng.uniform(-22, 22), rng.uniform(.165, .215), COATS[(i * 2 + k) % 5], ("up", "lop", "lying", "one", "up", "lying", "lop")[(i * 3 + k) % 7], 760)

# -- one cat bed, and the paperwork -----------------------------------------------------------------------------------------
# It is Nimblecat's, by right of dibs. What had looked like a cat bed was the pool.
r.mat("papers", "#ffffff", tex="papers_x", relief=False, gloss=.12, twosided=True)
r.mat("string_red", "#c2303f", gloss=.15)
r.mat("lacquer_pin", "#e0455a", gloss=.8)
r.mat("bolster", "#cdb9ee", tex="teddy", tile=.34, gloss=.06, wrap=.9)
cat = place((3.10, 0, 7.02), (0, 207, 0))
cb = r.part("cat_bed", tuple(cat @ Vector((0, 0, 0))), (0, 207, 0), solid=True, lm=0, touch=dict(sounds=["cloth_0"], volume=.4, burst="notes", count=2))


def oval(a, k=1):
    """Round the bed: an oblong with its corners worn off."""
    c, s = math.cos(a), math.sin(a)
    q = (abs(c / .37) ** 3 + abs(s / .30) ** 3) ** (-1 / 3) * k
    return c * q, s * q


# The bolster is fat behind, and squashed at the front by going in and out.
rim_n, tube_n = 96, 12
pts, cols = [], []
for i in range(rim_n):
    a = i / rim_n * math.tau
    front = ease((math.sin(a) - .55) / .4) * ease(1.35 - abs(math.cos(a)) * 1.2)
    fat = .088 - .030 * front + .0045 * math.sin(a * 5 + 1) + .004 * noise.noise(Vector((math.cos(a) * 3, 2, math.sin(a) * 3)))
    x, z = oval(a, .80)
    out = Vector((x, 0, z)).normalized()
    pucker = .007 * (1 - abs(math.sin(a * 8))) ** 3
    for j in range(tube_n):
        b = j / tube_n * math.tau
        rad = fat - pucker * (.4 + .6 * max(0, -math.cos(b)))
        y = fat * .92 + math.sin(b) * rad * (1.05 if math.sin(b) > 0 else .92)
        pts.append(Vector((x, max(.002, y), z)) + out * math.cos(b) * rad)
        cols.append(mix("#b49ade", "#f3e9ff", ease(.25 + y / (fat * 2) + .25 * noise.noise(pts[-1] * 14))))
mesh(cb, pts, [(i * tube_n + j, i * tube_n + (j + 1) % tube_n, (i + 1) % rim_n * tube_n + (j + 1) % tube_n, (i + 1) % rim_n * tube_n + j) for i in range(rim_n) for j in range(tube_n)], "bolster", cols=cols, soft_to=180)
# A cushion inside, with the shape of whoever was last in it.
ring_n, round_n = 12, 48
pts, cols = [Vector((0, .043, 0))], [mix("#f3cf8e", "#c98a5a", .5)]
for j in range(1, ring_n):
    for i in range(round_n):
        a, k = i / round_n * math.tau, .84 * j / (ring_n - 1)
        x, z = oval(a, k)
        lain = math.hypot((x - .02) / .19, (z - .01) / .145)
        # Its edge goes down inside the bolster, below where that is fattest.
        y = .058 + .034 * ease(lain - .35) - .070 * ease((k - .47) / .20) + .004 * noise.noise(Vector((x * 16, 0, z * 16)))
        gather = (1 - abs(math.sin(a * 6))) ** 2 * ease(k / .12) * ease((.62 - k) / .25)
        y -= .0085 * gather + .012 * ease(1 - k / .13)
        pts.append(Vector((x, y, z)))
        cols.append(mix(mix("#f3cf8e", "#fff6df", ease(.1 + lain * .7)), "#c98a5a", min(1, .55 * gather + .45 * ease(1 - k / .14))))
faces = [(0, 1 + (i + 1) % round_n, 1 + i) for i in range(round_n)]
faces += [(1 + j * round_n + i, 1 + j * round_n + (i + 1) % round_n, 1 + (j + 1) * round_n + (i + 1) % round_n, 1 + (j + 1) * round_n + i) for j in range(ring_n - 2) for i in range(round_n)]
mesh(cb, pts, faces, "cotton", cols=cols, soft_to=180)
cb.ball(.0125, (0, .0470, 0), "ceri_pink", (1, .45, 1), 12)
# Whose it is, sewn on at the front.
tag = place((0, .062, .303), (-14, 0, 0))
cb.box((.155, .040, .004), tuple(tag @ Vector((0, 0, 0))), "cotton", (-14, 0, 0), bevel=.0015, colour="#fff6e6")
cb.sheet(lambda u, v: tag @ Vector(((.5 - u) * .140, (v - .5) * .031, .0045)), 1, 1, "papers", uv_at=(126 / 1024, 1 - 101 / 1024), uv_scale=(132 / 1024, 31 / 1024))
for x in (-.070, .070):
    cb.ball(.0035, tuple(tag @ Vector((x, 0, .003))), "gold", seg=8)
r.spot("seat", tuple(cat @ Vector((0, .12, 0))), (0, 207, 0), name="cat_bed", text="Curl up (dibs permitting)")
# The deposit.
q = cat @ Vector((-.40, .026, .30))
ms = r.part("toy_mouse", tuple(q), (0, 250, 0), grab=dict(name="Security deposit", free=True, mass=.1, sounds=["toy_2"]), touch=dict(sounds=["toy_0", "toy_2"], volume=.4, burst="notes", count=1))
# Two halves of felt sewn along the back, stuffed until its cheeks are round; ears of one piece, folded at the root.
def mouse_ring(z):
    """Half its width, how high its back is, and how low it hangs, at each place from its tail to its nose."""
    q = max(0, 1 - ((z + .009) / (.030 if z < -.009 else .050)) ** 2) ** (.5 if z < -.009 else .80)
    return .0235 * q, .0235 * q * (1 - .10 * ease((z - .005) / .03)), .0215 * q ** .8


rows, cols = [], []
for z in (-.0388, -.0365, -.031, -.022, -.011, 0, .011, .021, .029, .035, .0390, .0408):
    w, up, low_ = mouse_ring(z)
    for k in range(20):
        b = math.tau * k / 20
        y = math.sin(b) * (up if math.sin(b) > 0 else low_)
        rows.append((math.cos(b) * w, y - .0012 * (abs(math.sin(b) - 1) < .01), z))
        c = mix("#aaa3bd", "#dcd6e6", ease(.5 - y / .036))
        cols.append(mix(c, "#ff9dbb", .55 * ease(1.3 - math.dist((abs(rows[-1][0]), y, z), (.0125, -.002, .022)) / .0085)))
rings(ms, [rows[i:i + 20] for i in range(0, len(rows), 20)], "plush", cols=cols, soft_to=180)
ms.tube([(0, mouse_ring(z)[1] - .0009, z) for z in (-.0365, -.033, -.027, -.020, -.012, -.003, .006, .014, .021, .027, .033)], .0007, "cotton", seg=4, caps=False, _smooth=True, colour="#8f86a6")
for z in (-.031, -.026, -.021, -.016, -.011, -.006, -.001, .004, .009, .014, .019, .024):  # the seam
    y = mouse_ring(z)[1]
    ms.tube([(-.0026, y - .0016, z), (-.0008, y - .0001, z + .0004), (.0008, y - .0001, z + .0008), (.0026, y - .0016, z + .0012)], .00055, "cotton", seg=3, caps=False, colour="#fff0f4")
ms.ball(.0042, (0, .0006, .0412), "ceri_pink", (1.1, .85, .8), 10)
for s in (-1, 1):
    m = place((s * .0125, .0150, .0085), (-16, s * 30, -s * 22))
    front_, back_, cols = [], [], []
    for q in (0, .45, .80, 1):
        for i in range(16 if q else 1):
            a = math.tau * i / 16
            x, y = q * math.cos(a), q * math.sin(a)
            v = m @ Vector((x * .0130 * (1 - .45 * ease(-y)), .0118 + .0128 * y, .0052 * x * x - .0030 * y))
            front_.append(v)
            back_.append(v - m.to_3x3() @ Vector((0, 0, .0020 * (1 - q ** 3))))
            cols.append(mix("#ff9dba", "#c65f86", ease(.75 - q * .5 - y * .6)))
    turns = [(0, 1 + i, 1 + (i + 1) % 16) for i in range(16)] + [(1 + j * 16 + i, 1 + (j + 1) * 16 + i, 1 + (j + 1) * 16 + (i + 1) % 16, 1 + j * 16 + (i + 1) % 16) for j in (0, 1) for i in range(16)]
    mesh(ms, front_, fronts(front_, turns, m.to_3x3() @ Vector((0, 0, 1))), "cotton", cols=cols, soft_to=180)
    mesh(ms, back_, fronts(back_, turns, m.to_3x3() @ Vector((0, 0, -1))), "plush", cols=[rgb("#c4bfd2")] * 49, soft_to=180)
    ms.ball(.0030, (s * .0098, .0088, .0268), "ink", (.8, 1, 1), 10)
    ms.ball(.0009, (s * .0112, .0104, .0286), "white", seg=8)
    for k in range(3):
        ms.tube([(s * .0050, .0004 - .0012 * k, .0375), (s * .0125, .0022 - .0030 * k, .0395 - .001 * k), (s * .0205, .0018 - .0052 * k, .0378 - .002 * k)], [.00055, .00045, .0002], "cotton", seg=3, caps=False, colour="#fff6fa")
# Its tail is a bit of cord, with a knot in the end of it so that it stays a tail.
limb(ms, [(0, -.004, -.034), (.004, -.011, -.047), (.011, -.0165, -.062), (.004, -.0190, -.078), (-.007, -.0195, -.092), (-.002, -.0195, -.106), (.010, -.0195, -.114)], [.0031, .0028, .0026, .0025, .0024, .0023, .0022], "ceri_pink", 9, 5)
ms.ball(.0040, (.0105, -.0180, -.1145), "ceri_pink", (1.2, .9, 1), 10)

# The paper trail, in order, with string.
n = math.dist(plan[WALL], plan[WALL + 1])
trail = r.part("paper_trail", lm=0, touch=dict(sounds=["page_0"], volume=.4, burst="stars", count=2), burn=dict(takes=9, burnt="paper_trail_burnt", flame=1.2, damp=45))
# What fire leaves of a case: whatever was under a pin.
gone = r.part("paper_trail_burnt", lm=0, loose=True)
own = random.Random(6)
pins = []
for k, (u, y, lean) in enumerate(((.20, 1.98, 2.5), (.50, 2.03, -2), (.80, 1.96, 3), (.79, 1.50, -3), (.49, 1.52, 1.5), (.20, 1.50, -1))):
    x, z, yaw = along(plan[WALL], plan[WALL + 1], n * (1 - u), .012)
    m = place((x, y + .12, z), (0, yaw, 0)) @ place((0, 0, 0), (0, 0, lean))
    wide, high = .275, .4125
    trail.sheet(lambda u, v: m @ Vector(((.5 - u) * wide, (v - .5) * high, .003 + .020 * (1 - v) ** 3 * (.5 + abs(u - .5)) + .003 * math.sin(u * 5 + k))), 4, 5, "papers", uv_at=((k % 3 * 341 + 1) / 1024, 1 - (k // 3 * 512 + 509) / 1024), uv_scale=(338 / 1024, 508 / 1024))
    pins.append(m @ Vector((0, high / 2 - .014, .012)))
    back, low_, uv0 = m.inverted(), own.uniform(.26, .50), (k % 3 * 341 + 1, 1 - (k // 3 * 512 + 509) / 1024)
    left = lambda u: max(.06, low_ * (1 - .75 * abs(u - .5 - .16 * (-1) ** k)) + .16 * noise.noise(Vector((u * 7, k * 3 + .4, 0))))
    gone.sheet(lambda u, v: m @ Vector(((.5 - u) * wide, high / 2 - (1 - v) * high * left(u), .003 + .026 * (1 - v) ** 2)), 10, 3, "papers",
               uv_all=lambda co: (lambda q: ((uv0[0] + (.5 - q.x / wide) * 338) / 1024, uv0[1] + (q.y / high + .5) * 508 / 1024))(back @ Vector(co)),
               colour=lambda co: (lambda q: mix("#0c0908", mix("#7a4a24", "#fff4e2", ease((q - .20) / .4)), ease((q - .02) / .24)))((lambda q: 1 - (high / 2 - q.y) / (high * left(.5 - q.x / wide)))(back @ Vector(co))))
    gone.lathe([(.0015, -.026), (.0015, .002), (.0055, .003), (.0040, .010), (.0065, .013), (0, .015)], tuple(pins[-1]), "lacquer_pin", 8, (90, yaw, 0), caps=False)
    droop_ = own.uniform(.07, .16)
    gone.tube([pins[-1] + m.to_3x3() @ Vector((s_, -y_, .004 + .012 * y_ / droop_)) for s_, y_ in ((0, 0), (.004, droop_ * .5), (-.006 + .02 * (k % 2), droop_))], [.0016, .0016, .0008], "string_red", seg=4, colour="#6a3030")
    trail.lathe([(.0015, -.026), (.0015, .002), (.0055, .003), (.0040, .010), (.0065, .013), (0, .015)], tuple(m @ Vector((0, high / 2 - .014, .012))), "lacquer_pin", 8, (90, yaw, 0), caps=False)
for a, b in zip(pins, pins[1:]):
    d = (b - a).length
    trail.tube([a.lerp(b, t / 8) - Vector((0, .10 * d * (1 - (t / 4 - 1) ** 2), 0)) + (Vector((C[0], 0, C[1])) - Vector((a.x, 0, a.z))).normalized() * .012 for t in range(9)], .0016, "string_red", seg=5)

x, z, _ = along(plan[WALL], plan[WALL + 1], n / 2 - .42, .66)
f.ash(r, (x, .002, z), .13, 6, "paper_ash", wood=False)
r.parts[-1].parent = gone

# -- a way through to the burrow, which its owner has not been told about --------------------------------------------------------------
wx, wz, wyaw = along(plan[1], plan[2], .90)
MOUTH = .60
wm = place((wx, 0, wz), (0, wyaw, 0))
own = random.Random(17)
warren = r.part("burrow_cloud", solid=True, lm=0, smooth_angle=80)
balls = []
for k, (out, grow) in enumerate(((.13, 1.0), (.33, 1.04), (.50, .98))):
    for i in range(9):
        # An arch of it, three deep, with a hollow in the middle.
        t = i / 8
        a = math.pi * (1 - (t - .16) / .68)
        x, y = (-.445, .30 * t / .16) if t < .16 else (.445, .30 * (1 - t) / .16) if t > .84 else (.445 * math.cos(a), .30 + .445 * math.sin(a))
        q = (.165 + own.uniform(-.012, .035)) * grow
        balls.append((*(wm @ Vector((x * (1 + (q - .165) * 1.8), y * (1 + (q - .165) * 1.6), out + own.uniform(-.02, .02)))), q))
for x, y, out, q in ((-.60, .10, .30, .17), (.62, .12, .22, .19), (-.66, .05, .12, .15), (.55, .06, .48, .11), (-.52, .05, .52, .10), (.18, .80, .22, .15), (-.20, .78, .30, .13), (0, .62, .06, .13)):
    balls.append((*(wm @ Vector((x, y, out))), q))
hollow = wm.inverted()
def clear(way, at):
    """Not into the way in."""
    q, d = hollow @ at, hollow.to_3x3() @ way
    return d.z > -.3 and Vector((d.x, d.y)).dot(Vector((-q.x, .26 - q.y)).normalized()) < .30
cloud(warren, billows(balls, 8, .084, clear, behind(1)), 2400, .024, "#ffc4dc", floor=0, hide=behind(1), soften=2)
way_ = r.part("bunny_tunnel", tuple(wm @ Vector((0, 0, MOUTH))), (0, wyaw, 0), hole=dict(way="burrow", yaw=wyaw, out=1, handle=.35, text="Break in"), smooth_angle=60)
arch = [(-.255, 0), (-.262, .14), (-.255, .28)] + [(.255 * math.cos(a), .28 + .255 * math.sin(a)) for a in (math.pi * (1 - k / 10) for k in range(1, 10))] + [(.255, .28), (.262, .14), (.255, 0), (.09, .004), (-.09, .004)]
pts, cols, n = [], [], len(arch)
for out, k_, up, dark in ((-.005, 1.42, 0, 0), (-.045, 1.10, .006, .06), (-.14, .98, .010, .30), (-.27, .93, .012, .62), (-.40, .86, .016, .88), (-.53, .74, .03, 1)):
    for x, y in arch:
        q = Vector((x * k_, up + y * k_, out))
        if out < 0 and y > .01:
            q += Vector((noise.noise(q * 9), noise.noise(q * 9 + Vector((5, 0, 0))), 0)) * .022
        pts.append(q)
        cols.append(mix(mix(mix("#ffeaf2", "#ffc4dc", ease(dark * 3 + .45 - y * k_ * .9)), "#b79be6", dark * 1.6 if dark < .6 else 1), "#140c1e", ease(dark)))
faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(5) for k in range(n)] + [tuple(5 * n + k for k in range(n))[::-1]]
mesh(way_, pts, faces, "cloud", cols=cols, soft_to=180)
# Two of the shelf's have been posted by it, one on watch. The evidence is a carrot, with a bite out of it.
rabbit(warren, tuple(wm @ Vector((.50, 0, .78))), wyaw - 14, .215, "#ffffff", "one", 700)
cq_ = wm @ place((-.40, .022, .78), (90, 62, 0))
warren.lathe([(.006, -.004), (.013, 0), (.0215, .012), (.0225, .035), (.019, .08), (.014, .12), (.0125, .135), (.004, .128), (0, .130)], tuple(cq_.translation), "icing", 12, (90, wyaw + 62, 0), caps=False, colour="#ff9a4a")
for k in range(5):
    a = k * 1.257
    d = cq_.to_3x3() @ Vector((math.cos(a) * .018, -.075 - .012 * (k % 2), math.sin(a) * .018))
    q = Vector(cq_.translation)
    d.y = max(d.y, -.012)
    warren.tube([q, q + d * .55 + Vector((0, .004, 0)), q + d], [.0028, .0045, .0012], "icing", seg=4, colour="#7fc78c")

# A photograph, on the wall that whoever comes in looks at first, in a frame that some of the cloud has got onto.
fx, fz, fyaw = along(plan[9], plan[10], math.dist(plan[9], plan[10]) / 2, .012)
FW, FH, FY = 1.28, .72, 1.95
fr = r.part("photo_frame", (fx, FY, fz), (0, fyaw, 0), lm=.6, smooth_angle=50, touch=dict(sounds=["wood_0"], volume=.25))
fr.box((FW + .03, FH + .03, .012), (0, 0, .006), "moonstone", bevel=0)
def border(p, profile, mat, **kw):
    """A moulding round the picture: how far out from its edge, and how far from the wall."""
    pts = [Vector((sx * (FW / 2 + o), sy * (FH / 2 + o), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)) for o, z in profile]
    n = len(profile)
    faces = []
    for i in range(4):
        for j in range(n - 1):
            q = (i * n + j, (i + 1) % 4 * n + j, (i + 1) % 4 * n + j + 1, i * n + j + 1)
            a, b, c = (pts[k] for k in q[:3])
            side = (b - a).cross(c - b)
            mid = (a + c) / 2
            out = Vector((mid.x / FW if i % 2 else 0, 0 if i % 2 else mid.y / FH, 0)) * (1 if j >= n // 2 else -1) + Vector((0, 0, .6))
            faces.append(q if side.dot(out) > 0 else q[::-1])
    mesh(p, pts, faces, mat, smooth=False, **kw)
border(fr, [(-.004, .014), (.002, .030), (.030, .040), (.052, .034), (.062, .018), (.062, 0)], "icing", cols=[rgb("#fff1f6")] * 24)
border(fr, [(-.006, .012), (-.006, .021), (.004, .031), (.007, .028)], "gold")
for sx, sy, turn, seed_ in ((-1, -1, 0, 3), (1, 1, 0, 8)):
    x, y = sx * (FW / 2 + .02), sy * (FH / 2 + .02)
    puff = [(x, y, .040, .070), (x - sx * .085, y + sy * .004, .036, .052), (x - sx * .150, y + sy * .010, .030, .034), (x + sx * .004, y - sy * .085, .034, .048), (x + sx * .012, y - sy * .145, .028, .030), (x + sx * .045, y + sy * .030, .030, .046)]
    cloud(fr, billows(puff, seed_, .020, None, lambda v: v.z < .003), 760, .010, "#ffc4dc", hide=lambda v: v.z < .003, soften=2)
star(fr, (FW / 2 + .030, -FH / 2 - .012, .046), (0, 0, -14), .062, "gold", .30)
star(fr, (FW / 2 - .055, -FH / 2 - .040, .042), (0, 0, 20), .036, "star_glow", .30, plain=True)
r.spot("pictures", tuple(place((fx, FY, fz), (0, fyaw, 0)) @ Vector((0, 0, .0135))), (0, fyaw, 0), name="photo", size=[FW, FH])

# -- the bow of light ----------------------------------------------------------------------------------------------------------------------
# It hangs by the inside of its moon on a peg with a star on it. In its own axes: +z the way it shoots, +y up, nought where the hand
# closes. The light goes past the moon, not through it.
SIDE, NOCK = .030, .050
hx_, hz_, hyaw_ = along(plan[10], plan[11], math.dist(plan[10], plan[11]) / 2, .100)
MOON = Vector((0, 0, -.140))
bow_at = place((hx_, 1.96, hz_), (0, hyaw_ - 90, 0))
mb = r.part("moon_bow", (hx_, 1.96, hz_), (0, hyaw_ - 90, 0), turned=True, loose=True, smooth_angle=60,
            bow=dict(tips=[[0, .597, -.196], [0, -.597, -.196]], rest=[SIDE, NOCK, -.196], muzzle=[SIDE, NOCK, .10], arrow="moon_arrow", name="", mass=.6, lands="wood"))
# The moon, with its back to whatever is shot at: gold, in the plane of the limbs.
flat = MOON.copy()
moon_m = Matrix.Translation(flat) @ place((0, 0, 0), (0, -90, 0))
line = crescent(mb, moon_m, .140, .036, -112, 112, "gold", 48, 16, .62)
# Its grip, wound with ribbon.
grip = [moon_m @ Vector((math.cos(a) * .140, math.sin(a) * .140, 0)) for a in (math.radians(-19 + 38 * k / 12) for k in range(13))]
mb.tube(grip, [.0365 - .009 * math.sin(math.pi * k / 12) for k in range(13)], "icing", 14, caps=False, _smooth=True, colour="#ff8fb4")
wind = []
for k in range(73):
    a, b, fat_ = math.radians(-18 + 36 * k / 72), k * math.pi / 6, .0372 - .009 * math.sin(math.pi * k / 72)
    c = moon_m @ Vector((math.cos(a) * (.140 + math.cos(b) * fat_), math.sin(a) * (.140 + math.cos(b) * fat_), math.sin(b) * fat_))
    wind.append(c)
mb.tube(wind, .0026, "ribbon", 5, caps=False, _smooth=True, colour="#fff2f6")
for a in (-20, 20):
    q = moon_m @ Vector((math.cos(math.radians(a)) * .140, math.sin(math.radians(a)) * .140, 0))
    mb.lathe([(.0340, -.006), (.0395, -.003), (.0405, 0), (.0395, .003), (.0340, .006)], tuple(q), "gold", 16, (-a, 0, 0), caps=False)
for s in (-1, 1):
    # The limbs: pink, pearl along the back, out of a gold socket in the moon's shoulder, and curling over at the tip.
    run = [(.110, -.045), (.180, .004), (.290, .030), (.410, .005), (.515, -.080), (.580, -.170), (.617, -.200), (.655, -.186), (.664, -.150), (.645, -.132)]
    pts = [(0, s * y, z) for y, z in run]
    limb(mb, pts, [.0190, .0200, .0185, .0160, .0135, .0110, .0096, .0082, .0062, .0045], "icing", 10, 4, colour=lambda t, a: mix("#fffafc", "#ff7fab", ease(t * 1.5 - .45)))
    limb(mb, [(0, y, z + .0170 - .009 * abs(y) / .6) for _, y, z in pts[1:6]], [.0034, .0052, .0052, .0044, .0026], "gold", 6, 5)
    mb.lathe([(.0190, -.024), (.0275, -.014), (.0235, .004), (.0275, .014), (.0210, .021)], (0, s * .136, -.026), "gold", 16, (s * 30 + (180 if s < 0 else 0), 0, 0), caps=False)
    for y, z, tilt, q in ((.290, .030, 2, .0205), (.515, -.080, -48, .0150)):
        mb.lathe([(q - .0015, -.0045), (q + .0022, 0), (q - .0015, .0045)], (0, s * y, z), "gold", 14, (s * tilt, 0, 0), caps=False)
    # Where the string is tied.
    mb.lathe([(.0108, -.005), (.0140, 0), (.0108, .005)], (0, s * .597, -.186), "gold", 12, (s * -58, 0, 0), caps=False)
    mb.ball(.0115, (0, s * .638, -.128), "pearl", seg=10)
    # A pair of wings on each shoulder, folded back along the limb.
    for side in (-1, 1):
        for k, (long, up) in enumerate(((.245, 14), (.205, 34), (.160, 55), (.110, 76))):
            a = math.radians(up)
            root = Vector((side * (.022 + .003 * k), s * (.140 - .006 * k), -.026 - .010 * k))
            way = Vector((side * .24, s * math.cos(a), -math.sin(a))).normalized()
            wide = Vector((0, s * math.sin(a), math.cos(a)))
            thin = way.cross(wide).normalized()
            rows, cols = [], []
            for j in range(9):
                t = j / 8
                half = .0330 * math.sin(math.pi * min(1, t * .86 + .10)) ** .75 * (1 - .12 * k)
                for u in range(8):
                    b = 2 * math.pi * u / 8
                    rows.append(root + way * long * t + wide * (math.cos(b) * half + .018 * t * t) + thin * math.sin(b) * half * .20)
                    cols.append(mix("#ffd3e4", "#ffffff", ease(t * 1.6)))
            quads = [(j * 8 + u, j * 8 + (u + 1) % 8, (j + 1) * 8 + (u + 1) % 8, (j + 1) * 8 + u) for j in range(8) for u in range(8)] + [tuple(range(64, 72))]
            a0_, b0_, c0_ = (rows[i] for i in quads[20][:3])
            out_ = (a0_ + rows[quads[20][2]]) / 2 - (root + way * long * 2.5 / 8)
            good = (b0_ - a0_).cross(c0_ - b0_).dot(out_) > 0
            mesh(mb, rows, [q if good else q[::-1] for q in quads], "icing", cols=cols)
# The gem that it all comes from, a star on both sides of the moon, and a smaller moon's worth of charm on a chain from the top.
for side in (-1, 1):
    star(mb, (side * .020, .118, -.022), (0, 90 * side, 0), .056, "gold", .22)
    star(mb, (side * .0285, .118, -.022), (0, 90 * side, 0), .036, "star_glow", .32)
    star(mb, (side * .020, -.118, -.022), (0, 90 * side, 36), .040, "gold", .24)
    knot(mb, place((0, -.168, .018), (0, 90, 0)), side, .110, .040, "#ffffff", "ribbon")
mb.ball(.0150, (0, -.168, .018), "ribbon", (1.4, 1, 1), 10, colour="#fff0f4")
for side in (-1, 1):
    pts, cols = [], []
    for j in range(13):
        v = j / 12
        for i in (-1, 0, 1):
            x, y, z = side * (.010 + .016 * math.sin(v * 5)), -.172 - .260 * v, .020 + side * (.052 * v + .016 * math.sin(v * 7))
            cut_ = .012 * abs(i) * ease((v - .9) / .1)
            pts.append((x + .003 * i, y - cut_, z + i * (.008 + .011 * ease(v * 2))))
            cols.append(mix("#e87aa2", "#ffffff", ease(.55 + .5 * math.sin(v * 8 + i))))
    mesh(mb, pts, [(j * 3 + i, j * 3 + i + 1, (j + 1) * 3 + i + 1, (j + 1) * 3 + i) for j in range(12) for i in (0, 1)], "ribbon", cols=cols)
mb.tube([(0, .652, -.136), (0, .600, -.122), (0, .565, -.122)], .0014, "gold", 4, caps=False)
star(mb, (0, .535, -.122), (0, 90, 0), .032, "star_glow", .32)

ma = r.part("moon_arrow", tuple(bow_at @ Vector((SIDE, NOCK, -.196))), (0, hyaw_ - 90, 0), turned=True, loose=True)
r.mat("arrow_light", "#3a1c2c", glow="#ffc2dd", power=1.0)
limb(ma, [(0, 0, -.004), (0, 0, .10), (0, 0, .30), (0, 0, .50)], [.0040, .0046, .0043, .0033], "arrow_light", 8, 1, tip=False, colour=lambda t, a: mix("#ffffff", "#ff8fc0", ease(1 - t * 3)))
star(ma, (0, 0, .535), (0, 90, 90), .036, "star_glow", .30)
star(ma, (0, 0, .535), (90, 0, 0), .036, "star_glow", .30)
# Gold where one thing is joined to another: the head in its socket, thread at both ends of the feathers, and a nock with a slot for the string.
ma.lathe([(.0036, .468), (.0062, .474), (.0050, .482), (.0062, .496), (.0088, .508), (.0060, .516)], (0, 0, 0), "gold", 12, (90, 0, 0), caps=False)
for z in (-.003, .091):
    ma.lathe([(.0046, z - .004), (.0058, z - .0028), (.0052, z - .0014), (.0058, z), (.0052, z + .0014), (.0058, z + .0028), (.0046, z + .004)], (0, 0, 0), "gold", 10, (90, 0, 0), caps=False)
for s in (-1, 1):
    ma.tube([(0, s * .0024, -.004), (0, s * .0036, -.010), (0, s * .0041, -.017)], [.0026, .0023, .0016], "gold", seg=6)
for k in range(3):
    a = math.radians(90 + 120 * k)
    d, over = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    n, pts, cols = 10, [], []
    for side in (1, -1):
        for i in range(n + 1):
            v = i / n
            high = .0285 * math.sin(math.pi * (.10 + .88 * (1 - v) ** .75)) ** .7
            for j, u in enumerate((0, .35, .72, 1)):
                # Barbs lie back towards the string, and have come apart here and there.
                nick = (.0035 if i in (3, 6, 7) else 0) * u ** 3
                z = .002 + .084 * v - .020 * u * (.4 + .6 * (1 - v)) + nick
                pts.append(d * (.0040 + (high - .4 * nick) * u) + over * (.0009 * side * (1 - u) + .0040 * u * u * math.sin(math.pi * v)) + Vector((0, 0, z)))
                cols.append(mix(mix("#ff9cc8", "#ffffff", ease(u * 1.3)), "#c9549a", (.30 if i % 2 else 0) * ease(u * 3)))
    w = 4
    quads = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(n) for j in range(w - 1)]
    for side in (0, 1):
        some = pts[side * (n + 1) * w:(side + 1) * (n + 1) * w]
        mesh(ma, some, fronts(some, quads, over * (1 - 2 * side)), "arrow_light", cols=cols[:(n + 1) * w])

# The peg goes through the moon, under its upper horn.
peg_in = bow_at @ (moon_m @ Vector((math.cos(math.radians(70)) * .1080, math.sin(math.radians(70)) * .1080, 0)))
pg = r.part("moon_peg", (hx_, 1.96, hz_), (0, hyaw_, 0), lm=.4, smooth_angle=50, touch=dict(sounds=["tink_0", "tink_1"], volume=.3))
q = place((hx_, 1.96, hz_), (0, hyaw_, 0)).inverted() @ peg_in
pg.lathe([(.030, 0), (.030, .004), (.022, .010), (.008, .014), (.0055, .030), (.0055, .150)], (q.x, q.y - .0055, -.100), "gold", 24, (90, 0, 0), caps=False)
star(pg, (q.x, q.y - .0055, .054), (0, 0, 10), .026, "gold", .34)

# A bow over the door.
bow = r.part("bow", touch=dict(sounds=["cloth_1", "cloth_2"], volume=.35))
at = place((0, 3.63, .215))
# Satin, wide enough to fall into folds: each loop is gathered at the knot and opens out, hemmed along both its edges.
for s in (-1, 1):
    nu, nv, pts, cols = 16, 12, [], []
    for i in range(nu + 1):
        u = i / nu
        out = math.sin(math.pi * u) ** .8
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            gather = math.cos(v * 11 + .5) * (1 - out) ** 1.2
            fold = .30 * gather + .085 * math.sin(v * 5 + 1) * out + .05 * math.sin(v * 9 - u * 5) * out * (1 - out) * 4
            y = .19 * v * (.30 + .70 * out ** .7) + .19 * .10 * out - .030 * out ** 2
            pts.append(at @ Vector((s * (.52 * out * (1 - .16 * v * v + .02 * math.sin(v * 8)) + .004), y, .52 * (.36 * math.cos(math.pi * u) * (.25 + .75 * out) + fold * .22))))
            c = mix(mix("#ffffff", "#7a2a55", .42), "#ffffff", ease(.42 + out * .55 + fold * 1.5))
            cols.append(mix(c, "#ffd9e6", .8) if j in (1, nv - 1) else c)
    quads = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    mesh(bow, pts, quads if s > 0 else [q[::-1] for q in quads], "ribbon", cols=cols)
    # The ends of it hang down over the cornice, and are cut like a swallow's tail.
    n, w, pts, cols = 17, 7, [], []
    line_, _ = spline([(s * .015, 3.600, .225), (s * .12, 3.545, .262), (s * .24, 3.455, .290), (s * .32, 3.330, .300), (s * .41, 3.235, .298), (s * .49, 3.165, .302)], 0, 5)
    for j in range(n + 1):
        v = j / n
        k = v * (len(line_) - 1)
        c = line_[int(k)].lerp(line_[min(int(k) + 1, len(line_) - 1)], k % 1)
        d = (line_[min(int(k) + 1, len(line_) - 1)] - line_[max(int(k) - 1, 0)]).normalized()
        out = Vector((d.y, -d.x, 0)).normalized() * -s
        for i in range(w):
            u = i / (w - 1) * 2 - 1
            half = .030 + .062 * ease(v * 2.2)
            wave = .016 * math.sin(u * 5 + v * 5) * ease(1.3 - v * .8) + .014 * math.sin(v * 13 + u * .8) * ease(v * 3)
            pts.append(c + out * u * half - d * (.060 * (1 - abs(u)) * ease((v - .86) / .14)) + Vector((0, 0, wave)))
            shade = mix(mix("#ffffff", "#7a2a55", .42), "#ffffff", ease(.55 + wave * 22 + .4 * v))
            cols.append(mix(shade, "#ffd9e6", .8) if i in (1, w - 2) else shade)
    quads = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(n) for i in range(w - 1)]
    mesh(bow, pts, fronts(pts, quads, Vector((0, 0, 1))), "ribbon", cols=cols)
# The knot: a short piece round the middle, creased by being pulled.
rows, cols = [], []
for j in range(9):
    v = j / 8 * 2 - 1
    for k in range(20):
        a = math.tau * k / 20
        q = 1 + .10 * math.cos(a * 4 + v * 2.5) * (1 - .5 * v * v)
        rows.append((math.cos(a) * .086 * q * (1 - .28 * v ** 2 + .16 * v ** 6), 3.640 + .088 * v, .225 + math.sin(a) * .108 * q * (1 - .30 * v * v)))
        cols.append(mix(mix("#ffffff", "#7a2a55", .45), "#fff0f4", ease(.5 + (q - 1) * 6 - .35 * v ** 6)))
mesh(bow, rows, [(j * 20 + k, (j + 1) * 20 + k, (j + 1) * 20 + (k + 1) % 20, j * 20 + (k + 1) % 20) for j in range(8) for k in range(20)], "ribbon", cols=cols)

f.home_mat(r, (0, .002, 1.2), 0, "ceri_pink", "gold")
r.spawn((0, .03, 1.2), 0)
r.spot("bits", (0, 3.5, 4.8), of="stars", size=[7, 5, 7], rate=9)
r.spot("sound", (0, 5, 5), name="moon_air", clip="CerisMoon/loop_moon", volume=.12, reach=18, near=6)
r.spot("probe", (0, 1.9, 4.7), size=[9.6, 10, 9.6], centre=[0, 2, 0])
r.air(ambient="#c39ac0", fog="#e6b4d6", density=.006, bounds=((0, 3, 4.7), (10.4, 7.6, 10.4)))

# -- on the landing: a small moon, on a small cloud, on a short lead ------------------------------------------------------------------

p = r.part("porch_moon", (-1.38, 0, -.50), porch=True, swing=dict(stands=True, stiffness=12, damping=1.2, push=9, limit=10, sounds=["comb_4"], volume=.4))
cloud(p, billows([(0, .13, 0, .155), (.15, .09, .05, .11), (-.16, .09, .02, .12), (.07, .10, -.12, .11), (-.07, .09, .12, .11), (.05, .24, .02, .09), (-.08, .20, -.03, .08), (.21, .05, -.03, .07), (-.22, .05, .06, .07)], 3, .042), 1300, .0135, "#d3bffc", floor=0, reach=.12)
hx = -.028
p.curve([(0, .24, 0), (.018, .46, 0), (-.012, .66, 0), (hx, .822, 0)], [.0095, .0075, .0065, .0075], "gold", seg=12, steps=6)
face = place((0, .985, 0), (0, 0, 0))
line = crescent(p, face, .155, .046, 62, 334, along_=42, round_=17)
p.lathe([(.0072, -.026), (.0095, -.024), (.0095, -.018), (.0125, -.012), (.0205, -.004), (.0270, .008), (.0278, .012), (.0262, .014), (.0200, .013)], (hx, .795, 0), "gold", 24, caps=False)
a, q = line[3]
horn = face @ Vector((math.cos(a) * .155, math.sin(a) * .155 - q * .7, 0))
p.tube([horn, horn - Vector((0, .055, 0))], .0018, "gold", seg=5, caps=False)
hoop(p, tuple(horn - Vector((0, .0555, 0))), .0042, .0011, "gold", 12, (90, 0, 0), seg=5)
star(p, tuple(horn - Vector((0, .055 + .046, 0))), (0, 0, 8), .046, "star_glow", fat=.36, fine=True, seam="#e09a50")
r.light((-1.38, 1.0, -.95), "#ffd9a8", .7, 2.4, bulb=.15, porch=True)
g = r.part("porch_rabbit", (1.38, 0, -.46), porch=True, touch=dict(sounds=["toy_0", "toy_1"], volume=.3, burst="notes", count=2))
rabbit(g, (0, 0, 0), 200, .36, "#ffd0e0", "up", 1500, "#cdb8f2")
r.spot("bunny", (2.4, .02, 2.0), (0, -130, 0))


def out_of_sight(parts, still):
    """Takes the faces away that nobody can see from anywhere in the room: cloud that has other cloud in front of it, or a wall behind."""
    pts, faces = [], []
    for p in still:
        at = Matrix.Translation(p.at) @ rotation(p.rot)
        k = len(pts)
        p.bm.verts.index_update()
        pts += [at @ v.co for v in p.bm.verts]
        faces += [[k + v.index for v in f_.verts] for f_ in p.bm.faces]
    tree = BVHTree.FromPolygons(pts, faces)
    xs, zs = [q[0] for q in plan], [q[1] for q in plan]
    eyes = [Vector((mix_(min(xs), max(xs), (i + .5) / 9), y, mix_(min(zs), max(zs), (k + .5) / 11))) for i in range(9) for k in range(11) for y in (.22, 1.0, 1.7, 2.6)]
    eyes += [Vector((x, y, z)) for x in (-1.5, 0, 1.5) for y in (.6, 1.6) for z in (-2.5, -1)]
    for p in parts:
        at, gone = Matrix.Translation(p.at) @ rotation(p.rot), []
        turn = at.to_3x3()
        p.bm.normal_update()
        for f_ in p.bm.faces:
            c, n = at @ f_.calc_center_median(), turn @ f_.normal
            looks = sorted((e for e in eyes if (e - c).dot(n) > -.05), key=lambda e: (e - c).length)
            own_ = [at @ v.co for v in f_.verts]
            some = [c, *(c.lerp(q, .94) for q in own_), *(c.lerp((q + g) / 2, .94) for q, g in zip(own_, own_[1:] + own_[:1])), *(c.lerp(q, .5) for q in own_)]
            if not any(tree.ray_cast(q, (e - q).normalized(), (e - q).length)[0] is None for q in (q + n * .001 for q in some) for e in looks):
                gone.append(f_)
        print("[ceri] out of sight:", p.name, len(gone), "of", len(p.bm.faces))
        bmesh.ops.delete(p.bm, geom=gone, context="FACES")


named = {p.name: p for p in r.parts}
def scraps(p, least=.075):
    """Takes away the crumbs of cloud that were left hanging where the rest of a puff was cut off."""
    p.bm.faces.ensure_lookup_table()
    slot, seen, gone = p._slot("cloud"), set(), []
    for f in p.bm.faces:
        if f in seen or f.material_index != slot:
            continue
        seen.add(f)
        piece, todo = [f], [f]
        while todo:
            for v in todo.pop().verts:
                for g in v.link_faces:
                    if g not in seen:
                        seen.add(g)
                        piece.append(g)
                        todo.append(g)
        spots = [v.co for g in piece for v in g.verts]
        if max(max(c[k] for c in spots) - min(c[k] for c in spots) for k in range(3)) < least:
            gone += piece
    bmesh.ops.delete(p.bm, geom=gone, context="FACES")
    print(f"[kit] {p.name}: {len(gone)} faces of scraps")


out_of_sight([named[k] for k in ("cloud_bed", "cloud_skirting", "vanity", "cloud_shelf", "cloud_shelf_2", "cloud_shelf_3", "burrow_cloud", "cat_bed")],
             [named[k] for k in ("cloud_bed", "cloud_skirting", "walls", "floor", "vanity", "cloud_shelf", "cloud_shelf_2", "cloud_shelf_3", "burrow_cloud", "cat_bed")])
for k in ("cloud_bed", "cloud_skirting", "cloud_shelf", "cloud_shelf_2", "cloud_shelf_3", "burrow_cloud"):
    scraps(named[k])
r.save()
