"""Pictures of a built room, for people and agents who have no Unity: dist/look/<Id>.jpg.

    scripts/room.sh <Id> --look

Four views: from the door, back at it, across, and down from above with the lid off. It reads what
Unity reads (Generated/<Id>.fbx and .rig.json), so shapes, colours and lights are right; glass, water,
fire and skies are stand-ins, and nothing moves. Faces seen from behind are left out, as they are in the game.

To look closer, put more words after the id (lengths and places as in the room's script):

    scripts/room.sh <Id> --look --view 0,1.6,2:0,1,5      from one place at another; :60 more for the angle
    scripts/room.sh <Id> --look --part kettle             one part where it stands, from two sides
    scripts/room.sh <Id> --look --parts                   every part by itself, numbered; pink is a face from behind
"""
import json
import math
import pathlib
import re
import sys

import bpy
import mathutils.bvhtree
from mathutils import Matrix, Vector

REPO = pathlib.Path(__file__).resolve().parents[2]
SHARED = REPO / "Assets/Udurgh/Shared"
AXES = Matrix(((-1, 0, 0), (0, 0, -1), (0, 1, 0)))
W, H, SAMPLES = 800, 520, 40
BEHIND = "ShaderNodeBsdfTransparent"


def fast(scene):
    """The graphics card if there is one Cycles can use."""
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
            return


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
    if not spec.get("twosided") and not spec.get("cutout"):
        behind, none, either = n.new("ShaderNodeNewGeometry"), n.new(BEHIND), n.new("ShaderNodeMixShader")
        if BEHIND == "ShaderNodeEmission":
            none.inputs[0].default_value, none.inputs[1].default_value = (1, 0, .6, 1), 1.5
        link(behind.outputs["Backfacing"], either.inputs[0])
        link(p.outputs[0], either.inputs[1]); link(none.outputs[0], either.inputs[2])
        link(either.outputs[0], out.inputs[0])
    if spec.get("glow"):
        p.inputs["Emission Color"].default_value = (*linear(spec["glow"]), 1)
        p.inputs["Emission Strength"].default_value = float(spec.get("power", 1)) * bright(spec["glow"])
        # As in the game: the glow, times its own picture, times the thing's picture.
        shape = None
        for name in (spec.get("glowtex"), spec.get("tex")):
            picture = texture(name, folder) if name else None
            if not picture:
                continue
            t, both = n.new("ShaderNodeTexImage"), n.new("ShaderNodeMix")
            t.image, both.data_type, both.blend_type = picture, "RGBA", "MULTIPLY"
            both.inputs[0].default_value, both.inputs[6].default_value = 1, (*linear(spec["glow"]), 1)
            if shape:
                link(shape.outputs[2], both.inputs[6])
            link(t.outputs[0], both.inputs[7])
            shape = both
        # The game has the vertex colour in the glow too, which is all that far-off things are made of (horizon.py).
        own = n.new("ShaderNodeMix"); own.data_type, own.blend_type = "RGBA", "MULTIPLY"
        own.inputs[0].default_value, own.inputs[6].default_value = 1, (*linear(spec["glow"]), 1)
        if shape:
            link(shape.outputs[2], own.inputs[6])
        link(paint.outputs[0], own.inputs[7]); link(own.outputs[2], p.inputs["Emission Color"])
    if shader in ("Glass", "Fogged") or spec.get("alpha", 1) < 1:
        p.inputs["Alpha"].default_value = .18 if shader != "Surface" else spec["alpha"]
        if image and props.get("_Shine") == 0:  # a stain: only its picture
            m.node_tree.links.remove(p.inputs["Base Color"].links[0])
            link(t.outputs[0], p.inputs["Base Color"]); link(t.outputs[1], p.inputs["Alpha"])
    if shader == "Water":
        p.inputs["Base Color"].links and m.node_tree.links.remove(p.inputs["Base Color"].links[0])
        deep = props.get("_Deep", "#17394a")
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*linear(deep), 1), .05
    if shader in ("Flame", "Bits", "Beam", "Static"):
        p.inputs["Alpha"].default_value = 0


