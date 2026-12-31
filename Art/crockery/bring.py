"""Brings Cor's crockery over from the CC0 mirror, made small enough for a room: a few pieces of sixty-four.

    blender -b --factory-startup --python-exit-code 1 -P Art/crockery/bring.py

Building a room does not need this, nor the mirror: what it wrote is in the repository, crockery.glb beside this file and
one sheet of pictures in Shared/Textures. Run it to bring more: add the piece to PIECES. Art/lib/crockery.py puts them in a room.

A piece comes with 30,000 triangles or so, laid out like something thrown on a wheel: across its picture is round the piece, and up the
picture is along its outline, from the middle of the inside over the rim to the middle of the foot. Taking triangles away one at a time
tears the painting wherever the picture ends. So each is made again as rings round it, as many as its outline needs and each with
as many corners as it needs, and every corner keeps the way the fine one faced there.
"""
import math
import pathlib
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "lib")]
from kit import SHARED, fetch  # noqa: E402
from unpack import unpack  # noqa: E402

SHEET, CELL, EDGE = "crockery_big_x", 512, 6    # its name, a place on it, and how far each picture runs on beyond its own edge
# number: its name at the mirror, triangles, corners round the rim, where on the sheet, and how many places wide
PIECES = {
    "01": ("cream-rice-bowl", 2200, 48, (0, 0), 1),
    "04": ("blue-and-white-bowl", 3400, 96, (0, 1), 2),
    "07": ("fluted-blue-vase", 5600, 96, (1, 0), 1),
    "15": ("blue-grey-bowl", 2400, 56, (2, 3), 2),
    "18": ("ochre-bowl", 1900, 48, (3, 0), 1),
    "19": ("dark-green-bowl", 1620, 40, (0, 2), 1),
    "34": ("white-and-green-mug", 2900, 48, (1, 2), 1),
    "45": ("green-beaker", 2200, 48, (2, 2), 1),
    "54": ("dark-teal-mug", 3100, 48, (3, 2), 1),
    "60": ("teal-vase", 1560, 40, (0, 3), 1),
    "62": ("red-and-white-bowl", 2400, 64, (2, 1), 2),
    "63": ("honey-mug", 3000, 48, (1, 3), 1),
}
CLOSE = .00025        # metres from the fine one that count as one unit of wrong
TURN = math.radians(24)     # and how far a surface may turn from ring to ring for the same,
SLID = .0005          # and how far the picture may slide along it


class Strip:
    """A part of a piece that is one sheet of its picture: where any place in the picture is, and which way it faces."""

    def __init__(self, co, uv, way, faces):
        self.co, self.uv, self.way, self.faces = co, uv, way, faces
        ids = np.unique(faces)
        self.lo, self.hi = uv[ids].min(0), uv[ids].max(0)
        self.tree = BVHTree.FromPolygons([(u, v, 0) for u, v in uv.tolist()], faces.tolist())

    def __call__(self, u, v):
        p, _, i, _ = self.tree.find_nearest((u, v, 0))
        a, b, c = self.faces[i]
        A, B, C = self.uv[a], self.uv[b], self.uv[c]
        d = np.array([B - A, C - A]).T
        s, t = np.linalg.solve(d, np.array(p)[:2] - A) if abs(np.linalg.det(d)) > 1e-14 else (0, 0)
        k = np.array([1 - s - t, s, t])
        n = k @ self.way[[a, b, c]]
        return k @ self.co[[a, b, c]], n / max(1e-9, np.linalg.norm(n))

    def grid(self, us, vs):
        both = [[self(u, v) for u in us] for v in vs]
        return np.array([[p for p, _ in row] for row in both]), np.array([[n for _, n in row] for row in both])


