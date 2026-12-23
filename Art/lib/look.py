"""Pictures of a built room, for people and agents who have no Unity: dist/look/<Id>.jpg.

    scripts/room.sh <Id> --look

Four views: from the door, back at it, across, and down from above with the lid off. It reads what
Unity reads (Generated/<Id>.fbx and .rig.json), so shapes, colours and lights are right; glass, water,
fire and skies are stand-ins, and nothing moves.
"""
import json
import math
import pathlib
import re
import sys

import bpy
from mathutils import Matrix, Vector

REPO = pathlib.Path(__file__).resolve().parents[2]
SHARED = REPO / "Assets/Udurgh/Shared"
AXES = Matrix(((-1, 0, 0), (0, 0, -1), (0, 1, 0)))
W, H, SAMPLES = 800, 520, 40


def linear(c):
    if not isinstance(c, str):
        return tuple(c)[:3]
    c = c.split("*")[0].split("@")[0].lstrip("#")
    v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v)


def linear_one(x):
    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4


def bright(c):
    return float(c.split("*")[1].split("@")[0]) if isinstance(c, str) and "*" in c else 1


def texture(name, folder):
    for base in (folder / "Textures", SHARED / "Textures"):
        for tail in ("_c.jpg", "_c.png", ".jpg", ".png"):
            if (base / (name + tail)).exists():
                return bpy.data.images.load(str(base / (name + tail)), check_existing=True)


def dress(m, spec, folder):
    """The nearest plain material to what the game will draw."""
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    out, p = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeBsdfPrincipled")
    link(p.outputs[0], out.inputs[0])
    shader, props = spec.get("shader", "Surface"), spec.get("props", {})
    colour = linear(spec.get("colour", "#ffffff"))
    if shader == "Sky":
        glow = n.new("ShaderNodeEmission")
        up, ramp = n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
        where = n.new("ShaderNodeNewGeometry")
        link(where.outputs["Incoming"], up.inputs[0])
        flip = n.new("ShaderNodeMath"); flip.operation = "MULTIPLY"; flip.inputs[1].default_value = -1
        link(up.outputs[2], flip.inputs[0]); link(flip.outputs[0], ramp.inputs[0])
        e = ramp.color_ramp.elements
        low, middle, top = (props.get(k, "#8090a0") for k in ("_Low", "_Middle", "_Top"))
        e[0].color, e[0].position = (*(v * bright(low) for v in linear(low)), 1), 0
        e[1].color, e[1].position = (*(v * bright(top) for v in linear(top)), 1), .7
        e.new(.22).color = (*(v * bright(middle) for v in linear(middle)), 1)
        link(ramp.outputs[0], glow.inputs[0]); glow.inputs[1].default_value = .4; link(glow.outputs[0], out.inputs[0])
        return
    p.inputs["Metallic"].default_value = float(spec.get("metal", 0))
    p.inputs["Roughness"].default_value = 1 - .85 * float(spec.get("gloss", .2))
    paint = n.new("ShaderNodeVertexColor")
    tint = n.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1
    tint.inputs[6].default_value = (*colour, 1)
    link(paint.outputs[0], tint.inputs[7])
    image = texture(spec["tex"], folder) if spec.get("tex") else None
    last = tint.outputs[2]
    if image:
        t = n.new("ShaderNodeTexImage"); t.image = image
        two = n.new("ShaderNodeMix"); two.data_type = "RGBA"; two.blend_type = "MULTIPLY"; two.inputs[0].default_value = 1
        link(last, two.inputs[6]); link(t.outputs[0], two.inputs[7])
        last = two.outputs[2]
        if spec.get("cutout"):
            link(t.outputs[1], p.inputs["Alpha"])
    link(last, p.inputs["Base Color"])
    if spec.get("glow"):
        p.inputs["Emission Color"].default_value = (*linear(spec["glow"]), 1)
        p.inputs["Emission Strength"].default_value = float(spec.get("power", 1)) * bright(spec["glow"])
    if shader in ("Glass", "Fogged") or spec.get("alpha", 1) < 1:
        p.inputs["Alpha"].default_value = .18 if shader != "Surface" else spec["alpha"]
    if shader == "Water":
        p.inputs["Base Color"].links and m.node_tree.links.remove(p.inputs["Base Color"].links[0])
        deep = props.get("_Deep", "#17394a")
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*linear(deep), 1), .05
    if shader in ("Flame", "Bits", "Beam", "Static"):
        p.inputs["Alpha"].default_value = 0


def camera(scene, eye, at, fov, out):
    cam = scene.camera
    cam.data.angle = math.radians(fov)
    eye, at = AXES @ Vector(eye), AXES @ Vector(at)
    cam.location = eye
    cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