def turn(rig):
    """The engine turns a part that says turned=True; its mesh is as it was built."""
    for note in rig["nodes"]:
        ob = bpy.data.objects.get(note["name"])
        if note.get("turned") and note.get("rot") and ob:
            x, y, z = (math.radians(a) for a in note["rot"])
            spin = Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")
            at = Matrix.Translation(ob.matrix_world.translation)
            ob.matrix_world = at @ (AXES @ spin @ AXES.inverted()).to_4x4() @ at.inverted() @ ob.matrix_world


def building(id):
    """The commons stand in a building that no script made. Unity can write such out:
    Udurgh > Write out the buildings, for the tools. Without that the room is drawn alone."""
    path = REPO / "dist/building" / f"{id}.obj"
    if not path.exists():
        return []
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Y", up_axis="Z", validate_meshes=False)
    colours = {}
    for line in path.with_suffix(".txt").read_text().splitlines():
        name, colour, kind, *tex = line.split(" ", 3)
        colours[name] = (colour, kind, tex[0].strip() if tex else "")
    made = [o for o in bpy.data.objects if o not in before]
    for m in {s.material for o in made for s in o.material_slots if s.material}:
        colour, kind, tex = colours.get(re.sub(r"\.\d{3}$", "", m.name), ("BBBBBB", "plain", ""))
        dress(m, dict(colour="#" + colour, alpha=.18 if kind == "soft" else 1), path.parent)
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if tex and (REPO / tex).exists():
            t = m.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(str(REPO / tex), check_existing=True)
            mixer = p.inputs["Base Color"].links[0].from_node
            m.node_tree.links.new(t.outputs[0], mixer.inputs[7])
            if tex.endswith(".png") and kind == "soft":
                p.inputs["Alpha"].default_value = 1
                m.node_tree.links.new(t.outputs[1], p.inputs["Alpha"])
    for o in made:
        o.data.transform(AXES.to_4x4() @ o.matrix_world)
        o.data.flip_normals()  # AXES is a mirror
        o.matrix_world = Matrix()
        o.name = "building " + o.name
    return made


def camera(scene, eye, at, fov, out):
    cam = scene.camera
    cam.data.angle = math.radians(fov)
    eye, at = AXES @ Vector(eye), AXES @ Vector(at)
    cam.location = eye
    cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    return out


def closer(id, scene, more, folder_out):
    """--view and --part."""
    scene.render.resolution_x, scene.render.resolution_y = 1100, 740
    count = 0
    while more:
        word = more.pop(0)
        if word == "--view":
            eye, at, *fov = more.pop(0).split(":")
            count += 1
            camera(scene, [float(v) for v in eye.split(",")], [float(v) for v in at.split(",")], float(fov[0]) if fov else 65, folder_out / f"{id}-view{count}.png")
            print(f"[look] dist/look/{id}-view{count}.png")
        elif word == "--part":
            name = more.pop(0)
            ob = scene.objects.get(name)
            if ob is None:
                print(f"[look] {id} has no part {name}")
                continue
            back = AXES.inverted()
            corners = [back @ (ob.matrix_world @ Vector(c)) for c in ob.bound_box]
            middle = sum(corners, Vector()) / 8
            reach = max((c - middle).length for c in corners)
            others = bpy.context.evaluated_depsgraph_get()
            best = []
            for turn in range(0, 360, 30):
                for lift in (.25, .6, -.1):
                    way = Vector((math.sin(math.radians(turn)), lift, math.cos(math.radians(turn)))).normalized()
                    away = max(.25, reach * 2.6)
                    hit, where, *_, what, _m = scene.ray_cast(others, AXES @ (middle + way * reach * 1.02), AXES.to_3x3() @ way, distance=away)
                    room = (where - AXES @ (middle + way * reach * 1.02)).length if hit else away
                    best.append((min(room, away), turn, lift, way))
            best.sort(key=lambda b: (-round(b[0], 1), abs(b[2] - .25)))
            first = best[0]
            second = next((b for b in best if min(abs(b[1] - first[1]), 360 - abs(b[1] - first[1])) >= 90), best[1])
            for i, b in enumerate((first, second)):
                away = reach * 1.02 + max(.03, b[0] * .94)
                fov = min(100, max(20, math.degrees(2 * math.atan(reach * 1.15 / away))))
                camera(scene, middle + b[3] * away, middle, fov, folder_out / f"{id}-{name}-{i + 1}.png")
            print(f"[look] dist/look/{id}-{name}-1.png and -2.png, {reach * 2:.2f} m across")
        else:
            print(f"[look] what is {word}?")


