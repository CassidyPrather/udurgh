"""Pictures of firs, for the wood that is too far off to walk to: eight of them, four by two, lit as the moon lights the near ones.
The trees are the ones in logs.py. Run it after make_textures.py, whose firs_cut.png they wear:

    blender -b --factory-startup -P Art/rooms/Cottage/picture_firs.py
"""
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "lib"), str(HERE)]
import bpy
import kit
import logs
from mathutils import Vector

OUT = HERE.parents[2] / "Assets/Udurgh/Rooms/Cottage/Textures"
W, H = 256, 512
room = kit.Room("CottageFirs", seed=5)
room.mat("p_firs", "#ffffff", tex="firs_cut", cutout=.45)
rng = random.Random(8)
blend, trees = {}, []
for k in range(8):
    p = room.part(f"fir_{k}", (k * 20, 0, 0), smooth_angle=80)
    tall = rng.uniform(6.6, 7.6)
    logs.laden(p, "p_firs", (0, 0, 0), tall, tall * rng.uniform(.19, .235), rng, tiers=17, boughs=9)
    trees.append(p._object(blend))
for name, m in blend.items():
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    out, skin, paint = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeVertexColor")
    paint.layer_name, skin.inputs["Roughness"].default_value = "Col", .9
    two, t = n.new("ShaderNodeMix"), n.new("ShaderNodeTexImage")
    two.data_type, two.blend_type, two.inputs[0].default_value = "RGBA", "MULTIPLY", 1
    file = OUT / "firs_cut.png" if name == "p_firs" else kit.SHARED / "Textures/bark_c.jpg"
    t.image = bpy.data.images.load(str(file))
    link(paint.outputs[0], two.inputs[6])
    link(t.outputs[0], two.inputs[7])
    link(two.outputs[2], skin.inputs["Base Color"])
    if name == "p_firs":
        link(t.outputs[1], skin.inputs["Alpha"])
    link(skin.outputs[0], out.inputs[0])
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.transparent_max_bounces, scene.cycles.use_denoising = 96, 64, False
scene.render.film_transparent, scene.render.resolution_x, scene.render.resolution_y = True, W, H
scene.view_settings.view_transform = "Standard"
world = scene.world = bpy.data.worlds.new("night")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.05, .09, .14, 1)
moon = bpy.data.objects.new("moon", bpy.data.lights.new("moon", "SUN"))
moon.data.energy, moon.data.color, moon.data.angle = 1.5, (.66, .80, 1), .02
moon.rotation_euler = (math.radians(-50), 0, math.radians(38))
scene.collection.objects.link(moon)
eye = scene.camera = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
eye.data.type, eye.data.ortho_scale = "ORTHO", 8.2
scene.collection.objects.link(eye)
sheet = [0.0] * (W * 4 * H * 2 * 4)
for k, tree in enumerate(trees):
    for t in trees:
        t.hide_render = t is not tree
    at = kit.AXES @ Vector((k * 20, 3.95, -30))
    eye.location = at
    eye.rotation_euler = (kit.AXES.to_3x3() @ Vector((0, 0, 1))).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(kit.CACHE / f"cottage/fir_{k}.png")
    bpy.ops.render.render(write_still=True)
    shot = bpy.data.images.load(scene.render.filepath)
    px, ox, oy = list(shot.pixels), W * (k % 4), H * (k // 4)
    for y in range(H):
        a = ((oy + y) * W * 4 + ox) * 4
        sheet[a:a + W * 4] = px[y * W * 4:(y + 1) * W * 4]
image = bpy.data.images.new("sheet", W * 4, H * 2, alpha=True)
image.pixels = sheet
image.filepath_raw, image.file_format = str(kit.CACHE / "cottage/far_firs.png"), "PNG"
image.save()
print("[kit] far firs rendered; make_textures.py far finishes them")
