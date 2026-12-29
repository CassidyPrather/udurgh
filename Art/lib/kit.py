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
import datetime
import itertools
import json
import math
import os
import pathlib
import random
import re
import sys
import types
import urllib.parse
import urllib.request

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

REPO = pathlib.Path(__file__).resolve().parents[2]


def _steady():
    """Blender's exporter writes the time into every file, so that a room which did not change would be some megabytes more in
    git each time it is built. The same room makes the same file; scripts/room.sh sees to the rest."""
    from io_scene_fbx import export_fbx_bin
    export_fbx_bin.datetime = types.SimpleNamespace(datetime=types.SimpleNamespace(now=lambda: datetime.datetime(2026, 1, 1)))


SHARED = REPO / "Assets/Udurgh/Shared"
CACHE = REPO / "Art/.cache"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")

# Unity's axes to Blender's. It is a mirror, so faces are turned round after it.
AXES = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

DOOR_WIDTH, DOOR_HEIGHT = 1.52, 3.1

PALETTE = json.loads((SHARED / "palette.json").read_text(encoding="utf-8"))
# Which way the grain runs in the pictures that have one, and which pictures are wider than they are tall.
GRAIN = {"boards": "u", "planks_dark": "u", "bark": "v", "cedar": "v", "planks": "v"}
WIDE = {"boards": 2.0, "plaster": 2.0, "skim": 2.0}


def sides(r):
    """How many sides something round needs at this radius, for somebody whose nose is against it."""
    for upto, n in ((.007, 8), (.02, 10), (.05, 14), (.1, 20), (.2, 28), (.45, 36), (.9, 44)):
        if r <= upto:
            return n
    return 48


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


