"""Ceri's room: cosy, cloudy, yumekawa, tenkawa. The skylight has the Earth in it, because heaven is the moon."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import furniture as f
import numpy as np
from kit import REPO, Room, mix, place, rgb, rotation
from mathutils import Matrix, Vector, kdtree, noise
from shell import along, shell

r = Room("CerisMoon", seed=91)
rng = r.random
r.mat("sky_dream", shader="Sky", props={
    "_Top": "#2a2456*1.0", "_Middle": "#7a5fa8*1.0", "_Low": "#ffb0cf*1.15", "_Curve": 1.35, "_BakeBoost": .85,
    "_Stars": "#fff4e0*2.4", "_StarSize": 120, "_Clouds": "#ffc4dd*0.95@0.75", "_CloudScale": 1.5, "_CloudSpeed": .008})
r.mat("cloud", "#e9dfe8", gloss=.04, wrap=.8, glow="#ffcfe2", power=.06)
# Out there no lamp reaches them: they are lit by themselves, in the colours that are on them.
r.mat("cloud_far", "#050505", gloss=0, glow="#ffffff", power=.7)
r.mat("moonstone", "#f4e9f4", tex="skim", tile=2.4, gloss=.35, relief=.4)
r.mat("pink_wall", "#ffc3d6", tex="skim", tile=2.6, gloss=.2, relief=.35)
# Cloth of any colour: the colour comes with the shape.
r.mat("cotton", "#ffffff", tex="cotton", tile=.32, gloss=.1, wrap=.9, relief=.5)
r.mat("plush", "#ffffff", tex="fur", tile=.20, gloss=.04, wrap=1, relief=.7)
r.mat("icing", "#ffffff", gloss=.45, wrap=.8)
r.mat("ceri_pink", "#ff91af", tex="cotton", tile=.32, gloss=.12, wrap=.9, relief=.4)
r.mat("cream", "#fff1d2", tex="cotton", tile=.32, gloss=.08, wrap=.9, relief=.4)
r.mat("lilac", "#cdb8f2", gloss=.12, wrap=.9)
r.mat("gold", "#f3cf8a", metal=.9, gloss=.72)
r.mat("star_glow", "#8a7038", glow="#ffdc8c", power=.85)
r.mat("moon_glow", "#fff0cc", tex="craters", tile=1.1, gloss=.25, wrap=.8, relief=.9, glow="#ffdf9c", glowtex="craters_glow", power=.42)
r.mat("fairy", "#ffffff", glow="#ffc9e2", power=1.4)
r.mat("cloud_floor", "#ffe4f3", tex="fur", tile=.62, gloss=.04, wrap=.6, relief=.8, trace=["#b04a86", "#4a3f8f"])
r.mat("earth", shader="Unlit/Texture", tex="globe_big_x")
r.mat("water_dream", shader="Water", colour="#ffc6e6", alpha=.55, props={"_Deep": "#8d74d8@0.9", "_WaveSize": 1.0, "_WaveHeight": .05, "_Glow": "#ffb3e0*0.4"})
r.mat("crystal", "#d9f4ff", gloss=.95, glow="#7ad3ff", power=.35)
r.mat("scent", shader="Glass", colour="#ff9ac0", alpha=.42, gloss=.95)
r.mat("pearl", "#f3e6ff", gloss=.85, wrap=.4)
r.mat("looking_glass", "#e8ecf6", metal=1, gloss=.97)
r.mat("ribbon", "#ff91af", gloss=.45, twosided=True, wrap=.7)
r.mat("dome_glass", shader="Glass", colour="#ffe6f6", alpha=.025, gloss=.96, props={"_Shine": .3})
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, t)))

# The Earth, traced by eye from memory: longitude and latitude, round the edge of each piece of land.
LAND = """
-168 66 -162 70 -150 71 -135 69 -125 70 -115 68 -108 68 -95 69 -88 68 -82 69 -82 67 -87 64 -94 60 -93 58 -85 55.5 -82 54 -80 51.5 -79 54 -77 57 -78 62 -73 62 -70 59.5 -65 60 -62 57 -56 52 -60 50 -66 50 -65 48 -61 46 -66 44 -70 43 -70 41.5 -74 40 -76 36 -81 31.5 -80 26 -82 27 -83.5 30 -89 30 -94 29.5 -97.5 26 -97.5 22 -95 18.5 -91 18.5 -90 21 -87 21.3 -88 16 -83.5 15 -83.5 11 -80 9 -77.5 8.5 -80 7.5 -83 8.5 -86 11.5 -92 14.5 -96 16 -102 18 -105.5 20.5 -106 23 -109.5 26.5 -112.5 30.5 -114.5 31.5 -112 27.5 -110 23.5 -112 25 -115 29 -117 32.5 -121 35 -124 40 -124 47 -128 51 -133 56 -140 60 -147 61 -152 59.5 -158 57 -162 55.5 -158 58.5 -164 60.5 -166 64
-80 73 -70 71 -62 66.5 -66 62.5 -73 65 -78 70 -88 73
-117 72 -105 73 -102 69.5 -114 69.5
-90 77 -75 78.5 -62 82.5 -80 83 -95 80.5
-73 78 -60 82 -35 83.5 -20 81.5 -19 76 -22 71 -32 68 -40 65 -43 60 -49 61.5 -53 66 -54 70 -58 75 -68 76
-77.5 8.5 -72 12 -67 10.7 -61 10 -57 6 -51 4.5 -50 0 -44 -2.5 -39 -3 -35 -6 -35 -9 -39 -13 -39 -18 -42 -23 -48 -25.5 -49 -29 -54 -34 -57 -35 -57 -38 -62 -39 -65 -43 -67 -46 -66 -48.5 -69 -52 -66 -55 -72 -54 -75 -50 -74 -44 -73 -38 -71 -30 -70 -20 -76 -14 -81 -6 -80 -2.5 -77.5 2 -77.5 7
-6 35.5 0 36 10 37.2 11 34 20 31 24 32 32 31 35 28 37 21 39 16 43 12 51 12 49 7 44 1.5 40 -3 39 -8 41 -15 35 -20 35.5 -24 32.5 -28 27 -33.5 20 -34.8 18 -32 15 -26 12 -18 13.5 -11 12 -5 9 -1 9.5 4 4 6.3 -4 5 -9 4.5 -13 8.5 -17 14.5 -16.5 20 -13 27 -9.5 31
49 -12.5 50.3 -16 47 -25 44 -24 44.5 -17
-9 37 -9 43 -2 43.5 -1 46 -4.5 48.3 1 50 4 52 8 54 8.5 57 10.5 57.5 10 54.5 14 54 19 54.5 21 57 24 59 30 60 22 60.5 21.5 63 25 65.5 22 65.8 17.5 62 17 60 16 56.5 12.7 56 11 59 6 58 5 62 13 66 19 70 28 71 40 67.5 33 66.5 38 64 44 66 44 68.5 54 68.5 60 69 68 68.5 67 72 73 71 80 73 90 75.5 104 77.7 113 74 130 71.5 140 72.5 160 70 170 69.5 180 69 180 65 178 62.5 170 60 163 58.5 162 55 157 51 156 57 163 61.5 155 59.5 142 59 135 54.5 141 53 140 48 135 43.5 130 42.5 127.5 39.5 129.5 36 126.5 34.5 126 37.5 121.5 39 118 39 122 37 119.5 35 122 31 120 26 114 22.3 108 21.5 106 19 109 13 106.5 10 105 8.7 100.5 13.5 99.5 10 103.5 2 101 3 98.5 8 97.5 16.5 94 17 92 22 87 21.5 80 15.5 80 10.5 77.5 8 73 17 72.5 21 69 22 66.5 25 57 25.7 54 26.7 50.5 30 48.5 29.8 50.5 26 51.5 24.5 56 26 59.5 22.5 55 17.5 45 13 42.7 15 39 21 35 28 34.5 31.5 36 36 30.5 36.5 27 37.5 26.5 40 29 41 36 42 41.5 41.5 38 44.5 39 47 34 46 31 46.5 28 44 28 41.5 24 40.7 23 38 22.5 36.5 20 40 19 42 13.5 45.3 13 43.5 18.5 40 16.5 38.2 12 41.7 9 44.3 4 43.4 3 41.7 -.5 39 -2 36.8 -5.5 36
-180 69 -170 66 -175 64.5 -180 65
-5 50 1 51.2 1.5 52.8 -1.5 55 -2 57.5 -5 58.5 -5.5 56 -3 54 -5 52
-10 52 -6.3 52.3 -6 54.5 -8.5 55 -10 54
-22 64 -14 64.7 -15 66.3 -23 66
130.5 31.5 131.5 34 136 35.7 139.5 38.5 141 41.5 142 39.5 140.5 36 137 34.7 132 33
140 42 141.5 45.3 145 43.3 143 42
95.5 5.5 104 -2 105.5 -5.8 101 -3
105.5 -6.5 114.5 -7.7 114 -8.6 106 -7.4
109 1.5 113.5 3 117 7 118.5 2 116 -3.8 110.5 -3
119.5 -5 119.5 0 124.5 1.2 121 -1 123 -4.5
131 -1 138 -1.8 147 -6 150.5 -10.3 143 -9 138 -8 133 -4
120.5 18 122.3 18 122 14 126 9 125.5 6 122 7.5 120 14
80 9.5 81.8 7.5 80.3 6
114 -22 122 -18 129 -15 132 -11.5 136.5 -12 135.5 -15 140.5 -17.5 142.5 -10.8 146 -19 153 -25 153 -30 150 -37.5 144 -38.5 138 -35 131 -31.5 124 -33 115.5 -34.5 114 -27
145 -41 148 -41 147 -43.5
173 -35 178.5 -37.8 175.5 -41.5 174 -39
173 -40.8 174 -42 169 -46.5 167 -45.5
-85 22 -74.5 20 -77 20 -82 23
-74 19.5 -68.5 18.5 -72 18
-61 -64 -56 -64 -62 -72 -75 -74 -68 -68
"""
SEAS = "47 45 53 46.5 52 41 54 37 49 37.5 50 41"
FACING = (-38, 14)      # where on it is straight above us, as near as makes no difference


def pictures():
    """Cotton, short fur, the moon close to, and the Earth, all drawn here."""
    folder = REPO / "Assets/Udurgh/Rooms/CerisMoon/Textures"
    if (folder / "globe_big_x.jpg").exists():
        return
    folder.mkdir(parents=True, exist_ok=True)
    dice = np.random.default_rng(11)

    def cloud(w, h, power, low=1, high=9999, stretch=(1, 1)):
        fx, fy = np.meshgrid(np.fft.fftfreq(w, 1 / w) * stretch[0], np.fft.fftfreq(h, 1 / h) * stretch[1])
        far = np.maximum(np.hypot(fx, fy), 1)
        out = np.real(np.fft.ifft2(np.fft.fft2(dice.standard_normal((h, w))) * far ** -power * (far >= low) * (far <= high)))
        return (out - out.mean()) / out.std()

    def keep(name, *bands):
        h, w = bands[0].shape
        im = bpy.data.images.new(name, w, h)
        flat = np.ones((h, w, 4), "f4")
        for i, band in enumerate(bands):
            flat[..., i] = np.clip(band, 0, 1)
        im.pixels.foreach_set(flat.ravel())
        im.filepath_raw, im.file_format = str(folder / name), "JPEG"
        im.save()
        bpy.data.images.remove(im)

    def bumps(height, k):
        dx, dy = (np.roll(height, 1, 1) - np.roll(height, -1, 1)) * k, (np.roll(height, 1, 0) - np.roll(height, -1, 0)) * k
        n = np.dstack([dx, dy, np.ones_like(dx)])
        n = n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5
        return n[..., 0], n[..., 1], n[..., 2]

    n = 512
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    threads = 64
    warp, weft = np.abs(np.sin(np.pi * x * threads)), np.abs(np.sin(np.pi * y * threads))
    over = ((np.floor(x * threads) + np.floor(y * threads)) % 2)
    weave = np.where(over > 0, warp * (.6 + .4 * weft), weft * (.6 + .4 * warp)) * (1 + .10 * cloud(n, n, .5, 20))
    keep("cotton_c.jpg", *(.90 + .08 * weave + .012 * cloud(n, n, 1.4),) * 3)
    keep("cotton_n.jpg", *bumps(weave, .55))
    # Fur: short strokes that all but agree which way they lie.
    strands = np.zeros((n, n))
    for k in range(5):
        way = cloud(n, n, 2.2, 1, 5) * 3
        strands = np.maximum(strands, cloud(n, n, .1, 30, 170, (1, .28)) * .5 + .12 * way)
    strands = (strands - strands.mean()) / strands.std()
    keep("fur_c.jpg", *(.88 + .055 * strands,) * 3)
    keep("fur_n.jpg", *bumps(strands, .42))

    n = 1024
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    height = cloud(n, n, 1.9) * .10 + cloud(n, n, 1.0, 30) * .02
    shade = np.zeros((n, n))
    for k in range(150):
        big = .012 + .11 * dice.random() ** 5
        cx, cy = dice.random(2)
        ax, ay = np.abs(x - cx), np.abs(y - cy)
        d = np.hypot(np.minimum(ax, 1 - ax), np.minimum(ay, 1 - ay)) / big
        height += big * 9 * (np.where(d < 1, .55 * (d ** 2 - 1) + .35, .35 * np.exp(-((d - 1) / .28) ** 2)))
        shade += np.clip(1.05 - d, 0, 1) ** .5 * .10
    seas = np.clip(cloud(n, n, 2.2, 1, 9) * .5, 0, 1)
    tone = np.clip(.97 - .16 * seas - shade + .02 * cloud(n, n, .8, 20), .4, 1)
    keep("craters_c.jpg", tone, tone * (.965 - .02 * seas), tone * (.92 - .03 * seas))
    keep("craters_glow.jpg", *(np.clip(tone * 1.25 - .28, 0, 1),) * 3)
    keep("craters_n.jpg", *bumps(height, 1.6))

    w, h = 2048, 1024
    lat, lon = np.mgrid[0:h, 0:w]
    lon, lat = (lon + .5) / w * 360 - 180, (lat + .5) / h * 180 - 90
    ragged = [cloud(w, h, 1.35, 6, 300) * .85 for _ in (0, 1)]
    X, Y = lon + ragged[0] / np.maximum(.3, np.cos(np.radians(lat))), lat + ragged[1] * .8

    def within(line):
        q = np.array([float(v) for v in line.split()]).reshape(-1, 2)
        inside = np.zeros((h, w), bool)
        for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0)):
            if y0 != y1:
                inside ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / (y1 - y0) + x0)
        return inside

    land = np.zeros((h, w), bool)
    for line in LAND.strip().splitlines():
        land |= within(line)
    land &= ~within(SEAS)
    land |= Y < -71 + 3 * np.sin(np.radians(lon * 2 + 40)) + 2 * np.sin(np.radians(lon * 5))
    # How near the shore, for shallow water: the land, blurred.
    kx, ky = np.meshgrid(np.fft.fftfreq(w), np.fft.fftfreq(h))
    near = np.real(np.fft.ifft2(np.fft.fft2(land.astype(float)) * np.exp(-(kx ** 2 + ky ** 2) * 2 * (np.pi * 13) ** 2)))
    patch = cloud(w, h, 1.5, 4, 200)
    blob = lambda x0, y0, rx, ry: np.exp(-(((lon - x0) / rx) ** 2 + ((lat - y0) / ry) ** 2) ** 1.5)
    dry = np.clip(sum(blob(*b) for b in ((8, 23, 27, 9.5), (30, 22, 12, 9), (46, 24, 13, 9), (60, 33, 14, 7), (72, 42, 18, 6), (100, 42, 17, 6), (84, 38, 10, 5), (71, 27, 5, 5), (132, -25, 17, 8), (-110, 33, 9, 9),
                                         (-68, -43, 5, 9), (21, -24, 9, 7), (-70, -22, 3, 7), (47, 6, 5, 6))) + .10 * patch, 0, 1)
    lush = np.clip(1.15 - np.abs(lat + 1) / 17, 0, 1)
    cold = np.clip((np.abs(lat) - 47) / 14, 0, 1)
    c = lambda q: np.array(q, "f4")
    lerp = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
    ground = np.broadcast_to(c((.42, .62, .30)), (h, w, 3))
    ground = lerp(ground, c((.20, .50, .25)), lush)
    ground = lerp(ground, c((.33, .50, .33)), cold)
    ground = lerp(ground, c((.90, .77, .52)), dry * 1.15)
    ground = lerp(ground, c((.72, .62, .46)), np.clip(blob(88, 33, 13, 5) + blob(-70, -18, 4, 16) + .5 * blob(-112, 43, 7, 12), 0, 1) * .7)
    ground = ground * (1 + .05 * patch[..., None])
    ice = np.clip((np.abs(lat) - 70 + 2.5 * patch) / 5, 0, 1)
    ice = np.maximum(ice, np.clip(blob(-42, 73, 17, 11) * 2.2 - .5, 0, 1))
    ground = lerp(ground, c((.96, .97, 1.0)), ice)
    sea = lerp(np.broadcast_to(c((.08, .27, .60)), (h, w, 3)), c((.22, .60, .78)), np.clip(near * 2.3, 0, 1) ** 1.3)
    sea = lerp(sea, c((.90, .95, 1.0)), np.clip((lat - 80 + 3 * patch) / 4, 0, 1))
    globe = np.where(land[..., None], ground, sea)
    # Weather: a belt of it at the equator, long commas in the latitudes that have wind.
    swirl = cloud(w, h, 2.1, 2, 30)
    def roll_by(a, sx, sy):
        jj, ii = np.mgrid[0:h, 0:w]
        return a[np.clip(jj + (sy * 26).astype(int), 0, h - 1), (ii + (sx * 40).astype(int)) % w]
    puffs = roll_by(cloud(w, h, 1.45, 3, 500, (1, 1.9)), swirl, np.roll(swirl, 300, 1))
    belt = 1.1 * np.exp(-((lat - 6) / 6) ** 2) + 1.0 * np.exp(-((np.abs(lat) - 52) / 15) ** 2) - .9 * np.exp(-((np.abs(lat) - 23) / 9) ** 2)
    cover = np.clip((puffs + belt * .75 - .55) * .75, 0, 1) ** .8
    globe = lerp(globe, c((1, 1, 1)), cover * .90)
    # Lit from the left and above; night comes round the other side, a little blue.
    lo, la = np.radians(lon - FACING[0]), np.radians(lat)
    mid = np.radians(FACING[1])
    east, north = np.cos(la) * np.sin(lo), np.sin(la) * np.cos(mid) - np.cos(la) * np.cos(lo) * np.sin(mid)
    toward = np.sin(la) * np.sin(mid) + np.cos(la) * np.cos(lo) * np.cos(mid)
    sun = Vector((-.62, .34, .71)).normalized()
    day = np.clip((east * sun.x + north * sun.y + toward * sun.z) * 1.9 + .22, 0, 1)
    dusk = np.exp(-((day - .30) / .20) ** 2)[..., None] * c((.10, .03, .02))
    globe = globe * (day ** .8)[..., None] + c((.030, .034, .075)) + dusk
    # The air, seen edge on.
    edge = np.clip(1 - np.maximum(toward, 0), 0, 1) ** 3.2
    globe = lerp(globe, c((.62, .82, 1.0)) * (day ** .7)[..., None] + c((.03, .04, .09)), edge * .85)
    keep("globe_big_x.jpg", globe[..., 0], globe[..., 1], globe[..., 2])


pictures()

def mesh(p, pts, faces, mat, uvs=None, cols=None, sways=None, slots=None, smooth=True, **kw):
    """Points and faces straight into a part. Going round a face by the right hand, its front is towards you.
    uvs, cols (linear light) and sways are one to a point; slots names another material for some faces."""
    b = bmesh.new()
    lay = b.loops.layers.uv.new("UVMap")
    vs = [b.verts.new(q) for q in pts]
    kept, had = [], set()
    for k, face in enumerate(faces):
        ring = [i for j, i in enumerate(face) if i != face[j - 1]]
        if len(set(ring)) < 3 or frozenset(ring) in had:  # taking points away leaves the odd face twice
            continue
        had.add(frozenset(ring))
        g = b.faces.new([vs[i] for i in ring])
        if uvs:
            for l, i in zip(g.loops, ring):
                l[lay].uv = uvs[i]
        kept.append((k, ring))
    if cols is not None or sways is not None:
        kw.setdefault("colour", (1, 1, 1))
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
    start = len(p.bm.faces)
    p._take(b, mat, Matrix(), uv="keep" if uvs else "box", smooth=smooth, **kw)
    p.bm.faces.ensure_lookup_table()
    for f, (k, ring) in zip(p.bm.faces[start:], kept):
        if slots and slots.get(k):
            f.material_index = p._slot(slots[k])
        if cols is not None or sways is not None:
            for l, i in zip(f.loops, ring):
                l[p.col] = (*(cols[i] if cols is not None else (1, 1, 1)), sways[i] if sways is not None else 0)
    return p


def spline(points, radii, steps=5):
    """A smooth line through the points, with a radius at each place."""
    q = [Vector(v) for v in points]
    rr = [radii] * len(q) if isinstance(radii, (int, float)) else list(radii)
    out, rad = [], []
    for i in range(len(q) - 1):
        a, b, c, d = q[max(i - 1, 0)], q[i], q[i + 1], q[min(i + 2, len(q) - 1)]
        for s in range(steps):
            f = s / steps
            out.append(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
            rad.append(rr[i] + (rr[i + 1] - rr[i]) * f)
    return out + [q[-1]], rad + [rr[-1]]


def limb(p, points, radii, mat, seg=10, steps=5, ribs=0, deep=.12, twist=0, colour=None, tip=True, sway=None):
    """A stem or a root: ribbed if you like, the ribs winding round it, and rounded off at the far end."""
    line, rad = spline(points, radii, steps)
    if tip:
        d = (line[-1] - line[-2]).normalized()
        last = rad[-1]
        for f, k in ((.55, .84), (.9, .45), (1.0, 0)):
            line.append(line[len(line) - 1] * 0 + Vector(points[-1]) + d * last * f)
            rad.append(last * k)
    pts, cols, sways, faces, up = [], [], [], [], Vector((.123, 1, .077)).normalized()
    n = len(line)
    for i, c in enumerate(line):
        d = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized()
        side = up.cross(d)
        side = (side if side.length > 1e-3 else Vector((1, 0, 0))).normalized()
        up = d.cross(side).normalized()
        for k in range(seg):
            a = 2 * math.pi * k / seg
            r_ = rad[i] * (1 + (deep * math.cos(ribs * a + twist * i / n * 6.283) if ribs else 0))
            v = c + (side * math.cos(a) + up * math.sin(a)) * r_
            pts.append(v)
            if colour:
                cols.append(rgb(colour(i / (n - 1), a)))
            if sway:
                sways.append(sway(i / (n - 1)))
    for i in range(n - 1):
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    faces.append(tuple(range(seg))[::-1])
    if not tip:
        faces.append(tuple((n - 1) * seg + k for k in range(seg)))
    return mesh(p, pts, faces, mat, None, cols or None, sways or None)


# -- shapes this room is made of --------------------------------------------------------------------------------

def skin(balls, fine, tris, soften=4, floor=None):
    """One soft surface over a lot of balls: (x, y, z, r) or (x, y, z, r, (sx, sy, sz), (turns)). Nothing is left inside.
    Also which way it faced at any place, before most of its points were taken away."""
    b = bmesh.new()
    for x, y, z, q, *more in balls:
        one = bmesh.new()
        bmesh.ops.create_icosphere(one, subdivisions=3, radius=q)
        one.transform(place((x, y, z), more[1] if len(more) > 1 else (0, 0, 0), more[0] if more else 1))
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
    m.mode, m.voxel_size = "VOXEL", fine
    m = ob.modifiers.new("b", "SMOOTH")
    m.factor, m.iterations = .5, soften
    count = lambda: sum(len(q.vertices) - 2 for q in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
    whole = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    facing = [v.normal.copy() for v in whole.vertices]
    near = kdtree.KDTree(len(facing))
    for v in whole.vertices:
        near.insert(v.co, v.index)
    near.balance()
    light = lambda q: sum((facing[i] / (d + fine * .2) for _, i, d in near.find_n(q, 6)), Vector()).normalized()
    m = ob.modifiers.new("c", "DECIMATE")
    m.ratio = 1
    m.ratio = min(1, tris / max(1, count()))
    m.use_collapse_triangulate = True
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    pts = [v.co.copy() for v in done.vertices]
    faces = [tuple(q.vertices) for q in done.polygons]
    bpy.data.objects.remove(ob)
    for old in (me, done):
        bpy.data.meshes.remove(old)
    if floor is not None:
        for v in pts:
            v.y = max(v.y, floor)
        faces = [q for q in faces if any(pts[i].y > floor + 1e-5 for i in q)]
    return pts, faces, light


def cloud(p, balls, tris, fine=.05, low="#ffc4dc", high="#ffffff", floor=None, mat="cloud", soften=3, fade=None):
    """Cumulus: white where it catches the light, and the colour of the room underneath."""
    pts, faces, light = skin(balls, fine, tris, soften, floor)
    y0, y1 = fade or (min(v.y for v in pts), max(v.y for v in pts))
    cols = [mix(low, high, ease((v.y - y0) / (y1 - y0) * 1.15 + .30 * noise.noise(v * 2.3))) for v in pts]
    return mesh(p, pts, faces, mat, cols=cols, normal=light, soft_to=180)


def heap(x, z, w, h, turn=0, deep=.8, y=0):
    """Balls for a heap of cloud w wide and h high, standing at a place: a big one, its shoulders, and small ones on top."""
    out = []
    c, s = math.cos(turn), math.sin(turn)
    def add(a, up, b, q):
        out.append((x + a * c + b * s, y + up, z - a * s + b * c, q))
    add(0, h * .50, 0, h * .50)
    for side in (-1, 1):
        k = rng.uniform(.62, .82)
        add(side * w * .26, h * .36 * k, rng.uniform(-.1, .1) * h, h * .46 * k)
        add(side * w * .42, h * .22 * k, rng.uniform(-.1, .1) * h, h * .30 * k)
        add(side * w * rng.uniform(.10, .20), h * rng.uniform(.66, .80), rng.uniform(0, .25) * h * deep, h * rng.uniform(.20, .28))
    add(rng.uniform(-.1, .1) * w, h * .42, h * .34 * deep, h * rng.uniform(.26, .34))
    add(rng.uniform(-.25, .25) * w, h * .20, h * .42 * deep, h * rng.uniform(.18, .26))
    return out


def sweep(p, plan, profile, mat, start=0, stop=None, **kw):
    """A moulding round a plan: profile is (into the room, height), drawn upwards. The corners are mitred."""
    n = len(plan)
    pts = []
    for i in range(n):
        a, b, c = plan[i - 1], plan[i], plan[(i + 1) % n]
        n1, n2 = ((-(q[1] - o[1]) / math.dist(o, q), (q[0] - o[0]) / math.dist(o, q)) for o, q in ((a, b), (b, c)))
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        pts += [(b[0] + (n1[0] + n2[0]) / k * out, y, b[1] + (n1[1] + n2[1]) / k * out) for out, y in profile]
    m = len(profile)
    return mesh(p, pts, [(i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + j + 1, i * m + j + 1) for i in range(start, n if stop is None else stop) for j in range(m - 1)], mat, **kw)


def rings(p, rows, mat, m=None, closed=True, cols=None, ends=True, **kw):
    """Skin over a row of loops, each with as many points as the next, going round to the left as seen from where they lead."""
    m = m or Matrix()
    n = len(rows[0])
    pts = [m @ Vector(q) for row in rows for q in row]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rows) - 1) for k in range(n if closed else n - 1)]
    if ends:
        faces += [tuple(range(n))[::-1], tuple((len(rows) - 1) * n + k for k in range(n))]
    return mesh(p, pts, faces, mat, cols=cols, **kw)


def pleated(p, at, wide, tall, colour, pleats=14, button="gold", dish=.35, piping="#ffffff", per=3):
    """A round cushion, gathered to a button."""
    x, y, z = at
    line = [(.80, 0), (.94, .10), (1.0, .32), (1.0, .60), (.94, .82), (.80, .96), (.60, 1.0), (.38, .97), (.18, .84), (.05, 1 - dish)]
    pts, cols, n = [], [], pleats * per
    for j, (q, up) in enumerate(line):
        for k in range(n):
            a = 2 * math.pi * k / n
            deep = abs(math.sin(a * pleats / 2)) ** .6 - .6
            gather = (.030 if j > 1 else .012) * (1.4 - q)
            pts.append((x + math.cos(a) * wide * (q + .018 * deep), y + tall * up + deep * wide * gather * (2.4 if j > 4 else 0), z + math.sin(a) * wide * (q + .018 * deep)))
            cols.append(mix(mix(colour, "#5a3a6a", .22), colour, ease(.45 + deep * 1.2 + (.3 if j < 7 else -.1))))
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(line) - 1) for k in range(n)]
    faces += [tuple((len(line) - 1) * n + k for k in range(n))[::-1], tuple(range(n))]
    mesh(p, pts, faces, "cotton", cols=cols)
    hoop(p, (x, y + tall * .46, z), wide * 1.012, .008, "cotton", 32, seg=5, colour=piping)
    p.ball(wide * .085, (x, y + tall * (1 - dish) + wide * .02, z), button, (1, .6, 1), 12)


def star(p, at, rot, rad, mat, fat=.30, colour=None, fine=False):
    """A stuffed star, one point up, facing +z: fat is half its thickness for its size."""
    m = place(at, rot)
    line = []
    for k in range(5):
        a = math.pi / 2 + k * 2 * math.pi / 5
        line += [(a - .62, .535), *([(a - .30, .70)] if fine else []), (a - .085, .945), (a, .995), (a + .085, .945), *([(a + .30, .70)] if fine else [])]
    n = len(line)
    ts = (1, .94, .80, .58, .30) if fine else (1, .86, .52)
    pts, cols, faces = [], [], []
    for side in (1, -1):
        base = len(pts)
        for t in (*ts, 0):
            for a, q in (line if t else line[:1]):
                h = rad * fat * (1 - t ** 2.2) ** .55 * (1 - .10 * (q > .9))
                pts.append(m @ Vector((math.cos(a) * q * rad * t, math.sin(a) * q * rad * t, side * h)))
                cols.append(mix(mix(colour or "#ffffff", "#6a4a80", .22), colour or "#ffffff", ease(1.5 - t * 1.4)))
        for j in range(len(ts)):
            for k in range(n):
                o, i = base + j * n, base + (j + 1) * n
                q = (o + k, o + (k + 1) % n, i) if j == len(ts) - 1 else (o + k, o + (k + 1) % n, i + (k + 1) % n, i + k)
                faces.append(q if side > 0 else q[::-1])
    return mesh(p, pts, faces, mat, cols=cols if colour else None)


def hoop(p, at, wide, thick, mat, around=40, rot=(0, 0, 0), seg=6, **kw):
    """A ring lying flat."""
    m = place(at, rot)
    turns = [[(math.cos(a) * (wide + math.cos(b) * thick), math.sin(b) * thick, math.sin(a) * (wide + math.cos(b) * thick)) for b in (2 * math.pi * k / seg for k in range(seg))] for a in (2 * math.pi * i / around for i in range(around))]
    pts = [m @ Vector(q) for row in turns for q in row]
    faces = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) % around * seg + (k + 1) % seg, (i + 1) % around * seg + k) for i in range(around) for k in range(seg)]
    return mesh(p, pts, faces, mat, **kw)


def pillow(p, m, w, h, fat, colour, piping="#ffffff", nu=12, nv=9):
    """Fuller in the middle, with ears at its corners, creases that run out to them, and a cord round the seam."""
    def edge(a, b):
        """Where the seam runs: in at the middle of each side."""
        return Vector((a * w / 2 * (1 - .07 * (1 - b * b)), b * h / 2 * (1 - .09 * (1 - a * a)), 0))
    pts, cols, faces = [], [], []
    for side in (1, -1):
        base = len(pts)
        for j in range(nv + 1):
            for i in range(nu + 1):
                a, b = (math.sin((q - .5) * math.pi * .94) / math.sin(.5 * math.pi * .94) for q in (i / nu, j / nv))
                full = ((1 - a * a) * (1 - b * b)) ** .42
                crease = .07 * math.sin(math.atan2(b * h, a * w) * 9 + side) * (abs(a * b)) ** .8 * full
                pts.append(m @ (edge(a, b) + Vector((0, 0, side * fat / 2 * (full + crease)))))
                cols.append(mix(mix(colour, "#6a4a80", .25), colour, ease(full * 1.3 - .05 + crease * 6)))
        w_ = nu + 1
        for j in range(nv):
            for i in range(nu):
                q = (base + j * w_ + i, base + j * w_ + i + 1, base + (j + 1) * w_ + i + 1, base + (j + 1) * w_ + i)
                faces.append(q if side > 0 else q[::-1])
    mesh(p, pts, faces, "cotton", cols=cols)
    line = [edge(-1 + 2 * k / 10, -1) for k in range(10)] + [edge(1, -1 + 2 * k / 8) for k in range(8)] + [edge(1 - 2 * k / 10, 1) for k in range(10)] + [edge(-1, 1 - 2 * k / 8) for k in range(9)]
    p.tube([m @ v for v in line], .007, "cotton", seg=6, caps=False, colour=piping)


# Rabbits: one skin each, made once in each pose and stamped out in whatever colour. A metre and a third to the tips of the ears, facing +z.
SITTING = [(0, .34, -.05, 1, (.30, .33, .28)), (0, .20, -.10, 1, (.33, .20, .31)), (0, .47, .05, 1, (.205, .25, .19)), (0, .80, .10, 1, (.245, .215, .225)), (0, .735, .255, 1, (.115, .085, .085)),
           *[q for s in (-1, 1) for q in ((s * .235, .17, .04, 1, (.13, .17, .21)), (s * .20, .055, .24, 1, (.08, .055, .16)), (s * .095, .24, .215, 1, (.062, .22, .068), (8, 0, 0)), (s * .10, .045, .28, 1, (.062, .045, .085)),
                                          (s * .105, .755, .19, 1, (.115, .10, .11)))]]
EARS = {"up": [(s * .105, 1.10, .035, 1, (.078, .27, .042), (-7, 0, -s * 9)) for s in (-1, 1)],
        "one": [(-.105, 1.10, .035, 1, (.078, .27, .042), (-7, 0, 9)), (.115, 1.02, .035, 1, (.075, .17, .042), (-6, 0, -14)), (.215, 1.07, .075, 1, (.072, .15, .040), (24, 0, -112))],
        "lop": [(s * .235, .80, .03, 1, (.045, .23, .085), (-4, 0, s * 13)) for s in (-1, 1)] + [(s * .16, .96, .04, 1, (.09, .06, .06), (0, 0, -s * 30)) for s in (-1, 1)]}
LYING = [(0, .22, -.12, 1, (.25, .22, .37)), (0, .17, .14, 1, (.18, .16, .19)), (0, .22, -.30, 1, (.27, .21, .22)), (0, .24, .12, 1, (.20, .20, .19)), (0, .42, .30, 1, (.225, .195, .21)), (0, .365, .445, 1, (.105, .078, .078)),
         *[q for s in (-1, 1) for q in ((s * .10, .385, .385, 1, (.105, .092, .10)), (s * .19, .13, -.24, 1, (.12, .13, .20)), (s * .105, .075, .30, 1, (.062, .062, .17)), (s * .10, .575, .05, 1, (.072, .042, .25), (24, s * 10, 0)))]]
stamped = {}


def rabbit(p, at, yaw, s, colour, pose="up", tris=1000, bow=None):
    small = tris < 900
    m = place(at, (0, yaw, 0), s)
    lying = pose == "lying"
    head = Vector((0, .42, .30)) if lying else Vector((0, .80, .10))
    if (pose, tris) not in stamped:
        balls = LYING if lying else SITTING + EARS[pose]
        pts, faces, light = skin(balls, .021, tris, 5, 0)
        stamped[pose, tris] = pts, faces, light, [noise.noise(v * 5) for v in pts]
    pts, faces, light, spots = stamped[pose, tris]
    belly = mix(colour, "#ffffff", .65)
    cols = []
    for v, n in zip(pts, spots):
        c = mix(colour, "#8a6aa0", .10 + .06 * n)
        c = mix(c, belly, ease((v.z - .16) * 6) * ease((.62 - v.y) * 5) if not lying else 0)
        muzzle = (v - head - Vector((0, -.06, .165))).length
        c = mix(c, "#ffffff", ease((.15 - muzzle) * 9) * .8)
        cheek = min((v - head - Vector((q * .165, -.055, .135))).length for q in (-1, 1))
        c = mix(c, "#ff8fb0", ease((.075 - cheek) * 20) * .75)
        cols.append(c)
    p.smooth_angle, back = 80, m.inverted()
    mesh(p, [m @ v for v in pts], faces, "plush", cols=cols, normal=lambda q: m.to_3x3() @ light(back @ q), soft_to=180)
    turn = lambda rot: (m.to_3x3().normalized().to_4x4() @ rotation(rot))
    def bit(c, size, mat, rot=(0, 0, 0), seg=10, **kw):
        seg = 8 if small else seg
        q = Matrix.Translation(m @ Vector(c)) @ turn(rot) @ Matrix.Diagonal((*(v * s for v in size), 1))
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(4, seg // 2 + 1), radius=1)
        b.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
        p._take(b, mat, q, **kw)
    x, y, z = head
    for q in (-1, 1):
        bit((q * .125, y + .035, z + .178), (.030, .036, .020), "ink", (0, q * 32, 0), 12)
        if not small:
            bit((q * .125 + .010, y + .050, z + .1965), (.0085, .0085, .005), "white", seg=8)
    bit((0, y - .020, z + .237), (.023, .015, .014), "ceri_pink")
    low = z + .238
    for q in (-1, 1):
        p.tube([m @ Vector(v) for v in ((0, y - .032, low), (q * .012, y - .060, low + .003), (q * .036, y - .066, low - .004))], .0038 * s, "ink", seg=3 if small else 5, caps=False)
    if pose in ("up", "one"):
        for q in ((-1, 1) if pose == "up" else (-1,)):
            bit((q * .108, 1.105, .068), (.046, .205, .016), "ceri_pink", (-7, 0, -q * 9))
        if pose == "one":
            bit((.225, 1.055, .108), (.042, .11, .014), "ceri_pink", (24, 0, -112))
    if lying:
        for q in (-1, 1):
            bit((q * .103, .605, .058), (.040, .014, .18), "ceri_pink", (24, q * 10, 0))
    bit((0, .20, -.50) if lying else (0, .17, -.41), (.095, .095, .085), "plush", colour="#ffffff")
    if bow:
        # Tied at the neck.
        for q in (-1, 1):
            knot(p, m @ Matrix.Translation((0, .585, .262)), q, .15, .055, bow)
        bit((0, .585, .275), (.028, .034, .024), "cotton", colour=bow)
    return p


def knot(p, m, side, long, high, colour, mat="cotton"):
    """One loop of a bow, out along x and back behind, gathered where it is tied."""
    nu, nv = 14, 6
    pts, cols, faces = [], [], []
    for i in range(nu + 1):
        u = i / nu
        out = math.sin(math.pi * u) ** .8
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            fold = math.sin(v * 7) * (1 - out) * .22 + .10 * math.sin(v * 5 + 1) * out
            pts.append(m @ Vector((side * (long * out + .004), high * v * (.34 + .66 * out ** .7) + high * .16 * out, long * (.30 * math.cos(math.pi * u) * (.25 + .75 * out) + fold * .30))))
            cols.append(mix(mix(colour, "#6a2a5a", .30), colour, ease(.35 + out * .8 + fold)))
    for i in range(nu):
        for j in range(nv):
            q = (i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1)
            faces += [q if side > 0 else q[::-1]]
    if mat != "ribbon":
        # Cloth with a front and a back.
        faces += [q[::-1] for q in faces]
        pts, faces = pts + [v + Vector((0, 0, 0)) for v in pts], [tuple(i for i in q) if k < nu * nv else tuple(i + (nu + 1) * (nv + 1) for i in q) for k, q in enumerate(faces)]
        cols = cols * 2
    return mesh(p, pts, faces, mat, cols=cols)


def crescent(p, m, wide, fat, start, stop, mat="moon_glow", along_=44, round_=18, deep=.80):
    """A moon with two horns, going anticlockwise from one angle to the other. Returns where its middle line runs, and how thick it is."""
    line = []
    for i in range(along_ + 1):
        t = i / along_
        a = math.radians(start + (stop - start) * t)
        line.append((a, fat * max(0, math.sin(math.pi * t)) ** .85))
    pts, uvs = [], []
    for a, q in line:
        for k in range(round_ + 1):
            b = 2 * math.pi * k / round_
            out = wide + math.cos(b) * q
            pts.append(m @ Vector((math.cos(a) * out, math.sin(a) * out, math.sin(b) * q * deep)))
            uvs.append((a * wide / 1.1 * (1 if wide > .5 else 3), b * fat * .9 / 1.1 * (1 if wide > .5 else 3)))
    w = round_ + 1
    faces = [(i * w + k + 1, i * w + k, (i + 1) * w + k, (i + 1) * w + k + 1) for i in range(along_) for k in range(round_)]
    mesh(p, pts, faces, mat, uvs)
    return line


def slivers(p, at, spread, count, mat, own, size=.05, thick=.004, **kw):
    """Bits of it, lying where they fell. spread is how far, x and z."""
    for _ in range(count):
        s, a = size * own.uniform(.45, 1.2), own.uniform(0, 6)
        o = [(math.cos(a + t) * s * own.uniform(.5, 1), math.sin(a + t) * s * own.uniform(.35, .8)) for t in (0, 1.9, 3.9)]
        p.prism(o, thick, (at[0] + own.uniform(-1, 1) * spread[0], at[1] + .0005, at[2] + own.uniform(-1, 1) * spread[1]), mat, (own.uniform(0, 1.5), 0, own.uniform(0, 1.5)), **kw)


# -- the room --------------------------------------------------------------------------------------------------------

C = (0, 4.7)
R = 4.75
N = 18
a0 = -90 - 360 / N / 2
pt = lambda i, rad=R: (C[0] + math.cos(math.radians(a0 + 360 * i / N)) * rad, C[1] + math.sin(math.radians(a0 + 360 * i / N)) * rad)
plan = [pt(i) for i in range(N)]
plan[0], plan[1] = (-1.35, 0), (1.35, 0)
plan[17], plan[2] = (-2.55, 1.05), (2.55, 1.05)
H = lambda x, z: 3.42
shell(r, plan, H, "pink_wall", "cloud_floor", "pink_wall", {}, ceiling=False)
next(p for p in r.parts if p.name == "floor").rig["trace"] = dict(feet=True, regrow=14)
r.doorframe("moonstone", "gold")


def to_wall(a):
    """How far the wall is from the middle, that way."""
    dx, dz = math.cos(a), math.sin(a)
    for i in range(N):
        (x0, z0), (x1, z1) = plan[i], plan[(i + 1) % N]
        ex, ez = x1 - x0, z1 - z0
        det = dx * ez - dz * ex
        if abs(det) > 1e-9:
            s, k = ((x0 - C[0]) * ez - (z0 - C[1]) * ex) / det, ((x0 - C[0]) * dz - (z0 - C[1]) * dx) / det
            if s > 0 and -1e-6 <= k <= 1 + 1e-6:
                return s
    return R


VANITY, BED = 15, (-2.05, 6.0)
# Clouds up to about the knee, where a skirting board would have been, and paper ones on the wall behind them.
low = r.part("cloud_skirting", solid=True, lm=0)
for i in range(2, N - 1):
    a, b = plan[i], plan[i + 1]
    n = math.dist(a, b)
    balls = []
    for k in range(3):
        x, z, yaw = along(a, b, n * (k + .5) / 3 + rng.uniform(-.08, .08), .13)
        tall = rng.uniform(.26, .40) if i == VANITY else rng.uniform(.34, .70) * (1.12 if k == 1 else .9)
        if i == VANITY and k != 1:
            tall *= .8
        balls += heap(x, z, n / 3 * 1.65, tall, math.radians(yaw), .55)
    cloud(low, balls, 1900, .040, ("#ffc4dc", "#dcc8ff", "#ffd0dc")[i % 3], floor=0)
cut = r.part("paper_clouds")
for layer, (top, colour, out) in enumerate(((1.22, "#f3b4d2", .012), (.92, "#d9c2f6", .026))):
    for i in range(1, N):
        a, b = plan[i], plan[(i + 1) % N]
        n = math.dist(a, b)
        x0, z0, yaw = along(a, b, 0)
        # Three or four humps to a wall, that meet the next wall's at the same height.
        humps, line = 3 + (i + layer) % 2, []
        edges_ = [0, *sorted((k + rng.uniform(-.14, .14)) / humps * n for k in range(1, humps)), n]
        for s0, s1 in zip(edges_, edges_[1:]):
            crown = rng.uniform(.12, .30)
            for k in range(9):
                q = k / 9
                line.append((s0 + (s1 - s0) * (.5 - .5 * math.cos(math.pi * q)), top + crown * math.sin(math.pi * q)))
        line.append((n, top))
        if i in (1, N - 1):
            # By the door they come down to the floor.
            line = [(s, .02 + (y - .02) * math.sqrt(1 - max(0, 1 - (s if i == 1 else n - s) / (.42 + .10 * layer)) ** 2.2)) for s, y in line]
        # The face of it, and the edge along the top: the back is against the wall.
        m, k = place((x0, 0, z0), (0, yaw, 0)), len(line)
        pts = [m @ Vector(q) for q in ([(s, .02, out) for s, y in line] + [(s, y, out) for s, y in line] * 2 + [(s, y, 0) for s, y in line])]
        up = (m @ Vector((1, 0, 0)) - m @ Vector((0, 0, 0))).cross(Vector((0, 1, 0))).dot(m @ Vector((0, 0, 1)) - m @ Vector((0, 0, 0))) > 0
        faces = [q for i in range(k - 1) for q in ((i, i + 1, k + i + 1, k + i), (2 * k + i, 2 * k + i + 1, 3 * k + i + 1, 3 * k + i))]
        mesh(cut, pts, faces if up else [q[::-1] for q in faces], "cotton", cols=[rgb(colour)] * len(pts), smooth=False)

# A cornice with a scalloped valance under it, and above it nothing but a little glass, and sky.
rim = r.part("rim")
sweep(rim, plan, [(-.02, 3.375), (.035, 3.375), (.05, 3.395), (.05, 3.415), (.085, 3.43), (.125, 3.455), (.145, 3.49), (.14, 3.52), (.115, 3.54), (.06, 3.545), (-.22, 3.545), (-.22, 3.36)], "moonstone")
sweep(rim, plan, [(.045, 3.392), (.066, 3.397), (.066, 3.415), (.045, 3.42)], "gold")
for i in range(1, N):
    a, b = plan[i], plan[(i + 1) % N]
    n = math.dist(a, b)
    x0, z0, yaw = along(a, b, 0)
    many = max(2, round(n / .42))
    for k in range(many):
        s0, s1 = n * k / many + .006, n * (k + 1) / many - .006
        mid, half = (s0 + s1) / 2, (s1 - s0) / 2
        drop = .27 + .02 * ((i + k) % 2)
        line = [(mid + half * math.cos(q), 3.385 - .10 - (drop - .10) * math.sin(q)) for q in (math.pi * j / 8 for j in range(9))]
        rim.plate([(s1, 3.385), *line, (s0, 3.385)], .016, (x0, 0, z0), "cotton", (0, yaw, 0), colour=("#ffb3cb", "#fff3e0", "#d3c0f6")[(i * 2 + k) % 3])
        x, z, _ = along(a, b, mid, .012)
        rim.lathe([(0, -.021), (.0155, -.007), (.0140, .009), (0, .021)], (x, 3.385 - drop - .012, z), "gold", 7)


mix_ = lambda a, b, t: a + (b - a) * t


def dome(a, t):
    q = (mix_(to_wall(a) + .02, 4.68, ease(t * 2.4))) * math.cos(t)
    return Vector((C[0] + math.cos(a) * q, 3.50 + 2.95 * math.sin(t), C[1] + math.sin(a) * q))


HOOPS = (.42, .86, 1.23)
CROWN = 1.44
ribs = r.part("ribs")
for i in range(9):
    a = math.radians(a0 + 40 * i + 10)
    ribs.tube([dome(a, t / 11 * CROWN) for t in range(12)], .040, "moonstone", seg=8)
    foot = dome(a, 0)
    ribs.lathe([(.085, 0), (.09, .02), (.062, .05), (.066, .075), (.045, .10)], (foot.x, 3.535, foot.z), "gold", 14, caps=False)
for t in HOOPS:
    line = [dome(2 * math.pi * k / 45, t) for k in range(46)]
    ribs.tube(line, .017, "gold", seg=6, caps=False)
top = dome(0, CROWN).y
wide = max((dome(k * .7, CROWN) - Vector((C[0], top, C[1]))).length for k in range(9))
ribs.lathe([(0, -.05), (.10, -.045), (.13, -.02), (wide - .06, -.05), (wide + .03, -.035), (wide + .05, 0), (wide + .02, .035), (.2, .10), (0, .12)], (C[0], top, C[1]), "gold", 36, uv="box")
star(ribs, (C[0], top - .17, C[1]), (0, 20, 0), .16, "star_glow")
gd = r.part("dome_glass", loose=True, lm=0, thin=True)
gd.sheet(lambda u, v: dome(-2 * math.pi * u, v * CROWN) - Vector((0, .01, 0)), 36, 8, "dome_glass")

# What the skylight is for.
E = (5.5, 24, 22.5)
ea = r.part("earth", E, loose=True, lm=0, floats=True)
def lonlat(c):
    d = Vector(c).normalized()
    look = Vector((E[0], E[1] - 1.6, E[2] - 4)).normalized()
    side = Vector((0, 1, 0)).cross(look).normalized()
    up = look.cross(side)
    # It leans over, as it does.
    lean = math.radians(-20)
    side, up = side * math.cos(lean) + up * math.sin(lean), up * math.cos(lean) - side * math.sin(lean)
    x, y, z = d.dot(side), d.dot(up), -d.dot(look)
    mid = math.radians(FACING[1])
    y, z = y * math.cos(mid) + z * math.sin(mid), z * math.cos(mid) - y * math.sin(mid)
    return (FACING[0] + math.degrees(math.atan2(x, z)) + 180) / 360, .5 + math.asin(max(-1, min(1, y))) / math.pi
ea.ball(7.2, (0, 0, 0), "earth", seg=48, uv_all=lonlat)
r.sky(46, "sky_dream", .8, (0, -5, 5))
# Weather, over the top of the wall.
banks = r.part("cloud_banks", lm=0, floats=True)
for i, (deg, d, y, w) in enumerate(((78, 17, 7.6, 7), (118, 19, 9.6, 6), (158, 16, 7.4, 7.5), (205, 18, 9.0, 6), (250, 17, 7.6, 7), (300, 19, 9.2, 6.5), (345, 16, 7.4, 7), (32, 20, 8.4, 6))):
    a = math.radians(deg)
    balls = heap(math.cos(a) * d, C[1] + math.sin(a) * d, w, w * .34, math.pi / 2 - a, .8, y)
    cloud(banks, balls, 380, .22, ("#d89ac8", "#b49ae0", "#e8a6c4")[i % 3], "#ffdcec", mat="cloud_far")

# -- the bed is a cloud that agreed to it ---------------------------------------------------------------------------------

bx, bz = BED
bed = r.part("cloud_bed", (bx, 0, bz), (0, 128, 0), solid=True, lm=0, smooth_angle=70)
balls = [(0, .10, 0, .5, (1.7, .4, 2.1))]
for i in range(20):
    a = i / 20 * 6.283
    s = .27 + .06 * math.sin(i * 2.7)
    balls.append((math.cos(a) * .95, .17 + .03 * math.sin(i * 1.9), math.sin(a) * 1.12, s))
    if i % 2:
        balls.append((math.cos(a) * 1.07, .30 + .05 * math.sin(i * 4.1), math.sin(a) * 1.25, s * .52))
for x, y, z, s in ((-.78, .68, -1.16, .36), (-.36, .92, -1.22, .42), (.18, 1.02, -1.24, .46), (.68, .80, -1.18, .38), (-1.02, .44, -1.0, .30), (1.0, .46, -1.0, .31), (-.62, 1.18, -1.22, .22), (-.05, 1.38, -1.26, .25), (.50, 1.28, -1.24, .24), (.94, 1.02, -1.18, .20), (-1.0, .92, -1.14, .20), (.24, 1.50, -1.28, .15)):
    balls.append((x, y, z, s, (1, 1, .74)))
cloud(bed, balls, 4200, .045, "#ffb6d2", floor=0, fade=(-.05, 1.0))
TOP, HX, HEAD, FOOT = .565, .775, -.955, 1.005
bed.box((HX * 2, .26, FOOT - HEAD), (0, TOP - .13, (HEAD + FOOT) / 2), "cotton", bevel=.07, segments=4, colour="#fff3e2")


def over(a, b, off):
    """A place on cloth laid over the mattress, off the surface by so much: it goes over the edge and hangs."""
    core = .10
    cx, cz = max(-HX + core, min(HX - core, a)), min(FOOT - core, b)
    d = math.hypot(a - cx, b - cz)
    if d < 1e-6:
        return Vector((a, TOP + off, b))
    ux, uz, e = (a - cx) / d, (b - cz) / d, .10
    s = max(0, d - core + e * .4)
    if s <= 0:
        return Vector((a, TOP + off, b))
    turn = min(math.pi / 2, s / e)
    out = core - e * .4 + (e + off) * math.sin(turn) + .10 * max(0, s - e * 1.57)
    y = TOP - e + (e + off) * math.cos(turn) - max(0, s - e * 1.571)
    return Vector((cx + ux * out, y, cz + uz * out))


def quilt(a, b):
    """Puffed between the stitching, which runs in diamonds, and slept in."""
    c = .335
    b_ = (b - 1.275) * .9
    puff = abs(math.sin(math.pi * (a + b_) / c) * math.sin(math.pi * (a - b_) / c)) ** .5
    slept = noise.noise(Vector((a * 1.7, b * 2.6, 4))) * .030 + .014 * math.sin(a * 6 + 5 * b + 2 * noise.noise(Vector((a * 2, b * 2, 1)))) * ease(1.2 - abs(a))
    return .016 + .036 * puff + slept, puff


# The weave of the mesh is that of the stitching, so that the creases are true.
FINE = 12
unit = .335 / FINE
nu, nv = 76, 50
hang = nu / 2 * unit - HX + .10
pts, cols = [], []
for i in range(nu + 1):
    for j in range(nv + 1):
        a, b = (i - nu / 2) * unit, 1.275 - (nv - j) * unit / .9
        fat, puff = quilt(a, b)
        # Its corners are round, or they would hang to the floor.
        da, db = a - max(-HX + .10, min(HX - .10, a)), b - min(FOOT - .10, b)
        k = min(1, hang / max(1e-6, math.hypot(da, db)))
        pts.append(over(a - da * (1 - k), b - db * (1 - k), max(.006, fat)))
        cols.append(mix("#e0608e", "#ff9dbb", ease(puff * 1.2 - .05)))
w = nv + 1
faces = []
for i in range(nu):
    for j in range(nv):
        q = (i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j)
        # Cut across the way that a line of stitching goes, if one does.
        u, v = i - nu // 2, j - nv
        faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if (u - v) % FINE == 0 or ((u + v + 1) % FINE != 0 and (i + j) % 2) else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
mesh(bed, pts, faces, "cotton", cols=cols)
# The top of it turned down, with its lining showing and a scalloped hem.
turn_ = [(-.20, .004), (-.275, .010), (-.315, .028), (-.325, .052), (-.300, .076), (-.24, .088), (-.16, .092), (-.08, .090), (-.02, .082), (0, .062), (-.02, .046)]
pts, cols = [], []
for i in range(49):
    a = -.99 + 1.98 * i / 48
    soft = .010 * math.sin(a * 11) + .012 * noise.noise(Vector((a * 3, 7, 0)))
    for j, (b, off) in enumerate(turn_):
        hem = .022 * abs(math.sin(a * 26)) if 7 <= j <= 9 else 0
        pts.append(over(a, b + hem + soft * .8, off + soft * (j > 2)))
        cols.append(mix("#fff6e6", "#ffd9e6", ease(abs(j - 4) / 6)))
w = len(turn_)
mesh(bed, pts, [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(48) for j in range(w - 1)], "cotton", cols=cols)
for x, c, yaw, roll, y in ((-.40, "#cdb8f2", 9, 3, .775), (.38, "#b9efdd", -8, -3, .775)):
    pillow(bed, place((x, y, -.745), (-30, yaw, roll)), .70, .45, .24, c)
star(bed, (-.05, .740, -.560), (-39, 0, 8), .25, "cotton", .36, "#ffe9b8", True)
bm_ = place((bx, 0, bz), (0, 128, 0))
for x in (-.38, .38):
    r.spot("seat", tuple(bm_ @ Vector((x, .62, -.1))), (0, 128, 0), name="cloud_bed", lie=True, text="Lie in the cloud")
for x, z, yaw, s, c, pose, bow in ((.50, -.20, -30, .33, "#fffaf4", "one", "#ff91af"), (-.64, -.18, 26, .27, "#ffd3e2", "lop", None)):
    p = bm_ @ Vector((x, TOP + .094, z))
    b = r.part("plush", tuple(p), (0, 128 + yaw, 0), grab=dict(name="Usagi", free=True, mass=.3, sounds=["cloth_0"]), touch=dict(sounds=["squeak"], volume=.35, burst="notes", count=2))
    rabbit(b, (0, 0, 0), 0, s, c, pose, 1500, bow)

# -- a moon to sit in -------------------------------------------------------------------------------------------------------

way = math.radians(30)          # one of the ribs goes this way, and it hangs from that
t = math.acos(2.46 / (to_wall(way) + .02))
hook = dome(way, t) - Vector((0, .045, 0))
MOON = 1.507 - hook.y
m0 = r.part("moon_swing", tuple(hook), (0, 205, 0), turned=True, swing=dict(sounds=["creak_1"], volume=.12, stiffness=5, damping=.3, push=8, limit=14, size=[1.7, 1.2, .6], at_local=[0, MOON - .35, 0]))
line = crescent(m0, place((0, MOON, 0)), .92, .25, -154, 86)
hoop(m0, (0, .022, 0), .045, .009, "gold", 20, (90, 65, 0))
spot = lambda i: Vector((math.cos(line[i][0]) * .92, MOON + math.sin(line[i][0]) * .92, 0))
for i in (2, -3):
    at = spot(i)
    q = line[i][1]
    # A cuff round each horn, with an eye for the cord.
    next_ = spot(i + 1) - spot(i - 1)
    tilt = math.degrees(math.atan2(-next_.x, next_.y))
    m0.lathe([(q * 1.02, -.030), (q * 1.12 + .004, -.026), (q * 1.12 + .004, .026), (q * 1.02, .030)], tuple(at), "gold", 20, (0, 0, tilt), caps=False, scale=(1, 1, .84))
    eye = at + (Vector((0, 0, 0)) - at).normalized() * (q + .030)
    hoop(m0, tuple(eye), .020, .006, "gold", 14, (90, 0, 0), 6)
    a, b = Vector((0, -.018, 0)), eye + (Vector((0, 0, 0)) - eye).normalized() * .016
    m0.tube([a + (b - a) * k / 12 for k in range(13)], .009, "cotton", seg=8, caps=False, colour="#fff3e0")
# Something soft to sit on, shaped to the inside of it.
rows, cols = [], []
for i in range(31):
    k = .5 - .5 * math.cos(math.pi * i / 30) if i in (0, 1, 2, 28, 29, 30) else i / 30
    a = math.radians(-128 + 72 * k)
    part_ = (math.degrees(a) + 154) / 240
    inner = .92 - .25 * math.sin(math.pi * part_) ** .85
    end = max(.02, 1 - abs(2 * k - 1) ** 14) ** .5
    pad = abs(math.sin(math.pi * 4 * k)) ** .5 if .02 < k < .98 else 0
    row = []
    tint = []
    for j in range(14):
        b = 2 * math.pi * j / 14
        fat = lambda q: math.copysign(abs(q) ** .75, q)
        up = fat(math.sin(b))
        out = inner - .030 * end - up * (.030 + .034 * pad * (up > 0)) * end
        row.append((math.cos(a) * out, MOON + math.sin(a) * out, fat(math.cos(b)) * (.180 + .022 * pad) * (.75 + .25 * end)))
        tint.append(mix("#c94f80", "#ff9dbb", ease(.25 + .75 * pad + .25 * up)))
    rows.append(row[::-1])
    cols += tint[::-1]
rings(m0, rows, "cotton", cols=cols)
for k in (.25, .5, .75):
    a = math.radians(-128 + 72 * k)
    inner = .92 - .25 * math.sin(math.pi * (math.degrees(a) + 154) / 240) ** .85 - .060
    m0.ball(.016, (math.cos(a) * inner, MOON + math.sin(a) * inner, 0), "gold", seg=10)
tip = spot(-3)
for i, (x, drop) in enumerate(((0, .34), (.13, .20))):
    at = spot(-5 - 3 * i)
    at.y -= line[-5 - 3 * i][1] * .8
    m0.tube([at, at - Vector((0, drop, 0))], .0025, "gold", seg=5, caps=False)
    star(m0, tuple(at - Vector((0, drop + .055, 0))), (0, 25 * i, 8), .070, "star_glow")
sx, sz = hook.x, hook.z
r.spot("seat", (sx, .92, sz), (0, 205, 0), name="moon_swing", on="moon_swing", text="Sit in the moon")
r.light((sx - .05, 1.7, sz - .5), "#ffe2b0", 1.8, 5, bulb=.3)
r.spot("glow", (sx - .15, 1.8, sz - .5), colour="#ffe2b0", power=1.6, reach=3.6, bulb=.3)

# Stars on strings, tied to the hoops. Each has a note.
for i, (ring, deg, end) in enumerate(((2, 20, 2.62), (2, 110, 2.36), (2, 205, 2.52), (2, 290, 2.74), (1, -62, 2.50), (1, -8, 2.38), (1, 72, 2.44), (1, 100, 2.85), (1, 140, 2.60), (1, 188, 2.40), (1, 236, 2.70), (0, 128, 2.62), (0, 222, 2.72))):
    top = dome(math.radians(deg), HOOPS[ring])
    s = r.part("star", tuple(top), swing=dict(sounds=[f"chime_{i % 6}"], volume=.45, stiffness=14, damping=.9, push=18, limit=18, burst="stars", count=5, margin=.05), lm=0, thin=True)
    size = rng.uniform(.09, .15)
    drop = top.y - end
    hoop(s, (0, 0, 0), .020, .0035, "gold", 12, (0, math.degrees(-math.radians(deg)), 90), 5)
    s.tube([(0, -.018, 0), (0, -drop + size * .9, 0)], .0025, "gold", seg=5, caps=False)
    lit = ("star_glow", None, "star_glow", None)[i % 4]
    star(s, (0, -drop, 0), (0, rng.uniform(0, 180), rng.uniform(-10, 10)), size, lit or "cotton", colour=None if lit else ("#ff91af", "#cdb8f2")[i // 2 % 2])

# Fairy lights round the rim, on one switch.
ff = r.part("fairy_lights", (0, 0, 0), lamp=dict(bulb="fairy", handle=.12, notap=True, light=dict(colour="#ffb8d8", power=5, reach=8, at=[0, 3.0, 4.7], bulb=.4)))
for i in range(1, N):
    a, b = plan[i], plan[(i + 1) % N]
    n = math.dist(a, b)
    P = lambda t: (lambda q: Vector((q[0], 2.985 - .15 * math.sin(math.pi * t) - .015 * math.sin(3 * math.pi * t), q[1])))(along(a, b, n * (.012 + .976 * t), .055))
    ff.tube([P(k / 10) for k in range(11)], .0035, "gold", seg=4, caps=False)
    for t in ((0, 1) if i in (1, N - 1) else (0,)):
        # A peg to hang it from.
        x, z, yaw = along(a, b, n * (.012 + .976 * t), 0)
        ff.lathe([(.020, 0), (.022, .010), (.009, .016), (.008, .060), (.013, .064), (.011, .074), (0, .076)], (x, 2.985, z), "gold", 10, (90, yaw, 0), caps=False)
    for k in range(4):
        q = P((k + .5) / 4)
        ff.lathe([(.0085, -.006), (.0095, .012), (0, .019)], (q.x, q.y - .018, q.z), "gold", 6, caps=False)
        ff.lathe([(0, -.050), (.0115, -.045), (.0178, -.030), (.0155, -.015), (.0080, -.001)], (q.x, q.y - .018, q.z), "fairy", 6, caps=False)
r.light((0, 3.1, 4.7), "#ffdbe6", 4.2, 9, bulb=.6)
r.light((-2.4, 2.0, 3.0), "#e8c8ff", 2.5, 7, bulb=.5)

# -- a dressing table ----------------------------------------------------------------------------------------------------------

vx, vz, vy = along(plan[VANITY], plan[VANITY + 1], math.dist(plan[VANITY], plan[VANITY + 1]) / 2, .56)
va = r.part("vanity", (vx, 0, vz), (0, vy, 0), solid=True)
def bowed(w, d, n=28):
    """The outline of the top from the front: straight at the back, and out and in again along the front."""
    front = [(w / 2 * (1 - 2 * k / n), d / 2 - .035 * math.cos(2 * math.pi * k / n) + .010) for k in range(n + 1)]
    return [(-w / 2, -d / 2), (w / 2, -d / 2), *front]
def slab(p, w, d, steps, mat):
    """An outline carried up through steps of (how much smaller, height)."""
    n = len(bowed(w, d))
    pts = [(x, y, z) for q, y in steps for x, z in bowed(w - 2 * q, d - 2 * q)]
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(steps) - 1) for k in range(n)]
    faces += [tuple(range(n)), tuple((len(steps) - 1) * n + k for k in range(n))[::-1]]
    mesh(p, pts, faces, mat, cols=[rgb("#f3e4f4")] * len(pts))
slab(va, 1.18, .50, [(.045, .715), (.030, .722), (.022, .736), (.004, .742), (0, .750), (0, .760), (.006, .768), (.014, .770)], "icing")
slab(va, 1.06, .40, [(0, .585), (0, .72)], "icing")
sweep_ = [(x, .592, z + .004) for x, z in bowed(1.06, .40)[2:]]
va.tube(sweep_, .007, "gold", seg=6)
for k, (x, w) in enumerate(((-.345, .30), (0, .34), (.345, .30))):
    # Drawers, each with a panel and a knob.
    front = lambda q: .2 - .035 * math.cos(2 * math.pi * (.5 - q / 1.06)) + .010
    pts = []
    for inset, out in ((0, -.004), (0, .010), (.006, .014), (.022, .014), (.028, .009)):
        for u, v in [(-1 + 2 * j / 6, -1) for j in range(6)] + [(1, -1), (1, 1)] + [(1 - 2 * j / 6, 1) for j in range(1, 6)] + [(-1, 1)]:
            q = x + u * (w / 2 - inset)
            pts.append((q, .655 + v * (.047 - inset), front(q) + out))
    n = len(pts) // 5
    mesh(va, pts, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(4) for i in range(n)] + [tuple(4 * n + i for i in range(n))], "icing", cols=[rgb("#ffb9d0")] * len(pts))
    va.lathe([(.007, 0), (.006, .010), (.014, .016), (.016, .024), (.011, .031), (0, .033)], (x, .655, front(x) + .008), "gold", 14, (90, 0, 0), caps=False)
for x in (-1, 1):
    for z in (-1, 1):
        # Out at the knee, in at the ankle, and a small foot.
        out = lambda q: (x * (.485 + q), z * (.150 + q * .8))
        line = [(out(-.005), .66), (out(.028), .55), (out(.022), .40), (out(-.012), .20), (out(-.016), .09), (out(.012), .022)]
        limb(va, [(q[0], y, q[1]) for q, y in line], [.038, .040, .027, .017, .016, .026], "icing", seg=10, steps=3, tip=False, colour=lambda *_: "#f3e4f4")
        q = out(.014)
        va.lathe([(.024, 0), (.030, .008), (.028, .022), (.016, .032)], (q[0], 0, q[1]), "gold", 14, caps=False)
GLASS = 1.275
hoop(va, (0, GLASS, -.165), .418, .024, "gold", 48, (90, 0, 0), 8)
hoop(va, (0, GLASS, -.147), .400, .008, "pearl", 48, (90, 0, 0), 5)
va.lathe([(.41, 0), (0, .001)], (0, GLASS, -.158), "looking_glass", 48, (90, 0, 0), caps=False, uv="box")
va.lathe([(0, 0), (.42, .001)], (0, GLASS, -.176), "moonstone", 32, (90, 0, 0), caps=False, uv="box")
for x in (-1, 1):
    va.lathe([(.045, 0), (.047, .010), (.020, .022), (.014, .05), (.021, .085), (.012, .13), (.011, .40), (.018, .44), (.018, .56), (.010, .58), (.019, .60), (.014, .625), (0, .635)], (x * .478, .770, -.165), "gold", 18, caps=False)
    va.lathe([(.009, 0), (.009, .05), (.020, .055), (.022, .066), (.014, .076), (0, .078)], (x * .43, GLASS, -.165), "gold", 14, (0, 0, -x * 90), caps=False)
star(va, (0, GLASS + .50, -.165), (0, 0, 0), .095, "star_glow")
# What is on it: scent, pearls in a dish, a brush, a box with a rabbit on the lid.
Y = .770
own = random.Random(108)
r.mat("spilt", shader="Glass", colour="#ff9ac0", alpha=.30, gloss=.98)
for x, z, h_, w, m_ in ((-.44, .03, .125, .030, "scent"), (-.35, -.06, .095, .036, "crystal"), (-.375, .095, .070, .026, "scent")):
    # Each comes to bits by itself, and all of them have been breathed in at length by whoever did it.
    at = tuple(place((vx, 0, vz), (0, vy, 0)) @ Vector((x, Y, z)))
    gone = f"scent_bottle_broken_{int(h_ * 1000)}"
    sb = r.part("scent_bottle", at, (0, vy, 0), shatter=dict(of="glass", broken=gone, open=True, shardcolour="#ff9ac0" if m_ == "scent" else "#d9f4ff"), loose=True)
    sb.lathe([(w * .80, 0), (w, .006), (w * 1.05, h_ * .35), (w * .85, h_ * .62), (w * .34, h_ * .74), (w * .34, h_ * .84)], (0, 0, 0), m_, 18)
    sb.lathe([(w * .42, h_ * .80), (w * .46, h_ * .84), (w * .42, h_ * .90), (w * .2, h_ * .93)], (0, 0, 0), "gold", 14)
    sb.ball(w * .48, (0, h_ * .93 + w * .42, 0), "crystal" if m_ == "scent" else "gold", seg=12)
    bb = r.part(gone, at, (0, vy, 0), loose=True)
    n = 12
    rows = [[(0, .0028)] * n, [(w * .72, .003)] * n, [(w * .97, .007)] * n, [(w * (1.0 + .04 * q), h_ * (.10 + .22 * q)) for q in (own.random() * (1 if k % 2 else .35) for k in range(n))]]
    pts = [(math.cos(-math.tau * k / n) * q, y + .002, math.sin(-math.tau * k / n) * q) for row in rows for k, (q, y) in enumerate(row)]
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(3) for k in range(n)]
    mesh(bb, pts + [(a * 1.03, b - .0014, c * 1.03) for a, b, c in pts], faces + [tuple(i + len(pts) for i in q[::-1]) for q in faces], m_)
    bb.lathe([(w * 1.7, 0), (w * 1.55, .0012), (0, .0013)], (w * .25, .0004, w * .2), "spilt", 18, caps=False, wobble=.22)
    slivers(bb, (w * .3, .002, w * .4), (w * 1.6, w * 1.2), 6, m_, own, w * .55, .0016)
    bb.lathe([(w * .42, 0), (w * .46, h_ * .04), (w * .42, h_ * .10), (w * .2, h_ * .13)], (w * 1.7, w * .46, -w * .3), "gold", 14, (0, 40, 84))
    bb.ball(w * .48, (w * 1.7 - h_ * .13 - w * .40, w * .48, -w * .3), "crystal" if m_ == "scent" else "gold", seg=10)
va.lathe([(.030, 0), (.034, .006), (.062, .020), (.068, .026), (.064, .027), (.040, .014), (0, .011)], (.20, Y, .10), "icing", 28, colour="#ffd6e6")
for k in range(12):
    a = k * 2.4
    va.ball(.0068, (.20 + math.cos(a) * .0095 * k ** .5, Y + .0195 + .001 * (k % 3), .10 + math.sin(a) * .0095 * k ** .5), "pearl", seg=8)
va.lathe([(.058, 0), (.060, .006), (.060, .052), (.063, .056), (.063, .064), (.050, .078), (.020, .086), (0, .087)], (.43, Y, .0), "icing", 28, colour="#d8c6fa")
hoop(va, (.43, Y + .055, 0), .0615, .003, "gold", 28)
rabbit(va, (.43, Y + .084, 0), -20, .055, "#ffffff", "up", 360)
# The brush, on its back.
br = place((.02, Y + .010, .125), (0, 72, 0))
va.prism([(x, z) for x, z in [(math.cos(k / 20 * 6.283) * .031, math.sin(k / 20 * 6.283) * .050) for k in range(20)]], .012, tuple(br @ Vector((0, -.010, 0))), "icing", (0, 72, 0), bevel=.004, colour="#ff9dbb")
va.tube([br @ Vector((0, -.003, .045)), br @ Vector((0, -.002, .075)), br @ Vector((0, -.003, .14)), br @ Vector((0, -.002, .155))], [.008, .0065, .0085, .005], "icing", seg=10, colour="#ff9dbb")
for k in range(18):
    a = k * 2.4
    q = br @ Vector((math.cos(a) * .0055 * k ** .5, .001, math.sin(a) * .0095 * k ** .5))
    va.tube([q, q + Vector((0, .014, 0))], .0012, "cotton", seg=4, colour="#fff6ee")
vm = place((vx, 0, vz), (0, vy, 0))
r.spot("mirror", tuple(vm @ Vector((0, GLASS, -.145))), (0, vy, 0), name="vanity_mirror", size=[.8, .8], round=True, off=True)
st = r.part("pouf", tuple(vm @ Vector((0, 0, .66))), solid=True, lm=0)
for k in range(4):
    a = k * math.pi / 2 + .7
    st.lathe([(.018, 0), (.026, .010), (.024, .034), (.016, .055)], (math.cos(a) * .165, 0, math.sin(a) * .165), "gold", 14, caps=False)
pleated(st, (0, .045, 0), .250, .385, "#ff9dbb", 16, dish=.10, piping="#fff3e0")
hoop(st, (0, .075, 0), .222, .011, "gold", 36)
r.spot("seat", tuple(vm @ Vector((0, .45, .66))), (0, vy + 180, 0), name="vanity_pouf")

# -- a pool of something nice, a low table with cake on it --------------------------------------------------------------------------

px, pz = 2.95, 3.25
pool = r.part("dream_pool", (px, 0, pz), solid=True, lm=0)
balls = []
for i in range(40):
    a = i / 40 * 6.283
    balls.append((math.cos(a) * .90, .075, math.sin(a) * .86, .125))
for i in range(11):
    a = i / 11 * 6.283 + .12 * math.sin(i * 5)
    s = .200 + .050 * math.sin(i * 2.2)
    balls.append((math.cos(a) * .95, .11, math.sin(a) * .91, s))
    a += .3
    balls.append((math.cos(a) * 1.0, .20 + .04 * math.sin(i * 3.1), math.sin(a) * .96, s * .56))
cloud(pool, balls, 2300, .036, "#c9b2f6", floor=0)
pool.lathe([(.86, .10), (.76, .065), (.60, .040), (.40, .028), (0, .024)], (0, 0, 0), "pearl", 40, caps=False, uv="box")
for i in range(9):
    # Pebbles, some of which are stars.
    a, d = i * 2.4, .16 * i ** .6
    pool.ball(.030 + .008 * (i % 3), (math.cos(a) * d, .040, math.sin(a) * d), "crystal" if i % 3 == 0 else "pearl", (1.2, .55, 1), 10)
r.part("dream_water", (px, .17, pz), water=dict(deep=.2, sounds=["chime_0", "splash_1", "chime_3"]), loose=True).lathe([(.80, 0), (0, .001)], (0, 0, 0), "water_dream", 40, caps=False)
for i in range(3):
    fl = r.part("float_star", (px + .34 * math.cos(i * 2.1), .19, pz + .34 * math.sin(i * 2.1)), idle=dict(bob=[.02, .02, .02], spin=[0, 9, 0], period=4 + i), touch=dict(sounds=[f"chime_{i + 2}"], volume=.3, burst="stars", count=4), floats=True)
    star(fl, (0, 0, 0), (90, 40 * i, 0), .085, "star_glow")
r.spot("bits", (px, .5, pz), of="bubbles", size=[1, .5, 1], rate=2)

tx, tz, TABLE = .35, 7.0, .3925
tb = r.part("tea_table", (tx, 0, tz), solid=True)
tb.lathe([(.200, 0), (.225, .008), (.225, .022), (.17, .042), (.085, .060), (.052, .085), (.045, .12), (.062, .165), (.070, .20), (.050, .245), (.045, .28), (.075, .315), (.16, .345), (.22, .355)], (0, 0, 0), "icing", 32, colour="#f3e4f4")
hoop(tb, (0, .024, 0), .222, .007, "gold", 40)
hoop(tb, (0, .245, 0), .052, .008, "gold", 24)
def flower_(a):
    return .515 + .032 * abs(math.cos(a * 4)) ** .8
steps, n = [(.90, .352), (.97, .358), (1.0, .370), (1.0, .384), (.985, .394), (.955, .397), (.93, .393), (.90, .3925), (.5, .3925)], 80
pts = [(math.cos(k / n * 6.2832) * flower_(k / n * 6.2832) * q, y, math.sin(k / n * 6.2832) * flower_(k / n * 6.2832) * q) for q, y in steps for k in range(n)] + [(0, .3925, 0), (0, .352, 0)]
faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(steps) - 1) for k in range(n)]
faces += [((len(steps) - 1) * n + k, len(pts) - 2, (len(steps) - 1) * n + (k + 1) % n) for k in range(n)] + [((k + 1) % n, len(pts) - 1, k) for k in range(n)]
mesh(tb, pts, faces, "icing", cols=[rgb("#f3e4f4")] * len(pts))
# A gold line let into the top.
hoop(tb, (0, TABLE - .0008, 0), .30, .0022, "gold", 64, seg=4)
tb.tube([(math.cos(k / n * 6.2832) * (flower_(k / n * 6.2832) + .001), .377, math.sin(k / n * 6.2832) * (flower_(k / n * 6.2832) + .001)) for k in range(n + 1)], .0055, "gold", seg=6, caps=False)
f.paper_fan(r, (tx + .30, TABLE + .004, tz - .16), (90, 62, 0), colour="#ffe3ee", mark="#8d74d8", home_after=60)


def saucer(p, wide, colour="#fff8f4"):
    p.lathe([(wide * .52, 0), (wide * .56, .004), (wide * .62, .005), (wide * .97, .015), (wide, .018), (wide * .985, .0205), (wide * .66, .010), (wide * .55, .0075), (0, .0075)], (0, 0, 0), "icing", 32, colour=colour)
    hoop(p, (0, .0188, 0), wide * .993, .0018, "gold", 32, seg=4)


def cake(p, left=1.0):
    """Sponge and cream in layers, icing that has run a little, and strawberries. left= how much of it there still is."""
    base, wide, n = .0085, .098, 48
    count = round(n * left)
    span = lambda k: k / n * 6.2832 - (.5 if left < 1 else 0)
    whole = left == 1
    bands = [(0, .020, "#f7cf8c"), (.020, .027, "#fff6ee"), (.027, .047, "#f7cf8c"), (.047, .054, "#ff9db8"), (.054, .070, "#f7cf8c")]
    for y0, y1, c in bands:
        out = wide
        pts = [(math.cos(span(k)) * out, base + y, math.sin(span(k)) * out) for y in (y0, y1) for k in range(count + (not whole))]
        m = count + (not whole)
        faces = [(k, m + k, m + (k + 1) % m, (k + 1) % m) for k in range(count)]
        mesh(p, pts, faces, "plush", cols=[rgb(c)] * len(pts))
        if not whole:
            for k, flip in ((0, 0), (count, 1)):
                a = span(k)
                q = [(0, base + y0, 0), (math.cos(a) * out, base + y0, math.sin(a) * out), (math.cos(a) * out, base + y1, math.sin(a) * out), (0, base + y1, 0)]
                mesh(p, q, [(0, 1, 2, 3)[::1 if flip else -1]], "plush", cols=[rgb(c)] * 4)
    # Icing: over the top, and down the side in drips.
    rows = [(.995, None), (1.022, None), (1.035, .066), (1.022, .076), (.95, .0815), (.5, .083)]
    m = count + (not whole)
    pts = []
    for q, y in rows:
        for k in range(m):
            a = span(k)
            drip = .058 - .022 * (.5 + .5 * math.sin(a * 8 + 1.1 * math.sin(a * 3)))
            pts.append((math.cos(a) * wide * q, base + (drip if y is None else y), math.sin(a) * wide * q))
    pts.append((0, base + .083, 0))
    faces = [(j * m + k, (j + 1) * m + k, (j + 1) * m + (k + 1) % m, j * m + (k + 1) % m) for j in range(5) for k in range(count)] + [(5 * m + k, len(pts) - 1, 5 * m + (k + 1) % m) for k in range(count)]
    mesh(p, pts, faces, "icing", cols=[rgb("#fff0f4")] * len(pts))
    if not whole:
        for k, flip in ((0, 0), (count, 1)):
            a = span(k)
            q = [(0, base + .070, 0), (math.cos(a) * wide * 1.03, base + .070, math.sin(a) * wide * 1.03), (math.cos(a) * wide * .95, base + .0815, math.sin(a) * wide * .95), (0, base + .083, 0)]
            mesh(p, q, [(0, 1, 2, 3)[::1 if flip else -1]], "icing", cols=[rgb("#fff0f4")] * 4)
    for k in range(8):
        a = (k + .5) / 8 * 6.2832 - (.5 if not whole else 0)
        if k >= 8 * left:
            continue
        x, z = math.cos(a) * wide * .74, math.sin(a) * wide * .74
        p.lathe([(.0165, .0815), (.017, .085), (.012, .090), (.004, .094)], (x, base, z), "icing", 12, colour="#ffffff", caps=False)
        p.lathe([(0, 0), (.0095, .003), (.0118, .009), (.0085, .018), (.0035, .025), (0, .026)], (x, base + .090, z), "icing", 12, colour="#f2466e")
        leaf = [(x + math.cos(j * .6283 + k) * (.0135, .0055)[j % 2], base + (.0925, .0945)[j % 2], z + math.sin(j * .6283 + k) * (.0135, .0055)[j % 2]) for j in range(10)] + [(x, base + .097, z), (x, base + .091, z)]
        mesh(p, leaf, [q for j in range(10) for q in ((j, 10, (j + 1) % 10), ((j + 1) % 10, 11, j))], "icing", cols=[rgb("#7fc88a")] * 12)


for name, left in (("cake", 1.0), ("cake_half", .5)):
    p = r.part(name, (tx - .16, TABLE, tz - .08), **(dict(edible=dict(stages=["cake_half", "cake_gone"], returns=30, name="Cake", bite="bite")) if name == "cake" else dict(loose=True)))
    saucer(p, .15)
    cake(p, left)
p = r.part("cake_gone", (tx - .16, TABLE, tz - .08), loose=True)
saucer(p, .15)
for k in range(9):
    p.ball(.0022 + .0012 * (k % 3), (math.cos(k * 2.4) * .021 * k ** .5, .0085, math.sin(k * 2.4) * .021 * k ** .5), "cotton", (1, .7, 1), 8, colour="#f7cf8c")


def teacup(p, colour, drink=None, yaw=0):
    """Rounder than a mug, with a handle that a rabbit could manage."""
    p.lathe([(.020, 0), (.022, .004), (.019, .007), (.030, .014), (.040, .032), (.043, .052), (.0445, .064), (.0435, .0655), (.0415, .064), (.0395, .050), (.036, .032), (.026, .016), (0, .012)], (0, 0, 0), "icing", 26, colour=colour, caps=False)
    hoop(p, (0, .0648, 0), .0436, .0013, "gold", 26, seg=4)
    a = math.radians(yaw)
    p.curve([(math.sin(a) * q, y, math.cos(a) * q) for q, y in ((.041, .053), (.056, .057), (.066, .044), (.058, .028), (.037, .023))], .0042, "icing", seg=6, steps=3, colour=colour, caps=False)
    if drink:
        p.lathe([(.0405, 0), (0, .0002)], (0, .0545, 0), "icing", 28, colour=drink, caps=False)
        for k in range(6):
            q = .012 + .0035 * k
            p.ball(.0048, (math.cos(k * 2.4) * q, .0545, math.sin(k * 2.4) * q), "icing", (1, .45, 1), 8, colour="#fff6ea")


for i, (dx, dz) in enumerate(((.10, -.24), (.18, .20))):
    colour, tail = ("#ff9dbb", "#cdb8f2")[i], "" if i == 0 else "_2"
    p = r.part("milk_tea", (tx + dx, TABLE, tz + dz), edible=dict(drink=True, hot=True, stages=["milk_tea_dry" + tail], returns=25, name="Milk tea"))
    teacup(p, colour, "#d9a878", 50 + 90 * i)
    teacup(r.part("milk_tea_dry", (tx + dx, TABLE, tz + dz), loose=True), colour, None, 50 + 90 * i)
for i, (x, z, c, y) in enumerate(((-.50, 7.60, "#cdb8f2", 140), (1.12, 7.72, "#b9efdd", 215), (.35, 5.95, "#ffe9b8", 0))):
    p = r.part("floor_cushion", (x, 0, z), solid=True)
    pleated(p, (0, 0, 0), .33, .15, c, 15, dish=.22, piping="#ffffff")
    r.spot("seat", (x, .16, z), (0, y, 0), name="floor_cushion")

# Rugs like clouds, that light up underfoot.
for i, (x, z, s, c) in enumerate(((-.62, 2.95, .60, "#ff91af"), (.72, 3.32, .66, "#c9b2f0"), (-.30, 4.32, .72, "#a9dcff"), (1.10, 4.72, .54, "#ffd9a0"), (-1.52, 3.95, .50, "#b4ecd9"))):
    p = r.part("cloud_step", (x, .002, z), flash=dict(colour=c, power=.7, fade=2.4, sounds=[f"chime_{i}"], volume=.3, tags=["Foot", "Hand", "Finger"], size=[s * 1.7, .3, s * 1.5]), loose=True)
    # The outline is the furthest edge of a ring of circles.
    humps = [(math.cos(k / 7 * 6.283 + i) * s * .50, math.sin(k / 7 * 6.283 + i) * s * .40, s * (.36 + .06 * math.sin(k * 2.3 + i))) for k in range(7)]
    n = 64
    def edge(a):
        best = 0
        for hx, hz, q in humps:
            along_, off = hx * math.cos(a) + hz * math.sin(a), hx * math.sin(a) - hz * math.cos(a)
            if abs(off) < q:
                best = max(best, along_ + math.sqrt(q * q - off * off))
        return best
    out = [edge(k / n * 6.2832) for k in range(n)]
    pts, cols = [], []
    pile = [(1, 0, 0), (.995, .016, .25), (.95, .026, .7), (.90, .027, .85), (.875, .021, .2), (.85, .027, .85)]
    for q, y, t in pile:
        for k in range(n):
            pts.append((math.cos(k / n * 6.2832) * out[k] * q, y, math.sin(k / n * 6.2832) * out[k] * q))
            cols.append(mix(mix(c, "#ffffff", .25), mix("#ffffff", c, .16), t))
    pts.append((0, .029, 0))
    cols.append(mix("#ffffff", c, .16))
    faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(len(pile) - 1) for k in range(n)] + [((len(pile) - 1) * n + k, len(pts) - 1, (len(pile) - 1) * n + (k + 1) % n) for k in range(n)]
    mesh(p, pts, faces, "plush", cols=cols)

# Shelves of small rabbits, not one of which is for sale.
COATS = ("#ffffff", "#ffc4d8", "#d3bffc", "#ffe9b4", "#bfeadb")
for i, (seg_i, y) in enumerate(((4, 1.52), (5, 1.95), (13, 1.66))):
    n = math.dist(plan[seg_i], plan[seg_i + 1])
    x, z, yaw = along(plan[seg_i], plan[seg_i + 1], n / 2, .135)
    p = r.part("cloud_shelf", lm=0, touch=dict(sounds=["squeak"], volume=.25, burst="notes", count=2))
    balls = []
    for k in range(8):
        q = along(plan[seg_i], plan[seg_i + 1], n * (.15 + .10 * k), .10)
        balls.append((q[0], y - .086 - .012 * math.sin(k * 2.2), q[1], .092 + .020 * math.sin(k * 2)))
    cloud(p, balls, 1300, .020, "#ffb6d2")
    line = [along(plan[seg_i], plan[seg_i + 1], n * .10 + n * .80 * k / 60, .235 + .018 * abs(math.sin(k * math.pi / 15)))[:2] for k in range(61)]
    back = [along(plan[seg_i], plan[seg_i + 1], n * q, .003)[:2] for q in (.90, .10)]
    p.prism([*line, *back], .022, (0, y + .018, 0), "moonstone")
    p.tube([(a, y + .029, b) for a, b in line], .0045, "gold", seg=6)
    for k in range(4):
        q = along(plan[seg_i], plan[seg_i + 1], n * (.21 + .19 * k), .125)
        rabbit(p, (q[0], y + .040, q[1]), yaw + rng.uniform(-22, 22), rng.uniform(.165, .215), COATS[(i * 2 + k) % 5], ("up", "lop", "lying", "one", "up", "lying", "lop")[(i * 3 + k) % 7], 900)

# -- one cat bed, and the paperwork -----------------------------------------------------------------------------------------
# It is Nimblecat's, by right of dibs. What had looked like a cat bed was the pool.
r.mat("papers", "#ffffff", tex="papers_x", relief=False, gloss=.12)
r.mat("string_red", "#c2303f", gloss=.15)
r.mat("lacquer_pin", "#e0455a", gloss=.8)
r.mat("bolster", "#cdb9ee", tex="teddy", tile=.34, gloss=.06, wrap=.9)
cat = place((3.10, 0, 7.02), (0, 207, 0))
cb = r.part("cat_bed", tuple(cat @ Vector((0, 0, 0))), (0, 207, 0), solid=True, lm=0, touch=dict(sounds=["cloth_0"], volume=.4, burst="notes", count=2))


def oval(a, k=1):
    """Round the bed: an oblong with its corners worn off."""
    c, s = math.cos(a), math.sin(a)
    q = (abs(c / .37) ** 3 + abs(s / .30) ** 3) ** (-1 / 3) * k
    return c * q, s * q


# The bolster is fat behind, and squashed at the front by going in and out.
rim_n, tube_n = 96, 14
pts, cols = [], []
for i in range(rim_n):
    a = i / rim_n * math.tau
    front = ease((math.sin(a) - .55) / .4) * ease(1.35 - abs(math.cos(a)) * 1.2)
    fat = .088 - .030 * front + .0045 * math.sin(a * 5 + 1) + .004 * noise.noise(Vector((math.cos(a) * 3, 2, math.sin(a) * 3)))
    x, z = oval(a, .80)
    out = Vector((x, 0, z)).normalized()
    pucker = .007 * (1 - abs(math.sin(a * 8))) ** 3
    for j in range(tube_n):
        b = j / tube_n * math.tau
        rad = fat - pucker * (.4 + .6 * max(0, -math.cos(b)))
        y = fat * .92 + math.sin(b) * rad * (1.05 if math.sin(b) > 0 else .92)
        pts.append(Vector((x, max(.002, y), z)) + out * math.cos(b) * rad)
        cols.append(mix("#b49ade", "#f3e9ff", ease(.25 + y / (fat * 2) + .25 * noise.noise(pts[-1] * 14))))
mesh(cb, pts, [(i * tube_n + j, i * tube_n + (j + 1) % tube_n, (i + 1) % rim_n * tube_n + (j + 1) % tube_n, (i + 1) % rim_n * tube_n + j) for i in range(rim_n) for j in range(tube_n)], "bolster", cols=cols, soft_to=180)
# A cushion inside, with the shape of whoever was last in it.
ring_n, round_n = 12, 48
pts, cols = [Vector((.02, .058, .01))], [mix("#f3cf8e", "#fff6df", .1)]
for j in range(1, ring_n):
    for i in range(round_n):
        a, k = i / round_n * math.tau, .84 * j / (ring_n - 1)
        x, z = oval(a, k)
        lain = math.hypot((x - .02) / .19, (z - .01) / .145)
        # Its edge goes down inside the bolster, below where that is fattest.
        y = .058 + .034 * ease(lain - .35) - .070 * ease((k - .47) / .20) + .004 * noise.noise(Vector((x * 16, 0, z * 16)))
        pts.append(Vector((x, y, z)))
        cols.append(mix("#f3cf8e", "#fff6df", ease(.1 + lain * .7)))
faces = [(0, 1 + (i + 1) % round_n, 1 + i) for i in range(round_n)]
faces += [(1 + j * round_n + i, 1 + j * round_n + (i + 1) % round_n, 1 + (j + 1) * round_n + (i + 1) % round_n, 1 + (j + 1) * round_n + i) for j in range(ring_n - 2) for i in range(round_n)]
mesh(cb, pts, faces, "cotton", cols=cols, soft_to=180)
# Whose it is, sewn on at the front.
tag = place((0, .062, .303), (-14, 0, 0))
cb.box((.155, .040, .004), tuple(tag @ Vector((0, 0, 0))), "cotton", (-14, 0, 0), bevel=.0015, colour="#fff6e6")
cb.sheet(lambda u, v: tag @ Vector(((.5 - u) * .140, (v - .5) * .031, .0045)), 1, 1, "papers", uv_at=(126 / 1024, 1 - 101 / 1024), uv_scale=(132 / 1024, 31 / 1024))
for x in (-.070, .070):
    cb.ball(.0035, tuple(tag @ Vector((x, 0, .003))), "gold", seg=8)
r.spot("seat", tuple(cat @ Vector((0, .12, 0))), (0, 207, 0), name="cat_bed", text="Curl up (dibs permitting)")
# The deposit.
q = cat @ Vector((-.40, .026, .30))
ms = r.part("toy_mouse", tuple(q), (0, 250, 0), grab=dict(name="Security deposit", free=True, mass=.1, sounds=["squeak"]), touch=dict(sounds=["squeak"], volume=.4, burst="notes", count=1))
ms.ball(.026, (0, 0, 0), "plush", (.86, .82, 1.35), 14, colour="#b9b4c8")
ms.ball(.0042, (0, .003, .0350), "ceri_pink", seg=8)
for s in (-1, 1):
    ms.lathe([(0, .0015), (.0105, .0025), (.0125, 0), (.0105, -.0025), (0, -.0015)][::-1], (s * .0145, .0185, .012), "ceri_pink", 12, (70, s * 24, 0), caps=False)
    ms.ball(.0028, (s * .0095, .0085, .0275), "ink", seg=8)
ms.curve([(0, -.008, -.033), (.010, -.017, -.058), (-.006, -.022, -.084), (.012, -.022, -.110)], [.0026, .0024, .002, .0014], "ceri_pink", seg=6, steps=4)

# The paper trail, in order, with string.
WALL = 6
n = math.dist(plan[WALL], plan[WALL + 1])
trail = r.part("paper_trail", lm=0, touch=dict(sounds=["book_0"], volume=.4, burst="stars", count=2), burn=dict(takes=9, burnt="paper_trail_burnt", flame=1.2, damp=45))
# What fire leaves of a case: whatever was under a pin.
gone = r.part("paper_trail_burnt", lm=0, loose=True)
own = random.Random(6)
pins = []
for k, (u, y, lean) in enumerate(((.20, 1.98, 2.5), (.50, 2.03, -2), (.80, 1.96, 3), (.79, 1.50, -3), (.49, 1.52, 1.5), (.20, 1.50, -1))):
    x, z, yaw = along(plan[WALL], plan[WALL + 1], n * (1 - u), .012)
    m = place((x, y + .12, z), (0, yaw, 0)) @ place((0, 0, 0), (0, 0, lean))
    wide, high = .275, .4125
    trail.sheet(lambda u, v: m @ Vector(((.5 - u) * wide, (v - .5) * high, .003 + .020 * (1 - v) ** 3 * (.5 + abs(u - .5)) + .003 * math.sin(u * 5 + k))), 4, 5, "papers", uv_at=((k % 3 * 341 + 1) / 1024, 1 - (k // 3 * 512 + 509) / 1024), uv_scale=(338 / 1024, 508 / 1024))
    pins.append(m @ Vector((0, high / 2 - .014, .012)))
    back, low_, uv0 = m.inverted(), own.uniform(.26, .50), (k % 3 * 341 + 1, 1 - (k // 3 * 512 + 509) / 1024)
    left = lambda u: max(.06, low_ * (1 - .75 * abs(u - .5 - .16 * (-1) ** k)) + .16 * noise.noise(Vector((u * 7, k * 3 + .4, 0))))
    gone.sheet(lambda u, v: m @ Vector(((.5 - u) * wide, high / 2 - (1 - v) * high * left(u), .003 + .026 * (1 - v) ** 2)), 10, 3, "papers",
               uv_all=lambda co: (lambda q: ((uv0[0] + (.5 - q.x / wide) * 338) / 1024, uv0[1] + (q.y / high + .5) * 508 / 1024))(back @ Vector(co)),
               colour=lambda co: (lambda q: mix("#0c0908", mix("#7a4a24", "#fff4e2", ease((q - .20) / .4)), ease((q - .02) / .24)))((lambda q: 1 - (high / 2 - q.y) / (high * left(.5 - q.x / wide)))(back @ Vector(co))))
    gone.lathe([(.0015, -.026), (.0015, .002), (.0055, .003), (.0040, .010), (.0065, .013), (0, .015)], tuple(pins[-1]), "lacquer_pin", 10, (90, yaw, 0), caps=False)
    droop_ = own.uniform(.07, .16)
    gone.tube([pins[-1] + m.to_3x3() @ Vector((s_, -y_, .004 + .012 * y_ / droop_)) for s_, y_ in ((0, 0), (.004, droop_ * .5), (-.006 + .02 * (k % 2), droop_))], [.0016, .0016, .0008], "string_red", seg=4, colour="#6a3030")
    trail.lathe([(.0015, -.026), (.0015, .002), (.0055, .003), (.0040, .010), (.0065, .013), (0, .015)], tuple(m @ Vector((0, high / 2 - .014, .012))), "lacquer_pin", 10, (90, yaw, 0), caps=False)
for a, b in zip(pins, pins[1:]):
    d = (b - a).length
    trail.tube([a.lerp(b, t / 8) - Vector((0, .10 * d * (1 - (t / 4 - 1) ** 2), 0)) + (Vector((C[0], 0, C[1])) - Vector((a.x, 0, a.z))).normalized() * .012 for t in range(9)], .0016, "string_red", seg=5)

x, z, _ = along(plan[WALL], plan[WALL + 1], n / 2 - .42, .66)
f.ash(r, (x, .002, z), .13, 6, "paper_ash")
r.parts[-1].parent = gone

# -- a way through to the burrow, which its owner has not been told about --------------------------------------------------------------
wx, wz, wyaw = along(plan[1], plan[2], .90)
MOUTH = .60
wm = place((wx, 0, wz), (0, wyaw, 0))
own = random.Random(17)
warren = r.part("burrow_cloud", solid=True, lm=0, smooth_angle=80)
balls = []
for k, (out, grow) in enumerate(((.13, 1.0), (.33, 1.04), (.50, .98))):
    for i in range(9):
        # An arch of it, three deep, with a hollow in the middle.
        t = i / 8
        a = math.pi * (1 - (t - .16) / .68)
        x, y = (-.445, .30 * t / .16) if t < .16 else (.445, .30 * (1 - t) / .16) if t > .84 else (.445 * math.cos(a), .30 + .445 * math.sin(a))
        q = (.165 + own.uniform(-.012, .035)) * grow
        balls.append((*(wm @ Vector((x * (1 + (q - .165) * 1.8), y * (1 + (q - .165) * 1.6), out + own.uniform(-.02, .02)))), q))
for x, y, out, q in ((-.60, .10, .30, .17), (.62, .12, .22, .19), (-.66, .05, .12, .15), (.55, .06, .48, .11), (-.52, .05, .52, .10), (.18, .80, .22, .15), (-.20, .78, .30, .13), (0, .62, .06, .13)):
    balls.append((*(wm @ Vector((x, y, out))), q))
cloud(warren, balls, 1700, .032, "#ffc4dc", floor=0)
way_ = r.part("bunny_tunnel", tuple(wm @ Vector((0, 0, MOUTH))), (0, wyaw, 0), hole=dict(way="burrow", yaw=wyaw, out=1, handle=.35, text="Break in"), smooth_angle=60)
arch = [(-.255, 0), (-.262, .14), (-.255, .28)] + [(.255 * math.cos(a), .28 + .255 * math.sin(a)) for a in (math.pi * (1 - k / 10) for k in range(1, 10))] + [(.255, .28), (.262, .14), (.255, 0), (.09, .004), (-.09, .004)]
pts, cols, n = [], [], len(arch)
for out, k_, up, dark in ((-.005, 1.42, 0, 0), (-.045, 1.10, .006, .06), (-.14, .98, .010, .30), (-.27, .93, .012, .62), (-.40, .86, .016, .88), (-.53, .74, .03, 1)):
    for x, y in arch:
        q = Vector((x * k_, up + y * k_, out))
        if out < 0 and y > .01:
            q += Vector((noise.noise(q * 9), noise.noise(q * 9 + Vector((5, 0, 0))), 0)) * .022
        pts.append(q)
        cols.append(mix(mix("#ffc4dc", "#b79be6", dark * 1.6 if dark < .6 else 1), "#140c1e", ease(dark)))
faces = [(j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n) for j in range(5) for k in range(n)] + [tuple(5 * n + k for k in range(n))[::-1]]
mesh(way_, pts, faces, "cotton", cols=cols, soft_to=180)
# Two of the shelf's have been posted by it, one on watch. The evidence is a carrot, with a bite out of it.
rabbit(warren, tuple(wm @ Vector((.50, 0, .78))), wyaw - 14, .215, "#ffffff", "one", 700)
cq_ = wm @ place((-.40, .022, .78), (90, 62, 0))
warren.lathe([(.006, -.004), (.013, 0), (.0215, .012), (.0225, .035), (.019, .08), (.014, .12), (.0125, .135), (.004, .128), (0, .130)], tuple(cq_.translation), "icing", 12, (90, wyaw + 62, 0), caps=False, colour="#ff9a4a")
for k in range(5):
    a = k * 1.257
    d = cq_.to_3x3() @ Vector((math.cos(a) * .018, -.075 - .012 * (k % 2), math.sin(a) * .018))
    q = Vector(cq_.translation)
    d.y = max(d.y, -.012)
    warren.tube([q, q + d * .55 + Vector((0, .004, 0)), q + d], [.0028, .0045, .0012], "icing", seg=4, colour="#7fc78c")

# A bow over the door.
bow = r.part("bow")
at = place((0, 3.63, .215))
for s in (-1, 1):
    knot(bow, at, s, .52, .19, "#ffffff", "ribbon")
    pts, cols = [], []
    for j in range(15):
        v = j / 14
        for i in range(7):
            u = i / 6 * 2 - 1
            half = .035 + .055 * ease(v * 1.6)
            x, y = s * (.02 + .60 * v ** .9), 3.61 - .17 * v ** 1.25 - .025 * math.sin(v * 5)
            nx, ny = s * .42, .90
            cutx = -.050 * (1 - abs(u)) * ease((v - .85) / .15)
            pts.append((x + nx * u * half + s * cutx, y + ny * u * half, .205 - .035 * v + .022 * math.sin(v * 9 + u) + .012 * math.sin(u * 5) * (1 - v)))
            cols.append(mix("#d86a92", "#ffffff", ease(.6 + .5 * math.sin(v * 9 + u * 1.5))))
    faces = [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for j in range(14) for i in range(6)]
    mesh(bow, pts, faces if s < 0 else [q[::-1] for q in faces], "ribbon", cols=cols)
bow.lathe([(.030, -.085), (.058, -.070), (.072, -.030), (.074, .015), (.066, .055), (.036, .080)], (0, 3.64, .215), "ribbon", 18, (0, 0, 4), scale=(1, 1, .95), colour="#fff0f4")

f.home_mat(r, (0, .002, 1.2), 0, "ceri_pink", "gold")
r.spawn((0, .03, 1.2), 0)
r.spot("bits", (0, 3.5, 4.8), of="stars", size=[7, 5, 7], rate=9)
r.spot("sound", (0, 5, 5), clip="loop_night", volume=.13, reach=18, near=6)
r.spot("probe", (0, 1.9, 4.7), size=[9.6, 10, 9.6], centre=[0, 2, 0])
r.air(ambient="#c39ac0", fog="#e6b4d6", density=.006, bounds=((0, 3, 4.7), (10.4, 7.6, 10.4)))

# -- on the landing: a small moon, on a small cloud, on a short lead ------------------------------------------------------------------

p = r.part("porch_moon", (-1.38, 0, -.50), porch=True, swing=dict(stands=True, stiffness=12, damping=1.2, push=9, limit=10, sounds=["chime_4"], volume=.4))
cloud(p, [(0, .13, 0, .155), (.15, .09, .05, .11), (-.16, .09, .02, .12), (.07, .10, -.12, .11), (-.07, .09, .12, .11), (.05, .24, .02, .09), (-.08, .20, -.03, .08), (.21, .05, -.03, .07), (-.22, .05, .06, .07)], 900, .02, "#d3bffc", floor=0)
hx = -.028
p.curve([(0, .24, 0), (.018, .46, 0), (-.012, .66, 0), (hx, .822, 0)], .0075, "gold", seg=10, steps=5)
face = place((0, .985, 0), (0, 0, 0))
line = crescent(p, face, .155, .046, 62, 334, along_=36, round_=14)
p.lathe([(.011, -.012), (.020, -.004), (.026, .010), (.020, .014)], (hx, .795, 0), "gold", 14, caps=False)
a, q = line[3]
horn = face @ Vector((math.cos(a) * .155, math.sin(a) * .155 - q * .7, 0))
p.tube([horn, horn - Vector((0, .055, 0))], .0018, "gold", seg=5, caps=False)
star(p, tuple(horn - Vector((0, .055 + .040, 0))), (0, 0, 8), .046, "star_glow")
r.light((-1.38, 1.0, -.95), "#ffd9a8", .7, 2.4, bulb=.15, porch=True)
g = r.part("porch_rabbit", (1.38, 0, -.46), porch=True, touch=dict(sounds=["squeak"], volume=.3, burst="notes", count=2))
rabbit(g, (0, 0, 0), 200, .36, "#ffd0e0", "up", 1500, "#cdb8f2")
r.spot("bunny", (2.4, .02, 2.0), (0, -130, 0))
r.save()
