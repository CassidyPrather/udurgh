"""How the dust sheet hangs over the last portrait: a heavy cotton sheet let fall over the frame, and what became of it.

    blender -b --factory-startup -P Art/rooms/AccordDinner/make_dust_sheet.py

Writes dust_sheet.json beside this: a net of places on the sheet, in tenths of a millimetre from the middle of the frame, along it
and down it, and which way the stuff faces there. AccordDinner.py makes the cloth of it. Kept, because no two computers let a sheet fall
quite alike. x is right, y up, z out from the wall.
"""
import json
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
W, H_, STEP = 2.10, .94, .0245           # the sheet, and how fine it is reckoned
HALF, TOP, DEEP = .680, .460, .063       # the frame it hangs on, over all
TILT = math.radians(15.5)                  # it has slid off to one side
BACK, ASIDE, BUNCH = .030, .0, .885    # how far it goes back over the top, where its middle is, and how loosely it lies between the corners
FRAMES = 200
COLUMNS, ROWS = 40, 20                    # and how much of it is kept

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
to = lambda x, y, z: Vector((x, -z, y))


def solid(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata([to(*v) for v in verts], [], faces)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)
    ob.modifiers.new("hit", "COLLISION")
    ob.collision.thickness_outer, ob.collision.cloth_friction = .006, 3
    return ob


def block(name, x0, x1, y0, y1, z0, z1):
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    solid(name, c, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])


# The wall, the four sides of the frame, rounded as its torus is, the picture in it, and the flowers on its mitres.
block("wall", -2, 2, -2, 2, -.3, .0)
ROUND = [(.0, 0), (.0, .025), (.012, .036), (.024, .038), (.044, .0455), (.053, .058), (.070, DEEP), (.085, .055), (.098, .043), (.110, .029), (.110, 0)]
for horizontal in (True, False):
    for s in (-1, 1):
        a, b = (-HALF, HALF) if horizontal else (-TOP, TOP)
        ring = [((t, s * (.35 + o), z) if horizontal else (s * (.57 + o), t, z)) for t in (a, b) for o, z in ROUND]
        n = len(ROUND)
        solid("side", ring, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
block("art", -.58, .58, -.36, .36, -.05, .014)
for sx in (-1, 1):
    for sy in (-1, 1):
        rows = [[(sx * .624 + math.cos(a) * r, sy * .404 + math.sin(a) * r, z) for a in (i / 14 * 2 * math.pi for i in range(14))] for r, z in ((.064, 0), (.064, .030), (.056, .060), (.030, .074))]
        solid("flower", sum(rows, []), [tuple(range(14)), tuple(range(42, 56))] + [(k * 14 + i, k * 14 + (i + 1) % 14, k * 14 + 14 + (i + 1) % 14, k * 14 + 14 + i) for k in range(3) for i in range(14)])

nu, nv = round(W / STEP), round(H_ / STEP)
c, s_ = math.cos(TILT), math.sin(TILT)
# The rows run from the line where it lies over the top of the frame, that is not straight with the sheet, down to its hem; the columns with
# the threads. What lies behind that line is against the wall, and is left out.
net, start, held = [], [], []
for i in range(nu + 1):
    for j in range(nv + 1):
        u = (i / nu - .5) * W + ASIDE
        top = (u * s_ - BACK) / c
        v = top + (H_ - top) * j / nv
        net.append((u * c + v * s_, v * c - u * s_))
for along, down in net:
    x = along * BUNCH
    # Begun lying over the top edge and held out level in front. It is bunched up there, most of all towards the corners, and each of
    # those gathers runs on down as a fold.
    much = .011 + .013 * min(1, abs(x) / .5) ** 1.5
    gather = much * (math.sin(x * 33 + 2.2 * math.sin(x * 5.3 + 1) + .6) + .35 * math.sin(x * 61 + 2)) * max(0, min(1, (down + BACK) / BACK))
    start.append((x, TOP + .016 + max(0, down) * .35, .052 + gather + (down * .937 if down > 0 else down * 1.3)))
    held.append(1.0 if down < .012 and abs(x) < .61 else 0.0)
at = lambda i, j: i * (nv + 1) + j
faces = [[at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)] for i in range(nu) for j in range(nv)]
me = bpy.data.meshes.new("sheet")
me.from_pydata([to(*q) for q in start], [], faces)
ob = bpy.data.objects.new("sheet", me)
scene.collection.objects.link(ob)
ob.shape_key_add(name="Basis")
rest = ob.shape_key_add(name="rest")
for k, (a, d) in enumerate(net):
    rest.data[k].co = to(a, TOP + .012 - d, .03)