def parts(id, scene, folder_out):
    """Every part alone under a plain light, biggest first, 24 to a sheet, with a list of what is where."""
    global BEHIND
    for ob in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(ob)
    things = [o for o in scene.objects if o.type == "MESH"]
    size = {o: max((o.matrix_world @ Vector(a) - o.matrix_world @ Vector(b)).length for a in o.bound_box for b in o.bound_box) for o in things}
    things.sort(key=lambda o: -size[o])
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.5, (.7, .3, .8)
    scene.collection.objects.link(sun)
    back = scene.world.node_tree.nodes["Background"]
    back.inputs[0].default_value, back.inputs[1].default_value = (.55, .6, .66, 1), .7
    scene.view_settings.exposure = 0
    scene.render.resolution_x = scene.render.resolution_y = 300
    scene.cycles.samples = 16
    for o in things:
        o.hide_render = True
    across, down, per = 6, 4, 24
    for page in range(0, len(things), per):
        sheet = bpy.data.images.new("sheet", 300 * across, 300 * down)
        pixels = [0.1] * (300 * across * 300 * down * 4)
        for k, ob in enumerate(things[page:page + per]):
            ob.hide_render = False
            corners = [AXES.inverted() @ (ob.matrix_world @ Vector(c)) for c in ob.bound_box]
            middle = sum(corners, Vector()) / 8
            reach = max(.01, max((c - middle).length for c in corners))
            shot = camera(scene, middle + Vector((.75, .55, -1)).normalized() * reach * 3.3, middle, 36, folder_out / f"{id}-tile.png")
            ob.hide_render = True
            image = bpy.data.images.load(str(shot))
            p = list(image.pixels)
            bpy.data.images.remove(image)
            shot.unlink()
            ox, oy = 300 * (k % across), 300 * (down - 1 - k // across)
            for y in range(299):
                a = ((oy + y) * 300 * across + ox) * 4
                pixels[a:a + 299 * 4] = p[y * 1200:y * 1200 + 299 * 4]
        sheet.pixels = pixels
        name = f"{id}-parts{page // per + 1}.jpg"
        sheet.filepath_raw, sheet.file_format = str(folder_out / name), "JPEG"
        sheet.save()
        print(f"[look] dist/look/{name}, left to right, top to bottom: " + ", ".join(
            f"{ob.name} ({size[ob]:.2f} m)" for ob in things[page:page + per]))


def main(id, *more):
    global BEHIND
    if "--parts" in more:
        BEHIND = "ShaderNodeEmission"
    folder = REPO / "Assets/Udurgh/Rooms" / id
    rig = json.loads((folder / "Generated" / f"{id}.rig.json").read_text(encoding="utf-8"))
    palette = json.loads((SHARED / "palette.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # The kit writes its colours as linear light, which is not what the importer expects unless told.
    bpy.ops.import_scene.fbx(filepath=str(folder / "Generated" / f"{id}.fbx"), colors_type="LINEAR")
    turn(rig)
    for m in bpy.data.materials:
        name = re.sub(r"\.\d{3}$", "", m.name)
        dress(m, rig["materials"].get(name) or palette.get(name) or {}, folder)
    if "--parts" not in more:
        building(id)
    scene = bpy.context.scene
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
        lamp.energy, lamp.color = l["power"] * 14 * l.get("look", 1), l["colour"]  # look: for a sun, whose reach is what Unity goes by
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
    fast(scene)
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = SAMPLES, True, 5, 64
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
    if "--parts" in more:
        return parts(id, scene, folder_out)
    if more:
        return closer(id, scene, list(more), folder_out)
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


main(*sys.argv[sys.argv.index("--") + 1:])