def strips(co, uv, faces):
    way = np.zeros_like(co)
    n = np.cross(co[faces[:, 1]] - co[faces[:, 0]], co[faces[:, 2]] - co[faces[:, 0]])
    same = {}               # corners that are one point, but two places in the picture
    where = np.array([same.setdefault(tuple(p), i) for i, p in enumerate(co.round(6).tolist())])
    for k in range(3):
        np.add.at(way, where[faces[:, k]], n)
    way = way[where]
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-12)
    top = np.arange(len(co))
    while True:             # every corner takes the lowest number among those it is joined to
        low = top[faces].min(1)
        next_ = top.copy()
        for k in range(3):
            np.minimum.at(next_, faces[:, k], low)
        if (next_ == top).all():
            break
        top = next_
    which = top[faces[:, 0]]
    found = [Strip(co, uv, way, faces[which == w]) for w in np.unique(which) if (which == w).sum() >= 100]
    return sorted(found, key=lambda s: -len(s.faces)), way


def off(p, a, b):
    """How far points are from the line between two others."""
    d = b - a
    t = np.clip(((p - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-14), 0, 1)
    return np.linalg.norm(p - a - d * t[..., None], axis=-1)


def corners(P, N, most, wide):
    """How many corners each ring needs, halved as long as no straight side is too far from the fine ring, nor looks another way."""
    M, fine = P.shape[0], P.shape[1] - 1
    out = []
    for i in range(M):
        n = most
        while n % 2 == 0 and n > 9:
            step = fine // (n // 2)
            wrong = max(off(P[i, j:j + step + 1], P[i, j], P[i, j + step]).max() for j in range(0, fine, step))
            k = (np.arange(step + 1) / step)[:, None]
            way = lambda j: N[i, j] * (1 - k) + N[i, j + step] * k
            bent = max(np.linalg.norm(way(j) - N[i, j:j + step + 1], axis=-1).max() for j in range(0, fine, step))
            if wrong > CLOSE * 1.6 or bent > .22 and wide[i] > .012:
                break
            n //= 2
        out.append(n)
    return out


def rings(P, W_, need, budget, least=4, keep=(), dim=()):
    """The rings to keep: the cheapest way along the outline, where what is wrong costs and so does every triangle. dim: the ones that
    are deep inside, where it is dark and a quarter as much shows."""
    M = len(P)
    some = slice(None, None, max(1, P.shape[1] // 24))
    Q, N = P[:, some], W_[:, some]
    reach = M // 3
    wrong = {}
    for a in range(M - 1):
        for b in range(a + 1, min(M, a + reach + 1)):
            if any(a < k < b for k in keep):
                break
            far = slid = 0
            if b > a + 1:
                far = off(Q[a + 1:b], Q[a][None], Q[b][None]).max()
                k = (np.arange(1, b - a) / (b - a))[:, None, None]
                slid = np.linalg.norm(Q[a + 1:b] - Q[a] * (1 - k) - Q[b] * k, axis=-1).mean(1).max()
            turn = np.arccos(np.clip((N[a] * N[b]).sum(-1), -1, 1))
            wrong[a, b] = ((far / CLOSE) ** 2 + (slid / SLID) ** 2 + (np.median(turn) / TURN) ** 2) * (.1 if a in dim and b in dim else 1)
    lo, hi, best = 1e-6, 10, None
    for _ in range(40):
        price = math.sqrt(lo * hi)
        cost, came = [0] + [1e18] * (M - 1), [0] * M
        for (a, b), w in wrong.items():     # in order of a, so what leads to a is settled
            c = cost[a] + w + price * (need[a] + need[b])
            if c < cost[b]:
                cost[b], came[b] = c, a
        path = [M - 1]
        while path[-1]:
            path.append(came[path[-1]])
        path.reverse()
        spent = sum(need[a] + need[b] for a, b in zip(path, path[1:]))
        if spent <= budget or len(path) <= least:
            best, hi = path, price
        else:
            lo = price
    return best


class Piece:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv, self.ways = self.bm.loops.layers.uv.new("UVMap"), {}

    def corner(self, p, n):
        v = self.bm.verts.new(p)
        self.ways[v] = Vector(n)
        return v

    def face(self, vs, uvs):
        keep = [(v, t) for i, (v, t) in enumerate(zip(vs, uvs)) if v is not vs[i - 1]]
        if len({v for v, _ in keep}) < 3:
            return
        f = self.bm.faces.new([v for v, _ in keep])
        for l, (_, t) in zip(f.loops, keep):
            l[self.uv].uv = t

    def between(self, a, b):
        """Joins two rings of (corners, places in the picture), one of which may have twice as many as the other, or be a point."""
        (va, ta), (vb, tb) = a, b
        na, nb = len(va), len(vb)
        if na == nb:
            for j in range(na):
                k = (j + 1) % na
                self.face([va[j], va[k], vb[k], vb[j]], [ta[j], ta[j + 1], tb[j + 1], tb[j]])
        elif na == 1 or nb == 1:
            for j in range(max(na, nb)):
                k = (j + 1) % max(na, nb)
                if na == 1:
                    self.face([va[0], vb[k], vb[j]], [((tb[j][0] + tb[j + 1][0]) / 2, ta[0][1]), tb[j + 1], tb[j]])
                else:
                    self.face([va[j], va[k], vb[0]], [ta[j], ta[j + 1], ((ta[j][0] + ta[j + 1][0]) / 2, tb[0][1])])
        elif na > nb:
            for j in range(nb):
                k, m, e = (j + 1) % nb, 2 * j + 1, (2 * j + 2) % na
                self.face([va[2 * j], va[m], vb[j]], [ta[2 * j], ta[m], tb[j]])
                self.face([va[m], vb[k], vb[j]], [ta[m], tb[j + 1], tb[j]])
                self.face([va[m], va[e], vb[k]], [ta[m], ta[2 * j + 2], tb[j + 1]])
        else:
            for j in range(na):
                k, m, e = (j + 1) % na, 2 * j + 1, (2 * j + 2) % nb
                self.face([va[j], vb[m], vb[2 * j]], [ta[j], tb[m], tb[2 * j]])
                self.face([va[j], va[k], vb[m]], [ta[j], ta[j + 1], tb[m]])
                self.face([va[k], vb[e], vb[m]], [ta[j + 1], tb[2 * j + 2], tb[m]])


def body(piece, strip, want, most):
    fine = most * max(2, math.ceil(144 / most / 2) * 2)
    us, vs = np.linspace(strip.lo[0], strip.hi[0], fine + 1), np.linspace(strip.lo[1], strip.hi[1], 241)
    P, N = strip.grid(us, vs)
    P[:, -1], N[:, -1] = P[:, 0], N[:, 0]
    wide = np.linalg.norm((P - P.mean(1, keepdims=True))[..., [0, 2]], axis=-1).mean(1)
    need = corners(P, N, most, wide)
    if "--waves" in sys.argv:
        r = np.linalg.norm(P[:, :-1][..., [0, 2]], axis=-1)
        f = np.abs(np.fft.rfft(r, axis=1)) / r.shape[1] * 2000
        print("waves", [(int(k), round(float(f[:, k].max()), 2), int(f[:, k].argmax())) for k in np.argsort(-f[:, 1:].max(0))[:5] + 1])
    for i in range(len(need)):          # the rim is what one sees against the wall
        if wide[i] > .93 * wide.max() and P[i, :, 1].mean() > .8 * P[:, :, 1].max():
            need[i] = most
    for _ in range(3):                  # and no ring has more than twice the corners of the next
        for i in range(1, len(need)):
            need[i] = max(need[i], need[i - 1] // 2)
        for i in range(len(need) - 1, 0, -1):
            need[i - 1] = max(need[i - 1], need[i] // 2)
    high = P[..., 1].mean(1)
    mouth = int(high.argmax())
    deep = high.max() > 2.5 * wide[mouth]       # one can only look into it from right over it
    dim = {i for i in range(mouth) if high[i] < .72 * high.max()} if deep else set()
    for i in dim:
        need[i] = min(need[i], most // 2)
    path = rings(P, N, need, want, dim=dim)
    for i in range(1, len(path)):       # which must still be so of the ones that are left
        need[path[i]] = max(need[path[i]], need[path[i - 1]] // 2)
    for i in range(len(path) - 1, 0, -1):
        need[path[i - 1]] = max(need[path[i - 1]], need[path[i]] // 2)
    rows = []
    for i in path:
        if wide[i] < .0004:
            rows.append(([piece.corner(P[i].mean(0), (0, 1 if N[i, :, 1].mean() > 0 else -1, 0))], [(0, vs[i])]))
        else:
            step = fine // need[i]
            rows.append(([piece.corner(P[i, j], N[i, j]) for j in range(0, fine, step)], [(us[j], vs[i]) for j in range(0, fine + 1, step)]))
    for a, b in zip(rows, rows[1:]):
        piece.between(a, b)
    return [need[i] for i in path]


def handle(piece, strip, want, round_=12):
    """A tube from the body to the body. Its ends go on into the wall, which is a little flatter than the fine one's."""
    us, vs = np.linspace(strip.lo[0], strip.hi[0], 97), np.linspace(strip.lo[1], strip.hi[1], 97)
    P, N = strip.grid(us, vs)
    along_u = np.linalg.norm(np.diff(P, axis=1), axis=-1).sum(1).mean() > np.linalg.norm(np.diff(P, axis=0), axis=-1).sum(0).mean()
    if along_u:
        P, N = P.transpose(1, 0, 2), N.transpose(1, 0, 2)
    ax, ay = (us, vs) if along_u else (vs, us)
    P[:, -1], N[:, -1] = P[:, 0], N[:, 0]
    path = rings(P, N, [round_] * len(P), want)
    wall = BVHTree.FromBMesh(piece.bm)
    step = 96 // round_
    place = lambda i, j: (ax[i], ay[j]) if along_u else (ay[j], ax[i])
    rows = [([piece.corner(P[i, j], N[i, j]) for j in range(0, 96, step)], [place(i, j) for j in range(0, 97, step)]) for i in path]
    for end, inner in ((0, 4), (-1, -5)):
        go = P[end].mean(0) - P[inner].mean(0)
        go = Vector(go / np.linalg.norm(go))
        more = []
        for v in rows[end][0]:
            hit, _, _, far = wall.ray_cast(v.co - go * .004, go, .02)
            more.append(piece.corner(v.co + go * (max(0, far - .004) + .0012 if hit else .0012), piece.ways[v]))
        rows.insert(0 if end == 0 else len(rows), (more, rows[end][1]))
    for a, b in zip(rows, rows[1:]):
        piece.between(a, b)
    return len(path)


def build(no, name, want, most):
    co, uv, faces, pics = unpack(fetch(f"crockery/ceramic-{no}-{name}-cc0"))
    parts, way = strips(co, uv, faces)
    piece = Piece()
    share = want - 24 * 17 * (len(parts) - 1)
    counts = body(piece, parts[0], share, most)
    solid = piece.bm.verts[:]
    held = [handle(piece, s, 24 * 15) for s in parts[1:]]
    b = piece.bm
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) == 4], quad_method="SHORT_EDGE")
    fine = BVHTree.FromPolygons(co.tolist(), faces.tolist())
    b.normal_update()
    if sum(f.normal.dot(piece.ways[f.verts[0]]) < 0 for f in b.faces) > len(b.faces) / 2:
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
        b.normal_update()
    wrong = sum(f.normal.dot(sum((piece.ways[v] for v in f.verts), Vector())) < 0 for f in b.faces)
    now = BVHTree.FromBMesh(b)
    far = [now.find_nearest(p)[3] for p in co[::5].tolist()]
    if parts[1:]:       # the handle points along +x, which is where an unturned room has its right hand
        c = np.mean([v.co for v in b.verts if v not in set(solid)], axis=0)
        turn = math.atan2(c[2], c[0])
    else:
        turn = 0
    size = co.max(0) - co.min(0)
    print(f"[bring] {no} {name}: {len(faces)} -> {len(b.faces)} triangles, rings {counts}, handles {held}, off by {max(far) * 1000:.2f} mm at most and "
          f"{np.mean(far) * 1000:.2f} on average, {wrong} faces turned, size {(size * 1000).round()}, handle at {math.degrees(turn):.0f} degrees")
    return piece, turn, pics


def picture(data, name):
    path = pathlib.Path(bpy.app.tempdir) / (name + ".webp")
    path.write_bytes(data)
    im = bpy.data.images.load(str(path))
    w, h = im.size
    p = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(p)
    bpy.data.images.remove(im)
    return p.reshape(h, w, 4)[::-1, :, :3]      # the top row first


def fitted(p, w, h):
    """A picture w by h, with a border in which it runs on round the piece, and stands still at its ends."""
    H, W_ = p.shape[:2]
    many = 3
    x = ((np.arange(w * many) + .5) / many - EDGE) / (w - 2 * EDGE) * W_ - .5
    y = np.clip(((np.arange(h * many) + .5) / many - EDGE) / (h - 2 * EDGE), 0, 1) * H - .5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[None, :, None], (y - y0)[:, None, None]
    Y0, Y1 = np.clip(y0, 0, H - 1), np.clip(y0 + 1, 0, H - 1)
    row = lambda Y: p[Y][:, x0 % W_] * (1 - fx) + p[Y][:, (x0 + 1) % W_] * fx
    out = row(Y0) * (1 - fy) + row(Y1) * fy
    return out.reshape(h, many, w, many, 3).mean((1, 3))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    side = CELL * 4
    sheet = np.full((side, side, 3), .5, np.float32)
    glaze = bpy.data.materials.new("crockery")
    for no, (name, want, most, (cx, cy), wide) in PIECES.items():
        piece, turn, pics = build(no, name, want, most)
        colour, orm = picture(pics["color"], no), picture(pics["orm"], no + "o")
        shade = 1 - .12 * (1 - orm[..., :1])        # a little of the shadow inside a deep one: small things take the light of the air alone
        w, h, x, y = CELL * wide, CELL, cx * CELL, cy * CELL
        sheet[y:y + h, x:x + w] = fitted(colour * shade, w, h)
        print(f"[bring] {no}: roughness {orm[..., 1].mean():.2f}, metal {orm[..., 2].mean():.2f}, darkest corner {orm[..., 0].min():.2f}")
        me = bpy.data.meshes.new(no)
        b = piece.bm
        for f in b.faces:
            f.smooth = True
            for l in f.loops:
                u, v = l[piece.uv].uv
                l[piece.uv].uv = ((x + EDGE + u * (w - 2 * EDGE)) / side, 1 - (y + EDGE + v * (h - 2 * EDGE)) / side)
        c, s = math.cos(turn), math.sin(turn)
        # Its own axes have y up, and Blender's z.
        spin = lambda p: Vector((-(p[0] * c + p[2] * s), p[2] * c - p[0] * s, p[1]))
        b.verts.index_update()
        ways = [spin(piece.ways[v]) for v in b.verts]
        for v in b.verts:
            v.co = spin(v.co)
        b.to_mesh(me)
        me.materials.append(glaze)
        me.normals_split_custom_set_from_vertices(ways)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("crock_" + no, me))
    im = bpy.data.images.new(SHEET, side, side)
    im.pixels.foreach_set(np.dstack([sheet[::-1].clip(0, 1), np.ones((side, side), np.float32)]).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = str(SHARED / "Textures" / (SHEET + ".jpg")), "JPEG"
    im.save(quality=90)
    bpy.ops.export_scene.gltf(filepath=str(HERE / "crockery.glb"), export_materials="EXPORT", export_normals=True, export_tangents=False,
                              export_animations=False, export_vertex_color="NONE", export_image_format="NONE")
    print("[bring] done")


main()
