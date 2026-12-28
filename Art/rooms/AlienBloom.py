"""Alien Bloom: a low tide on somewhere else. Everything here opens if you are gentle, and sulks at fire."""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lib"))
import bmesh
import bpy
import flora
import furniture as f
import horizon
import numpy as np
from kit import REPO, Room, mix, place, rgb
from mathutils import Matrix, Vector, noise

r = Room("AlienBloom", seed=2132)
rng = r.random
r.mat("sky_alien", shader="Sky", props={
    "_Top": "#05060f*1.0", "_Middle": "#13204a*1.0", "_Low": "#1e727f*0.82", "_Curve": 1.4, "_BakeBoost": 2.6,
    "_Stars": "#d8f4ff*1.6", "_StarSize": 170, "_Clouds": "#7d3fa8*0.6@0.8", "_CloudScale": 1.2, "_CloudSpeed": .006,
    "_Curtain": "#38f0c8*0.55"})
r.mat("basalt", "#8f96b4", tex="basalt", tile=1.3, gloss=.5, relief=1.0)
r.mat("silt", "#4a4a68", tex="sand", tile=2, gloss=.55, trace=["#35ffd6", "#2b38d8"])
# Petals glow along their veins, each kind in its own light.
GLOW = {"violet": "#7a3cff", "coral": "#ff5a48", "blue": "#2f9cff", "green": "#3ce08a"}
for kind, light in GLOW.items():
    r.mat("petal_" + kind, "#ffffff", tex="petal", glowtex="petal_glow", gloss=.5, wrap=.9, relief=.8, glow=light, power=.55)
r.mat("petal_edge", "#ffd3a6", gloss=.6, glow="#ff9a5c", power=.26)
r.mat("nacre", "#ffffff", gloss=.82, wrap=.4)
r.mat("whorl", "#ffffff", tex="whorl", gloss=.6, wrap=.3, relief=.8)
r.mat("bell", "#ffffff", gloss=.5, wrap=.6)
r.mat("stalk", "#ffffff", gloss=.5, wrap=.6, glow="#0b4a44", power=.3)
r.mat("leaf_alien", "#ffffff", tex="petal", glowtex="petal_glow", gloss=.5, wrap=.7, relief=.8, glow="#1f9c8a", power=.35)
r.mat("heart", "#6d4a12", glow="#ffc65c", power=1.0)
r.mat("bead", "#0f3a44", glow="#58ffe0", power=.85)
r.mat("bead_pink", "#3a1030", glow="#ff6fc0", power=.85)
r.mat("tide", shader="Water", colour="#1d6f86", alpha=.78, props={"_Deep": "#07122c@0.95", "_WaveSize": 2.2, "_WaveHeight": .08, "_Glow": "#35ffd6*1.0", "_WaveSpeed": .2})
r.mat("frond", "#ffffff", gloss=.4, wrap=.9, twosided=True, sway=.07, glow="#06303a", power=.4)
r.mat("jelly_pink", shader="Glass", colour="#ff9ad8", alpha=.30, tex="jelly", gloss=.9, glow="#ff5fb8", power=.35)
r.mat("jelly_blue", shader="Glass", colour="#9ac8ff", alpha=.30, tex="jelly", gloss=.9, glow="#4f8cff", power=.35)
r.mat("crack", "#dcecee", shader="Glass", alpha=.62, gloss=.8)
r.mat("bubble", "#c4ecff", shader="Glass", alpha=.20, gloss=.95)
r.mat("rime", "#ffffff", gloss=.75, wrap=.4, glow="#3f86a8", power=.35)
r.mat("sheet_ice", "#ffffff", gloss=.75, wrap=.4)
r.mat("husk", "#ffffff", gloss=.12, wrap=.8, twosided=True, sway=.05)
r.mat("ember", "#5a1606", glow="#ff5a1c", power=1.0)
r.mat("wick", "#ff9a40", glow="#ff9434", power=1.25)
r.mat("jelly_lace", "#ffffff", gloss=.5, wrap=1, twosided=True, sway=.05, glow="#7a5cff", power=.35)


COIL = 2 * math.pi * 1.55
SHELL_END = 1 - math.exp(-.40 * COIL)


def pictures():
    """The veins of a petal (colour, bumps, and where it glows) and the canals of a jellyfish, all drawn here."""
    folder = REPO / "Assets/Udurgh/Rooms/AlienBloom/Textures"
    if (folder / "whorl_c.jpg").exists():
        return
    folder.mkdir(parents=True, exist_ok=True)
    n = 1024
    y, x = (np.mgrid[0:n, 0:n] + .5) / n
    s = (x - .5) * 2
    side = np.abs(s)
    wander = .010 * np.sin(y * 31 + s * 4) + .006 * np.sin(y * 73 + 2) + .012 * np.sin(side * 9 + y * 17) * side
    ridge = lambda d, w: np.exp(-(d / w) ** 2)
    main = ridge(s + wander * .6, .030 * (1.15 - y))
    along_ = y - .42 * side ** 1.25 + wander
    each = along_ * 13
    near = np.abs(each - np.round(each)) / 13
    ribs = ridge(near, .0052 * (1.25 - side)) * (1 - .45 * side)
    fork = (along_ + .10 * np.maximum(0, side - .38) ** 1.1) * 26
    ribs = np.maximum(ribs, .6 * ridge(np.abs(fork - np.round(fork)) / 26, .0030) * np.clip((side - .34) * 6, 0, 1))
    net = np.zeros_like(x)
    dice = np.random.default_rng(3)
    cells = 26
    jx, jy = dice.random((2, cells, cells))
    gx, gy = x * cells, y * cells
    first, second = np.full_like(x, 9.0), np.full_like(x, 9.0)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            cx, cy = np.floor(gx) + ox, np.floor(gy) + oy
            k = (cy.astype(int) % cells, cx.astype(int) % cells)
            d = np.hypot(cx + jx[k] - gx, cy + jy[k] - gy)
            second = np.where(d < first, first, np.minimum(second, d))
            first = np.minimum(first, d)
    net = np.clip(1 - (second - first) * 9, 0, 1)
    veins = np.clip(np.maximum(np.maximum(main, ribs), net * .28), 0, 1)
    soft = .5 + .5 * np.sin(y * 9 + np.sin(s * 5) * .7)
    # Freckles in the throat, for whatever it is that calls.
    freckles = np.zeros_like(x)
    for _ in range(150):
        b = dice.random() ** .8 * .40 + .10
        a, w = .5 + (dice.random() - .5) * .62 * min(1, b * 4), dice.uniform(.004, .010) * (1.3 - b)
        freckles = np.maximum(freckles, np.clip(1.6 - np.hypot(x - a, (y - b) * .8) / w, 0, 1))
    colour = np.clip(.74 + .06 * soft + .26 * veins - .10 * ridge(near - .008, .006) * (1 - main), 0, 1) * (1 - .62 * freckles)
    glow = np.clip(.10 + .9 * veins ** 1.4 * (1 - .35 * y) + .30 * np.exp(-y * 7), 0, 1)
    dy, dx = np.gradient(-(veins * .8) * 9)
    bumps = np.dstack([dx, dy, np.ones_like(x)])
    bumps = bumps / np.linalg.norm(bumps, axis=2, keepdims=True) * .5 + .5
    # The jellyfish: u goes round it, v from the crown to the hem.
    turn = np.abs(((x * 16) % 1) - .5) * 2
    canal = ridge((1 - turn), .16) * np.clip(y * 5, 0, 1)
    twig = ridge(np.abs(((x * 64 + .6 * np.sin(y * 26)) % 1) - .5) * 2, .34) * np.clip((y - .55) * 4, 0, 1) * .5
    spots = np.zeros_like(x)
    for _ in range(90):
        a, b, w = dice.random(), dice.random() * .75 + .15, dice.uniform(.004, .012)
        away = np.minimum(np.abs(x - a), 1 - np.abs(x - a))
        spots = np.maximum(spots, ridge(np.hypot(away * 2.2, y - b), w))
    hem = ridge(y - .97, .05)
    body = np.clip(np.maximum.reduce([canal * .75, twig, spots * .9, hem * .85]), 0, 1)

    def keep(name, *bands):
        im = bpy.data.images.new(name, n, n, alpha=len(bands) == 4)
        flat = np.ones((n, n, 4), "f4")
        for i, band in enumerate(bands):
            flat[..., i] = band
        im.pixels.foreach_set(flat.ravel())
        im.filepath_raw, im.file_format = str(folder / name), "PNG" if name.endswith("png") else "JPEG"
        im.save()
        bpy.data.images.remove(im)

    # Basalt: fine grain, bubbles, and the cracks it cools into. It repeats without a seam.
    fx, fy = np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n))
    far = np.maximum(np.hypot(fx, fy), 1)
    def cloud(power, low=1, high=400):
        band = np.fft.fft2(dice.standard_normal((n, n))) * far ** -power * (far >= low) * (far <= high)
        out = np.real(np.fft.ifft2(band))
        return (out - out.mean()) / out.std()
    broad, grain = cloud(1.7), cloud(.6, 40)
    bend_ = cloud(1.9, 1, 12) * .012
    first, second = np.full_like(x, 9.0), np.full_like(x, 9.0)
    cells = 7
    jx, jy = dice.random((2, cells, cells))
    gx, gy = (x + bend_) * cells, (y + np.roll(bend_, 300, 0)) * cells
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            cx, cy = np.floor(gx) + ox, np.floor(gy) + oy
            k = (cy.astype(int) % cells, cx.astype(int) % cells)
            d = np.hypot(cx + jx[k] - gx, cy + jy[k] - gy)
            second = np.where(d < first, first, np.minimum(second, d))
            first = np.minimum(first, d)
    crack = np.exp(-((second - first) / .035) ** 2) * np.clip(cloud(1.5, 1, 9) * .8 + .35, 0, 1)
    pit = np.clip((cloud(.2, 50, 130) - 2.0) * 2, 0, 1)
    height = broad * .55 + grain * .10 - crack * 1.2 - pit * .5
    tone = np.clip(.62 + .10 * broad + .045 * grain - .34 * crack - .16 * pit, .08, 1)
    dy, dx = np.gradient(-height * 5)
    rock = np.dstack([dx, dy, np.ones_like(x)])
    rock = rock / np.linalg.norm(rock, axis=2, keepdims=True) * .5 + .5
    warm = np.clip(.5 + .25 * cloud(1.8, 1, 20), 0, 1)

    keep("petal_c.jpg", colour, colour, colour)
    keep("petal_glow.jpg", glow, glow, glow)
    keep("petal_n.jpg", bumps[..., 0], bumps[..., 1], bumps[..., 2])
    # The shell: u goes round the mouth from underneath, v back up the coil, more slowly as it narrows.
    t = -np.log(1 - y * SHELL_END) / .40
    b = x + .004 * cloud(1.8, 1, 60)
    zig = lambda q: np.abs((q % 1) * 2 - 1) * 2 - 1
    wave = np.sin(t * 11 + 1.5 * np.sin(b * 4 * np.pi) + 1.3 * zig(b * 6 + .15 * np.sin(t * 5)) + .8 * zig(b * 17 + t * .7) + .25 * cloud(1.6, 2, 60))
    top = np.clip((.5 - np.abs(x - .5)) * 6 - .75 + .25 * cloud(1.7, 2, 50), 0, 1)
    stripe = np.clip((wave - .05) * 7, 0, 1) * top
    lines = np.sin(t * 150 + 3 * cloud(1.8, 1, 20)) * .5 + .5
    swell = np.sin(t * 17 + cloud(1.8, 1, 8) * .5)
    cream, plum = np.array([1.0, .945, .91]), np.array([.50, .13, .44])
    deep_ = np.clip(wave * .5 + .5, 0, 1)[..., None] * stripe[..., None]
    skin_ = (cream + (np.array([.80, .42, .62]) - cream) * np.clip((wave + .25) * 1.6, 0, 1)[..., None] * top[..., None] * .45)
    skin_ = skin_ + (plum * (1.25 - .45 * deep_) - skin_) * stripe[..., None] * .94
    skin_ = np.clip(skin_ * (.93 + .07 * lines[..., None]) * (1 + .02 * cloud(1.2, 4, 200)[..., None]), 0, 1)
    dy, dx = np.gradient(-(lines * .35 + swell * 3.2 + stripe * .25))
    skin_n = np.dstack([dx, dy, np.ones_like(x)])
    skin_n = skin_n / np.linalg.norm(skin_n, axis=2, keepdims=True) * .5 + .5
    keep("whorl_c.jpg", skin_[..., 0], skin_[..., 1], skin_[..., 2])
    keep("whorl_n.jpg", skin_n[..., 0], skin_n[..., 1], skin_n[..., 2])
    keep("basalt_n.jpg", rock[..., 0], rock[..., 1], rock[..., 2])
    keep("basalt_c.jpg", tone * (.94 + .10 * warm), tone * .97, tone * (1.06 - .10 * warm))
    keep("jelly.png", *(np.full_like(x, .96),) * 3, body * .8)