def through(points, r=0, steps=6):
    """The points of a smooth line through these, and its radius at each; the same line that Part.curve draws, for
    whatever has to sit on it. If it ends where it began it goes round smoothly."""
    pts = [Vector(p) for p in points]
    radii = [r] * len(pts) if isinstance(r, (int, float)) else list(r)
    ring = len(pts) > 3 and (pts[0] - pts[-1]).length < 1e-5
    out, rr = [], []
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[-2] if ring else pts[0]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else pts[1] if ring else pts[-1]
        for s in range(steps):
            f = s / steps
            out.append(0.5 * ((2 * p1) + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
            rr.append(radii[i] + (radii[i + 1] - radii[i]) * f)
    return [*out, pts[-1]], [*rr, radii[-1]]


class Room:
    def __init__(self, id, seed=1, finest=0, tidy=False):
        """For a room with hundreds of small things in it. finest: the shortest facet worth drawing, in metres; turned
        things too small for the sides they ask for get fewer, never under ten. tidy: leave out the faces that the rest
        of their own part hides, like the back of a plate on a door."""
        self.finest, self.tidy = finest, tidy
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
        anything else the shader has. covers= for what lies close over a surface that is baked, and is open underneath: a
        raised field on a wall, a bank of sand. Without it there is a dark smear round its edge. A tint is multiplied with the picture, and most pictures are dark: 'cloth' is a
        grey of 0.27 in linear light. Where the colours are true ones, as of books, lift them: colour=(2.4, 2.4, 2.4).
        The name has to be the room's own: Unity takes a shared material of the same name instead."""
        if name in PALETTE or (SHARED / "Materials" / f"{name}.mat").exists():
            raise ValueError(f"{name!r} is already a shared material: use it without r.mat, or call this one something else")
        spec["colour"] = colour if isinstance(colour, str) else list(colour)
        self.rig["materials"][name] = spec
        return name

    def shared(self, *names):
        """Names of materials that already live in Shared/Materials."""
        return names if len(names) > 1 else names[0]

    def _spec(self, mat):
        return self.rig["materials"].get(mat) or PALETTE.get(mat) or {}

    def tile(self, mat):
        return self._spec(mat).get("tile", 1.0)

    def tiles(self, mat):
        """Metres that one repeat covers, across the picture and up it."""
        k = math.sqrt(WIDE.get(self._spec(mat).get("tex"), 1))
        return self.tile(mat) * k, self.tile(mat) / k

    def grain(self, mat):
        """'u' or 'v', the way the wood runs in the material's picture, or None."""
        return GRAIN.get(self._spec(mat).get("tex"))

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
        """ambient, fog (colour), density, bounds=(centre, size). edge: over how many metres, inside those bounds, its light
        turns into what is beyond. For a sea, which has no wall to hide the line; a mesh with lm=0 out there would
        take the light of its own middle."""
        for k in ("ambient", "fog"):
            if k in air:
                air[k] = list(rgb(air[k]))
        self.rig["air"].update(air)

    def spawn(self, at=(0, 0, 2.2), yaw=0):
        self.spot("spawn", at, (0, yaw, 0))

    def doorframe(self, mat, trim=None, thickness=0.18, depth=0.34):
        """The inside of the front door, the same size as every other in the building."""
        w, h = DOOR_WIDTH, DOOR_HEIGHT
        t, d = thickness, depth
        p = self.part("doorframe")
        # Posts and a lintel, let a little into the floor.
        for side in (-1, 1):
            p.box((t, h + t * .6, d), (side * (w + t) / 2, (h + t * .6) / 2 - .015, 0), mat, bevel=0.012)
        p.box((w + t * 2.6, t * 1.1, d * 1.15), (0, h + t / 2 + .0045, 0), mat, bevel=0.015)
        for z in (-1, 1):
            face = z * d / 2
            for side in (-1, 1):
                x = side * (w + t) / 2
                # A block at the foot, two reeds up the post, and a small block where they meet the lintel.
                p.box((t * .96, .24, .036), (x + side * .002, .105, face + z * .008), mat, bevel=.008)
                p.box((t * .8, .022, .03), (x, .233, face + z * .004), mat, bevel=.007)
                for k in (-1, 1):
                    p.box((.034, h - .25 - .13, .022), (x + k * .036, .24 + (h - .38) / 2, face + z * .002), mat, bevel=.008)
                p.box((t * .9, .135, .03), (x, h - .0675, face + z * .006), mat, bevel=.008)
                p.lathe([(.036, 0), (.034, .006), (.022, .008), (.012, .012), (0, .013)], (x, h - .068, face + z * .020), trim or mat, 20, (z * 90, 0, 0))
        if trim:
            # A capping board in two steps, and a saddle to walk over.
            p.box((w + t * 2.8, 0.03, d * 1.27), (0, h + t * 1.1 + .0, 0), trim, bevel=0.008)
            p.box((w + t * 3, 0.026, d * 1.4), (0, h + t * 1.1 + 0.027, 0), trim, bevel=0.009)
            p.box((w + .01, 0.03, d), (0, 0.003, 0), trim, bevel=0.012)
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

    def _plug(self):
        """Closes the ends of things that were left open and are not for looking into: the underside of a stool, the
        back of a plaque, the end of a rod. One flat face does what lining the whole inside would do."""
        added = 0
        for p in self.parts:
            if p.rig.get("sky"):
                continue
            turn = rotation(p.rot).to_3x3()
            p.bm.normal_update()
            key = lambda v: (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
            ways, tree_faces, points, clear = {}, [], [], set()
            for f in p.bm.faces:
                tree_faces.append(tuple(range(len(points), len(points) + len(f.verts))))
                points.extend(v.co.copy() for v in f.verts)
                spec = self._spec(p.slots[f.material_index])
                if spec.get("shader") not in (None, "Surface") or spec.get("alpha"):
                    clear.add(len(tree_faces) - 1)
                if spec.get("shader") not in (None, "Surface") or any(spec.get(k) for k in ("alpha", "cutout", "twosided", "covers", "emission", "glow")):
                    continue
                for l in f.loops:
                    a, b = key(l.vert), key(l.link_loop_next.vert)
                    if a != b:
                        ways.setdefault((a, b), []).append((f, l))
            after, twice = {}, set()
            for (a, b), at in ways.items():
                if len(at) == 1 and (b, a) not in ways:
                    if b in after:
                        twice.add(b)
                    # The other way round from the face that it closes.
                    after[b] = (a, at[0][1])
            if not after:
                continue
            tree, done = BVHTree.FromPolygons(points, tree_faces), set()
            for start in list(after):
                ring, at = [], start
                while at in after and at not in done and at not in twice:
                    done.add(at)
                    ring.append(at)
                    at = after[at][0]
                if len(ring) < 3 or at != start:
                    continue
                c = [Vector(q) for q in ring]
                mid = sum(c, Vector()) / len(c)
                n = sum((a.cross(b) for a, b in zip(c, c[1:] + c[:1])), Vector())
                if n.length < 1e-7:
                    continue
                n.normalize()
                wide = max((q - mid).length for q in c)
                if max(abs((q - mid).dot(n)) for q in c) > max(.0015, wide * .04):
                    continue
                if (turn @ n).y > -.5 and wide > .02:
                    # Not underneath, and big enough to be a mouth, or a window. Only the back of something flat, then.
                    if wide > .25 or tree.ray_cast(mid - n * .0005, -n, .06)[0] is None or (turn @ n).y > .3:
                        continue
                # Nothing in it but its own inside: under a lampshade there is a bulb.
                inside = [tree.ray_cast(mid.lerp(q, .5) - n * .0005, -n, .4) for q in c[::max(1, len(c) // 6)]]
                if any(hit is None or m.dot(n) > 0 or i in clear for hit, m, i, _ in inside):
                    continue
                if wide > .02 and max(far for *_, far in inside) > wide * .6:
                    continue  # a bell, a cup upside down, an umbrella
                f = after[ring[0]][1].face
                if sum(abs(after[q][1].face.normal.dot(n)) > .97 for q in ring) * 2 > len(ring):
                    continue  # the edge of something flat, not of a hole
                try:
                    g = p.bm.faces.new([p.bm.verts.new(q) for q in c])
                except ValueError:
                    continue
                g.material_index, g.smooth = f.material_index, False
                mat = p.slots[f.material_index]
                tu, tv = self.tiles(mat)
                side = n.orthogonal().normalized()
                up = n.cross(side)
                for l, q in zip(g.loops, c):
                    l[p.uv].uv = (q.dot(side) / tu, q.dot(up) / tv)
                    if p.col is not None:
                        l[p.col] = after[ring[0]][1][p.col]
                added += 1
        print(f"[kit] {self.id}: {added} ends closed")

    def _line(self):
        """Gives an inside to whatever is open and can be looked into: a cup, the back of a cushion, the underside of a
        shelf. A face is not drawn from behind, so without one there is a hole in the thing."""
        points, polygons, own = [], [], []
        for p in self.parts:
            if p.rig.get("sky"):
                continue
            to = Matrix.Translation(p.at) @ rotation(p.rot)
            p.bm.normal_update()
            faces = []
            for f in p.bm.faces:
                spec = self._spec(p.slots[f.material_index])
                if spec.get("shader") not in (None, "Surface") or spec.get("alpha") or spec.get("cutout"):
                    continue
                at = [to @ v.co for v in f.verts]
                polygons.append(range(len(points), len(points) + len(at)))
                points.extend(at)
                if not spec.get("twosided") and not spec.get("covers"):
                    faces.append((f, at))
            own.append((p, faces, to.to_3x3()))
        if not polygons:
            return
        tree = BVHTree.FromPolygons(points, [tuple(q) for q in polygons])
        rays = [(math.sqrt(1 - h * h), h, k * 2.39996) for k in range(20) for h in (.98 - .76 * k / 19,)]
        # Where a head could be, so as to leave alone the far side of the walls.
        centre, size = self.rig["air"].get("bounds", [(0, 2, 5), (10, 4, 10)])
        eyes = []
        for i, k, y in itertools.product(range(6), range(6), (.5, 1.6, 2.6)):
            q = Vector((centre[0] + size[0] * ((i + .5) / 6 - .5), y, centre[2] + size[2] * ((k + .5) / 6 - .5)))
            floor, up, _, _ = tree.ray_cast(q, Vector((0, -1, 0)), 3.2)
            if floor is not None and up.y > .2:
                eyes.append(q)
        eyes = eyes[::max(1, len(eyes) // 40)]

        def reached(q):
            """Whether that place in the air is somewhere that people see. A room whose floor is elsewhere cannot say."""
            for e in eyes:
                way = e - q
                if tree.ray_cast(q, way.normalized(), way.length)[0] is None:
                    return True
            return len(eyes) < 4
        added = 0
        need = 4 if self.tidy else 2
        for p, faces, turn in own:
            seen = []
            for i in _open_faces([at for _, at in faces]):
                f, at = faces[i]
                n = -(turn @ f.normal)
                if n.length < .5:
                    continue
                mid = sum(at, Vector()) / len(at)
                side = n.orthogonal().normalized()
                up = n.cross(side)
                for q in (mid, *(mid.lerp(c, .8) for c in at)):
                    q = q + n * .0006
                    out = 0
                    for wide, h, a in rays:
                        d = side * (wide * math.cos(a)) + up * (wide * math.sin(a)) + n * h
                        hit, m, _, far = tree.ray_cast(q, d, 6)
                        # Air, as far as an eye would have to be; and not the inside of something solid.
                        if hit is None or far > .07 and m.dot(d) < 0:
                            out += reached(q + d * min(1.5, (far or 9) * .8))
                            if out > need:
                                break
                    if out > need:
                        seen.append(f)
                        break
            seen = _worth(seen, .002 if self.tidy else .0004)
            twin, behind = {}, {}
            for f in seen:
                for v in f.verts:
                    behind[v] = behind.get(v, Vector()) - f.normal
            for f in seen:
                for v in f.verts:
                    if v not in twin:
                        # A hair behind: a ray that meets two faces in one place may take the wrong one, and lose light.
                        twin[v] = p.bm.verts.new(v.co + behind[v].normalized() * .0004)
                        twin[v][p.given] = -v[p.given]
                try:
                    g = p.bm.faces.new([twin[v] for v in reversed(f.verts)])
                except ValueError:
                    continue
                for e in f.edges:
                    if e[p.soft]:
                        p.bm.edges.get([twin[v] for v in e.verts])[p.soft] = 1
                g.material_index, g.smooth, g[p.flat] = f.material_index, f.smooth, f[p.flat]
                for new, l in zip(g.loops, reversed(f.loops)):
                    new[p.uv].uv = l[p.uv].uv
                    if p.col is not None:
                        new[p.col] = l[p.col]
            added += len(seen)
        print(f"[kit] {self.id}: {added} faces given an inside")

    def save(self):
        folder = REPO / "Assets/Udurgh/Rooms" / self.id / "Generated"
        folder.mkdir(parents=True, exist_ok=True)
        blend = {}
        triangles = 0
        self._plug()
        self._line()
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
            word = p.rig.get("touch")
            if word and not ("size" in word or "radius" in word):
                wide = sorted((max(v.co[i] for v in ob.data.vertices) - min(v.co[i] for v in ob.data.vertices) for i in range(3)), reverse=True)
                if wide[0] > 6 or wide[1] > 2.6:
                    print(f"[kit] {self.id}: touch on {p.name} is a box of " + " x ".join(f"{w:.1f}" for w in wide) + " m, and answers to the air in it; give it a size, or a spot")
        self.rig["triangles"] = triangles
        used = {m for n in self.rig["nodes"] for m in n["mats"]}
        self.rig["materials"] = {k: v for k, v in sorted(self.rig["materials"].items()) if k in used}
        _steady()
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


def _open_faces(faces):
    """The numbers of the faces in pieces that do not close, or are inside out. faces: corners, as points."""
    names, group = {}, []
    corners = []
    for f in faces:
        row = []
        for p in f:
            key = (round(p.x, 4), round(p.y, 4), round(p.z, 4))
            if key not in names:
                names[key] = len(group)
                group.append(len(group))
            row.append(names[key])
        corners.append(row)

    def top(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i
    for row in corners:
        for i in row[1:]:
            group[top(i)] = top(row[0])
    ways, volume = {}, {}
    for f, row in zip(faces, corners):
        for a, b in zip(row, row[1:] + row[:1]):
            if a != b:
                ways[(a, b)] = ways.get((a, b), 0) + 1
        g = top(row[0])
        for i in range(1, len(f) - 1):
            volume[g] = volume.get(g, 0) + f[0].dot(f[i].cross(f[i + 1]))
    leaky = {top(a) for (a, b), n in ways.items() if ways.get((b, a), 0) != n}
    return [i for i, row in enumerate(corners) if top(row[0]) in leaky or volume.get(top(row[0]), 0) < 0]


def _worth(faces, least=.0004):
    """Those of the faces that make up, with the ones they touch, a hole big enough to notice."""
    left, out = set(faces), []
    for f in faces:
        if f not in left:
            continue
        left.discard(f)
        piece = [f]
        for g in piece:
            for v in g.verts:
                for h in v.link_faces:
                    if h in left:
                        left.discard(h)
                        piece.append(h)
        if sum(g.calc_area() for g in piece) > least:
            out += piece
    return out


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
        # Edges that are round however few sides there are, and faces that are flat with a rounded edge between them.
        self.soft = self.bm.edges.layers.int.new("soft")
        self.flat = self.bm.faces.layers.int.new("flat")
        # Which way to say a point faces, where the shape itself is too coarse to tell.
        self.given = self.bm.verts.layers.float_vector.new("given")
        self.col = None
        self.parent = rig.pop("parent", None)
        # The room's shortest facet, but a third of that for what people pick up and hold to their eyes.
        self.finest = rig.pop("finest", room.finest / (3 if any(k in rig for k in ("grab", "edible")) or re.search(r"_(dry|gone|bit|heel|empty)(_\d+)?$", name) else 1))
        self.smooth_angle = rig.pop("smooth_angle", 38)
        # turned=True leaves the shape as it was built and has the engine turn the object, for things
        # that go on to move about their own axes. Everything else has its turn built in.
        self.turned = rig.get("turned", False)

    def _slot(self, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def _take(self, source, mat, xf, uv="box", smooth=True, colour=None, sway=None, spin_uv=0, uv_all=None, soft_to=0, normal=None):
        """Moves the faces of a bmesh into this part. soft_to: it is a soft thing, and a fold of fewer degrees than this
        is no edge. normal(point): which way the shape faces there, from something finer than the faces it is made of."""
        faces_to = None
        if normal:
            turn = xf.to_3x3().inverted().transposed()
            faces_to = {v: (turn @ Vector(normal(v.co))).normalized() for v in source.verts}
        source.transform(xf)
        if xf.to_3x3().determinant() < 0:
            bmesh.ops.reverse_faces(source, faces=source.faces[:])
        source.normal_update()
        slot = self._slot(mat)
        tu, tv = self.room.tiles(mat)
        soft, flat = source.edges.layers.int.get("soft"), source.faces.layers.int.get("flat")
        if (colour is not None or sway is not None) and self.col is None:
            self.col = self.bm.loops.layers.float_color.new("Col")
            for f in self.bm.faces:
                for l in f.loops:
                    l[self.col] = (1, 1, 1, 0)
        old_uv = source.loops.layers.uv.active
        tint = rgb(colour) if colour is not None and not callable(colour) else (1, 1, 1)
        verts = {v: self.bm.verts.new(v.co) for v in source.verts}
        for v, n in (faces_to or {}).items():
            verts[v][self.given] = n
        for f in source.faces:
            try:
                g = self.bm.faces.new([verts[v] for v in f.verts])
            except ValueError:
                continue
            g.material_index = slot
            g.smooth = smooth
            if flat and smooth:
                g[self.flat] = f[flat]
            n = f.normal
            a = (abs(n.x), abs(n.y), abs(n.z))
            for l, m in zip(f.loops, g.loops):
                if callable(uv_all):
                    p = uv_all(l.vert.co)
                    m[self.uv].uv = (p[0] / tu, p[1] / tv)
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
                    m[self.uv].uv = (p[0] / tu, p[1] / tv)
                else:
                    m[self.uv].uv = l[old_uv].uv
                if self.col is not None:
                    c3 = rgb(colour(l.vert.co)) if callable(colour) else tint
                    s = sway(l.vert.co) if callable(sway) else (sway or 0)
                    m[self.col] = (*c3, s)
        if (soft or soft_to) and smooth:
            for e in source.edges:
                if soft and e[soft] or soft_to and len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(soft_to):
                    g = self.bm.edges.get([verts[v] for v in e.verts])
                    if g:
                        g[self.soft] = 1
        source.free()
        return self

    def _planar(self, b, mat, at, kw, sticks=False):
        """Lays the material on a shape as it is before it is turned, so that turning does not squash the picture.
        sticks: the grain follows anything long and narrow. A caller who said how to lay it is left to it."""
        if any(k in kw for k in ("uv", "uv_all", "spin_uv")):
            return
        kw["uv"] = "keep"
        b.normal_update()
        uv = b.loops.layers.uv.verify()
        tu, tv = self.room.tiles(mat)
        grain = self.room.grain(mat) if sticks else None
        long = [max(v.co[k] for v in b.verts) - min(v.co[k] for v in b.verts) for k in range(3)]
        for f in b.faces:
            a = [abs(c) for c in f.normal]
            i, j = (0, 2) if a[1] >= a[0] and a[1] >= a[2] else (2, 1) if a[0] >= a[2] else (0, 1)
            if grain:
                along, across = (long[i], long[j]) if grain == "u" else (long[j], long[i])
                if along < .5 and across > 2 * along:
                    i, j = j, i
            for l in f.loops:
                l[uv].uv = ((l.vert.co[i] + at[i]) / tu, (l.vert.co[j] + at[j]) / tv)

    @staticmethod
    def _round_edges(b, width, segments=1):
        """Bevels every edge, and has the light run round it as if it were round."""
        flat = b.faces.layers.int.verify()
        for f in b.faces:
            f[flat] = 1
        made = bmesh.ops.bevel(b, geom=b.edges[:], offset=width, segments=segments, profile=.6, affect="EDGES", clamp_overlap=True)
        for f in made["faces"]:
            f[flat] = 2

    # -- shapes -----------------------------------------------------------------------------------

    def box(self, size, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=0.01, segments=1, taper=1.0, lean=(0, 0), **kw):
        """taper: how wide the top is against the bottom. lean: how far the top slides, x and z."""
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts:
            up = v.co.y + 0.5
            k = max(.002, 1 + (taper - 1) * up)
            v.co = Vector((v.co.x * size[0] * k + lean[0] * up, v.co.y * size[1], v.co.z * size[2] * k + lean[1] * up))
        if bevel:
            self._round_edges(b, min(bevel, min(size) * 0.45), segments)
        self._planar(b, mat, at, kw, sticks=True)
        return self._take(b, mat, place(at, rot), **kw)

    def cyl(self, r, h, at=(0, 0, 0), mat="ivory", r2=None, seg=None, rot=(0, 0, 0), bevel=0.0, caps=True, **kw):
        """Stands on its base."""
        r2 = r if r2 is None else r2
        profile = [(r, 0), (r2, h)]
        if bevel:
            b = min(bevel, h * 0.45, max(r, r2) * 0.9)
            profile = [(max(0, r - b), 0), (r, b), (r2, h - b), (max(0, r2 - b), h)]
            kw.setdefault("_rims", (0, 2))
        return self.lathe(profile, at, mat, seg, rot, caps, **kw)

    def lathe(self, profile, at=(0, 0, 0), mat="ivory", seg=None, rot=(0, 0, 0), caps=True, scale=1, wobble=0, lean=(0, 0), facets=False, _rims=None, **kw):
        """Turns a profile of (radius, height), bottom to top, about the upright axis. lean: how far the top slides,
        x and z, with every ring still level: a splayed leg stands flat on its floor. facets: a many-sided thing
        that ought to look it; otherwise anything of seven sides or more is shaded round."""
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        widest = max(p[0] for p in profile)
        size = scale if isinstance(scale, (int, float)) else max(scale)
        seg = seg or sides(widest * size)
        if self.finest and seg > 10:
            seg = min(seg, max(10, round(2 * math.pi * widest * size / self.finest)))
            if widest * size > .12:
                seg = max(seg, 22 if widest * size < .5 else 32)  # nobody counts the corners of a thing they are about to sit on
        low, tall = profile[0][1], (profile[-1][1] - profile[0][1]) or 1
        slide = lambda y: ((y - low) / tall * lean[0], (y - low) / tall * lean[1])
        rings = []
        for k, (r, y) in enumerate(profile):
            sx, sz = slide(y)
            if r < 1e-4:
                rings.append([b.verts.new((sx, y, sz))])
                continue
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                rr = r * (1 + wobble * noise.noise(Vector((math.cos(a) * 1.7, y * 3 + k, math.sin(a) * 1.7))))
                ring.append(b.verts.new((rr * math.cos(a) + sx, y, rr * math.sin(a) + sz)))
            rings.append(ring)
        tiled = "tile" in self.room._spec(mat)
        tu, tv = self.room.tiles(mat)
        upright = self.room.grain(mat) == "u"  # the wood has to be turned to run up the thing
        around = 2 * math.pi * widest * size / ((tv if upright else tu) if tiled else 1)
        around = round(around) if around > .75 else around if tiled else 1  # whole repeats, or the join would show
        flat = b.faces.layers.int.verify() if _rims is not None else None
        run = 0
        for k in range(len(rings) - 1):
            lo, hi = rings[k], rings[k + 1]
            step = math.dist(profile[k], profile[k + 1])
            level = tiled and abs(profile[k][1] - profile[k + 1][1]) < .35 * abs(profile[k][0] - profile[k + 1][0])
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
                if flat:
                    f[flat] = 2 if k in _rims else 1
                for l, (u, v) in zip(f.loops, us):
                    if level:
                        l[uv].uv = (l.vert.co.x * size / tu, l.vert.co.z * size / tv)
                    elif upright:
                        l[uv].uv = (v * size / tu, u / seg * around)
                    else:
                        l[uv].uv = (u / seg * around, v * size / tv if tiled else v)
            run += step
        gap = math.dist(profile[0], profile[-1])
        if not caps and self.room.tidy and len(rings) > 2 and min(len(rings[0]), len(rings[-1])) > 2 and gap > 1e-4 and (gap < .03 or gap < .6 * run):
            # A band round something: closed behind, where it can be. What nobody sees of that is left out again.
            for i in range(seg):
                j = (i + 1) % seg
                f = b.faces.new([rings[-1][i], rings[0][i], rings[0][j], rings[-1][j]])
                if flat:
                    f[flat] = 1
                for l, (u, v) in zip(f.loops, ((i, 0), (i, gap), (i + 1, gap), (i + 1, 0))):
                    l[uv].uv = (v * size / tu, u / seg * around) if upright else (u / seg * around, v * size / tv if tiled else v)
        if caps:
            for ring, flip in ((rings[0], False), (rings[-1], True)):
                if len(ring) > 2:
                    f = b.faces.new(ring if not flip else ring[::-1])
                    if flat:
                        f[flat] = 1
                    for l in f.loops:
                        l[uv].uv = (l.vert.co.x * size / tu, l.vert.co.z * size / tv)
        if seg >= 7 and not facets:
            soft = b.edges.layers.int.verify()
            for lo, hi in zip(rings, rings[1:]):
                for i in range(seg):
                    e = b.edges.get((lo[i % len(lo)], hi[i % len(hi)]))
                    if e:
                        e[soft] = 1
        kw.setdefault("uv", "keep")
        return self._take(b, mat, place(at, rot, scale), **kw)

    def ball(self, r, at=(0, 0, 0), mat="ivory", scale=(1, 1, 1), seg=None, rot=(0, 0, 0), rough=0, **kw):
        b = bmesh.new()
        big = r * (scale if isinstance(scale, (int, float)) else max(scale))
        seg = seg or max(12 if big < .03 else 14, 2 * round(sides(big) * .35))
        if self.finest and seg > 8:
            seg = min(seg, max(8, 2 * round(math.pi * big / self.finest)))
        if seg < 8:
            bmesh.ops.create_icosphere(b, subdivisions=max(1, seg // 3), radius=r)
            soft = b.edges.layers.int.new("soft")
            for e in b.edges:
                e[soft] = 1
        else:
            bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(4, seg // 2), radius=r)
            b.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        if rough:
            for v in b.verts:
                v.co *= 1 + rough * noise.noise(v.co / r * 1.3 + Vector(at))
        return self._take(b, mat, place(at, rot, scale), **kw)

    def rock(self, r, at=(0, 0, 0), mat="ivory", scale=(1, 0.7, 1), rough=0.5, detail=3, rot=None, **kw):
        b = bmesh.new()
        bmesh.ops.create_icosphere(b, subdivisions=detail, radius=r)
        off = Vector((self.room.random.uniform(0, 99), self.room.random.uniform(0, 99), 0))
        for v in b.verts:
            n = v.co.normalized()
            v.co *= 1 + rough * (noise.noise(n * 1.2 + off) + 0.4 * noise.noise(n * 3 + off))
        rot = rot or (0, self.room.random.uniform(0, 360), 0)
        kw.setdefault("smooth", True)
        return self._take(b, mat, place(at, rot, scale), **kw)

    def tube(self, points, r, mat="ivory", seg=None, caps=True, ends="flat", _smooth=False, **kw):
        """A round bar along points, mitred where it bends. r is a number, or one for each point. If it ends where it
        began it is joined into a ring. ends="round" puts a half ball on each end."""
        pts = [Vector(p) for p in points]
        radii = [r] * len(pts) if isinstance(r, (int, float)) else list(r)
        for i in range(len(pts) - 1, 0, -1):  # a point said twice has no direction
            if (pts[i] - pts[i - 1]).length < 1e-6:
                del pts[i], radii[i]
        if len(pts) < 2:
            return self
        ring = len(pts) > 3 and (pts[0] - pts[-1]).length < 1e-5
        if ends == "round" and not ring:
            for first in (True, False):
                p, q, rr = (pts[0], pts[1], radii[0]) if first else (pts[-1], pts[-2], radii[-1])
                out = (p - q).normalized()
                cap = [(p + out * rr * math.sin(math.radians(a)), rr * math.cos(math.radians(a))) for a in (32, 62, 84)]
                if first:
                    pts, radii = [c[0] for c in cap[::-1]] + pts, [c[1] for c in cap[::-1]] + radii
                else:
                    pts, radii = pts + [c[0] for c in cap], radii + [c[1] for c in cap]
        seg = seg or max(6, sides(max(radii)) - 2)
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        rings, runs = [], [0]
        up = Vector((0.123, 1, 0.077)).normalized()
        ways = [(q - p).normalized() for p, q in zip(pts, pts[1:])]
        if abs(up.dot(ways[0])) > .9999:
            up = Vector((1, 0, 0))
        frames, up = [], (up - ways[0] * up.dot(ways[0])).normalized()
        for i in range(len(pts)):
            before = ways[i - 1] if i else ways[-1] if ring else ways[0]
            after = ways[i] if i < len(ways) else ways[0] if ring else ways[-1]
            d = before + after
            d = d.normalized() if d.length > 1e-3 else after
            # Turned into every corner and out of it, and not laid flat into it: that would twist what is printed along the bar.
            up = ((before if i else after).rotation_difference(d) @ up).normalized()
            side = up.cross(d)
            hinge = before.cross(after)
            frames.append((d, side, up, hinge.normalized().cross(d) if hinge.length > 1e-3 else None, 1 / max(.5, d.dot(after))))
            up = d.rotation_difference(after) @ up
            if i:
                runs.append(runs[-1] + (pts[i] - pts[i - 1]).length)
        twist = 0
        if ring:  # carried round a loop, the frame need not come back as it left: share out the difference
            d, side, up0 = frames[0][:3]
            twist = math.atan2(frames[-1][1].dot(up0), frames[-1][1].dot(side))
        for i, (d, side, up, bend, stretch) in enumerate(frames):
            if ring and i == len(frames) - 1:
                rings.append(rings[0])
                continue
            turn, made = -twist * i / (len(frames) - 1), []
            for k in range(seg):
                a = 2 * math.pi * k / seg + turn
                o = (side * math.cos(a) + up * math.sin(a)) * radii[i]
                if bend is not None:
                    o += bend * o.dot(bend) * (stretch - 1)
                made.append(b.verts.new(pts[i] + o))
            rings.append(made)
        tiled = "tile" in self.room._spec(mat)
        tu, tv = self.room.tiles(mat)
        upright = self.room.grain(mat) == "u"
        around = 2 * math.pi * max(radii) / (tv if upright else tu)
        around = round(around) if around > .75 else around if tiled else 1
        soft = b.edges.layers.int.new("soft")
        for i in range(len(rings) - 1):
            for k in range(seg):
                j = (k + 1) % seg
                f = b.faces.new([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]])
                for l, (u, v) in zip(f.loops, [(k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1)]):
                    l[uv].uv = (runs[v] / tu, u / seg * around) if upright else (u / seg * around, runs[v] / tv)
        for i in range(len(rings) - 1):
            for k in range(seg):
                if seg >= 5 or _smooth:
                    b.edges.get((rings[i][k], rings[i + 1][k]))[soft] = 1
                if (_smooth or ends == "round") and i:
                    b.edges.get((rings[i][k], rings[i][(k + 1) % seg]))[soft] = 1
        if caps and not ring:
            for made, (d, side, up, *_) in ((rings[0][::-1], frames[0]), (rings[-1], frames[-1])):
                f = b.faces.new(made)
                for l in f.loops:
                    l[uv].uv = (l.vert.co.dot(side) / tu, l.vert.co.dot(up) / tv)
        kw.setdefault("uv", "keep")
        return self._take(b, mat, Matrix(), **kw)

    def curve(self, points, r, mat="ivory", seg=None, steps=6, **kw):
        """tube, but through the points in a smooth line."""
        out, rr = through(points, r, steps)
        return self.tube(out, rr, mat, seg, _smooth=True, **kw)

    def sweep(self, profile, points, mat="ivory", up=(0, 1, 0), closed=False, caps=True, at=(0, 0, 0), rot=(0, 0, 0), smooth_path=False, **kw):
        """A moulding: a profile of (out, up) carried along points, mitred at the corners. out is to the left of the
        way it goes, seen from the tip of up: into the room, along a plan that goes round as shell's does. Give the
        profile anticlockwise as (out, up). It is closed by itself. smooth_path: the path is a curve, so shade it as one."""
        pts, up = [Vector(p) for p in points], Vector(up).normalized()
        n = len(pts)
        ways = [(pts[(i + 1) % n] - pts[i]).normalized() for i in range(n if closed else n - 1)]
        b = bmesh.new()
        uv = b.loops.layers.uv.new("UVMap")
        rings, runs = [], [0]
        for i, p in enumerate(pts):
            before = ways[i - 1] if i or closed else ways[0]
            after = ways[i] if i < len(ways) else ways[-1]
            a, c = before.cross(up).normalized(), after.cross(up).normalized()
            out = (a + c) / max(.3, 1 + a.dot(c))
            rings.append([b.verts.new(p + out * o + up * y) for o, y in profile])
            if i:
                runs.append(runs[-1] + (p - pts[i - 1]).length)
        if closed:
            rings.append(rings[0])
            runs.append(runs[-1] + (pts[0] - pts[-1]).length)
        across = [0]
        for p, q in zip(profile, [*profile[1:], profile[0]]):
            across.append(across[-1] + math.dist(p, q))
        tu, tv = self.room.tiles(mat)
        grain = self.room.grain(mat)
        m = len(profile)
        soft = b.edges.layers.int.new("soft")
        for i in range(len(rings) - 1):
            for k in range(m):
                j = (k + 1) % m
                f = b.faces.new([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]])
                for l, (u, v) in zip(f.loops, [(k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1)]):
                    l[uv].uv = (across[u] / tu, runs[v] / tv) if grain == "v" else (runs[v] / tu, across[u] / tv)
        if smooth_path:
            for made in rings[1:-1]:
                for k in range(m):
                    b.edges.get((made[k], made[(k + 1) % m]))[soft] = 1
        if caps and not closed:
            for made in (rings[0][::-1], rings[-1]):
                f = b.faces.new(made)
                for l, (o, y) in zip(f.loops, profile[::-1] if made is not rings[-1] else profile):
                    l[uv].uv = (o / tu, y / tv)
        if b.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        kw.setdefault("uv", "keep")
        return self._take(b, mat, place(at, rot), **kw)

    def prism(self, outline, h, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=0.0, **kw):
        """An outline of (x, z), pushed up by h."""
        return self._pushed([(x, 0, z) for x, z in outline], (0, h, 0), at, mat, rot, bevel, **kw)

    def plate(self, outline, depth, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), bevel=0.0, offset=0.0, **kw):
        """An outline of (x, y) standing up, pushed towards +z by depth, starting at offset."""
        return self._pushed([(x, y, offset) for x, y in outline], (0, 0, depth), at, mat, rot, bevel, **kw)

    def _pushed(self, outline, by, at, mat, rot, bevel, **kw):
        b = bmesh.new()
        lo = [b.verts.new(p) for p in outline]
        hi = [b.verts.new(Vector(p) + Vector(by)) for p in outline]
        n = len(lo)
        b.faces.new(lo)
        b.faces.new(hi[::-1])
        for i in range(n):
            j = (i + 1) % n
            b.faces.new([lo[i], hi[i], hi[j], lo[j]])
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        if b.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        if bevel:
            self._round_edges(b, min(bevel, Vector(by).length * .45))
        self._planar(b, mat, at, kw)
        return self._take(b, mat, place(at, rot), **kw)

    def mesh(self, points, faces, mat="ivory", at=(0, 0, 0), rot=(0, 0, 0), closed=True, _round=False, **kw):
        """Any shape at all: points, and faces as lists of their numbers. closed: it has an inside, so which way each
        face looks is worked out; otherwise a face looks towards you when its points go anticlockwise as the kit's
        sheet does (x, then z, looks down)."""
        b = bmesh.new()
        vs = [b.verts.new(p) for p in points]
        for f in faces:
            b.faces.new([vs[i] for i in f])
        if closed:
            bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
            if b.calc_volume(signed=True) < 0:
                bmesh.ops.reverse_faces(b, faces=b.faces[:])
        if _round:
            mark = b.edges.layers.int.new("soft")
            for e in b.edges:
                e[mark] = 1
        self._planar(b, mat, at, kw)
        return self._take(b, mat, place(at, rot), **kw)

    def loft(self, rings, mat="ivory", at=(0, 0, 0), rot=(0, 0, 0), soft=True, **kw):
        """A skin drawn over rings, each a list of as many points as the last (or a single point, where it closes).
        The first and last are filled in. It comes out the right way round by itself. soft: no creases."""
        b = bmesh.new()
        made = [[b.verts.new(p) for p in ring] for ring in rings]
        n = max(len(ring) for ring in made)
        mark = b.edges.layers.int.new("soft")
        for lo, hi in zip(made, made[1:]):
            for i in range(n):
                j = (i + 1) % n
                f = [lo[0], hi[i], hi[j]] if len(lo) == 1 else [lo[i], hi[0], lo[j]] if len(hi) == 1 else [lo[i], hi[i], hi[j], lo[j]]
                b.faces.new(f)
        for ring, turn in ((made[0], 1), (made[-1], -1)):
            if len(ring) > 1:
                b.faces.new(ring[::turn])
        if soft:
            for e in b.edges:
                e[mark] = 1
        if b.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        self._planar(b, mat, at, kw)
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
            if b.calc_volume(signed=True) < 0:
                bmesh.ops.reverse_faces(b, faces=b.faces[:])
        elif both:
            b.normal_update()
            back = {v: v.co - v.normal * .0004 for v in b.verts}  # a hair apart, as in Room._line
            dup = bmesh.ops.duplicate(b, geom=b.verts[:] + b.edges[:] + b.faces[:])
            for v, w in dup["vert_map"].items():
                if v in back:
                    w.co = back[v]
            bmesh.ops.reverse_faces(b, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])
        kw.setdefault("soft_to", 70)
        return self._take(b, mat, Matrix(), uv="keep" if uv_scale else "box", **kw)

    def text(self, string, size, at=(0, 0, 0), mat="ivory", rot=(0, 0, 0), depth=0.01, font=None, align="CENTER", **kw):
        """Letters read from their +z side."""
        cu = bpy.data.curves.new("text", "FONT")
        cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = string, size, depth / 2, align, "CENTER"
        cu.resolution_u = 5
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

    def _light_round(self, bm):
        """Normals for shapes with rounded edges: a flat face stays flat to the light right up to its edge, and the
        narrow one between two of them turns from the one to the other, as if there were many more."""
        flat, given = self.flat, self.given
        turn = (AXES if self.turned else AXES @ rotation(self.rot)).to_3x3()
        bm.verts.index_update()
        told = {v.index: tuple(turn @ v[given]) for v in bm.verts if v[given].length > .5}
        if not told and not any(f[flat] for f in bm.faces):
            return None
        areas = {}
        area = lambda f: areas.get(f.index) or areas.setdefault(f.index, f.calc_area())
        bm.faces.index_update()
        out, none = [], (0, 0, 0)
        for f in bm.faces:
            kind = f[flat]
            for l in f.loops:
                if not kind:
                    out.append(told.get(l.vert.index, none))
                    continue
                n = Vector()
                for g in l.vert.link_faces:
                    if g[flat] == 1 and g.normal.dot(f.normal) > (.64 if kind == 1 else .2):
                        n += g.normal * area(g)
                if n.length < 1e-12:
                    for g in l.vert.link_faces:
                        n += g.normal * area(g)
                out.append(tuple(n.normalized()) if n.length > 1e-12 else none)
        return out

    def _unseen(self, bm):
        """The faces that nobody could see from anywhere, for being against or inside something else of this part."""
        def clear(f):
            spec = self.room._spec(self.slots[f.material_index])
            return any(spec.get(k) for k in ("alpha", "cutout", "twosided", "sway")) or spec.get("shader") not in (None, "Surface")
        see_through = [clear(f) for f in bm.faces]
        solid = [f for f, c in zip(bm.faces, see_through) if not c]
        if len(solid) < 2:
            return []
        index = {v: i for i, v in enumerate(bm.verts)}
        tree = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[index[v] for v in f.verts] for f in solid])
        # Up to 78 degrees off the normal, evenly over the half ball.
        rays = [(math.sqrt(1 - h * h), h, k * 2.39996) for k in range(18) for h in (.97 - .77 * k / 17,)]
        gone = []
        for f in solid:
            a, b, c = (v.co for v in f.verts)
            n = f.normal
            if n.length < .5:
                continue
            side = n.orthogonal().normalized()
            up = n.cross(side)
            steps = max(2, min(9, math.ceil(max((b - a).length, (c - b).length, (a - c).length) / .04)))
            spots = [a + (b - a) * ((i + .34) / (steps + .02)) + (c - a) * ((j + .34) / (steps + .02)) for i in range(steps) for j in range(steps - i)]
            # And all along its edges, or a long one would lose the border that shows.
            mid = (a + b + c) / 3
            for p, q in ((a, b), (b, c), (c, a)):
                spots.append(p + (mid - p) * min(.2, .0015 / max(1e-6, (mid - p).length)))
                many = max(3, min(40, math.ceil((q - p).length / .03)))
                for i in range(many):
                    e = p + (q - p) * ((i + .5) / many)
                    spots.append(e + (mid - e) * min(.2, .004 / max(1e-6, (mid - e).length)))
            hidden = True
            for q in spots:
                q = q + n * .0004
                for out, h, turn in rays:
                    d = side * (out * math.cos(turn)) + up * (out * math.sin(turn)) + n * h
                    hit, m, _, far = tree.ray_cast(q, d, 3)
                    if hit is None or (far > .03 and m.dot(d) < 0):     # got away, or saw the front of something far off
                        hidden = False
                        break
                if not hidden:
                    break
            if hidden:
                gone.append(f)
        return gone

    def _object(self, blend):
        if not self.bm.faces:
            return None
        bm = self.bm
        bm.normal_update()  # an outline with a bay in it is cut up wrongly by a face that does not know which way it looks
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        # Cut the rest here too. A bent one can be cut two ways, and an engine that picks the other makes another shape.
        for e in bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) == 4], quad_method="SHORT_EDGE")["edges"]:
            e[self.soft] = 1
        if self.room.tidy:
            bm.normal_update()
            bmesh.ops.delete(bm, geom=self._unseen(bm), context="FACES")
        bm.transform(AXES if self.turned else AXES @ rotation(self.rot))
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.normal_update()
        # What makes balls and cuts faces up leaves them in another order every time: see _steady.
        bm.verts.index_update()
        bm.faces.sort(key=lambda f: _place(sorted(v.index for v in f.verts), len(bm.verts)))
        normals = self._light_round(bm)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for m in self.slots:
            if m not in blend:
                blend[m] = bpy.data.materials.new(m)
            me.materials.append(blend[m])
        me.set_sharp_from_angle(angle=math.radians(self.smooth_angle))
        soft, sharp = me.attributes.get("soft"), me.attributes.get("sharp_edge")
        if soft and sharp:
            for a, c in zip(soft.data, sharp.data):
                if a.value:
                    c.value = False
        for name in ("soft", "flat", "given"):
            if me.attributes.get(name):
                me.attributes.remove(me.attributes[name])
        if normals:
            me.normals_split_custom_set(normals)
        ob = bpy.data.objects.new(self.name, me)
        ob.location = AXES @ Vector(self.at)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def _place(corners, count):
    n = 0.0
    for c in corners:
        n = n * count + c
    return n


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
