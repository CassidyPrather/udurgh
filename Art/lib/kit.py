"""The room kit: what every Art/rooms/<Id>.py is written in.

Everything is in Unity's axes and in metres, measured from the middle of the room's doorway at floor
height: +x is right as you walk in, +y is up, +z is further in. Rotations are Unity's, in degrees.

A room script makes Parts (one Part is one object), lights and empty spots, then calls room.save(),
which writes two files beside each other:

    Assets/Udurgh/Rooms/<Id>/Generated/<Id>.fbx         the shapes
    Assets/Udurgh/Rooms/<Id>/Generated/<Id>.rig.json    everything else, in plain words

Unity reads the second to put behaviour on the first. Nothing in either belongs to Unity, so another
engine can read them too.
"""
import json
import math
import os
import pathlib
import random
import re
import sys
import urllib.parse
import urllib.request

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

REPO = pathlib.Path(__file__).resolve().parents[2]
SHARED = REPO / "Assets/Udurgh/Shared"
CACHE = REPO / "Art/.cache"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")

# Unity's axes to Blender's. It is a mirror, so faces are turned round after it.
AXES = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

DOOR_WIDTH, DOOR_HEIGHT = 1.52, 3.1


def rotation(rot):
    x, y, z = (math.radians(a) for a in rot)
    return (Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(x, 4, "X") @ Matrix.Rotation(z, 4, "Z"))


def place(at=(0, 0, 0), rot=(0, 0, 0), scale=1):
    s = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    return Matrix.Translation(at) @ rotation(rot) @ Matrix.Diagonal((*s, 1))


def rgb(colour):
    """'#rrggbb' as linear light."""
    if not isinstance(colour, str):
        return tuple(colour)[:3]
    h = colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def mix(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(rgb(a), rgb(b)))