pictures()
ease = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, t)))

def mesh(p, pts, faces, mat, uvs=None, cols=None, sways=None, slots=None, smooth=True, **kw):
    """Points and faces straight into a part. Going round a face by the right hand, its front is towards you.
    uvs, cols (linear light) and sways are one to a point; slots names another material for some faces."""
    b = bmesh.new()
    lay = b.loops.layers.uv.new("UVMap")
    vs = [b.verts.new(q) for q in pts]
    kept = []
    for k, face in enumerate(faces):
        ring = [i for j, i in enumerate(face) if i != face[j - 1]]
        if len(set(ring)) < 3:
            continue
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


def blade(p, L, W, bend, inner, outer, mat, edge=None, m=None, nu=8, nv=11, cup=0.0, rr=0.0, tuck=0.0, ruffle=0.0, thick=.014, claw=.07, full=.85, sway=None, rim=.96):
    """A petal, a leaf or a sepal, with flesh to it: a face, a back, and nothing between them at the edge.
    It grows up +y from the origin and leans to +z, by degrees from the upright given in bend as (how far along,
    degrees). It is cupped round the axis rr behind it. inner and outer give a colour for (across -1..1, along 0..1)."""
    m = m or Matrix()
    y = z = 0.0
    way = lambda v: math.radians(next(a0 + (a1 - a0) * ease((v - v0) / (v1 - v0)) for (v0, a0), (v1, a1) in zip(bend, bend[1:]) if v <= v1 + 1e-9))
    # Closer together towards the tip, where there is a point to make.
    stops = [1 - (1 - j / nv) ** 1.25 for j in range(nv + 1)]
    spine, v = [(0.0, 0.0, way(0))], 0.0
    for stop in stops[1:]:
        for _ in range(8):
            v += (stop - stops[len(spine) - 1]) / 8
            a = way(min(1, v))
            y, z = y + math.cos(a) * L * (stop - stops[len(spine) - 1]) / 8, z + math.sin(a) * L * (stop - stops[len(spine) - 1]) / 8
        spine.append((y, z, way(stop)))
        v = stop
    half = nu // 2
    ss = [rim * math.copysign(abs(k / (half - 1)) ** .85, k) for k in range(-half + 1, half)]
    ss = [-1.0, *ss, 1.0]
    face, back, uv, ci, co, sw = [], [], [], [], [], []
    for j, (y, z, a) in enumerate(spine):
        v = stops[j]
        w = W * max(0, math.sin(math.pi * min(1, claw + (1 - claw) * v ** full))) ** .8 * (1 - .42 * ease((v - .62) / .38))
        n = Vector((0, -math.sin(a), math.cos(a)))
        rho = max(.05 * L, cup * abs(rr + z)) if cup else 1e6
        for s in ss:
            q = max(-1.9, min(1.9, s * w / rho))
            side = Vector((1, 0, 0))
            c = Vector((0, y, z)) + side * (rho * math.sin(q)) - n * (rho * (1 - math.cos(q)))
            out = n * math.cos(q) + side * math.sin(q)
            c += out * (tuck * s * w + ruffle * L * math.sin(v * (21 if nv > 15 else 10) + (2 if s > 0 else 0)) * abs(s) ** 3 * min(1, v * 3))
            # A furrow down the middle of the face, a keel down the middle of the back.
            groove = math.exp(-(s / .16) ** 2) * (1 - v) * thick * L
            flesh = thick * L * math.sqrt(max(0, 1 - s * s)) * min(1, .25 + v * 7) * min(1, (1 - v) * 7)
            face.append(m @ (c + out * groove * .5))
            back.append(m @ (c + out * (groove * 1.5 + flesh)) if abs(s) < 1 and 0 < v < 1 else face[-1])
            uv.append((.5 + .5 * s, .02 + .96 * v))
            ci.append(rgb(inner(s, v)))
            co.append(rgb(outer(s, v)))
            sw.append(sway(v) if sway else 0)
    k = len(ss)
    for pts, cols, flip in ((face, ci, 0), (back, co, 1)):
        faces, slots = [], {}
        for j in range(nv):
            for i in range(k - 1):
                at = j * k + i
                # Cut the same way on both sides, or one side comes through the other.
                if j == nv - 1:
                    halves = [(at, at + 1, (nv * k) + k // 2)]
                elif i < k // 2:
                    halves = [(at, at + 1, at + k + 1), (at, at + k + 1, at + k)]
                else:
                    halves = [(at, at + 1, at + k), (at + 1, at + k + 1, at + k)]
                for three in halves:
                    if edge and (i in (0, k - 2)):
                        slots[len(faces)] = edge
                    faces.append(three if flip else three[::-1])
        mesh(p, pts, faces, mat, uv, cols, sw if sway else None, slots)
    return p


def euler(m):
    """A turn as the kit writes it: degrees about x, y and z."""
    return (math.degrees(-math.asin(max(-1, min(1, m[1][2])))), math.degrees(math.atan2(m[0][2], m[2][2])), math.degrees(math.atan2(m[1][0], m[1][1])))


# -- the ground ---------------------------------------------------------------------------------------------------

BIG = (0.2, 8.6)
POOLS = ((-3.6, 5.2, 1.55, .55), (3.5, 6.6, 1.25, .5), (-2.4, 11.0, 1.3, .5))
def shore(x, z):
    """How far past the edge of the island, in metres. Less than nothing is on it."""
    a = math.atan2(z - 6.8, x)
    return math.hypot(x, z - 6.8) - (8.0 + 1.1 * math.sin(a * 3 + 1) + .7 * math.sin(a * 5))
def level(x, z):
    y = .10 * flora.bumps(x, z, .5, 2) + .035 * flora.bumps(x, z, 1.7, 5) - 1.6 * max(0, shore(x, z) / 2) ** 1.2
    for px, pz, pr, dp in POOLS:
        q = math.hypot(x - px, z - pz) / pr
        y -= dp * max(0, 1 - q ** 3) if q < 1 else 0
    # Level where people come in.
    return y * ease((math.hypot(max(0, abs(x) - 1.15), max(0, -1.0 - z, z - 2.3)) - .1) / 1.1)


# The ground lights up where it is trodden on, and forgets.
g = r.part("island", solid=True, trace=dict(feet=True, size=[17, 17], at_local=[0, 0, 6.8], regrow=22, pixels=768))
step = .32
spots, points, squares = {}, [], []
def spot_at(i, k):
    if (i, k) not in spots:
        x, z = i * step, 6.8 + k * step
        spots[i, k] = len(points)
        points.append((x, level(x, z), z))
    return spots[i, k]
for i in range(-38, 38):
    for k in range(-38, 38):
        if min(shore(i * step, 6.8 + k * step), shore((i + 1) * step, 6.8 + (k + 1) * step)) < 1.75:
            squares.append((spot_at(i, k), spot_at(i, k + 1), spot_at(i + 1, k + 1), spot_at(i + 1, k)))
def soil(x, y, z):
    c = mix("#8f86b8", "#4fa39c", .5 + .5 * math.sin(x * .8 + z * .5))
    wet = max(ease((shore(x, z) + 1.3) / 1.6), max(ease((1.35 - math.hypot(x - px, z - pz) / pr) / .4) for px, pz, pr, _ in POOLS))
    return tuple(v * (1 - .55 * wet) * (1 + .22 * flora.bumps(x, z, 1.1, 9)) for v in c)
mesh(g, points, squares, "silt", cols=[soil(*q) for q in points])
SEA = [0, 7, 13, 20, 28, 38, 49, 61]
r.part("sea", (0, -.62, 7), water=dict(deep=1, volume=.5), loose=True).sheet(lambda u, v: (math.cos(6.28319 * u) * SEA[round(v * 7)], 0, -math.sin(6.28319 * u) * SEA[round(v * 7)]), 40, 7, "tide", uv_scale=(1, 1))
for i, (px, pz, pr) in enumerate(((-3.6, 5.2, 1.50), (3.5, 6.6, 1.20), (-2.4, 11.0, 1.25))):
    r.part("pool", (px, -.13, pz), water=dict(deep=.4, sounds=["splash_0", f"chime_{i * 2}", "splash_2"]), **(dict(freeze=dict(ice="pool_ice", thaws=180)) if i == 0 else {}), loose=True).lathe([(pr, 0), (0, .001)], (0, 0, 0), "tide", 40, caps=False)

# Basalt, which cools into columns here as it does on Earth.
rk = r.part("rocks", solid=True)
def corner(a, b, size):
    """The corners of a honeycomb, each moved a little and always the same way, so that neighbours still fit."""
    j = noise.noise_vector(Vector((a * 9.7, b * 9.7, 3.3)))
    return a + j.x * size * .34, b + j.y * size * .34
def columns(size, wanted, x0, x1, z0, z1):
    for j in range(int((z1 - z0) / (size * .866)) + 1):
        for i in range(int((x1 - x0) / size) + 1):
            cx, cz = x0 + (i + .5 * (j % 2)) * size, z0 + j * size * .866
            top = wanted(cx, cz)
            if top is None:
                continue
            ring = [corner(cx + math.cos(math.radians(30 + 60 * k)) * size / 1.732, cz + math.sin(math.radians(30 + 60 * k)) * size / 1.732, size) for k in range(6)]
            mx, mz = sum(q[0] for q in ring) / 6, sum(q[1] for q in ring) / 6
            foot = min(level(*q) for q in ring) - .12
            tx, tz = rng.uniform(-.09, .09), rng.uniform(-.09, .09)
            up = lambda x, z: top + (x - mx) * tx + (z - mz) * tz
            pts = []
            edge = size * .07
            for inset, drop in ((.97, None), (.97, edge), (.97 - .16, 0)):
                for x, z in ring:
                    x, z = mx + (x - mx) * inset, mz + (z - mz) * inset
                    pts.append((x, foot if drop is None else up(x, z) - drop, z))
            pts.append((mx, top - size * .035, mz))
            faces = [(a * 6 + k, (a + 1) * 6 + k, (a + 1) * 6 + (k + 1) % 6, a * 6 + (k + 1) % 6) for a in (0, 1) for k in range(6)]
            faces += [(12 + k, 18, 12 + (k + 1) % 6) for k in range(6)]
            tone = rng.uniform(.62, 1.12)
            stone, bloom_ = tuple(v * tone for v in rgb("#a7a4c0")), mix("#4fb8a4", "#8a78c8", rng.random())
            lit = ease(rng.uniform(-.6, 1.1))
            cols = [stone if k < 6 else tuple(a * (1 - lit * .5) + b * lit * .5 for a, b in zip(stone, bloom_)) for k in range(19)]
            mesh(rk, pts, faces, "basalt", cols=cols)
def causeway(x, z):
    d = shore(x, z)
    if not -1.25 < d < .75 or (abs(x) < 3.0 and z < 1.6):
        return None
    clump = flora.bumps(x, z, .36, 21) + .25 * flora.bumps(x, z, 1.3, 4)
    if clump < .05 + max(0, -d) * .16:
        return None
    return level(x, z) * .5 + min(1.7, .10 + 2.6 * (clump - .02)) * (.55 + .45 * ease((d + 1.2) / 1.6)) + rng.uniform(-.10, .10) - .15 * max(0, d)
columns(.47, causeway, -11, 11, -4, 17.6)
for px, pz, pr, _ in POOLS:
    def kerb(x, z):
        q = math.hypot(x - px, z - pz) / pr
        ragged = .05 * flora.bumps(x, z, 2.1, 3)
        if not .93 + ragged < q < 1.13 + ragged * 2.4 or flora.bumps(x, z, .9, 8) < -.32:
            return None
        return -.02 + .10 * ease(.5 + 1.4 * flora.bumps(x, z, 1.9, 12)) + rng.uniform(0, .035)
    columns(.26, kerb, px - pr * 1.4, px + pr * 1.4, pz - pr * 1.4, pz + pr * 1.4)

# -- the way back: a shell somebody left -------------------------------------------------------------------------

hut = r.part("shell", solid=True)
def whorl(t, b, out=0.0):
    """t goes back up the coil from the mouth, b goes round it from underneath. The mouth is an arch round the door."""
    k = math.exp(-.40 * t)
    a = b * 2 * math.pi - math.pi / 2
    c, s = math.cos(a), math.sin(a)
    fat = lambda q: math.copysign(abs(q) ** (2 / 2.9), q)
    round_ = ease(t / 1.6)
    wide = (1.52 + out) * k * (fat(c) * (1 - round_) + c * round_) * (1 + .05 * math.sin(t * 9) * 0)
    tall = (2.02 + out) * k * (fat(s) * (1 - round_) + s * round_)
    reach = 2.40 * k - tall * .98          # from the axis the shell winds about, which is behind the head of the door
    return Vector((wide, 4.08 - math.cos(t) * reach, .07 - math.sin(t) * reach * .92))
long_, about = 66, 32
pts, cols, uvs = [], [], []
for i in range(long_ + 1):
    t = COIL * (i / long_) ** 1.35
    for k in range(about + 1):
        b = k / about
        # Every so often it stopped growing, and there is a ridge.
        pts.append(whorl(t, b % 1, (.022 * math.sin(t * 17) + .05 * math.exp(-t * 9)) * math.exp(-.4 * t)))
        cols.append(mix("#ffffff", "#a88ae0", ease(t / 5)))
        uvs.append((b, (1 - math.exp(-.40 * t)) / SHELL_END * .998))
w = about + 1
faces = [(i * w + k, (i + 1) * w + k, (i + 1) * w + k + 1, i * w + k + 1) for i in range(long_) for k in range(about)]
def in_the_way(face):
    """The doorway is a way through, so the shell is open behind it."""
    x, y, z = zip(*(pts[i] for i in face))
    return min(x) < .92 and max(x) > -.92 and min(y) < 3.22 and max(y) > 0 and min(z) < .92 and max(z) > -.72
mesh(hut, pts, [q for q in faces if not in_the_way(q)], "whorl", uvs, cols)
# The lip, rolled outwards, and the mother-of-pearl inside it as far back as the wall the door is in.
WALL = .06
pearl = lambda b, d: mix(mix("#ffe3f2", "#bfe6ff", .5 + .5 * math.sin(b * 19 + d * 5)), "#d8c4ff", .5 + .5 * math.sin(b * 31 + 2 + d * 3))
roll = [(-.02, .045, 0), (.03, .10, 0), (.075, .115, 0), (.10, .07, 0), (.075, .01, 0), (.01, -.035, 0), (0, -.045, .02), (0, -.045, .045), (0, -.045, .075)]
pts, cols = [], []
ring = about * 2
for n, (dz, out, t) in enumerate(roll):
    for k in range(ring):
        b = k / ring
        v = whorl(t, b, out + .012 * math.sin(b * 113) * (n < 5))
        pts.append((v.x, v.y, v.z + dz + .03 * math.sin(b * 40) * (1 < n < 5)))
        cols.append(pearl(b, n))
faces = [(i * ring + (k + 1) % ring, (i + 1) * ring + (k + 1) % ring, (i + 1) * ring + k, i * ring + k) for i in range(len(roll) - 1) for k in range(ring)]
mesh(hut, pts, [q for q in faces if not in_the_way(q)], "nacre", cols=cols)
# A shell of this kind closes off the rooms it has grown out of. This wall is one of those, and the door is let into it.
arch = [whorl(WALL, .25 + .5 * k / 40, -.03) for k in range(41)]
low = [whorl(WALL, .25 - .25 * k / 24, -.03) for k in range(1, 25)]
low = [v for v in low if v.y > -.05 and v.x > .93]
low.append(Vector((max(.935, low[-1].x - .03), -.05, low[-1].z)))
arch = [*low[::-1], *arch, *[Vector((-v.x, v.y, v.z)) for v in low]]
pts, cols, faces, layers = [], [], [], 5
for n, v in enumerate(arch):
    k = max(abs(v.x) / .925, (v.y - 1.6) / (3.235 - 1.6), 1e-6)
    hx, hy = (v.x / k, 1.6 + (v.y - 1.6) / k) if v.y > 1.6 else (math.copysign(.925, v.x), v.y)
    for j in range(layers + 1):
        q = j / layers
        pts.append((v.x + (hx - v.x) * q, v.y + (hy - v.y) * q, v.z + (.03 - v.z) * q - .05 * math.sin(q * math.pi)))
        cols.append(mix(rgb("#e8d2f4"), pearl(n / 40, j * .7), .6))
for n in range(len(arch) - 1):
    for j in range(layers):
        a = n * (layers + 1) + j
        faces.append((a, a + layers + 1, a + layers + 2, a + 1))
    ends = [pts[m * (layers + 1) + layers] for m in (n, n + 1)]
    if (abs(ends[0][0]) > .924) != (abs(ends[1][0]) > .924):
        # Across the corner of the door.
        pts.append((math.copysign(.925, ends[0][0]), 3.235, .03))
        cols.append(rgb("#e8d2f4"))
        faces.append((n * (layers + 1) + layers, (n + 1) * (layers + 1) + layers, len(pts) - 1))
mesh(hut, pts, faces, "nacre", cols=cols)
r.doorframe("basalt", "petal_edge")
# It lies among the rocks. Behind, they fill what is left under it; in front, they hold the lip. None stand in the way
# through, nor in the frame, where they would be in front of the picture of the hall.
def bedded(x, z):
    if abs(x) < .98 and z > -.78:
        return None
    if abs(x) < 1.75 and -2.3 < z < -.42:
        return .36 + .18 * ease((-.62 - z) / 1.0) + rng.uniform(-.06, .10) - .10 * max(0, abs(x) - 1.0)
    if .98 < abs(x) < 1.62 and -.62 <= z < .34:
        return .05 + .16 * ease((abs(x) - 1.0) / .4) + .34 * ease(-z / .5) + rng.uniform(-.05, .05)
    return None
columns(.21, bedded, -1.9, 1.9, -2.4, .5)

# -- the flowers -------------------------------------------------------------------------------------------------

UPRIGHT = Matrix.Identity(4)
SHUT = 8
KINDS = {  # throat, body, tip, the back of the petal
    "violet": ("#ffe3a0", "#c05cf0", "#f7b8ff", "#5a3a9a"), "coral": ("#ffe9a0", "#ff6a6a", "#ffc08a", "#8a3a62"),
    "blue": ("#f4ffd0", "#3f9cf0", "#a8f0ff", "#2a4a9a"), "green": ("#ffd0f0", "#5fe0a0", "#eaffb8", "#1f6a64")}


def tints(kind, seed):
    c0, c1, c2, c3 = (rgb(c) for c in KINDS[kind])
    lerp = lambda a, b, t: tuple(x + (y - x) * min(1, max(0, t)) for x, y in zip(a, b))
    def inner(s, v):
        c = lerp(lerp(c0, c1, (v - .06) * 3.6), c2, (v - .55) * 1.7 + .35 * s * s * v)
        return c
    def outer(s, v):
        return lerp(lerp(rgb("#2f7a64"), c3, v * 3.2), c1, (v - .4) * 1.1 + .25 * abs(s))
    return inner, outer


def flower(name, at, size, n, kind, lean=(0, 0), big=False, note="chime_2", open_=80):
    """Petals round a heart, each hinged at its own base. Shut, they wind round one another like a hibiscus bud."""
    tilt = place(at, (0, lean[1], 0)) @ place((0, 0, 0), (lean[0], 0, 0)) @ place((0, 0, 0), (0, -lean[1], 0))
    names, within = [], []
    mat = "petal_" + kind
    for ring in range(2 if big else 1):
        many = n if ring == 0 else n - 2
        for i in range(many):
            m = tilt @ place((0, 0, 0), (0, 360 * (i + .5 * ring) / many + 11 * ring, 0))
            back = size * (.13 if ring == 0 else .078)
            nm = f"{name}_petal_{ring}_{i}"
            p = r.part(nm, tuple(m @ Vector((0, 0, back))), euler(m), turned=True, loose=True)
            L = size * (1 if ring == 0 else .74) * (1 - .035 * (i % 3))
            bend = [(0, 28), (.80, -50), (1, -18 + 8 * (i % 2))] if ring == 0 else [(0, 25), (.8, -38), (1, -14)]
            inner, outer = tints(kind if ring == 0 else "coral", i * 3.7 + ring)
            blade(p, L, L * (.31 if ring == 0 else .27) * (1.12 if n < 7 else 1), bend, inner, outer, mat if ring == 0 else "petal_coral", "petal_edge",
                  nu=12 if big else 8, nv=28 if big else 13, cup=1.25, rr=back, tuck=.16, ruffle=.011 if big else .005, thick=.012 if big else .02)
            (names, within)[ring].append(p.name)
    h = r.part(name + "_heart", at, euler(tilt), turned=True, loose=True)
    many = 26 if big else 7
    h.lathe([(size * .085, 0), (size * .08, size * .03), (size * .045, size * .055), (size * .018, size * .08), (size * .013, size * .30), (size * .016, size * .37)], (0, 0, 0), "stalk", 16 if big else 9, colour="#5fd0a0", caps=False)
    for k in range(5 if big else 3):
        a = k / (5 if big else 3) * 6.283
        h.ball(size * .017 + .001, (math.cos(a) * size * .022, size * .385, math.sin(a) * size * .022), "bead_pink", (1, 1.1, 1), 8)
    for i in range(many):
        t = (i + .5) / many
        a = i * 2.39996
        q = size * (.035 + .065 * math.sqrt(t))
        reach, tall = 1.5 + 1.1 * t, size * (.36 - .13 * t + .03 * (i % 3))
        end = Vector((math.cos(a) * q * reach, tall, math.sin(a) * q * reach))
        h.curve([(math.cos(a) * q * .8, size * .02, math.sin(a) * q * .8), (math.cos(a) * q * 1.05, tall * .55, math.sin(a) * q * 1.05), end], [size * .008 + .001, size * .005 + .001, size * .004 + .0008], "stalk", seg=5 if big else 4, steps=3 if big else 2, colour="#ffc9a0", caps=False)
        h.ball(size * .015 + .003, end, "heart", (1, .62, 1.7), 8, (0, 90 - math.degrees(a) + 25, 14))
    b = r.part(name, at, bloom=dict(petals=names, heart=h.name, shut=SHUT, open=open_, opens=2.6 if big else 1.3, stays=16 if big else 8, sounds=[note, "rustle_0"], volume=.6, burst="petals", count=10 if big else 4,
               size=[size * 1.1, size * 1.1, size * 1.1], at_local=list(tilt.to_3x3() @ Vector((0, size * .45, 0)))))
    spin = euler(tilt)
    b.lathe([(size * .052, -size * .10), (size * .07, -size * .07), (size * .135, -size * .035), (size * .168, size * .005), (size * .160, size * .035), (size * .10, size * .045), (0, size * .05)], (0, 0, 0), "stalk", 20 if big else 14, spin, colour="#3f9a80", caps=False)
    green = lambda s, v: mix("#3f9a80", "#b07ad0", ease(v * 1.3 - .2))
    for k in range(7 if big else 5):
        a = 360 * k / (7 if big else 5) + 20
        m = (tilt.to_3x3().to_4x4()) @ place((0, 0, 0), (0, a, 0)) @ place((0, -size * .03, size * .115))
        blade(b, size * (.30 + .03 * (k % 2)), size * .085, [(0, 60), (.5, 105), (1, 60)], green, green, "stalk", m=m, nu=6 if big else 4, nv=8 if big else 5, thick=.03, claw=.2, cup=1.6, rr=size * .14)
    if within:
        # The inner ring opens less far, so it wants a word of its own. The cup it stands in carries it.
        c = r.part(name + "_cup", at, bloom=dict(petals=within, shut=SHUT, open=54, opens=3.2, stays=16, volume=0,
                   size=[size * 1.1, size * 1.1, size * 1.1], at_local=list(tilt.to_3x3() @ Vector((0, size * .45, 0)))))
        c.lathe([(size * .095, size * .03), (size * .098, size * .062), (size * .086, size * .066), (size * .070, size * .045)], (0, 0, 0), "stalk", 24, spin, colour="#b07ad0", caps=False)
    return b


# The one it is named for.
bx, bz = BIG
by = level(bx, bz)
root = r.part("great_stem", (bx, by, bz), solid=True)
skin = lambda u, a: mix(mix("#5a3f86", "#2f8f80", ease(u * 1.5)), "#8fe0b8", ease(math.cos(5 * a) * .5 - .1) * .5)
for i in range(6):
    a = i / 6 * 6.283
    at = lambda q, d, y: (math.cos(a + q) * d, y, math.sin(a + q) * d)
    deep = level(bx + math.cos(a) * 2.1, bz + math.sin(a) * 2.1) - by
    mid = level(bx + math.cos(a + .3) * 1.1, bz + math.sin(a + .3) * 1.1) - by
    limb(root, [at(1.55, .11, .93), at(1.15, .17, .72), at(.75, .33, .33), at(.36, 1.0, mid + .10), at(.12, 1.6, mid + .055), at(0, 2.15, deep - .10)], [.10, .125, .165, .135, .09, .035], "stalk", seg=15, steps=3, ribs=5, deep=.10, twist=.6, colour=skin)
    for k in range(3):
        # Buttons of light up the roots.
        q = at(.36 - .12 * k + .1, 1.0 + .27 * k, mid + .10 + .094 - .045 * k)
        root.ball(.036 - .005 * k, q, "bead", (1, .7, 1), 8)
for i in range(6):
    a = 30 + 60 * i + rng.uniform(-10, 10)
    m = place((0, 0, 0), (0, a, 0))
    foot = m @ Vector((0, 0, .34))
    foot.y = .02
    m.translation = foot
    dark, pale = mix("#1f6a62", "#3a4f9a", (i % 3) / 2), mix("#6fd8b8", "#b08ae0", (i % 2))
    blade(root, rng.uniform(1.35, 1.8), .33, [(0, 22), (.55, 62), (1, 118)], lambda s, v: mix(dark, pale, ease(v * .8) * .7 + .2 * abs(s)), lambda s, v: mix("#54407e", pale, v * .5), "leaf_alien", m=m, nu=8, nv=11, cup=2.4, rr=.35, ruffle=.012, thick=.012, claw=.10)
flower("great_bloom", (bx, by + .95, bz), 2.35, 9, "violet", (13, 184), big=True, note="bell_deep")
r.light((bx, by + 2.6, bz), "#ff8fc0", 3.4, 10, bulb=.4)
r.spot("glow", (bx, by + 1.7, bz), colour="#ffb36a", power=3, reach=6, bulb=.3)
SMALL = [((-1.9, 3.6), .50, "blue"), ((2.0, 3.9), .62, "violet"), ((-5.35, 7.9), .75, "coral"), ((5.1, 4.2), .55, "blue"),
         ((2.7, 9.9), .7, "green"), ((-.7, 12.9), .6, "violet"), ((5.6, 8.9), .5, "coral"), ((-3.0, 2.2), .42, "green")]
stems = r.part("stems")
for i, ((x, z), s, kind) in enumerate(SMALL):
    y = level(x, z)
    hh = s * rng.uniform(1.15, 1.75)
    # They lean a little towards whoever comes up the middle.
    yaw = math.degrees(math.atan2(-x, 4.5 - z)) + rng.uniform(-30, 30)
    lean = rng.uniform(14, 24)
    up = (place((0, 0, 0), (0, yaw, 0)) @ place((0, 0, 0), (lean, 0, 0))) @ Vector((0, 1, 0))
    top = Vector((x, y + hh, z))
    sx, sz = x - up.x * s * 1.5, z - up.z * s * 1.5
    foot = level(sx, sz)
    limb(stems, [(sx, foot - .12, sz), (sx, foot + .05, sz), (sx - up.x * s * .10, foot + (hh - .05) * .5, sz - up.z * s * .10), top - up * s * .32, top - up * s * .08],
         [s * .13, s * .085, s * .058, s * .05, s * .056], "stalk", seg=10, steps=3, ribs=5, deep=.09, twist=.8, colour=lambda u, a: mix("#54407e", "#46a88c", ease(u * 2)))
    for k in range(4):
        a = k * 97 + i * 40
        m = place((0, 0, 0), (0, a, 0))
        q = Vector((sx, foot + .012, sz)) + m.to_3x3() @ Vector((0, 0, s * .055))
        blade(stems, s * rng.uniform(.95, 1.35), s * .21, [(0, 18), (.5, 58), (1, 124)], lambda q_, v: mix("#1f7a6a", "#8fe8c0", ease(v) * .6 + .2 * abs(q_)), lambda q_, v: mix("#54407e", "#3f9a80", v), "leaf_alien",
              m=Matrix.Translation(q) @ m, nu=6, nv=6, cup=2.2, rr=s * .2, ruffle=.012, thick=.02, claw=.10)
    flower("bloom", tuple(top), s, 6 + i % 3, kind, (lean, yaw), note=f"chime_{i % 6}")
    if i < 5:
        r.light(tuple(top + Vector((0, s, 0))), KINDS[kind][1], .8, 4, bulb=.12)

# -- what grows between them --------------------------------------------------------------------------------------

STONES = ((-1.7, 6.3, 40), (1.9, 6.0, -35), (.3, 5.7, 5))
def free(x, z, room=0.0):
    """Nothing else is standing there."""
    if abs(x) < 1.5 + room and z < 3.0 + room or abs(x) < 1.1 and z < 6.6:
        return False
    if math.hypot(x - bx, z - bz) < 2.3 + room or any(math.hypot(x - a, z - b) < c * 1.22 + room for a, b, c, _ in POOLS):
        return False
    if any(math.hypot(x - a, z - b) < .7 + room for a, b, _ in STONES) or any(math.hypot(x - a, z - b) < .35 + s * .35 + room for (a, b), s, _ in SMALL):
        return False
    return shore(x, z) < -.5 and causeway_free(x, z)
def causeway_free(x, z):
    return all(not (-1.25 < shore(a, b) < 1.5 and flora.bumps(a, b, .36, 21) + .25 * flora.bumps(a, b, 1.3, 4) > -.03) for a, b in ((x, z), (x + .3, z), (x - .3, z), (x, z + .3), (x, z - .3)))


# Reeds that light when a hand goes by.
reeds = 0
for i in range(60):
    a = i * 2.4
    d = 2.5 + (i % 9) * .62
    x, z = math.cos(a) * d * .95, 7.0 + math.sin(a) * d
    if reeds >= 15 or not free(x, z, .1):
        continue
    pink = reeds % 3 == 0
    n = r.part("reed", (x, level(x, z), z), flash=dict(slot="bead_pink" if pink else "bead", colour="#ff9ad6" if pink else "#a8fff0", power=1.6, fade=2.2, sounds=[f"chime_{i % 6}"], volume=.32, size=[.42, 1.3, .42], at_local=[0, .6, 0], cooldown=.25), lm=.3)
    reeds += 1
    first = rng.uniform(0, 6.28)
    n.lathe([(.075, -.05), (.07, .02), (.04, .05), (0, .058)], (0, 0, 0), "stalk", 10, colour="#54407e", caps=False)
    for k in range(3):
        t, hh = first + k * 2.094 + rng.uniform(-.4, .4), rng.uniform(.62, 1.35)
        q = (math.cos(t) * .16, math.sin(t) * .16)
        line = [(q[0] * .22, 0, q[1] * .22), (q[0] * .8, hh * .6, q[1] * .8), (q[0] * 1.7, hh, q[1] * 1.7), (q[0] * 2.5, hh * .97, q[1] * 2.5), (q[0] * 2.72, hh - .13, q[1] * 2.72)]
        # Straight below and bent above, so most of the rings go where it bends.
        path, thick = spline(line, [.013, .010, .007, .005, .004], 8)
        n.tube([path[j] for j in (0, 9, 14, 17, 20, 23, 26, 29, 32)], [thick[j] for j in (0, 9, 14, 17, 20, 23, 26, 29, 32)], "stalk", seg=5, colour="#46a88c", caps=False)
        e = line[-1]
        n.lathe([(.004, .012), (.024, -.010), (.018, -.016)][::-1], e, "stalk", 8, colour="#7a5ab0", caps=False)
        n.lathe([(0, -.092), (.010, -.082), (.024, -.058), (.029, -.036), (.024, -.014), (.006, -.006)], e, "bead_pink" if pink else "bead", 8, caps=False)
fr = r.part("fronds", lm=0)
grown = 0
for i in range(400):
    a, d = rng.uniform(0, 6.283), rng.uniform(1.5, 8.4)
    x, z = math.cos(a) * d, 6.8 + math.sin(a) * d
    if grown >= 24 or not free(x, z, .12):
        continue
    grown += 1
    tall = rng.uniform(.45, 1.15)
    c = ("#2f9f96", "#6a4ab8", "#3f6fc8", "#a84a90")[grown % 4]
    for k in range(7):
        q = k * .898 + rng.uniform(-.3, .3)
        L = tall * rng.uniform(.55, 1.1)
        rx, rz = x + math.cos(q) * .035, z + math.sin(q) * .035
        y = min(level(rx, rz), level(x, z)) - .025
        hang = rng.uniform(.45, .85)
        pts, cols, sw = [], [], []
        for j in range(8):
            v = j / 7
            w = .042 * L ** .5 * math.sin(math.pi * (.13 + .87 * v ** .9)) ** .7
            cx, cy, cz = rx + math.cos(q) * L * hang * v ** 1.7, y + L * math.sin(v * 2.15) * .92, rz + math.sin(q) * L * hang * v ** 1.7
            curl = .35 * math.sin(v * 5 + q)
            for s in (-1, 0, 1):
                sx, sz = math.sin(q), -math.cos(q)
                pts.append((cx + sx * s * w + math.cos(q) * curl * w * s * .6, cy + abs(s) * w * .45, cz + sz * s * w + math.sin(q) * curl * w * s * .6))
                cols.append(mix(mix(c, "#0f2a3a", .5 * (1 - v)), "#d8ffe8", v ** 2 * .6 + .12 * (s == 0)))
                sw.append(v)
        mesh(fr, pts, [(j * 3 + s, j * 3 + s + 1, j * 3 + s + 4, j * 3 + s + 3) for j in range(7) for s in (0, 1)], "frond", cols=cols, sways=sw)
# Anemones on the floor of the pools, and what has crept up the stones.
an = r.part("anemones", lm=0)
for (px, pz, pr, dp), (ax, az) in ((POOLS[a], b) for a in range(3) for b in ((.32, .1), (-.38, .22), (.02, -.42))):
    x, z = px + ax * pr, pz + az * pr
    y = level(x, z)
    s = rng.uniform(.10, .16)
    tone = rng.choice(("#c84a9a", "#5a8ad8", "#e0a860"))
    an.lathe([(s * .62, -.03), (s * .5, s * .25), (s * .6, s * .5), (s * .45, s * .56), (0, s * .5)], (x, y, z), "stalk", 10, colour=mix(tone, "#30204a", .55), caps=False)
    for k in range(9):
        a = k * 2.4
        q = s * (.16 + .34 * (k / 9))
        top_ = min(-.16, y + s * 1.15)
        an.curve([(x + math.cos(a) * q, y + s * .5, z + math.sin(a) * q), (x + math.cos(a) * q * 1.6, (y + s * .5 + top_) / 2, z + math.sin(a) * q * 1.6), (x + math.cos(a) * q * 2.5, top_, z + math.sin(a) * q * 2.5)], [s * .06, s * .05, s * .055], "frond", seg=4, steps=2, caps=False, colour=lambda c_, y=y, s=s, tone=tone: mix(tone, "#ffffff", ease((c_.y - y) / s - .4) * .6))

# -- a long way off, and overhead ---------------------------------------------------------------------------------

ar = r.part("far_growth", lm=.06)
for i in range(13):
    a = i / 13 * 6.283 + .2
    if abs(math.sin(a) + 1) < .1:
        continue
    d = rng.uniform(17, 27)
    x, z, hh = math.cos(a) * d, 7 + math.sin(a) * d, rng.uniform(5, 12)
    t = rng.uniform(0, 6.283)
    out = lambda k, y: (x + math.cos(t) * hh * k, y, z + math.sin(t) * hh * k)
    limb(ar, [out(-.05, -2), out(.02, hh * .3), out(.12, hh * .75), out(.40, hh), out(.64, hh * .90), out(.70, hh * .74)], [.85, .5, .36, .24, .14, .08], "stalk", seg=8, steps=3, ribs=4, deep=.1, twist=1, colour=lambda u, a: mix("#3a3470", "#3f9a80", u))
    e = Vector(out(.70, hh * .74))
    c = rng.choice(("#c84a9a", "#5a6ad8", "#48c8b8"))
    pts, cols = [], []
    # A bell with a scalloped hem, its inside as well as its outside.
    turn = [(.05, .05), (.42, -.06), (.72, -.45), (.88, -1.15), (1.18, -1.62), (1.10, -1.60), (.82, -1.15), (.56, -.40), (0, -.16)]
    for j, (q, y) in enumerate(turn):
        for k in range(18):
            b = k / 18 * 6.283
            hem = max(0, 1 - abs(j - 4.5) / 2.5)
            pts.append((e.x + math.cos(b) * q, e.y + y - .16 * hem * math.cos(b * 6), e.z + math.sin(b) * q))
            cols.append(mix(mix("#2f6a78", c, ease(j / 4)), "#ffe0f4", hem * .5))
    mesh(ar, pts, [(j * 18 + k, j * 18 + (k + 1) % 18, (j + 1) * 18 + (k + 1) % 18, (j + 1) * 18 + k) for j in range(len(turn) - 1) for k in range(18)], "bell", cols=cols)
    ar.tube([(e.x, e.y - .1, e.z), (e.x, e.y - 1.5, e.z)], [.05, .07], "stalk", seg=6, caps=False, colour="#8fe0b8")
    ar.ball(.30, (e.x, e.y - 1.62, e.z), "bead", seg=12)
# Jellyfish, who take this for the sea.
for i in range(6):
    a = i / 6 * 6.283
    x, y, z = math.cos(a) * rng.uniform(2.9, 5.2), rng.uniform(2.35, 3.3), 7 + math.sin(a) * rng.uniform(2.9, 5.2)
    if math.hypot(x - bx, z - bz) < 2.9:
        y += .9
    s = r.part("drifter", (x, y, z), idle=dict(bob=[.3, .22, .3], spin=[0, 14, 0], rock=[8, 0, 8], period=rng.uniform(7, 13), offset=rng.random()), flash=dict(slot="bead", colour="#c8fff4", power=1.8, fade=2.5, sounds=[f"chime_{(i * 2) % 6}"], volume=.5, burst="stars", count=8), floats=True, loose=True)
    R = (.26, .20, .23, .29, .19, .24)[i]
    # The bell: over the crown, round the frilled hem, and back up inside.
    turn = [(0, .74, 0), (.22, .72, .1), (.46, .62, .24), (.70, .44, .42), (.88, .20, .62), (.98, -.06, .8), (1.0, -.24, .92), (.95, -.36, 1), (.88, -.30, .97), (.80, .02, .7), (.50, .30, .4), (0, .42, 0)]
    pts, uvs, ribs = [], [], 24
    for q, h_, v in turn:
        for k in range(ribs + 1):
            b = k / ribs * 6.283
            hem = max(0, (v - .55) / .45)
            pts.append((math.cos(b) * q * R * (1 + .035 * hem * math.cos(b * 8)), R * (h_ - .075 * hem * math.cos(b * 8)), math.sin(b) * q * R * (1 + .035 * hem * math.cos(b * 8))))
            uvs.append((k / ribs, .03 + .94 * v))
    w = ribs + 1
    mesh(s, pts, [(j * w + k, j * w + k + 1, (j + 1) * w + k + 1, (j + 1) * w + k) for j in range(len(turn) - 1) for k in range(ribs)], ("jelly_pink", "jelly_blue")[i % 2], uvs)
    # Four horseshoes under the crown, which is how you know it is a moon jelly.
    for k in range(4):
        b = k * math.pi / 2 + .4
        mx, mz = math.cos(b) * R * .30, math.sin(b) * R * .30
        s.curve([(mx + math.cos(b + math.pi + q) * R * .17, R * (.44 + .03 * math.cos(q)), mz + math.sin(b + math.pi + q) * R * .17) for q in (-2.2, -1.4, -.5, .5, 1.4, 2.2)], [R * .025, R * .045, R * .05, R * .05, R * .045, R * .025], "bead", seg=6, steps=1)
    pale = ("#ffb8e4", "#b8d4ff")[i % 2]
    # The throat they hang from, four frilled arms, and a fringe.
    s.lathe([(R * .10, -.10 * R), (R * .13, .10 * R), (R * .20, .34 * R), (R * .30, .41 * R)], (0, 0, 0), "jelly_lace", 14, caps=False, colour=pale)
    for k in range(4):
        b = k * math.pi / 2 + .4
        long = R * rng.uniform(2.6, 3.3)
        pts, cols, sw = [], [], []
        for j in range(19):
            v = j / 18
            cx, cz = math.cos(b + v * .9) * R * (.10 + .20 * math.sin(v * 2.6)), math.sin(b + v * .9) * R * (.10 + .20 * math.sin(v * 2.6))
            for q in (-1, -.3, .3, 1):
                w_ = R * .17 * math.sin(math.pi * min(1, .16 + .84 * v)) ** .6
                fr_ = math.sin(v * 26 + (0 if q > 0 else 1.7)) * abs(q) ** 2 * R * .08
                pts.append((cx - math.sin(b) * q * w_ + math.cos(b) * fr_, R * .05 - long * v + abs(q) * R * .03 * math.cos(v * 26), cz + math.cos(b) * q * w_ + math.sin(b) * fr_))
                cols.append(mix(pale, "#ffffff", abs(q) * .6))
                sw.append(v)
        mesh(s, pts, [(j * 4 + q, j * 4 + q + 1, j * 4 + q + 5, j * 4 + q + 4) for j in range(18) for q in range(3)], "jelly_lace", cols=cols, sways=sw)
    for k in range(10):
        b = (k + .5) / 10 * 6.283
        long = R * (1.3 + .9 * abs(math.sin(k * 2.3)))
        s.curve([(math.cos(b) * R * .95, -R * .33, math.sin(b) * R * .95), (math.cos(b + .1) * R * 1.0, -R * .33 - long * .35, math.sin(b + .1) * R * 1.0), (math.cos(b + .25) * R * .84, -R * .33 - long * .7, math.sin(b + .25) * R * .84), (math.cos(b + .2) * R * .9, -R * .33 - long, math.sin(b + .2) * R * .9)],
                [R * .016, R * .012, R * .008, R * .004], "jelly_lace", seg=3, steps=3, caps=False, colour=pale, sway=lambda c_, R=R: min(1, max(0, -c_.y / R / 2.4)))
r.sky(63, "sky_alien", 1, (0, -3, 7), segments=36).rig["lm"] = .02

# Further off than anybody has been: islands that cooled in steps, and what grows on them, up to its knees in mist.
AIR = horizon.linear("#1e727f", .82)
off = horizon.Far(r, "far_isles", AIR, .60, seed=11)
wild = off.rng


def flat(a, d, u, h, near=0):
    """A place on an upright sheet that faces the island: u along it, h above the sea, near metres nearer."""
    s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
    return s * (d - near) + c * u, h - .62, 7 + c * (d - near) - s * u


def isle(a, d, half, tall, colour, haze):
    steps, line_ = 15, []
    marks = sorted(wild.uniform(-1, 1) for _ in range(steps - 1))
    peak = wild.uniform(-.45, .45)
    hump = lambda k: tall * (.04 + .96 * (1 - abs((k - peak) / (1 + (peak if k < peak else -peak)))) ** 1.25)
    for m0, m1 in zip([-1, *marks], [*marks, 1]):
        k = wild.uniform(.80, 1.08)
        line_ += [(m0 * half, hump(m0) * k), (m1 * half - .02, hump(m1) * k)]
    c = [horizon.blend(colour, AIR, haze + (1 - haze) * m) for m in (1, .55, 0)]
    off.strip([[flat(a, d, u, h * k) for u, h in line_] for k in (0, .4, 1)], [[q] * len(line_) for q in c])


def growth(a, d, tall, kind, haze):
    """A stem that comes up out of the water, and a bud, a bell or a parasol on it."""
    tone = lambda c, h: horizon.blend(c, AIR, haze + (1 - haze) * max(0, 1 - h / (tall * .55)) ** 1.3)
    way, bow = wild.choice((-1, 1)), wild.uniform(.10, .24)
    line_ = [(way * bow * tall * math.sin(k * 1.7) * k, tall * k) for k in (i / 9 for i in range(10))]
    if kind == 1:  # the end of it hangs over
        u, h = line_[-1]
        line_ += [(u + way * tall * .075 * (1 - math.cos(q)) + way * tall * .012, h + tall * .085 * math.sin(q)) for q in (.45, .95, 1.5, 2.1, 2.7, 3.14)]
    edges = []
    for i, (u, h) in enumerate(line_):
        way_ = Vector(line_[min(i + 1, len(line_) - 1)]) - Vector(line_[max(i - 1, 0)])
        q = Vector((way_.y, -way_.x)).normalized() * tall * (.040 - .029 * min(1, i / 9))
        edges.append([flat(a, d, u - q.x, h - q.y), flat(a, d, u + q.x, h + q.y)])
    off.strip(edges,
              [[tone("#142b4c", q[1]), tone("#1c4660", q[1])] for q in line_])
    u, h = line_[-1]
    body, rim = (("#33285f", "#70459a"), ("#1f3a6e", "#3f7fae"), ("#4a2560", "#a04f8e"))[wild.randrange(3)]
    if kind == 0:  # a bud, half open
        size = tall * wild.uniform(.20, .27)
        for k, turn in enumerate((-44, 44, -23, 23, 0)):
            q = math.radians(turn + wild.uniform(-4, 4))
            p_ = lambda s, t: flat(a, d, u + size * (s * math.cos(q) + t * math.sin(q)), h + size * (t * math.cos(q) - s * math.sin(q)) - size * .08, .3 + .2 * k)
            off.add([p_(0, 0), p_(-.17, .28), p_(-.15, .62), p_(0, 1), p_(.15, .62), p_(.17, .28), p_(0, .45)],
                    [tone(body, h)] * 3 + [tone(rim, h)] + [tone(body, h)] * 2 + [tone(horizon.blend(body, rim, .45), h)], [(6, i, (i + 1) % 6) for i in range(6)])
        off.add([flat(a, d, u + size * .10 * math.cos(q), h + size * (.25 + .16 * math.sin(q)), 1.6) for q in (i * .7854 for i in range(8))] + [flat(a, d, u, h + size * .25, 1.6)],
                [tone(horizon.blend(body, rim, .45), h)] * 8 + [tone("#7fe6d2", h)], [(8, i, (i + 1) % 8) for i in range(8)])
    elif kind == 1:  # a bell, and its light
        size = tall * .13
        side_ = [(-.16, 0), (-.50, -.32), (-.66, -.82), (-.95, -1.12), (-.5, -1.02), (0, -1.16), (.5, -1.02), (.95, -1.12), (.66, -.82), (.50, -.32), (.16, 0)]
        off.add([flat(a, d, u + size * x, h + size * y, .3) for x, y in side_] + [flat(a, d, u, h - size * .5, .3)], [tone(horizon.blend(body, rim, min(1, -y)), h) for _, y in side_] + [tone(body, h)], [(11, i, (i + 1) % 11) for i in range(11)])
        off.add([flat(a, d, u + size * .24 * math.cos(q), h - size * 1.16 + size * .24 * math.sin(q), .1) for q in (i * .7854 for i in range(8))] + [flat(a, d, u, h - size * 1.16, .1)],
                [tone("#2c8f8a", h)] * 8 + [tone("#8ff0dc", h)], [(8, i, (i + 1) % 8) for i in range(8)])
    else:  # a parasol
        size = tall * wild.uniform(.24, .32)
        top_ = [(math.cos(q), .42 * math.sin(q) ** .8) for q in (math.pi * i / 10 for i in range(11))]
        hem = [(x * .98, -.05 - .05 * (i % 2)) for i, (x, _) in enumerate(top_)][::-1]
        off.add([flat(a, d, u + size * x, h + size * y, .3) for x, y in top_ + hem] + [flat(a, d, u, h + size * .1, .3)], [tone(horizon.blend(body, rim, y * 1.6), h) for _, y in top_] + [tone(body, h)] * 11 + [tone(body, h)], [(22, i, (i + 1) % 22) for i in range(22)])


for count, d0, d1, small, large, haze in ((9, 50, 54, 14, 20, .30), (12, 36, 45, 8, 15, .04)):
    for i in range(count):
        a, d = 360 * (i + wild.uniform(-.3, .3)) / count + d0, wild.uniform(d0, d1)
        half = wild.uniform(4, 8) * d / 40
        isle(a, d + .8, half, wild.uniform(1.1, 2.6) * d / 40, "#17304f", haze)
        for k in range(1 + (i % 3 > 0)):
            growth(a + (k * 2 - .6) * wild.uniform(.2, .8) * half * 57 / d * .6, d - k, wild.uniform(small, large) * (1 - .35 * k), (i + k) % 3, haze)
off.done()

# -- where people are ---------------------------------------------------------------------------------------------

for x, z, y in STONES:
    s = r.part("low_stone", (x, level(x, z), z), solid=True)
    turn = rng.uniform(0, 6)
    pts, cols, uvs = [], [], []
    # Worn by the tide, and by sitting: broad, and dished a little on top.
    side = [(.40, -.16), (.47, .02), (.50, .14), (.485, .235), (.44, .295), (.37, .325), (.24, .322), (.11, .315)]
    run = [sum(math.dist(side[i], side[i + 1]) for i in range(j, len(side) - 1)) + .11 for j in range(len(side))]
    for (q, h_), far in zip(side, run):
        for k in range(28):
            a = k / 28 * 6.283
            wob = 1 + .13 * math.sin(a * 2 + turn) + .05 * math.sin(a * 3 + turn * 2) + .035 * noise.noise(Vector((math.cos(a) * 2 + turn, h_ * 7, math.sin(a) * 2)))
            pts.append((math.cos(a) * q * wob * 1.05, h_ + .012 * noise.noise(Vector((math.cos(a) * q * 7, turn, math.sin(a) * q * 7))), math.sin(a) * q * wob * .92))
            uvs.append((math.cos(a) * far / 1.3 + turn, math.sin(a) * far / 1.3))
            cols.append(mix(mix("#6a6888", "#c4c0d8", ease(h_ * 3.4)), "#5fc8ae", ease(noise.noise(Vector((math.cos(a) * 1.6 + turn, h_ * 4, math.sin(a) * 1.6))) * 3 - .2) * .6))
    pts.append((0, .312, 0))
    uvs.append((turn, 0))
    cols.append(rgb("#c4c0d8"))
    faces = [(j * 28 + k, (j + 1) * 28 + k, (j + 1) * 28 + (k + 1) % 28, j * 28 + (k + 1) % 28) for j in range(len(side) - 1) for k in range(28)]
    faces += [((len(side) - 1) * 28 + k, len(pts) - 1, (len(side) - 1) * 28 + (k + 1) % 28) for k in range(28)]
    mesh(s, pts, faces, "basalt", uvs, cols)
    r.spot("seat", (x, level(x, z) + .34, z), (0, y, 0), name="low_stone")
for i in range(16):
    a = 2 * math.pi * i / 16
    r.collider((3.9, 8, .3), (math.sin(a) * 9.1, 2, 6.9 + math.cos(a) * 9.1), (0, math.degrees(a), 0))
f.home_mat(r, (0, .001, 1.5), 0, "velvet_blue", "petal_edge")
r.spawn((0, .06, 1.5), 0)
r.light((-3, 6, 2), "#8fb0ff", 9, 22, bulb=1.2)
r.spot("bits", (0, 2.2, 7), of="fireflies", size=[14, 4, 14], colour="#7dffe0", rate=12)
r.spot("sound", (0, 0, 14), clip="loop_sea", volume=.28, reach=30, near=10, pitch=.8)
r.spot("sound", (bx, 2, bz), clip="loop_night", volume=.25, reach=18, near=4, pitch=.7)
r.spot("probe", (0, 1.9, 6), size=[40, 20, 40], open=True)
r.air(ambient="#4a4a78", fog=AIR, density=.020, bounds=((0, 3, 7), (20, 10, 20)))

# -- what can be done to it ---------------------------------------------------------------------------------------

fate = random.Random(7)  # a luck of its own, so that the rest of the island stays as it was


def splinter(p, corners, at, glass="glass_clear", thick=.002, dull=()):
    """One flat piece of glass, its edges white where it broke. dull: which edges are in the frame, and are not drawn."""
    n = len(corners)
    for z in (thick, -thick):
        p.mesh([at(*q, z) for q in (corners if z > 0 else corners[::-1])], [range(n)], glass, closed=False)
    for i in range(n):
        if i not in dull:
            a, b = corners[i], corners[(i + 1) % n]
            p.mesh([at(*a, thick), at(*a, -thick), at(*b, -thick), at(*b, thick)], [range(4)], "crack", closed=False)


def strewn(p, places, size, glass="glass_clear", thick=.002):
    """And what is out, lying where it fell: places are (x, y, z) in the part."""
    for x, y, z in places:
        n, turn = fate.choice((3, 3, 4, 5)), fate.uniform(0, 6.28)
        ways = [(turn + (i + fate.uniform(-.25, .25)) / n * 6.283, size * fate.uniform(.45, 1.15)) for i in range(n)]
        q = [(math.cos(a) * far, math.sin(a) * far * .8) for a, far in ways]
        tilt = fate.uniform(-.05, .05)
        splinter(p, q, lambda a, b, h: (x + a, y + thick + .001 + abs(tilt) * size * 1.3 + h + a * tilt, z - b), glass, thick)


def clearing(x, z, room=.12):
    """The nearest place to there where nothing else is standing."""
    for i in range(400):
        a, d = i * 2.4, .06 * i ** .5
        if free(x + math.cos(a) * d, z + math.sin(a) * d, room):
            return x + math.cos(a) * d, level(x + math.cos(a) * d, z + math.sin(a) * d), z + math.sin(a) * d
    raise SystemExit(f"AlienBloom: nowhere to put anything near {x}, {z}")


# The first pool sets, if something cold enough gets into it.
def frosted(c):
    q = Vector((c.x * 1.4, 0, c.z * 1.4))
    return mix("#35708a", "#b4d6e4", max(0, min(1, .36 + .65 * noise.noise(q) + .35 * noise.noise(q * 3.3) + .5 * max(0, 1 - abs(noise.noise(q * .7 + Vector((5, 0, 2)))) * 12))))


r.part("pool_ice", (POOLS[0][0], -.13, POOLS[0][1]), solid=True, loose=True).sheet(
    lambda u, v: (lambda x, z: (x * math.sqrt(1 - z * z / 2) * 1.50, .012, z * math.sqrt(1 - x * x / 2) * 1.50))(u * 2 - 1, v * 2 - 1), 10, 10, "sheet_ice", uv_scale=(1, 1), colour=frosted)
beds = r.part("fruit_beds")


def bed(at, dark, pale, n=5, size=.17):
    """A rosette of leaves for a fruit to sit in."""
    for k in range(n):
        m = Matrix.Translation(at) @ place((0, 0, 0), (0, 360 * k / n + 15, 0)) @ place((0, -.012, .035))
        blade(beds, size * (1 + .15 * (k % 2)), size * .24, [(0, 48), (.5, 74), (1, 52)], lambda s, v: mix(dark, pale, ease(v)), lambda s, v: mix(dark, pale, .4 * v), "leaf_alien", m=m, nu=4, nv=3, cup=2, rr=.06, thick=.025)


# This is cold enough: a fruit that keeps the winter in.
q = clearing(-1.62, 4.85)
bed(q, "#1f4a7a", "#bfe6f4")
ff = r.part("frost_fruit", (q[0], q[1] + .012, q[2]), grab=dict(name="Frost fruit", mass=.2, tags_out=["Cold", "Freezer"], tip=[0, .055, 0], radius=.075, sounds=["tink_1", "chime_3"], volume=.4, home_after=90))
ff.lathe([(0, 0), (.028, .005), (.048, .026), (.054, .052), (.047, .080), (.027, .100), (0, .107)], (0, 0, 0), "rime", 14, caps=False, colour=lambda c: mix("#5fa8d8", "#f2fcff", max(0, min(1, c.y * 7 + .5 * noise.noise(c * 60)))))
for k in range(13):
    t, a = 1 - 2 * (k + .8) / 14, k * 2.4
    way = Vector((math.cos(a) * math.sqrt(1 - t * t), t, math.sin(a) * math.sqrt(1 - t * t)))
    foot = Vector((way.x * .050, .054 + way.y * .049, way.z * .050))
    if way.y > -.55:
        ff.tube([foot - way * .008, foot + way * fate.uniform(.012, .026), foot + way * .036], [.0065, .0050, .0006], "rime", seg=4, caps=False, colour="#e6f8ff")

# And this is the other sort.
q = clearing(1.62, 4.75)
bed(q, "#4a1c3a", "#e0743a")
ef = r.part("ember_fruit", (q[0], q[1] + .012, q[2]), grab=dict(name="Ember fruit", mass=.2, tags_out=["Fire", "Hot"], tip=[0, .135, 0], radius=.05, sounds=["rustle_0"], volume=.4, home_after=90))
ef.lathe([(0, .006), (.026, .010), (.043, .032), (.046, .056), (.036, .080), (.020, .094), (.014, .098), (0, .092)], (0, 0, 0), "ember", 12, caps=False)
for k in range(6):
    # Its husk has split into ribs.
    a = k * math.pi / 3
    at = lambda d, y: (math.cos(a) * d, y, math.sin(a) * d)
    ef.tube([at(.010, .001), at(.046, .020), at(.055, .056), at(.040, .090), at(.026, .108), at(.034, .124)], [.007, .0085, .0082, .0065, .0045, .0015], "husk", seg=4, caps=False, colour="#2a1420")
for dx, dz, k in ((0, 0, 1), (.007, .004, .6)):
    ef.lathe([(0, .086), (.008, .096), (.0115, .112), (.0090, .134), (.0040, .158), (0, .172)], (dx, .086 * (1 - k), dz), "wick", 7, scale=k, caps=False, lean=(.004, .002))

# Last year's fronds, and as dry as that sounds. Something had been waiting underneath.
q = clearing(2.8, 4.8, .2)
tinder = r.part("dry_fronds", q, burn=dict(takes=9, burnt="dry_fronds_ash", flame=1.5), touch=dict(sounds=["rustle_0"], volume=.4), loose=True)
for k in range(11):
    a, L, hang = k * 2.4 + fate.uniform(-.2, .2), fate.uniform(.55, .95), fate.uniform(.35, .85)
    pts, cols, sw = [], [], []
    for j in range(7):
        v = j / 6
        w = .050 * L ** .5 * math.sin(math.pi * (.13 + .87 * v ** .9)) ** .7
        curl = .9 * math.sin(v * 5 + a)
        c = Vector((math.cos(a) * (.03 + L * hang * v ** 1.7), L * math.sin(v * 2.35) * .92 - .02, math.sin(a) * (.03 + L * hang * v ** 1.7)))
        for s in (-1, 0, 1):
            pts.append(c + Vector((math.sin(a) * s * w + math.cos(a) * curl * w * s * .6, abs(s) * w * .7, -math.cos(a) * s * w + math.sin(a) * curl * w * s * .6)))
            cols.append(mix(mix("#5a4030", "#c9a46a", v), "#efdcae", .35 * (s == 0) + .3 * (k % 3 == 0)))
            sw.append(v)
    mesh(tinder, pts, [(j * 3 + s, j * 3 + s + 1, j * 3 + s + 4, j * 3 + s + 3) for j in range(6) for s in (0, 1)], "husk", cols=cols, sways=sw)
f.ash(r, q, .24, 9, name="dry_fronds_ash")
sprout = r.parts[-1]
for k in range(2):
    m = place((.02, .04, .01), (0, 180 * k + 30, 0)) @ place((0, 0, .008))
    blade(sprout, .13 - .02 * k, .026, [(0, 8), (.6, 40), (1, 95)], lambda s, v: mix("#2f9a70", "#c8ffd0", v), lambda s, v: mix("#2f7a64", "#8fe8c0", v), "leaf_alien", m=m, nu=4, nv=3, cup=2, rr=.02, thick=.02)

# A leaf that fills when it rains. It is as much use as a bucket, for somebody small.
q = clearing(2.2, 7.9)
lc = r.part("leaf_cup", (q[0], q[1] - .004, q[2]), (0, 200, 0), grab=dict(name="Leaf cup", mass=.3, pour=dict(lip=[0, .150, .068], tags=["Water", "Wet"]), sounds=["rustle_0", "drip_1"], volume=.4, home_after=60))
lc.lathe([(0, 0), (.026, .003), (.050, .026), (.058, .062), (.050, .104), (.047, .128), (.066, .152), (.0665, .1575), (.056, .1535), (.0435, .128), (.046, .110)], (0, 0, 0), "leaf_alien", 14, caps=False,
         colour=lambda c: mix("#2f8a78", "#e6a0d8", max(0, min(1, (c.y - .085) * 14 + .4 * math.sin(math.atan2(c.z, c.x) * 9)))))
lc.lathe([(.0462, 0), (0, .0006)], (0, .112, 0), "water_clear", 14, caps=False)
blade(lc, .15, .040, [(0, 12), (.55, 34), (1, 80)], lambda s, v: mix("#2f8a78", "#e6a0d8", v), lambda s, v: mix("#1f6a62", "#8fe8c0", v), "leaf_alien", m=place((0, .118, -.050)), nu=4, nv=5, cup=2, rr=.05, thick=.02)

# A seed in its own glass, on a stalk. Whoever wants the seed has to break something.
q = clearing(1.48, 3.25, .05)
high = .92
stalk_ = r.part("glass_stalk", q)
limb(stalk_, [(.05, -.08, .03), (.02, .25, -.03), (-.03, .60, .01), (0, high, 0)], [.030, .021, .017, .024], "stalk", seg=8, steps=3, ribs=3, deep=.12, twist=.6, colour=lambda u, a: mix("#54407e", "#46a88c", ease(u * 1.6)))
for k in range(5):
    m = place((0, high - .012, 0), (0, 72 * k, 0)) @ place((0, 0, .014))
    blade(stalk_, .10, .030, [(0, 62), (.5, 48), (1, 80)], lambda s, v: mix("#3f9a80", "#b07ad0", v), lambda s, v: mix("#2f7a64", "#b07ad0", v), "stalk", m=m, nu=4, nv=3, cup=1.6, rr=.02, thick=.03)
stalk_.tube([(0, high, 0), (.004, high + .10, 0)], [.006, .003], "stalk", seg=6, caps=False, colour="#ffc9a0")
stalk_.ball(.030, (.004, high + .125, 0), "heart", (1, 1.35, 1), 8)
EGG = [(.030, .004), (.078, .030), (.112, .080), (.122, .140), (.108, .205), (.066, .262), (0, .288)]
egg = (q[0], q[1] + high, q[2])


def glassy(p, line=EGG, seg=14):
    p.lathe(line, (0, 0, 0), "bubble", seg, caps=False)
    p.lathe([(max(0, d - .003), y) for d, y in line][::-1], (0, 0, 0), "bubble", seg, caps=False)


glassy(r.part("glass_seed", egg, loose=True, shatter=dict(of="glass", cracked="glass_seed_cracked", broken="glass_seed_broken", mends=600, count=34, open=True)))
ec, eb = r.part("glass_seed_cracked", egg, loose=True), r.part("glass_seed_broken", egg, loose=True)
ec.lathe(EGG, (0, 0, 0), "bubble", 14, caps=False)
hit = Vector((-.35, .25, -.90)).normalized()
side_ = hit.cross(Vector((0, 1, 0))).normalized()
over_ = side_.cross(hit)


def on_egg(a, t):
    """A place on the glass: t round from where it was hit, in the direction a."""
    d = hit * math.cos(t) + (side_ * math.cos(a) + over_ * math.sin(a)) * math.sin(t)
    y = .144 + d.y * .143
    lo, hi = next((u, v) for u, v in zip(EGG, EGG[1:]) if v[1] >= y - 1e-6)
    wide = lo[0] + (hi[0] - lo[0]) * max(0, min(1, (y - lo[1]) / (hi[1] - lo[1])))
    flat_ = Vector((d.x, 0, d.z)).normalized() * (wide + .0008)
    return Vector((flat_.x, y, flat_.z))


rays = [(k * .785 + fate.uniform(-.25, .25), fate.uniform(1.1, 1.9)) for k in range(8)]
for k, (a, far) in enumerate(rays):
    ec.tube([on_egg(a + w, far * t) for t, w in ((.06, 0), (.3, fate.uniform(-.1, .1)), (.62, fate.uniform(-.14, .14)), (1, fate.uniform(-.1, .1)))], [.0026, .0022, .0017, .0008], "crack", seg=3, caps=False)
    b = rays[(k + 1) % 8][0] + (6.283 if k == 7 else 0)
    ec.tube([on_egg(a, .09), on_egg(b, .09)], .0022, "crack", seg=3, caps=False)
    if k % 4 != 3:
        ec.tube([on_egg(a, .42), on_egg((a + b) / 2, .40), on_egg(b, .43)], .0015, "crack", seg=3, caps=False)
# Broken, the bottom of it stays on the stalk with the seed standing in it.
teeth = 14
rim = [(2 * math.pi * k / teeth, (.075 if k % 2 else .125) + fate.uniform(-.02, .045)) for k in range(teeth)]


def low_egg(a, y, less=0.0):
    lo, hi = next((u, v) for u, v in zip(EGG, EGG[1:]) if v[1] >= y)
    d = lo[0] + (hi[0] - lo[0]) * (y - lo[1]) / (hi[1] - lo[1]) - less
    return Vector((math.cos(a) * d, y, math.sin(a) * d))


for (a, ya), (b, yb) in zip(rim, rim[1:] + [(2 * math.pi, rim[0][1])]):
    for less in (0, .003):
        quads = [[low_egg(a, .005, less), low_egg(a, .030, less), low_egg(b, .030, less), low_egg(b, .005, less)], [low_egg(a, .030, less), low_egg(a, ya, less), low_egg(b, yb, less), low_egg(b, .030, less)]]
        for c in quads:
            eb.mesh([tuple(v) for v in (c if not less else c[::-1])], [range(4)], "bubble", closed=False)
    eb.tube([low_egg(a, ya, .0015), low_egg(b, yb, .0015)], .0018, "crack", seg=3, caps=False)
strewn(eb, [(x, level(q[0] + x, q[2] + z) - egg[1] + .006, z) for x, z in ((fate.gauss(0, .20), fate.gauss(0, .20)) for _ in range(9))], .035, "bubble")

# On the landing: a cutting. It took.
p = r.part("porch_pot", (-1.40, 0, -.50), porch=True, solid=True)
flora.pot(p, (0, 0, 0), .20, .30, "basalt")
for k in range(9):
    a = k * 2.4
    p.ball(.018 + .006 * (k % 3), (math.cos(a) * (.05 + .013 * k), .272, math.sin(a) * (.05 + .013 * k)), "bead", (1, .7, 1), 8)
g = r.part("porch_bud", (-1.40, .27, -.50), porch=True, swing=dict(stands=True, stiffness=10, damping=1.0, push=11, limit=14, sounds=["chime_2", "chime_4"], volume=.4))
for k, (lean, tall, z, kind) in enumerate(((.16, .60, .02, "coral"), (-.14, .45, -.05, "blue"), (.03, .32, .10, "violet"))):
    top = Vector((lean, tall, z))
    limb(g, [(lean * .15, -.02, z * .5), (lean * .3, tall * .55, z), top], [.015, .011, .010], "stalk", seg=10, steps=6, ribs=5, deep=.08, twist=1, colour=lambda u, a: mix("#54407e", "#46a88c", ease(u * 2)))
    m0 = Matrix.Translation(top) @ place((0, 0, 0), (8, 90 if lean > 0 else -90, 0))
    g.lathe([(.010, -.02), (.024, -.004), (.026, .008), (0, .012)], tuple(top), "stalk", 14, euler(m0), colour="#3f9a80", caps=False)
    inner, outer = tints(kind, k)
    for j in range(6):
        m = m0 @ place((0, 0, 0), (0, 60 * j, 0)) @ place((0, .002, .020), (22 + 9 * k, 0, 0))
        blade(g, .17, .050, [(0, 28), (.82, -46), (1, 10)], inner, outer, "petal_" + kind, "petal_edge", m=m, nu=6, nv=5, cup=1.3, rr=.022, tuck=.16, thick=.02)
    for j in range(5):
        green = lambda s, v: mix("#3f9a80", "#b07ad0", v)
        blade(g, .055, .014, [(0, 60), (.5, 105), (1, 60)], green, green, "stalk", m=m0 @ place((0, 0, 0), (0, 72 * j + 20, 0)) @ place((0, -.002, .019)), nu=4, nv=4, thick=.04, claw=.2, cup=1.6, rr=.02)
        q = m0 @ Vector((math.cos(j * 1.257) * .017, .085 + .012 * (j % 2), math.sin(j * 1.257) * .017))
        g.tube([m0 @ Vector((math.cos(j * 1.257) * .006, .005, math.sin(j * 1.257) * .006)), q], .0015, "stalk", seg=5, caps=False, colour="#ffc9a0")
        g.ball(.0065, tuple(q), "heart", (1, 1.4, 1), 8)
    leafy = lambda s, v: mix("#1f7a6a", "#8fe8c0", v * .7)
    blade(g, .15, .026, [(0, 15), (.5, 55), (1, 125)], leafy, leafy, "leaf_alien", m=Matrix.Translation((lean * .17, .0, z * .55)) @ place((0, 0, 0), (0, 120 * k + 40, 0)), nu=6, nv=8, cup=2, rr=.03, thick=.02)
r.light((-1.4, .95, -.9), "#8fd8ff", .6, 2.4, bulb=.12, porch=True)
r.spot("bunny", (3.2, level(3.2, 4.4) + .02, 4.4), (0, -140, 0))
r.save()
