"""What grows, stands, breaks and washes up at a beach. The big walk wears only `ripple` of these now, and
Art/rooms/BigWalk/make_textures.py builds on the rest of this file. Nothing here is a photograph: every leaf is
modelled, laid out flat under a soft light and looked at from straight above. Photographs of the real ones were to hand.

    bush_cut.png     tea-tree in flower | gum, to hang from its stalk        stalks at the bottom of each square
                     coast banksia      | spinifex
    coast_cut.png    coast wattle       | a tangle, for the inside of a bush
                     bracken            | a banksia flower | last year's, / a clump of scrub from far off
    ground_cut.png   what the tide left, which repeats across / leaves and bark that fell | pigface
    prints_c, _n     somebody's bare feet, going up
    foam_cut.png     sea foam, in lace that repeats across
    granite, skin (of a gum tree), shore, ripple, scrub (a hillside from straight above): _c and _n, and all repeat

    "Blender 5.0/blender.exe" -b --factory-startup -P Art/lib/make_bush.py -- [any of the names, for only those]"""
import math
import pathlib
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Udurgh/Rooms/BigWalk/Textures"
OUT.mkdir(parents=True, exist_ok=True)
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TAU = math.tau
wanted = lambda *names: not ONLY or any(n in ONLY for n in names)


def linear(h):
    h = h.lstrip("#")
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))