class Room:
    def __init__(self, id, seed=1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.id = id
        self.random = random.Random(seed)
        self.parts = []
        self.rig = {"id": id, "materials": {}, "nodes": [], "lights": [], "colliders": [], "spots": [], "air": {}}
        self._names = set()
        noise.seed_set(seed)

    # -- what things are made of ---------------------------------------------------------------

    def mat(self, name, colour="#ffffff", **spec):
        """A material. tex= a name in Shared/Textures; tile= metres per repeat; gloss, metal, glow
        ('#hex' or (r,g,b)), power (glow times this), shader ('Surface', 'Glass', 'Water', 'Sky',
        'Flame'), sway, wrap, cutout, relief=False to leave the normal map out, props={...} for
        anything else the shader has. A name that is already in Shared/Materials is used as it is."""
        spec["colour"] = colour if isinstance(colour, str) else list(colour)
        self.rig["materials"][name] = spec
        return name

    def shared(self, *names):
        """Names of materials that already live in Shared/Materials."""
        return names if len(names) > 1 else names[0]

    def tile(self, mat):
        return self.rig["materials"].get(mat, {}).get("tile", 1.0)

    # -- things ---------------------------------------------------------------------------------

    def part(self, name, at=(0, 0, 0), rot=(0, 0, 0), **rig):
        """An object whose pivot is at the given place. Extra words become its rig: kind='lamp',
        solid=True, and so on; Assets/Udurgh/Core/Editor/RoomRig.cs says what each one does."""
        base, n = name, 1
        while name in self._names:
            n += 1
            name = f"{base}_{n}"
        self._names.add(name)
        p = Part(self, name, at, rot, rig)
        self.parts.append(p)
        return p

    def light(self, at, colour="#ffd9a8", power=1.0, reach=8.0, kind="point", rot=(90, 0, 0), size=(1, 1), angle=70, **more):
        """A baked light. It costs nothing in the world, and nothing can move it there."""
        self.rig["lights"].append(dict(at=list(at), colour=list(rgb(colour)), power=power, reach=reach, kind=kind,
                                       rot=list(rot), size=list(size), angle=angle, **more))

    def collider(self, size, at, rot=(0, 0, 0)):
        self.rig["colliders"].append({"size": list(size), "at": list(at), "rot": list(rot)})

    def spot(self, kind, at, rot=(0, 0, 0), name=None, **more):
        """A place with no shape of its own: spawn, mat, seat, sound, probe, bits, sender, touch…"""
        self.rig["spots"].append(dict(kind=kind, name=name or kind, at=list(at), rot=list(rot), **more))

    def air(self, **air):
        """ambient, fog (colour), density, bounds=(centre, size)."""
        for k in ("ambient", "fog"):
            if k in air:
                air[k] = list(rgb(air[k]))
        self.rig["air"].update(air)

    def spawn(self, at=(0, 0, 2.2), yaw=0):
        self.spot("spawn", at, (0, yaw, 0))

    def doorframe(self, mat, trim=None, thickness=0.18, depth=0.34):
        """The inside of the front door, the same size as every other in the building."""
        w, h = DOOR_WIDTH, DOOR_HEIGHT
        p = self.part("doorframe")
        for side in (-1, 1):
            p.box((thickness, h + thickness, depth), (side * (w + thickness) / 2, (h + thickness) / 2, 0), mat, bevel=0.015)
        p.box((w + thickness * 2.6, thickness * 1.1, depth * 1.15), (0, h + thickness / 2, 0), mat, bevel=0.015)
        if trim:
            p.box((w + thickness * 3, 0.05, depth * 1.4), (0, h + thickness * 1.1 + 0.02, 0), trim, bevel=0.01)
            p.box((w, 0.02, depth), (0, 0.01, 0), trim, bevel=0.005)
        return p

    def wall_with_door(self, width, height, mat, thickness=0.2, left=None):
        """The wall the front door is in. left= how much of the width is to the left of the door."""
        w, h = DOOR_WIDTH + 0.1, DOOR_HEIGHT + 0.05
        left = width / 2 if left is None else left
        p = self.part("wall_front", solid=True)
        for x0, x1 in ((-left, -w / 2), (w / 2, width - left)):
            p.box((x1 - x0, height, thickness), ((x0 + x1) / 2, height / 2, -thickness / 2 + 0.02), mat, bevel=0)
        p.box((w, height - h, thickness), (0, h + (height - h) / 2, -thickness / 2 + 0.02), mat, bevel=0)
        return p

    def sky(self, radius, mat, squash=0.6, at=(0, 0, 0), segments=32):
        """The inside of a dome. Give it a material with shader='Sky' and it lights the room too."""
        p = self.part("sky", at, sky=True)
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=segments, v_segments=segments // 2, radius=radius)
        b.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        b.transform(Matrix.Diagonal((1, squash, 1, 1)))
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
        p._take(b, mat, Matrix(), uv="keep", smooth=True)
        return p

    # -- the way out ------------------------------------------------------------------------------

    def save(self):
        folder = REPO / "Assets/Udurgh/Rooms" / self.id / "Generated"
        folder.mkdir(parents=True, exist_ok=True)
        blend = {}
        triangles = 0
        for p in self.parts:
            ob = p._object(blend)
            if ob is None:
                continue
            tris = sum(len(f.vertices) - 2 for f in ob.data.polygons)
            triangles += tris
            node = dict(name=p.name, at=list(p.at), rot=list(p.rot), mats=p.slots, tris=tris, **p.rig)
            if p.parent:
                node["parent"] = p.parent.name
            self.rig["nodes"].append(node)
        self.rig["triangles"] = triangles
        used = {m for n in self.rig["nodes"] for m in n["mats"]}
        self.rig["materials"] = {k: v for k, v in sorted(self.rig["materials"].items()) if k in used}
        bpy.ops.export_scene.fbx(
            filepath=str(folder / (self.id + ".fbx")), object_types={"MESH"}, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, mesh_smooth_type="OFF",
            use_mesh_modifiers=False, colors_type="LINEAR", use_tspace=False, bake_anim=False, path_mode="STRIP",
            axis_forward="-Z", axis_up="Y")
        text = json.dumps(_given(self.rig), indent=1)
        # One line for each short list, so a moved lamp is a one-line diff.
        text = re.sub(r"\[\s+([^\[\]{}]*?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m.group(1)) + "]", text)
        (folder / (self.id + ".rig.json")).write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"[kit] {self.id}: {len(self.rig['nodes'])} parts, {triangles} triangles, "
              f"{len(self.rig['materials'])} materials, {len(self.rig['lights'])} lights")


