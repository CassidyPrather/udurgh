"""What is plainly wrong with a built room, found without looking at it.

    scripts/room.sh <Id> --faults

It lists pieces that touch nothing, faces of two things lying in the same place (they flicker), faces that show
their backs to somebody standing in the room (they are not drawn, so there is a hole), and gaps in the walls.
Places are as in the room's script. It cannot tell a balloon from a mistake: that is for whoever reads it. Say
`floats=True` on a part that is meant to hang in the air.
"""
import collections
import json
import math
import pathlib
import re
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

REPO = pathlib.Path(__file__).resolve().parents[2]
AXES = Matrix(((-1, 0, 0), (0, 0, -1), (0, 1, 0)))
SOFT = ("Flame", "Bits", "Beam", "Static", "Sky")
TOUCH, SAME = .006, .0012


def say(v):
    return "(" + ", ".join(f"{x:.2f}" for x in v) + ")"


def turn(rig):
    """The engine turns a part that says turned=True; its mesh is as it was built."""
    for note in rig["nodes"]:
        ob = bpy.data.objects.get(note["name"])
        if note.get("turned") and note.get("rot") and ob:
            x, y, z = (math.radians(a) for a in note["rot"])
            spin = Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X") @ Matrix.Rotation(z, 3, "Z")
            at = Matrix.Translation(ob.matrix_world.translation)
            ob.matrix_world = at @ (AXES @ spin @ AXES.inverted()).to_4x4() @ at.inverted() @ ob.matrix_world


