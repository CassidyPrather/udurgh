"""hw_firs_far_cut.png: the firs of this wood as they look from far off, eight of them, four by two. Each is one of the
models, from another side, some of them thin at the bottom or broken off at the top. Run with

    blender -b --factory-startup -P Art/rooms/HallowingWood/make_far.py
"""
import math
import pathlib
import sys

import bpy
import bmesh
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "lib")]
bpy.ops.wm.read_factory_settings(use_empty=True)
from mathutils import Matrix, Vector  # noqa: E402
from models import AXES, load  # noqa: E402

OUT = HERE.parents[2] / "Assets/Udurgh/Rooms/HallowingWood/Textures"
W, H = 256, 512
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.transparent_max_bounces = 48, False, 48
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = W * 2, H * 2
scene.view_settings.view_transform = "Standard"
world = scene.world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.15


def mat(name, file, cut, dark=1):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    t, d, o = n.new("ShaderNodeTexImage"), n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeOutputMaterial")
    t.image = bpy.data.images.load(str(OUT / file))
    wet = n.new("ShaderNodeMix")
    wet.data_type, wet.blend_type, wet.inputs[0].default_value = "RGBA", "MULTIPLY", 1
    wet.inputs[7].default_value = (dark * .92, dark, dark * 1.04, 1)
    link(t.outputs[0], wet.inputs[6]); link(wet.outputs[2], d.inputs[0])
    last = d.outputs[0]
    if cut:
        k, c, s = n.new("ShaderNodeMath"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
        k.operation, k.inputs[1].default_value = "GREATER_THAN", .4
        link(t.outputs[1], k.inputs[0]); link(k.outputs[0], s.inputs[0]); link(c.outputs[0], s.inputs[1]); link(last, s.inputs[2])
        last = s.outputs[0]
    link(last, o.inputs[0])
    return m


wears = {"hw_fir_bark": mat("bark", "hw_old_fir_c.jpg", False, .28), "hw_needles": mat("needles", "hw_needles_cut.png", True)}
cam = scene.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
cam.data.type = "ORTHO"
scene.collection.objects.link(cam)
sheet = np.zeros((H * 2, W * 4, 4), np.float32)
for i, (kind, turn, bare, top) in enumerate((("v1_1", 0, 0, 1), ("v5_1", 40, .30, 1), ("v4_1", 100, .16, 1), ("v1_1", 130, .42, 1),
                                             ("v4_1", 230, .36, .80), ("v5_1", 190, .10, 1), ("v1_1", 250, .22, 1), ("v4_1", 330, .50, 1))):
    corners, groups, _ = load("firs")[kind]
    high = max(c.y for c in corners)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    names = list(groups)
    for k, name in enumerate(names):
        made = {}
        for vi, uvs in groups[name]:
            c = sum((corners[j] for j in vi), Vector()) / len(vi)
            # It has shed its lower boughs, for want of light.
            if c.y > high * top or (name == "hw_needles" or math.hypot(c.x, c.z) > .7) and c.y < high * bare:
                continue
            f = b.faces.new([made.get(j) or made.setdefault(j, b.verts.new(AXES @ corners[j])) for j in vi])
            f.material_index = k
            for l, t in zip(f.loops, uvs):
                l[uv].uv = t
    me = bpy.data.meshes.new(kind)
    b.to_mesh(me)
    for name in names:
        me.materials.append(wears[name])
    ob = bpy.data.objects.new(kind, me)
    scene.collection.objects.link(ob)
    # The whole tree, its foot at the bottom of the picture; half as wide as it is high.
    tall = high * 1.01
    cam.data.ortho_scale = tall
    a = math.radians(turn)
    cam.location = (math.sin(a) * 60, -math.cos(a) * 60, tall / 2)
    cam.rotation_euler = (math.pi / 2, 0, a)
    cam.data.clip_end = 200
    scene.render.filepath = str(pathlib.Path(bpy.app.tempdir) / "one.png")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(scene.render.filepath)
    p = np.array(im.pixels, np.float32).reshape(H * 2, W * 2, 4)
    bpy.data.images.remove(im)
    bpy.data.objects.remove(ob)
    p[..., :3] *= p[..., 3:]
    p = (p[0::2, 0::2] + p[1::2, 0::2] + p[0::2, 1::2] + p[1::2, 1::2]) / 4
    p[..., :3] /= np.maximum(p[..., 3:], 1e-3)
    p[:, [0, -1]] = 0
    p[-2:] = 0
    y, x = (1 - i // 4) * H, (i % 4) * W
    sheet[y:y + H, x:x + W] = p
    print("[far]", kind, turn, round(float((p[..., 3] > .5).mean()), 2), "high", round(high, 1))
# Under what is cut away, the colour next to it. There is no scipy in here, so it is spread a step at a time.
a = sheet[..., 3] > .5
c, known = sheet[..., :3] * a[..., None], a.astype(np.float32)
for _ in range(24):
    s = sum(np.roll(c, d, (0, 1)) for d in ((0, 1), (0, -1), (1, 0), (-1, 0)))
    k = sum(np.roll(known, d, (0, 1)) for d in ((0, 1), (0, -1), (1, 0), (-1, 0)))
    new = (known == 0) & (k > 0)
    c[new], known[new] = s[new] / k[new][..., None], 1
c[known == 0] = c[a].mean(0) if a.any() else 0
g = (c @ np.array([.3, .59, .11], np.float32))[..., None]
sheet[..., :3] = np.clip((g + (c - g) * .8) * 1.5, 0, 1)
im = bpy.data.images.new("sheet", W * 4, H * 2, alpha=True)
im.alpha_mode = "CHANNEL_PACKED"
im.pixels = sheet.ravel()
im.filepath_raw, im.file_format = str(OUT / "hw_firs_far_cut.png"), "PNG"
im.save()
print("[far] hw_firs_far_cut.png")
