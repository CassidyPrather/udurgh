"""Pictures of what is far off, taken of shapes that nobody has to draw every frame. Run after make_textures.py with

    blender -b --factory-startup -P Art/rooms/TheKeelhouse/make_far.py [-- trees yard]

far_trees_cut.png   eight drowned trees, four by two, with the evening round their feet
yard_cut.png        the Keelhouse itself: the west half above, the east half below
Both are of colours that nothing lights. They are kept as parts of POWER, as horizon.py keeps its own, so that dark is not rounded off."""
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "lib")]
import bpy
import horizon
import numpy as np
from drowned import drowned
from kit import AXES, REPO, Room, mix, rgb
from mathutils import Vector, noise

OUT = REPO / "Assets/Udurgh/Rooms/TheKeelhouse/Textures"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["trees", "yard"]
POWER, AIR = dict(trees=.5, yard=1.0), np.array(horizon.linear("#b0567f", .85), np.float32)
r = Room("TheKeelhouse", seed=2)
r.mat("trunk", "#ffffff", tex="trunk_big", tile=1.5)
r.mat("beard", "#ffffff", tex="beard_cut", cutout=.45, twosided=True)
r.mat("iron_far", "#ffffff", tex="hull_big", tile=3.6)
r.mat("lit", "#ffffff", glow="#ffc27a", power=1)
scene = bpy.context.scene
scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.transparent_max_bounces, scene.cycles.max_bounces = "CYCLES", 128, False, 64, 3
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "METAL"):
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
scene.render.film_transparent = True
scene.view_settings.view_transform = "Raw"
scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"
# What is left of the evening: rose along the ground, violet overhead, and the moon behind the left shoulder of everything.
world = scene.world = bpy.data.worlds.new("w")
world.use_nodes = True
n, link = world.node_tree.nodes, world.node_tree.links.new
g, s, m = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
link(g.outputs["Generated"], s.inputs[0]); link(s.outputs[2], m.inputs[0]); link(m.outputs[0], n["Background"].inputs[0])
e = m.color_ramp.elements
e[0].color, e[0].position, e[1].color, e[1].position = (.42, .11, .24, 1), 0, (.20, .20, .50, 1), .55
n["Background"].inputs[1].default_value = .62
moon = bpy.data.objects.new("moon", bpy.data.lights.new("moon", "SUN"))
moon.data.color, moon.data.energy, moon.data.angle = (.66, .74, 1), 1.5, .03
moon.rotation_euler = (AXES.to_3x3() @ Vector((.72, -.50, .10))).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(moon)
cam = scene.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
cam.data.type, cam.data.clip_end = "ORTHO", 400
scene.collection.objects.link(cam)
blend = {}


