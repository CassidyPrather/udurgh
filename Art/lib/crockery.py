"""Cor's crockery: bowls, mugs and pots with their own glazes, all on one sheet and so one draw call.

    crockery.crock(part, "54", (0, .74, 0), (0, 30, 0))      piece 54, standing there; a handle points along +x until it is turned

Art/crockery/bring.py says which pieces there are and brings more. Sizes are true, in metres.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from kit import AXES, REPO, Part, place

PATH = REPO / "Art/crockery/crockery.glb"
_shelf, _trees = {}, {}


def _all():
    """{number: (corners, the way each faces, [(corner numbers, places in the picture)])}, in Unity's axes."""
    if not _shelf:
        before, wears = set(bpy.data.objects), set(bpy.data.materials)
        bpy.ops.import_scene.gltf(filepath=str(PATH))
        for ob in [o for o in bpy.data.objects if o not in before]:
            if ob.type == "MESH":
                me, back = ob.data, AXES.inverted() @ ob.matrix_world
                turn, ways, uv = back.to_3x3(), {}, me.uv_layers.active.data
                for l, n in zip(me.loops, me.corner_normals):
                    ways[l.vertex_index] = turn @ n.vector
                _shelf[ob.name.split(".")[0].removeprefix("crock_")] = (
                    [back @ v.co for v in me.vertices], ways,
                    [(list(p.vertices)[::-1], [tuple(uv[l].uv) for l in p.loop_indices][::-1]) for p in me.polygons])
            bpy.data.objects.remove(ob)
        for m in [m for m in bpy.data.materials if m not in wears]:     # the kit makes one of that name, and must not find it taken
            bpy.data.materials.remove(m)
    return _shelf


def size(no):
    """The lowest and highest corner of a piece."""
    co = _all()[no][0]
    return Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)])


def _solid(no):
    if no not in _trees:
        co, _, faces = _all()[no]
        _trees[no] = BVHTree.FromPolygons(co, [vi for vi, _ in faces])
    return _trees[no]


def across(no, y):
    """How far the inside wall of a round piece is from its middle, y above its foot: what a drink reaches to. The furthest it is, so
    that its edge is in the wall all the way round."""
    tree, out = _solid(no), 0
    for i in range(48):
        a = math.tau * i / 48
        hit = tree.ray_cast((0, y, 0), (math.cos(a), 0, math.sin(a)))
        if hit[0]:
            out = max(out, hit[3])
    return out


def lies(no, x, z, rad=0):
    """How high the middle of a ball is that lies in a piece there, or with no size, how high the glaze is."""
    tree = _solid(no)
    y = tree.ray_cast((x, 1, z), (0, -1, 0))[0].y + rad
    while rad and tree.find_nearest((x, y, z))[3] < rad - 1e-5:
        y += .0001
    return y


def crock(part, no, at=(0, 0, 0), rot=(0, 0, 0), scale=1, mat="crockery", **kw):
    """Puts a piece in a part, or in one of the frames that some rooms measure from (In: a part, and m)."""
    whole, m = (part, Matrix()) if isinstance(part, Part) else (part.part, part.m)
    co, ways, faces = _all()[no]
    b = bmesh.new()
    layer, made, tell = b.loops.layers.uv.new("UVMap"), {}, {}
    for vi, uvs in faces:
        for i in vi:
            if i not in made:
                made[i] = b.verts.new(co[i])
                tell[tuple(made[i].co)] = ways[i]
        try:
            f = b.faces.new([made[i] for i in vi])
        except ValueError:
            continue
        for l, t in zip(f.loops, uvs):
            l[layer].uv = t
    whole._take(b, mat, m @ place(at, rot, scale), uv="keep", normal=lambda c: tell[tuple(c)], **kw)
    return part
