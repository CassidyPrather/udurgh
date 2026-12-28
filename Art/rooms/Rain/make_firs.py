"""Pictures of the wood for further off, taken of the same trees that stand by the pond. Run after make_textures.py with

    blender -b --factory-startup -P Art/rooms/Rain/make_firs.py [-- near far under]

wood_cut.png    three trees for the first row beyond, and the light on them already
mist_cut.png    eight for all the rows behind that, four by two, with the mist at their feet
under_cut.png   what stands under them: sword fern, twice / salal, a young hemlock / a log that has fallen, under moss
The first two are of colours that nothing lights. They are kept as parts of POWER, as horizon.py keeps its own, so that dark is not rounded off."""
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "lib")]
import bpy
import flora
import horizon
import numpy as np
from firs import fir
from kit import AXES, REPO, Room, mix, rgb
from mathutils import Vector, noise

OUT = REPO / "Assets/Udurgh/Rooms/Rain/Textures"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
POWER, AIR = .35, horizon.linear("#74898f", .95)
DUSK = np.array((1.70, 1.60, 2.9), np.float32)     # as blue and as bright as the light is that falls on the ones by the pond
r = Room("Rain", seed=2)
r.mat("boughs", (1.45, 1.60, 1.75), tex="boughs_cut", cutout=.45, twosided=True)
r.mat("fir_bark", "#ffffff", tex="firbark", tile=1.5)
r.mat("moss_log", "#ffffff", tex="moss", tile=.8)
leafy = flora.foliage(r)
scene = bpy.context.scene
scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.transparent_max_bounces, scene.cycles.max_bounces = "CYCLES", 96, False, 64, 3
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
# An overcast sky: three times as bright overhead as along the ground, and next to nothing from below.
world = scene.world = bpy.data.worlds.new("w")
world.use_nodes = True
n, link = world.node_tree.nodes, world.node_tree.links.new
g, s, m = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMapRange")
link(g.outputs["Generated"], s.inputs[0]); link(s.outputs[2], m.inputs[0]); link(m.outputs[0], n["Background"].inputs[1])
m.inputs[1].default_value, m.inputs[2].default_value, m.inputs[3].default_value, m.inputs[4].default_value = -.25, 1, .12, 1.9
n["Background"].inputs[0].default_value = (.86, 1, 1.08, 1)
cam = scene.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
cam.data.type, cam.data.clip_end = "ORTHO", 300
scene.collection.objects.link(cam)
blend = {}