def blend(a, b, f):
    f = max(0, min(1, f))
    a, b = (linear(c) if isinstance(c, str) else c for c in (a, b))
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def encode(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


# -- a flat bed to lay things on, and a camera over it ---------------------------------------------------------
class Heap:
    """Faces with a colour at every corner."""

    def __init__(self, seed):
        self.v, self.f, self.c, self.rng = [], [], [], random.Random(seed)

    def grid(self, points, colours):
        """Rows of points, and as many colours."""
        base, w = len(self.v), len(points[0])
        for row, cols in zip(points, colours):
            self.v += [tuple(p) for p in row]
            self.c += [tuple(c) for c in cols]
        for i in range(len(points) - 1):
            for j in range(w - 1):
                a = base + i * w + j
                self.f.append((a, a + 1, a + w + 1, a + w))

    def leaf(self, at, way, long, wide, colour, shape, roll=0.0, bend=.2, fold=.12, sickle=0.0, rib=.35, tip=None, n=8, edge=None, toward=Vector((0, 0, 1))):
        """way: which way it points. It shows its face to the camera, less roll. sickle: how far it curves sideways."""
        y = Vector(way).normalized()
        x = y.cross(toward)
        x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0))
        z = x.cross(y)
        r = Matrix.Rotation(roll, 3, y)
        x, z = r @ x, r @ z
        rows, cols = [], []
        tone = self.rng.uniform(.82, 1.16)
        ribbed = blend(colour, "#dfe0a8", rib)
        for i in range(n + 1):
            v = i / n
            w = wide / 2 * shape(v)
            c = Vector(at) + y * long * v * (1 - .12 * bend * bend * v) - z * long * bend * v * v * .5 + x * long * sickle * (v * v - .15 * v)
            row, col = [], []
            for s in (-1, -.5, 0, .5, 1):
                row.append(c + x * s * w + z * abs(s) * fold * w)
                k = blend(colour, tip or colour, v ** 2)
                k = ribbed if s == 0 else blend(k, edge or k, abs(s) > .9)
                col.append(tuple(q * tone * (1.06 if s < 0 else .96) for q in k))
            rows.append(row)
            cols.append(col)
        self.grid(rows, cols)

    def rod(self, points, r, colour, seg=6, tip=None):
        pts = [Vector(p) for p in points]
        rr = r if isinstance(r, (list, tuple)) else [r] * len(pts)
        rows, cols = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            x = d.cross(Vector((.1, .2, 1))).normalized()
            y = d.cross(x)
            k = blend(colour, tip or colour, i / (len(pts) - 1))
            rows.append([p + (x * math.cos(TAU * j / seg) + y * math.sin(TAU * j / seg)) * rr[i] for j in range(seg + 1)])
            cols.append([k] * (seg + 1))
        self.grid(rows, cols)

    def blob(self, at, r, colour, scale=(1, 1, 1), n=8, under=None, turn=None):
        rows, cols = [], []
        turn = turn or Matrix.Identity(3)
        for i in range(n // 2 + 1):
            a = math.pi * i / (n // 2)
            rows.append([Vector(at) + turn @ Vector((math.sin(a) * math.cos(TAU * j / n) * scale[0], math.cos(a) * scale[1], math.sin(a) * math.sin(TAU * j / n) * scale[2])) * r for j in range(n + 1)])
            cols.append([blend(colour, under or colour, i / (n // 2))] * (n + 1))
        self.grid(rows, cols)

    def again(self, dx, dy=0):
        """The same once more to one side, for what has to repeat."""
        n, m = len(self.v), len(self.f)
        self.v += [(x + dx, y + dy, z) for x, y, z in self.v[:n]]
        self.c += self.c[:n]
        self.f += [tuple(i + n for i in f) for f in self.f[:m]]


scene = None


def studio():
    global scene
    if scene:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "METAL", "HIP"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            break
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 48, False, 3, 2
    scene.cycles.pixel_filter_type = "BOX"
    scene.cycles.filter_width = 1.0
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Raw"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    scene.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    scene.camera.data.type = "ORTHO"
    scene.camera.data.clip_end = 100
    scene.collection.objects.link(scene.camera)
    lamp = bpy.data.lights.new("s", "SUN")
    lamp.angle = .35
    sun = bpy.data.objects.new("s", lamp)
    sun.rotation_euler = (math.radians(-28), math.radians(-22), 0)
    scene.collection.objects.link(sun)


def shoot(heap, box, wide, tall, sky=.62, sun=1.55, depth=None):
    """The heap from above, over box (x0, y0, x1, y1), as rows from the top of linear red, green, blue and alpha."""
    studio()
    me = bpy.data.meshes.new("h")
    me.from_pydata(heap.v, [], heap.f)
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    if depth:  # how high it stands, for the bumps
        lo, hi = depth
        shade = [((q[2] - lo) / (hi - lo),) * 3 for q in heap.v]
    else:
        shade = heap.c
    col.data.foreach_set("color", [x for c in shade for x in (*c, 1)])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    out, paint = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeVertexColor")
    face = n.new("ShaderNodeEmission" if depth else "ShaderNodeBsdfDiffuse")
    link(paint.outputs[0], face.inputs[0])
    link(face.outputs[0], out.inputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new("h", me)
    scene.collection.objects.link(ob)
    back = scene.world.node_tree.nodes["Background"]
    back.inputs[0].default_value, back.inputs[1].default_value = (1, 1, 1, 1), 0 if depth else sky
    bpy.data.lights["s"].energy = 0 if depth else sun
    x0, y0, x1, y1 = box
    scene.camera.location = ((x0 + x1) / 2, (y0 + y1) / 2, 20)
    scene.camera.data.ortho_scale = max(x1 - x0, y1 - y0)
    scene.render.resolution_x, scene.render.resolution_y = wide * 2, tall * 2
    path = pathlib.Path(bpy.app.tempdir) / "shot.exr"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(path))
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(wide * tall * 16, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    a = a.reshape(tall * 2, wide * 2, 4)[::-1]
    return a.reshape(tall, 2, wide, 2, 4).mean((1, 3))      # colour already times alpha


def spread(a):
    """Colour under what is clear, taken from the leaves about it, or every leaf would have a dark edge from a way off."""
    rgb, alpha = a[..., :3].copy(), a[..., 3:].copy()
    solid = np.where(alpha > .02, rgb / np.maximum(alpha, 1e-4), 0)
    level, weight = rgb.copy(), alpha.copy()
    out = solid.copy()
    known = np.clip(alpha * 1.6, 0, 1)
    out *= known
    left = 1 - known
    for k in (1, 2, 4, 8, 16, 32, 64, 128):
        for ax in (0, 1):
            level = level + np.roll(level, k, ax) + np.roll(level, -k, ax)
            weight = weight + np.roll(weight, k, ax) + np.roll(weight, -k, ax)
        got = np.clip(weight * 4, 0, 1)
        out += left * got * level / np.maximum(weight, 1e-6)
        left = left * (1 - got)
    mean = (rgb.sum((0, 1)) / max(1e-6, alpha.sum()))
    return np.dstack([out + left * mean, alpha])


def save(name, a, quality=90):
    """Rows from the top. Four bands are linear colour and alpha; three are as they are to be stored."""
    h, w = a.shape[:2]
    if a.shape[2] == 4:
        a = np.dstack([encode(a[..., :3]), a[..., 3]])
    else:
        a = np.dstack([a, np.ones((h, w))])
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.alpha_mode = "STRAIGHT"
    im.pixels.foreach_set(np.clip(a, 0, 1)[::-1].astype(np.float32).ravel())
    im.filepath_raw = str(OUT / name)
    im.file_format = "PNG" if name.endswith("png") else "JPEG"
    if name.endswith("png"):
        im.save()
    else:
        im.save(quality=quality)
    bpy.data.images.remove(im)
    print("[bush]", name, w, h)


# -- what the leaves are like --------------------------------------------------------------------------------------
obovate = lambda v: max(0, math.sin(math.pi * min(1, v ** 1.25 * .93 + .03))) ** .8
sickly = lambda v: max(0, math.sin(math.pi * min(1, v ** .62 * .97 + .03))) ** 1.15 * (1 - .25 * v)
strap = lambda v: min(1, .30 + 1.5 * v) * (1 if v < .86 else max(.25, 1 - ((v - .86) / .14) ** 2 * .75))
blade = lambda v: max(.03, 1 - v ** 1.7)
petal = lambda v: math.sin(math.pi * min(1, v ** 1.4 * .86 + .06)) ** .7


def along(points, f):
    f = max(0, min(.9999, f)) * (len(points) - 1)
    a, b = Vector(points[int(f)]), Vector(points[int(f) + 1])
    return a.lerp(b, f % 1), (b - a).normalized()


def bent(a, way, long, curl, n=6, drop=0.0, lift=0.0):
    """A twig from a, in the plane of the picture, turning as it goes."""
    pts, p, t = [Vector(a)], Vector(a), way
    for i in range(n):
        t += curl / n
        p = p + Vector((math.cos(t), math.sin(t), lift)) * (long / n) - Vector((0, drop * long * (i / n) / n, 0))
        pts.append(p.copy())
    return pts


def flower(h, at, r, petals="#f7f3ea", heart="#a9b06a"):
    tilt = Vector((h.rng.uniform(-.5, .5), h.rng.uniform(-.5, .5), 1)).normalized()
    x = tilt.orthogonal().normalized()
    y = tilt.cross(x)
    a0 = h.rng.uniform(0, TAU)
    for k in range(5):
        a = a0 + TAU * k / 5
        h.leaf(at, x * math.cos(a) + y * math.sin(a) + tilt * .15, r, r * .95, petals, petal, rib=0, bend=.1, fold=.05, n=5, toward=tilt)
    h.blob(Vector(at) + tilt * r * .08, r * .24, heart, (1, 1, .6), 8)


def tea_tree(seed, flowers=11, leaf="#8d9c70"):
    h, rng = Heap(seed), random.Random(seed)
    stem = bent((.5, 0, 0), math.pi / 2, .90, .10)
    h.rod(stem, [.010, .009, .008, .007, .005, .004, .003], "#8a7462")
    twigs = [(stem, .30, 1)]
    for k in range(17):
        f = .08 + .051 * k
        p, _ = along(stem, f)
        side = 1 if k % 2 else -1
        long = (.47 - .019 * k) * rng.uniform(.85, 1.08)
        t = bent(p, math.pi / 2 - side * rng.uniform(.75, 1.2), long, side * rng.uniform(.25, .7), lift=rng.uniform(-.25, .4))
        h.rod(t, [.0055, .005, .0045, .004, .0035, .003, .002], "#8a6a55")
        twigs.append((t, .02, long / .9))
        if long > .26:
            q, _ = along(t, .45)
            u = bent(q, math.pi / 2 - side * rng.uniform(.0, .4), long * .55, side * .3, lift=rng.uniform(0, .5))
            h.rod(u, .003, "#8a6a55")
            twigs.append((u, .05, long * .6))
    for t, start, size in twigs:
        many = max(9, int(size * 62))
        for k in range(many):
            f = start + (1 - start) * (k + .5) / many
            p, d = along(t, f)
            s = 1 if k % 2 else -1
            out = (d + Vector((-d.y, d.x, 0)) * s * rng.uniform(.3, 1.4) + Vector((0, 0, rng.uniform(-.5, .9)))).normalized()
            g = blend(leaf, "#a9b17e", rng.random() * .8)
            h.leaf(p, out, rng.uniform(.062, .086), rng.uniform(.025, .032), g, obovate, rng.uniform(-.7, .7), .25, .18, rng.uniform(-.12, .12), .22, blend(g, "#c2b98a", .35), 6)
    for k in range(flowers):
        t, start, size = twigs[rng.randrange(1, len(twigs))]
        p, _ = along(t, rng.uniform(.35, .95))
        flower(h, p + Vector((rng.uniform(-.02, .02), rng.uniform(-.02, .02), .05)), rng.uniform(.028, .036))
    return h


def gum(seed):
    """Everything a gum has hangs, edge to the sun."""
    h, rng = Heap(seed), random.Random(seed)
    stem = bent((.5, 0, 0), math.pi / 2, .72, -.15)
    h.rod(stem, [.010, .009, .0075, .006, .005, .004, .003], "#a5674c", tip="#b98a5c")
    twigs = [(stem, .25, 1)]
    for k in range(7):
        p, _ = along(stem, .10 + .115 * k)
        side = 1 if k % 2 else -1
        t = bent(p, math.pi / 2 - side * rng.uniform(.55, 1.0), rng.uniform(.30, .40) * (1 - .05 * k), side * -.55, lift=rng.uniform(-.2, .3))
        h.rod(t, [.006, .0055, .005, .0045, .004, .003, .002], "#a5674c", tip="#b98a5c")
        twigs.append((t, .15, .5))
    for t, start, size in twigs:
        many = 13 if size == 1 else 11
        for k in range(many):
            p, d = along(t, start + (1 - start) * (k + .6) / many)
            s = 1 if k % 2 else -1
            out = (d * .35 + Vector((0, .75, 0)) + Vector((s * rng.uniform(.12, .75), 0, rng.uniform(-.25, .45)))).normalized()
            long = min(rng.uniform(.25, .34), max(.08, (.985 - p.y) / max(.2, out.y)))
            g = blend("#82936e", "#a3ab76", rng.random())
            if rng.random() < .10:
                g = blend(g, "#b8764a", .7)
            h.leaf(p, out, long, long * rng.uniform(.095, .125), g, sickly, rng.uniform(-.9, .9), rng.uniform(.0, .3), .10, s * rng.uniform(.12, .36), .45, blend(g, "#b98a5c", .25), 12)
    return h


def banksia(seed):
    """Coast banksia: whorls of long leaves, blunt at the end, white underneath."""
    h, rng = Heap(seed), random.Random(seed)
    stem = bent((.5, 0, -.05), math.pi / 2, .66, .06)
    h.rod(stem, [.014, .013, .012, .011, .010, .009, .008], "#8b7663")
    for f, many, long, up in ((.16, 7, .36, .0), (.34, 9, .40, .1), (.52, 10, .40, .2), (.70, 12, .40, .4), (.86, 13, .37, .7), (.97, 13, .32, 1.1)):
        p, d = along(stem, f)
        for k in range(many):
            a = TAU * k / many + rng.uniform(-.14, .14)
            out = Vector((math.cos(a), .42 + .30 * up + .25 * math.sin(a), math.sin(a) * .85 + up * .25)).normalized()
            under = out.z < -.25 or rng.random() < .12
            g = blend("#c3c8b6", "#dadccb", rng.random()) if under else blend("#6f8260", "#8b996c", rng.random())
            h.leaf(p, out, long * rng.uniform(.85, 1.05), long * .135, g, strap, rng.uniform(-.5, .5), .35, .22, rng.uniform(-.06, .06), .5, n=12, edge=blend(g, "#c9c79a", .35))
    p, d = along(stem, 1)
    for k in range(8):                       # this year's, still folded and pale
        a = TAU * k / 8 + .3
        h.leaf(p, (math.cos(a) * .5, .85, math.sin(a) * .4 + .3), .17, .035, "#a9b07c", strap, 0, .1, .3, n=8)
    return h


def spinifex(seed):
    h, rng = Heap(seed), random.Random(seed)
    for k in range(150):
        x = .5 + rng.gauss(0, .055)
        a = math.pi / 2 - (x - .5) * 3.0 + rng.gauss(0, .42)
        a = max(.22, min(math.pi - .22, a))
        side = 1 if a < math.pi / 2 else -1
        long = rng.uniform(.45, .90) * (1 - .22 * abs(a - math.pi / 2))
        curl = -side * rng.uniform(.1, 1.0) * abs(a - math.pi / 2 + rng.uniform(-.3, .3))
        t = bent((x, -.01, rng.uniform(-.08, .08)), a, long, curl, 9, lift=rng.uniform(-.2, .2))
        t = [q for q in t if .012 < q.x < .988 and q.y < .985]
        if len(t) < 4:
            continue
        g = blend("#8f9a72", "#b9b487", rng.random()) if rng.random() < .62 else blend("#cdbb86", "#e3d4a2", rng.random())
        rows, cols = [], []
        for i, p in enumerate(t):
            f = i / (len(t) - 1)
            d = (t[min(i + 1, len(t) - 1)] - t[max(i - 1, 0)]).normalized()
            w = Vector((-d.y, d.x, 0)) * .0085 * blade(f)
            c = blend(blend(g, "#6f6646", .55 * (1 - f) ** 2), "#e6d9ae", f * f * .6)
            rows.append([p - w, p + Vector((0, 0, .004)), p + w])
            cols.append([c, blend(c, "#ffffff", .12), c])
        h.grid(rows, cols)
    return h


def wattle(seed):
    h, rng = Heap(seed), random.Random(seed)
    stem = bent((.5, 0, 0), math.pi / 2, .84, -.12)
    h.rod(stem, [.010, .009, .008, .007, .006, .005, .003], "#8f7a55")
    twigs = [(stem, .15, 1)]
    for k in range(6):
        p, _ = along(stem, .12 + .12 * k)
        side = 1 if k % 2 else -1
        t = bent(p, math.pi / 2 - side * rng.uniform(.6, .95), rng.uniform(.34, .42) * (1 - .06 * k), side * .3, lift=rng.uniform(-.1, .3))
        h.rod(t, .0045, "#8f8a55")
        twigs.append((t, .2, .55))
    for t, start, size in twigs:
        many = 20 if size == 1 else 13
        for k in range(many):
            p, d = along(t, start + (1 - start) * (k + .5) / many)
            s = 1 if k % 2 else -1
            out = (d * rng.uniform(.6, 1.1) + Vector((-d.y, d.x, 0)) * s * rng.uniform(.4, .9) + Vector((0, 0, rng.uniform(-.3, .5)))).normalized()
            g = blend("#86996a", "#a9b16e", rng.random())
            h.leaf(p, out, rng.uniform(.16, .22), rng.uniform(.036, .046), g, lambda v: math.sin(math.pi * min(1, v * .92 + .04)) ** .8, rng.uniform(-.6, .6), .15, .06, s * rng.uniform(-.1, .12), .30, n=8)
            if rng.random() < .30:           # a catkin where the leaf joins
                a = (d * .5 + Vector((-d.y, d.x, 0)) * -s * rng.uniform(.5, 1) + Vector((0, 0, .5))).normalized()
                for i in range(9):
                    q = p + a * (.012 + .0125 * i)
                    h.blob(q, rng.uniform(.0105, .0135), blend("#f0cf4a", "#f7e27a", rng.random()), n=6)
    return h


def tangle(seed):
    """Tea-tree so thick that nothing shows through but more of it."""
    h, rng = Heap(seed), random.Random(seed)
    for k in range(3400):
        a, r = rng.uniform(0, TAU), rng.random() ** .5
        edge = .455 + .020 * math.sin(a * 5 + 1) + .018 * math.sin(a * 11) + .012 * math.sin(a * 23 + 2)
        x, y = .5 + math.cos(a) * r * edge, .5 + math.sin(a) * r * edge
        z = .30 * math.sqrt(max(0, 1 - r * r)) * rng.uniform(.2, 1)
        out = Vector((math.cos(a) * r + rng.uniform(-.9, .9), math.sin(a) * r + .5 + rng.uniform(-.7, .7), rng.uniform(-.2, .8))).normalized()
        g = blend("#7d8c62", "#a3ab78", rng.random())
        h.leaf((x, y, z), out, rng.uniform(.045, .062), rng.uniform(.018, .024), g, obovate, rng.uniform(-.8, .8), .2, .18, 0, .2, n=4)
    for k in range(22):
        a = rng.uniform(0, TAU)
        h.rod(bent((.5 + .1 * math.cos(a), .45 + .1 * math.sin(a), .1), a, .30, rng.uniform(-.5, .5), lift=.3), .004, "#8a7462")
    return h


def bracken(seed):
    h, rng = Heap(seed), random.Random(seed)
    stem = bent((.5, 0, 0), math.pi / 2, .95, .08, 10)
    h.rod(stem, [.008 * (1 - .08 * i) for i in range(11)], "#a08a52", tip="#a9b06a")
    for k in range(15):
        f = .16 + .82 * (k / 14) ** .92
        p, d = along(stem, f)
        for s in (-1, 1):
            long = (.50 * (1 - f) ** .82 + .02) * rng.uniform(.92, 1.05)
            t = bent(p, math.pi / 2 - s * (1.18 - .35 * f), long, s * -.30, 8, lift=rng.uniform(-.12, .12))
            h.rod(t, [.0035 * (1 - .1 * i) for i in range(9)], "#a5a263", seg=5)
            many = max(4, int(long / .023))
            for i in range(many):
                g_ = (i + .5) / many
                q, e = along(t, g_)
                for w in (-1, 1):
                    size = (.085 * (1 - g_) ** .75 + .008) * min(1, long / .25 + .25)
                    out = (Vector((-e.y, e.x, 0)) * w + e * .45 + Vector((0, 0, rng.uniform(-.15, .15)))).normalized()
                    c = blend("#7c9355", "#a6b368", rng.random() * .6 + .4 * f)
                    if rng.random() < .06:
                        c = blend(c, "#b98d4b", .7)
                    h.leaf(q, out, size, min(.020, .3 * size + .008), c, lambda v: (1 - v) ** .6 * (.72 + .28 * abs(math.sin(v * 15))), rng.uniform(-.25, .25), .1, .1, 0, .2, n=7)
    return h


def cone(seed, old):
    """A banksia flower, or what is left of it. Stands on its stalk in a space one wide and two tall, halved."""
    h, rng = Heap(seed), random.Random(seed)
    h.rod([(.25, 0, 0), (.25, .10, 0)], .022, "#7a6450")
    h.rod([(.25, .07, 0), (.25, .2, 0), (.25, .72, 0), (.25, .80, 0)], [.085, .115, .11, .05], "#8a7d3c" if not old else "#5a4232", 16)
    for k in range(3000 if not old else 1500):
        a, y = k * 2.39996, .09 + .73 * ((k * .7548777) % 1)
        over = max(0, (y - .70) / .12)
        out = Vector((math.cos(a), .25 + over * 1.1 if not old else rng.uniform(-.7, .4), math.sin(a)))
        if old and rng.random() < .4:
            continue
        o = Vector((.25, y, 0)) + Vector((math.cos(a), 0, math.sin(a))) * .10 * (1 - .4 * min(1, over))
        long = rng.uniform(.075, .10)
        m, e = o + out.normalized() * long * .6, o + (out.normalized() + Vector((0, .5 if not old else rng.uniform(-.8, .2), 0))).normalized() * long
        c = (blend("#d9c04a", "#efe19a", rng.random()), blend("#e9d873", "#fbf6cf", rng.random())) if not old else (blend("#8a5f3c", "#a9794e", rng.random()), blend("#a88563", "#c9a988", rng.random()))
        h.rod([o, m, e], [.0036, .0032, .0040 if not old else .0015], c[0], 4, tip=c[1])
    if old:                                   # the seed pods, some of them open
        for k in range(11):
            a, y = k * 2.4 + .5, .18 + .055 * k
            at = Vector((.25 + math.cos(a) * .125, y, math.sin(a) * .125))
            h.blob(at, .036, "#a98d74", (1, .62, 1), 10)
            h.blob(at + Vector((math.cos(a) * .02, 0, math.sin(a) * .02)), .026, "#3b2a20", (1, .32, 1), 8)
    return h


def clump(seed):
    """Two wide and one tall: scrub on a skyline, from too far off to count the leaves."""
    h, rng = Heap(seed), random.Random(seed)
    heads = [(.30, .30, .26), (.62, .42, .30), (1.0, .50, .36), (1.40, .38, .28), (1.70, .28, .24), (.82, .26, .24), (1.2, .24, .26), (.46, .18, .2), (1.55, .16, .2), (1.0, .14, .22)]
    for k, (x, y, r) in enumerate(heads):
        for j in range(3):
            t = bent((x + rng.uniform(-.05, .05), -.02, -.1), math.pi / 2 + rng.uniform(-.3, .3), y + r * .4, rng.uniform(-.3, .3))
            h.rod(t, .010, "#8f8272")
        tone = blend("#6f8058", "#b0b27a", rng.random())
        for i in range(900):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)))).normalized()
            q = Vector((x, y, k * .02)) + Vector((d.x * r, d.y * r * .78, d.z * r * .5)) * rng.uniform(.72, 1.0) * (1 + .14 * math.sin(d.x * 9 + k) * math.sin(d.y * 8))
            if q.y < 0 or not .03 < q.x < 1.97 or q.y > .97:
                continue
            out = (d + Vector((rng.uniform(-.6, .6), rng.uniform(-.2, .8), rng.uniform(-.3, .5)))).normalized()
            h.leaf(q, out, rng.uniform(.045, .07), .024, blend(tone, "#c0bf8c", rng.random() * .4), obovate, rng.uniform(-.7, .7), .2, .1, rib=0, n=3)
    return h


def wrack(seed):
    """Two wide, one tall. The sea is at the top of it."""
    h, rng = Heap(seed), random.Random(seed)
    line = lambda x: .50 + .10 * math.sin(math.pi * x) + .045 * math.sin(math.pi * 3 * x + 1) + .02 * math.sin(math.pi * 7 * x)
    for k in range(420):                      # sea grass
        x, w = rng.uniform(0, 2), rng.gauss(0, .052)
        a = rng.gauss(0, .7) + (math.pi if rng.random() < .5 else 0)
        t = bent((x, line(x) + w, .004 + rng.random() * .02), a, rng.uniform(.10, .30), rng.uniform(-1.2, 1.2), 6)
        c = rng.choice(("#5d5236", "#7d6e49", "#968660", "#4a4030", "#b3a380", "#69704a"))
        h.rod(t, [.0030, .0034, .0034, .0034, .003, .0024, .001], c, 4)
    for k in range(20):                       # kelp, in straps
        x = rng.uniform(0, 2)
        t = bent((x, line(x) + rng.gauss(0, .04), .02), rng.uniform(-.6, .6) + (math.pi if k % 2 else 0), rng.uniform(.16, .36), rng.uniform(-1.6, 1.6), 10)
        c = blend("#4a3318", "#8a6428", rng.random())
        rows, cols = [], []
        for i, p in enumerate(t):
            d = (t[min(i + 1, 10)] - t[max(i - 1, 0)]).normalized()
            w = Vector((-d.y, d.x, 0)) * .021 * math.sin(math.pi * (i + .6) / 11.2) ** .5
            up = Vector((0, 0, .012 * abs(math.sin(i * 1.3))))
            rows.append([p - w + up * .3, p + up, p + w - up * .2])
            cols.append([blend(c, "#2c1e10", .3), blend(c, "#b88f45", .25), c])
        h.grid(rows, cols)
    for k in range(26):                       # Neptune's necklace
        x = rng.uniform(0, 2)
        t = bent((x, line(x) + rng.gauss(0, .06), .02), rng.uniform(0, TAU), rng.uniform(.06, .13), rng.uniform(-2, 2), 9)
        for p in t:
            h.blob(p, rng.uniform(.0055, .0085), blend("#6d6a34", "#99914a", rng.random()), n=8)
    for k in range(9):
        x = rng.uniform(0, 2)
        h.rod(bent((x, line(x) + rng.gauss(0, .06), .025), rng.uniform(0, TAU), rng.uniform(.08, .26), rng.uniform(-.5, .5)), [.006, .006, .005, .005, .004, .004, .002], "#a4988a", tip="#cfc5b5")
    for k in range(90):                       # shells, and pieces of them
        x = rng.uniform(0, 2)
        h.blob((x, line(x) + rng.gauss(0, .11), .006), rng.uniform(.004, .013), rng.choice(("#f3ead8", "#e6c9b0", "#d8b7a4", "#f7f3ea", "#b8a5a0", "#c9c2b4")), (1, rng.uniform(.5, .9), .4), 9)
    for k in range(3):                        # cuttlebone
        x = .3 + .66 * k + rng.uniform(-.1, .1)
        a = rng.uniform(0, TAU)
        h.blob((x, line(x) + rng.uniform(-.09, .09), .02), .040, "#f6f3ea", (1, .36, .25), 14, turn=Matrix.Rotation(a, 3, "Z"))
    h.again(2)
    h.v, keep = h.v, None
    m = Heap(0)
    m.v, m.f, m.c = [(x - 2, y, z) for x, y, z in h.v[:len(h.v) // 2]], h.f[:len(h.f) // 2], h.c[:len(h.c) // 2]
    n = len(h.v)
    h.v, h.c, h.f = h.v + m.v, h.c + m.c, h.f + [tuple(i + n for i in f) for f in m.f]
    return h


def litter(seed):
    h, rng = Heap(seed), random.Random(seed)

    def somewhere():
        a, r = rng.uniform(0, TAU), .47 * rng.random() ** .62
        return Vector((.5 + math.cos(a) * r, .5 + math.sin(a) * r, .002 + .02 * rng.random()))
    for k in range(330):
        p, a = somewhere(), rng.uniform(0, TAU)
        long = rng.uniform(.085, .14)
        q = p + Vector((math.cos(a), math.sin(a), 0)) * long
        if not (.01 < q.x < .99 and .01 < q.y < .99):
            continue
        c = rng.choice(("#a9764a", "#c29a6a", "#b7a283", "#8a5a3c", "#9c8d74", "#c77f5a", "#8d9468", "#d0b48a"))
        h.leaf(p, (math.cos(a), math.sin(a), rng.uniform(-.05, .15)), long, long * .15, c, sickly, rng.uniform(-.5, .5), rng.uniform(-.4, .6), .15, rng.uniform(-.24, .24), .30, n=8)
    for k in range(26):
        p, a = somewhere(), rng.uniform(0, TAU)
        t = [q for q in bent(p, a, rng.uniform(.08, .28), rng.uniform(-.6, .6)) if .01 < q.x < .99 and .01 < q.y < .99]
        if len(t) > 2:
            h.rod(t, .0032, rng.choice(("#9a8a78", "#7a6450", "#b9aa96")), 5)
    for k in range(9):                        # bark, in curls
        p, a, w = somewhere() + Vector((0, 0, .012)), rng.uniform(0, TAU), rng.uniform(.006, .013)
        t = bent(p, a, rng.uniform(.14, .26), rng.uniform(-.9, .9), 8)
        if not all(.03 < q.x < .97 and .03 < q.y < .97 for q in t):
            continue
        side = Vector((-math.sin(a), math.cos(a), 0))
        rows = [[q + side * w * (.35 + .65 * math.sin(math.pi * (i + 1) / 10) + rng.uniform(-.12, .12)) * s + Vector((0, 0, w * abs(s) * .9)) for s in (-1, -.6, 0, .6, 1)] for i, q in enumerate(t)]
        h.grid(rows, [[blend("#c99b78", "#8d6448", abs(s)) for s in (-1, -.6, 0, .6, 1)]] * len(rows))
    for k in range(22):                       # gumnuts
        p = somewhere()
        h.blob(p, .0095, "#8a6d52", (1, .85, .8), 9)
        h.blob(p + Vector((0, 0, .005)), .005, "#3a2a1e", (1, 1, .6), 8)
    return h


def pigface(seed):
    h, rng = Heap(seed), random.Random(seed)
    heads = []
    for k in range(120):
        a = k * 2.39996
        r = (.33 + .085 * math.sin(a * 3 + 1) + .05 * math.sin(a * 7)) * math.sqrt((k + .5) / 120)
        heads.append((.5 + math.cos(a) * r + rng.uniform(-.03, .03), .5 + math.sin(a) * r + rng.uniform(-.03, .03), .02 + .10 * (1 - 2 * r) + rng.uniform(0, .03)))
    for k in range(9):                        # and runners, on their way somewhere
        a = rng.uniform(0, TAU)
        t = bent((.5 + math.cos(a) * .26, .5 + math.sin(a) * .26, .01), a, rng.uniform(.10, .18), rng.uniform(-.7, .7))
        h.rod(t, .0045, "#a0604a", 6)
        heads += [(*along(t, f)[0][:2], .012) for f in (.5, .98)]
    for x, y, z in heads:
        a0 = rng.uniform(0, TAU)
        red = rng.random()
        for ring, up, long in ((0, .35, .078), (1, .75, .068), (2, 1.6, .046)):
            for s in range(3 if ring < 2 else 2):
                a = a0 + ring * 1.1 + TAU * s / (3 if ring < 2 else 2)
                d = Vector((math.cos(a), math.sin(a), up)).normalized()
                p = Vector((x, y, z))
                e = p + d * long
                g = blend("#7f9a5c", "#a8b872", rng.random())
                h.rod([p, p.lerp(e, .35) + Vector((0, 0, .004)), p.lerp(e, .75) + Vector((0, 0, .006)), e], [.0085, .0125, .0095, .001], g, 3 if ring else 4, tip=blend(g, "#c4604f", .2 + .7 * red * red))
    for k in (5, 17, 31, 44, 58, 77, 92, 111):
        x, y, z = heads[k]
        c = Vector((x + rng.uniform(-.02, .02), y + rng.uniform(-.02, .02), z + .065))
        for ring, long in ((0, .046), (1, .037), (2, .028)):
            for i in range(22):
                a = TAU * (i + ring * .33) / 22
                h.leaf(c, (math.cos(a), math.sin(a), .12 + .22 * ring), long * rng.uniform(.88, 1.05), .0065, blend("#d8479f", "#ef7cc0", rng.random()), strap, 0, .15, .05, rib=.1, tip="#f3a3d4", n=5)
        h.blob(c + Vector((0, 0, .010)), .012, "#f4e27a", (1, 1, .6), 10)
    return h


def sheet(name, cells, wide=1024, tall=1024):
    """cells: (heap, its box, where in the picture: left, top, width, height)."""
    out = np.zeros((tall, wide, 4))
    for heap, box, (x, y, w, h) in cells:
        out[y:y + h, x:x + w] = spread(shoot(heap, box, w, h))
    save(name, out)


if wanted("bush"):
    sheet("bush_cut.png", [(tea_tree(5), (0, 0, 1, 1), (0, 0, 512, 512)), (gum(8), (0, 0, 1, 1), (512, 0, 512, 512)),
                           (banksia(3), (0, 0, 1, 1), (0, 512, 512, 512)), (spinifex(4), (0, 0, 1, 1), (512, 512, 512, 512))])
if wanted("coast"):
    sheet("coast_cut.png", [(wattle(6), (0, 0, 1, 1), (0, 0, 512, 512)), (tangle(2), (0, 0, 1, 1), (512, 0, 512, 512)), (bracken(9), (0, 0, 1, 1), (0, 512, 512, 512)),
                            (cone(1, False), (0, 0, .5, 1), (512, 512, 128, 256)), (cone(2, True), (0, 0, .5, 1), (640, 512, 128, 256)), (clump(7), (0, 0, 2, 1), (512, 768, 512, 256))])
if wanted("ground"):
    sheet("ground_cut.png", [(wrack(3), (0, 0, 2, 1), (0, 0, 1024, 512)), (litter(5), (0, 0, 1, 1), (0, 512, 512, 512)), (pigface(4), (0, 0, 1, 1), (512, 512, 512, 512))])

# -- what repeats -----------------------------------------------------------------------------------------------------
dice = np.random.default_rng(39)


def cloud(n, power, low=1, high=9999, stretch=(1, 1), m=None):
    """m rows of n, repeating both ways."""
    m = m or n
    fx, fy = np.meshgrid(np.fft.fftfreq(n, 1 / n) * stretch[0], np.fft.fftfreq(m, 1 / m) * stretch[1] * n / m)
    far = np.maximum(np.hypot(fx, fy), 1)
    out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((m, n))) * far ** -power * (far >= low) * (far <= high)))
    return (out - out.mean()) / out.std()


def bumps(name, height, k):
    dx, dy = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k, (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * k
    n = np.dstack([dx, -dy, np.ones_like(dx)])  # rows go down here
    save(name, n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5)


def crystals(n, across, m=None, warp=0):
    """How far each point is from the nearest of a jittered lattice of points, from the next nearest, and which it is."""
    m = m or n
    down = round(across * m / n)
    px, py = dice.random((down, across)), dice.random((down, across))
    y, x = np.mgrid[0:m, 0:n].astype(np.float32)
    x, y = x * across / n, y * down / m
    if warp:
        x, y = x + warp * cloud(n, 1.4, 4, 90, m=m), y + warp * cloud(n, 1.4, 4, 90, m=m)
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    best, second, who = np.full((m, n), 9.0), np.full((m, n), 9.0), np.zeros((m, n), int)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cx, cy = (ix + a) % across, (iy + b) % down
            d = np.hypot(ix + a + px[cy, cx] - x, iy + b + py[cy, cx] - y)
            near = d < best
            second = np.where(near, best, np.minimum(second, d))
            who, best = np.where(near, cy * across + cx, who), np.where(near, d, best)
    return best, second, who


smooth = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
N = 1024
if wanted("granite"):
    # Wilsons Promontory granite is coarse: pale feldspar the size of a fingernail, grey quartz between, black mica.
    def speckle(n, across, m=None):
        best, second, who = crystals(n, across, m, .06)
        luck = dice.random(who.max() + 1)[who]
        shade = dice.normal(0, 1, who.max() + 1)[who]
        fine, _, tiny = crystals(n, across * 2, m)
        mica = (dice.random(tiny.max() + 1)[tiny] < .085) & (fine < .55)
        tone = np.where(luck < .58, .885 + .022 * shade, np.where(luck < .90, .80 + .028 * shade, .85 + .02 * shade))
        warm = np.where((luck > .90), .040, np.where(luck < .58, .020, .004))
        tone = np.where(mica, .52, tone) * (1 + .018 * cloud(n, .4, 60, m=m))
        edge = smooth(second - best, 0, .14)
        return tone * (.93 + .07 * edge), warm, edge, luck, mica
    tone, warm, edge, luck, mica = speckle(N, 84)
    blot, pit, grit = cloud(N, 1.7, 2, 40), cloud(N, .9, 10, 90), cloud(N, .5, 60)
    hollow = smooth(pit, 1.1, 2.4)
    tone = tone * (1 + .035 * blot) * (1 - .22 * hollow)
    save("granite_c.jpg", np.dstack([tone + warm, tone + warm * .15, tone - warm * .9 - .012]))
    bumps("granite_n.jpg", edge * .9 + luck * .8 - mica * 1.0 + grit * .28 + pit * .55 + blot * 2.0 - hollow * 3.2, .30)

if wanted("skin"):
    # A gum's bark comes off in plates, and every plate leaves a new colour.
    def plates(low, high, cut, wide=.10):
        return smooth(cloud(N, 1.9, low, high, (1.0, 4.2)) + .05 * cloud(N, .8, 30, 300, (1, 2)), cut, cut + wide)
    base = np.array([.90, .855, .77])
    rgb = np.ones((N, N, 3)) * base
    under = np.zeros((N, N))
    for low, high, cut, colour, deep in ((2, 40, .35, (.84, .77, .67), 1), (2, 60, .65, (.77, .765, .725), 1), (3, 60, 1.0, (.81, .69, .57), 2), (3, 70, 1.25, (.68, .675, .60), 1), (4, 80, 1.75, (.55, .46, .39), 3)):
        k = plates(low, high, cut)
        rgb = rgb * (1 - k[..., None]) + np.array(colour) * k[..., None]
        under = under * (1 - k) + deep * k
    grit = cloud(N, .6, 60)
    rgb *= (1 + .025 * grit + .022 * cloud(N, 1.0, 10, 200))[..., None]
    save("skin_c.jpg", np.clip(rgb, 0, 1))
    bumps("skin_n.jpg", under * 1.5 + .25 * grit + .5 * cloud(N, 1.2, 8, 120), .35)

if wanted("shore"):
    # Dry sand that somebody walked on last week, and the wind since.
    grain, soft_ = cloud(N, .15, 120), cloud(N, 1.5, 4, 40)
    best = crystals(N, 9)[0]
    dent = np.clip(1 - best / .34, 0, 1) ** 1.5 * (.5 + .5 * smooth(cloud(N, 1.5, 2, 12), -.6, .8))
    y, x = np.mgrid[0:N, 0:N] / N * TAU
    wind = np.sin(y * 13 + x * 2 + 1.1 * cloud(N, 2.0, 2, 14)) * smooth(cloud(N, 1.8, 1, 8), -.4, 1.2)
    bits = dice.random((N, N)) > .99955
    for _ in range(2):
        bits = bits | np.roll(bits, 1, 0) | np.roll(bits, 1, 1)
    tone = .885 + .040 * grain + .016 * soft_ - .055 * dent + .014 * wind
    rgb = np.dstack([tone, tone * .982, tone * .950])
    rgb = np.where(bits[..., None], rgb * .35 + .62, rgb)
    save("shore_c.jpg", np.clip(rgb, 0, 1))
    bumps("shore_n.jpg", grain * .20 + soft_ * 2.0 - dent * 9 + wind * 1.7 + bits * 1.2, .32)

if wanted("ripple"):
    # What the ebb leaves: ridges a hand apart, steep on the side of the land, water lying between.
    y, x = np.mgrid[0:N, 0:N] / N
    bend = .11 * cloud(N, 2.1, 1, 9) + .035 * cloud(N, 1.6, 5, 30)
    p = (y * 17 + bend * 5.5) % 1
    ridge = np.where(p < .68, p / .68, (1 - p) / .32) ** 1.25
    ridge = ridge * (.35 + .65 * smooth(cloud(N, 1.8, 2, 12), -1.4, .5))
    grain, soft_ = cloud(N, .2, 120), cloud(N, 1.6, 3, 30)
    tone = .80 + .075 * (ridge - .5) + .026 * grain + .018 * soft_
    save("ripple_c.jpg", np.dstack([tone, tone * .985, tone * .955]))
    bumps("ripple_n.jpg", ridge * 7.5 + grain * .12 + soft_ * 1.5, .30)

if wanted("prints"):
    # One left, one right, going up. The heel goes in deepest, and the sand it pushed aside stands round it.
    n, m = 512, 1024
    y, x = np.mgrid[0:m, 0:n].astype(float)
    x, y = x / n * .75, (1 - y / m) * 1.5          # metres
    wob = cloud(n, 1.4, 4, 60, m=m)

    def oval(cx, cy, rx, ry, a=0.0):
        c, s = math.cos(a), math.sin(a)
        u, w = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
        return np.hypot(u / rx, w / ry)
    deep, ring = np.zeros((m, n)), np.zeros((m, n))
    for side, cx, cy in ((1, .47, .36), (-1, .28, 1.11)):
        foot = [(oval(cx, cy - .085, .036, .042), 1.0), (oval(cx + side * .016, cy + .0, .028, .075, side * .05), .55), (oval(cx, cy + .062, .049, .046, side * .15), .9)]
        foot += [(oval(cx - side * (.036 - .020 * k), cy + .128 - .006 * k * k + .004 * k, .0135 - .0014 * k, .015 - .0016 * k), .75) for k in range(5)]
        for d, how in foot:
            d = d + .07 * wob
            deep = np.maximum(deep, how * (1 - smooth(d, .55, 1.08)))
        near = np.minimum.reduce([(d - 1) * min(1, .6) for d, _ in foot[:3]]) + .05 * wob
        ring = np.maximum(ring, np.exp(-((near - .10) / .14) ** 2))
    grain = cloud(n, .15, 120, m=m)
    tone = .885 + .040 * grain - .26 * deep + .05 * ring
    alpha = np.clip(deep * 3 + ring * 1.1 - .12, 0, 1)
    save("prints_c.png", np.dstack([np.clip(np.dstack([tone, tone * .98, tone * .945]), 0, 1) ** 2.2, alpha]))
    bumps("prints_n.jpg", grain * .2 - deep * 16 + ring * 4, .32)

if wanted("foam"):
    n, h = 1024, 512
    best, second, _ = crystals(n, 21)
    bent_ = np.mgrid[0:n, 0:n].astype(float) + np.stack([cloud(n, 1.3, 3, 60), cloud(n, 1.3, 3, 60)]) * 9
    lace = ((second - best) * 49)[bent_[0].astype(int) % n, bent_[1].astype(int) % n] + 2.2 * cloud(n, .9, 8, 200)
    edge = np.clip(1 - lace / 10, 0, 1)[:h] ** .8                 # lace: the walls between bubbles, pulled about
    v = np.linspace(1, 0, h)[:, None]                              # 1 at the top of the picture, where the wave came from
    mess = cloud(n, 1.5, 2, 60)[:h]
    front = np.exp(-((v - .13 - .035 * mess) / .055) ** 2)         # the lip of it
    alpha = np.clip(edge * (1.12 - .80 * v) + 1.25 * front - np.clip((.075 + .035 * mess - v) * 40, 0, 2), 0, 1) * np.clip((1 - v) * 6, 0, 1)
    grey = np.clip(.86 + .10 * edge + .05 * mess, 0, 1) ** 2.2
    save("foam_cut.png", np.dstack([grey, grey, grey, alpha]))

if wanted("scrub"):
    # Eleven metres of hillside from straight above: every bush is a few hundred leaves.
    W = 11.0
    h, rng = Heap(12), random.Random(12)
    placed = []
    for k in range(5200):
        r = rng.uniform(.30, .95) * (.55 if k > 1500 else 1)
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        if any(math.hypot(min(abs(x - a), W - abs(x - a)), min(abs(y - b), W - abs(y - b))) < (r + c) * .66 for a, b, c in placed):
            continue
        placed.append((x, y, r))
    print("[bush] scrub", len(placed))
    kinds = ("#6f7f4e", "#7c8a55", "#5f7348", "#8d9560", "#6a7a58", "#a0a06a", "#8f9a80")
    for x, y, r in placed:
        c, high = rng.choice(kinds), r * rng.uniform(.8, 1.25)
        dead = False
        lumps = [(rng.uniform(0, TAU), rng.uniform(.2, .6)) for _ in range(5)]
        for i in range(int(430 * r * r + 150 * r + 50)):
            a, q = rng.uniform(0, TAU), math.sqrt(rng.random())
            lump = 1 + .22 * sum(math.exp(-((q * math.cos(a) - l * math.cos(b)) ** 2 + (q * math.sin(a) - l * math.sin(b)) ** 2) * 14) for b, l in lumps)
            z = high * math.sqrt(max(0, 1 - q * q * .97)) * lump * rng.uniform(.86, 1.02)
            d = Vector((math.cos(a) * q, math.sin(a) * q, .8)) + Vector((rng.uniform(-.6, .6), rng.uniform(-.6, .6), 0))
            t = Vector((-d.y, d.x, 0)) * rng.choice((-1, 1)) + Vector((d.x, d.y, -.3)) * rng.uniform(-1, 1)
            if dead:
                h.rod([(x, y, high * .3), (x + math.cos(a) * r * q, y + math.sin(a) * r * q, z)], .012, "#d8d0c0", 3)
            else:
                h.leaf((x + math.cos(a) * r * q, y + math.sin(a) * r * q, z), t, rng.uniform(.13, .20), rng.uniform(.08, .11), blend(c, "#c4be86", (z / high) ** 2 * .45 * rng.random() + .06), obovate, 0, .3, .1, rib=0, n=3, toward=d.normalized())
    base, size = (list(h.v), list(h.f), list(h.c)), len(h.v)
    for dx in (-W, 0, W):
        for dy in (-W, 0, W):
            if (dx, dy) != (0, 0):
                keep = [i for i, (x, y, z) in enumerate(base[0]) if -1.6 < x + dx < W + 1.6 and -1.6 < y + dy < W + 1.6]
                new = {i: len(h.v) + k for k, i in enumerate(keep)}
                h.v += [(base[0][i][0] + dx, base[0][i][1] + dy, base[0][i][2]) for i in keep]
                h.c += [base[2][i] for i in keep]
                h.f += [tuple(new[i] for i in f) for f in base[1] if all(i in new for i in f)]
    g = 24                                    # grass and sand between
    pts = [[(-2 + (W + 4) * i / g, -2 + (W + 4) * j / g, 0) for j in range(g + 1)] for i in range(g + 1)]
    h.grid(pts, [[linear("#7d7450")] * (g + 1)] * (g + 1))
    look = shoot(h, (0, 0, W, W), N, N, .85, .9)
    high = shoot(h, (0, 0, W, W), N, N, depth=(0, 1.5))
    save("scrub_c.jpg", encode(look[..., :3] * 1.25))
    bumps("scrub_n.jpg", high[..., 0] * 26, .30)
print("[bush] done")