def main(id):
    folder = REPO / "Assets/Udurgh/Rooms" / id
    rig = json.loads((folder / "Generated" / f"{id}.rig.json").read_text(encoding="utf-8"))
    palette = json.loads((SHARED / "palette.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(folder / "Generated" / f"{id}.fbx"))
    for m in bpy.data.materials:
        name = re.sub(r"\.\d{3}$", "", m.name)
        dress(m, rig["materials"].get(name) or palette.get(name) or {}, folder)
    scene = bpy.context.scene
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    skies = {n["name"] for n in rig["nodes"] if n.get("sky")}
    for ob in list(scene.objects):
        if ob.type != "MESH":
            continue
        if not ob.data.color_attributes:
            plain = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            plain.data.foreach_set("color", [1.0] * 4 * len(plain.data))
        ob.data.color_attributes.active_color_index = 0
        ob.data.color_attributes.render_color_index = 0
        if ob.name in skies:
            ob.visible_shadow = False
    centre, size = rig["air"].get("bounds", [[0, 2, 4], [8, 4, 8]])
    lo, hi = (Vector(centre) + s * Vector(size) / 2 for s in (-1, 1))
    # Lamps and fires are lit while the game runs, so they are on their parts and not in the list.
    lit = [dict(n["lamp"]["light"], at=[a + b for a, b in zip(n["at"], n["lamp"]["light"].get("at", (0, 0, 0)))])
           for n in rig["nodes"] if isinstance(n.get("lamp"), dict) and "light" in n["lamp"]]
    lit += [s for s in rig["spots"] if s["kind"] == "glow"]
    lit = [dict(l, kind="point", rot=[90, 0, 0], colour=linear(l.get("colour", "#ffd9a8")), power=l.get("power", 1)) for l in lit]
    for l in rig["lights"] + lit:
        kind = {"spot": "SPOT", "area": "AREA"}.get(l["kind"], "POINT")
        lamp = bpy.data.lights.new("light", kind)
        # Unity's built-in falloff has no watts; this is what looks the same in a room.
        lamp.energy, lamp.color = l["power"] * 14, l["colour"]
        if kind == "SPOT":
            lamp.spot_size = math.radians(l["angle"])
        if kind == "AREA":
            lamp.size = max(l["size"])
        else:
            lamp.shadow_soft_size = l.get("bulb") or .1
        ob = bpy.data.objects.new("light", lamp)
        ob.location = AXES @ Vector(l["at"])
        x, y, _ = (math.radians(a) for a in l["rot"])
        way = Vector((math.sin(y) * math.cos(x), -math.sin(x), math.cos(y) * math.cos(x)))
        ob.rotation_euler = (AXES @ way).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(ob)
    world = scene.world = bpy.data.worlds.new("air")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*linear(rig["air"].get("ambient", (.1, .1, .1))), 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .8
    scene.camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.camera.data.clip_start, scene.camera.data.clip_end = .02, 500
    scene.collection.objects.link(scene.camera)
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = SAMPLES, True, 5
    scene.view_settings.view_transform = "Standard"
    r.resolution_x, r.resolution_y, r.image_settings.file_format = W, H, "PNG"
    spawn = next((s["at"] for s in rig["spots"] if s["kind"] == "spawn"), (0, 0, 1.5))
    far = min(hi.z, spawn[2] + 9)
    folder_out = REPO / "dist/look"
    folder_out.mkdir(parents=True, exist_ok=True)
    x0, x1 = max(lo.x, -7) * .62, min(hi.x, 7) * .62
    # Eyes get used to a dark room and a camera does not: look once, small, and set it by that.
    r.resolution_percentage = 12
    glance = bpy.data.images.load(str(camera(scene, (0, 1.65, max(.3, spawn[2] - 1.2)), (0, 1.35, far), 78, folder_out / f"{id}-0.png")))
    p = list(glance.pixels)
    mean = sum(linear_one(p[i] * .3 + p[i + 1] * .59 + p[i + 2] * .11) for i in range(0, len(p), 4)) / (len(p) / 4)
    scene.view_settings.exposure = max(-1, min(4, math.log2(.16 / max(mean, 1e-4))))
    (folder_out / f"{id}-0.png").unlink()
    r.resolution_percentage = 100
    shots = [
        camera(scene, (0, 1.65, max(.3, spawn[2] - 1.2)), (0, 1.35, far), 78, folder_out / f"{id}-1.png"),
        camera(scene, (.3, 1.65, far * .8), (0, 1.4, 0), 82, folder_out / f"{id}-2.png"),
        camera(scene, (x0, 1.75, far * .3), (x1, 1.1, far * .72), 82, folder_out / f"{id}-3.png")]
    scene.camera.data.clip_start = max(.02, 14 - 2.6)
    shots.append(camera(scene, (0, 14, far * .5 - .01), (0, 0, far * .5), 52, folder_out / f"{id}-4.png"))
    sheet = bpy.data.images.new("sheet", W * 2, H * 2)
    pixels = [0.0] * (W * 2 * H * 2 * 4)
    for i, shot in enumerate(shots):
        image = bpy.data.images.load(str(shot))
        p, ox, oy = list(image.pixels), W * (i % 2), H * (1 - i // 2)
        for y in range(H):
            a = ((oy + y) * W * 2 + ox) * 4
            pixels[a:a + W * 4] = p[y * W * 4:(y + 1) * W * 4]
        shot.unlink()
    sheet.pixels = pixels
    sheet.filepath_raw, sheet.file_format = str(folder_out / f"{id}.jpg"), "JPEG"
    sheet.save()
    print(f"[look] dist/look/{id}.jpg")


main(sys.argv[sys.argv.index("--") + 1])