def _given(value):
    """The same without what was left at None, which means the same as not having said it."""
    if isinstance(value, dict):
        return {k: _given(v) for k, v in value.items() if v is not None}
    return [_given(v) for v in value] if isinstance(value, (list, tuple)) else value


def _round(values):
    return [round(float(v), 4) for v in values]


class Part:
    """One object. Every shape added to it is placed from the part's own pivot."""

    def __init__(self, room, name, at, rot, rig):
        self.room, self.name = room, name
        self.at, self.rot = _round(at), _round(rot)
        self.rig = rig
        self.slots = []
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.col = None
        self.parent = rig.pop("parent", None)
        self.smooth_angle = rig.pop("smooth_angle", 38)
        # turned=True leaves the shape as it was built and has the engine turn the object, for things
        # that go on to move about their own axes. Everything else has its turn built in.
        self.turned = rig.get("turned", False)

    def _slot(self, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def _take(self, source, mat, xf, uv="box", smooth=True, colour=None, sway=None, spin_uv=0, uv_all=None):
        """Moves the faces of a bmesh into this part."""
        source.transform(xf)
        if xf.to_3x3().determinant() < 0:
            bmesh.ops.reverse_faces(source, faces=source.faces[:])
        source.normal_update()
        slot = self._slot(mat)
        tile = self.room.tile(mat)
        if (colour is not None or sway is not None) and self.col is None:
            self.col = self.bm.loops.layers.float_color.new("Col")
            for f in self.bm.faces:
                for l in f.loops:
                    l[self.col] = (1, 1, 1, 0)
        old_uv = source.loops.layers.uv.active
        tint = rgb(colour) if colour is not None and not callable(colour) else (1, 1, 1)
        verts = {v: self.bm.verts.new(v.co) for v in source.verts}
        for f in source.faces:
            try:
                g = self.bm.faces.new([verts[v] for v in f.verts])
            except ValueError:
                continue
            g.material_index = slot
            g.smooth = smooth
            n = f.normal
            a = (abs(n.x), abs(n.y), abs(n.z))
            for l, m in zip(f.loops, g.loops):
                if callable(uv_all):
                    p = uv_all(l.vert.co)
                    m[self.uv].uv = (p[0] / tile, p[1] / tile)
                elif uv_all is not None:
                    m[self.uv].uv = uv_all
                elif uv == "box" or old_uv is None:
                    c = l.vert.co
                    if a[1] >= a[0] and a[1] >= a[2]:
                        p = (c.x, c.z)
                    elif a[0] >= a[2]:
                        p = (c.z, c.y)
                    else:
                        p = (c.x, c.y)
                    if spin_uv:
                        p = (p[1], p[0])
                    m[self.uv].uv = (p[0] / tile, p[1] / tile)
                else:
                    m[self.uv].uv = l[old_uv].uv
                if self.col is not None:
                    c3 = rgb(colour(l.vert.co)) if callable(colour) else tint
                    s = sway(l.vert.co) if callable(sway) else (sway or 0)
                    m[self.col] = (*c3, s)
        source.free()
        return self

    # -- shapes -----------------------------------------------------------------------------------

    def box(self, size, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=0.01, segments=1, taper=1.0, lean=(0, 0), **kw):
        """taper: how wide the top is against the bottom. lean: how far the top slides, x and z."""
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts:
            up = v.co.y + 0.5
            k = 1 + (taper - 1) * up
            v.co = Vector((v.co.x * size[0] * k + lean[0] * up, v.co.y * size[1], v.co.z * size[2] * k + lean[1] * up))
        if bevel:
            width = min(bevel, min(size) * 0.45)
            bmesh.ops.bevel(b, geom=b.edges[:], offset=width, segments=segments, profile=0.7, affect="EDGES", clamp_overlap=True)
        return self._take(b, mat, place(at, rot), **kw)

    def cyl(self, r, h, at=(0, 0, 0), mat="ivory", r2=None, seg=16, rot=(0, 0, 0), bevel=0.0, caps=True, **kw):
        """Stands on its base."""
        r2 = r if r2 is None else r2
        profile = [(r, 0), (r2, h)]
        if bevel:
            b = min(bevel, h * 0.45, max(r, r2) * 0.9)
            profile = [(max(0, r - b), 0), (r, b), (r2, h - b), (max(0, r2 - b), h)]
        return self.lathe(profile, at, mat, seg, rot, caps, **kw)

    def lathe(self, profile, at=(0, 0, 0), mat="ivory", seg=20, rot=(0, 0, 0), caps=True, scale=1, wobble=0, **kw):
        """Turns a profile of (radius, height), bottom to top, about the upright axis."""
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        rings = []
        for k, (r, y) in enumerate(profile):
            if r < 1e-4:
                rings.append([b.verts.new((0, y, 0))])
                continue
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                rr = r * (1 + wobble * noise.noise(Vector((math.cos(a) * 1.7, y * 3 + k, math.sin(a) * 1.7))))
                ring.append(b.verts.new((rr * math.cos(a), y, rr * math.sin(a))))
            rings.append(ring)
        around = max(1, round(2 * math.pi * max(p[0] for p in profile)))
        run = 0
        for k in range(len(rings) - 1):
            lo, hi = rings[k], rings[k + 1]
            step = math.dist(profile[k], profile[k + 1])
            for i in range(seg):
                j = (i + 1) % seg
                if len(lo) == 1 and len(hi) == 1:
                    break
                if len(lo) == 1:
                    vs, us = [lo[0], hi[i], hi[j]], [(i + .5, run), (i, run + step), (i + 1, run + step)]
                elif len(hi) == 1:
                    vs, us = [lo[i], hi[0], lo[j]], [(i, run), (i + .5, run + step), (i + 1, run)]
                else:
                    vs, us = [lo[i], hi[i], hi[j], lo[j]], [(i, run), (i, run + step), (i + 1, run + step), (i + 1, run)]
                f = b.faces.new(vs)
                for l, (u, v) in zip(f.loops, us):
                    l[uv].uv = (u / seg * around, v)
            run += step
        if caps:
            for ring, flip in ((rings[0], False), (rings[-1], True)):
                if len(ring) > 2:
                    f = b.faces.new(ring if not flip else ring[::-1])
                    for l in f.loops:
                        l[uv].uv = (l.vert.co.x, l.vert.co.z)
        kw.setdefault("uv", "keep")
        tile = self.room.tile(mat)
        for f in b.faces:
            for l in f.loops:
                l[uv].uv /= tile
        return self._take(b, mat, place(at, rot, scale), **kw)

    def ball(self, r, at=(0, 0, 0), mat="ivory", scale=(1, 1, 1), seg=16, rot=(0, 0, 0), rough=0, **kw):
        b = bmesh.new()
        if seg < 8:
            bmesh.ops.create_icosphere(b, subdivisions=max(1, seg // 3), radius=r)
        else:
            bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(4, seg // 2), radius=r)
            b.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        if rough:
            for v in b.verts:
                v.co *= 1 + rough * noise.noise(v.co / r * 1.3 + Vector(at))
        return self._take(b, mat, place(at, rot, scale), **kw)

    def rock(self, r, at=(0, 0, 0), mat="ivory", scale=(1, 0.7, 1), rough=0.5, detail=2, rot=None, **kw):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=detail, radius=r)
        off = Vector((self.room.random.uniform(0, 99), self.room.random.uniform(0, 99), 0))
        for v in b.verts:
            n = v.co.normalized()
            v.co *= 1 + rough * (noise.noise(n * 1.2 + off) + 0.4 * noise.noise(n * 3 + off))
        rot = rot or (0, self.room.random.uniform(0, 360), 0)
        kw.setdefault("smooth", True)
        return self._take(b, mat, place(at, rot, scale), **kw)

    def tube(self, points, r, mat="ivory", seg=8, caps=True, **kw):
        """A round bar along points. r is a number, or one for each point."""
        pts = [Vector(p) for p in points]
        radii = [r] * len(pts) if isinstance(r, (int, float)) else list(r)
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        rings, runs = [], [0]
        up = Vector((0.123, 1, 0.077)).normalized()
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = up.cross(d)
            if side.length < 1e-3:
                side = Vector((1, 0, 0))
            side.normalize()
            up = d.cross(side).normalized()
            rings.append([b.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * radii[i])
                          for a in (2 * math.pi * k / seg for k in range(seg))])
            if i:
                runs.append(runs[-1] + (p - pts[i - 1]).length)
        tile = self.room.tile(mat)
        around = max(1, round(2 * math.pi * max(radii) / tile))
        for i in range(len(rings) - 1):
            for k in range(seg):
                j = (k + 1) % seg
                f = b.faces.new([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]])
                for l, (u, v) in zip(f.loops, [(k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1)]):
                    l[uv].uv = (u / seg * around, runs[v] / tile)
        if caps:
            b.faces.new(rings[0][::-1])
            b.faces.new(rings[-1])
        kw.setdefault("uv", "keep")
        return self._take(b, mat, Matrix(), **kw)

    def curve(self, points, r, mat="ivory", seg=8, steps=6, **kw):
        """tube, but through the points in a smooth line."""
        pts = [Vector(p) for p in points]
        radii = [r] * len(pts) if isinstance(r, (int, float)) else list(r)
        out, rr = [], []
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
            for s in range(steps):
                f = s / steps
                out.append(0.5 * ((2 * p1) + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
                rr.append(radii[i] + (radii[i + 1] - radii[i]) * f)
        out.append(pts[-1])
        rr.append(radii[-1])
        return self.tube(out, rr, mat, seg, **kw)

    def prism(self, outline, h, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=0.0, **kw):
        """An outline of (x, z), pushed up by h."""
        b = bmesh.new()
        lo = [b.verts.new((x, 0, z)) for x, z in outline]
        hi = [b.verts.new((x, h, z)) for x, z in outline]
        n = len(lo)
        b.faces.new(lo)
        b.faces.new(hi[::-1])
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([lo[i], hi[i], hi[j], lo[j]])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        if bevel:
            bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        return self._take(b, mat, place(at, rot), **kw)

    def plate(self, outline, depth, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=0.0, offset=0.0, **kw):
        """An outline of (x, y) standing up, pushed towards +z by depth, starting at offset."""
        return self._plate(outline, depth, at, mat, rot, bevel, offset, **kw)

    def _plate(self, outline, depth, at, mat, rot, bevel, offset=0.0, **kw):
        b = bmesh.new()
        lo = [b.verts.new((x, y, offset)) for x, y in outline]
        hi = [b.verts.new((x, y, offset + depth)) for x, y in outline]
        n = len(lo)
        b.faces.new(lo)
        b.faces.new(hi[::-1])
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([lo[i], hi[i], hi[j], lo[j]])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        if bevel:
            bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        return self._take(b, mat, place(at, rot), **kw)

    def card(self, w, h, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), both=False, uv_box=(0, 0, 1, 1), base=False, **kw):
        """A flat picture, seen from its +z side. base: stands on its bottom edge."""
        for flip in ((False, True) if both else (False,)):
            b = bmesh.new()
            uv = b.loops.layers.uv.new("UVMap")
            y0 = 0 if base else -h / 2
            corners = [(-w / 2, y0), (w / 2, y0), (w / 2, y0 + h), (-w / 2, y0 + h)]
            u0, v0, u1, v1 = uv_box
            # Seen from +z in Unity's axes, +x is on the left.
            uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]
            vs = [b.verts.new((x, y, 0)) for x, y in corners]
            f = b.faces.new(vs)
            for l, c in zip(f.loops, uvs):
                l[uv].uv = c
            if flip:
                b.transform(Matrix.Rotation(math.pi, 4, "Y"))
            self._take(b, mat, place(at, rot), uv="keep", **kw)
        return self

    def sheet(self, point, nu, nv, mat="ivory", both=False, uv_scale=None, thick=0, uv_at=(0, 0), **kw):
        """A surface: point(u, v) for u and v from 0 to 1. Faces +y where u runs along x and v along z."""
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        grid = [[b.verts.new(Vector(point(i / nu, j / nv))) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                f = b.faces.new([grid[a][c] for a, c in q])
                for l, (a, c) in zip(f.loops, q):
                    if uv_scale:
                        l[uv].uv = (uv_at[0] + a / nu * uv_scale[0], uv_at[1] + c / nv * uv_scale[1])
        bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5)
        if thick:
            bmesh.ops.solidify(b, geom=b.faces[:], thickness=-thick)
        elif both:
            dup = bmesh.ops.duplicate(b, geom=b.verts[:] + b.edges[:] + b.faces[:])
            bmesh.ops.reverse_faces(b, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])
        return self._take(b, mat, Matrix(), uv="keep" if uv_scale else "box", **kw)

    def text(self, string, size, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), depth=0.01, font=None, align="CENTER", **kw):
        """Letters read from their +z side."""
        cu = bpy.data.curves.new("text", "FONT")
        cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = string, size, depth / 2, align, "CENTER"
        cu.resolution_u = 3
        if font:
            cu.font = bpy.data.fonts.load(str(REPO / "Art/fonts" / font), check_existing=True)
        ob = bpy.data.objects.new("text", cu)
        bpy.context.scene.collection.objects.link(ob)
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        b = bmesh.new()
        b.from_mesh(me)
        bpy.data.meshes.remove(me)
        # Blender's letters face +z with +x to the reader's right; here +x is to the reader's left.
        b.transform(Matrix.Diagonal((-1, 1, 1, 1)))
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
        return self._take(b, mat, place(at, rot), smooth=False, **kw)

    def prop(self, asset, at=(0, 0, 0), rot=(0, 0, 0), scale=1, mat=None, fit=None, floor=True, **kw):
        """A model from the CC0 library, by its id ('furniture-bits/couch'), or a .glb/.fbx/.obj path in the
        repo. fit= height in metres to make it. mat= wear this instead of its own colours. It keeps its
        own texture otherwise, copied to Shared/Textures."""
        groups = load_model(self.room, asset)
        lo = min(co[1] for g in groups for co in g["co"])
        hi = max(co[1] for g in groups for co in g["co"])
        k = (fit / (hi - lo)) if fit else 1
        s = tuple(k * v for v in ((scale,) * 3 if isinstance(scale, (int, float)) else scale))
        for g in groups:
            b = bmesh.new()
            uv = b.loops.layers.uv.new("UVMap")
            vs = [b.verts.new((c[0], c[1] - (lo if floor else 0), c[2])) for c in g["co"]]
            for face, uvs, smooth in g["faces"]:
                try:
                    f = b.faces.new([vs[i] for i in face])
                except ValueError:
                    continue
                for l, c in zip(f.loops, uvs):
                    l[uv].uv = c
            loose = [v for v in b.verts if not v.link_faces]
            bmesh.ops.delete(b, geom=loose, context="VERTS")
            self._take(b, mat or g["mat"], place(at, rot, s), uv="box" if mat else "keep", smooth=True, **kw)
        return self

    # -- finishing -------------------------------------------------------------------------------

    def wonk(self, amount=0.01, scale=0.8):
        """Nothing here is quite straight."""
        off = Vector(self.at) * 0.37
        for v in self.bm.verts:
            q = v.co * scale + off
            v.co += amount * Vector((noise.noise(q), noise.noise(q + Vector((7, 0, 0))), noise.noise(q + Vector((0, 9, 0)))))
        return self

    def bend(self, fn):
        for v in self.bm.verts:
            v.co = Vector(fn(v.co))
        return self

    def _object(self, blend):
        if not self.bm.faces:
            return None
        bm = self.bm
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.transform(AXES if self.turned else AXES @ rotation(self.rot))
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for m in self.slots:
            if m not in blend:
                blend[m] = bpy.data.materials.new(m)
            me.materials.append(blend[m])
        me.set_sharp_from_angle(angle=math.radians(self.smooth_angle))
        ob = bpy.data.objects.new(self.name, me)
        ob.location = AXES @ Vector(self.at)
        bpy.context.scene.collection.objects.link(ob)
        return ob


