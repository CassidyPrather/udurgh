"""The rabbits, and the stars they like."""
import math

import bmesh
import bpy  # makes mathutils importable where bpy is a module
from mathutils import Matrix, Vector, noise

from kit import mix, place


def star(p, at, rot, rad, mat, thick=.12, puffy=.5, **kw):
    """A stuffed star, one point up, facing +z. puffy: how far out its waist is."""
    m = place(at, rot)
    fine = rad >= .1
    line = []
    for k in range(5):
        a = math.pi / 2 + k * 2 * math.pi / 5
        shoulder = [(.30, puffy + .20)] if fine else []
        line += [(a - .62, puffy + .035), *((a - d, q) for d, q in shoulder), (a - .085, .945), (a, .995), (a + .085, .945), *((a + d, q) for d, q in shoulder)]
    n, pts, faces = len(line), [], []
    ts = (.94, .80, .58, .30) if fine else (.86, .52)
    rim = [m @ Vector((math.cos(a) * q * rad, math.sin(a) * q * rad, 0)) for a, q in line]
    pts += rim
    for side in (1, -1):
        rows = [list(range(n))]
        for t in (*ts, 0):
            row = []
            for a, q in (line if t else line[:1]):
                row.append(len(pts))
                pts.append(m @ Vector((math.cos(a) * q * rad * t, math.sin(a) * q * rad * t, side * thick / 2 * (1 - t ** 2.2) ** .55 * (1 - .10 * (q > .9)))))
            rows.append(row)
        for o, i in zip(rows, rows[1:]):
            for k in range(n):
                j = (k + 1) % n
                q = (o[k], o[j], i[0]) if len(i) == 1 else (o[k], o[j], i[j], i[k])
                faces.append(q if side > 0 else q[::-1])
    return p.mesh(pts, faces, mat, **kw)


# One skin over a lot of balls, (middle, half sizes, turn), made once and stamped out in whatever colour.
BALLS = [((0, .32, -.03), (.27, .32, .255)), ((0, .19, -.055), (.292, .19, .27)), ((0, .47, .045), (.195, .24, .18)), ((0, .80, .07), (.245, .215, .222)), ((0, .738, .222), (.112, .083, .080)),
         *[b for s in (-1, 1) for b in (
             ((s * .197, .17, .03), (.112, .165, .19)), ((s * .172, .056, .235), (.080, .056, .135)), ((s * .098, .25, .190), (.060, .20, .066), (10, 0, 0)), ((s * .105, .755, .158), (.114, .099, .108)),
             ((s * .108, 1.11, .010), (.076, .30, .044), (-7, 0, -s * 9)))]]
_skins = {}


def _skin(tris):
    if tris not in _skins:
        b = bmesh.new()
        for c, size, *turn in BALLS:
            one = bmesh.new()
            bmesh.ops.create_icosphere(one, subdivisions=3, radius=1)
            one.transform(place(c, turn[0] if turn else (0, 0, 0), size))
            me = bpy.data.meshes.new("one")
            one.to_mesh(me)
            one.free()
            b.from_mesh(me)
            bpy.data.meshes.remove(me)
        me = bpy.data.meshes.new("skin")
        b.to_mesh(me)
        b.free()
        ob = bpy.data.objects.new("skin", me)
        bpy.context.scene.collection.objects.link(ob)
        m = ob.modifiers.new("a", "REMESH")
        m.mode, m.voxel_size = "VOXEL", .021
        m = ob.modifiers.new("b", "SMOOTH")
        m.factor, m.iterations = .5, 5
        m = ob.modifiers.new("c", "DECIMATE")
        m.use_collapse_triangulate = True
        look = lambda: ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m.ratio = min(1, tris / max(1, sum(len(q.vertices) - 2 for q in look().data.polygons)))
        done = bpy.data.meshes.new_from_object(look())
        _skins[tris] = [Vector((v.co.x, max(0, v.co.y), v.co.z)) for v in done.vertices], [tuple(q.vertices) for q in done.polygons]
        bpy.data.objects.remove(ob)
        for old in (me, done):
            bpy.data.meshes.remove(old)
    return _skins[tris]


def bunny(p, at, yaw, s, body, inner="ceri_pink", tilt=0, plush="plush", seg=14):
    """A small stuffed rabbit, sitting, looking the way yaw points; 1.4 of s to the tips of its ears. There is one of
    these in most rooms if you look. With seg under 12 it is one of a heap, with fewer faces."""
    m = place(at, (tilt, yaw, 0), s)
    near = seg >= 12
    back = m.inverted()
    ease = lambda x: max(0, min(1, x)) ** 2 * (3 - 2 * max(0, min(1, x)))
    head = Vector((0, .80, .07))

    def fur(co):
        v = back @ co
        c = mix(body, "#8a6aa0", .08 + .06 * noise.noise(v * 5))
        c = mix(c, "#ffffff", .65 * ease((v.z - .13) * 6) * ease((.62 - v.y) * 5))
        c = mix(c, "#ffffff", ease((.15 - (v - head - Vector((0, -.06, .165))).length) * 9) * .8)
        blush = min((v - head - Vector((x * .165, -.055, .135))).length for x in (-1, 1))
        return mix(c, "#ff8fb0", ease((.075 - blush) * 20) * .75)
    pts, faces = _skin(1500 if near else 440)
    p.mesh([m @ v for v in pts], faces, plush, colour=fur, _round=True)

    def bit(c, size, mat, rot=(0, 0, 0), n=10, **kw):
        n = n if near else 6
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=n, v_segments=max(4, n // 2 + 1), radius=1)
        b.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        p._take(b, mat, m @ place(c, rot, size), **kw)
    x, y, z = head
    for q in (-1, 1):
        bit((q * .125, y + .035, z + .178), (.030, .036, .020), "ink", (0, q * 32, 0), 12)
        if near:
            bit((q * .125 + .010, y + .050, z + .1965), (.0085, .0085, .005), plush, n=8, colour="#ffffff")
        bit((q * .110, 1.115, .046), (.045, .225, .016), inner, (-7, 0, -q * 9))
        low = z + .238
        p.tube([m @ Vector(v) for v in ((0, y - .032, low), (q * .012, y - .060, low + .003), (q * .036, y - .066, low - .004))], .0038 * s, "ink", seg=5 if near else 3, caps=False)
    bit((0, y - .020, z + .237), (.023, .015, .014), inner)
    bit((0, .17, -.290), (.084, .084, .078), plush, colour="#ffffff")
