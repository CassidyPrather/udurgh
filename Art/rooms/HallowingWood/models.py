"""Puts the models of the Hallowing Wood, models/*.glb, into the parts of its room.

    put(part, "camp/crate", at, rot, scale)      every other word is as for a shape of the kit

A material named in a model is one of the room's. mat= gives it another, a name for all of it or {its name: ours}.
"""
import pathlib
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
from kit import AXES, mix, place, rgb  # noqa: E402

_loaded = {}


def load(path):
    """{object: (corners, [(corner numbers, places in the picture)] for each material, tints)}, in Unity's axes."""
    if path in _loaded:
        return _loaded[path]
    before, wears = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=str(HERE / "models" / (path + ".glb")))
    found = {}
    for ob in [o for o in bpy.data.objects if o not in before]:
        if ob.type == "MESH":
            me, back = ob.data, AXES.inverted() @ ob.matrix_world
            uv = me.uv_layers.active.data
            tint = me.color_attributes[0] if len(me.color_attributes) else None
            shade = {}
            if tint:
                for i, l in enumerate(me.loops):
                    shade[l.vertex_index] = tuple(tint.data[l.vertex_index if tint.domain == "POINT" else i].color)[:3]
            groups = {}
            for p in me.polygons:
                groups.setdefault(me.materials[p.material_index].name.split(".")[0], []).append(
                    (list(p.vertices)[::-1], [tuple(uv[l].uv) for l in p.loop_indices][::-1]))
            found[ob.name.split(".")[0]] = ([back @ v.co for v in me.vertices], groups, shade)
        bpy.data.objects.remove(ob)
    # The kit makes a material of each of these names, and must not find them taken.
    for m in [m for m in bpy.data.materials if m not in wears]:
        bpy.data.materials.remove(m)
    _loaded[path] = found
    return found


def size(name):
    """The lowest and highest corner of a model."""
    path, ob = name.split("/")
    co = load(path)[ob][0]
    return Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)])


def slice_(b, at, way, drop=False):
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=at, plane_no=way, clear_outer=drop)


def put(part, name, at=(0, 0, 0), rot=(0, 0, 0), scale=1, mat=None, colour=None, keep=None, weld=True, only=None, uv=None, hole=None, above=None, turn=0, **kw):
    """colour= multiplies the tint a model came with. keep= is asked about the middle of each face, in the model's own
    axes. only= names the materials to put in. uv= changes a place in the picture. hole=(lowest, highest) cuts a
    box out of it, and above= all that is lower, both in the axes of the part. turn=
    spins it about its own upright before anything else."""
    path, ob = name.split("/")
    corners, groups, shade = load(path)[ob]
    xf = place(at, rot, scale) @ place(rot=(0, turn, 0))
    for was, faces in groups.items():
        if only and was not in only:
            continue
        now = mat if isinstance(mat, str) else (mat or {}).get(was, was)
        b = bmesh.new()
        layer = b.loops.layers.uv.new("UVMap")
        made = {}
        for vi, uvs in faces:
            if keep and not keep(sum((corners[i] for i in vi), Vector()) / len(vi)):
                continue
            for i in vi:
                if i not in made:
                    made[i] = b.verts.new(xf @ corners[i])
            try:
                f = b.faces.new([made[i] for i in vi])
            except ValueError:
                continue
            for l, t in zip(f.loops, uvs):
                l[layer].uv = uv(t) if uv else t
        if not made:
            b.free()
            continue
        if above is not None:
            slice_(b, (0, above, 0), (0, -1, 0), True)
        if hole:
            for i in range(3):
                for side in range(2):
                    slice_(b, hole[side], [int(i == k) for k in range(3)])
            inside = [f for f in b.faces if all(hole[0][i] < f.calc_center_median()[i] < hole[1][i] for i in range(3))]
            bmesh.ops.delete(b, geom=inside, context="FACES")
        tint = colour
        if shade:
            table = {tuple(v.co): shade[i] for i, v in made.items()}
            own = rgb(colour) if colour is not None and not callable(colour) else (1, 1, 1)
            tint = lambda c, table=table, own=own: tuple(a * b for a, b in zip(table[tuple(c)], colour(c) if callable(colour) else own))
        if weld:
            bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
        part._take(b, now, place(), uv="keep", colour=tint, **kw)
    return part