def dress(name):
    spec, mt = r._spec(name), blend[name]
    mt.use_nodes = True
    n, link = mt.node_tree.nodes, mt.node_tree.links.new
    n.clear()
    o, d, paint = (n.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfDiffuse", "VertexColor"))
    paint.layer_name = "Col"
    if spec.get("glow"):
        e = n.new("ShaderNodeEmission")
        k = n.new("ShaderNodeMix")
        k.data_type, k.blend_type, k.inputs[0].default_value = "RGBA", "MULTIPLY", 1
        link(paint.outputs[0], k.inputs[6]); k.inputs[7].default_value = (*rgb(spec["glow"]), 1)
        link(k.outputs[2], e.inputs[0]); link(e.outputs[0], o.inputs[0])
        return
    t, k = n.new("ShaderNodeTexImage"), n.new("ShaderNodeMix")
    where = [OUT / (spec["tex"] + e) for e in ("_c.jpg", ".png", ".jpg")]
    t.image = bpy.data.images.load(str(next(w for w in where if w.exists())), check_existing=True)
    k.data_type, k.blend_type, k.inputs[0].default_value = "RGBA", "MULTIPLY", 1
    link(paint.outputs[0], k.inputs[6]); link(t.outputs[0], k.inputs[7]); link(k.outputs[2], d.inputs[0])
    bump = OUT / (spec["tex"] + "_n.jpg")
    if bump.exists():
        b, nm = n.new("ShaderNodeTexImage"), n.new("ShaderNodeNormalMap")
        b.image = bpy.data.images.load(str(bump), check_existing=True)
        b.image.colorspace_settings.name = "Non-Color"
        link(b.outputs[0], nm.inputs[1]); link(nm.outputs[0], d.inputs["Normal"])
    last = d.outputs[0]
    if spec.get("cutout"):
        q, c, e = n.new("ShaderNodeMath"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
        q.operation, q.inputs[1].default_value = "GREATER_THAN", spec["cutout"]
        link(t.outputs[1], q.inputs[0]); link(q.outputs[0], e.inputs[0]); link(c.outputs[0], e.inputs[1]); link(last, e.inputs[2])
        last = e.outputs[0]
    link(last, o.inputs[0])


def shoot(part, wide, tall, w, h, middle=0.0, foot=0.0):
    """The part from in front (from -z), wide by tall metres round x = middle, its foot at the bottom. Twice as fine, then halved."""
    part.sheet(lambda u, v: (0, -90, 0), 1, 1, part.slots[0], colour="#ffffff")  # so that there are colours, whatever it is made of
    ob = part._object(blend)
    for name in part.slots:
        dress(name)
    # A camera is as wide as it is told: the other way is made up with the shape of its points.
    scene.render.resolution_x, scene.render.resolution_y = w * 2, h * 2
    scene.render.pixel_aspect_x, scene.render.pixel_aspect_y = 1, max(1, (tall / h) / (wide / w))
    cam.data.sensor_fit, cam.data.ortho_scale = "HORIZONTAL", wide
    to = AXES.to_3x3() @ Vector((middle, foot + tall / 2, 0))
    eye = AXES.to_3x3() @ Vector((middle, foot + tall / 2, -120))
    cam.location, cam.rotation_euler = eye, (to - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(pathlib.Path(bpy.app.tempdir) / "one.exr")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(scene.render.filepath)
    p = np.array(im.pixels, np.float32).reshape(h * 2, w * 2, 4)
    bpy.data.images.remove(im)
    bpy.data.objects.remove(ob)
    p = (p[0::2, 0::2] + p[1::2, 0::2] + p[0::2, 1::2] + p[1::2, 1::2]) / 4
    p[..., :3] /= np.maximum(p[..., 3:], 1e-3)
    return p


def misty(p, tall, up, most, foot=0.0):
    """The evening lies on the water and thins out going up."""
    h = np.linspace(foot, foot + tall, len(p))
    f = (np.clip(1 - h / up, 0, 1) ** 1.3 * most)[:, None, None]
    p[..., :3] = p[..., :3] * (1 - f) + AIR * f
    return p


def save(sheet, name, power):
    a = sheet[..., 3] > .4
    c, known = sheet[..., :3] * a[..., None], a.astype(np.float32)
    for _ in range(20):  # under what is cut away, the colour next to it
        s = sum(np.roll(c, d, (0, 1)) for d in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        k = sum(np.roll(known, d, (0, 1)) for d in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        new = (known == 0) & (k > 0)
        c[new], known[new] = s[new] / k[new][..., None], 1
    c[known == 0] = c[a].mean(0)
    print("[far]", name, "mean", c[a].mean(0).round(3), "covers", round(float(a.mean()), 2))
    c = np.clip(c / power, 0, 1)
    c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0], alpha=True)
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels = np.dstack([c, sheet[..., 3]]).astype(np.float32).ravel()
    im.filepath_raw, im.file_format = str(OUT / name), "PNG"
    im.save()


V = lambda *a: Vector(a)
lerp = lambda a, b, k: a + (b - a) * k
if "trees" in ONLY:
    sheet = np.zeros((1024, 1024, 4), np.float32)
    for i, (kind, high, seed) in enumerate((("lip", 7.6, 31), ("fork", 7.8, 32), ("snag", 6.8, 33), ("lip", 7.0, 34), ("fork", 7.2, 37), ("snag", 5.2, 36), ("lip", 6.0, 39), ("snag", 7.4, 38))):
        p = r.part("tree")
        drowned(p, (0, 0), high, seed, kind, True, eye=(0, -20), gills=None)
        got = misty(shoot(p, 5.0, 10.0, 256, 512, foot=-1.05), 10, 2.6, .24)
        got[:, [0, 1, -1, -2], 3] = 0
        got[-2:, :, 3] = 0
        y, x = 512 * (1 - i // 4), 256 * (i % 4)
        sheet[y:y + 512, x:x + 256] = got
    save(sheet, "far_trees_cut.png", POWER["trees"])

if "yard" in ONLY:
    # A double shell a long way off, open along the top, with the flood head and its eleven pipes at one end, and the slips before it.
    # x runs from -17 to 17 here, and y from the sea. TheKeelhouse.py stands it up.
    own, p = random.Random(3), r.part("yard")
    LONG, HIGH = 27.0, 6.4
    swell = lambda u: (math.sin(math.pi * min(1, u * .86 + .10)) ** .62) * (.80 + .34 * u)

    def shell(u, v, out=0.0):
        """u along it, v from the foot of the near side up over the edge of it."""
        a = math.pi * v * .5
        return V((u - .5) * LONG - .6, (HIGH * swell(u) + out) * math.sin(a) ** .9, -(3.6 * swell(u) + out) * math.cos(a))
    iron = lambda lo, hi, k: mix(lo, hi, k)
    # Plates, each its own colour, in strakes that lap, and here and there one gone.
    nu, nv = 54, 11
    for i in range(nu):
        for j in range(nv):
            if own.random() < .035 and 2 < j:
                continue
            tone = iron("#4a3b56", "#9b7f92", own.random() ** 1.3) if own.random() > .10 else iron("#6e3a3a", "#8a5548", own.random())
            u0, u1 = (i + (j % 2) * .5) / nu, (i + 1 + (j % 2) * .5) / nu
            q = [shell(min(1, u), v / nv, .04 + .05 * (j % 2)) for u, v in ((u0, j), (u1, j), (u1, j + 1.12), (u0, j + 1.12))]
            p.mesh(q, [(0, 3, 2, 1)], "iron_far", closed=False, colour=tone)
    p.sheet(lambda u, v: shell(1 - u, 1 - v, -.35), 40, 8, "iron_far", colour="#1d1628")
    # Ribs outside it, that go on past the top like fingers.
    for i in range(26):
        u = .012 + .976 * i / 25
        w = .15 if i % 3 else .24
        line = [shell(u, v / 10, .22) for v in range(11)]
        reach = own.uniform(.4, 1.5) if own.random() < .8 else .1
        line += [line[-1] + V(0, reach * .6, .25), line[-1] + V(0, reach, .7)]
        p.tube(line, w * .55, "iron_far", seg=5, colour=iron("#5e4a66", "#a58c9e", own.random()))
    # Galleries along it, with rails and posts, and light in some of what opens on them.
    for v, u0, u1 in ((.17, .05, .96), (.36, .14, .93), (.57, .30, .80)):
        many = round((u1 - u0) * 60)
        line = [shell(lerp(u0, u1, i / many), v, .55) for i in range(many + 1)]
        p.tube(line, .07, "iron_far", seg=4, colour="#8d7388")
        p.tube([q + V(0, .42, 0) for q in line], .028, "iron_far", seg=4, colour="#a58c9e")
        for q in line[::2]:
            p.tube([q, q + V(0, .42, 0)], .024, "iron_far", seg=4, colour="#a58c9e")
        for i in range(many - 1):
            if own.random() < .34:
                q, d = line[i] + V(0, .10, .33), line[i + 1] - line[i]
                w, h = own.uniform(.13, .26), own.choice((.30, .34, .62))
                p.box((w, h, .06), tuple(q + V(0, h / 2, 0)), "lit" if own.random() < .62 else "iron_far", bevel=0, colour=iron("#8a4a22", "#ffffff", own.random()) if own.random() < .8 else "#2a2036")
    for i in range(16):  # ports low down, and ladders between the galleries
        u = own.uniform(.08, .93)
        q = shell(u, own.choice((.07, .27, .28, .47)), .12)
        p.ball(.085, tuple(q), "lit", (1, 1, .4), 8, colour=iron("#a85a28", "#ffffff", own.random()))
    for u, a, b in ((.22, .17, .36), (.47, .36, .57), (.70, .17, .36), (.61, .36, .57), (.86, 0, .17), (.34, 0, .17)):
        for s in (-.12, .12):
            p.tube([shell(u, lerp(a, b, k / 4), .62) + V(s, 0, 0) for k in range(5)], .022, "iron_far", seg=4, colour="#a58c9e")
        for k in range(1, 12):
            q = shell(u, lerp(a, b, k / 12), .62)
            p.tube([q - V(.12, 0, 0), q + V(.12, 0, 0)], .016, "iron_far", seg=3, colour="#a58c9e")
    # The flood head, and its pipes: each with bands round it, and a lip.
    for i in range(11):
        x, tall = LONG * .43 - .6 + (i - 5) * .76, (6.6, 7.9, 9.4, 8.8, 10.4, 11.3, 10.0, 9.2, 8.0, 7.2, 5.9)[i]
        z, tone = -1.0 - (i % 2) * .9, iron("#6b5470", "#a88d98", own.random())
        p.lathe([(.44, -.4), (.33, 1.6), (.27, tall - .7), (.30, tall - .45), (.42, tall - .12), (.40, tall), (.29, tall - .04), (.25, tall - .6)], (x, 0, z), "iron_far", 20, caps=False, colour=lambda q, t=tone, h=tall: mix(t, "#120d1c", 1 if math.hypot(q.x - x, q.z - z) < .295 and q.y > h - .7 else 0))
        for k in range(1, 6):
            y = tall * k / 6.3 + .2 * (i % 2)
            p.lathe([(.33, y - .06), (.40, y - .04), (.40, y + .04), (.33, y + .06)], (x, 0, z), "iron_far", 16, caps=False, colour="#7a5a5c")
        if i % 3 == 1:
            p.box((.12, .34, .06), (x, tall * .42, z - .34), "lit", bevel=0, colour="#d08a4a")
    for y in (2.4, 4.9):
        p.box((8.6, .12, .25), (LONG * .43 - .6, y, -2.35), "iron_far", bevel=0, colour="#6b5470")
    # Cranes on the slips. Whatever is thin is thick enough to last until here.
    for x, turn, high in ((-14.4, -1, 9.8), (-10.9, 1, 9.0), (4.6, 1, 8.6)):
        z = -4.6
        for s in (-.32, .32):
            p.tube([(x + s, -.5, z), (x + s * .5, high, z)], .062, "iron_far", seg=5, colour="#8a6f84")
        for k in range(12):
            a, b = lerp(0, high, k / 12), lerp(0, high, (k + 1) / 12)
            w = lambda y: .32 * (1 - .5 * y / high) * (1 if k % 2 else -1)
            p.tube([(x - w(a), a, z), (x + w(b), b, z)], .030, "iron_far", seg=4, colour="#8a6f84")
        tip, tail = V(x + turn * 4.5, high + .55, z), V(x - turn * 1.6, high - .35, z)
        for off in (0, -.42):
            p.tube([tail + V(0, off * .8, 0), V(x, high + off, z), tip + V(0, off * .15, 0)], .050, "iron_far", seg=5, colour="#8a6f84")
        for k in range(10):
            a, b = V(x, high, z).lerp(tip, k / 10), V(x, high - .42, z).lerp(tip + V(0, -.06, 0), (k + .5) / 10)
            p.tube([a, b, V(x, high, z).lerp(tip, (k + 1) / 10)], .026, "iron_far", seg=4, colour="#8a6f84")
        p.tube([V(x, high + 1.3, z), tip], .024, "iron_far", seg=4, colour="#8a6f84")
        p.tube([V(x, high + 1.3, z), tail], .024, "iron_far", seg=4, colour="#8a6f84")
        p.tube([V(x, high - .4, z), V(x, high + 1.3, z)], .05, "iron_far", seg=5, colour="#8a6f84")
        p.box((.7, .55, .6), tuple(tail + V(0, -.3, 0)), "iron_far", bevel=0, colour="#5e4a66")
        p.box((.55, .6, .5), (x + turn * .45, high - .75, z - .1), "iron_far", bevel=0, colour="#7a5a5c")
        p.box((.30, .22, .04), (x + turn * .45, high - .68, z - .37), "lit", bevel=0, colour="#ffd9a8")
        drop = own.uniform(2.6, 5.0)
        hook = V(x, high, z).lerp(tip, .86)
        p.tube([hook, hook - V(0, drop, 0)], .024, "iron_far", seg=4, colour="#6b5470")
        p.box((.8, .30, .4), tuple(hook - V(0, drop + .15, 0)), "iron_far", (0, 0, 6), bevel=0, colour="#7a5a5c")
    # At the foot of it all: sheds on piles, a jetty, and somebody's boats.
    for i in range(13):
        x, w, h = lerp(-15.8, 9.5, i / 12) + own.uniform(-.5, .5), own.uniform(.9, 1.9), own.uniform(.7, 1.5)
        z, tone = -5.6 - own.uniform(0, .6), iron("#4a3b56", "#85686f", own.random())
        p.box((w, h, 1.0), (x, .35 + h / 2, z), "iron_far", bevel=0, colour=tone)
        p.prism([(-w / 2 - .12, -.65), (w / 2 + .12, -.65), (w / 2 + .12, .65), (-w / 2 - .12, .65)], .07, (x, .35 + h, z), "iron_far", (0, 0, own.uniform(-9, 9)), colour="#a58c9e")
        if own.random() < .5:
            p.tube([(x + w * .3, .35 + h, z), (x + w * .3, .35 + h + own.uniform(.5, 1.1), z)], .05, "iron_far", seg=5, colour="#5e4a66")
        for k in range(own.choice((1, 2, 2, 3))):
            p.box((.17, .24, .04), (x + (k - .8) * .42, .35 + h * .55, z - .52), "lit", bevel=0, colour=iron("#b5622c", "#ffffff", own.random()))
        for s in (-.4, .4):
            p.tube([(x + s * w, -.5, z - .4), (x + s * w, .4, z - .4)], .05, "iron_far", seg=5, colour="#3a2f46")
    p.box((27, .09, .5), (-3, .33, -6.5), "iron_far", bevel=0, colour="#6b5470")
    for i in range(34):
        p.tube([(-16.2 + i * .8, -.5, -6.6), (-16.2 + i * .8, .33, -6.6)], .045, "iron_far", seg=5, colour="#3a2f46")
    for x in (-8.2, -1.4, 5.8):
        p.tube([(x, 0, -7.2), (x, 2.3, -7.2)], .035, "iron_far", seg=5, colour="#6b5470")
        p.mesh([(x - .9, .12, -7.2), (x + .9, .12, -7.2), (x + 1.15, .48, -7.2), (x - 1.05, .44, -7.2)], [(0, 3, 2, 1)], "iron_far", closed=False, colour="#4a3048")
    got = misty(shoot(p, 34, 12, 2048, 512), 12, 4.6, .42)
    got[-2:, :, 3] = 0
    got[:, [0, 1, -1, -2], 3] = 0
    # Round every light the damp air has some of it too.
    lum = np.clip(got[..., :3].max(-1) - .45, 0, None) * got[..., 3]
    f = lambda q, s: np.fft.irfft2(np.fft.rfft2(q) * np.exp(-2 * (np.pi * s) ** 2 * (np.fft.fftfreq(q.shape[0])[:, None] ** 2 * .53 + np.fft.rfftfreq(q.shape[1])[None] ** 2)), q.shape)
    halo = f(lum, 9) * 2.2 + f(lum, 26) * 2.6
    got[..., :3] += np.clip(halo, 0, 1)[..., None] * np.array([1.0, .50, .22])
    save(np.concatenate([got[:, 1024:], got[:, :1024]]), "yard_cut.png", POWER["yard"])