def main(id):
    folder = REPO / "Assets/Udurgh/Rooms" / id
    rig = json.loads((folder / "Generated" / f"{id}.rig.json").read_text(encoding="utf-8"))
    palette = json.loads((REPO / "Assets/Udurgh/Shared/palette.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(folder / "Generated" / f"{id}.fbx"), colors_type="LINEAR")
    turn(rig)
    path = REPO / "dist/building" / f"{id}.obj"
    if path.exists():
        # What no script made, written out by Unity: see look.py. Things may lean on it, but it is not judged.
        before = set(bpy.data.objects)
        bpy.ops.wm.obj_import(filepath=str(path), forward_axis="Y", up_axis="Z", validate_meshes=False)
        for ob in set(bpy.data.objects) - before:
            ob.data.transform(AXES.to_4x4() @ ob.matrix_world)
            ob.data.flip_normals()  # AXES is a mirror
            ob.matrix_world = Matrix()
            ob.name = "building " + ob.name
    told = {n["name"]: n for n in rig["nodes"]}
    back = AXES.inverted()
    points, faces, whose, normal, island, both = [], [], [], [], [], []
    islands = []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        note = told.get(ob.name, {})
        if note.get("sky"):
            continue
        specs = []
        for s in ob.material_slots:
            name = re.sub(r"\.\d{3}$", "", s.material.name) if s.material else ""
            specs.append(rig["materials"].get(name) or palette.get(name) or {})
        b = bmesh.new()
        b.from_mesh(ob.data)
        b.transform(back.to_4x4() @ ob.matrix_world)
        mirrored = (back.to_4x4() @ ob.matrix_world).to_3x3().determinant() < 0
        bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-4)
        bmesh.ops.triangulate(b, faces=b.faces[:])
        b.verts.ensure_lookup_table()
        seen, base = [-1] * len(b.verts), len(points)
        b.verts.index_update()
        for v in b.verts:
            if seen[v.index] >= 0:
                continue
            number, stack = len(islands), [v]
            islands.append(dict(part=ob.name, verts=[], area=0, floats=bool(note.get("floats")), soft=False))
            seen[v.index] = number
            while stack:
                u = stack.pop()
                islands[number]["verts"].append(base + u.index)
                for e in u.link_edges:
                    w = e.other_vert(u)
                    if seen[w.index] < 0:
                        seen[w.index] = number
                        stack.append(w)
        points.extend(v.co.copy() for v in b.verts)
        for f in b.faces:
            spec = specs[f.material_index] if f.material_index < len(specs) else {}
            soft = spec.get("shader") in SOFT
            at = [base + v.index for v in f.verts]
            faces.append(at)
            whose.append(ob.name)
            f.normal_update()
            normal.append(-f.normal if mirrored else f.normal.copy())
            number = seen[f.verts[0].index]
            island.append(number)
            islands[number]["area"] += f.calc_area()
            islands[number]["soft"] |= soft
            both.append(bool(spec.get("twosided") or spec.get("cutout") or soft))
        b.free()
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True, epsilon=0)

    # Pieces that touch nothing, joined up with whatever they do touch.
    lead = list(range(len(islands)))

    def find(i):
        while lead[i] != i:
            lead[i] = lead[lead[i]]
            i = lead[i]
        return i

    for a, b in tree.overlap(tree):
        if island[a] != island[b]:
            lead[find(island[a])] = find(island[b])
    for number, one in enumerate(islands):
        step = max(1, len(one["verts"]) // 400)
        for i in one["verts"][::step]:
            for _, _, f, _ in tree.find_nearest_range(points[i], TOUCH):
                if island[f] != number:
                    lead[find(number)] = find(island[f])
    middle = {}
    for number, one in enumerate(islands):
        corners = [points[i] for i in one["verts"]]
        lo = Vector(min(c[k] for c in corners) for k in range(3))
        hi = Vector(max(c[k] for c in corners) for k in range(3))
        middle[number] = (lo, hi)
    groups = collections.defaultdict(list)
    for number in range(len(islands)):
        groups[find(number)].append(number)
    main_group = max(groups.values(), key=lambda g: sum(islands[i]["area"] for i in g))
    loose = []
    for g in groups.values():
        if g is main_group or any(islands[i]["floats"] or islands[i]["soft"] for i in g) or all(islands[i]["part"].startswith("building ") for i in g):
            continue
        lo = Vector(min(middle[i][0][k] for i in g) for k in range(3))
        hi = Vector(max(middle[i][1][k] for i in g) for k in range(3))
        mine, near = set(g), 9.0
        for i in g:
            verts = islands[i]["verts"]
            for v in verts[::max(1, len(verts) // 60)]:
                for reach in (.02, .08, .3, 1.0):
                    away = [d for _, _, f, d in tree.find_nearest_range(points[v], reach) if island[f] not in mine]
                    if away:
                        near = min(near, min(away))
                        break
        loose.append((max(hi - lo), lo, hi, near, sorted({islands[i]["part"] for i in g}), len(g)))
    loose.sort(key=lambda l: -l[0])
    print(f"[faults] {id}: {len(loose)} pieces touch nothing")
    for size, lo, hi, near, names, n in loose[:60]:
        print(f"[faults]   {'+'.join(names[:4])}: {size:.2f} m across at {say((lo + hi) / 2)}, bottom at {lo.y:.3f}, "
              f"{'over a metre' if near > 1 else f'{near * 100:.1f} cm'} from anything")

    # Two faces in one place, facing the same way.
    fight = collections.defaultdict(lambda: [0, 0.0, None])
    for f, at in enumerate(faces):
        a, b, c = (points[i] for i in at)
        area = (b - a).cross(c - a).length / 2
        if area < 4e-5:
            continue
        for p in ((a + b + c) / 3, a * .8 + b * .1 + c * .1, a * .1 + b * .8 + c * .1, a * .1 + b * .1 + c * .8):
            hits = [g for _, _, g, d in tree.find_nearest_range(p, SAME)
                    if island[g] != island[f] and normal[g].dot(normal[f]) > .9995 and whose[g] is not None]
            if hits:
                entry = fight[tuple(sorted((whose[f], whose[hits[0]])))]
                entry[0] += 1
                entry[1] += area / 4
                entry[2] = p
    found = sorted((v for v in fight.items() if v[1][1] > 2e-4 and not all(n.startswith("building ") for n in v[0])), key=lambda v: -v[1][1])
    print(f"[faults] {id}: {len(found)} pairs have faces in the same place")
    for (one, two), (n, area, p) in found[:40]:
        print(f"[faults]   {one} and {two}: about {area * 1e4:.0f} cm2, for one at {say(p)}")

    # Look every way from where people stand, sit and crouch.
    centre, size = rig["air"].get("bounds", [[0, 2, 4], [8, 4, 8]])
    lo, hi = (Vector(centre) + s * Vector(size) / 2 for s in (-1, 1))
    eyes = []
    steps = 5
    for i in range(steps):
        for k in range(steps):
            for y in (.5, 1.65):
                p = Vector((lo.x + (hi.x - lo.x) * (i + .5) / steps, y, lo.z + (hi.z - lo.z) * (k + .5) / steps))
                floor = tree.ray_cast(p, Vector((0, -1, 0)), 3)
                lid = tree.ray_cast(p, Vector((0, 1, 0)), 40)
                if floor[0] is not None and normal[floor[2]].y > .2 and (lid[0] is None or normal[lid[2]].y < 0):
                    eyes.append(p)
    turned = collections.defaultdict(lambda: [0, None, None])
    void = collections.Counter()
    rays = 6000
    skied = any(n.get("sky") for n in rig["nodes"]) or rig["air"].get("sky")
    for eye in eyes:
        for i in range(rays):
            y = 1 - 2 * (i + .5) / rays
            a = i * 2.399963
            way = Vector((math.cos(a) * math.sqrt(1 - y * y), y, math.sin(a) * math.sqrt(1 - y * y)))
            start = eye
            for _ in range(8):
                where, _, f, _ = tree.ray_cast(start, way)
                if where is None:
                    if not (abs(eye.x + way.x * 9) < 2 and way.z < -.9):
                        void[tuple(round(v) for v in eye + way * 6)] += 1
                    break
                if both[f] or normal[f].dot(way) < 0:
                    break
                if whose[f].startswith("building "):
                    start = where + way * .001
                    continue
                entry = turned[whose[f]]
                entry[0] += 1
                entry[1], entry[2] = where, eye
                start = where + way * .001
    print(f"[faults] {id}: from {len(eyes)} places, {len(turned)} parts show a back that is not drawn")
    for name, (n, where, eye) in sorted(turned.items(), key=lambda t: -t[1][0])[:30]:
        print(f"[faults]   {name}: {n} looks, one at {say(where)} seen from {say(eye)}")
    if not skied and void:
        total = sum(void.values())
        print(f"[faults] {id}: {total} looks of {len(eyes) * rays} find no wall at all, mostly towards " + ", ".join(
            f"{k} x{n}" for k, n in void.most_common(6)))


main(sys.argv[sys.argv.index("--") + 1])