group = ob.vertex_groups.new(name="held")
group.add([k for k, h in enumerate(held) if h], 1.0, "REPLACE")
m = ob.modifiers.new("cloth", "CLOTH")
q = m.settings
q.quality, q.mass = 12, .32
q.tension_stiffness = q.compression_stiffness = 45
q.shear_stiffness, q.bending_stiffness = 12, 1.6
q.tension_damping = q.compression_damping = 12
q.bending_damping = 2
q.air_damping = 1.6
q.vertex_group_mass, q.pin_stiffness = "held", 1
q.rest_shape_key = rest
hit = m.collision_settings
hit.collision_quality, hit.distance_min = 6, .006
hit.use_self_collision, hit.self_distance_min, hit.self_friction = True, .005, 2
m.point_cache.frame_start, m.point_cache.frame_end = 1, FRAMES
scene.frame_start, scene.frame_end = 1, FRAMES
for f in range(1, FRAMES + 1):
    scene.frame_set(f)
deps = bpy.context.evaluated_depsgraph_get()
done = ob.evaluated_get(deps).to_mesh()
net = np.array([(v.co.x, v.co.z, -v.co.y) for v in done.vertices]).reshape(nu + 1, nv + 1, 3)
# Rubbed smooth: what is left of its settling, and of the corners of what it was let fall on.
for _ in range(4):
    soft = net.copy()
    soft[1:-1] += (net[:-2] + net[2:] - 2 * net[1:-1]) * .22
    soft[:, 1:-1] += (net[:, :-2] + net[:, 2:] - 2 * net[:, 1:-1]) * .22
    net = soft
# Nor may it cut a corner of a flower.
for sx in (-1, 1):
    d = np.hypot(net[..., 0] - sx * .624, net[..., 1] - .404)
    net[..., 2] = np.where((d < .075) & (net[..., 2] > .045), np.maximum(net[..., 2], .0865 - .040 * np.maximum(0, d - .030) / .045), net[..., 2])
face = np.cross(np.gradient(net, axis=1), np.gradient(net, axis=0))
face /= np.linalg.norm(face, axis=2, keepdims=True)


def fewer(a, count, keep):
    """Which of its rows say the most: the one that is least missed goes, again and again."""
    rows = list(range(len(a)))
    while len(rows) > count:
        loss = []
        for i in range(1, len(rows) - 1):
            lo, hi = rows[i - 1], rows[i + 1]
            t = (np.arange(lo, hi + 1) - lo)[:, None, None] / (hi - lo)
            loss.append((np.linalg.norm(a[lo:hi + 1] - (a[lo] * (1 - t) + a[hi] * t), axis=2).max(axis=0) ** 2).mean() if rows[i] not in keep else 9e9)
        rows.pop(1 + int(np.argmin(loss)))
    return rows


cols, rows = fewer(net, COLUMNS, (1, nu - 1)), fewer(net.transpose(1, 0, 2), ROWS, (nv - 1,))
pick = np.ix_(cols, rows)
over = lambda i, j: (((i / nu - .5) * W + ASIDE), ((((i / nu - .5) * W + ASIDE) * s_ - BACK) / c) * (1 - j / nv) + H_ * j / nv)
out = dict(cols=len(cols), rows=len(rows), at=(net[pick] * 1e4).round().astype(int).reshape(-1).tolist(), faces=(face[pick] * 100).round().astype(int).reshape(-1).tolist(),
           weave=[round(q * 1e4) for i in cols for j in rows for q in over(i, j)])
(HERE / "dust_sheet.json").write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8")
print("sheet", len(cols), "by", len(rows), "lowest", net[..., 1].min(), "x", net[..., 0].min(), net[..., 0].max(), "z", net[..., 2].max(), net[..., 2].min())
if sys.argv[-1].endswith(".npy"):
    np.save(sys.argv[-1], np.array([(i, j, *net[i, j]) for i in range(nu + 1) for j in range(nv + 1)]))