_models = {}


def load_model(room, asset):
    if asset in _models:
        groups = _models[asset]
    else:
        path = fetch(asset)
        before = set(bpy.data.objects)
        if path.suffix in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(path))
        elif path.suffix == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(path))
        else:
            bpy.ops.wm.obj_import(filepath=str(path))
        new = [o for o in bpy.data.objects if o not in before]
        groups = []
        slug = re.sub(r"\W+", "_", asset.split("/")[0]).lower()
        for ob in new:
            if ob.type != "MESH":
                continue
            me, w = ob.data, ob.matrix_world
            back = AXES.inverted() @ w
            flip = back.to_3x3().determinant() < 0
            layer = me.uv_layers.active
            for index in range(max(1, len(me.materials))):
                m = me.materials[index] if me.materials else None
                faces = []
                for p in me.polygons:
                    if p.material_index != index:
                        continue
                    vi = list(p.vertices)
                    uvs = [tuple(layer.data[l].uv) if layer else (0, 0) for l in p.loop_indices]
                    if flip:
                        vi, uvs = vi[::-1], uvs[::-1]
                    faces.append((vi, uvs, p.use_smooth))
                if faces:
                    name, spec = model_material(slug, m)
                    groups.append({"co": [tuple(back @ v.co) for v in me.vertices], "faces": faces, "mat": name, "spec": spec})
        for o in new:
            bpy.data.objects.remove(o)
        _models[asset] = groups
    for g in groups:
        room.rig["materials"].setdefault(g["mat"], g["spec"])
    return groups


