"""Seven vegetables from KIRI Engine's scans (CC0), cut down to a few hundred triangles each, on one sheet of pictures.

    blender -b --factory-startup -P Art/rooms/Burrow/models.py

Writes veg.json beside this and burrow_veg_x.jpg into the room. bring.py says what it does with the rest."""
import json
import math
import os
import pathlib
import tempfile
import urllib.parse
import urllib.request

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parents[2] / "Assets/Udurgh/Rooms/Burrow/Textures/burrow_veg_x.jpg"
LIBRARY = os.environ.get("UDURGH_CC0", "http://cc0.cor.home")
# name: scan, length in metres, triangles, and its square on the sheet: x, y, side, in quarters
VEG = {"carrot": ("A134_Carrot", .20, 380, (0, 0, 2)), "carrot_b": ("A31_Carrot", .18, 270, (2, 0, 2)), "cabbage": ("A15_Cabbage", .19, 520, (0, 2, 2)),
       "onion": ("A77_Onion", .085, 320, (2, 2, 1)), "potato": ("A110_Potato", .095, 130, (3, 2, 1)), "turnip": ("A33_Turnip", .095, 300, (2, 3, 1)), "garlic": ("A80_Garlic", .062, 150, (3, 3, 1))}
get = lambda p: urllib.request.urlopen(f"{LIBRARY}/{urllib.parse.quote(p)}", timeout=120).read()
tmp = pathlib.Path(tempfile.mkdtemp())
data = json.loads(get("index/by-pack/kiri-fruit-and-veg.json"))
items = {i["id"].split("/")[-1]: i for i in (data if isinstance(data, list) else data["items"])}
sheet = bpy.data.images.new("sheet", 1024, 1024)
import numpy as np
page = np.zeros((1024, 1024, 4), "f4")
page[..., 3] = 1
told = {}
for name, (scan, long, tris, (cx, cy, side)) in VEG.items():
    rec = items[scan + "_low"]["formats"]["fbx"]
    (tmp / "a.fbx").write_bytes(get(rec["file"]))
    skin = next(d for d in rec["deps"] if "albedo" in d)
    (tmp / (name + ".jpg")).write_bytes(get(skin))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(tmp / "a.fbx"))
    ob = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.polygons))
    before = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if before > tris:
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio, m.use_collapse_triangulate = tris / before, True
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(ob.matrix_world)
    # Long axis along z, thick end at the back; about its middle.
    pts = [v.co.copy() for v in me.vertices]
    mid = sum(pts, Vector()) / len(pts)
    cov = np.cov(np.array([tuple(p - mid) for p in pts]).T)
    val, vec = np.linalg.eigh(cov)
    axes = [Vector(vec[:, i]) for i in (2, 1, 0)]
    z = axes[0]
    if name.startswith("carrot"):
        fat = lambda s: np.mean([(q - mid - z * (q - mid).dot(z)).length for q in pts if (q - mid).dot(z) * s > 0])
        if (fat(1) > fat(-1)) != (name == "carrot"):  # that one still has its stalks, and they are thin
            z = -z
    x = axes[1]
    y = z.cross(x)
    turn = Matrix((x, y, z))
    pts = [turn @ (p - mid) for p in pts]
    lo, hi = min(p.z for p in pts), max(p.z for p in pts)
    k = long / (hi - lo)
    pts = [p * k for p in pts]
    uv = me.uv_layers.active.data
    s = side / 4
    pad = .004
    in_ = lambda c: pad + max(0, min(1, c)) * (1 - 2 * pad)
    at = lambda u, v: (round(cx / 4 + in_(u) * s, 4), round(1 - cy / 4 - s + in_(v) * s, 4))

    def corners(p):
        """A face keeps its corners together: if it is over the edge of the picture, all of it is brought back."""
        q = [uv[l].uv for l in p.loop_indices]
        du, dv = (math.floor(sum(c[k] for c in q) / len(q)) for k in (0, 1))
        return [at(c[0] - du, c[1] - dv) for c in q]
    told[name] = dict(co=[[round(c, 5) for c in p] for p in pts], faces=[list(p.vertices) for p in me.polygons], uv=[corners(p) for p in me.polygons])
    im = bpy.data.images.load(str(tmp / (name + ".jpg")))
    px = 256 * side
    im.scale(px, px)
    a = np.array(im.pixels[:], "f4").reshape(px, px, 4)
    # The black between the islands is painted over with what is next to it, or it creeps in from far away.
    for _ in range(40):
        bare = a[..., :3].max(-1) < .03
        if not bare.any():
            break
        total, count = np.zeros_like(a), np.zeros(a.shape[:2], "f4")
        for way in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            total += np.roll(np.where(bare[..., None], 0, a), way, (0, 1))
            count += np.roll(~bare, way, (0, 1))
        near = bare & (count > 0)
        a[near] = total[near] / count[near][:, None]
    page[1024 - 256 * cy - px:1024 - 256 * cy, 256 * cx:256 * cx + px] = a
    print("[veg]", name, before, "->", len(me.polygons), "det", round(turn.determinant(), 2))
bpy.ops.wm.read_factory_settings(use_empty=True)
sheet = bpy.data.images.new("sheet", 1024, 1024)
sheet.pixels = page.ravel().tolist()
sheet.filepath_raw, sheet.file_format = str(OUT), "JPEG"
sheet.save()
(HERE / "veg.json").write_text(json.dumps(told, separators=(",", ":")), encoding="utf-8")