def dress(name):
    spec, mt = r._spec(name), blend[name]
    mt.use_nodes = True
    n, link = mt.node_tree.nodes, mt.node_tree.links.new
    n.clear()
    o, d, back, half, paint = (n.new("ShaderNode" + k) for k in ("OutputMaterial", "BsdfDiffuse", "BsdfTranslucent", "MixShader", "VertexColor"))
    paint.layer_name, last = "Col", paint.outputs[0]
    for source in ("tint", "tex"):
        k = n.new("ShaderNodeMix")
        k.data_type, k.blend_type, k.clamp_factor, k.inputs[0].default_value = "RGBA", "MULTIPLY", False, 1
        link(last, k.inputs[6])
        if source == "tint":
            k.inputs[7].default_value = (*rgb(spec.get("colour", "#ffffff")), 1)
        else:
            t = n.new("ShaderNodeTexImage")
            where = [f / (spec["tex"] + e) for f in (OUT, REPO / "Assets/Udurgh/Shared/Textures") for e in ("_c.jpg", ".png", ".jpg")]
            t.image = bpy.data.images.load(str(next(w for w in where if w.exists())), check_existing=True)
            link(t.outputs[0], k.inputs[7])
        last = k.outputs[2]
    link(last, d.inputs[0]); link(last, back.inputs[0])
    half.inputs[0].default_value = .22 if spec.get("cutout") else 0
    link(d.outputs[0], half.inputs[1]); link(back.outputs[0], half.inputs[2])
    last = half.outputs[0]
    if spec.get("cutout"):
        q, c, e = n.new("ShaderNodeMath"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
        q.operation, q.inputs[1].default_value = "GREATER_THAN", spec["cutout"]
        link(t.outputs[1], q.inputs[0]); link(q.outputs[0], e.inputs[0]); link(c.outputs[0], e.inputs[1]); link(last, e.inputs[2])
        last = e.outputs[0]
    link(last, o.inputs[0])


def shoot(part, wide, tall, w, h, up=1.0, foot=0.0):
    """The part from in front (from -z), wide by tall metres round x = 0, its foot at the bottom. Twice as fine, then halved."""
    ob = part._object(blend)
    for name in part.slots:
        dress(name)
    scene.render.resolution_x, scene.render.resolution_y = w * 2, h * 2
    cam.data.ortho_scale = max(wide, tall)
    to = AXES.to_3x3() @ Vector((0, foot + tall / 2, 0))
    eye = AXES.to_3x3() @ Vector((0, foot + tall / 2 + up * 2, -60))
    cam.location, cam.rotation_euler = eye, (to - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(pathlib.Path(bpy.app.tempdir) / "one.exr")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(scene.render.filepath)
    p = np.array(im.pixels, np.float32).reshape(h * 2, w * 2, 4)
    bpy.data.images.remove(im)
    bpy.data.objects.remove(ob)
    p = (p[0::2, 0::2] + p[1::2, 0::2] + p[0::2, 1::2] + p[1::2, 1::2]) / 4
    p[..., :3] /= np.maximum(p[..., 3:], 1e-3)
    p[:, [0, 1, -1, -2], 3] = 0
    p[-2:, :, 3] = 0
    return p


def save(sheet, name, power=1.0):
    a = sheet[..., 3] > .4
    c, known = sheet[..., :3] * a[..., None], a.astype(np.float32)
    for _ in range(20):  # under what is cut away, the colour next to it
        s = sum(np.roll(c, d, (0, 1)) for d in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        k = sum(np.roll(known, d, (0, 1)) for d in ((0, 1), (0, -1), (1, 0), (-1, 0)))
        new = (known == 0) & (k > 0)
        c[new], known[new] = s[new] / k[new][..., None], 1
    c[known == 0] = c[a].mean(0)
    if power == POWER:  # rain takes the colour out of things before the mist does
        g = c @ np.array([.3, .59, .11], np.float32)
        c = g[..., None] + (c - g[..., None]) * .72
    c = np.clip(c / power, 0, 1)
    print("[firs]", name, "mean", (c[a].mean(0) * power).round(3), "covers", round(float(a.mean()), 2))
    c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0], alpha=True)
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels = np.dstack([c, sheet[..., 3]]).astype(np.float32).ravel()
    im.filepath_raw, im.file_format = str(OUT / name), "PNG"
    im.save()


def tree(name, kind, seed, high=10.0, cut=None):
    p = r.part(name)
    fir(p, (0, 0, 0), high, kind, seed, many=1.5)
    if cut:  # the wind has had the top of it
        import bmesh
        bmesh.ops.delete(p.bm, geom=[v for v in p.bm.verts if v.co.y > high * cut], context="VERTS")
    return p


if not ONLY or "near" in ONLY:
    sheet = np.zeros((1024, 1024, 4), np.float32)
    for i, (kind, seed) in enumerate((("fir", 4), ("cedar", 9), ("old", 13))):
        w = 341
        got = shoot(tree("near", kind, seed), 10.1 * w / 1024, 10.1, w, 1024)
        got[..., :3] *= DUSK
        sheet[:, w * i:w * i + w] = got
    save(sheet, "wood_cut.png", POWER)
if not ONLY or "far" in ONLY:
    sheet = np.zeros((1024, 1024, 4), np.float32)
    for i, (kind, seed, cut) in enumerate((("fir", 21, 0), ("cedar", 22, 0), ("old", 23, 0), ("thin", 24, 0), ("old", 25, 0), ("fir", 26, .86), ("thin", 27, 0), ("cedar", 28, 0))):
        got = shoot(tree("far", kind, seed, cut=cut), 5.05, 10.1, 256, 512)
        f = np.clip(1 - np.linspace(0, 10.1, 512) / 3.6, 0, 1)[:, None, None] ** 1.4 * .62
        got[..., :3] = got[..., :3] * DUSK * (1 - f) + np.array(AIR, np.float32) * f
        y, x = 512 * (1 - i // 4), 256 * (i % 4)
        sheet[y:y + 512, x:x + 256] = got
    save(sheet, "mist_cut.png", POWER)
if not ONLY or "under" in ONLY:
    rnd = random.Random(6)
    sheet = np.zeros((1024, 1024, 4), np.float32)
    for i in range(2):
        p = r.part("fern")
        for k in range(3 if i else 2):
            flora.fern(p, ((k - .5 - .5 * i) * (.42 if i else .5), 0, rnd.uniform(-.2, .2)), rnd.uniform(.66, .84), leafy, rng=rnd, fronds=15, colour="#2c5a34", tip="#7da353")
        sheet[768:, 512 * i:512 * i + 512] = shoot(p, 2.0, 1.0, 512, 256, up=5)
    p = r.part("salal")
    for k in range(9):
        flora.puff(p, (rnd.uniform(-.62, .62), rnd.uniform(.05, .55), rnd.uniform(-.3, .3)), rnd.uniform(.24, .38), leafy, rng=rnd, count=54, colour="#2f5a30", tip="#6f9350", size=.17)
    sheet[384:768, :512] = shoot(p, 2.0, 1.5, 512, 384, up=5)
    p = r.part("young")
    for k, (x, h) in enumerate(((-.55, 1.45), (.25, 1.9), (.70, 1.1))):
        fir(p, (x, 0, rnd.uniform(-.2, .2)), h, "fir", 40 + k, many=1.2, tone=4)
    sheet[384:768, 512:] = shoot(p, 2.7, 2.0, 512, 384, up=3)
    p = r.part("log")
    p.tube([(-3.4, .30, 0), (-1.5, .42, .1), (1.0, .36, 0), (3.0, .16, -.1)], [.34, .33, .30, .24], "moss_log", seg=14, colour=lambda co: mix("#7d6f5c", "#8f9278", min(1, max(0, (co.y - .22) * 2.2 + 1.2 * noise.noise(co * 1.7)))))
    p.tube([(-1.2, .5, 0), (-1.5, 1.0, -.2), (-1.55, 1.25, -.3)], [.07, .05, .035], "fir_bark", seg=6, colour="#8d857c")
    for x, y, s in ((-2.9, .55, .7), (-2.2, .1, .8), (-.6, .70, .55), (.2, .08, .9), (1.3, .62, .5), (2.0, .05, .8), (3.0, .05, .75), (-3.35, -.05, .95), (-3.5, .15, .7), (3.2, -.02, .8)):
        flora.fern(p, (x, y, -.25), s, leafy, rng=rnd, fronds=11, colour="#2c5a34", tip="#7da353")
    for x, h in ((-.1, .95), (.75, .7), (-2.6, .8)):
        fir(p, (x, .55, .05), h, "fir", 60 + int(x * 10), many=1.2, tone=4)
    sheet[:384, :] = shoot(p, 7.6, 2.85, 1024, 384, up=4)
    save(sheet, "under_cut.png", .34)