def model_material(slug, m):
    """A texture if it has one, otherwise its plain colour."""
    if m is None:
        return slug + "_plain", {"colour": "#cccccc", "gloss": 0.2}
    image, colour, rough, metal = None, (0.8, 0.8, 0.8), 0.8, 0
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                colour = tuple(n.inputs["Base Color"].default_value)[:3]
                rough, metal = n.inputs["Roughness"].default_value, n.inputs["Metallic"].default_value
                if n.inputs["Base Color"].links:
                    source = n.inputs["Base Color"].links[0].from_node
                    while source and source.type != "TEX_IMAGE":
                        link = next((i.links[0] for i in source.inputs if i.links), None)
                        source = link.from_node if link else None
                    image = source.image if source else None
    if image:
        stem = re.sub(r"\W+", "_", pathlib.Path(image.name).stem).lower()
        stem = stem if stem.startswith(slug[:6]) else slug + "_" + stem
        out = SHARED / "Textures" / (stem + ".png")
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            if max(image.size) > 1024:
                k = 1024 / max(image.size)
                image.scale(int(image.size[0] * k), int(image.size[1] * k))
            image.filepath_raw, image.file_format = str(out), "PNG"
            image.save()
        return stem, {"colour": "#ffffff", "tex": stem, "gloss": 0.2, "relief": False}
    name = slug + "_" + re.sub(r"\W+", "_", m.name).lower()
    return name, {"colour": list(colour), "gloss": round(1 - rough, 2), "metal": round(metal, 2)}


def fetch(asset):
    """The model's file, from the repo or the CC0 library's LAN mirror, kept in Art/.cache."""
    local = REPO / asset
    if local.suffix in (".glb", ".gltf", ".fbx", ".obj") and local.exists():
        return local
    pack = asset.split("/")[0]
    index = CACHE / (pack + ".json")
    if not index.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"{LIBRARY}/index/by-pack/{pack}.json", index)
    data = json.loads(index.read_text(encoding="utf-8"))
    record = next(r for r in (data if isinstance(data, list) else data["items"]) if r["id"] == asset)
    form = next(f for f in ("glb", "gltf", "obj", "fbx") if f in record["formats"])
    files = record["formats"][form]
    for rel in [files["file"], *files["deps"]]:
        out = CACHE / rel
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(f"{LIBRARY}/{urllib.parse.quote(rel)}", out)
    return CACHE / files["file"]
